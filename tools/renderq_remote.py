#!/usr/bin/env python3
"""Remote render worker: a consumer of the render queue (pipeline/renderq.py) that runs jobs on another machine, next
to the local render-worker. One generic loop, two backends:
  - GcpBackend (this file): a GCP Spot VM (16 vCPU, no GPU). Caps {"cpu"}. Unit render-worker-gcp@<config>.service.
    When the lf-render image is on the VM, jobs run inside it (container lf-render, sshd on port 2222), so the VM has
    exactly the packages a RunPod pod has; without the image, natively on the VM as before.
  - RunpodBackend (tools/renderq_runpod.py): on-demand RunPod GPU pods. Caps {"cpu","gpu","webgl","blender","narrate"}.
Routing by caps: renderq.claim_remote / remote_ok_for. Plans: docs/ops/gcp-burst-workers.md, docs/ops/runpod-workers.md.

Per job: make the machine ready, rsync code + Lemo-Opuscar + the job's folder up, run the job's argv over SSH (log
streamed to logs/queue/<id>.log, .progress.json mirrored back for the dashboard), rsync the folder back, check the
outputs (tools/render_check.py). Narration jobs (narrate:*) run pipeline/narrate_job.py and are closed with
macnarr.done(), which queues the waiting build. A lost machine or SSH puts the job back in the queue (renders resume
from finished chunks); after 3 tries it fails. A job with no new log output and no progress for its stall limit is
killed and requeued (watchdog). Remote machines never get .env, tokens or client secrets, never upload and never touch
gates beyond reading them; this worker never takes /tmp/longform-daily.lock (that is the local worker's).

  python tools/renderq_remote.py --config lf-render-1 [--instance lf-worker-1] [--zone us-central1-a] [--once]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import renderq as rq  # noqa: E402

LIB = Path(os.environ.get("LEMO_LIB", "/root/lemo-opuscar"))
MAX_TRIES = 3
SETUP_MAX = 12    # remote setup failures (not the job's fault, not counted in MAX_TRIES) before the job is failed
BASE_ENV = {"PYTHONUTF8": "1", "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "VENC": "libx264", "LIB": str(LIB), "LEMO_LIB": str(LIB), "HOME": "/root",
            "PATH": "/root/.local/bin:/usr/local/bin:/usr/bin:/bin"}
# never leaves the render server: secrets, other videos, logs, big local-only folders
CODE_EXCLUDES = [".git/", ".venv/", "__pycache__/", "logs/", ".env", ".env.*", "client_secret*.json", "token*.json",
                 "token*.bak", "*-auth.json", "channels/*/videos/", "channels/_samples/", "graphify-out/", "handoff/",
                 "samples/", "reports/", "exports/", "*.pyc", "voices/", ".DS_Store",
                 "channels/_preview/",   # dashboard playback copies (tools/preview_proxy.py, ~0.7 GB): never code (12 Dec 2026)
                 "channels/_upcoming/*/videos/",   # "channels/*/videos/" matches one level only: pilot channels' renders are not code
                 # big and only used by some jobs: test renders never; FC plates go with Fallen Crowns jobs (push())
                 "channels/mark2market/style-tests/", "channels/fallen-crowns/style/plates/"]
CHANNEL_EXTRA = {"fallen-crowns": ["channels/fallen-crowns/style/plates/"]}   # pushed only for that channel's jobs
# watchdog: a job whose log and progress have not changed for this long is stuck (headless Chrome hang, ffmpeg wait)
STALL_MIN = {"narrate:": 25, "style-sample": 40, "render:": 45, "": 60}
MAX_H = {"narrate:": 6, "style-sample": 6, "render:": 10, "": 12}

BE = None      # the backend, set by main()


def log(msg: str):
    print(f"{rq.ts()} [{BE.name}] {msg}", flush=True)


def _by_kind(table: dict, kind: str):
    return next((v for k, v in table.items() if k and kind.startswith(k)), table[""])


# --- GCP backend ---------------------------------------------------------------------------------------------------
class GcpBackend:
    caps = {"cpu"}
    kind = "gcp"
    force_env: dict = {}

    def __init__(self, config: str, instance: str, zone: str):
        self.name, self.instance, self.zone = config, instance, zone
        self.key = os.environ.get("GCP_SSH_KEY", "/root/.ssh/gcp_lf")
        self.image = os.environ.get("GCP_IMAGE", "")          # e.g. ghcr.io/<user>/lf-render:latest
        self.idle_min = int(os.environ.get("GCP_IDLE_MIN", "15"))
        self.env = {"WORKERS": os.environ.get("GCP_WORKERS", "7")}
        self.mode = "native"
        self.ip = None

    def gcloud(self, *a, check=True) -> str:
        r = subprocess.run(["gcloud", f"--configuration={self.name}", "--quiet", *a], capture_output=True, text=True,
                           timeout=600)
        if check and r.returncode:
            raise RuntimeError(f"gcloud {' '.join(a)}: {(r.stderr or '').strip()[-400:]}")
        return (r.stdout or "").strip()

    def vm_status(self) -> str:
        return self.gcloud("compute", "instances", "describe", self.instance, f"--zone={self.zone}",
                           "--format=value(status)", check=False) or "UNKNOWN"

    def host_ssh(self, ip: str) -> list[str]:
        return ["ssh", "-i", self.key, "-o", "StrictHostKeyChecking=accept-new", "-o",
                "UserKnownHostsFile=/root/.ssh/known_hosts_gcp", "-o", "ConnectTimeout=15", "-o",
                "ServerAliveInterval=20", "-o", "ServerAliveCountMax=6", f"root@{ip}"]

    def ssh_base(self) -> list[str]:
        if self.mode == "docker":   # the container's sshd; recreated with each image, so no pinned host key
            # reached through the VM's own sshd (GCP firewall allows 22 only; the container port is bound to localhost)
            hop = " ".join(shlex.quote(x) for x in self.host_ssh(self.ip)[:-1]) + f" -W 127.0.0.1:2222 root@{self.ip}"
            return ["ssh", "-i", self.key, "-o", f"ProxyCommand={hop}", "-o", "StrictHostKeyChecking=no", "-o",
                    "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=15", "-o",
                    "ServerAliveInterval=20", "-o", "ServerAliveCountMax=6", f"root@{self.ip}"]
        return self.host_ssh(self.ip)

    def ensure_up(self):
        st = self.vm_status()
        if st in ("TERMINATED", "STOPPED", "SUSPENDED"):
            log(f"starting VM ({st})")
            self.gcloud("compute", "instances", "start", self.instance, f"--zone={self.zone}")
        elif st == "STOPPING":
            time.sleep(30)
            return self.ensure_up()
        self.ip = self.gcloud("compute", "instances", "describe", self.instance, f"--zone={self.zone}",
                              "--format=value(networkInterfaces[0].accessConfigs[0].natIP)")
        for _ in range(40):
            check_setup("waiting for the VM")
            if subprocess.run(self.host_ssh(self.ip) + ["true"], capture_output=True, timeout=60).returncode == 0:
                break
            time.sleep(6)
        else:
            raise RuntimeError(f"VM {self.instance} not reachable over SSH at {self.ip}")
        self.mode = "native"
        if self.image and self._container():
            self.mode = "docker"

    def _container(self) -> bool:
        """Start the lf-render container (sshd on 2222) if the image is on the VM. False: run natively."""
        img = shlex.quote(self.image)
        cmd = (f"docker image inspect {img} >/dev/null 2>&1 || exit 9; "
               f"if [ \"$(docker inspect -f '{{{{.Image}}}}' lf-render 2>/dev/null)\" != \"$(docker image inspect -f '{{{{.Id}}}}' {img})\" ]; then "
               f"docker rm -f lf-render >/dev/null 2>&1; "
               f"docker run -d --name lf-render --restart unless-stopped --shm-size 8g -p 127.0.0.1:2222:22 "
               f"-e PUBLIC_KEY=\"$(cat /root/.ssh/authorized_keys)\" {img} >/dev/null || exit 8; fi; "
               f"docker start lf-render >/dev/null; "
               f"for i in $(seq 30); do timeout 2 bash -c '</dev/tcp/127.0.0.1/2222' 2>/dev/null && exit 0; sleep 2; done; exit 7")
        r = subprocess.run(self.host_ssh(self.ip) + [cmd], capture_output=True, text=True, timeout=600)
        if r.returncode == 9:
            log(f"image {self.image} not on the VM: running natively")
            return False
        if r.returncode:
            raise RuntimeError(f"lf-render container did not start (rc {r.returncode}): {r.stderr.strip()[-300:]}")
        return True

    def alive(self) -> bool:
        return self.vm_status() == "RUNNING"

    def uses_image(self) -> bool:
        return self.mode == "docker"

    def idle(self):
        if self.vm_status() == "RUNNING":
            log(f"idle {self.idle_min} min, stopping VM")
            self.gcloud("compute", "instances", "stop", self.instance, f"--zone={self.zone}", check=False)

    def can_claim(self) -> bool:
        return True

    def job_done(self, job: dict):
        pass


# --- generic transfer helpers ----------------------------------------------------------------------------------------
# 12 Dec 2026: q-1212-024633-9c6f sat 5.5 h in the code-push rsync (a stalled transfer), the RunPod pod idle and billed,
# because nothing in setup looked at cancel_requested or a clock. Setup now has a wall-clock cap (SETUP_MAX_MIN), every
# transfer is run through run_polled() (it kills the process group when the job is cancelled or the cap is hit), and
# rsync/ssh carry I/O timeouts.
SETUP_MAX_MIN = float(os.environ.get("RENDERQ_SETUP_MAX_MIN", "90"))   # pushes + payload once the machine is up
# (operator, 12 Dec 2026: the clock restarts after ensure_up, which has its own limit, READY_MIN; 90 not 45 min so a
# first push of a big film folder is not failed for being slow. A stalled transfer is still caught by rsync --timeout.)
SETUP_TIMEOUT_MAX = 3      # setups that hit the cap before the job is failed (so it cannot loop forever)
RSYNC_IO_TIMEOUT = int(os.environ.get("RENDERQ_RSYNC_IO_TIMEOUT", "300"))   # rsync --timeout: seconds with no data
POLL_S = 2.0               # how often a running transfer looks at cancel_requested and the clock


class SetupCancelled(RuntimeError):
    """The job was cancelled while the machine was being set up."""


class SetupTimeout(RuntimeError):
    """Setup took longer than SETUP_MAX_MIN."""


_SETUP = {"job": None, "deadline": 0.0, "max_min": SETUP_MAX_MIN}   # set by setup_begin() for the job being set up


def setup_begin(j: dict):
    mx = float(os.environ.get("RENDERQ_SETUP_MAX_MIN") or getattr(BE, "setup_max_min", None) or SETUP_MAX_MIN)
    _SETUP.update(job=j["id"], deadline=time.time() + mx * 60, max_min=mx)


def setup_end():
    _SETUP.update(job=None, deadline=0.0)


def check_setup(where: str = ""):
    """Between setup steps and inside long waits: raise SetupCancelled when the job has cancel_requested, SetupTimeout
    when the setup clock ran out. No-op outside setup (pull, cleanup)."""
    jid = _SETUP["job"]
    if not jid:
        return
    if (rq.get(jid) or {}).get("cancel_requested"):
        raise SetupCancelled(f"cancelled during setup{' (' + where + ')' if where else ''}")
    if time.time() > _SETUP["deadline"]:
        raise SetupTimeout(f"setup took longer than {_SETUP['max_min']:g} min{' (' + where + ')' if where else ''}")


def run_polled(cmd: list[str], timeout: float, what: str = "") -> subprocess.CompletedProcess:
    """subprocess.run(capture_output, text) that polls check_setup() every POLL_S and kills the whole process group on
    cancel or on the setup cap. Raises subprocess.TimeoutExpired after `timeout` s like subprocess.run."""
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         start_new_session=True)

    def kill():
        try:
            os.killpg(p.pid, 9)
        except OSError:
            p.kill()
        try:
            p.communicate(timeout=10)
        except Exception:
            pass
    t0 = time.time()
    while True:
        try:
            out, err = p.communicate(timeout=POLL_S)
            return subprocess.CompletedProcess(cmd, p.returncode, out, err)
        except subprocess.TimeoutExpired:
            pass
        try:
            check_setup(what)
        except BaseException:
            kill()
            raise
        if time.time() - t0 > timeout:
            kill()
            raise subprocess.TimeoutExpired(cmd, timeout)


def rsync(src: str, dst: str, extra: list[str] | None = None, timeout: int = 7200, tries: int = 3) -> int:
    """rsync over the backend's ssh; retried (it resumes: --partial, unchanged files skipped). The error goes to the
    worker log. During setup it raises SetupCancelled / SetupTimeout (see check_setup)."""
    e = " ".join(shlex.quote(x) for x in BE.ssh_base()[:-1])
    cmd = ["rsync", "-az", "--partial", f"--timeout={RSYNC_IO_TIMEOUT}", "-e", e, *(extra or []), src, dst]
    rc = 1
    for t in range(tries):
        check_setup(f"rsync {src}")
        try:
            r = run_polled(cmd, timeout, f"rsync {src}")
        except subprocess.TimeoutExpired:
            log(f"rsync {src} -> {dst}: timed out after {timeout} s (try {t + 1})")
            continue
        rc = r.returncode
        if rc == 0:
            return 0
        log(f"rsync {src} -> {dst}: rc {rc} (try {t + 1}): {(r.stderr or '').strip()[-300:]}")
        if rc in (1, 2, 4) or "No such file or directory" in (r.stderr or ""):
            break                # syntax/usage/unsupported, or the source is absent: retrying will not help
        time.sleep(10 * (t + 1))
    return rc


def remote(path: str) -> str:
    return f"{BE.ssh_base()[-1]}:{path}"


def ssh(cmd: str, timeout: int = 60, **kw) -> subprocess.CompletedProcess:
    if kw:
        return subprocess.run(BE.ssh_base() + [cmd], capture_output=True, text=True, timeout=timeout, **kw)
    return run_polled(BE.ssh_base() + [cmd], timeout, "ssh")


# outputs every build rebuilds from scratch: never uploaded (saves ~7 GB per Fallen Crowns job). picture.mp4 is FC's
# intermediate (build.py re-concatenates it from chunks/ when missing); it is not copied back either, and the server's
# old copy is removed after a remote job, so a later local run can't mux a stale picture over new chunks.
# M2M: review/ (old Telegram review copies), render/joined.mp4 + render/chNN.mp4 (the run.py draft; iso builds never
# read them; render/mix stays, mix.py works there).
PUSH_EXCLUDES = ["/final.mp4", "/picture.mp4", "/final_iso.mp4", "/*.prelimit.mp4", "/iso/*.prelimit.mp4", "/backup_*",
                 "/iso/backup_*", "/iso/preview_*.mp4", "/review/", "/render/joined.mp4", "/render/ch*.mp4"]
PULL_EXCLUDES = ["/picture.mp4"]
KEEP_DIRS = int(os.environ.get("GCP_KEEP_DIRS", "1"))   # video/sample folders kept on the machine (the last job's)
# 11 Dec: the 100 GB disk holds ~27 GB free once everything scratch is gone (image content 11 GB + unpacked image 19 GB +
# RunPod payload 9 GB + host copies of the library/venv 17 GB + model caches 4 GB), so a 30 GB floor ran a deep clean
# before every job and could never be met. A style build can need up to ~15 GB at its peak.
MIN_FREE_GB = float(os.environ.get("GCP_MIN_FREE_GB", "24"))   # below this before a job: deep clean first
FAIL_FREE_GB = float(os.environ.get("GCP_FAIL_FREE_GB", "12"))  # still below this after the deep clean: fail the job (no retries burned) and alert
CONTAINER_RW_GB = float(os.environ.get("GCP_CONTAINER_RW_GB", "3"))   # deep clean recreates lf-render when its writable layer is bigger
# Lemo build products inside the container/pod: style builds run in place in /root/lemo-opuscar/styles/<slug>/demo, so
# frames and intermediates pile up in the container's writable layer where the channels/ cleanup never looks.
# The finished mp4/poster/srt are copied to channels/_samples/styles/<slug> by tools/style_samples.py, and the push
# excludes out/, so deleting these is always safe. Downloaded sources (raw/, .models) stay: they cost a re-download.
LEMO_SCRATCH = "demo/out demo/out_* demo/chk demo/frames* demo/.tmp"
WARN_FREE_GB = 20.0    # below this after a job: one Telegram notice per day


def job_dirs(j: dict) -> list[str]:
    """Repo-relative folders a job reads and writes."""
    if j["kind"].startswith("style-sample"):
        return [f"channels/_samples/styles/{j['video'].removeprefix('style-')}"]
    if j["kind"].startswith("music:"):          # generated music (pipeline/musicgen.py): the takes land in the inbox
        return ["assets/music/inbox/generated"]
    if j.get("video"):
        return [f"channels/{j['channel']}/videos/{j['video']}"]
    return []


def is_narration(j: dict) -> bool:
    return j["kind"].startswith(rq.MAC_KINDS)


def narration_spec(j: dict) -> tuple[str, list[str]]:
    """Write the narration spec into the video folder (it travels with the push) and return (spec path, argv)."""
    items = j["meta"]["items"]
    vdir = Path(items[0]["out"]).parent
    spec = vdir / f".narrate-{j['id']}.json"
    (ROOT / spec).write_text(json.dumps({"job": j["id"], "items": items}))
    return str(spec), [".venv/bin/python", "-u", "-m", "pipeline.narrate_job", str(spec)]


def push(j: dict):
    ex = [x for p in CODE_EXCLUDES for x in ("--exclude", p)]
    check_setup("before the code push")
    if rsync(f"{ROOT}/", remote("/root/longform/"), ["--delete", *ex]):
        raise RuntimeError("rsync of the code failed")
    # backend step between code and library (RunPod: pull the payload parts this job needs onto the slim pod)
    check_setup("after the code push")
    if hasattr(BE, "after_code"):
        BE.after_code(j)
    check_setup("before the library push")
    # the library: the image (or the lemo-core part) carries a snapshot; this sends only what changed on the server.
    # A backend may narrow it (RunPod: core + the job's own style, not all 100 styles).
    # Narration and generated music never read it (12 Dec 2026, operator): on a fresh RunPod pod, which pulls no
    # lemo-core part for them, the 1.8 GB push added about 10 minutes before every hook or film narration.
    needs_lib = not (is_narration(j) or j["kind"].startswith("music:"))
    lib_filter = BE.lemo_filter(j) if hasattr(BE, "lemo_filter") else []
    if needs_lib and rsync(f"{LIB}/", remote(f"{LIB}/"), [*lib_filter, "--exclude", ".git/", "--exclude", "node_modules/",
                                                          "--exclude", ".venv/", "--exclude", "out/", "--exclude", "/styles/*/*.mp4"]):
        raise RuntimeError("rsync of Lemo-Opuscar failed")
    if not BE.uses_image() and Path("/opt/ffmpeg7").is_dir():   # native VM: static ffmpeg 7 for the library's mux.sh
        if rsync("/opt/ffmpeg7/", remote("/opt/ffmpeg7/")):
            raise RuntimeError("rsync of /opt/ffmpeg7 failed")
    check_setup("before the job folders")
    for d in CHANNEL_EXTRA.get(j.get("channel"), []):
        if (ROOT / d).exists() and rsync(f"{ROOT / d}/", remote(f"/root/longform/{d}/"), ["--delete", "--exclude", "_tests/"]):
            raise RuntimeError(f"rsync of {d} failed")
    for d in job_dirs(j):
        check_setup(f"before {d}")
        if j.get("video") and not j["kind"].startswith("style-sample"):   # archived video: fetch from Drive before pushing
            sys.path.insert(0, str(ROOT / "tools"))
            import archive
            try:
                archive.ensure_local(j["channel"], j["video"], ["."])
            except KeyError:   # not a registered channel (_network, _upcoming/* pilots): nothing of it is archived
                pass
        if (ROOT / d).exists():
            ssh(f"mkdir -p /root/longform/{shlex.quote(d)}")
            ex = ["--delete", "--exclude", ".progress.json", *[x for p in PUSH_EXCLUDES for x in ("--exclude", p)]]
            if rsync(f"{ROOT / d}/", remote(f"/root/longform/{d}/"), ex):
                raise RuntimeError(f"rsync of {d} failed")


GATE_FILES = ("gates.json", "state.json")   # pipeline/gates.py stores; Shubham may approve mid-render


def pull(j: dict) -> bool:
    """Copy the job's folder back. Media and outputs: remote wins. Gate stores (gates.json, state.json) are merged,
    never copied over, so a gate approved or a note added on the server while the job ran is kept."""
    ok = True
    for d in job_dirs(j):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
        ex = ["--exclude", ".progress.json", "--exclude", ".narrate-*.json",
              *[x for g in GATE_FILES for x in ("--exclude", g)], *[x for p in PULL_EXCLUDES for x in ("--exclude", p)]]
        res = rsync(remote(f"/root/longform/{d}/"), f"{ROOT / d}/", ex)
        ok &= res == 0
        if res == 0:
            (ROOT / d / "picture.mp4").unlink(missing_ok=True)   # stale next to the new chunks; rebuilt when needed
        tmp = ROOT / "logs" / "queue" / f".pull-{j['id']}"
        tmp.mkdir(parents=True, exist_ok=True)
        for g in GATE_FILES:
            (tmp / g).unlink(missing_ok=True)
            # --ignore-missing-args: style-sample dirs have no gate files; without it every pull logged rc 23 link_stat
            if rsync(remote(f"/root/longform/{d}/{g}"), f"{tmp}/{g}", ["--ignore-missing-args"]) == 0 and (tmp / g).exists():
                try:
                    merge_gate_file(ROOT / d / g, tmp / g)
                except Exception as e:
                    log(f"{j['id']}: merge of {g} failed, server copy kept: {e}")
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()
    return ok


def merge_gate_file(local: Path, remote_copy: Path):
    """Server copy is the base. gates.py keys (gates, approvals, pause, topic) always come from the server; the remote
    adds what renders write: FC last_render, M2M pipeline progress (done, durations ...), and new log lines.
    gates.py has no lock, so a dashboard approval can land between our read and write: the merge is built from the local
    bytes, written to a unique tmp, and redone (3 tries) if the local file changed before the replace."""
    from pipeline.gates import GATE_KEYS
    vm = json.loads(remote_copy.read_text())
    for _ in range(3):
        raw = local.read_text() if local.exists() else None
        if raw is None:
            out = vm
        else:
            srv = json.loads(raw)
            if local.name == "gates.json":      # FC: the whole file is the gate store; renders only set last_render
                out = dict(srv)
                if "last_render" in vm:
                    out["last_render"] = vm["last_render"]
            else:                               # M2M state.json: pipeline keys from the remote, gate keys from the server
                out = {k: v for k, v in vm.items() if k not in GATE_KEYS}
                out.update({k: srv[k] for k in GATE_KEYS if k in srv})
            if isinstance(srv.get("log"), list) or isinstance(vm.get("log"), list):
                known = list(srv.get("log") or [])
                out["log"] = known + [l for l in (vm.get("log") or []) if l not in set(known)]
        t = local.with_name(f"{local.name}.{os.getpid()}.{threading.get_ident()}.merge.tmp")
        t.write_text(json.dumps(out, indent=2, ensure_ascii=False))
        if (local.read_text() if local.exists() else None) == raw:   # unchanged since we read it: swap in
            t.replace(local)
            return
        t.unlink(missing_ok=True)
    log(f"merge of {local} lost the race 3 times, local copy kept")


def cleanup_remote(j: dict):
    """Keep the KEEP_DIRS most recently used video and sample folders on the machine, delete older ones (re-pushed
    if needed). The worker is scratch: the render server and Drive hold the truth."""
    vids = [d for d in job_dirs(j) if d.startswith("channels/") and ("/videos/" in d or "/_samples/" in d)]
    if not vids:
        return
    if j["kind"].startswith("style-sample"):
        slug = j["video"].removeprefix("style-")
        r = ssh(f"cd {LIB}/styles/{shlex.quote(slug)} 2>/dev/null && rm -rf {LEMO_SCRATCH}; true", timeout=300)
        log(f"cleanup: Lemo build products of {slug}" + ("" if r.returncode == 0 else f" (rc {r.returncode})"))
    sf = rq.QDIR / f"vm-{BE.name}-dirs.json"
    try:
        recent = json.loads(sf.read_text())
    except (ValueError, OSError):
        recent = []
    recent = [d for d in recent if d not in vids] + vids
    old, recent = recent[:-KEEP_DIRS], recent[-KEEP_DIRS:]
    for d in old:
        r = ssh(f"rm -rf /root/longform/{shlex.quote(d)}", timeout=300)
        log(f"cleanup: removed {d}" + ("" if r.returncode == 0 else f" (rc {r.returncode})"))
    sf.write_text(json.dumps(recent))


# --- storage lifecycle: the worker disk is scratch (docs/ops/gcp-burst-workers.md "Storage lifecycle") ---------------
def host(cmd: str, timeout: int = 60) -> subprocess.CompletedProcess:
    """Run on the VM itself (not in the lf-render container): docker, apt, journald and the disk are host things."""
    if not hasattr(BE, "host_ssh"):     # RunPod: the pod is the machine, there is no host behind a container
        return ssh(cmd, timeout=timeout)
    return run_polled(BE.host_ssh(BE.ip) + [cmd], timeout, "host command")


def free_gb() -> float | None:
    try:
        return float(host("df -BG --output=avail / | tail -1", 20).stdout.strip().rstrip("G"))
    except (ValueError, subprocess.SubprocessError, OSError):
        return None


def notify(msg: str):
    try:
        import ops
        ops.notify(msg)
    except Exception as e:
        log(f"notify failed: {e}")


def disk_state() -> Path:
    return rq.QDIR / f"vm-{BE.name}-disk.json"


def record_disk(gb: float | None, alert: bool = True):
    """Write free GB for the dashboard/digest; under WARN_FREE_GB send one Telegram notice per day."""
    if gb is None:
        return
    sf = disk_state()
    try:
        rec = json.loads(sf.read_text())
    except (ValueError, OSError):
        rec = {}
    rec.update(free_gb=gb, at=rq.ts(), instance=getattr(BE, "instance", ""), warn_gb=WARN_FREE_GB)
    today = rq.ts()[:10]
    if alert and gb < WARN_FREE_GB and rec.get("alerted") != today:
        rec["alerted"] = today
        notify(f"GCP worker {BE.name}: only {gb:.0f} GB free on its disk (warn under {WARN_FREE_GB:.0f}). "
               f"Deep clean runs at {MIN_FREE_GB:.0f} GB before the next job; see docs/ops/gcp-burst-workers.md.")
    tmp = sf.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.replace(sf)
    log(f"disk free: {gb:.0f} GB")


def deep_clean(protect: list[str]) -> None:
    """Everything the worker can lose: every video/sample folder except `protect` (on the VM and inside the
    container), old /tmp files, apt and pip caches, journal, unused docker images. Never model weights
    (/root/.cache/huggingface, ms-playwright: the render needs them and the server is slow to resend)."""
    keep = "|".join(shlex.quote(d) for d in protect) or "__none__"
    dirs = ("cd /root/longform 2>/dev/null && for d in channels/*/videos/* channels/_samples/*/*; do "
            f'[ -d "$d" ] || continue; case "$d" in {keep}) continue;; esac; rm -rf "$d"; done; '
            "find /tmp -mindepth 1 -type f -mmin +1440 -delete 2>/dev/null; true")
    img = shlex.quote(getattr(BE, "image", "") or "")
    lemo = f"cd {LIB}/styles 2>/dev/null && for s in */; do (cd $s && rm -rf {LEMO_SCRATCH}); done; true"
    cmd = ("(" + dirs + "); (" + lemo + "); if docker ps -q -f name=lf-render | grep -q .; then docker exec lf-render sh -c "
           + shlex.quote(dirs + "; " + lemo) + "; fi; apt-get clean; journalctl --vacuum-size=200M >/dev/null 2>&1; "
           "rm -rf /root/.cache/pip /root/.npm/_cacache; "
           # docker: every image no running container uses (the configured
           # GCP_IMAGE stays); old lf-render tags are 30 GB each and are rebuilt/pulled when needed
           f"if command -v docker >/dev/null && [ -n {img} ]; then k=$( (docker ps -q | xargs -r docker inspect -f '{{.Image}}'; "
           f"[ -n {img} ] && docker image inspect -f '{{{{.Id}}}}' {img}) 2>/dev/null); "
           "for i in $(docker images -q --no-trunc | sort -u); do echo \"$k\" | grep -q \"$i\" || docker rmi -f $i >/dev/null 2>&1; done; "
           "docker image prune -f >/dev/null 2>&1; fi; true")
    r = host(cmd, 1800)
    if r.returncode:
        log(f"deep clean rc {r.returncode}: {(r.stderr or '').strip()[-200:]}")
    reset_container()


def reset_container() -> None:
    """The container has no mounts, so everything a job writes (style downloads, stems, caches) stays in its writable
    layer for good. A deep clean drops that layer by recreating the container from the image (GcpBackend._container
    runs `docker run` when the container is gone). Only above CONTAINER_RW_GB; the worker is idle during a deep clean."""
    if not hasattr(BE, "_container") or not getattr(BE, "image", ""):
        return   # no GCP_IMAGE in this process (e.g. the clean CLI without the unit's env): never remove what we can't recreate
    try:
        r = host("docker container inspect -s -f '{{.SizeRw}}' lf-render 2>/dev/null", 60)
        gb = int(r.stdout.strip() or 0) / 1e9
    except (ValueError, subprocess.SubprocessError, OSError):
        return
    if gb < CONTAINER_RW_GB:
        return
    host("docker rm -f lf-render >/dev/null 2>&1; true", 300)
    BE._container()
    log(f"deep clean: recreated lf-render, writable layer was {gb:.1f} GB")


class DiskFull(RuntimeError):
    pass


def disk_guard(j: dict):
    """Before the push: under MIN_FREE_GB run the deep clean; still under FAIL_FREE_GB: DiskFull (job fails, no retry)."""
    gb = free_gb()
    if gb is None or gb >= MIN_FREE_GB:
        record_disk(gb)
        return
    log(f"{j['id']}: {gb:.0f} GB free (< {MIN_FREE_GB:.0f}), deep clean")
    deep_clean(job_dirs(j))
    gb2 = free_gb()
    record_disk(gb2)
    log(f"{j['id']}: deep clean {gb:.0f} -> {gb2 if gb2 is None else round(gb2)} GB free")
    if gb2 is not None and gb2 < FAIL_FREE_GB:
        msg = f"worker disk full: {gb2:.0f} GB free after a deep clean (need {FAIL_FREE_GB:.0f})"
        notify(f"GCP worker {BE.name}: {msg}. Job {j['id']} failed; the worker is paused 60 min. "
               "Rebuild: docs/ops/gcp-burst-workers.md.")
        raise DiskFull(msg)


class Activity:
    """Last time the job showed life: new log bytes or a changed .progress.json (watchdog input)."""
    def __init__(self):
        self.t = time.time()
        self.sig = None

    def touch(self, sig=None):
        if sig is None or sig != self.sig:
            self.sig = sig
            self.t = time.time()


def mirror_progress(j: dict, stop: threading.Event, act: Activity):
    """Copy .progress.json back every 10 s so the dashboard shows the remote job live."""
    for d in job_dirs(j):
        dst = ROOT / d / ".progress.json"
        while not stop.wait(10):
            try:
                r = ssh(f"cat /root/longform/{shlex.quote(d)}/.progress.json", timeout=30)
            except subprocess.TimeoutExpired:
                continue
            if r.returncode == 0 and r.stdout.strip().startswith("{"):
                try:
                    rec = json.loads(r.stdout)
                    act.touch(("p", rec.get("updated"), rec.get("done"), rec.get("frac")))
                    rec["remote"] = BE.name
                    tmp = dst.with_suffix(".tmp")
                    tmp.write_text(json.dumps(rec))
                    tmp.replace(dst)
                except (ValueError, OSError):
                    pass
        break  # one folder per job


def kill_remote(j: dict, argv: list[str]):
    """The job runs under setsid: kill its whole session (node, ffmpeg, chromium children included)."""
    pat = shlex.quote(" ".join(map(str, argv[:4])))
    ssh(f"for p in $(pgrep -f {pat}); do pkill -TERM -s $(ps -o sid= -p $p | tr -d ' '); done; sleep 5; "
        f"for p in $(pgrep -f {pat}); do pkill -KILL -s $(ps -o sid= -p $p | tr -d ' '); done", timeout=60)


def run(j: dict):
    """_run() with a heartbeat thread: ensure_up/push/pull/render_check can take many minutes without a loop beat, and
    the router (REMOTE_BEAT_MAX_S) and the RunPod reaper read silence as a dead worker."""
    stop = threading.Event()

    def pulse():
        while not stop.wait(20):
            if DOWN_UNTIL > time.time():
                continue      # marked down: the single mark_down beat carries the reason; do not overwrite it
            try:
                beat(job=j["id"])
            except Exception:
                pass
    th = threading.Thread(target=pulse, daemon=True)
    th.start()
    try:
        return _run(j)
    finally:
        setup_end()
        stop.set()


def _run(j: dict):
    logf = ROOT / j["log"]
    logf.parent.mkdir(parents=True, exist_ok=True)
    narr = is_narration(j)
    argv = list(j["argv"])
    with open(logf, "a") as out:
        out.write(f"=== {rq.ts()} remote ({BE.name}): {' '.join(argv)[:300] if argv else j['kind']}\n")
        out.flush()
        try:
            setup_begin(j)      # 12 Dec 2026: cancel and the wall-clock cap are checked all through setup
            check_setup("before the machine start")
            t0 = time.time()
            BE.ensure_up()
            check_setup("after the machine start")
            setup_begin(j)      # restart the clock now the machine is up: boot time does not count against the cap
            rq.update(j["id"], machine_ready_s=round(time.time() - t0, 1), machine=getattr(BE, "label", BE.name))
            disk_guard(j)
            if narr:
                _, argv = narration_spec(j)
            if hasattr(BE, "argv"):
                argv = BE.argv(j, argv)
            t0 = time.time()
            try:
                push(j)
            finally:
                for f in (ROOT / d for d in job_dirs(j)):
                    for sp in f.glob(".narrate-*.json"):
                        sp.unlink(missing_ok=True)   # the copy went up with the folder
            rq.update(j["id"], sync_up_s=round(time.time() - t0, 1))
            check_setup("before starting the remote command")
            setup_end()
        except SetupCancelled as e:
            setup_end()
            out.write(f"=== {rq.ts()} {e}\n")
            log(f"{j['id']}: {e}")
            done = finish(j, "cancelled", -1, "cancelled during remote setup")
            BE.job_done(done)
            after(done)
            return
        except DiskFull as e:
            setup_end()
            out.write(f"=== {rq.ts()} {e}\n")
            done = finish(j, "failed", 1, str(e))
            mark_down(str(e), 60)
            BE.job_done(done)
            after(done)
            return
        except Exception as e:
            # machine would not start or sync (Spot stockout, no GPU in stock, quota, cap): not the job's fault. Back in
            # the queue without using a try; this worker is marked down so others take the job meanwhile.
            out.write(f"=== {rq.ts()} remote setup failed: {e}\n")
            # a deterministic failure (e.g. rsync of the code) would loop forever: count setup failures apart from the
            # job's tries and close it after SETUP_MAX
            setup_end()
            meta = dict((rq.get(j["id"]) or {}).get("meta") or {})
            n = meta.get("setup_tries", 0) + 1
            meta["setup_tries"] = n
            if isinstance(e, SetupTimeout):     # 12 Dec 2026: a stalled setup is retried a few times, then the job fails
                meta["setup_timeouts"] = meta.get("setup_timeouts", 0) + 1
            rq.update(j["id"], meta=meta)
            if isinstance(e, SetupTimeout) and meta["setup_timeouts"] >= SETUP_TIMEOUT_MAX:
                done = finish(j, "failed", 1, f"remote setup stalled {meta['setup_timeouts']} times: {str(e)[:200]}")
                log(f"{j['id']}: failed, remote setup stalled {meta['setup_timeouts']} times: {e}")
                mark_down(str(e))
                BE.job_done(done)
                after(done)
                return
            if n >= SETUP_MAX:
                done = finish(j, "failed", 1, f"remote setup failed {n} times: {str(e)[:200]}")
                log(f"{j['id']}: failed, remote setup failed {n} times: {e}")
                mark_down(str(e))
                BE.job_done(done)
                after(done)
                return
            r = rq.requeue(j["id"], note=f"remote setup failed: {str(e)[:200]}", count=False)
            if r.get("status") == "cancelled":
                log(f"{j['id']}: cancelled (setup failed after cancel was requested)")
                BE.job_done(r)
                after(r)
                return
            mark_down(str(e))
            return
        env = {**BASE_ENV, **BE.env, **(j.get("env") or {}), **BE.force_env}
        remote_cmd = ("cd /root/longform && exec env " + " ".join(f"{k}={shlex.quote(str(v))}" for k, v in env.items())
                      + " setsid -w " + " ".join(shlex.quote(str(a)) for a in argv))
        # -w: setsid forks when the shell leads its process group; without it ssh returned setsid's 0, not the job's
        p = subprocess.Popen(BE.ssh_base() + [remote_cmd], stdout=out, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True)
        rq.update(j["id"], remote_pid=p.pid)
        stop, act = threading.Event(), Activity()
        th = threading.Thread(target=mirror_progress, args=(j, stop, act), daemon=True)
        th.start()
        cancelled, stalled = False, ""
        stall_s = _by_kind(STALL_MIN, j["kind"]) * 60
        max_s = _by_kind(MAX_H, j["kind"]) * 3600
        t_start = time.time()
        while p.poll() is None:
            time.sleep(3)
            beat(job=j["id"])
            try:
                act.touch(("l", logf.stat().st_size))
            except OSError:
                pass
            if (rq.get(j["id"]) or {}).get("cancel_requested") and not cancelled:
                log(f"{j['id']}: cancel requested, stopping remote job")
                kill_remote(j, argv)
                cancelled = True
            elif not stalled and time.time() - act.t > stall_s:
                stalled = f"no log output or progress for {stall_s // 60} min"
            elif not stalled and time.time() - t_start > max_s:
                stalled = f"ran longer than {max_s // 3600} h"
            if stalled and not cancelled:
                log(f"{j['id']}: watchdog: {stalled}; killing it")
                out.write(f"=== {rq.ts()} watchdog: {stalled}; killing the job\n")
                out.flush()
                kill_remote(j, argv)
                try:
                    p.wait(60)
                except subprocess.TimeoutExpired:
                    p.kill()
                break
        stop.set()
        rc = p.returncode if p.returncode is not None else -9
        t0 = time.time()
        alive = BE.alive()
        if alive and rc == 255 and not cancelled and not stalled:
            # SSH dropped but the machine is up: the setsid job may still be writing. Kill it before the pull and the
            # requeue, or the next claim pushes --delete into the folder under a live render.
            try:
                kill_remote(j, argv)
            except Exception as e:
                log(f"{j['id']}: kill_remote after SSH drop failed: {e}")
        pulled = pull(j) if alive else False
        rq.update(j["id"], sync_down_s=round(time.time() - t0, 1))
        j = {**j, **(rq.get(j["id"]) or {})}
        out.write(f"=== {rq.ts()} remote finished ({rc}), outputs {'copied back' if pulled else 'NOT copied back'}\n")
        check = None
        if pulled and rc == 0 and not cancelled and not stalled:
            check = render_check(j, out)
    if cancelled:
        done = finish(j, "cancelled", rc, "")
    elif stalled:
        return requeue_or_fail(j, f"watchdog: {stalled}")
    elif rc == 255 or not alive:      # SSH lost, machine preempted or deleted
        return requeue_or_fail(j, f"machine lost or SSH dropped (rc {rc})")
    elif rc == 0 and not pulled:
        return requeue_or_fail(j, "job ok but copying outputs back failed")
    elif rc == 0 and check and not check.get("ok"):
        done = finish(j, "failed", 1, "output check failed: " + "; ".join(check.get("errors", []))[:300])
    else:
        done = finish(j, "ok" if rc == 0 else "failed", rc, "")
    if pulled:
        try:
            cleanup_remote(j)
        except Exception as e:
            log(f"cleanup failed: {e}")
    if alive:
        record_disk(free_gb())
    BE.job_done(done)
    log(f"{j['id']}: {done['status']} ({rc})")
    after(done)


def finish(j: dict, status: str, rc: int, note: str) -> dict:
    """Close the job. Narration goes through macnarr.done(), which also queues the build waiting for the voice."""
    if is_narration(j):
        from pipeline import macnarr
        if status != "cancelled":
            macnarr.done(j["id"], 0 if status == "ok" else (rc or 1), note, notify=macnarr._notify)
        else:
            rq.update(j["id"], status="cancelled", rc=rc, ended=rq.ts())
        return rq.get(j["id"]) or j
    return rq.update(j["id"], status=status, rc=rc, ended=rq.ts(), **({"note": note} if note else {}))


def render_check(j: dict, out) -> dict | None:
    """tools/render_check.py on the outputs this job wrote (server side, after the pull). None: nothing to check."""
    try:
        import render_check as rc
        res = rc.check_job(j)
    except Exception as e:
        out.write(f"=== render_check error (not counted against the job): {e}\n")
        return None
    if res:
        out.write(f"=== render_check: {'ok' if res.get('ok') else 'FAILED'} {json.dumps(res)[:1500]}\n")
        rq.update(j["id"], check=res)
    return res


def requeue_or_fail(j: dict, why: str):
    tries = ((rq.get(j["id"]) or {}).get("meta") or {}).get("remote_tries", 0)
    if tries + 1 >= MAX_TRIES:
        done = finish(j, "failed", -1, f"remote: {why} ({tries + 1} tries)")
        log(f"{j['id']}: failed after {tries + 1} remote tries: {why}")
        BE.job_done(done)
        after(done)
    else:
        r = rq.requeue(j["id"], note=f"remote: {why}")
        if r.get("status") == "cancelled":      # 12 Dec 2026: cancel_requested wins over a retry
            log(f"{j['id']}: cancelled, not requeued ({why})")
            BE.job_done(r)
            after(r)
            return
        log(f"{j['id']}: back in the queue: {why}")
        BE.job_done(j)


def after(job: dict):
    try:
        import renderq_worker
        renderq_worker.after(job)
    except Exception:
        traceback.print_exc()


def job_argv(j: dict) -> list[str]:
    """The argv a job ran with on the machine (kill_remote matches on its first 4 words), without side effects."""
    if is_narration(j):
        argv = [".venv/bin/python", "-u", "-m", "pipeline.narrate_job"]
    else:
        argv = list(j.get("argv") or [])
    if hasattr(BE, "argv"):
        try:
            argv = BE.argv(j, argv)
        except Exception:
            pass
    return argv


def recover():
    """Jobs this worker left running when it died go back in the queue (the remote side resumes). Not counted as a try
    (a systemd restart is not the job's fault). A still-running remote session is killed first when the machine is
    reachable, so the re-claimed job does not share its folder with an old render. Never raises."""
    for j in rq.load()["jobs"]:
        if j["status"] == "running" and j.get("remote") == BE.name:
            try:
                if BE.alive():
                    argv = job_argv(j)
                    if argv:
                        if getattr(BE, "ip", 1) is None:    # GCP: the ip is only known after ensure_up()
                            BE.ip = BE.gcloud("compute", "instances", "describe", BE.instance, f"--zone={BE.zone}",
                                              "--format=value(networkInterfaces[0].accessConfigs[0].natIP)")
                        modes = ["docker", "native"] if getattr(BE, "image", "") and hasattr(BE, "mode") else [None]
                        for m in modes:
                            if m:
                                BE.mode = m
                            try:
                                kill_remote(j, argv)
                            except Exception as e:
                                log(f"{j['id']}: recover kill ({m or 'default'}) failed: {e}")
            except Exception as e:
                log(f"{j['id']}: recover: machine not reachable, nothing killed: {e}")
            try:
                # 12 Dec 2026: requeue() ends a job with cancel_requested as cancelled (never claimed again)
                r = rq.requeue(j["id"], note="remote worker restarted", count=False)
                if r.get("status") == "cancelled":
                    log(f"{j['id']}: cancelled (cancel was requested; worker restarted)")
                else:
                    log(f"{j['id']}: back in the queue (worker restarted)")
            except Exception as e:
                log(f"{j['id']}: recover requeue failed: {e}")


DOWN_MIN = int(os.environ.get("REMOTE_DOWN_MIN", os.environ.get("GCP_DOWN_MIN", "20")))
DOWN_UNTIL = 0.0


def mark_down(why: str, minutes: int | None = None):
    """Stop claiming for DOWN_MIN minutes; the heartbeat's down_until tells the router to send jobs elsewhere."""
    global DOWN_UNTIL
    m = minutes or DOWN_MIN
    DOWN_UNTIL = time.time() + m * 60
    log(f"marked down for {m} min: {why[:200]}")
    beat(down=why[:200])


_BEAT_LOCK = threading.Lock()   # run()'s heartbeat thread and the main loop both beat


def beat(**kv):
    with _BEAT_LOCK:
        _beat(**kv)


def drain_file(name: str) -> Path:
    return rq.QDIR / f"drain-{name}.json"


def draining(name: str) -> dict | None:
    """The drain record when one is set and not expired: the worker finishes its job but claims no new one."""
    f = drain_file(name)
    try:
        d = json.loads(f.read_text())
    except (OSError, ValueError):
        return None
    if time.time() > d.get("until", 0):
        f.unlink(missing_ok=True)
        return None
    return d


def _beat(**kv):
    hb = rq.QDIR / f"worker-{BE.name}.json"
    tmp = hb.with_suffix(".tmp")
    rec = {"pid": os.getpid(), "at": rq.ts(), "remote": BE.name, "instance": getattr(BE, "instance", ""),
           "kind": BE.kind, "caps": sorted(BE.caps), **kv}
    down = DOWN_UNTIL
    if (dr := draining(BE.name)) and not kv.get("job"):
        down = max(down, dr["until"])   # draining and idle: the router treats it as down, so others may take jobs
        rec["drain"] = dr.get("why", "drain")
    if down > time.time():
        rec["down_until"] = rq.ts(rq.datetime.fromtimestamp(down))
    tmp.write_text(json.dumps(rec))
    tmp.replace(hb)


def claim_job() -> dict | None:
    """rq.claim_remote, plus the backend's own filter: a backend with accepts(job) (tools/renderq_runpod.py: paid
    credit, production kinds only) never claims other jobs. Same selection as renderq.claim_remote otherwise."""
    if not hasattr(BE, "accepts"):
        return rq.claim_remote(BE.name, BE.caps)
    with rq._locked() as d:
        rq.settle_cancelled(d)      # 12 Dec 2026: ordered() skips cancel_requested; this closes them
        busy = rq._busy(d)
        q = [x for x in rq.ordered(d) if (x["channel"], x["video"]) not in busy
             and rq.remote_ok_for(x, BE.name, BE.caps) and BE.accepts(x)]
        if not q:
            return None
        j = next(x for x in d["jobs"] if x["id"] == q[0]["id"])
        j.update(status="running", started=rq.ts(), front=None, remote=BE.name, pid=None, worker_pid=None)
        if not j["kind"].startswith(rq.MAC_KINDS):
            d["last_channel"] = j["channel"]
        return dict(j)


def main(backend, once: bool = False):
    global BE
    BE = backend
    recover()
    log("remote worker up, caps " + ",".join(sorted(BE.caps)))
    idle_since = time.time()
    while True:
        job = None
        if DOWN_UNTIL > time.time():
            beat(idle=True)
            # 12 Dec 2026: marked down after a failed setup, the machine still goes idle: a RunPod pod nobody uses
            # must be deleted, not billed until the down period ends
            if idle_since and time.time() - idle_since > BE.idle_min * 60:
                try:
                    BE.idle()
                except Exception as e:
                    log(f"idle stop failed: {e}")
                idle_since = 0
            time.sleep(15)
            continue
        if draining(BE.name):   # set by `clean --deep` (tools/renderq_remote.py clean_cli): no new claims
            beat(idle=True)
            time.sleep(15)
            continue
        why = BE.can_claim()
        if why is not True:
            mark_down(str(why), 10)
            continue
        try:
            job = claim_job()
        except Exception:
            traceback.print_exc()
        if job:
            log(f"{job['id']}: start {job['title']}")
            beat(job=job["id"])
            try:
                run(job)
            except Exception as e:
                traceback.print_exc()
                requeue_or_fail(job, f"worker error: {e}")
            idle_since = time.time()
            continue
        if once:
            return
        beat(idle=True)
        if idle_since and time.time() - idle_since > BE.idle_min * 60:
            try:
                BE.idle()
            except Exception as e:
                log(f"idle stop failed: {e}")
            idle_since = 0   # checked once; the next job resets it
        time.sleep(15)


def clean_cli(a):
    """`clean [--deep] [--drain-wait MIN]`: for ops (weekly) and by hand; without --deep it only records free space.
    Never starts the VM. With --deep it sets a drain flag (drain-<worker>.json) so the worker claims nothing new,
    waits up to --drain-wait minutes for the running job to end, cleans, then clears the flag (also on error)."""
    global BE
    be = BE = GcpBackend(a.config, a.instance, a.zone)
    if not be.image:   # the worker unit sets GCP_IMAGE; the ops task / a shell does not
        m = re.search(r"GCP_IMAGE=(\S+)", Path("/etc/systemd/system/render-worker-gcp@.service").read_text()
                      if Path("/etc/systemd/system/render-worker-gcp@.service").exists() else "")
        be.image = m.group(1) if m else ""

    def busy():
        return [x["id"] for x in rq.load()["jobs"] if x["status"] == "running" and x.get("remote") == be.name]

    if be.vm_status() != "RUNNING":
        print("clean: VM is not running; skipped (a stopped VM only costs disk)")
        return 0
    df = drain_file(be.name)
    if a.deep:
        df.write_text(json.dumps({"why": "deep clean", "at": rq.ts(), "until": time.time() + (a.drain_wait + 30) * 60}))
        print(f"clean: drain set on {be.name}; waiting up to {a.drain_wait} min for the running job")
    try:
        deadline = time.time() + (a.drain_wait if a.deep else 0) * 60
        while busy() and time.time() < deadline:
            time.sleep(30)
        if a.deep and not busy():
            time.sleep(20)   # a claim that raced the flag shows up as running within a loop turn
        if b := busy():
            print(f"clean: job {b[0]} is running on {be.name}; skipped")
            return 0
        be.ip = be.gcloud("compute", "instances", "describe", be.instance, f"--zone={be.zone}",
                          "--format=value(networkInterfaces[0].accessConfigs[0].natIP)")
        before = free_gb()
        if a.deep:
            deep_clean([])
        after_gb = free_gb()
        record_disk(after_gb, alert=False)
        print(f"clean: free {before} -> {after_gb} GB")
        return 0
    finally:
        if a.deep:
            df.unlink(missing_ok=True)
            print(f"clean: drain cleared on {be.name}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "clean":
        ap = argparse.ArgumentParser(prog="renderq_remote.py clean")
        ap.add_argument("clean")
        ap.add_argument("--config", default="lf-render-1")
        ap.add_argument("--instance", default="lf-worker-1")
        ap.add_argument("--zone", default="us-central1-a")
        ap.add_argument("--deep", action="store_true")
        ap.add_argument("--drain-wait", type=int, default=90, help="minutes to wait for the running job (with --deep)")
        sys.exit(clean_cli(ap.parse_args()))
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, help="gcloud configuration (one per GCP account)")
    ap.add_argument("--instance", default="lf-worker-1")
    ap.add_argument("--zone", default="us-central1-a")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    main(GcpBackend(a.config, a.instance, a.zone), a.once)

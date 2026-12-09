#!/usr/bin/env python3
"""Remote render worker: a second consumer of the render queue (pipeline/renderq.py) that runs pure render jobs
(renderq.remote_safe: render:*, style-sample) on a GCP Spot VM, next to the local render-worker.

One process per VM: systemd unit render-worker-gcp@<gcloud configuration>.service (tools/server/render-worker-gcp@.service).
Setup of the VM: tools/server/gcp-worker-setup.sh. Plan and guardrails: docs/ops/gcp-burst-workers.md.

Per job: start the VM if stopped, rsync code + Lemo-Opuscar + the job's folder up, run the job's argv over SSH (log
streamed to logs/queue/<id>.log, .progress.json mirrored back for the dashboard), rsync the folder back. A preempted
VM or lost SSH puts the job back in the queue (renders resume from finished chunks); after 3 tries it fails. The VM
stops after IDLE_MIN idle minutes. Never takes /tmp/longform-daily.lock (that is the local worker's). The VM never
gets .env, tokens or client secrets, never uploads and never touches gates beyond reading them.

  python tools/renderq_remote.py --config lf-render-1 [--instance lf-worker-1] [--zone us-central1-a]
  python tools/renderq_remote.py --config lf-render-1 --once     run until the queue has no remote-safe job, then exit
"""
from __future__ import annotations

import argparse
import json
import os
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
KEY = Path(os.environ.get("GCP_SSH_KEY", "/root/.ssh/gcp_lf"))
IDLE_MIN = int(os.environ.get("GCP_IDLE_MIN", "15"))
MAX_TRIES = 3
REMOTE_ENV = {"VENC": "libx264", "WORKERS": os.environ.get("GCP_WORKERS", "7"), "LIB": str(LIB),
              "LEMO_LIB": str(LIB), "HOME": "/root", "PATH": "/root/.local/bin:/usr/local/bin:/usr/bin:/bin"}
# never leaves the render server: secrets, other videos, logs, big local-only folders
CODE_EXCLUDES = [".git/", ".venv/", "__pycache__/", "logs/", ".env", ".env.*", "client_secret*.json", "token*.json",
                 "token*.bak", "*-auth.json", "channels/*/videos/", "channels/_samples/", "graphify-out/", "handoff/",
                 "samples/", "reports/", "exports/", "*.pyc"]


def log(msg: str):
    print(f"{rq.ts()} [{ARGS.config}] {msg}", flush=True)


def gcloud(*a, check=True, capture=True) -> str:
    r = subprocess.run(["gcloud", f"--configuration={ARGS.config}", "--quiet", *a],
                       capture_output=capture, text=True, timeout=600)
    if check and r.returncode:
        raise RuntimeError(f"gcloud {' '.join(a)}: {(r.stderr or '').strip()[-400:]}")
    return (r.stdout or "").strip()


def vm_status() -> str:
    return gcloud("compute", "instances", "describe", ARGS.instance, f"--zone={ARGS.zone}",
                  "--format=value(status)", check=False) or "UNKNOWN"


def vm_ip() -> str:
    return gcloud("compute", "instances", "describe", ARGS.instance, f"--zone={ARGS.zone}",
                  "--format=value(networkInterfaces[0].accessConfigs[0].natIP)")


def ssh_base(ip: str) -> list[str]:
    return ["ssh", "-i", str(KEY), "-o", "StrictHostKeyChecking=accept-new", "-o", "UserKnownHostsFile=/root/.ssh/known_hosts_gcp",
            "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=20", "-o", "ServerAliveCountMax=6", f"root@{ip}"]


def ensure_up() -> str:
    st = vm_status()
    if st in ("TERMINATED", "STOPPED", "SUSPENDED"):
        log(f"starting VM ({st})")
        gcloud("compute", "instances", "start", ARGS.instance, f"--zone={ARGS.zone}")
    elif st == "STOPPING":
        time.sleep(30)
        return ensure_up()
    ip = vm_ip()
    for _ in range(40):
        if subprocess.run(ssh_base(ip) + ["true"], capture_output=True, timeout=60).returncode == 0:
            return ip
        time.sleep(6)
    raise RuntimeError(f"VM {ARGS.instance} not reachable over SSH at {ip}")


def rsync(src: str, dst: str, ip: str, extra: list[str] | None = None) -> int:
    e = " ".join(shlex.quote(x) for x in ssh_base(ip)[:-1])
    cmd = ["rsync", "-az", "--partial", "-e", e, *(extra or []), src, dst]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=7200).returncode


# outputs every build rebuilds from scratch: never uploaded (saves ~7 GB per Fallen Crowns job). picture.mp4 is FC's
# intermediate (build.py re-concatenates it from chunks/ when missing); it is not copied back either, and the server's
# old copy is removed after a remote job, so a later local run can't mux a stale picture over new chunks.
# M2M: review/ (old Telegram review copies), render/joined.mp4 + render/chNN.mp4 (the run.py draft; iso builds never
# read them; render/mix stays, mix.py works there).
PUSH_EXCLUDES = ["/final.mp4", "/picture.mp4", "/final_iso.mp4", "/*.prelimit.mp4", "/iso/*.prelimit.mp4", "/backup_*",
                 "/iso/backup_*", "/iso/preview_*.mp4", "/review/", "/render/joined.mp4", "/render/ch*.mp4"]
PULL_EXCLUDES = ["/picture.mp4"]
KEEP_DIRS = int(os.environ.get("GCP_KEEP_DIRS", "2"))   # video folders kept on the VM (100 GB disk; one FC video ~11 GB)


def job_dirs(j: dict) -> list[str]:
    """Repo-relative folders a job reads and writes."""
    if j["kind"].startswith("style-sample"):
        return [f"channels/_samples/styles/{j['video'].removeprefix('style-')}"]
    if j.get("video"):
        return [f"channels/{j['channel']}/videos/{j['video']}"]
    return []


def push(j: dict, ip: str):
    ex = [x for p in CODE_EXCLUDES for x in ("--exclude", p)]
    if rsync(f"{ROOT}/", f"root@{ip}:/root/longform/", ip, ["--delete", *ex]):
        raise RuntimeError("rsync of the code to the VM failed")
    if rsync(f"{LIB}/", f"root@{ip}:{LIB}/", ip, ["--exclude", ".git/"]):
        raise RuntimeError("rsync of Lemo-Opuscar to the VM failed")
    if Path("/opt/ffmpeg7").is_dir():   # static ffmpeg 7 for the library's mux.sh (style jobs put it first on PATH)
        if rsync("/opt/ffmpeg7/", f"root@{ip}:/opt/ffmpeg7/", ip):
            raise RuntimeError("rsync of /opt/ffmpeg7 to the VM failed")
    for d in job_dirs(j):
        if (ROOT / d).exists():
            subprocess.run(ssh_base(ip) + [f"mkdir -p /root/longform/{shlex.quote(d)}"], timeout=60)
            ex = ["--delete", "--exclude", ".progress.json", *[x for p in PUSH_EXCLUDES for x in ("--exclude", p)]]
            if rsync(f"{ROOT / d}/", f"root@{ip}:/root/longform/{d}/", ip, ex):
                raise RuntimeError(f"rsync of {d} to the VM failed")


GATE_FILES = ("gates.json", "state.json")   # pipeline/gates.py stores; Shubham may approve in Telegram mid-render


def pull(j: dict, ip: str) -> bool:
    """Copy the job's folder back. Media and outputs: VM wins. Gate stores (gates.json, state.json) are merged, never
    copied over, so a gate approved or a note added on the server while the VM rendered is kept."""
    ok = True
    for d in job_dirs(j):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
        ex = ["--exclude", ".progress.json", *[x for g in GATE_FILES for x in ("--exclude", g)],
              *[x for p in PULL_EXCLUDES for x in ("--exclude", p)]]
        res = rsync(f"root@{ip}:/root/longform/{d}/", f"{ROOT / d}/", ip, ex)
        ok &= res == 0
        if res == 0:
            (ROOT / d / "picture.mp4").unlink(missing_ok=True)   # stale next to the VM's new chunks; rebuilt when needed
        tmp = ROOT / "logs" / "queue" / f".pull-{j['id']}"
        tmp.mkdir(parents=True, exist_ok=True)
        for g in GATE_FILES:
            (tmp / g).unlink(missing_ok=True)
            if rsync(f"root@{ip}:/root/longform/{d}/{g}", f"{tmp}/{g}", ip) == 0 and (tmp / g).exists():
                try:
                    merge_gate_file(ROOT / d / g, tmp / g)
                except Exception as e:
                    log(f"{j['id']}: merge of {g} failed, server copy kept: {e}")
        for f in tmp.glob("*"):
            f.unlink()
        tmp.rmdir()
    return ok


def merge_gate_file(local: Path, remote: Path):
    """Server copy is the base. gates.py keys (gates, approvals, pause, topic) always come from the server; the VM adds
    what renders write: FC last_render, M2M pipeline progress (done, durations ...), and new log lines."""
    from pipeline.gates import GATE_KEYS
    vm = json.loads(remote.read_text())
    if not local.exists():
        out = vm
    else:
        srv = json.loads(local.read_text())
        if local.name == "gates.json":      # FC: the whole file is the gate store; renders only set last_render
            out = dict(srv)
            if "last_render" in vm:
                out["last_render"] = vm["last_render"]
        else:                               # M2M state.json: pipeline keys from the VM, gate keys from the server
            out = {k: v for k, v in vm.items() if k not in GATE_KEYS}
            out.update({k: srv[k] for k in GATE_KEYS if k in srv})
        if isinstance(srv.get("log"), list) or isinstance(vm.get("log"), list):
            known = list(srv.get("log") or [])
            out["log"] = known + [l for l in (vm.get("log") or []) if l not in set(known)]
    t = local.with_suffix(".merge.tmp")
    t.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    t.replace(local)


def cleanup_vm(j: dict, ip: str):
    """Keep the KEEP_DIRS most recently used video folders on the VM, delete older ones (they are re-pushed if needed)."""
    vids = [d for d in job_dirs(j) if d.startswith("channels/") and "/videos/" in d]
    if not vids:
        return
    sf = rq.QDIR / f"vm-{ARGS.config}-dirs.json"
    try:
        recent = json.loads(sf.read_text())
    except (ValueError, OSError):
        recent = []
    recent = [d for d in recent if d not in vids] + vids
    old, recent = recent[:-KEEP_DIRS], recent[-KEEP_DIRS:]
    for d in old:
        r = subprocess.run(ssh_base(ip) + [f"rm -rf /root/longform/{shlex.quote(d)}"], capture_output=True, timeout=300)
        log(f"VM cleanup: removed {d}" + ("" if r.returncode == 0 else f" (rc {r.returncode})"))
    sf.write_text(json.dumps(recent))
    try:
        free = subprocess.run(ssh_base(ip) + ["df -BG --output=avail / | tail -1"], capture_output=True, text=True,
                              timeout=60).stdout.strip()
        log(f"VM disk free: {free}")
    except Exception:
        pass


def mirror_progress(j: dict, ip: str, stop: threading.Event):
    """Copy .progress.json back every 10 s so the dashboard shows the remote render live."""
    for d in job_dirs(j):
        dst = ROOT / d / ".progress.json"
        while not stop.wait(10):
            r = subprocess.run(ssh_base(ip) + [f"cat /root/longform/{shlex.quote(d)}/.progress.json"],
                               capture_output=True, text=True, timeout=30)
            if r.returncode == 0 and r.stdout.strip().startswith("{"):
                try:
                    rec = json.loads(r.stdout)
                    rec["remote"] = ARGS.config
                    tmp = dst.with_suffix(".tmp")
                    tmp.write_text(json.dumps(rec))
                    tmp.replace(dst)
                except (ValueError, OSError):
                    pass
        break  # one folder per job


def run(j: dict):
    logf = ROOT / j["log"]
    logf.parent.mkdir(parents=True, exist_ok=True)
    with open(logf, "a") as out:
        out.write(f"=== {rq.ts()} remote ({ARGS.config}/{ARGS.instance}): {' '.join(j['argv'])[:300]}\n")
        out.flush()
        try:
            ip = ensure_up()
            t0 = time.time()
            push(j, ip)
            rq.update(j["id"], sync_up_s=round(time.time() - t0, 1))
        except Exception as e:
            # VM would not start or sync (Spot stockout, quota, billing): not the job's fault. Back in the queue
            # without using a try, and this worker is marked down so the local worker takes remote-safe jobs.
            out.write(f"=== {rq.ts()} remote setup failed: {e}\n")
            rq.requeue(j["id"], note=f"remote setup failed: {str(e)[:200]}", count=False)
            mark_down(str(e))
            return
        env = {**REMOTE_ENV, **(j.get("env") or {})}
        remote_cmd = ("cd /root/longform && exec env " + " ".join(f"{k}={shlex.quote(str(v))}" for k, v in env.items())
                      + " setsid -w " + " ".join(shlex.quote(str(a)) for a in j["argv"]))
        # -w: setsid forks when the shell leads its process group; without it ssh returned setsid's 0, not the job's
        # the argv may name the local venv; the VM has its own at the same path
        p = subprocess.Popen(ssh_base(ip) + [remote_cmd], stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True)
        rq.update(j["id"], remote_pid=p.pid)
        stop = threading.Event()
        th = threading.Thread(target=mirror_progress, args=(j, ip, stop), daemon=True)
        th.start()
        cancelled = False
        while p.poll() is None:
            time.sleep(3)
            beat(job=j["id"])   # keeps renderq.remote_available() true through long renders
            if (rq.get(j["id"]) or {}).get("cancel_requested") and not cancelled:
                log(f"{j['id']}: cancel requested, stopping remote job")
                # the job runs under setsid: kill its whole session (node, ffmpeg, chromium children included)
                pat = shlex.quote(" ".join(map(str, j["argv"][:3])))
                subprocess.run(ssh_base(ip) + [f"for p in $(pgrep -f {pat}); do pkill -TERM -s $(ps -o sid= -p $p | tr -d ' '); done"],
                               capture_output=True, timeout=30)
                cancelled = True
        stop.set()
        rc = p.returncode
        t0 = time.time()
        pulled = pull(j, ip) if vm_status() == "RUNNING" else False
        rq.update(j["id"], sync_down_s=round(time.time() - t0, 1))
        j = {**j, **(rq.get(j["id"]) or {})}
        out.write(f"=== {rq.ts()} remote finished ({rc}), outputs {'copied back' if pulled else 'NOT copied back'}\n")
    if cancelled:
        done = rq.update(j["id"], status="cancelled", rc=rc, ended=rq.ts())
    elif rc == 255 or vm_status() != "RUNNING":   # SSH lost or VM preempted
        return requeue_or_fail(j, f"VM preempted or SSH lost (rc {rc})")
    elif rc == 0 and not pulled:
        return requeue_or_fail(j, "render ok but copying outputs back failed")
    else:
        done = rq.update(j["id"], status="ok" if rc == 0 else "failed", rc=rc, ended=rq.ts())
    if pulled:
        try:
            cleanup_vm(j, ip)
        except Exception as e:
            log(f"VM cleanup failed: {e}")
    log(f"{j['id']}: {done['status']} ({rc})")
    after(done)


def requeue_or_fail(j: dict, why: str):
    tries = ((rq.get(j["id"]) or {}).get("meta") or {}).get("remote_tries", 0)
    if tries + 1 >= MAX_TRIES:
        done = rq.update(j["id"], status="failed", rc=-1, ended=rq.ts(), note=f"remote: {why} ({tries + 1} tries)")
        log(f"{j['id']}: failed after {tries + 1} remote tries: {why}")
        after(done)
    else:
        rq.requeue(j["id"], note=f"remote: {why}")
        log(f"{j['id']}: back in the queue: {why}")


def after(job: dict):
    try:
        import renderq_worker
        renderq_worker.after(job)
    except Exception:
        traceback.print_exc()


def recover():
    """Jobs this worker left running when it died go back in the queue (the VM side resumes)."""
    for j in rq.load()["jobs"]:
        if j["status"] == "running" and j.get("remote") == ARGS.config:
            rq.requeue(j["id"], note="remote worker restarted")
            log(f"{j['id']}: back in the queue (worker restarted)")


DOWN_MIN = int(os.environ.get("GCP_DOWN_MIN", "20"))
DOWN_UNTIL = 0.0


def mark_down(why: str):
    """Stop claiming for DOWN_MIN minutes; the heartbeat's down_until tells renderq.remote_available() to let the
    local worker take remote-safe jobs meanwhile."""
    global DOWN_UNTIL
    DOWN_UNTIL = time.time() + DOWN_MIN * 60
    log(f"marked down for {DOWN_MIN} min: {why[:200]}")
    beat(down=why[:200])


def beat(**kv):
    hb = rq.QDIR / f"worker-{ARGS.config}.json"
    tmp = hb.with_suffix(".tmp")
    rec = {"pid": os.getpid(), "at": rq.ts(), "remote": ARGS.config, "instance": ARGS.instance, **kv}
    if DOWN_UNTIL > time.time():
        rec["down_until"] = rq.ts(rq.datetime.fromtimestamp(DOWN_UNTIL))
    tmp.write_text(json.dumps(rec))
    tmp.replace(hb)


def main():
    recover()
    log("remote render worker up")
    idle_since = time.time()
    while True:
        job = None
        if DOWN_UNTIL > time.time():
            beat(idle=True)
            time.sleep(15)
            continue
        try:
            job = rq.claim_remote(ARGS.config)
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
        if ARGS.once:
            return
        beat(idle=True)
        if idle_since and time.time() - idle_since > IDLE_MIN * 60:
            if vm_status() == "RUNNING":
                log(f"idle {IDLE_MIN} min, stopping VM")
                gcloud("compute", "instances", "stop", ARGS.instance, f"--zone={ARGS.zone}", check=False)
            idle_since = 0   # checked once; the next job resets it
        time.sleep(15)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, help="gcloud configuration (one per GCP account)")
    ap.add_argument("--instance", default="lf-worker-1")
    ap.add_argument("--zone", default="us-central1-a")
    ap.add_argument("--once", action="store_true")
    ARGS = ap.parse_args()
    main()

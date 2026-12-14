#!/usr/bin/env python3
"""RunPod render worker: the render queue's GPU consumer. Runs on the render server (systemd render-worker-runpod);
starts a RunPod pod from the lf-render image only when it has claimed a job, runs jobs on it one after another (the
generic loop in tools/renderq_remote.py), and deletes the pod after idle_min without work.

Caps {"cpu","gpu","webgl","blender","narrate"}: narration (Chatterbox), WebGL/three.js styles (headless Chrome on Vulkan),
Blender. Plain CPU renders only per runpod.json cpu_jobs (renderq.remote_ok_for). Pods: GPUs from runpod.json in order,
community cloud first, at most max_rate $/h, at least min_vcpu vCPUs. Spend is written to the ledger and capped
(tools/runpod_api.py); tools/runpod_reaper.py deletes any lf-rp-* pod this worker lost track of.

  python tools/renderq_runpod.py [--once]
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import renderq_remote as base  # noqa: E402
import runpod_api as rp  # noqa: E402

KEY = os.environ.get("RUNPOD_SSH_KEY", "/root/.runpod/ssh/runpodctl-ssh-key")
PARTS = ["torch-venv", "tts-models", "asr-models", "still-models", "lemo-runtime", "lemo-core"]
# Income plan (docs/income-plan.md, 12 Dec 2026): the RunPod credit (about $5.84 on 12 Dec; all narration stops at zero)
# is for production only. Only these job kinds may claim this worker, and so start a pod. Style samples, style-matrix
# checks, filler, vertical style versions, previews and smoke tests wait for the GCP worker or this server. Widen the
# list only in logs/queue/runpod.json ("allow_kinds": ["narrate:", "music:", ...]), never by editing code.
ALLOWED_KINDS = ("narrate:", "music:")   # narrate:mac (pipeline/macnarr.py queue) and music:gen (pipeline/musicgen.py)
READY_MIN = 35          # a pod must answer on SSH within this (first pull of the image on a new host takes longest)


class RunpodBackend:
    kind = "runpod"
    caps = {"cpu", "gpu", "webgl", "blender", "narrate"}
    force_env = {"LEMO_ANGLE": "vulkan", "PYTHONUTF8": "1", "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}     # headless Chrome on the GPU (the default gl backend loses the context)

    def __init__(self):
        self.name = "runpod"
        self.instance = ""
        self.pod_id = rp.state().get("pod") or None
        self.ip, self.port = None, None
        self.label = "runpod"
        s = rp.settings()
        self.idle_min = int(s["idle_min"])
        self.env = {"WORKERS": str(s["workers"])}
        if self.pod_id:   # a pod from before a worker restart: keep using it if it is still up, else forget it
            p = self._pod()
            ep = rp.ssh_endpoint(p) if p else None
            if not p or p.get("desiredStatus") != "RUNNING" or not ep:
                self._forget("not running after a worker restart")
            else:
                self.ip, self.port = ep
                self.label = f"runpod:{rp.state().get('gpu', '')}"

    def accepts(self, j: dict) -> bool:
        """Claim filter (tools/renderq_remote.claim_job): production kinds only (see ALLOWED_KINDS)."""
        allow = tuple(rp.settings().get("allow_kinds") or ALLOWED_KINDS)
        return j["kind"].startswith(allow)

    # --- machine -------------------------------------------------------------------------------------------------
    def ssh_base(self) -> list[str]:
        return ["ssh", "-i", KEY, "-p", str(self.port), "-o", "StrictHostKeyChecking=no", "-o",
                "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=20", "-o",
                "ServerAliveInterval=20", "-o", "ServerAliveCountMax=6", f"root@{self.ip}"]

    def _pod(self) -> dict | None:
        try:
            return rp.pod(self.pod_id)
        except Exception:
            return None

    def _forget(self, why: str):
        if self.pod_id:
            try:
                rp.terminate(self.pod_id, why)
                base.log(f"pod {self.pod_id} deleted: {why}")
            except Exception as e:
                base.log(f"pod {self.pod_id}: delete failed ({e}); the reaper retries")
        self.pod_id, self.ip, self.port = None, None, None
        rp.save_state(pod=None, gpu=None, ip=None, port=None)

    def ensure_up(self):
        if self.pod_id and self.ip:
            if subprocess.run(self.ssh_base() + ["true"], capture_output=True, timeout=60).returncode == 0:
                return
            self._forget("pod stopped answering on SSH")
        s = rp.settings()
        why = rp.over_cap(s)
        if why:
            raise RuntimeError(why)
        pub = Path(KEY + ".pub").read_text().strip()
        try:
            price = rp.prices()
        except Exception:
            price = {}
        tried = []
        # every (gpu, cloud) pair under max_rate, cheapest first (list order breaks ties; without prices: list order)
        combos = [(i, gpu, cloud, (price.get(gpu) or {}).get(cloud)) for i, (cloud, gpu) in
                  enumerate((c, g) for c in s["clouds"] for g in s["gpus"])]
        combos = [c for c in combos if not price or (c[3] and c[3] <= float(s["max_rate"]))]
        combos.sort(key=lambda c: (c[3] or 0, c[0]))
        for _, gpu, cloud, rate in combos:
            try:
                d = rp.deploy(gpu, cloud, s, pub)
            except Exception as e:
                tried.append(f"{gpu.replace('NVIDIA ', '')}/{cloud[:3]} ${rate}: {str(e)[:120]}")
                base.log(f"no pod: {tried[-1]}")
                continue
            self.pod_id = d["id"]
            rate = float(d.get("costPerHr") or rate or 0)
            rp.record("start", self.pod_id, gpu=gpu, cloud=cloud, rate=rate, vcpu=d.get("vcpuCount"))
            rp.save_state(pod=self.pod_id, gpu=gpu, cloud=cloud, rate=rate, since=base.rq.ts(), last_active=base.rq.ts())
            self.label = f"runpod:{gpu.replace('NVIDIA ', '').replace('GeForce ', '')}"
            base.log(f"pod {self.pod_id} starting: {gpu} {cloud} ${rate}/h, {d.get('vcpuCount')} vCPU")
            if self._wait_ready():
                return
            self._forget("did not come up on SSH in time")
            tried.append(f"{gpu}/{cloud}: no SSH in {READY_MIN} min")
        raise RuntimeError(f"no RunPod pod could start ({len(tried)} tried, see worker-runpod.log)")

    def _wait_ready(self) -> bool:
        t0 = time.time()
        while time.time() - t0 < READY_MIN * 60:
            base.check_setup("waiting for the pod")      # 12 Dec 2026: a cancelled job stops waiting for its pod
            base.beat(starting=self.pod_id)
            p = self._pod()
            if int(time.time() - t0) % 120 < 10:   # boot trace: image pull vs running vs ssh
                rt = (p or {}).get("runtime") or {}
                base.log(f"pod {self.pod_id} boot {time.time() - t0:.0f} s: {(p or {}).get('desiredStatus')}, "
                         f"uptime {rt.get('uptimeInSeconds')}, ports {len(rt.get('ports') or [])}")
            ep = rp.ssh_endpoint(p) if p else None
            if ep:
                self.ip, self.port = ep
                if subprocess.run(self.ssh_base() + ["test -f /etc/lf-render-slim || test -x /root/longform/.venv/bin/python"], capture_output=True,
                                  timeout=60).returncode == 0:
                    rp.save_state(ip=self.ip, port=self.port, ready_s=round(time.time() - t0))
                    base.log(f"pod {self.pod_id} ready in {time.time() - t0:.0f} s at {self.ip}:{self.port}")
                    return True
            time.sleep(10)
        return False

    def alive(self) -> bool:
        if not self.pod_id:
            return False
        p = self._pod()
        if p is None:     # API hiccup: trust SSH (rc 255 sends the job back anyway)
            return subprocess.run(self.ssh_base() + ["true"], capture_output=True, timeout=60).returncode == 0
        return p.get("desiredStatus") == "RUNNING"

    def uses_image(self) -> bool:
        return True

    def idle(self):
        if self.pod_id:
            self._forget(f"idle {self.idle_min} min")

    def can_claim(self):
        s = rp.settings()
        self.idle_min = int(s["idle_min"])
        self.env = {"WORKERS": str(s["workers"])}
        why = rp.over_cap(s)
        if why:
            if self.pod_id:
                self._forget(why)
            return why
        return True

    def job_done(self, job: dict):
        rp.save_state(last_active=base.rq.ts())

    # --- payload parts (slim image): each job pulls only what it needs, once per pod ----------------------------------

    def parts_for(self, j: dict) -> list[str]:
        """Payload parts a job needs (tools/render_image/build-slim.sh). meta.parts overrides."""
        meta = j.get("meta") or {}
        if meta.get("parts"):
            return list(meta["parts"])
        k = j["kind"]
        if k.startswith("narrate:"):
            return ["torch-venv", "tts-models", "asr-models"]
        if k.startswith("music:"):
            return []                    # ACE-Step installs its own venv and models (tools/musicgen_pod.sh)
        if k == "style-sample" or k.startswith(("render:lemo", "job:vertical-style")):
            return ["lemo-runtime", "lemo-core", "asr-models"]
        if k.startswith(("render:still", "render:blender")):
            return ["torch-venv", "still-models"]
        if k == "render:smoke":
            return PARTS
        return ["torch-venv", "lemo-runtime", "lemo-core", "asr-models"]   # unknown render: the common set

    def after_code(self, j: dict):
        s = rp.settings()
        if not s.get("payload_ver"):
            return                                   # full image: everything is in it already
        parts = self.parts_for(j)
        env = {"PAYLOAD_REPO": s["image"].rsplit(":", 1)[0], "PAYLOAD_VER": s["payload_ver"],
               "PAYLOAD_MIRROR": s.get("payload_mirror", "")}
        # The NVIDIA runtime enables CUDA forward compat (/usr/local/cuda/compat) on hosts with an older driver;
        # GeForce cards refuse it (torch: cudaGetDeviceCount error 804, 11 Dec). Use the host driver only.
        fix = "f=$(grep -l /compat /etc/ld.so.conf.d/* 2>/dev/null); [ -z \"$f\" ] || { rm -f $f; ldconfig; }; "
        # system tools the slim-2026.12.10c image lacks (in Dockerfile.slim from the next build)
        fix += "command -v pdftoppm >/dev/null || { apt-get update -qq && apt-get install -y -qq poppler-utils; } >/dev/null 2>&1; "
        # cairo/pango headers: oscilloscope-math pip-builds pycairo (manim dep) from sdist (11 Dec)
        fix += "pkg-config --exists cairo pangocairo || { apt-get update -qq && apt-get install -y -qq libcairo2-dev libpango1.0-dev; } >/dev/null 2>&1; "
        # zsh: paper-popup demo/build.sh + mux.sh run `zsh mux.sh` (11 Dec)
        fix += "command -v zsh >/dev/null || { apt-get update -qq && apt-get install -y -qq zsh; } >/dev/null 2>&1; "
        cmd = fix + (" ".join(f"{k}={shlex.quote(v)}" for k, v in env.items()) +
                     " bash /root/longform/tools/render_image/fetch-payload.sh " + " ".join(parts) if parts else "true")
        if "lemo-runtime" in parts:
            # payload 2026.12.10c was packed from an image whose Lemo venv lacked librosa (blueprint mix.py) and brotli
            # (fontTools woff2 in kino-montage). Top the venv up once per pod; a no-op once the payload has them.
            lv = "/root/lemo-opuscar/.venv/bin/python"
            cmd += (f"; rc=$?; ({lv} -c 'import librosa, brotli' 2>/dev/null || "
                    f"uv pip install --python {lv} -q librosa brotli) >/dev/null 2>&1; exit $rc")
        t0 = time.time()
        r = base.run_polled(self.ssh_base() + [cmd], 45 * 60, "payload parts")   # 12 Dec 2026: cancel and setup cap stop it
        for line in (r.stdout + r.stderr).strip().splitlines()[-12:]:
            base.log(f"payload: {line}")
        if r.returncode:
            raise RuntimeError(f"payload parts {' '.join(parts)} failed (rc {r.returncode})")
        base.rq.update(j["id"], payload_s=round(time.time() - t0, 1), payload_parts=parts)

    def lemo_filter(self, j: dict) -> list[str]:
        """Only the job's own style folder goes up (the lemo-core part has the rest of the library)."""
        if not rp.settings().get("payload_ver"):
            return []
        v = j.get("video") or ""
        slug = v.removeprefix("style-") if j["kind"] == "style-sample" else (j.get("meta") or {}).get("style", "")
        keep = ["--include", "/styles/", "--include", f"/styles/{slug}/***"] if slug else []
        return [*keep, "--exclude", "/styles/*"]

    def argv(self, j: dict, argv: list[str]) -> list[str]:
        """Without the torch-venv part the repo venv is absent: repo scripts that need only the standard library
        (tools/style_samples.py) run on the system python3.12 instead."""
        if (rp.settings().get("payload_ver") and "torch-venv" not in self.parts_for(j) and argv
                and str(argv[0]).endswith(".venv/bin/python")):
            return ["python3", *argv[1:]]
        return argv


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    base.main(RunpodBackend(), a.once)

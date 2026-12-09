#!/usr/bin/env python3
"""Render worker: runs the render queue (pipeline/renderq.py) one job at a time. systemd unit: render-worker
(tools/server/render-worker.service). Holds /tmp/longform-daily.lock while a job runs, so anything that still takes
that lock by hand waits for it, and the worker waits for them.

  python tools/renderq_worker.py            run forever
  python tools/renderq_worker.py --once     run queued jobs until the queue is empty, then exit (tests)
"""
from __future__ import annotations

import fcntl
import os
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import renderq as rq  # noqa: E402

DASH = "https://dash.216-48-183-238.sslip.io"
HEARTBEAT = rq.QDIR / "worker.json"
BASE_ENV = {"HOME": os.environ.get("HOME", "/root"), "PATH": "/root/.local/bin:/usr/local/bin:/usr/bin:/bin",
            "VENC": os.environ.get("VENC", "libx264"), "WORKERS": os.environ.get("WORKERS", "3")}


def log(msg: str):
    print(f"{rq.ts()} {msg}", flush=True)


def beat(**kv):
    import json
    HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    tmp = HEARTBEAT.with_suffix(".tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "at": rq.ts(), **kv}))
    tmp.replace(HEARTBEAT)


def notify(msg: str):
    try:
        import ops
        ops.notify(msg)
    except Exception:
        traceback.print_exc()


def after(job: dict):
    """Write the result back to its producer, tell Shubham in one text line, rebuild the dashboard."""
    key = (job.get("meta") or {}).get("ops_key")
    if key:
        try:
            import ops
            ops.update_state(key, rc=job.get("rc"), ended=ops.now().isoformat())
        except Exception:
            traceback.print_exc()
    try:
        import render_metrics   # logs/queue/metrics.jsonl: run time, wait, sync, fps per job and machine
        render_metrics.record(job)
    except Exception:
        traceback.print_exc()
    icon = {"ok": "✅", "failed": "❌", "cancelled": "⊘", "expired": "⏱"}.get(job["status"], "•")
    sample = job["kind"] in ("style-sample", "job:vertical-style") or (job.get("meta") or {}).get("via") == "filler"
    if not sample and (not (job.get("meta") or {}).get("quiet") or job["status"] != "ok"):   # samples never ping
        notify(f"{icon} {job['title']}: {job['status']}" + (f" (exit {job['rc']})" if job["status"] == "failed" else "")
               + f"\n{DASH}")
    try:
        subprocess.run([sys.executable, str(ROOT / "tools/dashboard/build.py")], cwd=ROOT, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def take_lock(f) -> bool:
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def run(job: dict):
    logf = ROOT / job["log"]
    logf.parent.mkdir(parents=True, exist_ok=True)
    with open(logf, "a") as out:
        out.write(f"=== {rq.ts()} started: {' '.join(job['argv'])[:300]}\n")
        out.flush()
        p = subprocess.Popen(job["argv"], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True, env={**os.environ, **BASE_ENV, **(job.get("env") or {})})
        rq.update(job["id"], pid=p.pid, worker_pid=os.getpid())
        beat(job=job["id"])
        killed_at = None
        while p.poll() is None:
            time.sleep(2)
            cur = rq.get(job["id"]) or {}
            if cur.get("cancel_requested") and killed_at is None:
                log(f"{job['id']}: cancel requested, stopping")
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                killed_at = time.time()
            elif killed_at and time.time() - killed_at > 20:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if int(time.time()) % 30 < 2:
                beat(job=job["id"])
        rc = p.returncode
        out.write(f"=== {rq.ts()} finished ({rc})\n")
    status = "cancelled" if killed_at else ("ok" if rc == 0 else "failed")
    done = rq.update(job["id"], status=status, rc=rc, ended=rq.ts())
    log(f"{job['id']}: {status} ({rc})")
    after(done)


def main(once: bool = False):
    for j in rq.recover():
        log(f"{j['id']}: marked failed (worker restarted)")
        after(j)
    lockf = open(rq.RENDER_LOCK, "w")
    log("render worker up")
    while True:
        for j in rq.expire():
            log(f"{j['id']}: expired")
            after(j)
        if not rq.ordered():
            if once:
                return
            beat(idle=True)
            time.sleep(5)
            continue
        orph = rq.orphans()
        if orph:  # a job from before a worker restart is still running: never start another next to it
            for j in orph:
                if j.get("cancel_requested"):
                    try:
                        os.killpg(int(j["pid"]), signal.SIGTERM)
                    except (ProcessLookupError, PermissionError, ValueError):
                        pass
            beat(blocked_by={"pid": orph[0].get("pid"), "cmd": f"{orph[0]['title']} (started before the worker restarted)"},
                 orphan=orph[0]["id"])
            time.sleep(10)
            continue
        for j in rq.load()["jobs"]:  # orphans that have ended since: close them out (exit code unknown)
            if (j["status"] == "running" and not j.get("remote") and j.get("worker_pid") != os.getpid()
                    and not rq.alive(j.get("pid"))):
                st = "cancelled" if j.get("cancel_requested") else "ended"
                rq.update(j["id"], status=st, ended=rq.ts(), note="finished after a worker restart; exit code unknown")
                log(f"{j['id']}: {st} (orphan finished)")
        if not take_lock(lockf):
            beat(blocked_by=rq.lock_holder())
            time.sleep(10)
            continue
        try:
            job = rq.claim()
            if job:
                log(f"{job['id']}: start {job['title']}")
                run(job)
        except Exception:
            traceback.print_exc()
        finally:
            fcntl.flock(lockf, fcntl.LOCK_UN)
        time.sleep(1)


if __name__ == "__main__":
    main(once="--once" in sys.argv)

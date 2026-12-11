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
    if job["kind"].startswith("music:") and job["status"] == "ok":   # generated takes: into the catalog as pending
        try:
            from pipeline import music
            music.index(verbose=False)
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
               + (f"\nWhy: {job['why'][:220]}" if job.get("why") and job["status"] != "ok" else "") + f"\n{DASH}")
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


# Watchdog: a render that shows no life (no new log bytes, no .progress.json change) for STALL_MIN is killed and put
# back once, then failed; any job past MAX_H is killed. Claude sessions (task:*, job:*) only get the hard cap: they can
# think quietly for a long time.
STALL_MIN = {"narrate:": 25, "style-sample": 40, "render:": 45, "preview:": 45}
MAX_H = {"narrate:": 6, "style-sample": 6, "render:": 10, "": 12}
LOCAL_TRIES = 2


def _by_kind(table: dict, kind: str):
    return next((v for k, v in table.items() if k and kind.startswith(k)), table.get(""))


def _signal(job: dict, logf: Path):
    sig = []
    try:
        sig.append(logf.stat().st_size)
    except OSError:
        pass
    if job.get("video"):
        for pf in list(ROOT.glob(f"channels/*/videos/{job['video']}/.progress.json")) + list(
                ROOT.glob(f"channels/_samples/*/{job['video'].removeprefix('style-')}/.progress.json")):
            try:
                sig.append(pf.stat().st_mtime)
            except OSError:
                pass
    return tuple(sig)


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
        killed_at, stalled = None, ""
        stall_s = (_by_kind(STALL_MIN, job["kind"]) or 0) * 60
        max_s = _by_kind(MAX_H, job["kind"]) * 3600
        t0 = last = time.time()
        sig = _signal(job, logf)
        while p.poll() is None:
            time.sleep(2)
            cur = rq.get(job["id"]) or {}
            now_sig = _signal(job, logf)
            if now_sig != sig:
                sig, last = now_sig, time.time()
            if killed_at is None and not stalled:
                if stall_s and time.time() - last > stall_s:
                    stalled = f"no output for {stall_s // 60} min"
                elif time.time() - t0 > max_s:
                    stalled = f"ran past {max_s // 3600} h"
                if stalled:
                    log(f"{job['id']}: watchdog: {stalled}, stopping")
                    out.write(f"=== {rq.ts()} watchdog: {stalled}\n")
                    out.flush()
                    try:
                        os.killpg(p.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    killed_at = time.time()
                    continue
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
    if stalled:
        tries = ((rq.get(job["id"]) or {}).get("meta") or {}).get("local_tries", 0) + 1
        if tries < LOCAL_TRIES:
            with rq._locked() as d:
                j = next(x for x in d["jobs"] if x["id"] == job["id"])
                j.setdefault("meta", {})["local_tries"] = tries
            rq.requeue(job["id"], note=f"watchdog: {stalled}; retry {tries + 1}", count=False)
            log(f"{job['id']}: watchdog requeued ({stalled})")
            notify(f"⚠️ Watchdog stopped a stuck job and queued it again: {job.get('title')} ({stalled})")
            return
        done = rq.update(job["id"], status="failed", rc=rc, ended=rq.ts(), note=f"watchdog: {stalled} ({tries} tries)")
        log(f"{job['id']}: failed (watchdog: {stalled})")
        after(done)
        return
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
        try:
            from pipeline import macnarr
            for jid in macnarr.reap_lost():
                log(f"{jid}: the Mac went silent; narration job taken back")
        except Exception:
            traceback.print_exc()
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
            else:  # queued jobs exist but none is for this worker (e.g. VM-only style samples): still alive
                beat(idle=True)
        except Exception:
            traceback.print_exc()
        finally:
            fcntl.flock(lockf, fcntl.LOCK_UN)
        time.sleep(1)


if __name__ == "__main__":
    main(once="--once" in sys.argv)

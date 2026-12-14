#!/usr/bin/env python3
"""Mac narration worker: runs on Shubham's Mac (launchd com.shubham.mac-narration), pulls narrate:mac jobs from the
render server's queue and makes the voice tracks with Chatterbox on the Mac's GPU. Plan: pipeline/macnarr.py.

Loop, every POLL_S while the Mac is awake:
  1. heartbeat -> server logs/queue/mac-worker.json (dashboard shows "Mac online / narrating / offline")
  2. claim     -> `python -m pipeline.macnarr claim mac` over ssh; {} when there is no job or it is outside the window
  3. per item (one chapter): skip if the wav is already on the server; rsync the script and lexicons down,
     run pipeline/narrate.py --engine chatterbox under `caffeinate -i` (the Mac stays awake only while it works),
     rsync the wav, .sentences.json and QA notes back
  4. done      -> the server closes the job and queues the build that was waiting for it

Every 20 s while narrating: progress (.progress.json in the video folder, for the dashboard bar), new log lines
(logs/queue/<job>.log) and a cancel check (a dashboard Cancel stops the chapter; finished chapters are kept).
A Mac that sleeps or loses the network mid-job simply stops; on the next claim the server requeues the job and the
Mac resumes from the first chapter that is not on the server yet.

The Mac never gets .env, tokens or client secrets; it never uploads or touches gates.

  ~/.venvs/chatterbox/bin/python tools/mac_worker.py            (launchd runs this)
  ~/.venvs/chatterbox/bin/python tools/mac_worker.py --once     take at most one job, then exit
Setup: tools/mac/setup.sh
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import signal
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

HOST = os.environ.get("MAC_NARR_HOST", "e2e_vid_gen")
REMOTE = os.environ.get("MAC_NARR_REMOTE", "/root/longform")
WORK = Path(os.environ.get("MAC_NARR_WORK", Path.home() / "longform-mac"))
PY = os.environ.get("MAC_NARR_PY", str(Path.home() / ".venvs/chatterbox/bin/python"))
WORKER = "mac"
POLL_S = 60
TICK_S = 20
SYNC = ["pipeline/__init__.py", "pipeline/narrate.py", "assets/lexicon.yaml", "tools/mac/cb_voice_samples.py"]


def cb_ref(voice: str | None) -> str | None:
    """Reference clip for a cloned Chatterbox voice (dashboard Design tab): voices/refs/<voice>.wav, made by Kokoro
    the first time (tools/mac/cb_voice_samples.ref_clip). None = Chatterbox's stock voice."""
    if not voice or voice == "stock":
        return None
    p = WORK / "voices" / "refs" / f"{voice}.wav"
    if not p.exists():
        subprocess.run([PY, "-c", "import sys; sys.path.insert(0, 'tools/mac'); import cb_voice_samples as c; "
                        f"c.ref_clip({voice!r}, False)"], cwd=WORK, check=True, capture_output=True, timeout=600,
                       env={**os.environ, "PYTORCH_ENABLE_MPS_FALLBACK": "1"})
    return str(p)


def log(msg: str):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def ssh(cmd: str, inp: str | None = None, timeout: int = 60) -> str:
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", HOST, cmd], input=inp,
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"ssh {cmd[:60]}: rc {r.returncode}: {r.stderr.strip()[-300:]}")
    return r.stdout


def mn(*args: str) -> dict:
    out = ssh(f"cd {REMOTE} && .venv/bin/python -m pipeline.macnarr " + " ".join(shlex.quote(a) for a in args))
    return json.loads(out.strip().splitlines()[-1]) if out.strip() else {}


def beat(state: str, job: dict | None = None, **kv) -> dict:
    info = {"state": state, "job": (job or {}).get("id"), "title": (job or {}).get("title"), "host": os.uname().nodename, **kv}
    try:
        return mn("beat", WORKER, json.dumps(info))
    except Exception as e:
        log(f"heartbeat failed: {e}")
        return {}


def rsync(src: str, dst: str):
    subprocess.run(["rsync", "-az", "--no-owner", "--no-group", "--mkpath", src, dst], check=True, capture_output=True, timeout=600)


def remote_exists(rel: str) -> bool:
    return ssh(f"test -s {shlex.quote(REMOTE + '/' + rel)} && echo y || echo n").strip() == "y"


def sync_code(items: list[dict]):
    files = list(SYNC) + sorted({f"channels/{it['slug']}/brand/lexicon.yaml" for it in items if it.get("slug")})
    for f in files:
        try:
            rsync(f"{HOST}:{REMOTE}/{f}", str(WORK / f))
        except subprocess.CalledProcessError:
            pass  # a channel without its own lexicon


class Job:
    def __init__(self, j: dict):
        self.j, self.id = j, j["id"]
        self.vdir = str(Path(j["meta"]["items"][0]["out"]).parent)
        self.log_lines: list[str] = []
        self.sent = 0
        self.started = time.strftime("%Y-%m-%d %H:%M:%S")

    def say(self, msg: str):
        line = f"{datetime.now():%H:%M:%S} {msg}"
        log(f"[{self.id}] {msg}")
        self.log_lines.append(line)

    def flush(self):
        new = self.log_lines[self.sent:]
        if not new:
            return
        try:
            ssh(f"cat >> {shlex.quote(self.j['log'])}", "\n".join(new) + "\n")
            self.sent = len(self.log_lines)
        except Exception as e:
            log(f"log push failed: {e}")

    def progress(self, stage: str, done: int, total: int, frac: float | None = None, sub: str = ""):
        now = time.strftime("%Y-%m-%d %H:%M:%S")
        rec = {"stage": stage, "done": done, "total": total, "unit": "chapters", "pid": None, "started": self.started,
               "updated": now, "step_started": now, "worker": "mac"}
        if frac is not None:
            rec.update(frac=round(frac, 4), sub=sub)
        try:
            ssh(f"cd {REMOTE} && cat > {shlex.quote(self.vdir)}/.progress.tmp && "
                f"mv {shlex.quote(self.vdir)}/.progress.tmp {shlex.quote(self.vdir)}/.progress.json", json.dumps(rec))
        except Exception as e:
            log(f"progress push failed: {e}")

    def cancelled(self) -> bool:
        try:
            st = mn("status", self.id)
        except Exception:
            return False
        return st.get("cancel_requested") or st.get("status") not in ("running", None)


def run_item(job: Job, it: dict, k: int, n: int) -> str:
    """Narrate one item. Returns "ok", "skip", "cancelled"; raises on failure."""
    if remote_exists(it["out"]):
        job.say(f"{Path(it['out']).name}: already on the server, skipped")
        return "skip"
    src, out = WORK / it["script"], WORK / it["out"]
    rsync(f"{HOST}:{REMOTE}/{it['script']}", str(src))
    out.parent.mkdir(parents=True, exist_ok=True)
    report = out.with_suffix(".qa.md")
    report.unlink(missing_ok=True)
    prog = out.with_suffix(".progress.json")
    prog.unlink(missing_ok=True)
    opts = dict(it.get("opts") or {})
    ref = cb_ref(it.get("cb_voice"))
    if ref:
        opts["cb_ref"] = ref
    cmd = ["caffeinate", "-i", PY, "-m", "pipeline.narrate", str(src), str(out), "--engine", "chatterbox",
           "--voice", it.get("voice") or "am_adam", "--speed", str(it.get("speed") or 0.95),
           "--opts", json.dumps(opts), "--report", str(report), "--progress", str(prog)]
    if it.get("slug"):
        cmd += ["--slug", it["slug"]]
    job.say(f"{Path(it['out']).name}: narrating ({k + 1} of {n}), voice {it.get('cb_voice') or 'stock'}")
    t0 = time.time()
    env = {**os.environ, "PYTORCH_ENABLE_MPS_FALLBACK": "1", "PYTHONUNBUFFERED": "1"}
    p = subprocess.Popen(cmd, cwd=WORK, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                         start_new_session=True)
    os.set_blocking(p.stdout.fileno(), False)
    last, summary = 0.0, ""
    while p.poll() is None:
        time.sleep(2)
        for line in iter(p.stdout.readline, ""):
            line = line.rstrip()
            if line.startswith("{"):
                summary = line
            if line and ("narrate:" in line or "Error" in line or "error" in line.lower()[:40]):
                job.say(line[:300])
        if time.time() - last >= TICK_S:
            last = time.time()
            try:
                pr = json.loads(prog.read_text(encoding="utf-8"))
                frac, sub = pr["done"] / max(1, pr["total"]), f"{pr['done']} of {pr['total']} sentences"
            except (OSError, ValueError, KeyError):
                frac, sub = 0.0, "loading Chatterbox"
            job.progress(f"Chatterbox on the Mac: {Path(it['out']).stem}", k, n, frac, sub)
            job.flush()
            beat("narrating", job.j, item=Path(it["out"]).stem, sub=sub)
            if job.cancelled():
                job.say("cancel requested: stopping")
                os.killpg(p.pid, signal.SIGTERM)
                p.wait(30)
                return "cancelled"
    rest = p.stdout.read() or ""
    if p.returncode != 0:
        raise RuntimeError(f"narrate rc {p.returncode}: {rest.strip()[-800:]}")
    summary = next((l for l in reversed(rest.strip().splitlines()) if l.startswith("{")), summary)
    secs = time.time() - t0
    # back to the server: wav + sentence timings, then the QA notes appended to the video's report
    for f in (out, out.with_suffix(".sentences.json")):
        rsync(str(f), f"{HOST}:{REMOTE}/{Path(it['out']).parent / f.name}")
    if report.exists() and it.get("report"):
        ssh(f"cat >> {shlex.quote(REMOTE + '/' + it['report'])}", report.read_text(encoding="utf-8"))
    job.say(f"{Path(it['out']).name}: done in {secs / 60:.1f} min {summary}")
    return "ok"


def run_job(j: dict):
    job = Job(j)
    items = j["meta"]["items"]
    job.say(f"claimed by the Mac ({os.uname().nodename}): {len(items)} item(s)")
    sync_code(items)
    rc, note = 0, ""
    try:
        for k, it in enumerate(items):
            r = run_item(job, it, k, len(items))
            if r == "cancelled":
                rc, note = -15, "cancelled from the dashboard"
                break
        if rc == 0:
            job.progress("narration done", len(items), len(items))
    except Exception as e:
        rc, note = 1, str(e)[-400:]
        job.say("FAILED: " + note)
        traceback.print_exc()
    job.flush()
    try:
        r = mn("done", j["id"], str(rc), note)
        job.say(f"closed: {r}")
        job.flush()
    except Exception as e:
        log(f"done failed (the next claim requeues the job): {e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    log(f"mac narration worker up: {HOST}:{REMOTE}, work dir {WORK}")
    while True:
        try:
            beat("idle")
            j = mn("claim", WORKER)
            if j.get("id"):
                beat("narrating", j)
                run_job(j)
                beat("idle")
                continue          # look for the next job right away
            if a.once:
                return
        except Exception as e:
            log(f"loop error: {e}")
        if a.once:
            return
        time.sleep(POLL_S)


if __name__ == "__main__":
    main()

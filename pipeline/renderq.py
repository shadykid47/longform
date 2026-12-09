"""Render queue: one heavy job at a time on the render server, queued by every channel.

Producers (tools/ops.py heavy tasks, tools/jobs.py Telegram jobs) call submit(); tools/renderq_worker.py (systemd
render-worker) runs the jobs one by one while holding the shared render lock /tmp/longform-daily.lock, so scripts that
still take the lock by hand (tools/server/nvidia-update.sh) never render at the same time.

Order: jobs moved to the front first (newest move first), then the lowest level, then channels take turns (the oldest
job of a channel other than the last one served), then arrival order.
Levels: 0 release-blocking, 1 gate work (draft/full renders, scripts, the nightly daily run), 2 Shorts, 3 research/other.

Store: logs/queue/queue.json, every change under flock logs/queue/.lock, written atomically. Job output:
logs/queue/<id>.log. Renderers also write live progress to channels/<slug>/videos/<id>/.progress.json (progress()),
which the dashboard reads whoever launched the render. Inside a step (a chunk, a chapter) watch() turns the frame
counter of Lemo-Opuscar's video.mjs into a fraction of that step (progress_sub()), so the bar moves between steps.
CLI for shell renderers: python -m pipeline.renderq watch <video dir> -- <command ...>
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import secrets
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QDIR = Path(os.environ.get("RENDERQ_DIR") or ROOT / "logs" / "queue")  # env override: tests only
QFILE = QDIR / "queue.json"
LOCK = QDIR / ".lock"
RENDER_LOCK = os.environ.get("RENDERQ_LOCK", "/tmp/longform-daily.lock")
LEVELS = {0: "release", 1: "gate work", 2: "Shorts", 3: "research", 4: "filler"}   # 4: tools/filler.py, idle time only
ACTIVE = ("queued", "running", "held")   # held: parked by the owner, never started until released
KEEP_DONE = 100


def now() -> datetime:
    return datetime.now()


def ts(dt: datetime | None = None) -> str:
    return (dt or now()).strftime("%Y-%m-%d %H:%M:%S")


def parse(s: str | None) -> datetime | None:
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S") if s else None
    except ValueError:
        return None


@contextmanager
def _locked():
    QDIR.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        data = _read()
        yield data
        _write(data)


def _read() -> dict:
    try:
        d = json.loads(QFILE.read_text())
    except (FileNotFoundError, ValueError):
        d = {}
    d.setdefault("jobs", [])
    d.setdefault("seq", 0)
    d.setdefault("last_channel", "")
    return d


def _write(d: dict):
    done = [j for j in d["jobs"] if j["status"] not in ACTIVE]
    if len(done) > KEEP_DONE:
        drop = {j["id"] for j in sorted(done, key=lambda j: j.get("ended") or "")[:len(done) - KEEP_DONE]}
        d["jobs"] = [j for j in d["jobs"] if j["id"] not in drop]
    tmp = QFILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    tmp.replace(QFILE)


def load() -> dict:
    """Read-only snapshot (no lock: the file is replaced atomically)."""
    return _read()


def get(jid: str) -> dict | None:
    return next((j for j in load()["jobs"] if j["id"] == jid), None)


# --- producers ---------------------------------------------------------------------------
def submit(*, channel: str, kind: str, title: str, argv: list[str], level: int = 3, video: str = "",
           env: dict | None = None, wait_h: float | None = None, meta: dict | None = None, dedupe: bool = True,
           held: bool = False) -> str:
    """Queue a job and return its id. With dedupe, an active job of the same channel+video+kind is returned instead.
    held=True parks it: it shows on the dashboard but never starts until release()."""
    with _locked() as d:
        if dedupe:
            for j in d["jobs"]:
                if j["status"] in ACTIVE and (j["channel"], j["video"], j["kind"]) == (channel, video, kind):
                    return j["id"]
        jid = f"q-{now():%m%d-%H%M%S}-{secrets.token_hex(2)}"
        d["jobs"].append({
            "id": jid, "channel": channel, "video": video, "kind": kind, "title": title, "level": int(level),
            "argv": list(argv), "env": env or {}, "status": "held" if held else "queued", "queued_at": ts(),
            "expires_at": ts(now() + timedelta(hours=wait_h)) if wait_h else None,
            "front": None, "started": None, "ended": None, "rc": None, "pid": None,
            "log": str(QDIR / f"{jid}.log"), "meta": meta or {},
        })
        return jid


def ordered(d: dict | None = None) -> list[dict]:
    """Queued jobs in the order the worker will run them."""
    d = d or load()
    q = [j for j in d["jobs"] if j["status"] == "queued"]
    fronts = sorted((j for j in q if j.get("front")), key=lambda j: -j["front"])
    rest = [j for j in q if not j.get("front")]
    out, last = list(fronts), d.get("last_channel", "")
    for lvl in sorted({j["level"] for j in rest}):
        pool = sorted((j for j in rest if j["level"] == lvl), key=lambda j: j["queued_at"])
        while pool:  # channels take turns within a level
            pick = next((j for j in pool if j["channel"] != last), pool[0])
            out.append(pick)
            pool.remove(pick)
            last = pick["channel"]
    return out


def cancel(jid: str, via: str = "") -> dict:
    """Cancel a queued job (done here) or a running one (marked; the worker stops its process group)."""
    with _locked() as d:
        j = next((x for x in d["jobs"] if x["id"] == jid), None)
        if not j or j["status"] not in ACTIVE:
            raise ValueError("job is not queued or running")
        if j["status"] in ("queued", "held"):
            j.update(status="cancelled", ended=ts(), cancelled_via=via)
        else:
            j.update(cancel_requested=ts(), cancelled_via=via)
        return dict(j)


def to_front(jid: str) -> dict:
    with _locked() as d:
        j = next((x for x in d["jobs"] if x["id"] == jid), None)
        if not j or j["status"] != "queued":
            raise ValueError("job is not queued")
        d["seq"] += 1
        j["front"] = d["seq"]
        return dict(j)


def hold(jid: str, via: str = "") -> dict:
    """Park a queued job: it keeps its place in the list but never starts until release()."""
    with _locked() as d:
        j = next((x for x in d["jobs"] if x["id"] == jid), None)
        if not j or j["status"] != "queued":
            raise ValueError("job is not queued")
        j.update(status="held", held_at=ts(), held_via=via, front=None)
        return dict(j)


def release(jid: str, via: str = "") -> dict:
    with _locked() as d:
        j = next((x for x in d["jobs"] if x["id"] == jid), None)
        if not j or j["status"] != "held":
            raise ValueError("job is not held")
        j.update(status="queued", held_at=None, released_via=via)
        return dict(j)


def retry(jid: str, via: str = "") -> str:
    """Queue a finished job (failed, cancelled, expired, ended) again with the same command. Returns the new id."""
    j = get(jid)
    if not j or j["status"] in ACTIVE or j["status"] == "ok":
        raise ValueError("only failed, cancelled or expired jobs can be retried")
    return submit(channel=j["channel"], kind=j["kind"], title=j["title"], argv=j["argv"], level=j["level"],
                  video=j.get("video", ""), env=j.get("env"), meta={**(j.get("meta") or {}), "retry_of": jid, "via": via})


def orphans(d: dict | None = None) -> list[dict]:
    """Jobs marked running whose process is still alive but which this worker did not start (a worker restart with
    KillMode=process leaves them running without the render lock). The worker waits for them before starting more."""
    d = d or load()
    mine = os.getpid()
    return [j for j in d["jobs"] if j["status"] == "running" and not j.get("remote") and alive(j.get("pid"))
            and j.get("worker_pid") != mine]


# --- worker side -------------------------------------------------------------------------
def expire() -> list[dict]:
    out = []
    with _locked() as d:
        for j in d["jobs"]:
            exp = parse(j.get("expires_at"))
            if j["status"] == "queued" and exp and exp < now():
                j.update(status="expired", ended=ts())
                out.append(dict(j))
    return out


def _busy(d: dict) -> set:
    """(channel, video) pairs with a running job: a second worker (tools/renderq_remote.py) must never start another
    job on the same video folder, or the two would overwrite each other's files."""
    return {(x["channel"], x["video"]) for x in d["jobs"] if x["status"] == "running" and x.get("video")}


def claim() -> dict | None:
    """Take the next job and mark it running (the worker holds the render lock).
    While a remote worker is healthy (remote_available()), remote-safe jobs are left to it: the VM is 4x this server.
    The local worker still takes one when it has waited LOCAL_FALLBACK_MIN (the VM is busy with another job), except
    level 3 (style samples, research): those stay VM-only while it is up, so they never delay the nightly runs."""
    with _locked() as d:
        busy = _busy(d)
        remote, window = remote_available(), local_window_ok()
        q = [x for x in ordered(d) if not (x.get("video") and (x["channel"], x["video"]) in busy)
             and not x["kind"].startswith(MAC_KINDS)
             and not (x["level"] >= 4 and not window)
             and not (remote and remote_safe(x) and _leave_to_remote(x, window))]
        if not q:
            return None
        j = next(x for x in d["jobs"] if x["id"] == q[0]["id"])
        j.update(status="running", started=ts(), front=None)
        d["last_channel"] = j["channel"]
        return dict(j)


REMOTE_KINDS = ("render:", "style-sample")   # pure renders: no gates to open, scripts, uploads or claude -p jobs
MAC_KINDS = ("narrate:",)   # Chatterbox narration: only the Mac takes these (pipeline/macnarr.py, tools/mac_worker.py)
LOCAL_FALLBACK_MIN = int(os.environ.get("RENDERQ_LOCAL_FALLBACK_MIN", "20"))
REMOTE_BEAT_MAX_S = 120


def remote_safe(j: dict) -> bool:
    """A job the GCP worker may run: a pure builder command (render:* kinds, style samples, or a producer's
    meta.remote_ok, e.g. Telegram /final and /rerender builds). Never claude -p jobs, gates, uploads."""
    if j["kind"].startswith(MAC_KINDS):
        return False
    return (j["kind"].startswith(REMOTE_KINDS) or bool((j.get("meta") or {}).get("remote_ok"))) and j["level"] >= 1


LOCAL_FILLER_WAIT_MIN = 5   # a level >= 3 remote-safe job the VM hasn't taken in 5 min may run here (VM is busy)


def _leave_to_remote(x: dict, window: bool) -> bool:
    """Whether the local worker should leave a remote-safe job to the GCP worker."""
    if x["level"] <= 2:
        return _waited_min(x) < LOCAL_FALLBACK_MIN
    return not window or _waited_min(x) < LOCAL_FILLER_WAIT_MIN


def local_window_ok() -> bool:
    """tools/filler.py writes logs/queue/local-window.json: until when this server may start filler work (level 4, or
    level-3 VM jobs the VM is too busy for) without delaying a scheduled heavy task (it ends 60 min before the next)."""
    try:
        until = parse(json.loads((QDIR / "local-window.json").read_text()).get("ok_until"))
    except (ValueError, OSError):
        return False
    return bool(until and now() < until)


def _waited_min(j: dict) -> float:
    t = parse(j.get("waiting_since") or j.get("queued_at"))
    return (now() - t).total_seconds() / 60 if t else 0.0


def remote_workers() -> list[dict]:
    """Heartbeats of the remote workers (logs/queue/worker-<config>.json, written by tools/renderq_remote.py)."""
    out = []
    for p in sorted(QDIR.glob("worker-*.json")):
        try:
            out.append(json.loads(p.read_text()))
        except (ValueError, OSError):
            pass
    return out


def remote_available() -> bool:
    """True when at least one remote worker beat in the last REMOTE_BEAT_MAX_S and is not marked down
    (VM could not start: Spot stockout, quota, billing)."""
    for hb in remote_workers():
        at = parse(hb.get("at"))
        down = parse(hb.get("down_until"))
        if at and (now() - at).total_seconds() < REMOTE_BEAT_MAX_S and not (down and down > now()):
            return True
    return False


def claim_remote(worker: str) -> dict | None:
    """Like claim(), for a remote render worker (tools/renderq_remote.py): only remote_safe() jobs, marked with the
    worker's name in "remote". The local worker never closes out or recovers jobs that carry "remote"."""
    with _locked() as d:
        busy = _busy(d)
        q = [x for x in ordered(d) if remote_safe(x) and (x["channel"], x["video"]) not in busy]
        if not q:
            return None
        j = next(x for x in d["jobs"] if x["id"] == q[0]["id"])
        j.update(status="running", started=ts(), front=None, remote=worker, pid=None, worker_pid=None)
        d["last_channel"] = j["channel"]
        return dict(j)


def requeue(jid: str, note: str = "", count: bool = True) -> dict:
    """Put a running remote job back in the queue (VM preempted, SSH lost). Renders resume from finished outputs.
    count=False: the VM never started (not the job's fault), so it does not use up one of the job's tries."""
    with _locked() as d:
        j = next(x for x in d["jobs"] if x["id"] == jid)
        meta = j.setdefault("meta", {})
        if count:
            meta["remote_tries"] = meta.get("remote_tries", 0) + 1
        j.update(status="queued", started=None, remote=None, note=note, waiting_since=ts())
        return dict(j)


def update(jid: str, **kv) -> dict:
    with _locked() as d:
        j = next(x for x in d["jobs"] if x["id"] == jid)
        j.update(kv)
        return dict(j)


def recover() -> list[dict]:
    """On worker start: jobs left 'running' by a dead worker become failed."""
    out = []
    with _locked() as d:
        for j in d["jobs"]:
            if j["status"] == "running" and not j.get("remote") and not alive(j.get("pid")):
                j.update(status="failed", rc=-1, ended=ts(), note="worker restarted while it ran")
                out.append(dict(j))
    return out


def alive(pid) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def lock_holder() -> dict | None:
    """The process holding the render lock, from /proc/locks (None if free)."""
    try:
        ino = os.stat(RENDER_LOCK).st_ino
        for line in Path("/proc/locks").read_text().splitlines():
            parts = line.split()
            if len(parts) > 5 and parts[1] == "FLOCK" and parts[5].endswith(f":{ino}"):
                pid = int(parts[4])
                cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
                return {"pid": pid, "cmd": cmd[:200]}
    except (OSError, ValueError):
        pass
    return None


# --- live progress -----------------------------------------------------------------------
def progress(vdir: Path | str, stage: str, done: int | None = None, total: int | None = None, unit: str = ""):
    """Renderers call this (shell scripts write the same JSON) so the dashboard can show live progress."""
    p = Path(vdir) / ".progress.json"
    try:
        old = json.loads(p.read_text())
    except (OSError, ValueError):
        old = {}
    same = old.get("pid") == os.getppid() or old.get("pid") == os.getpid()
    # step_started: when the current step began, so the ETA comes from this step's speed (cached steps finish instantly)
    rec = {"stage": stage, "done": done, "total": total, "unit": unit, "pid": os.getpid(),
           "started": old.get("started") if same and old.get("started") else ts(), "updated": ts(),
           "step_started": old.get("step_started") if same and old.get("done") == done and old.get("step_started") else ts()}
    _write_progress(p, rec)


def _write_progress(p: Path, rec: dict):
    try:
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec))
        tmp.replace(p)
    except OSError:
        pass


def progress_sub(vdir: Path | str, frac: float, sub: str = ""):
    """How far the current step is (0..1), e.g. frames of the chunk rendered. Keeps stage, done, pid and started
    from the last progress() call, which starts every step at 0."""
    p = Path(vdir) / ".progress.json"
    try:
        rec = json.loads(p.read_text())
    except (OSError, ValueError):
        return
    rec.update(frac=round(max(0.0, min(1.0, frac)), 4), sub=sub, updated=ts())
    rec.setdefault("step_started", rec.get("updated"))
    _write_progress(p, rec)


_FRAMES = re.compile(r"^w(\d+) (\d+)/(\d+)\b")   # video.mjs: "w3 300/1200  276s" every 60 frames per worker


def watch(cmd: list, vdir: Path | str, cwd: Path | str | None = None, every_s: float = 5.0) -> int:
    """Run a video.mjs render, echo its output, and report its frame counter through progress_sub(). Returns the exit code."""
    proc = subprocess.Popen([str(c) for c in cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1, errors="replace")
    workers: dict[str, tuple[int, int]] = {}
    last = 0.0
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        m = _FRAMES.match(line)
        if not m:
            continue
        workers[m[1]] = (int(m[2]), int(m[3]))
        if time.time() - last >= every_s:
            last = time.time()
            d, t = sum(a for a, _ in workers.values()), sum(b for _, b in workers.values())
            if t:
                progress_sub(vdir, d / t, f"{d:,} of {t:,} frames")
    return proc.wait()


def live_progress(max_age_s: int = 600) -> list[dict]:
    """Fresh .progress.json files under channels/*/videos/*: the render is alive or updated in the last 10 min."""
    out = []
    for p in (ROOT / "channels").glob("*/videos/*/.progress.json"):
        try:
            rec = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        age = time.time() - p.stat().st_mtime
        if rec.get("stage") == "ready" or (not alive(rec.get("pid")) and age > 60) or age > max_age_s * 6:
            continue
        rec.update(channel=p.parents[2].name, video=p.parent.name, age_s=int(age))
        out.append(rec)
    return out


USAGE = """usage:
  python -m pipeline.renderq watch <video dir> -- <command ...>
  python -m pipeline.renderq submit --channel <slug> --video <id> --kind render:<name> [--level 1] [--title T] -- <command ...>
     queue a pure render (no claude -p, no gates, no uploads); render:* jobs run on the GCP worker when it is up"""


def _cli_submit(args: list[str]) -> str:
    import argparse
    i = args.index("--")
    ap = argparse.ArgumentParser(prog="renderq submit")
    ap.add_argument("--channel", required=True)
    ap.add_argument("--video", default="")
    ap.add_argument("--kind", required=True)
    ap.add_argument("--level", type=int, default=1)
    ap.add_argument("--title", default="")
    o = ap.parse_args(args[:i])
    argv = args[i + 1:]
    if not argv:
        sys.exit("submit: no command after --")
    return submit(channel=o.channel, video=o.video, kind=o.kind, level=o.level, argv=argv,
                  title=o.title or f"{o.kind} {o.video}".strip(), meta={"via": "cli"})


if __name__ == "__main__":
    # shell renderers: python -m pipeline.renderq watch <video dir> -- node core/render/video.mjs ...
    if len(sys.argv) > 3 and sys.argv[1] == "watch" and sys.argv[3] == "--":
        sys.exit(watch(sys.argv[4:], sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == "submit" and "--" in sys.argv:
        print(_cli_submit(sys.argv[2:]))
        sys.exit(0)
    sys.exit(USAGE)

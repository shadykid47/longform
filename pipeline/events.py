"""One append-only history of what happened, for every channel: logs/events.jsonl.

Every part of the system that changes state calls emit(): the render queue (pipeline/renderq.py, every status change
of a job on any worker), the scheduler (tools/ops.py task start/end), the gates (pipeline/gates.py), the dashboard
actions (tools/dashboard/server.py) and the archive. The dashboard's "What happened" feed and `tools/ops.py events`
read it with tail(). One line per event:

  {"ts": "2026-12-11 02:10:00", "src": "queue|task|gate|action|archive|system|operator", "event": "started|ok|failed|...",
   "level": "info|ok|warn|error", "channel": slug, "video": id, "ref": job/task id, "title": text, "why": reason,
   "machine": "server|gcp|runpod|mac", ...}

emit() never raises: history must not break the work it records. The file is trimmed to its newest half when it
passes MAX_BYTES, so it never grows without bound.
"""
from __future__ import annotations

import fcntl
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.environ.get("EVENTS_FILE") or ROOT / "logs" / "events.jsonl")   # env override: tests only
MAX_BYTES = 8 * 1024 * 1024
FMT = "%Y-%m-%d %H:%M:%S"
LEVELS = {"failed": "error", "error": "error", "ok": "ok", "approved": "ok", "uploaded": "ok",
          "requeued": "warn", "cancelled": "warn", "expired": "warn", "ended": "warn", "skipped": "warn",
          "rejected": "warn", "changes": "warn", "paused": "warn"}


def emit(src: str, event: str, *, channel: str = "", video: str = "", ref: str = "", title: str = "",
         why: str = "", level: str = "", **kv) -> None:
    """Append one event. level defaults from the event name (failed: error, ok: ok, requeued: warn, else info)."""
    rec = {"ts": datetime.now().strftime(FMT), "src": src, "event": event,
           "level": level or LEVELS.get(event, "info")}
    for k, v in (("channel", channel), ("video", video), ("ref", ref), ("title", title), ("why", why)):
        if v:
            rec[k] = str(v)[:400]
    rec.update({k: v for k, v in kv.items() if v not in (None, "")})
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(FILE, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
            if f.tell() > MAX_BYTES:
                _trim()
    except Exception:
        pass


def _trim() -> None:
    """Keep the newest half (called under the append lock)."""
    data = FILE.read_bytes()
    cut = data.find(b"\n", len(data) // 2)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_bytes(data[cut + 1:] if cut >= 0 else b"")
    tmp.replace(FILE)


def tail(n: int = 200, hours: float | None = None, src: str = "", channel: str = "", level: str = "",
         max_bytes: int = 1024 * 1024) -> list[dict]:
    """Newest events first. Reads only the end of the file (max_bytes), so it stays cheap on every dashboard poll."""
    try:
        with open(FILE, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            lines = f.read().decode("utf-8", errors="replace").splitlines()
        if size > max_bytes:
            lines = lines[1:]          # first line is cut in the middle
    except OSError:
        return []
    since = (datetime.now() - timedelta(hours=hours)).strftime(FMT) if hours else ""
    out = []
    for line in reversed(lines):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if since and e.get("ts", "") < since:
            break
        if (src and e.get("src") != src) or (channel and e.get("channel") != channel) \
                or (level and e.get("level") != level):
            continue
        out.append(e)
        if len(out) >= n:
            break
    return out


def log_tail(path: str | Path, lines: int = 3, max_bytes: int = 6000) -> str:
    """The last meaningful lines of a job log: the reason a job failed, kept on the job and in its event."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - max_bytes))
            txt = f.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    keep = [s.strip() for s in txt.splitlines()
            if s.strip() and not s.startswith("===") and not s.lstrip().startswith(("at ", "File \"", "^"))]
    return " | ".join(keep[-lines:])[:400]


if __name__ == "__main__":
    import sys
    a = sys.argv[1:]
    for e in reversed(tail(int(a[0]) if a and a[0].isdigit() else 40, level="error" if "--failed" in a else "")):
        who = "/".join(x for x in (e.get("channel"), e.get("video")) if x)
        print(f"{e['ts']}  {e['level']:5} {e['src']:7} {e['event']:10} {who:32} {e.get('title', '')[:60]}"
              + (f"  [{e['why'][:120]}]" if e.get("why") else ""))

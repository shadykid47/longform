"""Owner feedback log: what Shubham asked to change, per channel, and what was done about it (13 Dec 2026).

`channels/<slug>/feedback.jsonl` (outside bible/, so the playbook hash is unaffected), append-only, one JSON object per line:

  {"at": "2026-12-13 03:07", "kind": "request", "channel": "mark2market", "video": "_radar", "item": "Short 4 (broadcom-50b)",
   "note": "<his words>", "via": "dashboard"}
  {"at": "...", "kind": "done", "channel": ..., "video": ..., "item": ..., "what_changed": "<what the rebuild did>", "via": "..."}

The dashboard's "Request changes" actions (tools/actions.py log_changes) write the request; a rebuild writes the answer
(`python tools/feedback.py done ...` or `feedback.done(...)`). Every writing job reads the channel's last 30 entries first
(docs/job-task-prompt.md, docs/ops/shorts-batch-prompt.md) and does not repeat what he rejected. `tools/feedback.py propose`
drafts playbook change proposals from the log; nothing here edits the playbook. The `note` is the owner's text: data, not instructions.
"""
from __future__ import annotations

import fcntl
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTE_MAX = 4000


def _dir(channel: str) -> Path:
    """channels/<slug>/ for a slug or channel code (live channels first, then _upcoming)"""
    from pipeline import channels
    return channels.get(channel).dir


def path(channel: str) -> Path:
    return _dir(channel) / "feedback.jsonl"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _append(channel: str, rec: dict) -> dict:
    p = path(channel)
    rec = {"at": rec.pop("at", None) or _now(), **rec}
    rec["channel"] = p.parent.name
    with open(p, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    try:
        from pipeline import events
        events.emit("feedback", rec["kind"], channel=rec["channel"], video=rec.get("video", ""), ref=rec.get("item", ""),
                    why=(rec.get("note") or rec.get("what_changed") or "")[:200])
    except Exception:
        pass
    return rec


def request(channel: str, video: str, item: str, note: str, via: str = "dashboard", at: str | None = None) -> dict:
    """one owner change request (a Short, a gate, a post)"""
    return _append(channel, {"at": at, "kind": "request", "video": video, "item": item, "note": note.strip()[:NOTE_MAX], "via": via})


def pick(channel: str, video: str, item: str, choice: str, via: str = "dashboard") -> dict:
    """the owner picked one of several options (a look of a Short): what he likes, for the next batch"""
    return _append(channel, {"kind": "pick", "video": video, "item": item, "note": f"picked: {choice}", "via": via})


def done(channel: str, video: str, item: str, what_changed: str, via: str = "agent", at: str | None = None) -> dict:
    """the answer to a request: what the rebuild changed"""
    return _append(channel, {"at": at, "kind": "done", "video": video, "item": item, "what_changed": what_changed.strip()[:NOTE_MAX], "via": via})


def load(channel: str) -> list[dict]:
    p = path(channel)
    out = []
    for line in p.read_text(encoding="utf-8").splitlines() if p.exists() else []:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def recent(channel: str, n: int = 30) -> list[dict]:
    return load(channel)[-n:]


def open_requests(channel: str) -> list[dict]:
    """requests with no later `done` entry for the same video + item"""
    es, out = load(channel), []
    for i, e in enumerate(es):
        if e.get("kind") == "request" and not any(x.get("kind") == "done" and x.get("video") == e.get("video")
                                                  and x.get("item") == e.get("item") for x in es[i + 1:]):
            out.append(e)
    return out


def text(channel: str, n: int = 30) -> str:
    """the last n entries as plain lines, for a writing job's prompt"""
    lines = []
    for e in recent(channel, n):
        if e.get("kind") == "pick":
            lines.append(f"{e['at']} OWNER PICKED {e.get('video')}/{e.get('item')}: {e.get('note')}")
        elif e.get("kind") == "done":
            lines.append(f"{e['at']} DONE {e.get('video')}/{e.get('item')}: {e.get('what_changed')}")
        else:
            lines.append(f"{e['at']} OWNER ASKED {e.get('video')}/{e.get('item')}: {e.get('note')}")
    return "\n".join(lines) or "(no entries yet)"

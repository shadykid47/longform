"""Which review items have a change request from the owner, and which were rebuilt since.

The durable record is review-notes.md in the video folder (every "Request changes" and "Add note" on the
dashboard appends "## <YYYY-MM-DD HH:MM>: <what> (from the dashboard)" plus the note text), and the
`notes` list of a social-queue post. Rebuilds rewrite the Shorts manifest and gate files, so nothing is
kept there; the mark is derived on read, the same for every channel:

  state "changes"  the newest note is newer than the item's files: waiting for the rebuild
  state "updated"  the item's files were rebuilt after the newest note: review it again

`what` in a note heading: "Short <n> (<short id>)" for a Short, "<gate> gate" for a gate. The marks go away
by themselves when the item is approved (callers only ask for items still waiting for review).
Pure functions; no writes.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

_HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2} \d{2}:\d{2}): (.+?) \(from the dashboard\)\s*$")
SLACK_S = 90   # a file touched this soon after the note (a render already running) does not count as "rebuilt"


def notes(vdir: Path) -> list[dict]:
    """[{at, what, text}] from review-notes.md, oldest first."""
    try:
        lines = (Path(vdir) / "review-notes.md").read_text().splitlines()
    except OSError:
        return []
    out, cur = [], None
    for ln in lines:
        m = _HEAD.match(ln)
        if m:
            cur = {"at": m.group(1), "what": m.group(2), "text": []}
            out.append(cur)
        elif ln.startswith("## "):
            cur = None
        elif cur is not None:
            cur["text"].append(ln)
    for n in out:
        n["text"] = "\n".join(n["text"]).strip()
    return out


def _ts(s: str) -> float:
    try:
        return datetime.strptime(s[:16], "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        return 0.0


def _mark(at: str, text: str, files) -> dict:
    newest = 0.0
    for f in files or []:
        try:
            newest = max(newest, Path(f).stat().st_mtime)
        except OSError:
            pass
    rebuilt = newest > _ts(at) + SLACK_S
    out = {"state": "updated" if rebuilt else "changes", "at": at, "note": text}
    if rebuilt:
        out["revised_at"] = datetime.fromtimestamp(newest).strftime("%Y-%m-%d %H:%M")
    return out


def for_short(vdir: Path, short_id: str, files) -> dict | None:
    pat = re.compile(r"^Short \d+ \(" + re.escape(str(short_id)) + r"\)$")
    mine = [n for n in notes(vdir) if pat.match(n["what"])]
    return _mark(mine[-1]["at"], mine[-1]["text"], files) if mine else None


def for_gate(vdir: Path, gate: str, files) -> dict | None:
    mine = [n for n in notes(vdir) if n["what"].startswith(f"{gate} gate")]
    return _mark(mine[-1]["at"], mine[-1]["text"], files) if mine else None


def for_post(post: dict, files) -> dict | None:
    ns = [n for n in (post.get("notes") or []) if n.get("text")]
    return _mark(str(ns[-1].get("at") or ""), ns[-1]["text"], files) if ns else None

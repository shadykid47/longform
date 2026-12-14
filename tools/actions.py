"""Work the dashboard starts for a long video: the next stage after a gate, fixes, re-renders, new videos, topic ideas.

Moved out of tools/telegram_bot.py on 10 Dec 2026 when Telegram became notifications only (Shubham: "keep things on
the dashboard"). Called by tools/dashboard/server.py. Every function queues a render-queue job (tools/jobs.py) and
returns one line for the dashboard toast. Nothing here approves a gate, uploads or posts.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import jobs  # noqa: E402
from pipeline import gates  # noqa: E402

from pipeline import recipe  # noqa: E402


def _queue(name: str, spec: dict) -> str:
    """Queue a recipe's job spec (pipeline/recipe.py claude() / cmd()); returns the job id."""
    if "claude" in spec:
        return jobs.claude(name, spec["claude"], spec["title"])
    return jobs.start(name, spec["argv"], spec["title"], remote_ok=bool(spec.get("remote_ok")))


def job_next(ch: str, vid: str, after: str) -> str:
    """Start the work that follows an approved gate. The steps are the channel's: channels/<slug>/recipe.py."""
    r, d = recipe.get(ch), gates.vdir(ch, vid)
    if after == "topic":
        return f"script job queued ({_queue(f'script-{vid}', r.script_job(vid, d))})"
    seq = gates.order(ch)
    if after == "script" and "direction" in seq:
        return f"direction pack job queued ({_queue(f'direction-{vid}', r.direction_job(vid, d))})"
    if after == seq[seq.index("draft") - 1]:
        return f"draft job queued ({_queue(f'draft-{vid}', r.draft_job(vid, d))})"
    if after == "draft":
        return final_render(ch, vid)
    return r.after_final


def final_render(ch: str, vid: str) -> str:
    if gates.status(ch, vid, "draft") != "approved":
        raise ValueError(f"{vid}: approve the draft first")
    jid = _queue(f"final-{vid}", recipe.get(ch).final_job(vid, gates.vdir(ch, vid)))
    return f"full render queued ({jid}); the final gate opens when it is done"


def rerender(ch: str, vid: str, chapters: list[str]) -> str:
    """Re-render part of a video: named chapters or the changed chunks, as the channel's recipe decides."""
    if gates.status(ch, vid, "draft") != "approved":
        raise ValueError(f"{vid}: approve the draft first")
    spec, what = recipe.get(ch).rerender_job(vid, gates.vdir(ch, vid), chapters)
    return f"re-render of {what} queued ({_queue(f'rerender-{vid}', spec)})"


def fix_job(ch: str, vid: str, gate: str | None = None) -> str:
    rel = gates.vdir(ch, vid).relative_to(ROOT)
    task = (f"{gates.NAMES[ch]} video `{rel}`: Shubham left change notes on the dashboard"
            + (f" on the {gate} gate" if gate else "") + f". Read `{rel}/review-notes.md` (newest entries first) and make "
            "the changes. Re-render only what changed, staying within approved gates: a draft-stage fix re-runs the draft "
            "render; a final-stage fix re-renders only what changed"
            + (f" ({recipe.get(ch).fix_hint})" if recipe.get(ch).fix_hint else "") + ". Queue renders with "
            "`python -m pipeline.renderq submit ... -- <command>` instead of running them inline. Then add a line under "
            "the note saying what you did.")
    return f"fix job queued ({jobs.claude(f'fix-{vid}', task, f'fix {vid}')})"


def more_topics(ch: str, vid: str) -> str:
    rel = gates.vdir(ch, vid).relative_to(ROOT)
    jid = jobs.claude(f"topics-{vid}", (
        f"{gates.NAMES[ch]} video `{rel}`: Shubham wants different topic ideas. Read `{rel}/topic-proposals.json` and "
        f"`{rel}/review-notes.md` if present, then rewrite topic-proposals.json with 3 new options (none of the old ones)."),
        f"new topic ideas for {vid}")
    return f"new topic ideas queued ({jid})"


def new_video(ch: str, topic: str = "") -> str:
    vid = gates.new_video(ch, topic)
    rel = gates.vdir(ch, vid).relative_to(ROOT)
    guide = recipe.get(ch).topic_guide
    jid = jobs.claude(f"topics-{vid}", (
        f"New {gates.NAMES[ch]} long video, folder `{rel}`. Write `{rel}/topic-proposals.json` with 3 options"
        + (f" built around Shubham's idea: “{topic}” (different angles on it)" if topic else
           ", researched from current trends") + f". Fit the channel ({guide}); check docs/topic-log.md for repeats. "
        "Write only the proposals: the topic gate goes to Shubham."), f"topic ideas for {vid}")
    return f"{vid} created; topic ideas queued ({jid})"


def last_approved(ch: str, vid: str) -> str | None:
    last = None
    for g in gates.GATES:
        if gates.status(ch, vid, g) == "approved":
            last = g
        else:
            break
    return last


# ---- Music page (dashboard): the owner approves tracks and edits their words; nothing here is automatic ----
def music_status(track_id: str, status: str, note: str = "") -> str:
    from pipeline import music
    if status not in ("approved", "rejected"):
        raise ValueError("status must be approved or rejected")
    t = music.set_status(track_id, status, note)
    return f"music {t['id']}: {status}"


def music_tag(track_id: str, moods, tags, description, credit) -> str:
    from pipeline import music
    t = music.set_words(track_id, moods, tags, description, credit)
    return f"music {t['id']}: words saved"


def music_generate(slug: str) -> str:
    """Queue ACE-Step takes (RunPod GPU) for the channel's emptiest mood x energy cells; they return as pending."""
    from pipeline import channels, musicgen
    try:
        slug = channels.get(slug).slug
    except KeyError as e:
        raise ValueError(str(e))
    needs = musicgen.gap_needs(slug, 4)
    if not needs:
        return f"{slug}: no gaps to fill"
    jid = musicgen.request(slug, needs, 90, 3)
    return f"{slug}: music generation queued ({jid}), {len(needs)} cells x 3 takes; they arrive as pending tracks"


def music_index() -> str:
    """Scan assets/music/inbox/<source>/ and measure new tracks (~5 s each) through the render queue."""
    jid = jobs.start("music-index", [jobs.PY, str(ROOT / "tools" / "music.py"), "index"], "re-index music library")
    return f"music re-index queued ({jid}); new tracks arrive as pending"


# ---- owner feedback log and Short looks (13 Dec 2026) ----
def log_changes(ch: str, vid: str, item: str, note: str, via: str = "dashboard") -> None:
    """Every "Request changes" the owner sends (a Short, a gate, a post) goes to channels/<slug>/feedback.jsonl
    (pipeline/feedback.py), which every writing job reads first. Never raises: the request itself is already saved."""
    try:
        from pipeline import feedback
        feedback.request(ch, vid, item, note, via=via)
    except Exception as e:  # noqa: BLE001
        print(f"feedback log: {e}", file=sys.stderr)


def short_pick_look(ch: str, vid: str, sid: str, look: str) -> str:
    """Make one look of a Short the Short's own file (pipeline/short_variants.pick). Does not approve it."""
    from pipeline import channels, short_variants
    slug = channels.get(ch).slug
    msg = short_variants.pick(slug, gates.vdir(ch, vid), sid, look, via="dashboard")
    try:
        from pipeline import feedback
        feedback.pick(ch, vid, f"Short ({sid})", look)
    except Exception as e:  # noqa: BLE001
        print(f"feedback log: {e}", file=sys.stderr)
    return msg

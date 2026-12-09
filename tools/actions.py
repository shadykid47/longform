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

PY = str(ROOT / ".venv" / "bin" / "python")
FC_BUILD = "channels/fallen-crowns/build.py"


def _m2m_videos() -> Path:
    return gates.vdir("m2m", "_").parent


def m2m_has_llm_files(vid: str) -> bool:
    d = _m2m_videos() / vid
    try:
        n = len(json.loads((d / "outline.json").read_text())["chapters"])
    except Exception:
        return False
    return all((d / "scenes" / f"ch{i:02d}.json").exists() for i in range(1, n + 1)) and (d / "package.json").exists()


def m2m_look(vid: str) -> str:
    """'iso' (Isometric renderer, ai-startups on) unless the video was already built in the old Halftone Dossier."""
    d = _m2m_videos() / vid
    return "dossier" if (d / "dossier").is_dir() and not (d / "iso").is_dir() else "iso"


def job_next(ch: str, vid: str, after: str) -> str:
    """Start the work that follows an approved gate."""
    d = gates.vdir(ch, vid)
    rel = d.relative_to(ROOT)
    if after == "topic":
        if ch == "m2m":
            task = (f"Mark2Market video `{vid}`: the topic gate is approved (state.json `topic`, and `topic-proposals.json` "
                    f"`chosen`). Research it and write the full script to channels/mark2market/scripts/{vid}.md following "
                    "docs/mark2market-production-standard.md and the existing scripts in that folder (35–40 min, acts, "
                    "[VERIFY] on every fact Shubham must check). Log the pick in docs/topic-log.md. Then run "
                    f"`.venv/bin/python run.py import {vid} channels/mark2market/scripts/{vid}.md`. Stop there: the script "
                    "gate goes to Shubham.")
        else:
            task = (f"Fallen Crowns video folder `{rel}`: the topic gate is approved (gates.json `topic`, "
                    "`topic-proposals.json` `chosen`). Draft `narration.txt` (about 135 wpm, 40–60 min, numbers written as "
                    "spoken), `factcheck.md` and `visual-plan.md`, and a STATUS.md, as daily-run-prompt-fallen-crowns.md "
                    "step 4 describes. Mark every fact that needs Shubham's check. Log it in docs/topic-log.md. Stop there.")
        return f"script job queued ({jobs.claude(f'script-{vid}', task, f'script for {vid}')})"
    if after == "script":
        if ch == "m2m":
            if m2m_has_llm_files(vid):
                jid = jobs.start(f"draft-{vid}", [PY, "run.py", "go", vid], f"draft render of {vid}")
            else:
                jid = jobs.claude(f"draft-{vid}", (
                    f"Mark2Market video `{vid}`: the script gate is approved. Run `.venv/bin/python run.py go {vid}`. "
                    "When it stops for a missing LLM file, write it (scenes/chNN.json per prompts/scenes.md for every "
                    "chapter; package.json per prompts/package.md) and run `go` again, until the render and package "
                    "stages are done. Don't run the iso build.sh: the draft gate goes to Shubham first."),
                    f"draft render of {vid}")
        else:
            jid = jobs.claude(f"draft-{vid}", (
                f"Fallen Crowns video folder `{rel}`: the script gate is approved. Make the draft: run `sh plates/gen.sh` "
                "in the folder (skip on Antigravity quota) and `style/plates/ink_alpha.py` on new plates, write "
                f"scenes.json if it is missing (see STYLE.md and style/film.js), check with `{PY} {FC_BUILD} {rel} --check`, "
                f"then queue the draft render: `{PY} -m pipeline.renderq submit --channel fallen-crowns --video {vid} "
                f"--kind render:fc-draft -- {PY} {FC_BUILD} {rel} --draft`. Update STATUS.md. Don't run a full render."),
                f"draft for {vid}")
        return f"draft job queued ({jid})"
    if after == "draft":
        return final_render(ch, vid)
    return "nothing more to build: uploads go per the week plan" if ch == "m2m" else \
        "recorded; it uploads once the remaining upload.md items are ticked"


def final_render(ch: str, vid: str) -> str:
    if gates.status(ch, vid, "draft") != "approved":
        raise ValueError(f"{vid}: approve the draft first")
    d = gates.vdir(ch, vid)
    if ch == "m2m":
        look = m2m_look(vid)
        jid = jobs.start(f"final-{vid}", ["sh", f"channels/mark2market/{look}/build.sh", vid], f"{look} build of {vid}",
                         remote_ok=True)
    else:
        rel = str(d.relative_to(ROOT))
        jid = jobs.start(f"final-{vid}", ["bash", "-c", f'"{PY}" {FC_BUILD} "{rel}" && "{PY}" channels/fallen-crowns/shorts.py "{rel}"'],
                         f"full render of {vid}", remote_ok=True)
    return f"full render queued ({jid}); the final gate opens when it is done"


def rerender(ch: str, vid: str, chapters: list[str]) -> str:
    """M2M: re-render the named chapters (deletes their mp4 first). FC: re-render the changed chunks."""
    if gates.status(ch, vid, "draft") != "approved":
        raise ValueError(f"{vid}: approve the draft first")
    if ch == "m2m":
        chs = [c.lower() for c in chapters if c.lower().startswith("ch") and c[2:].isdigit()]
        if not chs:
            raise ValueError("name the chapters, e.g. ch05 ch07")
        look = m2m_look(vid)
        for c in chs:
            (_m2m_videos() / vid / look / f"{c}.mp4").unlink(missing_ok=True)
        jid = jobs.start(f"rerender-{vid}", ["sh", f"channels/mark2market/{look}/build.sh", vid, *chs],
                         f"re-render {vid} {' '.join(chs)}", remote_ok=True)
        return f"re-render of {' '.join(chs)} queued ({jid})"
    rel = str(gates.vdir(ch, vid).relative_to(ROOT))
    jid = jobs.start(f"rerender-{vid}", [PY, FC_BUILD, rel], f"re-render changed chunks of {vid}", remote_ok=True)
    return f"re-render of the changed chunks queued ({jid})"


def fix_job(ch: str, vid: str, gate: str | None = None) -> str:
    rel = gates.vdir(ch, vid).relative_to(ROOT)
    task = (f"{gates.NAMES[ch]} video `{rel}`: Shubham left change notes on the dashboard"
            + (f" on the {gate} gate" if gate else "") + f". Read `{rel}/review-notes.md` (newest entries first) and make "
            "the changes. Re-render only what changed, staying within approved gates: a draft-stage fix re-runs the draft "
            "render; a final-stage fix re-renders only the changed chapters (M2M: delete iso/chNN.mp4 and run "
            "`sh channels/mark2market/iso/build.sh <id> chNN`; FC: build.py re-renders changed chunks). Queue renders with "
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
    guide = ("docs/mark2market-production-standard.md and what has worked on the channel" if ch == "m2m"
             else "channels/fallen-crowns/STYLE.md and channel.yaml (empires and collapses)")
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

"""Fallen Crowns production recipe (contract: pipeline/recipe.py). Moved here from pipeline/gates.py and
tools/actions.py on 11 Dec 2026 so shared code no longer branches on the channel.

Pipeline: narration.txt + factcheck.md (script gate), plates + scenes.json, build.py --draft (draft gate), full
build.py + shorts.py (final gate). Gate state lives in the video's gates.json (the Base default); build.py records
whether final.mp4 came from a draft or a full render (gates.mark_render).
"""
from __future__ import annotations

from pathlib import Path

from pipeline.recipe import PY, ROOT, Base, claude, cmd

HERE = Path(__file__).resolve().parent
REL = HERE.relative_to(ROOT)          # channels/fallen-crowns
BUILD = f"{REL}/build.py"


class Recipe(Base):
    topic_guide = f"{REL}/STYLE.md and channel.yaml (empires and collapses)"
    fix_hint = "build.py re-renders only the changed chunks"
    after_final = "recorded; it uploads once the remaining upload.md items are ticked"
    rerender_help = "Re-renders the chunks that changed since the last render."

    # --- what each gate reviews ---------------------------------------------------------------
    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        if name == "script":
            n = d / "narration.txt"
            return [n] + [p for p in [d / "factcheck.md"] if p.exists()] if n.exists() else None
        f = d / "final.mp4"
        if name == "draft":
            return [f] if f.exists() and data.get("last_render") == "draft" else None
        if name == "final":
            if f.exists() and data.get("last_render") == "full":
                return [f] + [p for p in [d / "upload.md", d / "thumbnail.jpg"] if p.exists()]
        return None

    # --- production ---------------------------------------------------------------------------
    def script_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the topic gate is approved (gates.json `topic`, "
            "`topic-proposals.json` `chosen`). Draft `narration.txt` (about 135 wpm, 40–60 min, numbers written as "
            "spoken), `factcheck.md` and `visual-plan.md`, and a STATUS.md, as daily-run-prompt-fallen-crowns.md "
            "step 4 describes. Mark every fact that needs Shubham's check. Log it in docs/topic-log.md. Stop there.",
            f"script for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the script gate is approved. Make the draft: run `sh plates/gen.sh` "
            "in the folder (skip on Antigravity quota) and `style/plates/ink_alpha.py` on new plates, write "
            f"scenes.json if it is missing (see STYLE.md and style/film.js), check with `{PY} {BUILD} {rel} --check`, "
            f"then queue the draft render: `{PY} -m pipeline.renderq submit --channel {self.slug} --video {vid} "
            f"--kind render:fc-draft -- {PY} {BUILD} {rel} --draft`. Update STATUS.md. Don't run a full render.",
            f"draft for {vid}")

    def final_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return cmd(["bash", "-c", f'"{PY}" {BUILD} "{rel}" && "{PY}" {REL}/shorts.py "{rel}"'],
                   f"full render of {vid}", remote_ok=True)

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        return (cmd([PY, BUILD, str(d.relative_to(ROOT))], f"re-render changed chunks of {vid}", remote_ok=True),
                "the changed chunks")

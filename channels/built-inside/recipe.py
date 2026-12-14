"""Built Inside production recipe (contract: pipeline/recipe.py). Written 14 Dec 2026 at launch step 6, while the
channel is `gated`.

What works today: gate storage (the video's gates.json, the Base default), the topic gate, and the script gate
(narration.txt + factcheck.md, the claims ledger, + mechanism-spec.md, the parts spec a second model checks).

What does not exist yet: a film renderer for any mechanism. The look pilot (pilot/film/, the Swiss lever escapement)
is one hand-built mechanism, not a film builder. Until channels/built-inside/build.py exists, the draft, full render,
re-render, direction pack and native Shorts refuse with a message that says so, instead of running another channel's
steps. When the builder lands: implement draft_job / final_job / rerender_job here (queue on the GCP worker, as
Fallen Crowns does), then timeline / render_stills / render_clip and set can_direct to use the direction gate.
"""
from __future__ import annotations

import re
from pathlib import Path

from pipeline.recipe import PY, ROOT, Base, NoRecipe, claude

HERE = Path(__file__).resolve().parent
REL = HERE.relative_to(ROOT)          # channels/built-inside
BIBLE = f"{REL}/bible"
HEADING = re.compile(r"^#\s*((?:COLD OPEN|CHAPTER|EPILOGUE|PROLOGUE|PART|CORRECTIONS)\b.*)$")
NO_RENDERER = ("Built Inside has no film renderer yet: the look pilot (channels/built-inside/pilot/film/) renders one "
               "mechanism only. The {what} waits until channels/built-inside/build.py exists (see recipe.py).")


class Recipe(Base):
    topic_guide = f"{BIBLE}/channel.md, {REL}/topics.md and channel.yaml (hidden systems and everyday machines)"
    after_final = "recorded; the channel is gated, so nothing uploads until Shubham sets it live"

    # --- what each gate reviews ---------------------------------------------------------------
    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        if name == "script":
            n = d / "narration.txt"
            extra = [p for p in (d / "factcheck.md", d / "mechanism-spec.md") if p.exists()]
            return [n] + extra if n.exists() else None
        if name == "direction":
            return super().artifact(d, name, data)
        f = d / "final.mp4"
        if name == "draft":
            return [f] if f.exists() and data.get("last_render") == "draft" else None
        if name == "final":
            if f.exists() and data.get("last_render") == "full":
                return [f] + [p for p in [d / "upload.md", d / "thumbnail.jpg"] if p.exists()]
        return None

    # --- production -------------------------------------------------------------------------------
    def script_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Built Inside video folder `{rel}`: the topic gate is approved (gates.json `topic`, "
            f"`topic-proposals.json` `chosen`). First read every file in `{BIBLE}/` (channel.md, long-story.md, "
            "long-hooks.md, narration.md, rules.yaml, learnings.md); the script follows them, and accuracy comes "
            "before everything. Write, as docs/daily-run-prompt-built-inside.md step 4 describes: `narration.txt` "
            "(numbers written as spoken; sections as `# COLD OPEN`, `# CHAPTER ONE: ...` note lines), `factcheck.md` "
            "(the claims ledger: every number, count, part order, flow and state on its own line with a source URL; "
            "mark every claim Shubham must check `[VERIFY]`), `mechanism-spec.md` (parts, positions, motion, timing "
            "and directions, each sourced, in the form of pilot/escapement-spec.md), `visual-plan.md` and STATUS.md. "
            "Then have a second, independent agent check mechanism-spec.md against the sources the way "
            "pilot/escapement-check.md did, write its verdict to `mechanism-check.md`, and fix every A-severity item. "
            f"Lint with `{PY} tools/direction.py lint {self.slug} {vid}` and fix what it names (brief errors are "
            "expected at this stage). Log the pick in docs/topic-log.md (channel: Built Inside). Stop there.",
            f"script for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        raise NoRecipe(NO_RENDERER.format(what="draft render"))

    def final_job(self, vid: str, d: Path) -> dict:
        raise NoRecipe(NO_RENDERER.format(what="full render"))

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        raise NoRecipe(NO_RENDERER.format(what="re-render"))

    def short_job(self, vid: str, d: Path, short_id: str) -> dict:
        raise NoRecipe(NO_RENDERER.format(what="native Short") + " The pilot Short builder is "
                       f"{REL}/short_build.py (escapement only).")

    # --- script reading (lints, retro) -------------------------------------------------------------
    def script_sections(self, d: Path) -> list[tuple[str, str]]:
        """Sections are the `# COLD OPEN` / `# CHAPTER ...` note lines of narration.txt; other `#` lines are notes."""
        n = d / "narration.txt"
        if not n.exists():
            return []
        out, title, cur = [], "COLD OPEN", []
        for line in n.read_text().splitlines():
            m = HEADING.match(line.strip())
            if m:
                if "".join(cur).strip():
                    out.append((title, "\n".join(cur).strip()))
                title, cur = m.group(1).strip(), []
            elif not line.lstrip().startswith("#"):
                cur.append(line)
        if "".join(cur).strip():
            out.append((title, "\n".join(cur).strip()))
        return out

    def script_text(self, d: Path) -> str:
        return "\n\n".join(t for _, t in self.script_sections(d))

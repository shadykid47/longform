"""Mark2Market production recipe (contract: pipeline/recipe.py). Moved here from pipeline/gates.py and tools/actions.py
on 11 Dec 2026 so shared code no longer branches on the channel.

Pipeline: run.py stages (script import, narration, scenes, draft render, package), then the Isometric Infographic
build (iso/build.sh, from ai-startups on; older videos use dossier/build.sh). Gate state lives inside the video's
state.json, next to the pipeline's own progress.
"""
from __future__ import annotations

import json
from pathlib import Path

from pipeline.recipe import PY, ROOT, Base, claude, cmd

HERE = Path(__file__).resolve().parent
REL = HERE.relative_to(ROOT)          # channels/mark2market
# keys the gates write into state.json; everything else (done, log, cost...) belongs to the run.py pipeline
GATE_KEYS = ("gates", "paused", "approved", "review_status", "approved_via", "topic", "topic_hint")


class Recipe(Base):
    topic_guide = "docs/mark2market-production-standard.md and what has worked on the channel"
    fix_hint = (f"delete iso/chNN.mp4 of the changed chapters and run `sh {REL}/iso/build.sh <id> chNN`")
    after_final = "nothing more to build: uploads go per the week plan"
    rerender_chapters = True
    rerender_help = "Name the chapters to re-render, e.g. ch05 ch07. Their current renders are deleted first."

    # --- gate storage: state.json through core.Video ------------------------------------------
    def video(self, d: Path):
        from pipeline.core import Video  # lazy: core loads config.yaml and .env
        return Video(d.name, base=d.parent)

    def load_gates(self, d: Path) -> dict:
        return json.loads(json.dumps(self.video(d).state))

    def save_gates(self, d: Path, data: dict):
        # re-read through Video and change only the gate keys (plus new log lines), so a concurrent stage's
        # progress isn't overwritten by this older copy
        v = self.video(d)
        for k in GATE_KEYS:
            if k in data:
                v.state[k] = data[k]
        known = set(v.state.get("log", []))
        v.state.setdefault("log", []).extend(l for l in data.get("log", []) if l not in known)
        v.save(own=GATE_KEYS)

    def on_gate(self, name: str, status: str, data: dict, via: str):
        if name != "final":
            return
        if status == "approved":
            data.update(approved=True, review_status="approved", approved_via=via)
        elif status == "changes":
            # changes asked after an approval take the approval back: publish.upload must not run on the old yes
            data.update(approved=False, review_status="changes_requested")

    # --- what each gate reviews ---------------------------------------------------------------
    def script_source(self, d: Path, data: dict | None = None) -> Path | None:
        """The imported script (state.imported_from), else None."""
        if not d.is_dir():
            return None
        src = (data if data is not None else self.load_gates(d)).get("imported_from")
        if not src:
            return None
        sp = Path(src) if Path(src).is_absolute() else ROOT / src
        if not sp.exists():
            sp = HERE / "scripts" / Path(src).name
        return sp if sp.exists() else None

    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        from pipeline.core import finished_cut
        if name == "script":
            src = self.script_source(d, data)
            return ([src] if src else sorted((d / "script").glob("ch??.md"))) or None
        if name == "draft":
            # The isometric cut is the Mark2Market look (from ai-startups on): review it when it exists, never the
            # plain run.py final.mp4 behind it (Shubham saw the old look in the draft gate on 9 Dec).
            cut, f = finished_cut(d), d / "final.mp4"
            if cut:
                return [cut]
            return [f] if f.exists() and "render" in data.get("done", []) else None
        if name == "final":
            f, pk = finished_cut(d), d / "package.json"
            return [f, pk] + [p for p in [d / "thumbnail.jpg"] if p.exists()] if f and pk.exists() else None
        return None

    # --- production ---------------------------------------------------------------------------
    def look(self, d: Path) -> str:
        """'iso' (Isometric renderer, ai-startups on) unless the video was already built in the old Halftone Dossier."""
        return "dossier" if (d / "dossier").is_dir() and not (d / "iso").is_dir() else "iso"

    def has_llm_files(self, d: Path) -> bool:
        try:
            n = len(json.loads((d / "outline.json").read_text())["chapters"])
        except Exception:
            return False
        return all((d / "scenes" / f"ch{i:02d}.json").exists() for i in range(1, n + 1)) and (d / "package.json").exists()

    def script_job(self, vid: str, d: Path) -> dict:
        return claude(
            f"Mark2Market video `{vid}`: the topic gate is approved (state.json `topic`, and `topic-proposals.json` "
            f"`chosen`). Research it and write the full script to {REL}/scripts/{vid}.md following "
            "docs/mark2market-production-standard.md and the existing scripts in that folder (35–40 min, acts, "
            "[VERIFY] on every fact Shubham must check). Log the pick in docs/topic-log.md. Then run "
            f"`.venv/bin/python run.py import {vid} {REL}/scripts/{vid}.md`. Stop there: the script "
            "gate goes to Shubham.", f"script for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        if self.has_llm_files(d):
            return cmd([PY, "run.py", "go", vid], f"draft render of {vid}")
        return claude(
            f"Mark2Market video `{vid}`: the script gate is approved. Run `.venv/bin/python run.py go {vid}`. "
            "When it stops for a missing LLM file, write it (scenes/chNN.json per prompts/scenes.md for every "
            "chapter; package.json per prompts/package.md) and run `go` again, until the render and package "
            "stages are done. Don't run the iso build.sh: the draft gate goes to Shubham first.",
            f"draft render of {vid}")

    def final_job(self, vid: str, d: Path) -> dict:
        look = self.look(d)
        return cmd(["sh", f"{REL}/{look}/build.sh", vid], f"{look} build of {vid}", remote_ok=True)

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        chs = [c.lower() for c in chapters if c.lower().startswith("ch") and c[2:].isdigit()]
        if not chs:
            raise ValueError("name the chapters, e.g. ch05 ch07")
        look = self.look(d)
        for c in chs:
            (d / look / f"{c}.mp4").unlink(missing_ok=True)
        return (cmd(["sh", f"{REL}/{look}/build.sh", vid, *chs], f"re-render {vid} {' '.join(chs)}", remote_ok=True),
                " ".join(chs))

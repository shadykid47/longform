"""Channel adapter: everything that differs between channels in production lives in channels/<slug>/recipe.py.

Shared code (pipeline/gates.py, tools/actions.py, the dashboard) never branches on a channel. It asks the channel's
recipe: recipe.get("m2m") or recipe.get("fallen-crowns") returns that channel's Recipe object. A recipe answers:

  where gate state is stored        load_gates(d), save_gates(d, data), on_gate(name, status, data, via)
  what each gate reviews            artifact(d, gate, data) -> files, or None while not ready
  which gates its videos pass       gates (default topic, script, draft, final; "direction" when it has a pack builder)
  how each stage is produced        script_job, direction_job, draft_job, final_job, rerender_job -> a job spec
                                    (claude() or cmd()); direction_pack() renders the cheap stills and the hook
  wording for prompts and the page  topic_guide, fix_hint, after_final, rerender_chapters, rerender_help

`d` is always the video folder (gates.vdir(code, vid)); recipes never build that path themselves.

A new channel: copy the recipe.py of the channel whose renderer it shares, edit paths and prompts, set its status in
channel.yaml. No shared file changes. A channel without recipe.py still gets generic gate storage (gates.json) and
the topic gate, and every production action refuses with a clear message (NoRecipe) instead of running another
channel's steps. Checklist: docs/ops/README.md "Launching a channel".
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from pipeline import channels

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / ".venv" / "bin" / "python")


class NoRecipe(ValueError):
    """The channel has no recipe for this step (a ValueError: the dashboard shows the message as a refusal)."""


def claude(task: str, title: str) -> dict:
    """Job spec: a `claude -p` job with this task (scripts, scene files, fixes)."""
    return {"claude": task, "title": title}


def cmd(argv: list[str], title: str, remote_ok: bool = False) -> dict:
    """Job spec: a command. remote_ok: a pure builder (reads gates, never opens them or uploads) that the remote
    render workers may run."""
    return {"argv": [str(a) for a in argv], "title": title, "remote_ok": remote_ok}


class Base:
    """Defaults for every channel. Channel recipes subclass this as `Recipe`."""
    has_recipe = False
    gates = ("topic", "script", "draft", "final")   # add "direction" once the channel has a bible and a pack builder
    topic_guide = "the channel's channel.yaml (niche, audience, tone)"
    fix_hint = ""                    # how a final-stage fix re-renders only what changed, for the fix prompt
    after_final = "recorded"         # the line shown after the final gate is approved
    rerender_chapters = False        # True: the owner names chapters to re-render (the page asks for them)
    rerender_help = "Re-renders the parts that changed since the last render."

    def __init__(self, channel: channels.Channel):
        self.channel = channel
        self.code, self.slug, self.name, self.dir = channel.code, channel.slug, channel.name, channel.dir

    # --- gate storage ------------------------------------------------------------------
    def load_gates(self, d: Path) -> dict:
        p = d / "gates.json"
        return json.loads(p.read_text()) if p.exists() else {}

    def save_gates(self, d: Path, data: dict):
        d.mkdir(parents=True, exist_ok=True)
        p = d / "gates.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        tmp.replace(p)

    def on_gate(self, name: str, status: str, data: dict, via: str):
        """Side effects of a gate change on the stored data (e.g. Mark2Market's state.approved)."""

    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        """Files that make up the review of the script, draft or final gate; None while not ready. (The topic gate
        is the same for every channel: topic-proposals.json, handled in pipeline/gates.py.)"""
        return None

    # --- production: each returns a job spec (claude() or cmd()) ------------------------------
    def _none(self, what: str):
        raise NoRecipe(f"{self.name} has no production recipe yet, so the {what} cannot be started from the dashboard: "
                       f"add channels/{self.slug}/recipe.py (contract: pipeline/recipe.py)")

    def script_job(self, vid: str, d: Path) -> dict:
        self._none("script")

    def draft_job(self, vid: str, d: Path) -> dict:
        self._none("draft")

    def final_job(self, vid: str, d: Path) -> dict:
        self._none("full render")

    def direction_job(self, vid: str, d: Path) -> dict:
        """The job that writes the direction pack (brief, key scenes) and builds it with tools/direction.py."""
        self._none("direction pack")

    def direction_pack(self, d: Path, out: Path, rules: dict, log=print) -> dict:
        """Renderer side of tools/direction.py pack: stills of the hook and the key scenes, and the rendered hook.
        Returns {"stills": [{"file", "t", "label", "group"}], "hook": Path | None, "timing": "real" | "estimated",
        "seconds": film length, "notes": [...]}. Runs on the server in minutes: no GPU, no long render."""
        self._none("direction pack")

    def script_text(self, d: Path) -> str:
        """The narration as spoken (no notes, no markup), for the lints. '' while there is no script."""
        return ""

    def narration_seconds(self, d: Path) -> float | None:
        """Length of the finished narration, when it exists (the lints then use the real pace)."""
        return None

    def script_sections(self, d: Path) -> list[tuple[str, str]]:
        """[(section title, spoken text)] in order; the first section is the cold open."""
        return []

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        """(job spec, what the toast says is being re-rendered)."""
        self._none("re-render")


_cache: dict = {}
_chans: dict = {"stamp": None, "by": {}}


def _channel(key: str) -> channels.Channel:
    """channels.get() without parsing every channel.yaml on each call (gates are read on every dashboard poll)."""
    files = list((ROOT / "channels").glob("*/channel.yaml")) + list((ROOT / "channels/_upcoming").glob("*/channel.yaml"))
    stamp = tuple(sorted((str(f), f.stat().st_mtime) for f in files))
    if stamp != _chans["stamp"]:
        _chans.update(stamp=stamp, by={k: c for c in channels.load_all() for k in (c.slug, c.code)})
    if key not in _chans["by"]:
        raise KeyError(f"unknown channel {key!r}")
    return _chans["by"][key]


def get(key: str) -> Base:
    """The recipe of a channel, by code or slug. Reloaded when its recipe.py changes (long-lived processes)."""
    c = _channel(key)
    f = c.dir / "recipe.py"
    stamp = f.stat().st_mtime if f.exists() else None
    hit = _cache.get(c.slug)
    if hit and hit[0] == stamp:
        return hit[1]
    if stamp is None:
        r = Base(c)
    else:
        spec = importlib.util.spec_from_file_location(f"channel_recipe_{c.slug.replace('-', '_')}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        r = mod.Recipe(c)
        r.has_recipe = True
    _cache[c.slug] = (stamp, r)
    return r

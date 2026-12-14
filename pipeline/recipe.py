"""Channel adapter: everything that differs between channels in production lives in channels/<slug>/recipe.py.

Shared code (pipeline/gates.py, tools/actions.py, the dashboard) never branches on a channel. It asks the channel's
recipe: recipe.get("m2m") or recipe.get("fallen-crowns") returns that channel's Recipe object. A recipe answers:

  where gate state is stored        load_gates(d), save_gates(d, data), on_gate(name, status, data, via)
  what each gate reviews            artifact(d, gate, data) -> files, or None while not ready
  which gates its videos pass       gates (default topic, script, draft, final; "direction" when it has a pack builder)
  how each stage is produced        script_job, direction_job, draft_job, final_job, rerender_job -> a job spec
                                    (claude() or cmd()); timeline / render_stills / render_clip let the shared
                                    direction pack (tools/direction.py) draw the cheap stills and the hook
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


_GATE_CACHE: dict = {}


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
    can_direct = False               # True when the recipe implements timeline / render_stills / render_clip
    can_insert = False               # True when the channel's build cuts insert styles into the film (pipeline/inserts.py)
    direct_hint = ""                 # channel words for the direction job: where scenes are written, how plates are made
    topic_guide = "the channel's channel.yaml (niche, audience, tone)"
    fix_hint = ""                    # how a final-stage fix re-renders only what changed, for the fix prompt
    after_final = "recorded"         # the line shown after the final gate is approved
    rerender_chapters = False        # True: the owner names chapters to re-render (the page asks for them)
    rerender_help = "Re-renders the parts that changed since the last render."

    def __init__(self, channel: channels.Channel):
        self.channel = channel
        self.code, self.slug, self.name, self.dir = channel.code, channel.slug, channel.name, channel.dir

    @property
    def gates(self) -> tuple:
        """The gates this channel's long videos pass. The direction gate is a switch in the channel's own
        bible/rules.yaml (`gates: {direction: true}`, set on the dashboard's Playbook tab); it only takes effect on
        a channel whose recipe can render the pack (can_direct)."""
        on = False
        if self.can_direct:
            p = self.dir / "bible" / "rules.yaml"
            try:
                m = p.stat().st_mtime
                if _GATE_CACHE.get(p, (None,))[0] != m:
                    import yaml
                    _GATE_CACHE[p] = (m, bool(((yaml.safe_load(p.read_text()) or {}).get("gates") or {}).get("direction")))
                on = _GATE_CACHE[p][1]
            except (OSError, ValueError, Exception):
                on = False
        return ("topic", "script", "direction", "draft", "final") if on else ("topic", "script", "draft", "final")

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
        is the same for every channel: topic-proposals.json, handled in pipeline/gates.py.) The direction gate is the
        same for every channel too: the pack tools/direction.py writes (pack.json last, only when the checks pass)."""
        if name == "direction":
            o = d / "direction"
            files = [o / n for n in ("pack.json", "brief.json", "sheet.jpg", "hook.mp4")]
            return [f for f in files if f.exists()] if (o / "pack.json").exists() else None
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
        """The job that writes the direction pack and builds it with tools/direction.py. The same for every channel:
        the rules are the channel's bible, the channel adds only its own words (direct_hint)."""
        if not self.can_direct:
            self._none("direction pack")
        rel, bible = d.relative_to(ROOT), (self.dir / "bible").relative_to(ROOT)
        return claude(
            f"{self.name} video folder `{rel}`: the script gate is approved. Build the direction pack, the creative "
            f"review the owner does before any long render. Read every file in `{bible}/` first (`direction.md` has the "
            "exact format of the brief and what a key scene is). Then: 1. Write `direction/brief.json` (viewer question, "
            "promise, 3 hook options with one recommended, 3 title + thumbnail options, story spine with retention "
            "beats, narrator delivery notes, key_scenes as narration cues, the one experiment, the Shorts planned from "
            "this video with their own hooks, an honest self_score). If the recommended hook differs from the cold "
            "open in the script, rewrite the cold open to it. 2. Direct the cold open in full and each key scene, and "
            f"make only the pictures those scenes need. {self.direct_hint} Thumbnail concept images: "
            "tools/agy_image.py into `direction/`. "
            f"3. Run `{PY} tools/direction.py pack {self.slug} {vid}`: it lints the script and the scenes, renders the "
            "stills, the contact sheet and the hook. Fix every error it prints and rerun until the pack is written; "
            "look at `direction/sheet.jpg` yourself and fix what breaks the bible before the owner sees it. 4. Update "
            "STATUS.md if the folder has one. Do not narrate the full film and do not queue any render: both wait "
            "for the direction gate." + self.insert_hint(),
            f"direction pack for {vid}")

    def insert_hint(self) -> str:
        """Words for a writing job about the channel's insert styles ('' when the palette is off or the build cannot
        cut them in)."""
        from pipeline import inserts
        return inserts.job_hint(self.dir, ROOT) if self.can_insert else ""

    # The renderer side of the direction pack (tools/direction.py pack does everything else: which frames, the
    # sheet, the hook file, the checks). Three small things only the channel's renderer can do, all in minutes on
    # the server with no GPU and no long render:
    def timeline(self, d: Path, out: Path, rules: dict, hook: bool = True, log=print) -> dict:
        """Work out when things happen, before or after narration exists. Returns
        {"timing": "real" | "estimated" | "hook real, rest estimated", "seconds": film length, "hook_end": seconds of
        the cold open (0 if none), "events": [seconds a new picture element appears], "cue": fn(str) -> seconds for a
        key scene's `at`, "auto_keys": [(seconds, label)] candidates when the brief names no key scenes,
        "hook_audio": Path | None (narration covering the cold open), "full_video": Path | None (an existing render
        with real timing), "voice": {...}, "notes": [...], "key": str (changes when the cold open's picture changes),
        "state": anything render_stills / render_clip need}."""
        self._none("direction pack")

    def render_stills(self, d: Path, state, times: list[float], outdir: Path) -> dict:
        """Render one frame per time into outdir; returns {time: Path}."""
        self._none("direction pack")

    def render_clip(self, d: Path, state, t0: float, t1: float, out: Path):
        """Render the silent picture of [t0, t1) to `out` (mp4)."""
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

    def spoken_at(self, d: Path, t0: float, t1: float) -> str:
        """The sentence(s) being narrated between t0 and t1 seconds of the finished film ('' when unknown). Used by tools/retro.py."""
        return ""

    def on_screen_at(self, d: Path, t0: float, t1: float) -> list[str]:
        """Scene types on screen between t0 and t1 seconds of the finished film, in order ([] when unknown)."""
        return []

    def short_job(self, vid: str, d: Path, short_id: str) -> dict:
        """Build one native Short (its own vertical film: <video>/shorts/<short_id>/ with its own narration and
        scenes, written to the channel's bible/shorts.md). The result is an unapproved entry in the Shorts manifest."""
        self._none("native Shorts builder")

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

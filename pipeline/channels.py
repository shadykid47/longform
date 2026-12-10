"""Channel registry: the single list of channels for the scheduler, gates, Telegram bot and social publisher.

Each channel is a folder with a channel.yaml: channels/<slug>/ once launched, channels/_upcoming/<slug>/ before.
Only the `ops:` block is read here:

  ops:
    code: m2m              # gates/Telegram id (short, unique, never changed once videos exist)
    cb: m                  # 1-char Telegram callback code (unique)
    emoji: "🎬"
    status: live           # live | gated | upcoming | paused
    video_marker: state.json
    youtube_token: token-<slug>.json   # OAuth token file at the repo root (this is the default)
    social: {ig, page | ig_env, page_env, token_env, tag}
    tasks: {<name>: {at: "HH:MM" | every: 15m, days: [mon..], prompt: <md> | cmd: "<shell>", heavy, lock_wait_h,
                     max_late_h, requires: published, enabled}}

Statuses: live = produces and publishes (after Shubham's approval); gated = produces up to the final gate and publishes
nothing (launch gate); upcoming / paused = nothing runs. Adding a channel: docs/ops/README.md.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STATUSES = ("live", "gated", "upcoming", "paused")
ACTIVE = ("live", "gated")


@dataclass
class Channel:
    slug: str
    code: str
    cb: str
    name: str
    status: str
    dir: Path
    emoji: str = "📺"
    video_marker: str = "state.json"
    tasks: dict = field(default_factory=dict)
    social: dict = field(default_factory=dict)
    youtube_channel_id: str = ""    # channel.youtube_channel_id: the only channel this channel's token may upload to
    youtube_token: str = ""         # ops.youtube_token: OAuth token file at the repo root (default token-<slug>.json)

    @property
    def videos_dir(self) -> Path:
        return self.dir / "videos"

    @property
    def active(self) -> bool:
        return self.status in ACTIVE

    def published_count(self) -> int:
        """Public long videos: state.json youtube_ids that the latest metrics row (tools/research/metrics.py) saw as
        public. A youtube_id alone also covers private uploads (e.g. withdrawn ones), so without metrics it counts 0."""
        ids = set()
        for p in self.videos_dir.glob("*/state.json"):
            try:
                if (yid := json.loads(p.read_text()).get("youtube_id")):
                    ids.add(yid)
            except (OSError, ValueError):
                pass
        public = self._public_ids()
        return len(ids & public)

    def _public_ids(self) -> set:
        m = self.dir / "ops" / "metrics.jsonl"
        try:
            last = json.loads([l for l in m.read_text().splitlines() if l.strip()][-1]).get("youtube", {})
        except (OSError, ValueError, IndexError):
            return set()
        return {v["id"] for v in last.get("public_videos", []) if v.get("tab") == "videos"} | \
               {v["video"] for v in last.get("videos_28d", []) if v.get("minutes", 0) > 0}


def _read(p: Path) -> Channel | None:
    d = yaml.safe_load(p.read_text()) or {}
    ops = d.get("ops") or {}
    if not ops.get("code"):
        return None
    status = ops.get("status", "upcoming")
    if status not in STATUSES:
        raise ValueError(f"{p}: ops.status {status!r} is not one of {STATUSES}")
    return Channel(slug=p.parent.name, code=str(ops["code"]), cb=str(ops.get("cb") or ops["code"]),
                   name=(d.get("channel") or {}).get("name", p.parent.name), status=status, dir=p.parent,
                   emoji=ops.get("emoji", "📺"), video_marker=ops.get("video_marker", "state.json"),
                   tasks=ops.get("tasks") or {}, social=ops.get("social") or {},
                   youtube_channel_id=str((d.get("channel") or {}).get("youtube_channel_id") or ""),
                   youtube_token=str(ops.get("youtube_token") or f"token-{p.parent.name}.json"))


def load_all() -> list[Channel]:
    """Every channel with an ops block, launched ones first. Raises on duplicate slug, code or cb."""
    paths = sorted((ROOT / "channels").glob("*/channel.yaml")) + sorted((ROOT / "channels" / "_upcoming").glob("*/channel.yaml"))
    out: list[Channel] = []
    for p in paths:
        c = _read(p)
        if not c:
            continue
        for o in out:
            for k in ("slug", "code", "cb"):
                if getattr(o, k) == getattr(c, k):
                    raise ValueError(f"duplicate {k} {getattr(c, k)!r}: {o.dir} and {c.dir}")
        out.append(c)
    return sorted(out, key=lambda c: STATUSES.index(c.status))  # live first; stable within a status


def active() -> list[Channel]:
    return [c for c in load_all() if c.active]


def get(key: str) -> Channel:
    """By slug or code."""
    for c in load_all():
        if key in (c.slug, c.code):
            return c
    raise KeyError(f"unknown channel {key!r}; known: {', '.join(c.slug for c in load_all())}")

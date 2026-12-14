#!/usr/bin/env python3
"""Release planner for every live channel: which approved Short or long film goes out when, scheduling it, and checking
that it went out.

Owner decision (Shubham, Telegram, 12 Dec 2026): "Also handle scheduling and uploading of shorts and videos. Optimise
when to upload and what to upload as well." The operator schedules what Shubham approved on the dashboard; approval
stays his. Rules and reasons: docs/ops/release-policy.md. Nothing in this file approves, uploads, posts or sends
Telegram: it only sets times through the same code the dashboard uses, and the usual workers do the rest.

  .venv/bin/python tools/release.py plan  [--days 7] [--channel <slug>] [--out logs/release-plan.json]
  .venv/bin/python tools/release.py apply <plan file> [--only <id>[,<id>...]] [--dry-run]
  .venv/bin/python tools/release.py check [--days 3] [--channel <slug>]

plan    Lists, per live channel, every approved Short that is not scheduled or posted and every long film whose final
        gate is approved and that has no release time, and proposes a slot for each (rules below). Prints a table and
        writes the plan file (default logs/release-plan.json). Changes nothing else.
apply   Schedules exactly the plan's items (or only those named with --only: a Short's id, <video>/<id>, or a film's
        id). Every item is checked again against the files as they are now and refused when it is not approved
        (Short: `approved` in its manifest; film: final gate approved and the final render on disk), withdrawn,
        already scheduled, already posted, paused, or when its slot has passed or now clashes with another Short.
        Shorts go through pipeline/short_schedule.apply(), the function behind the dashboard's Schedule button: it
        writes schedule_ist / upload_ist / social_ist into the manifest and one approved Reel entry into
        social/queue.json; tools/shorts_upload.py (YouTube, private with publishAt) and tools/social/publish.py
        (Instagram/Facebook) do the rest. Films: the release time goes into package.json `publish_at`, which
        pipeline/stages/publish.upload() turns into YouTube's publishAt and tools/distribution.py uses for the
        Facebook long entry, and the film's calendar.json release is kept in step. The film upload itself stays the
        channel's own upload step (printed after apply). via = "operator (owner delegated 12 Dec) <time>"; every
        result, refusals too, is an event (src "operator") in logs/events.jsonl. --dry-run checks without writing.
check   For every Short, Reel post and film whose time has passed in the last --days days: did it go out? YouTube id
        (manifest, state.json), IG/FB results in social/queue.json, and for anything missing the reason from the
        uploader's and publisher's logs (logs/ops/<slug>/) and failed task events. Also warns about uploads that are
        overdue and YouTube ids that the latest metrics row (ops/metrics.jsonl) does not show as public. Exit code 1
        when something failed. Read-only.

Order (docs/ops/release-policy.md section 4; the first rule that decides wins):
  1. Timeliness. A news peg takes the next free slot while its window is open (the event day + news_after days). A
     scheduled event (a film's or a cinema release, an anniversary: scheduled_before days before to scheduled_after
     days after) and a film teaser (teaser_days_before_film before its film) are placed on the free slot nearest
     their day, never before the window opens, and a teaser never after it closes.
  2. Film tie. A Short from a film's own folder goes out only after the film (film_cut_after_hours), and only once
     the film's final gate is approved; one Short per film per day.
  3. Strength: the manifest's optional `strength` (higher first).
  4. Variety: not the same hook shape, look, era or region (as listed in `variety`) as the Short before or after;
     two Shorts on one topic (same film, same peg, same `topic`, or 2+ shared uncommon tags) never on one day.
  No Short within min_gap_hours of another Short, or of a film's release (package.json publish_at, else its
  calendar.json time) unless the Short is cut from that film.
  5. Age: approved earliest first.
  Days are the audience's days (audience_tz, US Eastern by default): Fallen Crowns' 01:30 IST slot is the afternoon of
  the day before in New York, and counts as that day.
Hook shape: the manifest's `hook_shape`, else the Short's line in channels/<slug>/ops/variety-log.md
(`date | short id | hook shape | opening picture | music track`), else a guess from the hook line (shown with "?").
Two known shapes in a row are refused; a guessed repeat only costs points. Look: manifest `look` / `style`, else
shorts/<id>/look.json `style`, else the house look. Era: manifest `era`, else the first year in the title/description.
Pegs: the manifest's `peg: {what, date, kind: news|scheduled}` or `teases: <film id>`, or the channel's `pegs`
(below) matched as whole words on the Short's id, title, hook and tags.

Settings: channels/<slug>/channel.yaml, `ops: release:`. A key left out takes its value from DEFAULTS below.
  platforms               where Shorts may go (each Short's own `platforms` still limits it)
  slot_tz, slots          Short slots per day, times in slot_tz: ["20:00", "+01:30"] ("+" = the next calendar day), or
                          {weekday: [...], weekend: [...]} / {odd: [...], even: [...]} / {mon: [...], ...}
  ab                      {until: YYYY-MM-DD, slots: <as slots>}: other slots up to that day (an A/B test)
  audience_tz             whose calendar day a slot belongs to (day caps, peg windows)
  shorts_per_day          cap per day (default: ops.shorts_per_day, else every slot)
  reels_per_day           Instagram/Facebook Reels per day (null: every Short whose platforms include them)
  min_gap_hours, lead_minutes, upload_hours_ahead, social_delay_minutes
  peg_window_days         {news_after, scheduled_before, scheduled_after}
  teaser_days_before_film [nearest, farthest]
  film_cut_after_hours    a film's own Shorts start this long after the film
  variety                 dimensions that must change between neighbours: hook_shape, look, era, region
  pegs                    [{what, date, kind: news|scheduled|film, match: [words], film: <video id>}]
  film                    {days: [fri], time: "20:30", lead_hours: 3}: release slot for an approved film when its
                          calendar.json date is missing or has passed (calendar.json is the owner's plan and wins)
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import channels, events, short_schedule, shorts as manifest  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
ET = ZoneInfo("America/New_York")
PLAN_FILE = ROOT / "logs" / "release-plan.json"
OPS_LOGS = ROOT / "logs" / "ops"
VIA = "operator (owner delegated 12 Dec)"
FMT = "%Y-%m-%d %H:%M"
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SOCIAL = short_schedule.SOCIAL
GRACE = timedelta(minutes=30)          # check: how late an upload or a post may be before it counts as missing
WEIGHTS = {"hook_shape": 2, "look": 1, "era": 1, "region": 1}

DEFAULTS: dict = {
    "platforms": ["youtube", "instagram", "facebook"],
    "slot_tz": "Asia/Kolkata",
    "slots": ["20:30"],
    "ab": None,
    "audience_tz": "America/New_York",
    "shorts_per_day": None,
    "reels_per_day": None,
    "min_gap_hours": 4,
    "lead_minutes": 60,                 # the first slot is at least this far away (the uploader runs every 15 min)
    "upload_hours_ahead": 24,           # YouTube upload, private with publishAt, this long before the public time
    "social_delay_minutes": 30,         # the IG/FB Reel this long after the YouTube public time
    "peg_window_days": {"news_after": 3, "scheduled_before": 3, "scheduled_after": 2},
    "teaser_days_before_film": [1, 3],
    "film_cut_after_hours": 1,
    "variety": ["hook_shape", "look"],
    "pegs": [],
    "film": {"days": ["fri"], "time": "20:30", "lead_hours": 3},
}


class Refused(Exception):
    """apply will not schedule this item; the message says why."""


# --------------------------------------------------------------------------------------------- small helpers
def _now() -> datetime:
    return datetime.now(IST).replace(second=0, microsecond=0)


def _json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def _write_json(p: Path, data) -> None:
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def _ist(v) -> datetime | None:
    """'YYYY-MM-DD HH:MM' (IST, the manifest's format) or an ISO time with a zone, as an IST datetime."""
    if not v:
        return None
    try:
        t = datetime.fromisoformat(str(v).strip().replace("T", " "))
    except ValueError:
        return None
    return t.replace(tzinfo=IST) if t.tzinfo is None else t.astimezone(IST)


def _date(v) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def _hhmm(v) -> tuple[bool, int, int]:
    """'HH:MM' or '+HH:MM' (the next calendar day) as (next_day, hour, minute). YAML 1.1 reads an unquoted 20:00 as
    the base-60 number 1200, so numbers are taken as minutes."""
    if isinstance(v, int):
        h, m = divmod(v, 60)
        return False, h, m
    s = str(v).strip()
    h, m = s.lstrip("+").split(":")
    return s.startswith("+"), int(h), int(m)


def _tags(s: dict) -> list[str]:
    return [str(t).strip().lower() for t in (s.get("tags") or []) if str(t).strip()]


def _done(post: dict | None) -> list[str]:
    """Platforms a social-queue entry already reached."""
    return [t for t, r in ((post or {}).get("result") or {}).items() if r]


def _fmt(t: datetime | None) -> str:
    return f"{t:%a %d %b %H:%M}" if t else "-"


def live_channels(slug: str | None = None) -> list:
    """Channels whose ops.status is live: only these publish (gated channels produce, publish nothing)."""
    out = [c for c in channels.load_all() if c.status == "live"]
    if slug:
        out = [c for c in out if slug in (c.slug, c.code)]
        if not out:
            raise SystemExit(f"{slug} is not a live channel")
    return out


def settings(c) -> dict:
    """The channel's release settings: DEFAULTS overlaid with channel.yaml ops.release (dicts merged one level)."""
    try:
        ops = (yaml.safe_load((c.dir / "channel.yaml").read_text()) or {}).get("ops") or {}
    except (OSError, yaml.YAMLError):
        ops = {}
    cfg = json.loads(json.dumps(DEFAULTS))
    rel = ops.get("release") or {}
    for k, v in rel.items():
        cfg[k] = {**cfg[k], **v} if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
    if not cfg.get("shorts_per_day") and ops.get("shorts_per_day"):
        cfg["shorts_per_day"] = int(ops["shorts_per_day"])
    cfg["_unknown"] = sorted(set(rel) - set(DEFAULTS))
    return cfg


def day_of(t: datetime, cfg: dict) -> date:
    """The audience's calendar day of a moment (audience_tz): the day the release policy means."""
    return t.astimezone(ZoneInfo(cfg.get("audience_tz") or "America/New_York")).date()


def _day_times(spec, day: date) -> list:
    if spec is None:
        return []
    if isinstance(spec, (str, int)):
        return [spec]
    if isinstance(spec, list):
        return spec
    if isinstance(spec, dict):
        for k in (DAYS[day.weekday()], "odd" if day.day % 2 else "even",
                  "weekend" if day.weekday() >= 5 else "weekday", "default"):
            if k in spec:
                v = spec[k]
                return [v] if isinstance(v, (str, int)) else list(v or [])
    return []


def day_slots(cfg: dict, day: date) -> list[datetime]:
    """IST times of the Short slots of `day` (a date in slot_tz). An `ab` block replaces the slots up to its day."""
    spec, ab = cfg.get("slots"), cfg.get("ab") or {}
    until = _date(ab.get("until")) if isinstance(ab, dict) else None
    if until and day <= until and ab.get("slots") is not None:
        spec = ab["slots"]
    tz = ZoneInfo(cfg.get("slot_tz") or "Asia/Kolkata")
    out = []
    for v in _day_times(spec, day):
        nxt, h, m = _hhmm(v)
        out.append(datetime.combine(day + timedelta(days=1 if nxt else 0), time(h, m), tz).astimezone(IST))
    return sorted(out)


def slots(cfg: dict, now: datetime, days: int) -> list[datetime]:
    """Every Short slot from now + lead_minutes up to now + days."""
    tz = ZoneInfo(cfg.get("slot_tz") or "Asia/Kolkata")
    first, lead, end = now.astimezone(tz).date() - timedelta(days=1), now + timedelta(minutes=cfg["lead_minutes"]), \
        now + timedelta(days=days)
    return sorted({t for i in range(days + 2) for t in day_slots(cfg, first + timedelta(days=i)) if lead <= t < end})


# --------------------------------------------------------------------------------------------- hook shape, era
SHAPE_WORDS = (("document", r"document|filing|letter|memo|decree|tablet|diary|inscription"), ("film", r"film"),
               ("question", r"question"), ("quote", r"quote"), ("reversal", r"reversal|twist"),
               ("comparison", r"comparison|versus|vs"), ("odds", r"odds"), ("number", r"number|figure|stat"),
               ("day", r"the day"))
NUMBER = (r"\d[\d,.]*|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
          r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|"
          r"million|billion|trillion")


def canon_shape(label: str) -> str:
    """A hook-shape label from a manifest or the variety log, reduced to one word so the channels' wordings compare
    ("a one-scene reversal" and "the reversal" are both "reversal")."""
    low = str(label).lower()
    for key, words in SHAPE_WORDS:
        if re.search(rf"\b(?:{words})\b", low):
            return key
    return re.sub(r"\s+", " ", low.strip())


def guess_shape(s: dict, from_film: bool) -> str:
    """A guess from the hook line, used only when neither the manifest nor the variety log names the shape."""
    h = str(s.get("hook") or s.get("title") or "").lower()
    if from_film:
        return "film"
    if re.search(r"\b(letter|wrote|writes|tablet|filing|filed|memo|decree|diary|inscription|prospectus|document)\b", h):
        return "document"
    if h.rstrip().endswith("?"):
        return "question"
    if re.search(r"\b(never|did not|didn't|was not|wasn't|survived|only thing|but)\b", h):
        return "reversal"
    if re.search(r"\b(vs\.?|versus)\b", h):
        return "comparison"
    if re.search(rf"\b({NUMBER})\b", h):
        return "number"
    return "statement"


def guess_era(s: dict) -> str:
    """ancient / medieval / early modern / modern from the first year named in the title or description."""
    text = f"{s.get('title') or ''}. {s.get('description') or ''}"
    hits = [(m.start(), -int(m.group(1))) for m in re.finditer(r"\b(\d{1,4})\s*(?:BC|BCE)\b", text)]
    hits += [(m.start(), int(m.group(1) or m.group(2))) for m in
             re.finditer(r"\b(?:AD|CE)\s*(\d{1,4})\b|\b(\d{1,4})\s*(?:AD|CE)\b", text)]
    hits += [(m.start(), int(m.group(1))) for m in
             re.finditer(r"(?<![$£€\d.,])\b(1\d{3}|20\d{2})\b(?!\s*(?:%|percent|billion|million|bn|km|miles))", text)]
    if not hits:
        return ""
    y = min(hits)[1]
    return "ancient" if y < 500 else "medieval" if y < 1500 else "early modern" if y < 1800 else "modern"


def variety_log(c) -> dict:
    """short id -> hook shape from channels/<slug>/ops/variety-log.md (the newest line wins)."""
    out = {}
    try:
        text = (c.dir / "ops" / "variety-log.md").read_text()
    except OSError:
        return out
    for line in text.splitlines():
        if "|" not in line:
            continue
        f = [x.strip().strip("`") for x in line.strip().strip("|").split("|")]
        if len(f) >= 3 and f[1] and not set(f[0]) <= set("-: ") and f[0].lower() != "date":
            out[f[1].split("/")[-1]] = f[2]
    return out


# --------------------------------------------------------------------------------------------- Shorts
@dataclass
class Item:
    """One Short of a channel and what the planner knows about it."""
    c: object
    vdir: Path
    s: dict
    post: dict | None = None            # its Reel entry in social/queue.json, if any
    shape: str = ""
    shape_src: str = ""                 # manifest | log | guess
    look: str = "house"
    era: str = ""
    region: str = ""
    tags: frozenset = frozenset()
    peg: dict | None = None
    film: str = ""                      # the film folder it belongs to ("" for a radar Short)
    earliest: datetime | None = None
    at: datetime | None = None          # when it goes out (scheduled, posted or planned)
    day: date | None = None
    reel: bool = False
    social: bool = False                # an IG/FB part is scheduled or posted (fixed items)
    why: list = field(default_factory=list)

    @property
    def id(self) -> str:
        return str(self.s.get("id") or "")

    @property
    def video(self) -> str:
        return self.vdir.name

    @property
    def key(self) -> str:
        return f"{self.c.slug}/{self.video}/{self.id}"

    @property
    def approved_at(self) -> datetime | None:
        for k in ("approved_at", "approved_via"):
            m = re.search(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", str(self.s.get(k) or ""))
            if m:
                return _ist(m.group(0))
        return None

    @property
    def age_key(self) -> float:
        a = self.approved_at
        return a.timestamp() if a else math.inf

    @property
    def strength(self) -> float:
        try:
            return float(self.s.get("strength") or 0)
        except (TypeError, ValueError):
            return 0.0

    @property
    def shape_label(self) -> str:
        return self.shape + ("?" if self.shape_src == "guess" else "")


def is_radar(name: str) -> bool:
    return name == manifest.RADAR or name.startswith("radar-")


def queue_posts(c) -> dict:
    q = _json(c.dir / "social" / "queue.json") or {}
    return {p.get("id"): p for p in q.get("posts", []) if isinstance(p, dict)}


def items_of(c) -> tuple[list[Item], list[str]]:
    """Every Short of the channel (all folders, radar included) with its Reel entry."""
    posts, out, notes = queue_posts(c), [], []
    for sj in sorted(c.videos_dir.glob("*/shorts/shorts.json")):
        vdir = sj.parents[1]
        try:
            data = manifest.load(vdir)
        except (OSError, ValueError) as e:
            notes.append(f"{vdir.name}/shorts/shorts.json unreadable ({e})")
            continue
        for s in data.get("shorts", []):
            if s.get("id"):
                out.append(Item(c, vdir, s, posts.get(short_schedule.post_id(vdir.name, s["id"]))))
    return out, notes


def state(it: Item) -> str:
    """withdrawn | posted (on YouTube, or a Reel posted) | scheduled | open."""
    s = it.s
    if s.get("status") == "withdrawn":
        return "withdrawn"
    if s.get("youtube_id") or _done(it.post):
        return "posted"
    if s.get("schedule_ist") or s.get("social_ist") or s.get("upload_ist") or (it.post or {}).get("approved"):
        return "scheduled"
    return "open"


def existing_time(it: Item) -> datetime | None:
    p = it.post or {}
    return (_ist(it.s.get("schedule_ist")) or _ist(it.s.get("social_ist"))
            or (_ist(p.get("publish_at")) if p.get("approved") or _done(p) else None))


def changes_pending(s: dict) -> str:
    """'changes requested <when>' when a change note from the dashboard is newer than the last approval, else ''."""
    cr = s.get("changes_requested")
    if not cr:
        return ""
    at = _ist(cr.get("at")) if isinstance(cr, dict) else None
    m = re.search(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", str(s.get("approved_at") or s.get("approved_via") or ""))
    ap = _ist(m.group(0)) if m else None
    if at and ap and ap > at:
        return ""
    return "changes requested" + (f" {at:%d %b %H:%M}" if at else "")


def look_of(it: Item) -> str:
    s = it.s
    if s.get("look") or s.get("style"):
        return str(s.get("look") or s.get("style"))
    lj = _json(it.vdir / "shorts" / it.id / "look.json") or {}
    return str(lj.get("style") or lj.get("look") or "house")


def peg_window(p: dict, cfg: dict, films: dict) -> dict | None:
    """A peg as days of the audience's calendar: {what, kind, start_day, end_day, target_day} (days None for a teaser
    whose film has no release time yet)."""
    kind = str(p.get("kind") or ("film" if p.get("film") else "news"))
    pw = cfg["peg_window_days"]
    if kind == "film":
        film = str(p.get("film") or "")
        rel = films.get(film)
        w = {"what": str(p.get("what") or f"teaser for {film}"), "kind": kind, "film": film}
        if not rel:
            return {**w, "start_day": None, "end_day": None, "target_day": None}
        lo, hi = (int(x) for x in cfg["teaser_days_before_film"])
        f = day_of(rel, cfg)
        return {**w, "start_day": f - timedelta(days=hi), "end_day": f - timedelta(days=lo), "target_day": f - timedelta(days=lo)}
    e = _date(p.get("date"))
    if not e:
        return None
    w = {"what": str(p.get("what") or "peg"), "kind": kind, "date": e}
    if kind == "news":
        return {**w, "start_day": e, "end_day": e + timedelta(days=int(pw["news_after"])), "target_day": None}
    return {**w, "kind": "scheduled", "start_day": e - timedelta(days=int(pw["scheduled_before"])),
            "end_day": e + timedelta(days=int(pw["scheduled_after"])), "target_day": e}


def find_peg(it: Item, cfg: dict, films: dict) -> dict | None:
    s, cands = it.s, []
    if isinstance(s.get("peg"), dict):
        cands.append(s["peg"])
    if s.get("teases"):
        cands.append({"kind": "film", "film": str(s["teases"])})
    text = " ".join([it.id.replace("-", " "), str(s.get("title") or ""), str(s.get("hook") or ""), " ".join(_tags(s))]).lower()
    for p in cfg.get("pegs") or []:
        if isinstance(p, dict) and any(re.search(rf"\b{re.escape(str(w).lower())}\b", text) for w in (p.get("match") or [])):
            cands.append(p)
    wins = [w for w in (peg_window(p, cfg, films) for p in cands) if w]
    dated = [w for w in wins if w.get("end_day")]
    return min(dated, key=lambda w: w["end_day"]) if dated else (wins[0] if wins else None)


def annotate(items: list[Item], cfg: dict, films: dict) -> None:
    log = variety_log(items[0].c) if items else {}
    live = [it for it in items if it.s.get("status") != "withdrawn"]
    count = Counter(t for it in live for t in set(_tags(it.s)))
    common = {t for t, k in count.items() if k >= max(2, 0.3 * len(live))}
    for it in items:
        s = it.s
        it.film = "" if is_radar(it.video) else it.video
        if s.get("hook_shape"):
            it.shape, it.shape_src = canon_shape(s["hook_shape"]), "manifest"
        elif log.get(it.id):
            it.shape, it.shape_src = canon_shape(log[it.id]), "log"
        else:
            it.shape, it.shape_src = guess_shape(s, bool(it.film)), "guess"
        it.look, it.era, it.region = look_of(it), str(s.get("era") or "") or guess_era(s), str(s.get("region") or "")
        it.tags = frozenset(t for t in _tags(s) if t not in common)
        it.peg = find_peg(it, cfg, films)


def topic_clash(a: Item, b: Item) -> bool:
    if a.film and a.film == b.film:
        return True
    if a.peg and b.peg and a.peg.get("what") == b.peg.get("what"):
        return True
    if a.s.get("topic") and a.s.get("topic") == b.s.get("topic"):
        return True
    return len(a.tags & b.tags) >= 2


def variety(it: Item, other: Item | None, cfg: dict) -> tuple[int, list[str], bool]:
    """(points against, notes, refused) for `it` next to `other`. Two known hook shapes that repeat are refused."""
    if other is None:
        return 0, [], False
    dims, pts, notes, hard = cfg.get("variety") or [], 0, [], False
    if "hook_shape" in dims and it.shape and it.shape == other.shape:
        hard = it.shape_src != "guess" and other.shape_src != "guess"
        pts += WEIGHTS["hook_shape"]
        notes.append(f"same hook shape as {other.id} ({it.shape_label})")
    if "look" in dims and it.look == other.look and it.look != "house":
        pts += WEIGHTS["look"]
        notes.append(f"same look as {other.id} ({it.look})")
    if "era" in dims and it.era and it.era == other.era:
        pts += WEIGHTS["era"]
        notes.append(f"same era as {other.id} ({it.era})")
    if "region" in dims and it.region and it.region == other.region:
        pts += WEIGHTS["region"]
        notes.append(f"same region as {other.id} ({it.region})")
    return pts, notes, hard


def tier(it: Item, day: date) -> int:
    """0 news peg in its window, 1 event or teaser in its window, 2 a film's own Short, 3 everything else."""
    pg = it.peg
    if pg and pg.get("start_day") and pg["start_day"] <= day <= pg["end_day"]:
        return 0 if pg["kind"] == "news" else 1
    return 2 if it.film else 3


def judge(it: Item, t: datetime, day: date, prev: Item | None, nxt: Item | None, same_day: list[Item], cfg: dict):
    """(sort key, notes) when `it` may take slot t, else None."""
    if it.earliest and t < it.earliest:
        return None
    pg = it.peg
    if pg and pg.get("start_day") and pg["kind"] in ("scheduled", "film") and day < pg["start_day"]:
        return None                                    # never before an event's or a teaser's window
    if pg and pg.get("start_day") and pg["kind"] == "film" and day > pg["end_day"]:
        return None                                    # a teaser never after its window
    if any(topic_clash(it, o) for o in same_day):
        return None
    pts, notes = 0, []
    for o in (prev, nxt):
        p, n, hard = variety(it, o, cfg)
        if hard:
            return None
        pts, notes = pts + p, notes + n
    return (tier(it, day), -it.strength, pts, it.age_key), notes


def place(c, cfg: dict, cands: list[Item], fixed: list[Item], slot_list: list[datetime], days: int,
          films: dict | None = None) -> list[Item]:
    """Give each candidate a slot (it.at, it.day). Returns the candidates that found none (with it.why).
    films: film id -> release time; no Short within min_gap_hours of a film except that film's own Shorts."""
    gap = timedelta(hours=float(cfg["min_gap_hours"]))
    per_day = cfg.get("shorts_per_day")
    line = sorted([f for f in fixed if f.at], key=lambda x: x.at)

    def free(t):
        return all(abs(t - o.at) >= gap for o in line)

    def film_ok(it, t):
        return all(abs(t - ft) >= gap for vid, ft in (films or {}).items() if vid != it.film)

    def on_day(d):
        return [o for o in line if o.day == d]

    def full(d):
        return bool(per_day) and len(on_day(d)) >= int(per_day)

    def neighbours(t):
        before = [o for o in line if o.at < t]
        after = [o for o in line if o.at > t]
        return (before[-1] if before else None), (after[0] if after else None)

    def take(it, t, d, notes):
        it.at, it.day = t, d
        it.why += notes
        line.append(it)
        line.sort(key=lambda x: x.at)

    todo = list(cands)
    first_day = day_of(slot_list[0], cfg) if slot_list else None
    # 1. events and teasers whose day is still ahead: the free slot nearest that day, before it rather than after
    for it in sorted([x for x in todo if x.peg and x.peg.get("target_day") and first_day
                      and x.peg["target_day"] >= first_day], key=lambda x: x.peg["target_day"]):
        opts = []
        for t in slot_list:
            d = day_of(t, cfg)
            if not free(t) or full(d) or not film_ok(it, t) or not it.peg["start_day"] <= d <= it.peg["end_day"]:
                continue
            if judge(it, t, d, None, None, on_day(d), cfg):
                opts.append((abs((d - it.peg["target_day"]).days), d > it.peg["target_day"], t, d))
        if opts:
            _, _, t, d = min(opts)
            take(it, t, d, [])
            todo.remove(it)
    # 2. every other slot in time order: the best Short by the order rules
    for t in slot_list:
        d = day_of(t, cfg)
        if not todo or not free(t) or full(d):
            continue
        prev, nxt = neighbours(t)
        best = None
        for it in todo:
            if not film_ok(it, t):
                continue
            r = judge(it, t, d, prev, nxt, on_day(d), cfg)
            if r and (best is None or r[0] < best[0]):
                best = (r[0], it, r[1])
        if best:
            take(best[1], t, d, best[2])
            todo.remove(best[1])
    for it in todo:
        pg = it.peg
        if pg and pg.get("start_day") and pg["kind"] in ("scheduled", "film") and slot_list \
                and pg["start_day"] > day_of(slot_list[-1], cfg):
            it.why.append(f"waits for its window ({pg['what']}, from {pg['start_day']:%a %d %b})")
        elif it.earliest and slot_list and it.earliest > slot_list[-1]:
            it.why.append(f"not before {_fmt(it.earliest)}")
        else:
            it.why.append(f"no free slot in the next {days} days that keeps the order rules")
    return todo


def reels(c, cfg: dict, placed: list[Item], fixed: list[Item]) -> None:
    """Which placed Shorts also go to Instagram/Facebook: reels_per_day per day, the best-ranked of the day first."""
    cap = cfg.get("reels_per_day")
    by_day = defaultdict(list)
    for it in placed:
        by_day[it.day].append(it)
    for d, xs in by_day.items():
        quota = math.inf if cap is None else int(cap) - sum(1 for f in fixed if f.day == d and f.social)
        for i, it in enumerate(sorted(xs, key=lambda x: (tier(x, d), -x.strength, x.age_key))):
            it.reel = i < quota


def platforms_for(c, cfg: dict, it: Item) -> list[str]:
    own = it.s.get("platforms") or list(short_schedule.PLATFORMS)
    ok = [p for p in short_schedule.PLATFORMS if p in own and p in (cfg.get("platforms") or [])]
    out = ["youtube"] if "youtube" in ok else []
    social = [p for p in SOCIAL if p in ok]
    if social and not it.reel:
        it.why.append("no Reel: " + ("reels_per_day used up" if c.social else "the channel has no Instagram/Facebook ids"))
    elif social and not c.social:
        it.why.append("no Reel: the channel has no Instagram/Facebook ids")
    elif social:
        f = it.vdir / "shorts" / (it.s.get("reel_file") or it.s.get("file") or f"{it.id}.mp4")
        if f.exists():
            out += social
        else:
            it.why.append(f"no Reel: {f.name} is missing")
    return out


def schedule_for(cfg: dict, t: datetime, plats: list[str], now: datetime) -> dict:
    """The dashboard's Schedule plan (pipeline/short_schedule.py) for a Short public at t."""
    plan: dict = {"platforms": plats}
    if "youtube" in plats:
        up = t - timedelta(hours=float(cfg["upload_hours_ahead"]))
        plan.update(youtube_public=f"{t:%Y-%m-%dT%H:%M}", youtube_upload="now" if up <= now else f"{up:%Y-%m-%dT%H:%M}")
    if any(p in SOCIAL for p in plats):
        s = t + timedelta(minutes=float(cfg["social_delay_minutes"])) if "youtube" in plats else t
        plan["social_at"] = f"{s:%Y-%m-%dT%H:%M}"
    return plan


# --------------------------------------------------------------------------------------------- films
@dataclass
class Film:
    c: object
    id: str
    final: str = "none"
    paused: bool = False
    youtube_id: str = ""
    publish_at: datetime | None = None   # package.json publish_at (IST)
    calendar: datetime | None = None     # calendar.json release of this video
    title: str = ""
    package: bool = False
    next_gate: str | None = None

    @property
    def dir(self) -> Path:
        return self.c.videos_dir / self.id

    @property
    def key(self) -> str:
        return f"{self.c.slug}/{self.id}"


# Thin wrappers around the gates, so the tests can stand in for a channel's gate storage.
def film_ids(c) -> list[str]:
    from pipeline import gates
    return gates.videos(c.code)


def film_gate(c, vid: str, name: str = "final") -> str:
    from pipeline import gates
    return gates.status(c.code, vid, name)


def film_next_gate(c, vid: str) -> str | None:
    from pipeline import gates
    return gates.next_gate(c.code, vid)


def film_paused(c, vid: str) -> bool:
    from pipeline import gates
    return gates.paused(c.code, vid)


def film_final_files(c, vid: str) -> list[Path] | None:
    """The final gate's files (the finished render first), or None when the channel's recipe finds no final render."""
    from pipeline import gates
    return gates.artifact(c.code, vid, "final")


def calendar_of(c) -> dict:
    """video id -> its release time in calendar.json (IST)."""
    out = {}
    for r in (_json(c.dir / "calendar.json") or {}).get("releases", []):
        if isinstance(r, dict) and r.get("video") and r.get("date"):
            t = _ist(f"{r['date']} {r.get('time') or '20:30'}")
            if t:
                out[str(r["video"])] = t
    return out


def films_of(c) -> list[Film]:
    cal, out = calendar_of(c), []
    for vid in film_ids(c):
        d = c.videos_dir / vid
        pk, st, gj = _json(d / "package.json"), _json(d / "state.json") or {}, _json(d / "gates.json") or {}
        out.append(Film(c, vid, final=film_gate(c, vid), paused=film_paused(c, vid),
                        youtube_id=str(st.get("youtube_id") or gj.get("youtube_id") or ""),
                        publish_at=_ist((pk or {}).get("publish_at")), calendar=cal.get(vid),
                        title=str((pk or {}).get("title") or ((pk or {}).get("titles") or [""])[0] or gj.get("topic")
                                  or st.get("topic") or vid),
                        package=pk is not None, next_gate=film_next_gate(c, vid)))
    return out


def film_slot(f: Film, cfg: dict, now: datetime, busy: set) -> tuple[datetime | None, str]:
    """The release slot for an approved film: its calendar.json time (the owner's plan) while that is still ahead,
    else the next film day from the settings that has no other film of the channel."""
    spec = cfg.get("film") or {}
    lead = now + timedelta(hours=float(spec.get("lead_hours", 3)))
    if f.calendar and f.calendar >= lead:
        return f.calendar, "calendar.json"
    tz = ZoneInfo(cfg.get("slot_tz") or "Asia/Kolkata")
    want = [str(x).lower()[:3] for x in (spec.get("days") or [])]
    nxt, h, m = _hhmm(spec.get("time") or "20:30")
    for i in range(60):
        d = now.astimezone(tz).date() + timedelta(days=i)
        if want and DAYS[d.weekday()] not in want:
            continue
        t = datetime.combine(d + timedelta(days=1 if nxt else 0), time(h, m), tz).astimezone(IST)
        if t >= lead and day_of(t, cfg) not in busy:
            return t, "release settings" + (f" (calendar slot {_fmt(f.calendar)} has passed)" if f.calendar else
                                             " (not in calendar.json)")
    return None, "no film day free in the next 60 days"


# --------------------------------------------------------------------------------------------- plan
def plan(chans: list, days: int = 7, now: datetime | None = None) -> dict:
    now = now or _now()
    out = {"tool": "tools/release.py", "version": 1, "made": now.strftime(FMT), "days": days, "items": [],
           "channels": {}}
    for c in chans:
        cfg = settings(c)
        rep = {"name": c.name, "settings": {k: v for k, v in cfg.items() if not k.startswith("_")}, "notes": [],
               "held": [], "waiting": [], "upcoming": [], "films": []}
        if cfg["_unknown"]:
            rep["notes"].append(f"unknown ops.release keys ignored: {', '.join(cfg['_unknown'])}")
        horizon = now + timedelta(days=days)

        # films first: their release times decide the film ties and teasers of the Shorts
        films, busy = {}, set()
        fl = films_of(c)
        for f in fl:
            if f.youtube_id or f.publish_at:
                films[f.id] = f.publish_at or now - timedelta(days=1)
                busy.add(day_of(films[f.id], cfg))
            elif f.calendar:
                busy.add(day_of(f.calendar, cfg))
        for f in fl:
            if f.youtube_id:
                if f.publish_at and f.publish_at > now:
                    rep["films"].append(f"{f.id}: on YouTube ({f.youtube_id}), public {_fmt(f.publish_at)} IST")
                continue
            if f.publish_at:
                rep["films"].append(f"{f.id}: release {_fmt(f.publish_at)} IST set, not uploaded yet: upload before then")
                continue
            if f.final != "approved":
                if f.calendar and now <= f.calendar <= horizon:
                    rep["films"].append(f"{f.id}: calendar {_fmt(f.calendar)} IST, final gate {f.final} "
                                        f"(next gate: {f.next_gate})")
                continue
            if f.paused:
                rep["held"].append({"key": f.key, "id": f.id, "why": "film is paused"})
                continue
            if not film_final_files(c, f.id):
                rep["held"].append({"key": f.key, "id": f.id, "why": "final gate approved but no final render on disk"})
                continue
            if not f.package:
                rep["held"].append({"key": f.key, "id": f.id, "why": "no package.json (title, description) to upload with"})
                continue
            if f.calendar:
                busy.discard(day_of(f.calendar, cfg))      # its own calendar day is not another film's
            t, src = film_slot(f, cfg, now, busy)
            if not t:
                rep["held"].append({"key": f.key, "id": f.id, "why": src})
                continue
            busy.add(day_of(t, cfg))
            films[f.id] = t
            out["items"].append({"kind": "film", "channel": c.slug, "video": f.id, "id": f.id, "key": f.key,
                                 "title": f.title, "slot": t.strftime(FMT), "slot_et": f"{t.astimezone(ET):%a %d %b %H:%M}",
                                 "platforms": ["youtube"], "why": [f"final gate approved; slot from {src}"]})
        for vid, t in calendar_of(c).items():
            films.setdefault(vid, t)                  # planned films: teasers can aim at their date

        its, notes = items_of(c)
        rep["notes"] += notes
        annotate(its, cfg, films)
        fixed, cands = [], []
        for it in its:
            st = state(it)
            if st == "withdrawn" or it.s.get("sample"):
                continue
            if st in ("posted", "scheduled"):
                it.at = existing_time(it)
                if it.at:
                    it.day = day_of(it.at, cfg)
                    it.social = bool(it.s.get("social_ist") or (it.post or {}).get("approved") or _done(it.post))
                    fixed.append(it)
                    if it.at > now:
                        rep["upcoming"].append(f"{_fmt(it.at)} IST  {it.video}/{it.id} ({st}, via "
                                               f"{it.s.get('scheduled_via') or '-'})")
                continue
            pg = it.peg
            if not it.s.get("approved"):
                why = "waiting for approval"
                if changes_pending(it.s):
                    why += f"; {changes_pending(it.s)}"
                if pg and pg.get("start_day"):
                    why += f"; peg {pg['what']}: window {pg['start_day']:%a %d %b} to {pg['end_day']:%a %d %b}"
                rep["waiting"].append({"key": it.key, "id": it.id, "why": why})
                continue
            why = changes_pending(it.s) and f"{changes_pending(it.s)} after the approval"
            f = it.vdir / "shorts" / str(it.s.get("file") or f"{it.id}.mp4")
            if not why and not f.exists() and not (it.vdir / "ARCHIVED.json").exists():
                why = f"{f.name} is missing"
            if not why and it.film:
                if film_gate(c, it.film) != "approved":
                    why = f"its film {it.film} is not final-approved (final gate: {film_gate(c, it.film)})"
                elif it.film not in films:
                    why = f"its film {it.film} has no release time yet"
                else:
                    it.earliest = films[it.film] + timedelta(hours=float(cfg["film_cut_after_hours"]))
            if not why and pg and pg["kind"] == "film" and not pg.get("start_day"):
                why = f"teaser for {pg['film']}, which has no release time yet"
            if why:
                rep["held"].append({"key": it.key, "id": it.id, "why": why})
                continue
            cands.append(it)

        slot_list = slots(cfg, now, days)
        unplaced = place(c, cfg, cands, fixed, slot_list, days, films)
        placed = sorted([it for it in cands if it.at], key=lambda x: x.at)
        reels(c, cfg, placed, fixed)
        for it in placed:
            plats = platforms_for(c, cfg, it)
            if not plats:
                it.why.append("no platform left")
                unplaced.append(it)
                continue
            pg, d = it.peg, it.day
            lead = []
            if pg and pg.get("start_day") and pg["start_day"] <= d <= pg["end_day"]:
                lead.append(f"{'news peg' if pg['kind'] == 'news' else 'teaser' if pg['kind'] == 'film' else 'event'}: "
                            f"{pg['what']} (window to {pg['end_day']:%a %d %b})")
            elif pg and pg.get("start_day"):
                lead.append(f"peg {pg['what']} window has passed: evergreen now")
            elif it.film:
                lead.append(f"from film {it.film} (out {_fmt(films.get(it.film))} IST)")
            else:
                lead.append("evergreen")
            lead.append(f"hook {it.shape_label}, look {it.look}" + (f", era {it.era}" if it.era else ""))
            if it.approved_at:
                lead.append(f"approved {it.approved_at:%d %b %H:%M}")
            sch = schedule_for(cfg, it.at, plats, now)
            out["items"].append({
                "kind": "short", "channel": c.slug, "video": it.video, "id": it.id, "key": it.key,
                "title": it.s.get("title") or "", "slot": it.at.strftime(FMT),
                "slot_et": f"{it.at.astimezone(ET):%a %d %b %H:%M}", "platforms": plats,
                "social_at": (sch.get("social_at") or "").replace("T", " "),
                "upload": (sch.get("youtube_upload") or "").replace("T", " "),
                "hook_shape": it.shape_label, "look": it.look, "era": it.era, "why": lead + it.why})
        for it in unplaced:
            rep["held"].append({"key": it.key, "id": it.id, "why": "; ".join(it.why) or "not placed"})
        out["channels"][c.slug] = rep
    out["items"].sort(key=lambda x: (x["slot"], x["channel"]))
    return out


def show_plan(p: dict, path: Path | None) -> str:
    lines = [f"Release plan, {p['made']} IST, next {p['days']} days. Nothing was changed."]
    for slug, rep in p["channels"].items():
        mine = [x for x in p["items"] if x["channel"] == slug]
        lines.append(f"\n{rep['name']} ({slug}): {sum(x['kind'] == 'short' for x in mine)} Short(s), "
                     f"{sum(x['kind'] == 'film' for x in mine)} film(s) to schedule")
        if mine:
            lines.append(f"  {'IST':16} {'US Eastern':16} {'item':34} {'to':9} {'Reel':6} why")
        for x in mine:
            t = _ist(x["slot"])
            to = "film" if x["kind"] == "film" else " ".join({"youtube": "YT", "instagram": "IG", "facebook": "FB"}[q]
                                                                for q in x["platforms"])
            reel = (x.get("social_at") or "")[11:16] or "-"
            item = f"{x['video']}/{x['id']}" if x["kind"] == "short" else x["id"]
            lines.append(f"  {t:%a %d %b %H:%M} {x['slot_et']:16} {item:34} {to:9} {reel:6} {'; '.join(x['why'])}")
        for k, label in (("upcoming", "already scheduled"), ("films", "films"), ("held", "held"),
                         ("waiting", "waiting for Shubham"), ("notes", "notes")):
            for e in rep.get(k) or []:
                lines.append(f"  {label}: " + (e if isinstance(e, str) else f"{e['key']}: {e['why']}"))
    if path:
        lines.append(f"\nWritten to {path}. Schedule it with: .venv/bin/python tools/release.py apply {path} "
                     "[--only <id>,...] [--dry-run]")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------- apply
def _via(now: datetime) -> str:
    return f"{VIA} {now:%Y-%m-%d %H:%M}"


def apply_short(c, x: dict, now: datetime, dry: bool) -> str:
    cfg = settings(c)
    vdir = c.videos_dir / str(x.get("video") or "")
    if not str(x.get("video") or "") or not vdir.is_dir():
        raise Refused(f"no video folder {x.get('video')!r}")
    its, _ = items_of(c)
    it = next((i for i in its if i.vdir == vdir and i.id == x.get("id")), None)
    if it is None:
        raise Refused("this Short is no longer in its manifest")
    it.film = "" if is_radar(it.video) else it.video
    s = it.s
    if not s.get("approved"):
        raise Refused("not approved (Shubham approves Shorts on the dashboard)")
    if s.get("status") == "withdrawn":
        raise Refused("withdrawn")
    if s.get("sample"):
        raise Refused("a filler sample, never published")
    if changes_pending(s):
        raise Refused(f"{changes_pending(s)} after the approval")
    st = state(it)
    if st == "posted":
        raise Refused("already posted (" + ", ".join((["YouTube " + s["youtube_id"]] if s.get("youtube_id") else [])
                                                      + _done(it.post)) + ")")
    if st == "scheduled":
        raise Refused(f"already scheduled ({s.get('schedule_ist') or s.get('social_ist') or 'Reel entry approved'}, "
                      f"via {s.get('scheduled_via') or (it.post or {}).get('approved_via') or '?'})")
    t = _ist(x.get("slot"))
    if not t:
        raise Refused(f"bad slot {x.get('slot')!r}")
    if t < now + timedelta(minutes=float(cfg["lead_minutes"])):
        raise Refused(f"its slot {_fmt(t)} IST has passed or is under {cfg['lead_minutes']} minutes away; plan again")
    plats = [p for p in (x.get("platforms") or []) if p in short_schedule.PLATFORMS]
    own = s.get("platforms") or list(short_schedule.PLATFORMS)
    if not plats or [p for p in plats if p not in own or p not in (cfg.get("platforms") or [])]:
        raise Refused(f"platforms {x.get('platforms')} are not all allowed for this Short ({own})")
    gap = timedelta(hours=float(cfg["min_gap_hours"]))
    d = day_of(t, cfg)
    others = [o for o in its if o is not it and not o.s.get("sample") and state(o) in ("posted", "scheduled")
              and existing_time(o)]                    # the same Shorts the plan counted
    clash = next((o for o in others if abs(existing_time(o) - t) < gap), None)
    if clash:
        raise Refused(f"{clash.video}/{clash.id} is now at {_fmt(existing_time(clash))} IST, under "
                      f"{cfg['min_gap_hours']} h from this slot; plan again")
    if cfg.get("shorts_per_day") and sum(day_of(existing_time(o), cfg) == d for o in others) >= int(cfg["shorts_per_day"]):
        raise Refused(f"{d:%a %d %b} already has {cfg['shorts_per_day']} Short(s); plan again")
    for fm in films_of(c):                             # a film's release keeps its hours to itself (and its own Shorts)
        ft = fm.publish_at or fm.calendar
        if ft and fm.id != it.film and abs(ft - t) < gap:
            raise Refused(f"the film {fm.id} is out at {_fmt(ft)} IST, under {cfg['min_gap_hours']} h from this slot; "
                          "plan again")
    if it.film and film_gate(c, it.film) != "approved":
        raise Refused(f"its film {it.film} is not final-approved")
    f = vdir / "shorts" / str(s.get("file") or f"{it.id}.mp4")
    if not f.exists() and not (vdir / "ARCHIVED.json").exists():
        raise Refused(f"{f.name} is missing")
    sch = schedule_for(cfg, t, plats, now)
    if dry:
        return f"would schedule: {json.dumps(sch)}"
    index = next(i for i, e in enumerate(manifest.load(vdir)["shorts"]) if e.get("id") == it.id)
    msg = short_schedule.apply(c.dir, vdir, index, sch, _via(now), now)
    events.emit("operator", "schedule", channel=c.slug, video=vdir.name, ref=it.id,
                title=f"Short “{s.get('title') or it.id}” ({vdir.name}) scheduled: {msg}", why=_via(now))
    return msg


def apply_film(c, x: dict, now: datetime, dry: bool) -> str:
    cfg = settings(c)
    vid = str(x.get("id") or "")
    f = next((f for f in films_of(c) if f.id == vid), None)
    if f is None:
        raise Refused(f"{vid} is not a film of {c.slug}")
    if f.final != "approved":
        raise Refused(f"the final gate is not approved (now: {f.final}); Shubham approves it on the dashboard")
    if f.paused:
        raise Refused("the film is paused")
    if not film_final_files(c, vid):
        raise Refused("no final render on disk for the approved final gate")
    if f.youtube_id:
        raise Refused(f"already on YouTube ({f.youtube_id})")
    if f.publish_at:
        raise Refused(f"already scheduled: package.json publish_at {f.publish_at:%Y-%m-%d %H:%M}")
    if not f.package:
        raise Refused("no package.json to upload with")
    t = _ist(x.get("slot"))
    lead = float((cfg.get("film") or {}).get("lead_hours", 3))
    if not t or t < now + timedelta(hours=lead):
        raise Refused(f"its slot {_fmt(t)} IST has passed or is under {lead:g} h away; plan again")
    if dry:
        return f"would set package.json publish_at {t:%Y-%m-%d %H:%M} and calendar.json"
    via = _via(now)
    pp = f.dir / "package.json"
    pk = _json(pp)
    if not isinstance(pk, dict):
        raise Refused("package.json is unreadable")
    pk.update(publish_at=f"{t:%Y-%m-%d %H:%M}", publish_at_via=via)
    _write_json(pp, pk)
    cal = sync_calendar(c, vid, t, f.title, via)
    events.emit("operator", "release", channel=c.slug, video=vid, ref=vid,
                title=f"film {vid}: release set to {t:%a %d %b %H:%M} IST (package.json publish_at; calendar {cal})",
                why=via)
    msg = f"publish_at {t:%Y-%m-%d %H:%M} IST in package.json; calendar.json {cal}"
    fb = queue_posts(c).get(f"{vid}-fb-long")
    if fb and not _done(fb) and _ist(fb.get("publish_at")) != t:
        msg += f"; note: the Facebook long entry {vid}-fb-long still says {fb.get('publish_at')}"
    elif not fb:
        msg += f"; for the Facebook long and Reel entries (unapproved): tools/distribution.py {c.slug} {vid} --write"
    return msg + ". Next: the channel's upload step uploads it private with this publishAt (pipeline/stages/publish.py)"


def sync_calendar(c, vid: str, t: datetime, title: str, via: str) -> str:
    """Keep the film's calendar.json release at the time just set. Returns what changed."""
    p = c.dir / "calendar.json"
    cal = _json(p)
    if not isinstance(cal, dict):
        cal = {"releases": []}
    rels = cal.setdefault("releases", [])
    r = next((r for r in rels if isinstance(r, dict) and r.get("video") == vid), None)
    day, hm = f"{t:%Y-%m-%d}", f"{t:%H:%M}"
    if r is None:
        rels.append({"date": day, "time": hm, "kind": "long", "title": title, "video": vid, "set_by": via})
        what = "entry added"
    elif (r.get("date"), r.get("time")) != (day, hm):
        r.update(date=day, time=hm, set_by=via)
        what = "entry moved"
    else:
        return "unchanged"
    rels.sort(key=lambda r: (str(r.get("date", "")), str(r.get("time", ""))))
    _write_json(p, cal)
    return what


def apply(path: Path, only: list[str] | None = None, dry: bool = False, now: datetime | None = None,
          chans: list | None = None) -> int:
    now = now or _now()
    p = _json(Path(path))
    if not isinstance(p, dict) or p.get("tool") != "tools/release.py" or not isinstance(p.get("items"), list):
        raise SystemExit(f"{path} is not a plan from tools/release.py plan")
    made = _ist(p.get("made"))
    if made and now - made > timedelta(hours=24):
        print(f"note: the plan was made {_fmt(made)} IST; every item is checked again before scheduling")
    items, rc, done = p["items"], 0, 0
    if only:
        want = {w.strip() for o in only for w in o.split(",") if w.strip()}
        items = [x for x in items if want & {x.get("id"), f"{x.get('video')}/{x.get('id')}", x.get("key")}]
        found = {v for x in items for v in (x.get("id"), f"{x.get('video')}/{x.get('id')}", x.get("key"))}
        for w in sorted(want - found):
            print(f"REFUSED {w}: not in the plan")
            rc = 1
    by = {c.slug: c for c in (chans if chans is not None else live_channels())}
    for x in sorted(items, key=lambda x: str(x.get("slot"))):
        name = x.get("key") or x.get("id")
        try:
            c = by.get(x.get("channel"))
            if c is None:
                raise Refused(f"channel {x.get('channel')} is not live")
            if x.get("kind") == "short":
                msg = apply_short(c, x, now, dry)
            elif x.get("kind") == "film":
                msg = apply_film(c, x, now, dry)
            else:
                raise Refused(f"unknown kind {x.get('kind')!r}")
            print(f"{'DRY ' if dry else ''}OK {name}: {msg}")
            done += 1
        except (Refused, short_schedule.Invalid) as e:
            rc = 1
            print(f"REFUSED {name}: {e}")
            if not dry:
                events.emit("operator", "refused", level="warn", channel=str(x.get("channel") or ""),
                            video=str(x.get("video") or ""), ref=str(x.get("id") or ""),
                            title=f"not scheduled: {name}", why=str(e))
    print(f"{done} of {len(items)} item(s) {'would be ' if dry else ''}scheduled")
    return rc


# --------------------------------------------------------------------------------------------- check
def public_ids(c) -> tuple[set | None, datetime | None]:
    """YouTube ids the latest metrics row saw as public on the channel page, and when it was taken."""
    try:
        rows = [l for l in (c.dir / "ops" / "metrics.jsonl").read_text().splitlines() if l.strip()]
        last = json.loads(rows[-1])
    except (OSError, ValueError, IndexError):
        return None, None
    yt = last.get("youtube") or {}
    ids = {v.get("id") for v in yt.get("public_videos", []) if v.get("id")} | \
          {v.get("video") for v in yt.get("videos_28d", []) if v.get("video")}
    return ids, _ist(last.get("at") or last.get("date"))


def log_lines(c, task: str, needle: str, since: datetime, now: datetime, n: int = 2) -> list[str]:
    """The last lines of the channel's task logs (logs/ops/<slug>/<task>-YYYY-MM-DD.log) that mention `needle`."""
    out, d = [], (since - timedelta(days=1)).date()
    pat = re.compile(rf"(?<![\w-]){re.escape(needle)}(?![\w-])")     # the id as a whole token, not inside another
    while d <= now.date():
        try:
            text = (OPS_LOGS / c.slug / f"{task}-{d:%Y-%m-%d}.log").read_text(errors="replace")
            out += [ln.strip() for ln in text.splitlines() if pat.search(ln)]
        except OSError:
            pass
        d += timedelta(days=1)
    return out[-n:]


def check(chans: list, days: int = 3, now: datetime | None = None) -> tuple[int, list[tuple]]:
    now = now or _now()
    since, rows = now - timedelta(days=days), []

    def row(status, c, item, t, detail):
        rows.append((status, c.slug, item, t, detail))

    for c in chans:
        cfg = settings(c)
        its, _ = items_of(c)
        public, seen = public_ids(c)
        for it in its:
            s = it.s
            if s.get("status") == "withdrawn" or s.get("sample"):
                continue
            plats = s.get("platforms") or list(short_schedule.PLATFORMS)
            pub, up, yid = _ist(s.get("schedule_ist")), _ist(s.get("upload_ist")), s.get("youtube_id")
            if pub and "youtube" in plats and since <= pub <= now - GRACE:
                if not yid:
                    why = log_lines(c, "shorts-upload", it.id, since, now)
                    row("FAILED", c, f"{it.video}/{it.id}", pub, "not on YouTube" + (f"; log: {' | '.join(why)}" if why else
                                                                                    "; no uploader log line mentions it"))
                elif public is not None and seen and seen > pub + timedelta(hours=2) and yid not in public:
                    row("WARN", c, f"{it.video}/{it.id}", pub, f"uploaded ({yid}) but not public on the channel page at "
                        f"{seen:%d %b %H:%M} (ops/metrics.jsonl): check it in Studio")
                else:
                    row("ok", c, f"{it.video}/{it.id}", pub, f"YouTube {yid}")
            elif pub and pub > now - GRACE and not yid and up and up < now - GRACE and "youtube" in plats:
                why = log_lines(c, "shorts-upload", it.id, since, now)
                row("WARN", c, f"{it.video}/{it.id}", pub, f"upload was due {_fmt(up)} IST and has not happened"
                    + (f"; log: {' | '.join(why)}" if why else ""))
        for pid, p in queue_posts(c).items():
            at = _ist(p.get("publish_at"))
            if not p.get("approved") or not at or not since <= at <= now - GRACE:
                continue
            res = p.get("result") or {}
            for tgt in p.get("targets") or []:
                if res.get(tgt):
                    row("ok", c, pid, at, f"{tgt} {res[tgt].get('permalink') or res[tgt].get('media_id') or res[tgt].get('video_id') or ''}")
                    continue
                why = []
                if p.get("held_late"):
                    why.append("held: more than 12 h late (set a new publish_at)")
                if p.get("after_short"):
                    why.append("waits for its YouTube Short (after_short)")
                why += log_lines(c, "social", pid, since, now) + log_lines(c, "social", "no credentials", since, now, 1)
                row("FAILED", c, pid, at, f"not posted to {tgt}" + (f"; {' | '.join(why)}" if why else
                                                                   "; no publisher log line mentions it"))
        for f in films_of(c):
            if f.publish_at and since <= f.publish_at <= now - GRACE:
                row("ok" if f.youtube_id else "FAILED", c, f.id, f.publish_at,
                    f"YouTube {f.youtube_id}" if f.youtube_id else "release time passed and it is not on YouTube")
            elif not f.publish_at and f.calendar and since <= f.calendar <= now - GRACE and not f.youtube_id:
                if f.final == "approved":
                    row("FAILED", c, f.id, f.calendar, "calendar release passed; the approved film is not on YouTube")
                else:
                    row("WARN", c, f.id, f.calendar, f"calendar release passed; final gate {f.final} (next gate: {f.next_gate})")
        for e in events.tail(400, hours=days * 24 + 1, src="task", channel=c.slug, level="error"):
            if str(e.get("ref", "")).endswith(("/shorts-upload", "/social")):
                row("WARN", c, e.get("ref", ""), _ist(e.get("ts")), f"task failed: {e.get('why') or e.get('title') or ''}")
    rows.sort(key=lambda r: (r[3] or now, r[1], r[2]))
    return (1 if any(r[0] == "FAILED" for r in rows) else 0), rows


def show_check(rows: list[tuple], now: datetime, days: int) -> str:
    lines = [f"Release check, {now:%a %d %b %H:%M} IST, last {days} days"]
    for st, slug, item, t, detail in rows:
        lines.append(f"  {st:6} {slug:14} {item:40} {_fmt(t):17} {detail}")
    if not rows:
        lines.append("  nothing was due")
    n = Counter(r[0] for r in rows)
    lines.append(f"{n['FAILED']} failed, {n['WARN']} warnings, {n['ok']} ok")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tools/release.py", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="propose slots; writes the plan file, changes nothing else")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--channel")
    p.add_argument("--out")
    a = sub.add_parser("apply", help="schedule the items of a plan file")
    a.add_argument("plan_file")
    a.add_argument("--only", action="append", default=[])
    a.add_argument("--dry-run", action="store_true")
    k = sub.add_parser("check", help="did everything whose time has passed go out?")
    k.add_argument("--days", type=int, default=3)
    k.add_argument("--channel")
    args = ap.parse_args(argv)
    if args.cmd == "plan":
        out = Path(args.out) if args.out else PLAN_FILE
        res = plan(live_channels(args.channel), args.days)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str) + "\n")
        print(show_plan(res, out))
        return 0
    if args.cmd == "apply":
        return apply(Path(args.plan_file), args.only, args.dry_run)
    now = _now()
    rc, rows = check(live_channels(args.channel), args.days, now)
    print(show_check(rows, now, args.days))
    return rc


if __name__ == "__main__":
    sys.exit(main())

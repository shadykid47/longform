"""Where and when an approved Short goes out, as the owner sets it on the dashboard (Channels, Shorts, Schedule).

Nothing here is particular to one channel. A plan is

    {"platforms": ["youtube", "instagram", "facebook"],      # any non-empty subset
     "youtube_public": "now" | "YYYY-MM-DDTHH:MM",          # when the YouTube Short becomes public (IST)
     "youtube_upload": "now" | "YYYY-MM-DDTHH:MM",          # when it is uploaded (private until it goes public)
     "social_at": "now" | "YYYY-MM-DDTHH:MM"}               # when the Instagram/Facebook Reel posts (IST)

apply() writes it into the Short's manifest entry (`platforms`, `schedule_ist`, `upload_ist`, `public_now`,
`social_ist`) and keeps one Reel entry for the Short in the channel's social queue (id `<video>-reel-<short id>`,
approved by this action: setting the schedule on the dashboard is the owner's decision to post). The two workers do the
rest: tools/shorts_upload.py (YouTube, every 15 min) and tools/social/publish.py (Instagram/Facebook, every 15 min).
"now" means the next run of those workers, within about 15 minutes.

unschedule() takes a Short off every platform it has not reached yet. A part that already happened (on YouTube, posted
to Instagram or Facebook) is never changed here.
"""
from __future__ import annotations

import fcntl
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from pipeline import shorts as manifest

IST = ZoneInfo("Asia/Kolkata")
PLATFORMS = ("youtube", "instagram", "facebook")
SOCIAL = ("instagram", "facebook")
FMT = "%Y-%m-%d %H:%M"
MIN_LEAD = timedelta(minutes=20)       # a YouTube public time this close is uploaded public at once (publishAt must be ahead)
FOOTER = "Narration and some visuals are AI-generated."


class Invalid(ValueError):
    """The plan cannot be applied; the message says why, for the owner."""


def _now() -> datetime:
    return datetime.now(IST).replace(second=0, microsecond=0)


def parse(v, what: str, now: datetime) -> datetime:
    """'now' or a local IST time ('YYYY-MM-DDTHH:MM' from a datetime-local input, or 'YYYY-MM-DD HH:MM')."""
    v = str(v or "").strip()
    if v == "now":
        return now
    if not v:
        raise Invalid(f"choose when for {what}")
    try:
        t = datetime.fromisoformat(v.replace("T", " ")).replace(second=0, microsecond=0)
    except ValueError:
        raise Invalid(f"{what}: '{v}' is not a date and time")
    t = t.replace(tzinfo=IST) if t.tzinfo is None else t.astimezone(IST)
    if t < now - timedelta(minutes=1):
        raise Invalid(f"{what} is in the past ({t:%d %b %H:%M} IST)")
    return t


def post_id(video: str, short_id: str) -> str:
    return f"{video}-reel-{short_id}"


def _queue(chan_dir: Path):
    """(lock file, queue path, queue) under the publisher's own lock (tools/social/publish.py)."""
    sd = chan_dir / "social"
    sd.mkdir(parents=True, exist_ok=True)
    lk = open(sd / ".publish.lock", "w")
    fcntl.flock(lk, fcntl.LOCK_EX)
    qp = sd / "queue.json"
    q = json.loads(qp.read_text()) if qp.exists() else {"posts": []}
    q.setdefault("posts", [])
    return lk, qp, q


def _write(qp: Path, q: dict):
    tmp = qp.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, indent=2, ensure_ascii=False))
    tmp.replace(qp)


def _posted(p: dict | None) -> list[str]:
    return [t for t, r in ((p or {}).get("result") or {}).items() if r]


def caption(s: dict) -> str:
    cap = (s.get("ig_caption") or "").strip()
    if not cap:
        cap = "\n\n".join(x for x in (s.get("title", ""), s.get("hook", "")) if x)
    return cap if FOOTER in cap else f"{cap}\n\n{FOOTER}"


def apply(chan_dir: Path, vdir: Path, index: int, plan: dict, via: str, now: datetime | None = None) -> str:
    now = now or _now()
    data = manifest.load(vdir)
    if not 0 <= index < len(data["shorts"]):
        raise Invalid("unknown Short")
    s = data["shorts"][index]
    if not s.get("approved"):
        raise Invalid("approve the Short before scheduling it")
    if s.get("status") == "withdrawn":
        raise Invalid("this Short was withdrawn")
    plats = [p for p in PLATFORMS if p in (plan.get("platforms") or [])]
    if not plats:
        raise Invalid("choose at least one platform")
    parts = []

    # --- YouTube ---
    on_yt = bool(s.get("youtube_id"))
    if "youtube" in plats and not on_yt:
        pub = parse(plan.get("youtube_public"), "the YouTube public time", now)
        up = parse(plan.get("youtube_upload") or "now", "the YouTube upload time", now)
        if up > pub:
            raise Invalid("the upload time must be before the public time")
        public_now = pub - now < MIN_LEAD
        if not public_now and pub - up < MIN_LEAD:
            raise Invalid("upload at least 20 minutes before the public time (or make it public now)")
        s.update(schedule_ist=pub.strftime(FMT), upload_ist=up.strftime(FMT), public_now=public_now)
        s.pop("warned_no_link", None)
        parts.append("YouTube: public " + ("now" if public_now else f"{pub:%d %b %H:%M}") +
                     ("" if public_now else ", uploaded " + ("now" if up <= now else f"{up:%d %b %H:%M}")))
    elif "youtube" in plats:
        parts.append("YouTube: already uploaded, unchanged (change its time in YouTube Studio)")
    elif on_yt:
        raise Invalid("this Short is already on YouTube; remove it there, then untick YouTube")
    else:
        for k in ("schedule_ist", "upload_ist", "public_now"):
            s.pop(k, None)

    # --- Instagram / Facebook: one Reel entry in the social queue ---
    targets = [t for t in SOCIAL if t in plats]
    lk, qp, q = _queue(chan_dir)
    try:
        pid = post_id(vdir.name, s["id"])
        p = next((x for x in q["posts"] if x.get("id") == pid), None)
        done = _posted(p)
        gone = [t for t in done if t not in targets]
        if gone:
            raise Invalid(f"already posted to {', '.join(gone)}; delete it there first")
        if targets:
            at = parse(plan.get("social_at"), "the Instagram/Facebook time", now)
            f = vdir / "shorts" / (s.get("reel_file") or s["file"])
            if not f.exists():
                raise Invalid(f"the Reel file {f.name} is missing")
            if p is None:
                p = {"id": pid, "video": vdir.name, "kind": "reel"}
                q["posts"].append(p)
            todo = [t for t in targets if t not in done]
            if todo:
                p.update(files=[str(f.relative_to(chan_dir))], targets=targets, caption=caption(s),
                         publish_at=at.isoformat(), approved=True, approved_via=via, short={"video": vdir.name, "id": s["id"]})
                p.pop("held_late", None)
                parts.append(f"{' + '.join(t.title() for t in todo)}: " + ("now" if at <= now else f"{at:%d %b %H:%M}"))
            s["social_ist"] = at.strftime(FMT)
        elif p is not None:
            q["posts"] = [x for x in q["posts"] if x.get("id") != pid]
            s.pop("social_ist", None)
        else:
            s.pop("social_ist", None)
        s.update(platforms=plats, scheduled_via=via)
        manifest.save(vdir, data)          # manifest first: a queue entry never exists for an unscheduled Short
        _write(qp, q)
    finally:
        lk.close()
    return "; ".join(parts)


def unschedule(chan_dir: Path, vdir: Path, index: int, via: str) -> str:
    data = manifest.load(vdir)
    if not 0 <= index < len(data["shorts"]):
        raise Invalid("unknown Short")
    s = data["shorts"][index]
    out = []
    if not s.get("youtube_id") and s.get("schedule_ist"):
        for k in ("schedule_ist", "upload_ist", "public_now"):
            s.pop(k, None)
        out.append("YouTube")
    lk, qp, q = _queue(chan_dir)
    try:
        pid = post_id(vdir.name, s["id"])
        p = next((x for x in q["posts"] if x.get("id") == pid), None)
        if p is not None:
            done = _posted(p)
            if done:
                out += [t.title() for t in SOCIAL if t not in done and t in (p.get("targets") or [])]
                p["targets"] = done              # what is posted stays; nothing more goes out
            else:
                q["posts"] = [x for x in q["posts"] if x.get("id") != pid]
                out.append("Instagram/Facebook")
        s.pop("social_ist", None)
        s["scheduled_via"] = via
        manifest.save(vdir, data)
        _write(qp, q)
    finally:
        lk.close()
    return ("taken off " + ", ".join(out)) if out else "nothing was scheduled"


def due_youtube(s: dict, now: datetime) -> tuple[bool, bool]:
    """(upload now?, upload as public?) for a Short with a dashboard schedule (upload_ist set)."""
    try:
        up = datetime.fromisoformat(s["upload_ist"]).replace(tzinfo=IST)
        pub = datetime.fromisoformat(s["schedule_ist"]).replace(tzinfo=IST)
    except (KeyError, ValueError):
        return False, False
    if now < up:
        return False, False
    return True, bool(s.get("public_now")) or pub - now < MIN_LEAD

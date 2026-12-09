"""Upcoming schedule for a time window, for both channels. Used by the Telegram /schedule command.

Sources:
  channels/<slug>/calendar.json              long-video release dates, planned Short slots, reminders (IST dates)
  channels/<slug>/videos/*/shorts/shorts.json  Shorts with schedule_ist (every channel; _radar = radar Shorts)
  channels/<slug>/social/queue.json          Instagram/Facebook posts (publish_at with timezone)
  tools/ops.py (ops.yaml + channel.yaml ops.tasks)  scheduled runs (fixed-time tasks; interval tasks are noted once)

  python tools/schedule.py [today|tomorrow|week|next-week|7d|14d|YYYY-MM-DD [YYYY-MM-DD]]
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
IST = ZoneInfo("Asia/Kolkata")
sys.path.insert(0, str(ROOT))
from pipeline import channels as _registry  # noqa: E402

CHANNELS = {c.slug: c.code.upper() for c in _registry.active()}  # slug -> tag shown in the schedule
ICON = {"long": "🎬", "short": "📱", "short-slot": "📱", "reel": "📸", "carousel": "🖼", "story": "📸", "post": "📸",
        "reminder": "⏰", "cron": "⚙️"}


def parse_window(args: list[str], today: date | None = None) -> tuple[datetime, datetime, str]:
    """Window [start, end) in IST from bot/CLI words. Default: the next 7 days from now."""
    today = today or datetime.now(IST).date()
    now = datetime.now(IST)
    a = [x.lower() for x in args]

    def day(d):
        return datetime.combine(d, time(0), IST)

    if not a or a[0] in ("7d", "week"):
        return now, day(today + timedelta(days=7)), "next 7 days"
    if a[0] == "today":
        return now, day(today + timedelta(days=1)), "today"
    if a[0] == "tomorrow":
        return day(today + timedelta(days=1)), day(today + timedelta(days=2)), "tomorrow"
    if a[0] in ("next-week", "nextweek"):
        mon = today + timedelta(days=7 - today.weekday())
        return day(mon), day(mon + timedelta(days=7)), f"week of {mon:%a %d %b}"
    if a[0] == "month":
        return now, day(today + timedelta(days=30)), "next 30 days"
    m = re.fullmatch(r"(\d+)([dhw])", a[0])
    if m:
        n, u = int(m.group(1)), m.group(2)
        delta = {"d": timedelta(days=n), "h": timedelta(hours=n), "w": timedelta(weeks=n)}[u]
        return now, now + delta, f"next {n}{u}"
    try:
        d0 = date.fromisoformat(a[0])
        d1 = date.fromisoformat(a[1]) if len(a) > 1 else d0
    except ValueError:
        raise ValueError("Use: today | tomorrow | week | next-week | month | 3d | 12h | 2w | YYYY-MM-DD [YYYY-MM-DD]")
    if d1 < d0:
        d0, d1 = d1, d0
    return day(d0), day(d1 + timedelta(days=1)), f"{d0:%a %d %b}" + (f" – {d1:%a %d %b}" if d1 != d0 else "")


def _calendar(slug: str, tag: str) -> list[dict]:
    p = ROOT / "channels" / slug / "calendar.json"
    if not p.exists():
        return []
    cal = json.loads(p.read_text())
    out = []
    for r in cal.get("releases", []):
        d = date.fromisoformat(r["date"])
        t = time.fromisoformat(r["time"]) if r.get("time") else None
        status = ""
        if r.get("video"):
            status = _video_status(slug, r["video"])
        out.append({"at": datetime.combine(d, t or time(0), IST), "timed": bool(t), "ch": tag, "kind": r.get("kind", "long"),
                    "text": r.get("title", r.get("video") or "?") + (f" ({r['video']})" if r.get("video") else ""),
                    "status": status})
    for r in cal.get("reminders", []):
        out.append({"at": datetime.combine(date.fromisoformat(r["date"]), time(0), IST), "timed": False, "ch": tag,
                    "kind": "reminder", "text": r["title"], "status": ""})
    return out


def _video_status(slug: str, vid: str) -> str:
    """Gate summary for a long video, e.g. 'final ⏳' or 'approved'."""
    try:
        sys.path.insert(0, str(ROOT))
        from pipeline import gates
        ch = _registry.get(slug).code
        if not gates.vdir(ch, vid).is_dir():
            return "no folder yet"
        if ch == "m2m" and gates.load(ch, vid).get("approved"):
            return "✅ approved"
        nxt = gates.next_gate(ch, vid)
        return f"next gate: {nxt} ({gates.status(ch, vid, nxt)})" if nxt else "✅ all gates"
    except Exception:
        return ""


def _shorts(slug: str, tag: str) -> list[dict]:
    from pipeline import shorts as manifest
    out = []
    for sj in (ROOT / "channels" / slug / "videos").glob("*/shorts/shorts.json"):
        vdir = sj.parents[1]
        for i, s in enumerate(manifest.load(vdir).get("shorts", [])):
            when = s.get("schedule_ist")
            if not when or s.get("status") == "withdrawn":
                continue
            try:
                at = datetime.fromisoformat(when).replace(tzinfo=IST)
            except ValueError:
                continue
            what = "radar Short" if vdir.name == manifest.RADAR else f"YT Short {i + 1} ({vdir.name})"
            out.append({"at": at, "timed": True, "ch": tag, "kind": "short", "text": f"{what}: {s.get('title', '')}",
                        "status": "✅ approved" if s.get("approved") else "⚠️ not approved"})
    return out


def _social(slug: str, tag: str) -> list[dict]:
    p = ROOT / "channels" / slug / "social" / "queue.json"
    if not p.exists():
        return []
    out = []
    for q in json.loads(p.read_text()).get("posts", []):
        try:
            at = datetime.fromisoformat(q["publish_at"]).astimezone(IST)
        except (KeyError, ValueError):
            continue
        res = q.get("result", {}) or {}
        posted = [t for t in q.get("targets", []) if res.get(t)]
        status = f"✅ posted ({', '.join(posted)})" if posted else ("⏸ held" if q.get("held") else "✅ approved" if q.get("approved") else "⚠️ not approved")
        out.append({"at": at, "timed": True, "ch": tag, "kind": q.get("kind", "post"),
                    "text": f"IG/FB {q.get('kind', 'post')}: {q['id']}", "status": status,
                    "targets": q.get("targets", []), "posted": posted, "id": q["id"]})
    return out


def _cron(start: datetime, end: datetime) -> tuple[list[dict], list[str]]:
    """Scheduled server runs inside the window, from tools/ops.py (fixed-time tasks); interval tasks come back as notes."""
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import ops
        runs = ops.planned(start.astimezone(ops.TZ), end.astimezone(ops.TZ))
        notes = sorted({f"{t['owner']}/{t['name']}: every {t['spec']['every']}" for t in ops.tasks()
                        if "every" in t["spec"] and not ops.skip_reason(t)})
    except Exception as e:
        return [], [f"scheduler unreadable: {e}"]
    out = [{"at": r["at"].astimezone(IST), "timed": True, "ch": "srv", "kind": "cron", "text": f"{r['owner']}/{r['name']}",
            "status": ""} for r in runs]
    return out, notes


def upcoming(start: datetime, end: datetime, cron: bool = True) -> tuple[list[dict], list[str]]:
    events = []
    for slug, tag in CHANNELS.items():
        events += _calendar(slug, tag) + _shorts(slug, tag) + _social(slug, tag)
    # all-day items count for their whole day
    last = end.date() if end.time() != time(0) else end.date() - timedelta(days=1)
    events = [e for e in events if ((start <= e["at"] < end) if e["timed"] else (start.date() <= e["at"].date() <= last))]
    notes = []
    if cron:
        c, notes = _cron(start, end)
        if end - start > timedelta(days=3):  # long windows: one footer line instead of the same runs every day
            daily = sorted({(e["at"].strftime("%H:%M"), e["text"]) for e in c})
            notes = [f"daily {t} {txt}" for t, txt in daily] + notes
        else:
            events += c
    events.sort(key=lambda e: (e["at"].date(), e["timed"], e["at"]))
    return events, notes


def render(args: list[str], cron: bool = True) -> str:
    start, end, label = parse_window(args)
    events, notes = upcoming(start, end, cron)
    lines = [f"🗓 Schedule: {label} (IST)"]
    day = None
    for e in events:
        d = e["at"].date()
        if d != day:
            day = d
            lines.append(f"\n{d:%a %d %b}")
        when = e["at"].strftime("%H:%M") if e["timed"] else "all day"
        st = f" · {e['status']}" if e["status"] else ""
        lines.append(f"  {when}  {ICON.get(e['kind'], '•')} [{e['ch']}] {e['text']}{st}")
    if not events:
        lines.append("\nNothing scheduled.")
    if notes:
        lines.append("\n⚙️ Server: " + "; ".join(notes))
    return "\n".join(lines)


if __name__ == "__main__":
    try:
        print(render(sys.argv[1:]))
    except ValueError as e:
        sys.exit(str(e))

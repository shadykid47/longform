#!/usr/bin/env python3
"""Ops dashboard: collect channel metrics, gates, Shorts, social queue, scheduler and radar data into one dict and inject
it into tools/dashboard/template.html (placeholder `/*__DATA__*/null`), writing logs/dashboard/site/index.html.

  .venv/bin/python tools/dashboard/build.py           # build the page
  .venv/bin/python tools/dashboard/build.py --json    # print the data dict, write nothing

Read-only over the repo: no network calls, no secrets (.env is never read here), never approves or posts anything.
Each section is wrapped: a failing source adds a line to data["errors"] and the rest still builds.
"""
from __future__ import annotations

import html
import json
import os
import shutil
import sys
import threading
import traceback
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import review_marks  # noqa: E402  (the owner's change requests; derived from review-notes.md)

IST = ZoneInfo("Asia/Kolkata")
TEMPLATE = Path(__file__).resolve().parent / "template.html"
SITE = ROOT / "logs" / "dashboard" / "site"
PLACEHOLDER = "/*__DATA__*/null"
METRIC_KEYS = ("subscribers", "watch_hours_365d", "shorts_views_90d")

ERRORS: list[str] = []


def section(name: str, default):
    """Decorator-free helper: run fn(), on failure record the error and return default."""
    def run(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as e:  # one bad source must not break the page
            tb = traceback.extract_tb(e.__traceback__)
            where = f" ({Path(tb[-1].filename).name}:{tb[-1].lineno})" if tb else ""
            ERRORS.append(f"{name}: {type(e).__name__}: {e}{where}"[:400])
            return default
    return run


def now_ist() -> datetime:
    return datetime.now(IST)


def fmt(dt: datetime | None) -> str | None:
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M") if dt else None


def read_json(p: Path):
    return json.loads(p.read_text())


def _channels():
    from pipeline import channels
    return channels.load_all()


# --- metrics ---------------------------------------------------------------------------------
def metric_rows(ch) -> list[dict]:
    p = ch.dir / "ops" / "metrics.jsonl"
    if not p.exists():
        return []
    rows = []
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            ERRORS.append(f"metrics: {ch.slug} metrics.jsonl line {i} is not JSON")
    return rows


def flat(row: dict) -> dict:
    yt = row.get("youtube") or {}
    meta = row.get("meta") or {}
    sv = yt.get("shorts_views_90d")
    if sv is None:
        sv = yt.get("shorts_views_public")
    return {"date": row.get("date") or (row.get("at") or "")[:10] or None,
            "subscribers": yt.get("subscribers"),
            "watch_hours_365d": yt.get("watch_hours_365d"),
            "shorts_views_90d": sv,
            "ig_followers": (meta.get("instagram") or {}).get("followers_count"),
            "fb_followers": (meta.get("facebook") or {}).get("followers_count")}


def history(rows: list[dict]) -> list[dict]:
    by_date: dict[str, dict] = {}
    for r in rows:
        f = flat(r)
        if f["date"]:
            by_date[f["date"]] = f  # last row of the date wins
    return [by_date[d] for d in sorted(by_date)]


def pace_7d(hist: list[dict], key: str):
    pts = [(date.fromisoformat(h["date"]), h[key]) for h in hist if h.get(key) is not None]
    if len(pts) < 2:
        return None
    d1, v1 = pts[-1]
    older = [(d, v) for d, v in pts if d <= d1 - timedelta(days=7)]
    if not older:
        return None
    d0, v0 = older[-1]
    return round((v1 - v0) / max((d1 - d0).days, 1), 2)


def channel_entry(ch, targets: dict, days_left: int) -> dict:
    out = {"slug": ch.slug, "name": ch.name, "emoji": ch.emoji, "status": ch.status, "published_long": 0,
           "latest": None, "history": [], "sprint": None}
    out["published_long"] = section(f"published_count {ch.slug}", 0)(ch.published_count)
    rows = section(f"metrics {ch.slug}", [])(metric_rows, ch)
    hist = history(rows)
    out["history"] = hist
    if rows:
        latest = flat(rows[-1])
        latest["yt_source"] = (rows[-1].get("youtube") or {}).get("source")
        out["latest"] = latest
    if ch.status == "live":
        lat = out["latest"] or {}
        sprint = {}
        for k in METRIC_KEYS:
            v, tgt = lat.get(k), targets[k]
            sprint[k] = {"value": v, "target": tgt,
                         "need_per_day": round(max(0, tgt - (v or 0)) / max(days_left, 1), 2),
                         "pace_7d": pace_7d(hist, k)}
        out["sprint"] = sprint
    return out


# --- waiting on Shubham ----------------------------------------------------------------------
CHANNELS_DIR = Path(__file__).resolve().parents[2] / "channels"
VIDEO_EXT, IMAGE_EXT, TEXT_EXT = (".mp4", ".webm", ".mov"), (".jpg", ".jpeg", ".png"), (".md", ".txt", ".json", ".srt")


def _archived(rel: Path) -> bool:
    """rel = <channel>/videos/<id>/<path>: is it listed in that video's ARCHIVED.json `deleted` (so it lives on Drive)?"""
    parts = rel.parts
    if len(parts) < 4 or parts[1] != "videos":
        return False
    try:
        rec = json.loads((CHANNELS_DIR / parts[0] / "videos" / parts[2] / "ARCHIVED.json").read_text())
    except (OSError, ValueError):
        return False
    return "/".join(parts[3:]) in rec.get("deleted", [])


def _preview_url(f):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import preview_proxy
        return preview_proxy.preview_url(f)
    except Exception:
        return None


def media(files) -> list[dict]:
    """Preview links for the dashboard. Videos/images: /media/<path under channels/> (Caddy file_server, Range support).
    Text: /api/file?path=<path under channels/> (tools/dashboard/server.py, text types only)."""
    out = []
    for f in files or []:
        f = Path(f)
        try:
            rel = f.resolve().relative_to(CHANNELS_DIR)
        except ValueError:
            continue
        archived = False
        if not f.exists():
            archived = _archived(rel)   # deleted locally but on Drive: play it from the /mnt/gdrive mount
            if not archived:
                continue
        ext = f.suffix.lower()
        kind = "video" if ext in VIDEO_EXT else "image" if ext in IMAGE_EXT else "text" if ext in TEXT_EXT else None
        if archived and kind != "text":
            out.append({"kind": kind, "label": f.name, "url": "/archive/" + str(rel)})
        elif kind and not archived:
            m = {"kind": kind, "label": f.name, "url": ("/media/" if kind != "text" else "/api/file?path=") + str(rel)}
            if kind == "video" and _preview_url(f):
                m["preview"] = _preview_url(f)   # light playback copy (tools/preview_proxy.py); "url" stays the original
            out.append(m)
    return out


def waiting_gates(chs) -> list[dict]:
    from pipeline import gates
    by_code = {c.code: c for c in chs}
    out = []
    for code in gates.CHANNELS:
        c = by_code.get(code)
        if not c or not c.active:
            continue
        for vid in gates.videos(code):
            try:
                data = gates.load(code, vid)
            except Exception as e:
                ERRORS.append(f"gates: {c.slug}/{vid}: {e}"[:300])
                continue
            if data.get("paused"):
                continue
            for g in gates.GATES:
                rec = data["gates"].get(g) or {}
                if rec.get("status") == "pending":
                    item = {"channel": c.slug, "emoji": c.emoji, "kind": "gate", "text": f"{vid}: {g} gate",
                            "since": (rec.get("at") or None) and str(rec["at"])[:16], "due": None, "late": False,
                            "act": {"type": "gate", "code": code, "video": vid, "gate": g},
                            "media": section(f"gate media {vid}", [])(lambda: media(gates.artifact(code, vid, g))),
                            "mark": section(f"gate mark {vid}", None)(lambda: review_marks.for_gate(
                                gates.vdir(code, vid), g, [Path(x) for x in (gates.artifact(code, vid, g) or [])]))}
                    if g == "topic":
                        try:        # a missing or half-written file must not empty the whole "Waiting on you" list
                            tp = read_json(gates.vdir(code, vid) / "topic-proposals.json") or {}
                        except (OSError, ValueError) as e:
                            ERRORS.append(f"topic options: {c.slug}/{vid}: {type(e).__name__}: {e}"[:300])
                            tp = {}
                        item["options"] = [{"n": i, "title": o.get("title", ""), "angle": o.get("angle", ""),
                                            "why_now": o.get("why_now", ""), "sources": o.get("sources", [])[:4]}
                                           for i, o in enumerate(tp.get("options", []))]
                    out.append(item)
    return out


def _parse_ist(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt.replace(tzinfo=IST) if dt.tzinfo is None else dt.astimezone(IST)


def video_dirs(ch) -> list[Path]:
    from pipeline import gates
    d = ch.videos_dir
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.is_dir() and not gates.is_test(p.name))


def waiting_shorts(chs, now: datetime) -> list[dict]:
    from pipeline import shorts
    import channel_pages as cp
    out = []
    for c in chs:
        if not c.active:
            continue
        for vdir in video_dirs(c):
            try:
                pend = shorts.pending(vdir)
            except Exception as e:
                ERRORS.append(f"shorts: {c.slug}/{vdir.name}: {e}"[:300])
                continue
            for idx, s in pend:
                f = vdir / "shorts" / s["file"]
                since = fmt(datetime.fromtimestamp(f.stat().st_mtime, IST)) if f.exists() else None
                due = _parse_ist(s.get("schedule_ist"))
                label = "radar" if vdir.name == shorts.RADAR else vdir.name
                out.append({"channel": c.slug, "emoji": c.emoji, "kind": "short",
                            "text": f"{label}: Short {s.get('title') or s.get('id')}",
                            "since": since, "due": due.isoformat() if due else None, "late": bool(due and due < now),
                            "act": {"type": "short", "code": c.code, "video": vdir.name, "index": idx},
                            "detail": {"hook": s.get("hook", ""), "description": s.get("description", ""),
                                       "ig_caption": s.get("ig_caption", ""), "schedule_ist": s.get("schedule_ist", ""),
                                       "platforms": s.get("platforms", []), "sources": s.get("sources", [])},
                            "media": media([f]),
                            "variants": cp.variants_of(vdir, s),
                            "mark": review_marks.for_short(vdir, s.get("id"), [f] + ([vdir / "shorts" / s["reel_file"]] if s.get("reel_file") else []))})
    return out


def queue_posts(ch) -> list[dict]:
    p = ch.dir / "social" / "queue.json"
    if not p.exists():
        return []
    return read_json(p).get("posts", []) or []


def posted(q: dict) -> bool:
    res = q.get("result") or {}
    return any(res.get(t) for t in (q.get("targets") or []) or res.keys())


def waiting_posts(chs, now: datetime) -> list[dict]:
    out = []
    for c in chs:
        if not c.active:
            continue
        for q in section(f"queue {c.slug}", [])(queue_posts, c):
            if q.get("approved") or posted(q) or q.get("held"):
                continue
            at = _parse_ist(q.get("publish_at"))
            if not at or at > now + timedelta(hours=72):
                continue
            out.append({"channel": c.slug, "emoji": c.emoji, "kind": "post",
                        "text": f"IG/FB {q.get('kind', 'post')}: {q.get('id', '?')}", "since": None,
                        "due": q.get("publish_at"), "late": at < now,
                        "act": {"type": "post", "slug": c.slug, "post_id": q.get("id")},
                        "detail": {"caption": q.get("caption", ""), "targets": q.get("targets", []), "kind": q.get("kind")},
                        "media": media([c.dir / f for f in q.get("files", [])]),
                        "mark": review_marks.for_post(q, [c.dir / f for f in q.get("files", [])])})
    return out


# --- output ---------------------------------------------------------------------------------
def all_shorts(chs) -> list[tuple[datetime, dict]]:
    from pipeline import shorts
    out = []
    for c in chs:
        if not c.videos_dir.is_dir():
            continue
        for sj in c.videos_dir.glob("*/shorts/shorts.json"):
            vdir = sj.parents[1]
            try:
                items = shorts.load(vdir).get("shorts", [])
            except Exception as e:
                ERRORS.append(f"output: {c.slug}/{vdir.name} shorts.json: {e}"[:300])
                continue
            for s in items:
                at = _parse_ist(s.get("schedule_ist"))
                if at and s.get("status") != "withdrawn":
                    out.append((at, s))
    return out


def output(chs, now: datetime) -> dict:
    today = now.date()
    items = all_shorts(chs)
    days = []
    for off in range(-7, 7):
        d = today + timedelta(days=off)
        future = d > today
        n = 0
        for at, s in items:
            if at.date() != d:
                continue
            if off < 0 and s.get("youtube_id"):
                n += 1
            elif future and s.get("approved"):
                n += 1
            elif off == 0 and (s.get("youtube_id") or s.get("approved")):
                n += 1
        days.append({"date": d.isoformat(), "shorts": n, "future": future})
    lo = today - timedelta(days=6)
    shorts_last7 = sum(1 for at, s in items if lo <= at.date() <= today and s.get("youtube_id"))

    reels = 0
    for c in chs:
        for q in section(f"output queue {c.slug}", [])(queue_posts, c):
            if q.get("kind") != "reel":
                continue
            at = _parse_ist(((q.get("result") or {}).get("instagram") or {}).get("at"))
            if at and now - timedelta(days=7) <= at <= now:
                reels += 1

    long_n = 0
    for c in chs:
        p = c.dir / "calendar.json"
        if not p.exists():
            continue
        try:
            cal = read_json(p)
        except Exception as e:
            ERRORS.append(f"output: {c.slug} calendar.json: {e}"[:300])
            continue
        for r in cal.get("releases", []):
            try:
                d = date.fromisoformat(r["date"])
            except (KeyError, ValueError):
                continue
            if r.get("kind", "long") != "long" or not r.get("video") or not (lo <= d <= today):
                continue
            st = c.videos_dir / r["video"] / "state.json"
            try:
                if st.exists() and read_json(st).get("youtube_id"):
                    long_n += 1
            except ValueError:
                pass
    return {"days": days, "target_per_day": 3, "shorts_last7": shorts_last7, "reels_last7": reels, "long_last7": long_n}


# --- upcoming / pipeline / tasks / radar / top videos -----------------------------------------
def upcoming(now: datetime) -> list[dict]:
    import schedule
    events, _ = schedule.upcoming(now, now + timedelta(days=7), cron=False)
    return [{"at": e["at"].astimezone(IST).strftime("%Y-%m-%d %H:%M" if e["timed"] else "%Y-%m-%d"),
             "timed": bool(e["timed"]), "channel": e["ch"], "kind": e["kind"], "text": e["text"], "status": e["status"]}
            for e in events]


def pipeline_rows(chs) -> list[dict]:
    from pipeline import gates
    by_code = {c.code: c for c in chs}
    out = []
    for code in gates.CHANNELS:
        c = by_code.get(code)
        if not c:
            continue
        for vid in gates.videos(code):
            try:
                data = gates.load(code, vid)
            except Exception as e:
                ERRORS.append(f"pipeline: {c.slug}/{vid}: {e}"[:300])
                continue
            g = {name: (data["gates"].get(name) or {}).get("status", "none") or "none" for name in gates.GATES}
            out.append({"channel": c.slug, "emoji": c.emoji, "video": vid, "paused": bool(data.get("paused")), "gates": g})
    return out


def task_rows() -> list[dict]:
    import ops
    t0, st = ops.now(), ops.load_state()
    out = []
    for t in ops.tasks():
        key, s = f"{t['owner']}/{t['name']}", t["spec"]
        sched = f"every {s['every']}" if "every" in s else f"{s.get('at', '?')} {','.join(s['days']) if 'days' in s else 'daily'}"
        e = st.get(key, {}) or {}
        last = datetime.fromisoformat(e["started"]).astimezone(ops.TZ) if e.get("started") else None
        why = ops.skip_reason(t)
        nxt = None if why else ops.next_slot(s, t0)
        ended = datetime.fromisoformat(e["ended"]) if e.get("ended") else None
        rc = e.get("rc")
        failed = rc not in (None, 0) and ended is not None and t0 - ended <= timedelta(hours=24)
        out.append({"task": key, "schedule": sched, "last": last.strftime("%a %d %H:%M") if last else None, "rc": rc,
                    "next": nxt.strftime("%a %d %H:%M") if nxt else None, "off": why or "", "failed_24h": bool(failed)})
    return out


def radar_rows(chs) -> list[dict]:
    out = []
    for c in chs:
        files = sorted((c.dir / "research").glob("radar-*.json"))
        if not files:
            continue
        loaded = []
        for p in files:
            try:
                loaded.append((p, read_json(p)))
            except Exception as e:
                ERRORS.append(f"radar: {c.slug}/{p.name}: {e}"[:300])
        if not loaded:
            continue
        # newest first by the radar's own date, file name as tie-break (full runs sort before -quick on the same day)
        loaded.sort(key=lambda x: (str(x[1].get("date") or ""), x[0].stat().st_mtime), reverse=True)
        newest = loaded[0][1]
        full = next((d for _, d in loaded if not d.get("quick")), None)
        timely = [{"title": t.get("title"), "source": t.get("source"), "detail": t.get("detail"), "score": t.get("score"),
                   "url": t.get("url")} for t in (newest.get("timely") or [])[:5]]
        outl = [{"multiple": o.get("multiple"), "views": o.get("views"), "channel": o.get("channel"), "title": o.get("title"),
                 "url": o.get("url")} for o in ((full or {}).get("outliers") or [])[:5]]
        out.append({"channel": c.slug, "name": c.name, "date": newest.get("date"), "timely": timely, "outliers": outl})
    return out


def top_videos(chs) -> list[dict]:
    out = []
    for c in chs:
        rows = metric_rows(c)
        if not rows:
            continue
        for v in (rows[-1].get("youtube") or {}).get("videos_28d") or []:
            avp = v.get("avp")
            out.append({"channel": c.slug, "video": v.get("video"), "views": v.get("views"), "minutes": v.get("minutes"),
                        "avp": round(avp, 1) if isinstance(avp, (int, float)) else avp, "subs": v.get("subs")})
    out.sort(key=lambda x: x.get("views") or 0, reverse=True)
    return out[:10]


# --- assemble --------------------------------------------------------------------------------
PLATFORMS = [("youtube", "YouTube"), ("youtube_shorts", "YT Shorts"), ("instagram", "Instagram"), ("facebook", "Facebook")]


def release_plan(chs, now: datetime, days: int = 14) -> dict:
    """Every planned upload in the next `days` days, placed on a lane per channel and platform (the dashboard's
    upload timeline). Sources: tools/schedule.py (week plan, Shorts manifests, IG/FB queues) and the Shorts manifests
    for approved Shorts that have no slot yet."""
    import schedule
    from pipeline import shorts as manifest
    slug_of = {tag: slug for slug, tag in schedule.CHANNELS.items()}
    live = [c for c in chs if c.active]
    lanes = [{"key": f"{c.slug}|{k}", "channel": c.slug, "emoji": c.emoji, "name": c.name, "platform": k, "label": lbl}
             for c in live for k, lbl in PLATFORMS]
    end = now + timedelta(days=days)
    events, _ = schedule.upcoming(now.replace(hour=0, minute=0, second=0, microsecond=0), end, cron=False)
    items = []

    def state(st: str) -> str:
        st = st or ""
        return ("posted" if "posted" in st else "held" if "held" in st else "not_approved" if "not approved" in st
                else "approved" if "approved" in st else "gate" if "gate" in st else "planned" if not st else "not_approved")

    for e in events:
        slug, kind = slug_of.get(e["ch"]), e["kind"]
        if not slug or kind in ("reminder", "gate"):
            continue
        at = e["at"].astimezone(IST)
        base = {"at": at.strftime("%Y-%m-%d %H:%M"), "timed": bool(e["timed"]), "channel": slug, "kind": kind,
                "title": e["text"], "status": state(e["status"]), "note": e["status"] or ""}
        if kind == "long":
            base["status"] = "planned" if "not picked" in e["text"] else base["status"]
            items.append({**base, "lane": f"{slug}|youtube"})
            items.append({**base, "lane": f"{slug}|facebook", "note": (base["note"] + " · FB same day").strip(" ·")})
        elif kind in ("short", "short-slot"):
            items.append({**base, "lane": f"{slug}|youtube_shorts", "kind": "short",
                          "status": "planned" if kind == "short-slot" else base["status"]})
        else:  # IG/FB queue: reel, carousel, post, story, long
            for t in e.get("targets") or ["instagram", "facebook"]:
                st = "posted" if t in (e.get("posted") or []) else base["status"]
                items.append({**base, "lane": f"{slug}|{t}", "status": st})
    unsched = []
    for c in live:
        for sj in sorted(c.videos_dir.glob("*/shorts/shorts.json")):
            ss = [s for s in manifest.load(sj.parents[1]).get("shorts", [])
                  if s.get("approved") and s.get("status") != "withdrawn" and not s.get("schedule_ist") and not s.get("youtube_id")]
            if ss:
                unsched.append({"channel": c.slug, "emoji": c.emoji, "video": sj.parents[1].name, "count": len(ss),
                                "text": f"{len(ss)} approved Short{'s' if len(ss) > 1 else ''} with no upload slot yet"})
    return {"start": now.strftime("%Y-%m-%d"), "days": days, "now": now.strftime("%Y-%m-%d %H:%M"),
            "lanes": lanes, "items": items, "unscheduled": unsched}


def render_block(chs) -> dict:
    import render_data
    return render_data.collect(chs)


def music_block(chs) -> dict:
    import music_page
    return music_page.collect(chs)


def channel_pages(chs, waiting) -> list[dict]:
    import channel_pages as cp
    return cp.collect(chs, waiting, ERRORS)


# --- style samples (tools/style_samples.py) --------------------------------------------------
STYLE_TESTS = [("dark-keynote", "Dark Tech Keynote"), ("data-physical", "Data Physicalization"), ("dataviz", "Data Storytelling"),
               ("glass-product", "Glass Product Render"), ("iso-infographic", "Isometric Infographic (test)"),
               ("swiss-motion", "Swiss Motion Graphics")]
IN_USE = [("Isometric Infographic", "Mark2Market (live)", "mark2market/videos/ai-startups/final_iso.mp4"),
          ("Inked Campaign Map", "Fallen Crowns (live)", "fallen-crowns/videos/mongol-test/final.mp4")]


def style_samples() -> dict:
    import style_samples as ss
    cand = []
    for r in ss.catalog():
        m = media([r["video"], r["poster"]])
        cand.append({"slug": r["slug"], "name": r["name"], "fit": r["fit"], "why": r["why"],
                     "state": r["status"].get("state", "not queued"), "ended": r["status"].get("ended"), "media": m,
                     "act": {"type": "style", "slug": r["slug"]}})
    tests = []
    for slug, name in STYLE_TESTS:
        d = CHANNELS_DIR / "mark2market" / "style-tests" / slug
        m = media([d / "final.mp4", d / "poster.jpg"])
        if m:
            tests.append({"slug": slug, "name": name, "fit": "Mark2Market style test", "why": "", "state": "ready", "media": m})
    use = []
    for name, fit, rel in IN_USE:
        m = media([CHANNELS_DIR / rel])
        if m:
            use.append({"slug": rel, "name": name, "fit": fit, "why": "", "state": "ready", "media": m})
    return {"candidates": cand, "tests": tests, "in_use": use}


_BUILD = threading.RLock()     # the API server builds from several request threads; ERRORS is shared


def collect() -> dict:
    with _BUILD:
        return _collect()


def _collect() -> dict:
    ERRORS.clear()
    now = now_ist()
    deadline, targets = date(2027, 1, 31), {"subscribers": 1000, "watch_hours_365d": 4000, "shorts_views_90d": 10_000_000}
    try:
        from research import metrics as _m
        deadline, targets = _m.YPP_DEADLINE, dict(_m.TARGETS)
    except Exception as e:
        ERRORS.append(f"targets: using built-in defaults ({type(e).__name__}: {e})"[:300])
    days_left = (deadline - now.date()).days
    data = {
        "built": now.strftime("%Y-%m-%d %H:%M IST"), "deadline": deadline.isoformat(), "days_left": days_left,
        "targets": targets, "disk_free_gb": None, "errors": ERRORS,
        "sources": {"release_plan": "docs/week-plan.md, videos/*/shorts/shorts.json, social/queue.json", "metrics": "channels/<slug>/ops/metrics.jsonl", "gates": "channels/<slug>/videos/*/gates",
                    "shorts": "videos/*/shorts/shorts.json", "queue": "social/queue.json", "tasks": "logs/ops/state.json",
                    "radar": "research/radar-*.json",
                    "design": "channels/<slug>/brand/design.json (pipeline/design.py)",
                    "styles": "channels/_samples/styles/*/status.json (tools/style_samples.py)",
                    "music": "assets/music/catalog.json + sources.yaml (pipeline/music.py)"},
        "channels": [], "waiting": [], "output": None, "upcoming": [], "pipeline": [], "tasks": [], "radar": [],
        "top_videos": [],
    }
    data["disk_free_gb"] = section("disk", None)(lambda: round(shutil.disk_usage(ROOT).free / 1e9, 1))
    chs = section("channels", [])(_channels)
    data["channels"] = [section(f"channel {c.slug}", None)(channel_entry, c, targets, days_left) for c in chs]
    data["channels"] = [c for c in data["channels"] if c]
    data["waiting"] = (section("waiting gates", [])(waiting_gates, chs) + section("waiting shorts", [])(waiting_shorts, chs, now)
                       + section("waiting posts", [])(waiting_posts, chs, now))
    data["output"] = section("output", None)(output, chs, now)
    data["upcoming"] = section("upcoming", [])(upcoming, now)
    data["pipeline"] = section("pipeline", [])(pipeline_rows, chs)
    data["tasks"] = section("tasks", [])(task_rows)
    data["radar"] = section("radar", [])(radar_rows, chs)
    data["top_videos"] = section("top_videos", [])(top_videos, chs)
    data["render"] = section("render", None)(render_block, chs)
    data["release_plan"] = section("release plan", None)(release_plan, chs, now)
    data["channel_pages"] = section("channel pages", [])(channel_pages, chs, data["waiting"])
    data["styles"] = section("style samples", None)(style_samples)
    data["music"] = section("music", None)(music_block, chs)
    data["errors"] = list(ERRORS)
    return data


def render(data: dict) -> str:
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    try:
        tpl = TEMPLATE.read_text() if TEMPLATE.exists() else ""
    except OSError:
        tpl = ""
    if tpl and PLACEHOLDER in tpl:
        return tpl.replace(PLACEHOLDER, blob, 1)
    if tpl:
        data["errors"].append(f"template: {PLACEHOLDER} not found in template.html; fallback page used")
        blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'><title>Ops dashboard</title></head><body>"
            "<h1>Ops dashboard (fallback)</h1><p>tools/dashboard/template.html is missing; raw data below.</p>"
            f"<pre>{html.escape(json.dumps(data, ensure_ascii=False, indent=2))}</pre>"
            f"<script>window.DATA = {blob};</script></body></html>")


def write(page: str) -> Path:
    SITE.mkdir(parents=True, exist_ok=True)
    out = SITE / "index.html"
    tmp = SITE / f".index.html.{os.getpid()}.{threading.get_ident()}.tmp"
    tmp.write_text(page)
    os.replace(tmp, out)
    return out


def main(argv: list[str]) -> int:
    data = collect()
    if "--json" in argv:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    out = write(render(data))
    print(f"wrote {out.relative_to(ROOT)} ({len(data['errors'])} errors)")
    for e in data["errors"]:
        print(f"  ! {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

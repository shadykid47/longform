"""The dashboard's Channels page (`channel_pages` block): per live channel, every video in the pipeline with its gates,
stage, recent log and preview files, every Short with its state, and the channel design (pipeline/design.py).
Used by tools/dashboard/build.py. Read-only: actions go through tools/dashboard/server.py.

Preview files are served by Caddy (/media/<path under channels/>, video and images) and server.py (/api/file, text).
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANNELS_DIR = ROOT / "channels"
VIDEO_EXT, IMAGE_EXT, TEXT_EXT = (".mp4", ".webm", ".mov"), (".jpg", ".jpeg", ".png"), (".md", ".txt", ".json", ".srt")
DOCS = ("STATUS.md", "review-notes.md", "topic-proposals.json", "outline.json", "narration.txt", "factcheck.md",
        "package.json", "upload.md", "upload_kit.md", "visual-plan.md", "photo-credits.md", "captions.srt")
CHAPTER = re.compile(r"^ch\d\d\.mp4$")


def _f(p: Path, label: str | None = None) -> dict | None:
    try:
        rel = p.resolve().relative_to(CHANNELS_DIR)
        st = p.stat()
    except (ValueError, OSError):
        return None
    ext = p.suffix.lower()
    kind = "video" if ext in VIDEO_EXT else "image" if ext in IMAGE_EXT else "text" if ext in TEXT_EXT else None
    if not kind or p.name.startswith("."):
        return None
    out = {"kind": kind, "label": label or p.name, "url": ("/api/file?path=" if kind == "text" else "/media/") + str(rel),
           "mb": round(st.st_size / 1e6, 1), "at": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
           "t": int(st.st_mtime)}
    if kind == "video":
        try:
            sys.path.insert(0, str(ROOT / "tools"))
            import preview_proxy
            pu = preview_proxy.preview_url(p)
        except Exception:
            pu = None
        if pu:
            out["preview"] = pu   # light playback copy (tools/preview_proxy.py)
    return out


def _newest(items: list) -> list:
    items = [x for x in items if x]
    return sorted(items, key=lambda x: -x["t"])


def video_files(d: Path) -> dict:
    """Groups of preview files in one video folder (Shorts are listed separately)."""
    cuts, previews, chapters, images, docs = [], [], [], [], []
    for p in d.iterdir() if d.is_dir() else []:
        if p.is_file():
            ext = p.suffix.lower()
            if ext in VIDEO_EXT:
                (cuts if p.stem.startswith("final") else previews).append(_f(p))
            elif ext in IMAGE_EXT:
                images.append(_f(p))
            elif p.name in DOCS:
                docs.append(_f(p))
    for sub in ("iso", "render", "review", "dossier", "preview", "previews"):
        sd = d / sub
        if not sd.is_dir():
            continue
        for p in sd.iterdir():
            if not p.is_file() or p.name.startswith("."):
                continue
            ext = p.suffix.lower()
            if ext in VIDEO_EXT:
                if CHAPTER.match(p.name):
                    chapters.append(_f(p, f"{sub}/{p.name}"))
                elif "prelimit" not in p.name and not p.name.startswith(("raw_", "picture")):
                    previews.append(_f(p, f"{sub}/{p.name}"))
            elif ext in IMAGE_EXT:
                images.append(_f(p, f"{sub}/{p.name}"))
    for p in sorted((d / "carousel").glob("*.jpg"))[:12] if (d / "carousel").is_dir() else []:
        images.append(_f(p, f"carousel/{p.name}"))
    for p in sorted((d / "script").glob("ch??.md")) if (d / "script").is_dir() else []:
        docs.append(_f(p, f"script/{p.name}"))
    out = {"cuts": _newest(cuts), "previews": _newest(previews), "chapters": sorted([x for x in chapters if x], key=lambda x: x["label"]),
           "images": _newest(images)[:40], "docs": [x for x in docs if x]}
    return out


def _log_tail(data: dict, d: Path, n: int = 6) -> list[str]:
    log = data.get("log")
    if isinstance(log, list) and log:
        return [str(x)[:240] for x in log[-n:]]
    st = d / "STATUS.md"
    if st.exists():
        lines = [ln for ln in st.read_text(errors="ignore").splitlines() if ln.strip()]
        return [ln[:240] for ln in lines[-n:]]
    return []


def sync_of(vid: str) -> dict | None:
    """Sync QA summary (tools/qa_sync/run.sh -> reports/sync-qa/<vid>/report.json): key terms on screen when spoken,
    hand-designed and generic runtime."""
    f = ROOT / "reports" / "sync-qa" / vid / "report.json"
    if not f.exists():
        return None
    try:
        r = json.loads(f.read_text())
    except Exception:
        return None
    terms = [t for ch in r.values() for t in ch.get("terms", [])]
    dur = sum(ch.get("dur", 0) for ch in r.values()) or 1
    pct = lambda a, b: round(100 * a / b) if b else None
    return {"terms": pct(sum(t["shown"] for t in terms), len(terms)),
            "designed": pct(sum(ch.get("designed_s", 0) for ch in r.values()), dur),
            "generic": pct(sum(ch.get("generic_s", 0) for ch in r.values()), dur),
            "at": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            "chapters": {k: {"terms": pct(sum(t["shown"] for t in ch.get("terms", [])), len(ch.get("terms", []))),
                             "generic": pct(ch.get("generic_s", 0), ch.get("dur") or 1)} for k, ch in r.items()}}


def _short_state(s: dict, rendered: bool) -> str:
    if s.get("status") == "withdrawn":
        return "withdrawn"
    if s.get("youtube_id"):
        return "uploaded"
    if s.get("approved"):
        return "scheduled" if s.get("schedule_ist") or s.get("social_ist") else "approved"
    if not rendered:
        return "not_rendered"
    if s.get("changes_requested"):
        return "changes"
    return "pending"


def variants_of(vdir: Path, s: dict) -> list[dict]:
    """The looks a Short was made in (pipeline/short_variants.py), for the side-by-side review: poster, light copy, Reel cut."""
    out = []
    base = vdir / "shorts" / "variants"
    for v in s.get("variants") or []:
        f = _f(base / v.get("file", "-"), "YouTube cut") if (base / v.get("file", "-")).exists() else None
        if not f:
            continue
        rf = _f(base / v["reel_file"], "Reel cut") if v.get("reel_file") and (base / v["reel_file"]).exists() else None
        pf = _f(base / v["poster"]) if v.get("poster") and (base / v["poster"]).exists() else None
        out.append({"look": v.get("look"), "label": v.get("label") or v.get("look"), "why": v.get("why") or "", "original": bool(v.get("original")),
                    "chosen": (s.get("chosen") or "") == v.get("look"), "media": [f] + ([rf] if rf else []), "poster": pf["url"] if pf else "",
                    "built": v.get("built") or ""})
    return out


def shorts_of(c) -> list[dict]:
    from pipeline import review_marks, shorts
    out = []
    if not c.videos_dir.is_dir():
        return out
    try:   # Reel entries of the social queue, for what has been posted to Instagram/Facebook
        posts = {p.get("id"): p for p in json.loads((c.dir / "social" / "queue.json").read_text()).get("posts", [])}
    except (OSError, ValueError):
        posts = {}
    for vdir in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()):
        from pipeline import gates
        if gates.is_test(vdir.name):
            continue
        try:
            items = shorts.load(vdir).get("shorts", [])
        except Exception:
            continue
        for i, s in enumerate(items):
            f = vdir / "shorts" / s["file"]
            media = [m for m in [_f(f, "YouTube cut")] if m and f.exists()]
            rf = s.get("reel_file")
            if rf and (vdir / "shorts" / rf).exists():
                media.append(_f(vdir / "shorts" / rf, "Reel cut"))
            state = _short_state(s, f.exists())
            mark = None
            if state in ("pending", "changes"):   # the owner's change request and whether it was rebuilt since (pipeline/review_marks.py)
                mark = review_marks.for_short(vdir, s.get("id"), [f] + ([vdir / "shorts" / rf] if rf else []))
                state = mark["state"] if mark else "pending"   # changes | updated | pending
            out.append({
                "mark": mark,
                "video": vdir.name, "index": i, "id": s.get("id"), "title": s.get("title") or s.get("id"),
                "lane": s.get("lane"), "state": state, "schedule_ist": s.get("schedule_ist") or "",
                "youtube_id": s.get("youtube_id") or "", "at": media[0]["at"] if media else None,
                "t": media[0]["t"] if media else 0,
                "text": f"{'Radar' if vdir.name == shorts.RADAR else vdir.name}: Short {s.get('title') or s.get('id')}",
                "detail": {"hook": s.get("hook", ""), "description": s.get("description", ""), "ig_caption": s.get("ig_caption", ""),
                           "schedule_ist": s.get("schedule_ist", ""), "platforms": s.get("platforms", []),
                           "sources": s.get("sources", []), "approved_via": s.get("approved_via", "")},
                "act": {"type": "short", "code": c.code, "video": vdir.name, "index": i}
                if state in ("pending", "changes", "updated") else None,
                # reject (deletes it): any Short not on YouTube
                "manage": {"type": "short", "code": c.code, "video": vdir.name, "index": i}
                if not s.get("youtube_id") and not s.get("deleted") else None,
                # where and when it goes out (pipeline/short_schedule.py); the Schedule sheet edits it
                "plan": {"platforms": s.get("platforms", []), "youtube_public": s.get("schedule_ist", ""),
                         "youtube_upload": s.get("upload_ist", ""), "public_now": bool(s.get("public_now")),
                         "social_at": s.get("social_ist", ""), "youtube_id": s.get("youtube_id") or "",
                         "posted": sorted(t for t, r in ((posts.get(f"{vdir.name}-reel-{s.get('id')}") or {}).get("result") or {}).items() if r)},
                "sched_act": {"type": "short", "code": c.code, "video": vdir.name, "index": i}
                if s.get("approved") and s.get("status") != "withdrawn" and f.exists() else None,
                "deleted": bool(s.get("deleted")),
                "variants": variants_of(vdir, s) if not s.get("approved") else [],
                "media": media})
    out.sort(key=lambda x: (x["schedule_ist"] or "9999", -x["t"]), reverse=False)
    return out


def _json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def direction_of(d: Path) -> dict | None:
    """The direction pack of one video (tools/direction.py): what the direction gate reviews."""
    o = d / "direction"
    if not o.is_dir():
        return None
    pack = _json(o / "pack.json")
    stills = []
    for s in (pack or {}).get("stills") or []:
        f = _f(o / s["file"])
        if f:
            stills.append({**f, "group": s.get("group"), "label": s.get("label") or "", "sec": s.get("t")})
    brief = _json(o / "brief.json")
    for t in (brief or {}).get("titles") or []:          # thumbnail concept images, paths relative to the video folder
        f = _f(d / str(t.get("thumb_image"))) if isinstance(t, dict) and t.get("thumb_image") else None
        if f:
            t["thumb_url"] = f["url"]
    return {"ready": pack is not None, "pack": pack, "brief": brief, "lint": _json(o / "lint.json"),
            "decision": _json(o / "decision.json"), "stills": stills,
            "sheet": _f(o / "sheet.jpg"), "hook": _f(o / "hook.mp4"), "thumbs": _f(o / "thumbs.jpg")}


BIBLE_PAGES = [("channel.md", "The channel"), ("long-story.md", "Long videos: story"), ("long-hooks.md", "Long videos: the hook"),
               ("narration.md", "Narration"), ("direction.md", "Direction"), ("animation.md", "Animation and sound"),
               ("shorts.md", "Shorts"), ("packaging.md", "Titles and thumbnails"), ("scorecard.md", "Scorecard"),
               ("rules.yaml", "The numbers"), ("learnings.md", "What we learned"), ("benchmarks.md", "Benchmark study"),
               ("owner-checklist.md", "Owner checklist")]


def _inserts(c) -> dict:
    """The channel's insert palette (pipeline/inserts.py), for the Settings form and the direction review."""
    try:
        from pipeline import inserts, recipe
        S = inserts.settings_of(c.dir)
        return {"enabled": bool(S["enabled"]), "styles": S["styles"], "max_per_film": S["max_per_film"], "seconds": S["seconds"],
                "can_insert": bool(recipe.get(c.slug).can_insert)}
    except Exception:
        return {"enabled": False, "styles": {}}


def bible_of(c) -> dict:
    """The channel's creative bible (channels/<slug>/bible): the Playbook tab. Text is fetched by the page on demand."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import direction
    b = c.dir / "bible"
    pages = []
    for name, title in BIBLE_PAGES:
        p = b / name
        if p.is_file():
            pages.append({"file": name, "title": title, "url": "/api/file?path=" + str(p.resolve().relative_to(CHANNELS_DIR)),
                          "at": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
    try:
        card = (direction.rules(c.slug) if (b / "rules.yaml").exists() else {}).get("scorecard") or []
    except (SystemExit, Exception):
        card = []
    try:
        from pipeline import recipe
        can = bool(recipe.get(c.slug).can_direct)
    except Exception:
        can = False
    try:
        changes = direction.bible_changes(c.slug)
    except Exception as e:
        changes = {"mode": "none", "changes": [], "note": f"changes unavailable: {type(e).__name__}"}
    return {**direction.bible_status(c.slug), "changes": changes, "pages": pages, "scorecard": card, "act": {"type": "channel", "code": c.code, "slug": c.slug},
            "fields": direction.rule_fields(c.slug),          # the simple settings of rules.yaml, as a form
            "editable": [p for p in direction.PAGES],            # pages the dashboard may write (action bible_save)
            "can_start": direction.TEMPLATE.is_dir(),            # a template exists to start missing pages from
            "can_direct": can,                                   # the renderer can draw a direction pack (gate switch works)
            "inserts": _inserts(c)}                              # the palette of looks a scene or a Short may be drawn in


def videos_of(c, waiting_by_key: dict) -> list[dict]:
    from pipeline import gates
    import render_data
    labels = dict(render_data.COLUMNS)
    out = []
    if c.code not in gates.CHANNELS:
        return out
    for vid in gates.videos(c.code):
        d = gates.vdir(c.code, vid)
        try:
            data = gates.load(c.code, vid)
            col = render_data._column(c.code, vid, gates)
        except Exception as e:
            out.append({"video": vid, "title": vid, "error": str(e)[:200]})
            continue
        g = {name: (data["gates"].get(name) or {}) for name in gates.GATES}
        mark = None
        ng = gates.next_gate(c.code, vid)
        if ng in g and g[ng].get("status") in ("pending", "changes"):   # the owner's change request on the open gate
            from pipeline import review_marks
            try:
                mark = review_marks.for_gate(d, ng, [Path(x) for x in (gates.artifact(c.code, vid, ng) or [])])
            except Exception:
                mark = None
            if g[ng].get("status") == "changes" and not mark:
                mark = {"state": "changes", "at": str(g[ng].get("at") or "")[:16], "note": ""}
        out.append({
            "mark": mark,
            "video": vid, "title": data.get("topic") or data.get("topic_hint") or vid, "paused": bool(data.get("paused")),
            "gates": {k: {"status": v.get("status", "none") or "none", "at": v.get("at"), "via": v.get("via")} for k, v in g.items()},
            "next_gate": gates.next_gate(c.code, vid), "stage": col, "stage_label": labels.get(col, col),
            "done": data.get("done") if isinstance(data.get("done"), list) else [],
            "youtube_id": data.get("youtube_id") or "", "log": _log_tail(data, d),
            "updated": datetime.fromtimestamp(max((p.stat().st_mtime for p in d.iterdir()), default=d.stat().st_mtime)).strftime("%Y-%m-%d %H:%M"),
            "files": video_files(d),
            "direction": direction_of(d) if "direction" in gates.order(c.code) else None,
            "sync": sync_of(vid),
            "waiting": waiting_by_key.get((c.slug, vid)),
            "act": {"type": "video", "code": c.code, "video": vid},
        })
    # radar renders (radar-YYMMDD-*): no gates, the Shorts carry the approval
    for d in sorted(c.videos_dir.glob("radar-*")) if c.videos_dir.is_dir() else []:
        if d.is_dir():
            out.append({"video": d.name, "title": d.name, "radar": True, "files": video_files(d), "log": [],
                        "updated": datetime.fromtimestamp(d.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
    out.sort(key=lambda v: v.get("updated") or "", reverse=True)
    return out


def design_of(c) -> dict:
    from pipeline import design
    e = design.effective(c.slug)
    if not e:
        return {}
    e["brand"] = [x for x in (_f(CHANNELS_DIR / b) for b in e.get("brand", [])) if x]
    # voice samples (tools/voice_samples.py): voice -> /media url, rendered at speed 1.0 with this channel's pause
    vdir = CHANNELS_DIR / "_samples" / "voices" / c.slug
    e["voice_samples"] = {f.stem: f"/api/voice?slug={c.slug}&voice={f.stem}&v={int(f.stat().st_mtime)}"
                          for f in sorted(vdir.glob("*.mp3")) if not f.name.endswith(".part.mp3")} if vdir.is_dir() else {}
    return e


def collect(chs, waiting: list[dict], errors: list[str]) -> list[dict]:
    wk = {}
    for w in waiting:
        a = w.get("act") or {}
        if a.get("type") == "gate":
            wk[(w["channel"], a.get("video"))] = w
    out = []
    for c in chs:
        entry = {"slug": c.slug, "name": c.name, "code": c.code, "status": c.status, "active": c.active,
                 "videos": [], "shorts": [], "design": {}}
        if not c.active:      # not producing yet: the page is there to set the channel up (its playbook)
            try:
                entry["bible"] = bible_of(c)
                entry["gate_order"] = ["topic", "script", "draft", "final"]
                entry["recipe"] = {"ready": False, "rerender_chapters": False, "rerender_help": ""}
            except Exception as e:
                errors.append(f"channel page {c.slug} bible: {type(e).__name__}: {e}"[:300])
            out.append(entry)
            continue
        try:        # what the page needs to know about the channel's recipe (channels/<slug>/recipe.py)
            from pipeline import recipe
            r = recipe.get(c.slug)
            entry["recipe"] = {"ready": r.has_recipe, "rerender_chapters": r.rerender_chapters, "rerender_help": r.rerender_help}
        except Exception as e:
            errors.append(f"recipe {c.slug}: {type(e).__name__}: {e}"[:300])
            entry["recipe"] = {"ready": False, "rerender_chapters": False, "rerender_help": ""}
        try:
            from pipeline import gates
            entry["gate_order"] = gates.order(c.code) if c.code in gates.CHANNELS else []
        except Exception:
            entry["gate_order"] = ["topic", "script", "draft", "final"]
        for key, fn in (("videos", lambda: videos_of(c, wk)), ("shorts", lambda: shorts_of(c)), ("design", lambda: design_of(c)),
                        ("bible", lambda: bible_of(c))):
            try:
                entry[key] = fn()
            except Exception as e:
                errors.append(f"channel page {c.slug} {key}: {type(e).__name__}: {e}"[:300])
        out.append(entry)
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).parent))
    from pipeline import channels
    errs: list[str] = []
    print(json.dumps(collect(channels.load_all(), [], errs), indent=1, ensure_ascii=False)[:6000])
    print(errs)

#!/usr/bin/env python3
"""Distribution plan for one long video: every derivative on every platform, and the queue entries that post them.

  .venv/bin/python tools/distribution.py <channel slug> <video id> [--release "YYYY-MM-DD HH:MM"] [--write]

One master render feeds:
  YouTube long (Studio or API upload, release slot) · Facebook long (same day, queue kind `long`) · YouTube Shorts
  (shorts/shorts.json) · IG + FB Reels (queue kind `reel`, an hour after each Short) · carousel (queue kind `carousel`,
  2 days after release, if carousel/ exists) · the Studio checklist (end screen, Test & Compare thumbnails, pinned
  comment, related video on every Short).

Release slot: --release, else package.json publish_at, else the video's date in calendar.json at 22:30 IST (12:00 ET).
--write saves videos/<id>/distribution.json and adds missing entries to social/queue.json. Entries are added with
approved=false and never changed once they exist: posting still waits for Shubham's approval of each one.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import shorts as manifest  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
FOOTER = "Narration and some visuals are AI-generated."


def release_slot(chan: Path, vid: str, pk: dict, given: str | None) -> datetime | None:
    if given or pk.get("publish_at"):
        return datetime.fromisoformat(given or pk["publish_at"]).replace(tzinfo=IST)
    cal = chan / "calendar.json"
    if cal.exists():
        for r in json.loads(cal.read_text()).get("releases", []):
            if r.get("video") == vid:
                return datetime.fromisoformat(f"{r['date']} {r.get('time', '22:30')}").replace(tzinfo=IST)
    return None


def plan(slug: str, vid: str, release: str | None) -> dict:
    from pipeline.core import finished_cut
    chan = ROOT / "channels" / slug
    vdir = chan / "videos" / vid
    if not vdir.is_dir():
        sys.exit(f"no video folder {vdir}")
    pk = json.loads((vdir / "package.json").read_text()) if (vdir / "package.json").exists() else {}
    state = json.loads((vdir / "state.json").read_text()) if (vdir / "state.json").exists() else {}
    sys.path.insert(0, str(ROOT / "tools"))
    import archive
    archive.ensure_final(slug, vid)   # no-op unless the video was archived to Drive
    cut = finished_cut(vdir) or vdir / "final.mp4"
    at = release_slot(chan, vid, pk, release)
    yt_url = f"https://youtu.be/{state['youtube_id']}" if state.get("youtube_id") else ""
    title = pk.get("title") or (pk.get("titles") or [vid])[0]
    hook = (pk.get("description") or "").split("\n")[0]
    sm = manifest.load(vdir)

    items = {"youtube_long": {"file": str(cut.relative_to(chan)), "release_ist": f"{at:%Y-%m-%d %H:%M}" if at else "",
                              "title": title, "status": "uploaded" if yt_url else "pending", "url": yt_url},
             "shorts": [{"id": s["id"], "title": s.get("title"), "schedule_ist": s.get("schedule_ist", ""),
                         "approved": bool(s.get("approved")), "platforms": s.get("platforms")}
                        for s in sm["shorts"] if s.get("status") != "withdrawn"]}
    queue = []
    if at:
        queue.append({"id": f"{vid}-fb-long", "video": vid, "kind": "long", "title": title[:255],
                      "files": [str(cut.relative_to(chan))], "targets": ["facebook"],
                      "caption": f"{title}\n\n{hook}\n\n{FOOTER}", "fb_link": yt_url,
                      "publish_at": at.isoformat(), "approved": False})
    for s in sm["shorts"]:
        if s.get("status") == "withdrawn" or not s.get("schedule_ist"):
            continue
        targets = [t for t in ("instagram", "facebook") if t in s.get("platforms", [])]
        f = vdir / "shorts" / (s.get("reel_file") or s["file"])
        if not targets or not f.exists():
            continue
        when = datetime.fromisoformat(s["schedule_ist"]).replace(tzinfo=IST) + timedelta(hours=1)
        cap = s.get("ig_caption") or f"{s.get('title', '')}\n\nFull documentary on YouTube: link in bio."
        if FOOTER not in cap:
            cap += f"\n\n{FOOTER}"
        queue.append({"id": f"{vid}-reel-{s['id']}", "video": vid, "kind": "reel", "files": [str(f.relative_to(chan))],
                      "targets": targets, "caption": cap, "fb_link": yt_url, "publish_at": when.isoformat(),
                      "approved": False})
    slides = sorted((vdir / "carousel").glob("[0-9][0-9].jpg"))
    if at and len(slides) >= 2:
        queue.append({"id": f"{vid}-carousel", "video": vid, "kind": "carousel",
                      "files": [str(f.relative_to(chan)) for f in slides[:10]], "targets": ["instagram", "facebook"],
                      "caption": f"{title}: the numbers.\n\nFull documentary on YouTube (link in bio).\n\n{FOOTER}",
                      "fb_link": yt_url, "publish_at": (at + timedelta(days=2)).isoformat(), "approved": False})
    checklist = ["End screen: subscribe + best-fitting long video (Studio)",
                 f"Test & Compare: 3 thumbnails {pk.get('thumbnail_variants') or '(add thumbnail_variants to package.json)'}",
                 f"Pin comment: {pk.get('pinned_comment') or '(add pinned_comment to package.json)'}",
                 f"Playlist: {pk.get('playlist') or '(none set)'}",
                 "Every Short of this video: set Related video to the long video (Studio)"]
    return {"video": vid, "channel": slug, "generated": f"{datetime.now(IST):%Y-%m-%d %H:%M}", **items,
            "queue": queue, "studio_checklist": checklist}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("vid")
    ap.add_argument("--release")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d = plan(a.slug, a.vid, a.release)
    if not a.write:
        print(json.dumps(d, indent=1, ensure_ascii=False))
        return
    chan = ROOT / "channels" / a.slug
    (chan / "videos" / a.vid / "distribution.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    import fcntl
    qp = chan / "social" / "queue.json"
    qp.parent.mkdir(exist_ok=True)
    lk = open(chan / "social" / ".publish.lock", "w")
    fcntl.flock(lk, fcntl.LOCK_EX)  # same lock as tools/social/publish.py, so a posting run never loses these entries
    q = json.loads(qp.read_text()) if qp.exists() else {"posts": []}
    have = {p["id"] for p in q["posts"]}
    new = [p for p in d["queue"] if p["id"] not in have]
    q["posts"] += new
    tmp = qp.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, indent=2, ensure_ascii=False))
    tmp.replace(qp)
    print(f"distribution.json written; {len(new)} new queue entr{'y' if len(new) == 1 else 'ies'} (all unapproved): "
          + ", ".join(p["id"] for p in new))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Upload approved, slotted Shorts to YouTube as private with a scheduled publish time (publishAt = schedule_ist).

Runs as the ops task `shorts-upload` (every 15 min, per live channel). A Short is uploaded when:
- `approved` is true in its videos/<id>/shorts/shorts.json entry (Shubham approved it in Telegram or on the dashboard),
- it is not `withdrawn` and has no `youtube_id` yet,
- its `schedule_ist` slot is between 20 minutes and 24 hours away, or, when the owner set the schedule on the dashboard
  (`upload_ist`, pipeline/short_schedule.py), its upload time has come; a public time under 20 minutes away (or "now")
  is uploaded public at once,
- a Short cut from a long video has that video's link (state.json youtube_id or the manifest's related_video), which is
  added to the description. Without it the Short waits; Shubham gets one Telegram line if its slot is under 3 h away.
Radar Shorts (videos/_radar) need no long-video link. Otherwise nothing is uploaded public directly: YouTube publishes at the slot.

  python tools/shorts_upload.py <slug> [--dry-run]
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import channels, short_schedule, shorts as manifest  # noqa: E402
from pipeline.core import CONFIG  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
AHEAD_MIN, AHEAD_MAX, WARN = timedelta(minutes=20), timedelta(hours=24), timedelta(hours=3)


def long_link(vdir: Path, data: dict) -> str | None:
    if vdir.name == manifest.RADAR:
        return None
    rv = (data.get("related_video") or "").strip()
    if rv:
        return rv
    try:
        yid = json.loads((vdir / "state.json").read_text()).get("youtube_id")
    except (OSError, ValueError):
        yid = None
    return f"https://youtu.be/{yid}" if yid else None


def with_link(desc: str, link: str | None) -> str:
    if not link or link in desc:
        return desc
    parts = desc.rsplit("\n\n", 1)  # keep the hashtag line last
    line = f"Full documentary: {link}"
    if len(parts) == 2 and parts[1].lstrip().startswith("#"):
        return f"{parts[0]}\n\n{line}\n\n{parts[1]}"
    return f"{desc}\n\n{line}"


def due(slug: str) -> list[tuple[Path, int, dict, datetime]]:
    c = channels.get(slug)
    now, out = datetime.now(IST), []
    for sj in sorted(c.videos_dir.glob("*/shorts/shorts.json")):
        vdir = sj.parents[1]
        for i, s in enumerate(manifest.load(vdir).get("shorts", [])):
            if not s.get("approved") or s.get("status") == "withdrawn" or s.get("youtube_id") or not s.get("schedule_ist"):
                continue
            if "youtube" not in s.get("platforms", ["youtube"]):
                continue
            try:
                at = datetime.fromisoformat(s["schedule_ist"]).replace(tzinfo=IST)
            except ValueError:
                continue
            if s.get("upload_ist"):          # set on the dashboard (pipeline/short_schedule.py): upload time is the owner's
                if short_schedule.due_youtube(s, now)[0]:
                    out.append((vdir, i, s, at))
            elif AHEAD_MIN <= at - now <= AHEAD_MAX:
                out.append((vdir, i, s, at))
    return out


def notify(msg: str):
    try:
        import ops
        ops.notify(msg)
    except Exception:
        pass


def main(argv: list[str]) -> int:
    slug, dry = argv[0], "--dry-run" in argv
    todo = due(slug)
    if not todo:
        print("nothing due")
        return 0
    yt = None
    for vdir, i, s, at in todo:
        data = manifest.load(vdir)
        link = long_link(vdir, data)
        if vdir.name != manifest.RADAR and not link:
            msg = f"{vdir.name}/{s['id']}: waiting for the long video's YouTube link (slot {s['schedule_ist']} IST)"
            print(msg)
            if at - datetime.now(IST) < WARN and not s.get("warned_no_link"):
                data["shorts"][i]["warned_no_link"] = True
                manifest.save(vdir, data)
                notify(f"⚠️ Short {s['id']} slots at {s['schedule_ist']} IST but {vdir.name} isn't on YouTube yet, so it "
                       f"isn't uploaded. https://dash.216-48-183-238.sslip.io")
            continue
        f = vdir / "shorts" / s["file"]
        import archive
        archive.ensure_local(slug, vdir.name, [f"shorts/{s['file']}"])   # no-op unless archived to Drive
        if not f.exists():
            print(f"{s['id']}: missing {f}")
            continue
        public = s.get("upload_ist") and short_schedule.due_youtube(s, datetime.now(IST))[1]
        status = ({"privacyStatus": "public"} if public else
                  {"privacyStatus": "private", "publishAt": at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        body = {"snippet": {"title": s["title"][:100], "description": with_link(s.get("description", ""), link)[:5000],
                            "tags": s.get("tags", []), "categoryId": str(CONFIG["youtube"]["category_id"])},
                "status": {**status, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
        if dry:
            print(f"would upload {f.name} for {s['schedule_ist']} IST: {body['snippet']['title']}")
            continue
        if yt is None:
            from google.oauth2.credentials import Credentials
            from pipeline import channels as _registry
            tok = ROOT / _registry.get(slug).youtube_token      # channel.yaml ops.youtube_token
            creds = Credentials.from_authorized_user_file(str(tok)) if tok.exists() else None
            if not creds or not (creds.valid or creds.refresh_token):
                # _youtube() would start an interactive sign-in and hang this scheduled run
                notify(f"⚠️ Shorts upload for {slug} needs a YouTube sign-in ({tok.name}); docs/server.md step 4.")
                return 1
            from pipeline.stages.publish import _youtube
            yt = _youtube(slug)  # refreshes the token; refuses one signed in to another channel
        from googleapiclient.http import MediaFileUpload
        resp = yt.videos().insert(part="snippet,status", body=body,
                                  media_body=MediaFileUpload(str(f), resumable=True)).execute()
        data = manifest.load(vdir)  # re-read: the bot or dashboard may have changed it meanwhile
        data["shorts"][i].update(youtube_id=resp["id"], uploaded=f"{datetime.now(IST):%Y-%m-%d %H:%M}",
                                 publish_at_utc=body["status"].get("publishAt") or "public at upload")
        manifest.save(vdir, data)
        print(f"uploaded {s['id']}: https://youtu.be/{resp['id']} " + ("(public now)" if public else f"(publishes {s['schedule_ist']} IST)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

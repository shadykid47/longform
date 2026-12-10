"""Stages: package (title/description/chapters/thumbnail) and upload (YouTube Data API)."""
import json, os, sys
import requests
from pipeline.core import CHANNEL_DIR, CONFIG, ROOT, Video, llm, extract_json, prompt_file
from pipeline.stages.visuals import make_image, text_card
from pipeline.stages.render import music_credits


def _ts(sec):
    sec = int(sec)
    return f"{sec//3600}:{sec%3600//60:02d}:{sec%60:02d}" if sec >= 3600 else f"{sec//60}:{sec%60:02d}"


def media_credits(v: Video) -> str:
    """Description credits for the Dossier media used on screen: CC BY / BY-SA photos (attribution required) and
    the AI-illustration disclosure. Reads channels/mark2market/dossier/media/photos.json; photos with no scene_ids are not on screen."""
    # Isometric videos (ai-startups on) keep their own map in videos/<id>/media/photos.json; older Dossier videos share
    # dossier/media/photos.json, where scene ids repeat across videos (ch05_s012 is in every video): filter by video id.
    own = v.path("media/photos.json")
    f = own if own.exists() else CHANNEL_DIR / "dossier/media/photos.json"
    if not f.exists():
        return ""
    photos = [p for p in json.loads(f.read_text()) if p.get("scene_ids") and (f == own or p.get("video") == v.id)]
    lines = []
    for p in photos:
        if p.get("illustration") or not p.get("license", "").startswith("CC BY"):
            continue
        link = f"https://commons.wikimedia.org/?curid={p['commons_curid']}" if p.get("commons_curid") else p["source_url"]
        lines.append(f"{p['subject'].split(',')[0].split(' (')[0]}: {p['credit'].split(' / ')[0]}, {p['license']}, {link}")
    out = []
    if lines:
        out.append("Photos via Wikimedia Commons:\n" + "\n".join(lines)
                  )
    n_ai = sum(len(p["scene_ids"]) for p in photos if p.get("illustration"))
    if n_ai:
        tools = sorted({("Antigravity" if "antigravity" in (p.get("tool", "") + p.get("credit", "")).lower() else "Kling")
                        for p in photos if p.get("illustration")})
        out.append(f"{n_ai} scenes use AI illustrations ({', '.join(tools)}) of generic places and objects, labelled on screen. "
                   "No real people, no real events.")
    return "\n\n".join(out)


def notify(msg: str):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        base = os.environ.get("TELEGRAM_API_BASE", "").rstrip("/") or "https://api.telegram.org"  # local Bot API server once the review bot uses it
        requests.post(f"{base}/bot{tok}/sendMessage", json={"chat_id": chat, "text": msg}, timeout=30)
    if sys.platform == "darwin":     # argv, not a shell string: titles and error text contain quotes
        import subprocess
        txt = msg[:180].replace("\\", " ").replace('"', "'")
        subprocess.run(["osascript", "-e", f'display notification "{txt}" with title "YT pipeline"'],
                       stderr=subprocess.DEVNULL, check=False)


def package(v: Video):
    ol = v.read_json("outline.json")
    if v.path("package.json").exists():  # written in chat (imported scripts): reuse, no API call
        pk = v.read_json("package.json")
        pk.setdefault("titles", [pk.get("title", ol["title"])])
        pk.setdefault("description", pk.get("description_full", ""))
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("no package.json and no ANTHROPIC_API_KEY: write package.json in chat (Claude Code) "
                               "with title, titles, description, tags, thumbnail_text; then re-run go")
        pk = extract_json(llm(prompt_file("package", outline=json.dumps(ol, indent=1)), video=v))
    starts = v.state["chapter_starts"]
    chapters = "\n".join(_ts(starts["ch%02d" % c["n"]]) + " " + c["title"] for c in ol["chapters"])
    pk["description_full"] = f"{pk['description']}\n\nChapters:\n{chapters}"
    credits = music_credits(v)  # CC-BY music must be credited in the description
    if credits:
        pk["description_full"] += f"\n\nMusic:\n{credits}"
    media = media_credits(v)
    if media:
        pk["description_full"] += f"\n\n{media}"
    footer = CONFIG.get("channel", {}).get("description_footer") or pk.get("description_footer")
    if footer:  # channel's Studio upload-default footer, so API uploads match Studio ones
        pk["description_full"] += f"\n\n{footer}"
    if len(pk["description_full"]) > 5000:  # YouTube rejects descriptions over 5000 characters
        raise SystemExit(f"description is {len(pk['description_full'])} chars; YouTube max is 5000. Shorten package.json description")
    pk["title"] = pk["titles"][0]
    v.write_json("package.json", pk)
    bg = v.path("thumb_bg.jpg")
    if pk.get("thumbnail_custom"):  # hand-made thumbnail.jpg: keep it
        pass
    elif not bg.exists():
        make_image(pk["thumbnail_prompt"], bg)
    if not pk.get("thumbnail_custom"):
        text_card(pk["thumbnail_text"].upper(), v.path("thumbnail.jpg"), bg=bg, size=170)
    notify(f"Ready for review: {pk['title']} ({v.id}). Approve with: python run.py approve {v.id}")


def _youtube(channel="mark2market"):
    """YouTube client for one channel. Each channel has its own OAuth token file and YouTube channel id, both from its
    channel.yaml (ops.youtube_token, default token-<slug>.json; channel.youtube_channel_id). At sign-in, pick that
    channel in Google's channel chooser."""
    from pipeline import channels as _registry
    reg = _registry.get(channel)
    if not reg.youtube_channel_id:
        # without the id the wrong-channel check below cannot run, and a token would upload wherever it is signed in
        raise SystemExit(f"{channel}: set channel.youtube_channel_id in {reg.dir.relative_to(ROOT)}/channel.yaml before any upload")
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    scopes = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
    tok = ROOT / reg.youtube_token
    creds = Credentials.from_authorized_user_file(tok, scopes) if tok.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # Fixed port, no browser: on the headless server, forward it from the Mac with `ssh -L 8765:localhost:8765 e2e_vid_gen`
            # and open the printed URL there. Needs a Desktop-type OAuth client saved as client_secret.json.
            creds = InstalledAppFlow.from_client_secrets_file(ROOT / "client_secret.json", scopes).run_local_server(
                port=int(os.environ.get("YT_OAUTH_PORT", 8765)), open_browser=False)
        tok.write_text(creds.to_json())
    yt = build("youtube", "v3", credentials=creds)
    # A token signed in to the wrong channel would upload there silently (a Fallen Crowns sign-in once picked Mark2Market).
    want = reg.youtube_channel_id
    got = [c["id"] for c in yt.channels().list(part="id", mine=True).execute().get("items", [])]
    if want and want not in got:
        tok.unlink()  # useless and dangerous: never leave a wrong-channel token on disk
        raise SystemExit(f"{tok.name} is signed in to {got or 'no channel'}, not {channel} ({want}). "
                         f"Delete {tok.name} and sign in again, choosing the {channel} channel.")
    return yt


def _video_file(v: Video):
    """The full render (final_iso.mp4, else final_dossier.mp4) replaces the legacy final.mp4 when it exists."""
    from pipeline.core import finished_cut
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import archive
    archive.ensure_final(CHANNEL_DIR.name, v.id)   # no-op unless the video was archived to Drive
    return finished_cut(v.dir) or v.path("final.mp4")


def upload(v: Video):
    if v.state.get("youtube_id"):  # already on YouTube (API or Studio upload): never upload twice
        v.log(f"upload skipped: already on YouTube as https://youtu.be/{v.state['youtube_id']}")
        return
    if not v.state.get("approved"):
        raise SystemExit(f"{v.id} not approved yet - review {_video_file(v).name}, then approve the final gate on the dashboard")
    from pipeline import gates
    ch = next((code for code, d in gates.CHANNELS.items() if d == v.dir.parent), None)
    if ch and not gates.is_test(v.id):       # state.approved alone is not enough: the final gate decides, pause blocks
        if gates.status(ch, v.id, "final") != "approved":
            raise SystemExit(f"{v.id}: the final gate is not approved (now: {gates.status(ch, v.id, 'final')}); approve it on the dashboard")
        if gates.paused(ch, v.id):
            raise SystemExit(f"{v.id} is paused; resume it on the dashboard before uploading")
    from googleapiclient.http import MediaFileUpload
    slug = v.dir.parent.parent.name  # channels/<slug>/videos/<id>
    pk, yc, yt = v.read_json("package.json"), CONFIG["youtube"], _youtube(slug)
    desc = pk["description_full"]
    if pk.get("watch_next"):  # [{"title", "url"}]: other long videos, so viewers keep watching on the channel
        nxt = "\n\nWatch next:\n" + "\n".join(f"{w['title']}: {w['url']}" for w in pk["watch_next"])
        desc = desc + nxt if len(desc) + len(nxt) <= 5000 else desc
    status = {"privacyStatus": yc["privacy"], "selfDeclaredMadeForKids": yc["made_for_kids"],
              "containsSyntheticMedia": yc["contains_synthetic_media"]}
    if pk.get("publish_at"):  # "YYYY-MM-DD HH:MM" IST: scheduled release (YouTube needs privacy private until then)
        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo
        at = datetime.fromisoformat(pk["publish_at"]).replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        status.update(privacyStatus="private", publishAt=at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    body = {"snippet": {"title": pk["title"], "description": desc, "tags": pk["tags"], "categoryId": yc["category_id"]},
            "status": status}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(_video_file(v)), chunksize=64 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        prog, resp = req.next_chunk()      # not `status`: that is the privacy dict logged below
        if prog:
            print(f"upload {prog.progress()*100:.0f}%")
    vid = resp["id"]
    v.state["youtube_id"] = vid
    v.save()      # before thumbnail/captions: a crash there must not lose the id and upload a second copy on retry
    try:
        from pipeline import events
        events.emit("system", "uploaded", channel=slug, video=v.id, title=f"uploaded to YouTube: {pk['title'][:80]}",
                    why=f"https://youtu.be/{vid}")
    except Exception:
        pass
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(v.path("thumbnail.jpg")))).execute()
    yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": CONFIG["channel"]["language"], "name": "English"}},
                         media_body=MediaFileUpload(str(v.path("captions.srt")))).execute()
    if pk.get("playlist"):
        try:
            v.log(f"added to playlist {add_to_playlist(yt, vid, pk['playlist'])}")
        except Exception as e:  # never fail an upload over a playlist
            v.log(f"playlist {pk['playlist']!r} not set: {e}")
    v.log(f"uploaded https://youtu.be/{vid} ({status['privacyStatus']}{', publishes ' + status['publishAt'] if 'publishAt' in status else ''})"
          + (" · Studio checklist: end screen, Test & Compare thumbnails, pin the comment in package.json" if pk.get("pinned_comment") else ""))


def add_to_playlist(yt, video_id: str, title: str) -> str:
    """Add a video to the channel's playlist with this title, creating it (public) if it doesn't exist."""
    pid, tok = None, None
    while not pid:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=tok).execute()
        pid = next((i["id"] for i in r.get("items", []) if i["snippet"]["title"] == title), None)
        tok = r.get("nextPageToken")
        if not tok:
            break
    if not pid:
        pid = yt.playlists().insert(part="snippet,status", body={"snippet": {"title": title},
                                    "status": {"privacyStatus": "public"}}).execute()["id"]
    yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": pid,
                              "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
    return title

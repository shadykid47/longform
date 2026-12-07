"""Stages: package (title/description/chapters/thumbnail) and upload (YouTube Data API)."""
import json, os
import requests
from pipeline.core import CONFIG, ROOT, Video, llm, extract_json, prompt_file
from pipeline.stages.visuals import make_image, text_card


def _ts(sec):
    sec = int(sec)
    return f"{sec//3600}:{sec%3600//60:02d}:{sec%60:02d}" if sec >= 3600 else f"{sec//60}:{sec%60:02d}"


def notify(msg: str):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat, "text": msg}, timeout=30)
    os.system(f"osascript -e 'display notification \"{msg[:180]}\" with title \"YT pipeline\"' 2>/dev/null")


def package(v: Video):
    ol = v.read_json("outline.json")
    pk = extract_json(llm(prompt_file("package", outline=json.dumps(ol, indent=1)), video=v))
    starts = v.state["chapter_starts"]
    chapters = "\n".join(_ts(starts["ch%02d" % c["n"]]) + " " + c["title"] for c in ol["chapters"])
    pk["description_full"] = f"{pk['description']}\n\nChapters:\n{chapters}"
    pk["title"] = pk["titles"][0]
    v.write_json("package.json", pk)
    bg = v.path("thumb_bg.jpg")
    if not bg.exists():
        make_image(pk["thumbnail_prompt"], bg)
    text_card(pk["thumbnail_text"].upper(), v.path("thumbnail.jpg"), bg=bg, size=170)
    notify(f"Ready for review: {pk['title']} ({v.id}). Approve with: python run.py approve {v.id}")


def _youtube():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    scopes = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
    tok = ROOT / "token.json"
    creds = Credentials.from_authorized_user_file(tok, scopes) if tok.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file(ROOT / "client_secret.json", scopes).run_local_server(port=0)
        tok.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload(v: Video):
    if not v.state.get("approved"):
        raise SystemExit(f"{v.id} not approved yet - review final.mp4 then: python run.py approve {v.id}")
    from googleapiclient.http import MediaFileUpload
    pk, yc, yt = v.read_json("package.json"), CONFIG["youtube"], _youtube()
    body = {"snippet": {"title": pk["title"], "description": pk["description_full"], "tags": pk["tags"],
                        "categoryId": yc["category_id"]},
            "status": {"privacyStatus": yc["privacy"], "selfDeclaredMadeForKids": yc["made_for_kids"],
                       "containsSyntheticMedia": yc["contains_synthetic_media"]}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(v.path("final.mp4")), chunksize=64 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"upload {status.progress()*100:.0f}%")
    vid = resp["id"]
    v.state["youtube_id"] = vid
    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(v.path("thumbnail.jpg")))).execute()
    yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": CONFIG["channel"]["language"], "name": "English"}},
                         media_body=MediaFileUpload(str(v.path("captions.srt")))).execute()
    v.log(f"uploaded https://youtu.be/{vid} ({yc['privacy']})")

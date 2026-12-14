#!/usr/bin/env python3
"""Social publisher, one queue per channel: Instagram + Facebook Page.
  mark2market (default): Instagram @marktomarketig + Facebook Page "Mark2Market".
  fallen-crowns: Instagram @fallencrowns + its Facebook Page. Credentials come from .env (FC_META_TOKEN, FC_IG_ID,
  FC_PAGE_ID); until they are set, `run` only logs that nothing can post.

The Instagram Graph API has no scheduling, so posts wait in channels/<slug>/social/queue.json and cron
runs `publish.py run [--channel <slug>]` every 15 min. A post goes out only when approved == true AND publish_at has passed.
Approve a post only on Shubham's explicit word.

  python3 tools/social/publish.py list
  python3 tools/social/publish.py dry-run <id> [--upload]   # checks; --upload also uploads an IG container, never publishes
  python3 tools/social/publish.py approve <id>
  python3 tools/social/publish.py run
  Kinds: reel (IG+FB), carousel (2-10 images), post (1 image), story (IG only), long (full video, FB Page only).
  Add `--channel fallen-crowns` to any command for that channel's queue.

Videos go up by resumable upload (rupload.facebook.com), so no public URL is needed. The token (META_SYSTEM_TOKEN in
.env) is never printed or logged.
"""
import fcntl, json, os, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
G = "https://graph.facebook.com/v27.0"
# Per channel, from the registry (channels/<slug>/channel.yaml, ops.social): ids are literal (ig, page) or read from
# .env (ig_env, page_env); the token is always read from .env (token_env).
sys.path.insert(0, str(ROOT))
from pipeline import channels as _registry  # noqa: E402

CHANNELS = {c.slug: {"tag": f"{c.code.upper()} social", **c.social} for c in _registry.load_all() if c.social}
# Set by use_channel() in main().
CHANNEL = QUEUE = LOCK = None
IG_ID = PAGE_ID = None
TAG = "social"
MAX_LATE_H = 12          # an approved post more than this late is held and reported, not published
IG_CAPTION_MAX = 2200
# Meta "AI info" self-disclosure (IG changelog 22 Jun 2026: is_ai_generated on POST /{ig-user-id}/media; FB Reels finish phase).
# Off by default; turn on with META_AI_LABEL=1 in .env, or per post with "ai_label": true/false in the queue entry.

def ai_label(p) -> bool:
    return bool(p.get("ai_label", os.environ.get("META_AI_LABEL", "") == "1"))  # env read late: load_env() runs in main()


def load_env():
    for line in (ROOT / ".env").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def use_channel(slug):
    """Point the module at one channel's queue and ids. Returns its token, or None when not configured."""
    global CHANNEL, QUEUE, LOCK, IG_ID, PAGE_ID, TAG
    if slug not in CHANNELS:
        sys.exit(f"unknown channel {slug}; known: {', '.join(CHANNELS)}")
    c = CHANNELS[slug]
    CHANNEL = ROOT / "channels" / slug
    QUEUE = CHANNEL / "social/queue.json"
    LOCK = CHANNEL / "social/.publish.lock"
    IG_ID = c.get("ig") or os.environ.get(c.get("ig_env", ""), "")
    PAGE_ID = c.get("page") or os.environ.get(c.get("page_env", ""), "")
    TAG = c["tag"]
    token = os.environ.get(c["token_env"], "")
    return token if token and IG_ID and PAGE_ID else None


def log(msg):
    print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}", flush=True)


def notify(msg):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        try:
            requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                          json={"chat_id": chat, "text": f"[{TAG}] {msg}"}, timeout=30)
        except requests.RequestException:
            pass


class GraphError(RuntimeError):
    pass


def call(method, path, token, **params):
    url = path if path.startswith("http") else f"{G}/{path}"
    r = requests.request(method, url, params={**params, "access_token": token}, timeout=120)
    try:
        data = r.json()
    except ValueError:
        raise GraphError(f"{method} {path}: HTTP {r.status_code}")
    if "error" in data:
        e = data["error"]
        raise GraphError(f"{method} {path}: {e.get('message')} (code {e.get('code')}/{e.get('error_subcode')})")
    return data


def read_queue():
    return json.loads(QUEUE.read_text())


def write_queue(q):
    tmp = QUEUE.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(QUEUE)


def find(q, pid):
    for p in q["posts"]:
        if p["id"] == pid:
            return p
    sys.exit(f"no post with id {pid}")


def files_of(p):
    return [CHANNEL / f for f in p["files"]]


def caption_for(p, target):
    c = p["caption"]
    if target == "facebook" and p.get("fb_link"):
        c += f"\n\n{p['fb_link']}"
    return c


# ---------- checks ----------

def probe(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=codec_name,width,height:format=duration", "-of", "json", str(f)],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    return s["codec_name"], s["width"], s["height"], float(d["format"]["duration"])


KINDS = {  # kind: (allowed targets, file count range)
    "reel": ({"instagram", "facebook"}, (1, 1)),
    "carousel": ({"instagram", "facebook"}, (2, 10)),
    "post": ({"instagram", "facebook"}, (1, 1)),      # one image
    "story": ({"instagram"}, (1, 1)),                 # image or vertical video, IG only (expires after 24 h)
    "long": ({"facebook"}, (1, 1)),                   # full long video on the Page (FB shows all videos as Reels)
}
VIDEO_EXT = (".mp4", ".mov")


def withdrawn(f: Path) -> bool:
    """True if f is a Short marked withdrawn in its video's shorts/shorts.json."""
    if f.parent.name != "shorts":
        return False
    try:
        sys.path.insert(0, str(ROOT))
        from pipeline import shorts as manifest
        return any(s.get("file") == f.name and s.get("status") == "withdrawn"
                   for s in manifest.load(f.parent.parent).get("shorts", []))
    except Exception:
        return False


def check(p, token):
    problems = []
    if p["kind"] not in KINDS:
        return [f"unknown kind {p['kind']!r}; use one of {', '.join(KINDS)}"]
    allowed, (lo, hi) = KINDS[p["kind"]]
    if set(p["targets"]) - allowed:
        problems.append(f"{p['kind']} can't go to {', '.join(sorted(set(p['targets']) - allowed))}")
    if not lo <= len(p["files"]) <= hi:
        problems.append(f"{p['kind']} needs {lo}{'-' + str(hi) if hi != lo else ''} file(s)")
    for f in files_of(p):
        if not f.exists():
            problems.append(f"missing file {f}")
            continue
        if withdrawn(f):  # Shubham, 9 Dec 2026: withdrawn (old-style) videos are never published anywhere
            problems.append(f"{f.name} is a withdrawn Short (shorts.json status withdrawn); not publishing it")
            continue
        if p["kind"] == "reel":
            codec, w, h, dur = probe(f)
            if codec != "h264": problems.append(f"{f.name}: codec {codec}, want h264")
            if (w, h) != (1080, 1920): problems.append(f"{f.name}: {w}x{h}, want 1080x1920")
            if not 3 <= dur <= 90: problems.append(f"{f.name}: {dur:.1f}s, want 3-90s")
        elif p["kind"] == "long":
            codec, w, h, dur = probe(f)
            if codec != "h264": problems.append(f"{f.name}: codec {codec}, want h264")
            if dur < 60: problems.append(f"{f.name}: {dur:.0f}s; a long video should be over a minute (use kind reel)")
        elif p["kind"] == "story" and f.suffix.lower() in VIDEO_EXT:
            codec, w, h, dur = probe(f)
            if not 3 <= dur <= 60: problems.append(f"{f.name}: {dur:.1f}s, want 3-60s for a story")
        elif p["kind"] in ("post", "carousel", "story") and f.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            problems.append(f"{f.name}: {p['kind']} images must be JPEG or PNG")
    if len(p["caption"]) > IG_CAPTION_MAX: problems.append(f"caption {len(p['caption'])} chars > {IG_CAPTION_MAX}")
    if p["caption"].count("#") > 30: problems.append("more than 30 hashtags")
    scopes = call("GET", "debug_token", token, input_token=token).get("data", {}).get("scopes", [])
    for s in ("instagram_content_publish", "pages_manage_posts"):
        if s not in scopes: problems.append(f"token lacks {s}")
    return problems


# ---------- Instagram ----------

def ig_upload_reel(p, token, media_type="REELS"):
    """Create a REELS (or video STORIES) container and upload the bytes. Returns the container id once FINISHED."""
    f = files_of(p)[0]
    extra = {"caption": caption_for(p, "instagram"), "share_to_feed": "true"} if media_type == "REELS" else {}
    if media_type == "REELS" and ai_label(p):
        extra["is_ai_generated"] = "true"
    c = call("POST", f"{IG_ID}/media", token, media_type=media_type, upload_type="resumable", **extra)
    size, data = f.stat().st_size, f.read_bytes()
    headers = {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
               "X-Entity-Type": "video/mp4", "X-Entity-Name": f.name, "X-Entity-Length": str(size)}
    # rupload often answers 400 ProcessingFailedError to the first POST on a fresh container; a retry succeeds
    for attempt in range(4):
        time.sleep(5 + 10 * attempt)
        r = requests.post(c["uri"], data=data, headers=headers, timeout=600)
        if r.status_code == 200:
            return ig_wait(c["id"], token)
        log(f"IG upload attempt {attempt + 1}: HTTP {r.status_code}")
    raise GraphError(f"IG upload HTTP {r.status_code}: {r.text[:200]}")


def ig_wait(cid, token, tries=60):
    for _ in range(tries):
        s = call("GET", cid, token, fields="status_code,status")
        if s.get("status_code") == "FINISHED":
            return cid
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise GraphError(f"IG container {cid}: {s.get('status')}")
        time.sleep(10)
    raise GraphError(f"IG container {cid} not ready after {tries * 10}s")


def fb_unpublished_photo(f, page_token):
    with open(f, "rb") as fh:
        r = requests.post(f"{G}/{PAGE_ID}/photos", params={"published": "false", "access_token": page_token},
                          files={"source": fh}, timeout=300).json()
    if "error" in r:
        raise GraphError(f"FB photo upload: {r['error'].get('message')}")
    return r["id"]


def ig_carousel(p, token, page_token):
    """IG images need a public URL: upload each slide to the Page unpublished and use its CDN URL."""
    children = []
    for f in files_of(p):
        url = ig_image_url(f, page_token)
        children.append(call("POST", f"{IG_ID}/media", token, image_url=url, is_carousel_item="true")["id"])
    for cid in children:
        ig_wait(cid, token)
    c = call("POST", f"{IG_ID}/media", token, media_type="CAROUSEL", children=",".join(children),
             caption=caption_for(p, "instagram"))
    return ig_wait(c["id"], token)


def ig_image_url(f, page_token):
    """IG takes images by public URL only: park the image on the Page unpublished and use its CDN URL."""
    return call("GET", fb_unpublished_photo(f, page_token), page_token, fields="images")["images"][0]["source"]


def ig_single(p, token, page_token):
    f = files_of(p)[0]
    if p["kind"] == "story" and f.suffix.lower() in VIDEO_EXT:
        return ig_upload_reel(p, token, media_type="STORIES")
    extra = {"media_type": "STORIES"} if p["kind"] == "story" else {"caption": caption_for(p, "instagram")}
    c = call("POST", f"{IG_ID}/media", token, image_url=ig_image_url(f, page_token), **extra)
    return ig_wait(c["id"], token)


def publish_instagram(p, token, page_token):
    cid = (ig_upload_reel(p, token) if p["kind"] == "reel" else
           ig_single(p, token, page_token) if p["kind"] in ("post", "story") else ig_carousel(p, token, page_token))
    mid = call("POST", f"{IG_ID}/media_publish", token, creation_id=cid)["id"]
    link = call("GET", mid, token, fields="permalink").get("permalink")
    return {"media_id": mid, "permalink": link}


# ---------- Facebook ----------

def page_token_of(token):
    return call("GET", PAGE_ID, token, fields="access_token")["access_token"]


GV = G.replace("graph.facebook.com", "graph-video.facebook.com")
CHUNK_TRIES = 4


def fb_long_video(p, page_token):
    """Full long video on the Page via the chunked upload API (start, transfer chunks, finish)."""
    f = files_of(p)[0]
    size = f.stat().st_size
    st = requests.post(f"{GV}/{PAGE_ID}/videos", data={"upload_phase": "start", "file_size": size,
                                                     "access_token": page_token}, timeout=60).json()
    if "error" in st:
        raise GraphError(f"FB long start: {st['error'].get('message')}")
    sid, vid, start, end = st["upload_session_id"], st["video_id"], int(st["start_offset"]), int(st["end_offset"])
    with open(f, "rb") as fh:
        while start < end:
            fh.seek(start)
            chunk = fh.read(end - start)
            for attempt in range(CHUNK_TRIES):
                r = requests.post(f"{GV}/{PAGE_ID}/videos", data={"upload_phase": "transfer", "upload_session_id": sid,
                                  "start_offset": start, "access_token": page_token},
                                  files={"video_file_chunk": (f.name, chunk)}, timeout=600).json()
                if "error" not in r:
                    break
                log(f"FB long chunk at {start}: {r['error'].get('message')} (try {attempt + 1})")
                time.sleep(10 * (attempt + 1))
            else:
                raise GraphError(f"FB long transfer failed at byte {start}")
            start, end = int(r["start_offset"]), int(r["end_offset"])
    fin = requests.post(f"{GV}/{PAGE_ID}/videos", data={"upload_phase": "finish", "upload_session_id": sid,
                        "title": p.get("title", "")[:255], "description": caption_for(p, "facebook"),
                        "access_token": page_token}, timeout=120).json()
    if "error" in fin or not fin.get("success"):
        raise GraphError(f"FB long finish: {fin}")
    link = call("GET", vid, page_token, fields="permalink_url").get("permalink_url")
    return {"video_id": vid, "permalink": f"https://www.facebook.com{link}" if link and link.startswith("/") else link}


def publish_facebook(p, page_token):
    if p["kind"] == "long":
        return fb_long_video(p, page_token)
    if p["kind"] == "post":
        f = files_of(p)[0]
        with open(f, "rb") as fh:
            r = requests.post(f"{G}/{PAGE_ID}/photos", params={"caption": caption_for(p, "facebook"), "access_token": page_token},
                              files={"source": fh}, timeout=300).json()
        if "error" in r:
            raise GraphError(f"FB photo post: {r['error'].get('message')}")
        link = call("GET", r.get("post_id") or r["id"], page_token, fields="permalink_url").get("permalink_url")
        return {"post_id": r.get("post_id") or r["id"], "permalink": link}
    if p["kind"] == "reel":
        f = files_of(p)[0]
        start = call("POST", f"{PAGE_ID}/video_reels", page_token, upload_phase="start")
        vid = start["video_id"]
        r = requests.post(start["upload_url"], data=f.read_bytes(), timeout=600,
                          headers={"Authorization": f"OAuth {page_token}", "offset": "0",
                                   "file_size": str(f.stat().st_size)})
        if r.status_code != 200:
            raise GraphError(f"FB upload HTTP {r.status_code}: {r.text[:200]}")
        fin = {"is_ai_generated": "true"} if ai_label(p) else {}
        call("POST", f"{PAGE_ID}/video_reels", page_token, upload_phase="finish", video_id=vid,
             video_state="PUBLISHED", description=caption_for(p, "facebook"), **fin)
        link = None
        for _ in range(30):
            d = call("GET", vid, page_token, fields="status,permalink_url")
            link = d.get("permalink_url")
            if d.get("status", {}).get("video_status") in ("ready", "published") or \
               d.get("status", {}).get("publishing_phase", {}).get("status") == "complete":
                break
            time.sleep(10)
        return {"video_id": vid, "permalink": f"https://www.facebook.com{link}" if link and link.startswith("/") else link}
    ids = [fb_unpublished_photo(f, page_token) for f in files_of(p)]
    params = {f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}
    post = call("POST", f"{PAGE_ID}/feed", page_token, message=caption_for(p, "facebook"), **params)
    link = call("GET", post["id"], page_token, fields="permalink_url").get("permalink_url")
    return {"post_id": post["id"], "permalink": link}


# ---------- commands ----------

def when(p):
    return datetime.fromisoformat(p["publish_at"])


def short_pending(p) -> bool:
    """A Reel tied to a YouTube Short (`after_short: {"video", "id"}`) waits until that Short is on YouTube, so the
    caption's 'full documentary on YouTube' is true. It posts on the first run after the Short's upload."""
    a = p.get("after_short")
    if not a:
        return False
    try:
        sys.path.insert(0, str(ROOT))
        from pipeline import shorts as manifest
        s = next((x for x in manifest.load(CHANNEL / "videos" / a["video"]).get("shorts", []) if x.get("id") == a["id"]), {})
        return not s.get("youtube_id")
    except Exception:
        return True


def cmd_list(q):
    for p in sorted(q["posts"], key=when):
        res = p.get("result", {})
        done = ",".join(t for t in p["targets"] if res.get(t)) or "-"
        print(f"{p['id']:<26} {p['kind']:<9} {p['publish_at']:<26} approved={str(p.get('approved', False)).lower():<5} "
              f"posted={done}")


def cmd_run(q, token):
    now = datetime.now(timezone.utc)
    due = [p for p in q["posts"] if p.get("approved") and when(p) <= now and not short_pending(p)
           and any(not p.get("result", {}).get(t) for t in p["targets"])]
    if not due:
        log("nothing due/approved")
        return
    if not token:
        log(f"{len(due)} post(s) due but no credentials for this channel in .env; nothing posted")
        return
    page_token = page_token_of(token)
    for p in due:
        late_h = (now - when(p)).total_seconds() / 3600
        if late_h > MAX_LATE_H:
            if not p.get("held_late"):
                p["held_late"] = True
                write_queue(q)
                notify(f"{p['id']} is {late_h:.0f}h past its slot; held. Set a new publish_at to post it.")
            log(f"{p['id']}: {late_h:.0f}h late, held")
            continue
        problems = check(p, token)
        if problems:
            log(f"{p['id']}: blocked: {problems}")
            notify(f"{p['id']} blocked: {'; '.join(problems)}")
            continue
        for t in p["targets"]:
            if p.get("result", {}).get(t):
                continue
            try:
                res = publish_instagram(p, token, page_token) if t == "instagram" else publish_facebook(p, page_token)
            except (GraphError, requests.RequestException) as e:
                log(f"{p['id']} -> {t}: FAILED {e}")
                notify(f"{p['id']} -> {t} FAILED: {e}")
                continue
            p.setdefault("result", {})[t] = {**res, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            write_queue(q)
            log(f"{p['id']} -> {t}: {res.get('permalink')}")
            notify(f"{p['id']} posted to {t}: {res.get('permalink')}")


def main():
    args = sys.argv[1:]
    slug = "mark2market"
    if "--channel" in args:
        i = args.index("--channel")
        if i + 1 >= len(args):
            sys.exit(__doc__)
        slug = args[i + 1]
        del args[i:i + 2]
    if not args or args[0] not in ("list", "dry-run", "approve", "run"):
        sys.exit(__doc__)
    load_env()
    token = use_channel(slug)
    if args[0] == "dry-run" and not token:
        sys.exit(f"no credentials for {slug} in .env")
    with open(LOCK, "w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log("another run holds the lock; exiting")
            return
        q = read_queue()
        if args[0] == "list":
            cmd_list(q)
        elif args[0] == "approve":
            p = find(q, args[1])
            p["approved"] = True
            p["approved_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            write_queue(q)
            log(f"{p['id']} approved; publishes at {p['publish_at']}")
        elif args[0] == "dry-run":
            p = find(q, args[1])
            problems = check(p, token)
            print("OK" if not problems else "PROBLEMS:\n  " + "\n  ".join(problems))
            if "--upload" in args and not problems and p["kind"] == "reel":
                cid = ig_upload_reel(p, token)
                print(f"IG container {cid} FINISHED (not published; expires in 24h)")
        else:
            cmd_run(q, token)


if __name__ == "__main__":
    main()

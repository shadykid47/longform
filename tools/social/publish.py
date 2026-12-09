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
# Per channel: ids are literal or read from .env (*_env); the token is always read from .env.
CHANNELS = {
    "mark2market": {"ig": "17841480337401136", "page": "1426808203856624", "token_env": "META_SYSTEM_TOKEN",
                    "tag": "M2M social"},
    "fallen-crowns": {"ig_env": "FC_IG_ID", "page_env": "FC_PAGE_ID", "token_env": "FC_META_TOKEN",
                      "tag": "FC social"},
}
# Set by use_channel() in main().
CHANNEL = QUEUE = LOCK = None
IG_ID = PAGE_ID = None
TAG = "social"
MAX_LATE_H = 12          # an approved post more than this late is held and reported, not published
IG_CAPTION_MAX = 2200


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


def check(p, token):
    problems = []
    for f in files_of(p):
        if not f.exists():
            problems.append(f"missing file {f}")
            continue
        if p["kind"] == "reel":
            codec, w, h, dur = probe(f)
            if codec != "h264": problems.append(f"{f.name}: codec {codec}, want h264")
            if (w, h) != (1080, 1920): problems.append(f"{f.name}: {w}x{h}, want 1080x1920")
            if not 3 <= dur <= 90: problems.append(f"{f.name}: {dur:.1f}s, want 3-90s")
    if p["kind"] == "carousel" and not 2 <= len(p["files"]) <= 10:
        problems.append("carousel needs 2-10 images")
    if len(p["caption"]) > IG_CAPTION_MAX: problems.append(f"caption {len(p['caption'])} chars > {IG_CAPTION_MAX}")
    if p["caption"].count("#") > 30: problems.append("more than 30 hashtags")
    scopes = call("GET", "debug_token", token, input_token=token).get("data", {}).get("scopes", [])
    for s in ("instagram_content_publish", "pages_manage_posts"):
        if s not in scopes: problems.append(f"token lacks {s}")
    return problems


# ---------- Instagram ----------

def ig_upload_reel(p, token):
    """Create a REELS container and upload the bytes. Returns the container id once FINISHED."""
    f = files_of(p)[0]
    c = call("POST", f"{IG_ID}/media", token, media_type="REELS", upload_type="resumable",
             caption=caption_for(p, "instagram"), share_to_feed="true")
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
        pid = fb_unpublished_photo(f, page_token)
        url = call("GET", pid, page_token, fields="images")["images"][0]["source"]
        children.append(call("POST", f"{IG_ID}/media", token, image_url=url, is_carousel_item="true")["id"])
    for cid in children:
        ig_wait(cid, token)
    c = call("POST", f"{IG_ID}/media", token, media_type="CAROUSEL", children=",".join(children),
             caption=caption_for(p, "instagram"))
    return ig_wait(c["id"], token)


def publish_instagram(p, token, page_token):
    cid = ig_upload_reel(p, token) if p["kind"] == "reel" else ig_carousel(p, token, page_token)
    mid = call("POST", f"{IG_ID}/media_publish", token, creation_id=cid)["id"]
    link = call("GET", mid, token, fields="permalink").get("permalink")
    return {"media_id": mid, "permalink": link}


# ---------- Facebook ----------

def page_token_of(token):
    return call("GET", PAGE_ID, token, fields="access_token")["access_token"]


def publish_facebook(p, page_token):
    if p["kind"] == "reel":
        f = files_of(p)[0]
        start = call("POST", f"{PAGE_ID}/video_reels", page_token, upload_phase="start")
        vid = start["video_id"]
        r = requests.post(start["upload_url"], data=f.read_bytes(), timeout=600,
                          headers={"Authorization": f"OAuth {page_token}", "offset": "0",
                                   "file_size": str(f.stat().st_size)})
        if r.status_code != 200:
            raise GraphError(f"FB upload HTTP {r.status_code}: {r.text[:200]}")
        call("POST", f"{PAGE_ID}/video_reels", page_token, upload_phase="finish", video_id=vid,
             video_state="PUBLISHED", description=caption_for(p, "facebook"))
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


def cmd_list(q):
    for p in sorted(q["posts"], key=when):
        res = p.get("result", {})
        done = ",".join(t for t in p["targets"] if res.get(t)) or "-"
        print(f"{p['id']:<26} {p['kind']:<9} {p['publish_at']:<26} approved={str(p.get('approved', False)).lower():<5} "
              f"posted={done}")


def cmd_run(q, token):
    now = datetime.now(timezone.utc)
    due = [p for p in q["posts"] if p.get("approved") and when(p) <= now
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

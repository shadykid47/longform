#!/usr/bin/env python3
"""Daily metrics per channel, appended to channels/<slug>/ops/metrics.jsonl (one JSON row a day).

  python tools/research/metrics.py --channel mark2market         # collect today's row
  python tools/research/metrics.py auth mark2market              # one-time read-only YouTube sign-in (see below)
  python tools/research/metrics.py sprint mark2market            # print the YPP sprint pace line
  python tools/research/metrics.py video fallen-crowns mongol-empire [--age auto|48h|7d|28d]   # per-video snapshot
  python tools/research/metrics.py videos fallen-crowns          # every published long video + Short that is due a snapshot

YouTube, best source first:
  1. YouTube Analytics API with a read-only token, token-analytics-<slug>.json (scopes youtube.readonly +
     yt-analytics.readonly; separate from the upload token, so signing in here can never break uploads). Gives
     subscribers, watch hours over 365 days, Shorts views over 90 days and per-video stats for the last 28 days.
     Sign-in: run `auth <slug>` on the server, forward port 8765 from the Mac (ssh -L 8765:localhost:8765 e2e_vid_gen),
     open the printed URL, pick the channel.
  2. Without the token: public numbers via yt-dlp (subscribers, views per public video). No watch time.
Instagram / Facebook: follower counts with the channel's Meta token (ops.social.token_env); errors are recorded, not raised.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pipeline import channels  # noqa: E402

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]
G = "https://graph.facebook.com/v27.0"
YPP_DEADLINE = date(2027, 1, 31)        # old bar (4,000 h / 10M Shorts views) for applications in by this date
TARGETS = {"subscribers": 1000, "watch_hours_365d": 4000, "shorts_views_90d": 10_000_000}


def env() -> dict:
    out = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def yt_id(slug: str) -> str:
    cfg = yaml.safe_load((ROOT / "channels" / slug / "channel.yaml").read_text())
    return (cfg.get("channel") or {}).get("youtube_channel_id", "")


def token_path(slug: str) -> Path:
    return ROOT / f"token-analytics-{slug}.json"


def creds(slug: str, interactive: bool = False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    tok = token_path(slug)
    c = Credentials.from_authorized_user_file(tok, SCOPES) if tok.exists() else None
    if c and not c.valid and c.expired and c.refresh_token:
        c.refresh(Request())
        tok.write_text(c.to_json())
    if (not c or not c.valid) and interactive:
        from google_auth_oauthlib.flow import InstalledAppFlow
        c = InstalledAppFlow.from_client_secrets_file(ROOT / "client_secret.json", SCOPES).run_local_server(
            port=int(os.environ.get("YT_OAUTH_PORT", 8765)), open_browser=False)
        tok.write_text(c.to_json())
    return c if c and c.valid else None


def yt_api(slug: str, c) -> dict:
    from googleapiclient.discovery import build
    yt, ya = build("youtube", "v3", credentials=c), build("youtubeAnalytics", "v2", credentials=c)
    ch = yt.channels().list(part="id,statistics", mine=True).execute()["items"][0]
    if yt_id(slug) and ch["id"] != yt_id(slug):
        raise SystemExit(f"{token_path(slug).name} is signed in to {ch['id']}, not {slug}; delete it and run auth again")
    st, today = ch["statistics"], date.today()

    def q(days: int, **kw):
        return ya.reports().query(ids="channel==MINE", startDate=f"{today - timedelta(days=days)}", endDate=f"{today}", **kw).execute()

    row = {"source": "analytics-api", "subscribers": int(st.get("subscriberCount", 0)), "views_total": int(st.get("viewCount", 0)),
           "videos": int(st.get("videoCount", 0))}
    r = q(365, metrics="estimatedMinutesWatched,views")
    row["watch_hours_365d"] = round((r.get("rows") or [[0, 0]])[0][0] / 60, 1)  # all watch time; YPP counts public only
    try:
        r = q(90, metrics="views", dimensions="creatorContentType")
        by = {k: v for k, v in r.get("rows", [])}
        row["shorts_views_90d"] = int(by.get("shorts", by.get("SHORTS", 0)))
    except Exception as e:
        row["shorts_views_90d_error"] = str(e)[:200]
    r = q(1, metrics="views,estimatedMinutesWatched,subscribersGained,subscribersLost")
    if r.get("rows"):
        v, m, g, l = r["rows"][0]
        row["yesterday"] = {"views": v, "watch_hours": round(m / 60, 1), "subs_net": g - l}
    try:
        r = q(28, metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
              dimensions="video", sort="-views", maxResults=50)
        row["videos_28d"] = [dict(zip(["video", "views", "minutes", "avd_s", "avp", "subs"], x)) for x in r.get("rows", [])]
    except Exception as e:
        row["videos_28d_error"] = str(e)[:200]
    return row


def yt_public(slug: str) -> dict:
    cid = yt_id(slug)
    row = {"source": "public (no analytics token)"}
    if not cid:
        return {**row, "error": "no youtube_channel_id in channel.yaml"}
    vids = []
    for tab in ("videos", "shorts"):
        p = subprocess.run([str(ROOT / ".venv" / "bin" / "yt-dlp"), "--flat-playlist", "-J", "--playlist-end", "200",
                            f"https://www.youtube.com/channel/{cid}/{tab}"], capture_output=True, text=True, timeout=180)
        try:
            d = json.loads(p.stdout or "null") or {}
        except ValueError:
            d = {}
        if d.get("channel_follower_count") is not None:
            row["subscribers"] = d["channel_follower_count"]
        vids += [{"id": e.get("id"), "title": e.get("title"), "views": e.get("view_count") or 0, "tab": tab}
                 for e in d.get("entries") or []]
    row["public_videos"] = vids
    row["shorts_views_public"] = sum(v["views"] for v in vids if v["tab"] == "shorts")
    if not vids:
        row["note"] = "no public videos yet"
    return row


def meta(c: channels.Channel) -> dict:
    s, e = c.social, env()
    tok = e.get(s.get("token_env", ""), "")
    ig = s.get("ig") or e.get(s.get("ig_env", ""), "")
    page = s.get("page") or e.get(s.get("page_env", ""), "")
    if not tok:
        return {"error": "no Meta token for this channel"}
    out = {}
    for name, obj, fields in (("instagram", ig, "followers_count,media_count"), ("facebook", page, "followers_count,fan_count")):
        if not obj:
            continue
        try:
            r = requests.get(f"{G}/{obj}", params={"fields": fields, "access_token": tok}, timeout=30).json()
            out[name] = r if "error" not in r else {"error": r["error"].get("message", "")[:160]}
        except requests.RequestException as ex:
            out[name] = {"error": str(ex)[:160]}
    return out


def collect(slug: str) -> dict:
    c = channels.get(slug)
    row = {"date": f"{date.today()}", "at": datetime.now().isoformat(timespec="minutes")}
    try:
        cr = creds(slug)
        row["youtube"] = yt_api(slug, cr) if cr else yt_public(slug)
    except Exception as e:
        row["youtube"] = {"error": str(e)[:300], **yt_public(slug)}
    if c.social:
        row["meta"] = meta(c)
    p = c.dir / "ops" / "metrics.jsonl"
    p.parent.mkdir(exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def latest(slug: str) -> dict | None:
    p = channels.get(slug).dir / "ops" / "metrics.jsonl"
    if not p.exists():
        return None
    lines = [l for l in p.read_text().splitlines() if l.strip()]
    return json.loads(lines[-1]) if lines else None


def sprint(slug: str) -> str:
    """One line: where the channel stands against the old YPP bar and the pace still needed by 31 Jan 2027."""
    r = latest(slug)
    days = (YPP_DEADLINE - date.today()).days
    if not r:
        return f"YPP sprint: no metrics yet ({days} days left)"
    y = r.get("youtube", {})
    subs = y.get("subscribers")
    hrs = y.get("watch_hours_365d")
    sv = y.get("shorts_views_90d", y.get("shorts_views_public"))
    parts = []
    for label, val, tgt in (("subs", subs, TARGETS["subscribers"]), ("watch h", hrs, TARGETS["watch_hours_365d"]),
                            ("Shorts views", sv, TARGETS["shorts_views_90d"])):
        if val is None:
            parts.append(f"{label} ?")
        else:
            need = max(0, tgt - val) / max(days, 1)
            parts.append(f"{label} {val:,.0f}/{tgt:,} (need {need:,.0f}/day)")
    src = "" if y.get("source") == "analytics-api" else " · watch hours need the analytics sign-in"
    return f"YPP sprint, {days} days to 31 Jan: " + " · ".join(parts) + src

# --- per-video analytics (feedback loop: tools/retro.py reads these files) -------------------------------------------
# channels/<slug>/ops/video-metrics/<youtube_id>.json:
#   {"slug", "video": folder id, "short": Short id or null, "kind": "long"|"short", "youtube_id", "published": ISO,
#    "duration_s": float|null, "snapshots": {"48h": snap, "7d": snap, "28d": snap}, "manual": {"impressions", "ctr"}}
#   snap = {"age", "taken", "start", "end", "totals": {views, estimatedMinutesWatched, ...}, "retention": [[ratio,
#           audienceWatchRatio, relativeRetentionPerformance], ...], "traffic": [{"source","views","minutes"}],
#           "engaged_views": n (Shorts), "errors": {...}}
# Snapshots are keyed by age and never overwritten. The Analytics API has no thumbnail impressions or impression
# click-through rate (developers.google.com/youtube/analytics/metrics lists only annotation, card and ad impressions),
# so those two numbers are entered by hand: `python tools/retro.py set <slug> <video> --impressions N --ctr 4.2`.
AGES = [("48h", 2), ("7d", 7), ("28d", 28)]
TOTALS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes,comments,shares"
PUB_KEYS = ("published_at", "uploaded_at", "upload_time", "published", "uploaded", "publish_at_utc")


def vm_dir(slug: str) -> Path:
    return channels.get(slug).dir / "ops" / "video-metrics"


def vm_load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def vm_save(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    tmp.replace(path)


def parse_time(v) -> datetime | None:
    if not v:
        return None
    s = str(v).replace("Z", "").replace("T", " ")[:19]
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def published_items(slug: str) -> list[dict]:
    """Every long video (state.json youtube_id) and Short (shorts/shorts.json youtube_id) of the channel with a YouTube id."""
    out = []
    for vd in sorted((channels.get(slug).dir / "videos").glob("*/")):
        st = vm_load(vd / "state.json")
        if st.get("youtube_id"):
            t = next((parse_time(st[k]) for k in PUB_KEYS if parse_time(st.get(k))), None) or \
                datetime.utcfromtimestamp((vd / "state.json").stat().st_mtime)
            out.append({"video": vd.name, "short": None, "kind": "long", "youtube_id": st["youtube_id"], "published": t})
        for sh in (vm_load(vd / "shorts" / "shorts.json").get("shorts") or []):
            if sh.get("youtube_id"):
                t = parse_time(sh.get("publish_at_utc")) or parse_time(sh.get("uploaded")) or datetime.utcnow()
                out.append({"video": vd.name, "short": sh.get("id"), "kind": "short", "youtube_id": sh["youtube_id"], "published": t})
    return out


def due_age(published: datetime, taken, now: datetime | None = None) -> str | None:
    """The latest age whose time has come and that has no snapshot yet (None: nothing due)."""
    days = ((now or datetime.utcnow()) - published).total_seconds() / 86400
    due = [a for a, d in AGES if days >= d and a not in taken]
    return due[-1] if due else None


def fetch_video(ya, item: dict, age: str, today: date | None = None) -> dict:
    """One snapshot from the Analytics API. `ya` is a youtubeAnalytics v2 service (or a fake with the same .reports().query())."""
    today = today or date.today()
    start, vid = item["published"].date(), item["youtube_id"]
    common = dict(ids="channel==MINE", startDate=f"{start}", endDate=f"{today}")
    snap = {"age": age, "taken": datetime.now().isoformat(timespec="minutes"), "start": f"{start}", "end": f"{today}", "errors": {}}

    def q(**kw):
        return ya.reports().query(**common, **kw).execute()
    try:
        r = q(metrics=TOTALS, filters=f"video=={vid}")
        snap["totals"] = dict(zip(TOTALS.split(","), (r.get("rows") or [[]])[0]))
    except Exception as e:
        snap["errors"]["totals"] = str(e)[:200]
    try:
        r = q(metrics="audienceWatchRatio,relativeRetentionPerformance", dimensions="elapsedVideoTimeRatio",
              filters=f"video=={vid};audienceType==ORGANIC")
        snap["retention"] = [list(x) for x in r.get("rows", [])]
    except Exception as e:
        snap["errors"]["retention"] = str(e)[:200]
    try:
        r = q(metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", filters=f"video=={vid}", sort="-views")
        snap["traffic"] = [{"source": x[0], "views": x[1], "minutes": x[2]} for x in r.get("rows", [])]
    except Exception as e:
        snap["errors"]["traffic"] = str(e)[:200]
    if item["kind"] == "short":
        try:
            r = q(metrics="engagedViews", filters=f"video=={vid}")
            snap["engaged_views"] = (r.get("rows") or [[None]])[0][0]
        except Exception as e:
            snap["errors"]["engagedViews"] = str(e)[:200]
    if not snap["errors"]:
        del snap["errors"]
    return snap


def take_snapshot(ya, slug: str, item: dict, age: str, out_dir: Path | None = None) -> str:
    p = (out_dir or vm_dir(slug)) / f"{item['youtube_id']}.json"
    data = vm_load(p) or {"slug": slug, "video": item["video"], "short": item["short"], "kind": item["kind"],
                          "youtube_id": item["youtube_id"], "published": item["published"].isoformat(timespec="minutes"),
                          "duration_s": None, "snapshots": {}, "manual": {}}
    if age in data["snapshots"]:
        return f"{item['youtube_id']}: {age} snapshot already taken, kept"
    data["snapshots"][age] = fetch_video(ya, item, age)
    vm_save(p, data)
    try:
        from pipeline import events
        events.emit("task", "ok", channel=slug, video=item["video"], title=f"video metrics {age} {item['youtube_id']}")
    except Exception:
        pass
    return f"{item['youtube_id']} ({item['video']}): {age} snapshot saved"


def _analytics_service(slug: str):
    """The Analytics service, or None (with the one-line message printed) when the read-only sign-in is missing."""
    try:
        c = creds(slug)
    except Exception as e:
        c, why = None, str(e)[:80]
    if not c:
        print(f"analytics sign-in missing for {slug} (token-analytics-{slug}.json): run `python tools/research/metrics.py auth {slug}`")
        return None
    from googleapiclient.discovery import build
    return build("youtubeAnalytics", "v2", credentials=c)


def cmd_video(slug: str, folder: str, age: str = "auto") -> int:
    short = None
    if ":" in folder:
        folder, short = folder.split(":", 1)
    items = [i for i in published_items(slug) if i["video"] == folder and i["short"] == short]
    ya = _analytics_service(slug)
    if ya is None:
        return 0
    if not items:
        print(f"{slug}/{folder}: no youtube_id yet (state.json), nothing to read")
        return 0
    it = items[0]
    have = vm_load(vm_dir(slug) / f"{it['youtube_id']}.json").get("snapshots", {})
    a = due_age(it["published"], have) if age == "auto" else age
    if not a:
        print(f"{slug}/{folder}: no snapshot due")
        return 0
    print(take_snapshot(ya, slug, it, a))
    return 0


def cmd_videos(slug: str) -> int:
    ya = _analytics_service(slug)
    if ya is None:
        return 0
    n = 0
    for it in published_items(slug):
        have = vm_load(vm_dir(slug) / f"{it['youtube_id']}.json").get("snapshots", {})
        a = due_age(it["published"], have)
        if a:
            try:
                print(take_snapshot(ya, slug, it, a))
                n += 1
            except Exception as e:
                print(f"{it['youtube_id']}: failed: {str(e)[:120]}")
    print(f"{slug}: {n} snapshot(s) taken")
    return 0


def main(a: list[str]):
    if len(a) == 2 and a[0] == "auth":
        print("signed in" if creds(a[1], interactive=True) else "sign-in failed")
    elif a and a[0] == "video" and len(a) in (3, 5) and (len(a) == 3 or a[3] == "--age"):
        sys.exit(cmd_video(a[1], a[2], a[4] if len(a) == 5 else "auto"))
    elif len(a) == 2 and a[0] == "videos":
        sys.exit(cmd_videos(a[1]))
    elif len(a) == 2 and a[0] == "sprint":
        print(sprint(a[1]))
    elif len(a) == 2 and a[0] == "--channel":
        r = collect(a[1])
        print(json.dumps({k: (v if k != "youtube" else {kk: vv for kk, vv in v.items() if kk not in ("public_videos", "videos_28d")})
                          for k, v in r.items()}, ensure_ascii=False))
        print(sprint(a[1]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

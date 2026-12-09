"""Public, read-only trend sources for the radar (tools/research/radar.py). No logins, no personal data.

Each fetcher returns plain dicts and never raises: a source that fails returns [] and records the error in ERRORS, so
one broken site never stops the radar.

  youtube_channel(url, n)   recent uploads of a public channel via yt-dlp (views, duration, title); no API key needed
  yt_suggest(q)             YouTube search autocomplete phrases
  wiki_top(day)             most-read English Wikipedia articles for a day
  wiki_series(title, days)  daily pageviews for one article
  trends_rss(geo)           Google Trends daily trending searches (with approximate traffic)
  news_rss(q, days)         Google News headlines for a query
  hn_front()                Hacker News front page (points, comments)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) trend-research/1.0"}
ERRORS: list[str] = []
YTDLP = str(ROOT / ".venv" / "bin" / "yt-dlp")


def _get(url: str, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=20, **kw)
        r.raise_for_status()
        return r
    except Exception as e:
        ERRORS.append(f"{url.split('?')[0]}: {e}")
        return None


def youtube_channel(url: str, n: int = 30) -> dict:
    """{'channel', 'url', 'videos': [{title, views, duration, url, pos}]}; pos 0 = newest."""
    tab = url.rstrip("/") + ("" if url.rstrip("/").endswith(("/videos", "/shorts")) else "/videos")
    try:
        p = subprocess.run([YTDLP, "--flat-playlist", "-J", "--playlist-end", str(n), tab],
                           capture_output=True, text=True, timeout=120)
        d = json.loads(p.stdout or "null")
        if not isinstance(d, dict):
            raise ValueError((p.stderr.strip().splitlines() or ["no output"])[-1][:200])
    except Exception as e:
        ERRORS.append(f"yt-dlp {url}: {e}")
        return {"channel": url, "url": url, "videos": []}
    vids = [{"title": e.get("title") or "", "views": e.get("view_count") or 0, "duration": e.get("duration") or 0,
             "url": e.get("url") or f"https://youtu.be/{e.get('id')}", "pos": i}
            for i, e in enumerate(d.get("entries") or []) if e.get("view_count")]
    return {"channel": d.get("channel") or d.get("title") or url, "url": url, "videos": vids}


def yt_suggest(q: str) -> list[str]:
    r = _get("https://suggestqueries.google.com/complete/search", params={"client": "firefox", "ds": "yt", "q": q})
    try:
        return r.json()[1] if r else []
    except ValueError:
        return []


SKIP_WIKI = re.compile(r"^(Main_Page|Special:|Wikipedia:|Portal:|File:|Help:|Talk:|User:|Template:|Category:|Deaths_in|\d{4}_in_|List_of)")


def wiki_top(day: date | None = None, limit: int = 300) -> list[dict]:
    day = day or date.today() - timedelta(days=1)
    r = _get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{day:%Y/%m/%d}")
    if not r:
        return []
    arts = r.json()["items"][0]["articles"]
    return [{"title": a["article"].replace("_", " "), "views": a["views"], "rank": a["rank"]}
            for a in arts if not SKIP_WIKI.match(a["article"])][:limit]


def wiki_series(title: str, days: int = 90) -> list[int]:
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=days - 1)
    t = urllib.parse.quote(title.replace(" ", "_"), safe="")
    r = _get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{t}/daily/"
             f"{start:%Y%m%d}/{end:%Y%m%d}")
    return [i["views"] for i in r.json().get("items", [])] if r else []


def _rss(url: str, params: dict | None = None) -> list[ET.Element]:
    r = _get(url, params=params)
    if not r:
        return []
    try:
        return ET.fromstring(r.content).findall(".//item")
    except ET.ParseError as e:
        ERRORS.append(f"{url}: {e}")
        return []


def trends_rss(geo: str = "US") -> list[dict]:
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in _rss("https://trends.google.com/trending/rss", {"geo": geo}):
        traffic = (it.findtext("ht:approx_traffic", "", ns) or "").replace(",", "").replace("+", "")
        mult = 1000 if traffic.upper().endswith("K") else 1_000_000 if traffic.upper().endswith("M") else 1
        try:
            n = int(float(traffic.rstrip("KkMm")) * mult)
        except ValueError:
            n = 0
        out.append({"title": it.findtext("title", ""), "traffic": n, "geo": geo,
                    "news": [x.findtext("ht:news_item_title", "", ns) for x in it.findall("ht:news_item", ns)][:3]})
    return out


def news_rss(q: str, days: int = 3) -> list[dict]:
    items = _rss("https://news.google.com/rss/search", {"q": f"{q} when:{days}d", "hl": "en-US", "gl": "US", "ceid": "US:en"})
    return [{"title": it.findtext("title", ""), "url": it.findtext("link", ""), "date": it.findtext("pubDate", "")} for it in items]


def hn_front() -> list[dict]:
    r = _get("https://hn.algolia.com/api/v1/search", params={"tags": "front_page", "hitsPerPage": 40})
    if not r:
        return []
    return [{"title": h.get("title", ""), "points": h.get("points") or 0, "comments": h.get("num_comments") or 0,
             "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"} for h in r.json().get("hits", [])]


if __name__ == "__main__":  # quick probe: python tools/research/sources.py
    print(len(wiki_top()), "wiki", len(trends_rss()), "trends", len(hn_front()), "hn", yt_suggest("nvidia")[:3], file=sys.stderr)
    print("\n".join(ERRORS) or "all sources ok", file=sys.stderr)

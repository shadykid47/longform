#!/usr/bin/env python3
"""Trend radar: evidence for topic picks, Shorts hooks and news pegs, per channel.

  python tools/research/radar.py --channel mark2market [--quick] [--dry-run]

Reads the `research:` block of channels/<slug>/channel.yaml:
  competitors: [channel URLs]   recent uploads ranked by views / that channel's median (outlier multiple)
  keywords:    [terms]          niche terms: relevance filter, news volume, autocomplete phrasing
  wiki_seeds:  [article titles] pageview spike checks (today vs the prior 30-day median)
  trends_geo:  [US, IN]         Google Trends daily searches, kept when they match the niche
  hn: true                      Hacker News front page, kept when it matches the niche
  exclude:    [words]          drop timely items whose title/detail contains any of these (false matches)
  news: true                    Google News headlines per keyword (off for evergreen niches)
  suggest:    [phrases]      YouTube autocomplete seeds (default: keywords longer than 5 letters)
  min_outlier: 2.0

Writes channels/<slug>/research/radar-YYYY-MM-DD.{json,md} (skipped with --dry-run). --quick skips the slow parts
(competitor scan and search-supply checks) for the daily news-peg pass. The radar collects evidence; Claude judges it
when writing topic-proposals.json or radar Shorts (see docs/growth-playbook.md).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sources as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def fit(text: str, terms: list[str]) -> list[str]:
    t = text.lower()
    return [k for k in terms if re.search(r"(?<![a-z0-9])" + re.escape(k.lower()) + r"(?![a-z0-9])", t)]


def outliers(competitors: list[str], min_mult: float) -> tuple[list[dict], list[str]]:
    with ThreadPoolExecutor(3) as ex:
        chans = list(ex.map(lambda u: S.youtube_channel(u, 30), competitors))
    out, notes = [], []
    for c in chans:
        longs = [v for v in c["videos"] if v["duration"] > 180]
        if len(longs) < 6:
            notes.append(f"{c['channel']}: only {len(longs)} long videos readable; skipped")
            continue
        med = statistics.median(v["views"] for v in longs)
        for v in longs:
            m = v["views"] / med if med else 0
            if m >= min_mult:
                out.append({**v, "channel": c["channel"], "median": int(med), "multiple": round(m, 1),
                            "fresh": v["pos"] < 10})
    out.sort(key=lambda v: (v["fresh"], v["multiple"]), reverse=True)
    return out, notes


def spike(title: str) -> dict | None:
    s = S.wiki_series(title, 45)
    if len(s) < 15:
        return None
    base = statistics.median(s[:-3]) or 1
    return {"title": title, "yesterday": s[-1], "base": int(base), "ratio": round(s[-1] / base, 1)}


def supply(query: str) -> dict:
    """Top-10 YouTube search results for a query: how crowded the topic already is."""
    try:
        out = subprocess.run([S.YTDLP, "--flat-playlist", "-J", f"ytsearch10:{query}"], capture_output=True, text=True,
                             timeout=90).stdout
        es = [e for e in json.loads(out).get("entries", []) if e.get("view_count")]
    except Exception as e:
        S.ERRORS.append(f"ytsearch {query}: {e}")
        return {}
    big = [e for e in es if e["view_count"] >= 500_000 and (e.get("duration") or 0) > 480]
    return {"results": len(es), "big_long_videos": len(big), "top_views": max((e["view_count"] for e in es), default=0),
            "top": [f"{e.get('title', '')[:70]} ({e['view_count']:,})" for e in es[:3]]}


def lg(x: float) -> float:
    return math.log10(max(x, 1))


def run(slug: str, quick: bool) -> dict:
    cfg = yaml.safe_load((ROOT / "channels" / slug / "channel.yaml").read_text())
    r = cfg.get("research") or {}
    terms = r.get("keywords", [])
    if not terms:
        sys.exit(f"channels/{slug}/channel.yaml has no research.keywords")
    res: dict = {"channel": slug, "date": f"{date.today()}", "quick": quick}

    # proven formats: competitor outliers
    if not quick and r.get("competitors"):
        res["outliers"], res["outlier_notes"] = outliers(r["competitors"], float(r.get("min_outlier", 2.0)))

    # timely signals that match the niche
    timely = []
    for geo in r.get("trends_geo", ["US"]):
        for t in S.trends_rss(geo):
            hits = fit(t["title"] + " " + " ".join(t["news"]), terms)
            if hits:
                q = t["title"] if fit(t["title"], terms) else f"{hits[0]} {t['title']}"
                timely.append({"source": f"google-trends-{geo}", "title": t["title"], "query": q, "demand": t["traffic"],
                               "detail": "; ".join(t["news"][:2]), "fit": hits})
    if r.get("hn"):
        for h in S.hn_front():
            hits = fit(h["title"], terms)
            if hits:
                timely.append({"source": "hacker-news", "title": h["title"], "demand": h["points"],
                               "detail": f"{h['points']} points, {h['comments']} comments", "fit": hits, "url": h["url"]})
    wiki_titles = set(r.get("wiki_seeds", []))
    for a in S.wiki_top():
        if fit(a["title"], terms):
            wiki_titles.add(a["title"])
    with ThreadPoolExecutor(6) as ex:
        spikes = [s for s in ex.map(spike, sorted(wiki_titles)) if s]
    for s in spikes:
        if s["ratio"] >= 1.8 or s["yesterday"] >= 50_000:
            timely.append({"source": "wikipedia", "title": s["title"], "demand": s["yesterday"],
                           "detail": f"{s['yesterday']:,} views yesterday, {s['ratio']}× its 6-week median", "fit": fit(s["title"], terms) or ["seed"],
                           "ratio": s["ratio"]})
    res["wiki"] = sorted(spikes, key=lambda s: s["ratio"], reverse=True)

    # news volume per keyword (3 days) and autocomplete phrasing
    with ThreadPoolExecutor(6) as ex:
        news = dict(zip(terms, ex.map(lambda k: S.news_rss(k, 3), terms))) if r.get("news", True) else {}
        seeds = r.get("suggest") or [k for k in terms if len(k) > 5]
        sugg = dict(zip(seeds, ex.map(S.yt_suggest, seeds)))
    res["headlines"] = [{"keyword": k, "headlines": [n["title"] for n in v[:4]]} for k, v in news.items() if v]
    res["autocomplete"] = {k: v for k, v in sugg.items() if v}

    excl = [x.lower() for x in r.get("exclude", [])]
    timely = [t for t in timely if not any(x in (t["title"] + " " + t.get("detail", "")).lower() for x in excl)]
    # rank timely items: demand (log), niche fit, spike
    for t in timely:
        t["score"] = round(lg(t["demand"]) + 1.5 * len(t["fit"]) + min(t.get("ratio", 1), 10) / 2, 2)
    timely.sort(key=lambda t: t["score"], reverse=True)
    res["timely"] = timely[:25]

    # how crowded the top candidates already are on YouTube
    if not quick:
        cands = [t.get("query", t["title"]) for t in res["timely"][:5]] + [o["title"] for o in res.get("outliers", [])[:3]]
        with ThreadPoolExecutor(4) as ex:
            res["supply"] = dict(zip(cands, ex.map(supply, cands)))
    res["errors"] = S.ERRORS
    return res


def to_md(res: dict) -> str:
    L = [f"# Trend radar: {res['channel']} · {res['date']}{' (quick)' if res['quick'] else ''}", "",
         "Evidence only. Multiples are views ÷ that channel's own median; a title formula is not proof of why it worked.", ""]
    if res.get("outliers"):
        L += ["## Proven formats: competitor outliers (≥ min multiple)", "", "| × | Views | Channel | Title | New |", "|---|---|---|---|---|"]
        L += [f"| {o['multiple']} | {o['views']:,} | {o['channel']} | [{o['title']}]({o['url']}) | {'✓' if o['fresh'] else ''} |"
              for o in res["outliers"][:20]]
        L += [f"- {n}" for n in res.get("outlier_notes", [])] + [""]
    L += ["## Timely now (niche matches)", ""]
    L += [f"- **{t['title']}** · {t['source']} · {t['detail']} · fit: {', '.join(t['fit'])} · score {t['score']}" for t in res["timely"]] or ["- nothing in the niche today"]
    if res["headlines"]:
        L += ["", "## Headlines, last 3 days (Google News)", ""]
        L += [f"- {n['keyword']}: " + " | ".join(n["headlines"][:3]) for n in res["headlines"]]
    if res.get("supply"):
        L += ["", "## How crowded on YouTube (top-10 search)", ""]
        L += [f"- {q}: {s.get('big_long_videos', '?')} long videos over 500k views; top {s.get('top_views', 0):,}" for q, s in res["supply"].items() if s]
    L += ["", "## Search phrasing (YouTube autocomplete)", ""]
    L += [f"- {k}: " + "; ".join(v[:6]) for k, v in res["autocomplete"].items()]
    if res["errors"]:
        L += ["", "## Sources that failed", ""] + [f"- {e}" for e in res["errors"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    res = run(a.channel, a.quick)
    md = to_md(res)
    if a.dry_run:
        print(md)
        return
    d = ROOT / "channels" / a.channel / "research"
    d.mkdir(exist_ok=True)
    stem = f"radar-{res['date']}" + ("-quick" if a.quick else "")
    (d / f"{stem}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    (d / f"{stem}.md").write_text(md)
    (d / ("latest-quick.md" if a.quick else "latest.md")).write_text(md)  # deep (weekly) vs quick (daily news pegs)
    print(f"wrote channels/{a.channel}/research/{stem}.md ({len(res.get('outliers', []))} outliers, {len(res['timely'])} timely)")


if __name__ == "__main__":
    main()

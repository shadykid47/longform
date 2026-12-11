"""The dashboard's Music page (`music` block): the track catalog, the libraries it comes from, and what each live channel
is short of. Used by tools/dashboard/build.py. Reads assets/music/catalog.json and sources.yaml only: no audio decoding.
Read-only: approving, tagging and re-indexing go through tools/dashboard/server.py -> tools/actions.py.
Audio is served by server.py (/api/music?id=<track id>).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

BANDS = {"low": (0, .35), "mid": (.35, .65), "high": (.65, 1.01)}   # same cut points as `tools/music.py gaps`
MAX_CURVE = 60


def downsample(curve, n: int = MAX_CURVE) -> list:
    curve = list(curve or [])
    if len(curve) <= n:
        return curve
    out = []
    for i in range(n):   # mean of each slice, so peaks and shape survive
        a, b = i * len(curve) // n, max(i * len(curve) // n + 1, (i + 1) * len(curve) // n)
        out.append(round(sum(curve[a:b]) / (b - a), 3))
    return out


def collect(channels) -> dict:
    from pipeline import music as M
    cat, srcs = M.load(), M.sources()
    live = [c for c in channels if getattr(c, "status", "") == "live"]
    rules = {c.slug: M.channel_rules(c.slug) for c in live}

    def allowed(t, slug):   # cleared for the channel and the channel's bible allows the source (status ignored)
        allow = rules[slug].get("sources")
        return M.cleared(t, slug, srcs) and (not allow or t.get("source") in allow)

    tracks = []
    for t in cat["tracks"]:
        o = {k: v for k, v in t.items() if not k.startswith("_")}
        o["energy_curve"] = downsample(t.get("energy_curve"))
        o["cleared_for"] = [c.slug for c in live if allowed(t, c.slug)]
        tracks.append(o)

    sources = [{"id": k, "name": v.get("name", k), "licence": v.get("licence", ""), "cleared_channels": v.get("cleared_channels", []),
                "credit_required": bool(v.get("credit_required")), "fetch": v.get("fetch", ""), "url": v.get("url", ""),
                "notes": v.get("notes", "")} for k, v in srcs.items() if isinstance(v, dict)]

    per = []
    all_moods = sorted({m for t in cat["tracks"] for m in t.get("moods", [])})
    for c in live:
        pool = M.usable(c.slug, "bed", cat)
        moods = rules[c.slug].get("moods") or all_moods
        gaps = {}
        for m in moods:
            gaps[m] = {b: sum(1 for t in pool if m in t.get("moods", []) and lo <= (t.get("energy") or 0) < hi)
                       for b, (lo, hi) in BANDS.items()}
        per.append({"slug": c.slug, "name": c.name, "usable": len(pool), "gaps": gaps})

    counts = {}
    for t in cat["tracks"]:
        counts[t.get("status", "pending")] = counts.get(t.get("status", "pending"), 0) + 1
    return {"tracks": tracks, "sources": sources, "channels": per, "moods": all_moods, "counts": counts,
            "inbox": "assets/music/inbox/<source>/"}

"""Generated background music: ACE-Step 1.5 (MIT code and weights) on the RunPod GPU pod, through the render queue.

  need ──> caption()  ──> request() ──> render-queue job "music:gen" (needs gpu: RunPod only)
                                          └─ on the pod: tools/musicgen_pod.sh  (installs ACE-Step once per pod)
                                                └─ tools/musicgen_ace.py      (ACE-Step's own venv: generates the takes)
           assets/music/inbox/generated/<name>.mp3 + <name>.json (prompt, seed, model, moods, tags)
                                          └─ pulled back; tools/renderq_worker.after() runs music.index():
                                             the takes enter the catalog as pending, source "generated"

Nothing is used until the owner approves a take on the dashboard (Music). When no GPU worker is up the job waits in the
queue; nothing falls back to an uncleared track.

  python tools/music.py generate <channel> --mood tense --energy rising --feel "war drums, low strings" [--seconds 90] [--n 3]
  python tools/music.py generate <channel> --gaps [--max 4]     one request per empty mood x energy cell
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from pipeline import music

OUT = music.MDIR / "inbox" / "generated"
KIND = "music:gen"
MODEL = {"dit": "acestep-v15-turbo", "lm": "acestep-5Hz-lm-1.7B", "repo": "https://github.com/ACE-Music/ACE-Step-1.5",
         "pin": "ca1e85fe9430179831e6bc6be790c332190a3866"}
BPM = {"low": 70, "calm": 70, "mid": 95, "medium": 95, "high": 120, "intense": 132, "rising": 92, "falling": 84}
ENERGY_WORDS = {"low": "sparse, restrained, soft dynamics", "mid": "steady pulse, moderate intensity",
                "high": "driving rhythm, intense, powerful", "rising": "slow build that grows in intensity",
                "falling": "starts full and settles into calm", "calm": "sparse, restrained, soft dynamics",
                "intense": "relentless, powerful"}


def caption(need, slug: str = "") -> tuple[str, int | None]:
    """ACE-Step caption + BPM for a need. The channel's `prefer` words colour it; it is always an instrumental bed
    for narration (no vocals, no lead melody fighting the voice)."""
    n = music.norm_need(need)
    moods = n.get("mood") or []
    e = n.get("energy")
    if isinstance(e, (int, float)):
        e = "low" if e < 0.35 else "high" if e > 0.65 else "mid"
    prefer = (music.channel_rules(slug).get("prefer") or [])[:4] if slug else []
    parts = ["instrumental documentary underscore"] + [f"{m} mood" for m in moods]
    if n.get("feel"):
        parts.append(str(n["feel"]))
    if e and e in ENERGY_WORDS:
        parts.append(ENERGY_WORDS[e])
    parts += prefer
    parts += ["cinematic", "no vocals", "background music that sits under a narrator", "even level, loopable"]
    seen, out = set(), []
    for p in parts:
        k = p.lower().strip()
        if k and k not in seen:
            seen.add(k); out.append(p.strip())
    return ", ".join(out), BPM.get(str(e).lower()) if e else None


def request(slug: str, needs: list, seconds: float = 90, n: int = 3, title: str = "") -> str:
    """Queue one GPU job that makes `n` takes for each need. Returns the job id."""
    from pipeline import renderq as rq
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%m%d-%H%M%S")
    dup = 1
    while (OUT / f".gen-{stamp}.json").exists():   # 12 Dec 2026: requests in the same second shared one spec file and one job
        stamp, dup = f"{datetime.now():%m%d-%H%M%S}-{dup}", dup + 1
    items = []
    for k, need in enumerate(needs):
        cap, bpm = caption(need, slug)
        nn = music.norm_need(need)
        label = "-".join((nn.get("mood") or ["bed"])[:2] + ([str(nn["energy"])] if nn.get("energy") else []))
        items.append({"name": f"gen-{stamp}-{k:02d}-{music.slugify(label)[:30]}", "caption": cap, "bpm": bpm,
                      "duration": float(max(30, min(240, seconds))), "n": int(max(1, min(4, n))), "need": nn,
                      "channel": slug})
    spec = OUT / f".gen-{stamp}.json"
    spec.write_text(json.dumps({"model": MODEL, "items": items}, indent=1), encoding="utf-8")
    rel = str(spec.relative_to(music.ROOT))
    what = "; ".join(i["caption"].split(", ")[1] if ", " in i["caption"] else i["caption"] for i in items)[:80]
    return rq.submit(channel=slug, video=f"music-{stamp}", kind=KIND, level=3,
                     title=title or f"Generate music ({len(items)}×{items[0]['n']}): {what}",
                     argv=["bash", "tools/musicgen_pod.sh", rel],
                     meta={"needs": ["gpu"], "remote_ok": True, "parts": [], "spec": rel, "via": "music"})


def gap_needs(slug: str, limit: int = 4) -> list:
    """Needs for the emptiest mood x energy cells of this channel (fewer than 2 usable tracks)."""
    pool = music.usable(slug)
    moods = music.channel_rules(slug).get("moods") or sorted({m for t in pool for m in t.get("moods", [])})
    bands = {"low": (0, .35), "mid": (.35, .65), "high": (.65, 1.01)}
    cells = []
    for m in moods:
        for b, (lo, hi) in bands.items():
            k = sum(1 for t in pool if m in t.get("moods", []) and lo <= (t.get("energy") or 0) < hi)
            if k < 2:
                cells.append((k, m, b))
    cells.sort()
    return [{"mood": [m], "energy": b} for _, m, b in cells[:limit]]


def sidecar(item: dict, k: int, seed, out_caption: str = "") -> dict:
    """The catalog words for one take (written next to the mp3 on the pod; music.index() reads it)."""
    nn = item["need"]
    feel = [w.strip() for w in re.split(r"[,;]", str(nn.get("feel", ""))) if w.strip()]
    title = " ".join((nn.get("mood") or ["bed"])[:2]).title() + (f" ({feel[0]})" if feel else "") + f" #{k + 1}"
    return {"title": title, "artist": "ACE-Step 1.5 (generated)", "moods": list(nn.get("mood") or []),
            "tags": feel + ["generated"], "description": out_caption or item["caption"], "credit": "none",
            "prompt": item["caption"], "seed": seed, "model": f"{MODEL['dit']} + {MODEL['lm']} @ {MODEL['pin'][:8]}",
            "generated_for": item.get("channel", "")}

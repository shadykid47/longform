#!/usr/bin/env python3
"""Sync QA report: does the picture show what the narration says, when it says it?

Input: a data dir written by tools/qa_sync/collect.mjs (per chapter: acts, build events, caption keywords and the
on-screen text every 0.5 s, read from the renderer itself) plus the video's scenes/chNN.json (word times).
Output: <out>/report.md and <out>/report.json.

Checks, per chapter and for the whole video:
  coverage   each key term the narration speaks (numbers, names: the caption's highlighted keywords) is on screen
             within -1 s .. +3 s of being spoken (captions, HUD, chips, source pills and stamps don't count)
  stray      numbers on screen that are not spoken within +-12 s (possible wrong or unexplained figures)
  generic    runtime on generic, non-designed stock / text-card scenes
  dead       stretches over 8 s with no build event (nothing moves on cue)
  holds      single scenes longer than 12 s that are not hand-designed

  python tools/qa_sync/report.py <video folder> <data dir> <out dir>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CONTENT_SKIP = ("sub", "hud", "src", "photo-credit", "stamp")
FURNITURE = re.compile(r"^(EXHIBIT\b|ACT\b|ACT \d|ILLUSTRATION\b)")   # editorial chips that name no content
UNITS = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12, "bn": 1e9}
ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                   "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}


def spoken_numbers(text: str) -> list[float]:
    """Numbers in spoken or written form: 'twenty-nine point three billion', '$29.3B', '2025', '40%'."""
    out = []
    t = text.lower().replace(",", "")
    for m in re.finditer(r"\$?(\d+(?:\.\d+)?)\s*(%|percent|thousand|million|billion|trillion|bn|[kmbt]\b)?", t):
        v = float(m.group(1))
        u = (m.group(2) or "").strip()
        out.append(v * UNITS[u] if u in UNITS else v)
    toks = re.findall(r"[a-z]+", t.replace("-", " "))
    i = 0
    while i < len(toks):
        w = toks[i]
        if w in ONES or w in TENS or w in ("hundred",):
            val, cur, j, frac = 0.0, 0.0, i, None
            while j < len(toks):
                x = toks[j]
                if x in ONES and frac is None:
                    cur += ONES[x]
                elif x in TENS and frac is None:
                    cur += TENS[x]
                elif x == "hundred":
                    cur = (cur or 1) * 100
                elif x == "point" and frac is None and j + 1 < len(toks) and toks[j + 1] in ONES:
                    frac = ""
                elif frac is not None and x in ONES and ONES[x] < 10:
                    frac += str(ONES[x])
                elif x in ("thousand", "million", "billion", "trillion"):
                    if frac:
                        cur = cur + float("0." + frac); frac = None
                    val += (cur or 1) * UNITS[x]; cur = 0
                elif x == "and" and j + 1 < len(toks) and (toks[j + 1] in ONES or toks[j + 1] in TENS):
                    pass
                else:
                    break
                j += 1
            if frac:
                cur += float("0." + frac)
            v = val + cur
            if j > i and (v >= 10 or (j < len(toks) and toks[j] in ("percent", "dollars", "cents"))):
                out.append(v)
            i = max(j, i + 1)
        else:
            i += 1
    return out


def mantissas(v: float) -> set:
    """Ways a value can appear on screen: 29.3e9 -> {29.3e9, 29.3}; 2025 -> {2025}."""
    s = {round(v, 2)}
    for u in (1e3, 1e6, 1e9, 1e12):
        if v >= u:
            s.add(round(v / u, 2))
    return s


def screen_numbers(text: str) -> set:
    s = set()
    for v in spoken_numbers(text):
        s |= mantissas(v)
    return s


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9$%.]+", " ", s.lower()).strip()


def scene_texts(sc: dict) -> list[str]:
    """What a generic renderer puts on screen for a scene (flat paper exhibits don't report text to TEXTS)."""
    out = []
    if sc["type"] in ("title", "text_card", "map"):
        out.append(str(sc.get("prompt") or ""))
    st = sc.get("stat") or {}
    out += [str(st.get("value") or ""), str(st.get("label") or "")]
    ch = sc.get("chart") or {}
    out += [str(ch.get("title") or "")] + [str(x) for x in ch.get("x") or []] + [f"{y} {ch.get('unit') or ''}" for y in ch.get("y") or []]
    out += [str(a[1]) for a in ch.get("annotations") or [] if len(a) > 1]
    qu = sc.get("quote") or {}
    out += [str(qu.get("text") or ""), str(qu.get("who") or "")]
    return [x for x in out if x.strip()]


def chapter(scenes: list, d: dict) -> dict:
    by_id = {sc["id"]: sc for sc in scenes}
    flat = [(a["t0"], a["t1"], scene_texts(by_id[a["id"]])) for a in d["acts"] if not a["designed"] and a["id"] in by_id]
    keep = lambda i, x: i.split(":")[0] not in CONTENT_SKIP and not (i.startswith("chip:") and FURNITURE.match(x))
    samples = [(t, [x for i, x in tx if keep(i, x)] + [x for t0, t1, xs in flat if t0 <= t < t1 for x in xs])
               for t, tx in d["samples"]]

    def on_screen(t0, t1):
        return [x for t, xs in samples if t0 <= t <= t1 for x in xs]

    src = [(t, [x for i, x in tx if i.split(":")[0] == "src"]) for t, tx in d["samples"]]
    terms, hits = [], 0
    caps = d.get("caps") or []
    # a spoken number can run across two captions ("two hundred and" / "eight point seven billion"): join them
    numw = set(ONES) | set(TENS) | {"hundred", "and", "point", "thousand", "million", "billion", "trillion", "a"}
    last = lambda x: (re.findall(r"[a-z-]+", x.lower()) or [""])[-1].split("-")[-1]
    joined, cont = [c["text"] for c in caps], [False] * len(caps)
    for j in range(len(caps) - 1):
        if last(caps[j]["text"]) in numw and re.match(r"\W*[a-z-]+", caps[j + 1]["text"].lower()) and \
                re.match(r"\W*([a-z]+)", caps[j + 1]["text"].lower()).group(1).split("-")[0] in numw | {"percent", "dollars"}:
            joined[j] = caps[j]["text"] + " " + caps[j + 1]["text"]; cont[j + 1] = True
    for ci, c in enumerate(caps):
        words = []
        for part, col in c.get("parts") or []:
            if col:
                words += [x for x in re.split(r",\s*|\s+and\s+|\s+or\s+", part)]
        # numbers: every figure in the spoken line (captions only highlight some of them); names: the highlighted words
        line_nums = [] if cont[ci] else [n for n in spoken_numbers(joined[ci]) if n >= 10 or re.search(r"[$%]|percent", joined[ci].lower())]
        if line_nums:
            seen = on_screen(c["t0"] - 1, c["t1"] + 3)
            for n in line_nums:
                ok = any(mantissas(n) & screen_numbers(x) for x in seen)
                hits += ok
                terms.append({"t": round(c["t0"], 1), "term": f"{n:g}", "kind": "number", "shown": ok, "line": c["text"]})
        for w in words:
            if re.search(r"\d", w) or spoken_numbers(w):
                continue
            w = re.sub(r"[’']s\b", "", w.strip(" ,.;:!?\"'’“”()"))
            if len(w) < 2 or w.lower() in ("ai", "ceo"):
                continue
            nums = spoken_numbers(w)
            if nums and max(nums) < 10 and not re.search(r"[$%]|percent|billion|million|trillion", w.lower()):
                continue
            seen = on_screen(c["t0"] - 1, c["t1"] + 3)
            if nums:
                want = set().union(*(mantissas(n) for n in nums))
                ok = any(want & screen_numbers(x) for x in seen)
            else:
                # a name counts as shown when it is on screen, or credited in a SOURCE pill (spoken attribution)
                cred = [x for t, xs in src if c["t0"] - 1 <= t <= c["t1"] + 3 for x in xs]
                ok = any(norm(w) in norm(x) for x in seen + cred)
            hits += ok
            terms.append({"t": round(c["t0"], 1), "term": w, "kind": "number" if nums else "name", "shown": ok,
                          "line": c["text"]})
    spoken_all = []
    for s in scenes:
        for w, t in s.get("words_t") or []:
            spoken_all.append((s["start"] + t, w))
    stray = []
    seen_once = set()
    raw = [(t, [x for i, x in tx if keep(i, x)]) for t, tx in d["samples"]]
    for t, xs in raw:  # renderer-drawn text only: scene-data figures are already checked against the narration
        for x in xs:
            for v in screen_numbers(x):
                if v < 10 or (x, v) in seen_once:
                    continue
                near = " ".join(w for tt, w in spoken_all if abs(tt - t) <= 12)
                said = set().union(*(mantissas(n) for n in spoken_numbers(near))) if near else set()
                if v not in said:
                    seen_once.add((x, v))
                    stray.append({"t": t, "text": x, "value": v})
    acts = d["acts"]
    dur = d["dur"]
    generic = sum(a["t1"] - a["t0"] for a in acts if not a["designed"] and a["type"] in ("stock", "text_card"))
    designed = sum(a["t1"] - a["t0"] for a in acts if a["designed"])
    holds = [{"id": a["id"], "type": a["type"], "secs": round(a["t1"] - a["t0"], 1)} for a in acts
             if not a["designed"] and a["t1"] - a["t0"] > 12]
    evt = sorted(e["t"] for e in d["ev"]) + [dur]
    dead, last = [], 0.0
    for t in evt:
        if t - last > 8:
            dead.append({"from": round(last, 1), "to": round(t, 1), "secs": round(t - last, 1)})
        last = max(last, t)
    return {"dur": dur, "terms": terms, "hits": hits, "stray": stray, "generic_s": generic, "designed_s": designed,
            "holds": holds, "dead": dead, "acts": len(acts)}


def main(vdir: str, data: str, out: str):
    V, D, O = Path(vdir), Path(data), Path(out)
    O.mkdir(parents=True, exist_ok=True)
    res = {}
    for f in sorted(D.glob("ch??.json")):
        scenes = json.loads((V / "scenes" / f.name).read_text())
        res[f.stem] = chapter(scenes, json.loads(f.read_text()))
    tot = {k: sum(r[k] for r in res.values()) for k in ("dur", "hits", "generic_s", "designed_s")}
    nterms = sum(len(r["terms"]) for r in res.values())
    nnum = [t for r in res.values() for t in r["terms"] if t["kind"] == "number"]
    nname = [t for r in res.values() for t in r["terms"] if t["kind"] == "name"]
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "n/a"
    L = [f"# Sync QA: {V.name}", "",
         f"- Runtime {tot['dur'] / 60:.1f} min, {sum(r['acts'] for r in res.values())} shots",
         f"- **Key terms on screen when spoken: {pct(tot['hits'], nterms)}** ({tot['hits']} of {nterms}); "
         f"numbers {pct(sum(t['shown'] for t in nnum), len(nnum))} of {len(nnum)}, names {pct(sum(t['shown'] for t in nname), len(nname))} of {len(nname)}",
         f"- Hand-designed runtime: {pct(tot['designed_s'], tot['dur'])}; generic stock/text-card runtime: {pct(tot['generic_s'], tot['dur'])}",
         f"- Dead stretches (>8 s without a build event): {sum(len(r['dead']) for r in res.values())}, "
         f"{sum(x['secs'] for r in res.values() for x in r['dead']) / 60:.1f} min in total",
         f"- Generic scenes held over 12 s: {sum(len(r['holds']) for r in res.values())}",
         f"- On-screen numbers not spoken within 12 s: {sum(len(r['stray']) for r in res.values())}", "",
         "| Chapter | Min | Terms shown | Designed | Generic | Dead s |", "| --- | --- | --- | --- | --- | --- |"]
    for ch, r in res.items():
        L.append(f"| {ch} | {r['dur'] / 60:.1f} | {pct(r['hits'], len(r['terms']))} ({r['hits']}/{len(r['terms'])}) | "
                 f"{pct(r['designed_s'], r['dur'])} | {pct(r['generic_s'], r['dur'])} | {sum(x['secs'] for x in r['dead']):.0f} |")
    for ch, r in res.items():
        miss = [t for t in r["terms"] if not t["shown"]]
        L += ["", f"## {ch}", ""]
        if miss:
            L.append("Spoken but not on screen:")
            L += [f"- {t['t']:>6} s  **{t['term']}**  ({t['line']})" for t in miss]
        if r["stray"]:
            L.append("On screen but not spoken nearby:")
            L += [f"- {s['t']:>6} s  `{s['text']}`" for s in r["stray"][:15]]
        if r["dead"]:
            L.append("No build event for over 8 s: " + ", ".join(f"{x['from']}–{x['to']} s" for x in r["dead"]))
        if r["holds"]:
            L.append("Generic scenes held long: " + ", ".join(f"{h['id']} ({h['type']}, {h['secs']} s)" for h in r["holds"]))
    (O / "report.md").write_text("\n".join(L) + "\n")
    (O / "report.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("\n".join(L[:12]))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])

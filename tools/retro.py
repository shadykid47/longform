#!/usr/bin/env python3
"""Retro: what the viewers did, mapped back to the script. The feedback loop of docs/handover.md.

  python tools/retro.py <slug> <video>                       write videos/<video>/retro.md (+ retro.json), print a summary
  python tools/retro.py set <slug> <video> --impressions N --ctr 4.2   manual numbers (the API has no impressions/CTR)
  python tools/retro.py learn <slug> <video>                 one dated row per finding into bible/learnings.md, fills the Experiments result
  python tools/retro.py review <slug>                        3+ films with the same finding: write bible/proposals/<date>-<type>.md

Needs the snapshots of tools/research/metrics.py (channels/<slug>/ops/video-metrics/<youtube_id>.json), so it needs the
owner's read-only analytics sign-in. It never edits a bible page: learnings.md is outside tools/direction.py BIBLE_FILES
(appending does not un-approve the playbook) and proposals are separate files for the owner to read.

Core functions take the folders and the recipe as parameters, so tests run on a temp folder without the channel registry.
Retro data (analyze() result, also saved as retro.json):
  {video, slug, kind, duration_s, age, snapshots: [{age, views, minutes, avd_s, avp, subs, likes, comments, shares}],
   hook: {formula, line, ret30, ret60}, experiment: {variable, hypothesis, measure, result} | None,
   dips: [{at, t0, t1, drop, spoken, on_screen}], holds: [{at, t0, t1, change, spoken, on_screen}],
   packaging: {title, thumb_text, thumb_concept, impressions, ctr, source}, traffic: [{source, views, share}],
   findings: [{type, label, text, evidence, action, flag}]}
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "research"))
import metrics  # noqa: E402

AGES = [a for a, _ in metrics.AGES]
SKIP_START_S, SKIP_END_FRAC, WINDOW_S = 20.0, 0.03, 15.0
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def mmss(t: float) -> str:
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def pct(x) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def latest_snapshot(vm: dict) -> dict | None:
    s = vm.get("snapshots") or {}
    for a in reversed(AGES):
        if a in s:
            return s[a]
    return None


def duration_of(vm: dict) -> float | None:
    if vm.get("duration_s"):
        return float(vm["duration_s"])
    t = (latest_snapshot(vm) or {}).get("totals") or {}
    avd, avp = t.get("averageViewDuration"), t.get("averageViewPercentage")
    return round(avd / (avp / 100), 1) if avd and avp else None


def curve(snap: dict) -> list[tuple[float, float]]:
    return sorted((r[0], r[1]) for r in (snap or {}).get("retention", []) if len(r) >= 2 and r[1] is not None)


def retention_at(pts: list[tuple[float, float]], ratio: float) -> float | None:
    if not pts:
        return None
    if ratio <= pts[0][0]:
        return pts[0][1]
    for (r0, w0), (r1, w1) in zip(pts, pts[1:]):
        if r0 <= ratio <= r1:
            return w0 + (w1 - w0) * ((ratio - r0) / (r1 - r0) if r1 > r0 else 0)
    return pts[-1][1]


def find_moves(pts, dur: float, n_dips=5, n_holds=3) -> tuple[list[dict], list[dict]]:
    """Steepest drops and best holds: slope over a sliding window (about WINDOW_S seconds) against the film's median slope.
    Windows starting before 20 s or ending in the last 3 % are ignored; picked windows do not overlap."""
    if len(pts) < 4 or not dur:
        return [], []
    t = [r * dur for r, _ in pts]
    w = [v for _, v in pts]
    step = max(1e-6, statistics.median(b - a for a, b in zip(t, t[1:])))
    k = max(1, round(WINDOW_S / step))
    slope = {i: (w[i + k] - w[i]) / (t[i + k] - t[i]) for i in range(len(pts) - k) if t[i + k] > t[i]}
    if not slope:
        return [], []
    med = statistics.median(slope.values())
    ok = [i for i in slope if t[i] >= SKIP_START_S and pts[i + k][0] <= 1 - SKIP_END_FRAC]
    score = {i: slope[i] - med for i in ok}

    def pick(order, n, keep):
        out = []
        for i in order:
            if not keep(score[i]):
                break
            if all(abs(i - j) > k for j in out):
                out.append(i)
            if len(out) == n:
                break
        return out
    dips = pick(sorted(ok, key=score.get), n_dips, lambda s: s < 0)
    holds = pick(sorted(ok, key=lambda i: -score[i]), n_holds, lambda s: s > 0)

    def row(i, key):
        return {"t0": round(t[i], 1), "t1": round(t[i + k], 1), "at": mmss(t[i]), key: round(w[i] - w[i + k] if key == "drop" else w[i + k] - w[i], 4)}
    return [row(i, "drop") for i in dips], [row(i, "change") for i in holds]


def _pick(items: list, ref, key: str) -> dict:
    """brief.hooks / brief.titles entry named by decision.json (index or name/title text), else the recommended or first."""
    if not items:
        return {}
    if isinstance(ref, int) and 0 <= ref < len(items):
        return items[ref]
    if isinstance(ref, str):
        for it in items:
            if ref in (it.get("name"), it.get(key)):
                return it
    return next((i for i in items if i.get("recommended")), items[0])


def _json(p: Path) -> dict:
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def analyze(d: Path, vm: dict, rec, slug: str = "") -> dict:
    """The retro of one video. d: video folder; vm: its video-metrics file; rec: recipe (spoken_at, on_screen_at)."""
    brief, dec = _json(d / "direction" / "brief.json"), _json(d / "direction" / "decision.json")
    snap = latest_snapshot(vm) or {}
    dur, pts = duration_of(vm), curve(snap)
    out = {"video": d.name, "slug": slug or vm.get("slug", ""), "kind": vm.get("kind", "long"), "duration_s": dur,
           "age": snap.get("age"), "snapshots": [], "dips": [], "holds": [], "findings": []}
    for a in AGES:
        s = (vm.get("snapshots") or {}).get(a)
        if s:
            t = s.get("totals") or {}
            out["snapshots"].append({"age": a, "views": t.get("views"), "minutes": t.get("estimatedMinutesWatched"),
                                     "avd_s": t.get("averageViewDuration"), "avp": t.get("averageViewPercentage"),
                                     "subs": t.get("subscribersGained"), "likes": t.get("likes"),
                                     "comments": t.get("comments"), "shares": t.get("shares")})
    # hook
    hk = _pick(brief.get("hooks") or [], dec.get("hook"), "line")
    r30 = retention_at(pts, 30 / dur) if dur and pts else None
    r60 = retention_at(pts, 60 / dur) if dur and pts else None
    out["hook"] = {"formula": hk.get("name") or str(dec.get("hook", "")), "line": dec.get("hook_text") or hk.get("line", ""),
                   "ret30": r30, "ret60": r60}
    exp = brief.get("experiment")
    if exp:
        out["experiment"] = {**{k: exp.get(k, "") for k in ("variable", "hypothesis", "measure")}, "result": experiment_result(out, snap)}
    # dips mapped to the script
    dips, holds = find_moves(pts, dur) if dur else ([], [])
    for m in dips + holds:
        m["spoken"] = rec.spoken_at(d, m["t0"], m["t1"])
        m["on_screen"] = rec.on_screen_at(d, max(0.0, m["t0"] - 10), m["t1"])
    out["dips"], out["holds"] = dips, holds
    # packaging
    tt = _pick(brief.get("titles") or [], dec.get("title"), "title")
    man = vm.get("manual") or {}
    out["packaging"] = {"title": dec.get("title_text") or tt.get("title", ""), "thumb_text": tt.get("thumb_text", ""),
                        "thumb_concept": tt.get("thumb_concept", ""), "impressions": man.get("impressions"),
                        "ctr": man.get("ctr"), "source": "manual" if man.get("ctr") is not None else "not entered"}
    tr = snap.get("traffic") or []
    tot = sum(x.get("views") or 0 for x in tr) or 1
    out["traffic"] = [{"source": x["source"], "views": x.get("views"), "share": round((x.get("views") or 0) / tot, 3)} for x in tr]
    out["findings"] = findings(out, snap)
    return out


def experiment_result(out: dict, snap: dict) -> str:
    h, t = out["hook"], (snap.get("totals") or {})
    bits = []
    if h["ret30"] is not None:
        bits.append(f"retention {pct(h['ret30'])} at 0:30, {pct(h['ret60'])} at 1:00")
    if t.get("averageViewDuration") is not None:
        bits.append(f"AVD {mmss(t['averageViewDuration'])}, {t.get('averageViewPercentage', 0):.0f}% viewed")
    return ("; ".join(bits) + f" ({out['age']})") if bits else "no data yet"


def findings(out: dict, snap: dict) -> list[dict]:
    """3 to 5 plain findings from fixed rules. flag=True marks a problem (counted by `review`)."""
    f, h, t = [], out["hook"], (snap.get("totals") or {})

    def add(typ, label, text, evidence, action, flag):
        f.append({"type": typ, "label": label, "text": f"{label}: {text}", "evidence": evidence, "action": action, "flag": flag})
    if h["ret30"] is not None:
        gone = round((1 - h["ret30"]) * 100)
        bad = gone >= 30
        add("hook", "Hook", f"{gone}% left in the first 30 s" + (": the hook lost them." if bad else ": the hook held."),
            f"retention at 0:30 {pct(h['ret30'])}, at 1:00 {pct(h['ret60'])}; formula {h['formula'] or 'unknown'}",
            "Review the cold open against long-hooks.md" if bad else "Keep the formula", bad)
    avp = t.get("averageViewPercentage")
    if avp is not None:
        bad = avp < 30
        add("pacing", "Pacing", f"viewers watch {avp:.0f}% on average" + (" (under 30%: cold open and pacing)." if bad else "."),
            f"average view duration {mmss(t.get('averageViewDuration') or 0)}", "Fix the cold open and pacing" if bad else "None", bad)
    if out["dips"]:
        d0 = max(out["dips"], key=lambda x: x["drop"])
        scenes = ", ".join(d0["on_screen"]) or "unknown scenes"
        add("dip", "Dip", f"biggest drop at {d0['at']}: {d0['drop'] * 100:.0f} points lost over {round(d0['t1'] - d0['t0'])} s while showing {scenes}.",
            f"said: \"{d0['spoken']}\"" if d0["spoken"] else "script line unknown", "Rework that stretch", d0["drop"] >= 0.05)
    p = out["packaging"]
    if p["ctr"] is not None:
        bad = p["ctr"] < 4
        add("packaging", "Packaging", f"click-through {p['ctr']}%" + (" (under 4%: fix title and thumbnail first)." if bad else "."),
            f"title \"{p['title']}\", thumbnail \"{p['thumb_text']}\"; impressions {p['impressions'] or 'n/a'}", "Fix packaging first" if bad else "None", bad)
    else:
        add("packaging", "Packaging", "click-through not entered (the API does not give it); copy it from Studio.",
            "python tools/retro.py set <slug> <video> --impressions N --ctr X", "Enter the numbers", False)
    if out["traffic"]:
        top = out["traffic"][0]
        add("traffic", "Sources", f"{top['share'] * 100:.0f}% of views came from {top['source']}.",
            ", ".join(f"{x['source']} {x['share'] * 100:.0f}%" for x in out["traffic"][:4]), "None", False)
    return f[:6]


def render_md(r: dict) -> str:
    L = [f"# Retro: {r['video']} ({r['slug']})", "",
         f"Duration {mmss(r['duration_s']) if r['duration_s'] else 'unknown'}; latest snapshot {r['age'] or 'none'}.", "",
         "## Numbers", "", "| Age | Views | Min watched | AVD | Viewed | Subs | Likes | Comments | Shares |", "|---|---|---|---|---|---|---|---|---|"]
    for s in r["snapshots"]:
        L.append(f"| {s['age']} | {s['views']} | {s['minutes']} | {mmss(s['avd_s'] or 0)} | {s['avp'] if s['avp'] is None else round(s['avp'])}% | "
                 f"{s['subs']} | {s['likes']} | {s['comments']} | {s['shares']} |")
    if not r["snapshots"]:
        L.append("| no snapshot yet | | | | | | | | |")
    h = r["hook"]
    L += ["", "## Hook", "", f"Formula: {h['formula'] or 'unknown'}", f"Line: {h['line'] or 'unknown'}",
          f"Retention at 0:30: {pct(h['ret30'])}; at 1:00: {pct(h['ret60'])}"]
    if r.get("experiment"):
        e = r["experiment"]
        L += ["", "## Experiment", "", f"Variable: {e['variable']}", f"Hypothesis: {e['hypothesis']}", f"Measure: {e['measure']}", f"Result: {e['result']}"]
    L += ["", "## Retention dips mapped to the script", ""]
    for m in r["dips"]:
        L.append(f"- {m['at']}: lost {m['drop'] * 100:.1f} points by {mmss(m['t1'])}. Said: \"{m['spoken'] or 'unknown'}\" On screen: {', '.join(m['on_screen']) or 'unknown'}.")
    if not r["dips"]:
        L.append("- none found (no retention curve yet)")
    L += ["", "## Held or rose", ""]
    for m in r["holds"]:
        L.append(f"- {m['at']}: {m['change'] * 100:+.1f} points by {mmss(m['t1'])}. Said: \"{m['spoken'] or 'unknown'}\" On screen: {', '.join(m['on_screen']) or 'unknown'}.")
    if not r["holds"]:
        L.append("- none found")
    p = r["packaging"]
    L += ["", "## Packaging", "", f"Title: {p['title'] or 'unknown'}", f"Thumbnail: {p['thumb_text'] or 'unknown'} ({p['thumb_concept']})",
          f"Impressions: {p['impressions'] if p['impressions'] is not None else 'not entered'}; CTR: "
          f"{str(p['ctr']) + '% (manual)' if p['ctr'] is not None else 'not entered'}", "", "## Traffic sources", ""]
    L += [f"- {x['source']}: {x['views']} views ({x['share'] * 100:.0f}%)" for x in r["traffic"]] or ["- none"]
    L += ["", "## Findings", ""] + [f"{i}. {x['text']} ({x['evidence']})" for i, x in enumerate(r["findings"], 1)]
    return "\n".join(L) + "\n"


def write_retro(d: Path, vm: dict, rec, slug: str = "") -> dict:
    r = analyze(d, vm, rec, slug)
    (d / "retro.md").write_text(render_md(r))
    (d / "retro.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    return r


# --- learnings -------------------------------------------------------------------------------------------------------
def _cell(s: str) -> str:
    return " ".join(str(s).replace("|", "/").split())


def date_str(today: date | None = None) -> str:
    t = today or date.today()
    return f"{t.day} {MONTHS[t.month - 1]} {t.year}"


def learn(r: dict, learnings: Path, today: date | None = None) -> dict:
    """Insert one row per finding at the top of the first table (newest first), skipping video+label pairs already there;
    fill the Experiments table result."""
    lines = learnings.read_text().split("\n")
    sep = next(i for i, l in enumerate(lines) if l.startswith("|---"))
    existing = {(c[1], c[2].split(":")[0]) for c in (tuple(x.strip() for x in l.strip().strip("|").split("|")) for l in lines[sep + 1:]
                                                      if l.startswith("|") and l.count("|") >= 6 and not l.startswith("|---")) if len(c) >= 5}
    new = []
    for x in r["findings"]:
        if (r["video"], x["label"]) in existing:
            continue
        new.append(f"| {date_str(today)} | {_cell(r['video'])} | {_cell(x['text'])} | {_cell(x['evidence'])} | {_cell(x['action'])} |")
    # a table row of the first table ends where the first blank line after sep is
    lines[sep + 1:sep + 1] = new
    exp_done = False
    if r.get("experiment"):
        e = r["experiment"]
        ei = next((i for i, l in enumerate(lines) if l.startswith("| Film | Variable")), None)
        if ei is not None:
            j, row = ei + 2, f"| {_cell(r['video'])} | {_cell(e['variable'])} | {_cell(e['hypothesis'])} | {_cell(e['result'])} |"
            while j < len(lines) and lines[j].startswith("|"):
                c = [x.strip() for x in lines[j].strip().strip("|").split("|")]
                if len(c) == 4 and (c[0] == r["video"] or c[1] == e["variable"]):
                    lines[j] = f"| {c[0]} | {c[1]} | {c[2]} | {_cell(e['result'])} |"
                    break
                j += 1
            else:
                lines.insert(j, row)
            exp_done = True
    learnings.write_text("\n".join(lines))
    return {"rows_added": len(new), "experiment": exp_done}


# --- after three films -----------------------------------------------------------------------------------------------
PAGES = {
    "hook": ("long-hooks.md", "Add to the hook rules: \"A cold open that loses {n} of {m} films more than 30% of viewers in the first 30 s fails "
                               "the review. The first sentence carries the stakes, and the picture changes by 4 s.\" Cite these films."),
    "pacing": ("narration.md", "Add to the pacing rules: \"Average percentage viewed under 30% on {n} of {m} films: shorten chapters, "
                               "raise the pace toward 140 wpm, and put a new reveal or re-hook every 2 minutes.\""),
    "dip": ("direction.md", "Add to the scene rules: \"Retention drops of 5 points or more at {n} of {m} films happened while these scene types "
                            "were on screen: {extra}. Change the picture or add a reveal before they run longer than 25 s.\""),
    "packaging": ("packaging.md", "Add to the packaging rules: \"Click-through under 4% on {n} of {m} films: test a different thumbnail "
                                  "concept or title formula before publishing the next film.\""),
}


def review(slug: str, vm_dir: Path, videos_dir: Path, rec, bible: Path, today: date | None = None) -> list[Path]:
    rows = []
    for f in sorted(vm_dir.glob("*.json")):
        vm = metrics.vm_load(f)
        if vm.get("kind", "long") != "long" or vm.get("short") or not latest_snapshot(vm):
            continue
        d = videos_dir / vm["video"]
        if d.is_dir():
            rows.append(analyze(d, vm, rec, slug))
    written = []
    for typ, (page, tmpl) in PAGES.items():
        hits = [(r, x) for r in rows for x in r["findings"] if x["type"] == typ and x["flag"]]
        if len(hits) < 3:
            continue
        extra = ""
        if typ == "dip":
            from collections import Counter
            extra = ", ".join(s for s, _ in Counter(s for r, _ in hits for m in r["dips"][:1] for s in m["on_screen"]).most_common(3)) or "unknown"
        out = bible / "proposals" / f"{(today or date.today()).isoformat()}-{typ}.md"
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        ev = "\n".join(f"| {r['video']} | {_cell(x['text'])} | {_cell(x['evidence'])} |" for r, x in hits)
        out.write_text(f"# Proposal: {typ} ({len(hits)} of {len(rows)} films)\n\nTo the owner. Nothing here is applied; the playbook is changed "
                       f"only when you approve an edit on the Playbook tab.\n\n## Evidence\n\n| Video | Finding | Evidence |\n|---|---|---|\n{ev}\n\n"
                       f"## Suggested change\n\nPage: `{page}`\n\n{tmpl.format(n=len(hits), m=len(rows), extra=extra)}\n")
        written.append(out)
    return written


# --- CLI -------------------------------------------------------------------------------------------------------------
def _ctx(slug: str, video: str):
    from pipeline import channels, recipe
    c = channels.get(slug)
    d = c.dir / "videos" / video
    vm_path = next((f for f in sorted(metrics.vm_dir(slug).glob("*.json"))
                    if (v := metrics.vm_load(f)).get("video") == video and not v.get("short")), None)
    return c, d, recipe.get(slug), vm_path


def _emit(event: str, slug: str, video: str, title: str):
    try:
        from pipeline import events
        events.emit("task", event, channel=slug, video=video, title=title)
    except Exception:
        pass


def main(a: list[str]) -> int:
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = a[0] if a[0] in ("set", "learn", "review") else "retro"
    rest = a[1:] if cmd != "retro" else a
    if cmd == "review":
        from pipeline import channels, recipe
        c = channels.get(rest[0])
        w = review(c.slug, metrics.vm_dir(c.slug), c.dir / "videos", recipe.get(c.slug), c.dir / "bible")
        print("\n".join(str(p) for p in w) or "no finding shared by 3 films yet")
        for p in w:
            _emit("ok", c.slug, "", f"bible proposal {p.name}")
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("video")
    ap.add_argument("--impressions", type=int)
    ap.add_argument("--ctr", type=float)
    ns = ap.parse_args(rest)
    c, d, rec, vp = _ctx(ns.slug, ns.video)
    if cmd == "set":
        if vp is None:
            ids = [i for i in metrics.published_items(ns.slug) if i["video"] == ns.video and not i["short"]]
            if not ids:
                print(f"{ns.video}: no youtube_id in state.json, cannot store numbers yet")
                return 1
            i = ids[0]
            vp = metrics.vm_dir(ns.slug) / f"{i['youtube_id']}.json"
            metrics.vm_save(vp, {"slug": ns.slug, "video": ns.video, "short": None, "kind": "long", "youtube_id": i["youtube_id"],
                                 "published": i["published"].isoformat(timespec="minutes"), "duration_s": None, "snapshots": {}, "manual": {}})
        vm = metrics.vm_load(vp)
        vm.setdefault("manual", {}).update({k: v for k, v in (("impressions", ns.impressions), ("ctr", ns.ctr)) if v is not None})
        metrics.vm_save(vp, vm)
        _emit("ok", ns.slug, ns.video, "retro manual numbers")
        print(f"saved {vm['manual']} in {vp.name}")
        return 0
    if vp is None:
        print(f"{ns.video}: no analytics snapshot yet (python tools/research/metrics.py video {ns.slug} {ns.video}; needs the sign-in)")
        return 0
    vm = metrics.vm_load(vp)
    r = write_retro(d, vm, rec, ns.slug)
    if cmd == "learn":
        res = learn(r, c.dir / "bible" / "learnings.md")
        _emit("ok", ns.slug, ns.video, f"learnings: {res['rows_added']} row(s)")
        print(f"learnings.md: {res}")
    else:
        _emit("ok", ns.slug, ns.video, "retro written")
        print(f"{d / 'retro.md'}\n" + "\n".join(f"- {x['text']}" for x in r["findings"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

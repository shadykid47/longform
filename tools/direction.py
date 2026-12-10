#!/usr/bin/env python3
"""Direction pack: the creative review of a long video before any long render (the "direction" gate).

  python tools/direction.py pack <slug> <video> [--force] [--no-hook]   lint, stills, contact sheet, rendered hook, scorecard
  python tools/direction.py lint <slug> <video>                         the checks only (prints, writes direction/lint.json)
  python tools/direction.py rules <slug>                                the channel's numbers (bible/rules.yaml) as read here
  python tools/direction.py approve-bible <slug> [--via who]            record that the bible as it is now is approved

What the writer makes first (a Claude job, recipe.direction_job): videos/<id>/direction/brief.json and the scene
file for the cold open and the key scenes. What this tool adds, in minutes on the server (no GPU, no long render):

  direction/lint.json      script and scene checks against channels/<slug>/bible/rules.yaml
  direction/stills/*.jpg   the hook every few seconds, then one frame per key scene        (recipe.direction_pack)
  direction/sheet.jpg      contact sheet of those stills
  direction/hook.mp4       the cold open rendered for real with its narration             (recipe.direction_pack)
  direction/thumbs.jpg     the title + thumbnail options at phone size
  direction/pack.json      manifest: what was built, timing kind, lint summary; the gate opens when this exists

A pack with lint errors is not written (exit 2) unless --force: it goes back to the writer, not to the owner.
The channel side (how stills and the hook are rendered) is the recipe's: channels/<slug>/recipe.py.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import channels, gates, recipe  # noqa: E402

LIB = Path("/root/lemo-opuscar")
BIBLE_FILES = ["channel.md", "long-story.md", "long-hooks.md", "narration.md", "direction.md", "animation.md",
               "shorts.md", "packaging.md", "rules.yaml"]
BRIEF_NEEDS = {"question": str, "promise": str, "hooks": list, "titles": list, "spine": list, "delivery": str}


def bible_dir(slug: str) -> Path:
    return channels.get(slug).dir / "bible"


def rules(slug: str) -> dict:
    p = bible_dir(slug) / "rules.yaml"
    if not p.exists():
        sys.exit(f"{slug}: no bible/rules.yaml: the channel has no creative bible yet")
    return yaml.safe_load(p.read_text()) or {}


def bible_hash(slug: str) -> str:
    h = hashlib.sha256()
    for f in BIBLE_FILES:
        p = bible_dir(slug) / f
        h.update(f.encode() + b"\0" + (p.read_bytes() if p.exists() else b"") + b"\0")
    return h.hexdigest()[:16]


def bible_status(slug: str) -> dict:
    """{"exists", "approved", "stale", "version", "at", "via", "missing": [...]}: approved = the files are exactly the
    ones the owner approved. An edit after approval makes it stale until it is approved again."""
    b = bible_dir(slug)
    missing = [f for f in BIBLE_FILES if not (b / f).exists()]
    try:
        a = json.loads((b / "approved.json").read_text())
    except (OSError, ValueError):
        a = {}
    ok = bool(a) and not missing and a.get("hash") == bible_hash(slug)
    return {"exists": b.is_dir() and not missing, "approved": ok, "stale": bool(a) and not ok,
            "version": a.get("version", 0), "at": a.get("at"), "via": a.get("via"), "missing": missing}


def approve_bible(slug: str, via: str = "dashboard") -> dict:
    st = bible_status(slug)
    if st["missing"]:
        raise ValueError(f"the bible is incomplete: missing {', '.join(st['missing'])}")
    rec = {"hash": bible_hash(slug), "version": int(st["version"]) + 1, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "via": via}
    p = bible_dir(slug) / "approved.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=2))
    tmp.replace(p)
    try:
        from pipeline import events
        events.emit("gate", "approved", channel=slug, title=f"channel bible approved (version {rec['version']})", why=via)
    except Exception:
        pass
    return rec


def bible_block(slug: str) -> str | None:
    """Why a long render may not start, or None. Long renders need an approved bible: the channel's way of making
    videos is decided before money is spent. Channels without the direction gate are not checked."""
    if "direction" not in recipe.get(slug).gates:
        return None
    st = bible_status(slug)
    if st["approved"]:
        return None
    why = "was edited after approval" if st["stale"] else "is not approved yet" if st["exists"] else "does not exist yet"
    return f"{slug}: the channel bible {why}; approve it on the dashboard (Channels, Playbook) before a long render"


# --- lint --------------------------------------------------------------------------------
def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])[\"')\]]*\s+", text.replace("\n", " ")) if s.strip()]


def _words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9'’\-]+", text))


def lint(slug: str, vid: str, scenes_info: dict | None = None) -> dict:
    """Checks against bible/rules.yaml. Returns {"errors": [...], "warnings": [...], "facts": {...}}.
    errors block the pack; warnings are shown to the owner next to the stills."""
    r = recipe.get(slug)
    d = gates.vdir(r.code, vid)
    R = rules(slug).get("long", {})
    H = R.get("hook", {})
    err, warn, facts = [], [], {}
    text = r.script_text(d)
    secs = r.script_sections(d)
    if not text.strip():
        return {"errors": ["no script yet"], "warnings": [], "facts": {}}
    words = _words(text)
    lo, hi = R.get("wpm", [125, 150])
    real = r.narration_seconds(d)
    mid = words / (real / 60) if real else float(R.get("wpm_now") or (lo + hi) / 2)   # the pace this voice really reads at
    minutes = words / mid
    facts.update(words=words, est_minutes=round(minutes, 1), sections=len(secs), wpm=round(mid), wpm_measured=bool(real))
    if not lo * 0.97 <= mid <= hi * 1.03:
        warn.append(f"pace: the narration runs at {mid:.0f} words a minute; the channel's range is {lo}-{hi} (bible/narration.md)")
    tmin, tmax = R.get("target_minutes", [0, 999])
    if not tmin * 0.9 <= minutes <= tmax * 1.1:
        err.append(f"length: {words:,} words is about {minutes:.0f} min at {mid:.0f} words a minute; the channel's long videos run {tmin}-{tmax} min")

    sents = _sentences(text)
    first = sents[0] if sents else ""
    facts["first_sentence"] = first[:300]
    for pat in H.get("banned_openings", []):
        if re.search(pat, first.strip(), re.I):
            err.append(f"hook: the first sentence opens on a date, a greeting or a throat-clearing line: “{first[:90]}”. "
                       "Open on the stakes or the paradox (bible/long-hooks.md)")
            break
    n1 = _words(first)
    if n1 > H.get("first_sentence_max_words", 99):
        warn.append(f"hook: first sentence is {n1} words (max {H['first_sentence_max_words']})")
    sw = H.get("stakes_within_words")
    if sw:
        head = " ".join(re.findall(r"\S+", text)[:sw])
        if not any(re.search(p, head, re.I) for p in H.get("stakes_markers", [r"\?"])):
            warn.append(f"hook: no stakes marker (question, contrast, superlative) in the first {sw} words")
    if secs:
        hook_words = _words(secs[0][1])
        hook_s = hook_words / mid * 60
        facts["hook_seconds_est"] = round(hook_s)
        if H.get("max_s") and hook_s > H["max_s"] * 1.15:
            err.append(f"hook: the cold open runs about {hook_s:.0f} s ({hook_words} words); max {H['max_s']} s before the title")
        pw = H.get("promise_markers")
        if pw and not any(re.search(p, secs[0][1], re.I) for p in pw):
            warn.append("hook: the cold open never states the promise of the video (what the viewer will understand by the end)")

    smax = R.get("sentence_max_words")
    if smax:
        long_s = [s for s in sents if _words(s) > smax]
        share = len(long_s) / max(1, len(sents))
        facts["long_sentence_share"] = round(share, 3)
        if share > R.get("long_sentence_share_max", 1):
            warn.append(f"sentences: {len(long_s)} of {len(sents)} are over {smax} words ({share:.0%}); longest: “{max(long_s, key=_words)[:110]}…”")
    pmax = R.get("paragraph_max_words")
    if pmax:
        paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
        over = [p for p in paras if _words(p) > pmax]
        if over:
            warn.append(f"paragraphs: {len(over)} run over {pmax} words (one thought per paragraph keeps the narrator's pauses)")
    cm = R.get("chapter_minutes")
    if cm and len(secs) > 2:
        mins = [(t, _words(x) / mid) for t, x in secs[1:]]
        facts["chapters"] = [{"title": t, "minutes": round(m, 1)} for t, m in mins]
        for t, m in mins:
            if m > cm[1] * 1.2:
                warn.append(f"chapter “{t[:50]}” runs about {m:.0f} min (max {cm[1]}): split it, a mid-roll and a re-hook belong at chapter breaks")
    for name, pats in (R.get("banned_phrases") or {}).items():
        hits = [m.group(0) for p in pats for m in re.finditer(p, text, re.I)]
        if hits:
            warn.append(f"{name}: {len(hits)} found, e.g. “{hits[0]}”")
    ep = R.get("ending_pointer_markers")
    if ep and secs and not any(re.search(p, secs[-1][1][-900:], re.I) for p in ep):
        warn.append("ending: the last lines do not point to a next video (bible/long-story.md, ending)")
    if R.get("require_factcheck") and not (d / "factcheck.md").exists():
        err.append("factcheck.md is missing: every claim needs its source before the direction gate")

    # the brief
    try:
        brief = json.loads((d / "direction" / "brief.json").read_text())
    except (OSError, ValueError) as e:
        brief = None
        err.append(f"direction/brief.json missing or unreadable ({type(e).__name__})")
    if brief is not None:
        for k, typ in BRIEF_NEEDS.items():
            if not isinstance(brief.get(k), typ) or not brief.get(k):
                err.append(f"brief: `{k}` is missing")
        for k, n in (("hooks", 3), ("titles", 3)):
            if isinstance(brief.get(k), list) and len(brief[k]) < n:
                err.append(f"brief: {n} {k} options are needed, {len(brief[k])} given")
        tmaxc = (rules(slug).get("packaging") or {}).get("title_max_chars")
        for t in brief.get("titles") or []:
            if tmaxc and len(str(t.get("title", ""))) > tmaxc:
                warn.append(f"title over {tmaxc} characters: “{t.get('title')}”")
            tw = (rules(slug).get("packaging") or {}).get("thumb_text_max_words")
            if tw and _words(str(t.get("thumb_text", ""))) > tw:
                warn.append(f"thumbnail text over {tw} words: “{t.get('thumb_text')}”")
        if not (brief.get("experiment") or {}).get("variable"):
            warn.append("brief: no experiment declared (one variable per video is how the channel learns)")

    # the scenes (from the recipe's pack: event times after cue resolution)
    if scenes_info:
        ev, hook_end, dur = scenes_info.get("events") or [], scenes_info.get("hook_end") or 0, scenes_info.get("seconds") or 0
        pc = H.get("picture_change_max_s")
        if pc and hook_end:
            pts = [0.0] + [t for t in ev if t < hook_end] + [hook_end]
            gap, at = max(((b - a, a) for a, b in zip(pts, pts[1:])), default=(0, 0))
            facts["hook_longest_hold_s"] = round(gap, 1)
            if gap > pc * 1.5:
                err.append(f"hook picture: nothing changes on screen for {gap:.0f} s from {at:.0f} s (max {pc} s in the cold open)")
            elif gap > pc:
                warn.append(f"hook picture: a {gap:.0f} s hold at {at:.0f} s (aim for a change every {pc} s in the cold open)")
        sm = R.get("static_max_s")
        if sm and ev and dur and max(ev) > 0.8 * dur:      # only when the whole film is directed
            pts = [0.0] + ev + [dur]
            gap, at = max(((b - a, a) for a, b in zip(pts, pts[1:])), default=(0, 0))
            facts["longest_hold_s"] = round(gap, 1)
            if gap > sm:
                warn.append(f"picture: a {gap:.0f} s hold at {at / 60:.1f} min (max {sm} s)")
        ks = R.get("key_scenes")
        nk = scenes_info.get("key_count")
        if ks and nk is not None and not ks[0] <= nk <= ks[1]:
            warn.append(f"key scenes: {nk} marked, the gate reviews {ks[0]}-{ks[1]}")
    return {"errors": err, "warnings": warn, "facts": facts}


# --- pack --------------------------------------------------------------------------------
def _font(size: int, slug: str):
    from PIL import ImageFont
    c = channels.get(slug)
    for f in sorted(c.dir.glob("style/fonts/*.ttf")) + [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]:
        try:
            return ImageFont.truetype(str(f), size)
        except OSError:
            continue
    return ImageFont.load_default()


def thumbs_sheet(slug: str, d: Path, brief: dict, out: Path) -> bool:
    """Title + thumbnail options as a phone shows them (small thumbnail, two lines of title), on dark and light."""
    from PIL import Image, ImageDraw
    titles = [t for t in brief.get("titles") or [] if t.get("title")]
    if not titles:
        return False
    W, TH, PAD = 360, 202, 18
    S = Image.new("RGB", (PAD + (W + PAD) * len(titles), PAD + (TH + 74 + PAD) * 2), (15, 15, 15))
    dr = ImageDraw.Draw(S)
    for row, (bg, fg) in enumerate((((15, 15, 15), (240, 240, 240)), ((255, 255, 255), (15, 15, 15)))):
        y0 = PAD + row * (TH + 74 + PAD)
        dr.rectangle([0, y0 - PAD // 2, S.width, y0 + TH + 74 + PAD // 2], fill=bg)
        for i, t in enumerate(titles):
            x0 = PAD + i * (W + PAD)
            img = None
            if t.get("thumb_image") and (d / t["thumb_image"]).exists():
                img = Image.open(d / t["thumb_image"]).convert("RGB")
                iw, ih = img.size
                s = max(W / iw, TH / ih)
                img = img.resize((int(iw * s) + 1, int(ih * s) + 1))
                img = img.crop(((img.width - W) // 2, (img.height - TH) // 2, (img.width - W) // 2 + W, (img.height - TH) // 2 + TH))
            if img is None:
                img = Image.new("RGB", (W, TH), (90, 78, 60))
                ImageDraw.Draw(img).text((10, TH - 24), "no image yet: " + str(t.get("thumb_concept", ""))[:44], fill=(230, 220, 200))
            txt = str(t.get("thumb_text", "")).upper()
            if txt:
                f = _font(34, slug)
                di = ImageDraw.Draw(img)
                lines, cur = [], ""
                for w in txt.split():
                    if di.textlength((cur + " " + w).strip(), font=f) > W - 24 and cur:
                        lines.append(cur); cur = w
                    else:
                        cur = (cur + " " + w).strip()
                lines.append(cur)
                for k, ln in enumerate(lines[:3]):
                    di.text((12, 10 + k * 38), ln, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
            S.paste(img, (x0, y0))
            f2 = _font(17, slug) if False else None
            from PIL import ImageFont
            try:
                f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
            except OSError:
                f2 = ImageFont.load_default()
            title, lines, cur = str(t["title"]), [], ""
            for w in title.split():
                if dr.textlength((cur + " " + w).strip(), font=f2) > W - 6 and cur:
                    lines.append(cur); cur = w
                else:
                    cur = (cur + " " + w).strip()
            lines.append(cur)
            for k, ln in enumerate(lines[:2]):
                dr.text((x0 + 2, y0 + TH + 8 + k * 21), ln + ("…" if k == 1 and len(lines) > 2 else ""), font=f2, fill=fg)
            dr.text((x0 + 2, y0 + TH + 54), f"option {i + 1} · {len(title)} characters", fill=(140, 140, 140))
    S.save(out, quality=90)
    return True


def pack(slug: str, vid: str, force: bool = False, hook: bool = True) -> int:
    r = recipe.get(slug)
    if "direction" not in r.gates:
        sys.exit(f"{slug}: this channel does not use the direction gate yet (recipe.gates)")
    d = gates.vdir(r.code, vid)
    if not d.is_dir():
        sys.exit(f"no video folder {d}")
    gates.require(r.code, vid, "script")
    out = d / "direction"
    out.mkdir(exist_ok=True)
    from pipeline import renderq
    t0 = time.time()
    R = rules(slug)
    renderq.progress(d, "direction pack: stills", 0, 3, "steps")
    res = r.direction_pack(d, out, R, hook=hook, log=lambda m: print(m, flush=True))
    renderq.progress(d, "direction pack: checks", 2, 3, "steps")
    rep = lint(slug, vid, res.get("scenes"))
    (out / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    for e in rep["errors"]:
        print("ERROR  ", e)
    for w in rep["warnings"]:
        print("warning", w)
    brief = {}
    try:
        brief = json.loads((out / "brief.json").read_text())
    except (OSError, ValueError):
        pass
    stills = res.get("stills") or []
    if stills:
        files = [str(out / s["file"]) for s in stills]
        subprocess.run([sys.executable, str(LIB / "core/render/sheet.py"), str(out / "sheet.jpg"), *files, "--cols", "5", "--w", "384"],
                       check=True, stdout=subprocess.DEVNULL)
    has_thumbs = thumbs_sheet(slug, d, brief, out / "thumbs.jpg") if brief else False
    manifest = {
        "built": f"{datetime.now():%Y-%m-%d %H:%M}", "seconds_to_build": round(time.time() - t0),
        "timing": res.get("timing"), "film_seconds": res.get("seconds"), "hook_seconds": (res.get("scenes") or {}).get("hook_end"),
        "voice": res.get("voice"), "notes": res.get("notes") or [],
        "stills": stills, "sheet": "sheet.jpg" if stills else None, "hook": "hook.mp4" if (out / "hook.mp4").exists() else None,
        "thumbs": "thumbs.jpg" if has_thumbs else None,
        "lint": {"errors": len(rep["errors"]), "warnings": len(rep["warnings"])},
        "bible_version": bible_status(slug).get("version"),
    }
    renderq.progress(d, "ready")
    if rep["errors"] and not force:
        (out / "pack.json").unlink(missing_ok=True)
        print(f"\npack NOT written: {len(rep['errors'])} error(s). Fix them and run again (or --force). Stills are in {out.relative_to(ROOT)}")
        return 2
    (out / "pack.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\npack ready in {manifest['seconds_to_build']} s: {out.relative_to(ROOT)} "
          f"({len(stills)} stills, hook {'yes' if manifest['hook'] else 'no'}, {len(rep['warnings'])} warnings)")
    return 0


def main(a: list[str]) -> int:
    if len(a) >= 3 and a[0] == "pack":
        return pack(a[1], a[2], force="--force" in a, hook="--no-hook" not in a)
    if len(a) >= 3 and a[0] == "lint":
        rep = lint(a[1], a[2])
        d = gates.vdir(recipe.get(a[1]).code, a[2]) / "direction"
        d.mkdir(exist_ok=True)
        (d / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if rep["errors"] else 0
    if len(a) == 2 and a[0] == "rules":
        print(yaml.safe_dump(rules(a[1]), sort_keys=False, allow_unicode=True))
        return 0
    if len(a) >= 2 and a[0] == "approve-bible":
        via = a[a.index("--via") + 1] if "--via" in a else "cli"
        print(approve_bible(a[1], via))
        return 0
    if len(a) == 2 and a[0] == "bible":
        print(json.dumps(bible_status(a[1]), indent=2))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

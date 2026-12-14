#!/usr/bin/env python3
"""Direction pack: the creative review of a long video before any long render (the "direction" gate).

  python tools/direction.py pack <slug> <video> [--force] [--no-hook]   lint, stills, contact sheet, rendered hook, scorecard
  python tools/direction.py lint <slug> <video>                         the checks only (prints, writes direction/lint.json)
  python tools/direction.py lint-short <slug> <narration.txt> [scenes-doc.json]   a native Short against rules.yaml `shorts`
  python tools/direction.py rules <slug>                                the channel's numbers (bible/rules.yaml) as read here
  python tools/direction.py approve-bible <slug> [--via who]            record that the bible as it is now is approved
  python tools/direction.py new-bible <slug>                            start a channel's playbook from assets/bible-template

What the writer makes first (a Claude job, recipe.direction_job): videos/<id>/direction/brief.json and the scene
file for the cold open and the key scenes. What this tool adds, in minutes on the server (no GPU, no long render):

  direction/lint.json      script and scene checks against channels/<slug>/bible/rules.yaml
  direction/stills/*.jpg   the hook every few seconds, then one frame per key scene        (the channel's renderer) 
  direction/sheet.jpg      contact sheet of those stills
  direction/hook.mp4       the cold open rendered for real with its narration             (the channel's renderer) 
  direction/thumbs.jpg     the title + thumbnail options at phone size
  direction/pack.json      manifest: what was built, timing kind, lint summary; the gate opens when this exists

A pack with lint errors is not written (exit 2) unless --force: it goes back to the writer, not to the owner.
The channel side (how stills and the hook are rendered) is the recipe's: channels/<slug>/recipe.py.
"""
from __future__ import annotations

import hashlib
import json
import os          # 12 Dec 2026: build_pictures reads WORKERS from the environment (a missing import failed every hook render)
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

from pipeline import channels, gates, inserts, recipe  # noqa: E402

LIB = inserts.lib()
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


SNAPSHOT = "approved-snapshot.json"   # next to approved.json; bible_hash reads only BIBLE_FILES, so it never changes the hash


def _read_pages(slug: str) -> dict:
    out = {}
    for f in BIBLE_FILES:
        p = bible_dir(slug) / f
        if p.exists():
            out[f] = p.read_text(errors="replace")
    return out


def write_snapshot(slug: str, rec: dict | None = None) -> Path:
    """Keep the approved text of every page bible_hash covers, so the dashboard can show what changed since."""
    if rec is None:
        rec = json.loads((bible_dir(slug) / "approved.json").read_text())
    p = bible_dir(slug) / SNAPSHOT
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"version": rec.get("version"), "at": rec.get("at"), "files": _read_pages(slug)}, indent=2))
    tmp.replace(p)
    return p


def _hunks(old: str, new: str) -> tuple[int, int, list]:
    """(added, removed, hunks): hunks = [{"header", "lines": [[kind, text]]}], kind in + - space."""
    import difflib
    hunks, add, rem, cur = [], 0, 0, None
    for ln in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=2):
        if ln.startswith(("---", "+++")):
            continue
        if ln.startswith("@@"):
            cur = {"header": ln, "lines": []}
            hunks.append(cur)
        elif cur is not None:
            k = ln[:1] if ln[:1] in "+-" else " "
            add += k == "+"
            rem += k == "-"
            cur["lines"].append([k, ln[1:]])
    return add, rem, hunks


def bible_changes(slug: str) -> dict:
    """What changed in the playbook since the owner approved it.
    {"mode": "diff"|"first"|"mtime"|"none", "version", "at", "note", "changes": [{name, status, added_lines, removed_lines, hunks}]}
    mode first = never approved; mtime = approved before snapshots existed (file times only, no line diff)."""
    b = bible_dir(slug)
    try:
        a = json.loads((b / "approved.json").read_text())
    except (OSError, ValueError):
        a = {}
    cur = _read_pages(slug)
    base = {"version": a.get("version", 0), "at": a.get("at"), "changes": []}
    if not a:
        base.update(mode="first", note="Not approved yet: every page is new.")
        for n, t in cur.items():
            base["changes"].append({"name": n, "status": "added", "added_lines": len(t.splitlines()), "removed_lines": 0, "hunks": []})
        return base
    try:
        snap = (json.loads((b / SNAPSHOT).read_text()).get("files") or {})
    except (OSError, ValueError):
        snap = None
    if snap is None:
        base["mode"] = "mtime"
        base["note"] = "Approved before change tracking existed: pages edited since are listed without a line diff. The line-by-line view starts from the next approval."
        try:
            t0 = datetime.strptime(str(a.get("at")), "%Y-%m-%d %H:%M").timestamp()
        except ValueError:
            t0 = 0
        for n in cur:
            if (b / n).stat().st_mtime > t0 + 60:
                base["changes"].append({"name": n, "status": "changed", "added_lines": None, "removed_lines": None, "hunks": []})
        return base
    base["mode"] = "diff"
    for n in BIBLE_FILES:
        if n in cur and n not in snap:
            base["changes"].append({"name": n, "status": "added", "added_lines": len(cur[n].splitlines()), "removed_lines": 0,
                                    "hunks": _hunks("", cur[n])[2]})
        elif n in snap and n not in cur:
            base["changes"].append({"name": n, "status": "removed", "added_lines": 0, "removed_lines": len(snap[n].splitlines()),
                                    "hunks": _hunks(snap[n], "")[2]})
        elif n in cur and cur[n] != snap[n]:
            ad, rm, hk = _hunks(snap[n], cur[n])
            base["changes"].append({"name": n, "status": "changed", "added_lines": ad, "removed_lines": rm, "hunks": hk})
    return base


def approve_bible(slug: str, via: str = "dashboard") -> dict:
    st = bible_status(slug)
    if st["missing"]:
        raise ValueError(f"the bible is incomplete: missing {', '.join(st['missing'])}")
    rec = {"hash": bible_hash(slug), "version": int(st["version"]) + 1, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "via": via}
    p = bible_dir(slug) / "approved.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=2))
    tmp.replace(p)
    write_snapshot(slug, rec)
    try:
        from pipeline import events
        events.emit("gate", "approved", channel=slug, title=f"channel bible approved (version {rec['version']})", why=via)
    except Exception:
        pass
    return rec


# --- the playbook as data: started from a template, edited on the dashboard, for any channel -------------
TEMPLATE = ROOT / "assets" / "bible-template"
PAGES = BIBLE_FILES + ["scorecard.md", "learnings.md", "owner-checklist.md"]     # what the dashboard may write


def _channel_words(slug: str) -> dict:
    """Words from the channel's channel.yaml that fill the template's {placeholders}."""
    c = channels.get(slug)
    try:
        y = yaml.safe_load((c.dir / "channel.yaml").read_text()) or {}
    except (OSError, ValueError):
        y = {}
    ch, v = y.get("channel") or {}, y.get("video") or {}
    tm = v.get("target_minutes") or 30
    wpm = v.get("words_per_minute") or 145
    return {"name": c.name, "slug": slug, "niche": ch.get("niche") or "(describe the niche)",
            "audience": ch.get("audience") or "(describe the viewer)", "tone": ch.get("tone") or "(describe the voice)",
            "min_lo": int(tm * .85), "min_hi": int(tm * 1.2), "wpm_lo": int(wpm) - 8, "wpm_hi": int(wpm) + 8}


def new_bible(slug: str, via: str = "cli") -> list[str]:
    """Start a channel's playbook from the shared template (assets/bible-template). Only missing pages are written;
    nothing existing is touched. The pages hold the craft every channel shares; the parts marked FILL IN are the
    channel's own."""
    if not TEMPLATE.is_dir():
        raise ValueError("the playbook template (assets/bible-template) is missing")
    b = bible_dir(slug)
    b.mkdir(parents=True, exist_ok=True)
    words, made = _channel_words(slug), []
    for src in sorted(TEMPLATE.iterdir()):
        if src.is_file() and src.suffix in (".md", ".yaml") and not (b / src.name).exists():
            text = src.read_text()
            for k, v in words.items():
                text = text.replace("{{" + k + "}}", str(v))
            (b / src.name).write_text(text)
            made.append(src.name)
    if made:
        _emit(slug, f"playbook started from the template ({len(made)} pages)", via)
    return made


def _emit(slug: str, title: str, via: str):
    try:
        from pipeline import events
        events.emit("dashboard" if via == "dashboard" else "gate", "playbook", channel=slug, title=title, why=via)
    except Exception:
        pass


def check_rules(text: str) -> dict:
    """A rules.yaml text must be a mapping whose regular expressions compile; raises ValueError naming the problem."""
    try:
        R = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ValueError(f"not valid YAML: {str(e)[:200]}")
    if not isinstance(R, dict):
        raise ValueError("the rules file must be a list of `key: value` settings")

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list) and any(w in path for w in ("markers", "banned")):
            for pat in node:
                try:
                    re.compile(str(pat))
                except re.error as e:
                    raise ValueError(f"{path}: the pattern {pat!r} is not valid ({e})")
    walk(R, "")
    return R


def _write(slug: str, name: str, text: str):
    b = bible_dir(slug)
    p = b / name
    if p.exists():                                   # keep what was there: bible/.history/<time>-<file>
        h = b / ".history"
        h.mkdir(exist_ok=True)
        (h / f"{datetime.now():%Y%m%d-%H%M%S}-{name}").write_text(p.read_text())
    tmp = b / f".{name}.tmp"
    tmp.write_text(text)
    tmp.replace(p)


def save_page(slug: str, name: str, text: str, via: str = "dashboard", owner: bool = True) -> str:
    """Write one playbook page. An edit by the owner on the dashboard keeps an approved playbook approved (he is the
    one who approves); any other edit leaves it waiting for him."""
    if name not in PAGES:
        raise ValueError(f"{name} is not a playbook page")
    if len(text) > 200_000:
        raise ValueError("page too long")
    if name.endswith(".yaml"):
        check_rules(text)
    was = bible_status(slug)["approved"]
    _write(slug, name, text if text.endswith("\n") else text + "\n")
    if was and owner and name in BIBLE_FILES:
        approve_bible(slug, via=f"{via} (edit of {name})")
    _emit(slug, f"playbook page {name} edited", via)
    return name


_LEAF = re.compile(r"^(\s*)([A-Za-z_][\w-]*):\s*(.*?)\s*(?:#\s*(.*))?$")


def rule_fields(slug: str) -> list[dict]:
    """The simple settings of rules.yaml as form fields: numbers, switches, short texts and lists of numbers, each
    with the comment beside it as its help line. Patterns and long lists are edited in the page itself."""
    p = bible_dir(slug) / "rules.yaml"
    if not p.exists():
        return []
    out, stack = [], []
    for line in p.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith(("#", "-")):
            continue
        m = _LEAF.match(line)
        if not m:
            continue
        ind, key, val, help_ = len(m.group(1)), m.group(2), m.group(3), m.group(4) or ""
        while stack and stack[-1][0] >= ind:
            stack.pop()
        path = ".".join([k for _, k in stack] + [key])
        if val == "":
            stack.append((ind, key))
            continue
        if path.startswith("scorecard"):
            continue
        try:
            v = yaml.safe_load(val)
        except yaml.YAMLError:
            continue
        kind = ("bool" if isinstance(v, bool) else "number" if isinstance(v, (int, float)) else
                "range" if isinstance(v, list) and v and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else
                "text" if isinstance(v, str) and len(v) < 80 else None)
        if kind:
            out.append({"path": path, "group": path.split(".")[0], "key": key, "value": v, "kind": kind, "help": help_})
    return out


def set_rules(slug: str, values: dict, via: str = "dashboard", owner: bool = True) -> list[str]:
    """Change simple settings in rules.yaml in place, keeping every comment. `values` maps a field path from
    rule_fields ("long.hook.max_s") to its new value of the same kind."""
    p = bible_dir(slug) / "rules.yaml"
    fields = {f["path"]: f for f in rule_fields(slug)}
    lines, stack, changed = p.read_text().splitlines(), [], []
    for i, line in enumerate(lines):
        m = _LEAF.match(line) if line.strip() and not line.lstrip().startswith(("#", "-")) else None
        if not m:
            continue
        ind, key, val = len(m.group(1)), m.group(2), m.group(3)
        while stack and stack[-1][0] >= ind:
            stack.pop()
        path = ".".join([k for _, k in stack] + [key])
        if val == "":
            stack.append((ind, key))
            continue
        if path not in values or path not in fields:
            continue
        f, new = fields[path], values[path]
        try:
            if f["kind"] == "bool":
                if not isinstance(new, bool):
                    raise ValueError
                txt = "true" if new else "false"
            elif f["kind"] == "number":
                new = float(new)
                txt = str(int(new)) if new == int(new) and isinstance(f["value"], int) else repr(new)
            elif f["kind"] == "range":
                nums = [float(x) for x in new]
                if len(nums) != len(f["value"]) or nums != sorted(nums):
                    raise ValueError
                txt = "[" + ", ".join(str(int(x)) if x == int(x) else repr(x) for x in nums) + "]"
            else:
                txt = json.dumps(str(new)[:80], ensure_ascii=False)
        except (TypeError, ValueError):
            raise ValueError(f"{path}: not a valid value")
        if yaml.safe_load(txt) == f["value"]:
            continue
        head = line[:m.start(3)]
        tail = line[m.end(3):]
        lines[i] = head + txt + (tail if tail.strip() else "")
        changed.append(path)
    unknown = [k for k in values if k not in fields]
    if unknown:
        raise ValueError(f"not a setting: {', '.join(unknown[:3])}")
    if changed:
        save_page(slug, "rules.yaml", "\n".join(lines) + "\n", via=via, owner=owner)
    return changed


def set_insert_style(slug: str, style: str, use: str | None, via: str = "dashboard", owner: bool = True) -> str:
    """Add a look to the channel's insert palette (`use` = when to use it), or take it out (`use` None), editing
    rules.yaml in place and keeping every comment. The looks are the folders of the library's styles/."""
    if not inserts.ID_RE.fullmatch(style or ""):
        raise ValueError("not a style")
    p = bible_dir(slug) / "rules.yaml"
    if not p.exists():
        raise ValueError("this channel has no playbook yet")
    text = p.read_text()
    if not re.search(r"^inserts:", text, re.M):
        text = text.rstrip("\n") + "\n" + inserts.BLOCK
    lines = text.splitlines()
    top = next(i for i, l in enumerate(lines) if l.startswith("inserts:"))
    end = next((i for i in range(top + 1, len(lines)) if lines[i].strip() and not lines[i][0].isspace() and not lines[i].startswith("#")), len(lines))
    at = next((i for i in range(top + 1, end) if re.match(r"^\s+styles:", lines[i])), None)
    if at is None:
        lines.insert(end, "  styles: {}"); at, end = end, end + 1
    ind = len(lines[at]) - len(lines[at].lstrip())
    kids = [i for i in range(at + 1, end) if lines[i].strip() and not lines[i].lstrip().startswith("#")
            and len(lines[i]) - len(lines[i].lstrip()) > ind]
    have = {lines[i].split(":", 1)[0].strip(): i for i in kids}
    if use is None:
        if style not in have:
            raise ValueError(f"{style} is not in the palette")
        del lines[have[style]]
        if len(kids) == 1:
            lines[at] = re.sub(r"styles:\s*", "styles: {}".ljust(32 - ind) if "#" in lines[at] else "styles: {}", lines[at], count=1)
        said = f"{style} taken out of the insert palette"
    else:
        if not (LIB / "styles" / style / "STYLE.md").exists():
            raise ValueError(f"{style} is not a style of the library")
        use = " ".join(str(use).split())[:78]
        row = " " * (ind + 2) + f"{style}: {json.dumps(use, ensure_ascii=False)}"
        if style in have:
            lines[have[style]] = row
        else:
            lines[at] = re.sub(r"styles:\s*\{\s*\}\s*", lambda m: "styles:".ljust(len(m.group(0))), lines[at], count=1).rstrip()
            lines.insert((kids[-1] + 1) if kids else at + 1, row)
        said = f"{style} added to the insert palette"
    save_page(slug, "rules.yaml", "\n".join(lines) + "\n", via=via, owner=owner)
    return said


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
        err += scenes_info.get("insert_errors") or []
        warn += scenes_info.get("insert_warnings") or []
        if scenes_info.get("inserts"):
            facts["inserts"] = len(scenes_info["inserts"])
        ks = R.get("key_scenes")
        nk = scenes_info.get("key_count")
        if ks and nk is not None and not ks[0] <= nk <= ks[1]:
            warn.append(f"key scenes: {nk} marked, the gate reviews {ks[0]}-{ks[1]}")
    return {"errors": err, "warnings": warn, "facts": facts}


# --- Shorts lint (bible/rules.yaml `shorts:`) ---------------------------------------------
_STOP = set("the a an and or but of to in on at for with from by as is was were are be been it its this that these those they them their he she his her "
            "we you i not no so than then there here when while which who whom what why how all any some one two three four five six seven eight nine ten "
            "had has have did does do into out over under up down back more most very just also only even still".split())
_YEAR_WORDS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
_GREET = ("hello", "hi ", "hey", "welcome", "good morning", "good evening", "what's up", "whats up", "greetings")
_TURN = ("but", "except", "until", "then")
_NOT_PICTURE = {"terrain"}   # ink in the background; not a change the eye reads


def short_events(doc: dict) -> list[float]:
    """Times (s) of picture changes in a resolved scenes doc: every scene start except terrain, plus a plate leaving. Caption cards are not counted."""
    ev = []
    for sc in doc.get("scenes", []):
        if sc.get("type") in _NOT_PICTURE:
            continue
        for k in ("at", "until"):
            v = sc.get(k)
            if isinstance(v, (int, float)) and (k == "at" or sc.get("type") == "plate"):
                ev.append(float(v))
        for sub in (sc.get("captions") or []) if sc.get("type") == "plate" else []:   # a plate's own text cards
            if isinstance(sub.get("at"), (int, float)):
                ev.append(float(sub["at"]))
    return sorted(ev)


def lint_short(slug: str, text: str, events: list[float], seconds: float | None = None) -> dict:
    """Checks a native Short against bible/rules.yaml `shorts`. text = narration; events = picture-change times in s (short_events);
    seconds = measured narration length, else estimated at 160 wpm. Returns {"errors": [...], "warnings": [...], "facts": {...}}."""
    R = rules(slug).get("shorts", {})
    err, warn, facts = [], [], {}
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#")).strip()
    if not text:
        return {"errors": ["no narration"], "warnings": [], "facts": {}}
    words = re.findall(r"[A-Za-z0-9'’\-]+", text)
    n = len(words)
    sents = _sentences(text)
    first, last = sents[0], sents[-1]
    measured = seconds is not None
    secs = seconds if measured else n / 160 * 60
    facts.update(words=n, seconds=round(secs, 1), seconds_measured=measured, hook_words=_words(first), sentences=len(sents))
    wlo, whi = R.get("words", [75, 140])
    if not wlo <= n <= whi:
        err.append(f"{n} words; a Short is {wlo} to {whi}")
    slo, shi = R.get("seconds", [28, 58])
    if not slo <= secs <= shi:
        err.append(f"{secs:.0f} s ({'measured' if measured else 'estimated at 160 wpm'}); a Short is {slo} to {shi} s")
    hmax = R.get("hook_max_words", 9)
    if _words(first) > hmax:
        err.append(f"hook is {_words(first)} words ('{first[:60]}'); at most {hmax}")
    low = text.lower()
    fl = first.lower().strip(" \"'“")
    if fl.startswith("did you know"):
        err.append("opens with 'did you know'")
    if re.match(r"in\s+(\d{3,4}\b|(?:%s)\b)" % "|".join(_YEAR_WORDS), fl):
        err.append("opens with a year ('In <year>'): start on the stakes, not the date")
    if fl.startswith("let me tell you"):
        err.append("opens with 'let me tell you'")
    if any(fl.startswith(g) for g in _GREET):
        err.append("opens with a greeting")
    if re.search(r"subscribe", low):
        err.append("spoken call to action ('like and subscribe'): the loop is the call to action")
    # picture changes
    mx = R.get("picture_change_max_s", 3)
    pts = sorted({0.0, *[e for e in events if 0 <= e <= secs], secs})
    gaps = [(b - a, a) for a, b in zip(pts, pts[1:])]
    gap, at = max(gaps) if gaps else (0, 0)
    facts.update(events=len(events), longest_gap_s=round(gap, 1), longest_gap_at_s=round(at, 1))
    if not events:
        warn.append("no picture events given: picture-change check skipped")
    elif gap > 2 * mx:
        err.append(f"nothing changes on screen for {gap:.1f} s (from {at:.1f} s); at most {mx} s, error past {2 * mx} s")
    elif gap > mx:
        warn.append(f"longest gap between picture changes is {gap:.1f} s (from {at:.1f} s); aim for {mx} s or less")
    # the turn
    lo, hi = R.get("rehook_at", [0.4, 0.6])
    toks = [w.lower() for w in words]
    hit = [i / max(n - 1, 1) for i, w in enumerate(toks) if w in _TURN and lo <= i / max(n - 1, 1) <= hi]
    facts["turn_at"] = round(hit[0], 2) if hit else None
    if not hit:
        warn.append(f"no turn word ({', '.join(_TURN)}) between {int(lo * 100)} and {int(hi * 100)}% of the words")
    # loop
    content = lambda t: {w for w in re.findall(r"[a-z']+", t.lower().replace("’", "'")) if len(w) > 3 and w not in _STOP}
    shared = content(first) & content(last)
    facts["loop_words"] = sorted(shared)
    if not shared:
        warn.append("last sentence shares no content word with the first: it will not read as a loop")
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


KEY_AUTO = 16      # key scenes picked from the channel's candidates when the brief names none


def build_pictures(r, d: Path, out: Path, R: dict, hook: bool, log) -> dict:
    """Stills of the cold open and the key scenes, and the cold open as video, for any channel: the recipe says when
    things happen and draws frames (timeline / render_stills / render_clip); everything else is decided here."""
    import shutil
    from PIL import Image
    tl = r.timeline(d, out, R, hook=hook, log=log)
    notes, hook_end, dur = list(tl.get("notes") or []), tl.get("hook_end") or 0, tl["seconds"]
    step = float((R.get("long", {}).get("hook") or {}).get("still_step_s", 3))
    while hook_end and hook_end / step > 20:
        step += 1
    shots = [(round(.6 + k * step, 2), "hook", f"{int(.6 + k * step)}s") for k in range(int(max(0, hook_end - .6) / step) + 1)] if hook_end else []
    try:
        brief = json.loads((out / "brief.json").read_text())
    except (OSError, ValueError):
        brief = {}
    keys = [(float(tl["cue"](k["at"])), "key", str(k.get("label", ""))) for k in brief.get("key_scenes") or []]
    key_count = len(keys) if keys else None
    if not keys:
        cand = sorted(tl.get("auto_keys") or [])
        n = min(KEY_AUTO, len(cand))
        keys = sorted({(cand[int(i * len(cand) / n)][0], "key", cand[int(i * len(cand) / n)][1]) for i in range(n)}) if n else []
        if keys:
            notes.append("Key scenes were picked from the scene file (the brief names none).")
    shots += [(round(t, 2), g, lab) for t, g, lab in sorted(k for k in keys if 0 <= k[0] < dur)]
    # inserts: set pieces in another look from the channel's palette (pipeline/inserts.py). Two stills of each are
    # always in the pack, and any still or hook frame that falls inside one is drawn by the insert's own page.
    S, segs, ierr, iwarn = inserts.settings(R), [], [], []
    try:
        segs = inserts.plan(d, tl["cue"], dur)
    except ValueError as e:
        ierr.append(f"inserts: {e}")
    if segs:
        e_, iwarn = inserts.check(segs, S, hook_end, r.can_insert)
        ierr += e_
        segs = [s for s in segs if (s["dir"] / "index.html").exists()]      # only what can be drawn
        for s in segs:
            inserts.write_slot(s, tl.get("caps"), draft=True)
            n = s["t1"] - s["t0"]
            shots += [(round(s["t0"] + n * f, 2), "key", f"insert {s['style']}: {s['label']}") for f in (.35, .75)]
    sd = out / "stills"
    shutil.rmtree(sd, ignore_errors=True)
    sd.mkdir(parents=True)
    stills = []
    if shots:
        times = sorted({t for t, _, _ in shots})
        log(f"rendering {len(times)} stills ({tl['timing']} timing)")
        own = [t for t in times if not inserts.find(segs, t)]
        made = r.render_stills(d, tl.get("state"), own, sd) if own else {}
        for s in segs:
            mine = [t for t in times if s["t0"] <= t < s["t1"]]
            if mine:
                made.update(inserts.stills(s, mine, sd))
        for i, (t, g, lab) in enumerate(shots):
            slug_ = re.sub(r"[^a-z0-9]+", "-", lab.lower()).strip("-")[:28]
            name = f"{i + 1:02d}-{g}-{int(t // 60)}m{int(t % 60):02d}" + (f"-{slug_}" if g == "key" and slug_ else "") + ".jpg"
            im = Image.open(made[t]).convert("RGB")
            im.resize((1280, 1280 * im.height // im.width)).save(sd / name, quality=86)
            stills.append({"file": f"stills/{name}", "t": t, "group": g, "label": lab})
        for f in set(made.values()):
            Path(f).unlink(missing_ok=True)
    hv = out / "hook.mp4"
    waiting = tl.get("waiting")       # the recipe queued the cold open's narration (Chatterbox): no hook clip this time
    if waiting:
        notes.append(waiting)
    if hook and hook_end and not waiting:
        full, audio = tl.get("full_video"), tl.get("hook_audio")
        hook_segs = [s for s in segs if s["t0"] < hook_end]
        src = f"cut:{full.stat().st_mtime_ns}" if full else f"render:{tl.get('key')}:{audio.stat().st_mtime_ns if audio else 0}"
        src += "".join(f":{s['id']}={inserts.key(s)}" for s in hook_segs) if not full else ""
        kf = out / "hook.mp4.key"
        if not (hv.exists() and kf.exists() and kf.read_text() == src):
            small = ["-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]
            if full:
                log("hook: cut from the existing render")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(full), "-t", str(hook_end), *small, str(hv)], check=True)
            else:
                log(f"hook: rendering {hook_end:.0f} s")
                rawv = out / "hook_raw.mp4"
                inserts.render_range(lambda a, b, f: r.render_clip(d, tl.get("state"), a, b, f), hook_segs, 0, hook_end, rawv,
                                     os.environ.get("WORKERS", "6"))
                sound = ["-i", str(audio)] if audio else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                loud = ["-af", "loudnorm=I=-14:TP=-1:LRA=11"] if audio else []
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(rawv), *sound, "-t", str(hook_end), *loud,
                                "-map", "0:v", "-map", "1:a", *small, str(hv)], check=True)
                rawv.unlink()
            kf.write_text(src)
        notes.append("hook.mp4 is cut from the existing render, with its music and effects." if full else
                     "hook.mp4 has the narration only: music and effects are added in the draft render." if audio else
                     "hook.mp4 is silent: there is no narration of the cold open yet.")
    return {"stills": stills, "timing": tl["timing"], "seconds": dur, "notes": notes, "voice": tl.get("voice"), "waiting": waiting,
            "inserts": [{"id": s["id"], "style": s["style"], "label": s["label"], "t0": s["t0"], "t1": s["t1"]} for s in segs],
            "scenes": {"events": sorted(set(tl.get("events") or []) | {s["t0"] for s in segs}), "hook_end": hook_end, "seconds": dur,
                       "key_count": key_count, "inserts": [s["id"] for s in segs], "insert_errors": ierr, "insert_warnings": iwarn}}


def pack(slug: str, vid: str, force: bool = False, hook: bool = True) -> int:
    r = recipe.get(slug)
    if not r.can_direct:
        sys.exit(f"{slug}: this channel's recipe cannot draw a direction pack yet (timeline / render_stills / render_clip)")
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
    res = build_pictures(r, d, out, R, hook, lambda m: print(m, flush=True))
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
        "inserts": res.get("inserts") or [],
        "thumbs": "thumbs.jpg" if has_thumbs else None,
        "lint": {"errors": len(rep["errors"]), "warnings": len(rep["warnings"])},
        "bible_version": bible_status(slug).get("version"),
    }
    renderq.progress(d, "ready")
    if rep["errors"] and not force:
        (out / "pack.json").unlink(missing_ok=True)
        print(f"\npack NOT written: {len(rep['errors'])} error(s). Fix them and run again (or --force). Stills are in {out.relative_to(ROOT)}")
        return 2
    if res.get("waiting"):
        (out / "pack.json").unlink(missing_ok=True)
        print(f"\npack NOT written yet: {res['waiting']} The stills and the sheet are in {out.relative_to(ROOT)}: check them now. "
              "Do not run the pack again for the hook; the queue does it.")
        return 0
    (out / "pack.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\npack ready in {manifest['seconds_to_build']} s: {out.relative_to(ROOT)} "
          f"({len(stills)} stills, hook {'yes' if manifest['hook'] else 'no'}, {len(rep['warnings'])} warnings)")
    return 0


def check_inserts(slug: str, vid: str) -> int:
    """Lint a film's inserts against the channel's palette and draw two stills of each into direction/inserts/:
    seconds, no narration and no render queue. For the writer while directing an insert."""
    r = recipe.get(slug)
    d = gates.vdir(r.code, vid)
    out = d / "direction"
    out.mkdir(exist_ok=True)
    R = rules(slug)
    tl = r.timeline(d, out, R, hook=False, log=lambda m: print(m, flush=True))
    try:
        segs = inserts.plan(d, tl["cue"], tl["seconds"])
    except ValueError as e:
        print("ERROR  ", e)
        return 2
    if not segs:
        print("no inserts.json in this video folder")
        return 0
    err, warn = inserts.check(segs, inserts.settings(R), tl.get("hook_end") or 0, r.can_insert)
    sd = out / "inserts"
    for s in segs:
        n = s["t1"] - s["t0"]
        print(f"{s['id']}: {s['style']}, {int(s['t0'] // 60)}:{int(s['t0'] % 60):02d} for {n:.1f} s ({tl['timing']} timing)")
        if (s["dir"] / "index.html").exists():
            inserts.write_slot(s, tl.get("caps"), draft=True)
            for t, f in inserts.stills(s, [round(s["t0"] + n * x, 2) for x in (.35, .75)], sd).items():
                print("  still", f.relative_to(ROOT))
    for w in warn:
        print("warning", w)
    for e in err:
        print("ERROR  ", e)
    return 2 if err else 0


def main(a: list[str]) -> int:
    if len(a) >= 3 and a[0] == "pack":
        return pack(a[1], a[2], force="--force" in a, hook="--no-hook" not in a)
    if len(a) >= 3 and a[0] == "inserts":      # inserts <slug> <video>: lint the film's inserts, two stills of each
        return check_inserts(a[1], a[2])
    if len(a) >= 3 and a[0] == "insert-style":  # insert-style <slug> <style> [when to use it | --remove]
        print(set_insert_style(a[1], a[2], None if "--remove" in a else " ".join(a[3:]), via="cli", owner=False))
        return 0
    if len(a) >= 3 and a[0] == "lint":
        rep = lint(a[1], a[2])
        d = gates.vdir(recipe.get(a[1]).code, a[2]) / "direction"
        d.mkdir(exist_ok=True)
        (d / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if rep["errors"] else 0
    if len(a) >= 3 and a[0] == "lint-short":   # lint-short <slug> <narration.txt> [scenes-doc.json]
        doc = json.loads(Path(a[3]).read_text()) if len(a) > 3 else {}
        rep = lint_short(a[1], Path(a[2]).read_text(), short_events(doc), doc.get("audio") or None)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 2 if rep["errors"] else 0
    if len(a) == 2 and a[0] == "rules":
        print(yaml.safe_dump(rules(a[1]), sort_keys=False, allow_unicode=True))
        return 0
    if len(a) >= 2 and a[0] == "approve-bible":
        via = a[a.index("--via") + 1] if "--via" in a else "cli"
        print(approve_bible(a[1], via))
        return 0
    if len(a) == 2 and a[0] == "new-bible":
        print("\n".join(new_bible(a[1])) or "nothing to add: every page exists")
        return 0
    if len(a) == 2 and a[0] == "bible":
        print(json.dumps(bible_status(a[1]), indent=2))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

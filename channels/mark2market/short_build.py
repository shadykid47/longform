#!/usr/bin/env python3
"""Mark2Market native Short: a vertical 1080x1920 film of its own in the Isometric Dossier look (iso/vertical.js, a real
portrait layout, not a letterboxed 16:9 frame). Same contract as channels/fallen-crowns/short_build.py.

  .venv/bin/python channels/mark2market/short_build.py channels/mark2market/videos/<id> <short-id> [--check] [--stills] [--force] [--title T]

News Shorts with no long film live in channels/mark2market/videos/_radar/shorts/<short-id>/. The usual run:
  1. on the server: ... short_build.py channels/mark2market/videos/_radar <short-id> --check
     queues the Chatterbox narration and stops (exit 3); when the voice is back the queue runs the same command again:
     words.json, page/short.json and the Shorts lint (lint.json). Fix narration.txt / scenes.json until it is clean.
  2. stills and the film go through the render queue (GCP / RunPod worker), never inline on the server. Run without --check
     on the server and the builder queues itself as a render:short job with --here (the worker renders in place); by hand:
     .venv/bin/python -m pipeline.renderq submit --channel mark2market --video _radar --kind render:short \\
         --title "M2M native Short: <short-id>" -- .venv/bin/python channels/mark2market/short_build.py channels/mark2market/videos/_radar <short-id> --here [--stills]
     (--video is the film folder, _radar here: the worker sends back only that folder, so every output lives inside it.
     While that job runs, do not edit files in the folder on the server: the copy coming back wins. The CLI keeps one active
     render:short job per channel + folder; a second one returns the first job's id, so queue the next Short after it, or let
     the builder queue itself, which queues one job per Short.)

Input folder <video>/shorts/<short-id>/:
  narration.txt   the numbers in bible/rules.yaml `shorts` (words, seconds, hook_max_words, rehook_at: read at run time) and
                  bible/shorts.md: hook first, a turn word at 40-60 %, the last line leads back into the first. Analysis only:
                  no advice, no price targets. Numbers as spoken ("two hundred fifty billion dollars"): the captions show them
                  as figures ("$250 billion"); one to nine stay words. Lines starting with # are notes, not narrated.
  scenes.json     {"file": "CASE FILE: <SUBJECT>", "tag": "REPORTED" | "ESTIMATE" (red stamp in the HUD, every frame),
                   "footnote": "...", "keywords": [names shown in yellow], "hero": "#hex",
                   "music": need | track id | cue sheet (pipeline/music.py sheet(); absent = bible music.short.default),
                   "scenes": [...]}: scene types exhibit / headline / board and their items (iso/README.md "Vertical Shorts").
                  Every "at" / "arrive" / "until" is a narration cue ("word", "word#2", "two words", "word+0.4", "end") or
                  seconds. A new picture (scene or item) at least every picture_change_max_s seconds; the hook frame reads at 0 s.
  package.json    optional: {"title", "description", "tags", "ig_caption", "sources"} copied into the manifest entry
  sources.md      where every figure comes from
Each step is skipped when its output exists (delete the file to redo it; picture.key notes what the picture was made from, and a
change to the doc or the iso code makes the picture, events and mix again):
  narration.wav   Chatterbox through the narration queue (pipeline/macnarr.py: RunPod pod first, the Mac as backup), M2M's voice;
                  the command stops with exit 3 and is queued again (same flags) for when the voice is back. Kokoro on the server only
                  with the owner's permission (Queue page) and both Chatterbox machines switched off.
  words.json      word times (faster-whisper small.en); page/ is restaged every run: links to iso/ + short.json (the resolved doc)
  --check         stop after the doc and print the Shorts lint (tools/direction.py lint_short) -> lint.json; exit 2 on errors
  --variant a,b   the Short in other looks (looks of bible/rules.yaml `inserts:`), same narration and music: each look is a page in
                  shorts/<short-id>/variants/<look>/page (+ look.json); output shorts/variants/<short-id>--<look>.mp4 and the manifest's
                  "variants". The owner picks one on the dashboard (pipeline/short_variants.py pick). Never touches the Short's own file.
  --variant a,b   the Short in other looks (looks of bible/rules.yaml `inserts:`), same narration and music: each look is a page in
                  shorts/<short-id>/variants/<look>/page (+ look.json); output shorts/variants/<short-id>--<look>.mp4 and the manifest's
                  "variants"; the owner picks one on the dashboard (pipeline/short_variants.py pick). Never touches the Short's own file.
  --stills        contact sheet only: the hook (0 s, 1 s), a frame every 3 s and every scene fully built -> sheet.jpg
  default         picture.mp4 (Lemo-Opuscar video.mjs) and events.json (the page's sound cues) -> narration + SFX (iso/mix.py banks)
                  + ducked music (pipeline/music.py) + two-pass loudnorm -14 LUFS / -2 dBTP -> <video>/shorts/<short-id>.mp4 and
                  <short-id>_reel.mp4 (< 10 MB), and an UNAPPROVED entry in <video>/shorts/shorts.json (kind and lane "native").
                  Approving, scheduling and posting are the owner's, on the dashboard.
"""
import argparse
import difflib
import hashlib
import importlib.util as _u
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
SLUG = "mark2market"
ISO = HERE / "iso"
LIB = Path(os.environ.get("LIB", Path.home() / "lemo-opuscar"))
VW, VH, FPS = 1080, 1920, 24
TIME_KEYS = {"at", "arrive", "until"}
STAGE = ["vertical.js", "engine.js", "props.js", "ui.js", "pal.js", "paper", "fonts", "design.gen.css", "design.gen.json"]
PAUSE_SENTENCE, PAUSE_PARAGRAPH = .15, .40     # as Fallen Crowns' Shorts; the stock voice already runs near the top of the bible pace


def scoped(cmd):
    """memory-capped like every render on the shared server (SHORTS_NO_SCOPE=1 to skip)"""
    if shutil.which("systemd-run") and not os.environ.get("SHORTS_NO_SCOPE"):
        return ["systemd-run", "--scope", "-q", "-p", f"MemoryMax={os.environ.get('SHORTS_MEM', '2500M')}", *cmd]
    return cmd


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd)[:220], flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def script_text(path):
    """narration.txt without # note lines"""
    return "\n".join(l for l in Path(path).read_text().splitlines() if not l.lstrip().startswith("#")).strip() + "\n"


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


# ---------------------------------------------------------------- spoken numbers -> figures (captions only)
_ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_SCALES = ("thousand", "million", "billion", "trillion")


def _parts(w):
    return [p for p in re.sub(r"[^a-z\-]", "", w.lower()).split("-") if p]


def _is_num(w):
    ps = _parts(w)
    return bool(ps) and all(p in _ONES or p in _TENS or p == "hundred" for p in ps)


def number_spans(raw):
    """spoken numbers in the narration words -> [(i0, i1, figure)] (i1 exclusive): "two hundred fifty billion dollars" ->
    "$250 billion", "fifty-three" -> "53", "one billion dollars" -> "$1 billion", "eighteen thousand" -> "18,000".
    One to nine with no scale, "dollars" or "percent" after them stay words (house style). A number never runs past punctuation."""
    out, i = [], 0
    while i < len(raw):
        if not _is_num(raw[i]):
            i += 1
            continue
        j, toks = i, []
        while j < len(raw) and _is_num(raw[j]):
            toks += _parts(raw[j]); j += 1
            if raw[j - 1][-1] in ".,;:?!":
                break
        total, cur = 0, 0
        for p in toks:
            if p in _ONES:
                cur += _ONES[p]
            elif p in _TENS:
                cur += _TENS[p]
            else:
                cur = max(cur, 1) * 100
        val, scale, dollars, pct = total + cur, "", False, False
        open_ = raw[j - 1][-1] not in ".,;:?!"
        if open_ and j < len(raw) and _parts(raw[j]) and _parts(raw[j])[0] in _SCALES:
            scale = _parts(raw[j])[0]; open_ = raw[j][-1] not in ".,;:?!"; j += 1
        if open_ and j < len(raw) and _parts(raw[j]) and _parts(raw[j])[0] in ("dollars", "dollar"):
            dollars = True; j += 1
        elif open_ and j < len(raw) and _parts(raw[j]) and _parts(raw[j])[0] == "percent":
            pct = True; j += 1
        if val < 10 and not (scale or dollars or pct):
            i = j
            continue
        s = f"{val * 1000:,}" if scale == "thousand" else f"{val:,}" + (f" {scale}" if scale else "")
        s = ("$" if dollars else "") + s + ("%" if pct else "")
        tail = re.search(r"[.,;:?!]+$", raw[j - 1])
        out.append((i, j, s + (tail.group(0) if tail else "")))
        i = j
    return out


def cards(raw, times, heard, end, M=4):
    """caption cards of up to M units: split at punctuation, a clause longer than M units is cut into balanced cards
    (5 -> 3+2); a spoken number is one unit and shows as a figure; trailing commas and full stops are dropped"""
    ends = {round(w["s"], 3): w["e"] for w in heard}
    spans = {a: (b, s) for a, b, s in number_spans(raw)}
    clauses, cur = [], []
    for i, w in enumerate(raw):
        cur.append(i)
        if w[-1] in ".,;:?!" or i == len(raw) - 1:
            clauses.append(cur); cur = []
    merged = []
    for c in clauses:   # a one-word clause ("So,") joins the next clause when the sentence goes on
        if merged and len(merged[-1]) == 1 and raw[merged[-1][0]][-1] == "," and len(merged[-1]) + len(c) <= M + 1:
            merged[-1] = merged[-1] + c
        else:
            merged.append(c)
    out = []
    for c in merged:
        units, k = [], 0
        while k < len(c):
            i = c[k]
            if i in spans and spans[i][0] - 1 <= c[-1]:
                b, s = spans[i]; units.append((list(range(i, b)), s)); k += b - i
            else:
                units.append(([i], raw[i])); k += 1
        n = len(units); g = -(-n // M); base, extra = divmod(n, g)
        pos = 0
        for j in range(g):
            m = base + (1 if j < extra else 0); grp = units[pos:pos + m]; pos += m
            idx = [i for u in grp for i in u[0]]
            a, last = times[idx[0]], times[idx[-1]]
            nxt = times[idx[-1] + 1] if idx[-1] + 1 < len(raw) else end
            b = min(max(ends.get(round(last, 3), last + .35) + .15, a + .7), nxt if nxt > a else a + .7)
            txt = re.sub(r"[.,;:]+$", "", " ".join(u[1] for u in grp))
            out.append([round(a, 3), round(b, 3), txt])
    return out


def keywords(raw, extra=()):
    """names shown in yellow on the caption pill: words capitalised inside a sentence, plus scenes.json "keywords" """
    kw = {norm(w) for w in extra if norm(w)}
    for i, w in enumerate(raw):
        if i and raw[i - 1][-1] not in ".?!" and re.match(r"^[A-Z][A-Za-z]", w):
            kw.add(norm(w))
    return sorted(kw)


# ---------------------------------------------------------------- narration, words, cues
def transcribe(wav, out):
    import numpy as np
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(pcm, dtype=np.float32), language="en", word_timestamps=True, vad_filter=False)
    out.write_text(json.dumps([{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in (s.words or [])], indent=1))


def align(raw, heard):
    """time of every script word: the matching heard word's start; unmatched words (spoken numbers the transcript
    writes as figures) interpolated between their neighbours"""
    script, hw = [norm(w) for w in raw], [norm(w["w"]) for w in heard]
    times = [None] * len(script)
    for a, b, n in difflib.SequenceMatcher(None, script, hw, autojunk=False).get_matching_blocks():
        for k in range(n):
            times[a + k] = heard[b + k]["s"]
    known = [i for i, t in enumerate(times) if t is not None]
    if not known:
        sys.exit("no narration word matched the transcript")
    for i in range(len(times)):
        if times[i] is None:
            lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
            times[i] = times[hi] if lo is None else times[lo] if hi is None else times[lo] + (times[hi] - times[lo]) * (i - lo) / (hi - lo)
    return times, len(known)


class Cues:
    def __init__(self, raw, times, end):
        self.idx = {}
        for i, w in enumerate(raw):
            self.idx.setdefault(norm(w), []).append(times[i])
        self.words, self.times, self.end = [norm(w) for w in raw], times, end

    def phrase(self, text):
        q = [norm(w) for w in text.split() if norm(w)]
        n = len(q)
        return [self.times[i] for i in range(len(self.words) - n + 1) if self.words[i:i + n] == q]

    def __call__(self, v, where):
        if isinstance(v, (int, float)) or v is None:
            return v
        m = re.fullmatch(r"\s*(.+?)(?:#(\d+))?\s*([+-]\s*[\d.]+)?\s*", str(v))
        if not m:
            sys.exit(f"{where}: bad time {v!r}")
        word, occ, off = m.group(1).strip(), int(m.group(2) or 1), float((m.group(3) or "0").replace(" ", ""))
        if word == "end":
            return round(self.end + off, 3)
        hits = self.phrase(word) if " " in word else self.idx.get(norm(word), [])
        if len(hits) < occ:
            sys.exit(f"{where}: cue {v!r}: '{word}' is spoken {len(hits)} time(s) in narration.txt")
        return round(hits[occ - 1] + off, 3)


def resolve(node, cue, where="scenes"):
    if isinstance(node, dict):
        return {k: (cue(v, f"{where}.{k}") if k in TIME_KEYS else resolve(v, cue, f"{where}.{k}")) for k, v in node.items()}
    if isinstance(node, list):
        return [resolve(v, cue, f"{where}[{i}]") for i, v in enumerate(node)]
    return node


def narrate(d, sd, text, rules):
    """narration.wav through the Chatterbox queue; exits 3 when it was queued"""
    from pipeline import design, macnarr
    dv = {**design.voice_default(SLUG), **design.voice(SLUG)}
    voice, speed = dv["voice"], float(rules.get("speed", 1.0))
    wav = sd / "narration.wav"
    if macnarr.use_mac():
        if not (ROOT / "logs" / "queue").is_dir():
            sys.exit("narration.wav is missing and this machine has no queue (a render worker): run --check on the server first")
        src = sd / "narration.tts.txt"
        src.write_text(text)
        item = {"script": macnarr.rel(src), "out": macnarr.rel(wav), "report": macnarr.rel(sd / "narration-qa.md"),
                "voice": voice, "speed": speed, "slug": SLUG, "opts": {"pause_sentence": PAUSE_SENTENCE, "pause_paragraph": PAUSE_PARAGRAPH},
                "cb_voice": (design.voice(SLUG).get("cb_voice") or "stock")}
        # the same command (same flags) runs again on the server when the voice is back; a render step then goes to the queue
        flags = [a for a in sys.argv[3:] if a != "--here"]
        if "--check" in flags and "--queue-renders" not in flags:
            flags.append("--queue-renders")   # the run after narration also queues the renders (pipeline/short_variants.queue_renders)
        jid = macnarr.request(channel=SLUG, video=f"{d.name}/shorts/{sd.name}", title=f"Narration of Short {sd.name}", items=[item],
                              then=[sys.executable, str(Path(__file__).resolve()), str(d), sd.name, *flags],
                              then_title=f"Short {sd.name}: build after narration")
        print(f"narration queued for Chatterbox ({jid}); this command is queued again when the voice is back. Nothing to do until then.")
        sys.exit(3)
    # Kokoro on the server: only when the owner allowed it on the Queue page and both Chatterbox machines are off
    from pipeline.narrate import Narrator
    r = Narrator(voice, speed, SLUG, pause_sentence=PAUSE_SENTENCE, pause_paragraph=PAUSE_PARAGRAPH).chapter(text, wav, sd / "narration-qa.md")
    print("narrate:", json.dumps(r))


def on_server():
    """the render server keeps the queue (logs/queue); the GCP / RunPod workers get no logs/ folder"""
    return (ROOT / "logs" / "queue").is_dir()


def queue_render(d, sid, stills=False, force=False, variant=""):
    """stills / the film never render inline on the server: queue this builder as a render:short job (GCP or RunPod worker).
    One job per Short (two Shorts of one folder still run one after the other: same channel + video)."""
    from pipeline import renderq as rq
    # --here: the worker renders in place (a worker may keep its own logs/queue; it must never queue the job again)
    argv = [".venv/bin/python", str(Path(__file__).resolve().relative_to(ROOT)), str(d.relative_to(ROOT)), sid,
            *(["--stills"] if stills else []), *(["--force"] if force else []), *(["--variant", variant] if variant else []), "--here"]
    for j in rq.load()["jobs"]:
        if j["status"] in rq.ACTIVE and j.get("argv") == argv:
            return j["id"]
    return rq.submit(channel=SLUG, video=d.name, kind="render:short", title=f"M2M native Short{' stills' if stills else ''}{' looks ' + variant if variant else ''}: {sid}",
                     argv=argv, dedupe=False)


def picture_key(pg):
    """what the picture depends on: the resolved doc and the iso sources the page loads. When it changes, the picture,
    events and mix are made again instead of reusing the old files."""
    h = hashlib.sha1((pg / "short.json").read_bytes())
    for name in sorted(STAGE) + ["short.html"]:
        p = ISO / name
        for f in (sorted(p.rglob("*")) if p.is_dir() else [p]):
            if f.is_file() and f.suffix in (".js", ".html", ".css", ".json"):
                h.update(str(f.relative_to(ISO)).encode())
                h.update(f.read_bytes())
    return h.hexdigest()[:16]


def stage(sd, doc):
    """page/: links to iso/ (relative, valid on any machine) + index.html -> iso/short.html + the resolved short.json"""
    pg = sd / "page"
    pg.mkdir(exist_ok=True)
    for name in STAGE + ["index.html"]:
        target = ISO / ("short.html" if name == "index.html" else name)
        link = pg / name
        if not target.exists():
            continue
        rel = os.path.relpath(target, pg)
        if link.is_symlink() and os.readlink(link) == rel:
            continue
        if link.is_dir() and not link.is_symlink():
            shutil.rmtree(link)
        elif link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(rel)
    (pg / "short.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    return pg


def build_doc(d, sd, key, rules):
    """narration -> words -> resolved doc (page/short.json). Returns (doc, audio seconds, text)"""
    text = script_text(sd / "narration.txt")
    wav, words_f = sd / "narration.wav", sd / "words.json"
    if not wav.exists():
        narrate(d, sd, text, rules)
    if not words_f.exists():
        transcribe(wav, words_f)
    heard = json.loads(words_f.read_text())
    audio = duration(wav)
    raw = [w for w in text.split() if norm(w)]
    times, matched = align(raw, heard)
    print(f"narration {audio:.1f}s, {matched}/{len(raw)} words matched")
    src = json.loads((sd / "scenes.json").read_text())
    cue = Cues(raw, times, audio)
    scenes = resolve(src["scenes"], cue)
    mus = src.get("music")
    mus = resolve(mus, cue, "music") if isinstance(mus, list) else mus
    doc = {"id": key, "dur": round(audio + .6, 2), "audio": round(audio, 2),
           "caps": cards(raw, times, heard, audio, int(rules.get("captions_max_words", 4))),
           "kw": keywords(raw, src.get("keywords") or []), "file": src.get("file") or "CASE FILE", "tag": src.get("tag"),
           "footnote": src.get("footnote"), "hero": src.get("hero"), "scenes": scenes, "music": mus}
    return doc, audio, text


def events(doc):
    """picture changes for the lint: every scene start, a sheet's number landing, every item arrival (bars one by one)"""
    ev = []
    for sc in doc["scenes"]:
        ev += [float(sc[k]) for k in ("at", "arrive") if isinstance(sc.get(k), (int, float))]
        if sc.get("type") == "exhibit" and not isinstance(sc.get("arrive"), (int, float)) and isinstance(sc.get("at"), (int, float)):
            ev.append(float(sc["at"]) + .2)          # the sheet's number lands just after the wipe
        for it in sc.get("items") or []:
            if isinstance(it.get("at"), (int, float)):
                ev.append(float(it["at"]))
            ev += [float(b["at"]) for b in it.get("bars") or [] if isinstance(b.get("at"), (int, float))]
    return sorted(ev)


# ---------------------------------------------------------------- picture, sound
def stills(sd, pg, doc):
    """contact sheet: the hook (0 s, 1 s), a frame every 3 s and every scene fully built (.5 s before it leaves)"""
    dur = float(doc["dur"])
    out = sd / "stills"
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    starts = [float(s["at"]) for s in doc["scenes"]] + [dur]
    settled = [round(max(b - .5, a), 1) for a, b in zip(starts, starts[1:])]
    pts = sorted({0.0, 1.0, *[x * 3.0 for x in range(1, int(dur // 3) + 1)], *settled, round(max(dur - .3, 0), 1)})
    run(scoped(["node", "core/render/still.mjs", str(pg), *[f"{t:.1f}" for t in pts], "--size", f"{VW}x{VH}", "--out", str(out)]), cwd=LIB)
    files = sorted(out.glob("t_*.jpg"), key=lambda p: float(p.stem[2:]))
    run([sys.executable, str(LIB / "core/render/sheet.py"), str(sd / "sheet.jpg"), *files, "--cols", "6", "--w", "300"])
    print("sheet:", sd / "sheet.jpg")


def sfx_track(evs, dur, work):
    """sound effects (iso/mix.py levels and banks) on the cues `evs` [{t, type, gain}] -> work/sfx.wav of `dur` seconds"""
    import numpy as np
    from pipeline.stages import render as R
    sp = _u.spec_from_file_location("m2m_iso_mix", ISO / "mix.py"); M = _u.module_from_spec(sp); sp.loader.exec_module(M)
    SR = R.SR
    n = int(dur * SR) + 1
    placed, used, nxt, last = [], [], {}, {}
    for e in sorted(evs, key=lambda e: e["t"]):
        k = e.get("type")
        if k not in M.LEVEL or not 0 <= e["t"] <= dur or e["t"] - last.get(k, -9) < M.LEVEL[k][1]:
            continue
        files = M.bank_for(k)
        if not files:
            continue
        last[k] = e["t"]; i = nxt.get(k, 0); nxt[k] = i + 1
        f = files[i % len(files)]
        x, pk = M.load_take(f, k, e.get("d") if k == "hum" else None)
        placed.append((max(0, int(e["t"] * SR) - pk), x * np.float32(min(1.4, max(.25, e.get("gain", 1))))))
        used.append({"t": round(e["t"], 2), "type": k, "file": str(Path(f).relative_to(ROOT))})
    sfx = Path(work) / "sfx.wav"
    R._write_track(sfx, n, placed)
    (Path(work) / "sfx.json").write_text(json.dumps(used, indent=0))
    print(f"sfx: {len(used)} cues", {k: sum(1 for u in used if u["type"] == k) for k in sorted({u["type"] for u in used})})
    return sfx


def variant_sfx(sd):
    """sound-effect track of a Short's looks: the cues in shorts/<id>/variants/sfx.json ([{t, type, gain}], the same for every look)
    -> a function for short_variants.build(sfx=...)"""
    f = sd / "variants" / "sfx.json"
    if not f.exists():
        return None
    doc = json.loads(f.read_text())

    def cues():
        """a cue may carry "at": <narration cue> (word, word#2, two words, word+0.4) instead of "t" seconds: resolved on the real word times"""
        if not any("at" in e for e in doc):
            return doc
        raw = [w for w in script_text(sd / "narration.txt").split() if norm(w)]
        times, _ = align(raw, json.loads((sd / "words.json").read_text()))
        cue = Cues(raw, times, duration(sd / "narration.wav"))
        return [dict({k: v for k, v in e.items() if k != "at"}, t=cue(e["at"], "variants/sfx.json")) if "at" in e else e for e in doc]
    return lambda fd, dur=None: sfx_track(cues(), float(json.loads((sd / "words.json").read_text())[-1]["e"]) + 1.2 if dur is None else dur, fd)


def mix_and_encode(raw_pic, sd, doc, out, reel):
    """narration (-14 LUFS) + SFX on the page's cues (iso/mix.py levels and banks) + music ducked under the voice ->
    two-pass loudnorm -14 LUFS / -2 dBTP -> main file (crf 19) and the < 10 MB reel"""
    import numpy as np
    from pipeline import gates, music
    from pipeline.stages import render as R
    sp = _u.spec_from_file_location("m2m_iso_mix", ISO / "mix.py"); M = _u.module_from_spec(sp); sp.loader.exec_module(M)
    dur, SR = float(doc["dur"]), R.SR
    n = int(dur * SR) + 1
    work = sd / "mix"
    work.mkdir(exist_ok=True)
    voice = work / "voice.wav"
    R._write_track(voice, n, [(0, R._decode(sd / "narration.wav"))])
    vgain = -14.0 - R._lufs(voice)
    evs = json.loads((sd / "events.json").read_text()).get("ev", [])
    sfx = sfx_track(evs, dur, work)
    vid, sid = doc["id"].split("--s-", 1)
    sheet = music.sheet(SLUG, doc.get("music"), dur, video=f"{vid}/{sid}", kind="short", log=not gates.is_test(vid), out_dir=sd)
    print("music:", ", ".join(f"{m['at']:.0f}s {m['id']} from {m['start']:.0f}s" for m in sheet) or f"none cleared for {SLUG}")
    lvl, duck_f = music.short_bed(SLUG)   # level_db + lift, and the dip under the voice (pipeline/music.py)
    inputs = ["-i", str(voice), "-i", str(sfx)]
    fl = [f"[0:a]volume={vgain:.2f}dB,aformat=sample_rates={SR}:channel_layouts=stereo" + (",asplit=2[v1][v2]" if sheet else "[v1]"),
          f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo[s]"]
    XF = 1.5
    for j, m in enumerate(sheet):
        a = max(0.0, m["at"] - (XF / 2 if j else 0)); b = sheet[j + 1]["at"] + XF / 2 if j + 1 < len(sheet) else dur
        L, ms = round(b - a, 3), int(a * 1000)
        inputs += ["-stream_loop", "-1", "-ss", f"{m['start']:.2f}", "-i", str(m["file"])]
        fo = 1.0 if j == len(sheet) - 1 else XF
        fl.append(f"[{j + 2}:a]aresample={SR},aformat=channel_layouts=stereo,volume={m.get('gain_db', 0)}dB,atrim=0:{L},asetpts=N/SR/TB,"
                  f"afade=t=in:d={0.05 if j == 0 else XF},afade=t=out:st={max(0, L - fo):.2f}:d={fo},adelay={ms}|{ms}[m{j}]")
    mixes = ["[v1]", "[s]"]
    if sheet:
        fl.append(f"{''.join(f'[m{j}]' for j in range(len(sheet)))}amix=inputs={len(sheet)}:normalize=0:duration=longest,"
                  f"apad=whole_dur={dur},atrim=0:{dur},volume={lvl}dB[mus]")
        fl.append(f"[mus][v2]{duck_f}[duck]")
        mixes.append("[duck]")
    fl.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,atrim=0:{dur}[a]")
    premix = work / "premix.wav"
    run(scoped(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fl), "-map", "[a]", "-c:a", "pcm_f32le", str(premix)]))
    target = "I=-14:TP=-2:LRA=11"   # -2 on the WAV: AAC adds inter-sample peaks, the files read about -1 dBTP
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af", f"loudnorm={target}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR},afade=t=out:st={dur - .5:.2f}:d=0.5")
    track = work / "soundtrack.wav"
    run(scoped(["ffmpeg", "-v", "error", "-y", "-i", str(premix), "-af", af, "-c:a", "pcm_s24le", "-ar", str(SR), str(track)]))
    venc = os.environ.get("VENC") or ("libx264" if sys.platform.startswith("linux") else "h264_videotoolbox")
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(raw_pic), "-i", str(track), "-map", "0:v", "-map", "1:a", "-t", f"{dur}",
            "-r", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    vq = ["-crf", "19", "-preset", "medium"] if venc == "libx264" else ["-b:v", "10M"]
    run(scoped(base + ["-c:v", venc, *vq, "-c:a", "aac", "-b:a", "192k", str(out)]))
    kbps = max(int((9.4 * 8 * 1024) / dur) - 128, 300)   # whole file under ~9.4 MB, as shorts.py
    run(scoped(base + ["-c:v", venc, "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k", str(reel)]))
    for f in (voice, sfx, premix):
        f.unlink(missing_ok=True)


def register(d, sid, sd, doc, text, brief_title=None):
    """add or update the Short in shorts/shorts.json as kind "native"; a new entry is never approved, an existing approval
    and schedule are left alone. package.json (title, description, tags, ig_caption, sources) fills the text fields."""
    from pipeline import shorts as manifest
    m = manifest.load(d)
    entry = next((s for s in m["shorts"] if s["id"] == sid), None)
    hook = next(l for l in text.splitlines() if l.strip()).strip()
    pkg = json.loads((sd / "package.json").read_text()) if (sd / "package.json").exists() else {}
    if entry is None:
        entry = {"id": sid, "title": pkg.get("title") or brief_title or sid.replace("-", " ").title(), "approved": False}
        m["shorts"].append(entry)
    entry.update({"file": f"{sid}.mp4", "reel_file": f"{sid}_reel.mp4", "kind": "native", "lane": "native", "hook": hook,
                  "narration": f"shorts/{sid}/narration.txt", "seconds": doc["audio"],
                  "platforms": entry.get("platforms") or ["youtube", "instagram", "facebook"]})
    for k in ("title", "description", "tags", "ig_caption", "sources"):
        if pkg.get(k):
            entry[k] = pkg[k]
    entry.setdefault("approved", False)
    manifest.save(d, m)


def main():
    from pipeline import short_variants as SV
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("short")
    ap.add_argument("--check", action="store_true", help="doc + lint, then stop")
    ap.add_argument("--stills", action="store_true", help="contact sheet only")
    ap.add_argument("--force", action="store_true", help="render even when the lint has errors")
    ap.add_argument("--title", help="manifest title for a new entry (package.json wins)")
    ap.add_argument("--queue-renders", action="store_true", help="with --check, when it passes: queue the Short's render and its looks render (the run after narration sets it)")
    ap.add_argument("--variant", default="", help="comma list of looks: render the Short in each look from shorts/<id>/variants/<look>/page "
                    "(same narration, words and music; pipeline/short_variants.py) instead of the Short's own file")
    ap.add_argument("--here", action="store_true", help="render on this machine even on the render server (default there: queue it)")
    o = ap.parse_args()
    d = Path(o.folder).resolve(); sid = o.short; sd = d / "shorts" / sid; key = f"{d.name}--s-{sid}"
    for f in ("narration.txt", "scenes.json"):
        if not (sd / f).exists():
            sys.exit(f"{sd / f} is missing")
    import direction
    rules = direction.rules(SLUG).get("shorts", {})
    doc, audio, text = build_doc(d, sd, key, rules)
    if o.variant:      # the Short in other looks: same narration.wav, words.json and music, only the picture differs
        from pipeline import short_variants as SV
        if on_server() and not o.here:
            print(f"queued the looks as render:short ({queue_render(d, sid, False, o.force, o.variant)})")
            return
        for look in [x.strip() for x in o.variant.split(",") if x.strip()]:
            print("variant:", SV.build(SLUG, HERE, d, sid, look, doc, force_palette=o.force, sfx=(lambda fd, f=variant_sfx(sd): f(fd, doc['dur']) if f else None))["file"])
        return
    pg = stage(sd, doc)
    rep = direction.lint_short(SLUG, text, events(doc), audio)
    (sd / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print("lint:", json.dumps(rep, indent=2, ensure_ascii=False))
    print(f"short {doc['dur']:.1f}s, {len(doc['scenes'])} scenes, {len(doc['caps'])} caption cards")
    if o.check:
        if o.queue_renders and not rep["errors"]:
            me, vd = str(Path(__file__).resolve().relative_to(ROOT)), str(d.relative_to(ROOT))
            print("queue renders:", SV.queue_renders(SLUG, d, sid, [".venv/bin/python", me, vd, sid, "--here"],
                                                     lambda looks: [".venv/bin/python", me, vd, sid, "--variant", looks, "--here"]))
        sys.exit(2 if rep["errors"] else 0)
    if rep["errors"] and not o.force:
        sys.exit("not rendering: fix the errors above (or --force)")
    if on_server() and not o.here:
        jid = queue_render(d, sid, o.stills, o.force)
        print(f"queued {'stills' if o.stills else 'the film'} as render:short ({jid}): the GCP / RunPod worker renders it and sends the folder back")
        return
    if o.stills:
        return stills(sd, pg, doc)
    raw, out, reel = sd / "picture.mp4", d / "shorts" / f"{sid}.mp4", d / "shorts" / f"{sid}_reel.mp4"
    key, kf = picture_key(pg), sd / "picture.key"
    if kf.exists() and kf.read_text().strip() != key:
        print("scenes, narration or the iso code changed since the last render: picture, events and mix are made again")
        for f in (raw, sd / "events.json", out, reel):
            f.unlink(missing_ok=True)
    if not raw.exists():
        tmp = sd / "picture.part.mp4"
        tmp.unlink(missing_ok=True)
        run(scoped(["node", "core/render/video.mjs", str(pg), "--fps", str(FPS), "--workers", os.environ.get("WORKERS", "2"),
                    "--size", f"{VW}x{VH}", "--out", str(tmp)]), cwd=LIB)
        tmp.rename(raw)
        kf.write_text(key + "\n")
    if not (sd / "events.json").exists():
        run(scoped(["node", "core/render/events.mjs", str(pg), "--size", f"{VW}x{VH}", "--out", str(sd / "events.json")]), cwd=LIB)
    if not out.exists() or not reel.exists():
        mix_and_encode(raw, sd, doc, out, reel)
    register(d, sid, sd, doc, text, o.title)
    print(f"ready: {out} ({duration(out):.1f}s) + {reel} ({reel.stat().st_size / 1e6:.1f} MB); manifest: kind native, not approved")


if __name__ == "__main__":
    main()

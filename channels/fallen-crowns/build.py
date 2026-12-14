#!/usr/bin/env python3
"""Fallen Crowns: build one film from a video folder.

  .venv/bin/python channels/fallen-crowns/build.py channels/fallen-crowns/videos/<id> [--voice bm_george] [--speed 0.88]

The folder holds what a person writes:
  narration.txt   the script, paragraphs separated by a blank line; numbers written as spoken ("twelve-oh-six")
  scenes.json     {"title": ..., "music": <need, track id or cue sheet, optional: pipeline/music.py sheet()>, "scenes": [...]}: scene types are listed at the top of style/film.js.
                  Any time field (at, arrive, until, captions[].at, events[].at) is seconds or a narration cue:
                  "word" (first time it is spoken), "word#2" (second time), "word+1.2" / "word#2-0.4", "end", "end-5".
and the build writes, skipping any step whose output exists (delete a file to redo that step):
  narration.wav  (Kokoro)  ->  words.json (faster-whisper word times)  ->  style/scenes/<id>.json (cues resolved, captions)
  ->  picture.mp4 (Lemo-Opuscar renderer)  ->  final.mp4 (narration + ducked music + SFX, -14 LUFS)  +  captions.srt
Optional: inserts.json + inserts/<id>/ are set pieces drawn in another look from the channel's palette
(pipeline/inserts.py); they are cut into the picture between their cues.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STYLE = HERE / "style"
LIB = Path(os.environ.get("LIB", Path.home() / "lemo-opuscar"))
SFX = {"paper": ROOT / "assets/sfx/paper/paper_1.wav", "hit": ROOT / "assets/sfx/hit/low_hit_1.wav", "crack": ROOT / "assets/sfx/hit/slam.wav"}
SFX_DB = {"paper": -26, "hit": -22, "crack": -24}
TIME_KEYS = {"at", "arrive", "until"}
# spoken years ("twelve oh-six", "twelve-oh-six", "thirteen sixty-eight", "eleven sixty-two") shown as digits in captions
_U = "one two three four five six seven eight nine".split()
_T = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_D = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_N = {**{w: i + 1 for i, w in enumerate(_U)}, **{w: i + 10 for i, w in enumerate(_T)}, **_D}
_N.update({f"{d}-{u}": v + i + 1 for d, v in _D.items() for i, u in enumerate(_U)})
_C = "|".join(sorted(["eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"], key=len, reverse=True))
_R = "|".join(sorted([k for k, v in _N.items() if v >= 10], key=len, reverse=True))
YEAR = re.compile(rf"\b({_C})[\s-]+(?:oh[\s-]+({"|".join(_U)})|({_R}))\b", re.I)


def digits(txt):
    def f(m):
        c = _N[m.group(1).lower()]
        return str(c * 100 + (_N[m.group(2).lower()] if m.group(2) else _N[m.group(3).lower()]))
    return YEAR.sub(f, txt)


def script_text(path):
    """narration.txt without # note lines"""
    return "\n".join(l for l in Path(path).read_text().splitlines() if not l.lstrip().startswith("#")).strip() + "\n"


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd)[:200]); subprocess.run(cmd, check=True, **kw)


def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True).stdout)


def tts(text, out, voice, speed, pause=.28):
    """Narration through pipeline/narrate.py: lexicon (assets/lexicon.yaml + brand/lexicon.yaml), one take per sentence
    checked by speech recognition and redone when it drifts, paced pauses. Problems go to <video>/narration-qa.md.
    FC_TTS=legacy uses the old one-pass Kokoro read below."""
    if os.environ.get("FC_TTS") != "legacy":
        from pipeline.narrate import Narrator
        n = Narrator(voice, speed, "fallen-crowns", pause_sentence=pause, pause_paragraph=pause + .4)
        r = n.chapter(text, Path(out), Path(out).parent / "narration-qa.md")
        print("narrate:", json.dumps(r))
        return
    os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    import soundfile as sf
    import torch
    from kokoro import KPipeline
    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M", device="mps" if torch.backends.mps.is_available() else "cpu")
    chunks = []
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        for _, _, a in pipe(para, voice=voice, speed=speed, split_pattern=r"(?<=[.!?])\s+"):
            chunks += [a.numpy() if hasattr(a, "numpy") else np.asarray(a), np.zeros(int(24000 * pause), dtype=np.float32)]
        chunks.append(np.zeros(int(24000 * (pause + .19)), dtype=np.float32))
    sf.write(out, np.concatenate(chunks), 24000)


def transcribe(wav, out):
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(pcm, dtype=np.float32), language="en", word_timestamps=True, vad_filter=False)
    out.write_text(json.dumps([{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in (s.words or [])], indent=1))


def align(raw, heard):
    """time of every script word: the matching heard word's start; unmatched words interpolated"""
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


def captions(raw, times, heard, end, max_words=7):
    ends = {round(w["s"], 3): w["e"] for w in heard}
    out, cur = [], []
    for i, w in enumerate(raw):
        cur.append(i)
        if w[-1] in ".,;:?!" or len(cur) >= max_words or i == len(raw) - 1:
            a, last = times[cur[0]], times[cur[-1]]
            b = ends.get(round(last, 3), last + .35) + .15
            nxt = times[i + 1] if i + 1 < len(raw) else end
            b = min(max(b, a + .9), nxt if nxt > a else b)
            txt = " ".join(raw[k] for k in cur)
            txt = digits(txt)
            out.append([round(a, 3), round(b, 3), txt]); cur = []
    return out


def srt_time(x):
    ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


class Cues:
    def __init__(self, raw, times, end):
        self.idx = {}
        for i, w in enumerate(raw):
            self.idx.setdefault(norm(w), []).append(times[i])
        self.words, self.times = [norm(w) for w in raw], times
        self.end = end

    def phrase(self, text):
        """start times of every occurrence of a multi-word phrase"""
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


CHUNK = 300.0   # seconds per render chunk


def chunk_key(doc, t0, t1, draft):
    """hash of everything that can change the picture inside [t0, t1): a chunk is re-rendered only when this changes"""
    import hashlib
    live = lambda s: s.get("at", 0) <= t1 + 1 and (s.get("until") if s.get("until") is not None else doc["dur"]) + 3 >= t0
    glob = [s for s in doc["scenes"] if s["type"] in ("camera", "year", "terrain", "title", "endcard")]
    local = [s for s in doc["scenes"] if s not in glob and live(s)]
    plates = sorted(f"{s['name']}:{(STYLE / s['src']).stat().st_mtime if isinstance(s['src'], str) and (STYLE / s['src']).exists() else 'dir' if not isinstance(s['src'], str) else 'missing'}" for s in local if s["type"] == "plate")
    caps = [c for c in doc["caps"] if c[1] >= t0 and c[0] <= t1]
    code = [(STYLE / f).read_bytes() for f in ("film.js", "fc.js", "index.html", "design.gen.json", "design.gen.css")
            if (STYLE / f).exists()]  # design.gen.*: dashboard design overrides (pipeline/design.py)
    h = hashlib.sha256(json.dumps([glob, local, plates, caps, doc["dur"], draft, doc.get("footnote")], sort_keys=True, default=str).encode())
    for c in code:
        h.update(c)
    return h.hexdigest()[:16]


def render_chunks(d, vid, doc, draft, segs=()):
    """render the film in CHUNK-second pieces into d/chunks, each re-encoded at delivery quality right away (keeps disk use small).
    Inserts (pipeline/inserts.py: set pieces drawn in another look) split the chunk they sit in: the map is rendered
    around them and the insert's own page fills its slot, frame for frame. Returns (changed, the piece files in film order)."""
    from pipeline import inserts, renderq  # live progress for the dashboard
    cd = d / "chunks"; cd.mkdir(exist_ok=True)
    n = int(np.ceil(doc["dur"] / CHUNK)); changed = False
    enc = ["-c:v", os.environ.get("VENC", "h264_videotoolbox"), "-b:v", "12M", "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p"]
    workers = os.environ.get("WORKERS", "6")
    pieces = []     # (name, kind, a, b, seg, key)
    for k in range(n):
        t0, t1 = k * CHUNK, min(doc["dur"], (k + 1) * CHUNK)
        parts = inserts.split(t0, t1, segs)
        if len(parts) == 1 and parts[0][0] == "base":
            pieces.append((f"c{k:03d}", "base", t0, t1, None, chunk_key(doc, t0, t1, draft)))   # a whole chunk keeps its old name and key
            continue
        for j, (kind, a, b, seg) in enumerate(parts):
            key = (chunk_key(doc, a, b, draft) + f":{a:.4f}-{b:.4f}") if kind == "base" else f"insert:{inserts.key(seg)}:{draft}:{enc[1]}"
            pieces.append((f"c{k:03d}_{j:02d}", kind, a, b, seg, key))
    for i, (name, kind, a, b, seg, key) in enumerate(pieces):
        what = f"chunk {i + 1}" if kind == "base" else f"insert {seg['id']} ({seg['style']})"
        renderq.progress(d, ("draft " if draft else "") + what, i, len(pieces), "chunks")
        f, kf, raw = cd / f"{name}.mp4", cd / f"{name}.key", cd / f"{name}_raw.mp4"
        if f.exists() and kf.exists() and kf.read_text() == key:
            continue
        if kind == "base":
            cmd = ["node", "core/render/video.mjs", str(STYLE), "--fps", "24", "--workers", workers,
                   "--q", f"f={vid}&t0={round(a, 6)}&t1={round(b, 6)}" + ("&draft=1" if draft else ""), "--out", str(raw)]
            print("+", " ".join(cmd)[:200])
            if rc := renderq.watch(cmd, d, cwd=LIB):   # frame counter -> dashboard progress inside the chunk
                raise subprocess.CalledProcessError(rc, cmd)
            run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), *enc, "-r", "24", "-an", str(f)])
        else:
            print(f"+ insert {seg['id']} in the {seg['style']} look, {a:.2f}-{b:.2f} s")
            inserts.render(seg, raw, workers, run=lambda cmd, cwd: renderq.watch(cmd, d, cwd=cwd))
            want = inserts.frames(seg)
            got = inserts.fit(raw, f, want, enc)
            if abs(got - want) > 2:
                print(f"  note: the page drew {got} frames for a {want}-frame slot (window.DUR must be slot.json `len`); "
                      "the last frame is held or the end is cut")
        raw.unlink(); kf.write_text(key); changed = True
        print(f"{what} done ({a:.0f}-{b:.0f}s), {i + 1}/{len(pieces)}")
    keep = {name for name, *_ in pieces}
    for old in list(cd.glob("c[0-9][0-9][0-9]*.mp4")) + list(cd.glob("c[0-9][0-9][0-9]*.key")):
        if old.stem not in keep:
            old.unlink(); changed = True
    return changed, [cd / f"{name}.mp4" for name, *_ in pieces]


def join_chunks(d, pic, files):
    lst = d / "chunks" / "list.txt"; lst.write_text("".join(f"file '{f.name}'\n" for f in files))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(pic)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder"); ap.add_argument("--voice"); ap.add_argument("--speed", type=float)  # default: dashboard design, else bm_george / .88
    ap.add_argument("--check", action="store_true", help="resolve cues and write the scenes doc, then stop")
    ap.add_argument("--draft", action="store_true", help="render even if some plates are not made yet (they are left out)")
    o = ap.parse_args()
    d = Path(o.folder).resolve(); vid = d.name
    # Telegram gates (pipeline/gates.py): voice needs the script approved, a full render needs the draft approved.
    sys.path.insert(0, str(ROOT))
    from pipeline import design, gates
    # voice set on the dashboard's Channels page (channels/fallen-crowns/brand/design.json), unless given here
    dv = {**design.voice_default("fallen-crowns"), **design.voice("fallen-crowns")}
    o.voice, o.speed, o.pause = o.voice or dv["voice"], o.speed or dv["speed"], dv["pause"]
    try:
        if gates.paused("fc", vid):
            sys.exit(f"{vid} is paused from Telegram (/resume {vid})")
        if not o.check:
            # nothing long (the full narration, a draft or a full render) before the creative review: the direction
            # gate (tools/direction.py) and an approved channel bible
            gates.require("fc", vid, "script")
            gates.require_long("fc", vid)
        if not o.check and not o.draft:
            gates.require("fc", vid, "draft")
    except gates.GateClosed as e:
        print(e); sys.exit(3)
    raw_text = script_text(d / "narration.txt")
    doc = json.loads((d / "scenes.json").read_text())

    wav = d / "narration.wav"
    if not wav.exists():
        from pipeline import design, macnarr
        if macnarr.use_mac():
            # Chatterbox on the Mac (dashboard Queue page, pipeline/macnarr.py): queue it, stop, and rerun this exact
            # command once narration.wav is back
            src = d / "narration.tts.txt"
            src.write_text(raw_text)
            item = {"script": macnarr.rel(src), "out": macnarr.rel(wav), "report": macnarr.rel(d / "narration-qa.md"),
                    "voice": o.voice, "speed": o.speed, "slug": "fallen-crowns",
                    "opts": {"pause_sentence": o.pause, "pause_paragraph": o.pause + .4},
                    "cb_voice": (design.voice("fallen-crowns").get("cb_voice") or "stock")}
            def _notify(msg):
                try:
                    from pipeline.stages.publish import notify
                    notify(msg)
                except Exception:
                    pass
            jid = macnarr.request(channel="fallen-crowns", video=vid, title=f"Narration of {vid}", items=[item],
                                  then=[sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]],
                                  then_title=f"{vid}: build after narration", then_remote_ok=True, notify=_notify)
            print(f"narration queued for Chatterbox on the Mac ({jid}); this build is queued again when it is done")
            sys.exit(3)
    if not wav.exists():      # reached only when the owner allowed Kokoro and Chatterbox is switched off (macnarr.use_mac)
        tts(raw_text, wav, o.voice, o.speed, o.pause)
    words_f = d / "words.json"
    if not words_f.exists():
        transcribe(wav, words_f)
    heard = json.loads(words_f.read_text())
    audio = duration(wav)
    raw = [w for w in raw_text.split() if norm(w)]
    times, matched = align(raw, heard)
    print(f"narration {audio:.1f}s, {matched}/{len(raw)} words matched")

    cue_of = Cues(raw, times, audio)
    scenes = resolve(doc["scenes"], cue_of)
    title = next((s for s in scenes if s["type"] == "title"), None)
    dur = round(max(audio + 1.0, (title["at"] + 7.0) if title else 0), 2)
    caps = captions(raw, times, heard, audio)
    out = {"id": vid, "dur": dur, "caps": caps, "footnote": doc.get("footnote"), "scenes": scenes}
    (STYLE / "scenes").mkdir(exist_ok=True)
    (STYLE / "scenes" / f"{vid}.json").write_text(json.dumps(out, indent=1))
    (d / "captions.srt").write_text("\n".join(f"{i + 1}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(caps)))
    print(f"film {dur:.1f}s, {len(scenes)} scenes, {len(caps)} captions")

    # inserts: set pieces drawn in another look (pipeline/inserts.py; the palette is the channel's bible/rules.yaml)
    from pipeline import inserts
    try:
        segs = inserts.plan(d, lambda v: cue_of(v, "inserts.json"), dur)
    except ValueError as e:
        sys.exit(str(e))
    ierr, iwarn = inserts.check(segs, inserts.settings_of(HERE))
    for s in segs:
        if (s["dir"] / "index.html").exists():
            inserts.write_slot(s, caps, o.draft)
    for m in iwarn:
        print("warning", m)
    for m in ierr:
        print("ERROR  ", m)

    if o.check:
        bad = [s for s in scenes for k in ("at", "until") if isinstance(s.get(k), (int, float)) and s[k] > dur + 1]
        missing = sorted({s["src"] for s in scenes if s["type"] == "plate" and isinstance(s["src"], str) and not (STYLE / s["src"]).exists()})
        print("cues past the end:", len(bad), "| plates missing:", missing or "none",
              "| inserts:", ", ".join(f"{s['id']} ({s['style']}, {s['t1'] - s['t0']:.0f} s)" for s in segs) or "none")
        return
    if ierr:
        sys.exit("the inserts break the channel's rules (above): fix inserts.json or the palette, then run again")
    pic = d / "picture.mp4"
    sys.path.insert(0, str(ROOT / "tools")); import archive   # pruned to Drive after the final gate: bring chunks/ back before a re-render (no-op otherwise)
    archive.ensure_local("fallen-crowns", vid, ["chunks"])
    changed, files = render_chunks(d, vid, out, o.draft, segs)
    if changed or not pic.exists():
        join_chunks(d, pic, files)

    # sound: paper at the open, chapter cards and title; a low hit on battles; a heavier hit when an empire splits
    ev = [(0.0, "paper")] + [(s["at"], "paper") for s in scenes if s["type"] in ("chapter", "title")]
    ev += [(s["at"], "hit") for s in scenes if s["type"] == "battle"]
    fr = sorted(s["at"] for s in scenes if s["type"] == "frontier")
    ev += [(fr[0], "crack")] if fr else []
    # music (pipeline/music.py): doc "music" is a need, a track id, or a cue sheet [{"at": cue, "need"|"track": ...}];
    # absent = the bible's music.long.default. Only tracks cleared for this channel; none cleared = no music bed.
    from pipeline import music
    mus = doc.get("music")
    sheet = music.sheet("fallen-crowns", resolve(mus, cue_of, "music") if isinstance(mus, list) else mus, dur,
                        video=vid, kind="long", log=not gates.is_test(vid), out_dir=d)
    print("music:", ", ".join(f"{m['at']:.0f}s {m['id']}" for m in sheet) or "none cleared for this channel (tools/music.py gaps fallen-crowns)")
    inputs = ["-i", str(wav)]
    fl = [f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={dur}[nar]"]
    XF = 4.0
    for j, m in enumerate(sheet):
        a = max(0.0, m["at"] - (XF / 2 if j else 0)); b = sheet[j + 1]["at"] + XF / 2 if j + 1 < len(sheet) else dur
        L = round(b - a, 3); ms = int(a * 1000)
        inputs += ["-stream_loop", "-1", "-ss", f"{m['start']:.2f}", "-i", str(m["file"])]
        fade_in = "afade=t=in:d=3" if j == 0 else f"afade=t=in:d={XF}"
        fl.append(f"[{j + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={m.get('gain_db', 0)}dB,atrim=0:{L},asetpts=N/SR/TB,{fade_in},afade=t=out:st={max(0, L - (5 if j == len(sheet) - 1 else XF))}:d={5 if j == len(sheet) - 1 else XF},adelay={ms}|{ms}[m{j}]")
    if sheet:
        fl.append(f"{''.join(f'[m{j}]' for j in range(len(sheet)))}amix=inputs={len(sheet)}:normalize=0:duration=longest,apad=whole_dur={dur},atrim=0:{dur},volume=-21dB[mus]")
        fl += ["[nar]asplit=2[n1][n2]", "[mus][n2]sidechaincompress=threshold=0.02:ratio=4:attack=250:release=900[duck]"]
        mixes = ["[n1]", "[duck]"]
    else:
        mixes = ["[nar]"]
    base = len(sheet) + 2
    for k, (t, kind) in enumerate(sorted(ev)):
        inputs += ["-i", str(SFX[kind])]; ms = int(max(t, 0) * 1000)
        fl.append(f"[{k + base}:a]aresample=48000,aformat=channel_layouts=stereo,volume={SFX_DB[kind]}dB,adelay={ms}|{ms}[s{k}]"); mixes.append(f"[s{k}]")
    fl.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1:LRA=11[a]")
    final = d / "final.mp4"
    from pipeline import renderq
    renderq.progress(d, "sound mix + mux")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(pic), *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(final)])   # picture.mp4 is already the encoded chunks: no second encode
    if not gates.is_test(vid):
        gates.mark_render("fc", vid, "draft" if o.draft else "full")  # the bot opens the draft or final gate from this
    renderq.progress(d, "ready")
    print("ready:", final, "+", d / "captions.srt")


if __name__ == "__main__":
    main()

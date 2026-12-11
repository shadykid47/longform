#!/usr/bin/env python3
"""Fallen Crowns native Short: a vertical 1080x1920 film of its own, rendered by the channel's map renderer (style/, v=1).

  .venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<id> <short-id> [--check] [--stills] [--force]

Input folder  <video>/shorts/<short-id>/ :
  narration.txt   75-140 words, hook first, turn at 40-60%, last line leads back into the first (bible/shorts.md)
  scenes.json     {"footnote": ..., "cameraMove": 2.4, "scenes": [...]}: same scene types and cues as a long film (style/film.js).
                  Vertical frame 1080x1920: a camera zoom of z shows 1080/(29.7*z) degrees of longitude and 1920/(40*z) of latitude.
                  Keep the bottom fifth (y > 1536) and the right edge free of anything important.
Each step is skipped when its output exists (delete the file to redo it):
  narration.wav (server Kokoro, channel design voice, rules.yaml shorts.speed, pause 0.15 s) -> words.json -> style/scenes/<video>--s-<short-id>.json
  --check   stop after the scenes doc and print the Shorts lint (tools/direction.py lint_short); errors stop a render unless --force
  --stills  contact sheet only: a frame every 3 s -> <short folder>/sheet.jpg
  default   render the picture, mix narration + SFX + ducked music (pipeline/music.py; none if no track is cleared), loudnorm -14 LUFS ->
            <video>/shorts/<short-id>.mp4 and <short-id>_reel.mp4 (< 10 MB), and register it in shorts/shorts.json (kind "native", never approved here)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import importlib.util as _u
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(HERE))
_sp = _u.spec_from_file_location("fcbuild", HERE / "build.py"); B = _u.module_from_spec(_sp); _sp.loader.exec_module(B)
SLUG = "fallen-crowns"
VW, VH, FPS = 1080, 1920, 24


def scoped(cmd):
    """memory-capped like every render on the shared server (SHORTS_NO_SCOPE=1 to skip)"""
    if shutil.which("systemd-run") and not os.environ.get("SHORTS_NO_SCOPE"):
        return ["systemd-run", "--scope", "-q", "-p", f"MemoryMax={os.environ.get('SHORTS_MEM', '2500M')}", *cmd]
    return cmd


def cards(raw, times, heard, end, M=4):
    """caption cards of 2-M words: split at punctuation, a clause longer than M words is cut into balanced cards (5 -> 3+2),
    a spoken year ("twelve forty-two") stays on one card and shows as digits"""
    ends = {round(w["s"], 3): w["e"] for w in heard}
    clauses, cur = [], []
    for i, w in enumerate(raw):
        cur.append(i)
        if w[-1] in ".,;:?!" or i == len(raw) - 1:
            clauses.append(cur); cur = []
    # a one-word clause ("Then,") joins the next clause when the sentence goes on
    merged = []
    for c in clauses:
        if merged and len(merged[-1]) == 1 and raw[merged[-1][0]][-1] in "," and len(merged[-1]) + len(c) <= M + 1:
            merged[-1] = merged[-1] + c
        else:
            merged.append(c)
    out = []
    for c in merged:
        units, k = [], 0
        while k < len(c):
            if k + 1 < len(c) and B.digits(" ".join(raw[c[k]:c[k + 1] + 1]).strip(".,;:?!")).isdigit():
                units.append(c[k:k + 2]); k += 2
            else:
                units.append(c[k:k + 1]); k += 1
        n = len(units); g = -(-n // M); base, extra = divmod(n, g)
        pos = 0
        for j in range(g):
            m = base + (1 if j < extra else 0); grp = [i for u in units[pos:pos + m] for i in u]; pos += m
            a = times[grp[0]]; last = times[grp[-1]]
            nxt = times[grp[-1] + 1] if grp[-1] + 1 < len(raw) else end
            b = min(max(ends.get(round(last, 3), last + .35) + .15, a + .7), nxt if nxt > a else a + .7)
            out.append([round(a, 3), round(b, 3), B.digits(" ".join(raw[i] for i in grp))])
    return out


def build_doc(d, sd, key, rules):
    """narration -> words -> resolved scenes doc (style/scenes/<key>.json). Returns (doc, audio seconds, text)"""
    from pipeline import design
    dv = {**design.voice_default(SLUG), **design.voice(SLUG)}
    voice, speed, pause = dv["voice"], float(rules.get("speed", 1.0)), .15
    text = B.script_text(sd / "narration.txt")
    wav, words_f = sd / "narration.wav", sd / "words.json"
    if not wav.exists():
        B.tts(text, wav, voice, speed, pause)      # server Kokoro, never the Mac queue
    if not words_f.exists():
        B.transcribe(wav, words_f)
    heard = json.loads(words_f.read_text())
    audio = B.duration(wav)
    raw = [w for w in text.split() if B.norm(w)]
    times, matched = B.align(raw, heard)
    print(f"narration {audio:.1f}s, {matched}/{len(raw)} words matched")
    src = json.loads((sd / "scenes.json").read_text())
    scenes = B.resolve(src["scenes"], B.Cues(raw, times, audio))
    mus = src.get("music")   # need, track id or cue sheet (pipeline/music.py sheet()); absent = bible music.short.default
    mus = B.resolve(mus, B.Cues(raw, times, audio), "music") if isinstance(mus, list) else mus
    caps = cards(raw, times, heard, audio, int(rules.get("captions_max_words", 4)))
    doc = {"id": key, "dur": round(audio + .6, 2), "audio": round(audio, 2), "caps": caps, "footnote": src.get("footnote"),
           "cameraMove": src.get("cameraMove", 2.4), "scenes": scenes, "music": mus}
    (B.STYLE / "scenes").mkdir(exist_ok=True)
    (B.STYLE / "scenes" / f"{key}.json").write_text(json.dumps(doc, indent=1))
    return doc, audio, text


def stills(sd, key, dur):
    out = sd / "stills"; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    ts = [f"{t:.1f}" for t in [x * 3.0 for x in range(int(dur // 3) + 1)] + [max(dur - .3, 0)]]
    B.run(scoped(["node", "core/render/still.mjs", str(B.STYLE), *ts, "--q", f"f={key}&v=1", "--size", f"{VW}x{VH}", "--out", str(out)]), cwd=B.LIB)
    files = sorted(out.glob("t_*.jpg"), key=lambda p: float(p.stem[2:]))
    B.run([sys.executable, str(B.LIB / "core/render/sheet.py"), str(sd / "sheet.jpg"), *map(str, files), "--cols", "6", "--w", "300"])
    print("sheet:", sd / "sheet.jpg")


def mix_and_encode(raw, wav, doc, out, reel):
    from pipeline import gates, music
    dur = doc["dur"]
    ev = [(0.0, "paper")] + [(s["at"], "hit") for s in doc["scenes"] if s["type"] == "battle"]
    fr = sorted(s["at"] for s in doc["scenes"] if s["type"] == "frontier")
    ev += [(fr[0], "crack")] if fr else []
    inputs, fl = ["-i", str(wav)], [f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={dur}[nar]"]
    # music bed: the Short's own need (scenes.json/look.json "music"), else the bible's music.short.default; it starts
    # on a part of the track that already has energy, sits at music.short.level_db and ducks under the voice
    vid, sid = doc["id"].split("--s-", 1) if "--s-" in doc["id"] else (doc["id"], "")
    sheet = music.sheet(SLUG, doc.get("music"), dur, video=f"{vid}/{sid}", kind="short", log=not gates.is_test(vid),
                        out_dir=Path(out).parent / sid if sid else None)
    print("music:", ", ".join(f"{m['at']:.0f}s {m['id']} from {m['start']:.0f}s" for m in sheet) or f"none cleared for {SLUG}")
    lvl = float((music.channel_rules(SLUG).get("short") or {}).get("level_db", -19))
    XF = 1.5
    for j, m in enumerate(sheet):
        a = max(0.0, m["at"] - (XF / 2 if j else 0)); b = sheet[j + 1]["at"] + XF / 2 if j + 1 < len(sheet) else dur
        L, ms = round(b - a, 3), int(a * 1000)
        inputs += ["-stream_loop", "-1", "-ss", f"{m['start']:.2f}", "-i", str(m["file"])]
        fo = 1.0 if j == len(sheet) - 1 else XF
        fl.append(f"[{j + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={m.get('gain_db', 0)}dB,atrim=0:{L},asetpts=N/SR/TB,"
                  f"afade=t=in:d={0.05 if j == 0 else XF},afade=t=out:st={max(0, L - fo):.2f}:d={fo},adelay={ms}|{ms}[m{j}]")
    if sheet:
        fl.append(f"{''.join(f'[m{j}]' for j in range(len(sheet)))}amix=inputs={len(sheet)}:normalize=0:duration=longest,"
                  f"apad=whole_dur={dur},atrim=0:{dur},volume={lvl}dB[mus]")
        fl += ["[nar]asplit=2[n1][n2]", "[mus][n2]sidechaincompress=threshold=0.02:ratio=4:attack=120:release=600[duck]"]
        mixes = ["[n1]", "[duck]"]
    else:
        mixes = ["[nar]"]
    base = len(sheet) + 2
    for k, (t, kind) in enumerate(sorted(ev)):
        inputs += ["-i", str(B.SFX[kind])]; ms = int(max(t, 0) * 1000)
        fl.append(f"[{k + base}:a]aresample=48000,aformat=channel_layouts=stereo,volume={B.SFX_DB[kind]}dB,adelay={ms}|{ms}[s{k}]"); mixes.append(f"[s{k}]")
    fl.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1:LRA=11,afade=t=out:st={dur - .5:.2f}:d=0.5[a]")
    venc = os.environ.get("VENC") or ("libx264" if sys.platform.startswith("linux") else "h264_videotoolbox")
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(raw), *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]", "-t", f"{dur}",
            "-r", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    vq = ["-crf", "19", "-preset", "medium"] if venc == "libx264" else ["-b:v", "10M"]
    B.run(scoped(base + ["-c:v", venc, *vq, "-c:a", "aac", "-b:a", "192k", str(out)]))
    kbps = max(int((9.4 * 8 * 1024) / dur) - 128, 300)   # whole file under ~9.4 MB, as shorts.py
    B.run(scoped(base + ["-c:v", venc, "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k", str(reel)]))


def register(d, sid, doc, text, brief_title=None):
    """add or update the Short in shorts/shorts.json as kind "native"; a new entry is never approved, an existing approval is left alone"""
    from pipeline import shorts as manifest
    m = manifest.load(d)
    entry = next((s for s in m["shorts"] if s["id"] == sid), None)
    hook = next(l for l in text.splitlines() if l.strip()).strip()
    if entry is None:
        entry = {"id": sid, "title": brief_title or sid.replace("-", " ").title(), "approved": False}
        m["shorts"].append(entry)
    entry.update({"file": f"{sid}.mp4", "reel_file": f"{sid}_reel.mp4", "kind": "native", "lane": "native", "hook": hook,
                  "narration": f"shorts/{sid}/narration.txt", "seconds": doc["audio"], "platforms": entry.get("platforms") or ["youtube", "instagram", "facebook"]})
    entry.setdefault("approved", False)
    manifest.save(d, m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("short")
    ap.add_argument("--check", action="store_true", help="scenes doc + lint, then stop")
    ap.add_argument("--stills", action="store_true", help="contact sheet only")
    ap.add_argument("--force", action="store_true", help="render even when the lint has errors")
    ap.add_argument("--title", help="manifest title for a new entry")
    o = ap.parse_args()
    d = Path(o.folder).resolve(); sid = o.short; sd = d / "shorts" / sid; key = f"{d.name}--s-{sid}"
    for f in ("narration.txt", "scenes.json"):
        if not (sd / f).exists():
            sys.exit(f"{sd / f} is missing")
    import direction
    rules = direction.rules(SLUG).get("shorts", {})
    doc, audio, text = build_doc(d, sd, key, rules)
    rep = direction.lint_short(SLUG, text, direction.short_events(doc), audio)
    (sd / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print("lint:", json.dumps(rep, indent=2, ensure_ascii=False))
    missing = sorted({s["src"] for s in doc["scenes"] if s["type"] == "plate" and isinstance(s["src"], str) and not (B.STYLE / s["src"]).exists()})
    print(f"short {doc['dur']:.1f}s, {len(doc['scenes'])} scenes, {len(doc['caps'])} caption cards | plates missing: {missing or 'none'}")
    if o.check:
        sys.exit(2 if rep["errors"] or missing else 0)
    if (rep["errors"] or missing) and not o.force:
        sys.exit("not rendering: fix the errors above (or --force)")
    if o.stills:
        return stills(sd, key, doc["dur"])
    raw, out, reel = sd / "picture.mp4", d / "shorts" / f"{sid}.mp4", d / "shorts" / f"{sid}_reel.mp4"
    if not raw.exists():
        tmp = sd / "picture.part.mp4"
        B.run(scoped(["node", "core/render/video.mjs", str(B.STYLE), "--fps", str(FPS), "--workers", os.environ.get("WORKERS", "2"),
                      "--q", f"f={key}&v=1&t0=0&t1={doc['dur']}", "--size", f"{VW}x{VH}", "--out", str(tmp)]), cwd=B.LIB)
        tmp.rename(raw)
    if not out.exists() or not reel.exists():
        mix_and_encode(raw, sd / "narration.wav", doc, out, reel)
    register(d, sid, doc, text, o.title)
    print(f"ready: {out} ({B.duration(out):.1f}s) + {reel} ({reel.stat().st_size / 1e6:.1f} MB); manifest: kind native, not approved")


if __name__ == "__main__":
    main()

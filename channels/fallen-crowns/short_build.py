#!/usr/bin/env python3
"""Fallen Crowns native Short: a vertical 1080x1920 film of its own, rendered by the channel's map renderer (style/, v=1).

  .venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<id> <short-id> [--check] [--stills] [--force] [--rebuild]

Input folder  <video>/shorts/<short-id>/ :
  narration.txt   75-140 words, hook first, turn at 40-60%, last line leads back into the first (bible/shorts.md)
  scenes.json     {"footnote": ..., "cameraMove": 2.4, "scenes": [...]}: same scene types and cues as a long film (style/film.js).
                  Vertical frame 1080x1920: a camera zoom of z shows 1080/(29.7*z) degrees of longitude and 1920/(40*z) of latitude.
                  Keep the bottom fifth (y > 1536) and the right edge free of anything important.
A Short in another look (chosen for its story and the feeling it should leave, from the channel's insert palette in
bible/rules.yaml): instead of scenes.json the folder holds
  look.json       {"style": "<look>", "changes": [cue, ...]}: the look, and when a new picture appears (narration cues; the lint reads them)
  page/index.html the Short's own page at 1080x1920, written to $LIB/styles/<look>/STYLE.md (pipeline/inserts.py: slot.json
                  beside it carries the length and the caption cards)
Each step is skipped when its output exists AND its key file (picture.key, output.key) still matches the inputs (12 Dec 2026); outputs
  without a key file are adopted, never re-rendered. Delete the file to redo a step:
  narration.wav (Chatterbox through the narration queue, the channel's Chatterbox voice; the command stops with exit 3 and is
  queued again when the voice is back. Kokoro on the server only with the owner's permission, Queue page) -> words.json -> style/scenes/<video>--s-<short-id>.json
  --check   stop after the scenes doc and print the Shorts lint (tools/direction.py lint_short); errors stop a render unless --force
  --rebuild an approved, scheduled (schedule_ist) or uploaded (youtube_id) Short is never changed by surprise (12 Dec 2026): when its inputs
            changed, or its Short/reel is missing or incomplete (also when they were deleted after upload: they are first fetched back from
            Drive when the folder is archived), the run prints a warning, keeps every file and key and exits 4 (3 means narration queued);
            --rebuild lets it replace them (new files are rendered under temporary names and swapped in only after success).
            --force is a different flag.
  --variant a,b  the Short in other looks of the palette, same narration and music (pipeline/short_variants.py): pages in
            shorts/<id>/variants/<look>/page, files in shorts/variants/, the owner picks one on the dashboard. Never touches the Short's own file.
  --stills  contact sheet only: a frame every 3 s -> <short folder>/sheet.jpg
  default   render the picture, mix narration + SFX + ducked music (pipeline/music.py; none if no track is cleared), loudnorm -14 LUFS ->
            <video>/shorts/<short-id>.mp4 and <short-id>_reel.mp4 (< 10 MB), and register it in shorts/shorts.json (kind "native", never approved here)
"""
import argparse
import hashlib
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
GUARD_EXIT = 4   # 12 Dec 2026: protected Short would be changed; 3 already means "narration queued" / "gate closed"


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
        from pipeline import macnarr
        if macnarr.use_mac():
            # Chatterbox, like the long films (Shubham, 11 Dec 2026: no Kokoro anywhere): queue the narration
            # (RunPod pod first, the Mac as backup) and stop; this same command is queued again when the wav is back.
            # Kokoro on the server only when the owner allowed it on the Queue page and Chatterbox is switched off.
            src = sd / "narration.tts.txt"
            src.write_text(text)
            item = {"script": macnarr.rel(src), "out": macnarr.rel(wav), "report": macnarr.rel(sd / "narration-qa.md"),
                    "voice": voice, "speed": speed, "slug": SLUG, "opts": {"pause_sentence": pause, "pause_paragraph": pause + .25},
                    "cb_voice": (design.voice(SLUG).get("cb_voice") or "stock")}
            flags = [a for a in sys.argv[3:] if a != "--rebuild"]   # 12 Dec 2026: a later automatic run never inherits --rebuild
            if "--check" in flags and "--queue-renders" not in flags:
                flags.append("--queue-renders")   # the run after narration also queues the renders (pipeline/short_variants.queue_renders)
            jid = macnarr.request(channel=SLUG, video=f"{d.name}/shorts/{sd.name}", title=f"Narration of Short {sd.name}", items=[item],
                                  then=[sys.executable, str(Path(__file__).resolve()), str(d), sd.name, *flags],
                                  then_title=f"Short {sd.name}: build after narration")
            print(f"narration queued for Chatterbox ({jid}); this command is queued again when the voice is back. Nothing to do until then.")
            sys.exit(3)
        B.tts(text, wav, voice, speed, pause)      # Kokoro: only with the owner's permission and Chatterbox switched off
    if not words_f.exists():
        B.transcribe(wav, words_f)
    heard = json.loads(words_f.read_text())
    audio = B.duration(wav)
    raw = [w for w in text.split() if B.norm(w)]
    times, matched = B.align(raw, heard)
    print(f"narration {audio:.1f}s, {matched}/{len(raw)} words matched")
    look = json.loads((sd / "look.json").read_text()) if (sd / "look.json").exists() else None
    src = json.loads((sd / "scenes.json").read_text()) if not look else {"scenes": [{"type": "look", "at": c} for c in look.get("changes") or [0]],
                                                                         "music": look.get("music")}
    scenes = B.resolve(src["scenes"], B.Cues(raw, times, audio))
    mus = src.get("music")   # need, track id or cue sheet (pipeline/music.py sheet()); absent = bible music.short.default
    mus = B.resolve(mus, B.Cues(raw, times, audio), "music") if isinstance(mus, list) else mus
    caps = cards(raw, times, heard, audio, int(rules.get("captions_max_words", 4)))
    doc = {"id": key, "dur": round(audio + .6, 2), "audio": round(audio, 2), "caps": caps, "footnote": src.get("footnote"), "captionBottom": src.get("captionBottom"),
           "cameraMove": src.get("cameraMove", 2.4), "scenes": scenes, "music": mus}
    (B.STYLE / "scenes").mkdir(exist_ok=True)
    (B.STYLE / "scenes" / f"{key}.json").write_text(json.dumps(doc, indent=1))
    return doc, audio, text


def look_seg(sd, sid, doc):
    """the Short's own page as one insert that fills the whole Short (pipeline/inserts.py), or None for the channel's map"""
    if not (sd / "look.json").exists():
        return None
    from pipeline import inserts
    style = str(json.loads((sd / "look.json").read_text()).get("style") or "")
    seg = {"id": sid, "style": style, "label": sid, "t0": 0.0, "t1": doc["dur"], "dir": sd / "page"}
    if (sd / "page" / "index.html").exists():
        inserts.write_slot(seg, doc["caps"], fps=FPS)
    return seg


def stills(sd, key, dur, seg=None):
    out = sd / "stills"; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    ts = [f"{t:.1f}" for t in [x * 3.0 for x in range(int(dur // 3) + 1)] + [max(dur - .3, 0)]]
    page, q = (seg["dir"], "slot=1") if seg else (B.STYLE, f"f={key}&v=1")
    B.run(scoped(["node", "core/render/still.mjs", str(page), *ts, "--q", q, "--size", f"{VW}x{VH}", "--out", str(out)]), cwd=B.LIB)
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
    lvl, duck_f = music.short_bed(SLUG)   # level_db + lift, and the dip under the voice (pipeline/music.py)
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
        fl += ["[nar]asplit=2[n1][n2]", f"[mus][n2]{duck_f}[duck]"]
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


def register(d, sid, doc, text, brief_title=None, style=None, protect=False):
    """add or update the Short in shorts/shorts.json as kind "native"; a new entry is never approved, an existing approval is left alone.
    protect (12 Dec 2026, an approved/scheduled/uploaded Short that was rebuilt): only what the rebuild changes (seconds, hook, style) is
    written; platforms and every other field stay as they are"""
    from pipeline import shorts as manifest
    m = manifest.load(d)
    entry = next((s for s in m["shorts"] if s["id"] == sid), None)
    hook = next(l for l in text.splitlines() if l.strip()).strip()
    if entry is None:
        entry = {"id": sid, "title": brief_title or sid.replace("-", " ").title(), "approved": False}
        m["shorts"].append(entry)
    if protect and entry.get("id"):
        entry.update({"seconds": doc["audio"], "hook": hook})
        for k, v in (("file", f"{sid}.mp4"), ("reel_file", f"{sid}_reel.mp4"), ("kind", "native"), ("lane", "native"),
                     ("narration", f"shorts/{sid}/narration.txt"), ("platforms", ["youtube", "instagram", "facebook"])):
            entry.setdefault(k, v)
        if style: entry["style"] = style
        else: entry.pop("style", None)
        manifest.save(d, m)
        return
    entry.update({"file": f"{sid}.mp4", "reel_file": f"{sid}_reel.mp4", "kind": "native", "lane": "native", "hook": hook,
                  "narration": f"shorts/{sid}/narration.txt", "seconds": doc["audio"], "platforms": entry.get("platforms") or ["youtube", "instagram", "facebook"]})
    if style:
        entry["style"] = style       # the look this Short is drawn in (shown on the dashboard)
    else:
        entry.pop("style", None)
    entry.setdefault("approved", False)
    manifest.save(d, m)


def _feed(h, f, rel):
    h.update(rel.encode() + b"\0")
    with open(f, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)


def _skip(rel):
    """12 Dec 2026: files the picture does not depend on: dotfiles (.DS_Store), generated build output (design.gen.*), caches"""
    parts = Path(rel).parts
    return any(p.startswith(".") or p in ("__pycache__", "cache", "node_modules") for p in parts) or parts[-1].startswith("design.gen.")


def picture_inputs(sd, doc, seg=None):
    """[(label, path)] of every file the picture depends on, in a stable order"""
    out = [(n, sd / n) for n in ("scenes.json", "look.json", "words.json") if (sd / n).is_file()]
    if seg:
        pg = sd / "page"
        for f in sorted(pg.rglob("*")) if pg.is_dir() else []:
            if f.is_file() and not _skip(f.relative_to(pg)):           # symlinks to shared assets are followed
                out.append(("page/" + str(f.relative_to(pg)), f))
    else:
        for f in sorted(B.STYLE.iterdir()):
            if f.is_file() and f.suffix in (".js", ".html", ".css", ".json", ".mjs") and not _skip(f.name):
                out.append((f.name, f))
        for sub in ("data", "fonts"):
            for f in sorted((B.STYLE / sub).rglob("*")) if (B.STYLE / sub).is_dir() else []:
                if f.is_file() and not _skip(f.relative_to(B.STYLE)):
                    out.append((f"{sub}/{f.relative_to(B.STYLE / sub)}", f))
        for src in sorted({s["src"] for s in doc["scenes"] if s.get("type") == "plate" and isinstance(s.get("src"), str)}):
            if (B.STYLE / src).is_file():
                out.append((src, B.STYLE / src))
    return out


def picture_key(sd, doc, seg=None):
    """12 Dec 2026: what the picture depends on: the resolved scenes doc (scenes, caption timing), scenes.json / look.json,
    the narration timing (words.json), the Short's own page and every file under it, or for the map the style/ code, data,
    fonts and the plates the scenes use (not dotfiles, design.gen.* or caches). When it changes the picture and the outputs
    are made again instead of reusing stale files."""
    h = hashlib.sha1(json.dumps({k: v for k, v in doc.items() if k != "music"}, sort_keys=True, ensure_ascii=False).encode())
    for rel, f in picture_inputs(sd, doc, seg):
        _feed(h, f, rel)
    return h.hexdigest()[:16]


def output_key(sd, doc, pkey):
    """what the Short mp4 and the reel depend on: the picture, the narration audio, captions, music need, SFX"""
    h = hashlib.sha1(pkey.encode())
    h.update(json.dumps({k: doc.get(k) for k in ("dur", "audio", "caps", "music", "scenes")}, sort_keys=True, ensure_ascii=False).encode())
    if (sd / "narration.wav").is_file():
        _feed(h, sd / "narration.wav", "narration.wav")
    for k in sorted(B.SFX):
        if Path(B.SFX[k]).is_file():
            _feed(h, Path(B.SFX[k]), k)
    return h.hexdigest()[:16]


def render_picture(sd, seg, doc, key, raw):
    tmp = sd / "picture.part.mp4"
    tmp.unlink(missing_ok=True)
    if seg:
        from pipeline import inserts
        part = sd / "picture.page.mp4"
        inserts.render(seg, part, os.environ.get("WORKERS", "2"), f"{VW}x{VH}", FPS,
                       run=lambda cmd, cwd: subprocess.run(scoped(cmd), cwd=cwd).returncode)
        inserts.fit(part, tmp, round(doc["dur"] * FPS), ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p"], f"{VW}x{VH}", FPS)
        part.unlink()
    else:
        B.run(scoped(["node", "core/render/video.mjs", str(B.STYLE), "--fps", str(FPS), "--workers", os.environ.get("WORKERS", "2"),
                      "--q", f"f={key}&v=1&t0=0&t1={doc['dur']}", "--size", f"{VW}x{VH}", "--out", str(tmp)]), cwd=B.LIB)
    tmp.rename(raw)


def protected(d, sid):
    """12 Dec 2026: why this Short's files must not change by surprise (approved, scheduled or uploaded), or ''"""
    from pipeline import shorts as manifest
    e = next((s for s in manifest.load(d)["shorts"] if s.get("id") == sid), None) or {}
    return ", ".join(w for w, on in (("approved", e.get("approved")), (f"scheduled {e.get('schedule_ist')}", e.get("schedule_ist")),
                                     (f"uploaded to YouTube ({e.get('youtube_id')})", e.get("youtube_id"))) if on)


def _fetch_archived(d, rels):
    """12 Dec 2026: fetch Short files deleted after upload back from Drive (tools/archive.py); True when all are there afterwards"""
    try:
        import archive
        archive.ensure_local(SLUG, d.name, rels)
    except (Exception, SystemExit) as e:    # a sys.exit inside the fetch must not skip the guard
        print(f"could not fetch {', '.join(rels)} from Drive: {e}", file=sys.stderr)
    return all((d / r).exists() for r in rels)


def _write_key(f, val):
    t = f.with_name(f.name + ".tmp")
    t.write_text(val + "\n"); os.replace(t, f)


def ensure_short(d, sid, sd, seg, doc, text, key, title=None, rebuild=False):
    """picture -> mp4 + reel -> manifest, each step skipped while its key (picture.key, output.key) still matches its inputs.
    12 Dec 2026: a changed input used to reuse the old picture because only the file's existence was checked.
    New files are rendered to temporary names and swapped in with os.replace only after everything succeeded; a key file is
    written only after its files exist, so a crash leaves the old files and keys as they were.
    LEGACY: outputs without a key file (rendered and maybe approved before keys existed) get the key written for the
    current inputs and are NOT rendered again, but only when both the Short and the reel exist; with one missing, the picture
    is re-rendered only if an input is newer than picture.mp4. An approved, scheduled or uploaded Short (shorts.json) whose
    files would change is left alone with a warning and a non-zero exit unless rebuild (--rebuild) is given."""
    raw, out, reel = sd / "picture.mp4", d / "shorts" / f"{sid}.mp4", d / "shorts" / f"{sid}_reel.mp4"
    kf, okf = sd / "picture.key", sd / "output.key"
    who = protected(d, sid)
    if who and not rebuild and not (out.exists() and reel.exists()) and (d / "ARCHIVED.json").exists():
        _fetch_archived(d, [f"shorts/{sid}.mp4", f"shorts/{sid}_reel.mp4"])    # archived after upload: bring them back before judging
    pk = picture_key(sd, doc, seg)
    ok = output_key(sd, doc, pk)
    have_out = out.exists() and reel.exists()
    rd = lambda f: f.read_text().strip() if f.exists() else None
    need_pic, why = False, []
    if raw.exists():
        if kf.exists():
            need_pic = rd(kf) != pk
            if need_pic: why.append("scenes, look, page, narration timing or renderer code changed")
        elif not have_out:    # nothing vouches for this picture: trust it only if no input is newer
            newer = [rel for rel, f in picture_inputs(sd, doc, seg) if f.stat().st_mtime > raw.stat().st_mtime]
            need_pic = bool(newer)
            if need_pic: why.append(f"picture.mp4 has no key and is older than {', '.join(newer[:3])}")
    elif have_out and not (kf.exists() and rd(kf) != pk) and not (okf.exists() and rd(okf) != ok):
        pass                  # picture archived or cleaned, outputs still good: nothing needs it
    else:
        need_pic = True
        why.append("picture.mp4 is missing" if not have_out else "picture.mp4 is missing and its inputs changed")
    mix_stale = have_out and okf.exists() and rd(okf) != ok
    if mix_stale: why.append("picture, narration, captions or music changed since the last mix")
    need_mix = need_pic or not have_out or mix_stale
    if not have_out: why.append("the Short or the reel is missing")
    if need_mix and who and not rebuild:       # whether or not the files still exist (they are deleted locally after upload)
        print(f"WARNING: Short {sid} is {who}; its files and keys were NOT changed. Would rebuild because: {'; '.join(why) or 'outputs incomplete'}. "
              "Run again with --rebuild to replace the Short and the reel.", file=sys.stderr)
        sys.exit(GUARD_EXIT)
    if why:
        print(f"{'; '.join(why)}: " + ("picture and outputs are made again" if need_pic else "the Short and the reel are made again"))
    if not need_pic and raw.exists() and not (kf.exists() and rd(kf) == pk):
        _write_key(kf, pk)
        print("picture.mp4 has no key file (rendered before keys existed): key written for the current inputs, NOT re-rendered")
    if not need_mix:
        if not okf.exists():
            _write_key(okf, ok)
            print(f"{out.name} has no key file (rendered before keys existed): key written for the current inputs, NOT re-rendered")
        if not kf.exists():
            _write_key(kf, pk)
    else:
        npic, nout, nreel = sd / "picture.next.mp4", out.with_name(out.stem + ".next.mp4"), reel.with_name(reel.stem + ".next.mp4")
        tmps = (npic, nreel, nout)
        for t in tmps: t.unlink(missing_ok=True)
        try:
            if need_pic:
                render_picture(sd, seg, doc, key, npic)
            mix_and_encode(npic if need_pic else raw, sd / "narration.wav", doc, nout, nreel)
            late = "" if who or rebuild else protected(d, sid)     # 12 Dec 2026 (operator): approved or scheduled DURING
            if late:                                                # this render: keep the files the owner saw
                print(f"WARNING: Short {sid} became {late} while it rendered; the new files were discarded and the old ones "
                      "kept. Run again with --rebuild to replace them.", file=sys.stderr)
                sys.exit(GUARD_EXIT)
            if need_pic:
                os.replace(npic, raw)
            # reel first, Short mp4 last: the YouTube uploader reads the mp4. A crash between the two swaps leaves output.key
            # stale (it is written after both), so the next run notices and builds again instead of trusting a mixed pair.
            os.replace(nreel, reel); os.replace(nout, out)
        finally:
            for t in tmps: t.unlink(missing_ok=True)
        if need_pic:
            _write_key(kf, pk)
        _write_key(okf, ok)
    if not who or need_mix:       # a protected Short's entry is touched only when a rebuild really happened
        register(d, sid, doc, text, title, seg["style"] if seg else None, protect=bool(who))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("short")
    ap.add_argument("--check", action="store_true", help="scenes doc + lint, then stop")
    ap.add_argument("--stills", action="store_true", help="contact sheet only")
    ap.add_argument("--force", action="store_true", help="render even when the lint has errors")
    ap.add_argument("--rebuild", action="store_true", help="replace the files of an approved, scheduled or uploaded Short when its inputs changed (otherwise it is left alone, exit 4)")
    ap.add_argument("--title", help="manifest title for a new entry")
    ap.add_argument("--queue-renders", action="store_true", help="with --check, when it passes: queue the Short's render and its looks render (the run after narration sets it)")
    ap.add_argument("--variant", default="", help="comma list of looks: render the Short in each look from shorts/<id>/variants/<look>/page "
                    "(same narration, words and music; pipeline/short_variants.py) instead of the Short's own file; --force skips the palette check")
    o = ap.parse_args()
    d = Path(o.folder).resolve(); sid = o.short; sd = d / "shorts" / sid; key = f"{d.name}--s-{sid}"
    for f in ("narration.txt", "look.json" if (sd / "look.json").exists() else "scenes.json"):
        if not (sd / f).exists():
            sys.exit(f"{sd / f} is missing")
    import direction
    rules = direction.rules(SLUG).get("shorts", {})
    doc, audio, text = build_doc(d, sd, key, rules)
    if o.variant:      # the Short in other looks: same narration.wav, words.json and music, only the picture differs (its own file is never touched)
        from pipeline import short_variants as SV
        for look in [x.strip() for x in o.variant.split(",") if x.strip()]:
            print("variant:", SV.build(SLUG, HERE, d, sid, look, doc, force_palette=o.force)["file"])
        return
    rep = direction.lint_short(SLUG, text, direction.short_events(doc), audio)
    (sd / "lint.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print("lint:", json.dumps(rep, indent=2, ensure_ascii=False))
    missing = sorted({s["src"] for s in doc["scenes"] if s["type"] == "plate" and isinstance(s["src"], str) and not (B.STYLE / s["src"]).exists()})
    print(f"short {doc['dur']:.1f}s, {len(doc['scenes'])} scenes, {len(doc['caps'])} caption cards | plates missing: {missing or 'none'}")
    seg = look_seg(sd, sid, doc)
    if seg:      # a Short in another look: the look must be in the channel's palette and its page written
        from pipeline import inserts
        S = inserts.settings(direction.rules(SLUG))
        bad = (["insert styles are switched off for this channel (Playbook, Settings, Insert styles)"] if not S["enabled"] else
               [f"the look `{seg['style']}` is not in this channel's palette ({', '.join(sorted(S['styles'])) or 'empty'})"] if seg["style"] not in S["styles"] else [])
        bad += [] if (seg["dir"] / "index.html").exists() else [f"the Short's page {seg['dir'].relative_to(d)}/index.html is not written yet"]
        for m in bad:
            print("ERROR  ", m)
        missing = bad
        print(f"look: {seg['style']}")
    if o.check:
        if o.queue_renders and not (rep["errors"] or missing):
            from pipeline import short_variants as SV
            rel = lambda p: str(Path(p).resolve().relative_to(ROOT))
            py, me, vd = ".venv/bin/python", rel(__file__), rel(d)
            print("queue renders:", SV.queue_renders(SLUG, d, sid, ["bash", "-c", f"set -e; {py} {me} {vd} {sid}"],
                                                     lambda looks: [py, me, vd, sid, "--variant", looks]))
        sys.exit(2 if rep["errors"] or missing else 0)
    if (rep["errors"] or missing) and not o.force:
        sys.exit("not rendering: fix the errors above (or --force)")
    if o.stills:
        return stills(sd, key, doc["dur"], seg)
    out, reel = d / "shorts" / f"{sid}.mp4", d / "shorts" / f"{sid}_reel.mp4"
    ensure_short(d, sid, sd, seg, doc, text, key, o.title, o.rebuild)
    print(f"ready: {out} ({B.duration(out):.1f}s) + {reel} ({reel.stat().st_size / 1e6:.1f} MB); manifest: kind native, not approved")


if __name__ == "__main__":
    main()

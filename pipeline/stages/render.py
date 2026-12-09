"""Stage: render -> per-scene clips (Ken Burns motion) -> chapter mp4s -> final.mp4 + captions.srt."""
import json, random, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from pipeline.core import CONFIG, ROOT, Video, sh, duration
from pipeline.stages import motion

W, H = CONFIG["video"]["resolution"]
FPS = CONFIG["video"]["fps"]
RC = CONFIG["render"]


def _enc():
    preset = ["-preset", RC.get("x264_preset", "fast")] if RC["encoder"] == "libx264" else []
    return ["-c:v", RC["encoder"], *preset, "-b:v", RC["bitrate"], "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _motion(kind: str, frames: int) -> str:
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    return {
        "zoom_in": f"z='1+0.12*on/{frames}':{c}",
        "zoom_out": f"z='1.12-0.12*on/{frames}':{c}",
        "pan_left": f"z=1.12:x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)'",
        "pan_right": f"z=1.12:x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)'",
    }.get(kind, f"z='1+0.12*on/{frames}':{c}")


def _scene_clip(img, out, frames, motion):
    frames = max(1, frames)
    vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
          f"zoompan={_motion(motion, frames)}:d={frames}:s={W}x{H}:fps={FPS}")
    sh(["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-vf", vf, "-frames:v", str(frames), *_enc(), str(out)])


def _video_clip(src, out, frames, dur):
    """Stock clip: loop if short, scale/crop to frame, slight grade so it sits with the dark cards."""
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
          f"eq=brightness=-0.04:saturation=0.85,format=yuv420p")
    sh(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(src), "-t", f"{dur:.3f}", "-vf", vf, "-an",
        "-frames:v", str(frames), *_enc(), str(out)])


def _srt_time(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def render(v: Video):
    chapter_files, srt, offset, n = [], [], 0.0, 1
    for f in sorted(v.path("scenes").glob("ch*.json")):
        scenes = v.read_json(f"scenes/{f.name}")
        ch_out = v.path("render", f.stem + ".mp4")
        if not ch_out.exists():
            clips = []
            for s in scenes:
                c = v.path("render", "clips", s["id"] + ".mp4")
                if not c.exists():  # cumulative rounding so clip lengths never drift from the audio
                    frames = round((s["start"] + s["dur"]) * FPS) - round(s["start"] * FPS)
                    vid, img = v.path("assets", s["id"] + ".mp4"), v.path("assets", s["id"] + ".jpg")
                    tmp = c.with_name(c.stem + ".part.mp4")
                    if s["type"] in motion.MOTION_TYPES:
                        motion.render_scene(s, frames, tmp, _enc())
                    elif vid.exists():
                        _video_clip(vid, tmp, frames, frames / FPS)
                    elif img.exists() and s["type"] in ("stock", "image"):
                        _scene_clip(img, tmp, frames, s.get("motion", "zoom_in"))
                    else:  # no footage: narration as kinetic type, synced to the spoken words
                        ws = [{"w": w, "s": ts} for w, ts in s.get("words_t", [])]
                        motion.render_scene(dict(s, type="kinetic"), frames, tmp, _enc(), ws)
                    tmp.rename(c)
                clips.append(c)
            lst = v.path("render", "clips", f.stem + ".txt")
            lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
            sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-i", str(v.path("audio", f.stem + ".wav")),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", str(ch_out)])
            v.log(f"rendered {f.stem}")
        if all("words_t" in s for s in scenes):  # captions from script words with aligned times, ~42 chars
            flat = [(w, s["start"] + ts) for s in scenes for w, ts in s["words_t"]]
            line, t0 = [], 0.0
            for k, (w, ts) in enumerate(flat):
                if line and len(" ".join(line + [w])) > 42:
                    srt.append(f"{n}\n{_srt_time(offset + t0)} --> {_srt_time(offset + ts)}\n{' '.join(line)}\n"); n += 1
                    line = []
                if not line:
                    t0 = ts
                line.append(w)
            if line:
                end = scenes[-1]["start"] + scenes[-1]["dur"]
                srt.append(f"{n}\n{_srt_time(offset + t0)} --> {_srt_time(offset + end)}\n{' '.join(line)}\n"); n += 1
        else:
            for s in scenes:  # sidecar captions, approximate timing per scene
                srt.append(f"{n}\n{_srt_time(offset + s['start'])} --> {_srt_time(offset + s['start'] + s['dur'])}\n{s['text']}\n")
                n += 1
        chapter_files.append(ch_out)
        v.state.setdefault("chapter_starts", {})[f.stem] = round(offset, 2)
        offset += duration(ch_out)
    v.path("captions.srt").write_text("\n".join(srt))

    # join chapters, then build the soundtrack (music bed, ducking, SFX) and master it
    lst = v.path("render", "chapters.txt")
    lst.write_text("".join(f"file '{c.name}'\n" for c in chapter_files))
    joined = v.path("render", "joined.mp4")
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    mix_audio(v, joined, [c.stem for c in chapter_files], v.path("final.mp4"))
    v.log(f"final.mp4 ready ({duration(v.path('final.mp4'))/60:.1f} min)")


# --- soundtrack ------------------------------------------------------------------
# Levels in render.audio are LUFS on the master's scale: narration is set to loudnorm.i before mixing,
# music to music_gap_db (ducked down to music_under_db while words are spoken), each SFX to sfx_db.
SR = 48000
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aif", ".aiff")
MOOD_WORDS = [  # act-title keywords -> mood, used when the scene plan has no mood for a chapter
    ("tense", r"death|dying|crash|collapse|crisis|broke|panic|war|fight|threat|days|fall|danger|risk|fraud|raid"),
    ("somber", r"worth|cost|loss|lost|legacy|grief|after|end|price|ruin|exile|alone"),
    ("triumphant", r"rise|win|victory|triumph|comeback|empire|machine|boom|peak|crown|record"),
    ("curious", r"bet|gamble|secret|mystery|how|why|inside|question|puzzle|code|bet|idea|experiment"),
    ("warm", r"outsider|origin|beginning|begin|childhood|young|promise|home|family|first|dream"),
]


def _ac():
    return RC.get("audio", {})


def audio_profile() -> dict:
    """This channel's sound: allowed moods and which SFX folders play on which cue."""
    a = _ac()
    prof = a.get("profiles", {}).get(a.get("profile", ""), {})
    return {"moods": prof.get("moods") or ["tense", "curious", "somber", "warm", "triumphant", "ambient"],
            "sfx": prof.get("sfx") or {"transition": ["whoosh"], "reveal": ["tick"], "rehook": ["hit", "riser"]},
            "music_dir": ROOT / prof.get("music_dir", "assets/music"), "sfx_dir": ROOT / prof.get("sfx_dir", "assets/sfx")}


def chapter_title(v: Video, stem: str) -> str:
    ol = v.read_json("outline.json") if v.path("outline.json").exists() else {"chapters": []}
    c = next((c for c in ol["chapters"] if "ch%02d" % c["n"] == stem), {})
    return c.get("section") or c.get("title") or stem


def _infer_mood(title: str, k: int, n: int, allowed: list) -> str:
    t = title.lower()
    if "cold open" in t:
        m = "tense"
    elif re.search(r"ending|outro|conclusion|epilogue", t):
        m = "somber" if "somber" in allowed else "ambient"
    else:
        m = next((m for m, rx in MOOD_WORDS if re.search(rf"\b({rx})\b", t)), None)
        m = m or ["curious", "tense", "warm", "somber", "triumphant", "ambient"][k % 6]
    return m if m in allowed else allowed[k % len(allowed)]


def _chapter_moods(v: Video, stems: list) -> dict:
    allowed = audio_profile()["moods"]
    mp = v.path("scenes", "moods.json")
    planned = json.loads(mp.read_text()) if mp.exists() else {}
    return {st: planned[st] if planned.get(st) in allowed else _infer_mood(chapter_title(v, st), k, len(stems), allowed)
            for k, st in enumerate(stems)}


def _files(d: Path) -> list:
    return sorted(p for p in d.iterdir() if p.suffix.lower() in AUDIO_EXT) if d.exists() else []


def _pick_tracks(v: Video, moods: dict) -> dict:
    """One track per chapter from its mood folder, never the same track twice in a video. Kept in state.json
    so re-renders reuse the same choice."""
    mdir = audio_profile()["music_dir"]
    saved = v.state.get("music", {})
    if set(saved) == set(moods) and all((ROOT / p).exists() for p in saved.values()) \
            and all(saved[st].split("/")[-2] == moods[st] or not _files(mdir / moods[st]) for st in moods):
        return {st: ROOT / p for st, p in saved.items()}
    rng, used, out = random.Random(v.id), set(), {}
    for st, mood in moods.items():
        pool = [p for p in _files(mdir / mood) if p not in used]
        rng.shuffle(pool)
        if not pool:  # mood folder exhausted: borrow an unused track from another mood before repeating
            pool = [p for m in audio_profile()["moods"] for p in _files(mdir / m) if p not in used]
            if pool:
                v.log(f"music: no unused '{mood}' track for {st}, borrowing {pool[0].parent.name}/{pool[0].name}")
        if not pool:
            pool = _files(mdir / mood) or [p for m in audio_profile()["moods"] for p in _files(mdir / m)]
            if pool:
                v.log(f"music: library too small, repeating a track for {st}")
        if pool:
            out[st] = pool[0]; used.add(pool[0])
    v.state["music"] = {st: str(p.relative_to(ROOT)) for st, p in out.items()}
    v.state["music_moods"] = moods
    v.save()
    return out


_lufs_cache: dict = {}


def _lufs(path: Path, pad: float = 0.0) -> float:
    """Integrated loudness. Short SFX are padded to `pad` seconds so the 400 ms gating blocks can see them."""
    key = (str(path), pad)
    if key not in _lufs_cache:
        af = (f"apad=whole_dur={pad}," if pad else "") + "loudnorm=print_format=json"
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", af, "-f", "null", "-"],
                           capture_output=True, text=True)
        js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        _lufs_cache[key] = max(-70.0, float(js["input_i"])) if js["input_i"] not in ("-inf", "inf") else -70.0
    return _lufs_cache[key]


def _decode(path: Path, mono=True) -> np.ndarray:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1" if mono else "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _music_bed(v: Video, tracks: dict, durs: dict, total: float, fade_in: float, fade_out_at: float) -> Path:
    """Stereo bed: each chapter's track (looped with crossfades if short), crossfaded into the next one,
    centred on the chapter boundary; level music_gap_db; fade in over the cold open, out under the end screen."""
    a, X = _ac(), float(_ac().get("crossfade_seconds", 3))
    stems = list(durs)
    pieces = []
    for k, st in enumerate(stems):
        need = durs[st] + (X / 2 if k > 0 else 0) + (X / 2 if k < len(stems) - 1 else 0)
        src, piece = tracks[st], v.path("render", "mix", f"bed_{st}.wav")
        tl = duration(src)
        copies = 1 if tl >= need else int(np.ceil((need - X) / (tl - X)))
        ins, fc, last = [], [], "[0:a]"
        for i in range(copies):
            ins += ["-i", str(src)]
        for i in range(1, copies):
            fc.append(f"{last}[{i}:a]acrossfade=d={X}:c1=qsin:c2=qsin[x{i}]"); last = f"[x{i}]"
        fc.append(f"{last}atrim=0:{need:.3f},asetpts=N/SR/TB,aformat=sample_rates={SR}:channel_layouts=stereo[out]")
        raw = piece.with_name(piece.stem + ".raw.wav")
        sh(["ffmpeg", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]", "-c:a", "pcm_f32le", str(raw)])
        # level the slice actually used (a track's intro/outro would skew a whole-track measurement)
        gain = a.get("music_gap_db", -16) - _lufs(raw)
        sh(["ffmpeg", "-y", "-i", str(raw), "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_f32le", str(piece)])
        raw.unlink()
        pieces.append(piece)
    bed = v.path("render", "mix", "bed.wav")
    ins, fc, last = [], [], "[0:a]"
    for p in pieces:
        ins += ["-i", str(p)]
    for i in range(1, len(pieces)):
        fc.append(f"{last}[{i}:a]acrossfade=d={X}:c1=qsin:c2=qsin[x{i}]"); last = f"[x{i}]"
    fo = max(0.5, total - fade_out_at)
    fc.append(f"{last}atrim=0:{total:.3f},afade=t=in:st=0:d={max(0.5, fade_in):.3f},"
              f"afade=t=out:st={total - fo:.3f}:d={fo:.3f}[out]")
    sh(["ffmpeg", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]", "-c:a", "pcm_f32le", str(bed)])
    return bed


def _write_track(path: Path, n: int, events: list, intervals: list = (), level: float = 0.0):
    """Mono track written in blocks (a 40-minute float array would not fit comfortably): `events` are
    (start_sample, samples) placed and summed; `intervals` are (a, b) sample ranges held at `level`."""
    blk = SR * 10
    events = sorted(events, key=lambda e: e[0])
    with sf.SoundFile(str(path), "w", SR, 1, "FLOAT") as f:
        for b0 in range(0, n, blk):
            b1 = min(n, b0 + blk)
            buf = np.zeros(b1 - b0, dtype=np.float32)
            for a, b in intervals:
                if a < b1 and b > b0:
                    buf[max(a, b0) - b0:min(b, b1) - b0] = level
            for s0, x in events:
                if s0 < b1 and s0 + len(x) > b0:
                    lo, hi = max(s0, b0), min(s0 + len(x), b1)
                    buf[lo - b0:hi - b0] += x[lo - s0:hi - s0]
            f.write(buf)


def _speech_intervals(v: Video, starts: dict, durs: dict) -> list:
    """Narration spans in seconds from the aligned words; gaps shorter than gap_seconds are bridged so the
    music only rises in real pauses. Without word timestamps a chapter counts as all speech."""
    gap, lead = float(_ac().get("gap_seconds", 1.5)), _ac().get("duck_attack_ms", 250) / 1000
    spans = []
    for st, off in starts.items():
        wf = v.path("words", st + ".json")
        words = v.read_json(f"words/{st}.json") if wf.exists() else []
        if not words:
            spans.append([off, off + durs[st]]); continue
        for w in words:
            spans.append([off + w["s"] - lead, off + w["e"] + 0.15])
    spans.sort()
    merged = []
    for a, b in spans:
        if merged and a - merged[-1][1] < gap:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([max(0.0, a), b])
    return merged


def _word_time(scenes: list, idx: int):
    """Chapter-relative time of script word `idx` (beats are anchored to script word indexes)."""
    k = 0
    for s in scenes:
        wt = s.get("words_t") or []
        if idx < k + len(wt):
            return s["start"] + wt[idx - k][1]
        k += len(wt)
    return None


def _sfx_cues(v: Video, stems: list, starts: dict) -> tuple:
    """(time, priority, cue) for every cue: scene transitions, chart/on-screen-text reveals, re-hooks; plus
    the end-screen time if the script marks one."""
    cues, end_screen = [], None
    for st in stems:
        sc, off = v.read_json(f"scenes/{st}.json"), starts[st]
        if audio_profile()["sfx"].get("transition_on", "scene") == "scene":
            for s in sc[1:]:
                cues.append((off + s["start"], 1, "transition"))
        if st != stems[0]:
            cues.append((off, 1, "transition"))
        bf = v.path("script", st + ".beats.json")
        for b in (v.read_json(f"script/{st}.beats.json") if bf.exists() else []):
            t = _word_time(sc, b["word"])
            if t is None:
                continue
            if b["kind"] in ("CHART", "ON-SCREEN TEXT"):
                cues.append((off + t, 2, "reveal"))
            elif b["kind"] == "RE-HOOK":
                cues.append((off + t, 3, "rehook"))
            elif "end screen" in b.get("direction", "").lower() and st == stems[-1]:
                end_screen = off + t
    return cues, end_screen


def _sfx_track(v: Video, cues: list, total: float) -> Path:
    """Pick cues by priority, at most one every sfx_min_gap seconds; each SFX's peak lands on its cue."""
    a, prof = _ac(), audio_profile()
    gap = float(a.get("sfx_min_gap", 4))
    chosen = []
    for t, pr, cue in sorted(cues, key=lambda c: (-c[1], c[0])):
        if t > 0.5 and all(abs(t - c[0]) >= gap for c in chosen):
            chosen.append((t, pr, cue))
    chosen.sort()
    bank = {cue: [f for typ in types for f in _files(prof["sfx_dir"] / typ)]
            for cue, types in prof["sfx"].items() if isinstance(types, list)}
    events, used, cache = [], [], {}
    for k, (t, _, cue) in enumerate(chosen):
        files = bank.get(cue) or []
        if not files:
            continue
        f = files[k % len(files)]
        if f not in cache:
            x = _decode(f)
            x = x * np.float32(10 ** ((a.get("sfx_db", -20) - _lufs(f, pad=0.5)) / 20))
            cache[f] = (x, int(np.argmax(np.abs(x))))
        x, peak = cache[f]
        s0 = max(0, int(t * SR) - peak)
        events.append((s0, x))
        used.append({"t": round(t, 2), "cue": cue, "file": str(f.relative_to(ROOT))})
    v.write_json("render/mix/sfx.json", used)
    out = v.path("render", "mix", "sfx.wav")
    _write_track(out, int(total * SR), events)
    return out


def mix_audio(v: Video, joined: Path, stems: list, final: Path):
    a = _ac()
    ln = a.get("loudnorm", {"i": -14, "tp": -1, "lra": 11})
    starts = {st: v.state["chapter_starts"][st] for st in stems}
    total = duration(joined)
    durs = {st: (starts[stems[k + 1]] if k + 1 < len(stems) else total) - starts[st] for k, st in enumerate(stems)}

    cues, end_screen = _sfx_cues(v, stems, starts)
    sfx = _sfx_track(v, cues, total)
    tracks = _pick_tracks(v, _chapter_moods(v, stems))
    tracks = {st: tracks[st] for st in stems if st in tracks}

    voice_gain = ln["i"] - _lufs(joined)
    inputs = ["-i", str(joined), "-i", str(sfx)]
    fc = [f"[0:a]volume={voice_gain:.2f}dB,aformat=sample_rates={SR}:channel_layouts=stereo[v]",
          f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo[s]"]
    mixin = "[v][s]"
    if len(tracks) == len(stems):
        fi = a.get("fade_in", "cold_open")
        if fi == "cold_open":
            fade_in = durs[stems[0]] if "cold open" in chapter_title(v, stems[0]).lower() else 5.0
        else:
            fade_in = float(fi)
        es = float(a.get("end_screen_seconds", 20))
        fade_out_at = end_screen if end_screen and end_screen < total - 3 else total - es
        bed = _music_bed(v, tracks, durs, total, fade_in, fade_out_at)
        # sidechain key: constant level while narration runs, silent in gaps > gap_seconds, so the compressor
        # pulls the bed down by exactly (music_gap_db - music_under_db) under speech and lets it back up in pauses
        key = v.path("render", "mix", "duck_key.wav")
        spans = _speech_intervals(v, starts, durs)
        _write_track(key, int(total * SR), [], [(int(x * SR), int(y * SR)) for x, y in spans], level=0.5)
        depth, ratio = a.get("music_gap_db", -16) - a.get("music_under_db", -24), 20.0
        thr = 10 ** ((20 * np.log10(0.5) - depth / (1 - 1 / ratio)) / 20)
        inputs += ["-i", str(bed), "-i", str(key)]
        fc.append(f"[2:a][3:a]sidechaincompress=threshold={thr:.5f}:ratio={ratio}:knee=1:detection=rms:"
                  f"attack={a.get('duck_attack_ms', 250)}:release={a.get('duck_release_ms', 900)}[m]")
        mixin += "[m]"
        v.log("music: " + ", ".join(f"{st}={p.parent.name}/{p.name}" for st, p in tracks.items()))
    else:
        v.log("music: no tracks in the music library for this channel; mixing narration + SFX only")
    n_in = mixin.count("[")
    fc.append(f"{mixin}amix=inputs={n_in}:normalize=0:duration=first[a]")
    premix = v.path("render", "mix", "premix.wav")
    sh(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_f32le", str(premix)])

    # two-pass loudnorm: measure, then apply linearly so the music/voice balance is kept
    # AAC encoding overshoots true peak by ~0.3-0.5 dB, so the limiter aims below the configured ceiling
    target = f"I={ln['i']}:TP={ln['tp'] - ln.get('aac_headroom', 0.8)}:LRA={ln['lra']}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af",
                        f"loudnorm={target}:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
    sh(["ffmpeg", "-y", "-i", str(joined), "-i", str(premix), "-map", "0:v", "-map", "1:a", "-af", af,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), str(final)])


def music_credits(v: Video) -> str:
    """Attribution lines for the tracks this video used, read from assets/music/SOURCES.md
    (table columns: File | Title | Artist | Source | License | Credit). CC-BY tracks need this in the description."""
    src = audio_profile()["music_dir"] / "SOURCES.md"
    if not src.exists() or not v.state.get("music"):
        return ""
    rows = {}
    for line in src.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and cells[0].startswith("`") and not cells[5].lower().startswith("none"):
            rows[cells[0].strip("`")] = cells[5].replace("<br>", "\n")
    used = dict.fromkeys(str(Path(p).relative_to("assets/music")) for p in v.state["music"].values())
    return "\n\n".join(rows[f] for f in used if f in rows)

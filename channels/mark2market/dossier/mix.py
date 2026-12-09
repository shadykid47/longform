#!/usr/bin/env python3
"""Dossier soundtrack: narration + Epidemic music bed (one track per chapter mood, ducked under speech) +
a sound effect on every on-screen event the renderer emits (window.EV: stamp, hit, pop, tick, paper, pencil,
type, whoosh, bell, ...) + a transition stinger at each chapter change. Mastered to -14 LUFS.

Usage (from longform/): .venv/bin/python channels/mark2market/dossier/mix.py [video_id]
Needs channels/mark2market/dossier/events/chNN.json (written by build.sh via Lemo-Opuscar events.mjs).
SFX source per event type, first found wins:
  assets/sfx/epidemic/<type>/*  (Epidemic Sound downloads, rotated)  ->  channels/mark2market/dossier/sfx/<type>.wav (pilot bank, earshot)
Stingers: assets/music/stingers/* (Epidemic), one per chapter change, rotated; skipped if the folder is empty.
"""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))   # repo root
from pipeline.core import ROOT, Video, sh, duration                      # noqa: E402
from pipeline.stages import render as R                                  # noqa: E402

D = Path(__file__).resolve().parent
SR = R.SR
# event type -> (loudness LUFS on the master scale, min gap between two of the same type s, max length s)
LEVEL = {'stamp': (-23, .5, 1.2), 'stamp2': (-28, .3, 1.0), 'hit': (-24, .4, 1.5), 'thud': (-27, .4, 1.2),
         'pop': (-32, .35, .6), 'tick': (-37, .12, .3), 'paper': (-31, .5, 1.2), 'pencil': (-33, .8, 1.2),
         'type': (-34, .2, .6), 'whoosh': (-30, .6, 1.2), 'bell': (-26, 1, 2.2), 'shutter': (-29, .3, .6),
         'twang': (-34, .5, 1.5), 'creak': (-35, .8, 1.6), 'drone': (-34, 2, 3.2), 'bubble': (-32, .3, .8)}
STINGER_DB = -22          # stinger loudness at a chapter change
BED_DIP_DB = -8           # music dips this much for the stinger


def bank_for(kind):
    ep = ROOT / "assets" / "sfx" / "epidemic" / kind
    files = R._files(ep)
    if files:
        return files
    f = D / "sfx" / f"{kind}.wav"
    return [f] if f.exists() else []


def load_take(f, kind, cache={}):
    if f not in cache:
        x = R._decode(f)
        lv, _, mx = LEVEL[kind]
        x = x[:int(mx * SR)].copy()
        fl = min(len(x), int(.05 * SR)); x[-fl:] *= np.linspace(1, 0, fl, dtype=np.float32)
        x *= np.float32(10 ** ((lv - R._lufs(f, pad=0.5)) / 20))
        cache[f] = (x, int(np.argmax(np.abs(x))))
    return cache[f]


def main(vid):
    v = Video(vid)
    stems = sorted(p.stem for p in v.path("scenes").glob("ch??.json"))
    starts = {st: v.state["chapter_starts"][st] for st in stems}
    nar = [v.path("audio", f"{st}.wav") for st in stems]
    total = starts[stems[-1]] + duration(nar[-1])
    durs = {st: (starts[stems[k + 1]] if k + 1 < len(stems) else total) - starts[st] for k, st in enumerate(stems)}
    mix_dir = v.path("dossier", "mix"); mix_dir.mkdir(parents=True, exist_ok=True)
    ln = R._ac().get("loudnorm", {"i": -14, "tp": -1, "lra": 11})

    # narration on its chapter offsets
    voice = mix_dir / "voice.wav"
    R._write_track(voice, int(total * SR), [(int(starts[st] * SR), R._decode(f)) for st, f in zip(stems, nar)])
    vgain = ln["i"] - R._lufs(voice)

    # SFX from the renderer's events
    events, used, nxt = [], [], {}
    last = {}
    for st in stems:
        ef = D / "events" / f"{st}.json"
        if not ef.exists():
            print("no events for", st); continue
        for e in sorted(json.loads(ef.read_text())["ev"], key=lambda e: e["t"]):
            k = e["type"]
            if k not in LEVEL: continue
            t = starts[st] + e["t"]
            if t - last.get(k, -9) < LEVEL[k][1]: continue
            files = bank_for(k)
            if not files: continue
            last[k] = t
            i = nxt.get(k, 0); nxt[k] = i + 1
            x, pk = load_take(files[i % len(files)], k)
            g = np.float32(min(1.4, max(.3, e.get("gain", 1))))
            events.append((max(0, int(t * SR) - pk), x * g))
            used.append({"t": round(t, 2), "type": k, "file": str(files[i % len(files)].relative_to(ROOT))})
    # transition stingers at chapter changes (peak on the cut)
    stingers = R._files(ROOT / "assets" / "music" / "stingers")
    dips = []
    for k, st in enumerate(stems[1:]):
        if not stingers: break
        f = stingers[k % len(stingers)]
        x = R._decode(f)[:int(6 * SR)].copy()
        fl = min(len(x), int(.4 * SR)); x[-fl:] *= np.linspace(1, 0, fl, dtype=np.float32)
        x *= np.float32(10 ** ((STINGER_DB - R._lufs(f, pad=0.5)) / 20))
        pk = int(np.argmax(np.abs(x)))   # risers build into the cut, stingers hit on it
        events.append((max(0, int(starts[st] * SR) - pk), x))
        dips.append((starts[st] - pk / SR - .3, starts[st] + 1.2))
        used.append({"t": starts[st], "type": "stinger", "file": str(f.relative_to(ROOT))})
    sfx = mix_dir / "sfx.wav"
    R._write_track(sfx, int(total * SR), events)
    (mix_dir / "sfx.json").write_text(json.dumps(used, indent=0))
    print(f"sfx: {len(used)} cues", {k: sum(1 for u in used if u['type'] == k) for k in sorted({u['type'] for u in used})})

    # music bed (Epidemic tracks by chapter mood), ducked under speech, dipped under stingers
    tracks = R._pick_tracks(v, R._chapter_moods(v, stems))
    print("music:", {st: Path(p).name for st, p in tracks.items()})
    a = R._ac()
    bed = R._music_bed(v, tracks, durs, total, fade_in=4.0, fade_out_at=total - float(a.get("end_screen_seconds", 20)))
    key = mix_dir / "duck_key.wav"
    spans = R._speech_intervals(v, starts, durs) + [list(d) for d in dips]
    R._write_track(key, int(total * SR), [], [(int(x * SR), int(y * SR)) for x, y in spans], level=0.5)
    depth, ratio = a.get("music_gap_db", -16) - a.get("music_under_db", -24), 20.0
    thr = 10 ** ((20 * np.log10(0.5) - depth / (1 - 1 / ratio)) / 20)

    premix = mix_dir / "premix.wav"
    fc = [f"[0:a]volume={vgain:.2f}dB,aformat=sample_rates={SR}:channel_layouts=stereo[v]",
          f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo[s]",
          f"[2:a][3:a]sidechaincompress=threshold={thr:.5f}:ratio={ratio}:knee=1:detection=rms:"
          f"attack={a.get('duck_attack_ms', 250)}:release={a.get('duck_release_ms', 900)}[m]",
          "[v][s][m]amix=inputs=3:normalize=0:duration=first[a]"]
    sh(["ffmpeg", "-y", "-i", str(voice), "-i", str(sfx), "-i", str(bed), "-i", str(key),
        "-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_f32le", str(premix)])
    import subprocess
    target = f"I={ln['i']}:TP={ln['tp'] - ln.get('aac_headroom', 0.8)}:LRA={ln['lra']}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af",
                        f"loudnorm={target}:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
    out = mix_dir / "soundtrack.m4a"
    sh(["ffmpeg", "-y", "-i", str(premix), "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), str(out)])
    for f in (voice, sfx, key, premix):
        f.unlink(missing_ok=True)
    print("ready:", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "nvidia-doc")

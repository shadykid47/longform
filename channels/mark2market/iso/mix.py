#!/usr/bin/env python3
"""Iso soundtrack: narration + Epidemic music bed (one track per chapter mood from moods.json, ducked under speech) +
a sound on every renderer event (window.EV) + a stinger at each chapter change. Mastered to -14 LUFS, <= -1 dBTP.

Usage (from longform/): .venv/bin/python channels/mark2market/iso/mix.py <video_id> [--only ch03 ch04]
Needs videos/<id>/iso/events/chNN.json (build.sh writes them with Lemo-Opuscar events.mjs).
Writes videos/<id>/iso/mix/soundtrack.wav (or soundtrack_<chs>.wav with --only): already loudness-normalised PCM.
ffmpeg 6.1: loudnorm runs on the WAV alone and the length is checked afterwards (6.x can under-report length through
loudnorm); build.sh then muxes with -c:v copy and AAC 192k, as in style-tests/iso-infographic/mux_ff6.sh.

Event -> sound (first found wins):
  Epidemic recordings  assets/sfx/epidemic/<folder>/*   whoosh, pop, paper, pen/pencil->pencil, thud, stamp, hit, bell, type, shutter
  procedural bank      channels/mark2market/iso/sfx/<kind>_<n>.wav (sfxbank.py)   coin, clink, tile, block, tick, plink,
                       slide, cut, servo, note (marimba), rattle, hum
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))   # repo root
from pipeline.core import ROOT, Video, sh, duration                      # noqa: E402
from pipeline.stages import render as R                                  # noqa: E402

D = Path(__file__).resolve().parent
SR = R.SR
# kind -> (LUFS on the master scale, min gap between two of the same kind s, max length s, Epidemic folder or None)
LEVEL = {
    'whoosh': (-31, .6, 1.2, 'whoosh'), 'pop': (-33, .3, .6, 'pop'), 'paper': (-32, .5, 1.0, 'paper'),
    'pen': (-35, .6, .9, 'pencil'), 'thud': (-29, .35, 1.0, 'thud'), 'stamp': (-27, .5, 1.0, 'stamp2'),
    'hit': (-25, .5, 1.5, 'hit'), 'bell': (-28, 1, 2.0, 'bell'), 'type': (-35, .2, .6, 'type'),
    # Dossier paper-exhibit sounds (paper/exhibits.js): pencil on paper, camera shutter
    'pencil': (-34, .45, 1.0, 'pencil'), 'shutter': (-30, .6, 1.0, 'shutter'),
    'coin': (-33, .07, .4, None), 'clink': (-30, .3, .9, None), 'tile': (-35, .07, .2, None), 'block': (-32, .1, .2, None),
    'tick': (-38, .1, .1, None), 'plink': (-34, .15, .4, None), 'slide': (-35, .15, .3, None), 'cut': (-33, .4, .4, None),
    'servo': (-36, .4, .5, None), 'note': (-31, .3, 1.4, None), 'rattle': (-35, .4, .4, None), 'hum': (-44, 2, 6, None),
}
STINGER_DB, BED_DIP_DB = -22, -8


def bank_for(kind):
    ep = LEVEL[kind][3]
    files = R._files(ROOT / "assets" / "sfx" / "epidemic" / ep) if ep else []
    return files or sorted((D / "sfx").glob(f"{kind}_*.wav"))


def load_take(f, kind, dur=None, cache={}):
    key = (f, round(dur or 0, 1))
    if key not in cache:
        x = R._decode(f)
        lv, _, mx = LEVEL[kind][:3]
        L = int(min(mx, dur or mx) * SR)
        if kind == 'hum' and dur and len(x) < L: x = np.tile(x, int(np.ceil(L / len(x))))
        x = x[:L].copy()
        fl = min(len(x), int((.4 if kind == 'hum' else .05) * SR)); x[-fl:] *= np.linspace(1, 0, fl, dtype=np.float32)
        x *= np.float32(10 ** ((lv - R._lufs(f, pad=0.5)) / 20))
        cache[key] = (x, 0 if kind == 'hum' else int(np.argmax(np.abs(x))))
    return cache[key]


def main(vid, only=None):
    v = Video(vid)
    allst = sorted(p.stem for p in v.path("scenes").glob("ch??.json"))
    meta = json.loads((D / "scenes" / "meta.json").read_text())["chapters"]
    stems = [s for s in allst if not only or s in only]
    durs = {st: float(meta[st]["dur"]) for st in stems}           # picture length of each chapter (prep.py)
    starts, acc = {}, 0.0
    for st in stems: starts[st] = acc; acc += durs[st]
    total = acc
    out_dir = v.path("iso", "mix"); out_dir.mkdir(parents=True, exist_ok=True)
    v.path("render", "mix").mkdir(parents=True, exist_ok=True)     # R._music_bed builds its pieces there
    tag = "" if stems == allst else "_" + "-".join(stems)
    ln = R._ac().get("loudnorm", {"i": -14, "tp": -1, "lra": 11})

    voice = out_dir / "voice.wav"
    R._write_track(voice, int(total * SR), [(int(starts[st] * SR), R._decode(v.path("audio", f"{st}.wav"))) for st in stems])
    vgain = ln["i"] - R._lufs(voice)

    events, used, nxt, last = [], [], {}, {}
    for st in stems:
        ef = v.path("iso", "events", f"{st}.json")
        if not ef.exists(): print("no events for", st); continue
        for e in sorted(json.loads(ef.read_text())["ev"], key=lambda e: e["t"]):
            k = e["type"]
            if k not in LEVEL or e["t"] > durs[st]: continue
            t = starts[st] + e["t"]
            if t - last.get(k, -9) < LEVEL[k][1]: continue
            files = bank_for(k)
            if not files: continue
            last[k] = t; i = nxt.get(k, 0); nxt[k] = i + 1
            f = files[i % len(files)]
            x, pk = load_take(f, k, e.get("d") if k == 'hum' else None)
            g = np.float32(min(1.4, max(.25, e.get("gain", 1))))
            events.append((max(0, int(t * SR) - pk), x * g))
            used.append({"t": round(t, 2), "type": k, "file": str(f.relative_to(ROOT))})
    stingers = R._files(ROOT / "assets" / "music" / "stingers")
    dips = []
    for k, st in enumerate(stems[1:]):
        if not stingers: break
        f = stingers[(allst.index(st) - 1) % len(stingers)]
        x = R._decode(f)[:int(6 * SR)].copy()
        fl = min(len(x), int(.4 * SR)); x[-fl:] *= np.linspace(1, 0, fl, dtype=np.float32)
        x *= np.float32(10 ** ((STINGER_DB - R._lufs(f, pad=0.5)) / 20))
        pk = int(np.argmax(np.abs(x)))
        events.append((max(0, int(starts[st] * SR) - pk), x))
        dips.append((starts[st] - pk / SR - .3, starts[st] + 1.2))
        used.append({"t": starts[st], "type": "stinger", "file": str(f.relative_to(ROOT))})
    sfx = out_dir / "sfx.wav"
    R._write_track(sfx, int(total * SR), events)
    (out_dir / f"sfx{tag}.json").write_text(json.dumps(used, indent=0))
    print(f"sfx: {len(used)} cues", {k: sum(1 for u in used if u['type'] == k) for k in sorted({u['type'] for u in used})})

    # moods/tracks are picked for the whole video (kept in state.json), then cut to the chapters being mixed
    tracks = R._pick_tracks(v, R._chapter_moods(v, allst))
    tracks = {st: tracks[st] for st in stems}
    print("music:", {st: Path(p).name for st, p in tracks.items()})
    a = R._ac()
    end = total - float(a.get("end_screen_seconds", 20)) if stems[-1] == allst[-1] else total + 10
    bed = R._music_bed(v, tracks, durs, total, fade_in=4.0 if stems[0] == allst[0] else 1.0, fade_out_at=end)
    key = out_dir / "duck_key.wav"
    spans = R._speech_intervals(v, starts, durs) + [list(d) for d in dips]
    R._write_track(key, int(total * SR), [], [(int(x * SR), int(y * SR)) for x, y in spans], level=0.5)
    depth, ratio = a.get("music_gap_db", -16) - a.get("music_under_db", -24), 20.0
    thr = 10 ** ((20 * np.log10(0.5) - depth / (1 - 1 / ratio)) / 20)

    premix = out_dir / "premix.wav"
    fc = [f"[0:a]volume={vgain:.2f}dB,aformat=sample_rates={SR}:channel_layouts=stereo[v]",
          f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo[s]",
          f"[2:a][3:a]sidechaincompress=threshold={thr:.5f}:ratio={ratio}:knee=1:detection=rms:"
          f"attack={a.get('duck_attack_ms', 250)}:release={a.get('duck_release_ms', 900)}[m]",
          "[v][s][m]amix=inputs=3:normalize=0:duration=first[a]"]
    sh(["ffmpeg", "-y", "-i", str(voice), "-i", str(sfx), "-i", str(bed), "-i", str(key),
        "-filter_complex", ";".join(fc), "-map", "[a]", "-c:a", "pcm_f32le", str(premix)])
    # two-pass loudnorm on the WAV alone; TP target leaves room for the AAC encode to stay <= -1 dBTP
    target = f"I={ln['i']}:TP={min(-1.5, ln['tp'] - .5)}:LRA={ln['lra']}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af", f"loudnorm={target}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
    out = out_dir / f"soundtrack{tag}.wav"
    sh(["ffmpeg", "-y", "-i", str(premix), "-af", af, "-c:a", "pcm_s24le", "-ar", str(SR), str(out)])
    da, dn = duration(premix), duration(out)
    if dn < da - 0.05: raise SystemExit(f"normalised audio is short: {dn:.2f}s of {da:.2f}s")
    for f in (voice, sfx, key, premix): f.unlink(missing_ok=True)
    print(f"ready: {out} ({dn:.2f}s)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args: sys.exit(__doc__)
    only = args[args.index("--only") + 1:] if "--only" in args else None
    main(args[0], only)

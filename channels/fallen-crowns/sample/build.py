#!/usr/bin/env python3
"""Fallen Crowns style test: narration -> word times -> cue file -> map render -> mix -> samples/fallen-crowns/style-test.mp4

Usage: .venv/bin/python channels/fallen-crowns/sample/build.py [voice]   (default bm_george)
Needs samples/fallen-crowns/voices/<voice>.wav from voices.py, the Lemo-Opuscar library at ~/lemo-opuscar, ffmpeg.
Steps skip work whose output exists; delete a file to redo that step.
"""
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
STYLE = HERE.parent / "style"
OUT = ROOT / "samples" / "fallen-crowns"
LIB = Path(os.environ.get("LIB", Path.home() / "lemo-opuscar"))
VOICE = sys.argv[1] if len(sys.argv) > 1 else "bm_george"
MUSIC = ROOT / "assets/music/somber/ES_Eyes Forever Closed - Kikoru.mp3"  # Epidemic: safelist only covers Mark2Market; test use only
SFX = {"paper": ROOT / "assets/sfx/paper/paper_1.wav", "hit": ROOT / "assets/sfx/hit/low_hit_1.wav",
       "crack": ROOT / "assets/sfx/hit/slam.wav"}
SFX_DB = {"paper": -26, "hit": -22, "crack": -24}

# cue name -> (narration word, occurrence)
CUES = {"onon": ("onon", 1), "kurultai": ("kurultai", 1), "temujin": ("temujin", 1), "genghis": ("genghis", 1),
        "ruled": ("ruled", 1), "siberia": ("siberia", 1), "gobi": ("gobi", 1), "broken": ("broken", 1),
        "china": ("china", 1), "west": ("west", 1), "cities": ("cities", 1), "caspian": ("caspian", 1),
        "grandsons": ("grandsons", 1), "poland": ("poland", 1), "hungary": ("hungary", 1), "knights": ("knights", 1),
        "legnica": ("legnica", 1), "mohi": ("mohi", 1), "lost": ("lost", 1), "turned2": ("turned", 2),
        "historians": ("historians", 1), "argue": ("argue", 1), "largest": ("largest", 1), "khanates": ("khanates", 1),
        "story": ("story", 1)}


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd)[:200]); subprocess.run(cmd, check=True, **kw)


# captions: phrases of at most ~7 words, broken at punctuation; spoken numbers shown as digits
SPOKEN = {"twelve-oh-six": "1206", "twelve forty-one": "1241", "twelve forty-two": "1242", "twelve fifty-eight": "1258", "twelve sixty": "1260"}


def captions(raw, times, heard, dur_audio, max_words=7):
    ends = {round(w["s"], 3): w["e"] for w in heard}
    out, cur = [], []
    for i, w in enumerate(raw):
        cur.append(i)
        stop = w[-1] in ".,;:?!" or len(cur) >= max_words
        if stop or i == len(raw) - 1:
            a = times[cur[0]]
            last = times[cur[-1]]
            b = ends.get(round(last, 3), last + 0.35) + 0.15          # hold a moment past the last word
            nxt = times[i + 1] if i + 1 < len(raw) else dur_audio
            b = min(max(b, a + 0.9), nxt if nxt > a else b)
            txt = " ".join(raw[k] for k in cur)
            for k, v in SPOKEN.items():
                txt = re.sub(k, v, txt, flags=re.I)
            out.append([round(a, 3), round(b, 3), txt])
            cur = []
    return out


def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wav = OUT / f"narration_{VOICE}.wav"
    if not wav.exists():
        src = OUT / "voices" / f"{VOICE}.wav"
        if not src.exists():
            sys.exit(f"missing {src}: run voices.py first")
        shutil.copy(src, wav)
    dur_audio = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                                     capture_output=True, text=True, check=True).stdout)

    words_f = OUT / f"words_{VOICE}.json"
    if not words_f.exists():
        from faster_whisper import WhisperModel
        m = WhisperModel("small.en", device="cpu", compute_type="int8")
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        segs, _ = m.transcribe(np.frombuffer(pcm, dtype=np.float32), language="en", word_timestamps=True, vad_filter=False)
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in (s.words or [])]
        words_f.write_text(json.dumps(words, indent=1))
    heard = json.loads(words_f.read_text())

    # narration tokens get the time of the matching heard word; gaps are interpolated
    raw = [w for w in (HERE / "narration.txt").read_text().split() if norm(w)]   # display words, parallel to script
    script = [norm(w) for w in raw]
    hw = [norm(w["w"]) for w in heard]
    times = [None] * len(script)
    for a, b, n in difflib.SequenceMatcher(None, script, hw, autojunk=False).get_matching_blocks():
        for k in range(n):
            times[a + k] = heard[b + k]["s"]
    known = [i for i, t in enumerate(times) if t is not None]
    for i in range(len(times)):
        if times[i] is None:
            lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
            if lo is None: times[i] = times[hi]
            elif hi is None: times[i] = times[lo]
            else: times[i] = times[lo] + (times[hi] - times[lo]) * (i - lo) / (hi - lo)
    cues = {}
    for name, (word, occ) in CUES.items():
        idx = [i for i, w in enumerate(script) if w == word]
        if len(idx) < occ:
            sys.exit(f"cue {name}: '{word}' #{occ} not in narration")
        cues[name] = round(times[idx[occ - 1]], 3)
    dur = round(max(dur_audio + 1.0, cues["story"] + 7.0), 2)
    (STYLE / "scenes").mkdir(exist_ok=True)
    caps = captions(raw, times, heard, dur_audio)
    (STYLE / "scenes" / "sample.json").write_text(json.dumps({"voice": VOICE, "dur": dur, "cues": cues, "caps": caps}, indent=1))
    srt = "\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(caps))
    (OUT / f"style-test_{VOICE}.srt").write_text(srt)
    print(f"narration {dur_audio:.1f}s, film {dur:.1f}s, {len(known)}/{len(script)} words matched")

    pic = OUT / "picture.mp4"
    if not pic.exists():
        run(["node", "core/render/video.mjs", str(STYLE), "--fps", "24", "--workers", "6", "--q", "f=sample", "--out", str(pic)], cwd=LIB)

    # mix: narration, music ducked under it, SFX on the film's events, mastered to -14 LUFS
    events = [(0.0, "paper"), (cues["genghis"], "hit"), (cues["legnica"], "hit"), (cues["mohi"], "hit"),
              (cues["khanates"], "crack"), (cues["story"] - .4, "paper")]
    inputs = ["-i", str(wav), "-stream_loop", "-1", "-i", str(MUSIC)]
    fl = [f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur={dur}[nar]",
          f"[2:a]aresample=48000,atrim=0:{dur},volume=-21dB,afade=t=in:d=3,afade=t=out:st={dur - 5}:d=5[mus]",
          "[nar]asplit=2[n1][n2]", "[mus][n2]sidechaincompress=threshold=0.02:ratio=4:attack=250:release=900[duck]"]
    mixes = ["[n1]", "[duck]"]
    for k, (t, kind) in enumerate(events):
        inputs += ["-i", str(SFX[kind])]
        ms = int(t * 1000)
        fl.append(f"[{k + 3}:a]aresample=48000,aformat=channel_layouts=stereo,volume={SFX_DB[kind]}dB,adelay={ms}|{ms}[s{k}]")
        mixes.append(f"[s{k}]")
    fl.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1:LRA=11[a]")
    final = OUT / f"style-test_{VOICE}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(pic), *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
         "-c:v", os.environ.get("VENC", "h264_videotoolbox"), "-b:v", "12M", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(final)])
    print("ready:", final)


if __name__ == "__main__":
    main()

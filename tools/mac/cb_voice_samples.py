"""Chatterbox samples for the dashboard Design tab: each channel's lines from tools/voice_samples.py LINES,
read through pipeline/narrate (normalise + lexicon + pacing, no QA), saved as <slug>.mp3."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, soundfile as sf
from pipeline.narrate import Narrator, level, silence, SR
LINES = json.loads(sys.argv[1])
out = Path(__file__).resolve().parent
n = None
for slug, lines in LINES.items():
    n = Narrator("am_adam", 1.0, slug, engine="chatterbox")
    if n._pipe is None and globals().get("_m"):
        n._pipe = _m
    parts = []
    for s in lines:
        parts += [level(n.take(s, 1.0), -20.0), silence(0.35)]
    _m = n._pipe
    wav = out / f"{slug}.wav"
    sf.write(str(wav), np.concatenate(parts), SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ar", "44100", "-b:a", "128k", str(out / f"{slug}.mp3")], check=True)
    print("done", slug, flush=True)

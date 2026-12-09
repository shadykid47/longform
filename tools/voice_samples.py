#!/usr/bin/env python3
"""Render the same 15-second line in several Kokoro voices -> samples/<voice>.wav. Pick one, set tts.kokoro_voice."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np, soundfile as sf
from kokoro import KPipeline

LINE = ("On Friday, November twentieth, 2026, the closing bell rang on Wall Street. "
        "Shares of NVIDIA settled at one hundred and twenty-five dollars. What was missing was one man.")
VOICES = sys.argv[1:] or ["am_michael", "am_adam", "am_onyx", "bm_george", "bm_lewis", "bm_daniel"]
out = Path(__file__).resolve().parent.parent / "samples"; out.mkdir(exist_ok=True)
pipes = {}
for v in VOICES:
    lang = v[0]
    pipes[lang] = pipes.get(lang) or KPipeline(lang_code=lang)
    try:
        audio = np.concatenate([a.numpy() if hasattr(a, "numpy") else np.asarray(a) for _, _, a in pipes[lang](LINE, voice=v, speed=0.95)])
    except Exception as e:
        print("skip", v, e); continue
    sf.write(out / f"{v}.wav", audio, 24000)
    print("wrote", out / f"{v}.wav")

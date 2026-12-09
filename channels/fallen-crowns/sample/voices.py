#!/usr/bin/env python3
"""Fallen Crowns voice auditions: render the sample narration in several Kokoro voices.

Usage: .venv/bin/python channels/fallen-crowns/sample/voices.py [speed] [voice ...]
Writes samples/fallen-crowns/voices/<voice>.wav (24 kHz mono). Pick one, then set tts.kokoro_voice in
channels/fallen-crowns/channel.yaml.
"""
import os
import sys
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parents[3]
TEXT = (Path(__file__).parent / "narration.txt").read_text().strip()
args = sys.argv[1:]
SPEED = float(args.pop(0)) if args and args[0].replace(".", "").isdigit() else 0.88
VOICES = args or ["bm_george", "bm_fable", "bm_lewis", "am_onyx", "am_michael", "bm_daniel"]
PAUSE = {"sentence": 0.28, "para": 0.75}  # seconds of silence: slower, more measured than Mark2Market

out = ROOT / "samples" / "fallen-crowns" / "voices"
out.mkdir(parents=True, exist_ok=True)
pipes = {}
for v in VOICES:
    lang = v[0]
    pipes[lang] = pipes.get(lang) or KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M", device="mps")
    chunks = []
    for para in [p.strip() for p in TEXT.split("\n\n") if p.strip()]:
        for _, _, a in pipes[lang](para, voice=v, speed=SPEED, split_pattern=r"(?<=[.!?])\s+"):
            chunks.append(a.numpy() if hasattr(a, "numpy") else np.asarray(a))
            chunks.append(np.zeros(int(24000 * PAUSE["sentence"]), dtype=np.float32))
        chunks.append(np.zeros(int(24000 * (PAUSE["para"] - PAUSE["sentence"])), dtype=np.float32))
    audio = np.concatenate(chunks)
    sf.write(out / f"{v}.wav", audio, 24000)
    print(f"wrote {out / (v + '.wav')}  {len(audio) / 24000:.1f}s")

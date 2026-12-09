"""A/B narration sample on the Mac: Chatterbox (MIT, local, MPS) against the current Kokoro voice.

Writes samples/tts-ab/<name>-chatterbox.wav and <name>-kokoro.wav plus timing, so speed and quality can be judged
before Chatterbox goes into pipeline/narrate.py.

Setup (separate venv: chatterbox-tts pins its own torch version, keep it out of .venv):
  python3.11 -m venv ~/.venvs/chatterbox && ~/.venvs/chatterbox/bin/pip install chatterbox-tts kokoro soundfile
Run:
  PYTORCH_ENABLE_MPS_FALLBACK=1 ~/.venvs/chatterbox/bin/python tools/tts_ab_sample.py [script.md] [--voice am_adam]
No script given: uses the built-in 30-second passage below. Chatterbox uses its own stock voice (no cloning).
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
TEXT = ("In the spring of 2023, a company most people had never heard of was worth more than Intel. "
        "Its chips sat inside almost every AI model on the planet. "
        "But the numbers hid a problem. "
        "By the third quarter, nearly half of its revenue came from just four customers. "
        "And every one of them was trying to build its own chip.")


def sentences(text: str) -> list[str]:
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split())) if s.strip()]


def chatterbox(ss: list[str], out: Path) -> float:
    import torch
    from chatterbox.tts import ChatterboxTTS
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    m = ChatterboxTTS.from_pretrained(device=dev)
    t0, parts = time.time(), []
    for s in ss:
        w = m.generate(s, exaggeration=0.4, cfg_weight=0.5)      # lower exaggeration = calmer documentary read
        parts += [w.squeeze(0).cpu().numpy(), np.zeros(int(m.sr * 0.3), np.float32)]
    sf.write(str(out), np.concatenate(parts), m.sr)
    return time.time() - t0


def kokoro(ss: list[str], out: Path, voice: str) -> float:
    from kokoro import KPipeline
    p = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
    t0, parts = time.time(), []
    for s in ss:
        for _, _, a in p(s, voice=voice, speed=0.95, split_pattern=None):
            parts.append(a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a))
        parts.append(np.zeros(int(24000 * 0.3), np.float32))
    sf.write(str(out), np.concatenate(parts), 24000)
    return time.time() - t0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("script", nargs="?"); ap.add_argument("--voice", default="am_adam")
    a = ap.parse_args()
    text = Path(a.script).read_text() if a.script else TEXT
    name = Path(a.script).stem if a.script else "sample"
    od = ROOT / "samples/tts-ab"; od.mkdir(parents=True, exist_ok=True)
    ss = sentences(text)
    for label, fn in (("kokoro", lambda o: kokoro(ss, o, a.voice)), ("chatterbox", lambda o: chatterbox(ss, o))):
        o = od / f"{name}-{label}.wav"
        secs = fn(o)
        dur = sf.info(str(o)).duration
        print(f"{label:10s} {dur:6.1f} s audio in {secs:6.1f} s  ({secs / dur:.2f}x real time)  -> {o}")

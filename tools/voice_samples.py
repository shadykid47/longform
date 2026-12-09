#!/usr/bin/env python3
"""Voice samples for the dashboard's Design tab: every Kokoro voice in pipeline/design.VOICES reads a few lines in each
channel's own register, at speed 1.0 with the channel's sentence pause. The page plays them at the chosen speed.

    .venv/bin/python tools/voice_samples.py              # missing samples only, every active channel
    .venv/bin/python tools/voice_samples.py --force      # render everything again
    .venv/bin/python tools/voice_samples.py mark2market am_adam bm_george   # one channel, some voices

Output: channels/_samples/voices/<slug>/<voice>.mp3 (served by the dashboard API, GET /api/voice). Light CPU work (about
2-5 s per clip); runs at nice 19 so it never slows a render. No network after the first Kokoro model download.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "channels" / "_samples" / "voices"

# a few sentences in each channel's register (from its own scripts); other channels get GENERIC
LINES = {
    "mark2market": ["On Friday, November twentieth, the closing bell rang on Wall Street.",
                    "Shares of NVIDIA settled at one hundred and twenty-five dollars.",
                    "Nothing was wrong with the product. What was missing was trust."],
    "fallen-crowns": ["In twelve-oh-six, on the banks of the Onon River, the clans of the steppe gathered.",
                      "They raised one man above all the others. His name was Temujin.",
                      "They called him Genghis Khan."],
}
GENERIC = ["This is how the story begins.",
           "A single decision, made in one afternoon, changed everything that followed.",
           "To understand why, we have to go back to the start."]


def render(pipes: dict, voice: str, lines: list[str], pause: float, out: Path) -> None:
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    lang = voice[0]
    if lang not in pipes:
        pipes[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M", device="cpu")
    gap = np.zeros(int(24000 * pause), dtype=np.float32)
    pieces = []
    for line in lines:
        for _, _, a in pipes[lang](line, voice=voice, speed=1.0):
            pieces.append((a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)).astype(np.float32))
        pieces.append(gap)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        sf.write(tmp.name, np.concatenate(pieces), 24000)
        part = out.with_suffix(".part.mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp.name, "-c:a", "libmp3lame", "-b:a", "96k", str(part)], check=True)
        os.replace(part, out)


def main(argv: list[str]) -> int:
    try:
        os.nice(19)
    except OSError:
        pass
    from pipeline import channels, design
    force = "--force" in argv
    args = [a for a in argv if not a.startswith("--")]
    slugs = [c.slug for c in channels.load_all() if c.active]
    if args and args[0] in slugs:
        slugs, voices = [args[0]], args[1:] or design.VOICES
    else:
        voices = args or design.VOICES
    pipes: dict = {}
    for slug in slugs:
        pause = float(design.voice_default(slug).get("pause", 0.2))
        for v in voices:
            out = OUT / slug / f"{v}.mp3"
            if out.exists() and not force:
                continue
            try:
                render(pipes, v, LINES.get(slug, GENERIC), pause, out)
                print("wrote", out.relative_to(ROOT))
            except Exception as e:  # one bad voice must not stop the rest
                print(f"skip {slug}/{v}: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

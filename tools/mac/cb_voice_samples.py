"""Chatterbox voice samples for the dashboard Design tab (run on the Mac, Apple GPU).

Chatterbox has one stock voice and clones any other from a short reference clip. Each Kokoro voice in
pipeline/design.VOICES reads a neutral ~12 s reference (voices/refs/<voice>.wav); Chatterbox then reads each channel's
sample lines (tools/voice_samples.LINES) in the stock voice and in every cloned voice.

  ~/.venvs/chatterbox/bin/python tools/mac/cb_voice_samples.py <lines.json> <voices.json> [--force]
Writes, under the work dir (~/longform-mac):
  voices/refs/<voice>.wav                    reference clips (also used by narration: the Mac worker reads them here)
  samples/voices/<slug>/chatterbox.mp3       stock voice
  samples/voices/<slug>/cb_<voice>.mp3       cloned voice
tools/mac/setup.sh / the caller rsyncs samples/voices/ to the server's channels/_samples/voices/.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from pipeline.narrate import Narrator, level, silence, SR  # noqa: E402

REF_TEXT = ("Every story has a turning point. Sometimes it arrives quietly, in a single meeting or a single number, "
            "and only later do we understand how much changed that day.")
REFS = ROOT / "voices" / "refs"
OUT = ROOT / "samples" / "voices"


def ref_clip(voice: str, force: bool) -> Path:
    p = REFS / f"{voice}.wav"
    if p.exists() and not force:
        return p
    from kokoro import KPipeline
    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
    parts = [a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
             for _, _, a in pipe(REF_TEXT, voice=voice, speed=1.0, split_pattern=None)]
    p.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(p), np.concatenate(parts), 24000)
    return p


def main():
    lines, voices = json.loads(sys.argv[1]), json.loads(sys.argv[2])
    force = "--force" in sys.argv
    refs = {v: ref_clip(v, force) for v in voices}
    print(f"refs ready: {len(refs)}", flush=True)
    model = None
    for slug, ls in lines.items():
        for name, ref in [("chatterbox", None)] + [(f"cb_{v}", refs[v]) for v in voices]:
            mp3 = OUT / slug / f"{name}.mp3"
            if mp3.exists() and not force:
                continue
            n = Narrator("am_adam", 1.0, slug, engine="chatterbox", cb_ref=str(ref) if ref else None)
            n._pipe = model
            parts = []
            for s in ls:
                parts += [level(n.take(s, 1.0), -20.0), silence(0.35)]
            model = n._pipe
            mp3.parent.mkdir(parents=True, exist_ok=True)
            wav = mp3.with_suffix(".wav")
            sf.write(str(wav), np.concatenate(parts), SR)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-ar", "44100", "-b:a", "128k", str(mp3)], check=True)
            wav.unlink()
            print("done", slug, name, flush=True)


if __name__ == "__main__":
    main()

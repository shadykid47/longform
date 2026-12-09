"""Stage: tts -> audio/chNN.wav per chapter (chunked, resumable)."""
import os, re
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")   # Kokoro ops missing on MPS fall back to CPU
import requests
from pipeline.core import CONFIG, Video, sh

MAX_CHARS = 3500  # OpenAI TTS limit is 4096 per request


def _chunks(text: str):
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    buf = ""
    for s in sentences:
        if len(buf) + len(s) > MAX_CHARS and buf:
            yield buf.strip(); buf = ""
        buf += s + " "
    if buf.strip():
        yield buf.strip()


_kokoro_pipe = None


def _kokoro(text: str, out_path):
    """Free local TTS (Kokoro-82M). First run downloads the model (~330 MB)."""
    global _kokoro_pipe
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    t = CONFIG["tts"]
    if _kokoro_pipe is None:
        import torch
        dev = t.get("kokoro_device", "auto")
        if dev == "auto":
            dev = "mps" if torch.backends.mps.is_available() else "cpu"
        _kokoro_pipe = KPipeline(lang_code=t.get("kokoro_lang", "a"), device=dev)
    pause = np.zeros(int(24000 * t.get("kokoro_pause", 0.18)), dtype=np.float32)
    pieces = []
    for _, _, audio in _kokoro_pipe(text, voice=t["kokoro_voice"], speed=t.get("kokoro_speed", 1.0),
                                    split_pattern=r"\n+"):
        a = audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
        pieces += [a.astype(np.float32), pause]
    sf.write(str(out_path), np.concatenate(pieces), 24000)


def _speak(text: str, out_path):
    t = CONFIG["tts"]
    if t["provider"] == "kokoro":
        _kokoro(text, out_path)
    elif t["provider"] == "openai":
        from openai import OpenAI
        with OpenAI().audio.speech.with_streaming_response.create(
                model=t["openai_model"], voice=t["openai_voice"], input=text,
                response_format="wav") as r:
            r.stream_to_file(out_path)
    elif t["provider"] == "elevenlabs":
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{t['elevenlabs_voice_id']}",
                          headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
                          params={"output_format": "pcm_44100"},
                          json={"text": text, "model_id": "eleven_multilingual_v2"}, timeout=300)
        r.raise_for_status()
        raw = out_path.with_suffix(".pcm"); raw.write_bytes(r.content)
        sh(["ffmpeg", "-y", "-f", "s16le", "-ar", "44100", "-ac", "1", "-i", str(raw), str(out_path)])
        raw.unlink()
    else:
        raise ValueError(f"unknown tts provider {t['provider']}")


def tts(v: Video):
    for f in sorted(v.path("script").glob("ch*.md")):
        out = v.path("audio", f.stem + ".wav")
        if out.exists():
            continue
        parts = []
        for i, chunk in enumerate(_chunks(f.read_text())):
            p = v.path("audio", "parts", f"{f.stem}_{i:02d}.wav")
            if not p.exists():
                _speak(chunk, p)
            parts.append(p)
        lst = v.path("audio", "parts", f"{f.stem}.txt")
        lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
        sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
            "-ar", "48000", "-ac", "1", str(out)])
        v.log(f"tts {f.stem} done")

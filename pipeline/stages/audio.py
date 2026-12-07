"""Stage: tts -> audio/chNN.wav per chapter (chunked, resumable)."""
import os, re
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


def _speak(text: str, out_path):
    t = CONFIG["tts"]
    if t["provider"] == "openai":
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

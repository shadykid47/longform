"""Stage: align -> words/chNN.json, a timestamp for every spoken word (faster-whisper, local, free).

Scenes and captions are timed from these, so each visual lands on the word it belongs to.
"""
import subprocess
import numpy as np
from pipeline.core import CONFIG, Video

_model = None


def align(v: Video):
    global _model
    for wav in sorted(v.path("audio").glob("ch*.wav")):
        out = v.path("words", wav.stem + ".json")
        if out.exists():
            continue
        from faster_whisper import WhisperModel
        a = CONFIG.get("align", {})
        _model = _model or WhisperModel(a.get("model", "small.en"), device="cpu",
                                        compute_type=a.get("compute_type", "int8"))
        # decode with ffmpeg (16 kHz mono float) instead of PyAV: avoids PyAV/faster-whisper version clashes
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        audio = np.frombuffer(pcm, dtype=np.float32)
        segments, _ = _model.transcribe(audio, language="en", word_timestamps=True, vad_filter=False)
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
                 for seg in segments for w in (seg.words or [])]
        v.write_json(f"words/{wav.stem}.json", words)
        v.log(f"align {wav.stem}: {len(words)} words")

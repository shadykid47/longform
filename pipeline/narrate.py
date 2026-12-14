"""Narration engine: script text -> one paced, checked voice track per chapter (Kokoro or Chatterbox, local, free).

Engines: "kokoro" (fast, runs anywhere) and "chatterbox" (much better read, ~7x real time on the Mac's GPU; queued to
the Mac by pipeline/macnarr.py). Chatterbox has no speed control and no IPA input: a retake is a fresh sample with a
little more expression variance, and lexicon entries use their "say" spelling.

What it does, per chapter:
  1. normalise   money, quarters and fiscal years into words ("$45B" -> "45 billion dollars", "Q3" -> "the third quarter")
  2. lexicon     assets/lexicon.yaml (+ channels/<slug>/brand/lexicon.yaml): names said the right way
  3. one take per sentence, so a bad sentence is redone alone and pauses are ours, not the model's
  4. pacing      pauses by punctuation and paragraph; a beat before a short punchline sentence, read a little slower
  5. QA          every take is transcribed (faster-whisper) and compared with the script; a take that drifts
                 (word error rate over `retake_wer`) is redone at other speeds and the closest take is kept
  6. level       each sentence is levelled to the same loudness (within +-4 dB, so delivery still varies)
Writes <out>.wav (48 kHz mono), <out>.sentences.json (start/end of every sentence, for direction) and appends
problems to <report> (narration-qa.md) so new names can go into the lexicon.

  python -m pipeline.narrate <script.md> <out.wav> [--voice am_adam] [--speed 0.95] [--slug mark2market]
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SR = 24000

DEFAULTS = {
    "pause_sentence": 0.30,      # after . ! ;
    "pause_question": 0.55,      # after ?  (lets a question land)
    "pause_colon": 0.30,
    "pause_paragraph": 0.62,     # after the last sentence of a paragraph
    "beat_before_punch": 0.30,   # extra silence before a short sentence (<= punch_words)
    "punch_words": 6,
    "punch_speed": 0.94,         # short punchline sentences read slower (x base speed)
    "retake_wer": 0.12,
    "retake_speeds": [0.97, 1.04, 0.92],
    "qa_model": "small.en",
    "level_db": -20.0,
    "cb_exaggeration": 0.4,      # chatterbox: lower = calmer documentary read
    "cb_cfg_weight": 0.5,
    "cb_retakes": 2,             # chatterbox retakes per sentence (each costs ~7x its length)
    "cb_ref": None,              # chatterbox: reference wav to clone the voice from (None = stock voice)
}

ORD = {1: "first", 2: "second", 3: "third", 4: "fourth"}
UNIT = {"K": "thousand", "k": "thousand", "M": "million", "m": "million", "B": "billion", "bn": "billion",
        "T": "trillion", "tn": "trillion"}


# ---------- text ----------

def lexicon(slug: str | None = None) -> dict:
    import yaml
    out = {}
    for p in [ROOT / "assets/lexicon.yaml"] + ([ROOT / "channels" / slug / "brand/lexicon.yaml"] if slug else []):
        if p.exists():
            y = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            out.update(y.get("words") or {})
            out.update({a: {"say": a, "acronym": True} for a in y.get("acronyms") or [] if a not in out})
    return out


TITLES = {"Mr": "Mister", "Mrs": "Missus", "Dr": "Doctor", "Prof": "Professor", "Gen": "General", "Col": "Colonel",
          "Capt": "Captain", "Lt": "Lieutenant", "Sgt": "Sergeant", "Gov": "Governor", "Sen": "Senator", "Rev": "Reverend",
          "Jr": "Junior", "Sr": "Senior"}
MONTHS = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "Jun": "June", "Jul": "July",
          "Aug": "August", "Sep": "September", "Sept": "September", "Oct": "October", "Nov": "November", "Dec": "December"}
PHRASES = {"vs.": "versus", "etc.": "et cetera", "e.g.": "for example", "i.e.": "that is", "approx.": "approximately"}
UNITS = {"GW": "gigawatts", "MW": "megawatts", "kW": "kilowatts", "TWh": "terawatt hours", "GWh": "gigawatt hours",
         "MWh": "megawatt hours", "km": "kilometres", "kg": "kilograms", "mph": "miles per hour", "bps": "basis points",
         "bp": "basis points", "nm": "nanometres", "GB": "gigabytes", "TB": "terabytes", "PB": "petabytes"}
CURRENCY = {"$": "dollars", "£": "pounds", "€": "euros"}
BIG = "thousand|million|billion|trillion"


def normalise(text: str) -> str:
    """Script text -> what the voice should read: abbreviations, units, multipliers and money written out, so Kokoro
    never has to guess ("Dec." -> "December", "3x" -> "3 times", "5 GW" -> "5 gigawatts", "$1.2 trillion" -> "1.2 trillion dollars")."""
    t = text
    for k, v in PHRASES.items():
        t = re.sub(rf"(?<![\w.]){re.escape(k)}", v, t)
    t = re.sub(rf"\b({'|'.join(TITLES)})\.(?=\s)", lambda m: TITLES[m.group(1)], t)
    t = re.sub(rf"\b({'|'.join(MONTHS)})\.", lambda m: MONTHS[m.group(1)], t)
    t = re.sub(r"\b(\d+(?:\.\d+)?)[x×](?![\w])", r"\1 times", t)
    t = re.sub(rf"(\d)\s?({'|'.join(sorted(UNITS, key=len, reverse=True))})\b", lambda m: f"{m.group(1)} {UNITS[m.group(2)]}", t)
    t = re.sub(r"([$£€])(\d+(?:\.\d+)?)\s*(K|k|M|m|B|bn|T|tn)\b",
               lambda m: f"{m.group(2)} {UNIT[m.group(3)]} {CURRENCY[m.group(1)]}", t)
    t = re.sub(rf"([$£€])(\d[\d,]*(?:\.\d+)?)(\s+(?:{BIG}))?\b",
               lambda m: f"{m.group(2)}{m.group(3) or ''} {CURRENCY[m.group(1)]}", t)
    t = re.sub(r"\bQ([1-4])\s+(\d{4})\b", lambda m: f"the {ORD[int(m.group(1))]} quarter of {m.group(2)}", t)
    t = re.sub(r"\bQ([1-4])\b", lambda m: f"the {ORD[int(m.group(1))]} quarter", t)
    t = re.sub(r"\bFY\s?(\d{4})\b", r"fiscal \1", t)
    t = re.sub(r"\bH([12])\s+(\d{4})\b", lambda m: f"the {'first' if m.group(1) == '1' else 'second'} half of {m.group(2)}", t)
    t = re.sub(r"\bbetween (\S*\d)\s*[-–]\s*(\d)", r"between \1 and \2", t)
    t = re.sub(r"(\d)\s*[-–]\s*(\d)", r"\1 to \2", t)            # 2025–2030 -> 2025 to 2030
    t = t.replace("&", " and ").replace("—", ", ").replace("–", ", ")
    return re.sub(r"\s+", " ", t).strip()


def apply_lexicon(text: str, lex: dict, ipa: bool = True) -> str:
    for w in sorted(lex, key=len, reverse=True):
        e = lex[w]
        rep = f"[{w}](/{e['ipa']}/)" if e.get("ipa") and ipa else e.get("say", w)
        text = re.sub(rf"(?<![\w\[]){re.escape(w)}(?![\w\]])", rep, text)
    return text


def risky_words(text: str, lex: dict) -> list[str]:
    """Words the voice may say wrong: all-caps or mixed-case names not in the lexicon."""
    common = {"AI", "US", "UK", "EU", "CEO", "CFO", "IPO", "GPU", "GPUs", "MIT", "TV", "OK", "I"}
    out = []
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    for w in re.findall(r"\b[A-Za-z][A-Za-z.'’]*[A-Za-z]\b", text):
        core = re.sub(r"['’]s$", "", w)
        if core in lex or w in lex or core in common:
            continue
        if re.fullmatch(r"[A-Z]{3,}", core) or re.search(r"[a-z][A-Z]", core):
            out.append(core)
    return sorted(set(out))


ABBREV = ("Mr Mrs Ms Dr Prof St Jr Sr Gen Col Capt Lt Sgt Gov Sen Rep Rev Inc Corp Co Ltd Bros vs etc approx "
          "Jan Feb Mar Apr Jun Jul Aug Sep Sept Oct Nov Dec Mt Ft").split()
_DOT = "\u2024"   # one-dot leader: stands in for a non-final full stop while splitting


def _protect(p: str) -> str:
    p = re.sub(r"\b((?:[A-Za-z]\.){2,})", lambda m: m.group(1).replace(".", _DOT), p)     # U.S. e.g. i.e.
    p = re.sub(rf"\b({'|'.join(ABBREV)})\.", rf"\1{_DOT}", p)                             # Mr. Dec. Inc.
    return re.sub(r"\b([A-Z])\.(?=\s+[A-Z])", rf"\1{_DOT}", p)                             # J. P. Morgan


def sentences(text: str) -> list[dict]:
    out = []
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not p.strip().startswith("#")]
    for pi, p in enumerate(paras):
        ss = [s.strip().replace(_DOT, ".")
              for s in re.split(r"(?<=[.!?])\s+(?=[\"“A-Z0-9$])", _protect(p.replace("\n", " "))) if s.strip()]
        for si, s in enumerate(ss):
            out.append({"text": s, "para": pi, "last_in_para": si == len(ss) - 1})
    return out


# ---------- QA ----------

ORDINALS = {w: str(i) for i, w in enumerate("zeroth first second third fourth fifth sixth seventh eighth ninth tenth "
             "eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth".split())}
ORDINALS.update({"twentieth": "20", "thirtieth": "30"})


def _words(s: str) -> list[str]:
    """Script or transcript -> comparable words: digits spelled out, ordinals as cardinals ("third", "3rd" -> "three"),
    thousands separators dropped, so "9,000" and "nine thousand" match."""
    from num2words import num2words
    s = re.sub(rf"([$£€])(\d[\d,]*(?:\.\d+)?)(\s+(?:{BIG}))?",
               lambda m: f" {m.group(2)}{m.group(3) or ''} {CURRENCY[m.group(1)]} ", s.replace("×", "x"))
    s = s.lower().replace("%", " percent").replace("$", " dollars ")
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    s = re.sub(r"(\d+)(?:st|nd|rd|th)\b", r"\1", s)
    s = re.sub(r"\b(" + "|".join(ORDINALS) + r")\b", lambda m: ORDINALS[m.group(1)], s)
    def say(m):
        g = m.group(1)
        if "." in g:
            return " " + num2words(float(g)) + " "
        n = int(g)
        return " " + num2words(n, to="year" if 1100 <= n <= 2099 and len(g) == 4 else "cardinal") + " "
    s = re.sub(r"(\d+(?:\.\d+)?)", say, s)
    s = re.sub(r"[^a-z' ]+", " ", s.replace("-", " "))
    return [w for w in s.split() if w not in ("and", "a", "the", "of")]


def wer(ref: str, hyp: str, skip: set | None = None) -> tuple[float, list[str]]:
    """Word error rate of what ASR heard against the script. Words in `skip` (lexicon names, which ASR spells its own
    way even when they are said right) don't count when they are the only thing replaced."""
    r, h = _words(normalise(ref)), _words(normalise(hyp))   # both sides expanded: ASR writes "Dec.", "5 GW", "$4.2 billion"
    if not r:
        return 0.0, []
    sm = difflib.SequenceMatcher(a=r, b=h, autojunk=False)
    errs, missed = 0, []
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "replace" and skip and all(w in skip for w in r[a0:a1]):
            continue
        if op != "equal":
            errs += max(a1 - a0, b1 - b0)
            missed += r[a0:a1]
    return errs / len(r), missed


# ---------- audio ----------

class Narrator:
    def __init__(self, voice: str, speed: float = 0.95, slug: str | None = None, engine: str = "kokoro",
                 progress=None, **opts):
        self.voice, self.speed, self.slug, self.engine = voice, speed, slug, engine
        self.progress = progress          # progress(done_sentences, total_sentences), e.g. for the Mac worker
        self.o = {**DEFAULTS, **{k: v for k, v in opts.items() if v is not None}}
        self.lex = lexicon(slug)
        self.skip = {w for k in self.lex for w in _words(k)}
        self._pipe = self._asr = None

    def pipe(self):
        if self._pipe is None:
            import torch
            from kokoro import KPipeline
            dev = "mps" if torch.backends.mps.is_available() else "cpu"
            self._pipe = KPipeline(lang_code=self.voice[0], repo_id="hexgrad/Kokoro-82M", device=dev)
        return self._pipe

    def asr(self):
        if self._asr is None:
            from faster_whisper import WhisperModel
            self._asr = WhisperModel(self.o["qa_model"], device="cpu", compute_type="int8")
        return self._asr

    def cb(self):
        if self._pipe is None:
            import torch
            from chatterbox.tts import ChatterboxTTS
            dev = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
            self._pipe = ChatterboxTTS.from_pretrained(device=dev)
        m = self._pipe
        if not hasattr(m, "_stock_conds"):
            m._stock_conds, m._cur_ref = m.conds, None     # one model may serve several voices (samples)
        ref = self.o.get("cb_ref")
        if ref != m._cur_ref:
            if ref:
                m.prepare_conditionals(ref, exaggeration=self.o["cb_exaggeration"])
            else:
                m.conds = m._stock_conds
            m._cur_ref = ref
        return m

    def take(self, text: str, speed: float, k: int = 0) -> np.ndarray:
        if self.engine == "chatterbox":
            m = self.cb()
            ex = self.o["cb_exaggeration"] + 0.05 * k          # a retake: same voice, slightly different delivery
            a = m.generate(apply_lexicon(normalise(text), self.lex, ipa=False), exaggeration=ex,
                           cfg_weight=self.o["cb_cfg_weight"]).squeeze(0).cpu().numpy().astype(np.float32)
            if m.sr != SR:
                a = np.interp(np.arange(0, len(a), m.sr / SR), np.arange(len(a)), a).astype(np.float32)
            return trim(a) if len(a) else np.zeros(1, np.float32)
        parts = []
        for _, _, a in self.pipe()(apply_lexicon(normalise(text), self.lex), voice=self.voice, speed=speed,
                                   split_pattern=None):
            a = a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
            parts.append(a.astype(np.float32))
        return trim(np.concatenate(parts)) if parts else np.zeros(1, np.float32)

    def names(self, text: str) -> list[str]:
        """Proper nouns in a sentence (lexicon words, capitalised words past the first, acronyms): spelling hints for
        the speech recogniser, so a name said right ("Huang") isn't heard as a common word ("Wang") and retaken."""
        words = re.findall(r"[A-Za-zÀ-ÿ][\w'’.-]*[\w]|[A-Z]", text)
        out = [w for w in self.lex if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text)]
        for i, w in enumerate(words):
            core = re.sub(r"['’]s$", "", w)
            if (i > 0 and core[:1].isupper()) or re.fullmatch(r"[A-Z]{2,}", core):
                out.append(core)
        return list(dict.fromkeys(out))[:12]

    def hear(self, a: np.ndarray, hints: list[str] | None = None) -> str:
        a16 = np.interp(np.arange(0, len(a), SR / 16000), np.arange(len(a)), a).astype(np.float32)
        segs, _ = self.asr().transcribe(a16, language="en", beam_size=1, vad_filter=False,
                                        condition_on_previous_text=False,
                                        initial_prompt=("Names: " + ", ".join(hints) + ".") if hints else None)
        return " ".join(s.text.strip() for s in segs)

    def sentence(self, s: dict, punch: bool) -> dict:
        base = self.speed * (self.o["punch_speed"] if punch else 1.0)
        best, hints = None, self.names(s["text"])
        speeds = [1.0] + list(self.o["retake_speeds"])
        if self.engine == "chatterbox":
            speeds = [1.0] * (1 + int(self.o["cb_retakes"]))
        for k, sp in enumerate(speeds):
            a = self.take(s["text"], base * sp, k)
            heard = self.hear(a, hints)
            e, missed = wer(normalise(s["text"]), heard, self.skip)   # compare with what the voice was asked to say
            cand = {"audio": a, "wer": e, "heard": heard, "missed": missed, "takes": k + 1}
            if best is None or e < best["wer"]:
                best = cand
            if e <= self.o["retake_wer"]:
                break
        best["takes"] = k + 1
        return best

    def chapter(self, text: str, out: Path, report: Path | None = None, log=print) -> dict:
        ss = sentences(text)
        pieces, rows, t = [], [], 0.0
        for i, s in enumerate(ss):
            n = len(s["text"].split())
            punch = n <= self.o["punch_words"] and i > 0
            if punch:
                pieces.append(silence(self.o["beat_before_punch"])); t += self.o["beat_before_punch"]
            r = self.sentence(s, punch)
            a = level(r["audio"], self.o["level_db"])
            end = s["text"].rstrip("\"”’)")[-1:]
            gap = (self.o["pause_paragraph"] if s["last_in_para"] else
                   self.o["pause_question"] if end == "?" else
                   self.o["pause_colon"] if end == ":" else self.o["pause_sentence"])
            rows.append({"i": i, "text": s["text"], "para": s["para"], "start": round(t, 3),
                         "end": round(t + len(a) / SR, 3), "wer": round(r["wer"], 3), "takes": r["takes"],
                         "heard": r["heard"], "missed": r["missed"], "punch": punch})
            pieces += [a, silence(gap)]
            t += len(a) / SR + gap
            if self.progress:
                self.progress(i + 1, len(ss))
            if r["wer"] > self.o["retake_wer"]:
                log(f"  narrate: sentence {i} WER {r['wer']:.2f} after {r['takes']} takes: {s['text'][:70]}")
        audio = np.concatenate(pieces)
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".24k.wav")
        import soundfile as sf
        sf.write(str(tmp), audio, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-ar", "48000", "-ac", "1", str(out)], check=True)
        tmp.unlink()
        out.with_suffix(".sentences.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
        bad = [r for r in rows if r["wer"] > self.o["retake_wer"]]
        risky = risky_words(text, self.lex)
        summary = {"sentences": len(rows), "secs": round(t, 1), "retaken": sum(r["takes"] > 1 for r in rows),
                   "flagged": len(bad), "mean_wer": round(float(np.mean([r["wer"] for r in rows])), 3) if rows else 0,
                   "risky": risky}
        if report:
            L = [f"## {out.stem}", "",
                 f"{summary['sentences']} sentences, {summary['secs'] / 60:.1f} min, mean WER {summary['mean_wer']}, "
                 f"{summary['retaken']} retaken, {summary['flagged']} still off after retakes.", ""]
            if risky:
                L.append("Names not in the lexicon (listen, then add to assets/lexicon.yaml): " + ", ".join(risky))
            for r in bad:
                L.append(f"- {r['start']:.1f} s WER {r['wer']:.2f}: \"{r['text']}\" heard as \"{r['heard']}\"")
            with open(report, "a", encoding="utf-8") as f:
                f.write("\n".join(L) + "\n\n")
        return summary


def trim(a: np.ndarray, thr: float = 0.004, pad: float = 0.03) -> np.ndarray:
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    p = int(pad * SR)
    a = a[max(idx[0] - p, 0): idx[-1] + p].copy()
    f = min(int(0.008 * SR), len(a) // 2)          # 8 ms fade in/out: no click at the cut
    if f:
        ramp = np.linspace(0, 1, f, dtype=np.float32)
        a[:f] *= ramp; a[-f:] *= ramp[::-1]
    return a


def level(a: np.ndarray, target_db: float) -> np.ndarray:
    rms = float(np.sqrt(np.mean(a ** 2))) or 1e-9
    g = 10 ** (np.clip(target_db - 20 * np.log10(rms), -4, 4) / 20)
    return np.clip(a * g, -0.98, 0.98).astype(np.float32)


def silence(secs: float) -> np.ndarray:
    return np.zeros(int(SR * secs), np.float32)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--voice", default="am_adam"); ap.add_argument("--speed", type=float, default=0.95)
    ap.add_argument("--slug"); ap.add_argument("--report")
    ap.add_argument("--engine", default="kokoro", choices=["kokoro", "chatterbox"])
    ap.add_argument("--opts", default="{}", help="JSON of Narrator options (pauses, retake_wer, cb_*)")
    ap.add_argument("--progress", help="write {done, total} JSON here after every sentence")
    a = ap.parse_args()

    def prog(done, total):
        if a.progress:
            Path(a.progress).write_text(json.dumps({"done": done, "total": total}), encoding="utf-8")
    n = Narrator(a.voice, a.speed, a.slug, engine=a.engine, progress=prog, **json.loads(a.opts))
    print(json.dumps(n.chapter(Path(a.script).read_text(encoding="utf-8"), Path(a.out), Path(a.report) if a.report else None)))

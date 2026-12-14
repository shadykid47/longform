#!/usr/bin/env python3
"""Built Inside look pilot: the escapement Short, a vertical 1080x1920 film of the pilot page (pilot/film, mode=short).
Modelled on channels/fallen-crowns/short_build.py (--check, --stills, render), for a channel that is still behind the
launch gate: nothing here registers, uploads, posts or approves anything.

  .venv/bin/python channels/_upcoming/built-inside/short_build.py <short folder> [--voice V ...] [--look blueprint|teardown]
                                                                  [--check] [--stills] [--queue] [--force]

Input folder (the pilot uses channels/_network/videos/bi-pilot/short/, which the render queue pushes to and pulls from
its workers):
  narration.txt           one spoken line per text line; its sentences must be the page's SHORT_SENTENCES
                          (pilot/film/src/timeline.js), which the picture is keyed to
  voices/<voice>.wav      Chatterbox narration from the narration queue (pipeline/macnarr.py), with <voice>.sentences.json
Steps (each is skipped when its output exists; delete the file to redo it):
  narration  missing voices are queued for Chatterbox in one narrate:mac job at the lowest level (3), pinned to
             meta.only = $BI_NARRATION_ON (default "mac"; the pilot's voices ran on the RunPod pod with
             BI_NARRATION_ON=runpod because the Mac was offline, as the operator allowed); the command then stops with
             exit 3. Never Kokoro.
  cues.json  one cue sheet for every voice: each sentence gets the longest voice's length plus a fixed gap, so a single
             picture serves all voices. When the narration would end after 38.6 s, every voice is sped up by the same
             factor (atempo, at most 1.12); the first sentence alone may be read up to 1.2 times faster so that the hook
             ends by 2 s.
  audio/<voice>.wav  the narration placed on the cues, a tick on each lock of the escapement (a low hit on the two
             slow-motion locks), then a gentle compressor, the measured gain and a peak limiter: -14 LUFS, true peak
             below -1.5 dB. No music: no track in assets/music is cleared for built-inside
             (tools/music.py find built-inside --mood curious, 12 Dec 2026).
  --check    the Shorts lint against bible/rules.yaml shorts (+ the pilot brief): 80-110 words, 30-40 s, the hook ends by
             2 s, the re-hook lands at 40-60 %, a picture change at least every 3 s, the last frame loops to the first
  --stills   a frame every 2 s -> stills-<look>/ and sheet-<look>.jpg
  default    picture-<look>.mp4 (Lemo-Opuscar video.mjs, 30 fps) and short-<look>-<voice>.mp4 for each voice
  --queue    submit this same command (without --queue) to the render queue, pinned to the GCP worker ($BI_RENDER_ON,
             default lf-render-1). Stills and renders need a browser, so they refuse to run outside a render job.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent                    # channels/_upcoming/built-inside
ROOT = HERE.parents[2]
FILM = HERE / "pilot" / "film"
LIB = Path(os.environ.get("LEMO_LIB", "/root/lemo-opuscar"))
sys.path.insert(0, str(ROOT))
SLUG = "_upcoming/built-inside"                           # the narrator reads channels/<slug>/brand/lexicon.yaml if present
VOICES = ["am_michael", "bf_emma", "af_heart"]            # candidates; Fallen Crowns uses bm_daniel, Mark2Market the stock voice
VW, VH, FPS = 1080, 1920, 30
MAX_S, LEAD, HOOK_S = 38.6, 0.06, 1.98             # narration end at most (the Short adds a 0.5 s tail), lead-in, hook end
NARR_OPTS = {"pause_sentence": 0.12, "pause_question": 0.35, "pause_paragraph": 0.3, "pause_colon": 0.2,
             "punch_words": 2, "beat_before_punch": 0.15, "cb_exaggeration": 0.5}
SFX = {"tick": ROOT / "assets/sfx/tick/tick_1.wav", "hit": ROOT / "assets/sfx/hit/low_hit_1.wav"}   # earshot, free for any use
WORKER_ENV = {"WORKERS": "6", "LEMO_ANGLE": "swiftshader", "PATH": "/opt/ffmpeg7:/root/.local/bin:/usr/local/bin:/usr/bin:/bin"}
SR = 48000


def run(cmd, **kw):
    cmd = [str(c) for c in cmd]
    print("+", " ".join(cmd)[:240], flush=True)
    return subprocess.run(cmd, check=True, **kw)


def node_json(args: list[str]) -> dict | list:
    out = subprocess.run(["node", *args], cwd=FILM, capture_output=True, text=True, check=True).stdout
    return json.loads(out.strip().splitlines()[-1])


def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(ROOT))


def job_of(sd: Path) -> tuple[str, str]:
    """(channel, video) of a folder under channels/<channel>/videos/<video>/: the render queue syncs that folder"""
    m = re.match(r"channels/([^/]+)/videos/([^/]+)", rel(sd))
    if not m:
        sys.exit(f"{sd} is not inside channels/<channel>/videos/<video>/ (the render queue could not sync it)")
    return m.group(1), m.group(2)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "'")).strip()


def script(sd: Path) -> tuple[list[str], list[str], list[int]]:
    """narration.txt -> (spoken lines, sentences, line index of each sentence), checked against the page's sentences"""
    from pipeline import narrate
    lines = [l.strip() for l in (sd / "narration.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    sent, owner = [], []
    for k, l in enumerate(lines):
        for s in narrate.sentences(l):
            sent.append(s["text"]); owner.append(k)
    page = node_json(["-e", "import('./src/timeline.js').then(T => console.log(JSON.stringify(T.SHORT_SENTENCES)))"])
    if [norm(s) for s in sent] != [norm(s) for s in page]:
        sys.exit("narration.txt does not match SHORT_SENTENCES in pilot/film/src/timeline.js: the picture is keyed to those "
                 f"sentences. narration: {sent}\npage: {page}")
    return lines, sent, owner


def narration(sd: Path, voices: list[str]):
    vd = sd / "voices"
    missing = [v for v in voices if not ((vd / f"{v}.wav").exists() and (vd / f"{v}.sentences.json").exists())]
    if not missing:
        return
    from pipeline import macnarr, renderq as rq
    channel, video = job_of(sd)
    outs = {rel(vd / f"{v}.wav") for v in missing}
    for j in rq.load()["jobs"]:
        if j["kind"] == macnarr.KIND and j["status"] in ("queued", "running") and outs & {i["out"] for i in (j.get("meta") or {}).get("items", [])}:
            print(f"narration already queued ({j['id']}, {j['status']}); run this again when the voices are back.")
            sys.exit(3)
    items = [{"script": rel(sd / "narration.txt"), "out": rel(vd / f"{v}.wav"), "report": rel(vd / "narration-qa.md"),
              "voice": v, "speed": 1.0, "slug": SLUG, "opts": NARR_OPTS, "cb_voice": v} for v in missing]
    meta = {"items": items, "then": [], "then_title": "", "then_remote_ok": False, "via": "macnarr", "quiet": True}
    if os.environ.get("BI_NARRATION_ON", "mac"):
        meta["only"] = os.environ.get("BI_NARRATION_ON", "mac")
    jid = rq.submit(channel=channel, video=video, kind=macnarr.KIND, level=3, argv=[], meta=meta,   # lowest: production narration first
                    title=f"Built Inside pilot Short: Chatterbox narration, {len(missing)} voice(s)")
    print(f"narration queued for Chatterbox ({jid}, voices {', '.join(missing)}); run this again when the voices are back.")
    sys.exit(3)


def load_mono(path: Path):
    import numpy as np
    import soundfile as sf
    a, sr = sf.read(str(path), dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    if sr != SR:
        a = np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a).astype(np.float32)
    return a


def spans(sd: Path, v: str, n: int) -> list[tuple[float, float]]:
    """each sentence's audio (start, end) in the voice's wav, from .sentences.json, trimmed to the speech"""
    import numpy as np
    rows = json.loads((sd / "voices" / f"{v}.sentences.json").read_text(encoding="utf-8"))
    if len(rows) != n:
        sys.exit(f"{v}: {len(rows)} sentences in the narration, {n} in the script")
    a = load_mono(sd / "voices" / f"{v}.wav")
    out = []
    for r in rows:
        i0, i1 = int(r["start"] * SR), min(len(a), int(r["end"] * SR))
        on = np.nonzero(np.abs(a[i0:i1]) > 0.004)[0]
        if len(on):
            i0, i1 = i0 + max(0, on[0] - int(0.02 * SR)), i0 + min(i1 - i0, on[-1] + int(0.04 * SR))
        out.append((round(i0 / SR, 4), round(i1 / SR, 4)))
    return out


def cue_sheet(sd: Path, voices: list[str], sent: list[str], owner: list[int]) -> dict:
    f = sd / "cues.json"
    if f.exists():
        doc = json.loads(f.read_text())
        if sorted(doc["voices"]) == sorted(voices):
            return doc
        print(f"cues.json was made for {sorted(doc['voices'])}; making it again for {sorted(voices)}")
    n = len(sent)
    sp = {v: spans(sd, v, n) for v in voices}
    dur = [max(sp[v][i][1] - sp[v][i][0] for v in voices) for i in range(n)]

    def gap(i):
        if owner[i] == owner[i + 1]:
            return 0.10                       # two sentences of one spoken line
        if sent[i].rstrip().endswith("?"):
            return 0.35                       # let the question land
        if i + 1 == n - 1:
            return 0.30                       # a beat before the last word
        return 0.16
    gaps = [gap(i) for i in range(n - 1)]
    speech = sum(dur)
    tempo = 1.0
    if LEAD + speech + sum(gaps) > MAX_S:
        tempo = min(1.12, speech / (MAX_S - LEAD - sum(gaps)))
    slots = [d / tempo for d in dur]
    slots[0] = min(slots[0], HOOK_S - LEAD)          # the hook must end by 2 s: its sentence alone may be read a little faster
    cues, t = [], LEAD
    for i in range(n):
        cues.append(round(t, 3))
        t += slots[i] + (gaps[i] if i < n - 1 else 0)
    cues.append(round(t, 3))
    # each voice's sentence is stretched to fit its slot: the common tempo, or more where the slot is shorter (the hook)
    fit = {v: [round(min(1.2, max(tempo, (sp[v][i][1] - sp[v][i][0]) / slots[i])), 4) for i in range(n)] for v in voices}
    doc = {"cues": cues, "tempo": round(tempo, 4), "speech_s": round(speech, 2), "end": cues[-1], "slots": [round(x, 3) for x in slots],
           "first_sentence_end": round(cues[0] + max((sp[v][0][1] - sp[v][0][0]) / fit[v][0] for v in voices), 3),
           "voices": {v: sp[v] for v in voices}, "fit": fit,
           "voice_speech_s": {v: round(sum(b - a for a, b in sp[v]), 2) for v in voices}}
    f.write_text(json.dumps(doc, indent=1))
    return doc


def stretch(seg, tempo: float):
    """time-stretch with ffmpeg atempo (pitch kept)"""
    import soundfile as sf
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.wav", Path(td) / "b.wav"
        sf.write(str(a), seg, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "1", str(b)], check=True)
        return load_mono(b)


def measure(src: Path, pre: str = "") -> dict:
    """integrated loudness and true peak (ffmpeg loudnorm, measuring only)"""
    af = (pre + "," if pre else "") + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return {"lufs": float(m["input_i"]), "tp": float(m["input_tp"])}


def loudnorm(src: Path, dst: Path) -> dict:
    """-14 LUFS, true peak about -1.5 dB: a gentle compressor, the gain the measurement asks for, then a peak limiter.
    (ffmpeg's loudnorm alone falls back to its dynamic mode on Chatterbox reads, whose peaks sit high above their
    loudness, and then lands 0.7-1.4 LU short of the target.)"""
    comp = "acompressor=threshold=-24dB:ratio=2.5:attack=8:release=150:makeup=1"
    m = measure(src, comp)
    gain = -14.0 - m["lufs"]
    for _ in range(3):                    # the limiter takes a little loudness away: correct the gain and render again
        af = f"{comp},volume={gain:.2f}dB,alimiter=limit=0.82:attack=3:release=60:level=disabled"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", str(dst)], check=True)
        o = measure(dst)
        if abs(o["lufs"] + 14.0) <= 0.15:
            break
        gain += -14.0 - o["lufs"]
    return {"in_lufs": round(m["lufs"], 2), "gain_db": round(gain, 2), "out_lufs": o["lufs"], "out_tp": o["tp"]}


def voice_track(sd: Path, v: str, doc: dict, chk: dict) -> dict:
    """narration on the cues + lock sounds -> audio/<voice>.wav at -14 LUFS"""
    import numpy as np
    import soundfile as sf
    out = sd / "audio" / f"{v}.wav"
    if out.exists():
        return json.loads(out.with_suffix(".json").read_text()) if out.with_suffix(".json").exists() else {}
    out.parent.mkdir(exist_ok=True)
    a = load_mono(sd / "voices" / f"{v}.wav")
    n = int(chk["dur"] * SR)
    buf = np.zeros(n + SR, np.float32)
    for i, (t0, t1) in enumerate(doc["voices"][v]):
        seg = a[int(t0 * SR):int(t1 * SR)]
        f = doc["fit"][v][i]
        if abs(f - 1.0) > 1e-3:
            seg = stretch(seg, f)
        k = int(doc["cues"][i] * SR)
        buf[k:k + len(seg)] += seg
    fx = {k: load_mono(p) for k, p in SFX.items()}
    placed = 0
    for e in chk["locks"]:
        sp, t = e["speed"], e["t"]
        if sp >= 0.9:
            parts = [("tick", -24)]                       # real speed: eight soft ticks a second under the voice
        elif sp >= 0.09:
            parts = [("tick", -18)]                       # 1/8 speed: one tick a second
        elif sp < 0.03:
            parts = [("hit", -20), ("tick", -12)]         # the two slow-motion locks: a low hit
        else:
            parts = []
        for name, db in parts:
            s_ = fx[name] * (10 ** (db / 20)); k = int(t * SR)
            buf[k:k + len(s_)] += s_[:max(0, len(buf) - k)]
            placed += 1
    buf = buf[:n]
    fade = int(0.03 * SR)
    buf[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    raw = out.with_suffix(".raw.wav")
    sf.write(str(raw), buf, SR)
    ln = loudnorm(raw, out)
    raw.unlink()
    info = {"voice": v, "sounds": placed, **ln}
    out.with_suffix(".json").write_text(json.dumps(info, indent=1))
    return info


def lint(sd: Path, lines, sent, doc, chk) -> list[str]:
    import yaml
    rules = (yaml.safe_load((HERE / "bible" / "rules.yaml").read_text(encoding="utf-8")) or {}).get("shorts", {})
    words = sum(len(l.split()) for l in lines)
    dur, err, notes = chk["dur"], [], []
    if not 80 <= words <= 110:
        err.append(f"{words} words (the pilot brief: 80-110)")
    if not 30 <= dur <= 40:
        err.append(f"{dur:.1f} s long (the pilot brief: 30-40 s)")
    if doc["first_sentence_end"] > float(rules.get("hook_max_s", 2)):
        err.append(f"the hook ends at {doc['first_sentence_end']:.2f} s (bible: by {rules.get('hook_max_s', 2)} s)")
    if len(lines[0].split()) > int(rules.get("hook_max_words", 9)):
        err.append(f"the hook has {len(lines[0].split())} words (bible: {rules.get('hook_max_words', 9)} at most)")
    rh = next((i for i, s in enumerate(sent) if norm(s).startswith("now slow it down")), None)
    lo, hi = rules.get("rehook_at", [0.4, 0.6])
    share = doc["cues"][rh] / dur if rh is not None else -1
    if not lo <= share <= hi:
        err.append(f"the re-hook lands at {share:.0%} of the Short (bible: {lo:.0%}-{hi:.0%})")
    if chk["maxPictureGap"] > float(rules.get("picture_change_max_s", 3)) + 0.05:
        err.append(f"{chk['maxPictureGap']:.1f} s without a picture change at {chk['maxPictureGapAt']:.1f} s (bible: {rules.get('picture_change_max_s', 3)} s)")
    if not chk["loop"]["ok"]:
        err.append(f"the last frame does not loop to the first: {chk['loop']}")
    if len(lines[-1].split()) > 3:
        notes.append("the last line is long for a loop ending")
    rep = {"words": words, "seconds": dur, "hook_ends_s": doc["first_sentence_end"], "rehook_at": round(share, 3),
           "max_picture_gap_s": chk["maxPictureGap"], "loop": chk["loop"], "tempo": doc["tempo"], "errors": err, "notes": notes}
    (sd / "lint.json").write_text(json.dumps(rep, indent=1))
    print("lint:", json.dumps(rep, indent=1))
    return err


def in_render_job() -> bool:
    """stills and renders run a browser: only inside a render-queue job on a worker (it sets LEMO_ANGLE)"""
    return bool(os.environ.get("LEMO_ANGLE")) or bool(os.environ.get("BI_ALLOW_LOCAL"))


def stills(sd: Path, look: str, doc: dict, chk: dict):
    out = sd / f"stills-{look}"
    shutil.rmtree(out, ignore_errors=True)
    dur = chk["dur"]
    ts = [f"{x * 2.0:.1f}" for x in range(int(dur // 2) + 1)] + [f"{dur - 0.05:.2f}"]
    run(["bash", FILM / "render.sh", "stills", look, "short", out, f"{VW}x{VH}", "cues=" + ",".join(map(str, doc["cues"])), *ts])
    files = sorted(out.glob(f"{look}_short_*.jpg"), key=lambda p: float(p.stem.rsplit("_", 1)[1]))
    try:
        run([sys.executable, LIB / "core/render/sheet.py", sd / f"sheet-{look}.jpg", *files, "--cols", "7", "--w", "300"])
    except subprocess.CalledProcessError:
        print("contact sheet skipped (no PIL here); the stills are in", out)


def render(sd: Path, look: str, doc: dict, chk: dict, voices: list[str]):
    pic = sd / f"picture-{look}.mp4"
    if not pic.exists():
        tmp = sd / f"picture-{look}.part.mp4"
        run(["bash", FILM / "render.sh", "video", look, "short", tmp, f"{VW}x{VH}", "cues=" + ",".join(map(str, doc["cues"])), str(FPS)])
        tmp.rename(pic)
        for ext in (".timing.json", ".log"):
            if Path(str(tmp) + ext).exists():
                Path(str(tmp) + ext).rename(Path(str(pic) + ext))
    for v in voices:
        out = sd / f"short-{look}-{v}.mp4"
        aud = sd / "audio" / f"{v}.wav"
        if out.exists():
            continue
        if not aud.exists():
            voice_track(sd, v, doc, chk)
        run(["ffmpeg", "-v", "error", "-y", "-i", pic, "-i", aud, "-map", "0:v", "-map", "1:a", "-t", f"{chk['dur']:.3f}",
             "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
        print("ready:", out)


def queue(sd: Path, argv: list[str]):
    from pipeline import renderq as rq
    channel, video = job_of(sd)
    args = [str(sd) if a == argv[0] else a for a in argv if a != "--queue"]
    what = "stills" if "--stills" in args else "render"
    jid = rq.submit(channel=channel, video=video, kind="render:lemo-bi-pilot-short", level=3,
                    title=f"Built Inside look pilot: Short {what} (internal)", argv=[sys.executable, str(Path(__file__).resolve()), *args],
                    env=WORKER_ENV, meta={"only": os.environ.get("BI_RENDER_ON", "lf-render-1"), "via": "bi-pilot"})
    print("queued", jid)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--voice", action="append", help=f"voice (repeat); default {', '.join(VOICES)}")
    ap.add_argument("--look", default="blueprint", choices=["blueprint", "teardown"])
    ap.add_argument("--check", action="store_true", help="cues, audio and the lint, then stop")
    ap.add_argument("--stills", action="store_true", help="contact sheet only (render worker)")
    ap.add_argument("--queue", action="store_true", help="run this on the GCP render worker through the render queue")
    ap.add_argument("--force", action="store_true", help="render even when the lint has errors")
    o = ap.parse_args()
    sd = Path(o.folder).resolve()
    voices = o.voice or VOICES
    if o.queue:
        return queue(sd, sys.argv[1:])
    lines, sent, owner = script(sd)
    narration(sd, voices)
    doc = cue_sheet(sd, voices, sent, owner)
    chk = node_json(["src/shortcheck.mjs", ",".join(map(str, doc["cues"]))])
    (sd / "timeline.json").write_text(json.dumps(chk, indent=1))
    for v in voices:
        info = voice_track(sd, v, doc, chk)
        print(f"audio {v}: {info}")
    err = lint(sd, lines, sent, doc, chk)
    print(f"short {chk['dur']:.1f} s, {len(sent)} sentences, tempo {doc['tempo']}, voices {', '.join(voices)}")
    if o.check:
        sys.exit(2 if err else 0)
    if err and not o.force:
        sys.exit("not rendering: fix the lint errors above (or --force)")
    if not in_render_job():
        sys.exit("stills and renders run a browser: queue them on a render worker (--queue), never on the render server")
    if o.stills:
        return stills(sd, o.look, doc, chk)
    render(sd, o.look, doc, chk, voices)


if __name__ == "__main__":
    main()

"""Fallen Crowns production recipe (contract: pipeline/recipe.py). Moved here from pipeline/gates.py and
tools/actions.py on 11 Dec 2026 so shared code no longer branches on the channel.

Pipeline: narration.txt + factcheck.md (script gate), direction pack = brief + hook + key-scene stills (direction
gate, tools/direction.py; nothing long is narrated or rendered before it), plates + scenes.json, build.py --draft (draft gate), full
build.py + shorts.py (final gate). Gate state lives in the video's gates.json (the Base default); build.py records
whether final.mp4 came from a draft or a full render (gates.mark_render).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from pipeline.recipe import PY, ROOT, Base, claude, cmd

HERE = Path(__file__).resolve().parent
REL = HERE.relative_to(ROOT)          # channels/fallen-crowns
BUILD = f"{REL}/build.py"
BIBLE = f"{REL}/bible"
STYLE = HERE / "style"
LIB = Path(os.environ.get("LIB", Path.home() / "lemo-opuscar"))
HEADING = re.compile(r"^#\s*((?:COLD OPEN|CHAPTER|EPILOGUE|PROLOGUE|PART)\b.*)$")


def _build():
    """build.py as a module (the folder name has a hyphen): its script reader, aligner and cue resolver are reused."""
    spec = importlib.util.spec_from_file_location("fc_build", HERE / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _estimate(raw_text: str, norm, wpm: float, pause: float) -> list[float]:
    """Start time of every spoken word before any narration exists: an even pace plus the narrator's sentence and
    paragraph pauses, scaled so the whole lands on `wpm`."""
    t, times, gaps = 0.0, [], 0.0
    paras = [p for p in re.split(r"\n\s*\n", raw_text) if p.strip()]
    n = sum(1 for p in paras for w in p.split() if norm(w))
    for p in paras:
        gaps += pause * len(re.findall(r"[.!?…][\"')\]]*(?:\s|$)", p)) + .4
    per = max(.18, (n / wpm * 60 - gaps) / max(1, n))
    for p in paras:
        for w in p.split():
            if not norm(w):
                continue
            times.append(round(t, 3))
            t += per * (.6 + .4 * min(2.0, len(norm(w)) / 5))
            if re.search(r"[.!?…][\"')\]]*$", w):
                t += pause
        t += .4
    return times


class Recipe(Base):
    topic_guide = f"{REL}/STYLE.md and channel.yaml (empires and collapses)"
    fix_hint = "build.py re-renders only the changed chunks"
    after_final = "recorded; it uploads once the remaining upload.md items are ticked"
    rerender_help = "Re-renders the chunks that changed since the last render."
    can_direct = True
    can_insert = True          # build.py render_chunks cuts inserts into the chunks
    direct_hint = (f"Scenes go in `scenes.json` (see {REL}/STYLE.md and style/film.js); plates with `plates/gen.sh` and "
                   "`style/plates/ink_alpha.py`.")

    # --- what each gate reviews ---------------------------------------------------------------
    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        if name == "script":
            n = d / "narration.txt"
            return [n] + [p for p in [d / "factcheck.md"] if p.exists()] if n.exists() else None
        if name == "direction":
            return super().artifact(d, name, data)
        f = d / "final.mp4"
        if name == "draft":
            return [f] if f.exists() and data.get("last_render") == "draft" else None
        if name == "final":
            if f.exists() and data.get("last_render") == "full":
                return [f] + [p for p in [d / "upload.md", d / "thumbnail.jpg"] if p.exists()]
        return None

    # --- the script as the lints read it --------------------------------------------------------
    def script_text(self, d: Path) -> str:
        n = d / "narration.txt"
        return _build().script_text(n) if n.exists() else ""

    def narration_seconds(self, d: Path) -> float | None:
        w = d / "narration.wav"
        try:
            return _build().duration(w) if w.exists() else None
        except Exception:
            return None

    def script_sections(self, d: Path) -> list[tuple[str, str]]:
        """Sections are the `# COLD OPEN` / `# CHAPTER ...` note lines of narration.txt."""
        n = d / "narration.txt"
        if not n.exists():
            return []
        out, title, cur = [], "COLD OPEN", []
        for line in n.read_text().splitlines():
            m = HEADING.match(line.strip())
            if m:
                if "".join(cur).strip():
                    out.append((title, "\n".join(cur).strip()))
                title, cur = m.group(1).strip(), []
            elif not line.lstrip().startswith("#"):
                cur.append(line)
        if "".join(cur).strip():
            out.append((title, "\n".join(cur).strip()))
        return out

    # --- retro: what was said and shown at a time (tools/retro.py) -------------------------------
    def spoken_at(self, d: Path, t0: float, t1: float) -> str:
        """Sentence(s) of words.json overlapping t0..t1, widened to whole sentences, at most 240 characters."""
        try:
            words = json.loads((d / "words.json").read_text())
        except (OSError, ValueError):
            return ""
        hit = [i for i, w in enumerate(words) if w["e"] >= t0 and w["s"] <= t1]
        if not hit:
            return ""
        end = re.compile(r"[.!?…][\"')\]]*$")
        a, b = hit[0], hit[-1]
        while a > 0 and not end.search(words[a - 1]["w"]):
            a -= 1
        while b < len(words) - 1 and not end.search(words[b]["w"]):
            b += 1
        text = " ".join(w["w"] for w in words[a:b + 1])
        return text if len(text) <= 240 else text[:237].rstrip() + "..."

    def on_screen_at(self, d: Path, t0: float, t1: float) -> list[str]:
        """Scene types starting in t0..t1 in the resolved scene file; when none starts, the last one before t0 (still showing)."""
        try:
            doc = json.loads((STYLE / "scenes" / f"{d.name}.json").read_text())
        except (OSError, ValueError):
            return []
        sc = sorted((s for s in doc.get("scenes", []) if isinstance(s.get("at"), (int, float)) and s.get("type") not in ("terrain", "camera")),
                    key=lambda s: s["at"])
        inside = [s["type"] for s in sc if t0 <= s["at"] <= t1]
        if not inside:
            before = [s["type"] for s in sc if s["at"] < t0]
            inside = before[-1:]
        return list(dict.fromkeys(inside))

    # --- direction pack: what only this renderer can do (tools/direction.py pack does the rest) ----
    def timeline(self, d: Path, out: Path, rules: dict, hook: bool = True, log=print) -> dict:
        from pipeline import design
        b = _build()
        vid, notes = d.name, []
        if not (d / "scenes.json").exists():
            raise SystemExit(f"{vid}: scenes.json is missing: direct the cold open and the key scenes first")
        raw_text = b.script_text(d / "narration.txt")
        doc = json.loads((d / "scenes.json").read_text())
        raw = [w for w in raw_text.split() if b.norm(w)]
        secs = self.script_sections(d)
        nh = len([w for w in secs[0][1].split() if b.norm(w)]) if len(secs) > 1 else 0
        L = rules.get("long", {})
        wpm = float(L.get("wpm_now") or sum(L.get("wpm", [130, 140])) / 2)
        dv = {**design.voice_default(self.slug), **design.voice(self.slug)}
        wav, heard, hook_audio, waiting = d / "narration.wav", [], None, None
        if wav.exists() and (d / "words.json").exists():
            heard = json.loads((d / "words.json").read_text())
            audio = b.duration(wav)
            times, _ = b.align(raw, heard)
            timing, hook_audio = "real", wav
        else:
            times = _estimate(raw_text, b.norm, wpm, dv["pause"])
            audio, timing = times[-1] + 1.5, "estimated"
            if hook and nh:
                # the cold open is narrated for real: its timing and its sound are what the hook is judged on
                hw, kf = out / "hook.wav", out / "hook.wav.key"
                from pipeline import macnarr
                cb = macnarr.use_mac()      # Chatterbox for everything (Shubham, 11 Dec 2026); Kokoro only with his permission (Queue page)
                # the spoken form is in the key (12 Dec 2026, operator): a lexicon entry added after the hook was narrated
                # (the Qin hook said 'Sima Qian' unrespelled) narrates it again instead of keeping the old audio
                from pipeline import narrate as _nar
                said = _nar.apply_lexicon(_nar.normalise(secs[0][1]), _nar.lexicon(self.slug), ipa=not cb)
                key = hashlib.sha256(json.dumps([secs[0][1], said, dv["voice"], dv["speed"], dv["pause"], dv.get("cb_voice") if cb else None]).encode()).hexdigest()[:16]
                if not (hw.exists() and kf.exists() and kf.read_text() == key):
                    hw.unlink(missing_ok=True)
                    (out / "hook-words.json").unlink(missing_ok=True)
                    if cb:
                        src = out / "hook.tts.txt"
                        src.write_text(secs[0][1].strip() + "\n")
                        item = {"script": macnarr.rel(src), "out": macnarr.rel(hw), "report": macnarr.rel(out / "hook-qa.md"),
                                "voice": dv["voice"], "speed": dv["speed"], "slug": self.slug,
                                "opts": {"pause_sentence": dv["pause"], "pause_paragraph": dv["pause"] + .4},
                                "cb_voice": dv.get("cb_voice") or "stock"}
                        jid = macnarr.request(channel=self.slug, video=vid, title=f"Hook narration of {vid}", items=[item],
                                              then=[PY, str(ROOT / "tools" / "direction.py"), "pack", self.slug, vid],
                                              then_title=f"{vid}: direction pack with the narrated hook")
                        log(f"the cold open is queued for Chatterbox ({jid}, {nh} words)")
                        waiting = (f"The cold open is being narrated by Chatterbox (job {jid}). The pack is built again by itself "
                                   "when the voice is back; until then the hook is not in it.")
                    else:
                        log(f"narrating the cold open ({nh} words, {dv['voice']})")
                        b.tts(secs[0][1].strip() + "\n", hw, dv["voice"], dv["speed"], dv["pause"])
                    kf.write_text(key)
            if hook and nh and (out / "hook.wav").exists():
                hw = out / "hook.wav"
                if not (out / "hook-words.json").exists():
                    b.transcribe(hw, out / "hook-words.json")
                heard = json.loads((out / "hook-words.json").read_text())
                ht, _ = b.align(raw[:nh], heard)
                shift = b.duration(hw) + .7 - times[nh]
                times = ht + [round(t + shift, 3) for t in times[nh:]]
                audio += shift
                timing, hook_audio = "hook real, rest estimated", hw
                from pipeline import macnarr
                if not macnarr.use_mac():
                    notes.append("The cold open uses the server voice (Kokoro): the owner allowed the fallback and Chatterbox is switched off (Queue page).")
        cue_of = b.Cues(raw, times, audio)
        scenes = b.resolve(doc["scenes"], cue_of)
        title = next((s for s in scenes if s["type"] == "title"), None)
        dur = round(max(audio + 1.0, (title["at"] + 7.0) if title else 0), 2)
        fid = f"{vid}--direction"
        sdoc = {"id": fid, "dur": dur, "caps": b.captions(raw, times, heard if timing == "real" else [], audio),
                "footnote": doc.get("footnote"), "scenes": scenes}
        (STYLE / "scenes").mkdir(exist_ok=True)
        (STYLE / "scenes" / f"{fid}.json").write_text(json.dumps(sdoc))
        hook_end = round(min((times[nh] - .25) if 0 < nh < len(times) else min(60.0, audio), 150.0), 2) if nh else 0
        ch = [(s["at"] + 2.5, "chapter card") for s in scenes if s["type"] == "chapter"][:1]   # the cards all look alike
        rest = sorted((s["at"] + 2.2, f"{s['type']} {s.get('name') or s.get('title') or ''}".strip())
                      for s in scenes if s["type"] in ("plate", "battle", "quote", "timeline", "frontier") and s["at"] > hook_end)
        final = d / "final.mp4"
        return {"timing": timing, "seconds": dur, "hook_end": hook_end, "notes": notes,
                "events": sorted({round(s["at"], 2) for s in scenes if isinstance(s.get("at"), (int, float)) and s["type"] != "terrain"}),
                "cue": lambda v: cue_of(v, "brief.key_scenes"), "auto_keys": ch + rest,
                "hook_audio": hook_audio, "full_video": final if timing == "real" and final.exists() else None,
                "caps": sdoc["caps"], "waiting": waiting,
                "voice": {k: dv.get(k) for k in ("voice", "speed", "cb_voice") if dv.get(k) is not None},
                "key": b.chunk_key(sdoc, 0, hook_end, True) if hook_end else "", "state": fid}

    def render_stills(self, d: Path, state, times: list[float], outdir: Path) -> dict:
        ts = [f"{t:.2f}" for t in times]
        subprocess.run(["node", "core/render/still.mjs", str(STYLE), *ts, "--q", f"f={state}&draft=1", "--out", str(outdir), "--prefix", "raw_"],
                       cwd=LIB, check=True, stdout=subprocess.DEVNULL)
        return {t: outdir / f"raw_{t:.2f}.jpg" for t in times}

    def render_clip(self, d: Path, state, t0: float, t1: float, out: Path):
        subprocess.run(["node", "core/render/video.mjs", str(STYLE), "--fps", "24", "--workers", os.environ.get("WORKERS", "6"),
                        "--q", f"f={state}&t0={t0}&t1={t1}&draft=1", "--out", str(out)], cwd=LIB, check=True, stdout=subprocess.DEVNULL)

    # --- production ---------------------------------------------------------------------------
    def script_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the topic gate is approved (gates.json `topic`, "
            f"`topic-proposals.json` `chosen`). First read the channel bible: `{BIBLE}/channel.md`, `long-story.md`, "
            "`long-hooks.md`, `narration.md`, `rules.yaml` and `learnings.md`; the script follows them. Draft "
            "`narration.txt` (numbers written as spoken; sections as `# COLD OPEN`, `# CHAPTER ONE: ...` note lines), "
            "`factcheck.md` and `visual-plan.md`, and a STATUS.md, as daily-run-prompt-fallen-crowns.md step 4 "
            f"describes. Check it with `{PY} tools/direction.py lint {self.slug} {vid}` and fix what it names (the "
            "brief errors are expected at this stage). Mark every fact that needs Shubham's check. Log it in "
            "docs/topic-log.md. Stop there.",
            f"script for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the direction gate is approved. Apply Shubham's picks and notes first "
            "(`direction/decision.json`: chosen hook and title; review-notes.md). Make the draft: run `sh plates/gen.sh` "
            "in the folder (skip on Antigravity quota) and `style/plates/ink_alpha.py` on new plates, complete "
            f"scenes.json for the whole film following `{BIBLE}/direction.md` (see STYLE.md and style/film.js), check "
            f"with `{PY} {BUILD} {rel} --check`, "
            f"then queue the draft render: `{PY} -m pipeline.renderq submit --channel {self.slug} --video {vid} "
            f"--kind render:fc-draft -- {PY} {BUILD} {rel} --draft`. Update STATUS.md. Don't run a full render."
            + self.insert_hint(),
            f"draft for {vid}")

    def final_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return cmd(["bash", "-c", f'"{PY}" {BUILD} "{rel}" && "{PY}" {REL}/shorts.py "{rel}"'],
                   f"full render of {vid}", remote_ok=True)

    def short_job(self, vid: str, d: Path, short_id: str) -> dict:
        return cmd([PY, f"{REL}/short_build.py", str(d.relative_to(ROOT)), short_id], f"native Short {short_id} of {vid}")

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        return (cmd([PY, BUILD, str(d.relative_to(ROOT))], f"re-render changed chunks of {vid}", remote_ok=True),
                "the changed chunks")

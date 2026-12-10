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
KEY_AUTO = 16      # key scenes picked from the scene file when the brief names none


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
    gates = ("topic", "script", "direction", "draft", "final")   # direction: creative review before any long render

    # --- what each gate reviews ---------------------------------------------------------------
    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        if name == "script":
            n = d / "narration.txt"
            return [n] + [p for p in [d / "factcheck.md"] if p.exists()] if n.exists() else None
        if name == "direction":      # tools/direction.py pack writes pack.json last, and only when the checks pass
            o = d / "direction"
            files = [o / n for n in ("pack.json", "brief.json", "sheet.jpg", "hook.mp4")]
            return [f for f in files if f.exists()] if (o / "pack.json").exists() else None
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

    # --- direction pack: stills and the hook, in minutes, on the server ---------------------------
    def direction_pack(self, d: Path, out: Path, rules: dict, hook: bool = True, log=print) -> dict:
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
        wpm = sum(L.get("wpm", [130, 140])) / 2
        dv = {**design.voice_default(self.slug), **design.voice(self.slug)}
        wav, heard, hook_audio = d / "narration.wav", [], None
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
                key = hashlib.sha256(json.dumps([secs[0][1], dv["voice"], dv["speed"], dv["pause"]]).encode()).hexdigest()[:16]
                if not (hw.exists() and kf.exists() and kf.read_text() == key):
                    hw.unlink(missing_ok=True)
                    (out / "hook-words.json").unlink(missing_ok=True)
                    log(f"narrating the cold open ({nh} words, {dv['voice']})")
                    b.tts(secs[0][1].strip() + "\n", hw, dv["voice"], dv["speed"], dv["pause"])
                    kf.write_text(key)
                if not (out / "hook-words.json").exists():
                    b.transcribe(hw, out / "hook-words.json")
                heard = json.loads((out / "hook-words.json").read_text())
                ht, _ = b.align(raw[:nh], heard)
                shift = b.duration(hw) + .7 - times[nh]
                times = ht + [round(t + shift, 3) for t in times[nh:]]
                audio += shift
                timing, hook_audio = "hook real, rest estimated", hw
                notes.append("The cold open uses the server voice (Kokoro). If the film is narrated with the Chatterbox "
                             "clone on the Mac, the final voice differs: listen to the voice sample on the Channels page.")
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

        # stills: the hook every few seconds, then the key scenes
        H = L.get("hook", {})
        step = float(H.get("still_step_s", 3))
        while hook_end and hook_end / step > 20:
            step += 1
        shots = [(round(.6 + k * step, 2), "hook", f"{int(.6 + k * step)}s") for k in range(int(max(0, hook_end - .6) / step) + 1)] if hook_end else []
        try:
            brief = json.loads((out / "brief.json").read_text())
        except (OSError, ValueError):
            brief = {}
        keys = [(cue_of(k["at"], "brief.key_scenes"), "key", str(k.get("label", ""))) for k in brief.get("key_scenes") or []]
        key_count = len(keys) if keys else None
        if not keys:
            ch = [(s["at"] + 2.5, "key", "chapter card") for s in scenes if s["type"] == "chapter"][:1]   # the cards all look alike: one is enough
            rest = sorted((s["at"] + 2.2, "key", f"{s['type']} {s.get('name') or s.get('title') or ''}".strip())
                          for s in scenes if s["type"] in ("plate", "battle", "quote", "timeline", "frontier") and s["at"] > hook_end)
            room = max(0, KEY_AUTO - len(ch))
            pick = [rest[int(i * len(rest) / room)] for i in range(room)] if rest and room else []
            keys = sorted(set(ch + pick))
            notes.append("Key scenes were picked from the scene file (the brief names none).")
        keys = [k for k in keys if 0 <= k[0] < dur]
        shots += [(round(t, 2), g, lab) for t, g, lab in sorted(keys)]
        sd = out / "stills"
        shutil.rmtree(sd, ignore_errors=True)
        sd.mkdir(parents=True)
        stills = []
        if shots:
            ts = sorted({f"{t:.2f}" for t, _, _ in shots}, key=float)
            log(f"rendering {len(ts)} stills ({timing} timing)")
            subprocess.run(["node", "core/render/still.mjs", str(STYLE), *ts, "--q", f"f={fid}&draft=1", "--out", str(sd), "--prefix", "raw_"],
                           cwd=LIB, check=True, stdout=subprocess.DEVNULL)
            from PIL import Image
            for i, (t, g, lab) in enumerate(shots):
                src = sd / f"raw_{t:.2f}.jpg"
                slug = re.sub(r"[^a-z0-9]+", "-", lab.lower()).strip("-")[:28]
                name = f"{i + 1:02d}-{g}-{int(t // 60)}m{int(t % 60):02d}" + (f"-{slug}" if g == "key" and slug else "") + ".jpg"
                im = Image.open(src).convert("RGB")
                im.resize((1280, 1280 * im.height // im.width)).save(sd / name, quality=86)
                stills.append({"file": f"stills/{name}", "t": t, "group": g, "label": lab})
            for f in sd.glob("raw_*.jpg"):
                f.unlink()

        # the hook as video
        hv = out / "hook.mp4"
        if hook and hook_end:
            final = d / "final.mp4"
            code = b.chunk_key(sdoc, 0, hook_end, True)
            src = f"cut:{final.stat().st_mtime_ns}" if timing == "real" and final.exists() else f"render:{code}:{hook_audio.stat().st_mtime_ns if hook_audio else 0}"
            kf = out / "hook.mp4.key"
            if not (hv.exists() and kf.exists() and kf.read_text() == src):
                small = ["-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]
                if src.startswith("cut:"):
                    log("hook: cut from the existing render")
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-t", str(hook_end), *small, str(hv)], check=True)
                    notes.append("hook.mp4 is cut from the existing render, with its music and effects.")
                else:
                    log(f"hook: rendering {hook_end:.0f} s")
                    rawv = out / "hook_raw.mp4"
                    subprocess.run(["node", "core/render/video.mjs", str(STYLE), "--fps", "24", "--workers", os.environ.get("WORKERS", "6"),
                                    "--q", f"f={fid}&t0=0&t1={hook_end}&draft=1", "--out", str(rawv)], cwd=LIB, check=True,
                                   stdout=subprocess.DEVNULL)
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(rawv), "-i", str(hook_audio), "-t", str(hook_end),
                                    "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-map", "0:v", "-map", "1:a", *small, str(hv)], check=True)
                    rawv.unlink()
                    notes.append("hook.mp4 has the narration only: music and effects are added in the draft render.")
                kf.write_text(src)
        events = sorted({round(s["at"], 2) for s in scenes if isinstance(s.get("at"), (int, float)) and s["type"] != "terrain"})
        return {"stills": stills, "timing": timing, "seconds": dur, "notes": notes,
                "voice": {k: dv.get(k) for k in ("voice", "speed", "cb_voice") if dv.get(k) is not None},
                "scenes": {"events": events, "hook_end": hook_end, "seconds": dur, "key_count": key_count}}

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

    def direction_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the script gate is approved. Build the direction pack, the creative "
            f"review Shubham does before any long render. Read every file in `{BIBLE}/` first (`direction.md` has the "
            "exact format of the brief and what a key scene is). Then: 1. Write `direction/brief.json` (viewer question, "
            "promise, 3 hook options with one recommended, 3 title + thumbnail options, story spine with retention "
            "beats, narrator delivery notes, key_scenes as narration cues, the one experiment, the Shorts planned from "
            "this video with their own hooks). If the recommended hook differs from the cold open in narration.txt, "
            "rewrite the cold open to it. 2. Write `scenes.json` for the cold open in full and for each key scene (see "
            f"{REL}/STYLE.md and style/film.js); make only the plates those scenes need (`plates/gen.sh`, "
            "`style/plates/ink_alpha.py`; thumbnail concept images with tools/agy_image.py into `direction/`). "
            f"3. Run `{PY} tools/direction.py pack {self.slug} {vid}`: it lints the script and the scenes, renders the "
            "stills, the contact sheet and the hook. Fix every error it prints and rerun until the pack is written; "
            "look at `direction/sheet.jpg` yourself and fix what breaks the bible before Shubham sees it. 4. Update "
            "STATUS.md. Do not narrate the full film and do not queue any render: both wait for the direction gate.",
            f"direction pack for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return claude(
            f"Fallen Crowns video folder `{rel}`: the direction gate is approved. Apply Shubham's picks and notes first "
            "(`direction/decision.json`: chosen hook and title; review-notes.md). Make the draft: run `sh plates/gen.sh` "
            "in the folder (skip on Antigravity quota) and `style/plates/ink_alpha.py` on new plates, complete "
            f"scenes.json for the whole film following `{BIBLE}/direction.md` (see STYLE.md and style/film.js), check "
            f"with `{PY} {BUILD} {rel} --check`, "
            f"then queue the draft render: `{PY} -m pipeline.renderq submit --channel {self.slug} --video {vid} "
            f"--kind render:fc-draft -- {PY} {BUILD} {rel} --draft`. Update STATUS.md. Don't run a full render.",
            f"draft for {vid}")

    def final_job(self, vid: str, d: Path) -> dict:
        rel = d.relative_to(ROOT)
        return cmd(["bash", "-c", f'"{PY}" {BUILD} "{rel}" && "{PY}" {REL}/shorts.py "{rel}"'],
                   f"full render of {vid}", remote_ok=True)

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        return (cmd([PY, BUILD, str(d.relative_to(ROOT))], f"re-render changed chunks of {vid}", remote_ok=True),
                "the changed chunks")

"""Mark2Market production recipe (contract: pipeline/recipe.py). Moved here from pipeline/gates.py and tools/actions.py
on 11 Dec 2026 so shared code no longer branches on the channel.

Pipeline: run.py stages (script import, narration, scenes, draft render, package), then the Isometric Infographic
build (iso/build.sh, from ai-startups on; older videos use dossier/build.sh). Gate state lives inside the video's
state.json, next to the pipeline's own progress.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

from pipeline.recipe import PY, ROOT, Base, claude, cmd

HERE = Path(__file__).resolve().parent
REL = HERE.relative_to(ROOT)          # channels/mark2market
# keys the gates write into state.json; everything else (done, log, cost...) belongs to the run.py pipeline
LIB = Path(os.environ.get("LIB", Path.home() / "lemo-opuscar"))
ISO = HERE / "iso"
from pipeline.gates import GATE_KEYS      # one list, shared with the remote workers' merge (tools/renderq_remote.py)


# --- direction pack helpers (renderer side) ------------------------------------------------------------------
# The iso page draws ONE chapter per page load (`?ch=chNN`, scenes/chNN.json + scenes/meta.json, all timed in seconds
# local to that chapter). A "run" below is one such page: a whole chapter (real timing) or a stretch of directed
# scenes (before narration exists). Film time t maps to (run, t - run.t0). Nothing is written into iso/ itself: a
# staging folder of symlinks (direction/iso-stage) carries its own scenes/ and media/live/, so live renders are untouched.
_TAGS = re.compile(r"\s*\[(?:VERIFY|RE-HOOK)[^\]]*\]\s*", re.I)
_END = re.compile(r"[.!?…][\"')\]”’]*$")
_RICH = ("stat", "chart", "quote", "map")


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _clean(text: str) -> str:
    lines = [l for l in text.splitlines() if not l.lstrip().startswith("#")]
    t = _TAGS.sub(" ", "\n".join(lines)).replace("**", "").replace("*", "")
    t = re.sub(r"^\s*NARRATION:\s*", "", t, flags=re.I | re.M)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", t)).strip()


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _wav_seconds(p: Path) -> float | None:
    try:
        with wave.open(str(p)) as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return None


def _estimate(text: str, wpm: float, pause: float) -> tuple[list[float], float]:
    """Start time of every word of one chapter before narration exists, and the chapter's length: an even pace
    weighted by word length plus sentence and paragraph pauses, scaled so the whole lands on `wpm`."""
    paras = [p.split() for p in re.split(r"\n\s*\n", text) if p.strip()]
    n = sum(len(p) for p in paras)
    gaps = sum(pause * sum(1 for w in p if _END.search(w)) + .4 for p in paras)
    wt = lambda w: .6 + .4 * min(2.0, len(_norm(w)) / 5)
    per = max(.12, (n / wpm * 60 - gaps) / max(1e-9, sum(wt(w) for p in paras for w in p)))
    t, times = 0.0, []
    for p in paras:
        for w in p:
            times.append(round(t, 3))
            t += per * wt(w) + (pause if _END.search(w) else 0)
        t += .4
    return times, round(t + .3, 3)


class Recipe(Base):
    topic_guide = "docs/mark2market-production-standard.md and what has worked on the channel"
    fix_hint = (f"delete iso/chNN.mp4 of the changed chapters and run `sh {REL}/iso/build.sh <id> chNN`")
    after_final = "nothing more to build: uploads go per the week plan"
    rerender_chapters = True
    rerender_help = "Name the chapters to re-render, e.g. ch05 ch07. Their current renders are deleted first."
    can_direct = True
    direct_hint = (f"Write the scenes of the cold open (chapter ch01, whole chapter) and of each key scene to "
                   f"`direction/scenes/chNN.json`, in the format of prompts/scenes.md but WITHOUT start/dur/words_t "
                   f"(each scene's `text` is its exact narration words from script/chNN.md; give every scene an `id`); "
                   f"key_scenes cue as \"chNN:<scene id>\" or a phrase from the narration; the renderer is {REL}/iso (see its README), "
                   "images with tools/agy_image.py into the video's media/ + media/photos.json.")

    # --- gate storage: state.json through core.Video ------------------------------------------
    def video(self, d: Path):
        from pipeline.core import Video  # lazy: core loads config.yaml and .env
        return Video(d.name, base=d.parent)

    def load_gates(self, d: Path) -> dict:
        return json.loads(json.dumps(self.video(d).state))

    def save_gates(self, d: Path, data: dict):
        # re-read through Video and change only the gate keys (plus new log lines), so a concurrent stage's
        # progress isn't overwritten by this older copy
        v = self.video(d)
        for k in GATE_KEYS:
            if k in data:
                v.state[k] = data[k]
        known = set(v.state.get("log", []))
        v.state.setdefault("log", []).extend(l for l in data.get("log", []) if l not in known)
        v.save(own=GATE_KEYS)

    def on_gate(self, name: str, status: str, data: dict, via: str):
        if name != "final":
            return
        if status == "approved":
            data.update(approved=True, review_status="approved", approved_via=via)
        elif status == "changes":
            # changes asked after an approval take the approval back: publish.upload must not run on the old yes
            data.update(approved=False, review_status="changes_requested")

    # --- what each gate reviews ---------------------------------------------------------------
    def script_source(self, d: Path, data: dict | None = None) -> Path | None:
        """The imported script (state.imported_from), else None."""
        if not d.is_dir():
            return None
        src = (data if data is not None else self.load_gates(d)).get("imported_from")
        if not src:
            return None
        sp = Path(src) if Path(src).is_absolute() else ROOT / src
        if not sp.exists():
            sp = HERE / "scripts" / Path(src).name
        return sp if sp.exists() else None

    def artifact(self, d: Path, name: str, data: dict) -> list[Path] | None:
        from pipeline.core import finished_cut
        if name == "script":
            src = self.script_source(d, data)
            return ([src] if src else sorted((d / "script").glob("ch??.md"))) or None
        if name == "draft":
            # The isometric cut is the Mark2Market look (from ai-startups on): review it when it exists, never the
            # plain run.py final.mp4 behind it (Shubham saw the old look in the draft gate on 9 Dec).
            cut, f = finished_cut(d), d / "final.mp4"
            if cut:
                return [cut]
            return [f] if f.exists() and "render" in data.get("done", []) else None
        if name == "final":
            f, pk = finished_cut(d), d / "package.json"
            return [f, pk] + [p for p in [d / "thumbnail.jpg"] if p.exists()] if f and pk.exists() else None
        return None

    # --- the script as the lints read it -----------------------------------------------------------
    def _imported(self, d: Path) -> Path | None:
        src = (_load(d / "state.json", {}) or {}).get("imported_from")
        if not src:
            return None
        sp = Path(src) if Path(src).is_absolute() else ROOT / src
        if not sp.exists():
            sp = HERE / "scripts" / Path(src).name
        return sp if sp.exists() else None

    def _chapters(self, d: Path) -> list[dict]:
        """[{n, stem, title, section, text}] in order: the narration of every chapter as spoken. Chapter 1 is the cold open
        (the importer makes every `## [SECTION]` of the script a chapter, and the first is the [HOOK] / [COLD OPEN])."""
        outline = _load(d / "outline.json", {}) or {}
        by = {int(c.get("n", i + 1)): c for i, c in enumerate(outline.get("chapters", []))}
        texts = {}
        for f in sorted((d / "script").glob("ch??.md")):
            texts[int(f.stem[2:])] = _clean(f.read_text())
        if not texts and self._imported(d):
            from pipeline.stages.importer import _parse_section
            parts = re.split(r"^## \[(.+?)\].*$", self._imported(d).read_text(), flags=re.M)
            for i in range(1, len(parts), 2):
                body, _ = _parse_section(parts[i + 1])
                if body:
                    n = len(texts) + 1
                    texts[n] = _clean(body)
                    by.setdefault(n, {"title": parts[i].strip().title(), "section": parts[i].strip()})
        out = []
        for n in sorted(texts):
            c = by.get(n, {})
            out.append({"n": n, "stem": f"ch{n:02d}", "title": str(c.get("title") or c.get("section") or f"ch{n:02d}"),
                        "section": str(c.get("section", "")), "text": texts[n]})
        return out

    def script_text(self, d: Path) -> str:
        return "\n\n".join(c["text"] for c in self._chapters(d))

    def script_sections(self, d: Path) -> list[tuple[str, str]]:
        return [(c["title"], c["text"]) for c in self._chapters(d)]

    def narration_seconds(self, d: Path) -> float | None:
        """Sum of audio/chNN.wav over every chapter; None until the whole film is narrated (or when the audio was archived)."""
        chs = self._chapters(d)
        secs = [_wav_seconds(d / "audio" / f"{c['stem']}.wav") for c in chs]
        return round(sum(secs), 2) if chs and all(x for x in secs) else None

    # --- retro: what was said and shown at a time (tools/retro.py) ---------------------------------
    def _starts(self, d: Path) -> list[tuple[float, str]]:
        st = (_load(d / "state.json", {}) or {}).get("chapter_starts") or {}
        return sorted((float(v), k) for k, v in st.items())

    def spoken_at(self, d: Path, t0: float, t1: float) -> str:
        """Sentence(s) of words/chNN.json overlapping t0..t1 of the finished film, widened to whole sentences, at most 240 characters."""
        starts = self._starts(d)
        for i, (a, stem) in enumerate(starts):
            b = starts[i + 1][0] if i + 1 < len(starts) else 1e9
            if a <= t1 and b > t0:
                words = _load(d / "words" / f"{stem}.json", [])
                hit = [k for k, w in enumerate(words) if a + w["e"] >= t0 and a + w["s"] <= t1]
                if not hit:
                    continue
                x, y = hit[0], hit[-1]
                while x > 0 and not _END.search(words[x - 1]["w"]):
                    x -= 1
                while y < len(words) - 1 and not _END.search(words[y]["w"]):
                    y += 1
                text = " ".join(w["w"] for w in words[x:y + 1])
                return text if len(text) <= 240 else text[:237].rstrip() + "..."
        return ""

    def on_screen_at(self, d: Path, t0: float, t1: float) -> list[str]:
        """Scene types starting in t0..t1 of the finished film (scenes/chNN.json); when none starts, the one still showing."""
        sc = []
        for a, stem in self._starts(d):
            for s in _load(d / "scenes" / f"{stem}.json", []) or []:
                sc.append((a + float(s.get("start", 0)), s.get("type", "")))
        inside = [ty for t, ty in sorted(sc) if t0 <= t <= t1]
        if not inside:
            inside = [ty for t, ty in sorted(sc) if t < t0][-1:]
        return list(dict.fromkeys(ty for ty in inside if ty))

    # --- direction pack: what only this renderer can do (tools/direction.py pack does the rest) ----
    def _plan(self, d: Path, rules: dict, log=print) -> dict:
        """Timing of the whole film and the 'runs' (one iso page each) that exist. Real when every chapter has its
        scenes/chNN.json and a chapter start in state.json (that is a narrated, timed video); otherwise estimated from the
        script, and only the scenes written to direction/scenes/chNN.json exist."""
        import yaml
        chs = self._chapters(d)
        if not chs:
            raise SystemExit(f"{d.name}: no script yet (script/chNN.md): import the script first")
        state = _load(d / "state.json", {}) or {}
        starts = state.get("chapter_starts") or {}
        real = {c["stem"]: _load(d / "scenes" / f"{c['stem']}.json") for c in chs}
        is_real = all(real.values()) and all(c["stem"] in starts for c in chs)
        words, runs, chapters, notes = [], [], [], []   # words: (norm, t, chapter n)
        if is_real:
            timing = "real"
            for k, c in enumerate(chs):
                S = real[c["stem"]]
                a = float(starts[c["stem"]])
                end = max(S[-1]["start"] + S[-1]["dur"], 0)
                if k + 1 < len(chs):
                    dur = float(starts[chs[k + 1]["stem"]]) - a
                else:
                    dur = _wav_seconds(d / "audio" / f"{c['stem']}.wav") or end
                dur = max(dur, end)
                chapters.append({**c, "start": a, "dur": dur})
                runs.append({"name": c["stem"], "n": c["n"], "stem": c["stem"], "t0": a, "t1": a + dur, "dur": dur, "scenes": S})
                for s in S:
                    for w, tw in s.get("words_t") or []:
                        if _norm(w):
                            words.append((_norm(w), round(a + s["start"] + tw, 3), c["n"]))
        else:
            timing = "estimated"
            L = (rules or {}).get("long") or {}
            cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
            wpm = float(L.get("wpm_now") or (sum(L["wpm"]) / 2 if L.get("wpm") else 0) or cfg["video"]["words_per_minute"])
            pause = .3
            at = 0.0
            for c in chs:
                R = c["text"].split()
                T, dur = _estimate(c["text"], wpm, pause)
                chapters.append({**c, "start": at, "dur": dur, "R": R, "T": T})
                for w, tw in zip(R, T):
                    if _norm(w):
                        words.append((_norm(w), round(at + tw, 3), c["n"]))
                at += dur
            any_dir = False
            for c in chapters:
                f = d / "direction" / "scenes" / f"{c['stem']}.json"
                if not f.exists():
                    continue
                any_dir = True
                runs += self._runs_from_directed(d, c, f)
            if not any_dir:
                raise SystemExit(f"{d.name}: no scenes to draw yet: write direction/scenes/ch01.json (the whole cold open, "
                                 "scenes as in prompts/scenes.md without start/dur) and direction/scenes/chNN.json for each key scene")
            notes.append("Timing is estimated from the script (no narration yet): pictures land where the voice should be, "
                         "within a few seconds.")
        if not any(r["n"] == 1 and r["name"] == "ch01" for r in runs):
            raise SystemExit(f"{d.name}: the cold open is not directed: direction/scenes/ch01.json must cover the whole of "
                             "chapter ch01 (script/ch01.md), scene after scene with no gap")
        return {"timing": timing, "chapters": chapters, "runs": runs, "words": words, "notes": notes,
                "seconds": round(chapters[-1]["start"] + chapters[-1]["dur"], 2)}

    def _runs_from_directed(self, d: Path, c: dict, f: Path) -> list[dict]:
        """direction/scenes/chNN.json (scenes without timing) -> timed runs of contiguous scenes. Each scene's `text`
        must be a stretch of the chapter's narration; its start is the estimated time of its first word."""
        doc = _load(f)
        if doc is None:
            raise SystemExit(f"{f.relative_to(ROOT)}: not valid JSON")
        scenes = doc.get("scenes") if isinstance(doc, dict) else doc
        R, T, dur = c["R"], c["T"], c["dur"]
        nz = [(i, _norm(w)) for i, w in enumerate(R) if _norm(w)]
        keys = [k for _, k in nz]
        cur, rows = 0, []
        for k, sc in enumerate(scenes or []):
            want = [_norm(w) for w in str(sc.get("text", "")).split() if _norm(w)]
            j = next((j for j in range(cur, len(keys) - len(want) + 1) if want and keys[j:j + len(want)] == want), None)
            if j is None:
                j = next((j for j in range(0, len(keys) - len(want) + 1) if want and keys[j:j + len(want)] == want), None)
            if j is None:
                raise SystemExit(f"{f.relative_to(ROOT)}: scene {sc.get('id') or k}: its text is not in script/{c['stem']}.md "
                                 f"(`text` must be the narration words exactly, in order): “{str(sc.get('text', ''))[:70]}”")
            cur = j + len(want)
            rows.append({"sc": sc, "k": k, "j": j, "je": j + len(want), "a0": nz[j][0], "a1": nz[j + len(want) - 1][0] + 1})
        groups = []
        for r in rows:
            if groups and groups[-1][-1]["je"] == r["j"]:
                groups[-1].append(r)
            else:
                groups.append([r])
        runs = []
        for gi, g in enumerate(groups):
            t0s = 0.0 if g[0]["j"] == 0 else T[g[0]["a0"]]
            last_end = dur if g[-1]["je"] >= len(keys) else T[g[-1]["a1"]]
            run_scenes = []
            for q, r in enumerate(g):
                a = 0.0 if r["j"] == 0 else T[r["a0"]]
                b = (0.0 if g[q + 1]["j"] == 0 else T[g[q + 1]["a0"]]) if q + 1 < len(g) else last_end
                toks, m, prev = [], 0, a
                for w in str(r["sc"]["text"]).split():
                    if _norm(w):
                        prev = T[nz[r["j"] + m][0]]
                        m += 1
                    toks.append([w, round(max(0.0, prev - a), 3)])
                sc = {k2: v for k2, v in r["sc"].items() if k2 not in ("start", "dur", "words_t")}
                sc["id"] = str(sc.get("id") or f"{c['stem']}_d{r['k']:02d}")
                sc.update(start=round(a - t0s, 3), dur=round(max(.5, b - a), 3), words_t=toks)
                run_scenes.append(sc)
            whole = g[0]["j"] == 0 and g[-1]["je"] >= len(keys)
            runs.append({"name": c["stem"] if whole else f"{c['stem']}_{gi}", "n": c["n"], "stem": c["stem"],
                         "t0": c["start"] + t0s, "t1": c["start"] + last_end, "dur": last_end - t0s, "scenes": run_scenes})
        return runs

    def _meta(self, d: Path, plan: dict) -> dict:
        """scenes/meta.json for the staged pages, as iso/prep.py writes it (chapter titles from outline.json, HUD chip, mood)."""
        spec = importlib.util.spec_from_file_location("m2m_iso_prep", ISO / "prep.py")
        prep = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(prep)
        outline = _load(d / "outline.json", {}) or {}
        over = _load(d / "iso.json", {}) or {}
        moods = _load(d / "scenes" / "moods.json", {}) or {}
        by = {c["stem"]: c for c in plan["chapters"]}
        chapters = {}
        for r in plan["runs"]:
            c = by[r["stem"]]
            m = re.match(r"^\s*((?:ACT|PART|CHAPTER)\s+\w+|INTERLUDE)\s*[—–-]\s*", c["section"], re.I)
            title = re.sub(r"^(interlude|act \w+)\s*[—–-]\s*", "", c["title"], flags=re.I).strip()
            if not title:
                t = next((s for s in r["scenes"] if s.get("type") == "title"), None)
                title = str(t.get("prompt", "")) if t else r["stem"].upper()
            chapters[r["name"]] = {"no": r["n"], "chapter": title.upper(), "section": m.group(1).upper() if m else "",
                                   "mood": moods.get(r["stem"], ""), "dur": round(r["dur"], 3),
                                   **(over.get("chapters", {}).get(r["stem"], {}))}
        title = outline.get("title", d.name)
        return {"video": d.name, "title": title, "file": over.get("file") or prep.case_file(title),
                "hero": over.get("hero", "#E5A93B"), "chapters": chapters}

    def _stage(self, d: Path, out: Path, plan: dict) -> Path:
        """direction/iso-stage: symlinks to everything in iso/ except scenes/ and media/, plus its own scenes/ (the runs +
        meta.json) and media/live/ (this video's photo cards, linked). Rebuilt on every call; iso/ itself is never written."""
        st = out / "iso-stage"
        shutil.rmtree(st, ignore_errors=True)
        (st / "scenes").mkdir(parents=True)
        for p in ISO.iterdir():
            if p.name not in ("scenes", "media", "__pycache__", "sfx", "events"):
                (st / p.name).symlink_to(p)
        live = st / "media" / "live"
        live.mkdir(parents=True)
        keep = []
        for ph in _load(d / "media" / "photos.json", []) or []:
            f = d / "media" / str(ph.get("file", ""))
            if ph.get("file") and f.is_file() and ph.get("scene_ids"):
                (live / ph["file"]).parent.mkdir(parents=True, exist_ok=True)
                (live / ph["file"]).symlink_to(f)
                keep.append(ph)
        (live / "photos.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))
        for r in plan["runs"]:
            (st / "scenes" / f"{r['name']}.json").write_text(json.dumps(r["scenes"], ensure_ascii=False))
        (st / "scenes" / "meta.json").write_text(json.dumps(self._meta(d, plan), ensure_ascii=False, indent=1))
        return st

    def timeline(self, d: Path, out: Path, rules: dict, hook: bool = True, log=print) -> dict:
        """Timing for the direction pack. Real when the video is narrated and timed (scenes/chNN.json + state.chapter_starts):
        those scenes are drawn as they are. Otherwise estimated from script/chNN.md at rules long.wpm_now, and the scenes
        are the ones written to direction/scenes/chNN.json (ch01 = the whole cold open; other chapters: the key scenes
        and whatever runs of scenes around them the director chose).

        Key scene cues (brief key_scenes[].at), for this channel:
          "ch03:ch03_s004"   a scene by its id (the short forms "ch03:s004" and "ch03:4" work too); "+2.5" after it
                             moves the frame 2.5 s into the scene (default: 2 s in, or 60% of a shorter scene)
          "ch03@12.5"        12.5 s into chapter 3
          "a phrase"         at least 2 words of the narration, any case, unique in the script: the frame is a
                             little after that word is spoken
          123.4              seconds into the film"""
        plan = self._plan(d, rules, log)
        runs, words, chapters = plan["runs"], plan["words"], plan["chapters"]
        hook_run = next(r for r in runs if r["name"] == "ch01")
        hook_end = round(hook_run["t1"], 2)
        by_n = {c["n"]: c for c in chapters}

        def in_run(t: float, what: str) -> float:
            if not any(r["t0"] - 1e-6 <= t <= r["t1"] + 1e-6 for r in runs):
                where = next((c["stem"] for c in reversed(chapters) if c["start"] <= t), "ch01")
                raise SystemExit(f"key scene {what!r} falls at {t:.0f} s ({where}) where no scene is directed: write it into "
                                 f"direction/scenes/{where}.json (text = its exact narration words)")
            return t

        def cue(v) -> float:
            if isinstance(v, (int, float)) or re.fullmatch(r"\d+(\.\d+)?", str(v).strip()):
                return in_run(float(v), v)
            v = str(v).strip()
            m = re.fullmatch(r"ch(\d+)@(\d+(?:\.\d+)?)", v)
            if m and int(m.group(1)) in by_n:
                return in_run(by_n[int(m.group(1))]["start"] + float(m.group(2)), v)
            m = re.fullmatch(r"ch(\d+)[:#]\s*(\S+?)(?:\+(\d+(?:\.\d+)?))?", v)
            if m:
                n, ident, off = int(m.group(1)), m.group(2), m.group(3)
                cand = [(r, s) for r in runs if r["n"] == n for s in r["scenes"]]
                num = re.sub(r"^s", "", ident)
                hit = [(r, s) for r, s in cand if s.get("id") == ident or s.get("id") == f"ch{n:02d}_{ident}"
                       or (num.isdigit() and re.search(r"_s0*(\d+)$", str(s.get("id"))) and int(re.search(r"_s0*(\d+)$", s["id"]).group(1)) == int(num))]
                if not hit:
                    raise SystemExit(f"key scene {v!r}: no scene {ident!r} in chapter ch{n:02d}; known: "
                                     + ", ".join(str(s.get('id')) for _, s in cand[:12]) + (" ..." if len(cand) > 12 else ""))
                r, s = hit[0]
                return in_run(r["t0"] + s["start"] + (float(off) if off else min(2.0, s["dur"] * .6)), v)
            want = [_norm(w) for w in v.split() if _norm(w)]
            if len(want) < 2:
                raise SystemExit(f"key scene {v!r}: a cue is 'chNN:<scene id>', 'chNN@seconds', seconds, or at least 2 words of the narration")
            keys = [w[0] for w in words]
            at = [i for i in range(len(keys) - len(want) + 1) if keys[i:i + len(want)] == want]
            if len(at) != 1:
                raise SystemExit(f"key scene phrase {v!r}: " + ("not found in the narration" if not at else
                                 f"found {len(at)} times: add more words so it is unique"))
            return in_run(words[at[0]][1] + .6, v)

        events = sorted({round(r["t0"] + s["start"], 2) for r in runs for s in r["scenes"] if s.get("type") != "terrain"})
        auto = [(round(r["t0"] + s["start"] + min(3.0, s["dur"] * .7), 2), f"{s.get('type')} {s.get('id')}")
                for r in runs if r["n"] != 1 for s in r["scenes"] if s.get("type") in _RICH]
        if not auto:
            auto = [(round(r["t0"] + s["start"] + min(3.0, s["dur"] * .7), 2), f"{s.get('type')} {s.get('id')}")
                    for r in runs if r["n"] != 1 for s in r["scenes"] if s.get("type") not in ("title", "terrain")]
        stage = self._stage(d, out, plan)
        a1 = d / "audio" / "ch01.wav"
        full = next((p for p in (d / "final_iso.mp4",) if p.exists()), None) if plan["timing"] == "real" else None
        cfg = ((__import__("yaml").safe_load((ROOT / "config.yaml").read_text())) or {}).get("tts") or {}
        key = hashlib.sha256(json.dumps([hook_run["scenes"], (stage / "scenes" / "meta.json").read_text(),
                                         plan["timing"]], sort_keys=True).encode()).hexdigest()[:16]
        notes = list(plan["notes"])
        if plan["timing"] == "real":
            notes.append("Timing is real: the finished narration and the scenes as rendered.")
        return {"timing": plan["timing"], "seconds": plan["seconds"], "hook_end": hook_end, "events": events, "cue": cue,
                "auto_keys": auto, "hook_audio": a1 if plan["timing"] == "real" and a1.exists() else None,
                "full_video": full, "voice": {"voice": cfg.get("kokoro_voice"), "speed": cfg.get("kokoro_speed")},
                "notes": notes, "key": key,
                "state": {"stage": str(stage), "runs": [{"name": r["name"], "t0": r["t0"], "t1": r["t1"]} for r in runs]}}

    @staticmethod
    def _run_at(state: dict, t: float) -> dict:
        runs = state["runs"]
        hit = [r for r in runs if r["t0"] - 1e-6 <= t <= r["t1"] + 1e-6]
        return hit[0] if hit else min(runs, key=lambda r: min(abs(t - r["t0"]), abs(t - r["t1"])))

    def render_stills(self, d: Path, state, times: list[float], outdir: Path) -> dict:
        """One frame per film time: the time maps to its chapter page (?ch=) and a time local to it."""
        by: dict[str, list] = {}
        for t in times:
            r = self._run_at(state, t)
            by.setdefault(r["name"], []).append((t, min(max(0.0, t - r["t0"]), max(0.0, r["t1"] - r["t0"] - .05))))
        made = {}
        for name, items in by.items():
            ts = [f"{lt:.2f}" for _, lt in items]
            subprocess.run(["node", "core/render/still.mjs", state["stage"], *ts, "--q", f"ch={name}", "--out", str(outdir),
                            "--prefix", f"raw_{name}_"], cwd=LIB, check=True, stdout=subprocess.DEVNULL)
            for (t, _), x in zip(items, ts):
                made[t] = outdir / f"raw_{name}_{x}.jpg"
        return made

    def render_clip(self, d: Path, state, t0: float, t1: float, out: Path):
        """Silent mp4 of [t0, t1): the iso page renders a whole chapter page, so that page is rendered and trimmed."""
        r = self._run_at(state, t0)
        if t1 > r["t1"] + .5:
            raise SystemExit(f"render_clip {t0:.0f}-{t1:.0f} s spans more than one scene run ({r['name']} ends at {r['t1']:.0f} s)")
        raw = out.with_name(out.stem + f".{r['name']}.run.mp4")
        subprocess.run(["node", "core/render/video.mjs", state["stage"], "--fps", "24", "--workers", os.environ.get("WORKERS", "2"),
                        "--q", f"ch={r['name']}", "--out", str(raw)], cwd=LIB, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t0 - r['t0']):.3f}", "-i", str(raw), "-t", f"{t1 - t0:.3f}",
                        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out)], check=True)
        raw.unlink(missing_ok=True)
        raw.with_name(raw.name + ".lock").unlink(missing_ok=True)

    # --- production ---------------------------------------------------------------------------
    def look(self, d: Path) -> str:
        """'iso' (Isometric renderer, ai-startups on) unless the video was already built in the old Halftone Dossier."""
        return "dossier" if (d / "dossier").is_dir() and not (d / "iso").is_dir() else "iso"

    def has_llm_files(self, d: Path) -> bool:
        try:
            n = len(json.loads((d / "outline.json").read_text())["chapters"])
        except Exception:
            return False
        return all((d / "scenes" / f"ch{i:02d}.json").exists() for i in range(1, n + 1)) and (d / "package.json").exists()

    def script_job(self, vid: str, d: Path) -> dict:
        return claude(
            f"Mark2Market video `{vid}`: the topic gate is approved (state.json `topic`, and `topic-proposals.json` "
            f"`chosen`). Research it and write the full script to {REL}/scripts/{vid}.md following "
            "docs/mark2market-production-standard.md and the existing scripts in that folder (35–40 min, acts, "
            "[VERIFY] on every fact Shubham must check). Log the pick in docs/topic-log.md. Then run "
            f"`.venv/bin/python run.py import {vid} {REL}/scripts/{vid}.md`. Stop there: the script "
            "gate goes to Shubham.", f"script for {vid}")

    def draft_job(self, vid: str, d: Path) -> dict:
        if self.has_llm_files(d):
            return cmd([PY, "run.py", "go", vid], f"draft render of {vid}")
        return claude(
            f"Mark2Market video `{vid}`: the script gate is approved. Run `.venv/bin/python run.py go {vid}`. "
            "When it stops for a missing LLM file, write it (scenes/chNN.json per prompts/scenes.md for every "
            "chapter; package.json per prompts/package.md) and run `go` again, until the render and package "
            "stages are done. Don't run the iso build.sh: the draft gate goes to Shubham first.",
            f"draft render of {vid}")

    def final_job(self, vid: str, d: Path) -> dict:
        look = self.look(d)
        return cmd(["sh", f"{REL}/{look}/build.sh", vid], f"{look} build of {vid}", remote_ok=True)

    def short_job(self, vid: str, d: Path, short_id: str) -> dict:
        # native vertical Short (short_build.py, iso/vertical.js): on the server it queues the Chatterbox narration, then
        # lints and queues its own render:short job for the GCP / RunPod worker; the entry it registers is never approved
        return cmd([PY, f"{REL}/short_build.py", str(d.relative_to(ROOT)), short_id], f"native Short {short_id} of {vid}")

    def rerender_job(self, vid: str, d: Path, chapters: list[str]) -> tuple[dict, str]:
        chs = [c.lower() for c in chapters if c.lower().startswith("ch") and c[2:].isdigit()]
        if not chs:
            raise ValueError("name the chapters, e.g. ch05 ch07")
        look = self.look(d)
        for c in chs:
            (d / look / f"{c}.mp4").unlink(missing_ok=True)
        return (cmd(["sh", f"{REL}/{look}/build.sh", vid, *chs], f"re-render {vid} {' '.join(chs)}", remote_ok=True),
                " ".join(chs))

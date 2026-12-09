#!/usr/bin/env python3
"""Copy one video's timed scenes into the iso renderer and write the per-video chapter meta.

Usage (from anywhere): python3 channels/mark2market/iso/prep.py <video_id>
Writes channels/mark2market/iso/scenes/chNN.json (copies) and scenes/meta.json:
  {"video": id, "title": ..., "hero": "#E5A93B", "chapters": {"ch03": {"no": 3, "chapter": "WHY SOFTWARE USED TO PRINT MONEY",
   "section": "ACT 1", "mood": "curious", "dur": 149.62}, ...}}
Chapter titles come from the video's own outline.json (fallback: the chapter's title scene); "dur" is the gap to the next
chapter start in state.json (the narration WAV length for the last chapter), so the picture of every chapter is exactly as
long as its slot in the soundtrack and the chapters concat in sync.
Also stages the video's photo cards (videos/<id>/media/photos.json + files) into iso/media/live/ (see README "Images").
Optional per-video overrides: channels/mark2market/videos/<id>/iso.json, e.g. {"file": "CASE FILE: AI'S MONEY PROBLEM", "hero": "#F4B626", "chapters": {"ch04": {"chapter": "..."}}}
"""
import json, re, shutil, sys, wave
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parents[2]


def wav_dur(p: Path) -> float:
    try:
        with wave.open(str(p)) as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0


def main(vid: str):
    V = ROOT / "channels" / "mark2market" / "videos" / vid
    src = V / "scenes"
    stems = sorted(p.stem for p in src.glob("ch??.json"))
    if not stems:
        sys.exit(f"no scenes in {src}")
    out = D / "scenes"
    out.mkdir(exist_ok=True)
    for old in out.glob("ch??.json"):
        old.unlink()
    for st in stems:
        shutil.copy(src / f"{st}.json", out / f"{st}.json")
    outline = json.loads((V / "outline.json").read_text()) if (V / "outline.json").exists() else {}
    state = json.loads((V / "state.json").read_text()) if (V / "state.json").exists() else {}
    moods = json.loads((src / "moods.json").read_text()) if (src / "moods.json").exists() else {}
    over = json.loads((V / "iso.json").read_text()) if (V / "iso.json").exists() else {}
    starts = state.get("chapter_starts", {})
    byno = {int(c.get("n", k + 1)): c for k, c in enumerate(outline.get("chapters", []))}
    chapters = {}
    for k, st in enumerate(stems):
        no = int(st[2:])
        S = json.loads((src / f"{st}.json").read_text())
        last = S[-1]["start"] + S[-1]["dur"]
        c = byno.get(no, {})
        sec = str(c.get("section", ""))
        # "ACT 1 — WHY SOFTWARE USED TO PRINT MONEY" -> section "ACT 1", title from outline "title"
        m = re.match(r"^\s*((?:ACT|PART|CHAPTER)\s+\w+|INTERLUDE)\s*[—–-]\s*", sec, re.I)
        section = m.group(1).upper() if m else ""
        title = str(c.get("title") or "").strip()
        title = re.sub(r"^(interlude|act \w+)\s*[—–-]\s*", "", title, flags=re.I)
        if not title:
            t = next((s for s in S if s["type"] == "title"), None)
            title = str(t.get("prompt", "")) if t else st.upper()
        if st in starts and k + 1 < len(stems) and stems[k + 1] in starts:
            dur = starts[stems[k + 1]] - starts[st]
        else:
            dur = wav_dur(V / "audio" / f"{st}.wav") or last
        dur = max(dur, last)
        chapters[st] = {"no": no, "chapter": title.upper(), "section": section, "mood": moods.get(st, ""), "dur": round(dur, 3)}
        chapters[st].update(over.get("chapters", {}).get(st, {}))
    title = outline.get("title", vid)
    meta = {"video": vid, "title": title, "file": over.get("file") or case_file(title), "hero": over.get("hero", "#E5A93B"), "chapters": chapters}
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    nmed = stage_media(V)
    print(f"iso prep: {vid}: {len(stems)} chapters, {nmed} images -> {out}")


def stage_media(V: Path) -> int:
    """Stage the video's photo cards for the renderer: videos/<id>/media/photos.json and the files it names (ai/..., photos/...)
    are copied to iso/media/live/, replacing the previous video's. No photos.json = an empty folder = no cards."""
    live = D / "media" / "live"
    if live.exists():
        shutil.rmtree(live)
    live.mkdir(parents=True)
    src = V / "media" / "photos.json"
    if not src.exists():
        return 0
    P = json.loads(src.read_text())
    keep = []
    for p in P:
        f = V / "media" / str(p.get("file", ""))
        if not p.get("file") or not f.is_file() or not p.get("scene_ids"):
            if p.get("scene_ids"):
                print(f"iso prep: media file missing, skipped: {f}")
            continue
        (live / p["file"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, live / p["file"])
        keep.append(p)
    (live / "photos.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))
    return len(keep)


def case_file(title, limit=30):
    """HUD file chip 'CASE FILE: <SHORT TITLE>' (Dossier HUD): the title without its bracketed tail, cut at a word
    boundary. Override with "file" in videos/<id>/iso.json."""
    t = re.sub(r"\s*[\(\[].*$", "", str(title)).strip().upper()
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0].rstrip(" ,:;-")
        while re.search(r"\s(ON|OF|THE|TO|A|AN|AND|FOR|IN|WITH|YOU)$", t):
            t = t.rsplit(" ", 1)[0]
    return "CASE FILE: " + t


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: prep.py <video_id>")
    main(sys.argv[1])

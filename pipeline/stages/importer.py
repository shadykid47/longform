"""Import a finished script (written in chat / the Claude project) instead of running research/outline/script.

Script format: `## [SECTION NAME] (mm:ss)` headings; narration lines start with `NARRATION:`
(continuation lines until the next tag belong to it); visual directions are bracketed lines such as
`[ON SCREEN: ...]`, `[VISUAL: ...]`, `[CHART: ...]`, `[ON-SCREEN TEXT: ...]`.

Each section becomes one chapter: script/chNN.md (narration only, what the voice reads),
script/chNN.beats.json (visual directions anchored to the word they precede), outline.json.
"""
import json, re
from pathlib import Path
from pipeline.core import Video

TAG = re.compile(r"^\[(ON SCREEN|VISUAL|CHART|ON-SCREEN TEXT|RE-HOOK)\s*:?\s*(.*?)\]?\s*$", re.I)
DROP = re.compile(r"\s*\[(VERIFY|RE-HOOK)\]\s*", re.I)


def _parse_section(body: str):
    narration, beats, words = [], [], 0
    in_narr = False
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line == "---":
            in_narr = False if line == "---" else in_narr
            continue
        m = TAG.match(line)
        if m:
            in_narr = False
            kind = m.group(1).upper()
            if kind == "RE-HOOK":  # kept as a sound cue (render plays a low hit or riser here)
                beats.append({"word": words, "kind": "RE-HOOK", "direction": ""})
            elif m.group(2):
                beats.append({"word": words, "kind": kind, "direction": m.group(2).strip()})
            continue
        if line.upper().startswith("NARRATION:"):
            in_narr = True
            line = line.split(":", 1)[1].strip()
        if in_narr:
            for hm in re.finditer(r"\[RE-HOOK\]", line, re.I):  # inline marker: cue at the word it precedes
                beats.append({"word": words + len(DROP.sub(" ", line[:hm.start()]).split()), "kind": "RE-HOOK",
                              "direction": ""})
            line = DROP.sub(" ", line).strip()
            if line:
                narration.append(line)
                words += len(line.split())
    return "\n\n".join(narration), beats


def import_script(v: Video, script_path: str, max_chapters: int | None = None):
    text = Path(script_path).expanduser().read_text()
    title = re.search(r"^# (.+)$", text, re.M)
    parts = re.split(r"^## \[(.+?)\].*$", text, flags=re.M)
    chapters = []
    for i in range(1, len(parts), 2):
        name, body = parts[i].strip(), parts[i + 1]
        narration, beats = _parse_section(body)
        if not narration:
            continue
        n = len(chapters) + 1
        stem = f"ch{n:02d}"
        v.path("script", stem + ".md").write_text(narration + "\n")
        v.write_json(f"script/{stem}.beats.json", beats)
        chapters.append({"n": n, "title": re.sub(r"^ACT \d+\s*[—-]\s*", "", name).strip().capitalize(),
                         "section": name, "words": len(narration.split())})
        if max_chapters and len(chapters) >= max_chapters:
            break
    v.write_json("outline.json", {"title": title.group(1).strip() if title else v.id, "chapters": chapters})
    v.state["topic"] = title.group(1).strip() if title else v.id
    v.state["imported_from"] = str(script_path)
    for st in ("research", "outline", "script"):
        v.mark_done(st)
    v.log(f"imported {len(chapters)} chapters, {sum(c['words'] for c in chapters)} words")
    from pipeline import gates  # an imported script means its topic was chosen; the script gate opens for Telegram review
    if gates.status("m2m", v.id, "topic") != "approved":
        gates.approve("m2m", v.id, "topic", "import")
    return chapters

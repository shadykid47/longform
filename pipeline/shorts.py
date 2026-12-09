"""One Shorts/Reels manifest for every channel: <video folder>/shorts/shorts.json.

  {
    "related_video": "https://youtu.be/<long video id>",        # Studio "related video" for every Short
    "settings": {"made_for_kids": false, "paid_promotion": false, "ai_disclosure": false, "category": "..."},
    "shorts": [{
      "id": "otrar",                         # stable id; file defaults to <id>.mp4
      "file": "otrar.mp4",                   # in shorts/ (YouTube cut); "reel_file" for an IG/FB-sized cut if separate
      "lane": "cut" | "radar",               # cut from the long video, or a native radar Short (videos/_radar)
      "title": "...", "card_title": "LINE ONE|LINE TWO",   # card_title: on-screen text ("|" = line break)
      "hook": "...",                         # first line spoken/shown; must differ from every other Short's
      "description": "...", "ig_caption": "...",
      "cut": {"start": 397.6, "end": 438.5} | {"start_cue": "text", "end_cue": "text", "tail": 1.0},
      "platforms": ["youtube", "instagram", "facebook"],
      "schedule_ist": "YYYY-MM-DD HH:MM",
      "approved": false, "approved_via": "", "youtube_id": "", "status": "", ...
    }]
  }

Approval is only ever set by the Telegram bot on Shubham's tap. Older Fallen Crowns folders kept a bare list in
<video>/shorts.json with start/end cues; load() reads that too and migrate() rewrites it in this format.
Radar Shorts (no long video) live in channels/<slug>/videos/_radar/shorts/shorts.json.
"""
from __future__ import annotations

import json
from pathlib import Path

RADAR = "_radar"


def path(vdir: Path) -> Path:
    return vdir / "shorts" / "shorts.json"


def _from_legacy(items: list) -> dict:
    out = []
    for s in items:
        out.append({"id": s["id"], "file": f"{s['id']}.mp4", "reel_file": f"{s['id']}_reel.mp4", "lane": "cut",
                    "title": s["title"].replace("|", " ").title(), "card_title": s["title"],
                    "cut": {"start_cue": s["start"], "end_cue": s["end"], **({"tail": s["tail"]} if "tail" in s else {})},
                    "platforms": ["youtube", "instagram", "facebook"], "approved": False})
    return {"related_video": "", "settings": {}, "shorts": out}


def load(vdir: Path) -> dict:
    p = path(vdir)
    if p.exists():
        d = json.loads(p.read_text())
    elif (vdir / "shorts.json").exists() and isinstance(json.loads((vdir / "shorts.json").read_text()), list):
        d = _from_legacy(json.loads((vdir / "shorts.json").read_text()))
    else:
        return {"related_video": "", "settings": {}, "shorts": []}
    for i, s in enumerate(d.get("shorts", [])):
        s.setdefault("id", Path(s.get("file", f"short{i + 1}.mp4")).stem)
        s.setdefault("file", f"{s['id']}.mp4")
        s.setdefault("lane", "radar" if vdir.name == RADAR else "cut")
        s.setdefault("platforms", ["youtube", "instagram", "facebook"])
    return d


def save(vdir: Path, data: dict):
    p = path(vdir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def migrate(vdir: Path) -> bool:
    """Rewrite a legacy <video>/shorts.json list as shorts/shorts.json. Keeps the old file as shorts.legacy.json."""
    old = vdir / "shorts.json"
    if path(vdir).exists() or not old.exists() or not isinstance(json.loads(old.read_text()), list):
        return False
    save(vdir, _from_legacy(json.loads(old.read_text())))
    old.rename(vdir / "shorts.legacy.json")
    return True


def pending(vdir: Path) -> list[tuple[int, dict]]:
    """Rendered Shorts still waiting for approval (not withdrawn)."""
    d = load(vdir)
    return [(i, s) for i, s in enumerate(d["shorts"])
            if not s.get("approved") and s.get("status") != "withdrawn" and (vdir / "shorts" / s["file"]).exists()]

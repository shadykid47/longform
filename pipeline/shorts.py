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
      "stills": [{"at": 0.0, "dur": 2.6, "prompt": "one sentence, what the picture shows"}],   # optional Antigravity 9:16 stills
      "cut": {"start": 397.6, "end": 438.5} | {"start_cue": "text", "end_cue": "text", "tail": 1.0},
      "platforms": ["youtube", "instagram", "facebook"],
      "schedule_ist": "YYYY-MM-DD HH:MM",
      "approved": false, "approved_via": "", "youtube_id": "", "status": "", ...
    }]
  }

`stills` (optional): full-frame Antigravity pictures (tools/agy_image.py) shown over the cut at `at` seconds into the Short for
`dur` seconds, with a slow push-in. Prompt = one sentence, subject only: the channel style suffix (STILL_STYLE) is added in
code; no text, no real people's likeness. Generated 9:16 into shorts/<id>_stills/ (cached); a failed generation is logged
and that beat keeps the plain cut. See stills() / still_filter().

Approval is only ever set by the Telegram bot on Shubham's tap. Older Fallen Crowns folders kept a bare list in
<video>/shorts.json with start/end cues; load() reads that too and migrate() rewrites it in this format.
Radar Shorts (no long video) live in channels/<slug>/videos/_radar/shorts/shorts.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

STILL_STYLE = {
    "fallen-crowns": ("hand-inked 19th-century engraving, sepia brown ink cross-hatching on plain aged parchment, no colour except "
                      "muted oxblood red on some fabric, no border, no frame, no text, no lettering, vertical composition, "
                      "subject centred with plain empty paper around it"),
    "mark2market": ("clean isometric infographic illustration, 30 degree isometric view, flat paper-cream background, navy ink outlines, "
                    "bold yellow and red accents, halftone shading, simple solid blocks, no cobalt blue, no text, no letters, "
                    "no numbers, no logos, vertical composition"),
}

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


def stills(vdir: Path, short_id: str, specs: list, channel: str, aspect: str = "9:16") -> list[dict]:
    """Generate the Short's Antigravity stills (cached in shorts/<id>_stills/sN.png). Returns [{file, at, dur}] for the ones
    that exist; a failed generation is logged and skipped so the beat keeps the plain cut."""
    out, folder = [], Path(vdir) / "shorts" / f"{short_id}_stills"
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    for i, sp in enumerate(specs or [], 1):
        f = folder / f"s{i}.png"
        if not f.exists():
            try:
                from agy_image import generate
                generate(f, f"{sp['prompt'].rstrip('. ')}. Style: {STILL_STYLE[channel]}", aspect=aspect)
            except Exception as e:  # RuntimeError on quota/no image, or timeout/sign-in: keep the plain cut, no retry loop
                quota = "429" in str(e) or "ResourceExhausted" in str(e) or "quota" in str(e).lower()
                print(f"{short_id} still {i}: {'agy quota' if quota else 'agy failed'} ({str(e)[:200]}); keeping the cut for that beat")
                if quota:
                    break   # quota is out for every remaining still too
                continue
        out.append({"file": str(f), "at": float(sp.get("at", 0)), "dur": float(sp.get("dur", 2.5))})
    return out


def still_filter(first_input: int, items: list[dict], last: str, fps: int, W: int = 1080, H: int = 1920) -> tuple[list[str], list[str], str]:
    """ffmpeg pieces to overlay stills on label `last`: (input args, filter_complex parts, new last label).
    Each still is pushed in slowly (zoompan, 1.0 -> ~1.1) and shown only between at and at+dur."""
    args, parts = [], []
    for k, it in enumerate(items):
        n, idx = max(int(it["dur"] * fps), 2), first_input + k
        args += ["-i", it["file"]]
        parts.append(f"[{idx}:v]scale={W * 2}:{H * 2},zoompan=z='1+0.1*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={fps},"
                     f"setsar=1,format=yuva420p,setpts=PTS+{it['at']:.3f}/TB[st{k}]")
        parts.append(f"[{last}][st{k}]overlay=0:0:eof_action=pass:enable='between(t,{it['at']:.3f},{it['at'] + it['dur']:.3f})'[so{k}]")
        last = f"so{k}"
    return args, parts, last

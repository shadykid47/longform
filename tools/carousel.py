#!/usr/bin/env python3
"""Instagram/Facebook carousel from a finished long video: its chart and stat scenes as 1080x1350 slides.

  .venv/bin/python tools/carousel.py channels/mark2market/videos/<id> [--max 7] [--title "Cover line"]

Picks chart/stat scenes from scenes/chNN.json (absolute time = state.chapter_starts + scene start), grabs the frame near
the end of each scene's animation from the finished cut, and sets it on a paper card with the narration line as the
caption. Slide 1 is a cover (the title), the last slide points to the full video. Writes <video>/carousel/NN.jpg and
prints a queue.json snippet (kind carousel, approved false). Mark2Market inks; other channels pass --paper/--ink.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FONTS = ROOT / "channels" / "mark2market" / "iso" / "fonts"
W, H = 1080, 1350


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def scenes(vdir: Path) -> list[dict]:
    starts = json.loads((vdir / "state.json").read_text()).get("chapter_starts", {})
    out = []
    for f in sorted((vdir / "scenes").glob("ch*.json")):
        off = starts.get(f.stem)
        if off is None:
            continue
        for s in json.loads(f.read_text()):
            if s.get("type") in ("chart", "stat"):
                out.append({**s, "at": off + s["start"] + 0.85 * s["dur"]})
    return out


def frame(video: Path, t: float, out: Path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "2", str(out)],
                   check=True)


def card(lines_top: str, img: Path | None, caption: str, paper, ink, accent, out: Path, big=False):
    im = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(im)
    y = 90
    f_top = font("ArchivoBlack-Regular.ttf", 76 if big else 46)
    for ln in textwrap.wrap(lines_top, 18 if big else 30):
        d.text((70, y), ln, font=f_top, fill=ink)
        y += 90 if big else 58
    if lines_top.strip() or not img:
        d.rectangle([70, y + 14, 250, y + 22], fill=accent)
    if img:
        pic = Image.open(img).convert("RGB")
        pic = pic.resize((W - 80, int((W - 80) * pic.height / pic.width)))
        top = max(y + 60, 360) if lines_top.strip() else 200
        im.paste(pic, (40, top))
        d.rectangle([40, top, W - 41, top + pic.height], outline=ink, width=4)
        y = top + pic.height + 50
    f_cap = font("Manrope-SemiBold.ttf", 40)
    for ln in textwrap.wrap(caption, 44)[:5]:
        d.text((70, y), ln, font=f_cap, fill=ink)
        y += 54
    d.text((70, H - 90), "MARK2MARKET", font=font("Oswald-Bold.ttf", 34), fill=accent)
    im.save(out, quality=92)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dir")
    ap.add_argument("--max", type=int, default=7)
    ap.add_argument("--title", default="")
    ap.add_argument("--paper", default="#f0e6cf")
    ap.add_argument("--ink", default="#14213d")
    ap.add_argument("--accent", default="#d5342a")
    a = ap.parse_args()
    vdir = Path(a.video_dir).resolve()
    from pipeline.core import finished_cut
    sys.path.insert(0, str(ROOT / "tools"))
    import archive
    archive.ensure_final(vdir.parent.parent.name, vdir.name)   # no-op unless archived to Drive
    video = finished_cut(vdir) or vdir / "final.mp4"
    pk = json.loads((vdir / "package.json").read_text()) if (vdir / "package.json").exists() else {}
    title = a.title or pk.get("title") or vdir.name
    picks = scenes(vdir)
    if not picks:
        sys.exit("no chart/stat scenes with chapter_starts; nothing to make")
    step = max(1, len(picks) // a.max)
    picks = picks[::step][:a.max]
    out = vdir / "carousel"
    out.mkdir(exist_ok=True)
    files = []
    card(title, None, "Swipe for the numbers.", a.paper, a.ink, a.accent, out / "00.jpg", big=True)
    files.append(out / "00.jpg")
    for i, s in enumerate(picks, 1):
        raw = out / f"raw_{i:02d}.jpg"
        frame(video, s["at"], raw)
        card(s.get("prompt") or "", raw, s["text"], a.paper, a.ink, a.accent, out / f"{i:02d}.jpg")
        raw.unlink()
        files.append(out / f"{i:02d}.jpg")
    n = len(files)
    card("The full story", None, "The full documentary is on our YouTube channel: Mark2Market. Link in bio.",
         a.paper, a.ink, a.accent, out / f"{n:02d}.jpg", big=True)
    files.append(out / f"{n:02d}.jpg")
    chan = vdir.parents[1]
    print(f"{len(files)} slides in {out.relative_to(ROOT)}")
    print(json.dumps({"id": f"{vdir.name}-carousel", "video": vdir.name, "kind": "carousel",
                      "files": [str(f.relative_to(chan)) for f in files[:10]], "caption": "",
                      "targets": ["instagram", "facebook"], "approved": False, "publish_at": ""}, indent=1))


if __name__ == "__main__":
    main()

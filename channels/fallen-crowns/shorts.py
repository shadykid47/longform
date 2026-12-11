#!/usr/bin/env python3
"""Fallen Crowns Shorts and Reels: vertical cuts of a finished film (kind "cut").

Native Shorts (own narration, own vertical scene file, rendered by the map renderer) are made by short_build.py instead:
  .venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<id> <short-id> [--check] [--stills] [--force]

  .venv/bin/python channels/fallen-crowns/shorts.py channels/fallen-crowns/videos/<id> [--only id[,id]]

Reads the shared Shorts manifest shorts/shorts.json (pipeline/shorts.py): each Short's card_title ("|" breaks the line)
and cut.start_cue / cut.end_cue (cues as in scenes.json). A legacy bare list in <video>/shorts.json still works. Cuts each one from final.mp4, reframes it to 1080x1920 (the centre
1440x1080 of the picture, scaled to 1080x810, on a parchment card with the title above and the channel below) and writes
  shorts/<id>.mp4        for YouTube Shorts (high bitrate)
  shorts/<id>_reel.mp4   for Instagram Reels, kept under 10 MB (Chrome upload limit)
Optional manifest field "stills": [{"at": s, "dur": s, "prompt": "..."}]: Antigravity 9:16 engravings shown full frame over the cut
(pipeline/shorts.py stills()); a failed generation keeps the plain cut.
"""
import os
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import importlib.util as _u
_sp = _u.spec_from_file_location("fcbuild", HERE / "build.py"); B = _u.module_from_spec(_sp); _sp.loader.exec_module(B)

FONTS = HERE / "style" / "fonts"
PAPER, INK, OX, GOLD = (232, 217, 181), (43, 33, 24), (122, 31, 31), (168, 132, 58)
VW, VH, PW, PH, PY = 1080, 1920, 1080, 810, 520   # picture box inside the vertical frame


def card(title, out, footer="the full documentary is on the channel"):
    rng = np.random.default_rng(7)
    a = np.zeros((VH, VW, 3), np.float32) + PAPER
    a += rng.normal(0, 6, (VH, VW, 1))
    yy, xx = np.mgrid[0:VH, 0:VW]; v = ((xx - VW / 2) / VW) ** 2 + ((yy - VH / 2) / VH) ** 2
    a *= (1 - .55 * v)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6))
    d = ImageDraw.Draw(im)
    cz = ImageFont.truetype(str(FONTS / "Cinzel.ttf"), 64); small = ImageFont.truetype(str(FONTS / "Cinzel.ttf"), 30)
    fell = ImageFont.truetype(str(FONTS / "IMFell-Italic.ttf"), 38)
    lines = title.split("|"); y = 250 - 40 * (len(lines) - 1)
    for ln in lines:
        w = d.textlength(ln, font=cz); d.text(((VW - w) / 2, y), ln, font=cz, fill=INK); y += 84
    d.line([(VW / 2 - 200, y + 6), (VW / 2 + 200, y + 6)], fill=OX, width=3)
    for x in (VW / 2 - 200, VW / 2 + 200):
        d.polygon([(x, y - 2), (x + 8, y + 6), (x, y + 14), (x - 8, y + 6)], fill=GOLD)
    d.rectangle([20, PY - 8, VW - 21, PY + PH + 7], outline=INK, width=3)
    t = "FALLEN CROWNS"; w = d.textlength(t, font=small); d.text(((VW - w) / 2, 1480), t, font=small, fill=OX)
    t = footer; w = d.textlength(t, font=fell); d.text(((VW - w) / 2, 1540), t, font=fell, fill=INK)
    im.save(out)


def main():
    d = Path(sys.argv[1]).resolve()
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None  # --only id[,id]
    sys.path.insert(0, str(HERE.parents[1]))
    from pipeline import shorts as manifest
    specs = [{"id": s["id"], "title": s.get("card_title") or s["title"], "start": s["cut"]["start_cue"],
              "end": s["cut"]["end_cue"], "lane": s.get("lane", "cut"), **({"tail": s["cut"]["tail"]} if "tail" in s["cut"] else {}), "stills": s.get("stills") or []}
             for s in manifest.load(d)["shorts"] if s.get("status") != "withdrawn" and "start_cue" in s.get("cut", {})
             and (only is None or s["id"] in only)]
    if only and not specs:
        sys.exit(f"--only {','.join(sorted(only))}: no matching Short in the manifest")
    raw = [w for w in B.script_text(d / "narration.txt").split() if B.norm(w)]
    heard = json.loads((d / "words.json").read_text())
    times, _ = B.align(raw, heard)
    cue = B.Cues(raw, times, B.duration(d / "narration.wav"))
    final = d / "final.mp4"; out = d / "shorts"; out.mkdir(exist_ok=True)
    from pipeline import renderq  # live progress for the dashboard
    for i, s in enumerate(specs):
        renderq.progress(d, f"Short {s['id']}", i, len(specs), "Shorts")
        a, b = max(0.0, cue(s["start"], s["id"]) - .35), cue(s["end"], s["id"]) + (s.get("tail", 1.2))  # radar films start at 0
        L = round(b - a, 2)
        if L > 179:
            sys.exit(f"{s['id']}: {L:.0f}s is over the 3-minute Shorts limit")
        bg = out / f"{s['id']}_card.png"; card(s["title"], bg, "the rise and fall of empires" if s["lane"] == "radar" else "the full documentary is on the channel")
        st = manifest.stills(d, s["id"], s["stills"], "fallen-crowns") if s["stills"] else []   # optional agy stills (docs/ops/shorts-batch-prompt.md)
        st_in, st_f, last = manifest.still_filter(2, st, "bv", 24)
        vf = (f"[0:v]crop=1440:1080:240:0,scale={PW}:{PH}:flags=lanczos[p];[1:v][p]overlay=0:{PY}:shortest=1[bv];"
              + "".join(x + ";" for x in st_f) + f"[{last}]format=yuv420p[v];"
              f"[0:a]afade=t=in:d=0.25,afade=t=out:st={L - .8:.2f}:d=0.8,loudnorm=I=-14:TP=-1:LRA=11[a]")
        base = ["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{L}", "-i", str(final), "-loop", "1", "-i", str(bg), *st_in,
                "-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-r", "24", "-shortest", "-movflags", "+faststart"]
        subprocess.run(base + ["-c:v", os.environ.get("VENC", "h264_videotoolbox"), "-b:v", "10M", "-c:a", "aac", "-b:a", "192k", str(out / f"{s['id']}.mp4")], check=True)
        kbps = int((9.4 * 8 * 1024) / L) - 128   # whole file under ~9.4 MB
        subprocess.run(base + ["-c:v", os.environ.get("VENC", "h264_videotoolbox"), "-b:v", f"{max(kbps, 300)}k", "-maxrate", f"{max(kbps, 300)}k", "-bufsize", f"{2 * max(kbps, 300)}k",
                               "-c:a", "aac", "-b:a", "128k", str(out / f"{s['id']}_reel.mp4")], check=True)
        mb = (out / f"{s['id']}_reel.mp4").stat().st_size / 1e6
        print(f"{s['id']}: {L:.1f}s  short + reel ({mb:.1f} MB)")
    renderq.progress(d, "ready", len(specs), len(specs), "Shorts")


if __name__ == "__main__":
    main()

"""Image generation through the Antigravity CLI (`agy`, Google's image model): the default image generator for every
pipeline (long videos, Shorts, Reels, posts, style samples). Shubham, 10 Dec 2026: "generating images from antigravity
is cheap. it should be used in all video generation pipelines, post, reels, shorts etc."

How it works: `agy -p` runs sandboxed in accept-edits mode (never --dangerously-skip-permissions) and is asked only to
generate. Antigravity writes every image it makes into ~/.gemini/antigravity-cli/brain/<conversation>/; this script
picks the newest image created during the call and converts it to the requested path (png/jpg/webp by extension).
About 30 s per image. Needs `agy` signed in on this machine (~/.gemini/antigravity-cli/antigravity-oauth-token).

  python tools/agy_image.py OUT.png "prompt" [--aspect 16:9] [--ref a.png --ref b.png]
  python tools/agy_image.py --batch prompts.json OUTDIR      Lemo-Opuscar prompts.json: [{name, aspect, ref:["@name"], prompt}]
                                                             -> OUTDIR/<name>_1.png, skipping names that already exist

From Python: from tools.agy_image import generate; generate(Path("x.png"), "prompt", aspect="9:16", refs=[...])
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

BRAIN = Path.home() / ".gemini" / "antigravity-cli" / "brain"
EXTS = (".png", ".jpg", ".jpeg", ".webp")
AGY = shutil.which("agy") or str(Path.home() / ".local/bin/agy")


def _new_images(since: float) -> list[Path]:
    if not BRAIN.exists():
        return []
    return sorted((p for p in BRAIN.rglob("*") if p.suffix.lower() in EXTS and p.stat().st_mtime >= since),
                  key=lambda p: p.stat().st_mtime)


def generate(out: Path, prompt: str, aspect: str = "1:1", refs: list[Path] | None = None,
             timeout: int = 600, tries: int = 2) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    refs = [Path(r).resolve() for r in refs or []]
    ref_txt = ("\nUse these reference images (read them first, keep the same character/design): "
               + ", ".join(str(r) for r in refs)) if refs else ""
    ask = (f"Use your image generation tool to create exactly ONE image, aspect ratio {aspect}. "
           f"Do not save, copy, move or edit any files and do not run shell commands: only generate the image, "
           f"then reply only with the absolute path of the image file.{ref_txt}\n\nPROMPT: {prompt}")
    argv = [AGY, "-p", ask, "--mode", "accept-edits", "--sandbox", "--print-timeout", f"{timeout - 30}s"]
    for d in {str(r.parent) for r in refs}:
        argv += ["--add-dir", d]
    last = ""
    import fcntl   # one agy call at a time on this machine: overlapping runs can pick up each other's image
    lock = open(Path.home() / ".gemini" / "agy_image.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    for _ in range(tries):
        t0 = time.time() - 1
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        named = [Path(m) for m in re.findall(rf"{re.escape(str(BRAIN))}/[^\s\]\)`'\"]+\.(?:png|jpe?g|webp)", r.stdout + r.stderr)]
        named = [m for m in named if m.exists() and m.stat().st_mtime >= t0]   # the path agy names, made by THIS call
        # (10 Dec: with refs agy sometimes made nothing and replied with an older image's path; never accept those)
        imgs = named or _new_images(t0)                   # else newest image written during the call
        if imgs:
            src = imgs[-1]
            if src.suffix.lower() == out.suffix.lower():
                shutil.copyfile(src, out)
            else:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), str(out)], check=True)
            return out
        last = (r.stdout + r.stderr)[-400:]
    raise RuntimeError(f"agy made no image for {out.name}: {last}")


def batch(prompts_json: Path, outdir: Path) -> list[Path]:
    """Lemo-Opuscar prompts.json format; refs '@name' point at an earlier outdir/<name>_*.png."""
    done = []
    for p in json.loads(Path(prompts_json).read_text()):
        name = p["name"]
        if any(outdir.glob(f"{name}_*.png")):
            print("skip", name)
            continue
        refs = []
        for r in p.get("ref") or []:
            g = sorted(outdir.glob(f"{r.lstrip('@')}_*.png")) if r.startswith("@") else [Path(r)]
            if not g:
                raise RuntimeError(f"{name} needs {r} first")
            refs.append(g[0])
        out = generate(outdir / f"{name}_1.png", p["prompt"], p.get("aspect", "1:1"), refs)
        print("made", out)
        done.append(out)
    return done


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if a[0] == "--batch":
        batch(Path(a[1]), Path(a[2]))
    else:
        aspect = a[a.index("--aspect") + 1] if "--aspect" in a else "1:1"
        refs = [Path(a[i + 1]) for i, x in enumerate(a) if x == "--ref"]
        print(generate(Path(a[0]), a[1], aspect, refs))

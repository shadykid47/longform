#!/usr/bin/env python3
"""Light playback copies of the videos the dashboard plays (720p, ~2 Mbps, faststart).

Why: Shorts are 1080x1920 at ~12 Mbps and style samples 1080p at ~50 Mbps. A phone on mobile data cannot
stream that, so the player stalls. The dashboard plays the copy made here and keeps a "Full quality" link
to the original.

Layout: channels/_preview/<same path under channels/>, so Caddy serves it at /media/_preview/<rel> with the
rest of /media. A copy is current when it exists and is not older than its source. A source that is already
light gets an empty "<copy>.skip" marker instead of a copy (the dashboard then plays the original).

    python tools/preview_proxy.py make <file> [...]         make (or refresh) the copy of each file, one at a time
    python tools/preview_proxy.py sweep [--max N] [--queue] every dashboard-visible video without a current copy;
                                                            --queue sends each job to the render queue (kind
                                                            preview:proxy, runs on this server, never the GCP
                                                            worker) instead of transcoding here
    python tools/preview_proxy.py status                    how many are current / missing

Library: preview_url(path) -> "/media/_preview/<rel>?v=<mtime>" or None (used by the dashboard builders).
Nothing here touches gates, publishing or the originals.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ROOT / "channels"
PREVIEW = CHANNELS / "_preview"
MIN_BYTES = 6_000_000            # smaller files play fine as they are
LIGHT_BPS = 3_000_000            # a source at or under this total bitrate needs no copy
SUBDIRS = ("shorts", "shorts/variants", "iso", "render", "review", "dossier", "preview", "previews")
SKIP_PREFIX = ("picture", "raw_")


def _rel(p: Path) -> Path | None:
    try:
        return p.resolve().relative_to(CHANNELS)
    except ValueError:
        return None


def target(src: Path) -> Path | None:
    rel = _rel(Path(src))
    if rel is None or rel.parts[0] == "_preview":
        return None
    return PREVIEW / rel.with_suffix(".mp4")


def _fresh(dst: Path, src: Path) -> bool:
    try:
        return dst.stat().st_mtime >= src.stat().st_mtime and dst.stat().st_size > 0
    except OSError:
        return False


def preview_url(src: Path) -> str | None:
    """URL of a current light copy of src, else None. Cheap: two stat calls."""
    src = Path(src)
    dst = target(src)
    if dst is None or not src.exists() or not _fresh(dst, src):
        return None
    return "/media/_preview/" + str(dst.relative_to(PREVIEW)) + f"?v={int(dst.stat().st_mtime)}"


def _probe(src: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=bit_rate", "-of", "json", str(src)],
                       capture_output=True, text=True, timeout=60)
    j = json.loads(r.stdout or "{}")
    s = (j.get("streams") or [{}])[0]
    return {"w": int(s.get("width") or 0), "h": int(s.get("height") or 0),
            "bps": int((j.get("format") or {}).get("bit_rate") or 0)}


def make(src: Path, force: bool = False) -> str:
    """Make the copy of one file. Returns "made", "current", "light" or an error text. One ffmpeg, low priority."""
    src = Path(src).resolve()
    dst = target(src)
    if dst is None:
        return "not under channels/"
    skip = dst.with_name(dst.name + ".skip")
    if not force and (_fresh(dst, src) or _fresh(skip, src)):
        return "current"
    info = _probe(src)
    if not info["w"]:
        return "no video stream"
    if 0 < info["bps"] <= LIGHT_BPS and max(info["w"], info["h"]) <= 1280:
        dst.parent.mkdir(parents=True, exist_ok=True)
        skip.write_bytes(b"")
        return "light"
    w, h = info["w"], info["h"]
    short_side = min(w, h)
    vf = None
    if short_side > 720:
        vf = "scale=720:-2" if w <= h else "scale=-2:720"   # portrait: width 720, landscape: height 720
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part.mp4")
    cmd = ["nice", "-n", "10", "ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
           "-sn", "-dn"] + (["-vf", vf] if vf else []) + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-maxrate", "2200k", "-bufsize", "4400k",
           "-pix_fmt", "yuv420p", "-threads", "2", "-c:a", "aac", "-b:a", "128k", "-ac", "2",
           "-movflags", "+faststart"]
    cmd.append(str(tmp))
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        os.replace(tmp, dst)
        skip.unlink(missing_ok=True)
    except subprocess.CalledProcessError as e:
        tmp.unlink(missing_ok=True)
        return "ffmpeg failed: " + (e.stderr or "")[-300:]
    return "made"


def candidates() -> list[Path]:
    """Every video file the dashboard can show, biggest problems first not required: sorted by path."""
    out: list[Path] = []
    vroots = [d for d in sorted(CHANNELS.glob("*/videos/*")) if d.is_dir()]
    for d in vroots:
        dirs = [d] + [d / s for s in SUBDIRS if (d / s).is_dir()]
        for sd in dirs:
            for p in sorted(sd.glob("*.mp4")):
                if p.name.startswith(SKIP_PREFIX) or "prelimit" in p.name or p.name.endswith(".part.mp4"):
                    continue
                out.append(p)
    out += sorted(CHANNELS.glob("_samples/styles/*/*.mp4"))
    out += sorted(CHANNELS.glob("*/style-tests/*/*.mp4"))
    out += sorted(CHANNELS.glob("*/videos/*/direction/*.mp4"))
    seen, res = set(), []
    for p in out:
        if p not in seen and p.stat().st_size >= MIN_BYTES:
            seen.add(p)
            res.append(p)
    return res


def _todo() -> list[Path]:
    todo = []
    for p in candidates():
        dst = target(p)
        if dst and not (_fresh(dst, p) or _fresh(dst.with_name(dst.name + ".skip"), p)):
            todo.append(p)
    return todo


def _queue(p: Path) -> str:
    rel = _rel(p)
    ch = rel.parts[0]
    vid = rel.parts[2] if len(rel.parts) > 2 and rel.parts[1] == "videos" else ""
    sys.path.insert(0, str(ROOT))
    from pipeline import renderq
    return renderq.submit(channel=ch, video=vid, kind=f"preview:{p.stem}"[:60], level=1,
                          argv=[str(ROOT / ".venv/bin/python"), str(ROOT / "tools/preview_proxy.py"), "make", str(p)],
                          title=f"preview copy {p.name}", meta={"via": "preview_proxy"})


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("make", "sweep", "status"):
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == "make":
        for f in argv[1:]:
            print(f, make(Path(f), force="--force" in argv))
        return 0
    todo = _todo()
    if cmd == "status":
        print(f"{len(candidates()) - len(todo)} current, {len(todo)} missing")
        for p in todo:
            print("  ", p.relative_to(CHANNELS), f"{p.stat().st_size / 1e6:.0f} MB")
        return 0
    n = int(argv[argv.index("--max") + 1]) if "--max" in argv else len(todo)
    for p in todo[:n]:
        if "--queue" in argv:
            print(p.relative_to(CHANNELS), "queued", _queue(p))
        else:
            print(p.relative_to(CHANNELS), make(p), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Style samples: render the Lemo-Opuscar demo film of each candidate documentary style, for the dashboard's Styles page.

    .venv/bin/python tools/style_samples.py queue            # one render-queue job per style not yet built (level 3)
    .venv/bin/python tools/style_samples.py build <slug>     # what each job runs: copy the style, build its demo film
    .venv/bin/python tools/style_samples.py list             # state of every sample

Output: channels/_samples/styles/<slug>/<slug>.mp4 + poster.jpg + status.json (served by the dashboard at /media/).
The films are the library's own demos (their topics, not ours): they show what each look and its motion are like.
Licence: Lemo-Opuscar demo films are CC BY 4.0 with third-party material under its own terms (each folder's CREDITS).
Internal preview only; nothing here is published.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = Path(os.environ.get("LEMO_LIB", "/root/lemo-opuscar"))
OUT = ROOT / "channels" / "_samples" / "styles"

# slug, name, best fit, why it suits long documentaries
STYLES = [
    ("visual-investigation", "Visual Investigation", "Paper Trail Files",
     "Evidence boards, documents and footage synced on one clock; built for fraud and heist timelines."),
    ("dark-documentary", "Radar Sweep Documentary", "Paper Trail Files / Slow Cosmos",
     "Dark, scanned-out-of-the-night look with a calm narrator; strong for tension and space."),
    ("map-explainer", "3D Map Explainer", "Map Logic",
     "Globe-to-street zooms over real terrain and satellite imagery; the core geopolitics look."),
    ("satellite-briefing", "Satellite Briefing", "Map Logic",
     "Real satellite plates with briefing overlays; good for 'what changed on the ground'."),
    ("archive-lighttable", "Archive Light Table", "Fallen Crowns / Paper Trail Files",
     "Real archive scans under a loupe; history told from primary sources."),
    ("newsreel", "1920s Newsreel", "Fallen Crowns / Dhanda Decoded",
     "Period footage, title cards and an announcer; for 1900-1950 history and business stories."),
    ("kino-montage", "Constructivist Montage", "Dhanda Decoded",
     "Bold red-black montage of archive footage and type; industry and empire stories."),
    ("flat-space-explainer", "Scale Zoom Explainer", "Slow Cosmos",
     "Flat vector zooms across orders of magnitude; the cosmos/science explainer look."),
    ("blueprint", "Blueprint", "Mark2Market / Dhanda Decoded",
     "Technical drawing that draws, explodes and assembles; how products and machines work."),
    ("watercolor", "Watercolor Brush", "Slow Cosmos (sleep cuts) / Map Logic",
     "One unbroken painted journey; calm, warm, suits slow narration."),
    ("comic-history", "Comic History Cartoon", "Fallen Crowns / Map Logic",
     "Cartoon characters over maps for border and war history; uses pre-made image parts."),
]
SLUGS = [s[0] for s in STYLES]


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def status(slug: str) -> dict:
    p = OUT / slug / "status.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {"state": "not queued"}


def set_status(slug: str, **kw) -> None:
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    st = status(slug) | kw
    tmp = d / ".status.json.tmp"
    tmp.write_text(json.dumps(st, indent=2))
    os.replace(tmp, d / "status.json")


REJECTED = OUT / "rejected.json"


def rejected() -> list[str]:
    try:
        return json.loads(REJECTED.read_text())
    except (OSError, ValueError):
        return []


def reject(slug: str) -> None:
    """Dashboard Reject: the style leaves the list for good (its files are deleted by the caller)."""
    r = sorted(set(rejected()) | {slug})
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = REJECTED.with_suffix(".tmp")
    tmp.write_text(json.dumps(r))
    os.replace(tmp, REJECTED)


def catalog() -> list[dict]:
    """Rows for the dashboard (tools/dashboard/build.py); rejected styles are left out."""
    rows = []
    for slug, name, fit, why in STYLES:
        if slug in rejected():
            continue
        d = OUT / slug
        rows.append({"slug": slug, "name": name, "fit": fit, "why": why, "status": status(slug),
                     "video": d / f"{slug}.mp4", "poster": d / "poster.jpg"})
    return rows


def build(slug: str) -> int:
    if slug not in SLUGS or slug in rejected():
        print(f"unknown or rejected style {slug!r}; known: {', '.join(s for s in SLUGS if s not in rejected())}")
        return 2
    src, dst = LIB / "styles" / slug, OUT / slug
    if not (src / "demo" / "build.sh").exists():
        print(f"no demo/build.sh in {src}")
        return 2
    set_status(slug, state="rendering", started=now(), ended=None, rc=None)
    # build in place: demo scripts reach the library by relative paths (../../../core, .venv/bin/python from the
    # repo root), so a copy outside LIB breaks them. Then copy the outputs to OUT/<slug>.
    env = os.environ | {"LIB": str(LIB), "WORKERS": os.environ.get("WORKERS", "2")}
    env.pop("OUT", None)
    rc = subprocess.call(["sh", str(src / "demo" / "build.sh")], env=env, cwd=LIB)
    dst.mkdir(parents=True, exist_ok=True)
    for name in (f"{slug}.mp4", "poster.jpg", f"{slug}.srt"):
        if (src / name).exists():
            shutil.copy2(src / name, dst / name)
    mp4 = dst / f"{slug}.mp4"
    if rc == 0 and mp4.exists() and not (dst / "poster.jpg").exists():
        subprocess.call(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", str(mp4), "-frames:v", "1", str(dst / "poster.jpg")])
    ok = rc == 0 and mp4.exists()
    set_status(slug, state="ready" if ok else "failed", ended=now(), rc=rc)
    print(f"{slug}: {'ready ' + str(mp4) if ok else 'failed rc=' + str(rc)}")
    return 0 if ok else 1


def queue() -> None:
    sys.path.insert(0, str(ROOT))
    from pipeline import renderq
    for slug, name, *_ in STYLES:
        if status(slug).get("state") == "ready" or slug in rejected():
            continue
        jid = renderq.submit(channel="_network", kind="style-sample", video=f"style-{slug}", level=3,
                             title=f"Style sample: {name}", argv=[sys.executable, str(Path(__file__).resolve()), "build", slug])
        set_status(slug, state="queued", job=jid, queued=now())
        print(f"{slug}: queued {jid}")


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "list"
    if cmd == "build" and len(argv) > 1:
        return build(argv[1])
    if cmd == "queue":
        queue()
        return 0
    for r in catalog():
        print(f"{r['slug']:22} {r['status'].get('state', '?'):10} {r['fit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

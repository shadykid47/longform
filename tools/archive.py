"""Move finished video folders to Google Drive (rclone) and free the server disk.

  python tools/archive.py push <channel> <id> [--all] [--keep GLOB ...] [--dry-run]
  python tools/archive.py fetch <channel> <id> [SUBPATH]
  python tools/archive.py auto [--days N] [--dry-run]
  python tools/archive.py status

push   copies channels/<channel>/videos/<id>/ to <remote>/<channel>/videos/<id>/, runs `rclone check` (sizes + md5),
       and only when the check passes deletes the local media. Small metadata (json, md, txt, srt, yaml, thumbnail*.jpg)
       stays so state, gates and the dashboard keep working; --all deletes the whole folder; --keep keeps extra files
       (e.g. --keep final_iso.mp4 for a cut that is approved but not uploaded yet). Writes ARCHIVED.json in the folder.
fetch  copies an archived folder (or one file/subfolder of it) back from Drive.
auto   pushes every video that is on YouTube (state.json youtube_id) for more than N days (default 3) and has no
       queued/running/held render-queue job. Run daily by ops (ops.yaml network.archive).

Remote: ARCHIVE_REMOTE env var, default "gdrive:longform". Set up with `rclone config` (docs/ops/README.md).
Never touches a video with an active render-queue job.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import channels, renderq  # noqa: E402

REMOTE = os.environ.get("ARCHIVE_REMOTE", "gdrive:longform")
KEEP = ["*.json", "*.md", "*.txt", "*.srt", "*.yaml", "*.yml", "thumbnail*.jpg"]
ACTIVE = {"queued", "running", "held"}


def rclone(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["rclone", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"rclone {args[0]} failed:\n{r.stderr.strip()[-2000:]}")
    return r


def remote_ready() -> bool:
    name = REMOTE.split(":", 1)[0] + ":"
    r = rclone("listremotes", check=False)
    return r.returncode == 0 and name in r.stdout.split()


def vdir(channel: str, vid: str) -> Path:
    return ROOT / "channels" / channel / "videos" / vid


def dest(channel: str, vid: str) -> str:
    return f"{REMOTE}/{channel}/videos/{vid}"


def busy(channel: str, vid: str) -> str:
    """Id of an active render-queue job for this video, or ''."""
    try:
        q = json.loads(Path(renderq.QFILE).read_text())
    except (OSError, ValueError):
        return ""
    jobs = q if isinstance(q, list) else q.get("jobs", [])
    for j in jobs:
        if j.get("video") == vid and j.get("channel") == channel and j.get("status") in ACTIVE:
            return j.get("id", "?")
    return ""


def kept(rel: Path, keep: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel.name, g) or fnmatch.fnmatch(str(rel), g) for g in keep)


def push(channel: str, vid: str, delete_all: bool = False, keep: list[str] | None = None, dry: bool = False) -> int:
    src = vdir(channel, vid)
    if not src.is_dir():
        sys.exit(f"no such folder: {src}")
    if job := busy(channel, vid):
        sys.exit(f"{channel}/{vid}: render-queue job {job} is active; not archiving")
    if not remote_ready():
        sys.exit(f"rclone remote for {REMOTE} is not configured (see docs/ops/README.md)")
    keep = KEEP + (keep or [])
    dst = dest(channel, vid)
    total = sum(f.stat().st_size for f in src.rglob("*") if f.is_file())
    print(f"{channel}/{vid}: {total / 1e9:.2f} GB -> {dst}")
    if dry:
        return 0
    rclone("copy", str(src), dst, "--transfers", "4", "--drive-chunk-size", "64M", "--exclude", "ARCHIVED.json")
    chk = rclone("check", str(src), dst, "--one-way", "--exclude", "ARCHIVED.json", check=False)
    if chk.returncode != 0:
        print(chk.stderr[-2000:], file=sys.stderr)
        sys.exit(f"{channel}/{vid}: rclone check FAILED; nothing deleted")
    print("verified on Drive (size + md5)")

    if delete_all:
        shutil.rmtree(src)
        print(f"deleted {src.relative_to(ROOT)}/ entirely")
        return 0
    freed, removed = 0, []
    for f in sorted(src.rglob("*")):
        rel = f.relative_to(src)
        if f.is_file() and not kept(rel, keep):
            freed += f.stat().st_size
            removed.append(str(rel))
            f.unlink()
    for d in sorted((p for p in src.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    (src / "ARCHIVED.json").write_text(json.dumps({
        "remote": dst, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "freed_gb": round(freed / 1e9, 2),
        "restore": f"python tools/archive.py fetch {channel} {vid}", "deleted": removed}, indent=1))
    print(f"freed {freed / 1e9:.2f} GB ({len(removed)} files); metadata kept")
    return 0


def fetch(channel: str, vid: str, sub: str = "") -> int:
    src, out = dest(channel, vid), vdir(channel, vid)
    if sub:
        src, out = f"{src}/{sub}", out / sub
        info = json.loads(rclone("lsjson", "--stat", src).stdout)
        if not info.get("IsDir"):
            rclone("copyto", src, str(out))
            print(f"restored {out.relative_to(ROOT)}")
            return 0
    rclone("copy", src, str(out), "--transfers", "4")
    print(f"restored {out.relative_to(ROOT)}")
    return 0


def uploaded_at(d: Path, state: dict) -> datetime:
    for line in reversed(state.get("log", [])):
        if "uploaded https://youtu.be/" in line:
            m = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
            if m:
                return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    return datetime.fromtimestamp((d / "state.json").stat().st_mtime)


def candidates(days: float):
    cutoff = datetime.now() - timedelta(days=days)
    for c in channels.active():
        if not c.videos_dir.exists():
            continue
        for d in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()):
            if (d / "ARCHIVED.json").exists():
                continue
            try:
                state = json.loads((d / "state.json").read_text())
            except (OSError, ValueError):
                continue
            if state.get("youtube_id") and uploaded_at(d, state) < cutoff and not busy(c.slug, d.name):
                yield c.slug, d.name


def auto(days: float = 3, dry: bool = False) -> int:
    if not remote_ready():
        print(f"archive: rclone remote for {REMOTE} not configured; skipping")
        return 0
    for slug, vid in candidates(days):
        push(slug, vid, dry=dry)
    return 0


def status() -> int:
    print(f"remote {REMOTE}: {'ready' if remote_ready() else 'NOT configured'}")
    print(f"server free: {shutil.disk_usage(ROOT).free / 1e9:.0f} GB")
    for f in sorted(ROOT.glob("channels/*/videos/*/ARCHIVED.json")):
        a = json.loads(f.read_text())
        print(f"  {f.parent.relative_to(ROOT)}  {a['at']}  freed {a['freed_gb']} GB")
    if remote_ready():
        r = rclone("about", REMOTE.split(":", 1)[0] + ":", check=False)
        print(r.stdout.strip())
    return 0


def main(a: list[str]) -> int:
    dry = "--dry-run" in a
    a = [x for x in a if x != "--dry-run"]
    keep = [a[i + 1] for i, x in enumerate(a) if x == "--keep" and i + 1 < len(a)]
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--keep", "--days"))]
    if pos[:1] == ["push"] and len(pos) == 3:
        return push(pos[1], pos[2], delete_all="--all" in a, keep=keep, dry=dry)
    if pos[:1] == ["fetch"] and len(pos) in (3, 4):
        return fetch(pos[1], pos[2], pos[3] if len(pos) == 4 else "")
    if pos[:1] == ["auto"]:
        days = float(a[a.index("--days") + 1]) if "--days" in a else 3
        return auto(days, dry)
    if pos[:1] == ["status"]:
        return status()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

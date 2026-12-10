"""Move finished video folders to Google Drive (rclone) and free the server disk.

  python tools/archive.py push <channel> <id> [--all] [--keep GLOB ...] [--dry-run]
  python tools/archive.py fetch <channel> <id> [SUBPATH]
  python tools/archive.py prune <channel> <id> [--dry-run]
  python tools/archive.py auto [--days N] [--low-disk-gb N] [--dry-run]
  python tools/archive.py status

Two steps: (1) prune = when the final gate is approved, the rebuildable intermediates (INTERMEDIATE below) go to Drive and
are deleted locally (ARCHIVED.json stage "intermediates"); (2) push = 1 day after the YouTube upload everything bulky goes
(stage "full"). Anything missing locally comes back automatically through ensure_local() (callers: shorts_upload,
distribution, carousel, render_metrics, stages/publish, fallen-crowns/build.py, iso/build.sh, renderq_remote); the dashboard
plays archived files from the read-only mount /mnt/gdrive (tools/server/rclone-gdrive.service, Caddy /archive/*).

push   copies channels/<channel>/videos/<id>/ to <remote>/<channel>/videos/<id>/, runs `rclone check` (sizes + md5),
       and only when the check passes deletes the local media. Small metadata (json, md, txt, srt, yaml, thumbnail*.jpg)
       stays so state, gates and the dashboard keep working; --all deletes the whole folder; --keep keeps extra files
       (e.g. --keep final_iso.mp4 for a cut that is approved but not uploaded yet). Writes ARCHIVED.json in the folder.
fetch  copies an archived folder (or one file/subfolder of it) back from Drive.
prune  copies only the INTERMEDIATE globs, `rclone check --one-way` with the same includes, deletes only what matched.
auto   A: prunes videos whose final gate is approved. B: pushes every video that is on YouTube (state.json youtube_id)
       for more than N days (default 1), none with a queued/running/held render-queue job. Under --low-disk-gb free
       space (default 25) B uses N=0 and old style samples (channels/_samples/styles, 14 days) go to Drive too.
       Failures are sent to Telegram (text) by ops.notify. Run by ops (ops.yaml network.archive).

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
LOW_DISK_GB = 25            # same threshold as tools/ops.py cleanup
SAMPLE_DAYS = 14
SAMPLE_KEEP = KEEP + ["poster*.jpg"]
# Rebuildable files per channel, removed from the server once the final gate is approved (anchored at the video folder).
INTERMEDIATE = {
    "mark2market": ["iso/**", "render/**", "review/**"],   # + final.mp4 once a FINAL_CUTS file exists (see intermediates())
    "fallen-crowns": ["chunks/**", "picture.mp4"],
}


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


def intermediates(channel: str, d: Path) -> list[str]:
    globs = list(INTERMEDIATE.get(channel, []))
    if channel == "mark2market":
        from pipeline.core import finished_cut
        if finished_cut(d):
            globs.append("final.mp4")
    return globs


def matches(rel: Path, globs: list[str]) -> bool:
    r = rel.as_posix()
    return any(r.startswith(g[:-2]) if g.endswith("/**") else fnmatch.fnmatch(r, g) for g in globs)


def includes(globs: list[str]) -> list[str]:
    return [x for g in globs for x in ("--include", "/" + g)]


def record(d: Path) -> dict:
    try:
        return json.loads((d / "ARCHIVED.json").read_text())
    except (OSError, ValueError):
        return {}


def stage_of(d: Path) -> str:
    """none | intermediates | restored | full. A record without `stage` is a full archive."""
    r = record(d)
    return r.get("stage", "full") if r else "none"


def write_record(d: Path, dst: str, stage: str, removed: list[str], freed: int):
    old = record(d)
    if old.get("stage", "full") == "full" and old and stage == "intermediates":
        stage = "full"
    deleted = sorted(set(old.get("deleted", [])) | set(removed))
    rec = {"remote": dst, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "stage": stage,
           "freed_gb": round(old.get("freed_gb", 0) + freed / 1e9, 2),
           "restore": f"python tools/archive.py fetch {d.parent.parent.name} {d.name}", "deleted": deleted}
    (d / "ARCHIVED.json").write_text(json.dumps(rec, indent=1))


def push(channel: str, vid: str, delete_all: bool = False, keep: list[str] | None = None, dry: bool = False,
         only: list[str] | None = None) -> int:
    """only: copy/check/delete just these globs (the intermediates step); otherwise the whole folder."""
    src = vdir(channel, vid)
    if not src.is_dir():
        sys.exit(f"no such folder: {src}")
    if job := busy(channel, vid):
        sys.exit(f"{channel}/{vid}: render-queue job {job} is active; not archiving")
    if not remote_ready():
        sys.exit(f"rclone remote for {REMOTE} is not configured (see docs/ops/README.md)")
    keep = KEEP + (keep or [])
    dst = dest(channel, vid)
    files = [f for f in src.rglob("*") if f.is_file() and f.name != "ARCHIVED.json"]
    if only is not None:
        files = [f for f in files if matches(f.relative_to(src), only)]
    elif not delete_all:
        files = [f for f in files if not kept(f.relative_to(src), keep)]
    total = sum(f.stat().st_size for f in files)
    what = "intermediates" if only is not None else "full"
    print(f"{channel}/{vid}: {what}, {len(files)} files, {total / 1e9:.2f} GB -> {dst}")
    if dry:
        return 0
    if only is not None and not files:
        print("nothing to prune")
        return 0
    inc = includes(only) if only is not None else []
    rclone("copy", str(src), dst, "--transfers", "4", "--drive-chunk-size", "64M", "--exclude", "ARCHIVED.json", *inc)
    chk = rclone("check", str(src), dst, "--one-way", "--exclude", "ARCHIVED.json", *inc, check=False)
    if chk.returncode != 0:
        print(chk.stderr[-2000:], file=sys.stderr)
        sys.exit(f"{channel}/{vid}: rclone check FAILED; nothing deleted")
    print("verified on Drive (size + md5)")

    if delete_all and only is None:
        shutil.rmtree(src)
        print(f"deleted {src.relative_to(ROOT)}/ entirely")
        return 0
    freed, removed = 0, []
    for f in sorted(src.rglob("*")):
        rel = f.relative_to(src)
        if f.is_file() and f.name != "ARCHIVED.json" and (matches(rel, only) if only is not None else not kept(rel, keep)):
            freed += f.stat().st_size
            removed.append(str(rel))
            f.unlink()
    for d in sorted((p for p in src.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    write_record(src, dst, "intermediates" if only is not None else "full", removed, freed)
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
            mark_restored(vdir(channel, vid), sub)
            return 0
    rclone("copy", src, str(out), "--transfers", "4")
    print(f"restored {out.relative_to(ROOT)}")
    mark_restored(vdir(channel, vid), sub)
    return 0


def ensure_final(channel: str, vid: str) -> None:
    """Bring the final cut (and the legacy final.mp4) back from Drive when the video was archived."""
    from pipeline.core import FINAL_CUTS
    ensure_local(channel, vid, [*FINAL_CUTS, "final.mp4"])


def mark_restored(d: Path, sub: str = ""):
    """Drop restored paths from ARCHIVED.json `deleted`; stage becomes "restored" (auto re-archives it 1 day later)."""
    rec = record(d)
    if not rec:
        return
    sub = sub.strip("/")
    rec["deleted"] = [x for x in rec.get("deleted", []) if sub and not (x == sub or x.startswith(sub + "/"))]
    rec["stage"], rec["restored_at"] = "restored", f"{datetime.now():%Y-%m-%d %H:%M}"
    (d / "ARCHIVED.json").write_text(json.dumps(rec, indent=1))


def ensure_local(channel: str, vid: str, rels: list[str]) -> list[Path]:
    """Paths (files or folders, relative to the video folder) as local Paths; anything ARCHIVED.json lists as deleted and
    missing is fetched back from Drive first. No-op without ARCHIVED.json. Raises RuntimeError when a fetch fails."""
    d = vdir(channels.get(channel).slug, vid)
    deleted = record(d).get("deleted", [])
    for rel in rels:
        r = str(rel).strip("/")
        if r in ("", "."):   # the whole folder
            r = ""
        gone = [x for x in deleted if (not r or x == r or x.startswith(r + "/")) and not (d / x).exists()]
        if gone:
            try:
                fetch(d.parent.parent.name, vid, r)
            except SystemExit as e:
                raise RuntimeError(f"could not restore {r} of {vid} from Drive: {e}") from None
    return [d / r for r in rels]


def uploaded_at(d: Path, state: dict) -> datetime:
    for line in reversed(state.get("log", [])):
        if "uploaded https://youtu.be/" in line:
            m = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
            if m:
                return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    return datetime.fromtimestamp((d / "state.json").stat().st_mtime)


def candidates(days: float):
    """Videos on YouTube for more than `days` days that are not yet fully archived (or were restored > 1 day ago)."""
    cutoff = datetime.now() - timedelta(days=days)
    for c in channels.active():
        if not c.videos_dir.exists():
            continue
        for d in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()):
            st = stage_of(d)
            if st == "full":
                continue
            if st == "restored" and datetime.now() - datetime.strptime(record(d)["restored_at"], "%Y-%m-%d %H:%M") < timedelta(days=1):
                continue
            try:
                state = json.loads((d / "state.json").read_text())
            except (OSError, ValueError):
                continue
            if state.get("youtube_id") and uploaded_at(d, state) < cutoff and not busy(c.slug, d.name):
                yield c.slug, d.name


def prune_candidates():
    """Videos whose final gate is approved and whose intermediates are still on the server."""
    from pipeline import gates
    for c in channels.active():
        if not c.videos_dir.exists() or c.code not in gates.CHANNELS:
            continue
        for d in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()):
            if stage_of(d) in ("full", "intermediates") or gates.is_test(d.name) or busy(c.slug, d.name):
                continue
            try:
                if gates.status(c.code, d.name, "final") != "approved":
                    continue
            except Exception:
                continue
            if any(f.is_file() and matches(f.relative_to(d), intermediates(c.slug, d)) for f in d.rglob("*")):
                yield c.slug, d.name


def prune(channel: str, vid: str, dry: bool = False) -> int:
    return push(channel, vid, only=intermediates(channel, vdir(channel, vid)), dry=dry)


def style_samples(dry: bool) -> list[str]:
    """Disk pressure: media of style samples older than SAMPLE_DAYS goes to Drive (posters/json stay)."""
    fails, cutoff = [], datetime.now().timestamp() - SAMPLE_DAYS * 86400
    base = ROOT / "channels" / "_samples" / "styles"
    for d in sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
        files = [f for f in d.rglob("*") if f.is_file() and f.name != "ARCHIVED.json"]
        old = [f for f in files if not kept(f.relative_to(d), SAMPLE_KEEP)]
        if not old or max(f.stat().st_mtime for f in files) > cutoff or busy("_samples", f"style-{d.name}"):
            continue
        dst = f"{REMOTE}/_samples/styles/{d.name}"
        print(f"_samples/{d.name}: {sum(f.stat().st_size for f in old) / 1e9:.2f} GB -> {dst}")
        if dry:
            continue
        try:
            rclone("copy", str(d), dst, "--transfers", "4", "--exclude", "ARCHIVED.json")
            if rclone("check", str(d), dst, "--one-way", "--exclude", "ARCHIVED.json", check=False).returncode != 0:
                raise SystemExit("rclone check FAILED; nothing deleted")
            for f in old:
                f.unlink()
            (d / "ARCHIVED.json").write_text(json.dumps({"remote": dst, "at": f"{datetime.now():%Y-%m-%d %H:%M}", "stage": "full",
                "deleted": sorted(str(f.relative_to(d)) for f in old)}, indent=1))
        except SystemExit as e:
            fails.append(f"_samples/{d.name}: {e}")
    return fails


def notify(msg: str):
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import ops
        ops.notify(msg)
    except Exception as e:
        print(f"notify failed: {e}", file=sys.stderr)


def auto(days: float = 1, dry: bool = False, low_gb: float = LOW_DISK_GB) -> int:
    if not remote_ready():
        print(f"archive: rclone remote for {REMOTE} not configured; skipping")
        return 0
    free = shutil.disk_usage(ROOT).free / 1e9
    low = free < low_gb
    if low:
        days = 0
        print(f"disk low ({free:.0f} GB < {low_gb:.0f} GB): archiving finished videos now and old style samples")
    fails: list[str] = []

    def attempt(label: str, fn):
        try:
            fn()
        except SystemExit as e:
            fails.append(f"{label}: {e}")
        except Exception as e:
            fails.append(f"{label}: {type(e).__name__}: {e}")

    print("A: final gate approved -> intermediates")
    for slug, vid in list(prune_candidates()):
        attempt(f"prune {slug}/{vid}", lambda: prune(slug, vid, dry=dry))
    print(f"B: on YouTube > {days:g} day(s) -> full archive")
    for slug, vid in list(candidates(days)):
        attempt(f"push {slug}/{vid}", lambda: push(slug, vid, dry=dry))
    if low:
        fails += style_samples(dry)
    if fails:
        msg = "Archive failed (nothing was deleted for these):\n" + "\n".join(f"- {f}" for f in fails)
        print(msg, file=sys.stderr)
        if not dry:
            notify(msg)
        return 1
    return 0


def status() -> int:
    print(f"remote {REMOTE}: {'ready' if remote_ready() else 'NOT configured'}")
    print(f"server free: {shutil.disk_usage(ROOT).free / 1e9:.0f} GB")
    counts: dict[str, int] = {}
    for f in sorted(ROOT.glob("channels/*/videos/*/ARCHIVED.json")):
        a = json.loads(f.read_text())
        st = a.get("stage", "full")
        counts[st] = counts.get(st, 0) + 1
        print(f"  {f.parent.relative_to(ROOT)}  {a.get('at')}  {st}  freed {a.get('freed_gb', 0)} GB")
    print("stages: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none archived"))
    if remote_ready():
        r = rclone("about", REMOTE.split(":", 1)[0] + ":", check=False)
        print(r.stdout.strip())
    return 0


def main(a: list[str]) -> int:
    dry = "--dry-run" in a
    a = [x for x in a if x != "--dry-run"]
    keep = [a[i + 1] for i, x in enumerate(a) if x == "--keep" and i + 1 < len(a)]
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--keep", "--days", "--low-disk-gb"))]
    if pos[:1] == ["push"] and len(pos) == 3:
        return push(pos[1], pos[2], delete_all="--all" in a, keep=keep, dry=dry)
    if pos[:1] == ["fetch"] and len(pos) in (3, 4):
        return fetch(pos[1], pos[2], pos[3] if len(pos) == 4 else "")
    if pos[:1] == ["prune"] and len(pos) == 3:
        return prune(pos[1], pos[2], dry=dry)
    if pos[:1] == ["auto"]:
        days = float(a[a.index("--days") + 1]) if "--days" in a else 1
        low = float(a[a.index("--low-disk-gb") + 1]) if "--low-disk-gb" in a else LOW_DISK_GB
        return auto(days, dry, low)
    if pos[:1] == ["status"]:
        return status()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

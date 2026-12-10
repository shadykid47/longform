#!/usr/bin/env python3
"""Output check for every remote render job (tools/renderq_remote.py calls check_job() after pulling the outputs back;
a failed check fails the job). Fast and conservative: it catches broken files, blank or silent renders and chapters
that would not concat, not taste.

Per new video (an .mp4 the job wrote): ffprobe opens it; it has a video stream; duration > 0.5 s; 9 frames sampled
across it decode and are not all black; when it has audio, 3 audio windows are not all silent. Chapter siblings
(chNN.mp4 next to each other) must share codec, profile, size, fps and pixel format, or `-c copy` concat breaks.
Narration jobs: every item's wav exists and is longer than 1 s.

  python tools/render_check.py <file.mp4|wav> ...      check files directly (prints JSON, exit 1 on failure)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FFPROBE = "/opt/ffmpeg7/ffprobe" if Path("/opt/ffmpeg7/ffprobe").exists() else "ffprobe"
FFMPEG = "/opt/ffmpeg7/ffmpeg" if Path("/opt/ffmpeg7/ffmpeg").exists() else "ffmpeg"


def probe(p: Path) -> dict:
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries",
                        "stream=codec_type,codec_name,profile,width,height,r_frame_rate,pix_fmt:format=duration",
                        "-of", "json", str(p)], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-200:] or "ffprobe failed")
    return json.loads(r.stdout)


def frame_luma(p: Path, t: float) -> float | None:
    r = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1", "-vf",
                        "scale=160:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=120)
    for line in (r.stdout + r.stderr).splitlines():
        if "YAVG=" in line:
            return float(line.split("YAVG=")[1])
    return None


def max_volume(p: Path, t: float, dur: float = 8) -> float | None:
    r = subprocess.run([FFMPEG, "-v", "info", "-ss", f"{t:.2f}", "-t", str(dur), "-i", str(p), "-vn", "-af",
                        "volumedetect", "-f", "null", "-"], capture_output=True, text=True, timeout=120)
    for line in r.stderr.splitlines():
        if "max_volume:" in line:
            try:
                return float(line.split("max_volume:")[1].split("dB")[0])
            except ValueError:
                return None
    return None


def check_video(p: Path) -> dict:
    res = {"file": str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p), "errors": [], "warnings": []}
    try:
        info = probe(p)
    except Exception as e:
        res["errors"].append(f"unreadable: {e}")
        return res
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float((info.get("format") or {}).get("duration") or 0)
    res.update(duration=round(dur, 2), video=v and {k: v.get(k) for k in ("codec_name", "profile", "width", "height",
                                                                       "r_frame_rate", "pix_fmt")}, audio=bool(a))
    if not v:
        res["errors"].append("no video stream")
        return res
    if dur <= 0.5:
        res["errors"].append(f"duration {dur:.2f} s")
        return res
    lumas = [frame_luma(p, dur * (k + 0.5) / 9) for k in range(9)]
    got = [x for x in lumas if x is not None]
    if len(got) < 7:
        res["errors"].append(f"only {len(got)} of 9 sampled frames decode")
    elif max(got) < 20:   # limited-range black is Y=16
        res["errors"].append("every sampled frame is black")
    res["luma"] = [round(x, 1) for x in got]
    if a and dur > 3:
        vols = [max_volume(p, max(0.0, dur * f - 4)) for f in (0.25, 0.5, 0.75)]
        vols = [x for x in vols if x is not None]
        res["max_volume_db"] = vols
        if vols and max(vols) < -50:
            res["errors"].append("audio is silent in every sampled window")
    return res


def siblings_match(files: list[Path]) -> list[str]:
    """chNN.mp4 files in one folder must share encoding parameters (they are joined with -c copy)."""
    errs = []
    by_dir: dict = {}
    for f in files:
        if f.name.startswith("ch") and f.suffix == ".mp4":
            by_dir.setdefault(f.parent, []).append(f)
    for d, new in by_dir.items():
        allch = sorted(d.glob("ch[0-9]*.mp4"))
        if len(allch) < 2:
            continue
        sig = {}
        for f in allch:
            try:
                v = next(s for s in probe(f)["streams"] if s["codec_type"] == "video")
                sig[f.name] = (v.get("codec_name"), v.get("profile"), v.get("width"), v.get("height"),
                               v.get("r_frame_rate"), v.get("pix_fmt"))
            except Exception:
                continue
        if len(set(sig.values())) > 1:
            errs.append(f"chapters in {d.name} differ in encoding: " + json.dumps(sig)[:300])
    return errs


def outputs(j: dict) -> list[Path]:
    """Video files this job wrote: the style sample's film, or .mp4s in the job folder changed since it started."""
    from renderq_remote import job_dirs
    started = time.mktime(time.strptime(j["started"], "%Y-%m-%d %H:%M:%S")) - 120 if j.get("started") else 0
    if j["kind"].startswith("style-sample"):
        slug = j["video"].removeprefix("style-")
        d = ROOT / "channels/_samples/styles" / slug
        return [p for p in d.glob("*.mp4") if p.stat().st_mtime >= started]
    out = []
    for d in job_dirs(j):
        for p in (ROOT / d).rglob("*.mp4"):
            if p.stat().st_mtime >= started and "/chunks/" not in str(p) and not p.name.startswith("."):
                out.append(p)
    return out


def check_job(j: dict) -> dict | None:
    t0 = time.time()
    if j["kind"].startswith("narrate:"):
        errs = []
        for it in (j.get("meta") or {}).get("items") or []:
            w = ROOT / it["out"]
            if not w.exists():
                errs.append(f"{it['out']} missing")
                continue
            try:
                d = float(probe(w)["format"]["duration"])
                if d < 1:
                    errs.append(f"{it['out']} only {d:.1f} s")
            except Exception as e:
                errs.append(f"{it['out']} unreadable: {e}")
        return {"ok": not errs, "errors": errs, "check_s": round(time.time() - t0, 1)}
    files = outputs(j)
    if not files:
        return None
    files = sorted(files, key=lambda p: p.stat().st_mtime)[-12:]   # the newest; a long build writes many chunks
    res = [check_video(p) for p in files]
    errs = [f"{r['file']}: {e}" for r in res for e in r["errors"]] + siblings_match(files)
    return {"ok": not errs, "errors": errs, "files": res, "check_s": round(time.time() - t0, 1)}


if __name__ == "__main__":
    out = []
    for a in sys.argv[1:]:
        p = Path(a).resolve()
        out.append(check_video(p) if p.suffix != ".wav" else {"file": a, "duration": float(probe(p)["format"]["duration"])})
    errs = [e for r in out for e in r.get("errors", [])] + siblings_match([Path(a).resolve() for a in sys.argv[1:]])
    print(json.dumps({"ok": not errs, "errors": errs, "files": out}, indent=1))
    sys.exit(1 if errs else 0)

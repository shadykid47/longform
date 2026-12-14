"""Insert styles: a set piece of a film drawn in another look than the channel's own renderer.

Nothing here is particular to one channel. The owner keeps a palette of allowed looks per channel in
`bible/rules.yaml` (`inserts:`), edited on the dashboard (Channels, Playbook, Settings). A video uses one by adding

    inserts.json            [{"id": "ain-jalut", "style": "woodcut", "at": <cue or seconds>, "until": <cue or seconds>,
                              "label": "The charge at Ain Jalut"}]
    inserts/<id>/index.html a page in the Lemo-Opuscar contract (window.DUR, window.render(t), window.READY), written
                            to `$LIB/styles/<style>/STYLE.md`. It reads `slot.json` beside it (written here before every
                            render): {"len": seconds to fill, "t0", "t1", "fps", "draft", "caps": [[start, end, text]]}
                            with caption times counted from the start of the insert. window.DUR must equal `len`.

to its folder. The channel's build cuts the insert into the picture between `at` and `until` (frame-exact; narration
and music run on underneath), the direction pack shows stills of it before any long render, and the checks hold it to
the palette and the limits. A recipe that can cut inserts in sets `can_insert = True` and calls `plan` / `split` /
`render` from its build (Fallen Crowns: build.py render_chunks).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

FPS = 24
ID_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
DEFAULTS = {"enabled": False, "max_per_film": 5, "seconds": [20, 60], "min_gap_s": 180, "in_hook": True, "styles": {}}
# what a new `inserts:` block looks like in rules.yaml (direction.set_insert_style adds it to a playbook without one)
BLOCK = """
inserts:                          # set pieces drawn in another look than the channel's own (animation.md, Insert styles)
  enabled: false                  # off: every scene uses the channel's own look
  max_per_film: 5
  seconds: [20, 60]               # length of one insert
  min_gap_s: 180                  # seconds of the channel's own look between two inserts
  in_hook: true                   # an insert may sit in the cold open
  styles: {}                      # the palette: look -> when to use it (add and remove looks on the dashboard)
"""


def lib() -> Path:
    return Path(os.environ.get("LIB") or os.environ.get("LEMO_LIB") or Path.home() / "lemo-opuscar")


def settings(rules: dict | None) -> dict:
    """The `inserts:` block of a channel's rules.yaml with the defaults filled in. `styles` maps look -> when to use it."""
    s = {**DEFAULTS, **((rules or {}).get("inserts") or {})}
    st = s.get("styles") or {}
    s["styles"] = {str(k): str(v or "") for k, v in st.items()} if isinstance(st, dict) else {str(k): "" for k in st}
    return s


def settings_of(channel_dir: Path) -> dict:
    p = Path(channel_dir) / "bible" / "rules.yaml"
    try:
        return settings(yaml.safe_load(p.read_text()) or {})
    except (OSError, yaml.YAMLError):
        return settings({})


def load(d: Path) -> list[dict]:
    """inserts.json of a video folder as written ([] when there is none)."""
    p = Path(d) / "inserts.json"
    if not p.exists():
        return []
    try:
        doc = json.loads(p.read_text())
    except ValueError as e:
        raise ValueError(f"inserts.json is not valid JSON: {e}")
    doc = doc.get("inserts") if isinstance(doc, dict) else doc
    if not isinstance(doc, list):
        raise ValueError("inserts.json must be a list of inserts")
    return doc


def _snap(t: float, fps: int = FPS) -> float:
    return round(round(float(t) * fps) / fps, 6)


def plan(d: Path, cue, dur: float, fps: int = FPS) -> list[dict]:
    """Resolve inserts.json to segments on the film's clock, snapped to whole frames and sorted:
    [{"id", "style", "label", "t0", "t1", "dir"}]. `cue(value)` turns a narration cue into seconds (numbers pass
    through). Raises ValueError on a bad id, a missing field, an empty range or two inserts that overlap."""
    segs = []
    for i, it in enumerate(load(d)):
        if not isinstance(it, dict):
            raise ValueError(f"inserts.json[{i}] must be an object")
        sid, style = str(it.get("id") or ""), str(it.get("style") or "")
        if not ID_RE.fullmatch(sid):
            raise ValueError(f"inserts.json[{i}]: `id` must be lower-case letters, digits and hyphens")
        if not ID_RE.fullmatch(style):
            raise ValueError(f"insert {sid}: `style` is missing")
        if it.get("at") is None or it.get("until") is None:
            raise ValueError(f"insert {sid}: `at` and `until` are both needed")
        t = [float(v) if isinstance(v, (int, float)) else float(cue(v)) for v in (it["at"], it["until"])]
        t0, t1 = _snap(max(0.0, t[0]), fps), _snap(min(float(dur), t[1]), fps)
        if t1 - t0 < 1.0:
            raise ValueError(f"insert {sid}: it runs from {t[0]:.1f} s to {t[1]:.1f} s; an insert is at least a second long")
        segs.append({"id": sid, "style": style, "label": str(it.get("label") or sid), "t0": t0, "t1": t1,
                     "dir": Path(d) / "inserts" / sid})
    segs.sort(key=lambda s: s["t0"])
    if len({s["id"] for s in segs}) != len(segs):
        raise ValueError("inserts.json: two inserts share an id")
    for a, b in zip(segs, segs[1:]):
        if b["t0"] < a["t1"]:
            raise ValueError(f"inserts {a['id']} and {b['id']} overlap ({a['t1']:.1f} s > {b['t0']:.1f} s)")
    return segs


def check(segs: list[dict], S: dict, hook_end: float = 0, can_insert: bool = True) -> tuple[list[str], list[str]]:
    """(errors, warnings) of a film's inserts against the channel's palette and limits."""
    err, warn = [], []
    if not segs:
        return err, warn
    if not can_insert:
        err.append("inserts: this channel's renderer cannot cut inserts into the film yet (recipe can_insert)")
    if not S.get("enabled"):
        err.append("inserts: insert styles are switched off for this channel (Playbook, Settings, Insert styles)")
        return err, warn
    lo, hi = (list(S.get("seconds") or [0, 0]) + [0, 0])[:2]
    for s in segs:
        n = s["t1"] - s["t0"]
        at = f"{int(s['t0'] // 60)}:{int(s['t0'] % 60):02d}"
        if s["style"] not in S["styles"]:
            err.append(f"insert {s['id']} at {at}: the look `{s['style']}` is not in this channel's palette "
                       f"({', '.join(sorted(S['styles'])) or 'empty'})")
        if not (s["dir"] / "index.html").exists():
            err.append(f"insert {s['id']} at {at}: its page inserts/{s['id']}/index.html is not written yet")
        if hi and n > hi * 1.25:
            err.append(f"insert {s['id']} at {at}: {n:.0f} s long, the channel's inserts run {lo}-{hi} s")
        elif (lo and n < lo) or (hi and n > hi):
            warn.append(f"insert {s['id']} at {at}: {n:.0f} s long, the channel's inserts run {lo}-{hi} s")
        if hook_end and s["t0"] < hook_end and not S.get("in_hook"):
            err.append(f"insert {s['id']} at {at}: it sits in the cold open, which this channel keeps in its own look")
    mx = S.get("max_per_film")
    if mx and len(segs) > mx:
        err.append(f"inserts: {len(segs)} in this film, the channel allows {mx}")
    gap = S.get("min_gap_s") or 0
    for a, b in zip(segs, segs[1:]):
        if b["t0"] - a["t1"] < gap:
            warn.append(f"inserts {a['id']} and {b['id']}: {b['t0'] - a['t1']:.0f} s apart, the channel keeps {gap} s of its own look between two")
    return err, warn


def split(t0: float, t1: float, segs: list[dict]) -> list[tuple]:
    """The pieces that fill [t0, t1) in time order: ("base", a, b, None) for the channel's own renderer and
    ("insert", a, b, seg) for an insert. An insert belongs whole to the range it starts in, so a caller walking
    consecutive ranges (render chunks) gets every insert exactly once and no base under it."""
    out, x = [], t0
    for s in sorted(segs, key=lambda s: s["t0"]):
        if s["t1"] <= t0 or s["t0"] >= t1:
            continue
        if s["t0"] > x + 1e-9:
            out.append(("base", x, s["t0"], None))
        if s["t0"] >= t0 - 1e-9:
            out.append(("insert", s["t0"], s["t1"], s))
        x = max(x, s["t1"])
    if x < t1 - 1e-9:
        out.append(("base", x, t1, None))
    return out


def find(segs: list[dict], t: float) -> dict | None:
    return next((s for s in segs if s["t0"] <= t < s["t1"]), None)


def write_slot(seg: dict, caps: list | None = None, draft: bool = False, fps: int = FPS):
    """slot.json beside the page: how long it must run and the captions spoken over it (times from its own start)."""
    own = [[round(max(0.0, c[0] - seg["t0"]), 3), round(min(seg["t1"], c[1]) - seg["t0"], 3), c[2]]
           for c in caps or [] if c[1] > seg["t0"] and c[0] < seg["t1"]]
    doc = {"id": seg["id"], "style": seg["style"], "len": round(seg["t1"] - seg["t0"], 6), "t0": seg["t0"], "t1": seg["t1"],
           "fps": fps, "draft": bool(draft), "caps": own}
    p = seg["dir"] / "slot.json"
    txt = json.dumps(doc, indent=1, ensure_ascii=False)
    if not p.exists() or p.read_text() != txt:      # untouched when nothing changed: the render worker syncs by mtime
        p.write_text(txt)


def key(seg: dict) -> str:
    """Changes when anything that draws the insert changes: every file of its page folder (slot.json included)."""
    h = hashlib.sha256(f"{seg['style']}|{seg['t1'] - seg['t0']:.6f}".encode())
    for f in sorted(p for p in seg["dir"].rglob("*") if p.is_file()):
        rel = f.relative_to(seg["dir"])
        if any(x.startswith(".") or x in ("out", "node_modules") for x in rel.parts):
            continue
        h.update(str(rel).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def frames(seg: dict, fps: int = FPS) -> int:
    return round((seg["t1"] - seg["t0"]) * fps)


def render(seg: dict, raw: Path, workers: int | str = 3, size: str = "1920x1080", fps: int = FPS, run=None) -> Path:
    """Render the insert's page to `raw` (the library's own intermediate mp4). write_slot must have run. `run(cmd, cwd)`
    replaces subprocess for callers that mirror progress (it returns the exit code)."""
    cmd = ["node", "core/render/video.mjs", str(seg["dir"]), "--fps", str(fps), "--workers", str(workers), "--size", size,
           "--q", "slot=1", "--out", str(raw)]
    rc = run(cmd, lib()) if run else subprocess.run(cmd, cwd=lib(), stdout=subprocess.DEVNULL).returncode
    if rc:
        raise subprocess.CalledProcessError(rc, cmd)
    return raw


def fit(raw: Path, out: Path, n: int, enc: list[str], size: str = "1920x1080", fps: int = FPS) -> int:
    """Encode `raw` to exactly `n` frames at `size` with the caller's encoder arguments, so the piece joins the film
    without moving the sound: a page that ran short holds its last frame, one that ran long is cut. Returns how many
    frames the page actually drew."""
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", str(raw)], capture_output=True, text=True).stdout.strip()
    got = int(got) if got.isdigit() else -1
    w, h = size.split("x")
    vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,tpad=stop_mode=clone:stop_duration={n / fps + 1:.3f}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-vf", vf, "-frames:v", str(n), *enc, "-r", str(fps), "-an", str(out)],
                   check=True)
    return got


def stills(seg: dict, times: list[float], outdir: Path, size: str = "1920x1080") -> dict:
    """One frame of the insert per film time in `times`; returns {time: Path}. write_slot must have run."""
    outdir.mkdir(parents=True, exist_ok=True)
    local = {t: f"{max(0.0, t - seg['t0']):.2f}" for t in times}
    pre = f"ins_{seg['id']}_"
    subprocess.run(["node", "core/render/still.mjs", str(seg["dir"]), *sorted(set(local.values())), "--size", size, "--q", "slot=1",
                    "--out", str(outdir), "--prefix", pre], cwd=lib(), check=True, stdout=subprocess.DEVNULL)
    return {t: outdir / f"{pre}{local[t]}.jpg" for t in times}


def render_range(base_clip, segs: list[dict], t0: float, t1: float, out: Path, workers: int | str = 3, size: str = "1920x1080"):
    """The silent picture of [t0, t1) with the inserts cut in, for previews (the hook of the direction pack).
    `base_clip(a, b, path)` renders the channel's own look. With no insert in range it is one call to base_clip."""
    parts = split(t0, t1, segs)
    if all(p[0] == "base" for p in parts):
        return base_clip(t0, t1, out)
    files = []
    for i, (kind, a, b, seg) in enumerate(parts):
        f = out.with_name(f"{out.stem}_p{i:02d}.mp4")
        if kind == "base":
            base_clip(a, b, f)
        else:
            raw = out.with_name(f"{out.stem}_p{i:02d}_raw.mp4")
            render(seg, raw, workers, size)
            n = min(frames(seg), round((t1 - a) * FPS))        # an insert that runs past the end of the range is cut there
            fit(raw, f, n, ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p"], size)
            raw.unlink()
        files.append(f)
    ins = [x for f in files for x in ("-i", str(f))]
    w, h = size.split("x")
    chain = "".join(f"[{i}:v]scale={w}:{h},setsar=1,fps={FPS}[v{i}];" for i in range(len(files)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                    chain + "".join(f"[v{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=1:a=0[v]",
                    "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", str(out)], check=True)
    for f in files:
        f.unlink()


def job_hint(channel_dir: Path, root: Path) -> str:
    """Words for a writing job when the channel's palette is on ('' otherwise)."""
    S = settings_of(channel_dir)
    if not S["enabled"] or not S["styles"]:
        return ""
    bible = (Path(channel_dir) / "bible").relative_to(root)
    pal = "; ".join(f"`{k}`" + (f" ({v})" if v else "") for k, v in S["styles"].items())
    lo, hi = (list(S["seconds"]) + [0, 0])[:2]
    return (f" Insert styles: this channel allows up to {S['max_per_film']} set pieces per film ({lo}-{hi} s each) drawn in "
            f"another look: {pal}. `{bible}/animation.md` (Insert styles) says when one earns its place; most films need "
            "two or three, and the channel's own look carries the rest. To use one, add it to `inserts.json` in the video "
            "folder (`id`, `style`, `at`, `until` as narration cues, `label`) and write its page "
            "`inserts/<id>/index.html` to `$LIB/styles/<style>/STYLE.md` and `$LIB/TECHNIQUE.md`, with a story and "
            "shots of this film, never the style's demo: `window.DUR` is `len` from `slot.json` beside the page, which "
            "also carries the captions spoken over the insert. Check with "
            "`tools/direction.py inserts <channel> <video>`, which lints them and renders two stills of each into "
            "`direction/inserts/`; look at them. The owner's requests for a scene in a given look are in review-notes.md.")

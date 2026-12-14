"""Short variants: one Short in several looks, same narration, words and music (13 Dec 2026).

Why: the owner wants to see a Short drawn in more than one look and pick one, or leave notes on one of them.
Nothing here is particular to a channel: a channel's short_build.py (`--variant <look>`) supplies the Short's timing doc
(`dur`, `audio`, `caps`, `music`) and calls `build`; the dashboard (tools/actions.py `short_pick_look`) calls `pick`.

Layout (inside the film folder, so a render worker sends it back with the film):
  shorts/<id>/variants/<look>/look.json     {"style": "<look>", "label": "...", "why": "..."}
  shorts/<id>/variants/<look>/page/         the look's own page at 1080x1920 (Lemo-Opuscar contract; reads slot.json beside it,
                                            like an insert, pipeline/inserts.py); window.DUR must equal slot.len
  shorts/variants/<id>--<look>.mp4          the Short in that look (narration.wav + the canonical Short's music bed, -14 LUFS)
  shorts/variants/<id>--<look>_reel.mp4     its Reel cut (< 10 MB)
  shorts/variants/<id>--<look>.jpg          poster
Manifest (shorts/shorts.json) entry of the Short:
  "variants": [{"look", "label", "why", "file", "reel_file", "poster", "seconds", "original": bool, "built": "YYYY-MM-DD HH:MM"}],
  "chosen": "<look>"                        set by `pick`; the picked variant's files become the Short's own `<id>.mp4` / `<id>_reel.mp4`
`original` is the Short as it was before any variant was made (kept so a pick can be undone).
A look must be in the channel's palette (`bible/rules.yaml` `inserts: styles:`); the palette's `enabled` switch is about inserts in
long films and is not required. Approving, scheduling and posting stay the owner's: `pick` refuses an approved, scheduled or uploaded Short.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from pipeline import inserts
from pipeline import shorts as manifest

ROOT = Path(__file__).resolve().parents[1]
VW, VH, FPS = 1080, 1920, 24
ORIGINAL = "original"


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def scoped(cmd: list) -> list:
    """memory-capped like every render on the shared server (SHORTS_NO_SCOPE=1 to skip)"""
    if shutil.which("systemd-run") and not os.environ.get("SHORTS_NO_SCOPE"):
        return ["systemd-run", "--scope", "-q", "-p", f"MemoryMax={os.environ.get('SHORTS_MEM', '2500M')}", *cmd]
    return cmd


def _run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd)[:200], flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


# ------------------------------------------------------------------------------------------------ paths
def check_look(look: str) -> None:
    if not inserts.ID_RE.fullmatch(look or "") or look == ORIGINAL:
        raise ValueError(f"`{look}` is not a look name")


def folder(vdir: Path, sid: str, look: str) -> Path:
    return Path(vdir) / "shorts" / sid / "variants" / look


def files(vdir: Path, sid: str, look: str) -> dict:
    base = Path(vdir) / "shorts" / "variants"
    return {"file": base / f"{sid}--{look}.mp4", "reel_file": base / f"{sid}--{look}_reel.mp4", "poster": base / f"{sid}--{look}.jpg"}


def palette_error(channel_dir: Path, look: str) -> str:
    S = inserts.settings_of(channel_dir)
    if look not in S["styles"]:
        return f"the look `{look}` is not in this channel's palette ({', '.join(sorted(S['styles'])) or 'empty'}); add it on the dashboard (Playbook, Settings) or pass --force"
    return ""


def protected(entry: dict) -> str:
    """why this Short's own files must not change (approved, scheduled or uploaded), or ''"""
    return ", ".join(w for w, on in (("approved", entry.get("approved")), (f"scheduled {entry.get('schedule_ist')}", entry.get("schedule_ist")),
                                     (f"uploaded ({entry.get('youtube_id')})", entry.get("youtube_id"))) if on)


# ------------------------------------------------------------------------------------------------ manifest
def variants_of(entry: dict) -> list[dict]:
    return list(entry.get("variants") or [])


def _entry(m: dict, sid: str) -> dict:
    e = next((s for s in m["shorts"] if s.get("id") == sid), None)
    if e is None:
        raise ValueError(f"no Short {sid} in shorts.json")
    return e


def _upsert(vdir: Path, sid: str, rec: dict) -> None:
    m = manifest.load(vdir)
    e = _entry(m, sid)
    vs = [v for v in variants_of(e) if v.get("look") != rec["look"]]
    vs.append(rec)
    vs.sort(key=lambda v: (not v.get("original"), v.get("look")))
    e["variants"] = vs
    manifest.save(vdir, m)


def poster(video: Path, out: Path, at: float = 1.4) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    for t in (at, 0):      # a clip shorter than `at` has no frame there
        _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", video, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", out])
        if out.exists() and out.stat().st_size:
            return


def ensure_original(vdir: Path, sid: str, label: str = "Current version") -> dict | None:
    """keep the Short as it is now (before the first variant) as the `original` variant, so picking another look can be undone"""
    vdir = Path(vdir)
    m = manifest.load(vdir)
    e = _entry(m, sid)
    if any(v.get("original") for v in variants_of(e)):
        return None
    src, reel = vdir / "shorts" / e["file"], vdir / "shorts" / (e.get("reel_file") or f"{sid}_reel.mp4")
    if not src.exists():
        return None
    f = files(vdir, sid, ORIGINAL)
    f["file"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, f["file"])
    if reel.exists():
        shutil.copy2(reel, f["reel_file"])
    poster(f["file"], f["poster"])
    rec = {"look": ORIGINAL, "label": label, "why": "The Short before the looks were made.", "original": True,
           "style": e.get("style") or "", "file": f["file"].name, "reel_file": f["reel_file"].name if reel.exists() else "",
           "poster": f["poster"].name, "seconds": e.get("seconds"), "built": now()}
    _upsert(vdir, sid, rec)
    return rec


# ------------------------------------------------------------------------------------------------ build
def _tree_hash(h, root: Path) -> None:
    for f in sorted(root.rglob("*")) if root.is_dir() else []:
        if f.is_file() and not any(p.startswith(".") for p in f.relative_to(root).parts):
            h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())


def variant_key(vdir: Path, sid: str, look: str, doc: dict) -> str:
    sd = Path(vdir) / "shorts" / sid
    h = hashlib.sha1(json.dumps({k: doc.get(k) for k in ("dur", "audio", "caps")}, sort_keys=True).encode())
    _tree_hash(h, folder(vdir, sid, look) / "page")
    h.update((folder(vdir, sid, look) / "look.json").read_bytes())
    if (sd / "variants" / "sfx.json").is_file():
        h.update((sd / "variants" / "sfx.json").read_bytes())
    for n in ("narration.wav", "music.json"):
        if (sd / n).is_file():
            h.update(n.encode() + (sd / n).read_bytes())
    return h.hexdigest()[:16]


def music_sheet(vdir: Path, sid: str, slug: str, doc: dict) -> list:
    """the canonical Short's own cue sheet (shorts/<id>/music.json) when it has one, so every look carries the SAME bed;
    otherwise what pipeline/music.py picks for the Short's need"""
    sd = Path(vdir) / "shorts" / sid
    p = sd / "music.json"
    if p.exists():
        try:
            picks = json.loads(p.read_text()).get("picks") or []
            out = [{**x, "file": ROOT / x["file"] if not Path(x["file"]).is_absolute() else Path(x["file"])} for x in picks]
            if out and all(Path(x["file"]).exists() for x in out):
                return out
        except (ValueError, KeyError):
            pass
    from pipeline import music
    return music.sheet(slug, doc.get("music"), float(doc["dur"]), video=f"{Path(vdir).name}/{sid}", kind="short", log=False)


def mix_and_encode(slug: str, picture: Path, wav: Path, sheet: list, dur: float, out: Path, reel: Path, sfx: Path | None = None) -> None:
    """narration + the ducked music bed under it, loudnorm -14 LUFS, muxed onto the picture: the main file and the < 10 MB Reel"""
    from pipeline import music
    vg = ""
    if sfx:      # effects are levelled against a voice at -14 LUFS (channel mixers do the same): bring the narration there first
        from pipeline.stages import render as R
        vg = f",volume={-14.0 - R._lufs(wav):.2f}dB"
    inputs, fl = ["-i", str(wav)], [f"[1:a]aresample=48000,pan=stereo|c0=c0|c1=c0{vg},apad=whole_dur={dur}[nar]"]
    lvl, duck_f = music.short_bed(slug)
    XF = 1.5
    for j, m in enumerate(sheet):
        a = max(0.0, m["at"] - (XF / 2 if j else 0)); b = sheet[j + 1]["at"] + XF / 2 if j + 1 < len(sheet) else dur
        L, ms = round(b - a, 3), int(a * 1000)
        inputs += ["-stream_loop", "-1", "-ss", f"{m['start']:.2f}", "-i", str(m["file"])]
        fo = 1.0 if j == len(sheet) - 1 else XF
        fl.append(f"[{j + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={m.get('gain_db', 0)}dB,atrim=0:{L},asetpts=N/SR/TB,"
                  f"afade=t=in:d={0.05 if j == 0 else XF},afade=t=out:st={max(0, L - fo):.2f}:d={fo},adelay={ms}|{ms}[m{j}]")
    if sheet:
        fl.append(f"{''.join(f'[m{j}]' for j in range(len(sheet)))}amix=inputs={len(sheet)}:normalize=0:duration=longest,"
                  f"apad=whole_dur={dur},atrim=0:{dur},volume={lvl}dB[mus]")
        fl += ["[nar]asplit=2[n1][n2]", f"[mus][n2]{duck_f}[duck]"]
        mixes = ["[n1]", "[duck]"]
    else:
        mixes = ["[nar]"]
    if sfx:                      # the channel's sound effects on the Short's cues (a wav of `dur` seconds)
        inputs += ["-i", str(sfx)]
        fl.append(f"[{len(sheet) + 2}:a]aresample=48000,aformat=channel_layouts=stereo[sfx]")
        mixes.append("[sfx]")
    fl.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1:LRA=11,afade=t=out:st={dur - .5:.2f}:d=0.5[a]")
    venc = os.environ.get("VENC") or ("libx264" if sys.platform.startswith("linux") else "h264_videotoolbox")
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(picture), *inputs, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]", "-t", f"{dur}",
            "-r", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    vq = ["-crf", "19", "-preset", "medium"] if venc == "libx264" else ["-b:v", "10M"]
    _run(scoped(base + ["-c:v", venc, *vq, "-c:a", "aac", "-b:a", "192k", str(out)]))
    kbps = max(int((9.4 * 8 * 1024) / dur) - 128, 300)
    _run(scoped(base + ["-c:v", venc, "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k", str(reel)]))


def build(slug: str, channel_dir: Path, vdir: Path, sid: str, look: str, doc: dict, force_palette: bool = False, sfx=None) -> dict:
    """render one look of a Short from its page, mix the Short's narration + music, register the variant. `doc` is the channel's
    timing doc of the Short. `sfx(work_dir) -> wav path | None` is the channel's sound-effect track for the Short (the same cues for every look): dur (seconds incl. tail), audio, caps ([[start, end, text]]), music. Skipped when nothing it depends on changed."""
    check_look(look)
    vdir, sd = Path(vdir), Path(vdir) / "shorts" / sid
    err = "" if force_palette else palette_error(channel_dir, look)
    if err:
        raise SystemExit(err)
    fd = folder(vdir, sid, look)
    if not (fd / "page" / "index.html").exists():
        raise SystemExit(f"{fd / 'page' / 'index.html'} is missing: write the look's page first (Lemo-Opuscar contract, reads slot.json)")
    if not (fd / "look.json").exists():
        (fd / "look.json").write_text(json.dumps({"style": look, "label": look.replace("-", " ").title()}, indent=1))
    meta = json.loads((fd / "look.json").read_text())
    ensure_original(vdir, sid)
    out = files(vdir, sid, look)
    out["file"].parent.mkdir(parents=True, exist_ok=True)
    seg = {"id": f"{sid}-{look}", "style": look, "label": look, "t0": 0.0, "t1": float(doc["dur"]), "dir": fd / "page"}
    inserts.write_slot(seg, doc["caps"], fps=FPS)
    key, kf = variant_key(vdir, sid, look, doc), fd / "output.key"
    if not (kf.exists() and kf.read_text().strip() == key and all(p.exists() for p in out.values())):
        tmp, part = fd / "picture.mp4", fd / "picture.page.mp4"
        ph = hashlib.sha1(json.dumps({k: doc.get(k) for k in ("dur", "caps")}, sort_keys=True).encode())
        _tree_hash(ph, fd / "page")
        pkey, pkf = ph.hexdigest()[:16], fd / "picture.key"
        if not (tmp.exists() and pkf.exists() and pkf.read_text().strip() == pkey):     # only the sound changed: keep the picture
            inserts.render(seg, part, os.environ.get("WORKERS", "2"), f"{VW}x{VH}", FPS,
                           run=lambda cmd, cwd: subprocess.run(scoped(cmd), cwd=cwd).returncode)
            inserts.fit(part, tmp, round(float(doc["dur"]) * FPS), ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p"], f"{VW}x{VH}", FPS)
            part.unlink(missing_ok=True)
            pkf.write_text(pkey + "\n")
        mix_and_encode(slug, tmp, sd / "narration.wav", music_sheet(vdir, sid, slug, doc), float(doc["dur"]), out["file"], out["reel_file"],
                       sfx=sfx(fd) if sfx else None)
        poster(out["file"], out["poster"])
        kf.write_text(key + "\n")
    rec = {"look": look, "label": meta.get("label") or look, "why": meta.get("why") or "", "style": look, "file": out["file"].name,
           "reel_file": out["reel_file"].name, "poster": out["poster"].name, "seconds": doc.get("audio"), "built": now()}
    _upsert(vdir, sid, rec)
    try:
        from pipeline import events
        events.emit("short_variants", "built", channel=slug, video=vdir.name, ref=f"{sid}/{look}", title=f"{sid} in {look}")
    except Exception:
        pass
    return rec


# ------------------------------------------------------------------------------------------------ pick
def pick(slug: str, vdir: Path, sid: str, look: str, via: str = "dashboard") -> str:
    """make a variant the Short's own files (<id>.mp4, <id>_reel.mp4) so approval, scheduling and release work unchanged.
    The Reel is the variant's own; when it has none it is cut from the main file. Does not approve anything."""
    vdir = Path(vdir)
    m = manifest.load(vdir)
    e = _entry(m, sid)
    why = protected(e)
    if why:
        raise ValueError(f"{sid} is {why}: its files are not changed after approval")
    v = next((x for x in variants_of(e) if x.get("look") == look), None)
    if not v:
        raise ValueError(f"{sid} has no look `{look}`")
    base = vdir / "shorts" / "variants"
    src = base / v["file"]
    if not src.exists():
        raise ValueError(f"the file of look `{look}` is missing: {src.name}")
    dst, dreel = vdir / "shorts" / e["file"], vdir / "shorts" / (e.get("reel_file") or f"{sid}_reel.mp4")
    ensure_original(vdir, sid)
    for s, d in ((src, dst),):
        t = d.with_name(d.name + ".pick.tmp")
        shutil.copy2(s, t); os.replace(t, d)
    rsrc = base / v["reel_file"] if v.get("reel_file") else None
    t = dreel.with_name(dreel.name + ".pick.tmp")
    if rsrc and rsrc.exists():
        shutil.copy2(rsrc, t)
    else:                                                                     # no Reel of its own: cut one from the main file
        dur = float(v.get("seconds") or 50) + .6
        kbps = max(int((9.4 * 8 * 1024) / dur) - 128, 300)
        _run(scoped(["ffmpeg", "-v", "error", "-y", "-i", src, "-c:v", "libx264", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2 * kbps}k",
                     "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-f", "mp4", t]))
    os.replace(t, dreel)
    m = manifest.load(vdir)
    e = _entry(m, sid)
    e["chosen"] = look
    e["reel_file"] = dreel.name
    if v.get("original") and not v.get("style"):
        e.pop("style", None)
    else:
        e["style"] = v.get("style") or look
    manifest.save(vdir, m)
    try:
        from pipeline import events
        events.emit("short_variants", "picked", channel=slug, video=vdir.name, ref=f"{sid}/{look}", title=f"{sid}: look {look} picked", why=via)
    except Exception:
        pass
    return f"{sid}: look “{v.get('label') or look}” is now the Short's own file (not approved yet)"


# ------------------------------------------------------------------------------------------------ renders after narration
def _active_job(rq, slug: str, sid: str, looks: bool) -> str:
    """id of an active render:short job of this channel whose title names the Short (looks jobs say "looks")"""
    for j in rq.load()["jobs"]:
        if j["status"] in rq.ACTIVE and j.get("channel") == slug and j.get("kind") == "render:short" and sid in (j.get("title") or "") \
                and ("looks" in (j.get("title") or "").lower()) == looks:
            return j["id"]
    return ""


def queue_renders(slug: str, vdir: Path, sid: str, native_argv: list, look_argv=None, *, now_fn=None) -> dict:
    """After the Short's narration is back and its check passed: queue its own render (render:short, video=<film>, never the Short's
    subfolder: remote outputs would be lost) and, when the manifest entry has `looks` whose variant pages are written (variants/<look>/page), one look render. dedupe=False: Shorts of one film (`_radar`) must not collapse into one job; jobs of one
    channel+video run one at a time in queue order, so the looks follow the native render. `look_argv(looks_csv) -> argv` is the channel's.
    Idempotent: skipped while an active job names the Short, or when the output is newer than narration.wav. Returns {"native": id|"", "looks": id|"", "skipped": {...}}."""
    from pipeline import events, renderq as rq
    vdir = Path(vdir)
    film = vdir.name
    wav = vdir / "shorts" / sid / "narration.wav"
    wav_t = wav.stat().st_mtime if wav.exists() else 0.0
    res = {"native": "", "looks": "", "skipped": {}}

    def fresh(paths) -> bool:
        paths = [Path(p) for p in paths]
        return bool(paths) and all(p.exists() and p.stat().st_mtime > wav_t for p in paths)

    nat_out = [vdir / "shorts" / f"{sid}.mp4", vdir / "shorts" / f"{sid}_reel.mp4"]
    act = _active_job(rq, slug, sid, False)
    if act:
        res["skipped"]["native"] = f"job {act} is active"
    elif fresh(nat_out):
        res["skipped"]["native"] = "output is newer than narration.wav"
    else:
        res["native"] = rq.submit(channel=slug, video=film, kind="render:short", title=f"Short render: {sid}", argv=list(native_argv), dedupe=False)

    entry = next((s for s in manifest.load(vdir).get("shorts", []) if s.get("id") == sid), {})
    # every listed look whose page is under variants/<look>/page (13 Dec, operator: Fallen Crowns keeps its first look's page in the Short's
    # own folder, Mark2Market lists only variant looks, so slicing off the first look dropped a Mark2Market look)
    looks = [x for x in (entry.get("looks") or []) if (folder(vdir, sid, x) / "page" / "index.html").exists()]
    if looks and look_argv:
        act = _active_job(rq, slug, sid, True)
        outs = [p for x in looks for p in files(vdir, sid, x).values()]
        if act:
            res["skipped"]["looks"] = f"job {act} is active"
        elif fresh(outs):
            res["skipped"]["looks"] = "outputs are newer than narration.wav"
        else:
            csv = ",".join(looks)
            res["looks"] = rq.submit(channel=slug, video=film, kind="render:short", title=f"Short looks: {sid}", argv=list(look_argv(csv)), dedupe=False)
    if res["native"] or res["looks"]:
        events.emit("short_variants", "renders_queued", channel=slug, video=film, ref=sid, title=f"Short {sid}: renders queued after narration",
                    native=res["native"], looks=res["looks"])
    return res

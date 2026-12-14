"""Music library: one tagged catalog for every channel, video and Short.

Every piece of work says what it needs (a *need*) and the resolver picks a track the channel may use:

    need = "tense"                                    # shorthand for {"mood": "tense"}
    need = {"mood": ["tense", "somber"],              # any of these moods
            "energy": "low" | "mid" | "high" | "rising" | "falling" | 0.0-1.0,
            "feel": "war drums, low strings",         # free words matched against the track's tags and description
            "track": "<catalog id>"}                  # an explicit choice (an agent ran `tools/music.py find` first)

Files
  assets/music/catalog.json   one entry per track: where it came from, licence, who may use it, measured shape
                              (length, BPM, energy curve, cut points) and words (moods, tags, one-line description).
                              Built and updated by `python tools/music.py index`; tags edited with `tools/music.py tag`.
  assets/music/sources.yaml   each library (Epidemic, Pixabay, YouTube Audio Library, ...): licence summary, whether a
                              credit line is needed, and which channels it is cleared for ("*" = every channel).
  assets/music/inbox/<source>/  drop downloaded tracks here; `index` moves them into assets/music/<source>/ as pending.
  assets/music/usage.jsonl    every pick (channel, video, segment, track), so a channel does not reuse a track too soon.
  channels/<slug>/bible/rules.yaml `music:`   the channel's taste: allowed sources, moods, words to avoid or prefer,
                              defaults for long films and Shorts, how many recent videos a track sits out.

A track is used only when (1) its status is "approved" (the owner approves pending tracks on the dashboard), (2) its
source (or the track itself) is cleared for the channel, (3) the channel's bible allows the source, and (4) none of the
channel's `avoid` words match it. Nothing falls back to an uncleared track: no allowed track means no music bed.
"""
from __future__ import annotations

import datetime as _dt
import json
import random
import re
import subprocess
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
MDIR = ROOT / "assets" / "music"
CATALOG = MDIR / "catalog.json"
SOURCES = MDIR / "sources.yaml"
USAGE = MDIR / "usage.jsonl"
INBOX = MDIR / "inbox"
AUDIO_EXT = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}
MOODS = ["tense", "curious", "somber", "warm", "triumphant", "ambient", "mysterious", "epic", "dark", "hopeful",
         "playful", "melancholic", "urgent", "reflective", "majestic"]
REF_LUFS = -10.5        # loudness the mixers' fixed levels were tuned on (the Epidemic beds); sheet() adds gain_db
ENERGY_WORDS = {"low": 0.2, "calm": 0.2, "mid": 0.5, "medium": 0.5, "high": 0.8, "intense": 0.9}

# ---------------------------------------------------------------- catalog and settings


def load() -> dict:
    if CATALOG.exists():
        return json.loads(CATALOG.read_text(encoding="utf-8"))
    return {"version": 1, "tracks": []}


def save(cat: dict):
    cat["tracks"].sort(key=lambda t: t["id"])
    tmp = CATALOG.with_suffix(".tmp")
    # one track per line: small diffs, and the long measurement arrays do not take a line per number
    body = ",\n".join("  " + json.dumps(t, ensure_ascii=False) for t in cat["tracks"])
    head = {k: v for k, v in cat.items() if k != "tracks"}
    tmp.write_text(json.dumps(head)[:-1] + (", " if head else "") + '"tracks": [\n' + body + "\n]}\n", encoding="utf-8")
    tmp.replace(CATALOG)


def sources() -> dict:
    return (yaml.safe_load(SOURCES.read_text(encoding="utf-8")) or {}) if SOURCES.exists() else {}


def by_id(cat: dict | None = None) -> dict:
    return {t["id"]: t for t in (cat or load())["tracks"]}


def path(t: dict) -> Path:
    return ROOT / t["file"]


def channel_rules(slug: str) -> dict:
    """The `music:` block of the channel's bible (empty when the channel has none)."""
    for p in (ROOT / "channels" / slug / "bible" / "rules.yaml", ROOT / "channels" / "_upcoming" / slug / "bible" / "rules.yaml"):
        if p.exists():
            return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("music") or {}
    return {}


SHORT_LEVEL_DB = -11.0  # a Short's bed before ducking when rules.yaml music.short.level_db is unset (12 Dec 2026: -19 was inaudible on a phone)
SHORT_DUCK_DB = 4.0     # target dip of the bed while the voice speaks (rules.yaml music.short.duck_db overrides)


def short_bed(slug: str) -> tuple[float, str]:
    """(bed level in dB before ducking, sidechaincompress filter) for a Short's music under its narration.
    level_db (the playbook's number, else SHORT_LEVEL_DB; -11 puts the bed about 5 dB under the voice in pauses; no hidden
    offset, so the playbook says what the mix does); the compressor then dips it by
    about duck_db (default SHORT_DUCK_DB) while the voice speaks: roughly 9 dB under the voice, 5 dB in pauses.
    Shorts only; long films keep their own mixing."""
    sh = channel_rules(slug).get("short") or {}
    lvl = float(sh.get("level_db", SHORT_LEVEL_DB))
    duck = max(0.0, float(sh.get("duck_db", SHORT_DUCK_DB)))
    ratio = 1.0 + duck / 3.0      # calibrated on -14 LUFS narration: ratio 2.3 dips the bed about 4 dB
    return lvl, f"sidechaincompress=threshold=0.02:ratio={ratio:.2f}:attack=60:release=400"


def slug_of(video_dir: Path) -> str:
    """channels/<slug>/videos/<id> -> slug"""
    p = Path(video_dir).resolve()
    return p.parent.parent.name if p.parent.name == "videos" else p.parent.name


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


# ---------------------------------------------------------------- who may use what


def cleared(t: dict, slug: str, srcs: dict | None = None) -> bool:
    srcs = srcs if srcs is not None else sources()
    ch = t.get("cleared_channels") or (srcs.get(t.get("source"), {}) or {}).get("cleared_channels") or []
    return ch == "*" or "*" in ch or slug in ch


def _words(t: dict) -> str:
    return " ".join([t.get("title", ""), t.get("artist", ""), t.get("description", ""), " ".join(t.get("tags", [])),
                     " ".join(t.get("moods", []))]).lower()


def usable(slug: str, kind: str = "bed", cat: dict | None = None) -> list:
    """Tracks this channel may use: approved, cleared, from an allowed source, no avoided words."""
    rules, srcs = channel_rules(slug), sources()
    allow_src = rules.get("sources")
    avoid = [w.lower() for w in rules.get("avoid", [])]
    out = []
    for t in (cat or load())["tracks"]:
        if t.get("status") != "approved" or t.get("kind", "bed") != kind or not path(t).exists():
            continue
        if not cleared(t, slug, srcs) or (allow_src and t.get("source") not in allow_src):
            continue
        w = _words(t)
        if any(re.search(rf"\b{re.escape(a)}\b", w) for a in avoid):
            continue
        out.append(t)
    return out


# ---------------------------------------------------------------- search


def norm_need(need) -> dict:
    if need is None:
        return {}
    if isinstance(need, str):
        return {"mood": [need]}
    n = dict(need)
    if isinstance(n.get("mood"), str):
        n["mood"] = [m.strip() for m in n["mood"].split(",") if m.strip()]
    return n


def _energy_target(e):
    if e is None:
        return None
    if isinstance(e, (int, float)):
        return float(e)
    return ENERGY_WORDS.get(str(e).lower())


def recent_ids(slug: str, videos: int, current: str = "") -> set:
    """Tracks this channel used in its last `videos` videos (not the current one). Read from the video folders
    (state.json music_ids for run.py films, music.json for films and Shorts built by a channel's own builder), which
    come back from the render workers; usage.jsonl adds picks made on this machine."""
    if videos <= 0:
        return set()
    vdir = ROOT / "channels" / slug / "videos"
    found = []   # (mtime, video, ids)
    for f in list(vdir.glob("*/state.json")) + list(vdir.glob("*/music.json")) + list(vdir.glob("*/shorts/*/music.json")):
        try:
            js = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        ids = (js.get("music_ids") or {}).values() if f.name == "state.json" else [m["id"] for m in js.get("picks", [])]
        vid = f.parent.name if f.parent.parent.name == "videos" else f.parent.parent.parent.name
        if ids and vid != current:
            found.append((f.stat().st_mtime, vid, set(ids)))
    if USAGE.exists():
        for line in USAGE.read_text(encoding="utf-8").splitlines()[-2000:]:
            try:
                u = json.loads(line)
            except ValueError:
                continue
            if u.get("channel") == slug and u.get("video") != current:
                v = str(u.get("video", "")).split("/")[0]
                found.append((_dt.datetime.fromisoformat(u["at"]).timestamp(), v, {u["track"]}))
    found.sort(key=lambda x: -x[0])
    seen, out = [], set()
    for _, vid, ids in found:
        if vid not in seen:
            if len(seen) >= videos:
                break
            seen.append(vid)
        out |= ids
    return out


def score(t: dict, need: dict, seconds: float | None = None, prefer: list = ()) -> tuple[float, list]:
    """Higher is better. Returns (score, reasons)."""
    s, why = 0.0, []
    moods = need.get("mood") or []
    if moods:
        hit = [m for m in moods if m in t.get("moods", [])]
        if hit:
            s += 3.0 - 0.5 * moods.index(hit[0]); why.append("mood " + hit[0])
        else:
            s -= 2.0
    e = need.get("energy")
    if e is not None:
        tgt = _energy_target(e)
        if tgt is not None and t.get("energy") is not None:
            d = abs(t["energy"] - tgt)
            s += 2.0 * (1 - min(1.0, d / 0.5)); why.append(f"energy {t['energy']:.2f}")
        elif str(e).lower() in ("rising", "falling", "steady", "arc"):
            if t.get("shape") == str(e).lower():
                s += 2.0; why.append("shape " + t["shape"])
    feel = [w for w in re.findall(r"[a-z]+", str(need.get("feel", "")).lower()) if len(w) > 2]
    if feel:
        w = _words(t)
        hits = [f for f in feel if re.search(rf"\b{f}", w)]
        s += 1.5 * len(hits) / len(feel) * min(3, len(feel)); why += [f"'{h}'" for h in hits[:3]]
    pw = _words(t)
    ph = [p for p in prefer if re.search(rf"\b{re.escape(p.lower())}", pw)]
    if ph:
        s += 0.5 * min(2, len(ph)); why.append("prefer " + ph[0])
    if seconds:
        L = t.get("duration", 0)
        if L >= seconds:
            s += 0.5
        elif L < 0.5 * seconds:
            s -= 0.5; why.append("loops")
    return s, why


def find(slug: str, need=None, seconds: float | None = None, exclude=(), n: int = 5, kind: str = "bed",
         fresh: bool = True, current: str = "") -> list:
    """Ranked [(score, track, reasons)] of tracks the channel may use for this need."""
    need = norm_need(need)
    rules = channel_rules(slug)
    pool = usable(slug, kind)
    if need.get("track"):
        return [(99.0, t, ["named"]) for t in pool if t["id"] == need["track"]]
    allowed_moods = rules.get("moods")
    stale = recent_ids(slug, int(rules.get("repeat_window", 3)), current) if fresh else set()
    out = []
    for t in pool:
        if t["id"] in exclude:
            continue
        sc, why = score(t, need, seconds, rules.get("prefer", []))
        if allowed_moods and not set(t.get("moods", [])) & set(allowed_moods):
            sc -= 1.0
        if t["id"] in stale:
            sc -= 1.5; why.append("used recently")
        out.append((round(sc, 2), t, why))
    out.sort(key=lambda x: -x[0])
    return out[:n]


def pick(slug: str, segments: list, video: str = "", seed: str = "", log: bool = True) -> dict:
    """segments: [{"key": ..., "need": ..., "seconds": ...}] -> {key: track}. Never repeats a track inside one piece
    while another fits; among the top choices (within 0.75 of the best) the pick is seeded by `seed`, so re-runs agree."""
    rng = random.Random(seed or video)
    used, out = set(), {}
    for seg in segments:
        cur = (video or "").split("/")[0]
        ranked = find(slug, seg.get("need"), seg.get("seconds"), exclude=used, n=12, current=cur)
        if not ranked:
            ranked = find(slug, seg.get("need"), seg.get("seconds"), n=12, current=cur)   # library too small: repeat
        if not ranked:
            continue
        top = [r for r in ranked if r[0] >= ranked[0][0] - 0.75][:3]
        t = rng.choice(top)[1]
        out[seg["key"]] = t
        used.add(t["id"])
    if log and out:
        record(slug, video, {k: t["id"] for k, t in out.items()})
    return out


def sheet(slug: str, spec, total: float, video: str = "", kind: str = "long", log: bool = True,
          out_dir: Path | None = None) -> list:
    """A music cue sheet for a film or a Short: [{"at": s, "file": Path, "id": track id, "start": s into the track}].

    spec (already cue-resolved to seconds by the caller):
      None                          the channel's default need (bible music.<kind>.default)
      "<track id>" | "<path>"       one track for the whole piece (a path must be in the catalog and cleared)
      {need}                        one track for the whole piece
      [{"at": s, "track": id|path} | {"at": s, "need": {...}} | {"at": s, "mood": ...}, ...]   sections
      [] or "none"                  no music
    Shorts (kind "short") start the track at a cut point that already has energy (bible music.short.energy_min)."""
    rules = channel_rules(slug)
    krules = rules.get(kind) or {}
    if spec in ([], "none", False):
        return []
    if spec is None:
        spec = krules.get("default") or {}
    if not isinstance(spec, list):
        spec = [{"at": 0, **({"track": spec} if isinstance(spec, str) else {"need": spec})}]
    ids = by_id()
    secs = sorted(spec, key=lambda e: float(e.get("at", 0)))
    segs = []
    for k, e in enumerate(secs):
        at = float(e.get("at", 0))
        end = float(secs[k + 1].get("at", total)) if k + 1 < len(secs) else total
        tr = e.get("track")
        if tr and tr not in ids:                         # a path: look it up in the catalog
            tr = id_for_file(ROOT / tr if not Path(tr).is_absolute() else tr) or tr
        need = {"track": tr} if tr else norm_need(e.get("need") or {k2: v for k2, v in e.items() if k2 != "at"})
        segs.append({"key": f"{k:02d}@{at:g}", "need": need, "seconds": end - at, "at": at})
    picks = pick(slug, segs, video=video, seed=video or slug, log=log)
    out = []
    for s in segs:
        t = picks.get(s["key"])
        if not t:
            continue
        st = best_start(t, krules.get("energy_min"), s["seconds"]) if kind == "short" else 0.0
        # gain_db: brings this track to the loudness of the reference library (REF_LUFS) before the mixer's own level,
        # so a quiet generated take and a loud library track sit at the same level under the voice
        out.append({"at": s["at"], "file": path(t), "id": t["id"], "start": st,
                    "gain_db": round(REF_LUFS - float(t.get("lufs") if t.get("lufs") not in (None, -70.0) else REF_LUFS), 1)})
    if out_dir is not None and log:   # the record recent_ids() reads (it travels back from the render worker)
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (Path(out_dir) / "music.json").write_text(json.dumps({"kind": kind, "picks": [{**m, "file": str(m["file"].relative_to(ROOT))} for m in out]}, indent=1), encoding="utf-8")
    return out


def record(slug: str, video: str, picks: dict):
    now = _dt.datetime.now().isoformat(timespec="seconds")
    with USAGE.open("a", encoding="utf-8") as f:
        for k, tid in picks.items():
            f.write(json.dumps({"at": now, "channel": slug, "video": video, "segment": k, "track": tid}) + "\n")


def best_start(t: dict, energy_min: float | None = None, seconds: float = 0) -> float:
    """Where to start the track: its first cut point whose energy reaches energy_min (so a Short opens on energy),
    leaving `seconds` of music after it when possible; 0 otherwise."""
    pts = t.get("cut_points") or [0.0]
    curve, step = t.get("energy_curve") or [], t.get("curve_step", 2.0)
    room = max(0.0, t.get("duration", 0) - seconds)
    for p in pts:
        if p > room:
            break
        i = int(p / step)
        if energy_min is None or (i < len(curve) and curve[i] >= energy_min):
            return float(p)
    return 0.0


def credits(track_ids) -> str:
    """Description lines for the tracks that need a credit."""
    cat, srcs = by_id(), sources()
    lines = []
    for tid in dict.fromkeys(track_ids):
        t = cat.get(tid)
        if not t:
            continue
        c = t.get("credit") or ""
        if not c and (srcs.get(t.get("source"), {}) or {}).get("credit_required"):
            c = f'"{t.get("title")}" by {t.get("artist")} ({srcs[t["source"]].get("name", t["source"])})'
        if c and not c.lower().startswith("none"):
            lines.append(c)
    return "\n\n".join(lines)


def id_for_file(file: str | Path) -> str | None:
    rel = str(Path(file).resolve().relative_to(ROOT)) if Path(file).is_absolute() else str(file)
    return next((t["id"] for t in load()["tracks"] if t["file"] == rel), None)


# ---------------------------------------------------------------- measuring a track (numpy + ffmpeg only)

ASR, HOP, STEP = 11025, 512, 2.0


def _decode(p: Path) -> np.ndarray:
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", str(ASR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _lufs(p: Path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "loudnorm=print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    try:
        js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        return round(max(-70.0, float(js["input_i"])), 1)
    except (ValueError, KeyError):
        return -70.0


def measure(p: Path) -> dict:
    """Shape of a track: duration, BPM, raw activity per 2 s window, brightness, cut points. `energy` and
    `energy_curve` are filled by calibrate() relative to the whole catalog."""
    x = _decode(p)
    dur = len(x) / ASR
    n = (len(x) - 1024) // HOP
    if n < 8:
        return {"duration": round(dur, 2)}
    idx = np.arange(n)[:, None] * HOP + np.arange(1024)[None, :]
    win = np.hanning(1024).astype(np.float32)
    frames_rms, flux, cent, prev = [], [], [], None
    for a in range(0, n, 2048):                     # in blocks: a long track would not fit as one matrix
        fr = x[idx[a:a + 2048]] * win
        mag = np.abs(np.fft.rfft(fr, axis=1)).astype(np.float32)
        frames_rms.append(np.sqrt((fr ** 2).mean(axis=1)))
        lm = np.log1p(mag * 10)
        d = np.diff(np.vstack([prev[None] if prev is not None else lm[:1], lm]), axis=0)
        flux.append(np.maximum(d, 0).sum(axis=1)); prev = lm[-1]
        freqs = np.fft.rfftfreq(1024, 1 / ASR)
        cent.append((mag * freqs).sum(axis=1) / (mag.sum(axis=1) + 1e-9))
    rms, flux, cent = np.concatenate(frames_rms), np.concatenate(flux), np.concatenate(cent)
    fps = ASR / HOP
    # tempo: autocorrelation of the onset envelope, 60-180 BPM
    env = flux - np.convolve(flux, np.ones(16) / 16, mode="same")
    env = np.maximum(env, 0)
    env = env - env.mean()
    ac = np.correlate(env[: int(fps * 60)], env[: int(fps * 60)], mode="full")[len(env[: int(fps * 60)]) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 60)
    bpm = round(60 * fps / (lo + int(np.argmax(ac[lo:hi])))) if len(ac) > hi else None
    # per-window features
    w = int(STEP * fps)
    nw = max(1, len(rms) // w)
    rdb = np.array([20 * np.log10(rms[i * w:(i + 1) * w].mean() + 1e-6) for i in range(nw)])
    act = np.array([flux[i * w:(i + 1) * w].mean() for i in range(nw)])
    med = float(np.median(rdb))
    # cut points: the start, then windows where loudness jumps up after a quieter stretch (a new section)
    cuts = [0.0]
    for i in range(2, nw - 2):
        if rdb[i] - rdb[i - 2:i].mean() > 3 and rdb[i] > med - 6 and i * STEP - cuts[-1] >= 8:
            cuts.append(round(i * STEP, 1))
    intro = next((i * STEP for i in range(nw) if rdb[i] > med - 6), 0.0)
    return {"duration": round(dur, 2), "bpm": bpm, "lufs": _lufs(p), "brightness_hz": int(np.median(cent)),
            "dynamics_db": round(float(np.percentile(rdb, 95) - np.percentile(rdb, 10)), 1),
            "intro_s": round(intro, 1), "cut_points": cuts[:12], "curve_step": STEP,
            "_act": [round(float(a), 4) for a in act], "_rdb": [round(float(r), 2) for r in rdb]}


def calibrate(cat: dict):
    """energy (0-1) and energy_curve from raw activity + loudness, ranked against the whole catalog so the numbers
    mean the same for every track; shape from the curve's trend; measured words added to tags."""
    beds = [t for t in cat["tracks"] if t.get("_act")]
    if not beds:
        return
    act = np.concatenate([np.array(t["_act"]) for t in beds])
    rdb = np.concatenate([np.array(t["_rdb"]) - np.median(t["_rdb"]) for t in beds])
    a_lo, a_hi = np.percentile(act, 5), np.percentile(act, 95)
    r_lo, r_hi = np.percentile(rdb, 5), np.percentile(rdb, 95)
    bright = np.array([t.get("brightness_hz", 0) for t in beds])
    b_lo, b_hi = np.percentile(bright, 10), np.percentile(bright, 90)
    for t in beds:
        a = np.clip((np.array(t["_act"]) - a_lo) / (a_hi - a_lo + 1e-9), 0, 1)
        r = np.clip((np.array(t["_rdb"]) - np.median(t["_rdb"]) - r_lo) / (r_hi - r_lo + 1e-9), 0, 1)
        b = float(np.clip((t.get("brightness_hz", 0) - b_lo) / (b_hi - b_lo + 1e-9), 0, 1))
        bpm = t.get("bpm") or 90
        curve = 0.6 * a + 0.25 * r + 0.15 * b
        t["energy_curve"] = [round(float(c), 2) for c in curve]
        # whole-track energy: the body (skip a quiet intro), with tempo nudging it
        body = curve[int(t.get("intro_s", 0) / STEP):] if len(curve) > 4 else curve
        t["energy"] = round(float(np.clip(np.percentile(body, 60) + (bpm - 100) / 400, 0, 1)), 2)
        k = max(1, len(curve) // 3)
        first, mid, last = curve[:k].mean(), curve[k:-k].mean() if len(curve) > 2 * k else curve.mean(), curve[-k:].mean()
        t["shape"] = ("rising" if last - first > 0.15 else "falling" if first - last > 0.15 else
                      "arc" if mid - (first + last) / 2 > 0.12 else "steady")
        auto = {"low energy" if t["energy"] < 0.35 else "high energy" if t["energy"] > 0.65 else "mid energy",
                "slow" if bpm < 85 else "fast" if bpm > 125 else "mid tempo",
                "dark" if b < 0.3 else "bright" if b > 0.7 else "",
                "builds" if t["shape"] == "rising" else "", "wide dynamics" if t.get("dynamics_db", 0) > 15 else ""}
        t["auto_tags"] = sorted(a for a in auto if a)


# ---------------------------------------------------------------- building the catalog


def _guess_meta(f: Path) -> dict:
    """title/artist from the common download names: 'ES_Title - Artist.mp3', 'artist-title-12345.mp3' (Pixabay)."""
    stem = re.sub(r"^ES_", "", f.stem)
    if " - " in stem:
        title, artist = stem.rsplit(" - ", 1)
    else:
        stem = re.sub(r"[-_]\d{4,}$", "", stem)
        title, artist = stem.replace("_", " ").replace("-", " ").strip().title(), ""
    return {"title": title.strip(), "artist": artist.strip()}


def index(remeasure: bool = False, verbose: bool = True) -> dict:
    """Scan assets/music: import the inbox as pending, add files that have no entry, measure what is new
    (or everything with remeasure), drop entries whose file is gone, recalibrate energy across the catalog."""
    cat, srcs = load(), sources()
    have = {t["file"]: t for t in cat["tracks"]}
    # inbox/<source>/file -> assets/music/<source>/file, pending
    for sd in sorted(INBOX.iterdir()) if INBOX.exists() else []:
        if not sd.is_dir():
            continue
        dest = MDIR / sd.name
        for f in sorted(sd.iterdir()):
            if f.suffix.lower() not in AUDIO_EXT:
                continue
            dest.mkdir(exist_ok=True)
            tgt = dest / f.name
            meta = f.with_suffix(".json")       # optional sidecar: {"title", "artist", "url", "licence", "credit", "tags"}
            extra = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
            f.replace(tgt)
            if meta.exists():
                meta.unlink()
            rel = str(tgt.relative_to(ROOT))
            t = _new_entry(tgt, sd.name, srcs, status="pending", taken={x["id"] for x in cat["tracks"]})
            t.update({k: v for k, v in extra.items() if k in ("title", "artist", "url", "licence", "credit", "tags",
                                                                "description", "moods", "cleared_channels", "prompt", "seed",
                                                                "model", "generated_for")})
            cat["tracks"].append(t); have[rel] = t
            if verbose:
                print("inbox ->", rel, "(pending)")
    # files already in the library without an entry (the original mood folders hold Epidemic downloads)
    for f in sorted(MDIR.rglob("*")):
        if f.suffix.lower() not in AUDIO_EXT or "inbox" in f.relative_to(MDIR).parts:
            continue
        rel = str(f.relative_to(ROOT))
        if rel in have:
            continue
        top = f.relative_to(MDIR).parts[0]
        src = top if top in srcs else ("epidemic" if f.name.startswith("ES_") else "unknown")
        # the Epidemic tracks already in the mood folders were in use before the catalog: they start approved
        t = _new_entry(f, src, srcs, status="approved" if src == "epidemic" and top in MOODS + ["stingers"] else "pending",
                       taken={x["id"] for x in cat["tracks"]})
        if top in MOODS:
            t["moods"] = [top]
        if top == "stingers":
            t["kind"] = "stinger"
        cat["tracks"].append(t); have[rel] = t
        if verbose:
            print("new ->", rel, f"({t['status']})")
    gone = [t for t in cat["tracks"] if not path(t).exists()]
    for t in gone:
        if verbose:
            print("file gone, dropped:", t["file"])
    cat["tracks"] = [t for t in cat["tracks"] if path(t).exists()]
    for t in cat["tracks"]:
        if remeasure or "_act" not in t:
            if verbose:
                print("measuring", t["id"])
            t.update(measure(path(t)))
    calibrate(cat)
    save(cat)
    return cat


def _new_entry(f: Path, src: str, srcs: dict, status: str, taken: set = frozenset()) -> dict:
    m = _guess_meta(f)
    s = srcs.get(src, {}) or {}
    base = slugify(f"{m['title']}-{m['artist']}" if m["artist"] else m["title"]) or slugify(f.stem)
    base = base.removeprefix(f"{src[:3]}-")      # generated files are already named gen-...
    tid, k = f"{src[:3]}-{base}", 2
    while tid in taken:
        tid, k = f"{src[:3]}-{base}-{k}", k + 1
    return {"id": tid, "file": str(f.relative_to(ROOT)), "source": src, "kind": "bed",
            "title": m["title"], "artist": m["artist"], "licence": s.get("licence", ""), "credit": "",
            "status": status, "moods": [], "tags": [], "description": "",
            "added": _dt.date.today().isoformat()}


# ---------------------------------------------------------------- owner edits (dashboard Music page)


def set_status(track_id: str, status: str, note: str = "") -> dict:
    """Approve or reject one track (the owner's decision, made on the dashboard). Returns the updated track."""
    if status not in ("approved", "rejected", "pending"):
        raise ValueError(f"status must be approved, rejected or pending, not {status!r}")
    cat = load()
    t = by_id(cat).get(track_id)
    if t is None:
        raise ValueError(f"unknown track {track_id!r}")
    t["status"] = status
    t["status_at"] = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if note:
        t["status_note"] = note[:300]
    save(cat)
    return t


def set_words(track_id: str, moods=None, tags=None, description=None, credit=None) -> dict:
    """Edit the words on a track (any argument left as None is unchanged). moods/tags are lists or comma strings."""
    def lst(v):
        items = v.split(",") if isinstance(v, str) else list(v)
        return [str(x).strip() for x in items if str(x).strip()]
    cat = load()
    t = by_id(cat).get(track_id)
    if t is None:
        raise ValueError(f"unknown track {track_id!r}")
    if moods is not None:
        t["moods"] = lst(moods)
    if tags is not None:
        t["tags"] = lst(tags)
    if description is not None:
        t["description"] = str(description).strip()[:500]
    if credit is not None:
        t["credit"] = str(credit).strip()[:300]
    save(cat)
    return t

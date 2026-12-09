"""Approval gates for long videos, approved on the dashboard (tools/dashboard/server.py); the Telegram notifier
(tools/telegram_bot.py) opens ready gates and pings Shubham, nothing more.

Every long video on both channels stops at four checkpoints until Shubham approves it on the dashboard:
  topic   topic-proposals.json (2-3 options)            -> a script is written only for an approved topic
  script  the script + [VERIFY] lines (M2M) / narration.txt + factcheck.md (FC) -> no voice (TTS) before approval
  draft   cheap render: final.mp4 from run.py's render stage (M2M) / build.py --draft (FC) -> no full render before approval
  final   final_iso.mp4 or final_dossier.mp4 + package.json + thumbnail (M2M) / full final.mp4 + upload.md (FC)
Approving `final` on Mark2Market sets state.approved = True (uploads still go per the week plan).
Approving `final` on Fallen Crowns only records the review: it never ticks a gate in upload.md.

Storage: Mark2Market keeps gates in state.json["gates"], read and written through pipeline.core.Video (the one writer of
state.json); Fallen Crowns in videos/<id>/gates.json.
Gate record: {"status": "none|pending|approved|changes", "key": <artifact key when last sent>, "at": ..., "via": ...}.
Test videos (ids starting test-/pilot- or ending -test) and NO_GATE=1 skip enforcement.

CLI:  python -m pipeline.gates status|migrate|selftest
      python -m pipeline.gates require <m2m|fc> <id> <gate>     exit 3 when the gate is not approved
      python -m pipeline.gates render <fc> <id> <draft|full>    record which kind of render made final.mp4
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATES = ["topic", "script", "draft", "final"]
# Channels come from the registry (channels/<slug>/channel.yaml, `ops:` block): every live or gated channel.
from pipeline import channels as _registry  # noqa: E402

_ACTIVE = _registry.active()
CHANNELS = {c.code: c.videos_dir for c in _ACTIVE}
NAMES = {c.code: c.name for c in _ACTIVE}
MARKERS = {c.code: c.video_marker for c in _ACTIVE}


class GateClosed(Exception):
    def __init__(self, ch, vid, gate, status):
        super().__init__(f"{vid}: waiting for dashboard approval of the {gate} gate (now: {status})")
        self.ch, self.vid, self.gate, self.status = ch, vid, gate, status


def now() -> str:
    return f"{datetime.now():%Y-%m-%d %H:%M}"


def vdir(ch: str, vid: str) -> Path:
    return CHANNELS[ch] / vid


def is_test(vid: str) -> bool:
    return vid.startswith(("test-", "pilot-")) or vid.endswith("-test")


def is_radar(vid: str) -> bool:
    """Radar Shorts (radar-YYMMDD-slug): ~50 s renders, not long videos. They skip the 4 long-video gates; each Short is
    approved on its own on the dashboard (pipeline/shorts.py manifest) before anything is scheduled."""
    return vid.startswith("radar-") or vid == "_radar"


def videos(ch: str) -> list[str]:
    d = CHANNELS[ch]
    if not d.exists():
        return []
    marker = MARKERS.get(ch, "state.json")
    return sorted(p.name for p in d.iterdir() if p.is_dir() and not is_test(p.name) and not is_radar(p.name)
                  and ((p / marker).exists() or (p / "gates.json").exists() or (p / "topic-proposals.json").exists()))


# --- storage -------------------------------------------------------------------------
# keys gates.py writes into a Mark2Market state.json; everything else (done, log, cost...) belongs to the pipeline
GATE_KEYS = ("gates", "paused", "approved", "review_status", "approved_via", "topic", "topic_hint")


def _video(vid: str):
    from pipeline.core import Video  # lazy: core loads config.yaml and .env
    return Video(vid, base=CHANNELS["m2m"])


def load(ch: str, vid: str) -> dict:
    """The gate store: for M2M a copy of the video's state (gates under "gates"), for FC gates.json."""
    if ch == "m2m":
        data = json.loads(json.dumps(_video(vid).state))
    else:
        p = vdir(ch, vid) / "gates.json"
        data = json.loads(p.read_text()) if p.exists() else {}
    data.setdefault("gates", {})
    return data


def save(ch: str, vid: str, data: dict):
    if ch == "m2m":
        # re-read through Video and change only the gate keys (plus new log lines), so a concurrent stage's
        # progress isn't overwritten by this older copy
        v = _video(vid)
        for k in GATE_KEYS:
            if k in data:
                v.state[k] = data[k]
        known = set(v.state.get("log", []))
        v.state.setdefault("log", []).extend(l for l in data.get("log", []) if l not in known)
        v.save(own=GATE_KEYS)
        return
    p = vdir(ch, vid) / "gates.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(p)


def _log(data: dict, msg: str):
    if isinstance(data.get("log"), list):
        data["log"].append(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}")


def gate(ch: str, vid: str, name: str) -> dict:
    return load(ch, vid)["gates"].get(name, {"status": "none"})


def status(ch: str, vid: str, name: str) -> str:
    return gate(ch, vid, name).get("status", "none")


def paused(ch: str, vid: str) -> bool:
    return bool(load(ch, vid).get("paused"))


def set_paused(ch: str, vid: str, on: bool):
    data = load(ch, vid)
    data["paused"] = on
    _log(data, "paused" if on else "resumed")
    save(ch, vid, data)


def _set(ch: str, vid: str, name: str, st: str, via: str = "", **extra) -> dict:
    data = load(ch, vid)
    g = data["gates"].setdefault(name, {})
    g.update({"status": st, "at": now(), **({"via": via} if via else {}), **extra})
    _log(data, f"gate {name}: {st}" + (f" ({via})" if via else ""))
    if ch == "m2m" and name == "final":
        if st == "approved":
            data.update(approved=True, review_status="approved", approved_via=via or f"gates {now()}")
        elif st == "changes":
            data["review_status"] = "changes_requested"
    save(ch, vid, data)
    return g


def approve(ch: str, vid: str, name: str, via: str = "dashboard") -> dict:
    return _set(ch, vid, name, "approved", f"{via} {now()}")


def request_changes(ch: str, vid: str, name: str, via: str = "dashboard") -> dict:
    return _set(ch, vid, name, "changes", f"{via} {now()}")


def set_pending(ch: str, vid: str, name: str, key: str = "") -> dict:
    return _set(ch, vid, name, "pending", key=key)


def require(ch: str, vid: str, name: str):
    """Raise GateClosed unless the gate is approved (test videos, radar Shorts and NO_GATE=1 pass)."""
    if os.environ.get("NO_GATE") or is_test(vid) or is_radar(vid):
        return
    st = status(ch, vid, name)
    if st != "approved":
        raise GateClosed(ch, vid, name, st)


def mark_render(ch: str, vid: str, kind: str):
    """FC: record whether final.mp4 came from a --draft render or a full one (decides the draft vs final gate)."""
    data = load(ch, vid)
    data["last_render"] = kind
    _log(data, f"{kind} render finished")
    save(ch, vid, data)


def pick_topic(ch: str, vid: str, n: int, via: str = "dashboard") -> dict:
    """Record the chosen option in topic-proposals.json (and state.topic for M2M), then approve the topic gate."""
    p = vdir(ch, vid) / "topic-proposals.json"
    tp = json.loads(p.read_text())
    opts = tp.get("options", [])
    choice = opts[n]
    tp["chosen"] = n
    p.write_text(json.dumps(tp, indent=2, ensure_ascii=False))
    data = load(ch, vid)
    data["topic"] = choice.get("title", vid)
    save(ch, vid, data)
    approve(ch, vid, "topic", via)
    return choice


# --- artifacts: what each gate shows on the dashboard, and whether it is ready --------------------
def _files_key(files) -> str:
    return "|".join(f"{p.name}:{int(p.stat().st_mtime)}" for p in files if p and p.exists())


def script_source(vid: str) -> Path | None:
    """M2M: the imported script (state.imported_from), else None."""
    if not vdir("m2m", vid).is_dir():
        return None
    src = load("m2m", vid).get("imported_from")
    if not src:
        return None
    sp = Path(src) if Path(src).is_absolute() else ROOT / src
    if not sp.exists():
        sp = ROOT / "channels" / "mark2market" / "scripts" / Path(src).name
    return sp if sp.exists() else None


def artifact(ch: str, vid: str, name: str) -> list[Path] | None:
    """Files that make up the gate's review, or None while it is not ready."""
    d = vdir(ch, vid)
    data = load(ch, vid)
    if name == "topic":
        p = d / "topic-proposals.json"
        return [p] if p.exists() else None
    if name == "script":
        if ch == "m2m":
            src = script_source(vid)
            chs = sorted((d / "script").glob("ch??.md"))
            return ([src] if src else chs) or None
        n = d / "narration.txt"
        return [n] + [p for p in [d / "factcheck.md"] if p.exists()] if n.exists() else None
    if name == "draft":
        f = d / "final.mp4"
        if ch == "m2m":
            # The isometric cut is the Mark2Market look (from ai-startups on): review it when it exists, never the
            # plain run.py final.mp4 behind it (Shubham saw the old look in the draft gate on 9 Dec).
            from pipeline.core import finished_cut
            cut = finished_cut(d)
            if cut:
                return [cut]
            return [f] if f.exists() and "render" in data.get("done", []) else None
        return [f] if f.exists() and data.get("last_render") == "draft" else None
    if name == "final":
        if ch == "m2m":
            from pipeline.core import finished_cut
            f, pk = finished_cut(d), d / "package.json"
            return [f, pk] + [p for p in [d / "thumbnail.jpg"] if p.exists()] if f and pk.exists() else None
        f = d / "final.mp4"
        if f.exists() and data.get("last_render") == "full":
            return [f] + [p for p in [d / "upload.md", d / "thumbnail.jpg"] if p.exists()]
        return None
    raise ValueError(name)


def artifact_key(ch: str, vid: str, name: str) -> str:
    files = artifact(ch, vid, name)
    return _files_key(files) if files else ""


def refresh(ch: str, vid: str) -> list[str]:
    """Open (set pending) every gate whose earlier gates are approved, whose artifact is ready and new since it was last
    sent. Returns the gates that just became pending. A gate under 'changes' reopens once its artifact changes."""
    opened = []
    for i, name in enumerate(GATES):
        if i and status(ch, vid, GATES[i - 1]) != "approved":
            break
        g = gate(ch, vid, name)
        st = g.get("status", "none")
        if st in ("approved", "pending"):
            continue
        key = artifact_key(ch, vid, name)
        if key and key != g.get("key"):
            set_pending(ch, vid, name, key)
            opened.append(name)
        break
    return opened


def next_gate(ch: str, vid: str) -> str | None:
    return next((g for g in GATES if status(ch, vid, g) != "approved"), None)


# --- new video ---------------------------------------------------------------------------
def new_video(ch: str, topic: str = "") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (topic or "next").lower()).strip("-")[:28].strip("-")
    vid = f"{date.today():%m%d}-{slug}"
    i = 2
    while vdir(ch, vid).exists():
        vid = f"{date.today():%m%d}-{slug}-{i}"
        i += 1
    d = vdir(ch, vid)
    d.mkdir(parents=True)
    data = load(ch, vid)
    if topic:
        data["topic_hint"] = topic
    _log(data, f"created from the dashboard (topic hint: {topic or 'none'})")
    save(ch, vid, data)
    return vid


# --- migration (one-off, 8 Dec 2026) -------------------------------------------------------
def migrate() -> list[str]:
    """Give existing videos gate records: a gate counts as approved when work after it is already done and Shubham's
    check is not still open. Videos that already have gates are left alone."""
    out = []
    for vid in videos("m2m"):
        data = load("m2m", vid)
        if data["gates"]:
            continue
        done = data.get("done", [])
        g = {}
        if data.get("imported_from") or "script" in done:
            g["topic"] = {"status": "approved", "at": now(), "via": "migration (script existed)"}
        src = script_source(vid)
        open_verify = bool(src) and any("[VERIFY" in ln.upper() and "lines marked [verify]" not in ln.lower()
                                        for ln in src.read_text(errors="ignore").splitlines())
        if "tts" in done and not open_verify:
            g["script"] = {"status": "approved", "at": now(), "via": "migration (voiced, no open [VERIFY])"}
        if g.get("script") and (vdir("m2m", vid) / "dossier").exists():
            g["draft"] = {"status": "approved", "at": now(), "via": "migration (Dossier build already started)"}
        if data.get("approved"):
            g["final"] = {"status": "approved", "at": now(), "via": "migration (state.approved)"}
        data["gates"] = g
        _log(data, "gates migrated: " + ", ".join(f"{k}={v['status']}" for k, v in g.items()))
        save("m2m", vid, data)
        out.append(f"m2m/{vid}: " + (", ".join(f"{k} approved" for k in g) or "no gate approved"))
    for vid in videos("fc"):
        if (vdir("fc", vid) / "gates.json").exists():
            continue
        data = load("fc", vid)
        g = {}
        if (vdir("fc", vid) / "narration.txt").exists():
            g["topic"] = {"status": "approved", "at": now(), "via": "migration (narration existed)"}
        data["gates"] = g
        if (vdir("fc", vid) / "final.mp4").exists():
            data["last_render"] = "draft"
        save("fc", vid, data)
        out.append(f"fc/{vid}: " + (", ".join(f"{k} approved" for k in g) or "no gate approved"))
    return out


def summary(ch: str, vid: str) -> str:
    icon = {"approved": "✅", "pending": "⏳", "changes": "✏️", "none": "·"}
    data = load(ch, vid)
    parts = [f"{icon.get(data['gates'].get(g, {}).get('status', 'none'), '?')}{g}" for g in GATES]
    return " ".join(parts) + (" ⏸ paused" if data.get("paused") else "")


# --- self-test ----------------------------------------------------------------------------
def selftest():
    import tempfile
    global CHANNELS
    saved = CHANNELS
    with tempfile.TemporaryDirectory() as t:
        CHANNELS = {"m2m": Path(t) / "m", "fc": Path(t) / "f"}
        for ch in CHANNELS:
            vid = new_video(ch, "Why Test Things")
            d = vdir(ch, vid)
            assert next_gate(ch, vid) == "topic"
            try:
                require(ch, vid, "script"); raise AssertionError("script gate should be closed")
            except GateClosed:
                pass
            assert refresh(ch, vid) == []
            (d / "topic-proposals.json").write_text(json.dumps({"options": [{"title": "A"}, {"title": "B"}]}))
            assert refresh(ch, vid) == ["topic"] and status(ch, vid, "topic") == "pending"
            assert refresh(ch, vid) == []
            assert pick_topic(ch, vid, 1)["title"] == "B" and load(ch, vid)["topic"] == "B"
            if ch == "m2m":
                (d / "script").mkdir(); (d / "script" / "ch01.md").write_text("x")
            else:
                (d / "narration.txt").write_text("x")
            assert refresh(ch, vid) == ["script"]
            request_changes(ch, vid, "script")
            assert refresh(ch, vid) == []          # same artifact: stays under changes
            os.utime(sorted(d.rglob("*.md" if ch == "m2m" else "narration.txt"))[0], (1, 1))
            assert refresh(ch, vid) == ["script"]  # artifact changed: re-opened
            approve(ch, vid, "script")
            require(ch, vid, "script")
            (d / "final.mp4").write_text("v")
            if ch == "m2m":
                v = _video(vid); v.state["done"] = ["render"]; v.save()  # pipeline progress is Video's, not gates'
                data = load(ch, vid); data["done"] = []; save(ch, vid, data)
                assert load(ch, vid)["done"] == ["render"], "gates.save must not write pipeline keys"
            else:
                mark_render(ch, vid, "draft")
            assert refresh(ch, vid) == ["draft"]
            approve(ch, vid, "draft")
            if ch == "m2m":
                (d / "final_dossier.mp4").write_text("v"); (d / "package.json").write_text("{}")
            else:
                mark_render(ch, vid, "full")
            assert refresh(ch, vid) == ["final"]
            approve(ch, vid, "final")
            assert next_gate(ch, vid) is None
            if ch == "m2m":
                assert load(ch, vid)["approved"] is True
            else:
                assert "approved" not in load(ch, vid)
            set_paused(ch, vid, True); assert paused(ch, vid)
        assert is_test("mongol-test") and is_test("pilot-nvidia-cold-open") and not is_test("ai-startups")
    CHANNELS = saved
    print("selftest ok")


def main(argv):
    if not argv or argv[0] == "status":
        for ch in CHANNELS:
            for vid in videos(ch):
                print(f"{ch:3s} {vid:40s} {summary(ch, vid)}")
    elif argv[0] == "migrate":
        print("\n".join(migrate()) or "nothing to migrate")
    elif argv[0] == "selftest":
        selftest()
    elif argv[0] == "require" and len(argv) == 4:
        try:
            require(argv[1], argv[2], argv[3])
        except GateClosed as e:
            print(e, file=sys.stderr)
            sys.exit(3)
    elif argv[0] == "render" and len(argv) == 4:
        mark_render(argv[1], argv[2], argv[3])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

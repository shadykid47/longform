"""Mac narration: Chatterbox voice tracks made on Shubham's Mac (Apple GPU), queued and controlled from the server.

Chatterbox reads far better than Kokoro but runs about 7x real time on the Mac (a 38-min video takes ~4.5 h), and the
render server and the GCP VM have no GPU. So narration of long videos is a job the Mac pulls from the render queue:

  producer (server)                       logs/queue/queue.json                 consumer (Mac)
  stages/audio.tts (Mark2Market) ──┐                                        tools/mac_worker.py (launchd)
  fallen-crowns/build.py tts()  ───┴─> request() -> job kind "narrate:mac" <── ssh: python -m pipeline.macnarr claim
                                                                                 rsync script down, Chatterbox,
                                                                                 rsync wav back, `done` -> then-job

The server can't reach the Mac (home network, sleeps), so the Mac polls. Neither the local render worker nor the GCP
worker ever takes a narrate:mac job (pipeline/renderq.MAC_KINDS).

Setting (dashboard Queue page, "Mac narration"): logs/queue/mac-narration.json
  {"mode": "always" | "window" | "off", "start": "HH:MM", "end": "HH:MM", "updated", "via"}
  always   the Mac takes narration jobs whenever it is on and the worker is running
  window   only starts a job between start and end (a window may cross midnight, e.g. 23:00-07:00); a job that is
           already running finishes
  off      no Mac: narration runs on RunPod only
  "kokoro": true | false (default false): the owner's permission to fall back to Kokoro on the server.
Every narration is Chatterbox (Shubham, 11 Dec 2026: "don't use Kokoro anywhere, only as a fallback if I say so").
With Chatterbox unavailable (Mac off or asleep, RunPod off or over its cap) a video WAITS at narration (dashboard and
Telegram say so); nothing switches to Kokoro by itself. Only with "kokoro": true, set by the owner on the Queue page,
and both the Mac and RunPod switched off, does the next run of a stage use Kokoro and claim() drop the queued job.

Worker heartbeat: logs/queue/mac-worker.json (named so renderq.remote_workers(), which globs worker-*.json, never
counts the Mac as a GCP worker).

CLI (the Mac worker calls these over ssh; each prints one JSON line):
  python -m pipeline.macnarr claim <worker>          next narrate:mac job, or {} (none, or outside the window)
  python -m pipeline.macnarr beat <worker> <json>    heartbeat {"state": "idle"|"narrating", "job", ...}
  python -m pipeline.macnarr status <job>            {"status", "cancel_requested"}
  python -m pipeline.macnarr done <job> <rc> [note]  close the job; on success queue its then-job
  python -m pipeline.macnarr requeue <job> [note]    put it back (Mac lost the job mid-way)
  python -m pipeline.macnarr show                    setting + heartbeat
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

from pipeline import renderq as rq

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = rq.QDIR / "mac-narration.json"
BEAT = rq.QDIR / "mac-worker.json"
KIND = "narrate:mac"
MODES = ("always", "window", "off")
DEFAULT = {"mode": "always", "start": "23:00", "end": "07:00", "kokoro": False}
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
BEAT_MAX_S = 180
MAC_AFTER_MIN = 20   # with RunPod up, the Mac takes a narration job only after it has waited this long


class WaitingForMac(Exception):
    """Narration is queued for the Mac; the caller stops here (not a failure) and is resumed by the then-job."""


# --- setting ---------------------------------------------------------------------------------
def settings() -> dict:
    try:
        s = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        s = {}
    out = {**DEFAULT, **{k: v for k, v in s.items() if v is not None}}
    if out["mode"] not in MODES:
        out["mode"] = DEFAULT["mode"]
    return out


def save(data: dict, via: str = "dashboard") -> dict:
    mode = data.get("mode")
    if mode not in MODES:
        raise ValueError("mode must be always, window or off")
    s = settings()
    s["mode"] = mode
    for k in ("start", "end"):
        if k in data:
            if not isinstance(data[k], str) or not HHMM.match(data[k]):
                raise ValueError(f"{k} must be a time like 23:00")
            s[k] = data[k]
    if "kokoro" in data:
        if not isinstance(data["kokoro"], bool):
            raise ValueError("kokoro must be true or false")
        s["kokoro"] = data["kokoro"]
    if mode == "window" and s["start"] == s["end"]:
        raise ValueError("the window start and end must differ")
    s.update(updated=rq.ts(), via=via)
    rq.QDIR.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2), encoding="utf-8")
    tmp.replace(SETTINGS)
    return s


def runpod_on() -> bool:
    """RunPod narration is set up and switched on (logs/queue/runpod.json, dashboard Queue page)."""
    p = rq.caps_policy()
    return bool(p) and p.get("mode", "on") == "on"


def kokoro_allowed() -> bool:
    """The owner has allowed Kokoro on the server as a fallback (Queue page). Off by default."""
    return settings().get("kokoro") is True


def use_mac() -> bool:
    """Every narration is queued for Chatterbox (RunPod pod first, the Mac as backup). False, meaning Kokoro on the
    server, only when the owner has allowed the fallback AND both the Mac and RunPod are switched off."""
    return not kokoro_allowed() or settings()["mode"] != "off" or runpod_on()


def in_window(s: dict | None = None, at: datetime | None = None) -> bool:
    s = s or settings()
    if s["mode"] == "always":
        return True
    if s["mode"] == "off":
        return False
    t = (at or rq.now()).strftime("%H:%M")
    a, b = s["start"], s["end"]
    return a <= t < b if a < b else (t >= a or t < b)


def describe(s: dict | None = None) -> str:
    s = s or settings()
    return {"always": "whenever the Mac is on",
            "off": "off (Kokoro on the server, allowed by the owner)" if kokoro_allowed() and not runpod_on() else "off (narration runs on RunPod, or waits)",
            "window": f"only {s['start']}-{s['end']}"}[s["mode"]]


# --- heartbeat -------------------------------------------------------------------------------
def heartbeat() -> dict:
    try:
        hb = json.loads(BEAT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"alive": False}
    at = rq.parse(hb.get("at"))
    hb["alive"] = bool(at and (rq.now() - at).total_seconds() < BEAT_MAX_S)
    return hb


def beat(worker: str, info: dict):
    rq.QDIR.mkdir(parents=True, exist_ok=True)
    rec = {"worker": worker, "at": rq.ts(), **{k: v for k, v in info.items() if k not in ("worker", "at")}}
    tmp = BEAT.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec), encoding="utf-8")
    tmp.replace(BEAT)


# --- producer side ---------------------------------------------------------------------------
def rel(p: Path | str) -> str:
    return str(Path(p).resolve().relative_to(ROOT))


def request(*, channel: str, video: str, title: str, items: list[dict], then: list[str], then_title: str,
            then_remote_ok: bool = False, notify=None) -> str:
    """Queue narration for the Mac and return the job id (an active job for the same video is reused).
    items: [{"script": <text file>, "out": <wav>, "report": <qa .md>, "voice", "speed", "slug", "opts": {...}}],
    paths relative to the repo root. then: the command that carries on once the wavs exist (queued by done())."""
    before = {j["id"] for j in rq.load()["jobs"] if j["status"] in rq.ACTIVE}
    jid = rq.submit(channel=channel, video=video, kind=KIND, title=title, argv=[], level=1,
                    meta={"items": items, "then": then, "then_title": then_title, "then_remote_ok": then_remote_ok,
                          "via": "macnarr"})
    if jid not in before and notify:
        hb = heartbeat()
        if rq.healthy("narrate"):
            where = "a RunPod GPU pod takes it (the Mac is the backup)"
        elif hb.get("alive"):
            where = "the Mac is on, it starts soon"
        else:
            where = "RunPod is down and the Mac is offline: it starts when one of them is back"
        notify(f"🎙 {title}: queued for Chatterbox; {where}.")
    return jid


# --- consumer side (called by the Mac over ssh) ----------------------------------------------
def claim(worker: str) -> dict:
    """The next narrate:mac job for the Mac, or {}. A job the Mac still holds as running is requeued first: when the
    Mac asks for work it is running nothing (it slept, lost the network or restarted mid-job)."""
    s = settings()
    with rq._locked() as d:
        for j in d["jobs"]:
            if j["kind"] == KIND and j["status"] == "running" and j.get("remote") == worker:
                j.update(status="queued", started=None, remote=None, note="Mac lost the job; requeued",
                         waiting_since=rq.ts())
            if j["kind"] == KIND and j["status"] == "queued" and not use_mac():
                j.update(status="cancelled", ended=rq.ts(), note="Chatterbox is switched off and the owner allowed Kokoro; the stage uses Kokoro")
        rq.settle_cancelled(d)       # 12 Dec 2026: a cancelled job the Mac lost is not handed out again
        if not in_window(s):
            return {}
        busy = rq._busy(d)
        # RunPod first (10 Dec 2026): while a narrating worker (tools/renderq_runpod.py) is up, the Mac takes a job only
        # once it has waited MAC_AFTER_MIN (no GPU in stock, cap reached, pod still starting for another job).
        gpu_up = bool(rq.healthy("narrate"))
        q = [x for x in rq.ordered(d) if x["kind"].startswith(rq.MAC_KINDS) and (x["channel"], x["video"]) not in busy
             and not (gpu_up and rq._waited_min(x) < MAC_AFTER_MIN)]
        if not q:
            return {}
        j = next(x for x in d["jobs"] if x["id"] == q[0]["id"])
        j.update(status="running", started=rq.ts(), front=None, remote=worker, pid=None, worker_pid=None)
        return dict(j)


MAC_LOST_MIN = 15


def reap_lost() -> list[str]:
    """Jobs the Mac holds as running while it has been silent for MAC_LOST_MIN (asleep, off, no network) go back in
    the queue, so RunPod can take them and the video is not blocked. Without this a job stayed "running" until the Mac
    next asked for work, which could be never. The third loss fails the job. Called by the render worker's loop."""
    hb = heartbeat()
    at = rq.parse(hb.get("at"))
    if at and (rq.now() - at).total_seconds() < MAC_LOST_MIN * 60:
        return []
    out = []
    with rq._locked() as d:
        for j in d["jobs"]:
            if j["kind"] == KIND and j["status"] == "running" and j.get("remote") \
                    and not str(j["remote"]).startswith("runpod"):
                st = rq.parse(j.get("started"))
                if st and (rq.now() - st).total_seconds() < MAC_LOST_MIN * 60:
                    continue        # just claimed: the heartbeat file may be older than the claim
                meta = j.setdefault("meta", {})
                meta["mac_lost"] = meta.get("mac_lost", 0) + 1
                if meta["mac_lost"] >= 3:
                    j.update(status="failed", rc=-1, ended=rq.ts(), note="the Mac went silent 3 times while narrating")
                else:
                    j.update(status="queued", started=None, remote=None, waiting_since=rq.ts(),
                             note=f"the Mac went silent for {MAC_LOST_MIN} min; back in the queue")
                out.append(j["id"])
        rq.settle_cancelled(d)       # 12 Dec 2026: cancelled while the Mac held it: ends cancelled, not queued
    return out


def status(jid: str) -> dict:
    j = rq.get(jid) or {}
    return {"status": j.get("status"), "cancel_requested": bool(j.get("cancel_requested"))}


def done(jid: str, rc: int, note: str = "", notify=None) -> dict:
    j = rq.get(jid)
    if not j:
        raise ValueError("unknown job")
    if j.get("cancel_requested"):
        st = "cancelled"
    else:
        st = "ok" if rc == 0 else "failed"
    rq.update(jid, status=st, rc=rc, ended=rq.ts(), note=note or None)
    out = {"status": st}
    m = j.get("meta") or {}
    if st == "ok" and m.get("then"):
        out["then"] = rq.submit(channel=j["channel"], video=j["video"], kind="job:after-narration",
                                title=m.get("then_title") or f"carry on {j['video']}", argv=m["then"], level=1,
                                meta={"via": "macnarr", "after": jid, "quiet": True,
                                      **({"remote_ok": True} if m.get("then_remote_ok") else {})})
    if notify and not m.get("quiet"):   # meta quiet=True: test and pilot narration finishes without a Telegram notice
        on = "RunPod" if str(j.get("remote") or "").startswith("runpod") else "the Mac"
        notify(f"🎙 {j['title']}: " + {"ok": f"narration done on {on}; the build carries on",
                                       "failed": f"narration on {on} FAILED (rc {rc}). {note}".strip(),
                                       "cancelled": "narration cancelled"}[st])
    return out


def _notify(msg: str):
    try:
        from pipeline.stages.publish import notify
        notify(msg)
    except Exception:
        pass


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "claim" and len(a) == 2:
        r = claim(a[1])
    elif cmd == "beat" and len(a) == 3:
        beat(a[1], json.loads(a[2]))
        r = {"mode": settings()["mode"], "in_window": in_window()}
    elif cmd == "status" and len(a) == 2:
        r = status(a[1])
    elif cmd == "done" and len(a) >= 3:
        r = done(a[1], int(a[2]), " ".join(a[3:]), notify=_notify)
    elif cmd == "requeue" and len(a) >= 2:
        r = rq.requeue(a[1], " ".join(a[2:]) or "requeued by the Mac", count=False)
    elif cmd == "show":
        r = {"settings": settings(), "heartbeat": heartbeat(), "in_window": in_window()}
    else:
        sys.exit(__doc__)
    print(json.dumps(r, ensure_ascii=False))

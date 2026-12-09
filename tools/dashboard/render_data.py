"""The dashboard's `render` block: what is rendering now, the render queue, recent jobs and the pipeline board.
Used by tools/dashboard/build.py (whole page) and tools/dashboard/server.py (GET /api/render, polled every 10 s).
Sources: pipeline/renderq.py (queue + live .progress.json files), logs/queue/worker.json (worker heartbeat),
pipeline/gates.py and pipeline/shorts.py (board columns)."""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

COLUMNS = [("topic", "Topic"), ("script", "Script"), ("draft_render", "Draft render"), ("draft_review", "Draft review"),
           ("full_render", "Full render"), ("final_review", "Final review"), ("release", "Scheduled / published"),
           ("shorts", "Shorts")]


def _secs(since: str | None) -> int | None:
    try:
        return int((datetime.now() - datetime.strptime(since[:19], "%Y-%m-%d %H:%M:%S")).total_seconds())
    except (TypeError, ValueError):
        return None


def _tail(path: str, n: int = 5) -> list[str]:
    try:
        lines = Path(path).read_text(errors="ignore").splitlines()
    except OSError:
        return []
    return [ln[:240] for ln in lines if ln.strip()][-n:]


def _eta(prog: dict) -> int | None:
    """Seconds left. From the current step's own speed when the renderer reports frames inside it (renderq.watch):
    a whole-job average is wrong when earlier steps were cached and finished in a second. Else the job average."""
    done, total, frac = prog.get("done"), prog.get("total"), prog.get("frac")
    if done is None or not total or done >= total:
        return None
    step_el = _secs(prog.get("step_started"))
    if isinstance(frac, (int, float)) and frac >= 0.05 and step_el:
        step = step_el / frac
        return int(step * (total - done - frac))
    el = _secs(prog.get("started"))
    if not done or not el:
        return None
    return int(el / done * (total - done))


def _prog(p: dict | None) -> dict:
    """The progress fields the page shows: done/total in steps, frac = how far the current step is, sub = its detail."""
    p = p or {}
    frac = p.get("frac") if isinstance(p.get("frac"), (int, float)) else None
    if frac is not None and (p.get("done") is None or p.get("total") is None or p["done"] >= p["total"]):
        frac = None
    return {"stage": p.get("stage") or "", "done": p.get("done"), "total": p.get("total"), "unit": p.get("unit", ""),
            "frac": frac, "sub": (p.get("sub") or "") if frac is not None else "", "eta_s": _eta(p) if p else None,
            "updated": (p.get("updated") or "")[:19] or None}


def _dur(j: dict) -> int | None:
    try:
        return int((datetime.strptime(j["ended"], "%Y-%m-%d %H:%M:%S") - datetime.strptime(j["started"], "%Y-%m-%d %H:%M:%S")).total_seconds())
    except (KeyError, TypeError, ValueError):
        return None


def typical(jobs: list[dict]) -> dict:
    """Median run time of finished-ok jobs per (channel, kind), falling back to per kind: queue start estimates."""
    by: dict = {}
    for j in jobs:
        if j["status"] == "ok" and (d := _dur(j)) and d > 5:
            by.setdefault((j["channel"], j["kind"]), []).append(d)
            by.setdefault(("*", j["kind"]), []).append(d)
    return {k: sorted(v)[len(v) // 2] for k, v in by.items()}


def _where(remote: str | None) -> str:
    """Which machine runs a job: the render server, the GCP Spot VM (tools/renderq_remote.py) or the Mac
    (tools/mac_worker.py, Chatterbox narration)."""
    if not remote:
        return "server"
    return "Mac" if remote == "mac" else "GCP"


def collect(chs) -> dict:
    from pipeline import renderq as rq
    by_slug = {c.slug: c for c in chs}
    emoji = lambda slug: getattr(by_slug.get(slug), "emoji", "⚙️")  # noqa: E731
    d = rq.load()
    jobs = d["jobs"]

    try:
        hb = json.loads((rq.QDIR / "worker.json").read_text())
        alive = rq.alive(hb.get("pid")) and time.time() - (rq.QDIR / "worker.json").stat().st_mtime < 120
    except (OSError, ValueError):
        hb, alive = {}, False

    progs = rq.live_progress()
    running = [j for j in jobs if j["status"] == "running"]
    now, used = [], set()
    for j in running:
        p = next((x for x in progs if x["video"] == j.get("video") and x["channel"] == j["channel"]), None)
        if not p and len(running) == 1 and len(progs) == 1:
            p = progs[0]  # a nightly/claude job rendering some video itself
        if p:
            used.add(id(p))
        now.append({
            "id": j["id"], "external": False, "channel": j["channel"], "emoji": emoji(j["channel"]),
            "video": (p or {}).get("video") or j.get("video", ""), "kind": j["kind"], "title": j["title"],
            "level": j["level"], "level_label": rq.LEVELS.get(j["level"], ""), "started": (j.get("started") or "")[:16],
            "elapsed_s": _secs(j.get("started")), **_prog(p), "stage": (p or {}).get("stage") or "running",
            "log_tail": _tail(j["log"]),
            "where": _where(j.get("remote")),
            "cancelling": bool(j.get("cancel_requested")),
            "act": None if j.get("cancel_requested") else {"type": "job", "id": j["id"]}})
    for p in progs:
        if id(p) in used:
            continue
        now.append({
            "id": None, "external": not running, "channel": p["channel"], "emoji": emoji(p["channel"]),
            "video": p["video"], "kind": "render", "title": f"Render of {p['video']}", "level": None, "level_label": "",
            "started": (p.get("started") or "")[:16], "elapsed_s": _secs(p.get("started")), **_prog(p),
            "log_tail": [], "where": "Mac" if p.get("worker") == "mac" else "server", "act": None})

    typ = typical(jobs)
    est = lambda j: typ.get((j["channel"], j["kind"])) or typ.get(("*", j["kind"]))  # noqa: E731
    # seconds until the worker is free: the running jobs' ETA (or typical run time minus elapsed)
    free_in, known = 0, True
    for n in now:
        left = n.get("eta_s")
        if left is None and n.get("id"):
            rj = next((x for x in jobs if x["id"] == n["id"]), None)
            t = est(rj) if rj else None
            left = max(60, t - (n.get("elapsed_s") or 0)) if t else None
        if left is None:
            known = False
        else:
            free_in = max(free_in, left)
    queue = []
    for i, j in enumerate(rq.ordered(d)):
        t = est(j)
        queue.append({"id": j["id"], "pos": i + 1, "channel": j["channel"], "emoji": emoji(j["channel"]),
                      "video": j.get("video", ""), "kind": j["kind"], "title": j["title"], "level": j["level"],
                      "level_label": rq.LEVELS.get(j["level"], ""), "queued_at": j["queued_at"][:16],
                      "waiting_s": _secs(j["queued_at"]), "front": bool(j.get("front")),
                      "typical_s": t, "starts_in_s": free_in if known else None,
                      "expires_at": (j.get("expires_at") or "")[:16] or None,
                      "act": {"type": "job", "id": j["id"]}})
        if t is None:
            known = False
        else:
            free_in += t
    held = [{"id": j["id"], "channel": j["channel"], "emoji": emoji(j["channel"]), "video": j.get("video", ""),
             "kind": j["kind"], "title": j["title"], "level": j["level"], "level_label": rq.LEVELS.get(j["level"], ""),
             "queued_at": j["queued_at"][:16], "held_at": (j.get("held_at") or "")[:16] or None,
             "typical_s": est(j), "act": {"type": "job", "id": j["id"]}}
            for j in sorted((x for x in jobs if x["status"] == "held"), key=lambda x: x["queued_at"])]

    done = sorted((j for j in jobs if j["status"] not in rq.ACTIVE), key=lambda j: j.get("ended") or "", reverse=True)
    recent = []
    for j in done[:40]:
        st, en = j.get("started"), j.get("ended")
        dur = None
        if st and en:
            try:
                dur = int((datetime.strptime(en, "%Y-%m-%d %H:%M:%S") - datetime.strptime(st, "%Y-%m-%d %H:%M:%S")).total_seconds())
            except ValueError:
                pass
        recent.append({"id": j["id"], "channel": j["channel"], "emoji": emoji(j["channel"]), "video": j.get("video", ""),
                       "title": j["title"], "status": j["status"], "rc": j.get("rc"), "started": (st or "")[:16],
                       "ended": (en or "")[:16], "duration_s": dur, "kind": j["kind"], "note": j.get("note"),
                       "act": {"type": "job", "id": j["id"]}, "can_retry": j["status"] in ("failed", "cancelled", "expired", "ended")})

    from pipeline import macnarr
    mhb = macnarr.heartbeat()
    mac = {"settings": {k: v for k, v in macnarr.settings().items() if k in ("mode", "start", "end", "updated")},
           "describe": macnarr.describe(), "in_window": macnarr.in_window(), "alive": bool(mhb.get("alive")),
           "state": mhb.get("state"), "title": mhb.get("title"), "sub": mhb.get("sub"), "seen": (mhb.get("at") or "")[:16],
           "waiting": sum(1 for j in jobs if j["kind"] == macnarr.KIND and j["status"] == "queued")}
    return {"mac": mac, "worker": {"alive": bool(alive), "checked": (hb.get("at") or "")[:16]},
            "blocked_by": hb.get("blocked_by") if alive and (not running or hb.get("orphan")) else None,
            "orphan": hb.get("orphan") if alive else None,
            "now": now, "queue": queue, "held": held, "recent": recent, "board": board(chs, now, queue, done)}


def _column(code: str, vid: str, gates) -> str:
    st = {g: gates.status(code, vid, g) for g in gates.GATES}
    if st["topic"] != "approved":
        return "topic"
    if st["script"] != "approved":
        return "script"
    if st["draft"] in ("pending", "changes"):
        return "draft_review"
    if st["draft"] != "approved":
        return "draft_render"
    if st["final"] in ("pending", "changes"):
        return "final_review"
    if st["final"] != "approved":
        return "full_render"
    return "release"


def board(chs, now, queue, done) -> dict:
    from pipeline import gates, shorts
    items = []
    for c in chs:
        if not c.active or c.code not in gates.CHANNELS:
            continue
        for vid in gates.videos(c.code):
            try:
                if gates.paused(c.code, vid):
                    continue
                col = _column(c.code, vid, gates)
                data = gates.load(c.code, vid)
            except Exception:
                continue
            badges = []
            for n in now:
                if n["channel"] == c.slug and n["video"] == vid:
                    badges.append({"kind": "rendering", "text": f"rendering {n['done']}/{n['total']}" if n.get("total") else "rendering"})
            for q in queue:
                if q["channel"] == c.slug and q["video"] == vid:
                    badges.append({"kind": "queued", "text": f"queued #{q['pos']}"})
            last = next((j for j in done if j["channel"] == c.slug and j.get("video") == vid), None)
            if last and last["status"] == "failed" and not any(b["kind"] == "rendering" for b in badges):
                badges.append({"kind": "failed", "text": f"last job failed ({(last.get('ended') or '')[5:16]})"})
            g = {"topic": "topic", "script": "script", "draft_review": "draft", "final_review": "final"}.get(col)
            if g and gates.status(c.code, vid, g) == "pending":
                badges.append({"kind": "waiting", "text": "waiting for your review"})
            elif g and gates.status(c.code, vid, g) == "changes":
                badges.append({"kind": "changes", "text": "changes requested"})
            if col == "release":
                badges.append({"kind": "done", "text": "published" if data.get("youtube_id") else "approved, uploads per plan"})
            items.append({"channel": c.slug, "emoji": c.emoji, "video": vid, "title": data.get("topic") or vid,
                          "column": col, "badges": badges})
            pend = len(shorts.pending(gates.vdir(c.code, vid)))
            if pend and col == "release":
                items.append({"channel": c.slug, "emoji": c.emoji, "video": vid, "title": f"{vid} Shorts",
                              "column": "shorts", "badges": [{"kind": "waiting", "text": f"{pend} waiting for review"}]})
        rdir = c.videos_dir / shorts.RADAR
        pend = len(shorts.pending(rdir)) if rdir.is_dir() else 0
        q = [x for x in queue if x["channel"] == c.slug and "shorts" in x["kind"]]
        if pend or q:
            b = ([{"kind": "waiting", "text": f"{pend} waiting for review"}] if pend else []) + \
                [{"kind": "queued", "text": f"queued #{x['pos']}"} for x in q]
            items.append({"channel": c.slug, "emoji": c.emoji, "video": shorts.RADAR, "title": "Radar + batch Shorts",
                          "column": "shorts", "badges": b})
    return {"columns": [{"key": k, "label": v} for k, v in COLUMNS], "items": items}

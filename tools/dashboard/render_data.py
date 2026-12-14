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

COLUMNS = [("topic", "Topic"), ("script", "Script"), ("direction", "Direction"), ("draft_render", "Draft render"), ("draft_review", "Draft review"),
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


def _why(j: dict) -> str:
    """Why a job failed: kept on the job by the queue (renderq._transitions); read from the log for older jobs."""
    if j["status"] not in ("failed", "ended"):
        return ""
    if j.get("why"):
        return j["why"][:300]
    from pipeline import events
    return (j.get("note") or events.log_tail(j.get("log") or "") or "")[:300]


def _where(remote: str | None) -> str:
    """Which machine runs a job: the render server, the GCP Spot VM (tools/renderq_remote.py) or the Mac
    (tools/mac_worker.py, Chatterbox narration)."""
    if not remote:
        return "server"
    if remote == "mac":
        return "Mac"
    return "RunPod" if str(remote).startswith("runpod") else "GCP"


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
                       "why": _why(j),
                       "where": _where(j.get("remote")) if st else "",
                       "act": {"type": "job", "id": j["id"]}, "can_retry": j["status"] in ("failed", "cancelled", "expired", "ended")})

    from pipeline import macnarr
    mhb = macnarr.heartbeat()
    mac = {"settings": {k: v for k, v in macnarr.settings().items() if k in ("mode", "start", "end", "updated", "kokoro")},
           "describe": macnarr.describe(), "in_window": macnarr.in_window(), "alive": bool(mhb.get("alive")),
           "state": mhb.get("state"), "title": mhb.get("title"), "sub": mhb.get("sub"), "seen": (mhb.get("at") or "")[:16],
           "waiting": sum(1 for j in jobs if j["kind"] == macnarr.KIND and j["status"] == "queued")}
    comp = compute()
    feed = history()
    return {"mac": mac, "compute": comp, "worker": {"alive": bool(alive), "checked": (hb.get("at") or "")[:16]},
            "events": feed, "status": status(now, queue, held, alive, comp, mac, feed),
            "blocked_by": hb.get("blocked_by") if alive and (not running or hb.get("orphan")) else None,
            "orphan": hb.get("orphan") if alive else None,
            "now": now, "queue": queue, "held": held, "recent": recent, "board": board(chs, now, queue, done)}


def history(hours: float = 72, n: int = 150) -> list[dict]:
    """The "What happened" feed: logs/events.jsonl (pipeline/events.py), newest first. Left out: "queued" lines and
    the routine start/finish of test renders (style samples, idle-time filler; their failures stay), so the feed reads as a story."""
    from pipeline import events
    out = []
    for e in events.tail(600, hours=hours):
        test = e.get("via") == "filler" or str(e.get("kind") or "").startswith("style-sample")
        if e.get("event") == "queued" or (test and e.get("level") != "error"):
            continue
        out.append({k: e.get(k) for k in ("ts", "src", "event", "level", "channel", "video", "ref", "title", "why",
                                          "machine", "kind", "via") if e.get(k) not in (None, "")})
        if len(out) >= n:
            break
    return out


def status(now: list, queue: list, held: list, worker_alive: bool, comp: dict, mac: dict, feed: list) -> dict:
    """The strip at the top of the page: what runs on each machine, how much waits, what failed in the last 24 h.
    `stamp` changes whenever something happened that the rest of the page shows (a gate, an action, a finished job),
    so an open page reloads its data then instead of waiting for a click."""
    from datetime import timedelta
    on = lambda where: [n for n in now if n.get("where") == where and n.get("id")]  # noqa: E731
    label = lambda n: f"{n.get('title') or n.get('kind')}"[:90]  # noqa: E731

    def machine(key, name, alive, jobs, off="", idle="idle"):
        st = "busy" if jobs else "down" if not alive else "idle"
        return {"key": key, "name": name, "state": st, "jobs": [label(j) for j in jobs],
                "note": (off if st == "down" else idle if st == "idle" else "")}

    ws = {w.get("kind") or "gcp": w for w in comp.get("workers", [])}
    g, r = ws.get("gcp") or {}, ws.get("runpod") or {}
    rp = comp.get("runpod") or {}
    machines = [
        machine("server", "Server", worker_alive, on("server"), off="render worker is not running"),
        machine("gcp", "GCP", bool(g.get("alive")) and not g.get("down"), on("GCP"),
                off=(f"paused: {g['down']}"[:120] if g.get("down") else "worker not running" if g else "not set up"),
                idle="idle (VM starts on demand)"),
        machine("runpod", "RunPod", bool(r.get("alive")) and not r.get("down") and not rp.get("over_cap"), on("RunPod"),
                off=("over the spend cap" if rp.get("over_cap") else f"paused: {r['down']}"[:120] if r.get("down")
                     else "worker not running" if r else "not set up"),
                idle="idle (pods start on demand)" if not rp.get("pod") else "pod up, idle"),
        machine("mac", "Mac", bool(mac.get("alive")), on("Mac"), off="offline", idle="online, idle"),
    ]
    day = (datetime.now() - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    last = [e for e in feed if e.get("ts", "") >= day]
    fixed = {(e.get("channel"), e.get("title")) for e in last if e.get("event") == "ok"}
    failed, seen = [], set()
    for e in last:          # newest first: a job that failed and then passed on a retry is not a problem any more
        k = (e.get("channel"), e.get("title"))
        if e.get("level") != "error" or k in seen:
            continue
        seen.add(k)
        if k in fixed and next(x for x in last if (x.get("channel"), x.get("title")) == k).get("event") == "ok":
            continue
        failed.append(e)
    # test renders (style samples, idle-time filler) are counted apart: they never block a release
    minor = lambda e: str(e.get("kind") or "").startswith("style-sample") or e.get("via") == "filler"  # noqa: E731
    samples = len([e for e in failed if minor(e)])
    failed = [e for e in failed if not minor(e)]
    stamp = next((e["ts"] for e in feed if e.get("src") in ("gate", "action", "system", "task")
                  or e.get("event") in ("ok", "failed", "cancelled", "ended", "expired")), "")
    return {"machines": machines, "running": len([n for n in now if n.get("id")]), "queued": len(queue),
            "held": len(held), "failed_24h": failed[:20], "sample_failed_24h": samples, "stamp": stamp}


def compute() -> dict:
    """Remote workers for the Queue page's Compute card: GCP VM and RunPod (settings, spend from the ledger, current
    pod). No RunPod API call here (this runs every 10 s); tools/runpod_api.py status has the live view."""
    import sys
    from pipeline import renderq as rq
    sys.path.insert(0, str(ROOT / "tools"))
    out = {"workers": []}
    for hb in rq.remote_workers():
        at = rq.parse(hb.get("at"))
        alive = bool(at and (rq.now() - at).total_seconds() < rq.REMOTE_BEAT_MAX_S)
        down = hb.get("down_until") and rq.parse(hb["down_until"]) and rq.parse(hb["down_until"]) > rq.now()
        out["workers"].append({"name": hb.get("remote"), "kind": hb.get("kind") or "gcp", "alive": alive,
                               "down": hb.get("down") if down else None, "down_until": hb.get("down_until") if down else None,
                               "job": hb.get("job"), "starting": hb.get("starting"), "seen": (hb.get("at") or "")[:16]})
    try:
        import runpod_api as rp
        s = rp.settings()
        st = rp.state()
        out["runpod"] = {"settings": {k: s[k] for k in ("mode", "daily_cap_usd", "monthly_cap_usd", "cpu_jobs", "idle_min",
                                                         "max_rate", "image")},
                         "spend_today": rp.spend_today(), "spend_month": rp.spend_month(), "over_cap": rp.over_cap(s),
                         "pod": st.get("pod"), "gpu": st.get("gpu"), "rate": st.get("rate"), "since": (st.get("since") or "")[:16]}
    except Exception as e:
        out["runpod"] = {"error": str(e)[:200]}
    return out


def _column(code: str, vid: str, gates) -> str:
    st = {g: gates.status(code, vid, g) for g in gates.GATES}
    if st["topic"] != "approved":
        return "topic"
    if st["script"] != "approved":
        return "script"
    if "direction" in gates.order(code) and st["direction"] != "approved":
        return "direction"      # brief, hook and key-scene stills: reviewed before any long render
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
            g = {"topic": "topic", "script": "script", "direction": "direction", "draft_review": "draft", "final_review": "final"}.get(col)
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

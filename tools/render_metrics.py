"""Render metrics: one line per finished render-queue job, so the server and the GCP worker can be compared and tuned.

Shubham, 10 Dec 2026: "note down rendering metrics as well". tools/renderq_worker.after() calls record() for every
job that ends on either machine (the GCP worker calls the same after()).

Store: logs/queue/metrics.jsonl, one JSON object per job:
  id, kind, title, channel, video, level, machine ("server" or the gcloud config, e.g. "lf-render-1"), status, rc,
  queued_at, started, ended, wait_s (queued -> started), run_s (started -> ended), sync_up_s / sync_down_s (GCP only:
  rsync to and from the VM), workers (WORKERS env), output (main output file, if known), out_mb, out_s (its length),
  frames, fps_render (frames rendered per wall-clock second).

  python tools/render_metrics.py                 summary per machine and kind (last 7 days)
  python tools/render_metrics.py --days 1 --kind style-sample
  python tools/render_metrics.py backfill        add every finished job in queue.json that isn't in metrics.jsonl yet
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import renderq as rq  # noqa: E402

STORE = rq.QDIR / "metrics.jsonl"


def _secs(a: str | None, b: str | None) -> float | None:
    ta, tb = rq.parse(a), rq.parse(b)
    return round((tb - ta).total_seconds(), 1) if ta and tb else None


def output_of(j: dict) -> Path | None:
    """The job's main output file, where it can be known from the kind."""
    k, v, ch = j["kind"], j.get("video") or "", j.get("channel")
    if k == "style-sample" and v.startswith("style-"):
        slug = v.removeprefix("style-")
        return ROOT / "channels" / "_samples" / "styles" / slug / f"{slug}.mp4"
    if not v or not ch:
        return None
    d = ROOT / "channels" / ch / "videos" / v
    try:   # archived video: bring the cut back from Drive (no-op otherwise)
        sys.path.insert(0, str(ROOT / "tools"))
        import archive
        archive.ensure_final(ch, v)
    except Exception:
        pass
    for name in ("final_iso.mp4", "final.mp4"):
        if (d / name).exists():
            return d / name
    return None


def probe(p: Path) -> dict:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                            "stream=nb_read_packets:format=duration", "-of", "json", str(p)],
                           capture_output=True, text=True, timeout=120)
        d = json.loads(r.stdout or "{}")
        frames = int((d.get("streams") or [{}])[0].get("nb_read_packets") or 0) or None
        dur = float((d.get("format") or {}).get("duration") or 0) or None
        return {"frames": frames, "out_s": round(dur, 1) if dur else None}
    except Exception:
        return {}


def record(j: dict) -> dict:
    run_s = _secs(j.get("started"), j.get("ended"))
    m = {"id": j["id"], "kind": j["kind"], "title": j.get("title", ""), "channel": j.get("channel"),
         "video": j.get("video"), "level": j.get("level"), "machine": j.get("remote") or j.get("ran_on") or "server",
         "status": j.get("status"), "rc": j.get("rc"), "queued_at": j.get("queued_at"), "started": j.get("started"),
         "ended": j.get("ended"), "wait_s": _secs(j.get("waiting_since") or j.get("queued_at"), j.get("started")),
         "run_s": run_s, "sync_up_s": j.get("sync_up_s"), "sync_down_s": j.get("sync_down_s"),
         "workers": (j.get("env") or {}).get("WORKERS"), "machine_label": j.get("machine"),
         "machine_ready_s": j.get("machine_ready_s"), "check": (j.get("check") or {}).get("ok")}
    # cost: RunPod pods are billed per second at the pod's rate (machine start + sync included); GCP is on trial credit
    if str(m["machine"]).startswith("runpod") and run_s:
        try:
            sys.path.insert(0, str(ROOT / "tools"))
            import runpod_api
            m["cost_usd"] = round(run_s / 3600 * float(runpod_api.state().get("rate") or 0.22), 4)
        except Exception:
            pass
    out = output_of(j) if j.get("status") == "ok" else None
    if out and out.exists():
        st = out.stat()
        fresh = not j.get("started") or st.st_mtime >= rq.parse(j["started"]).timestamp() - 60
        if fresh:   # only count an output this job actually wrote
            m.update(output=str(out.relative_to(ROOT)), out_mb=round(st.st_size / 1e6, 1), **probe(out))
            if m.get("frames") and run_s:
                m["fps_render"] = round(m["frames"] / run_s, 2)
    STORE.parent.mkdir(parents=True, exist_ok=True)
    with open(STORE, "a") as f:
        f.write(json.dumps(m) + "\n")
    return m


def load(days: float = 7, kind: str = "") -> list[dict]:
    since = rq.now() - timedelta(days=days)
    out = []
    for line in STORE.read_text().splitlines() if STORE.exists() else []:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        e = rq.parse(m.get("ended"))
        if e and e >= since and (not kind or m["kind"].startswith(kind)):
            out.append(m)
    return out


def summary(days: float = 7, kind: str = "") -> str:
    rows = load(days, kind)
    if not rows:
        return "no metrics yet"
    groups: dict[tuple, list] = {}
    for m in rows:
        groups.setdefault((m["machine"], m["kind"]), []).append(m)
    lines = [f"{'machine':12} {'kind':22} {'jobs':>4} {'ok':>3} {'fail':>4} {'avg run':>8} {'avg wait':>8} "
             f"{'avg sync':>8} {'fps':>5} {'busy h':>6} {'cancel':>6} {'cost $':>7}"]
    for (mach, kind_), ms in sorted(groups.items()):
        ok = [m for m in ms if m["status"] == "ok"]
        bad = [m for m in ms if m["status"] in ("failed", "ended", "expired")]
        cx = [m for m in ms if m["status"] == "cancelled"]
        run = [m["run_s"] for m in ms if m.get("run_s")]
        wait = [m["wait_s"] for m in ms if m.get("wait_s") is not None]
        sync = [(m.get("sync_up_s") or 0) + (m.get("sync_down_s") or 0) for m in ms if m.get("sync_up_s") is not None]
        fps = [m["fps_render"] for m in ok if m.get("fps_render")]
        avg = lambda xs: sum(xs) / len(xs) if xs else 0  # noqa: E731
        lines.append(f"{mach:12} {kind_[:22]:22} {len(ms):4} {len(ok):3} {len(bad):4} {avg(run) / 60:7.1f}m "
                     f"{avg(wait) / 60:7.1f}m {avg(sync) / 60:7.1f}m {avg(fps):5.1f} {sum(run) / 3600:6.1f} {len(cx):6} "
                     f"{sum(m.get('cost_usd') or 0 for m in ms):7.2f}")
    span = f"last {days:g} day(s)" + (f", kind {kind}*" if kind else "")
    busy = {}
    for m in rows:
        busy[m["machine"]] = busy.get(m["machine"], 0) + (m.get("run_s") or 0)
    hours = days * 24
    util = ", ".join(f"{k} {v / 3600:.1f} h busy ({100 * v / 3600 / hours:.0f}% of {hours:g} h)" for k, v in sorted(busy.items()))
    return f"Render metrics, {span}\n" + "\n".join(lines) + f"\nUtilisation: {util}"


def backfill() -> int:
    have = {m["id"] for m in load(days=3650)}
    n = 0
    for j in rq.load()["jobs"]:
        if j["id"] not in have and j.get("status") in ("ok", "failed", "cancelled", "ended") and j.get("ended"):
            record(j)
            n += 1
    return n


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["backfill"]:
        print(f"backfilled {backfill()} jobs")
    else:
        days = float(a[a.index("--days") + 1]) if "--days" in a else 7
        kind = a[a.index("--kind") + 1] if "--kind" in a else ""
        print(summary(days, kind))

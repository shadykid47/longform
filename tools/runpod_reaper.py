#!/usr/bin/env python3
"""RunPod safety net (ops.yaml network task runpod-reaper, every 5 min): deletes lf-rp-* pods that nothing should be
paying for. The worker (tools/renderq_runpod.py) deletes its own pods; this catches what it missed:
  - a pod that is not the worker's current pod (worker restarted, crashed, or lost track of it)
  - the worker's pod when the worker has not beaten for 10 min (worker dead)
  - the worker's pod idle for idle_min + 5 min
  - any pod while a spend cap is reached or RunPod is switched off
Pods without the lf-rp- prefix are never touched. Every deletion is logged and sent as a notification.

  python tools/runpod_reaper.py tick [--dry-run]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import runpod_api as rp  # noqa: E402
from pipeline import renderq as rq  # noqa: E402


def notify(msg: str):
    try:
        import ops
        ops.notify(msg)
    except Exception:
        print("notify failed:", msg)


def tick(dry: bool = False) -> list[str]:
    s, st = rp.settings(), rp.state()
    try:
        pods = [p for p in rp.live_pods() if p["name"].startswith(rp.NAME_PREFIX)]
    except Exception as e:
        print(f"{rq.ts()} reaper: API error {e}")
        return []
    try:
        hb = json.loads((rq.QDIR / "worker-runpod.json").read_text())
        beat_age = (rq.now() - rq.parse(hb["at"])).total_seconds() / 60
    except Exception:
        hb, beat_age = {}, 1e9
    cap = rp.over_cap(s) if s.get("image") else ("RunPod is switched off" if s["mode"] != "on" else "")
    last = rq.parse(st.get("last_active") or st.get("since"))
    idle = (rq.now() - last).total_seconds() / 60 if last else 1e9
    # a pod the worker is still booting (image pull) counts as busy, up to its READY_MIN plus a margin
    since = rq.parse(st.get("since"))
    booting = bool(hb.get("starting")) and hb.get("starting") == st.get("pod") and since and \
        (rq.now() - since).total_seconds() / 60 < 45
    busy = (bool(hb.get("job")) or booting) and beat_age < 2
    done = []
    for p in pods:
        why = ""
        if cap:
            why = cap
        elif p["id"] != st.get("pod"):
            why = "not the worker's pod (lost track of it)"
        elif beat_age > 10:
            why = f"worker silent for {beat_age:.0f} min"
        elif not busy and idle > int(s["idle_min"]) + 5:
            why = f"idle {idle:.0f} min"
        if not why:
            continue
        done.append(f"{p['id']} ({(p.get('machine') or {}).get('gpuDisplayName', '?')}, ${p.get('costPerHr')}/h): {why}")
        if dry:
            continue
        try:
            rp.terminate(p["id"], f"reaper: {why}")
            if p["id"] == st.get("pod"):
                rp.save_state(pod=None, ip=None, port=None)
        except Exception as e:
            done[-1] += f" (delete failed: {e})"
    for line in done:
        print(f"{rq.ts()} reaper{' (dry run)' if dry else ''}: {line}")
    if done and not dry:
        notify("🧹 RunPod reaper deleted " + "; ".join(done)[:600])
    return done


if __name__ == "__main__":
    if sys.argv[1:2] == ["tick"]:
        tick("--dry-run" in sys.argv)
    else:
        sys.exit(__doc__)

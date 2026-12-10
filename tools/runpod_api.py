"""RunPod for the render line: settings, spend ledger and the few API calls the worker, the reaper and the dashboard
need. GraphQL at api.runpod.io (rest.runpod.io did not resolve from the server, 10 Dec 2026); key RUNPOD_API_KEY in .env.

Settings: logs/queue/runpod.json (dashboard Queue page, "RunPod"); defaults below.
Ledger:   logs/queue/runpod-ledger.jsonl, one line per pod start and stop: {"event", "pod", "gpu", "cloud", "rate", "at"}.
          Spend = sum over pods of (stop or now - start) x rate. Caps stop new pods (worker) and kill running ones (reaper).
Only pods whose name starts with NAME_PREFIX are ever created, stopped or deleted by this code.

  python tools/runpod_api.py status         settings, spend today / this month, live pods, balance
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import renderq as rq  # noqa: E402

API = "https://api.runpod.io/graphql"
NAME_PREFIX = "lf-rp-"
SETTINGS = rq.QDIR / "runpod.json"
LEDGER = rq.QDIR / "runpod-ledger.jsonl"
STATE = rq.QDIR / "runpod-state.json"
DEFAULTS = {
    "mode": "on",                       # on | off
    "image": "",                        # ghcr.io/<user>/lf-render:<ver>; empty = not ready, worker stays down
    "payload_ver": "",                  # slim image: version of the payload parts <image repo>:payload-<part>-<ver>
                                        # (tools/render_image/build-slim.sh); empty = full image, nothing to fetch
    "payload_mirror": "",               # optional HTTP dir of the parts on the GCP VM (US), tried before GHCR
    "gpus": ["NVIDIA GeForce RTX 3090", "NVIDIA RTX A4500", "NVIDIA RTX A5000", "NVIDIA RTX 4000 Ada Generation",
             "NVIDIA GeForce RTX 3090 Ti", "NVIDIA GeForce RTX 4090"],
    "clouds": ["COMMUNITY", "SECURE"],
    "max_rate": 0.45,                   # $/h: never start a pod above this
    "min_vcpu": 16, "min_ram_gb": 32, "disk_gb": 80,
    "idle_min": 10,                     # delete the pod after this long without a job
    "daily_cap_usd": 3.0, "monthly_cap_usd": 20.0,
    "cpu_jobs": "fallback",             # never | fallback (when the GCP VM is down or busy) | always (after the trial)
    "workers": 8,                       # WORKERS for Lemo-Opuscar renders on a pod
}


def key() -> str:
    k = os.environ.get("RUNPOD_API_KEY")
    if not k:
        for line in (ROOT / ".env").read_text().splitlines():
            if line.startswith("RUNPOD_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        raise RuntimeError("RUNPOD_API_KEY missing in .env")
    return k


def gql(query: str, variables: dict | None = None, timeout: int = 30) -> dict:
    r = requests.post(API, json={"query": query, "variables": variables or {}}, timeout=timeout,
                      headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"})
    r.raise_for_status()
    d = r.json()
    if d.get("errors"):
        raise RuntimeError("; ".join(e.get("message", str(e)) for e in d["errors"])[:400])
    return d["data"]


# --- settings --------------------------------------------------------------------------------------------------------
def settings() -> dict:
    try:
        s = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        s = {}
    return {**DEFAULTS, **s}


def save(changes: dict, via: str = "") -> dict:
    s = settings()
    for k, v in changes.items():
        if k not in DEFAULTS:
            raise ValueError(f"unknown setting {k}")
        if k == "mode" and v not in ("on", "off"):
            raise ValueError("mode is on or off")
        if k == "cpu_jobs" and v not in ("never", "fallback", "always"):
            raise ValueError("cpu_jobs is never, fallback or always")
        if k in ("daily_cap_usd", "monthly_cap_usd", "max_rate") and not (0 <= float(v) <= 500):
            raise ValueError(f"{k} out of range")
        if k in ("idle_min", "min_vcpu", "min_ram_gb", "disk_gb", "workers") and not (1 <= int(v) <= 1000):
            raise ValueError(f"{k} out of range")
        s[k] = v
    s.update(updated=rq.ts(), via=via)
    rq.QDIR.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2))
    tmp.replace(SETTINGS)
    return s


# --- ledger and caps -------------------------------------------------------------------------------------------------
def record(event: str, pod: str, **kv):
    rq.QDIR.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps({"event": event, "pod": pod, "at": rq.ts(), **kv}) + "\n")


def pods_in_ledger() -> dict:
    """{pod: {start, stop, rate, gpu, cloud}} from the ledger."""
    out: dict = {}
    try:
        lines = LEDGER.read_text().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        p = out.setdefault(e["pod"], {})
        if e["event"] == "start":
            p.update(start=e["at"], rate=float(e.get("rate") or 0), gpu=e.get("gpu"), cloud=e.get("cloud"))
        elif e["event"] == "stop":
            p["stop"] = e["at"]
    return out


def spend(since: datetime) -> float:
    total = 0.0
    for p in pods_in_ledger().values():
        a, b = rq.parse(p.get("start")), rq.parse(p.get("stop")) or rq.now()
        if not a:
            continue
        a = max(a, since)
        if b > a:
            total += (b - a).total_seconds() / 3600 * p.get("rate", 0)
    return round(total, 4)


def spend_today() -> float:
    return spend(rq.now().replace(hour=0, minute=0, second=0, microsecond=0))


def spend_month() -> float:
    return spend(rq.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0))


def over_cap(s: dict | None = None) -> str:
    """Reason a new pod may not start (or a running one must stop), or ''."""
    s = s or settings()
    if s["mode"] != "on":
        return "RunPod is switched off"
    if not s.get("image"):
        return "no render image set (logs/queue/runpod.json image)"
    d, m = spend_today(), spend_month()
    if d >= float(s["daily_cap_usd"]):
        return f"daily cap reached (${d:.2f} of ${float(s['daily_cap_usd']):.2f})"
    if m >= float(s["monthly_cap_usd"]):
        return f"monthly cap reached (${m:.2f} of ${float(s['monthly_cap_usd']):.2f})"
    return ""


# --- pods ------------------------------------------------------------------------------------------------------------
def prices() -> dict:
    d = gql("{ gpuTypes { id securePrice communityPrice } }")
    return {g["id"]: {"SECURE": g["securePrice"], "COMMUNITY": g["communityPrice"]} for g in d["gpuTypes"]}


def deploy(gpu: str, cloud: str, s: dict, pubkey: str) -> dict:
    q = """mutation($i: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $i) {
             id costPerHr vcpuCount memoryInGb machine { gpuDisplayName } } }"""
    i = {"cloudType": cloud, "gpuCount": 1, "gpuTypeId": gpu, "name": f"{NAME_PREFIX}{int(time.time())}",
         "imageName": s["image"], "containerDiskInGb": int(s["disk_gb"]), "volumeInGb": 0,
         "minVcpuCount": int(s["min_vcpu"]), "minMemoryInGb": int(s["min_ram_gb"]), "ports": "22/tcp",
         "startSsh": True, "env": [{"key": "PUBLIC_KEY", "value": pubkey}]}
    return gql(q, {"i": i}, timeout=60)["podFindAndDeployOnDemand"]


def pod(pid: str) -> dict | None:
    q = """query($i: PodFilter) { pod(input: $i) { id name desiredStatus costPerHr vcpuCount memoryInGb
             runtime { uptimeInSeconds ports { ip isIpPublic privatePort publicPort type } } } }"""
    return gql(q, {"i": {"podId": pid}})["pod"]


def ssh_endpoint(p: dict) -> tuple[str, int] | None:
    for x in ((p or {}).get("runtime") or {}).get("ports") or []:
        if x.get("privatePort") == 22 and x.get("isIpPublic"):
            return x["ip"], int(x["publicPort"])
    return None


def terminate(pid: str, why: str = ""):
    gql("mutation($i: PodTerminateInput!) { podTerminate(input: $i) }", {"i": {"podId": pid}})
    record("stop", pid, why=why)


def live_pods() -> list[dict]:
    d = gql("{ myself { clientBalance currentSpendPerHr pods { id name desiredStatus costPerHr lastStartedAt "
            "machine { gpuDisplayName } } } }")
    me = d["myself"]
    return [dict(p, _balance=me.get("clientBalance"), _spend_hr=me.get("currentSpendPerHr")) for p in me["pods"]]


def balance() -> dict:
    me = gql("{ myself { clientBalance currentSpendPerHr } }")["myself"]
    return {"balance": me.get("clientBalance"), "spend_per_hr": me.get("currentSpendPerHr")}


def state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(**kv):
    st = {**state(), **kv, "updated": rq.ts()}
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st))
    tmp.replace(STATE)


def summary() -> dict:
    s = settings()
    out = {"settings": s, "spend_today": spend_today(), "spend_month": spend_month(), "over_cap": over_cap(s),
           "state": state()}
    try:
        out["pods"] = [p for p in live_pods() if p["name"].startswith(NAME_PREFIX)]
        out.update(balance())
    except Exception as e:
        out["error"] = str(e)[:200]
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["status"]:
        print(json.dumps(summary(), indent=2))
    else:
        sys.exit(__doc__)

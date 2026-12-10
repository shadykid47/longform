# RunPod GPU render worker

Status: code live 10 Dec 2026; the worker starts pods only once `image` is set in `logs/queue/runpod.json`.

## What it does
- `render-worker-runpod.service` runs `tools/renderq_runpod.py`, a backend of the generic remote consumer
  `tools/renderq_remote.py` (same push / run over SSH / mirror progress / pull / requeue / watchdog code as the GCP VM).
- Caps: `cpu gpu webgl blender narrate`. It claims:
  - narration (`narrate:*`, made by `macnarr.request`): Chatterbox on CUDA, about 0.6x real time (3090);
  - jobs whose `meta.needs` include `gpu`/`webgl`/`blender`;
  - jobs with `meta.prefer: [gpu]` (WebGL styles from `logs/queue/style-routes.json`) at once; the GCP VM takes those only after
    `RENDERQ_PREFER_WAIT_MIN` (30) minutes or when no GPU worker is healthy;
  - plain CPU renders per `cpu_jobs`: `never`, `fallback` (GCP down, or the job waited 20 min) or `always` (after the GCP trial).
- A pod is created only when there is a claimable job (`podFindAndDeployOnDemand`, GPUs in `gpus` order, community then secure
  cloud, at most `max_rate` $/h, at least `min_vcpu` vCPU and `min_ram_gb`). It runs jobs back to back and is deleted after
  `idle_min` idle minutes. Pods are named `lf-rp-*`; nothing else on the account is ever touched.
- Image: `ghcr.io/<user>/lf-render:<ver>` (tools/render_image/, public, dependencies and model weights only: no code, no secrets).
  Code, Lemo-Opuscar changes and job folders are rsynced per job, like the GCP VM.
- `LEMO_ANGLE=vulkan` is forced on the pod (`gl` loses the WebGL context on RunPod GPUs).

## Settings: `logs/queue/runpod.json` (dashboard Queue page, Compute card)
`mode` on/off, `image`, `gpus`, `clouds`, `max_rate`, `min_vcpu`, `min_ram_gb`, `disk_gb`, `idle_min`, `daily_cap_usd`,
`monthly_cap_usd`, `cpu_jobs`, `workers`. Defaults in `tools/runpod_api.py` DEFAULTS.

## Money safety
- Ledger `logs/queue/runpod-ledger.jsonl`: a start and a stop line per pod with its rate; `runpod_api.spend_today/month`.
- A reached cap: no new pod; the worker deletes its pod after the running job; narration falls back to the Mac.
- `tools/runpod_reaper.py tick` (ops.yaml, every 5 min) deletes any `lf-rp-*` pod that is over the cap, switched off, not the
  worker's pod, left by a worker silent for 10 min, or idle past `idle_min + 5`. Each deletion is notified.
- `python tools/runpod_api.py status`: settings, spend, live pods, balance.

## Fallbacks
- Narration: RunPod -> Mac (after `MAC_AFTER_MIN` 20 min, or at once when no RunPod worker is healthy) -> Kokoro on the server.
- GPU-preferred renders: RunPod -> GCP VM (SwiftShader, slower) -> server.
- CPU renders: GCP VM -> RunPod (per `cpu_jobs`) -> server.

## Checks on every remote job
- Watchdog: no new log bytes and no `.progress.json` change for `STALL_MIN` (narration 25, style 40, render 45 min) or past
  `MAX_H`: the job is killed and requeued (3 tries). The server worker has the same watchdog (2 tries).
- `tools/render_check.py` after the pull: decodes, not all black, not silent, chapter encodes match. A failed check fails the job.

## Measured (10 Dec, RTX 3090 community $0.22/h)
Chatterbox 196 s of audio in 115 s (Mac: about 7x real time). lidar-survey WebGL 960 frames in 20 s (GCP SwiftShader 1176 s).
libx264 chapter encode 11.7 s (server 61 s). Per-style times: `reports/render-matrix-<date>.md`, `logs/queue/style-times.json`.

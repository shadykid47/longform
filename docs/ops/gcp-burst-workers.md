# GCP burst render workers (free-trial credits)

Status: LIVE since 10 Dec 2026 01:22 IST. One worker: `render-worker-gcp@lf-render-1`. Goal: spend the $300 GCP free-trial credit on each new Google account (90-day expiry) on extra render capacity, without changing gates or approvals.

## Done
- `gcloud` CLI installed on the render server (`e2e_vid_gen`, Google Cloud SDK 595.0.0, apt repo `packages.cloud.google.com/apt cloud-sdk`).
- 10 Dec: Shubham's existing billing account "My Billing Account 1" (017557-36038C-9D3283) is already Paid with no trial credit, and Google flags its verification as past due. Not used for this. Decision: a new Google account with its own free trial.
- 10 Dec: code written.
  - `pipeline/renderq.py`: `claim_remote()`, `remote_safe()` (kinds `render:*`, `style-sample`), `requeue()`, and a per-video busy guard in `claim()` (no two jobs on one video folder). `recover()`/`orphans()` and the local worker skip jobs that carry `remote`.
  - `tools/renderq_remote.py`: the remote consumer (start VM, rsync up, run over SSH, mirror `.progress.json`, rsync back, requeue on preemption, max 3 tries, stop VM after 15 idle min).
  - `tools/server/gcp-worker-setup.sh <config>`: creates the Spot VM (`c2d-highcpu-8`, 100 GB) and provisions it (no secrets).
  - `tools/server/render-worker-gcp@.service`: one unit per gcloud configuration.
  - Backups of the pre-change files: `/root/renderq.py.bak-1210`, `/root/renderq_worker.py.bak-1210`.
- 10 Dec: live.
  - Account: marktomarketyt@gmail.com. It is also an Owner of the Mark2Market brand channel and the inbox for IG login codes; Shubham accepted that risk.
  - Project `lf-render-1`; trial credit ₹27,732, 90 days.
  - Budget "lf-render gross spend": ₹9,000/month, alerts at 50/90/100%, counts spend before the trial credit.
  - VM `lf-worker-1`: `c2d-highcpu-16` Spot (16 vCPU / 31 GB), us-central1-a, static IP 136.80.112.236 (`lf-worker-1-ip`).
  - Trial quota is 24 vCPU across all regions (not 8) and 0 GPUs.
  - First remote job: Königgrätz radar Short, ok in 3m10s including sync (4m18s on the server). Output matched (h264 High 1080p24).
  - Server SSH key: `/root/.ssh/gcp_lf`. Shubham's Mac key is also in the VM's root `authorized_keys`.
- Measured: render server is 4 vCPU / 7 GB / no GPU (no `nvidia-smi`; ffmpeg lists nvenc but there is no card), load 6-9 while rendering, Fallen Crowns drafts run 2 h+.

## Constraints
- Trial quota: 24 vCPU across all regions, 0 GPUs (GPU quota stays 0 until the billing account is upgraded to paid). Room for one more 8-vCPU worker on this account, or a second account.
- One free trial per person/billing identity. A second account needs its own billing account and card; reusing a card across trials breaks Google's terms and risks suspension.
- Account risk (accepted by Shubham, 10 Dec): `marktomarketyt@gmail.com` also owns the Mark2Market channel and gets IG login codes. A suspension for compute abuse could reach the channel. Stay well inside the trial terms: no crypto, no extra trials on the same card, no proxying. A future second account should be a fresh one with no channel role.
- Colab is not usable as a worker (ToS bans SSH/tunnels, non-UI use, multi-account limit evasion).
- Egress out of GCP costs about $0.12/GB: outputs come back to the render server once and archive from there.

## Budget (approximate, check live pricing)
| Shape | Spot | On-demand |
|---|---|---|
| `c2d-highcpu-16` (live worker) | ~$0.13–0.18/h | ~$0.55–0.60/h |
| `c2d-highcpu-8` (setup script default) | ~$0.06–0.08/h | ~$0.20–0.30/h |

The worker stops after 15 idle minutes, so cost follows render hours. ₹27,732 credit covers far more Spot hours than 90 days of renders. Budget "lf-render gross spend" ₹9,000/month alerts at 50/90/100%.

## How it runs
Full routing rules: docs/ops/README.md, "Render queue".

```
 producers                          logs/queue/queue.json                 consumers
 ops.py tick (task:daily, ...)  ─┐                                    ┌─ render-worker (server, 4 vCPU)
 dashboard (Full render,       ├─> pipeline/renderq.py ─────────────┤    everything; holds the render lock
   remote_ok=True; /script ...)  │   claim() / claim_remote()         │    leaves remote-safe jobs to the VM
 renderq submit (render:*)  ─────┘                                    └─ render-worker-gcp@lf-render-1
                                                                           remote-safe only, no lock
                                                                           rsync up -> ssh run -> rsync back
```

- Remote-safe: `render:*`, `style-sample`, or `meta.remote_ok` (dashboard Full render and Re-render builds), level ≥ 1.
  `task:*` (daily, shorts-batch) and `claude -p` jobs stay on the server.
- Local worker skips remote-safe jobs while the VM worker is healthy (heartbeat < 2 min, not down), unless the job
  has waited 20 min. So the VM takes the long render and the server keeps the `claude -p` sessions and small jobs.
- VM won't start (Spot stockout, quota, billing): job requeued without using a try, worker marked down 20 min
  (`GCP_DOWN_MIN`), local worker takes over. Preempted mid-render: requeued (max 3 tries), resumes from finished chunks.
- Fallen Crowns daily queues its draft/full renders (`python -m pipeline.renderq submit --kind render:fc-draft|fc-full`)
  instead of running build.py inside the `claude -p` session.
- No two jobs on one video folder (busy guard in `claim()`). Remote worker never takes `/tmp/longform-daily.lock`.
- Sync back: outputs copied; `gates.json` / `state.json` merged (gate keys from the server, render progress,
  `last_render` and new log lines from the VM), so a gate approved on the dashboard mid-render is kept.
- Encoder on the VM is `libx264` with the server's `VENC` settings, so clips from either machine concat with `-c copy`.
- VMs never upload, never approve, never hold `.env`.

## Adding a worker
1. New Google account (no channel role): start the trial, create a project, enable the Compute Engine API.
2. On the server:
   ```
   gcloud auth login --no-launch-browser
   gcloud config configurations create lf-render-2
   gcloud config set account <account>
   gcloud config set project lf-render-2
   gcloud config set compute/zone us-central1-a
   sh tools/server/gcp-worker-setup.sh lf-render-2 lf-worker-2 us-central1-a c2d-highcpu-16
   systemctl enable --now render-worker-gcp@lf-render-2
   ```
3. Add a budget with alerts in the new project.
4. Test with a Short before letting it take a full draft.

## To do
- Consider moving the VM to asia-south1 (Mumbai): RTT from the server ~10–30 ms instead of 262 ms, so syncs ~5–10× faster. Means recreating it with gcp-worker-setup.sh (zone arg) and a new static IP; check c2d Spot availability there first.
- Full draft on the VM (only a Short has run remotely so far). First real one: the next Fallen Crowns daily draft or a dashboard Full render.
- Level-0 (release-blocking) jobs stay local by design (`remote_safe` needs level ≥ 1). Revisit after a few clean remote drafts.
- Shorts batches (`task:shorts-batch`) still render inside the `claude -p` session on the server; move them to `renderq submit` if they get slow.
- ~~setup script default~~: now `c2d-highcpu-16` (10 Dec).
- Before the trial ends (~9 Mar 2027): upgrade or delete. Upgrading keeps leftover credit and allows GPU quota requests, but the card is charged afterwards. Default: delete VM, disk and static IP (`lf-worker-1-ip`, billed while reserved).

## Resolved
- 10 Dec: VM runs around the clock on filler (tools/filler.py: sample Shorts renders, vertical style versions, style previews) while the trial credit lasts; it still stops after 15 idle min if the filler runs dry.
- 10 Dec: sync size. Push skips outputs every build rebuilds (`PUSH_EXCLUDES` in tools/renderq_remote.py: finals, FC picture.mp4, backups, previews, M2M review/ and the old run.py draft in render/). First push: mongol-empire 11.4 → 3.9 GB, ai-startups 16.4 → 5.8 GB. picture.mp4 is never pulled back and the server's copy is dropped after a remote job (rebuilt from chunks).
- 10 Dec: VM disk. After each job the worker keeps the most recently used video or sample folder on the VM (`GCP_KEEP_DIRS`, default 1 since 11 Dec) and deletes older ones; logs VM free disk.
- 10 Dec: link speed server ↔ us-central1: 4 MB/s up, 6 MB/s down, 262 ms RTT (single TCP stream, latency-bound). First FC push ~16 min, final.mp4 back ~10 min.
- Render workers: already `GCP_WORKERS=12` in the unit (not 7).
- 10 Dec: remote exit codes. Jobs ran under `setsid`, which forked, so ssh returned 0 for every job (failures showed as ok). Now `setsid -w`.
- 10 Dec: style samples (23) queued for the VM, level 3 = VM-only while it is up; WORKERS=6 and ASR_WARN_ONLY=1 per job (see tools/style_samples.py).
- Routing (10 Dec): remote-safe jobs preferred on the VM, gate-file merge on pull, down-marking, `renderq submit` CLI; documented in docs/ops/README.md and CLAUDE.md.
- GPU on the render server: none (10 Dec).
- `render-worker` restarted on the patched code at 01:22 IST, 10 Dec.

## Storage lifecycle (forever)
- Scratch model: the worker disk (100 GB pd-balanced) holds nothing that is not on the render server or Google Drive. Anything on it can be deleted and pushed again. Jobs run inside the `lf-render` container (no mounts), so job folders live in the container's writable layer under `/var/lib/containerd`.
- Where the space went (11 Dec, 76 GB used): docker/containerd 37 GB (7 `lf-render` tags of ~32 GB, mostly shared layers, plus the RunPod slim image and the nvidia base), `/root` 25 GB (`.cache` 7 GB: pip 3.2, huggingface 2.8, playwright 1.4; `lemo-opuscar` 9 GB; `longform` 8 GB), `/srv/lf-payload` 9 GB (RunPod payload parts), apt cache 0.5 GB, journal 0.2 GB.
- Keep-1 rule: after each job `cleanup_remote` keeps only that job's folder (`channels/*/videos/<id>` or `channels/_samples/styles/<x>`) and deletes the rest (`GCP_KEEP_DIRS=1`).
- Pre-job guard (`disk_guard`, after the VM is up, before the push): free < `GCP_MIN_FREE_GB` (default 30) runs the deep clean. Still < 15 GB: the job fails with "worker disk full" (no retry used), the worker is marked down for 60 min, and a Telegram notice goes out.
- Deep clean (`deep_clean`): all video and sample folders except the current job's (VM and container), `/tmp` files older than 1 day, `apt-get clean`, `journalctl --vacuum-size=200M`, pip and npm caches, and every docker image no running container uses (the `GCP_IMAGE` stays). Never touched: huggingface and playwright caches (model weights), `lemo-opuscar`, `/opt/ffmpeg7`, `/srv/lf-payload`, `/root/lf-render-build`.
- Weekly: ops task `gcp-clean` (Sun 11:30 IST) runs `python tools/renderq_remote.py clean --deep`. It writes the drain flag `logs/queue/drain-lf-render-1.json`: the worker finishes its current job but claims no new one, and its heartbeat reads as down so other workers take the queue. The CLI waits up to 90 min (`--drain-wait`), cleans, then deletes the flag, also on error. The flag expires on its own 30 min after the wait. It skips when the VM is stopped and never starts the VM. By hand: the same command; `rm logs/queue/drain-lf-render-1.json` lifts a drain.
- Alerts and numbers: after every job the free GB is written to `logs/queue/vm-<config>-disk.json` (`free_gb`, `at`, `alerted`) for the dashboard and digest. Free < 20 GB sends one Telegram text per day.
- Rebuild from scratch: delete the VM (keep static IP `lf-worker-1-ip`), then `sh tools/server/gcp-worker-setup.sh lf-render-1`. It is idempotent, recreates the 100 GB disk, packages, venv, models and the journald cap (`SystemMaxUse=500M`). Rebuild or pull the `lf-render` image if `GCP_IMAGE` is used, then `systemctl restart render-worker-gcp@lf-render-1` when no job is running.
- End of trial (~9 Mar 2027): delete the VM, its disk and the static IP (`gcloud compute instances delete lf-worker-1`, `gcloud compute addresses delete lf-worker-1-ip`), or the card is charged.

## Storage and setup fixes (11 Dec, style-sample failures)
- Floors: `GCP_MIN_FREE_GB` 24 (was 30: the disk sits at ~27 GB free once scratch is gone, so every job ran a deep clean), `GCP_FAIL_FREE_GB` 12 (was a fixed 15), `GCP_CONTAINER_RW_GB` 3.
- Style builds run in place in the container (`/root/lemo-opuscar/styles/<slug>/demo`), so `out/`, `out_*`, `chk/` pile up in its writable layer, where the `channels/` cleanup never looked. `cleanup_remote` now deletes them per style job; the deep clean deletes them for every style and recreates `lf-render` from the image when its writable layer is over 3 GB.
- The worker recreates the container when its image ID differs from the `GCP_IMAGE` tag (it compared only the tag name before).
- A `clean --deep` run from a shell has no `GCP_IMAGE`; it used to delete the tagged image (every image no running container uses). The CLI now reads `GCP_IMAGE` from the unit file, and `reset_container` refuses to run without it.
- Image `2026.12.10d` on the VM = rebuilt image + poppler-utils, librosa, brotli (a thin layer build in /root/lf-patch2). The repo Dockerfile already lists them for the next full build.
- Source gaps (gitignored in Lemo, missing on the server too, not synced away): comic-history `demo/src/sheet-*.png`, text-flash-cuts `demo/assets/*.png|jpg`. They were Codex image generations; they need new generations, not a sync fix.

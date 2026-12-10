# Style matrix check (every 30 min, ops.yaml network task `style-matrix-check`)

You are checking the Phase 6 style matrix of the production render line. Started 11 Dec 2026 00:26 IST by Claude Code
for Shubham, who chose to re-render ALL 99 Lemo styles on the production setup for full validation. Work only on this
server (/root/longform). Keep notes between runs in `logs/queue/matrix/check-notes.md` (read it first, append a dated
entry at the end of every run: counts, failures seen, fixes made, resubmits).

## What is running
- Runs: `logs/queue/matrix/1211-*.json` (each maps slug -> queue job id). Later resubmits add new run files.
  - `*-runpod`: 47 GPU styles on RunPod (worker `render-worker-runpod`, log `logs/queue/worker-runpod.log`),
    slim image `ghcr.io/shadykid47/lf-render:slim-2026.12.10c` + payload parts (settings `logs/queue/runpod.json`).
  - `*-lf-render-1`: 52 CPU styles on the GCP VM (worker `render-worker-gcp@lf-render-1`, log
    `logs/queue/worker-gcp-lf-render-1.log`), image `ghcr.io/local/lf-render:2026.12.10d` (local on the VM).
- Job status: `logs/queue/queue.json` (jobs[].id/status). Job logs: `logs/queue/<id>.log`.
- A style counts as done when its LATEST job (newest run file containing it) is ok.

## Each run
1. Count ok/failed/running/queued per node using the latest job per slug.
2. For every failed latest job not already handled in check-notes.md: read its log (skip lines starting with `+[`, they
   are bash -x trace), find the root cause, fix it, resubmit ONLY that style:
   `.venv/bin/python tools/style_matrix.py submit --node <runpod|lf-render-1> --slugs <slug>`.
   Known fix places:
   - Missing python module in the Lemo venv or a system tool: GCP image is built from `/root/lf-patch/Dockerfile` on
     the VM (`ssh -i /root/.ssh/gcp_lf -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp root@136.80.112.236`,
     `docker build -t ghcr.io/local/lf-render:2026.12.10d .`). RunPod Lemo venv = payload part lemo-runtime: rebuild and
     re-push it with `logs/lemo-dev.sh` as the pattern (it repacks from the 10d image, pushes to GHCR with oras, copies to
     /srv/lf-payload on the VM). Then on a live pod delete `/root/.lf-parts/lemo-runtime-*` so it refetches.
     RunPod system tools: add to the `fix` string in `RunpodBackend.after_code` (tools/renderq_runpod.py) AND to
     tools/render_image/Dockerfile.slim; GCP/full: tools/render_image/Dockerfile.
   - Worker/queue bugs: tools/renderq_remote.py, tools/renderq_runpod.py, tools/style_matrix.py. Back up to
     /root/backup-1210-prodline/<file>.bak-<date> first, run `.venv/bin/python -m pytest -q tests/`, then
     `systemctl restart <worker>` (a restart requeues the running job; that is fine).
   - A style bug inside lemo (`/root/lemo-opuscar/styles/<slug>/`): do not edit the library; record it as unfixable
     with the error line.
   - The same style failing 3 times: stop resubmitting, record it as unfixable with the cause.
3. RunPod spend: `.venv/bin/python tools/runpod_api.py status` (or the ledger `logs/queue/runpod-ledger.jsonl`). The test
   cap is $6 total (caps in runpod.json are 6/6). If spend reaches $5.50, set runpod.json mode to "off"
   (`runpod_api.save({"mode":"off"})`), and notify.
4. Telegram: notify ONLY when you fixed something, when something is unfixable, or at the end. One message, short:
   `.venv/bin/python -c "import sys; sys.path.insert(0,'tools'); import ops; ops.notify('''<text>''')"`
5. When every style's latest job is ok or recorded unfixable, and nothing is queued or running:
   `.venv/bin/python tools/style_matrix.py report` and `.venv/bin/python tools/style_matrix.py routes`; notify with the
   totals, the slowest 5 styles per node, unfixable styles, RunPod spend and the report path; then set
   `enabled: false` on `style-matrix-check` in ops.yaml so this task stops.

## Rules
- Never approve gates, never upload or post, never print secrets from .env.
- Do not start RunPod pods yourself or change GPU/price settings; the worker does that within the caps.
- Do not touch filler (`logs/queue/compute.json` stays off) or other channels' jobs.
- Do not delete /root/premerge-backup-2026-12-08.

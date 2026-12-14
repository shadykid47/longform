# Operations: one scheduler for every channel

Cron has a single line on the render server:

```
*/5 * * * * cd /root/longform && .venv/bin/python tools/ops.py tick >> logs/ops/tick.log 2>&1
```

`tick` reads the schedules and starts whatever is due. No schedule lives in cron, so adding, pausing or retiming a channel is a YAML edit.

| Where | What |
|---|---|
| `channels/<slug>/channel.yaml` → `ops:` | Registry entry: code, callback code (legacy), emoji, status, social ids, the channel's tasks |
| `ops.yaml` | Timezone, render lock, defaults, network tasks (morning digest, Sunday disk report) |
| `pipeline/channels.py` | Loader. Used by tools/ops.py, pipeline/gates.py, tools/social/publish.py, tools/schedule.py, tools/telegram_bot.py |
| `logs/ops/state.json` | Last slot, start/end time and exit code per task |
| `logs/ops/<slug>/<task>-YYYY-MM-DD.log` | Task output |

```
.venv/bin/python tools/ops.py list              # every task: schedule, last run, exit code, next run or why it's off
.venv/bin/python tools/ops.py tick --dry-run    # what would start right now
.venv/bin/python tools/ops.py run mark2market daily   # start one now, detached
.venv/bin/python tools/ops.py digest --print    # preview the morning digest without sending it
```

## Growth tasks (docs/growth-playbook.md)
- `metrics` (daily): `tools/research/metrics.py`, appends `channels/<slug>/ops/metrics.jsonl`; feeds the digest's sprint line.
- `radar` (daily, quick) and `radar-deep` (Sunday): `tools/research/radar.py`, writes `channels/<slug>/research/`.
  Inputs: the channel.yaml `research:` block (competitors, keywords, suggest, wiki_seeds, trends_geo, hn, news, exclude).
- `dashboard` (network, every 15 min): `tools/dashboard/build.py` rebuilds https://dash.216-48-183-238.sslip.io (docs/server.md). The page also previews and approves (gates, Shorts, IG/FB posts) through `tools/dashboard/server.py`; nothing on it uploads directly. The **Channels** page (`#channels/<slug>`) shows per live channel: the pipeline (gates, stage, log; Move forward = Telegram /go, Pause/Resume, Add note), every preview file (cuts, previews, chapter renders, thumbnails, scripts), every Short by state, and the **Design** tab: palette, fonts, Kokoro voice, style notes and brand images, saved to `channels/<slug>/brand/design.json` (pipeline/design.py). Voice: **Play sample** next to the picker (plays at the chosen speed) and **Hear every voice** (Play / Use per voice); samples are `channels/_samples/voices/<slug>/<voice>.mp3` from `tools/voice_samples.py` (run it once for a new channel), served by `GET /api/voice`. Renderers read the generated `design.gen.json`/`design.gen.css` next to them; changes apply to renders made after saving (M2M: chapters that already exist need `REDO=1 sh iso/build.sh`).
- **Styles** page (`#styles`): style sample films from `tools/style_samples.py` (Lemo-Opuscar demo films of candidate documentary looks, rendered through the render queue at level 3 into `channels/_samples/styles/<slug>/`), plus the Mark2Market style tests and the styles in use. Internal preview only; the library demos are CC BY 4.0 with third-party parts under their own terms (each folder's CREDITS).
- **Reject** on the dashboard (gates and videos, Shorts, IG/FB posts, style samples): the item is removed and its files are deleted for good, no undo (Shubham, 9 Dec 2026). A gate's Reject deletes the whole video folder. Each rejection leaves one line (what, when, optional reason; no files) in `channels/<slug>/rejected.jsonl` (`pipeline/rejects.py`; `python -m pipeline.rejects` lists them), so later runs don't propose the same thing again. Refused for anything already on YouTube/IG/FB and for videos with a queued or running job. Rejected style samples are listed in `channels/_samples/styles/rejected.json` and never queued again.
- Shorts stills: manifest field `stills` [{at, dur, prompt}] adds Antigravity 9:16 stills to a Short (pipeline/shorts.py `stills()`, channel style in `STILL_STYLE`; falls back to the plain cut on agy failure or quota).
- `shorts-batch` (daily, live channels): `docs/ops/shorts-batch-prompt.md`, renders tomorrow's 3 Shorts for approval.

## Statuses
- `live`: produces and publishes, always after Shubham's approval.
- `gated`: produces up to the final gate and publishes nothing (the launch gate in docs/multi-channel-sop.md).
- `upcoming` / `paused`: nothing runs. A task can narrow this with `statuses: [live]`.

## Task keys
`at: "HH:MM"` or `every: 15m`; `days: [mon, ...]`; `prompt: <md>` (runs `claude -p`; the prompt gets a header with the
channel, and `{{slug}} {{name}} {{code}} {{status}} {{dir}}` are filled in) or `cmd: "<shell>"` (`{slug}`, `{code}`
filled in; a leading `python` means the repo venv); `heavy: true` (takes the shared render lock, so renders never
overlap; dashboard jobs use the same lock); `lock_wait_h`; `max_late_h` (missed by more than this means skipped, not run
late); `requires: published` (off until the channel has a long video with a youtube_id); `enabled: false`.

A task seen for the first time waits for its next slot, so a new channel never fires a stale run.

Heavy work runs one job at a time. Spread the `at` times of `heavy` tasks so each channel's daily run finishes before
the next starts (a Mark2Market or Fallen Crowns run takes 1–4 h on CPU). At about 4 live channels the night is full:
then move renders to a GPU box or give each channel two nights a week (`days:`). Since 10 Dec 2026 the long renders
go to the GCP worker (below), so the night is mostly the `claude -p` sessions themselves.

## Launching a channel (after Shubham approves it at the launch gate)
1. Shubham creates the YouTube brand channel, Instagram account and Facebook Page (passwords, phone checks, CAPTCHAs).
2. `git mv channels/_upcoming/<slug> channels/<slug>`; fill `channel:` (handle, ids, voice, style) in channel.yaml.
3. Write the channel's daily prompt as `docs/daily-run-prompt-<slug>.md`, modelled on docs/daily-run-prompt-fallen-crowns.md
   (its own renderer, voice and angle: no shared templates across channels, per the policy guardrails).
4. Add social ids to `ops.social` (token in .env as `<CODE>_META_TOKEN`, never in YAML) and create `social/queue.json`.
5. Add tasks: copy Fallen Crowns' `daily`, `social`, `comments` and `analytics`, with a free `at` slot for `daily`.
6. Write `channels/<slug>/recipe.py`: the channel adapter (contract and defaults: `pipeline/recipe.py`). Copy the
   recipe of the channel whose renderer it shares (`channels/fallen-crowns/recipe.py` or `channels/mark2market/recipe.py`)
   and edit paths and prompts. It holds everything shared code used to branch on: where gate state is stored, which
   files each gate reviews, and the script, draft, full-render and re-render steps the dashboard starts. No shared file
   changes. Without it the channel still gets the topic gate, and every production action on the dashboard refuses
   with a message that names the missing file. Check: `python -m pipeline.gates selftest` and
   `python -c "from pipeline import recipe; print(recipe.get('<slug>').final_job('<id>', __import__('pathlib').Path('channels/<slug>/videos/<id>').resolve()))"`.
7. YouTube: `channel.youtube_channel_id` in channel.yaml is required before any upload (the wrong-channel token check
   needs it; `publish._youtube` refuses without it). Token file: `ops.youtube_token`, default `token-<slug>.json`.
8. Set `status: gated`, then run `tools/ops.py list` and `tools/ops.py tick --dry-run`. The dashboard API and the
   notifier pick up the new channel and its recipe without a restart (gates follow channel.yaml since 11 Dec 2026).
9. Not in the recipe yet (still per-channel code, do these by hand): palette and fonts in `pipeline/design.py` `SPECS`,
   Shorts still style in `pipeline/shorts.py` `STILL_STYLE`, archive intermediates in `tools/archive.py` `INTERMEDIATE`.
10. Set `status: live` only when Shubham says the channel may publish.

## Render queue (one heavy job at a time, all channels)
Heavy work never takes the render lock by hand. `pipeline/renderq.py` holds the queue (`logs/queue/queue.json`); the
`render-worker` service (`tools/renderq_worker.py`, unit `tools/server/render-worker.service`) runs one job at a time
while holding `/tmp/longform-daily.lock`, so the scripts that still flock it (the one-off `tools/server/nvidia-update.sh`)
never overlap. Producers: `tools/ops.py` heavy tasks (`heavy: true`; optional `level:`) and dashboard jobs (`tools/actions.py` via `tools/jobs.py`).
- Two consumers (since 10 Dec 2026): the local `render-worker` (this server, 4 vCPU) and `render-worker-gcp@<config>`
  (`tools/renderq_remote.py`, a 16-vCPU GCP Spot VM; setup and budget in docs/ops/gcp-burst-workers.md).
  - Remote-safe jobs (`renderq.remote_safe`): kinds `render:*` and `style-sample`, plus jobs whose producer set
    `meta.remote_ok` (dashboard Full render and Re-render builds via `jobs.start(..., remote_ok=True)`). Level ≥ 1 only.
    Never `claude -p` jobs, scripts, gates or uploads: `task:*` (daily, shorts-batch) and `job:script/fix/go/topics` stay local.
  - While a remote worker is healthy (`renderq.remote_available()`: heartbeat `logs/queue/worker-<config>.json` under
    2 min old, not `down_until`), the local worker leaves remote-safe jobs to it, unless one has waited 20 min
    (`RENDERQ_LOCAL_FALLBACK_MIN`; the VM is busy with another job). The VM failing to start (Spot stockout, quota)
    requeues the job without using a try and marks the worker down for 20 min, so the local worker takes over.
  - Producers that render inside a `claude -p` session queue the render instead of running it:
    `python -m pipeline.renderq submit --channel <slug> --video <id> --kind render:<name> -- <command ...>`
    (Fallen Crowns daily does this for draft/full renders).
  - No two jobs run on one video folder (`claim()` busy guard). The VM gets code + the job's folder by rsync, no
    secrets; outputs come back by rsync, but gate stores (`gates.json`, `state.json`) are merged, not copied: gate keys
    from the server, render progress and `last_render` from the VM, so a gate approved mid-render is kept.
- Order: jobs moved to the front, then level (0 release-blocking, 1 gate work and `daily`, 2 Shorts, 3 research), then
  channels take turns, then arrival. A heavy task not started within its `lock_wait_h` expires.
- Live progress: renderers write `channels/<slug>/videos/<id>/.progress.json` (`renderq.progress()`; iso `build.sh`,
  Fallen Crowns `build.py` and `shorts.py`, `run.py` stages).
- Live progress: renderers write `videos/<id>/.progress.json` (`renderq.progress(stage, done, total, unit)` per chunk/chapter). Run Lemo-Opuscar renders through `renderq.watch(cmd, vdir, cwd=LIB)` (shell: `PYTHONPATH=$ROOT $PY -m pipeline.renderq watch <vdir> -- node core/render/video.mjs ...`): it turns the frame counter into progress inside the step, and the ETA comes from the current step's speed. Without it the bar sits still for a whole chunk.
- Watch and manage: the dashboard **Queue** page (`#queue`): rendering now, up next with estimated start times (median of past ok runs of the same kind), held jobs, recent jobs (filter, full log, retry). Actions: cancel, move to front, hold / release (`renderq.hold/release`; a held job never starts), retry (`renderq.retry`, same command as a new job). A status pill in the header shows the queue on every page. Telegram `/queue`, `/stop <job>`.
- Worker restarts: the unit uses `KillMode=process`, so a running job survives a restart without the render lock. The worker now treats it as an orphan (`renderq.orphans()`) and starts nothing until it ends; the dashboard shows "Waiting for a job from before a worker restart".
  Cancelling a render keeps finished chapters/chunks; the next run resumes.
- Logs: `logs/queue/<id>.log`, worker log `logs/queue/worker.log`.

## History: what happened, one place (since 11 Dec 2026)

`logs/events.jsonl` is the single append-only record for every channel (`pipeline/events.py`). Each line is one event:
`ts, src (queue | task | gate | action | system), event, level (info | ok | warn | error), channel, video, ref, title, why`.

- Queue: every status change of every job on every worker (server, GCP, RunPod, Mac) is recorded in one place,
  `renderq._locked()`; no worker has to remember to log. A job that fails keeps the reason on itself (`why`: its note,
  or the last lines of its log), so the dashboard and the Telegram line say why without opening the log.
- Scheduler: `tools/ops.py` records start and end of fixed-time tasks, and an interval task only when it starts or
  stops failing. A task that runs past `timeout_h` (default 2 h; 12 h for heavy and `claude -p` tasks) is killed and
  recorded, so a hung command can no longer hold its lock and skip every later slot silently.
- Gates (`pipeline/gates.py`), dashboard actions (`tools/dashboard/server.py`) and YouTube uploads are recorded too.
- Read it: dashboard "Right now" strip and "What happened" card (Overview and Queue pages, live every 10 s), or
  `python tools/ops.py events [N] [--failed]`.
- New code that changes state calls `events.emit(src, event, channel=..., video=..., title=..., why=...)`. It never raises.
- The file trims itself to its newest half at 8 MB.

The dashboard reloads its page data by itself when something it shows changed (`render.status.stamp`), unless a
sheet is open, a field has focus or a video is playing.

## Filler: both machines busy all the time (since 10 Dec 2026)
Shubham: "use the compute of both the server and gcp efficiently and all the time; work on samples of Shorts and
Reels all the time". `tools/filler.py tick` runs every 5 min (`ops.yaml` network task `filler`); `tools/filler.py status`
shows today's counts. Real work always goes first: filler is level 4 (`renderq.LEVELS`), its renders level 3.
1. **Sample Shorts** (Claude, on the server): per live channel up to 6 a day, 3 h apart, lanes alternating cut / radar,
   prompt `docs/ops/short-sample-prompt.md`. One candidate per job, `"sample": true`, unscheduled, unapproved; it shows in
   the channel's Shorts tab. Renders are queued as `render:short-sample` and run on the GCP worker.
2. **Vertical style versions** (Claude): up to 2 a day, a 9:16 version of a style that already has a 16:9 sample, built
   in `channels/_samples/styles/<slug>-vertical/` per the library's MY-STYLES.md (`docs/ops/vertical-style-prompt.md`),
   rendered on the VM via `style_samples.py build-custom`. Shown on the Styles page as "(9:16)".
3. **Style previews** (pure render): one `style-sample` job kept queued for the VM, curated list first, then every
   other library style (`style_samples.queue_next`; a style that failed twice is skipped).
- **Server window:** filler writes `logs/queue/local-window.json` (`ok_until` = 60 min before the next scheduled heavy
  task). The local worker starts level-4 jobs, and VM-type jobs the VM hasn't taken for 5 min, only inside it, so the
  nightly runs and Shorts batches are never delayed. Level-3/4 VM jobs never fall back to the server outside it.
- **Notifications:** sample Shorts get one Telegram line at most every 6 h; real Shorts as before.
- **Cost:** the VM stays busy while the trial credit lasts (about $110/month Spot; the ₹9,000/month budget alert will
  fire). Claude: about 14 filler sessions a day; lower `SHORTS_PER_DAY` / `VERTICAL_PER_DAY` in tools/filler.py to cut it.

## Shorts upload (`shorts-upload`, every 15 min per channel)
`tools/shorts_upload.py <slug>` uploads approved, slotted Shorts (`schedule_ist` in shorts.json, not withdrawn, no
`youtube_id`) as private with `publishAt` = the slot, from 24 h before it. A Short cut from a long video waits for that
video's YouTube id (state.json or `related_video`) and gets "Full documentary: <link>" in its description; a Telegram
line warns when a slot is under 3 h away and still waiting. IG/FB Reels with `after_short` in social/queue.json post only
after their YouTube Short is uploaded (tools/social/publish.py `short_pending`).

**Schedule from the dashboard (since 11 Dec 2026).** An approved Short gets a **Schedule** button on its card (Channels,
Shorts). The owner picks the platforms (YouTube Shorts, Instagram Reels, Facebook Reels) and, for each, "now" or a time
in IST: when the YouTube Short is uploaded (private), when it goes public, and when the Reel posts. The server writes it
through `pipeline/short_schedule.py`: `platforms`, `schedule_ist`, `upload_ist`, `public_now`, `social_ist` in
shorts.json, and one approved Reel entry `<video>-reel-<short id>` in `social/queue.json`. With `upload_ist` set the
uploader waits for that time instead of the 24 h window; a public time under 20 min away (or "now") is uploaded public
directly. **Unschedule** takes it off every platform it has not reached; what is already on YouTube/IG/FB is never changed.

## Google Drive archive (`archive`, daily 04:00 and 16:00, network tasks)

The server disk is small, so Drive (`gdrive:`, folder `longform/<channel>/videos/<id>/`) is the store and the server keeps work in progress. `tools/archive.py` moves files in two steps:

- Step A, `prune`: when the **final gate is approved**, the rebuildable intermediates go to Drive and are deleted locally (`INTERMEDIATE` in archive.py: M2M `iso/ render/ review/` plus `final.mp4` once a `final_iso`/`final_dossier` cut exists; Fallen Crowns `chunks/ picture.mp4`). `ARCHIVED.json` gets `stage: intermediates`.
- Step B, `push`: 1 day after the YouTube upload (`--days`, default 1) everything bulky goes (finals, shorts). `stage: full`. A record without `stage` counts as `full`.
- `auto` runs A then B for every channel, skipping videos with a queued/running/held render-queue job. If free disk is under 25 GB it runs B with `--days 0` and also moves old (14 days) style-sample media from `channels/_samples/styles/` to `gdrive:longform/_samples/styles/`. Any rclone failure is sent to Telegram (text) via `ops.notify`; nothing is deleted when `rclone check --one-way` fails.
- Deleted files always stay listed in `ARCHIVED.json` (`deleted`); metadata (json, md, txt, srt, yaml, thumbnail*.jpg) stays on the server.
- **Fetch is automatic**: `ensure_local(channel, id, [rel, ...])` in archive.py restores missing archived files. It is wired into `shorts_upload`, `distribution`, `carousel`, `render_metrics`, `pipeline/stages/publish.py`, `channels/fallen-crowns/build.py` (chunks), `channels/mark2market/iso/build.sh` (iso) and `tools/renderq_remote.py` (before the push to GCP). It does nothing without `ARCHIVED.json`. A restored video gets `stage: restored` and is archived again after 1 day. Manual: `fetch <channel> <id> [subpath]`.
- `push` options: `--all` deletes the whole folder; `--keep GLOB` keeps extra files. `prune <channel> <id> [--dry-run]` runs step A for one video. `status` shows remote, free disk, archived folders per stage, Drive quota; `ops.py cleanup` (Sunday) also reports Drive usage and the stage counts.
- **Dashboard**: archived videos play from a read-only rclone mount, `/mnt/gdrive` (`rclone-gdrive.service`, unit in tools/server/, `--vfs-cache-max-size 10G`). Caddy (`/root/postiz/Caddyfile`, the compose file mounts `/mnt/gdrive` at `/srv/gdrive`) serves `/archive/<channel>/videos/<id>/<file>` with Range support; `tools/dashboard/build.py media()` uses that URL when a file is listed in `deleted`.

Setup (once): on a machine with a browser run `rclone authorize "drive"`, then on the server
`rclone config create gdrive drive scope drive.file token '<json>'`. The token lives in `~/.config/rclone/rclone.conf`; never print or commit it.

## Mac narration (Chatterbox, added 10 Dec 2026)
Long-video narration runs on Shubham's Mac with Chatterbox, which reads far better than Kokoro, at about 7x real time on the Apple GPU. A 38-min video takes ~4.5 h. Plan and CLI: `pipeline/macnarr.py`. Worker: `tools/mac_worker.py`.
- Setting: dashboard Queue page → "Mac narration". `always` (default, whenever the Mac is on) | `window` (start/end, may cross midnight) | `off` (Kokoro on the server, as before). Stored in `logs/queue/mac-narration.json`.
- Flow: the M2M `tts` stage and Fallen Crowns `build.py` queue a `narrate:mac` job and stop without failing. The Mac polls over ssh, claims it, narrates each chapter (lexicon + Whisper QA retakes) and rsyncs the wav back. `done` then queues the waiting command (`run.py go <id>` or the same `build.py` call) as `job:after-narration`.
- The local render worker and the GCP worker never take `narrate:*` (`renderq.MAC_KINDS`).
- Mac asleep or offline: the job waits, and the dashboard shows "waits for the Mac". If the Mac stops mid-job, the next claim requeues it and resumes from the first chapter not yet on the server. Cancel on the dashboard stops the current chapter.
- Heartbeat: `logs/queue/mac-worker.json`.
- Mac install: `ssh e2e_vid_gen cat /root/longform/tools/mac/setup.sh | sh`. This sets up venv `~/.venvs/chatterbox`, work dir `~/longform-mac` and launchd `com.shubham.mac-narration`, logging to `~/Library/Logs/mac-narration.log`. Rerun it after changing `narrate.py` or `mac_worker.py`.
- The Mac gets no `.env` or tokens, never uploads and never touches gates.

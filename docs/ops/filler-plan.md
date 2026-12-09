# Always-on filler: Shorts/Reels samples on the server and the GCP VM

> **Superseded (10 Dec 2026, 02:50):** the filler is built and running. Current design and settings: docs/ops/README.md, section "Filler"; code: tools/filler.py. The skills research below is still useful (beats.py check for the sample-Short prompt; hookscore.py only to reject weak hooks).

Status: in progress, 10 Dec 2026. Owner decision (Shubham): use the compute of both the render server and the GCP VM
all the time; when no real work is queued, work on samples of Shorts and Reels.

## Decisions
- **What fills idle time, in order:** (1) real candidate Shorts/Reels written by Claude from the trend radar and from
  long videos already rendered, rendered and shown on the dashboard for approval; (2) vertical (9:16) versions of
  library styles; (3) 16:9 previews of the remaining library styles (pure rendering, no Claude).
- **Budget:** GCP VM runs 24/7 while the trial credit lasts (~$110/month Spot; the ₹9,000/month budget alert will
  fire). Claude writing is capped: **6 sample Shorts a day per live channel**, vertical styles **2 a day** in total.
- Vertical is a different layout, not a crop (Lemo-Opuscar STYLE.md). No library style ships a vertical demo, so
  vertical versions are Claude-authored, using the library's own-style mechanism: `~/lemo-my-styles/<slug>-vertical/`
  with `style.json` `size: "1080x1920"` (see /root/lemo-opuscar/MY-STYLES.md).
- Samples are never approved, scheduled or posted automatically. Approval stays on the dashboard.

## Done (10 Dec)
- `pipeline/renderq.py`: level 4 = "filler" (`LEVELS`). `local_window_ok()` reads `logs/queue/local-window.json`
  (`{"ok_until": "YYYY-MM-DD HH:MM:SS"}`); the local worker starts level-4 jobs only inside that window, and takes a
  level ≥ 3 remote-safe job only inside the window and after the VM left it waiting 5 min (`LOCAL_FILLER_WAIT_MIN`).
  Level ≤ 2 remote-safe jobs keep the 20-min fallback. Nothing writes the window file yet, so the window is closed.

## To do
1. **`tools/style_samples.py`**: catalog every library style with a `demo/build.sh` (curated `STYLES` first, then the
   rest of `/root/lemo-opuscar/styles/*`, name from the STYLE.md title, fit "library"); `build()` accepts any of them;
   add `next [n]`, which queues the next n unbuilt, non-blocked, non-rejected styles at level 4 with the same env as
   `queue()` (`WORKERS=6`, `ASR_WARN_ONLY=1`, `LEMO_ANGLE=swiftshader`).
2. **`tools/filler.py tick`** (new), registered in `ops.yaml` `network:` as
   `filler: {every: 5m, cmd: "python tools/filler.py tick"}`:
   - Window: next heavy task from `tools/ops.py` (`planned()` over the next 24 h, tasks with `heavy: true`); write
     `ok_until` = that time minus 60 min (past if it is under 60 min away).
   - Sample Shorts: per live channel (registry status `live`), if today's `job:short-sample` jobs < 6, none active for
     that channel, and the last one was over 3 h ago: submit a `claude -p` job (level 4, channel slug, `meta.via =
     "filler"` so the notifier doesn't report it) with `docs/ops/short-sample-prompt.md` filled for the channel.
   - Vertical styles: if today's `job:vertical-style` jobs < 2 and none active: submit one with
     `docs/ops/vertical-style-prompt.md` for the next style not yet in `~/lemo-my-styles/*-vertical`.
   - VM filler: if no remote-safe job is queued or running, `style_samples.py next 1`.
   - `filler.py status`: caps used today, window, what each machine is doing.
3. **`docs/ops/short-sample-prompt.md`** (new): one Short per run, alternating lanes (radar / cut from the newest long
   video with a final render). Reuse the Shorts rules from `docs/ops/shorts-batch-prompt.md` (hook in 2 s, midpoint
   re-hook, loop ending, 120–140 words, picture change every 3–5 s, truth first). Manifest entry with
   `"sample": true`, no `schedule_ist`, `approved: false`. Queue every render that is a single builder command
   (`channels/fallen-crowns/shorts.py`, `channels/mark2market/dossier/shorts.py`, FC `build.py`) with
   `python -m pipeline.renderq submit --kind render:short-sample --level 3 ... -- <command>`; `run.py go` stays inline.
   Checks before queuing (from the skills research below): `beats.py` clean; `hookscore.py` only as a floor (reject
   greetings/preambles under ~40), never to rank hooks. Skip every interactive step of those skills.
4. **`docs/ops/vertical-style-prompt.md`** (new): follow MY-STYLES.md to make `<slug>-vertical` (STYLE.md vertical
   notes, size 1080x1920), demo project under `channels/_samples/vertical/<slug>/`, queue its render as
   `--kind style-vertical --video vertical-<slug> --level 4`.
5. **`tools/renderq_remote.py`**: `job_dirs()` for `style-vertical` → `channels/_samples/vertical/<slug>`; make sure
   `~/lemo-my-styles` reaches the VM if the demo reads it (rsync it like the library).
6. **Notifier** (`tools/telegram_bot.py`): skip Shorts with `"sample": true` in the Shorts batch line (samples would
   otherwise ping up to 12 times a day); the dashboard Shorts tab shows them.
7. **Wording**: `docs/ops/shorts-batch-prompt.md` still says Shubham approves in Telegram; change to the dashboard.
8. **Voice profiles** for the ig-reel tools: write `~/.claude/instagram/voice.md` (or a per-channel copy the prompt
   points to) from each channel's narration rules, so the tool never asks for "three of your reels".
9. Restart `render-worker`, `render-worker-gcp@lf-render-1`, `dashboard-api`; update `docs/ops/README.md` (levels,
   filler task) and `docs/ops/gcp-burst-workers.md`.

## Verification
- `filler.py tick --dry-run` lists what it would queue; `local-window.json` closes 60 min before M2M daily (21:07),
  FC daily (01:07) and shorts-batch (19:30).
- Over a day: caps hold (≤ 6 sample Shorts per channel, ≤ 2 vertical styles); VM never idle while credit lasts;
  nightly runs start on time (no filler job running on the server at their slot).
- Sample Shorts appear on the dashboard Shorts tab, unscheduled, unapproved; no Telegram pings for them.

## Skills research (installed skills, for Reels/Shorts)
- **ig-reel** (`/root/.claude/plugins/cache/instagram-agent-skill/instagram-agent/1.0.0/skills/ig-reel/`): offline
  `beats.py script.txt --target N` (flags hook > 3 s, beat > 4 s, empty beats, no loop) fits our rules: use as a gate.
  `hookscore.py` is a weak ranker (AUC 0.56 within a creator): in a trial it scored "In 1866, Prussia and Austria
  went to war." 50.6 above the stakes hook "One rifle. One afternoon. And four hundred years of Habsburg power,
  gone." 45.6. Floor filter only. Needs `~/.claude/instagram/voice.md`, else it asks for three reels.
- **yt-shorts**: cut-picking rules (complete opening thought, a turn, ends on a line) plus new first line, separate
  on-screen text, loop point, vertical-crop note. Mostly already in shorts-batch-prompt.md; ends interactive.
- **shot-director**: text-only shot planning; cheap; helps the 3–5 s visual-change rule.
- **ig-repurpose**: extract claims/numbers/stories/mechanisms from a long video into a week of posts; fits the cut
  lane but drafts one at a time with the user.
- **still-to-film**: depth-parallax camera moves on stills (needs HyperFrames, OpenCV, optional Blender; not checked
  on server/VM); candidate fix for static-map radar Shorts. Trial separately.
- **earshot**: local SFX and loudness/sync QA; its AI listening uploads audio to Google (needs GEMINI_API_KEY and
  Shubham's consent).
- Not for filler: **yt-retention** (needs a Studio CSV), **ig-viral / yt-viral** (manual reading by design, overlap
  `tools/research/radar.py`).

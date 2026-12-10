# Project: long-form YouTube pipeline

Python pipeline that produces 35–40 minute documentary videos. Entry point `run.py`; stages in `pipeline/stages/`; shared helpers in `pipeline/core.py`; all LLM prompts in `prompts/*.md` (placeholders `{name}` filled from config.yaml + stage vars).

Layout: one folder per channel under `channels/<slug>/` (channel.yaml, brand/, scripts/, videos/, renderer). Shared code and assets stay at the root (pipeline/, prompts/, assets/, config.yaml, docs/, tools/, reports/).
- `channels/mark2market/`: LIVE. `videos/<id>/` (the run.py pipeline writes here, `core.CHANNEL_DIR`), `scripts/`, `iso/` (Isometric Infographic renderer, from ai-startups on; `docs/mark2market-production-standard.md`), `dossier/` (old Halftone Dossier, older videos only), `brand/`, `topics.txt`.
- `channels/fallen-crowns/`: LIVE since 9 Dec 2026 (Shubham lifted the launch gate). Own renderer in `style/`, `build.py`, `videos/<id>/`.
- `channels/_upcoming/<slug>/`: channels behind the launch gate (brand art + channel.yaml stub).
- Channel registry + scheduler: every channel.yaml has an `ops:` block (code, status live/gated/upcoming/paused, social ids, tasks), loaded by `pipeline/channels.py`. One cron line runs `tools/ops.py tick`; never add per-channel cron lines. Heavy work (renders, nightly runs, Shorts batches) goes through the render queue (`pipeline/renderq.py`, `render-worker` service); never take `/tmp/longform-daily.lock` by hand. Pure renders (`render:*` kinds, dashboard Full render / Re-render builds) run on the GCP Spot worker (`render-worker-gcp@lf-render-1`, docs/ops/gcp-burst-workers.md) when it is up; queue a render from a session with `python -m pipeline.renderq submit ... -- <command>` instead of running it inline. Idle time on both machines is filled by `tools/filler.py` (sample Shorts/Reels, vertical style versions, style previews; level 4, docs/ops/README.md "Filler"). gates, social publisher, schedule and the Telegram bot read the registry. See docs/ops/README.md.

Conventions:
- Each stage is a function `stage(v: Video)` that reads earlier files in `channels/mark2market/videos/<id>/` and writes its own. Stages must stay idempotent and resumable: skip work whose output file exists.
- Register new stages in `pipeline/core.STAGES` and `run.FUNCS`.
- No Anthropic API key by design (decided 8 Dec 2026): Claude Code writes the LLM outputs (scripts, `scenes/chNN.json`, `package.json`); `core.llm()` raises a clear error when the key is missing.
- Rendering uses ffmpeg with `h264_videotoolbox` on the Mac and `libx264` on the Linux render server (`VENC`, auto-switched in core.py). Per-scene clips share encoder settings so chapters concat with `-c copy`.
- Production runs on the render server (`ssh e2e_vid_gen`, repo at /root/longform): see docs/server.md.
- Never upload without `state.approved == True`.
- Finished videos live on Google Drive, not the server: `tools/archive.py` (rclone remote `gdrive:`, folder `longform/<channel>/videos/<id>/`). A folder with `ARCHIVED.json` has had media deleted locally (intermediates after the final gate, finals 1 day after upload). Fetch is now automatic: `archive.ensure_local(channel, id, [rel...])` is wired into the Shorts/distribution/carousel/publish/render tools, `build.py`, `iso/build.sh` and the GCP push; manual `python tools/archive.py fetch <channel> <id> [subpath]` still works. The dashboard plays archived media from the read-only rclone mount `/mnt/gdrive` (`/archive/*` in Caddy).
- Long videos (both channels) pass 4 gates: topic, script, draft, final (`pipeline/gates.py`, enforced in run.py, iso/build.sh, dossier/build.sh, fallen-crowns/build.py). Shubham approves on the dashboard; Telegram only notifies (since 10 Dec 2026: no commands or buttons, `tools/telegram_bot.py` is a notifier). Dashboard-started work lives in `tools/actions.py`. Never approve a gate yourself.
- Images: generate with Antigravity, `tools/agy_image.py` (Shubham, 10 Dec 2026: cheap, use it in every pipeline: long videos, Shorts, Reels, posts, style samples). Prefer it over paid connectors (Higgsfield, OpenArt, Kling) and over the Codex image path. Never run `agy` with --dangerously-skip-permissions.
- Channel adapter (11 Dec 2026): everything that differs per channel in production lives in `channels/<slug>/recipe.py` (contract `pipeline/recipe.py`): gate storage, gate artifacts, the script/draft/full-render/re-render steps. Never branch on a channel code or slug in shared code (`pipeline/gates.py`, `tools/actions.py`, dashboard); add a method to the recipe instead. YouTube channel id and token file come from channel.yaml.
- History (11 Dec 2026): `logs/events.jsonl` via `pipeline/events.py` is the one record of what happened (queue jobs on every worker, scheduler tasks, gates, dashboard actions, uploads). Code that changes state calls `events.emit(...)`. Read it with `python tools/ops.py events [N] [--failed]` or the dashboard's "What happened" card.
- Secrets live in `.env`; never print or commit them.
- Test changes on a short run first: set `video.target_minutes: 3` and `video.chapters: 2` in config.yaml.

Operations (owner: Shubham Dhabu):
- Read docs/multi-channel-sop.md first: channel roster, launch gate, cadence, policy guardrails. Week plan: docs/week-plan.md. Topic log: docs/topic-log.md. Daily routine: docs/daily-run-prompt.md.
- Scripts live in channels/<slug>/scripts/; daily reports go to reports/YYYY-MM-DD.md.
- Never upload or post anything Shubham hasn't approved.

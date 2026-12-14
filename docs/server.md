# Render server (moved from the Mac, 8 Dec 2026)

`ssh e2e_vid_gen` (root@216.48.183.238). Ubuntu 24.04, 4 vCPU, 7 GB RAM + 8 GB swap, 94 GB disk, no GPU. TZ Asia/Kolkata.

## Layout
| What | Where |
|---|---|
| This repo (code, channels/mark2market/videos/, channels/, assets/, .env) | `/root/longform` (venv: `.venv`) |
| Lemo-Opuscar render library (Dossier + Fallen Crowns) | `/root/lemo-opuscar` (git checkout 439b98a, Playwright Chromium installed) |
| Postiz stack (compose + secrets `.env`) | `/root/postiz` (source: `tools/postiz-e2e/`) |
| Render queue | systemd `render-worker` (`tools/renderq_worker.py`): runs queued heavy jobs one at a time (docs/ops/README.md, Render queue). `systemctl status render-worker`; log `logs/queue/worker.log` |
| Ops dashboard | https://dash.216-48-183-238.sslip.io (user `shubham`, password `DASH_PASSWORD` in `/root/longform/.env`). Static page built every 15 min by `tools/dashboard/build.py` (ops task `_network/dashboard`) into `logs/dashboard/site/`, served read-only by the Postiz Caddy (`dash.{$DOMAIN}` block in `/root/postiz/Caddyfile`, bcrypt `DASH_HASH` in `/root/postiz/.env`). New password: put it in DASH_PASSWORD, `docker exec caddy caddy hash-password --plaintext <pw>`, store as `DASH_HASH='<hash>'` (single quotes), `cd /root/postiz && docker compose up -d caddy`. Telegram `/dash` gives the link. **Actions**: the page previews and approves gates, Shorts and IG/FB posts (same records as the Telegram buttons, `via: dashboard`, echoed to Telegram, logged in `logs/dashboard/actions.log`). Caddy sends `/api/*` to `tools/dashboard/server.py` (systemd `dashboard-api`, listens only on 172.18.0.1:8095, unit in tools/server/dashboard-api.service) and serves `/media/*.mp4|jpg|png` read-only from `channels/` (mounted at /srv/channels) |
| Scheduler | one cron line runs `tools/ops.py tick` every 5 min; it starts each channel's tasks from `channels/<slug>/channel.yaml` (`ops.tasks`) and the network tasks in `ops.yaml` (docs/ops/README.md). Today: Mark2Market daily 21:07, Fallen Crowns daily 01:07 (production only, no uploads), IG/FB queues every 15 min, comment drafts 18:00, Sunday analytics + disk report, 08:30 digest. Heavy runs share `/tmp/longform-daily.lock`. Logs in `logs/ops/<slug>/<task>-YYYY-MM-DD.log`; `tools/ops.py list` shows last/next runs |
| One-time setup log | `/root/setup_env.log` |

Installed: ffmpeg 6.1 (libx264), Python 3.12, Node 24, Docker 29, `agy` (Antigravity CLI), `postiz` CLI, `claude`.

## Differences from the Mac
- No `h264_videotoolbox`. `VENC=libx264` is set in `/root/.bashrc` and by `tools/ops.py` for every task. `pipeline/core.py` also switches to libx264 automatically off macOS (preset `render.x264_preset`, default `fast`). `channels/mark2market/dossier/build.sh` and `channels/fallen-crowns/*.py` read `VENC`.
- CPU encoding is slower than videotoolbox. Use `WORKERS=3` for Lemo-Opuscar renders on 4 vCPU and 7 GB RAM.
- There is no Chrome profile on the server. Browser uploads (the Chrome flow with its 10 MB limit) stay on the Mac. Server publishing goes through Postiz or the YouTube API.

## Sign-ins only the owner can do (once, in tmux)
1. `claude`: log in. Done 8 Dec.
2. `agy`: Google sign-in on the upgraded plan, needed for image plates. Done 8 Dec.
3. Postiz (account created and registration closed 8 Dec): open https://216-48-183-238.sslip.io and create the account. Registration stays OPEN until then, so do this first.
   Then set `DISABLE_REGISTRATION=true` in `/root/postiz/.env` and run `cd /root/postiz && docker compose up -d`.
   YouTube OAuth client loaded 8 Dec from `/root/longform/marktomarket-auth.json` (web client, redirect `https://216-48-183-238.sslip.io/integrations/social/youtube`). Instagram keys still needed.
   Connect YouTube and Instagram in the UI (OAuth app keys go in `/root/postiz/.env`; see `tools/postiz-oracle/README.md` "Still needed" 3–4, with callback URLs on this domain).
   Then run `postiz` CLI setup with the API key from Postiz settings.
4. YouTube API upload (`pipeline/stages/publish.py`): DONE 8 Dec. `client_secret.json` (Desktop client, project postiz-517113) and `token.json`
   (Mark2Market: UCcdaPxu9lfFrutzI-yJW7eg since 9 Dec; token.json re-signed 9 Dec as dhabu.shubham@ → Mark2Market brand, after the app went to Production, so it no longer expires weekly) are in `/root/longform`, mode 600, gitignored.
   The app went to Production on 9 Dec and both tokens were re-signed after that, so they no longer expire (Shubham confirmed 9 Dec). Sign in again only if a token is revoked or a scope is added:
   delete `token.json`, run the uploader's `_youtube()` on the server (it listens on port 8765, `YT_OAUTH_PORT`, and prints a Google link),
   forward the port from the Mac with `ssh -N -L 8765:localhost:8765 e2e_vid_gen`, open the link on the Mac and approve with the
   Mark2Market account (it must be a test user on the consent screen). API uploads do go public: the Fallen Crowns Short "Ugarit's last letter" (8l0BFrpw8b4) went public by API on 11 Dec 2026, and scheduled Shorts use publishAt (tools/release.py). The API audit (submitted 9 Dec, reply expected about 6 Jan) is about quota, not visibility; if YouTube ever locks an upload private, the uploader log shows it and `tools/release.py check` flags it.
   Per channel: `_youtube(channel)` reads `token.json` (Mark2Market) or `token-<slug>.json` and refuses (and deletes) a token whose
   channel ID is not the one in `YT_CHANNEL_IDS`. Fallen Crowns: `token-fallen-crowns.json` (9 Dec), signed in as dhabu.shubham@gmail.com
   → brand account "Fallen Crowns" (UCIzVSu6xupXTanDQgyT9AFw). To re-sign: `YT_OAUTH_PORT=8768 python -c 'from pipeline.stages.publish import _youtube; _youtube("fallen-crowns")'`,
   forward that port, pick dhabu.shubham@ then the Fallen Crowns brand account. Test users on the consent screen: marktomarketyt@, fallencrowns99@, dhabu.shubham@.
   token-fallen-crowns.json re-signed 9 Dec 13:36 IST (Production app: no weekly expiry), dhabu.shubham@ → Fallen Crowns brand account.
   Mark2Market phone-verified 9 Dec: longUploadsStatus "allowed" (checked from the server). YouTube allows 2 verifications per phone number per year: Mark2Market + Fallen Crowns use Shubham's number; new channels need other numbers.
   Fallen Crowns phone-verified 9 Dec (youtube.com/verify shows "already verified" on the Fallen Crowns channel); API check 9 Dec: longUploadsStatus "allowed".

## Operate
```
ssh e2e_vid_gen
tmux new -As main
cd /root/longform && source .venv/bin/activate
python run.py status
cd /root/postiz && docker compose ps            # Postiz health
python tools/ops.py list                        # schedule: every task, last run, next run
```
Mac and server copies are separate. The server is now the source of truth. Sync back with `rsync -az e2e_vid_gen:/root/longform/ ./` (exclude `.venv`).

## Social publisher (Mark2Market Instagram + Facebook)
Cron (added 8 Dec): `*/15 * * * * cd /root/longform && /usr/bin/python3 tools/social/publish.py run >> logs/social.log 2>&1`.
Fallen Crowns queue (added 8 Dec): `*/15 * * * * cd /root/longform && /usr/bin/python3 tools/social/publish.py run --channel fallen-crowns >> logs/social-fallen-crowns.log 2>&1`. Queue `channels/fallen-crowns/social/queue.json`; needs `FC_META_TOKEN`, `FC_IG_ID`, `FC_PAGE_ID` in `.env` (until then it only logs).
- Queue: `channels/mark2market/social/queue.json`. Commands: `list`, `dry-run <id> [--upload]`, `approve <id>`, `run`.
- Publishes only posts with `approved: true` whose `publish_at` has passed. A post more than 12 h late is held and reported on Telegram, not published.
- Uses `META_SYSTEM_TOKEN` (system user "pipeline", never expires). Page id 1426808203856624, IG account id 17841480337401136.
- Videos go up by resumable upload to rupload.facebook.com, so no public URL is needed. The first IG upload POST on a new container often returns 400 ProcessingFailedError; the script retries.

## Telegram notifier (8 Dec 2026; notifications only since 10 Dec 2026)
Shubham decides everything on the dashboard. Telegram only tells him something is waiting.
- Process: `tools/telegram_bot.py`, systemd unit `m2m-telegram-bot` (file: tools/server/m2m-telegram-bot.service). Log: `logs/telegram-bot.log`. State (what was announced): `logs/telegram_bot_state.json`.
- What it does, every minute: opens gates whose file is ready (`gates.refresh`/`set_pending`: pipeline logic, keep the service running) and sends one text line + dashboard link per newly opened gate; one line per batch of new Shorts; one line when a dashboard job ends. No buttons, no commands, no media. Anything sent to the bot gets one reply pointing to the dashboard.
- Other notifications (morning digest, comments/analytics summaries, late posts) go through `ops.notify()` in tools/ops.py.
- Local Bot API server: Docker container `tg-bot-api` on 127.0.0.1:8081 (`tools/server/tg-bot-api.sh`). No longer needed for big files (no media is sent), kept because the bot is logged out of the cloud API.
- `.env`: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_API_BASE=http://127.0.0.1:8081`.
- Old version with commands and buttons: `/root/telegram_bot.py.bak-1210`.

### Gates and build control (dashboard)
Every long video on both channels stops at 4 gates (`pipeline/gates.py`): **topic → script → draft → final**.

| Gate | Mark2Market | Fallen Crowns | What approval unlocks |
|---|---|---|---|
| topic | `topic-proposals.json`, pick one option | same | writing the script |
| script | imported script + [VERIFY] lines | `narration.txt` + `factcheck.md` | TTS |
| draft | `final.mp4` from `run.py`'s render stage | `build.py --draft` output | full iso build / full render |
| final | `final_iso.mp4` + package + thumbnail | full `final.mp4` + `upload.md` | M2M: `state.approved = True`. FC: review recorded only, upload.md stays unticked |

- **Where gates are stored:** M2M in `state.json["gates"]`, FC in `videos/<id>/gates.json`. `python -m pipeline.gates status` lists them.
- **Enforced in code:** `run.py go`/`stage` stop at a closed gate; `iso/build.sh` and `dossier/build.sh` exit 3 without an approved draft; `fallen-crowns/build.py` exits 3 before TTS (needs script) and before a full render (needs draft).
- **Exempt:** test ids (`test-*`, `pilot-*`, `*-test`), radar Shorts and `NO_GATE=1`.
- **Dashboard actions** (`tools/dashboard/server.py` → `tools/actions.py` → `tools/jobs.py` → render queue):
  - Gate: Approve (optional "Start the next step now": script job, draft, or full render), Request changes (note to `review-notes.md`, optional "Start a fix job now"; on the topic gate it queues 3 new ideas), Pick topic, Reject.
  - Video (Channels page): Move forward, Fix now, Full render (draft approved), Re-render (M2M: chapters; FC: changed chunks), Add note, Pause/Resume, Reject.
  - Channel: New video (optional topic idea; Claude proposes 3 topics).
  - Queue page: cancel, move to front, hold/release, retry, logs. Shorts and IG/FB posts: approve, request changes, reject.
- **Schedule:** `tools/schedule.py` (CLI) and the dashboard Overview.
- **Jobs:** LLM work runs `claude -p` with `docs/job-task-prompt.md` plus the task. Full render and Re-render are pure builds (`remote_ok`), so they run on the GCP worker when it is up (docs/ops/gcp-burst-workers.md). Nothing a job runs uploads or posts.
- **Shorts:** Approve sets `"approved": true` in shorts/shorts.json.

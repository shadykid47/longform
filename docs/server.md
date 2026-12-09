# Render server (moved from the Mac, 8 Dec 2026)

`ssh e2e_vid_gen` (root@216.48.183.238). Ubuntu 24.04, 4 vCPU, 7 GB RAM + 8 GB swap, 94 GB disk, no GPU. TZ Asia/Kolkata.

## Layout
| What | Where |
|---|---|
| This repo (code, channels/mark2market/videos/, channels/, assets/, .env) | `/root/longform` (venv: `.venv`) |
| Lemo-Opuscar render library (Dossier + Fallen Crowns) | `/root/lemo-opuscar` (git checkout 439b98a, Playwright Chromium installed) |
| Postiz stack (compose + secrets `.env`) | `/root/postiz` (source: `tools/postiz-e2e/`) |
| Daily routine | cron 21:07 IST runs `tools/server/daily.sh`, which runs `claude -p docs/daily-run-prompt.md`; log in `logs/daily-YYYY-MM-DD.log` |
| Fallen Crowns routine | cron 01:07 IST runs `tools/server/daily-fallen-crowns.sh`, which runs `claude -p docs/daily-run-prompt-fallen-crowns.md` (production only, no uploads; shares the Mark2Market lock); log in `logs/daily-fallen-crowns-YYYY-MM-DD.log` |
| One-time setup log | `/root/setup_env.log` |

Installed: ffmpeg 6.1 (libx264), Python 3.12, Node 24, Docker 29, `agy` (Antigravity CLI), `postiz` CLI, `claude`.

## Differences from the Mac
- No `h264_videotoolbox`. `VENC=libx264` is set in `/root/.bashrc` and in `daily.sh`. `pipeline/core.py` also switches to libx264 automatically off macOS (preset `render.x264_preset`, default `fast`). `channels/mark2market/dossier/build.sh` and `channels/fallen-crowns/*.py` read `VENC`.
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
   The app went to Production on 9 Dec, so new tokens no longer expire weekly; the current tokens were issued in Testing and still expire ~15-16 Dec: re-sign each once. To sign in again:
   delete `token.json`, run the uploader's `_youtube()` on the server (it listens on port 8765, `YT_OAUTH_PORT`, and prints a Google link),
   forward the port from the Mac with `ssh -N -L 8765:localhost:8765 e2e_vid_gen`, open the link on the Mac and approve with the
   Mark2Market account (it must be a test user on the consent screen). Until the API audit passes, API uploads are private only.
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
crontab -l                                      # schedule
```
Mac and server copies are separate. The server is now the source of truth. Sync back with `rsync -az e2e_vid_gen:/root/longform/ ./` (exclude `.venv`).

## Social publisher (Mark2Market Instagram + Facebook)
Cron (added 8 Dec): `*/15 * * * * cd /root/longform && /usr/bin/python3 tools/social/publish.py run >> logs/social.log 2>&1`.
Fallen Crowns queue (added 8 Dec): `*/15 * * * * cd /root/longform && /usr/bin/python3 tools/social/publish.py run --channel fallen-crowns >> logs/social-fallen-crowns.log 2>&1`. Queue `channels/fallen-crowns/social/queue.json`; needs `FC_META_TOKEN`, `FC_IG_ID`, `FC_PAGE_ID` in `.env` (until then it only logs).
- Queue: `channels/mark2market/social/queue.json`. Commands: `list`, `dry-run <id> [--upload]`, `approve <id>`, `run`.
- Publishes only posts with `approved: true` whose `publish_at` has passed. A post more than 12 h late is held and reported on Telegram, not published.
- Uses `META_SYSTEM_TOKEN` (system user "pipeline", never expires). Page id 1426808203856624, IG account id 17841480337401136.
- Videos go up by resumable upload to rupload.facebook.com, so no public URL is needed. The first IG upload POST on a new container often returns 400 ProcessingFailedError; the script retries.

## Telegram review bot (added 8 Dec 2026)
Shubham sees and approves videos and Shorts in Telegram.
- Bot: `tools/telegram_bot.py`, systemd unit `m2m-telegram-bot` (file: tools/server/m2m-telegram-bot.service). Log: `logs/telegram-bot.log`. Bot state: `logs/telegram_bot_state.json`.
- Local Bot API server (2 GB file limit; the cloud API caps bot uploads at 50 MB): Docker container `tg-bot-api` on 127.0.0.1:8081, started by `tools/server/tg-bot-api.sh`.
- `.env`: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_API_BASE=http://127.0.0.1:8081`.
- Moving the bot to the local server: call `https://api.telegram.org/bot<token>/logOut` once, then run tg-bot-api.sh and set TELEGRAM_API_BASE. After logOut the bot can't return to the cloud API for 10 minutes.
- Only TELEGRAM_CHAT_ID is obeyed.

### Build control from Telegram (added 8 Dec 2026)
Every long video on both channels stops at 4 gates (`pipeline/gates.py`): **topic → script → draft → final**. The bot sends each gate once its file exists:

| Gate | Mark2Market | Fallen Crowns | What approval unlocks |
|---|---|---|---|
| topic | `topic-proposals.json`, one button per option | same | writing the script |
| script | imported script + [VERIFY] lines | `narration.txt` + `factcheck.md` | TTS |
| draft | `final.mp4` from `run.py`'s render stage | `build.py --draft` output | full Dossier build / full render |
| final | `final_dossier.mp4` + package + thumbnail | full `final.mp4` + `upload.md` | M2M: `state.approved = True`. FC: review recorded only, upload.md stays unticked |

- **Where gates are stored:** M2M in `state.json["gates"]`, FC in `videos/<id>/gates.json`. `python -m pipeline.gates status` lists them.
- **Enforced in code:**
  - `run.py go`/`stage` stop at a closed gate.
  - `dossier/build.sh` exits 3 without an approved draft.
  - `fallen-crowns/build.py` exits 3 before TTS (needs script) and before a full render (needs draft).
- **Exempt:** test ids (`test-*`, `pilot-*`, `*-test`) and `NO_GATE=1`.
- **Buttons:**
  - Approve (confirm tap).
  - Request changes: the next message is appended to `review-notes.md` tagged with the gate, then a **Fix now** button appears.
  - After an approval, **Next step now** starts the next stage right away. Without it, the nightly run picks the video up.
- **Commands:**
  - `/new m2m|fc [topic]`, `/go <id>`, `/draft <id>`, `/final <id>` (asks first)
  - `/rerender <id> ch05 [ch07]`, `/fix <id>`
  - `/pause <id>`, `/resume <id>`
  - `/jobs`, `/log <job>`, `/stop <job>`
  - `/status`, `/schedule [window]`, `/resend <id>`, `/help`
- **`/schedule [window]`** (`tools/schedule.py`, also a CLI): long-video releases, planned Short slots and reminders from `channels/<slug>/calendar.json`, Shorts times from `shorts.json`, IG/FB posts from `social/queue.json` (each with its approval state), and the daily cron runs.
  - Window: `today`, `tomorrow`, `week` (the default, 7 days), `next-week`, `month`, `3d`, `12h`, `2w`, or `YYYY-MM-DD [YYYY-MM-DD]`.
- **Jobs** (`tools/jobs.py`):
  - Each job runs `tools/server/job.sh` detached, under the shared `/tmp/longform-daily.lock`, so it queues behind the nightly runs. The Mark2Market nightly run now waits up to 2 h for a job.
  - LLM work runs `claude -p` with `docs/telegram-task-prompt.md` plus the task.
  - Registry: `logs/jobs.json`. Output: `logs/jobs/<id>.log`. The bot posts the end of the log when a job finishes.
  - Nothing a job runs uploads or posts.
- **Shorts:** Approve Short sets `"approved": true` in shorts/shorts.json, as before.

# Handoff: work continues on the render server (8 Dec 2026)

Read first: CLAUDE.md, docs/server.md (server layout, sign-ins, how to operate), docs/multi-channel-sop.md, docs/week-plan.md.
Repo on the server: `/root/longform`. Run `source .venv/bin/activate`. `VENC=libx264` is already set.

## What moved from the Mac
- The whole repo except render intermediates and test renders. Those stay on the Mac and can be regenerated:
  `videos/nvidia-doc/render/`, `videos/nvidia-doc/dossier/` chapter clips, `videos/test-audio-mix/render/`, `samples/`,
  mongol-test `picture.mp4`/`final.mp4`, nvidia-doc `final_dossier.mp4` (2.8 GB) and `final.mp4` (0.4 GB) (owner chose not to copy them: rebuild with `sh channels/mark2market/dossier/build.sh nvidia-doc` if needed), `exports/*.mp4`, and `channels/fallen-crowns/style/plates/_tests/*.mp4`.
  Copy any of them later by rsyncing that one file into its new place under `channels/` (the sync scripts refuse to run while the Mac copy has the old layout).
- `.env` (API keys) is at `/root/longform/.env`, mode 600.
- Lemo-Opuscar library: `/root/lemo-opuscar`.
- Claude setup: project skills come with the repo (`.claude/skills`: style, Blender, lemo-opuscar, openfilm, earshot). User skills (higgsfield-*, agent-reach, brand-studio) were copied to `/root/.claude/skills`. Plugins caveman, instagram-agent, postiz and nateherk-design were installed from their marketplaces. claude.ai connectors (Higgsfield, Kling, OpenArt, Docs) follow the account login. Not available on the server: the Mac-only MCPs (Blender, computer-use, Chrome).

## Layout change (8 Dec, on the server)
Every channel now lives under `channels/<slug>/`. Mark2Market moved out of the repo root: `videos/`, `scripts/`, `dossier/`, `topics.txt` and its brand art are now in `channels/mark2market/`. Brand art for gated channels is in `channels/_upcoming/<slug>/brand/`; Fallen Crowns' rendered art is in `channels/fallen-crowns/brand/out/`. `exports/` is gone. The Mac copy still has the old layout: do not run the Mac sync scripts again (they would recreate the old root folders). Pre-merge copies of the old root folders: `/root/premerge-backup-2026-12-08/`.

## Code changes made for Linux
- `pipeline/core.py`: on Linux the encoder switches from videotoolbox to libx264 (or whatever `VENC` says); `render.x264_preset` sets the preset (default fast).
- `channels/mark2market/dossier/build.sh` and `channels/fallen-crowns/{build,shorts,sample/build}.py`: the encoder comes from `VENC`.
- `channels/fallen-crowns/build.py`: Kokoro TTS uses `mps` only when it is available, otherwise `cpu`.
- New: `tools/server/daily.sh` (cron 21:07 IST), `tools/server/sync_to_server.sh`, `tools/postiz-e2e/` (Postiz compose for this server), docs/server.md.

## Channels and content (as of 8 Dec)
- **Mark2Market** (LIVE): first upload planned Thu 10 Dec.
  - `channels/mark2market/videos/nvidia-doc`: "Jensen Huang: The 12 Days That Nearly Broke NVIDIA". Rendered on the Mac: `final_dossier.mp4` (Dossier cut) and `final.mp4`. Neither was copied; rebuild here with `sh channels/mark2market/dossier/build.sh nvidia-doc` if needed. `next=upload`, `approved=False`. Fact-check: reports/nvidia-factcheck.md. Export cuts (teaser, Short, verticals; `exports/*.mp4`) stayed on the Mac.
  - `channels/mark2market/videos/ai-startups`: "Why every AI startup is losing money". `next=scenes`. Script: channels/mark2market/scripts/ai-startups-losing-money.md. Target Thu 17 Dec.
- **Fallen Crowns** (accounts created 8 Dec; production waits for the launch gate): `channels/fallen-crowns/`.
  - `channels/mark2market/videos/mongol-empire`: "The Mongol Empire". Narration done (41:17), 473 scenes. 3 of 20 plates made; the render never finished. **Read `channels/fallen-crowns/videos/mongol-empire/STATUS.md`** for the exact resume steps. Plates need `agy` signed in. Render with `WORKERS=3` here.
- Other channels (Inner Lens, Map Logic, Slow Cosmos, Paper Trail Files, Dhanda Decoded, Built Inside): accounts only, behind the launch gate (see SOP).

## Not done / owner actions
1. Done 8 Dec: `claude` and `agy` signed in; Postiz account created and registration closed.
2. YouTube: the Postiz OAuth client is loaded (`marktomarket-auth.json`); connect the channel in the Postiz UI. The pipeline's own API upload is signed in as Mark2Market since 8 Dec (`client_secret.json` + `token.json`; re-sign-in every ~7 days in Testing mode, see docs/server.md "Sign-ins" 4). Until the API audit passes, API uploads are private only; public uploads go through YouTube Studio in a browser (Mac).
3. Nothing is uploaded or scheduled. Every upload and post still needs Shubham's explicit yes.

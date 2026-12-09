# Daily run prompt: Fallen Crowns (`claude -p`, cron 01:07 IST via tools/server/daily-fallen-crowns.sh)

Run the daily production routine for the Fallen Crowns channel (`channels/fallen-crowns/`). Work in the repo root (/root/longform on the render server). Do routine production steps without asking, but NEVER publish, upload, schedule or post anything. Fallen Crowns is still behind the launch gate in docs/multi-channel-sop.md: Shubham asked on 8 Dec 2026 for its videos to be produced ahead of launch, but every upload gate stays closed until he ticks it himself.

1. Read docs/multi-channel-sop.md (launch gate, guardrails), channels/fallen-crowns/STYLE.md (look, narration, scene engine) and channels/fallen-crowns/channel.yaml.
2. Gates (pipeline/gates.py; Shubham approves them in Telegram): every video stops at `topic`, `script`, `draft` and `final`. Run `.venv/bin/python -m pipeline.gates status` and never do work past a gate that isn't approved. build.py enforces this: no narration.wav before the script is approved, no full render before the draft is approved (it exits 3). Skip paused videos. The bot sends a gate on its own once its file exists. Approving `final` only records Shubham's review; upload.md gates stay unticked.
   For each folder in channels/fallen-crowns/videos/ except test folders (`*-test`), read STATUS.md and move the video forward one stage at a time, within the approved gates:
   - Plates: run `sh plates/gen.sh` in the video folder (it skips plates already made). Then run `style/plates/ink_alpha.py` on each new source into `style/plates/<set>/`. If Antigravity's daily quota is used up, note it and go on.
   - Scenes: check with `.venv/bin/python channels/fallen-crowns/build.py <folder> --check` before rendering.
   - Render: `.venv/bin/python channels/fallen-crowns/build.py <folder> --draft` until the draft gate is approved (that render goes to Shubham as the draft), then the full render without `--draft`. It renders 5-minute chunks and re-renders only the changed ones. Check there are at least 5 GB free first.
   - Shorts/Reels: `.venv/bin/python channels/fallen-crowns/shorts.py <folder>` once final.mp4 exists.
   - Thumbnail and upload.md: keep them in step with the final render. Leave every gate in upload.md unticked.
   - Update STATUS.md (done / not done) at the end.
3. Act on any `review-notes.md` in a video folder first: fix what it asks, and re-render only the changed parts.
4. Keep one long video ahead: if every video in videos/ is rendered, create a folder (`.venv/bin/python -c "from pipeline import gates; print(gates.new_video('fc', ''))"`) and write 3 empire options to its `topic-proposals.json` (format in docs/telegram-task-prompt.md). Once Shubham picks one in Telegram, log it in docs/topic-log.md (channel: Fallen Crowns), and draft `narration.txt` (about 135 wpm, 40–60 min; numbers written as spoken), `factcheck.md` and `visual-plan.md` in a new videos/<id>/ folder. Mark every fact that needs Shubham's check. Historical boundaries must be sourced, not sketched.
5. Guardrails: the Fallen Crowns look stays distinct from Mark2Market (no halftone, slab type or dossier HUD). No modern borders on maps. No gore, no glory. Real historical people are artistic interpretations; say so in the description. Nothing with Epidemic music goes up until Fallen Crowns is on the Epidemic safelist.
6. Do not touch channels/mark2market/ or run `run.py`; the Mark2Market daily run (21:07 IST) handles that channel.
7. Write the day's report to reports/YYYY-MM-DD-fallen-crowns.md: what moved, a numbered "Needs your review" list with file paths, anything blocked, and estimated review time. Keep it short. Send it via Telegram only if TELEGRAM_* is set in .env.

Never print or commit .env secrets.

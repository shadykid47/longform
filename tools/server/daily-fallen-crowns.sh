#!/bin/bash
# Fallen Crowns daily production routine on the e2e render server (cron, 01:07 IST). Runs docs/daily-run-prompt-fallen-crowns.md headless.
# Shares the lock with tools/server/daily.sh (Mark2Market), so the two runs never render at the same time:
# this one waits up to 4 h for the Mark2Market run to finish. Nothing is uploaded: every Fallen Crowns gate stays with Shubham.
set -u
cd /root/longform || exit 1
export PATH="/root/.local/bin:/usr/local/bin:/usr/bin:/bin" VENC=libx264
mkdir -p logs
exec >>"logs/daily-fallen-crowns-$(date +%F).log" 2>&1
echo "=== $(date) fallen-crowns run start"
exec 9>/tmp/longform-daily.lock; flock -w 14400 9 || { echo "Mark2Market run still going after 4 h; skipped"; exit 0; }
claude -p "$(cat docs/daily-run-prompt-fallen-crowns.md)" \
  --permission-mode acceptEdits \
  --allowedTools "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"
echo "=== $(date) fallen-crowns run end ($?)"

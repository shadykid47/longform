#!/bin/bash
# Daily operating routine on the e2e render server (cron, 21:07 IST). Runs docs/daily-run-prompt.md headless.
# Needs `claude` signed in once interactively (run `claude` in tmux). Uploads stay gated by state.approved in code.
set -u
cd /root/longform || exit 1
export PATH="/root/.local/bin:/usr/local/bin:/usr/bin:/bin" VENC=libx264
mkdir -p logs
exec >>"logs/daily-$(date +%F).log" 2>&1
echo "=== $(date) daily run start"
# one run at a time; Telegram jobs (tools/jobs.py) take the same lock, so wait up to 2 h for one to finish
exec 9>/tmp/longform-daily.lock; flock -w 7200 9 || { echo "lock busy for 2 h (previous run or a Telegram job); skipped"; exit 0; }
claude -p "$(cat docs/daily-run-prompt.md)" \
  --permission-mode acceptEdits \
  --allowedTools "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"
echo "=== $(date) daily run end ($?)"

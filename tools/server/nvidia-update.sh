#!/bin/bash
# One-off: NVIDIA doc market-close update (docs/nvidia-update-prompt.md). Scheduled by a transient systemd timer for Thu 10 Dec 03:00 IST.
set -u
cd /root/longform || exit 1
export PATH="/root/.local/bin:/usr/local/bin:/usr/bin:/bin" VENC=libx264
mkdir -p logs
exec >>"logs/nvidia-update-$(date +%F).log" 2>&1
echo "=== $(date) nvidia update start"
exec 9>/tmp/longform-daily.lock; flock -w 7200 9 || { echo "lock busy for 2 h; skipped"; exit 0; }
claude -p "$(cat docs/nvidia-update-prompt.md)" --permission-mode acceptEdits --allowedTools "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"
echo "=== $(date) nvidia update end ($?)"

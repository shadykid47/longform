#!/bin/bash
# One background job started from Telegram (tools/jobs.py). Usage: job.sh <job_id> <command...>
# Takes the same lock as the nightly runs (tools/ops.py heavy tasks), so a job queues behind them and never renders
# at the same time. Output: logs/jobs/<job_id>.log; exit code: logs/jobs/<job_id>.exit (the bot reports it).
set -u
ID=$1; shift
cd /root/longform || exit 1
export HOME=${HOME:-/root} PATH="/root/.local/bin:/usr/local/bin:/usr/bin:/bin" VENC=${VENC:-libx264} WORKERS=${WORKERS:-3}
mkdir -p logs/jobs
exec >>"logs/jobs/$ID.log" 2>&1
echo "=== $(date) queued"
exec 9>/tmp/longform-daily.lock
flock -w 21600 9 || { echo "=== lock still busy after 6 h; gave up"; echo 75 > "logs/jobs/$ID.exit"; exit 75; }
echo "=== $(date) started"
"$@"
rc=$?
echo "=== $(date) finished ($rc)"
echo "$rc" > "logs/jobs/$ID.exit"

#!/bin/bash
# Local Telegram Bot API server (Docker) so the review bot can send files up to 2 GB (cloud cap: 50 MB).
# Needs TELEGRAM_API_ID and TELEGRAM_API_HASH in .env (from https://my.telegram.org > API development tools).
# Listens on 127.0.0.1:8081 only. Videos are mounted read-only at /srv/channels (the server runs as an unprivileged user and cannot enter /root); the bot maps paths.
set -eu
cd /root/longform
get() { grep -E "^$1=" .env | head -1 | cut -d= -f2- | tr -d '"'"'"; }
ID=$(get TELEGRAM_API_ID); HASH=$(get TELEGRAM_API_HASH)
[ -n "$ID" ] && [ -n "$HASH" ] || { echo "set TELEGRAM_API_ID and TELEGRAM_API_HASH in .env first"; exit 1; }
docker rm -f tg-bot-api >/dev/null 2>&1 || true
docker run -d --name tg-bot-api --restart unless-stopped \
  -p 127.0.0.1:8081:8081 \
  -e TELEGRAM_API_ID="$ID" -e TELEGRAM_API_HASH="$HASH" -e TELEGRAM_LOCAL=1 \
  -v /root/longform/channels:/srv/channels:ro \
  -v tg-bot-api-data:/var/lib/telegram-bot-api \
  aiogram/telegram-bot-api:latest >/dev/null
echo "tg-bot-api running on 127.0.0.1:8081"

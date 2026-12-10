#!/bin/sh
# Build the lf-render image on the GCP VM (it has the disk; the render server does not) and push it to GHCR.
# Usage, on the render server:  sh tools/render_image/build.sh <version>      e.g. 2026.12.10
# Needs GHCR_USER and GHCR_TOKEN (classic token with write:packages) in .env to push; without them it builds only.
set -eu
VER=${1:?version}; ROOT=$(cd "$(dirname "$0")/../.." && pwd); cd "$ROOT"
IP=${GCP_IP:-136.80.112.236}; KEY=${GCP_SSH_KEY:-/root/.ssh/gcp_lf}
SSH="ssh -i $KEY -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp -o ServerAliveInterval=30 root@$IP"
RS="rsync -az --partial -e"; E="ssh -i $KEY -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp"
U=$(grep -E '^GHCR_USER=' .env | cut -d= -f2- | tr -d '"' || true); IMG=ghcr.io/${U:-local}/lf-render
B=/root/lf-render-build
$SSH "command -v docker >/dev/null || (apt-get update -qq && apt-get install -y -qq docker.io >/dev/null && systemctl enable --now docker); mkdir -p $B/ctx/fonts $B/ctx/ffmpeg7"
$RS "$E" tools/render_image/Dockerfile tools/render_image/start.sh tools/render_image/smoke.sh root@$IP:$B/
$RS "$E" requirements.txt root@$IP:$B/ctx/
$RS "$E" /opt/ffmpeg7/ root@$IP:$B/ctx/ffmpeg7/
$RS "$E" /usr/share/fonts/truetype/custom/ /root/.local/share/fonts/ root@$IP:$B/ctx/fonts/ 2>/dev/null || true
# library snapshot: the server's copy, without git, installed packages and rendered outputs
$RS "$E" --delete --exclude .git/ --exclude node_modules/ --exclude .venv/ --exclude 'out/' --exclude '/styles/*/*.mp4' \
  --exclude '__pycache__/' /root/lemo-opuscar/ root@$IP:$B/ctx/lemo-opuscar/
$SSH "cd $B && docker build -t $IMG:$VER -t $IMG:latest . 2>&1 | tail -40"
if [ -n "$U" ]; then
  grep -E '^GHCR_TOKEN=' .env | cut -d= -f2- | tr -d '"' | $SSH "docker login ghcr.io -u $U --password-stdin >/dev/null && docker push -q $IMG:$VER && docker push -q $IMG:latest && docker logout ghcr.io >/dev/null"
  echo "pushed $IMG:$VER"
else
  echo "built $IMG:$VER on the VM (no GHCR_USER in .env: not pushed)"
fi

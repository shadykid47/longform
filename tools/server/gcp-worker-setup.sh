#!/bin/sh
# Create and provision a GCP Spot render worker for tools/renderq_remote.py. Run on the render server.
#   sh tools/server/gcp-worker-setup.sh <gcloud configuration> [instance] [zone] [machine type]
# Idempotent: an existing VM is reused, provisioning steps re-run safely. A broken disk is rebuilt by deleting the VM
# (keep the static IP) and running this again: the worker holds nothing that is not on the server or Drive. Plan: docs/ops/gcp-burst-workers.md.
# The VM gets the repo minus secrets (no .env, tokens, client secrets), Lemo-Opuscar, the Kokoro/whisper models and
# Playwright Chromium. It never uploads and never holds credentials.
set -eu
CFG=${1:?usage: gcp-worker-setup.sh <gcloud configuration> [instance] [zone] [machine type]}
INST=${2:-lf-worker-1}; ZONE=${3:-us-central1-a}; TYPE=${4:-c2d-highcpu-16}
KEY=/root/.ssh/gcp_lf; LIB=${LEMO_LIB:-/root/lemo-opuscar}; ROOT=$(cd "$(dirname "$0")/../.." && pwd)
G="gcloud --configuration=$CFG --quiet"

[ -f "$KEY" ] || ssh-keygen -t ed25519 -N "" -C lf-render-server -f "$KEY"

if ! $G compute instances describe "$INST" --zone="$ZONE" >/dev/null 2>&1; then
  echo "== creating $INST ($TYPE, Spot, $ZONE)"
  $G compute instances create "$INST" --zone="$ZONE" --machine-type="$TYPE" \
    --provisioning-model=SPOT --instance-termination-action=STOP \
    --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud \
    --boot-disk-size=100GB --boot-disk-type=pd-balanced \
    --metadata="ssh-keys=lf:$(cat "$KEY.pub")" --labels=purpose=longform-render
fi
[ "$($G compute instances describe "$INST" --zone="$ZONE" --format='value(status)')" = RUNNING ] || \
  $G compute instances start "$INST" --zone="$ZONE"
IP=$($G compute instances describe "$INST" --zone="$ZONE" --format='value(networkInterfaces[0].accessConfigs[0].natIP)')
echo "== $INST at $IP"

O="-i $KEY -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp -o ConnectTimeout=15"
i=0; until ssh $O lf@"$IP" true 2>/dev/null; do i=$((i+1)); [ $i -lt 40 ] || { echo "no SSH"; exit 1; }; sleep 6; done

echo "== root login with the same key"
ssh $O lf@"$IP" 'sudo mkdir -p /root/.ssh && sudo cp ~/.ssh/authorized_keys /root/.ssh/authorized_keys && sudo chmod 600 /root/.ssh/authorized_keys'
R="ssh $O root@$IP"

echo "== packages"
$R 'export DEBIAN_FRONTEND=noninteractive; apt-get update -q && apt-get install -yq ffmpeg rsync python3-venv python3-dev build-essential fonts-dejavu fontconfig espeak-ng libsndfile1 curl ca-certificates >/dev/null
if ! node -v 2>/dev/null | grep -q "^v24"; then curl -fsSL https://deb.nodesource.com/setup_24.x | bash - >/dev/null && apt-get install -yq nodejs >/dev/null; fi
node -v; ffmpeg -version | head -1'

echo "== journald cap (disk is scratch: logs stay small)"
$R 'mkdir -p /etc/systemd/journald.conf.d && printf "[Journal]\nSystemMaxUse=500M\n" > /etc/systemd/journald.conf.d/lf.conf && systemctl restart systemd-journald && journalctl --vacuum-size=200M >/dev/null 2>&1; true'

echo "== code, library, models (no secrets)"
E="ssh $O"
rsync -az --delete -e "$E" --exclude .git/ --exclude .venv/ --exclude __pycache__/ --exclude logs/ --exclude .env --exclude '.env.*' \
  --exclude 'client_secret*.json' --exclude 'token*.json' --exclude 'token*.bak' --exclude '*-auth.json' \
  --exclude 'channels/*/videos/' --exclude channels/_samples/ --exclude graphify-out/ --exclude handoff/ \
  --exclude samples/ --exclude reports/ --exclude exports/ "$ROOT/" root@"$IP":/root/longform/
rsync -az -e "$E" --exclude .git/ "$LIB/" root@"$IP":"$LIB/"
$R 'mkdir -p /root/.cache'
rsync -az -e "$E" /root/.cache/huggingface /root/.cache/ms-playwright root@"$IP":/root/.cache/
[ -d /usr/share/fonts/truetype/custom ] && rsync -az -e "$E" /usr/share/fonts/truetype/custom root@"$IP":/usr/share/fonts/truetype/ || true
rsync -az -e "$E" /root/.local/share/fonts/ root@"$IP":/root/.local/share/fonts/ 2>/dev/null || true

echo "== ffmpeg 7 (static, /opt/ffmpeg7; tools/renderq_remote.py also syncs it before every job)"
[ -d /opt/ffmpeg7 ] && rsync -az -e "$E" /opt/ffmpeg7/ root@"$IP":/opt/ffmpeg7/
echo "== python venv + playwright deps"
$R 'cd /root/longform && [ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q -r requirements.txt
cd '"$LIB"' && npx -y playwright install-deps chromium >/dev/null 2>&1 || true
fc-cache -f >/dev/null; mkdir -p /root/longform/logs/queue; apt-get clean; rm -rf /root/.cache/pip; echo provisioned'

echo "== done. Worker: systemctl enable --now render-worker-gcp@$CFG"

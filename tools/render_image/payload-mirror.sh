#!/bin/sh
# Serve the RunPod payload from the GCP VM (us-central1, close to US pods) next to its GHCR copy.
#   sh tools/render_image/payload-mirror.sh <ver>     on the render server
# nginx on the VM serves /srv/lf-payload/ on port 8088 under a random path (range requests on: fetch-payload.sh pulls
# 16 parts at once); firewall rule lf-payload-8088 opens that port on instances tagged lf-payload. The payload holds no
# code or secrets (it is the public GHCR blob); the random path only keeps strangers from spending egress.
# Prints the directory URL to put in logs/queue/runpod.json payload_mirror. Egress ~$0.12/GB from the GCP credit.
set -eu
VER=${1:?version}; ROOT=$(cd "$(dirname "$0")/../.." && pwd); cd "$ROOT"
CFG=${GCP_CONFIG:-lf-render-1}; INST=${GCP_INSTANCE:-lf-worker-1}; ZONE=${GCP_ZONE:-us-central1-a}
IP=${GCP_IP:-136.80.112.236}; KEY=${GCP_SSH_KEY:-/root/.ssh/gcp_lf}
SSH="ssh -i $KEY -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp root@$IP"
TOKF=logs/queue/payload-mirror.token
[ -f $TOKF ] || head -c 18 /dev/urandom | base64 | tr -d '/+=' > $TOKF
TOK=$(cat $TOKF)
gcloud --configuration "$CFG" compute firewall-rules describe lf-payload-8088 >/dev/null 2>&1 || \
  gcloud --configuration "$CFG" compute firewall-rules create lf-payload-8088 --allow tcp:8088 --target-tags lf-payload \
    --description "lf-render payload mirror for RunPod pods (tools/render_image/payload-mirror.sh)" -q
gcloud --configuration "$CFG" compute instances add-tags "$INST" --zone "$ZONE" --tags lf-payload -q
$SSH "set -e; command -v nginx >/dev/null || { apt-get update -qq && apt-get install -y -qq nginx-light >/dev/null; }
  mkdir -p /srv/lf-payload
  cat > /etc/nginx/sites-available/lf-payload <<CONF
server {
  listen 8088;
  location /p-$TOK/ { alias /srv/lf-payload/; autoindex off; }
  location / { return 404; }
}
CONF
  ln -sf /etc/nginx/sites-available/lf-payload /etc/nginx/sites-enabled/lf-payload
  nginx -t -q && systemctl enable --now nginx >/dev/null 2>&1 && systemctl reload nginx
  ls -l /srv/lf-payload"
echo "http://$IP:8088/p-$TOK"   # payload_mirror in runpod.json (a directory of <part>-<ver>.tar.zst)

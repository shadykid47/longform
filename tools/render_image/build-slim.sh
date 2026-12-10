#!/bin/sh
# Build the RunPod variant on the GCP VM and push it to GHCR (same public package as the full image):
#   ghcr.io/<user>/lf-render:slim-<ver>               image: system layers, Node packages, Blender, sshd. No venvs, models
#                                                     or Lemo library: those are payload parts, pulled per job.
#   ghcr.io/<user>/lf-render:payload-<part>-<ver>     raw zstd tar blobs, taken from the full image <full>:
#     torch-venv    /root/longform/.venv (torch, Chatterbox, transformers)          narration, still-to-film
#     tts-models    HF cache: Chatterbox (the 5 files it loads), Kokoro              narration
#     asr-models    HF cache: faster-whisper small.en, small, base.en                narration QA, Lemo ASR check
#     still-models  HF cache: Depth-Anything-V2-Large, swin2SR                       still-to-film
#     lemo-runtime  Lemo .venv, node_modules, Playwright Chrome                      every Lemo style
#     lemo-core     Lemo library without styles/ (core audio, tts, fonts, tools)     every Lemo style
#   Style folders are not parts: the worker rsyncs only the job's style.
# The parts are also kept in /srv/lf-payload on the VM for the US mirror (payload-mirror.sh).
# Usage, on the render server:  sh tools/render_image/build-slim.sh <ver> [full-image]
set -eu
VER=${1:?version}; FULL=${2:-ghcr.io/local/lf-render:2026.12.10b}
ROOT=$(cd "$(dirname "$0")/../.." && pwd); cd "$ROOT"
IP=${GCP_IP:-136.80.112.236}; KEY=${GCP_SSH_KEY:-/root/.ssh/gcp_lf}
SSH="ssh -i $KEY -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp -o ServerAliveInterval=30 root@$IP"
E="ssh -i $KEY -o UserKnownHostsFile=/root/.ssh/known_hosts_gcp"
U=$(grep -E '^GHCR_USER=' .env | cut -d= -f2- | tr -d '"'); IMG=ghcr.io/$U/lf-render; B=/root/lf-render-build
PARTS="torch-venv tts-models asr-models still-models lemo-runtime lemo-core"
rsync -az -e "$E" tools/render_image/Dockerfile.slim tools/render_image/start.sh tools/render_image/smoke.sh \
  tools/render_image/fetch-payload.sh tools/render_image/models.py root@$IP:$B/
cat > /tmp/lf-parts.sh <<'IN'
set -e
# models straight into the mounted host folder: the packed part is checked against what was downloaded
export HF_HOME=/out/hfroot/root/.cache/huggingface      # the pod path, under the mounted folder
export HF_HUB_DISABLE_XET=1   # plain blob files (the xet cache left blobs as links tar kept as links: empty parts)
/root/longform/.venv/bin/python /out/models.py > /out/models.log 2>&1
# any blob that is still a link becomes a real file, so the part carries the weights themselves
find $HF_HOME/hub -path '*/blobs/*' -type l | while read -r b; do cp --remove-destination "$(readlink -f "$b")" "$b"; done
rm -rf $HF_HOME/xet
du -sh $HF_HOME/hub/models--*
(apt-get update -qq && apt-get install -y -qq zstd) > /dev/null 2>&1
t() { n=$1; d=$2; shift 2; tar -C "$d" -cf - "$@" | zstd -T0 -6 -q -o /out/$n.tar.zst; echo "part $n $(du -h /out/$n.tar.zst | cut -f1)"; }
H=root/.cache/huggingface/hub
t torch-venv   / root/longform/.venv
t tts-models   /out/hfroot $H/models--ResembleAI--chatterbox $H/models--hexgrad--Kokoro-82M
t asr-models   /out/hfroot $H/models--Systran--faster-whisper-small.en $H/models--Systran--faster-whisper-small $H/models--Systran--faster-whisper-base.en
t still-models /out/hfroot $H/models--depth-anything--Depth-Anything-V2-Large-hf $H/models--caidas--swin2SR-realworld-sr-x4-64-bsrgan-psnr
t lemo-runtime / root/lemo-opuscar/.venv root/lemo-opuscar/node_modules root/.cache/ms-playwright
t lemo-core    / --exclude=root/lemo-opuscar/styles --exclude=root/lemo-opuscar/.venv --exclude=root/lemo-opuscar/node_modules \
               --exclude=root/lemo-opuscar/.git --exclude='*/out' root/lemo-opuscar
for n in tts-models asr-models still-models; do   # a model part under 50 MB means the download went wrong
  [ $(stat -c%s /out/$n.tar.zst) -gt 50000000 ] || { echo "part $n too small"; exit 3; }
done
rm -rf /out/hfroot
IN
rsync -az -e "$E" /tmp/lf-parts.sh root@$IP:$B/parts.sh
# --log-driver none: never keep container output on the VM's disk (a tar stream through the json log filled it, 10 Dec)
$SSH "set -e; rm -rf /root/lf-payload; mkdir -p /root/lf-payload; cp $B/models.py $B/parts.sh /root/lf-payload/
  docker rm -f lf-payload-build >/dev/null 2>&1 || true
  docker run --rm --log-driver none --name lf-payload-build -v /root/lf-payload:/out --entrypoint bash $FULL /out/parts.sh
  ls -l /root/lf-payload/
  command -v oras >/dev/null || { curl -fsSL https://github.com/oras-project/oras/releases/download/v1.2.3/oras_1.2.3_linux_amd64.tar.gz | tar -xz -C /usr/local/bin oras; }
  cd $B && docker build -q -f Dockerfile.slim -t $IMG:slim-$VER ."
grep -E '^GHCR_TOKEN=' .env | cut -d= -f2- | tr -d '"' | $SSH "set -e; T=\$(cat)
  echo \"\$T\" | docker login ghcr.io -u $U --password-stdin >/dev/null
  echo \"\$T\" | oras login ghcr.io -u $U --password-stdin >/dev/null
  docker push -q $IMG:slim-$VER
  cd /root/lf-payload
  for p in $PARTS; do oras push $IMG:payload-\$p-$VER \$p.tar.zst:application/vnd.lf-render.payload.v1.tar+zstd; echo pushed \$p; done
  docker logout ghcr.io >/dev/null; oras logout ghcr.io >/dev/null
  mkdir -p /srv/lf-payload && rm -f /srv/lf-payload/*.tar.zst
  for p in $PARTS; do mv \$p.tar.zst /srv/lf-payload/\$p-$VER.tar.zst; done
  ls -l /srv/lf-payload"
echo "pushed $IMG:slim-$VER and parts: $PARTS"

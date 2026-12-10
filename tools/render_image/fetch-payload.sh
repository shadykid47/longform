#!/bin/bash
# Pull payload parts onto a slim pod (RunPod): only what the job needs, once per pod.
#   fetch-payload.sh <part> [<part> ...]      parts: torch-venv tts-models asr-models still-models lemo-runtime lemo-core
# Env: PAYLOAD_REPO (ghcr.io/<owner>/lf-render), PAYLOAD_VER, PAYLOAD_MIRROR (optional http dir on the GCP VM, US).
# Each part is a raw zstd tar blob at <repo>:payload-<part>-<ver> (pushed by build-slim.sh), mirrored as
# <mirror>/<part>-<ver>.tar.zst. GHCR serves one connection at ~10-20 MB/s but parallel ranged requests at 300+ MB/s,
# so each blob comes down in N parts, is checked against its sha256 digest and unpacked into /.
# Marker per part: /root/.lf-parts/<part>-<ver>. Called by tools/renderq_runpod.py before each job (cheap when present).
set -uo pipefail
REPO=${PAYLOAD_REPO:?}; VER=${PAYLOAD_VER:?}; N=${PAYLOAD_PARTS:-16}; M=/root/.lf-parts
repo=${REPO#ghcr.io/}; mkdir -p $M
token() { curl -fsS "https://ghcr.io/token?scope=repository:$repo:pull" | jq -r .token; }
fetch_one() {
  local name=$1 tag="payload-$1-$VER" D=/workspace/.payload-$1 t0 man dig size part SRC ok pids sum
  [ -f $M/$name-$VER ] && { echo "$name: present"; return 0; }
  t0=$(date +%s)
  man=$(curl -fsS -H "Authorization: Bearer $(token)" -H "Accept: application/vnd.oci.image.manifest.v1+json" \
        "https://ghcr.io/v2/$repo/manifests/$tag") || { echo "$name: no manifest $tag"; return 1; }
  dig=$(echo "$man" | jq -r '.layers[0].digest'); size=$(echo "$man" | jq -r '.layers[0].size')
  ghcr_url() { curl -fsS -o /dev/null -w '%{redirect_url}' -H "Authorization: Bearer $(token)" "https://ghcr.io/v2/$repo/blobs/$dig"; }
  mirror_url() { echo "$PAYLOAD_MIRROR/$name-$VER.tar.zst"; }
  SRC=ghcr_url
  if [ -n "${PAYLOAD_MIRROR:-}" ]; then
    local ms; ms=$(curl -fsSI -m 10 "$(mirror_url)" 2>/dev/null | tr -d '\r' | awk 'tolower($1)=="content-length:"{print $2}')
    [ "$ms" = "$size" ] && SRC=mirror_url
  fi
  mkdir -p $D; part=$(( (size + N - 1) / N ))
  get() {   # one range, up to 6 tries, a fresh URL each time (GHCR's signed URLs expire)
    local i=$1 s e f t; s=$(( i * part )); e=$(( s + part - 1 )); [ $e -ge $size ] && e=$(( size - 1 ))
    f=$D/p$(printf %03d $i)
    for t in 1 2 3 4 5 6; do
      [ -f $f ] && [ "$(stat -c%s $f)" -eq $(( e - s + 1 )) ] && return 0
      curl -fsS --speed-limit 100000 --speed-time 60 -r $s-$e -o $f "$($SRC)" || { rm -f $f; sleep $(( t * 3 )); }
    done
    [ -f $f ] && [ "$(stat -c%s $f)" -eq $(( e - s + 1 )) ]
  }
  for round in 1 2; do
    pids=(); for i in $(seq 0 $(( N - 1 ))); do get $i & pids+=($!); done
    ok=1; for p in "${pids[@]}"; do wait $p || ok=0; done
    [ $ok = 1 ] && break
    [ "$SRC" = mirror_url ] && { echo "$name: mirror failed, finishing from GHCR"; SRC=ghcr_url; }
  done
  [ $ok = 1 ] || { echo "$name: download failed"; return 1; }
  local t1; t1=$(date +%s)
  sum=$(cat $D/p* | tee >(zstd -dc -T0 | tar -x -C / ; echo $? > $D/tar.rc) | sha256sum | cut -d' ' -f1)
  while [ ! -f $D/tar.rc ]; do sleep 1; done
  [ "sha256:$sum" = "$dig" ] || { echo "$name: checksum mismatch"; rm -rf $D; return 1; }
  [ "$(cat $D/tar.rc)" = 0 ] || { echo "$name: unpack failed"; rm -rf $D; return 1; }
  rm -rf $D; touch $M/$name-$VER
  echo "$name: $(( size / 1000000 )) MB from ${SRC%_url} in $(( t1 - t0 )) s download + $(( $(date +%s) - t1 )) s unpack"
}
rc=0; pids=(); for p in "$@"; do fetch_one "$p" & pids+=($!); done   # parts in parallel too
for p in "${pids[@]}"; do wait $p || rc=1; done
exit $rc

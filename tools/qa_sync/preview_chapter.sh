#!/bin/sh
# Render one Mark2Market iso chapter as a preview, without touching the video's outputs or the live iso/scenes.
#   tools/qa_sync/preview_chapter.sh <video_id> <chNN> [audio.wav]
# Copies the iso renderer to a scratch dir, preps <video_id> there, renders <chNN> (Lemo-Opuscar video.mjs) and muxes
# the chapter narration (default: videos/<id>/audio/<chNN>.wav). Output:
#   channels/mark2market/videos/<id>/render/preview_<chNN>_sync.mp4  (the dashboard's Previews tab lists it)
# Heavy: submit it through the render queue (pipeline/renderq.py), not by hand.
set -eu
VID=$1; CH=$2
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
V="$ROOT/channels/mark2market/videos/$VID"
AUDIO=${3:-$V/audio/$CH.wav}
LIB=${LIB:-/root/lemo-opuscar}
PY="$ROOT/.venv/bin/python"
if [ -z "${VENC:-}" ]; then [ "$(uname)" = Darwin ] && VENC=h264_videotoolbox || VENC=libx264; fi
TMP=$(mktemp -d /tmp/m2m-preview.XXXXXX)
trap 'rm -rf "$TMP"' EXIT
cp -r "$ROOT/channels/mark2market/iso" "$TMP/iso"
rm -rf "$TMP/iso/scenes"
"$PY" - "$TMP/iso" "$VID" "$ROOT" <<'EOF'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import prep                                   # prep writes scenes/ next to the renderer it is pointed at
prep.D, prep.ROOT = Path(sys.argv[1]), Path(sys.argv[3])
prep.main(sys.argv[2])
EOF
mkdir -p "$V/render"
(cd "$LIB" && node core/render/video.mjs "$TMP/iso" --fps 24 --workers ${WORKERS:-3} --q "ch=$CH" --out "$TMP/raw.mp4")
OUT="$V/render/preview_${CH}_sync.mp4"
ffmpeg -v error -y -i "$TMP/raw.mp4" -i "$AUDIO" -map 0:v:0 -map 1:a:0 -c:v $VENC -pix_fmt yuv420p -r 24 \
  -c:a aac -b:a 160k -shortest -movflags +faststart "$OUT"
echo "preview: $OUT"

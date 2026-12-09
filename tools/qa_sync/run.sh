#!/bin/sh
# Sync QA for a Mark2Market iso video: does the picture show what the narration says, when it says it?
#   tools/qa_sync/run.sh <video_id> [chNN ...]        (default: every chapter)
# Preps a scratch copy of the iso renderer for <video_id>, serves it with Lemo-Opuscar's core/, reads the on-screen text
# every 0.5 s (collect.mjs) and writes reports/sync-qa/<video_id>/report.md (+ report.json, frames/). Light: a few
# minutes of headless chromium, no video render, so it does not need the render queue.
set -eu
VID=$1; shift
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
V="$ROOT/channels/mark2market/videos/$VID"
LIB=${LIB:-/root/lemo-opuscar}
PY="$ROOT/.venv/bin/python"
OUT="$ROOT/reports/sync-qa/$VID"
TMP=$(mktemp -d /tmp/m2m-syncqa.XXXXXX)
cleanup() { [ -n "${SRV:-}" ] && kill "$SRV" 2>/dev/null; rm -rf "$TMP"; }
trap cleanup EXIT
mkdir -p "$TMP/www" "$OUT"
cp -r "$ROOT/channels/mark2market/iso" "$TMP/www/iso"
rm -rf "$TMP/www/iso/scenes"
ln -s "$LIB/core" "$TMP/www/core"
"$PY" - "$TMP/www/iso" "$VID" "$ROOT" <<'EOF'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import prep
prep.D, prep.ROOT = Path(sys.argv[1]), Path(sys.argv[3])
prep.main(sys.argv[2])
EOF
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
(cd "$TMP/www" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1) & SRV=$!
sleep 1
CHS=${*:-$(cd "$V/scenes" && ls ch??.json | sed 's/.json//' | tr '\n' ' ')}
rm -rf "$OUT/data" "$OUT/frames"
(cd "$LIB" && QA_URL="http://127.0.0.1:$PORT/iso/index.html" node "$ROOT/tools/qa_sync/collect.mjs" "$OUT" $CHS)
python3 "$ROOT/tools/qa_sync/report.py" "$V" "$OUT/data" "$OUT"
echo "report: $OUT/report.md"

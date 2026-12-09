#!/bin/sh
# Halftone Dossier render of channels/mark2market/videos/<id>: picture per chapter (Lemo-Opuscar video.mjs) -> compress (videotoolbox) ->
# concat (-c copy) -> soundtrack from channels/mark2market/dossier/mix.py (narration + Epidemic music + event SFX + stingers, -14 LUFS) -> mux.
# Usage: sh channels/mark2market/dossier/build.sh [video_id] [ch01 ch02 ...]   (default: nvidia-doc, all chapters)
set -e
LIB=${LIB:-$HOME/lemo-opuscar}
D=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$D/../../.." && pwd); VID=${1:-nvidia-doc}; shift 2>/dev/null || true
V="$ROOT/channels/mark2market/videos/$VID"; OUT="$V/dossier"; mkdir -p "$OUT" "$D/scenes"
# Telegram gate: the full Dossier build needs the draft approved (pipeline/gates.py). NO_GATE=1 skips it for tests.
(cd "$ROOT" && "$ROOT/.venv/bin/python" -m pipeline.gates require m2m "$VID" draft) || { echo "build stopped: approve the draft of $VID in Telegram first"; exit 3; }
cp "$V"/scenes/ch??.json "$D/scenes/"
# ch01 = approved pilot cold open, re-timed to this narration (skip with NO_PILOT=1)
PILOT=${PILOT:-$(dirname "$ROOT")/dossier/dossier-pilot/scenes_timed.json}
if [ -z "$NO_PILOT" ] && [ -f "$PILOT" ]; then python3 "$D/retime_pilot.py" "$D/scenes/ch01.json" "$PILOT" "$D/scenes/ch01_pilot.json"; else rm -f "$D/scenes/ch01_pilot.json"; fi
CHS=${*:-$(cd "$V/scenes" && ls ch??.json | sed 's/.json//')}
for ch in $CHS; do
  if [ -f "$OUT/$ch.mp4" ]; then echo "skip $ch"; continue; fi
  (cd "$LIB" && node core/render/video.mjs "$D" --fps 24 --workers ${WORKERS:-6} --q "ch=$ch" --out "$OUT/raw_$ch.mp4")
  ffmpeg -v error -y -i "$OUT/raw_$ch.mp4" -c:v ${VENC:-h264_videotoolbox} -b:v 12M -maxrate 16M -bufsize 24M -pix_fmt yuv420p -r 24 -an "$OUT/$ch.mp4"
  rm -f "$OUT/raw_$ch.mp4"; echo "done $ch"
done
# sound: events per chapter -> channels/mark2market/dossier/mix.py (Epidemic music + SFX on events + stingers) -> soundtrack.m4a
mkdir -p "$D/events"
for ch in $(cd "$V/scenes" && ls ch??.json | sed 's/.json//'); do (cd "$LIB" && node core/render/events.mjs "$D" --q "ch=$ch" --out "$D/events/$ch.json"); done
"$ROOT/.venv/bin/python" "$D/mix.py" "$VID"
ls "$OUT"/ch??.mp4 | sed "s|.*/|file '|; s|$|'|" > "$OUT/list.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$OUT/list.txt" -c copy "$OUT/picture.mp4"
ffmpeg -v error -y -i "$OUT/picture.mp4" -i "$OUT/mix/soundtrack.m4a" -map 0:v -map 1:a -c copy -shortest -movflags +faststart "$V/final_dossier.mp4"
echo "ready: $V/final_dossier.mp4"

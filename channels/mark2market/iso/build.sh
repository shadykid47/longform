#!/bin/sh
# Isometric Infographic render of channels/mark2market/videos/<id> (replaces the Dossier from ai-startups on):
# picture per chapter (Lemo-Opuscar video.mjs) -> re-encode ($VENC) -> events -> soundtrack (iso/mix.py) -> concat -> mux.
# Usage: sh channels/mark2market/iso/build.sh <video_id> [ch01 ch02 ...]
#   all chapters  -> channels/mark2market/videos/<id>/final_iso.mp4
#   a subset      -> channels/mark2market/videos/<id>/iso/preview_<chs>.mp4 (own soundtrack, so the sound lines up)
# Env: WORKERS (default 3), VENC (libx264 on Linux, h264_videotoolbox on macOS), LIB (Lemo-Opuscar checkout), NO_GATE=1
# (honoured by pipeline/gates.py, tests only), REDO=1 re-renders chapters that already have an mp4.
set -e
LIB=${LIB:-$HOME/lemo-opuscar}
D=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$D/../../.." && pwd)
VID=$1; [ -n "$VID" ] || { echo "usage: sh $0 <video_id> [chNN ...]"; exit 2; }; shift
V="$ROOT/channels/mark2market/videos/$VID"; OUT="$V/iso"; mkdir -p "$OUT/events"
PY="$ROOT/.venv/bin/python"
# Telegram gate: the iso build needs the draft approved (pipeline/gates.py). NO_GATE=1 skips it for tests.
(cd "$ROOT" && "$PY" -m pipeline.gates require m2m "$VID" draft) || { echo "build stopped: approve the draft of $VID in Telegram first"; exit 3; }
# archived to Drive after the final gate? bring iso/ back before building (no-op without ARCHIVED.json)
(cd "$ROOT" && PYTHONPATH="$ROOT/tools:$ROOT" "$PY" -c "import archive; archive.ensure_local('mark2market', '$VID', ['iso'])")
python3 "$D/prep.py" "$VID"
[ -n "$(ls "$D"/sfx/*.wav 2>/dev/null)" ] || "$PY" "$D/sfxbank.py"
if [ -z "$VENC" ]; then [ "$(uname)" = Darwin ] && VENC=h264_videotoolbox || VENC=libx264; fi
if [ "$VENC" = libx264 ]; then VOPT="-preset medium -crf 18 -maxrate 16M -bufsize 24M"; else VOPT="-b:v 12M -maxrate 16M -bufsize 24M"; fi
ALL=$(cd "$V/scenes" && ls ch??.json | sed 's/.json//')
CHS=${*:-$ALL}
# live progress for the dashboard (pipeline/renderq.py live_progress reads it)
NCH=$(echo $CHS | wc -w); I=0; PSTART=$(date '+%Y-%m-%d %H:%M:%S')
prog() { NOW=$(date '+%Y-%m-%d %H:%M:%S'); printf '{"stage": "%s", "done": %s, "total": %s, "unit": "%s", "pid": %s, "started": "%s", "updated": "%s", "step_started": "%s"}' \
  "$1" "$2" "$3" "$4" $$ "$PSTART" "$NOW" "$NOW" > "$V/.progress.json.tmp" && mv "$V/.progress.json.tmp" "$V/.progress.json"; }
for ch in $CHS; do
  prog "chapter $ch" $I $NCH chapters; I=$((I + 1))
  if [ -f "$OUT/$ch.mp4" ] && [ -z "$REDO" ]; then echo "skip $ch"; continue; fi
  t0=$(date +%s)
  # renderq watch: echoes the render and passes its frame counter to the dashboard (progress inside the chapter)
  (cd "$LIB" && PYTHONPATH="$ROOT" "$PY" -m pipeline.renderq watch "$V" -- node core/render/video.mjs "$D" --fps 24 --workers ${WORKERS:-3} --q "ch=$ch" --out "$OUT/raw_$ch.mp4")
  ffmpeg -v error -y -i "$OUT/raw_$ch.mp4" -c:v $VENC $VOPT -pix_fmt yuv420p -r 24 -an "$OUT/$ch.mp4"
  rm -f "$OUT/raw_$ch.mp4"; echo "done $ch in $(( $(date +%s) - t0 )) s"
done
prog "sound events + mix" $NCH $NCH chapters
for ch in $CHS; do (cd "$LIB" && node core/render/events.mjs "$D" --q "ch=$ch" --out "$OUT/events/$ch.json"); done
if [ "$(echo $CHS)" = "$(echo $ALL)" ]; then
  "$PY" "$D/mix.py" "$VID"; WAV="$OUT/mix/soundtrack.wav"; FINAL="$V/final_iso.mp4"
else
  "$PY" "$D/mix.py" "$VID" --only $CHS; TAG=$(echo $CHS | tr ' ' '-'); WAV="$OUT/mix/soundtrack_$TAG.wav"; FINAL="$OUT/preview_$TAG.mp4"
fi
: > "$OUT/list.txt"; for ch in $CHS; do echo "file '$OUT/$ch.mp4'" >> "$OUT/list.txt"; done
prog "concat + mux" $NCH $NCH chapters
ffmpeg -v error -y -f concat -safe 0 -i "$OUT/list.txt" -c copy "$OUT/picture.mp4"
# mux as in style-tests/iso-infographic/mux_ff6.sh: the WAV is already loudnorm'd (mix.py), copy picture, AAC 192k
# true-peak guard: the AAC encode overshot the -1.4 dB WAV to +2.3 dBTP (ai-startups, 9 Dec). The limiter runs at 4x rate, limit -3.1 dB (+1 dB makeup gain), giving about -14 LUFS and -2.5 dBTP.
ffmpeg -v error -y -i "$OUT/picture.mp4" -i "$WAV" -map 0:v:0 -map 1:a:0 -c:v copy -af "volume=1dB,aresample=192000,alimiter=limit=0.70:level=disabled:attack=1:release=60,aresample=48000" -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart "$FINAL.part.mp4"
mv "$FINAL.part.mp4" "$FINAL"; rm -f "$OUT/picture.mp4"
ffmpeg -hide_banner -nostats -i "$FINAL" -map 0:a -af ebur128=peak=true -f null - 2>&1 | sed -n '/Summary/,$p' | grep -E "I:|Peak:" || true
prog ready $NCH $NCH chapters
echo "ready: $FINAL"

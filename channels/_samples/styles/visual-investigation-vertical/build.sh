#!/bin/sh
# Visual Investigation, vertical (1080x1920): one-command build of the demo film "Where did the spark start?" (Apollo 13).
# voice -> captions -> mix -> checks -> picture -> master -> poster.  Writes visual-investigation-vertical.mp4, .srt and poster.jpg next to this file.
# Needs the library at $LIB (default /root/lemo-opuscar, set up with deps voice music), ffmpeg 7+, internet for the font subsets (first run only).
# No third-party footage is used: every picture is drawn in code from facts in demo/FACTS.md. Honours WORKERS (render parallelism).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-/root/lemo-opuscar}; export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder (got $LIB)"; exit 1; }
PY="$LIB/.venv/bin/python"; [ -x "$PY" ] || PY=python3
NAME=visual-investigation-vertical
DEMO="$HERE/demo"; OUT="$HERE"
SIZE=1080x1920
cd "$DEMO"; mkdir -p out
# 1. fonts (OFL subsets of the characters on screen; delete demo/fonts after changing any text)
[ -f fonts/sans700.woff2 ] || python3 -I tools/fonts.py
# 2. voice (Kokoro am_michael, fast), then the speech check on the raw lines
[ -f "$LIB/core/tts/kokoro-v1.0.onnx" ] && [ -f "$LIB/core/tts/voices-v1.0.bin" ] || (cd "$LIB" && sh tools/fetch.sh voice)
for l in vsco2ce vcsl; do [ -d "$LIB/core/audio/instruments/$l" ] || (cd "$LIB" && sh tools/fetch.sh instruments $l); done
[ -f audio/vo/v10.wav ] || "$PY" "$LIB/core/tts/tts.py" audio/lines.json audio/vo
"$PY" "$LIB/core/tts/asr_check.py" audio/lines.json audio/vo --lang en || [ "${ASR_WARN_ONLY:-}" = 1 ] || echo "build.sh: speech check reported mismatches (continuing)"
# 3. captions and mix
python3 -I tools/cues.py
"$PY" audio/mix.py
# 4. checks, picture, master
cd "$LIB"
node core/render/readcheck.mjs "$DEMO" --size $SIZE --step 0.05 --latin-cps 22 --pad 0.8 --min 1.2
node "$DEMO/tools/subcheck.mjs"
node core/render/video.mjs "$DEMO" --size $SIZE --fps 30 --workers ${WORKERS:-4} --out "$DEMO/out/video.mp4"
"$PY" core/render/srt.py "$DEMO/audio/cues.json" "$OUT/$NAME.srt"
sh core/render/mux.sh "$DEMO/out/video.mp4" "$DEMO/out/mix.wav" "$OUT/$NAME.mp4" 30 0
# 5. poster: the closing frame (answer + loop frame), and the final speech check (warn only)
node core/render/still.mjs "$DEMO" 43.7 54.9 --size $SIZE --prefix p_ --out "$DEMO/out"
cp "$DEMO/out/p_54.9.jpg" "$OUT/poster.jpg"
"$PY" "$DEMO/tools/final_asr.py" "$OUT/$NAME.mp4" || echo "build.sh: final speech check reported mismatches (continuing)"
echo "done: $OUT/$NAME.mp4"

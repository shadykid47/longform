#!/bin/sh
# Generate one image with Google Antigravity (agy) and copy it to <out>.
#   tools/agy_image.sh <out.jpg|png> "<prompt>"
# agy saves images inside ~/.gemini/antigravity-cli/brain/<conversation>/; its own copy command is blocked under
# --mode accept-edits, so this script copies out the file agy names in its reply. Run calls one at a time: the
# fallback (newest image after the call) can pick up another run's image.
# Needs a Google AI plan whose Antigravity tier includes image generation (on AI Plus it returned HTTP 500, 8 Dec 2026).
set -eu
out=$1; prompt=$2
work=$(mktemp -d); marker="$work/.t"; touch "$marker"
( cd "$work" && agy -p "Use your image generation tool to generate exactly one image in 16:9 landscape, then stop. Image: $prompt. After it is generated, reply only with the absolute path of the image file." \
    --mode accept-edits --print-timeout 6m >"$work/agy.log" 2>&1 ) || true
# the path agy reports in its reply (safe when several runs overlap); else the newest image written after the call
img=$(grep -oE "$HOME/\.gemini/antigravity-cli/brain/[^]\)\` ]+\.(png|jpg|jpeg|webp)" "$work/agy.log" | tail -1 || true)
[ -n "$img" ] && [ -f "$img" ] || img=$(find "$HOME/.gemini/antigravity-cli/brain" -newer "$marker" -type f \( -name '*.png' -o -name '*.jpg' -o -name '*.jpeg' -o -name '*.webp' \) -print 2>/dev/null | xargs -r ls -t 2>/dev/null | head -1)
if [ -z "$img" ]; then echo "agy made no image; log: $work/agy.log" >&2; tail -5 "$work/agy.log" >&2; exit 1; fi
mkdir -p "$(dirname "$out")"; cp "$img" "$out"; echo "$out"

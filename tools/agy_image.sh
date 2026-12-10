#!/bin/sh
# Generate one image with Google Antigravity (agy) and copy it to <out>.
#   tools/agy_image.sh <out.jpg|png> "<prompt>" [aspect, default 16:9]
# Kept for old callers (plates/gen.sh, tools/iso_images.py); the logic now lives in tools/agy_image.py (aspect, reference
# images, sandboxed agy, path-from-reply with newest-image fallback). Run calls one at a time.
set -eu
exec "$(dirname "$0")/../.venv/bin/python" "$(dirname "$0")/agy_image.py" "$1" "$2" --aspect "${3:-16:9}"

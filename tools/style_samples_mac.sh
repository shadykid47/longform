#!/bin/sh
# Render the dashboard's style samples on the Mac instead of the render server, then send the results back.
#   sh tools/style_samples_mac.sh                      every style that is not ready on the server
#   sh tools/style_samples_mac.sh map-explainer newsreel   just these
# Run from the longform repo on the Mac. Needs: Homebrew node, ffmpeg, poppler, python@3.12 (kokoro-onnx needs 3.11-3.13),
# and `ssh e2e_vid_gen` working (docs/server.md). First run: clones Lemo-Opuscar to ~/lemo-opuscar and downloads its
# voice model + sample libraries (~1.7 GB). Per style: copy the server's job to "running on the Mac", build, upload
# <slug>.mp4 / poster.jpg / .srt / status.json to the server, then close the held server job so it never runs twice.
set -eu
SRV=${SRV:-e2e_vid_gen}
REMOTE=/root/longform
HERE=$(cd "$(dirname "$0")/.." && pwd)
LIB=${LEMO_LIB:-$HOME/lemo-opuscar}
export LEMO_LIB=$LIB WORKERS=${WORKERS:-4}

for c in node npm ffmpeg pdftoppm python3 rsync; do command -v $c >/dev/null || { echo "missing: $c (brew install node ffmpeg poppler python@3.12 rsync)"; exit 1; }; done

# the sample builder itself, from the server (the Mac checkout may predate it)
rsync -q "$SRV:$REMOTE/tools/style_samples.py" "$HERE/tools/style_samples.py"

# library + its packages (setup.sh is idempotent: it skips what is installed)
[ -d "$LIB/.git" ] || git clone --depth 1 https://github.com/lemomo-ai/lemo-opuscar.git "$LIB"
(cd "$LIB" && sh plugin/skills/lemo-opuscar/scripts/setup.sh deps voice)
if [ -x "$LIB/.venv/bin/pip" ]; then "$LIB/.venv/bin/pip" install -q librosa; else uv pip install -q --python "$LIB/.venv/bin/python" librosa; fi  # uv-made venvs have no pip
[ -f "$LIB/core/tts/kokoro-v1.0.onnx" ] || (cd "$LIB" && sh tools/fetch.sh voice)
for l in vsco2ce vcsl salamander freepats; do [ -d "$LIB/core/audio/instruments/$l" ] || (cd "$LIB" && sh tools/fetch.sh instruments $l); done

# which styles: arguments, else every one not ready on the server
if [ $# -gt 0 ]; then SLUGS="$*"; else
  SLUGS=$(ssh "$SRV" "cd $REMOTE && .venv/bin/python tools/style_samples.py list" | awk '$2 != "ready" {print $1}')
fi
echo "styles: $SLUGS"
# a sparse clone leaves out styles/*/demo/; check out the ones we build
if git -C "$LIB" sparse-checkout list >/dev/null 2>&1; then
  git -C "$LIB" sparse-checkout add $(for s in $SLUGS; do echo "/styles/$s/demo/"; done)
fi

for s in $SLUGS; do
  echo "=== $s"
  ssh "$SRV" "cd $REMOTE && .venv/bin/python -c \"import sys; sys.path.insert(0,'tools'); import style_samples as ss; ss.set_status('$s', state='rendering', note='rendering on the Mac')\""
  if python3 "$HERE/tools/style_samples.py" build "$s"; then
    D="$HERE/channels/_samples/styles/$s"
    ssh "$SRV" "mkdir -p $REMOTE/channels/_samples/styles/$s"
    rsync -q "$D/$s.mp4" "$D/poster.jpg" "$D/status.json" "$SRV:$REMOTE/channels/_samples/styles/$s/"
    [ -f "$D/$s.srt" ] && rsync -q "$D/$s.srt" "$SRV:$REMOTE/channels/_samples/styles/$s/" || true
    # close the held server job (it is now done on the Mac) and refresh the dashboard
    ssh "$SRV" "cd $REMOTE && .venv/bin/python -c \"
from pipeline import renderq as q
for j in q.load()['jobs']:
    if j['kind'] == 'style-sample' and j['video'] == 'style-$s' and j['status'] in q.ACTIVE and j['status'] != 'running':
        q.cancel(j['id'], via='rendered on the Mac')
\" && .venv/bin/python tools/dashboard/build.py >/dev/null"
    echo "$s: ready on the dashboard"
  else
    ssh "$SRV" "cd $REMOTE && .venv/bin/python -c \"import sys; sys.path.insert(0,'tools'); import style_samples as ss; ss.set_status('$s', state='failed', note='failed on the Mac; server job still held')\""
    echo "$s: FAILED (see output above); the server job stays held, release it from the Queue page to render there"
  fi
done

#!/usr/bin/env bash
# Runs on the RunPod pod (render-queue job "music:gen", pipeline/musicgen.py). Installs ACE-Step 1.5 once per pod into
# its own venv (it needs torch 2.10/cu128; the repo venv has torch 2.6 for Chatterbox), then generates the takes in the
# spec. Models download on first use into the HF cache (about 10 GB; the pod is deleted after idle_min, so a fresh pod
# downloads again: bake them into a payload part once generation is in regular use).
#   bash tools/musicgen_pod.sh assets/music/inbox/generated/.gen-<stamp>.json
set -euo pipefail
SPEC="$1"
ACE=/root/ace-step
REPO=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['model']['repo'])" "$SPEC")
PIN=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['model']['pin'])" "$SPEC")
export UV_LINK_MODE=copy HF_HUB_ENABLE_HF_TRANSFER=0
if [ ! -x "$ACE/.venv/bin/python" ] || [ "$(cat "$ACE/.pin" 2>/dev/null)" != "$PIN" ]; then
  echo "ACE-Step: installing $PIN (once per pod)"
  rm -rf "$ACE"
  git clone -q "$REPO" "$ACE"
  git -C "$ACE" checkout -q "$PIN"
  command -v uv >/dev/null || pip install -q uv
  (cd "$ACE" && uv sync --no-progress 2>&1 | tail -5)
  echo "$PIN" > "$ACE/.pin"
fi
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || true
cd /root/longform
# a run orphaned by a worker restart keeps the GPU but its output pipe is dead (it hangs): stop it first
pkill -f "tools/musicgen_ace.py" 2>/dev/null && { echo "stopped an orphaned musicgen_ace run"; sleep 5; } || true
exec "$ACE/.venv/bin/python" -u tools/musicgen_ace.py "$SPEC" "$ACE"

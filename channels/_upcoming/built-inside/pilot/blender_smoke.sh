#!/bin/bash
# Runs on the RunPod pod from the repo root. Eevee Next probe first; Cycles OptiX if it fails. Output: channels/_upcoming/built-inside/videos/blender-smoke
OUT=channels/_upcoming/built-inside/videos/blender-smoke
PY=channels/_upcoming/built-inside/pilot/blender_smoke.py
mkdir -p "$OUT"; exec > >(tee -a "$OUT/smoke.log") 2>&1
blender -b --version | head -1
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | tee "$OUT/gpu.txt"
( while true; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> "$OUT/vram.txt"; sleep 1; done ) &
POLL=$!
ENG=eevee
if timeout 300 blender -b --python-exit-code 1 --python $PY -- --engine eevee --probe --out "$OUT" && [ -s "$OUT/probe-eevee.png" ]; then
  echo "eevee probe ok"
else
  echo "eevee probe FAILED, using cycles optix"; ENG=cycles
  timeout 300 blender -b --python-exit-code 1 --python $PY -- --engine cycles --probe --out "$OUT" || true
fi
echo "engine=$ENG" > "$OUT/engine.txt"
timeout 1500 blender -b --python-exit-code 1 --python $PY -- --engine $ENG --out "$OUT"
echo "blender rc=$?"
kill $POLL
sort -n "$OUT/vram.txt" | tail -1 > "$OUT/vram-peak-mib.txt"
ls -la "$OUT"

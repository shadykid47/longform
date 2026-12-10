#!/bin/bash
# lf-render smoke test: every renderer the line uses, on whatever node this runs (GPU parts skip without a GPU).
# Usage: smoke.sh [outdir]   (default /tmp/lf-smoke). Prints one "PASS|FAIL|SKIP <check> <seconds>s <note>" line per check
# and exits 1 if anything failed. tools/render_image/README in the repo explains each check.
OUT=${1:-/tmp/lf-smoke}; mkdir -p "$OUT"; cd "$OUT" || exit 1
PY=/root/longform/.venv/bin/python; LIB=/root/lemo-opuscar; FAIL=0
GPU=0; nvidia-smi -L >/dev/null 2>&1 && GPU=1
ANGLE=$([ $GPU = 1 ] && echo vulkan || echo swiftshader)
check() {  # check <name> <needs_gpu 0|1> <command...>
  local name=$1 needs=$2; shift 2
  if [ "$needs" = 1 ] && [ $GPU = 0 ]; then echo "SKIP $name 0s no GPU"; return; fi
  local s=$(date +%s.%N); local log="$OUT/$name.log"
  if timeout 900 bash -c "$*" >"$log" 2>&1; then r=PASS; else r=FAIL; FAIL=1; fi
  printf '%s %s %.1fs %s\n' "$r" "$name" "$(echo "$(date +%s.%N) - $s" | bc)" "$( [ $r = FAIL ] && tail -2 "$log" | tr '\n' ' ' | cut -c1-200)"
}
check gpu 1 "nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader"
check ffmpeg 0 "ffmpeg -hide_banner -version | grep -q '7.0.2' && ffmpeg -hide_banner -encoders | grep -q libx264"
check x264-encode 0 "ffmpeg -v error -y -f lavfi -i testsrc2=size=1920x1080:rate=24 -t 5 -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p x264.mp4 && ffprobe -v error -show_entries stream=profile -of csv=p=0 x264.mp4 | grep -q High"
check torch-cuda 1 "$PY -c 'import torch; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0))'"
check chatterbox 1 "cd /root/longform && $PY -c \"
from chatterbox.tts import ChatterboxTTS; import torchaudio as ta
m = ChatterboxTTS.from_pretrained(device='cuda'); w = m.generate('The render line is ready.'); ta.save('$OUT/cb.wav', w, m.sr)\""
check kokoro 0 "$PY -c \"
from kokoro import KPipeline; import soundfile as sf, numpy as np
p = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M'); a = np.concatenate([x[2] for x in p('The render line is ready.', voice='am_adam')]); sf.write('$OUT/kk.wav', a, 24000)\""
check whisper 0 "$PY -c \"
from faster_whisper import WhisperModel; m = WhisperModel('small.en', device='cpu', compute_type='int8')
t = ' '.join(s.text for s in m.transcribe('$OUT/kk.wav')[0]).lower(); print(t); assert 'ready' in t\""
check lemo-venv 0 "$LIB/.venv/bin/python -c 'import numpy, scipy, soundfile, kokoro_onnx, faster_whisper, numba'"
check webgl 0 "cd $LIB && cat > $OUT/gl.mjs <<'JS'
import { chromium } from '$LIB/node_modules/playwright-core/index.mjs';
import { ARGS } from '$LIB/core/render/browser.mjs';
const b = await chromium.launch({ args: ARGS }); const p = await b.newPage();
const r = await p.evaluate(() => { const c = document.createElement('canvas'); const g = c.getContext('webgl2');
  if (!g) return 'none'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'webgl2'; });
console.log(r); await b.close(); if (r === 'none') process.exit(1);
if (process.env.LEMO_ANGLE === 'vulkan' && /swiftshader|llvmpipe/i.test(r)) process.exit(2);
JS
LEMO_ANGLE=$ANGLE node $OUT/gl.mjs"
check blender-cycles 0 "blender -b --factory-startup --python-expr \"
import bpy, sys
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 8
s.render.resolution_x, s.render.resolution_y = 320, 180
p = bpy.context.preferences.addons['cycles'].preferences
gpu = $GPU == 1
if gpu:
    p.compute_device_type = 'OPTIX' if any(d.type == 'OPTIX' for d in p.get_devices_for_type('OPTIX')) else 'CUDA'
    p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; s.cycles.device = 'GPU'
s.render.filepath = '$OUT/blender.png'; bpy.ops.render.render(write_still=True)
print('device', s.cycles.device, p.compute_device_type)\" && test -s $OUT/blender.png"
check hyperframes 0 "hyperframes --version || npx --no-install hyperframes --version"
check openfilm 0 "npm ls -g openfilm >/dev/null"
echo "RESULT $([ $FAIL = 0 ] && echo PASS || echo FAIL) gpu=$GPU angle=$ANGLE"
exit $FAIL

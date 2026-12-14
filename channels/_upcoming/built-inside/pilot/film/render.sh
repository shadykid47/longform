#!/usr/bin/env bash
# Built Inside look pilot: render the escapement page with Lemo-Opuscar's tools on a render worker (never on the
# render server). Queued through pipeline/renderq (kind render:lemo-bi-pilot*), pinned to a worker with meta.only.
#   render.sh stills <look> <mode> <out dir> <WxH> <query extra|-> <t> [<t> ...]
#   render.sh video  <look> <mode> <out.mp4> <WxH> <query extra|-> <fps>
# look: teardown | blueprint   mode: hero | short   query extra: e.g. cues=0,2.3,... ("-" for none)
# Each run writes <out>.timing.json (wall time, frames, workers, machine) for the s/frame numbers in the report.
set -euo pipefail
FILM="$(cd "$(dirname "$0")" && pwd)"
LIB="${LEMO_LIB:-/root/lemo-opuscar}"
what="$1"; look="$2"; mode="$3"; out="$4"; size="$5"; extra="$6"; shift 6
q="look=$look&mode=$mode"; [ "$extra" != "-" ] && q="$q&$extra"
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
host="$(hostname)"; cpus="$(nproc)"; gl="${LEMO_ANGLE:-default}"; workers="${WORKERS:-6}"
gpu="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1 || true)"
cd "$LIB"
t0=$(date +%s.%N)
if [ "$what" = stills ]; then
  mkdir -p "$out"
  node core/render/still.mjs "$FILM" "$@" --q "$q" --out "$out" --size "$size" --prefix "${look}_${mode}_"
  n=$#; tfile="$out/${look}_${mode}.timing.json"
else
  fps="$1"; mkdir -p "$(dirname "$out")"
  node core/render/video.mjs "$FILM" --fps "$fps" --workers "$workers" --q "$q" --out "$out" --size "$size" | tee "$out.log"
  n=$(grep -oE 'done .* ([0-9]+) frames' "$out.log" | grep -oE '[0-9]+ frames' | grep -oE '[0-9]+' || echo 0)
  tfile="$out.timing.json"
fi
t1=$(date +%s.%N)
python3 - "$tfile" "$what" "$look" "$mode" "$size" "$n" "$t0" "$t1" "$host" "$cpus" "$gl" "$workers" "$gpu" <<'EOF'
import json, sys
f, what, look, mode, size, n, t0, t1, host, cpus, gl, workers, gpu = sys.argv[1:]
wall = float(t1) - float(t0); n = int(n or 0)
json.dump({"what": what, "look": look, "mode": mode, "size": size, "frames": n, "wall_s": round(wall, 1),
           "s_per_frame_wall": round(wall / n, 3) if n else None,
           "s_per_frame_per_worker": round(wall * (int(workers) if what == "video" else 1) / n, 3) if n else None,
           "workers": int(workers) if what == "video" else 1, "host": host, "cpus": int(cpus), "gl": gl, "gpu": gpu},
          open(f, "w"), indent=1)
print(open(f).read())
EOF

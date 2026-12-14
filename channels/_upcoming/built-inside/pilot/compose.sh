#!/usr/bin/env bash
# Built Inside look pilot: comparison clips for the dashboard, made from finished renders (ffmpeg encodes, so this runs
# on a render worker through the render queue, never on the render server).
#   compose.sh looks  <hero-teardown.mp4> <hero-blueprint.mp4> <bg.png> <out.mp4>
#       9:16, 8 s: the two looks stacked, 4 s of the exploded view (16.0-20.0 s) then 4 s at 1/1000 (34.5-38.5 s)
#   compose.sh voices <label dir> <out.mp4> <short-a.mp4> [<short-b.mp4> ...]
#       the first 12.5 s of each voice's Short back to back, each under its label (<label dir>/label_<voice>.png, where
#       <voice> is the part of the file name after the last "-")
set -euo pipefail
what="$1"; shift
enc=(-c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -r 30 -movflags +faststart)
if [ "$what" = looks ]; then
  td="$1"; bp="$2"; bg="$3"; out="$4"
  ffmpeg -v error -y -loop 1 -t 8 -i "$bg" \
    -ss 16 -t 4 -i "$td" -ss 34.5 -t 4 -i "$td" -ss 16 -t 4 -i "$bp" -ss 34.5 -t 4 -i "$bp" \
    -filter_complex "[1:v][2:v]concat=n=2:v=1,scale=1080:608,setsar=1[a];[3:v][4:v]concat=n=2:v=1,scale=1080:608,setsar=1[b];[0:v][a]overlay=0:410[t];[t][b]overlay=0:1130,format=yuv420p[v]" \
    -map "[v]" -t 8 -an "${enc[@]}" "$out"
else
  labels="$1"; out="$2"; shift 2
  parts=(); n=0; fc=""
  for f in "$@"; do
    v="$(basename "$f" .mp4)"; v="${v##*-}"
    parts+=(-t 12.5 -i "$f" -i "$labels/label_$v.png")
    a=$((2 * n)); b=$((2 * n + 1))
    fc+="[$a:v][$b:v]overlay=0:300,setsar=1[v$n];[$a:a]afade=t=out:st=12.1:d=0.4[a$n];"
    n=$((n + 1))
  done
  cat=""; for i in $(seq 0 $((n - 1))); do cat+="[v$i][a$i]"; done
  ffmpeg -v error -y "${parts[@]}" -filter_complex "${fc}${cat}concat=n=$n:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
    "${enc[@]}" -c:a aac -b:a 192k "$out"
fi
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact "$out"

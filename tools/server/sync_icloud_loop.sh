#!/bin/bash
# Upload to the render server only files iCloud has already downloaded, so one stuck download never blocks the rest.
# Repeats every 60 s until no in-scope file is cloud-only. Same exclusions as sync_to_server.sh.
cd "$(dirname "$0")/../.." || exit 1
# Refuse to push the old root layout (videos/, dossier/, exports/ at the repo root): the server moved every channel
# under channels/<slug>/ on 8 Dec 2026, and pushing the old layout recreates the old folders there. Pull first:
#   rsync -az --exclude .venv e2e_vid_gen:/root/longform/ ./   then move the old root folders out of this copy.
for d in videos dossier exports scripts; do
  [ -e "$d" ] && { echo "refusing to sync: ./$d is the old layout (now channels/mark2market/). Pull the server layout first." >&2; exit 1; }
done
PRUNE=( -path ./.venv -o -name __pycache__ -o -name node_modules -o -path ./channels/mark2market/videos/nvidia-doc/render -o -path ./channels/mark2market/videos/nvidia-doc/dossier
        -o -path ./channels/mark2market/videos/test-audio-mix/render -o -path ./samples -o -path ./channels/fallen-crowns/style/plates/_tests
        -o -path ./channels/fallen-crowns/videos/mongol-test/picture.mp4 -o -path ./channels/fallen-crowns/videos/mongol-test/final.mp4 -o -path ./channels/mark2market/videos/nvidia-doc/final_dossier.mp4 -o -path ./channels/mark2market/videos/nvidia-doc/final.mp4 -o -path "./channels/mark2market/exports/*.mp4" )
L=$(mktemp); C=$(mktemp)
while true; do
  find . \( "${PRUNE[@]}" \) -prune -o -type f -flags +dataless -print > "$C"
  while IFS= read -r f; do brctl download "$f" 2>/dev/null; done < "$C"
  find . \( "${PRUNE[@]}" \) -prune -o -type f ! -flags +dataless ! -name '*.log' -print | sed 's|^\./||' > "$L"
  rsync -az --no-owner --no-group --partial --timeout=120 -e "ssh -o ServerAliveInterval=15 -o ConnectTimeout=15" --files-from="$L" ./ e2e_vid_gen:/root/longform/ \
    && echo "$(date +%T) pass ok, cloud-only left: $(wc -l < "$C")"
  [ "$(wc -l < "$C")" -eq 0 ] && { echo SYNC_DONE; break; }
  sleep 60
done

#!/bin/bash
# Copy the repo from the Mac to the render server (ssh e2e_vid_gen:/root/longform). Resumable, retries on network drops.
# Skips render intermediates and test renders (regenerable; they stay on the Mac). ~/Documents is in iCloud with
# Optimize Storage, so evicted files are downloaded first: expect it to be slow the first time.
cd "$(dirname "$0")/../.." || exit 1
# Refuse to push the old root layout (videos/, dossier/, exports/ at the repo root): the server moved every channel
# under channels/<slug>/ on 8 Dec 2026, and pushing the old layout recreates the old folders there. Pull first:
#   rsync -az --exclude .venv e2e_vid_gen:/root/longform/ ./   then move the old root folders out of this copy.
for d in videos dossier exports scripts; do
  [ -e "$d" ] && { echo "refusing to sync: ./$d is the old layout (now channels/mark2market/). Pull the server layout first." >&2; exit 1; }
done
X=(--exclude .venv --exclude __pycache__ --exclude node_modules --exclude '*.log'
   --exclude /channels/mark2market/videos/nvidia-doc/render/ --exclude /channels/mark2market/videos/nvidia-doc/dossier/ --exclude /channels/mark2market/videos/test-audio-mix/render/
   --exclude /samples/ --exclude /channels/fallen-crowns/videos/mongol-test/picture.mp4
   --exclude /channels/fallen-crowns/videos/mongol-test/final.mp4 --exclude '/channels/fallen-crowns/style/plates/_tests/*.mp4' --exclude /channels/mark2market/videos/nvidia-doc/final_dossier.mp4 --exclude /channels/mark2market/videos/nvidia-doc/final.mp4 --exclude '/channels/mark2market/exports/*.mp4')
for i in $(seq 1 60); do
  rsync -az --no-owner --no-group --partial --timeout=300 -e "ssh -o ServerAliveInterval=15 -o ConnectTimeout=15" "${X[@]}" "$@" ./ e2e_vid_gen:/root/longform/ && { echo SYNC_DONE; exit 0; }
  echo "retry $i"; sleep 10
done
exit 1

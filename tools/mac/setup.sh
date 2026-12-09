#!/bin/sh
# Mac narration worker setup (pipeline/macnarr.py, tools/mac_worker.py). Run on the Mac, from anywhere:
#   ssh e2e_vid_gen cat /root/longform/tools/mac/setup.sh | sh
# Idempotent: rerun after the worker code changes on the server. Needs: Homebrew ffmpeg, uv, ssh alias e2e_vid_gen.
set -e
HOST=${MAC_NARR_HOST:-e2e_vid_gen}
WORK=$HOME/longform-mac
VENV=$HOME/.venvs/chatterbox
mkdir -p "$WORK/tools" "$WORK/pipeline" "$WORK/assets" "$HOME/Library/Logs"
if [ ! -x "$VENV/bin/python" ]; then
  uv venv --python 3.11 "$VENV"
fi
# chatterbox + kokoro + narration QA; setuptools<81 keeps perth's watermarker importable; en_core_web_sm for kokoro
VIRTUAL_ENV=$VENV uv pip install -q chatterbox-tts kokoro soundfile faster-whisper num2words pyyaml "setuptools<81" \
  "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
rsync -az "$HOST:/root/longform/tools/mac_worker.py" "$WORK/tools/"
rsync -az "$HOST:/root/longform/pipeline/__init__.py" "$HOST:/root/longform/pipeline/narrate.py" "$WORK/pipeline/"
rsync -az "$HOST:/root/longform/assets/lexicon.yaml" "$WORK/assets/"
PL=$HOME/Library/LaunchAgents/com.shubham.mac-narration.plist
cat > "$PL" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.shubham.mac-narration</string>
  <key>ProgramArguments</key><array><string>$VENV/bin/python</string><string>-u</string><string>$WORK/tools/mac_worker.py</string></array>
  <key>WorkingDirectory</key><string>$WORK</string>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    <key>PYTORCH_ENABLE_MPS_FALLBACK</key><string>1</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>60</integer>
  <key>ProcessType</key><string>Background</string>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/mac-narration.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/mac-narration.log</string>
</dict></plist>
PLIST
launchctl bootout "gui/$(id -u)/com.shubham.mac-narration" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PL"
echo "mac narration worker installed; log: ~/Library/Logs/mac-narration.log"

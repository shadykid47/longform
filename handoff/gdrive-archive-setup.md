# Handoff: Google Drive archive setup (started 9 Dec 2026 on the render server)

For Claude on Shubham's Mac. The render server (`ssh e2e_vid_gen`, repo /root/longform) is short of disk (24 GB free of 94 GB).
Finished videos move to Google Drive with `tools/archive.py` (rclone). See docs/ops/README.md, section "Google Drive archive".

## Done on the server
- rclone v1.60 installed (apt).
- `tools/archive.py` written and tested against a local stand-in remote: push (copy, then `rclone check`, then delete), fetch (one file or a folder), `--all`, render-queue guard, auto.
- Daily network task `archive` (04:00) in ops.yaml: `python tools/archive.py auto`. It exits quietly until the `gdrive:` remote exists.
- CLAUDE.md note: run `fetch` before re-rendering an archived video.

## Blocked on
No Drive login yet. rclone's shared Google login returned `Error 403: rate_limit_exceeded`, so Shubham needs his own OAuth client.

## Step 1 (Shubham, in a browser): create the OAuth client
1. Go to https://console.cloud.google.com/ and create a project, for example `longform-archive`.
2. Open APIs & Services → Library → **Google Drive API** → **Enable** (already done).
3. Open the menu ☰ → APIs & Services → **OAuth consent screen** (it may open as "Google Auth Platform"). If you see **Get started**, fill in:
   - App name `longform-archive`, user support email = your Gmail, Audience **External**, contact email = your Gmail. Tick the agreement, then click **Create**.
4. Sidebar **Audience** → **Publish app** → Confirm. The status must read **In production**. In Testing mode Google expires the login every 7 days, and the nightly archive would quietly stop.
5. Sidebar **Clients** → **+ Create client** → type **Desktop app**, name `rclone` → **Create**. Copy the **Client ID** and **Client secret**.

## Step 2 (Claude on the Mac): authorize and copy the config to the server
The client ID, client secret and token are secrets. Never print them, echo them back in chat, or commit them.

1. `brew install rclone` (if missing).
2. Check whether `~/.config/rclone/rclone.conf` already exists on the Mac with other remotes. If it does, copy only the new `[gdrive]` section in step 4, not the whole file.
3. Create the remote. Shubham's browser opens: pick the account, then on "Google hasn't verified this app" click Advanced → Go to longform-archive → Allow.
   ```
   rclone config create gdrive drive scope drive.file client_id "<CLIENT_ID>" client_secret "<CLIENT_SECRET>"
   ```
   `drive.file` means rclone sees only the files it creates, not the rest of the Drive.
4. Copy the config to the server. The server has no rclone.conf yet.
   ```
   ssh e2e_vid_gen 'mkdir -p /root/.config/rclone && chmod 700 /root/.config/rclone'
   scp ~/.config/rclone/rclone.conf e2e_vid_gen:/root/.config/rclone/rclone.conf
   ssh e2e_vid_gen 'chmod 600 /root/.config/rclone/rclone.conf && rclone lsd gdrive: >/dev/null && echo gdrive OK'
   ```
5. `ssh e2e_vid_gen 'cd /root/longform && .venv/bin/python tools/archive.py status'` should report `remote gdrive:longform: ready`.

## Step 3 (Claude, on the server over ssh): archive the old videos
Shubham approved on 9 Dec: move all old videos, and delete them locally after `rclone check` passes.
Before each push, re-check the render queue: `tools/archive.py` refuses a video with an active job, but look anyway.
Run them one at a time. Each one is a multi-GB upload, so use `run_in_background` or a long timeout.

```
cd /root/longform
.venv/bin/python tools/archive.py push fallen-crowns mongol-test --all
.venv/bin/python tools/archive.py push mark2market test-audio-mix --all
.venv/bin/python tools/archive.py push mark2market pilot-nvidia-cold-open --all
.venv/bin/python tools/archive.py push mark2market nvidia-doc --keep final_iso.mp4
```

- nvidia-doc: `final_iso.mp4` (2.2 GB) stays because the new isometric cut passed the final gate but is not on YouTube yet (state.json `withdrawn_uploads` note). Drop `--keep final_iso.mp4` only if Shubham says to. Once it is uploaded, run `push mark2market nvidia-doc` again to clear it.
- Not now:
  - `ai-startups` (14 GB): a re-render (`q-1209-222003-77b9`) is queued. Auto-archive handles it 3 days after upload.
  - `fallen-crowns/mongol-empire` (5.5 GB): its draft render is running.
  - `radar-*` and `1209-anchor-*`: current work.
- Gap: Fallen Crowns does not record uploads (no `youtube_id` in state.json), so auto never archives FC videos. Archive them manually with `push fallen-crowns <id>` after upload, or make the FC upload flow write `state.json` `youtube_id`.

Afterwards, run `tools/archive.py status` and tell Shubham the free space before and after.

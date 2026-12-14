# API audit screencast: 2 minutes, one take

Use only if Google asks for a screencast (the 9 Dec submission used screenshots and a publish.py PDF). Companion: docs/youtube-api-audit.md.
Reviewers need to see: the OAuth consent screen with both scopes, each scope in use, the privacy page, and how access is revoked.

## Before recording (10 minutes, off camera)
Ask Claude (a session on the server) to prepare, not run publicly:
1. A test film folder named `test-audit` under `channels/mark2market/videos/` with a 10 s `final.mp4`, `thumbnail.jpg`, `captions.srt`, `package.json` (title "API audit test", private, no `publish_at`). `gates.is_test()` lets `test-` ids skip the four gates; `state.approved` is still required, and the owner sets it himself on the dashboard. Claude never sets it.
2. `config.yaml` `youtube.privacy` stays `private`. Do not change it for the demo.
3. Use the Mark2Market channel only. Right before recording, move `token.json` aside (`mv token.json /root/token.json.bak`) so the consent screen appears fresh. Leave `token-fallen-crowns.json` alone: scheduled Shorts need it. Move the backup back if the demo sign-in fails.

Mac windows, in this order, full-screen, no notifications (Do Not Disturb on):
- A. Terminal: `ssh -N -L 8765:localhost:8765 e2e_vid_gen` already running (tab 1) and a second tab on the server in `/root/longform`, font size 18+.
- B. Chrome profile signed in as dhabu.shubham@gmail.com with the Mark2Market brand channel reachable.
- C. YouTube Studio, tab "Content" for Mark2Market.
- D. Tabs: https://shadykid47.github.io/privacy.html and https://myaccount.google.com/permissions
- Recorder: QuickTime Player, File > New Screen Recording, whole screen, mic on.

## Never show
- `.env`, `client_secret.json`, `token*.json` contents, any `cat` of them. Run only the commands below.
- The Google password or 2-step prompt (pause the recording, or crop it out; do not narrate it).
- Dashboard password, Telegram, RunPod or GCP pages, Gmail inbox.
- Brand sign-in of other channels (Fallen Crowns is not part of this demo).

## Shot list (about 2:00)
| Time | Show / click | Say |
|---|---|---|
| 0:00-0:10 | Window D, privacy page, scroll once | "This is Shubham Media Publisher, a private tool I run for my own YouTube channels. This is its privacy policy." |
| 0:10-0:25 | Terminal tab 2: `YT_OAUTH_PORT=8765 .venv/bin/python -c 'from pipeline.stages.publish import _youtube; _youtube("mark2market")'` then copy the printed link | "It signs in with OAuth, desktop flow. The link comes from our server." |
| 0:25-0:55 | Paste link in Chrome B. Pick dhabu.shubham@, then the Mark2Market brand account. Consent screen: pause 3 s on both permissions (upload videos, manage account/videos), click Continue | "I choose my own brand channel. The two scopes are youtube.upload and youtube.force-ssl. Nothing else is requested." |
| 0:55-1:05 | Terminal prints success; run `ls -l token.json` (permissions only) | "The token is saved on our server, readable only by the owner." |
| 1:05-1:15 | Terminal: `.venv/bin/python run.py --video test-audit --stage upload` (use the exact command Claude prepared) | "I approved this test video myself first. Without approval the tool refuses." |
| 1:15-1:30 | Terminal output scrolling: channel check, upload progress, thumbnail, captions | "It checks the token belongs to my channel with channels.list, uploads with videos.insert as private, then sets thumbnail and captions." |
| 1:30-1:50 | Window C, Studio, open the test video: private, thumbnail set, captions English, "Altered content: yes" | "The video is private, has the thumbnail and captions, and is marked as AI generated." |
| 1:50-2:05 | Window D2, myaccount.google.com/permissions, click the app, show "Remove access" (do not click yet) then click it | "I can revoke access at any time here. The tool reads no viewer data and stores no YouTube data." |
| 2:05-2:10 | Terminal: `rm token.json` | "Deleting the token on our server also ends access." |

If it runs to 2:30 that is fine; do not rush the consent screen.

## After recording
1. Studio: delete the `test-audit` video (or leave it private). Restore `token.json` from the backup if you want normal uploads to resume, or sign in again with the same command.
2. Trim in QuickTime, export, upload to YouTube as Unlisted from the Mark2Market channel. Copy the link.
3. Never post the screencast publicly. Hand the link to Google in the form reply.

## Owner steps in order
| # | Step | Min |
|---|---|---|
| 1 | Read Google's last email, if any, and the form status at https://support.google.com/youtube/contact/yt_api_form; note exactly what it asks for | 5 |
| 2 | Confirm the postal address was filled on the 9 Dec submission; if Google asks, type street, city, state, postal code | 3 |
| 3 | Ask Claude to prepare `test-audit` (above); set `state.approved` for it yourself on the dashboard | 5 |
| 4 | Tidy the Mac: DND on, windows A-D, forward the port | 5 |
| 5 | Record the screencast (rehearse once) | 15 |
| 6 | Trim, upload Unlisted, copy link | 10 |
| 7 | Reply to Google (or resubmit) with the link, the use case from docs/youtube-api-audit.md (including playlist calls) and tick the attestations | 10 |
| 8 | Delete the test video, restore `token.json` | 3 |
Total about 55 minutes; steps 1-2 alone are 8 minutes if Google asks nothing about a screencast.

## Code facts this script rests on
- `_youtube()` in pipeline/stages/publish.py: InstalledAppFlow, fixed port `YT_OAUTH_PORT` (default 8765), no browser, wrong-channel token is deleted.
- Scopes: youtube.upload and youtube.force-ssl.
- Calls: channels.list, videos.insert (selfDeclaredMadeForKids false, containsSyntheticMedia true), thumbnails.set, captions.insert, optional playlists.list/insert and playlistItems.insert.
- `upload()` needs `state.approved`; test ids (`test-*`, `pilot-*`, `*-test`) skip the gate check only.
- Verify the exact `run.py` flags with `.venv/bin/python run.py --help` before the take; the stage command above is the intended shape, not tested here.

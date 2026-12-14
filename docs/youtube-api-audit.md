# YouTube API Services audit: draft answers (9 Dec 2026, refreshed 12 Dec 2026)

## Where this stands (checked Sat 12 Dec 2026)
- Form SUBMITTED 9 Dec by Shubham (see Status at the end). No Google reply seen yet (1-4 weeks; earliest answer due about 6 Jan). Check dhabu.shubham@gmail.com, spam too.
- Live test of the lock: Fallen Crowns Short "Ugarit's last letter" (8l0BFrpw8b4) was uploaded tonight by `tools/shorts_upload.py` with `privacyStatus: public`. yt-dlp (no login) says `availability=public`, 0 views (just posted). So API uploads are NOT forced private today. The "locked private" note in docs/server.md was true on 9 Dec or a worst case; treat it as stale until a second upload confirms. The check is cheap: run `yt-dlp --skip-download --print "%(availability)s" <url>` on every API upload for a week.
- Why the audit still matters: Google's rule is that videos uploaded through `videos.insert` by an unverified API project (created after 28 Jul 2020) are locked to private until the project passes the audit (YouTube API Services "Audit and Quota Extension Form" and the "Verify an API project" help page; wording from memory, re-read the live page before quoting it to Google). Google can apply the lock to a project at any time, and a lock would hit scheduled Shorts and long videos silently. The audit is insurance, not a blocker. Priority: low-medium; do not spend more than the owner steps below.
- Public checks 12 Dec: https://shadykid47.github.io/ , /privacy.html , /terms.html all answer HTTP 200. The homepage links `privacy.html` and `terms.html`. The privacy page names YouTube API Services, the Google Privacy Policy, the API Services User Data Policy (Limited Use), scopes youtube.upload and youtube.force-ssl, and revocation at myaccount.google.com/permissions.
- Pending from the owner: postal address (the form field the 9 Dec Status says was left to him; confirm it was filled before submit, see step list in docs/ops/api-audit-screencast.md), the attestations, and the screencast if Google asks for one (9 Dec submission used a PDF of publish.py plus screenshots instead; `exports/api-audit/` is not on the server, so those files are on the Mac).

## Gap found in this refresh: playlist calls missing from the answers below
`pipeline/stages/publish.py` `add_to_playlist()` also calls `playlists.list` (mine=true), `playlists.insert` (public playlist titled by package.json `playlist`) and `playlistItems.insert`, only when package.json has `playlist`. The 9 Dec endpoint list (videos.insert, captions.insert, channels.list, thumbnails.set) and the use-case text omit them. All three work under `youtube.force-ssl`, no new scope. If Google replies, say so up front and add them (text added to the use case below). Extra quota: playlists.list 1 + playlists.insert 50 + playlistItems.insert 50 = about 101 per long video, so a long video is about 2,152 units. `tools/shorts_upload.py` calls only `channels.list` (through `_youtube`) and `videos.insert`: no thumbnail, captions or playlist for Shorts.

Why: until the Google Cloud project passes this audit, every video uploaded through the API is locked private
(see docs/server.md). Passing it lets `pipeline/stages/publish.py` on the render server publish directly.
No quota increase is needed (see "Quota" below), so this is an audit-only request.

Form: "YouTube API Services - Audit and Quota Extension Form", https://support.google.com/youtube/contact/yt_api_form
Shubham submitted it (signed in as dhabu.shubham@gmail.com; the Cloud project itself is owned by marktomarketyt@). Nothing here is submitted by Claude.

Before submitting (all done 9 Dec except where marked; kept for a resubmission or a Google follow-up):
1. Push the updated privacy page (tools/legal-site/privacy.html, edited 9 Dec) to shadykid47/shadykid47.github.io.
   It now links the Google Privacy Policy and says the tool uses YouTube API Services. Reviewers check for both.
2. Fill the address placeholder `<<postal address>>` (OWNER ONLY: the street address is not in the repo and Claude must not invent it).
3. Screencast: only if Google asks for one. Shot list and script: docs/ops/api-audit-screencast.md.

---

## Contact / organisation
- Name: Shubham Dhabu
- Email: dhabu.shubham@gmail.com (project owner). Public contact on the site: marktomarketyt@gmail.com
- Organisation: Shubham Media (individual creator; not a registered company)
- Address: `<<postal address>>`
- Country: India
- Website: https://shadykid47.github.io/
- Privacy policy: https://shadykid47.github.io/privacy.html
- Terms of service: https://shadykid47.github.io/terms.html

## API client
- Google Cloud project ID: postiz-517113
- Project number: 755401698556
- OAuth client: Desktop client in that project (client_secret.json on the render server). Consent screen: External, Production, unverified, 100-user cap.
- Client name: Shubham Media Publisher (in-house)
- Type: internal command-line tool on our own Linux server. No public website, no app store listing, no end users outside the owner.

## Use-case description (paste into the free-text box)
> Shubham Media Publisher is a private, in-house tool that uploads finished documentary videos to YouTube channels owned by one person, Shubham Dhabu. It is not offered to the public and has no users other than the owner.
>
> The channels are Brand Accounts under the owner's Google account: Mark2Market (UCcdaPxu9lfFrutzI-yJW7eg) and Fallen Crowns (UCIzVSu6xupXTanDQgyT9AFw). More of the owner's own channels may be added later; each needs its own OAuth sign-in by the owner.
>
> For each approved video the tool makes these calls:
> 1. channels.list (part=id, mine=true): confirms the token belongs to the intended channel. If it does not, the tool deletes the token and stops.
> 2. videos.insert (part=snippet,status): uploads the video with title, description, tags, category, madeForKids=false and containsSyntheticMedia=true (our narration is AI-generated and we disclose it).
> 3. thumbnails.set: sets the custom thumbnail.
> 4. captions.insert: uploads the English caption file we produce.
> 5. Optional: playlists.list (mine=true), playlists.insert and playlistItems.insert put the video into the channel's series playlist (created public if missing).
>
> Shorts (vertical clips under 3 minutes cut from our films) use channels.list and videos.insert only, with the same disclosures.
>
> The tool reads no data about other channels, viewers or comments. It shows no YouTube data to anyone and stores nothing except the OAuth token for each of the owner's channels, on the owner's server (file mode 600). Nothing is sold, shared or used for advertising.
>
> A human approves every video before it is uploaded. The tool runs at most a few uploads a day per channel.

## Scopes
- `https://www.googleapis.com/auth/youtube.upload`: videos.insert, thumbnails.set
- `https://www.googleapis.com/auth/youtube.force-ssl`: captions.insert (this method does not accept youtube.upload), channels.list, playlists.list/insert, playlistItems.insert

## Does the client display YouTube data / does it have a UI?
No. It is a server-side command-line tool. It shows no YouTube content, ads or metrics to anyone.

## Users
1 (the owner). Internal use only. No commercial distribution of the client. The channels themselves may be monetised through the YouTube Partner Programme.

## Data handling
- Stored: one OAuth refresh/access token per owned channel, on our server only.
- Not stored: any YouTube API data (the channel ID returned by channels.list is compared and discarded).
- Deletion: the owner deletes the token file, or revokes access at https://myaccount.google.com/permissions.
- No API data is refreshed, cached or kept beyond the call.

## Quota
Current default (10,000 units/day) is enough. No extension requested.
Per long video: videos.insert 1,600 + thumbnails.set 50 + captions.insert 400 + channels.list 1 (+ about 101 when a playlist is set) ≈ 2,051-2,152 units.
Planned cadence: Mark2Market 2 long videos + 7 Shorts a week; Fallen Crowns later at a similar or lower rate.
Busiest day (1 long video + 2 Shorts across both channels) ≈ 5,300 units.

## Screencast (attach or link as unlisted)
Full shot list with timings and lines to say: docs/ops/api-audit-screencast.md. Summary: reviewers want to see the OAuth flow and each scope in use. Record about 2 minutes:
1. Terminal on the server: run the sign-in (`_youtube()`), open the Google link, show the consent screen with both scopes, pick the brand account.
2. Show the channel check passing (channels.list).
3. Upload a short private test video with thumbnail and captions (publish.py), then show it in YouTube Studio with the thumbnail, captions and "altered or synthetic content" set.
4. Show https://myaccount.google.com/permissions with the app listed, and the privacy page.

## Risks / likely follow-up questions
- The consent screen is unverified. For an internal tool with one user this is allowed, but reviewers may ask for OAuth app verification of the sensitive scopes. If they do, submit verification from the Cloud console (same privacy page, same screencast).
- Reviewers sometimes ask for a business address or registration. An individual creator is accepted; give the postal address.
- Expect a reply in about 1–4 weeks. Until then, public uploads go through YouTube Studio on the Mac.

## Status (9 Dec 2026, filled in Chrome by Claude, NOT submitted)
- Privacy page fix pushed to shadykid47.github.io (commit via GitHub web editor) and verified live.
- Project number: 755401698556 (from the OAuth client ID). Chrome's dhabu.shubham@ session has no Cloud console access to postiz-517113; the consent screen names the developer as marktomarketyt@gmail.com, so that account owns the project.
- The OAuth consent screen app name is "longform", so the form's API Client Name is "longform (Shubham Media's in-house publisher)" to match. Optional later: rename the consent-screen app (Cloud console as marktomarketyt@ > Google Auth Platform > Branding).
- Form: request type "audit ... additional quota" with "No change / Default quota"; individual; Media and Entertainment; Independent Developer; use cases Video Uploading + Internal Company Tool; OAuth yes; <1,000 requests/day; endpoints videos.insert, captions.insert, channels.list, thumbnails.set; videos.insert 10,000/day with justification "no increase".
- Evidence uploaded, all in exports/api-audit/: privacy-policy-page.png, homepage-privacy-link.png, terms-of-service-page.png, oauth-flow-screenshots.pdf (account chooser, consent, scopes, revocation; captured without granting anything), architecture-diagram.png, user-flow-diagram.png, upload-script-publish-py.pdf (full publish.py, option (a) instead of a screencast). Page screenshots are headless renders with the real URL in a header strip (no real address bar: the Mac blocks screen capture for the terminal).
- Left for Shubham: street address, city, state, postal code; the Section 4 demo-credentials acknowledgment; the 8 Section 7 attestations; Submit.
- SUBMITTED 9 Dec 2026 by Shubham (confirmation page: "Thank you for submitting the YouTube API Services Form"). Reply goes to dhabu.shubham@gmail.com; expect 1–4 weeks. Until approved, API uploads stay locked private: public uploads go through YouTube Studio on the Mac.

## What only the owner can provide
| Item | Why only him |
|---|---|
| Postal address (street, city, state, postal code) | Personal data, not in the repo |
| Section 4 demo-credentials acknowledgment and the 8 Section 7 attestations | Legal statements in his name |
| Recording and uploading the screencast (unlisted YouTube link) | Needs his Mac, his Google sign-in and his face-free screen |
| Pressing Submit, or replying to Google's email | Account owner |
| Brand-channel sign-in during the recording | Google account password and 2-step prompt |
Claude can prepare text, run the dry checks and keep this file current, nothing else.

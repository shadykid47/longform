# YouTube API Services audit: draft answers (9 Dec 2026)

Why: until the Google Cloud project passes this audit, every video uploaded through the API is locked private
(see docs/server.md). Passing it lets `pipeline/stages/publish.py` on the render server publish directly.
No quota increase is needed (see "Quota" below), so this is an audit-only request.

Form: "YouTube API Services - Audit and Quota Extension Form", https://support.google.com/youtube/contact/yt_api_form
Shubham submits it (signed in as dhabu.shubham@gmail.com; the Cloud project itself is owned by marktomarketyt@). Nothing here is submitted by Claude.

Before submitting:
1. Push the updated privacy page (tools/legal-site/privacy.html, edited 9 Dec) to shadykid47/shadykid47.github.io.
   It now links the Google Privacy Policy and says the tool uses YouTube API Services. Reviewers check for both.
2. Fill the address placeholder `<<postal address>>`.
3. Record the screencast described at the end (Claude can script and run the demo part on the server).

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
>
> The tool reads no data about other channels, viewers or comments. It shows no YouTube data to anyone and stores nothing except the OAuth token for each of the owner's channels, on the owner's server (file mode 600). Nothing is sold, shared or used for advertising.
>
> A human approves every video before it is uploaded. The tool runs at most a few uploads a day per channel.

## Scopes
- `https://www.googleapis.com/auth/youtube.upload`: videos.insert, thumbnails.set
- `https://www.googleapis.com/auth/youtube.force-ssl`: captions.insert (this method does not accept youtube.upload), channels.list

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
Per long video: videos.insert 1,600 + thumbnails.set 50 + captions.insert 400 + channels.list 1 ≈ 2,051 units.
Planned cadence: Mark2Market 2 long videos + 7 Shorts a week; Fallen Crowns later at a similar or lower rate.
Busiest day (1 long video + 2 Shorts across both channels) ≈ 5,300 units.

## Screencast (attach or link as unlisted)
Reviewers want to see the OAuth flow and each scope in use. Record about 2 minutes:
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

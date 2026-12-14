# Meta account architecture (Facebook + Instagram), decided 8 Dec 2026

Owner: Shubham Dhabu. Covers all 8 channels in docs/multi-channel-sop.md.

## Shape

```
Shubham's personal Facebook profile  (the ONLY personal profile; real identity, 2FA via authenticator app)
└── Meta Business Portfolio "Shubham Media"  (business.facebook.com)
    ├── People:   Shubham (admin) + one backup admin (trusted person, or skip until one exists)
    ├── System user "pipeline" (Employee role; assets get per-asset access)  → one non-expiring token for Postiz / the pipeline
    ├── Meta app "Shubham Media Publisher" (Business type, owned by the portfolio)
    └── Assets, one pair per channel:
        ├── FB Page "Mark2Market"         ⇄ IG @marktomarketig
        ├── FB Page "Fallen Crowns"       ⇄ IG @fallencrowns
        ├── FB Page "The Inner Lens"      ⇄ IG @theinnerlensyt
        ├── FB Page "Map Logic"           ⇄ IG (pending)
        ├── FB Page "Slow Cosmos"         ⇄ IG (pending)
        ├── FB Page "Paper Trail Files"   ⇄ IG (pending)
        ├── FB Page "Dhanda Decoded"      ⇄ IG (pending)
        └── FB Page "Built Inside"        ⇄ IG (only if channel 7 is confirmed)
```

Rules:
- Never create a second personal Facebook profile per channel. Meta bans fake/duplicate profiles and can take down every Page they admin. Pages are the per-channel identity.
- Each IG account is a Professional account (Business type: needed for the Page link and full insights), linked to its own Page.
- Each IG account keeps its own login email (Gmail alias `marktomarketyt+<channel>@gmail.com`, see docs/channel-branding.md) and its own 2FA. The portfolio gives access; it does not replace the account's own credentials.
- One portfolio is enough for now. Split a channel into its own portfolio only if it is ever sold or handed to a partner.

## Why Pages + Facebook Login (not "Instagram Login")
Instagram's API also works without a Page ("Instagram API with Instagram Login"), but then every account needs its own OAuth token that expires in 60 days. With Pages in one portfolio, one system-user token covers all 8 accounts and does not expire. Pages also let Reels cross-post to Facebook for free reach.

## Meta app
- developers.facebook.com, app type Business, connected to the portfolio.
- Products: Facebook Login for Business, Instagram (Graph API).
- Permissions: `instagram_basic`, `instagram_content_publish`, `instagram_manage_insights`, `instagram_manage_comments`, `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`.
- Only our own assets are used, so Standard access is enough: no App Review needed while every account is in the portfolio.
- Postiz callback URL goes in Valid OAuth Redirect URIs. App ID/secret go in `/root/postiz/.env` (FACEBOOK_APP_ID / FACEBOOK_APP_SECRET), never in git.

## System user token
Portfolio → Users → System users → add "pipeline" (admin) → Assign assets: all Pages (full control) and all IG accounts → Generate token for the app with the permissions above, expiry "Never". Store as `META_SYSTEM_TOKEN` in `.env` on the render server. Per-channel IG user IDs go in each `channels/<id>/channel.yaml` as `instagram_user_id` (IDs are not secret).

## Setup order per new channel (owner does steps 1–3; Claude does 4–6)
1. Create the IG account (phone app; avoid the device-verification limit by spacing sign-ups a day apart or using a second device).
2. Switch it to Professional → Business, category "Education" (Dhanda Decoded: "Media/news company").
3. In the Facebook app or business.facebook.com: create the Page with the channel name, then in the IG account settings link it to that Page. Add both to the "Shubham Media" portfolio.
4. Page: avatar, cover, about, website link to the YouTube channel (from exports/brand/<channel>/).
5. Assign the Page + IG account to the system user; record `instagram_user_id` in channel.yaml.
6. Test with a dry-run container create (no publish) to confirm the token reaches the account.

## Phone handling
- Instagram app: up to 5 accounts per device login. Keep Mark2Market + live channels there; manage the rest from Meta Business Suite (business.facebook.com / Business Suite app), which shows every Page and IG inbox in one place.
- Website links in IG bios can be set from Business Suite or the phone app.

## YouTube side of the same model (decided 9 Dec 2026)
One owner identity per platform; every channel is an asset under it.
- Owner: dhabu.shubham@gmail.com (2FA/passkey). Every channel is a Brand Account under it (limit 100), managed the classic way (opted out of Studio "channel permissions", so Owner roles and channel moves work).
- Fallen Crowns: brand account under dhabu.shubham@, channel UCIzVSu6xupXTanDQgyT9AFw.
- Mark2Market: fresh start on 9 Dec. New channel UCcdaPxu9lfFrutzI-yJW7eg (brand account "Mark2Market" under dhabu.shubham@, primary owner; marktomarketyt@ also Owner), branded with the same banner, avatar, description and Instagram link. Old channel UCVM3CZ57R2v-eB0YITjk1JA (@MarkToMarketYT, 1 subscriber, NVIDIA video) was moved into a brand account under marktomarketyt@ and is being deleted (Shubham's call: the video animation changed anyway). Handle @MarkToMarketYT to be claimed on the new channel once Google releases it; until then the new handle is @Mark2Market-h2l. Server token.json re-signed for the new channel on 9 Dec (Production app: no weekly expiry).
- Server: one OAuth app (project postiz-517113, test users marktomarketyt@, fallencrowns99@, dhabu.shubham@), one token file per channel, each checked against `YT_CHANNEL_IDS` in pipeline/stages/publish.py. After the move, re-sign Mark2Market as dhabu.shubham@ → Mark2Market brand account.
- YouTube API audit submitted 9 Dec (docs/youtube-api-audit.md); until approved, API uploads stay private.
- Token lifetime: app pushed to Production on 9 Dec (unverified, 100-user cap, consent shows an "unverified app" warning). Home/privacy/terms pages: https://shadykid47.github.io/ (repo shadykid47/shadykid47.github.io, source in tools/legal-site/), authorized domain shadykid47.github.io. Tokens issued from now on no longer expire after 7 days. token.json and token-fallen-crowns.json were re-signed under Production on 9 Dec, so neither expires (confirmed by Shubham, 9 Dec).
- fallencrowns99@gmail.com owns no channel; keep only if it is a login email elsewhere (e.g. Instagram).
- Backup: add one backup owner to every brand account and the Meta portfolio.

## Publishing guardrails (unchanged from the SOP)
- Never publish without Shubham's approval per batch.
- Mark every post as AI-generated.
- IG limit: 100 API-published posts per account per 24 h (`content_publishing_limit`, checked 8 Dec); our cadence is far below it.

## Progress
- 8 Dec 2026: no new portfolio allowed (Create button greyed: cap reached), so the empty "harmonicempathy" portfolio (ID 1177271549139136) was renamed "Shubham Media". People: Shubham + his old IG login @harmonicempathy (inactive, his).
- 8 Dec: FB Page "Mark2Market" created in the portfolio (Page ID 1426808203856624, category Media/news company).
- 8 Dec: FB Page "Fallen Crowns" blocked: "You have created too many Pages recently. Please try again later." Retry in 24 h; create the remaining Pages one per day.
- 8 Dec: @marktomarketig (IG ID 17841480337401136, shows as "Mark2Market | Money Docs") added to the portfolio and connected to the Mark2Market Page.
- 8 Dec: Meta developer account registered (verified by card; phone +91… is attached to another Meta account). App "Shubham Media Publisher" created, App ID 1939795967188941, linked to Shubham Media, unpublished (dev mode). Use cases: Instagram API (Unified login, system-user token) + Manage everything on your Page. Permissions ready for testing: instagram_basic, instagram_content_publish, instagram_manage_comments, instagram_manage_insights, pages_show_list, pages_read_engagement, business_management, public_profile.
- 8 Dec: system user "pipeline" (ID 61597282503585, Employee role) created. Assigned: Mark2Market Page + @marktomarketig (Content, Community activity, Insights; no Ads/Messages/Revenue) and the app (Develop app). Token: owner generates and puts it in /root/longform/.env as META_SYSTEM_TOKEN.
- 8 Dec: META_SYSTEM_TOKEN saved on the render server. Verified read-only from the server: token is system user "pipeline" (FB user 122099399775576083); sees Page Mark2Market 1426808203856624 → IG @marktomarketig 17841480337401136; publish quota 0/100 per 24 h. Granted: instagram_basic, instagram_content_publish, instagram_manage_comments, instagram_manage_insights, instagram_manage_messages, instagram_manage_contents, pages_show_list, pages_read_engagement, pages_manage_posts, business_management, public_profile.
- 9 Dec: FB Page "Fallen Crowns" created in the portfolio (Page ID 1525729390620348, category Education). Shubham accepted Meta Commercial Terms for the portfolio. "pipeline" assigned (Content, Community activity, Insights). Render server .env: FC_PAGE_ID and FC_META_TOKEN (= META_SYSTEM_TOKEN) added; token verified read-only, sees the Page.
- 9 Dec: @fallencrowns (IG ID 17841474766079344, "Fallen Crowns | Empire History") added to the portfolio, assigned to "pipeline" (Content, Community activity, Insights) and connected to the Fallen Crowns Page (IG messages in Page Inbox: on). FC_IG_ID set on the server. Verified from the server: token sees Page → IG @fallencrowns; publish quota 0/100 per 24 h.
- 9 Dec: Mark2Market Page branded: placeholder "M" avatar replaced with channels/mark2market/brand/profile_1080.png, cover channels/mark2market/brand/fb_cover_1640x624.jpg (cropped from the YouTube banner), link to youtube.com/@MarkToMarketYT. About text kept.
- 9 Dec: Fallen Crowns Page branded: avatar (brand/out/avatar_1080.jpg), cover (brand/out/fb_cover_1640x624.jpg, cropped from the YouTube banner so the wordmark survives the mobile crop), bio, link to youtube.com/@FallenCrownsYT. Setup steps 1–6 done for Fallen Crowns (step 6 = read-only check; no dry-run container yet).
- 9 Dec: setup step 6 done for both channels. Dry-run IG Reel containers created from the server and reached FINISHED, nothing published: Mark2Market 17872611354677914 (queue item nvidia-s1-30days), Fallen Crowns 17896561428492203 (5 s synthetic test clip). Both expire unused after 24 h.
- 9 Dec: Mark2Market Page `website` checked via Graph API: already https://www.youtube.com/channel/UCcdaPxu9lfFrutzI-yJW7eg (new channel). Editing Page fields through the API needs `pages_manage_metadata`, which the "pipeline" token does not have; edit in the UI. `instagram_user_id` and `facebook_page_id` recorded in channels/mark2market/channel.yaml.
- 9 Dec: YouTube checks from the server: Mark2Market token.json works (UCcdaPxu9lfFrutzI-yJW7eg, @mark2market-h2l), but longUploadsStatus is "eligible", not "allowed": verify the channel at youtube.com/verify before the 35–40 min upload. token-fallen-crowns.json was missing; re-signed the same day (13:36 IST) and both channels now show longUploadsStatus "allowed" from the server.
- 9 Dec: Mark2Market ownership checked: Brand Account 110116984440738795309 → Primary owner dhabu.shubham@, Owner marktomarketyt@ ("shubham dhabu"). API: new channel UCcdaPxu9lfFrutzI-yJW7eg "Mark2Market", handle @mark2market-h2l, 0 videos; old channel UCVM3CZ57R2v-eB0YITjk1JA no longer returned (deleted); handle @MarkToMarketYT not assigned to any channel yet (Google holds a deleted channel's handle for a while). Claim it on the new channel at youtube.com/handle once released. IG/FB bios that link to youtube.com/@MarkToMarketYT are dead until then.
- 9 Dec: Mark2Market handle changed to @mark2market-yt (youtube.com/@mark2market-yt); @MarkToMarketYT dropped. Updated: channel.yaml, docs/multi-channel-sop.md, the 4 queued Reel captions (social/queue.json), the carousel footer (make_carousel.py, slides re-rendered). Old @Mark2Market-h2l URL keeps redirecting.
- 9 Dec: @marktomarketig bio updated to "YouTube: @mark2market-yt" (web, verified via Graph API). Bio website link still empty: phone app only.
- 9 Dec: IG website links set by Shubham (phone app), verified via Graph API: @marktomarketig → youtube.com/@mark2market-yt, @fallencrowns → youtube.com/@FallenCrownsYT.
- 9 Dec: Fallen Crowns ownership checked: Brand Account 109259752408249281854 under dhabu.shubham@, but it uses YouTube Studio "channel permissions" (NOT opted out, unlike Mark2Market): Studio > Settings > Permissions lists one user, dhabu.shubham@ (Owner). No backup owner yet. Handle @FallenCrownsYT, FB Page link and IG link all match.
- 14 Dec: FB Page "Built Inside" created from Shubham's profile (Page ID 1447842325089257, facebook.com/builtinsideyt, Creator Page, category Education), avatar and cover from channels/built-inside/brand/out/. Added to Shubham Media, then connected to @builtinsideig (IG ID 17841424522829122, Creator, owned by Shubham Media; IG messages in Page Inbox: on). Note: the Page's first link attempt offered a different portfolio ("shadykid"); cancelled and added the Page to Shubham Media first. Then "pipeline" assigned to the Page and @builtinsideig (Content, Community activity, Insights). Render server .env: BI_PAGE_ID, BI_IG_ID, BI_META_TOKEN (= META_SYSTEM_TOKEN; backup .env.bak-bi). Verified from the server: token sees Page → IG @builtinsideig; publish quota 0/100 per 24 h. Checked the same day: Business Settings shows @fallencrowns under "pipeline" as "Nothing assigned yet", but that is cosmetic. Publishing goes through the Page: the token has CREATE_CONTENT, MODERATE, ANALYZE on all 3 Pages, and @fallencrowns posted Reels via the API on 12, 13 and 14 Dec (quota usage 2 on 14 Dec).

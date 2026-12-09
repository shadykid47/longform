# Growth playbook: every format, every platform (decided 9 Dec 2026)

Owner: Shubham Dhabu. Applies to every live channel; Mark2Market first. Code: tools/research/ (radar, metrics),
pipeline/shorts.py (Shorts manifest), tools/distribution.py, tools/carousel.py, tools/social/publish.py.

## Why now: the YouTube Partner Program sprint (to 31 Jan 2027)
From 1 Feb 2027 new YPP applicants need 8,000 public watch hours in 365 days (now 4,000) or 20M Shorts views in 90 days
(now 10M); 1,000 subscribers either way (YouTube blog, 10 Aug 2026). Applications in by 31 Jan are reviewed against the
old bar (per a YouTube partner-support firm, not YouTube itself). Shubham chose to **sprint**: maximum Shorts volume
and long-form watch time until 31 Jan, then review. A miss still counts: every hour and subscriber carries toward 8,000.

Pace from 9 Dec (53 days): 1,000 subs ≈ 19/day, AND 4,000 h ≈ 75 h/day (≈ 410 long views/day at ~11 min each)
OR 10M Shorts views ≈ 190k/day. The 08:30 Telegram digest prints the live pace (`tools/research/metrics.py sprint`).

## What each format is for
| Format | Job | Money | Sprint volume (per live channel) |
|---|---|---|---|
| YouTube long (Mon + Thu) | Watch hours; highest RPM (finance/business) | Ads after YPP | 2/week |
| YouTube Shorts | Subscribers and discovery; views count toward the 10M | Shorts pool (45% creator share), small | 3/day: 2 cut from longs + 1 radar Short |
| Facebook long | Watch minutes on Facebook, same day as YouTube | FB Content Monetization (invite-only; request in the Page's Professional dashboard) | every long video |
| IG + FB Reels | Reach; the same vertical files as the Shorts | FB Content Monetization; IG Gifts from 500 followers | best 1–2 Shorts a day |
| IG carousel / FB photo | Saves, shares, follows; charts from the video as slides | none directly | 1 per long video (`tools/carousel.py`) |
| Pinned comment, end screen, playlist | Turn Shorts viewers into long-video viewers | indirect | every upload |

Off-platform revenue (newsletter, affiliate, sponsorship): not now (decided 9 Dec).

## One master render feeds everything
After the final gate, `tools/distribution.py <slug> <id> --write` writes `videos/<id>/distribution.json`
and adds unapproved queue entries: Facebook long (same slot as YouTube), a Reel an hour after each scheduled Short, and the
carousel 2 days after release. The `studio_checklist` lists what stays manual in YouTube Studio: end screen, Test & Compare
with the 3 `thumbnail_variants`, pinning `pinned_comment`, and Related video on every Short. Every entry still needs
Shubham's approval to post.

## Finding what's trending (the radar)
`tools/research/radar.py --channel <slug> [--quick]`, scheduled daily 07:30 (quick: news pegs) and Sundays (deep:
competitor outliers + how crowded each topic is). Sources, all public and read-only:
- Competitor uploads via yt-dlp: each video's views ÷ that channel's median = **outlier multiple** (≥ 2× is a signal; the
  topic and angle worked, not just the channel's size).
- YouTube autocomplete: what people type, and the exact phrasing for titles.
- Wikipedia pageviews: a spike against the 6-week median means timely; steady high means evergreen.
- Google Trends daily searches (US, IN), Google News headlines, Hacker News front page, filtered to the channel's keywords.
- YouTube top-10 search per candidate: how many strong long videos already exist (fewer = a gap).
Reddit blocks automated readers, so it's not used. Inputs live in each channel.yaml `research:` block.
Output: `channels/<slug>/research/latest.md` (deep) and `latest-quick.md` (daily).

How it's used:
- **Long videos:** topic proposals (daily run, dashboard New video) cite radar numbers in `why_now` and `sources`. Mix: 1
  evergreen (outlier-proven topic, in the channel's own angle) + 1 news-pegged per week. Never copy a title or script.
- **Radar Shorts:** each day the best niche-fitting timely item becomes one 45–60 s Short (`docs/ops/shorts-batch-prompt.md`).
  It also tests a topic: a radar Short that beats the channel's Short median by 3× is a candidate for a long video.
- **Learnings:** the Sunday analytics review writes `channels/<slug>/ops/learnings.md` (CTR, retention cliffs, hooks
  that worked); topic proposals and packages read it.

## Shorts rules (YouTube's July 2026 policy is strict on repetitive, templated content)
- Every Short has its own hook, title and on-screen text; no two share a hook. One idea, 25–55 s, hook readable in second one.
- Cuts come from the channel's own long videos, and radar Shorts get their own script and render. Never reupload others' clips.
- Finance channels: narration only, no AI presenter or persona, no buy/sell advice, no distress bait.
- Each Short links its long video (Studio Related video; the description link once the long video is public).
- Shubham approves every Short on the dashboard (Telegram pings him once per batch). Approval is never automatic.

## Daily rhythm (IST, tools/ops.py; see docs/ops/README.md)
Everything below is visible at https://dash.216-48-183-238.sslip.io, rebuilt every 15 min.

07:00 metrics · 07:30 radar (quick) · 08:30 digest with sprint pace → Shubham approves the Shorts batch (~10 min) ·
Claude uploads approved Shorts in Studio with scheduled times (until the API audit passes) · 19:00 Shorts batch renders
tomorrow's 3 · 21:07 daily run (long videos, packaging, distribution) · Sundays: deep radar, analytics review, disk report.

## Shubham's one-time steps
1. Submit the YouTube API audit (docs/youtube-api-audit.md). Until it passes, every Short is uploaded by hand in Studio.
2. Read-only analytics sign-in: `python tools/research/metrics.py auth mark2market` (forward port 8765 from the Mac).
   Without it the digest can't see watch hours.
3. Move the OAuth app to Production (also ends the 7-day token expiry).
4. Facebook: request Content Monetization in the Page's Professional dashboard. Instagram: turn on Gifts at 500 followers.
5. Meta token: add `read_insights` and `instagram_manage_insights` for per-post insights (follower counts already work).

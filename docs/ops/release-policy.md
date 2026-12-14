# Release policy: when, how often, in what order (12 Dec 2026)

Owner decision (Shubham, Telegram, 12 Dec 2026): the operator schedules and uploads approved Shorts and approved long films, and picks when and what. Approval stays his, on the dashboard. This file is the rule set. Tools read the `release:` block at the end; the rest is the reasoning.

Hard rules, always:
- Schedule or post only what has `approved == True` (Shorts: approved in the manifest; films: gate "final"). Never approve, never post "to test timing".
- Times below are IST. US/UK clocks move: US Eastern is IST minus 10:30 in winter (EST) and minus 9:30 from 14 Mar 2027 (EDT); UK is minus 5:30 (GMT) and minus 4:30 from 28 Mar 2027 (BST). A tool should store the slot in the audience's local time and convert, or this file must be revisited at the clock changes.

## 1. What the evidence says (and how much to trust it)

- Timing studies disagree and rarely isolate US viewers. YouTube: SocialPilot (301k videos) puts the best Shorts window at Friday 16:00-19:00 and the worst at 03:00-07:00; vidIQ (40M videos) says the exact upload hour barely moves 30-day views and suggests 14:00-16:00 ET as a default for a US audience; Descript's 2026 guide says Sunday 14:00-16:00 ET; Buffer's 2026 study (1.8M videos) favours Friday evening. Instagram: Buffer (9.6M posts, Jan 2024-Dec 2025) says Sunday 20:00-22:00; Metricool (24M posts, 2026) says about 20:00 on most days; HubSpot says 09:00-12:00 with Friday best; a Later Reels study (975k) says around midnight. These are mostly vendor blogs, not platform statements.
- Common ground: afternoon to evening in the viewer's local time, with Friday, the weekend and Tuesday-Wednesday mentioned most. Almost every source says consistency beats the perfect hour and to test on your own audience.
- Shorts are tested on a small audience first, then widened or cut depending on watched-vs-swiped (vidIQ explainer; secondary, YouTube does not publish thresholds). Old guidance that the first 48 h decide a normal video does not hold for Shorts, which can find viewers days later.
- Conclusion for us: with 0-5 followers on every account (metrics.jsonl, 12 Dec) timing is a small effect next to hook, topic and consistency. Use sensible defaults, spread across two windows, and measure. Do not agonise over the hour.
- No source found on premiere vs normal upload for small channels; no official YouTube figure. Treat "no premiere" as a judgement, not a finding.

## 2. Slots (YouTube Shorts)

Audience: US first, UK second, India third. Two windows cover them: Window A = 20:00 IST (15:00 GMT, 10:00 ET: UK afternoon, US morning, India evening). Window B = 01:30 IST next day (20:00 GMT, 15:00 ET: UK evening, US afternoon, matches the 14:00-16:00 ET and Friday-evening evidence).

- Fallen Crowns, 2 a day: A 20:00 and B 01:30 IST. Gap 5.5 h. Minimum gap between any two of our Shorts on one channel: 4 h.
- Mark2Market, 1 a day: weekday 19:00 IST (13:30 GMT, 08:30 ET: UK lunch, US pre-market and commute, which fits a finance and AI audience). Weekend: 01:30 IST (the B window), because the business audience reads in the evening, not in the morning, on weekends.
- First 4 weeks: alternate. FC puts its stronger Short in A on even days and in B on odd days. M2M uses 19:00 on odd days and 01:30 on even days. That gives a free A/B without extra posts.
- Weekends are not skipped. Shorts reach people through the feed, not through subscribers, and Fri-Sun looked at least as good in the studies.
- Upload mechanics are unchanged: `tools/shorts_upload.py` uploads private up to 24 h ahead with `publishAt`; the 01:30 slot is therefore uploaded about 02:00-03:00 the day before and nobody has to be awake.

## 3. Instagram and Facebook Reels

- Same Short, same day. Post the Reel 30 minutes after the YouTube public time (A 20:30, B 02:00, M2M 19:30). Reason: the three platforms do not share a feed, so there is no cannibalising, and the delay keeps one clean first-hour signal per platform. Do not stretch it to hours; our IG/FB followers are 0-5, so a "follower active time" does not exist yet. Use the 20:00-22:00 IST for IG only if Insights later show Indian followers dominate.
- Use the `_reel` file (no YouTube watermark, no other app's watermark). Caption written for the platform, not pasted from the YouTube description. Keep the AI-disclosure footer (docs/ops/meta-ai-label.md).
- Meta originality: Meta's 2025-2026 rules penalise reposting other creators' work and minor-edit re-uploads. Meta's own statement (creators.facebook.com, "Combating unoriginal content", July 2025) and press coverage say posting the same content across your own Pages and profiles is allowed. Our Reels are our own work, so the same Reel on our own IG and FB accounts is fine. Do not post the same Reel twice to one account, and do not post a Short from one channel on the other channel's accounts. (Secondary sources read; the Meta page text was not verified line by line.)
- YouTube: the July 2025 "inauthentic content" rule, reworded in July 2026 as "Generic or repetitive content" (YouTube help 1311392; Tubefilter 13 Jul 2026; TechCrunch 20 Jul 2026), targets template-made, near-identical videos, and removal of monetisation applies to the whole channel. So variety (section 4) is policy, not taste.

## 4. What goes first

Pick the next slot's Short by this order. First rule that decides wins.
1. Timeliness. A Short with a news peg goes in the next free slot; the peg dies in days. Peg window: news = 3 days after the event, scheduled releases (film, anniversary) = 3 days before to 2 days after. Past the window, it becomes an evergreen Short and loses priority.
2. Film tie. A Short that teases a film goes 1-3 days before the film, never earlier (viewers forget) and never after (it wastes the surprise). After the film is public, the Short gets the film link (pinned comment and description) and may be re-scheduled once.
3. Strength. Hook in the first 2 s, topic demand (radar score, trends), then narration quality. Strongest in window A on its day and in B otherwise is a coin flip; the A/B alternation in section 2 settles it.
4. Variety. Not two in a row with the same hook shape (question, number, "the day X", quote) or the same look/insert style, and not the same era or region back to back. Two Shorts on one topic never share a day.
5. Age in the approved queue: oldest first.

Applied to today's approved queue:
- Mark2Market: `deepseek-250b` first, next free slot: the 10 Dec IPO peg is the oldest. Target Sun 13 Dec 01:30 IST at the earliest, Mon 14 Dec 19:00 IST at the latest; after that it is not a news Short.
- Fallen Crowns: `qin-15-years` first (Terracotta Army show in Canberra since 9-11 Dec; a Qin film is planned). Then alternate eras: `alexander-hyphasis` (ancient) / `partition-border-poland` (modern) / `thirty-years-window` / `vienna-1683`, none with a peg, so order by hook strength after a hook-shape check. The Dune Short (peg: Dune Part Three opens Fri 18 Dec) takes a slot on 16-18 Dec once rebuilt and approved; if it is not approved by Thu 17 Dec, drop the peg and treat it as evergreen.

## 5. Long films

- Day: Friday, the first film Fri 18 Dec. Fri evening in the US starts the weekend watch window, and the studies lean to Fri-Sun.
- Time: Fri 15:00 ET / 20:00 GMT = Sat 01:30 IST (B window) is my recommendation. The current `calendar.json` says 20:30 IST (10:00 ET, 15:00 GMT), which suits India and the UK afternoon but is a US morning slot. This is a change to Shubham's plan; calendar.json is not edited here and stays as it is until he agrees. If he wants it kept, keep 20:30 IST.
- Premiere: no. A premiere helps when a subscriber base waits in chat; at 0 subscribers it only delays indexing. Publish normally with `publishAt`.
- Before: the teaser Short (1-3 days earlier). End screen on every film: next film or the channel's best Short-to-film path, subscribe, 20 s.
- First 24-48 h: pin a comment (a question about the film plus chapter link) within the first hour, reply to every comment for 48 h (comments task already runs at 18:20), and post one community post/IG story if available. Do not re-upload or re-title in the first 48 h except for a plain error.
- Shorts around a film: no film Short on the film's own day in the same 4 h; one Short from the film's cut-down 1-3 h after release at the earliest, linking it; one Short per day for the next 3 days that points to it (different scene each time, never the same cut). On the film day the other Short slot goes to a different topic.
- M2M film 1 (Thu 24 Dec) follows the same pattern, with 19:00 IST as its time (08:30 ET Thu): US morning for a business audience. Christmas Eve is a weak day for business viewing, and the whole US week is soft until 2 Jan; consider moving to Tue 22 Dec or Tue 5 Jan (decision for Shubham, flagged, not changed).

## 6. What not to post

- A Short whose film was rejected at any gate, or whose film is not yet fixed, if the Short mentions or links to it. Radar (stand-alone) Shorts are fine.
- A peg past its window (section 4.1), unless the Short stands without the peg.
- Two Shorts on one topic in a day, or the same hook shape twice in a row on a channel.
- Anything not approved, anything with a failed lint (`tools/direction.py`), anything with a media or fact flag in review notes.
- A Short posted to a platform the plan did not name.
- If a platform shows a limited-reach or inauthentic-content notice, pause that channel's Shorts for 48 h and tell Shubham.

## 7. Learning from our own numbers

What to measure (`tools/research/metrics.py`, per video after 48 h and 7 d; at present only public numbers exist because there is no analytics token for either channel, so run `auth <slug>` first, that is the first thing to unlock):
- Per Short: views at 48 h and 7 d, viewed vs swiped away, average view duration percent, subscribers gained, slot (A/B), weekday, hook shape, topic age at post.
- Per film: impressions, CTR, average view duration, 24 h and 7 d views, share of views from Shorts.
- Per platform: IG and FB reach and followers per Reel.

When to change a slot:
- Do not change anything for 4 weeks or about 14 Shorts per window per channel, whichever is later. Before that the numbers are noise.
- Then compare median 7-day views per slot, same hook-strength mix. Move a slot only if one window is at least 1.5x the other over 10+ Shorts each; move by 1.5-2 h toward it and re-test. Otherwise keep the slot.
- Also read YouTube Studio's "When your viewers are on YouTube" once there is data, and the IG/FB active-times panel once an account passes 100 followers. Whichever shows US/UK, follow it over the studies above.
- Review on the Sunday `analytics` task and write the decision in the reports, with the numbers.

## release block (read by tools)

```yaml
release:
  tz_audience: {us: America/New_York, uk: Europe/London, in: Asia/Kolkata}
  min_gap_hours: 4
  social_delay_minutes: 30           # IG/FB Reel after the YouTube public time
  ab_weeks: 4                        # alternate windows A/B before changing anything
  min_samples_per_window: 10
  peg_window_days: {news_after: 3, scheduled_before: 3, scheduled_after: 2}
  teaser_days_before_film: [1, 3]
  channels:
    fallen-crowns:
      shorts_per_day: 2
      slots_ist: ["20:00", "01:30"]      # A, B (B is next calendar day IST)
      film: {weekday: fri, time_ist: "01:30", next_day: true, premiere: false}   # Fri 15:00 ET; calendar.json still says 20:30
    mark2market:
      shorts_per_day: 1
      slots_ist: {weekday: "19:00", weekend: "01:30"}
      film: {weekday: thu, time_ist: "19:00", premiere: false}
```

Sources (read 12 Dec 2026): Buffer YouTube study (buffer.com/resources/best-time-to-post-on-youtube), Buffer Instagram study (buffer.com/resources/when-is-the-best-time-to-post-on-instagram), SocialPilot (socialpilot.co/insights/best-time-to-post-on-youtube), vidIQ (vidiq.com/blog/post/best-time-publish-video-youtube; vidiq.com/blog/post/how-youtube-shorts-work), Metricool (metricool.com/best-time-to-post-instagram), HubSpot (blog.hubspot.com/marketing/instagram-best-time-post), Meta (creators.facebook.com/blog/combating-unoriginal-content), YouTube help (support.google.com/youtube/answer/1311392), Tubefilter 13 Jul 2026, TechCrunch 20 Jul 2026.

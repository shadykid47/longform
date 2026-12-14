# Income plan: Fallen Crowns and Mark2Market

13 weeks: Sat 12 Dec 2026 to Sun 14 Mar 2027. Owner: Shubham. Written 12 Dec by Claude as head of strategy. It draws on six research briefs (11-12 Dec) and two competing drafts.

How to read the sources:
- Official pages are linked inline.
- [history brief], [finance brief], [economics brief], [meta brief], [rules brief] and [ops audit] are the research files of 11-12 Dec 2026. Their view counts come from yt-dlp on those days.
- File paths are in /root/longform.
- Every probability is my judgment from that evidence. Nobody has measured these odds.

## 1. Honest outlook

**Where we start (12 Dec, 00:25 IST)**
- Neither channel has a public long video.
- Fallen Crowns (FC) has one public Short, "Ugarit's last letter". It had 0 views about 4 hours after going live (yt-dlp).
- Every production run is off: both daily runs and both Shorts batches (`tools/ops.py list`).
- RunPod has $5.84 left. Narration stops at zero, and by rule nothing falls back.
- FC's playbook was approved on 11 Dec (channels/fallen-crowns/bible/approved.json). Mark2Market's (M2M) is not.

**What pays**
- Only YouTube ads, through the YouTube Partner Programme (YPP), can reach tens of thousands of rupees a month here.
- Today YPP needs 1,000 subscribers plus 4,000 public long-form watch hours in 12 months, or 10M Shorts views in 90 days ([YouTube Help 72851](https://support.google.com/youtube/answer/72851)).
- From 1 Feb 2027, new applicants need 8,000 hours or 20M Shorts views ([YouTube Help 12843009](https://support.google.com/youtube/answer/12843009)).
- Neither page says how an application still in review on 1 Feb is judged. A review takes "about 1 month". So we plan on 8,000 hours and treat the 31 Jan window as a bonus.
- Watch hours from the Shorts feed and from ad campaigns do not count ([YouTube Help 72851](https://support.google.com/youtube/answer/72851)). Paying for views cannot buy eligibility.
- Shorts, Instagram and Facebook pay little or nothing at our size (section 3).

**Odds (my judgment)**

| Event | Chance |
|---|---|
| Any income at all by 31 Jan | about 50% with book links; 10-15% without |
| A channel has 1,000 subscribers and 4,000 hours by 31 Jan | about 10% |
| YouTube ads switched on by 14 Mar | 5-10% (about 1 in 15) |
| A Facebook monetization invite by 14 Mar | about 20% |
| More than INR 5,000 earned in total by 14 Mar | 10-15% |
| YouTube ads by 30 Jun 2027, if funding continues at about INR 14,500 a month | about 25% |

**Most likely result on 14 Mar**
- No ad income yet.
- FC at 1,500-3,000 public watch hours and 400-900 subscribers. M2M lower.
- Under INR 2,000 earned in total, from book links and perhaps a small Facebook invite.
- About INR 43,000 spent over the 13 weeks.
- At that pace FC reaches 8,000 hours around May-July 2027. That is after the 2-3 months you planned to fund.

**What changes the picture: one film that breaks out**
- A 25-minute film watched for 7.5 minutes on average earns 1 watch hour per 8 views. So 4,000 hours is about 32,000 views, and 8,000 hours is about 64,000.
- New history channels usually look like [Forgotten Empires](https://www.youtube.com/channel/UChw06OAHNwyZ_-tR-KzEAZg): 16 videos, a median of 953 views, and one film at 653,000 (checked 12 Dec).
- This plan takes as many good shots at that film as one owner can approve. It keeps every hour counting toward 8,000. It spends as little as possible while it tries.

## 2. How this plan was chosen

Two strategists drafted plans from the same research.
- **Draft A, "YouTube first"**: FC sprints at 2 films a week. M2M makes 1 lean film a week. Instagram and Facebook only re-post.
- **Draft B, "Fastest cash"**: 1 film a week per channel, compilations, affiliate links from day one, and a cost cut.

| Test | Draft A | Draft B | Better |
|---|---|---|---|
| Expected income by month 3 | mid case about INR 1,700; more upside (about 24 FC films) | mid case about INR 3,500 (links); 13 FC films | Tie. Both small. A's upside matters more. |
| Speed to first income | links optional | book links from film 1 | B |
| Odds of YPP | about twice the FC films before 31 Jan | half the shots | A |
| Policy risk | 3 films and 21 Shorts a week in one look | lower volume | B, unless A keeps a variety log |
| Owner time | 4.5 h claimed; I estimate 4.5-5.5 h | about 4 h | B |
| Cost | about INR 15,000 a month | about INR 14,000 | Tie |

**Verdict: A's spine, B's best ideas.**
- From A: FC is the sprint channel while the 4,000-hour bar lasts. A film published in December earns hours all through January, so early films count most. More films also mean more shots at the breakout every path needs.
- From B: series playlists, so each film feeds the next. The first compilation in January, not February. A yes/no decision on book links. Honest cash timing. Planning for the end of the GCP trial. A fixed order of what to drop when a week overflows.
- New in this plan:
  - The second weekly FC film must be earned. Film 1 has to pass its gates cleanly first.
  - An image budget. Neither draft counted that Antigravity gives about 50 images a week. Full pace needs 70-90.
  - The FC nightly prompt still says 40-60 minute films (docs/daily-run-prompt-fallen-crowns.md, step 4). Claude fixes it before the runs restart.

## 3. Where money can come from, and when

| # | Source | What unlocks it | Earliest | Size in this window | Chance by 14 Mar |
|---|---|---|---|---|---|
| 1 | YouTube ads | YPP (section 1). AdSense pays the month after. | late Feb, only if a film breaks out by early Jan | roughly INR 20,000-60,000 in March in that case, at $2-6 per 1,000 long-form views ([AIR, 300 channels](https://air.io/en/air-data-findings/how-much-does-youtube-really-pay-in-2026-real-rpm-data-from-300-channels)) | 5-10% |
| 2 | Amazon book links on FC | Your yes (D3), then sign-up. Amazon wants 3 sales within 180 days ([Amazon help](https://affiliate-program.amazon.com/help/node/topic/G7MJTPEP9NC3YKMG)). | late Dec | INR 0-500 a month. A book sale pays about $1 [economics brief]. | about 50% for a first sale by 31 Jan |
| 3 | Facebook Content Monetization | An invite from Meta. No thresholds or countries are published ([Meta](https://creators.facebook.com/tools/facebook-content-monetization)). | unknown | INR 1-15 per 1,000 views, unofficial ([blog estimate](https://www.lilachbullock.com/facebook-reels-100k-views-money-india/)) | about 20% for an invite |
| 4 | A small sponsor | about 1,000 subscribers and steady views. Deals under 10k subscribers pay $50-300 ([1of10](https://www.1of10.com/blog/youtube-sponsorship-rates/)). | March at the earliest | INR 0-15,000 | under 5% |
| 5 | Instagram Gifts, Facebook Stars | 500 followers. A Star pays $0.01 ([hypee](https://www.hypee.co.in/blog/instagram-monetization-rules-india)). | Feb-Mar | tiny | not counted |
| 6 | YouTube fan funding | 500 subscribers + 3,000 hours. It carries no ad share ([YouTube Help 12843009](https://support.google.com/youtube/answer/12843009)). | March at the earliest | tiny | not counted |
| 7 | YouTube Shorts ad pool | 10M Shorts views in 90 days, from 1 Feb ([YouTube Help 12843009](https://support.google.com/youtube/answer/12843009)) | none in window | 0 | about 1-2% |

Not available now:
- Meta's Creator Fast Track needs 100k followers on another platform ([Meta](https://about.fb.com/news/2026/03/creator-fast-track-grow-your-audience-earn-money-on-facebook/)).
- Instagram shares no Reels ad revenue with creators in India [meta brief].
- A Hindi channel pays about INR 40-150 per 1,000 views, against $2-6 for English [economics brief]. The launch gate also applies (docs/multi-channel-sop.md).

Your 9 Dec decision says "affiliate, sponsorship: not now" (docs/growth-playbook.md line 25). It stands unless you change it (D3).

## 4. The plan by phase

### Phase 0: this weekend (Sat 12 - Sun 13 Dec)
- You do the first unlocks (section 7). About 1.5 hours.
- The two rendered FC Shorts go out once approved: "Vienna 1683" and "The only thing that stopped Alexander the Great".
- Claude writes the FC topic packs and the Assyria source ledger. The script starts the hour you approve the topic.

### Phase 1: the old-bar sprint (Mon 14 Dec - Sun 31 Jan)
- **FC film 1: Fri 18 Dec** (Sun 20 if a gate slips). Path: script gate Mon 14, direction pack Tue 15, draft Wed 16, final Thu 17.
- **The second FC slot** (Tue and Fri from week 2) opens only if film 1:
  - passed every gate within 7 days,
  - scored at least 4 of 5 on every scorecard line,
  - took you 75 minutes or less, and
  - had its images covered.
  - Otherwise FC stays at 1 film a week (Fri), and the topic list shifts back.
- **M2M**: playbook approved by Tue 15 Dec. Then 1 thesis film every Thursday from 24 Dec.
- **Shorts**: FC 2 a day from Mon 14 Dec. M2M 1 a day from Wed 16 Dec.
- **Compilation**: Sun 10 Jan (Sun 17 Jan at 1 film a week). "Golden Ages That Broke From Within": An Lushan, Angkor, Rome vs Persia, about 80 minutes. Compilations of 1.5-4 hours hold big audiences elsewhere: [Bedtime & Historian](https://www.youtube.com/channel/UC6LYB8YhQKo2H6EK3q6U6kw) has a median of 60.5k and a 3-hour film at 549k.
- Apply for YPP the day YouTube Studio shows a channel as eligible.

### Phase 2: the 8,000-hour build (Mon 1 Feb - Sun 14 Mar)
- FC keeps 2 films a week if the 10 Jan check passed and your review stays under 5 hours. Otherwise 1.
- M2M goes on only if it passed the 17 Jan check.
- One compilation a month, only if the first held viewers 15+ minutes on average.
- From week 10, one 3-part FC series on the region that did best.
- Decisions on Sun 14 Feb (day 60) and Sun 14 Mar (day 90). See section 12.

### What goes out each week (from week 2)

| Platform | FC | M2M | Time (IST) |
|---|---|---|---|
| YouTube long film | 2 (Tue, Fri), 22-30 min | 1 (Thu), 18-26 min | 20:30 |
| YouTube Shorts | 14 (2 a day); 21 from week 5 if the Shorts checks pass | 7 (1 a day) | FC 18:30 and 23:30; M2M 21:30 |
| Instagram Reels | 7 (the better Short each day) | 7 | 1 hour after the Short |
| Facebook Reels | 7; 14 once the AI label is set automatically | 7 | with Instagram |
| Facebook long video | every film | every film | same slot as YouTube |
| Instagram carousel + Facebook photo post | 1 (maps from a film) | 1 (charts) | Sun / Wed 12:30 |
| Instagram Story with link sticker | 1 per film | 1 per film | publish day |
| YouTube compilation | Sun 10 Jan, then 1 a month if it works | none | Sun 20:30 |

- Times aim at UK afternoon and US morning (13:00-18:00 UTC). Claude moves them once Analytics shows where viewers are.
- 13-week totals at full pace: FC about 25 films, 180 Shorts and 2-3 compilations. M2M about 12 films and 90 Shorts. After quality skips, expect about 20 FC films and 10 M2M films.
- Quality rule: a film that scores under 4 on any scorecard line at the direction gate does not ship that week. Fewer films beat weak ones.

### Calendar (working titles; final titles are picked at the gate)

| Wk | Dates | FC long films | M2M long film | Milestone |
|---|---|---|---|---|
| 1 | 14-20 Dec | Fri 18: Assyria, Nineveh 612 BC | none | M2M playbook Tue 15; Shorts check Sun 20 |
| 2 | 21-27 Dec | Tue 22: An Lushan, 755. Fri 25: Angkor | Thu 24: who is paying for the AI boom | first scorecard Sun 27 |
| 3 | 28 Dec-3 Jan | Tue 29: Rome vs Persia, 602-628. Fri 1: a lesser-known decisive battle | Thu 31: India's IT giants vs AI agents | |
| 4 | 4-10 Jan | Tue 5: Dahomey. Fri 8: Fourth Crusade, 1204 | Thu 7: Nvidia and China's chips | compilation and checkpoint Sun 10 |
| 5 | 11-17 Jan | 2 films: more of what worked | Thu 14: why China gives AI away | M2M checkpoint Sun 17 |
| 6 | 18-24 Jan | 2 films | Thu 21: pensions and the AI bubble | |
| 7 | 25-31 Jan | 2 films | Thu 28: AI data centres, unit economics | go/no-go Mon 25; old bar ends 31 Jan |
| 8 | 1-7 Feb | 2 films (or 1) | 1 film, if continuing | compilation 2 Sun 7, if the first worked |
| 9 | 8-14 Feb | 2 films (or 1) | 1 film | day-60 checkpoint Sun 14; decide GCP |
| 10 | 15-21 Feb | 3-part series begins + 1 film | 1 film | |
| 11 | 22-28 Feb | series part 2 + 1 film | India business case study test (10-13 min, English) | |
| 12 | 1-7 Mar | series part 3 + 1 film | 1 film | GCP trial ends about 9 Mar |
| 13 | 8-14 Mar | 2 films | 1 film | day-90 checkpoint Sun 14 |

### What really limits output
- **Your review time.** About 4.5 hours a week at full pace (section 9). Hard cap: 5 hours.
- **Images.**
  - Antigravity gives about 50 images a week. It resets Mondays about 13:37 IST.
  - Kling has 737 credits left: about 73 images at 10 credits each (checked 12 Dec).
  - Full pace needs 70-90 a week: about 18 per film, plus 3-4 per stand-alone Short.
  - That leaves a gap of 20-40 a week from about week 3.
  - Fixes: a shared plate library per series; Shorts cut from films reuse film plates; and an overflow budget (D7). Without the budget, FC drops to 1 film a week.
- **GPU.** Chatterbox reads 196 s of audio in 115 s on a $0.22/h RTX 3090 (docs/ops/runpod-workers.md). A 25-minute film is about 15 GPU minutes, about $0.06-0.10 with start-up. A Short costs $0.02-0.05. Real production needs about $10-15 a month.
- **Claude Max.** Scripts and claims ledgers run on the strongest model. Shorts, scene files and packaging run on a cheaper model. That keeps nightly runs inside the $100 plan.
- **Renders.** The GCP Spot worker is free until about 9 Mar (docs/ops/gcp-burst-workers.md). After that: the server, or about INR 500-1,500 a month of Spot time.

## 5. Topics first

### Fallen Crowns: subjects people search for, with few strong 20-35 minute films
Source: [history brief], top 6-12 YouTube results per query on 11 Dec. "Few strong" means few films above 500k views at 20-35 minutes.

| Slot | Working title | Evidence |
|---|---|---|
| Fri 18 Dec | The Day the Assyrian Empire Vanished: Nineveh, 612 BC | [Fall of Civilizations](https://www.youtube.com/channel/UCT6Y5JJPKe_JDMivpKgVXew) 22.4M at 3 hours; History Time 2.7M. Small channels' 22-52 minute films: 228 to 16k views. No strong film-length video exists. |
| Tue 22 Dec | The Rebellion That Broke Tang China: An Lushan, 755 | Best direct video about 30k. A nearby Tang siege film: 524k. |
| Fri 25 Dec | Angkor's Last Kings: How the Khmer Empire Ran Dry | Fall of Civilizations 3.7M at 1.6 hours. Kings and Generals only 158k at 26 minutes. |
| Tue 29 Dec | The War That Ended Two Empires: Rome and Persia, 602-628 | Best video 691k; the rest 3.8k-21k. |
| Fri 1 Jan | A lesser-known decisive battle in the HistoryMarche title form (picked from the radar) | [HistoryMarche](https://www.youtube.com/@HistoryMarche): Kars 1745 856k; Königgrätz 2.5M, 7.8x their median. |
| Tue 5 Jan | Dahomey | Best long video 228k. Mansa Musa films (1.4-1.8M) show demand for African kingdoms. |
| Fri 8 Jan | The Fourth Crusade: when crusaders sacked Constantinople, 1204 | Kings and Generals 669k at 29 minutes and 449k at 25 minutes. |
| From week 5 | More of what worked. Candidates: Babylon 539 BC (the empire that destroyed Assyria fell 73 years later; check supply first). Western Zhou 771 BC (check demand first). One "stranger than you think" film in FC's own words. | [Nils History](https://www.youtube.com/channel/UC-CzFjDbVlqH_mHK-oBy45Q)'s formula: 559k-4.1M on a 4-month-old channel. |

- Playlists: "Golden Ages That Broke From Within" (An Lushan, Angkor, Rome vs Persia), compiled on Sun 10 Jan. "Ancient Superpowers" (Assyria, then Babylon). "Crusades" (1204, and more if it works).
- No long films on Bronze Age Collapse, Carthage, 1453, the Aztecs or Mansa Musa. Strong films already own those subjects.

**FC Shorts: four proven shapes** [history brief]
1. Odds in the title. [Kings and Generals](https://www.youtube.com/@KingsandGenerals/shorts): "3,000 vs 60,000" (277k) and "10,000 Nubian Archers" (585k at 169 s).
2. A one-scene reversal. [Epic History](https://www.youtube.com/@EpicHistoryTV/shorts): Xerxes at Salamis (292k at 167 s).
3. A story built on one document, like Ugarit's letter.
4. One surprising fact from each film, linked to that film.
- Test (needs your playbook OK, D5): for 3 weeks, one 100-170 s mini-story and one 28-58 s Short a day. Keep the length that brings more subscribers per 1,000 views. Shorts can run 3 minutes ([YouTube Help 15424877](https://support.google.com/youtube/answer/15424877)).
- Recent Shorts medians are only 44-53k even at the big history channels, and 2.2k at a small one. Shorts bring subscribers, not income.

### Mark2Market: thesis films on the AI-money story
Source: [finance brief].
- Each film argues one claim.
- Neutral AI-narrated "rise and fall" retellings got medians of 5-76 views on the 4 channels measured.
- The new channels that grew fast argue a claim in 10-26 minutes. The Invisible Game reached 60.5k subscribers in about 18 months. TechButMakeItReal reached 93.7k in about 15.

| Slot | Working title | Evidence |
|---|---|---|
| Thu 24 Dec | Who is really paying for the AI boom? Circular deals and AI debt | How Money Works 2.8M. TechButMakeItReal 319k (10.5x its median). Nobody Special 239k. Reuters: "AI debt binge is starting to rattle credit markets" (radar, 11 Dec). |
| Thu 31 Dec | Can India's IT giants survive AI agents? (English; India and global) | Off Angle 441k (23.8x its median). Economics Explained 2.3M. Consulting films 623k-1.57M. |
| Thu 7 Jan | Nvidia, China and the chips it can't sell | ColdFusion 2.9M. TechButMakeItReal 228k. |
| Thu 14 Jan | Why China gives its best AI away free | TechButMakeItReal 347k (11.3x). DeepSeek IPO story: 376 points on Hacker News. |
| Thu 21 Jan | What happens to pensions if the AI bubble bursts? | TechButMakeItReal 375k (12.3x). No big channel has made it. Ask it as a question, never as fear. |
| Thu 28 Jan | The business of AI data centres, as unit economics | Modern MBA's format (Crumbl 2.3M). ColdFusion's data-centre film 1.6M. |

- Claude re-ranks this list every Sunday from the radar. On this beat, timely beats evergreen.
- Never make plain WeWork, Theranos, Enron or FTX retellings.
- Never give stock picks, buy/sell/hold calls or price targets. Never show Indian share data newer than 3 months (SEBI, [Business Today](https://www.businesstoday.in/markets/stocks/story/sebis-clampdown-on-finfluencers-cannot-use-live-stock-market-data-in-educational-content-462704-2025-01-31)).
- **M2M Shorts**: the first sentence is a full claim with a number. 40-60 s. A payoff ending. No call to action. One number worth forwarding to a friend [finance brief].

## 6. Packaging rules

**Every film**
- 3 title-and-thumbnail pairs at the final gate. You pick one. The other two go into YouTube's Test & Compare.
- Description: chapters, sources, and "Narration is AI-generated. Every claim is checked by a person."
- A series playlist, an end screen to the next film, and a pinned question.
- Every Short links to its film in the Related video field.
- A variety log: no two films in a row share a cold-open type, chapter count or insert style. This is our evidence against YouTube's "inauthentic content" rule, which targets templated, mass-produced videos ([YouTube Help 1311392](https://support.google.com/youtube/answer/1311392)).

**Fallen Crowns**
- Main title form: "How One [thing] Destroyed [power]: [Event], [Year]". HistoryMarche's Königgrätz film in this form got 2.5M, 7.8x their median. Use it only where sources support one decisive cause.
- Second form: "The Day [power] Vanished: [place], [year]".
- Playbook limits: 60 characters at most, the hook in the first 40.
- Thumbnails: 2-4 capital words that add a claim the title lacks. Map or painted art on half the frame. No close-up faces, no gore.

**Mark2Market**
- The claim goes in the title and is spoken in the first 20 seconds.
- Calm titles: decline words are fine; capitalised intensifiers are not (D6).
- 8-12 sourced numbers per film, one named person per chapter, and an ending that points to the next film.
- Build M2M's own repeating title pattern. Never copy "(Overdue) Collapse of".

**Trust and labels**
- A fast-growing rival marks half its titles "(No AI)" ([Nils History](https://www.youtube.com/channel/UC-CzFjDbVlqH_mHK-oBy45Q)). We do not hide the AI voice. We show named sources on screen and a sources slide.
- YouTube: the pipeline marks every upload as containing synthetic media. Disclosure does not limit monetization ([YouTube Help 14328491](https://support.google.com/youtube/answer/14328491)).
- Meta: every Reel needs the AI label. A realistic AI voiceover is Meta's own example. Since 2 Dec 2026, unlabelled realistic AI content loses recommendations, and repeat cases can hide the whole profile ([TechCrunch](https://techcrunch.com/2026/12/02/instagram-cracks-down-on-undisclosed-realistic-ai-generated-content/)). The caption disclosure stays on every post.
- Shorts over 60 seconds use only music nobody can claim: our ACE-Step tracks or safelisted Epidemic. A claimed Short over 1 minute is blocked worldwide ([YouTube Help 15424877](https://support.google.com/youtube/answer/15424877)).

## 7. Owner one-time unlocks

| # | What | Min | By | Why |
|---|---|---|---|---|
| 1 | Top up RunPod by $25 (about INR 2,200). Set a $25 monthly auto-top-up cap. | 5 | today | $5.84 left. Every narration stops at zero. |
| 2 | Approve the Vienna and Alexander Shorts. Switch on FC shorts-batch and FC daily. (Claude fixes the nightly prompt first, tonight.) | 10 | Sat 12 | Nothing new is made while they are off. |
| 3 | Approve the FC topics: Assyria, An Lushan, Angkor. | 10 | Sun 13 | Film 1 on Fri 18. |
| 4 | Re-approve the FC playbook with 3 changes: the length text (long-story.md still says 40-60 min; rules.yaml says 20-30), pace 120 to about 140 wpm, and the 3-week Shorts length test. | 15 | Sun 13 | Edits after approval need approval again. |
| 5 | Move the Google OAuth app to Production. Sign in to Analytics for both channels (`python tools/research/metrics.py auth <slug>`, port 8765). | 20 | Sun 13 | Testing tokens expire in 7 days. No Analytics means no feedback. |
| 6 | Answer D1, D3, D7 and D8 (section 8). | 10 | Sun 13 | Sets the pace and the first income. |
| 7 | Approve the M2M playbook with the thesis-film edits. Decide items 2-2e. Confirm the Epidemic safelist or use our generated music. Then switch on M2M shorts-batch and daily. | 30 | Tue 15 | M2M long films are blocked until then. |
| 8 | Facebook: send the Content Monetization interest form on both Pages and check Stars status. Regenerate the Meta token with read_insights and pages_read_user_content. | 25 | Sun 20 | The only path to Meta money; Facebook insights. |
| 9 | Point both Instagram bios and both Facebook Page buttons to the YouTube channels. | 10 | Sun 20 | Turns Reels viewers into watch hours. |
| 10 | YouTube API audit: postal address, push the privacy page, record the 2-minute screencast Claude scripts, submit (docs/youtube-api-audit.md). | 40 | Sun 20 | Unaudited API uploads can be locked to private. |
| 11 | Amazon Associates US and India, if you said yes. Send Claude the tracking IDs. | 30 | Sun 20 | Book links from film 2. |
| 12 | AdSense account and India tax details. | 30 | Sun 3 Jan | Needed the day a channel is eligible. |

Total: about 4 hours, most of it this week.

## 8. Decisions for you (recommendation first)

Answered by Shubham on Telegram, 12 Dec 2026 08:20: **D1 okay, D3 yes, D7 yes, D8 yes** (each as recommended below). D2, D4, D5, D6 and D9 are still open: D2 and D6 sit in the Mark2Market playbook he approves on the dashboard, D4 in the Fallen Crowns playbook proposal.

- **D1. FC pace to 31 Jan.** Recommended: 2 films a week from week 2, earned by film 1. Fall back to 1 a week if your review passes 5 hours twice.
- **D2. M2M format.** Recommended: thesis films of 18-26 minutes, one claim in the title and the first 20 seconds. Not the current 27-40 minute neutral documentaries.
- **D3. Book links (reverses your 9 Dec "not now").** Recommended: yes, Amazon US and India book links on FC only, disclosed. Never finance products. Revisit AI-tool links on M2M at 1,000 subscribers.
- **D4. Narration pace.** Recommended: FC from 120 to about 140 wpm (playbook rule 135-150). M2M from 174 to about 185 wpm (benchmark 168-204).
- **D5. FC Shorts length test.** Recommended: yes, 3 weeks, then keep the winner.
- **D6. M2M Shorts and title rules (2c-2e).** Recommended: Shorts of 40-60 s and 150-185 words; keep the 12-word hook; calm titles with decline words allowed.
- **D7. Image budget.** Recommended: up to INR 1,500 a month, from when Antigravity and the Kling credits run out (about week 3).
- **D8. One-card approvals.** Recommended: one card per Short approves YouTube, Instagram and Facebook together. Claude does Test & Compare and end screens through your Chrome after you approve the package.
- **D9. Funding checkpoints.** Recommended: adopt the dated rules in section 12. Decide what happens to the GCP worker at day 60.

## 9. Owner weekly routine (from week 2)

| When | What | Min |
|---|---|---|
| Daily, 08:30 | Approve tomorrow's Shorts and posts (Shorts upload 24 h ahead). Quick gates: topic picks; direction packs (Mon, Thu); final packages (Mon, Wed, Thu). | 10-15 |
| Sunday | Review session: FC Friday script fact-check (30), M2M script fact-check (25), FC Tuesday draft (15). Read the weekly report and pick that week's test (10). | 80 |
| Wednesday | Review session: next FC Tuesday script fact-check (30), FC Friday draft (15), M2M draft (15). | 60 |
| Publish days (Tue, Thu, Fri) | YouTube Studio: Test & Compare thumbnails, end screen, Related video on the film's Shorts. Claude can do this through your Chrome (D8). | 10 each |
| Total | | about 4.5 h |

- Fact-checks: Claude's claims ledger gives a source and date for every number. Check every [VERIFY] line and the 10 riskiest claims. Never skip this.
- Over 5 hours two weeks in a row? Drop in this order:
  1. M2M Shorts to 4 a week.
  2. M2M films to every other week.
  3. FC's Tuesday film.
  4. Never the fact-check.
- Travel or holidays: approve Shorts 3-4 days ahead in one sitting.
- Decision days (30 min each): Sun 20 Dec, Sun 10 Jan, Sun 17 Jan, Mon 25 Jan, Sun 14 Feb, Sun 14 Mar.

## 10. What Claude does on its own

Production work needs no approval. Every upload, post, gate, spend, playbook change and music approval does.

**Tonight**
- Fix the FC nightly prompt to match the approved playbook: 20-30 minute films, 135-150 wpm, the direction gate, approvals on the dashboard.
- FC topic packs: Assyria, An Lushan, Angkor, plus 2 spares, each with demand and supply evidence.
- The Assyria research and claims ledger, so the script starts the hour the topic is approved.
- Playbook change sheets for both channels, with a one-page sheet for M2M items 2-2e.
- 6 FC Short scripts inside the current 28-58 s rule. They render after the RunPod top-up.
- Move the filler off RunPod. Style samples and sample Shorts stay on the server and GCP.
- Add the RunPod balance and days of runway to the 08:30 digest, with a Telegram notice under $10.

**This week**
- UTF-8 hardening on the RunPod and GCP workers (PYTHONUTF8=1, LC_ALL=C.UTF-8), and a sweep of bare read_text() calls in remote code. The narration fix already runs; commits wait for your OK.
- Doc fixes:
  - growth-playbook.md lines 7-9: the old-bar claim has no official source.
  - multi-channel-sop.md: the Kokoro and 40-60 minute lines.
  - The FC radar: use the Fall of Civilizations channel id (the old handle returns 404).
  - week-plan.md and the M2M calendar: still the pre-wipe NVIDIA plan.
  - After you approve this plan: the growth-playbook sprint numbers.
- Shorts per day set per channel from channel.yaml (FC 2, M2M 1), editable on the dashboard. No channel branching in shared code.
- The one-card approval view (D8).
- Read-only insights: Instagram now, Facebook after the token update.
- The Meta AI label: check the Graph API for a label field, and test standard AI-content metadata inside the file.
- The API audit screencast script and form fields.
- Daily public view counts with yt-dlp until Analytics works. If Ugarit still has about 0 views at 72 hours (Mon 14 Dec, 20:41), flag it.
- A shared plate library per series, and weekly tracking of Antigravity and Kling use.

**For every film**
- Research, script, and claims ledger with [VERIFY] flags.
- Direction pack (FC), narration through the queue, render on the GCP worker.
- 3 title-and-thumbnail pairs, description, chapters, pinned comment, end-screen plan.
- 4-6 Shorts, a carousel, and the Facebook long-video and Reel entries, all queued unapproved.
- Book links, once you say yes and send the IDs.
- A variety-log entry.

**Every week**
- Daily radar, deep radar on Sundays. Each proposal shows how far top competitor videos beat their channel's median, and how many strong videos already sit in YouTube's top 12. A rejected topic is never proposed again.
- Sunday report in reports/: output, views, hours, subscribers, pace against section 12, spend, next week, any money request. One Telegram line with the dashboard link.
- Draft comment replies for your approval.
- Watch for a YPP "eligible" readout and Meta invites, and tell you the same day.

**Never**: approve a gate, post anything unapproved, spend money, use Kokoro, change a playbook without approval, approve music, or run agy with --dangerously-skip-permissions.

## 11. Budget and costs

At about INR 88 to the dollar (check your card statement).

| Item | Per month now | In this plan | Note |
|---|---|---|---|
| Claude Max | INR 8,800 ($100) | 8,800 | writes every script, Short and package |
| Render server | 3,500 | 3,500 | |
| RunPod | about 5,300 at the 10-11 Dec rate ($2 a day, mostly style samples) [ops audit] | 900-2,200 ($10-25, capped) | narration and music only |
| GCP Spot worker | 0 | 0 until about 9 Mar | INR 27,732 trial credit; budget alert at INR 9,000 a month |
| Images | Antigravity; 737 Kling credits already paid | plus up to 1,500 from about week 3 | only with D7 |
| Paid promotion | 0 | 0 | ad-campaign watch hours do not count toward YPP |
| Total | about 17,600-20,000 | about 13,200-16,000 | |

- If you set aside INR 60,000, it lasts until about mid-April instead of mid-March.
- Spend over the 13 weeks: about INR 43,000.
- Add any music or image subscriptions you pay for that the repo does not show (for example Epidemic Sound).
- Claude Max upgrade: not now. Only if nightly runs are blocked by limits two nights in a week and a channel has traction.

**Money requests**
1. Now: a $25 RunPod top-up and a $25 monthly cap. It pays back because nothing can be narrated without it.
2. From about week 3, if you approve D7: up to INR 1,500 a month for extra images (Kling credits; Pro is about $37 for 3,000 credits per [a third-party price list](https://www.zemith.com/learn/kling-pricing)). It keeps FC's second weekly film at about INR 60-120 of images per film.

## 12. KPIs, checkpoints, kill and pivot rules

Hours and subscriber targets are for FC, the sprint channel. Targets assume a decent run, not a lucky one. Floors trigger action.

| Wk | Output | Target | Floor, then action |
|---|---|---|---|
| 1 (14-20 Dec) | FC film 1; 12 FC + 5 M2M Shorts | FC Shorts median 300+ views at 72 h; Analytics on; M2M playbook approved | Under 100: upload 2 Shorts by hand in Studio, new hooks, no extra volume |
| 2 (21-27 Dec) | FC films 2-3 (or 1); M2M film 1; 21 Shorts | Film 1: 500+ views at 7 days, click-through 4%+, 65%+ still watching at 30 s; 100+ subs | Film 1 under 150 views: new title and thumbnail test before film 3 |
| 3 (28 Dec-3 Jan) | FC films 4-5; M2M film 2 | 300+ hours; 200+ subs; one FC film at 1,500+ views | Every FC film under 300 at 7 days: rework packaging |
| 4 (4-10 Jan) | FC films 6-7; M2M film 3; compilation Sun 10 | Checkpoint: FC median 800+ at 7 days, one film 5,000+, 800+ hours, 350+ subs | Median under 300 and none over 3,000: change topics and packaging, not volume |
| 5 (11-17 Jan) | FC films 8-9; M2M film 4 | 1,300+ hours; 450+ subs; compilation average view 15+ min. M2M check Sun 17: median 250+ at 7 days | M2M under 250 and its Shorts median under 300: stop M2M films, keep 1 Short a day, move review time to FC |
| 6 (18-24 Jan) | FC films 10-11; M2M film 5 | 2,000+ hours; 600+ subs; AdSense ready | |
| 7 (25-31 Jan) | FC films 12-13; M2M film 6 | Mon 25 go/no-go: 3,000+ hours and 750+ subs means push and apply when eligible | Under 800 hours: re-plan topics on Sun 31 Jan |
| 8 (1-7 Feb) | FC 2 films (or 1); M2M 1; compilation 2 if the first worked | 3,000+ hours; 850+ subs | |
| 9 (8-14 Feb) | same pace | Day 60: 3,500+ hours; 900+ subs | Under 1,000 hours or 500 subs: Shorts to 1 a day per channel, RunPod narration only, decide M2M and GCP |
| 10 (15-21 Feb) | FC series starts + 1 film; M2M 1 | 4,000+ hours; 1,000+ subs; FC Facebook 500+ followers | |
| 11 (22-28 Feb) | series part 2 + 1 film; M2M case study test | 4,600+ hours; 1,100+ subs | |
| 12 (1-7 Mar) | series part 3 + 1 film; M2M 1 | 5,200+ hours; 1,200+ subs; FC Instagram 500+ followers | |
| 13 (8-14 Mar) | 2 FC films; M2M 1 | Day 90: 6,000+ hours; 1,300+ subs | Under 2,000 hours and no film over 10,000 views: see day-90 rule |

**Checkpoint rules**
- **Mon 25 Jan go/no-go.** A channel with 3,000+ hours and 750+ subscribers gets all review time, 1 extra Short a day and a bonus compilation. Apply the day Studio shows eligible. Otherwise end the old-bar push and keep the pace.
- **Sun 14 Feb (day 60).** If no channel has 500+ subscribers and 1,000+ hours: halve Shorts, RunPod narration only. If M2M's 14-day median is under a third of FC's: pause M2M films. If M2M leads: swap the channels' roles. Decide the GCP worker after 9 Mar.
- **Sun 14 Mar (day 90).** Keep funding if any one holds:
  - a channel has 3,000+ hours and 600+ subscribers;
  - any film has passed 50,000 views;
  - Facebook pays INR 2,000+ a month.
  - Otherwise: stop new films on the weaker channel and cut cost to about INR 12,000 a month. Keep FC at 1 film and 1 Short a day through April, then decide.

**Kill rules, any time**
- Policy stop: a YPP rejection for reused or inauthentic content, any strike, or a Meta originality or AI-label flag. Pause that channel's uploads for 7 days, read the exact wording, change the flagged pattern.
- Spend stop: monthly spend over INR 20,000, or RunPod over $40 in a month. Stop all non-production GPU work and review.
- Time stop: review over 5 hours two weeks in a row. Use the drop order in section 9.

**Pivot options, in order, if the floors are hit**
1. FC only. M2M becomes Shorts only.
2. Longer FC compilations ("entire history" uploads of 2-3 hours), if the first held 15+ minutes. They earn the most hours per viewer.
3. A sleep-history format (the slow-cosmos channel or FC sleep edits). Needs your launch approval.
4. Hindi, only if Analytics shows mostly Indian viewers. It pays 5-15x less per view.
5. Outside this brief: the pipeline could make videos for paying clients. That is faster cash, but not passive and not YouTube, Instagram or Facebook income. Your call only.

## 13. Risks

| Risk | Chance | What we do |
|---|---|---|
| No breakout film in the window | high: the most likely outcome | Demand-vs-supply topic scoring, 3 packaging options, Test & Compare, series, repeat what works |
| YPP transition rule unknown | medium | Apply the day eligible; ask Creator Support in writing; plan on 8,000 hours |
| "Inauthentic content" flag for a templated look | medium | Variety log, original research, sources on screen, human fact-check, quality bar |
| Viewers distrust AI-narrated history | medium | Visible sources and honest disclosure. A human narrator would break the Chatterbox rule: your call only. |
| Owner bottleneck (holidays, travel) | high | Two fixed sessions plus a daily batch, one-card approvals, approve ahead, drop order |
| Images run short at full pace | high from week 3 | Plate library, plate reuse, D7; else 1 FC film a week |
| GPU credit runs out | high now | Top-up, cap, digest alert, filler off RunPod |
| API uploads locked to private | medium | Submit the audit. Manual Studio uploads cost about 1.5 hours a week. |
| Shorts get no distribution (0 views at 4 hours today) | medium | 20 Dec check, a manual Studio test, new hook formats |
| A factual error in a film that takes off | medium | Claims ledger, your fact-check, doubt stated out loud ([a faceless-channel audit](https://somethingthisweek.substack.com/p/who-fact-checks-faceless-youtube)) |
| SEBI exposure on M2M | low-medium | No advice, no live prices, no broker, trading-app, mutual-fund or crypto sponsors or links |
| Meta AI label not settable by API | medium | Verify before raising Reels volume; caption disclosure always |
| Content ID claim blocks a long Short | medium for 100-170 s Shorts | Only unclaimable music; check Studio's copyright check before publishing |
| GCP credit drained early by filler, or an account suspension that reaches the M2M channel (same Google account) | low, high impact | Production renders first; weekly credit line; stay inside trial terms; decide the worker by 9 Mar |
| Claude Max limits stall nightly runs | low-medium | Cheaper model for routine jobs; upgrade only with traction |
| Low pay even after YPP (India-heavy audience) | medium | English topics for US and UK viewers; check audience geography in Analytics |
| Music licences across platforms | medium | YouTube Audio Library is YouTube-only. Reels use Epidemic, Pixabay or our ACE-Step tracks. |

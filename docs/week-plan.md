# Upload plan — week of Tue 8 – Mon 14 Dec 2026

**Growth sprint from 9 Dec (docs/growth-playbook.md):** 3 Shorts a day (19:00 batch → dashboard approval, Telegram ping), each long video also on the Facebook Page the same day, a carousel per long video. Shorts slots: 08:30, 14:30 (radar Short), 20:30 IST.

Inputs: under 5 hours/week of Shubham's time; brand-new channel with no analytics. Default upload day is Thursday until analytics say otherwise; revisit after 4 uploads.

Packaging decision (7 Dec): title "Jensen Huang: The 12 Days That Nearly Broke NVIDIA", thumbnail text "-$900 BILLION" (changed 8 Dec: the original "-$1.16 TRILLION" had no source; $900B is Euronews's figure for the drop around the resignation, matching Act 5. See reports/nvidia-factcheck.md).

| Day | Format | Working title | Promise | What exists |
|---|---|---|---|---|
| Tue 8 | prep | — | Re-check NVIDIA facts (investigation status, stock price), update Act 6 + ending, approve thumbnail | Script, metadata, packaging |
| Thu 10 | Anchor (36 min) | Jensen Huang: The 12 Days That Nearly Broke NVIDIA | How Wall Street put a ~$1T price on one man, and what it says about NVIDIA's risk | Script, titles, description, chapters, tags |
| Sat 12 | Short (Act 2) | NVIDIA had 30 days of cash left | The one honest conversation that saved NVIDIA in 1996 | Hook in metadata |
| Sun 13 | Short (Act 4) | NVIDIA keeps 56 cents of every dollar | How the CUDA moat turns into a 56% net margin | Hook in metadata |
| Mon 14 | Short (Act 5) | Record quarter, stock at a yearly low | Why the best quarter in NVIDIA's history couldn't stop the fall | Hook in metadata |
| (parallel) | Next anchor script | Why every AI startup is losing money | Where the money in AI actually goes | channels/mark2market/scripts/ai-startups-losing-money.md, review this week, publish Thu 17 Dec |

## Hours (Shubham's time)
- NVIDIA fact re-check + script edits: ~1.5 h
- Approve render, thumbnail, upload settings: ~1 h
- Approve 3 Shorts: ~0.5 h
- Review next week's script: ~1.5 h
- Total ≈ 4.5 h

## If the week goes wrong, drop in this order
1. The Mon 14 Short
2. The script review (push the 17 Dec anchor to 24 Dec)
3. Never the NVIDIA fact re-check.

## Production schedule (set 8 Dec, evening)
New-channel account setup is paused until the week of 14 Dec (see docs/channel-branding.md, "Account setup progress").

| When | Video | Step | Who |
|---|---|---|---|
| Tue 8 (tonight) | ai-startups (17 Dec anchor) | Draft render: TTS → align → scenes → assets → render → package, running now | Claude |
| Wed 9, after US close | nvidia-doc | Fill `[UPDATE SLOT]` (10-Q / auditor), replace $129.10 and derived numbers; re-import; re-run TTS + align + render for ch01, ch07–ch09 | Claude (one-off server job: transient systemd timer `nvidia-update-once`, Thu 10 03:00 IST, runs tools/server/nvidia-update.sh with docs/nvidia-update-prompt.md; log logs/nvidia-update-2026-12-10.log), then Shubham checks numbers |
| Thu 10 morning | nvidia-doc | Shubham watches final render and approves thumbnail ("-$900 BILLION") and metadata; then `python run.py approve nvidia-doc` | Shubham |
| Thu 10 | nvidia-doc | Upload via YouTube Studio in the browser, signed in to Mark2Market's Google account (API uploads stay locked private until the compliance audit) | Claude, after approval |
| Fri 11 | Shorts ×7 | Cut 7 Shorts from the new final.mp4 (Acts 2, 4, 5 hooks in metadata plus 4 more, one per remaining act); schedule one a day Fri 11 – Thu 17 after approval | Claude, then Shubham approves |
| Sat 12–Sun 13 | ai-startups | Shubham reviews script (4 [VERIFY] lines) + draft render; fixes re-run only the changed chapters | Shubham ~1.5 h |

## Cadence change (decided 8 Dec): 2 long videos a week + 1 Short every day
Long videos go out Mon + Thu; Shorts go out daily. See docs/multi-channel-sop.md, "Cadence".

| Date | Long video | Shorts that day | Script status |
|---|---|---|---|
| Fri 11 – Wed 16 | — | NVIDIA Shorts, one a day | — |
| Thu 17 | ai-startups ("Why AI Startups Lose Money on You") | NVIDIA Short #7 | Drafted, review Sat 12–Sun 13 |
| Fri 18 – Sun 20 | — | ai-startups Shorts #1–3 | — |
| Mon 21 | Anchor #3 (pick from topic-log runners-up) | ai-startups Short #4 | Not written: daily run drafts it by Tue 15; Shubham reviews by Fri 18 |
| Tue 22 – Wed 23 | — | Anchor #3 Shorts #1–2 | — |
| Thu 24 | Anchor #4 | Anchor #3 Short #3 | Not written: draft by Fri 18; review weekend 19–20 |

Shubham's time from next week: ~8–9 h/week (2 × ~2.5 h per long video, ~1 h for 7 Shorts, plus script reviews).

## Mark2Market Instagram + Facebook (queued 8 Dec, nothing approved yet)
Times are US Eastern (IST = ET + 10:30). Queue: `channels/mark2market/social/queue.json`; approve each with `python3 tools/social/publish.py approve <id>`.

| When (ET) | Queue id | Kind | Type |
|---|---|---|---|
| Thu 10, 7:30pm | nvidia-s1-30days | Reel | Story |
| Fri 11 | (manual in the app) | Stories: "34-min doc is out" + link sticker | Offer |
| Sat 12, 7:30pm | nvidia-s2-56cents | Reel | Proof |
| Sun 13, 6:00pm | nvidia-carousel-material-weakness | Carousel, 6 slides | Teach |
| Mon 14, 7:30pm | nvidia-s3-record-low | Reel | Opinion |

The Thu 10 Reel depends on the YouTube upload going out that day. AI startups Reels are cut after its render is approved, for the week of 17 Dec.

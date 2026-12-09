# Multi-channel operating procedure (decided 8 Dec 2026)

Owner: Shubham Dhabu.

## Channel roster
| # | Channel concept | Name / handle | Status | Format | Animation style | Narration |
|---|---|---|---|---|---|---|
| 0 | AI/tech + business/finance documentaries | **Mark2Market** (@mark2market-yt / IG @marktomarketig) | LIVE (first upload Thu 10 Dec) | 35–40 min | Halftone Dossier + Data Storytelling | Kokoro English (am_adam) |

**Mark2Market production standard (mandatory for every video):** docs/mark2market-production-standard.md — Halftone Dossier renderer, hand-directed cold open, ~20 hand-designed scenes, plots wherever the script has numbers, licensed real photos / verbatim clippings / posts, Epidemic music + stingers + SFX.
| 1 | Empires & collapses: history deep dives | Fallen Crowns, @FallenCrownsYT | **LIVE (launch gate lifted 9 Dec)**. YouTube brand acct under Shubham; IG @fallencrowns | 40–60 min | Animated parchment maps, moving armies, timelines | Measured deep documentary voice |
| 2 | Mind & behavior: psychology + philosophy visual essays | The Inner Lens, @TheInnerLensYT  | Accounts being created | 20–30 min | Minimalist ink/stick-figure 2D, muted palette | Calm, introspective |
| 3 | Geopolitics explained | Map Logic, @MapLogicYT  | Accounts being created | 25–35 min | 3D globe, data overlays, border animations | Crisp, analytical |
| 4 | Cosmos & deep science, plus 2–3 hr "fall asleep to" cuts | Slow Cosmos, @SlowCosmosYT  | Accounts being created | 30 min + sleep cuts | Blender 3D space renders | Soft, awe-toned |
| 5 | Scams, frauds & heists (white-collar crime) | Paper Trail Files, @PaperTrailFiles  | Accounts being created | 30–40 min | Noir comic panels, case-file boards, red string | Dramatic storyteller |
| 6 | Hindi paisa & business stories (India) | **Dhanda Decoded**, @DhandaDecoded (chosen) | Accounts being created | 15–25 min | Bright flat 2D infographics | Kokoro Hindi voice |
| 7? | Engineering "how it's made" | Built Inside, @BuiltInsideYT  | Still to decide: 7th new channel or a swap | 20–30 min | Blender exploded-view / blueprint | Curious explainer |

Update each "proposed" row with the final name and handle once the accounts exist.

## Launch gate
**Fallen Crowns: lifted by Shubham on 9 Dec 2026, so it is live** (status `live` in channels/fallen-crowns/channel.yaml) and runs the same growth sprint; every upload and post still needs his approval. The rule below still holds for the other channels.

Accounts are being created now to lock in names. Production on new channels starts only after Mark2Market has published 4 long videos and Shubham approves; then each channel launches when he approves it. He creates the Google brand channel and Instagram account (passwords, phone verification, CAPTCHAs); Claude then handles banner, bio, description, defaults and API auth.

## Growth sprint (decided 9 Dec 2026, until 31 Jan 2027)
YPP's entry bar doubles on 1 Feb 2027, so Mark2Market sprints: **3 Shorts a day** (2 cut from long videos + 1 radar Short), every long video also on the Facebook Page the same day, a carousel per long video, Reels for the best Shorts. Details, targets and the trend radar: docs/growth-playbook.md. Review on 1 Feb.

## Cadence (per live channel; Mark2Market changed to this 8 Dec 2026)
- 2 long videos a week, published Monday and Thursday. Starts with ai-startups on Thu 17 Dec, then the third anchor on Mon 21 Dec.
- 1 Short every day (7 a week), cut from the long videos. The Thursday long video feeds Fri–Mon (4 Shorts); the Monday long video feeds Tue–Thu (3 Shorts).
- Keep the next 2 long videos scripted at all times, so each script has a weekend or 3 days for Shubham's fact-check.
- Instagram: 3–5 vertical Reels per long video (under 90 s; the full long video doesn't go on IG)

## Publishing
- YouTube: direct YouTube Data API from the pipeline. Uploads from the Google Cloud project are locked private until it passes YouTube's API compliance audit; until then, approved videos go up through YouTube Studio in the browser.
- Instagram: Content Publishing API (accounts must be Creator/Business; one Meta app). Always set `is_ai_generated: true`.
- Mark2Market Instagram + Facebook Page: queue in `channels/mark2market/social/queue.json`, published by `tools/social/publish.py` (cron every 15 min on the render server). A post goes out only when its own `approved` is true and its `publish_at` has passed. The Graph API exposes no AI-label field we could confirm, so every caption carries "Narration and some visuals are AI-generated."

## Gates (decided 8 Dec 2026)
Every long video on every channel stops at 4 checkpoints that Shubham approves on the dashboard (Telegram only notifies): topic, script/fact-check, draft render, final + package. The dashboard can also start a stage at once (approve with "Start the next step now", Fix now, Full render, Re-render, New video; tools/actions.py). Approving a Fallen Crowns final records the review only; the launch gate still holds.

## Daily run and scheduling (see docs/ops/README.md)
Every channel's schedule lives in its `channels/<slug>/channel.yaml` (`ops:` block: status live / gated / upcoming / paused, social ids, tasks); `tools/ops.py` runs them from one cron line. Launching a channel = moving its folder out of `channels/_upcoming/` and editing that block (checklist in docs/ops/README.md). Mark2Market's daily run is 9:07 PM IST: see docs/daily-run-prompt.md. Never publishes or uploads without Shubham's approval; sends one report a day.

## Policy guardrails (YouTube "inauthentic content", clarified Jul 2026)
- Each channel keeps its own visual style, voice, pacing and research angle; no shared templates across channels.
- No AI presenter or persona on finance or health topics (narration only).
- No distress-bait or emotionally manipulative hooks.
- The human fact-check step stays for every long video.

## Time budget
About 8–9 h/week for Mark2Market at 2 long videos a week (each long video ~2.5 h: script fact-check + render check + approval; 7 Shorts ~1 h). If review regularly goes over, drop back to 1 long video a week (Shorts stay daily) before adding channels.

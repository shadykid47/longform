# Multi-channel operating procedure (decided 8 Dec 2026)

Owner: Shubham Dhabu.

## Channel roster
| # | Channel concept | Name / handle | Status | Format | Animation style | Narration |
|---|---|---|---|---|---|---|
| 0 | AI/tech + business/finance documentaries | **Mark2Market** (@mark2market-yt / IG @marktomarketig) | LIVE | thesis films, 18–26 min (income plan D2; bible says 27–40 until he re-approves it) | Isometric Infographic (from ai-startups on; Halftone Dossier on older videos) | Chatterbox (narration queue) |

**Mark2Market production standard (mandatory for every video):** docs/mark2market-production-standard.md — Isometric Infographic renderer, hand-directed cold open, ~20 hand-designed scenes, plots wherever the script has numbers, licensed real photos / verbatim clippings / posts, Epidemic music + stingers + SFX.
| 1 | Empires & collapses: history deep dives | Fallen Crowns, @FallenCrownsYT | **LIVE (launch gate lifted 9 Dec)**. YouTube brand acct under Shubham; IG @fallencrowns | 20–30 min (bible rules.yaml) | Animated parchment maps, moving armies, timelines | Measured deep documentary voice, Chatterbox |
| 2 | Mind & behavior: psychology + philosophy visual essays | The Inner Lens, @TheInnerLensYT  | Accounts being created | 20–30 min | Minimalist ink/stick-figure 2D, muted palette | Calm, introspective |
| 3 | Geopolitics explained | Map Logic, @MapLogicYT  | Accounts being created | 25–35 min | 3D globe, data overlays, border animations | Crisp, analytical |
| 4 | Cosmos & deep science, plus 2–3 hr "fall asleep to" cuts | Slow Cosmos, @SlowCosmosYT  | Accounts being created | 30 min + sleep cuts | Blender 3D space renders | Soft, awe-toned |
| 5 | Scams, frauds & heists (white-collar crime) | Paper Trail Files, @PaperTrailFiles  | Accounts being created | 30–40 min | Noir comic panels, case-file boards, red string | Dramatic storyteller |
| 6 | Hindi paisa & business stories (India) | **Dhanda Decoded**, @DhandaDecoded (chosen) | Accounts being created | 15–25 min | Bright flat 2D infographics | Hindi voice (Chatterbox, if it supports Hindi; undecided) |
| 7 | Engineering: everyday machines and hidden systems | **Built Inside**, @BuiltInsideYT (YouTube UC6UsbGsaqwuBz8HVIby5LDA) | GATED since 14 Dec 2026 (launch steps started by Shubham; `channels/built-inside/`): produces up to the final gate, publishes nothing. YouTube + Instagram created by Shubham; IG ids, Meta token and YouTube token pending. Proposed first public film Thu 4 Feb 2027 (docs/channel-opportunities.md) | 15–25 min | Three.js PBR teardown / blueprint (look pilot 12 Dec; look not yet picked) | Plain, curious explainer (Chatterbox; voice not yet picked) |

Update each "proposed" row with the final name and handle once the accounts exist.

## Launch gate
**Fallen Crowns: lifted by Shubham on 9 Dec 2026, so it is live** (status `live` in channels/fallen-crowns/channel.yaml); every upload and post still needs his approval. The rule below still holds for the other channels.

Accounts are being created now to lock in names. Production on new channels starts only after Mark2Market has published 4 long videos and Shubham approves.

**Do not launch more channels from the same engine until the first two are proven** (decided 12 Dec 2026). Proven means the day-90 rule in docs/income-plan.md section 12 holds. Reason: a November 2026 demonetization wave reportedly spread to every channel of one owner, so one policy flag on a templated channel could reach FC and M2M too. Hindi and the other proposed channels wait. He creates the Google brand channel and Instagram account (passwords, phone verification, CAPTCHAs); Claude then handles banner, bio, description, defaults and API auth.

## Plan and cadence (docs/income-plan.md, 12 Dec 2026)
The income plan is the current plan: 13 weeks, 12 Dec 2026 to 14 Mar 2027, aimed at YouTube Partner Programme eligibility (8,000 watch hours from 1 Feb 2027 for new applicants). Details, targets and kill rules are there; docs/growth-playbook.md has the formats and the trend radar. Per live channel:
- **Fallen Crowns (sprint channel):** 1 long film a week (Fri) from 18 Dec; a second film (Tue) from week 2 only if film 1 passed every gate within 7 days, scored 4 of 5 or better on every scorecard line, took Shubham 75 minutes or less and had its images covered. Films run 20-30 minutes. 2 native Shorts a day (`ops.shorts_per_day`). A compilation on Sun 10 Jan. Release time 20:30 IST.
- **Mark2Market:** 1 thesis film a week (Thu 20:30 IST) from 24 Dec, after its playbook is approved (by Tue 15 Dec). 1 native Short a day. Goes on past 17 Jan only if it passes that checkpoint.
- Instagram and Facebook: the better Short each day as a Reel, every long film on the Facebook Page, 1 carousel a week per channel.
- Quality rule: a film scoring under 4 on any scorecard line at the direction gate does not ship that week.
- Keep the next 2 long films scripted or at the topic gate at all times, so each script has days for Shubham's fact-check.
- Shubham's time: about 4.5 hours a week at full pace, hard cap 5 (income plan section 9). Over 5 hours two weeks in a row: drop things in the order given there, never the fact-check.

## Publishing
- YouTube: direct YouTube Data API from the pipeline. Uploads from the Google Cloud project are locked private until it passes YouTube's API compliance audit; until then, approved videos go up through YouTube Studio in the browser.
- Instagram: Content Publishing API (accounts must be Creator/Business; one Meta app). Always set `is_ai_generated: true`; every Reel also needs the AI label and the caption line.
- Mark2Market Instagram + Facebook Page: queue in `channels/mark2market/social/queue.json`, published by `tools/social/publish.py` (cron every 15 min on the render server). (Scheduling a Short on the dashboard creates and approves its Reel entry; do not add Reel entries by hand.) A post goes out only when its own `approved` is true and its `publish_at` has passed. The Graph API exposes no AI-label field we could confirm, so every caption carries "Narration and some visuals are AI-generated."

## Gates (decided 8 Dec 2026)
Every long video on every channel stops at 4 checkpoints that Shubham approves on the dashboard (Telegram only notifies): topic, script/fact-check, draft render, final + package. The dashboard can also start a stage at once (approve with "Start the next step now", Fix now, Full render, Re-render, New video; tools/actions.py). Fallen Crowns has a fifth gate, `direction` (after script, before any full narration or long render). Approving a topic starts nothing: the daily run writes the script.

## Daily run and scheduling (see docs/ops/README.md)
Every channel's schedule lives in its `channels/<slug>/channel.yaml` (`ops:` block: status live / gated / upcoming / paused, social ids, tasks); `tools/ops.py` runs them from one cron line. Launching a channel = moving its folder out of `channels/_upcoming/` and editing that block (checklist in docs/ops/README.md). Mark2Market's daily run (21:07 IST): docs/daily-run-prompt.md. Fallen Crowns' (01:07 IST): docs/daily-run-prompt-fallen-crowns.md. Never publishes or uploads without Shubham's approval; sends one report a day.

## Policy guardrails (YouTube "inauthentic content", clarified Jul 2026)
- Each channel keeps its own visual style, voice, pacing and research angle; no shared templates across channels.
- Keep a variety log per channel (`channels/<slug>/ops/variety-log.md`, append-only): no two films in a row share a cold-open type, chapter count or insert style; no two Shorts in a row share a hook shape. Sources on screen, a claims ledger with [VERIFY] flags, and the human fact-check for every film.
- No AI presenter or persona on finance or health topics (narration only).
- No distress-bait or emotionally manipulative hooks.
- The human fact-check step stays for every long video.

## Time budget
About 4.5 h a week for both live channels at plan pace (income plan section 9: two review sessions, daily 10-15 minute approvals, publish-day Studio steps). Hard cap 5 h. If review regularly goes over, drop back as the plan says before adding anything.

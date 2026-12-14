# Owner checklist

Things only Shubham can do. Each one blocks money or learning. None of them can be done by the pipeline.

| # | What | Why it matters | Status |
|---|---|---|---|
| 1 | Approve this playbook (Channels, Playbook tab). Every page is filled in; turn on the direction gate (`gates.direction`, Playbook, Settings) when you want it enforced | Long renders for Mark2Market are blocked until it is approved. The gate is off until you switch it on | open |
| 2 | Voice and long-film pace (narration.md, OPEN DECISION 2). Default written in: Chatterbox's stock voice, about 185 wpm (income plan D4); film 1's measured pace replaces the estimate in rules.yaml `wpm_now` | One voice for every film; pace decides how many words fill a film | open: default in place; approving the playbook accepts it |
| 2b | Long-film length (long-story.md, OPEN DECISION 2b). Default written in: thesis films of 18 to 26 min, one claim in the title and spoken by 20 s (income plan D2). The other option: 27 to 40 min neutral documentaries | Sets what each film costs to make and how it is paced | open: default in place |
| 2c | Shorts length (shorts.md, OPEN DECISION 2c). Default written in: 40 to 60 s, 150 to 185 words (income plan D6). The other option: 120 to 140 words | The Shorts batch takes its numbers from the playbook | open: default in place |
| 2d | Shorts hook (shorts.md, OPEN DECISION 2d). Default written in: the first sentence is a full claim with a number, 12 words or fewer, stakes in 2 s | Keeps your 10 Dec hook-first rule; the benchmark allows longer first sentences | open: default in place |
| 2e | Title rule (packaging.md, OPEN DECISION 2e). Default written in: calm titles; decline words fine, no capitalised intensifiers (income plan D6) | Keeps the calm, no-bait brand; costs some of the click pull the benchmark channels use | open: default in place |
| 3 | Music: confirm Mark2Market is on the Epidemic safelist, or choose another licence (animation.md) | Nothing with Epidemic music may be uploaded to this channel until then | open |
| 4 | YouTube API audit for the upload project | Until it passes, API uploads are locked to private | open |
| 5 | Analytics sign-in: `python tools/research/metrics.py auth mark2market` (one time, in a browser) | Retention curves and click-through rate: the feedback loop needs them | open; do it when the first film is public |
| 6 | Move the Google OAuth app from Testing to Production | Testing tokens expire after 7 days and the sign-in would have to be repeated | open |
| 7 | AdSense account linked, tax information filled in | Needed the day the channel qualifies for the Partner Programme | open |
| 8 | Partner Programme thresholds: 1,000 subscribers and 4,000 public watch hours in 12 months (or 10 million Shorts views in 90 days) | The dashboard tracks progress once analytics is connected | tracking not started |
| 9 | Resume the daily run and the Shorts batch (paused 10 Dec 03:00 while samples were made) | No new films or Shorts are made while they are paused | open; after the playbook is approved |
| 10 | After each upload: add two more thumbnails in Test and Compare, place mid-rolls at the chapter cards | Both are done in YouTube Studio by hand | per video |

Items 2 to 2e on one page, with each default and what happens if you pick the other option: `bible/proposals/2026-12-12-changes.md`.

# What we learned

One dated line per finding, with the video it came from and the number behind it. Newest first. A finding that repeats on three videos becomes a proposed change to the playbook.

Until the channel has public videos and the analytics sign-in is done, findings come from reviews, not from viewers. They are marked (review).

| Date | Video | Finding | Evidence | Action |
|---|---|---|---|---|
| 12 Dec 2026 | voice samples, Fallen Crowns Shorts | (review) Chatterbox has no speed control: the speed setting only moves the Kokoro fallback, so the 174 wpm below was Kokoro. Chatterbox's stock voice reads about 208 wpm while speaking; with the default pauses that is about 185 to 190 over a film (estimate). The `am_adam` clone reads about 175 while speaking, about 160 to 165 over a film. Longer sentences read faster (Fallen Crowns Shorts: 167 wpm at 1 to 5 words, 197 at 14 or more). | `pipeline/narrate.py` (Chatterbox path ignores speed); Design tab samples in `channels/_samples/voices/mark2market/`; 109 timed sentences of 7 Chatterbox Shorts | `wpm_now` 185 in rules.yaml as an estimate; replace it with film 1's measured pace. |
| 12 Dec 2026 | income plan | Thesis films (one claim, 18 to 26 min, claim spoken by 20 s), calm titles, Shorts of 40 to 60 s and 150 to 185 words, SEBI guardrails, variety log and claims ledger written into this playbook as recommended defaults. | docs/income-plan.md sections 5, 6 and 8 (D2, D4, D6) | Each default is marked OPEN DECISION in its page; the sheet is `proposals/2026-12-12-changes.md`. Shubham approves. |
| 11 Dec 2026 | benchmark study | Top business/finance films: 168 to 204 wpm (median about 190), subject named in sentence 1 or 2 (8 of 8), thesis within 40 s (5 of 8), no greeting or sponsor in the first 60 s (8 of 8), chapters averaging 2.9 to 4.5 min, titles are statements with no number or year (7 of 8 and 8 of 8), thumbnail words never repeat the title (0 of 7), Shorts 150 to 185 words in 50 to 60 s with a payoff ending and no CTA (12 of 12). The 3 films over 45 min hold the 3 highest ratios (age bias). | benchmarks.md (8 long films from 4 channels, 12 Shorts, transcripts read; picture not measured) | Rules set from it (rules.yaml). Open decisions for Shubham: pace, length, Shorts words. Picture gap to close with low-resolution clips. |
| 11 Dec 2026 | ai-startups | (review) The voice reads at 174 wpm, not the 150 the script header assumes, and not the template's 137 to 153. | 4,812 words in 27.6 min of narration; chapters 160 to 196 wpm | Pace range set to 165 to 195. Header estimates in scripts should use 174. Pace is an open decision (narration.md). |
| 11 Dec 2026 | ai-startups | (review) Hook matches the benchmark: sentence 1 is 8 words, the question follows at word 9, the cold open ends at 56 s. It promises with "By the end of this video you'll know...", a phrase the benchmark never uses (0 of 8 use "in this video"). | scripts/ai-startups-losing-money.md, hook | Phrase added to the filler list; rewrite as "This is how..." before a re-render. |
| 11 Dec 2026 | ai-startups | (review) "None of this was a secret" breaks the overclaim rule on the word "secret" (it argues the opposite, but the lint cannot tell). Chapters average 2.5 min over 11, shorter than the benchmark 2.9 to 4.5. | scripts/ai-startups-losing-money.md line 70; chapter audio lengths | Reword the line; chapter length is a watch item for the next film, not a fault. |
| 11 Dec 2026 | nvidia-cold-open, jensen-huang-nvidia | (review) The cold open starts on a 17 word clock-and-date sentence (limit 16) with the stake in sentence 2, and the Jensen film's cold open runs 113 s (limit 75), 39.6 min total. | scripts/nvidia-cold-open.md; jensen-huang-nvidia.md section times | Tighten to 75 s and start on the stake ("Almost half a trillion dollars" is the benchmark form) before any re-render. |

## Experiments

One variable per film, declared in the brief, read after 28 days.

| Film | Variable | Hypothesis | Result |
|---|---|---|---|
| film 1 | Narration pace: Chatterbox stock voice at about 185 wpm (measured from the film's narration) | Numbers and names stay clear at that pace; average view duration holds | open: measure film 1, set `wpm_now` |

# Shorts

A Short is not a small documentary. It is one claim with a turn, told in under a minute to someone whose thumb is already moving. Different viewer, different script, different picture, different voice.

## Long film and Short, side by side

| | Long film | Short |
|---|---|---|
| Viewer | Chose to click, has 20 minutes or more | Did not choose, has one second |
| Hook | The subject in sentence 1, the claim by 20 s, 75 s to the title | The first sentence is a full claim with a number, 12 words or fewer; the stakes land in 2 s |
| Structure | Chapters of evidence, open loops | Claim, build, turn, payoff that loops |
| Length | 18 to 26 min | 40 to 60 s, 150 to 185 words |
| Voice | Steady, 170 to 200 wpm (about 185) | Close and quick, about 185 to 195 wpm |
| Picture | 16:9, new element every 4 s in the cold open, every 8 to 12 s in the body | 9:16, built for vertical, a new element every 3 to 5 s |
| Text | Captions at the bottom | Big captions in the centre, 2 to 4 words at a time |
| Ending | The door to the next film | The last line completes the first, so it replays |
| Goal | Minutes watched | Watched to the end, replayed, then the channel page |

## The script

1. **Hook, 0 to 2 s.** The first sentence is a full claim with a number: the subject, the number and the consequence, said flat as a statement. "This company now earns 9 of every 10 dollars from one product." is the form (12 words; a form, not a fact: every figure in a real hook needs its line in the claims ledger). How Money Works' "Walmart truck drivers are now making the same as entry-level investment bankers at Goldman Sachs" (1.97M views, 20x its channel's Shorts median) shows the shape, but at 16 words it is too long here. Benchmark: 0 of 12 Shorts open on a question, a greeting or the channel name; 8 of 8 How Money Works Shorts open on a claim sentence, and the title is nearly the same sentence. No bare date, no name the viewer does not know, no question that can be answered "no".
2. **Build, 2 s to the middle.** Three or four fast facts, each a fragment or a short sentence, each with its own picture.
3. **Turn, at 40 to 60% of the runtime.** "But that is not why it failed." This is where viewers drop; give them a new reason.
4. **Payoff.** The answer, with one number worth forwarding to a friend. Benchmark: 6 of 12 end on a payoff or twist, 2 on a punchline, 1 on a dry kicker, 1 on an anecdote kicker; 0 of 12 on a CTA or a question, 0 of 12 say "subscribe" or "follow".
5. **Loop line.** The last sentence leads back into the first. On replay it reads as one thought.

Never: "Did you know", a bare date as the opener, "Let me tell you", "like and subscribe" or any other call to action, a list of dates, more than two names, and anything that reads as a tip or a call: no "here is how to get rich", no "buy", no "sell", no price target, no "before it is too late", and no Indian share price or return newer than 3 months (SEBI guardrail, channel.md). Money-trick Shorts ("a man used a card to earn 300,000 dollars tax-free") are the top of the benchmark pool (4 of 12), but we tell them only as a documented public story with the source named, never as a method to copy.

**OPEN DECISION 2d for Shubham (default written in): the hook.** Until you change it, the first sentence is a full claim with a number, 12 words or fewer, and the stakes land in the first 2 seconds (your 10 Dec hook-first rule; income plan D6). The other option is the benchmark's longer first sentence (11 to 24 words, How Money Works median 15): more room for the claim, but the stakes land later than 2 s.

Truth still wins. A Short may compress, never overclaim. Every claim is in the long film's `factcheck.md` or has its own two sources.

## The picture

- **Vertical first.** The picture is framed for 9:16: a tall slice or a tight push on one subject. Not the wide film letterboxed onto a card.
- **First frame is a strong image**, never an empty background. It shows without sound in the Shorts feed.
- **Something changes every 3 seconds or less:** a camera move, a line, an image, a caption card.
- **Captions:** centre of frame, 2 to 4 words at a time, in the channel's face. Keep the bottom fifth and the right edge clear of text; the app's buttons sit there.
- **Antigravity stills** (`tools/agy_image.py`, 9:16) for the hook and for beats with no strong picture. At most four, each 2 to 3 seconds.

**Vertical in the Isometric Dossier look.** The paper ground and halftone vignette stay. The iso board is cropped to a tall slice or pushed in on one object; one flat exhibit fills the frame for the number. The yellow keyword captions (navy pill, yellow numbers and names) move to the centre and are the one thing from the long film that must always be visible, together with the paper ground. The EXHIBIT chip or a red stamp (REPORTED, ESTIMATE) sits at the top so the source reads on every Short. Keep the bottom fifth and the right edge clear. Pace: about 185 to 195 wpm with the stock voice (benchmark Shorts: 171 to 236 wpm, median 183).

## Two kinds

| Kind | What | When |
|---|---|---|
| Native | Written as a Short from a fact in the film, own narration, own vertical direction | The default. 3 to 4 per long film. |
| Cut | A 25 to 55 s moment from the film that already opens on a strong line and ends on a payoff | Only when the moment passes the hook test as it is. 1 to 2 per film. |

Each long film plans 4 to 6 Shorts in its direction brief (`shorts`), from different chapters, each with a different hook formula. The two cold opens that lost at the direction gate are the first candidates. Output: 1 Short a day from Wed 16 Dec (income plan section 4; `ops.shorts_per_day` in channel.yaml).

## Variety

No two Shorts in a row share a hook shape, and no two Shorts share a hook line, a title or an opening picture. The hook shapes of this channel, each still a full claim with a number: **the number** (one figure that resets the scale), **the comparison** (two things the viewer thinks are far apart), **the filing** (a story built on one document), **the reversal** (what was true, then what is), **one fact from a film** (linked to that film). After each Short, one line goes into `ops/variety-log.md`: `date | short | hook shape | opening picture | music track` (channel.md, Variety).

## How a Short feeds the long film

- The related-video link on every Short points to its long film.
- The title names the subject, not the channel.
- The description's first line is the long film's title and link.
- No spoken call to action. The loop is the call to action; the link does the rest.
- Schedule: Shorts from a film start the day after it is published, one or two a day, never before.

## Judging a Short before it is made

Read the first line alone. Would a stranger stop? Read the last line and then the first. Does it loop? Cover the sound and look at the first frame. Is there a picture? If any answer is no, rewrite before rendering.

Shorts are written for Shorts. A long film made smaller is the usual mistake.

## Length and words

**OPEN DECISION 2c for Shubham (default written in): 40 to 60 s and 150 to 185 words** (income plan D6), until you change it.
- The benchmark (12 Shorts, transcripts read) has 10 of 12 at 150 to 185 words, 8 of 12 at 50 to 60 s, median 168 words, none over 60 s.
- The stock Chatterbox voice should read about 185 to 195 words a minute in a Short (estimate from the Design tab sample), so 185 words lands just under 60 s. Over 60 s is an error: trim, do not speed up.
- The native builder checks the measured length after narration. Run alone before narration, `lint-short` estimates at 160 words a minute and calls anything over 160 words too long; the measured check is the one that counts.
- The batch prompt (`docs/ops/shorts-batch-prompt.md`) takes its numbers from this page and rules.yaml.
- The other option is 120 to 140 words (about 40 to 45 s at this pace): shorter than 10 of 12 benchmark Shorts.

Gaps: the How Money Works Shorts sampled are from 2022, and picture was not measured.

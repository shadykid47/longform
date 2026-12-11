# Shorts

A Short is not a small documentary. It is one fact with a turn, told in under a minute to someone whose thumb is already moving. Different viewer, different script, different picture, different voice.

## Long film and Short, side by side

| | Long film | Short |
|---|---|---|
| Viewer | Chose to click, has 30 minutes or more | Did not choose, has one second |
| Hook | The subject in sentence 1, the thesis within 40 s, 75 to the title | The claim in the first 2 seconds, one sentence, 12 words or fewer |
| Structure | Chapters, open loops | Hook, build, turn, payoff that loops |
| Length | 27 to 40 min | 40 to 60 s, 130 to 185 words |
| Voice | Steady, 165 to 195 wpm (174 today) | Close and quick, 150 to 185 wpm, speed 1.0 |
| Picture | 16:9, new element every 4 s in the cold open, every 8 to 12 s in the body | 9:16, built for vertical, a new element every 3 to 5 s |
| Text | Captions at the bottom | Big captions in the centre, 2 to 4 words at a time |
| Ending | The door to the next film | The last line completes the first, so it replays |
| Goal | Minutes watched | Watched to the end, replayed, then the channel page |

## The script

1. **Hook, 0 to 2 s.** The payoff or the stakes, said flat, as a statement with the subject and a number or a consequence. "Walmart truck drivers are now making the same as entry-level investment bankers at Goldman Sachs" is the form (How Money Works, 1.97M views, 20x its channel's Shorts median). Benchmark: 0 of 12 Shorts open on a question, a greeting or the channel name; 8 of 8 How Money Works Shorts open on a claim sentence, and the title is nearly the same sentence. No bare date, no name the viewer does not know, no question that can be answered "no".
2. **Build, 2 s to the middle.** Three or four fast facts, each a fragment or a short sentence, each with its own picture.
3. **Turn, at 40 to 60% of the runtime.** "But that is not why it failed." This is where viewers drop; give them a new reason.
4. **Payoff.** The answer, with one number. Benchmark: 6 of 12 end on a payoff or twist, 2 on a punchline, 1 on a dry kicker, 1 on an anecdote kicker; 0 of 12 on a CTA or a question, 0 of 12 say "subscribe" or "follow".
5. **Loop line.** The last sentence leads back into the first. On replay it reads as one thought.

Never: "Did you know", a bare date as the opener, "Let me tell you", "like and subscribe", a list of dates, more than two names, and anything that reads as a tip or a call: no "here is how to get rich", no "buy", no "sell", no "before it is too late". Money-trick Shorts ("a man used a card to earn 300,000 dollars tax-free") are the top of the benchmark pool (4 of 12), but we tell them only as a documented public story with the source named, never as a method to copy.

Truth still wins. A Short may compress, never overclaim. Every claim is in the long film's `factcheck.md` or has its own two sources.

## The picture

- **Vertical first.** The picture is framed for 9:16: a tall slice or a tight push on one subject. Not the wide film letterboxed onto a card.
- **First frame is a strong image**, never an empty background. It shows without sound in the Shorts feed.
- **Something changes every 3 seconds or less:** a camera move, a line, an image, a caption card.
- **Captions:** centre of frame, 2 to 4 words at a time, in the channel's face. Keep the bottom fifth and the right edge clear of text; the app's buttons sit there.
- **Antigravity stills** (`tools/agy_image.py`, 9:16) for the hook and for beats with no strong picture. At most four, each 2 to 3 seconds.

**Vertical in the Isometric Dossier look.** The paper ground and halftone vignette stay. The iso board is cropped to a tall slice or pushed in on one object; one flat exhibit fills the frame for the number. The yellow keyword captions (navy pill, yellow numbers and names) move to the centre and are the one thing from the long film that must always be visible, together with the paper ground. The EXHIBIT chip or a red stamp (REPORTED, ESTIMATE) sits at the top so the source reads on every Short. Keep the bottom fifth and the right edge clear. Pace: 150 to 185 wpm at speed 1.0 (benchmark Shorts: 171 to 236 wpm, median 183).

## Two kinds

| Kind | What | When |
|---|---|---|
| Native | Written as a Short from a fact in the film, own narration, own vertical direction | The default. 3 to 4 per long film. |
| Cut | A 25 to 55 s moment from the film that already opens on a strong line and ends on a payoff | Only when the moment passes the hook test as it is. 1 to 2 per film. The growth sprint (to 31 Jan 2027) asks for 2 cuts and 1 radar Short a day (`docs/growth-playbook.md`). |

Each long film plans 4 to 6 Shorts in its direction brief (`shorts`), from different chapters, each with a different hook formula. The two cold opens that lost at the direction gate are the first candidates.

## How a Short feeds the long film

- The related-video link on every Short points to its long film.
- The title names the subject, not the channel.
- The description's first line is the long film's title and link.
- No spoken call to action. The loop is the call to action; the link does the rest.
- Schedule: Shorts from a film start the day after it is published, one or two a day, never before.

## Judging a Short before it is made

Read the first line alone. Would a stranger stop? Read the last line and then the first. Does it loop? Cover the sound and look at the first frame. Is there a picture? If any answer is no, rewrite before rendering.

Shorts are written for Shorts. A long film made smaller is the usual mistake.

## Length and words: where the benchmark moved the rule

The batch prompt (`docs/ops/shorts-batch-prompt.md`) asks for 120 to 140 words landing at 50 to 58 s. The benchmark (12 Shorts, transcripts read) has 10 of 12 at 150 to 185 words, 8 of 12 at 50 to 60 s, median 168 words. The measured pace of our voice (174 wpm at 0.95; Shorts at speed 1.0 are faster) fits 150 to 175 words in 55 s. Rules.yaml now allows 130 to 185 words and 40 to 60 seconds. **Open decision for Shubham:** move the batch prompt to 150 to 175 words, or keep 120 to 140 and accept Shorts below the benchmark. The prompt is not changed by this playbook. Gaps: Short pools sampled are 2022 for How Money Works, and picture was not measured.

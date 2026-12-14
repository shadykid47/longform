# Narration

The narrator is the channel. A viewer who likes the voice forgives a plain picture; a viewer who does not leaves a perfect one.

## Who is speaking

One man, calm and exact, a little dry, who has read the filings and is telling a friend across a table where the money went. He is interested, not excited. He says "about" when a figure is an estimate and "we do not know" when it is. He is never a trailer voice, a stock-tip host, a news reader or a lecturer, and never the voice of a real person. Every narration is Chatterbox (Shubham, 11 Dec 2026); there is no on-screen presenter and no persona (finance guardrail).

The benchmark channels with a personality (How Money Works, ColdFusion) lean on asides and back-links to earlier episodes ("since I last covered..."): 3 of 8 films. A neutral voice cannot copy that, so the rhythm and the dry line must be written into the script (benchmarks.md, cannot copy).

## The voice

| | Long films | Shorts |
|---|---|---|
| Voice | The Chatterbox voice set on the dashboard (Channels, Design). None is set today, so it is Chatterbox's stock voice, a man's voice. One voice for every film. | The same voice |
| Speed | Chatterbox has no speed control. The Speed on the Design tab moves only the Kokoro fallback. | The same |
| Real pace | Target 170 to 200 words a minute, about 185. The measured value is rules.yaml `wpm_now`. | About 185 to 195 |
| Pause between sentences | 0.30 s (narration default; a Pause set on the Design tab replaces it) | 0.12 s |
| Pause between paragraphs | 0.62 s | 0.32 s |

**Evidence.** The 174 words a minute measured on `ai-startups` was the old Kokoro voice at speed 0.95; it does not apply to Chatterbox. Chatterbox's stock voice reads about 208 words a minute while speaking (the Design tab sample, 32 words). With the pauses above that comes to about 185 to 190 over a film (estimate, 12 Dec 2026). The 8 benchmark films run 168 to 204, median about 190, flat across the film (first five minutes within 8 wpm of the whole in 7 of 8). Outlier ratio shows no link with pace (200 wpm gives both 9.5x and 3.3x; 169 gives 5.8x), so this is a range to stay in, not a lever proven to matter.

**OPEN DECISION 2 for Shubham (default written in): voice and pace.** Chatterbox's stock voice with the default pauses, about 185 words a minute (income plan D4), holds until you change it. Listen to it on the Design tab; judge film 1's first 60 seconds for clarity on numbers and names. Film 1's measured pace then replaces `wpm_now`. The other option is a voice cloned from a Kokoro voice (Design tab, Chatterbox voice). The `am_adam` clone, closest to the old channel voice, reads about 175 words a minute while speaking, about 160 to 165 over a film: below the range, so films would need fewer words for the same length. Pick the voice before film 1, and never change it in the middle of a series.

A slow, even pace is the most common reason viewers leave a narrated film. Judge pace on a 60 second sample, against this channel's benchmark study (bible/benchmarks.md; history channels run 95 to 155 wpm, business channels 168 to 204, so do not borrow a pace from another niche). The voice is changed only on the dashboard, and never in the middle of a series.

## Pace follows the story

The voice has no speed control, so pace is written into the script:

| Moment | How to write it |
|---|---|
| Cold open | Short sentences, 6 to 14 words. One fact each. |
| Setting a scene | Longer sentences, up to 28 words, with commas for breath. |
| A crisis or a collapse | Fragments. "The doors closed. The money was gone." |
| A reveal | A short sentence alone in its own paragraph. The paragraph pause does the work. |
| End of a chapter | The last line stands alone, after a blank line. |

A new paragraph is a pause. Use it as a director uses a cut. No paragraph over 110 words.

## Writing for the ear

- **One idea per sentence.** If a sentence needs "which" twice, it is two sentences.
- **Subject first.** "The regulator fined the bank", not "The fining of the bank was the regulator's decision".
- **Say numbers the way they are spoken.** "Twenty twenty-one", "about a hundred thousand". Captions show digits.
- **At most three names in a paragraph.** Introduce a person with what they are every time they return after a gap.
- **No list longer than three.** The ear keeps two.
- **Read it aloud once.** Any sentence that needs a second breath gets cut in two.

## Words the voice gets wrong

Every name that is not plain English goes in the lexicon before narration (`assets/lexicon.yaml`, checked by the narration tool, which listens to each take and redoes the ones that drift). Add the name the first time it appears in any script, with the spoken form. After narration, read `narration-qa.md`: every line it flags is listened to.

This niche trips on: company and product names (Nvidia, Anthropic, Character.AI, Cerebras), tickers and acronyms (GAAP, EBITDA, TPU, GPU, IPO, SEC, LLM), founder names, units and scales (billion against trillion, basis points, "$0.5B"), and fiscal periods ("Q3 FY26"). Write money the way it is spoken: "forty-five billion dollars", not "$45B". Decide once whether an acronym is spelled out or read as a word, and keep it that way in every film. Names go in `assets/lexicon.yaml` (the narration tool reads it) the first time they appear in any script.

## Delivery notes per film

The voice cannot be directed line by line, so the brief's `delivery` field says, in two or three sentences, what this film should feel like ("a slow dread: the viewer knows the crash is coming two chapters before it arrives") and which three or four lines must land. Those lines get their own paragraph.

## Shorts are a different read

Faster, closer, no scene-setting. Fragments are normal. The first line is said like the end of a sentence someone else started. See shorts.md.

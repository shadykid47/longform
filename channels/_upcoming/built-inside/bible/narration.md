# Narration

The narrator is the channel. A viewer who likes the voice forgives a plain picture; a viewer who does not leaves a perfect one.

## Who is speaking

Start from this: plain, curious, slower than most explainers; thinks out loud, leaves room for pauses; exact numbers with their sources; never an infomercial.

One engineer, calm and a little dry, working it out with one person across a workbench. They like the part more than they like the story, say "here is the odd thing" when it is odd, and say "I am not sure" when the sources disagree. Never an infomercial, a trailer voice or a presenter who is unnaturally joyous. The voice is a Chatterbox voice of its own, different from Fallen Crowns and Mark2Market, chosen by ear in the pilot (2 to 3 candidates reading the same lines).

## The voice

| | Long films | Shorts |
|---|---|---|
| Voice | The channel voice set on the dashboard (Channels, Design). One voice for every film. | The same voice |
| Speed setting | set after a sample | 1.0 |
| Real pace | Target 132 to 148 words a minute | 150 to 170 |
| Pause between sentences | set after a sample | 0.15 s |
| Pause between paragraphs | about 0.7 s | 0.3 s |

Not chosen yet. The 48-hour look pilot (docs/channel-opportunities.md section 5) records 2 to 3 candidates; the owner picks at the direction gate. Target 132 to 148 wpm over the whole film, pauses included, slower and plainer than the usual explainer. Narration is Chatterbox only, through the narration queue.

A slow, even pace is the most common reason viewers leave a narrated film. Judge pace on a 60 second sample, against this channel's benchmark study (bible/benchmarks.md). The voice is changed only on the dashboard, and never in the middle of a series.

## Pace follows the story

The speed setting is fixed, so pace is written into the script:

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

Every name that is not plain English goes in the lexicon before narration (`brand/lexicon.yaml`, checked by the narration tool, which listens to each take and redoes the ones that drift). Add the name the first time it appears in any script, with the spoken form. After narration, read `narration-qa.md`: every line it flags is listened to.

Units and symbols (mm, Hz, kWh, 28,800 vibrations per hour, 3-phase), part names (escapement, pallet fork, lever, balance spring, siphon, magnetron, anode, separator), chemical formulas, acronyms (HVDC, SEI, UPS), and people and company names. Spell out numbers and units for the voice; check every one on the lexicon list.

## Delivery notes per film

The voice cannot be directed line by line, so the brief's `delivery` field says, in two or three sentences, what this film should feel like ("a slow dread: the viewer knows the crash is coming two chapters before it arrives") and which three or four lines must land. Those lines get their own paragraph.

## Shorts are a different read

Faster, closer, no scene-setting. Fragments are normal. The first line is said like the end of a sentence someone else started. See shorts.md.

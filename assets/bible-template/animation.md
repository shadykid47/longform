# Animation and sound

The look is fixed for the channel and described in full in the channel's renderer reference. This page is what a director needs to know to use it.

## The look in one paragraph

> **FILL IN:** Describe the channel's look in four or five sentences: the surface or world, the camera, the colours, the typefaces and their roles, what is never used (e.g. "a flat paper world, camera glides, two inks and one accent, one serif for names and one mono for numbers, no stock footage").

This look is the channel's signature and part of its protection under YouTube's inauthentic-content rule: it must be unlike other channels in the group and unlike the genre's usual stock footage.

## What can change per film, and what cannot

| Fixed | Decided per film |
|---|---|
| Palette and surface | Which places or subjects the film covers, the widest framing |
| Typefaces and their roles | The images: who and what is drawn |
| Recurring marks (date stamp, footer, chapter and title card design) | The motifs (direction pack) |
| Caption style | Music moods per chapter, number of quote cards and timelines |

A change to the fixed column is a change to the channel and goes to the owner as a playbook change, with a style sample.

> **FILL IN:** The fixed items of this channel, as rows of the table above (e.g. "year cartouche, compass, footnote").

## Images

- One subject per image, placed to one side so captions fit in the empty side.
- People with no surviving or licensed picture are artistic interpretations; the description says so.
- No likeness of a living person unless licensed. No graphic violence.
- Made with Antigravity (`tools/agy_image.py`). Check every image at full size before it goes in: hands, faces, text, anachronisms. A wrong detail gets comments for the wrong reason.

> **FILL IN:** The image style in one paragraph, the prompt rules that keep it consistent, and how many images a film needs (e.g. "20 to 30 for a 35 minute film; at least two in the first 30 seconds").

## Motion

- Things grow, flow or draw from where they start. They never pop.
- Lines and flows move at the pace of the sentence that describes them.
- Labels fade up when named. They leave when the story leaves.
- Dates and counters change when the story's date changes, never silently.
- Easing is slow in, slow out. Nothing bounces. Nothing spins.

## Sound

| Layer | Rule |
|---|---|
| Narration | Always on top. Target -14 LUFS for the whole mix. |
| Music | Slow beds under the voice, ducked. One mood per chapter, changed at the chapter card. Build chapters: ambient to confident. Turn chapters: tense. The outcome: somber or resolved. Two seconds of silence before the biggest reveal is allowed and strong. |
| Effects | A few, tied to the look: a soft sound at chapter cards, a low hit on the big moment. Nothing else. |

> **FILL IN:** The music source and licence for this channel, and the effects that belong to its look (e.g. "licensed library X, plan covers this channel from the date Y; paper rustle at cards").

## Preview before render

Stills cost about a second each and need no render machine. `python tools/direction.py pack {{slug}} <video>` renders the cold open and the key scenes. Never queue a long render to find out what a scene looks like.

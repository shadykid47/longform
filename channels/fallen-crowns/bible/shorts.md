# Shorts

A Short is not a small documentary. It is one fact with a turn, told in under a minute to someone whose thumb is already moving. Different viewer, different script, different picture, different voice.

## Long film and Short, side by side

| | Long film | Short |
|---|---|---|
| Viewer | Chose to click, has 40 minutes | Did not choose, has one second |
| Hook | 5 seconds to stakes, 75 to the title | 2 seconds, 9 words or fewer |
| Structure | 8 chapters, open loops | Hook, build, turn, payoff that loops |
| Length | 40 to 60 min | 28 to 58 s, 75 to 140 words |
| Voice | Unhurried, 135 to 150 wpm | Close and quick, 150 to 170 wpm, speed 1.0 |
| Picture | 16:9 map, change every 8 to 12 s | 9:16, built for vertical, change every 3 s |
| Text | Captions at the bottom | Big captions in the centre, 2 to 4 words at a time |
| Ending | The door to the next film | The last line completes the first, so it replays |
| Goal | Minutes watched | Watched to the end, replayed, then the channel page |

## The script

1. **Hook, 0 to 2 s.** The payoff or the stakes, said flat. "The Mongols reached the edge of Europe undefeated. Then they left." No date, no name the viewer does not know, no question that can be answered "no".
2. **Build, 2 s to the middle.** Three or four fast facts, each a fragment or a short sentence, each with its own picture.
3. **Turn, at 40 to 60% of the runtime.** "But that is not why they left." This is where viewers drop; give them a new reason.
4. **Payoff.** The answer, with one number.
5. **Loop line.** The last sentence leads back into the first. On replay it reads as one thought.

Never: "Did you know", "In twelve forty-one", "Let me tell you", "like and subscribe", a list of dates, more than two names.

Truth still wins. A Short may compress, never overclaim. Every claim is in the long film's `factcheck.md` or has its own two sources.

## The picture

- **Vertical first.** The map is framed for 9:16: a tall slice (a north to south campaign, a river, a coast) or a tight push on one place. Not the wide film letterboxed onto a card.
- **First frame is a plate** or a full-bleed still, never an empty map. It shows without sound in the Shorts feed.
- **Something changes every 3 seconds or less:** a camera move, an arrow, a plate, a caption card.
- **Captions:** centre of frame, 2 to 4 words at a time, in the channel's capitals. Keep the bottom fifth and the right edge clear of text; the app's buttons sit there.
- **Antigravity stills** (`tools/agy_image.py`, 9:16) for the hook and for beats with no strong map picture. At most four, each 2 to 3 seconds.

## Two kinds

| Kind | What | When |
|---|---|---|
| Native | Written as a Short from a fact in the film, own narration, own vertical direction | The default. 3 to 4 per long film. |
| Cut | A 25 to 55 s moment from the film that already opens on a strong line | Only when the moment passes the hook test as it is. 1 to 2 per film. |

Each long film plans 4 to 6 Shorts in its direction brief (`shorts`), from different chapters, each with a different hook formula. The two cold opens that lost at the direction gate are the first candidates.

## How a Short feeds the long film

- The related-video link on every Short points to its long film.
- The title names the subject, not the channel: "Why the Mongols left Europe".
- The description's first line is the long film's title and link.
- No spoken call to action. The loop is the call to action; the link does the rest.
- Schedule: Shorts from a film start the day after it is published, one or two a day, never before.

## Judging a Short before it is made

Read the first line alone. Would a stranger stop? Read the last line and then the first. Does it loop? Cover the sound and look at the first frame. Is there a picture? If any answer is no, rewrite before rendering.

## How to make a native Short

Folder `videos/<film>/shorts/<short-id>/` holds `narration.txt` (75 to 140 words, one fact, hook first, loop last) and `scenes.json` (scene types and cues as in a long film, see `style/film.js`). Then:

```
.venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<film> <short-id> --check    # narrate, align, write the scenes doc, lint
.venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<film> <short-id> --stills   # sheet.jpg: a frame every 3 s; look at it
.venv/bin/python channels/fallen-crowns/short_build.py channels/fallen-crowns/videos/<film> <short-id>            # render, mix, <short-id>.mp4 + _reel.mp4, manifest entry (kind native, unapproved)
.venv/bin/python tools/direction.py lint-short fallen-crowns <narration.txt> [scenes-doc.json]                   # the lint alone
```

Vertical direction notes (renderer `v=1`, 1080x1920, done by the build):
- Camera zoom z shows 1080/(29.7 z) degrees of longitude by 1920/(40 z) of latitude: a tall slice, so use zoom 1.5 to 2.3 for a region and 0.6 to 1.1 for a continent. Move the camera every 3 s or so.
- Every map scene without `until` stays on screen: give labels, arrows, battles and rings an `until`, or they pile up.
- Big labels: `{"type":"label","screen":[540,640],"kind":"ox","style":{"size":38}}` (screen coordinates, y 300 to 1500). Labels and marks are scaled 1.4x in vertical. Keep text out of y > 1536 and x > 960.
- Plates: first frame should be a plate (`"at": -1` so it is already up at 0 s); default width is 1.45 x the frame, set `w` and `y` (the engravings carry their art in the lower half, `y` about 1000). Plate captions use screen coordinates (x 540).
- Captions are made by the build: 2 to 4 words, Cinzel capitals, centre. Chapter, title, timeline and units cards are not laid out for vertical; do not use them.
- Year cartouche sits top left, compass top right; they fade in at 0.2 s.
- Do not load the same moving plate under two names (memory); reuse one name in two scenes.

A Short in another look: when the fact lands better in a look from the channel's palette (animation.md, Insert styles), write `look.json` (`{"style": "<look>", "changes": [narration cues where a new picture appears]}`) and the Short's own page `page/index.html` instead of `scenes.json`. The same command checks, draws stills and renders it. Choose by the feeling the Short should leave, one look per Short; Shorts from the same film may differ.

## What we learned so far

The 9 Dec Königgrätz Short was sent back: it read as a slow mini-documentary on a static map. The Mongol film's first Shorts were centre crops of the wide film on a parchment card. Both are the same mistake: a long film made smaller. Shubham's rule from 10 Dec stands: Shorts are written for Shorts.

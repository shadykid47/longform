# Animation and sound

The look is fixed for the channel and described in full in `../STYLE.md` (the renderer reference). This page is what a director needs to know to use it.

## The look in one paragraph

An old campaign map on a general's table. One continuous parchment map; the camera moves across it and never cuts to another map. Coastlines and rivers in iron-gall ink, territories as oxblood washes that spread like ink, campaigns as tapered arrows with riders, engraved plates for people and places. Two typefaces: Cinzel capitals for powers and people, IM Fell italic for rivers, seas and notes. Gold only for small accents. No modern borders, ever.

This look is the channel's signature and part of its protection under YouTube's inauthentic-content rule: it is unlike any other channel in the group and unlike the genre's usual stock footage.

## What can change per film, and what cannot

| Fixed | Decided per film |
|---|---|
| Parchment, ink, oxblood, gold | Which regions the map covers, the widest framing |
| Typefaces and their roles | The plates: who and what is drawn |
| Year cartouche, compass, footnote | The motifs (direction pack) |
| Chapter and title card design | Music moods per chapter |
| Caption style | Number and placement of quote cards and timelines |

A change to the fixed column is a change to the channel and goes through Shubham as a playbook change, with a style sample.

## Plates

- Engraving style: ink, cross-hatching, oxblood wash on clothing only, flat parchment ground. Made with Antigravity (`tools/agy_image.py`), then `style/plates/ink_alpha.py`.
- One subject per plate, placed to one side so captions fit in the empty side.
- People with no surviving portrait are artistic interpretations; the description says so.
- No likeness of a living person. No graphic violence: a battle plate shows the charge, not the dead.
- Check every plate at full size before it goes in: hands, faces, flags, anachronisms (stirrups, armour and architecture must fit the century). A wrong helmet gets comments for the wrong reason.
- 20 to 30 plates for a 45 minute film; at least two in the first 30 seconds.

## Motion

- Territory spreads from its capital. It never pops.
- Arrows draw at the pace of the sentence that describes them.
- Labels fade up when named. They leave when the story leaves.
- The year cartouche changes when the story's year changes, never silently.
- Easing is slow in, slow out. Nothing bounces. Nothing spins.

## Sound

| Layer | Rule |
|---|---|
| Narration | Always on top. Target -14 LUFS for the whole mix. |
| Music | Slow beds under the voice, ducked. One mood per chapter, changed at the chapter card. Rise chapters: ambient to triumphant. Crack chapters: tense. The fall: somber. Two seconds of silence before the biggest reveal is allowed and strong. |
| Effects | Parchment at the open and at chapter cards, a low drum on battles, a heavier hit when the empire splits. Nothing else. |

**Music licence:** Fallen Crowns is on the Epidemic Sound safelist (Shubham, 11 Dec 2026), so the music catalog may give its films and Shorts Epidemic tracks, as well as Pixabay, the YouTube Audio Library and Incompetech tracks once they are in the library and approved (assets/music/sources.yaml `cleared_channels`).

**Music per scene:** a film's scenes.json and a Short's scenes.json take a `music` field: a need (`{"mood": [...], "energy": "low|mid|high|rising|falling", "feel": "low strings, war drums"}`), a track id, or a cue sheet `[{"at": cue, "need": {...}}, ...]` that changes the track where the story changes. Find what fits with `python tools/music.py find fallen-crowns --mood tense --feel "war drums"`. Taste (allowed moods, words to avoid or prefer, defaults) is the `music:` block in rules.yaml.

## Preview before render

Stills cost about a second each and need no render machine. `python tools/direction.py pack fallen-crowns <video>` renders the cold open and the key scenes; `node core/render/still.mjs` (Lemo-Opuscar) renders any single moment while directing. Never queue a long render to find out what a scene looks like.

# Animation and sound

The look is fixed for the channel and described in full in the channel's renderer reference. This page is what a director needs to know to use it.

## The look in one paragraph

The **Isometric Dossier**: an isometric world on Dossier paper, picked by Shubham on 9 Dec 2026 from six style tests ("merge this and the older design"; "not the cobalt one"). Two motion languages in one film: an iso world for systems, flows and places (one continuous world per chapter at 30 degrees, never rotated; the camera glides with log zoom, pans and pull-outs; solids arrive with a squash on landing), and flat paper exhibits for numbers, charts and quotes (a sheet lifts and flattens to fill the frame while a drawn pencil, bill stacks, calendar pages and stamps act inside). The ground is cream paper `#f0e6cf` with a light navy halftone vignette, grain and dust; dark beats use a navy night ground. Inks are paper, navy, yellow and red, plus green for money only: hero yellow `#f4b626`, kept green `#1f9467`, cost navy tint `#5f6680`, loss red `#d5342a` (below zero only, always hatched), compute navy `#1d2c52`, model navy tint `#aeb5c8`, people and context cream `#d9cfb4`. Type is the "Finance Terminal" set: Oswald Bold for headlines, Manrope ExtraBold for big numbers (halftone fill, offset shadow), Manrope for captions, IBM Plex Mono for labels, Caveat for pencil notes. Never used: cobalt, logos, real product renders, AI likenesses of real people, generic stock or text-card filler, bounce or spin. Full detail: `docs/mark2market-production-standard.md`.

This look is the channel's signature and part of its protection under YouTube's inauthentic-content rule: it must be unlike other channels in the group and unlike the genre's usual stock footage.

## What can change per film, and what cannot

| Fixed | Decided per film |
|---|---|
| Palette and surface | Which places or subjects the film covers, the widest framing |
| Typefaces and their roles | The images: who and what is drawn |
| Recurring marks (date stamp, footer, chapter and title card design) | The motifs (direction pack) |
| Caption style | Music moods per chapter, number of quote cards and timelines |

A change to the fixed column is a change to the channel and goes to Shubham as a playbook change, with a style sample.

Fixed on Mark2Market, as rows of the table above:

| Fixed | Decided per film |
|---|---|
| Ink map and hue meanings (hero, kept, cost, loss, compute, model, stone); no cobalt | The hero colour override for the film (`iso.json`) |
| Editorial furniture: EXHIBIT n.n chips, SOURCE pills, red stamps (ILLUSTRATIVE, REPORTED, ESTIMATE, PARAPHRASED, PROJECTED, NOT TO SCALE) | Which numbers get a scale reveal, which become flat exhibits |
| HUD: navy "CASE FILE: <short title>" chip, yellow chapter chip, REC dot and MARK TO MARKET | The hand-built cold open (`iso/designs/<video_id>-open.js`) and about 20 key scenes |
| Caption pill with yellow keywords, built from word timings | The photos and AI illustrations chosen |
| Faceless figures for people, no logos, labelled illustrations | The widest board and the motifs in the direction pack |

## Images

- One subject per image, placed to one side so captions fit in the empty side.
- People with no surviving or licensed picture are artistic interpretations; the description says so.
- No likeness of a living person unless licensed. No graphic violence.
- Made with Antigravity (`tools/agy_image.py`). Check every image at full size before it goes in: hands, faces, text, anachronisms. A wrong detail gets comments for the wrong reason.

**Image style.** Two kinds of picture. (1) About 20 Antigravity illustrations per film on scenes with no strong picture, in the channel's isometric infographic style, each labelled "ILLUSTRATION . AI-GENERATED (ANTIGRAVITY) . NOT A PHOTO". The prompt describes the subject only (one sentence: the subject and its action); the style is added in code, so never describe style, never ask for text or numbers in the picture, never ask for a real person. Each image depicts its sentence literally ("a $20 bill slides into a phone", not "money"). (2) Licensed Wikimedia Commons photos (CC0, public domain, CC BY or CC BY-SA) of the real places and filings the script names, printed as navy halftone on a photo card with the credit on screen. Every image is logged in `assets/IMAGE-SOURCES.md` and the per-video `media/photos.json`. A film also carries 20 to 30 plots wherever the script has numbers, and at least two full images in the first 30 seconds. Clips: none by default; Kling costs credits, so quote the cost to Shubham first.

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

**Music and effects.** Epidemic Sound beds, one per chapter by mood, ducked under the voice, with an Epidemic stinger or riser at every chapter change. Mark2Market must be on the Epidemic safelist before upload (owner-checklist.md, item 3). The alternatives are our own ACE-Step tracks (`generated` in rules.yaml `music.sources`; each one approved by Shubham on the Music page), Pixabay, and the YouTube Audio Library (YouTube only: never in a Reel). Effects belong to the look: iso events use material foley (coin, clink, tile, wood block, tick, plink, slide, cut, servo, marimba, hum); paper exhibits use stamp, paper, pencil, type, whoosh, hit, tick, pop, bell, shutter and thud. A sound on every on-screen event. Master -14 LUFS, true peak at or below -1 dBTP, checked with earshot.

## Preview before render

Stills cost about a second each and need no render machine. `python tools/direction.py pack mark2market <video>` renders the cold open and the key scenes. Never queue a long render to find out what a scene looks like.

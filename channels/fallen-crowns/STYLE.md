# Fallen Crowns: animation style and narration

Set up 8 Dec 2026 as a style test. Production waits for the launch gate in docs/multi-channel-sop.md.

## Look: the inked campaign map
An old campaign map on a general's table. Everything happens on one continuous parchment map, and the camera moves across it. The map never cuts to a different map.

- **Paper.** Parchment #E8D9B5 with soft brown stains that move with the map, plus fine paper fibres and burnt edges fixed to the screen.
- **Geography.** Real coastlines, lakes and rivers from Natural Earth 1:50m (public domain), drawn in iron-gall ink #2B2118 with a slight hand wobble. Seas use concentric water-lining, like engraved charts. **No modern borders, ever.**
- **Terrain.** Ink hill symbols along the real ranges, conifer marks for forest, stippling for desert.
- **Power.** A territory is a hand-wobbled oxblood (#7A1F1F) frontier with a colourist's wash band inside it, like a hand-coloured atlas. It spreads from its capital like an ink blot. Older extents fade out as the new one spreads.
- **Campaigns.** Tapered oxblood arrows with a barbed head draw on along the route. Three horse-tail standards ride at the arrow's head. Retreats are dashed ink lines.
- **Battles.** Crossed sabres with gold guards, captioned with place and exact date in italic.
- **Frontiers that split an empire.** Dotted oxblood lines drawn on one after another.
- **Type.** Cinzel (letter-spaced capitals) for powers, regions and people. IM Fell English italic for rivers, deserts, seas and notes. No outlines, no shadows. Both fonts are OFL; licences are in style/fonts/.
- **HUD.** "ANNO DOMINI" year cartouche bottom-left: the old year lifts away and the new one rises in. Compass rose bottom-right. One small line, "Boundaries and routes approximate · coastlines: Natural Earth".
- **Chapter / title card.** The map sinks under a parchment veil. A cracked gold crown sits above the title in engraved Cinzel, with an oxblood rule and an italic subtitle.
- **Gold #A8843A** is used only for small accents: the crown, sabre guards, standard finials, the cartouche corners.

Mark2Market's halftone dossier shares none of this: no halftone, no slab type, no captions bar, no HUD chips. That keeps the channels distinct under the "inauthentic content" guardrail.

## Characters (added 8 Dec 2026)
- **Source (from 8 Dec):** Google Antigravity via `tools/agy_image.sh` (no per-image cost; 1376×768). Sources are in `style/plates/agy_src/`, transparent versions in `style/plates/agy/`, and they are the default set. The Kling test set (with moving clips) is kept and renders with `?set=kling`. Antigravity sometimes adds a drawn frame despite "no border": crop it before `ink_alpha.py`.
- **Plates.** Hand-inked engraving illustrations (19th-century history-book plate look): iron-gall ink, cross-hatching, oxblood wash on clothing only, flat parchment ground. Generated with Kling (`kling-image-v4_0`, 16:9, 2k, 4 credits each) after Antigravity's image backend failed. Prompt template: see the five prompts behind `style/plates/*.png` (kurultai, khan, archer, city, legnica).
- **Moving plates.** Kling `kling-video-v3_0_turbo` image-to-video, 5 s 1080p, 50 credits each, prompted "static camera, keep every ink line, subtle living motion". The khan test kept the engraving style.
- **Compositing.** `style/plates/ink_alpha.py` turns the parchment ground transparent (colour-to-alpha against the plate's own paper), for stills and for video frames. `fc.plate()` inks a plate onto the map with a noise-edged bloom, feathers its edges, and plays moving plates once, then holds the last frame. `fc.wash()` lays parchment over the map while a full plate is up; the year cartouche, compass and footnote step back.
- **Two kinds of beat.** *Full plate*: the map steps back, captions sit in the plate's empty side (names in Cinzel, dates/notes in IM Fell italic). *Rider*: a figure glides over the live map (the horse-archer at "broken into northern China").
- **Riders on the map.** `fc.riders()` draws squads of small inked horse-archers galloping (code-animated gait) behind every campaign arrow, in place of the old static standards.
- Real historical people are artistic interpretations; no authentic portrait of Genghis Khan exists. Say so in the description.

## Narration
- Kokoro, British male, speed 0.88, 0.28 s between sentences and 0.75 s between paragraphs. That works out to about 135 wpm.
- Candidates: bm_george, bm_fable, bm_lewis, am_onyx, am_michael, bm_daniel (samples/fallen-crowns/voices/). bm_george is provisional until Shubham picks one.
- Write numbers the way they are spoken ("twelve forty-one"), because Kokoro reads "1241" as a cardinal number.

## Sound
- Music: slow somber/ambient beds under the narration. **Needs its own licence.** The Epidemic Creator plan only clears Mark2Market.
- SFX: parchment rustle at the open and on chapter cards, a low drum hit on battles, a heavier hit when an empire splits. Nothing else.

## Files
- `style/fc.js`: style primitives (map, terrain, territories, arrows, armies, labels, HUD, finish).
- `style/sample.js`: direction for the style test, keyed to narration words.
- `style/index.html`: page for the Lemo-Opuscar renderer (`window.DUR`, `window.render(t)`).
- `style/data/geo.js`: clipped and simplified Natural Earth data.
- `sample/narration.txt`, `sample/voices.py` (auditions), `sample/build.py` (narration → word times → render → mix → `samples/fallen-crowns/style-test_<voice>.mp4`).

## Before this becomes a production renderer
1. Generic scene types driven by scenes JSON (map move, territory, campaign, battle, city, timeline, quote, chapter card), like the dossier port.
2. Sourced historical extents per period. The sample's polygons are approximate sketches, and real videos need cited boundaries.
3. Register it as a pipeline stage and add per-channel config loading to run.py.
4. A music licence for the channel.

## Scene engine (added 8 Dec 2026)

A full video is a folder `channels/fallen-crowns/videos/<id>/` holding `narration.txt` and `scenes.json`. Build it with:

    .venv/bin/python channels/fallen-crowns/build.py channels/fallen-crowns/videos/<id> [--voice bm_george]

- Scene types and their fields are listed at the top of `style/film.js`: camera, terrain, territory, campaign, frontier, battle, city, ring, label, year, plate, chapter, quote, timeline, title.
- Times can be seconds or narration cues: `"word"`, `"word#2"` (second time it is spoken), `"word+1.2"`, `"end-5"`. A cue for a word that isn't spoken stops the build with the scene path.
- The build writes narration.wav, words.json, picture.mp4, final.mp4 and captions.srt into the folder. It skips any step whose file exists; delete the file to redo it.
- Captions are burned in and also written as `captions.srt`.
- Quotes must be real and sourced; never invent one.
- `videos/mongol-test/` is the style test ported onto the engine (reference example). `style/scenes/cards-demo.json` previews the chapter, quote and timeline cards.
- The original hand-directed `style/sample.js` still renders with `f=sample`.

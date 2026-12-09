# Mark2Market iso renderer: the "Isometric Dossier" look

This renderer replaces the Halftone Dossier from the video `ai-startups` (released 17 Dec) on.
On 9 Dec 2026 Shubham asked for a mix of the iso look and the old Dossier ("merge this and the older design"; "not the cobalt one").
This folder now renders that hybrid. `../dossier/` is untouched, so older videos still re-render from it.

It turns one video's timed scene JSON into chapter renders, using two motion languages:
- **Iso world** for systems, flows and places:
  - one continuous isometric world per chapter
  - boards joined by dashed routes
  - the camera glides between boards with log zoom: no hard cuts
- **Flat paper exhibits** (`paper/`) for numbers, charts, quotes and one-line claims:
  - each exhibit is a sheet lying on a board
  - the camera pushes down onto it, and the sheet lifts and flattens to fill the frame (an affine card → screen interpolation)
  - inside, the paper acts in the Dossier's grammar: a drawn pencil draws the chart on a taped card, bills peel, calendar pages tear, numerals pop, stamps slam
  - the sheet then folds back onto its board; back-to-back exhibits change with a dot wipe

The whole picture is printed in the Dossier's skin:
- paper ground with grain
- navy halftone screens on the iso side faces
- Type: font set "Finance Terminal" (Oswald Bold headlines, Manrope ExtraBold numbers, Manrope captions, IBM Plex Mono labels, Caveat notes); families `M2M Head/Num/Sans/Mono` in index.html
- EXHIBIT chips, navy SOURCE pills and rubber stamps
- the case-file HUD
- the navy caption pill with yellow keywords

Rendering is done by Lemo-Opuscar (`core/render/video.mjs`, `still.mjs`, `events.mjs`) with `--q "ch=chNN"`.

```sh
NO_GATE=1 WORKERS=2 nice -n 10 sh channels/mark2market/iso/build.sh ai-startups ch07   # one chapter -> videos/<id>/iso/preview_ch07.mp4
sh channels/mark2market/iso/build.sh ai-startups                                    # all (draft gate) -> videos/<id>/final_iso.mp4
```

## Files

| file | role |
|---|---|
| `index.html` | page contract: `window.DUR / render(t) / READY / EV / CAPS / TEXTS` (query: `noflat=1` turns the paper exhibits off, `nopaper=1` drops the grain) |
| `film.js` | `makeFilm(S, meta)`: acts, world layout, camera, flat-exhibit lift/fold and dot wipes, paper ground, captions, HUD |
| `paper/exhibits.js` | flat paper exhibits: stat (numeral + bill stack / tear-off calendar / pencil bar / red tint flip), chart (pencil on a taped card, donut), quote (night slip), headline (Alfa Slab + red pencil underline, or a notice slip with a stamp) |
| `paper/engine.js`, `paper/charts.js`, `paper/props.js` | copies of `dossier/engine.js`, `charts.js` and `props.js`; `C.cobalt` is re-inked navy, and the centre fold is removed |
| `renderers.js` | generic renderers, one per scene type |
| `charts.js` | chart renderers |
| `tableaux.js` | stock-scene prop tableaux |
| `engine.js` | iso engine, from the style test, plus vertical squash in `push` |
| `props.js` | prop kit |
| `ui.js` | 2D furniture in the Dossier skin (same API as before): mono labels, Oswald headers with EXHIBIT chips, Manrope halftone numerals, Caveat notes + pencil, navy source pills, rubber stamps, caption pill, case-file HUD |
| `pal.js` | Dossier inks and the hue meanings |
| `designs/` | hand designs keyed by scene id; see DESIGN-API.md |
| `media.js` | photo cards (licensed photos + AI illustrations) from the video's staged `media/live/photos.json`; see "Images" |
| `prep.py` | stages `videos/<id>/media/` into `media/live/`; copies `videos/<id>/scenes/ch??.json` to `scenes/` and writes `scenes/meta.json` (chapter titles from `outline.json`, HUD file chip from the title, mood from `moods.json`, picture length per chapter from `state.chapter_starts`) |
| `mix.py` | soundtrack |
| `sfxbank.py` | procedural foley bank in `sfx/` |
| `build.sh` | gate → prep → render → events → mix → concat → mux |
| `fonts/` | Oswald-Bold, Manrope Semi/Bold/ExtraBold (static instances of the OFL variable fonts), IBM Plex Mono Medium/SemiBold/Bold, Caveat; OFL texts beside them. Alfa Slab/Bagel/Archivo/JetBrains/Jost files are no longer loaded |

Per-video overrides go in `videos/<id>/iso.json`, e.g. `{"hero": "#f4b626", "file": "CASE FILE: AI'S MONEY PROBLEM"}`.

## Images (photo cards)

Licensed real photos (Wikimedia Commons) and labelled AI illustrations (Google Antigravity) can replace generic `stock` scenes.
They are stored **per video**, because scene ids repeat across videos:

| path | what |
|---|---|
| `videos/<id>/media/photos.json` | the mapping: one entry per image, with `scene_ids` (format in `tools/iso_images.py`) |
| `videos/<id>/media/ai/` | AI illustrations |
| `videos/<id>/media/photos/` | licensed photos |
| `iso/media/live/` | staging copy written by `prep.py` for the current video (do not edit; a video with no `photos.json` gets an empty folder and renders without cards) |

On screen (`media.js`, loaded by `index.html`; `?nomedia=1` turns it off; hand designs win on the same id):
- The image is printed as a navy duotone halftone on card (no cobalt): a taped card with a slight tilt and an offset navy shadow.
- The credit sits under the image. Photos show "PHOTO: AUTHOR / WIKIMEDIA COMMONS · LICENCE". AI images show "ILLUSTRATION · AI-GENERATED (ANTIGRAVITY) · NOT A PHOTO" plus an ILLUSTRATION chip.
- A yellow label chip shows the entry's `caption` (or `labels[scene_id]`).
- There are two stagings, alternating within a chapter (force one with `"stage": "dive"` or `"stand"`):
  - **dive**: a flat paper exhibit. The sheet lies on its board, the camera pushes down and the sheet lifts to fill the frame, then the print drops in with an overshoot.
  - **stand**: the card stands on a plinth on the scene's iso board, facing the camera. It drops in with a squash and the camera drifts.
- Both have a slow Ken Burns push toward `focus` inside the image window.

Workflow for a new video:
1. `python3 tools/iso_images.py candidates <id>` lists the stock scenes. Skip ids that a hand design covers, including scenes inside a design's `span`.
2. Write a plan: `[{"id": "ai_x", "scene_ids": ["ch03_s010"], "caption": "...", "prompt": "..."}]`.
   - Generic subjects only: no faces, logos, readable text or real events.
   - Then run `python3 tools/iso_images.py gen <id> plan.json`. It calls `tools/agy_image.sh` one image at a time, skips files that already exist, and upserts `photos.json`.
   - Look at every image and delete or regenerate bad ones.
3. Real photos:
   - Download them from Wikimedia Commons into `media/photos/`. Use only CC0, public domain, CC BY or CC BY-SA, checked on the file page or through the Commons API.
   - Add their entries by hand: author, licence, licence_url, source_url, commons_curid, scene_ids, caption.
   - Photograph places and buildings the narration names. No private individuals.
4. Run `python3 tools/iso_images.py stub <id>` and paste its output into `assets/IMAGE-SOURCES.md`.
5. Run `python3 tools/iso_images.py credits <id>`. It writes `videos/<id>/photo-credits.md` (CC BY / BY-SA lines + the AI disclosure) for the YouTube description.
6. Run `prep.py` (or `build.sh`, which runs it), take stills at every image scene, and check that no "design failed" line appears.

## Inks (one meaning per hue, whole channel; no cobalt)

| name | ink | means |
|---|---|---|
| hero | `#f4b626` Dossier yellow | the video's subject, "this one". Reserved. Titles extrude in it; big numerals print in it. |
| kept | `#1f9467` Dossier green | money kept or received: revenue, profit, margin, cash (green stays money-only) |
| cost | `#5f6680` navy 60 % tint | money paid out: cost, burn, spend, capex, bills |
| loss | `#d5342a` Dossier red | below zero only (losses, negative margins), always hatched; loss exhibits flip the ground to red dots |
| compute | `#1d2c52` navy | chips, data centres, cloud, power (the darkest solid) |
| model | `#aeb5c8` navy 30 % tint | AI models, labs, software, apps |
| stone | `#d9cfb4` pale cream | context, other players, people, neutral structure |

- Ground: paper `#f0e6cf` with a light navy halftone vignette and a faint yellow halo. Night ground: navy `#14213d` with `#33466f` dots, for chapter titles and quotes.
- Ink `#14213d` (navy), card `#f8f1de`.
- `engine.js printInk` re-inks every low-saturation colour (props' greys and off-whites) as a navy-on-paper duotone. Side faces get a navy halftone screen (`Iso.halftone`; `iso.dots = false` turns it off).
- `hueOf(label)` maps words to a hue in this order: loss, cost, kept, compute, model.
- Unlabelled chart series use greys, and the chart's `highlight` takes yellow.
- Red also prints the stamps and the red half of the pencil, as in the Dossier.

## How each scene type renders

Designs (`designs/`) take precedence and stay in the iso world.
Generic **stat**, **chart**, **quote** and one-line **text_card** scenes become flat paper exhibits (see `paper/exhibits.js`).
- A one-line text card has no `→`, `·`, `=`, "vs", numbering or list, and is ≤ 58 characters.
- `?noflat=1` brings back the iso versions described below.
- Everything else stays iso.

- **title**: a 28 × 12 chapter board. The chapter title drops in as extruded yellow 3D letters (IBM Plex Mono) on the night ground, then a plinth and a pin "ACT n · CHAPTER NN".
- **text_card**: the layout is picked from the text's shape:
  - `A → B → C` becomes a flow of stations with a coin token travelling the route
  - lists (`·`, commas after a colon, "vs", short sentences) become plates along the diagonal, each with a prop and a pin
  - numbered items and equations get their own layouts
  - anything else becomes a headline card with a leader to a keyword tableau
  - consecutive scenes with the same prompt merge into one board
- **stat**: the value is parsed and drawn by kind. In every case a big Manrope numeral, label and source pill sit beside it.
  - % → Isotype tiles, stacks or a slab; over 100% overflows in red
  - "<"/"under" → a dashed ceiling
  - negative → a ledge with a hatched red block below zero
  - × → two blocks
  - counts → a crowd of figures
  - "None" → a dashed empty box
  - money → coins, cash bricks, a tower or a vault
- **chart**: header card (title, ILLUSTRATIVE stamp, source chip). Each mark lands when its label is spoken. After the last mark, the non-highlight marks desaturate.
  - bar → blocks, stacks or pillars on the diagonal, values on top, with a zero-baseline note
  - hbar → slabs out of a wall
  - line and step → an iso ribbon: the ink line draws first, posts and values follow, then the ribbon fills
  - donut → a split slab or a stacked tower, alternating; whole-number shares with a total ≤ 40 become an Isotype grid (1 cube = 1 unit) with a legend
  - annotations become pins
- **quote**: a faceless figure on a plinth with a speech block, plus a quote card with the attribution, the source chip and a PARAPHRASED/REPORTED stamp when relevant. A quote with no source shows no chip.
- **map**: land prisms with stations for each node of the prompt (`A -> verb -> B`), verb labels on the edges, a source chip and "NOT TO SCALE".
- **stock**: a prop tableau chosen by keywords in the prompt, then in the narration. There are 33 tableaux in 14 groups: compute, chips, code, apps, money, markets, offices/people, time, growth, roads, energy, gym, print, AI.
  - No tableau repeats back to back, and no hero prop appears more than twice per chapter.
  - A proper noun from the narration labels it as plain text.

Rules applied everywhere:
- Numbers come only from the scene JSON; nothing counts up.
- Captions are the Dossier pill (Manrope Bold, ≤ 40 px, navy, yellow keywords) at y ≈ 985, built from `words_t`.
- HUD: "CASE FILE: …" + chapter chip (top left), REC dot + MARK TO MARKET (top right). Colours flip on night scenes.
- Paper exhibits and iso header cards carry EXHIBIT n.n (numbered per chapter over stat/chart scenes).

## Sound

- Narration on chapter offsets.
- Epidemic music bed per chapter by mood (`scenes/moods.json`), ducked under speech.
- A stinger at each chapter change, with the bed dipped.
- A sound per renderer event:
  - Epidemic recordings for whoosh, pop, paper, pen/pencil, thud, stamp, hit, bell, type and shutter (the Dossier set, used by the paper exhibits)
  - the procedural bank for coin, clink, tile, wooden block, tick, plink, slide, cut, servo, marimba, rattle and hum
- Mastering is two-pass loudnorm to −14 LUFS / TP −1.5 on the WAV alone, then a length check (ffmpeg 6.1), then AAC 192k at mux. The result reads ≤ −1 dBTP.
- `--only chNN…` mixes a subset for previews.

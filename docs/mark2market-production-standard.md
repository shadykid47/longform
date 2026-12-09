# Mark2Market production standard (mandatory for every video)

Set by Shubham on 2026-12-08, from the NVIDIA "12 Days" build. Every Mark2Market long video ships in this form. A video that skips any step is not ready for approval.

## Picture: Isometric Dossier renderer (`channels/mark2market/iso/`)
Shubham picked the Isometric Infographic look on 2026-12-09 from 6 style tests (`channels/mark2market/style-tests/`), then asked the same day for a mix of it and the old Halftone Dossier ("merge this and the older design"; "not the cobalt one"). The result is the **Isometric Dossier** look, from `ai-startups` on. `nvidia-doc` shipped in the pure Dossier look (`channels/mark2market/dossier/`), which stays untouched for re-renders of older videos.

1. **Two motion languages in one film.**
   - **Iso world** for systems, flows and places (the stack, data centres, money routes, lists, maps, stock scenes, chapter titles). One continuous isometric world per chapter (30°, never rotated): the camera glides between boards with log zoom, pans, pull-outs, cutaways, scale reveals and focus + context. Solids arrive by motion with a squash on landing.
   - **Flat paper exhibits** for numbers, charts, quotes and one-line claims (`iso/paper/exhibits.js`, ported from the Dossier). Each exhibit is a paper sheet lying on an iso board. The camera pushes down onto it and the sheet lifts and flattens to fill the frame. Inside, the camera is locked and the paper acts: a drawn pencil draws the chart axes and bars on a taped card and writes the values in Caveat, bills drop onto a stack and the top one peels off, calendar pages tear off and fly away, halftone numerals pop, stamps slam with a shake, and the ground tint flips to red dots on losses. Back-to-back exhibits change with a Dossier dot wipe. The last one folds back onto its board and the camera glides on.
   - Builds land on spoken words: 2–4 per scene. Lines lead and solids follow. Accumulation speeds up.
2. **Print skin (from the Dossier).**
   - The ground is Dossier paper (`#f0e6cf`) with a light navy halftone vignette, a faint yellow halo, paper grain and dust over everything. Dark beats (chapter titles, quotes) use the navy night ground.
   - Iso side faces carry a navy halftone screen, dense on one face and light on the other. Tops stay clean.
   - Type (font set "Finance Terminal", picked 2026-12-09): headlines in Oswald Bold, big numbers in Manrope ExtraBold (halftone fill, offset shadow), captions and body in Manrope, labels in IBM Plex Mono, pencil notes in Caveat. All OFL, in `iso/fonts/`.
   - Editorial furniture: yellow EXHIBIT n.n chips on every plot (numbered per chapter), navy SOURCE pills, red rubber stamps (ILLUSTRATIVE, REPORTED, ESTIMATE, PARAPHRASED, PROJECTED, NOT TO SCALE…).
   - HUD: navy "CASE FILE: <short title>" chip, yellow chapter chip, blinking red REC dot and MARK TO MARKET.
   - Captions: navy pill with yellow keywords (numbers, $, %, names), built from the word timings.
3. **Inks: no cobalt** (`iso/pal.js`). Only paper/cream, navy, yellow and red, plus green for money only. The hue meanings are kept by remapping:
   - **hero → yellow `#f4b626`:** the subject. Reserved. It can be overridden per video in `videos/<id>/iso.json`.
   - **kept → green `#1f9467`:** revenue, profit, margin, cash.
   - **cost → navy 60 % tint `#5f6680`:** cost, burn, capex.
   - **loss → red `#d5342a`:** below zero only, always hatched.
   - **compute → navy `#1d2c52`:** chips, data centres, cloud, power. This is the darkest solid.
   - **model → navy 30 % tint `#aeb5c8`:** models, labs, software, apps.
   - **stone → pale cream `#d9cfb4`:** context, people, neutral.
   - Every grey or off-white used by a prop is re-inked automatically as a navy-on-paper duotone.
4. **Cold open hand-directed.** The first ~90 s is hand-built for each video: write `iso/designs/<video_id>-open.js`, gated on `K.meta.video === '<video_id>'` because scene ids repeat across videos. The reference is `iso/designs/open.js` for ai-startups.
5. **Key scenes hand-designed.** Hand-design about 20 key moments per video in `iso/designs/<video_id>-*.js`, gated on `K.meta.video`, and register them in `iso/designs/index.js`. The API is in `iso/DESIGN-API.md`; spread the moments across the acts. Key numbers get bespoke iso scale reveals. Generic numbers become flat exhibits.
6. **Plots wherever the script has numbers.** Aim for 20–30 per video.
   - Every plotted number must come from the script or the fact-check report.
   - No interpolation, no invented points, and no counting up through in-between values.
   - Every number carries a source pill. Analyst framings carry an ILLUSTRATIVE stamp, and scale drawings say NOT TO SCALE.
7. **Images in every video.**
   - **AI images:** about 20 Antigravity images on generic stock scenes (`tools/agy_image.sh`, one call at a time). Each is labelled "ILLUSTRATION · AI-GENERATED (ANTIGRAVITY) · NOT A PHOTO".
   - **Real photos:** licensed Wikimedia Commons photos (CC0, public domain, CC BY or CC BY-SA) of real places the script names, credited on screen.
   - **Records:** the per-video map is `videos/<id>/media/photos.json`. Log every image in `assets/IMAGE-SOURCES.md`. Put CC BY credits in `videos/<id>/photo-credits.md` for the description.
   - **Clips:** none by default. Kling clips cost credits, so quote the cost first.
8. **Objects and people.** No logos: company names appear as plain text. Objects are generic chips, racks, phones and bills, never real product renders. People appear only as faceless figures.
   - Real photos and press clippings may appear only if they are licensed and logged in `assets/IMAGE-SOURCES.md` / `assets/PRESS-SOURCES.md`. They go on a halftone photo card standing on a board or exhibit, with the credit on screen.
9. **Variety.** No prop may repeat more than twice per chapter, and no tableau may repeat back to back. Money stats alternate between the bill stack and a plain numeral.

10. **Sync and direction (added 9 Dec 2026 from the sync QA work; targets to be confirmed by Shubham).**
   - The picture shows what the narration says when it says it. `scenes/chNN.json` carries a `direction` per scene: what is on screen and the word that cues it.
   - No generic stock or text-card filler: every scene is either a hand design, a flat exhibit, a licensed photo of the thing named, or an AI image that depicts the sentence literally.
   - Before the draft gate, run the sync QA (`node tools/qa_sync/collect.mjs` + `python tools/qa_sync/report.py`, see `reports/sync-qa/`). Targets: ≥ 90 % of spoken key terms on screen within 3 s, 0 % generic runtime, no build-free stretch over 8 s, every on-screen number spoken or sourced.
   - ai-startups ch10 is the reference rework (`iso/designs/ai-startups-ch10.js`): key terms on screen 66 % → 83 %, generic runtime 66 % → 0 %.
11. **Narration.** Kokoro through `pipeline/narrate.py` (config `tts.engine: narrate`): one take per sentence, checked by speech recognition and redone when it drifts, names from `assets/lexicon.yaml`, paced pauses (longer after questions and paragraphs, a beat before short punchlines). Read `audio/narration-qa.md` after the tts stage and add any flagged names to the lexicon.

## Sound
1. **Music:** Epidemic Sound beds, one per chapter by mood, ducked under narration (`assets/music/`).
2. **Transitions:** an Epidemic stinger or riser at every chapter change (`assets/music/stingers/`).
3. **SFX:** a sound on every on-screen event. Iso events use material foley (coin, clink, tile, wood block, tick, plink, slide, cut, servo, marimba, hum) from `iso/sfx/`. Paper exhibits use the Dossier set: stamp, paper, pencil, type, whoosh, hit, tick, pop, bell and shutter. Thud is also used. The recordings are Epidemic (`assets/sfx/epidemic/<type>/`).
4. **Master:** −14 LUFS, true peak ≤ −1 dBTP. Check timing and loudness with earshot.
5. **Safelist:** Mark2Market must be on the Epidemic safelist before upload.

## Content rules (unchanged, still binding)
- **Narration:** the channel voice only. Never synthesize a real person's voice.
- **Real people:** only in licensed real photos. Never in AI likenesses. Never show private individuals linked to allegations. For NVIDIA, that means no images of Alice Huang.
- **Allegations:** every allegation stays attributed on screen, exactly as narrated.
- **Fact-check:** a human fact-check before render. No AI presenter on finance topics.
- **Approval:** never upload without `state.approved == True` (Shubham runs `python run.py approve <id>`).

## Build
`sh channels/mark2market/iso/build.sh <video_id>` runs the chapter renders, the events export, `iso/mix.py` (soundtrack) and the mux. It writes `channels/mark2market/videos/<id>/final_iso.mp4`.
- The draft gate (dashboard) must be approved first; `NO_GATE=1` is for test videos only.
- Allow about 80–95 min for a full ~28-min video on the render server (WORKERS=3, libx264).
- Don't edit `iso/` files while a build runs: the render reads them live.
- When a chapter changes, re-run with that chapter only (`REDO=1 ... build.sh <id> chNN`).
- Upload, the final gate and the dashboard review use `final_iso.mp4` first, then `final_dossier.mp4` (older videos), then `final.mp4`.
- The server has ffmpeg 6.1. Lemo-Opuscar's `core/render/mux.sh` needs ffmpeg 7, so `iso/build.sh` masters with ffmpeg-6-safe commands instead.

## Package (thumbnail and description)
- **Thumbnail:** `.venv/bin/python channels/mark2market/dossier/thumbnail.py <licensed photo> channels/mark2market/videos/<id>/thumbnail.jpg --big='<figure>' --line='<3 words>' --crop x0 y0 x1 y1`. This prints the photo as navy halftone with the 5 inks. Prefer a CC0 or public-domain photo, then CC BY; avoid BY-SA for the thumbnail. Set `"thumbnail_custom": true` in `package.json` so `package` keeps it.
- **Description:** `package` appends the chapters, the CC BY and CC BY-SA photo credits (photos in `channels/mark2market/dossier/media/photos.json` with `scene_ids`, linked by `commons_curid`) and the AI-illustration disclosure. It stops if the description is over YouTube's 5000-character limit.
- **Upload file:** `upload` sends `final_iso.mp4`, else `final_dossier.mp4`, else `final.mp4`.

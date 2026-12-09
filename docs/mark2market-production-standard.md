# Mark2Market production standard (mandatory for every video)

Set by Shubham on 2026-12-08, from the NVIDIA "12 Days" build. Every Mark2Market long video ships in this form. A video that skips any step is not ready for approval.

## Picture: Halftone Dossier renderer (`channels/mark2market/dossier/`)
1. **The look.** Paper ground, 5 inks (paper, navy, cobalt, yellow, red; green only for up/good), halftone dots, and the HUD (case file, chapter chip, REC, docket where relevant). Captions are built from the word timings.
2. **Cold open hand-directed.** The first ~90 s is a hand-built, pilot-quality sequence: 2–4 builds per scene, landing on spoken words (see `channels/mark2market/dossier/pilot_open.js`).
3. **Key scenes hand-designed.** Hand-design about 20 key moments per video (`channels/mark2market/dossier/designs/*.js`, see `channels/mark2market/dossier/DESIGN-API.md`). Spread them across the acts.
4. **Plots wherever the script has numbers.** Aim for 20–30 charts or custom plots per video: waterfalls, timelines, pictograms, scenarios. Every plotted number must come from the script or the fact-check report. No interpolation and no invented points. Every plot carries a source chip.
5. **Real-world media.**
   - **Photos:** licensed only (Wikimedia Commons CC0/PD/CC-BY/CC-BY-SA, US-government public domain, company press kits).
   - **News clippings:** verbatim headlines with the outlet name always shown.
   - **Posts:** official or public accounts, verbatim.
   - Everything goes through the halftone treatment, with the credit on screen.
   - Log every item in `assets/IMAGE-SOURCES.md` / `assets/PRESS-SOURCES.md`. Put CC-BY attributions in the YouTube description.
6. **AI images only for generic scenes.** Use them only when no real asset fits (racks, chips, weather, places in general).
   - Try the tools in this order: Google Antigravity (`agy`), then Kling, then Higgsfield.
   - Quote the credit cost before a paid batch.
   - Every AI image gets an "ILLUSTRATION" chip.
7. **Generic stock scenes are the last resort.** No prop may repeat more than twice per chapter.

## Sound
1. **Music:** Epidemic Sound beds, one per chapter by mood, ducked under narration (`assets/music/`).
2. **Transitions:** an Epidemic stinger or riser at every chapter change (`assets/music/stingers/`).
3. **SFX:** an Epidemic SFX on on-screen events: stamp, hit, paper, pencil, typewriter, whoosh, tick, pop, bell, shutter (`assets/sfx/epidemic/<type>/`). Earshot sounds are used only where Epidemic has nothing.
4. **Master:** −14 LUFS, true peak ≤ −1 dBTP. Check timing and loudness with earshot.
5. **Safelist:** Mark2Market must be on the Epidemic safelist before upload.

## Content rules (unchanged, still binding)
- **Narration:** the channel voice only. Never synthesize a real person's voice.
- **Real people:** only in licensed real photos. Never in AI likenesses. Never show private individuals linked to allegations. For NVIDIA, that means no images of Alice Huang.
- **Allegations:** every allegation stays attributed on screen, exactly as narrated.
- **Fact-check:** a human fact-check before render. No AI presenter on finance topics.
- **Approval:** never upload without `state.approved == True` (Shubham runs `python run.py approve <id>`).

## Build
`sh channels/mark2market/dossier/build.sh <video_id>` does the chapter renders, the events export, `channels/mark2market/dossier/mix.py` (Epidemic soundtrack) and the mux, producing `channels/mark2market/videos/<id>/final_dossier.mp4`. Allow about 50 min for a full 35-min render on the M-series Air. When a chapter changes, delete its `channels/mark2market/videos/<id>/dossier/chNN.mp4` and re-run with that chapter only.

## Package (thumbnail and description)
- **Thumbnail:** `.venv/bin/python channels/mark2market/dossier/thumbnail.py <licensed photo> channels/mark2market/videos/<id>/thumbnail.jpg --big='<figure>' --line='<3 words>' --crop x0 y0 x1 y1`. This prints the photo as navy halftone with the 5 inks. Prefer a CC0 or public-domain photo, then CC BY; avoid BY-SA for the thumbnail. Set `"thumbnail_custom": true` in `package.json` so `package` keeps it.
- **Description:** `package` appends the chapters, the CC BY and CC BY-SA photo credits (photos in `channels/mark2market/dossier/media/photos.json` with `scene_ids`, linked by `commons_curid`) and the AI-illustration disclosure. It stops if the description is over YouTube's 5000-character limit.
- **Upload file:** `upload` sends `final_dossier.mp4` when it exists, otherwise `final.mp4`.

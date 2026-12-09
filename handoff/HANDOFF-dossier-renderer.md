# Handoff: full-length Halftone Dossier renderer (from the claude.ai session, Dec 8 2026)

## Where things stand
- **Channel:** Mark2Market (YouTube @MarkToMarketYT, Instagram @marktomarketig, now a Creator account). The first Short, "The 12 Days That Nearly Broke Nvidia #Shorts", is live on both.
- **Script:** `channels/mark2market/scripts/jensen-huang-nvidia.md` is the full 36-minute script (5,273 words). It is imported as video **`nvidia-doc`**: 9 chapters, research/outline/script stages done.
- **Narration:** not generated yet. Run on the Mac (Kokoro can't download its model from the sandbox):
  `source .venv/bin/activate && python run.py stage nvidia-doc tts && python run.py stage nvidia-doc align`
- **Pilot renderer source:** `handoff/dossier-pilot-source.tar.gz`. Extract it to a working folder, for example `tar xzf handoff/dossier-pilot-source.tar.gz -C ~/Documents/video_creation_pipeline/`. It contains the 108 s cold-open pilot the user approved ("Pilot v3 - Halftone Dossier.mp4"): engine.js, scenes.js, charts.js, props.js, index.html, mix.py, build.sh, scenes_timed.json, fonts/, sfx/ (earshot), narration.wav, TREATMENT.md, **REUSE.md (read this first: the porting plan)**.
- **Render library:** the pilot imports `/core/lib.js` and runs `core/render/{events,video}.mjs` and `mux.sh` from an **unmodified** clone of https://github.com/lemomo-ai/lemo-opuscar. Clone it, run `npm install` in it, and point `LIB` in build.sh at it. Chrome comes from Playwright (`npx playwright install chromium`; set PLAYWRIGHT_CHROME, or let the library find it). mux.sh needs ffmpeg 7+.
- earshot (SFX) was installed into `.esvenv` from https://github.com/Leonxlnx/earshot. The sfx/*.wav files it made are already in the tarball, so only reinstall it if you need new sounds.

## The job
Turn the pilot into a renderer driven by scenes JSON for all of `channels/mark2market/videos/nvidia-doc` (about 300 scenes):
1. Generic scene renderers per type (stat, chart, text_card, title, quote, stock/prop fallback), each laid out from JSON. scenes.js in the pilot is per-scene, hand-directed code that should become a loop over JSON plus a `design` block per scene (captions, word cues, stamp, tag). See REUSE.md §1–4.
2. Scene plans: write `channels/mark2market/videos/nvidia-doc/scenes/chNN.json` from `script/chNN.md` + `chNN.beats.json` (the [CHART]/[ON-SCREEN TEXT]/[VISUAL] directions). Time them with `words/chNN.json` after align (`visuals._time_scenes` already maps script words to Whisper times). Ideally use subagents, one per chapter, to save cost.
3. Chart kinds still missing: donut, waterfall, step, stacked bar, scenario table (Act 4 and Act 6 need them).
4. HUD: the pilot hard-codes the 13-cell NOV docket strip and chapter chips. Make both chapter-aware: show the docket only in Act 5 and the cold open.
5. Render by chapter (shard with `--workers`), concat with `-c copy`, mix narration + SFX, master to -14 LUFS. Expect about 2 h for 36 min, so run it overnight.

## Rules carried over (from the script's production notes and the channel)
- Narrator voice only. Never synthesize Jensen Huang or anyone else.
- No AI likenesses of real people. The pilot's faceless figure/chair props are fine. No images of Alice Huang.
- Keep every allegation attributed exactly as the script words it ("Alleged — not proven", "Reported, unproven. Denied by Huang.").
- Every on-screen number must come from the script/research. Don't invent data points.
- Known pilot issues to fix: "ONE MAN." and "NO DEFECT FOUND" are on screen too briefly; there is no .srt; a sixth (green) ink was used, and the palette should stay at 5 inks.
- **Freshness:** the script is news-pegged to Dec 3, 2026. Before publishing, re-check the investigation status, the stock price and anything new, and update Act 6 and the ending.
- Never upload without `state.approved == True`. The user signs in to sites themselves.

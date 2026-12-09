# Halftone Dossier renderer (Mark2Market look)

Generic, JSON-driven port of the approved 108 s pilot (`handoff/dossier-pilot-source.tar.gz`).

- `film.js`: one renderer per scene type, laid out from `channels/mark2market/videos/<id>/scenes/chNN.json` (timed by the pipeline's `scenes` stage):
  - `stat`: halftone numeral, label chips, source chip.
  - `chart`: exhibit sheet drawn by a pencil. Kinds: bar, hbar, line, step (rendered as line), donut. Auto-placed pinned notes.
  - `text_card`: headline. When the text marks an allegation (alleged, unproven, denied, claim, reported), it becomes an "ON THE RECORD" slip with a status stamp.
  - `title` and `quote`: night ground.
  - `map`: a route of points ("A -> B -> C").
  - `stock` (there is no footage): a prop tableau picked by prompt keywords (racks, chips, wafer, money, clock, chair, diner, city, hills, people, folder), plus a proper-noun headline taken from the narration.
  - Captions are built from `words_t`. The Nov 11–23 docket strip shows only in chapters flagged `docket` in `chapters.json`.
- `engine.js`, `props.js`, `charts.js`, `fonts/`, `sfx/`: from the pilot. `charts.js` patched for unit formatting, a non-zero line baseline and step charts.
- `index.html?ch=chNN`: HUD (case file, chapter chip, REC, docket) + caption bar + paper/grain overlay.
- `build.sh [video_id] [chapters…]`:
  1. Renders each chapter with Lemo-Opuscar `video.mjs` (24 fps, 6 workers, about 21 fps on the M-series Air).
  2. Compresses each chapter with `h264_videotoolbox` at 12 Mbps and deletes the raw file. Disk is tight: a raw chapter is up to about 2 GB.
  3. Concatenates the chapters (`-c copy`).
  4. Muxes in the pipeline's mastered soundtrack from `final.mp4`. Output: `channels/mark2market/videos/<id>/final_dossier.mp4`.
- Needs the library at `~/lemo-opuscar` (`sh .claude/skills/lemo-opuscar/scripts/setup.sh deps`), Node 24, ffmpeg 7+.
- Stills for checking: `cd ~/lemo-opuscar && node core/render/still.mjs <abs path>/dossier 12.5 40 --q 'ch=ch07' --out /tmp/x`.
- Re-render one chapter after an edit: delete `channels/mark2market/videos/<id>/dossier/chNN.mp4`, then `sh channels/mark2market/dossier/build.sh <id> chNN`. That rebuilds the concat and mux too, because the remaining chapters are skipped.

Not done yet: per-scene `design` blocks (hand art direction), dossier-specific SFX mix (the pipeline soundtrack is used), registration as a pipeline stage in `pipeline/core.STAGES`.

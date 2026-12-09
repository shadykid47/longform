# Vertical style sample (filler job: a 9:16 Shorts/Reels version of one library style, started by tools/filler.py)

Work in /root/longform. Library: /root/lemo-opuscar (`$LIB`). Never print .env secrets. Nothing here is published: it is an internal preview on the dashboard's Styles page.

Style: **{{style}}** (`$LIB/styles/{{style}}/`). Its 16:9 demo film is the reference. Goal: the same look as a **vertical 1080×1920 Short** (45–60 s), so Shubham can judge how the style works for Shorts and Reels.

Rules:
- Read `$LIB/MY-STYLES.md` ("change a library style") and `$LIB/AGENTS.md`, then the style's `STYLE.md` (look for its vertical / 9:16 notes: vertical is a different layout, not a crop) and `DEMO.md`.
- Never edit anything under `$LIB/styles/`. Work only in `channels/_samples/styles/{{style}}-vertical/` (the project folder):
  - `style.json` (`slug` `{{style}}-vertical`, `en`, `based_on` `{{style}}`, `size` `"1080x1920"`, `library_version`, `created`, `line`), `STYLE.md` (the vertical invariants), `CHANGES.md` (one row per layout decision), `DEMO.md`.
  - the demo film project itself (its own story, written to the Shorts rules in docs/ops/shorts-batch-prompt.md: hook in 2 s, re-hook, looping end; reuse the library demo's assets and sources only as its CREDITS allow).
  - `build.sh`: builds the film from scratch (voice, render at `--size 1080x1920`, mix) and writes `{{style}}-vertical.mp4` and `poster.jpg` into the project folder. It must run from any machine with the library at `$LIB` (the GCP worker has it at the same path): no absolute paths outside `/root/longform` and `$LIB`, honour `WORKERS`.
- Check one still before queuing: `node core/render/still.mjs <project>/... 0` from `$LIB` (or the style's own still tool) and look at it: nothing cut off, text readable on a phone.
- Do **not** render the film here. Queue it: `.venv/bin/python -m pipeline.renderq submit --channel _network --video style-{{style}}-vertical --kind style-sample --level 3 --title "Vertical style: {{style}}" -- .venv/bin/python tools/style_samples.py build-custom {{style}}-vertical`
- If the style can't work vertically (it depends on a wide frame), write that reason to `channels/_samples/styles/{{style}}-vertical/status.json` as `{"state": "failed", "blocked": true, "note": "..."}` and stop.

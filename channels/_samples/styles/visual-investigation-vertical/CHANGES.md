# Changes from Visual Investigation (16:9) to the vertical version

| Section | Base (visual-investigation) | Now (vertical) | Why |
|---|---|---|---|
| Size / fps | 1920×1080, 30 fps | 1080×1920, 30 fps, `--size 1080x1920` | Shorts / Reels / TikTok |
| §1 Essence | One finding per layout | One finding **and one hero element** per screen; hook by 2 s, re-hook at the midpoint, loop ending | A feed decides in two seconds and rewards rewatches |
| §2 Footage | Panels keep the source aspect | Full 900 px width, cropped 4:5 / 1:1; a film may be fully drawn | A wide panel in a tall frame is a letterbox |
| §2 Line work | 1-2.5 px | 2-5 px | Viewed at about a third of the size |
| §3 Colour | Palette | Unchanged; captions in the text colour with a soft shadow | Keep the signature; no caption boxes |
| §4 Type | Chinese headings 30-124 px, mono tags 14-16 px | Hero 150-250, headings 84-150, labels 40-48, tags ≥ 30 px | Readable on a phone |
| §4 Subtitles | Bilingual, two lines (one per language) at the bottom, 34/23 px | English only, 62 px, ≤ 2 lines, 2-5 word chunks, last baseline y 1500, width 840 | Phone legibility; the UI covers y > 1540 |
| §4 Reading time | 15 cps + 1.5 s | 22 cps + 0.8 s, min 1.2 s | Faster Shorts pace; fewer words per screen |
| §5 Motion | Something changes at least every second; holds for verdicts | New thing every 3-5 s, never > 5 s; hook frame changes by 2.2 s | Retention |
| §6 Margins | 60 px, content y 60-900, subtitles y 950-1030 | 60 px, content y 220-1340, centre x 510, captions y 1380-1520 | Shorts UI keep-out: top 200, right x > 960 below y 900, bottom 1540 |
| §6 Five-source board | Three frames on top, sound and report below, links converge | Three stacked 840×250 panels, links down a right gutter to one ring | One column |
| §6 Three-column sync grid | Columns under a stopwatch | Bar pair (rated vs applied) under a swapping readout; or panels cut in one by one | Columns would be 280 px wide |
| §6 Map → plan | Plan left, photo and footage right | Full-width square plan with a locator inset | No side-by-side room |
| §6 Known / unresolved | Two columns | Two stacked bands | One column |
| §6 Dots for people | Dot matrix | One row of up to ten large dots + one number | Dot matrices vanish at phone size |
| §7 Sound | Slow bed, tick every 0.5 s in minute scale | Same palette, faster: ostinato from 4 s, tick per event second, a deep hit, one real silence around it; voice speed 1.1-1.15 | Shorts pace, hook-first |
| §8 Rewind cold open | Rewind at the start | Hook first, **rewind at the re-hook** (readout runs back to the origin) | The first 2 s must carry the stakes |
| §8 Evidence map (poster) | Map of every source | Closing frame = hook frame with the answer (`1968`), the loop | A rewatch should feel natural |
| §10 Engine | 1920×1080 page, bilingual subs | 1080×1920 page, one-language captions from `audio/cues.json`, `SUBCHECK` = two lines | New caption model |

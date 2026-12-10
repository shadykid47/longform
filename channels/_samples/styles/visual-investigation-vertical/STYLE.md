# Visual Investigation, vertical — Style Prompt

Based on Visual Investigation (visual-investigation) from Lemo-Opuscar; base: `$LIB/styles/visual-investigation/STYLE.md`.
Default size: 1080×1920 (9:16), 30 fps, for Shorts / Reels / TikTok. This is a re-layout, not a crop of the 16:9 style: nothing is scaled down, every layout is rebuilt for one column.

> A cold investigation desk in one narrow column: readouts, drawn schematics, paper cards and bars from one real event, laid out top to bottom on one shared clock so they check each other. The clock lives inside the picture (MET readout, a `T+` stopwatch, a ring of one tick per event second); a circle points at the thing, a red dashed link ties each piece of evidence to the finding; what is inferred is dashed and says so; at the end every piece is pulled onto one answer.

## 1. Essence, and what it is not

Unchanged from the base (§1): sources meet at one moment; one clock read in the picture; one finding per layout; uncertainty is drawn, not apologised for; restraint. Vertical adds: **one finding per screen, one hero element per screen** (a readout, a bar pair, a card), and a **hook, a re-hook and a loop** because the feed decides in two seconds.
Not Satellite Briefing, Archive Light Table, Halftone Dossier, a newsreel package, or a keynote (same list as the base). Not a TikTok text-on-gameplay layout either: no emoji, no stickers, no word-by-word karaoke.

## 2. Materials & rendering

As the base (§2): sources are greyscale, drawn evidence is thin line work on the panel colour and marked *schematic* / *inferred* when it is not measured, documents are flat evidence frames (typeset transcriptions are paper cards labelled `TRANSCRIPT`). Vertical changes:
- Footage and photographs, when a film has them, fill the **full 900 px content width** (never a letterboxed 16:9 strip), cropped to 4:5 or 1:1 around the subject (`cover()`), grade and grain exactly as the base. A film with no licensable footage is drawn entirely in code (the demo): that is a valid vertical film, because the structure is the clock and the evidence, not the footage.
- Line widths are doubled (2-5 px) because the frame is viewed at about a third of its size.

## 3. Colour logic

Unchanged: ground `#0B0C0E`, panel `#141619`, hairline `#2E3238`, text `#ECEAE4`, secondary `#8B9097`, faint `#4A4F57`, the one accent `#FF4A2E` (here / now / match, and only that), paper `#E4E0D4` + ink `#1D1D1B`. Captions are `#ECEAE4` on the ground with a soft black shadow, never a box or a colour.

## 4. Type & captions

- Phone sizes (px at 1080 wide): hero readouts (clock, year, voltage) **150-250**, mono 600; headings and findings **84-150**, Noto Sans 700; labels and ring labels **40-48** bold; panel text **40**; source tags and small mono **30-36** (nothing under 30); quotes in Source Serif 4 Italic **100** on a paper card. Mono for every number and tag (IBM Plex Mono 400/600), upper case for tags.
- **Few words per screen**: one hero readout, at most three labels, one tag. No eyebrow rows, no footnotes.
- **Captions** (English only, burned in): Noto Sans 700, **62 px**, centred on x = 510, max width **840 px**, at most two lines (last baseline y = 1500), black shadow (blur 14). Chunks of 2-5 words in time with the voice, never a full sentence on screen. They replace the base's bilingual pair; no second language.
- **Reading time** (readcheck): `--latin-cps 22 --pad 0.8 --min 1.2` for Shorts (base: 15 cps, pad 1.5). Counters (stopwatch, timecode) are exempt.

## 5. Motion quality

- Hard cuts on every beat with a 3-4 frame white flash over the content area (alpha ≤ 0.55); elements cut in (≤ 0.1 s opacity); only drawn things are progressive (ring 0.5 s clockwise, links 0.5 s, highlight wipe, bars rise 0.4 s).
- **A new thing on screen every 3-5 s, never a hold over 5 s**, and the hook frame changes by second 2.2. The clock moves in constant time inside a timed run (one tick per event second).
- Verdict screens hold ≥ 1.2 s with every item whole. No dissolves, no zooms, no bounce.

## 6. Shot & layout grammar (vertical)

- **Canvas 1080×1920, 60 px side margins. Content box x 60-960, y 220-1340. Captions y ≈ 1380-1520.**
- **Shorts UI keep-out zones** (YouTube Shorts / Reels / TikTok overlap): top 0-200 px (search / header), right edge x > 960 from y 900 down (like / comment / share column), bottom 1540-1920 (title, channel, music). Nothing the viewer must read goes there; the layout's centre of gravity is x = 510, not 540.
- **One column.** Layouts are a vertical stack: *hero readout* (y 300-600) → *evidence / schematic* (y 600-1300) → *captions*. A 16:9 side-by-side pair becomes two stacked screens (cut) or two stacked panels, never two squeezed columns.
- **Evidence board = vertical stack.** At most **three** panels, each 840×250 with a big mono date left and one line of text; the red dashed links run down a gutter at x ≈ 930-900 and converge on one ring below the stack. (The base's five-source board becomes three panels, or two boards one after the other.)
- **Sync grid = bar pair.** Three columns under a stopwatch become two or three bars rising from one baseline, or panels cut in one after the other under one readout.
- **Plan / map → a full-width square** (900×900) with the locator inset in a corner.
- **Known / unresolved = two stacked bands**, ticked above dashed.
- **Dots for people**: one row of up to ten large dots (80 px); more become one big number.
- Typical screens: **hero readout + schematic + ring**; **statement (2-3 lines of 90-150 px) over a rule**; **paper card over a schematic**; **bar pair under a swapping readout**; **three-panel stack with converging links**; **big question**.
- Transitions: hard cuts, white flashes, the rewind. No page turns, no centred title slides.

## 7. Sound palette

As the base (§7), tightened for 57 s: a low D drone, pizzicato eighths (Dm - B♭ - Gm - A) under the first run, a tick per event second (93 ticks in 6 s), tremolo minor second for the re-hook, a deep thump on the decisive instant then **one real silence** before and after it, Dm add9 with vibraphone on the answer. Foley procedural (paper, shutter, Morse, keys, rewind, pencil). Voice: Kokoro `am_michael` at speed 1.1-1.15 (Shorts voice, faster than the 16:9 film), music ducks about -9 dB under it, -14 LUFS. The score never tells the viewer to feel.

## 8. Native moves (vertical versions)

Same moves as the base §8, redrawn: **Freeze, circle, magnify** (ring around the hero detail, label to the left, never to the right edge); **Hard sync point**; **Readouts change scale** (MET clock → `T+` stopwatch → year → duration in hours, one per screen); **Rewind cold open** becomes a **mid-film rewind**: the readout runs backwards to the real origin at the re-hook; **Telegrams on the clock** → one paper card at a time; **Evidence → model links** → the stack with converging links; **Known / unresolved**; **Dots for people**; **Evidence map** → the closing frame that repeats the hook frame with the answer in the hero slot (the loop).

## 9. Pitfalls

Everything in base §9, plus:
- **Letterboxed 16:9 in a vertical frame.** Never put a wide panel in the middle with black above and below.
- **Text in the UI zones.** Captions below y 1540 or labels right of x 960 are covered by the app.
- **Words under 30 px, or a paragraph on screen.** Unreadable on a phone.
- **Hooking on background.** The first screen carries the stakes (a number and a ring), not a title.
- **Holding a frame past 5 s**, or five cuts with nothing new in them.
- **Rings with labels at the edge.** Put the label on the side with room; right-edge labels get clipped or covered.
- **Reading time cheated by counters.** A counter may be fast; every label beside it must meet the reading rule.

## 10. Footage (素材)

As the base §10 (ask first, licences, record each source). For vertical: crop to 4:5 or 1:1 around the subject and say what was cropped; prefer a film built from drawn evidence and typeset transcriptions over thin footage.

## 11. Facts

As the base §11: `demo/FACTS.md` lists claim, source, wording, and every inference separately. Shorts compress, they do not overclaim ("about", "≈", `INFERRED`).

## 12. Engine

`demo/index.html`: one Canvas-2D page at 1080×1920, `window.render(t)`, `window.TEXTS(t)` for `readcheck.mjs`, `window.SUBCHECK()` for the two-line caption check; timing in `demo/film.json` and `demo/audio/cues.json` (made by `demo/tools/cues.py` from the narration lines and the voice durations). Mix: `demo/audio/mix.py`. Build: `build.sh` (renders `--size 1080x1920`). Techniques and helper ideas from `$LIB/styles/visual-investigation/demo/` (ring, flash, badge, push, tank-style schematics are new).

## 13. Variation space

As the base §13, with a Shorts spine: hook (the stakes + a ring, by 2 s) → question → evidence run → re-hook at the midpoint → origin → loop line that points back at the hook. Other subjects: a launch failure, a grid blackout, a disputed call in sport, a viral claim fact-checked, a traffic collision.

---

How our demo was made: [DEMO.md](DEMO.md). What differs from the 16:9 style, row by row: [CHANGES.md](CHANGES.md).

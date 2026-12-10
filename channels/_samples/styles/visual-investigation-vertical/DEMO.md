# Visual Investigation, vertical: our demo

One example among many. Don't reuse its story, arc, shots, props or timings.

Demo: *Where did the spark start?* (Apollo 13, oxygen tank 2), 57.0 s, 1080×1920 · `visual-investigation-vertical.mp4` · source in [`demo/`](demo/). An unofficial film; no third-party footage, photo or sample is in it (everything is drawn in code, facts in [`demo/FACTS.md`](demo/FACTS.md)).

## Story & structure (Shorts rules)

Hook: "One spark. Two hundred thousand miles from Earth. Where did it start?" over a 168 px MET readout `55:54:53` and a red ring on the tank, flash on frame 0. A question is open by second 3 and paid off at the end; a re-hook at 31.4 s ("Here's the part nobody checked."); the last line loops back ("Where did it start? Not at 55 hours. In 1968."), and the last frame repeats the hook frame with `1968` in the hero slot.

| # | Time (s) | Screen | Native move |
|---|---|---|---|
| 1 | 0.0-2.2 | MET readout, tank, ring | freeze & circle, hook |
| 2 | 2.2-4.2 | `≈ 200,000 miles`, Earth to craft line | readout changes scale |
| 3 | 4.2-11.1 | `T+` stopwatch over the tank, a ring of 93 ticks (one per event second) | readouts change scale, the clock |
| 4 | 11.1-15.6 | bang freeze, then a paper card with the radio line, highlight wipe | hard sync point, telegram card |
| 5 | 15.6-17.7 | readout rewinds to zero, scan lines, "NOT UP THERE." | mid-film rewind (re-hook turn) |
| 6 | 17.7-24.4 | `1968`, tank drops ≈ 2 in beside a ruler, dashed `INFERRED` box on the fill line | inference drawn, not apologised for |
| 7 | 24.4-31.4 | `MARCH 1970`, heater coil red, 8 segments fill: `≈ 8 h` | readouts change scale |
| 8 | 31.4-41.0 | re-hook headline; rated 28 V bar, applied 65 V bar, welded switch, wire insulation | hard sync, two-bar comparison |
| 9 | 41.0-44.85 | three stacked panels, red links converge on one ring, 3 ✓ badges | evidence → model links |
| 10 | 44.85-48.6 | fan switch thrown, spark ring, white flash, **silence then thump** | the decisive instant |
| 11 | 48.6-52.5 | three dots, `3 ABOARD`, `3 HOME` | dots for people |
| 12 | 52.5-54.1 | "WHERE DID IT START?" then `55:54:53` struck through | known / unresolved (the wrong answer struck out) |
| 13 | 54.1-57.0 | `1968` + ring on the tank (the hook frame, answered) | loop |

The picture changes at least every 3.5 s (longest hold: the 7 s stir, which carries a moving stopwatch and ticking ring).

## Voice, captions, score

Kokoro `am_michael`, speed 1.10-1.15, 10 lines, about 140 words, 55 s of speech. Burned-in English captions (62 px, ≤ 2 lines, 2-5 word chunks, last baseline y = 1500) from `audio/cues.json`; `.srt` written by the library's `srt.py`. Score as in `STYLE.md` §7 (drone, pizzicato clock, tick per event second, tremolo minor second at the re-hook, one hit and a real silence at the spark, Dm add9 on the answer); music muted 46.5-47.5 s.

## Palette & layout

Base palette only. Layout boxes: content x 60-960, y 220-1340; captions y 1380-1520; Shorts UI zones kept clear (top 200, right edge below y 900, bottom 1540).

## Build notes

```
build.sh                  one command: fonts -> voice -> cues -> mix -> checks -> render (--size 1080x1920) -> mux -> poster -> final speech check
demo/index.html           the page: render(t), TEXTS(t), SUBCHECK()
demo/film.json            section times and voice start times
demo/audio/lines.json     narration       demo/audio/mix.py   score, foley, voice, ducking, limiter
demo/tools/cues.py        captions        demo/tools/subcheck.mjs   two-line check     demo/tools/fonts.py   OFL subsets
demo/FACTS.md  demo/CREDITS
```

`LIB=/root/lemo-opuscar sh build.sh` (library set up with deps voice music; ffmpeg 7+; internet on the first run for the font subsets). Honours `WORKERS` (default 4). Outputs `visual-investigation-vertical.mp4`, `.srt`, `poster.jpg` here. Pitfalls: the `’` in Noto Sans SC is full-width: use a straight `'` in headings; keep every label ≥ 30 px; counters need no `id` in `TEXTS` (they are exempt from reading time).

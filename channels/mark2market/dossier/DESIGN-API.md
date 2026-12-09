# Hand-designed scenes (designs/*.js)

A design replaces the generic renderer for one scene id, or several consecutive ones.

```js
// designs/crisis.js
export default {
  'ch08_s026': (K, i, s) => {
    const { C, F, st, seg, eo, back, clamp, lerp, eio } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);           // absolute seconds in the chapter
    const tWord = K.wt(i, 'recall"');             // absolute time of a spoken word (punctuation ignored; nth match: K.wt(i, w, n))
    K.ev(tWord, 'stamp', 1.2); K.shake(tWord, 12, .4);   // SFX cue / camera shake (call in the factory, not in draw)
    return {
      // span: 2,                                 // optional: this design also covers scene i+1 (t1 then = K.t1s(i+1))
      dark: false,                                // true = night ground (navy); changes the HUD colours, triggers a dot wipe on change
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) { K.bgPaper(g, { edge: .5, halo: [960, 500, 800, .6] }); /* ... */ }
    };
  },
};
```

- `draw(g, t)` must be a pure function of `t`. Frames render out of order across 6 workers, so keep no state between calls. Use `K.st.t`/`t` and precomputed times only.
- The canvas is 1920×1080. The HUD covers the top band (y < 150). The caption bar covers y > 960. Keep content within 110–1810 × 170–930.
- Toolkit `K`:
  - **engine.js** (read it): `C` inks (paper, navy, cobalt, yellow, red, green [rare], cream, card), `F` fonts (slab, bagel, archivo, mono, hand), `seg/eo/eio/back/spring/clamp/lerp`, `halftone`, `radial`, `edgeF`, `ink/inkRR/inkEll/inkLine` (wobbly ink shapes), `popText`, `text`, `numeral` (halftone Bagel numerals, glyph reveal times), `stamp`, `measure`, `pencilStroke`, `ringPath`, `handText/measureHand` (Caveat), `drawPencil`, `slip`.
  - **props.js**: `figure` (faceless generic person; the only way people appear), `chair`, `nameplate`, `rack`, `starburst`, `clock`, `bell`, `building`, `chip`, `wafer`, `bill`, `plate`, `bucket`, `mop`, `DOT`.
  - **charts.js**: `layoutChart`, `drawChart`, `drawChartPencil`, `fmtValue`.
  - **film.js helpers**: `bgPaper(g,{edge,edgeColor,halo,haloColor})`, `bgNight(g,{glow})`, `chipTag(g,str,x,y,{fill,color,size,rot,p,align,family})`, `srcChip(g,str,x,y,{p,dark})`, `fit(str,family,maxW,maxLines,big,small,weight)` returns `{size,lines}`, `wrap`, `exhibitTag(g,n,x,y,t0)`, `nextExhibit()`, `t0s/t1s/wabs(i,k)/wt(i,word,n)`, `ev(t,type,gain)` (types: tick hit pop paper pencil type stamp whoosh), `shake`, `flash`, `S` (scenes), `R` (generic renderers: call `K.R.stat(i,s)` etc. to reuse one and wrap it).
- The reference for hand-directed style is `pilot_open.js` (the approved cold open): A0 clock and bell, A9 redacted filing with a RESIGNED stamp, A12 balance scale, A15 red-string board. Copy its idioms and its pacing: one idea per beat, elements land on spoken words, 2–4 builds per scene.
- **Hard rules:**
  1. Every on-screen number or claim comes from the scene's own `text`/`stat`/`chart`/`quote`/`source`. Do not invent data.
  2. Allegations keep their attribution on screen ("REPORTED BY NYT", "ALLEGED", "UNPROVEN", "DENIED BY …"), exactly as the narration attributes them.
  3. No real person's likeness. Use only the faceless `figure` prop, or nameplates and text. Never depict Alice Huang in any form, including a figure.
  4. Use 5 inks only (paper, navy, cobalt, yellow, red). Green is reserved for "good/up" accents.
- Check work with stills: `cd ~/lemo-opuscar && node core/render/still.mjs /Users/shubhamdhabu/Documents/video_creation_pipeline/longform/dossier <t1> <t2> --q 'ch=ch08' --out <dir>`. Times are chapter seconds (scene `start` + offset). A design that throws falls back to the generic renderer and logs "design failed". Check the console with a render, or by importing in node (not possible: browser-only imports).

# Iso renderer: design API

This API is unchanged by the Isometric Dossier reskin (9 Dec 2026), and every design written against it keeps working.
The additions are listed in "Isometric Dossier additions" at the end.

Hand designs replace the generic renderer for one scene, or for a run of scenes. They live in `designs/`.
`designs/index.js` exports `DESIGNS`, an object keyed by scene id (the `"id"` in `videos/<id>/scenes/chNN.json`, e.g. `ch04_s012`).
`designs/example.js` is a working example for `ch02_s001`.

```js
// designs/ai-startups-ch04.js
export default {
  ch04_s012(K, i, s) { /* return an act spec, or null to fall back to the generic renderer */ },
};
// designs/index.js
import example from './example.js'; import ch04 from './ai-startups-ch04.js';
export const DESIGNS = { ...example, ...ch04 };
```

A design is called once, when the chapter loads, as `design(K, i, s)`:
- `K` is the toolkit (below).
- `i` is the scene's index in the chapter.
- `s` is the scene object: `{text, type, prompt|chart|stat|quote, source, motion, id, start, dur, words_t}`.

Error handling:
- If the design throws, the generic renderer is used and the console shows `design failed <id> <message>`.
- An exception inside `world` or `overlay` is caught. It logs once and that part draws nothing.
- Treat any "design failed" line as a bug.
- Check before handing over: `node core/render/still.mjs ... | grep -i failed`.

## Act spec (what a design returns)

| key | type | meaning |
|---|---|---|
| `board` | `{w, d, hue, name, z, plain}` | Board footprint in world cells. Default 18 × 18; keep `w + d` ≤ 44. `hue` is a palette name (side colour of the slab). `name` is the label on the slab edge (`''` for none; the default is the act number). `z` is the board height, default 0 (use ±5 for terraces). `plain: true` draws no slab: you draw the ground yourself. |
| `frame` | `{x, y, z, k, sx, sy}` | Camera target in board-local cells (`x, y, z`) and zoom `k` (pixels per cell). Use `K.kFit(w, d, fillPx)` to get `k`. `sx, sy` shift the target on screen in pixels: `sx: -260` puts the board RIGHT of centre (negative sx moves the board right, positive left; the chart layouts rely on this). Default: board centre, z 2, `kFit(w, d)`. |
| `world(iso, t, B)` | function | Draws the 3D content. Coordinates are board-local: (0,0,0) is the board's back corner and the top surface is z = 0. Called every frame once the act is reached, and it keeps drawing after the act ends: the board stays in the world. So everything must be a pure function of `t`. |
| `overlay(g, iso, t, B, fade)` | function | Screen-space 2D content: pins, numbers, cards, source chips. Called while the act is live. `globalAlpha` is already set to `fade` as the camera leaves. `iso.L(x, y, z)` gives the screen point of a local 3D point. |
| `desat(t)` | function → 0..1 | Focus + context: greys every item drawn without `iso.keep = true`. |
| `span` | int | Number of consecutive scenes this act covers (default 1). Following scenes are skipped. |
| `motion` | `'zoom_in' \| 'zoom_out' \| 'pan_left' \| 'pan_right' \| 'hold'` | Drift while the act is live. Default: the scene's `motion`. |
| `drift` | number | Drift strength (default 1; 0 = still). |
| `shots` | `[[t, frameOverrides, ease?], ...]` | Extra camera keys inside the act (absolute times), for a scale reveal or a cutaway. Example: `[[s.start+3, {k: K.kFit(60,60), z: 6}]]` pulls out to show context. The move to the next board starts from the last shot. |

### Placement

- The film places each board on a grid walk (cell pitch 36). You do not choose world positions.
- The camera glides from board to board with log zoom. Every sixth move is a "reveal": it pulls out mid-move.
- Unreached boards show as dashed empty plates, and a dashed route links consecutive boards.
- Content must stay inside the board footprint (plus about 2 cells of overhang), or it collides with the neighbours.

### Screen rules

- Frame 1920 × 1080. Safe area x 70–1850, y 100–900.
- y > 930 is the subtitle zone and the top-left chip is the HUD. Keep content out of both.
- Text ≥ 22 px. Use `U.text`, `U.wipeText` (wipes in with `a` 0..1) and `U.fit` (shrinks to fit lines).
  - Fonts are picked by role: text ≥ 34 px at weight ≥ 600 prints in Alfa Slab One; everything else in JetBrains Mono.
  - Pass `font` to force a family.
- Register every on-screen string through U.* so `window.TEXTS` lists it.

## Content rules (hard)

1. Every number on screen comes from this scene's JSON: `s.stat.value`, `s.chart.y` with `s.chart.unit`, `K.fmt(v, unit)`, or a number the narration speaks.
   - Never invent, interpolate or count up.
   - Growing a block is fine. Ticking digits are not.
2. Every plotted or stat number gets a source chip: `U.srcChip(g, x, y, s.source, a)`. The header card does this when given `source`.
3. No logos: write company names as plain text. No real product renders: phones and laptops are generic props. No real likenesses: people are faceless `P.figure`.
4. Show the `ILLUSTRATIVE` stamp when `K.illus(s)` is true: `U.stamp(g, x, y, 'ILLUSTRATIVE', a)`. Show `K.attrib(text)` (REPORTED, ESTIMATE, PARAPHRASED…) the same way.
5. The inks carry meaning (README.md "Inks"). Yellow is reserved for the subject. Red is for below zero only, and always hatched. Green is for money only. No cobalt anywhere: write `HUE.<name>`, not hex values.
6. No hero prop more than twice per chapter. Call `K.use('rack')` when you place one, and check `K.canUse('rack')`.

## Timing

- `K.wt(i, 'word', n=0)`: absolute time of the n-th occurrence of `word` in scene `i`. Throws if missing, which makes the design fall back.
- `K.wtry(i, 'word')`: the same, but returns `null` if missing. Prefer `K.wtry(i, w) ?? fallback`.
- `K.beats(i, n, {a, b, gap})`: n build times. The first is at the scene start; the others land on content words.
- `K.numWordTime(i, from)`: the next spoken number word.
- `K.accel(n, a, b, p=.55)`: n times that speed up (accumulation).
- `K.t0s(i)`, `K.t1s(i)`: scene start and end. `K.S[i].words_t` is `[[word, t_rel], ...]`.
- Grammar:
  - lines lead (draw a route or outline first)
  - then solids arrive by motion with squash (`P.put`, `P.landing`, `P.rising`)
  - 2–4 builds per scene, each on a word

## Sound

`K.ev(t, type, {gain, d, p})` emits an event. mix.py turns each event into a sound:

| type | sound |
|---|---|
| `whoosh` | camera moves (automatic) |
| `pop` | UI pop |
| `paper` | card or header in |
| `pen` | line drawing |
| `thud` | heavy landing |
| `stamp` | illustrative/attribution stamp |
| `coin` | coin |
| `clink` | big coin or chip |
| `tile` | ceramic tile |
| `block` | wooden block landing |
| `tick` | small tick |
| `plink` | glass highlight |
| `slide` | slide-in |
| `cut` | cutaway |
| `servo` | mechanical move, `up: 1` rising |
| `note` | marimba (`m` = midi 72/76/79) |
| `rattle` | many small things |
| `hum` | low machine hum, `d` = length |

- Keep it sparse: mix.py enforces a minimum gap per type.
- `gain` runs 0.25–1.4.

## K toolkit

- **Engine** (`engine.js`):
  - Easing and maths: `clamp lerp seg(t,a,b) ss eo eio back(x,s) hash TAU`
  - Colour: `tri(c, light, dark)` gives three tones; also `mix hex`.
- **iso** is the instance passed to `world`/`overlay`. Its methods:
  - Solids: `box(x,y,z,w,d,h,t3,{decal})`, `cyl(x,y,z,r,h,t3,{n})`, `sphere`, `face3(pts,t3,{out,both})`
  - Lines and text: `line3(pts,c,lw,{dash,off,layer,a})`, `text3(str,x,y,z,{plane,size,weight,face,align})`, `bill(x,y,z,fn)` (a billboard drawn in 2D)
  - Frames: `push(ox,oy,oz,rot,s,sz)` / `pop()`
  - Depth: `add(depth,fn,layer)` queues a custom draw.
  - Projection: `L(x,y,z)` returns the screen point. `cam.k` is the current zoom.
  - Flags: `keep` (exempt from desat), `L0` (current board layer).
- **Palette**: `HUE` (`hero kept cost loss compute model stone`), `T3(c)` (three tones), `pale(c,f)`, `dark(c,f)`, `INK PAPER BG`, `hueOf(label)` (semantic hue or null).
- **Props** `K.P`: each is centred at (0,0) and stands on z=0. Place one with `iso.push(x,y,z)…iso.pop()` or `P.put(iso,t,tLand,x,y,z,fn,{mode:'drop'|'rise',rot,s})`.
  - Compute: `rack chip wafer dataHall(cut) cloud powerPlant`
  - Devices: `phone laptop monitor desk`
  - Money: `coinStack cashBrick vault bank`
  - Buildings: `tower factory house`
  - Scenery: `tree crate truck rocket`
  - Objects: `hourglass signpost tollBooth barbell books press blocks neural clock calendar bubble`
  - Also: `figure(iso,x,y,z,{h,body,arm,walk,face,tool})`, `route(iso,pts,a,{dash,off,layer})`, `coin`, `token`, `polyAt(pts,f)`, `landing`, `rising`, `quad`, `comp`. `PROPS` is the registry.
- **UI** `K.U` (screen 2D):
  - Constants: `W H SAFE FONT`
  - Text: `measure wrap fit text wipeText bigNum`
  - Cards and labels: `card header(g,x,y,{title,sub,stamp,source,maxW},a)→height`, `srcChip`, `stamp`, `keyRow`
  - Pointers: `pinAt(g,ax,ay,{a,up,dir,len,lines,ts,num,ns,note,dot})`, `leader`
  - Shapes: `cube`
- **Helpers** (from renderers.js):
  - Numbers: `K.fmt(v, unit)` uses the JSON number as given. `K.parseStat(value)` returns the kind (none/neg/pct/ceiling/over/cents/frac/mult/count/money) plus its parts.
  - Builders: `K.tiles(...)` (Isotype grid), `K.figureColumn(...)` (big number + label + source overlay), `K.station(iso, kind, t, o)` (map/flow node prop), `K.pickTableau(str, i, small)` (keyword-chosen prop tableau).
  - Layout: `K.dirFor`.
  - Labels: `K.illus(s)`, `K.attrib(str)`.
  - Sizing: `K.kFit(w, d, fill)`.
- **Generic renderers**: `K.R.title | text_card | stat | chart | quote | map | stock(i, s)` return act specs. A design can wrap one: `const a = K.R.stat(i, s); a.shots = [...]; return a;`.
- **Chapter data**: `K.S` (scenes), `K.N`, `K.DUR`, `K.meta` (`{no, chapter, section, mood, dur, video}`), `K.used`, `K.use`, `K.canUse`.

## Checking a design

```sh
cd /root/lemo-opuscar
node core/render/still.mjs /root/longform/channels/mark2market/iso 6.0 7.5 9.0 --q 'ch=ch02' --out /tmp/st   # stills
node core/render/still.mjs /root/longform/channels/mark2market/iso 7.5 --q 'ch=ch02&nodesign=1' --out /tmp/st  # generic version
```

- The page needs `scenes/` filled. `python3 channels/mark2market/iso/prep.py <video_id>` does that, and build.sh runs it.
- Query options:
  - `nosub=1` hides subtitles
  - `nohud=1` hides the HUD
  - `cam=x,y,z,k` fixes the camera in world coordinates
- Check stills at the first build, the last build and just before the camera leaves.

## Isometric Dossier additions (additive, 9 Dec 2026)

- **Act spec**:
  - `dark: true` puts the act on the navy night ground. The ground crossfades over the camera move, and the HUD, pins and labels flip to cream.
  - Generic title acts are dark automatically.
- **Flat paper exhibits**:
  - `K.X.stat(i, s, exhibitLabel)`, `K.X.chart(i, s, exhibitLabel)`, `K.X.quote(i, s)` and `K.X.headline(i, s, span)` return `{flat: true, dark, draw(g, t), shakes}` specs. They are drawn in 1920 × 1080 sheet space with the Dossier toolkit (`paper/engine.js`).
  - film.js wraps them into an act with a 13 × 21 board and the sheet lying on it.
  - A design that returns `{flat: true, flatDraw: (g, t) => …, dark, shakes: [[t, amp, dur]]}` with `board: {w: 13, d: 21}` gets the same treatment: lift, flatten, fold back, and a dot wipe when the neighbour act is also flat.
  - The Dossier drawing kit is importable from `../paper/engine.js` (halftone, numeral, popText, stamp, pencilStroke, handText, drawPencil, slip, inkRR …), `../paper/props.js` and `../paper/charts.js`.
  - `C.cobalt` is navy there.
  - `K.paperBg.bgPaper(g, {edge, edgeColor, halo, haloColor})` and `K.paperBg.bgNight(g)` give the cached grounds.
- **UI** (`K.U`, all additive):
  - Dossier pieces: `chipTag(g, str, x, y, {fill, color, size, rot, p, align})`, `numeral(g, str, x, y, size, {align, tone})` (Bagel halftone) and `measureNum`.
  - Pencil notes: `handText(g, str, x, y, {size, color, progress, align, id})` (Caveat), `pencilStroke(g, pts, {progress, width, color})`, `ringPath`, `drawPencil(g, tip, {lift, alpha})`, and `pencilNote(g, t, t0, {cx, cy, r, note, nx, ny})` (a ring drawn round a mark, then a handwritten note, with the pencil).
  - Header labels: `setExhibit(label)` is set by film.js. `header()` shows the act's EXHIBIT chip, or `o.exhibit` when given.
  - Night mode: `setNight` / `isNight`.
  - Restyled under the old names:
    - `bigNum` and pin numbers print as Bagel halftone numerals
    - `stamp` is a red rubber stamp
    - `srcChip` is a navy pill
    - `subtitle` takes `[[text, colour]]` parts
- **Engine**: `iso.dots` (default true) turns the halftone screen on side faces on or off. `face3(..., {noDots: true})` opts out one face.
- **Events**: the exhibits emit `paper`, `pencil` (`d` = length), `pop`, `tick`, `hit`, `stamp`, `type` and `whoosh`. mix.py also knows `shutter` and `bell`.

## Spoken callouts (sync, 9 Dec 2026)

- On every generic act (not hand-designed, not a flat exhibit), film.js pops a cream label at the top right when the narration speaks a name: a capitalised word mid-sentence (or a camel-case/all-caps name anywhere), grouped into phrases ("Goldman Sachs", "The Information"). It appears on the word, with a soft `pop`; at most 3 show at once.
- Names already in the scene's prompt, stat label or chart title are skipped, and so are titles like CEO or US on their own.
- Hand designs get none: label names yourself with `U.pinAt` (the sync QA in `tools/qa_sync/` checks that every spoken name is on screen within 3 s).
- `?nocall=1` turns them off.

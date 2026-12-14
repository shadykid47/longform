// Mark2Market native vertical Shorts (1080 x 1920): the Isometric Dossier look laid out for a phone, not a letterboxed
// 16:9 frame. short.html loads it; channels/mark2market/short_build.py writes the doc (page/short.json) from the Short's
// scenes.json with every cue resolved to seconds:
//   { dur, audio, file: "CASE FILE: …", tag: "REPORTED", footnote, hero, caps: [[t0, t1, text]], kw: [keyword …], scenes: [{type, at, …}] }
// Scene types (README.md "Vertical Shorts" documents every field):
//   exhibit   a flat paper sheet filling the frame: kicker chip, Oswald title, big halftone number, label chips, source pill
//   headline  a pinned paper slip with a headline in Oswald caps, a kicker chip and a red pencil underline (the turn)
//   board     an iso board cropped to a tall column (camera pushed in, sides cut off), items arriving on their cues:
//             prop (+ label pin), figures, route, stack (Isotype cubes), bars (iso pillars with values)
// Screen items on any scene: chip, note (Caveat pencil), stamp, number (big halftone figure).
// Phone layout (px): HUD y 112-215 · content band y 262-1196 · caption pill centred at y 1330 · footnote y 1452 ·
// the bottom fifth (y > 1536) and the right edge (x > 980) stay clear of anything important (the app's buttons sit there).
// Text >= 30 px except the footnote. Board scenes glide into each other (log zoom); a flat sheet comes and goes behind a
// dot wipe. Pure function of t; window.EV collects the sound cues (short_build.py mixes them with iso/mix.py's banks).
import { Iso, tri, mix, hex, clamp, lerp, seg, eo, eio, back, TAU, C30 } from './engine.js';
import * as P from './props.js';
import * as U from './ui.js';
import { HUE, pale, INK, C as INKS, setHero } from './pal.js';
import * as PE from './paper/engine.js';

export const W = 1080, H = 1920;
export const LAY = { cx: 520, left: 64, right: 980, top: 262, bot: 1196, capY: 1330, footY: 1452 };
const BOARD = 12, R2 = Math.SQRT1_2, ZG = -16;
// height of each prop's top (world units, scale 1) for its label pin
const TOP = { rack: 3.5, chip: .5, wafer: .2, dataHall: 2.4, cloud: 3.6, powerPlant: 5.2, phone: 3.2, laptop: 1.8, monitor: 3, desk: 2.4,
  coinStack: 1.6, cashBrick: .6, vault: 2.5, bank: 4.3, tower: 8.6, factory: 4.2, house: 2.7, tree: 2.7, crate: 1.3, truck: 2.4, rocket: 6.2,
  hourglass: 5.1, signpost: 5.1, tollBooth: 2.8, barbell: 1.3, books: 2.6, press: 2.8, blocks: 2.4, neural: 5.4, clock: 5.5, calendar: 3.3, bubble: 1.4 };
const BIG = new Set(['bank', 'tower', 'vault', 'rack', 'dataHall', 'factory', 'powerPlant', 'rocket', 'hourglass', 'calendar', 'clock']);
const FILL = { yellow: [INKS.yellow, INK], card: [INKS.card, INK], red: [INKS.red, INKS.cream], navy: [INK, INKS.cream], green: [INKS.green, INKS.cream] };

const fmt = (v, unit) => {
  const d = Math.min(2, (String(v).split('.')[1] || '').length), neg = v < 0;
  const n = Math.abs(Number(v)).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }), sg = neg ? '−' : '';
  switch (unit) {
    case '$B': return sg + '$' + n + 'B'; case '$M': return sg + '$' + n + 'M'; case '$T': return sg + '$' + n + 'T'; case '$': return sg + '$' + n;
    case '%': return sg + n + '%'; case '×': return sg + n + '×';
    default: return sg + n + (unit ? ' ' + unit : '');
  }
};
const accel = (n, a, b, p = .55) => Array.from({ length: n }, (_, k) => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p));
// an item's place on its board: pos [h, v] is screen-aligned (h to the right, v down the screen, board units from the board
// centre: one unit of h is ~1.22 k px, one unit of v ~0.71 k px); x / y are plain board coordinates from the centre instead
const at2 = (it, S) => {
  const [h, v] = it.pos || [0, 0];
  return [S / 2 + (it.x != null ? +it.x : (h + v) * R2), S / 2 + (it.y != null ? +it.y : (v - h) * R2)];
};

// ---------------------------------------------------------------- paper (portrait versions of the Dossier ground and print)
let _ground = null, _paper = null;
const edgeV = (x, y) => Math.pow(clamp(Math.hypot((x - W / 2) * 1.55, (y - H / 2) * .87) / 900 - .35), 1.7) * 1.3;
function ground() {
  if (_ground) return _ground;
  const c = document.createElement('canvas'); c.width = W; c.height = H; const q = c.getContext('2d');
  q.fillStyle = INKS.paper; q.fillRect(0, 0, W, H);
  PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: INKS.navy, f: (x, y) => edgeV(x, y) * .22 });
  PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: INKS.yellow, f: (x, y) => PE.radial(LAY.cx, 760, 760, 1.2)(x, y) * .22 });
  return (_ground = c);
}
const _sheets = new Map();
function sheet(g, red) {            // flat exhibit ground: paper, navy (or red) halftone edge, yellow halo behind the number
  const key = red ? 'r' : 'n';
  let c = _sheets.get(key);
  if (!c) {
    c = document.createElement('canvas'); c.width = W; c.height = H; const q = c.getContext('2d');
    q.fillStyle = INKS.paper; q.fillRect(0, 0, W, H);
    PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: red ? INKS.red : INKS.navy, f: (x, y) => edgeV(x, y) * (red ? .55 : .32) });
    PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: red ? INKS.red : INKS.yellow, f: (x, y) => PE.radial(LAY.cx, 720, 820, 1.2)(x, y) * .5 });
    _sheets.set(key, c);
  }
  g.drawImage(c, 0, 0);
}
function buildPaper() {             // paper grain, fibres and vignette (PE.buildPaper at 1080 x 1920)
  if (_paper) return _paper;
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'), r = PE.mulberry(3);
  const small = document.createElement('canvas'); small.width = 54; small.height = 96;
  const sg = small.getContext('2d'), si = sg.createImageData(54, 96);
  for (let i = 0; i < si.data.length; i += 4) { const v = 238 + r() * 17; si.data[i] = si.data[i + 1] = v; si.data[i + 2] = v - 3; si.data[i + 3] = 255; }
  sg.putImageData(si, 0, 0);
  g.imageSmoothingEnabled = true; g.drawImage(small, 0, 0, W, H);
  const id = g.getImageData(0, 0, W, H), d = id.data;
  for (let i = 0; i < d.length; i += 4) { const n = (r() - .5) * 20; d[i] = clamp(d[i] + n, 0, 255); d[i + 1] = clamp(d[i + 1] + n, 0, 255); d[i + 2] = clamp(d[i + 2] + n - 5, 0, 255); }
  g.putImageData(id, 0, 0);
  for (let k = 0; k < 2600; k++) {
    const x = r() * W, y = r() * H, a = r() * TAU, l = 4 + r() * 16;
    g.strokeStyle = r() < .5 ? 'rgba(120,98,66,.10)' : 'rgba(255,255,255,.22)'; g.lineWidth = .7 + r() * .7;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  const gr = g.createRadialGradient(W / 2, H / 2, 420, W / 2, H / 2, 1250);
  gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(120,96,70,.42)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  return (_paper = c);
}
function grain(g, frame) {
  const r = PE.mulberry(1000 + Math.floor(frame / 2));
  g.save(); g.fillStyle = 'rgba(255,248,235,.72)';
  g.beginPath(); for (let i = 0; i < 420; i++) { const x = r() * W, y = r() * H, s = .6 + r() * 1.6; g.moveTo(x + s, y); g.arc(x, y, s, 0, TAU); } g.fill();
  g.fillStyle = 'rgba(20,33,61,.28)';
  g.beginPath(); for (let i = 0; i < 80; i++) { const x = r() * W, y = r() * H, s = .6 + r() * 1.2; g.moveTo(x + s, y); g.arc(x, y, s, 0, TAU); } g.fill();
  g.restore();
}
function dotWipe(g, t, tc, color, dur = .44) {   // the Dossier dot wipe over the portrait frame; fully covered around tc
  const u = (t - tc + dur / 2) / dur; if (u <= 0 || u >= 1) return;
  g.save(); g.fillStyle = color; g.beginPath();
  for (let y = 0; y <= H + 80; y += 80) for (let x = 0; x <= W + 80; x += 80) {
    const delay = (x / W * .4 + y / H * .6) * .3, p = clamp((u - delay) / .7), r = Math.sin(p * Math.PI) * 66;
    if (r > .5) { g.moveTo(x + r, y); g.arc(x, y, r, 0, TAU); }
  }
  g.fill(); g.restore();
}

// ---------------------------------------------------------------- the film
export function makeShort(doc) {
  setHero(doc.hero);
  const DUR = Math.max(1, +doc.dur || 0), EV = [];
  const ev = (t, type, o = {}) => { if (t >= 0 && t <= DUR) EV.push({ t: +t.toFixed(3), type, ...(typeof o === 'number' ? { gain: o } : o) }); };
  const CAPS = (doc.caps || []).map(c => ({ t0: +c[0], t1: +c[1], text: String(c[2] || '') }));
  const KW = new Set((doc.kw || []).map(w => String(w).toLowerCase().replace(/[^a-z0-9$%×.-]/g, '')));
  const SC = (doc.scenes || []).length ? doc.scenes : [{ type: 'exhibit', at: 0, value: '' }];
  const acts = SC.map((s, j) => ({ s, j, type: s.type || 'board', t0: j === 0 ? 0 : Math.max(0, +s.at || 0) }));
  acts.forEach((A, j) => { A.t1 = j + 1 < acts.length ? acts[j + 1].t0 : DUR; A.flat = A.type !== 'board'; });
  const T_ = (A, it, k) => (it.at != null && isFinite(+it.at) ? +it.at : A.t0 + .35 + k * .6);

  // ------------------------------------------------------------ screen items (any scene)
  function screenCues(it) {
    if (it.chip != null) ev(it.t, 'pop', .6);
    else if (it.note != null) ev(it.t, 'pencil', { gain: .6, d: .6 });
    else if (it.stamp != null) ev(it.t, 'stamp', 1);
    else if (it.number != null) { [...String(it.number)].forEach((_, k) => { if (k % 2 === 0) ev(it.t + k * .07, 'tick', .5); }); ev(it.t + .05, 'hit', .8); }
  }
  function stampW(str, size) { return U.measure(str, size, 400, 0, U.SANS) + 2 * str.length + size * 1.1; }
  function screenItem(g, it, t) {
    if (t < it.t - .1) return;
    const x = it.x ?? LAY.cx, y = it.y ?? 700;
    if (it.chip != null) {
      const [fill, color] = FILL[it.fill] || FILL.yellow;
      U.chipTag(g, String(it.chip), x, y, { p: seg(t, it.t, it.t + .35), size: Math.max(30, it.size || 36), fill, color, align: it.align || 'center', rot: it.rot ?? -2 });
    } else if (it.note != null) {
      const str = String(it.note), d = Math.max(.5, str.length * .045);
      if (it.ring) U.pencilStroke(g, U.ringPath(it.ring[0], it.ring[1], it.ring[2], 3), { progress: seg(t, it.t - .5, it.t), color: INKS.red, width: 6 });
      U.handText(g, str, x, y, { size: Math.max(40, it.size || 58), progress: seg(t, it.t, it.t + d), align: it.align || 'center', color: it.color === 'red' ? INKS.red : INK, id: 'note:' + str });
    } else if (it.stamp != null) {
      const str = String(it.stamp).toUpperCase(), size = Math.max(36, it.size || 64);
      U.stamp(g, x - stampW(str, size) / 2, y, str, seg(t, it.t, it.t + 1), { size, rot: it.rot ?? -6 });
    } else if (it.number != null) {
      const str = String(it.number), size = it.size || 220, neg = it.tone === 'loss';
      const times = [...str].map((_, k) => it.t + k * .07);
      PE.numeral(g, str, x, y, { size, fill: neg ? INKS.red : INKS.yellow, dot: neg ? INK : INKS.red, times, step: size > 200 ? 15 : 12 });
      if (t >= times[times.length - 1] + .34) U.reg('num:' + str, str, x - PE.measure(str, size, PE.F.bagel) / 2, y - size * .75, x + PE.measure(str, size, PE.F.bagel) / 2, y);
    }
  }

  // ------------------------------------------------------------ exhibit: the flat number sheet
  function exhibit(A) {
    const s = A.s, t0 = A.t0, first = t0 <= .05;
    const val = String(s.value ?? ''), neg = s.tone === 'loss' || /^[−-]/.test(val);
    const tNum = s.arrive != null ? +s.arrive : first ? -1 : t0 + .2;
    const size = Math.min(+s.size || 300, Math.floor(300 * 900 / Math.max(1, PE.measure(val || '0', 300, PE.F.bagel))));
    const times = [...val].map((_, k) => tNum + k * Math.min(.08, .6 / Math.max(1, val.length)));
    const tl = first ? -1 : tNum + .35;
    const lab = U.fit(String(s.label || '').toUpperCase(), 820, 2, 40, 30, 800, 0, U.MONO);
    const ttl = s.title ? U.fit(String(s.title).toUpperCase(), 920, 2, 84, 56, 700, 1, U.SLAB) : null;
    const items = (s.items || []).map((it, k) => ({ ...it, t: T_(A, it, k) }));
    if (!first) ev(t0 - .05, 'paper', .7);
    if (tNum >= 0) { times.forEach((tt, k) => { if (k % 2 === 0) ev(tt, 'tick', .5); }); ev(tNum + .05, 'hit', .9); }
    items.forEach(screenCues);
    return {
      items,
      draw(g, t) {
        sheet(g, neg);
        if (s.kicker) U.chipTag(g, String(s.kicker), LAY.left + 16, 334, { p: first ? 1 : seg(t, t0 + .05, t0 + .4), size: 34, rot: -3, ...(neg ? { fill: INKS.red, color: INKS.cream } : {}) });
        if (ttl) ttl.lines.forEach((Ln, k) => {
          const y = 470 + k * ttl.size * 1.04, a = first ? 1 : eo(seg(t, t0 + .1 + k * .12, t0 + .45 + k * .12)); if (a <= 0) return;
          g.save(); g.beginPath(); g.rect(0, y - ttl.size * 1.05, W, ttl.size * 1.3); g.clip();
          const dy = (1 - a) * ttl.size;
          U.text(g, Ln, LAY.cx + 4, y + dy + 4, { size: ttl.size, weight: 700, font: U.SLAB, align: 'center', color: INKS.yellow, halo: false });
          U.text(g, Ln, LAY.cx, y + dy, { size: ttl.size, weight: 700, font: U.SLAB, align: 'center', color: INK, halo: false, id: a >= 1 ? 'title:' + Ln : undefined });
          g.restore();
        });
        const yNum = ttl && ttl.lines.length > 1 ? 860 : 800;
        PE.numeral(g, val, LAY.cx, yNum, { size, fill: neg ? INKS.red : INKS.yellow, dot: neg ? INK : INKS.red, times, step: size > 250 ? 16 : 13, tilt: -.01 });
        if (t >= times[times.length - 1] + .34) { const w = PE.measure(val, size, PE.F.bagel); U.reg('num:' + val, val, LAY.cx - w / 2, yNum - size * .75, LAY.cx + w / 2, yNum); }
        lab.lines.forEach((Ln, k) => U.chipTag(g, Ln, LAY.cx, yNum + 100 + k * (lab.size * 1.9 + 12), { p: first ? 1 : seg(t, tl + k * .1, tl + .35 + k * .1), size: lab.size, fill: INKS.card, align: 'center', rot: k ? 1 : -1 }));
        if (s.source) U.srcChip(g, LAY.left + 10, 1150, s.source, first ? 1 : seg(t, tl + .3, tl + .7), { size: 28, maxW: 900 });
        for (const it of items) screenItem(g, it, t);
      },
    };
  }

  // ------------------------------------------------------------ headline: the turn, on a pinned paper slip
  function headline(A) {
    const s = A.s, t0 = A.t0, txt = String(s.text || '').toUpperCase();
    // "lines": the headline broken by hand (the last line gets the underline); else wrapped to the slip
    const given = Array.isArray(s.lines) && s.lines.length ? s.lines.map(x => String(x).toUpperCase()) : null;
    let f = given ? { size: 108, lines: given } : U.fit(txt, 760, 4, 108, 72, 700, 1, U.SLAB);
    if (given) while (f.size > 60 && Math.max(...given.map(L => U.measure(L, f.size, 700, 1, U.SLAB))) > 760) f.size -= 2;
    const lh = f.size * 1.06;
    const h = f.lines.length * lh + 130, y0 = 790 - h / 2, x0 = 100, w = 840;
    const tl = f.lines.map((_, k) => t0 + .25 + k * .2);
    const tU = s.arrive != null ? +s.arrive : tl[tl.length - 1] + .5;
    const items = (s.items || []).map((it, k) => ({ ...it, t: T_(A, it, k) }));
    ev(t0 - .05, 'paper', .8); tl.forEach((x, k) => ev(x, 'block', { gain: .6, p: 1 - k * .05 })); ev(tU, 'pencil', { gain: .7, d: .6 });
    items.forEach(screenCues);
    return {
      items,
      draw(g, t) {
        sheet(g, false);
        if (s.kicker) U.chipTag(g, String(s.kicker), x0 + 10, y0 - 70, { p: seg(t, t0 + .05, t0 + .35), size: 40, rot: -4, fill: INKS.red, color: INKS.cream });
        PE.slip(g, x0, y0, w, h, { rot: -1.2, p: seg(t, t0, t0 + .3) });
        if (t < t0) return;
        g.save(); g.translate(x0 + w / 2, y0 + h / 2); g.rotate(-1.2 * Math.PI / 180); g.translate(-(x0 + w / 2), -(y0 + h / 2));
        let yl = 0, wl = 0;
        f.lines.forEach((Ln, k) => {
          const e = eo(seg(t, tl[k], tl[k] + .3)); if (e <= 0) return;
          const y = y0 + 70 + k * lh + f.size * .82;
          g.save(); g.beginPath(); g.rect(x0, y - f.size * 1.02, w, f.size * 1.2); g.clip();
          U.text(g, Ln, x0 + 54 + 5, y + (1 - e) * f.size + 5, { size: f.size, weight: 700, font: U.SLAB, color: INKS.yellow, halo: false });
          U.text(g, Ln, x0 + 54, y + (1 - e) * f.size, { size: f.size, weight: 700, font: U.SLAB, color: INK, halo: false, id: e >= 1 ? 'head:' + Ln : undefined });
          g.restore();
          yl = y; wl = U.measure(Ln, f.size, 700, 1, U.SLAB);
        });
        if (yl) U.pencilStroke(g, [[x0 + 50, yl + 22], [x0 + 54 + wl * .55, yl + 28], [x0 + 58 + wl, yl + 20]], { progress: seg(t, tU, tU + .5), color: INKS.red, width: 10 });
        g.restore();
        for (const it of items) screenItem(g, it, t);
      },
    };
  }

  // ------------------------------------------------------------ board: an iso board cropped to a tall column
  function board(A, n) {
    const s = A.s, S = +s.size || BOARD;
    const B = { x: n * 40, y: -n * 14, z: 0, w: S, d: S, hue: s.hue || 'stone' };
    const F = { x: S / 2, y: S / 2, z: 0, k: 52, sx: 20, sy: 150, ...(s.cam || {}) };
    const items = (s.items || []).map((it, k) => ({ ...it, t: T_(A, it, k) }));
    for (const it of items) {                          // geometry and sound cues
      if (it.prop) { [it.px, it.py] = at2(it, S); ev(it.t - .02, BIG.has(it.prop) ? 'thud' : 'block', .75); }
      else if (it.figures) { [it.px, it.py] = at2(it, S); ev(it.t, 'pop', .5); }
      else if (it.route) { it.pts = it.route.map(p => [...at2({ pos: p }, S), .06]); ev(it.t, 'pen', { gain: .6, d: .6 }); }
      else if (it.stack) {
        const nn = Math.max(1, Math.round(+it.stack)), cols = it.cols || Math.min(nn, 10), deep = it.deep || Math.min(Math.ceil(nn / cols), 5);
        const sz = it.size || (nn === 1 ? 1.5 : .5), gp = it.gap || sz * 1.16, [cx, cy] = at2(it, S);
        it.g = { n: nn, cols, deep, sz, gp, per: cols * deep, x0: cx - (cols * gp) / 2, y0: cy - (deep * gp) / 2, cx, cy,
          top: Math.ceil(nn / (cols * deep)) * sz + .15, arr: accel(nn, it.t, it.t + (nn > 1 ? (it.d || 1.8) : 0), .55) };
        it.g.arr.forEach((x, k) => { if (k % 3 === 0) ev(x, 'tile', .45); }); ev(it.t, 'block', .6);
      } else if (it.bars) {
        const bs = it.bars, nn = bs.length, sp = it.spacing || 3.3, mx = Math.max(...bs.map(b => Math.abs(+b.value) || 0)) || 1, base = it.pos || [0, 1.5];
        it.g = bs.map((b, k) => {
          const [bx, by] = at2({ pos: [base[0] + (k - (nn - 1) / 2) * sp, base[1]] }, S);
          const t = b.at != null && isFinite(+b.at) ? +b.at : it.t + k * .7;
          ev(t - .05, 'servo', { d: .45, up: 1, gain: .6 }); ev(t + .3, 'block', { gain: .5, p: 1 + k * .05 });
          return { ...b, bx, by, t, h: Math.max(.15, Math.abs(+b.value) / mx * (it.maxH || 9)), c: HUE[b.hero ? 'hero' : (b.hue || it.hue || 'cost')] || b.hue || it.hue };
        });
      } else screenCues(it);
    }
    const topOf = it => (it.top ?? (it.prop === 'tower' && it.o && it.o.h ? it.o.h + .6 : it.prop === 'coinStack' ? (it.o?.n || 6) * .24 + .1 : TOP[it.prop] ?? 2)) * (it.s || 1);
    const colOf = (c, d) => HUE[c] || c || d;
    function world(iso, t) {
      for (const it of items) {
        if (it.prop) {
          const fn = P.PROPS[it.prop] || P.crate, o = { ...(it.o || {}) };
          if (it.hue) o.c = colOf(it.hue);
          if (it.grow) o.f = eo(seg(t, it.t, it.t + (it.grow === true ? .9 : +it.grow)));
          P.put(iso, t, it.t, it.px, it.py, 0, I => fn(I, o), { s: it.s || 1, rot: it.rot || 0 });
        } else if (it.figures) {
          const nn = Math.max(1, Math.round(+it.figures)), sp = it.spacing || 1.15;
          for (let k = 0; k < nn; k++) {
            const st = P.landing(t, it.t + k * .12, { H: 3, fall: .2 }); if (!st) continue;
            const off = (k - (nn - 1) / 2) * sp;
            P.figure(iso, it.px + off * R2, it.py - off * R2, st.dz, { h: it.h || 2.4, body: colOf(it.hue, HUE.stone), face: k % 2 ? -1 : 1 });
          }
        } else if (it.route) {
          const a = eo(seg(t, it.t, it.t + (it.d || .9))); if (a <= 0) continue;
          const tip = P.route(iso, it.pts, a, { lw: 4, dash: [14, 10], off: -t * 40, layer: 1 });
          if (it.coin !== false && a < 1 && tip) P.coin(iso, tip[0], tip[1], .06, { s: .8, c: HUE.kept });
        } else if (it.stack) {
          const G = it.g, c = colOf(it.hue, it.g.n === 1 ? HUE.hero : HUE.cost);
          for (let k = 0; k < G.n; k++) {
            const st = P.landing(t, G.arr[k], { H: 4, fall: .22 }); if (!st) continue;
            const L = Math.floor(k / G.per), r = Math.floor((k % G.per) / G.cols), q = k % G.cols;
            iso.box(G.x0 + q * G.gp, G.y0 + r * G.gp, L * G.sz + st.dz, G.sz, G.sz, G.sz * st.sz, tri(k % 2 ? hex(mix(c, '#FFFFFF', .08)) : c, .24, .26));
          }
        } else if (it.bars) {
          for (const b of it.g) {
            const f = it.w || 1.9, st = P.landing(t, it.t - .1, { H: 2, fall: .18 });
            if (st) iso.box(b.bx - f / 2 - .35, b.by - f / 2 - .35, st.dz, f + .7, f + .7, .16 * st.sz, tri('#D9DCE1', .2, .2), { bias: -2 });
            const g2 = seg(t, b.t - .4, b.t + .1); if (g2 <= 0) continue;
            const hh = .02 + b.h * back(g2, 1.4);
            if ((it.style || 'pillar') === 'pillar') {
              iso.cyl(b.bx, b.by, .16, f * .44, hh, tri(b.c, .22, .26), { n: 22 });
              iso.cyl(b.bx, b.by, hh + .16, f * .52, .22, tri(hex(mix(b.c, INK, .15)), .22, .26), { n: 22 });
            } else iso.box(b.bx - f / 2, b.by - f / 2, .16, f, f, hh, tri(b.c, .22, .26));
          }
        }
      }
    }
    function overlay(g, iso, t) {
      if (s.title) U.chipTag(g, String(s.title).toUpperCase(), LAY.left + 10, LAY.top + 30, { p: seg(t, A.t0 + .1, A.t0 + .45), size: 34, rot: -2 });
      if (s.source) U.srcChip(g, LAY.left + 6, LAY.bot - 52, s.source, seg(t, A.t0 + .4, A.t0 + .8), { size: 26, maxW: 900 });
      for (const it of items) {
        if (it.bars) {
          const f = it.w || 1.9;
          for (const b of it.g) {
            const g2 = seg(t, b.t - .4, b.t + .1); if (g2 <= 0) continue;
            const hh = .02 + b.h * back(g2, 1.4), top = iso.L(b.bx, b.by, hh + .5), a = seg(t, b.t + .05, b.t + .4);
            U.bigNum(g, top[0], top[1] - 14, fmt(+b.value, it.unit || b.unit || ''), a, { size: it.ns || 62, align: 'center' });
            const base = iso.L(b.bx + f / 2 + .35, b.by + f / 2 + .35, 0), colW = Math.max(200, (it.spacing || 3.3) * 1.22 * iso.cam.k - 20);
            const lab = U.fit(String(b.label || '').toUpperCase(), colW, 2, 32, 30, 600, 0, U.MONO), la = seg(t, b.t - .2, b.t + .3);
            if (la > 0) lab.lines.forEach((Ln, k) => U.wipeText(g, Ln, base[0] - 20, base[1] + 44 + k * (lab.size + 8), la, { size: lab.size, weight: 600, align: 'center', font: U.MONO, id: 'bar:' + Ln }));
          }
          continue;
        }
        const label = it.label != null ? String(it.label).toUpperCase() : null;
        if (label || it.num) {
          let ax, ay, wx, wy;
          if (it.prop || it.figures) [wx, wy] = [it.px, it.py];
          else if (it.stack) [wx, wy] = [it.g.cx, it.g.cy];
          else if (it.route) { const m = it.pts[Math.floor((it.pts.length - 1) / 2)], m2 = it.pts[Math.ceil((it.pts.length - 1) / 2)]; [wx, wy] = [(m[0] + m2[0]) / 2, (m[1] + m2[1]) / 2]; }
          else continue;
          if (it.prop) [ax, ay] = iso.L(wx, wy, topOf(it));
          else if (it.figures) [ax, ay] = iso.L(wx, wy, (it.h || 2.4) * 1.05);
          else if (it.stack) [ax, ay] = iso.L(wx, wy, it.g.top);
          else [ax, ay] = iso.L(wx, wy, .06);
          // side and wrap come from where the item stands on the board (h, screen-aligned, from the centre), not from the
          // drifting camera: a label never changes side or line breaks mid-scene. Default: toward the centre of the frame.
          const h = (wx - wy) / Math.SQRT2, axSet = W / 2 - (F.sx || 0) + (wx - wy) * C30 * F.k;
          const dir = it.dir ?? (h > .6 ? -1 : 1), len = 46, room = dir > 0 ? LAY.right - (axSet + len + 12) : (axSet - len - 12) - LAY.left;
          const lf = label ? U.fit(label, it.lw || Math.max(200, room), 3, 36, 30, 600, 3) : { size: 34, lines: [] };
          const ta = it.stack ? it.g.arr[it.g.n - 1] + .2 : it.t + .1;   // Shorts pace: pin and text in .6 s
          U.pinAt(g, ax, ay, { a: seg(t, ta, ta + .6), up: it.up ?? 110, dir, len, lines: lf.lines, ts: lf.size, num: it.num, ns: it.ns || 60, note: it.note, noteSize: 30, dot: it.hue === 'hero' ? 'hero' : null });
        } else if (!it.prop && !it.figures && !it.route && !it.stack) screenItem(g, it, t);
      }
    }
    return { B, F, items, world, overlay };
  }

  let nb = 0;
  acts.forEach(A => Object.assign(A, A.type === 'headline' ? headline(A) : A.type === 'exhibit' ? exhibit(A) : board(A, nb++)));

  // ------------------------------------------------------------ camera (per board: arrive, drift; glide between boards)
  const toCam = (B, f) => { const k = f.k, sx = f.sx || 0, sy = f.sy || 0; return { x: B.x + f.x + sy / k + sx / (2 * C30 * k), y: B.y + f.y + sy / k - sx / (2 * C30 * k), z: B.z + f.z, k }; };
  const camLerp = (a, b, f, dip = 0) => ({ x: lerp(a.x, b.x, f), y: lerp(a.y, b.y, f), z: lerp(a.z, b.z, f), k: Math.exp(lerp(Math.log(a.k), Math.log(b.k), f) - dip * Math.sin(Math.PI * f)) });
  acts.forEach((A, j) => {
    if (A.flat) return;
    const pv = acts[j - 1], nx = acts[j + 1];
    A.glideIn = !!(pv && !pv.flat);
    A.w0 = A.glideIn ? A.t0 - .4 : A.t0;
    A.w1 = nx ? (nx.flat ? nx.t0 : nx.t0 - .4) : DUR + 1;
    A.tA = A.t0 + (A.glideIn ? .3 : .75);
    A.ca = toCam(A.B, { ...A.F, k: A.F.k * .97 }); A.cb = toCam(A.B, { ...A.F, k: A.F.k * 1.05 }); A.c0 = toCam(A.B, { ...A.F, k: A.F.k * .8 });
    if (A.glideIn) ev(A.w0 + .05, 'whoosh', { gain: .5, d: .6 }); else if (j > 0) ev(A.t0 - .15, 'whoosh', { gain: .45, d: .4 });
  });
  function camAt(A, t) {
    if (t < A.tA) {
      if (A.glideIn) { const pv = acts[A.j - 1], d = Math.hypot(A.ca.x - pv.cb.x, A.ca.y - pv.cb.y); return camLerp(pv.cb, A.ca, eio(seg(t, A.w0, A.tA)), clamp(.12 + d / 140, .12, .5)); }
      return camLerp(A.c0, A.ca, eo(seg(t, A.t0, A.tA)));
    }
    return camLerp(A.ca, A.cb, seg(t, A.tA, Math.max(A.tA + .5, A.w1)));
  }
  const WIPES = acts.filter((A, j) => j > 0 && (A.flat || acts[j - 1].flat)).map(A => [A.t0, A.flat ? INKS.yellow : INK]);
  WIPES.forEach(([tc]) => ev(tc - .15, 'whoosh', { gain: .55, d: .4 }));

  // ------------------------------------------------------------ world drawing (film.js board kit, portrait frame)
  let patC = null, patK = -1;
  function lattice(g, iso) {
    const k = iso.cam.k; if (k > 80) return;
    const step = k < 9 ? 8 : k < 18 ? 4 : 2, a = C30 * k * step, b = .5 * k * step;
    if (Math.abs(patK - k * step) > .01) {
      const tw = Math.max(2, Math.round(2 * a)), th = Math.max(2, Math.round(2 * b));
      patC = new OffscreenCanvas(tw, th); const c = patC.getContext('2d'), r = clamp(k / 14, 1, 2.2);
      c.fillStyle = 'rgba(20,33,61,.16)'; for (const [x, y] of [[0, 0], [tw, 0], [0, th], [tw, th], [tw / 2, th / 2]]) c.fillRect(x - r / 2, y - r / 2, r, r);
      patK = k * step; patC._sx = 2 * a / tw; patC._sy = 2 * b / th;
    }
    const o = iso.P(0, 0, ZG), pat = g.createPattern(patC, 'repeat');
    pat.setTransform(new DOMMatrix([patC._sx, 0, 0, patC._sy, o[0], o[1]]));
    g.fillStyle = pat; g.fillRect(0, 0, W, H);
  }
  function boardVisible(iso, B) {
    const xs = [], ys = [];
    for (const [x, y] of [[0, 0], [B.w, 0], [0, B.d], [B.w, B.d]]) for (const z of [B.z - 2.5, B.z + 11]) { const p = iso.P(B.x + x, B.y + y, z); xs.push(p[0]); ys.push(p[1]); }
    return Math.max(...xs) > -60 && Math.min(...xs) < W + 60 && Math.max(...ys) > -60 && Math.min(...ys) < H + 60;
  }
  function shadow(iso, B) {
    iso.add(-1e9, () => {
      const g = iso.g, c = iso.P(B.x + B.w / 2 + 2.5, B.y + B.d / 2 + 2.5, ZG), k = iso.cam.k, rx = (B.w + B.d) * .5 * C30 * k * 1.05, ry = rx * .55;
      if (rx < 2) return;
      const gr = g.createRadialGradient(c[0], c[1], 0, c[0], c[1], rx); gr.addColorStop(0, 'rgba(20,33,61,0.16)'); gr.addColorStop(.6, 'rgba(20,33,61,0.07)'); gr.addColorStop(1, 'rgba(20,33,61,0)');
      g.save(); g.translate(c[0], c[1]); g.scale(1, ry / rx); g.translate(-c[0], -c[1]); g.fillStyle = gr; g.beginPath(); g.arc(c[0], c[1], rx, 0, TAU); g.fill(); g.restore();
    }, 0);
  }
  function slab(iso, B) {           // pale top band + hue strata with pin rows (film.js slabPart)
    const base = HUE[B.hue] || B.hue, w = B.w, d = B.d;
    iso.box(0, 0, -.7, w, d, .7, tri(pale(base, .8), .25, .12), { bias: -1000, cull: false });
    iso.box(0, 0, -2.3, w, d, 1.6, tri(base, .2, .26), { bias: -1000, cull: false, decal: I => {
      if (iso.cam.k < 9) return; const pc = hex(mix(base, INK, .45)), n1 = Math.round(w * 1.4), n2 = Math.round(d * 1.4);
      for (let i = 0; i < n1; i++) { const xa = (i + .3) / n1 * w, xb = xa + .3 / 1.4; P.quad(I, [[xa, d, -2.15], [xb, d, -2.15], [xb, d, -1.95], [xa, d, -1.95]], pc); }
      for (let i = 0; i < n2; i++) { const ya = (i + .3) / n2 * d, yb = ya + .3 / 1.4; P.quad(I, [[w, ya, -2.15], [w, yb, -2.15], [w, yb, -1.95], [w, ya, -1.95]], pc); }
    } });
  }

  // ------------------------------------------------------------ HUD, caption pill, footnote
  function hud(g, t) {
    g.save(); g.font = `800 28px ${U.MONO}`; g.letterSpacing = '1px'; g.textBaseline = 'alphabetic';
    let s1 = String(doc.file || 'CASE FILE').toUpperCase(); while (g.measureText(s1).width > 760 && s1.length > 8) s1 = s1.slice(0, -2).trimEnd() + '…';
    const w1 = g.measureText(s1).width + 40;
    g.fillStyle = INK; g.beginPath(); g.roundRect(LAY.left, 112, w1, 52, 10); g.fill();
    g.fillStyle = INKS.cream; g.fillText(s1, LAY.left + 20, 148);
    g.fillStyle = INK; g.fillText('MARK TO MARKET', LAY.left + 34, 208);
    if (Math.floor(t * 1.6) % 2 === 0) { g.fillStyle = INKS.red; g.beginPath(); g.arc(LAY.left + 12, 198, 10, 0, TAU); g.fill(); }
    g.restore();
    U.reg('hud', s1, LAY.left, 112, LAY.left + w1, 164, true);
    if (doc.tag) U.stamp(g, LAY.left + w1 + 26, 138, String(doc.tag).toUpperCase(), 1, { size: 30, rot: -4 });   // REPORTED / ESTIMATE on every frame
  }
  const isKw = tok => { const b = tok.toLowerCase().replace(/[^a-z0-9$%×.-]/g, '').replace(/^[.-]+|[.-]+$/g, ''); return /[0-9$%×]/.test(tok) || (b && KW.has(b)); };
  function caption(g, t) {
    const c = CAPS.find(c2 => t >= c2.t0 && t < c2.t1 + .12); if (!c) return;
    const a = seg(t, c.t0, c.t0 + .22), out = seg(t, c.t1, c.t1 + .12); if (out >= 1) return;
    const toks = c.text.split(/\s+/).filter(Boolean);
    let size = 70; const font = s => `800 ${s}px ${U.SANS}`;
    g.save(); g.letterSpacing = '0px';
    const width = () => { g.font = font(size); return g.measureText(toks.join(' ')).width; };
    while (width() > 840 && size > 46) size -= 2;
    const w = width(), padX = 34, hh = size * 1.62, sp = g.measureText(' ').width;
    g.translate(LAY.cx, LAY.capY + 26 * (1 - eo(a)) + 30 * out); g.rotate((-.6 - 1.2 * (1 - eo(a))) * Math.PI / 180);
    const sc = lerp(.84, 1, back(a, 1.8)); g.scale(sc, sc); g.globalAlpha *= Math.min(1, a * 5) * (1 - out);
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = INK; g.beginPath(); g.roundRect(-w / 2 - padX + 8, -hh / 2 + 8, w + padX * 2, hh, 18); g.fill(); g.restore();
    g.fillStyle = INK; g.beginPath(); g.roundRect(-w / 2 - padX, -hh / 2, w + padX * 2, hh, 18); g.fill();
    g.font = font(size); g.textBaseline = 'alphabetic'; g.textAlign = 'left'; let x = -w / 2;
    for (const tk of toks) { g.fillStyle = isKw(tk) ? INKS.yellow : INKS.cream; g.fillText(tk, x, size * .36); x += g.measureText(tk).width + sp; }
    g.restore();
    U.reg('sub', c.text, LAY.cx - w / 2 - padX, LAY.capY - hh / 2, LAY.cx + w / 2 + padX, LAY.capY + hh / 2, true);
  }
  function footnote(g) {
    if (!doc.footnote) return;
    U.text(g, String(doc.footnote), LAY.cx, LAY.footY, { size: 28, weight: 500, align: 'center', color: INK, id: 'foot', pass: true });
  }

  // ------------------------------------------------------------ frame
  function render(g, t, opt = {}) {
    U.txStart(); U.setNight(0);
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
    PE.st.t = t; PE.st.B = Math.floor(t * 10); PE.st.frame = Math.round(t * 24);
    let cur = 0; for (let j = 0; j < acts.length; j++) if (t >= acts[j].t0) cur = j;
    const A = acts[cur];
    g.drawImage(ground(), 0, 0);
    if (A.flat) A.draw(g, t);
    else {
      const jw = acts.findIndex(X => !X.flat && t >= X.w0 && t < X.w1), C = acts[jw >= 0 ? jw : cur];
      const iso = new Iso(g, W, H); iso.cam = camAt(C, t);
      lattice(g, iso);
      const show = [];
      if (C.j > 0 && !acts[C.j - 1].flat && t < C.t0 + .5) show.push(acts[C.j - 1]);
      show.push(C);
      for (const X of show) {
        if (!boardVisible(iso, X.B)) continue;
        shadow(iso, X.B); iso.push(X.B.x, X.B.y, X.B.z); slab(iso, X.B); X.world(iso, t); iso.pop();
      }
      iso.flush();
      const nx = acts[cur + 1], fade = nx && !nx.flat ? 1 - seg(t, nx.t0 - .4, nx.t0 - .15) : 1;
      if (fade > 0) { iso.push(A.B.x, A.B.y, A.B.z); g.save(); g.globalAlpha = fade; A.overlay(g, iso, t); g.restore(); iso.pop(); }
    }
    for (const [tc, col] of WIPES) dotWipe(g, t, tc, col);
    if (!opt.nohud) hud(g, t);
    if (!opt.nosub) caption(g, t);
    footnote(g);
    if (!opt.nopaper) { g.save(); g.globalCompositeOperation = 'multiply'; g.drawImage(buildPaper(), 0, 0); g.restore(); grain(g, PE.st.frame); }
    return U.txTake();
  }
  return { DUR, EV: EV.sort((a, b) => a.t - b.t), CAPS, acts, render };
}

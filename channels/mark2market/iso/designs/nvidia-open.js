// Cold open of nvidia-doc (ch01, 0-85 s), hand-directed as one run of boards and one flat exhibit; s013 (the title)
// stays generic. index.js gates this file to K.meta.video === 'nvidia-doc'.
//   A  s000-s001  THE CLOSE: a generic exchange, a calendar (the date), a clock that spins to the hour, a bell that rings;
//                 a chip lands, dashed routes run out to a ring of AI systems, then the ticker board shows the close.
//   B  s002       EXHIBIT (flat paper): the close as a halftone numeral, the label chips land on their words, and a pencil
//                 draws the day's drop as two bars at true proportion (the bar shortens by the % in the stat label).
//   C  s003       SCALE REVEAL: the Nov 20 close stands as a column; "six weeks earlier" the Oct high rises beside it at the
//                 same scale, the camera pulls out, a dashed ghost shows the fall; peak value pin from the chart title.
//   D  s004-s005  THE QUARTER: wafer + check ("nothing wrong"), a calendar marks the days, a report stack; then one cube per
//                 $1B of the quarter's revenue (the fraction as a partial cube), and a demand queue outrunning a small
//                 chip supply.
//   E  s006-s008  ONE MAN: an empty lit stage with a ghost figure; the faceless figure arrives with one tile per year;
//                 three role plates fall flat on CEO / president / board, he walks off; the board table, a dashed route,
//                 he walks back.
//   F  s009       SCALE REVEAL: value at the low as a block; the one-day gain lands on top at true proportion (% in label).
//   G  s010       THE BALANCE: one faceless figure against a block "close to a trillion dollars"; the beam settles level.
//   H  s011-s012  THE ROAD: reform school, diner, a long road up to the company tower; a tie line, the exit, the top of
//                 the tower lifts away as a dashed ghost (NOT TO SCALE).
// Numbers come from the scene JSON (stat.value / stat.label / chart.y / chart.title) or are spoken in the narration.
// Times come from word timings with fractional fallbacks, so a re-voice only shifts the builds. Pure functions of t.
import { person } from '../engine.js';
import { C, F, numeral, pencilStroke, handText, drawPencil, halftone, text as ptext, measure as pmeasure } from '../paper/engine.js';

const OPEN = {};

// ------------------------------------------------------------------ local helpers
function kit(K) {
  const { S, HUE, T3, pale, dark, INK, tri, seg, eo, back } = K;
  const H = {};
  // word time, else a fraction of the scene (never throws)
  H.w = (i, word, frac, n = 0) => { const s = S[i]; const r = s ? K.wtry(i, word, n) : null; return r ?? (s ? s.start + frac * s.dur : 0); };
  H.has = (i, re) => re.test(String((S[i] && S[i].text) || ''));
  // spoken-number words -> number (up to 999), or null
  const ONES = { zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19 };
  const TENS = { twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90 };
  H.wnum = str => {
    const p = String(str || '').toLowerCase().replace(/[^a-z-]/g, '').split('-').filter(Boolean); if (!p.length) return null;
    let v = 0; for (const q of p) { if (q in TENS) v += TENS[q]; else if (q in ONES) v += ONES[q]; else return null; } return v;
  };
  // ghost of a faceless figure (alpha a)
  H.ghost = (iso, x, y, z, a, o = {}) => {
    if (a <= 0) return;
    iso.bill(x, y, z, g => { g.globalAlpha *= a; person(g, { h: o.h || 2.3, body: o.body || '#8a90a3', hair: '#6f7488', skin: '#b9b4a8', arm: .2, face: 1 }); }, { r: 3 });
  };
  // dashed ground ring
  H.ring = (iso, x, y, z, r, a, o = {}) => {
    if (a <= 0) return; const pts = [];
    for (let k = 0; k <= 28; k++) { const u = k / 28 * K.TAU * eo(a); pts.push([x + Math.cos(u) * r, y + Math.sin(u) * r, z]); }
    iso.line3(pts, INK, o.lw || 2, { dash: [5, 4], a: o.alpha ?? .85, layer: o.layer });
  };
  // a small "AI system" node: dark compute box with a lit top strip
  H.node = (iso, o = {}) => {
    const s = o.s || .9, h = o.h || 1.2, c = HUE.compute;
    iso.box(-s / 2, -s / 2, 0, s, s, h, T3('compute'), { decal: I => {
      if (iso.cam.k < 12) return;
      for (let q = 0; q < 3; q++) K.P.quad(I, [[-s / 2 + .15, s / 2 + .01, .25 + q * .3], [s / 2 - .15, s / 2 + .01, .25 + q * .3], [s / 2 - .15, s / 2 + .01, .35 + q * .3], [-s / 2 + .15, s / 2 + .01, .35 + q * .3]], q === (o.lit ?? 1) ? PAPERISH : dark(c, .35));
    } });
  };
  const PAPERISH = '#f8f1de';
  // generic plinth
  H.plinth = (iso, x, y, w, d, h, c = 'stone') => iso.box(x, y, 0, w, d, h, T3(pale(c, .45)));
  // a low building with window band and flat roof cap
  H.house = (iso, o = {}) => {
    const w = o.w || 4, d = o.d || 3, h = o.h || 2, c = o.c || pale('stone', .25);
    iso.box(-w / 2, -d / 2, 0, w, d, h, tri(c, .22, .26), { decal: I => {
      if (iso.cam.k < 10) return;
      for (let k = 0; k < (o.win || 3); k++) { const x0 = -w / 2 + .4 + k * (w - .8) / (o.win || 3); K.P.quad(I, [[x0 + .1, d / 2 + .01, h * .4], [x0 + (w - .8) / (o.win || 3) - .1, d / 2 + .01, h * .4], [x0 + (w - .8) / (o.win || 3) - .1, d / 2 + .01, h * .75], [x0 + .1, d / 2 + .01, h * .75]], dark(c, .3)); }
    } });
    iso.box(-w / 2 - .15, -d / 2 - .15, h, w + .3, d + .3, .25, tri(o.cap || dark(c, .08), .2, .2));
  };
  // exhibit label like film.js numbers it (stat / chart scenes in order)
  H.exLabel = i => { let n = 0; for (let k = 0; k <= i; k++) if (S[k].type === 'stat' || S[k].type === 'chart') n++; return `EXHIBIT ${K.meta.no ?? 1}.${n}`; };
  H.fade = (t, a0, a1, b0, b1) => seg(t, a0, a1) * (b0 == null ? 1 : 1 - seg(t, b0, b1));
  return H;
}

// dressed margin ring like the generic boards (film.js draws dress.js for an act with `dress`)
function ringed(r, pad) {
  const b = r.board, w0 = b.w, d0 = b.d, ox = pad.x0, oy = pad.y0;
  const sh = f => ({ ...f, ...(f.x != null ? { x: f.x + ox } : {}), ...(f.y != null ? { y: f.y + oy } : {}) });
  const wf = r.world, of = r.overlay;
  return {
    ...r,
    board: { ...b, w: w0 + pad.x0 + pad.x1, d: d0 + pad.y0 + pad.y1 },
    frame: sh(r.frame), shots: (r.shots || []).map(([t, f, e]) => [t, sh(f), e]),
    world: wf && ((iso, t, B) => { iso.push(ox, oy, 0); wf(iso, t, B); iso.pop(); }),
    overlay: of && ((g, iso, t, B, fade) => { iso.push(ox, oy, 0); of(g, iso, t, B, fade); iso.pop(); }),
    dress: { pad, inner: [ox, oy, ox + w0, oy + d0] },
  };
}
const PAD = { x0: 2.4, x1: 2.4, y0: 2.0, y1: 2.6 };
const MONTHS = 'january|february|march|april|may|june|july|august|september|october|november|december';

// ================================================================== A: THE CLOSE (s000 + s001)
OPEN.ch01_s000 = (K, i, s) => {
  const s1 = K.S[i + 1]; if (s1?.id !== 'ch01_s001') return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, accel, ev } = K, H = kit(K), j = i + 1;
  const w = 26, d = 16;
  // timing
  const tFri = H.w(i, 'friday', .07), tFour = H.w(i, 'four', .47), tClosing = H.w(i, 'closing', .62), tBell = H.w(i, 'bell', .67);
  const tWall = H.w(i, 'wall', .78);
  const tNV = H.w(j, 'nvidia', .03), tChips = H.w(j, 'chips', .19), tPower = H.w(j, 'power', .22), tEvery = H.w(j, 'every', .31);
  const tEarth = H.w(j, 'earth', .48), tSettled = H.w(j, 'settled', .59), tPrice = K.wtry(j, 'twenty-five') ?? K.wtry(j, 'dollars') ?? (s1.start + .77 * s1.dur);
  // data from the scenes: date and hour from the narration, price + source from the next stat scene
  const dm = String(s.text).match(new RegExp(`(monday|tuesday|wednesday|thursday|friday|saturday|sunday),?\\s+(${MONTHS})\\s+(\\d{1,2})(?:st|nd|rd|th)?,?\\s+(\\d{4})`, 'i'));
  const hm = String(s.text).match(/\b([a-z]+)\s+in the (afternoon|morning|evening)/i), hour = hm ? H.wnum(hm[1]) : null;
  const hourLabel = hour != null && hour >= 1 && hour <= 12 ? `${hour}:00 ${hm[2].toLowerCase() === 'morning' ? 'AM' : 'PM'}` : null;
  const st2 = K.S[i + 2], price = st2 && st2.type === 'stat' && st2.stat && /^\$\d/.test(String(st2.stat.value)) ? String(st2.stat.value) : null;
  const priceLab = price ? String(st2.stat.label || '').split('·')[0].trim() : '';
  const wall = H.has(i, /wall street/i);
  // layout
  const BANK = [5.4, 5.0], BELL = [11.6, 11.8], CLOCK = [2.6, 12.8], CAL = [2.0, 8.4];
  const TK = { x0: 13.4, x1: 24.2, y: 2.4 }, CHIP = [18.6, 10.6];
  const NODES = [[13.6, 8.2], [13.8, 13.2], [16.6, 15.0], [20.8, 15.0], [23.8, 13.0], [24.0, 8.4], [21.4, 6.0], [15.8, 6.0]];
  const NARR = accel(NODES.length, tPower - .05, tEarth - .1, .7);
  const hourT = hour != null ? hour / 12 * K.TAU / .05 : 0;          // P.clock: hour hand angle = t * .05, minute = t * .6
  // sound
  ev(s.start + .1, 'block', { gain: .6 }); ev(tFri - .05, 'paper', { gain: .5 }); ev(tFour - .5, 'servo', { d: .6, gain: .45 }); ev(tFour + .1, 'tick', { gain: .6 });
  ev(tBell, 'note', { m: 79, gain: .9 }); ev(tBell + .35, 'note', { m: 76, gain: .6 }); ev(tWall, 'pop', { gain: .5 });
  ev(tNV, 'tick', { gain: .5 }); ev(tChips - .05, 'clink', { gain: .8 }); ev(tPower, 'pen', { d: .6, gain: .5 });
  NARR.forEach((t, k) => { if (k % 2 === 0) ev(t, 'tile', { gain: .45 + k * .04 }); }); ev(tEarth, 'hum', { d: 1.6, gain: .4 });
  ev(tSettled, 'slide', { gain: .5 }); if (price) { ev(tPrice, 'pop', { gain: .9 }); ev(tPrice + .25, 'paper', { gain: .4 }); }
  K.use('bank'); K.use('clock'); K.use('chip');
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: 5.0, y: 7.0, z: 2.4, k: 60, sx: 80, sy: 60 },
    drift: 0,
    shots: [
      [tFri + .8, { x: 5.0, y: 7.4, z: 2.4, k: 62, sx: 80, sy: 60 }],
      [tFour + .15, { x: 4.0, y: 11.0, z: 3.4, k: 62, sx: 0, sy: 40 }],
      [tBell, { x: 9.6, y: 10.6, z: 2.4, k: 64, sx: -40, sy: 40 }],
      [tWall + .5, { x: 7.6, y: 8.2, z: 2.2, k: 50, sx: 0, sy: 40 }],
      [tChips + .2, { x: 18.6, y: 10.6, z: 1.0, k: 60, sx: 0, sy: 40 }],
      [tEarth + .3, { x: 18.8, y: 10.6, z: 1.0, k: 46, sx: 0, sy: 40 }],
      [tSettled + .7, { x: 17.6, y: 4.4, z: 2.4, k: 58, sx: 220, sy: -40 }],
      [s1.start + s1.dur - .3, { x: 17.6, y: 4.4, z: 2.4, k: 61, sx: 220, sy: -40 }],
    ],
    world(iso, t) {
      // exchange (generic institution)
      P.put(iso, t, s.start + .15, BANK[0], BANK[1], 0, I => P.bank(I, { w: 6.4, d: 4.2 }), { mode: 'rise', d: .5 });
      // calendar block (the date) and the clock that spins to the hour
      P.put(iso, t, tFri - .1, CAL[0], CAL[1], 0, I => P.calendar(I, { lit: t > tFri + .25 ? 1 : 0 }), { mode: 'rise', d: .35 });
      const ct = lerp(hourT - 9, hourT, eio(seg(t, tFour - .6, tFour + .15)));
      P.put(iso, t, tFour - .7, CLOCK[0], CLOCK[1], 0, I => P.clock(I, { t: ct }), { mode: 'rise', d: .35 });
      // the bell: yoke + bell that swings when it rings
      P.put(iso, t, tClosing - .45, BELL[0], BELL[1], 0, I => {
        I.box(-1.3, -.15, 0, .3, .3, 3.6, T3(dark('stone', .25))); I.box(1.0, -.15, 0, .3, .3, 3.6, T3(dark('stone', .25)));
        I.box(-1.4, -.25, 3.6, 2.8, .5, .3, T3(dark('stone', .35)));
        const u = Math.max(0, t - tBell), sw = t > tBell ? Math.sin(u * 13) * Math.exp(-u * 1.6) * .45 : 0;
        I.cone(sw, 0, 2.0, .95, 1.55, T3('cost'), { n: 18 });
        I.sphere(sw * 1.5, 0, 1.85, .22, T3(dark('cost', .3)));
      }, { mode: 'rise', d: .4 });
      // ticker board on two posts, facing +y
      P.put(iso, t, s.start + .5, 0, 0, 0, I => {
        I.box(TK.x0 + .6, TK.y - .1, 0, .3, .3, 1.2, T3(dark('stone', .3))); I.box(TK.x1 - .9, TK.y - .1, 0, .3, .3, 1.2, T3(dark('stone', .3)));
        I.box(TK.x0, TK.y - .3, 1.2, TK.x1 - TK.x0, .5, 2.6, T3('compute'), { decal: Q => {
          if (iso.cam.k < 9) return; const Y = TK.y + .21;
          for (let k = 0; k < 22; k++) { const x = TK.x0 + .35 + ((k * .5 + t * 1.6) % (TK.x1 - TK.x0 - .7)); P.quad(Q, [[x, Y, 1.42], [x + .28, Y, 1.42], [x + .28, Y, 1.52], [x, Y, 1.52]], k % 3 ? dark('compute', .1) : pale('compute', .45)); }
        } });
      }, { mode: 'rise', d: .5 });
      const ty = TK.y + .23;
      if (t > tNV) iso.text3('NVIDIA', TK.x0 + .5, ty, 3.05, { plane: 'xz', size: .72, weight: 700, face: '#f8f1de', tri: tri('#f8f1de'), bias: 14 });
      if (price && t > tPrice - .05) {
        const p = back(seg(t, tPrice - .05, tPrice + .3), 1.8);
        iso.text3(price, TK.x0 + .5, ty, 1.7 + .02, { plane: 'xz', size: 1.15 * Math.max(.2, p), weight: 700, face: HUE.hero, tri: tri(HUE.hero), bias: 14 });
      } else if (t > tNV) iso.text3('— — —', TK.x0 + .5, ty, 1.75, { plane: 'xz', size: .8, weight: 700, face: pale('compute', .4), tri: tri(pale('compute', .4)), bias: 14 });
      // chip on a plinth, routes out to AI systems
      P.put(iso, t, tChips - .3, CHIP[0] - 2, CHIP[1] - 2, 0, I => I.box(0, 0, 0, 4, 4, .6, T3(pale('stone', .45))), { mode: 'rise', d: .3 });
      P.put(iso, t, tChips, CHIP[0], CHIP[1], .6, I => P.chip(I, { s: 3 }), { H: 5 });
      NODES.forEach(([x, y], k) => {
        const ta = NARR[k], ra = seg(t, ta - .3, ta + .05); if (ra <= 0) return;
        const dx = x - CHIP[0], dy = y - CHIP[1], L = Math.hypot(dx, dy), sx = CHIP[0] + dx / L * 2.1, sy = CHIP[1] + dy / L * 2.1;
        P.route(iso, [[sx, sy, .05], [x - dx / L * .7, y - dy / L * .7, .05]], ra, { layer: iso.L0 + .5, off: -t * 18 });
        P.put(iso, t, ta, x, y, 0, I => H.node(I, { lit: k % 3 }), { H: 4, fall: .2 });
      });
    },
    overlay(g, iso, t) {
      // date pin on the calendar
      if (dm) { const [ax, ay] = iso.L(CAL[0], CAL[1], 3.3); U.pinAt(g, ax, ay, { a: H.fade(t, tFri + .05, tFri + .7, tFour - .8, tFour - .5), up: 80, len: 40, dir: -1, lines: [dm[1].toUpperCase(), `${dm[2].slice(0, 3).toUpperCase()} ${dm[3]}, ${dm[4]}`], ts: 26 }); }
      if (hourLabel) { const [ax, ay] = iso.L(CLOCK[0], CLOCK[1], 5.5); U.pinAt(g, ax, ay, { a: H.fade(t, tFour + .1, tFour + .7, tClosing - .4, tClosing - .1), up: 60, len: 40, dir: 1, lines: [hourLabel], ts: 28 }); }
      // ring arcs from the bell
      if (t > tBell && t < tBell + 2.2) {
        const [bx, by] = iso.L(BELL[0], BELL[1], 2.6); g.save(); g.strokeStyle = INK; g.lineCap = 'round';
        for (let k = 0; k < 3; k++) { const u = seg(t, tBell + k * .22, tBell + k * .22 + .9); if (u <= 0 || u >= 1) continue; g.globalAlpha = (1 - u) * .9; g.lineWidth = 4; const r = 60 + u * 110;
          for (const sgn of [-1, 1]) { g.beginPath(); g.arc(bx, by, r, sgn > 0 ? -.55 : Math.PI - .55 + 1.1 - 1.1, sgn > 0 ? .55 : Math.PI + .55); g.stroke(); } }
        g.restore();
      }
      if (wall) { const [ax, ay] = iso.L(BANK[0], BANK[1], 4.6); U.pinAt(g, ax, ay, { a: H.fade(t, tWall, tWall + .6, tChips - .5, tChips - .2), up: 70, len: 40, dir: 1, lines: ['WALL STREET'], ts: 28 }); }
      // chips -> AI systems
      const [cx, cy] = iso.L(CHIP[0], CHIP[1], 1.6);
      U.pinAt(g, cx, cy, { a: H.fade(t, tChips + .05, tChips + .6, tSettled - .3, tSettled), up: 150, len: 40, dir: -1, lines: ['NVIDIA CHIPS'], ts: 26, dot: 'compute' });
      if (H.has(j, /every ai system/i)) { const [nx, ny] = iso.L(NODES[5][0], NODES[5][1], 1.3); U.pinAt(g, nx, ny, { a: H.fade(t, tEvery + .3, tEvery + .9, tSettled - .3, tSettled), up: 110, len: 40, dir: 1, lines: ['ALMOST EVERY', 'AI SYSTEM ON EARTH'], ts: 24 }); }
      // the close: big numeral with a leader from the ticker, source pill
      if (price) {
        const a = seg(t, tPrice, tPrice + .45);
        if (a > 0) {
          const [ax, ay] = iso.L(TK.x1 - 1.5, TK.y + .25, 3.8), nx = Math.min(1460, Math.max(1100, ax + 140)), ny = Math.max(250, Math.min(420, ay - 120));
          U.leader(g, ax, ay, nx - 14, ny - 40, seg(t, tPrice - .05, tPrice + .25));
          U.bigNum(g, nx, ny, price, a, { size: 120 });
          if (priceLab) { g.save(); g.globalAlpha *= a; U.text(g, priceLab.toUpperCase(), nx + 6, ny + 48, { size: 30, weight: 600, track: 2, id: 'lab:close' }); g.restore(); }
          U.srcChip(g, nx + 4, ny + 70, st2.source, seg(t, tPrice + .25, tPrice + .7));
        }
      }
    },
  }, PAD);
};

// ================================================================== B: THE LOW (s002), flat paper exhibit
OPEN.ch01_s002 = (K, i, s) => {
  if (s.type !== 'stat' || !s.stat) return null;
  const { U, seg, eo, eio, clamp, lerp, back, ev } = K, H = kit(K);
  const t0 = s.start, t1 = s.start + s.dur, val = String(s.stat.value), parts = String(s.stat.label || '').split('·').map(x => x.trim()).filter(Boolean);
  const pm = String(s.stat.label || '').match(/([−-])\s?(\d+(?:\.\d+)?)\s*%/), pct = pm ? parseFloat(pm[2]) : null;
  const bars = pct != null && pct > 0 && pct < 90;
  const tLow = H.w(i, 'low', .23), tDay = H.w(i, 'day', .49), tFell = Math.min(H.w(i, 'fell', .70), t0 + s.dur - 1.6);
  // the drop lands on "fell" (the % word comes too close to the fold-back), never later than 1.6 s before the scene ends
  const tPct = Math.min(K.wtry(i, 'fourteen') ?? K.wtry(i, 'percent') ?? H.w(i, 'percent', .85), tFell + .15);
  const tA = Math.min(tLow, t0 + 1.2), tB = Math.min(tDay - .2, tA + .9);
  const ex = H.exLabel(i), src = s.source;
  const chartNext = K.S[i + 1] && K.S[i + 1].chart, closeX = chartNext && chartNext.x ? String(chartNext.x[chartNext.x.length - 1] || '') : '';
  // which label part lands on which word: the % part on the % word, the "low" part on "low", the rest at the start
  const partT = parts.map(p => (/%/.test(p) ? tPct + .05 : /low|high/i.test(p) ? tLow + .05 : t0 + .55));
  const cx = bars ? 640 : 960, size = Math.min(bars ? 260 : 320, Math.floor(250 * (bars ? 920 : 1500) / Math.max(1, pmeasure(val, 250, F.bagel))));
  const times = [...val].map((_, k) => t0 + .35 + k * .06);
  ev(t0 + .3, 'paper', { gain: .7 }); times.forEach((tt, k) => { if (k % 2 === 0) ev(tt, 'tick', { gain: .5 }); }); ev(t0 + .35, 'hit', { gain: .8 });
  partT.forEach(tt => ev(tt, 'pop', { gain: .6 }));
  const BX = 1160, BW = 180, GAP = 100, BASE = 830, BH = 580, hClose = bars ? BH * (1 - pct / 100) : 0;
  if (bars) { ev(tA, 'pencil', { d: .5, gain: .6 }); ev(tA + .45, 'pencil', { d: .5, gain: .6 }); ev(tB, 'pencil', { d: .5, gain: .5 }); ev(tFell - .1, 'pencil', { d: .4, gain: .6 }); ev(tFell + .1, 'pencil', { d: .5, gain: .5 }); }
  const shakes = bars ? [[tFell, 8, .3]] : [];
  return {
    flat: true, dark: false, shakes,
    flatDraw(g, t) {
      K.paperBg.bgPaper(g, { edge: .5, edgeColor: C.red, halo: [cx, 470, 900, .5], haloColor: C.red });
      U.chipTag(g, ex, 110, 200, { p: seg(t, t0 + .25, t0 + .6), size: 28 });
      numeral(g, val, cx, 560, { size, fill: C.yellow, dot: C.red, times, tilt: -.01, step: size > 240 ? 16 : 13, tt: t });
      parts.forEach((p, k) => U.chipTag(g, p.toUpperCase(), cx, 680 + k * 64, { p: seg(t, partT[k], partT[k] + .3), size: 28, fill: /%|low/i.test(p) ? (/%/.test(p) ? C.red : C.card) : C.card, color: /%/.test(p) ? C.cream : C.navy, align: 'center', rot: k % 2 ? 1.5 : -1.5 }));
      if (bars) {
        const xa = BX, xb = BX + BW + GAP, top = BASE - BH;
        // day before (outline only) and the close (outline, then halftone fill), both from the same baseline
        const oA = [[xa, BASE], [xa, top], [xa + BW, top], [xa + BW, BASE]], oB = [[xb, BASE], [xb, BASE - hClose], [xb + BW, BASE - hClose], [xb + BW, BASE]];
        const pa = seg(t, tA, tA + .55), pb = seg(t, tA + .45, tA + 1.0), pf = eo(seg(t, tB, tB + .5)), pr = seg(t, tFell - .1, tFell + .35);
        g.save(); g.strokeStyle = C.navy; g.lineWidth = 5; g.beginPath(); g.moveTo(xa - 50, BASE); g.lineTo(xb + BW + 50, BASE); g.globalAlpha = seg(t, tA - .3, tA); g.stroke(); g.restore();
        pencilStroke(g, oA, { progress: pa, width: 5, seed: 3, color: C.navy });
        pencilStroke(g, oB, { progress: pb, width: 6, seed: 5, color: C.navy });
        if (pf > 0) { const hh = hClose * pf; g.save(); g.beginPath(); g.rect(xb, BASE - hh, BW, hh); g.clip(); g.fillStyle = C.yellow; g.fillRect(xb, BASE - hh, BW, hh); halftone(g, { x0: xb - 10, y0: top - 10, w: BW + 20, h: BH + 20, step: 18, angle: 45, color: C.navy, f: (X, Y) => lerp(.25, .6, clamp((Y - top) / BH)), maxK: .55 }); g.restore(); }
        // the drop: dashed red ghost of the missing top + bracket + handwritten %
        if (pr > 0) {
          g.save(); g.strokeStyle = C.red; g.lineWidth = 4; g.setLineDash([12, 9]); g.globalAlpha = clamp(pr * 2); g.strokeRect(xb, top, BW, BH - hClose); g.restore();
          pencilStroke(g, [[xb + BW + 26, top], [xb + BW + 44, top], [xb + BW + 44, BASE - hClose], [xb + BW + 26, BASE - hClose]], { progress: pr, width: 5, seed: 9, color: C.red });
        }
        const hp = seg(t, tFell + .1, tFell + .6);
        const r = hp > 0 ? handText(g, pm[1] + pct + '%', xb + BW + 60, top + (BH - hClose) / 2 + 22, { size: 64, color: C.red, progress: hp }) : null;
        ptext(g, 'DAY BEFORE', xa + BW / 2, BASE + 44, { size: 24, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, tA + .3, tA + .6) });
        ptext(g, (closeX || 'CLOSE').toUpperCase(), xb + BW / 2, BASE + 44, { size: 24, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, tA + .8, tA + 1.1) });
        // the pencil
        let tip = null, lift = .05;
        if (pa > 0 && pa < 1) { const k = pa * 3, q = Math.min(2, Math.floor(k)); tip = [lerp(oA[q][0], oA[q + 1][0], k - q), lerp(oA[q][1], oA[q + 1][1], k - q)]; }
        else if (pb > 0 && pb < 1) { const k = pb * 3, q = Math.min(2, Math.floor(k)); tip = [lerp(oB[q][0], oB[q + 1][0], k - q), lerp(oB[q][1], oB[q + 1][1], k - q)]; }
        else if (pf > 0 && pf < 1) tip = [xb + BW * .5 + Math.sin(t * 30) * BW * .4, BASE - hClose * pf];
        else if (r && hp < 1) tip = r.tip;
        else if (r) { tip = r.tip; lift = seg(t, tFell + .6, tFell + 1.0); }
        if (tip && lift < 1 && t < t1 - .2) drawPencil(g, { tip, lead: pr > 0 ? 'red' : 'blue', lift, alpha: 1 });
      }
      U.srcChip(g, 110, 862, src, seg(t, t0 + .9, t0 + 1.3));
    },
  };
};

// ================================================================== C: SIX WEEKS EARLIER (s003), iso scale reveal
OPEN.ch01_s003 = (K, i, s) => {
  const ch = s.chart; if (!ch || !Array.isArray(ch.y) || ch.y.length !== 2 || !(ch.y[0] > 0 && ch.y[1] > 0)) return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, ev, fmt } = K, H = kit(K);
  const t0 = s.start, t1 = s.start + s.dur;
  const tSix = H.w(i, 'six', .07), tWeeks = H.w(i, 'weeks', .11), tWorth = H.w(i, 'worth', .32), tTril = H.w(i, 'trillion', .51), tHist = H.w(i, 'history', .80), tAny = H.w(i, 'any', .70);
  const vmax = Math.max(ch.y[0], ch.y[1]), HM = 9, hA = HM * ch.y[0] / vmax, hB = HM * ch.y[1] / vmax;
  const hi = ch.highlight ?? 1, colOf = k => (k === hi ? HUE.hero : pale('hero', .55));
  const A = [3.0, 7.6], B = [9.6, 1.0], FW = 3.2;           // same x + y: both stand on one screen baseline
  const peak = (String(ch.title || '').match(/\(([^)]*\$[\d.,]+\s*[TB][^)]*)\)/) || [])[1];
  const tag = K.illus(s) ? 'ILLUSTRATIVE' : K.attrib([s.source, ch.title].join(' '));
  ev(t0 + .15, 'block', { gain: .7 }); ev(t0 + .3, 'paper', { gain: .5 }); ev(tSix - .1, 'servo', { up: 1, d: 1.1, gain: .8 }); ev(tWeeks + .9, 'thud', { gain: .8 });
  ev(tTril - .1, 'pen', { d: .6, gain: .5 }); ev(tTril + .1, 'pop', { gain: .8 }); ev(tHist, 'note', { m: 76, gain: .6 });
  const col = (iso, x, y, h, c, keepT) => {
    if (h <= .01) return;
    iso.box(x, y, 0, FW, FW, h, tri(c, .22, .26), { decal: I => {
      if (iso.cam.k < 8) return; const n = Math.floor(h / .9);
      for (let r = 1; r <= n; r++) { const z = r * .9; if (z > h - .1) break; K.P.quad(I, [[x, y + FW + .01, z - .04], [x + FW, y + FW + .01, z - .04], [x + FW, y + FW + .01, z + .04], [x, y + FW + .01, z + .04]], dark(c, .25)); K.P.quad(I, [[x + FW + .01, y, z - .04], [x + FW + .01, y + FW, z - .04], [x + FW + .01, y + FW, z + .04], [x + FW + .01, y, z + .04]], dark(c, .3)); }
    } });
  };
  const hAt = t => hA * back(seg(t, tSix - .1, tWeeks + .9), 1.2);
  return ringed({
    board: { w: 16, d: 12, hue: 'stone', name: '' },
    frame: { x: B[0] + FW / 2, y: B[1] + FW / 2, z: 2.6, k: 68, sx: -120, sy: 40 },
    drift: 0,
    shots: [
      [tSix - .1, { x: B[0] + FW / 2, y: B[1] + FW / 2, z: 2.6, k: 66, sx: -120, sy: 40 }],
      [tWeeks + 1.0, { x: 7.0, y: 5.2, z: 5.6, k: 50, sx: -150, sy: 30 }],
      [tHist + .3, { x: 7.0, y: 5.2, z: 5.6, k: 48, sx: -150, sy: 30 }],
      [t1 - .2, { x: 7.0, y: 5.2, z: 5.6, k: 47, sx: -150, sy: 30 }],
    ],
    world(iso, t) {
      // zero line through both feet
      iso.line3([[A[0] - 1, A[1] + FW + .6, .03], [B[0] + FW + .6, B[1] - 1, .03]], INK, 2, { dash: [8, 6], a: .6, layer: iso.L0 + .5 });
      const rb = P.rising(t, t0 + .1, .5); if (rb) col(iso, B[0], B[1], hB * rb.sz, colOf(1));
      col(iso, A[0], A[1], hAt(t), colOf(0));
      // the fall: dashed ghost on top of the close, up to the high
      const ga = seg(t, tWorth, tWorth + .5);
      if (ga > 0 && hA > hB) {
        const z0 = hB, z1 = hB + (hA - hB) * eo(ga), x0 = B[0], y0 = B[1], x1 = B[0] + FW, y1 = B[1] + FW;
        iso.line3([[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [x0, y1, z1]], INK, 2, { dash: [6, 5], a: .8, layer: iso.L0 + 2 });
        for (const [x, y] of [[x0, y1], [x1, y1], [x1, y0]]) iso.line3([[x, y, z0], [x, y, z1]], INK, 2, { dash: [6, 5], a: .8, layer: iso.L0 + 2 });
      }
    },
    overlay(g, iso, t) {
      U.header(g, 80, 112, { title: ch.title, source: s.source, stamp: tag, maxW: 600 }, seg(t, t0 + .2, t0 + 1));
      const [bx, by] = iso.L(B[0] + FW, B[1], hB);
      U.pinAt(g, bx, by, { a: seg(t, t0 + .4, t0 + 1), up: 70, len: 40, dir: 1, lines: [String(ch.x[1] || '').toUpperCase()], num: fmt(ch.y[1], ch.unit), ts: 24, ns: 56, dot: 'hero' });
      const [ax, ay] = iso.L(A[0], A[1] + FW, hAt(t));
      U.pinAt(g, ax, ay, { a: seg(t, tWeeks + .7, tWeeks + 1.3), up: 40, len: 40, dir: -1, lines: [String(ch.x[0] || '').toUpperCase()], num: fmt(ch.y[0], ch.unit), ts: 24, ns: 56 });
      if (peak) { const [px, py] = iso.L(A[0] + FW / 2, A[1] + FW / 2, hA); U.pinAt(g, px, py, { a: seg(t, tTril, tTril + .6), up: 110, len: 40, dir: 1, lines: [peak.toUpperCase()], ts: 26, dot: 'hero' }); }
      if (H.has(i, /more than any company in history/i)) {
        const [px, py] = iso.L(A[0] + FW / 2, A[1] + FW / 2, hA);
        handText(g, 'more than any company in history', px + 52, py - 50, { size: 40, color: C.red, progress: seg(t, tAny, tHist + .6) });
      }
    },
  }, PAD);
};

// ================================================================== D: THE QUARTER (s004 + s005)
OPEN.ch01_s004 = (K, i, s) => {
  const s5 = K.S[i + 1]; if (s5?.id !== 'ch01_s005' || s5.type !== 'stat' || !s5.stat) return null;
  const vm = String(s5.stat.value).match(/^\$\s?(\d+(?:\.\d+)?)\s*B$/i); if (!vm) return null;
  const V = parseFloat(vm[1]); if (!(V > 5 && V < 400)) return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, accel, ev } = K, H = kit(K), j = i + 1;
  const w = 24, d = 16;
  const tProd = H.w(i, 'product', .22), tThree = H.w(i, 'three', .37), tBefore = H.w(i, 'before', .46), tRep = H.w(i, 'reported', .66), tBig = H.w(i, 'biggest', .76);
  const tOne = s5.start + .05, tBil = H.w(j, 'billion', .28), tRev = H.w(j, 'revenue', .39), tDem = H.w(j, 'demand', .66), tOut = H.w(j, 'outrunning', .79);
  const dm = String(s.text).match(/\b([a-z-]+)\s+days\s+before/i), nDays = dm ? H.wnum(dm[1]) : null;
  // cubes: one per $1B, 5 x 3 per layer; the fraction as a partial-height cube on top
  const NW = Math.floor(V), FR = +(V - NW).toFixed(2), COLS = 5, ROWS = 3, PITCH = 1.0, CS = .88, CH = .82;
  const CUBE = [13.2, 2.6], ARR = accel(NW + (FR > 0 ? 1 : 0), tOne, tBil + .35, .55);
  const cubePos = k => { const L = Math.floor(k / (COLS * ROWS)), r = Math.floor((k % (COLS * ROWS)) / COLS), c = k % COLS; return [CUBE[0] + c * PITCH, CUBE[1] + r * PITCH, L * CH]; };
  const topZ = Math.ceil((NW + (FR > 0 ? 1 : 0)) / (COLS * ROWS)) * CH;
  const WAF = [4.6, 5.2], CAL = [10.6, 3.0], REP = [10.0, 8.6];
  const SUP = [21.2, 12.6], QUE = Array.from({ length: 11 }, (_, k) => [19.4 - k * 1.45, 14.4 - (k > 6 ? 0 : 0)]);
  const QT = accel(QUE.length, tDem - .1, Math.min(s5.start + s5.dur - .3, tOut + 1.0), .7);
  ev(s.start + .1, 'block', { gain: .6 }); ev(tProd, 'pen', { d: .4, gain: .6 }); ev(tProd + .35, 'note', { m: 72, gain: .5 });
  ev(tThree - .2, 'paper', { gain: .5 }); ev(tThree, 'tick', { gain: .5 }); ev(tThree + .25, 'tick', { gain: .5 }); ev(tThree + .5, 'tick', { gain: .5 });
  ev(tRep, 'paper', { gain: .7 }); ev(tBig, 'pop', { gain: .6 });
  ARR.forEach((t, k) => { if (k % 12 === 0) ev(t, 'block', { gain: .4 + k * .004 }); }); ev(ARR[Math.floor(ARR.length / 2)], 'rattle', { gain: .6 }); ev(tBil + .4, 'pop', { gain: .9 });
  QT.forEach((t, k) => { if (k % 2 === 0) ev(t, 'block', { gain: .45 }); }); ev(tDem + .2, 'slide', { gain: .5 });
  K.use('wafer'); K.use('calendar'); K.use('crate');
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: WAF[0], y: WAF[1], z: 1.4, k: 74, sx: -40, sy: 40 },
    drift: 0,
    shots: [
      [tProd + .5, { x: WAF[0], y: WAF[1], z: 1.4, k: 72, sx: -40, sy: 40 }],
      [tThree + .3, { x: 7.6, y: 4.6, z: 1.8, k: 66, sx: -40, sy: 40 }],
      [tBig + .1, { x: 9.6, y: 7.0, z: 1.8, k: 62, sx: 0, sy: 40 }],
      [tOne + .5, { x: CUBE[0] + 2.5, y: CUBE[1] + 1.5, z: 2.6, k: 64, sx: -300, sy: 60 }],
      [tBil + .6, { x: CUBE[0] + 2.5, y: CUBE[1] + 1.5, z: 3.6, k: 52, sx: -330, sy: 60 }],
      [tDem + .4, { x: 16.4, y: 12.0, z: 1.2, k: 58, sx: 0, sy: 20 }],
      [s5.start + s5.dur - .3, { x: 16.0, y: 12.2, z: 1.2, k: 54, sx: 0, sy: 20 }],
    ],
    world(iso, t) {
      // the product: a wafer on a plinth, a check drawn over it
      P.put(iso, t, s.start + .05, WAF[0] - 3, WAF[1] - 3, 0, I => I.box(0, 0, 0, 6, 6, .5, T3(pale('stone', .45))), { mode: 'rise', d: .3 });
      P.put(iso, t, s.start + .3, WAF[0], WAF[1], .5, I => P.wafer(I, { r: 2.5, lit: Math.floor(99 * seg(t, s.start + .3, tProd)) }), { H: 4 });
      const ck = seg(t, tProd, tProd + .4);
      if (ck > 0) iso.line3(P.polyAt([[WAF[0] - 1.0, WAF[1] + 1.0, 2.2], [WAF[0] - .2, WAF[1] + 1.0, 1.4], [WAF[0] + 1.6, WAF[1] + 1.0, 3.4]], eo(ck)).pts, INK, 9, { layer: iso.L0 + 3 });
      // three days before: the calendar marks one cell per day
      P.put(iso, t, tThree - .3, CAL[0], CAL[1], 0, I => P.calendar(I, { lit: nDays ? Math.min(nDays, Math.floor(1 + (t - tThree) / .25)) * (t >= tThree ? 1 : 0) : 0 }), { mode: 'rise', d: .3 });
      // the report: a stack of pages
      P.put(iso, t, tRep - .1, REP[0], REP[1], 0, I => {
        I.box(-1.6, -.15, 0, 3.2, .3, 3.8, tri('#f8f1de', .1, .22), { decal: Q => {
          if (iso.cam.k < 10) return; const Y = .16, bp = seg(t, tRep + .1, tBig + .3);
          for (let r = 0; r < 3; r++) P.quad(Q, [[-1.3, Y, 3.3 - r * .22], [-1.3 + (r ? 1.6 : 2.4), Y, 3.3 - r * .22], [-1.3 + (r ? 1.6 : 2.4), Y, 3.38 - r * .22], [-1.3, Y, 3.38 - r * .22]], dark('stone', .35));
          for (let b = 0; b < 5; b++) { const hb = (.5 + b * .38) * K.clamp(bp * 5 - b); if (hb <= 0) continue; P.quad(Q, [[-1.25 + b * .52, Y, .35], [-.9 + b * .52, Y, .35], [-.9 + b * .52, Y, .35 + hb], [-1.25 + b * .52, Y, .35 + hb]], b === 4 ? HUE.hero : pale('cost', .2)); }
        } });
      }, { mode: 'rise', d: .35 });
      // revenue cubes ($1B each) with the fraction as a partial cube
      for (let k = 0; k < ARR.length; k++) {
        const st = P.landing(t, ARR[k], { H: 4, fall: .2, sq: .15, d: .18 }); if (!st) continue;
        const [x, y, z] = cubePos(k), part = k === NW ? FR : 1;
        iso.box(x, y, z + st.dz, CS, CS, CH * .92 * part * st.sz, T3('kept'));
      }
      // demand: a queue of crates along a route; supply: a short stack of chips
      P.put(iso, t, tDem - .3, SUP[0] - 1.8, SUP[1] - 1.8, 0, I => I.box(0, 0, 0, 3.6, 3.6, .5, T3(pale('stone', .45))), { mode: 'rise', d: .3 });
      for (let k = 0; k < 3; k++) P.put(iso, t, tDem - .2 + k * .12, SUP[0], SUP[1], .5 + k * .32, I => P.chip(I, { s: 2.2 }), { H: 3 });
      P.route(iso, [[QUE[QUE.length - 1][0] - 1, QUE[0][1], .05], [SUP[0] - 2.2, QUE[0][1], .05], [SUP[0] - 2.2, SUP[1] + .4, .05]], seg(t, tDem - .3, tDem + .2), { layer: iso.L0 + .5, off: -t * 18 });
      QUE.forEach(([x, y], k) => P.put(iso, t, QT[k], x, y, 0, I => P.crate(I, { s: 1.1, c: pale('cost', .25) }), { H: 4, fall: .2 }));
    },
    overlay(g, iso, t) {
      const endA = s.start + s.dur;
      const [wx, wy] = iso.L(WAF[0], WAF[1], 3.2);
      U.pinAt(g, wx, wy, { a: H.fade(t, tProd + .1, tProd + .7, tProd + 1.2, tProd + 1.5), up: 80, len: 40, dir: -1, lines: H.has(i, /nothing was wrong/i) ? ['NOTHING WRONG', 'WITH THE PRODUCT'] : ['THE PRODUCT'], ts: 26 });
      if (dm) { const [cx, cy] = iso.L(CAL[0], CAL[1], 3.4); U.pinAt(g, cx, cy, { a: H.fade(t, tBefore, tBefore + .6, endA - .2, endA + .2), up: 70, len: 40, dir: 1, lines: [`${dm[1].toUpperCase()} DAYS BEFORE`], ts: 26 }); }
      const [rx, ry] = iso.L(REP[0] + 1.6, REP[1], 3.2);
      U.pinAt(g, rx, ry, { a: H.fade(t, tBig, tBig + .6, s5.start + .3, s5.start + .6), up: 60, len: 40, dir: 1, lines: H.has(i, /biggest quarter/i) ? ['BIGGEST QUARTER', 'IN ITS HISTORY'] : ['QUARTERLY REPORT'], ts: 26, dot: 'hero' });
      // the revenue number, label and source; key card
      const na = H.fade(t, tBil + .3, tBil + .8, tDem - .3, tDem);
      if (na > 0) {
        const [qx, qy] = iso.L(CUBE[0], CUBE[1] + ROWS * PITCH, topZ * .6), nx = Math.max(110, Math.min(qx - 760, 600)), ny = Math.max(380, Math.min(650, qy + 40));
        U.leader(g, qx, qy, nx + 600, ny - 40, seg(t, tBil + .25, tBil + .55));
        U.bigNum(g, nx, ny, s5.stat.value, na, { size: 120 });
        g.save(); g.globalAlpha *= na; U.text(g, String(s5.stat.label || '').toUpperCase(), nx + 6, ny + 48, { size: 26, weight: 600, track: 1, id: 'lab:rev' }); g.restore();
        U.srcChip(g, nx + 4, ny + 70, s5.source, seg(t, tBil + .5, tBil + 1));
      }
      const ka = H.fade(t, tOne + .3, tOne + .8, tDem - .3, tDem);
      if (ka > 0) { U.card(g, 80, 112, 330, 64, ka); U.keyRow(g, 104, 146, HUE.kept, '1 cube = $1B', ka); }
      const [sx, sy] = iso.L(SUP[0], SUP[1], 1.6);
      U.pinAt(g, sx, sy, { a: seg(t, tDem + .1, tDem + .6), up: 120, len: 40, dir: 1, lines: ['SUPPLY'], ts: 26, dot: 'compute' });
      const qk = Math.min(QUE.length - 1, 4), [dx, dy] = iso.L(QUE[qk][0], QUE[qk][1], 1.2);
      U.pinAt(g, dx, dy, { a: seg(t, tDem + .3, tDem + .9), up: 170, len: 40, dir: 1, lines: ['DEMAND'], ts: 26, note: H.has(j, /outrunning supply/i) && t > tOut ? 'still outrunning supply' : null, noteSize: 26 });
    },
  }, PAD);
};

// ================================================================== E: ONE MAN (s006 + s007 + s008)
OPEN.ch01_s006 = (K, i, s) => {
  const s7 = K.S[i + 1]; if (s7?.id !== 'ch01_s007') return null;
  const s8 = K.S[i + 2]?.id === 'ch01_s008' ? K.S[i + 2] : null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, accel, ev } = K, H = kit(K), j = i + 1, q = i + 2;
  const w = 24, d = 18, SZ = .9;
  const tMiss = H.w(i, 'missing', .03), tMan = H.w(i, 'man', .12), tNine = H.w(i, 'nine', .27), tJen = H.w(i, 'jensen', .45), tCo = H.w(i, 'co-founder', .63);
  const tRun = H.w(i, 'run', .71), tYrs = K.wtry(i, 'thirty-three') ?? H.w(i, 'years', .84);
  const tRes = H.w(j, 'resigned', .02), tCEO = H.w(j, 'ceo', .15), tPres = H.w(j, 'president', .38), tBoard = H.w(j, 'board', .45), tEff = H.w(j, 'effective', .6);
  const tMon = s8 ? H.w(q, 'monday', .1) : 1e9, tBrd = s8 ? Math.min(H.w(q, 'board', .5), s8.start + s8.dur - 2.2) : 1e9, tRev = s8 ? Math.min(H.w(q, 'reversed', .56), s8.start + s8.dur - 1.9) : 1e9;
  const tBack = s8 ? Math.min(H.w(q, 'brought', .82), tRev + .8, s8.start + s8.dur - 1.1) : 1e9;
  const ym = String(s.text).match(/for\s+([a-z-]+)\s+years/i), YRS = ym ? H.wnum(ym[1]) : null;
  const nm = String(s.text).match(/\b([a-z-]+)\s+days\s+earlier/i), nineLab = nm ? `${nm[1].toUpperCase()} DAYS EARLIER` : null;
  const named = H.has(i, /jensen huang/i);
  // stage, light pool, lamp
  const ST = { x0: 2.6, y0: 2.8, x1: 13.4, y1: 10.4 }, C0 = [8.0, 6.2], LAMP = [14.6, 2.4, 7.0];
  const ROLES = [['CEO', tCEO, /\bceo\b/i], ['PRESIDENT', tPres, /president/i], ['BOARD', tBoard, /board member/i]].filter(r => r[2].test(String(s7.text)));
  const PL = ROLES.map((r, k) => [4.6 + k * 3.3, 9.6]);
  const OFF = [17.2, 6.6];
  const TBL = [17.6, 13.6];
  const YT = YRS ? accel(YRS, tRun - .1, tYrs + .5, .6) : [];
  // where the figure is
  const posAt = t => {
    if (t < tRes + .2) return { x: C0[0], y: C0[1], walk: false };
    if (t < tBack) { const u = eio(seg(t, tRes + .2, tRes + 2.4)); return { x: lerp(C0[0], OFF[0], u), y: lerp(C0[1], OFF[1], u), walk: u > 0 && u < 1 }; }
    const u = eio(seg(t, tBack, tBack + 1.0)); return { x: lerp(OFF[0], C0[0], u), y: lerp(OFF[1], C0[1], u), walk: u > 0 && u < 1 };
  };
  const zAt = x => (x < ST.x1 ? SZ : x < ST.x1 + .8 ? SZ * (1 - (x - ST.x1) / .8) : 0);
  ev(s.start + .1, 'block', { gain: .6 }); ev(tMiss, 'hum', { d: 1.8, gain: .45 }); ev(tMan, 'note', { m: 72, gain: .6 }); ev(tNine, 'tick', { gain: .5 });
  ev(tJen, 'thud', { gain: .8 }); ev(tJen + .1, 'note', { m: 76, gain: .7 }); YT.forEach((t, k) => { if (k % 4 === 0) ev(t, 'tile', { gain: .45 + k * .01 }); }); ev(tYrs, 'pop', { gain: .8 });
  ev(tRes, 'slide', { gain: .6 }); ROLES.forEach(r => ev(r[1] + .05, 'block', { gain: .8 })); ev(tEff, 'stamp', { gain: .8 });
  if (s8) { ev(tMon, 'paper', { gain: .5 }); ev(tBrd - .2, 'block', { gain: .6 }); ev(tRev, 'pen', { d: .7, gain: .6 }); ev(tBack + .1, 'slide', { gain: .5 }); ev(tBack + 1.0, 'note', { m: 79, gain: .7 }); }
  K.use('figure');
  const end = (s8 || s7).start + (s8 || s7).dur;
  return ringed({
    span: s8 ? 3 : 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: C0[0], y: C0[1], z: 2.0, k: 84, sx: 0, sy: 60 },
    drift: 0,
    shots: [
      [tJen - .2, { x: C0[0], y: C0[1], z: 2.0, k: 88, sx: 0, sy: 60 }],
      [tRun, { x: 8.2, y: 8.4, z: 1.6, k: 66, sx: 60, sy: 30 }],
      [tRes + .4, { x: 10.6, y: 8.0, z: 1.6, k: 56, sx: 0, sy: 30 }],
      [s8 ? s8.start + .4 : end - .3, { x: 12.6, y: 9.8, z: 1.4, k: 46, sx: 0, sy: 20 }],
      [end - .3, { x: 12.6, y: 9.6, z: 1.4, k: 48, sx: 0, sy: 20 }],
    ],
    world(iso, t) {
      // the stage
      P.put(iso, t, s.start + .05, 0, 0, 0, I => {
        I.box(ST.x0, ST.y0, 0, ST.x1 - ST.x0, ST.y1 - ST.y0, SZ, T3(pale('cost', .55)));
        I.box(ST.x1, ST.y0 + 2.4, 0, .8, 3.0, SZ * .5, T3(pale('cost', .5)));                      // step down on the +x side
      }, { mode: 'rise', d: .35 });
      // the lamp and its beam onto the light pool
      P.put(iso, t, s.start + .2, LAMP[0], LAMP[1], 0, I => { I.box(-.15, -.15, 0, .3, .3, LAMP[2], T3(dark('stone', .35))); I.box(-.5, -.5, LAMP[2], 1.0, 1.0, .6, T3('compute')); }, { mode: 'rise', d: .4 });
      const la = seg(t, s.start + .4, s.start + .8);
      if (la > 0) iso.add(-1e5, () => {
        const g = iso.g, [lx, ly] = iso.L(LAMP[0] - .3, LAMP[1] + .3, LAMP[2]), pool = [];
        for (let k = 0; k <= 36; k++) { const u = k / 36 * K.TAU; pool.push(iso.L(C0[0] + Math.cos(u) * 2.3, C0[1] + Math.sin(u) * 2.3, SZ + .02)); }
        g.save(); g.globalAlpha = la * .55; g.fillStyle = '#f9df8f'; g.beginPath(); pool.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fill();
        let lo = pool[0], hi = pool[0]; for (const p of pool) { const a = Math.atan2(p[1] - ly, p[0] - lx); if (a < Math.atan2(lo[1] - ly, lo[0] - lx)) lo = p; if (a > Math.atan2(hi[1] - ly, hi[0] - lx)) hi = p; }
        g.globalAlpha = la * .22; g.beginPath(); g.moveTo(lx, ly); g.lineTo(lo[0], lo[1]); g.lineTo(hi[0], hi[1]); g.closePath(); g.fill(); g.restore();
      }, iso.L0 + 4);
      // what was missing: a ghost figure in the light, then the man himself
      const ghostA = seg(t, tMiss, tMan + .2) * (1 - seg(t, tJen - .2, tJen));
      H.ghost(iso, C0[0], C0[1], SZ, ghostA * .55);
      H.ring(iso, C0[0], C0[1], SZ + .03, 1.0, seg(t, tMan, tMan + .4) * (1 - seg(t, tJen - .2, tJen)), { layer: iso.L0 + 4.5 });
      if (t >= tJen - .25) {
        const p = posAt(t), st = P.landing(t, tJen, { H: 3, fall: .25, sq: .2 }) || { dz: 0, sz: 1 };
        iso.keep = true; P.figure(iso, p.x, p.y, zAt(p.x) + st.dz, { h: 2.3, body: HUE.hero, face: p.x > C0[0] + .01 && t < tBack ? 1 : -1, walk: p.walk, t, arm: .2 }); iso.keep = false;
      }
      // one tile per year along the stage front edge
      if (YRS) { const L = ST.x1 - ST.x0 - .6, pw = L / YRS; for (let k = 0; k < YRS; k++) { const stt = P.landing(t, YT[k], { H: 2.5, fall: .18, sq: .2, d: .15 }); if (!stt) continue; iso.box(ST.x0 + .3 + k * pw, ST.y1 + .25, stt.dz, pw * .78, .7, .32 * stt.sz, T3(k === YRS - 1 ? HUE.hero : pale('hero', .45))); } }
      // role plates on the stage edge: each falls flat on its word
      ROLES.forEach(([lab, tw], k) => {
        const [x, y] = PL[k], up = s.start + s.dur - .5; if (t < up) return;
        const f = eio(seg(t, tw + .02, tw + .3)), sz = lerp(1, .18, f);
        P.put(iso, t, up, x, y, SZ, I => {
          I.push(0, 0, 0, 0, 1, sz); I.box(-1.45, -.2, 0, 2.9, .4, 1.1, T3('compute')); I.pop();
          if (f < .5) I.text3(lab, -1.25, .22, .38, { plane: 'xz', size: lab.length > 6 ? .34 : .5, weight: 700, face: '#f8f1de', tri: tri('#f8f1de'), bias: 3 });
        }, { mode: 'rise', d: .3 });
      });
      // the board: a table with faceless members; a dashed route back to the stage
      if (s8) {
        P.put(iso, t, tBrd - .3, TBL[0], TBL[1], 0, I => { I.box(-2.6, -1.2, .9, 5.2, 2.4, .2, T3(dark('stone', .05))); for (const [x, y] of [[-2.4, -1], [2.2, -1], [-2.4, .9], [2.2, .9]]) I.box(x, y, 0, .2, .2, .9, T3(dark('stone', .3))); }, { mode: 'rise', d: .35 });
        [[-1.6, -2.0], [.2, -2.0], [1.8, -2.0], [-1.0, 2.0], [1.0, 2.0]].forEach(([dx, dy], k) => { if (t > tBrd - .2 + k * .08) P.figure(iso, TBL[0] + dx, TBL[1] + dy, 0, { h: 2.0, body: pale('stone', .1), face: dy < 0 ? 1 : -1 }); });
        const ra = seg(t, tRev - .1, tRev + .6);
        if (ra > 0) P.route(iso, [[TBL[0] - 2.8, TBL[1] - .6, .05], [14.6, 12.2, .05], [14.6, 8.4, .05], [OFF[0] - .4, OFF[1] + 1.2, .05]], ra, { layer: iso.L0 + .5, off: -t * 18 });
      }
    },
    overlay(g, iso, t) {
      const [mx, my] = iso.L(C0[0], C0[1], SZ + 2.4);
      U.pinAt(g, mx, my, { a: H.fade(t, tMan, tMan + .5, tNine + .3, tNine + .6), up: 90, len: 40, dir: 1, lines: H.has(i, /one man/i) ? ['MISSING: ONE MAN'] : ['MISSING'], ts: 28 });
      if (nineLab) U.chipTag(g, nineLab, 1830, 170, { p: H.fade(t, tNine, tNine + .4, tJen + .8, tJen + 1.1) * 1, size: 28, fill: C.card, align: 'right' });
      if (named) {
        const p = posAt(t), [hx, hy] = iso.L(p.x, p.y, zAt(p.x) + 2.4);
        U.pinAt(g, hx, hy, { a: H.fade(t, tJen + .05, tJen + .6, tRes, tRes + .3), up: 100, len: 40, dir: -1, lines: H.has(i, /co-founder/i) && t > tCo ? ['JENSEN HUANG', 'CO-FOUNDER'] : ['JENSEN HUANG'], ts: 28, dot: 'hero' });
      }
      if (YRS) { const [yx, yy] = iso.L(ST.x1 - .4, ST.y1 + .6, .3); U.pinAt(g, yx, yy, { a: H.fade(t, tYrs + .1, tYrs + .6, tRes, tRes + .3), up: 50, len: 40, dir: 1, lines: ['RAN NVIDIA'], num: `${YRS} YEARS`, ts: 24, ns: 54, dot: 'hero' }); }
      if (t > tCEO - .2) ROLES.forEach(([lab, tw], k) => { const [x, y] = PL[k], [px, py] = iso.L(x, y + .2, SZ + .3); g.save(); g.globalAlpha *= seg(t, tw + .2, tw + .4) * (1 - seg(t, s7.start + s7.dur - .4, s7.start + s7.dur)); g.strokeStyle = C.red; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(px - 56, py - 20); g.lineTo(px + 56, py + 12); g.stroke(); g.restore(); });
      if (H.has(j, /effective immediately/i)) U.chipTag(g, 'RESIGNED · EFFECTIVE IMMEDIATELY', 960, 170, { p: H.fade(t, tEff + .1, tEff + .4, s7.start + s7.dur - .3, s7.start + s7.dur), size: 30, fill: C.red, color: C.cream, align: 'center' });
      if (s8) {
        const [tx, ty] = iso.L(TBL[0] + 2.4, TBL[1] - 1.0, 1.2);
        U.pinAt(g, tx, ty, { a: seg(t, tBrd, tBrd + .6), up: 60, len: 40, dir: 1, lines: H.has(q, /monday/i) ? ['MONDAY', 'THE BOARD REVERSES ITSELF'] : ['THE BOARD REVERSES ITSELF'], ts: 26 });
        const p = posAt(t), [hx, hy] = iso.L(p.x, p.y, zAt(p.x) + 2.4);
        U.pinAt(g, hx, hy, { a: seg(t, tBack + .8, tBack + 1.2), up: 90, len: 40, dir: -1, lines: ['BACK'], ts: 28, dot: 'hero' });
      }
    },
  }, PAD);
};

// ================================================================== F: THE GAIN (s009), iso scale reveal
OPEN.ch01_s009 = (K, i, s) => {
  if (s.type !== 'stat' || !s.stat) return null;
  const pm = String(s.stat.label || '').match(/\+\s?(\d+(?:\.\d+)?)\s*%/); if (!pm) return null;
  const pct = parseFloat(pm[1]); if (!(pct > 1 && pct < 200)) return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, back, ev } = K, H = kit(K);
  const t0 = s.start, t1 = s.start + s.dur;
  const tSess = H.w(i, 'session', .21), tAdd = H.w(i, 'added', .38), tNine = K.numWordTime ? (K.numWordTime(i, tAdd) ?? H.w(i, 'nine', .49)) : H.w(i, 'nine', .49), tBil = H.w(i, 'billion', .62), tVal = H.w(i, 'value', .85);
  const B0 = [3.0, 3.0], FW = 7, HB = 4.2, HG = HB * pct / 100;
  ev(t0 + .2, 'servo', { up: 1, d: .7, gain: .6 }); ev(tAdd - .1, 'pen', { d: .5, gain: .6 }); ev(tNine, 'thud', { gain: 1.1 }); ev(tBil + .1, 'pop', { gain: .9 }); ev(tVal, 'paper', { gain: .5 });
  const tag = K.illus(s) ? 'ILLUSTRATIVE' : K.attrib([s.source, s.stat.label].join(' '));
  return ringed({
    board: { w: 13, d: 13, hue: 'kept', name: '' },
    frame: { x: 6.5, y: 6.5, z: 3.0, k: 54, sx: -260, sy: 60 },
    drift: 0,
    shots: [
      [tAdd, { x: 6.5, y: 6.5, z: 3.2, k: 56, sx: -280, sy: 60 }],
      [tBil + .4, { x: 6.5, y: 6.5, z: 4.0, k: 60, sx: -330, sy: 50 }],
      [t1 - .2, { x: 6.5, y: 6.5, z: 4.0, k: 61, sx: -330, sy: 50 }],
    ],
    world(iso, t) {
      const rb = P.rising(t, t0 + .2, .6);
      if (rb) iso.box(B0[0], B0[1], 0, FW, FW, HB * rb.sz, T3(pale('hero', .5)));
      const oa = seg(t, tAdd - .1, tAdd + .4);
      if (oa > 0 && t < tNine + .1) {
        const z0 = HB, z1 = HB + HG, x0 = B0[0], y0 = B0[1], x1 = x0 + FW, y1 = y0 + FW;
        iso.line3(P.polyAt([[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [x0, y1, z1]], eo(oa)).pts, INK, 2.2, { dash: [6, 5], layer: iso.L0 + 2 });
        for (const [x, y] of [[x0, y1], [x1, y1], [x1, y0]]) iso.line3([[x, y, z0], [x, y, z0 + HG * eo(oa)]], INK, 2, { dash: [6, 5], layer: iso.L0 + 2 });
      }
      iso.keep = true;
      P.put(iso, t, tNine, B0[0], B0[1], HB, I => I.box(0, 0, 0, FW, FW, HG, T3('kept')), { H: 5, fall: .25, sq: .25 });
      iso.keep = false;
    },
    overlay(g, iso, t) {
      const [bx, by] = iso.L(B0[0], B0[1] + FW, HB * .5);
      U.pinAt(g, bx, by, { a: seg(t, t0 + .6, t0 + 1.2) * (1 - seg(t, tBil - .2, tBil)), up: 40, len: 50, dir: -1, lines: ['NVIDIA VALUE', 'AT THE LOW'], ts: 24 });
      // dimension bracket on the gain: +x front edge
      const da = seg(t, tNine + .3, tNine + .7);
      if (da > 0) {
        const [p0x, p0y] = iso.L(B0[0] + FW, B0[1] + FW, HB), [p1x, p1y] = iso.L(B0[0] + FW, B0[1] + FW, HB + HG);
        g.save(); g.globalAlpha *= da; g.strokeStyle = INK; g.lineWidth = 3; g.beginPath(); g.moveTo(p0x + 18, p0y); g.lineTo(p0x + 34, p0y); g.lineTo(p1x + 34, p1y); g.lineTo(p1x + 18, p1y); g.stroke(); g.restore();
        g.save(); g.globalAlpha *= da; U.text(g, pm[0].replace(/\s/g, ''), p0x + 48, (p0y + p1y) / 2 + 12, { size: 34, weight: 700, id: 'lab:pct' }); g.restore();
      }
      const na = seg(t, tBil, tBil + .5);
      if (na > 0) {
        const nx = 120, ny = 470;
        U.bigNum(g, nx, ny, s.stat.value, na, { size: 130 });
        g.save(); g.globalAlpha *= na; U.text(g, 'ADDED IN ONE TRADING SESSION', nx + 6, ny + 50, { size: 28, weight: 600, track: 2, id: 'lab:added' }); U.text(g, String(s.stat.label).toUpperCase(), nx + 6, ny + 92, { size: 28, weight: 600, track: 2, id: 'lab:gainlab' }); g.restore();
        U.srcChip(g, nx + 4, ny + 118, s.source, seg(t, tBil + .3, tBil + .8));
        if (tag) U.stamp(g, nx + 4, ny + 200, tag, seg(t, tBil + .6, tBil + 1));
      }
      const [gx, gy] = iso.L(B0[0] + FW / 2, B0[1] + FW / 2, HB + HG);
      U.pinAt(g, gx, gy, { a: seg(t, tNine + .2, tNine + .8), up: 90, len: 40, dir: 1, lines: ['ONE DAY’S GAIN'], ts: 26, dot: 'kept' });
    },
  }, PAD);
};

// ================================================================== G: THE BALANCE (s010)
OPEN.ch01_s010 = (K, i, s) => {
  if (!H0(s)) return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, ev } = K, H = kit(K);
  const t0 = s.start, t1 = s.start + s.dur;
  const tThink = t0 + .1, tWall = H.w(i, 'wall', .23), tOne = H.w(i, 'one', .48), tHuman = H.w(i, 'human', .51), tTril = H.w(i, 'trillion', .71), tSingle = H.w(i, 'single', .85);
  const PIV = [10, 7, 5.6], ARM = 5.6, PAN = 2.8, UX = Math.SQRT1_2, UY = -Math.SQRT1_2;   // beam along the screen horizontal
  // beam angle: level while empty, tips to the figure, swings level when the block lands
  const ang = t => {
    if (t < tHuman) return 0;
    if (t < tTril) return -.22 * eo(seg(t, tHuman, tHuman + .5));
    const u = t - tTril; return -.22 * Math.cos(u * 7) * Math.exp(-u * 2.2);
  };
  ev(tThink, 'servo', { up: 1, d: .6, gain: .5 }); ev(tHuman + .05, 'block', { gain: .6 }); ev(tHuman + .3, 'servo', { d: .4, gain: .4 });
  ev(tTril, 'thud', { gain: 1.2 }); ev(tTril + .6, 'servo', { d: .6, gain: .4 }); ev(tTril + .5, 'stamp', { gain: .7 });
  const tag = 'ILLUSTRATIVE';
  return ringed({
    board: { w: 20, d: 14, hue: 'stone', name: '' },
    frame: { x: 10, y: 7, z: 4.0, k: 60, sx: 0, sy: 60 },
    drift: 0,
    shots: [[tHuman, { x: 10, y: 7, z: 4.0, k: 62, sx: 0, sy: 60 }], [tTril + .3, { x: 10, y: 7, z: 4.0, k: 56, sx: 0, sy: 60 }], [t1 - .2, { x: 10, y: 7, z: 4.0, k: 57, sx: 0, sy: 60 }]],
    world(iso, t) {
      const a = ang(t), ca = Math.cos(a), sa = Math.sin(a);
      const L = [PIV[0] - ARM * ca * UX, PIV[1] - ARM * ca * UY, PIV[2] + ARM * sa], R = [PIV[0] + ARM * ca * UX, PIV[1] + ARM * ca * UY, PIV[2] - ARM * sa];
      const up = P.rising(t, tThink, .5); if (!up) return;
      iso.box(PIV[0] - 1.6, PIV[1] - 1.6, 0, 3.2, 3.2, .5, T3(pale('stone', .3)));
      iso.box(PIV[0] - .3, PIV[1] - .3, .5, .6, .6, (PIV[2] - .5) * up.sz, T3(dark('stone', .3)));
      if (up.sz < .98) return;
      iso.line3([L, R], dark('stone', .45), .32, { world: true, cap: 'round' });
      iso.sphere(PIV[0], PIV[1] + .1, PIV[2], .4, T3(dark('stone', .4)));
      for (const [E, k] of [[L, 0], [R, 1]]) {
        const pz = E[2] - PAN;
        iso.line3([E, [E[0] - 1.1, E[1] - 1.1, pz]], INK, 1.6, { a: .7 }); iso.line3([E, [E[0] + 1.1, E[1] + 1.1, pz]], INK, 1.6, { a: .7 });
        iso.cyl(E[0], E[1], pz - .2, 1.6, .2, T3(pale('stone', .2)), { n: 22 });
        if (k === 0 && t >= tHuman - .25) { const st = P.landing(t, tHuman, { H: 2.5, fall: .25 }) || { dz: 0, sz: 1 }; iso.keep = true; P.figure(iso, E[0], E[1], pz + st.dz, { h: 1.6, body: HUE.hero, face: 1 }); iso.keep = false; }
        if (k === 1) { const st = P.landing(t, tTril, { H: 6, fall: .3, sq: .25 }); if (st) iso.box(E[0] - 1.4, E[1] - 1.4, pz + st.dz, 2.8, 2.8, 2.8 * st.sz, T3('kept')); }
      }
    },
    overlay(g, iso, t) {
      const a = ang(t), ca = Math.cos(a), sa = Math.sin(a);
      const L = [PIV[0] - ARM * ca * UX, PIV[1] - ARM * ca * UY, PIV[2] + ARM * sa - PAN + 1.6], R = [PIV[0] + ARM * ca * UX, PIV[1] + ARM * ca * UY, PIV[2] - ARM * sa - PAN + 2.8];
      U.header(g, 80, 112, { title: s.prompt || '', maxW: 560 }, seg(t, t0 + .2, t0 + 1));
      U.stamp(g, 110, 860, tag, seg(t, tTril + .5, tTril + .9), { size: 30 });
      const [lx, ly] = iso.L(...L);
      U.pinAt(g, lx, ly, { a: seg(t, tHuman + .1, tHuman + .7), up: 110, len: 40, dir: -1, lines: H.has(i, /one human being/i) ? ['ONE HUMAN BEING'] : ['ONE PERSON'], ts: 28, dot: 'hero' });
      const [rx, ry] = iso.L(...R);
      U.pinAt(g, rx, ry, { a: seg(t, tTril + .1, tTril + .7), up: 90, len: 40, dir: 1, lines: H.has(i, /close to a trillion/i) ? ['CLOSE TO A', 'TRILLION DOLLARS'] : ['THE VALUE'], ts: 28, dot: 'kept' });
      if (H.has(i, /wall street was saying/i)) U.chipTag(g, 'WALL STREET WAS SAYING…', 1840, 170, { p: H.fade(t, tWall, tWall + .4, tTril + .4, tTril + .8), size: 26, fill: C.card, align: 'right' });
    },
  }, PAD);
  function H0(sc) { return !!sc && (sc.type === 'text_card' || sc.type === 'stock'); }
};

// ================================================================== H: THE ROAD (s011 + s012)
OPEN.ch01_s011 = (K, i, s) => {
  const s12 = K.S[i + 1]; if (s12?.id !== 'ch01_s012') return null;
  const { P, U, HUE, T3, pale, dark, INK, tri, seg, eo, eio, back, lerp, accel, ev } = K, H = kit(K), j = i + 1;
  const w = 28, d = 15;
  const tHow = s.start + .1, tBoy = H.w(i, 'boy', .35), tToil = H.w(i, 'toilets', .44), tKy = H.w(i, 'kentucky', .54), tLater = H.w(i, 'later', .75), tDish = H.w(i, 'dishes', .84), tDen = H.w(i, "denny's", .93);
  const tEnd = s12.start + .05, tTied = H.w(j, 'tied', .14), tImp = H.w(j, 'important', .34), tCo = H.w(j, 'company', .42), tExit = H.w(j, 'exit', .55), tWipes = H.w(j, 'wipes', .61), tTril = H.w(j, 'trillion', .78);
  const SCH = [4.2, 9.6], DIN = [11.2, 10.4], TWR = [21.6, 4.0], TW = 5, TH = 9.5, CUT = 2.6;
  const ROAD = [[6.6, 12.2, .05], [9.2, 12.6, .05], [13.6, 12.6, .05], [16.2, 12.6, .05], [18.6, 9.0, .05], [18.6, 7.4, .05]];
  const kyName = H.has(i, /kentucky reform school/i), denName = H.has(i, /denny's/i);
  const boyAt = t => {
    if (t < tLater) return [5.8, 12.2];
    if (t < tEnd + .2) { const u = eio(seg(t, tLater, tLater + 1.2)); return P.polyAt(ROAD.slice(0, 3), u * .78).p; }
    const u = eio(seg(t, tEnd + .2, tTied - .05)); const p = P.polyAt(ROAD.slice(2), u).p;
    const ex = eio(seg(t, tExit, tExit + .8)); return [p[0] - 2.6 * ex, p[1] + 1.8 * ex];
  };
  const PLT = accel(7, tDish - .3, tDish + .4, .7);
  ev(tHow, 'note', { m: 67, gain: .5 }); ev(s.start + .3, 'block', { gain: .5 }); ev(tBoy, 'tick', { gain: .5 }); ev(tToil, 'clink', { gain: .5 }); ev(tKy, 'pop', { gain: .5 });
  ev(tLater, 'slide', { gain: .4 }); PLT.forEach((t, k) => { if (k % 2 === 0) ev(t, 'plink', { gain: .5 }); }); ev(tDen, 'pop', { gain: .5 });
  ev(tEnd, 'servo', { up: 1, d: 1, gain: .7 }); ev(tTied, 'pen', { d: .5, gain: .6 }); ev(tImp, 'pop', { gain: .6 }); ev(tExit, 'cut', { gain: .8 }); ev(tWipes + .1, 'servo', { up: 1, d: .8, gain: .7 }); ev(tTril, 'stamp', { gain: .7 });
  K.use('tower');
  const keepOn = t => seg(t, tWipes, tWipes + .4);
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: 5.6, y: 10.6, z: 1.4, k: 74, sx: 0, sy: 40 },
    drift: 0,
    shots: [
      [tKy, { x: 5.8, y: 10.8, z: 1.4, k: 76, sx: 0, sy: 40 }],
      [tLater + .2, { x: 9.4, y: 11.4, z: 1.4, k: 68, sx: 0, sy: 40 }],
      [s12.start + .6, { x: 15.0, y: 8.4, z: 3.6, k: 40, sx: 0, sy: 40 }],
      [tExit, { x: 18.6, y: 6.6, z: 4.4, k: 48, sx: -60, sy: 40 }],
      [s12.start + s12.dur - .3, { x: 18.6, y: 6.6, z: 4.6, k: 46, sx: -60, sy: 40 }],
    ],
    desat: t => keepOn(t) * .6,
    world(iso, t) {
      // reform school (generic low building) with a bucket and a mop
      P.put(iso, t, s.start + .3, SCH[0], SCH[1], 0, I => H.house(I, { w: 4.6, d: 3.4, h: 2.4, win: 4 }), { mode: 'rise', d: .4 });
      P.put(iso, t, tToil, 7.4, 11.0, 0, I => { I.cyl(0, 0, 0, .42, .7, T3('cost'), { n: 14 }); I.line3([[.2, .1, .5], [.9, .4, 2.2]], dark('stone', .5), 4); }, { H: 3 });
      // the diner with a plate stack
      P.put(iso, t, tLater - .3, DIN[0], DIN[1], 0, I => { H.house(I, { w: 4.4, d: 3.0, h: 1.8, win: 3, c: pale('cost', .55) }); I.box(-2.3, 1.5, 1.4, 4.6, .5, .25, T3(dark('cost', .1))); }, { mode: 'rise', d: .4 });
      for (let k = 0; k < PLT.length; k++) P.put(iso, t, PLT[k], DIN[0] + 2.0, DIN[1] + 2.6, k * .14, I => I.cyl(0, 0, 0, .55, .1, tri('#f8f1de', .1, .25), { n: 18 }), { H: 2.5, fall: .15 });
      // the road, drawn in two legs
      P.route(iso, ROAD.slice(0, 3), seg(t, tLater - .2, tLater + .5), { layer: iso.L0 + .5, off: -t * 14 });
      P.route(iso, ROAD.slice(2), seg(t, tEnd - .1, tEnd + .7), { layer: iso.L0 + .5, off: -t * 14 });
      // the company tower: outline from the question, solid from "end up"; its top lifts away after "exit"
      const ga = seg(t, tHow, tHow + .8);
      if (t < tEnd && ga > 0) { const x0 = TWR[0] - TW / 2, y0 = TWR[1] - TW / 2, x1 = x0 + TW, y1 = y0 + TW; iso.line3([[x0, y1, 0], [x1, y1, 0], [x1, y0, 0], [x1, y0, TH * ga], [x1, y1, TH * ga], [x0, y1, TH * ga], [x0, y1, 0]], INK, 2, { dash: [6, 5], a: .5 }); iso.line3([[x1, y1, 0], [x1, y1, TH * ga]], INK, 2, { dash: [6, 5], a: .5 }); }
      const rt = P.rising(t, tEnd, .9);
      if (rt) {
        iso.keep = true;
        const lift = eio(seg(t, tWipes, tWipes + 1.0)) * .999, hLow = TH - CUT, x0 = TWR[0] - TW / 2, y0 = TWR[1] - TW / 2;
        const band = (z0, h, c) => iso.box(x0, y0, z0, TW, TW, h, T3(c), { decal: I => { if (iso.cam.k < 10) return; for (let r = 1; r * 1.1 < h; r++) { const z = z0 + r * 1.1; P.quad(I, [[x0 + .3, y0 + TW + .01, z - .1], [x0 + TW - .3, y0 + TW + .01, z - .1], [x0 + TW - .3, y0 + TW + .01, z + .1], [x0 + .3, y0 + TW + .01, z + .1]], dark(c, .3)); P.quad(I, [[x0 + TW + .01, y0 + .3, z - .1], [x0 + TW + .01, y0 + TW - .3, z - .1], [x0 + TW + .01, y0 + TW - .3, z + .1], [x0 + TW + .01, y0 + .3, z + .1]], dark(c, .35)); } } });
        band(0, hLow * rt.sz, HUE.hero);
        if (rt.sz > .98) {
          if (lift < 1) band(hLow + lift * 2.6, CUT, HUE.hero);
          if (lift > 0) { const z0 = hLow, z1 = hLow + CUT, x1 = x0 + TW, y1 = y0 + TW, A = { dash: [6, 5], a: .85, layer: iso.L0 + 3 }; iso.line3([[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [x0, y1, z1]], INK, 2, A); for (const [x, y] of [[x0, y1], [x1, y1], [x1, y0]]) iso.line3([[x, y, z0], [x, y, z1]], INK, 2, A); }
        }
        iso.keep = false;
      }
      // the boy -> the man, and the tie line to the tower
      if (t >= tBoy - .2) {
        const [bx, by] = boyAt(t), grow = seg(t, tEnd + .2, tTied), st = P.landing(t, tBoy, { H: 2, fall: .2 }) || { dz: 0, sz: 1 };
        const walking = (t > tLater && t < tLater + 1.2) || (t > tEnd + .2 && t < tTied - .05) || (t > tExit && t < tExit + .8);
        iso.keep = true; P.figure(iso, bx, by, st.dz, { h: lerp(1.3, 2.1, grow), body: t > tEnd ? HUE.hero : pale('hero', .4), face: t > tExit ? -1 : 1, walk: walking, t }); iso.keep = false;
        const ta = seg(t, tTied, tTied + .4) * (1 - seg(t, tExit, tExit + .3));
        if (ta > 0) iso.line3(P.polyAt([[bx + .2, by - .2, 1.3], [TWR[0] - TW / 2 - .02, TWR[1] + 1.2, 1.6]], eo(ta)).pts, INK, 3, { layer: iso.L0 + 2 });
        const cutA = seg(t, tExit, tExit + .3);
        if (cutA > 0 && cutA < 1) { const m = [(bx + TWR[0] - TW / 2) / 2, (by + TWR[1] + 1.2) / 2]; iso.line3([[m[0] - .4, m[1] - .4, 1.0], [m[0] + .4, m[1] + .4, 1.9]], HUE.loss, 3, { a: 1 - cutA, layer: iso.L0 + 2 }); }
      }
    },
    overlay(g, iso, t) {
      const [sx, sy] = iso.L(SCH[0] - 1.2, SCH[1] + 1.7, 1.6);
      U.pinAt(g, sx, sy, { a: H.fade(t, tKy, tKy + .6, tLater + .1, tLater + .4), up: 36, len: 40, dir: -1, lines: kyName ? ['KENTUCKY', 'REFORM SCHOOL'] : ['SCHOOL'], ts: 26, note: H.has(i, /cleaned toilets/i) && t > tToil ? 'cleaned toilets' : null, noteSize: 24 });
      const [dx, dy] = iso.L(DIN[0], DIN[1], 2.1);
      U.pinAt(g, dx, dy, { a: H.fade(t, tDen, tDen + .5, s12.start + .2, s12.start + .5), up: 90, len: 40, dir: 1, lines: denName ? ["DENNY'S"] : ['DINER'], ts: 26, note: H.has(i, /washed dishes/i) ? 'washed dishes' : null, noteSize: 24 });
      const [tx, ty] = iso.L(TWR[0], TWR[1], TH + .2);
      U.pinAt(g, tx, ty, { a: H.fade(t, tImp, tImp + .6, tWipes - .2, tWipes + .1), up: 60, len: 40, dir: -1, lines: H.has(j, /most important company/i) ? ['NVIDIA', 'THE WORLD’S MOST IMPORTANT COMPANY'] : ['NVIDIA'], ts: 24, dot: 'hero' });
      const [cx, cy] = iso.L(TWR[0] - TW / 2, TWR[1] + TW / 2, TH - CUT + 4);
      U.pinAt(g, cx, cy, { a: seg(t, tWipes + .3, tWipes + .9), up: 40, len: 40, dir: -1, lines: H.has(j, /close to a trillion/i) ? ['CLOSE TO A', 'TRILLION DOLLARS?'] : ['WIPED OUT?'], ts: 26, dot: 'loss' });
      U.stamp(g, 110, 175, 'NOT TO SCALE', seg(t, tWipes + .6, tWipes + 1.0), { size: 28 });
    },
  }, PAD);
};

export default OPEN;

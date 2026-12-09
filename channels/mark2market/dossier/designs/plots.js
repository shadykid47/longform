// Data plots for scenes whose narration states plottable numbers. See DESIGN-API.md.
// HARD RULE: every plotted number is in the scene's narration, scripts/jensen-huang-nvidia.md or
// reports/nvidia-factcheck.md. No interpolated or estimated points. Every plot carries a source.
// Hand designs (origins/machine/crisis) take precedence over these in designs/index.js.

const PI = Math.PI, TAU = Math.PI * 2;
const quadPath = (a, c, b, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, u = 1 - t; return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]; });
const leaderPath = (a, b, bend = .22) => { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1]; return quadPath(a, [mx - dy * bend, my + dx * bend], b); };

// word time with a safe fallback (a missing word must not kill the design)
const T = (K, i, w, n = 0, d = .5) => { try { return K.wt(i, w, n); } catch (e) { return K.t0s(i) + d; } };

// ---------------------------------------------------------------- shared drawing
// exhibit sheet (same look as charts.js). Leaves the sheet transform applied: caller must g.restore() when it returns true.
function sheetOpen(K, g, t, o) {
  const { C, F, seg, eo, text, measure } = K;
  const { x, y, w, h, rot = -1, t0 } = o;
  if (t < t0) return false;
  const slide = (1 - eo(seg(t, t0, t0 + .5))) * 700, cx = x + w / 2, cy = y + h / 2;
  g.save(); g.translate(slide, 0); g.translate(cx, cy); g.rotate(rot * PI / 180); g.translate(-cx, -cy);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.globalAlpha = .9; g.fillRect(x + 12, y + 12, w, h); g.restore();
  g.fillStyle = C.card; g.fillRect(x, y, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(x, y, w, h);
  g.save(); g.globalAlpha = .9; g.fillStyle = C.yellow;
  for (const [tx, ty, r] of [[x + 70, y - 14, -4], [x + w - 150, y - 12, 5]]) { g.save(); g.translate(tx + 50, ty + 20); g.rotate(r * PI / 180); g.fillRect(-50, -20, 100, 40); g.strokeStyle = C.navy; g.lineWidth = 3; g.strokeRect(-50, -20, 100, 40); g.restore(); }
  g.restore();
  text(g, o.title.toUpperCase(), x + 44, y + 74, { size: 38, family: F.sans, fill: C.navy });
  if (o.unit) text(g, o.unit.toUpperCase(), x + 44, y + 118, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, ls: 2 });
  const tag = o.tag, tw = measure(tag, 26, F.mono, 800);
  g.fillStyle = C.navy; g.beginPath(); g.roundRect(x + w - 44 - tw - 36, y + 34, tw + 36, 46, 10); g.fill();
  text(g, tag, x + w - 62, y + 67, { size: 26, family: F.mono, weight: 800, fill: C.cream, align: 'right' });
  g.fillStyle = C.navy; g.fillRect(x + 44, y + 138, w - 88, 4);
  text(g, 'SOURCE: ' + String(o.source || '').toUpperCase(), x + 44, y + h - 34, { size: 24, family: F.mono, weight: 800, fill: C.graphite });
  return true;
}
const tagOf = (K, n) => `EXHIBIT ${K.meta.no ?? ''}.${n}`;

// halftone-filled rectangle (any sign of w/h)
function htRect(K, g, x, y, w, h, col, base, k = .8, step = 16) {
  if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } if (w < .5 || h < .5) return;
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  if (base) { g.fillStyle = base; g.fillRect(x, y, w, h); }
  K.halftone(g, { x0: x - 10, y0: y - 10, w: w + 20, h: h + 20, step, angle: 45, color: col, f: () => k, maxK: .6 });
  g.restore();
}
// outlined, filled bar
function bar(K, g, x, y, w, h, { fill, dots, k = .8, lw = 5 } = {}) {
  const { C } = K; if (Math.abs(w) < .5 || Math.abs(h) < .5) return;
  htRect(K, g, x, y, w, h, dots || C.cobalt, fill || C.card, k);
  g.strokeStyle = C.navy; g.lineWidth = lw; g.strokeRect(Math.min(x, x + w), Math.min(y, y + h), Math.abs(w), Math.abs(h));
}
// pictogram person (feet at yF)
function person(K, g, x, yF, sc, fill, { alpha = 1, stroke } = {}) {
  const { C } = K; if (alpha <= 0) return;
  g.save(); g.globalAlpha *= alpha; g.fillStyle = fill; g.strokeStyle = stroke || C.navy; g.lineWidth = Math.max(2, sc * 1.6);
  g.beginPath(); g.roundRect(x - 13 * sc, yF - 22 * sc, 26 * sc, 22 * sc, [10 * sc, 10 * sc, 3 * sc, 3 * sc]); g.fill(); g.stroke();
  g.beginPath(); g.arc(x, yF - 31 * sc, 8.5 * sc, 0, TAU); g.fill(); g.stroke(); g.restore();
}
// a coin split into a highlighted share (frac of 1) swept by p
function coin(K, g, cx, cy, r, frac, p, label) {
  const { C, F, text, halftone } = K;
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.beginPath(); g.arc(cx + 12, cy + 12, r, 0, TAU); g.fill(); g.restore();
  g.fillStyle = C.card; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fill();
  g.save(); g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.clip(); halftone(g, { x0: cx - r - 10, y0: cy - r - 10, w: 2 * r + 20, h: 2 * r + 20, step: 16, angle: 45, color: C.cobalt, f: () => .3, maxK: .6 }); g.restore();
  const a0 = -PI / 2, a1 = a0 + TAU * frac * Math.max(0, Math.min(1, p));
  if (p > 0) {
    g.save(); g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, r, a0, a1); g.closePath(); g.clip();
    g.fillStyle = C.yellow; g.fillRect(cx - r, cy - r, 2 * r, 2 * r);
    halftone(g, { x0: cx - r - 10, y0: cy - r - 10, w: 2 * r + 20, h: 2 * r + 20, step: 16, angle: 45, color: C.red, f: () => .55, maxK: .6 }); g.restore();
    g.strokeStyle = C.navy; g.lineWidth = 6; g.beginPath(); g.moveTo(cx, cy - r); g.lineTo(cx, cy); g.lineTo(cx + Math.cos(a1) * r, cy + Math.sin(a1) * r); g.stroke();
  }
  g.strokeStyle = C.navy; g.lineWidth = 8; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.stroke();
  g.lineWidth = 3; g.setLineDash([10, 10]); g.beginPath(); g.arc(cx, cy, r * .9, 0, TAU); g.stroke(); g.setLineDash([]);
  g.fillStyle = C.navy; g.beginPath(); g.arc(cx, cy, r * .33, 0, TAU); g.fill();
  if (label) text(g, label, cx, cy + r * .12, { size: r * .3, family: F.slab, fill: C.cream, align: 'center' });
  return [cx + Math.cos(a1) * r, cy + Math.sin(a1) * r];
}

// ---------------------------------------------------------------- generic chart with word-synced marks
// o.bars: [[startTime, dur], ...] absolute; o.k: shrink hbar lengths (room for labels); o.box; o.noteT: [t,...]
function std(K, i, s, chart, source, o = {}) {
  const { seg, eio, lerp, clamp, measureHand } = K;
  const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
  const spec = { title: '', ...chart }, nb = spec.y.length;
  const box = o.box || { x: 150, y: 195, w: 1620, h: 670, rot: -1 };
  const L = K.layoutChart(spec, box);
  if (L.hbar && o.k) L.marks.forEach(m => { m.rect[2] *= o.k; m.top = [L.px0 + m.rect[2], m.cy]; m.cx = L.px0 + m.rect[2] / 2; });
  const aA = t0 + .3, aB = t0 + .9;
  const bars = (o.bars || spec.y.map((_, k) => [aB + k * .8, .7])).map(([a, d]) => { const A = clamp(a, aB, t1 - .6); return [A, Math.min(t1 - .2, A + (d || .7))]; });
  const lastBar = Math.max(...bars.map(b => b[1]));
  const placed = [];
  const notes = (spec.annotations || []).filter(a => a[0] >= 0 && a[0] < nb).slice(0, 2).map(([mi, txt], k) => {
    const m = L.marks[mi], size = 50, sw = measureHand(txt, size, 700) + 70, sh = size + 56;
    const ax = m.top[0] > box.x + box.w * .55 ? -sw - (spec.kind === 'line' ? 60 : 230) : (spec.kind === 'line' ? 60 : 230), ay = spec.kind === 'line' ? 70 : -sh - 110;
    const sx = clamp(m.top[0] + ax, box.x + 40, box.x + box.w - sw - 40);
    let sy = clamp(m.top[1] + ay, box.y + 150, box.y + box.h - sh - 70);
    placed.forEach(([px, py, pw, ph]) => { if (sx < px + pw && sx + sw > px && sy < py + ph + 12 && sy + sh > py - 12) sy = py + ph + 24 > box.y + box.h - sh - 70 ? py - sh - 24 : py + ph + 24; });
    placed.push([sx, sy, sw, sh]);
    const tn = Math.min(t1 - 1.2, (o.noteT && o.noteT[k]) || lastBar + .2 + k * .9);
    return { text: txt, mark: mi, at: [sx - m.top[0], sy - m.top[1]], lead: k ? 'blue' : 'red', t0: tn, t1: tn + .7, size, ring: 34 };
  });
  K.ev(t0, 'paper', .8); K.ev(aA, 'pencil', .7, { dur: aB - aA }); bars.forEach(([a, b]) => { K.ev(a, 'pencil', .6, { dur: (b - a) * .6 }); K.ev(b - .05, 'pop', .6); });
  const lastT = Math.max(lastBar, ...notes.map(nt => nt.t1));
  const TT = { in: t0, axes: [aA, aB], bars, notes, tag: tagOf(K, n), source, pencilOut: Math.min(t1 - .5, lastT + .6) };
  return {
    dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.015, eio(seg(t, t0, t1))), r: 0 }),
    draw(g, t) { K.bgPaper(g, { edge: .45 }); const res = K.drawChart(g, spec, L, TT); K.drawChartPencil(g, res); }
  };
}

const camZ = (K, t0, t1, a = 1, b = 1.03) => t => ({ x: 0, y: 0, z: K.lerp(a, b, K.eio(K.seg(t, t0, t1))), r: 0 });

export default {
  // ============================================================ ch02 · 56¢ of every $1 (coin split)
  'ch02_s002': (K, i, s) => {
    const { C, F, seg, eio, back } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t56 = T(K, i, 'fifty-six', 0, 1.7), tPro = T(K, i, 'profit', 0, 2.6), tDol = T(K, i, 'dollar', 0, 3.5);
    const times = [t56, t56 + .12, t56 + .24];
    K.ev(t0 + .1, 'pop', .6); K.ev(t56, 'hit', 1); K.ev(t56, 'pencil', .6, { dur: .8 });
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.04),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [620, 560, 700, .55] });
        K.exhibitTag(g, n, 110, 205, t0);
        const pc = back(seg(t, t0 + .1, t0 + .5), 1.5);
        if (pc > 0) { g.save(); g.translate(620, 570); g.scale(pc, pc); coin(K, g, 0, 0, 280, .56, eio(seg(t, t56, t56 + .8)), '$1'); g.restore(); }
        K.chipTag(g, '56¢ KEPT', 850, 330, { p: seg(t, t56 + .6, t56 + .9), size: 32, fill: C.yellow, rot: 3 });
        K.chipTag(g, 'COSTS & TAX', 110, 330, { p: seg(t, t56 + .8, t56 + 1.1), size: 26, fill: C.card, rot: -3 });
        K.numeral(g, '56¢', 1360, 540, { size: 250, fill: C.yellow, dot: C.red, times, tilt: -.01, step: 15 });
        K.chipTag(g, 'PROFIT KEPT', 1360, 670, { p: seg(t, tPro, tPro + .3), size: 32, fill: C.card, align: 'center', rot: -1 });
        K.chipTag(g, 'FROM EVERY $1 OF REVENUE', 1360, 760, { p: seg(t, tDol, tDol + .3), size: 28, fill: C.card, align: 'center', rot: 1 });
        K.srcChip(g, s.source, 110, 905, { p: seg(t, tDol, tDol + .3) });
      }
    };
  },

  // ============================================================ ch02 · the twelve days (calendar strip Nov 11 .. Nov 23)
  'ch02_s003': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t12 = T(K, i, 'twelve', 0, 1.1), tDays = T(K, i, 'days', 0, 1.3), tNov = T(K, i, 'November', 0, 1.9), tFr = T(K, i, 'fragile', 0, 4);
    const CW = 110, GAP = 10, X0 = 960 - (13 * (CW + GAP) - GAP) / 2, Y0 = 430, CH = 140;
    K.ev(t12, 'pencil', .6, { dur: .9 }); for (let k = 0; k < 13; k += 2) K.ev(t12 + k * .06, 'tick', .4); K.ev(tNov + .5, 'stamp', .9);
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 500, 900, .5] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'NOVEMBER 2026', 420, 205, { p: seg(t, tNov, tNov + .3), size: 30, fill: C.card });
        for (let k = 0; k < 13; k++) {
          const d = 11 + k, p = back(seg(t, t12 + k * .06, t12 + k * .06 + .3), 1.6); if (p <= 0) continue;
          const x = X0 + k * (CW + GAP), end = k === 0 || k === 12;
          g.save(); g.translate(x + CW / 2, Y0 + CH / 2); g.scale(p, p); g.translate(-CW / 2, -CH / 2);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(6, 6, CW, CH); g.restore();
          g.fillStyle = k === 0 ? C.red : k === 12 ? C.green : C.card; g.fillRect(0, 0, CW, CH);
          g.fillStyle = C.navy; g.fillRect(0, 0, CW, 30); text(g, 'NOV', CW / 2, 23, { size: 20, family: F.mono, weight: 800, fill: C.cream, align: 'center' });
          g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(0, 0, CW, CH);
          text(g, String(d), CW / 2, 108, { size: 62, family: F.slab, fill: end ? C.cream : C.navy, align: 'center' });
          g.restore();
        }
        // bracket under the strip: 12 days
        const bp = seg(t, tDays, tDays + .6), by = Y0 + CH + 40, xa = X0 + CW / 2, xb = X0 + 12 * (CW + GAP) + CW / 2;
        if (bp > 0) {
          K.pencilStroke(g, [[xa, by - 18], [xa, by], [xb, by], [xb, by - 18]], { progress: eo(bp), width: 6, color: C.red, seed: 3 });
          K.handText(g, '12 days', 960, by + 80, { size: 80, color: C.red, progress: seg(t, tDays + .3, tDays + .8), align: 'center' });
        }
        K.chipTag(g, 'RESIGNED', xa, Y0 - 40, { p: seg(t, tNov + .5, tNov + .8), size: 24, fill: C.red, color: C.cream, align: 'center', rot: -4 });
        K.chipTag(g, 'REINSTATED', xb, Y0 - 40, { p: seg(t, tNov + .7, tNov + 1), size: 24, fill: C.green, color: C.cream, align: 'center', rot: 4 });
        K.srcChip(g, 'NVIDIA 8-K filings', 110, 905, { p: seg(t, tFr, tFr + .3) });
      }
    };
  },

  // ============================================================ ch03 · gifts to his schools ($2M vs $50M)
  'ch03_s008': (K, i, s) => std(K, i, s,
    { kind: 'hbar', title: "Huang's gifts to his schools", unit: '$M', x: ['Oneida school', 'Oregon St. 2022'], y: [2, 50], highlight: 0 },
    'public reports; Oregon State University',
    { bars: [[T(K, i, 'two', 0, 1.7), .8], [T(K, i, 'build', 0, 2.9), .8]], k: .9 }),

  // ============================================================ ch03 · 3 women in a class of ~250 (pictogram)
  'ch03_s014': (K, i, s) => {
    const { C, F, seg, eo, back, clamp, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tTwo = T(K, i, 'two', 0, .8), tStu = T(K, i, 'students', 0, 1.4), tOnly = T(K, i, 'only', 0, 3.5), tThree = T(K, i, 'three', 0, 3.8), tW = T(K, i, 'women', 0, 4);
    const COLS = 25, ROWS = 10, CWd = 52, CHt = 58, X0 = 960 - COLS * CWd / 2, Y0 = 290, HI = [61, 137, 214];
    K.ev(tTwo, 'paper', .6); for (let k = 0; k < 8; k++) K.ev(tTwo + k * .1, 'tick', .3); K.ev(tThree, 'hit', .9);
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.03),
      draw(g, t) {
        K.bgPaper(g, { edge: .5 });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'ONE CLASS · ~250 STUDENTS', 420, 205, { p: seg(t, tStu, tStu + .3), size: 30, fill: C.card });
        const dim = seg(t, tOnly, tOnly + .4), hp = back(seg(t, tThree, tThree + .35), 2);
        for (let k = 0; k < COLS * ROWS; k++) {
          const ta = tTwo + (k / 250) * .9, p = seg(t, ta, ta + .2); if (p <= 0) continue;
          const c = k % COLS, r = Math.floor(k / COLS), x = X0 + c * CWd + CWd / 2, yF = Y0 + r * CHt + 50, hi = HI.includes(k);
          if (hi && hp > 0) continue;
          person(K, g, x, yF, .95 * p, C.cobalt, { alpha: lerp(1, .3, dim) });
        }
        if (hp > 0) HI.forEach((k, q) => {
          const c = k % COLS, r = Math.floor(k / COLS), x = X0 + c * CWd + CWd / 2, yF = Y0 + r * CHt + 50;
          person(K, g, x, yF + 4, .95 * (1 + .35 * hp), C.yellow, { stroke: C.red });
          K.pencilStroke(g, K.ringPath(x, yF - 18, 34, q + 2), { progress: seg(t, tThree + .2 + q * .12, tThree + .6 + q * .12), width: 4.5, color: C.red, seed: q });
        });
        K.chipTag(g, 'ONLY 3 WOMEN', 1810, 205, { p: seg(t, tW, tW + .3), size: 30, fill: C.red, color: C.cream, align: 'right', rot: 2 });
        K.srcChip(g, s.source || 'Huang interviews', 110, 915, { p: seg(t, tW + .2, tW + .5) });
      }
    };
  },

  // ============================================================ ch03 · $50M of a $200M gift (part of whole) — upgrades the 2-bar chart
  'ch03_s018': (K, i, s) => {
    const { C, F, seg, eo, eio, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t50 = T(K, i, 'fifty', 0, 1.8), t200 = T(K, i, 'two-hundred-million-dollar', 0, 5), tGift = T(K, i, 'gift', 0, 5.6), tSup = T(K, i, 'supercomputing', 0, 6.7);
    const BX = 300, BW = 1320, BY = 480, BH = 160, PX = BW / 200, W50 = 50 * PX;
    K.ev(t0, 'paper', .8); K.ev(t50, 'pencil', .7, { dur: .6 }); K.ev(t50 + .7, 'pop', .7); K.ev(t200, 'pencil', .7, { dur: .8 }); K.ev(t200 + .9, 'pop', .6);
    const box = { x: 150, y: 195, w: 1620, h: 670, rot: -1, t0, title: 'Oregon State supercomputing gift (2022)', unit: '$ MILLION', tag: tagOf(K, n), source: s.source || 'Oregon State University' };
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.015),
      draw(g, t) {
        K.bgPaper(g, { edge: .45 });
        if (!sheetOpen(K, g, t, box)) return;
        let tip = null;
        // the $50M segment
        const o1 = seg(t, t50, t50 + .6);
        if (o1 > 0) tip = K.pencilStroke(g, [[BX, BY + BH], [BX, BY], [BX + W50, BY], [BX + W50, BY + BH], [BX, BY + BH]], { progress: o1, width: 6, color: C.navy, seed: 5 });
        const f1 = back(seg(t, t50 + .55, t50 + .9), 1.4);
        if (f1 > 0) { htRect(K, g, BX, BY, W50, BH, C.red, C.yellow, .55 * Math.min(1, f1)); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(BX, BY, W50, BH); }
        K.chipTag(g, '$50M', BX + W50 / 2, BY + BH / 2, { p: seg(t, t50 + .6, t50 + .9), size: 52, family: F.slab, weight: 400, fill: C.card, align: 'center', rot: -2 });
        text(g, "HUANG'S GIFT", BX + W50 / 2, BY + BH + 50, { size: 26, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, t50 + .8, t50 + 1.1) });
        // the whole $200M
        const o2 = seg(t, t200, t200 + .8);
        if (o2 > 0) { const tp = K.pencilStroke(g, [[BX + W50, BY], [BX + BW, BY], [BX + BW, BY + BH], [BX + W50, BY + BH]], { progress: o2, width: 6, color: C.navy, seed: 6 }); if (o2 < 1) tip = tp; }
        const f2 = seg(t, t200 + .8, t200 + 1.1);
        if (f2 > 0) { htRect(K, g, BX + W50, BY, BW - W50, BH, C.cobalt, null, .35 * f2); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(BX, BY, BW, BH); }
        const bp = seg(t, tGift, tGift + .5), by = BY - 40;
        if (bp > 0) {
          K.pencilStroke(g, [[BX, by + 18], [BX, by], [BX + BW, by], [BX + BW, by + 18]], { progress: eo(bp), width: 5, color: C.cobalt, seed: 7 });
          K.handText(g, '$200M total gift', BX + BW / 2, by - 22, { size: 70, color: C.cobalt, progress: seg(t, tGift + .2, tGift + .8), align: 'center' });
        }
        text(g, 'SUPERCOMPUTING INSTITUTE · OREGON STATE', BX + W50 + (BW - W50) / 2, BY + BH + 50, { size: 26, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, tSup, tSup + .3) });
        g.restore();
        if (tip && t < tGift + .9) K.drawPencil(g, { tip, lead: 'blue', lift: .05, alpha: 1 - seg(t, tGift + .5, tGift + .9) });
      }
    };
  },

  // ============================================================ ch04 · team cut ~100 -> ~40 (pictogram) — upgrades the 2-bar chart
  'ch04_s016': (K, i, s) => {
    const { C, F, seg, eo, back, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tSix = T(K, i, 'six', 0, 2.3), tCut = T(K, i, 'cut', 0, 4.4), tHun = T(K, i, 'hundred', 0, 5.7), tF = T(K, i, 'forty', 0, 6.8);
    const X0 = 1080, Y0 = 250, CS = 62;
    K.ev(t0 + .3, 'paper', .6); K.ev(tSix, 'pencil', .6, { dur: .7 }); for (let k = 0; k < 6; k++) K.ev(tCut + k * (tF - tCut) / 6, 'tick', .5); K.ev(tF, 'hit', .9);
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1390, 560, 600, .5] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, "SEGA'S $5M", 420, 205, { p: seg(t, t0 + .2, t0 + .5), size: 30, fill: C.yellow });
        K.handText(g, '$5M ≈ 6 months', 140, 400, { size: 84, color: C.navy, progress: seg(t, tSix - .2, tSix + .7) });
        K.handText(g, 'team: ~100', 140, 560, { size: 84, color: C.cobalt, progress: seg(t, tCut, tHun + .2) });
        K.handText(g, 'cut to ~40', 140, 700, { size: 92, color: C.red, progress: seg(t, tF - .9, tF) });
        for (let k = 0; k < 100; k++) {
          const ta = t0 + .3 + k * .006, p = back(seg(t, ta, ta + .25), 1.6); if (p <= 0) continue;
          const c = k % 10, r = Math.floor(k / 10), x = X0 + c * CS + CS / 2, yF = Y0 + r * CS + 56;
          if (k < 40) { person(K, g, x, yF, 1.35 * p, C.cobalt); continue; }
          const tr = tCut + (k - 40) / 60 * (tF - tCut - .1), q = seg(t, tr, tr + .2);
          person(K, g, x, yF, 1.35 * p, q > 0 ? C.pale : C.cobalt, { alpha: lerp(1, .35, q) });
          if (q > 0) { g.save(); g.strokeStyle = C.red; g.lineWidth = 3.5; g.globalAlpha = .8; g.beginPath(); g.moveTo(x - 14, yF - 44); g.lineTo(x - 14 + 28 * q, yF - 44 + 40 * q); g.stroke(); g.restore(); }
        }
        K.srcChip(g, s.source || 'Huang interviews', 110, 900, { p: seg(t, tF - .3, tF) });
      }
    };
  },

  // ============================================================ ch04 · IPO $42M vs one quarter $115.8B, squares to scale by area — upgrades the log bar
  'ch04_s026': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tThree = T(K, i, 'three', 0, 3.4), t42 = T(K, i, 'forty-two', 0, 6.2), tTot = T(K, i, 'total', 0, 8);
    const BIG = 560, SMALL = BIG * Math.sqrt(0.042 / 115.8);   // equal area scale: $42M vs $115.8B
    const bx = 1060, bb = 860, sx = 720, sb = 770;
    const tBig = Math.min(t1 - 1.5, t42 + 1);
    K.ev(t0 + .2, 'pop', .6); K.ev(tThree, 'pencil', .6, { dur: 1.2 }); K.ev(t42, 'pop', .9); K.ev(tBig, 'whoosh', .7); K.ev(tBig + .6, 'hit', .8);
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1340, 580, 600, .5] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'IPO · JANUARY 1999', 420, 205, { p: seg(t, t0 + .2, t0 + .5), size: 30, fill: C.yellow });
        K.handText(g, '3.5M shares × $12', 140, 420, { size: 72, color: C.navy, progress: seg(t, tThree, tThree + 1.6) });
        K.handText(g, '= $42M raised', 140, 520, { size: 80, color: C.red, progress: seg(t, t42, t42 + .6) });
        // the tiny square (drawn to scale) + ring + leader
        const sp = seg(t, t42 + .1, t42 + .3);
        if (sp > 0) {
          g.fillStyle = C.yellow; g.fillRect(sx - SMALL / 2, sb - SMALL, SMALL, SMALL); g.strokeStyle = C.navy; g.lineWidth = 2; g.strokeRect(sx - SMALL / 2, sb - SMALL, SMALL, SMALL);
          K.pencilStroke(g, K.ringPath(sx, sb - SMALL / 2, 42, 3), { progress: seg(t, t42 + .2, t42 + .6), width: 4.5, color: C.red, seed: 2 });
          K.pencilStroke(g, leaderPath([520, 545], [sx - 30, sb - 40], .2), { progress: seg(t, t42 + .4, t42 + .8), width: 3.5, color: C.red, seed: 4 });
        }
        // the big square grows from its bottom-left corner
        const gp = eo(seg(t, tBig, tBig + .7));
        if (gp > 0) {
          const s2 = BIG * gp;
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(bx + 12, bb - s2 + 12, s2, s2); g.restore();
          bar(K, g, bx, bb, s2, -s2, { fill: C.card, dots: C.cobalt, k: .7, lw: 6 });
        }
        K.chipTag(g, '$115.8B', bx + BIG / 2, bb - BIG / 2 - 30, { p: seg(t, tBig + .6, tBig + .9), size: 64, family: F.slab, weight: 400, fill: C.yellow, align: 'center', rot: -2 });
        K.chipTag(g, 'ONE QUARTER OF REVENUE · Q3 FY2027', bx + BIG / 2, bb - BIG / 2 + 70, { p: seg(t, tBig + .8, tBig + 1.1), size: 24, fill: C.card, align: 'center', rot: 1 });
        text(g, 'SQUARES DRAWN TO SCALE BY AREA', bx + BIG, bb + 44, { size: 22, family: F.mono, weight: 800, fill: C.graphite, align: 'right', alpha: seg(t, tBig + 1, tBig + 1.3) });
        K.srcChip(g, s.source || 'prospectus; NVIDIA release', 110, 905, { p: seg(t, tBig + .8, tBig + 1.1) });
      }
    };
  },

  // ============================================================ ch05 · ≈$12B of R&D across 2006–2017 (timeline span)
  'ch05_s012': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tA = T(K, i, '2006', 0, .7), tB = T(K, i, '2017', 0, 1.5), t12 = T(K, i, 'twelve', 0, 4), tRD = T(K, i, 'research', 0, 5.3), tCU = T(K, i, 'CUDA', 0, 8.4);
    const XA = 250, XB = 1670, AY = 640, X = y => XA + (y - 2006) * (XB - XA) / 11;
    const PINS = [[2006, 'CUDA launches', 0], [2009, 'Stanford: GPU speedups', 1], [2012, 'AlexNet', 0], [2017, 'Tensor Cores', 1]];
    K.ev(tA, 'pencil', .7, { dur: tB - tA + .4 }); K.ev(t12, 'whoosh', .6); K.ev(t12 + .8, 'hit', .8); PINS.forEach((_, k) => K.ev(tCU + k * .35, 'pop', .5));
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.03),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 520, 900, .45] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'THE CUDA YEARS', 420, 205, { p: seg(t, t0 + .2, t0 + .5), size: 30, fill: C.card });
        const ap = seg(t, tA, tB + .3);
        if (ap > 0) K.pencilStroke(g, [[XA - 30, AY], [XB + 30, AY]], { progress: eo(ap), width: 6, color: C.navy, seed: 9 });
        for (let y = 2006; y <= 2017; y++) {
          const p = seg(t, tA + (y - 2006) * .08, tA + (y - 2006) * .08 + .25); if (p <= 0) continue;
          g.strokeStyle = C.navy; g.lineWidth = 4; g.beginPath(); g.moveTo(X(y), AY - 12); g.lineTo(X(y), AY + 12); g.stroke();
          text(g, String(y), X(y), AY + 50, { size: 24, family: F.mono, weight: 800, fill: (y === 2006 || y === 2017) ? C.red : C.navy, align: 'center', alpha: p });
        }
        // the spend band 2006 -> 2017
        const bp = eo(seg(t, t12, t12 + .8));
        if (bp > 0) { const w = (X(2017) - X(2006)) * bp; htRect(K, g, X(2006), AY - 80, w, 54, C.red, C.yellow, .5); g.strokeStyle = C.navy; g.lineWidth = 5; g.strokeRect(X(2006), AY - 80, w, 54); }
        K.handText(g, '≈ $12B in R&D', 960, AY - 130, { size: 110, color: C.red, progress: seg(t, t12 + .3, t12 + 1.1), align: 'center' });
        K.chipTag(g, 'CUMULATIVE, 2006–2017', 960, AY - 290, { p: seg(t, tRD, tRD + .3), size: 30, fill: C.card, align: 'center', rot: -1 });
        PINS.forEach(([y, lab, dn], k) => {
          const p = back(seg(t, tCU + k * .35, tCU + k * .35 + .3), 1.6); if (p <= 0) return;
          const y1 = AY + (dn ? 150 : 90);
          g.strokeStyle = C.cobalt; g.lineWidth = 3; g.beginPath(); g.moveTo(X(y), AY + 64); g.lineTo(X(y), AY + 64 + (y1 - AY - 64) * Math.min(1, p)); g.stroke();
          K.DOT(g, X(y), y1, 9 * p, C.yellow, C.navy, 3);
          K.handText(g, lab, X(y), y1 + 52, { size: 42, color: C.cobalt, progress: seg(t, tCU + k * .35 + .1, tCU + k * .35 + .6), align: 'center' });
        });
        K.srcChip(g, s.source || 'Yahoo Finance/AOL', 110, 915, { p: seg(t, t12 + .8, t12 + 1.1) });
      }
    };
  },

  // ============================================================ ch05 · ~11 million CUDA developers (1 figure = 1 million)
  'ch05_s027': (K, i, s) => {
    const { C, F, seg, eo, back } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tComp = T(K, i, 'computers', 0, 1.1), tLib = T(K, i, 'libraries', 0, 2.3), tToday = T(K, i, 'Today', 0, 5.1), t11 = T(K, i, 'eleven', 0, 6.9), tDev = T(K, i, 'developers', 0, 7.6);
    const times = [t11, t11 + .1, t11 + .2, t11 + .3];
    K.ev(tComp, 'pop', .6); K.ev(tLib, 'pop', .6); K.ev(t11, 'hit', .9); for (let k = 0; k < 11; k++) K.ev(t11 + k * .07, 'tick', .4);
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 480, 900, .5] });
        K.exhibitTag(g, n, 110, 205, t0);
        const out = eo(seg(t, tToday - .1, tToday + .3));
        if (out < 1) {
          g.save(); g.globalAlpha = 1 - out; g.translate(-out * 300, 0);
          K.chipTag(g, 'COMPLETE AI COMPUTERS', 960, 440, { p: seg(t, tComp, tComp + .3), size: 44, fill: C.card, align: 'center', rot: -2 });
          K.chipTag(g, 'LIBRARIES FOR EVERY AI WORKLOAD', 960, 580, { p: seg(t, tLib, tLib + .3), size: 44, fill: C.yellow, align: 'center', rot: 1.5 });
          g.restore();
        }
        K.chipTag(g, 'CUDA · 2026', 420, 205, { p: seg(t, tToday, tToday + .3), size: 30, fill: C.card });
        K.numeral(g, '~11M', 960, 480, { size: 230, fill: C.yellow, dot: C.red, times, tilt: -.01, step: 15 });
        K.chipTag(g, 'CUDA DEVELOPERS', 960, 600, { p: seg(t, tDev, tDev + .3), size: 32, fill: C.card, align: 'center', rot: -1 });
        for (let k = 0; k < 11; k++) {
          const p = back(seg(t, t11 + k * .07, t11 + k * .07 + .3), 1.7); if (p <= 0) continue;
          person(K, g, 310 + k * 130, 830, 3 * p, k % 2 ? C.cobalt : C.yellow);
        }
        K.text(g, 'EACH FIGURE = 1 MILLION DEVELOPERS', 960, 885, { size: 24, family: F.mono, weight: 800, fill: C.graphite, align: 'center', alpha: seg(t, tDev + .2, tDev + .5) });
        K.srcChip(g, s.source || 'NVIDIA', 110, 920, { p: seg(t, tDev, tDev + .3) });
      }
    };
  },

  // ============================================================ ch06 · a whole year vs one quarter
  'ch06_s009': (K, i, s) => std(K, i, s,
    { kind: 'hbar', title: 'Revenue: a whole year vs. one quarter', unit: '$B', x: ['Fiscal 2026', 'Q3 FY27'], y: [215.9, 115.8], highlight: 1 },
    s.source || 'NVIDIA release',
    { bars: [[T(K, i, 'two', 0, 6.4), 1.6], [K.t0s(i) + 1.0, .8]], k: .88 }),

  // ============================================================ ch06 · 17 quarters in a row (count pictogram)
  'ch06_s012': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t17 = T(K, i, 'seventeenth', 0, 1.8), tRow = T(K, i, 'row', 0, 2.7), tBeat = T(K, i, 'beat', 0, 3.4), tF = T(K, i, 'forecasts', 0, 4.8);
    const N = 17, CW = 80, GAP = 10, X0 = 960 - (N * (CW + GAP) - GAP) / 2, Y0 = 440, CH = 120;
    const ta = k => t0 + .4 + k * ((t17 - t0 - .4) / (N - 1));
    for (let k = 0; k < N; k++) K.ev(ta(k), 'tick', .35); K.ev(t17, 'stamp', 1); K.shake(t17, 6, .25);
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 500, 900, .5] });
        K.exhibitTag(g, n, 110, 205, t0);
        for (let k = 0; k < N; k++) {
          const p = back(seg(t, ta(k), ta(k) + .25), 1.6); if (p <= 0) continue;
          const x = X0 + k * (CW + GAP), last = k === N - 1;
          g.save(); g.translate(x + CW / 2, Y0 + CH / 2); g.scale(p, p); g.translate(-CW / 2, -CH / 2);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(6, 6, CW, CH); g.restore();
          g.fillStyle = last ? C.yellow : C.card; g.fillRect(0, 0, CW, CH); g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(0, 0, CW, CH);
          g.restore();
          K.pencilStroke(g, [[x + 18, Y0 + 62], [x + 34, Y0 + 84], [x + 64, Y0 + 34]], { progress: seg(t, ta(k) + .1, ta(k) + .3), width: 7, color: last ? C.red : C.green, seed: k });
          text(g, String(k + 1), x + CW / 2, Y0 + CH + 40, { size: 24, family: F.mono, weight: 800, fill: last ? C.red : C.navy, align: 'center', alpha: p });
        }
        K.numeral(g, '17', 960, 330, { size: 150, fill: C.yellow, dot: C.red, times: [t17, t17 + .1], step: 12 });
        K.chipTag(g, 'QUARTERS IN A ROW', 960, 700, { p: seg(t, tRow, tRow + .3), size: 36, fill: C.card, align: 'center', rot: -1 });
        K.chipTag(g, "BEATING WALL STREET'S REVENUE FORECAST", 960, 790, { p: seg(t, tBeat, tBeat + .3), size: 30, fill: C.yellow, align: 'center', rot: 1 });
        K.srcChip(g, s.source || 'Reuters', 110, 905, { p: seg(t, tF, tF + .3) });
      }
    };
  },

  // ============================================================ ch06 · revenue vs the cost of running the company
  'ch06_s015': (K, i, s) => std(K, i, s,
    { kind: 'hbar', title: 'Revenue vs. cost of running the company', unit: '$B', x: ['Revenue', 'Operating costs'], y: [115.8, 9.2], highlight: 1 },
    'NVIDIA release',
    { bars: [[K.t0s(i) + .9, .8], [T(K, i, 'nine', 0, 5.3), 1.1]], k: .88 }),

  // ============================================================ ch06 · waterfall: revenue -> net income — upgrades the 4-bar chart
  'ch06_s017': (K, i, s) => {
    const { C, F, seg, eo, back, text, measure } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tNet = T(K, i, 'sixty-five', 0, 3);
    const Z = 770, SC = 3.2, Y = v => Z - v * SC, PX0 = 260, SLOT = 284, BW = 180, cx = k => PX0 + SLOT * (k + .5);
    // [label, from, to, value label, time]; the tax & other step is what remains (no number printed)
    const STEPS = [
      ['REVENUE', 0, 115.8, '$115.8B', t0 + .5, C.navy],
      ['COST OF REVENUE', 115.8, 115.8 - 29.2, '−$29.2B', t0 + 1.1, C.red],
      ['OPERATING EXPENSES', 115.8 - 29.2, 115.8 - 29.2 - 9.2, '−$9.2B', t0 + 1.7, C.red],
      ['TAX & OTHER', 115.8 - 29.2 - 9.2, 65.3, 'tax & other', t0 + 2.3, C.graphite],
      ['NET INCOME', 0, 65.3, '$65.3B', tNet, C.red],
    ];
    K.ev(t0, 'paper', .8); STEPS.forEach(st => { K.ev(st[4], 'pencil', .5, { dur: .4 }); K.ev(st[4] + .45, 'pop', .6); }); K.ev(tNet + .5, 'hit', .8);
    const box = { x: 150, y: 185, w: 1620, h: 700, rot: -.8, t0, title: 'From revenue to net income, Q3 FY27', unit: '$ BILLION', tag: tagOf(K, n), source: s.source || 'NVIDIA release; our arithmetic' };
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.015),
      draw(g, t) {
        K.bgPaper(g, { edge: .45 });
        if (!sheetOpen(K, g, t, box)) return;
        const ap = seg(t, t0 + .2, t0 + .5);
        if (ap > 0) K.pencilStroke(g, [[PX0 - 20, Z], [PX0 - 20 + (SLOT * 5 + 40) * ap, Z]], { progress: 1, width: 5, color: C.navy, seed: 2 });
        STEPS.forEach(([lab, a, b, vl, ts, col], k) => {
          const p = eo(seg(t, ts, ts + .45)); if (p <= 0) return;
          const hi = k === 4, other = k === 3, x = cx(k) - BW / 2;
          const yA = Y(a), yB = Y(a + (b - a) * p);
          bar(K, g, x, yA, BW, yB - yA, { fill: hi ? C.yellow : other ? C.card : (k === 0 ? C.card : C.card), dots: hi ? C.red : other ? C.graphite : (k === 0 ? C.cobalt : C.red), k: other ? .25 : .7 });
          // connector to the next step
          if (k < 4 && p >= 1) { g.save(); g.strokeStyle = C.navy; g.lineWidth = 2.5; g.setLineDash([8, 8]); g.beginPath(); g.moveTo(x + BW, Y(b)); g.lineTo(cx(k + 1) - BW / 2, Y(b)); g.stroke(); g.restore(); }
          const lp = seg(t, ts + .35, ts + .8);
          const top = Math.min(Y(a), Y(b)), bot = Math.max(Y(a), Y(b));
          if (k === 0 || k === 4) K.handText(g, vl, cx(k), top - 22, { size: 62, color: hi ? C.red : C.graphite, progress: lp, align: 'center' });
          else K.handText(g, vl, cx(k), bot + (other ? 46 : 60), { size: other ? 40 : 58, color: col, progress: lp, align: 'center' });
          text(g, lab, cx(k), Z + 38, { size: 22, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, ts, ts + .3) });
        });
        g.restore();
      }
    };
  },

  // ============================================================ ch06 · returned to shareholders vs buyback room left
  'ch06_s021': (K, i, s) => std(K, i, s,
    { kind: 'bar', title: 'Cash returned vs. buyback room left', unit: '$B', x: ['Returned in Q3 FY27', 'Buyback authorization left'], y: [28.1, 227], highlight: 0 },
    s.source || 'NVIDIA release',
    { bars: [[T(K, i, 'twenty-eight', 0, 2.1), 1.0], [T(K, i, 'two', 0, 6.5), 1.4]] }),

  // ============================================================ ch06 · ownership 12.8% -> ~3.5% (waffle; covers s022 + s023, upgrades the 2-bar chart)
  'ch06_s022': (K, i, s) => {
    const { C, F, seg, eo, back, text, lerp } = K;
    const j = i + 1, S2 = K.S[j], t0 = K.t0s(i), tB = K.t0s(j), t1 = K.t1s(j), n = K.nextExhibit();
    const tIPO = T(K, i, 'IPO', 0, 4.5), t12 = T(K, i, 'twelve', 0, 6.1), tPc = T(K, i, 'percent', 0, 7);
    const tCut = T(K, j, 'cut', 0, 1.9), t35 = T(K, j, 'three', 0, 3), tHalf = T(K, j, 'half', 0, 4.2);
    const X0 = 1090, Y0 = 250, CS = 62, CI = 54, A = 12.8, B = 3.5;
    const cell = k => [X0 + (k % 10) * CS, Y0 + Math.floor(k / 10) * CS];
    K.ev(t0 + .3, 'paper', .7); K.ev(t12, 'pencil', .7, { dur: .9 }); K.ev(t12 + .9, 'pop', .7); K.ev(tCut, 'pencil', .6, { dur: t35 - tCut + .3 }); K.ev(t35 + .3, 'hit', .9);
    return {
      span: 2, dark: false, cam: camZ(K, t0, t1, 1, 1.03),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1400, 560, 600, .45] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, "HUANG'S SHARE OF NVIDIA", 420, 205, { p: seg(t, t0 + .3, t0 + .6), size: 30, fill: C.card });
        const fillA = A * eo(seg(t, t12, t12 + .9));                 // 0 -> 12.8 squares
        const gone = seg(t, tCut + .2, t35 + .3);                      // squares beyond 3.5 ghost out, one by one
        for (let k = 0; k < 100; k++) {
          const p = back(seg(t, t0 + .3 + k * .008, t0 + .55 + k * .008), 1.5); if (p <= 0) continue;
          const [x, y] = cell(k);
          g.save(); g.translate(x + CI / 2, y + CI / 2); g.scale(p, p); g.translate(-CI / 2, -CI / 2);
          g.fillStyle = C.card; g.fillRect(0, 0, CI, CI);
          const f = Math.max(0, Math.min(1, fillA - k));
          if (f > 0) {
            // which part of this square is past 3.5 and already ghosted
            const keep = Math.max(0, Math.min(1, B - k)), ghostOn = k + keep >= B && gone > 0 && (k - B + 1) / (A - B + 1) <= gone + .001;
            htRect(K, g, 0, 0, CI * (ghostOn ? Math.min(f, keep) : f), CI, C.red, C.yellow, .55);
            if (ghostOn && f > keep) { g.save(); g.globalAlpha = .9; g.strokeStyle = C.red; g.lineWidth = 3; g.setLineDash([6, 6]); g.strokeRect(CI * keep + 2, 2, CI * (f - keep) - 4, CI - 4); g.restore(); }
          }
          g.strokeStyle = C.navy; g.lineWidth = 3; g.strokeRect(0, 0, CI, CI);
          g.restore();
        }
        text(g, 'EACH SQUARE = 1% OF NVIDIA', X0 + 5 * CS - 4, Y0 + 10 * CS + 36, { size: 22, family: F.mono, weight: 800, fill: C.graphite, align: 'center', alpha: seg(t, t0 + 1, t0 + 1.4) });
        K.chipTag(g, 'BEFORE THE IPO', 140, 380, { p: seg(t, tIPO, tIPO + .3), size: 30, fill: C.card, rot: -2 });
        K.handText(g, '≈ 12.8%', 150, 500, { size: 120, color: C.navy, progress: seg(t, t12, tPc + .3) });
        K.chipTag(g, 'AFTER DILUTION & SHARE SALES', 140, 640, { p: seg(t, tCut, tCut + .3), size: 28, fill: C.card, rot: 1.5 });
        K.handText(g, '≈ 3.5%', 150, 770, { size: 120, color: C.red, progress: seg(t, t35, tHalf + .4) });
        K.srcChip(g, S2.source || 'Bloomberg; NVIDIA proxy', 110, 905, { p: seg(t, t35, t35 + .3) });
      }
    };
  },

  // ============================================================ ch06 · NVIDIA and OpenAI: the sums
  'ch06_s036': (K, i, s) => std(K, i, s,
    { kind: 'bar', title: 'NVIDIA and OpenAI: sums on the table', unit: '$B', x: ['Investment, Sep 2025 (up to)', 'Guarantee talks, 2026 (reported)'], y: [100, 250], highlight: 1 },
    'NVIDIA announcement; Wall Street Journal',
    { bars: [[K.t0s(i) + 1.0, .8], [T(K, i, 'two', 0, 5.1), 1.4]] }),

  // ============================================================ ch07 · record close vs Nov 20 close
  'ch07_s031': (K, i, s) => std(K, i, s,
    { kind: 'bar', title: 'NVDA close: October record vs. November 20', unit: '$', decimals: 2, x: ['Oct 6 record close', 'Nov 20 close'], y: [239.24, 125.53], highlight: 1, annotations: [[1, 'yearly low']] },
    'Euronews; market data',
    { bars: [[K.t0s(i) + 1.0, .8], [T(K, i, 'November', 0, 2.1), 2.6]], box: { x: 150, y: 225, w: 1620, h: 650, rot: -1 }, noteT: [T(K, i, 'fifty-three', 0, 5.7) - .6] }),

  // ============================================================ ch07 · three single-day moves in November (diverging bars)
  'ch07_s042': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const ZX = 760, SC = 25.4, ROWS = [['NOV 5', -9, '−9%+', true], ['NOV 20', -14, '−14%', false], ['NOV 23', 31.5, '+31.5%', false]];
    const ts = k => t0 + .5 + k * .7, RY = [480, 610, 740], BH = 84;
    ROWS.forEach((_, k) => { K.ev(ts(k), 'whoosh', .5); K.ev(ts(k) + .45, 'pop', .7); });
    const box = { x: 150, y: 225, w: 1620, h: 670, rot: -.8, t0, title: 'NVDA: three trading days, November 2026', unit: 'ONE-DAY CHANGE IN PERCENT', tag: tagOf(K, n), source: 'market data' };
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.015),
      draw(g, t) {
        K.bgPaper(g, { edge: .45 });
        if (!sheetOpen(K, g, t, box)) return;
        const zp = eo(seg(t, t0 + .2, t0 + .5));
        if (zp > 0) K.pencilStroke(g, [[ZX, RY[0] - 70], [ZX, RY[0] - 70 + (RY[2] - RY[0] + 140) * zp]], { progress: 1, width: 5, color: C.navy, seed: 3 });
        ROWS.forEach(([d, v, lab, more], k) => {
          const p = eo(seg(t, ts(k), ts(k) + .45)); if (p <= 0) return;
          const len = v * SC * p, y = RY[k] - BH / 2, up = v > 0;
          bar(K, g, ZX, y, len, BH, { fill: up ? C.card : C.card, dots: up ? C.green : C.red, k: .75 });
          if (more && p >= 1) { g.save(); g.strokeStyle = C.red; g.lineWidth = 4; g.setLineDash([8, 7]); g.beginPath(); g.moveTo(ZX + len, RY[k]); g.lineTo(ZX + len - 60, RY[k]); g.stroke(); g.restore(); }
          const lp = seg(t, ts(k) + .35, ts(k) + .8);
          K.handText(g, lab, up ? ZX + len + 24 : ZX + len - (more ? 80 : 24), RY[k] + 22, { size: 66, color: up ? C.green : C.red, progress: lp, align: up ? 'left' : 'right' });
          text(g, d, up ? ZX - 22 : ZX + 22, RY[k] + 11, { size: 30, family: F.mono, weight: 800, fill: C.navy, align: up ? 'right' : 'left', alpha: seg(t, ts(k), ts(k) + .2) });
        });
        g.restore();
      }
    };
  },

  // ============================================================ ch07 · Trefis: 3 of 10 CEO exits beat the S&P 500 (ten empty chairs) — upgrades the donut
  'ch07_s043': (K, i, s) => {
    const { C, F, seg, eo, back, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tTen = T(K, i, 'ten', 0, 1.8), tThree = T(K, i, 'three', 0, 4.8), tBeat = T(K, i, 'beat', 0, 5.8), tSP = T(K, i, 'S&P', 0, 6.6), tYr = T(K, i, 'year', 0, 7.8);
    const X = k => 330 + k * 140, BASE = 700;
    for (let k = 0; k < 10; k++) K.ev(tTen + k * .08, 'tick', .4); K.ev(tThree, 'hit', .9); K.ev(tBeat, 'pencil', .6, { dur: .5 }); K.ev(tSP, 'pencil', .6, { dur: .5 });
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 560, 900, .45] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'TREFIS · 10 HIGH-PROFILE CEO EXITS', 420, 205, { p: seg(t, t0 + .3, t0 + .6), size: 30, fill: C.card });
        const hp = seg(t, tThree, tThree + .35);
        for (let k = 0; k < 10; k++) {
          const p = back(seg(t, tTen + k * .08, tTen + k * .08 + .3), 1.6); if (p <= 0) continue;
          const win = k < 3;
          g.save(); g.translate(X(k), BASE); g.scale(p, p);
          K.chair(g, 0, 0, .3, { fill: win ? (hp > 0 ? C.yellow : C.cobalt) : (hp > 0 ? C.pale : C.cobalt), alpha: win ? 1 : lerp(1, .55, hp) });
          g.restore();
        }
        const bp = seg(t, tBeat, tBeat + .5), lp = seg(t, tSP, tSP + .5), by = BASE + 50;
        if (bp > 0) K.pencilStroke(g, [[X(0) - 55, by - 14], [X(0) - 55, by], [X(2) + 55, by], [X(2) + 55, by - 14]], { progress: eo(bp), width: 6, color: C.green, seed: 2 });
        if (lp > 0) K.pencilStroke(g, [[X(3) - 55, by - 14], [X(3) - 55, by], [X(9) + 55, by], [X(9) + 55, by - 14]], { progress: eo(lp), width: 6, color: C.red, seed: 3 });
        K.chipTag(g, '3 BEAT THE S&P 500', X(1), 430, { p: seg(t, tBeat, tBeat + .3), size: 28, fill: C.green, color: C.cream, align: 'center', rot: -2 });
        K.chipTag(g, '7 DID NOT', X(6), 430, { p: seg(t, tSP, tSP + .3), size: 28, fill: C.red, color: C.cream, align: 'center', rot: 2 });
        K.handText(g, 'one year after the exit', 960, by + 90, { size: 54, color: C.cobalt, progress: seg(t, tYr - .2, tYr + .6), align: 'center' });
        K.srcChip(g, s.source || 'Trefis', 110, 915, { p: seg(t, tSP, tSP + .3) });
      }
    };
  },

  // ============================================================ ch08 · gain added vs given back
  'ch08_s008': (K, i, s) => std(K, i, s,
    { kind: 'bar', title: 'Reinstatement gain vs. given back (approx.)', unit: '$B', x: ['Added Nov 23', 'Given back by Dec 7'], y: [950, 865], highlight: 1, annotations: [[1, '≈ 91% of the jump']] },
    'our arithmetic',
    { bars: [[K.t0s(i) + .9, .7], [T(K, i, 'eight', 0, .2) + 1.0, 1.0]], noteT: [T(K, i, 'gone', 0, 3.4)] }),

  // ============================================================ ch08 · $65.3B × 4 ≈ $261B a year (stacked blocks)
  'ch08_s010': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t65 = T(K, i, 'sixty-five', 0, 2.4), tQ = T(K, i, 'quarterly', 0, 4.5), tMul = T(K, i, 'multiply', 0, 5.6), tFour = T(K, i, 'four', 0, 6.3), t261 = T(K, i, 'two', 0, 7.4), tYear = T(K, i, 'year', 0, 9.3);
    const BH = 65.3 * 2, BW = 280, LX = 280, LY = 600, SX = 900, SB = 860;
    const tb = k => tMul + k * ((tFour + .3 - tMul) / 3);
    K.ev(t65, 'pop', .8); for (let k = 0; k < 4; k++) K.ev(tb(k) + .3, 'pop', .6); K.ev(t261, 'hit', 1); K.ev(t261, 'pencil', .6, { dur: .5 });
    return {
      dark: false, cam: camZ(K, t0, t1),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1100, 600, 800, .45] });
        K.exhibitTag(g, n, 110, 205, t0);
        K.chipTag(g, 'RUN-RATE MATHS', 420, 205, { p: seg(t, t0 + .3, t0 + .6), size: 30, fill: C.card });
        // one quarter
        const p1 = back(seg(t, t65, t65 + .35), 1.5);
        if (p1 > 0) {
          g.save(); g.translate(LX + BW / 2, LY + BH / 2); g.scale(p1, p1); g.translate(-BW / 2, -BH / 2);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(10, 10, BW, BH); g.restore();
          bar(K, g, 0, 0, BW, BH, { fill: C.yellow, dots: C.red, k: .5, lw: 6 }); g.restore();
          K.handText(g, '$65.3B', LX + BW / 2, LY + BH / 2 + 22, { size: 70, color: C.navy, progress: seg(t, t65 + .2, t65 + .8), align: 'center' });
        }
        text(g, "ONE QUARTER'S PROFIT", LX + BW / 2, LY + BH + 48, { size: 24, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, tQ, tQ + .3) });
        K.popText(g, '× 4', 640, LY + 100, { size: 120, t0: tMul, stagger: .06, shadow: C.cobalt, fill: C.red });
        // the stack of four
        for (let k = 0; k < 4; k++) {
          const p = eo(seg(t, tb(k), tb(k) + .35)); if (p <= 0) continue;
          const y = SB - (k + 1) * BH, yy = y - (1 - p) * 260;
          g.save(); g.globalAlpha = Math.min(1, p * 2);
          bar(K, g, SX, yy, BW, BH, { fill: C.yellow, dots: C.red, k: .5, lw: 6 });
          K.handText(g, '$65.3B', SX + BW / 2, yy + BH / 2 + 16, { size: 46, color: C.navy, align: 'center' });
          g.restore();
        }
        const bp = seg(t, t261 - .1, t261 + .4), bx = SX + BW + 40;
        if (bp > 0) K.pencilStroke(g, [[bx - 16, SB - 4 * BH], [bx, SB - 4 * BH], [bx, SB], [bx - 16, SB]], { progress: eo(bp), width: 6, color: C.red, seed: 4 });
        K.handText(g, '≈ $261B', bx + 40, SB - 2 * BH + 20, { size: 110, color: C.red, progress: seg(t, t261, T(K, i, 'sixty-one', 0, 8.2) + .5) });
        K.chipTag(g, 'A YEAR AT THE CURRENT PACE', bx + 40, SB - 2 * BH + 110, { p: seg(t, tYear - .2, tYear + .1), size: 26, fill: C.card, rot: -1 });
        K.srcChip(g, 'NVIDIA results; our arithmetic', 110, 905, { p: seg(t, t261, t261 + .3) });
      }
    };
  },

  // ============================================================ ch08 · stress test: 56¢ -> 40¢ margin (two coins; covers s013 + s014)
  'ch08_s013': (K, i, s) => {
    const { C, F, seg, eo, back, clamp } = K;
    const j = i + 1, t0 = K.t0s(i), tB = K.t0s(j), t1 = K.t1s(j), n = K.nextExhibit();
    const tST = T(K, i, 'stress-test', 0, .3), tSup = T(K, i, 'Suppose', 0, 3.3), tMar = T(K, i, 'margin', 0, 6.1), t56 = T(K, i, 'fifty-six', 0, 7.1), tTo = T(K, i, 'to', 0, 8.5), t40 = T(K, i, 'forty', 0, 9);
    const tEx = T(K, j, 'excellent', 0, .9), tKeep = T(K, j, 'Keep', 0, 3), tPace = T(K, j, 'pace', 0, 4.4);
    const swap = tMar - .4;
    K.ev(tST, 'hit', .8); K.ev(tSup, 'paper', .5); K.ev(swap, 'whoosh', .7); K.ev(t56, 'pencil', .6, { dur: .7 }); K.ev(tTo, 'pencil', .6, { dur: .6 }); K.ev(t40, 'hit', .9);
    return {
      span: 2, dark: false, cam: camZ(K, t0, t1, 1, 1.03),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 560, 900, .45] });
        K.exhibitTag(g, n, 110, 205, t0);
        const out = eo(seg(t, swap, swap + .35));
        if (out < 1) {
          g.save(); g.globalAlpha = 1 - out;
          K.popText(g, 'STRESS TEST', 960, 500, { size: 150, t0: tST, align: 'center', shadow: C.cobalt, stagger: .04 });
          K.chipTag(g, 'SUPPOSE AI SPENDING COOLS', 960, 640, { p: seg(t, tSup, tSup + .3), size: 38, fill: C.yellow, align: 'center', rot: -1.5 });
          g.restore();
        }
        if (t >= swap) {
          const p1 = back(seg(t, swap + .1, swap + .45), 1.5), p2 = back(seg(t, tTo - .3, tTo), 1.5);
          K.chipTag(g, 'TODAY', 600, 290, { p: p1, size: 34, fill: C.card, align: 'center', rot: -2 });
          if (p1 > 0) { g.save(); g.translate(600, 560); g.scale(p1, p1); coin(K, g, 0, 0, 230, .56, eo(seg(t, t56 - .2, t56 + .6)), '56¢'); g.restore(); }
          K.chipTag(g, 'STRESS TEST', 1320, 290, { p: p2, size: 34, fill: C.red, color: C.cream, align: 'center', rot: 2 });
          if (p2 > 0) { g.save(); g.translate(1320, 560); g.scale(p2, p2); coin(K, g, 0, 0, 230, .40, eo(seg(t, tTo, t40 + .3)), '40¢'); g.restore(); }
          const ap = seg(t, tTo - .2, tTo + .4);
          if (ap > 0) K.pencilStroke(g, quadPath([860, 470], [960, 400], [1060, 470]), { progress: eo(ap), width: 6, color: C.red, seed: 3 });
          K.text(g, 'NET PROFIT PER $1 OF REVENUE', 960, 860, { size: 26, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: seg(t, t56, t56 + .3) });
        }
        K.chipTag(g, 'STILL EXCELLENT FOR HARDWARE', 1320, 210, { p: seg(t, tEx, tEx + .3), size: 26, fill: C.yellow, align: 'center', rot: -1 });
        K.chipTag(g, 'REVENUE FLAT AT CURRENT PACE', 1810, 905, { p: seg(t, tKeep, tKeep + .3), size: 26, fill: C.card, align: 'right', rot: 1 });
        K.srcChip(g, 'NVIDIA release; illustrative', 110, 905, { p: seg(t, t40, t40 + .3) });
      }
    };
  },

  // ============================================================ ch08 · darker case: annual revenue flat vs down a third
  'ch08_s017': (K, i, s) => std(K, i, s,
    { kind: 'hbar', title: 'Annual revenue, illustrative scenarios', unit: '$B', x: ['Flat run-rate', 'Down a third'], y: [463.2, 308.8], highlight: 1 },
    'our arithmetic, illustrative',
    { bars: [[T(K, i, 'revenue', 0, 2) - .6, .9], [T(K, i, 'third', 0, 3.1), 1.0]], k: .86 }),

  // ============================================================ ch08 · Dec 3 -> Dec 4 -> Dec 7 closes
  'ch08_s042': (K, i, s) => std(K, i, s,
    { kind: 'line', title: 'NVDA closing price, December 2026', unit: '$', decimals: 2, x: ['Dec 3', 'Dec 4', 'Dec 7'], y: [150.57, 138.81, 129.1], highlight: 2, annotations: [[2, '≈ −14% in two sessions']] },
    s.source || 'market data',
    { bars: [[K.t0s(i) + .9, .4], [T(K, i, '4th', 0, .7) + .5, .6], [T(K, i, '7th', 0, 1.2) + .6, .6]], noteT: [T(K, i, 'fourteen', 0, 2.9)] }),

  // ============================================================ ch09 · market value path, time-proportional (lollipops, no lines between points) — upgrades the 2-bar chart
  'ch09_s017': (K, i, s) => {
    const { C, F, seg, eo, back, text } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const t58 = T(K, i, 'five', 0, 1.9), t31 = T(K, i, 'three', 0, 3.8);
    const X = m => 300 + m * 29.3, Z = 750, Y = v => Z - v * 62;           // m = months since May 2023
    // [month, $T, label, time] : May 2023, Jul 2025, Oct 2025, Oct 2026 peak, Dec 7 2026
    const P = [[0, 1, '$1T', t0 + .3], [26, 4, '$4T', t0 + .55], [29, 5, '$5T', t0 + .8], [41, 5.8, '≈ $5.8T peak', t58], [43, 3.1, '≈ $3.1T', t31]];
    const YT = [[0, "MAY '23"], [8, '2024'], [20, '2025'], [32, '2026'], [43, "DEC '26"]];
    K.ev(t0, 'paper', .8); P.forEach(p => K.ev(p[3], 'pop', .6)); K.ev(t31 + .1, 'whoosh', .7); K.ev(t31 + .5, 'hit', .9);
    const box = { x: 150, y: 185, w: 1620, h: 700, rot: -.8, t0, title: 'NVIDIA market value, May 2023 – Dec 2026', unit: '$ TRILLION', tag: tagOf(K, n), source: 'Fortune; Yahoo Finance; Zacks; Crypto Briefing; our arithmetic' };
    return {
      dark: false, cam: camZ(K, t0, t1, 1, 1.015),
      draw(g, t) {
        K.bgPaper(g, { edge: .45 });
        if (!sheetOpen(K, g, t, box)) return;
        const ap = eo(seg(t, t0 + .1, t0 + .4));
        if (ap > 0) K.pencilStroke(g, [[X(0) - 40, Z], [X(0) - 40 + (X(43) - X(0) + 80) * ap, Z]], { progress: 1, width: 5, color: C.navy, seed: 2 });
        YT.forEach(([m, lab]) => { g.strokeStyle = C.navy; g.lineWidth = 3; g.globalAlpha = ap; g.beginPath(); g.moveTo(X(m), Z - 8); g.lineTo(X(m), Z + 8); g.stroke(); g.globalAlpha = 1; text(g, lab, X(m), Z + 40, { size: 22, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: ap }); });
        P.forEach(([m, v, lab, ts], k) => {
          const p = eo(seg(t, ts, ts + .35)); if (p <= 0) return;
          const last = k === 4, peak = k === 3, yv = Z - (Z - Y(v)) * p;
          g.strokeStyle = last ? C.red : C.navy; g.lineWidth = 5; g.beginPath(); g.moveTo(X(m), Z); g.lineTo(X(m), yv); g.stroke();
          K.DOT(g, X(m), yv, 15, last ? C.red : peak ? C.yellow : C.paper, C.navy, 5);
          const lp = seg(t, ts + .2, ts + .6);
          if (last) K.handText(g, lab, X(m) + 26, Y(v) + 18, { size: 50, color: C.red, progress: lp, align: 'left' });
          else K.handText(g, lab, X(m), Y(v) - 30, { size: peak ? 54 : 50, color: peak ? C.navy : C.graphite, progress: lp, align: 'center' });
        });
        const rp = seg(t, t31 + .05, t31 + .5);
        if (rp > 0) K.pencilStroke(g, quadPath([X(41) + 18, Y(5.8) + 14], [X(43) + 70, Y(5.8) + 40], [X(43) + 6, Y(3.1) - 22]), { progress: eo(rp), width: 5, color: C.red, seed: 6 });
        g.restore();
      }
    };
  },
};

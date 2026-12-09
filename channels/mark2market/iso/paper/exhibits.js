// Flat paper exhibits for the Isometric Dossier hybrid: the Halftone Dossier's 2D motion grammar (final_dossier.mp4 /
// the nvidia Shorts), ported from dossier/film.js (R.stat, R.chart, R.donut, R.quote, R.text_card) and dossier/charts.js.
// Used for numbers, charts, dates, quotes and key claims. Each exhibit lies as a paper sheet on an iso board; film.js
// pushes the camera down onto it and the sheet lifts and flattens to fill the frame (affine card -> screen), plays its
// paper animation (pencil draws the chart on a taped card, bills peel off a stack, calendar pages tear off, halftone
// numerals pop, stamps slam with a shake, the ground tint flips red on bad news), then folds back onto its board.
// Consecutive exhibits change with a Dossier dot wipe instead (the camera stays "on the desk").
// Spec returned: { flat: true, dark, draw(g, t), shakes: [[t, amp, dur]], wipe? }.
// Rules: every number comes from the scene JSON; the source pill sits bottom-left; no cobalt (C.cobalt is navy here).
import { C, F, W, H, st, clamp, lerp, seg, eo, eio, ei, back, TAU, mulberry, hash, halftone, radial, edgeF, inkRR, inkLine, popText, text, numeral, stamp, measure, pencilStroke, ringPath, handText, measureHand, drawPencil, slip } from './engine.js';
import { DOT, bill } from './props.js';
import { layoutChart, drawChart, drawChartPencil, fmtValue } from './charts.js';

export function makeExhibits(K) {
  const { S, N, t0s, t1s, illus, attrib } = K;
  const ev = (t, type, gain = 1, extra = {}) => K.ev(t, type, { gain, ...extra });
  const NIGHT_DOT = '#33466f';

  // ------------------------------------------------------------ backgrounds (cached: they are static per key)
  const _bg = new Map();
  const cached = (key, fn) => { let c = _bg.get(key); if (!c) { c = document.createElement('canvas'); c.width = W; c.height = H; fn(c.getContext('2d')); _bg.set(key, c); } return c; };
  const bgPaper = (g, { edge = .45, edgeColor = C.navy, halo = null, haloColor = C.yellow } = {}) => {
    g.drawImage(cached(['p', edge, edgeColor, halo, haloColor].join('|'), q => {
      q.fillStyle = C.paper; q.fillRect(0, 0, W, H);
      if (edge > 0) halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: edgeColor, f: (x, y) => edgeF(900, 1.7, 1.3)(x, y) * edge * .7 });
      if (halo) halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: haloColor, f: (x, y) => radial(halo[0], halo[1], halo[2], 1.2)(x, y) * (halo[3] ?? 1) });
    }), 0, 0);
  };
  const bgNight = (g, { glow = [960, 540, 900], k = 1 } = {}) => {
    g.drawImage(cached(['n', glow, k].join('|'), q => {
      q.fillStyle = C.navy; q.fillRect(0, 0, W, H);
      halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: NIGHT_DOT, mul: false, f: (x, y) => radial(glow[0], glow[1], glow[2], 1.1)(x, y) * .7 * k + edgeF(1000, 1.7, .5)(x, y) * .5 });
    }), 0, 0);
  };
  K.paperBg = { bgPaper, bgNight };

  // ------------------------------------------------------------ chips (dossier/film.js)
  const chipTag = (g, str, x, y, { fill = C.yellow, color = C.navy, size = 30, rot = -3, p = 1, align = 'left', family = F.mono, weight = 800, shadow = C.navy } = {}) => {
    if (p <= 0) return null;
    const w = measure(str, size, family, weight) + str.length * 1 + 44, h = size * 1.75, x0 = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    g.save(); g.translate(x0 + w / 2, y); g.rotate(rot * Math.PI / 180); const s = back(p, 1.8); g.scale(s, s);
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.globalAlpha *= .85; g.beginPath(); g.roundRect(-w / 2 + 7, -h / 2 + 7, w, h, 12); g.fill(); g.restore();
    g.fillStyle = fill; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 12); g.fill(); g.strokeStyle = C.navy; g.lineWidth = 5; g.stroke();
    text(g, str, 0, size * .36, { size, family, weight, fill: color, align: 'center', ls: 1 }); g.restore();
    return [x0, y - h / 2, x0 + w, y + h / 2];
  };
  const srcChip = (g, str, x, y, { dark = false, p = 1, maxW = 1100 } = {}) => {
    if (p <= 0 || !str) return;
    let label = 'SOURCE: ' + String(str).toUpperCase(); const size = 24;
    while (measure(label, size, F.mono, 800) + label.length > maxW && label.length > 12) label = label.slice(0, -2).trimEnd() + '…';
    const w = measure(label, size, F.mono, 800) + label.length + 60, h = 44;
    g.save(); g.translate(x, y); const s = back(p, 1.7); g.scale(s, s); g.globalAlpha *= clamp(p * 3);
    g.fillStyle = dark ? C.card : C.navy; g.beginPath(); g.roundRect(0, -h / 2, w, h, 22); g.fill();
    DOT(g, 24, 0, 8, C.yellow, null); text(g, label, 42, size * .36, { size, family: F.mono, weight: 800, fill: dark ? C.navy : C.cream, ls: 1 }); g.restore();
  };
  const wrap = (str, size, family, maxW, weight = 400) => {
    const out = []; let line = '';
    for (const w of String(str).split(/\s+/)) { const tr = line ? line + ' ' + w : w; if (measure(tr, size, family, weight) > maxW && line) { out.push(line); line = w; } else line = tr; }
    if (line) out.push(line); return out;
  };
  const fit = (str, family, maxW, maxLines, big, small, weight = 400) => {
    for (let s = big; s >= small; s -= 4) { const L = wrap(str, s, family, maxW, weight); if (L.length <= maxLines) return { size: s, lines: L }; }
    return { size: small, lines: wrap(str, small, family, maxW, weight).slice(0, maxLines) };
  };
  const firstWordTime = (i, re, from = -1) => { const s = S[i]; for (const [w, t] of s.words_t || []) if (s.start + t > from && re.test(w)) return s.start + t; return null; };
  const NUMRE = /\d|hundred|thousand|million|billion|trillion|percent|dollars?|cents?|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety/i;
  const tagFor = s => (illus(s) ? 'ILLUSTRATIVE' : null) || attrib([s.source, s.text, s.prompt, s.stat && s.stat.label, s.chart && s.chart.title].join(' '));
  // a stamp that slams with a shake (registered on the spec)
  const slam = (spec, tS, label) => { ev(tS, 'stamp', 1.1); spec.shakes.push([tS, 10, .35]); return label; };

  const X = {};

  // ------------------------------------------------------------ stat: halftone numeral + a paper prop that acts
  // money -> a bill stack that drops in, then the top bill peels off carrying the label
  // time  -> a tear-off calendar: pages tear and fly away, the last page shows the number
  // %     -> a bar the pencil outlines and fills with halftone, value handwritten beside it
  // below zero / loss -> the ground tint flips to red dots, the numeral lands with a shake
  X.stat = (i, s, exLabel) => {
    const t0 = t0s(i), t1 = t1s(i), val = String(s.stat.value), lab = String(s.stat.label || '');
    const neg = /^[−-]/.test(val) || /\bloss\b|\blost\b|wiped/i.test(lab);
    const pm = val.match(/^~?<?\s*([\d.]+)\s*%$/), pct = pm ? parseFloat(pm[1]) : null;
    const timeM = val.match(/^~?(\d+)\s*(days?|weeks?|months?|years?|quarters?)\b/i);
    const money = /[$€£]/.test(val) && (K._moneyN = (K._moneyN || 0) + 1) % 2 === 1;   // every other money stat gets the bill stack
    const kind = neg ? 'neg' : timeM ? 'time' : (pct != null && pct <= 100) ? 'pct' : money ? 'money' : 'plain';
    const side = kind !== 'plain' && kind !== 'neg';
    const cx = side ? 600 : 960, maxW = side ? 900 : 1500;
    const size = Math.min(side ? 260 : 330, Math.floor(330 * maxW / Math.max(1, measure(val, 330, F.bagel))));
    const tNum = firstWordTime(i, NUMRE) ?? (t0 + .35);
    const ta = clamp(tNum, t0 + .55, Math.min(t1 - .8, t0 + Math.max(.9, (t1 - t0) * .45))), times = [...val].map((_, k) => ta + k * Math.min(.09, .9 / val.length));
    const spec = { flat: true, dark: false, shakes: [], tint: neg ? 'red' : null };
    times.forEach((tt, k) => { if (k % 2 === 0) ev(tt, 'tick', .6); }); ev(ta, 'hit', .9);
    if (neg) spec.shakes.push([ta + .05, 9, .3]);
    const labFit = fit(lab.toUpperCase(), F.mono, side ? 900 : 1500, 2, 34, 24, 800);
    const tag = tagFor(s), tStamp = tag ? slam(spec, Math.min(t1 - .4, ta + 1.1), tag) && Math.min(t1 - .4, ta + 1.1) : null;
    // prop timings
    const tp0 = Math.max(t0 + .5, ta - .5), tp1 = Math.min(t1 - .5, ta + 1.4);
    if (kind === 'money') { for (let k = 0; k < 6; k++) ev(tp0 + k * .09, 'paper', .35); ev(tp1, 'paper', .8); }
    if (kind === 'time') { for (let k = 0; k < 4; k++) ev(tp0 + k * .22, 'paper', .5); }
    if (kind === 'pct') { ev(tp0, 'pencil', .6, { d: .6 }); ev(tp0 + .6, 'pencil', .5, { d: .7 }); }
    spec.draw = (g, t) => {
      if (neg) bgPaper(g, { edge: .8, edgeColor: C.red, halo: [cx, 470, 900, .6], haloColor: C.red });
      else bgPaper(g, { edge: .45, halo: [cx, 470, 900, .55] });
      chipTag(g, exLabel, 110, 205, { p: seg(t, t0 + .3, t0 + .65), ...(neg ? { fill: C.red, color: C.cream } : {}) });
      numeral(g, val, cx, side ? 560 : 560, { size, fill: neg ? C.red : C.yellow, dot: neg ? C.navy : C.red, times, tilt: -.01, step: size > 250 ? 16 : 13 });
      labFit.lines.forEach((L, k) => chipTag(g, L, cx, 680 + k * (labFit.size * 1.9), { p: seg(t, ta + .3 + k * .12, ta + .6 + k * .12), size: labFit.size, fill: C.card, align: 'center', rot: k ? 1 : -1 }));
      if (kind === 'money') moneyProp(g, t, tp0, tp1);
      else if (kind === 'time') calendarProp(g, t, tp0, timeM);
      else if (kind === 'pct') pctProp(g, t, tp0, pct, val);
      if (tag) stamp(g, tag, side ? 860 : 1540, side ? 850 : 830, -8, tStamp, { size: side ? 50 : 60 });
      srcChip(g, s.source, 110, 885, { p: seg(t, ta + .6, ta + .9) });
    };
    return spec;
  };
  // bill stack (right half): bills drop in fast (accumulation), then the top one peels off to the right, rotating
  function moneyProp(g, t, a, b) {
    const x = 1440, y = 600, n = 6;
    for (let k = 0; k < n; k++) {
      const tk = a + k * .09, p = seg(t, tk, tk + .28); if (p <= 0) continue;
      const top = k === n - 1, peel = top ? seg(t, b, b + .6) : 0;
      const dx = top ? eo(peel) * 300 : 0, dy = (1 - eo(p)) * -260 + (top ? -eo(peel) * 60 : 0), rot = (hash(k * 3.1) - .5) * .12 + (top ? eo(peel) * .32 : 0);
      g.save(); g.translate(0, -k * 22); bill(g, x + dx + (hash(k) - .5) * 14, y + 90 + dy, 360, 170, rot); g.restore();
    }
  }
  // tear-off calendar: pages carry no numbers; each tears off and flies away rotating, the last page shows the value
  function calendarProp(g, t, a, m) {
    const x = 1300, y = 300, w = 340, h = 380, pages = 4, num = m[1], unit = m[2].toUpperCase();
    const pin = back(seg(t, a - .5, a - .1), 1.5); if (pin <= 0) return;
    g.save(); g.translate(x + w / 2, y + h / 2); g.scale(pin, pin); g.translate(-(x + w / 2), -(y + h / 2));
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.navy; g.globalAlpha = .8; g.fillRect(x + 10, y + 10, w, h); g.restore();
    // last page (value)
    const page = (pg, rot, dx, dy, label) => {
      g.save(); g.translate(x + w / 2 + dx, y + 60 + dy); g.rotate(rot); g.translate(-(x + w / 2), -(y + 60));
      g.fillStyle = C.card; g.fillRect(x, y + 60, w, h - 60); g.strokeStyle = C.navy; g.lineWidth = 5; g.strokeRect(x, y + 60, w, h - 60);
      if (label) { text(g, label, x + w / 2, y + 255, { size: Math.min(150, 150 * 240 / Math.max(1, measure(label, 150, F.bagel))), family: F.bagel, fill: C.navy, align: 'center' }); text(g, unit, x + w / 2, y + 325, { size: 30, family: F.mono, weight: 800, fill: C.red, align: 'center', ls: 2 }); }
      else for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) { g.fillStyle = C.pale; g.fillRect(x + 30 + c * 48, y + 110 + r * 52, 36, 36); }
      g.restore();
    };
    page(0, 0, 0, 0, num);
    for (let k = pages - 1; k >= 0; k--) {
      const tk = a + k * .22, f = seg(t, tk, tk + .55); if (f >= 1) continue;
      page(k + 1, f * (k % 2 ? -1.2 : 1.4), f * (k % 2 ? -380 : 420), -Math.sin(f * Math.PI) * 160 + f * f * 500, null);
    }
    g.fillStyle = C.red; g.fillRect(x, y, w, 70); g.strokeStyle = C.navy; g.lineWidth = 5; g.strokeRect(x, y, w, 70);
    for (const rx of [x + 60, x + w - 60]) { g.fillStyle = C.navy; g.beginPath(); g.arc(rx, y + 8, 12, 0, TAU); g.fill(); }
    g.restore();
  }
  // pencil-drawn bar: outline drawn by the pencil, then filled with navy halftone to p %, value handwritten
  function pctProp(g, t, a, p, val) {
    const x = 1220, y = 250, w = 170, h = 520, fill = clamp(p / 100);
    const o = [[x, y + h], [x, y], [x + w, y], [x + w, y + h], [x, y + h]], op = seg(t, a, a + .6), fp = eo(seg(t, a + .6, a + 1.3));
    pencilStroke(g, o, { progress: op, width: 6, seed: 7, color: C.navy });
    if (fp > 0) { const hh = h * fill * fp; g.save(); g.beginPath(); g.rect(x, y + h - hh, w, hh); g.clip(); g.fillStyle = C.yellow; g.fillRect(x, y + h - hh, w, hh); halftone(g, { x0: x - 10, y0: y - 10, w: w + 20, h: h + 20, step: 18, angle: 45, color: C.navy, f: (X, Y) => lerp(.45, .9, clamp((Y - y) / h)), maxK: .6 }); g.restore(); }
    const wp = seg(t, a + 1.0, a + 1.6), r = wp > 0 ? handText(g, val, x + w + 30, y + h - h * fill + 20, { size: 66, color: C.red, progress: wp }) : null;
    let tip = null, lift = .05;
    if (op > 0 && op < 1) { const k = op * 4, i = Math.min(3, Math.floor(k)); tip = [lerp(o[i][0], o[i + 1][0], k - i), lerp(o[i][1], o[i + 1][1], k - i)]; }
    else if (fp > 0 && fp < 1) tip = [x + w * .5 + Math.sin(t * 30) * w * .4, y + h - h * fill * fp];
    else if (r && wp < 1) tip = r.tip;
    else if (wp >= 1) { tip = r.tip; lift = seg(t, a + 1.6, a + 2.1); }
    if (tip && lift < 1) drawPencil(g, { tip, lead: 'red', lift, alpha: 1 - seg(t, a + 1.8, a + 2.2) });
  }

  // ------------------------------------------------------------ chart: the taped card the pencil draws (dossier R.chart)
  X.chart = (i, s, exLabel) => {
    const t0 = t0s(i), t1 = t1s(i);
    const spec = { ...s.chart, kind: s.chart.kind === 'step' ? 'line' : s.chart.kind, title: s.chart.title || '' };
    if (spec.kind === 'donut') return donut(i, s, spec, exLabel);
    const box = { x: 150, y: 195, w: 1620, h: 670, rot: -1 };
    const L = layoutChart(spec, box), nb = spec.y.length;
    const aA = t0 + .6, aB = t0 + 1.2, span = Math.max(.6, Math.min(nb * 1.1, (t1 - 1.6) - aB));
    const bars = spec.y.map((_, k) => { const a = aB + span * k / nb, b = a + Math.max(.35, span / nb * .8); return [a, b]; });
    const lastBar = bars[nb - 1][1];
    const placed = [], sy2 = { v: undefined };
    const notes = (spec.annotations || []).filter(a => a[0] >= 0 && a[0] < nb).slice(0, 2).map(([mi, txt], k) => {
      const m = L.marks[mi], size = 50, sw = measureHand(txt, size, 700) + 70, sh = size + 56;
      let ax = m.top[0] > box.x + box.w * .55 ? -sw - (spec.kind === 'line' ? 60 : 230) : (spec.kind === 'line' ? 60 : 230), ay = spec.kind === 'line' ? 70 : -sh - 110;
      const sx = clamp(m.top[0] + ax, box.x + 40, box.x + box.w - sw - 40), sy = clamp(m.top[1] + ay, box.y + 150, box.y + box.h - sh - 70);
      placed.forEach(([px, py, pw, ph]) => { if (sx < px + pw && sx + sw > px && sy < py + ph + 12 && sy + sh > py - 12) sy2.v = py + ph + 24 > box.y + box.h - sh - 70 ? py - sh - 24 : py + ph + 24; });
      const syF = sy2.v ?? sy; placed.push([sx, syF, sw, sh]); sy2.v = undefined;
      const tn = Math.min(t1 - 1.2, lastBar + .2 + k * .9);
      return { text: txt, mark: mi, at: [sx - m.top[0], syF - m.top[1]], lead: k ? 'blue' : 'red', t0: tn, t1: tn + .7, size, ring: 34 };
    });
    ev(t0 + .3, 'paper', .8); ev(aA, 'pencil', .7, { d: aB - aA }); bars.forEach(([a, b]) => { ev(a, 'pencil', .6, { d: (b - a) * .6 }); ev(b - .05, 'pop', .6); });
    const T = { in: t0 + .25, axes: [aA, aB], bars, notes, tag: exLabel, source: s.source || '', pencilOut: Math.min(t1 - .5, (notes.length ? notes[notes.length - 1].t1 + 1 : lastBar + .6)) };
    const out = { flat: true, dark: false, shakes: [] };
    const tag = tagFor(s), tS = tag ? Math.min(t1 - .5, lastBar + .3) : null; if (tag) slam(out, tS, tag);
    out.draw = (g, t) => {
      bgPaper(g, { edge: .45 }); const res = drawChart(g, spec, L, T); drawChartPencil(g, res);
      if (tag) stamp(g, tag, 1560, 835, -7, tS, { size: 50 });
    };
    return out;
  };
  function donut(i, s, spec, exLabel) {
    const t0 = t0s(i), t1 = t1s(i), tot = spec.y.reduce((a, b) => a + b, 0) || 1, nb = spec.y.length;
    const cx = 700, cy = 560, r0 = 140, r1 = 300, cols = [C.navy, C.green, '#5f6680', C.red, C.navy];
    const hi = spec.highlight ?? 0, span = Math.max(.8, Math.min(nb * 1.2, t1 - t0 - 2.2));
    const slices = []; let a0 = -Math.PI / 2;
    spec.y.forEach((v, k) => { const a1 = a0 + v / tot * TAU, ta = t0 + .9 + span * k / nb; slices.push({ a0, a1, v, k, ta, tb: ta + Math.max(.4, span / nb * .8) }); a0 = a1; });
    ev(t0 + .3, 'paper', .8); slices.forEach(sl => ev(sl.ta, 'pencil', .6, { d: .5 }));
    const box = { x: 150, y: 170, w: 1620, h: 700 }, out = { flat: true, dark: false, shakes: [] };
    const tag = tagFor(s), tS = tag ? Math.min(t1 - .5, slices[nb - 1].tb + .3) : null; if (tag) slam(out, tS, tag);
    out.draw = (g, t) => {
      bgPaper(g, { edge: .45 });
      const pin = seg(t, t0 + .25, t0 + .75), slide = (1 - eo(pin)) * 700;
      g.save(); g.translate(slide, 0); g.translate(960, 520); g.rotate(-.8 * Math.PI / 180); g.translate(-960, -520);
      const { x, y, w, h } = box;
      g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.navy; g.globalAlpha = .85; g.fillRect(x + 12, y + 12, w, h); g.restore();
      g.fillStyle = C.card; g.fillRect(x, y, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(x, y, w, h);
      g.save(); g.globalAlpha = .9; g.fillStyle = C.yellow; for (const [tx, ty, r] of [[x + 70, y - 14, -4], [x + w - 150, y - 12, 5]]) { g.save(); g.translate(tx + 50, ty + 20); g.rotate(r * Math.PI / 180); g.fillRect(-50, -20, 100, 40); g.strokeStyle = C.navy; g.lineWidth = 3; g.strokeRect(-50, -20, 100, 40); g.restore(); } g.restore();
      const tf = fit(spec.title.toUpperCase(), F.sans, w - 520, 1, 38, 26);
      text(g, tf.lines[0] || '', x + 44, y + 74, { size: tf.size, family: F.sans, fill: C.navy });
      g.fillStyle = C.navy; g.fillRect(x + 44, y + 100, w - 88, 4);
      g.fillStyle = C.navy; g.beginPath(); g.roundRect(x + w - 80 - measure(exLabel, 26, F.mono, 800), y + 34, measure(exLabel, 26, F.mono, 800) + 36, 46, 10); g.fill();
      text(g, exLabel, x + w - 62, y + 67, { size: 26, family: F.mono, weight: 800, fill: C.cream, align: 'right' });
      text(g, 'SOURCE: ' + String(s.source || '').toUpperCase().slice(0, 70), x + 44, y + h - 34, { size: 24, family: F.mono, weight: 800, fill: C.graphite });
      let tip = null;
      slices.forEach(sl => {
        const p = seg(t, sl.ta, sl.tb); if (p <= 0) return;
        const a1 = lerp(sl.a0, sl.a1, eio(p)), col = cols[sl.k % cols.length];
        g.save(); g.beginPath(); g.arc(cx, cy + 10, r1, sl.a0, a1); g.arc(cx, cy + 10, r0, a1, sl.a0, true); g.closePath(); g.clip();
        g.fillStyle = sl.k === hi ? C.yellow : C.card; g.fillRect(cx - r1, cy - r1, r1 * 2, r1 * 2 + 20);
        halftone(g, { x0: cx - r1 - 10, y0: cy - r1, w: r1 * 2 + 20, h: r1 * 2 + 30, step: 16, angle: 45, color: sl.k === hi ? C.navy : col, f: () => sl.k === hi ? .5 : .85, maxK: .62 });
        g.restore();
        g.strokeStyle = C.navy; g.lineWidth = 6; g.beginPath(); g.arc(cx, cy + 10, r1, sl.a0, a1); g.stroke(); g.beginPath(); g.arc(cx, cy + 10, r0, sl.a0, a1); g.stroke();
        g.beginPath(); g.moveTo(cx + Math.cos(sl.a0) * r0, cy + 10 + Math.sin(sl.a0) * r0); g.lineTo(cx + Math.cos(sl.a0) * r1, cy + 10 + Math.sin(sl.a0) * r1); g.stroke();
        if (p < 1) tip = [cx + Math.cos(a1) * r1, cy + 10 + Math.sin(a1) * r1];
        const ly = y + 230 + sl.k * 110, lp = seg(t, sl.tb - .1, sl.tb + .5);
        if (lp > 0) {
          g.fillStyle = sl.k === hi ? C.yellow : col; g.fillRect(1120, ly - 42, 46, 46); g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(1120, ly - 42, 46, 46);
          const lab = String(spec.x[sl.k] || '').toUpperCase(), labF = fit(lab, F.mono, 400, 2, 28, 22, 800);
          labF.lines.forEach((L2, q) => text(g, L2, 1190, ly - 18 + q * labF.size * 1.15 - (labF.lines.length - 1) * labF.size * .5, { size: labF.size, family: F.mono, weight: 800, fill: C.navy, alpha: clamp(lp * 2) }));
          handText(g, fmtValue(sl.v, spec.unit, spec.decimals), 1700, ly + 2, { size: 58, color: sl.k === hi ? C.red : C.graphite, progress: lp, align: 'right' });
        }
      });
      g.restore();
      if (tip) drawPencil(g, { tip: [tip[0] + slide, tip[1]], lead: 'blue', lift: .05 });
      if (tag) stamp(g, tag, 1560, 835, -7, tS, { size: 50 });
    };
    return out;
  }

  // ------------------------------------------------------------ quote: night ground, pinned slip, typed lines
  X.quote = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), q = s.quote || { text: s.prompt || '', who: '' };
    const qt = String(q.text).replace(/^["“]|["”]$/g, ''), f = fit('“' + qt + '”', F.sans, 1260, 4, 76, 40), who = String(q.who || '');
    const span = Math.max(.6, Math.min((t1 - t0) * .55, f.lines.length * .9));
    ev(t0 + .3, 'paper', .7); f.lines.forEach((_, k) => ev(t0 + .6 + span * k / f.lines.length, 'type', .5));
    const whoF = fit(who.toUpperCase(), F.mono, 1240, 2, 30, 22, 800);
    const out = { flat: true, dark: true, shakes: [] };
    const tag = attrib([who, s.source, s.text].join(' ')), tS = tag ? Math.min(t1 - .4, t0 + .9 + span) : null; if (tag) slam(out, tS, tag);
    out.draw = (g, t) => {
      bgNight(g, { glow: [700, 450, 1000], k: .8 });
      const bh = f.lines.length * f.size * 1.3 + 150 + whoF.lines.length * 50, by = 500 - bh / 2;
      slip(g, 230, by, 1460, bh, { rot: -1, pin: C.yellow, p: seg(t, t0 + .2, t0 + .55) });
      if (t > t0 + .35) text(g, '“', 270, by + 200, { size: 260, family: F.slab, fill: C.red, alpha: clamp(seg(t, t0 + .35, t0 + .6) * 2) });
      f.lines.forEach((L, k) => { const p = seg(t, t0 + .6 + span * k / f.lines.length, t0 + .6 + span * (k + 1) / f.lines.length); if (p > 0) text(g, L, 420, by + 110 + k * f.size * 1.3, { size: f.size, family: F.sans, fill: C.navy, alpha: clamp(p * 3) }); });
      whoF.lines.forEach((L, k) => text(g, (k ? '' : '— ') + L, 420, by + bh - 40 - (whoF.lines.length - 1 - k) * 44, { size: whoF.size, family: F.mono, weight: 800, fill: C.graphite, alpha: seg(t, t0 + .7 + span, t0 + 1.1 + span) }));
      if (s.source) srcChip(g, s.source, 110, 885, { p: seg(t, t0 + .8 + span, t0 + 1.2 + span), dark: true });
      if (tag) stamp(g, tag, 1450, by + bh - 10, -8, tS, { size: 60 });
    };
    return out;
  };

  // ------------------------------------------------------------ key claims: Alfa Slab headline + red pencil underline,
  // or a notice slip with a status stamp when the line itself carries an attribution (reported, alleged, illustrative...)
  X.headline = (i, s, span = 1) => {
    const t0 = t0s(i), t1 = t1s(i + span - 1), str = String(s.prompt || '').trim();
    const tag = (illus(s) && /illustrat|not a real|made.up/i.test(str)) ? 'ILLUSTRATIVE' : attrib(str);
    const out = { flat: true, dark: false, shakes: [], span };
    if (tag) {
      const f2 = fit(str, F.sans, 1240, 4, 84, 44), tS = t0 + Math.min(1.6, (t1 - t0) * .4);
      ev(t0 + .3, 'paper', .8); f2.lines.forEach((_, k) => ev(t0 + .5 + k * .25, 'type', .6)); slam(out, tS, tag);
      out.draw = (g, t) => {
        bgPaper(g, { edge: .7, edgeColor: C.red });
        const bh = f2.lines.length * f2.size * 1.25 + 170, by = 470 - bh / 2;
        slip(g, 260, by, 1400, bh, { rot: -1.2, pin: C.red, p: seg(t, t0 + .2, t0 + .55) });
        chipTag(g, 'ON THE RECORD', 300, by - 10, { p: seg(t, t0 + .35, t0 + .65), size: 28, fill: C.red, color: C.cream, rot: -3 });
        f2.lines.forEach((L, k) => { const p = seg(t, t0 + .5 + k * .25, t0 + .75 + k * .25); if (p > 0) text(g, L, 330, by + 120 + k * f2.size * 1.25, { size: f2.size, family: F.sans, fill: C.navy, alpha: clamp(p * 2) }); });
        stamp(g, tag, 1400, by + bh - 20, -9, tS, { size: 80 });
      };
      return out;
    }
    const f = fit(str.toUpperCase(), F.slab, 1600, 3, 150, 70); ev(t0 + .25, 'pop', .8);
    const ul = t0 + .7 + f.lines.join('').length * .02; ev(ul, 'pencil', .6, { d: .45 });
    out.draw = (g, t) => {
      bgPaper(g, { edge: .5, halo: [1500, 300, 700, .5] });
      const lh = f.size * 1.12, y0 = 500 - (f.lines.length - 1) * lh / 2 + f.size * .35;
      f.lines.forEach((L, k) => popText(g, L, 130, y0 + k * lh, { size: f.size, t0: t0 + .2 + k * .18, stagger: Math.min(.05, .8 / L.length), shadow: 'rgba(20,33,61,.35)', fill: C.navy }));
      const lw = Math.min(1600, Math.max(...f.lines.map(L => measure(L, f.size, F.slab)))), up = seg(t, ul, ul + .45);
      if (up > 0) {
        const ly = y0 + (f.lines.length - 1) * lh + 40, tip = pencilStroke(g, [[130, ly], [130 + lw * up, ly - 6]], { progress: 1, width: 9, color: C.red, seed: i });
        if (up < 1 || t < ul + .9) drawPencil(g, { tip: tip || [130 + lw * up, ly - 6], lead: 'red', lift: seg(t, ul + .45, ul + .9), alpha: 1 - seg(t, ul + .6, ul + .95) });
      }
    };
    return out;
  };
  // which text cards become flat headline exhibits: one short statement, no flow / list / equation / numbered item
  X.isHeadline = str => {
    const s = String(str || '').trim();
    if (!s || s.length > 58) return false;
    if (/→|->|·|=|\bvs\.?\b|^\d+\.|↑|↓|:\s*\S+,|,.*,/.test(s)) return false;
    if (/\.\s+\S/.test(s) && !/^[^.]+\.$/.test(s)) return false;     // several short sentences -> iso plates
    return true;
  };
  return X;
}

// Generic Halftone Dossier scene layer for a whole long-form film.
// Input: one chapter's timed scenes (channels/mark2market/videos/<id>/scenes/chNN.json after the pipeline's `scenes` stage:
// {text, type, prompt|chart|stat|quote, source, motion, start, dur, words_t}) plus chapter meta.
// Every scene type has a generic renderer laid out from its JSON; `stock` scenes (no footage) become prop tableaux
// chosen by keywords in the prompt. Pure function of time (st.t), like the pilot.
import { C, F, W, H, st, clamp, lerp, seg, eo, eio, ei, back, spring, ss, TAU, mulberry, hash, halftone, radial, edgeF, ink, inkRR, inkEll, inkLine, ellPts, popText, text, numeral, stamp, measure, pencilStroke, ringPath, handText, measureHand, drawPencil, slip } from './engine.js';
import { figure, chair, nameplate, rack, starburst, clock, bell, building, chip, wafer, bill, plate, bucket, mop, DOT } from './props.js';
import { layoutChart, drawChart, drawChartPencil, fmtValue } from './charts.js';

export function makeFilm(S, meta = {}) {
  const N = S.length, DUR = S[N - 1].start + S[N - 1].dur;
  const t0s = i => S[i].start, t1s = i => S[i].start + S[i].dur;
  const wabs = (i, k) => S[i].start + S[i].words_t[Math.min(k, S[i].words_t.length - 1)][1];
  const EV = [], SHAKES = [], FLASH = [], WIPES = [], CAPS = [];
  const ev = (t, type, gain = 1, extra = {}) => { if (t >= 0 && t <= DUR) EV.push({ t: +t.toFixed(3), type, gain, ...extra }); };
  const shake = (t, a, d = .35) => SHAKES.push([t, a, d]);
  const flash = (t, a = .4, d = .25) => FLASH.push([t, a, d]);
  const rnd = mulberry(hash ? 7 : 7);

  // ------------------------------------------------------------ captions from words_t (<= 42 chars, keywords yellow)
  {
    const words = []; S.forEach((s, i) => s.words_t.forEach(([w, t], k) => words.push({ w, t: s.start + t, first: k === 0 && i === 0 })));
    let cur = [], sentStart = true;
    const flush = (tEnd) => {
      if (!cur.length) return;
      const parts = []; cur.forEach((o, k) => {
        const bare = o.w.replace(/[^\w$%.,'’-]/g, '');
        const key = /\d/.test(o.w) || /[$%]/.test(o.w) || (!o.ss && /^[A-Z][a-zA-Z]/.test(bare) && !/^(I|I'm|I'd|I'll)$/.test(bare));
        parts.push([(k ? ' ' : '') + o.w, key ? C.yellow : null]);
      });
      // merge runs of the same colour
      const merged = []; for (const p of parts) { const l = merged[merged.length - 1]; if (l && l[1] === p[1]) l[0] += p[0]; else merged.push([...p]); }
      CAPS.push({ t0: cur[0].t - .06, t1: tEnd, parts: merged });
      cur = [];
    };
    for (let k = 0; k < words.length; k++) {
      const o = words[k]; o.ss = sentStart; sentStart = /[.!?]["”’]?$/.test(o.w);
      const len = cur.reduce((a, c) => a + c.w.length + 1, 0);
      if (cur.length && len + o.w.length > 42) flush(o.t - .02);
      cur.push(o);
      const len2 = cur.reduce((a, c) => a + c.w.length + 1, 0);
      if (/[.,;:?!—]["”’]?$/.test(o.w) && len2 >= 16) flush(words[k + 1] ? words[k + 1].t - .02 : DUR);
    }
    flush(DUR);
    for (let k = 0; k < CAPS.length; k++) { const n = CAPS[k + 1]; const minEnd = CAPS[k].t0 + 1.2; CAPS[k].t1 = Math.max(CAPS[k].t1, Math.min(minEnd, n ? n.t0 - .02 : DUR)); }
  }

  // ------------------------------------------------------------ shared drawing (from the pilot)
  const bgPaper = (g, { edge = .5, edgeColor = C.cobalt, halo = null, haloColor = C.yellow } = {}) => {
    g.fillStyle = C.paper; g.fillRect(-300, -300, W + 600, H + 600);
    if (edge > 0) halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: edgeColor, f: (x, y) => edgeF(900, 1.7, 1.3)(x, y) * edge });
    if (halo) halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: haloColor, f: (x, y) => radial(halo[0], halo[1], halo[2], 1.2)(x, y) * (halo[3] ?? 1) });
  };
  const bgNight = (g, { glow = [960, 540, 900], k = 1 } = {}) => {
    g.fillStyle = C.navy; g.fillRect(-300, -300, W + 600, H + 600);
    halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: '#2c4fb8', mul: false, f: (x, y) => radial(glow[0], glow[1], glow[2], 1.1)(x, y) * .7 * k + edgeF(1000, 1.7, .5)(x, y) * .5 });
  };
  const chipTag = (g, str, x, y, { fill = C.yellow, color = C.navy, size = 30, rot = -3, p = 1, align = 'left', family = F.mono, weight = 800, shadow = C.cobalt } = {}) => {
    if (p <= 0) return null;
    const w = measure(str, size, family, weight) + str.length * 1 + 44, h = size * 1.75, x0 = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    g.save(); g.translate(x0 + w / 2, y); g.rotate(rot * Math.PI / 180); const s = back(p, 1.8); g.scale(s, s);
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.beginPath(); g.roundRect(-w / 2 + 7, -h / 2 + 7, w, h, 12); g.fill(); g.restore();
    g.fillStyle = fill; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 12); g.fill(); g.strokeStyle = C.navy; g.lineWidth = 5; g.stroke();
    text(g, str, 0, size * .36, { size, family, weight, fill: color, align: 'center', ls: 1 }); g.restore();
    return [x0, y - h / 2, x0 + w, y + h / 2];
  };
  const srcChip = (g, str, x, y, { dark = false, p = 1 } = {}) => {
    if (p <= 0 || !str) return;
    const label = 'SOURCE: ' + str.toUpperCase(), size = 24, w = measure(label, size, F.mono, 800) + label.length + 60, h = 44;
    g.save(); g.translate(x, y); const s = back(p, 1.7); g.scale(s, s); g.globalAlpha *= clamp(p * 3);
    g.fillStyle = dark ? C.card : C.navy; g.beginPath(); g.roundRect(0, -h / 2, w, h, 22); g.fill();
    DOT(g, 24, 0, 8, C.yellow, null); text(g, label, 42, size * .36, { size, family: F.mono, weight: 800, fill: dark ? C.navy : C.cream, ls: 1 }); g.restore();
  };
  const wrap = (str, size, family, maxW, weight = 400) => {
    const out = []; let line = '';
    for (const w of String(str).split(/\s+/)) { const tr = line ? line + ' ' + w : w; if (measure(tr, size, family, weight) > maxW && line) { out.push(line); line = w; } else line = tr; }
    if (line) out.push(line); return out;
  };
  // fit a block of text into maxW x maxLines, returning {size, lines}
  const fit = (str, family, maxW, maxLines, big, small, weight = 400) => {
    for (let s = big; s >= small; s -= 4) { const L = wrap(str, s, family, maxW, weight); if (L.length <= maxLines) return { size: s, lines: L }; }
    return { size: small, lines: wrap(str, small, family, maxW, weight) };
  };
  const firstWordTime = (i, re) => { const s = S[i]; for (const [w, t] of s.words_t) if (re.test(w)) return s.start + t; return null; };

  // exhibit numbering per chapter
  let exhibitN = 0; const chNo = meta.no ?? '';
  const exhibitTag = (g, n, x, y, t0, o = {}) => chipTag(g, `EXHIBIT ${chNo}.${n}`, x, y, { p: seg(st.t, t0, t0 + .35), size: 30, ...o });

  // ------------------------------------------------------------ renderers per type
  const R = {};

  R.stat = (i, s) => {
    const n = ++exhibitN, t0 = t0s(i), t1 = t1s(i), val = String(s.stat.value), lab = String(s.stat.label || '');
    const neg = /^[−-]/.test(val) || /low|loss|fell|drop|wiped|lost/i.test(lab);
    const size = Math.min(330, Math.floor(330 * 1500 / Math.max(1, measure(val, 330, F.bagel))));
    // reveal glyphs across the first spoken digit-ish word if there is one, else a quick stagger
    const tNum = firstWordTime(i, /\d|hundred|thousand|million|billion|trillion|percent|dollars?|one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety/i) ?? (t0 + .35);
    const ta = clamp(tNum, t0 + .25, t1 - .8), times = [...val].map((_, k) => ta + k * Math.min(.09, .9 / val.length));
    times.forEach((tt, k) => { if (k % 2 === 0) ev(tt, 'tick', .6); }); ev(ta, 'hit', .9); if (neg) shake(ta + .05, 9, .3);
    const labFit = fit(lab.toUpperCase(), F.mono, 1500, 2, 36, 24, 800);
    return {
      dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.05, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: neg ? .8 : .5, edgeColor: neg ? C.red : C.cobalt, halo: [960, 470, 900, .65], haloColor: neg ? C.red : C.yellow });
        exhibitTag(g, n, 110, 205, t0, neg ? { fill: C.red, color: C.cream } : {});
        numeral(g, val, 960, 560, { size, fill: neg ? C.red : C.yellow, dot: neg ? C.navy : C.red, times, tilt: -.01, step: size > 250 ? 16 : 13 });
        const lp = seg(t, ta + .3, ta + .6);
        if (lp > 0) labFit.lines.forEach((L, k) => chipTag(g, L, 960, 690 + k * (labFit.size * 1.9), { p: seg(t, ta + .3 + k * .12, ta + .6 + k * .12), size: labFit.size, fill: C.card, align: 'center', rot: k ? 1 : -1 }));
        srcChip(g, s.source, 110, 885, { p: seg(t, ta + .6, ta + .9) });
      }
    };
  };

  R.chart = (i, s) => {
    const n = ++exhibitN, t0 = t0s(i), t1 = t1s(i);
    const spec = { ...s.chart, kind: s.chart.kind === 'step' ? 'line' : s.chart.kind, title: s.chart.title || '' };
    if (spec.kind === 'donut') return R.donut(i, s, spec, n);
    const box = { x: 150, y: 195, w: 1620, h: 670, rot: -1 };
    const L = layoutChart(spec, box), nb = spec.y.length;
    const aA = t0 + .35, aB = t0 + 1.0, span = Math.max(.6, Math.min(nb * 1.1, (t1 - 1.6) - aB));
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
    ev(t0, 'paper', .8); ev(aA, 'pencil', .7, { dur: aB - aA }); bars.forEach(([a, b]) => { ev(a, 'pencil', .6, { dur: (b - a) * .6 }); ev(b - .05, 'pop', .6); });
    const T = { in: t0, axes: [aA, aB], bars, notes, tag: `EXHIBIT ${chNo}.${n}`, source: s.source || '', pencilOut: Math.min(t1 - .5, (notes.length ? notes[notes.length - 1].t1 + 1 : lastBar + .6)) };
    return {
      dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.015, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) { bgPaper(g, { edge: .45 }); const res = drawChart(g, spec, L, T); drawChartPencil(g, res); }
    };
  };

  R.donut = (i, s, spec, n) => {
    const t0 = t0s(i), t1 = t1s(i), tot = spec.y.reduce((a, b) => a + b, 0) || 1, nb = spec.y.length;
    const cx = 700, cy = 560, r0 = 140, r1 = 300, cols = [C.cobalt, C.green, C.navy, C.red, C.cobalt];
    const hi = spec.highlight ?? 0, span = Math.max(.8, Math.min(nb * 1.2, t1 - t0 - 2.2));
    const slices = []; let a0 = -Math.PI / 2;
    spec.y.forEach((v, k) => { const a1 = a0 + v / tot * TAU, ta = t0 + .8 + span * k / nb; slices.push({ a0, a1, v, k, ta, tb: ta + Math.max(.4, span / nb * .8) }); a0 = a1; });
    ev(t0, 'paper', .8); slices.forEach(sl => ev(sl.ta, 'pencil', .6, { dur: .5 }));
    const box = { x: 150, y: 170, w: 1620, h: 700 };
    return {
      dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.03, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .45 });
        const pin = seg(t, t0, t0 + .5), slide = (1 - eo(pin)) * 700;
        g.save(); g.translate(slide, 0); g.translate(960, 520); g.rotate(-.8 * Math.PI / 180); g.translate(-960, -520);
        const { x, y, w, h } = box;
        g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.globalAlpha = .9; g.fillRect(x + 12, y + 12, w, h); g.restore();
        g.fillStyle = C.card; g.fillRect(x, y, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(x, y, w, h);
        text(g, spec.title.toUpperCase(), x + 44, y + 74, { size: 38, family: F.sans, fill: C.navy });
        g.fillStyle = C.navy; g.fillRect(x + 44, y + 100, w - 88, 4);
        const tag = `EXHIBIT ${chNo}.${n}`; g.fillStyle = C.navy; g.beginPath(); g.roundRect(x + w - 80 - measure(tag, 26, F.mono, 800), y + 34, measure(tag, 26, F.mono, 800) + 36, 46, 10); g.fill();
        text(g, tag, x + w - 62, y + 67, { size: 26, family: F.mono, weight: 800, fill: C.cream, align: 'right' });
        text(g, 'SOURCE: ' + String(s.source || '').toUpperCase(), x + 44, y + h - 34, { size: 24, family: F.mono, weight: 800, fill: C.graphite });
        let tip = null;
        slices.forEach(sl => {
          const p = seg(t, sl.ta, sl.tb); if (p <= 0) return;
          const a1 = lerp(sl.a0, sl.a1, eio(p)), col = cols[sl.k % cols.length];
          g.save(); g.beginPath(); g.arc(cx, cy + 10, r1, sl.a0, a1); g.arc(cx, cy + 10, r0, a1, sl.a0, true); g.closePath(); g.clip();
          g.fillStyle = sl.k === hi ? C.yellow : C.card; g.fillRect(cx - r1, cy - r1, r1 * 2, r1 * 2 + 20);
          halftone(g, { x0: cx - r1 - 10, y0: cy - r1, w: r1 * 2 + 20, h: r1 * 2 + 30, step: 16, angle: 45, color: sl.k === hi ? C.red : col, f: () => .85, maxK: .62 });
          g.restore();
          g.strokeStyle = C.navy; g.lineWidth = 6; g.beginPath(); g.arc(cx, cy + 10, r1, sl.a0, a1); g.stroke(); g.beginPath(); g.arc(cx, cy + 10, r0, sl.a0, a1); g.stroke();
          g.beginPath(); g.moveTo(cx + Math.cos(sl.a0) * r0, cy + 10 + Math.sin(sl.a0) * r0); g.lineTo(cx + Math.cos(sl.a0) * r1, cy + 10 + Math.sin(sl.a0) * r1); g.stroke();
          if (p < 1) tip = [cx + Math.cos(a1) * r1, cy + 10 + Math.sin(a1) * r1];
          // legend row
          const ly = y + 230 + sl.k * 110, lp = seg(t, sl.tb - .1, sl.tb + .5);
          if (lp > 0) {
            g.fillStyle = sl.k === hi ? C.yellow : col; g.fillRect(1120, ly - 42, 46, 46); g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(1120, ly - 42, 46, 46);
            const lab = String(spec.x[sl.k] || '').toUpperCase(), labF = fit(lab, F.mono, 520, 2, 28, 20, 800);
            labF.lines.forEach((L2, q) => text(g, L2, 1190, ly - 18 + q * labF.size * 1.15 - (labF.lines.length - 1) * labF.size * .5, { size: labF.size, family: F.mono, weight: 800, fill: C.navy, alpha: clamp(lp * 2) }));
            handText(g, fmtValue(sl.v, spec.unit), 1700, ly + 2, { size: 58, color: sl.k === hi ? C.red : C.graphite, progress: lp, align: 'right' });
          }
        });
        g.restore();
        if (tip) drawPencil(g, { tip: [tip[0] + slide, tip[1]], lead: 'blue', lift: .05 });
      }
    };
  };

  const ALLEGE = [[/not proven|unproven/i, 'UNPROVEN'], [/alleg/i, 'ALLEGED'], [/denie/i, 'DENIED'], [/claim/i, 'CLAIM'], [/reported/i, 'REPORTED']];
  R.text_card = (i, s) => {
    let i0 = i; while (i0 > 0 && S[i0 - 1].type === 'text_card' && String(S[i0 - 1].prompt || '').trim() === String(s.prompt || '').trim()) i0--;
    let i1 = i; while (i1 < N - 1 && S[i1 + 1].type === 'text_card' && String(S[i1 + 1].prompt || '').trim() === String(s.prompt || '').trim()) i1++;
    const t0 = t0s(i0), t1 = t1s(i1), str = String(s.prompt || '').trim(), cont = i0 !== i;
    const st2 = ALLEGE.find(([re]) => re.test(str));
    if (st2) {
      // notice slip: typed text + a stamp naming the status
      const f2 = fit(str, F.sans, 1260, 4, 84, 44), tS = t0 + Math.min(1.4, (t1 - t0) * .35);
      if (!cont) { ev(t0 + .1, 'paper', .8); f2.lines.forEach((_, k) => ev(t0 + .3 + k * .25, 'type', .6)); ev(tS, 'stamp', 1.2); shake(tS, 12, .4); }
      return {
        dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
        draw(g, t) {
          bgPaper(g, { edge: .7, edgeColor: C.red });
          const bh = f2.lines.length * f2.size * 1.25 + 170, by = 470 - bh / 2;
          slip(g, 260, by, 1400, bh, { rot: -1.2, pin: C.red, p: seg(t, t0, t0 + .35) });
          chipTag(g, 'ON THE RECORD', 300, by - 10, { p: seg(t, t0 + .15, t0 + .45), size: 28, fill: C.red, color: C.cream, rot: -3 });
          f2.lines.forEach((L, k) => { const p = seg(t, t0 + .3 + k * .25, t0 + .55 + k * .25); if (p > 0) text(g, L, 330, by + 120 + k * f2.size * 1.25, { size: f2.size, family: F.sans, fill: C.navy, alpha: clamp(p * 2) }); });
          stamp(g, st2[1], 1430, by + bh - 20, -9, tS, { size: 96 });
        }
      };
    }
    const f = fit(str.toUpperCase(), F.slab, 1600, 3, 150, 70); if (!cont) ev(t0 + .05, 'pop', .8);
    const ul = t0 + .5 + f.lines.join('').length * .02;
    return {
      dark: false, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.05, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .5, halo: [1500, 300, 700, .5] });
        const lh = f.size * 1.12, y0 = 500 - (f.lines.length - 1) * lh / 2 + f.size * .35;
        f.lines.forEach((L, k) => popText(g, L, 130, y0 + k * lh, { size: f.size, t0: t0 + k * .18, stagger: Math.min(.05, .8 / L.length), shadow: C.cobalt, fill: k === f.lines.length - 1 ? C.navy : C.navy }));
        const lw = Math.min(1600, Math.max(...f.lines.map(L => measure(L, f.size, F.slab)))), up = seg(t, ul, ul + .45);
        if (up > 0) pencilStroke(g, [[130, y0 + (f.lines.length - 1) * lh + 40], [130 + lw * up, y0 + (f.lines.length - 1) * lh + 34]], { progress: 1, width: 9, color: C.red, seed: i });
      }
    };
  };

  R.title = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), str = String(s.prompt || '').toUpperCase(), f = fit(str, F.slab, 1600, 2, 190, 90);
    ev(t0 + .05, 'hit', 1); flash(t0 + .05, .3, .2);
    return {
      dark: true, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.06, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [960, 500, 950] });
        chipTag(g, meta.chapter || 'FILE', 960, 300, { p: seg(t, t0, t0 + .35), size: 32, fill: C.paper, align: 'center', rot: -2 });
        const lh = f.size * 1.1, y0 = 560 - (f.lines.length - 1) * lh / 2 + f.size * .35;
        f.lines.forEach((L, k) => popText(g, L, 960, y0 + k * lh, { size: f.size, t0: t0 + .1 + k * .2, align: 'center', fill: C.yellow, shadow: C.cobalt, stagger: Math.min(.05, .7 / L.length) }));
      }
    };
  };

  R.quote = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), q = s.quote || { text: s.prompt || '', who: '' };
    const qt = String(q.text).replace(/^["“]|["”]$/g, ''), f = fit(qt, F.sans, 1300, 4, 76, 40), who = String(q.who || '');
    const span = Math.max(.6, Math.min((t1 - t0) * .6, f.lines.length * .9));
    ev(t0 + .05, 'paper', .7); f.lines.forEach((_, k) => ev(t0 + .4 + span * k / f.lines.length, 'type', .5));
    const whoF = fit(who.toUpperCase(), F.mono, 1300, 2, 30, 22, 800);
    return {
      dark: true, cam: t => ({ x: 0, y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [700, 450, 1000], k: .8 });
        const bh = f.lines.length * f.size * 1.3 + 150 + whoF.lines.length * 50, by = 500 - bh / 2;
        slip(g, 230, by, 1460, bh, { rot: -1, pin: C.yellow, p: seg(t, t0, t0 + .35) });
        if (t > t0 + .15) text(g, '“', 270, by + 200, { size: 260, family: F.slab, fill: C.red, alpha: clamp(seg(t, t0 + .15, t0 + .4) * 2) });
        f.lines.forEach((L, k) => { const p = seg(t, t0 + .4 + span * k / f.lines.length, t0 + .4 + span * (k + 1) / f.lines.length); if (p > 0) text(g, L, 420, by + 110 + k * f.size * 1.3, { size: f.size, family: F.sans, fill: C.navy, alpha: clamp(p * 3) }); });
        whoF.lines.forEach((L, k) => text(g, (k ? '' : '— ') + L, 420, by + bh - 40 - (whoF.lines.length - 1 - k) * 44, { size: whoF.size, family: F.mono, weight: 800, fill: C.cobalt, alpha: seg(t, t0 + .5 + span, t0 + .9 + span) }));
      }
    };
  };

  R.map = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), nodes = String(s.prompt || '').split(/->|→/).map(x => x.trim()).filter(Boolean);
    const n = Math.max(1, nodes.length), xs = nodes.map((_, k) => 260 + (1400 * (n === 1 ? .5 : k / (n - 1)))), ys = nodes.map((_, k) => 520 + (k % 2 ? -110 : 90));
    const step = Math.max(.5, (t1 - t0 - 1.2) / n); nodes.forEach((_, k) => ev(t0 + .3 + k * step, 'pop', .8));
    return {
      dark: false, cam: t => ({ x: lerp(40, -40, eio(seg(t, t0, t1))), y: 0, z: 1.02, r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .5 });
        // contour hills
        for (let k = 0; k < 5; k++) inkLine(g, Array.from({ length: 30 }, (_, q) => [q * 70 - 60, 820 + k * 40 + Math.sin(q * .6 + k) * 18]), { lw: 3, stroke: C.pale, boil: false });
        chipTag(g, 'ROUTE', 110, 205, { p: seg(t, t0, t0 + .35), size: 30 });
        for (let k = 0; k < n; k++) {
          const ta = t0 + .3 + k * step;
          if (k > 0) { const p = seg(t, ta - step * .9, ta); if (p > 0) pencilStroke(g, [[xs[k - 1], ys[k - 1]], [(xs[k - 1] + xs[k]) / 2, Math.min(ys[k - 1], ys[k]) - 120], [xs[k], ys[k]]], { progress: p, width: 6, color: C.red, seed: k }); }
          const p = back(seg(t, ta, ta + .35), 2); if (p <= 0) continue;
          g.save(); g.translate(xs[k], ys[k]); g.scale(p, p); DOT(g, 0, 0, 30, k === n - 1 ? C.red : C.yellow, C.navy, 7); g.restore();
          const lab = nodes[k].toUpperCase(), sz = measure(lab, 44, F.sans) > 420 ? 32 : 44;
          text(g, lab, xs[k], ys[k] + (k % 2 ? -60 : 90), { size: sz, family: F.sans, fill: C.navy, align: 'center', alpha: clamp(p) });
        }
      }
    };
  };

  // ------------------------------------------------------------ stock -> prop tableau
  const STOP = new Set(['I\'ll', 'I\'m', 'I\'ve', 'I\'d', 'I’ll', 'I’m', 'I’ve', 'I’d', 'Where', 'Who', 'Which', 'While', 'Because', 'Although', 'Once', 'Still', 'Back', 'Over', 'Until', 'Since', 'Nobody', 'Nothing', 'Everything', 'Everyone', 'Hold', 'Imagine', 'Look', 'Meanwhile', 'Instead', 'Worse', 'Those', 'These', 'Up', 'Down', 'Out', 'Into', 'Also', 'More', 'Less', 'Only', 'Very', 'Much', 'Well', 'Again', 'Too', 'Same', 'Any', 'Each', 'Both', 'Other', 'Another', 'Such', 'Fair', 'Bear', 'Bull', 'Watch', 'Darker', 'Second', 'Third', 'Like', 'Do', 'Does', 'Did', 'Is', 'Was', 'Are', 'Were', 'Be', 'Been', 'Had', 'Has', 'Have', 'Can', 'Could', 'Would', 'Should', 'Will', 'May', 'Might', 'Must', 'Said', 'Says', 'Never', 'Always', 'Already', 'Almost', 'About', 'Around', 'Across', 'Against', 'Along', 'Among', 'Without', 'Within', 'Though', 'Through', 'During', 'Under', 'Above', 'Below', 'Between', 'Next', 'Last', 'Later', 'Earlier', 'Soon', 'Finally', 'Eventually', 'Years', 'Days', 'Months', 'Weeks', 'Nine', 'Eleven', 'Twelve', 'Ten', 'Six', 'Five', 'Four', 'Seven', 'Eight', 'Thirty', 'Twenty', 'Fifty', 'Hundred', 'Thousand', 'Million', 'Billion', 'Trillion', 'The', 'A', 'An', 'And', 'But', 'So', 'In', 'On', 'At', 'Of', 'For', 'To', 'It', 'Its', "It's", 'He', 'She', 'They', 'We', 'You', 'I', 'This', 'That', 'Then', 'There', 'Here', 'What', 'When', 'Why', 'How', 'Now', 'By', 'As', 'If', 'Or', 'One', 'Two', 'Three', 'First', 'Second', 'Third', 'Even', 'Just', 'Every', 'Our', 'His', 'Her', 'Their', 'Some', 'Many', 'Most', 'All', 'After', 'Before', 'From', 'With', 'Yes', 'No', 'Not', 'Let', "Let's", 'Remember', 'Picture', 'Think', 'Today', 'Years', 'Pause', 'Suppose', 'Keep', 'Take', 'Measured', 'Partly', 'Either', 'Critics', 'Analysts', 'Investors', 'Researchers', 'Rivals', 'Senators', 'Shareholders', 'Megaspeed']);
  const salient = (txt, prompt) => {
    const toks = txt.replace(/[“”"]/g, '').split(/\s+/), cands = []; let cur = [];
    toks.forEach((w, k) => {
      const bare = w.replace(/[^A-Za-z0-9'’&.-]/g, '').replace(/[.]+$/, ''), sentStart = k === 0 || /[.!?:]$/.test(toks[k - 1]);
      const nextBare = (toks[k + 1] || '').replace(/[^A-Za-z0-9'’&.-]/g, '');
      const isCap = /^[A-Z][A-Za-z0-9'’&.-]+$/.test(bare), allCaps = /^[A-Z0-9&.-]{2,}$/.test(bare.replace(/['’]s$/, ''));
      const cap = isCap && !STOP.has(bare) && (!sentStart || allCaps || /^[A-Z][a-z]/.test(nextBare) && !/[.,;:!?]$/.test(w));
      if (cap) cur.push(bare.replace(/['’]s$/, '')); else { if (cur.length) cands.push(cur); cur = []; }
      if (cap && /[,.;:!?]$/.test(w)) { cands.push(cur); cur = []; }
    });
    if (cur.length) cands.push(cur);
    const ph = cands.map(c => c.slice(0, 3).join(' ')).filter(p => p.length >= 3 && p.length <= 22);
    if (ph.length) return ph.sort((a, b) => b.length - a.length)[0].toUpperCase();
    return '';
  };
  const KEYS = [
    ['racks', /server|data cent|rack|cloud|supercomput/i], ['chips', /chip|gpu|graphics|processor|computer|code|developer|software|keyboard|screen|monitor|laptop/i],
    ['wafer', /wafer|semiconductor|fab\b|silicon|circuit|lab/i], ['money', /money|dollar|cash|bank|financ|stock|market|trading|invest|bond|ticker|wall street|exchange/i],
    ['clock', /clock|time|night|calendar|hourglass/i], ['chair', /chair|boardroom|meeting|board|desk|empty|office interior/i],
    ['diner', /diner|restaurant|kitchen|dish|coffee|denny/i], ['city', /city|street|skyline|building|office|headquarter|capitol|washington|congress|court|tokyo|campus|school|university|government|senate|house/i],
    ['hills', /hill|rural|kentucky|countryside|road|globe|world|ship|port|plane|airport|travel|border|asia|china|singapore|taiwan|oregon/i],
    ['people', /person|people|man|woman|boy|student|worker|engineer|family|crowd|team|figure|hands|founder|ceo|executive|scientist/i],
  ];
  const pickProp = (prompt, txt) => { for (const [k, re] of KEYS) if (re.test(prompt)) return k; for (const [k, re] of KEYS) if (re.test(txt)) return k; return 'folder'; };
  const PROP = {
    racks: (g, t, p, sd) => { for (let k = 0; k < 4; k++) rack(g, 980 + k * 210, 250 + (k % 2) * 30, 185, 600 - (k % 2) * 30, t, k + sd, clamp(p * 1.5 - k * .12)); },
    chips: (g, t, p, sd) => { for (let k = 0; k < 6; k++) { const q = back(clamp(p * 2 - k * .15), 1.6); if (q <= 0) continue; g.save(); g.translate(1210 + (k % 3) * 240, 370 + Math.floor(k / 3) * 260); g.scale(q, q); chip(g, 0, 0, 1.1, { fill: k === (sd % 6) ? C.yellow : C.cobalt, label: k === (sd % 6) ? 'GPU' : '' }); g.restore(); } },
    wafer: (g, t, p) => { const q = back(clamp(p * 1.4), 1.5); g.save(); g.translate(1380, 520); g.scale(q, q); wafer(g, 0, 0, 300, t); g.restore(); },
    money: (g, t, p, sd) => { for (let k = 0; k < 7; k++) { const q = clamp(p * 2 - k * .1); if (q <= 0) continue; bill(g, 1060 + (k % 4) * 170, 300 + Math.floor(k / 4) * 230 + (1 - eo(q)) * -200, 260, 130, ((k * 37 + sd) % 20 - 10), { tt: t }); } },
    clock: (g, t, p) => { const q = back(clamp(p * 1.4), 1.6); g.save(); g.translate(1380, 520); g.scale(q, q); halftone(g, { x0: -400, y0: -400, w: 800, h: 800, step: 22, angle: 15, color: C.yellow, f: radial(0, 0, 400, 1.4), alpha: .4 }); clock(g, 0, 0, 260, (t * 6) % 720, (t * 72) % 60); g.restore(); },
    chair: (g, t, p) => { const q = back(clamp(p * 1.4), 1.5); g.save(); g.globalAlpha = .9; g.fillStyle = C.yellow; g.globalAlpha = .25 * q; g.beginPath(); g.moveTo(1380, 80); g.lineTo(1080, 900); g.lineTo(1680, 900); g.closePath(); g.fill(); g.restore(); g.save(); g.translate(1380, 760); g.scale(q, q); chair(g, 0, 0, 1.25); g.restore(); },
    diner: (g, t, p) => { for (let k = 0; k < 5; k++) { const q = back(clamp(p * 2 - k * .15), 1.5); if (q > 0) plate(g, 1380 + Math.sin(k) * 20, 820 - k * 46 - (1 - q) * 200, 380, (k % 2 ? 2 : -2)); } chipTag(g, 'DINER', 1380, 280, { p: clamp(p * 2 - .5), size: 50, family: F.slab, weight: 400, fill: C.red, color: C.cream, align: 'center', rot: -4 }); },
    city: (g, t, p, sd) => { const sk = [[900, 200, 290], [1110, 150, 220], [1280, 170, 340], [1470, 140, 260], [1630, 190, 310], [1840, 150, 230]]; sk.forEach(([x, w, h], k) => { const q = back(clamp(p * 2 - k * .1), 1.4); if (q > 0) { g.save(); g.translate(0, (1 - q) * 400); building(g, x, 880 - h, w, h + 200, k % 2 ? C.card : C.cobalt, C.yellow, k + sd); g.restore(); } }); },
    hills: (g, t, p) => { for (let k = 0; k < 3; k++) { const q = eo(clamp(p * 1.6 - k * .2)); if (q <= 0) continue; const y = 620 + k * 90; ink(g, [[880, 1000], ...Array.from({ length: 12 }, (_, j) => [880 + j * 100, y - Math.sin(j * .7 + k * 2) * 70 - 40 + (1 - q) * 300]), [1990, 1000]], { fill: [C.green, C.cobalt, C.card][k], lw: 6 }); } },
    people: (g, t, p, sd) => { const n = 3; for (let k = 0; k < n; k++) { const q = back(clamp(p * 2 - k * .15), 1.5); if (q <= 0) continue; g.save(); g.translate(1150 + k * 260, 880); g.scale(q, q); figure(g, 0, 0, .95, { suit: k === 1 ? C.red : C.cobalt, tie: C.yellow, walk: t * 2 + k }); g.restore(); } },
    folder: (g, t, p, sd) => { const q = back(clamp(p * 1.4), 1.5); g.save(); g.translate(1380, 540); g.rotate(.04); g.scale(q, q);
      inkRR(g, -330, -250, 660, 500, 18, { fill: C.yellow, lw: 7 }); inkRR(g, -330, -300, 220, 70, 14, { fill: C.yellow, lw: 7 });
      for (let k = 0; k < 3; k++) inkRR(g, -290 + k * 14, -220 + k * 12, 560, 420, 6, { fill: C.card, lw: 5 });
      for (let k = 0; k < 5; k++) { g.fillStyle = C.pale; g.fillRect(-230, -140 + k * 60, 380 - (k % 2) * 90, 18); }
      g.restore(); },
  };
  R.stock = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), kind = pickProp(String(s.prompt || ''), s.text), head = salient(s.text, s.prompt), sd = i * 7 + 3;
    const f = fit(head, F.slab, 660, 2, 120, 64), dir = s.motion === 'pan_left' ? -1 : s.motion === 'pan_right' ? 1 : 0, zin = s.motion === 'zoom_out' ? -1 : 1;
    ev(t0 + .05, 'pop', .6); if (kind === 'money') ev(t0 + .3, 'paper', .6); if (kind === 'clock') for (let k = 0; k < 4; k++) ev(t0 + .4 + k * .5, 'tick', .4);
    const night = (kind === 'chair' || kind === 'clock') && (i % 2 === 0);
    return {
      dark: night, cam: t => ({ x: dir * lerp(50, -50, eio(seg(t, t0, t1))), y: 0, z: zin > 0 ? lerp(1, 1.05, eio(seg(t, t0, t1))) : lerp(1.05, 1, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        if (night) bgNight(g, { glow: [head ? 1380 : 960, 480, 900] }); else bgPaper(g, { edge: .55, halo: [head ? 1380 : 960, 520, 760, .55] });
        if (head) PROP[kind](g, t, seg(t, t0, t0 + 1.1), sd); else { g.save(); g.translate(-420, 0); PROP[kind](g, t, seg(t, t0, t0 + 1.1), sd); g.restore(); }
        const lh = f.size * 1.1, y0 = 470 - (f.lines.length - 1) * lh / 2 + f.size * .35;
        f.lines.forEach((L, k) => popText(g, L, 120, y0 + k * lh, { size: f.size, t0: t0 + .15 + k * .15, stagger: Math.min(.05, .6 / L.length), fill: night ? C.cream : C.navy, shadow: C.cobalt }));
      }
    };
  };

  // ------------------------------------------------------------ assemble
  // hand-designed scenes (designs/*.js) override the generic renderer for their scene id; {span: n} covers n scenes
  const norm = w => String(w).toLowerCase().replace(/[^a-z0-9'’-]/g, '').replace(/’/g, "'");
  const wt = (i, pat, n = 0) => { let c = 0; for (const [w, t] of S[i].words_t) if (norm(w) === norm(pat)) { if (c++ === n) return S[i].start + t; } throw new Error(`design: word "${pat}" not in ${S[i].id}`); };
  const K = { S, N, DUR, meta, C, F, W, H, st, clamp, lerp, seg, eo, eio, ei, back, spring, ss, TAU, mulberry, hash, halftone, radial, edgeF, ink, inkRR, inkEll, inkLine, ellPts, popText, text, numeral, stamp, measure, pencilStroke, ringPath, handText, measureHand, drawPencil, slip,
    figure, chair, nameplate, rack, starburst, clock, bell, building, chip, wafer, bill, plate, bucket, mop, DOT, layoutChart, drawChart, drawChartPencil, fmtValue,
    t0s, t1s, wabs, wt, ev, shake, flash, bgPaper, bgNight, chipTag, srcChip, wrap, fit, firstWordTime, exhibitTag, nextExhibit: () => ++exhibitN, R };
  const D = meta.designs || {}, acts = [];
  for (let i = 0; i < N; i++) {
    const s = S[i]; let r = null;
    if (D[s.id]) {
      try { r = D[s.id](K, i, s); } catch (e) { console.error('design failed', s.id, e); r = { dark: false, draw(g) { bgPaper(g); text(g, 'DESIGN FAILED ' + s.id + ': ' + e.message, 120, 500, { size: 34, family: F.mono, weight: 800, fill: C.red }); } }; }
      if (r) { const d0 = r.draw, id = s.id;
      r.draw = (g, t) => { g.save(); try { d0(g, t); } catch (e) { g.restore(); g.save(); bgPaper(g); text(g, 'DESIGN DRAW ERROR ' + id + ': ' + e.message, 120, 500, { size: 34, family: F.mono, weight: 800, fill: C.red }); } g.restore(); }; }
    }
    const span = Math.max(1, Math.min(N - i, (r && r.span) || 1));
    if (!r) r = (R[s.type] || R.stock)(i, s);
    acts.push({ t0: t0s(i), t1: t1s(i + span - 1), i0: i, chapter: meta.chapter || '', ...r });
    i += span - 1;
  }
  for (let k = 1; k < acts.length; k++) if (acts[k].dark !== acts[k - 1].dark || S[acts[k].i0].type === 'title' || acts[k].wipe) { WIPES.push([acts[k].t0, acts[k].wipeColor || (acts[k].dark ? C.navy : C.yellow)]); ev(acts[k].t0 - .15, 'whoosh', .7); }

  // docket: Nov 11..23 cells lit when a day is spoken (only chapters flagged docket)
  const docket = { on: !!meta.docket, cells: Array.from({ length: 13 }, (_, k) => 11 + k), lit: [], tBracket: 1e9 };
  if (docket.on) {
    let nov = false;
    S.forEach(s => s.words_t.forEach(([w, t]) => {
      if (/^November/i.test(w)) { nov = true; return; }
      const m = w.match(/^(\d{1,2})(st|nd|rd|th)?[,.]?$/i);
      if (nov && m) { const d = +m[1]; if (d >= 11 && d <= 23 && !docket.lit.find(l => l[0] === d)) docket.lit.push([d, s.start + t, d === 23 ? C.green : C.red]); }
      nov = false;
    }));
    const l23 = docket.lit.find(l => l[0] === 23); if (l23) docket.tBracket = l23[1] + .6;
  }
  let TX = [];
  return { acts, CAPS, EV, SHAKES, FLASH, WIPES, docket, DUR, resetTX: () => { TX = []; }, getTX: () => TX };
}

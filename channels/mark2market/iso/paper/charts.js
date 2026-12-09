// COPY of dossier/charts.js for the Isometric Dossier hybrid (iso/); the pencil-drawn taped chart card. C.cobalt = navy here.
// Data-driven chart exhibits: Data Storytelling grammar (pencil draws every mark, pinned handwritten notes)
// printed on an exhibit sheet that lives in the Halftone Dossier world (flat inks, halftone-filled marks).
// Input is the scene's own `chart` object from scenes_timed.json: {kind, title, x[], y[], unit, decimals, highlight}.
// kinds: 'bar' (vertical), 'hbar' (horizontal), 'line'. (donut: not built, see REUSE.md)
import { C, F, W, H, st, clamp, lerp, seg, eo, eio, back, ei, TAU, halftone, ink, text, measure, pencilStroke, quadPath, ringPath, leaderPath, handText, measureHand, drawPencil, slip } from './engine.js';

const fmt = (v, d = 1) => Number(v).toFixed(d);
// value label by unit: 115.8 '$B' -> $115.8B ; 31.5 '%' -> 31.5% ; 11.9 '×' -> 11.9×
export function fmtValue(v, unit, dec) {
  const d = dec ?? Math.min(2, (String(v).split('.')[1] || '').length);
  const n = Number(v).toFixed(d);
  if (unit === '$B') return '$' + n + 'B'; if (unit === '$T') return '$' + n + 'T'; if (unit === '$M') return '$' + n + 'M';
  if (unit === '$') return '$' + n; if (unit === '%') return n + '%'; if (unit === '×') return n + '×';
  if (unit === '¢' || unit === '¢ per $') return n + '¢';   // (iso copy: cents)
  return n;
}

// layout of one sheet. box = {x,y,w,h,rot(deg)}
export function layoutChart(spec, box) {
  const { x, y, w, h } = box, n = spec.y.length, hbar = spec.kind === 'hbar';
  const lo = spec.kind === 'line' && spec.y.length > 1 ? Math.min(...spec.y) : 0, hiV = Math.max(...spec.y);
  const base = spec.kind === 'line' && lo > 0 ? Math.max(0, lo - (hiV - lo) * .9) : 0;
  const max = base ? hiV + (hiV - base) * .15 : hiV * 1.12, L = { box, n, hbar, max, base, kind: spec.kind };
  L.px0 = x + (hbar ? 330 : 120); L.px1 = x + w - 80; L.py1 = y + h - (hbar ? 120 : 150); L.py0 = y + 190;
  L.marks = spec.y.map((v, i) => {
    if (spec.kind === 'line') {
      const cx = L.px0 + 60 + (L.px1 - L.px0 - 120) * (n === 1 ? .5 : i / (n - 1)), cy = L.py1 - ((v - base) / (max - base)) * (L.py1 - L.py0);
      return { i, v, cx, cy, top: [cx, cy], rect: null };
    }
    if (hbar) {
      const bh = Math.min(120, (L.py1 - L.py0) / n * .6), cy = L.py0 + (L.py1 - L.py0) * (i + .5) / n, len = (v / max) * (L.px1 - L.px0);
      return { i, v, rect: [L.px0, cy - bh / 2, len, bh], top: [L.px0 + len, cy], cx: L.px0 + len / 2, cy };
    }
    const bw = Math.min(210, (L.px1 - L.px0) / n * .56), cx = L.px0 + (L.px1 - L.px0) * (i + .5) / n, hh = (v / max) * (L.py1 - L.py0);
    return { i, v, rect: [cx - bw / 2, L.py1 - hh, bw, hh], top: [cx, L.py1 - hh], cx, cy: L.py1 - hh / 2 };
  });
  return L;
}
// sheet-local -> screen (sheet is rotated about its centre)
export function toWorld(L, p) {
  const { x, y, w, h, rot = 0 } = L.box, cx = x + w / 2, cy = y + h / 2, a = rot * Math.PI / 180, dx = p[0] - cx, dy = p[1] - cy;
  return [cx + dx * Math.cos(a) - dy * Math.sin(a), cy + dx * Math.sin(a) + dy * Math.cos(a)];
}

/**
 * Draw the exhibit. T (times, absolute seconds):
 *  in: sheet slides in (0.5 s), axes: [a,b], bars: [[a,b],...], notes: [{text,lead:'red'|'blue',mark,at:[dx,dy],t0,t1,w?}],
 *  out: optional time the sheet leaves, tag: 'EXHIBIT 4', source: 'NVIDIA RESULTS', pencilOut: time pencil leaves
 * returns {tip, marks(world)}
 */
export function drawChart(g, spec, L, T) {
  const tt = st.t, { x, y, w, h, rot = 0 } = L.box;
  const pin = seg(tt, T.in, T.in + .5), pout = T.out ? seg(tt, T.out, T.out + .4) : 0;
  if (tt < T.in || pout >= 1) return null;
  const cx = x + w / 2, cy = y + h / 2, slide = (1 - eo(pin)) * 700 + ei(pout) * 900;
  g.save(); g.translate(slide, 0);
  g.translate(cx, cy); g.rotate(rot * Math.PI / 180); g.translate(-cx, -cy);
  // sheet: shadow ink offset, card, outline, tape
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.globalAlpha = .9; g.fillRect(x + 12, y + 12, w, h); g.restore();
  g.fillStyle = C.card; g.fillRect(x, y, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(x, y, w, h);
  g.save(); g.globalAlpha = .9; g.fillStyle = C.yellow; for (const [tx, ty, r] of [[x + 70, y - 14, -4], [x + w - 150, y - 12, 5]]) { g.save(); g.translate(tx + 50, ty + 20); g.rotate(r * Math.PI / 180); g.fillRect(-50, -20, 100, 40); g.strokeStyle = C.navy; g.lineWidth = 3; g.strokeRect(-50, -20, 100, 40); g.restore(); } g.restore();
  // printed title block
  { const tt0 = spec.title.toUpperCase(), room = w - 88 - measure(T.tag || 'EXHIBIT', 26, F.mono, 800) - 80; let ts = 38; while (ts > 24 && measure(tt0, ts, F.sans) > room) ts -= 2;   // (iso copy: title fitted beside the tag)
    text(g, tt0, x + 44, y + 74, { size: ts, family: F.sans, fill: C.navy }); }
  const unit = ({ '$B': '$ BILLION', '$T': '$ TRILLION', '$M': '$ MILLION', '$': 'US DOLLARS', '%': 'PERCENT', '×': 'TIMES EARNINGS' }[spec.unit] ?? String(spec.unit || '')).toUpperCase();
  text(g, unit, x + 44, y + 118, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, ls: 2 });
  const tag = T.tag || 'EXHIBIT';
  g.save(); g.fillStyle = C.navy; g.beginPath(); g.roundRect(x + w - 44 - measure(tag, 26, F.mono, 800) - 36, y + 34, measure(tag, 26, F.mono, 800) + 36, 46, 10); g.fill();
  text(g, tag, x + w - 44 - 18, y + 67, { size: 26, family: F.mono, weight: 800, fill: C.cream, align: 'right' }); g.restore();
  text(g, 'SOURCE: ' + (T.source || '').toUpperCase(), x + 44, y + h - 34, { size: 24, family: F.mono, weight: 800, fill: C.graphite });
  // clip decoration of rule under title
  g.fillStyle = C.navy; g.fillRect(x + 44, y + 138, w - 88, 4);

  const tracks = [];     // pencil tracks {t0,t1,pts(local), lead}
  const axes = T.axes, ap = seg(tt, axes[0], axes[1]);
  const gp = (L.hbar ? [[L.px0, L.py0 - 20], [L.px0, L.py1]] : [[L.px0, L.py0 - 20], [L.px0, L.py1]]);
  const aY = pencilPts(gp), aX = pencilPts([[L.px0, L.py1], [L.px1 + 10, L.py1]]);
  const tipA = { tip: null };
  tracks.push({ t0: axes[0], t1: axes[0] + (axes[1] - axes[0]) * .5, pts: aY, lead: 'blue' });
  tracks.push({ t0: axes[0] + (axes[1] - axes[0]) * .5, t1: axes[1], pts: aX, lead: 'blue' });
  pencilStroke(g, aY, { progress: seg(tt, axes[0], axes[0] + (axes[1] - axes[0]) * .5), width: 5, seed: 3 });
  pencilStroke(g, aX, { progress: seg(tt, axes[0] + (axes[1] - axes[0]) * .5, axes[1]), width: 5, seed: 4 });
  // x labels (printed, pop with the axes)
  const lp = back(seg(tt, axes[1] - .1, axes[1] + .3));
  if (lp > 0) {
    spec.x.forEach((lab, i) => {
      const m = L.marks[i]; g.save(); g.globalAlpha = Math.min(1, lp * 2);
      if (L.hbar) text(g, lab.toUpperCase(), L.px0 - 24, m.cy + 11, { size: 30, family: F.mono, weight: 800, fill: C.navy, align: 'right' });
      else text(g, lab.toUpperCase(), m.cx, L.py1 + 56, { size: spec.x.length > 4 ? 22 : 29, family: F.mono, weight: 800, fill: C.navy, align: 'center' });
      g.restore();
    });
    if (L.kind !== 'line') for (let k = 0; k < 2; k++) { /* baseline tick marks */ }
  }
  // marks
  const worldMarks = [];
  L.marks.forEach((m, i) => {
    const [a, b] = T.bars[i], hi = spec.highlight === i, split = a + (b - a) * .6;
    if (spec.kind === 'line') {
      if (i > 0) { const pm = L.marks[i - 1], seg2 = [pm.top, m.top]; tracks.push({ t0: a, t1: split, pts: pencilPts(seg2), lead: hi ? 'red' : 'blue' }); pencilStroke(g, pencilPts(seg2), { progress: seg(tt, a, split), width: 6, seed: 20 + i }); }
      else tracks.push({ t0: a, t1: split, pts: [m.top, [m.top[0] + .1, m.top[1]]], lead: 'blue' });
      const dp = back(seg(tt, split, b)); if (dp > 0) { g.fillStyle = hi ? C.yellow : C.paper; g.strokeStyle = C.navy; g.lineWidth = 5; g.beginPath(); g.arc(m.cx, m.cy, 16 * dp, 0, TAU); g.fill(); g.stroke(); }
    } else {
      const [rx, ry, rw, rh] = m.rect;
      // outline: from bottom-left up, across the top, down the right
      const pts = L.hbar ? [[rx, ry + rh], [rx, ry], [rx + rw, ry], [rx + rw, ry + rh]] : [[rx, ry + rh], [rx, ry], [rx + rw, ry], [rx + rw, ry + rh]];
      const o = pencilPts(pts, 40); tracks.push({ t0: a, t1: split, pts: o, lead: hi ? 'red' : 'blue' });
      const fp = back(seg(tt, split, b), 1.6);
      if (fp > 0) {
        g.save(); g.beginPath(); g.rect(rx, ry, rw, rh); g.clip();
        if (hi) { g.fillStyle = C.yellow; g.globalAlpha = Math.min(1, fp * 3); g.fillRect(rx, ry, rw, rh); g.globalAlpha = 1; }
        halftone(g, { x0: rx - 10, y0: ry - 10, w: rw + 20, h: rh + 20, step: 18, angle: 45, color: C.navy, f: (X, Y) => (L.hbar ? lerp(.9, .5, clamp((X - rx) / rw)) : lerp(.5, .95, clamp((Y - ry) / rh))) * fp * (hi ? .55 : 1), maxK: .6 });
        g.restore();
      }
      pencilStroke(g, o, { progress: seg(tt, a, split), width: 6, seed: 10 + i, color: C.navy });
    }
    // value label, hand written
    const lab = fmtValue(m.v, spec.unit, spec.decimals);
    const lw = measureHand(lab, 66, 700), lx = L.hbar ? m.top[0] + 24 : m.top[0], ly = L.hbar ? m.top[1] + 22 : m.top[1] - 22, la = L.hbar ? 'left' : 'center';
    const wp = seg(tt, split, b + .5);
    if (wp > 0) { const r = handText(g, lab, lx, ly, { size: 66, color: hi ? C.red : C.graphite, progress: wp, align: la }); if (wp < 1) tracks.push({ t0: split, t1: b + .5, tipFn: r.tip, lead: hi ? 'red' : 'blue', pts: null, live: r.tip }); }
    worldMarks.push({ top: toWorld(L, m.top), rect: m.rect, label: lab });
  });
  // pinned notes
  (T.notes || []).forEach((nt, k) => {
    const m = L.marks[nt.mark], np = seg(tt, nt.t0 - .25, nt.t0);
    const size = nt.size || 54, tw = measureHand(nt.text, size, 700), sw = tw + 70, sh = size + 56;
    const sx = m.top[0] + nt.at[0], sy = m.top[1] + nt.at[1];
    const lead = nt.lead || 'blue', col = lead === 'red' ? C.red : C.cobalt;
    if (tt >= nt.t0 - .25) slip(g, sx, sy, sw, sh, { fill: nt.fill || C.card, rot: nt.rot ?? -2, pin: lead === 'red' ? C.red : C.cobalt, p: np });
    const tp = seg(tt, nt.t0, nt.t1); const tr = handText(g, nt.text, sx + 35, sy + sh - 30, { size, color: col, progress: tp, weight: 700 });
    if (tp > 0 && tp < 1) tracks.push({ t0: nt.t0, t1: nt.t1, live: tr.tip, lead });
    // leader from slip to mark, ring around the target
    const ta = nt.t1, tb = nt.t1 + .5, tc = nt.t1 + .5, td = tc + .45;
    const from = [sx + (nt.at[0] > 0 ? 0 : sw) * (nt.side ?? 1) + (nt.at[0] > 0 ? 0 : 0), sy + sh / 2];
    const target = nt.target ? [m.top[0] + nt.target[0], m.top[1] + nt.target[1]] : [m.top[0], m.top[1] - 8];
    const lp2 = leaderPath(nt.from ? [sx + nt.from[0], sy + nt.from[1]] : from, target, nt.bend ?? .2);
    tracks.push({ t0: ta, t1: tb, pts: lp2, lead });
    pencilStroke(g, lp2, { progress: seg(tt, ta, tb), width: 3.4, wobble: .4, passes: 1, color: col });
    const rp = ringPath(target[0], target[1], nt.ring ?? 46, k + 2); tracks.push({ t0: tc, t1: td, pts: rp, lead });
    pencilStroke(g, rp, { progress: seg(tt, tc, td), width: 4.2, wobble: .4, passes: 1, color: col });
  });
  g.restore();

  // the pencil: follows the live track, hovers after, leaves
  let tipW = null, lead = 'blue', lift = .1;
  const tipOf = (tr, p) => tr.live ? tr.live : (tr.pts ? pointAt(tr.pts, p) : null);
  const act = tracks.filter(tr => tt >= tr.t0 - .22).sort((a, b) => a.t0 - b.t0);
  const cur = act[act.length - 1];
  if (cur) {
    const p = clamp((tt - cur.t0) / Math.max(.05, cur.t1 - cur.t0)), prev = act[act.length - 2];
    let tp = tipOf(cur, p) || (cur.pts && cur.pts[0]);
    if (tp) {
      if (tt < cur.t0 && prev) { const pe = prev.live || (prev.pts && prev.pts[prev.pts.length - 1]) || tp, k = eio((tt - (cur.t0 - .22)) / .22); tp = [lerp(pe[0], tp[0], k), lerp(pe[1], tp[1], k)]; lift = .32 * Math.sin(k * Math.PI) + .1; }
      else if (tt > cur.t1) { lift = .12 + .06 * Math.sin((tt - cur.t1) * 5); }
      else lift = .04 + .03 * Math.sin(tt * 26);
      tipW = toWorld(L, tp); tipW[0] += slide; lead = cur.lead || 'blue';
    }
  }
  const penOut = T.pencilOut ? seg(tt, T.pencilOut, T.pencilOut + .45) : 0;
  return { tip: tipW, lead, lift, alpha: 1 - penOut, marks: worldMarks, slide, pencilOut: penOut };
}
function pencilPts(pts, step) { return pts; }
function pointAt(pts, p) { const R = (function (pts) { let tot = 0; const L = [0]; for (let i = 1; i < pts.length; i++) { tot += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); L.push(tot); } return { L, tot }; })(pts); const d = R.tot * p; for (let i = 1; i < pts.length; i++) if (R.L[i] >= d) { const k = (d - R.L[i - 1]) / Math.max(1e-6, R.L[i] - R.L[i - 1]); return [lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)]; } return pts[pts.length - 1]; }
export function drawChartPencil(g, res) { if (res && res.tip && res.alpha > 0) drawPencil(g, { tip: res.tip, lead: res.lead, lift: res.lift, alpha: res.alpha }); }

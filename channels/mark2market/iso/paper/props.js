// COPY of dossier/props.js for the Isometric Dossier hybrid (iso/); imports the iso copy of the engine (C.cobalt = navy).
// Props and the generic faceless character, drawn as flat fill + heavy ink outline with line boil.
import { C, F, W, H, st, clamp, lerp, seg, eo, eio, back, TAU, ink, inkRR, inkEll, inkLine, rrPts, ellPts, halftone, text, measure, mulberry, hash } from './engine.js';

const L7 = 7;
export const DOT = (g, x, y, r, fill = C.paper, stroke = C.navy, lw = 4) => { g.save(); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fillStyle = fill; g.fill(); if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); } g.restore(); };

// ---- the generic faceless figure ("a person", never a likeness). Origin at the feet (x,y), scale s. ----
// pose: walk 0..1 phase (cycles), sit 0..1, armsUp 0..1, tint colours of the suit
export function figure(g, x, y, s = 1, { walk = 0, moving = 0, sit = 0, suit = C.cobalt, tie = C.yellow, dir = 1, nameplate = null, alpha = 1, flip = false, hold = null } = {}) {
  g.save(); g.globalAlpha *= alpha; g.translate(x, y); g.scale(s * (flip ? -1 : 1), s);
  const ph = walk * TAU, sw = Math.sin(ph) * .42 * moving, bob = Math.abs(Math.cos(ph)) * -9 * moving + sit * 0;
  const legH = lerp(200, 88, sit), body = lerp(0, 0, sit);
  g.translate(0, bob);
  // legs
  for (const side of [-1, 1]) {
    g.save(); g.translate(side * 46, -legH); g.rotate(side * sw * (sit ? 0 : 1));
    inkRR(g, -32, 0, 64, legH, 26, { fill: C.navy, lw: L7, amp: 1.6 });
    inkEll(g, side * 6, legH + 4, 52, 22, { fill: C.navy, lw: L7, amp: 1.4 });
    g.restore();
  }
  // torso
  const ty = -legH - 250;
  g.save(); g.translate(0, ty);
  // arms behind torso swing
  for (const side of [-1, 1]) {
    g.save(); g.translate(side * 118, 28); g.rotate(-side * sw * 1.2 + side * .06);
    inkRR(g, -28, 0, 56, 215, 28, { fill: suit, lw: L7, amp: 1.6 });
    DOT(g, 0, 224, 30, C.card, C.navy, 6);
    g.restore();
  }
  inkRR(g, -122, 0, 244, 262, 52, { fill: suit, lw: L7, amp: 1.8 });
  // shirt V + tie
  ink(g, [[-46, 4], [46, 4], [0, 112]], { fill: C.card, lw: 5, amp: 1.2 });
  ink(g, [[-14, 18], [14, 18], [22, 130], [0, 162], [-22, 130]], { fill: tie, lw: 5, amp: 1 });
  // suit halftone shade (right side)
  g.save(); g.beginPath(); g.roundRect(-122, 0, 244, 262, 52); g.clip();
  halftone(g, { x0: 20, y0: 0, w: 110, h: 262, step: 16, angle: 45, color: C.navy, f: (X, Y) => .75 * (X - 20) / 110, maxK: .6 }); g.restore();
  // neck + head (blank)
  g.save(); g.translate(0, -10);
  inkRR(g, -30, -20, 60, 40, 14, { fill: C.card, lw: 6, amp: 1 });
  inkEll(g, 0, -120, 96, 112, { fill: C.card, lw: L7, amp: 2 });
  g.save(); g.beginPath(); g.ellipse(0, -120, 92, 108, 0, 0, TAU); g.clip();
  halftone(g, { x0: 20, y0: -240, w: 90, h: 240, step: 15, angle: 30, color: C.navy, f: (X) => .55 * clamp((X - 18) / 80), maxK: .55 }); g.restore();
  g.restore();
  g.restore();
  g.restore();
}

export function chair(g, x, y, s = 1, { fill = C.cobalt, tilt = 0, alpha = 1 } = {}) {
  g.save(); g.globalAlpha *= alpha; g.translate(x, y); g.rotate(tilt); g.scale(s, s);
  // base star + wheels
  inkLine(g, [[-150, -6], [0, -50], [150, -6]], { lw: 12, amp: 1.5 }); inkLine(g, [[-70, -4], [0, -50], [70, -4]], { lw: 10, amp: 1.5 });
  for (const wx of [-150, -70, 70, 150]) DOT(g, wx, 8, 17, C.card, C.navy, 6);
  inkRR(g, -20, -170, 40, 130, 8, { fill: C.navy, lw: 6, amp: 1 });
  // seat
  inkRR(g, -150, -245, 300, 84, 38, { fill, lw: L7, amp: 1.8 });
  // back
  inkRR(g, -125, -620, 250, 400, 64, { fill, lw: L7, amp: 2 });
  g.save(); g.beginPath(); g.roundRect(-125, -620, 250, 400, 64); g.clip();
  halftone(g, { x0: -125, y0: -620, w: 250, h: 400, step: 17, angle: 45, color: C.navy, f: (X, Y) => .6 * clamp((Y + 620) / 400) * .8 + .15 * clamp((X + 125) / 250), maxK: .6 }); g.restore();
  inkRR(g, -145, -420, 40, 190, 18, { fill, lw: 6, amp: 1.2 }); inkRR(g, 105, -420, 40, 190, 18, { fill, lw: 6, amp: 1.2 });
  g.restore();
}

export function nameplate(g, x, y, w, h, line1, line2, { rot = 0, alpha = 1, dark = false } = {}) {
  g.save(); g.globalAlpha *= alpha; g.translate(x, y); g.rotate(rot * Math.PI / 180);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.beginPath(); g.roundRect(-w / 2 + 8, -h / 2 + 8, w, h, 10); g.fill(); g.restore();
  g.fillStyle = C.card; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 10); g.fill(); g.strokeStyle = C.navy; g.lineWidth = 6; g.stroke();
  const fs = Math.min(h * .38, (w - 40) / (Math.max(line1.length, line2.length * .9) * .62));
  text(g, line1, 0, line2 ? -h * .03 : h * .13, { size: fs, family: F.sans, fill: C.navy, align: 'center' });
  if (line2) text(g, line2, 0, h * .33, { size: fs * .56, family: F.mono, weight: 800, fill: C.cobalt, align: 'center', ls: 2 });
  g.restore();
}

export function rack(g, x, y, w, h, tt, seed = 1, p = 1) {
  if (p <= 0) return;
  g.save(); g.translate(x + w / 2, y + h); g.scale(1, eo(p)); g.translate(-w / 2, -h);
  inkRR(g, 0, 0, w, h, 14, { fill: C.cobalt, lw: L7, amp: 1.6 });
  inkRR(g, 16, 16, w - 32, h - 32, 8, { fill: C.card, lw: 5, amp: 1.2 });
  const n = 8, r = mulberry(seed);
  for (let i = 0; i < n; i++) {
    const yy = 28 + i * ((h - 56) / n);
    inkRR(g, 26, yy, w - 52, (h - 56) / n - 12, 6, { fill: i % 3 === 1 ? C.pale : C.card, lw: 4, amp: .8 });
    const on = Math.floor(tt * 6 + i * 3 + seed * 5) % 5;
    for (let k = 0; k < 3; k++) DOT(g, 42 + k * 24, yy + ((h - 56) / n - 12) / 2, 7, (k + on) % 5 === 0 ? C.red : (k + on) % 3 === 0 ? C.yellow : C.green, C.navy, 2.5);
    for (let k = 0; k < 4; k++) { g.fillStyle = C.navy; g.fillRect(w - 52 - k * 14 - 8, yy + 14, 6, (h - 56) / n - 40); }
  }
  g.restore();
}

export function starburst(g, x, y, r1, r2, n, fill, { rot = 0, lw = 6, amp = 1.8 } = {}) {
  const pts = []; for (let i = 0; i < n * 2; i++) { const a = rot + (i / (n * 2)) * TAU, r = i % 2 ? r1 : r2; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r]); }
  ink(g, pts, { fill, lw, amp });
}

export function clock(g, x, y, r, hMin, mMin, { ring = C.navy } = {}) {
  inkEll(g, x, y, r, r, { fill: C.card, lw: 11, amp: 2.2 });
  inkEll(g, x, y, r * .86, r * .86, { fill: null, lw: 4, amp: 1.5 });
  for (let i = 0; i < 12; i++) { const a = i / 12 * TAU - Math.PI / 2, q = i % 3 === 0; g.strokeStyle = C.navy; g.lineWidth = q ? 9 : 4; g.lineCap = 'round'; g.beginPath(); g.moveTo(x + Math.cos(a) * r * (q ? .66 : .72), y + Math.sin(a) * r * (q ? .66 : .72)); g.lineTo(x + Math.cos(a) * r * .8, y + Math.sin(a) * r * .8); g.stroke(); }
  const ha = (hMin / 720) * TAU - Math.PI / 2, ma = (mMin / 60) * TAU - Math.PI / 2;
  ink(g, [[x, y], [x + Math.cos(ha) * r * .5, y + Math.sin(ha) * r * .5]], { close: false, lw: 18, amp: 1.2 });
  ink(g, [[x, y], [x + Math.cos(ma) * r * .74, y + Math.sin(ma) * r * .74]], { close: false, lw: 11, stroke: C.red, amp: 1.2 });
  DOT(g, x, y, 14, C.yellow, C.navy, 5);
}

export function bell(g, x, y, s, ang) {
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s);
  // profile: crown, shoulder, flared lip (a smooth half-width curve)
  const left = [], right = [], N = 22;
  for (let k = 0; k <= N; k++) { const u = k / N, yy = -80 + u * 215, hw = 26 + 112 * Math.pow(u, 1.55) + 30 * Math.pow(u, 7); left.push([-hw, yy]); right.push([hw, yy]); }
  const prof = left.concat(right.reverse());
  inkRR(g, -14, -170, 28, 90, 10, { fill: C.navy, lw: 6, amp: 1 });
  DOT(g, 0, -172, 24, C.yellow, C.navy, 6);
  ink(g, prof, { fill: C.yellow, lw: 8, amp: 1.8, maxLen: 12 });
  g.save(); g.beginPath(); prof.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.clip();
  halftone(g, { x0: 10, y0: -90, w: 190, h: 240, step: 16, angle: 40, color: C.red, f: (X) => .9 * clamp((X - 0) / 150), maxK: .6 }); g.restore();
  inkRR(g, -176, 128, 352, 26, 12, { fill: C.navy, lw: 6, amp: 1 });
  DOT(g, 0, 190, 28, C.navy, C.navy, 4);
  g.restore();
}

export function building(g, x, y, w, h, fill, win = C.yellow, seed = 1, lit = 1) {
  inkRR(g, x, y, w, h, 4, { fill, lw: 6, amp: 1.4 });
  const r = mulberry(seed);
  for (let yy = y + 24; yy < y + h - 24; yy += 36) for (let xx = x + 18; xx < x + w - 24; xx += 32) { if (r() < .66 * lit) { g.fillStyle = win; g.fillRect(xx, yy, 14, 18); } }
}

export function chip(g, x, y, s = 1, { fill = C.cobalt, label = '' } = {}) {
  g.save(); g.translate(x, y); g.scale(s, s);
  for (let i = -3; i <= 3; i++) for (const [px, py, w2, h2] of [[i * 40 - 7, -150, 14, 36], [i * 40 - 7, 114, 14, 36], [-150, i * 40 - 7, 36, 14], [114, i * 40 - 7, 36, 14]]) { g.fillStyle = C.navy; g.fillRect(px, py, w2, h2); }
  inkRR(g, -120, -120, 240, 240, 26, { fill, lw: 8, amp: 2 });
  inkRR(g, -72, -72, 144, 144, 12, { fill: C.card, lw: 6, amp: 1.5 });
  g.save(); g.beginPath(); g.roundRect(-120, -120, 240, 240, 26); g.clip(); halftone(g, { x0: -120, y0: -120, w: 240, h: 240, step: 16, angle: 45, color: C.navy, f: (X, Y) => .6 * clamp((Y + 120) / 240), maxK: .55 }); g.restore();
  if (label) text(g, label, 0, 16, { size: 44, family: F.mono, weight: 800, fill: C.navy, align: 'center', ls: 2 });
  g.restore();
}

export function wafer(g, x, y, r, tt = 0) {
  inkEll(g, x, y, r, r, { fill: C.card, lw: 9, amp: 1.8 });
  g.save(); g.beginPath(); g.arc(x, y, r - 8, 0, TAU); g.clip();
  const d = r / 6.2, r2 = mulberry(5);
  for (let i = -7; i <= 7; i++) for (let j = -7; j <= 7; j++) { const cx = x + i * d * 1.02, cy = y + j * d * 0.86; if (Math.hypot(cx - x, cy - y) < r - d * .55) { g.fillStyle = (i + j) % 3 === 0 ? C.cobalt : C.pale; g.fillRect(cx - d * .45, cy - d * .38, d * .9, d * .76); g.strokeStyle = C.navy; g.lineWidth = 2.5; g.strokeRect(cx - d * .45, cy - d * .38, d * .9, d * .76); } }
  g.restore();
  inkLine(g, [[x - r * .2, y + r - 10], [x + r * .2, y + r - 10]], { lw: 8 });
}

export function bill(g, x, y, w, h, rot = 0, { fill = C.green, tt = 0 } = {}) {
  g.save(); g.translate(x, y); g.rotate(rot);
  inkRR(g, -w / 2, -h / 2, w, h, 8, { fill, lw: 6, amp: 1.3 });
  inkRR(g, -w / 2 + 12, -h / 2 + 12, w - 24, h - 24, 5, { fill: null, lw: 3, amp: .8 });
  inkEll(g, 0, 0, h * .3, h * .3, { fill: C.card, lw: 4, amp: .8 });
  text(g, '$', 0, h * .13, { size: h * .42, family: F.slab, fill: C.navy, align: 'center' });
  g.restore();
}

export function plate(g, x, y, w, rot = 0) {
  g.save(); g.translate(x, y); g.rotate(rot);
  inkEll(g, 0, 0, w / 2, w * .13, { fill: C.card, lw: 6, amp: 1.2 });
  inkEll(g, 0, -2, w * .3, w * .07, { fill: C.pale, lw: 3.5, amp: .8 });
  g.restore();
}
export function bucket(g, x, y, s) {
  g.save(); g.translate(x, y); g.scale(s, s);
  ink(g, [[-70, -120], [70, -120], [55, 0], [-55, 0]], { fill: C.yellow, lw: 7, amp: 1.5 });
  inkEll(g, 0, -120, 70, 16, { fill: C.pale, lw: 6, amp: 1 });
  inkLine(g, ellPts(0, -120, 76, 90, 20, Math.PI, TAU), { lw: 6 });
  g.restore();
}
export function mop(g, x, y, s, ang) {
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s);
  inkRR(g, -7, -300, 14, 300, 6, { fill: C.card, lw: 6, amp: 1 });
  ink(g, [[-34, 0], [34, 0], [48, 90], [24, 76], [10, 100], [-10, 78], [-26, 96], [-48, 88]], { fill: C.pale, lw: 6, amp: 1.5 });
  g.restore();
}

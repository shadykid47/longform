// Halftone Dossier engine (Canvas 2D) + Data-Storytelling pencil layer.
// Written for this film from the style's STYLE.md; techniques learned from the two demos (halftone grid, stamp ink
// filter idea, boil, dot wipe, pencil + handwriting). Everything is a pure function of time (st.t).
import { clamp, lerp, seg, ss, eio, eo, ei, back, spring, mulberry, hash, vnoise, TAU } from '/core/lib.js';
export { clamp, lerp, seg, ss, eio, eo, ei, back, spring, mulberry, hash, vnoise, TAU };

export const W = 1920, H = 1080;
export const C = {
  paper: '#f0e6cf', card: '#f8f1de', navy: '#14213d', cobalt: '#2f56c8', yellow: '#f4b626',
  red: '#d5342a', green: '#1f9467', cream: '#fbf4e2', graphite: '#2b2f40', pale: '#d9cfb4',
};
export const F = { slab: '"Alfa Slab One"', bagel: '"Bagel Fat One"', mono: '"JetBrains Mono"', sans: '"Archivo Black"', hand: 'Caveat' };
export const st = { t: 0, B: 0, frame: 0 };          // global frame state, set by render()

// ---------------------------------------------------------------- paper + grain
let _paper = null;
export function buildPaper() {
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'), r = mulberry(3);
  const small = document.createElement('canvas'); small.width = 96; small.height = 54;
  const sg = small.getContext('2d'), si = sg.createImageData(96, 54);
  for (let i = 0; i < si.data.length; i += 4) { const v = 238 + r() * 17; si.data[i] = si.data[i + 1] = v; si.data[i + 2] = v - 3; si.data[i + 3] = 255; }
  sg.putImageData(si, 0, 0);
  g.imageSmoothingEnabled = true; g.drawImage(small, 0, 0, W, H);
  const id = g.getImageData(0, 0, W, H), d = id.data;
  for (let i = 0; i < d.length; i += 4) {
    const n = (r() - .5) * 20;
    d[i] = clamp(d[i] + n, 0, 255); d[i + 1] = clamp(d[i + 1] + n, 0, 255); d[i + 2] = clamp(d[i + 2] + n - 5, 0, 255);
  }
  g.putImageData(id, 0, 0);
  for (let k = 0; k < 2600; k++) {                      // fibres
    const x = r() * W, y = r() * H, a = r() * TAU, l = 4 + r() * 16;
    g.strokeStyle = r() < .5 ? 'rgba(120,98,66,.10)' : 'rgba(255,255,255,.22)'; g.lineWidth = .7 + r() * .7;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  const gr = g.createRadialGradient(W / 2, H / 2, 380, W / 2, H / 2, 1180);   // vignette (paper object, not a graphic gradient)
  gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(120,96,70,.42)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(120,98,76,.20)'; g.lineWidth = 3;          // faint centre fold
  g.beginPath(); g.moveTo(W / 2, 0); g.lineTo(W / 2 + 2, H); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 2;
  g.beginPath(); g.moveTo(W / 2 + 4, 0); g.lineTo(W / 2 + 6, H); g.stroke();
  _paper = c; return c;
}
export function paperOver(g) { g.save(); g.globalCompositeOperation = 'multiply'; g.drawImage(_paper, 0, 0); g.restore(); }
export function grain(g, frame) {            // dust on the print, reseeded every 2 frames
  const r = mulberry(1000 + Math.floor(frame / 2));
  g.save();
  g.fillStyle = 'rgba(255,248,235,.72)';
  g.beginPath(); for (let i = 0; i < 420; i++) { const x = r() * W, y = r() * H, s = .6 + r() * 1.6; g.moveTo(x + s, y); g.arc(x, y, s, 0, TAU); } g.fill();
  g.fillStyle = 'rgba(20,33,61,.28)';
  g.beginPath(); for (let i = 0; i < 80; i++) { const x = r() * W, y = r() * H, s = .6 + r() * 1.2; g.moveTo(x + s, y); g.arc(x, y, s, 0, TAU); } g.fill();
  g.restore();
}

// ---------------------------------------------------------------- measurement
const _m = document.createElement('canvas').getContext('2d');
export function measure(str, size, family, weight = 400) { _m.font = `${weight} ${size}px ${family}`; return _m.measureText(str).width; }

// ---------------------------------------------------------------- halftone
// f(x,y) -> 0..1 density. One path of circles, rotated screen, step 16-26 px at 1080p.
export function halftone(g, { x0 = 0, y0 = 0, w = W, h = H, step = 22, angle = 15, color, f, maxK = .62, mul = true, alpha = 1 }) {
  const a = angle * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), n = Math.ceil(Math.hypot(w, h) / step / 2) + 2;
  g.save(); if (mul) g.globalCompositeOperation = 'multiply'; g.fillStyle = color; g.globalAlpha *= alpha;
  g.beginPath();
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const u = i * step, v = j * step, x = x0 + w / 2 + u * ca - v * sa, y = y0 + h / 2 + u * sa + v * ca;
    if (x < x0 - step || x > x0 + w + step || y < y0 - step || y > y0 + h + step) continue;
    const s = clamp(f(x, y)); if (s < .05) continue;
    const r = s * step * maxK; g.moveTo(x + r, y); g.arc(x, y, r, 0, TAU);
  }
  g.fill(); g.restore();
}
export const radial = (cx, cy, R, pw = 1.2) => (x, y) => Math.pow(clamp(1 - Math.hypot(x - cx, y - cy) / R), pw);
export const edgeF = (R = 900, pw = 1.6, k = 1.3) => (x, y) => Math.pow(clamp(Math.hypot((x - W / 2) * 1.0, (y - H / 2) * 1.55) / R - .35), pw) * k;
export const rampY = (y0, y1, a = 0, b = 1) => (x, y) => lerp(a, b, clamp((y - y0) / (y1 - y0)));

// ---------------------------------------------------------------- inked, boiled shapes (characters and props only)
function jit(x, y, amp) {
  const B = st.B;
  return [x + (vnoise(x * .021 + y * .013 + B * 3.7) - .5) * 2 * amp, y + (vnoise(y * .019 - x * .011 + B * 5.3 + 50) - .5) * 2 * amp];
}
export function subdiv(pts, close = true, maxLen = 18) {
  const out = [], n = pts.length;
  for (let i = 0; i < (close ? n : n - 1); i++) {
    const a = pts[i], b = pts[(i + 1) % n], d = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.max(1, Math.ceil(d / maxLen));
    for (let j = 0; j < k; j++) out.push([a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k]);
  }
  if (!close) out.push(pts[n - 1]);
  return out;
}
export function rrPts(x, y, w, h, r, n = 5) {
  r = Math.min(r, w / 2, h / 2); const o = [];
  const arc = (cx, cy, a0) => { for (let i = 0; i <= n; i++) { const a = a0 + (i / n) * Math.PI / 2; o.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } };
  arc(x + w - r, y + r, -Math.PI / 2); arc(x + w - r, y + h - r, 0); arc(x + r, y + h - r, Math.PI / 2); arc(x + r, y + r, Math.PI);
  return o;
}
export function ellPts(cx, cy, rx, ry, n = 36, a0 = 0, a1 = TAU) {
  const o = []; for (let i = 0; i < n; i++) { const a = a0 + (a1 - a0) * i / n; o.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]); } return o;
}
// draw a closed/open polygon with heavy outline, optional flat fill, boil
export function ink(g, pts, { fill = null, stroke = C.navy, lw = 7, amp = 2.2, close = true, boil = true, alpha = 1, maxLen = 18, cap = 'round' } = {}) {
  const sp = subdiv(pts, close, maxLen), P = boil ? sp.map(p => jit(p[0], p[1], amp)) : sp;
  g.save(); g.globalAlpha *= alpha; g.beginPath(); g.moveTo(P[0][0], P[0][1]);
  for (let i = 1; i < P.length; i++) g.lineTo(P[i][0], P[i][1]);
  if (close) g.closePath();
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (stroke && lw > 0) { g.strokeStyle = stroke; g.lineWidth = lw; g.lineJoin = 'round'; g.lineCap = cap; g.stroke(); }
  g.restore();
}
export const inkRR = (g, x, y, w, h, r, o) => ink(g, rrPts(x, y, w, h, r), o);
export const inkEll = (g, cx, cy, rx, ry, o) => ink(g, ellPts(cx, cy, rx, ry, Math.max(24, Math.round((rx + ry) / 5))), o);
export const inkLine = (g, pts, o) => ink(g, pts, { close: false, ...o });

// ---------------------------------------------------------------- text
// per-character headline: pops in per glyph (drop + squash), misregistration shadow multiplied
export function layoutChars(str, size, family, weight = 400, ls = 0) {
  const arr = [...str], xs = []; let tot = 0;
  for (let i = 0; i < arr.length; i++) { xs.push(measure(arr.slice(0, i).join(''), size, family, weight) + ls * i); }
  tot = measure(str, size, family, weight) + ls * (arr.length - 1);
  return { arr, xs, tot, ws: arr.map(c => measure(c, size, family, weight)) };
}
export function popText(g, str, x, y, { size = 150, family = F.slab, weight = 400, fill = C.navy, shadow = C.cobalt, sd = 8, t0 = 0, stagger = .055, dur = .36, from = 70, align = 'left', ls = 0, exit = null, tilt = 0, alpha = 1, stroke = null, sw = 0, tt = st.t } = {}) {
  const L = layoutChars(str, size, family, weight, ls);
  const x0 = align === 'center' ? x - L.tot / 2 : align === 'right' ? x - L.tot : x;
  g.save(); g.font = `${weight} ${size}px ${family}`; g.textBaseline = 'alphabetic'; g.textAlign = 'center';
  if (tilt) { g.translate(x, y); g.rotate(tilt); g.translate(-x, -y); }
  const ex = exit == null ? 0 : seg(tt, exit, exit + .22);
  for (let i = 0; i < L.arr.length; i++) {
    const s = t0 + i * stagger, p = seg(tt, s, s + dur); if (tt < s || L.arr[i] === ' ' || ex >= 1) continue;
    const sc = back(p, 1.9), sq = 1 + .22 * Math.sin(p * Math.PI) * (1 - p), cx = x0 + L.xs[i] + L.ws[i] / 2;
    const dy = from * (1 - eo(p)) + ex * 160, h = size * .3;
    g.save(); g.globalAlpha = alpha * (1 - ex);
    g.translate(cx, y + dy); g.translate(0, -h); g.scale(sc / sq, sc * sq); g.translate(0, h);
    if (shadow) { g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.fillText(L.arr[i], sd, sd); g.restore(); }
    if (stroke) { g.lineWidth = sw; g.strokeStyle = stroke; g.lineJoin = 'round'; g.strokeText(L.arr[i], 0, 0); }
    g.fillStyle = fill; g.fillText(L.arr[i], 0, 0); g.restore();
  }
  g.restore();
  return { x0, w: L.tot, x1: x0 + L.tot, end: t0 + (L.arr.length - 1) * stagger + dur };
}
// simple static-ish text with optional shadow
export function text(g, str, x, y, { size = 40, family = F.sans, weight = 400, fill = C.navy, align = 'left', shadow = null, sd = 5, ls = 0, alpha = 1, stroke = null, sw = 0 } = {}) {
  g.save(); g.font = `${weight} ${size}px ${family}`; g.textAlign = align; g.textBaseline = 'alphabetic'; g.globalAlpha *= alpha;
  if (ls) g.letterSpacing = ls + 'px';
  if (shadow) { g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.fillText(str, x + sd, y + sd); g.restore(); }
  if (stroke) { g.lineWidth = sw; g.strokeStyle = stroke; g.lineJoin = 'round'; g.strokeText(str, x, y); }
  g.fillStyle = fill; g.fillText(str, x, y); g.restore();
}

// halftone-filled glyphs (numerals): flat fill overprinted with a darker halftone clipped to the glyph
const _ht = new Map();
export function htGlyph(str, size, family, { fill, dot, step = 15, angle = 40, k = .64, lo = .25, hi = .95, weight = 400 } = {}) {
  const key = [str, size, family, fill, dot, step, angle, k, lo, hi, weight].join('|');
  if (_ht.has(key)) return _ht.get(key);
  const w = Math.ceil(measure(str, size, family, weight)) + 40, h = Math.ceil(size * 1.3), c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); g.font = `${weight} ${size}px ${family}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const base = size * 1.0;
  g.fillStyle = fill; g.fillText(str, 20, base);
  g.globalCompositeOperation = 'source-atop'; g.fillStyle = dot;
  const a = angle * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), n = Math.ceil(Math.hypot(w, h) / step / 2) + 2;
  g.beginPath();
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const u = i * step, v = j * step, x = w / 2 + u * ca - v * sa, y = h / 2 + u * sa + v * ca;
    if (x < 0 || x > w || y < 0 || y > h) continue;
    const dn = lerp(hi, lo, clamp((y - base * .1) / (base * .95))), r = dn * step * k * .5 * 1.25;   // denser at the bottom (lit from above)
    g.moveTo(x + r, y); g.arc(x, y, r, 0, TAU);
  }
  g.fill();
  const out = { c, w, h, ox: 20, base, adv: measure(str, size, family, weight) };
  if (_ht.size > 300) _ht.clear(); _ht.set(key, out); return out;
}
// one numeral string revealed glyph by glyph; times: array same length as str.length (seconds, absolute) or a function
export function numeral(g, str, cx, cy, { size = 330, family = F.bagel, fill = C.yellow, dot = C.red, shadow = C.cobalt, sd = 10, times = null, t0 = 0, stagger = .08, align = 'center', tt = st.t, tilt = 0, scale = 1, step = 16, outline = C.navy, ow = 7 } = {}) {
  const arr = [...str], xs = arr.map((_, i) => measure(arr.slice(0, i).join(''), size, family)), tot = measure(str, size, family);
  const x0 = align === 'center' ? cx - tot / 2 : align === 'left' ? cx : cx - tot;
  g.save(); g.translate(cx, cy); g.rotate(tilt); g.scale(scale, scale); g.translate(-cx, -cy);
  g.font = `${size}px ${family}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  let lastAppear = -1;
  for (let i = 0; i < arr.length; i++) {
    const s = times ? times[i] : t0 + i * stagger; if (tt < s || arr[i] === ' ') continue; lastAppear = Math.max(lastAppear, s);
    const p = seg(tt, s, s + .34), sc = back(p, 2.2), sq = 1 + .2 * Math.sin(p * Math.PI) * (1 - p);
    const gx = x0 + xs[i], hh = size * .35, gl = htGlyph(arr[i], size, family, { fill, dot, step });
    g.save(); g.translate(gx + measure(arr[i], size, family) / 2, cy + (1 - eo(p)) * 90); g.translate(0, -hh); g.scale(sc / sq, sc * sq); g.translate(0, hh);
    g.translate(-measure(arr[i], size, family) / 2, 0);
    // misregistration shadow
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.fillText(arr[i], sd, sd); g.restore();
    if (outline) { g.lineWidth = ow; g.strokeStyle = outline; g.lineJoin = 'round'; g.strokeText(arr[i], 0, 0); }
    g.drawImage(gl.c, -gl.ox, -gl.base);
    g.restore();
  }
  g.restore();
  return { x0, w: tot, x1: x0 + tot };
}

// ---------------------------------------------------------------- stamps
const _st = new Map();
export function stampImg(str, { size = 150, color = C.red, family = F.sans, padX = 46, padY = 24, border = 11, seed = 5 } = {}) {
  const key = [str, size, color, family, padX, padY, border, seed].join('|'); if (_st.has(key)) return _st.get(key);
  const tw = measure(str, size, family), w = Math.ceil(tw + padX * 2), h = Math.ceil(size * 1.06 + padY * 2), P = 30;
  const c = document.createElement('canvas'); c.width = w + P * 2; c.height = h + P * 2; const g = c.getContext('2d');
  const d = document.createElement('canvas'); d.width = c.width; d.height = c.height; const q = d.getContext('2d');
  q.strokeStyle = color; q.fillStyle = color; q.lineWidth = border; q.lineJoin = 'round';
  const rrp = (x, y, ww, hh, r) => { q.beginPath(); q.roundRect(x, y, ww, hh, r); };
  rrp(P + border / 2, P + border / 2, w - border, h - border, 22); q.stroke();
  q.lineWidth = border * .34; rrp(P + border * 1.9, P + border * 1.9, w - border * 3.8, h - border * 3.8, 12); q.stroke();
  q.font = `${size}px ${family}`; q.textAlign = 'center'; q.textBaseline = 'alphabetic'; q.fillText(str, P + w / 2, P + h / 2 + size * .36);
  // rough edges: displace in slices
  const r = mulberry(seed * 77 + str.length);
  for (let y = 0; y < d.height; y += 3) { const dx = Math.round((vnoise(y * .035 + seed) - .5) * 9 + (r() - .5) * 1.6); g.drawImage(d, 0, y, d.width, 3, dx, y, d.width, 3); }
  g.globalCompositeOperation = 'destination-out';           // mottled ink: pits and starved patches
  for (let i = 0; i < 2600; i++) { g.globalAlpha = .35 + r() * .65; g.beginPath(); g.arc(r() * c.width, r() * c.height, .5 + r() * r() * 3.2, 0, TAU); g.fill(); }
  for (let i = 0; i < 14; i++) { g.globalAlpha = .4; g.beginPath(); g.ellipse(r() * c.width, r() * c.height, 6 + r() * 16, 3 + r() * 8, r() * 3, 0, TAU); g.fill(); }
  const out = { c, w, h, P }; _st.set(key, out); return out;
}
// slam: t0 = moment of contact. returns true if visible
export function stamp(g, str, x, y, rot, t0, o = {}) {
  const tt = st.t; if (tt < t0 - .09) return false;
  const im = stampImg(str, o), p = seg(tt, t0 - .09, t0), after = Math.max(0, tt - t0), bounce = 1 + .05 * Math.sin(after * 30) * Math.exp(-after * 9);
  const s = lerp(2.6, 1, ei(p)) * bounce * (o.scale || 1);
  g.save(); g.globalCompositeOperation = 'multiply'; g.globalAlpha = (p < 1 ? .3 + .7 * p : .93) * (o.alpha ?? 1);
  g.translate(x, y); g.rotate(rot * Math.PI / 180); g.scale(s, s); g.drawImage(im.c, -im.c.width / 2, -im.c.height / 2); g.restore();
  return true;
}

// ---------------------------------------------------------------- caption bar (the subtitle)
// parts: [[text, color?]]; shown from t0 to t1
export function captionBar(g, parts, t0, t1, { y = 985, size = 42, maxW = 1740 } = {}) {
  const tt = st.t; if (tt < t0 || tt > t1 + .1) return null;
  let sz = size; const full = () => parts.reduce((a, [s]) => a + measure(s, sz, F.sans), 0);
  while (full() > maxW - 80 && sz > 28) sz -= 1;
  const w = full(), padX = 36, hgt = sz * 1.95;
  const pin = seg(tt, t0, t0 + .36), pout = seg(tt, t1, t1 + .1);
  g.save(); g.translate(W / 2, y + 44 * (1 - eo(pin)) + 50 * ei(pout)); g.rotate((-1.2 * (1 - pin) - .5 + 0) * Math.PI / 180);
  const s = lerp(.82, 1, back(pin)); g.scale(s, s); g.globalAlpha = Math.min(1, pin * 6) * (1 - pout);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.beginPath(); g.roundRect(-w / 2 - padX + 8, -hgt / 2 + 8, w + padX * 2, hgt, 18); g.fill(); g.restore();
  g.fillStyle = C.navy; g.beginPath(); g.roundRect(-w / 2 - padX, -hgt / 2, w + padX * 2, hgt, 18); g.fill();
  g.font = `${sz}px ${F.sans}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; let x = -w / 2;
  for (const [s2, col] of parts) { g.fillStyle = col || C.cream; g.fillText(s2, x, sz * .36); x += measure(s2, sz, F.sans); }
  g.restore();
  return { x0: W / 2 - w / 2 - padX, x1: W / 2 + w / 2 + padX, y0: y - hgt / 2, y1: y + hgt / 2 };
}

// ---------------------------------------------------------------- dot wipe (coarse grid grows to cover and shrinks back, 0.44 s)
export function dotWipe(g, tc, color, dur = .44) {
  const u = (st.t - tc + dur / 2) / dur; if (u <= 0 || u >= 1) return false;
  g.save(); g.fillStyle = color; g.beginPath();
  for (let y = 0; y <= H + 80; y += 80) for (let x = 0; x <= W + 80; x += 80) {
    const delay = (x / W * .6 + y / H * .4) * .3, p = clamp((u - delay) / .7), r = Math.sin(p * Math.PI) * 66;
    if (r > .5) { g.moveTo(x + r, y); g.arc(x, y, r, 0, TAU); }
  }
  g.fill(); g.restore(); return true;
}
// where in the wipe the scene is fully covered (for scene switching): wipe covers fully around tc

// ---------------------------------------------------------------- pencil layer (Data Storytelling grammar)
const grainC = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), r = mulberry(11), id = g.createImageData(256, 256); for (let i = 0; i < 65536; i++) id.data[i * 4 + 3] = r() < .16 ? 255 * (.35 + r() * .65) : 0; g.putImageData(id, 0, 0); return c; })();
export function resample(pts, step = 3) {
  const out = [pts[0]], L = [0]; let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    const [ax, ay] = pts[i - 1], [bx, by] = pts[i], d = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.ceil(d / step));
    for (let k = 1; k <= n; k++) { acc += d / n; out.push([ax + (bx - ax) * k / n, ay + (by - ay) * k / n]); L.push(acc); }
  }
  return { pts: out, len: L, total: acc };
}
export function pencilStroke(g, pts, o = {}) {
  const { color = C.graphite, width = 4, progress = 1, seed = 1, wobble = .6, passes = 2, alpha = .92, grain: gr = .5 } = o;
  if (progress <= 0 || pts.length < 2) return pts[0];
  const R = resample(pts, 3), n = R.pts.length, end = R.total * clamp(progress);
  const P2 = R.pts.map((p, i) => {
    const a = R.pts[Math.max(0, i - 1)], b = R.pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    const w = (vnoise(R.len[i] * .02 + seed * 13.1) - .5) * 2 * wobble * width;
    return [p[0] - dy / l * w, p[1] + dx / l * w];
  });
  const a0 = g.globalAlpha; g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = color;
  let tip = P2[0];
  for (let pass = 0; pass < passes; pass++) {
    const off = pass ? (hash(seed + pass) - .5) * width * .5 : 0;
    for (let i = 1; i < n; i++) {
      if (R.len[i - 1] > end) break;
      const q = 1 - gr * hash(i * 1.7 + seed * 31 + pass * 7);
      g.globalAlpha = a0 * alpha * q * (pass ? .45 : 1); g.lineWidth = width * (pass ? .6 : 1);
      let [bx, by] = P2[i];
      if (R.len[i] > end) { const [ax, ay] = P2[i - 1], k = (end - R.len[i - 1]) / (R.len[i] - R.len[i - 1]); bx = ax + (bx - ax) * k; by = ay + (by - ay) * k; }
      g.beginPath(); g.moveTo(P2[i - 1][0] + off, P2[i - 1][1] + off); g.lineTo(bx + off, by + off); g.stroke(); tip = [bx, by];
    }
  }
  g.restore(); return tip;
}
export const quadPath = (a, c, b, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, u = 1 - t; return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]; });
export function ringPath(x, y, r, seed = 1, turns = 1.12, a0 = -2.2) {      // an un-closed hand-drawn ring
  const n = 48, out = [];
  for (let i = 0; i <= n; i++) { const t = i / n, a = a0 + t * turns * TAU, rr = r * (1 + .08 * Math.sin(t * 5 + seed) + t * .06); out.push([x + Math.cos(a) * rr * 1.08, y + Math.sin(a) * rr]); }
  return out;
}
export function leaderPath(a, b, bend = .22) { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1]; return quadPath(a, [mx - dy * bend, my + dx * bend], b); }

const _hand = new Map();
function handImg(text, size, color, weight, scale) {
  const key = [text, size, color, weight, scale].join('|'); if (_hand.has(key)) return _hand.get(key);
  const m = document.createElement('canvas').getContext('2d'); m.font = `${weight} ${size * scale}px ${F.hand}`;
  const w = Math.ceil(m.measureText(text).width + size * scale * .6), h = Math.ceil(size * scale * 1.6);
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  g.font = m.font; g.fillStyle = color; g.textBaseline = 'alphabetic';
  let x = size * scale * .3; const R = mulberry(text.length * 97 + size);
  for (const ch of text) { g.save(); g.translate(x, h * .72 + (R() - .5) * size * scale * .05); g.rotate((R() - .5) * .06); g.fillText(ch, 0, 0); g.restore(); x += g.measureText(ch).width; }
  g.globalCompositeOperation = 'destination-out'; g.fillStyle = g.createPattern(grainC, 'repeat'); g.fillRect(0, 0, w, h);
  const r = { c, w: w / scale, h: h / scale, pad: size * .3, base: h * .72 / scale };
  if (_hand.size > 300) _hand.clear(); _hand.set(key, r); return r;
}
export function handText(g, text, x, y, { size = 50, color = C.cobalt, progress = 1, weight = 700, align = 'left', alpha = 1 } = {}) {
  const im = handImg(text, size, color, weight, 1), tw = im.w - im.pad * 2, left = align === 'right' ? x - tw : align === 'center' ? x - tw / 2 : x;
  const X = left - im.pad, Y = y - im.base, pr = clamp(progress);
  if (pr > 0) { g.save(); g.globalAlpha *= alpha; g.beginPath(); g.rect(X, Y, im.pad + tw * pr + (pr >= 1 ? im.pad : 0), im.h); g.clip(); g.drawImage(im.c, X, Y, im.w, im.h); g.restore(); }
  const f = pr * tw, wig = Math.sin(f * .55) * .5 + Math.sin(f * 1.31 + 1) * .3;
  return { tip: [left + f, y - size * (.28 + .22 * wig)], w: tw, left };
}
export function measureHand(text, size = 50, weight = 700) { return measure(text, size, F.hand, weight); }

// the red-blue pencil, tip at (0,0), body along +x; cached bitmap
const _pc = {};
function pencilBitmap(lead) {
  if (_pc[lead]) return _pc[lead];
  const Lg = 18, Lw = 66, Wd = 28, len = 1500, c = document.createElement('canvas'); c.width = len + 120; c.height = 80; const g = c.getContext('2d');
  g.translate(0, 40);
  const cA = lead === 'red' ? C.red : C.cobalt, cB = lead === 'red' ? C.cobalt : C.red;
  g.fillStyle = cA; g.fillRect(Lg + Lw - 2, -Wd / 2, len * .5, Wd); g.fillStyle = cB; g.fillRect(Lg + Lw - 2 + len * .5, -Wd / 2, len, Wd);
  g.fillStyle = 'rgba(255,255,255,.2)'; g.fillRect(Lg + Lw - 2, -Wd / 2 + 3, len * 1.5, 5); g.fillStyle = 'rgba(0,0,0,.2)'; g.fillRect(Lg + Lw - 2, Wd / 2 - 6, len * 1.5, 6);
  g.fillStyle = '#e8c690'; g.beginPath(); g.moveTo(Lg * .9, -3.4); g.lineTo(Lg + Lw, -Wd / 2);
  for (let i = 0; i <= 6; i++) g.lineTo(Lg + Lw + (i % 2 ? 6 : 0), -Wd / 2 + Wd * i / 6); g.lineTo(Lg * .9, 3.4); g.closePath(); g.fill();
  g.fillStyle = lead === 'red' ? '#8c1f1a' : '#1f356e'; g.beginPath(); g.moveTo(0, 0); g.lineTo(Lg, -3.8); g.lineTo(Lg, 3.8); g.closePath(); g.fill();
  g.strokeStyle = C.navy; g.lineWidth = 2.5; g.strokeRect(Lg + Lw - 2, -Wd / 2, len * 1.5, Wd);
  const s = document.createElement('canvas'); s.width = c.width; s.height = c.height; const q = s.getContext('2d');
  q.drawImage(c, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = 'rgba(40,28,10,1)'; q.fillRect(0, 0, s.width, s.height);
  return (_pc[lead] = { body: c, shadow: s });
}
export function drawPencil(g, { tip, lead = 'blue', lift = 0, ang = .62, alpha = 1, scale = 1 }) {
  if (alpha <= 0) return; const bm = pencilBitmap(lead);
  g.save(); g.globalAlpha *= alpha;
  const sh = 5 + lift * 60;
  g.save(); g.translate(tip[0] + sh * .7, tip[1] + sh * .95); g.rotate(ang); g.scale(scale, scale); g.globalAlpha *= .2 - lift * .06; g.filter = `blur(${2 + lift * 8}px)`; g.drawImage(bm.shadow, 0, -40); g.restore();
  g.translate(tip[0], tip[1] - lift * 10); g.rotate(ang); g.scale(scale * (1 + lift * .12), scale * (1 + lift * .12)); g.drawImage(bm.body, 0, -40); g.restore();
}

// sticky note slip with pin
export function slip(g, x, y, w, h, { fill = C.card, rot = -2, pin = C.red, alpha = 1, p = 1 } = {}) {
  if (p <= 0) return;
  g.save(); g.globalAlpha *= alpha; g.translate(x + w / 2, y + h / 2); g.rotate(rot * Math.PI / 180); const s = back(p, 1.8); g.scale(s, s); g.translate(-w / 2, -h / 2);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.globalAlpha *= .85; g.fillRect(8, 8, w, h); g.restore();
  g.fillStyle = fill; g.fillRect(0, 0, w, h); g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(0, 0, w, h);
  g.fillStyle = pin; g.beginPath(); g.arc(w / 2, 4, 11, 0, TAU); g.fill(); g.lineWidth = 3.5; g.stroke(); g.fillStyle = 'rgba(255,255,255,.75)'; g.beginPath(); g.arc(w / 2 - 3.5, 0, 3.4, 0, TAU); g.fill();
  g.restore();
}

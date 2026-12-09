// Screen-space furniture for the Mark2Market "Isometric Dossier" renderer: the iso pins/cards/chips re-skinned with the
// Halftone Dossier's editorial kit (copied from dossier/engine.js + dossier/film.js; dossier/ itself is not touched):
//   labels      JetBrains Mono (caps, heavy), with a paper-colour halo
//   headlines   Alfa Slab One (any text >= 34 px at weight >= 600, header titles)
//   numbers     fat halftone Bagel Fat One numerals with a cobalt misregistration shadow (bigNum, pin numbers)
//   notes       Caveat pencil handwriting (pin notes, pencil annotations) + the drawn red/blue pencil
//   furniture   EXHIBIT n.n yellow tags on header cards, navy SOURCE pills, rubber stamps, the case-file HUD and the navy
//               caption pill with yellow keywords (replaces the iso map-label subtitle)
// Same function names and signatures as the iso ui.js (DESIGN-API.md), so every design keeps working.
// Minimum text size 22 px.
import { clamp, lerp, seg, ss, eo, eio, back, TAU, C30, hatch, tri, haloText, hash } from './engine.js';
import { HUE, INK, PAPER, BG, HALO, C } from './pal.js';

export const W = 1920, H = 1080;
// Font set "Finance Terminal" (picked by Shubham 2026-12-09): Oswald Bold headlines, Manrope ExtraBold numbers,
// Manrope captions, IBM Plex Mono labels, Caveat pencil notes. Variable names kept from the Dossier port (SLAB = headline
// face, BAGEL = number face, SANS = caption face) so designs keep working.
export const MONO = '"M2M Mono"', SLAB = '"M2M Head"', BAGEL = '"M2M Num"', SANS = '"M2M Sans"', HAND = 'Caveat';
export const FONT = MONO;
export const SAFE = { x0: 70, x1: 1850, y0: 110, y1: 900 };   // content band: HUD above, caption pill (y > 930) below

// ---------------------------------------------------------------- font roles
// (size, weight) -> family/weight/tracking. Headlines (>= 34 px, weight >= 600) print in Alfa Slab; everything else in
// JetBrains Mono, whose heavier cut replaces the Jost weights (600 -> 800, 500 -> 600, 400 -> 500) and needs less tracking.
export function role(size, weight = 500, track = 0, font = null) {
  if (font) return { fam: font, w: weight, tr: track };
  if (weight >= 600 && size >= 34) return { fam: SLAB, w: 400, tr: Math.min(track, 1) };
  return { fam: MONO, w: weight >= 600 ? 800 : weight >= 500 ? 600 : 500, tr: track * .35 };
}
const fontOf = (r, size) => `${r.w} ${size}px ${r.fam}`;

// ---------------------------------------------------------------- text registry (window.TEXTS for readcheck)
let TX = null;
export const txStart = () => { TX = []; }, txTake = () => { const o = TX || []; TX = null; return o; };
export const reg = (id, text, x0, y0, x1, y1, pass = false) => { if (TX) TX.push({ id, text, x0, y0, x1, y1, pass }); };

// ---------------------------------------------------------------- night mode (navy ground): film.js sets it per frame
let NIGHT = 0;
export const setNight = n => { NIGHT = n; };
export const isNight = () => NIGHT > .5;
const haloC = () => NIGHT > .5 ? 'rgba(20,33,61,.94)' : HALO;
const inkC = () => NIGHT > .5 ? C.cream : INK;

// ---------------------------------------------------------------- measuring / wrapping
const _m = new OffscreenCanvas(8, 8).getContext('2d');
export function measure(s, size, weight = 500, track = 0, font = null) { const r = role(size, weight, track, font); _m.font = fontOf(r, size); _m.letterSpacing = r.tr + 'px'; return _m.measureText(String(s)).width; }
export function wrap(str, size, maxW, weight = 500, track = 0, font = null) {
  const out = []; let line = '';
  for (const w of String(str).split(/\s+/).filter(Boolean)) { const tr = line ? line + ' ' + w : w; if (measure(tr, size, weight, track, font) > maxW && line) { out.push(line); line = w; } else line = tr; }
  if (line) out.push(line); return out;
}
// largest size from big down to small (step 2) that fits maxW in maxLines
export function fit(str, maxW, maxLines, big, small, weight = 500, track = 0, font = null) {
  for (let s = big; s >= small; s -= 2) { const L = wrap(str, s, maxW, weight, track, font); if (L.length <= maxLines) return { size: s, lines: L }; }
  return { size: small, lines: wrap(str, small, maxW, weight, track, font).slice(0, maxLines) };
}
export function text(g, s, x, y, o = {}) {
  const size = o.size || 26, r = role(size, o.weight || 500, o.track || 0, o.font);
  let color = o.color || INK; if (NIGHT > .5 && o.halo !== false && (color === INK || color === '#5A5F6B')) color = C.cream;
  const w = haloText(g, s, x, y, { font: fontOf(r, size), align: o.align || 'left', base: o.base || 'alphabetic', track: r.tr, color, halo: o.halo, hw: o.hw || 7, haloColor: o.haloColor || haloC() });
  if (o.id !== undefined) { const x0 = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x; reg(o.id, s, x0, y - size, x0 + w, y + size * .25, o.pass); }
  return w;
}
// text revealed by a left-to-right wipe (a in 0..1)
export function wipeText(g, s, x, y, a, o = {}) {
  if (a <= 0) return 0; const size = o.size || 26, weight = o.weight || 500, w = measure(s, size, weight, o.track || 0, o.font), x0 = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
  g.save(); g.beginPath(); g.rect(x0 - 10, y - size * 1.4, (w + 20) * ss(a), size * 2); g.clip(); text(g, s, x, y, { ...o, id: a >= 1 ? o.id : undefined }); g.restore(); return w;
}

// ---------------------------------------------------------------- small iso cube (legend chip)
export function cube(g, x, y, s, c, hatchIt = false) {
  const t3 = tri(HUE[c] || c, .22, .26), P = (u, v, z) => [x + (u - v) * C30 * s, y + ((u + v) * .5 - z) * s];
  const f = (pts, cc) => { g.beginPath(); pts.forEach((p, i) => { const q = P(...p); i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); }); g.closePath(); g.fillStyle = cc; g.fill(); };
  if (hatchIt) { const pts = [[-.5, .5, -.5], [.5, .5, -.5], [.5, -.5, -.5], [.5, -.5, .5], [-.5, -.5, .5], [-.5, .5, .5]].map(p => P(...p)); hatch(g, pts, { fill: '#F6D5CE', color: 'rgba(213,52,42,.95)', sp: 4, lw: 1.2, edge: 1 }); return; }
  f([[-.5, .5, -.5], [.5, .5, -.5], [.5, .5, .5], [-.5, .5, .5]], t3[1]); f([[.5, -.5, -.5], [.5, .5, -.5], [.5, .5, .5], [.5, -.5, .5]], t3[2]); f([[-.5, -.5, .5], [.5, -.5, .5], [.5, .5, .5], [-.5, .5, .5]], t3[0]);
}

// ---------------------------------------------------------------- Dossier chips (copied from dossier/film.js chipTag)
export function chipTag(g, str, x, y, o = {}) {
  const p = o.p ?? 1; if (p <= 0) return null;
  const size = o.size || 24, fam = o.family || MONO, wgt = o.weight || 800;
  _m.font = `${wgt} ${size}px ${fam}`; _m.letterSpacing = '1px';
  const w = _m.measureText(str).width + 40, h = size * 1.7, x0 = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
  g.save(); g.translate(x0 + w / 2, y); g.rotate((o.rot ?? -3) * Math.PI / 180); const s = back(clamp(p), 1.8); g.scale(s, s);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = o.shadow || INK; g.beginPath(); g.roundRect(-w / 2 + 6, -h / 2 + 6, w, h, 10); g.fill(); g.restore();
  g.fillStyle = o.fill || C.yellow; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 10); g.fill(); g.strokeStyle = INK; g.lineWidth = 4; g.stroke();
  g.font = `${wgt} ${size}px ${fam}`; g.letterSpacing = '1px'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = o.color || INK; g.fillText(str, 0, size * .36);
  g.restore();
  if (p >= 1) reg('chip:' + str + x, str, x0, y - h / 2, x0 + w, y + h / 2);
  return [x0, y - h / 2, x0 + w, y + h / 2];
}
// EXHIBIT numbering: film.js sets the current exhibit label per live act (e.g. "EXHIBIT 4.2"); header cards wear it.
let EXH = null;
export const setExhibit = s => { EXH = s; };

// ---------------------------------------------------------------- cards, chips, stamps
export function card(g, x, y, w, h, a, o = {}) {           // Dossier card: card paper, navy rule, cobalt offset shadow
  if (a <= 0) return; const r = eo(seg(a, 0, .4));
  g.save(); g.beginPath(); g.rect(x - 6, y - 6, (w + 20) * r, h + 20); g.clip();
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = 'rgba(20,33,61,.9)'; g.beginPath(); g.roundRect(x + 7, y + 7, w, h, o.r ?? 8); g.fill(); g.restore();
  g.beginPath(); g.roundRect(x, y, w, h, o.r ?? 8); g.fillStyle = o.fill || C.card; g.fill();
  if (o.dash) g.setLineDash(o.dash); g.strokeStyle = INK; g.lineWidth = o.lw || 3.5; g.stroke(); g.restore();
}
export function srcChip(g, x, y, str, a, o = {}) {      // navy "● SOURCE: <TEXT>" pill (Dossier srcChip); returns its box
  if (a <= 0 || !str) return null;
  const lab = (o.label || 'SOURCE') + ': ', ts = Math.max(22, o.size || 22), maxW = o.maxW || 760, F = `800 ${ts}px ${MONO}`;
  _m.font = F; _m.letterSpacing = '0.5px';
  let s = String(str).toUpperCase(); while (_m.measureText(lab + s).width > maxW - 56 && s.length > 8) s = s.slice(0, -2).trimEnd() + '…';
  const tw = _m.measureText(lab + s).width, w = tw + 58, h = 40, X = o.align === 'right' ? x - w : o.align === 'center' ? x - w / 2 : x;
  const r = back(seg(a, 0, .45), 1.7);
  const night = NIGHT > .5;
  g.save(); g.globalAlpha *= clamp(a * 3); g.translate(X, y + h / 2); g.scale(r, r);
  g.beginPath(); g.roundRect(0, -h / 2, w, h, h / 2); g.fillStyle = night ? C.card : INK; g.fill();
  g.beginPath(); g.arc(22, 0, 7, 0, TAU); g.fillStyle = C.yellow; g.fill();
  g.fillStyle = night ? INK : C.cream; g.textBaseline = 'middle'; g.font = F; g.letterSpacing = '0.5px'; g.fillText(lab + s, 38, 2);
  g.restore();
  if (a >= 1) reg('src:' + s + x + ',' + y, lab + s, X, y, X + w, y + h);
  return [X, y, X + w, y + h];
}
// ---- rubber stamp (Dossier stampImg: double border, rough edges, mottled ink), multiplied onto the print
const _st = new Map();
function rnd32(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function vn(x) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return lerp(hash(i), hash(i + 1), u); }
function stampImg(str, size, color) {
  const key = str + '|' + size + '|' + color; if (_st.has(key)) return _st.get(key);
  _m.font = `${size}px ${SANS}`; _m.letterSpacing = '2px';
  const padX = size * .55, padY = size * .32, border = Math.max(3, size * .13), tw = _m.measureText(str).width, w = Math.ceil(tw + padX * 2), h = Math.ceil(size * 1.06 + padY * 2), P = 14;
  const d = new OffscreenCanvas(w + P * 2, h + P * 2), q = d.getContext('2d');
  q.strokeStyle = color; q.fillStyle = color; q.lineWidth = border; q.lineJoin = 'round';
  q.beginPath(); q.roundRect(P + border / 2, P + border / 2, w - border, h - border, size * .28); q.stroke();
  q.lineWidth = border * .4; q.beginPath(); q.roundRect(P + border * 1.9, P + border * 1.9, w - border * 3.8, h - border * 3.8, size * .15); q.stroke();
  q.font = `${size}px ${SANS}`; q.letterSpacing = '2px'; q.textAlign = 'center'; q.textBaseline = 'alphabetic'; q.fillText(str, P + w / 2, P + h / 2 + size * .36);
  const c = new OffscreenCanvas(d.width, d.height), g = c.getContext('2d'), r = rnd32(str.length * 77 + size);
  for (let y = 0; y < d.height; y += 2) { const dx = Math.round((vn(y * .05 + 3) - .5) * 4 + (r() - .5) * 1.2); g.drawImage(d, 0, y, d.width, 2, dx, y, d.width, 2); }
  g.globalCompositeOperation = 'destination-out';
  for (let i = 0; i < w * h / 26; i++) { g.globalAlpha = .3 + r() * .6; g.beginPath(); g.arc(r() * c.width, r() * c.height, .4 + r() * r() * 2.2, 0, TAU); g.fill(); }
  const out = { c, w, h, P }; _st.set(key, out); return out;
}
// stamp(g, x, y, str, a, {align, size, fill}): (x, y) = left-centre (right-centre with align 'right'). Slams in over a.
export function stamp(g, x, y, str, a, o = {}) {
  if (a <= 0) return 0; const size = Math.max(22, o.size || 24), col = o.fill && o.fill !== INK ? o.fill : C.red, im = stampImg(str, size, col);
  const p = seg(a, 0, .22), after = Math.max(0, a - .22), s = lerp(2.4, 1, p * p) * (1 + .05 * Math.sin(after * 40) * Math.exp(-after * 12));
  const X = o.align === 'right' ? x - im.w : x, rot = (o.rot ?? -4) * Math.PI / 180;
  g.save(); if (NIGHT <= .5) g.globalCompositeOperation = 'multiply'; g.globalAlpha *= (p < 1 ? .3 + .7 * p : .95);
  g.translate(X + im.w / 2, y); g.rotate(rot); g.scale(s, s); g.drawImage(im.c, -im.c.width / 2, -im.c.height / 2); g.restore();
  if (a >= 1) reg('stamp:' + str + x, str, X, y - im.h / 2, X + im.w, y + im.h / 2);
  return im.w;
}
export function keyRow(g, x, y, c, str, a, o = {}) {   // legend row: cube + text
  if (a <= 0) return; g.save(); g.globalAlpha *= ss(seg(a, 0, .5));
  cube(g, x + 12, y, 13 * back(seg(a, 0, .4), 2.2), c, o.hatch);
  g.beginPath(); g.rect(x + 30, y - 22, 760 * ss(seg(a, .15, .8)), 44); g.clip();
  text(g, str, x + 36, y + 8, { size: o.size || 23, weight: 500, halo: false, id: a >= 1 ? 'key:' + str : undefined }); g.restore();
}
// header card: Alfa Slab title (caps), optional sub line, optional stamp + source pill, EXHIBIT tag on the top edge.
// Returns its height.
export function header(g, x, y, o, a) {
  if (a <= 0) return 0;
  const maxW = o.maxW || 620, tf = fit(String(o.title || '').toUpperCase(), maxW - 60, 2, 30, 22, 400, .5, SLAB);
  const T = s => { _m.font = `400 ${tf.size}px ${SLAB}`; _m.letterSpacing = '0.5px'; return _m.measureText(s).width; };
  const sub = o.sub ? fit(o.sub, maxW - 56, 2, 24, 22, 400) : null;
  let w = Math.max(...tf.lines.map(T)) + 56;
  if (sub) w = Math.max(w, ...sub.lines.map(L => measure(L, sub.size, 400)).map(v => v + 56));
  if (o.source) w = Math.max(w, Math.min(maxW, measure('SOURCE: ' + String(o.source).toUpperCase(), 22, 600) + 116));
  w = Math.min(maxW, Math.max(w, o.minW || 0));
  let h = 26 + tf.lines.length * (tf.size + 12) + (sub ? sub.lines.length * (sub.size + 8) + 6 : 0) + (o.stamp ? 50 : 0) + (o.source ? 54 : 0) + 14;
  if (o.extraH) h += o.extraH;
  card(g, x, y, w, h, seg(a, 0, .5));
  const ex = o.exhibit ?? EXH;
  if (ex) chipTag(g, ex, x + 18, y - 4, { p: seg(a, .1, .45), size: 22, align: 'left', rot: -3 });
  let yy = y + 26 + tf.size;
  tf.lines.forEach((L, k) => {
    const aa = seg(a, .04 + k * .06, .44 + k * .06); if (aa <= 0) { yy += tf.size + 12; return; }
    g.save(); g.beginPath(); g.rect(x + 18, yy - tf.size * 1.3, (T(L) + 20) * ss(aa), tf.size * 1.8); g.clip();
    g.font = `400 ${tf.size}px ${SLAB}`; g.letterSpacing = '0.5px'; g.textBaseline = 'alphabetic';
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = 'rgba(20,33,61,.3)'; g.fillText(L, x + 28 + 2.5, yy + 2.5); g.restore();
    g.fillStyle = INK; g.fillText(L, x + 28, yy); g.restore();
    if (aa >= 1) reg('hdr:' + L, L, x + 28, yy - tf.size, x + 28 + T(L), yy + 4);
    yy += tf.size + 12;
  });
  if (sub) { yy += 2; sub.lines.forEach(L => { g.save(); g.globalAlpha *= ss(seg(a, .35, .7)); text(g, L, x + 28, yy + sub.size * .1, { size: sub.size, weight: 400, halo: false, color: INK, id: a >= .7 ? 'sub:' + L : undefined }); g.restore(); yy += sub.size + 8; }); }
  if (o.stamp) { stamp(g, x + 28, yy + 20, o.stamp, seg(a, .45, .8)); yy += 50; }
  if (o.source) srcChip(g, x + 26, yy + 2, o.source, seg(a, .5, .9), { maxW: w - 40 });
  return h;
}

// ---------------------------------------------------------------- halftone Bagel numerals (dossier/engine.js htGlyph)
const _ht = new Map();
function htGlyph(str, size, fill, dot, step) {
  const key = [str, size, fill, dot, step].join('|'); if (_ht.has(key)) return _ht.get(key);
  _m.font = `400 ${size}px ${BAGEL}`; _m.letterSpacing = '0px';
  const adv = _m.measureText(str).width, w = Math.ceil(adv) + 40, h = Math.ceil(size * 1.3), c = new OffscreenCanvas(w, h), g = c.getContext('2d');
  g.font = `400 ${size}px ${BAGEL}`; g.textBaseline = 'alphabetic'; const base = size * 1.0;
  g.fillStyle = fill; g.fillText(str, 20, base);
  g.globalCompositeOperation = 'source-atop'; g.fillStyle = dot;
  const an = 40 * Math.PI / 180, ca = Math.cos(an), sa = Math.sin(an), n = Math.ceil(Math.hypot(w, h) / step / 2) + 2;
  g.beginPath();
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const u = i * step, v = j * step, x = w / 2 + u * ca - v * sa, y = h / 2 + u * sa + v * ca;
    if (x < 0 || x > w || y < 0 || y > h) continue;
    const dn = lerp(.95, .25, clamp((y - base * .1) / (base * .95))), r = dn * step * .64 * .5 * 1.25;
    g.moveTo(x + r, y); g.arc(x, y, r, 0, TAU);
  }
  g.fill();
  const out = { c, w, h, ox: 20, base, adv }; if (_ht.size > 400) _ht.clear(); _ht.set(key, out); return out;
}
export function measureNum(str, size) { const tm = String(str).match(/^([~≈]\s*)(.+)$/); if (tm && size < 200) { _m.font = `${size * .8}px ${SANS}`; _m.letterSpacing = '0px'; const tw = _m.measureText('~').width + size * .04; return tw + measureNum(tm[2], size); } _m.font = `400 ${size}px ${BAGEL}`; _m.letterSpacing = '0px'; return _m.measureText(String(str)).width; }
// draw a numeral string: navy outline, cobalt multiply shadow, halftone fill. (x, y) = baseline at align.
export function numeral(g, str, x, y, size, o = {}) {
  // Bagel's thin "~" turns to dots under the halftone at pin sizes: print it in Archivo Black, then the figure
  const tm = String(str).match(/^([~≈]\s*)(.+)$/);
  if (tm && size < 200) {
    const ts = size * .8; _m.font = `${ts}px ${SANS}`; _m.letterSpacing = '0px'; const tw = _m.measureText('~').width + size * .04, rw = measureNum(tm[2], size), tot = tw + rw;
    const x0 = o.align === 'center' ? x - tot / 2 : o.align === 'right' ? x - tot : x;
    g.save(); g.font = `${ts}px ${SANS}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.letterSpacing = '0px'; g.fillStyle = INK; g.fillText('~', x0, y - size * .12); g.restore();
    numeral(g, tm[2], x0 + tw, y, size, { ...o, align: 'left' }); return tot;
  }
  const neg = o.tone === 'loss' || /^[−-]/.test(String(str));
  const fill = o.fill || (neg ? C.red : C.yellow), dot = o.dot || (neg ? INK : C.red), step = Math.max(6, Math.round(size / 9));
  const gl = htGlyph(String(str), size, fill, dot, step), w = gl.adv, x0 = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
  const sd = Math.max(3, size * .045);
  g.save(); g.font = `400 ${size}px ${BAGEL}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.letterSpacing = '0px';
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = INK; g.fillText(str, x0 + sd, y + sd); g.restore();
  g.lineWidth = Math.max(3, size * .045); g.strokeStyle = INK; g.lineJoin = 'round'; g.strokeText(str, x0, y);
  g.drawImage(gl.c, x0 - gl.ox, y - gl.base);
  g.restore();
  return w;
}
// big number (Bagel halftone) with a squash-and-stretch pop on landing (a 0..1)
export function bigNum(g, x, y, str, a, o = {}) {
  if (a <= 0) return null; const size = o.size || 120, al = o.align || 'left';
  const p = back(seg(a, 0, .35), 2.0), w = measureNum(str, size);
  const tone = o.color && (o.color === HUE.loss || o.color === C.red) ? 'loss' : null;
  g.save(); const ax = al === 'center' ? x : al === 'right' ? x - w / 2 : x + w / 2;
  g.translate(ax, y - size * .35); g.scale(p, p); g.translate(-ax, -(y - size * .35));
  numeral(g, str, x, y, size, { align: al, tone });
  g.restore();
  if (a >= 1) { const x0 = al === 'center' ? x - w / 2 : al === 'right' ? x - w : x; reg('num:' + str, str, x0, y - size * .8, x0 + w, y + size * .1); }
  return w;
}

// ---------------------------------------------------------------- Caveat pencil notes + the drawn pencil (dossier/engine.js)
const _hand = new Map();
function handImg(str, size, color) {
  const key = [str, size, color].join('|'); if (_hand.has(key)) return _hand.get(key);
  _m.font = `700 ${size}px ${HAND}`; _m.letterSpacing = '0px';
  const w = Math.ceil(_m.measureText(str).width + size * .6), h = Math.ceil(size * 1.6), c = new OffscreenCanvas(w, h), g = c.getContext('2d');
  g.font = _m.font; g.fillStyle = color; g.textBaseline = 'alphabetic';
  let x = size * .3; const R = rnd32(str.length * 97 + size);
  for (const ch of str) { g.save(); g.translate(x, h * .72 + (R() - .5) * size * .05); g.rotate((R() - .5) * .06); g.fillText(ch, 0, 0); g.restore(); x += g.measureText(ch).width; }
  g.globalCompositeOperation = 'destination-out'; const r2 = rnd32(11);
  for (let i = 0; i < w * h / 9; i++) { g.globalAlpha = .25 + r2() * .5; g.fillRect(r2() * w, r2() * h, 1, 1); }
  const out = { c, w, h, pad: size * .3, base: h * .72 }; if (_hand.size > 300) _hand.clear(); _hand.set(key, out); return out;
}
export function measureHand(str, size = 34) { _m.font = `700 ${size}px ${HAND}`; _m.letterSpacing = '0px'; return _m.measureText(str).width; }
// handwriting revealed left to right; returns {tip, w}
export function handText(g, str, x, y, o = {}) {
  const size = Math.max(30, o.size || 36), color = o.color || INK, im = handImg(str, size, color), tw = im.w - im.pad * 2;
  const left = o.align === 'right' ? x - tw : o.align === 'center' ? x - tw / 2 : x, pr = clamp(o.progress ?? 1);
  if (pr > 0) { g.save(); g.beginPath(); g.rect(left - im.pad, y - im.base, im.pad + tw * pr + (pr >= 1 ? im.pad : 0), im.h); g.clip(); g.drawImage(im.c, left - im.pad, y - im.base); g.restore(); }
  if (pr >= 1 && o.id !== undefined) reg(o.id, str, left, y - size * .8, left + tw, y + size * .25);
  const f = pr * tw; return { tip: [left + f, y - size * (.28 + .22 * Math.sin(f * .5))], w: tw, left };
}
// pencil stroke along a screen polyline, drawn to `progress`; returns the tip
export function pencilStroke(g, pts, o = {}) {
  const pr = clamp(o.progress ?? 1); if (pr <= 0 || pts.length < 2) return pts[0];
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const end = L[L.length - 1] * pr, wd = o.width || 4;
  g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = o.color || C.red; let tip = pts[0];
  for (let pass = 0; pass < 2; pass++) {
    g.globalAlpha = (pass ? .4 : .9) * (o.alpha ?? 1); g.lineWidth = wd * (pass ? .6 : 1); const off = pass ? wd * .25 : 0;
    g.beginPath(); g.moveTo(pts[0][0] + off, pts[0][1] + off);
    for (let i = 1; i < pts.length; i++) {
      if (L[i - 1] > end) break; let [bx, by] = pts[i];
      if (L[i] > end) { const k = (end - L[i - 1]) / (L[i] - L[i - 1]); bx = lerp(pts[i - 1][0], bx, k); by = lerp(pts[i - 1][1], by, k); }
      g.lineTo(bx + off, by + off); tip = [bx, by];
    }
    g.stroke();
  }
  g.restore(); return tip;
}
export function ringPath(x, y, r, seed = 1, turns = 1.12, a0 = -2.2) {
  const n = 48, out = [];
  for (let i = 0; i <= n; i++) { const t = i / n, a = a0 + t * turns * TAU, rr = r * (1 + .08 * Math.sin(t * 5 + seed) + t * .06); out.push([x + Math.cos(a) * rr * 1.08, y + Math.sin(a) * rr]); }
  return out;
}
let _pc = null;
function pencilBitmap() {
  if (_pc) return _pc;
  const Lg = 18, Lw = 66, Wd = 28, len = 900, c = new OffscreenCanvas(len + 120, 80), g = c.getContext('2d');
  g.translate(0, 40);
  g.fillStyle = C.red; g.fillRect(Lg + Lw - 2, -Wd / 2, len * .5, Wd); g.fillStyle = INK; g.fillRect(Lg + Lw - 2 + len * .5, -Wd / 2, len, Wd);
  g.fillStyle = 'rgba(255,255,255,.2)'; g.fillRect(Lg + Lw - 2, -Wd / 2 + 3, len * 1.5, 5); g.fillStyle = 'rgba(0,0,0,.2)'; g.fillRect(Lg + Lw - 2, Wd / 2 - 6, len * 1.5, 6);
  g.fillStyle = '#e8c690'; g.beginPath(); g.moveTo(Lg * .9, -3.4); g.lineTo(Lg + Lw, -Wd / 2);
  for (let i = 0; i <= 6; i++) g.lineTo(Lg + Lw + (i % 2 ? 6 : 0), -Wd / 2 + Wd * i / 6); g.lineTo(Lg * .9, 3.4); g.closePath(); g.fill();
  g.fillStyle = '#8c1f1a'; g.beginPath(); g.moveTo(0, 0); g.lineTo(Lg, -3.8); g.lineTo(Lg, 3.8); g.closePath(); g.fill();
  g.strokeStyle = INK; g.lineWidth = 2.5; g.strokeRect(Lg + Lw - 2, -Wd / 2, len * 1.5, Wd);
  return (_pc = c);
}
// the red/blue pencil, tip at `tip`, lifting away (lift 0..1) as it finishes
export function drawPencil(g, tip, o = {}) {
  const al = o.alpha ?? 1; if (al <= 0) return; const bm = pencilBitmap(), lift = o.lift || 0, ang = o.ang ?? .62, sc = o.scale || .8;
  g.save(); g.globalAlpha *= al;
  g.save(); g.translate(tip[0] + 6 + lift * 40, tip[1] + 8 + lift * 50); g.rotate(ang); g.scale(sc, sc); g.globalAlpha *= .16; g.fillStyle = '#2a1c0a'; g.fillRect(84, -14, 1350, 28); g.restore();
  g.translate(tip[0], tip[1] - lift * 12); g.rotate(ang); g.scale(sc, sc); g.drawImage(bm, 0, -40); g.restore();
}
// a pencil annotation: hand ring around (cx, cy) radius r, then a Caveat note at (nx, ny), with the pencil drawing it.
// times: t0 ring start; note follows. Returns nothing. Text must come from the scene JSON or the narration.
export function pencilNote(g, t, t0, o) {
  if (t < t0) return;
  const ringD = .55, a1 = seg(t, t0, t0 + ringD), nt = t0 + ringD + .05, noteD = Math.max(.5, (o.note || '').length * .045), a2 = seg(t, nt, nt + noteD);
  let tip = null;
  if (o.r) tip = pencilStroke(g, ringPath(o.cx, o.cy, o.r, o.seed || 1), { progress: a1, color: o.color || C.red, width: 4.5 });
  if (o.note && t >= nt) { const h = handText(g, o.note, o.nx, o.ny, { size: o.size || 38, color: o.noteColor || INK, progress: a2, align: o.align, id: 'note:' + o.note }); tip = h.tip; }
  const lift = seg(t, nt + noteD + .05, nt + noteD + .55), out = seg(t, nt + noteD + .3, nt + noteD + .8);
  if (tip && out < 1) drawPencil(g, tip, { lift, alpha: 1 - out });
}

// label pin (dot -> leader up -> rule -> mono caps title / Bagel number / Caveat note). Anchor in screen px. Returns text box.
export function pinAt(g, ax, ay, o = {}) {
  const a = o.a ?? 1; if (a <= 0) return null;
  const up = o.up ?? 120, dir = o.dir ?? 1, len = o.len ?? 56, ink = inkC();
  const s1 = eo(seg(a, 0, .18)), s2 = eo(seg(a, .12, .42)), s3 = eo(seg(a, .36, .55)), s4 = seg(a, .45, 1);
  g.save(); g.globalAlpha *= o.fade ?? 1; g.strokeStyle = ink; g.lineWidth = 3; g.lineCap = 'round';
  if (s2 > 0) { g.beginPath(); g.moveTo(ax, ay); g.lineTo(ax, ay - up * s2); if (s3 > 0) g.lineTo(ax + dir * len * s3, ay - up); g.stroke(); }
  const R = 8 * back(s1, 2.2); g.beginPath(); g.arc(ax, ay, Math.max(0, R), 0, TAU); g.fillStyle = C.card; g.fill(); g.stroke();
  g.beginPath(); g.arc(ax, ay, Math.max(0, R * .45), 0, TAU); g.fillStyle = o.dot ? (HUE[o.dot] || o.dot) : C.red; g.fill();
  let box = null;
  if (s4 > 0) {
    const tx = ax + dir * (len + 12), ty = ay - up, al = dir > 0 ? 'left' : 'right', ts = Math.max(22, o.ts || 24), ns = o.ns || 46;
    const lines = o.lines || (o.title ? [o.title] : []);
    let yy = ty - 10 - (lines.length - 1) * (ts + 6), wmax = 0;
    for (const L of lines) { wmax = Math.max(wmax, wipeText(g, L, tx, yy, s4, { size: ts, weight: 600, track: 3, align: al, id: 'pin:' + L })); yy += ts + 6; }
    if (o.num) {
      const nw = measureNum(o.num, ns), x0 = al === 'left' ? tx : tx - nw, pa = back(seg(s4, 0, .5), 2);
      if (pa > 0) { g.save(); g.translate(x0 + nw / 2, ty + ns * .55); g.scale(pa, pa); g.translate(-(x0 + nw / 2), -(ty + ns * .55)); numeral(g, o.num, tx, ty + ns * .92 + 4, ns, { align: al, tone: o.dot === 'loss' ? 'loss' : null }); g.restore(); }
      if (s4 >= 1) reg('pinnum:' + o.num, o.num, x0, ty + 4, x0 + nw, ty + ns + 8);
      wmax = Math.max(wmax, nw);
    }
    if (o.note) {
      const f = o.noteLines || [o.note], hs = Math.max(32, Math.round((o.noteSize || 24) * 1.4)); let y2 = ty + (o.num ? ns + 8 : 0) + hs * .95;
      for (const L of f) { const hw = handText(g, L, tx, y2, { size: hs, align: al, progress: seg(s4, .3, 1), color: NIGHT > .5 ? C.yellow : INK, id: 'pinnote:' + L }); wmax = Math.max(wmax, hw.w); y2 += hs * .95; }
    }
    box = [dir > 0 ? tx : tx - wmax, ty - 10 - lines.length * (ts + 6), dir > 0 ? tx + wmax : tx, ty + (o.num ? ns + 8 : 0)];
  }
  g.restore();
  return box;
}
// leader from an anchor to a screen point (line leads, then a dot)
export function leader(g, ax, ay, bx, by, a, o = {}) {
  if (a <= 0) return; const f = eo(clamp(a)), ink = inkC();
  g.save(); g.strokeStyle = ink; g.lineWidth = o.lw || 3; if (o.dash) g.setLineDash(o.dash);
  g.beginPath(); g.moveTo(ax, ay); if (o.elbow) { const mx = bx; g.lineTo(lerp(ax, mx, Math.min(1, f * 2)), ay); if (f > .5) g.lineTo(mx, lerp(ay, by, (f - .5) * 2)); } else g.lineTo(lerp(ax, bx, f), lerp(ay, by, f)); g.stroke(); g.setLineDash([]);
  g.beginPath(); g.arc(ax, ay, 7 * back(seg(a, 0, .3), 2), 0, TAU); g.fillStyle = C.card; g.fill(); g.stroke(); g.beginPath(); g.arc(ax, ay, 3, 0, TAU); g.fillStyle = C.red; g.fill(); g.restore();
}

// ---------------------------------------------------------------- caption pill (Dossier captionBar) and case-file HUD
// parts: [[text, colour|null]], keywords (numbers, $, %, proper nouns) in yellow. a = in, fade = out.
export function subtitle(g, parts, a, fade) {
  if (a <= 0 || fade <= 0) return;
  if (typeof parts === 'string') parts = [[parts, null]];
  let sz = 40; const full = () => { _m.font = `${sz}px ${SANS}`; _m.letterSpacing = '0px'; return parts.reduce((s, [p]) => s + _m.measureText(p).width, 0); };
  while (full() > 1640 && sz > 30) sz -= 1;
  const w = full(), padX = 34, hh = sz * 1.9, y = 985;
  const pin = eo(seg(a, 0, .7)), out = 1 - fade;
  g.save(); g.translate(W / 2, y + 30 * (1 - pin) + 30 * out); g.rotate((-.5 - 1 * (1 - pin)) * Math.PI / 180);
  const s = lerp(.86, 1, back(seg(a, 0, 1))); g.scale(s, s); g.globalAlpha *= Math.min(1, a * 5) * fade;
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = INK; g.beginPath(); g.roundRect(-w / 2 - padX + 7, -hh / 2 + 7, w + padX * 2, hh, 16); g.fill(); g.restore();
  g.fillStyle = INK; g.beginPath(); g.roundRect(-w / 2 - padX, -hh / 2, w + padX * 2, hh, 16); g.fill();
  if (NIGHT > .5) { g.strokeStyle = 'rgba(251,244,226,.6)'; g.lineWidth = 2; g.stroke(); }
  g.font = `${sz}px ${SANS}`; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; let x = -w / 2;
  for (const [p, col] of parts) { g.fillStyle = col || C.cream; g.fillText(p, x, sz * .36); x += g.measureText(p).width; }
  g.restore();
  reg('sub', parts.map(p => p[0]).join(''), W / 2 - w / 2 - padX, y - hh / 2, W / 2 + w / 2 + padX, y + hh / 2, true);
}
// HUD: navy file chip "CASE FILE: <TITLE>" + yellow chapter chip (top left), blinking REC dot + brand (top right).
// Colours flip on night scenes, as in the Dossier.
export function hud(g, t, o = {}) {
  const a = ss(seg(t, .2, .8)); if (a <= 0) return;
  const night = NIGHT > .5, ink = night ? C.cream : INK, F = `800 23px ${MONO}`;
  g.save(); g.globalAlpha = a; g.font = F; g.letterSpacing = '1px'; g.textBaseline = 'alphabetic';
  const brand = 'MARK TO MARKET', bw = g.measureText(brand).width, bx0 = W - 60 - bw - 46;
  const s1 = o.file || 'CASE FILE', w1 = g.measureText(s1).width + 36;
  g.fillStyle = night ? C.cream : INK; g.beginPath(); g.roundRect(60, 44, w1, 44, 9); g.fill();
  g.fillStyle = night ? INK : C.cream; g.fillText(s1, 78, 74);
  const no = String(o.no ?? '').padStart(2, '0');
  let ch = (o.section ? o.section + ': ' : 'CH ' + no + ': ') + (o.chapter || '');
  const room = bx0 - 40 - (60 + w1 + 14) - 36; while (g.measureText(ch).width > room && ch.length > 8) ch = ch.slice(0, -2).trimEnd() + '…';
  const w2 = g.measureText(ch).width + 36, x2 = 60 + w1 + 14;
  g.fillStyle = C.yellow; g.beginPath(); g.roundRect(x2, 44, w2, 44, 9); g.fill(); g.strokeStyle = INK; g.lineWidth = 3; g.stroke();
  g.fillStyle = INK; g.fillText(ch, x2 + 18, 74);
  g.fillStyle = ink; g.textAlign = 'right'; g.fillText(brand, W - 60, 74);
  if (Math.floor(t * 1.6) % 2 === 0) { g.fillStyle = C.red; g.beginPath(); g.arc(W - 60 - bw - 26, 66, 10, 0, TAU); g.fill(); }
  g.restore();
  reg('hud', s1 + ' ' + ch, 60, 44, x2 + w2, 88, true);
}

// ---------------------------------------------------------------- chapter title card (flat, camera-facing, readable)
// Cream paper card with tape, navy Oswald caps lines rising in at tl[k] (yellow offset shadow), red pencil underline,
// chapter chip on the top edge. o: { t0, tl: [line times], chip: '', cy: 430, out: 0..1 (leaves upward as out -> 1) }.
export function titleCard(g, t, str, o = {}) {
  const t0 = o.t0 ?? 0, cx = 960, cy = (o.cy ?? 430) - 700 * eio(clamp(o.out ?? 0));
  const big = fit(String(str).toUpperCase(), 1380, 2, 132, 72, 700, 1, SLAB);
  const fs = big.size, lh = fs * 1.02, tw = Math.max(...big.lines.map(l => measure(l, fs, 700, 1, SLAB)));
  const tl = big.lines.map((_, k) => (o.tl && o.tl[k] != null) ? o.tl[k] : t0 + .45 + k * .22);
  const cw = tw + 120, chh = big.lines.length * lh + 96, a = seg(t, t0 + .1, t0 + .45);
  if (a <= 0 || cy < -300) return;
  g.save(); g.translate(cx, cy); g.rotate(-1.2 * Math.PI / 180); const sc = lerp(.92, 1, back(a, 1.6)); g.scale(sc, sc); g.globalAlpha *= clamp(a * 2.5);
  g.fillStyle = 'rgba(0,0,0,.28)'; g.beginPath(); g.roundRect(-cw / 2 + 12, -chh / 2 + 14, cw, chh, 10); g.fill();
  g.fillStyle = '#f8f1de'; g.beginPath(); g.roundRect(-cw / 2, -chh / 2, cw, chh, 10); g.fill(); g.strokeStyle = INK; g.lineWidth = 5; g.stroke();
  g.fillStyle = 'rgba(244,182,38,.85)'; [[-cw / 2 + 30, -chh / 2 - 8, -8], [cw / 2 - 130, -chh / 2 - 8, 6]].forEach(([x, y, r]) => { g.save(); g.translate(x + 50, y + 10); g.rotate(r * Math.PI / 180); g.fillRect(-50, -12, 100, 24); g.restore(); });
  const yTop = -chh / 2 + 48 + fs * .8;
  big.lines.forEach((Ln, k) => {
    const e = eo(seg(t, tl[k], tl[k] + .35)); if (e <= 0) return;
    const y = yTop + k * lh;
    g.save(); g.beginPath(); g.rect(-cw / 2, y - fs * .95, cw, fs * 1.15); g.clip();
    g.font = `700 ${fs}px ${SLAB}`; g.letterSpacing = '1px'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.fillStyle = '#f4b626'; g.fillText(Ln, 5, y + (1 - e) * fs * .9 + 5);
    g.fillStyle = INK; g.fillText(Ln, 0, y + (1 - e) * fs * .9);
    g.restore();
    if (e >= 1) reg('title' + k, Ln, cx - tw / 2, cy + y - fs, cx + tw / 2, cy + y);
  });
  const tEnd = tl[tl.length - 1], ul = seg(t, tEnd + .35, tEnd + .85);
  if (ul > 0) { const uw = Math.min(tw, 900), yU = yTop + (big.lines.length - 1) * lh + fs * .2; pencilStroke(g, [[-uw / 2, yU], [-uw / 2 + uw * ul, yU + 3]], { color: '#d5342a', width: 7 }); }
  g.restore();
  if (o.chip) chipTag(g, o.chip, cx - cw / 2 + 40, cy - chh / 2 - 6, { p: seg(t, t0 + .35, t0 + .7), size: 24, align: 'left', rot: -3 });
}

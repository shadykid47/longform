// Fallen Crowns look: an inked parchment campaign map. Style primitives only; a film's direction lives in its own file.
// Palette (docs/channel-branding.md): parchment #E8D9B5, iron-gall ink #2B2118, oxblood #7A1F1F, tarnished gold #A8843A.
// Nothing here is shared with the Mark2Market dossier renderer (policy: each channel keeps its own visual system).
import { LAND, LAKES, RIVERS } from './data/geo.js';

// Vertical Shorts: page query v=1 renders a 1080x1920 canvas (channels/fallen-crowns/short_build.py); no v=1 = the 16:9 film, unchanged.
export const VERT = new URLSearchParams(location.search).get('v') === '1';
export const W = VERT ? 1080 : 1920, H = VERT ? 1920 : 1080, TAU = Math.PI * 2;
export const UI = VERT ? 1.4 : 1;   // map-label and mark scale: a phone screen is small
// Channel design overrides from the dashboard (channels/fallen-crowns/brand/design.json -> design.gen.json, written by
// pipeline/design.py). Missing file or no overrides: the palette below stays as it is.
const DESIGN = await fetch(new URL('./design.gen.json', import.meta.url)).then(r => r.ok ? r.json() : {}).catch(() => ({}));
const OVR = (DESIGN && DESIGN.palette) || {};
const rgbOf = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(',');
export const C = {
  paper: '#E8D9B5', land: '#EADBB8', sea: '#D3C7A2', ink: '#2B2118', ox: '#7A1F1F', gold: '#A8843A',
  inkA: a => `rgba(${rgbOf(C.ink)},${a})`, oxA: a => `rgba(${rgbOf(C.ox)},${a})`, goldA: a => `rgba(${rgbOf(C.gold)},${a})`, paperA: a => `rgba(${rgbOf(C.paper)},${a})`,
};
for (const k of ['paper', 'land', 'sea', 'ink', 'ox', 'gold']) if (/^#[0-9a-f]{6}$/i.test(OVR[k] || '')) C[k] = OVR[k];
export const F = { cinzel: '"Cinzel"', fell: '"IM Fell English"' };

// ---------- maths ----------
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const ease = u => u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
export const eo = u => 1 - Math.pow(1 - u, 3);
const hash = (x, y = 0) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const vnoise = (x, y) => {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return lerp(lerp(hash(xi, yi), hash(xi + 1, yi), u), lerp(hash(xi, yi + 1), hash(xi + 1, yi + 1), u), v);
};
const fbm = (x, y) => vnoise(x, y) * .5 + vnoise(x * 2.1, y * 2.1) * .3 + vnoise(x * 4.3, y * 4.3) * .2;

// ---------- projection + camera ----------
// equirectangular, standard parallel 42°N; world units = px at zoom 1 (about 65° of longitude across the frame)
const K = 40, CL = Math.cos(42 * Math.PI / 180);
export const P = (lon, lat) => [lon * CL * K, -lat * K];
export const cam = { x: 0, y: 0, z: 1 };
export function setCam(lon, lat, z) { const [x, y] = P(lon, lat); cam.x = x; cam.y = y; cam.z = z; }
export const S = ([wx, wy]) => [(wx - cam.x) * cam.z + W / 2, (wy - cam.y) * cam.z + H / 2];
export const LL = (lon, lat) => S(P(lon, lat));
// camera path: keys [t, lon, lat, zoom]; eased between keys, log-space zoom, plus a slow drift so it never stops dead
export function camAt(keys, t) {
  let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
  const a = keys[i], b = keys[i + 1], u = ease(seg(t, a[0], b[0]));
  const drift = 1 + .006 * Math.sin(t * .21) + .0035 * t;
  setCam(lerp(a[1], b[1], u), lerp(a[2], b[2], u), Math.exp(lerp(Math.log(a[3]), Math.log(b[3]), u)) * drift);
}

// ---------- geography (pre-jittered once so the ink line wobbles like a hand-drawn coast) ----------
const prep = rings => rings.map((r, k) => {
  const pts = r.map(([lo, la], i) => { const [x, y] = P(lo, la); return [x + (hash(i, k) - .5) * .9, y + (hash(k, i) - .5) * .9]; });
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of pts) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return { pts, bb: [x0, y0, x1, y1] };
});
const GL = prep(LAND), GK = prep(LAKES), GR = prep(RIVERS);
const visible = r => { const [a, b] = S([r.bb[0], r.bb[1]]), [c, d] = S([r.bb[2], r.bb[3]]); return c > -60 && a < W + 60 && d > -60 && b < H + 60; };
function trace(g, pts, close = true) { g.beginPath(); pts.forEach((p, i) => { const [x, y] = S(p); i ? g.lineTo(x, y) : g.moveTo(x, y); }); if (close) g.closePath(); }

// paper: a low-res stain field in world space (moves with the map) + fine fibres in screen space
let STAIN, FIBRE;
export function buildPaper() {
  STAIN = document.createElement('canvas'); STAIN.width = 900; STAIN.height = 520;
  const s = STAIN.getContext('2d'), im = s.createImageData(900, 520);
  for (let y = 0; y < 520; y++) for (let x = 0; x < 900; x++) {
    const n = fbm(x / 70, y / 70), m = fbm(x / 18 + 40, y / 18), k = (y * 900 + x) * 4;
    const dark = clamp((n - .45) * 1.6) * .55 + clamp((m - .62) * 3) * .25;
    im.data[k] = 120; im.data[k + 1] = 84; im.data[k + 2] = 40; im.data[k + 3] = dark * 120;
  }
  s.putImageData(im, 0, 0);
  FIBRE = document.createElement('canvas'); FIBRE.width = W; FIBRE.height = H;
  const f = FIBRE.getContext('2d'), fi = f.createImageData(W, H);
  for (let i = 0; i < W * H; i++) { const v = hash(i % W, (i / W) | 0); fi.data[i * 4] = fi.data[i * 4 + 1] = fi.data[i * 4 + 2] = v > .5 ? 255 : 30; fi.data[i * 4 + 3] = Math.abs(v - .5) * 22; }
  f.putImageData(fi, 0, 0);
  f.globalAlpha = .07; f.strokeStyle = '#5a4020'; f.lineWidth = 1;
  for (let i = 0; i < 900; i++) { const x = hash(i, 3) * W, y = hash(i, 7) * H, a = hash(i, 9) * TAU, l = 6 + hash(i, 11) * 22; f.beginPath(); f.moveTo(x, y); f.quadraticCurveTo(x + Math.cos(a + .6) * l * .5, y + Math.sin(a + .6) * l * .5, x + Math.cos(a) * l, y + Math.sin(a) * l); f.stroke(); }
}

// the base map: sea, water-lining (concentric coast strokes, the old engraved-chart way), land, lakes, rivers
export function drawBase(g) {
  g.fillStyle = C.sea; g.fillRect(0, 0, W, H);
  const land = GL.filter(visible), lakes = GK.filter(visible);
  g.lineJoin = 'round'; g.lineCap = 'round';
  for (const [w, a] of [[34, .1], [24, .14], [15, .19], [8, .26]]) {
    g.strokeStyle = C.inkA(a); g.lineWidth = w; for (const r of land) { trace(g, r.pts); g.stroke(); }
    g.strokeStyle = C.sea; g.lineWidth = w - 2.2; for (const r of land) { trace(g, r.pts); g.stroke(); }
  }
  g.fillStyle = C.land; for (const r of land) { trace(g, r.pts); g.fill(); }
  // stains over everything printed so far
  const [a, b] = S(P(-15, 75)), [c, d] = S(P(150, 5));
  g.drawImage(STAIN, a, b, c - a, d - b);
  for (const r of lakes) { g.fillStyle = C.sea; trace(g, r.pts); g.fill(); g.strokeStyle = C.inkA(.75); g.lineWidth = 1.4; g.stroke(); g.strokeStyle = C.inkA(.12); g.lineWidth = 6; g.stroke(); }
  g.strokeStyle = C.inkA(.9); g.lineWidth = 2.2; for (const r of land) { trace(g, r.pts); g.stroke(); }
  g.strokeStyle = C.inkA(.42); g.lineWidth = clamp(.8 * Math.sqrt(cam.z), .7, 1.6);
  for (const r of GR) if (visible(r)) { trace(g, r.pts, false); g.stroke(); }
}

// ---------- terrain symbols (sized in screen px, slightly larger when close) ----------
const along = (line, step) => { const out = []; for (let i = 0; i < line.length - 1; i++) { const [a, b] = [line[i], line[i + 1]], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / step)); for (let k = 0; k < n; k++) out.push([lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n)]); } out.push(line[line.length - 1]); return out; };
export function mountains(g, ranges, alpha = 1) {
  const s = clamp(13 * Math.sqrt(cam.z), 9, 28);
  g.save(); g.globalAlpha = alpha; g.lineJoin = 'round';
  ranges.forEach((line, ri) => along(line, 1.1).forEach(([lo, la], i) => {
    const j = hash(i, ri), [x, y] = LL(lo + (j - .5) * .8, la + (hash(ri, i) - .5) * .6), h = s * (.8 + j * .6), w = s * (1 + j * .3);
    if (x < -40 || x > W + 40 || y < -40 || y > H + 40) return;
    g.fillStyle = C.land; g.beginPath(); g.moveTo(x - w, y); g.lineTo(x - w * .1, y - h); g.lineTo(x + w, y); g.closePath(); g.fill();
    g.strokeStyle = C.inkA(.8); g.lineWidth = 1.3; g.beginPath(); g.moveTo(x - w, y); g.lineTo(x - w * .1, y - h); g.lineTo(x + w, y); g.stroke();
    g.lineWidth = .9; g.strokeStyle = C.inkA(.5); for (let k = 1; k < 4; k++) { const u = k / 4; g.beginPath(); g.moveTo(x - w * .1 + (w * 1.1) * u * .5, y - h + h * u * .5); g.lineTo(x - w * .1 + w * 1.1 * u * .55, y - h * .05); g.stroke(); }
  }));
  g.restore();
}
export function trees(g, box, n, alpha = 1) {
  const s = clamp(5 * Math.sqrt(cam.z), 4, 12);
  g.save(); g.globalAlpha = alpha; g.strokeStyle = C.inkA(.55); g.lineWidth = 1;
  for (let i = 0; i < n; i++) {
    const lo = lerp(box[0], box[2], hash(i, 41)), la = lerp(box[1], box[3], hash(i, 43)), [x, y] = LL(lo, la);
    if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue;
    g.beginPath(); g.moveTo(x, y + s * .6); g.lineTo(x, y - s); g.moveTo(x - s * .55, y); g.lineTo(x, y - s); g.lineTo(x + s * .55, y); g.moveTo(x - s * .4, y - s * .45); g.lineTo(x, y - s * 1.05); g.lineTo(x + s * .4, y - s * .45); g.stroke();
  }
  g.restore();
}
export function stipple(g, poly, n, alpha = 1) {
  const r = clamp(1.1 * Math.sqrt(cam.z), .9, 2.2); g.save(); g.globalAlpha = alpha; g.fillStyle = C.inkA(.45);
  g.beginPath(); poly.forEach(([lo, la], i) => { const [x, y] = LL(lo, la); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.closePath(); g.clip();
  const xs = poly.map(p => p[0]), ys = poly.map(p => p[1]);
  for (let i = 0; i < n; i++) { const [x, y] = LL(lerp(Math.min(...xs), Math.max(...xs), hash(i, 5)), lerp(Math.min(...ys), Math.max(...ys), hash(i, 6))); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
  g.restore();
}

// ---------- territory: oxblood wash + diagonal hatching, revealed as ink spreading from a point ----------
const WOB = new Map();
function wobble(poly) { // subdivide every edge (~0.4°) and push it sideways with smooth noise: a hand-drawn frontier
  const key = JSON.stringify(poly[0]) + poly.length; if (WOB.has(key)) return WOB.get(key);
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / .4)), dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    for (let k = 0; k < n; k++) { const x = lerp(a[0], b[0], k / n), y = lerp(a[1], b[1], k / n), d = (fbm(x * .35, y * .35) - .5) * 1.6; out.push([x - dy / l * d, y + dx / l * d]); }
  }
  WOB.set(key, out); return out;
}
const TONES = { ox: [122, 31, 31], ink: [43, 33, 24], gold: [150, 112, 40], teal: [44, 92, 96], green: [70, 92, 48] };
export function territory(g, poly0, p, origin, { alpha = 1, edge = true, hatch = true, tone = 'ox', exact = false } = {}) {
  const [tr, tg, tb] = TONES[tone] || TONES.ox, TA = a => `rgba(${tr},${tg},${tb},${a})`;
  if (p <= 0 || alpha <= 0) return;
  const poly = exact ? poly0 : wobble(poly0);   // exact: real survey geometry (OpenHistoricalMap, Natural Earth), no hand-drawn wobble
  const path = () => { g.beginPath(); poly.forEach(([lo, la], i) => { const [x, y] = LL(lo, la); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.closePath(); };
  const blot = () => { // irregular spreading ink blot
    const [ox, oy] = LL(...origin), R = p * 2600 * Math.max(.6, cam.z); g.beginPath();
    for (let k = 0; k <= 72; k++) { const a = k / 72 * TAU, rr = R * (1 + .16 * (vnoise(Math.cos(a) * 2 + 9, Math.sin(a) * 2 + p * 3) - .5)); k ? g.lineTo(ox + Math.cos(a) * rr, oy + Math.sin(a) * rr) : g.moveTo(ox + Math.cos(a) * rr, oy + Math.sin(a) * rr); }
    g.clip();
  };
  g.save(); g.globalAlpha = alpha; if (p < 1) blot();
  path(); g.fillStyle = TA(.07); g.fill(); g.save(); g.clip();
  g.strokeStyle = TA(.26); g.lineWidth = 34; g.lineJoin = 'round'; path(); g.stroke();   // the colourist's border band, inside only
  g.strokeStyle = TA(.16); g.lineWidth = 14; path(); g.stroke();
  if (hatch) { g.strokeStyle = TA(.16); g.lineWidth = 1; g.beginPath(); for (let x = -H; x < W; x += 12) { g.moveTo(x, H); g.lineTo(x + H, 0); } g.stroke(); }
  g.restore();
  if (edge) { path(); g.strokeStyle = TA(.95); g.lineWidth = 2.2; g.stroke(); }
  g.restore();
}

// ---------- lines that draw on ----------
const catmull = (pts, n = 14) => {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
    for (let k = 0; k < n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t; out.push([0, 1].map(d => .5 * (2 * p1[d] + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t2 + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t3))); }
  }
  out.push(pts[pts.length - 1]); return out;
};
const partial = (pts, p) => { // first p (0..1) of a polyline by length
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const tgt = L[L.length - 1] * p, out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { if (L[i] <= tgt) out.push(pts[i]); else { const u = (tgt - L[i - 1]) / (L[i] - L[i - 1] || 1); out.push([lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u)]); break; } }
  return out;
};
// campaign arrow: tapered oxblood ribbon with an ink edge and a barbed head; route is [[lon,lat],...]
export function arrow(g, route, p, { w0 = 3, w1 = 15, alpha = 1, color = C.ox } = {}) {
  if (p <= 0) return null;
  const pts = partial(catmull(route.map(([lo, la]) => LL(lo, la))), clamp(p));
  if (pts.length < 2) return null;
  const n = pts.length, sc = clamp(Math.sqrt(cam.z), .7, 1.6) * (VERT ? 1.5 : 1), L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
    const w = lerp(w0, w1, Math.pow(i / (n - 1), .8)) * sc / 2, nx = -dy / l * w, ny = dx / l * w;
    L.push([pts[i][0] + nx, pts[i][1] + ny]); R.push([pts[i][0] - nx, pts[i][1] - ny]);
  }
  const [hx, hy] = pts[n - 1], [px, py] = pts[Math.max(0, n - 4)], ang = Math.atan2(hy - py, hx - px), hl = 30 * sc, hw = 19 * sc;
  g.save(); g.globalAlpha = alpha; g.beginPath();
  L.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y));
  g.lineTo(hx + Math.cos(ang + Math.PI / 2) * hw - Math.cos(ang) * 4, hy + Math.sin(ang + Math.PI / 2) * hw - Math.sin(ang) * 4);
  g.lineTo(hx + Math.cos(ang) * hl, hy + Math.sin(ang) * hl);
  g.lineTo(hx - Math.cos(ang + Math.PI / 2) * hw - Math.cos(ang) * 4, hy - Math.sin(ang + Math.PI / 2) * hw - Math.sin(ang) * 4);
  R.reverse().forEach(([x, y]) => g.lineTo(x, y)); g.closePath();
  g.fillStyle = color; g.globalAlpha = alpha * .92; g.fill(); g.globalAlpha = alpha; g.strokeStyle = C.ink; g.lineWidth = 1.4; g.lineJoin = 'round'; g.stroke();
  g.restore();
  return { x: hx, y: hy, ang };
}
// dashed ink line (retreats, frontiers) drawing on
export function dashed(g, route, p, { color = C.inkA(.85), width = 2.2, dash = [10, 8], head = false, smooth = true } = {}) {
  if (p <= 0) return;
  const raw = route.map(([lo, la]) => LL(lo, la)), pts = partial(smooth ? catmull(raw) : raw, clamp(p));
  g.save(); g.strokeStyle = color; g.lineWidth = width * clamp(Math.sqrt(cam.z), .8, 1.5) * UI; g.setLineDash(dash); g.lineCap = 'round';
  g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.setLineDash([]);
  if (head && pts.length > 2) { const [hx, hy] = pts[pts.length - 1], [px, py] = pts[pts.length - 3], a = Math.atan2(hy - py, hx - px); g.beginPath(); g.moveTo(hx - Math.cos(a - .5) * 16, hy - Math.sin(a - .5) * 16); g.lineTo(hx, hy); g.lineTo(hx - Math.cos(a + .5) * 16, hy - Math.sin(a + .5) * 16); g.stroke(); }
  g.restore();
}

// an army: three horse-tail standards (tug) on poles, riding at the head of an arrow
export function army(g, x, y, ang, alpha = 1, t = 0) {
  g.save(); g.globalAlpha = alpha; g.translate(x, y); g.scale(1.5, 1.5);
  const back = [-Math.cos(ang), -Math.sin(ang)];
  [[0, 0], [14, -13], [14, 13]].forEach(([u, v], k) => {
    const bob = Math.sin(t * 9 + k * 2) * 1.5, bx = back[0] * (26 + u) - back[1] * v, by = back[1] * (26 + u) + back[0] * v + bob;
    g.strokeStyle = C.ink; g.lineWidth = 2; g.beginPath(); g.moveTo(bx, by + 10); g.lineTo(bx, by - 18); g.stroke();
    g.fillStyle = C.ox; g.beginPath(); g.moveTo(bx, by - 18); g.quadraticCurveTo(bx + back[0] * 14, by - 10, bx + back[0] * 10 + Math.sin(t * 6 + k) * 2, by - 2); g.lineTo(bx, by - 8); g.closePath(); g.fill(); g.strokeStyle = C.ink; g.lineWidth = 1; g.stroke();
    g.fillStyle = C.gold; g.beginPath(); g.arc(bx, by - 19, 2.6, 0, TAU); g.fill();
  });
  g.restore();
}

// ---------- marks ----------
export function city(g, lon, lat, name, alpha, { side = 1, size = 22, italic = false } = {}) {
  if (alpha <= 0) return; const [x, y] = LL(lon, lat);
  g.save(); g.globalAlpha = alpha;
  g.fillStyle = C.land; g.strokeStyle = C.ink; g.lineWidth = 2; g.beginPath(); g.arc(x, y, 8, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = C.ink; g.beginPath(); g.arc(x, y, 3.2, 0, TAU); g.fill();
  label(g, name, x + side * 17 * UI, y + 9 * UI, { size, align: side > 0 ? 'left' : 'right', family: italic ? F.fell : F.cinzel, italic, alpha: 1 });
  g.restore();
}
export function ring(g, lon, lat, p, r = 34) { // an inked circle drawn around a place
  if (p <= 0) return; const [x, y] = LL(lon, lat);
  g.save(); g.strokeStyle = C.ox; g.lineWidth = 3; g.lineCap = 'round'; g.beginPath(); g.arc(x, y, r * UI, -2.1, -2.1 + TAU * 1.08 * eo(clamp(p))); g.stroke(); g.restore();
}
export function swords(g, lon, lat, p, caption) { // crossed sabres: a battle
  if (p <= 0) return; const [x, y] = LL(lon, lat), s = 36 * UI * back(clamp(p * 1.6));
  g.save(); g.translate(x, y); g.lineCap = 'round';
  for (const d of [-1, 1]) { g.save(); g.rotate(d * .75); g.strokeStyle = C.ink; g.lineWidth = 4.5; g.beginPath(); g.moveTo(0, s); g.quadraticCurveTo(d * s * .18, 0, 0, -s); g.stroke(); g.strokeStyle = C.gold; g.lineWidth = 3; g.beginPath(); g.moveTo(-s * .32, s * .55); g.lineTo(s * .32, s * .55); g.stroke(); g.restore(); }
  g.restore();
  if (caption) label(g, caption, x, y + 66 * UI, { size: 27, family: F.fell, italic: true, align: 'center', alpha: clamp((p - .4) * 2), fill: C.ox });
}
const back = u => { const c = 1.7; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); };

// type: Cinzel for names of powers and places, IM Fell for notes; letter-spaced, never outlined
export function label(g, s, x, y, { size = 24, family = F.cinzel, weight = 600, italic = false, align = 'left', fill = C.ink, alpha = 1, ls = 0, rot = 0, fixed = false } = {}) {
  if (alpha <= 0) return;
  if (!fixed) { size *= UI; ls *= UI; }   // vertical: bigger; fixed = already sized for the frame (HUD, captions)
  g.save(); g.globalAlpha *= alpha; g.fillStyle = fill; g.textAlign = align; g.textBaseline = 'alphabetic';
  g.font = `${italic ? 'italic ' : ''}${family === F.cinzel ? weight : 400} ${size}px ${family}`;
  if ('letterSpacing' in g) g.letterSpacing = `${ls}px`;
  g.translate(x, y); g.rotate(rot); g.fillText(s, 0, 0); g.restore();
}
export const placeLabel = (g, s, lon, lat, alpha, o = {}) => { const [x, y] = LL(lon, lat); label(g, s, x, y, { align: 'center', ...o, alpha }); };

// ---------- HUD ----------
// the year cartouche (bottom left): old year lifts away, new one rises in
export function cartouche(g, years, t, alpha = 1) {
  if (alpha <= 0) return;
  let i = -1; for (let k = 0; k < years.length; k++) if (t >= years[k][0]) i = k;
  const x = 70, y = 860, w = 280, h = 150;
  g.save(); g.globalAlpha = alpha;
  if (VERT) { g.translate(40 - x, 70 - y); g.translate(x, y); g.scale(1.3, 1.3); g.translate(-x, -y); }   // top left, bigger
  g.fillStyle = 'rgba(234,219,184,.92)'; g.fillRect(x, y, w, h);
  g.strokeStyle = C.ink; g.lineWidth = 2.5; g.strokeRect(x, y, w, h); g.lineWidth = 1; g.strokeRect(x + 7, y + 7, w - 14, h - 14);
  for (const [cx, cy] of [[x + 7, y + 7], [x + w - 7, y + 7], [x + 7, y + h - 7], [x + w - 7, y + h - 7]]) { g.fillStyle = C.gold; g.beginPath(); g.moveTo(cx, cy - 6); g.lineTo(cx + 6, cy); g.lineTo(cx, cy + 6); g.lineTo(cx - 6, cy); g.closePath(); g.fill(); }
  // 12 Dec 2026 (operator): a BC year ('221 BC', '334 – 326 BC', 'c. 1190 BC') gets BEFORE CHRIST over the number; it was
  // ANNO DOMINI over every year, wrong for BC films and Shorts (the Qin Short showed 'ANNO DOMINI / 221 BC').
  const BCRE = /\s*(BCE?|B\.C\.(E\.)?)\s*$/i, isBC = s => BCRE.test(String(s)), yr = s => String(s).replace(BCRE, '');
  label(g, i >= 0 && isBC(years[i][1]) ? 'BEFORE CHRIST' : 'ANNO DOMINI', x + w / 2, y + 42, { size: 17, align: 'center', ls: 5, fill: C.ox, weight: 700, fixed: true });
  g.beginPath(); g.rect(x + 10, y + 50, w - 20, h - 58); g.clip();
  if (i >= 0) {
    const u = eo(seg(t, years[i][0], years[i][0] + .7));
    const fit = str => { g.save(); g.font = `400 72px ${F.fell}`; const m = g.measureText(str).width; g.restore(); return Math.min(72, 72 * (w - 40) / m); };   // long texts ("1180s – 1200s") shrink to fit
    label(g, yr(years[i][1]), x + w / 2, y + 128 + (1 - u) * 60, { size: fit(yr(years[i][1])), family: F.fell, align: 'center', alpha: u, fixed: true });
    if (i > 0) label(g, yr(years[i - 1][1]), x + w / 2, y + 128 - u * 60, { size: fit(yr(years[i - 1][1])), family: F.fell, align: 'center', alpha: 1 - u, fixed: true });
  }
  g.restore();
}
export function compass(g, t, alpha = 1) {
  const x = VERT ? W - 110 : 1770, y = VERT ? 190 : 925, r = 62; g.save(); g.globalAlpha = alpha; g.translate(x, y); g.rotate(Math.sin(t * .15) * .03);
  g.strokeStyle = C.inkA(.8); g.lineWidth = 1.2; g.beginPath(); g.arc(0, 0, r, 0, TAU); g.stroke(); g.beginPath(); g.arc(0, 0, r - 7, 0, TAU); g.stroke();
  for (let k = 0; k < 32; k++) { const a = k / 32 * TAU, l = k % 4 ? 4 : 9; g.beginPath(); g.moveTo(Math.cos(a) * (r - 7), Math.sin(a) * (r - 7)); g.lineTo(Math.cos(a) * (r - 7 - l), Math.sin(a) * (r - 7 - l)); g.stroke(); }
  for (let k = 0; k < 8; k++) {
    const a = k / 8 * TAU - Math.PI / 2, L = k % 2 ? r * .55 : r * .95, wd = k % 2 ? 6 : 10;
    for (const s of [-1, 1]) { g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * L, Math.sin(a) * L); g.lineTo(Math.cos(a + s * Math.PI / 2) * wd, Math.sin(a + s * Math.PI / 2) * wd); g.closePath(); g.fillStyle = s > 0 ? (k === 0 ? C.ox : C.ink) : (k === 0 ? C.oxA(.35) : C.land); g.fill(); g.strokeStyle = C.ink; g.lineWidth = 1; g.stroke(); }
  }
  g.fillStyle = C.gold; g.beginPath(); g.arc(0, 0, 4, 0, TAU); g.fill();
  g.restore(); label(g, 'N', x, y - r - 10, { size: 20, align: 'center', weight: 700, alpha, fixed: true });
}
// a cracked gold crown, the channel mark
export function crown(g, x, y, s, alpha = 1, crack = 1) {
  g.save(); g.globalAlpha = alpha; g.translate(x, y); g.scale(s, s);
  g.beginPath(); g.moveTo(-50, 30); g.lineTo(-56, -22); g.lineTo(-28, 4); g.lineTo(0, -34); g.lineTo(28, 4); g.lineTo(56, -22); g.lineTo(50, 30); g.closePath();
  g.fillStyle = C.gold; g.fill(); g.strokeStyle = C.ink; g.lineWidth = 3; g.lineJoin = 'round'; g.stroke();
  g.fillRect(-50, 30, 100, 0); g.fillStyle = C.ink; g.fillRect(-50, 22, 100, 4);
  for (const [cx, cy] of [[-56, -22], [0, -34], [56, -22]]) { g.fillStyle = C.ox; g.beginPath(); g.arc(cx, cy, 6, 0, TAU); g.fill(); g.stroke(); }
  if (crack > 0) { g.strokeStyle = C.ink; g.lineWidth = 2.5; g.beginPath(); const pts = [[6, -30], [-2, -12], [8, 0], [-4, 14], [4, 30]], n = Math.max(2, Math.ceil(pts.length * crack)); pts.slice(0, n).forEach(([a, b], i) => i ? g.lineTo(a, b) : g.moveTo(a, b)); g.stroke(); }
  g.restore();
}
// finish: burnt edges, vignette, fibres, a whisper of flicker
export function finish(g, frame) {
  const HV = VERT ? W : H, v = g.createRadialGradient(W / 2, H / 2, HV * .38, W / 2, H / 2, HV * 1.02);
  v.addColorStop(0, 'rgba(60,35,15,0)'); v.addColorStop(.75, 'rgba(60,35,15,.16)'); v.addColorStop(1, 'rgba(45,25,10,.5)');
  g.fillStyle = v; g.fillRect(0, 0, W, H);
  g.save(); g.globalAlpha = .9; const ox = (frame * 37) % 7, oy = (frame * 53) % 5; g.drawImage(FIBRE, -ox, -oy); g.restore();
  g.fillStyle = `rgba(255,245,220,${(.012 + .012 * hash(frame, 1)).toFixed(3)})`; g.fillRect(0, 0, W, H);
}

// ---------- plates: ink illustrations (plates/*.png, made transparent by plates/ink_alpha.py) inked onto the map ----------
// A plate is a still (one image) or a moving plate (a frame sequence from a Kling clip). Load them all before READY.
const PLATES = {};
const loadOnce = src => new Promise((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => bad(new Error('plate missing: ' + src)); i.src = src; });
const loadImg = async src => { for (let k = 0; ; k++) { try { return await loadOnce(src); } catch (e) { if (k >= 3) throw e; await new Promise(r => setTimeout(r, 300 * (k + 1))); } } };
async function pool(tasks, n = 8) { const out = new Array(tasks.length); let i = 0; await Promise.all(Array.from({ length: n }, async () => { while (i < tasks.length) { const k = i++; out[k] = await tasks[k](); } })); return out; }
// spec: { name: 'plates/x.png' } or { name: { dir: 'plates/x', n: 120 } } (frames f0001.webp..); loaded a few at a time, with retries
export async function loadPlates(spec, { optional = false } = {}) {
  for (const [k, v] of Object.entries(spec)) {
    try {
      PLATES[k] = typeof v === 'string' ? [await (optional ? loadOnce(v) : loadImg(v))] : await pool(Array.from({ length: v.n }, (_, i) => () => loadImg(`${v.dir}/f${String(i + 1).padStart(4, '0')}.${v.ext || 'webp'}`)));
    } catch (e) { if (!optional) throw e; console.warn('plate skipped (not made yet):', k); }
  }
}
export const hasPlate = k => !!PLATES[k];
let PC; // one offscreen canvas reused for every plate
// draw plate `name`: x,y = centre on screen, w = width in px; p = reveal 0..1 (ink blooms out from `from`, 0..1 of the plate box);
// t0 = when its motion starts (moving plates play once at 24 fps, then hold the last frame); push = slow scale-up over its life
export function plate(g, name, t, { x = W / 2, y = H / 2, w = W, p = 1, alpha = 1, t0 = 0, push = .04, life = 8, from = [.7, .45], fps = 24, loop = false } = {}) {
  const fr = PLATES[name]; if (!fr) throw new Error('plate not loaded: ' + name);
  if (p <= 0 || alpha <= 0) return;
  const fi = Math.max(0, Math.floor((t - t0) * fps)), img = fr[loop ? fi % fr.length : Math.min(fr.length - 1, fi)];
  const s = w / img.width * (1 + push * clamp((t - t0) / life)), dw = img.width * s, dh = img.height * s, x0 = x - dw / 2, y0 = y - dh / 2;
  if (!PC) { PC = document.createElement('canvas'); PC.width = W; PC.height = H; }
  const c = PC.getContext('2d'); c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, W, H);
  c.drawImage(img, x0, y0, dw, dh);
  // mask: a soft, noise-edged ink bloom that grows with p and also hides the plate's own stained margins
  const ox = x0 + dw * from[0], oy = y0 + dh * from[1], R = Math.hypot(dw, dh) * .62 * eo(clamp(p));
  c.globalCompositeOperation = 'destination-in';
  const m = c.createRadialGradient(ox, oy, R * .55, ox, oy, Math.max(R, 1));
  m.addColorStop(0, 'rgba(0,0,0,1)'); m.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = m; c.beginPath();
  for (let k = 0; k <= 90; k++) { const a = k / 90 * TAU, rr = R * (1 + .14 * (vnoise(Math.cos(a) * 2.5 + 3, Math.sin(a) * 2.5 + p * 2) - .5)); k ? c.lineTo(ox + Math.cos(a) * rr, oy + Math.sin(a) * rr) : c.moveTo(ox + Math.cos(a) * rr, oy + Math.sin(a) * rr); }
  c.closePath(); c.fill();
  // and a feather toward the plate's own edges so no rectangle ever shows
  const fe = (x1, y1, x2, y2) => { const l = c.createLinearGradient(x1, y1, x2, y2); l.addColorStop(0, 'rgba(0,0,0,0)'); l.addColorStop(1, 'rgba(0,0,0,1)'); return l; };
  const f = Math.min(dw, dh) * .09;
  for (const gr of [fe(x0, 0, x0 + f, 0), fe(x0 + dw, 0, x0 + dw - f, 0), fe(0, y0, 0, y0 + f), fe(0, y0 + dh, 0, y0 + dh - f)]) { c.fillStyle = gr; c.fillRect(0, 0, W, H); }
  g.save(); g.globalAlpha *= alpha; g.drawImage(PC, 0, 0); g.restore();
}
// a parchment wash over the map so a plate reads as the subject (a = 0..1)
export function wash(g, a) { if (a <= 0) return; g.fillStyle = C.paperA((.93 * a).toFixed(3)); g.fillRect(0, 0, W, H); }

// ---------- riders: a column of inked horse-archers galloping along a campaign route ----------
// one rider in silhouette, facing +x, ground at y=0, size s px; ph = gallop phase (radians)
function horseArcher(g, s, ph) {
  const lift = Math.max(0, Math.sin(ph)) * .10 * s, pitch = Math.sin(ph + .6) * .06;
  g.save(); g.translate(0, -lift); g.rotate(pitch);
  g.fillStyle = C.ink; g.strokeStyle = C.ink; g.lineCap = 'round'; g.lineJoin = 'round';
  // legs: front pair and hind pair swing in a rotary gallop
  g.lineWidth = s * .075;
  const leg = (hx, hy, a) => { const kx = hx + Math.sin(a) * s * .2, ky = hy + s * .2, fx = kx + Math.sin(a - .9) * s * .17, fy = ky + s * .19; g.beginPath(); g.moveTo(hx, hy); g.lineTo(kx, ky); g.lineTo(fx, fy); g.stroke(); };
  leg(s * .32, -s * .38, ph * 1 + 0); leg(s * .26, -s * .38, ph + .5); leg(-s * .3, -s * .4, ph + 2.4); leg(-s * .36, -s * .4, ph + 2.9);
  // body, neck, head
  g.beginPath(); g.ellipse(0, -s * .52, s * .44, s * .17, 0, 0, TAU); g.fill();
  g.beginPath(); g.moveTo(s * .3, -s * .62); g.quadraticCurveTo(s * .5, -s * .9, s * .62, -s * .86); g.lineTo(s * .7, -s * .74); g.lineTo(s * .44, -s * .5); g.closePath(); g.fill();
  // tail streaming back
  g.lineWidth = s * .06; g.beginPath(); g.moveTo(-s * .42, -s * .58); g.quadraticCurveTo(-s * .62, -s * .62 + Math.sin(ph * 2) * s * .04, -s * .74, -s * .48); g.stroke();
  // rider: torso leaning forward, round hat, bow held out
  g.beginPath(); g.moveTo(-s * .06, -s * .66); g.lineTo(s * .08, -s * 1.02); g.lineTo(s * .18, -s * .98); g.lineTo(s * .1, -s * .64); g.closePath(); g.fill();
  g.beginPath(); g.arc(s * .15, -s * 1.1, s * .085, 0, TAU); g.fill();
  g.lineWidth = s * .035; g.strokeStyle = C.ox; g.beginPath(); g.arc(s * .3, -s * .9, s * .2, -1.2, 1.2); g.stroke();
  g.restore();
}
// opt-in foot soldier (arm: "foot"), facing +x, ground at y=0, height ~1.1 s; ph = march phase; women = Agojie variant
// (oxblood wrap and skirt, white cap) so it reads as a woman soldier among the musket-men
function footSoldier(g, s, ph, women) {
  const bob = Math.abs(Math.sin(ph)) * .03 * s, sw = Math.sin(ph) * .16 * s;
  g.save(); g.translate(0, -bob);
  g.fillStyle = C.ink; g.strokeStyle = C.ink; g.lineCap = 'round'; g.lineJoin = 'round';
  g.lineWidth = s * .09;
  g.beginPath(); g.moveTo(0, -s * .5); g.lineTo(sw, 0); g.moveTo(0, -s * .5); g.lineTo(-sw, 0); g.stroke();
  if (women) { g.fillStyle = C.ox; g.beginPath(); g.moveTo(-s * .12, -s * .86); g.lineTo(s * .12, -s * .86); g.lineTo(s * .2, -s * .42); g.lineTo(-s * .2, -s * .42); g.closePath(); g.fill(); g.fillStyle = C.ink; }
  else { g.beginPath(); g.moveTo(-s * .1, -s * .88); g.lineTo(s * .1, -s * .88); g.lineTo(s * .13, -s * .46); g.lineTo(-s * .13, -s * .46); g.closePath(); g.fill(); }
  g.beginPath(); g.arc(s * .02, -s * .98, s * .1, 0, TAU); g.fill();
  if (women) { g.fillStyle = C.paper || '#efe3c4'; g.beginPath(); g.arc(s * .02, -s * 1.02, s * .085, Math.PI, TAU); g.fill(); g.fillStyle = C.ink; }
  else { g.beginPath(); g.ellipse(s * .02, -s * 1.07, s * .12, s * .035, 0, 0, TAU); g.fill(); }
  // musket carried at the slope, butt behind the hip, barrel above the head
  g.lineWidth = s * .05; g.beginPath(); g.moveTo(-s * .14, -s * .56); g.lineTo(s * .36, -s * 1.22); g.stroke();
  g.lineWidth = s * .07; g.beginPath(); g.moveTo(-s * .08, -s * .8); g.lineTo(s * .1, -s * .68); g.stroke();
  g.restore();
}
// riders follow the first p of `route` behind its head: n riders in `files` files, spaced along the route
// arm: 'horse' (default, unchanged) | 'foot' (musket infantry marching in a column; `women` = share drawn as Agojie, 0..1)
export function riders(g, route, p, t, { n = 6, files = 2, size = 32, gap = 44, alpha = 1, speed = 11, arm = 'horse', women = 0 } = {}) {
  const foot = arm === 'foot';
  if (foot) { n = n === 6 ? 12 : n; files = files === 2 ? 3 : files; size = size === 32 ? 30 : size; gap = gap === 44 ? 30 : gap; speed = speed === 11 ? 6 : speed; }
  if (p <= 0 || alpha <= 0) return;
  const pts = partial(catmull(route.map(([lo, la]) => LL(lo, la))), clamp(p));
  if (pts.length < 2) return;
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const at = d => { // point + heading at distance d back from the head
    const tgt = L[L.length - 1] - d; if (tgt < 0) return null;
    let i = 1; while (i < L.length - 1 && L[i] < tgt) i++;
    const u = (tgt - L[i - 1]) / (L[i] - L[i - 1] || 1), a = pts[i - 1], b = pts[i];
    return [lerp(a[0], b[0], u), lerp(a[1], b[1], u), Math.atan2(b[1] - a[1], b[0] - a[0])];
  };
  const s = size * clamp(Math.sqrt(cam.z), .8, 1.4) * (VERT ? 1.4 : 1);
  g.save(); g.globalAlpha *= alpha;
  for (let k = n - 1; k >= 0; k--) {
    const row = Math.floor(k / files), file = k % files - (files - 1) / 2, q = at(46 + row * gap * s / size + hash(k, 2) * 6);
    if (!q) continue;
    const [x, y, ang] = q, nx = -Math.sin(ang), ny = Math.cos(ang), off = file * s * 1.25 + s * .2;
    g.save(); g.translate(x + nx * off, y + ny * off);
    if (Math.cos(ang) < 0) g.scale(-1, 1);       // face the direction of travel; riders stay upright on the map
    if (foot) footSoldier(g, s, t * speed + hash(k, 9) * TAU, hash(k, 5) < women); else horseArcher(g, s, t * speed + hash(k, 9) * TAU);
    g.restore();
  }
  g.restore();
}

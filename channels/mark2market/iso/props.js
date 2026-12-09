// Mark2Market iso prop kit. Every prop draws in its own local frame: footprint centred on (0,0), standing on z = 0,
// one unit ~ one metre-ish at board scale (a board is 18 x 18). Call through put() for an arrival by motion
// (drop + 18 % squash on landing) or draw directly inside your own iso.push(...).
// Props are generic objects only: no logos, no real product shapes, no faces.
import { tri, mix, hex, clamp, lerp, seg, eo, eio, back, hash, TAU, person, haloText } from './engine.js';
import { HUE, T3, pale, dark, INK, PAPER } from './pal.js';

export const quad = (iso, pts3, c, a = 1) => iso.poly(pts3.map(p => iso.L(p[0], p[1], p[2])), c, a);
const T = c => (typeof c === 'string' && !c.startsWith('#') ? T3(c) : tri(c, .22, .26));

// ---------------------------------------------------------------- motion helpers
// landing state at time t for an object that lands at tl: null before it appears; {dz, sz} while falling / squashing
export function landing(t, tl, { fall = .3, H = 7, sq = .18, d = .22 } = {}) {
  if (t < tl - fall) return null;
  if (t < tl) { const f = (tl - t) / fall; return { dz: f * f * H, sz: 1 }; }
  const q = clamp((t - tl) / d); return { dz: 0, sz: 1 - Math.sin(q * Math.PI) * sq * (1 - q) };
}
// rise out of the ground (scale z from 0 with a back-ease overshoot) — for blocks that grow rather than drop
export function rising(t, t0, d = .45) { if (t < t0) return null; const f = seg(t, t0, t0 + d); return { dz: 0, sz: Math.max(.001, back(f, 1.6)) }; }
// draw fn at (x,y,z) with an arrival: mode 'drop' (default) or 'rise'; rot about z; s uniform scale
export function put(iso, t, tl, x, y, z, fn, o = {}) {
  const st = tl == null ? { dz: 0, sz: 1 } : (o.mode === 'rise' ? rising(t, tl, o.d) : landing(t, tl, o));
  if (!st) return false;
  iso.push(x, y, z + st.dz, o.rot || 0, o.s || 1, st.sz); fn(iso); iso.pop(); return true;
}
// composite: draw several primitives as one depth-sorted item (fixes painter errors on compound props)
export function comp(iso, x, y, z, fn, bias = 0) { const W = iso.w(x, y, z); iso.add(W[0] + W[1] + W[2] + bias, fn); }

// ---------------------------------------------------------------- compute
export function rack(iso, o = {}) {           // server rack 1.6 x 1.1 x h, LEDs on the +y face, vents on +x
  const h = o.h || 3.4, t = o.t || 0, c = o.c || HUE.compute, sd = o.seed || 0, w = 1.6, d = 1.1;
  iso.box(-w / 2, -d / 2, 0, w, d, h, T(c), { decal: I => {
    const Y = d / 2 + .01, lod = iso.cam.k < 16;
    if (!lod) for (let q = 0; q < 5; q++) for (let p = 0; p < 3; p++) {
      const on = hash(sd * 31 + q * 3 + p + Math.floor(t * 3 + (q + sd) * .37) * 13) > .45, xa = -w / 2 + .22 + p * .45, za = .5 + q * (h - .8) / 5;
      quad(I, [[xa, Y, za], [xa + .22, Y, za], [xa + .22, Y, za + .14], [xa, Y, za + .14]], on ? '#E8F4FF' : dark(c, .4));
    }
    for (let q = 0; q < 6; q++) { const za = .35 + q * (h - .6) / 6; quad(I, [[w / 2 + .01, -d / 2 + .15, za], [w / 2 + .01, d / 2 - .15, za], [w / 2 + .01, d / 2 - .15, za + .06], [w / 2 + .01, -d / 2 + .15, za + .06]], dark(c, .45)); }
  } });
}
export function chip(iso, o = {}) {           // generic package: substrate, die, contact pads (no maker shape)
  const s = o.s || 4, c = o.c || HUE.compute, die = o.die || pale(c, .25);
  iso.box(-s / 2, -s / 2, 0, s, s, .35 * s / 4, T(HUE.cost), { decal: I => {
    if (iso.cam.k < 14) return; const n = 6, z = .35 * s / 4 + .005;
    for (let i = 0; i < n; i++) { const u = -s / 2 + (i + .5) * s / n - .12; for (const v of [-s / 2 + .12, s / 2 - .42]) { quad(I, [[u, v, z], [u + .24, v, z], [u + .24, v + .3, z], [u, v + .3, z]], '#D9C18A'); quad(I, [[v, u, z], [v + .3, u, z], [v + .3, u + .24, z], [v, u + .24, z]], '#D9C18A'); } }
  } });
  iso.box(-s * .28, -s * .28, .35 * s / 4, s * .56, s * .56, .3 * s / 4, T(c));
  iso.box(-s * .16, -s * .16, .65 * s / 4, s * .32, s * .32, .08 * s / 4, tri(die, .2, .2));
}
export function wafer(iso, o = {}) {          // thin disc with a die grid
  const r = o.r || 4, c = o.c || '#B9C2D0', lit = o.lit ?? 99;
  iso.cyl(0, 0, 0, r, .18, tri(c, .25, .2), { n: 36, decal: I => {
    if (iso.cam.k < 12) return; let k = 0;
    for (let i = -4; i < 4; i++) for (let j = -4; j < 4; j++) { const x = i * r / 4.4 + .1, y = j * r / 4.4 + .1, s = r / 4.4 - .2; if (Math.hypot(x + s / 2, y + s / 2) > r - .5) continue; quad(I, [[x, y, .19], [x + s, y, .19], [x + s, y + s, .19], [x, y + s, .19]], k++ < lit ? pale(HUE.compute, .35) : '#DCE2EA'); }
  } });
}
export function dataHall(iso, o = {}) {       // low data-centre hall with roof chillers; o.cut 0..1 removes the near skin
  const w = o.w || 9, d = o.d || 6, h = o.h || 2.6, t = o.t || 0, cut = o.cut || 0, c = HUE.compute;
  const X = w / 2, Y = d / 2, wt = .25;
  comp(iso, 0, 0, h / 2, () => {
    iso.boxNow(-X, -Y, 0, w, d, .12, tri('#3F4654'));
    iso.boxNow(-X, -Y, 0, wt, d, h, T('stone')); iso.boxNow(-X, -Y, 0, w, wt, h, T('stone'));
    if (cut > 0) for (let r = 0; r < 2; r++) for (let q = 0; q < 4; q++) {
      const x = -X + 1.1 + q * 2.0, y = -Y + 1.2 + r * 2.4; iso.push(x + .8, y + .55, .12); rackNow(iso, { h: h - .6, t, seed: r * 4 + q }); iso.pop();
    }
    const sk = eio(cut), off = sk * 4, a = 1 - seg(sk, .2, .8);
    if (a > 0) { iso.alpha = a; iso.boxNow(X - wt + off, -Y, 0, wt, d, h, T('stone')); iso.boxNow(-X, Y - wt + off, 0, w, wt, h, T('stone')); iso.boxNow(-X, -Y, h + off * 1.3, w, d, .25, T(pale('stone', .2))); iso.alpha = 1; }
    if (cut <= 0) { iso.boxNow(X - wt, -Y, 0, wt, d, h, T('stone'), { decal: I => { for (let q = 0; q < 4; q++) quad(I, [[X + .01, -Y + .6 + q * 1.3, h * .55], [X + .01, -Y + 1.4 + q * 1.3, h * .55], [X + .01, -Y + 1.4 + q * 1.3, h * .62], [X + .01, -Y + .6 + q * 1.3, h * .62]], dark('stone', .3)); } });
      iso.boxNow(-X, Y - wt, 0, w, wt, h, T('stone'), { decal: I => { quad(I, [[-X + 1, Y + .01, 0], [-X + 2.2, Y + .01, 0], [-X + 2.2, Y + .01, 1.9], [-X + 1, Y + .01, 1.9]], dark('stone', .45)); } });
      iso.boxNow(-X, -Y, h, w, d, .25, T(pale('stone', .2)));
      for (let q = 0; q < 3; q++) { iso.cylNow(-X + 1.8 + q * 2.6, 0, h + .25, .75, .7, tri('#C9D3DE'), { n: 16 }); }
    }
  });
}
function rackNow(iso, o) { const h = o.h || 3, w = 1.6, d = 1.1, c = HUE.compute; iso.boxNow(-w / 2, -d / 2, 0, w, d, h, T(c), { decal: I => { for (let q = 0; q < 4; q++) { const on = hash(o.seed * 13 + q + Math.floor(o.t * 3)) > .4; quad(I, [[-.5, d / 2 + .01, .4 + q * .55], [-.2, d / 2 + .01, .4 + q * .55], [-.2, d / 2 + .01, .54 + q * .55], [-.5, d / 2 + .01, .54 + q * .55]], on ? '#E8F4FF' : dark(c, .4)); } } }); }
export function cloud(iso, o = {}) {          // floating cloud of spheres (compute "cloud")
  const s = o.s || 1, c = o.c || '#DCEBFA';
  [[0, 0, 0, 1.5], [1.4, .3, -.2, 1.1], [-1.3, .2, -.3, 1.0], [.3, 1.2, -.3, 1.0], [.2, -1.1, -.2, .95]].forEach(([x, y, z, r]) => iso.sphere(x * s, y * s, z * s, r * s, tri(c, .4, .18), { hi: false }));
}
export function powerPlant(iso, o = {}) {     // cooling tower + block + chimney, steam puffs
  const t = o.t || 0;
  const tower = (x, y, h, r) => { const st = 6; for (let i = 0; i < st; i++) { const u = i / st, rr = r * (1 - .35 * Math.sin(u * Math.PI * .9)); iso.cyl(x, y, u * h, rr, h / st + .01, tri('#D5D2CA', .25, .22), { n: 22 }); } };
  tower(-1.6, -.6, 4.6, 1.6);
  iso.box(.6, -1.4, 0, 2.6, 2.4, 2.2, T('stone')); iso.cyl(2.6, 1.2, 0, .3, 5, tri('#B9B4AA'), { n: 12 });
  for (let i = 0; i < 3; i++) { const u = (t * .4 + i / 3) % 1; iso.sphere(-1.6 + u * .6, -.6 - u * .4, 4.8 + u * 3, .7 + u * .8, tri('#F4F4F0', .3, .12), { hi: false }); }
}
// ---------------------------------------------------------------- devices
export function phone(iso, o = {}) {          // standing phone (faces +y) with app tiles; o.tiles 0..1 reveal
  const t = o.tiles ?? 1, c = o.c || HUE.model, h = o.h || 3.6, w = 1.9;
  iso.box(-w / 2, -.12, 0, w, .24, h, T(INK === '#231A2C' ? '#3A3F4A' : '#333'), { decal: I => {
    const Y = .13; quad(I, [[-w / 2 + .14, Y, .3], [w / 2 - .14, Y, .3], [w / 2 - .14, Y, h - .3], [-w / 2 + .14, Y, h - .3]], '#F3F1FA');
    const n = Math.floor(t * 9); for (let k = 0; k < n; k++) { const cx = -w / 2 + .3 + (k % 3) * .48, cz = h - .8 - Math.floor(k / 3) * .62; quad(I, [[cx, Y + .01, cz], [cx + .36, Y + .01, cz], [cx + .36, Y + .01, cz + .36], [cx, Y + .01, cz + .36]], k % 4 === 1 ? HUE.hero : (k % 3 ? c : pale(c, .4))); }
  } });
}
export function laptop(iso, o = {}) {         // base slab + standing screen with code lines (o.lines 0..1)
  const c = o.c || HUE.model, L = o.lines ?? 1;
  iso.box(-1.6, -1.1, 0, 3.2, 2.2, .18, T('#C9CDD5'));
  iso.box(-1.6, -1.22, .18, 3.2, .14, T('#3A3F4A'), { decal: I => {
    const Y = -1.07; quad(I, [[-1.45, Y, .3], [1.45, Y, .3], [1.45, Y, 2.15], [-1.45, Y, 2.15]], '#1E2430');
    const n = Math.floor(L * 7); for (let k = 0; k < n; k++) { const ind = (k * 7 % 3) * .25, len = .6 + hash(k * 3.3) * 1.5; quad(I, [[-1.3 + ind, Y + .01, 1.95 - k * .24], [-1.3 + ind + len, Y + .01, 1.95 - k * .24], [-1.3 + ind + len, Y + .01, 2.05 - k * .24], [-1.3 + ind, Y + .01, 2.05 - k * .24]], k % 3 === 0 ? pale(c, .2) : (k % 3 === 1 ? '#7FD1B4' : '#C9CDD5')); }
  } });
}
export function monitor(iso, o = {}) {        // standing screen facing +y with a generic chart line (no numbers)
  const w = o.w || 3.4, h = o.h || 2.2, z0 = o.z0 ?? .9, f = o.f ?? 1, c = o.c || HUE.kept, sd = o.seed || 1, up = o.up ?? 1;
  iso.box(-.15, -.15, 0, .3, .3, z0, T('#7B808C'));
  iso.box(-w / 2, -.12, z0, w, .24, h, T('#3A3F4A'), { decal: I => {
    const Y = .13; quad(I, [[-w / 2 + .12, Y, z0 + .12], [w / 2 - .12, Y, z0 + .12], [w / 2 - .12, Y, z0 + h - .12], [-w / 2 + .12, Y, z0 + h - .12]], '#1E2430');
    if (iso.cam.k < 10) return; const n = 9, pts = [];
    for (let i = 0; i <= n * f; i++) { const u = i / n, v = .25 + .5 * (up > 0 ? u : 1 - u) * .8 + (hash(sd * 7 + i) - .5) * .28; pts.push([-w / 2 + .3 + u * (w - .6), Y + .01, z0 + .25 + clamp(v) * (h - .5)]); }
    if (pts.length > 1) { const g = I.g; g.save(); g.beginPath(); pts.forEach((p, i) => { const s = I.L(...p); i ? g.lineTo(s[0], s[1]) : g.moveTo(s[0], s[1]); }); g.strokeStyle = I.col(c); g.lineWidth = Math.max(1.5, iso.cam.k * .09); g.lineJoin = 'round'; g.stroke(); g.restore(); }
  } });
}
export function desk(iso, o = {}) {           // desk with a laptop on it
  iso.box(-1.8, -1, 1.2, 3.6, 2, .18, T('#C9A982'));
  for (const [x, y] of [[-1.7, -.9], [1.5, -.9], [-1.7, .8], [1.5, .8]]) iso.box(x, y, 0, .2, .2, 1.2, T('#8E7458'));
  if (o.laptop !== false) { iso.push(0, .1, 1.38, 0, .55); laptop(iso, { lines: o.lines ?? 1, c: o.c }); iso.pop(); }
}
// ---------------------------------------------------------------- money
export function coinStack(iso, o = {}) {      // n coins (o.n), top coin with a $; o.f 0..1 how many have arrived
  const n = o.n || 6, f = o.f ?? 1, c = o.c || HUE.kept, r = o.r || .8, ch = .24, m = Math.round(n * f);
  for (let j = 0; j < m; j++) iso.cyl((hash(j * 9 + (o.seed || 0)) - .5) * .1, 0, j * ch, j % 2 ? r * .95 : r, ch, tri(j % 2 ? hex(mix(c, INK, .1)) : c, .28, .25), { n: 18 });
  if (m > 0 && iso.cam.k > 12) iso.text3('$', -.04, .04, m * ch + .01, { plane: 'xy', size: r * 1.3, weight: 700, face: dark(c, .35), align: 'center', base: 'middle', bias: .3 });
}
export function cashBrick(iso, o = {}) {      // banded stack of notes
  const c = o.c || HUE.kept;
  iso.box(-1, -.5, 0, 2, 1, .5, T(c), { decal: I => { quad(I, [[-.2, .51, 0], [.2, .51, 0], [.2, .51, .5], [-.2, .51, .5]], PAPER); quad(I, [[1.01, -.5, 0], [1.01, .5, 0], [1.01, .5, .07], [1.01, -.5, .07]], dark(c, .2)); } });
  iso.box(-.2, -.52, .5, .4, 1.04, .02, tri(PAPER, .1, .2));
}
export function vault(iso, o = {}) {          // safe with a round door on +y
  const s = o.s || 2.4, open = o.open || 0;
  iso.box(-s / 2, -s / 2, 0, s, s, s, T(HUE.cost), { decal: I => {
    const Y = s / 2 + .01, g = I.g, cx = 0, cz = s / 2, r = s * .32, pts = [];
    for (let i = 0; i < 28; i++) { const a = i / 28 * TAU; pts.push(I.L(cx + Math.cos(a) * r, Y, cz + Math.sin(a) * r)); }
    g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fillStyle = I.col('#8A909C'); g.fill();
    const hp = [I.L(cx - r * .6, Y + .01, cz), I.L(cx + r * .6, Y + .01, cz)]; g.strokeStyle = I.col(INK); g.lineWidth = Math.max(1.5, iso.cam.k * .08); g.beginPath(); g.moveTo(...hp[0]); g.lineTo(...hp[1]); g.stroke();
  } });
}
export function bank(iso, o = {}) {           // generic institution: plinth, columns, pediment
  const w = o.w || 5, d = o.d || 3.6, c = o.c || 'stone';
  iso.box(-w / 2, -d / 2, 0, w, d, .4, T(pale(c, .3)));
  iso.box(-w / 2 + .3, -d / 2 + .3, .4, w - .6, d - .9, 2.4, T(pale(c, .45)));
  for (let i = 0; i < 5; i++) iso.cyl(-w / 2 + .55 + i * (w - 1.1) / 4, d / 2 - .45, .4, .22, 2.4, T(PAPER), { n: 12 });
  iso.box(-w / 2, -d / 2, 2.8, w, d, .3, T(pale(c, .2)));
  iso.roof(-w / 2, -d / 2, 3.1, w, d, 1.1, T(pale(c, .25)), { ridge: 'x' });
}
// ---------------------------------------------------------------- buildings and places
export function tower(iso, o = {}) {          // office tower with window bands
  const w = o.w || 3, d = o.d || 3, h = o.h || 8, c = o.c || 'stone', sd = o.seed || 0;
  iso.box(-w / 2, -d / 2, 0, w, d, h, T(pale(c, .25)), { decal: I => {
    if (iso.cam.k < 10) return; const rows = Math.floor(h / .9);
    for (let r = 0; r < rows; r++) { const z = .6 + r * .9; quad(I, [[-w / 2 + .2, d / 2 + .01, z], [w / 2 - .2, d / 2 + .01, z], [w / 2 - .2, d / 2 + .01, z + .4], [-w / 2 + .2, d / 2 + .01, z + .4]], hash(sd + r) > .8 ? '#FFF3D6' : dark(c, .15)); quad(I, [[w / 2 + .01, -d / 2 + .2, z], [w / 2 + .01, d / 2 - .2, z], [w / 2 + .01, d / 2 - .2, z + .4], [w / 2 + .01, -d / 2 + .2, z + .4]], dark(c, .3)); }
  } });
  iso.box(-w / 4, -d / 4, h, w / 2, d / 2, .5, T(pale(c, .1)));
}
export function factory(iso, o = {}) {        // sawtooth roof + chimney
  const w = o.w || 6, d = o.d || 4, h = 2.2, t = o.t || 0;
  iso.box(-w / 2, -d / 2, 0, w, d, h, T(pale('stone', .3)), { decal: I => { for (let q = 0; q < 3; q++) quad(I, [[-w / 2 + .6 + q * 1.8, d / 2 + .01, 0], [-w / 2 + 1.6 + q * 1.8, d / 2 + .01, 0], [-w / 2 + 1.6 + q * 1.8, d / 2 + .01, 1.4], [-w / 2 + .6 + q * 1.8, d / 2 + .01, 1.4]], dark('stone', .25)); } });
  for (let q = 0; q < 3; q++) iso.prism([[-w / 2 + q * w / 3, -d / 2], [-w / 2 + (q + 1) * w / 3, -d / 2], [-w / 2 + (q + 1) * w / 3, d / 2], [-w / 2 + q * w / 3, d / 2]], h, .01, T(HUE.cost));
  for (let q = 0; q < 3; q++) iso.roof(-w / 2 + q * w / 3, -d / 2, h, w / 3, d, 1, T(pale('stone', .15)), { ridge: 'y' });
  iso.cyl(w / 2 - .8, -d / 2 + .8, 0, .35, h + 3, tri('#B9B4AA'), { n: 12 });
  for (let i = 0; i < 2; i++) { const u = (t * .35 + i / 2) % 1; iso.sphere(w / 2 - .8 + u * .4, -d / 2 + .8 - u * .5, h + 3.4 + u * 2.4, .5 + u * .6, tri('#F4F4F0', .3, .12), { hi: false }); }
}
export function house(iso, o = {}) { const c = o.c || 'stone'; iso.box(-1.2, -1, 0, 2.4, 2, 1.6, T(pale(c, .4))); iso.roof(-1.3, -1.1, 1.6, 2.6, 2.2, 1, T(HUE.loss === o.roof ? HUE.loss : dark(c, .1)), { ridge: 'x' }); }
export function tree(iso, o = {}) { const s = o.s || 1; iso.cyl(0, 0, 0, .14 * s, .8 * s, tri('#8E6E4E'), { n: 8 }); iso.cone(0, 0, .6 * s, .8 * s, 2 * s, tri('#6FA77A', .25, .25), { n: 10 }); }
export function crate(iso, o = {}) { const s = o.s || 1.2, c = o.c || '#C9A060'; iso.box(-s / 2, -s / 2, 0, s, s, s, tri(c, .22, .26), { decal: I => { quad(I, [[-s / 2, s / 2 + .01, s * .45], [s / 2, s / 2 + .01, s * .45], [s / 2, s / 2 + .01, s * .55], [-s / 2, s / 2 + .01, s * .55]], dark(c, .25)); } }); }
export function truck(iso, o = {}) {          // cab + container along +x, wheels
  const c = o.c || HUE.compute, L = 4.2;
  iso.box(-L / 2, -.8, .45, 3, 1.6, 1.8, T(pale(c, .2)));
  iso.box(-L / 2 + 3.05, -.75, .45, 1.15, 1.5, 1.3, T(c), { decal: I => quad(I, [[L / 2 + .01, -.6, 1.2], [L / 2 + .01, .6, 1.2], [L / 2 + .01, .6, 1.65], [L / 2 + .01, -.6, 1.65]], '#DDEBF6') });
  for (const x of [-L / 2 + .6, -L / 2 + 2.3, L / 2 - .5]) iso.cyl(x, .8, .45, .45, .3, tri('#3A3F4A'), { axis: 'y', n: 12 });
}
export function rocket(iso, o = {}) {         // generic rocket on a pad
  const lift = o.lift || 0;
  iso.box(-1.6, -1.6, 0, 3.2, 3.2, .3, T('stone'));
  iso.push(0, 0, .3 + lift);
  iso.cyl(0, 0, 0, .7, 5, tri('#E9ECF1', .2, .22), { n: 18 }); iso.cone(0, 0, 5, .7, 1.6, tri(HUE.hero), { n: 18 });
  for (const [x, y] of [[.8, 0], [-.8, 0], [0, .8], [0, -.8]]) iso.box(x - .12 - (x > 0 ? 0 : 0), y - .12, 0, .24, .24, 1.3, T(HUE.cost));
  iso.pop();
}
export function hourglass(iso, o = {}) {      // two cones point to point in a frame; o.f sand fraction fallen
  const f = clamp(o.f ?? .5), h = 4.4;
  iso.box(-1.4, -1.4, 0, 2.8, 2.8, .3, T('#C9A982')); iso.box(-1.4, -1.4, h + .3, 2.8, 2.8, .3, T('#C9A982'));
  for (const [x, y] of [[-1.2, -1.2], [1, -1.2], [-1.2, 1], [1, 1]]) iso.box(x, y, .3, .2, .2, h, T('#8E7458'));
  iso.cone(0, 0, h / 2 + .3, 1.1, -h / 2 + .05, tri('#E8EEF3', .1, .15), { n: 16 });
  iso.cone(0, 0, h / 2 + .3, 1.1 * (1 - f) * .9 + .01, -(h / 2) * (1 - f) * .9, tri(HUE.hero), { n: 16 });
  iso.cone(0, 0, .3, 1.1, h / 2, tri('#E8EEF3', .1, .15), { n: 16 });
  iso.cone(0, 0, .3, 1.1 * Math.sqrt(f) * .9 + .01, (h / 2) * Math.sqrt(f) * .7, tri(HUE.hero), { n: 16, bias: .2 });
}
export function signpost(iso, o = {}) {       // post with arrow boards
  const labels = o.n || 3;
  iso.box(-.15, -.15, 0, .3, .3, 5, T('#8E7458'));
  for (let i = 0; i < labels; i++) { const z = 4.2 - i * 1.1, dir = i % 2 ? -1 : 1; iso.box(dir > 0 ? .15 : -2.65, -.08, z, 2.5, .16, .7, T(i === 0 ? HUE.hero : pale('stone', .2))); }
}
export function tollBooth(iso, o = {}) {      // booth + barrier arm (o.arm 0 down .. 1 up)
  iso.box(-1, -1, 0, 2, 2, 2.6, T(pale('stone', .3)), { decal: I => quad(I, [[-.7, 1.01, 1.2], [.7, 1.01, 1.2], [.7, 1.01, 2.2], [-.7, 1.01, 2.2]], '#DDEBF6') });
  iso.box(-1.2, -1.2, 2.6, 2.4, 2.4, .3, T(HUE.hero));
  const a = (o.arm || 0) * 1.2; iso.push(1.2, .4, 1.1, 0, 1);
  iso.box(0, -.1, 0, .3, .2, .5, T(HUE.cost)); iso.line3([[0.15, 0, .5], [0.15 + Math.cos(a) * 5, 0, .5 + Math.sin(a) * 5]], HUE.loss, 7, { cap: 'butt' });
  iso.pop();
}
export function barbell(iso, o = {}) {        // bar along x with plates
  const lift = o.lift || 0; iso.push(0, 0, .9 + lift);
  iso.cyl(-3, 0, 0, .1, 6, tri('#9AA1AE'), { axis: 'x', n: 10 });
  for (const x of [-2.6, -2.2, 1.9, 2.3]) iso.cyl(x, 0, 0, .9, .3, tri(HUE.cost), { axis: 'x', n: 16 });
  iso.pop();
  iso.box(-3.2, -.4, 0, .4, .8, .9 + lift - .1, T('#7B808C')); iso.box(2.8, -.4, 0, .4, .8, .9 + lift - .1, T('#7B808C'));
}
export function books(iso, o = {}) {          // stack of identical books (copies)
  const n = o.n || 6, f = o.f ?? 1, m = Math.round(n * f);
  for (let j = 0; j < m; j++) iso.box(-1.3 + (hash(j) - .5) * .2, -.9, j * .42, 2.6, 1.8, .38, T(j % 2 ? HUE.model : pale(HUE.model, .3)), { decal: I => quad(I, [[1.31, -.8, j * .42 + .05], [1.31, .8, j * .42 + .05], [1.31, .8, j * .42 + .33], [1.31, -.8, j * .42 + .33]], PAPER) });
}
export function press(iso, o = {}) {          // printing press: body + rollers
  const t = o.t || 0; iso.box(-2, -1.4, 0, 4, 2.8, 1.8, T(HUE.cost));
  for (let i = 0; i < 2; i++) iso.cyl(-2.2, -.6 + i * 1.2, 2.2, .45, 4.4, tri('#B9C2D0'), { axis: 'x', n: 14, spin: t * 3 });
  iso.box(-1.6, -1.6, 1.8, 3.2, .3, 1.2, T(pale('stone', .2)));
}
export function blocks(iso, o = {}) {         // toy building blocks (layered stack)
  const n = o.n || 6, t = o.t ?? 99, t0 = o.t0 ?? -99, hues = o.hues || ['compute', 'model', 'hero', 'kept', 'stone', 'cost'];
  for (let j = 0; j < n; j++) { const lv = Math.floor(j / 2), x = (j % 2) * 1.6 - 1.6 + (lv % 2) * .8, st = landing(t, t0 + j * .14); if (!st) continue; iso.box(x, -.8, lv * 1.2 + st.dz, 1.5, 1.6, 1.1 * st.sz, T(hues[j % hues.length])); }
}
export function neural(iso, o = {}) {         // layered lattice with nodes (a "model")
  const L = o.layers || 3, f = o.f ?? 1, c = HUE.model;
  comp(iso, 0, 0, 1.5, () => {
    const P = tri(c, .25, .24), post = tri(dark(c, .3));
    for (let j = 0; j < L; j++) {
      if (j >= f * L + .001) break; const zb = j * 1.3, zp = zb + 1;
      for (const [px, py] of [[-2.6, -2.6], [2.2, -2.6], [-2.6, 2.2]]) iso.boxNow(px, py, zb, .38, .38, 1, post);
      iso.boxNow(-2.8, -2.8, zp, 5.6, 5.6, .3, P);
      for (let n = 0; n < 4; n++) iso.sphereNow(-1.9 + n * 1.3, -1.9 + ((n * 2 + j) % 4) * 1.3, zp + .65, .38, tri(j === L - 1 ? '#C9C1F2' : '#6E62B8'), { hi: false });
      iso.boxNow(2.2, 2.2, zb, .38, .38, 1, post);
    }
  });
}
export function clock(iso, o = {}) {          // clock face on a post (face toward +y), hands from time
  const t = o.t || 0, r = 1.4;
  iso.box(-.15, -.15, 0, .3, .3, 2.6, T('#7B808C'));
  iso.cyl(0, -.2, 4, r, .4, tri(PAPER, .05, .2), { axis: 'y', n: 28, decal: I => {
    const g = I.g, c = I.L(0, .21, 4); g.save(); g.strokeStyle = I.col(INK); g.lineCap = 'round';
    for (const [len, ang, lw] of [[r * .55, t * .05, .14], [r * .8, t * .6, .08]]) { const e = I.L(Math.sin(ang) * len, .21, 4 + Math.cos(ang) * len); g.lineWidth = Math.max(1.5, iso.cam.k * lw); g.beginPath(); g.moveTo(...c); g.lineTo(...e); g.stroke(); }
    g.restore();
  } });
}
export function calendar(iso, o = {}) {       // standing calendar block, o.lit cells marked
  const lit = o.lit || 0;
  iso.box(-1.6, -.3, 0, 3.2, .6, 3.2, T(PAPER === PAPER ? '#E9E6DE' : '#fff'), { decal: I => {
    quad(I, [[-1.6, .31, 2.5], [1.6, .31, 2.5], [1.6, .31, 3.2], [-1.6, .31, 3.2]], HUE.loss);
    for (let k = 0; k < 20; k++) { const x = -1.4 + (k % 5) * .6, z = 1.9 - Math.floor(k / 5) * .55; quad(I, [[x, .32, z], [x + .45, .32, z], [x + .45, .32, z + .4], [x, .32, z + .4]], k < lit ? HUE.hero : '#D5D0C4'); }
  } });
}
export function bubble(iso, o = {}) {         // chat bubble (flat rounded slab standing, facing +y)
  const w = o.w || 2.2, c = o.c || PAPER, h = 1.2;
  iso.box(-w / 2, -.1, 0, w, .2, h, tri(c, .1, .2), { decal: I => { for (let k = 0; k < 3; k++) quad(I, [[-w / 2 + .3, .11, h - .35 - k * .3], [-w / 2 + .3 + (w - .6) * (k === 2 ? .5 : 1), .11, h - .35 - k * .3], [-w / 2 + .3 + (w - .6) * (k === 2 ? .5 : 1), .11, h - .25 - k * .3], [-w / 2 + .3, .11, h - .25 - k * .3]], '#B9BCC6'); } });
}
// faceless figure (billboard); o: {h, body, hat, t (walk), face ±1, arm}
export function figure(iso, x, y, z, o = {}) {
  const step = Math.floor((o.t || 0) * 12) % 2;
  iso.bill(x, y, z, g => person(g, { h: o.h || 2.3, body: o.body || HUE.stone, hat: o.hat, hatColor: '#3A3F48', hair: o.hair ?? '#2E2A30', skin: o.skin || '#C9A182', arm: (o.arm ?? .25) + (o.walk ? step * .3 : 0), face: o.face || 1, bob: o.walk ? step * .04 : 0, tool: o.tool }), { r: 3, bias: o.bias || 0 });
}
// route line on a plane (local coords), drawn to fraction a, with an optional moving token
export function route(iso, pts, a, o = {}) {
  if (a <= 0) return; const { pts: part, p } = polyAt(pts, a);
  iso.line3(part, INK, o.lw || 2.2, { dash: o.dash || [7, 6], off: o.off || 0, layer: o.layer ?? 50, a: o.alpha ?? 1 });
  return p;
}
export function polyLen(pts) { let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]); return L; }
export function polyAt(pts, f) {
  const L = polyLen(pts) * clamp(f); let d = 0; const out = [pts[0]];
  for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); if (d + l >= L) { const u = (L - d) / (l || 1), p = [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)]; out.push(p); return { p, pts: out }; } d += l; out.push(b); }
  return { p: pts[pts.length - 1], pts: out };
}
// a coin token (lying), used on routes
export function coin(iso, x, y, z, o = {}) {
  const s = o.s || 1, c = o.c || HUE.kept; if (s <= .01) return;
  iso.cyl(x, y, z, .75 * s, .26 * s, tri(c, .25, .25), { n: 18 });
  if (iso.cam.k > 12) iso.text3('$', x - .04 * s, y + .04 * s, z + .27 * s, { plane: 'xy', size: 1.0 * s, weight: 700, face: dark(c, .35), align: 'center', base: 'middle', bias: .5 });
}
export function token(iso, x, y, z, o = {}) { const s = o.s || .7; iso.box(x - s / 2, y - s / 2, z, s, s, s, T(o.c || HUE.model)); }

// registry: name -> draw(iso, o) for the stock tableaux and designs (all centred, standing on z = 0)
export const PROPS = { rack, chip, wafer, dataHall, cloud, powerPlant, phone, laptop, monitor, desk, coinStack, cashBrick, vault, bank, tower, factory, house, tree, crate, truck, rocket, hourglass, signpost, tollBooth, barbell, books, press, blocks, neural, clock, calendar, bubble };

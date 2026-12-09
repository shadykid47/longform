// Board dressing for generic acts: a margin ring around the scene's content lot, dressed with neutral site props
// (lamps, shrubs, benches, crates, utility boxes, roof fans, antennae, a paved path with walking figures).
// Pure scenery: no numbers, no money props, no palette hues that carry meaning (sage shrubs, kraft crates, steel greys only).
// Everything is a pure function of t: items land by motion (small drop + squash) as the camera leaves the previous board,
// so a board is already dressed when the camera arrives; LEDs blink, fans turn and figures walk while the act is live.
import { tri, mix, hex, clamp, lerp, seg, eo, eio, hash, TAU } from './engine.js';
import * as P from './props.js';
import { HUE, pale, dark, INK, PAPER } from './pal.js';

const SAGE = '#A9BA9E', SAGE2 = '#93A78A', TRUNK = '#8E6E4E', KRAFT = '#C9A060', WOOD = '#C9A982', STEEL = '#9AA1AE', STEEL2 = '#7B808C', LIGHT = '#B8BDC6';
const LED_ON = '#F4FAFF', LED_OFF = '#59606E';
const t3 = c => tri(c, .22, .26);

// ------------------------------------------------------------ small props (centred, standing on z = 0)
const DP = {
  lamp(I, t, s) {          // thin post with a blinking head
    I.box(-.08, -.08, 0, .16, .16, 2.3, t3(STEEL2));
    const on = hash(s * 7.1 + Math.floor(t * 1.6 + s)) > .35;
    I.box(-.22, -.22, 2.3, .44, .44, .22, t3(on ? LED_ON : LED_OFF));
  },
  shrub(I, t, s) { const r = .55 + hash(s) * .25; I.box(-r, -r, 0, 2 * r, 2 * r, .55 + hash(s + 1) * .3, t3(hash(s + 2) > .5 ? SAGE : SAGE2)); },
  hedge(I, t, s, o) { const L = o.len || 2.4; if (o.alongY) I.box(-.35, -L / 2, 0, .7, L, .6, t3(SAGE2)); else I.box(-L / 2, -.35, 0, L, .7, .6, t3(SAGE2)); },
  tree(I, t, s) { const h = .9 + hash(s) * .5; I.cyl(0, 0, 0, .12, h, tri(TRUNK, .2, .25), { n: 6 }); I.cone(0, 0, h * .7, .75, 1.9 + hash(s + 3) * .6, t3(SAGE2), { n: 8 }); },
  bench(I, t, s, o) {
    const rot = o.alongY ? Math.PI / 2 : 0; I.push(0, 0, 0, rot);
    I.box(-.8, -.25, .35, 1.6, .5, .12, t3(WOOD)); I.box(-.8, .17, .47, 1.6, .1, .4, t3(WOOD));
    I.box(-.7, -.2, 0, .1, .4, .35, t3(STEEL2)); I.box(.6, -.2, 0, .1, .4, .35, t3(STEEL2)); I.pop();
  },
  crate(I, t, s) { const n = 1 + Math.floor(hash(s) * 3); for (let k = 0; k < n; k++) { I.push(k === 2 ? .35 : k * .95 - .45, k === 2 ? 0 : 0, k === 2 ? .85 : 0); P.crate(I, { s: .85, c: KRAFT }); I.pop(); } },
  pallet(I, t, s) { I.box(-.8, -.6, 0, 1.6, 1.2, .18, t3(WOOD)); for (let k = 0; k < 2; k++) I.box(-.7 + k * .75, -.5, .18, .65, 1, .55 + hash(s + k) * .3, t3(LIGHT)); },
  barrel(I, t, s) { for (let k = 0; k < 2; k++) I.cyl(k * .8 - .4, (k % 2) * .3, 0, .34, .85, t3(STEEL), { n: 10 }); },
  utilBox(I, t, s) {       // utility cabinet with two blinking LEDs
    I.box(-.5, -.35, 0, 1, .7, 1.3, t3(LIGHT), { decal: J => { for (let q = 0; q < 2; q++) { const on = hash(s * 3 + q + Math.floor(t * 2.2 + q * .5)) > .45; P.quad(J, [[-.32 + q * .3, .36, 1.0], [-.16 + q * .3, .36, 1.0], [-.16 + q * .3, .36, 1.1], [-.32 + q * .3, .36, 1.1]], on ? LED_ON : LED_OFF); } } });
  },
  fan(I, t, s) {            // rooftop-style unit with a turning fan
    I.box(-.7, -.7, 0, 1.4, 1.4, .7, t3(LIGHT));
    I.cyl(0, 0, .7, .55, .06, t3(STEEL2), { n: 14 });
    const a = t * 5 + s;
    I.add(I.w(0, 0, .8).reduce((p, q) => p + q, 0) + .5, () => {
      const g = I.g; g.save(); g.fillStyle = I.col('#E3E6EA'); for (let b = 0; b < 3; b++) { const u = a + b * TAU / 3; const pts = [[0, 0], [Math.cos(u) * .5, Math.sin(u) * .5], [Math.cos(u + .5) * .45, Math.sin(u + .5) * .45]].map(p => I.L(p[0], p[1], .78)); g.beginPath(); pts.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fill(); } g.restore();
    });
  },
  antenna(I, t, s) {        // lattice mast with a blinking tip
    I.box(-.35, -.35, 0, .7, .7, .3, t3(STEEL2)); I.box(-.06, -.06, .3, .12, .12, 3, t3(STEEL));
    for (let k = 1; k < 4; k++) I.box(-.3, -.04, .3 + k * .7, .6, .08, .06, t3(STEEL));
    const on = Math.floor(t * 1.2 + s) % 2 === 0; I.sphere(0, 0, 3.4, .16, t3(on ? LED_ON : LED_OFF), { hi: false });
  },
  tray(I, t, s, o) {        // cable tray on short legs with sliding light pulses
    const L = o.len || 3;
    const along = o.alongY;
    const bx = (x, y, z, w, d, h, c) => along ? I.box(y, x, z, d, w, h, c) : I.box(x, y, z, w, d, h, c);
    bx(-L / 2, -.2, .5, L, .4, .12, t3(STEEL2));
    for (const x of [-L / 2 + .2, L / 2 - .3]) bx(x, -.05, 0, .1, .1, .5, t3(STEEL2));
    const u = ((t * .6 + hash(s)) % 1) * (L - .4) - L / 2 + .2; bx(u, -.12, .62, .3, .24, .06, t3('#DDE9F5'));
  },
  kiosk(I, t, s) { I.box(-.7, -.6, 0, 1.4, 1.2, 1.4, t3(PAPER)); I.box(-.85, -.75, 1.4, 1.7, 1.5, .16, t3(STEEL2)); },
};
const TALL = new Set(['tree', 'antenna', 'lamp']);
const THEMES = {
  compute: ['fan', 'utilBox', 'tray', 'lamp', 'fan', 'shrub', 'crate', 'utilBox'],
  model: ['antenna', 'bench', 'lamp', 'shrub', 'utilBox', 'tree', 'kiosk', 'shrub'],
  kept: ['tree', 'shrub', 'bench', 'lamp', 'kiosk', 'hedge', 'shrub', 'tree'],
  hero: ['tree', 'shrub', 'lamp', 'bench', 'hedge', 'kiosk', 'shrub', 'tree'],
  cost: ['crate', 'pallet', 'barrel', 'lamp', 'fan', 'crate', 'utilBox', 'shrub'],
  loss: ['crate', 'lamp', 'shrub', 'barrel', 'hedge', 'lamp'],
  stone: ['tree', 'lamp', 'bench', 'shrub', 'utilBox', 'crate', 'hedge', 'fan'],
};

// ------------------------------------------------------------ layout (once per act): ring items + optional path
// A.B = board, A.dress = { pad:{x0,x1,y0,y1}, inner:[x0,y0,x1,y1] }, seed: number. Returns { items, path }.
export function layoutDress(A, seed) {
  const B = A.B, { pad, inner } = A.dress, h = k => hash(seed * 3.17 + k * 1.913), th = THEMES[B.hue] || THEMES.stone;
  const items = []; let n = 0;
  const stepZ = side => (B.step && B.step.side === side ? B.step.dz : 0);
  // per side: a strip [a0,a1] along the side at a fixed coordinate c (ring centre line, kept >= .9 from the outer edge)
  const sides = [
    { side: 'x0', p: pad.x0, alongY: true, c: Math.max(.9, pad.x0 * .5), a0: .8, a1: B.d - .8, back: true },
    { side: 'y0', p: pad.y0, alongY: false, c: Math.max(.9, pad.y0 * .5), a0: .8, a1: B.w - .8, back: true },
    { side: 'x1', p: pad.x1, alongY: true, c: B.w - Math.max(.9, pad.x1 * .5), a0: .8, a1: B.d - .8, back: false },
    { side: 'y1', p: pad.y1, alongY: false, c: B.d - Math.max(.9, pad.y1 * .5), a0: .8, a1: B.w - .8, back: false },
  ];
  // the widest front or side pad (>= 3) gets a paved path with walkers
  let path = null;
  const pc = sides.filter(s => s.p >= 3).sort((a, b) => b.p - a.p)[0];
  if (pc) {
    const off = pc.side.endsWith('0') ? pc.p - 1.1 : B[pc.alongY ? 'w' : 'd'] - pc.p + 1.1;   // close to the content lot
    path = { alongY: pc.alongY, c: off, a0: 1, a1: (pc.alongY ? B.d : B.w) - 1, z: stepZ(pc.side), side: pc.side };
  }
  for (const s of sides) {
    if (s.p < 1.6) continue;
    const z = stepZ(s.side), front = !s.back, gap = (front ? 4.2 : 3.2) + h(n + 50) * 1.6;
    let a = s.a0 + h(n + 9) * 1.2;
    const c = (path && path.side === s.side) ? (s.side.endsWith('0') ? Math.max(.8, (s.p - 1.9) * .5) : (s.alongY ? B.w : B.d) - Math.max(.8, (s.p - 1.9) * .5)) : s.c;
    while (a < s.a1) {
      let kind = th[Math.floor(h(n * 2.3 + 1) * th.length)];
      if (front && (TALL.has(kind) && kind !== 'lamp' || kind === 'hedge' || kind === 'kiosk')) kind = h(n + 31) > .5 ? 'shrub' : 'lamp';   // keep the front low
      if ((kind === 'hedge' || kind === 'tray') && s.p < 2.4) kind = 'shrub';
      if (h(n * 4.1 + 7) < (front ? .45 : .3)) { a += gap * .8; n++; continue; }      // breathing room
      const x = s.alongY ? c : a, y = s.alongY ? a : c;
      items.push({ kind, x, y, z, s: seed + n * 3.3, o: { alongY: s.alongY, len: 2 + h(n + 3) * 1.4 } });
      a += gap * (kind === 'hedge' || kind === 'tray' ? 1.4 : 1); n++;
    }
  }
  // a few small figures standing or strolling in the ring (life), plus walkers on the path
  const walkers = [];
  if (path) { const nw = 1 + Math.floor(h(77) * 2.5); for (let k = 0; k < nw; k++) walkers.push({ ph: h(80 + k), sp: .05 + h(90 + k) * .05, body: [STEEL, '#7E8796', LIGHT, '#8A909C'][k % 4] }); }
  // drop order: back to front, so the ring fills like a wave
  items.sort((p, q) => (p.x + p.y) - (q.x + q.y));
  return { items, path, walkers };
}

// ------------------------------------------------------------ draw (inside iso.push(B.x, B.y, B.z))
export function drawDress(iso, t, A, L, tOn) {
  if (iso.cam.k < 7) return;                                  // far away: plate only
  const B = A.B, [ix0, iy0, ix1, iy1] = A.dress.inner;
  // ground: the content lot reads as a slightly lighter plot with a faint curb; the path is paved
  const lot = hex(mix(pale(HUE[B.hue] || B.hue, .8), '#FFFFFF', .35)), W0 = iso.w(B.w / 2, B.d / 2, 0), base = W0[0] + W0[1] + W0[2] - 990;
  iso.add(base, () => {
    iso.poly([[ix0, iy0], [ix1, iy0], [ix1, iy1], [ix0, iy1]].map(p => iso.L(p[0], p[1], .005)), lot);
    const g = iso.g; g.save(); g.strokeStyle = iso.col(INK, .22); g.lineWidth = 1.3; g.beginPath(); [[ix0, iy0], [ix1, iy0], [ix1, iy1], [ix0, iy1], [ix0, iy0]].forEach((p, k) => { const q = iso.L(p[0], p[1], .01); k ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); }); g.stroke(); g.restore();
  });
  const pth = L.path;
  if (pth) {
    const pa = seg(t, tOn, tOn + .45); if (pa > 0) {
      const a1 = lerp(pth.a0, pth.a1, eo(pa)), wv = .9, z = pth.z + .01;
      iso.add(base + 1, () => {
        const q = pth.alongY ? [[pth.c - wv / 2, pth.a0], [pth.c + wv / 2, pth.a0], [pth.c + wv / 2, a1], [pth.c - wv / 2, a1]] : [[pth.a0, pth.c - wv / 2], [a1, pth.c - wv / 2], [a1, pth.c + wv / 2], [pth.a0, pth.c + wv / 2]];
        iso.poly(q.map(p => iso.L(p[0], p[1], z)), '#DCDFE3');
        if (iso.cam.k < 14) return;
        const g = iso.g; g.save(); g.strokeStyle = iso.col('#C3C7CD'); g.lineWidth = 1;
        for (let u = pth.a0 + .9; u < a1; u += .9) { const A1 = pth.alongY ? iso.L(pth.c - wv / 2, u, z) : iso.L(u, pth.c - wv / 2, z), A2 = pth.alongY ? iso.L(pth.c + wv / 2, u, z) : iso.L(u, pth.c + wv / 2, z); g.beginPath(); g.moveTo(A1[0], A1[1]); g.lineTo(A2[0], A2[1]); g.stroke(); }
        g.restore();
      });
    }
    if (t > tOn + .5) L.walkers.forEach((w, k) => {   // ping-pong along the path, turning at the ends
      const len = pth.a1 - pth.a0 - 1, u = ((t - tOn) * w.sp * 2.2 + w.ph * 2) % 2, f = u < 1 ? u : 2 - u, dirn = u < 1 ? 1 : -1;
      const a = pth.a0 + .5 + f * len, x = pth.alongY ? pth.c + (k % 2 ? .18 : -.18) : a, y = pth.alongY ? a : pth.c + (k % 2 ? .18 : -.18);
      P.figure(iso, x, y, pth.z, { h: 1.7, body: w.body, t: t + k * .37, walk: true, face: (pth.alongY ? -dirn : dirn) });
    });
  }
  const k0 = iso.cam.k;
  L.items.forEach((it, q) => {
    if (k0 < 11 && !TALL.has(it.kind) && it.kind !== 'fan') return;           // mid distance: only the bigger silhouettes
    const tl = tOn + .12 + q * .045;
    P.put(iso, t, tl, it.x, it.y, it.z, I => DP[it.kind](I, t, it.s, it.o), { H: 2.6, fall: .2 });
  });
}

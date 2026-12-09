// Hand designs for ai-startups: scale reveals and bespoke number scenes (Isometric Infographic look).
//   ch03_s018 (+s019)  ~45% -> ~53%: one dollar as 100 cent tiles, the kept share turns mint, then 8 more on "fifty-three"
//   ch08_s004          ~$35B revenue vs $45B / $40B burn: Isotype towers of $1B cubes (from the chart)
//   ch08_s020          -$278B projected free cash flow: a hatched pit dug into the board's corner, pull-out for scale
//   ch09_s006 (+s007, s008)  compute 144% of revenue -> 48%: compute tiles pile onto 100 revenue tiles, the 44 over the
//                      dollar hatched coral; then everything above 48 lifts away
//   ch10_s015          "$20 on top. $725B below": a coin balanced on a capex block, NOT TO SCALE, pull-out reveal
//   ch11_s009          "half a trillion" of future compute: a block of 500 cubes arriving in waves, pull-out
// Also exports kit(K): small helpers shared with stories.js (header card, tile plate, cube towers, hatched boxes).
// Every number on screen comes from the scene JSON (stat.value, chart.y via K.fmt, prompt text); nothing counts up.

export function kit(K) {
  const { U, P, HUE, INK, tri, mix, hex, seg, eo, back, clamp } = K;
  const at = (i, word, fb, n = 0) => K.wtry(i, word, n) ?? fb;
  const tag = s => (K.illus(s) ? 'ILLUSTRATIVE' : K.attrib([s.stat && s.stat.label, s.source, s.prompt, s.chart && s.chart.title].join(' ')));
  // header card, top left (below the HUD)
  const hdr = (g, t, ta, o) => U.header(g, 80, 112, { maxW: 600, ...o }, seg(t, ta, ta + .8));
  // coral, always hatched: a box whose visible faces are hatched coral (drawn as one depth-sorted item)
  function hatchBox(iso, x, y, z, w, d, h, a = 1, layer) {
    const W = iso.w(x + w / 2, y + d / 2, z + h / 2);
    iso.add(W[0] + W[1] + W[2] + .3, () => {
      const g = iso.g, L = p => iso.L(p[0], p[1], p[2]), X = x + w, Y = y + d, Z = z + h;
      g.save(); g.globalAlpha *= a;
      K.hatch(g, [[x, Y, z], [X, Y, z], [X, Y, Z], [x, Y, Z]].map(L), { fill: '#FBE3DC', color: 'rgba(232,115,90,.9)', sp: 5, lw: 1.3, edge: 1 });
      K.hatch(g, [[X, y, z], [X, Y, z], [X, Y, Z], [X, y, Z]].map(L), { fill: '#F6D3C9', color: 'rgba(200,85,62,.9)', sp: 5, lw: 1.3, edge: 1 });
      K.hatch(g, [[x, y, Z], [X, y, Z], [X, Y, Z], [x, Y, Z]].map(L), { fill: '#FDEEE9', color: 'rgba(232,115,90,.75)', sp: 5, lw: 1.1, edge: 1 });
      g.restore();
    }, layer ?? 1);
  }
  // Isotype cube tower: n cubes, cols x rows per layer, cube arrivals arr(k) (drop + squash), colour col
  function cubes(iso, t, o) {
    const { n, cols = 5, rows = 2, x = 0, y = 0, s = .86, p = 1, col } = o;
    for (let k = 0; k < n; k++) {
      const st = P.landing(t, o.arr(k), { H: 4, fall: .22, sq: .15, d: .18 }); if (!st) continue;
      const L = Math.floor(k / (cols * rows)), r = Math.floor((k % (cols * rows)) / cols), c = k % cols;
      iso.box(x + c * p, y + r * p, L * p * .9 + st.dz, s, s, s * .9 * st.sz, tri(typeof col === 'function' ? col(k) : col, .24, .24));
    }
  }
  const towerTop = (n, cols = 5, rows = 2, p = 1) => Math.ceil(n / (cols * rows)) * p * .9;
  return { at, tag, hdr, hatchBox, cubes, towerTop, dressUp };
}

// ---------------------------------------------------------------- margin ring like the generic boards (film.js draws it from
// the act's `dress`: neutral site props via dress.js). Content keeps its own coordinates through a push.
export function dressUp(r, pad = {}, zoom = 1) {
  const P0 = { x0: 2.4, x1: 2.4, y0: 2.4, y1: 2.4, ...pad }, b = r.board || {}, w0 = b.w || 18, d0 = b.d || 18, ox = P0.x0, oy = P0.y0, F = r.frame || {};
  const mv = f => ({ ...f, ...(f.x != null ? { x: f.x + ox } : {}), ...(f.y != null ? { y: f.y + oy } : {}), ...(f.k != null ? { k: f.k * zoom } : {}) });
  const wf = r.world, of = r.overlay;
  return {
    ...r,
    board: { ...b, w: w0 + P0.x0 + P0.x1, d: d0 + P0.y0 + P0.y1 },
    frame: mv({ x: w0 / 2, y: d0 / 2, z: 2, ...F }),
    shots: r.shots && r.shots.map(([ts, f, e]) => [ts, mv(f), e]),
    world: wf && ((iso, t, B) => { iso.push(ox, oy, 0); wf(iso, t, B); iso.pop(); }),
    overlay: of && ((g, iso, t, B, fade) => { iso.push(ox, oy, 0); of(g, iso, t, B, fade); iso.pop(); }),
    dress: { pad: P0, inner: [ox, oy, ox + w0, oy + d0] },
  };
}

// ---------------------------------------------------------------- 100-tile dollar plate (used by several designs)
export function tilePlate(K, iso, t, o) {
  const { tri, P } = K, TILE = 1.0, GAP = 1.38, OFF = .95;
  for (let k = 0; k < (o.n || 100); k++) {
    const r = Math.floor(k / 10) % 10, c = k % 10, lay = Math.floor(k / 100);
    const st = P.landing(t, o.arr(k), { H: 4, fall: .24, sq: .16, d: .18 }); if (!st) continue;
    const lift = o.lift ? o.lift(k) : 0; if (lift > 30) continue;
    const x = o.x + OFF + c * GAP, y = o.y + OFF + r * GAP, z = (o.z0 || 0) + lay * .62 + st.dz + lift, h = .5 * st.sz;
    if (o.hatch && o.hatch(k)) o.kit.hatchBox(iso, x, y, z, TILE, TILE, h);
    else iso.box(x, y, z, TILE, TILE, h, tri(o.col(k), .24, .24));
  }
}
const accelT = (n, a, b, p = .55) => k => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p);

const DESIGNS = {
  // ======================================================== ch03: AI gross margin ~45% (2025) -> ~53% (2026 projected)
  ch03_s018(K, i, s) {
    const { U, HUE, mix, hex, seg, ev } = K, k = kit(K), S = K.S, s2 = S[i + 1];
    if (!s2 || s2.type !== 'stat') throw new Error('expects the ~53% stat next');
    const p1 = parseFloat(String(s.stat.value).replace(/[^\d.]/g, '')), p2 = parseFloat(String(s2.stat.value).replace(/[^\d.]/g, ''));
    if (!(p1 > 0 && p2 > p1 && p2 <= 100)) throw new Error('values');
    const t0 = K.t0s(i), tA = t0 + .3, tN1 = k.at(i, 'forty-five', t0 + 3.2), tN2 = k.at(i + 1, 'fifty-three', K.t0s(i + 1) + 1.6);
    const arr = accelT(100, tA, tA + 1.6), keep1 = j => tN1 - .5 + (j / p1) * .6, keep2 = j => tN2 - .15 + ((j - p1) / (p2 - p1)) * .35;
    ev(tA, 'rattle', { gain: .6 }); ev(tN1, 'note', { m: 72 }); ev(tN2, 'note', { m: 76 }); ev(t0 + .2, 'paper', { gain: .6 });
    const col = (j, t) => { const kept = j < p1 ? seg(t, keep1(j), keep1(j) + .1) : j < p2 ? seg(t, keep2(j), keep2(j) + .1) : 0; return hex(mix(HUE.cost, HUE.kept, kept)); };
    return {
      span: 2,
      board: { w: 18, d: 18, hue: 'kept', name: 'EACH $1 OF AI REVENUE' },
      frame: { x: 9, y: 9, z: 0, k: 28, sx: -60, sy: 40 },
      motion: 'zoom_in',
      world(iso, t) { tilePlate(K, iso, t, { x: 1.3, y: 1.3, arr, col: j => col(j, t) }); },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'AI product gross margin', sub: 'Kept from each dollar after the direct cost of delivering it' });
        U.card(g, 80, 330, 470, 132, seg(t, tA + .5, tA + 1));
        U.keyRow(g, 108, 372, HUE.cost, '1 tile = 1¢: direct cost', seg(t, tA + .6, tA + 1.1));
        U.keyRow(g, 108, 420, HUE.kept, '1 tile = 1¢: gross margin', seg(t, tN1 - .4, tN1 + .1));
        const [ax, ay] = iso.L(1.3 + 13.8, 1.3, .5);
        U.pinAt(g, ax, ay, { a: seg(t, tN1, tN1 + .6), up: 210, dir: 1, len: 40, lines: ['GROSS MARGIN · 2025'], ts: 22, num: s.stat.value, ns: 64 });
        if (t > tN1) U.srcChip(g, ax + 52, ay - 120, s.source, seg(t, tN1 + .3, tN1 + .8));
        const [bx, by] = iso.L(1.3 + 13.8, 1.3 + 13.8 * .45, .5);
        U.pinAt(g, bx, by, { a: seg(t, tN2, tN2 + .6), up: 50, dir: 1, len: 40, lines: ['2026'], ts: 22, num: s2.stat.value, ns: 56 });
        if (t > tN2) { U.stamp(g, bx + 52, by + 52, 'PROJECTED', seg(t, tN2 + .3, tN2 + .7)); U.srcChip(g, bx + 52, by + 84, s2.source, seg(t, tN2 + .4, tN2 + .9)); }
      },
    };
  },

  // ======================================================== ch08: OpenAI ~$35B revenue vs $45B (2026) / $40B (2027) burn
  ch08_s004(K, i, s) {
    const { U, HUE, seg, ev } = K, k = kit(K), ch = s.chart;
    if (!ch || ch.y.length !== 3 || ch.y.some(v => !(v > 0 && v < 200 && Number.isInteger(v)))) throw new Error('chart');
    const t0 = K.t0s(i), tR = k.at(i, 'thirty-five', t0 + 2), tB = t0 + .5, tC = k.at(i, 'forty', t0 + 5.5);
    const TA = [tR, tB, tC], X = [1.5, 9.5, 17.5], COL = ch.x.map(x => HUE[K.hueOf(x)] || HUE.stone);
    const arrs = TA.map((ta, j) => accelT(ch.y[j], ta - .6, ta + .9, .6));
    ev(tB, 'rattle', { gain: .6 }); ev(tR, 'rattle', { gain: .6 }); ev(tC, 'rattle', { gain: .6 }); ev(t0 + .15, 'paper', { gain: .6 });
    return {
      board: { w: 24, d: 10, hue: 'cost', name: 'OPENAI' },
      frame: { x: 12, y: 5, z: 3, k: 30, sx: -120, sy: 70 },
      motion: 'zoom_in',
      world(iso, t) { [0, 1, 2].forEach(j => k.cubes(iso, t, { n: ch.y[j], x: X[j], y: 2.5, arr: arrs[j], col: COL[j] })); },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: ch.title, source: s.source });
        U.card(g, 80, 330, 400, 70, seg(t, t0 + .6, t0 + 1.1)); U.keyRow(g, 108, 366, HUE.stone, '1 cube = $1B', seg(t, t0 + .7, t0 + 1.2));
        [0, 1, 2].forEach(j => {
          const [ax, ay] = iso.L(X[j] + 2.2, 2.5, k.towerTop(ch.y[j]) + .2);
          U.pinAt(g, ax, ay, { a: seg(t, TA[j] + .6, TA[j] + 1.2), up: [70, 150, 70][j], dir: j === 0 ? -1 : 1, len: 36, lines: [String(ch.x[j]).toUpperCase()], ts: 22, num: '~' + K.fmt(ch.y[j], ch.unit), ns: 48, dot: K.hueOf(ch.x[j]) });
        });
      },
    };
  },

  // ======================================================== ch08: −$278B projected negative free cash flow 2026-2030
  ch08_s020(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, ev } = K, k = kit(K);
    if (!/^[−-]\$\d/.test(s.stat.value)) throw new Error('value');
    const t0 = K.t0s(i), tD = k.at(i, 'negative', t0 + 4), tN = k.at(i, 'two', t0 + 2.5), tE = k.at(i, '2030.', null) ?? k.at(i, '2030', t0 + 8);
    const D = 14, X0 = 9, Y0 = 9;                              // pit in the board's front corner, cut open on the two front faces
    const depth = t => D * eo(seg(t, tN - .2, tD + 1.2));
    ev(tN - .2, 'servo', { gain: .7 }); ev(tD, 'thud', { gain: 1 }); ev(t0 + .2, 'paper', { gain: .6 }); ev(tN + .5, 'stamp', { gain: .6 });
    return {
      board: { w: 18, d: 18, hue: 'loss', name: 'OPENAI FORECAST' },
      frame: { x: 12, y: 12, z: 1, k: 42, sx: -250, sy: -60 },
      motion: 'hold',
      shots: [[tN - .1, { x: 12, y: 12, z: 1, k: 42, sx: -250, sy: -60 }], [tD + 1.4, { x: 11, y: 11, z: -6, k: 21, sx: -260, sy: 40 }], [tE + .5, { x: 11, y: 11, z: -6.5, k: 20, sx: -260, sy: 40 }]],
      world(iso, t) {
        const d = depth(t);
        P.figure(iso, X0 - 1.2, Y0 + 3, 0, { body: HUE.stone, t, face: 1, arm: .2 });
        iso.box(2, 2, 0, 4, 4, .8, tri(HUE.cost)); P.put(iso, t, t0 + .3, 4, 4, .8, I => P.coinStack(I, { n: 4, c: HUE.kept }));
        if (d < .05) return;
        const W = iso.w(18, 18, -d / 2);
        iso.add(W[0] + W[1] + W[2] + 50, () => {              // the cut: section faces down the board's front edges, dark mouth on top
          const g = iso.g, L = p => iso.L(p[0], p[1], p[2]);
          K.hatch(g, [[X0, 18, 0], [18, 18, 0], [18, 18, -d], [X0, 18, -d]].map(L), { fill: '#FBE3DC', color: 'rgba(232,115,90,.9)', sp: 6, lw: 1.5, edge: 1.5 });
          K.hatch(g, [[18, Y0, 0], [18, 18, 0], [18, 18, -d], [18, Y0, -d]].map(L), { fill: '#F6D3C9', color: 'rgba(200,85,62,.9)', sp: 6, lw: 1.5, edge: 1.5 });
          const mouth = [[X0, Y0, .02], [18, Y0, .02], [18, 18, .02], [X0, 18, .02]].map(L);   // the hole: far walls seen through the mouth
          g.save(); g.beginPath(); mouth.forEach((p, j) => j ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fillStyle = '#5E2C24'; g.fill(); g.clip();
          K.hatch(g, [[X0, Y0, 0], [X0, 18, 0], [X0, 18, -d], [X0, Y0, -d]].map(L), { fill: '#B4543F', color: 'rgba(80,30,24,.55)', sp: 6, lw: 1.2, edge: .01 });
          K.hatch(g, [[X0, Y0, 0], [18, Y0, 0], [18, Y0, -d], [X0, Y0, -d]].map(L), { fill: '#C9634C', color: 'rgba(80,30,24,.5)', sp: 6, lw: 1.2, edge: .01 });
          g.restore(); g.save(); g.strokeStyle = INK; g.lineWidth = 2; g.beginPath(); mouth.forEach((p, j) => j ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.stroke(); g.restore();
          g.save(); g.strokeStyle = INK; g.lineWidth = 2; g.setLineDash([6, 4]); g.beginPath(); [[X0, Y0, 0], [X0, Y0, -d], [18, Y0, -d], [18, 18, -d], [X0, 18, -d], [X0, Y0, -d]].map(L).forEach((p, j) => j ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); g.restore();
        }, iso.L0 + 5);
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'OpenAI free cash flow', sub: s.stat.label, stamp: k.tag(s) || 'PROJECTED', source: s.source, maxW: 560 });
        const d = depth(t), [ax, ay] = iso.L(18, 18, -d);
        U.pinAt(g, ax, ay, { a: seg(t, tD - .1, tD + .6), up: 40, dir: 1, len: 50, lines: ['BELOW ZERO'], ts: 22, num: s.stat.value, ns: 84, dot: 'loss' });
        const [zx, zy] = iso.L(18, 9, 0);
        U.pinAt(g, zx, zy, { a: seg(t, tN, tN + .6), up: 70, dir: 1, len: 40, lines: ['ZERO'], ts: 22 });
      },
    };
  },

  // ======================================================== ch09: compute 144% of revenue (Q4 2025) -> 48% (Q2 2026)
  ch09_s006(K, i, s) {
    const { U, HUE, seg, ev } = K, k = kit(K), S = K.S, s7 = S[i + 1], s8 = S[i + 2];
    if (!s8 || s8.type !== 'chart' || s8.chart.y.length !== 2) throw new Error('order');
    const [v1, v2] = s8.chart.y, p1 = parseFloat(s.stat.value);
    if (p1 !== v1 || v1 <= 100 || v2 >= 100) throw new Error('values');
    const t0 = K.t0s(i), tRev = t0 + .3, tC = k.at(i, 'compute', t0 + 2.4), tP = k.at(i, 'percent', t0 + 6.2), t44 = k.at(i + 1, 'forty-four', K.t0s(i + 1) + 1.5);
    const t48 = k.at(i + 2, 'forty-eight', K.t0s(i + 2) + 3);
    const arrR = accelT(100, tRev, tRev + 1.3), arrC = accelT(v1, tC, tP, .6), lift = j => j < v2 ? 0 : Math.max(0, (16 * (t - t48 + .2 + (v1 - j) * .004)));
    let t = 0;
    ev(tRev, 'rattle', { gain: .5 }); ev(tC, 'rattle', { gain: .6 }); ev(tP - .3, 'rattle', { gain: .7 }); ev(tP, 'note', { m: 79 }); ev(t48, 'servo', { gain: .7, up: 1 }); ev(t48 + .6, 'note', { m: 72 });
    return {
      span: 3,
      board: { w: 18, d: 18, hue: 'compute', name: 'EACH $1 OF ANTHROPIC REVENUE' },
      frame: { x: 9, y: 9, z: 1, k: 29, sx: -240, sy: 40 },
      motion: 'zoom_in', drift: .5,
      world(iso, tt) {
        t = tt;
        tilePlate(K, iso, tt, { x: 1.3, y: 1.3, arr: arrR, col: () => HUE.kept });
        tilePlate(K, iso, tt, { x: 1.3, y: 1.3, z0: .62, n: v1, arr: arrC, col: () => HUE.compute, hatch: j => j >= 100, kit: k, lift: j => j < v2 ? 0 : Math.max(0, 22 * (tt - t48 - .1 + (v1 - j) * .003)) });
      },
      overlay(g, iso, tt) {
        k.hdr(g, tt, t0 + .1, { title: 'Compute & infrastructure cost', sub: 'as a share of revenue', source: s.source, maxW: 560 });
        U.card(g, 80, 350, 470, 176, seg(tt, tRev + .4, tRev + .9));
        U.keyRow(g, 108, 392, HUE.kept, '1 tile = 1¢ of revenue', seg(tt, tRev + .5, tRev + 1));
        U.keyRow(g, 108, 438, HUE.compute, '1 tile = 1¢ of compute cost', seg(tt, tC, tC + .5));
        U.keyRow(g, 108, 484, HUE.loss, 'compute beyond the dollar', seg(tt, tP - .4, tP + .1), { hatch: true });
        const fo1 = 1 - seg(tt, t48 - .3, t48);
        const [ax, ay] = iso.L(15.1, 1.3, 2.2);
        g.save(); g.globalAlpha *= fo1; U.pinAt(g, ax, ay, { a: seg(tt, tP, tP + .6), up: 170, dir: 1, len: 40, lines: [s8.chart.x[0].toUpperCase()], ts: 22, num: s.stat.value, ns: 72, note: tt > t44 - .2 ? '$1.44 of compute per $1' : null, noteSize: 26 }); g.restore();
        const [bx, by] = iso.L(15.1, 1.3 + 13.8 * .48, 1.2);
        U.pinAt(g, bx, by, { a: seg(tt, t48 + .4, t48 + 1), up: 150, dir: 1, len: 40, lines: [s8.chart.x[1].toUpperCase()], ts: 22, num: K.fmt(v2, s8.chart.unit), ns: 72 });
        if (tt > t48 + .6) U.srcChip(g, bx + 52, by - 40, s8.source, seg(tt, t48 + .7, t48 + 1.1));
      },
    };
  },

  // ======================================================== ch10: "$20 on top. $725B below. Enough?"
  ch10_s015(K, i, s) {
    const { U, P, HUE, INK, tri, seg, ev } = K, k = kit(K);
    const m = String(s.prompt).match(/(\$\d+)\s+on top\.\s+(\$\d+B)\s+below/i); if (!m) throw new Error('prompt');
    const t0 = K.t0s(i), tTop = t0 + .4, tBlk = k.at(i, 'cover', t0 + 3), tQ = k.at(i, 'question', t0 + 5.5);
    ev(tTop, 'coin', { gain: .9 }); ev(tBlk - .4, 'servo', { gain: .7, up: 1 }); ev(tBlk + .2, 'thud', { gain: 1 }); ev(tQ, 'note', { m: 67 });
    const H = 9, rise = t => P.rising(t, tBlk - .5, .8);
    return {
      board: { w: 18, d: 18, hue: 'cost', name: 'THE WHOLE CHAIN' },
      frame: { x: 9, y: 9, z: H + 1, k: 70, sx: -0, sy: 40 },
      motion: 'hold',
      shots: [[tBlk - .6, { x: 9, y: 9, z: H + 1, k: 64, sx: -0, sy: 40 }], [tBlk + .9, { x: 9, y: 9, z: 5, k: 24, sx: -220, sy: 60 }], [tQ + 2, { x: 9, y: 9, z: 5, k: 23, sx: -220, sy: 60 }]],
      world(iso, t) {
        const r = rise(t), h = r ? H * r.sz : 0;
        if (r) iso.box(2.5, 2.5, 0, 13, 13, h, tri(HUE.cost), { decal: I => { if (iso.cam.k < 10) return; for (let j = 1; j < 6; j++) P.quad(I, [[2.5 + j * 2.2, 15.51, .4], [2.5 + j * 2.2 + .25, 15.51, .4], [2.5 + j * 2.2 + .25, 15.51, h - .4], [2.5 + j * 2.2, 15.51, h - .4]], K.dark('cost', .25)); } });
        P.put(iso, t, tTop, 9, 9, Math.max(h, H) + .02, I => P.coin(I, 0, 0, 0, { s: 1, c: HUE.kept }));
        if (!r) iso.line3([[2.5, 2.5, 0], [15.5, 2.5, 0], [15.5, 15.5, 0], [2.5, 15.5, 0], [2.5, 2.5, 0]], INK, 1.6, { dash: [6, 5], a: .5 });
      },
      overlay(g, iso, t) {
        const r = rise(t), h = Math.max(r ? H * r.sz : 0, H);
        const [cx, cy] = iso.L(9, 9, h + .3);
        U.pinAt(g, cx, cy, { a: seg(t, tTop + .2, tTop + .8), up: 90, dir: 1, len: 40, lines: ['WHAT YOU PAY'], ts: 22, num: m[1], ns: 56, dot: 'kept' });
        if (t > tBlk) {
          k.hdr(g, t, tBlk + .3, { title: 'Enough?', sub: 'Big Tech capex 2026 under one subscription', source: s.source, maxW: 540 });
          const [bx, by] = iso.L(15.5, 2.5, h * .55);
          U.pinAt(g, bx, by, { a: seg(t, tBlk + .5, tBlk + 1.1), up: 30, dir: 1, len: 50, lines: ['PLANNED CAPEX BELOW'], ts: 22, num: m[2], ns: 64, dot: 'cost' });
          U.stamp(g, 108, 400, 'NOT TO SCALE', seg(t, tBlk + 1, tBlk + 1.4));
        }
      },
    };
  },

  // ======================================================== ch11: half a trillion dollars of future compute
  ch11_s009(K, i, s) {
    const { U, HUE, seg, ev } = K, k = kit(K);
    if (!/½\s*trillion/.test(s.stat.value)) throw new Error('value');
    const t0 = K.t0s(i), tH = k.at(i, 'half', t0 + 3.6), tU = k.at(i, 'control,', null) ?? k.at(i, 'control', t0 + 2);
    const N = 500, arr = j => j === 0 ? t0 + .4 : tH - .9 + 2.0 * Math.pow((j - 1) / (N - 2), .5) + (j % 10) * .004;
    ev(t0 + .4, 'block', { gain: .8 }); ev(tH - .9, 'rattle', { gain: .7 }); ev(tH, 'rattle', { gain: .9 }); ev(tH + .9, 'thud', { gain: .9 });
    return {
      board: { w: 16, d: 16, hue: 'cost', name: 'SIGNED UP FOR' },
      frame: { x: 3.4, y: 3.4, z: .4, k: 64, sx: -0, sy: 20 },
      motion: 'hold',
      shots: [[tH - 1, { x: 3.4, y: 3.4, z: .4, k: 60, sx: -0, sy: 20 }], [tH + 1.4, { x: 8, y: 8, z: 3, k: 26, sx: -220, sy: 30 }], [K.t1s(i), { x: 8, y: 8, z: 3, k: 24.5, sx: -220, sy: 30 }]],
      world(iso, t) {
        k.cubes(iso, t, { n: N, cols: 10, rows: 10, x: 3, y: 3, arr, col: j => (j === 0 ? K.dark('cost', .05) : HUE.cost) });
        K.P.figure(iso, 2, 14.2, 0, { body: HUE.stone, t, face: 1, arm: .2 });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Anthropic: future compute', sub: s.stat.label, source: s.source, maxW: 540 });
        const [ax, ay] = iso.L(13, 3, 4.5);
        U.pinAt(g, ax, ay, { a: seg(t, tH, tH + .6), up: 80, dir: 1, len: 50, lines: ['SIGNED UP FOR'], ts: 22, num: s.stat.value, ns: 72, note: 'dollars of future compute', noteSize: 26, dot: 'cost' });
      },
    };
  },
};

// every design gets the dressed margin ring of the generic boards
const PADS = { ch08_s020: { x1: 0, y1: 0 } };            // the pit is cut into the board's front corner: no ring there
for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => dressUp(f(K, i, s), PADS[id]); }
export default DESIGNS;

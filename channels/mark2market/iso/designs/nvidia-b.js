// Hand designs for nvidia-doc ch04-ch05 (Isometric Dossier look). index.js gates this file to nvidia-doc.
//   ch04_s011            ~30 days of cash: a causeway of 30 day-tiles laid in front of the NVIDIA block, then it stops
//   ch04_s015            Sega converts the payment it owed into a $5M investment: the slip turns into coins and crosses over
//   ch04_s016 (+s017)    team ~100 -> ~40 (from the chart), then the 40 gather round one new chip "for triangles"
//   ch05_s003 (+s004)    CPU vs GPU: one big core takes problems one at a time; a field of small cores all fire at once
//   ch05_s012            ≈$12B R&D 2006-2017: one cube, pull-out, then the rest of the tower (1 cube ≈ $1B)
//   ch05_s030 (+s031)    the moat: software, tools, habits rise as rings round the chip; developers on them; a rival's
//                        route stops at the wall: switching means rewriting
// Every number on screen comes from the scene JSON (stat.value / chart.y) or the narration; nothing counts up.
import { kit, dressUp } from './numbers.js';

const accelT = (n, a, b, p = .55) => k => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p);
const num = v => parseFloat(String(v).replace(/[^\d.]/g, ''));

// small faceless person token (Isotype): body cylinder + head
function token(K, iso, x, y, z, c, s = 1) {
  iso.cyl(x, y, z, .28 * s, .62 * s, K.tri(c, .24, .26), { n: 10 });
  iso.sphere(x, y, z + .86 * s, .22 * s, K.tri(c, .2, .24));
}

const DESIGNS = {
  // ======================================================== ch04: roughly thirty days of cash left
  ch04_s011(K, i, s) {
    const { U, HUE, INK, PAPER, tri, seg, eo, ev } = K, k = kit(K);
    const n = Math.round(num(s.stat.value));
    if (!(n >= 10 && n <= 60) || !/day/i.test(s.stat.value)) throw new Error('value');
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tSega = k.at(i, 'needed', t0 + 1.9), tLine = k.at(i, '1990s', t0 + 3.4), tN = k.at(i, 'thirty', t0 + 5.3), tL = k.at(i, 'left', t0 + 6.6);
    const X0 = 3.4, PIT = .72, Y = 3.6, HC = 1.0, XE = X0 + n * PIT + .2;             // causeway x 0..XE, tiles from X0
    const arr = accelT(n, tN - .5, tL - .05, .6);
    ev(t0 + .15, 'paper', { gain: .6 }); ev(t0 + .4, 'block', { gain: .8 }); ev(tLine, 'pen', { d: .6 });
    ev(tN - .5, 'rattle', { gain: .6 }); ev(tN + .3, 'rattle', { gain: .5 }); ev(tL + .1, 'thud', { gain: .9 }); ev(tL + .5, 'note', { m: 64 });
    const W = XE + 2.2;
    return dressUp({
      board: { w: W, d: 10, hue: 'cost', name: 'NVIDIA · MID-1990S' },
      frame: { x: 3.5, y: 4.2, z: 1.2, k: 44, sx: -60, sy: 40 },
      motion: 'hold',
      shots: [[tN - .6, { x: 6, y: 5, z: 1.5, k: 42, sx: -60, sy: 40 }], [tL + .3, { x: W / 2, y: 5, z: 1, k: 33, sx: -120, sy: 60 }], [t1, { x: W / 2, y: 5, z: 1, k: 32, sx: -120, sy: 60 }]],
      world(iso, t) {
        // the causeway: outline leads, then the slab rises
        const la = seg(t, tLine - .1, tLine + .6);
        const lo = 1 - seg(t, tLine + .6, tLine + 1.1);
        if (la > 0 && lo > 0) K.P.route(iso, [[0, Y, 0], [XE, Y, 0], [XE, Y + 3, 0], [0, Y + 3, 0], [0, Y, 0]], la, { layer: iso.L0 + .5, alpha: lo });
        const r = K.P.rising(t, tLine + .3, .5);
        if (r) {                                                  // sliced so every tile sorts with the slab under it
          const c3 = tri(K.pale('kept', .45), .22, .26), xs = [0, X0, ...Array.from({ length: n }, (_, j) => X0 + (j + 1) * PIT)];
          xs[xs.length - 1] = XE;
          for (let q = 0; q < xs.length - 1; q++) iso.box(xs[q], Y, 0, xs[q + 1] - xs[q], 3, HC * r.sz, c3);
        }
        // beyond the end: dashed ground where the road would go, never built
        if (t > tL) iso.line3([[XE + .3, Y, 0], [W - .2, Y, 0], [W - .2, Y + 3, 0], [XE + .3, Y + 3, 0]], INK, 1.6, { dash: [5, 6], a: .55 * seg(t, tL, tL + .5) });
        // NVIDIA block at the start
        K.P.put(iso, t, t0 + .4, 1.6, Y + 1.5, r ? HC * r.sz : 0, I => I.box(-1.2, -1.2, 0, 2.4, 2.4, 2.2, tri(HUE.hero, .22, .26)));
        // the day tiles: calendar pages laid one after another
        for (let j = 0; j < n; j++) {
          const st = K.P.landing(t, arr(j), { H: 4, fall: .2, sq: .2, d: .16 }); if (!st) continue;
          const x = X0 + j * PIT;
          iso.box(x, Y + .35, HC + st.dz, .58, 2.3, .22 * st.sz, tri(PAPER, .14, .3));
          iso.box(x, Y + .35, HC + .22 * st.sz + st.dz, .58, .28, .06, tri(INK, .2, .2));
        }
        // the Sega chip at the back: arrives, then greys (it won't work)
        K.P.put(iso, t, tSega - .1, 3.2, 1.6, 0, I => { I.box(-1.3, -.9, 0, 2.6, 1.8, .35, tri(K.pale('stone', .1), .2, .26)); I.box(-.6, -.45, .35, 1.2, .9, .25, tri(HUE.cost, .2, .26)); });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'NVIDIA, mid-1990s', sub: 'Cash left, counted in days', source: s.source, maxW: 540 });
        U.card(g, 80, 360, 380, 70, seg(t, tN - .4, tN + .1));
        U.keyRow(g, 108, 396, K.PAPER, '1 page = 1 day of cash', seg(t, tN - .3, tN + .2));
        const [cx, cy] = iso.L(3.2, 1.6, .6);
        U.pinAt(g, cx, cy, { a: seg(t, tSega, tSega + .6) * (1 - seg(t, tN - .6, tN - .2)), up: 90, dir: -1, len: 36, lines: ['THE CHIP FOR SEGA', "WASN'T GOING TO WORK"], ts: 22 });
        const [ax, ay] = iso.L(XE, Y + 1.5, HC + .3);
        U.pinAt(g, ax, ay, { a: seg(t, tL, tL + .6), up: 150, dir: 1, len: 40, lines: [String(s.stat.label).toUpperCase()], ts: 22, num: s.stat.value, ns: 72, note: 'then nothing', noteSize: 26 });
      },
    }, { x0: 1.5, x1: 1.5, y0: 1.5, y1: 1.5 });
  },

  // ======================================================== ch04: Sega converts the payment it owed into a $5M investment
  ch04_s015(K, i, s) {
    const { U, P, HUE, INK, PAPER, tri, seg, eio, ev } = K, k = kit(K);
    if (!/^\$\d/.test(s.stat.value)) throw new Error('value');
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tPay = k.at(i, 'payment', t0 + 1), tFive = k.at(i, 'five-million-dollar', t0 + 2), tInv = k.at(i, 'investment', t0 + 2.4), tYes = k.at(i, 'yes', t0 + 5.9);
    const tArr = Math.min(tInv + 1.2, tYes - .4);
    const A = [4, 6], B = [16, 6];
    const morph = t => eio(seg(t, tFive - .15, tFive + .35)), go = t => eio(seg(t, tInv, tArr));
    const pos = t => { const u = go(t); return [A[0] + (B[0] - A[0]) * u, 6, Math.sin(u * Math.PI) * 2.6]; };
    if (K.canUse('coinStack')) K.use('coinStack');
    ev(t0 + .15, 'paper', { gain: .6 }); ev(tPay, 'paper', { gain: .7 }); ev(tFive, 'clink', { gain: .9 }); ev(tInv + .1, 'slide', { gain: .7 }); ev(tArr, 'coin', { gain: 1 }); ev(tYes, 'pen', { d: .8 });
    return dressUp({
      board: { w: 20, d: 12, hue: 'kept', name: 'THE DEAL' },
      frame: { x: 10, y: 6, z: 1.5, k: 36, sx: -130, sy: 60 },
      motion: 'zoom_in', drift: .4,
      world(iso, t) {
        // the two companies (plain blocks; names on pins)
        P.put(iso, t, t0 + .2, A[0], A[1], 0, I => { I.box(-1.6, -1.6, 0, 3.2, 3.2, 2.6, tri(K.pale('stone', .05), .22, .26)); });
        P.put(iso, t, t0 + .45, B[0], B[1], 0, I => { I.box(-1.6, -1.6, 0, 3.2, 3.2, 2.6, tri(HUE.hero, .22, .26)); });
        // the route between them leads
        const la = seg(t, t0 + .5, t0 + 1.2);
        if (la > 0) P.route(iso, [[A[0] + 1.8, 6, .05], [B[0] - 2.6, 6, .05]], la, { layer: iso.L0 + .5 });
        // payment slip on Sega's roof -> folds into a coin stack -> crosses to NVIDIA
        const m = morph(t);
        if (t > tPay - .2 && m < 1) P.put(iso, t, tPay, A[0], A[1], 2.6, I => I.box(-1, -.7, 0, 2, 1.4, .12 * (1 - m) + .01, tri(PAPER, .14, .3)));
        if (m > 0) {
          const [x, y, z] = t < tInv ? [A[0], A[1], 2.6] : (() => { const p = pos(t); const u = go(t); return [p[0], p[1], 2.6 * (1 - u) + 2.6 * u + p[2]]; })();
          iso.push(x, y, z, 0, Math.max(.01, m)); P.coinStack(iso, { n: 6, c: HUE.kept, r: .7 }); iso.pop();
        }
      },
      overlay(g, iso, t, B_, fade) {
        k.hdr(g, t, t0 + .1, { title: 'Payment owed, turned into equity', sub: String(s.stat.label), source: s.source, maxW: 560 });
        const [ax, ay] = iso.L(A[0] - 1.6, A[1] + 1.6, 1.2), [bx, by] = iso.L(B[0] - 1.6, B[1] + 1.6, 1.2);
        U.pinAt(g, ax, ay, { a: seg(t, t0 + .3, t0 + .9), up: -80, dir: -1, len: 34, lines: ['SEGA'], ts: 24 });
        U.pinAt(g, bx, by, { a: seg(t, t0 + .55, t0 + 1.1), up: -80, dir: -1, len: 34, lines: ['NVIDIA'], ts: 24, dot: 'hero' });
        const [px, py] = iso.L(A[0], A[1], 2.8);
        U.pinAt(g, px, py, { a: seg(t, tPay + .1, tPay + .5) * (1 - seg(t, tFive - .1, tFive + .2)), up: 110, dir: 1, len: 34, lines: ['PAYMENT SEGA OWED'], ts: 22 });
        if (t > tArr - .1) {
          const [cx, cy] = iso.L(B[0], B[1], 4.4);
          U.pinAt(g, cx, cy, { a: seg(t, tArr, tArr + .6), up: 170, dir: -1, len: 40, lines: ['INVESTMENT'], ts: 22, num: s.stat.value, ns: 72, dot: 'kept' });
          U.pencilNote(g, t, tYes - .1, { cx: cx, cy: cy - 10, r: 70, note: 'Irimajiri said yes', nx: cx + 90, ny: cy + 90, size: 40 });
        }
      },
    });
  },

  // ======================================================== ch04: team ~100 -> ~40, then everything into one triangle chip
  ch04_s016(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eio, hash, ev } = K, k = kit(K), ch = s.chart, s2 = K.S[i + 1];
    if (!ch || ch.y.length !== 2 || !(ch.y[0] > ch.y[1]) || ch.y[0] > 150 || !Number.isInteger(ch.y[0]) || !Number.isInteger(ch.y[1])) throw new Error('chart');
    if (!s2 || !/triangle/i.test(s2.text)) throw new Error('order');
    const N0 = ch.y[0], N1 = ch.y[1], sp = K.S[i - 1];
    const sixNote = (sp && sp.stat && /^\$\d/.test(sp.stat.value) ? sp.stat.value : 'The money') + ' bought about six months';
    const t0 = K.t0s(i), tSix = k.at(i, 'six', t0 + 2.3), tH = k.at(i, 'hundred', t0 + 5.7), tF = k.at(i, 'forty', t0 + 6.8);
    const tE = k.at(i + 1, 'everything', K.t0s(i + 1) + .7), tT = k.at(i + 1, 'triangles', K.t0s(i + 1) + 2.5), t1 = K.t1s(i + 1);
    const arr = accelT(N0, t0 + .3, t0 + 2.0, .6), tG = Math.max(tE + .3, tF + 1.4);
    // which tokens stay: the N1 with the lowest hash rank
    const order = [...Array(N0).keys()].sort((a, b) => hash(a * 7.13 + 1) - hash(b * 7.13 + 1)), stay = new Set(order.slice(0, N1));
    const rankOf = new Map(order.map((j, r) => [j, r]));
    const cols = Math.ceil(Math.sqrt(N0)), PIT = 1.3, G0 = 9 - (cols - 1) * PIT / 2;
    const grid = j => [G0 + (j % cols) * PIT, G0 + Math.floor(j / cols) * PIT];
    const stayIdx = new Map([...stay].sort((a, b) => a - b).map((j, q) => [j, q]));
    const ring = q => { const ring2 = q < 16 ? 0 : 1, m = ring2 ? N1 - 16 : 16, idx = ring2 ? q - 16 : q, R = ring2 ? 6.4 : 4.6, a = idx / m * Math.PI * 2 + ring2 * .2; return [9 + Math.cos(a) * R, 9 + Math.sin(a) * R]; };
    const useChip = K.canUse('chip'); if (useChip) K.use('chip');
    ev(t0 + .15, 'paper', { gain: .6 }); ev(t0 + .3, 'rattle', { gain: .6 }); ev(tSix, 'pen', { d: .6 }); ev(tH, 'note', { m: 72 });
    ev(tF - .1, 'servo', { gain: .6, up: 1 }); ev(tF + .4, 'note', { m: 64 }); ev(tE, 'slide', { gain: .6 }); ev(tT - .1, 'clink', { gain: 1 });
    return dressUp({
      span: 2,
      board: { w: 18, d: 18, hue: 'stone', name: 'NVIDIA TEAM' },
      frame: { x: 9, y: 9, z: 1, k: 30, sx: -200, sy: 50 },
      motion: 'zoom_in', drift: .4,
      shots: [[tE - .2, { x: 9, y: 9, z: 1, k: 31, sx: -200, sy: 50 }], [tT + .6, { x: 9, y: 9, z: 1.5, k: 34, sx: -200, sy: 40 }], [t1, { x: 9, y: 9, z: 1.5, k: 35, sx: -200, sy: 40 }]],
      world(iso, t) {
        const gather = eio(seg(t, tG, tT + .2));
        for (let j = 0; j < N0; j++) {
          const st = P.landing(t, arr(j), { H: 3, fall: .2, sq: .2, d: .16 }); if (!st) continue;
          let [x, y] = grid(j), z = st.dz;
          if (!stay.has(j)) {                                    // leaves on "forty": rises off the board
            const lt = tF - .15 + rankOf.get(j) * .006, u = t - lt;
            if (u > 0) { z += u * u * 30; if (z > 26) continue; }
          } else if (gather > 0) {
            const [rx, ry] = ring(stayIdx.get(j)); x += (rx - x) * gather; y += (ry - y) * gather;
          }
          token(K, iso, x, y, z, t > tF - .15 && !stay.has(j) ? K.pale('cost', .45) : K.dark('stone', .28), 1.2);
        }
        if (useChip) P.put(iso, t, tT - .1, 9, 9, 0, I => {
          P.chip(I, { s: 3.6, c: HUE.compute });
          const zt = .35 * 3.6 / 4 + .3 * 3.6 / 4 + .08 * 3.6 / 4 + .02;          // die top
          I.line3([[-.5, -.45, zt], [.5, -.45, zt], [0, .5, zt], [-.5, -.45, zt]], HUE.hero, 3);
        });
        else P.put(iso, t, tT - .1, 9, 9, 0, I => I.box(-1.8, -1.8, 0, 3.6, 3.6, .7, tri(HUE.compute, .22, .26)));
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: ch.title, source: s.source, maxW: 520 });
        if (t > tSix - .1) U.handText(g, sixNote, 100, 330, { size: 40, progress: seg(t, tSix - .1, tSix + .9), id: 'six' });
        const fo = 1 - seg(t, tG - .3, tG);
        const [ax, ay] = iso.L(G0 + (cols - 1) * PIT, G0, 1);
        g.save(); g.globalAlpha *= fo;
        U.pinAt(g, ax, ay, { a: seg(t, tH - .1, tH + .5) * (1 - seg(t, tF, tF + .3)), up: 130, dir: 1, len: 40, lines: [String(ch.x[0]).toUpperCase()], ts: 22, num: '~' + N0, ns: 64 });
        U.pinAt(g, ax, ay, { a: seg(t, tF + .3, tF + .9), up: 130, dir: 1, len: 40, lines: [String(ch.x[1]).toUpperCase()], ts: 22, num: '~' + N1, ns: 64 });
        g.restore();
        if (t > tG) {
          const [cx, cy] = iso.L(9 + 1.8, 9, 1);
          U.pinAt(g, cx, cy, { a: seg(t, tT, tT + .6), up: 230, dir: 1, len: 50, lines: ['EVERYTHING INTO ONE CHIP', 'BUILT FOR TRIANGLES'], ts: 22, dot: 'hero' });
          U.pinAt(g, ...iso.L(9, 9 + 6.4, 1.2), { a: seg(t, tT + .4, tT + 1), up: -40, dir: -1, len: 40, lines: ['THE ~' + N1 + ' WHO STAYED'], ts: 22 });
        }
      },
    });
  },

  // ======================================================== ch05: CPU (one professor) vs GPU (an army of schoolkids)
  ch05_s003(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eio, back, ev } = K, k = kit(K), s2 = K.S[i + 1];
    if (!s2 || !/graphics chip/i.test(s2.text)) throw new Error('order');
    const t0 = K.t0s(i), tCPU = k.at(i, 'cpu', t0 + 1.3), tProf = k.at(i, 'professor', t0 + 2.8), tOne = k.at(i, 'one', t0 + 3.7);
    const u0 = K.t0s(i + 1), tG = k.at(i + 1, 'graphics', u0 + .2), tTh = k.at(i + 1, 'thousands', u0 + 1.8), tSum = k.at(i + 1, 'sum', u0 + 4.3), tAll = k.at(i + 1, 'all', u0 + 4.6), t1 = K.t1s(i + 1);
    const useFig = K.canUse('figure'); if (useFig) K.use('figure');
    // left: CPU plinth x 1..10; right: GPU field x 13..25
    const CX = 5.5, CY = 7, PER = 1.15, NQ = 5;
    const GC = 14, GR = 10, GX = 13.6, GY = 1.6, GP = .82;
    ev(t0 + .15, 'paper', { gain: .6 }); ev(tCPU - .1, 'thud', { gain: .9 }); ev(tProf, 'pop', { gain: .5 }); ev(tOne, 'tick', { gain: .6 });
    ev(tG, 'pen', { d: .6 }); ev(tTh - .2, 'rattle', { gain: .8 }); ev(tSum, 'rattle', { gain: .6 }); ev(tAll + .2, 'plink', { gain: .9 }); ev(tAll + .2, 'note', { m: 79 });
    return dressUp({
      span: 2,
      board: { w: 26, d: 12, hue: 'compute', name: '' },
      frame: { x: 5.5, y: 6.5, z: 1.5, k: 40, sx: -40, sy: 40 },
      motion: 'hold',
      shots: [[u0 - .1, { x: 6, y: 6, z: 1.5, k: 38, sx: -40, sy: 40 }], [tTh + .2, { x: 13, y: 6.5, z: 1, k: 31.5, sx: 0, sy: 70 }], [t1, { x: 13, y: 6.5, z: 1, k: 30.5, sx: 0, sy: 70 }]],
      world(iso, t) {
        // CPU plinth + one big core
        const la = seg(t, t0 + .1, t0 + .6);
        if (la > 0) P.route(iso, [[1, 2, 0], [10, 2, 0], [10, 10, 0], [1, 10, 0], [1, 2, 0]], la, { layer: iso.L0 + .5 });
        P.put(iso, t, tCPU, CX, CY, 0, I => {
          I.box(-2.2, -2.2, 0, 4.4, 4.4, .5, tri(HUE.cost, .22, .26));
          I.box(-1.6, -1.6, .5, 3.2, 3.2, 1.4, tri(HUE.compute, .22, .26));
          I.text3('CPU', -1.1, .55, 1.92, { plane: 'xy', size: 1.1, weight: 700, face: K.pale('compute', .6), align: 'left', base: 'middle', bias: .3 });
        });
        if (useFig && t > tProf - .3) P.figure(iso, CX + 3.3, CY + 2.6, 0, { h: 2.6, body: HUE.stone, t, face: -1, arm: .5 });
        // queue of problems: one at a time, along x from the back, into the core, out the front
        if (t > tOne - .4) {
          const ph = Math.max(0, (t - tOne) / PER), base = Math.floor(ph), f = ph - base, hop = eio(Math.min(1, f * 1.6));
          for (let q = -1; q < NQ; q++) {
            const slot = q - hop;                                   // slot 0 = inside the core
            if (slot < -1.2) continue;
            const x = CX - .45, y = CY - 2.3 - slot * .95, z = slot <= 0 ? .5 + 1.5 * Math.max(0, 1 + slot) : .02;
            const solved = slot < -.5, inside = slot > -.5 && slot < .5;
            if (inside) continue;
            const a = q === NQ - 1 ? seg(t, tOne - .4, tOne) : 1;
            iso.box(x, y, z + (1 - a) * 3, .8, .8, .8, tri(solved ? K.dark('stone', .2) : K.dark('model', .18), .22, .26));
          }
        }
        // GPU field: outline leads, then many small cores rise in a wave, then each takes a tiny sum, then all fire
        const lb = seg(t, tG - .1, tG + .5);
        if (lb > 0) P.route(iso, [[GX - .5, GY - .5, 0], [GX + GC * GP + .3, GY - .5, 0], [GX + GC * GP + .3, GY + GR * GP + .3, 0], [GX - .5, GY + GR * GP + .3, 0], [GX - .5, GY - .5, 0]], lb, { layer: iso.L0 + .5 });
        if (t > tTh - .6) {
          const fire = seg(t, tAll + .1, tAll + .35) * (.85 + .15 * Math.cos((t - tAll) * Math.PI * 3));
          for (let r = 0; r < GR; r++) for (let c = 0; c < GC; c++) {
            const ta = tTh - .6 + (r + c) * .045, st = P.rising(t, ta, .3); if (!st) continue;
            const x = GX + c * GP, y = GY + r * GP;
            const col = fire > 0 ? K.hex(K.mix(HUE.compute, HUE.hero, fire)) : HUE.compute;
            iso.box(x, y, 0, .62, .62, .42 * st.sz, tri(col, .22, .26));
            const sa = P.landing(t, tSum - .25 + ((r * 7 + c * 3) % 11) * .02, { H: 2, fall: .2, sq: .2, d: .14 });
            if (sa) iso.box(x + .17, y + .17, .42 + sa.dz, .28, .28, .22 * sa.sz, tri(K.pale('model', .1), .2, .24));
          }
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Two kinds of chip', sub: 'An analogy, not a chip layout', maxW: 520 });
        const [ax, ay] = iso.L(CX - 2.2, CY + 2.2, .5);
        U.pinAt(g, ax, ay, { a: seg(t, tCPU + .2, tCPU + .8), up: -110, dir: -1, len: 30, lines: ['CPU', 'ONE HARD PROBLEM', 'AT A TIME'], ts: 22 });
        const [bx, by] = iso.L(GX + GC * GP + .3, GY, .4);
        U.pinAt(g, bx, by, { a: seg(t, tTh + .1, tTh + .7), up: 140, dir: 1, len: 30, lines: ['GPU', 'THOUSANDS OF', 'SIMPLE SUMS'], ts: 22, note: t > tAll ? 'all at once' : null, noteSize: 28, dot: 'hero' });
        if (t > tTh) U.stamp(g, 108, 360, 'NOT TO SCALE', seg(t, tTh + .6, tTh + 1));
      },
    }, { x0: 1, x1: 1, y0: 2, y1: 2 });
  },

  // ======================================================== ch05: ≈$12B of R&D, 2006-2017
  ch05_s012(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eio, ev } = K, k = kit(K);
    const n = Math.round(num(s.stat.value));
    if (!/\$\d+B/.test(s.stat.value) || !(n >= 5 && n <= 30)) throw new Error('value');
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tA = k.at(i, '2006', t0 + .7), tB = k.at(i, '2017', t0 + 1.5), tN = k.at(i, 'twelve', t0 + 4), tD = k.at(i, 'development', t0 + 6), tC = k.at(i, 'cuda', t0 + 8.4);
    const COLS = 3, ROWS = 2, CS = 1.7, CP = 1.9, TX = 8, TY = 5;   // tower of n cubes, 3 x 2 per layer
    const cube = j => { const L = Math.floor(j / (COLS * ROWS)), r = Math.floor((j % (COLS * ROWS)) / COLS), c = j % COLS; return [TX + c * CP, TY + r * CP, L * CP * .95]; };
    const arr = j => j === 0 ? tA + .2 : accelT(n - 1, tN - .5, tD - .2, .6)(j - 1);
    const top = Math.ceil(n / (COLS * ROWS)) * CP * .95;
    ev(t0 + .15, 'paper', { gain: .6 }); ev(tA - .1, 'pen', { d: .9 }); ev(tA + .2, 'block', { gain: .9 }); ev(tN - .5, 'rattle', { gain: .8 }); ev(tD - .2, 'thud', { gain: .9 }); ev(tC, 'pop', { gain: .6 });
    return dressUp({
      board: { w: 20, d: 14, hue: 'cost', name: 'NVIDIA R&D' },
      frame: { x: TX + .9, y: TY + .9, z: 1, k: 62, sx: -60, sy: 40 },
      motion: 'hold',
      shots: [[tN - .6, { x: TX + 1, y: TY + 1, z: 1, k: 56, sx: -60, sy: 40 }], [tD, { x: 10, y: 7, z: 2.5, k: 30, sx: -230, sy: 60 }], [t1, { x: 10, y: 7, z: 2.5, k: 29, sx: -230, sy: 60 }]],
      world(iso, t) {
        // timeline along the front edge: 2006 -> 2017 (the years the narration speaks)
        const la = seg(t, tA - .1, tB + .3);
        if (la > 0) P.route(iso, [[2, 12.2, 0], [18, 12.2, 0]], la, { dash: [1, 0], lw: 2.6, layer: iso.L0 + .5 });
        for (let j = 0; j < n; j++) {
          const st = P.landing(t, arr(j), { H: 5, fall: .24, sq: .18, d: .18 }); if (!st) continue;
          const [x, y, z] = cube(j);
          iso.box(x, y, z + st.dz, CS, CS, CS * .95 * st.sz, tri(j === 0 ? K.dark('cost', .06) : HUE.cost, .24, .24));
        }
        // CUDA: a hero-yellow layer of code slabs wraps the top of the tower (a share, size not given)
        const ca = seg(t, tC - .2, tC + .4);
        if (ca > 0) iso.line3([[TX - .3, TY - .3, top + .1], [TX + COLS * CP + .1, TY - .3, top + .1], [TX + COLS * CP + .1, TY + ROWS * CP + .1, top + .1], [TX - .3, TY + ROWS * CP + .1, top + .1], [TX - .3, TY - .3, top + .1]], HUE.hero, 4 * ca, { layer: iso.L0 + 8 });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Paying for the bet', sub: String(s.stat.label), source: s.source, maxW: 560 });
        const [y0x, y0y] = iso.L(2, 12.2, 0), [y1x, y1y] = iso.L(18, 12.2, 0);
        U.pinAt(g, y0x, y0y, { a: seg(t, tA, tA + .5), up: -50, dir: -1, len: 24, lines: ['2006'], ts: 24 });
        U.pinAt(g, y1x, y1y, { a: seg(t, tB, tB + .5), up: -50, dir: 1, len: 24, lines: ['2017'], ts: 24 });
        U.card(g, 80, 370, 380, 70, seg(t, tA + .4, tA + .9));
        U.keyRow(g, 108, 406, HUE.cost, '1 cube ≈ $1B of R&D', seg(t, tA + .5, tA + 1));
        const [ax, ay] = iso.L(TX + COLS * CP, TY, top);
        U.pinAt(g, ax, ay, { a: seg(t, tD, tD + .6), up: 120, dir: 1, len: 40, lines: ['R&D, CUMULATIVE'], ts: 22, num: s.stat.value, ns: 72, dot: 'cost' });
        if (t > tC - .2) {
          const [cx, cy] = iso.L(TX - .3, TY + ROWS * CP, top);
          U.pinAt(g, cx, cy, { a: seg(t, tC, tC + .6), up: 60, dir: -1, len: 40, lines: ['A LARGE SHARE:', 'CUDA + ITS SOFTWARE'], ts: 22, dot: 'hero' });
        }
      },
    });
  },

  // ======================================================== ch05: the moat (software, tools, habits) and the rewrite
  ch05_s030(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eio, back, ev } = K, k = kit(K), s2 = K.S[i + 1];
    if (!s2 || !/rewrit/i.test(s2.text)) throw new Error('order');
    const t0 = K.t0s(i), tSw = k.at(i, 'software', t0 + 2.4), tTo = k.at(i, 'tools', t0 + 3.1), tHa = k.at(i, 'habits', t0 + 3.6);
    const u0 = K.t0s(i + 1), tM = k.at(i + 1, 'millions', u0 + .1), tCode = k.at(i + 1, 'code', u0 + 3.3), tS = k.at(i + 1, 'switching', u0 + 6.4), tR = k.at(i + 1, 'rewriting', u0 + 7.4), t1 = K.t1s(i + 1);
    const C = 9, RINGS = [['SOFTWARE', 3.0, 1.1, tSw, .15], ['TOOLS', 4.6, 1.5, tTo, .35], ['HABITS', 6.2, 1.9, Math.max(tHa, tTo + .35), .6]];
    const chipOK = K.canUse('chip'); if (chipOK) K.use('chip');
    const rivalChip = K.canUse('chip'); if (rivalChip) K.use('chip');
    const useFig = K.canUse('figure'); if (useFig) K.use('figure');
    const RX = 21.5, ringCol = j => [K.dark('model', .3), HUE.model, HUE.stone][j];
    ev(t0 + .15, 'paper', { gain: .6 }); RINGS.forEach(([, , , tr], j) => ev(tr - .1, 'servo', { gain: .6, up: 1 }));
    ev(tM, 'rattle', { gain: .6 }); ev(tCode, 'tick', { gain: .6 }); ev(tS - .1, 'block', { gain: .8 }); ev(tS + .2, 'pen', { d: .7 }); ev(tR, 'stamp', { gain: .8 });
    // one square ring wall: half width R, wall thickness w, height h
    const ringBox = (iso, R, h, c, gap) => {
      const w = 1.0, x0 = C - R, x1 = C + R - w;
      iso.box(x0, x0, 0, 2 * R, w, h, c);                                  // back
      iso.box(x0, x0 + w, 0, w, 2 * R - 2 * w, h, c);                      // left
      iso.box(x0, x1, 0, 2 * R, w, h, c);                                  // front
      if (gap) { iso.box(x1, x0 + w, 0, w, R - w - .9, h, c); iso.box(x1, C + .9, 0, w, R - w - .9, h, c); }
      else iso.box(x1, x0 + w, 0, w, 2 * R - 2 * w, h, c);                 // right
    };
    return dressUp({
      span: 2,
      board: { w: 25, d: 18, hue: 'compute', name: 'THE MOAT' },
      frame: { x: C, y: C, z: 1, k: 34, sx: -180, sy: 50 },
      motion: 'hold',
      shots: [[tS - .8, { x: C + 1, y: C, z: 1, k: 33, sx: -180, sy: 50 }], [tS + .3, { x: 13, y: 9, z: 1, k: 27, sx: -60, sy: 70 }], [t1, { x: 13, y: 9, z: 1, k: 26.5, sx: -60, sy: 70 }]],
      world(iso, t) {
        // centre: plinth + the chip
        iso.box(C - 1.9, C - 1.9, 0, 3.8, 3.8, .7, tri(HUE.cost, .22, .26));
        if (chipOK) { iso.push(C, C, .7); P.chip(iso, { s: 3, c: HUE.compute }); iso.pop(); }
        else iso.box(C - 1.4, C - 1.4, .7, 2.8, 2.8, .6, tri(HUE.compute, .22, .26));
        // three rings rise on their words
        RINGS.forEach(([name, R, h, tr, f], j) => {
          const r = P.rising(t, tr - .15, .5); if (!r) return;
          ringBox(iso, R, h * r.sz, tri(ringCol(j), .22, .26), false);
        });
        // developers standing on the rings
        if (useFig && t > tM - .2) {
          const spots = [];
          RINGS.forEach(([, R, h], j) => { for (let q = 0; q < 4 + j; q++) { const a = (q + .5) / (4 + j); spots.push([C - R + .5, C - R + .5 + a * (2 * R - 1), h, j * 7 + q]); } });
          spots.forEach(([x, y, z, sd], q) => { const st = P.landing(t, tM - .1 + q * .05, { H: 3, fall: .2 }); if (st) P.figure(iso, x, y, z + st.dz, { h: 1.3, body: HUE.stone, t, face: 1, arm: .2 + (sd % 3) * .15 }); });
        }
        // code: small slabs of code on the inner ring's front wall top, appear on "code"
        if (t > tCode - .1) for (let q = 0; q < 5; q++) { const st = P.landing(t, tCode - .1 + q * .07, { H: 2, fall: .18 }); if (st) iso.box(C - 2.4 + q * 1.0, C + 2.2, 1.1 + st.dz, .7, .5, .12 * st.sz, tri(K.pale('model', .05), .2, .24)); }
        // the rival: a fast chip outside, its route runs in and stops at the outer wall
        if (rivalChip) P.put(iso, t, tS - .2, RX, C, 0, I => { I.box(-1.6, -1.6, 0, 3.2, 3.2, .5, tri(HUE.stone, .22, .26)); I.push(0, 0, .5); P.chip(I, { s: 2.4, c: HUE.cost }); I.pop(); });
        else P.put(iso, t, tS - .2, RX, C, 0, I => {                       // a generic fast chip, drawn by hand (chip prop used up)
          I.box(-1.6, -1.6, 0, 3.2, 3.2, .4, tri(HUE.stone, .22, .26));
          I.box(-1.2, -1.2, .4, 2.4, 2.4, .3, tri(K.dark('stone', .35), .22, .26));
          I.box(-.7, -.7, .7, 1.4, 1.4, .25, tri(HUE.cost, .22, .26));
        });
        const la = seg(t, tS, tS + .7);
        if (la > 0) P.route(iso, [[RX - 1.8, C, .05], [C + 6.2 + .15, C, .05]], la, { layer: iso.L0 + 6, lw: 2.6 });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: "NVIDIA's moat", sub: 'Twenty years of software, tools and habits', maxW: 540 });
        U.card(g, 80, 296, 330, 170, seg(t, tSw - .3, tSw + .2));             // ring legend: one row per word
        RINGS.forEach(([name, R, h, tr, f], j) => U.keyRow(g, 108, 340 + j * 46, ringCol(j), name, seg(t, tr - .1, tr + .4)));
        const [mx, my] = iso.L(C - 6.2 + .5, C - 6.2 + 1.2, 1.9);
        U.pinAt(g, mx, my, { a: seg(t, tM + .3, tM + .9) * (1 - seg(t, tS - .5, tS - .1)), up: 80, dir: 1, len: 34, lines: ['MILLIONS OF ENGINEERS', 'LEARNED AI ON CUDA'], ts: 22 });
        const [rx, ry] = iso.L(RX, C - 1.6, .6);
        U.pinAt(g, rx, ry, { a: seg(t, tS, tS + .6), up: 130, dir: 1, len: 30, lines: ['A RIVAL CAN', 'BUILD A FAST CHIP'], ts: 22 });
        const [wx, wy] = iso.L(C + 6.2, C, 1.9);
        U.pinAt(g, wx, wy, { a: seg(t, tS + .6, tS + 1.2), up: 200, dir: 1, len: 40, lines: ['SWITCHING AWAY', 'MEANS REWRITING IT'], ts: 22 });
      },
    }, { x0: 1, x1: 1, y0: 1, y1: 1 });
  },
};

export default DESIGNS;

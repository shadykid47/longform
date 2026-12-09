// Hand designs for nvidia-doc ch02-ch03 (Isometric Dossier look). index.js gates this file to nvidia-doc.
//   ch02_s002          56¢ of every $1 kept: one dollar as 100 cent tiles, 56 turn green on "fifty-six" and lift on "profit"
//   ch02_s003          twelve days in November 2026: the company block lands on a column of 12 day slabs, which sways
//                      on "fragile" and one slab slides out
//   ch03_s002          Taiwan -> Thailand -> Washington State -> Kentucky: a route world, the boys' suitcase hops the
//                      ocean to the aunt and uncle's house, Kentucky waits dashed at the end
//   ch03_s014          "3 of ~250": a lecture hall of faceless figures, his own figure lights up on "lab partner",
//                      three lift out on "three women"
//   ch03_s021 (+s022)  CoreWare: one shop inside LSI Logic designing a custom chip for each of many companies, then the
//                      cost of building them piles up
// Numbers come from the scene JSON only (stat.value / prompt); people are faceless figures; names are plain text.
import { kit, tilePlate, dressUp } from './numbers.js';

const accelT = (n, a, b, p = .55) => k => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p);
const num = v => parseFloat(String(v).replace(/[^\d.]/g, ''));

const DESIGNS = {
  // ======================================================== ch02: 56¢ of profit kept from every dollar
  ch02_s002(K, i, s) {
    const { U, HUE, mix, hex, seg, ev } = K, k = kit(K);
    const p = num(s.stat && s.stat.value);
    if (!(p > 0 && p < 100 && Number.isInteger(p))) throw new Error('value');
    const t0 = K.t0s(i), tA = t0 + .2, tN = k.at(i, 'fifty-six', t0 + 1.7), tP = k.at(i, 'profit', t0 + 2.6), tD = k.at(i, 'dollar', t0 + 3.5);
    const arr = accelT(100, tA, Math.min(tA + 1.2, tN - .3)), keep = j => tN - .25 + (j / p) * .45;
    ev(tA, 'rattle', { gain: .6 }); ev(tN, 'note', { m: 76 }); ev(tP, 'servo', { gain: .6, up: 1 }); ev(tD, 'coin', { gain: .8 }); ev(t0 + .1, 'paper', { gain: .5 });
    const col = (j, t) => hex(mix(HUE.cost, HUE.kept, j < p ? seg(t, keep(j), keep(j) + .12) : 0));
    const lift = (j, t) => (j < p ? .9 * K.eo(seg(t, tP + j * .004, tP + .5 + j * .004)) : 0);
    return {
      board: { w: 18, d: 18, hue: 'kept', name: 'EACH $1 NVIDIA SELLS' },
      frame: { x: 9, y: 9, z: 0, k: 28, sx: -80, sy: 40 },
      motion: 'zoom_in', drift: .6,
      world(iso, t) { tilePlate(K, iso, t, { x: 1.3, y: 1.3, arr, col: j => col(j, t), lift: j => lift(j, t) }); },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'A money machine', sub: s.stat.label, source: s.source, maxW: 660 });
        U.card(g, 80, 360, 460, 132, seg(t, tA + .4, tA + .9));
        U.keyRow(g, 108, 402, HUE.cost, '1 tile = 1¢ of revenue', seg(t, tA + .5, tA + 1));
        U.keyRow(g, 108, 450, HUE.kept, '1 tile = 1¢ kept as profit', seg(t, tN - .2, tN + .3));
        const [ax, ay] = iso.L(1.3 + 13.8, 1.3 + 13.8 * (p / 100) * .5, 1.4);
        U.pinAt(g, ax, ay, { a: seg(t, tN, tN + .6), up: 200, dir: 1, len: 44, lines: ['PROFIT KEPT'], ts: 22, num: s.stat.value, ns: 84, dot: 'kept' });
        const [bx, by] = iso.L(1.3 + 13.8, 1.3 + 13.8, .5);
        U.pinAt(g, bx, by, { a: seg(t, tD, tD + .6), up: -40, dir: 1, len: 44, lines: ['OUT OF EVERY', '$1 OF REVENUE'], ts: 22 });
      },
    };
  },

  // ======================================================== ch02: twelve days in November 2026, how fragile it is
  ch02_s003(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K);
    const t0 = K.t0s(i), tT = k.at(i, 'twelve', t0 + 1.1), tN = k.at(i, 'November', t0 + 1.9), tF = k.at(i, 'fragile', t0 + 4), t1 = K.t1s(i);
    const N = 12, SH = .72, X = 7, Y = 7, W = 3.6;                 // 12 day slabs, each SH tall, centred at (X, Y)
    const arr = accelT(N, tT - .35, tT + .9, .6), tB = tN + .35;    // slabs on "twelve", the company block lands after "November"
    const OUT = 6;                                                 // the slab that slides out on "fragile"
    const sway = (t, L) => (t < tF ? 0 : Math.sin((t - tF) * 7.5) * .045 * L * Math.min(1, (t - tF) * 2) * Math.exp(-(t - tF) * .25));
    ev(tT - .35, 'rattle', { gain: .6 }); ev(tB + .25, 'thud', { gain: 1 }); ev(tF, 'servo', { gain: .6 }); ev(tF + .5, 'slide', { gain: .7 }); ev(t0 + .2, 'paper', { gain: .5 });
    if (K.canUse('calendar')) K.use('calendar');
    return {
      board: { w: 14, d: 14, hue: 'stone', name: 'NOVEMBER 2026' },
      frame: { x: 7, y: 7, z: 5.5, k: 31, sx: -120, sy: 30 },
      motion: 'hold',
      shots: [[tB, { x: 7, y: 7, z: 5.5, k: 31, sx: -120, sy: 30 }], [tF + .3, { x: 7, y: 7, z: 6, k: 36, sx: -120, sy: 20 }], [t1, { x: 7, y: 7, z: 6, k: 37, sx: -120, sy: 20 }]],
      world(iso, t) {
        iso.line3([[X - W / 2 - .6, Y - W / 2 - .6, .02], [X + W / 2 + .6, Y - W / 2 - .6, .02], [X + W / 2 + .6, Y + W / 2 + .6, .02], [X - W / 2 - .6, Y + W / 2 + .6, .02], [X - W / 2 - .6, Y - W / 2 - .6, .02]], INK, 1.4, { dash: [6, 5], a: .45 });
        for (let j = 0; j < N; j++) {
          const st = P.landing(t, arr(j), { H: 5, fall: .2, sq: .12, d: .16 }); if (!st) continue;
          let dx = sway(t, j + 1);
          if (j === OUT) dx += 1.6 * eo(seg(t, tF + .4, tF + 1.4));
          const z = j * SH + st.dz;
          iso.box(X - W / 2 + dx, Y - W / 2, z, W, W, (SH - .08) * st.sz, tri(j % 2 ? '#E9E1CC' : '#D4CAAE', .22, .26));
        }
        const st = P.landing(t, tB, { H: 7, fall: .3, sq: .2, d: .24 }); if (!st) return;
        const zt = N * SH, dx = sway(t, N + 2);
        iso.box(X - 2.3 + dx, Y - 2.3, zt + st.dz, 4.6, 4.6, 2.2 * st.sz, tri(HUE.hero, .2, .26));
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Twelve days', sub: 'November 2026', maxW: 460 });
        const [ax, ay] = iso.L(X - W / 2, Y + W / 2, N * SH * .45);
        U.pinAt(g, ax, ay, { a: seg(t, tT + .5, tT + 1.1), up: 60, dir: -1, len: 80, lines: ['12 DAYS'], ts: 28 });
        const [bx, by] = iso.L(X - 2.3, Y - 2.3, N * SH + 2.2);
        U.pinAt(g, bx, by, { a: seg(t, tB + .4, tB + 1), up: 70, dir: -1, len: 40, lines: ['NVIDIA'], ts: 26, dot: 'hero' });
        if (t > tF) U.handText(g, 'how fragile?', 1330, 560, { size: 44, progress: seg(t, tF + .2, tF + 1.2), id: 'nv-a-fragile' });
      },
    };
  },

  // ======================================================== ch03: Taiwan -> Thailand -> Washington State -> Kentucky
  ch03_s002(K, i, s) {
    const { U, P, HUE, INK, T3, tri, seg, eio, ev } = K, k = kit(K);
    const names = String(s.prompt || '').split(/\s*(?:->|→)\s*/).filter(Boolean);
    if (names.length !== 4) throw new Error('prompt');
    const t0 = K.t0s(i), t1 = K.t1s(i), tAU = k.at(i, 'aunt', t0 + .8), tUN = k.at(i, 'uncle', t0 + 1.2), tIM = k.at(i, 'immigrants', t0 + 2.9), tW = k.at(i, 'Washington', t0 + 3.7);
    const ST = [[3.5, 9.5], [7, 4], [19, 4.5], [23.2, 10.6]];          // board positions of the four stops
    const TS = [t0 + .15, t0 + .55, tW, t1 - 1.1];                 // when each stop's label lands
    const air = [[ST[1][0] + 1, ST[1][1], .3], [13, 5, 3.4], [ST[2][0] - .4, ST[2][1] + 2.4, .4]];   // the hop across the ocean
    const tGo = t0 + .9, tArr = tW - .1;
    ev(t0 + .15, 'pen', { d: .6 }); ev(tGo, 'whoosh', { gain: .5 }); ev(tArr, 'block', { gain: .8 }); ev(tAU, 'tick', { gain: .6 }); ev(tUN, 'tick', { gain: .6 }); ev(TS[3], 'pen', { d: .5 });
    for (const p of ['house', 'crate']) if (K.canUse(p)) K.use(p);
    const bez = f => { const [a, b, c] = air, u = 1 - f; return [0, 1, 2].map(q => u * u * a[q] + 2 * u * f * b[q] + f * f * c[q]); };
    return {
      board: { w: 26, d: 14, hue: 'stone', name: 'AGE ~9' },
      frame: { x: 13, y: 7, z: 1.5, k: 34, sx: -20, sy: 60 },
      motion: 'pan_right', drift: .5,
      world(iso, t) {
        // ocean band
        iso.box(10, 0, 0, 6, 14, .08, T3(K.pale('model', .35)));
        if (iso.cam.k > 14) iso.text3('PACIFIC', 13.4, 7, .1, { plane: 'xy', size: .8, weight: 700, align: 'center', face: K.dark('model', .35), track: 8 });
        // stops: low plinths; Taiwan and Thailand get a tree, Washington the house
        ST.forEach(([x, y], q) => {
          if (q === 3) {
            if (t < TS[3] - .3) return;
            iso.line3([[x - 1.6, y - 1.6, .05], [x + 1.6, y - 1.6, .05], [x + 1.6, y + 1.6, .05], [x - 1.6, y + 1.6, .05], [x - 1.6, y - 1.6, .05]], INK, 1.8, { dash: [6, 5], a: seg(t, TS[3] - .3, TS[3]) });
            return;
          }
          const r = P.rising(t, TS[q] - .3, .4); if (!r) return;
          iso.box(x - 1.6, y - 1.6, 0, 3.2, 3.2, .4 * r.sz, T3(K.pale('stone', .2)));
          if (q < 2) P.put(iso, t, TS[q], x + .6, y - .5, .4, I => P.tree(I, { s: .8 }));
        });
        P.put(iso, t, tAU - .3, ST[2][0] + .3, ST[2][1] - .4, .4, I => P.house(I, { c: 'stone' }));
        [[tAU, -1.1], [tUN, -.3]].forEach(([ta, dx]) => {          // the aunt and the uncle step out on their words
          const st = P.landing(t, ta, { H: 3, fall: .2, sq: .12, d: .16 }); if (!st) return;
          P.figure(iso, ST[2][0] + dx + 1.6, ST[2][1] + 1.9, .4 + st.dz, { h: 1.5, body: HUE.stone, t: 0, face: -1 });
        });
        // routes: Taiwan -> Thailand on the start, the ocean hop as an arc, Kentucky dashed at the end
        P.route(iso, [[ST[0][0] + 1, ST[0][1] - 1, .45], [ST[1][0] - .6, ST[1][1] + 1.2, .45]], seg(t, t0 + .15, t0 + .55), { layer: iso.L0 + 6 });
        const arc = []; for (let q = 0; q <= 24; q++) arc.push(bez(q / 24));
        P.route(iso, arc, seg(t, tGo - .3, tGo + .3), { layer: iso.L0 + 6, alpha: .8 });
        P.route(iso, [[ST[2][0] + 1.6, ST[2][1] + 1, .45], [ST[3][0] - 1.6, ST[3][1] - 1, .05]], seg(t, TS[3] - .5, TS[3]), { layer: iso.L0 + 6, dash: [4, 6], alpha: .7 });
        // the boys' suitcase hops the ocean
        if (t > tGo) {
          const f = eio(seg(t, tGo, tArr)), [x, y, z] = bez(f);
          iso.push(f >= 1 ? ST[2][0] - .4 : x, f >= 1 ? ST[2][1] + 2.4 : y, f >= 1 ? .4 : z); P.crate(iso, { s: .8, c: '#C9A060' }); iso.pop();
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Sent ahead', sub: 'Two brothers, ahead of the family', maxW: 520 });
        const LB = names.map(n => n.toUpperCase()), UP = [80, 150, 150, 60], DIR = [-1, -1, 1, 1];
        ST.forEach(([x, y], q) => {
          const [ax, ay] = iso.L(x, y, q === 3 ? .1 : .5);
          U.pinAt(g, ax, ay, { a: seg(t, TS[q], TS[q] + .6), up: UP[q], dir: DIR[q], len: 36, lines: q === 3 ? ['NEXT: ' + LB[q]] : [LB[q]], ts: q === 2 ? 26 : 22, dot: q === 2 ? 'hero' : null });
        });
        const [hx, hy] = iso.L(ST[2][0] + .3, ST[2][1] + 1.6, .4);
        if (t > tIM) U.handText(g, 'aunt & uncle, recent immigrants', hx - 520, hy + 120, { size: 34, progress: seg(t, tIM, tIM + 1.1), id: 'nv-a-aunt' });
      },
    };
  },

  // ======================================================== ch03: 3 women in a class of ~250
  ch03_s014(K, i, s) {
    const { U, P, HUE, INK, T3, tri, seg, eo, ev } = K, k = kit(K);
    const m = String(s.stat && s.stat.value).match(/^(\d+)\s+of\s+~?(\d+)$/);
    if (!m) throw new Error('value');
    const nW = +m[1], N = +m[2];
    if (!(N >= 50 && N <= 400 && nW >= 1 && nW < 10)) throw new Error('range');
    const t0 = K.t0s(i), tS = k.at(i, 'students', t0 + 1.4), tL = k.at(i, 'lab', t0 + 2.4), tW = k.at(i, 'women', t0 + 4), tLo = k.at(i, 'Lori', t0 + 5.4);
    const COLS = 25, ROWS = Math.ceil(N / COLS), P0 = .62;         // seat pitch in cells
    const seat = j => [1.4 + (j % COLS) * P0, 1.6 + Math.floor(j / COLS) * P0 * 1.15];
    const ME = Math.floor(N - COLS / 2), WOM = [ROWS > 3 ? 2 * COLS + 5 : 5, 4 * COLS + 19, ME + 1].slice(0, nW);  // the partner sits next to him
    const arrRow = r => t0 + .25 + (tS - .2 - t0 - .25) * Math.pow(r / Math.max(1, ROWS - 1), .7);
    ev(t0 + .25, 'rattle', { gain: .5 }); ev(tS - .4, 'rattle', { gain: .6 }); ev(tL, 'plink', { gain: .8 }); ev(tW, 'note', { m: 76 }); ev(tW + .15, 'pop', { gain: .6 }); ev(tLo, 'note', { m: 79 });
    if (K.canUse('figure')) K.use('figure');
    const W = 1.4 + COLS * P0 + 1, D = 1.6 + ROWS * P0 * 1.15 + 1.2;
    return {
      board: { w: Math.ceil(W), d: Math.ceil(D), hue: 'stone', name: 'ELECTRICAL ENGINEERING' },
      frame: { x: W / 2, y: D / 2, z: 1, k: 50, sx: -60, sy: 60 },
      motion: 'zoom_in', drift: .4,
      shots: [[tLo - .2, { x: W / 2, y: D / 2, z: 1, k: 52, sx: -60, sy: 60 }], [tLo + 1, { x: seat(ME)[0], y: seat(ME)[1], z: 1, k: 80, sx: -120, sy: 40 }]],
      world(iso, t) {
        for (let j = 0; j < N; j++) {
          const r = Math.floor(j / COLS), ta = arrRow(r) + (j % COLS) * .006;
          if (t < ta) continue;
          const [x, y] = seat(j), w = WOM.indexOf(j), me = j === ME;
          const up = w >= 0 ? .55 * eo(seg(t, tW + w * .12, tW + .4 + w * .12)) : 0;
          const body = me ? (t > tL ? HUE.hero : HUE.stone) : w >= 0 && t > tW + w * .12 ? INK : K.pale('stone', .15);
          if (up > 0) iso.box(x - .26, y - .26, 0, .52, .52, up, T3(K.pale('model', .3)));
          const dz = Math.max(0, 1 - (t - ta) / .18) * 1.2;
          P.figure(iso, x, y, up + dz, { h: .95, body, t: 0, face: 1, arm: .15 });
        }
        if (t > tLo - .2) {                                         // lab bench in front of the pair
          const [x, y] = seat(ME), a = seg(t, tLo - .2, tLo + .3);
          const r = P.rising(t, tLo - .2, .4);
          if (r) iso.box(x - .45, y + .38, 0, 1.55, .32, .42 * r.sz * a, T3(K.pale('model', .2)));
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Oregon State, electrical engineering', sub: s.stat.label, source: s.source, maxW: 560 });
        const fo = 1 - seg(t, tLo - .3, tLo + .2);
        const [cx, cy] = iso.L(1.4 + COLS * P0, 1.6, 1.2);
        g.save(); g.globalAlpha *= fo;
        U.pinAt(g, cx, cy, { a: seg(t, tS, tS + .6), up: 90, dir: 1, len: 40, lines: ['~' + N + ' STUDENTS'], ts: 22 });
        g.restore();
        const [mx, my] = iso.L(seat(ME)[0], seat(ME)[1], 1.1);
        U.pinAt(g, mx, my, { a: seg(t, tL, tL + .6), up: 130, dir: -1, len: 40, lines: ['HUANG'], ts: 22, dot: 'hero' });
        const [wx, wy] = iso.L(seat(WOM[1] ?? WOM[0])[0], seat(WOM[1] ?? WOM[0])[1], 1.6);
        g.save(); g.globalAlpha *= fo;
        U.pinAt(g, wx, wy, { a: seg(t, tW + .2, tW + .8), up: 200, dir: 1, len: 40, lines: ['WOMEN'], ts: 22, num: s.stat.value, ns: 64 });
        g.restore();
        const [lx, ly] = iso.L(seat(ME + 1)[0], seat(ME + 1)[1], 1.7);
        U.pinAt(g, lx, ly, { a: seg(t, tLo + .6, tLo + 1.2), up: 120, dir: 1, len: 40, lines: ['LAB PARTNER: LORI MILLS', 'LATER, HIS WIFE'], ts: 22 });
      },
    };
  },

  // ======================================================== ch03: CoreWare, custom chips for many companies (s021 + s022)
  ch03_s021(K, i, s) {
    const { U, P, HUE, INK, T3, tri, seg, eio, ev } = K, k = kit(K), s2 = K.S[i + 1];
    if (!s2 || !/companies/i.test(s2.text)) throw new Error('order');
    const t0 = K.t0s(i), tLSI = k.at(i, 'LSI', t0 + .7), tCW = k.at(i, 'CoreWare', t0 + 5.7), tCh = k.at(i, 'chip', t0 + 7.2), tCo = k.at(i, 'companies', t0 + 8.4);
    const t2 = K.t0s(i + 1), tMany = k.at(i + 1, 'many', t2 + 2.7), tJob = k.at(i + 1, 'job', t2 + 5.2), tHard = k.at(i + 1, 'hard', t2 + 6), tExp = k.at(i + 1, 'expensive', t2 + 6.4), t1 = K.t1s(i + 1);
    const H = [10, 7.6];                                              // the shop
    const CU = [[15, 3], [20, 6], [18, 12], [11.5, 15.5], [5.5, 15.5], [1.8, 11.5]];   // customer sites
    const TC = [tCo - .3, tCo, tCo + .3, tMany - .2, tMany + .05, tMany + .3];
    const CHIPC = [HUE.compute, K.dark('model', .3), HUE.cost, K.dark('compute', .3), K.pale('compute', .25), K.dark('cost', .25)];
    const tShip = j => tJob - .9 + j * .12;
    TC.forEach((tc, j) => ev(tc, 'block', { gain: .5, p: 1 + j * .05 }));
    ev(tLSI - .2, 'thud', { gain: .8 }); ev(tCW, 'pop', { gain: .7 }); ev(tCh, 'clink', { gain: .9 }); ev(tJob - .9, 'slide', { gain: .6 }); ev(tJob, 'note', { m: 76 }); ev(tHard - .2, 'rattle', { gain: .7 }); ev(tExp, 'thud', { gain: .8 });
    for (const p of ['factory', 'tower', 'chip', 'coinStack']) if (K.canUse(p)) K.use(p);
    const near = { x: H[0] + 1, y: H[1], z: 2, k: 46, sx: -150, sy: 50 }, wide = { x: 11, y: 9, z: 2, k: 33, sx: -180, sy: 30 };
    const spoke = j => { const [x, y] = CU[j], dx = x - H[0], dy = y - H[1], L = Math.hypot(dx, dy); return [[H[0] + dx / L * 2.8, H[1] + dy / L * 2.8, .05], [x - dx / L * 1.6, y - dy / L * 1.6, .05]]; };
    return {
      span: 2,
      board: { w: 22, d: 17, hue: 'model', name: 'LSI LOGIC' },
      frame: near,
      motion: 'hold',
      shots: [[tCo - .5, near], [tCo + .9, wide], [t1, { ...wide, k: 28 }]],
      world(iso, t) {
        P.put(iso, t, tLSI - .2, H[0] - 1.6, H[1] - 1.8, 0, I => P.factory(I, { c: 'model' }));
        const r = P.rising(t, tCW - .2, .45);                       // the CoreWare shop: a pale-yellow pad beside the plant
        if (r) iso.box(H[0] - .2, H[1] + .2, 0, 3.2, 3.2, .5 * r.sz, T3(K.pale('hero', .45)));
        P.put(iso, t, tCh, H[0] + 1.4, H[1] + 1.8, .5, I => P.chip(I, { s: 1.6, c: HUE.compute }));
        CU.forEach(([x, y], j) => {
          const a = seg(t, TC[j] - .35, TC[j]);
          if (a > 0) P.route(iso, spoke(j), a, { layer: iso.L0 + 6, alpha: .8 });
          P.put(iso, t, TC[j], x, y, 0, I => P.tower(I, { w: 1.8, d: 1.8, h: 2.2 + (j * 1.3) % 2.6, seed: j + 2, c: 'stone' }));
          const ts = tShip(j); if (t < ts) return;                  // each customer gets its own chip, a different die
          const f = eio(seg(t, ts, ts + .9)), [p0, p1] = spoke(j), x0 = p0[0] + (p1[0] - p0[0]) * f, y0 = p0[1] + (p1[1] - p0[1]) * f;
          iso.push(f >= 1 ? x + 1.5 : x0, f >= 1 ? y - .2 : y0, .05 + Math.sin(f * Math.PI) * .9); P.chip(iso, { s: .9, c: CHIPC[j] }); iso.pop();
        });
        // hard and expensive: cost bricks pile up beside the shop
        for (let q = 0; q < 9; q++) {
          const ta = tHard - .2 + q * .1 + (q > 5 ? .25 : 0);
          const st = P.landing(t, ta, { H: 4, fall: .2, sq: .14, d: .16 }); if (!st) continue;
          iso.box(5.6 + (q % 3) * .75, 11.4, Math.floor(q / 3) * .55 + st.dz, .65, 1.1, .5 * st.sz, tri(HUE.cost, .22, .26));
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'CoreWare', sub: 'Custom chip design for other companies', maxW: 520 });
        const [fx, fy] = iso.L(H[0] - 1.6, H[1] - 1.8, 4.5);
        U.pinAt(g, fx, fy, { a: seg(t, tLSI, tLSI + .6), up: 60, dir: -1, len: 40, lines: ['LSI LOGIC'], ts: 22 });
        const [cx, cy] = iso.L(H[0] - .2, H[1] + 3.4, .5);
        U.pinAt(g, cx, cy, { a: seg(t, tCW, tCW + .6), up: 50, dir: -1, len: 60, lines: ['COREWARE', 'HUANG RUNS IT'], ts: 22, dot: 'hero' });
        const [ox, oy] = iso.L(CU[1][0], CU[1][1], 3.5);
        U.pinAt(g, ox, oy, { a: seg(t, tCo + .9, tCo + 1.5), up: 90, dir: 1, len: 40, lines: ['OTHER COMPANIES'], ts: 22 });
        if (t > tJob - .2) U.handText(g, 'one chip, one job', 1290, 330, { size: 42, progress: seg(t, tJob - .2, tJob + .8), id: 'nv-a-onejob' });
        const [bx, by] = iso.L(6.4, 12.5, 1.4);
        U.pinAt(g, bx, by, { a: seg(t, tExp, tExp + .6), up: -110, dir: -1, len: 40, lines: ['HARD AND EXPENSIVE TO BUILD'], ts: 22, dot: 'cost' });
      },
    };
  },
};

for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => dressUp(f(K, i, s)); }
export default DESIGNS;

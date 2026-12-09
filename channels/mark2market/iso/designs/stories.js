// Hand designs for ai-startups company stories (Isometric Infographic look). Amber = the chapter's subject company.
//   ch05_s002 (+s003)        Cursor valuation: $2.5B -> $9B -> $29.3B, three pillars on one scale, a step line leads
//   ch05_s013 (+s014, s015)  Cursor gross margin -23%: per $100 paid (100 mint tiles), $123 to deliver (graphite tiles,
//                            the 23 beyond the revenue hatched coral)
//   ch06_s008 (+s009)        Google pays ~$2.7B for a license, then the founders walk back across the route
//   ch06_s014 (+s015)        filing: liabilities $50-100M (solid to 50, dashed to 100) vs ~$57M unrestricted cash
//   ch06_s019 (+s020)        scale reveal: Disney's $20M sliver, then the $2,700M Google tower on the same scale
//   ch09_s044 (+s045, s046)  $518B+ of compute commitments: a decade-long contract bar, six partners, ~80% locked
// Numbers come from the scene JSON only; heights share one scale inside each design; source chip on every number.
import { kit, tilePlate, dressUp } from './numbers.js';

const num = v => parseFloat(String(v).replace(/[^\d.]/g, ''));
const accelT = (n, a, b, p = .55) => k => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p);

const DESIGNS = {
  // ======================================================== ch05: Cursor valuation climb
  ch05_s002(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K), s3 = K.S[i + 1], ch = s3 && s3.chart;
    if (!ch || ch.y.length !== 3 || num(s.stat.value) !== ch.y[0]) throw new Error('data');
    const t0 = K.t0s(i), TV = [k.at(i, 'two', t0 + 4), k.at(i + 1, 'nine', K.t0s(i + 1) + .1), k.at(i + 1, 'twenty-nine', K.t0s(i + 1) + 2.5)];
    const SC = .36, X = [1.5, 9, 16.5], hgt = j => ch.y[j] * SC;
    TV.forEach((tv, j) => { ev(tv - .1, 'servo', { gain: .6, up: 1 }); ev(tv + .4, 'note', { m: [67, 72, 79][j] }); });
    ev(t0 + .2, 'paper', { gain: .6 });
    return {
      span: 2,
      board: { w: 22, d: 9, hue: 'hero', name: 'CURSOR' },
      frame: { x: 7, y: 4.5, z: 2, k: 38, sx: -150, sy: 40 },
      motion: 'hold',
      shots: [[TV[1] + .1, { x: 9, y: 4.5, z: 3, k: 34, sx: -150, sy: 40 }], [TV[2] - .2, { x: 9, y: 4.5, z: 3, k: 33, sx: -150, sy: 40 }], [TV[2] + .9, { x: 11, y: 4.5, z: 6.5, k: 22, sx: -170, sy: 70 }]],
      world(iso, t) {
        X.forEach((x, j) => {
          const r = P.rising(t, TV[j] - .2, .6); if (!r) return;
          iso.box(x, 2.5, 0, 3.2, 3.2, hgt(j) * r.sz, tri(j === 2 ? HUE.hero : K.pale('hero', .3), .22, .26));
        });
        // step line: leads each pillar (drawn before the solid arrives)
        const pts = []; X.forEach((x, j) => { if (t > TV[j] - .5) { if (j) pts.push([x - .1, 2.5, hgt(j - 1)]); pts.push([x, 2.5, hgt(j)]); pts.push([x + 3.2, 2.5, hgt(j)]); } });
        if (pts.length > 1) iso.line3(pts, INK, 2, { dash: [7, 5], layer: iso.L0 + 6 });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: ch.title, source: s.source });
        X.forEach((x, j) => {
          const [ax, ay] = iso.L(x + 1.6, 2.5, hgt(j));
          U.pinAt(g, ax, ay, { a: seg(t, TV[j] + .3, TV[j] + .9), up: [60, 110, 50][j], dir: j === 2 ? 1 : -1, len: 30, lines: [String(ch.x[j]).toUpperCase()], ts: 22, num: K.fmt(ch.y[j], ch.unit), ns: j === 2 ? 64 : 48 });
        });
      },
    };
  },

  // ======================================================== ch05: Cursor -23% gross margin, $100 paid vs $123 to deliver
  ch05_s013(K, i, s) {
    const { U, HUE, seg, ev } = K, k = kit(K), S = K.S, s15 = S[i + 2], ch = s15 && s15.chart;
    if (!ch || ch.y.length !== 2 || ch.y[0] !== 100 || ch.y[1] - ch.y[0] !== Math.abs(num(s.stat.value))) throw new Error('data');
    const t0 = K.t0s(i), tN = k.at(i, 'negative', t0 + 5), t23 = k.at(i, 'twenty-three', tN + .4), tS = K.t0s(i + 1);
    const tH = k.at(i + 2, 'hundred', K.t0s(i + 2) + .3), tC = k.at(i + 2, 'twenty-three', K.t0s(i + 2) + 3.8);
    const arrR = accelT(100, t0 + .4, t0 + 1.6), arrC = accelT(ch.y[1], tN - .6, t23, .6);
    ev(t0 + .4, 'rattle', { gain: .5 }); ev(tN - .6, 'rattle', { gain: .6 }); ev(t23, 'thud', { gain: .9 }); ev(tH, 'note', { m: 72 }); ev(tC, 'note', { m: 64 });
    return {
      span: 3,
      board: { w: 18, d: 18, hue: 'hero', name: 'PER $100 OF CURSOR REVENUE' },
      frame: { x: 9, y: 9, z: 1, k: 28, sx: -80, sy: 40 },
      motion: 'zoom_in', drift: .5,
      world(iso, t) {
        tilePlate(K, iso, t, { x: 1.3, y: 1.3, arr: arrR, col: () => HUE.kept });
        tilePlate(K, iso, t, { x: 1.3, y: 1.3, z0: .62, n: ch.y[1], arr: arrC, col: () => HUE.cost, hatch: j => j >= 100, kit: k });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: 'Cursor gross margin', sub: s.stat.label, source: s.source, maxW: 520 });
        U.card(g, 80, 330, 440, 176, seg(t, t0 + 1, t0 + 1.5));
        U.keyRow(g, 108, 372, HUE.kept, '1 tile = $1 customers paid', seg(t, t0 + 1.1, t0 + 1.6));
        U.keyRow(g, 108, 418, HUE.cost, '1 tile = $1 cost to deliver', seg(t, tN - .5, tN));
        U.keyRow(g, 108, 464, HUE.loss, 'cost beyond what came in', seg(t, t23 - .2, t23 + .3), { hatch: true });
        const fo = 1 - seg(t, tH - .4, tH);
        const [ax, ay] = iso.L(15.1, 1.3, 2);
        g.save(); g.globalAlpha *= fo;
        U.pinAt(g, ax, ay, { a: seg(t, t23 + .1, t23 + .7), up: 170, dir: 1, len: 40, lines: ['GROSS MARGIN'], ts: 22, num: s.stat.value, ns: 80, dot: 'loss', note: t > tS ? 'before a single salary' : null, noteSize: 26 });
        g.restore();
        const [bx, by] = iso.L(15.1, 1.3 + 13.8, .6), [cx, cy] = iso.L(15.1, 1.3, 1.9);
        U.pinAt(g, bx, by, { a: seg(t, tH + .2, tH + .8), up: -60, dir: 1, len: 40, lines: [String(ch.x[0]).toUpperCase()], ts: 22, num: K.fmt(ch.y[0], ch.unit), ns: 52, dot: 'kept' });
        U.pinAt(g, cx, cy, { a: seg(t, tC, tC + .6), up: 150, dir: 1, len: 40, lines: [String(ch.x[1]).toUpperCase()], ts: 22, num: K.fmt(ch.y[1], ch.unit), ns: 60, dot: 'cost' });
        if (t > tH) U.srcChip(g, cx + 52, cy - 70, s15.source, seg(t, tH + .4, tH + .9));
      },
    };
  },

  // ======================================================== ch06: Google pays ~$2.7B, founders walk back
  ch06_s008(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eio, ev } = K, k = kit(K), s9 = K.S[i + 1];
    if (!s9 || !/founders/.test(s9.text)) throw new Error('order');
    const t0 = K.t0s(i), tG = k.at(i, 'Google', t0 + 1.4), tPay = k.at(i, 'paid', t0 + 2.8), tV = k.at(i, 'two', t0 + 3.3), tL = k.at(i, 'license', t0 + 5.3);
    const tF = k.at(i + 1, 'founders', K.t0s(i + 1) + 1), tT = k.at(i + 1, 'research', K.t0s(i + 1) + 2);
    const G = [4, 4], C = [17, 6], RT = [[6.5, 6.5, .05], [15, 6.5, .05]];
    ev(tG - .2, 'thud', { gain: .7 }); ev(t0 + .3, 'thud', { gain: .6 }); for (let j = 0; j < 5; j++) ev(tPay + j * .25, 'coin', { gain: .7 }); ev(tV, 'note', { m: 76 }); ev(tL, 'paper', { gain: .6 });
    return {
      span: 2,
      board: { w: 22, d: 12, hue: 'model', name: 'AUGUST 2024' },
      frame: { x: 11, y: 6, z: 2.5, k: 30, sx: 0, sy: 60 },
      motion: 'zoom_in',
      world(iso, t) {
        P.put(iso, t, tG - .2, G[0], G[1], 0, I => P.tower(I, { c: 'stone' }));
        P.put(iso, t, t0 + .3, C[0], C[1], 0, I => { I.box(-2, -2, 0, 4, 4, .8, tri(HUE.hero)); I.push(0, .4, .8); P.phone(I, { c: HUE.model, h: 3 }); I.pop(); I.push(1.5, 1.8, .8); P.bubble(I, { w: 1.6 }); I.pop(); });
        const ra = seg(t, tPay - .5, tPay);
        if (ra > 0) P.route(iso, RT, ra, { off: -t * 25, layer: iso.L0 + 6 });
        for (let j = 0; j < 5; j++) {                         // cash bricks travel Google -> Character.AI and stack there
          const ta = tPay + j * .25, f = eio(seg(t, ta, ta + .9)); if (t < ta) continue;
          const x = RT[0][0] + (RT[1][0] - RT[0][0]) * f, z = Math.sin(f * Math.PI) * 1.2 + (f >= 1 ? 0 : 0);
          iso.push(f >= 1 ? 14.4 : x, f >= 1 ? 3.4 : 6.5 - f * 3.1, f >= 1 ? j * .52 : z); P.cashBrick(iso, {}); iso.pop();
        }
        // s009: both founders, then part of the research team, walk back to the buyer
        [[tF, 0], [tF + .25, 1], [tT, 2], [tT + .3, 3], [tT + .55, 4]].forEach(([ta, j]) => {
          if (t < ta) { P.figure(iso, C[0] - 2.6 - (j % 3) * .9, C[1] + 1.8 + Math.floor(j / 3) * .9, .02, { body: j < 2 ? '#4E5560' : HUE.stone, t: 0, face: -1 }); return; }
          const f = eio(seg(t, ta, ta + 2.2)), x = C[0] - 2.6 - (j % 3) * .9 + (G[0] + 2.8 - (C[0] - 2.6)) * f;
          P.figure(iso, x, C[1] + 1.8 + Math.floor(j / 3) * .9 - f * 1.2, .02, { body: j < 2 ? '#4E5560' : HUE.stone, t, face: -1, walk: f < 1 });
        });
      },
      overlay(g, iso, t) {
        const [gx, gy] = iso.L(G[0], G[1], 6.2), [cx, cy] = iso.L(C[0] + 2, C[1] - 2, .8);
        U.pinAt(g, gx, gy, { a: seg(t, tG, tG + .6), up: 60, dir: -1, len: 36, lines: ['GOOGLE'], ts: 24 });
        U.pinAt(g, cx, cy, { a: seg(t, t0 + .5, t0 + 1.1), up: 40, dir: 1, len: 60, lines: ['CHARACTER.AI'], ts: 24 });
        const [mx, my] = iso.L(11, 6.5, 1.5);
        U.pinAt(g, mx, my, { a: seg(t, tV, tV + .6), up: 230, dir: 1, len: 40, lines: ['LICENSE DEAL'], ts: 22, num: s.stat.value, ns: 72, dot: 'kept' });
        if (t > tV) { const [sx2, sy2] = [mx + 52, my - 230 + 92]; U.srcChip(g, sx2, sy2, s.source, seg(t, tV + .4, tV + .9)); }
        if (t > tF - .2) { const [fx, fy] = iso.L(C[0] - 4, C[1] + 2, 2.6); U.pinAt(g, fx, fy, { a: seg(t, tF, tF + .6), up: -90, dir: -1, len: 36, lines: ['BOTH FOUNDERS', '+ PART OF THE TEAM'], ts: 22 }); }
      },
    };
  },

  // ======================================================== ch06: liabilities $50-100M vs ~$57M cash
  ch06_s014(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K), s15 = K.S[i + 1];
    const m = String(s.stat.value).match(/\$(\d+)\s*[–-]\s*(\d+)M/); if (!m || !s15 || s15.type !== 'stat') throw new Error('data');
    const lo = +m[1], hi = +m[2], cash = num(s15.stat.value), SC = .1;
    const t0 = K.t0s(i), tLo = k.at(i, 'fifty', t0 + 2.2), tHi = k.at(i, 'hundred', t0 + 3.2), tC = k.at(i + 1, 'fifty-seven', K.t0s(i + 1) + 1.1);
    ev(tLo - .1, 'servo', { gain: .6, up: 1 }); ev(tHi, 'pen', { d: .5 }); ev(tC - .1, 'servo', { gain: .6, up: 1 }); ev(tC + .5, 'note', { m: 67 });
    return {
      span: 2,
      board: { w: 16, d: 10, hue: 'model', name: 'CHAPTER 11 FILING' },
      frame: { x: 8, y: 5, z: 4.5, k: 34, sx: -160, sy: 60 },
      motion: 'zoom_in',
      world(iso, t) {
        const r1 = P.rising(t, tLo - .2, .6);
        if (r1) iso.box(2.5, 3, 0, 4, 4, lo * SC * r1.sz, tri(HUE.cost));
        const da = seg(t, tHi - .3, tHi + .5);
        if (da > 0) {                                        // the range: a dashed box from 50 up to 100, edges drawn upward
          const z0 = lo * SC, z1 = z0 + (hi - lo) * SC * eo(da), x0 = 2.5, x1 = 6.5, y0 = 3, y1 = 7, o = { dash: [6, 4], layer: iso.L0 + 6 };
          for (const [x, y] of [[x0, y1], [x1, y1], [x1, y0]]) iso.line3([[x, y, z0], [x, y, z1]], INK, 2, o);
          if (da >= 1) iso.line3([[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [x0, y1, z1]], INK, 2, o);
        }
        const r2 = P.rising(t, tC - .2, .6);
        if (r2) iso.box(9.5, 3, 0, 4, 4, cash * SC * r2.sz, tri(HUE.kept));
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: 'Character.AI in bankruptcy', sub: 'What it owed vs what it held', stamp: 'ESTIMATE', source: s.source, maxW: 520 });
        const [ax, ay] = iso.L(2.5, 7, hi * SC), [bx, by] = iso.L(13.5, 3, cash * SC);
        U.pinAt(g, ax, ay, { a: seg(t, tHi, tHi + .6), up: 70, dir: -1, len: 36, lines: ['LIABILITIES'], ts: 22, num: s.stat.value, ns: 54, note: 'estimated range', noteSize: 22 });
        U.pinAt(g, bx, by, { a: seg(t, tC + .2, tC + .8), up: 80, dir: 1, len: 36, lines: ['UNRESTRICTED CASH'], ts: 22, num: s15.stat.value, ns: 54, dot: 'kept' });
        if (t > tC) U.srcChip(g, bx + 48, by - 80 + 80, s15.source, seg(t, tC + .5, tC + 1));
      },
    };
  },

  // ======================================================== ch06: $20M offer, then the $2.7B tower on the same scale
  ch06_s019(K, i, s) {
    const { U, P, HUE, INK, tri, seg, ev } = K, k = kit(K), s20 = K.S[i + 1], ch = s20 && s20.chart;
    if (!ch || ch.y.length !== 2 || ch.y[1] !== num(s.stat.value) || ch.unit !== '$M') throw new Error('data');
    const [big, small] = ch.y, SC = .01;                      // 0.01 cell per $1M: the offer is a 0.2-cell sliver, the deal 27 cells
    const t0 = K.t0s(i), tS = k.at(i, 'twenty', t0 + .4), tG = k.at(i + 1, 'Google', K.t0s(i + 1) + .6), tB = k.at(i + 1, 'two', K.t0s(i + 1) + 1.1);
    ev(tS, 'tile', { gain: .9 }); ev(tG - .2, 'servo', { gain: .9, up: 1 }); ev(tB + .4, 'thud', { gain: 1 }); ev(tB + .6, 'note', { m: 55 });
    const Ht = big * SC;
    return {
      span: 2,
      board: { w: 16, d: 12, hue: 'model', name: 'WHAT IT FETCHED' },
      frame: { x: 10.5, y: 6, z: .2, k: 78, sx: 0, sy: 40 },
      motion: 'hold',
      shots: [[tG - .3, { x: 10.5, y: 6, z: .2, k: 72, sx: 0, sy: 40 }], [tB + .25, { x: 7.5, y: 6, z: Ht * .48, k: 20.5, sx: -120, sy: 30 }], [K.t1s(i + 1), { x: 7.5, y: 6, z: Ht * .48, k: 20, sx: -120, sy: 30 }]],
      world(iso, t) {
        P.put(iso, t, tS, 10.5, 6, 0, I => I.box(-1.5, -1.5, 0, 3, 3, small * SC, tri(HUE.kept)));
        P.figure(iso, 13.6, 4.2, 0, { body: HUE.stone, t, face: -1, arm: .2 });
        const r = P.rising(t, tG - .2, .9);
        if (r) iso.box(2.5, 4.5, 0, 3, 3, Ht * r.sz, tri(HUE.kept, .22, .3));
        else if (t > tG - .8) iso.line3([[2.5, 4.5, 0], [5.5, 4.5, 0], [5.5, 7.5, 0], [2.5, 7.5, 0], [2.5, 4.5, 0]], INK, 2, { dash: [6, 4] });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .3, { title: ch.title, sub: 'Both on one scale', source: s.source, maxW: 480 });
        const [ax, ay] = iso.L(12, 6, small * SC);
        U.pinAt(g, ax, ay, { a: seg(t, tS + .2, tS + .8), up: 120, dir: 1, len: 40, lines: [String(ch.x[1]).toUpperCase()], ts: 22, num: s.stat.value, ns: 56 });
        const [bx, by] = iso.L(5.5, 4.5, Ht);
        U.pinAt(g, bx, by, { a: seg(t, tB, tB + .5), up: -40, dir: 1, len: 40, lines: [String(ch.x[0]).toUpperCase()], ts: 22, num: K.fmt(big, ch.unit), ns: 64 });
      },
    };
  },

  // ======================================================== ch09: $518B+ compute commitments, ~80% can't be cancelled
  ch09_s044(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, back, ev } = K, k = kit(K), S = K.S, s46 = S[i + 2];
    if (!s46 || s46.type !== 'stat' || !/\d/.test(s.stat.value)) throw new Error('data');
    const pct = num(s46.stat.value); if (!(pct > 0 && pct <= 100)) throw new Error('pct');
    const t0 = K.t0s(i), tV = k.at(i, 'eighteen', t0 + 3.4), tD = k.at(i + 1, 'decade', K.t0s(i + 1) + 1.6), tSix = k.at(i + 1, 'six', K.t0s(i + 1) + 2.1), tE = k.at(i + 2, 'eighty', K.t0s(i + 2) + .2), tCa = k.at(i + 2, "can't", tE + .9);
    const NSEG = 10, NL = Math.round(pct / 10), X0 = 1.5, SW = 1.9;
    ev(t0 + .3, 'pen', { d: .8 }); ev(tV, 'thud', { gain: .9 }); ev(tD, 'rattle', { gain: .5 }); for (let j = 0; j < 6; j++) ev(tSix + j * .12, 'block', { gain: .6 }); for (let j = 0; j < 3; j++) ev(tE + .2 + j * .2, 'clink', { gain: .6 });
    return {
      span: 3,
      board: { w: 22, d: 12, hue: 'cost', name: 'ANTHROPIC COMMITMENTS' },
      frame: { x: 11, y: 6, z: 1.5, k: 31, sx: 0, sy: 90 },
      motion: 'zoom_in', drift: .5,
      world(iso, t) {
        const la = seg(t, t0 + .3, t0 + 1.1);                 // the contract outline draws first, then it fills
        if (la > 0) iso.line3(P.polyAt([[X0, 7, 0], [X0 + NSEG * SW, 7, 0], [X0 + NSEG * SW, 9.6, 0], [X0, 9.6, 0], [X0, 7, 0]], eo(la)).pts, INK, 2, { dash: [7, 5] });
        for (let j = 0; j < NSEG; j++) {
          const r = P.rising(t, tV - .4 + j * .05, .5); if (!r) continue;
          const locked = j < NL && t > tE + .15 * j / NL;
          iso.box(X0 + j * SW + .08, 7.05, 0, SW - .16, 2.5, (locked ? 1.6 : 1.2) * r.sz, tri(locked ? K.dark('cost', .25) : HUE.cost));
          if (locked && t > tE + .2) { const f = back(seg(t, tE + .2 + j * .06, tE + .5 + j * .06), 2); if (f > 0) iso.push(X0 + j * SW + SW / 2, 8.3, 1.6, 0, f), iso.box(-.35, -.25, 0, .7, .5, .55, tri('#C8CDD6')), iso.box(-.22, -.1, .55, .44, .2, .3, tri('#8A909C')), iso.pop(); }
        }
        if (t > tD - .3) for (let j = 0; j <= NSEG; j++) { const a = seg(t, tD - .3 + j * .04, tD + j * .04); if (a > 0) iso.line3([[X0 + j * SW, 9.9, 0], [X0 + j * SW, 9.9 + .7 * a, 0]], INK, 1.6); }
        for (let j = 0; j < 6; j++) P.put(iso, t, tSix + j * .12, 2.6 + j * 3.3, 3, 0, I => P.dataHall(I, {}), { s: .3 });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: 'Compute commitments', sub: s.stat.label, source: s.source, maxW: 560 });
        const [ax, ay] = iso.L(X0 + NSEG * SW, 7, 1.6);
        U.pinAt(g, ax, ay, { a: seg(t, tV + .1, tV + .7), up: 50, dir: 1, len: 40, lines: ['AT LEAST'], ts: 22, num: s.stat.value, ns: 72 });
        const [dx, dy] = iso.L(X0 + NSEG * SW / 2, 10.6, 0);
        U.pinAt(g, dx, dy, { a: seg(t, tD, tD + .6), up: -50, dir: 1, len: 36, lines: ['ABOUT A DECADE'], ts: 22 });
        const [px, py] = iso.L(2.6 + 5 * 3.3, 3, 1.4);
        U.pinAt(g, px, py, { a: seg(t, tSix + .6, tSix + 1.2), up: 110, dir: 1, len: 36, lines: ['SIX PARTNERS'], ts: 22 });
        const [lx, ly] = iso.L(X0 + NL * SW / 2, 7, 1.6);
        U.pinAt(g, lx, ly, { a: seg(t, tCa, tCa + .6), up: 200, dir: 1, len: 40, lines: ["CAN'T BE CANCELLED"], ts: 22, num: s46.stat.value, ns: 60 });
        if (t > tCa) U.srcChip(g, lx + 52, ly - 200 + 82, s46.source, seg(t, tCa + .4, tCa + .9));
      },
    };
  },
};

for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => dressUp(f(K, i, s)); }
export default DESIGNS;

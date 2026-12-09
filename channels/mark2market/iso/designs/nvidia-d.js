// Hand designs for nvidia-doc ch08-ch09 (Isometric Dossier look). index.js gates this file to nvidia-doc.
//   ch08_s003 (+s004..s006)  Reinstatement day: Nov 20 / Nov 23 price pillars, a faceless figure walks back; ~$950B lands
//                            as hero cubes (1 cube = $10B), then the rest of the company's value stacks on top
//                            (from the s005 donut), and everything but the one-day gain greys on "one person's".
//   ch08_s019                Circular financing (critics' concern): NVIDIA funds a customer, the customer's spending
//                            comes back as revenue; a slowdown stops the loop and hits both sides.
//   ch08_s040 (+s041)        How wide the board's investigation reaches, per NVIDIA's Dec 4 SEC filing: four case files
//                            on routes out of one boardroom table, each landing on its words.
//   ch09_s006                Key-person risk: one figure holds up the whole company; four exposures tie to him.
//   ch09_s013 (+s014, s015)  Watch three things: three posts along a route, the camera walks post to post, then pulls out.
//   ch09_s017                Market value peak -> two months later: Isotype cube towers (1 cube = $0.1T), the gap dashed.
// ch08/ch09 are re-voiced on 10 Dec (market-close update): every number is read from the scene JSON (stat.value,
// chart.y via K.fmt), every build time is wtry(word) ?? a fallback inside the scene, and each design checks the scene
// text it expects and returns null (generic renderer) when the scene moved.
import { kit, dressUp } from './numbers.js';

const num = v => parseFloat(String(v).replace(/[^\d.]/g, ''));
const has = (s, re) => !!s && re.test(String(s.text || ''));

// shared helpers
function nk(K) {
  const { seg } = K;
  const H = {};
  // word time clamped into the scene, else the fraction f of the scene
  H.w = (i, word, f, n = 0) => {
    const a = K.t0s(i), b = K.t1s(i), t = K.wtry(i, word, n);
    return t != null && t >= a - .05 && t <= b + .05 ? t : a + (b - a) * f;
  };
  // keep a list of times increasing (at least gap apart), inside [a, b]
  H.mono = (T, gap = .3) => { for (let k = 1; k < T.length; k++) if (T[k] < T[k - 1] + gap) T[k] = T[k - 1] + gap; return T; };
  // one Isotype cube grid: k -> position; arrival arr(k); colour col(k); keep(k) exempts from desat
  H.cubes = (iso, t, o) => {
    const { n, cols, rows, x, y, z0 = 0, s = .84, p = 1, from = 0 } = o;
    for (let k = from; k < from + n; k++) {
      const st = K.P.landing(t, o.arr(k), { H: 4, fall: .2, sq: .14, d: .16 }); if (!st) continue;
      const L = Math.floor(k / (cols * rows)), r = Math.floor((k % (cols * rows)) / cols), c = k % cols;
      const keep0 = iso.keep; iso.keep = !!(o.keep && o.keep(k));
      iso.box(x + c * p, y + r * p, z0 + L * p * .9 + st.dz, s, s, s * .9 * st.sz, K.tri(o.col(k), .24, .24));
      iso.keep = keep0;
    }
  };
  H.layerTop = (n, cols, rows, p = 1) => Math.ceil(n / (cols * rows)) * p * .9;
  // a case folder lying flat: three sheets and a tabbed cover
  H.folder = (iso, o = {}) => {
    const c = o.c || K.pale('stone', .1);
    iso.box(-1.25, -.95, 0, 2.5, 1.9, .14, K.tri(K.PAPER, .12, .2));
    iso.box(-1.15, -.85, .14, 2.3, 1.7, .1, K.tri('#f8f1de', .1, .18));
    iso.box(-1.3, -1.0, .24, 2.6, 2.0, .12, K.tri(c, .2, .26));
    iso.box(-1.3, -1.32, .24, 1.0, .34, .12, K.tri(c, .2, .26));
  };
  // a flat plinth with a front lip (a "post")
  H.plinth = (iso, x, y, w, d, h, c, a = 1) => { if (a <= 0) return; iso.box(x - w / 2, y - d / 2, 0, w, d, h * a, K.tri(c, .2, .26)); };
  H.fade = (t, a, b) => seg(t, a, b);
  return H;
}

const DESIGNS = {
  // ======================================================== ch08: reinstatement day, one person's return
  ch08_s003(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, ev } = K, k = kit(K), H = nk(K), S = K.S;
    if (!has(s, /returned/i) || !/jump/i.test(s.text)) return null;
    const s4 = S[i + 1];
    if (!s4 || s4.type !== 'stat' || !/\$\s*[\d.,]+\s*B/i.test(s4.stat.value)) return null;
    const vAdd = num(s4.stat.value); if (!(vAdd > 50 && vAdd < 5000)) return null;
    // s005 donut (gain vs rest of the company) and s006 "one person's return" are optional: span shrinks without them
    const s5 = S[i + 2], ch = s5 && s5.chart;
    const okDonut = !!(ch && ch.kind === 'donut' && ch.y.length === 2 && ch.unit === '$B' && Math.abs(ch.y[0] - vAdd) < 1 && ch.y[1] > 0 && ch.y[1] < 20000);
    const s6 = okDonut ? S[i + 3] : null, okOne = has(s6, /one person/i);
    const span = okDonut ? (okOne ? 4 : 3) : 2;
    // the two closes the narration speaks (from the price chart later in the chapter; labels drop out if it moved)
    const pc = S.find(x => x.chart && x.chart.unit === '$' && x.chart.x.some(v => /nov 20/i.test(v)) && x.chart.x.some(v => /nov 23/i.test(v)));
    const pr = pc ? [pc.chart.y[pc.chart.x.findIndex(v => /nov 20/i.test(v))], pc.chart.y[pc.chart.x.findIndex(v => /nov 23/i.test(v))]] : null;
    const UNIT = 10, nH = Math.round(vAdd / UNIT), nR = okDonut ? Math.round(ch.y[1] / UNIT) : 0, COLS = 6, ROWS = 6;
    // timing
    const t0 = K.t0s(i), tRet = H.w(i, 'returned', .15), tJ = H.w(i, 'jumped', .35);
    let tP1 = K.wtry(i, 'twenty-five'), tP2 = K.wtry(i, 'sixty-five');
    if (tP1 == null || tP2 == null || tP2 - tP1 < 1 || tP1 < tJ) { tP1 = t0 + (K.t1s(i) - t0) * .5; tP2 = t0 + (K.t1s(i) - t0) * .8; }
    const t4 = K.t0s(i + 1), tAdd = H.w(i + 1, 'added', .05), tBil = Math.max(tAdd + .8, H.w(i + 1, 'billion', .45));
    const arrH = kk => tAdd + (tBil - tAdd) * Math.pow(kk / Math.max(1, nH - 1), .6);
    const t5 = okDonut ? K.t0s(i + 2) : 1e9, tCo = okDonut ? Math.max(t5 + 1.2, H.w(i + 2, 'company.', .75)) : 1e9;
    const arrR = kk => t5 + .3 + (tCo - t5 - .3) * Math.pow((kk - nH) / Math.max(1, nR - 1), .6);
    const tOne = okOne ? H.w(i + 3, 'one', .5) : 1e9;
    // layout (board-local cells)
    const PX = [1.2, 4.2], PY = 3.2, PSC = .03, ph = j => pr ? pr[j] * PSC : [3.6, 4.8][j];
    const FIG = [6.6, 10.6], TX = 11.5, TY = 2.5, topH = H.layerTop(nH, COLS, ROWS), topAll = H.layerTop(nH + nR, COLS, ROWS);
    // sound
    ev(t0 + .2, 'paper', { gain: .6 }); ev(tRet - .3, 'slide', { gain: .5 }); ev(tP1, 'servo', { gain: .5, up: 1 }); ev(tP2, 'servo', { gain: .7, up: 1 });
    ev(tAdd, 'rattle', { gain: .6 }); ev(tBil, 'clink', { gain: .8 });
    if (okDonut) { ev(t5 + .3, 'rattle', { gain: .5 }); ev(tCo, 'thud', { gain: .8 }); }
    if (okOne) ev(tOne, 'note', { m: 72 });
    const fr0 = { x: 5.5, y: 8.5, z: 2.5, k: 46, sx: -120, sy: 30 };
    const shots = [[tAdd - .5, fr0], [tBil + .2, { x: 11, y: 7, z: 3, k: 34, sx: -150, sy: 40 }]];
    if (okDonut) shots.push([t5 + .2, { x: 11, y: 7, z: 3, k: 34, sx: -150, sy: 40 }], [tCo + .6, { x: 10.5, y: 7, z: topAll * .45, k: 28, sx: -170, sy: 40 }]);
    if (okOne) shots.push([tOne - .2, { x: 10.5, y: 7, z: topAll * .45, k: 28, sx: -170, sy: 40 }], [K.t1s(i + 3), { x: 10, y: 7.5, z: topAll * .4, k: 29.5, sx: -170, sy: 40 }]);
    return {
      span,
      board: { w: 20, d: 14, hue: 'hero', name: 'REINSTATEMENT DAY' },
      frame: fr0,
      motion: 'hold',
      shots,
      desat: t => okOne ? .85 * seg(t, tOne, tOne + .6) : 0,
      world(iso, t) {
        // price pillars (true zero), the step line leads
        [0, 1].forEach(j => {
          const ta = j ? tP2 : tP1, r = P.rising(t, ta - .25, .6);
          if (t > ta - .7 && !r) iso.line3([[PX[j], PY, 0], [PX[j] + 2, PY, 0], [PX[j] + 2, PY + 2, 0], [PX[j], PY + 2, 0], [PX[j], PY, 0]], INK, 1.6, { dash: [5, 4] });
          if (r) { const kp = iso.keep; iso.keep = j === 1; iso.box(PX[j], PY, 0, 2, 2, ph(j) * r.sz, tri(j ? HUE.hero : K.pale('stone', .1), .22, .26)); iso.keep = kp; }
        });
        const la = seg(t, tP2 - .6, tP2);
        if (la > 0) iso.line3(P.polyAt([[PX[0], PY, ph(0)], [PX[0] + 2, PY, ph(0)], [PX[1], PY, ph(0)], [PX[1], PY, ph(1)], [PX[1] + 2, PY, ph(1)]], eo(la)).pts, INK, 2, { dash: [7, 5], layer: iso.L0 + 6 });
        // the figure walks back in and steps onto a small plinth
        const wf = eio(seg(t, tRet - 1.0, tRet + .3)), fx = FIG[0] + 4 * (1 - wf), fy = FIG[1] + 2 * (1 - wf);
        const kp = iso.keep; iso.keep = true;
        iso.box(FIG[0] - .9, FIG[1] - .9, 0, 1.8, 1.8, .35, tri(K.pale('hero', .55), .2, .26));
        if (t > t0) P.figure(iso, fx, fy, wf >= 1 ? .35 : .35 * wf, { body: K.dark('stone', .1), t, face: -1, walk: wf < 1, arm: t > tJ ? 2.6 : .2 });
        iso.keep = kp;
        // value cubes: the one-day gain (hero, kept from desat), then the rest of the company on top
        H.cubes(iso, t, { n: nH, cols: COLS, rows: ROWS, x: TX, y: TY, arr: arrH, col: () => HUE.hero, keep: () => true });
        if (okDonut) H.cubes(iso, t, { n: nR, from: nH, cols: COLS, rows: ROWS, x: TX, y: TY, arr: arrR, col: () => K.pale('stone', .05) });
        // footprint outline leads the cubes
        const oa = seg(t, tAdd - .6, tAdd);
        if (oa > 0 && t < tAdd + .4) iso.line3(P.polyAt([[TX, TY, 0], [TX + COLS, TY, 0], [TX + COLS, TY + ROWS, 0], [TX, TY + ROWS, 0], [TX, TY, 0]], eo(oa)).pts, INK, 1.8, { dash: [6, 4] });
      },
      overlay(g, iso, t) {
        const hdrT = t < t5 ? 'Reinstatement day' : ch.title;
        const hdrS = t < t5 ? s4.stat.label : 'One day’s gain vs the whole company';
        k.hdr(g, t, t0 + .2, { title: hdrT, sub: hdrS, maxW: 560 });
        // pillars
        [0, 1].forEach(j => {
          const ta = j ? tP2 : tP1, [ax, ay] = iso.L(PX[j] + 1, PY + 1, ph(j));
          if (pr) U.pinAt(g, ax, ay, { a: seg(t, ta + .2, ta + .8), fade: 1 - seg(t, tAdd - .6, tAdd - .2), up: j ? 120 : 70, dir: j ? 1 : -1, len: 30, lines: [String(pc.chart.x[pc.chart.x.findIndex(v => (j ? /nov 23/i : /nov 20/i).test(v))]).toUpperCase() + ' CLOSE'], ts: 22, num: K.fmt(pr[j], '$'), ns: 44, dot: j ? 'hero' : 'stone' });
        });
        if (pr && t > tP2 && t < tAdd) { g.save(); g.globalAlpha *= 1 - seg(t, tAdd - .6, tAdd - .2); U.srcChip(g, 90, 860, pc.source, seg(t, tP2 + .5, tP2 + 1)); g.restore(); }
        // figure
        const [fx, fy] = iso.L(FIG[0], FIG[1], 2.9);
        const one = okOne && t > tOne, fa = one ? seg(t, tOne + .1, tOne + .7) : seg(t, tRet, tRet + .6), ff = one ? 1 : 1 - seg(t, tAdd - .6, tAdd - .2);
        U.pinAt(g, fx, fy, { a: fa, fade: ff, up: 70, dir: 1, len: 30, lines: [okOne && t > tOne ? 'ONE PERSON’S RETURN' : 'HUANG RETURNS'], ts: 24, dot: 'hero' });
        // key
        U.card(g, 80, 330, 330, 70, seg(t, tAdd - .3, tAdd + .2));
        U.keyRow(g, 106, 366, HUE.hero, '1 cube ≈ $' + UNIT + 'B', seg(t, tAdd - .2, tAdd + .3));
        // the gain
        const [hx, hy] = iso.L(TX + COLS, TY, topH);
        U.pinAt(g, hx, hy, { a: seg(t, tBil, tBil + .6), up: okDonut && t > t5 ? 40 : 110, dir: 1, len: 40, lines: ['ADDED IN ONE DAY'], ts: 22, num: s4.stat.value, ns: 60, dot: 'hero' });
        if (t > tBil && t < t5) U.srcChip(g, hx + 52, hy + 4, s4.source, seg(t, tBil + .4, tBil + .9));
        if (t >= t5) U.srcChip(g, 90, 860, s4.source === s5.source ? s4.source : s4.source + ' · ' + s5.source, seg(t, t5, t5 + .4));
        if (okDonut) {
          const [rx, ry] = iso.L(TX + COLS, TY, topAll);
          U.pinAt(g, rx, ry, { a: seg(t, tCo, tCo + .6), up: 60, dir: 1, len: 40, lines: [String(ch.x[1]).toUpperCase()], ts: 22, num: K.fmt(ch.y[1], ch.unit), ns: 52, dot: 'stone' });
        }
      },
    };
  },

  // ======================================================== ch08: circular financing, one slowdown, two hits
  ch08_s019(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, back, ev } = K, k = kit(K), H = nk(K);
    if (!has(s, /circular/i) || !/slowdown/i.test(s.text)) return null;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const T = H.mono([H.w(i, 'circular-financing', .18), H.w(i, 'customer', .37), H.w(i, 'funded', .48), H.w(i, 'nvidia', .56), H.w(i, 'slowdown', .62), H.w(i, 'revenue', .69), H.w(i, 'investments', .81)], .3);
    const [tLoop, tCus, tFund, tBack, tSlow, tHit1, tHit2] = T;
    const NV = [4.6, 8.6], CU = [15.6, 5.2], GATE = [10.4, 7.4];
    // two arcs: top (NVIDIA -> customer: investment), bottom (customer -> NVIDIA: spending = revenue)
    const OUT = [[7.4, 6.6, .05], [9.6, 3.8, .05], [12.6, 3.8, .05]], BACK = [[13.0, 8.6, .05], [11.0, 11.2, .05], [7.4, 11.2, .05]];
    const chipOk = K.canUse('chip'), hallOk = K.canUse('dataHall');
    if (chipOk) K.use('chip'); if (hallOk) K.use('dataHall');
    ev(t0 + .2, 'paper', { gain: .6 }); ev(tLoop, 'pen', { d: .8 }); ev(t0 + .4, 'thud', { gain: .6 }); ev(tCus - .2, 'thud', { gain: .6 });
    ev(tFund, 'coin', { gain: .7 }); ev(tBack, 'coin', { gain: .7, p: 1.1 }); ev(tSlow, 'servo', { gain: .6 }); ev(tSlow + .35, 'thud', { gain: .7 }); ev(tHit1, 'hit', { gain: .8 }); ev(tHit2, 'hit', { gain: .8 });
    const stopAt = tSlow + .3;
    const flow = (t, ta, path, n) => {             // coins circulating on a path until the slowdown, then frozen
      const out = [];
      for (let j = 0; j < n; j++) {
        if (t < ta + j * .3) continue;
        const tt = Math.min(t, stopAt), u = (((tt - ta) * .4 + j / n) % 1 + 1) % 1;
        out.push([P.polyAt(path, u).p, t > stopAt]);
      }
      return out;
    };
    const shrink = (t, th) => 1 - .5 * eo(seg(t, th, th + .6));
    return {
      board: { w: 20, d: 14, hue: 'stone', name: 'CIRCULAR FINANCING' },
      frame: { x: 10, y: 7.4, z: 1.5, k: 36, sx: -170, sy: 40 },
      motion: 'zoom_in', drift: .4,
      world(iso, t) {
        // NVIDIA: hero plinth with a generic chip; revenue (kept) at its front, its own investment stakes (cost) behind
        P.put(iso, t, t0 + .4, NV[0], NV[1], 0, I => {
          I.box(-2.6, -2.6, 0, 5.2, 5.2, .9, tri(HUE.hero, .2, .26));
          I.push(.3, -.3, .9); if (chipOk) P.chip(I, { s: 3.0, c: HUE.compute }); else I.box(-1.2, -1.2, 0, 2.4, 2.4, .6, tri(HUE.compute)); I.pop();
        });
        const rv = P.rising(t, tBack + .3, .5);
        if (rv) iso.box(NV[0] - 2.3, NV[1] + 3.0, 0, 2.0, 2.0, 3.0 * rv.sz * shrink(t, tHit1), tri(HUE.kept));
        const st = P.rising(t, tFund + .3, .5);
        if (st) iso.box(NV[0] - .2, NV[1] - 5.2, 0, 2.0, 2.0, 2.4 * st.sz * shrink(t, tHit2), tri(HUE.cost));
        // customer: a data hall on a plinth
        P.put(iso, t, tCus - .2, CU[0], CU[1], 0, I => {
          I.box(-2.6, -2.6, 0, 5.2, 5.2, .4, tri(K.pale('stone', .1), .2, .26));
          I.push(0, 0, .4, 0, .55); if (hallOk) P.dataHall(I, {}); else P.tower(I, { c: 'stone' }); I.pop();
        });
        // routes, then coins
        const off = -Math.min(t, stopAt) * 30, la = seg(t, tLoop - .2, tLoop + .7), lb = seg(t, tLoop + .2, tLoop + 1.1);
        if (la > 0) P.route(iso, OUT, la, { off, layer: iso.L0 + 6 });
        if (lb > 0) P.route(iso, BACK, lb, { off, layer: iso.L0 + 6 });
        for (const [p, frz] of flow(t, tFund, OUT, 3)) P.coin(iso, p[0], p[1], .1, { s: .85, c: frz ? K.pale('stone', .2) : HUE.kept });
        for (const [p, frz] of flow(t, tBack, BACK, 3)) P.coin(iso, p[0], p[1], .1, { s: .85, c: frz ? K.pale('stone', .2) : HUE.kept });
        // slowdown: a gate post in the middle of the loop drops its bar across both routes
        const gp = P.rising(t, tSlow - .3, .4);
        if (gp) {
          iso.box(GATE[0] - .4, GATE[1] - .4, 0, .8, .8, 2.2 * gp.sz, tri(K.dark('stone', .3), .2, .26));
          const ang = (Math.PI / 2) * (1 - eo(seg(t, tSlow, tSlow + .35)));      // vertical -> horizontal (along y)
          for (const sg of [-1, 1]) iso.line3([[GATE[0], GATE[1], 1.9], [GATE[0], GATE[1] + sg * Math.cos(ang) * 3.8, 1.9 + Math.sin(ang) * 3.8]], INK, 8, { dash: [12, 9], layer: iso.L0 + 7 });
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: s.prompt || 'Circular financing', sub: 'The scenario critics worry about', maxW: 560 });
        U.stamp(g, 110, 330, 'CRITICS’ CONCERN', seg(t, tLoop + .3, tLoop + .7));
        U.stamp(g, 110, 392, 'ILLUSTRATIVE', seg(t, tLoop + .6, tLoop + 1));
        const [nx, ny] = iso.L(NV[0] - 2.6, NV[1] - 2.6, .9);
        U.pinAt(g, nx, ny, { a: seg(t, t0 + .7, t0 + 1.3), up: 60, dir: -1, len: 30, lines: ['NVIDIA'], ts: 26, dot: 'hero' });
        const [cx, cy] = iso.L(CU[0] + 2.6, CU[1] - 2.6, .4);
        U.pinAt(g, cx, cy, { a: seg(t, tCus, tCus + .6), up: 60, dir: 1, len: 30, lines: ['CUSTOMER'], ts: 26 });
        const [ox, oy] = iso.L(11.1, 3.8, .2);
        U.pinAt(g, ox, oy, { a: seg(t, tFund + .1, tFund + .7), fade: 1 - seg(t, tHit2 - .3, tHit2), up: 120, dir: 1, len: 30, lines: ['NVIDIA FUNDS PART', 'OF THE SPENDING'], ts: 22, dot: 'cost' });
        const [bx, by] = iso.L(11.0, 11.2, .2);
        U.pinAt(g, bx, by, { a: seg(t, tBack + .1, tBack + .7), fade: 1 - seg(t, tSlow - .3, tSlow), up: -60, dir: 1, len: 30, lines: ['SPENDING COMES BACK', 'AS REVENUE'], ts: 22, dot: 'kept' });
        const [sx, sy] = iso.L(GATE[0] + .4, GATE[1] + .4, 2.2);
        U.pinAt(g, sx, sy, { a: seg(t, tSlow + .2, tSlow + .7), up: -170, dir: 1, len: 30, lines: ['A SLOWDOWN'], ts: 26, dot: 'stone' });
        const [r1x, r1y] = iso.L(NV[0] - 2.3, NV[1] + 5.0, 1.2);
        U.pinAt(g, r1x, r1y, { a: seg(t, tHit1 + .1, tHit1 + .7), up: -60, dir: -1, len: 30, lines: ['HIT 1 · REVENUE'], ts: 24, dot: 'kept' });
        const [r2x, r2y] = iso.L(NV[0] + 1.8, NV[1] - 5.2, 1.4);
        U.pinAt(g, r2x, r2y, { a: seg(t, tHit2 + .1, tHit2 + .7), up: 90, dir: 1, len: 30, lines: ['HIT 2 · NVIDIA’S OWN', 'INVESTMENTS'], ts: 24, dot: 'cost' });
      },
    };
  },

  // ======================================================== ch08: the board's investigation, four strands (per the filing)
  ch08_s040(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, back, ev } = K, k = kit(K), H = nk(K), S = K.S, s41 = S[i + 1];
    if (!has(s, /investigation/i) || !/megaspeed/i.test(s.text) || !has(s41, /export/i)) return null;
    const t0 = K.t0s(i), j = i + 1;
    const tBoard = H.w(i, "board's", .23), tCov = H.w(i, 'covers', .55);
    const TS = H.mono([H.w(i, 'megaspeed', .73), H.w(j, 'employees', .25), H.w(j, 'puri', .69), H.w(j, 'export-control', .8)], 1.0);
    const FILES = [
      { p: [2.8, 2.8], lines: ['WHETHER HUANG’S TIES TO A', 'FORMER MEGASPEED EXECUTIVE', 'BROKE US LAW OR POLICY'], dir: 1, up: 110 },
      { p: [15.2, 2.8], lines: ['WHETHER HUANG BROKE', 'POLICY IN RELATIONSHIPS', 'WITH NVIDIA EMPLOYEES'], dir: 1, up: 90 },
      { p: [2.8, 12.2], lines: ['CONDUCT BY JAY PURI,', 'FORMER HEAD OF WORLDWIDE', 'FIELD OPERATIONS'], dir: -1, up: 70 },
      { p: [15.2, 12.2], lines: ['WHETHER EXPORT-CONTROL', 'RULES WERE VIOLATED'], dir: 1, up: -50 },
    ];
    const TB = [9, 7.5];
    const tag = K.attrib(s.text + ' ' + s41.text);
    ev(t0 + .2, 'paper', { gain: .6 }); ev(tBoard - .2, 'thud', { gain: .7 }); ev(tCov, 'pen', { d: 1 });
    TS.forEach((ta, n) => { ev(ta - .1, 'paper', { gain: .7 }); ev(ta + .15, 'tick', { gain: .5 }); });
    return {
      span: 2,
      board: { w: 18, d: 15, hue: 'stone', name: 'BOARD INVESTIGATION' },
      frame: { x: 9, y: 7.5, z: 1.2, k: 35, sx: -110, sy: 20 },
      motion: 'hold', drift: 0,
      world(iso, t) {
        // the boardroom table with five faceless directors behind it
        P.put(iso, t, tBoard - .2, TB[0], TB[1], 0, I => {
          I.box(-3.2, -1.2, 0, 6.4, 2.4, .9, tri(K.dark('stone', .25), .2, .26));
          I.box(-3.4, -1.4, .9, 6.8, 2.8, .18, tri(K.dark('stone', .1), .2, .26));
        });
        if (t > tBoard) for (let n = 0; n < 5; n++) {
          const ta = tBoard + .1 + n * .08; if (t < ta) continue;
          P.figure(iso, TB[0] - 2.6 + n * 1.3, TB[1] - 2.1, 0, { body: n === 2 ? K.dark('stone', .35) : K.pale('stone', .0), t, face: n < 2 ? 1 : -1, h: 2.0 });
        }
        // routes out to the four files, then each file drops in on its words
        FILES.forEach((f, n) => {
          const ra = seg(t, tCov - .2 + n * .12, tCov + .6 + n * .12);
          if (ra > 0) P.route(iso, [[TB[0] + (f.p[0] > TB[0] ? 3.4 : -3.4), TB[1] + (f.p[1] > TB[1] ? 1.4 : -1.4), .05], [f.p[0], TB[1] + (f.p[1] > TB[1] ? 1.4 : -1.4), .05], [f.p[0], f.p[1], .05]], ra, { layer: iso.L0 + 6 });
          if (ra > 0 && t < TS[n]) { const r = 1.5; iso.line3([[f.p[0] - r, f.p[1] - r, 0], [f.p[0] + r, f.p[1] - r, 0], [f.p[0] + r, f.p[1] + r, 0], [f.p[0] - r, f.p[1] + r, 0], [f.p[0] - r, f.p[1] - r, 0]], INK, 1.5, { dash: [5, 4], a: .6 }); }
          P.put(iso, t, TS[n], f.p[0], f.p[1], 0, I => {
            I.box(-1.6, -1.6, 0, 3.2, 3.2, .4, tri(K.pale('stone', .2), .2, .26));
            I.push(0, 0, .4, 0, 1.15); H.folder(I, { c: K.pale('cost', .45) }); I.pop();
            I.text3('?', .1, .3, .78, { plane: 'xz', size: 1.5, weight: 800, face: INK, tri: tri('#7B808C'), align: 'center', extrude: .15 });
          });
        });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: s.prompt || 'How wide the board’s probe reaches', sub: 'According to NVIDIA’s Dec 4 SEC filing', stamp: tag, source: s.source, maxW: 600 });
        const [bx, by] = iso.L(TB[0], TB[1] - 1.2, 2.2);
        U.pinAt(g, bx, by, { a: seg(t, tBoard + .3, tBoard + .9), fade: 1 - seg(t, TS[0] - .5, TS[0]), up: 120, dir: 1, len: 30, lines: ['THE BOARD’S', 'INVESTIGATION'], ts: 24 });
        FILES.forEach((f, n) => {
          const [ax, ay] = iso.L(f.p[0] + (f.dir > 0 ? 1.6 : -1.6) * (n % 2 ? 1 : 0), f.p[1] + (n === 2 ? 1.6 : 0), .4);
          U.pinAt(g, ax, ay, { a: seg(t, TS[n] + .15, TS[n] + .9), up: f.up, dir: f.dir, len: 28, lines: f.lines, ts: 22, dot: 'cost' });
        });
        // removed 9 Dec: narration says "no finding" only later (s043); keep the screen in step with the voice
        // U.chipTag(g, 'NO FINDING YET', 90, 870, { p: seg(t, TS[3] + 1, TS[3] + 1.4), align: 'left', fill: '#f8f1de', size: 22, rot: -2 });
      },
    };
  },

  // ======================================================== ch09: key-person risk, one figure holds up the company
  ch09_s006(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, back, ev } = K, k = kit(K), H = nk(K);
    if (!has(s, /one person/i) || !/health/i.test(s.text)) return null;
    const t0 = K.t0s(i);
    const tOne = H.w(i, 'person,', .22), tEv = H.w(i, 'everything', .3), tStock = H.w(i, 'stock:', .53);
    const TW = H.mono([H.w(i, 'health,', .63), H.w(i, 'judgment,', .69), H.w(i, 'private', .77), H.w(i, 'politics.', .88)], .35);
    const NAMES = ['HEALTH', 'JUDGMENT', 'PRIVATE LIFE', 'POLITICS'];
    const FX = 8.5, FY = 10.5, TWR = [11.5, 2.4], MON = [16, 4.4], PL = [[2.2, 11.8], [7.4, 14.6], [12.2, 14.4], [16, 9.6]];
    const towerOk = K.canUse('tower'), monOk = K.canUse('monitor');
    if (towerOk) K.use('tower'); if (monOk) K.use('monitor');
    const ICON = ['plus', K.canUse('signpost') ? 'signpost' : 'block', K.canUse('house') ? 'house' : 'block', K.canUse('bank') ? 'bank' : 'block'];
    ICON.forEach(n => { if (n !== 'plus' && n !== 'block') K.use(n); });
    ev(t0 + .3, 'thud', { gain: .6 }); ev(tOne - .2, 'servo', { gain: .7, up: 1 }); ev(tEv, 'pen', { d: .5 }); ev(tStock, 'pop', { gain: .6 });
    TW.forEach((ta, n) => { ev(ta, 'tile', { gain: .7 }); ev(ta + .1, 'note', { m: [72, 74, 76, 79][n] }); });
    const wob = t => TW.reduce((a, ta) => a + (t > ta ? Math.sin((t - ta) * 18) * Math.exp(-(t - ta) * 5) * .25 : 0), 0);
    const icon = (I, kind) => {
      if (kind === 'plus') { I.box(-.3, -.3, 0, .6, .6, 1.8, tri(K.pale('stone', .3), .2, .26)); I.box(-.9, -.3, .6, 1.8, .6, .6, tri(K.pale('stone', .3), .2, .26)); return; }
      if (kind === 'block') { I.box(-.7, -.7, 0, 1.4, 1.4, 1.2, tri(K.pale('stone', .3), .2, .26)); return; }
      I.push(0, 0, 0, 0, kind === 'bank' ? .55 : .75); P[kind](I, {}); I.pop();
    };
    return {
      board: { w: 18, d: 16, hue: 'hero', name: 'BUILT AROUND ONE PERSON' },
      frame: { x: 9, y: 8.5, z: 2.2, k: 31, sx: -170, sy: 10 },
      motion: 'hold', drift: 0,
      world(iso, t) {
        // the person: a faceless figure on a plinth at the front
        P.put(iso, t, t0 + .3, FX, FY, 0, I => I.box(-1.3, -1.3, 0, 2.6, 2.6, .5, tri(K.pale('stone', .1), .2, .26)));
        if (t > t0 + .5) P.figure(iso, FX, FY, .5, { body: K.dark('stone', .25), t, face: -1, arm: .3, h: 3.0 });
        // the company: drops in on "person", tied to him; it shakes at each exposure
        const r = P.rising(t, tOne - .2, .6);
        if (r) {
          iso.push(TWR[0], TWR[1], wob(t) > 0 ? wob(t) : 0, 0, 1, r.sz);
          iso.box(-2.4, -2.4, 0, 4.8, 4.8, .4, tri(K.pale('stone', .2), .2, .26));
          iso.push(0, 0, .4); if (towerOk) P.tower(iso, { w: 3.4, d: 3.4, h: 5.2, c: 'hero', seed: 2 }); else iso.box(-1.7, -1.7, 0, 3.4, 3.4, 5.2, tri(HUE.hero)); iso.pop();
          iso.pop();
        }
        const ta = seg(t, tEv - .4, tEv + .2);
        if (ta > 0) P.route(iso, [[FX + .8, FY - 1.4, .05], [TWR[0] - .8, TWR[1] + 2.5, .05]], ta, { layer: iso.L0 + 6, lw: 3 });
        // the stock screen, tied to the company
        P.put(iso, t, tStock - .1, MON[0], MON[1], 0, I => { I.box(-1.3, -1.3, 0, 2.6, 2.6, .35, tri(K.pale('stone', .2), .2, .26)); I.push(0, 0, .35); if (monOk) P.monitor(I, {}); else I.box(-1, -.2, 0, 2, .4, 1.6, tri(HUE.model)); I.pop(); });
        const sa = seg(t, tStock - .5, tStock);
        if (sa > 0) P.route(iso, [[TWR[0] + 2.5, TWR[1] + 1.2, .05], [MON[0] - 1.4, MON[1] - .4, .05]], sa, { layer: iso.L0 + 6, lw: 3 });
        // four exposures, each tied to the person
        PL.forEach((p, n) => {
          const tn = TW[n], la = seg(t, tn - .45, tn - .05);
          if (la > 0) { const dx = p[0] - FX, dy = p[1] - FY, L = Math.hypot(dx, dy); P.route(iso, [[FX + dx / L * 1.5, FY + dy / L * 1.5, .05], [p[0] - dx / L * 1.6, p[1] - dy / L * 1.6, .05]], la, { layer: iso.L0 + 6 }); }
          P.put(iso, t, tn, p[0], p[1], 0, I => { I.box(-1.5, -1.5, 0, 3, 3, .4, tri(K.pale('stone', .25), .2, .26)); I.push(0, 0, .4); icon(I, ICON[n]); I.pop(); });
        });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: 'Key-person risk', sub: 'Everything that happens to him happens to the stock', maxW: 520 });
        const [hx, hy] = iso.L(FX, FY, 3.6);
        U.pinAt(g, hx, hy, { a: seg(t, tOne, tOne + .6), up: 40, dir: 1, len: 30, lines: ['ONE PERSON'], ts: 26, dot: 'stone' });
        const [cx, cy] = iso.L(TWR[0] + 1.7, TWR[1] - 1.7, 5.6);
        U.pinAt(g, cx, cy, { a: seg(t, tOne + .4, tOne + 1), up: 40, dir: 1, len: 30, lines: ['THE COMPANY'], ts: 26, dot: 'hero' });
        const [mx, my] = iso.L(MON[0] + 1, MON[1] - .2, 2.3);
        U.pinAt(g, mx, my, { a: seg(t, tStock + .1, tStock + .7), up: 50, dir: 1, len: 30, lines: ['THE STOCK'], ts: 26 });
        PL.forEach((p, n) => {
          const [ax, ay] = iso.L(p[0] + [0, 0, 0, 1.5][n], p[1] + [1.5, 1.5, 1.5, 0][n], .4);
          U.pinAt(g, ax, ay, { a: seg(t, TW[n] + .05, TW[n] + .6), up: [50, -40, -40, -40][n], dir: n < 3 ? -1 : 1, len: 26, lines: [NAMES[n]], ts: 26, dot: 'stone' });
        });
      },
    };
  },

  // ======================================================== ch09: watch three things
  ch09_s013(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, back, ev } = K, k = kit(K), H = nk(K), S = K.S;
    const s14 = S[i + 1], s15 = S[i + 2];
    if (!has(s, /three things/i) || !has(s14, /china/i) || !has(s15, /funded/i)) return null;
    const t0 = K.t0s(i), j2 = i + 1, j3 = i + 2;
    const tThree = H.w(i, 'three', .14), tF = H.w(i, 'first,', .26), tInv = H.w(i, 'investigation,', .36), tRep = H.w(i, 'quarterly', .77);
    const tS = H.w(j2, 'second,', .02), tCh = H.w(j2, 'china.', .72), tT = H.w(j3, 'third,', .02), tFu = H.w(j3, 'funded', .5);
    const repLine = /quarterly report/i.test(s.text);
    const POST = [[3.5, 9], [11, 9], [18.5, 9]];
    const booksOk = K.canUse('books'), crateOk = K.canUse('crate'), truckOk = K.canUse('truck'), coinsOk = K.canUse('coinStack'), hallOk = K.canUse('dataHall');
    for (const [ok, n] of [[booksOk, 'books'], [crateOk, 'crate'], [truckOk, 'truck'], [coinsOk, 'coinStack'], [hallOk, 'dataHall']]) if (ok) K.use(n);
    ev(t0 + .2, 'paper', { gain: .6 }); ev(tThree, 'pen', { d: .8 });
    [tF, tS, tT].forEach(ta => { ev(ta - .1, 'servo', { gain: .6, up: 1 }); ev(ta + .3, 'block', { gain: .7 }); });
    ev(tInv, 'paper', { gain: .6 }); ev(tRep, 'stamp', { gain: .5 }); ev(tCh, 'thud', { gain: .6 }); ev(tFu, 'coin', { gain: .7 });
    const fr = n => ({ x: POST[n][0], y: POST[n][1], z: 1.8, k: 40, sx: -60, sy: 60 });
    const tEnd = K.t1s(j3);
    return {
      span: 3,
      board: { w: 22, d: 14, hue: 'stone', name: 'WATCH THREE THINGS' },
      frame: { x: 11, y: 8, z: 1.5, k: 30, sx: 0, sy: 60 },
      motion: 'hold',
      shots: [[tF - .6, { x: 11, y: 8, z: 1.5, k: 30, sx: 0, sy: 60 }], [tF + .3, fr(0)], [tS - .4, fr(0)], [tS + .5, fr(1)], [tT - .3, fr(1)], [tT + .4, fr(2)], [tEnd, { ...fr(2), k: 41 }]],
      world(iso, t) {
        // the route that links the posts draws first ("three things"), then empty pads
        const ra = seg(t, tThree - .2, tThree + .8);
        if (ra > 0) P.route(iso, [[POST[0][0], POST[0][1] + 2.8, .05], [POST[2][0], POST[2][1] + 2.8, .05]], ra, { layer: iso.L0 + 6 });
        POST.forEach((p, n) => {
          const ta = [tF, tS, tT][n], pa = seg(t, tThree + n * .15, tThree + .4 + n * .15);
          if (pa > 0 && t < ta) iso.line3([[p[0] - 2.4, p[1] - 2.4, 0], [p[0] + 2.4, p[1] - 2.4, 0], [p[0] + 2.4, p[1] + 2.4, 0], [p[0] - 2.4, p[1] + 2.4, 0], [p[0] - 2.4, p[1] - 2.4, 0]], INK, 1.5, { dash: [5, 4], a: .7 * pa });
          const r = P.rising(t, ta - .15, .5); if (!r) return;
          iso.box(p[0] - 2.4, p[1] - 2.4, 0, 4.8, 4.8, .6 * r.sz, tri(K.pale('stone', .15), .2, .26));
          iso.text3(String(n + 1), p[0] - 1.4, p[1] + 2.45, .62, { plane: 'xz', size: 1.6 * r.sz, weight: 800, face: INK, tri: tri('#7B808C'), align: 'center', extrude: .2 });
        });
        // 1: investigations: a file stack, then the delayed report (book) with a check stamp slot
        P.put(iso, t, tInv, POST[0][0] - .8, POST[0][1] - .4, .6, I => { if (booksOk) P.books(I, { n: 4 }); else H.folder(I); });
        if (t > tInv) iso.text3('?', POST[0][0] + 1.4, POST[0][1] - 1.2, .62, { plane: 'xz', size: 1.4 * Math.min(1, back(seg(t, tInv, tInv + .4), 2)), weight: 800, face: INK, tri: tri('#7B808C'), align: 'center', extrude: .15 });
        if (repLine) P.put(iso, t, tRep, POST[0][0] + 1.2, POST[0][1] + .9, .6, I => H.folder(I, { c: K.pale('compute', .5) }));
        // 2: China exposure: crates and a truck heading out
        if (t > tS) {
          P.put(iso, t, tS + .3, POST[1][0] - 1.2, POST[1][1] - 1.0, .6, I => { if (crateOk) { P.crate(I, {}); I.push(1.3, 0, 0); P.crate(I, {}); I.pop(); I.push(.6, 0, 1.2); P.crate(I, {}); I.pop(); } else I.box(-.6, -.6, 0, 1.2, 1.2, 1.2, tri(K.pale('stone', .3))); });
          if (truckOk) P.put(iso, t, tCh - .2, POST[1][0] + .4, POST[1][1] + 1.4, .6, I => { I.push(0, 0, 0, 0, .7); P.truck(I, {}); I.pop(); });
        }
        // 3: customer financing: NVIDIA coin stack -> customer hall, a coin loops back
        if (t > tT) {
          P.put(iso, t, tT + .3, POST[2][0] - 1.4, POST[2][1] + .8, .6, I => { if (coinsOk) P.coinStack(I, { n: 5, c: HUE.kept }); else P.coin(I, 0, 0, 0, { c: HUE.kept }); });
          P.put(iso, t, tT + .5, POST[2][0] + .8, POST[2][1] - .9, .6, I => { I.push(0, 0, 0, 0, .5); if (hallOk) P.dataHall(I, {}); else P.tower(I, { c: 'stone' }); I.pop(); });
          const la = seg(t, tFu - .4, tFu + .2);
          const loop = [[POST[2][0] - 1.4, POST[2][1] + .8, .7], [POST[2][0] - .4, POST[2][1] - .8, .7], [POST[2][0] + .3, POST[2][1] - .9, .7]];
          if (la > 0) P.route(iso, loop, la, { layer: iso.L0 + 6, off: -t * 25 });
          if (t > tFu) { const u = ((t - tFu) * .7) % 1; const p = P.polyAt(loop, u).p; P.coin(iso, p[0], p[1], p[2] + .1, { s: .75, c: HUE.kept }); }
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .2, { title: 'Watch three things', maxW: 480 });
        const L = [
          { ta: tF + .3, tb: tS - .2, lines: ['INVESTIGATIONS:', 'WHAT THEY ACTUALLY FIND'], note: repLine && t > tRep ? 'quarterly report: filed + signed off?' : null },
          { ta: tCh, tb: tT - .1, lines: ['CHINA:', 'HOW MUCH STILL DEPENDS ON IT'] },
          { ta: tFu, tb: 1e9, lines: ['CUSTOMER FINANCING:', 'SPENDING FUNDED BY NVIDIA'] },
        ];
        POST.forEach((p, n) => {
          const [ax, ay] = iso.L(p[0] + 2.4, p[1] - 2.4, .6);
          U.pinAt(g, ax, ay, { a: seg(t, L[n].ta, L[n].ta + .6), fade: 1 - seg(t, L[n].tb, L[n].tb + .35), up: 100, dir: 1, len: 30, lines: L[n].lines, ts: 22, note: L[n].note, noteSize: 22, dot: 'stone' });
        });
      },
    };
  },

  // ======================================================== ch09: market value, peak -> two months later
  ch09_s017(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K), H = nk(K), ch = s.chart;
    if (!ch || ch.kind !== 'bar' || ch.y.length !== 2 || ch.unit !== '$T' || !(ch.y[0] > ch.y[1] && ch.y[1] > 0 && ch.y[0] < 20)) return null;
    const UNIT = .1, n0 = Math.round(ch.y[0] / UNIT), n1 = Math.round(ch.y[1] / UNIT), COLS = 4, ROWS = 4;
    const t0 = K.t0s(i), tA = H.w(i, 'five', .34), tB = Math.max(tA + 1, H.w(i, 'three', .7));
    const arr0 = kk => tA - .5 + 1.0 * Math.pow(kk / Math.max(1, n0 - 1), .6), arr1 = kk => tB - .5 + .9 * Math.pow(kk / Math.max(1, n1 - 1), .6);
    const X0 = 3, X1 = 11, Y = 4, h0 = H.layerTop(n0, COLS, ROWS), h1 = H.layerTop(n1, COLS, ROWS);
    ev(t0 + .15, 'paper', { gain: .6 }); ev(tA - .5, 'rattle', { gain: .6 }); ev(tB - .5, 'rattle', { gain: .6 }); ev(tB + .5, 'pen', { d: .5 });
    return {
      board: { w: 18, d: 12, hue: 'hero', name: 'NVIDIA MARKET VALUE' },
      frame: { x: 9, y: 6, z: 3.5, k: 36, sx: -180, sy: 60 },
      motion: 'zoom_in', drift: .4,
      world(iso, t) {
        H.cubes(iso, t, { n: n0, cols: COLS, rows: ROWS, x: X0, y: Y, arr: arr0, col: () => K.pale('stone', .05) });
        H.cubes(iso, t, { n: n1, cols: COLS, rows: ROWS, x: X1, y: Y, arr: arr1, col: () => HUE.hero });
        // the missing part: a dashed ghost up to the peak height
        const ga = seg(t, tB + .2, tB + .8);
        if (ga > 0) {
          const z0 = h1, z1 = h1 + (h0 - h1) * eo(ga), x0 = X1, x1 = X1 + COLS - .16, y0 = Y, y1 = Y + ROWS - .16, o = { dash: [6, 4], layer: iso.L0 + 6 };
          for (const [x, y] of [[x0, y1], [x1, y1], [x1, y0]]) iso.line3([[x, y, z0], [x, y, z1]], INK, 2, o);
          if (ga >= 1) iso.line3([[x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], [x0, y1, z1]], INK, 2, o);
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: ch.title, source: s.source, maxW: 480 });
        U.card(g, 80, 330, 330, 70, seg(t, tA - .4, tA));
        U.keyRow(g, 106, 366, HUE.stone, '1 cube = $' + UNIT + 'T', seg(t, tA - .3, tA + .1));
        const [ax, ay] = iso.L(X0, Y + ROWS, h0);
        U.pinAt(g, ax, ay, { a: seg(t, tA + .5, tA + 1.1), up: 40, dir: -1, len: 30, lines: [String(ch.x[0]).toUpperCase()], ts: 22, num: K.fmt(ch.y[0], ch.unit), ns: 54, dot: 'stone' });
        const [bx, by] = iso.L(X1 + COLS, Y, h1);
        U.pinAt(g, bx, by, { a: seg(t, tB + .4, tB + 1), up: 40, dir: 1, len: 30, lines: [String(ch.x[1]).toUpperCase()], ts: 22, num: K.fmt(ch.y[1], ch.unit), ns: 60, dot: 'hero' });
      },
    };
  },
};

const PADS = {};
for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => { const r = f(K, i, s); return r ? dressUp(r, PADS[id]) : null; }; }
export default DESIGNS;

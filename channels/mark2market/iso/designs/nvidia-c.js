// Hand designs for nvidia-doc ch06-ch07 (Isometric Dossier look). index.js gates this file to nvidia-doc.
//   ch06_s009 (+s010)        scale reveal: the full fiscal year as one column, this one quarter rises past its halfway line,
//                            then the next-quarter guidance stands as a dashed ghost
//   ch06_s018                56¢: each $1 of revenue as 100 cent tiles, the kept share turns green, the rest lifts away
//   ch06_s034 (+s035, s036)  financing loop world (the critics' "circular" label is left to the narration in s038): NVIDIA invests, the customer buys NVIDIA chips, the same coins loop;
//                            up to $100B (announced), then a lender and the $250B guarantee (reported, talks only)
//   ch07_s002 (+s003, s004)  third-country route map: US -> Southeast Asia -> China; prosecutors' charge, ~$2.5B of servers
//                            allegedly routed through a front company (attributed to the indictment)
//   ch07_s040 (+s041)        "nearly a trillion each way": the earlier loss as a hatched pit below zero, the one-session
//                            gain as a column above it, on one scale
// ch07 is re-voiced on 10 Dec (market-close update): every ch07 number is read from the scene JSON (s.stat / s.chart),
// every build time is wtry(word) ?? beats() fallback, and each design checks the scene shape and returns null (generic
// renderer) when the ids no longer point at the expected scenes.
import { kit, tilePlate, dressUp } from './numbers.js';

const num = v => parseFloat(String(v).replace(/[^\d.]/g, ''));
const accelT = (n, a, b, p = .55) => k => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p);
const up = s => String(s || '').toUpperCase();

// red hatched box below/above the board plane (loss ink, always hatched); one depth-sorted item
function lossBox(K, iso, x, y, z, w, d, h, layer) {
  const W = iso.w(x + w / 2, y + d / 2, z + h / 2);
  iso.add(W[0] + W[1] + W[2] + .3, () => {
    const g = iso.g, L = p => iso.L(p[0], p[1], p[2]), X = x + w, Y = y + d, Z = z + h;
    K.hatch(g, [[x, Y, z], [X, Y, z], [X, Y, Z], [x, Y, Z]].map(L), { fill: '#f6d9cf', color: 'rgba(213,52,42,.9)', sp: 6, lw: 1.5, edge: 1.5 });
    K.hatch(g, [[X, y, z], [X, Y, z], [X, Y, Z], [X, y, Z]].map(L), { fill: '#efc9bd', color: 'rgba(170,40,32,.9)', sp: 6, lw: 1.5, edge: 1.5 });
    K.hatch(g, [[x, y, Z], [X, y, Z], [X, Y, Z], [x, Y, Z]].map(L), { fill: '#fbe6de', color: 'rgba(213,52,42,.7)', sp: 6, lw: 1.2, edge: 1.5 });
  }, layer ?? 1);
}
const dashRect = (iso, INK, x, y, z, w, d, a = 1) => iso.line3([[x, y, z], [x + w, y, z], [x + w, y + d, z], [x, y + d, z], [x, y, z]], INK, 2, { dash: [6, 4], a });

const DESIGNS = {
  // ======================================================== ch06: $115.8B quarter vs $215.9B fiscal year, $130B guide
  ch06_s009(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K), s2 = K.S[i + 1], ch = s2 && s2.chart;
    if (s.type !== 'stat' || !ch || ch.kind !== 'bar' || ch.y.length < 2 || !/^\$B$/.test(ch.unit || '')) return null;
    const year = num(s.stat.value);
    let qi = ch.x.findIndex(x => /Q3 FY27/i.test(x)); if (qi < 0) qi = ch.y.length - 2;
    const gi = ch.y.length - 1, q = ch.y[qi], gd = ch.y[gi];
    if (!(year > 0 && q > year / 2 && q < year && gd > 0 && gd < year)) return null;
    const t0 = K.t0s(i), t1 = K.t0s(i + 1), fb = K.beats(i, 3), fb2 = K.beats(i + 1, 4);
    const tY = k.at(i, 'revenue', fb[1]), tYN = k.at(i, 'two', fb[2]);
    const tQ = k.at(i + 1, 'quarter', fb2[1]), tH = k.at(i + 1, 'half', fb2[2]), tG = k.at(i + 1, 'thirty', null) ?? k.at(i + 1, 'expect', fb2[3]);
    const SC = 12 / year, hY = year * SC, hQ = q * SC, hG = gd * SC;
    const XY = 1, XQ = 6.5, XG = 12.5, Y0 = 3, CW = 3;
    ev(t0 + .2, 'pen', { d: .6 }); ev(tY - .2, 'servo', { gain: .8, up: 1 }); ev(tYN, 'note', { m: 67 });
    ev(tQ - .2, 'servo', { gain: .7, up: 1 }); ev(tH, 'pen', { d: .6 }); ev(tH + .4, 'note', { m: 76 }); ev(tG - .2, 'pen', { d: .5 }); ev(tG + .4, 'tick', { gain: .6 });
    return {
      span: 2,
      board: { w: 17, d: 9, hue: 'kept', name: 'NVIDIA REVENUE' },
      frame: { x: 3, y: 4.5, z: 5.5, k: 30, sx: -140, sy: 30 },
      motion: 'hold',
      shots: [[tY + .8, { x: 3, y: 4.5, z: 6, k: 29, sx: -140, sy: 30 }], [tQ + .9, { x: 8, y: 4.5, z: 5.5, k: 28, sx: -230, sy: 40 }], [K.t1s(i + 1), { x: 8.5, y: 4.5, z: 5.5, k: 27, sx: -230, sy: 40 }]],
      world(iso, t) {
        // fiscal year: outline first, then the column rises
        const la = seg(t, t0 + .2, t0 + .9);
        if (la > 0 && t < tY) dashRect(iso, INK, XY, Y0, 0, CW, CW, la);
        const ry = P.rising(t, tY - .2, .9);
        if (ry) iso.box(XY, Y0, 0, CW, CW, hY * ry.sz, tri(K.pale('kept', .45), .22, .26));
        // this one quarter
        const rq = P.rising(t, tQ - .2, .7);
        if (rq) iso.box(XQ, Y0, 0, CW, CW, hQ * rq.sz, tri(HUE.kept, .22, .26));
        // halfway line of the year, carried across to the quarter
        // guidance: a dashed ghost, then a pale fill
        const ga = seg(t, tG - .3, tG + .3);
        if (ga > 0) {
          const h = hG * eo(ga), o = { dash: [6, 4], layer: iso.L0 + 7 };
          for (const [x, y] of [[XG, Y0 + CW], [XG + CW, Y0 + CW], [XG + CW, Y0]]) iso.line3([[x, y, 0], [x, y, h]], INK, 2, o);
          iso.line3([[XG, Y0 + CW, h], [XG + CW, Y0 + CW, h], [XG + CW, Y0, h], [XG, Y0, h], [XG, Y0 + CW, h]], INK, 2, o);
          const fa = seg(t, tG + .3, tG + .9);
          if (fa > 0) iso.box(XG + .15, Y0 + .15, 0, CW - .3, CW - .3, hG * fa, tri(K.pale('kept', .6), .2, .22));
        }
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'One quarter vs one year', sub: 'NVIDIA revenue, same scale', maxW: 520 });
        const [ax, ay] = iso.L(XY, Y0 + CW, hY);
        U.pinAt(g, ax, ay, { a: seg(t, tYN, tYN + .6), up: 40, dir: -1, len: 36, lines: ['FISCAL YEAR', 'ENDED JAN 2026'], ts: 22, num: s.stat.value, ns: 52 });
        if (t > tYN) U.srcChip(g, 80, 840, s.source, seg(t, tYN + .4, tYN + .9));
        const [bx, by] = iso.L(XQ + CW, Y0, hQ);
        U.pinAt(g, bx, by, { a: seg(t, tQ + .3, tQ + .9), up: 230, dir: 1, len: 36, lines: [up(ch.x[qi]) + ' · ONE QUARTER'], ts: 22, num: K.fmt(q, ch.unit), ns: 56, dot: 'kept' });
        const [hx, hy] = iso.L(XY - 1.6, Y0 + CW, hY / 2), [ex, ey] = iso.L(XQ + CW + .9, Y0 + CW, hY / 2), ha = eo(seg(t, tH - .3, tH + .4));
        if (ha > 0) { g.save(); g.strokeStyle = K.HUE.loss; g.lineWidth = 3; g.setLineDash([10, 6]); g.beginPath(); g.moveTo(hx, hy); g.lineTo(hx + (ex - hx) * ha, hy + (ey - hy) * ha); g.stroke(); g.restore(); }
        if (t > tH) { U.handText(g, 'half the year', hx - 12, hy + 6, { size: 36, align: 'right', progress: seg(t, tH + .1, tH + .8), color: K.HUE.loss, id: 'nv-half' });
          U.handText(g, 'this quarter: more', hx - 12, hy + 46, { size: 36, align: 'right', progress: seg(t, tH + .5, tH + 1.3), color: K.HUE.loss, id: 'nv-half2' }); }
        const [cx, cy] = iso.L(XG + CW, Y0, hG);
        U.pinAt(g, cx, cy, { a: seg(t, tG + .2, tG + .8), up: 70, dir: 1, len: 30, lines: ['NEXT QUARTER', 'GUIDANCE'], ts: 22, num: K.fmt(gd, ch.unit), ns: 48 });
        if (t > tQ) U.srcChip(g, 1840, 860, s2.source, seg(t, tQ + .5, tQ + 1), { align: 'right' });
        if (t > tG + .4) U.stamp(g, 1500, 820, 'PROJECTED', seg(t, tG + .6, tG + 1));
      },
    };
  },

  // ======================================================== ch06: 56¢ of profit from every dollar
  ch06_s018(K, i, s) {
    const { U, HUE, mix, hex, seg, ev } = K, k = kit(K);
    const m = String(s.stat && s.stat.value || '').match(/^(\d{1,2})\s*¢$/); if (s.type !== 'stat' || !m) return null;
    const p = +m[1], t0 = K.t0s(i), fb = K.beats(i, 4);
    const tA = t0 + .3, tN = k.at(i, 'fifty-six', fb[2]), tD = k.at(i, 'dollar', fb[3]);
    const arr = accelT(100, tA, tA + 1.5), keep = j => tN - .45 + (j / p) * .6;
    const lift = (j, t) => (j < p ? 0 : Math.max(0, 34 * (t - tD - .1 - (99 - j) * .0025)));
    ev(tA, 'rattle', { gain: .55 }); ev(t0 + .15, 'paper', { gain: .5 }); ev(tN, 'note', { m: 72 }); ev(tN + .3, 'coin', { gain: .8 }); ev(tD + .1, 'servo', { gain: .6, up: 1 });
    return {
      board: { w: 18, d: 18, hue: 'kept', name: 'EACH $1 NVIDIA SOLD' },
      frame: { x: 9, y: 9, z: 0, k: 28, sx: -150, sy: 40 },
      motion: 'zoom_in', drift: .5,
      world(iso, t) {
        tilePlate(K, iso, t, { x: 1.3, y: 1.3, arr, lift: j => lift(j, t), col: j => hex(mix(HUE.cost, HUE.kept, j < p ? seg(t, keep(j), keep(j) + .12) : 0)) });
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Profit per dollar', sub: 'Net income ÷ revenue, quarter ended Oct 2026', maxW: 540 });
        U.card(g, 80, 330, 470, 132, seg(t, tA + .4, tA + .9));
        U.keyRow(g, 108, 372, HUE.cost, '1 tile = 1¢ of revenue', seg(t, tA + .5, tA + 1));
        U.keyRow(g, 108, 420, HUE.kept, '1 tile = 1¢ kept as profit', seg(t, tN - .4, tN + .1));
        const [ax, ay] = iso.L(1.3 + 13.8, 1.3 + 13.8 * p / 100 / 2, .5);
        U.pinAt(g, ax, ay, { a: seg(t, tN + .1, tN + .7), up: 230, dir: 1, len: 40, lines: ['PROFIT KEPT'], ts: 22, num: s.stat.value, ns: 84, dot: 'kept', note: t > tD ? 'of every dollar sold' : null, noteSize: 26 });
        if (t > tN) U.srcChip(g, 80, 840, s.source, seg(t, tN + .4, tN + .9));
      },
    };
  },

  // ======================================================== ch06: circular financing: invest -> buy chips, $100B, $250B (reported)
  ch06_s034(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, back, ev } = K, k = kit(K), s5 = K.S[i + 1], s6 = K.S[i + 2];
    if (!s5 || !s6 || s5.type !== 'stat' || s6.type !== 'stat' || !/openai/i.test(s5.text + s6.text)) return null;
    const t0 = K.t0s(i), fa = K.beats(i, 3), fb = K.beats(i + 1, 3), fc = K.beats(i + 2, 4);
    const tR = k.at(i, 'financing,', null) ?? k.at(i, 'financing', fa[1]), tN = k.at(i, 'nvidia', fa[2]);
    const tI = k.at(i + 1, 'invest', fb[1]), tV = k.at(i + 1, 'hundred', fb[2]), tO = k.at(i + 1, 'openai.', null) ?? k.at(i + 1, 'openai', fb[2] + .8);
    const tB = k.at(i + 2, 'guaranteeing', fc[1]), tW = k.at(i + 2, 'two', fc[2]), tP = k.at(i + 2, 'data-center', fc[3]);
    const A = [4.5, 5.5], C = [15.5, 5.5], LB = [2.5, 14], MX = 10;   // NVIDIA, customer, lender
    const TOP = [[A[0] + 2.4, A[1] - 1.9, .1], [MX, 1.4, .1], [C[0] - 3, C[1] - 1.9, .1]];
    const BOT = [[C[0] - 3, C[1] + 2.1, .1], [MX, 9.8, .1], [A[0] + 2.4, A[1] + 2.1, .1]];
    const LOOP = [...TOP, ...BOT, TOP[0]];
    const useBank = K.canUse('bank'); if (useBank) K.use('bank'); K.use('rack');
    ev(t0 + .25, 'block', { gain: .7 }); ev(t0 + .5, 'block', { gain: .6 }); ev(tR - .1, 'pen', { d: .9 });
    for (let j = 0; j < 4; j++) ev(tN + j * .45, 'coin', { gain: .55 });
    ev(tV, 'note', { m: 76 }); ev(tV + .2, 'clink', { gain: .7 }); ev(tO, 'paper', { gain: .5 });
    ev(tB - .2, 'thud', { gain: .8 }); ev(tW - .2, 'pen', { d: .6 }); ev(tW + .6, 'stamp', { gain: .7 });
    const per = 4.5, NC = 6;                                          // loop period (s) and coins on the loop
    return {
      span: 3,
      board: { w: 20, d: 16, hue: 'compute', name: 'NVIDIA AND ITS BUYERS' },
      frame: { x: 10, y: 5.5, z: 1, k: 40, sx: -80, sy: 60 },
      motion: 'hold', drift: .4,
      shots: [[tB - .5, { x: 10, y: 5.5, z: 1, k: 39, sx: -80, sy: 60 }], [tB + .6, { x: 10, y: 8, z: 1, k: 33, sx: -80, sy: 30 }], [K.t1s(i + 2), { x: 10, y: 8, z: 1, k: 32, sx: -80, sy: 30 }]],
      world(iso, t) {
        // NVIDIA: a plinth with a generic chip; customer: a data hall
        P.put(iso, t, t0 + .25, A[0], A[1], 0, I => { I.box(-2.2, -2.2, 0, 4.4, 4.4, .7, tri(HUE.hero)); I.push(0, 0, .7); P.chip(I, { s: 2.6, c: HUE.compute }); I.pop(); });
        P.put(iso, t, t0 + .5, C[0], C[1], 0, I => {           // the customer's data centre: a pad of racks
          I.box(-2.6, -2, 0, 5.2, 4, .3, tri(K.pale('compute', .7)));
          for (let r = 0; r < 2; r++) for (let q = 0; q < 3; q++) { I.push(-1.6 + q * 1.6, -.9 + r * 1.8, .3, 0, .85); P.rack(I, { h: 2.6, t, seed: r * 3 + q }); I.pop(); }
        });
        // the loop: line leads
        const ra = seg(t, tR - .2, tR + .9);
        if (ra > 0) { P.route(iso, TOP, Math.min(1, ra * 2), { off: -t * 25, layer: iso.L0 + 6 }); if (ra > .5) P.route(iso, BOT, (ra - .5) * 2, { off: -t * 25, layer: iso.L0 + 6 }); }
        // coins circulate: out along the top (invest), back along the bottom (chip purchases)
        if (t > tN) for (let j = 0; j < NC; j++) {
          const f = ((t - tN) / per + j / NC) % 1, { p } = P.polyAt(LOOP, f), sc = back(seg(t, tN + j * .12, tN + j * .12 + .4), 2);
          P.coin(iso, p[0], p[1], .15 + Math.abs(Math.sin(f * Math.PI * 6)) * .3, { s: .8 * sc, c: HUE.kept });
        }
        // chips arrive at the customer as it buys
        if (t > tN + 1.6) for (let j = 0; j < 3; j++) P.put(iso, t, tN + 1.6 + j * .5, C[0] - 1.4 + j * 1.4, C[1] + 2.9, 0, I => P.chip(I, { s: .9, c: HUE.compute }));
        // lender + the reported guarantee (dashed: talks, not a deal)
        if (useBank) P.put(iso, t, tB - .2, LB[0], LB[1], 0, I => { I.push(0, 0, 0, 0, .8); P.bank(I, {}); I.pop(); });
        else P.put(iso, t, tB - .2, LB[0], LB[1], 0, I => P.tower(I, { c: 'stone', h: 4 }));
        const ga = seg(t, tW - .3, tW + .6);
        if (ga > 0) {
          P.route(iso, [[A[0] - 1.5, A[1] + 2.6, .1], [A[0] - 1.5, LB[1] - 1.8, .1]], ga, { dash: [3, 6], layer: iso.L0 + 6 });
          P.route(iso, [[LB[0] + 2.4, LB[1], .1], [C[0] + 1, LB[1], .1], [C[0] + 1, C[1] + 2.4, .1]], ga, { dash: [3, 6], layer: iso.L0 + 6 });
        }
      },
      overlay(g, iso, t) {
        g.save(); g.globalAlpha *= 1 - seg(t, tB - .3, tB + .2);    // the header steps aside for the guarantee pin
        k.hdr(g, t, t0 + .15, { title: 'Who funds the buyers?', sub: 'NVIDIA invests → customer buys NVIDIA chips', maxW: 560 });
        g.restore();
        const fo = 1 - seg(t, tB - .4, tB);
        const [ax, ay] = iso.L(A[0] - 2.2, A[1] - 2.2, .7), [cx, cy] = iso.L(C[0] + 2.7, C[1] - 1.8, 1.8);
        U.pinAt(g, ax, ay, { a: seg(t, t0 + .45, t0 + 1), up: 60, dir: -1, len: 30, lines: ['NVIDIA'], ts: 26 });
        U.pinAt(g, cx, cy, { a: seg(t, t0 + .7, t0 + 1.2), up: 60, dir: 1, len: 30, lines: [t > tO ? 'OPENAI' : 'AI CUSTOMER'], ts: 26 });
        const [mx, my] = iso.L(MX, 1.4, .2), [bx, by] = iso.L(MX, 9.8, .2);
        if (t < tI) U.wipeText(g, 'INVESTS', mx, my - 26, seg(t, tN, tN + .5), { size: 24, weight: 600, track: 3, align: 'center', id: 'nv-inv' });
        U.wipeText(g, 'BUYS NVIDIA CHIPS', bx, by + 52, seg(t, tN + .8, tN + 1.3), { size: 24, weight: 600, track: 3, align: 'center', id: 'nv-buy' });
        g.save(); g.globalAlpha *= fo;
        U.pinAt(g, mx, my, { a: seg(t, tV, tV + .6), up: 120, dir: 1, len: 36, lines: ['PLANNED INVESTMENT', 'ANNOUNCED SEPT 2025'], ts: 22, num: s5.stat.value, ns: 60, dot: 'kept' });
        if (t > tV) U.srcChip(g, mx + 48, my - 120 + 78, s5.source, seg(t, tV + .4, tV + .9));
        g.restore();
        const [lx, ly] = iso.L(LB[0], LB[1], 3.4);
        U.pinAt(g, lx, ly, { a: seg(t, tW + .1, tW + .7), up: 110, dir: -1, len: 90, lines: ['FINANCING GUARANTEE', 'UNDER DISCUSSION (TALKS)'], ts: 22, num: s6.stat.value, ns: 60 });
        if (t > tW) {
          U.stamp(g, lx - 102, ly - 110 + 92, K.attrib(s6.stat.label + ' ' + s6.text) || 'REPORTED', seg(t, tW + .6, tW + 1), { align: 'right' });
          U.srcChip(g, lx - 102, ly - 110 + 126, s6.source, seg(t, tW + .7, tW + 1.2), { align: 'right' });
        }
        const [px, py] = iso.L(C[0] + 1, C[1] + 5, .2);
        if (t > tP) U.handText(g, 'for a data-center project', px + 20, py + 40, { size: 32, progress: seg(t, tP, tP + .9), id: 'nv-dcp' });
      },
    };
  },

  // ======================================================== ch07: third-country route, the March 2026 charges, ~$2.5B (alleged)
  ch07_s002(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, eio, ev } = K, k = kit(K), s3 = K.S[i + 1], s4 = K.S[i + 2];
    if (s.type !== 'map' || !/china/i.test(s.prompt || '')) return null;
    const full = !!(s3 && s4 && s4.type === 'stat' && /alleg/i.test((s4.stat.label || '') + s4.text) && /prosecut|charg|indict/i.test(s3.text));
    const t0 = K.t0s(i), fa = K.beats(i, 3);
    const tC = k.at(i, 'chips', fa[1]), tT = k.at(i, 'third', fa[2]);
    const fb = full ? K.beats(i + 1, 3) : null, fc = full ? K.beats(i + 2, 4) : null;
    const tPr = full ? k.at(i + 1, 'prosecutors', fb[1]) : 1e9, tCh = full ? k.at(i + 1, 'charged', fb[1] + .3) : 1e9, tSm = full ? (k.at(i + 1, 'supermicro,', null) ?? k.at(i + 1, 'supermicro', fb[2])) : 1e9;
    const tV = full ? k.at(i + 2, 'two', fc[1]) : 1e9, tAl = full ? k.at(i + 2, 'allegedly', fc[2]) : 1e9, tF = full ? k.at(i + 2, 'front', fc[3]) : 1e9;
    // three land plates (stylised, NOT TO SCALE): US back-left, Southeast Asia middle, China front-right
    const US = [[1, 1.5], [9, 1], [10, 7], [6, 9], [1.5, 7.5]], SEA = [[11, 9.5], [16, 8.5], [17.5, 13], [14, 15.5], [10.5, 14]], CN = [[19, 2], [26, 2.5], [27, 9], [22, 10.5], [18.5, 7]];
    const pUS = [5.5, 5], pSEA = [14, 12], pCN = [22.5, 6];
    const R1 = [[pUS[0] + 1.5, pUS[1] + 1.2, .5], [pUS[0] + 1.5, pSEA[1] - 1, .5], [pSEA[0] - 1.5, pSEA[1] - 1, .5]];
    const R2 = [[pSEA[0] + 1.5, pSEA[1] - 1.5, .5], [pSEA[0] + 1.5, pCN[1] + 1, .5], [pCN[0] - 2, pCN[1] + 1, .5]];
    K.use('rack');
    ev(t0 + .2, 'tile', { gain: .5 }); ev(tC - .1, 'block', { gain: .6 }); ev(tT - .3, 'pen', { d: .7 }); ev(tT + .6, 'block', { gain: .6 });
    if (full) { ev(tPr - .2, 'thud', { gain: .8 }); ev(tSm, 'paper', { gain: .5 }); ev(tV, 'note', { m: 67 }); ev(tAl - .2, 'pen', { d: .8 }); ev(tAl + .6, 'stamp', { gain: .7 }); ev(tF, 'block', { gain: .6 }); }
    const rackAt = (iso, x, y, z) => { iso.push(x, y, z, 0, .75); P.rack(iso, { h: 2.4 }); iso.pop(); };
    return {
      span: full ? 3 : 1,
      board: { w: 28, d: 17, hue: 'stone', name: '' },
      frame: { x: 14, y: 8.5, z: 1, k: 29, sx: 0, sy: 70 },
      motion: 'hold', drift: .4,
      shots: full ? [[tPr - .4, { x: 14, y: 8.5, z: 1, k: 29, sx: 0, sy: 70 }], [tPr + .5, { x: 9, y: 7, z: 1, k: 33, sx: -120, sy: 70 }], [tV - .5, { x: 10, y: 8, z: 1, k: 32, sx: -120, sy: 70 }], [tV + .6, { x: 14, y: 8.5, z: 1, k: 29, sx: 0, sy: 70 }]] : undefined,
      world(iso, t) {
        [US, SEA, CN].forEach((pl, q) => { const a = seg(t, t0 + .1 + q * .15, t0 + .5 + q * .15); if (a > 0) iso.prism(pl, 0, .4 * eo(a), tri(q === 2 ? K.pale('cost', .55) : '#e2d8bd', .25, .2), { bias: -500 }); });
        // servers leave the US
        P.put(iso, t, tC, pUS[0] + 1, pUS[1], .4, I => { for (let j = 0; j < 3; j++) rackAt(I, j * 1.6 - 1.6, (j % 2) * .6, 0); });
        // to third countries
        const r1 = seg(t, tT - .4, tT + .5);
        if (r1 > 0) P.route(iso, R1, r1, { off: -t * 25, layer: iso.L0 + 6, lw: 2.6 });
        P.put(iso, t, tT + .6, pSEA[0], pSEA[1] + .5, .4, I => { for (let j = 0; j < 2; j++) rackAt(I, j * 1.6 - .8, (j % 2) * .6, 0); });
        // and onward? first as a faint question, then (s004) the alleged route
        const qa = seg(t, tT + .8, tT + 1.6);
        if (qa > 0 && t < tAl) P.route(iso, R2, qa, { dash: [3, 7], alpha: .45, layer: iso.L0 + 6 });
        if (full) {
          P.put(iso, t, tPr - .2, pUS[0] - 2.5, pUS[1] - .8, .4, I => { I.push(0, 0, 0, 0, .6); P.bank(I, {}); I.pop(); });
          const a2 = seg(t, tAl - .3, tAl + .7);
          if (a2 > 0) P.route(iso, R2, a2, { off: -t * 25, layer: iso.L0 + 6, lw: 2.6, dash: [9, 5] });
          if (t > tAl + .2) for (let j = 0; j < 3; j++) {
            const f = eio(seg(t, tAl + .2 + j * .5, tAl + 1.6 + j * .5)); if (f <= 0) continue;
            const { p } = P.polyAt(R2, f); rackAt(iso, p[0], p[1], .45 + (f < 1 ? Math.sin(f * Math.PI) * .5 : 0) + 0);
          }
          P.put(iso, t, tF - .1, pSEA[0] - 1.6, pSEA[1] + 2, .4, I => { I.box(-.9, -.9, 0, 1.8, 1.8, 1.6, tri('#cfc6ad')); I.box(-.3, .9, 0, .6, .02, 1, tri(INK)); });
        }
      },
      overlay(g, iso, t) {
        const lab = (p, z, str, a, upPx, dir) => { const [x, y] = iso.L(p[0], p[1], z); U.pinAt(g, x, y, { a, up: upPx, dir, len: 30, lines: [str], ts: 26 }); };
        lab([1.5, 7.5], .4, 'UNITED STATES', seg(t, t0 + .3, t0 + .9), 60, -1);
        lab([10.5, 14], .4, 'SOUTHEAST ASIA', seg(t, tT + .1, tT + .7), -50, -1);
        lab([27, 9], .4, 'CHINA', seg(t, tT + .9, tT + 1.5), -40, 1);
        U.stamp(g, 1840, 870, 'NOT TO SCALE', seg(t, t0 + .8, t0 + 1.2), { align: 'right' });
        if (t < tAl) { const [qx, qy] = iso.L(pSEA[0] + 1.5, pCN[1] + 4, .5); U.handText(g, '?', qx + 30, qy, { size: 64, progress: seg(t, tT + 1.2, tT + 1.8), color: K.HUE.loss, id: 'nv-q' }); }
        if (!full) return;
        // the charge, as narrated (charged, not convicted; the not-guilty plea follows in the next scene)
        if (t > tCh - .2) {
          U.card(g, 80, 690, 580, 170, seg(t, tCh - .2, tCh + .2));
          U.wipeText(g, 'US PROSECUTORS · MARCH 2026', 106, 736, seg(t, tCh - .1, tCh + .5), { size: 24, weight: 700, track: 2, id: 'nv-chg0' });
          U.wipeText(g, 'CHARGED: A SUPERMICRO CO-FOUNDER', 106, 782, seg(t, tSm, tSm + .6), { size: 24, weight: 500, track: 1, id: 'nv-chg1' });
          U.wipeText(g, '+ TWO OTHERS', 106, 822, seg(t, tSm + .5, tSm + 1), { size: 24, weight: 500, track: 1, id: 'nv-chg2' });
        }
        const [vx, vy] = iso.L(pSEA[0] + 1.5, pCN[1] + 3, .6);
        U.pinAt(g, vx, vy, { a: seg(t, tV, tV + .6), up: 240, dir: 1, len: 40, lines: [up(s4.stat.label).replace(/\s+VIA A FRONT COMPANY$/, '').slice(0, 44)], ts: 22, num: s4.stat.value, ns: 64 });
        if (t > tV) U.srcChip(g, vx + 52, vy - 240 + 134, s4.source, seg(t, tV + .4, tV + .9));
        if (t > tAl) U.stamp(g, vx + 52, vy - 240 + 100, K.attrib(s4.stat.label + ' ' + s4.text) || 'ALLEGED', seg(t, tAl + .5, tAl + .9));
        const [fx, fy] = iso.L(pSEA[0] - 1.6, pSEA[1] + 2.9, .4);
        U.pinAt(g, fx, fy, { a: seg(t, tF + .1, tF + .7), up: -50, dir: 1, len: 30, lines: ['FRONT COMPANY (ALLEGED)'], ts: 22 });
      },
    };
  },

  // ======================================================== ch07: −$900B out, +$950B back: one scale, "each way"
  ch07_s040(K, i, s) {
    const { U, P, HUE, INK, tri, seg, eo, ev } = K, k = kit(K);
    if (s.type !== 'stat' || !/^\+\s*\$[\d.,]+\s*[BT]$/.test(String(s.stat.value).trim())) return null;
    const lost = K.S.slice(0, i).reverse().find(x => x.type === 'stat' && /^[−-]\s*\$[\d.,]+\s*[BT]$/.test(String(x.stat.value).trim()) && /lost|value/i.test(x.stat.label || ''));
    if (!lost) return null;
    const unitOf = v => (/T\s*$/.test(v) ? 1000 : 1), vG = num(s.stat.value) * unitOf(s.stat.value), vL = num(lost.stat.value) * unitOf(lost.stat.value);
    if (!(vG > 0 && vL > 0)) return null;
    const s2 = K.S[i + 1], two = !!(s2 && s2.type === 'text_card' && /each way|day back|days out/i.test(s2.text));
    const t0 = K.t0s(i), fa = K.beats(i, 4), fb = two ? K.beats(i + 1, 3) : null;
    const tA = k.at(i, 'added', fa[1]), tN = K.numWordTime(i, tA - .05) ?? fa[2], tS = k.at(i, 'session,', null) ?? k.at(i, 'session', fa[3]);
    const tE = two ? k.at(i + 1, 'eleven', fb[0]) : 1e9, tO = two ? k.at(i + 1, 'one', fb[1]) : 1e9, tW = two ? (k.at(i + 1, 'each', null) ?? k.at(i + 1, 'trillion', fb[2])) : 1e9;
    const SC = 11 / Math.max(vG, vL), hG = vG * SC, hL = vL * SC;
    const XP = 1.5, YP = 11.5, PW = 4.5, XC = 10, YC = 3, CW = 4;     // pit cut into the front edge, column at the back-right
    ev(t0 + .15, 'paper', { gain: .5 }); ev(tA - .2, 'pen', { d: .4 }); ev(tN - .1, 'servo', { gain: .9, up: 1 }); ev(tN + .9, 'thud', { gain: .9 }); ev(tS, 'note', { m: 79 });
    if (two) { ev(tE, 'tick', { gain: .6 }); ev(tO, 'tick', { gain: .6 }); ev(tW, 'note', { m: 72 }); }
    return {
      span: two ? 2 : 1,
      board: { w: 16, d: 16, hue: 'hero', name: 'NVIDIA MARKET VALUE' },
      frame: { x: 8, y: 8, z: 0, k: 26, sx: -220, sy: 20 },
      motion: 'hold', drift: .3,
      shots: [[tN - .3, { x: 8, y: 8, z: 0, k: 26, sx: -220, sy: 20 }], [tN + 1.2, { x: 8, y: 8, z: 1.5, k: 23, sx: -220, sy: 40 }]],
      world(iso, t) {
        // the earlier loss: a hatched pit below zero (already there as the camera arrives)
        const pa = seg(t, t0 - .4, t0 + .6), d = hL * eo(pa);
        if (d > .05) {
          lossBox(K, iso, XP, YP, -d, PW, PW, d, iso.L0 + 5);
          const W = iso.w(XP + PW / 2, YP + PW / 2, .05);           // the mouth of the pit: a dark hole in the board
          iso.add(W[0] + W[1] + W[2] + 60, () => {
            const g = iso.g, m = [[XP, YP, .03], [XP + PW, YP, .03], [XP + PW, YP + PW, .03], [XP, YP + PW, .03]].map(p => iso.L(p[0], p[1], p[2]));
            g.save(); g.beginPath(); m.forEach((p, j) => (j ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath();
            g.fillStyle = '#4a1d18'; g.fill(); g.strokeStyle = INK; g.lineWidth = 2; g.stroke(); g.restore();
          }, iso.L0 + 6);
        }
        // the one-session gain: outline leads, the column rises
        const la = seg(t, tA - .3, tA + .3);
        if (la > 0 && t < tN) dashRect(iso, INK, XC, YC, 0, CW, CW, la);
        const r = P.rising(t, tN - .1, 1);
        if (r) iso.box(XC, YC, 0, CW, CW, hG * r.sz, tri(HUE.hero, .22, .26));
      },
      overlay(g, iso, t) {
        k.hdr(g, t, t0 + .1, { title: 'Nearly a trillion each way', sub: 'NVIDIA market value, November 2026 · one scale', maxW: 560 });
        const [lx, ly] = iso.L(XP + PW, YP + PW, -hL);
        U.pinAt(g, lx, ly, { a: seg(t, t0 + .3, t0 + .9), up: 70, dir: 1, len: 110, lines: ['MARKET VALUE LOST'], ts: 22, num: lost.stat.value, ns: 56, dot: 'loss' });
        const [gx, gy] = iso.L(XC + CW, YC, hG);
        U.pinAt(g, gx, gy, { a: seg(t, tN + .6, tN + 1.2), up: 30, dir: 1, len: 40, lines: ['ADDED IN ONE SESSION'], ts: 22, num: s.stat.value, ns: 64 });
        if (two) {                                                   // s041, in pencil: "eleven days out. one day back."
          const [ox, oy] = iso.L(XP, YP + PW, -hL * .35);
          U.handText(g, 'eleven days out', ox - 24, oy, { size: 36, align: 'right', progress: seg(t, tE, tE + .8), color: K.HUE.loss, id: 'nv-out' });
          U.handText(g, 'one day back', gx + 60, gy + 120, { size: 36, progress: seg(t, tO, tO + .8), id: 'nv-back' });
        }
        const [zx, zy] = iso.L(16, 9, 0);
        U.pinAt(g, zx, zy, { a: seg(t, t0 + .5, t0 + 1), up: -40, dir: 1, len: 30, lines: ['ZERO'], ts: 22 });
        if (t > tN) U.srcChip(g, 80, 790, s.source, seg(t, tN + .7, tN + 1.1));
        U.srcChip(g, 80, 840, lost.source, seg(t, t0 + .6, t0 + 1.1));
      },
    };
  },
};

const PADS = { ch07_s040: { y1: 0 } };                     // the pit is cut into the board's front edge: no ring there
for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => { const r = f(K, i, s); return r ? dressUp(r, PADS[id]) : null; }; }
export default DESIGNS;

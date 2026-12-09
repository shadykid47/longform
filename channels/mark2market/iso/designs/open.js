// Cold open of ai-startups (ch01, 0-49 s), hand-directed as one continuous sequence of four boards plus the title.
//   A  s000-s001  YOUR $20: a phone, 20 one-dollar coins (Isotype), the coins roll into a data hall (cutaway), the board's
//                 front edge is cut open and a hatched coral block sinks below zero ("lose money"), payroll route stays empty.
//   B  s002-s003  THE DEAL: 27 identical blocks build a cube ($2.7B), tech goes one way and founders walk the other way;
//                 the startup greys ("bankruptcy"), then the $20M best offer lands as a sliver at the SAME SCALE and the
//                 camera pushes in on it while everything else greys (focus + context, scale).
//   C  s004-s005  THE BIGGEST: a skyline of labs, the biggest rises; revenue bricks (mint) vs cash-burn bricks (graphite),
//                 one brick per $1B on both sides, the burn column passes the dashed revenue line.
//   D  s006-s007  THE ONE: a field of labs greys out, one turns amber and grows a mint block ("making money"); pull back,
//                 the 20 coins come back and dashed routes leave toward the labs with "?" (the question of the video).
//   s008          generic title board, framed wider.
// Every number on screen comes from the scene JSON; every number carries its source chip. Pure functions of t.

const OPEN = {};

// ------------------------------------------------------------------ local helpers (kept here: core files are not ours)
function kit(K) {
  const { HUE, T3, pale, dark, INK, PAPER, tri, mix, hex, seg, eo, eio, back, clamp, hatch, P } = K;
  const H = {};
  // word time or fallback (never throws)
  H.w = (i, word, fb, n = 0) => K.wtry(i, word, n) ?? fb;
  // hatched below-zero block (coral), screen-space faces; only +x face full, +y face below zFace (hidden by slab above it)
  H.lossBlock = (iso, X0, Y0, X1, Y1, z1, z0, o = {}) => {
    if (z1 - z0 < .02) return;
    const W = iso.w(X1, Y1, z0);
    iso.add(W[0] + W[1] + W[2] + (o.bias ?? 0), () => {
      const g = iso.g, Pp = p => iso.L(p[0], p[1], p[2]), zy = Math.min(z1, o.yTop ?? z1);
      if (zy > z0) hatch(g, [[X0, Y1, zy], [X1, Y1, zy], [X1, Y1, z0], [X0, Y1, z0]].map(Pp), { fill: '#FBE3DC', color: 'rgba(232,115,90,.9)', sp: 6, lw: 1.6, edge: .01 });
      hatch(g, [[X1, Y0, z1], [X1, Y1, z1], [X1, Y1, z0], [X1, Y0, z0]].map(Pp), { fill: '#F6D3C9', color: 'rgba(200,85,62,.9)', sp: 6, lw: 1.6, edge: .01 });
      if (o.top) hatch(g, [[X0, Y0, z1], [X1, Y0, z1], [X1, Y1, z1], [X0, Y1, z1]].map(Pp), { fill: '#FDEDE8', color: 'rgba(232,115,90,.75)', sp: 6, lw: 1.4, edge: 1.2 });
      g.save(); g.strokeStyle = INK; g.lineWidth = 1.6; g.setLineDash([5, 4]);
      g.beginPath(); [[X1, Y0, z1], [X1, Y0, z0], [X1, Y1, z0], [X0, Y1, z0]].map(Pp).forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); g.restore();
    }, o.layer);
  };
  // board slab drawn by us (board.plain): same tones as film.js, with an optional notch cut out of the +x edge
  H.slab = (iso, w, d, hue, notch) => {
    const base = HUE[hue] || hue, top = tri(pale(base, .8), .25, .12), str = tri(base, .2, .26);
    const rects = notch ? [[0, 0, notch.x0, d], [notch.x0, 0, w, notch.y0], [notch.x0, notch.y1, w, d]] : [[0, 0, w, d]];
    for (const [x0, y0, x1, y1] of rects) {
      iso.box(x0, y0, -.7, x1 - x0, y1 - y0, .7, top, { bias: -1000, cull: false });
      iso.box(x0, y0, -2.3, x1 - x0, y1 - y0, 1.6, str, { bias: -1000, cull: false, decal: I => {
        if (iso.cam.k < 9) return; const pc = hex(mix(base, INK, .45));
        if (x1 === w) for (let y = y0 + .4; y < y1 - .3; y += 1 / 1.4) P.quad(I, [[w, y, -2.15], [w, y + .22, -2.15], [w, y + .22, -1.95], [w, y, -1.95]], pc);
        if (y1 === d) for (let x = x0 + .4; x < x1 - .3; x += 1 / 1.4) P.quad(I, [[x, d, -2.15], [x + .22, d, -2.15], [x + .22, d, -1.95], [x, d, -1.95]], pc);
      } });
    }
  };
  // a generic lab / office block: box with window bands on the two visible faces and a roof cap
  H.lab = (iso, o = {}) => {
    const w = o.w || 2.6, d = o.d || 2.6, h = o.h || 2.2, c = o.c || pale('stone', .2), win = o.win || dark(c, .28);
    iso.box(-w / 2, -d / 2, 0, w, d, h, tri(c, .22, .26), { decal: I => {
      if (iso.cam.k < 11) return; const rows = Math.max(1, Math.floor((h - .5) / .75));
      for (let r = 0; r < rows; r++) {
        const z = .45 + r * .75;
        P.quad(I, [[-w / 2 + .25, d / 2 + .01, z], [w / 2 - .25, d / 2 + .01, z], [w / 2 - .25, d / 2 + .01, z + .32], [-w / 2 + .25, d / 2 + .01, z + .32]], win);
        P.quad(I, [[w / 2 + .01, -d / 2 + .25, z], [w / 2 + .01, d / 2 - .25, z], [w / 2 + .01, d / 2 - .25, z + .32], [w / 2 + .01, -d / 2 + .25, z + .32]], dark(c, .4));
      }
    } });
    iso.box(-w / 2 + .3, -d / 2 + .3, h, w - .6, d - .6, .22, tri(o.cap || pale(c, .35), .2, .2));
  };
  // one bank-note brick (Isotype unit), banded
  H.brick = (iso, x, y, z, c, o = {}) => {
    const bw = o.w || 1.9, bd = o.d || .92, bh = o.h || .5;
    iso.box(x, y, z, bw, bd, bh, T3(c), { decal: I => { if (iso.cam.k < 14) return; P.quad(I, [[x + bw * .42, y + bd + .01, z], [x + bw * .58, y + bd + .01, z], [x + bw * .58, y + bd + .01, z + bh], [x + bw * .42, y + bd + .01, z + bh]], PAPER); } });
  };
  // a dashed outline ring on the ground with a "?" (unanswered station)
  H.qmark = (iso, x, y, z, a) => {
    if (a <= 0) return; const r = 1.1 * eo(a), pts = [];
    for (let k = 0; k <= 24; k++) { const u = k / 24 * K.TAU; pts.push([x + Math.cos(u) * r, y + Math.sin(u) * r, z]); }
    iso.line3(pts, INK, 2, { dash: [5, 4], a: .85 });
    if (a > .5) iso.text3('?', x, y + .02, z + .02, { plane: 'xz', size: 1.5 * back(seg(a, .5, 1), 2), weight: 600, face: INK, tri: tri('#7B808C'), align: 'center', extrude: .15 });
  };
  return H;
}

// dressed margin ring like the generic boards (film.js draws dress.js for any act with a `dress` spec): grow the board by
// pad cells per side, keep the content in its own coordinates through a push, shift the camera keys with it
function ringed(r, pad) {
  const b = r.board, w0 = b.w, d0 = b.d, ox = pad.x0, oy = pad.y0;
  const sh = f => ({ ...f, ...(f.x != null ? { x: f.x + ox } : {}), ...(f.y != null ? { y: f.y + oy } : {}) });
  const wf = r.world, of = r.overlay;
  return {
    ...r,
    board: { ...b, w: w0 + pad.x0 + pad.x1, d: d0 + pad.y0 + pad.y1 },
    frame: sh(r.frame), shots: (r.shots || []).map(([t, f, e]) => [t, sh(f), e]),
    world: wf && ((iso, t, B) => { iso.push(ox, oy, 0); wf(iso, t, B); iso.pop(); }),
    overlay: of && ((g, iso, t, B, fade) => { iso.push(ox, oy, 0); of(g, iso, t, B, fade); iso.pop(); }),
    dress: { pad, inner: [ox, oy, ox + w0, oy + d0] },
  };
}

// ================================================================== A: YOUR $20 (s000 + s001, 0 - 6.88 s)
OPEN.ch01_s000 = (K, i, s) => {
  if (K.S[i + 1]?.id !== 'ch01_s001') return null;
  const { P, U, HUE, T3, pale, dark, INK, seg, eo, eio, back, clamp, lerp, accel, ev } = K, H = kit(K), j = i + 1;
  const w = 28, d = 14, notch = { x0: 21, y0: 3.5, x1: 28, y1: 9.5 };
  const PAD = { x0: 2.4, x1: 0, y0: 2.0, y1: 3.0 };     // no ring on +x: the notch opens on that edge
  // timing (words of s000 / s001)
  const tTw = H.w(i, 'twenty', .59), tAI = H.w(i, 'AI.', 1.82), tMon = H.w(i, 'month', 1.42);
  const tCo = H.w(j, 'companies', 3.3), tServ = H.w(j, 'serving', 3.58), tYou = H.w(j, 'you', 4.02), tLose = H.w(j, 'lose', 4.24);
  const tMoney = H.w(j, 'money', 4.42), tPay = H.w(j, 'paying', 5.04), tSal = H.w(j, 'single', 5.58);
  // 20 coins: 4 stacks of 5 (1 coin = $1, Isotype). Arrivals accelerate from "twenty" to "AI".
  const STK = [[5.2, 6.6], [7.2, 6.6], [5.2, 8.8], [7.2, 8.8]], CH = .26;
  const tPay0 = H.w(i, 'pay', .4), ARR = [tPay0, ...accel(19, tTw + .02, tAI - .05, .62)];   // first coin on "pay"
  const coinPos = k => { const st = k % 4, lv = Math.floor(k / 4); return [STK[st][0], STK[st][1], lv * CH]; };
  // leaving: top coins first, a stream along the route into the hall, from "companies" to "you"
  const ORDER = Array.from({ length: 20 }, (_, k) => 19 - k), LEAVE = {}; accel(20, tCo - .1, tYou - .05, .8).forEach((tl, n) => { LEAVE[ORDER[n]] = tl; });
  const ROUTE = [[8.4, 10.6, .05], [12.0, 10.6, .05], [12.0, 9.2, .05], [13.6, 7.6, .05]], RDUR = .55;
  const tCut = tServ - .05;             // data hall cutaway (racks inside)
  const tNotch = tLose - .3;            // cut line on the board edge, then the plug drops
  const tSink = tMoney;                 // hatched coral block sinks below zero
  // sound
  ev(.12, 'pop', { gain: .5 });
  ARR.forEach((t, k) => { if (k % 3 === 0 || k > 16) ev(t, 'coin', { gain: .45 + k * .02, p: 1 + (k % 5) * .04 }); });
  ev(ARR[10], 'rattle', { gain: .5 });
  ev(tTw + .05, 'pop', { gain: .7 }); ev(tTw + .3, 'paper', { gain: .4 });
  ev(tCo - .15, 'pen', { d: .5 }); ev(tCo, 'rattle', { gain: .55 });
  ev(tCut, 'cut', { gain: .6 }); ev(tCut + .2, 'hum', { d: 2.4, gain: .5 });
  ev(tNotch, 'pen', { d: .3 }); ev(tNotch + .32, 'cut', { gain: .7 }); ev(tSink, 'thud', { gain: 1.1 });
  ev(tPay - .1, 'pen', { d: .5, gain: .5 }); ev(tSal, 'tick', { gain: .5 });
  K.use('phone'); K.use('dataHall'); K.use('desk');
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '', plain: true },
    frame: { x: 6.4, y: 8.0, z: 1.2, k: 84, sx: -170, sy: 30 },
    drift: 0,
    shots: [
      [tCo - .35, { x: 8.5, y: 8.6, z: 1.2, k: 40, sx: 0, sy: 40 }],
      [tLose + .05, { x: 20, y: 8.4, z: -2.0, k: 35, sx: 0, sy: 0 }],
      [6.2, { x: 20.8, y: 9.0, z: -2.2, k: 36.5, sx: 0, sy: 0 }],
    ],
    world(iso, t) {
      // slab with the notch; before the cut the notch plug is part of the board, then it drops away
      const plugA = seg(t, tNotch + .3, tNotch + .75);
      iso.push(-PAD.x0, -PAD.y0, 0);
      H.slab(iso, w + PAD.x0 + PAD.x1, d + PAD.y0 + PAD.y1, 'stone', { x0: notch.x0 + PAD.x0, y0: notch.y0 + PAD.y0, x1: w + PAD.x0, y1: notch.y1 + PAD.y0 });
      iso.pop();
      if (plugA < 1) {
        const dz = -30 * plugA * plugA, base = HUE.stone, top = K.tri(pale(base, .8), .25, .12), str = K.tri(base, .2, .26);
        iso.box(notch.x0, notch.y0, -.7 + dz, w - notch.x0, notch.y1 - notch.y0, .7, top, { bias: dz < 0 ? 0 : -1000, cull: false });
        iso.box(notch.x0, notch.y0, -2.3 + dz, w - notch.x0, notch.y1 - notch.y0, 1.6, str, { bias: dz < 0 ? 0 : -1000, cull: false });
      }
      // section rims inside the notch, then the coral block sinks
      const rim = seg(t, tNotch + .55, tNotch + .9);
      if (rim > 0) iso.add(-1e6, () => {
        const g = iso.g, Pp = p => iso.L(p[0], p[1], p[2]); g.save(); g.globalAlpha = rim;
        K.hatch(g, [[notch.x0, notch.y0, 0], [notch.x0, notch.y1, 0], [notch.x0, notch.y1, -2.3], [notch.x0, notch.y0, -2.3]].map(Pp), { sp: 6 });
        K.hatch(g, [[notch.x0, notch.y0, 0], [w, notch.y0, 0], [w, notch.y0, -2.3], [notch.x0, notch.y0, -2.3]].map(Pp), { sp: 6 });
        g.restore();
      }, iso.L0 + .01);
      // the loss grows in the hole, then falls through the floor and hangs below the board (below zero)
      const lh = 3.2 * eo(seg(t, tSink, tSink + .35)), ltop = -.1 - 2.9 * eio(seg(t, tSink + .25, tSink + .85));
      if (lh > 0) H.lossBlock(iso, notch.x0 + .5, notch.y0 + .5, w - .5, notch.y1 - .5, ltop, ltop - lh, { yTop: -2.3, top: ltop < -2.3, layer: iso.L0 + .02, bias: -1e6 });
      const cutA = seg(t, tNotch, tNotch + .3);
      if (cutA > 0 && plugA < .3) iso.line3(P.polyAt([[w, notch.y0, .03], [notch.x0, notch.y0, .03], [notch.x0, notch.y1, .03], [w, notch.y1, .03]], eo(cutA)).pts, INK, 2.5, { dash: [10, 7], layer: iso.L0 + .5 });
      // phone with an AI chat on it
      P.put(iso, t, null, 2.6, 9.4, 0, I => { P.phone(I, { tiles: .35 + .65 * seg(t, 0, .8), h: 3.8 }); });
      P.put(iso, t, .05, 2.7, 9.8, 4.3, I => P.bubble(I, { w: 2.2 }), { mode: 'rise', d: .3 });
      // coins: arrive in the stacks, leave along the route into the hall
      for (let k = 0; k < 20; k++) {
        const [x, y, z] = coinPos(k), tl = LEAVE[k];
        if (t < tl) { const st = P.landing(t, ARR[k], { H: 4.5, fall: .22, sq: .25 }); if (!st) continue; iso.push(x, y, z + st.dz, 0, 1, st.sz); P.coin(iso, 0, 0, 0, { s: 1.05 }); iso.pop(); continue; }
        const u = seg(t, tl, tl + RDUR); if (u >= 1) continue;
        // hop from the stack onto the route start, then roll along it
        if (u < .3) { const f = eio(u / .3), p0 = [x, y, z], p1 = ROUTE[0]; P.coin(iso, lerp(p0[0], p1[0], f), lerp(p0[1], p1[1], f), lerp(p0[2], p1[2], f) + Math.sin(f * Math.PI) * 1.4, { s: 1.0 }); }
        else { const p = P.polyAt(ROUTE, eio((u - .3) / .7)).p; P.coin(iso, p[0], p[1], p[2], { s: .9 }); }
      }
      P.route(iso, ROUTE, seg(t, tCo - .2, tCo + .25), { layer: iso.L0 + .5, off: -t * 18 });
      // the AI company: a data hall, cut open on "serving" to show the racks
      iso.push(15.5, 6.5, 0); P.dataHall(iso, { cut: seg(t, tCut, tCut + .45), t }); iso.pop();
      // payroll: a desk and a faceless worker; the route to it draws but no coin ever arrives
      P.put(iso, t, 2.5, 24.8, 12.0, 0, I => P.desk(I, { lines: .6 }), { mode: 'rise', d: .4 });
      if (t > 2.5) P.figure(iso, 24.9, 13.3, 0, { h: 2.2, body: HUE.stone, face: -1 });
      const pr = seg(t, tPay - .15, tPay + .45);
      if (pr > 0) P.route(iso, [[19.6, 10.2, .05], [19.6, 12.0, .05], [22.6, 12.0, .05]], pr, { layer: iso.L0 + .5, alpha: .8 });
      const ea = seg(t, tSal - .1, tSal + .3);
      if (ea > 0) { const pts = []; for (let k = 0; k <= 20; k++) { const u = k / 20 * K.TAU; pts.push([24.8 + Math.cos(u) * .8 * eo(ea), 12 + Math.sin(u) * .8 * eo(ea), 3.0]); } iso.line3(pts, INK, 2, { dash: [4, 4], a: .8 }); }
    },
    overlay(g, iso, t, B, fade) {
      // $20 with leader from the stacks; it leaves with the coins
      const a = seg(t, tTw, tTw + .5) * (1 - seg(t, tCo, tCo + .35));
      if (a > 0) {
        const [ax, ay] = iso.L(7.2, 6.6, 5 * CH + .3), nx = Math.min(1500, ax + 190), ny = Math.max(250, ay - 150);
        U.leader(g, ax, ay, nx - 16, ny - 30, seg(t, tTw - .05, tTw + .25));
        U.bigNum(g, nx, ny, s.stat.value, a, { size: 150 });
        g.save(); g.globalAlpha *= a; U.text(g, s.stat.label, nx + 6, ny + 52, { size: 34, weight: 500, id: 'lab:' + s.stat.label }); g.restore();
        U.srcChip(g, nx + 4, ny + 78, s.source, seg(t, tTw + .2, tTw + .7) * (1 - seg(t, tCo, tCo + .35)));
      }
      // pins on the data hall, the hole and the payroll
      const [hx, hy] = iso.L(13.5, 3.5, 3.4);
      U.pinAt(g, hx, hy, { a: seg(t, tServ - .05, tServ + .6) * (1 - seg(t, 6.0, 6.3)), up: 70, len: 40, dir: -1, lines: ['AI COMPANIES'], ts: 26, dot: 'compute' });
      const [lx, ly] = iso.L(w - .5, (notch.y0 + notch.y1) / 2, -4.6);
      U.pinAt(g, lx, ly, { a: seg(t, tMoney + .5, tMoney + 1.1), up: 30, len: 50, lines: ['LOSING MONEY'], ts: 28, dot: 'loss' });
      const [sx, sy] = iso.L(24.8, 12, 3.0);
      U.pinAt(g, sx, sy, { a: seg(t, tSal - .05, tSal + .6), up: -110, len: 50, dir: -1, lines: ['BEFORE A SINGLE', 'SALARY'], ts: 24 });
    },
  }, PAD);
};

// ================================================================== B: THE DEAL (s002 + s003, 6.88 - 22.78 s)
OPEN.ch01_s002 = (K, i, s) => {
  const s3 = K.S[i + 1]; if (s3?.id !== 'ch01_s003' || !s3.chart) return null;
  const { P, U, HUE, T3, pale, dark, INK, PAPER, seg, eo, eio, back, clamp, lerp, accel, ev, fmt } = K, H = kit(K), j = i + 1;
  const w = 26, d = 18;
  const t24 = H.w(i, '2024,', s.start + .1), tGo = H.w(i, 'Google', s.start + 1.28), tPaid = H.w(i, 'paid', s.start + 1.38), tTwo = H.w(i, 'two', s.start + 1.71);
  const tDol = H.w(i, 'dollars', s.start + 2.84), tLic = H.w(i, 'license', s.start + 3.66), tStart = H.w(i, "startup's", s.start + 4.8), tTech = H.w(i, 'technology', s.start + 5.38);
  const tHire = H.w(i, 'hire', s.start + 6.18);
  const tOct = H.w(j, 'October', s3.start + .1), tFiled = H.w(j, 'filed', s3.start + 2.3), tBank = H.w(j, 'bankruptcy.', s3.start + 2.92);
  const tBest = H.w(j, 'best', s3.start + 4.3), tTw = H.w(j, 'twenty', s3.start + 5.7), tMil = H.w(j, 'million', s3.start + 5.98);
  // cube: 27 identical blocks; best offer: a slab of the same block footprint at the same scale (volume ratio = values ratio)
  const big = s3.chart.y[0], small = s3.chart.y[1], BS = 1.6, PITCH = 1.68, C0 = [4.1, 7.1, .8];
  const nB = 27, slabH = BS * nB * small / big;         // 27 blocks <-> big; the slab holds small/big of 27 blocks
  const ARR = accel(nB, tPaid + .05, tDol - .1, .6);
  const blk = k => { const lv = Math.floor(k / 9), r = k % 9, bx = r % 3, by = Math.floor(r / 3); return [C0[0] + bx * PITCH, C0[1] + by * PITCH, C0[2] + lv * BS]; };
  const P2 = [14.4, 15.4], tSlab = tTw;
  const STARTUP = [21.0, 13.6], TOWER = [20.4, 4.0];
  const FOUND = [0, 1, 2].map(k => ({ t0: tHire + k * .22, x: 19.4 + k * 1.0 }));
  const walkY = (t, f) => lerp(11.4, 6.6 + (f.x - 19.4) * .3, eio(seg(t, f.t0, f.t0 + 2.4)));
  // sound
  ev(t24, 'block', { gain: .7 }); ev(tGo - .05, 'servo', { up: 1, d: .5, gain: .5 }); ev(tPaid - .1, 'pen', { d: .4 });
  ARR.forEach((t, k) => { if (k % 4 === 0 || k > 22) ev(t, 'block', { gain: .45 + k * .015, p: 1 + (k % 3) * .05 }); });
  ev(ARR[14], 'rattle', { gain: .55 }); ev(tTwo + .05, 'pop', { gain: .8 });
  ev(tLic - .2, 'pen', { d: .5 }); ev(tStart, 'block', { gain: .6 }); ev(tTech, 'slide', { gain: .6 });
  ev(tHire, 'tick', { gain: .4 }); ev(tHire + .5, 'tick', { gain: .35 });
  ev(tOct + .1, 'paper', { gain: .6 }); ev(tBank - .05, 'stamp', { gain: .8 });
  ev(tBest - .1, 'block', { gain: .5 }); ev(tSlab, 'plink', { gain: 1.0 }); ev(tSlab + .3, 'pop', { gain: .6 });
  K.use('tower');
  const keepOn = t => seg(t, tSlab + .25, tSlab + .7);
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: 6.6, y: 9.6, z: 3.2, k: 46, sx: -250, sy: 20 },
    drift: 0,
    shots: [
      [tGo, { x: 10.5, y: 8.0, z: 3.8, k: 36, sx: -150, sy: 20 }],
      [tLic + .3, { x: 13.5, y: 10, z: 2.8, k: 32, sx: 0, sy: 20 }],
      [tHire + .5, { x: 18.5, y: 9.5, z: 2.8, k: 37, sx: -80, sy: 20 }],
      [tFiled + .3, { x: 19.5, y: 12.5, z: 2.4, k: 40, sx: -150, sy: 20 }],
      [tBest + .2, { x: 10.5, y: 12.2, z: 2.6, k: 33, sx: 0, sy: 20 }],
      [tSlab + .3, { x: 10.5, y: 12.2, z: 2.6, k: 34, sx: 0, sy: 20 }],
      [tSlab + 1.0, { x: P2[0], y: P2[1], z: .7, k: 80, sx: 260, sy: -20 }],
    ],
    desat: t => keepOn(t) * .95 * (1 - seg(t, s3.start + s3.dur - .6, s3.start + s3.dur - .2)),   // colour back before the next board
    world(iso, t) {
      // Google: a generic tower (plain text label in the overlay)
      P.put(iso, t, s.start + .2, TOWER[0], TOWER[1], 0, I => P.tower(I, { w: 3.4, d: 3.4, h: 8.4, c: 'stone', seed: 3 }), { mode: 'rise', d: .5 });
      // plinth "2024" and the cube of 27 blocks
      P.put(iso, t, t24 - .1, 0, 0, 0, I => {
        I.box(3.1, 6.1, 0, 7.2, 7.2, .8, T3(pale('stone', .45)));
        if (iso.cam.k > 12) I.text3('2024', 3.4, 13.31, .18, { plane: 'xz', size: .55, weight: 600, face: INK, tri: K.tri(dark('stone', .2)), track: 6 });
      }, { mode: 'rise', d: .35 });
      for (let k = 0; k < nB; k++) {
        const [x, y, z] = blk(k), st = P.landing(t, ARR[k], { H: 5, fall: .24, sq: .2 }); if (!st) continue;
        iso.push(x, y, z + st.dz, 0, 1, st.sz); iso.box(0, 0, 0, BS, BS, BS, T3(k % 2 ? 'kept' : K.hex(K.mix(HUE.kept, '#FFFFFF', .06)))); iso.pop();
      }
      // money route Google -> cube; licence route cube -> startup
      P.route(iso, [[TOWER[0] - 1.9, TOWER[1] + 1.0, .05], [11.4, TOWER[1] + 1.0, .05], [11.4, 8.5, .05]], seg(t, tPaid - .2, tPaid + .3), { layer: iso.L0 + .5, off: -t * 18 });
      P.route(iso, [[10.5, 12.0, .05], [18.6, 12.0, .05], [18.6, 13.4, .05]], seg(t, tLic - .2, tLic + .35), { layer: iso.L0 + .5, off: -t * 18 });
      // the startup: lavender lab; greys on "bankruptcy"
      const gr = seg(t, tFiled, tBank + .3);
      const sc = K.hex(K.mix(pale('model', .2), pale('stone', .35), gr));
      P.put(iso, t, tLic - .05, STARTUP[0], STARTUP[1], 0, I => H.lab(I, { w: 4, d: 3.6, h: 3.4 * (1 - .35 * eo(seg(t, tBank, tBank + .5))), c: sc }), { mode: 'rise', d: .45 });
      // the technology (a small model lattice) leaves the startup roof and flies to the tower
      if (t >= tStart) {
        const u = eio(seg(t, tTech, tTech + 1.3)), p0 = [STARTUP[0], STARTUP[1], 3.7], p1 = [TOWER[0] + .2, TOWER[1] + .2, 9.2];
        const x = lerp(p0[0], p1[0], u), y = lerp(p0[1], p1[1], u), z = lerp(p0[2], p1[2], u) + Math.sin(u * Math.PI) * 3;
        const st = P.landing(t, tStart + .1, { H: 2.5, fall: .2 }) || { dz: 0, sz: 1 };
        if (u < 1) { iso.push(x, y, z + st.dz, 0, .45, st.sz); P.neural(iso, { layers: 2 }); iso.pop(); if (u > 0) iso.line3(P.polyAt([[p0[0], p0[1], p0[2]], [lerp(p0[0], p1[0], .5), lerp(p0[1], p1[1], .5), lerp(p0[2], p1[2], .5) + 3], [p1[0], p1[1], p1[2]]], u).pts, INK, 1.6, { dash: [4, 5], a: .6, layer: iso.L0 + .5 }); }
      }
      // the founders walk from the startup to the tower
      for (const f of FOUND) { if (t < f.t0) continue; const moving = t < f.t0 + 2.4; P.figure(iso, f.x, walkY(t, f), 0, { h: 2.0, body: dark('model', .1), face: -1, walk: moving, t }); }
      // best offer: plinth, then the slab (kept colour), same block footprint
      P.put(iso, t, tBest - .05, P2[0], P2[1], 0, I => {
        I.box(-2.2, -2.2, 0, 4.4, 4.4, .8, T3(pale('stone', .45)));
        if (iso.cam.k > 12) I.text3('OCT 2026', -1.9, 2.21, .2, { plane: 'xz', size: .5, weight: 600, face: INK, tri: K.tri(dark('stone', .2)), track: 6 });
      }, { mode: 'rise', d: .35 });
      iso.keep = true;
      P.put(iso, t, tSlab, P2[0] - BS / 2, P2[1] - BS / 2, .8, I => I.box(0, 0, 0, BS, BS, slabH, T3('kept')), { H: 3, fall: .2 });
      // dashed ghost of one block above the slab: the slab is a fraction of one block
      const gh = seg(t, tSlab + .5, tSlab + .9);
      if (gh > 0) { const x0 = P2[0] - BS / 2, y0 = P2[1] - BS / 2, z0 = .8, z1 = .8 + BS * eo(gh); iso.line3([[x0 + BS, y0, z1], [x0 + BS, y0 + BS, z1], [x0, y0 + BS, z1], [x0, y0 + BS, z0 + slabH], [x0, y0, z0 + slabH]], INK, 1.5, { dash: [4, 4], a: .7 }); iso.line3([[x0 + BS, y0 + BS, z0 + slabH], [x0 + BS, y0 + BS, z1]], INK, 1.5, { dash: [4, 4], a: .7 }); iso.line3([[x0, y0 + BS, z1], [x0, y0, z1], [x0 + BS, y0, z1]], INK, 1.5, { dash: [4, 4], a: .5 }); }
      iso.keep = false;
    },
    overlay(g, iso, t, B, fade) {
      // $2.7B: big number left of the cube
      const leave = 1 - seg(t, tSlab + .7, tSlab + 1.1);
      const [cx, cy] = iso.L(C0[0] + 3 * PITCH, C0[1] + 3 * PITCH, .8);
      const nx = Math.min(1350, cx + 110), ny = Math.max(300, Math.min(700, cy + 30)), na = seg(t, tTwo, tTwo + .5) * (1 - seg(t, tLic, tLic + .35));
      if (na > 0) {
        U.bigNum(g, nx, ny, s.stat.value, na, { size: 132 });
        g.save(); g.globalAlpha *= na; U.text(g, s.stat.label, nx + 6, ny + 50, { size: 30, weight: 500, id: 'lab:' + s.stat.label }); g.restore();
        U.srcChip(g, nx + 4, ny + 72, s.source, seg(t, tTwo + .25, tTwo + .75) * (1 - seg(t, tLic, tLic + .35)));
      }
      // at the comparison the cube gets its value back as a pin (the header carries the source)
      const [qx, qy] = iso.L(C0[0] + 1.5 * PITCH, C0[1] + 1.5 * PITCH, 3 * BS + .8);
      U.pinAt(g, qx, qy, { a: seg(t, tBest, tBest + .6) * leave, up: 30, len: 40, dir: -1, lines: ['AUG 2024 GOOGLE DEAL'], num: s.stat.value, ts: 24, ns: 52 });
      const [gx, gy] = iso.L(TOWER[0], TOWER[1], 9.0);
      U.pinAt(g, gx, gy, { a: seg(t, tGo - .05, tGo + .5) * (1 - seg(t, tFiled, tFiled + .3)), up: 50, len: 36, dir: 1, lines: ['GOOGLE'], ts: 26 });
      const [ux, uy] = iso.L(STARTUP[0], STARTUP[1], 3.6);
      U.pinAt(g, ux, uy, { a: seg(t, tStart - .05, tStart + .5) * (1 - seg(t, tHire - .1, tHire + .2)), up: 70, len: 40, lines: ['ONE AI STARTUP'], ts: 26, dot: 'model' });
      U.pinAt(g, ux, uy, { a: seg(t, tBank - .05, tBank + .6) * (1 - seg(t, tBest, tBest + .3)), up: 70, len: 40, dir: -1, lines: ['OCT 2026', 'FILED FOR BANKRUPTCY'], ts: 26 });
      const [px, py] = iso.L(FOUND[2].x, walkY(t, FOUND[2]), 2.1);
      U.pinAt(g, px, py, { a: seg(t, tHire + .2, tHire + .8) * (1 - seg(t, tOct, tOct + .3)), up: 120, len: 36, lines: ['FOUNDERS HIRED BACK'], ts: 24 });
      // chart header (top right) from the start of s003
      U.header(g, 110, 110, { title: s3.chart.title, source: s3.source, maxW: 640 }, seg(t, tOct, tOct + .8) * leave);
      // $20M at the slab
      const [sx, sy] = iso.L(P2[0] + BS / 2, P2[1] - BS / 2, .8 + slabH);
      const sa = seg(t, tSlab + .1, tSlab + .55);
      if (sa > 0) {
        const [lx0, ly0] = iso.L(P2[0] - BS / 2, P2[1] + BS / 2, .8 + slabH);
        const bx = Math.max(110, lx0 - 520), by = Math.min(720, Math.max(300, ly0 + 10));
        U.leader(g, lx0, ly0, bx + 380, by - 30, seg(t, tSlab, tSlab + .25));
        U.bigNum(g, bx, by, fmt(small, s3.chart.unit), sa, { size: 112 });
        g.save(); g.globalAlpha *= sa; U.text(g, 'best offer in bankruptcy', bx + 4, by + 46, { size: 30, weight: 500, id: 'lab:bestoffer' }); g.restore();
        U.srcChip(g, bx + 2, by + 66, s3.source, seg(t, tSlab + .35, tSlab + .8));
        g.save(); g.globalAlpha *= seg(t, tSlab + .9, tSlab + 1.3); U.text(g, 'SAME SCALE AS THE CUBE', bx + 4, by + 140, { size: 22, weight: 600, track: 2, id: 'lab:scale' }); g.restore();
      }
    },
  }, { x0: 2.4, x1: 2.4, y0: 2.0, y1: 3.0 });
};

// ================================================================== C: THE BIGGEST (s004 + s005, 22.78 - 33.68 s)
OPEN.ch01_s004 = (K, i, s) => {
  const s5 = K.S[i + 1]; if (s5?.id !== 'ch01_s005' || !s5.chart) return null;
  const { P, U, HUE, T3, pale, dark, INK, seg, eo, eio, back, clamp, lerp, accel, ev, fmt } = K, H = kit(K), j = i + 1;
  const w = 24, d = 18;
  const tBig = H.w(i, 'biggest', s.start + .32), tWorld = H.w(i, 'world,', s.start + 1.54), tOAI = H.w(i, 'OpenAI,', s.start + 2.0);
  const tBring = H.w(i, 'bring', s.start + 3.62), t35 = H.w(i, 'thirty-five', s.start + 4.32), tYear = H.w(i, 'year', s.start + 5.68);
  const tBurn = H.w(j, 'burn', s5.start + .2), t45 = H.w(j, 'forty-five', s5.start + .81), tCash = H.w(j, 'cash.', s5.start + 1.9), tAcc = H.w(j, 'according', s5.start + 3.16);
  const REV = s5.chart.y[0], BURN = s5.chart.y[1], unit = s5.chart.unit;      // 35, 45 ($B): one brick per unit on both sides
  // 5 bricks per layer along x; both columns stand on the same screen baseline (same x + y) so heights compare honestly
  const PER = 5, BH = .5, BW = .92, BD = 1.9;
  const colA = [8.6, 10.2], colB = [14.4, 4.4];
  const arrA = accel(REV, tBring - .05, t35 + .55, .6), arrB = accel(BURN, tBurn - .05, t45 + .6, .6);
  const brickAt = (c, k) => [c[0] + (k % PER) * (BW + .04), c[1], Math.floor(k / PER) * BH];
  const SKY = [[3.0, 3.2, 1.6], [7.6, 2.8, 2.2], [11.6, 3.0, 1.8], [15.6, 2.8, 2.4], [19.8, 3.2, 1.7], [21.2, 8.6, 2.0], [21.0, 13.8, 1.5], [3.0, 14.6, 1.8]];
  const BIG = [6.0, 9.6], bigH = 7.6;
  const topA = Math.ceil(REV / PER) * BH;
  ev(s.start + .1, 'rattle', { gain: .35 }); ev(tBig - .1, 'servo', { up: 1, d: .7, gain: .7 }); ev(tOAI, 'pop', { gain: .6 });
  arrA.forEach((t, k) => { if (k % 5 === 0) ev(t, 'block', { gain: .4 + k * .01, p: 1 + (k % 2) * .05 }); }); ev(arrA[20], 'rattle', { gain: .5 });
  arrB.forEach((t, k) => { if (k % 5 === 0) ev(t, 'thud', { gain: .35 + k * .008 }); }); ev(arrB[25], 'rattle', { gain: .55 });
  ev(t35 + .02, 'pop', { gain: .8 }); ev(t45 + .02, 'pop', { gain: .8 }); ev(tCash + .2, 'pen', { d: .5 }); ev(tAcc, 'paper', { gain: .6 });
  return ringed({
    span: 2,
    board: { w, d, hue: 'model', name: '' },
    frame: { x: 7.0, y: 9.6, z: 4.0, k: 32, sx: 100, sy: 20 },
    drift: 0,
    shots: [
      [tOAI, { x: 6.2, y: 9.6, z: 5.4, k: 40, sx: 150, sy: 20 }],
      [tBring + .2, { x: 11.0, y: 9.0, z: 2.6, k: 40, sx: 160, sy: 30 }],
      [tBurn + .4, { x: 13.2, y: 7.6, z: 2.8, k: 40, sx: 260, sy: 30 }],
      [tAcc - .3, { x: 11.0, y: 8.6, z: 3.4, k: 31, sx: 220, sy: 30 }],
      [33.0, { x: 11.0, y: 8.6, z: 3.4, k: 30, sx: 220, sy: 30 }],
    ],
    world(iso, t) {
      // skyline of other labs (context, stone), then the biggest rises in lavender
      SKY.forEach(([x, y, h], k) => P.put(iso, t, s.start + .05 + k * .07, x, y, 0, I => H.lab(I, { w: 2.4, d: 2.4, h }), { mode: 'rise', d: .35 }));
      P.put(iso, t, tBig - .1, BIG[0], BIG[1], 0, I => H.lab(I, { w: 4.4, d: 4.4, h: bigH, c: pale('model', .15) }), { mode: 'rise', d: .7 });
      // revenue (kept) and cash burn (cost): one brick per $1B on both sides, 5 per layer
      for (let k = 0; k < REV; k++) { const [x, y, z] = brickAt(colA, k), st = P.landing(t, arrA[k], { H: 4, fall: .2 }); if (!st) continue; iso.push(x, y, z + st.dz, 0, 1, st.sz); H.brick(iso, 0, 0, 0, 'kept', { w: BW, d: BD, h: BH }); iso.pop(); }
      for (let k = 0; k < BURN; k++) { const [x, y, z] = brickAt(colB, k), st = P.landing(t, arrB[k], { H: 4, fall: .2 }); if (!st) continue; iso.push(x, y, z + st.dz, 0, 1, st.sz); H.brick(iso, 0, 0, 0, 'cost', { w: BW, d: BD, h: BH }); iso.pop(); }
      // dashed revenue line carried across to the burn column
      const la = seg(t, tCash + .15, tCash + .65);
      if (la > 0) {
        const L = PER * (BW + .04), ring = c => [[c[0] - .25, c[1] - .25, topA], [c[0] + L + .2, c[1] - .25, topA], [c[0] + L + .2, c[1] + BD + .25, topA], [c[0] - .25, c[1] + BD + .25, topA], [c[0] - .25, c[1] - .25, topA]];
        iso.line3(P.polyAt(ring(colA), eo(la)).pts, INK, 2, { dash: [7, 5], layer: iso.L0 + .5 });
        iso.line3(P.polyAt(ring(colB), eo(la)).pts, INK, 2, { dash: [7, 5], layer: iso.L0 + .5 });
      }
    },
    overlay(g, iso, t, B, fade) {
      const [bx, by] = iso.L(BIG[0], BIG[1], bigH + .3);
      U.pinAt(g, bx, by, { a: seg(t, tWorld - .1, tWorld + .5) * (1 - seg(t, tOAI - .25, tOAI - .05)), up: 60, len: 40, lines: ['THE BIGGEST AI COMPANY'], ts: 24, dot: 'model' });
      U.pinAt(g, bx, by, { a: seg(t, tOAI - .05, tOAI + .5), up: 60, len: 40, lines: ['OPENAI', 'THE BIGGEST AI COMPANY'], ts: 24, dot: 'model' });
      // numbers right of the columns
      const L5 = PER * (BW + .04), [ax, ay] = iso.L(colA[0] + L5, colA[1], topA), [cx, cy] = iso.L(colB[0] + L5, colB[1], Math.ceil(BURN / PER) * BH);
      const X = Math.min(1460, Math.max(ax, cx) + 200);
      const ra = seg(t, t35, t35 + .5);
      if (ra > 0) {
        const y = 330; U.leader(g, ax, ay, X - 16, y - 30, seg(t, t35 - .05, t35 + .3));
        U.bigNum(g, X, y, s.stat.value, ra, { size: 104, color: K.dark('kept', .2) });
        g.save(); g.globalAlpha *= ra; U.text(g, 'revenue, expected 2026', X + 4, y + 42, { size: 28, weight: 500, id: 'lab:rev' }); g.restore();
        U.srcChip(g, X + 2, y + 60, s.source, seg(t, t35 + .2, t35 + .7));
      }
      const ba = seg(t, t45, t45 + .5);
      if (ba > 0) {
        const y = 600; U.leader(g, cx, cy, X - 16, y - 30, seg(t, t45 - .05, t45 + .3));
        U.bigNum(g, X, y, '~' + fmt(BURN, unit), ba, { size: 104, color: K.dark('cost', .25) });
        g.save(); g.globalAlpha *= ba; U.text(g, 'cash burn, expected 2026', X + 4, y + 42, { size: 28, weight: 500, id: 'lab:burn' }); g.restore();
        U.srcChip(g, X + 2, y + 60, s5.source, seg(t, t45 + .2, t45 + .7));
      }
      const [rx, ry] = iso.L(colB[0] - .25, colB[1] + BD + .25, topA);
      g.save(); g.globalAlpha *= seg(t, tCash + .5, tCash + .9); U.text(g, 'REVENUE LEVEL', rx - 14, ry + 8, { size: 22, weight: 600, track: 2, align: 'right', id: 'lab:revlevel' }); g.restore();
      U.header(g, 110, 110, { title: s5.chart.title, maxW: 520 }, seg(t, tAcc - .1, tAcc + .6));
    },
  }, { x0: 2.4, x1: 2.4, y0: 2.0, y1: 3.0 });
};

// ================================================================== D: THE ONE (s006 + s007, 33.68 - 44.44 s)
OPEN.ch01_s006 = (K, i, s) => {
  const s7 = K.S[i + 1]; if (s7?.id !== 'ch01_s007') return null;
  const { P, U, HUE, T3, pale, dark, INK, seg, eo, eio, back, clamp, lerp, accel, ev } = K, H = kit(K), j = i + 1;
  const w = 26, d = 18;
  const tOne = H.w(i, 'one', s.start + .22), tLab = H.w(i, 'lab', s.start + .9), tNob = H.w(i, 'nobody', s.start + 2.08), tFast = H.w(i, 'fast.', s.start + 3.4);
  const tStarted = H.w(i, 'started', s.start + 4.54), tMoney = H.w(i, 'money', s.start + 5.1), tSells = H.w(i, 'sells.', s.start + 5.94);
  const tKnow = H.w(j, 'know', s7.start + 1.28), tTw = H.w(j, 'twenty', s7.start + 2.3), tGoes = H.w(j, 'goes,', s7.start + 2.62);
  const XS = [4.2, 9.6, 15.0, 20.4], YS = [3.6, 8.2, 12.8], HERO = 6;   // index = row * 4 + col; hero at col 2, row 1
  const LABS = []; YS.forEach((y, r) => XS.forEach((x, c) => LABS.push({ x, y, h: 1.5 + K.hash(r * 4 + c + 7) * 1.4, t0: s.start + .02 + (r * 4 + c) * .045 })));
  const hero = LABS[HERO];
  const dsOn = t => seg(t, tLab, tLab + .5) * (1 - seg(t, s7.start, s7.start + .6));
  const STK = [[5.0, 15.2], [6.9, 15.2], [5.0, 17.0], [6.9, 17.0]];
  const ARR = accel(20, tTw - .1, tTw + .35, .7);
  const DEST = [[hero.x, hero.y + 1.7], [XS[0], YS[1] + 1.6], [XS[3], YS[2] + 1.6]];
  const COINS = Array.from({ length: 7 }, (_, k) => ({ t0: tStarted + .3 + k * .14, x: hero.x - .7 + (k % 2) * 1.4, y: hero.y - .5 + Math.floor(k / 2) % 2 * 1.0 }));
  ev(s.start + .05, 'rattle', { gain: .4 }); ev(tOne, 'note', { m: 76, gain: .7 }); ev(tLab, 'servo', { up: 1, d: .5, gain: .6 });
  ev(tNob, 'tick', { gain: .35 }); ev(tStarted, 'servo', { up: 1, d: .6, gain: .5 });
  COINS.forEach((c, k) => ev(c.t0, 'coin', { gain: .5 + k * .04, p: 1 + k * .03 })); ev(tSells, 'note', { m: 79, gain: .6 });
  ev(tKnow - .2, 'whoosh', { gain: .35, d: .6 }); ARR.forEach((t, k) => { if (k % 4 === 0) ev(t, 'coin', { gain: .45 }); });
  ev(tTw + .1, 'pen', { d: .6, gain: .6 }); ev(tGoes, 'pop', { gain: .5 });
  K.use('phone');
  return ringed({
    span: 2,
    board: { w, d, hue: 'stone', name: '' },
    frame: { x: 13.5, y: 8.5, z: 1.6, k: 30, sx: 0, sy: 30 },
    drift: 0,
    shots: [
      [tLab + .3, { x: hero.x, y: hero.y, z: 2.2, k: 42, sx: -160, sy: 40 }],
      [tFast, { x: hero.x - .5, y: hero.y + .5, z: 2.2, k: 45, sx: -160, sy: 40 }],
      [tMoney + .1, { x: hero.x, y: hero.y, z: 4.6, k: 48, sx: -180, sy: 40 }],
      [tSells + .4, { x: hero.x, y: hero.y, z: 4.6, k: 49, sx: -180, sy: 40 }],
      [tKnow + .1, { x: 10.0, y: 12.0, z: 1.2, k: 29, sx: 200, sy: 0 }],
      [43.6, { x: 10.0, y: 12.3, z: 1.0, k: 30.5, sx: 200, sy: 0 }],
    ],
    desat: t => dsOn(t) * .95,
    world(iso, t) {
      LABS.forEach((L, k) => {
        if (k === HERO) return;
        P.put(iso, t, L.t0, L.x, L.y, 0, I => H.lab(I, { w: 2.8, d: 2.8, h: L.h }), { mode: 'rise', d: .35 });
      });
      // the one lab: turns amber and grows on "lab"; a mint block rises out of it on "money"
      iso.keep = true;
      const ga = eo(seg(t, tLab - .1, tLab + .35)), hh = lerp(hero.h, 3.6, back(seg(t, tLab - .1, tLab + .45), 1.6));
      const col = K.hex(K.mix(pale('stone', .2), HUE.hero, ga));
      P.put(iso, t, hero.t0, hero.x, hero.y, 0, I => H.lab(I, { w: 2.8, d: 2.8, h: hh, c: col, cap: pale(col, .3) }), { mode: 'rise', d: .35 });
      const ma = seg(t, tStarted, tStarted + .5);
      if (ma > 0) iso.box(hero.x - 1.0, hero.y - 1.0, hh + .22, 2.0, 2.0, .02 + 1.3 * back(ma, 1.5), T3('kept'));
      for (const c of COINS) { const st = P.landing(t, c.t0, { H: 3, fall: .2, sq: .25 }); if (!st) continue; iso.push(hero.x + (c.x - hero.x) * .6, hero.y + (c.y - hero.y) * .6, hh + .22 + 1.32 + st.dz, 0, .55, st.sz); P.coin(iso, 0, 0, 0, {}); iso.pop(); }
      iso.keep = false;
      // the people who did not think it could happen (faceless, stone)
      [[11.4, 10.6, 1], [17.9, 6.0, -1], [12.2, 6.0, 1]].forEach(([x, y, f], k) => { if (t > tNob - .1 + k * .12) P.figure(iso, x, y, 0, { h: 1.9, body: HUE.stone, face: f }); });
      // the viewer's $20 comes back: phone + 20 coins, routes leave toward labs with "?"
      P.put(iso, t, tKnow - .2, 2.4, 16.4, 0, I => P.phone(I, { h: 3.2 }), { mode: 'rise', d: .35 });
      for (let k = 0; k < 20; k++) { const st = P.landing(t, ARR[k], { H: 3.5, fall: .18, sq: .25 }); if (!st) continue; const sk = STK[k % 4]; iso.push(sk[0], sk[1], Math.floor(k / 4) * .26 + st.dz, 0, 1, st.sz); P.coin(iso, 0, 0, 0, { s: .95 }); iso.pop(); }
      DEST.forEach((dp, k) => {
        const a = seg(t, tTw + .1 + k * .1, tTw + .6 + k * .1); if (a <= 0) return;
        const pts = [[8.0, 16.0, .05], [dp[0], 16.0, .05], [dp[0], dp[1] + 1.2, .05]];
        P.route(iso, pts, a, { layer: iso.L0 + .5, off: -t * 18 });
        H.qmark(iso, dp[0], dp[1] + 1.2, .05, seg(t, tTw + .5 + k * .1, tTw + .85 + k * .1));
      });
    },
    overlay(g, iso, t, B, fade) {
      const [hx, hy] = iso.L(hero.x, hero.y, 3.8);
      const ra = seg(t, tLab, tLab + .5) * (1 - seg(t, tKnow - .3, tKnow));
      if (ra > 0) K.ring(g, hx, hy + 40, 150, ra, t, null, { lw: 2.5 });
      U.pinAt(g, hx, hy, { a: seg(t, tLab + .05, tLab + .6) * (1 - seg(t, tStarted - .2, tStarted + .1)), up: 150, len: 50, lines: ['ONE AI LAB'], ts: 30, dot: 'hero' });
      const [mx, my] = iso.L(hero.x, hero.y - 1, 3.6 + .22 + 1.4);
      U.pinAt(g, mx, my, { a: seg(t, tMoney, tMoney + .6) * (1 - seg(t, tKnow - .3, tKnow)), up: 110, len: 50, lines: ['MAKING MONEY', 'ON WHAT IT SELLS'], ts: 28, dot: 'kept' });
      const [px, py] = iso.L(6, 16, 1.6);
      const ya = seg(t, tTw + .2, tTw + .7);
      U.pinAt(g, px, py, { a: ya, up: 190, len: 40, dir: 1, lines: ['YOUR ' + K.S[0].stat.value], ts: 28, dot: 'kept' });
      U.srcChip(g, px + 52, py - 182, K.S[0].source, seg(t, tTw + .5, tTw + 1));
    },
  }, { x0: 2.4, x1: 2.4, y0: 2.0, y1: 3.2 });
};

// ================================================================== s008: the generic title board, framed wider
// s008: the generic title board, pulled back so the extruded title and its pin fit the frame
OPEN.ch01_s008 = (K, i, s) => {
  if (s.type !== 'title') return null;
  const a = K.R.title(i, s);
  if (!a || !a.frame) return a;
  a.frame = { ...a.frame, k: a.frame.k * .74 };
  return a;
};

// only for this video: scene ids repeat across videos
const ONLY = 'ai-startups';
for (const id of Object.keys(OPEN)) { const f = OPEN[id]; OPEN[id] = (K, i, s) => (K.meta.video === ONLY ? f(K, i, s) : null); }
export default OPEN;

// Hand designs for ai-startups ch10 "Who pays for all of this?" (Isometric Dossier look), written 9 Dec 2026 to replace
// every generic stock / text-card scene in the chapter (sync QA: 66% generic runtime, 9 of 20 key terms shown).
// Each act is a small world that builds on the narration's words: a prop lands as its name is spoken, a pin names it,
// routes show where the money goes. Scene by scene:
//   s002+s003   who funds the funds: venture funds -> Cursor, Character.AI; behind them pension funds, endowments, institutions
//   s004+s005   payer 2, Big Tech: four towers rise on their four names, then their capex bars (chart JSON, source chip)
//   s007..s009  paid from other, very profitable businesses; you own a piece through an index fund; the build keeps speeding up
//   s012..s014  the chain: data-center capacity -> labs -> apps -> you; it only pays off at the end of the chain
//   s016+s017   payer 3, everyone who buys AI (businesses buying it for staff); returns: mixed
//   s019+s020   the study's caveats; spending on AI is not making money from AI
//   s021..s024  stress test; scenario 1, demand keeps compounding; like the early years of cloud computing
//   s025+s026   sentiment can flip fast: a small DeepSeek chip lands next to the NVIDIA tower
//   s028        whole stack overbuilt? an empty hall
//   s029..s031  scenario 2: prices competed away, customers walk to the cheapest, long contracts
//   s032+s033   scenario 3: a stall, buyers slow spending, venture-funded apps run short, commitments heavy
//   s034        the three scenarios on one signpost
// No numbers are drawn except ones the narration speaks in that scene; scenario acts carry the ILLUSTRATIVE stamp.
import { kit, dressUp } from './numbers.js';

// ---------------------------------------------------------------------------------------------------- the tableau builder
// cfg.items: [{w: [sceneOffset, 'word', n?] | null, fb: seconds after that scene's start if the word is missing,
//              x, y, z?, draw(I, t, ta), mode?: 'drop'|'rise', pin?: {lines, up, dir, len, pz, note, dot, num}}]
// cfg.routes: [{w, fb, pts: [[x,y,z],...], coins?: n, dash?}]   cfg.notes: [{w, fb, at: [x,y,z], note, r}]
// cfg.hdr: {title, sub, w?, fb?}   cfg.stamp: 'ILLUSTRATIVE' | null   cfg.shots: [{w, fb, f: frame}]
function tableau(K, i, s, cfg) {
  const { U, P, seg, eio, ev } = K, k = kit(K);
  const span = cfg.span || 1;
  for (let j = 1; j < span; j++) if (!K.S[i + j]) throw new Error('span past chapter end');
  const when = (w, fb = 0) => {
    if (!w) return K.t0s(i) + fb;
    const [off, word, n] = w; return k.at(i + off, word, K.t0s(i + off) + fb, n || 0);
  };
  const items = (cfg.items || []).map(it => ({ ...it, ta: when(it.w, it.fb ?? 0) }));
  const routes = (cfg.routes || []).map(r => ({ ...r, ta: when(r.w, r.fb ?? 0) }));
  const notes = (cfg.notes || []).map(n => ({ ...n, ta: when(n.w, n.fb ?? 0) }));
  const t0 = K.t0s(i), tH = cfg.hdr ? when(cfg.hdr.w, cfg.hdr.fb ?? .2) : null;
  items.forEach((it, j) => ev(it.ta - .02, it.sound || (it.mode === 'rise' ? 'servo' : 'block'), { gain: it.gain ?? .55, up: 1 }));
  routes.forEach(r => { ev(r.ta, 'pen', { d: .5, gain: .5 }); if (r.coins) ev(r.ta + .4, 'coin', { gain: .55 }); });
  notes.forEach(n => ev(n.ta, 'pencil', { d: .6, gain: .6 }));
  if (tH != null) ev(tH, 'paper', { gain: .6 });
  const W = cfg.board.w, D = cfg.board.d;
  const shots = (cfg.shots || []).map(sh => [when(sh.w, sh.fb ?? 0), sh.f, sh.ease]);
  return dressUp({
    span,
    board: cfg.board,
    frame: cfg.frame || { x: W / 2, y: D / 2, z: 1.5, k: K.kFit(W + 4, D + 4) },
    motion: cfg.motion || 'zoom_in', drift: cfg.drift ?? .5,
    dark: cfg.dark,
    shots: shots.length ? shots : undefined,
    world(iso, t) {
      for (const r of routes) {
        const a = seg(t, r.ta - .1, r.ta + (r.d || .9)); if (a <= 0) continue;
        P.route(iso, r.pts, a, { off: -t * 22, dash: r.dash, layer: iso.L0 + 6 });
        for (let c = 0; c < (r.coins || 0); c++) {        // coins travel the route on a loop once it is drawn
          const f = ((t - r.ta - .5) * .45 + c / r.coins) % 1; if (t < r.ta + .5 || f < 0) continue;
          const p = P.polyAt(r.pts, eio(f)).p; P.coin(iso, p[0], p[1], p[2] + .35, { c: r.coinC });
        }
      }
      for (const it of items) {
        if (it.until != null && t > when(it.until, 99)) continue;
        P.put(iso, t, it.ta, it.x, it.y, it.z || 0, I => it.draw(I, t, it.ta), { mode: it.mode, d: it.d, rot: it.rot, s: it.s });
      }
      if (cfg.world) cfg.world(iso, t, when);
    },
    overlay(g, iso, t) {
      if (cfg.hdr) k.hdr(g, t, tH, { title: cfg.hdr.title, sub: cfg.hdr.sub, source: cfg.hdr.source, maxW: cfg.hdr.maxW || 640 });
      for (const it of items) {
        if (!it.pin) continue;
        const p = it.pin, [ax, ay] = iso.L(it.x + (p.dx || 0), it.y + (p.dy || 0), (it.z || 0) + (p.pz ?? 3));
        const ta = it.ta + (p.delay ?? .25);
        U.pinAt(g, ax, ay, { a: seg(t, ta, ta + .6), up: p.up ?? 90, dir: p.dir ?? 1, len: p.len ?? 36, lines: p.lines, ts: p.ts || 22, note: p.note && t > ta + .6 ? p.note : null, noteSize: 24, num: p.num, ns: p.ns || 56, dot: p.dot });
      }
      for (const n of notes) {
        const [cx, cy] = iso.L(...n.at);
        U.pencilNote(g, t, n.ta, { cx, cy, r: n.r || 70, note: n.note, nx: cx + (n.nx ?? 120), ny: cy + (n.ny ?? -110) });
      }
      if (cfg.stamp) { const ts = when(cfg.stampW, cfg.stampFb ?? .8); U.stamp(g, cfg.stampX ?? 1500, cfg.stampY ?? 170, cfg.stamp, seg(t, ts, ts + .4)); }
      if (cfg.overlay) cfg.overlay(g, iso, t, when);
    },
  }, cfg.pad || {});
}

// small props built from the toolkit
const deskFig = (K, t, ta, o = {}) => I => { K.P.desk(I, { c: o.c }); K.P.figure(I, 0, 1.7, 0, { body: o.body || K.HUE.stone, t, face: -1 }); };
const priceTag = (K, h, c) => I => { I.box(-.9, -.3, 0, 1.8, .6, h, K.T3(c)); I.box(-.25, -.31, h - .5, .5, .02, .3, K.T3('#F4EFE4')); };

// ---------------------------------------------------------------------------------------------------- designs
const DESIGNS = {
  // ======================================== s002+s003 who funds the funds
  ch10_s002(K, i, s) {
    const { P, HUE } = K, s3 = K.S[i + 1];
    if (!/pension/.test(s3.text) || !/Cursor/.test(s.text)) throw new Error('order');
    const F = [11, 8];
    return tableau(K, i, s, {
      span: 2, board: { w: 22, d: 16, hue: 'kept', name: 'WHO PAYS · 1' },
      frame: { x: 11, y: 10, z: 1.5, k: 30, sy: 40 },
      shots: [{ w: [1, 'behind'], fb: .1, f: { x: 11, y: 8, z: 2, k: 25, sy: 50 } }],
      hdr: { title: 'Payer 1: venture capital', fb: .1 },
      items: [
        { w: null, fb: .15, x: F[0], y: F[1], draw: I => P.bank(I, { c: 'kept', w: 5.4 }), pin: { lines: ['VENTURE FUNDS'], up: 70, dir: 1, pz: 4.4 } },
        { w: [0, 'cursor'], fb: 1.5, x: 4, y: 13.2, draw: I => P.desk(I, { c: HUE.hero }), pin: { lines: ['CURSOR'], up: 60, dir: -1, pz: 2.5 } },
        { w: [0, 'character.ai'], fb: 2.2, x: 18, y: 13.4, draw: I => { I.box(-1.5, -1.5, 0, 3, 3, .5, K.T3(HUE.hero)); I.push(0, 0, .5); P.phone(I, { h: 3 }); I.pop(); }, pin: { lines: ['CHARACTER.AI'], up: 60, dir: 1, pz: 3.8 } },
        { w: [1, 'pension'], fb: 1.2, x: 3.4, y: 2.2, draw: I => P.tower(I, { c: 'stone', h: 6, w: 2.6, d: 2.6, seed: 3 }), pin: { lines: ['PENSION FUNDS'], up: 50, dir: -1, pz: 6.5 } },
        { w: [1, 'endowments'], fb: 2.6, x: 11, y: 1.8, draw: I => P.bank(I, { c: 'stone', w: 4.2, d: 3 }), pin: { lines: ['UNIVERSITY', 'ENDOWMENTS'], up: 50, dir: 1, pz: 4.2 } },
        { w: [1, 'institutions'], fb: 3.8, x: 18.6, y: 2.2, draw: I => P.tower(I, { c: 'stone', h: 7.5, w: 2.6, d: 2.6, seed: 8 }), pin: { lines: ['OTHER BIG', 'INSTITUTIONS'], up: 50, dir: 1, pz: 8 } },
      ],
      routes: [
        { w: [0, 'money'], fb: 2.5, pts: [[F[0] - 1.5, F[1] + 2, .05], [6, 11.5, .05], [5, 12.2, .05]], coins: 3 },
        { w: [0, 'money'], fb: 2.7, pts: [[F[0] + 1.5, F[1] + 2, .05], [16, 11.5, .05], [17, 12.2, .05]], coins: 3 },
        { w: [1, 'stand'], fb: .8, pts: [[3.4, 3.8, .05], [3.4, 8, .05], [F[0] - 2.8, F[1], .05]], coins: 2 },
        { w: [1, 'endowments'], fb: 2.8, pts: [[11, 3.4, .05], [11, F[1] - 1.9, .05]], coins: 2 },
        { w: [1, 'institutions'], fb: 4, pts: [[18.6, 3.8, .05], [18.6, 8, .05], [F[0] + 2.8, F[1], .05]], coins: 2 },
      ],
      notes: [{ w: [0, 'lose'], fb: 3.5, at: [18, 13.4, 1.8], note: 'alive while losing money', r: 70, nx: -420, ny: -10 }],
    });
  },

  // ======================================== s004+s005 payer 2, Big Tech: four towers on four names, then their capex bars
  ch10_s004(K, i, s) {
    const { U, seg } = K, s5 = K.S[i + 1], ch = s5 && s5.chart;
    if (!ch || ch.y.length !== 2 || !/capital/i.test(ch.title)) throw new Error('data');
    const names = ['microsoft', 'alphabet', 'amazon', 'meta'], X = [2.5, 6.5, 10.5, 14.5], BX = [20.5, 25], SC = 8 / Math.max(...ch.y);
    const tB = [K.wtry(i + 1, "2025's") ?? K.t0s(i + 1) + 6, K.wtry(i + 1, 'seven') ?? K.t0s(i + 1) + 1.2];
    const tA = K.wtry(i + 1, 'seventy-seven') ?? K.t0s(i + 1) + 5;
    tB.forEach(tb => K.ev(tb - .1, 'servo', { gain: .6, up: 1 }));
    return tableau(K, i, s, {
      span: 2, board: { w: 28, d: 9, hue: 'stone', name: 'WHO PAYS · 2' },
      frame: { x: 9, y: 4.5, z: 1, k: 32, sy: -40, sx: -40 },
      shots: [{ w: [1, 'together'], fb: .1, f: { x: 17, y: 4.5, z: 1.5, k: 27, sy: -40, sx: 0 } }],
      hdr: { title: 'Payer 2: Big Tech', fb: .1 },
      items: names.map((n, j) => ({ w: [0, n], fb: 1.4 + j * .6, mode: 'rise', d: .4, x: X[j], y: 4.5, draw: I => K.P.tower(I, { c: 'stone', h: 5 + j % 2 * 1.2, w: 2.6, d: 2.6, seed: j * 5 }), pin: { lines: [n.toUpperCase()], up: 30 + j % 2 * 40, dir: j < 2 ? -1 : 1, len: 24, pz: 5.6 + j % 2 * 1.2, delay: .05 } })),
      world(iso, t) {
        BX.forEach((x, j) => { const r = K.P.rising(t, tB[j] - .2, .6); if (r) iso.box(x - 1.5, 3, 0, 3, 3, ch.y[j] * SC * r.sz, K.T3(j === ch.highlight ? K.HUE.cost : K.pale('cost', .45))); });
      },
      overlay(g, iso, t) {
        BX.forEach((x, j) => {
          const [ax, ay] = iso.L(x, 4.5, ch.y[j] * SC);
          U.pinAt(g, ax, ay, { a: seg(t, tB[j] + .3, tB[j] + .9), up: 50, dir: j ? 1 : -1, len: 30, lines: [String(ch.x[j]).toUpperCase()], ts: 22, num: K.fmt(ch.y[j], ch.unit), ns: j ? 60 : 46, note: j && t > tA ? (ch.annotations?.[0]?.[1] || null) : null, noteSize: 30 });
        });
        if (t > tB[1]) { const [sx, sy] = iso.L(22.7, 7.5, 0); U.srcChip(g, sx, sy + 30, s5.source, seg(t, tB[1] + .5, tB[1] + 1)); }
        const [hx, hy] = iso.L(22.7, 1, 9.5); K.U.chipTag(g, ch.title.toUpperCase() + ' · ALL FOUR', hx + 120, hy - 150, { p: seg(t, tB[1] - .3, tB[1] + .2), size: 20, align: 'center' });
      },
    });
  },

  // ======================================== s007..s009 other profitable businesses pay; index fund; pace not slowing
  ch10_s007(K, i, s) {
    const { P, HUE } = K, s8 = K.S[i + 1], s9 = K.S[i + 2];
    if (!/index fund/.test(s8.text) || !/pace/.test(s9.text)) throw new Error('order');
    const t9 = K.t0s(i + 2), t10 = K.t1s(i + 2), RK = 12, accel = K.accel(RK, t9 + .3, t10 - .3);
    K.use('dataHall');
    return tableau(K, i, s, {
      span: 3, board: { w: 24, d: 15, hue: 'stone', name: 'WHO PAYS · 2' },
      frame: { x: 12, y: 7.5, z: 1.5, k: 27, sy: 50 },
      shots: [{ w: [1, 'index'], fb: .1, f: { x: 6, y: 11, z: 1.5, k: 34, sy: 30 } }, { w: [2, 'pace'], fb: .1, f: { x: 15, y: 6, z: 1.5, k: 30, sy: 40 } }],
      hdr: { title: 'Funded by other, very profitable businesses', fb: .1, maxW: 700 },
      items: [
        { w: null, fb: .3, x: 4, y: 3.5, draw: I => P.factory(I, { w: 5 }), pin: { lines: ['OTHER, VERY', 'PROFITABLE BUSINESSES'], up: 20, dir: -1, len: 60, pz: 1.5, dx: -2.4, dy: 1.5 } },
        { w: [0, 'profitable'], fb: 1.5, x: 4, y: 8.5, draw: I => P.cashBrick(I, {}) },
        { w: [0, 'businesses'], fb: 2, x: 4, y: 9.8, draw: I => P.cashBrick(I, {}) },
        { w: [0, 'afford'], fb: .8, x: 16, y: 5, draw: I => P.dataHall(I, { w: 10, d: 7, cut: .85, t: 0 }), pin: { lines: ['THE BET: DATA CENTERS', 'AND CHIPS'], up: 40, dir: 1, len: 50, pz: 2.6, dx: 4.5, dy: 3 } },
        { w: [1, 'own', 0], fb: .5, x: 4.5, y: 13, draw: I => { P.figure(I, 0, 0, 0, { body: HUE.hero, face: 1 }); I.push(1.2, 0, 0); P.phone(I, { h: 1.6 }); I.pop(); }, pin: { lines: ['YOU, VIA AN', 'INDEX FUND'], up: 60, dir: -1, pz: 2.6 } },
      ],
      routes: [
        { w: [0, 'afford'], fb: .9, pts: [[6.5, 9, .05], [10.5, 9, .05], [10.5, 6, .05], [11, 6, .05]], coins: 3 },
        { w: [1, 'piece'], fb: 1.5, pts: [[6, 13, .05], [13, 13, .05], [13, 9, .05]], dash: [3, 7] },
      ],
      world(iso, t) {
        for (let r = 0; r < RK; r++) {                     // s009: racks keep arriving, faster and faster
          const st = P.landing(t, accel[r], { H: 5, fall: .25 }); if (!st) continue;
          iso.push(12.5 + (r % 6) * 1.35, 3.2 + Math.floor(r / 6) * 2.4, st.dz, 0, .8, st.sz); P.rack(iso, { h: 2.2 }); iso.pop();
        }
      },
      overlay(g, iso, t, when) {
        const tq = when([2, 'third'], 2); const [ax, ay] = iso.L(19.5, 3.5, 2.4);
        K.U.pinAt(g, ax, ay, { a: K.seg(t, tq, tq + .6), up: 170, dir: 1, len: 36, lines: ['Q3 2026', 'THE PACE HASN\'T SLOWED'], ts: 22 });
      },
    });
  },

  // ======================================== s012..s014 the chain: capacity -> labs -> apps -> you
  ch10_s012(K, i, s) {
    const { P, HUE } = K, s13 = K.S[i + 1], s14 = K.S[i + 2];
    if (!/labs rent/.test(s13.text) || !/chain/.test(s14.text)) throw new Error('order');
    K.use('dataHall');
    const Y = 6;
    return tableau(K, i, s, {
      span: 3, board: { w: 30, d: 11, hue: 'compute', name: 'THE CHAIN' },
      frame: { x: 15, y: 5.5, z: 1.5, k: 24, sy: 60 },
      hdr: { title: 'Someone has to rent it', fb: .1 },
      items: [
        { w: [0, 'capacity'], fb: 3.5, x: 4.5, y: Y, draw: I => P.dataHall(I, { w: 7, d: 6 }), pin: { lines: ['DATA-CENTER', 'CAPACITY'], up: 60, dir: -1, pz: 3 } },
        { w: [1, 'labs', 0], fb: .1, x: 13, y: Y, draw: I => P.neural(I, {}), pin: { lines: ['THE LABS'], up: 60, dir: 1, pz: 3.5 } },
        { w: [1, 'apps', 0], fb: 1.8, x: 20, y: Y, draw: I => P.phone(I, { h: 3.2 }), pin: { lines: ['THE APPS'], up: 50, dir: 1, pz: 3.4 } },
        { w: [1, 'you'], fb: 3.6, x: 26.5, y: Y, draw: (I, t) => P.figure(I, 0, 0, 0, { body: HUE.hero, t, face: -1 }), pin: { lines: ['YOU'], up: 50, dir: 1, pz: 2.6 } },
      ],
      routes: [
        { w: [0, 'rent'], fb: 5, pts: [[8.3, Y, .05], [11.2, Y, .05]], coins: 2 },
        { w: [1, 'pass', 0], fb: 1, pts: [[14.8, Y, .05], [18.8, Y, .05]], coins: 2 },
        { w: [1, 'pass', 1], fb: 2.6, pts: [[21.2, Y, .05], [25.6, Y, .05]], coins: 2 },
      ],
      notes: [{ w: [2, 'end'], fb: 1.6, at: [26.5, Y, 1.2], note: 'pays off only if this end pays enough', r: 70, nx: -380, ny: -150 }],
      overlay(g, iso, t, when) {
        const lab = (x, label, w) => { const ta = when(w, 0); const [ax, ay] = iso.L(x, Y + 1.8, .1); K.U.chipTag(g, label, ax, ay, { p: K.seg(t, ta + .3, ta + .8), size: 20, align: 'center' }); };
        lab(9.75, 'RENT', [0, 'rent']); lab(16.8, 'COST', [1, 'pass', 0]); lab(23.4, 'COST', [1, 'pass', 1]);
      },
    });
  },

  // ======================================== s016+s017 payer 3: everyone who buys AI; returns mixed
  ch10_s016(K, i, s) {
    const { P, HUE } = K, s17 = K.S[i + 1];
    if (!/mixed/.test(s17.text)) throw new Error('order');
    const D = [[4, 4], [10, 4], [16, 4], [4, 10.5], [10, 10.5], [16, 10.5]];
    return tableau(K, i, s, {
      span: 2, board: { w: 20, d: 15, hue: 'stone', name: 'WHO PAYS · 3' },
      frame: { x: 10, y: 7.5, z: 1.5, k: 28, sy: 50 },
      hdr: { title: 'Payer 3: everyone who buys AI', fb: .1 },
      items: [
        ...D.map(([x, y], j) => ({ w: [0, j < 3 ? 'businesses' : 'staff'], fb: 2 + j * .3, x, y, draw: (I, t) => deskFig(K, t, 0, { c: HUE.model })(I), ...(j === 0 ? { pin: { lines: ['BUSINESSES BUYING AI', 'FOR THEIR STAFF'], up: 90, dir: -1, pz: 3 } } : {}) })),
        { w: [1, 'mixed'], fb: 2, x: 10, y: 7.2, z: 0, draw: I => { I.box(-.6, -.6, 0, 1.2, 1.2, .2, K.T3(HUE.stone)); }, pin: { lines: ['RETURNS'], note: 'the evidence is mixed', up: 210, dir: 1, pz: .3, ts: 24 } },
      ],
      world(iso, t, when) {                               // mixed: a coin over two desks, a question over the rest
        const tm = when([1, 'mixed'], 2);
        D.forEach(([x, y], j) => { if ((j === 1 || j === 5) && t > tm + .2 + j * .12) P.coin(iso, x, y, 3.6 + .2 * Math.sin(t * 3 + j), {}); });
      },
      overlay(g, iso, t, when) {
        const tm = when([1, 'mixed'], 2);
        D.forEach(([x, y], j) => {
          const a = K.seg(t, tm + .2 + j * .12, tm + .6 + j * .12); if (a <= 0 || j === 1 || j === 5) return;
          const [qx, qy] = iso.L(x, y, 3.6); g.save(); g.globalAlpha *= a; K.U.text(g, '?', qx, qy, { size: 54, weight: 700, align: 'center' }); g.restore();
        });
      },
    });
  },

  // ======================================== s019+s020 study caveats; spending != making money
  ch10_s019(K, i, s) {
    const { P, HUE } = K, s20 = K.S[i + 1];
    if (!/not the same/.test(s20.text)) throw new Error('order');
    return tableau(K, i, s, {
      span: 2, board: { w: 20, d: 10, hue: 'stone', name: '' },
      frame: { x: 10, y: 5, z: 2, k: 31, sy: 50 },
      stamp: 'ILLUSTRATIVE', stampW: [1, 'spending'], stampFb: 1,
      items: [
        { w: null, fb: .1, x: 3.5, y: 5, draw: I => P.books(I, { n: 3 }), pin: { lines: ['MIT REPORT, 2025'], note: 'has critics · before the latest models', up: 120, dir: 1, pz: 1.4 } },
        { w: [1, 'spending'], fb: 1.2, mode: 'rise', d: .7, x: 10.5, y: 5, draw: I => { for (let r = 0; r < 3; r++) for (let c = 0; c < 2; c++) { I.push(-1 + c * 2, 0, r * 1.25); P.crate(I, { c: HUE.cost }); I.pop(); } }, pin: { lines: ['SPENDING ON AI'], up: 50, dir: -1, pz: 4.2 } },
        { w: [1, 'making'], fb: 2.8, x: 16.5, y: 5, draw: I => P.coinStack(I, { n: 3 }), pin: { lines: ['MAKING MONEY', 'FROM AI'], up: 80, dir: 1, pz: .9 } },
      ],
      overlay(g, iso, t, when) {
        const ta = when([1, 'same'], 3.5), [x, y] = iso.L(13.6, 5, 1.2);
        const a = K.seg(t, ta, ta + .3); if (a <= 0) return;
        g.save(); g.globalAlpha *= a; K.U.text(g, '≠', x, y, { size: 110, weight: 700, align: 'center' }); g.restore();
      },
    });
  },

  // ======================================== s021..s024 stress test; scenario 1 compounding; like early cloud computing
  ch10_s021(K, i, s) {
    const { P, HUE } = K, S = K.S;
    if (!/Scenario one/.test(S[i + 1].text) || !/cloud computing/.test(S[i + 3].text)) throw new Error('order');
    K.use('rack');
    const t22 = K.t0s(i + 1), RK = 10, fill = K.accel(RK, (K.wtry(i + 1, 'fill') ?? t22 + 5) - .4, (K.wtry(i + 1, 'fill') ?? t22 + 5) + 2.2, .7);
    return tableau(K, i, s, {
      span: 4, board: { w: 26, d: 14, hue: 'kept', name: 'SCENARIO 1' },
      frame: { x: 13, y: 7, z: 1.5, k: 26, sy: 50 },
      shots: [{ w: [3, 'cloud'], fb: 3, f: { x: 21, y: 6, z: 2.5, k: 30, sy: 50 } }],
      hdr: { title: 'Stress test', sub: 'illustrations, not forecasts', fb: .1 },
      stamp: 'ILLUSTRATIVE', stampW: [0, 'illustrations'], stampFb: 3,
      items: [
        { w: [1, 'compounding'], fb: 1.5, mode: 'rise', x: 4.5, y: 10.5, draw: I => { I.box(-2.4, -2.4, 0, 4.8, 4.8, .3, K.T3(HUE.kept)); }, pin: { lines: ['1 · DEMAND KEEPS', 'COMPOUNDING'], up: 40, dir: -1, pz: .4, dy: 2.4 } },
        { w: [1, 'usage'], fb: 2.5, x: 4.5, y: 10.5, z: .3, draw: I => P.coinStack(I, { n: 5 }) },
        { w: [2, 'survive'], fb: 1.2, mode: 'rise', x: 19, y: 10, draw: I => P.tower(I, { c: 'hero', h: 6, w: 2.6, d: 2.6 }), pin: { lines: ['APPS THAT SURVIVE'], note: 'own more of their models', up: 40, dir: 1, pz: 6.5 } },
        { w: [2, 'models'], fb: 3.5, x: 19, y: 13, draw: I => P.neural(I, { layers: 2 }) },
        { w: [3, 'cloud'], fb: 4, x: 22.5, y: 3.5, z: 5, draw: I => P.cloud(I, {}), pin: { lines: ['LIKE THE EARLY YEARS', 'OF CLOUD COMPUTING'], up: 60, dir: 1, pz: 1.5 } },
      ],
      world(iso, t) {
        for (let r = 0; r < RK; r++) {                     // "the labs fill their data centers"
          const st = P.landing(t, fill[r], { H: 5, fall: .25 }); if (!st) continue;
          iso.push(9.5 + (r % 5) * 1.5, 3 + Math.floor(r / 5) * 2.6, st.dz, 0, .85, st.sz); P.rack(iso, { h: 2.4 }); iso.pop();
        }
      },
      overlay(g, iso, t, when) {
        const tf = when([1, 'fill'], 5), [ax, ay] = iso.L(12.5, 3, 2.6);
        K.U.pinAt(g, ax, ay, { a: K.seg(t, tf, tf + .6), up: 60, dir: 1, len: 36, lines: ['LABS FILL THEIR', 'DATA CENTERS'], ts: 22 });
      },
    });
  },

  // ======================================== s025+s026 sentiment can flip fast: DeepSeek next to NVIDIA
  ch10_s025(K, i, s) {
    const { P, HUE } = K, s26 = K.S[i + 1];
    if (!/DeepSeek/.test(s26.text)) throw new Error('order');
    return tableau(K, i, s, {
      span: 2, board: { w: 22, d: 12, hue: 'stone', name: 'JANUARY 2025' },
      frame: { x: 11, y: 6, z: 2, k: 28, sy: 60 },
      hdr: { title: 'Sentiment can flip fast', sub: 'January 2025', fb: .1 },
      items: [
        { w: null, fb: .2, mode: 'rise', x: 6, y: 6, draw: I => { P.tower(I, { c: 'compute', h: 6.5, w: 4, d: 4 }); I.push(0, 0, 7); P.chip(I, {}); I.pop(); }, pin: { lines: ['NVIDIA'], up: 30, dir: -1, len: 60, pz: 7.6 } },
        { w: [1, 'deepseek'], fb: 2.5, x: 17, y: 7, draw: I => { I.box(-1.4, -1.4, 0, 2.8, 2.8, .3, K.T3(HUE.hero)); I.push(0, 0, .3); P.chip(I, {}); I.pop(); }, pin: { lines: ['DEEPSEEK', 'CHINESE STARTUP'], up: 80, dir: 1, pz: 1 } },
      ],
      notes: [{ w: [1, 'fraction'], fb: 5.5, at: [17, 7, .6], note: 'claimed: a fraction of the usual cost', r: 60, nx: 60, ny: -170 }],
    });
  },

  // ======================================== s028 whole stack overbuilt?
  ch10_s028(K, i, s) {
    const { P, HUE } = K;
    K.use('rack');
    const t0 = K.t0s(i);
    return tableau(K, i, s, {
      board: { w: 18, d: 12, hue: 'compute', name: '' },
      frame: { x: 9, y: 6, z: 1, k: 32, sy: 50 },
      items: [{ w: [0, 'overbuilt'], fb: 2, x: 9, y: 2, z: 0, draw: I => I.box(-.1, -.1, 0, .2, .2, .01, K.T3(HUE.stone)), pin: { lines: ['THE WHOLE STACK', 'OVERBUILT?'], up: 70, dir: 1, pz: 3, ts: 24 } }],
      world(iso, t) {
        for (let r = 0; r < 12; r++) {                     // rows of racks, most of them dark
          const x = 2.5 + (r % 6) * 2.3, y = 3.5 + Math.floor(r / 6) * 4;
          iso.push(x, y, 0, 0, .9); P.rack(iso, { h: 2.4, c: r % 5 ? HUE.stone : HUE.compute }); iso.pop();
        }
      },
      desat: t => K.seg(t, t0 + .8, t0 + 1.8) * .7,
    });
  },

  // ======================================== s029..s031 scenario 2: prices competed away
  ch10_s029(K, i, s) {
    const { P, HUE, seg, eio } = K, S = K.S;
    if (!/cheapest/.test(S[i + 1].text) || !/contracts/.test(S[i + 2].text)) throw new Error('order');
    const X = [4, 10, 16], tC = K.wtry(i + 1, 'cheaper') ?? K.t0s(i + 1) + .4, tS = K.wtry(i + 1, 'switch') ?? K.t0s(i + 1) + 3;
    const H = t => [4, 3, 1.6].map((h, j) => h - (j > 0 ? seg(t, tC + j * .5, tC + j * .5 + .8) * (j === 2 ? 1.2 : .7) : 0));
    return tableau(K, i, s, {
      span: 3, board: { w: 22, d: 16, hue: 'loss', name: 'SCENARIO 2' },
      frame: { x: 11, y: 8, z: 1.5, k: 26, sy: 50 },
      hdr: { title: 'Scenario 2: prices competed away', fb: .1 },
      stamp: 'ILLUSTRATIVE', stampFb: 1.5,
      items: [
        ...X.map((x, j) => ({ w: [0, 'commodity'], fb: 2.5 + j * .2, x, y: 5, draw: I => P.neural(I, { layers: 2 }), ...(j === 0 ? { pin: { lines: ['MODELS BECOME', 'A COMMODITY'], up: 90, dir: -1, pz: 3 } } : {}) })),
        { w: [1, 'chip'], fb: 6, x: 19.5, y: 2.5, draw: I => P.chip(I, {}), pin: { lines: ['ONLY THE CHIP LAYER', 'EARNS MUCH'], up: 60, dir: 1, pz: .6 } },
        { w: [2, 'contracts'], fb: 2, x: 11, y: 13.5, draw: I => { I.box(-6, -.8, 0, 12, 1.6, .25, K.T3(HUE.cost)); for (let q = 0; q < 6; q++) I.box(-5.6 + q * 2, -.6, .25, 1.6, 1.2, .04, K.T3('#F4EFE4')); }, pin: { lines: ['LONG COMPUTE CONTRACTS'], note: 'while prices fall', up: 60, dir: 1, pz: .3 } },
      ],
      world(iso, t) {
        const hs = H(t);
        X.forEach((x, j) => { if (t > tC - .6) { iso.push(x + 2.2, 5.5, 0); priceTag(K, hs[j], j === 2 ? HUE.kept : HUE.stone)(iso); iso.pop(); } });
        for (let f = 0; f < 5; f++) {                      // customers walk to whatever is cheapest
          const a = eio(seg(t, tS + f * .2, tS + f * .2 + 1.6)), x0 = 3 + f * 1.4, x = x0 + (15.5 + (f % 3) * .8 - x0) * a;
          P.figure(iso, x, 9 + (f % 2) * .9, 0, { body: f % 2 ? HUE.stone : '#4E5560', t, face: 1, walk: a > 0 && a < 1 });
        }
      },
      overlay(g, iso, t) {
        const [ax, ay] = iso.L(18.2, 5.5, 1.8);
        K.U.pinAt(g, ax, ay, { a: seg(t, tS + .3, tS + .9), up: 140, dir: 1, len: 30, lines: ['CHEAPEST'], ts: 22 });
      },
    });
  },

  // ======================================== s032+s033 scenario 3: a stall
  ch10_s032(K, i, s) {
    const { P, HUE, seg } = K, s33 = K.S[i + 1];
    if (!/run short/.test(s33.text)) throw new Error('order');
    const tShort = K.wtry(i + 1, 'short') ?? K.t0s(i + 1) + 2;
    return tableau(K, i, s, {
      span: 2, board: { w: 24, d: 13, hue: 'stone', name: 'SCENARIO 3' },
      frame: { x: 12, y: 6.5, z: 1.5, k: 27, sy: 50 },
      hdr: { title: 'Scenario 3: a stall', fb: .1 },
      stamp: 'ILLUSTRATIVE', stampFb: 1.5,
      items: [
        { w: [0, 'buyers'], fb: 1.8, x: 4, y: 6.5, draw: (I, t) => deskFig(K, t, 0, { c: HUE.model })(I), pin: { lines: ['CORPORATE BUYERS'], note: 'slow their spending', up: 80, dir: -1, pz: 3 } },
        { w: [1, 'venture'], fb: .6, x: 12, y: 3.5, draw: I => P.phone(I, { h: 2.8 }), pin: { lines: ['APPS FUNDED BY', 'VENTURE MONEY'], up: 60, dir: 1, pz: 3 } },
        { w: [1, 'commitments'], fb: 3, x: 19.5, y: 7, mode: 'drop', draw: I => { I.box(-2.5, -2, 0, 5, 4, 2.2, K.T3(HUE.cost)); }, gain: .9, sound: 'thud', pin: { lines: ['DATA-CENTER', 'COMMITMENTS'], note: 'start to look heavy', up: 50, dir: 1, pz: 2.4 } },
      ],
      routes: [{ w: [0, 'buyers'], fb: 2.2, pts: [[6.5, 6.5, .05], [12, 6.5, .05], [12, 4.8, .05]], dash: [3, 9] }],
      world(iso, t, when) {
        const tSlow = when([0, 'slow'], 4);
        const f = 1 - seg(t, tShort - .2, tShort + 1.4);   // the app's cash runs short first
        iso.push(14, 3.5, 0); P.coinStack(iso, { n: 7, f: t < tSlow ? 1 : Math.max(.15, f) }); iso.pop();
      },
    });
  },

  // ======================================== s034 the three scenarios on one signpost
  ch10_s034(K, i, s) {
    const { P, HUE } = K;
    const lab = ['COMPOUNDING', 'COMMODITIZATION', 'STALL'];
    return tableau(K, i, s, {
      board: { w: 14, d: 12, hue: 'hero', name: 'WHICH SCENARIO?' },
      frame: { x: 7, y: 6, z: 3.5, k: 34, sy: 110 },
      stamp: 'ILLUSTRATIVE', stampFb: .6,
      items: [
        { w: null, fb: .1, mode: 'rise', x: 7, y: 5, draw: I => P.signpost(I, { n: 3 }) },
        { w: [0, 'own'], fb: 3.5, x: 4, y: 9.5, draw: (I, t) => P.figure(I, 0, 0, 0, { body: HUE.hero, t, face: 1 }), pin: { lines: ['IF YOU OWN ANYTHING', 'TIED TO AI'], up: -70, dir: -1, pz: .2 } },
      ],
      overlay(g, iso, t) {
        const t0 = K.t0s(i);
        lab.forEach((l, j) => {
          const z = 4.55 - j * 1.1, dir = j % 2 ? -1 : 1, [ax, ay] = iso.L(7 + dir * 1.4, 5, z);
          K.U.chipTag(g, l, ax + dir * 150, ay - 10, { p: K.seg(t, t0 + .4 + j * .35, t0 + .9 + j * .35), size: 22, align: dir > 0 ? 'left' : 'right' });
        });
      },
    });
  },
};

const ONLY = 'ai-startups';
for (const id of Object.keys(DESIGNS)) { const f = DESIGNS[id]; DESIGNS[id] = (K, i, s) => (K.meta.video === ONLY ? f(K, i, s) : null); }
export default DESIGNS;

// Hand-designed scenes for the crisis section (ch07 resignation + rebound, ch08 valuation / deposition / filing, ch09 key-person risk).
// See DESIGN-API.md. Every number and claim on screen comes from the scene's own text / stat / quote / source / prompt.
// No figures of real people: nameplates and text only.

// ---------------------------------------------------------------- shared helpers
const PI = Math.PI;
function typed(K, g, str, x, y, t, tA, tB, o = {}) {
  const n = Math.round(str.length * K.clamp((t - tA) / Math.max(.01, tB - tA)));
  if (n <= 0) return;
  K.text(g, str.slice(0, n), x, y, o);
}
function sheet(K, g, w, h, { fill = K.C.card, shadow = K.C.cobalt, lw = 6 } = {}) {
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.fillRect(-w / 2 + 14, -h / 2 + 14, w, h); g.restore();
  g.fillStyle = fill; g.fillRect(-w / 2, -h / 2, w, h); g.strokeStyle = K.C.navy; g.lineWidth = lw; g.strokeRect(-w / 2, -h / 2, w, h);
}
// big block arrow, dir 1 = down, -1 = up; grows from its tail
function arrow(K, g, cx, cy, len, dir, fill, p) {
  if (p <= 0) return;
  const hl = 120, L = Math.max(hl + 10, len * K.eo(p)), sw = 42, hw = 105, b = L - hl;
  g.save(); g.translate(cx, cy - dir * len / 2); g.scale(1, dir);
  K.ink(g, [[-sw, 0], [sw, 0], [sw, b], [hw, b], [0, L], [-hw, b], [-sw, b]], { fill, lw: 7, amp: 1.6 });
  g.restore();
}
const push = (K, t, a, b, z0, z1) => K.lerp(z0, z1, K.eio(K.seg(t, a, b)));

export default {
  // ================================================================ ch07_s020 + s021: the board accepts the resignation; interim CEO
  'ch07_s020': (K, i, s) => {
    const { C, F, seg, eo, eio, back, lerp, clamp } = K;
    const j = i + 1, t0 = K.t0s(i), tm = K.t0s(j), t1 = K.t1s(j);
    const tNov = K.wt(i, 'November'), t11 = K.wt(i, '11th'), tBoard = K.wt(i, 'board'), tAcc = K.wt(i, 'accepted'), tJ = K.wt(i, 'Jensen'), tRes = K.wt(i, 'resignation');
    const tPres = K.wt(i, 'president'), tChief = K.wt(i, 'chief'), tDir = K.wt(i, 'director'), tEff = K.wt(i, 'effective'), tImm = K.wt(i, 'immediately');
    const tStamp = tImm + .45;
    const tAnn = K.wt(j, 'announced'), tNext = K.wt(j, 'next'), tMorn = K.wt(j, 'morning'), tCFO = K.wt(j, 'chief'), tCK = K.wt(j, 'Colette'), tInt = K.wt(j, 'interim'), tCEO = K.wt(j, 'CEO');
    K.ev(t0 + .05, 'paper', .9); K.ev(tNov, 'tick', .7); K.ev(t11, 'tick', .7); K.ev(tAcc, 'pop', .8);
    K.ev(tPres, 'type', .9); K.ev(tChief, 'type', .9); K.ev(tDir, 'type', .9); K.ev(tEff, 'type', .7);
    K.ev(tStamp, 'stamp', 1.6); K.shake(tStamp, 22, .5); K.flash(tStamp, .4, .25);
    K.ev(tm - .1, 'whoosh', .8); K.ev(tAnn, 'paper', .9); K.ev(tCK - .2, 'pop', 1); K.ev(tInt, 'stamp', 1.1); K.shake(tInt, 10, .35);
    const rows = [['PRESIDENT', tPres], ['CHIEF EXECUTIVE', tChief], ['DIRECTOR', tDir]];
    return {
      span: 2, dark: false,
      cam: t => ({ x: 0, y: 0, z: t < tm ? push(K, t, t0, tm, 1.0, 1.04) : push(K, t, tm, t1, 1.0, 1.04), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [t < tm ? 1270 : 1380, 560, 820, .5] });
        // ---- the board sheet (moves left and shrinks for the announcement)
        const k = eio(seg(t, tm - .1, tm + .55)), cx = lerp(1290, 545, k), cy = lerp(565, 610, k), sc = lerp(1, .6, k);
        const pin = back(seg(t, t0 + .02, t0 + .4), 1.4);
        g.save(); g.translate(cx, cy + (1 - pin) * 700); g.rotate(-1.5 * PI / 180); g.scale(sc, sc);
        const w = 800, h = 700; sheet(K, g, w, h);
        K.text(g, 'NVIDIA CORPORATION', -350, -262, { size: 42, family: F.sans });
        K.text(g, 'BOARD OF DIRECTORS · MINUTES', -350, -220, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, ls: 1 });
        g.fillStyle = C.navy; g.fillRect(-350, -198, 700, 5);
        typed(K, g, 'DATE:  NOV 11', -350, -140, t, tNov, t11 + .3, { size: 30, family: F.mono, weight: 800 });
        typed(K, g, 'ITEM:  RESIGNATION OF JENSEN HUANG', -350, -88, t, tJ, tRes + .4, { size: 27, family: F.mono, weight: 800 });
        rows.forEach(([r, tr], n) => {
          const yy = -22 + n * 66;
          if (t > tr - .05) K.text(g, 'AS:', -350, yy, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, alpha: seg(t, tr - .05, tr + .1) });
          typed(K, g, r, -270, yy, t, tr - .05, tr + .3, { size: 40, family: F.sans });
          const sp = seg(t, tr + .3, tr + .55);
          if (sp > 0) K.pencilStroke(g, [[-280, yy - 14], [-270 + K.measure(r, 40, F.sans) + 14, yy - 18]], { progress: sp, width: 7, color: C.red, seed: 3 + n, passes: 1, grain: .2 });
        });
        typed(K, g, 'EFFECTIVE IMMEDIATELY', -350, 300, t, tEff - .05, tImm + .35, { size: 34, family: F.mono, weight: 800, fill: C.red });
        K.stamp(g, 'ACCEPTED', 130, 160, -8, tStamp, { size: 110 });
        g.restore();
        // ---- phase 1 left column
        if (t < tm + .5) {
          const out = eo(seg(t, tm - .1, tm + .4));
          g.save(); g.translate(-out * 1100, 0);
          K.chipTag(g, 'NOV 11', 110, 290, { p: seg(t, tNov, tNov + .3), size: 64, family: F.bagel, weight: 400, fill: C.yellow, rot: -2.5 });
          K.popText(g, 'THE BOARD', 110, 500, { size: 104, t0: tBoard, shadow: C.cobalt, stagger: .04 });
          K.popText(g, 'ACCEPTED', 110, 630, { size: 104, t0: tAcc, shadow: C.cobalt, fill: C.red, stagger: .04 });
          K.chipTag(g, 'HIS RESIGNATION', 116, 735, { p: seg(t, tRes, tRes + .3), size: 40, fill: C.card, rot: 1.5 });
          g.restore();
        }
        // ---- phase 2: the announcement + interim CEO
        if (t >= tm - .1) {
          K.chipTag(g, 'NOV 11', 110, 250, { p: 1, size: 44, family: F.bagel, weight: 400, fill: C.yellow, rot: -2.5 });
          // announcement slip
          const ps = seg(t, tAnn - .15, tAnn + .3);
          if (ps > 0) {
            K.slip(g, 1000, 215, 780, 180, { rot: 2, p: ps });
            g.save(); g.translate(1390, 305); g.rotate(2 * PI / 180); const s2 = back(ps, 1.8); g.scale(s2, s2);
            K.text(g, 'ANNOUNCED', 0, -2, { size: 64, family: F.slab, align: 'center', shadow: C.cobalt, sd: 5 });
            K.text(g, 'THE NEXT MORNING · NOV 12', 0, 52, { size: 30, family: F.mono, weight: 800, fill: C.cobalt, align: 'center', ls: 1, alpha: seg(t, tNext, tMorn + .2) });
            g.restore();
          }
          // desk, empty chair, the nameplate lands
          const pd = back(seg(t, tm + .1, tm + .5), 1.4);
          if (pd > 0) {
            g.save(); g.translate(1390, 900); g.scale(pd, pd); g.translate(-1390, -900);
            K.chair(g, 1390, 760, .52, { fill: C.cobalt });
            K.inkRR(g, 1010, 760, 760, 150, 14, { fill: C.navy, lw: 7 });
            K.halftone(g, { x0: 1010, y0: 760, w: 760, h: 150, step: 18, angle: 45, color: C.cobalt, mul: false, f: () => .5, alpha: .6 });
            g.restore();
          }
          const pn = seg(t, tCK - .25, tCK + .2);
          if (pn > 0) {
            g.save(); g.translate(0, (1 - eo(pn)) * -420);
            K.nameplate(g, 1390, 700, 700, 140, 'COLETTE KRESS', 'CHIEF FINANCIAL OFFICER', { rot: -1, alpha: clamp(pn * 4) });
            g.restore();
          }
          K.chipTag(g, 'INTERIM CEO', 1390, 845, { p: seg(t, tInt - .05, tInt + .3), size: 64, family: F.bagel, weight: 400, fill: C.yellow, align: 'center', rot: -4 });
          K.srcChip(g, K.S[j].source, 110, 898, { p: seg(t, tm + .3, tm + .6) });
        }
      }
    };
  },

  // ================================================================ ch07_s041: eleven days out, one day back
  'ch07_s041': (K, i, s) => {
    const { C, F, seg, back } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tEl = K.wt(i, 'Eleven'), tOut = K.wt(i, 'out'), tOne = K.wt(i, 'One'), tBack = K.wt(i, 'back'), tNear = K.wt(i, 'Nearly'), tTril = K.wt(i, 'trillion'), tWay = K.wt(i, 'way');
    K.ev(tEl, 'whoosh', .9); K.ev(tOut, 'hit', 1.1); K.shake(tOut, 12, .35);
    K.ev(tOne, 'whoosh', .9); K.ev(tBack, 'hit', 1.1);
    K.ev(tNear, 'pop', .8); K.ev(tTril, 'stamp', 1.2); K.shake(tTril, 10, .3);
    const tms = (a, n) => Array.from({ length: n }, (_, k) => a + k * .06);
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.05), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .55, halo: [960, 540, 900, .45] });
        const L = 520, R = 1400;
        // left: eleven days out
        K.chipTag(g, 'ELEVEN DAYS OUT', L, 255, { p: seg(t, tEl, tEl + .3), size: 40, fill: C.red, color: C.cream, align: 'center', rot: -2 });
        arrow(K, g, L, 445, 260, 1, C.red, seg(t, tEl + .05, tOut + .25));
        K.numeral(g, '$125.53', L, 720, { size: 150, fill: C.yellow, dot: C.red, times: tms(tOut, 7), step: 12 });
        K.chipTag(g, 'NOV 20', L, 795, { p: seg(t, tOut + .1, tOut + .4), size: 36, fill: C.card, align: 'center', rot: 1 });
        // right: one day back
        K.chipTag(g, 'ONE DAY BACK', R, 255, { p: seg(t, tOne, tOne + .3), size: 40, fill: C.green, color: C.cream, align: 'center', rot: 2 });
        arrow(K, g, R, 445, 260, -1, C.green, seg(t, tOne + .05, tBack + .25));
        K.numeral(g, '$165.05', R, 720, { size: 150, fill: C.yellow, dot: C.red, times: tms(tBack, 7), step: 12 });
        K.chipTag(g, 'NOV 23', R, 795, { p: seg(t, tBack + .1, tBack + .4), size: 36, fill: C.card, align: 'center', rot: -1 });
        // nearly a trillion each way
        K.chipTag(g, 'NEARLY $1T EACH WAY', 960, 852, { p: seg(t, tNear, tTril + .1), size: 50, family: F.bagel, weight: 400, fill: C.yellow, align: 'center', rot: -1.5 });
        K.srcChip(g, s.source, 110, 905, { p: seg(t, tWay, tWay + .3) });
      }
    };
  },

  // ================================================================ ch08_s011 + s012: $3.1T ÷ $261B ≈ 12, then ≈ 11.9×
  'ch08_s011': (K, i, s) => {
    const { C, F, seg, eo, eio, back, lerp, clamp } = K;
    const j = i + 1, s2 = K.S[j], t0 = K.t0s(i), tm = K.t0s(j), t1 = K.t1s(j), n = K.nextExhibit();
    const tTril = K.wt(i, 'trillion'), tDiv = K.wt(i, 'divided'), tBy = K.wt(i, 'by'), tTwo = K.wt(i, 'two'), tBil = K.wt(i, 'billion'), tAbout = K.wt(i, 'about'), tTw = K.wt(i, 'twelve');
    const tInv = K.wt(j, 'investors'), tTwelve = K.wt(j, 'twelve'), tEarn = K.wt(j, 'earnings'), tDoub = K.wt(j, 'doubled');
    const W1 = [t0 + .05, tTril + .4], W2 = [tDiv, tBy + .3], W3 = [tTwo, tBil + .35], W4 = [tAbout + .1, tTw + .4], WR = [tTw + .45, tTw + .9];
    K.ev(W1[0], 'pencil', .8, { dur: W1[1] - W1[0] }); K.ev(W2[0], 'pencil', .8, { dur: .5 }); K.ev(W3[0], 'pencil', .8, { dur: W3[1] - W3[0] }); K.ev(W4[0], 'pencil', .9, { dur: .6 });
    K.ev(tTw, 'hit', 1); K.ev(WR[0], 'pencil', .6, { dur: .45 });
    K.ev(tm - .1, 'whoosh', .7); K.ev(tTwelve, 'stamp', 1.4); K.shake(tTwelve, 14, .4); K.flash(tTwelve, .35, .22); K.ev(tEarn, 'pop', .8); K.ev(tDoub, 'pop', .9);
    const val = s2.stat.value, lab = String(s2.stat.label).toUpperCase().split(' · ');
    const vsz = Math.min(230, Math.floor(230 * 720 / K.measure(val, 230, F.bagel)));
    const HS = 175;
    return {
      span: 2, dark: false,
      cam: t => ({ x: 0, y: 0, z: t < tm ? push(K, t, t0, tm, 1.0, 1.04) : push(K, t, tm, t1, 1.0, 1.04), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [t < tm ? 960 : 1390, 520, 850, .5] });
        K.exhibitTag(g, n, 110, 205, t0 + .1);
        // ---- slate (full size in s011, top-left in s012)
        const k = eio(seg(t, tm - .05, tm + .55)), cx = lerp(960, 560, k), cy = lerp(530, 420, k), sc = lerp(1, .56, k);
        const pin = back(seg(t, t0, t0 + .35), 1.3);
        g.save(); g.translate(cx, cy + (1 - pin) * 600); g.rotate(-.8 * PI / 180); g.scale(sc, sc);
        g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-760 + 16, -300 + 16, 1520, 600); g.restore();
        K.inkRR(g, -770, -310, 1540, 620, 20, { fill: C.yellow, lw: 7, amp: 1.4 });
        K.inkRR(g, -740, -280, 1480, 560, 10, { fill: C.navy, lw: 6, amp: 1.2 });
        K.halftone(g, { x0: -740, y0: -280, w: 1480, h: 560, step: 20, angle: 15, color: C.cobalt, mul: false, f: (x, y) => .25 + .2 * clamp(1 - Math.hypot(x, y) / 800), alpha: .5 });
        // long division:  $261B ) $3.1T  with ≈ 12 above the bar
        const ox = 60, base = 150, bar = -10;
        const dW = K.measureHand('$3.1T', HS), vW = K.measureHand('$261B', HS);
        const dx0 = ox - 60, vx1 = ox - 150;
        const h1 = K.handText(g, '$3.1T', dx0, base, { size: HS, color: C.cream, progress: seg(t, W1[0], W1[1]) });
        const bp = seg(t, W2[0], W2[1]);
        const brk = [[vx1 + 10, base + 40], [vx1 + 48, base - 40], [vx1 + 52, bar + 30], [vx1 + 30, bar]];
        const barPts = [[vx1 + 30, bar], [dx0 + dW + 70, bar]];
        let tipB = K.pencilStroke(g, brk, { progress: clamp(bp * 2.2), width: 10, color: C.cream, seed: 4, passes: 2, grain: .3 });
        if (bp > .45) tipB = K.pencilStroke(g, barPts, { progress: clamp((bp - .45) / .55), width: 10, color: C.cream, seed: 5, passes: 2, grain: .3 });
        const h3 = K.handText(g, '$261B', vx1 - 20, base, { size: HS, color: C.cream, progress: seg(t, W3[0], W3[1]), align: 'right' });
        const qx = dx0 + 40;
        const h4 = K.handText(g, '≈ 12', qx, bar - 40, { size: HS, color: C.yellow, progress: seg(t, W4[0], W4[1]) });
        const qW = K.measureHand('≈ 12', HS), rx = qx + qW * .76, ry = bar - 40 - HS * .3;
        let tipR = K.pencilStroke(g, K.ringPath(rx, ry, 100, 2), { progress: seg(t, WR[0], WR[1]), width: 8, color: C.red, seed: 7, passes: 2, grain: .2 });
        // pencil
        if (t < WR[1] + .5) {
          let tip = h1.tip;
          if (t >= W1[1]) tip = bp > 0 ? tipB : h1.tip;
          if (t >= W2[1]) tip = t >= W3[0] ? h3.tip : tipB;
          if (t >= W3[1]) tip = t >= W4[0] ? h4.tip : h3.tip;
          if (t >= W4[1]) tip = t >= WR[0] ? tipR : h4.tip;
          K.drawPencil(g, { tip, lead: t >= W4[1] ? 'red' : 'blue', lift: .05, alpha: (1 - seg(t, WR[1] + .1, WR[1] + .4)) * seg(t, t0, t0 + .3) });
        }
        g.restore();
        // ---- s012: ≈ 11.9×
        if (t >= tm) {
          K.chipTag(g, 'INVESTORS ARE PAYING', 560, 650, { p: seg(t, tInv - .1, tInv + .25), size: 36, fill: C.card, align: 'center', rot: -2 });
          const tms = [...val].map((_, q) => tTwelve + q * .07);
          K.numeral(g, val, 1420, 545, { size: vsz, fill: C.yellow, dot: C.red, times: tms, tilt: -.012, step: vsz > 200 ? 16 : 13 });
          K.chipTag(g, lab[0], 1420, 660, { p: seg(t, tEarn, tEarn + .3), size: 34, fill: C.card, align: 'center', rot: -1 });
          if (lab[1]) K.chipTag(g, lab[1], 1420, 745, { p: seg(t, tDoub - .1, tDoub + .25), size: 34, fill: C.green, color: C.cream, align: 'center', rot: 1.5 });
          K.srcChip(g, s2.source, 110, 898, { p: seg(t, tm + .4, tm + .7) });
        }
      }
    };
  },

  // ================================================================ ch08_s026: "I do not recall" x 138 (NPR count)
  'ch08_s026': (K, i, s) => {
    const { C, F, seg, eo, back, clamp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const tTr = K.wt(i, 'transcript'), tRel = K.wt(i, 'released'), tNPR = K.wt(i, 'NPR'), tCnt = K.wt(i, 'counted'), tI = K.wt(i, 'I'), tRec = K.wt(i, 'recall'), tHun = K.wt(i, 'hundred'), tTh = K.wt(i, 'thirty-eight'), tTimes = K.wt(i, 'times');
    const N = 138, tA = tCnt, tE = tTh + .25, dt = (tE - tA) / N;
    const markT = m => tA + m * dt;
    K.ev(t0 + .05, 'paper', .8); K.ev(tNPR, 'pop', .8);
    for (let b = 0; b < Math.ceil(N / 5); b++) K.ev(markT(b * 5), 'tick', .35);
    K.ev(tI, 'pop', .9); K.ev(tE + .02, 'hit', 1.4); K.shake(tE + .02, 12, .4); K.flash(tE + .02, .3, .2); K.ev(tTimes + .1, 'pop', .8);
    const COLS = 7, CW = 116, RH = 118, X0 = 200, Y0 = 395, MH = 82;
    const markPts = m => {
      const b = Math.floor(m / 5), q = m % 5, x = X0 + (b % COLS) * CW, y = Y0 + Math.floor(b / COLS) * RH;
      if (q < 4) return [[x + q * 17, y], [x + q * 17 + 2, y + MH]];
      return [[x - 12, y + MH - 14], [x + 66, y + 12]];
    };
    const lab = String(s.stat.label).toUpperCase();
    const cut = lab.indexOf('“'), lab1 = cut > 0 ? lab.slice(0, cut).trim() : lab, lab2 = cut > 0 ? lab.slice(cut).trim() : '';
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.04), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1420, 560, 760, seg(t, tA, tE) * .7] });
        K.exhibitTag(g, n, 110, 205, t0 + .1);
        // tally sheet
        const ps = back(seg(t, t0 + .02, t0 + .4), 1.4);
        g.save(); g.translate(565, 560 + (1 - ps) * 700); g.rotate(-1 * PI / 180); g.translate(-565, -560);
        g.save(); g.translate(565, 560); sheet(K, g, 880, 640); g.restore();
        for (let r = 0; r < 4; r++) { g.fillStyle = K.C.pale; g.fillRect(150, Y0 + MH + 18 + r * RH, 830, 3); }
        g.fillStyle = C.red; g.fillRect(165, 250, 3, 620);
        typed(K, g, 'TRANSCRIPT', 190, 300, t, tTr - .05, tRel + .2, { size: 44, family: F.sans });
        typed(K, g, 'NPR COUNTED:', 190, 345, t, tNPR - .05, tCnt + .2, { size: 26, family: F.mono, weight: 800, fill: C.cobalt, ls: 1 });
        let last = null;
        for (let m = 0; m < N; m++) {
          const tm = markT(m); if (t < tm) break;
          const pts = markPts(m);
          last = K.pencilStroke(g, pts, { progress: seg(t, tm, tm + dt * 3), width: 6, color: C.navy, seed: m + 1, passes: 1, wobble: .4, grain: .3 });
        }
        if (last && t < tE + .5) K.drawPencil(g, { tip: last, lead: 'blue', lift: .03, alpha: 1 - seg(t, tE + .1, tE + .4), scale: .8 });
        g.restore();
        // the quote slip
        const pq = seg(t, tI - .1, tI + .25);
        if (pq > 0) {
          K.slip(g, 1080, 225, 680, 120, { rot: 2, p: pq, fill: C.yellow });
          g.save(); g.translate(1420, 285); g.rotate(2 * PI / 180); const sq = back(pq, 1.8); g.scale(sq, sq);
          K.text(g, '“I DO NOT RECALL”', 0, 20, { size: 56, family: F.slab, align: 'center', shadow: C.cobalt, sd: 4 });
          g.restore();
        }
        // the counter
        const cnt = clamp(Math.floor((t - tA) / dt) + 1, 0, N);
        if (t >= tA) {
          const bump = t > tE ? 1 + .12 * Math.sin((t - tE) * 14) * Math.exp(-(t - tE) * 4) : 1;
          const str = String(cnt);
          K.numeral(g, str, 1420, 640, { size: 300, fill: cnt >= N ? C.yellow : C.card, dot: C.red, times: [...str].map(() => 0), scale: bump, step: 16 });
        }
        K.chipTag(g, lab1, 1420, 735, { p: seg(t, tTimes, tTimes + .3), size: 30, fill: C.card, align: 'center', rot: -1 });
        if (lab2) K.chipTag(g, lab2, 1420, 805, { p: seg(t, tTimes + .12, tTimes + .42), size: 30, fill: C.card, align: 'center', rot: 1 });
        K.srcChip(g, s.source, 1150, 890, { p: seg(t, tTimes + .2, tTimes + .5) });
      }
    };
  },

  // ================================================================ ch08_s037 + s038: the Dec 4 SEC filing, material weaknesses, "tone at the top"
  'ch08_s037': (K, i, s) => {
    const { C, F, seg, eo, back, lerp, clamp } = K;
    const j = i + 1, s2 = K.S[j], t0 = K.t0s(i), tm = K.t0s(j), t1 = K.t1s(j), n = K.nextExhibit();
    const tFound = K.wt(i, 'found'), tMat = K.wt(i, 'material'), tWeak = K.wt(i, 'weaknesses'), tIn = K.wt(i, 'in'), tCtrl = K.wt(i, 'controls'), tOver = K.wt(i, 'over'), tRep = K.wt(i, 'reporting');
    const tAnd = K.wt(i, 'and'), tWord = K.wt(i, 'wording'), tBlunt = K.wt(i, 'blunt');
    const tFailed = K.wt(j, 'failed'), tSet = K.wt(j, 'set'), tAn = K.wt(j, 'an'), tTop = K.wt(j, 'top'), tFailed2 = K.wt(j, 'failed', 1), tReq = K.wt(j, 'requires');
    K.ev(t0 + .05, 'paper', .9); K.ev(tMat, 'type', .9); K.ev(tWeak, 'type', .9); K.ev(tIn, 'type', .8); K.ev(tCtrl, 'type', .9); K.ev(tOver, 'type', .6);
    K.ev(tWeak + .3, 'pencil', .9, { dur: .4 });
    K.ev(tAnd, 'type', .6); K.ev(tBlunt, 'type', .6);
    K.ev(tFailed, 'pencil', .8, { dur: tSet + .1 - tFailed }); K.ev(tAn, 'pencil', .8, { dur: tTop + .2 - tAn }); K.ev(tTop + .2, 'pop', .9); K.ev(tFailed2, 'pencil', .7, { dur: tReq - tFailed2 });
    const who = String(s2.quote.who || s.source || '').toUpperCase();
    const q = String(s2.quote.text);                       // "senior management failed to set an appropriate tone at the top"
    const qi = q.indexOf(' an appropriate'), L1 = '“' + q.slice(0, qi), L2 = q.slice(qi + 1) + '”';
    const fIdx = L1.indexOf('failed');
    const QS = 38;
    return {
      span: 2, dark: false,
      cam: t => ({ x: 0, y: 0, z: t < tm ? push(K, t, t0, tm, 1.0, 1.03) : push(K, t, tm - .2, tm + 1.5, 1.03, 1.07), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1200, 560, 800, .4] });
        K.exhibitTag(g, n, 110, 205, t0 + .1);
        K.chipTag(g, 'DEC 4', 110, 300, { p: seg(t, t0 + .1, t0 + .45), size: 54, family: F.bagel, weight: 400, fill: C.yellow, rot: -2.5 });
        // the filing page
        const pp = back(seg(t, t0 + .02, t0 + .4), 1.3);
        g.save(); g.translate(1210, 555 + (1 - pp) * 800); g.rotate(-1 * PI / 180);
        const w = 980, h = 720, x0 = -440; sheet(K, g, w, h);
        K.text(g, 'NVIDIA CORPORATION', x0, -282, { size: 42, family: F.sans });
        K.text(g, 'SEC FILING · DEC 4', x0, -240, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, ls: 1 });
        g.fillStyle = C.navy; g.fillRect(x0, -218, 880, 5);
        typed(K, g, 'FOUND:', x0, -165, t, tFound - .05, tFound + .2, { size: 26, family: F.mono, weight: 800, fill: C.cobalt, ls: 2 });
        typed(K, g, 'MATERIAL WEAKNESSES', x0, -95, t, tMat - .05, tWeak + .35, { size: 62, family: F.sans });
        typed(K, g, 'IN INTERNAL CONTROLS', x0, -25, t, tIn - .05, tCtrl + .35, { size: 62, family: F.sans });
        typed(K, g, 'OVER FINANCIAL REPORTING', x0, 28, t, tOver - .05, tRep + .3, { size: 30, family: F.mono, weight: 800 });
        if (t > tAnd) { g.save(); g.setLineDash([14, 10]); g.strokeStyle = C.pale; g.lineWidth = 4; g.beginPath(); g.moveTo(x0, 70); g.lineTo(x0 + 880 * seg(t, tAnd, tAnd + .4), 70); g.stroke(); g.restore(); }
        // the quote (typed while "the wording was blunt"), then highlighted as spoken
        const qy1 = 150, qy2 = 205;
        const hx = x0 + K.measure(L1.slice(0, fIdx), QS, F.mono, 800), h1w = x0 + K.measure(L1, QS, F.mono, 800) - hx, h2w = K.measure(L2, QS, F.mono, 800);
        const hl1 = seg(t, tFailed - .05, tSet + .15), hl2 = seg(t, tAn - .05, tTop + .2);
        const hil = (x, y, ww, p, sd) => { if (p <= 0) return; g.save(); g.globalCompositeOperation = 'multiply'; g.globalAlpha = .88;
          K.ink(g, [[x - 8, y - QS * .9], [x + ww * p + 8, y - QS * .95], [x + ww * p + 10, y + QS * .3], [x - 6, y + QS * .32]], { fill: C.yellow, stroke: null, lw: 0, amp: 2.5 }); g.restore(); };
        hil(hx, qy1, h1w, hl1, 1); hil(x0, qy2, h2w, hl2, 2);
        typed(K, g, L1, x0, qy1, t, tWord - .1, tBlunt + .2, { size: QS, family: F.mono, weight: 800 });
        typed(K, g, L2, x0, qy2, t, tBlunt + .1, tBlunt + .5, { size: QS, family: F.mono, weight: 800 });
        // attribution chip on the page
        K.chipTag(g, '— ' + who, 440, 280, { p: seg(t, tTop + .15, tTop + .45), size: 26, fill: C.navy, color: C.cream, align: 'right', rot: -1.5, shadow: C.cobalt });
        // stamp across the findings
        { const uw = K.measure('MATERIAL WEAKNESSES', 62, F.sans); K.pencilStroke(g, [[x0 - 6, -80], [x0 + uw * .5, -76], [x0 + uw + 8, -82]], { progress: seg(t, tWeak + .3, tWeak + .7), width: 8, color: C.red, seed: 9, passes: 2, grain: .2 }); }
        g.restore();
        // left: hand note for the second failure (paraphrase of the narration, in pencil)
        K.text(g, 'THE FILING ALSO SAYS:', 115, 545, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, ls: 1, alpha: seg(t, tFailed2 - .3, tFailed2) });
        K.chipTag(g, 'THE WORDING WAS BLUNT:', 110, 440, { p: seg(t, tWord, tWord + .3) * (1 - seg(t, tFailed2 - .6, tFailed2 - .3)), size: 30, fill: C.card, rot: -1.5 });
        const nl = ['also failed to report', 'their relationships,', 'as NVIDIA’s own code', 'of conduct requires'];
        const span = (tReq + .3 - tFailed2) / nl.length;
        let tip = null;
        nl.forEach((L, k) => { const pr = seg(t, tFailed2 + k * span, tFailed2 + (k + 1) * span); if (pr > 0) tip = K.handText(g, L, 115, 615 + k * 66, { size: 58, color: C.red, progress: pr }).tip; });
        if (tip && t < tReq + .8) K.drawPencil(g, { tip, lead: 'red', lift: .05, alpha: 1 - seg(t, tReq + .4, tReq + .7), scale: .85 });
        K.srcChip(g, s.source, 110, 898, { p: seg(t, t0 + .4, t0 + .7) });
      }
    };
  },

  // ================================================================ ch08_s049: don't get fired, don't get bored
  'ch08_s049': (K, i, s) => {
    const { C, F, seg, eo, back, clamp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tSec = K.wt(i, 'secret'), tFired = K.wt(i, 'fired'), tBored = K.wt(i, 'bored'), tEl = K.wt(i, 'eleven'), tNov = K.wt(i, 'November'), tFirst = K.wt(i, 'first'), tFail = K.wt(i, 'failed');
    K.ev(t0 + .05, 'paper', .8); K.ev(tFired - .3, 'pop', .9); K.ev(tBored - .3, 'pop', .9); K.ev(tEl, 'pop', .9);
    K.ev(tFail, 'pencil', 1, { dur: .4 }); K.ev(tFail + .2, 'stamp', 1.3); K.shake(tFail + .2, 16, .45); K.flash(tFail + .2, .3, .2);
    const SX = 460, SY = 265, SW = 1000, SH = 530, ROT = -1.5;
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.05), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [960, 540, 800, .5] });
        const p = seg(t, t0 + .02, t0 + .4);
        K.slip(g, SX, SY, SW, SH, { rot: ROT, p });
        if (p <= 0) return;
        g.save(); g.translate(SX + SW / 2, SY + SH / 2); g.rotate(ROT * PI / 180); const sc = back(p, 1.8); g.scale(sc, sc);
        typed(K, g, 'THE SECRET, HE SAID:', -430, -190, t, tSec - .1, tSec + .45, { size: 36, family: F.mono, weight: 800, fill: C.cobalt, ls: 2 });
        g.fillStyle = C.navy; g.fillRect(-430, -165, 860, 5);
        const row = (y, label, tr) => {
          const pr = back(seg(t, tr - .35, tr), 1.6); if (pr <= 0) return;
          g.save(); g.translate(-380, y); g.scale(pr, pr); K.inkRR(g, -50, -50, 100, 100, 10, { fill: C.card, lw: 7, amp: 1.2 }); g.restore();
          K.popText(g, label, -290, y + 26, { size: 70, family: F.sans, t0: tr - .35, stagger: .02, dur: .3, from: 40, shadow: C.cobalt, sd: 5 });
        };
        row(-50, 'DON’T GET FIRED', tFired);
        row(150, 'DON’T GET BORED', tBored);
        // the X on the first box
        const x1 = seg(t, tFail - .05, tFail + .15), x2 = seg(t, tFail + .1, tFail + .3);
        if (x1 > 0) K.pencilStroke(g, [[-430, -100], [-330, 0]], { progress: x1, width: 14, color: C.red, seed: 2, passes: 2, grain: .15 });
        if (x2 > 0) K.pencilStroke(g, [[-330, -100], [-430, 0]], { progress: x2, width: 14, color: C.red, seed: 3, passes: 2, grain: .15 });
        const sk = seg(t, tFail + .25, tFail + .6);
        if (sk > 0) K.pencilStroke(g, [[-300, -42], [-290 + K.measure('DON’T GET FIRED', 70, F.sans) + 10, -50]], { progress: sk, width: 8, color: C.red, seed: 4, passes: 1, grain: .2 });
        g.restore();
        // 11 days in November
        const pc = seg(t, tEl - .05, tEl + .3);
        if (pc > 0) {
          K.pencilStroke(g, [[1525, 445], [1400, 485]], { progress: seg(t, tEl + .1, tEl + .4), width: 5, color: C.red, seed: 6, passes: 1 });
          K.chipTag(g, '11 DAYS', 1640, 420, { p: pc, size: 46, fill: C.red, color: C.cream, align: 'center', rot: 4 });
          K.text(g, 'IN NOVEMBER', 1640, 505, { size: 28, family: F.mono, weight: 800, fill: C.navy, align: 'center', ls: 2, alpha: seg(t, tNov - .1, tNov + .2) });
        }
        K.chipTag(g, 'FAILED', 1640, 600, { p: seg(t, tFail + .2, tFail + .5), size: 44, family: F.bagel, weight: 400, fill: C.yellow, align: 'center', rot: -5 });
      }
    };
  },

  // ================================================================ ch09_s006: everything that happens to that person happens to the stock
  'ch09_s006': (K, i, s) => {
    const { C, F, seg, eo, back, lerp, clamp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tBuilt = K.wt(i, 'built'), tPerson = K.wt(i, 'person'), tEvery = K.wt(i, 'everything'), tStock = K.wt(i, 'stock');
    const items = [['HEALTH', K.wt(i, 'health'), [400, 380], -3], ['JUDGMENT', K.wt(i, 'judgment'), [1520, 380], 2.5], ['PRIVATE LIFE', K.wt(i, 'private'), [400, 790], 2], ['POLITICS', K.wt(i, 'politics'), [1520, 790], -2.5]];
    const CC = [960, 585], CWd = 420, CHt = 240;
    K.ev(t0 + .05, 'paper', .8); K.ev(tBuilt, 'pop', .8); K.ev(tEvery, 'pop', .8); K.ev(tStock - .2, 'stamp', 1.2); K.shake(tStock - .2, 12, .35);
    items.forEach(([, tw]) => { K.ev(tw - .1, 'pop', .9); K.ev(tw + .15, 'tick', .9); K.shake(tw + .4, 5, .25); });
    const card = (g, cx, cy, w, h, rot, p, drawIn, dy = 0, pinX = 0) => {
      if (p <= 0) return; g.save(); g.translate(cx, cy + dy); g.rotate(rot * PI / 180); const s2 = back(p, 1.5); g.scale(s2, s2);
      sheet(K, g, w, h); if (pinX !== null) K.DOT(g, pinX, -h / 2 + 10, 14, C.red, C.navy, 4); drawIn(g, w, h); g.restore();
    };
    return {
      dark: true,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.05), r: 0 }),
      draw(g, t) {
        K.bgNight(g, { glow: [960, 560, 900], k: .6 });
        K.chipTag(g, 'BUILT AROUND ONE PERSON', 110, 205, { p: seg(t, tBuilt, tPerson + .2), size: 36, fill: C.yellow, rot: -2 });
        const jolt = items.reduce((a, [, tw]) => a + (t > tw + .35 ? Math.sin((t - tw - .35) * 40) * 6 * Math.exp(-(t - tw - .35) * 6) : 0), 0);
        // centre: the phrase, then the NVDA card
        const pe = seg(t, tEvery - .05, tEvery + .3), pout = seg(t, tStock - .35, tStock - .15);
        if (pe > 0 && pout < 1) {
          g.save(); g.globalAlpha = 1 - pout;
          K.chipTag(g, 'EVERYTHING THAT HAPPENS', CC[0], CC[1] - 40, { p: pe, size: 38, fill: C.card, align: 'center', rot: -1.5 });
          K.chipTag(g, 'TO THAT PERSON', CC[0], CC[1] + 45, { p: seg(t, K.wt(i, 'person', 1) - .2, K.wt(i, 'person', 1) + .1), size: 38, fill: C.card, align: 'center', rot: 1.5 });
          g.restore();
        }
        card(g, CC[0], CC[1], CWd, CHt, -1.5, seg(t, tStock - .25, tStock + .1), (g2, w, h) => {
          K.text(g2, 'NVDA', 0, 30, { size: 120, family: F.slab, align: 'center', shadow: C.cobalt, sd: 6 });
          K.text(g2, 'HAPPENS TO THE STOCK', 0, 95, { size: 26, family: F.mono, weight: 800, fill: C.red, align: 'center', ls: 1 });
          K.text(g2, 'TICKER', 0, -72, { size: 24, family: F.mono, weight: 800, fill: C.cobalt, align: 'center', ls: 4 });
        }, jolt);
        // the four pinned cards
        items.forEach(([lab, tw, [x, y], rot]) => {
          const sz = Math.min(64, Math.floor(64 * 360 / K.measure(lab, 64, F.sans)));
          card(g, x, y, 420, 170, rot, seg(t, tw - .15, tw + .2), (g2, w2, h2) => {
            K.text(g, 'HIS', 0, -30, { size: 26, family: F.mono, weight: 800, fill: C.cobalt, align: 'center', ls: 4 });
            K.text(g, lab, 0, 38, { size: sz, family: F.sans, align: 'center', shadow: C.yellow, sd: 4 });
          }, 0, null);
        });
        // red string, pin to pin, over the cards
        items.forEach(([, tw, [x, y]], k) => {
          const pr = seg(t, tw + .05, tw + .45); if (pr <= 0) return;
          const a = [x + (x < CC[0] ? 1 : -1) * 175, y + (y < CC[1] ? 55 : -55)], bb = [CC[0] + (x < CC[0] ? -1 : 1) * (CWd / 2 - 24), CC[1] + (y < CC[1] ? -1 : 1) * (CHt / 2 - 24) + jolt];
          const pts = [], m = 30;
          for (let q = 0; q <= m; q++) { const u = q / m; pts.push([lerp(a[0], bb[0], u), lerp(a[1], bb[1], u) + Math.sin(u * PI) * 45]); }
          K.pencilStroke(g, pts, { progress: eo(pr), width: 8, color: C.red, seed: 5 + k, passes: 1, alpha: 1, grain: .15 });
          K.DOT(g, a[0], a[1], 13, C.red, C.navy, 4);
          if (pr >= 1) K.DOT(g, bb[0], bb[1], 12, C.red, C.navy, 4);
        });
      }
    };
  },
};

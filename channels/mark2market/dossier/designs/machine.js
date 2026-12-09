// Hand-designed key scenes for ch06 "ACT 4: THE MACHINE". See DESIGN-API.md and pilot_open.js (the quality bar).
// Every number / label on screen comes from the scene's own text, stat, prompt or source.

// ---- small shared helpers (pure; all drawing goes through K)
const quad = (a, c, b, n = 30) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, u = 1 - t; return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]; });
const quadAt = (a, c, b, t) => { const u = 1 - t; return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]; };
const quadDir = (a, c, b, t) => [2 * (1 - t) * (c[0] - a[0]) + 2 * t * (b[0] - c[0]), 2 * (1 - t) * (c[1] - a[1]) + 2 * t * (b[1] - c[1])];

// ticker tape band (the pilot's idiom)
function ticker(K, g, y, str, speed, { fill, color, rot = -2.2, h = 70, t, alpha = 1 }) {
  const { C, F, W, measure } = K;
  if (alpha <= 0) return;
  g.save(); g.globalAlpha *= alpha; g.translate(W / 2, y); g.rotate(rot * Math.PI / 180);
  g.fillStyle = fill; g.fillRect(-1300, -h / 2, 2600, h);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-1300, h / 2, 2600, 10); g.restore();
  g.font = `800 38px ${F.mono}`; const unit = measure(str, 38, F.mono, 800), off = (t * speed) % unit;
  g.textBaseline = 'alphabetic'; g.fillStyle = color;
  for (let x = -1300 - off; x < 1300; x += unit) g.fillText(str, x, 13);
  g.restore();
}

// pinned card (A15 idiom): drawIn(g, w, h) in card-local coords
function card(K, g, cx, cy, w, h, rot, p, drawIn, { pin = null, fill = null } = {}) {
  const { C, DOT, back } = K;
  if (p <= 0) return;
  g.save(); g.translate(cx, cy); g.rotate(rot * Math.PI / 180); const s = back(p, 1.5); g.scale(s, s);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-w / 2 + 10, -h / 2 + 10, w, h); g.restore();
  g.fillStyle = fill || C.card; g.fillRect(-w / 2, -h / 2, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(-w / 2, -h / 2, w, h);
  DOT(g, 0, -h / 2 + 8, 14, pin || C.red, C.navy, 4);
  drawIn(g, w, h);
  g.restore();
}

// red arrowhead at the end of a path
function arrowHead(K, g, at, dir, size = 26, color) {
  const { C, ink } = K, a = Math.atan2(dir[1], dir[0]);
  g.save(); g.translate(at[0], at[1]); g.rotate(a);
  ink(g, [[size * .4, 0], [-size, -size * .62], [-size * .7, 0], [-size, size * .62]], { fill: color || C.red, lw: 4, amp: .8 });
  g.restore();
}

export default {
  // ============================================================ 1. gross margin: $100 of chips, ~$25 to make (s013 + s014)
  'ch06_s013': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp } = K;
    const j = i + 1, S2 = K.S[j], t0 = K.t0s(i), tB = K.t0s(j), t1 = K.t1s(j);
    const val = String(S2.stat.value);                                     // "74.8%"
    const tMost = K.wt(i, 'most.'), tGross = K.wt(i, 'Gross'), tLeft = K.wt(i, "what's"), tSale = K.wt(i, 'sale'), tPay = K.wt(i, 'paying'), tProd = K.wt(i, 'product.');
    const tSev = K.wt(j, 'seventy-four'), tPt = K.wt(j, 'point'), tEi = K.wt(j, 'eight'), tPc = K.wt(j, 'percent.');
    const tHund = K.wt(j, 'hundred'), tCosts = K.wt(j, 'costs'), t25 = K.wt(j, 'twenty-five'), tMake = K.wt(j, 'make');
    const times = [tSev, tSev + .17, tPt, tEi, tPc];
    const n = K.nextExhibit();
    K.ev(t0 + .05, 'pop', .7); K.ev(tGross, 'hit', 1); K.ev(tLeft, 'pencil', .6, { dur: tSale - tLeft + .3 }); K.ev(tPay, 'pencil', .6, { dur: tProd - tPay + .4 });
    for (let k = 0; k < 8; k++) K.ev(tSale - .3 + k * .07, 'paper', .35);
    K.ev(tB + .05, 'whoosh', .6); times.forEach(x => K.ev(x, 'tick', .8)); K.ev(tSev, 'hit', 1.1);
    K.ev(tHund, 'pencil', .7, { dur: .5 }); K.ev(t25, 'whoosh', .8); K.ev(t25 + .45, 'stamp', .9); K.shake(t25 + .45, 8, .3); K.ev(tMake, 'pop', .8);
    const X = 1300, BW = 420, BH = 120, by = k => 840 - k * 50;               // the $100 stack: 8 bills, the top 2 are the ~$25 cost
    const NUM = 8, NCOST = 2;
    return {
      span: 2, dark: false,
      cam: t => ({ x: 0, y: 0, z: t < tB ? lerp(1, 1.03, eio(seg(t, t0, tB))) : lerp(1.0, 1.04, eio(seg(t, tB, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [X, 600, 700, .55] });
        // ---- s013: the definition (slides out when s014 starts)
        const out = eo(seg(t, tB, tB + .45));
        if (out < 1) {
          g.save(); g.translate(-out * 1300, 0);
          K.chipTag(g, 'THE PART THAT MATTERS MOST', 110, 205, { p: seg(t, t0 + .05, t0 + .4), size: 30, fill: C.yellow, rot: -2 });
          K.popText(g, 'GROSS', 110, 410, { size: 150, t0: tGross, shadow: C.cobalt, stagger: .05 });
          K.popText(g, 'MARGIN', 110, 570, { size: 150, t0: tGross + .2, shadow: C.cobalt, stagger: .05 });
          const h1 = K.handText(g, "= what's left from each sale", 120, 690, { size: 62, color: C.cobalt, progress: seg(t, tLeft, tSale + .35) });
          const h2 = K.handText(g, 'after paying to make the product', 150, 775, { size: 62, color: C.red, progress: seg(t, tPay, tProd + .45) });
          const writing = t < tSale + .35 ? h1.tip : h2.tip, show = t > tLeft - .1 && t < tProd + .9;
          if (show) K.drawPencil(g, { tip: writing, lead: t < tSale + .5 ? 'blue' : 'red', lift: .05, alpha: 1 - seg(t, tProd + .5, tProd + .9) });
          g.restore();
        }
        // ---- the stack of bills (enters on "sale", stays)
        const slide = eio(seg(t, t25, t25 + .5));
        for (let k = 0; k < NUM; k++) {
          const ta = tSale - .3 + k * .07, p = seg(t, ta, ta + .3); if (p <= 0) continue;
          const cost = k >= NUM - NCOST;
          let x = X + (k % 2 ? 10 : -10), y = by(k) - (1 - eo(p)) * 260, r = (k % 3 - 1) * .02, sc = 1;
          if (cost) { const q = k - (NUM - NCOST); x = lerp(x, 1625 + q * 18, slide); y = lerp(y, 700 + q * 52, slide); r = lerp(r, .1 - q * .04, slide); sc = lerp(1, .74, slide); }
          g.save(); g.translate(x, y); g.scale(sc, sc); K.bill(g, 0, 0, BW, BH, r, {}); g.restore();
        }
        // bracket "$100" on the left of the whole stack
        const bx = X - BW / 2 - 40, yTop = by(NUM - 1) - BH / 2, yBot = by(0) + BH / 2;
        const bp = seg(t, tHund, tHund + .5);
        if (bp > 0) {
          K.pencilStroke(g, [[bx + 20, yBot], [bx, yBot], [bx, yTop], [bx + 20, yTop]], { progress: eo(bp), width: 6, color: C.navy, seed: 4 });
          K.handText(g, '$100', bx - 22, (yTop + yBot) / 2 + 20, { size: 78, color: C.navy, progress: seg(t, tHund + .2, tHund + .6), align: 'right' });
          K.handText(g, 'of chips', bx - 22, (yTop + yBot) / 2 + 80, { size: 46, color: C.graphite, progress: seg(t, tHund + .5, tHund + .9), align: 'right' });
        }
        // cost label on the slid-off quarter
        K.chipTag(g, 'COST ≈ $25', 1630, 610, { p: seg(t, t25 + .4, t25 + .7), size: 34, fill: C.red, color: C.cream, align: 'center', rot: 3 });
        // what stays: gross margin
        if (t > t25 + .5) {
          const gp = seg(t, tMake - .2, tMake + .2);
          K.chipTag(g, 'GROSS MARGIN · ' + val, X, by(NUM - NCOST - 1) - BH / 2 - 44, { p: gp, size: 34, fill: C.yellow, align: 'center', rot: -2 });
        }
        // ---- s014: the number
        if (t >= tB) {
          K.exhibitTag(g, n, 110, 205, tB + .05);
          K.numeral(g, val, 540, 560, { size: 240, fill: C.yellow, dot: C.red, times, tilt: -.012, step: 15 });
          K.chipTag(g, "NVIDIA'S GROSS MARGIN", 540, 650, { p: seg(t, tPc, tPc + .3), size: 32, fill: C.card, align: 'center', rot: -1 });
          K.chipTag(g, '~$25 COST PER $100 OF CHIPS', 540, 740, { p: seg(t, tCosts, tCosts + .3), size: 30, fill: C.card, align: 'center', rot: 1 });
          K.srcChip(g, S2.source, 110, 900, { p: seg(t, tPc + .3, tPc + .6) });
        }
      }
    };
  },

  // ============================================================ 2. 56 cents of profit from every dollar (s018)
  'ch06_s018': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), val = String(s.stat.value);       // "56¢"
    const tDiv = K.wt(i, 'Divide'), tRev = K.wt(i, 'revenue'), tKept = K.wt(i, 'kept'), t56 = K.wt(i, 'fifty-six'), tCents = K.wt(i, 'cents'), tProfit = K.wt(i, 'profit'), tDollar = K.wt(i, 'dollar');
    const n = K.nextExhibit();
    K.ev(t0 + .1, 'whoosh', .7); K.ev(t0 + .45, 'paper', .8); K.ev(tDiv, 'pencil', .6, { dur: tRev - tDiv + .4 });
    K.ev(tKept, 'pencil', .9, { dur: t56 - tKept }); K.ev(t56, 'hit', 1.2); K.ev(tCents, 'tick', .8); K.ev(tProfit, 'pop', .7); K.ev(tDollar, 'pop', .7);
    const BX = 960, BY = 530, BW = 1180, BH = 500, L = BX - BW / 2, T = BY - BH / 2, cutX = L + BW * .56;
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [cutX - 300, BY, 700, lerp(0, .7, seg(t, t56, t56 + .5))] });
        K.exhibitTag(g, n, 110, 205, t0 + .1);
        K.handText(g, '÷ revenue', 1800, 215, { size: 62, color: C.cobalt, progress: seg(t, tDiv, tRev + .4), align: 'right' });
        // the one-dollar bill drops in
        const pin = seg(t, t0 + .2, t0 + .6), dy = (1 - eo(pin)) * -700, rot = lerp(-.06, -.012, eo(pin));
        if (pin > 0) {
          g.save(); g.translate(BX, BY + dy); g.rotate(rot); g.translate(-BX, -BY);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(L + 14, T + 14, BW, BH); g.restore();
          const hp = eio(seg(t, t56, t56 + .45));                              // highlight wipes across the 56% part
          K.inkRR(g, L, T, BW, BH, 14, { fill: C.green, lw: 8, amp: 1.4 });
          if (hp > 0) {
            g.save(); g.beginPath(); g.rect(L, T, (cutX - L) * hp, BH); g.clip();
            K.inkRR(g, L, T, BW, BH, 14, { fill: C.yellow, lw: 8, amp: 1.4 });
            K.halftone(g, { x0: L, y0: T, w: cutX - L, h: BH, step: 18, angle: 45, color: C.red, f: (x, y) => .25 + .5 * clamp((y - T) / BH), maxK: .55 });
            g.restore();
            g.save(); g.beginPath(); g.rect(cutX, T, BW, BH); g.clip();      // the rest: dimmed
            K.halftone(g, { x0: cutX, y0: T, w: L + BW - cutX, h: BH, step: 16, angle: 45, color: C.navy, f: () => .55 * hp, maxK: .55 });
            g.restore();
          }
          // engraving: inner border, corner 1s, seal
          K.inkRR(g, L + 26, T + 26, BW - 52, BH - 52, 8, { fill: null, lw: 4, amp: .8 });
          for (const [cx, cy] of [[L + 80, T + 100], [L + BW - 80, T + 100], [L + 80, T + BH - 40], [L + BW - 80, T + BH - 40]]) K.text(g, '1', cx, cy, { size: 76, family: F.slab, fill: C.navy, align: 'center' });
          const sx = BX + 300, sy = BY - 30;
          K.text(g, 'ONE DOLLAR', sx, sy + 175, { size: 36, family: F.sans, fill: C.navy, align: 'center' });
          K.inkEll(g, sx, sy, 120, 120, { fill: C.card, lw: 6, amp: 1 });
          K.inkEll(g, sx, sy, 98, 98, { fill: null, lw: 3, amp: .6 });
          K.text(g, '$1', sx, sy + 34, { size: 96, family: F.slab, fill: C.navy, align: 'center' });
          g.restore();
        }
        // the pencil cut at 56 %
        const cp = seg(t, tKept, t56);
        if (cp > 0) {
          const tip = K.pencilStroke(g, [[cutX, T - 50], [cutX + 4, T + BH + 50]], { progress: eo(cp), width: 7, color: C.navy, seed: 18, wobble: .3 });
          if (t < t56 + .5) K.drawPencil(g, { tip, lead: 'red', lift: .05, alpha: 1 - seg(t, t56 + .2, t56 + .5) });
        }
        // 56¢ on the highlighted part
        const nx = (L + cutX) / 2 - 40;
        K.numeral(g, val, nx, BY + 90, { size: 270, fill: C.yellow, dot: C.red, times: [t56, t56 + .16, tCents], tilt: -.02, step: 15 });
        K.chipTag(g, 'PROFIT', nx, BY + 170, { p: seg(t, tProfit, tProfit + .3), size: 38, fill: C.red, color: C.cream, align: 'center', rot: -3 });
        K.chipTag(g, 'PROFIT PER $1 OF REVENUE', 1290, 858, { p: seg(t, tDollar, tDollar + .3), size: 32, fill: C.card, align: 'center', rot: 0 });
        K.srcChip(g, s.source, 110, 905, { p: seg(t, tDollar + .2, tDollar + .5) });
      }
    };
  },

  // ============================================================ 3. the circular-financing loop as a red-string board (s034)
  'ch06_s034': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, TAU } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tBuild = K.wt(i, 'building,'), tFin = K.wt(i, 'financing,'), tSup = K.wt(i, 'support'), tCome = K.wt(i, 'come'), tNv = K.wt(i, 'NVIDIA'), tIts = K.wt(i, 'itself.');
    const [lA, lB] = String(s.prompt).split(/→|->/).map(x => x.trim().toUpperCase());   // "NVIDIA INVESTS" / "CUSTOMER BUYS NVIDIA CHIPS"
    const labTop = lA.replace(/^NVIDIA\s+/, ''), labBot = lB.replace(/^CUSTOMER\s+/, '');  // INVESTS / BUYS NVIDIA CHIPS
    const tTop = tCome - .1, tBot = tIts - .05, tLoop = tBot + .55;
    K.ev(t0 + .05, 'paper', .8); K.ev(tBuild, 'pop', .8); K.ev(tFin, 'stamp', .7); K.ev(tSup, 'pop', .9);
    K.ev(tTop, 'pencil', .8, { dur: .6 }); K.ev(tBot, 'pencil', .8, { dur: .55 }); K.ev(tLoop, 'whoosh', .7);
    const NV = [560, 560], CU = [1360, 560];
    const topA = [700, 375], topC = [960, 185], topB = [1220, 375];
    const botA = [1220, 745], botC = [960, 935], botB = [700, 745];
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .55, edgeColor: C.red });
        K.chipTag(g, 'FINANCING', 110, 205, { p: seg(t, tFin, tFin + .3), size: 34, fill: C.yellow, rot: -3 });
        // strings first (under the cards)
        const sp = eo(seg(t, tTop, tTop + .6)), bp = eo(seg(t, tBot, tBot + .55));
        if (sp > 0) { K.pencilStroke(g, quad(topA, topC, topB), { progress: sp, width: 8, seed: 5, color: C.red, passes: 1, alpha: 1, grain: .15 }); if (sp >= 1) arrowHead(K, g, topB, quadDir(topA, topC, topB, 1), 28); }
        if (bp > 0) { K.pencilStroke(g, quad(botA, botC, botB), { progress: bp, width: 8, seed: 9, color: C.red, passes: 1, alpha: 1, grain: .15 }); if (bp >= 1) arrowHead(K, g, botB, quadDir(botA, botC, botB, 1), 28); }
        // the customer: building racks, needs financing
        card(K, g, CU[0], CU[1], 340, 400, 2.5, seg(t, tBuild - .1, tBuild + .25), (g2, w, h) => {
          K.text(g2, 'CUSTOMER', 0, -132, { size: 44, family: F.sans, fill: C.navy, align: 'center' });
          for (let k = 0; k < 2; k++) K.rack(g2, -112 + k * 120, -95, 104, 230, t, k + 3, 1);
        });
        K.chipTag(g, 'NEEDS FINANCING', CU[0], CU[1] + 235, { p: seg(t, tFin, tFin + .3), size: 30, fill: C.red, color: C.cream, align: 'center', rot: -2 });
        // NVIDIA
        card(K, g, NV[0], NV[1], 340, 400, -2.5, seg(t, tSup - .1, tSup + .25), (g2, w, h) => {
          K.text(g2, 'NVIDIA', 0, -122, { size: 62, family: F.slab, fill: C.navy, align: 'center', shadow: C.cobalt, sd: 4 });
          K.chip(g2, 0, 50, .62, { fill: C.cobalt, label: 'GPU' });
        });
        // string labels (from the scene's prompt)
        K.chipTag(g, labTop, 960, 262, { p: seg(t, tTop + .3, tTop + .6), size: 34, fill: C.card, align: 'center', rot: -2 });
        K.chipTag(g, labBot, 960, 858, { p: seg(t, tBot + .3, tBot + .6), size: 32, fill: C.card, align: 'center', rot: 1.5 });
        // tokens travelling the loop + a cycling arrow in the middle
        if (t > tTop + .6) {
          const u = ((t - (tTop + .6)) * .55) % 1, p = quadAt(topA, topC, topB, u);
          g.save(); g.translate(p[0], p[1] - 4); g.scale(.42, .42); K.bill(g, 0, 0, 200, 96, .1, {}); g.restore();
        }
        if (t > tBot + .55) {
          const u = ((t - (tBot + .55)) * .55) % 1, p = quadAt(botA, botC, botB, u);
          K.chip(g, p[0], p[1], .2, { fill: C.yellow });
        }
        const lp = seg(t, tLoop, tLoop + .35);
        if (lp > 0) {
          const a0 = (t - tLoop) * 2.4, r = 78, pts = Array.from({ length: 33 }, (_, k) => { const a = a0 + k / 32 * TAU * .8; return [960 + Math.cos(a) * r, 560 + Math.sin(a) * r]; });
          g.save(); g.translate(960, 560); const sc = back(lp, 1.8); g.scale(sc, sc); g.translate(-960, -560);
          K.inkLine(g, pts, { lw: 12, stroke: C.red, amp: .8 });
          const ae = a0 + TAU * .8; arrowHead(K, g, [960 + Math.cos(ae) * r, 560 + Math.sin(ae) * r], [-Math.sin(ae), Math.cos(ae)], 30);
          g.restore();
        }
      }
    };
  },

  // ============================================================ 4. critics vs NVIDIA's position (s038)
  'ch06_s038': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, TAU } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tCirc = K.wt(i, 'circular'), tFin = K.wt(i, 'financing:'), tYou = K.wt(i, 'you'), tMe = K.wt(i, 'me,'), tI = K.wt(i, 'I'), tYou2 = K.wt(i, 'you', 1), tIt = K.wt(i, 'It'), tStr = K.wt(i, 'stronger'), tApp = K.wt(i, 'appetite');
    K.ev(t0 + .05, 'paper', .8); K.ev(tCirc, 'pop', .9); K.ev(tYou, 'pencil', .6, { dur: tMe - tYou + .3 }); K.ev(tI, 'pencil', .6, { dur: tYou2 - tI + .3 });
    K.ev(tIt, 'type', .6); K.ev(tStr, 'type', .6); K.ev(tApp + .1, 'stamp', 1.1); K.shake(tApp + .1, 10, .35); K.ev(t0 + .6, 'paper', .6);
    const L1 = 'IT CAN MAKE DEMAND LOOK STRONGER', L2 = 'THAN END-USER APPETITE REALLY IS.';
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.035, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .55 });
        // left slip: the critics
        const SX = 130, SY = 225, SW = 1010, SH = 650;
        K.slip(g, SX, SY, SW, SH, { rot: -1.2, pin: C.red, p: seg(t, t0, t0 + .35) });
        if (t > t0 + .1) {
          g.save(); g.translate(SX + SW / 2, SY + SH / 2); g.rotate(-1.2 * Math.PI / 180); g.translate(-SX - SW / 2, -SY - SH / 2);
          K.chipTag(g, 'CRITICS CALL THIS', SX + 40, SY + 62, { p: seg(t, t0 + .1, t0 + .4), size: 30, fill: C.red, color: C.cream, rot: -2 });
          K.popText(g, 'CIRCULAR', SX + 50, SY + 200, { size: 104, t0: tCirc, shadow: C.cobalt, stagger: .04 });
          K.popText(g, 'FINANCING', SX + 50, SY + 310, { size: 104, t0: tFin, shadow: C.cobalt, stagger: .04 });
          K.handText(g, '“you buy from me,', SX + 60, SY + 405, { size: 64, color: C.cobalt, progress: seg(t, tYou - .05, tMe + .25) });
          K.handText(g, 'I invest in you.”', SX + 110, SY + 480, { size: 64, color: C.cobalt, progress: seg(t, tI - .05, tYou2 + .3) });
          // mini loop beside the quote
          const lp = seg(t, tYou2, tYou2 + .4);
          if (lp > 0) {
            const cx = SX + 900, cy = SY + 180, r = 62, a0 = (t - tYou2) * 2.2;
            const pts = Array.from({ length: 29 }, (_, k) => { const a = a0 + k / 28 * TAU * .78; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
            g.save(); g.translate(cx, cy); const sc = back(lp, 1.8); g.scale(sc, sc); g.translate(-cx, -cy);
            K.inkLine(g, pts, { lw: 10, stroke: C.red, amp: .7 });
            const ae = a0 + TAU * .78; arrowHead(K, g, [cx + Math.cos(ae) * r, cy + Math.sin(ae) * r], [-Math.sin(ae), Math.cos(ae)], 24);
            g.restore();
          }
          g.fillStyle = C.navy; g.globalAlpha = seg(t, tIt - .1, tIt + .1); g.fillRect(SX + 50, SY + 520, SW - 100, 4); g.globalAlpha = 1;
          const p1 = seg(t, tIt, tIt + .3), p2 = seg(t, tStr + .3, tStr + .6);
          if (p1 > 0) K.text(g, L1, SX + 50, SY + 572, { size: 34, family: F.mono, weight: 800, fill: C.navy, alpha: clamp(p1 * 2) });
          if (p2 > 0) K.text(g, L2, SX + 50, SY + 618, { size: 34, family: F.mono, weight: 800, fill: C.navy, alpha: clamp(p2 * 2) });
          g.restore();
        }
        K.stamp(g, 'CRITICS', SX + SW - 200, SY + 450, -9, tApp + .1, { size: 70 });
        // right slip: NVIDIA's position (its answer is the next scene; nothing is claimed here)
        const RX = 1250, RY = 300, RW = 540, RH = 470;
        K.chipTag(g, 'VS', 1195, 540, { p: seg(t, t0 + .55, t0 + .85), size: 40, family: F.bagel, weight: 400, fill: C.yellow, align: 'center', rot: -4 });
        K.slip(g, RX, RY, RW, RH, { rot: 2.5, pin: C.yellow, p: seg(t, t0 + .4, t0 + .75) });
        if (t > t0 + .5) {
          g.save(); g.translate(RX + RW / 2, RY + RH / 2); g.rotate(2.5 * Math.PI / 180);
          const a = seg(t, t0 + .5, t0 + .8);
          K.text(g, "NVIDIA'S", 0, -140, { size: 58, family: F.slab, fill: C.navy, align: 'center', alpha: a });
          K.text(g, 'POSITION', 0, -76, { size: 58, family: F.slab, fill: C.navy, align: 'center', alpha: a });
          g.fillStyle = C.navy; g.globalAlpha = a; g.fillRect(-RW / 2 + 50, -46, RW - 100, 4); g.globalAlpha = 1;
          const qp = back(seg(t, t0 + .8, t0 + 1.15), 1.8);
          if (qp > 0) { g.save(); g.translate(0, 130); g.scale(qp, qp); g.rotate(.08 * Math.sin(t * 2.2)); K.text(g, '?', 0, 0, { size: 230, family: F.bagel, fill: C.yellow, align: 'center', shadow: C.cobalt, sd: 9, stroke: C.navy, sw: 7 }); g.restore(); }
          g.restore();
        }
      }
    };
  },

  // ============================================================ 5. Cisco / Nortel: >10% customer financing, then the bubble pops (s042 + s043)
  'ch06_s042': (K, i, s) => {
    const { C, F, seg, eo, ei, eio, back, clamp, lerp, TAU, mulberry } = K;
    const j = i + 1, t0 = K.t0s(i), tB = K.t0s(j), t1 = K.t1s(j), val = String(s.stat.value);   // ">10%"
    const tFort = K.wt(i, 'Fortune'), tDot = K.wt(i, 'dot-com'), tCisco = K.wt(i, 'Cisco'), tNort = K.wt(i, 'Nortel'), tFin = K.wt(i, 'financing'), tCust = K.wt(i, 'customers');
    const tMore = K.wt(i, 'more'), tTen = K.wt(i, 'ten'), tPct = K.wt(i, 'percent'), tAnn = K.wt(i, 'annual');
    const tPop = K.wt(j, 'popped,'), tLoans = K.wt(j, 'loans'), tRev = K.wt(j, 'revenue'), tCol = K.wt(j, 'collapsed'), tTog = K.wt(j, 'together.');
    const n = K.nextExhibit();
    const [lab1, lab2] = String(s.stat.label).toUpperCase().split(/\s*·\s*/);   // CUSTOMER FINANCING VS ANNUAL REVENUE / CISCO & NORTEL, PRE DOT-COM CRASH
    K.ev(t0 + .05, 'paper', .8); K.ev(tDot, 'pop', .7); K.ev(tCisco, 'pop', .9); K.ev(tNort, 'pop', .9);
    K.ev(tFin, 'pencil', .6, { dur: .6 }); [tMore, tMore + .14, tTen, tPct].forEach(x => K.ev(x, 'tick', .8)); K.ev(tTen, 'hit', 1.1);
    K.ev(tPop - .02, 'hit', 1.4); K.flash(tPop, .4, .22); K.shake(tPop, 14, .35); K.ev(tLoans, 'tick', .7);
    K.ev(tCol, 'whoosh', .8); K.ev(tCol + .35, 'stamp', 1.4); K.shake(tCol + .35, 20, .5);
    const BC = [1370, 540], BR = 350;                                          // bubble
    const base = 800, top = 360, bars = [{ x: 1235, name: 'CISCO', tn: tCisco }, { x: 1505, name: 'NORTEL', tn: tNort }], bw = 150;
    const finFrac = .13;                                                       // drawn just over a tenth (">10%"); schematic, no absolute values
    const R = mulberry(42), frags = Array.from({ length: 34 }, () => ({ a: R() * TAU, d: .75 + R() * .5, r: 8 + R() * 16, v: 260 + R() * 420 }));
    return {
      span: 2, dark: false,
      cam: t => ({ x: 0, y: 0, z: t < tB ? lerp(1, 1.035, eio(seg(t, t0, tB))) : lerp(1.035, 1.0, eio(seg(t, tB, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: t < tB ? .5 : lerp(.5, .9, seg(t, tPop, tCol + .5)), edgeColor: t < tPop ? C.cobalt : C.red, halo: [520, 520, 700, .5] });
        K.exhibitTag(g, n, 110, 205, t0 + .1);
        // attribution
        K.chipTag(g, 'FORTUNE POINTED OUT', 110, 300, { p: seg(t, tFort, tFort + .3), size: 30, fill: C.card, rot: 1.5 });
        // the bubble (inflates while the narration builds, pops on "popped")
        const pop = t >= tPop, inflate = lerp(.75, 1, eio(seg(t, tDot - .2, tAnn + .5))), wob = 1 + .012 * Math.sin(t * 3.1);
        if (!pop && t > tDot - .2) {
          const r = BR * inflate * wob, a = seg(t, tDot - .2, tDot + .3);
          g.save(); g.globalAlpha = a;
          K.halftone(g, { x0: BC[0] - r - 20, y0: BC[1] - r - 20, w: r * 2 + 40, h: r * 2 + 40, step: 20, angle: 30, color: C.cobalt, f: (x, y) => { const d = Math.hypot(x - BC[0], y - BC[1]) / r; return d > 1 ? 0 : .15 + .7 * Math.pow(d, 5); }, maxK: .6 });
          K.inkEll(g, BC[0], BC[1], r, r, { fill: null, lw: 6, amp: 1.5 });
          K.inkLine(g, K.ellPts(BC[0] - r * .45, BC[1] - r * .5, r * .3, r * .18, 12, Math.PI * 1.05, Math.PI * 1.7), { lw: 9, stroke: C.cream, amp: .5 });
          g.restore();
          K.chipTag(g, 'JUST BEFORE THE DOT-COM CRASH', BC[0], BC[1] - r - 10, { p: seg(t, tDot, tDot + .3), size: 26, fill: C.yellow, align: 'center', rot: -2 });
        }
        if (pop) {                                                             // pop: burst + flying dots
          const q = seg(t, tPop, tPop + .6);
          if (q < 1) {
            g.save(); g.globalAlpha = 1 - q; K.starburst(g, BC[0], BC[1] - 40, 120 + 160 * q, 220 + 260 * q, 14, C.yellow, { rot: q * .6 }); g.restore();
            frags.forEach(f => { const d = BR * f.d + f.v * eo(q), x = BC[0] + Math.cos(f.a) * d, y = BC[1] + Math.sin(f.a) * d + 300 * q * q; K.DOT(g, x, y, f.r * (1 - q * .6), C.cobalt, C.navy, 3); });
          }
        }
        // the bars: annual revenue, with customer financing as their base
        const col = ei(seg(t, tCol, tCol + .45)), crack = t > tLoans ? 1 : 0;
        bars.forEach((b, k) => {
          const p = seg(t, b.tn, b.tn + .5); if (p <= 0) return;
          const h = (base - top) * eo(p), hc = lerp(h, h * .18, col), fh = (base - top) * finFrac;
          const tilt = col * (k ? .16 : -.12), dx = col * (k ? 40 : -30), jit = crack && col === 0 ? Math.sin(t * 50 + k) * 2.5 * (t < tLoans + .6 ? 1 : .3) : 0;
          g.save(); g.translate(b.x + dx + jit, base); g.rotate(tilt);
          K.inkRR(g, -bw / 2, -hc, bw, hc, 6, { fill: C.cobalt, lw: 6, amp: 1.2 });
          g.save(); g.beginPath(); g.rect(-bw / 2, -hc, bw, hc); g.clip(); K.halftone(g, { x0: -bw / 2, y0: -hc, w: bw, h: hc, step: 16, angle: 45, color: C.navy, f: (X) => .6 * clamp((X + bw / 2) / bw), maxK: .55 }); g.restore();
          const fp = seg(t, tFin, tFin + .5), fhh = Math.min(hc, fh) * fp;
          if (fhh > 0) {
            K.inkRR(g, -bw / 2, -fhh, bw, fhh, 4, { fill: C.red, lw: 6, amp: 1.2 });
            if (fp >= 1 && col === 0) K.text(g, 'FINANCING', 0, -fhh / 2 + 8, { size: 22, family: F.mono, weight: 800, fill: C.cream, align: 'center', alpha: seg(t, tFin + .4, tFin + .7) });
            if (crack) K.inkLine(g, [[-bw / 2 + 20, -fhh], [-10, -fhh * .45], [12, -fhh * .7], [bw / 2 - 18, -4]], { lw: 4, stroke: C.navy, amp: .6 });
          }
          if (col === 0 && t > tAnn) { g.save(); g.translate(0, -hc / 2 - fh / 2); g.rotate(-Math.PI / 2); K.text(g, 'ANNUAL REVENUE', 0, 10, { size: 28, family: F.mono, weight: 800, fill: C.cream, align: 'center', alpha: seg(t, tAnn, tAnn + .3) }); g.restore(); }
          g.restore();
          K.nameplate(g, b.x, base + 62, 220, 76, b.name, '', { alpha: clamp(p * 2), rot: k ? 1.5 : -1.5 });
        });
        // the number
        K.numeral(g, val, 520, 600, { size: 270, fill: C.red, dot: C.navy, times: [tMore, tTen, tTen + .14, tPct], tilt: -.015, step: 15 });
        K.chipTag(g, lab1, 520, 690, { p: seg(t, tAnn, tAnn + .3), size: 26, fill: C.card, align: 'center', rot: -1 });
        if (lab2) K.chipTag(g, lab2, 520, 760, { p: seg(t, tAnn + .15, tAnn + .45), size: 24, fill: C.card, align: 'center', rot: 1 });
        K.srcChip(g, s.source, 110, 900, { p: seg(t, tPct, tPct + .3) });
        // s043: collapse
        if (t > tLoans) K.chipTag(g, 'LOANS + REVENUE', BC[0], 230, { p: seg(t, tRev, tRev + .3), size: 30, fill: C.red, color: C.cream, align: 'center', rot: 2 });
        K.stamp(g, 'COLLAPSED', BC[0], BC[1] + 20, -8, tCol + .35, { size: 104 });
      }
    };
  },

  // ============================================================ 6. DeepSeek day: ticker, -17 %, -$589B (s045 + s046 + s047)
  'ch06_s045': (K, i, s) => {
    const { C, F, seg, eo, ei, eio, back, clamp, lerp } = K;
    const j = i + 1, k = i + 2, Sj = K.S[j], Sk = K.S[k];
    const t0 = K.t0s(i), tJ = K.t0s(j), tK = K.t0s(k), t1 = K.t1s(k);
    const tJumpy = K.wt(i, 'jumpy.'), tJan = K.wt(i, 'January'), t27 = K.wt(i, '27th'), t2025 = K.wt(i, '2025'), tChin = K.wt(i, 'Chinese'), tDeep = K.wt(i, 'DeepSeek'), tClaim = K.wt(i, 'claimed'), tComp = K.wt(i, 'competitive'), tFrac = K.wt(i, 'fraction');
    const tFell = K.wt(j, 'fell'), t17 = K.wt(j, 'seventeen'), tPct = K.wt(j, 'percent'), tOne = K.wt(j, 'one');
    const tFive = K.wt(k, 'Five'), tHun = K.wt(k, 'hundred'), t89 = K.wt(k, 'eighty-nine'), tBil = K.wt(k, 'billion'), tDis = K.wt(k, 'disappeared,'), tLarg = K.wt(k, 'largest'), tUS = K.wt(k, 'US'), tHist = K.wt(k, 'history');
    const v17 = String(Sj.stat.value), v589 = String(Sk.stat.value);           // "−17%", "−$589B"
    const lab17 = String(Sj.stat.label).toUpperCase(), lab589 = String(Sk.stat.label).toUpperCase();
    const n1 = K.nextExhibit(), n2 = K.nextExhibit();
    K.ev(t0 + .05, 'pop', .8); K.ev(tJan, 'tick', .8); K.ev(t27, 'tick', .8); K.ev(t2025, 'tick', .9); K.ev(tDeep, 'pop', 1); K.ev(tClaim, 'paper', .8); K.ev(tComp, 'type', .6); K.ev(tFrac, 'type', .6);
    K.ev(tFell - .2, 'whoosh', .9); K.ev(t17, 'hit', 1.4); K.ev(t17 + .03, 'stamp', 1.5); K.shake(t17 + .03, 24, .55); K.flash(t17 + .03, .45, .25); K.ev(tPct, 'tick', .8);
    K.ev(tK - .05, 'whoosh', .7); [tFive, tFive + .12, tHun, t89, t89 + .2, tBil].forEach(x => K.ev(x, 'tick', .8)); K.ev(tFive, 'hit', 1.2); K.ev(tDis, 'hit', .9); K.shake(tDis, 8, .3);
    K.ev(tLarg, 'pop', .8); K.ev(tHist, 'stamp', 1.1); K.shake(tHist, 10, .35);
    const dates = [['JANUARY', tJan], ['27TH', t27], ['2025', t2025]];
    return {
      span: 3, dark: false,
      cam: t => ({ x: t < tJ ? lerp(40, -40, eio(seg(t, t0, tJ))) : 0, y: 0, z: t < tJ ? 1.02 : t < tK ? lerp(1.0, 1.05, eio(seg(t, tJ, tK))) : lerp(1.06, 1.0, eio(seg(t, tK, t1))), r: 0 }),
      draw(g, t) {
        const red = t >= tFell;
        K.bgPaper(g, { edge: t < tJ ? .5 : lerp(.6, .95, seg(t, tJ, t17 + .6)), edgeColor: red ? C.red : C.cobalt, halo: t < tJ ? [1390, 520, 700, .45] : null, haloColor: C.yellow });
        // ---- the date: big in phase 1, a dateline afterwards
        const dk = eio(seg(t, tFell - .35, tFell + .1));
        let dx = lerp(110, 110, dk);
        dates.forEach(([str, tc]) => {
          const size = lerp(66, 34, dk), y = lerp(330, 290, dk);
          const r = K.chipTag(g, str, dx, y, { p: seg(t, tc, tc + .3), size, family: F.bagel, weight: 400, fill: C.yellow, rot: -2.5 + (str.length % 3) });
          dx += K.measure(str, size, F.bagel) + str.length + 44 + lerp(26, 14, dk);
        });
        // ---- phase 1: how jumpy; DeepSeek's claim (slides off as the stock falls)
        const off = eo(seg(t, tFell - .35, tFell + .05));
        if (off < 1) {
          g.save(); g.globalAlpha = 1 - off;
          g.save(); g.translate(-off * 900, 0);
          K.popText(g, 'HOW', 110, 545, { size: 130, t0: t0 + .3, shadow: C.cobalt, stagger: .05 });
          K.popText(g, 'JUMPY.', 110, 685, { size: 130, t0: tJumpy, shadow: C.red, stagger: .05, fill: C.navy });
          g.restore();
          g.save(); g.translate(off * 900, 0);
          K.nameplate(g, 1400, 300, 600, 130, 'DEEPSEEK', 'CHINESE STARTUP', { alpha: seg(t, tChin, tChin + .3) * clamp((t - tDeep + .4) * 3) , rot: 1.5 });
          const SX = 1010, SY = 410, SW = 780, SH = 300;
          K.slip(g, SX, SY, SW, SH, { rot: -1.5, pin: C.red, p: seg(t, tClaim, tClaim + .35) });
          if (t > tClaim) {
            g.save(); g.translate(SX + SW / 2, SY + SH / 2); g.rotate(-1.5 * Math.PI / 180); g.translate(-SX - SW / 2, -SY - SH / 2);
            K.chipTag(g, 'CLAIMED', SX + 30, SY + 60, { p: seg(t, tClaim, tClaim + .3), size: 30, fill: C.red, color: C.cream, rot: -3 });
            K.text(g, 'TRAINED A COMPETITIVE', SX + 50, SY + 150, { size: 44, family: F.sans, fill: C.navy, alpha: clamp(seg(t, tComp - .1, tComp + .2) * 2) });
            K.text(g, 'AI MODEL FOR A FRACTION', SX + 50, SY + 205, { size: 44, family: F.sans, fill: C.navy, alpha: clamp(seg(t, tComp + .3, tComp + .6) * 2) });
            K.text(g, 'OF THE USUAL COST', SX + 50, SY + 260, { size: 44, family: F.sans, fill: C.red, alpha: clamp(seg(t, tFrac, tFrac + .3) * 2) });
            g.restore();
          }
          g.restore();
          g.restore();
        }
        // ---- the ticker tape: navy and jittery, red once it falls
        const tStr = t < t17 ? 'NVDA ▲  NVDA ▼  NVDA ▲  NVDA ▼  ' : 'NVDA ' + v17 + ' ▼   NVDA ' + v17 + ' ▼   ';
        ticker(K, g, 790, tStr, red ? 300 : 170, { fill: red ? C.red : C.navy, color: C.cream, t, rot: red ? -2.6 : -2, alpha: seg(t, t0 + .2, t0 + .6) * (1 - seg(t, tK, tK + .4)) });
        // ---- phase 2: -17 % slams in on "seventeen"
        if (t >= tJ) {
          const mk = eio(seg(t, tK, tK + .5));                                // moves to the corner for phase 3
          const cx = lerp(820, 1560, mk), cy = lerp(620, 330, mk), sc = lerp(1, .42, mk);
          if (mk < 1) K.exhibitTag(g, n1, 1810, 205, tJ + .05, { fill: C.red, color: C.cream, align: 'right' });
          K.numeral(g, v17, cx, cy, { size: 330, fill: C.red, dot: C.navy, times: [t17, t17 + .08, t17 + .16, tPct], tilt: .03, scale: sc, step: 16 });
          const sa = 1 - seg(t, tK, tK + .3);
          if (sa > 0) {
            K.stamp(g, 'IN ONE DAY', 1500, 480, 7, t17 + .03, { size: 70, alpha: sa });
            K.chipTag(g, lab17, 960, 690, { p: seg(t, tOne, tOne + .25) * sa, size: 32, fill: C.card, align: 'center', rot: -1 });
            K.srcChip(g, Sj.source, 110, 905, { p: seg(t, tPct, tPct + .3) * sa });
          }
        }
        // ---- phase 3: -$589B
        if (t >= tK) {
          K.exhibitTag(g, n2, 110, 205, tK + .05, { fill: C.red, color: C.cream });
          const times = [tFive, tFive + .12, tHun, t89, t89 + .2, tBil];
          const dj = t > tDis && t < tDis + .4 ? Math.sin(t * 70) * 6 * (1 - seg(t, tDis, tDis + .4)) : 0;
          // numeral without the unit letter; the "B" in slab (pilot A5 idiom) so it can't read as an 8
          const unit = /[A-Z]$/.test(v589) ? v589.slice(-1) : '', numStr = unit ? v589.slice(0, -1) : v589;
          const nsz = 290, usz = 250, w1 = K.measure(numStr, nsz, F.bagel), w2 = unit ? K.measure(unit, usz, F.slab) : 0, gap = 20;
          const x0 = 900 - (w1 + gap + w2) / 2 + dj;
          K.numeral(g, numStr, x0, 610, { size: nsz, align: 'left', fill: C.red, dot: C.navy, times: times.slice(0, numStr.length), tilt: -.012, step: 16 });
          if (unit) K.popText(g, unit, x0 + w1 + gap, 610, { size: usz, family: F.slab, t0: tBil, fill: C.navy, shadow: C.cobalt, stagger: .05 });
          K.handText(g, 'disappeared', x0 + w1 + gap + w2 + 24, 610, { size: 60, color: C.red, progress: seg(t, tDis, tDis + .5) });
          K.chipTag(g, lab589, 960, 700, { p: seg(t, tLarg, tLarg + .3), size: 34, fill: C.card, align: 'center', rot: -1 });
          K.stamp(g, 'US STOCK-MARKET HISTORY', 960, 800, -3, tHist, { size: 50 });
          K.srcChip(g, Sk.source, 110, 905, { p: seg(t, tLarg + .2, tLarg + .5) });
        }
      }
    };
  },
};

// Hand-designed scenes for the origin chapters (ch03 school + Denny's, ch04 founding + near-death, ch05 CPU/GPU + AlexNet).
// See DESIGN-API.md. Every on-screen number/claim comes from the scene's own text/stat/source.

// ---------------------------------------------------------------- shared bits
const quadPt = (a, c, b, t) => { const u = 1 - t; return [u * u * a[0] + 2 * u * t * c[0] + t * t * b[0], u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]]; };

// halftone tile floor (perspective) from y0 (back) to y1 (front)
function tileFloor(K, g, y0, y1, { x0 = -120, x1 = 2040, vx = 960, color = K.C.cobalt } = {}) {
  const { C, halftone, clamp } = K;
  g.save();
  g.fillStyle = C.card; g.fillRect(x0, y0, x1 - x0, y1 - y0 + 200);
  g.beginPath(); g.rect(x0, y0, x1 - x0, y1 - y0 + 200); g.clip();
  halftone(g, { x0, y0, w: x1 - x0, h: y1 - y0 + 200, step: 18, angle: 45, color, f: (x, y) => .12 + .55 * clamp((y - y0) / (y1 - y0 + 120)), maxK: .55, alpha: .55 });
  g.strokeStyle = C.navy; g.lineCap = 'round';
  const n = 7;
  for (let k = 0; k <= n; k++) { const y = y0 + (y1 + 120 - y0) * Math.pow(k / n, 1.55); g.lineWidth = 2 + 3 * k / n; g.beginPath(); g.moveTo(x0, y); g.lineTo(x1, y); g.stroke(); }
  const vy = y0 - 700;
  for (let j = -14; j <= 14; j++) { const xb = vx + j * 190; const xa = vx + (xb - vx) * (y0 - vy) / (y1 + 120 - vy); g.lineWidth = 3; g.beginPath(); g.moveTo(xa, y0); g.lineTo(xb, y1 + 120); g.stroke(); }
  g.lineWidth = 6; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y0); g.stroke();
  g.restore();
}

// a stylised graphics card (side view), origin top-left, w x h
function gpuCard(K, g, x, y, w, h, t, label, { glow = 0 } = {}) {
  const { C, F, inkRR, inkEll, ink, text, halftone, clamp, TAU, DOT } = K;
  // bracket
  inkRR(g, x - 34, y - 10, 40, h + 40, 6, { fill: C.pale, lw: 6, amp: 1 });
  // PCB strip + gold fingers
  inkRR(g, x, y + h - 26, w, 44, 6, { fill: C.navy, lw: 6, amp: 1 });
  for (let k = 0; k < 14; k++) { g.fillStyle = C.yellow; g.fillRect(x + w * .22 + k * 22, y + h + 18, 14, 22); }
  g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(x + w * .22 - 6, y + h + 16, 14 * 22 + 4, 26);
  // shroud
  inkRR(g, x, y, w, h, 22, { fill: C.cobalt, lw: 8, amp: 1.6 });
  g.save(); g.beginPath(); g.roundRect(x, y, w, h, 22); g.clip();
  halftone(g, { x0: x, y0: y, w, h, step: 16, angle: 45, color: C.navy, f: (X, Y) => .55 * clamp((Y - y) / h), maxK: .55 });
  g.restore();
  // fans
  const fr = h * .36;
  for (const fx of [x + w * .3, x + w * .62]) {
    const fy = y + h * .47;
    inkEll(g, fx, fy, fr, fr, { fill: C.navy, lw: 6, amp: 1.2 });
    g.save(); g.translate(fx, fy); g.rotate(t * 7 + fx * .01);
    for (let b = 0; b < 7; b++) { g.rotate(TAU / 7); g.fillStyle = C.pale; g.beginPath(); g.ellipse(fr * .5, 0, fr * .42, fr * .14, .5, 0, TAU); g.fill(); }
    g.restore();
    DOT(g, fx, fy, fr * .24, C.yellow, C.navy, 4);
  }
  // label plate
  inkRR(g, x + w * .8 - 70, y + h * .26, 150, h * .42, 8, { fill: C.card, lw: 5, amp: 1 });
  text(g, label, x + w * .8 + 5, y + h * .47 + 4, { size: Math.min(34, h * .17), family: F.mono, weight: 800, fill: C.navy, align: 'center' });
  text(g, 'GTX', x + w * .8 + 5, y + h * .47 - 26, { size: Math.min(22, h * .11), family: F.mono, weight: 800, fill: C.cobalt, align: 'center' });
  if (glow > 0) { g.save(); g.globalAlpha = glow; g.fillStyle = C.yellow; g.fillRect(x + 16, y + h - 14, w - 32, 8); g.restore(); }
}

export default {
  // ================================================================ ch03_s006: bullied; cleaning the bathrooms
  'ch03_s006': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, figure, mop, bucket, halftone, radial, pencilStroke, inkRR } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tBul = K.wt(i, 'bullied'), tJob = K.wt(i, 'job'), tClean = K.wt(i, 'cleaning'), tBath = K.wt(i, 'bathrooms.');
    K.ev(t0 + .05, 'pop', .6); K.ev(tBul, 'hit', 1); K.shake(tBul + .03, 8, .3);
    K.ev(tJob, 'pop', .8); K.ev(tClean, 'pop', .9); K.ev(tClean + .2, 'pencil', .7, { dur: .9 }); K.ev(tBath, 'stamp', 1);
    return {
      dark: false,
      cam: t => ({ x: lerp(40, -40, eio(seg(t, t0, t1))), y: 0, z: lerp(1, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .6, edgeColor: C.cobalt });
        // wall tiles
        g.save(); g.strokeStyle = C.pale; g.lineWidth = 3;
        for (let y = 170; y < 690; y += 72) { g.beginPath(); g.moveTo(-100, y); g.lineTo(2020, y); g.stroke(); }
        for (let x = 30; x < 2000; x += 72) { g.beginPath(); g.moveTo(x, 150); g.lineTo(x, 690); g.stroke(); }
        g.restore();
        tileFloor(K, g, 690, 930);
        // lonely spotlight + small figure
        halftone(g, { x0: 900, y0: 250, w: 900, h: 750, step: 20, angle: 15, color: C.yellow, f: radial(1300, 760, 430, 1.3), alpha: .7 });
        g.save(); g.globalAlpha = .25; g.fillStyle = C.navy; g.beginPath(); g.ellipse(1300, 885, 150, 24, 0, 0, Math.PI * 2); g.fill(); g.restore();
        const pf = back(seg(t, t0, t0 + .45), 1.5), shrink = lerp(1, .9, eio(seg(t, tBul, tBul + .6)));
        g.save(); g.translate(1300, 880); g.scale(pf * shrink, pf * shrink);
        figure(g, 0, 0, .5, { suit: C.cobalt, tie: C.pale });
        g.restore();
        // the mop (in his hand) and the bucket, from "cleaning"
        const pm = back(seg(t, tClean - .15, tClean + .3), 1.6);
        if (pm > 0) {
          const sw = Math.sin((t - tClean) * 4.2) * .22 * clamp((t - tClean) * 3);
          g.save(); g.translate(1230, 680); g.scale(pm, pm); g.translate(-1230, -680);
          mop(g, 1170 + Math.sin((t - tClean) * 4.2) * 30, 830, 1, sw - .1);
          g.restore();
          // wet streaks on the tiles
          const wp = seg(t, tClean + .2, tClean + 1.4);
          pencilStroke(g, [[980, 905], [1060, 925], [1150, 915], [1230, 930], [1330, 920]], { progress: wp, width: 7, color: C.cobalt, seed: 4, alpha: .7 });
          pencilStroke(g, [[1010, 940], [1120, 950], [1210, 942]], { progress: seg(t, tClean + .6, tClean + 1.6), width: 5, color: C.cobalt, seed: 6, alpha: .55 });
        }
        const pb = back(seg(t, tClean + .1, tClean + .45), 1.8);
        if (pb > 0) { g.save(); g.translate(1530, 900); g.scale(pb, pb); bucket(g, 0, 0, 1.15); g.restore(); }
        // left column: claim (attributed), then the job
        const exA = tJob - .15;
        chipTag(g, 'HE HAS SAID:', 110, 235, { p: seg(t, t0 + .1, t0 + .4) * (1 - seg(t, exA, exA + .2)), size: 32, fill: C.card, rot: -2 });
        popText(g, 'BADLY', 110, 410, { size: 130, t0: K.wt(i, 'badly'), fill: C.navy, shadow: C.cobalt, exit: exA });
        popText(g, 'BULLIED', 110, 560, { size: 150, t0: tBul, fill: C.red, shadow: C.navy, exit: exA, stagger: .05 });
        chipTag(g, 'HIS JOB AT SCHOOL:', 110, 235, { p: seg(t, tJob, tJob + .3), size: 32, fill: C.yellow, rot: -2 });
        popText(g, 'CLEANING', 110, 420, { size: 130, t0: tClean, fill: C.navy, shadow: C.cobalt, stagger: .045 });
        popText(g, 'THE', 110, 520, { size: 70, t0: tClean + .3, fill: C.navy, shadow: C.cobalt });
        popText(g, 'BATHROOMS', 110, 655, { size: 128, t0: tBath, fill: C.cobalt, shadow: C.navy, stagger: .045 });
      }
    };
  },

  // ================================================================ ch03_s012: age 15, Denny's dishwasher & busboy
  'ch03_s012': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, plate, inkRR, halftone, radial, handText, starburst, drawPencil } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tAge = K.wt(i, 'fifteen'), tDen = K.wt(i, "Denny's"), tWash = K.wt(i, 'washing'), tBus = K.wt(i, 'busing'), tHe = K.wt(i, "He'd"), tBest = K.wt(i, 'best'), tDish = K.wt(i, 'dishwasher'), tHad = K.wt(i, 'had.');
    const N = 13, pStep = (tHe - tWash) / N, plateT = Array.from({ length: N }, (_, k) => tWash + k * pStep);
    K.ev(tAge, 'hit', 1); K.ev(tDen, 'stamp', .8); K.ev(tWash, 'pop', .8); K.ev(tBus, 'pop', .8);
    plateT.forEach((x, k) => K.ev(x + .12, 'tick', .45));
    K.ev(tHe, 'pencil', .8, { dur: 1.6 }); K.ev(tBest, 'pop', 1);
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.05, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [1400, 560, 650, .6] });
        // counter
        const pc = eo(seg(t, t0, t0 + .4));
        g.save(); g.translate(0, (1 - pc) * 300);
        inkRR(g, 1100, 852, 640, 48, 10, { fill: C.red, lw: 7, amp: 1.4 });
        inkRR(g, 1130, 898, 580, 60, 6, { fill: C.cobalt, lw: 6, amp: 1.2 });
        g.restore();
        // growing plate stack
        for (let k = 0; k < N; k++) {
          const q = seg(t, plateT[k], plateT[k] + .28); if (q <= 0) continue;
          const y = 838 - k * 34 - (1 - eo(q)) * 260, x = 1420 + Math.sin(k * 1.7) * 9;
          g.save(); g.globalAlpha = clamp(q * 4); plate(g, x, y, 360, (k % 2 ? .02 : -.02)); g.restore();
        }
        // "best" starburst on the stack
        const pbst = back(seg(t, tBest, tBest + .35), 2);
        if (pbst > 0) { g.save(); g.translate(1680, 330); g.scale(pbst, pbst); starburst(g, 0, 0, 82, 118, 12, C.yellow, { rot: t * .3 }); text(g, 'BEST', 0, 17, { size: 50, family: F.bagel, fill: C.red, align: 'center' }); g.restore(); }
        // left column
        chipTag(g, 'AGE 15', 110, 250, { p: seg(t, tAge, tAge + .3), size: 64, family: F.bagel, weight: 400, fill: C.yellow, rot: -3 });
        popText(g, "DENNY'S", 110, 470, { size: 150, t0: tDen, fill: C.red, shadow: C.navy, stagger: .05 });
        chipTag(g, 'WASHING DISHES', 116, 570, { p: seg(t, tWash, tWash + .3), size: 38, fill: C.card, rot: -1.5 });
        chipTag(g, 'BUSING TABLES', 116, 652, { p: seg(t, tBus, tBus + .3), size: 38, fill: C.card, rot: 1.5 });
        // his own words, pencilled
        chipTag(g, "HE'D LATER CALL HIMSELF", 116, 742, { p: seg(t, tHe, tHe + .3), size: 26, fill: C.navy, color: C.cream, rot: -1 });
        const hp = seg(t, tHe + .25, tHad + .3);
        const h1 = handText(g, '"the best dishwasher', 112, 818, { size: 64, color: C.cobalt, progress: clamp(hp * 1.8) });
        const h2 = handText(g, 'they ever had."', 150, 884, { size: 64, color: C.cobalt, progress: clamp(hp * 1.8 - .8) });
        if (hp > 0 && t < tHad + .45) drawPencil(g, { tip: hp < .55 ? h1.tip : h2.tip, lead: 'blue', lift: .05, alpha: 1 - seg(t, tHad + .15, tHad + .45), scale: .8 });
      }
    };
  },

  // ================================================================ ch04_s003: the Denny's booth, bottomless coffee
  'ch04_s003': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, figure, inkRR, inkEll, ink, inkLine, halftone, radial, handText, DOT, TAU } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tMet = K.wt(i, 'met'), tDen = K.wt(i, "Denny's"), tSJ = K.wt(i, 'San'), tBooth = K.wt(i, 'booth'), tBot = K.wt(i, 'bottomless'), tCof = K.wt(i, 'coffee'), tAs = K.wt(i, 'as'), tNo = K.wt(i, 'no'), tOut = K.wt(i, 'out.');
    [0, 1, 2].forEach(k => K.ev(tMet + k * .12, 'pop', .7)); K.ev(tDen, 'stamp', .8); K.ev(tSJ, 'pop', .8); K.ev(tBot, 'whoosh', .5); K.ev(tAs, 'pencil', .8, { dur: 1.6 });
    const POUR = 1.7; // refill cycle (s)
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.05, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .3, halo: [1180, 520, 760, .55] });
        // diner window band behind
        const pw = eo(seg(t, t0, t0 + .4));
        g.save(); g.globalAlpha = pw;
        inkRR(g, 760, 200, 840, 170, 10, { fill: C.card, lw: 6, amp: 1.2 });
        g.save(); g.beginPath(); g.rect(760, 200, 840, 170); g.clip(); halftone(g, { x0: 760, y0: 200, w: 840, h: 170, step: 16, angle: 15, color: C.cobalt, f: (X, Y) => .25 + .35 * (Y - 200) / 170, maxK: .5 }); g.restore();
        for (let k = 1; k < 4; k++) inkLine(g, [[760 + k * 210, 200], [760 + k * 210, 370]], { lw: 5 });
        g.restore();
        // booth back (red, tufted)
        const pb = back(seg(t, t0 + .05, t0 + .5), 1.5);
        g.save(); g.translate(1180, 800); g.scale(1, pb); g.translate(-1180, -800);
        inkRR(g, 650, 400, 1060, 420, 60, { fill: C.red, lw: 8, amp: 1.8 });
        g.save(); g.beginPath(); g.roundRect(650, 400, 1060, 420, 60); g.clip();
        halftone(g, { x0: 650, y0: 400, w: 1060, h: 420, step: 17, angle: 45, color: C.navy, f: (X, Y) => .45 * clamp((Y - 400) / 420), maxK: .5 });
        g.restore();
        for (let k = 1; k < 5; k++) inkLine(g, [[650 + k * 212, 420], [650 + k * 212, 800]], { lw: 4, stroke: '#8c1f1a' });
        g.restore();
        // three engineers
        const suits = [C.cobalt, C.yellow, C.cobalt], ties = [C.yellow, C.red, C.card];
        [920, 1180, 1440].forEach((x, k) => {
          const q = back(seg(t, tMet + k * .12, tMet + k * .12 + .35), 1.6); if (q <= 0) return;
          g.save(); g.translate(x, 805); g.scale(q, q); figure(g, 0, 0, .62, { sit: 1, suit: suits[k], tie: ties[k] }); g.restore();
        });
        // table
        inkRR(g, 600, 735, 1160, 40, 12, { fill: C.card, lw: 8, amp: 1.4 });
        inkRR(g, 640, 772, 1080, 150, 8, { fill: C.cobalt, lw: 7, amp: 1.4 });
        g.save(); g.beginPath(); g.rect(640, 772, 1080, 150); g.clip();
        halftone(g, { x0: 640, y0: 772, w: 1080, h: 150, step: 16, angle: 45, color: C.navy, f: (X, Y) => .3 + .4 * clamp((Y - 772) / 150), maxK: .55 }); g.restore();
        // small mugs for the other two
        for (const mx of [890, 1170]) { const q = back(seg(t, tBooth, tBooth + .3), 1.6); if (q > 0) { g.save(); g.translate(mx, 738); g.scale(q, q); inkRR(g, -34, -62, 68, 62, 10, { fill: C.card, lw: 5, amp: 1 }); inkEll(g, 40, -32, 14, 18, { lw: 5 }); g.restore(); } }
        // hero mug, refilled over and over
        const pm = back(seg(t, tBooth, tBooth + .35), 1.7);
        if (pm > 0) {
          const mx = 1615, my = 738, mw = 104, mh = 104;
          const ph = t < tCof ? 0 : ((t - tCof) % POUR) / POUR, pouring = t >= tCof && ph < .6;
          const lvl = t < tCof ? .25 : (pouring ? lerp(.2, .92, eo(ph / .6)) : lerp(.92, .2, eio((ph - .6) / .4)));
          g.save(); g.translate(mx, my); g.scale(pm, pm);
          inkEll(g, mw / 2 + 12, -mh * .5, 26, 34, { lw: 9 });
          g.save(); g.beginPath(); g.roundRect(-mw / 2, -mh, mw, mh, 14); g.clip();
          g.fillStyle = C.card; g.fillRect(-mw / 2, -mh, mw, mh);
          g.fillStyle = C.navy; g.fillRect(-mw / 2, -mh * lvl, mw, mh * lvl);
          g.restore();
          inkRR(g, -mw / 2, -mh, mw, mh, 14, { lw: 8, amp: 1.2 });
          text(g, 'COFFEE', 0, -mh * .5 + 9, { size: 22, family: F.mono, weight: 800, fill: lvl > .55 ? C.cream : C.navy, align: 'center' });
          // steam
          for (let k = 0; k < 3; k++) { const yy = -mh - 20 - ((t * 60 + k * 40) % 120); g.save(); g.globalAlpha = .55 * (1 - ((t * 60 + k * 40) % 120) / 120); inkLine(g, [[-30 + k * 30, yy + 40], [-20 + k * 30 + Math.sin(t * 3 + k) * 8, yy + 20], [-30 + k * 30, yy]], { lw: 5, stroke: C.cobalt, boil: false }); g.restore(); }
          g.restore();
          // the pot
          if (t >= tCof - .2) {
            const tilt = pouring ? eo(clamp(ph / .1)) * (1 - seg(ph, .52, .6)) : 0, come = back(seg(t, tCof - .2, tCof + .1), 1.4);
            g.save(); g.translate(mx + 95, my - mh - 120 - (1 - come) * 200 - (1 - tilt) * 40); g.rotate(-.75 * tilt); g.scale(.85, .85);
            ink(g, [[-30, -10], [70, -10], [86, 60], [-46, 60]], { fill: C.card, lw: 6, amp: 1 });
            ink(g, [[-46, 60], [86, 60], [90, 110], [-50, 110]], { fill: C.red, lw: 6, amp: 1 });
            ink(g, [[-30, -10], [-62, -28], [-56, 6]], { fill: C.card, lw: 6, amp: 1 });
            inkRR(g, 74, 6, 34, 70, 14, { lw: 7 });
            g.restore();
            if (pouring && tilt > .6) { g.save(); g.strokeStyle = C.navy; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(mx + 30, my - mh - 132); g.quadraticCurveTo(mx + 10, my - mh - 70, mx + 4, my - mh * lvl - 4); g.stroke(); g.restore(); }
          }
        }
        // left column
        chipTag(g, "DENNY'S", 110, 250, { p: seg(t, tDen, tDen + .3), size: 54, family: F.slab, weight: 400, fill: C.red, color: C.cream, rot: -3 });
        chipTag(g, 'SAN JOSE', 116, 345, { p: seg(t, tSJ, tSJ + .3), size: 40, fill: C.yellow, rot: 2 });
        popText(g, 'BOTTOMLESS', 110, 500, { size: 66, t0: tBot, fill: C.navy, shadow: C.cobalt, stagger: .035 });
        popText(g, 'COFFEE', 110, 580, { size: 66, t0: tCof, fill: C.navy, shadow: C.cobalt, stagger: .04 });
        chipTag(g, 'AS HE PUT IT:', 116, 680, { p: seg(t, tAs, tAs + .3), size: 26, fill: C.navy, color: C.cream, rot: -1 });
        handText(g, '"no one would', 108, 770, { size: 60, color: C.cobalt, progress: seg(t, tNo - .1, tNo + .45) });
        handText(g, 'chase you out."', 108, 840, { size: 60, color: C.cobalt, progress: seg(t, tNo + .4, tOut + .45) });
      }
    };
  },

  // ================================================================ ch04_s011: roughly thirty days of cash left (stat)
  'ch04_s011': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, inkRR, inkEll, ink, halftone, numeral, measure, DOT, TAU } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), n = K.nextExhibit();
    const val = String(s.stat.value), lab = String(s.stat.label).toUpperCase();
    const tSega = K.wt(i, 'Sega'), tNeed = K.wt(i, 'needed.'), t90 = K.wt(i, '1990s,'), tNV = K.wt(i, 'NVIDIA'), tTh = K.wt(i, 'thirty'), tDays = K.wt(i, 'days'), tCash = K.wt(i, 'cash'), tLeft = K.wt(i, 'left.');
    // blank pages fly off from "1990s" until "thirty"; then a countdown from 30
    const blanks = []; { const step = .3, m = Math.max(1, Math.floor((tTh - t90 - .1) / step)); for (let k = 0; k < m; k++) blanks.push(tTh - .05 - (m - 1 - k) * step); }
    blanks.forEach(x => K.ev(x, 'paper', .5)); K.ev(tLeft + .3, 'paper', .5);
    K.ev(tNeed, 'stamp', .9); K.ev(tTh, 'hit', 1.2); K.shake(tTh + .03, 10, .35); K.ev(tCash, 'tick', .8);
    const num0 = parseInt(val.replace(/[^0-9]/g, ''), 10) || 30;
    const size = Math.min(230, Math.floor(230 * 760 / Math.max(1, measure(val, 230, F.bagel))));
    const vt = [...val].map((c, k) => k < 3 ? tTh - .05 + k * .08 : tDays + (k - 3) * .06);
    // calendar geometry
    const CX = 560, TOP = 250, CW = 520, CH = 560;
    const page = (g, num, { rot = 0, dx = 0, dy = 0, alpha = 1 } = {}) => {
      g.save(); g.globalAlpha *= alpha; g.translate(CX + dx, TOP + 40 + dy); g.rotate(rot);
      inkRR(g, -CW / 2, 0, CW, CH, 10, { fill: C.card, lw: 7, amp: 1.3 });
      g.fillStyle = C.red; g.fillRect(-CW / 2 + 4, 4, CW - 8, 70);
      text(g, 'DAYS OF CASH', 0, 52, { size: 36, family: F.mono, weight: 800, fill: C.cream, align: 'center' });
      if (num === '') { g.save(); g.strokeStyle = C.pale; g.lineWidth = 4; for (let k = 0; k < 7; k++) { g.beginPath(); g.moveTo(-CW / 2 + 50, 150 + k * 52); g.lineTo(CW / 2 - 50, 150 + k * 52); g.stroke(); } g.restore(); }
      else { text(g, String(num), 6, CH * .72 + 8, { size: 300, family: F.bagel, fill: C.cobalt, align: 'center' }); text(g, String(num), 0, CH * .72, { size: 300, family: F.bagel, fill: num <= 27 ? C.red : C.navy, align: 'center' }); text(g, 'LEFT', 0, CH - 40, { size: 40, family: F.mono, weight: 800, fill: C.navy, align: 'center' }); }
      g.restore();
    };
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: lerp(1, 1.05, eio(seg(t, t0, t1))), r: t > tTh ? Math.sin(t * 38) * .0012 * Math.exp(-(t - tTh) * 3) : 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: lerp(.5, .9, seg(t, tTh, tLeft + .5)), edgeColor: t < tTh ? C.cobalt : C.red, halo: [1350, 540, 700, .55] });
        K.exhibitTag(g, n, 110, 205, t0);
        // calendar pad
        const pc = back(seg(t, t0 + .1, t0 + .5), 1.5);
        g.save(); g.translate(CX, TOP + 300); g.scale(pc, pc); g.translate(-CX, -(TOP + 300));
        for (let k = 3; k >= 1; k--) inkRR(g, CX - CW / 2 + k * 6, TOP + 40 + k * 8, CW, CH, 10, { fill: C.pale, lw: 5, amp: 1 });
        const topNum = t < tTh - .05 ? '' : num0;
        const flut = t > tLeft ? Math.sin((t - tLeft) * 9) * .018 * clamp((t - tLeft) * 2) * (.6 + .4 * Math.sin((t - tLeft) * 2.3)) : 0;   // the page flutters, it stays on 30
        page(g, topNum, { rot: flut });
        // binding
        inkRR(g, CX - CW / 2 - 16, TOP, CW + 32, 60, 14, { fill: C.navy, lw: 7, amp: 1.2 });
        for (const rx of [-150, 0, 150]) DOT(g, CX + rx, TOP + 30, 14, C.yellow, C.navy, 5);
        g.restore();
        // flying pages (drawn above the pad)
        const fly = (tf, num, k) => {
          const p = seg(t, tf, tf + .8); if (p <= 0 || p >= 1) return;
          page(g, num, { rot: -eo(p) * (.9 + (k % 3) * .25), dx: -eo(p) * (420 + (k % 2) * 120), dy: -Math.sin(p * Math.PI) * 30 + p * p * 620, alpha: 1 - seg(p, .55, 1) });
        };
        blanks.forEach((x, k) => fly(x, '', k));
        // right column
        chipTag(g, "WON'T WORK FOR SEGA", 1000, 260, { p: seg(t, tNeed, tNeed + .3) * (1 - seg(t, tTh - .2, tTh)), size: 34, fill: C.red, color: C.cream, rot: -2 });
        chipTag(g, 'MID-1990s', 1000, 340, { p: seg(t, t90, t90 + .3) * (1 - seg(t, tTh - .2, tTh)), size: 40, fill: C.yellow, rot: 2 });
        chipTag(g, 'NVIDIA', 1000, 300, { p: seg(t, tTh - .1, tTh + .2), size: 34, fill: C.card, rot: -2 });
        numeral(g, val, 1390, 590, { size, fill: C.yellow, dot: C.red, times: vt, tilt: -.015, step: 16 });
        chipTag(g, lab, 1390, 700, { p: seg(t, tCash, tCash + .3), size: 38, fill: C.card, align: 'center', rot: 0 });
        K.srcChip(g, s.source, 1000, 880, { p: seg(t, tLeft, tLeft + .3) });
      }
    };
  },

  // ================================================================ ch04_s013 (map): flight to Japan, told the truth in person
  'ch04_s013': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, ink, inkRR, inkLine, halftone, radial, stamp, DOT, TAU, handText } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i);
    const tPlane = K.wt(i, 'plane'), tJap = K.wt(i, 'Japan.'), tSega = K.wt(i, 'Sega,'), tTold = K.wt(i, 'told'), tTruth = K.wt(i, 'truth'), tDel = K.wt(i, 'deliver');
    const [fromName, toName] = String(s.prompt || 'San Jose -> Tokyo').split(/->|→/).map(x => x.trim().toUpperCase());
    const A = [1450, 560], B = [470, 470], Cc = [960, 160];   // San Jose (east of the Pacific) -> Tokyo (west)
    const tFly0 = tPlane - .1, tFly1 = tJap + 1.1;
    K.ev(t0 + .05, 'paper', .7); K.ev(tPlane, 'whoosh', .8); K.ev(tFly1, 'pop', .9); K.ev(tSega, 'pop', .8);
    K.ev(tTruth, 'stamp', 1.3); K.shake(tTruth + .03, 16, .45); K.flash(tTruth, .3, .2); K.ev(tDel, 'hit', .9);
    const N = 90, PTS = Array.from({ length: N + 1 }, (_, k) => quadPt(A, Cc, B, k / N));
    return {
      dark: false,
      cam: t => ({ x: lerp(30, -30, eio(seg(t, t0, t1))), y: 0, z: lerp(1.0, 1.04, eio(seg(t, t0, t1))), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5 });
        // paper map sheet
        const pm = back(seg(t, t0, t0 + .45), 1.4);
        g.save(); g.translate(960, 545); g.rotate(-.012); g.scale(pm, pm); g.translate(-960, -545);
        g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(178, 208, 1600, 690); g.restore();
        g.fillStyle = C.card; g.fillRect(170, 200, 1600, 690);
        g.save(); g.beginPath(); g.rect(170, 200, 1600, 690); g.clip();
        halftone(g, { x0: 170, y0: 200, w: 1600, h: 690, step: 20, angle: 15, color: C.cobalt, f: () => .32, maxK: .5, alpha: .55 });
        // graticule
        g.strokeStyle = 'rgba(20,33,61,.22)'; g.lineWidth = 2;
        for (let x = 250; x < 1770; x += 160) { g.beginPath(); g.moveTo(x, 200); g.lineTo(x, 890); g.stroke(); }
        for (let y = 260; y < 890; y += 120) { g.beginPath(); g.moveTo(170, y); g.lineTo(1770, y); g.stroke(); }
        // land: North American west coast (right), Japan (left) + a sliver of the Asian mainland
        ink(g, [[1560, 190], [1520, 300], [1490, 420], [1470, 520], [1440, 600], [1470, 690], [1520, 790], [1560, 900], [1800, 900], [1800, 190]], { fill: C.yellow, lw: 6, amp: 1.6 });
        ink(g, [[160, 190], [260, 190], [300, 280], [270, 360], [300, 450], [250, 560], [280, 700], [230, 900], [160, 900]], { fill: C.yellow, lw: 6, amp: 1.6 });
        ink(g, [[515, 290], [565, 330], [550, 410], [525, 480], [485, 540], [425, 590], [372, 628], [338, 600], [392, 548], [440, 492], [470, 430], [478, 365], [488, 310]], { fill: C.yellow, lw: 6, amp: 1.4 });
        ink(g, [[500, 250], [540, 230], [560, 270], [520, 290]], { fill: C.yellow, lw: 5, amp: 1.2 });
        g.restore();
        g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(170, 200, 1600, 690);
        g.restore();
        chipTag(g, 'ROUTE', 110, 205, { p: seg(t, t0 + .1, t0 + .4), size: 30 });
        // dashed red flight arc
        const fp = eio(seg(t, tFly0, tFly1)), upto = Math.floor(fp * N);
        g.save(); g.strokeStyle = C.red; g.lineWidth = 8; g.lineCap = 'round';
        for (let k = 0; k < upto; k++) { if (k % 3 === 2) continue; g.beginPath(); g.moveTo(PTS[k][0], PTS[k][1]); g.lineTo(PTS[k + 1][0], PTS[k + 1][1]); g.stroke(); }
        g.restore();
        // endpoints
        const pa = back(seg(t, t0 + .25, t0 + .55), 2);
        if (pa > 0) { g.save(); g.translate(A[0], A[1]); g.scale(pa, pa); DOT(g, 0, 0, 22, C.yellow, C.navy, 6); g.restore(); chipTag(g, fromName, A[0] + 40, A[1] + 70, { p: pa, size: 34, fill: C.card, rot: 2, align: 'center' }); }
        const pb = back(seg(t, tFly1, tFly1 + .35), 2);
        if (pb > 0) { g.save(); g.translate(B[0], B[1]); g.scale(pb, pb); DOT(g, 0, 0, 24, C.red, C.navy, 6); g.restore(); chipTag(g, toName, B[0] + 30, B[1] + 160, { p: pb, size: 34, fill: C.card, rot: -2, align: 'center' }); }
        // paper plane at the tip
        if (t > tFly0 && t < tFly1 + .3) {
          const u = clamp(fp, .001, .999), P = quadPt(A, Cc, B, u), Q = quadPt(A, Cc, B, Math.min(1, u + .01)), ang = Math.atan2(Q[1] - P[1], Q[0] - P[0]);
          const al = 1 - seg(t, tFly1, tFly1 + .3);
          g.save(); g.globalAlpha = al; g.translate(P[0], P[1] - 6); g.rotate(ang);
          ink(g, [[46, 0], [-34, -30], [-18, 0]], { fill: C.card, lw: 5, amp: 1 });
          ink(g, [[46, 0], [-18, 0], [-34, 26]], { fill: C.pale, lw: 5, amp: 1 });
          ink(g, [[46, 0], [-18, 0], [-24, 12]], { fill: C.cobalt, lw: 4, amp: .8 });
          g.restore();
        }
        // Sega
        chipTag(g, 'SEGA', B[0] - 60, B[1] + 260, { p: seg(t, tSega, tSega + .3), size: 46, family: F.slab, weight: 400, fill: C.cobalt, color: C.cream, rot: -3 });
        handText(g, 'in person', 1010, 540, { align: 'center', size: 70, color: C.navy, progress: seg(t, K.wt(i, 'person:') - .1, K.wt(i, 'person:') + .4) });
        // the truth
        stamp(g, 'TOLD THE TRUTH', 990, 690, -5, tTruth + .02, { size: 74 });
        chipTag(g, "NVIDIA COULDN'T DELIVER", 1010, 830, { p: seg(t, tDel, tDel + .3), size: 40, fill: C.red, color: C.cream, rot: 1.5, align: 'center' });
      }
    };
  },

  // ================================================================ ch05_s003 + s004: CPU professor vs GPU schoolkids
  'ch05_s003': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, figure, inkRR, inkLine, ink, halftone, radial, handText, pencilStroke, DOT, TAU } = K;
    const j = i + 1, t0 = K.t0s(i), tMid = K.t0s(j), t1 = K.t1s(j);
    const tCPU = K.wt(i, 'CPU,'), tProf = K.wt(i, 'professor'), tSolves = K.wt(i, 'solves'), tOne = K.wt(i, 'one'), tProb = K.wt(i, 'problem'), tTime = K.wt(i, 'time.');
    const tGfx = K.wt(j, 'graphics'), tArmy = K.wt(j, 'army'), tThou = K.wt(j, 'thousands'), tEach = K.wt(j, 'each'), tSum = K.wt(j, 'sum,'), tAll = K.wt(j, 'all'), tOnce = K.wt(j, 'once.');
    // problems on the board, solved one at a time
    const solveT = [tSolves, tProb, tTime + .2];
    K.ev(tCPU, 'stamp', .9); K.ev(tProf, 'pop', .8); solveT.forEach(x => { K.ev(x - .45, 'pencil', .6, { dur: .45 }); K.ev(x, 'tick', .8); });
    K.ev(tGfx, 'stamp', .9); K.ev(tArmy, 'pop', .8); for (let k = 0; k < 6; k++) K.ev(tArmy + .1 + k * .12, 'tick', .35);
    K.ev(tOnce, 'hit', 1.3); K.shake(tOnce + .03, 12, .4); K.flash(tOnce, .3, .2);
    const COLS = 14, ROWS = 8, GX = 1010, GY = 330, DX = 56, DY = 60;
    const kid = (g, x, y, lit, slate) => {
      g.fillStyle = lit ? C.yellow : C.cobalt; g.strokeStyle = C.navy; g.lineWidth = 3;
      g.beginPath(); g.roundRect(x - 14, y - 22, 28, 26, 9); g.fill(); g.stroke();
      g.fillStyle = C.card; g.beginPath(); g.arc(x, y - 33, 11, 0, TAU); g.fill(); g.stroke();
      if (slate > 0) { g.fillStyle = lit ? C.card : C.navy; g.fillRect(x - 12, y - 14, 24 * slate, 12); g.strokeRect(x - 12, y - 14, 24 * slate, 12); if (lit) { g.strokeStyle = C.red; g.lineWidth = 3; g.beginPath(); g.moveTo(x - 6, y - 8); g.lineTo(x - 1, y - 4); g.lineTo(x + 7, y - 13); g.stroke(); } }
    };
    return {
      dark: false, span: 2,
      cam: t => ({ x: 0, y: 0, z: t < tMid ? lerp(1, 1.04, eio(seg(t, t0, tMid))) : lerp(1.02, 1, eio(seg(t, tMid, t1))), r: t > tOnce ? Math.sin(t * 40) * .001 * Math.exp(-(t - tOnce) * 3) : 0 }),
      draw(g, t) {
        const split = eio(seg(t, tMid - .1, tMid + .6));
        K.bgPaper(g, { edge: .5, halo: [lerp(960, 1400, split), 540, 800, .45 + .4 * seg(t, tOnce, tOnce + .3)] });
        // ---------- CPU group (designed full-frame, then shrunk into the left panel)
        g.save();
        const gc = [855, 560], sc = lerp(1, .56, split), tx = lerp(gc[0], 500, split), ty = lerp(gc[1], 600, split);
        g.translate(tx, ty); g.scale(sc, sc); g.translate(-gc[0], -gc[1]);
        // chalkboard
        const pbd = back(seg(t, t0, t0 + .45), 1.4);
        g.save(); g.translate(660, 525); g.scale(pbd, pbd); g.translate(-660, -525);
        inkRR(g, 250, 290, 820, 470, 16, { fill: C.card, lw: 10, amp: 1.6 });
        inkRR(g, 274, 314, 772, 422, 8, { fill: C.navy, lw: 5, amp: 1.2 });
        g.restore();
        if (pbd > .9) {
          for (let k = 0; k < 3; k++) {
            const by = 400 + k * 125, tS = solveT[k], wp = seg(t, tS - .6, tS - .05), done = t >= tS;
            if (t < tS - .6 && k > 0) { g.save(); g.globalAlpha = .35; g.strokeStyle = C.cream; g.lineWidth = 3; g.strokeRect(310, by - 40, 560, 90); g.restore(); continue; }
            // the problem being worked: chalk scribble (no numbers)
            pencilStroke(g, Array.from({ length: 24 }, (_, q) => [330 + q * 22, by + Math.sin(q * 1.3 + k) * 16 - (q % 4 === 0 ? 14 : 0)]), { progress: wp, width: 5, color: C.cream, seed: 10 + k, alpha: .9 });
            if (done) { const pk = back(seg(t, tS, tS + .3), 2); g.save(); g.translate(930, by); g.scale(pk, pk); inkLine(g, [[-26, 0], [-6, 22], [30, -26]], { lw: 10, stroke: C.yellow }); g.restore(); }
          }
          // which one is active: a yellow arrow
          const active = solveT.findIndex(x => t < x + .2); const ai = active < 0 ? 2 : active;
          if (t > t0 + .4) { g.save(); g.translate(290, 400 + ai * 125); ink(g, [[-26, -14], [6, 0], [-26, 14]], { fill: C.yellow, lw: 4, amp: .8 }); g.restore(); }
        }
        // professor
        const pf = back(seg(t, tProf - .25, tProf + .2), 1.5);
        if (pf > 0) { g.save(); g.translate(1215, 905); g.scale(pf, pf); figure(g, 0, 0, .86, { suit: C.red, tie: C.yellow }); g.restore(); }
        g.restore();
        // labels for the CPU side
        chipTag(g, 'CPU', lerp(110, 140, split), lerp(222, 250, split), { p: seg(t, tCPU, tCPU + .3), size: lerp(60, 56, split), family: F.bagel, weight: 400, fill: C.yellow, rot: -3 });
        popText(g, 'ONE HARD', 1600, 330, { size: 64, t0: tOne, fill: C.navy, shadow: C.cobalt, stagger: .04, align: 'center', exit: tMid - .3 });
        popText(g, 'PROBLEM', 1600, 410, { size: 64, t0: tProb, fill: C.navy, shadow: C.cobalt, stagger: .04, align: 'center', exit: tMid - .3 });
        handText(g, 'at a time', 1600, 490, { size: 58, color: C.cobalt, progress: seg(t, tTime - .2, tTime + .4) * (1 - seg(t, tMid - .3, tMid - .1)), align: 'center' });
        if (split > 0) chipTag(g, 'ONE AT A TIME', 500, 900, { p: seg(t, tMid + .3, tMid + .6), size: 32, fill: C.card, align: 'center', rot: -1 });
        // ---------- GPU side
        if (t >= tMid - .1) {
          // divider
          g.save(); g.globalAlpha = split; inkLine(g, [[930, 190], [935, 930]], { lw: 6, stroke: C.navy }); g.restore();
          chipTag(g, 'GPU', 1010, 250, { p: seg(t, tGfx, tGfx + .3), size: 56, family: F.bagel, weight: 400, fill: C.red, color: C.cream, rot: 3 });
          handText(g, 'thousands of schoolkids', 1180, 262, { size: 50, color: C.cobalt, progress: seg(t, tThou, K.wt(j, 'schoolkids,') + .3) });
          const lit = t >= tOnce;
          if (lit) halftone(g, { x0: 960, y0: 270, w: 860, h: 640, step: 20, angle: 75, color: C.yellow, f: (x, y) => .8 * clamp(1 - Math.hypot((x - 1395) / 520, (y - 580) / 340)), maxK: .45, alpha: .8 * seg(t, tOnce, tOnce + .15) });
          for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
            const ta = tArmy + (c + r) * .035, q = back(seg(t, ta, ta + .3), 1.8); if (q <= 0) continue;
            const x = GX + c * DX + (r % 2) * 10, y = GY + 60 + r * DY;
            const slate = seg(t, tEach + (c * 7 + r * 3) % 9 * .03, tEach + .3 + (c * 7 + r * 3) % 9 * .03);
            g.save(); g.translate(x, y); g.scale(q, q); kid(g, 0, 0, lit, slate); g.restore();
          }
          chipTag(g, 'ALL AT ONCE', 1395, 880, { p: seg(t, tAll, tAll + .3), size: 32, fill: lit ? C.red : C.card, color: lit ? C.cream : C.navy, align: 'center', rot: 1 });
        }
      }
    };
  },

  // ================================================================ ch05_s022 + s023: two GTX 580 cards -> AlexNet, 2012
  'ch05_s022': (K, i, s) => {
    const { C, F, seg, eo, eio, back, clamp, lerp, popText, text, chipTag, inkRR, inkLine, ink, halftone, radial, handText, stamp, clock, numeral, DOT, TAU, measure } = K;
    const j = i + 1, t0 = K.t0s(i), tMid = K.t0s(j), t1 = K.t1s(j), s2 = K.S[j];
    const tCuda = K.wt(i, 'CUDA'), tTwo = K.wt(i, 'two'), tGTX = K.wt(i, 'GTX'), t580 = K.wt(i, '580'), tGame = K.wt(i, 'gaming'), tFive = K.wt(i, 'five'), tEach = K.wt(i, 'each,'), tPar = K.wt(i, "parents'"), tHouse = K.wt(i, 'house.');
    const tSix = K.wt(j, 'six'), tDays = K.wt(j, 'days.'), tAlex = K.wt(j, 'AlexNet,'), t2012 = K.wt(j, '2012'), tImg = K.wt(j, 'ImageNet'), tWon = K.wt(j, 'won'), tHuge = K.wt(j, 'huge');
    K.ev(tCuda, 'stamp', .8); K.ev(tTwo, 'pop', .9); K.ev(tGTX + .1, 'pop', .9); K.ev(tFive, 'tick', .8); K.ev(tEach, 'tick', .8); K.ev(tPar, 'pop', .7);
    K.ev(tSix, 'hit', 1); for (let k = 0; k < 5; k++) K.ev(tSix + .15 + k * .2, 'tick', .4); K.ev(tAlex, 'stamp', .9); K.ev(t2012, 'hit', 1); K.ev(tHuge, 'stamp', 1.3); K.shake(tHuge + .03, 14, .4);
    const CW = 760, CHh = 220, CX = 920, CY = [300, 590];
    return {
      dark: false, span: 2,
      cam: t => ({ x: 0, y: 0, z: t < tMid ? lerp(1, 1.04, eio(seg(t, t0, tMid))) : lerp(1.03, 1, eio(seg(t, tMid, t1))), r: 0 }),
      draw(g, t) {
        const mv = eio(seg(t, tMid - .1, tMid + .6));
        K.bgPaper(g, { edge: .5, halo: [lerp(1300, 1250, mv), 560, 760, .55] });
        // ---------- the two cards (+ house outline), then they shrink into the left column
        g.save();
        const gc = [1290, 560], sc = lerp(1, .5, mv), tx = lerp(gc[0], 420, mv), ty = lerp(gc[1], 600, mv);
        g.translate(tx, ty); g.scale(sc, sc); g.translate(-gc[0], -gc[1]);
        // parents' house roof line around the setup
        const ph = seg(t, tPar - .2, tHouse + .2);
        if (ph > 0) { K.pencilStroke(g, [[810, 920], [810, 320], [1300, 205], [1790, 320], [1790, 920]], { progress: ph, width: 7, color: C.navy, seed: 3 }); }
        CY.forEach((cy, k) => {
          const q = back(seg(t, (k ? tGTX : tTwo) - .1, (k ? tGTX : tTwo) + .3), 1.5); if (q <= 0) return;
          g.save(); g.translate(CX + CW / 2, cy + CHh / 2); g.scale(q, q); g.translate(-(CX + CW / 2), -(cy + CHh / 2));
          gpuCard(K, g, CX, cy, CW, CHh, t, '580', { glow: seg(t, tCuda, tCuda + .3) });
          g.restore();
        });
        g.restore();
        // price tags (screen space; gone once the cards move)
        for (let k = 0; k < 2; k++) {
          const pt = seg(t, tFive + k * .2, tFive + .3 + k * .2) * (1 - seg(t, tMid - .3, tMid));
          chipTag(g, '~$500', CX + CW - 90, CY[k] + CHh + 24, { p: pt, size: 40, family: F.bagel, weight: 400, fill: C.yellow, rot: k ? 4 : -4, align: 'center' });
        }
        chipTag(g, 'EACH', CX + CW - 90, CY[1] + CHh + 100, { p: seg(t, tEach, tEach + .3) * (1 - seg(t, tMid - .3, tMid)), size: 28, fill: C.card, rot: 2 });
        // ---------- left column, part 1
        const ex1 = tMid - .3;
        chipTag(g, 'CUDA', 110, 250, { p: seg(t, tCuda, tCuda + .3) * (1 - seg(t, ex1, ex1 + .2)), size: 54, family: F.bagel, weight: 400, fill: C.cobalt, color: C.cream, rot: -3 });
        popText(g, '2 ×', 110, 450, { size: 140, t0: tTwo, fill: C.navy, shadow: C.cobalt, exit: ex1 });
        popText(g, 'GTX 580', 110, 600, { size: 120, t0: tGTX, fill: C.red, shadow: C.navy, stagger: .05, exit: ex1 });
        chipTag(g, 'GAMING CARDS', 116, 690, { p: seg(t, tGame, tGame + .3) * (1 - seg(t, ex1, ex1 + .2)), size: 36, fill: C.card, rot: -1.5 });
        chipTag(g, "AT HIS PARENTS' HOUSE", 116, 790, { p: seg(t, tPar, tPar + .3) * (1 - seg(t, ex1, ex1 + .2)), size: 30, fill: C.navy, color: C.cream, rot: 1 });
        // ---------- part 2: ~6 days, AlexNet, 2012
        if (t >= tMid - .1) {
          const pcl = back(seg(t, tSix - .2, tSix + .2), 1.6);
          if (pcl > 0) {
            g.save(); g.translate(420, 268); g.scale(pcl, pcl);
            const spin = clamp((t - tSix) / 1.2);
            clock(g, 0, 0, 88, (spin * 6) * 720 % 720, (spin * 72) % 60);
            g.restore();
          }
          chipTag(g, 'TRAINING: ~6 DAYS', 420, 850, { p: seg(t, tAlex - .3, tAlex), size: 34, fill: C.yellow, align: 'center', rot: -2 });
          // big '~6 days' first, then it hands over to the small chip under the cards
          const bx = seg(t, tAlex - .45, tAlex - .1);
          if (t > tSix - .1 && bx < 1) {
            g.save(); g.globalAlpha = 1 - bx; g.translate(1290, 560); g.scale(1 - .4 * bx, 1 - .4 * bx); g.translate(-1290, -560);
            numeral(g, '~6 days', 1290, 600, { size: 220, fill: C.yellow, dot: C.red, times: [tSix - .05, tSix, tDays, tDays + .05, tDays + .1, tDays + .15, tDays + .2], tilt: -.015, step: 16 });
            chipTag(g, 'TRAINING TIME', 1290, 700, { p: seg(t, K.wt(j, 'took'), K.wt(j, 'took') + .3), size: 36, fill: C.card, align: 'center', rot: 0 });
            g.restore();
          }
          popText(g, 'ALEXNET', 820, 440, { size: 150, t0: tAlex, fill: C.navy, shadow: C.cobalt, stagger: .05 });
          chipTag(g, '2012', 830, 560, { p: seg(t, t2012, t2012 + .3), size: 70, family: F.bagel, weight: 400, fill: C.yellow, rot: -3 });
          chipTag(g, 'IMAGENET', 1110, 565, { p: seg(t, tImg, tImg + .3), size: 40, fill: C.card, rot: 2 });
          stamp(g, 'WON BY A HUGE MARGIN', 1280, 740, -5, tHuge + .02, { size: 58 });
          K.srcChip(g, s2.source, 820, 890, { p: seg(t, tHuge + .5, tHuge + .8) });
        }
      }
    };
  },
};

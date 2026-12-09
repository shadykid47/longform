// Approved pilot cold open (dossier-pilot/scenes.js), unchanged except: charts from pilot_charts.js, caption clamp to DUR, docket.on.
// Driven by scenes/ch01_pilot.json = new ch01 timing re-split into the pilot scene boundaries (retime_pilot.py).
// The film's scene layer. Generic renderers (stat / chart / text_card / title / stock) are driven by scenes_timed.json;
// the per-scene "design" below only adds art direction (which prop, which stamp, which word triggers it).
import { C, F, W, H, st, clamp, lerp, seg, eo, eio, ei, back, spring, ss, TAU, mulberry, hash, vnoise, halftone, radial, edgeF, rampY, ink, inkRR, inkEll, inkLine, rrPts, ellPts, popText, text, numeral, stamp, measure, pencilStroke, quadPath, ringPath, leaderPath, handText, measureHand, drawPencil, slip, htGlyph } from './engine.js';
import { figure, chair, nameplate, rack, starburst, clock, bell, building, chip, wafer, bill, plate, bucket, mop, DOT } from './props.js';
import { layoutChart, drawChart, drawChartPencil } from './pilot_charts.js';

export function makeFilm(S, FONTS_OK = true) {
  // ---------------------------------------------------------------- timing helpers
  const norm = s => s.toLowerCase().replace(/[^a-z0-9'-]/g, '');
  const wt = (i, pat, n = 0) => { const sc = S[i]; let c = 0; for (const [w, t] of sc.words_t) if (norm(w) === norm(pat)) { if (c++ === n) return sc.start + t; } throw new Error(`word ${pat} not in scene ${i}`); };
  const ws = (i, k) => S[i].start + S[i].words_t[k][1];       // k-th word of scene i
  const t0s = i => S[i].start, t1s = i => S[i].start + S[i].dur;
  const EV = [], SHAKES = [], FLASH = [], WIPES = [], CAPS = [];
  const ev = (t, type, gain = 1, extra = {}) => EV.push({ t: +t.toFixed(3), type, gain, ...extra });
  const shake = (t, a, d = .35) => SHAKES.push([t, a, d]);
  const flash = (t, a = .5, d = .28) => FLASH.push([t, a, d]);
  const wipe = (t, color) => { WIPES.push([t, color]); ev(t - .15, 'whoosh', .8); };

  // texts for readcheck: registered during draw
  let TX = [];
  const tx = (id, str, x0, y0, x1, y1, tA, tB, pass = false) => { if (st.t >= tA && st.t <= tB) TX.push({ id, text: str, x0, y0, x1, y1, pass }); };
  const resetTX = () => { TX = []; };
  const getTX = () => TX;

  // captions: scene i, from word k0 to word k1 (inclusive) with markup *kw*
  const cap = (i, k0, k1, str, o = {}) => {
    const sc = S[i], a = sc.start + sc.words_t[k0][1] - .06, nxt = sc.words_t[k1 + 1];
    const endSpeech = nxt ? sc.start + nxt[1] : sc.start + sc.dur; CAPS.push({ t0: a, t1: endSpeech, parts: parseMarkup(str), text: str.replace(/\*/g, ''), ...o });
  };
  const parseMarkup = s => s.split('*').map((p, i) => [p, i % 2 ? C.yellow : null]).filter(p => p[0]);

  // ---------------------------------------------------------------- shared drawing
  const bgPaper = (g, { edge = 0, edgeColor = C.cobalt, halo = null, haloColor = C.yellow, tint = null } = {}) => {
    g.fillStyle = tint || C.paper; g.fillRect(-300, -300, W + 600, H + 600);
    if (edge > 0) halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: edgeColor, f: (x, y) => edgeF(900, 1.7, 1.3)(x, y) * edge });
    if (halo) halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: haloColor, f: (x, y) => radial(halo[0], halo[1], halo[2], 1.2)(x, y) * (halo[3] ?? 1) });
  };
  const bgNight = (g, { glow = [960, 540, 900], k = 1 } = {}) => {
    g.fillStyle = C.navy; g.fillRect(-300, -300, W + 600, H + 600);
    halftone(g, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: '#2c4fb8', mul: false, f: (x, y) => radial(glow[0], glow[1], glow[2], 1.1)(x, y) * .7 * k + edgeF(1000, 1.7, .5)(x, y) * .5 });
  };
  const chipTag = (g, str, x, y, { fill = C.yellow, color = C.navy, size = 30, rot = -3, p = 1, align = 'left', family = F.mono, weight = 800, shadow = C.cobalt } = {}) => {
    if (p <= 0) return null;
    const w = measure(str, size, family, weight) + str.length * 1 + 44, h = size * 1.75, x0 = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
    g.save(); g.translate(x0 + w / 2, y); g.rotate(rot * Math.PI / 180); const s = back(p, 1.8); g.scale(s, s);
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = shadow; g.beginPath(); g.roundRect(-w / 2 + 7, -h / 2 + 7, w, h, 12); g.fill(); g.restore();
    g.fillStyle = fill; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 12); g.fill(); g.strokeStyle = C.navy; g.lineWidth = 5; g.stroke();
    text(g, str, 0, size * .36, { size, family, weight, fill: color, align: 'center', ls: 1 }); g.restore();
    return [x0, y - h / 2, x0 + w, y + h / 2];
  };
  const srcChip = (g, str, x, y, { dark = false, p = 1, id = null, tA = 0, tB = 1e9 } = {}) => {
    if (p <= 0) return;
    const label = 'SOURCE: ' + str.toUpperCase(), size = 25, w = measure(label, size, F.mono, 800) + label.length * 1 + 60, h = 46;
    g.save(); g.translate(x, y); const s = back(p, 1.7); g.scale(s, s); g.globalAlpha *= clamp(p * 3);
    g.fillStyle = dark ? C.card : C.navy; g.beginPath(); g.roundRect(0, -h / 2, w, h, 23); g.fill();
    DOT(g, 24, 0, 8, C.yellow, null); text(g, label, 42, size * .36, { size, family: F.mono, weight: 800, fill: dark ? C.navy : C.cream, ls: 1 }); g.restore();
    if (id) tx(id, label, x, y - h / 2, x + w, y + h / 2, tA, tB, true);
  };
  const exhibitTag = (g, n, x, y, t0, o = {}) => chipTag(g, 'EXHIBIT ' + n, x, y, { p: seg(st.t, t0, t0 + .35), size: 32, ...o });

  // ticker tape band
  const ticker = (g, y, str, speed, { fill = C.navy, color = C.cream, rot = -2.2, h = 70, t = st.t, alpha = 1 } = {}) => {
    g.save(); g.globalAlpha *= alpha; g.translate(W / 2, y); g.rotate(rot * Math.PI / 180);
    g.fillStyle = fill; g.fillRect(-1300, -h / 2, 2600, h);
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-1300, h / 2, 2600, 10); g.restore();
    g.font = `800 38px ${F.mono}`; const unit = measure(str, 38, F.mono, 800), off = (t * speed) % unit;
    for (let x = -1300 - off; x < 1300; x += unit) { g.fillStyle = color; g.textBaseline = 'alphabetic'; g.fillText(str, x, 13); }
    g.restore();
  };

  // ================================================================ ACTS
  const acts = [];
  const act = (i0, i1, o) => acts.push({ t0: t0s(i0), t1: t1s(i1), i0, i1, ...o });
  const push = (t, a, b, z0, z1) => lerp(z0, z1, eio(seg(t, a, b)));

  // ---------------------------------------------------------------- A0 (scene 0): the closing bell, night
  {
    const i = 0, tBell = wt(i, 'closing'), tBell2 = wt(i, 'bell'), tWall = wt(i, 'Wall'), tFour = wt(i, 'four'), tDate = [wt(i, 'On'), wt(i, 'November'), wt(i, '2026,')];
    ev(0.02, 'hit', 1); ev(0.3, 'pop', .8); ev(tDate[0] + .02, 'tick', .8); ev(tDate[1], 'tick', .8); ev(tDate[2], 'tick', .8);
    ev(tBell2, 'bell', 1.2); ev(tWall, 'pop', .8); ev(t1s(0) - .15, 'whoosh', .8); shake(tBell2 - .1, 16, .5); flash(tBell2 - .08, .35, .2);
    for (let k = 0; k < 6; k++) ev(tFour - 1.4 + k * .28, 'tick', .45);
    act(0, 0, {
      dark: true, chapter: 'COLD OPEN',
      cam: t => ({ x: 0, y: 0, z: push(t, 0, 7.9, 1.0, 1.05), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [1300, 470, 1000] });
        // file label + title burst
        const p0 = seg(t, 0.05, .4);
        chipTag(g, 'CASE FILE:', 110, 235, { p: p0 * (1 - seg(t, 3.25, 3.5)), size: 40, fill: C.paper, rot: -2 });
        const tt = popText(g, 'THE 12', 110, 440, { size: 200, t0: .12, shadow: C.cobalt, fill: C.cream, exit: 3.25 });
        popText(g, 'DAYS', 110, 620, { size: 200, t0: .38, shadow: C.cobalt, fill: C.cream, exit: 3.4 });
        tx('title-a', 'CASE FILE: THE 12 DAYS', 110, 230, 900, 700, .1, 3.5);
        // date chips
        const chips = [['FRIDAY', 110, tDate[0]], ['NOV 20', 450, tDate[1]], ['2026', 790, tDate[2]]];
        chips.forEach(([s, x, tc]) => chipTag(g, s, x, 725, { p: seg(t, tc, tc + .3), size: 54, family: F.bagel, weight: 400, fill: C.yellow, rot: -2.5 + (x % 3) }));
        tx('date', 'FRIDAY NOV 20 2026', 110, 640, 1020, 760, tDate[0], 7.9);
        // clock -> shrinks when the bell comes
        const kc = spring(t - tBell, 8, .5), small = t > tBell, cx = lerp(1300, 1650, small ? kc : 0), cy = lerp(470, 300, small ? kc : 0), cr = lerp(280, 122, small ? kc : 0);
        const mm = t < 2.2 ? 40 : lerp(40, 60, ss(seg(t, 2.2, tFour + .7))), stepped = Math.floor(mm * 2) / 2;
        const mins = clamp(t < tFour + .7 ? stepped : 60, 0, 60), hrs = 3 * 60 + 40 + (mins - 40) * 0.5 + (mins >= 60 ? 0 : 0);
        const pc = back(seg(t, .15, .6)); g.save(); g.translate(cx, cy); g.scale(pc, pc); g.translate(-cx, -cy);
        // halo dots behind clock
        halftone(g, { x0: cx - 420, y0: cy - 420, w: 840, h: 840, step: 22, angle: 15, color: C.yellow, mul: false, f: radial(cx, cy, 420, 1.4), alpha: .35 });
        clock(g, cx, cy, cr, hrs, mins % 60 === 0 && mins > 0 ? 0 : mins);
        g.restore();
        chipTag(g, '4:00 PM', cx, cy + cr + 70, { p: seg(t, tFour + .05, tFour + .4), size: 44, family: F.bagel, weight: 400, fill: C.yellow, align: 'center', rot: 2 });
        tx('time', '4:00 PM', cx - 150, cy + cr + 20, cx + 150, cy + cr + 120, tFour + .05, 7.9, true);
        // bell
        if (t > tBell - .05) {
          const pb = back(seg(t, tBell - .05, tBell + .35), 1.8), swing = Math.sin((t - tBell) * 9) * Math.exp(-(t - tBell) * 1.1) * .32;
          // rays
          g.save(); g.translate(1230, 560); g.rotate(t * .05); g.globalAlpha = .32 * pb; g.fillStyle = '#2c4fb8';
          for (let k = 0; k < 14; k++) { const a = k / 14 * TAU; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 900, a, a + .115); g.closePath(); g.fill(); } g.restore();
          bell(g, 1230, 330, 1.45 * pb, swing);
        }
        popText(g, 'CLOSING', 110, 400, { size: 175, t0: tBell, shadow: C.cobalt, fill: C.yellow, stagger: .045 });
        popText(g, 'BELL', 110, 575, { size: 175, t0: tBell + .3, shadow: C.cobalt, fill: C.yellow, stagger: .06 });
        tx('closing-bell', 'CLOSING BELL', 110, 250, 900, 600, tBell, 7.9);
        // skyline + street sign
        const sk = [[0, 0, 200, 190, C.cobalt], [230, 0, 150, 150, C.paper], [400, 0, 170, 230, C.cobalt], [600, 0, 140, 170, C.paper], [770, 0, 190, 210, C.cobalt], [990, 0, 150, 160, C.paper], [1170, 0, 180, 250, C.cobalt], [1380, 0, 160, 180, C.paper], [1570, 0, 160, 220, C.cobalt], [1760, 0, 200, 170, C.paper]];
        sk.forEach(([x, dy, w, h, f], k) => { const pp = back(seg(t, tWall + k * .045, tWall + .35 + k * .045), 1.4); if (pp > 0 && t > tWall - .05) { g.save(); g.translate(0, (1 - pp) * 400); building(g, x, 1010 - h, w, h + 200, f === C.paper ? C.card : f, C.yellow, k + 2); g.restore(); } });
        if (t > tWall - .5) {
          const ps = back(seg(t, tWall - .5, tWall - .1), 1.7); g.save(); g.translate(1470, 600); g.scale(ps, ps);
          inkRR(g, -8, 0, 16, 340, 4, { fill: C.card, lw: 6, amp: 1 });
          inkRR(g, -260, -66, 520, 130, 16, { fill: C.green, lw: 8, amp: 1.5 });
          text(g, 'WALL STREET', 0, 18, { size: 60, family: F.sans, fill: C.cream, align: 'center' });
          g.restore(); tx('wall', 'WALL STREET', 1210, 534, 1730, 666, tWall - .1, 7.9, true);
        }
      }
    });
    cap(0, 0, 4, 'On *Friday, November 20, 2026,*'); cap(0, 5, 9, 'at four in the afternoon,'); cap(0, 10, 16, 'the *closing bell* rang on Wall Street.');
  }

  // ---------------------------------------------------------------- A1 (scene 1): subject + racks
  {
    const i = 1, tN = wt(i, 'NVIDIA,'), tCh = wt(i, 'chips'), tAI = wt(i, 'AI'), tE = wt(i, 'Earth,');
    ev(tN, 'stamp2', .9); for (let k = 0; k < 4; k++) ev(tN + .5 + k * .12, 'pop', .6); ev(tAI, 'pop', 1); ev(tE, 'tick', .8);
    wipe(t0s(1), C.yellow);
    act(1, 1, {
      dark: false, chapter: 'THE SUBJECT',
      cam: t => ({ x: lerp(60, -70, eio(seg(t, t0s(1), t1s(1)))), y: 0, z: 1.02, r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .55, halo: [1250, 520, 800, .55] });
        chipTag(g, 'SUBJECT', 110, 250, { p: seg(t, tN - .1, tN + .25), size: 36, rot: -3 });
        popText(g, 'NVIDIA', 110, 450, { size: 175, t0: tN, shadow: C.cobalt, stagger: .06 });
        tx('nvidia', 'NVIDIA', 110, 300, 860, 470, tN, t1s(1));
        chipTag(g, 'TICKER: NVDA', 116, 540, { p: seg(t, tN + .5, tN + .85), size: 40, fill: C.card, rot: 1.5 });
        tx('ticker', 'TICKER: NVDA', 116, 505, 520, 575, tN + .5, t1s(1));
        // racks
        for (let k = 0; k < 4; k++) rack(g, 1010 + k * 205, 260 + (k % 2) * 30, 180, 600 - (k % 2) * 30, t, k + 1, seg(t, tCh - .5 + k * .12, tCh - .1 + k * .12));
        // AI starburst + earth
        if (t > tAI - .05) { const p = back(seg(t, tAI - .05, tAI + .35), 2); g.save(); g.translate(1130, 205); g.scale(p, p); starburst(g, 0, 0, 95, 135, 12, C.yellow, { rot: t * .3 }); text(g, 'AI', 0, 30, { size: 104, family: F.bagel, fill: C.navy, align: 'center' }); g.restore(); tx('ai', 'AI', 1030, 140, 1230, 270, tAI, t1s(1)); }
        if (t > tE - .1) { const p = back(seg(t, tE - .1, tE + .3), 1.8); g.save(); g.translate(1760, 215); g.scale(p, p); inkEll(g, 0, 0, 88, 88, { fill: C.cobalt, lw: 8 });
          g.save(); g.beginPath(); g.arc(0, 0, 80, 0, TAU); g.clip(); ink(g, [[-60, -30], [-20, -50], [10, -20], [-10, 10], [-50, 20]], { fill: C.card, lw: 4 }); ink(g, [[20, 10], [60, 0], [70, 40], [30, 60]], { fill: C.card, lw: 4 }); g.restore();
          inkLine(g, ellPts(0, 0, 88, 30, 30), { lw: 4, close: true }); g.restore(); text(g, 'EARTH', 1760, 350, { size: 34, family: F.mono, weight: 800, fill: C.navy, align: 'center', alpha: p }); }
      }
    });
    cap(1, 0, 2, 'Shares of *NVIDIA,*'); cap(1, 3, 13, 'the company whose chips power almost *every AI system on Earth,*');
  }

  // ---------------------------------------------------------------- A2 (scenes 2+3): $125.53, 52-week low, -14 %
  {
    const i = 2, j = 3, tp = [ws(i, 0), wt(i, 'one'), wt(i, 'twenty-five'), wt(i, 'twenty-five') + .16, wt(i, 'and', 1), wt(i, 'fifty-three'), wt(i, 'fifty-three') + .14];
    const tLow = wt(j, 'low.'), tFourteen = wt(j, 'fourteen'), tPct = wt(j, 'percent.');
    tp.forEach((x, k) => ev(x, 'tick', .9)); ev(tp[1], 'hit', 1.2);
    ev(tLow + .06, 'stamp', 1.4); shake(tLow + .06, 22, .5); flash(tLow + .06, .5, .3);
    ev(tFourteen, 'hit', 1.1); ev(tPct, 'tick', .8); shake(tFourteen, 10, .35);
    ev(t0s(3) + .1, 'paper', .7);
    act(2, 3, {
      dark: false, chapter: 'EXHIBIT 1-2',
      cam: t => ({ x: 0, y: 0, z: t < t0s(3) ? push(t, t0s(2), t1s(2), 1.0, 1.06) : push(t, t0s(3), t1s(3), 1.0, 1.05), r: t > tFourteen ? Math.sin(t * 40) * .0012 * Math.exp(-(t - tFourteen) * 3) : 0 }),
      draw(g, t) {
        const low = seg(t, tLow, tLow + 2.2);
        bgPaper(g, { edge: t < t0s(3) ? .5 : lerp(.5, .95, seg(t, t0s(3), tFourteen + 1)), edgeColor: t < tLow ? C.cobalt : C.red, halo: [960, 480, 900, t < t0s(3) ? .7 : 0] });
        // price numeral: moves to the corner after the first scene
        const k = eio(seg(t, t0s(3), t0s(3) + .6)), cx = lerp(960, 620, k), cy = lerp(520, 400, k), sc = lerp(1, .6, k);
        const times = [tp[0], tp[1], tp[2], tp[3], tp[4], tp[5], tp[6]];
        numeral(g, '$125.53', cx, cy, { size: 330, fill: C.yellow, dot: C.red, times, scale: sc, tilt: -.012, step: 16 });
        tx('price', '$125.53', cx - 700 * sc, cy - 330 * sc, cx + 700 * sc, cy + 60 * sc, tp[0], t1s(3) - .01);
        exhibitTag(g, 1, 110, 205, t0s(2));
        const lp = seg(t, wt(i, 'dollars'), wt(i, 'dollars') + .3);
        chipTag(g, 'NVDA CLOSING PRICE · FRI NOV 20, 2026', cx - (sc < 1 ? 60 : 0), cy + 150 * sc + (sc < 1 ? 20 : 0), { p: lp, size: lerp(34, 25, k), fill: C.card, align: 'center', rot: 0 });
        tx('price-label', 'NVDA CLOSING PRICE · FRI NOV 20, 2026', cx - 520 - (sc < 1 ? 60 : 0), cy + 100 * sc, cx + 520 - (sc < 1 ? 60 : 0), cy + 220 * sc, wt(i, 'dollars'), t1s(3) - .01);
        srcChip(g, 'market data', 110, 898, { p: seg(t, tp[6], tp[6] + .3), id: 'src-mkt', tA: tp[6], tB: t1s(3) });
        // ticker tape: red when it fell
        ticker(g, 765, 'NVDA  $125.53  ▼   NVDA  $125.53  ▼   ', 190, { fill: t < tLow ? C.navy : C.red, color: C.cream, alpha: seg(t, tp[6] - .2, tp[6] + .4) });
        // scene 3: stamp + -14 %
        if (t >= t0s(3)) {
          exhibitTag(g, 2, 110, 205, t0s(3), { fill: C.red, color: C.cream });
          stamp(g, '52-WEEK LOW', 520, 640, -8, tLow + .06, { size: 108 });
          tx('stamp-low', '52-WEEK LOW', 130, 570, 910, 710, tLow + .06, t1s(3) - .01);
          if (t > tFourteen - .1) {
            numeral(g, '−14%', 1470, 640, { size: 300, fill: C.red, dot: C.navy, times: [tFourteen, tFourteen + .1, tFourteen + .17, tPct], shadow: C.cobalt, tilt: .03, step: 17 });
            tx('minus14', '−14%', 1080, 400, 1820, 660, tFourteen, t1s(3) - .01);
            chipTag(g, 'IN A SINGLE SESSION', 1380, 290, { p: seg(t, 18.9, 19.2), size: 32, fill: C.card, rot: 2, align: 'center' });
            tx('single', 'IN A SINGLE SESSION', 1100, 240, 1660, 340, 18.9, t1s(3) - .01);
          }
        }
      }
    });
    cap(2, 0, 9, 'settled at *$125.53.*'); cap(3, 0, 4, 'It was a *52-week low.*'); cap(3, 5, 12, 'That day alone, the stock *fell 14%.*');
  }

  // ---------------------------------------------------------------- A3 (scene 4): >$5.8T peak
  {
    const i = 4, tSix = wt(i, 'six'), tWeeks = wt(i, 'weeks'), tMore = wt(i, 'more'), tFive = wt(i, 'five'), tTril = wt(i, 'trillion'), tHist = wt(i, 'history.'), tAny = wt(i, 'any');
    ev(tSix, 'pencil', .9, { dur: .8 }); for (let k = 0; k < 6; k++) ev([tMore, tFive, tFive + .42, tFive + .74, tTril, tTril + .3][k], 'tick', .9); ev(tFive, 'hit', 1.4); ev(tHist, 'stamp2', 1);
    wipe(t0s(4), C.cobalt);
    act(4, 4, {
      dark: false, chapter: 'EXHIBIT 3',
      cam: t => ({ x: 0, y: 0, z: push(t, t0s(4), t1s(4), 1.07, 1.0), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .45, halo: [960, 640, 780, lerp(0, 1, seg(t, tMore, tTril))], haloColor: C.yellow });
        exhibitTag(g, 3, 110, 205, t0s(4) + .1);
        // pencil timeline: OCT -- six weeks -- NOV 20 (no price, no invented point)
        const ax = [330, 1590], ay = 335;
        const pL = pencilStroke(g, [[ax[0], ay], [ax[1], ay]], { progress: eo(seg(t, tSix, tWeeks + .75)), width: 6, seed: 3, color: C.navy });
        const pm = back(seg(t, tSix - .05, tSix + .3)); if (pm > 0) { DOT(g, ax[0], ay, 20 * pm, C.yellow, C.navy, 5); text(g, 'OCT 2026', ax[0], ay + 62, { size: 30, family: F.mono, weight: 800, align: 'center', alpha: pm }); }
        const pn = back(seg(t, tWeeks + .6, tWeeks + .95)); if (pn > 0) { DOT(g, ax[1], ay, 20 * pn, C.red, C.navy, 5); text(g, 'NOV 20', ax[1], ay + 62, { size: 30, family: F.mono, weight: 800, align: 'center', alpha: pn }); }
        const hw = handText(g, 'six weeks', 960, ay - 26, { size: 62, color: C.cobalt, progress: seg(t, tWeeks, tWeeks + .6), align: 'center' });
        tx('six', 'OCT 2026  six weeks  NOV 20', 300, ay - 90, 1620, ay + 90, tWeeks + .6, t1s(4));
        if (t < tWeeks + 1.0) drawPencil(g, { tip: t < tWeeks + .0 ? pL : (seg(t, tWeeks, tWeeks + .6) < 1 ? hw.tip : pL), lead: 'blue', lift: .05, alpha: 1 - seg(t, tWeeks + .8, tWeeks + 1.1) });
        // big numeral
        numeral(g, '>$5.8T', 960, 700, { size: 330, fill: C.yellow, dot: C.red, times: [tMore, tMore + .15, tFive, tFive + .45, tFive + .75, tTril], tilt: -.01, step: 16 });
        tx('peak', '>$5.8T', 300, 430, 1640, 760, tMore, t1s(4));
        chipTag(g, 'PEAK MARKET VALUE · OCT 2026', 960, 800, { p: seg(t, tTril + .2, tTril + .5), size: 34, fill: C.card, align: 'center', rot: 0 });
        tx('peak-label', 'PEAK MARKET VALUE · OCT 2026', 400, 760, 1520, 850, tTril + .2, t1s(4));
        chipTag(g, 'MOST VALUABLE EVER', 960, 880, { p: seg(t, tAny - .6, tAny - .25), size: 30, fill: C.red, color: C.cream, align: 'center', rot: -1.5 });
        tx('history', 'MOST VALUABLE EVER', 600, 840, 1320, 920, tAny - .6, t1s(4));
        srcChip(g, 'Crypto Briefing', 110, 790, { p: seg(t, tTril + .3, tTril + .6), id: 'src-cb', tA: tTril + .3, tB: t1s(4) });
      }
    });
    cap(4, 0, 3, 'Just *six weeks* earlier,'); cap(4, 4, 14, 'NVIDIA had been worth more than *$5.8 trillion,*'); cap(4, 15, 20, 'more than *any company in history.*');
  }

  // ---------------------------------------------------------------- A4 (scene 5): "nothing wrong" + revenue chart
  const REV = S[5].chart;
  const revBox = { x: 330, y: 170, w: 1260, h: 740, rot: -.7 };
  const revL = layoutChart(REV, revBox);
  const revT = (() => {
    const s0 = t0s(5); const tPage = s0 + 3.0;
    return { in: tPage, axes: [tPage + .35, tPage + 1.2], bars: [[s0 + 3.9, s0 + 4.5], [s0 + 4.5, s0 + 5.1], [s0 + 5.1, s0 + 6.0]], tag: 'EXHIBIT 4', source: S[5].source, pencilOut: t1s(5) - .02,
      notes: [{ text: 'record quarter', lead: 'red', mark: 2, at: [-770, -70], rot: -3, t0: s0 + 5.4, t1: s0 + 5.85, size: 48, ring: 52, bend: .25, target: [0, -90], from: [330, 55] }] };
  })();
  function drawRevChart(g, t) {
    bgPaper(g, { edge: .35 });
    const res = drawChart(g, REV, revL, revT);
    if (res) drawChartPencil(g, res);
    return res;
  }
  {
    const i = 5, s0 = t0s(5), tProd = wt(i, 'product.') - .45, tPage = s0 + 2.9;
    ev(s0 + .1, 'pop', .8); ev(tProd + .02, 'stamp', 1.1); shake(tProd + .02, 14, .4); flash(tProd + .02, .35, .22); ev(tPage - .05, 'paper', .9);
    ev(revT.axes[0], 'pencil', .8, { dur: .9 }); ev(revT.bars[0][0], 'pencil', .8, { dur: .6 }); ev(revT.bars[1][0], 'pencil', .8, { dur: .6 }); ev(revT.bars[2][0], 'pencil', .9, { dur: .8 });
    revT.bars.forEach(b => ev(b[1] - .1, 'tick', .9)); ev(revT.bars[2][1] - .1, 'hit', 1.2); ev(revT.notes[0].t0, 'pencil', .7, { dur: .5 });
    act(5, 5, {
      dark: false, chapter: 'EXHIBIT 4',
      cam: t => ({ x: 0, y: 0, z: t < tPage ? push(t, s0, tPage, 1.0, 1.04) : 1.0, r: 0 }),
      draw(g, t) {
        const out = eo(seg(t, tPage - .05, tPage + .45));
        if (t < tPage + .5) {
          bgPaper(g, { edge: .35 });
          g.save(); g.translate(-out * 2200, 0);
          popText(g, 'NOTHING WRONG', 110, 380, { size: 138, t0: s0 + .1, shadow: C.cobalt, stagger: .04 });
          popText(g, 'WITH THE PRODUCT.', 110, 540, { size: 138, t0: wt(i, 'with'), shadow: C.cobalt, stagger: .04 });
          tx('nothing-wrong', 'NOTHING WRONG WITH THE PRODUCT.', 110, 250, 1840, 600, s0 + .1, tPage + .45);
          chip(g, 1560, 770, 1.0, { label: 'CHIP' });
          stamp(g, 'NO DEFECT FOUND', 760, 770, -7, tProd + .02, { size: 92, color: C.green });
          tx('no-defect', 'NO DEFECT FOUND', 340, 700, 1180, 840, tProd + .02, tPage + .45);
          exhibitTag(g, 4, 110, 205, s0 + .15);
          g.restore();
        }
        if (t >= tPage - .05) { drawRevChart(g, t); }
        tx('rev-title', 'NVIDIA QUARTERLY REVENUE', 380, 215, 1200, 260, revT.in + .5, t1s(5));
      }
    });
    cap(5, 0, 5, '*Nothing wrong* with the product.'); cap(5, 6, 8, 'Three days before,'); cap(5, 9, 17, 'NVIDIA had reported the *biggest quarter in its history:*');
  }

  // ---------------------------------------------------------------- A5 (scene 6): snap-zoom into the bar -> $115.8B
  {
    const i = 6, s0 = t0s(6), tSnap = .36, tFl = s0 + tSnap;
    const nums = ['$', '1', '1', '5', '.', '8', 'B'], tN = [s0 + tSnap + .02, wt(i, 'hundred') + .2, wt(i, 'and'), wt(i, 'fifteen') + .1, wt(i, 'point') + .05, wt(i, 'eight'), wt(i, 'billion')];
    tN.forEach((x, k) => ev(x, 'tick', .8)); ev(tFl, 'hit', 1.5); flash(tFl, .45, .25); shake(tFl, 12, .35); ev(s0 - .02, 'whoosh', .9); ev(wt(i, 'revenue'), 'stamp2', 1);
    act(6, 6, {
      dark: false, chapter: 'EXHIBIT 4',
      cam: t => { const k = ei(seg(t, s0, s0 + tSnap)); const m = revL.marks[2], w = [m.top[0] + 0, m.top[1] + 120]; return t < tFl ? { x: -(w[0] - 960) * k * 1.0, y: -(w[1] - 540) * k * 1.0, z: lerp(1, 7.5, k), r: 0 } : { x: 0, y: 0, z: 1 + .045 * seg(t, tFl, t1s(6)), r: 0 }; },
      draw(g, t) {
        if (t < tFl) { st.t = t0s(6) - .01; st.B = Math.floor(st.t * 10); drawRevChart(g, st.t); st.t = t; st.B = Math.floor(t * 10); return; }
        bgPaper(g, { edge: .35, halo: [960, 520, 850, 1], haloColor: C.yellow });
        exhibitTag(g, 4, 110, 205, tFl);
        { const sz = 340, w1 = measure('$115.8', sz, F.bagel), w2 = measure('B', 300, F.slab), x0 = 960 - (w1 + w2 + 22) / 2;
          numeral(g, '$115.8', x0, 640, { size: sz, align: 'left', fill: C.yellow, dot: C.red, times: tN.slice(0, 6), tilt: 0, step: 17 });
          popText(g, 'B', x0 + w1 + 22, 640, { size: 300, t0: tN[6], shadow: C.cobalt, fill: C.navy, stagger: .05 }); }
        tx('rev-num', '$115.8B', 250, 330, 1680, 680, tFl, t1s(6));
        chipTag(g, 'A COMPANY RECORD', 1500, 295, { p: seg(t, wt(i, 'billion') + .15, wt(i, 'billion') + .45), size: 34, fill: C.red, color: C.cream, rot: 3, align: 'center' });
        tx('record', 'A COMPANY RECORD', 1250, 250, 1750, 340, wt(i, 'billion') + .15, t1s(6));
        chipTag(g, 'REVENUE IN THREE MONTHS', 960, 800, { p: seg(t, tN[6], tN[6] + .3), size: 42, fill: C.card, align: 'center', rot: 0 });
        tx('three-months', 'REVENUE IN THREE MONTHS', 400, 750, 1520, 850, tN[6], t1s(6));
        srcChip(g, 'NVIDIA results', 110, 880, { p: seg(t, wt(i, 'revenue'), wt(i, 'revenue') + .3), id: 'src-res', tA: wt(i, 'revenue'), tB: t1s(6) });
      }
    });
    cap(6, 0, 7, '*$115.8 billion*'); cap(6, 8, 12, 'of revenue in *three months.*');
  }

  // ---------------------------------------------------------------- A6 (scene 7): demand outruns supply
  {
    const i = 7, s0 = t0s(7), tOut = wt(i, 'outrunning'), tSup = wt(i, 'supply.');
    ev(s0 + .05, 'pop', .8); ev(tOut, 'whoosh', 1); ev(tSup, 'stamp2', 1);
    wipe(s0, C.navy);
    act(7, 7, {
      dark: false, chapter: 'THE CHIPS',
      cam: t => ({ x: lerp(50, -50, eio(seg(t, s0, t1s(7)))), y: 0, z: 1.02, r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .5 });
        wafer(g, 1690, 330, 130, t); chipTag(g, 'DEMAND FOR ITS CHIPS', 110, 290, { p: seg(t, s0 + .1, s0 + .4), size: 40, fill: C.yellow, rot: -2 });
        tx('demand-for', 'DEMAND FOR ITS CHIPS', 110, 245, 780, 335, s0 + .1, t1s(7));
        // two lanes
        const lane = (y, label, color, prog, tok) => {
          g.save(); g.fillStyle = C.card; g.fillRect(120, y - 70, 1680, 140); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(120, y - 70, 1680, 140);
          for (let x = 150; x < 1780; x += 60) { g.fillStyle = C.pale; g.fillRect(x, y - 4, 30, 8); }
          text(g, label, 150, y - 20, { size: 36, family: F.mono, weight: 800, fill: C.navy, ls: 3 });
          const px = lerp(280, 1680, prog); g.save(); g.translate(px, y + 16); tok(g); g.restore(); g.restore();
        };
        const pd = ss(seg(t, s0 + .1, s0 + 2.4)) , ps = ss(seg(t, s0 + .1, s0 + 3.0)) * .52 + 0 ;
        const supP = lerp(0, .5, eio(seg(t, s0 + .1, s0 + 2.8))), demP = lerp(0, 1, eo(seg(t, s0 + .1, s0 + 2.2)));
        lane(600, 'SUPPLY', C.cobalt, supP, g2 => { inkRR(g2, -50, -44, 100, 88, 12, { fill: C.cobalt, lw: 6 }); inkRR(g2, -24, -20, 48, 40, 6, { fill: C.card, lw: 4 }); });
        lane(810, 'DEMAND', C.yellow, demP, g2 => { starburst(g2, 0, 0, 40, 62, 10, C.yellow, { rot: t * 2 }); text(g2, '$', 0, 22, { size: 62, family: F.slab, fill: C.navy, align: 'center' }); });
        popText(g, 'OUTRUNNING.', 110, 460, { size: 110, t0: s0 + .9, shadow: C.cobalt, stagger: .035 });
        tx('outrunning', 'OUTRUNNING.', 110, 380, 800, 480, s0 + .9, t1s(7));
      }
    });
    cap(7, 0, 7, '*Demand* for its chips was still *outrunning supply.*');
  }

  // ---------------------------------------------------------------- A7 (scene 8): the empty chair
  {
    const i = 8, s0 = t0s(8), tMiss = wt(i, 'missing'), tOne = wt(i, 'one'), tMan = wt(i, 'man.');
    ev(s0 - .02, 'drone', 1.2); ev(tOne - .04, 'hit', 1.5); ev(tMan, 'stamp2', .9); shake(tOne, 8, .3);
    act(8, 8, {
      dark: true, chapter: 'WHAT WAS MISSING',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(8), 1.0, 1.045), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [1230, 560, 700], k: .55 });
        // spotlight cone (halftone paper dots, no gradient)
        g.save(); g.beginPath(); g.moveTo(1180, -40); g.lineTo(1260, -40); g.lineTo(1560, 900); g.lineTo(900, 900); g.closePath(); g.clip();
        halftone(g, { x0: 800, y0: -50, w: 900, h: 1000, step: 20, angle: 20, color: C.cream, mul: false, f: (x, y) => .12 + .75 * Math.pow(clamp((y + 40) / 900), 1.4), alpha: .5 }); g.restore();
        inkEll(g, 1230, 905, 330, 56, { fill: null, lw: 5, stroke: C.cream, amp: 1 });
        halftone(g, { x0: 880, y0: 840, w: 700, h: 130, step: 18, angle: 20, color: C.cream, mul: false, f: (x, y) => clamp(1 - Math.hypot((x - 1230) / 340, (y - 905) / 62)) * .9, alpha: .8 });
        const cp = back(seg(t, s0, s0 + .3), 1.5);
        chair(g, 1230, 880 + (1 - cp) * 300, 1.05, { fill: C.cobalt });
        nameplate(g, 1230, 840, 380, 100, 'CHIEF EXECUTIVE', 'OFFICE OF THE CEO', { alpha: seg(t, s0 + .1, s0 + .4) });
        text(g, 'WHAT WAS MISSING:', 110, 330, { size: 52, family: F.mono, weight: 800, fill: C.cream, ls: 2, alpha: seg(t, s0 + .2, s0 + .45) });
        popText(g, 'ONE', 110, 560, { size: 250, t0: tOne, shadow: C.cobalt, fill: C.cream, stagger: .06 });
        popText(g, 'MAN.', 110, 790, { size: 250, t0: tMan, shadow: C.cobalt, fill: C.yellow, stagger: .06 });
        tx('missing', 'WHAT WAS MISSING:', 110, 280, 800, 345, s0 + .2, t1s(8), true);
        tx('one-man', 'ONE MAN.', 110, 340, 900, 810, tOne, t1s(8));
      }
    });
    cap(8, 0, 3, 'What was missing was'); cap(8, 4, 5, '*one man.*');
  }

  // ---------------------------------------------------------------- A8 (scene 9): the figure on the height chart
  {
    const i = 9, s0 = t0s(9), tJ = wt(i, 'Jensen'), tH = wt(i, 'Huang,'), tCo = wt(i, 'co-founder'), tTh = wt(i, 'thirty-three'), tYr = wt(i, 'years,');
    wipe(s0, C.navy); ev(tJ, 'shutter', 1.1); flash(tJ, .5, .3); ev(tTh, 'hit', 1.2);
    for (let k = 0; k < 33; k++) ev(tCo + k * ((tTh + .3 - tCo) / 33), 'tick', .35);
    act(9, 9, {
      dark: false, chapter: 'THE FOUNDER',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(9), 1.0, 1.06), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .45, halo: [1450, 520, 700, .5] });
        exhibitTag(g, 5, 110, 205, s0 + .15, { fill: C.card });
        popText(g, 'NINE DAYS', 110, 400, { size: 140, t0: s0 + .0, shadow: C.cobalt, stagger: .045 });
        popText(g, 'EARLIER', 110, 560, { size: 140, t0: s0 + .3, shadow: C.cobalt, stagger: .05, fill: C.navy });
        tx('nine-days', 'NINE DAYS EARLIER', 110, 290, 900, 600, s0, t1s(9));
        chipTag(g, 'NOV 11, 2026', 116, 650, { p: seg(t, s0 + .5, s0 + .85), size: 50, family: F.bagel, weight: 400, fill: C.yellow, rot: -2 });
        tx('nov11', 'NOV 11, 2026', 116, 600, 600, 705, s0 + .5, t1s(9));
        // height chart wall
        g.save(); g.translate(1470, 555); g.rotate(.007);
        g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-300 + 12, -380 + 12, 600, 760); g.restore();
        g.fillStyle = C.card; g.fillRect(-300, -380, 600, 760); g.strokeStyle = C.navy; g.lineWidth = 7; g.strokeRect(-300, -380, 600, 760);
        for (let k = 0; k < 33; k++) { const on = t > tCo + k * ((tTh + .3 - tCo) / 33), y = 336 - k * 20, long = k % 5 === 4; g.fillStyle = on ? (k === 32 ? C.red : C.navy) : C.pale; g.fillRect(-300, y, long ? 74 : 46, 5); if (on && k === 32) g.fillRect(-300, y - 1, 600, 3); }
        const pf = back(seg(t, s0 + .1, s0 + .55), 1.4);
        figure(g, 40, 372 + (1 - pf) * 700, .78, { suit: C.cobalt });
        g.restore();
        // nameplate under the figure
        nameplate(g, 1500, 850, 520, 104, 'JENSEN HUANG', 'CO-FOUNDER', { alpha: seg(t, tJ, tJ + .25), rot: -1 });
        tx('nameplate', 'JENSEN HUANG CO-FOUNDER', 1240, 795, 1760, 905, tJ, t1s(9));
        // tenure label
        const pt = seg(t, tTh, tTh + .35);
        chipTag(g, '33 YEARS RUNNING NVIDIA', 900, 780, { p: seg(t, tCo, tCo + .3), size: 38, fill: C.red, color: C.cream, rot: -3, align: 'center' });
        tx('33years', '33 YEARS RUNNING NVIDIA', 560, 730, 1240, 830, tCo, t1s(9));
        srcChip(g, 'NVIDIA SEC filing', 110, 898, { p: seg(t, tTh, tTh + .3), id: 'src-sec', tA: tTh, tB: t1s(9) });
      }
    });
    cap(9, 0, 2, '*Nine days earlier,*'); cap(9, 3, 4, 'Jensen Huang,'); cap(9, 5, 13, 'the co-founder who had run NVIDIA for *33 years,*');
  }

  // ---------------------------------------------------------------- A9 (scene 10): the resignation filing, redacted, RESIGNED
  const letterDraw = (g, t, { x = 960, y = 540, rot = -1.5, tRed = [0, 0, 0], sc = 1 } = {}) => {
    g.save(); g.translate(x, y); g.rotate(rot * Math.PI / 180); g.scale(sc, sc);
    const w = 860, h = 780;
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-w / 2 + 14, -h / 2 + 14, w, h); g.restore();
    g.fillStyle = C.card; g.fillRect(-w / 2, -h / 2, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(-w / 2, -h / 2, w, h);
    text(g, 'NVIDIA CORPORATION', -w / 2 + 50, -h / 2 + 90, { size: 44, family: F.sans });
    text(g, 'SEC FILING · NOTICE OF RESIGNATION', -w / 2 + 50, -h / 2 + 140, { size: 25, family: F.mono, weight: 800, fill: C.cobalt, ls: 1 });
    g.fillStyle = C.navy; g.fillRect(-w / 2 + 50, -h / 2 + 168, w - 100, 5);
    text(g, 'DATE:  NOV 11, 2026', -w / 2 + 50, -h / 2 + 230, { size: 30, family: F.mono, weight: 800 });
    text(g, 'NAME:  JENSEN HUANG', -w / 2 + 50, -h / 2 + 280, { size: 30, family: F.mono, weight: 800 });
    const rows = ['CHIEF EXECUTIVE OFFICER', 'PRESIDENT', 'BOARD MEMBER'];
    rows.forEach((r, k) => {
      const yy = -h / 2 + 390 + k * 100;
      text(g, 'POSITION:', -w / 2 + 50, yy, { size: 24, family: F.mono, weight: 800, fill: C.cobalt });
      text(g, r, -w / 2 + 250, yy, { size: 40, family: F.sans });
      const p = seg(t, tRed[k], tRed[k] + .28);
      if (p > 0) { g.save(); g.fillStyle = C.navy; g.fillRect(-w / 2 + 240, yy - 44, 520 * eo(p), 62); g.restore(); }
    });
    g.restore();
  };
  {
    const i = 10, s0 = t0s(10), tRes = wt(i, 'resigned'), tCEO = wt(i, 'CEO,'), tPres = wt(i, 'president'), tMem = wt(i, 'member,'), tEff = wt(i, 'effective'), tImm = wt(i, 'immediately.');
    const tStamp = tImm + .4;
    ev(s0 + .05, 'paper', .9); ev(tCEO, 'type', .9); ev(tPres, 'type', .9); ev(tMem - .15, 'type', .9);
    ev(tStamp - .6, 'drone', .6); ev(tStamp, 'stamp', 1.7); shake(tStamp, 26, .55); flash(tStamp, .5, .3);
    wipe(s0, C.navy);
    act(10, 10, {
      dark: true, chapter: 'EXHIBIT 5',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, tStamp, 1.0, 1.05), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [1250, 520, 900], k: .6 });
        chipTag(g, 'EXHIBIT 5', 110, 205, { p: seg(t, s0 + .1, s0 + .45), size: 32, fill: C.card });
        chipTag(g, 'NOV 11, 2026', 110, 300, { p: seg(t, s0 + .1, s0 + .45), size: 50, family: F.bagel, weight: 400, fill: C.yellow });
        tx('nov11b', 'NOV 11, 2026', 110, 250, 600, 350, s0 + .1, t1s(10));
        // the figure walks out of frame as the letter is read
        const pw = seg(t, s0 + .1, tRes + 2.2); if (pw < 1) figure(g, lerp(520, -260, ss(pw)), 870, .6, { moving: 1, walk: t * 1.4, suit: C.cobalt, flip: true });
        letterDraw(g, t, { x: 1320, y: 540, rot: -1.5, tRed: [tCEO, tPres, tMem], sc: .9 });
        popText(g, 'EFFECTIVE', 110, 700, { size: 80, t0: tEff - .45, shadow: C.cobalt, fill: C.yellow, stagger: .03, dur: .3, from: 40 });
        popText(g, 'IMMEDIATELY', 110, 790, { size: 80, t0: tEff - .3, shadow: C.cobalt, fill: C.yellow, stagger: .03, dur: .3, from: 40 });
        tx('eff-imm', 'EFFECTIVE IMMEDIATELY', 110, 620, 800, 830, tEff - .45, t1s(10));
        stamp(g, 'RESIGNED', 1340, 520, -12, tStamp, { size: 160 });
        srcChip(g, 'NVIDIA SEC filing', 110, 898, { dark: true, p: seg(t, s0 + .3, s0 + .6), id: 'src-sec2', tA: s0 + .3, tB: t1s(10) });
      }
    });
    cap(10, 0, 3, 'had *resigned* as CEO,'); cap(10, 4, 7, 'president and board member,'); cap(10, 8, 9, '*effective immediately.*');
  }

  // ---------------------------------------------------------------- A10 (scene 11): reinstated
  {
    const i = 11, s0 = t0s(11), tMon = wt(i, 'Monday'), tLow = wt(i, 'low,'), tRev = wt(i, 'reversed'), tBr = wt(i, 'brought'), tBack = wt(i, 'back.');
    ev(s0 + .02, 'paper', .9); ev(tMon, 'tick', .9); ev(tLow, 'tick', .8); ev(tRev, 'whoosh', .9); ev(tRev + .15, 'stamp', 1.6); shake(tRev + .15, 24, .5); flash(tRev + .15, .5, .3); ev(tBr + .35, 'thud', 1);
    act(11, 11, {
      dark: false, chapter: 'EXHIBIT 6',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(11), 1.0, 1.04), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .4, halo: [1450, 640, 700, seg(t, tBr, tBack) * .8], haloColor: C.green });
        exhibitTag(g, 6, 110, 205, s0 + .1, { fill: C.card });
        const tile = (x, y, l1, l2, col, p) => { if (p <= 0) return; g.save(); g.translate(x, y); const s = back(p, 1.6); g.scale(s, s);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-120 + 9, -80 + 9, 240, 190); g.restore();
          g.fillStyle = C.card; g.fillRect(-120, -80, 240, 190); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(-120, -80, 240, 190); g.fillStyle = col; g.fillRect(-120, -80, 240, 56); g.strokeRect(-120, -80, 240, 56);
          text(g, l1, 0, -38, { size: 34, family: F.mono, weight: 800, fill: C.cream, align: 'center', ls: 3 }); text(g, l2, 0, 82, { size: 96, family: F.bagel, fill: C.navy, align: 'center' }); g.restore(); };
        tile(260, 360, 'FRI', '20', C.red, seg(t, s0 + .15, s0 + .5));
        tile(840, 360, 'MON', '23', C.green, seg(t, tMon, tMon + .35));
        if (t > s0 + .5) { const pa = seg(t, s0 + .5, tMon); pencilStroke(g, quadPath([400, 380], [550, 330], [700, 380], 20), { progress: pa, width: 6, seed: 2, color: C.navy }); text(g, 'WEEKEND', 550, 292, { size: 30, family: F.mono, weight: 800, fill: C.cobalt, align: 'center', alpha: seg(t, s0 + .9, tMon) }); }
        chipTag(g, 'THE LOW', 260, 505, { p: seg(t, tLow, tLow + .3), size: 30, fill: C.red, color: C.cream, align: 'center', rot: -2 });
        tx('the-low', 'THE LOW', 170, 465, 350, 545, tLow, t1s(11));
        chipTag(g, 'BOARD REVERSES ITSELF', 1180, 520, { p: seg(t, tRev - .4, tRev - .1), size: 28, fill: C.green, color: C.cream, align: 'center', rot: 2 });
        tx('reverses', 'BOARD REVERSES ITSELF', 900, 475, 1460, 565, tRev - .4, t1s(11));
        // the filing, still stamped RESIGNED, then overstamped
        letterDraw(g, t, { x: 640, y: 740, rot: -3, tRed: [-9, -9, -9], sc: .5 });
        stamp(g, 'RESIGNED', 560, 700, -12, s0 - 9, { size: 70 });
        stamp(g, 'REINSTATED', 700, 780, 6, tRev + .15, { size: 100, color: C.green });
        tx('reinstated', 'REINSTATED', 330, 710, 1090, 850, tRev + .15, t1s(11));
        // the chair at right: the figure walks back and sits
        const pw = seg(t, tBr, tBr + .55), sit = eio(seg(t, tBr + .55, tBr + .9));
        chair(g, 1560, 900, .86, { fill: C.cobalt });
        if (t > tBr) figure(g, lerp(2150, 1560, eo(pw)), 900 - sit * 22, .6, { moving: pw < 1 ? 1 : 0, walk: t * 1.6, sit, suit: C.cobalt, flip: true });
        srcChip(g, 'NVIDIA press release', 110, 898, { p: seg(t, tRev, tRev + .3), id: 'src-pr', tA: tRev, tB: t1s(11) });
      }
    });
    cap(11, 0, 6, 'And on the *Monday* after that low,'); cap(11, 7, 14, 'the *board reversed itself* and brought him back.');
  }

  // ---------------------------------------------------------------- A11 (scenes 12+13): price bars, +31.5 %
  const PRC = S[12].chart;
  const prcBox = { x: 130, y: 165, w: 1060, h: 740, rot: -.6 };
  const prcL = layoutChart(PRC, prcBox);
  const prcT = (() => {
    const s0 = t0s(12);
    return { in: s0 + .0, axes: [s0 + .45, s0 + 1.3], bars: [[s0 + 1.6, s0 + 2.5], [s0 + 2.5, s0 + 3.9]], tag: 'EXHIBIT 7', source: S[12].source,
      notes: [{ text: 'about $952 billion added', lead: 'blue', mark: 1, at: [310, -10], rot: 2, t0: wt(12, 'nine') - .1, t1: wt(12, 'dollars') + .1, size: 52, ring: 60, bend: .2, target: [60, -20], from: [0, 60] },
              { text: '+31.5%', lead: 'red', mark: 1, at: [330, 215], rot: -3, t0: wt(12, 'in', 1) - .05, t1: wt(12, 'value.') - .1, size: 82, ring: 56, bend: -.3, target: [70, 50], from: [0, 70] }] };
  })();
  {
    const i = 12, j = 13, s0 = t0s(12), tSnap = t0s(13), tNum = tSnap + .2;
    ev(s0 + .02, 'paper', .8); ev(prcT.axes[0], 'pencil', .8, { dur: .8 }); ev(prcT.bars[0][0], 'pencil', .8, { dur: .6 }); ev(prcT.bars[1][0], 'pencil', .9, { dur: .8 });
    prcT.bars.forEach(b => ev(b[1] - .1, 'tick', .9)); ev(prcT.notes[0].t0, 'pencil', .7, { dur: .8 }); ev(prcT.notes[1].t0, 'pencil', .8, { dur: .6 }); ev(wt(12, 'value.'), 'hit', 1.3);
    ev(tSnap - .02, 'whoosh', 1); ev(tNum, 'hit', 1.6); flash(tNum, .5, .3); shake(tNum, 14, .4);
    wipe(s0, C.yellow);
    const drawPrc = (g, t) => { bgPaper(g, { edge: .35 }); const res = drawChart(g, PRC, prcL, prcT); if (res) drawChartPencil(g, res); return res; };
    act(12, 13, {
      dark: false, chapter: 'EXHIBIT 7',
      cam: t => {
        if (t < tSnap) return { x: 0, y: 0, z: push(t, s0, tSnap, 1.0, 1.03), r: 0 };
        if (t < tNum) { const k = ei(seg(t, tSnap, tNum)), n = prcL.marks[1].top, tx2 = n[0] + 330 + 100, ty2 = n[1] + 215 + 50; return { x: -(tx2 - 960) * k, y: -(ty2 - 540) * k, z: lerp(1.03, 6.5, k), r: 0 }; }
        return { x: 0, y: 0, z: 1 + .05 * seg(t, tNum, t1s(13)), r: 0 };
      },
      draw(g, t) {
        if (t < tNum) { drawPrc(g, Math.min(t, tSnap)); if (t >= tSnap) { /* chart frozen at its final state */ } return; }
        bgPaper(g, { edge: .45, halo: [960, 520, 850, 1], haloColor: C.yellow });
        exhibitTag(g, 7, 110, 205, tNum);
        numeral(g, '+31.5%', 960, 640, { size: 400, fill: C.yellow, dot: C.red, times: [tNum + .02, tNum + .12, tNum + .22, tNum + .3, tNum + .4, tNum + .5], tilt: -.01, step: 18 });
        tx('plus315', '+31.5%', 160, 300, 1760, 690, tNum, t1s(13));
        chipTag(g, '≈ $952 BILLION', 960, 790, { p: seg(t, tNum + .6, tNum + .9), size: 52, fill: C.card, align: 'center', rot: 0, family: F.bagel, weight: 400 });
        tx('b952', '≈ $952 BILLION', 560, 735, 1360, 850, tNum + .6, t1s(13) + 3);
        srcChip(g, 'market data', 110, 880, { p: seg(t, tNum + .5, tNum + .8), id: 'src-mkt2', tA: tNum + .5, tB: t1s(13) });
      }
    });
    // price chart text registration (chart title) handled in the draw function
    cap(12, 0, 4, 'In a *single trading session,*'); cap(12, 5, 7, 'NVIDIA added roughly'); cap(12, 8, 15, '*≈ $952 billion* in value.'); cap(13, 0, 4, 'Think about *what that means.*');
  }

  // ---------------------------------------------------------------- A12 (scene 14): one person on the scale
  {
    const i = 14, s0 = t0s(14), tOne = wt(i, 'one'), tHuman = wt(i, 'human'), tWorth = wt(i, 'worth'), tClose = wt(i, 'close'), tTril = wt(i, 'trillion'), tSingle = wt(i, 'single');
    ev(s0 + .02, 'paper', .7); ev(tHuman, 'thud', 1); ev(tClose, 'creak', .8); ev(tTril, 'hit', 1.2); ev(tTril + .5, 'thud', .8);
    wipe(s0, C.yellow);
    act(14, 14, {
      dark: false, chapter: 'THE IDEA',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(14), 1.0, 1.06), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .5, halo: [1280, 560, 800, .5] });
        popText(g, 'ONE PERSON.', 110, 390, { size: 140, t0: tOne, shadow: C.cobalt, stagger: .05 });
        tx('one-person', 'ONE PERSON.', 110, 270, 1000, 420, tOne, t1s(14));
        chipTag(g, '≈ $952 BILLION', 140, 560, { p: seg(t, s0 + .05, s0 + .35), size: 52, fill: C.card, rot: -2, family: F.bagel, weight: 400 });
        tx('b952', '≈ $952 BILLION', 110, 505, 560, 620, s0, t1s(14));
        popText(g, 'ONE COMPANY.', 110, 800, { size: 84, t0: tWorth, shadow: C.cobalt, stagger: .04, fill: C.navy });
        tx('one-company', 'ONE COMPANY.', 110, 730, 760, 820, tWorth, t1s(14));
        // scale
        const cx = 1340, cy = 500, beamL = 370;
        const heavyFig = eio(seg(t, tHuman - .1, tHuman + .3)), moneyP = seg(t, tClose, tTril);
        const tilt = lerp(-.12, 0, 0) + (-.16 * heavyFig) * (1 - seg(t, tClose, tTril + .15)) + .12 * 0 + (spring(t - tTril, 7, .3) - 1) * .0;
        const ang = t < tClose ? -.16 * heavyFig : lerp(-.16, 0, eio(seg(t, tClose, tTril + .2))) + (t > tTril + .2 ? Math.sin((t - tTril) * 11) * .03 * Math.exp(-(t - tTril) * 2.2) : 0);
        inkRR(g, cx - 20, cy, 40, 380, 8, { fill: C.cobalt, lw: 7 }); inkRR(g, cx - 160, 868, 320, 40, 14, { fill: C.navy, lw: 7 }); DOT(g, cx, cy, 24, C.yellow, C.navy, 7);
        g.save(); g.translate(cx, cy); g.rotate(ang);
        inkRR(g, -beamL, -14, beamL * 2, 28, 12, { fill: C.cobalt, lw: 7 });
        const pan = (sx, drawIn) => { g.save(); g.translate(sx, 0); g.rotate(-ang); inkLine(g, [[0, 0], [-150, 300]], { lw: 5 }); inkLine(g, [[0, 0], [150, 300]], { lw: 5 }); drawIn(g); inkEll(g, 0, 305, 175, 26, { fill: C.yellow, lw: 7 }); g.restore(); };
        pan(-beamL, g2 => { const p = back(seg(t, tOne - .1, tOne + .3), 1.4); g2.save(); g2.translate(0, 300); g2.scale(1, 1); figure(g2, 0, -10 + (1 - p) * -700, .34, { suit: C.cobalt }); g2.restore(); });
        pan(beamL, g2 => { const n = Math.floor(moneyP * 7 + .0); for (let k = 0; k < Math.min(7, n + (t > tClose ? 1 : 0)); k++) { const bp = back(seg(t, tClose + k * .11, tClose + k * .11 + .3), 1.6); g2.save(); g2.translate(0, 280 - k * 36 - (1 - bp) * 200); bill(g2, (k % 2 ? 12 : -12), 0, 250, 74, (k % 2 ? .05 : -.04), {}); g2.restore(); } });
        g.restore();
        srcChip(g, 'market data', 110, 880, { p: seg(t, tClose + .3, tClose + .6), id: 'src-mkt3', tA: tClose + .3, tB: t1s(14) });
      }
    });
    cap(14, 0, 6, 'Wall Street was saying, in *hard dollars,*'); cap(14, 7, 14, 'that *one human being* was worth close to'); cap(14, 15, 21, '*a trillion dollars* to a single company.');
  }

  // ---------------------------------------------------------------- A13 (scene 15): how does that happen / the boy
  {
    const i = 15, s0 = t0s(15), tHow = wt(i, 'happen?'), tBoy = wt(i, 'boy'), tClean = wt(i, 'cleaned'), tKy = wt(i, 'Kentucky'), tSchool = wt(i, 'school,');
    wipe(s0, C.navy); ev(s0 + .1, 'hit', 1); ev(tBoy, 'pop', .9); ev(tClean, 'bubble', .9); ev(tKy, 'pop', .9); ev(tSchool, 'stamp2', .9); ev(s0 + 2.0, 'paper', .8);
    act(15, 15, {
      dark: false, chapter: 'THE BACKSTORY',
      cam: t => ({ x: lerp(60, -60, eio(seg(t, s0, t1s(15)))), y: 0, z: 1.03, r: 0 }),
      draw(g, t) {
        const sw = eo(seg(t, s0 + 2.0, s0 + 2.4));
        bgPaper(g, { edge: .45, tint: null });
        if (t < s0 + 2.45) {
          g.save(); g.translate(-sw * 2300, 0);
          popText(g, 'HOW DOES', 110, 400, { size: 190, t0: s0, shadow: C.cobalt, stagger: .04 });
          popText(g, 'THAT HAPPEN?', 110, 610, { size: 190, t0: s0 + .22, shadow: C.red, stagger: .04 });
          tx('how', 'HOW DOES THAT HAPPEN?', 110, 250, 1450, 650, s0, s0 + 2.4);
          // giant halftone ?
          const gl = htGlyph('?', 560, F.bagel, { fill: C.yellow, dot: C.red, step: 18 }); g.save(); g.translate(1560, 640); g.rotate(.08); g.drawImage(gl.c, -gl.ox - gl.adv / 2, -gl.base * .62); g.restore();
          g.restore();
        }
        if (t > s0 + 1.9) {
          g.save(); g.translate((1 - sw) * 2300, 0);
          // hills
          const hill = (y0, amp, ph, fill, dots) => { const pts = [[-100, 1100]]; for (let x = -100; x <= 2000; x += 40) pts.push([x, y0 + Math.sin(x * .004 + ph) * amp + Math.sin(x * .011 + ph * 2) * amp * .3]); pts.push([2000, 1100]); ink(g, pts, { fill, lw: 7, amp: 1.2, maxLen: 40 });
            if (dots) { g.save(); g.beginPath(); pts.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.clip(); halftone(g, { x0: -100, y0: y0 - 120, w: 2100, h: 500, step: 20, angle: 45, color: dots, f: (x, y) => .75 * clamp((y - y0 + 100) / 400) }); g.restore(); } };
          { const sx = 1480, sy = 330; halftone(g, { x0: sx - 260, y0: sy - 260, w: 520, h: 520, step: 20, angle: 15, color: C.yellow, f: radial(sx, sy, 260, 1.1) }); inkEll(g, sx, sy, 110, 110, { fill: C.yellow, lw: 8 }); g.save(); g.beginPath(); g.arc(sx, sy, 104, 0, TAU); g.clip(); halftone(g, { x0: sx - 110, y0: sy - 110, w: 220, h: 220, step: 16, angle: 45, color: C.red, f: (X, Y) => .8 * clamp((Y - sy + 100) / 200), maxK: .6 }); g.restore(); }
          hill(560, 55, 1, C.green, C.navy); hill(700, 70, 3, C.yellow, C.red); hill(840, 50, 5, C.cobalt, C.navy);
          chipTag(g, 'A BOY', 110, 205, { p: seg(t, tBoy, tBoy + .3), size: 40, fill: C.yellow });
          tx('a-boy', 'A BOY', 110, 160, 330, 250, tBoy, t1s(15));
          // school building + sign
          if (t > tClean + .4) { const p = back(seg(t, tClean + .4, tClean + .8), 1.5); g.save(); g.translate(1440, 760); g.scale(p, p);
            inkRR(g, -230, -250, 460, 250, 10, { fill: C.card, lw: 8 }); ink(g, [[-260, -250], [0, -370], [260, -250]], { fill: C.red, lw: 8 }); inkRR(g, -50, -120, 100, 120, 6, { fill: C.navy, lw: 6 });
            for (const wx of [-170, 100]) inkRR(g, wx, -200, 70, 70, 4, { fill: C.cobalt, lw: 5 });
            inkRR(g, -200, -300, 400, 70, 8, { fill: C.card, lw: 6 }); text(g, 'REFORM SCHOOL', 0, -250, { size: 40, family: F.sans, fill: C.navy, align: 'center' });
            g.restore(); tx('school', 'REFORM SCHOOL', 1240, 400, 1640, 480, tClean + .4, t1s(15)); }
          if (t > tKy - .4) { const p = back(seg(t, tKy - .4, tKy), 1.6); g.save(); g.translate(560, 700); g.scale(p, p); inkRR(g, -8, -10, 16, 190, 4, { fill: C.card, lw: 6 }); inkRR(g, -150, -110, 300, 100, 12, { fill: C.card, lw: 7 }); text(g, 'KENTUCKY', 0, -42, { size: 42, family: F.sans, align: 'center' }); g.restore(); tx('ky', 'KENTUCKY', 410, 590, 710, 690, tKy - .4, t1s(15)); }
          // boy (child-sized stand-in) with mop and bucket
          const pb = back(seg(t, tBoy - .1, tBoy + .35), 1.5), mopA = Math.sin((t - tClean) * 7) * .35;
          g.save(); g.translate(0, (1 - pb) * 500);
          bucket(g, 1010, 880, .7); mop(g, 800, 890, .8, mopA * (t > tClean ? 1 : 0) - .1); figure(g, 920, 900, .42, { suit: C.yellow, tie: C.red });
          g.restore();
          g.restore();
        }
      }
    });
    cap(15, 0, 3, '*How does that happen?*'); cap(15, 4, 10, 'How does a *boy* who *cleaned toilets*'); cap(15, 11, 15, 'at a Kentucky reform school,');
  }

  // ---------------------------------------------------------------- A14 (scene 16): diner
  {
    const i = 16, s0 = t0s(16), tWash = wt(i, 'washed'), tDish = wt(i, 'dishes'), tDen = wt(i, "Denny's,");
    ev(s0, 'pop', .9); for (let k = 0; k < 6; k++) ev(tDish + k * .1, 'tick', .6); ev(tWash, 'bubble', .9); ev(tDen, 'stamp2', .8); wipe(s0, C.yellow);
    act(16, 16, {
      dark: false, chapter: 'THE BACKSTORY',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(16), 1.0, 1.06), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .5, halo: [1000, 520, 800, .5], haloColor: C.red });
        chipTag(g, 'LATER', 110, 205, { p: seg(t, s0 + .05, s0 + .35), size: 40, fill: C.yellow });
        tx('later', 'LATER', 110, 160, 330, 250, s0 + .05, t1s(16));
        // diner sign
        const ps = back(seg(t, s0 + .05, s0 + .45), 1.7); g.save(); g.translate(1230, 330); g.scale(ps, ps); g.rotate(-.03);
        inkRR(g, -300, -100, 600, 200, 40, { fill: C.red, lw: 9 }); inkRR(g, -270, -72, 540, 144, 30, { fill: null, lw: 5, stroke: C.cream }); text(g, 'DINER', 0, 40, { size: 130, family: F.slab, fill: C.cream, align: 'center', shadow: C.navy, sd: 6 }); g.restore();
        tx('diner', 'DINER', 930, 250, 1530, 410, s0 + .05, t1s(16));
        // sink + plates
        inkRR(g, 700, 640, 1060, 260, 22, { fill: C.cobalt, lw: 8 }); inkRR(g, 740, 560, 980, 110, 40, { fill: C.card, lw: 7 });
        for (let k = 0; k < 8; k++) { const tp = tDish + k * .11 - .1, p = back(seg(t, tp, tp + .25), 1.5); if (p > 0) { g.save(); g.translate(0, (1 - p) * -260); plate(g, 960 + (k % 2) * 8, 585 - k * 24, 260, (k % 2 ? .02 : -.02)); g.restore(); } }
        // bubbles
        const r2 = mulberry(9); for (let k = 0; k < 14; k++) { const bx = 780 + r2() * 900, ph = r2() * 6, by = 560 - ((t - s0) * 70 + ph * 40) % 360, rr = 12 + r2() * 20; if (t > tWash) { g.save(); g.globalAlpha = .9; DOT(g, bx, by, rr, C.card, C.navy, 4); DOT(g, bx - rr * .3, by - rr * .3, rr * .22, '#fff', null); g.restore(); } }
        figure(g, 360, 930, .62, { suit: C.yellow, tie: C.red, moving: 0 });
      }
    });
    cap(16, 0, 5, 'and later *washed dishes* at Denny’s,');
  }

  // ---------------------------------------------------------------- A15 (scene 17): tied to the company; the exit
  {
    const i = 17, s0 = t0s(17), tTied = wt(i, 'tied'), tImp = wt(i, 'important'), tComp = wt(i, 'company'), tExit = wt(i, 'exit'), tWipes = wt(i, 'wipes');
    ev(s0 + .02, 'paper', .8); ev(tTied, 'twang', 1); ev(tComp, 'twang', 1); ev(tExit - .05, 'thud', 1.2); ev(tWipes, 'creak', .9); shake(tExit, 12, .4); ev(tWipes + .5, 'drone', .8);
    wipe(s0, C.navy);
    act(17, 17, {
      dark: true, chapter: 'THE BACKSTORY',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(17), 1.06, 1.0), r: 0 }),
      draw(g, t) {
        bgNight(g, { glow: [1400, 520, 900], k: .6 });
        // three pinned cards
        const cardP = (k, tc) => back(seg(t, tc, tc + .35), 1.5);
        const card = (cx, cy, w, h, rot, drawIn, p, extra = {}) => { if (p <= 0) return; g.save(); g.translate(cx + (extra.dx || 0), cy + (extra.dy || 0)); g.rotate((rot + (extra.dr || 0)) * Math.PI / 180); g.scale(p, p);
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.fillRect(-w / 2 + 10, -h / 2 + 10, w, h); g.restore(); g.fillStyle = C.card; g.fillRect(-w / 2, -h / 2, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(-w / 2, -h / 2, w, h);
          DOT(g, 0, -h / 2 + 8, 14, C.red, C.navy, 4); drawIn(g, w, h); g.restore(); };
        const fall = seg(t, tExit, tExit + .7), fc = ei(fall);
        const pA = cardP(0, s0 + .1), pB = cardP(1, s0 + .45), pC = cardP(2, tTied + .5);
        // the string: boy card -> founder card -> company card
        const A = [400, 600], B = [960, 520], Cc = [1500, 540];
        const sg = (a, b, pr, slack) => { if (pr <= 0) return; const pts = quadPath(a, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + slack], b, 30); pencilStroke(g, pts, { progress: pr, width: 8, seed: 5, color: C.red, passes: 1, alpha: 1, grain: .15 }); };
        sg([A[0] + 100, A[1] - 150], [B[0] - 100, B[1] - 150], eo(seg(t, tTied, tTied + .6)), t > tExit ? 60 : 0);
        const cut = seg(t, tExit, tExit + .25);
        sg([B[0] + 100, B[1] - 150], [Cc[0] - 130, Cc[1] - 160], eo(seg(t, tComp - .05, tComp + .55)), 0);
        card(A[0], A[1], 330, 400, -3, (g2, w, h) => { figure(g2, 0, 150, .3, { suit: C.yellow, tie: C.red }); text(g2, 'THE BOY', 0, -130, { size: 40, family: F.sans, align: 'center' }); }, pA);
        card(B[0], B[1], 330, 400, 2.5, (g2, w, h) => { figure(g2, 0, 150, .3, { suit: C.cobalt }); text(g2, 'THE FOUNDER', 0, -130, { size: 36, family: F.sans, align: 'center' }); }, pB, { dy: fc * 900, dr: fc * 40, dx: fc * 80 });
        card(Cc[0], Cc[1], 420, 440, -2, (g2, w, h) => { text(g2, 'NVIDIA', 0, 10, { size: 78, family: F.slab, align: 'center', shadow: C.cobalt }); text(g2, 'THE WORLD’S MOST', 0, -90, { size: 26, family: F.mono, weight: 800, align: 'center', fill: C.cobalt }); text(g2, 'IMPORTANT COMPANY', 0, -58, { size: 26, family: F.mono, weight: 800, align: 'center', fill: C.cobalt });
          g2.save(); g2.beginPath(); g2.rect(-w / 2, 50, w, h / 2 - 50); g2.clip(); halftone(g2, { x0: -w / 2, y0: 40, w, h: h / 2, step: 18, angle: 45, color: C.cobalt, f: (X, Y) => (.9 - .85 * seg(t, tWipes, tWipes + 1.2)) * clamp((Y - 40) / 160 + .2), maxK: .6 }); g2.restore(); }, pC, { dy: Math.sin(t * 60) * 7 * (t > tExit && t < tExit + .5 ? 1 : 0) + (t > tWipes ? 24 * eo(seg(t, tWipes, tWipes + .8)) : 0) });
        // the empty slot where the founder card hung
        if (t > tExit + .2) { g.save(); g.translate(B[0], B[1]); g.rotate(2.5 * Math.PI / 180); g.setLineDash([20, 14]); g.strokeStyle = C.cream; g.lineWidth = 5; g.globalAlpha = seg(t, tExit + .2, tExit + .6) * .8; g.strokeRect(-165, -200, 330, 400); g.setLineDash([]); text(g, 'THE FOUNDER', 0, 10, { size: 32, family: F.sans, fill: C.cream, align: 'center' }); text(g, '?', 0, 120, { size: 90, family: F.bagel, fill: C.yellow, align: 'center' }); g.restore(); }
        // red arrow down at 'wipes'
        if (t > tWipes) { const pa = back(seg(t, tWipes, tWipes + .4), 1.6); g.save(); g.translate(1800, 520); g.scale(pa * .8, pa * .8); ink(g, [[-40, -50], [40, -50], [40, 10], [90, 10], [0, 100], [-90, 10], [-40, 10]], { fill: C.red, lw: 7 }); g.restore(); }
        tx('tied-cards', 'THE BOY THE FOUNDER NVIDIA THE WORLD’S MOST IMPORTANT COMPANY', 240, 340, 1760, 760, s0 + .6, t1s(17));
        chipTag(g, 'SO TIED', 110, 205, { p: seg(t, tTied, tTied + .3), size: 40, fill: C.yellow });
        tx('so-tied', 'SO TIED', 110, 160, 340, 250, tTied, t1s(17));
      }
    });
    cap(17, 0, 3, 'end up so *tied*'); cap(17, 4, 9, 'to the *world’s most important company*'); cap(17, 10, 14, 'that his *exit wipes out…*');
  }

  // ---------------------------------------------------------------- A16 (scene 18): the held question card
  {
    const i = 18, s0 = t0s(18), tBig = wt(i, 'bigger'), tBoom = wt(i, 'boom:'), tStr = wt(i, 'strength,'), tOr = wt(i, 'or'), tRisk = wt(i, 'risk'), tMkt = wt(i, 'market?');
    ev(s0 - .8, 'silence', 1); ev(tBig, 'hit', 1.6); shake(tBig, 12, .4); flash(tBig, .4, .25); ev(tStr, 'stamp2', 1.2); ev(tOr, 'tick', .8); ev(tRisk, 'stamp', 1.5); shake(tRisk, 18, .45); flash(tRisk, .4, .25); ev(tMkt + .3, 'hit', 1.8); shake(tMkt + .3, 10, .6); flash(tMkt + .3, .3, .25);
    wipe(s0, C.navy);
    act(18, 18, {
      dark: false, chapter: 'THE QUESTION',
      cam: t => ({ x: 0, y: 0, z: push(t, s0, t1s(18), 1.0, 1.07), r: 0 }),
      draw(g, t) {
        bgPaper(g, { edge: .75, halo: [1560, 650, 760, seg(t, tStr, tMkt) * .95], haloColor: C.yellow });
        // phase 1: the bigger question, with a pie and one slice pulled out (a piece of the AI boom)
        const ph1 = 1 - seg(t, tStr - .1, tStr + .25);
        if (ph1 > 0) {
          g.save(); g.globalAlpha = 1; g.translate(0, (1 - ph1) * 1300);
          popText(g, 'THE BIGGER', 110, 460, { size: 150, t0: tBig, shadow: C.cobalt, stagger: .045 });
          popText(g, 'QUESTION', 110, 620, { size: 150, t0: tBig + .3, shadow: C.cobalt, stagger: .05 });
          tx('bigger-q1', 'THE BIGGER QUESTION', 110, 290, 1100, 700, tBig, tStr + .25);
          const piece = wt(i, 'piece'), pp = back(seg(t, piece - .1, piece + .35), 1.5), pull = eio(seg(t, piece + .3, piece + .9));
          if (pp > 0) { g.save(); g.translate(1500, 540); g.scale(pp, pp);
            const R = 200; inkEll(g, 0, 0, R, R, { fill: C.card, lw: 9 }); g.save(); g.beginPath(); g.arc(0, 0, R - 6, 0, TAU); g.clip(); halftone(g, { x0: -R, y0: -R, w: 2 * R, h: 2 * R, step: 18, angle: 45, color: C.cobalt, f: (X, Y) => .55 + .2 * clamp(Y / R), maxK: .6 }); g.restore();
            const a0 = -.5, a1 = .9, ox = Math.cos((a0 + a1) / 2) * 60 * pull, oy = Math.sin((a0 + a1) / 2) * 60 * pull;
            g.save(); g.translate(ox, oy); ink(g, [[0, 0], ...ellPts(0, 0, R, R, 22, a0, a1 + .05).concat([[R * Math.cos(a1), R * Math.sin(a1)]])], { fill: C.yellow, lw: 9 });
            g.save(); g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, R, a0, a1); g.closePath(); g.clip(); halftone(g, { x0: 0, y0: -R, w: R, h: 2 * R, step: 16, angle: 45, color: C.red, f: (X, Y) => .7, maxK: .5 }); g.restore(); g.restore();
            g.restore(); }
          const tAIb = wt(i, 'AI'); chipTag(g, 'THE AI BOOM', 1480, 840, { p: seg(t, tAIb, tAIb + .3), size: 40, fill: C.card, align: 'center', rot: -2 });
          tx('ai-boom', 'THE AI BOOM', 1240, 790, 1720, 890, tAIb, tStr + .25);
          g.restore();
        }
        // phase 2: the held card
        const gp = back(seg(t, tMkt, tMkt + .5), 1.5), gl = htGlyph('?', 760, F.bagel, { fill: C.yellow, dot: C.red, step: 20 });
        if (gp > 0) { g.save(); g.globalAlpha = .96; g.translate(1690, 640); g.rotate(.07); g.scale(gp, gp); g.drawImage(gl.c, -gl.ox - gl.adv / 2, -gl.base * .62); g.restore(); }
        chipTag(g, 'THE BIGGER QUESTION', 110, 205, { p: seg(t, tStr + .1, tStr + .4), size: 40, fill: C.navy, color: C.cream });
        tx('bigger-q', 'THE BIGGER QUESTION', 110, 150, 700, 260, tStr + .1, 108);
        popText(g, 'STRENGTH', 100, 560, { size: 225, t0: tStr, shadow: C.cobalt, fill: C.navy, stagger: .05 });
        tx('strength', 'STRENGTH', 100, 380, 1640, 600, tStr, 108);
        popText(g, 'or', 110, 790, { size: 120, family: F.bagel, t0: tOr, shadow: C.cobalt, fill: C.yellow, stroke: C.navy, sw: 8, stagger: .08 });
        popText(g, 'RISK?', 330, 820, { size: 225, t0: tRisk, shadow: C.cobalt, fill: C.red, stagger: .06 });
        tx('risk', 'or RISK?', 110, 640, 1100, 850, tOr, 108);
      }
    });
    cap(18, 0, 9, 'And the *bigger question* for anyone who owns a piece'); cap(18, 10, 13, 'of the *AI boom:*'); cap(18, 14, 17, 'is that a *strength,*'); cap(18, 18, 26, 'or is it the *biggest risk in the market?*');
  }

  // ---------------------------------------------------------------- caption timing pass
  CAPS.sort((a, b) => a.t0 - b.t0);
  for (let k = 0; k < CAPS.length; k++) {
    const c = CAPS[k], nx = CAPS[k + 1], minEnd = c.t0 + 1.8;
    let end = Math.max(c.t1 + .45, minEnd); if (nx) end = Math.min(end, nx.t0 - .04); end = Math.max(end, Math.min(c.t1, nx ? nx.t0 - .04 : 1e9));
    c.t1 = Math.min(end, S[S.length - 1].start + S[S.length - 1].dur - .01);
  }
  // ---------------------------------------------------------------- docket (12 days) state
  const docket = { on: true, cells: Array.from({ length: 13 }, (_, k) => 11 + k), lit: [[20, wt(2, 'settled'), C.red], [11, t0s(10) + .05, C.red], [23, wt(11, 'Monday'), C.green]], tBracket: wt(11, 'back.') + .2 };
  ev(wt(2, 'settled') + .2, 'tick', .6);
  const DUR = S[S.length - 1].start + S[S.length - 1].dur;
  return { acts, CAPS, EV, SHAKES, FLASH, WIPES, docket, DUR, getTX, resetTX, bgPaper, chipTag };
}

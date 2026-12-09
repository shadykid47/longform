// Iso charts for the Mark2Market renderer. Every number drawn is a value from the scene's own `chart` JSON, formatted with its unit
// (K.fmt); heights are proportional to the values from a zero base. Kinds: bar, hbar, line, step, donut (shares).
// bar: a row of iso blocks across the screen (block / unit-slab stack / pillar styles rotate); hbar: long slabs out of a wall;
// line/step: an iso ribbon whose top ink line draws first; donut: split slab, stacked tower, or an Isotype grid for counts.
export function makeCharts(K) {
  const { S, P, U, HUE, T3, pale, dark, INK, PAPER, clamp, lerp, seg, ss, eo, eio, back, hash, TAU, tri, mix, hex, hatch, ring,
    t0s, t1s, beats, accel, ev, illus, attrib, kFit, hueOf } = K;
  let nc = 0;
  const STOP = new Set(['the', 'and', 'for', 'of', 'vs', 'with', 'best', 'now', 'avg', 'per']);
  // time each mark lands: when a word of its label is spoken, else on beats
  const markTimes = (i, labels, a, b) => {
    const fb = beats(i, labels.length + 1, { a, b }).slice(1), out = []; let prev = a;
    const tk = labels.map(lab => String(lab).toLowerCase().split(/[^a-z0-9]+/).filter(x => x.length >= 3 && !STOP.has(x)));
    labels.forEach((lab, k) => {
      // tokens shared by several labels (a year, a unit) say nothing about which mark is meant
      const toks = tk[k].filter(x => tk.filter(o => o.includes(x)).length === 1), cap = a + (b - a) * (k + 1) / labels.length;
      let tt = null;
      for (const [w, wt_] of S[i].words_t || []) { const T_ = S[i].start + wt_; if (T_ <= prev + .25 || T_ > b) continue; if (toks.includes(K.norm(w).replace(/[^a-z0-9]/g, ''))) { tt = T_; break; } }
      tt = Math.min(b, cap, Math.max(tt ?? fb[k], prev + .3)); out.push(tt); prev = tt;
    });
    return out;
  };
  const FB = ['stone', '#C7CBD2', '#7E8592', '#E0E2E6'];
  const colorsFor = (spec, xs) => { let f = 0; const tb = hueOf(spec.title); return xs.map((x, k) => hueOf(x) || (k === spec.highlight ? 'hero' : (tb && tb !== 'loss' ? tb : FB[f++ % FB.length]))); };
  const C = c => HUE[c] || c;

  function chart(i, s) {
    const spec = { ...(s.chart || {}) }, kind = spec.kind || 'bar', v = nc++;
    const xs = (spec.x || []).map(String), ys = (spec.y || []).map(Number), n = ys.length, hi = spec.highlight;
    const t0 = t0s(i), t1 = t1s(i), unit = spec.unit || '';
    const tag = illus(s) ? 'ILLUSTRATIVE' : attrib(`${spec.title} ${s.source || ''} ${xs.join(' ')}`);
    const head = { title: spec.title || '', stamp: tag, source: s.source || '' };
    const tA = t0 + .12, tEnd = Math.max(t0 + .9, t1 - .7);
    const T = markTimes(i, xs, tA + .35, tEnd);
    const tDone = T[n - 1] + .45, notes = (spec.annotations || []).filter(a => a[0] >= 0 && a[0] < n).slice(0, 2);
    const tNotes = notes.map((_, k) => Math.min(t1 - .35, tDone + .1 + k * .5));
    ev(t0 + .05, 'paper', { gain: .6 }); ev(tA, 'pen', { d: .4 });
    const cols = colorsFor(spec, xs);
    const focus = hi != null && n > 1 ? (t => .62 * seg(t, tDone, tDone + .4)) : null;
    const headerOverlay = (g, t) => U.header(g, 104, 100, head, seg(t, t0 + .05, t0 + .75));
    if (kind === 'donut') return shares();
    if (kind === 'hbar') return hbars();
    if (kind === 'line' || kind === 'step') return ribbon(kind === 'step');
    return bars();

    // ---------------------------------------------------------- bars: a row across the screen (anti-diagonal of the board)
    function bars() {
      const w = 20, d = 20, sp = n <= 2 ? 5.6 : n === 3 ? 4.4 : 3.6, f = Math.min(3.4, sp - .9), mx = Math.max(...ys.map(Math.abs)) || 1, maxH = 9.5;
      const pos = ys.map((_, k) => { const o = (k - (n - 1) / 2) * sp; return [w / 2 + o - f / 2, d / 2 - o - f / 2]; });
      const H_ = ys.map(y => Math.max(.14, Math.abs(y) / mx * maxH)), style = ['block', 'stack', 'pillar'][v % 3];
      T.forEach((tt, k) => { ev(tt - .05, style === 'stack' ? 'tile' : 'servo', style === 'stack' ? { gain: .6 } : { d: .45, up: 1, gain: .6 }); ev(tt + .3, 'block', { gain: .5, p: 1 + k * .05 }); });
      tNotes.forEach(x => ev(x, 'pop', { gain: .6 }));
      return {
        board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 3.4, k: kFit(w, d, 860), sx: -150, sy: 10 }, desat: focus,
        world(iso, t) {
          const la = seg(t, tA, tA + .45);
          if (la > 0) { iso.line3(P.polyAt([[pos[0][0] - 1, pos[0][1] + f + 1, .02], [pos[n - 1][0] + f + 1, pos[n - 1][1] + f + 1 - (n - 1) * 0, .02]], eo(la)).pts, INK, 2, { dash: [6, 5], layer: iso.L0 + .5 }); }
          // footprint pads land first (a board is never bare while the marks wait for their words)
          ys.forEach((y, k) => { const st = P.landing(t, tA + .05 + k * .07, { H: 2, fall: .18 }); if (st) iso.box(pos[k][0] - .35, pos[k][1] - .35, st.dz, f + .7, f + .7, .16 * st.sz, tri('#D9DCE1', .2, .2), { bias: -2 }); });
          ys.forEach((y, k) => {
            const [x0, y0] = pos[k], h = H_[k], c = C(cols[k]), neg = y < 0; iso.keep = k === hi;
            if (style === 'stack') {
              const sl = .62, m = Math.ceil(h / sl - 1e-6), arr = accel(m, T[k] - .45, T[k] + .05, .6);
              for (let q = 0; q < m; q++) { const st = P.landing(t, arr[q], { H: 3, fall: .18 }); if (!st) continue; const hh = Math.min(sl, h - q * sl) - .04; iso.box(x0, y0, .16 + q * sl + st.dz, f, f, Math.max(.04, hh) * st.sz, tri(q % 2 ? hex(mix(c, '#FFFFFF', .1)) : c, .22, .26)); }
            } else {
              const g2 = seg(t, T[k] - .4, T[k] + .1); if (g2 <= 0) { iso.keep = false; return; }
              const hh = .02 + h * back(g2, 1.4);
              if (style === 'pillar') { iso.cyl(x0 + f / 2, y0 + f / 2, .16, f * .42, hh, tri(c, .22, .26), { n: 22 }); iso.cyl(x0 + f / 2, y0 + f / 2, hh + .16, f * .5, .22, tri(hex(mix(c, INK, .15)), .22, .26), { n: 22 }); }
              else iso.box(x0, y0, .16, f, f, hh, tri(c, .22, .26));
            }
            iso.keep = false;
          });
        },
        overlay(g, iso, t) {
          headerOverlay(g, t);
          ys.forEach((y, k) => {
            const [x0, y0] = pos[k], h = H_[k], top = iso.L(x0 + f / 2, y0 + f / 2, h + (style === 'pillar' ? .22 : 0)), base = iso.L(x0 + f, y0 + f, 0);
            const a = seg(t, T[k] + .05, T[k] + .4), ns = n <= 3 ? 44 : 38;
            if (a > 0) { g.save(); g.globalAlpha *= ss(a); U.text(g, K.fmt(y, unit), top[0], top[1] - 22, { size: ns, weight: k === hi ? 500 : 400, align: 'center', id: 'val:' + k }); g.restore(); }
            const lines = U.wrap(xs[k], 23, Math.min(300, sp * 2 * .866 * iso.cam.k - 16), 500).slice(0, 3);
            lines.forEach((Ln, q) => U.wipeText(g, Ln, (iso.L(x0, y0 + f, 0)[0] + base[0]) / 2, base[1] + 40 + q * 29, seg(t, T[k] - .2, T[k] + .3), { size: 23, weight: 500, align: 'center', id: 'x:' + Ln }));
            if (k === hi && focus) { const ra = seg(t, tDone, tDone + .4); if (ra > 0) ring(g, top[0], top[1] + 8, 58, ra, t, null, { lw: 2 }); }
          });
          notes.forEach(([mk, txt], q) => { const [x0, y0] = pos[mk], top = iso.L(x0 + f / 2, y0 + f / 2, H_[mk]); const dir = top[0] > 1300 ? -1 : 1; U.pinAt(g, top[0] + dir * 40, top[1] - 70, { a: seg(t, tNotes[q], tNotes[q] + .5), up: 60 + q * 20, len: 40, dir, lines: U.wrap(txt.toUpperCase(), 24, 360, 600, 3).slice(0, 2), ts: 24, dot: 'hero' }); });
          if (unit === '%' || unit === '$B' || unit === '$M' || unit === '$') U.text(g, 'ZERO BASELINE · VALUES FROM SOURCE', 1810, 880, { size: 22, weight: 500, track: 1, align: 'right', color: '#5A5F6B', id: 'basenote' });
        },
      };
    }

    // ---------------------------------------------------------- hbar: slabs reaching out of a wall (up-right on screen)
    function hbars() {
      const w = 6 + n * 4.6, d = 22, mx = Math.max(...ys.map(Math.abs)) || 1, Lmax = 15, yS = d - 2.5;
      const L_ = ys.map(y => Math.max(.2, Math.abs(y) / mx * Lmax)), xr = ys.map((_, k) => 3 + k * 4.6);
      T.forEach((tt, k) => { ev(tt - .35, 'servo', { d: .5, up: 1, gain: .6 }); ev(tt + .1, 'block', { gain: .5 }); }); tNotes.forEach(x => ev(x, 'pop', { gain: .6 }));
      return {
        board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 1.5, k: kFit(w, d, 900), sx: -120, sy: 30 }, desat: focus,
        world(iso, t) {
          P.put(iso, t, tA, 0, 0, 0, I => I.box(1.2, yS, 0, w - 2.4, 1.2, 3.2, T3(pale('stone', .2))));
          ys.forEach((y, k) => {
            const g2 = seg(t, T[k] - .45, T[k] + .1); if (g2 <= 0) return; const L0 = L_[k] * eio(g2); iso.keep = k === hi;
            iso.box(xr[k], yS - L0, .4, 2.8, L0, 1.8, tri(C(cols[k]), .22, .26)); iso.keep = false;
          });
        },
        overlay(g, iso, t) {
          headerOverlay(g, t);
          ys.forEach((y, k) => {
            const st = iso.L(xr[k] + 2.8, yS + 1.2, 1.3), en = iso.L(xr[k] + 1.4, yS - L_[k], 2.2), a = seg(t, T[k] - .3, T[k] + .2);
            const fp = iso.L(xr[k] + 1.4, yS + 1.2, 2.2);
            U.pinAt(g, fp[0], fp[1], { a, up: 46, len: 40, dir: -1, lines: U.wrap(xs[k].toUpperCase(), 24, 300, 600, 3).slice(0, 2), ts: 24, dot: cols[k] });
            const va = seg(t, T[k] + .05, T[k] + .4); if (va > 0) { g.save(); g.globalAlpha *= ss(va); U.text(g, K.fmt(y, unit), en[0] + 24, en[1] - 14, { size: 44, weight: k === hi ? 500 : 400, id: 'val:' + k }); g.restore(); }
          });
          notes.forEach(([mk, txt], q) => { const en = iso.L(xr[mk] + 2.8, yS - L_[mk], .4); U.pinAt(g, en[0] + 8, en[1] + 6, { a: seg(t, tNotes[q], tNotes[q] + .5), up: -70, len: 40, dir: 1, lines: [txt.toUpperCase()], ts: 24, dot: 'hero' }); });
        },
      };
    }

    // ---------------------------------------------------------- line / step: an iso ribbon across the screen
    function ribbon(step) {
      const w = 22, d = 22, sp = n <= 2 ? 9 : n === 3 ? 6.5 : 22 / n, mx = Math.max(...ys) || 1, maxH = 9, th = .7;
      const pts = ys.map((y, k) => { const o = (k - (n - 1) / 2) * sp; return [w / 2 + o, d / 2 - o, Math.max(.1, y / mx * maxH)]; });
      const prof = []; pts.forEach((p, k) => { if (step && k) prof.push([p[0], p[1], pts[k - 1][2]]); prof.push(p); });
      const c = C(cols[hi ?? n - 1] === 'stone' ? 'hero' : cols[hi ?? n - 1]);
      T.forEach((tt, k) => { ev(tt - .3, 'pen', { d: .35 }); ev(tt, 'tick', { f: 1800 + k * 200 }); }); ev(T[n - 1] + .1, 'servo', { d: .5, up: 1, gain: .5 });
      const tFill = T[n - 1] + .05;
      // fraction of the profile drawn by time t (reaches point k at T[k])
      const drawn = t => { if (t < T[0] - .3) return -1; for (let k = 0; k < n; k++) if (t < T[k]) return k - 1 + clamp((t - (k ? T[k - 1] : T[0] - .3)) / ((k ? T[k] - T[k - 1] : .3) || 1)); return n - 1; };
      return {
        board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 3.4, k: kFit(w, d, 900), sx: -150, sy: 0 }, desat: focus,
        world(iso, t) {
          const la = seg(t, tA, tA + .45); if (la > 0) iso.line3(P.polyAt([[pts[0][0] - 1.5, pts[0][1] + 1.5, .02], [pts[n - 1][0] + 1.5, pts[n - 1][1] - 1.5, .02]], eo(la)).pts, INK, 2, { dash: [6, 5], layer: iso.L0 + .5 });
          pts.forEach((p, k) => { const a = seg(t, T[k] - .1, T[k] + .25); if (a > 0) iso.box(p[0] - .12, p[1] - .12, 0, .24, .24, p[2] * eo(a), T3('#9AA1AE')); });
          const fa = eo(seg(t, tFill, tFill + .6));
          if (fa > 0) for (let q = 1; q < prof.length; q++) {
            const A = prof[q - 1], B = prof[q], za = A[2] * fa, zb = B[2] * fa, o = [-th * .7, -th * .7];
            iso.add((A[0] + B[0]) / 2 + (A[1] + B[1]) / 2 + (za + zb) / 4, () => {
              iso.face3([[A[0], A[1], 0], [B[0], B[1], 0], [B[0], B[1], zb], [A[0], A[1], za]], tri(c, .22, .26), { out: [1, 1, 0], both: true });
              iso.face3([[A[0], A[1], za], [B[0], B[1], zb], [B[0] + o[0], B[1] + o[1], zb], [A[0] + o[0], A[1] + o[1], za]], tri(c, .22, .26), { out: [0, 0, 1], both: true });
            });
          }
          const dr = drawn(t);
          if (dr >= 0) {
            const part = [], m = Math.floor(dr), stepI = step ? 2 : 1;
            for (let k = 0; k <= m; k++) part.push(prof[k * stepI]);
            if (m < n - 1) { const A = prof[m * stepI], B = prof[(m + 1) * stepI], u = dr - m; if (step) { const M = prof[m * stepI + 1]; part.push(u < .5 ? [lerp(A[0], M[0], u * 2), lerp(A[1], M[1], u * 2), A[2]] : M); if (u >= .5) part.push([B[0], B[1], lerp(M[2], B[2], (u - .5) * 2)]); } else part.push([lerp(A[0], B[0], u), lerp(A[1], B[1], u), lerp(A[2], B[2], u)]); }
            else if (step) { part.length = 0; prof.forEach(p => part.push(p)); }
            iso.line3(part, INK, 3, { layer: iso.L0 + .6 });
          }
        },
        overlay(g, iso, t) {
          headerOverlay(g, t);
          pts.forEach((p, k) => {
            const a = seg(t, T[k], T[k] + .35); if (a <= 0) return; const sc = iso.L(...p), base = iso.L(p[0], p[1], 0);
            g.save(); g.beginPath(); g.arc(sc[0], sc[1], 7 * back(a, 2), 0, TAU); g.fillStyle = PAPER; g.fill(); g.strokeStyle = INK; g.lineWidth = 2.5; g.stroke(); g.restore();
            g.save(); g.globalAlpha *= ss(a); U.text(g, K.fmt(ys[k], unit), sc[0], sc[1] - 24, { size: 42, weight: k === hi ? 500 : 400, align: 'center', id: 'val:' + k }); g.restore();
            U.wrap(xs[k], 23, 260, 500).slice(0, 2).forEach((Ln, q) => U.wipeText(g, Ln, base[0], base[1] + 40 + q * 29, a, { size: 23, weight: 500, align: 'center', id: 'x:' + Ln }));
          });
          notes.forEach(([mk, txt], q) => { const sc = iso.L(...pts[mk]); U.pinAt(g, sc[0] + 30, sc[1] - 60, { a: seg(t, tNotes[q], tNotes[q] + .5), up: 50, len: 40, dir: sc[0] > 1300 ? -1 : 1, lines: [txt.toUpperCase()], ts: 24, dot: 'hero' }); });
        },
      };
    }

    // ---------------------------------------------------------- shares (donut): split slab / stacked tower / Isotype counts
    function shares() {
      const tot = ys.reduce((a, b) => a + b, 0) || 1, isInt = ys.every(y => Number.isInteger(y)) && tot <= 40;
      const style = isInt ? 'isotype' : (v % 2 ? 'stack' : 'split');
      const cs = ys.map((_, k) => C(cols[k]));
      tNotes.forEach(x => ev(x, 'pop', { gain: .6 }));
      if (style === 'isotype') {
        const cats = []; ys.forEach((y, k) => { for (let q = 0; q < y; q++) cats.push(k); });
        const m = cats.length, colsN = Math.min(10, Math.ceil(Math.sqrt(m * 2))), arr = accel(m, tA + .3, T[n - 1], .55);
        const tCol = k => T[cats[k]] ?? T[n - 1];
        for (let q = 0; q < m; q += 2) ev(arr[q], 'tile', { p: 1 + q * .02, gain: .55 });
        const w = 6 + colsN * 1.5, d = 6 + Math.ceil(m / colsN) * 1.5 + 4;
        return {
          board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 1, k: kFit(w, d, 800), sx: -260, sy: 30 }, desat: focus,
          world(iso, t) {
            const ga = seg(t, tA, tA + .5), rows = Math.ceil(m / colsN);   // the grid outline draws first (lines lead)
            if (ga > 0) iso.line3(P.polyAt([[2.6, 2.6, .02], [3 + colsN * 1.5, 2.6, .02], [3 + colsN * 1.5, 3 + rows * 1.5, .02], [2.6, 3 + rows * 1.5, .02], [2.6, 2.6, .02]], eo(ga)).pts, INK, 1.6, { dash: [5, 4], a: .55, layer: iso.L0 + .5 });
            for (let q = 0; q < m; q++) { const st = P.landing(t, arr[q], { H: 4, fall: .22 }); if (!st) continue; const r = Math.floor(q / colsN), c = q % colsN, k = cats[q]; iso.keep = k === hi; const col = t > tCol(q) ? cs[k] : '#D3D6DC'; iso.box(3 + c * 1.5, 3 + r * 1.5, st.dz, 1.1, 1.1, 1.1 * st.sz, tri(col, .22, .26)); iso.keep = false; } },
          overlay(g, iso, t) {
            const h = headerOverlay(g, t);
            ys.forEach((y, k) => { const ka = seg(t, T[k], T[k] + .5); U.keyRow(g, 110, 100 + h + 34 + k * 44, cs[k], `${xs[k]}: ${K.fmt(y, unit)}`, ka, { size: 24 }); });
            U.text(g, `1 cube = 1 ${unit && unit !== '%' ? unit.replace(/s$/, '') : 'unit'}`, 110, 100 + h + 34 + n * 44 + 6, { size: 22, weight: 500, id: 'key1' });
          },
        };
      }
      if (style === 'split') {
        const w = 12, d = 22, Lt = 16, gapT = tDone + .1, yb = [];
        let acc = 0; ys.forEach(y => { yb.push(acc); acc += y / tot * Lt; });
        T.forEach(x => ev(x, 'block', { gain: .6 })); ev(gapT, 'slide', { gain: .6 });
        const segOf = (k, t) => { const gp = eo(seg(t, gapT, gapT + .45)) * .8, y0 = 3 + yb[k] + gp * k, L0 = ys[k] / tot * Lt, lift = k === hi ? 1.6 * back(seg(t, gapT + .2, gapT + .7), 1.6) : 0; return [y0, L0, lift]; };
        return {
          board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 1, k: kFit(w, d, 880), sx: -200, sy: 30 }, desat: focus,
          world(iso, t) {
            const pa = seg(t, tA, tA + .5); if (pa > 0) iso.line3(P.polyAt([[3.2, 2.7, .02], [8.8, 2.7, .02], [8.8, 3.3 + Lt + .8 * (n - 1), .02], [3.2, 3.3 + Lt + .8 * (n - 1), .02], [3.2, 2.7, .02]], eo(pa)).pts, INK, 1.6, { dash: [5, 4], a: .55, layer: iso.L0 + .5 });
            ys.forEach((y, k) => { const st = P.landing(t, T[k], { H: 5 }); if (!st) return; const [y0, L0, lift] = segOf(k, t); iso.keep = k === hi; iso.box(3.5, y0, st.dz + lift, 5, Math.max(.05, L0 - .05), 1.6 * st.sz, tri(cs[k], .22, .26)); iso.keep = false; }); },
          overlay(g, iso, t) {
            headerOverlay(g, t);
            ys.forEach((y, k) => { const [y0, L0, lift] = segOf(k, t), an = iso.L(8.5, y0 + L0 / 2, 1.6 + lift); U.pinAt(g, an[0], an[1], { a: seg(t, T[k] + .1, T[k] + .6), up: 60 + (k % 2) * 50, len: 50, dir: 1, lines: U.wrap(xs[k].toUpperCase(), 24, 360, 600, 3).slice(0, 2), num: K.fmt(y, unit), ns: 42, ts: 24, dot: k === hi ? 'hero' : null }); });
          },
        };
      }
      // stacked tower
      const w = 14, d = 14, Ht = 11, zb = []; let acc = 0; ys.forEach(y => { zb.push(acc); acc += y / tot * Ht; });
      T.forEach(x => ev(x, 'block', { gain: .6 }));
      return {
        board: { w, d, hue: 'cost', name: '' }, frame: { x: w / 2, y: d / 2, z: 5, k: 30, sx: -160, sy: 0 }, desat: focus,
        world(iso, t) {
          const pa = seg(t, tA, tA + .5); if (pa > 0) iso.line3(P.polyAt([[4.6, 9.4, .02], [9.4, 9.4, .02], [9.4, 4.6, .02], [9.4, 4.6, Ht], [4.6, 4.6, Ht], [4.6, 9.4, Ht], [4.6, 9.4, .02]], eo(pa)).pts, INK, 1.6, { dash: [5, 4], a: .5, layer: iso.L0 + .5 });
          ys.forEach((y, k) => { const st = P.landing(t, T[k], { H: 6 }); if (!st) return; iso.keep = k === hi; const out = k === hi ? 1.2 * eo(seg(t, tDone, tDone + .5)) : 0; iso.box(5 + out, 5 + out, zb[k] + st.dz + .04, 4, 4, Math.max(.05, y / tot * Ht - .08) * st.sz, tri(cs[k], .22, .26)); iso.keep = false; }); },
        overlay(g, iso, t) {
          headerOverlay(g, t);
          ys.forEach((y, k) => { const an = iso.L(9 + (k === hi ? 1.2 : 0), 5, zb[k] + y / tot * Ht / 2); U.pinAt(g, an[0], an[1], { a: seg(t, T[k] + .1, T[k] + .6), up: 20 + k * 6, len: 70 + k * 10, dir: 1, lines: U.wrap(xs[k].toUpperCase(), 24, 360, 600, 3).slice(0, 2), num: K.fmt(y, unit), ns: 40, ts: 24, dot: k === hi ? 'hero' : null }); });
        },
      };
    }
  }
  return { chart };
}

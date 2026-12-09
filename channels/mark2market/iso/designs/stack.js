// Hand designs for ai-startups ch04 "Follow the Dollar" (Isometric Infographic look).
//
// ch04_s000 (span s000..s014, 0-72.3 s): ONE continuous tower world, first act of the chapter (it draws its own title). Four floating floors, APP / MODEL LAB / CLOUD / CHIPS,
// s000: the chapter title on a floating plate above four dashed floor outlines, a coin falling through them ("each one takes
// a cut"); then the floors are built top-down as the narration walks down the stack (s001-s007), then the approved style-test film
// (channels/mark2market/style-tests/iso-infographic/film.js, Shubham picked the look from it) ported scene for scene for
// s008-s014: coin falls to the chip, focus on one company, chip cutaway full of profit, 100 cent tiles (~75% kept), revenue
// towers (more than doubled), the analyst's margin blocks on ledges, the shape that holds, "further from the chip" arrow and
// the legend end frame. The film's own clock (tau, seconds of its 35 s narration) is warped onto this chapter's words_t with
// word anchors, so every beat lands on the same spoken word as in the style test.
//
// ch04_s022 (span s022..s024): the made-up $20 writing app. A $20 price ceiling over three users' monthly token bills
// ($1, $8, $40); the power user's stack pierces the ceiling. ILLUSTRATIVE throughout.
//
// Layout note: the tower is ~70 cells tall. The film culls a board when its footprint (z -2.5..11) is off screen, so the
// tower stands with its floors at local z -30 (chips) .. +30 (app): the footprint check then always covers the floor in view.

const TOWER_DZ = -30;                                       // style-film z (chips 0 .. app 60) -> board-local z

function towerAct(K, i, s) {
  const { P, U, HUE, INK, PAPER, tri, mix, hex, clamp, lerp, seg, ss, eo, eio, back, hash, TAU, C30, hatch, cutLine, ring, haloText, ev } = K;
  const S = K.S, idx = id => { const j = S.findIndex(x => x.id === id); if (j < 0) throw new Error('missing ' + id); return j; };
  const I1 = idx('ch04_s014'), span = I1 - i + 1;
  if (S[i].id !== 'ch04_s000' || span < 8) throw new Error('unexpected scene order');
  const ix = n => idx('ch04_s' + String(n).padStart(3, '0'));
  const w = (n, word, k = 0, fb = null) => K.wtry(ix(n), word, k) ?? fb ?? (K.t0s(ix(n)) + .3);

  // ---------------------------------------------------------------- palette (channel meanings)
  const AMBER = HUE.hero, SKY = HUE.compute, LAV = HUE.model, MINT = HUE.kept, GRAPH = HUE.cost, STEEL = HUE.stone, CORAL = HUE.loss;
  const APPC = hex(mix(LAV, '#FFFFFF', .32));               // apps: the light end of the model/software hue (coral is below-zero only)
  const pale = (c, f = .74) => hex(mix(c, '#F6F6EF', f));
  const SZ = 16;
  const Z = { chips: 0, cloud: 20, lab: 40, app: 60 };
  const FLOORS = [['chips', 'CHIPS', AMBER], ['cloud', 'CLOUD', SKY], ['lab', 'MODEL LAB', LAV], ['app', 'APP', APPC]];
  const BP = { x: 0.2, y: 21, s: 15.5 };                   // plate B: 100 cent tiles (front-left of the tower)
  const CP = { x: 25, y: 6, s: 12 };                        // plate C: revenue towers (right of the tower)

  // ---------------------------------------------------------------- the film clock: tau (style-test seconds) <-> chapter t
  const AN = [
    [0.18, w(8, 'And')], [1.46, w(8, 'buy')], [1.80, w(8, 'chips', 0)], [2.82, w(8, 'Most')], [3.78, w(8, 'chips', 1)], [4.56, w(8, 'one')],
    [6.30, w(9, 'NVIDIA')], [7.88, w(9, 'bottom')], [8.98, w(9, 'extraordinarily')], [9.66, w(9, 'profitable')],
    [10.98, w(10, 'quarter')], [12.56, w(10, 'margin')], [14.20, w(10, 'seventy-five')], [16.50, w(10, 'Revenue')], [17.50, w(10, 'doubled')], [18.24, w(10, 'earlier')],
    [19.20, w(11, "analyst's")], [20.76, w(11, 'stack')], [21.58, w(11, 'chipmakers')], [22.46, w(11, 'seventy-five')],
    [24.56, w(12, 'labs')], [25.44, w(12, 'fifty')], [26.04, w(12, 'application')], [27.32, w(12, 'thin')], [28.00, w(12, 'negative')],
    [29.38, w(13, 'numbers')], [31.06, w(13, 'shape')], [31.42, w(13, 'held')], [32.32, w(14, 'further')], [33.70, w(14, 'less')], [34.56, w(14, 'keep')],
  ].sort((a, b) => a[0] - b[0]);
  for (let k = 1; k < AN.length; k++) if (AN[k][1] <= AN[k - 1][1]) AN[k][1] = AN[k - 1][1] + .05;    // keep it monotone
  const fwd = tau => {                                       // tau -> chapter seconds
    if (tau <= AN[0][0]) return AN[0][1] + (tau - AN[0][0]);
    for (let k = 1; k < AN.length; k++) if (tau <= AN[k][0]) { const [a0, b0] = AN[k - 1], [a1, b1] = AN[k]; return lerp(b0, b1, (tau - a0) / (a1 - a0)); }
    const L = AN[AN.length - 1]; return L[1] + (tau - L[0]);
  };
  const inv = t => {                                         // chapter seconds -> tau
    if (t <= AN[0][1]) return AN[0][0] + (t - AN[0][1]);
    for (let k = 1; k < AN.length; k++) if (t <= AN[k][1]) { const [a0, b0] = AN[k - 1], [a1, b1] = AN[k]; return lerp(a0, a1, (t - b0) / (b1 - b0)); }
    const L = AN[AN.length - 1]; return L[0] + (t - L[1]);
  };
  const T = {
    buy: 1.46, chips1: 1.80, land: 2.85, most: 2.82, chips2: 3.78, one: 4.56, nvidia: 6.30, bottom: 7.88, extra: 8.98, profit: 9.66,
    quarter: 10.98, margin: 12.56, p75: 14.20, revenue: 16.50, doubled: 17.50, earlier: 18.24, analyst: 19.20, stack: 20.76,
    chipm: 21.58, n75: 22.46, labs: 24.56, n50: 25.44, apps: 26.04, thin: 27.32, negative: 28.00, numbers: 29.38, shape: 31.06, held: 31.42,
    further: 32.32, less: 33.70, keep: 34.56,
  };

  // ---------------------------------------------------------------- the build-up clock (chapter seconds, s001-s007)
  const A = {
    falls: w(0, 'falls'), stackW: w(0, 'stack'), cut: w(0, 'cut'),
    top: w(1, 'top'), app: w(1, 'app'),
    coding: w(2, 'coding'), writing: w(2, 'writing'), chatbot: w(2, 'chatbot'),
    own: w(3, 'own'),
    request: w(4, 'request'), model: w(4, 'model'), lab: w(4, 'lab'), openai: w(4, 'OpenAI'), anthropic: w(4, 'Anthropic'), google: w(4, 'Google'),
    pay: w(5, 'pay'), text: w(5, 'text', 0), back: w(5, 'back'), tokens: w(5, 'tokens'), chunks: w(5, 'chunks'),
    s6: K.t0s(ix(6)), computing: w(6, 'computing'),
    rents: w(7, 'rents'), cloud: w(7, 'cloud'), amazon: w(7, 'Amazon'), microsoft: w(7, 'Microsoft'), google2: w(7, 'Google'), contracts: w(7, 'contracts'),
  };
  const T0 = fwd(0);                                         // film start (s008 "And")

  // ---------------------------------------------------------------- data from the scene JSON
  const s10 = S[ix(10)], s12 = S[ix(12)];
  const GM = (s10.stat && s10.stat.value) || '~75%';
  const GM_SRC = s10.source || 'NVIDIA results';
  const GM_PERIOD = ((s10.stat && s10.stat.label) || '').match(/Q\d FY\d{4}/)?.[0] || '';
  const CH = s12.chart || {}, CHY = CH.y || [75, 50];
  const N75 = '~' + CHY[0] + (CH.unit || '%'), N50 = '~' + CHY[1] + (CH.unit || '%');
  const APPS_NOTE = ((CH.annotations || [])[0] || [0, 'Apps: thin to negative'])[1].replace(/^Apps:\s*/i, '');
  const AN_SRC = s12.source || 'Dadalogue Substack (illustrative)';

  // ---------------------------------------------------------------- small helpers (local frame = style coords pushed by TOWER_DZ)
  let base = 0;
  const LY = v => base + v * .08;                            // style layer numbers (5..100) -> this board's layer slot
  const comp = (iso, x, y, z, fn, bias = 0) => { const W = iso.w(x, y, z); iso.add(W[0] + W[1] + W[2] + bias, fn); };
  const quad = P.quad, polyAt = P.polyAt;
  function groundShadow(iso, x, y, w2, d, zg) {
    iso.add(-1e6, () => {
      const g = iso.g, c = [[x, y], [x + w2, y], [x + w2, y + d], [x, y + d]].map(p => iso.L(p[0] + 2.5, p[1] + 2.5, zg));
      g.save(); g.filter = `blur(${Math.max(3, iso.cam.k * 2.4)}px)`; iso.poly(c, 'rgba(50,58,80,0.14)'); g.restore();
    }, base);
  }
  function slab(iso, x0, y0, z0, w2, d, hue, name, o = {}) {
    iso.box(x0, y0, z0 - .7, w2, d, .7, tri(pale(hue, .8), .25, .12), { bias: -1000 });
    iso.box(x0, y0, z0 - 2.3, w2, d, 1.6, tri(hue, .2, .26), { bias: -1000, decal: I => {
      if (iso.cam.k < 8) return;
      const pc = hex(mix(hue, INK, .45)), n1 = Math.round(w2 * 1.6), n2 = Math.round(d * 1.6), sk = o.skip || Math.ceil((name || '').length * .62 * (o.size || 1.05) * 1.6 + 2);
      for (let k = sk; k < n1; k++) { const xa = x0 + (k + .3) / n1 * w2, xb = xa + .32 / 1.6; quad(I, [[xa, y0 + d, z0 - 2.15], [xb, y0 + d, z0 - 2.15], [xb, y0 + d, z0 - 1.95], [xa, y0 + d, z0 - 1.95]], pc); }
      for (let k = 0; k < n2; k++) { const ya = y0 + (k + .3) / n2 * d, yb = ya + .32 / 1.6; quad(I, [[x0 + w2, ya, z0 - 2.15], [x0 + w2, yb, z0 - 2.15], [x0 + w2, yb, z0 - 1.95], [x0 + w2, ya, z0 - 1.95]], pc); }
    } });
    if (name && iso.cam.k > 6) iso.text3(name, x0 + .8, y0 + d + .03, z0 - 1.12, { plane: 'xz', size: o.size || 1.05, weight: 600, face: PAPER, track: 14, bias: -900, base: 'middle' });
  }
  // floor arrival: drops from above with an 18 % squash (landing), whole floor as one frame
  const floorIn = (iso, t, tl, key, fn) => {
    const st = tl == null ? { dz: 0, sz: 1 } : P.landing(t, tl, { H: 9, fall: .42, sq: .12, d: .3 });
    if (!st) return false;
    iso.push(0, 0, Z[key] + st.dz, 0, 1, st.sz); fn(iso); iso.pop(); return true;
  };

  // ---------------------------------------------------------------- chips floor (style film)
  const HOUSE = { x: 4.75, y: 4.75, z: .6, w: 6.5, d: 6.5, h: 2.6 };
  function smallChip(iso, x, y, sz, h) {
    iso.box(x, y, 0, sz, sz, .35, tri('#7B808C'));
    iso.box(x + sz * .16, y + sz * .16, .35, sz * .68, sz * .68, h, tri(STEEL));
    iso.box(x + sz * .34, y + sz * .34, .35 + h, sz * .32, sz * .32, .12, tri('#C8CDD6'));
  }
  function gpu(iso, x, y, z, sc = 1) {
    iso.box(x, y, z, 1.3 * sc, 1.3 * sc, .22 * sc, tri(GRAPH));
    iso.box(x + .35 * sc, y + .35 * sc, z + .22 * sc, .6 * sc, .6 * sc, .16 * sc, tri(AMBER));
  }
  function coinAt(iso, x, y, z, sc = 1, sq = 0) {
    if (sc <= .01) return;
    const h = .3 * sc * (1 - sq), r = .85 * sc * (1 + sq * .5);
    iso.cyl(x, y, z, r, h, tri(MINT, .25, .25), { n: 22 });
    if (iso.cam.k > 9) iso.text3('$', x - .05 * sc, y + .05 * sc, z + h + .01, { plane: 'xy', size: 1.15 * sc, weight: 700, face: hex(mix(MINT, INK, .35)), align: 'center', base: 'middle', bias: .5 });
  }
  function amberChip(iso, tau) {
    const keep0 = iso.keep; iso.keep = true;
    iso.box(3.5, 3.5, 0, 9, 9, .6, tri(GRAPH), { decal: I => {
      if (iso.cam.k < 9) return;
      for (let k = 0; k < 9; k++) { const u = 3.95 + k * .95; quad(I, [[u, 11.85, .601], [u + .5, 11.85, .601], [u + .5, 12.3, .601], [u, 12.3, .601]], '#D9C18A'); quad(I, [[11.85, u, .601], [12.3, u, .601], [12.3, u + .5, .601], [11.85, u + .5, .601]], '#D9C18A'); quad(I, [[u, 3.7, .601], [u + .5, 3.7, .601], [u + .5, 4.15, .601], [u, 4.15, .601]], '#D9C18A'); quad(I, [[3.7, u, .601], [4.15, u, .601], [4.15, u + .5, .601], [3.7, u + .5, .601]], '#D9C18A'); }
    } });
    const H = HOUSE, X = H.x + H.w, Y = H.y + H.d, Zt = H.z + H.h, AM = tri(AMBER, .22, .24);
    const sk = ss(seg(tau, 9.28, 9.63)), rim = seg(tau, 9.49, 9.63);
    if (sk <= 0) {
      iso.box(H.x, H.y, H.z, H.w, H.d, H.h, AM);
      iso.box(6.75, 6.75, Zt, 2.5, 2.5, .3, tri(hex(mix(AMBER, '#FFF7E6', .35))));
    } else {
      const wt = .32, stub = .55;
      comp(iso, H.x + H.w / 2, H.y + H.d / 2, H.z + H.h / 2, () => {
        const g = iso.g;
        iso.boxNow(H.x, H.y, H.z, wt, H.d, H.h, AM); iso.boxNow(H.x, H.y, H.z, H.w, wt, H.h, AM);
        iso.boxNow(H.x + wt, H.y + wt, H.z, H.w - wt, H.d - wt, .12, tri('#3F3A45'));
        const stacks = [[5.6, 5.6, 2.0], [7.6, 5.4, 1.6], [9.7, 5.7, 2.2], [5.5, 7.7, 1.5], [7.7, 7.7, 2.3], [9.8, 7.6, 1.7], [5.7, 9.8, 1.9], [7.6, 9.9, 1.4], [9.7, 9.8, 2.0]];
        stacks.sort((a, b) => (a[0] + a[1]) - (b[0] + b[1]));
        stacks.forEach(([cx, cy, hh], k) => {
          const tt = 9.66 + ((cx * 3 + cy * 7) % 9) * .055, f = tau < tt ? 0 : back(seg(tau, tt, tt + .28), 2.2);
          if (f <= 0) return; const n = Math.round(hh * .62 / .22), ch = .22 * f;
          for (let j = 0; j < n; j++) { const z0 = H.z + .12 + j * ch, odd = (j + k) % 2; iso.cylNow(cx + (hash(k * 9 + j) - .5) * .08, cy, z0, odd ? .62 : .66, ch, tri(odd ? hex(mix(MINT, INK, .12)) : MINT, .28, .25), { n: 18 }); }
        });
        const htop = pts => hatch(g, pts.map(p => iso.L(p[0], p[1], p[2])), { sp: 5, lw: 1 });
        if (rim > 0) { g.save(); g.globalAlpha *= rim; htop([[H.x, H.y, Zt], [X, H.y, Zt], [X, H.y + wt, Zt], [H.x + wt, H.y + wt, Zt], [H.x + wt, Y, Zt], [H.x, Y, Zt]]); g.restore(); }
        iso.boxNow(X - wt, H.y, H.z, wt, H.d, stub, AM); iso.boxNow(H.x, Y - wt, H.z, H.w, wt, stub, AM);
        if (rim > 0) { g.save(); g.globalAlpha *= rim; htop([[X - wt, H.y, H.z + stub], [X, H.y, H.z + stub], [X, Y, H.z + stub], [H.x, Y, H.z + stub], [H.x, Y - wt, H.z + stub], [X - wt, Y - wt, H.z + stub]]); g.restore(); }
        if (sk < 1) {                                        // the skin: lid up, front walls out along their normals (motion, then a quick fade)
          const a0 = 1 - seg(sk, .1, .75), off = sk * 3.2, al0 = iso.alpha;
          iso.alpha = al0 * a0;
          iso.boxNow(X - wt + off, H.y, H.z + stub, wt, H.d, H.h - stub, AM); iso.boxNow(H.x, Y - wt + off, H.z + stub, H.w, wt, H.h - stub, AM);
          iso.boxNow(H.x, H.y, Zt + off * 1.2, H.w, H.d, .3, AM);
          iso.alpha = al0;
        }
      }, .2);
    }
    iso.keep = keep0;
  }
  function chipsFloor(iso, tau) {
    slab(iso, 0, 0, 0, SZ, SZ, AMBER, 'CHIPS');
    const others = [[.7, .7, 2.6, 1.1], [12.4, .8, 2.9, 1.4], [.8, 12.5, 2.7, 1.0], [12.6, 12.7, 2.5, 1.2]];
    others.forEach(([x, y, sz, h], k) => {
      const tl = T.most + .05 + k * .11, f = seg(tau, tl - .25, tl);
      if (tau < tl - .25) return;
      const dz = (1 - f) * (1 - f) * 6, q = tau > tl ? Math.sin(clamp((tau - tl) / .18) * Math.PI) * .18 * (1 - clamp((tau - tl) / .18)) : 0;
      iso.push(0, 0, dz); smallChip(iso, x, y, sz, h * (1 - q)); iso.pop();
    });
    amberChip(iso, tau);
    for (let j = 0; j < 5; j++) {                            // GPU packages slide out of the big chip: what the cloud buys
      const t0 = T.chips2 + j * .17, f = eio(seg(tau, t0, t0 + .38));
      if (tau < t0) continue;
      const x = lerp(11.3, 13.4, f), z = lerp(.6, 0, f) + Math.sin(f * Math.PI) * .5, y = 4.55 + j * 1.5;
      const k0 = iso.keep; iso.keep = true; gpu(iso, x, y, z); iso.keep = k0;
    }
  }
  // ---------------------------------------------------------------- cloud floor
  function cloudFloor(iso, t) {
    slab(iso, 0, 0, 0, SZ, SZ, SKY, 'CLOUD');
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
      const x = 2 + c * 3.4, y = 2.2 + r * 3.9, on0 = seg(t, A.rents + (r * 3 + c) * .06, A.rents + (r * 3 + c) * .06 + .1);
      iso.box(x, y, 0, 1.7, 1.2, 3.5, tri(SKY, .22, .26), { decal: I => {
        if (iso.cam.k < 9) return;
        for (let q = 0; q < 5; q++) for (let p = 0; p < 3; p++) {
          const on = on0 > 0 && hash(r * 31 + c * 7 + q * 3 + p + Math.floor(t * 3 + (r + c + q) * .37) * 13) > .45;
          const xa = x + .25 + p * .45, za = .55 + q * .58;
          quad(I, [[xa, y + 1.21, za], [xa + .22, y + 1.21, za], [xa + .22, y + 1.21, za + .14], [xa, y + 1.21, za + .14]], on ? '#E8F4FF' : '#2F5F95');
        }
        for (let q = 0; q < 6; q++) { const za = .4 + q * .5; quad(I, [[x + 1.71, y + .15, za], [x + 1.71, y + 1.05, za], [x + 1.71, y + 1.05, za + .06], [x + 1.71, y + .15, za + .06]], '#2C5A8C'); }
      } });
    }
    iso.cyl(13.4, 3.2, 0, .9, 1.4, tri('#C9D3DE'), { n: 20 });
    iso.cyl(13.4, 12.6, 0, .9, 1.4, tri('#C9D3DE'), { n: 20 });
  }
  // ---------------------------------------------------------------- model lab floor
  function labFloor(iso) {
    slab(iso, 0, 0, 0, SZ, SZ, LAV, 'MODEL LAB');
    comp(iso, 8, 8, 2.5, () => {
      const post = tri(hex(mix(LAV, INK, .3))), PL = tri(LAV, .25, .24);
      for (let j = 0; j < 4; j++) {
        const zb = j * 1.35, zp = zb + 1.0;
        for (const [px, py] of [[4.2, 4.2], [11.4, 4.2], [4.2, 11.4]]) iso.boxNow(px, py, zb, .38, .38, 1.0, post);
        iso.boxNow(4, 4, zp, 8, 8, .35, PL);
        for (let n = 0; n < 4; n++) { const nx = 5.2 + n * 1.85, ny = 5.2 + ((n * 2 + j) % 4) * 1.85; iso.sphereNow(nx, ny, zp + .7, .42, tri(j === 3 ? '#C9C1F2' : '#6E62B8'), { hi: false }); }
        iso.boxNow(11.4, 11.4, zb, .38, .38, 1.0, post);
      }
    });
    iso.box(13.2, 1.6, 0, 1.5, 1.1, 2.6, tri(hex(mix(LAV, '#9AA1AE', .5))));
    iso.box(1.4, 13.2, 0, 1.1, 1.5, 2.2, tri(hex(mix(LAV, '#9AA1AE', .5))));
  }
  // ---------------------------------------------------------------- app floor: three app screens (coding / writing / chatbot), people
  const SCREENS = [[3.2, 3.4, 'coding'], [7.4, 3.4, 'writing'], [11.6, 3.4, 'chatbot']];
  function appFloor(iso, t) {
    slab(iso, 0, 0, 0, SZ, SZ, APPC, 'APP');
    SCREENS.forEach(([x, y, kind], k) => {
      const st = P.rising(t, A[kind] - .1, .45); if (!st) return;
      iso.push(x, y, 0, 0, 1, st.sz);
      iso.box(0, 0, 0, .5, 2.8, 4.6, tri(APPC, .22, .25), { decal: I => {
        if (iso.cam.k < 9) return;
        const X = .51; quad(I, [[X, .22, .45], [X, 2.58, .45], [X, 2.58, 4.25], [X, .22, 4.25]], '#F6F3FC');
        if (kind === 'coding') for (let r = 0; r < 7; r++) { const ind = (r * 7 % 3) * .3, len = .6 + hash(r * 3.3 + 1) * 1.2, za = 3.85 - r * .48; quad(I, [[X, .45 + ind, za], [X, .45 + ind + len, za], [X, .45 + ind + len, za + .16], [X, .45 + ind, za + .16]], r % 3 === 0 ? LAV : (r % 3 === 1 ? '#7FD1B4' : '#B9BCC6')); }
        if (kind === 'writing') { quad(I, [[X, .45, 3.7], [X, 1.9, 3.7], [X, 1.9, 3.95], [X, .45, 3.95]], LAV); for (let r = 0; r < 7; r++) { const len = r % 4 === 3 ? 1.1 : 1.9, za = 3.3 - r * .4; quad(I, [[X, .45, za], [X, .45 + len, za], [X, .45 + len, za + .12], [X, .45, za + .12]], '#B9BCC6'); } }
        if (kind === 'chatbot') for (let r = 0; r < 4; r++) { const lft = r % 2 === 0, y0 = lft ? .4 : 1.0, za = 3.55 - r * .85; quad(I, [[X, y0, za], [X, y0 + 1.2, za], [X, y0 + 1.2, za + .55], [X, y0, za + .55]], lft ? '#E3DEF7' : LAV); }
      } });
      iso.pop();
    });
    const ppl = [[12.5, 12.2, GRAPH, 'cap'], [6.0, 12.8, '#7E8796', null], [9.3, 10.4, '#4E5560', null]];
    ppl.forEach(([x, y, body, hat], k) => {
      const st = P.landing(t, A.app + k * .12, { H: 3, fall: .25 }); if (!st) return;
      P.figure(iso, x, y, st.dz, { body, hat, t, face: k % 2 ? -1 : 1, arm: .35, tool: (g2, ex, ey, h) => { g2.fillStyle = LAV; g2.fillRect(ex - .05 * h, ey - .12 * h, .1 * h, .16 * h); } });
    });
    P.put(iso, t, A.app - .05, 2.6, 9.0, 0, I => P.phone(I, { tiles: clamp((t - A.app) / .6), c: LAV, h: 3.2 }));
  }

  // ---------------------------------------------------------------- the analyst's margin blocks on ledges
  const BAR = { x: 17.4, y: .5, w: 3, d: 3 }, PER = .11;   // 0.11 world units per percentage point (illustrative)
  const ledgeA = (tau, k) => eo(seg(tau, 20.45 + k * .08, 20.95 + k * .08));
  const wob = (tau, k) => { const e = seg(tau, 29.2, 29.7) * (1 - seg(tau, 30.7, 31.2)); return 1 + e * .07 * Math.sin((tau - 29.2) * 7.5 + k * 2.1); };
  const barH = tau => ({
    chips: CHY[0] * PER * eo(seg(tau, T.chipm, T.n75 + .1)) * wob(tau, 0),
    lab: CHY[1] * PER * eo(seg(tau, T.labs, T.n50 + .1)) * wob(tau, 2),
    app: .32 * eo(seg(tau, T.apps + .3, T.thin)) * wob(tau, 3),
  });
  const notchD = tau => 2.6 * eo(seg(tau, T.negative, T.negative + .4)) * (1 + (wob(tau, 5) - 1) * 1.5);
  function ledges(iso, tau) {
    const h = barH(tau);
    FLOORS.forEach(([key, , hue], k) => {
      const a = ledgeA(tau, k); if (a <= 0) return; const z0 = Z[key]; iso.L0 = LY(10 * (k + 1));
      iso.box(16, 0, z0 - .55, 6 * a, 4, .55, tri(pale(hue, .55), .2, .2));
      if (key === 'cloud' && a > .9) iso.line3([[BAR.x, BAR.y, z0 + .02], [BAR.x + BAR.w, BAR.y, z0 + .02], [BAR.x + BAR.w, BAR.y + BAR.d, z0 + .02], [BAR.x, BAR.y + BAR.d, z0 + .02], [BAR.x, BAR.y, z0 + .02]], INK, 1.5, { dash: [5, 4], a: .6, bias: 2 });
      const hh = h[key]; if (hh > .01) iso.box(BAR.x, BAR.y, z0, BAR.w, BAR.d, hh, tri(MINT, .25, .25), { bias: .3 });
    });
    const d = notchD(tau); iso.L0 = LY(40);
    if (d > .02) {
      const z1 = Z.app - .55, z0 = z1 - d, X = BAR.x + BAR.w, Y = BAR.y + BAR.d, x0 = BAR.x, y0 = BAR.y;
      comp(iso, X, Y, z0 - 1, () => {
        const g = iso.g, Pp = p => iso.L(p[0], p[1], p[2]);
        const fx = [[X, y0, z1], [X, Y, z1], [X, Y, z0], [X, y0, z0]].map(Pp), fy = [[x0, Y, z1], [X, Y, z1], [X, Y, z0], [x0, Y, z0]].map(Pp);
        hatch(g, fy, { fill: '#FBE3DC', color: 'rgba(232,115,90,.9)', sp: 6, lw: 1.6, edge: .01 });
        hatch(g, fx, { fill: '#F6D3C9', color: 'rgba(200,85,62,.9)', sp: 6, lw: 1.6, edge: .01 });
        g.save(); g.strokeStyle = INK; g.lineWidth = 1.6; g.setLineDash([5, 4]); g.beginPath();
        const o = [[x0, Y, z1], [x0, Y, z0], [X, Y, z0], [X, y0, z0], [X, y0, z1]].map(Pp); o.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.moveTo(...Pp([X, Y, z0])); g.lineTo(...Pp([X, Y, z1])); g.stroke(); g.restore();
      });
    }
  }
  // ---------------------------------------------------------------- plate B: 100 cent tiles = $1 of revenue
  const TILE = 1.0, GAP = 1.38, OFF = .95;
  const tileArrive = k => k < 4 ? T.quarter + .02 + k * .18 : k < 16 ? 11.66 + (k - 4) * .045 : 12.2 + Math.floor((k - 16) / 28) * .13 + hash(k * 3.7) * .07;
  const tileCost = k => 12.62 + k * .013, tileKeep = k => 13.02 + (k - 25) / 74 * 1.12;
  function plateB(iso, tau) {
    if (tau < T.quarter - 1.2) return;
    const st = P.landing(tau, T.quarter - .55, { H: 6, fall: .35, sq: .1 }); if (!st) return;
    iso.push(0, 0, st.dz, 0, 1, st.sz);
    slab(iso, BP.x, BP.y, 0, BP.s, BP.s, GRAPH, 'EACH $1 OF NVIDIA REVENUE', { size: .82 });
    for (let k = 0; k < 100; k++) {
      const r = Math.floor(k / 10), c = k % 10, ta = tileArrive(k);
      if (tau < ta - .26) continue;
      let z = 0, sq = 0;
      if (tau < ta) { const f = (ta - tau) / .26; z = f * f * 5; } else { const q = clamp((tau - ta) / .2); sq = Math.sin(q * Math.PI) * .18 * (1 - q); }
      let col = AMBER, hgt = .5;
      if (k < 25) { const f = seg(tau, tileCost(k), tileCost(k) + .1); col = hex(mix(AMBER, GRAPH, f)); hgt = lerp(.5, .3, f); }
      else { const tk = tileKeep(k), f = seg(tau, tk, tk + .08); col = hex(mix(AMBER, MINT, f)); if (tau > tk && tau < tk + .25) z += Math.sin(seg(tau, tk, tk + .25) * Math.PI) * .35; }
      iso.box(BP.x + OFF + c * GAP, BP.y + OFF + r * GAP, z, TILE, TILE, hgt * (1 - sq), tri(col, .24, .24));
    }
    iso.pop();
  }
  // ---------------------------------------------------------------- plate C: revenue, a year earlier vs most recent quarter
  const BLK = 2.6, BH = 1.1;
  function plateC(iso, tau) {
    if (tau < T.revenue - 1) return;
    const st = P.landing(tau, T.revenue - .2, { H: 6, fall: .35, sq: .1 }); if (!st) return;
    iso.push(0, 0, st.dz, 0, 1, st.sz);
    slab(iso, CP.x, CP.y, 0, CP.s, CP.s, GRAPH, 'NVIDIA REVENUE', { size: .82 });
    const ex = CP.x + 1.6, ey = CP.y + 4.6, rx = CP.x + 7.2, ry = CP.y + 4.6;
    const drop = (x, y, j, tl, h, col) => {
      if (tau < tl - .22) return; let dz = 0, q = 0;
      if (tau < tl) { const f = (tl - tau) / .22; dz = f * f * 6; } else { const u = clamp((tau - tl) / .18); q = Math.sin(u * Math.PI) * .16 * (1 - u); }
      iso.box(x, y, j * (BH + .04) + dz, BLK, BLK, h * (1 - q), tri(col, .22, .24));
    };
    for (let j = 0; j < 3; j++) drop(ex, ey, j, 16.8 + j * .1, BH, hex(mix(AMBER, '#B8B2A6', .45)));
    for (let j = 0; j < 6; j++) drop(rx, ry, j, 17.18 + j * .085, BH, AMBER);
    drop(rx, ry, 6, 17.18 + 6 * .085 + .05, .85, AMBER);
    const gA = seg(tau, 16.95, 17.25);                     // dashed ghost: exactly twice the earlier tower
    if (gA > 0) {
      const h2 = 6 * (BH + .04) - .04, x0 = rx - .12, y0 = ry - .12, x1 = rx + BLK + .12, y1 = ry + BLK + .12;
      const top = [[x0, y0, h2], [x1, y0, h2], [x1, y1, h2], [x0, y1, h2], [x0, y0, h2]];
      const { pts } = polyAt([[x1, y1, 0], [x1, y1, h2], ...top.slice(2), ...top.slice(0, 3)], gA);
      iso.line3(pts, INK, 1.8, { dash: [6, 5], layer: LY(100) });
      if (gA >= 1) { iso.line3([[x1, y0, 0], [x1, y0, h2]], INK, 1.8, { dash: [6, 5], layer: LY(100) }); iso.line3([[x0, y1, 0], [x0, y1, h2]], INK, 1.8, { dash: [6, 5], layer: LY(100) }); }
    }
    iso.pop();
  }
  // ---------------------------------------------------------------- routes down the outside of the tower (x = 17.4)
  const RQ = [[12.8, 12, Z.app], [17.4, 12, Z.app], [17.4, 12, Z.lab + .1], [12.8, 12, Z.lab + .1]];          // request: app -> lab
  const PAYL = [[12.8, 13.6, Z.app], [17.4, 13.6, Z.app], [17.4, 13.6, Z.lab + .1], [12.8, 13.6, Z.lab + .1]]; // $ per token: app -> lab
  const TOK = [[12.8, 10.4, Z.lab], [17.4, 10.4, Z.lab], [17.4, 10.4, Z.app + .1], [12.8, 10.4, Z.app + .1]];  // tokens back up
  const PAYC = [[12.8, 13.6, Z.lab], [17.4, 13.6, Z.lab], [17.4, 13.6, Z.cloud + .1], [12.8, 13.6, Z.cloud + .1]]; // $ for compute
  const ROUTE = [[12.8, 8.2, Z.cloud], [17.4, 8.2, Z.cloud], [17.4, 8.2, 4.4], [8.1, 8.1, 3.4]];                  // style: cloud -> chip
  function coinState(tau) {
    if (tau < T.buy) return null;
    const pop = back(seg(tau, T.buy, T.buy + .3), 2.4);
    if (tau < 2.0) return { p: ROUTE[0], s: pop, sq: 0 };
    if (tau < T.land) { const { p } = polyAt(ROUTE, eio(seg(tau, 2.0, T.land))); return { p, s: 1, sq: 0 }; }
    const q = clamp((tau - T.land) / .2), sq = Math.sin(q * Math.PI) * .25 * (1 - q), sink = seg(tau, 3.5, 3.72);
    if (sink >= 1) return null;
    return { p: ROUTE[3], s: 1 - eo(sink), sq };
  }
  const tokenStream = t => {                                 // token cubes riding up from the lab to the app (pure function of t)
    const a = A.text - .1, b = A.s6 + .4, out = [];
    if (t < a || t > b + 1.6) return out;
    for (let k = 0; k < 14; k++) {
      const st = a + k * .42; if (t < st) break;
      const f = (t - st) / 1.6; if (f > 1) continue;
      if (st > b) break;
      out.push(polyAt(TOK, eio(f)).p);
    }
    return out;
  };

  // ---------------------------------------------------------------- s000 title + falling coin
  const TS = 2.0, TITLE = U.wrap(String(S[i].prompt || 'Follow the Dollar').toUpperCase(), 100, 14.2 / TS * 100, 600, 6).slice(0, 2);
  const TT = TITLE.map((_, k) => K.t0s(i) + .5 + k * .22);
  const LAND = { app: A.top, lab: A.model, cloud: A.computing, chips: fwd(T.chips1 - .3) };
  const CUTS = [0, 1, 2, 3].map(k => A.falls + .35 + k * .5);         // the coin passes app, lab, cloud, chips planes
  const coinFall = t => {
    if (t < A.falls - .25 || t > A.top) return null;
    const P0 = [[A.falls - .25, Z.app + 7], [A.falls, Z.app + 6], ...CUTS.map((tp, k) => [tp, Z[FLOORS[3 - k][0]] + .02])];
    let z = P0[P0.length - 1][1];
    for (let k = 1; k < P0.length; k++) if (t <= P0[k][0]) { const [a0, z0] = P0[k - 1], [a1, z1] = P0[k], f = (t - a0) / (a1 - a0); z = lerp(z0, z1, f * f); break; }
    const passed = CUTS.filter(tp => t >= tp).length;
    return { z, s: (1 - .12 * passed) * back(seg(t, A.falls - .25, A.falls), 2) * (1 - eo(seg(t, A.top - .35, A.top))) };
  };
  TT.forEach((x, k) => ev(x, 'block', { gain: .8 })); ev(TT[TT.length - 1] + .3, 'note', { m: 67, gain: .7 });
  ev(A.falls - .25, 'coin', { gain: .8 }); CUTS.forEach(x => ev(x, 'tick', { gain: .7 })); ev(A.top - .8, 'servo', { gain: .5, up: 1 });

  // ---------------------------------------------------------------- camera (frames in style coords; z shifted by TOWER_DZ)
  const F = (x, y, z, k) => ({ x, y, z: z + TOWER_DZ, k, sx: 0, sy: 0 });
  const SH = {
    cloud0: F(9, 8, 18.2, 33), cloud1: F(9.5, 8, 18.2, 36),
    chips: F(9, 8, 3.6, 34), chips2: F(9, 8, 3.6, 35.5), amber: F(9, 8.5, 3.4, 47),
    full: F(9.6, 6.4 + 4, 22, 10.3), amberC: F(8.4, 8.4, 2.6, 62),
    B: F(BP.x + 10.35 - 2.6, BP.y + 5.15 + 2.6, .65, 31), B2: F(BP.x + 10.35 - 2.6, BP.y + 5.15 + 2.6, .65, 33),
    C: F(CP.x + 6.6, CP.y + 5.0, 4.2, 35), C2: F(CP.x + 6.6, CP.y + 5.0, 4.2, 37),
    barC: F(12, 6, -1, 17), barL: F(12, 6, 37.5, 17), barA: F(12, 6, 56, 17),
    full2: F(9.6, 6.4 + 4, 22, 10.6), end: F(9.4, 6.6 + 4, 22.2, 10.1),
  };
  const lin = x => clamp(x);
  const MOVES = [
    [0, 1.8, 'cloud0', 'cloud1', lin], [1.8, 2.85, 'cloud1', 'chips', eio], [2.85, 5.6, 'chips', 'chips2', lin], [5.6, 7.5, 'chips2', 'amber', eio],
    [7.95, 8.8, 'amber', 'full', eio], [8.88, 9.55, 'full', 'amberC', eio], [11.0, 11.85, 'amberC', 'B', eio], [11.85, 16.6, 'B', 'B2', lin],
    [16.6, 17.2, 'B2', 'C', eio], [17.2, 19.6, 'C', 'C2', lin], [19.6, 20.7, 'C2', 'full', eio], [21.25, 22.15, 'full', 'barC', eio],
    [24.3, 25.05, 'barC', 'barL', eio], [25.85, 26.6, 'barL', 'barA', eio], [28.95, 29.9, 'barA', 'full2', eio], [31.9, 36.8, 'full2', 'end', eio],
  ];
  const PRE = {                                              // build-up framings
    title: F(8, 8.5, 71, 24), wide0: F(9, 8.5, 37, 11.2), app: F(9, 8.5, 62.2, 25), app2: F(9.5, 8.5, 62, 27), app3: F(10, 9, 61.6, 27.5),
    al: F(11, 10, 50.5, 17), al2: F(12.5, 11, 51, 20),
    lc: F(11, 10, 30.5, 17), lc2: F(11, 10, 29.5, 18),
  };
  const shots = [];
  const shot = (t, f, e = eio) => shots.push([t, f, e]);
  shot(A.falls - .2, PRE.title, lin); shot(A.falls + 1.1, PRE.wide0, eio); shot(A.top - .5, PRE.wide0, lin); shot(A.top + .6, PRE.app, eio);
  shot(A.app + .6, PRE.app2, lin);
  shot(A.chatbot + .5, PRE.app2, lin); shot(A.own + .3, PRE.app3, eio);
  shot(A.request - .15, PRE.app3, lin); shot(A.model + .55, PRE.al, eio);
  shot(A.tokens - .5, PRE.al, lin); shot(A.tokens + .3, PRE.al2, eio);
  shot(A.s6 + .1, PRE.al2, lin); shot(A.computing - .2, PRE.lc, eio);
  shot(A.contracts, PRE.lc2, lin);
  shot(T0 - .05, SH.cloud0, eio);
  for (const [a, b, fa, fb, e] of MOVES) { shot(fwd(a), SH[fa], lin); shot(fwd(b), SH[fb], e); }
  const W0 = [[A.falls - .2, A.falls + 1.1], [A.top - .5, A.top + .6], [A.request - .15, A.model + .55], [A.tokens - .5, A.tokens + .3], [A.computing - 1.1, A.computing - .2], [A.contracts + .4, T0 - .05]];
  W0.forEach(([a, b]) => ev(a, 'whoosh', { gain: .35, d: +(b - a).toFixed(2) }));
  MOVES.forEach(([a, b, , , e]) => { if (e !== lin) ev(fwd(a), 'whoosh', { gain: .4, d: +(fwd(b) - fwd(a)).toFixed(2) }); });

  // ---------------------------------------------------------------- sound
  ev(A.top - .05, 'thud', { gain: .8 }); SCREENS.forEach(([, , kind]) => ev(A[kind] - .05, 'servo', { gain: .5, up: 1 }));
  ev(A.app, 'pop', { gain: .5 }); ev(A.own - .3, 'pen', { d: .5 });
  ev(A.model - .05, 'thud', { gain: .8 }); ev(A.request, 'slide', { gain: .6 }); ev(A.lab, 'block', { gain: .6 });
  ev(A.pay, 'coin', { gain: .8 }); for (let k = 0; k < 8; k++) ev(A.text + k * .42 + .05, 'tick', { gain: .45 });
  ev(A.tokens, 'plink', { gain: .7 });
  ev(A.computing - .05, 'thud', { gain: .9 }); ev(A.computing, 'hum', { gain: .7, d: 6 }); ev(A.rents, 'coin', { gain: .8 });
  const E2 = (tau, type, o) => ev(fwd(tau), type, o);
  E2(T.buy, 'coin', { gain: 1 }); E2(T.chips1 - .3, 'thud', { gain: .8 }); E2(T.land, 'clink', { gain: 1 });
  for (let k = 0; k < 4; k++) E2(T.most + .05 + k * .11, 'block', { gain: .6 });
  for (let j = 0; j < 5; j++) E2(T.chips2 + j * .17 + .3, 'slide', { gain: .5 });
  E2(T.one + .1, 'tick', { gain: .6 }); E2(T.extra, 'cut', { gain: .9 }); E2(9.28, 'servo', { gain: .6 });
  for (let k = 0; k < 9; k++) E2(9.66 + k * .055, 'plink', { gain: .5 });
  E2(T.quarter - .55, 'thud', { gain: .6 });
  for (let k = 0; k < 4; k++) E2(tileArrive(k), 'tile', { gain: .8 });
  for (let k = 4; k < 16; k += 2) E2(tileArrive(k), 'tile', { gain: .6 });
  E2(12.2, 'rattle', { gain: .7 }); E2(T.margin + .06, 'tick', { gain: .6 });
  for (let k = 25; k < 100; k += 10) E2(tileKeep(k), 'plink', { gain: .45 });
  E2(T.p75, 'note', { gain: .9, m: 79 });
  for (let j = 0; j < 3; j++) E2(16.8 + j * .1, 'block', { gain: .5 });
  E2(16.95, 'pen', { d: .3 }); for (let j = 0; j < 7; j++) E2(17.18 + j * .085, 'block', { gain: .7 });
  E2(20.2, 'paper', { gain: .8 }); E2(20.6, 'stamp', { gain: .8 });
  for (let k = 0; k < 4; k++) E2(20.45 + k * .08, 'slide', { gain: .5 });
  E2(T.chipm, 'servo', { gain: .6, up: 1 }); E2(T.n75, 'note', { m: 72 });
  E2(T.labs, 'servo', { gain: .6, up: 1 }); E2(T.n50, 'note', { m: 67 });
  E2(T.apps + .3, 'servo', { gain: .4, up: 1 }); E2(T.thin, 'note', { m: 62 });
  E2(T.negative, 'thud', { gain: .8 });
  E2(29.3, 'pen', { d: .4 }); E2(T.held, 'tick', { gain: .7 });
  E2(T.further, 'pen', { d: .8 }); E2(32.55, 'paper', { gain: .7 }); E2(T.keep, 'note', { m: 60, gain: .9 });

  // ---------------------------------------------------------------- screen helpers (overlay)
  const keepOut = y => 1 - seg(y, 820, 880);                  // labels never run into the subtitle zone
  function pin(g, iso, x, y, z, o) {                          // style coords -> U.pinAt, with the unit drawn at half size
    const a = o.a ?? 1; if (a <= 0) return null;
    const [ax, ay] = iso.L(x, y, z), up = o.up ?? 120, ns = o.ns || 46, ty = ay - up + (o.num ? ns + 8 : 0);
    const fade = (o.fade ?? 1) * keepOut(ty) * (ax > 40 && ax < 1880 && ay > 60 && ay < 1000 ? 1 : 0);
    if (fade <= 0) return null;
    const box = U.pinAt(g, ax, ay, { ...o, fade });
    if (o.unit && box && seg(a, .45, 1) > 0) { g.save(); g.globalAlpha *= fade; const dir = o.dir ?? 1, tx = dir > 0 ? box[2] + 8 : box[0] - 8; U.wipeText(g, o.unit, tx, ay - up + ns + 2, seg(a, .55, 1), { size: Math.round(ns * .5), weight: 500, align: dir > 0 ? 'left' : 'right', id: 'unit:' + o.num + o.unit }); g.restore(); }
    return box;
  }
  function list(g, x, y, items, t, o = {}) {                  // a column of plain-text names, each wiping in on its word
    items.forEach(([str, tw], k) => U.wipeText(g, str, x, y + k * ((o.size || 26) + 10), seg(t, tw - .05, tw + .35), { size: o.size || 26, weight: 500, align: o.align || 'left', id: 'name:' + str + k }));
  }
  function chunkRow(g, x, y, parts, a) {                      // "roughly chunks of words": a row of token chips
    let xx = x;
    parts.forEach((p, k) => {
      const ak = seg(a, k * .12, k * .12 + .4); if (ak <= 0) return;
      const tw = U.measure(p, 26, 500) + 26, s2 = back(ak, 2.2);
      g.save(); g.translate(xx + tw / 2, y); g.scale(s2, s2);
      g.beginPath(); g.roundRect(-tw / 2, -21, tw, 42, 7); g.fillStyle = k % 2 ? '#E6E1F8' : '#D9D3F4'; g.fill(); g.strokeStyle = INK; g.lineWidth = 1.6; g.stroke();
      U.text(g, p, 0, 9, { size: 26, weight: 500, align: 'center', halo: false, id: ak >= 1 ? 'tok:' + p + k : undefined });
      g.restore(); xx += tw + 8;
    });
  }

  return {
    span,
    board: { w: 38, d: 37, plain: true, name: '', hue: 'hero', z: 30 },   // z 30: the chips floor sits at ground level with the other boards
    frame: PRE.title,
    motion: 'hold', drift: 0,
    shots,
    desat: t => { const tau = inv(t); return ss(seg(tau, T.one, T.one + .35)) * (1 - ss(seg(tau, 7.7, 8.1))); },
    world(iso, t) {
      const tau = inv(t); base = iso.L0;
      iso.push(0, 0, TOWER_DZ);
      groundShadow(iso, 0, 0, SZ, SZ, -2.8);
      // floors, bottom to top, one layer slot each (a floor never paints over the floor above it)
      iso.L0 = LY(10); floorIn(iso, t, fwd(T.chips1 - .3), 'chips', I => chipsFloor(I, tau));
      iso.L0 = LY(20); floorIn(iso, t, A.computing, 'cloud', I => cloudFloor(I, t));
      iso.L0 = LY(30); floorIn(iso, t, A.model, 'lab', I => labFloor(I));
      iso.L0 = LY(40); floorIn(iso, t, A.top, 'app', I => appFloor(I, t));
      // s000: the title plate (leaves upward by motion at "top"), dashed outlines of the floors not built yet, the falling coin
      iso.L0 = LY(48);
      const lift = 44 * eio(seg(t, A.top - .8, A.top + .35));
      if (lift < 43) {
        slab(iso, 0, 5, Z.app + 10 + lift, SZ, 6, AMBER, 'CHAPTER ' + String(K.meta.no ?? 4).padStart(2, '0'), { size: .8 });
        // title text: flat readable card in overlay (U.titleCard), leaving upward with the plate
      }
      iso.L0 = LY(50);
      FLOORS.forEach(([key], k) => {
        if (t >= LAND[key]) return; const z = Z[key] + .02, a = seg(t, .3 + k * .18, .9 + k * .18); if (a <= 0) return;
        iso.line3(polyAt([[0, 0, z], [SZ, 0, z], [SZ, SZ, z], [0, SZ, z], [0, 0, z]], eo(a)).pts, INK, 2, { dash: [6, 5], a: .75 });
      });
      const dl = seg(t, A.falls - .6, A.falls + .2) * (1 - seg(t, A.top - .6, A.top - .2));
      if (dl > 0) iso.line3(polyAt([[8, 8, Z.app + 7], [8, 8, 0]], eo(dl)).pts, INK, 2, { dash: [7, 6], a: .8 * (1 - seg(t, A.top - .6, A.top - .2)), off: -t * 30 });
      const cf = coinFall(t);
      if (cf) coinAt(iso, 8, 8, cf.z, cf.s * 2.2, 0);
      CUTS.forEach((tp, k) => {
        const key = FLOORS[3 - k][0]; if (t < tp || t >= LAND[key] - .1) return;
        const f = back(seg(t, tp, tp + .35), 2), u = eo(seg(t, tp, tp + .35));
        iso.box(8 + 4.2 * u - .6, 8 - 2.4 * u - .6, Z[key] + .02 + Math.sin(u * Math.PI) * 1.6, 1.2 * f, 1.2 * f, 1.2 * f, tri(MINT, .25, .25));
      });
      ledges(iso, tau);
      iso.L0 = LY(5);
      if (tau > T.quarter - 1.2) groundShadow(iso, BP.x, BP.y, BP.s, BP.s, -2.8);
      if (tau > T.revenue - 1) groundShadow(iso, CP.x, CP.y, CP.s, CP.s, -2.8);
      plateB(iso, tau); plateC(iso, tau);
      // build-up: "no model of their own" (dashed empty boxes on the app floor)
      iso.L0 = LY(45);
      const nm = seg(t, A.own - .3, A.own + .3) * (1 - seg(t, A.request - .3, A.request));
      if (nm > 0) SCREENS.forEach(([x, y], k) => {
        const x0 = x + 1.2, y0 = y + .5, s2 = 1.5, z0 = Z.app + .02, f = eo(seg(nm, k * .1, .7 + k * .1)); if (f <= 0) return;
        const pts = [[x0, y0 + s2, z0], [x0 + s2, y0 + s2, z0], [x0 + s2, y0, z0], [x0 + s2, y0, z0 + s2], [x0, y0, z0 + s2], [x0, y0 + s2, z0 + s2], [x0, y0 + s2, z0], [x0, y0, z0 + s2], [x0 + s2, y0 + s2, z0 + s2], [x0 + s2, y0, z0 + s2]];
        iso.line3(polyAt(pts.slice(0, 7), f).pts, INK, 1.8, { dash: [5, 4], a: .8 });
        if (f >= 1) iso.line3([[x0 + s2, y0 + s2, z0], [x0 + s2, y0 + s2, z0 + s2], [x0, y0 + s2, z0 + s2]], INK, 1.8, { dash: [5, 4], a: .8 });
      });
      // build-up routes and travellers (a line always leads)
      iso.L0 = LY(100);
      const rd = (pts, ta, tb, tOff) => { const a = seg(t, ta, tb) * (1 - seg(t, tOff, tOff + .4)); if (a > 0) iso.line3(polyAt(pts, eo(a)).pts, INK, 2, { dash: [7, 6], a: .85 * (1 - seg(t, tOff, tOff + .4)), off: -t * 30 }); };
      rd(RQ, A.request - .2, A.request + .35, A.s6 + .2);
      rd(PAYL, A.pay - .3, A.pay + .2, A.s6 + .2);
      rd(TOK, A.text - .4, A.text, A.s6 + 1.4);
      rd(PAYC, A.rents - .35, A.rents + .1, T0 + .5);
      const rqf = seg(t, A.request + .1, A.lab);
      if (rqf > 0 && rqf < 1) { const p = polyAt(RQ, eio(rqf)).p; iso.box(p[0] - .45, p[1] - .45, p[2], .9, .9, .9, tri(LAV, .25, .25)); }
      const travel = (pts, ta, tb, sc = .8) => { const f = seg(t, ta, tb); if (f > 0 && f < 1) { const p = polyAt(pts, eio(f)).p; coinAt(iso, p[0], p[1], p[2] + .02, sc * back(seg(t, ta, ta + .25), 2), 0); } };
      travel(PAYL, A.pay, A.pay + 1.3); travel(PAYL, A.pay + .55, A.pay + 1.85); travel(PAYC, A.rents + .1, A.rents + 1.4); travel(PAYC, A.contracts, A.contracts + 1.3);
      for (const p of tokenStream(t)) iso.box(p[0] - .4, p[1] - .4, p[2], .8, .8, .8, tri(LAV, .25, .25));
      // style film: the coin's route from the cloud floor down to the big chip (drawn a little ahead of the coin)
      const ra = 1 - seg(tau, 5.2, 5.8);
      if (tau > T.chips1 - .05 && ra > 0) iso.line3(polyAt(ROUTE, eo(seg(tau, T.chips1 - .05, T.chips1 + .55))).pts, INK, 2.2, { dash: [7, 6], a: ra, off: -tau * 30 });
      const cs = coinState(tau); if (cs) { const k0 = iso.keep; iso.keep = true; iso.L0 = LY(25); coinAt(iso, cs.p[0], cs.p[1], cs.p[2] + .02, cs.s, cs.sq); iso.keep = k0; }
      // the shape that holds: dashed outlines at the settled block tops while the blocks move
      const ho = seg(tau, 29.3, 29.7); iso.L0 = LY(100);
      if (ho > 0) {
        const fin = { chips: CHY[0] * PER, lab: CHY[1] * PER, app: .32 };
        for (const key of ['chips', 'lab', 'app']) {
          const z = Z[key] + fin[key] + .02, x0 = BAR.x - .15, y0 = BAR.y - .15, x1 = BAR.x + BAR.w + .15, y1 = BAR.y + BAR.d + .15;
          iso.line3(polyAt([[x0, y1, z], [x1, y1, z], [x1, y0, z], [x0, y0, z], [x0, y1, z]], eo(ho)).pts, INK, 2, { dash: [6, 4] });
        }
      }
      iso.pop(); iso.L0 = base;
    },
    overlay(g, iso, t) {
      U.titleCard(g, t, String(S[i].prompt || 'Follow the Dollar'), { t0: K.t0s(i), tl: TT, chip: 'CHAPTER ' + String(K.meta.no ?? 4).padStart(2, '0'), out: Math.max(seg(t, A.top - .8, A.top + .35), seg(t, TT[TT.length - 1] + 1.9, TT[TT.length - 1] + 2.6)) });   // leaves before the first stack pins
      const tau = inv(t), k = iso.cam.k;
      iso.push(0, 0, TOWER_DZ);
      // ---------- s000
      if (t < A.top + .2) {
        const fo = 1 - seg(t, A.top - .8, A.top - .4), lift0 = 0;
        const [ax, ay] = iso.L(SZ - 1.2, 6, Z.app + 10 + lift0);
        U.pinAt(g, ax, ay, { a: seg(t, .9, 1.5), fade: fo, up: 70, dir: 1, len: 40, lines: [(K.meta.section ? K.meta.section + '  ·  ' : '') + 'CHAPTER ' + String(K.meta.no ?? 4).padStart(2, '0')], ts: 23 });
        pin(g, iso, 0, SZ, Z.lab, { lines: ['A STACK', 'OF COMPANIES'], ts: 23, dir: -1, up: 60, len: 40, a: seg(t, A.stackW - .1, A.stackW + .5), fade: fo });
        pin(g, iso, 8 + 4.2, 8 - 2.4, Z.cloud + 1.3, { lines: ['EACH ONE', 'TAKES A CUT'], ts: 23, dir: 1, up: 70, len: 40, a: seg(t, A.cut - .3, A.cut + .3), fade: fo, dot: 'kept' });
      }
      // ---------- build-up (s001-s007)
      if (t < A.writing + 3) pin(g, iso, 2.6, 9.0, Z.app + 3.2, { lines: ['THE APP'], dir: -1, up: 100, len: 50, a: seg(t, A.app, A.app + .6), fade: 1 - seg(t, A.coding - .3, A.coding) });
      const NAMES = { coding: 'CODING ASSISTANT', writing: 'WRITING TOOL', chatbot: 'CHATBOT' };
      if (t < A.own + 1) SCREENS.forEach(([x, y, kind], j) => pin(g, iso, x + .25, y + .3, Z.app + 4.6, { lines: [NAMES[kind]], ts: 23, dir: -1, up: 70 + j * 46, len: 36, a: seg(t, A[kind] + .1, A[kind] + .7), fade: 1 - seg(t, A.own - .6, A.own - .3) }));
      if (t > A.own - .4 && t < A.request + .5) pin(g, iso, 13.6, 4.6, Z.app + 1.6, { lines: ['NO MODEL', 'OF THEIR OWN'], ts: 24, dir: 1, up: 110, len: 50, a: seg(t, A.own - .1, A.own + .5), fade: 1 - seg(t, A.request - .3, A.request) });
      if (t > A.model && t < A.s6 + .5) {
        const fo = 1 - seg(t, A.s6, A.s6 + .35);
        const box = pin(g, iso, 4.4, 11.6, Z.lab + 6.4, { lines: ['MODEL LABS'], dir: -1, up: 120, len: 50, a: seg(t, A.lab - .2, A.lab + .4), fade: fo });
        if (box) { g.save(); g.globalAlpha *= fo; list(g, box[2], box[3] + 40, [['OpenAI', A.openai], ['Anthropic', A.anthropic], ['Google', A.google]], t, { align: 'right' }); g.restore(); }
      }
      if (t > A.pay - .2 && t < A.s6 + .5) pin(g, iso, 17.4, 13.6, Z.lab + 6, { lines: ['PAYS PER TOKEN'], dir: 1, up: 40, len: 50, a: seg(t, A.pay, A.pay + .6), fade: 1 - seg(t, A.s6, A.s6 + .35), dot: 'kept' });
      if (t > A.tokens - .3 && t < A.s6 + .5) {
        const fo = 1 - seg(t, A.s6, A.s6 + .35), box = pin(g, iso, 17.4, 10.4, Z.lab + 14, { lines: ['TOKENS'], dir: 1, up: 70, len: 50, a: seg(t, A.tokens - .2, A.tokens + .4), fade: fo, dot: 'model' });
        if (box) { g.save(); g.globalAlpha *= fo; U.wipeText(g, 'roughly chunks of words', box[0], box[3] + 34, seg(t, A.chunks - .1, A.chunks + .5), { size: 24, weight: 400, id: 'tokn' }); chunkRow(g, box[0], box[3] + 82, ['chunk', 's', ' of', ' words'], seg(t, A.chunks, A.chunks + 1.1)); g.restore(); }
      }
      if (t > A.cloud - .3 && tau < 2.6) {
        const fo = 1 - seg(tau, 2.1, 2.45), box = pin(g, iso, 2.85, 10.0, Z.cloud + 3.5, { lines: ['CLOUD'], dir: -1, up: 100, len: 50, a: seg(t, A.cloud - .1, A.cloud + .5), fade: fo });
        if (box) { g.save(); g.globalAlpha *= fo; list(g, box[2], box[3] + 40, [['Amazon', A.amazon], ['Microsoft', A.microsoft], ['Google', A.google2]], t, { align: 'right' }); g.restore(); }
      }
      if (t > A.rents - .2 && t < T0 + .6) pin(g, iso, 17.4, 13.6, Z.cloud + 7, { lines: ['PAYS FOR COMPUTE'], dir: 1, up: 40, len: 50, a: seg(t, A.rents, A.rents + .6), fade: 1 - seg(t, T0 + .2, T0 + .5), dot: 'kept', note: t > A.contracts - .1 ? 'rent, or long contracts' : null });

      // ---------- style film (s008-s014), on its own clock tau
      const cutA = seg(tau, T.extra, T.extra + .3);
      if (cutA > 0 && tau < 9.7) { const H0 = HOUSE, zc = H0.z + .55; cutLine(g, [[H0.x, H0.y + H0.d, zc], [H0.x + H0.w, H0.y + H0.d, zc], [H0.x + H0.w, H0.y, zc]].map(p => iso.L(...p)), cutA, { lw: 2.5 }); }
      if (tau > T.one && tau < 8.4) {
        const fo = 1 - seg(tau, 8.1, 8.35);
        pin(g, iso, 6.8, 4.75, 3.4, { lines: ['ONE COMPANY'], num: 'NVIDIA', ns: 46, dir: 1, up: 170, len: 60, a: seg(tau, T.one + .02, T.one + .45), fade: fo });
        pin(g, iso, 1.3, 13.2, 1.2, { lines: ['OTHER CHIP MAKERS'], ts: 22, dir: -1, up: 70, len: 36, a: seg(tau, T.one + .15, T.one + .6), fade: fo });
      }
      if (tau > T.bottom && tau < 9.2) {
        const [rx, ry] = iso.L(8, 8, -.5), rr = SZ * C30 * k * 1.25, a = seg(tau, 8.15, 8.55) * (1 - seg(tau, 8.8, 9.1));
        ring(g, rx, ry, rr, a, tau, null, { ang: .35 });
        if (a > .6) { const ang = .35, px = rx + Math.cos(ang) * rr, py = ry + Math.sin(ang) * rr; g.save(); g.globalAlpha *= a; g.strokeStyle = INK; g.lineWidth = 2.5; g.beginPath(); g.moveTo(px, py); g.lineTo(px + 26, py - 26); g.lineTo(px + 44, py - 26); g.stroke(); U.text(g, 'BOTTOM OF THE STACK', px + 50, py - 17, { size: 24, weight: 600, track: 2, id: a >= .99 ? 'bottom' : undefined }); g.restore(); }
      }
      if (tau > T.profit && tau < 11.4) pin(g, iso, 9.7, 5.7, 1.9, { lines: ['PROFIT'], dir: 1, up: 190, len: 60, a: seg(tau, T.profit, T.profit + .35), fade: 1 - seg(tau, 11.2, 11.4), dot: 'kept' });
      // plate B: key card and the margin number
      if (tau > 11.0 && tau < 17.4) {
        const fa = 1 - seg(tau, 17.1, 17.35), fc = 1 - seg(tau, 16.6, 16.9), x = 70, y = 110;
        g.save(); g.globalAlpha *= fc;
        U.card(g, x, y, 470, 214, seg(tau, 11.65, 12.05));
        U.wipeText(g, 'MOST RECENT QUARTER', x + 28, y + 50, seg(tau, 11.75, 12.15), { size: 23, weight: 600, track: 3, halo: false, id: 'B:q' });
        U.keyRow(g, x + 28, y + 94, AMBER, '1 tile = 1¢ of revenue', seg(tau, 11.85, 12.35));
        U.keyRow(g, x + 28, y + 136, GRAPH, 'cost of making it', seg(tau, T.margin + .05, T.margin + .6));
        U.keyRow(g, x + 28, y + 178, MINT, 'kept: gross margin', seg(tau, 13.0, 13.55));
        g.restore();
        pin(g, iso, BP.x + BP.s - .4, BP.y + .4, 0, { lines: ['GROSS MARGIN' + (GM_PERIOD ? ' · ' + GM_PERIOD : '')], ts: 23, num: GM, ns: 66, dir: 1, up: 150, len: 70, a: seg(tau, T.p75 - .2, T.p75 + .25), fade: fa, dot: 'kept' });
      }
      if (tau > 16.9 && tau < 20.4) {
        const fa = 1 - seg(tau, 20.0, 20.3), ex = CP.x + 1.6, ey = CP.y + 4.6, rx = CP.x + 7.2, ry = CP.y + 4.6;
        pin(g, iso, ex + BLK / 2, ey + BLK, 3 * (BH + .04), { lines: ['A YEAR EARLIER'], ts: 22, dir: -1, up: 120, len: 50, a: seg(tau, 16.95, 17.4), fade: fa });
        if (tau > 17.15) { const [gx, gy] = iso.L(rx - .12, ry - .12, 6 * (BH + .04) - .04); g.save(); g.globalAlpha *= fa * seg(tau, 17.15, 17.4); U.text(g, '× 2', gx - 12, gy + 10, { size: 30, weight: 500, align: 'right', id: tau > 17.4 ? 'x2' : undefined }); g.restore(); }
        pin(g, iso, rx + BLK, ry + BLK / 2, 6 * (BH + .04) + .85, { lines: ['REVENUE NOW'], ts: 22, num: 'more than doubled', ns: 46, dir: 1, up: 110, len: 60, a: seg(tau, 17.3, 17.7), fade: fa });
      }
      // one source chip for both NVIDIA figures, travelling between the plates while either is visible
      if (tau > T.p75 - .1 && tau < 20.4) {
        const ga = iso.L(BP.x + BP.s - .4, BP.y + .4, 0), rv = iso.L(CP.x + 7.2 + BLK, CP.y + 4.6 + BLK / 2, 6 * (BH + .04) + .85), f = eio(seg(tau, 16.6, 17.2));
        const cx = lerp(ga[0] + 82, rv[0] + 72, f), cy = lerp(ga[1] - 150 + 66 + 30, rv[1] - 110 + 46 + 26, f);
        g.save(); g.globalAlpha *= 1 - seg(tau, 20.0, 20.3); U.srcChip(g, cx, Math.min(cy, 820), GM_SRC, seg(tau, T.p75 - .1, T.p75 + .3)); g.restore();
      }
      // analyst framing: header card (grows into the legend at the end)
      if (tau > 20.15) {
        const x = 70, y = 104, endA = seg(tau, 32.55, 33.1), hh = lerp(214, 510, eio(endA));
        U.card(g, x, y, 500, hh, seg(tau, 20.2, 20.65));
        U.wipeText(g, "ONE ANALYST'S FRAMING", x + 28, y + 50, seg(tau, 20.3, 20.75), { size: 23, weight: 600, track: 3, halo: false, id: 'an:t' });
        g.save(); g.globalAlpha *= ss(seg(tau, 20.45, 20.9)); U.text(g, 'Gross margin by layer of the stack', x + 28, y + 88, { size: 22, weight: 400, halo: false, id: tau > 20.9 ? 'an:s' : undefined }); g.restore();
        U.stamp(g, x + 28, y + 130, 'ILLUSTRATIVE', seg(tau, 20.6, 21.0));
        U.srcChip(g, x + 26, y + 158, AN_SRC, seg(tau, 20.75, 21.3), { maxW: 450 });
        if (endA > 0) {
          const rows = [[AMBER, 'chips'], [SKY, 'cloud'], [LAV, 'model labs'], [APPC, 'applications'], [MINT, 'kept: gross margin'], [CORAL, 'below zero', true]];
          g.save(); g.beginPath(); g.rect(x, y, 500, hh - 6); g.clip();
          rows.forEach(([c, s2, h], r) => U.keyRow(g, x + 28, y + 232 + r * 38, c, s2, seg(tau, 32.8 + r * .08, 33.3 + r * .08), { hatch: h }));
          U.wipeText(g, 'NOT TO SCALE', x + 28, y + 480, seg(tau, 33.4, 33.8), { size: 22, weight: 600, track: 4, halo: false, id: 'nts' });
          g.restore();
        }
      }
      if (tau > 20.5) {
        const h = barH(tau), tip = key => [BAR.x + BAR.w, BAR.y, Z[key] + h[key]], dim = 1 - .55 * seg(tau, 29.3, 29.6) * (1 - seg(tau, T.shape, T.shape + .3));
        const lA = t0 => seg(tau, t0, t0 + .7);
        pin(g, iso, ...tip('chips'), { lines: ['CHIP MAKERS'], num: N75, ns: 50, dir: 1, up: 60, len: 46, a: lA(T.n75 - .1), dot: 'kept', fade: dim });
        pin(g, iso, BAR.x + BAR.w, BAR.y + BAR.d / 2, Z.cloud, { lines: ['CLOUD'], ts: 22, note: 'not in this framing', dir: 1, up: 50, len: 46, a: lA(T.chipm + .4) });
        pin(g, iso, ...tip('lab'), { lines: ['MODEL LABS'], num: N50, ns: 50, dir: 1, up: 60, len: 46, a: lA(T.n50 - .1), dot: 'kept', fade: dim });
        pin(g, iso, ...tip('app'), { lines: ['APPLICATIONS'], num: APPS_NOTE, ns: 34, dir: 1, up: 60, len: 46, a: lA(T.thin - .05), dot: 'loss', fade: dim });
      }
      if (tau > T.held - .05) {
        const fin = { chips: CHY[0] * PER, lab: CHY[1] * PER, app: .32 };
        ['chips', 'lab', 'app'].forEach((key, j) => { const [sx, sy] = iso.L(BAR.x - .15, BAR.y + BAR.d + .15, Z[key] + fin[key]); const s2 = back(seg(tau, T.held - .05 + j * .07, T.held + .25 + j * .07), 2.4); if (s2 <= 0) return; g.beginPath(); g.arc(sx, sy, 6 * s2, 0, TAU); g.fillStyle = PAPER; g.fill(); g.strokeStyle = INK; g.lineWidth = 2; g.stroke(); g.beginPath(); g.arc(sx, sy, 2.6 * s2, 0, TAU); g.fillStyle = INK; g.fill(); });
      }
      const arA = seg(tau, T.further - .05, T.further + .8);
      if (arA > 0) {
        const a0 = iso.L(-1.2, 17.6, 1), a1 = iso.L(-1.2, 17.6, Z.app + 3.5), yE = lerp(a0[1], a1[1], eio(arA));
        g.save(); g.strokeStyle = INK; g.lineWidth = 2.5; g.lineCap = 'round'; g.beginPath(); g.moveTo(a0[0], a0[1]); g.lineTo(a0[0], yE); g.stroke();
        g.beginPath(); g.moveTo(a0[0] - 10, yE + 14); g.lineTo(a0[0], yE); g.lineTo(a0[0] + 10, yE + 14); g.stroke();
        g.beginPath(); g.arc(a0[0], a0[1], 6, 0, TAU); g.fillStyle = PAPER; g.fill(); g.stroke();
        const ta = seg(tau, T.further + .3, T.further + 1.0);
        if (ta > 0) {
          const my = (a0[1] + a1[1]) / 2; g.translate(a0[0] - 16, my); g.rotate(-Math.PI / 2);
          g.beginPath(); g.rect(-260, -40, 520 * ss(ta), 60); g.clip();
          haloText(g, 'FURTHER FROM THE CHIP', 0, 0, { font: `600 24px "M2M Sans"`, track: 4, align: 'center' });
        }
        g.restore();
        if (ta >= 1) U.reg('arrow', 'FURTHER FROM THE CHIP', a0[0] - 44, (a0[1] + a1[1]) / 2 - 150, a0[0] - 10, (a0[1] + a1[1]) / 2 + 150);
      }
      iso.pop();
    },
  };
}

// ======================================================================================== ch04_s022: the made-up $20 app
function priceAct(K, i, s) {
  const { P, U, HUE, INK, tri, mix, hex, seg, eo, back, ev } = K;
  const S = K.S, j23 = S.findIndex(x => x.id === 'ch04_s023'), j24 = S.findIndex(x => x.id === 'ch04_s024');
  if (j23 !== i + 1 || j24 !== i + 2) throw new Error('scene order');
  const s23 = S[j23], s24 = S[j24], ch = s24.chart || {};
  const price = parseFloat(String(s.stat.value).replace(/[^\d.]/g, ''));            // 20 (from "$20/mo")
  const ys = ch.y || [], xs = ch.x || [];
  if (ys.length !== 3 || ys[0] !== parseFloat(String(s23.stat.value).replace(/[^\d.]/g, ''))) throw new Error('data');
  const U1 = .16;                                                                  // cells per dollar (illustrative)
  const tPrice = K.wtry(i, 'twenty') ?? K.t0s(i) + 1.5, tUsers = K.wtry(i, 'three') ?? K.t0s(i) + 3.5;
  const tL = K.wtry(j23, 'dollar') ?? K.t0s(j23) + 2.5, tR = K.wtry(j24, 'eight') ?? K.t0s(j24) + 1.5, tP = K.wtry(j24, 'forty') ?? K.t0s(j24) + 6;
  const tPow = K.wtry(j24, 'power') ?? tR + 1.2;
  const TB = [tL, tR, tPow + .3], COL = [HUE.cost, HUE.cost, HUE.cost];
  const X0 = [3.2, 9.2, 15.2], Y0 = 5.2, BW = 3.2;
  ev(K.t0s(i) + .2, 'paper', { gain: .7 }); ev(K.t0s(i) + .5, 'stamp', { gain: .7 }); ev(tPrice, 'pen', { d: .6 });
  [0, 1, 2].forEach(k => ev(tUsers + k * .15, 'pop', { gain: .5 }));
  TB.forEach((tb, k) => ev(tb - .05, 'servo', { gain: .6, up: 1 })); ev(tP + .45, 'thud', { gain: .9 });
  const illus = 'ILLUSTRATIVE';
  return {
    span: 3,
    board: { w: 22, d: 14, hue: 'model', name: 'MADE-UP APP' },
    frame: { x: 11, y: 7, z: 4.2, k: K.kFit(22, 14, 1050), sx: -120, sy: 30 },
    motion: 'zoom_in', drift: .6,
    world(iso, t) {
      // the price: a dashed ceiling plane at $20 drawn line-first
      const zP = price * U1, pa = seg(t, tPrice - .1, tPrice + .6);
      if (pa > 0) {
        const pts = [[1.5, 1.5, zP], [20.5, 1.5, zP], [20.5, 12.5, zP], [1.5, 12.5, zP], [1.5, 1.5, zP]];
        iso.line3(P.polyAt(pts, eo(pa)).pts, INK, 2.2, { dash: [8, 6], layer: iso.L0 + 6 });
        if (pa >= 1) iso.flat([[1.5, 1.5], [20.5, 1.5], [20.5, 12.5], [1.5, 12.5]], zP, 'rgba(229,169,59,0.10)', { layer: iso.L0 + 5 });
      }
      // three users (faceless), then their monthly token bills rise as graphite blocks
      [0, 1, 2].forEach(k => {
        const st = P.landing(t, tUsers + k * .15, { H: 3, fall: .25 }); if (!st) return;
        P.figure(iso, X0[k] + BW / 2, Y0 + 6.2, st.dz, { body: k === 2 ? '#4E5560' : '#7E8796', t, face: 1, arm: k === 2 ? .9 : .3, hat: k === 1 ? 'cap' : null });
        const r = P.rising(t, TB[k] - .1, .5); if (!r) return;
        const h = ys[k] * U1 * r.sz;
        iso.box(X0[k], Y0, 0, BW, BW, Math.max(.05, h), tri(COL[k], .22, .26), { bias: .2 });
        if (k === 2 && t > tP + .3) {                        // above the price: the part that costs more than the user pays, hatched
          const over = (ys[k] - price) * U1, a2 = seg(t, tP + .3, tP + .7);
          if (a2 > 0) iso.add(X0[k] + BW + Y0 + BW + zP + over / 2, () => {
            const g = iso.g, Lp = p => iso.L(p[0], p[1], p[2]), X = X0[k] + BW, Y = Y0 + BW, z0 = zP, z1 = zP + over;
            g.save(); g.globalAlpha *= a2;
            K.hatch(g, [[X0[k], Y, z0], [X, Y, z0], [X, Y, z1], [X0[k], Y, z1]].map(Lp), { fill: 'rgba(0,0,0,0)', color: 'rgba(248,248,243,.85)', sp: 7, lw: 1.6, edge: .01 });
            K.hatch(g, [[X, X0[k] * 0 + Y0, z0], [X, Y, z0], [X, Y, z1], [X, Y0, z1]].map(Lp), { fill: 'rgba(0,0,0,0)', color: 'rgba(248,248,243,.7)', sp: 7, lw: 1.6, edge: .01 });
            g.restore();
          }, iso.L0 + 4);
        }
      });
    },
    overlay(g, iso, t) {
      const a = seg(t, K.t0s(i) + .1, K.t0s(i) + .8);
      U.header(g, 80, 112, { title: 'A made-up AI writing app', sub: 'Round numbers to show the mechanics', stamp: illus, source: s.source, maxW: 600 }, a);
      const zP = price * U1, [px, py] = iso.L(20.5, 1.5, zP);
      U.pinAt(g, px, py, { a: seg(t, tPrice + .2, tPrice + .9), up: 70, dir: 1, len: 40, lines: ['PRICE'], num: s.stat.value, ns: 50 });
      const NAMES = xs.map(x => String(x).toUpperCase());
      [0, 1, 2].forEach(k => {
        const r = seg(t, TB[k] + .2, TB[k] + .9); if (r <= 0) return;
        const [ax, ay] = iso.L(X0[k] + BW / 2, Y0, ys[k] * U1);
        U.pinAt(g, ax, ay, { a: k === 2 ? seg(t, tP, tP + .6) : r, up: [140, 210, 60][k], dir: k === 0 ? -1 : 1, len: 34, lines: [NAMES[k] + ' USER'], ts: 22, num: K.fmt(ys[k], ch.unit || '$'), ns: 46, note: 'token bill / month', noteSize: 22 });
      });
      const ann = (ch.annotations || []).find(x => x[0] === 2);
      if (ann && t > tP + .5) { const [ax, ay] = iso.L(X0[2] + BW, Y0 + BW, (price + (ys[2] - price) / 2) * U1); U.leader(g, ax, ay, ax + 150, ay + 40, seg(t, tP + .5, tP + .9)); U.wipeText(g, ann[1], ax + 160, ay + 50, seg(t, tP + .7, tP + 1.2), { size: 26, weight: 600, id: 'ann' }); }
      if (t > tPow) U.srcChip(g, 80, 840, s24.source, seg(t, tPow, tPow + .5));
    },
  };
}

import { dressUp } from './numbers.js';
export default {
  ch04_s000: towerAct,
  ch04_s022: (K, i, s) => dressUp(priceAct(K, i, s)),
};

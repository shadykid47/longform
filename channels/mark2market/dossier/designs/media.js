// Media scene kinds for the Halftone Dossier renderer: PHOTO (taped halftone print), CLIPPING (torn newsprint slip),
// POST (social post card). Data comes from media/photos.json and media/press.json; designs are keyed by scene id.
//
//   const media = await loadMedia('media/');          // fetches the JSONs, preloads + decodes every photo
//   const designs = { ...mediaDesigns(media), ...DESIGNS };   // hand-written designs win on the same id
//
// The *.sample.json files are for testing only. They are used only when the real file is missing AND sample mode is on
// (USE_SAMPLES below, or ?mediasamples=1 in the page URL). Shipped default: off, so missing real files = no media designs.
// A photo that fails to load gets no design at all (generic renderer). A factory that throws or returns nothing also
// falls back to the generic renderer for that scene (see safe()). draw() is a pure function of t; all bitmaps
// (halftoned print, newsprint slip) are baked once in the factory.

const USE_SAMPLES = false;

const norm = w => String(w).toLowerCase().replace(/’/g, "'").replace(/[^a-z0-9']/g, '');
const STOP = new Set('the a an and or of to in on at for with by from as is are was were be been it its this that these those his her their our your my not no but into over under after before than then about'.split(' '));
const seedOf = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) % 100000; };
const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const PI = Math.PI, DEG = PI / 180;

// ---------------------------------------------------------------- loading
async function getJSON(url) {
  try { const r = await fetch(url, { cache: 'no-store' }); if (!r.ok) return null; return await r.json(); } catch (e) { return null; }
}
async function loadOne(base, name, samples) {
  const real = await getJSON(base + name + '.json');
  if (real) return real;
  if (samples) { const s = await getJSON(base + name + '.sample.json'); if (s) { console.warn(`[media] ${name}.json missing: using ${name}.sample.json (TEST ONLY)`); return s; } }
  return null;
}
export async function loadMedia(base = 'media/') {
  if (!base.endsWith('/')) base += '/';
  let samples = USE_SAMPLES;
  try { if (new URLSearchParams(location.search).get('mediasamples') === '1') samples = true; } catch (e) { }
  const [photos, press] = await Promise.all([loadOne(base, 'photos', samples), loadOne(base, 'press', samples)]);
  const P = Array.isArray(photos) ? photos : [];
  await Promise.all(P.map(async p => {
    p.img = null;
    if (!p || !p.file) return;
    const url = /^(https?:|\/)/.test(p.file) ? p.file : base + 'photos/' + p.file;
    try {
      const img = new Image(); img.decoding = 'async'; img.src = url;
      await img.decode();
      if (img.naturalWidth > 0 && img.naturalHeight > 0) p.img = img;
    } catch (e) { console.warn('[media] photo failed to load, scene falls back to generic:', url); }
  }));
  return {
    photos: P,
    clippings: (press && Array.isArray(press.clippings)) ? press.clippings : [],
    posts: (press && Array.isArray(press.posts)) ? press.posts : [],
  };
}

// ---------------------------------------------------------------- shared helpers
// find a spoken word in scene i (absolute time), or null. Loose match: exact, or same 5-letter stem.
function spoken(K, i, word, after = -1) {
  const s = K.S[i], w = norm(word); if (!w) return null;
  for (const [x, t] of s.words_t) { const a = s.start + t; if (a <= after) continue; const n = norm(x); if (n === w || (w.length >= 5 && n.length >= 5 && n.slice(0, 5) === w.slice(0, 5))) return a; }
  return null;
}
const push = (K, t, a, b, z0, z1) => K.lerp(z0, z1, K.eio(K.seg(t, a, b)));
// translucent masking tape strip centred at (x,y), length L, angle a (radians)
function tape(K, g, x, y, L, a, seed, alpha = 1) {
  const r = rng(seed), h = 46;
  g.save(); g.translate(x, y); g.rotate(a); g.globalAlpha *= alpha;
  const pts = [];
  for (let k = 0; k <= 6; k++) pts.push([-L / 2 + (k % 2 ? 5 : 0) + r() * 3, -h / 2 + h * k / 6]);
  for (let k = 6; k >= 0; k--) pts.push([L / 2 - (k % 2 ? 5 : 0) - r() * 3, -h / 2 + h * k / 6]);
  g.beginPath(); pts.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath();
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = 'rgba(150,120,70,.16)'; g.translate(3, 4); g.fill(); g.restore();
  g.fillStyle = 'rgba(246,234,196,.78)'; g.fill();
  g.strokeStyle = 'rgba(160,135,90,.35)'; g.lineWidth = 1.5; g.stroke();
  g.fillStyle = 'rgba(255,255,255,.28)'; g.fillRect(-L / 2 + 8, -h / 2 + 6, L - 16, 6);
  g.restore();
}
function shadowRect(K, g, x, y, w, h, off = 12) { g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = K.C.cobalt; g.globalAlpha *= .85; g.fillRect(x + off, y + off, w, h); g.restore(); }
// multi-line label chip (yellow card, navy outline, cobalt offset shadow); local origin = top-left
function labelChip(K, g, lines, size, w, h, { fill = K.C.yellow, family = K.F.sans, color = K.C.navy } = {}) {
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = K.C.cobalt; g.beginPath(); g.roundRect(8, 8, w, h, 12); g.fill(); g.restore();
  g.fillStyle = fill; g.beginPath(); g.roundRect(0, 0, w, h, 12); g.fill(); g.strokeStyle = K.C.navy; g.lineWidth = 5; g.stroke();
  lines.forEach((L, k) => K.text(g, L, 24, 22 + size * .86 + k * size * 1.22, { size, family, fill: color }));
}
// "FACTORY → null" safety: film.js reads r.draw unguarded, so never hand it null. Fall back to the generic renderer.
const safe = fn => (K, i, s) => {
  let r = null;
  try { r = fn(K, i, s); } catch (e) { console.error('[media] design failed, generic fallback', s.id, e); r = null; }
  return r || (K.R[s.type] || K.R.stock)(i, s);
};

// ---------------------------------------------------------------- PHOTO: bake a duotone halftone print (navy + cobalt on card)
const _bake = new Map();
function bakePrint(K, p, winW, winH) {
  const key = p.id + '|' + winW + 'x' + winH; if (_bake.has(key)) return _bake.get(key);
  const { C } = K, img = p.img, S = 1.18, bw = Math.round(winW * S), bh = Math.round(winH * S);
  // cover-crop the source to the window aspect, centred on focus
  const fx = K.clamp((p.focus && +p.focus[0]) || .5), fy = K.clamp((p.focus && +p.focus[1]) || .5);
  const iw = img.naturalWidth, ih = img.naturalHeight, war = winW / winH;
  let sw = iw, sh = iw / war; if (sh > ih) { sh = ih; sw = ih * war; }
  const sx = K.clamp(fx * iw - sw / 2, 0, iw - sw), sy = K.clamp(fy * ih - sh / 2, 0, ih - sh);
  // luminance grid, auto-levelled
  const lc = document.createElement('canvas'); lc.width = bw; lc.height = bh; const lg = lc.getContext('2d', { willReadFrequently: true });
  lg.drawImage(img, sx, sy, sw, sh, 0, 0, bw, bh);
  const d = lg.getImageData(0, 0, bw, bh).data, n = bw * bh, L = new Float32Array(n), hist = new Uint32Array(256);
  for (let k = 0; k < n; k++) { const v = .299 * d[k * 4] + .587 * d[k * 4 + 1] + .114 * d[k * 4 + 2]; L[k] = v; hist[v | 0]++; }
  let lo = 0, hi = 255, acc = 0; for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc > n * .02) { lo = v; break; } }
  acc = 0; for (let v = 255; v >= 0; v--) { acc += hist[v]; if (acc > n * .02) { hi = v; break; } }
  const span = Math.max(24, hi - lo);
  for (let k = 0; k < n; k++) L[k] = K.clamp((L[k] - lo) / span);
  const dens = (x, y) => { const X = Math.max(0, Math.min(bw - 1, x | 0)), Y = Math.max(0, Math.min(bh - 1, y | 0)); return 1 - L[Y * bw + X]; };
  // out: card paper, faint cobalt continuous-tone underlay, then two screens
  const out = document.createElement('canvas'); out.width = bw; out.height = bh; const og = out.getContext('2d');
  og.fillStyle = C.card; og.fillRect(0, 0, bw, bh);
  const tone = og.createImageData(bw, bh), td = tone.data, cb = [0x2f, 0x56, 0xc8];
  for (let k = 0; k < n; k++) { const a = Math.pow(1 - L[k], 1.2) * .55; td[k * 4] = 255 - (255 - cb[0]) * a; td[k * 4 + 1] = 255 - (255 - cb[1]) * a; td[k * 4 + 2] = 255 - (255 - cb[2]) * a; td[k * 4 + 3] = 255; }
  const tc = document.createElement('canvas'); tc.width = bw; tc.height = bh; tc.getContext('2d').putImageData(tone, 0, 0);
  og.save(); og.globalCompositeOperation = 'multiply'; og.globalAlpha = .5; og.drawImage(tc, 0, 0); og.restore();
  const step = 9;
  K.halftone(og, { x0: 0, y0: 0, w: bw, h: bh, step, angle: 75, color: C.cobalt, maxK: .64, f: (x, y) => Math.pow(dens(x, y), .85) * 1.05 });
  K.halftone(og, { x0: 0, y0: 0, w: bw, h: bh, step, angle: 15, color: C.navy, maxK: .62, f: (x, y) => Math.pow(K.clamp((dens(x, y) - .42) / .58), 1.1) });
  // print wear: a few light specks
  const r = rng(seedOf(p.id)); og.fillStyle = 'rgba(251,244,226,.55)';
  og.beginPath(); for (let k = 0; k < 160; k++) { const x = r() * bw, y = r() * bh, s = .5 + r() * 1.4; og.moveTo(x + s, y); og.arc(x, y, s, 0, PI * 2); } og.fill();
  const res = { c: out, bw, bh, fx: (fx * iw - sx) / sw, fy: (fy * ih - sy) / sh };
  _bake.set(key, res); return res;
}

function photoDesign(p) {
  return (K, i, s) => {
    if (!p.img) return null;
    const { C, F, seg, eo, eio, back, clamp, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), dur = t1 - t0;
    const ar = clamp(p.img.naturalWidth / p.img.naturalHeight, .7, 1.8), land = ar >= 1.15;
    // print geometry (window = image area; border white, deeper at the bottom for the credit line)
    let winW, winH; if (land) { winH = Math.min(470, 1040 / ar); winW = winH * ar; } else { winH = 560; winW = winH * ar; }
    winW = Math.round(winW); winH = Math.round(winH);
    const credit = p.illustration ? 'ILLUSTRATION · AI-GENERATED (KLING) · NOT A PHOTO' : `PHOTO: ${String(p.credit || 'UNKNOWN').toUpperCase()} · ${String(p.license || '').toUpperCase()}`.replace(/ · $/, '');
    let cSize = 22; while (cSize > 17 && K.measure(credit, cSize, F.mono, 800) > winW - 10) cSize--;
    const cLines = K.measure(credit, cSize, F.mono, 800) <= winW - 10 ? [credit] : credit.includes(' · ') && credit.split(' · ').every(x => K.measure(x, cSize, F.mono, 800) <= winW - 10) ? credit.split(' · ').map((x, k) => k ? x : x + ' ·') : K.wrap(credit, cSize, F.mono, winW - 10, 800).slice(0, 2);
    const bS = 22, bT = 22, bB = 26 + cLines.length * cSize * 1.3 + 12;
    const pw = winW + 2 * bS, ph = winH + bT + bB;
    const pcx = land ? 1010 : 650, pcy = land ? 222 + ph / 2 : Math.max(222 + ph / 2, 545);   // top >= ~220 keeps the tape clear of the HUD / docket strip
    const rot = (seedOf(p.id) % 2 ? 2 : -2) * DEG;
    const bake = bakePrint(K, p, winW, winH);
    // caption chip: under the print (landscape) or a card to the right (portrait)
    const cap = String(p.caption || '');
    let capF, capW, capH, capX, capY;
    if (land) { capF = K.fit(cap, F.sans, Math.min(860, pw * .8) - 48, 2, 36, 24); capW = Math.max(...capF.lines.map(l => K.measure(l, capF.size, F.sans))) + 48; capH = 40 + capF.lines.length * capF.size * 1.22; capX = Math.max(110, pcx - pw / 2 - 30); capY = Math.min(pcy + ph / 2 + 6, 912 - capH); }
    else { const mw = 1800 - (pcx + pw / 2 + 80); capF = K.fit(cap, F.sans, mw - 48, 5, 44, 26); capW = Math.max(...capF.lines.map(l => K.measure(l, capF.size, F.sans))) + 48; capH = 40 + capF.lines.length * capF.size * 1.22; capX = pcx + pw / 2 + 80; capY = pcy - capH / 2 + 40; }
    // timing
    const tL = t0 + Math.min(.35, dur * .12), tCap = Math.min(t0 + .8, t1 - 2.4), tCred = Math.max(t0 + .25, Math.min(tL + .2, t1 - 2.2));
    K.ev(tL - .05, 'shutter', 1); K.flash(tL, .22, .2); K.ev(tL + .08, 'paper', .5); K.ev(Math.max(t0 + .2, tCap), 'pop', .8);
    const exN = K.nextExhibit(), tEx = t0 + .1;
    // pencil ring on a caption word that the narrator says (after the chip is up)
    let ring = null;
    {
      const words = []; capF.lines.forEach((Ln, li) => { let x = 24; Ln.split(' ').forEach(w => { const ww = K.measure(w, capF.size, F.sans); words.push({ w, li, x, ww }); x += ww + K.measure(' ', capF.size, F.sans); }); });
      for (const o of words) { const n = norm(o.w); if (n.length < 4 || STOP.has(n)) continue; const ts = spoken(K, i, n, Math.max(t0, tCap + .2)); if (ts != null && ts < t1 - .5) { ring = { ...o, t: ts }; break; } }
      if (ring) K.ev(ring.t, 'pencil', .8);
    }
    // camera: gentle push toward the focus point of the print
    const fsx = pcx - pw / 2 + bS + bake.fx * winW, fsy = pcy - ph / 2 + bT + bake.fy * winH;
    return {
      dark: false,
      cam: t => { const z = push(K, t, t0, t1, 1.0, 1.035); return { x: -(fsx - 960) * (z - 1), y: -(fsy - 540) * (z - 1), z, r: 0 }; },
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [pcx, pcy, 820, .5] });
        K.exhibitTag(g, exN, 110, 205, tEx);
        // ---- the print
        const p0 = seg(t, t0, tL), drop = (1 - eo(p0)), sc = lerp(1.18, 1, eo(p0));
        if (t >= t0) {
          g.save(); g.translate(pcx, pcy - drop * 60); g.rotate(rot + drop * 4 * DEG); g.scale(sc, sc); g.globalAlpha = clamp(p0 * 5);
          shadowRect(K, g, -pw / 2, -ph / 2, pw, ph, 14);
          g.fillStyle = '#fdfaf0'; g.fillRect(-pw / 2, -ph / 2, pw, ph);
          g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(-pw / 2, -ph / 2, pw, ph);
          // Ken Burns inside the window: zoom 1 -> 1.09, centre drifts toward focus
          const kp = eio(seg(t, t0, t1)), kz = lerp(1, 1.09, kp), vw = bake.bw / kz, vh = bake.bh / kz;
          const cx = lerp(.5, bake.fx, kp) * bake.bw, cy = lerp(.5, bake.fy, kp) * bake.bh;
          const sx = clamp(cx - vw / 2, 0, bake.bw - vw), sy = clamp(cy - vh / 2, 0, bake.bh - vh);
          const wx = -pw / 2 + bS, wy = -ph / 2 + bT;
          g.drawImage(bake.c, sx, sy, vw, vh, wx, wy, winW, winH);
          g.strokeStyle = 'rgba(20,33,61,.55)'; g.lineWidth = 2; g.strokeRect(wx, wy, winW, winH);
          // credit line in the bottom border (readable from the landing to the end of the scene)
          const ca = clamp((t - tCred) / .25);
          cLines.forEach((Ln, k) => K.text(g, Ln, wx + winW, wy + winH + 16 + cSize * 1.0 + k * cSize * 1.3, { size: cSize, family: F.mono, weight: 800, fill: C.navy, align: 'right', alpha: ca }));
          // tape at the two top corners
          const tp = seg(t, tL - .02, tL + .12);
          if (tp > 0) { tape(K, g, -pw / 2 + 18, -ph / 2 + 10, 170, -38 * DEG, seedOf(p.id) + 1, tp); tape(K, g, pw / 2 - 18, -ph / 2 + 10, 170, 38 * DEG, seedOf(p.id) + 2, tp); }
          g.restore();
        }
        // ---- caption chip (+ pencil ring on the spoken word)
        const cp = back(seg(t, tCap, tCap + .35), 1.7);
        if (cp > 0) {
          g.save(); g.translate(capX + capW / 2, capY + capH / 2); g.rotate(-2 * DEG); g.scale(cp, cp); g.translate(-capW / 2, -capH / 2);
          labelChip(K, g, capF.lines, capF.size, capW, capH, { fill: land ? C.yellow : C.card });
          if (ring) {
            const pr = seg(t, ring.t - .05, ring.t + .4);
            if (pr > 0) { const rx = ring.x + ring.ww / 2, ry = 22 + capF.size * .55 + ring.li * capF.size * 1.22; K.pencilStroke(g, K.ringPath(rx, ry, ring.ww / 2 + 16, 3, 1.1).map(([x, y]) => [x, ry + (y - ry) * (capF.size * .95) / (ring.ww / 2 + 16)]), { progress: pr, width: 5, color: C.red, seed: 7, passes: 1, grain: .25 }); }
          }
          g.restore();
        }
      }
    };
  };
}

// ---------------------------------------------------------------- CLIPPING: bake a torn newsprint slip
const _slip = new Map();
function clipLayout(K, c) {
  const { F } = K, w = 1040, pad = 46, inner = w - pad * 2;
  const outlet = String(c.outlet || '').toUpperCase();
  let mSize = 62; while (mSize > 30 && K.measure(outlet, mSize, F.slab) > inner) mSize -= 2;
  const head = K.fit(String(c.headline || ''), F.slab, inner, 3, 74, 40);
  const dek = c.dek ? K.fit(String(c.dek), F.mono, inner, 3, 28, 20, 600) : null;
  let y = 38 + mSize * .92;                 // masthead baseline
  const mY = y; y += 22;
  const r1 = y; y += 50;                    // rule band with the date
  const dateY = y - 16; y += 18;
  const hY = []; head.lines.forEach((_, k) => { y += head.size * (k ? 1.1 : 1); hY.push(y); });
  y += 18;
  const dY = []; if (dek) { dek.lines.forEach(() => { y += dek.size * 1.3; dY.push(y); }); y += 10; }
  const bodyY = y + 14, rows = Math.max(3, Math.min(6, Math.round((560 - bodyY) / 26)));
  const h = Math.round(bodyY + rows * 26 + 34);
  // headline word boxes (slip-local)
  const boxes = []; head.lines.forEach((Ln, li) => { let x = pad; Ln.split(' ').forEach(wd => { const ww = K.measure(wd, head.size, F.slab); boxes.push({ w: wd, n: norm(wd), li, x, ww, y: hY[li] }); x += ww + K.measure(' ', head.size, F.slab); }); });
  return { w, h, pad, inner, outlet, mSize, mY, r1, dateY, head, hY, dek, dY, bodyY, rows, boxes };
}
function tornPoly(w, h, seed) {
  const r = rng(seed), pts = [];
  const edge = (ax, ay, bx, by, amp, stepL) => {
    const L = Math.hypot(bx - ax, by - ay), n = Math.max(2, Math.round(L / stepL)), nx = -(by - ay) / L, ny = (bx - ax) / L;
    for (let k = 0; k < n; k++) { const u = k / n, o = (r() - .5) * amp + (r() < .08 ? (r() - .3) * amp * 2.2 : 0); pts.push([ax + (bx - ax) * u + nx * o, ay + (by - ay) * u + ny * o]); }
  };
  edge(0, 0, w, 0, 9, 7); edge(w, 0, w, h, 4, 14); edge(w, h, 0, h, 11, 7); edge(0, h, 0, 0, 4, 14);
  return pts;
}
function bakeSlip(K, c) {
  if (_slip.has(c.id)) return _slip.get(c.id);
  const { C, F } = K, Lc = clipLayout(K, c), P = 30, cw = Lc.w + P * 2, chh = Lc.h + P * 2, seed = seedOf(c.id), r = rng(seed + 3);
  const cv = document.createElement('canvas'); cv.width = cw; cv.height = chh; const g = cv.getContext('2d', { willReadFrequently: true });
  const poly = tornPoly(Lc.w, Lc.h, seed);
  g.translate(P, P);
  g.beginPath(); poly.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath();
  g.fillStyle = '#e3d7ba'; g.fill(); g.save(); g.clip();
  // newsprint: grain + fibres + edge yellowing
  const id = g.getImageData(P, P, Lc.w, Lc.h), dd = id.data;
  for (let k = 0; k < dd.length; k += 4) { if (!dd[k + 3]) continue; const nn = (r() - .5) * 26; dd[k] += nn; dd[k + 1] += nn; dd[k + 2] += nn - 4; }
  g.putImageData(id, P, P);
  for (let k = 0; k < 900; k++) { const x = r() * Lc.w, y = r() * Lc.h, a = r() * PI * 2, l = 3 + r() * 10; g.strokeStyle = r() < .5 ? 'rgba(110,88,56,.12)' : 'rgba(255,255,255,.22)'; g.lineWidth = .7; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  const gr = g.createRadialGradient(Lc.w / 2, Lc.h / 2, Lc.h * .3, Lc.w / 2, Lc.h / 2, Lc.w * .65); gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(150,115,60,.22)'); g.fillStyle = gr; g.fillRect(0, 0, Lc.w, Lc.h);
  // ink (navy, slightly starved like newsprint)
  g.globalAlpha = .94;
  K.text(g, Lc.outlet, Lc.w / 2, Lc.mY, { size: Lc.mSize, family: F.slab, fill: C.navy, align: 'center' });
  g.fillStyle = C.navy; g.fillRect(Lc.pad, Lc.r1, Lc.inner, 5); g.fillRect(Lc.pad, Lc.r1 + 9, Lc.inner, 1.6);
  g.fillRect(Lc.pad, Lc.r1 + 40, Lc.inner, 1.6);
  K.text(g, String(c.date || '').toUpperCase(), Lc.pad, Lc.dateY, { size: 22, family: F.mono, weight: 800, fill: C.navy, ls: 1 });
  K.text(g, 'NEWS', Lc.pad + Lc.inner, Lc.dateY, { size: 22, family: F.mono, weight: 800, fill: C.navy, align: 'right', ls: 3 });
  Lc.head.lines.forEach((Ln, k) => K.text(g, Ln, Lc.pad, Lc.hY[k], { size: Lc.head.size, family: F.slab, fill: C.navy }));
  if (Lc.dek) Lc.dek.lines.forEach((Ln, k) => K.text(g, Ln, Lc.pad, Lc.dY[k], { size: Lc.dek.size, family: F.mono, weight: 600, fill: C.navy }));
  // body copy as grey type lines (two columns, no readable text)
  const colW = (Lc.inner - 34) / 2; g.globalAlpha = .42; g.fillStyle = C.graphite;
  for (let col = 0; col < 2; col++) for (let k = 0; k < Lc.rows; k++) { const x = Lc.pad + col * (colW + 34); let xx = x; const lw = k === Lc.rows - 1 ? colW * (.35 + r() * .4) : colW; while (xx < x + lw - 8) { const ww = Math.min(x + lw - xx, 18 + r() * 60); g.fillRect(xx, Lc.bodyY + k * 26, ww, 10); xx += ww + 9; } }
  g.globalAlpha = .55; g.fillRect(Lc.pad + colW + 16, Lc.bodyY - 8, 1.5, Lc.rows * 26);
  g.restore();
  g.globalAlpha = 1; g.strokeStyle = 'rgba(80,64,40,.35)'; g.lineWidth = 1.2; g.beginPath(); poly.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.stroke();
  // silhouette for the cobalt print shadow
  const sh = document.createElement('canvas'); sh.width = cw; sh.height = chh; const sg = sh.getContext('2d');
  sg.drawImage(cv, 0, 0); sg.globalCompositeOperation = 'source-in'; sg.fillStyle = C.cobalt; sg.fillRect(0, 0, cw, chh);
  const res = { c: cv, sh, P, L: Lc }; _slip.set(c.id, res); return res;
}
function drawSlip(g, b, x, y, rot, sc, { alpha = 1, shadow = true } = {}) {
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(sc, sc); g.globalAlpha *= alpha;
  const ox = -b.L.w / 2 - b.P, oy = -b.L.h / 2 - b.P;
  if (shadow) { g.save(); g.globalCompositeOperation = 'multiply'; g.globalAlpha *= .8; g.drawImage(b.sh, ox + 13, oy + 13); g.restore(); }
  g.drawImage(b.c, ox, oy);
  g.restore();
}

function clippingDesign(c, all) {
  return (K, i, s) => {
    const { C, F, seg, eo, back, clamp, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), dur = t1 - t0;
    const b = bakeSlip(K, c), Lc = b.L;
    const cx = 1010, cy = 575, rot = (seedOf(c.id) % 2 ? -3 : 2.5) * DEG;
    const sc = Math.min(1, 640 / Lc.h, 1060 / Lc.w);
    // pile: the last 1-2 clippings earlier in this chapter
    const prev = [];
    for (let j = i - 1; j >= 0 && prev.length < 2; j--) { const pc = all.find(x => x.scene_id === K.S[j].id); if (pc) prev.push(pc); }
    const pile = prev.map((pc, k) => ({ b: bakeSlip(K, pc), x: cx + (k ? 300 : -250), y: cy + (k ? 40 : -30), rot: (k ? 7 : -8) * DEG, sc: sc * (k ? .7 : .78) }));
    // highlight: the `highlight` words in the headline, swept when spoken (else ~40% in)
    const hiToks = (Array.isArray(c.highlight) ? c.highlight.join(' ') : String(c.highlight || '')).split(/\s+/).map(norm).filter(Boolean);
    let hiBoxes = [];
    if (hiToks.length) {
      const bx = Lc.boxes;
      for (let k = 0; k + hiToks.length <= bx.length && !hiBoxes.length; k++) if (hiToks.every((h, m) => bx[k + m].n === h)) hiBoxes = bx.slice(k, k + hiToks.length);
      if (!hiBoxes.length) hiBoxes = bx.filter(o => hiToks.includes(o.n));
    }
    const segs = []; hiBoxes.forEach(o => { const l = segs[segs.length - 1]; if (l && l.li === o.li && o.x - l.x1 < Lc.head.size) l.x1 = o.x + o.ww; else segs.push({ li: o.li, x0: o.x, x1: o.x + o.ww, y: o.y }); });
    let tHi = null; for (const h of hiToks) { if (STOP.has(h)) continue; const ts = spoken(K, i, h, t0 + .5); if (ts != null && ts < t1 - .6) { tHi = ts - .1; break; } }
    if (tHi == null) tHi = t0 + dur * .4;
    let acc = tHi; segs.forEach(sg => { const d = clamp((sg.x1 - sg.x0) / 900, .25, .65); sg.a = acc; sg.b = acc + d; acc += d + .05; });
    if (segs.length) K.ev(tHi, 'pencil', .9);
    const tL = t0 + Math.min(.38, dur * .12), tChip = t0 + Math.min(.75, dur * .25);
    K.ev(tL - .05, 'paper', 1); K.ev(tChip, 'pop', .8);
    const exN = K.nextExhibit();
    const chip = `REPORTED BY ${String(c.outlet || '').toUpperCase()}`;
    let chSize = 30; while (chSize > 20 && K.measure(chip, chSize, F.mono, 800) > 820) chSize -= 2;
    // tape points in slip-local coords
    const tapes = [[-Lc.w / 2 + 40, -Lc.h / 2 + 6, -30], [Lc.w / 2 - 50, -Lc.h / 2 + 2, 24], [Lc.w / 2 - 20, Lc.h / 2 - 20, -40]];
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.035), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [cx, cy, 820, .45] });
        // faded slips already on the table
        pile.slice().reverse().forEach(o => drawSlip(g, o.b, o.x, o.y, o.rot, o.sc, { alpha: .5 }));
        K.exhibitTag(g, exN, 110, 205, t0 + .1);
        if (t < t0) return;
        const p0 = seg(t, t0, tL), drop = 1 - eo(p0), s2 = sc * lerp(1.14, 1, eo(p0));
        g.save(); g.globalAlpha = clamp(p0 * 5);
        drawSlip(g, b, cx, cy - drop * 70, rot - drop * 5 * DEG, s2);
        // highlighter (multiply, under-the-ink look) + tape, in slip-local space
        g.translate(cx, cy - drop * 70); g.rotate(rot - drop * 5 * DEG); g.scale(s2, s2); g.translate(-Lc.w / 2, -Lc.h / 2);
        for (const sg of segs) {
          const pr = seg(t, sg.a, sg.b); if (pr <= 0) continue;
          const hh = Lc.head.size * .78, x1 = sg.x0 - 8 + (sg.x1 - sg.x0 + 16) * pr, yc = sg.y - Lc.head.size * .34;
          g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.yellow; g.globalAlpha = .88;
          g.beginPath(); g.moveTo(sg.x0 - 8, yc - hh / 2 + 3); g.lineTo(x1, yc - hh / 2); g.lineTo(x1 + 4, yc + hh / 2 - 2); g.lineTo(sg.x0 - 10, yc + hh / 2 + 2); g.closePath(); g.fill();
          g.globalAlpha = .25; g.fillRect(sg.x0 - 8, yc - hh / 2 + 4, x1 - sg.x0 + 8, hh * .18); g.restore();
        }
        const tp = seg(t, tL - .02, tL + .12);
        if (tp > 0) tapes.forEach(([x, y, a], k) => tape(K, g, x + Lc.w / 2, y + Lc.h / 2, 150, a * DEG, seedOf(c.id) + k, tp));
        g.restore();
        // attribution chip (always paired with the masthead)
        K.chipTag(g, chip, 110, 880, { p: seg(t, tChip, tChip + .35), size: chSize, fill: C.yellow, rot: -2 });
      }
    };
  };
}

// ---------------------------------------------------------------- POST: a post card in the Dossier palette (no avatars, no platform UI copy)
function postDesign(po) {
  return (K, i, s) => {
    const { C, F, seg, eo, back, clamp, lerp } = K;
    const t0 = K.t0s(i), t1 = K.t1s(i), dur = t1 - t0;
    const platform = String(po.platform || 'SOCIAL').toUpperCase(), name = String(po.name || ''), handle = String(po.handle || ''), date = String(po.date || '').toUpperCase();
    const w = 1120, pad = 56, inner = w - pad * 2;
    const body = K.fit(String(po.text || ''), F.sans, inner, 7, 50, 28);
    const lh = body.size * 1.32, headH = 150, footH = 70;
    const h = Math.round(headH + 30 + body.lines.length * lh + 20 + footH);
    const cx = 990, cy = clamp(560, 205 + h / 2, 905 - h / 2), rot = -1.5 * DEG;
    const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map(x => x[0]).join('').toUpperCase() || '?';
    let nSize = 42; while (nSize > 26 && K.measure(name, nSize, F.sans) > inner - 330) nSize -= 2;
    // line timing: first word of each line when spoken, else an even schedule
    const n = body.lines.length, span = Math.max(.6, Math.min(dur - 1.8, n * .9)), tA = t0 + .75;
    const sched = body.lines.map((_, k) => tA + span * k / n), times = sched.slice();
    let after = t0 + .3; const hit = body.lines.map(() => false);
    body.lines.forEach((Ln, k) => { const fw = Ln.split(' ').map(norm).find(x => x && !STOP.has(x)) || norm(Ln.split(' ')[0]); const ts = spoken(K, i, fw, after); if (ts != null && ts < t1 - .3) { times[k] = ts - .05; hit[k] = true; after = ts; } });
    for (let k = 1; k < n; k++) if (times[k] < times[k - 1] + .15) times[k] = times[k - 1] + .15;
    const tL = t0 + Math.min(.35, dur * .12), tChip = t0 + Math.min(.6, dur * .2);
    K.ev(tL - .05, 'paper', .9); K.ev(tChip, 'pop', .8); times.forEach(tt => K.ev(tt, 'type', .45));
    const exN = K.nextExhibit();
    return {
      dark: false,
      cam: t => ({ x: 0, y: 0, z: push(K, t, t0, t1, 1.0, 1.03), r: 0 }),
      draw(g, t) {
        K.bgPaper(g, { edge: .5, halo: [cx, cy, 800, .45] });
        K.exhibitTag(g, exN, 110, 205, t0 + .1);
        if (t < t0) return;
        const p0 = seg(t, t0, tL), drop = 1 - eo(p0);
        g.save(); g.translate(cx, cy - drop * 60); g.rotate(rot - drop * 4 * DEG); g.scale(lerp(1.12, 1, eo(p0)), lerp(1.12, 1, eo(p0))); g.globalAlpha = clamp(p0 * 5);
        g.translate(-w / 2, -h / 2);
        shadowRect(K, g, 0, 0, w, h, 14);
        g.fillStyle = C.card; g.fillRect(0, 0, w, h); g.strokeStyle = C.navy; g.lineWidth = 6; g.strokeRect(0, 0, w, h);
        // faint halftone wash in the header band
        g.save(); g.beginPath(); g.rect(3, 3, w - 6, headH - 3); g.clip(); K.halftone(g, { x0: 0, y0: 0, w, h: headH, step: 16, angle: 45, color: C.cobalt, f: (x, y) => .32 * (1 - y / headH), maxK: .55 }); g.restore();
        // monogram (no avatar)
        const mx = pad + 46, my = 78;
        g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.cobalt; g.beginPath(); g.arc(mx + 5, my + 5, 46, 0, PI * 2); g.fill(); g.restore();
        K.DOT(g, mx, my, 46, C.navy, C.navy, 4);
        K.text(g, initials, mx, my + 15, { size: initials.length > 1 ? 38 : 46, family: F.sans, fill: C.cream, align: 'center' });
        K.text(g, name, pad + 118, 72, { size: nSize, family: F.sans, fill: C.navy });
        K.text(g, handle, pad + 120, 110, { size: 26, family: F.mono, weight: 800, fill: C.cobalt });
        // platform label + date, top right
        const pl = platform, plW = K.measure(pl, 24, F.mono, 800) + 34;
        g.fillStyle = C.navy; g.beginPath(); g.roundRect(w - pad - plW, 36, plW, 42, 8); g.fill();
        K.text(g, pl, w - pad - plW / 2, 65, { size: 24, family: F.mono, weight: 800, fill: C.cream, align: 'center', ls: 1 });
        K.text(g, date, w - pad, 114, { size: 24, family: F.mono, weight: 800, fill: C.navy, align: 'right', ls: 1 });
        g.fillStyle = C.navy; g.fillRect(pad, headH, inner, 4);
        // body, revealed line by line with the speech
        body.lines.forEach((Ln, k) => {
          const pr = seg(t, times[k], times[k] + .32); if (pr <= 0) return;
          const by = headH + 30 + body.size + k * lh, lw = K.measure(Ln, body.size, F.sans);
          g.save(); g.beginPath(); g.rect(pad - 6, by - body.size * 1.05, (lw + 16) * eo(pr), lh + 4); g.clip();
          K.text(g, Ln, pad, by + (1 - eo(pr)) * 6, { size: body.size, family: F.sans, fill: C.navy });
          g.restore();
        });
        // footer
        g.fillStyle = 'rgba(20,33,61,.35)'; g.fillRect(pad, h - footH, inner, 2);
        K.text(g, `${platform} · ${date}`.replace(/ · $/, ''), pad, h - footH + 44, { size: 22, family: F.mono, weight: 800, fill: C.cobalt, ls: 1 });
        // red pin
        K.DOT(g, w / 2, 6, 14, C.red, C.navy, 4); g.fillStyle = 'rgba(255,255,255,.75)'; g.beginPath(); g.arc(w / 2 - 4, 1, 4, 0, PI * 2); g.fill();
        g.restore();
        // POST ON {PLATFORM} chip, overlapping the card's lower right corner
        K.chipTag(g, `POST ON ${platform}`, cx + w / 2 - 20, cy + h / 2 - 6, { p: seg(t, tChip, tChip + .35), size: 28, fill: C.yellow, align: 'right', rot: -3 });
      }
    };
  };
}

// ---------------------------------------------------------------- designs keyed by scene id
export function mediaDesigns(media) {
  const out = {};
  if (!media) return out;
  const clips = media.clippings || [];
  for (const po of media.posts || []) if (po && po.scene_id) out[po.scene_id] = safe(postDesign(po));
  for (const c of clips) if (c && c.scene_id && c.headline && c.outlet) out[c.scene_id] = safe(clippingDesign(c, clips));
  for (const p of media.photos || []) if (p && p.img) for (const id of p.scene_ids || []) out[id] = safe(photoDesign(p));   // no image = no design
  return out;
}

// Fallen Crowns scene engine: a whole film from a resolved scenes document (style/scenes/<id>.json, written by build.py).
// One continuous parchment map runs under everything; map scene types add to it, overlay types (plate, chapter, quote,
// timeline, title) sit on a parchment wash above it. All times are seconds (build.py resolves narration-word cues).
//
// Scene types and their fields (t = seconds; `until` = when it starts to fade; omitted = stays):
//   camera     at, to:[lon,lat,zoom]                       camera key; eased between keys, small drift so it never stops dead
//   terrain    at, ranges:[[[lon,lat]..]..], forests:[[lon0,lat0,lon1,lat1,n]..], deserts:[{poly,n}..]
//   territory  at, poly, origin:[lon,lat], grow(2.4), until, hatch(true), edge(true), tone: ox|ink|gold|teal|green, exact(false: true draws the polygon as given, no hand-drawn wobble)
//   campaign   at, arrive, route, until, riders(true), arm("horse"|"foot": musket infantry), women(0..1 share drawn as Agojie, with arm foot), retreat(false: dashed ink line)
//   frontier   at, line, until, draw(1.7)                  dotted oxblood line splitting an empire
//   battle     at, lon, lat, caption, until
//   city       at, lon, lat, name, until, side(1), size(28)
//   ring       at, lon, lat, until, r(30)                   inked circle round a place
//   label      at, text, lon, lat, until, kind: power|region|river|note|title  (or screen:[x,y] instead of lon/lat)
//   year       at, text                                    the year cartouche (ANNO DOMINI; BEFORE CHRIST when the text ends in BC)
//   plate      at, until, name, src, full(true), x, y, w, from, push, fps, loop, bob, glide:[x0,x1], captions:[{text,at,x,y,kind}]
//   chapter    at, until, number, title, subtitle          chapter card
//   quote      at, until, text, by                         a sourced quotation on parchment (never invent one)
//   timeline   at, until, from, to, events:[{year,text,at}] a dated rule that fills in as events are named
//   title      at, until, title, subtitle                  film title card (the end of the cold open)
//   units      at, until, head, items:[{big,name,note,at}]  a row of figures that ink in one by one (e.g. 10 / 100 / 1,000 / 10,000)
//   endcard    at, title, subtitle                         closing card (crown, title, channel name); stays to the end
import * as fc from './fc.js';
const { C, F, W, H, clamp, seg, eo, lerp, VERT } = fc;
const FAST = VERT;   // vertical Shorts: no slow ink-in; the first frame already has its picture

export function platesOf(doc, t0 = -1e9, t1 = 1e9) {   // only the plates on screen somewhere in [t0, t1)
  const out = {};
  for (const s of doc.scenes) if (s.type === 'plate' && s.src && s.at <= t1 + 2 && (s.until ?? doc.dur) + 2 >= t0) out[s.name] = s.src;
  return out;
}

const KIND = {
  power: { size: 30, ls: 8 }, region: { size: 28, ls: 9, fill: C.inkA(.75) },
  river: { family: F.fell, italic: true, size: 30 }, note: { family: F.fell, italic: true, size: 26 },
  title: { size: 26, ls: 5, weight: 700 }, ox: { size: 25, ls: 4, fill: C.ox, weight: 700 },
};
const CAP = {
  name: { size: 64, weight: 700, ls: 10 }, sub: { size: 46, weight: 700, ls: 7, fill: C.ox },
  head: { size: 44, weight: 700, ls: 8 }, note: { size: 30, family: F.fell, italic: true },
};
const OVERLAY = new Set(['chapter', 'quote', 'timeline', 'title', 'units', 'endcard']);

export function makeFilm(doc) {
  const S = doc.scenes, dur = doc.dur, caps = doc.caps || [];
  const by = type => S.filter(s => s.type === type);
  const fadeOut = (s, t, d = 1) => s.until == null ? 1 : 1 - seg(t, s.until, s.until + d);
  const life = (s, t, d = FAST ? .35 : .7) => eo(seg(t, s.at, s.at + d)) * fadeOut(s, t, .6);

  // camera: keys sorted, held before the first and after the last; drift is local to each move (a 45-min film must not creep)
  const keys = by('camera').map(s => [s.at, ...s.to]).sort((a, b) => a[0] - b[0]);
  if (!keys.length) keys.push([0, 60, 45, 1]);
  if (keys[0][0] > 0) keys.unshift([0, ...keys[0].slice(1)]);
  keys.push([dur + 1, ...keys[keys.length - 1].slice(1)]);
  const MOVE = doc.cameraMove ?? 4.5;
  function camera(t) {
    // key i holds until key i+1 starts; each move takes MOVE s (or the whole gap, if shorter), then the camera holds
    let i = 0; while (i < keys.length - 2 && t >= keys[i + 1][0]) i++;
    const prev = keys[Math.max(0, i - 1)], a = keys[i], mv = Math.min(MOVE, Math.max(.1, a[0] - prev[0]));
    let from = prev, to = a, u = fc.ease(seg(t, a[0], a[0] + mv));
    if (i === 0) { from = a; u = 1; }
    const b = to; const aa = from;
    const carried = i === 0 ? 0 : .0025 * clamp(a[0] - prev[0], 0, 24) * (1 - u);   // the last hold's creep, eased out so a move never pops
    const drift = 1 + .006 * Math.sin(t * .21) + carried + .0025 * clamp(t - a[0], 0, 24);
    fc.setCam(lerp(aa[1], b[1], u), lerp(aa[2], b[2], u), Math.exp(lerp(Math.log(aa[3]), Math.log(b[3]), u)) * drift);
  }
  const years = by('year').map(s => [s.at, s.text]).sort((a, b) => a[0] - b[0]);
  const plates = by('plate').filter(s => fc.hasPlate(s.name)),   // a plate not made yet is left out (draft renders)
    overlays = S.filter(s => OVERLAY.has(s.type)), title = by('title')[0];
  const endc = by('endcard')[0];
  const tEnd = endc ? endc.at : title && title.until == null ? title.at : dur + 99;   // HUD and captions stop here

  const upOf = (s, t) => eo(seg(t, s.at, s.at + (FAST ? .4 : 1.1))) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .9));
  const coverUp = t => Math.max(0, ...plates.filter(s => s.full !== false).map(s => upOf(s, t)), ...overlays.map(s => upOf(s, t)));

  // ---------------- the map ----------------
  function map(g, t) {
    camera(t);
    fc.drawBase(g);
    for (const s of by('terrain')) {
      const a = eo(seg(t, s.at, s.at + (FAST ? 1 : 2.6)));
      (s.forests || []).forEach(([a0, b0, a1, b1, n]) => fc.trees(g, [a0, b0, a1, b1], n || 300, a * .9));
      (s.deserts || []).forEach(d => fc.stipple(g, d.poly, d.n || 2000, a));
      if (s.ranges) fc.mountains(g, s.ranges, a);
    }
    for (const s of by('territory')) fc.territory(g, s.poly, eo(seg(t, s.at, s.at + (s.grow ?? 2.4))), s.origin || s.poly[0], { alpha: fadeOut(s, t, 1.2), hatch: s.hatch !== false, edge: s.edge !== false, tone: s.tone || 'ox', exact: !!s.exact });
    for (const s of by('campaign')) {
      const p = eo(seg(t, s.at, s.arrive ?? s.at + (FAST ? 1.8 : 3))), al = fadeOut(s, t);
      if (s.retreat) { fc.dashed(g, s.route, p, { head: true, color: C.inkA(.85 * al) }); continue; }
      const head = fc.arrow(g, s.route, p, { alpha: al });
      if (head && s.riders !== false) fc.riders(g, s.route, p, t, { arm: s.arm, women: s.women, alpha: al * (1 - seg(t, (s.arrive ?? s.at + 3) + .4, (s.arrive ?? s.at + 3) + 2.2)) });
    }
    for (const s of by('frontier')) fc.dashed(g, s.line, eo(seg(t, s.at, s.at + (s.draw ?? 1.7))) * fadeOut(s, t) , { color: C.ox, width: 3.2, dash: [3, 7], smooth: false });
    for (const s of by('ring')) fc.ring(g, s.lon, s.lat, seg(t, s.at, s.at + 1.2) * fadeOut(s, t), s.r || 30);
    for (const s of by('battle')) fc.swords(g, s.lon, s.lat, seg(t, s.at, s.at + 1.3) * fadeOut(s, t, .6), s.caption);
    for (const s of by('city')) fc.city(g, s.lon, s.lat, s.name, life(s, t), { side: s.side ?? 1, size: s.size ?? 28 });
    for (const s of by('label')) {
      const a = life(s, t), o = { ...(KIND[s.kind] || KIND.region), ...(s.style || {}) };
      if (s.screen) fc.label(g, s.text, s.screen[0], s.screen[1], { align: 'center', ...o, alpha: a });
      else fc.placeLabel(g, s.text, s.lon, s.lat, a, o);
    }
    // the opening: bare parchment that the map inks through
    const v = FAST ? 0 : 1 - eo(seg(t, .1, 2.2)); if (v > 0) { g.fillStyle = C.paperA(v.toFixed(3)); g.fillRect(0, 0, W, H); }
  }

  // ---------------- overlays ----------------
  function platesDraw(g, t) {
    for (const s of plates) {
      const up = upOf(s, t); if (up <= 0) continue;
      const x = s.glide ? lerp(s.glide[0], s.glide[1], seg(t, s.at, (s.until ?? dur) + .9)) : (s.x ?? W / 2);
      const y = (s.y ?? H / 2) - (s.bob ? Math.abs(Math.sin(t * 7.5)) * 14 : 0);
      fc.plate(g, s.name, t, { x, y, w: s.w ?? (VERT ? W * 1.45 : W), p: eo(seg(t, s.at, s.at + (FAST ? .7 : 1.6))), alpha: s.until == null ? 1 : 1 - seg(t, s.until, s.until + .9),
        t0: s.at, life: (s.until ?? dur) - s.at + 1, push: s.push ?? .05, from: s.from || [.6, .45], fps: s.fps ?? 24, loop: !!s.loop });
      for (const c of s.captions || []) {
        const a = eo(seg(t, c.at ?? s.at + .6, (c.at ?? s.at + .6) + .7)) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .6));
        if (c.kind === 'rule') { g.save(); g.globalAlpha = a; g.fillStyle = C.ox; g.fillRect(c.x - 170, c.y, 340 * eo(seg(t, c.at, c.at + .8)), 2.5); g.restore(); continue; }
        fc.label(g, c.text, c.x ?? 470, c.y ?? 470, { align: 'center', ...(CAP[c.kind] || CAP.note), alpha: a });
      }
    }
  }
  function wrap(g, text, font, maxW) {
    g.save(); g.font = font; const lines = []; let cur = '';
    for (const w of text.split(/\s+/)) { const tryL = cur ? cur + ' ' + w : w; if (g.measureText(tryL).width > maxW && cur) { lines.push(cur); cur = w; } else cur = tryL; }
    if (cur) lines.push(cur); g.restore(); return lines;
  }
  function chapterDraw(g, s, t) {
    const a = eo(seg(t, s.at + .4, s.at + 1.6)) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .7));
    if (a <= 0) return;
    fc.label(g, s.number || '', W / 2, 400, { size: 40, family: F.fell, italic: true, align: 'center', alpha: a, fill: C.ox });
    fc.label(g, (s.title || '').toUpperCase(), W / 2, 520, { size: 88, weight: 700, align: 'center', ls: 10 * a + 4, alpha: a });
    g.save(); g.globalAlpha = a; g.strokeStyle = C.ox; g.lineWidth = 2.5; const rw = 380 * eo(seg(t, s.at + .9, s.at + 2)); g.beginPath(); g.moveTo(W / 2 - rw, 568); g.lineTo(W / 2 + rw, 568); g.stroke();
    g.fillStyle = C.gold; for (const x of [W / 2 - rw, W / 2 + rw]) { g.beginPath(); g.moveTo(x, 561); g.lineTo(x + 7, 568); g.lineTo(x, 575); g.lineTo(x - 7, 568); g.closePath(); g.fill(); } g.restore();
    if (s.subtitle) fc.label(g, s.subtitle, W / 2, 630, { size: 36, family: F.fell, italic: true, align: 'center', alpha: eo(seg(t, s.at + 1.2, s.at + 2.2)) * a });
  }
  function quoteDraw(g, s, t) {
    const a = eo(seg(t, s.at + .3, s.at + 1.3)) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .7));
    if (a <= 0) return;
    const font = 'italic 400 54px "IM Fell English"', lines = wrap(g, s.text, font, VERT ? W - 160 : 1300), lh = 74, y0 = H / 2 - (lines.length - 1) * lh / 2 - 30;
    g.save(); g.font = font; const mw = Math.max(...lines.map(l => g.measureText(l).width)); g.restore();
    fc.label(g, '“', W / 2 - mw / 2 - 120, y0 + 40, { size: 180, family: F.fell, alpha: a * .35, fill: C.ox });
    lines.forEach((l, i) => fc.label(g, l, W / 2, y0 + i * lh, { size: 54, family: F.fell, italic: true, align: 'center', alpha: a * clamp((t - s.at - .3 - i * .25) / .6) }));
    if (s.by) fc.label(g, '— ' + s.by.toUpperCase(), W / 2, y0 + lines.length * lh + 30, { size: 24, ls: 5, weight: 700, align: 'center', fill: C.ox, alpha: eo(seg(t, s.at + 1.2 + lines.length * .25, s.at + 2 + lines.length * .25)) * a });
  }
  function timelineDraw(g, s, t) {
    const a = eo(seg(t, s.at + .2, s.at + 1)) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .7));
    if (a <= 0) return;
    const x0 = 240, x1 = W - 240, y = 560, X = yr => lerp(x0, x1, (yr - s.from) / (s.to - s.from));
    const drawn = eo(seg(t, s.at + .3, s.at + 1.6));
    g.save(); g.globalAlpha = a; g.strokeStyle = C.ink; g.lineWidth = 3; g.beginPath(); g.moveTo(x0, y); g.lineTo(lerp(x0, x1, drawn), y); g.stroke();
    for (let yr = Math.ceil(s.from / 10) * 10; yr <= s.to; yr += 10) { const x = X(yr); if (x > lerp(x0, x1, drawn)) break; g.lineWidth = 1.2; g.beginPath(); g.moveTo(x, y - 8); g.lineTo(x, y + 8); g.stroke(); }
    g.restore();
    fc.label(g, String(s.from), x0 - 24, y + 11, { size: 32, family: F.fell, align: 'right', alpha: a });
    fc.label(g, String(s.to), x1 + 24, y + 11, { size: 32, family: F.fell, align: 'left', alpha: a * drawn });
    (s.events || []).forEach((e, i) => {
      const ea = eo(seg(t, e.at, e.at + .6)) * a, x = X(e.year), up = i % 2 === 0;
      if (ea <= 0) return;
      g.save(); g.globalAlpha = ea; g.strokeStyle = C.ox; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x, up ? y - 90 : y + 90); g.stroke();
      g.fillStyle = C.ox; g.beginPath(); g.arc(x, y, 9 * eo(seg(t, e.at, e.at + .4)), 0, fc.TAU); g.fill(); g.restore();
      fc.label(g, String(e.year), x, up ? y - 140 : y + 150, { size: 40, family: F.fell, align: 'center', alpha: ea });
      fc.label(g, e.text, x, up ? y - 104 : y + 186, { size: 22, ls: 3, weight: 700, align: 'center', alpha: ea });
    });
  }
  function unitsDraw(g, s, t) {
    const a = eo(seg(t, s.at + .2, s.at + 1)) * (s.until == null ? 1 : 1 - seg(t, s.until, s.until + .7));
    if (a <= 0) return;
    if (s.head) fc.label(g, s.head.toUpperCase(), W / 2, 300, { size: 34, weight: 700, ls: 8, align: 'center', alpha: a });
    const n = s.items.length, gap = Math.min(420, 1600 / n);
    s.items.forEach((it, i) => {
      const x = W / 2 + (i - (n - 1) / 2) * gap, ia = eo(seg(t, it.at ?? s.at + .6 + i * .8, (it.at ?? s.at + .6 + i * .8) + .7)) * a;
      if (ia <= 0) return;
      fc.label(g, it.big, x, 560, { size: 104, family: F.fell, align: 'center', alpha: ia, fill: C.ox });
      fc.label(g, (it.name || '').toUpperCase(), x, 640, { size: 30, weight: 700, ls: 6, align: 'center', alpha: ia });
      if (it.note) fc.label(g, it.note, x, 690, { size: 26, family: F.fell, italic: true, align: 'center', alpha: ia });
      if (i) { g.save(); g.globalAlpha = ia * .6; g.fillStyle = C.gold; const dx = x - gap / 2; g.beginPath(); g.moveTo(dx, 520); g.lineTo(dx + 8, 530); g.lineTo(dx, 540); g.lineTo(dx - 8, 530); g.closePath(); g.fill(); g.restore(); }
    });
  }
  function titleDraw(g, t) {
    for (const e of by('endcard')) { const ea = eo(seg(t, e.at + .4, e.at + 1.8)); if (ea > 0) {
      fc.crown(g, W / 2, 360, 1.1, ea, 1);
      fc.label(g, (e.title || '').toUpperCase(), W / 2, 560, { size: 84, align: 'center', weight: 700, ls: 12, alpha: ea });
      if (e.subtitle) fc.label(g, e.subtitle, W / 2, 630, { size: 34, family: F.fell, italic: true, align: 'center', alpha: eo(seg(t, e.at + 1.2, e.at + 2.4)) });
      fc.label(g, 'FALLEN CROWNS', W / 2, 860, { size: 26, align: 'center', ls: 12, fill: C.ox, weight: 700, alpha: eo(seg(t, e.at + 1.8, e.at + 3)) }); } }
    if (!title) return; const s = title, p = seg(t, s.at, s.at + 1.6); if (p <= 0) return;
    const f = s.until == null ? 1 : 1 - seg(t, s.until, s.until + .8); if (f <= 0) return;
    const a = eo(seg(t, s.at + .5, s.at + 1.8)) * f;
    fc.crown(g, W / 2, 330, 1.25 * (.94 + .06 * a), a, seg(t, s.at + 1.6, s.at + 2.6));
    fc.label(g, (s.title || '').toUpperCase(), W / 2, 540, { size: 104, align: 'center', weight: 700, ls: 14 * a + 4, alpha: a });
    g.save(); g.globalAlpha = a; g.strokeStyle = C.ox; g.lineWidth = 2.5; const rw = 520 * eo(seg(t, s.at + 1, s.at + 2.2)); g.beginPath(); g.moveTo(W / 2 - rw, 590); g.lineTo(W / 2 + rw, 590); g.stroke(); g.restore();
    if (s.subtitle) fc.label(g, s.subtitle, W / 2, 650, { size: 36, family: F.fell, italic: true, align: 'center', alpha: eo(seg(t, s.at + 1.3, s.at + 2.3)) * f });
    fc.label(g, 'FALLEN CROWNS', W / 2, 860, { size: 26, align: 'center', ls: 12, fill: C.ox, weight: 700, alpha: eo(seg(t, s.at + 1.8, s.at + 2.8)) * f });
  }
  function overlaysDraw(g, t) {
    fc.wash(g, coverUp(t));
    platesDraw(g, t);
    for (const s of overlays) {
      if (s.type === 'chapter') chapterDraw(g, s, t);
      else if (s.type === 'quote') quoteDraw(g, s, t);
      else if (s.type === 'timeline') timelineDraw(g, s, t);
      else if (s.type === 'units') unitsDraw(g, s, t);
    }
    titleDraw(g, t);
  }

  // ---------------- HUD + captions ----------------
  function hud(g, t) {
    const a = (FAST ? eo(seg(t, .2, .8)) : eo(seg(t, 1.2, 2.6))) * (1 - seg(t, tEnd, tEnd + .8)) * (1 - coverUp(t));
    if (years.length) fc.cartouche(g, years, t, a);
    fc.compass(g, t, a * .9);
    if (VERT) fc.label(g, doc.footnote || 'Boundaries and routes approximate', W / 2, H * .79, { size: 22, family: F.fell, italic: true, align: 'center', alpha: a * .6, fixed: true });   // above the bottom fifth
    else fc.label(g, doc.footnote || 'Boundaries and routes approximate · coastlines: Natural Earth', W - 70, H - 30, { size: 17, family: F.fell, italic: true, align: 'right', alpha: a * .7 });
  }
  // vertical: 2-4 words, Cinzel capitals, low in the frame (band bottom at doc.captionBottom, default y 1490: above the
  // footnote and clear of the Shorts/Reels buttons and title), on a parchment band; two lines when one is too wide
  function captionsV(g, t, c) {
    const [a, b, s0] = c, s = s0.toUpperCase(), al = Math.min(seg(t, a - .05, a + .08), 1 - seg(t, b - .1, b)), pop = .92 + .08 * eo(seg(t, a, a + .18));
    let size = 96; const font = z => `700 ${z}px "Cinzel"`, ls = 5, MAXW = W - 120;
    const wd = (txt, z) => { g.save(); g.font = font(z); g.letterSpacing = ls + 'px'; const w = g.measureText(txt).width; g.restore(); return w; };
    let lines = [s];
    if (wd(s, size) > MAXW) { const ws = s.split(' '); let best = [s], bd = 1e9; for (let k = 1; k < ws.length; k++) { const L = [ws.slice(0, k).join(' '), ws.slice(k).join(' ')], d = Math.abs(wd(L[0], size) - wd(L[1], size)); if (d < bd) { bd = d; best = L; } } lines = best; }
    while (size > 54 && Math.max(...lines.map(l => wd(l, size))) > MAXW) size -= 4;
    const lh = size * 1.18, bh = lines.length * lh + 50, cy = (doc.captionBottom ?? 1490) - bh / 2, bw = Math.max(...lines.map(l => wd(l, size))) + 90;
    g.save(); g.globalAlpha = al; g.translate(W / 2, cy); g.scale(pop, pop);
    g.fillStyle = 'rgba(236,222,188,.93)'; g.beginPath(); g.roundRect(-bw / 2, -bh / 2, bw, bh, 10); g.fill();
    g.strokeStyle = C.ink; g.lineWidth = 3; g.stroke(); g.strokeStyle = C.inkA(.5); g.lineWidth = 1; g.beginPath(); g.roundRect(-bw / 2 + 8, -bh / 2 + 8, bw - 16, bh - 16, 6); g.stroke();
    lines.forEach((l, i) => fc.label(g, l, 0, -bh / 2 + 25 + lh * (i + .8), { size, weight: 700, ls, align: 'center', fixed: true, fill: C.ink }));
    g.restore();
  }
  function captions(g, t) {
    const c = caps.find(([a, b]) => t >= a - .05 && t < b); if (!c || t > tEnd + .4) return;
    if (VERT) return captionsV(g, t, c);
    const [a, b, s] = c, al = Math.min(seg(t, a - .05, a + .12), 1 - seg(t, b - .12, b));
    g.save(); g.font = 'italic 400 42px "IM Fell English"'; const w = g.measureText(s).width; g.restore();
    const y = 1000, x0 = W / 2 - w / 2 - 34, bw = w + 68, band = g.createLinearGradient(x0, 0, x0 + bw, 0);
    band.addColorStop(0, 'rgba(234,219,184,0)'); band.addColorStop(.12, 'rgba(234,219,184,.9)'); band.addColorStop(.88, 'rgba(234,219,184,.9)'); band.addColorStop(1, 'rgba(234,219,184,0)');
    g.save(); g.globalAlpha = al; g.fillStyle = band; g.fillRect(x0, y - 44, bw, 62); g.restore();
    fc.label(g, s, W / 2, y, { size: 42, family: F.fell, italic: true, align: 'center', alpha: al, fill: C.ink });
  }
  return { draw: (g, t) => { map(g, t); overlaysDraw(g, t); }, hud, captions, title: () => {}, EV: [] };
}

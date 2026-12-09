// Photo cards for the Isometric Dossier renderer: licensed real photos (Wikimedia Commons) and labelled AI illustrations,
// ported from dossier/designs/media.js (loadMedia, bakePrint, photoDesign) into the hybrid's language. dossier/ is untouched.
//
// Data is PER VIDEO (scene ids repeat across videos): channels/mark2market/videos/<id>/media/photos.json + media/ai/,
// media/photos/. iso/prep.py stages the current video's copy into iso/media/live/ (deleting the previous one), so a video
// without media gets an empty folder and renders with no images. Entry format: tools/iso_images.py (docstring).
//
//   const media = await loadMedia('media/live/');      // fetches photos.json, preloads + decodes every image
//   const designs = { ...mediaDesigns(media), ...DESIGNS };   // hand designs win on the same id
//
// The print: the image is auto-levelled and printed as a NAVY duotone on card (continuous navy tone + a navy 60 % tint
// screen at 75 deg + a navy screen at 15 deg; no cobalt), baked once per size. Two stagings, alternating per chapter
// (entry "stage": "dive" | "stand" forces one):
//   dive  - a flat paper exhibit: the sheet lies on its board, the camera pushes down, the sheet lifts to fill the frame
//           (film.js flat-act machinery); on it the taped print drops in with overshoot, Ken Burns inside the window.
//   stand - an iso act: the taped print stands on a plinth on the scene's board as a camera-facing card, drops in with a
//           squash/overshoot, the camera arrives and drifts; Ken Burns inside the window.
// Both print the credit under the image (photos: "PHOTO: AUTHOR / WIKIMEDIA COMMONS · LICENCE"; AI: "ILLUSTRATION ·
// AI-GENERATED (ANTIGRAVITY) · NOT A PHOTO" plus an ILLUSTRATION chip) and a label chip (entry "caption", or
// "labels": {scene_id: "..."}). A missing image, or a factory that throws, falls back to the generic renderer.
import { C, F, measure as pm, text as ptext, halftone } from './paper/engine.js';
import * as U from './ui.js';

const DEG = Math.PI / 180, NAVY_T = '#5f6680';
const seedOf = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) % 100000; };
const rng = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, f) => a + (b - a) * f;
const seg = (t, a, b) => clamp((t - a) / (b - a));
const eo = x => 1 - Math.pow(1 - x, 3), eio = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const back = (x, s = 1.7) => { x = clamp(x); const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };

// ---------------------------------------------------------------- loading
export async function loadMedia(base = 'media/live/') {
  if (!base.endsWith('/')) base += '/';
  let P = [];
  try { const r = await fetch(base + 'photos.json', { cache: 'no-store' }); if (r.ok) P = await r.json(); } catch (e) { P = []; }
  if (!Array.isArray(P)) P = [];
  await Promise.all(P.map(async p => {
    p.img = null; if (!p || !p.file) return;
    try { const img = new Image(); img.decoding = 'async'; img.src = base + p.file; await img.decode(); if (img.naturalWidth > 0) p.img = img; }
    catch (e) { console.warn('[media] image failed to load, scene falls back to generic:', p.file); }
  }));
  return { photos: P };
}

// ---------------------------------------------------------------- the print (navy duotone halftone on card), baked once
const _bake = new Map();
function bakePrint(p, winW, winH) {
  const key = p.id + '|' + winW + 'x' + winH; if (_bake.has(key)) return _bake.get(key);
  const img = p.img, S = 1.16, bw = Math.round(winW * S), bh = Math.round(winH * S);
  const fx = clamp((p.focus && +p.focus[0]) || .5), fy = clamp((p.focus && +p.focus[1]) || .5);
  // optional entry crop [x0, y0, x1, y1] (fractions of the image) before the cover-crop to the window
  const cr = cropOf(p), ox = cr[0] * img.naturalWidth, oy = cr[1] * img.naturalHeight;
  const iw = (cr[2] - cr[0]) * img.naturalWidth, ih = (cr[3] - cr[1]) * img.naturalHeight, war = winW / winH;
  let sw = iw, sh = iw / war; if (sh > ih) { sh = ih; sw = ih * war; }
  const sx = clamp(fx * iw - sw / 2, 0, iw - sw), sy = clamp(fy * ih - sh / 2, 0, ih - sh);
  const lc = document.createElement('canvas'); lc.width = bw; lc.height = bh; const lg = lc.getContext('2d', { willReadFrequently: true });
  lg.drawImage(img, ox + sx, oy + sy, sw, sh, 0, 0, bw, bh);
  const d = lg.getImageData(0, 0, bw, bh).data, n = bw * bh, L = new Float32Array(n), hist = new Uint32Array(256);
  for (let k = 0; k < n; k++) { const v = .299 * d[k * 4] + .587 * d[k * 4 + 1] + .114 * d[k * 4 + 2]; L[k] = v; hist[v | 0]++; }
  let lo = 0, hi = 255, acc = 0; for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc > n * .02) { lo = v; break; } }
  acc = 0; for (let v = 255; v >= 0; v--) { acc += hist[v]; if (acc > n * .02) { hi = v; break; } }
  const span = Math.max(24, hi - lo);
  for (let k = 0; k < n; k++) L[k] = clamp((L[k] - lo) / span);
  const dens = (x, y) => { const X = Math.max(0, Math.min(bw - 1, x | 0)), Y = Math.max(0, Math.min(bh - 1, y | 0)); return 1 - L[Y * bw + X]; };
  const out = document.createElement('canvas'); out.width = bw; out.height = bh; const og = out.getContext('2d');
  og.fillStyle = C.card; og.fillRect(0, 0, bw, bh);
  // continuous navy tone underlay (keeps detail the screens drop)
  const tone = og.createImageData(bw, bh), td = tone.data, nv = [0x14, 0x21, 0x3d];
  for (let k = 0; k < n; k++) { const a = Math.pow(1 - L[k], 1.05) * .55; td[k * 4] = 255 - (255 - nv[0]) * a; td[k * 4 + 1] = 255 - (255 - nv[1]) * a; td[k * 4 + 2] = 255 - (255 - nv[2]) * a; td[k * 4 + 3] = 255; }
  const tc = document.createElement('canvas'); tc.width = bw; tc.height = bh; tc.getContext('2d').putImageData(tone, 0, 0);
  og.save(); og.globalCompositeOperation = 'multiply'; og.globalAlpha = .7; og.drawImage(tc, 0, 0); og.restore();
  const step = 7;
  halftone(og, { x0: 0, y0: 0, w: bw, h: bh, step, angle: 75, color: NAVY_T, maxK: .62, f: (x, y) => Math.pow(dens(x, y), .8) });
  halftone(og, { x0: 0, y0: 0, w: bw, h: bh, step, angle: 15, color: C.navy, maxK: .62, f: (x, y) => Math.pow(clamp((dens(x, y) - .38) / .62), 1.05) });
  const r = rng(seedOf(p.id)); og.fillStyle = 'rgba(251,244,226,.5)';
  og.beginPath(); for (let k = 0; k < 140; k++) { const x = r() * bw, y = r() * bh, s = .5 + r() * 1.3; og.moveTo(x + s, y); og.arc(x, y, s, 0, Math.PI * 2); } og.fill();
  const res = { c: out, bw, bh, fx: (fx * iw - sx) / sw, fy: (fy * ih - sy) / sh };
  _bake.set(key, res); return res;
}

// ---------------------------------------------------------------- card pieces (drawn in card pixels, origin = card centre)
function tape(g, x, y, L, a, seed, alpha = 1) {
  const r = rng(seed), h = 44;
  g.save(); g.translate(x, y); g.rotate(a); g.globalAlpha *= alpha;
  const pts = [];
  for (let k = 0; k <= 6; k++) pts.push([-L / 2 + (k % 2 ? 5 : 0) + r() * 3, -h / 2 + h * k / 6]);
  for (let k = 6; k >= 0; k--) pts.push([L / 2 - (k % 2 ? 5 : 0) - r() * 3, -h / 2 + h * k / 6]);
  g.beginPath(); pts.forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath();
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = 'rgba(150,120,70,.16)'; g.translate(3, 4); g.fill(); g.restore();
  g.fillStyle = 'rgba(246,234,196,.8)'; g.fill(); g.strokeStyle = 'rgba(160,135,90,.35)'; g.lineWidth = 1.5; g.stroke();
  g.fillStyle = 'rgba(255,255,255,.28)'; g.fillRect(-L / 2 + 8, -h / 2 + 6, L - 16, 6);
  g.restore();
}
function chip(g, str, x, y, { size = 26, fill = C.yellow, color = C.navy, rot = -2, p = 1, align = 'left' } = {}) {
  if (p <= 0) return 0;
  const w = pm(str, size, F.mono, 800) + str.length + 40, h = size * 1.7, x0 = align === 'center' ? x - w / 2 : align === 'right' ? x - w : x;
  g.save(); g.translate(x0 + w / 2, y); g.rotate(rot * DEG); const s = back(p, 1.8); g.scale(s, s);
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.navy; g.globalAlpha *= .85; g.beginPath(); g.roundRect(-w / 2 + 7, -h / 2 + 7, w, h, 11); g.fill(); g.restore();
  g.fillStyle = fill; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 11); g.fill(); g.strokeStyle = C.navy; g.lineWidth = 4.5; g.stroke();
  ptext(g, str, 0, size * .36, { size, family: F.mono, weight: 800, fill: color, align: 'center', ls: 1 });
  g.restore();
  return w;
}

// geometry + bake for one entry: window size in card px, credit lines, card size
function layout(p, maxW, maxH) {
  const cr = cropOf(p), ar = clamp(p.img.naturalWidth * (cr[2] - cr[0]) / (p.img.naturalHeight * (cr[3] - cr[1])), .75, 1.9);
  let winW = maxW, winH = winW / ar; if (winH > maxH) { winH = maxH; winW = winH * ar; }
  winW = Math.round(winW); winH = Math.round(winH);
  const tool = /kling/i.test(String(p.tool || p.credit || '')) ? 'KLING' : 'ANTIGRAVITY';
  const credit = p.illustration ? `ILLUSTRATION · AI-GENERATED (${tool}) · NOT A PHOTO`
    : `PHOTO: ${String(p.credit || p.author || 'UNKNOWN').toUpperCase()} · ${String(p.license || '').toUpperCase()}`.replace(/ · $/, '');
  let cS = 24; const fitW = winW - 8;
  while (cS > 22 && pm(credit, cS, F.mono, 800) > fitW) cS--;
  let cLines = [credit];
  if (pm(credit, cS, F.mono, 800) > fitW) {
    const parts = credit.split(' · ');
    cLines = []; let cur = '';
    for (const q of parts) { const tr = cur ? cur + ' · ' + q : q; if (cur && pm(tr, cS, F.mono, 800) > fitW) { cLines.push(cur + ' ·'); cur = q; } else cur = tr; }
    if (cur) cLines.push(cur);
  }
  const bS = 22, bT = 22, bB = 22 + cLines.length * cS * 1.3 + 12;
  return { winW, winH, cS, cLines, bS, bT, bB, pw: winW + 2 * bS, ph: winH + bT + bB, bake: bakePrint(p, winW, winH) };
}

// the taped print, centred at the origin; kp = Ken Burns progress 0..1, tp = tape 0..1, ca = credit alpha
function drawCard(g, p, Lo, kp, tp, ca, shadowOff = 14) {
  const { winW, winH, cS, cLines, bS, bT, pw, ph, bake } = Lo;
  g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = C.navy; g.globalAlpha *= .8; g.fillRect(-pw / 2 + shadowOff, -ph / 2 + shadowOff, pw, ph); g.restore();
  g.fillStyle = '#fdfaf0'; g.fillRect(-pw / 2, -ph / 2, pw, ph);
  g.strokeStyle = C.navy; g.lineWidth = 4; g.strokeRect(-pw / 2, -ph / 2, pw, ph);
  // Ken Burns: zoom 1 -> 1.1 with the centre drifting toward the focus point
  const e = eio(clamp(kp)), kz = lerp(1, 1.1, e), vw = bake.bw / kz, vh = bake.bh / kz;
  const cx = lerp(.5, bake.fx, e) * bake.bw, cy = lerp(.5, bake.fy, e) * bake.bh;
  const sx = clamp(cx - vw / 2, 0, bake.bw - vw), sy = clamp(cy - vh / 2, 0, bake.bh - vh);
  const wx = -pw / 2 + bS, wy = -ph / 2 + bT;
  g.drawImage(bake.c, sx, sy, vw, vh, wx, wy, winW, winH);
  g.strokeStyle = 'rgba(20,33,61,.55)'; g.lineWidth = 2; g.strokeRect(wx, wy, winW, winH);
  if (ca > 0) cLines.forEach((Ln, k) => ptext(g, Ln, wx + winW, wy + winH + 14 + cS + k * cS * 1.3, { size: cS, family: F.mono, weight: 800, fill: C.navy, align: 'right', alpha: ca }));
  if (tp > 0) { tape(g, -pw / 2 + 16, -ph / 2 + 8, 160, -38 * DEG, seedOf(p.id) + 1, tp); tape(g, pw / 2 - 16, -ph / 2 + 8, 160, 38 * DEG, seedOf(p.id) + 2, tp); }
  if (p.illustration && tp > 0) chip(g, 'ILLUSTRATION', -pw / 2 + bS + 14, -ph / 2 + bT + 34, { size: 24, fill: C.card, rot: -3, p: tp });
}

const cropOf = p => (Array.isArray(p.crop) && p.crop.length === 4 && p.crop[2] > p.crop[0] && p.crop[3] > p.crop[1]) ? p.crop.map(Number) : [0, 0, 1, 1];
const labelOf = (p, s) => String((p.labels && p.labels[s.id]) || p.caption || s.prompt || '').toUpperCase();

// ---------------------------------------------------------------- staging 1: dive (flat paper exhibit)
function diveAct(K, i, s, p) {
  const t0 = K.t0s(i), t1 = K.t1s(i), dur = t1 - t0;
  const Lo = layout(p, 1000, 540), rot = (seedOf(p.id + s.id) % 2 ? 1.6 : -1.6) * DEG;
  const pcx = 960 + (seedOf(s.id) % 2 ? 40 : -40), pcy = 140 + Lo.ph / 2;
  const label = labelOf(p, s);
  const tL = t0 + Math.min(.6, dur * .18), tTape = tL + .05, tLab = Math.min(tL + .45, t1 - 1.2);
  K.ev(tL - .08, p.illustration ? 'paper' : 'shutter', { gain: .9 }); K.ev(tTape, 'paper', { gain: .5 }); K.ev(tLab, 'pop', { gain: .7 });
  const labX = pcx - Lo.pw / 2 + 10, labY = Math.min(pcy + Lo.ph / 2 + 58, 892);
  return {
    flat: true, dark: false, shakes: [], board: { w: 13, d: 21 }, drift: .4,
    flatDraw(g, t) {
      K.paperBg.bgPaper(g, { edge: .5, halo: [pcx, pcy, 820, .45] });
      const a = seg(t, t0 + .08, tL), drop = 1 - back(a, 1.5), sc = lerp(1.12, 1, eo(a));
      if (a > 0) {
        g.save(); g.translate(pcx, pcy - drop * 70); g.rotate(rot + (1 - eo(a)) * 5 * DEG); g.scale(sc, sc); g.globalAlpha *= clamp(a * 4);
        drawCard(g, p, Lo, seg(t, t0, t1), seg(t, tTape - .02, tTape + .14), seg(t, tL, tL + .3), 14 + (1 - eo(a)) * 18);
        g.restore();
      }
      const lp = seg(t, tLab, tLab + .35);
      if (lp > 0) {
        let size = 32; while (size > 24 && pm(label, size, F.mono, 800) > 1300) size -= 2;
        chip(g, label, labX, labY, { size, fill: C.yellow, rot: -2, p: lp });
      }
      U.reg('photo-credit', Lo.cLines.join(' '), pcx - Lo.pw / 2, pcy + Lo.ph / 2 - Lo.bB, pcx + Lo.pw / 2, pcy + Lo.ph / 2);
      if (label) U.reg('photo-label', label, labX, labY - 28, labX + pm(label, 32, F.mono, 800), labY + 28);
    },
  };
}

// ---------------------------------------------------------------- staging 2: stand (camera-facing card on the iso board)
function standAct(K, i, s, p) {
  const { T3, pale, HUE, INK } = K;
  const t0 = K.t0s(i), t1 = K.t1s(i), dur = t1 - t0;
  const UPX = 80;                                     // card pixels per world unit
  const Lo = layout(p, 880, 500), cw = Lo.pw / UPX, chh = Lo.ph / UPX;
  const BW = 20, BD = 14, ax = BW / 2 + 1, ay = BD / 2 + 1.5, PZ = .7;   // card anchor: bottom centre, on a plinth
  const hue = p.illustration ? 'model' : 'stone';
  const label = labelOf(p, s);
  const tL = t0 + Math.min(.7, dur * .2), tTape = tL + .08, tLab = Math.min(tL + .45, t1 - 1.2);
  K.ev(tL - .1, 'slide', { gain: .6 }); K.ev(tL, 'thud', { gain: .5 }); K.ev(tTape, 'paper', { gain: .5 }); K.ev(tLab, 'pop', { gain: .7 });
  const fitS = Math.min(960 / Lo.pw, 640 / Lo.ph), k = fitS * UPX;   // card <= 960 x 640 px on arrival (credit >= 22 px)
  const lean = (seedOf(s.id) % 2 ? 1.4 : -1.4) * DEG;
  return {
    board: { w: BW, d: BD, hue, name: '' },
    frame: { x: ax, y: ay, z: PZ + chh / 2 - .45, k, sy: 75 },   // card centre ~75 px above screen centre (label + captions below)
    motion: s.motion === 'hold' ? 'zoom_in' : s.motion,
    world(iso, t) {
      // a square block the card stands in (its top centre is the card's anchor)
      iso.box(ax - 1.6, ay + .9 - 1.6, 0, 3.2, 3.2, PZ, T3(pale(HUE.compute, .35)));
      const a = seg(t, t0 + .2, tL);
      if (a <= 0) return;
      const z = PZ + (1 - back(a, 1.6)) * 6, sq = a >= 1 ? 1 + .04 * Math.sin(seg(t, tL, tL + .35) * Math.PI) * (1 - seg(t, tL, tL + .35)) : 1;
      iso.bill(ax, ay + .9, z, (g, I, kk) => {
        g.scale(1 / UPX, 1 / UPX);
        g.translate(0, -Lo.ph / 2 * sq); g.rotate(lean); g.scale(1 / Math.sqrt(sq), sq);
        g.globalAlpha *= clamp(a * 4);
        drawCard(g, p, Lo, seg(t, t0, t1), seg(t, tTape - .02, tTape + .14), seg(t, tL, tL + .3), 12);
      }, { r: cw, bias: 3, cull: false });
    },
    overlay(g, iso, t) {
      const lp = seg(t, tLab, tLab + .35); if (lp <= 0 || !label) return;
      const [bx, by] = iso.L(ax, ay + .9, PZ);
      let size = 32; while (size > 24 && pm(label, size, F.mono, 800) > 1300) size -= 2;
      const y = Math.min(by + 60, 892), x = clamp(bx - Lo.pw * fitS / 2 + 10, 80, 1500);
      chip(g, label, x, y, { size, fill: C.yellow, rot: -2, p: lp });
      U.reg('photo-label', label, x, y - 28, x + pm(label, size, F.mono, 800), y + 28);
    },
  };
}

// ---------------------------------------------------------------- designs keyed by scene id
export function mediaDesigns(media) {
  const out = {};
  if (!media || !media.photos) return out;
  for (const p of media.photos) {
    if (!p || !p.img) continue;                       // no image = no design
    for (const id of p.scene_ids || []) {
      out[id] = (K, i, s) => {
        try {
          // alternate the staging within a chapter: count earlier media scenes in this chapter
          let n = 0; for (let j = 0; j < i; j++) if (out[K.S[j].id]) n++;
          const stage = p.stage || (n % 2 ? 'stand' : 'dive');
          return stage === 'stand' ? standAct(K, i, s, p) : diveAct(K, i, s, p);
        } catch (e) { console.error('design failed', s.id, 'media', e && e.message); return null; }
      };
    }
  }
  return out;
}

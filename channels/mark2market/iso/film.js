// Mark2Market long-form renderer, "Isometric Dossier" look: the Isometric Infographic world (boards, glides, log zoom,
// cutaways) printed in the Halftone Dossier's inks, plus the Dossier's flat paper exhibits for numbers, charts, quotes and
// key claims (paper/exhibits.js): the camera pushes down onto a paper sheet lying on a board and the sheet lifts and
// flattens to fill the frame; consecutive exhibits change with a Dossier dot wipe; then the sheet folds back onto its
// board and the camera glides on. Dossier HUD, caption pill with yellow keywords, paper grain over everything.
// makeFilm(S, meta): S = one chapter's timed scenes (channels/mark2market/videos/<id>/scenes/chNN.json:
// {text, type, prompt|chart|stat|quote, source, motion, id, start, dur, words_t}); meta = scenes/meta.json chapter entry
// (+ designs, hero). One continuous world per chapter: every act (a scene, or a design spanning several) is a board placed on
// a big pale ground; the camera glides between boards with a log-interpolated zoom. Pure function of t.
import { Iso, tri, mix, hex, clamp, lerp, seg, ss, eo, eio, back, hash, TAU, C30, S30 } from './engine.js';
import * as E from './engine.js';
import * as P from './props.js';
import * as U from './ui.js';
import { HUE, T3, pale, dark, INK, PAPER, BG, hueOf, setHero } from './pal.js';
import { makeRenderers } from './renderers.js';
import * as CH from './charts.js';
import { layoutDress, drawDress } from './dress.js';
import * as PE from './paper/engine.js';
import { makeExhibits } from './paper/exhibits.js';
import { C as INKS, NIGHT_DOT } from './pal.js';

const W = 1920, H = 1080, ZG = -16;   // ground plane (shadows, lattice) below the board tops

export function makeFilm(S, meta = {}) {
  setHero(meta.hero);
  const N = S.length, last = S[N - 1].start + S[N - 1].dur, DUR = Math.max(last, +meta.dur || 0);
  const t0s = i => S[i].start, t1s = i => S[i].start + S[i].dur;
  const EV = [], CAPS = [];
  const ev = (t, type, o = {}) => { if (t >= 0 && t <= DUR) EV.push({ t: +t.toFixed(3), type, ...(typeof o === 'number' ? { gain: o } : o) }); };

  // ------------------------------------------------------------ word timing
  const norm = w => String(w).toLowerCase().replace(/’/g, "'").replace(/[^a-z0-9'$%.-]/g, '').replace(/^[.'-]+|[.'-]+$/g, '');
  const WORDS = []; S.forEach((s, i) => (s.words_t || []).forEach(([w, t], k) => WORDS.push({ w, t: s.start + t, i, k })));
  const wabs = (i, k) => { const wt_ = S[i].words_t || []; return wt_.length ? S[i].start + wt_[Math.min(k, wt_.length - 1)][1] : S[i].start; };
  const wtry = (i, pat, n = 0) => { let c = 0; for (const [w, t] of S[i].words_t || []) if (norm(w) === norm(pat)) { if (c++ === n) return S[i].start + t; } return null; };
  const wt = (i, pat, n = 0) => { const r = wtry(i, pat, n); if (r == null) throw new Error(`word "${pat}" not in ${S[i].id}`); return r; };
  const wordAt = (i, re, from = 0) => { for (const [w, t] of S[i].words_t || []) if (S[i].start + t >= from && re.test(w)) return S[i].start + t; return null; };
  const NUMW = /\d|hundred|thousand|million|billion|trillion|percent|dollars?|cents?|half|quarter|third|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|^(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b/i;
  const numWordTime = (i, from) => wordAt(i, NUMW, from);
  // n build times inside [a, b] (default scene i), the first at a, the rest landing on content words, spaced >= gap
  const beats = (i, n, o = {}) => {
    const a = o.a ?? t0s(i) + .12, b = o.b ?? Math.max(a + .3, t1s(i) - .45), gap = o.gap ?? Math.max(.4, Math.min(1.1, (b - a) / (n + .5)));
    const out = [a];
    const cands = (S[i].words_t || []).map(([w, t], k) => ({ w, t: S[i].start + t, k })).filter(o2 => o2.t > a + gap * .8 && o2.t < b && (norm(o2.w).length >= 5 || /\d/.test(o2.w) || (o2.k > 0 && /^[A-Z]/.test(o2.w))));
    for (const c of cands) { if (out.length >= n) break; if (c.t - out[out.length - 1] >= gap) out.push(c.t); }
    while (out.length < n) out.push(Math.min(b, out[out.length - 1] + gap));
    return out;
  };
  // n arrival times from a to b that speed up (accumulation = acceleration)
  const accel = (n, a, b, p = .5) => Array.from({ length: n }, (_, k) => a + (b - a) * Math.pow(k / Math.max(1, n - 1), p));

  // ------------------------------------------------------------ captions from words_t (map-label subtitles)
  {
    let cur = [];
    const flush = () => { if (cur.length) CAPS.push({ t0: cur[0].t - .05, words: cur }); cur = []; };
    for (let k = 0; k < WORDS.length; k++) {
      const o = WORDS[k], len = cur.reduce((s, c) => s + c.w.length + 1, 0);
      if (cur.length && (len + o.w.length > 54 || (o.t - cur[cur.length - 1].t > 1.4))) flush();
      cur.push(o);
      const len2 = cur.reduce((s, c) => s + c.w.length + 1, 0);
      if ((/[.!?]["”’)]?$/.test(o.w) && len2 >= 12) || (/[,;:—]["”’)]?$/.test(o.w) && len2 >= 26)) flush();
    }
    flush();
    CAPS.forEach((c, k) => {
      c.k0 = k; c.first = k === 0;
      const n = CAPS[k + 1], lastT = c.words[c.words.length - 1].t, speech = lastT + .35 - c.t0;
      c.text = c.words.map(w => w.w).join(' ');
      // Dossier caption keywords (yellow): numbers, $, %, capitalised words that do not start a sentence
      const parts = []; c.words.forEach((o, k) => {
        const bare = o.w.replace(/[^\w$%.,'’-]/g, ''), prev = k ? c.words[k - 1].w : (CAPS[c.k0 - 1]?.lastW ?? '.');
        const ss0 = /[.!?]["”’)]?$/.test(prev) || (k === 0 && c.first);
        const key = /\d/.test(o.w) || /[$%]/.test(o.w) || (!ss0 && /^[A-Z][a-zA-Z]/.test(bare) && !/^(I|I'm|I'd|I'll|I've)$/.test(bare));
        parts.push([(k ? ' ' : '') + o.w, key ? INKS.yellow : null]);
      });
      c.parts = []; for (const p2 of parts) { const l = c.parts[c.parts.length - 1]; if (l && l[1] === p2[1]) l[0] += p2[0]; else c.parts.push([...p2]); }
      c.lastW = c.words[c.words.length - 1].w;
      c.t1 = Math.min(n ? n.t0 - .06 : DUR, Math.max(c.t0 + 1.8, c.t0 + speech + .6));
    });
    CAPS.forEach(c => { delete c.words; delete c.lastW; delete c.k0; delete c.first; });
  }

  // ------------------------------------------------------------ spoken callouts (sync, 9 Dec 2026): on a generic act, every
  // name the narration speaks (capitalised mid-sentence, as the caption keywords) pops up as a label at its word, so the
  // picture names what the voice names. Hand designs and flat exhibits draw their own labels and get none.
  const CALLS = [];
  {
    const STOP = /^(I|I'm|I'd|I'll|I've|AI|OK|Mr|Ms|Mrs|Dr|CEO|CFO|CTO|COO|US|UK|EU|PhD|TV)$/;   // titles and bare countries say nothing on their own
    let cur = null;
    WORDS.forEach((o, k) => {
      const bare = o.w.replace(/[“”"()]/g, '').replace(/[.,;:!?]+$/, '').replace(/['’]s$/, '');
      const prev = k ? WORDS[k - 1].w : '.';
      const mid = !/[.!?]["”’)]?$/.test(prev), odd = /[A-Z].*[A-Z]|^[A-Z]{2,}/.test(bare);   // OpenAI, NVIDIA: names even at a sentence start
      const key = (mid || odd) && /^[A-Z][\w.&'’-]*$/.test(bare) && !STOP.test(bare);
      if (key && !/^\d/.test(bare)) {
        if (cur && o.t - cur.tl < .7 && !/[,;:]$/.test(WORDS[k - 1].w)) { cur.text += ' ' + bare; cur.tl = o.t; }
        else { cur = { t: o.t, tl: o.t, text: bare, i: o.i }; CALLS.push(cur); }
      } else cur = null;
    });
  }
  const callOverlay = (s, t0, t1) => {
    const shown = String([s.prompt, s.stat && s.stat.label, s.chart && s.chart.title].join(' ')).toLowerCase();
    const mine = CALLS.filter(c => c.t >= t0 - .2 && c.t < t1 && !shown.includes(c.text.toLowerCase()));
    const seen = new Set(), list = mine.filter(c => !seen.has(c.text.toLowerCase()) && seen.add(c.text.toLowerCase()));
    if (!list.length) return null;
    list.forEach(c => ev(c.t, 'pop', { gain: .35 }));
    return (g, iso, t) => {
      let y = 190;
      const live = list.filter(c => t >= c.t - .05).slice(-3);
      for (const c of live) {
        const r = U.chipTag(g, c.text.toUpperCase(), 1850, y, { p: seg(t, c.t - .05, c.t + .25), size: 24, fill: '#f7f0dc', align: 'right', rot: -2 });
        y += 62;
      }
    };
  };

  // ------------------------------------------------------------ toolkit shared by generic renderers and designs
  const ILLUS = /illustrat|made-up|made up|not a real|hypothetical|analyst'?s framing|example/i;
  const illus = s => [s.prompt, s.source, s.text, s.chart && s.chart.title, s.stat && s.stat.label, s.stat && s.stat.value].some(x => ILLUS.test(String(x || '')));
  const ATTR = [[/not proven|unproven/i, 'UNPROVEN'], [/alleg/i, 'ALLEGED'], [/\bdenie/i, 'DENIED'], [/reportedly|\breported\b/i, 'REPORTED'], [/paraphras/i, 'PARAPHRASED'], [/estimate/i, 'ESTIMATE'], [/proj\.|projected/i, 'PROJECTED']];
  const attrib = str => { for (const [re, tag] of ATTR) if (re.test(String(str || ''))) return tag; return null; };
  const kFit = (w, d, fill = 860) => Math.min(32, fill / ((w + d) * C30));
  const K = {
    S, N, DUR, meta, W, H, ...E, E, P, U, CH, HUE, T3, pale, dark, INK, PAPER, BG, hueOf,
    t0s, t1s, wabs, wt, wtry, wordAt, numWordTime, beats, accel, ev, norm, illus, attrib, kFit, NUMW,
    used: {},                                  // prop name -> uses in this chapter (no hero prop more than twice)
    use(name) { this.used[name] = (this.used[name] || 0) + 1; }, canUse(name, max = 2) { return (this.used[name] || 0) < max; },
  };
  const R = makeRenderers(K); K.R = R;
  const X = makeExhibits(K); K.X = X;

  // ------------------------------------------------------------ generic acts: closer camera + a dressed margin ring
  // The generic renderers lay out an 18-ish board. Here the board grows by a margin ring (2-5 cells per side, varied per act,
  // so footprints differ), the content keeps its own coordinates via a push, and the camera frames the content lot ~24 %
  // closer, so boards fill 55-70 % of the frame and bleed past the edges. The ring is dressed by dress.js.
  // A renderer can opt out (`dress: false`), fix pads (`pad: {x1: 0}`, e.g. a ledge that hangs off that edge) or set `zoom`.
  const GEN_ZOOM = 1.2, PADS = [1.8, 2.4, 3.0, 3.8];
  function wrapGeneric(r, s, j) {
    if (!r || s.type === 'title') return r;
    const b = r.board || {}, w0 = b.w || 18, d0 = b.d || 18, Z = r.zoom ?? (s.type === 'map' ? 1.12 : GEN_ZOOM), F = r.frame || {};
    if (b.plain || r.dress === false || s.type === 'map') { r.frame = { ...F, k: (F.k ?? kFit(w0, d0)) * Z }; return r; }
    const hh = k => E.hash((meta.no || 1) * 31.7 + j * 7.77 + k);
    const pad = { x0: PADS[Math.floor(hh(1) * 4)], x1: PADS[Math.floor(hh(2) * 4)], y0: PADS[Math.floor(hh(3) * 4)], y1: PADS[Math.floor(hh(4) * 4)], ...(r.pad || {}) };
    for (const [a, b2, L] of [['x0', 'x1', w0], ['y0', 'y1', d0]]) { const room = Math.max(0, 30 - L), sum = pad[a] + pad[b2]; if (sum > room) { const f = room / sum; pad[a] *= f; pad[b2] *= f; } }
    const ox = pad.x0, oy = pad.y0;
    // slab style: plain, deep strata, or a terrace (the +x margin stepped down one level)
    const sr = hh(5), style = sr < .4 ? 'std' : sr < .7 ? 'deep' : 'std', step = sr >= .7 && pad.x1 >= 2.8 ? { side: 'x1', size: pad.x1, dz: -1.0 } : null;
    const wf = r.world, of = r.overlay;
    return {
      ...r,
      board: { ...b, w: w0 + pad.x0 + pad.x1, d: d0 + pad.y0 + pad.y1, style: step ? 'std' : style, step },
      frame: { ...F, x: (F.x ?? w0 / 2) + ox, y: (F.y ?? d0 / 2) + oy, z: F.z ?? 2, k: (F.k ?? kFit(w0, d0)) * Z },
      shots: r.shots && r.shots.map(([ts, f, e]) => [ts, { ...f, ...(f.x != null ? { x: f.x + ox } : {}), ...(f.y != null ? { y: f.y + oy } : {}), ...(f.k != null ? { k: f.k * Z } : {}) }, e]),
      world: wf && ((iso, t, B) => { iso.push(ox, oy, 0); wf(iso, t, B); iso.pop(); }),
      overlay: of && ((g, iso, t, B, fade) => { iso.push(ox, oy, 0); of(g, iso, t, B, fade); iso.pop(); }),
      dress: { pad, inner: [ox, oy, ox + w0, oy + d0] },
    };
  }

  // ------------------------------------------------------------ flat exhibits: the sheet on its board + snapshots
  // The exhibit draws in 1920 x 1080 sheet coordinates. On the board the sheet lies on the xy plane: sheet +X runs along
  // world -y (reads up-right), sheet +Y along world +x. That projection is affine, so lifting the sheet to the screen is a
  // straight interpolation between the card's matrix and the identity.
  const FLAT_W = 13, FLAT_D = 21, CARD = { x0: 2, y0: 2.5, x1: 11, y1: 18.5 };   // a paper sheet (16 x 9 cells) lying on its board
  function cardMatrix(iso) {          // iso has the act's board frame pushed
    const z = .03, P0 = iso.L(CARD.x0, CARD.y1, z), PX = iso.L(CARD.x0, CARD.y0, z), PY = iso.L(CARD.x1, CARD.y1, z);
    return [(PX[0] - P0[0]) / W, (PX[1] - P0[1]) / W, (PY[0] - P0[0]) / H, (PY[1] - P0[1]) / H, P0[0], P0[1]];
  }
  function snapshot(A, which) {       // half-resolution still of the sheet at its first / last state (cached per worker)
    const key = which === 'pre' ? '_snapPre' : '_snapPost'; if (A[key]) return A[key];
    const c = document.createElement('canvas'); c.width = W / 2; c.height = H / 2; const q = c.getContext('2d');
    const ts = which === 'pre' ? A.t0 : Math.max(A.t0, A.t1 - .02), keep = PE.st.t;
    PE.st.t = ts; PE.st.B = Math.floor(ts * 10); q.scale(.5, .5);
    try { A.flatDraw(q, ts); } catch (e) { console.error('exhibit failed', A.id, e && e.message); }
    PE.st.t = keep; PE.st.B = Math.floor(keep * 10);
    return (A[key] = c);
  }
  function flatAct(fx) {
    const r = { flat: true, flatDraw: fx.draw, dark: fx.dark, shakes: fx.shakes || [], span: fx.span || 1, dress: false, approach: 'log', reveal: false,
      board: { w: FLAT_W, d: FLAT_D, hue: fx.dark ? 'compute' : 'stone' },
      frame: { x: (CARD.x0 + CARD.x1) / 2, y: (CARD.y0 + CARD.y1) / 2, z: 0, k: 1500 / ((CARD.y1 - CARD.y0 + CARD.x1 - CARD.x0) * C30) }, drift: .4 };
    r.world = (iso, t, B) => {
      const A = r._act; if (!A) return;
      if (A.flatF && A.flatF(t) > 0) return;            // the sheet is lifted off the board
      const snap = snapshot(A, t < A.t0 ? 'pre' : 'post');
      const W0 = iso.w(CARD.x0, CARD.y0, 0);
      iso.add(W0[0] + W0[1] + W0[2] - 400, () => {
        const m = cardMatrix(iso), g = iso.g; g.save(); g.setTransform(m[0] * 2, m[1] * 2, m[2] * 2, m[3] * 2, m[4], m[5]);
        g.drawImage(snap, 0, 0); g.lineWidth = 6; g.strokeStyle = INK; g.strokeRect(0, 0, W / 2, H / 2); g.restore();
      });
    };
    return r;
  }

  // ------------------------------------------------------------ acts (generic renderer or design per scene id)
  const D = meta.designs || {}, acts = [];
  const safe = (fn, id, what) => (...a) => { try { return fn(...a); } catch (e) { if (!safe.seen[id + what]) { safe.seen[id + what] = 1; console.error('design failed', id, what, e && e.message); } } };
  safe.seen = {};
  // EXHIBIT n.n numbering: every stat / chart act, in order (flat exhibits print it, iso header cards wear it)
  let exN = 0; const chNo = meta.no ?? '';
  for (let i = 0; i < N; i++) {
    const s = S[i]; let r = null, designed = false;
    const exLabel = (s.type === 'stat' || s.type === 'chart') ? `EXHIBIT ${chNo}.${++exN}` : null;
    if (D[s.id]) {
      try { r = D[s.id](K, i, s); designed = !!r; } catch (e) { console.error('design failed', s.id, e && e.message); r = null; }
      // a design that returns {flat: true, flatDraw} with no world of its own gets the generic sheet-on-board world (media.js)
      if (r && r.flat && r.flatDraw && !r.world) r = Object.assign(flatAct({ draw: r.flatDraw, dark: r.dark, shakes: r.shakes, span: r.span }), r.drift != null ? { drift: r.drift } : {});
    }
    if (!r && !meta.noflat) {
      // flat paper exhibit (Dossier motion) for numbers, charts, quotes and one-line claims
      let fx = null;
      try {
        if (s.type === 'stat' && s.stat) fx = X.stat(i, s, exLabel);
        else if (s.type === 'chart' && s.chart && (s.chart.y || []).length) fx = X.chart(i, s, exLabel);
        else if (s.type === 'quote') fx = X.quote(i, s);
        else if (s.type === 'text_card' && X.isHeadline(s.prompt)) {
          let sp = 1; while (i + sp < N && S[i + sp].type === 'text_card' && String(S[i + sp].prompt || '').trim() === String(s.prompt || '').trim()) sp++;
          fx = X.headline(i, s, sp);
        }
      } catch (e) { console.error('exhibit failed', s.id, e && e.message); fx = null; }
      if (fx) r = flatAct(fx);
    }
    if (!r) r = wrapGeneric((R[s.type] || R.stock)(i, s), s, acts.length);
    if (s.type === 'title' && r.dark == null && (r.span || 1) === 1) r.dark = true;   // a chapter title board stands on the night ground
    const span = Math.max(1, Math.min(N - i, r.span || 1));
    if (designed) { if (r.world) r.world = safe(r.world, s.id, 'world'); if (r.overlay) r.overlay = safe(r.overlay, s.id, 'overlay'); }
    const act = { ...r, i0: i, i1: i + span - 1, t0: t0s(i), t1: t1s(i + span - 1), id: s.id, type: s.type, designed, exhibit: exLabel };
    if (!designed && !r.flat && !meta.nocall) {               // spoken callouts on generic acts
      const co = callOverlay(s, act.t0, act.t1);
      if (co) { const of = act.overlay; act.overlay = of ? (g, iso, t, B, f) => { of(g, iso, t, B, f); co(g, iso, t); } : co; }
    }
    if (r.flat) r._act = act;
    acts.push(act);
    i += span - 1;
  }
  acts[acts.length - 1].t1 = Math.max(acts[acts.length - 1].t1, DUR);

  // ------------------------------------------------------------ world layout: boards on a grid walk, no cell twice
  const G = 36, rnd = E.hash, seed = (meta.no || 1) * 101;
  const used = new Set(), cells = []; let cx = 0, cy = 0, dir = 0;
  const DIRS = [[1, 0], [0, -1], [0, 1], [-1, 0]];
  acts.forEach((A, j) => {
    if (j > 0) {
      const r1 = rnd(seed + j * 7.3), order = r1 < .42 ? [dir, (dir + 1) % 4, (dir + 3) % 4] : r1 < .71 ? [(dir + 1) % 4, dir, (dir + 3) % 4] : [(dir + 3) % 4, dir, (dir + 1) % 4];
      const turnOk = d => !(DIRS[d][0] === -DIRS[dir][0] && DIRS[d][1] === -DIRS[dir][1]);
      let placed = false;
      for (const d of order) { if (!turnOk(d)) continue; const nx = cx + DIRS[d][0], ny = cy + DIRS[d][1]; if (!used.has(nx + ',' + ny)) { cx = nx; cy = ny; dir = d; placed = true; break; } }
      if (!placed) { for (let s2 = 2; s2 < 9 && !placed; s2++) { const nx = cx + DIRS[dir][0] * s2, ny = cy + DIRS[dir][1] * s2; if (!used.has(nx + ',' + ny)) { cx = nx; cy = ny; placed = true; } } }
    }
    used.add(cx + ',' + cy); cells.push([cx, cy]);
    const b = A.board || {}, w = b.w || 18, d = b.d || 18;
    const zr = rnd(seed + j * 3.1), z = b.z ?? (j === 0 ? 0 : zr < .16 ? 5 : zr > .86 ? -5 : 0);
    A.B = { x: cx * G - w / 2, y: cy * G - d / 2, z, w, d, hue: b.hue || 'stone', name: b.name ?? String(j + 1).padStart(2, '0'), j, cell: [cx, cy], plain: !!b.plain, style: b.style || 'std', step: b.step || null };
  });
  // layer per board, back to front (boards never overlap, so drawing them as units is correct)
  [...acts].sort((a, b) => (a.B.x + a.B.w / 2 + a.B.y + a.B.d / 2 + a.B.z) - (b.B.x + b.B.w / 2 + b.B.y + b.B.d / 2 + b.B.z)).forEach((A, r) => { A.layer = 10 + r * 10; });

  // ------------------------------------------------------------ camera: keys in world space, log-interpolated zoom
  const toCam = (A, f) => { const k = f.k, sx = f.sx || 0, sy = f.sy || 0; return { x: A.B.x + f.x + sy / k + sx / (2 * C30 * k), y: A.B.y + f.y + sy / k - sx / (2 * C30 * k), z: A.B.z + f.z, k }; };
  const defFrame = A => ({ x: A.B.w / 2, y: A.B.d / 2, z: 2, k: kFit(A.B.w, A.B.d), sx: 0, sy: 0, ...(A.frame || {}) });
  const KEYS = [];
  const key = (t, c, e = ss, dip = 0) => KEYS.push({ t, c, e, dip });
  const REVEAL_EVERY = 6;
  // pass 1: move windows. The move into act j runs [tm0, tm1] around its start; every 6th move is a scale reveal (deep pull-out)
  acts.forEach((A, j) => {
    const dur = A.t1 - A.t0, prev = acts[j - 1];
    if (j === 0) { A.tm0 = 0; A.tm1 = Math.min(1.7, dur * .45); A.reveal = false; return; }
    const reveal = A.reveal ?? (j % REVEAL_EVERY === 0 && dur > 3 && (prev.t1 - prev.t0) > 3);
    const lead = Math.min(reveal ? .85 : .55, (prev.t1 - prev.t0) * .35), lag = Math.min(reveal ? .55 : .35, dur * .25);
    A.tm0 = A.t0 - lead; A.tm1 = A.t0 + lag; A.reveal = reveal;
    // approach variety (not on reveals, not into acts with their own shots): log zoom with a dip (default), a lateral glide
    // at constant zoom, a rise up the strata (arrive low, tilt up to the board top), or arrive wide and push in on the build
    const ar = rnd(seed * .37 + j * 11.3);
    A.approach = reveal || (A.shots && A.shots.length) ? 'log' : (A.approach || (ar < .34 ? 'log' : ar < .55 ? 'lateral' : ar < .78 ? 'rise' : 'push'));
    if (A.approach === 'rise') A.tm1 = A.t0 + Math.min(.75, Math.max(lag, dur * .3));
    if (j > 1 && A.approach !== 'log' && acts[j - 1].approach === A.approach) A.approach = 'log';
  });
  // pass 2: keys (arrival framing Fa -> drift -> Fb, then the move to the next board)
  acts.forEach((A, j) => {
    const F0 = defFrame(A), dur = A.t1 - A.t0, next = acts[j + 1];
    const mot = A.motion || S[A.i0].motion || 'zoom_in', dk = A.drift ?? 1;
    const Fa = { ...F0 }, Fb = { ...F0 };
    if (mot === 'zoom_out') { Fa.k = F0.k * (1 + .06 * dk); Fb.k = F0.k * (1 - .03 * dk); }
    else if (mot === 'pan_left') { Fa.sx = F0.sx + 45 * dk; Fb.sx = F0.sx - 45 * dk; }
    else if (mot === 'pan_right') { Fa.sx = F0.sx - 45 * dk; Fb.sx = F0.sx + 45 * dk; }
    else if (mot !== 'hold') { Fa.k = F0.k * (1 - .03 * dk); Fb.k = F0.k * (1 + .05 * dk); }
    if (j === 0) { key(0, toCam(A, { ...F0, k: F0.k * .55, z: F0.z + 1.5 }), ss); key(A.tm1, toCam(A, Fa), eio); }
    else {
      const pc = KEYS[KEYS.length - 1].c, nc = toCam(A, Fa), dist = Math.hypot(nc.x - pc.x, nc.y - pc.y, nc.z - pc.z);
      const ap = A.approach, dip = A.reveal ? 1.15 : clamp(.12 + dist / 140, .12, .55);
      if (ap === 'lateral') key(A.tm1, nc, eio, 0);
      else if (ap === 'rise') { const tmid = lerp(A.tm0, A.tm1, .55); key(tmid, { ...nc, z: nc.z - 7, k: nc.k * .8 }, eio, dip * .6); key(A.tm1, nc, eo, 0); }
      else if (ap === 'push') { const tp = Math.min(A.tm1 + Math.min(1.3, dur * .3), next ? next.tm0 - .3 : DUR); key(A.tm1, { ...nc, k: nc.k * .78 }, eio, dip * .5); if (tp > A.tm1 + .3) key(tp, nc, eo); }
      else key(A.tm1, nc, eio, dip);
      ev(A.tm0 + .05, 'whoosh', { gain: A.reveal ? .8 : .45, d: +(A.tm1 - A.tm0).toFixed(2) });
    }
    let lastF = Fa;
    if (A.shots && A.shots.length) for (const [ts, f, e] of A.shots) { lastF = { ...F0, ...f }; key(clamp(ts, A.tm1 + .02, next ? next.tm0 - .02 : DUR), toCam(A, lastF), e || eio); }
    if (next) key(Math.max(KEYS[KEYS.length - 1].t + .02, next.tm0), toCam(A, A.shots && A.shots.length ? lastF : Fb), A.shots && A.shots.length ? ss : (x => clamp(x)));
    else {   // chapter end: slow pull back over the finished world (scale reveal)
      const tp = Math.max(KEYS[KEYS.length - 1].t + .05, DUR - Math.min(3.2, dur * .5));
      const Fe = A.shots && A.shots.length ? lastF : Fb;
      key(tp, toCam(A, Fe), x => clamp(x)); key(DUR, toCam(A, { ...Fe, k: Fe.k * .42, z: Fe.z + 3 }), eio);
    }
  });
  KEYS.sort((a, b) => a.t - b.t);
  // flatten factor per flat act: lifts as the camera lands, folds back before the camera leaves (or stays up into the
  // next exhibit, which then arrives behind a dot wipe)
  const WIPES = [];
  acts.forEach((A, j) => {
    if (!A.flat) return;
    const pv = acts[j - 1], nx = acts[j + 1], pf = pv && pv.flat, nf = nx && nx.flat;
    const endT = nx ? nx.tm0 : DUR - Math.min(3.2, (A.t1 - A.t0) * .5);
    if (pf) WIPES.push([A.t0, A.dark ? INK : INKS.yellow]);
    A.flatF = t => {
      const fin = pf ? (t >= A.t0 ? 1 : 0) : eio(seg(t, A.t0 - .05, A.t0 + .5));
      const fout = nf ? (t < nx.t0 ? 1 : 0) : 1 - eio(seg(t, endT - .5, endT));
      return Math.min(fin, fout);
    };
  });
  WIPES.forEach(([tc]) => ev(tc - .15, 'whoosh', { gain: .6, d: .4 }));
  function camAt(t) {
    if (t <= KEYS[0].t) return { ...KEYS[0].c };
    for (let n = 1; n < KEYS.length; n++) {
      const B2 = KEYS[n]; if (t > B2.t && n < KEYS.length - 1) continue;
      const A2 = KEYS[n - 1], f = B2.t - A2.t < 1e-6 ? 1 : B2.e(seg(t, A2.t, B2.t)), a = A2.c, b = B2.c;
      return { x: lerp(a.x, b.x, f), y: lerp(a.y, b.y, f), z: lerp(a.z, b.z, f), k: Math.exp(lerp(Math.log(a.k), Math.log(b.k), f) - B2.dip * Math.sin(Math.PI * f)) };
    }
    return { ...KEYS[KEYS.length - 1].c };
  }

  // ------------------------------------------------------------ drawing the world
  let patC = null, patK = -1;
  // ground: Dossier paper with a navy halftone vignette and a faint yellow halo (screen-fixed, cached), or the navy night
  // ground for dark beats; the world-anchored dot lattice keeps the glides readable
  let _gDay = null, _gNight = null;
  function groundImg(night) {
    if (night && _gNight) return _gNight; if (!night && _gDay) return _gDay;
    const c = document.createElement('canvas'); c.width = W; c.height = H; const q = c.getContext('2d');
    if (night) { q.fillStyle = INKS.navy; q.fillRect(0, 0, W, H); PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: NIGHT_DOT, mul: false, f: (x, y) => PE.radial(960, 500, 950, 1.1)(x, y) * .55 + PE.edgeF(1000, 1.7, .5)(x, y) * .5 }); return (_gNight = c); }
    q.fillStyle = INKS.paper; q.fillRect(0, 0, W, H);
    PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 24, angle: 15, color: INKS.navy, f: (x, y) => PE.edgeF(900, 1.7, 1.3)(x, y) * .22 });
    PE.halftone(q, { x0: -100, y0: -100, w: W + 200, h: H + 200, step: 22, angle: 75, color: INKS.yellow, f: (x, y) => PE.radial(960, 470, 900, 1.2)(x, y) * .22 });
    return (_gDay = c);
  }
  function lattice(g, iso, night = 0) {
    const k = iso.cam.k; g.drawImage(groundImg(false), 0, 0);
    if (night > 0) { g.save(); g.globalAlpha = night; g.drawImage(groundImg(true), 0, 0); g.restore(); }
    if (k > 80) return;
    const step = k < 9 ? 8 : k < 18 ? 4 : 2, a = C30 * k * step, b = .5 * k * step;     // lattice basis: (a, b) and (-a, b)
    if (Math.abs(patK - k * step) > .01) {
      const tw = Math.max(2, Math.round(2 * a)), th = Math.max(2, Math.round(2 * b));
      patC = new OffscreenCanvas(tw, th); const c = patC.getContext('2d'), r = clamp(k / 14, 1, 2.2);
      c.fillStyle = 'rgba(20,33,61,.16)'; for (const [x, y] of [[0, 0], [tw, 0], [0, th], [tw, th], [tw / 2, th / 2]]) c.fillRect(x - r / 2, y - r / 2, r, r);
      patK = k * step; patC._sx = 2 * a / tw; patC._sy = 2 * b / th;
    }
    const o = iso.P(0, 0, ZG), pat = g.createPattern(patC, 'repeat');
    pat.setTransform(new DOMMatrix([patC._sx, 0, 0, patC._sy, o[0], o[1]]));
    g.fillStyle = pat; g.fillRect(0, 0, W, H);
  }
  function boardVisible(iso, B) {
    const zs = [B.z - 2.5, B.z + 11], xs = [], ys = [];
    for (const [x, y] of [[0, 0], [B.w, 0], [0, B.d], [B.w, B.d]]) for (const z of zs) { const p = iso.P(B.x + x, B.y + y, z); xs.push(p[0]); ys.push(p[1]); }
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return x1 > -60 && x0 < W + 60 && y1 > -60 && y0 < H + 60 && (x1 - x0) > 6;
  }
  function shadow(iso, B) {
    iso.add(-1e9, () => {
      const g = iso.g, c = iso.P(B.x + B.w / 2 + 2.5, B.y + B.d / 2 + 2.5, ZG), k = iso.cam.k, rx = (B.w + B.d) * .5 * C30 * k * 1.05, ry = rx * .55;
      if (rx < 2) return;
      const gr = g.createRadialGradient(c[0], c[1], 0, c[0], c[1], rx); gr.addColorStop(0, 'rgba(20,33,61,0.16)'); gr.addColorStop(.6, 'rgba(20,33,61,0.07)'); gr.addColorStop(1, 'rgba(20,33,61,0)');
      g.save(); g.translate(c[0], c[1]); g.scale(1, ry / rx); g.translate(-c[0], -c[1]); g.fillStyle = gr; g.beginPath(); g.arc(c[0], c[1], rx, 0, TAU); g.fill(); g.restore();
    }, 0);
  }
  // board slab in local coords: pale top band + hue strata band with pin rows + station name on the front face
  // B.style 'deep' adds a darker strata band below; B.step {side:'x1', size, dz} lowers the +x margin one level (a terrace).
  function slabPart(iso, B, base, x0, y0, w, d, zt, skip) {
    iso.box(x0, y0, zt - .7, w, d, .7, tri(pale(base, .8), .25, .12), { bias: -1000, cull: false });
    iso.box(x0, y0, -2.3, w, d, zt - .7 + 2.3, tri(base, .2, .26), { bias: -1000, cull: false, decal: I => {
      if (iso.cam.k < 9) return; const pc = hex(mix(base, INK, .45)), n1 = Math.round(w * 1.4), n2 = Math.round(d * 1.4), X = x0 + w, Y = y0 + d;
      for (let i = skip; i < n1; i++) { const xa = x0 + (i + .3) / n1 * w, xb = xa + .3 / 1.4; P.quad(I, [[xa, Y, -2.15], [xb, Y, -2.15], [xb, Y, -1.95], [xa, Y, -1.95]], pc); }
      for (let i = 0; i < n2; i++) { const ya = y0 + (i + .3) / n2 * d, yb = ya + .3 / 1.4; P.quad(I, [[X, ya, -2.15], [X, yb, -2.15], [X, yb, -1.95], [X, ya, -1.95]], pc); }
    } });
    if (B.style === 'deep') iso.box(x0, y0, -3.9, w, d, 1.6, tri(hex(mix(base, '#5A5F6B', .55)), .18, .26), { bias: -1001, cull: false, decal: I => {
      if (iso.cam.k < 9) return; const pc = hex(mix(base, PAPER, .35)), X = x0 + w, Y = y0 + d;
      for (const z of [-3.2]) { P.quad(I, [[x0, Y, z], [X, Y, z], [X, Y, z + .08], [x0, Y, z + .08]], pc); P.quad(I, [[X, y0, z], [X, Y, z], [X, Y, z + .08], [X, y0, z + .08]], pc); }
    } });
  }
  function slab(iso, B, live) {
    const hue = HUE[B.hue] || B.hue, w = B.w, d = B.d, hl = live;
    const base = hl >= 1 ? hue : hex(mix('#B8BDC6', hue, hl)), skip = Math.ceil((B.name || '').length * .55 + 2);
    if (B.step) { const s = B.step.size; slabPart(iso, B, base, 0, 0, w - s, d, 0, Math.ceil(skip * (w - s) / w)); slabPart(iso, B, base, w - s, 0, s, d, B.step.dz, 0); }
    else slabPart(iso, B, base, 0, 0, w, d, 0, skip);
    if (B.name && iso.cam.k > 7) iso.text3(B.name, .7, d + .03, -1.2, { plane: 'xz', size: 1.0, weight: 600, face: PAPER, track: 12, bias: -900, base: 'middle' });
  }
  function emptyPlate(iso, B) {        // a station not reached yet: dashed outline on a pale plate
    slab(iso, B, 0);
    const z = .02, m = .8; iso.line3([[m, m, z], [B.w - m, m, z], [B.w - m, B.d - m, z], [m, B.d - m, z], [m, m, z]], INK, 1.5, { dash: [6, 5], a: .45, bias: -800 });
  }
  // dashed route between consecutive boards (drawn ahead of the camera move)
  function routes(iso, t) {
    for (let j = 1; j < acts.length; j++) {
      const A = acts[j - 1], Bq = acts[j], a = seg(t, Bq.tm0 - .1, Bq.tm0 + .45); if (a <= 0) continue;
      const pa = [A.B.x + A.B.w / 2, A.B.y + A.B.d / 2], pb = [Bq.B.x + Bq.B.w / 2, Bq.B.y + Bq.B.d / 2];
      const dx = Math.sign(pb[0] - pa[0]), dy = Math.sign(pb[1] - pa[1]);
      const s0 = [pa[0] + dx * (A.B.w / 2 + .6), pa[1] + dy * (A.B.d / 2 + .6), A.B.z - .3], s1 = [pb[0] - dx * (Bq.B.w / 2 + .6), pb[1] - dy * (Bq.B.d / 2 + .6), Bq.B.z - .3];
      const { pts } = P.polyAt([s0, s1], eo(a));
      iso.line3(pts, INK, 2, { dash: [7, 6], layer: 1, a: .7, off: -t * 20 });
      if (a >= 1 || true) iso.add(0, () => { const p = iso.P(...s0); iso.g.beginPath(); iso.g.arc(p[0], p[1], 4, 0, TAU); iso.g.fillStyle = INK; iso.g.fill(); }, 1);
    }
  }

  // ------------------------------------------------------------ frame
  function render(g, t, opt = {}) {
    U.txStart();
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
    const iso = new Iso(g, W, H); iso.cam = opt.cam || camAt(t);
    PE.st.t = t; PE.st.B = Math.floor(t * 10); PE.st.frame = Math.round(t * 24);
    // night ground: crossfades over the camera move into / out of a dark act
    let night = 0;
    acts.forEach((A, j) => { if (!A.dark || A.flat) return; const nx = acts[j + 1]; const a = j === 0 ? 1 : seg(t, A.tm0, A.tm1), b = nx ? 1 - seg(t, nx.tm0, nx.tm1) : 1; night = Math.max(night, Math.min(a, b)); });
    lattice(g, iso, night);
    U.setNight(night > .5 ? 1 : 0);
    let desat = 0;
    const live = [];
    acts.forEach((A, j) => {
      const nx = acts[j + 1], on = t >= A.tm0 - .05, liveNow = on && (!nx || t < nx.tm1 + .15);
      if (liveNow) live.push([A, j]);
      if (liveNow && A.desat) desat = Math.max(desat, clamp(A.desat(t)));
      if (!boardVisible(iso, A.B)) return;
      iso.L0 = A.layer; shadow(iso, A.B);
      iso.push(A.B.x, A.B.y, A.B.z);
      const hl = on ? seg(t, A.tm0, A.tm0 + .6) : 0;
      if (!on) emptyPlate(iso, A.B); else {
        if (!A.B.plain) slab(iso, A.B, hl);
        if (A.dress) { A.dressL = A.dressL || layoutDress(A, seed + j * 17); drawDress(iso, t, A, A.dressL, A.tm0); }
        if (A.world) A.world(iso, t, A.B);
      }
      iso.pop();
    });
    iso.L0 = null; routes(iso, t);
    iso.desat = desat; iso.flush(); iso.desat = 0;
    // overlays of the live act(s): fade as the camera leaves
    for (const [A, j] of live) {
      U.setExhibit(A.exhibit || null);
      if (!A.overlay) continue;
      const nx = acts[j + 1], fade = nx ? 1 - seg(t, nx.tm0, nx.tm0 + .3) : 1;
      if (fade <= 0) continue;
      iso.push(A.B.x, A.B.y, A.B.z); g.save(); g.globalAlpha = fade; A.overlay(g, iso, t, A.B, fade); g.restore(); iso.pop();
    }
    U.setExhibit(null);
    // the flat exhibit layer: the sheet lifted off its board, interpolated card matrix -> screen
    let flatDark = null;
    for (const A of acts) {
      if (!A.flat || !A.flatF) continue; const f = A.flatF(t); if (f <= 0) continue;
      iso.push(A.B.x, A.B.y, A.B.z); const m = cardMatrix(iso); iso.pop();
      const e = f >= 1 ? 1 : eio(f), M = m.map((v, q) => lerp(v, [1, 0, 0, 1, 0, 0][q], e));
      let dx = 0, dy = 0;
      for (const [s0, a, d] of A.shakes) if (t >= s0 && t < s0 + d) { const k2 = 1 - (t - s0) / d; dx += a * k2 * k2 * Math.sin(t * 91 + s0 * 7); dy += a * k2 * k2 * Math.cos(t * 77 + s0 * 3); }
      g.save();
      if (e < 1) {   // the sheet's shadow while it lifts
        g.setTransform(M[0], M[1], M[2], M[3], M[4] + 24 * Math.sin(e * Math.PI), M[5] + 30 * Math.sin(e * Math.PI));
        g.fillStyle = 'rgba(20,33,61,.28)'; g.fillRect(0, 0, W, H);
      }
      g.setTransform(M[0], M[1], M[2], M[3], M[4] + dx * e, M[5] + dy * e);
      g.beginPath(); g.rect(0, 0, W, H); g.clip();
      try { A.flatDraw(g, t); } catch (err) { if (!safe.seen[A.id + 'flat']) { safe.seen[A.id + 'flat'] = 1; console.error('exhibit failed', A.id, err && err.message); } }
      if (e < 1) { g.lineWidth = 8; g.strokeStyle = INK; g.strokeRect(0, 0, W, H); }
      g.restore();
      if (f > .5) flatDark = !!A.dark;
    }
    for (const [tc, col] of WIPES) PE.dotWipe(g, tc, col);
    if (flatDark != null) U.setNight(flatDark ? 1 : 0);
    if (!opt.nohud) U.hud(g, t, meta);
    if (!opt.nosub) { const c = CAPS.find(c2 => t >= c2.t0 && t < c2.t1 + .25); if (c) U.subtitle(g, c.parts || c.text, seg(t, c.t0, c.t0 + .36), 1 - seg(t, c.t1, c.t1 + .12)); }
    if (!opt.nopaper) { PE.paperOver(g); PE.grain(g, PE.st.frame); }
    return U.txTake();
  }

  PE.buildPaper();
  return { acts, CAPS, EV, DUR, K, render, camAt, WORDS };
}

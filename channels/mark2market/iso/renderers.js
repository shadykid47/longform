// Generic iso renderers, one per scene type, laid out from the scene JSON only. Each returns an act spec:
// { board:{w,d,hue,name,z}, frame:{x,y,z,k,sx,sy}, world(iso,t,B), overlay(g,iso,t,B,fade), desat?(t), span?, shots?, motion? }
// (DESIGN-API.md documents the spec; designs return the same shape.)
import { makeCharts } from './charts.js';
import { makeTableaux } from './tableaux.js';

export function makeRenderers(K) {
  const { S, N, P, U, HUE, T3, pale, dark, INK, PAPER, clamp, lerp, seg, ss, eo, eio, back, hash, TAU, C30, tri, mix, hex, hatch,
    t0s, t1s, beats, accel, ev, numWordTime, wordAt, illus, attrib, kFit, hueOf } = K;
  const R = {};
  const cnt = { stat: 0, text: 0, quote: 0, map: 0 };
  const L = (iso, x, y, z) => iso.L(x, y, z);
  const dirFor = ax => (ax > 1240 ? -1 : 1);
  K.dirFor = dirFor;
  // build times pulled forward so a board is never bare: the first build lands as the camera arrives (camera moves start
  // ~0.55 s before the scene), the rest within ~2.5 s, still on content words when those come early enough
  const early = (b, t0) => b.map((x, k) => k === 0 ? Math.min(x, t0 - .05) : Math.min(x, t0 + .2 + k * .7));

  // ------------------------------------------------------------ shared stat helpers
  K.fmt = (v, unit) => {
    const d = Math.min(2, (String(v).split('.')[1] || '').length), neg = v < 0;
    const n = Math.abs(Number(v)).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }), sg = neg ? '−' : '';
    switch (unit) {
      case '$B': return sg + '$' + n + 'B'; case '$M': return sg + '$' + n + 'M'; case '$T': return sg + '$' + n + 'T'; case '$': return sg + '$' + n;
      case '%': return sg + n + '%'; case '¢': case '¢ per $': return sg + n + '¢'; case '×': return sg + n + '×';
      default: return sg + n + (unit ? ' ' + unit : '');
    }
  };
  // stacked tile plate (Isotype): n tiles in cols columns, arrival times arr[k], colour col(k, t) -> hex, height hgt(k,t)
  K.tiles = (iso, t, o) => {
    const n = o.n || 100, cols = o.cols || 10, s = o.size || 1, gp = o.gap || 1.38, x0 = o.x || 0, y0 = o.y || 0;
    for (let k = 0; k < n; k++) {
      const r = Math.floor(k / cols), c = k % cols, st = P.landing(t, o.arr[k], { H: 5, fall: .26 }); if (!st) continue;
      const hgt = (o.hgt ? o.hgt(k, t) : .5) * st.sz;
      iso.box(x0 + c * gp, y0 + r * gp, st.dz, s, s, hgt, tri(o.col(k, t), .24, .24));
    }
  };
  // overlay column for a single figure: leader from anchor -> big number -> label lines -> source chip (+ stamp)
  K.figureColumn = (g, iso, t, o) => {
    const [ax, ay] = o.anchor, dir = o.dir ?? 1, x = o.x ?? (dir > 0 ? Math.max(ax + 80, 1120) : Math.min(ax - 80, 800)), al = dir > 0 ? 'left' : 'right';
    const a = seg(t, o.tNum - .25, o.tNum + .15);
    if (a <= 0) return;
    const ns = o.ns || 118, y = o.y ?? clamp(ay - 40, 260, 560);
    U.leader(g, ax, ay, x - dir * 18, y - ns * .35, seg(t, o.tNum - .45, o.tNum - .05), { elbow: false });
    let yy = y;
    if (o.stamp) { U.stamp(g, x, yy - ns - 22, o.stamp, seg(t, o.tNum + .2, o.tNum + .6), { align: al }); }
    U.bigNum(g, x, yy, o.value, a, { size: ns, align: al, color: o.color });
    yy += 46;
    const lab = U.fit(o.label || '', o.labW || 560, 3, 30, 24, 500);
    lab.lines.forEach((Ln, k) => { U.wipeText(g, Ln, x, yy, seg(t, o.tNum + .15 + k * .1, o.tNum + .6 + k * .1), { size: lab.size, weight: 500, align: al, id: 'lab:' + Ln }); yy += lab.size + 8; });
    if (o.source) U.srcChip(g, x, yy + 8, o.source, seg(t, o.tNum + .4, o.tNum + .9), { align: al, maxW: 640 });
  };
  K.parseStat = (value, label) => {
    const v = String(value).trim(), lab = String(label || '');
    if (/^none$/i.test(v)) return { kind: 'none' };
    if (/^[−-]/.test(v)) return { kind: 'neg' };
    let m;
    if ((m = v.match(/([\d.]+)\s*%/))) { const p = parseFloat(m[1]); return { kind: /^</.test(v) ? 'ceiling' : p > 100 ? 'over' : 'pct', p }; }
    if ((m = v.match(/^~?([\d.]+)\s*¢/))) return { kind: 'pct', p: parseFloat(m[1]), cents: true };
    if (/[¼½¾]/.test(v) && !/thousand|million|billion|trillion/i.test(v + lab)) return { kind: 'pct', p: /¼/.test(v) ? 25 : /½/.test(v) ? 50 : 75, frac: true };
    if ((m = v.match(/^([\d.]+)\s*[×x]$/))) return { kind: 'mult', m: parseFloat(m[1]) };
    if (/^[\d,]+\+?$/.test(v)) return { kind: 'count' };
    return { kind: 'money' };
  };

  // ------------------------------------------------------------ title -> chapter board with extruded iso type
  R.title = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), str = String(s.prompt || '').trim() || K.meta.chapter || '';
    const maxU = 21; let size = 2.3, lines = [];
    for (; size >= 1.3; size -= .1) { lines = U.wrap(str.toUpperCase(), 100, maxU / size * 100, 600, 6); if (lines.length <= 3) break; }
    const lineH = size * 1.28, w = 28, d = 12, y0 = 6.2, tl = lines.map((_, k) => t0 + .45 + k * .22);
    ev(t0 + .12, 'pen', { d: .4 }); tl.forEach((x, k) => ev(x, 'block', { gain: .8, p: 1 - k * .06 })); ev(tl[tl.length - 1] + .3, 'note', { m: 67, gain: .7 });
    const no = String(K.meta.no ?? '').padStart(2, '0'), sec = K.meta.section || '';
    return {
      board: { w, d, hue: 'hero', name: no ? 'CHAPTER ' + no : '' },
      frame: { x: w / 2 - 1, y: y0, z: lines.length * lineH * .5 + .6, k: 40, sy: -10 },
      world(iso, t) {
        const ul = seg(t, t0 + .1, t0 + .5);
        if (ul > 0) { const { pts } = P.polyAt([[1.2, y0 + 1.6, .02], [w - 1.2, y0 + 1.6, .02]], eo(ul)); iso.line3(pts, INK, 2.2, { dash: [8, 6] }); }
        // (the title itself is a flat, camera-facing card in overlay: extruded iso letters were hard to read)
        // the chapter plinth: a small stepped block with the number
        P.put(iso, t, t0 + .3, w - 3.2, 2.6, 0, I => { I.box(-1.6, -1.6, 0, 3.2, 3.2, 1.2, T3('cost')); I.box(-1.1, -1.1, 1.2, 2.2, 2.2, .7, T3('hero')); });
      },
      overlay(g, iso, t) {
        U.titleCard(g, t, str, { t0, tl, chip: (no || sec) ? (sec ? sec + '  ·  ' : '') + 'CHAPTER ' + no : '' });
      },
    };
  };

  // ------------------------------------------------------------ text_card -> labelled stations on a small tableau
  const NODE = [
    [/\byou\b|user|customer|people|teen|developer/i, 'figure'], [/app|tool|cursor|writing|chatbot/i, 'phone'], [/lab|model|composer|brain/i, 'neural'],
    [/cloud|compute|data cent|server|infrastructure/i, 'rack'], [/chip|nvidia|gpu/i, 'chip'], [/bill|token|pay|price|revenue|money|dollar|cost|loss/i, 'coins'],
    [/investor|venture|fund|bank/i, 'bank'], [/buyer|company|microsoft|salesforce|adobe|google|amazon|openai|anthropic|spacex/i, 'tower'],
  ];
  const nodeKind = str => { for (const [re, k] of NODE) if (re.test(str)) return k; return 'block'; };
  // draw a small station prop (centred at 0,0, z=0), ~3 x 3 footprint
  K.station = (iso, kind, t, o = {}) => {
    const c = o.c;
    switch (kind) {
      case 'figure': iso.box(-1.2, -1.2, 0, 2.4, 2.4, .35, T3(pale('stone', .3))); P.figure(iso, 0, 0, .35, { h: 2.6, body: c || HUE.stone, t }); break;
      case 'phone': iso.push(0, 0, 0, 0, .75); P.phone(iso, { tiles: o.f ?? 1 }); iso.pop(); break;
      case 'neural': iso.push(0, 0, 0, 0, .45); P.neural(iso, { layers: 3 }); iso.pop(); break;
      case 'rack': iso.push(-.9, 0, 0); P.rack(iso, { h: 3, t, seed: 3 }); iso.pop(); iso.push(.9, 0, 0); P.rack(iso, { h: 3, t, seed: 7 }); iso.pop(); break;
      case 'chip': P.chip(iso, { s: 3.2 }); break;
      case 'coins': for (let q = 0; q < 3; q++) { iso.push(-.9 + q * .9, (q % 2) * .8 - .4, 0); P.coinStack(iso, { n: 3 + q * 2, f: o.f ?? 1, seed: q }); iso.pop(); } break;
      case 'bank': iso.push(0, 0, 0, 0, .6); P.bank(iso, {}); iso.pop(); break;
      case 'tower': P.tower(iso, { w: 2.2, d: 2.2, h: 4 + (o.seed || 0) % 3, seed: o.seed || 1, c: c || 'stone' }); break;
      default: iso.box(-1.3, -1.3, 0, 2.6, 2.6, 1.6, T3(c || 'stone'));
    }
  };
  const splitList = str => {
    let m;
    if ((m = str.match(/^([^:]{3,40}):\s*(.+,.+)$/))) return { head: m[1], items: m[2].split(/,\s*/).map(x => x.trim()).filter(Boolean) };
    if (/ · /.test(str)) return { items: str.split(/\s*·\s*/).filter(Boolean) };
    if (/\bvs\.?\s/i.test(str)) return { items: str.split(/\s+vs\.?\s+/i), vs: true };
    const sent = str.split(/(?<=[.!?])\s+/).filter(Boolean);
    if (sent.length >= 2 && sent.length <= 4 && sent.every(x => x.length <= 26)) return { items: sent };
    return null;
  };
  R.text_card = (i, s) => {
    const pr = x => String(x.prompt || '').trim();
    let i1 = i; while (i1 < N - 1 && S[i1 + 1].type === 'text_card' && pr(S[i1 + 1]) === pr(s)) i1++;
    const span = i1 - i + 1, t0 = t0s(i), t1 = t1s(i1), str = pr(s) || s.text, var_ = cnt.text++;
    const allText = S.slice(i, i1 + 1).map(x => x.text).join(' ');
    const tag = illus(s) ? 'ILLUSTRATIVE' : (attrib(str) || (/(reportedly|alleged|denied|unproven)/i.test(allText) ? attrib(allText) : null));
    const parts = str.split(/\s*(?:→|->)\s*/).filter(Boolean);
    const list = parts.length < 2 ? splitList(str) : null, num = str.match(/^(\d+)\.\s+(.+)$/), eq = /\s=\s/.test(str) ? str.split(/\s=\s/) : null;
    const b = beats(i, 4, { b: t1 - .5 });
    // ---- flow: stations along a route, a token travels
    if (parts.length >= 2) {
      let nodes = parts, edges = [];
      if (parts.length >= 3 && parts.length % 2 === 1 && parts.filter((_, k) => k % 2 === 1).every(x => /^[a-z]/.test(x)) && parts.filter((_, k) => k % 2 === 0).every(x => /^[A-Z0-9]/.test(x))) { nodes = parts.filter((_, k) => k % 2 === 0); edges = parts.filter((_, k) => k % 2 === 1); }
      const n = nodes.length, step = 7.5, w = 6 + step * (n - 1), d = 12, pos = nodes.map((_, k) => [3 + k * step, d / 2 + (k % 2 ? -1.6 : 1.6)]);
      const tn = nodes.map((_, k) => n === 1 ? b[0] : lerp(t0 + .2, Math.max(t0 + .6, t1 - .9), k / (n - 1)));
      tn.forEach((x, k) => { ev(x, 'block', { gain: .7 }); if (k) ev(x - .45, 'pen', { d: .4 }); }); ev(tn[n - 1] + .2, 'coin', { gain: .6 });
      const kinds = nodes.map(nodeKind);
      return {
        span, board: { w, d, hue: 'model' }, frame: { x: w / 2, y: d / 2, z: 1.5, k: kFit(w, d, 1000), sy: 20 },
        world(iso, t) {
          nodes.forEach((nd, k) => P.put(iso, t, tn[k], pos[k][0], pos[k][1], 0, I => K.station(I, kinds[k], t, { seed: k })));
          for (let k = 1; k < n; k++) {
            const a = seg(t, tn[k] - .5, tn[k] - .05); if (a <= 0) continue;
            const pts = [[pos[k - 1][0] + 1.8, pos[k - 1][1], .05], [pos[k][0] - 1.8, pos[k][1], .05]];
            P.route(iso, pts, a, { off: -t * 25 });
            const ta = seg(t, tn[k] - .45, tn[k]); if (ta > 0 && ta < 1) { const { p } = P.polyAt(pts, eio(ta)); P.coin(iso, p[0], p[1], .35, { s: .6, c: HUE.kept }); }
          }
        },
        overlay(g, iso, t) {
          nodes.forEach((nd, k) => { const [ax, ay] = L(iso, pos[k][0], pos[k][1], kinds[k] === 'neural' ? 2.6 : kinds[k] === 'phone' ? 2.9 : kinds[k] === 'tower' ? 5 : 3);
            U.pinAt(g, ax, ay, { a: seg(t, tn[k] + .05, tn[k] + .6), up: k % 2 ? 150 : 95, dir: k === n - 1 && ax > 1300 ? -1 : 1, lines: U.wrap(nd.toUpperCase(), 24, 340, 600, 3).slice(0, 2), ts: 24 }); });
          edges.forEach((e, k) => { const [mx, my] = L(iso, (pos[k][0] + pos[k + 1][0]) / 2, (pos[k][1] + pos[k + 1][1]) / 2, 0); U.wipeText(g, e, mx, my + 46, seg(t, tn[k + 1] - .3, tn[k + 1] + .2), { size: 25, weight: 500, align: 'center', id: 'edge:' + e }); });
          if (tag) U.stamp(g, 110, 140, tag, seg(t, t0 + .4, t0 + .8));
        },
      };
    }
    // ---- list: 2-4 plates, one per item, each landing on a beat
    if (list && list.items.length >= 2 && list.items.length <= 4) {
      const n = list.items.length, it = list.items, step = 6.2, w = 18, d = 18;
      const pos = it.map((_, k) => { const u = n === 1 ? .5 : k / (n - 1); return [lerp(3.6, w - 3.6, u), lerp(d - 3.6, 3.6, u)]; });   // anti-diagonal: a row across the screen
      const bb = beats(i, n + 1, { b: t1 - .6 }), tk = bb.slice(1).map((x, k) => Math.min(x, t0 + .05 + k * .75)), LS = 1.25;
      tk.forEach(x => ev(x, 'block', { gain: .75 }));
      const ROT = ['tower', 'coins', 'figure', 'phone', 'bank', 'rack'], kinds = [];
      it.forEach((x, k) => { let nk = nodeKind(x); if (nk === 'block' || kinds.includes(nk)) { const free = ROT.filter(r => !kinds.includes(r)); nk = free[(k + var_) % free.length]; } kinds.push(nk); });
      const hs = list.vs ? [1.2, 5] : null;
      return {
        span, board: { w, d, hue: 'stone' }, frame: { x: w / 2, y: d / 2, z: 2.2, k: kFit(w, d, 900), sy: 60 },
        world(iso, t) {
          iso.push(w / 2 * (1 - LS), d / 2 * (1 - LS), 0, 0, LS); wl(iso, t); iso.pop();
        },
        overlay(g, iso, t) { iso.push(w / 2 * (1 - LS), d / 2 * (1 - LS), 0, 0, LS); ol(g, iso, t); iso.pop(); },
      };
      function wl(iso, t) {
          it.forEach((x, k) => {
            if (list.vs) { P.put(iso, t, tk[k], pos[k][0], pos[k][1], 0, I => { const hh = hs[k]; const nn = Math.round(hh / .6); for (let q = 0; q < nn; q++) I.box(-1.1, -1.1, q * .62, 2.2, 2.2, .55, T3(k ? 'cost' : 'stone')); }); return; }
            P.put(iso, t, tk[k], pos[k][0], pos[k][1], 0, I => { I.box(-2, -2, 0, 4, 4, .3, T3(pale(k === n - 1 ? 'hero' : 'stone', .35))); I.push(0, 0, .3); K.station(I, kinds[k], t, { seed: k + 2 }); I.pop(); });
          });
          if (list.vs) iso.text3('VS', pos[0][0] + 2.6, pos[0][1] - 3.6, .05, { plane: 'xy', size: 2.4, weight: 600, face: INK, align: 'center', base: 'middle' });
      }
      function ol(g, iso, t) {
          let hy = 0;
          if (list.head) hy = U.header(g, 110, 110, { title: list.head, stamp: tag }, seg(t, t0, t0 + .7));
          else if (tag) U.stamp(g, 110, 140, tag, seg(t, t0 + .3, t0 + .7));
          it.forEach((x, k) => { const top = list.vs ? hs[k] + .2 : (kinds[k] === 'tower' ? 6 : 3.6); const [ax, ay] = L(iso, pos[k][0], pos[k][1], top);
            const lines = U.wrap(x.replace(/[.]$/, '').toUpperCase(), 24, 300, 600, 3).slice(0, 3);
            U.pinAt(g, ax, ay, { a: seg(t, tk[k] + .1, tk[k] + .6), up: Math.min(ay - 150, 90 + k * 75), dir: ax > 1450 ? -1 : 1, lines, ts: 24 }); });
      }
    }
    // ---- numbered step: big extruded numeral + headline card
    // ---- equation: revenue block minus cost block = margin
    // ---- default: headline card with a leader to a keyword tableau
    const tb = K.pickTableau(str + ' ' + allText, i, true), side = (var_ % 2) ? -1 : 1, card = U.fit(num ? num[2] : str, 600, 3, 52, 38, 600);
    const tCard = t0 + .15, tLead = t0 + .5;
    ev(tCard, 'paper', { gain: .7 });
    const w = 18, d = 18, TS = 1.32, ctx = { t0, t1, b: early(b, t0), i, K };
    tb.events && tb.events(ctx);
    return {
      span, board: { w, d, hue: tb.hue || 'stone', name: undefined },
      frame: { x: w / 2, y: d / 2, z: 2.5, k: kFit(w, d, 820), sx: side * -300, sy: 30 },
      world(iso, t) {
        if (num) { const st = P.landing(t, b[1] ?? t0 + .5, { H: 6 }); if (st) iso.text3(num[1], 2.2, 13.5, .1 + st.dz, { plane: 'xz', size: 7, weight: 600, extrude: 1.2, tri: tri(HUE.hero, .3, .28), face: hex(mix(HUE.hero, '#FFF7E6', .25)) }); iso.push(4, -2, 0); tb.draw(iso, t, ctx); iso.pop(); }
        else if (eq) {
          const tA = b[1] ?? t0 + .5, tB = b[2] ?? t0 + 1, tC = b[3] ?? t0 + 1.5;
          P.put(iso, t, tA, 5, 12, 0, I => I.box(-2, -2, 0, 4, 4, 7, T3('kept')), { mode: 'rise', d: .5 });
          P.put(iso, t, tB, 11, 6, 0, I => I.box(-2, -2, 0, 4, 4, 2.2, T3('cost')));
          if (t > tC) { const f = eo(seg(t, tC, tC + .5)); iso.box(3, 10, 7 - 2.2 + f * 0, 4, 4, .02, tri(HUE.cost, .2, .2), { bias: 2 }); }
        } else { iso.push(9 * (1 - TS), 9 * (1 - TS), 0, 0, TS); tb.draw(iso, t, ctx); iso.pop(); }
      },
      overlay(g, iso, t) {
        const cs = L(iso, 9, 9, 0)[0] < 960 ? 1 : -1, x = cs > 0 ? 1160 : 110, y = 210;   // card on the side away from the content
        const cw = Math.max(...card.lines.map(Ln => U.measure(Ln, card.size, 600))) + 60, ch = card.lines.length * (card.size + 12) + 44 + (tag ? 50 : 0);
        const X = cs > 0 ? Math.min(x, 1850 - cw) : x;
        U.card(g, X, y, cw, ch, seg(t, tCard, tCard + .4));
        card.lines.forEach((Ln, k) => U.wipeText(g, Ln, X + 30, y + 22 + card.size + k * (card.size + 12), seg(t, tCard + .02 + k * .08, tCard + .42 + k * .08), { size: card.size, weight: 600, halo: false, id: 'card:' + Ln }));
        if (tag) U.stamp(g, X + 30, y + ch - 32, tag, seg(t, tCard + .5, tCard + .9));
        if (num) U.text(g, 'STEP ' + num[1], X + 4, y - 16, { size: 22, weight: 600, track: 4, id: 'step' });
        if (eq) {
          const parts2 = eq[1].split(/\s+minus\s+|\s+−\s+|\s+-\s+/i), labs = [[5, 12, 7, parts2[0], b[1]], [11, 6, 2.2, parts2[1] || '', b[2]], [5, 12, 4.8, eq[0], b[3]]];
          labs.forEach(([px, py, pz, lab, tt], k) => { if (!lab) return; const [ax, ay] = L(iso, px + (k === 2 ? -2 : 0), py + (k === 2 ? 2 : 0), pz); U.pinAt(g, ax, ay, { a: seg(t, (tt ?? t0 + 1) + .1, (tt ?? t0 + 1) + .6), up: 70 + k * 30, dir: k === 2 ? -1 : 1, lines: [lab.toUpperCase()], ts: 24, dot: k === 2 ? 'hero' : null }); });
        } else if (tb.anchor) {
          const an = [9 + (tb.anchor[0] - 9) * TS, 9 + (tb.anchor[1] - 9) * TS, tb.anchor[2] * TS], [ax, ay] = L(iso, ...an), bx = cs > 0 ? X : X + cw, by = y + ch / 2;
          U.leader(g, ax, ay, bx, by, seg(t, tLead, tLead + .5));
        }
        tb.overlay && tb.overlay(g, iso, t, ctx);
      },
    };
  };

  // ------------------------------------------------------------ stat -> Isotype tiles / growing iso block + big Jost number
  R.stat = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), st = s.stat || {}, val = String(st.value ?? ''), lab = String(st.label || ''), v = cnt.stat++;
    const P0 = K.parseStat(val, lab), tag = illus(s) ? 'ILLUSTRATIVE' : attrib(lab + ' ' + (s.source || ''));
    const tNum = clamp(numWordTime(i, t0 + .2) ?? t0 + (t1 - t0) * .4, t0 + .7, Math.max(t0 + .7, t1 - 1.0));
    const hue = P0.kind === 'neg' ? 'loss' : (hueOf(lab) || 'hero');
    const w = 18, d = 18, side = v % 2 ? -1 : 1;            // side: figure column right (1) or left (-1)
    let world, anchor, kind = P0.kind, frame = { x: w / 2, y: d / 2, z: 2.6, k: kFit(w, d, 820), sx: side * 300, sy: 30 }, desat = null;
    ev(tNum, 'note', { m: kind === 'neg' ? 55 : 72, gain: .55 }); ev(tNum - .02, 'pop', { gain: .8 });
    if (kind === 'pct' || kind === 'ceiling' || kind === 'over') {
      const lit = kind === 'ceiling' ? 0 : Math.round(Math.min(100, P0.p)), style = kind === 'over' ? 'tiles' : ['tiles', 'stacks', 'slab'][v % 3];
      const arr = Array.from({ length: 100 }, (_, k) => k < 4 ? t0 + .2 + k * .16 : k < 16 ? t0 + .85 + (k - 4) * .045 : t0 + 1.4 + Math.floor((k - 16) / 21) * .12 + hash(k * 3.7) * .06);
      const tLit = k => Math.min(tNum - .1, t0 + 1.9) + (lit > 1 ? k / (lit - 1) : 0) * Math.max(.2, Math.min(1.1, tNum - t0 - 1.9));
      for (let k = 0; k < 4; k++) ev(arr[k], 'tile', { p: 1 + k * .06 }); for (let k = 0; k < 3; k++) ev(t0 + 1.4 + k * .12, 'rattle', { gain: .6 });
      const litCol = HUE[hue === 'loss' ? 'loss' : hue], baseCol = '#D3D6DC';
      if (style === 'tiles') {
        const over = kind === 'over' ? Math.round(P0.p - 100) : 0, ox = 2.6, oy = 2.6;
        for (let k = 0; k < over; k += 6) ev(tNum - .5 + k / Math.max(1, over) * .45, 'tile', { p: 1.4, gain: .5 });
        world = (iso, t) => {
          K.tiles(iso, t, { x: ox, y: oy, arr, col: (k, tt) => k < lit ? hex(mix(baseCol, litCol, seg(tt, tLit(k), tLit(k) + .1))) : baseCol, hgt: (k, tt) => k < lit ? lerp(.5, .7, seg(tt, tLit(k), tLit(k) + .1)) : .5 });
          if (over > 0) { const arr2 = Array.from({ length: over }, (_, k) => tNum - .55 + k / over * .5); iso.push(w + .6, 0, -1.2); iso.box(0, 1.4, -.6, 6.4, 13.6, .6, T3(pale('loss', .55))); K.tiles(iso, t, { x: .7, y: 2.6, cols: 4, arr: arr2, n: over, col: () => HUE.loss }); iso.pop(); }
          if (kind === 'ceiling') { const a = seg(t, tNum - .4, tNum); if (a > 0) { const z = .9, pts = [[ox - .3, oy - .3, z], [ox + 13.8 * 1 - .3 + .3, oy - .3, z], [ox + 13.8 - .0, oy + 1.38 - .2 + .1, z], [ox - .3, oy + 1.38 - .2 + .1, z], [ox - .3, oy - .3, z]]; iso.line3(P.polyAt(pts, eo(a)).pts, INK, 2.4, { dash: [6, 4], layer: iso.L0 + .5 }); } }
        };
        anchor = [ox + 13.8 - .4, oy + .2, .8];
      } else if (style === 'stacks') {
        // ten stacks of ten along x
        world = (iso, t) => { for (let c = 0; c < 10; c++) for (let r = 0; r < 10; r++) { const k = c * 10 + r, sta = P.landing(t, t0 + .2 + accelT(c * 10 + r), { H: 4, fall: .22 }); if (!sta) continue; const on = k < lit && t > tLit(k); iso.box(2.2 + c * 1.45, 8.4, r * .64 + sta.dz, 1.15, 1.6, .58 * sta.sz, tri(on ? litCol : baseCol, .24, .24)); } };
        const accelT = k => Math.pow(k / 99, .55) * Math.max(.6, tNum - t0 - 1.2);
        anchor = [2.2 + Math.max(0, Math.ceil(lit / 10) - 1) * 1.45 + .6, 8.4, Math.min(10, lit) * .64];
      } else {
        // slab: a 10 x 10 slab; the lit share rises as one block (exact width p/10 units of 10)
        const L0 = 13, wl = L0 * lit / 100;
        world = (iso, t) => {
          const sb = P.landing(t, t0 + .3, { H: 5 }); if (!sb) return;
          iso.box(2.5, 2.5, sb.dz, L0, L0, .6 * sb.sz, tri(baseCol, .24, .24));
          if (wl > 0) { const rise = back(seg(t, tNum - .55, tNum - .05), 1.5); iso.box(2.5, 2.5, .6 + sb.dz, wl, L0, .02 + 3.2 * rise, T3(litCol)); }
          const cut = seg(t, tNum - .9, tNum - .6); if (cut > 0 && wl > 0 && wl < L0) iso.line3(P.polyAt([[2.5 + wl, 2.5 + L0, .62], [2.5 + wl, 2.5, .62]], eo(cut)).pts, INK, 2.2, { dash: [7, 5], layer: iso.L0 + .5 });
        };
        anchor = [2.5 + Math.max(.5, wl), 2.5, .6 + 3.2]; ev(t0 + .3, 'block'); ev(tNum - .9, 'pen', { d: .3 }); ev(tNum - .55, 'servo', { d: .5, up: 1 });
      }
      if (lit > 0) desat = null;
    } else if (kind === 'neg') {
      // below zero: a ledge out of the board, a coral hatched block drops below its plane
      const dropT = tNum - .1; ev(t0 + .3, 'slide'); ev(dropT, 'thud', { gain: .9, f: 55 });
      world = (iso, t) => {
        P.put(iso, t, t0 + .25, 9, 9, 0, I => { I.box(-3, -3, 0, 6, 6, 2.5, T3(pale('stone', .25))); I.box(-2, -2, 2.5, 4, 4, .3, T3('stone')); });
        const la = eo(seg(t, t0 + .3, t0 + .8)); if (la <= 0) return;
        iso.box(w, 4, -.55, 6 * la, 7, .55, tri(pale('loss', .55), .2, .2));
        const dd = 6 * eo(seg(t, dropT, dropT + .45)); if (dd <= .02) return;
        const X0 = w + 1.2, X1 = w + 4.8, Y0 = 4.6, Y1 = 10.4, z1 = -.55, z0 = z1 - dd;
        iso.add(iso.w(X1, Y1, z0).reduce((a, b2) => a + b2, 0) - 1, () => {
          const g = iso.g, Pp = p => iso.L(p[0], p[1], p[2]);
          hatch(g, [[X0, Y1, z1], [X1, Y1, z1], [X1, Y1, z0], [X0, Y1, z0]].map(Pp), { fill: '#FBE3DC', color: 'rgba(232,115,90,.9)', sp: 6, lw: 1.6, edge: .01 });
          hatch(g, [[X1, Y0, z1], [X1, Y1, z1], [X1, Y1, z0], [X1, Y0, z0]].map(Pp), { fill: '#F6D3C9', color: 'rgba(200,85,62,.9)', sp: 6, lw: 1.6, edge: .01 });
          g.save(); g.strokeStyle = INK; g.lineWidth = 1.6; g.setLineDash([5, 4]); g.beginPath(); [[X0, Y1, z1], [X0, Y1, z0], [X1, Y1, z0], [X1, Y0, z0], [X1, Y0, z1]].map(Pp).forEach((p, k) => k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); g.restore();
        }, iso.L0 + .6);
      };
      anchor = [w + 4.8, 7.5, -3.5]; frame = { ...frame, x: w / 2 + 3, z: 0, sx: side * 280 };
    } else if (kind === 'mult') {
      const m = P0.m, h1 = 1.4, h2 = Math.min(13, h1 * m), tA = t0 + .35, tB = tNum - .6;
      ev(tA, 'block'); ev(tB, 'servo', { d: .6, up: 1 });
      world = (iso, t) => {
        P.put(iso, t, tA, 5.5, 11, 0, I => I.box(-1.6, -1.6, 0, 3.2, 3.2, h1, T3(pale(hue, .3))));
        const g2 = seg(t, tB, tB + .8); if (g2 > 0) iso.box(10, 4.4, 0, 3.2, 3.2, .02 + h2 * back(g2, 1.3), T3(hue));
        const ga = seg(t, tB - .4, tB); if (ga > 0) for (let q = 1; q <= Math.floor(m); q++) iso.line3([[9.8, 7.8, q * h1], [13.4, 7.8, q * h1], [13.4, 4.2, q * h1]], INK, 1.2, { dash: [3, 4], a: .5 * ga, layer: iso.L0 + .5 });
      };
      anchor = [13.2, 4.6, h2];
    } else if (kind === 'count') {
      const n = 28, arr = accel(n, t0 + .25, tNum - .2, .55); for (let k = 0; k < n; k += 4) ev(arr[k], 'tick', { gain: .5, f: 1500 + k * 20 });
      world = (iso, t) => { for (let k = 0; k < n; k++) { const sta = P.landing(t, arr[k], { H: 3, fall: .2 }); if (!sta) continue; const r = Math.floor(k / 7), c = k % 7; P.figure(iso, 3 + c * 2 + (r % 2) * .8, 4 + r * 3, sta.dz, { h: 2.1, body: k % 9 === 4 ? HUE.hero : [HUE.stone, '#7E8796', '#9AA1AE'][k % 3], t: t + k * .1, face: k % 2 ? -1 : 1 }); } };
      anchor = [16, 4, 2.4];
    } else if (kind === 'none') {
      ev(t0 + .3, 'pen', { d: .5 });
      world = (iso, t) => {
        const a = seg(t, t0 + .3, t0 + .9); if (a <= 0) return; const x0 = 5, y0 = 5, x1 = 13, y1 = 13, h = 4;
        const pts = [[x0, y1, 0], [x1, y1, 0], [x1, y0, 0], [x1, y0, h], [x0, y0, h], [x0, y1, h], [x0, y1, 0], [x0, y1, h], [x1, y1, h], [x1, y1, 0], [x1, y1, h], [x1, y0, h]];
        iso.line3(P.polyAt(pts, eo(a)).pts, INK, 2, { dash: [6, 5], layer: iso.L0 + .5 });
      };
      anchor = [13, 5, 4];
    } else {
      // money / text: accumulation of coins, bricks, a tower or a vault (style rotates)
      const style = ['coins', 'bricks', 'tower', 'vault'][v % 4], col = HUE[hue];
      if (style === 'coins') {
        const stacks = [[5, 12, 7], [8, 9, 10], [11, 6, 13], [5, 6, 5], [12, 12, 8]], tot = stacks.reduce((a, s2) => a + s2[2], 0), arr = accel(tot, t0 + .25, tNum - .15, .55);
        for (let k = 0; k < tot; k += 3) ev(arr[k], 'coin', { gain: .4, p: 1 + (k % 5) * .05 });
        world = (iso, t) => { let k = 0; stacks.forEach(([x, y, n], q) => { let m = 0; for (let j = 0; j < n; j++, k++) if (t >= arr[k]) m++; if (m) { iso.push(x, y, 0); P.coinStack(iso, { n, f: m / n, c: col, seed: q }); iso.pop(); } }); };
        anchor = [11, 6, 13 * .24 + .2];
      } else if (style === 'bricks') {
        const n = 24, arr = accel(n, t0 + .25, tNum - .15, .5); for (let k = 0; k < n; k += 3) ev(arr[k], 'block', { gain: .5, p: 1.2 });
        world = (iso, t) => { iso.box(4, 4, 0, 10, 10, .4, T3('#C9A982')); for (let k = 0; k < n; k++) { const sta = P.landing(t, arr[k], { H: 5, fall: .24 }); if (!sta) continue; const lv = Math.floor(k / 8), q = k % 8, x = 6 + (q % 2) * 3.4, y = 5.4 + Math.floor(q / 2) * 2.1; iso.push(x, y, .4 + lv * .6 + sta.dz, 0, 1, sta.sz); P.cashBrick(iso, { c: col }); iso.pop(); } };
        anchor = [12.4, 6.5, 2.2];
      } else if (style === 'tower') {
        const fl = 9, arr = accel(fl, t0 + .25, tNum - .15, .6); arr.forEach((x, k) => ev(x, 'block', { gain: .55, p: 1 + k * .04 }));
        world = (iso, t) => { iso.box(5, 5, 0, 8, 8, .3, T3('stone')); for (let k = 0; k < fl; k++) { const sta = P.landing(t, arr[k], { H: 5, fall: .25 }); if (!sta) continue; iso.box(6, 6, .3 + k * 1.15 + sta.dz, 6, 6, 1.1 * sta.sz, tri(k === fl - 1 ? col : hex(mix(col, '#FFFFFF', .12 * (k % 2))), .22, .26), { decal: I => { if (iso.cam.k < 12) return; for (let q = 0; q < 4; q++) P.quad(I, [[6.4 + q * 1.4, 12.01, .3 + k * 1.15 + .35], [7.3 + q * 1.4, 12.01, .3 + k * 1.15 + .35], [7.3 + q * 1.4, 12.01, .3 + k * 1.15 + .75], [6.4 + q * 1.4, 12.01, .3 + k * 1.15 + .75]], dark(col, .25)); } }); } };
        anchor = [12, 6, .3 + fl * 1.15];
      } else {
        const n = 16, arr = accel(n, t0 + .6, tNum - .15, .55); ev(t0 + .3, 'thud', { gain: .6 }); for (let k = 0; k < n; k += 2) ev(arr[k], 'coin', { gain: .4 });
        world = (iso, t) => { P.put(iso, t, t0 + .3, 6, 11, 0, I => P.vault(I, { s: 4 })); for (let k = 0; k < n; k++) { const sta = P.landing(t, arr[k], { H: 6 }); if (!sta) continue; const c2 = k % 4, r2 = Math.floor(k / 4); iso.push(10.5 + c2 * 1.8, 4 + (r2 % 2) * 1.8, sta.dz + Math.floor(r2 / 2) * .5); P.coinStack(iso, { n: 2, c: col, seed: k }); iso.pop(); } };
        anchor = [6, 11, 4];
      }
    }
    return {
      board: { w, d, hue: hue === 'loss' ? 'loss' : (hue === 'hero' ? 'hero' : hue) },
      pad: kind === 'neg' || kind === 'over' ? { x1: 0 } : undefined,   // the ledge / overflow plate hangs off the +x edge
      frame, desat,
      world,
      overlay(g, iso, t) {
        const [ax, ay] = L(iso, ...anchor), dir = side;
        K.figureColumn(g, iso, t, { anchor: [ax, ay], dir, x: dir > 0 ? Math.max(ax + 110, 1060) : Math.min(ax - 110, 860), tNum, value: val, label: lab, source: s.source, stamp: tag, ns: clamp(Math.floor(118 * 640 / Math.max(1, U.measure(val, 118, 400, 1))), 64, 128) });
      },
    };
  };

  // ------------------------------------------------------------ quote -> faceless speaker, iso speech block, quote card
  R.quote = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), q = s.quote || { text: s.prompt || '', who: '' }, v = cnt.quote++;
    const qt = String(q.text).replace(/^["“]|["”]$/g, ''), who = String(q.who || ''), f = U.fit('“' + qt + '”', 1040, 5, 46, 30, 400);
    const span = Math.max(.6, Math.min((t1 - t0) - 1, f.lines.length * .55)), tl = f.lines.map((_, k) => t0 + .3 + span * k / f.lines.length);
    ev(t0 + .2, 'paper', { gain: .6 }); ev(t0 + .3, 'block', { gain: .5 });
    const w = 18, d = 12, side = v % 2 ? -1 : 1, QS = 1.35;
    return {
      board: { w, d, hue: 'model' }, frame: { x: w / 2, y: d / 2, z: 3, k: 27, sy: -150 },
      world(iso, t) {
        iso.push(9 * (1 - QS), 6 * (1 - QS), 0, 0, QS); qw(iso, t); iso.pop();
        // audience: a few faceless figures facing the speaker (scenery, no likeness)
        [[2.2, 10.6], [3.6, 11.2], [1.4, 8.6]].forEach(([x, y], k) => { const st = P.landing(t, t0 + .5 + k * .12, { H: 2 }); if (st) P.figure(iso, x, y, st.dz, { h: 2, body: ['#7E8796', '#9AA1AE', HUE.stone][k], t: t + k, face: 1, arm: .25 + (k === 1 ? Math.max(0, Math.sin(t * 2.2)) * .4 : 0) }); });
      },
      overlay(g, iso, t) { iso.push(9 * (1 - QS), 6 * (1 - QS), 0, 0, QS); const an = L(iso, 11.5, 6.2, 4.8); iso.pop(); qo(g, iso, t, an); },
    };
    function qw(iso, t) {
        P.put(iso, t, t0 + .3, 5, 7, 0, I => { I.box(-1.6, -1.6, 0, 3.2, 3.2, .8, T3(pale('model', .3))); P.figure(I, 0, 0, .8, { h: 3.2, body: HUE.stone, arm: 2.4 + Math.sin(t * 2) * .1, t }); });
        P.put(iso, t, t0 + .45, 11.5, 6, 0, I => { I.box(-3.2, -.25, 1.2, 6.4, .5, 3.6, T3(PAPER), { decal: J => { for (let k = 0; k < 4; k++) P.quad(J, [[-2.6, .26, 4.2 - k * .7], [2.6 - (k === 3 ? 2 : 0), .26, 4.2 - k * .7], [2.6 - (k === 3 ? 2 : 0), .26, 4.42 - k * .7], [-2.6, .26, 4.42 - k * .7]], k < Math.round(4 * seg(t, t0 + .5, t0 + .5 + span)) ? pale('model', .2) : '#D6D8DE'); } }); I.prism([[-2.2, -.25], [-1.2, -.25], [-1.2, .25], [-2.2, .25]], .4, .8, T3(PAPER)); });
    }
    function qo(g, iso, t, an) {
        const lh = f.size * 1.32, cw = Math.max(...f.lines.map(Ln => U.measure(Ln, f.size, 400))) + 80, ch = f.lines.length * lh + 110, x = (1920 - cw) / 2, y = 120;
        U.card(g, x, y, cw, ch, seg(t, t0 + .25, t0 + .6));
        f.lines.forEach((Ln, k) => U.wipeText(g, Ln, x + 40, y + 34 + f.size + k * lh, seg(t, tl[k], tl[k] + .55), { size: f.size, weight: 400, halo: false, id: 'q:' + Ln }));
        const wf = U.fit('— ' + who.toUpperCase(), cw - 80, 2, 24, 22, 600, 2);
        wf.lines.forEach((Ln, k) => U.wipeText(g, Ln, x + 40, y + ch - 30 - (wf.lines.length - 1 - k) * 30, seg(t, tl[tl.length - 1] + .3, tl[tl.length - 1] + .8), { size: wf.size, weight: 600, track: 2, halo: false, id: 'who:' + Ln }));
        const [ax, ay] = an; U.leader(g, ax, ay, ax, y + ch, seg(t, t0 + .4, t0 + .8));
        let yy = y + ch + 14; const tag = attrib(who + ' ' + (s.source || ''));
        if (s.source) { U.srcChip(g, x, yy, s.source, seg(t, tl[tl.length - 1] + .5, tl[tl.length - 1] + .9)); }
        if (tag) U.stamp(g, x + cw, y - 18, tag, seg(t, t0 + .6, t0 + 1), { align: 'right' });
    }
  };

  // ------------------------------------------------------------ map -> stylised iso map board with stations and a route
  R.map = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), parts = String(s.prompt || '').split(/\s*(?:->|→)\s*/).filter(Boolean);
    let nodes = parts, edges = [];
    if (parts.length >= 3 && parts.length % 2 === 1 && parts.filter((_, k) => k % 2 === 1).every(x => /^[a-z]/.test(x))) { nodes = parts.filter((_, k) => k % 2 === 0); edges = parts.filter((_, k) => k % 2 === 1); }
    const n = nodes.length, w = 26, d = 20;
    const pos = nodes.map((_, k) => { const u = n === 1 ? .5 : k / (n - 1); return [lerp(4, w - 4, u) + (k % 2 ? 1.5 : -1), lerp(d - 4, 4, u) + (k % 2 ? 2 : -1.5)]; });
    const tn = nodes.map((_, k) => lerp(t0 + .3, Math.max(t0 + .8, t1 - 1), n > 1 ? k / (n - 1) : 0));
    tn.forEach((x, k) => { ev(x, 'block', { gain: .7 }); if (k) ev(x - .5, 'pen', { d: .45 }); });
    const kinds = nodes.map(nodeKind);
    const land = [[[1, 1], [11, .5], [14, 6], [9, 11], [2, 9]], [[13, 9], [24, 8], [25, 18], [16, 19], [12, 15]], [[15, 1], [24, 1.5], [22, 6], [16, 6]]];
    return {
      board: { w, d, hue: 'compute', name: 'ROUTE' }, frame: { x: w / 2, y: d / 2, z: 1, k: kFit(w, d, 1000), sy: 40 },
      world(iso, t) {
        land.forEach((pl, q) => iso.prism(pl, 0, .35 + q * .05, tri('#D8E2C9', .25, .2), { bias: -500 }));
        nodes.forEach((nd, k) => P.put(iso, t, tn[k], pos[k][0], pos[k][1], .4, I => K.station(I, kinds[k], t, { seed: k })));
        for (let k = 1; k < n; k++) {
          const a = seg(t, tn[k] - .55, tn[k] - .05); if (a <= 0) continue;
          const pts = [[pos[k - 1][0], pos[k - 1][1], .45], [(pos[k - 1][0] + pos[k][0]) / 2, pos[k - 1][1], .45], [(pos[k - 1][0] + pos[k][0]) / 2, pos[k][1], .45], [pos[k][0], pos[k][1], .45]];
          P.route(iso, pts, a, { off: -t * 25, lw: 2.6 });
          const ta = seg(t, tn[k] - .5, tn[k]); if (ta > 0 && ta < 1) { const { p } = P.polyAt(pts, eio(ta)); P.coin(iso, p[0], p[1], .5, { s: .6 }); }
        }
      },
      overlay(g, iso, t) {
        nodes.forEach((nd, k) => { const [ax, ay] = L(iso, pos[k][0], pos[k][1], 3.4); U.pinAt(g, ax, ay, { a: seg(t, tn[k] + .05, tn[k] + .6), up: k % 2 ? 140 : 90, dir: ax > 1300 ? -1 : 1, lines: [nd.toUpperCase()], ts: 26 }); });
        edges.forEach((e, k) => { const [mx, my] = L(iso, (pos[k][0] + pos[k + 1][0]) / 2, (pos[k][1] + pos[k + 1][1]) / 2, .5); U.wipeText(g, e, mx, my + 44, seg(t, tn[k + 1] - .35, tn[k + 1] + .15), { size: 25, weight: 500, align: 'center', id: 'edge:' + e }); });
        if (s.source) U.srcChip(g, 110, 840, s.source, seg(t, t1 - 1.2, t1 - .8));
        U.text(g, 'NOT TO SCALE', 1810, 860, { size: 22, weight: 600, track: 4, align: 'right', id: 'nts' });
      },
    };
  };

  // ------------------------------------------------------------ chart + stock (separate modules)
  Object.assign(R, makeCharts(K));
  const tabs = makeTableaux(K);
  K.pickTableau = tabs.pick; K.TABLEAUX = tabs.TABLEAUX;
  R.stock = (i, s) => {
    const t0 = t0s(i), t1 = t1s(i), tb = tabs.pick(String(s.prompt || '') + ' || ' + s.text, i);
    const b = early(beats(i, 4, { b: t1 - .4 }), t0), ctx = { t0, t1, b, i, K, s };
    tb.events && tb.events(ctx);
    const head = tabs.salient(s.text), w = tb.w || 18, d = tb.d || 18, sc = tb.s || 1.4;
    return {
      board: { w, d, hue: tb.hue || 'stone' }, frame: { x: w / 2, y: d / 2, z: tb.fz ?? 3, k: kFit(w, d, tb.fill || 960), sy: 30, ...(tb.frame || {}) },
      desat: tb.desat ? (t => tb.desat(t, ctx)) : null,
      world(iso, t) { iso.push(w / 2 * (1 - sc), d / 2 * (1 - sc), 0, 0, sc); tb.draw(iso, t, ctx); iso.pop(); },
      overlay(g, iso, t) {
        iso.push(w / 2 * (1 - sc), d / 2 * (1 - sc), 0, 0, sc); tb.overlay && tb.overlay(g, iso, t, ctx);
        const lab = head || tb.label; if (!lab || !tb.anchor) { iso.pop(); return; }
        const [ax, ay] = L(iso, ...tb.anchor); iso.pop();
        U.pinAt(g, ax, ay, { a: seg(t, b[1] + .05, b[1] + .6), up: clamp(ay - 230, 70, 170), dir: dirFor(ax), lines: U.wrap(lab, 24, 420, 600, 3).slice(0, 2), ts: 24 });
      },
    };
  };
  return R;
}

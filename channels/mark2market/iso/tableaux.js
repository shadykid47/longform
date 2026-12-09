// Stock scenes (the script asked for footage; there is none) become iso prop tableaux on an 18 x 18 board, chosen by keywords
// in the prompt (then the narration). Each tableau: { hero, hue, label, anchor:[x,y,z], draw(iso,t,ctx), events?(ctx), overlay?, desat? }.
// ctx = { t0, t1, b:[4 beat times], i, K }. Builds land on ctx.b (b[0] = arrival). No hero prop more than twice per chapter.
export function makeTableaux(K) {
  const { P, U, HUE, T3, pale, dark, INK, PAPER, clamp, lerp, seg, ss, eo, eio, back, hash, TAU, tri, mix, hex, cutLine, ev, accel } = K;
  const land = (iso, t, tl, x, y, z, fn, o) => P.put(iso, t, tl, x, y, z, fn, o);

  const TB = {
    // ---------------------------------------------------------------- compute
    dc_cut: { hero: 'dataHall', hue: 'compute', label: 'DATA CENTRE', anchor: [9, 9, 3.6],
      events: c => { ev(c.b[0], 'thud', { gain: .6 }); ev(c.b[1], 'cut'); ev(c.b[1] + .3, 'servo', { d: .4 }); ev(c.b[0], 'hum', { d: c.t1 - c.b[0] }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => P.dataHall(I, { w: 11, d: 8, t, cut: seg(t, c.b[1] + .3, c.b[1] + .7) })); P.figure(iso, 15.5, 14, 0, { h: 2.2, body: HUE.compute, t, walk: true }); for (let k = 0; k < 3; k++) land(iso, t, c.b[2] + k * .12, 3 + k * 1.6, 15.5, 0, I => P.crate(I, { s: 1.2, c: '#B9C2D0' })); },
      overlay(g, iso, t, c) { const a = seg(t, c.b[1], c.b[1] + .3); if (a > 0 && t < c.b[1] + .8) cutLine(g, [[3.5, 13, 1.2], [14.5, 13, 1.2], [14.5, 5, 1.2]].map(p => iso.L(...p)), a); } },
    rack_rows: { hero: 'rack', hue: 'compute', label: 'SERVER RACKS', anchor: [12.4, 5.5, 3.6],
      events: c => { for (let k = 0; k < 8; k += 2) ev(accel(8, c.b[0], c.b[2])[k], 'block', { gain: .5 }); ev(c.b[0], 'hum', { d: c.t1 - c.b[0] }); },
      draw(iso, t, c) { const arr = accel(8, c.b[0], c.b[2], .6); for (let k = 0; k < 8; k++) { const r = Math.floor(k / 4), q = k % 4; land(iso, t, arr[k], 4 + q * 2.6, 6 + r * 5, 0, I => P.rack(I, { h: 3.6, t, seed: k })); } iso.line3([[3, 8.4, 3.9], [14.5, 8.4, 3.9]], dark('compute', .2), 3, { a: seg(t, c.b[2], c.b[2] + .4) }); P.figure(iso, lerp(2, 15, (t - c.t0) / Math.max(1, c.t1 - c.t0)), 9, 0, { h: 2.2, body: HUE.stone, t, walk: true }); } },
    cloud_racks: { hero: 'cloud', hue: 'compute', label: 'THE CLOUD', anchor: [9, 9, 11],
      events: c => { ev(c.b[1], 'pop'); ev(c.b[2], 'pen', { d: .5 }); },
      draw(iso, t, c) { for (let k = 0; k < 3; k++) land(iso, t, c.b[0] + k * .15, 5 + k * 4, 12 - k * 4, 0, I => P.rack(I, { h: 3.4, t, seed: k + 2 })); const ca = back(seg(t, c.b[1], c.b[1] + .45), 1.6); if (ca > 0) { iso.push(9, 9, 9.5, 0, ca); P.cloud(iso, { s: 1.5 }); iso.pop(); } const la = seg(t, c.b[2], c.b[2] + .5); for (let k = 0; k < 3; k++) { if (la > 0) iso.line3(P.polyAt([[5 + k * 4, 12 - k * 4, 3.5], [9, 9, 8.2]], la).pts, INK, 1.6, { dash: [4, 4], off: -t * 30 }); const u = ((t - c.b[2]) * .8 + k / 3) % 1; if (t > c.b[2] + .5) P.token(iso, lerp(5 + k * 4, 9, u), lerp(12 - k * 4, 9, u), lerp(3.6, 8, u), { s: .45, c: HUE.model }); } } },
    power: { hero: 'powerPlant', hue: 'compute', label: 'POWER', anchor: [5.5, 6.5, 4.8],
      events: c => { ev(c.b[0], 'thud', { gain: .5 }); ev(c.b[1], 'pen', { d: .5 }); ev(c.b[2], 'hum', { d: c.t1 - c.b[2] }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 6, 6, 0, I => P.powerPlant(I, { t })); land(iso, t, c.b[2], 13, 12.5, 0, I => P.dataHall(I, { w: 6, d: 4.5, h: 2, t })); for (let k = 0; k < 3; k++) land(iso, t, c.b[1] + k * .1, 7.5 + k * 1.8, 9.5 + k * 1.1, 0, I => { I.box(-.1, -.1, 0, .2, .2, 4, T3('#7B808C')); I.box(-.7, -.08, 3.6, 1.4, .16, .14, T3('#7B808C')); }); const la = seg(t, c.b[1] + .3, c.b[1] + .8); if (la > 0) iso.line3(P.polyAt([[8, 8, 3.7], [7.5, 9.5, 3.7], [9.3, 10.6, 3.7], [11.1, 11.7, 3.7], [12, 11.2, 2]], la).pts, INK, 1.6); } },
    // ---------------------------------------------------------------- chips
    chip_big: { hero: 'chip', hue: 'compute', label: 'CHIPS', anchor: [8, 8, 1.6],
      events: c => { ev(c.b[0], 'clink', { gain: .7 }); for (let k = 0; k < 4; k++) ev(c.b[1] + k * .17 + .3, 'slide', { gain: .6 }); },
      draw(iso, t, c) { iso.keep = true; land(iso, t, c.b[0], 8, 8, 0, I => P.chip(I, { s: 7, c: HUE.compute })); iso.keep = false; for (let k = 0; k < 4; k++) { const t0 = c.b[1] + k * .17, f = eio(seg(t, t0, t0 + .4)); if (t < t0) continue; land(iso, t, null, lerp(10.5, 14.2, f), 3.5 + k * 3.2, Math.sin(f * Math.PI) * .6, I => P.chip(I, { s: 2.2, c: HUE.compute })); } },
      desat: (t, c) => .55 * seg(t, c.b[2], c.b[2] + .4) * (1 - seg(t, c.t1 - .5, c.t1)) },
    wafer: { hero: 'wafer', hue: 'compute', label: 'SILICON WAFER', anchor: [9, 9, .5],
      events: c => { ev(c.b[0], 'clink', { gain: .5 }); for (let k = 0; k < 5; k++) ev(c.b[1] + k * .15, 'plink', { p: 1 + k * .1, gain: .5 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => P.wafer(I, { r: 6.5, lit: Math.floor(60 * clamp((t - c.b[1]) / Math.max(.6, c.b[3] - c.b[1]))) })); for (let k = 0; k < 3; k++) land(iso, t, c.b[2] + k * .15, 15.5, 4 + k * 2.4, 0, I => P.chip(I, { s: 1.8 })); } },
    fab: { hero: 'factory', hue: 'compute', label: 'CHIP FACTORY', anchor: [6, 6, 4],
      events: c => { ev(c.b[0], 'thud', { gain: .6 }); ev(c.b[1], 'servo', { d: .6 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 6, 6, 0, I => P.factory(I, { t })); iso.box(9, 11, 0, 8, 1.6, .5, T3('#7B808C')); for (let k = 0; k < 4; k++) { const u = ((t - c.b[1]) * .35 + k / 4) % 1; if (t > c.b[1]) iso.push(lerp(9.6, 16.4, u), 11.8, .5), P.chip(iso, { s: 1.2 }), iso.pop(); } } },
    // ---------------------------------------------------------------- code / developers
    desk_dev: { hero: 'desk', hue: 'model', label: null, anchor: [8, 9, 3.2],
      events: c => { ev(c.b[0], 'block', { gain: .6 }); for (let k = 0; k < 5; k++) ev(c.b[1] + k * .12, 'tick', { f: 2400, gain: .3 }); ev(c.b[2], 'pen', { d: .5 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 8, 9, 0, I => P.desk(I, { lines: seg(t, c.b[1], c.b[1] + .9) })); P.figure(iso, 8, 11.6, 0, { h: 2.4, body: HUE.stone, arm: 2.0 + (Math.floor(t * 8) % 2) * .15, t, face: 1 }); land(iso, t, c.b[2] - .2, 14.5, 4, 0, I => P.rack(I, { h: 3, t, seed: 4 })); const la = seg(t, c.b[2], c.b[2] + .5); if (la > 0) { iso.line3(P.polyAt([[9.5, 8, 2.4], [14.5, 8, 2.4], [14.5, 4.6, 2.4]], la).pts, INK, 1.8, { dash: [5, 5], off: -t * 30 }); } if (t > c.b[2] + .5) for (let k = 0; k < 3; k++) { const u = ((t - c.b[2]) * .7 + k / 3) % 1; const { p } = P.polyAt([[9.5, 8, 2.4], [14.5, 8, 2.4], [14.5, 4.6, 2.4]], u); P.token(iso, p[0], p[1], p[2], { s: .4, c: HUE.model }); } } },
    screens: { hero: 'monitor', hue: 'model', label: null, anchor: [9, 9, 3.6],
      events: c => { for (let k = 0; k < 3; k++) ev(c.b[k], 'block', { gain: .5 }); },
      draw(iso, t, c) { for (let k = 0; k < 3; k++) land(iso, t, c.b[k], 4.5 + k * 4.5, 13.5 - k * 4.5, 0, I => P.monitor(I, { f: seg(t, c.b[k] + .2, c.b[k] + 1), seed: k + 3, c: k === 1 ? HUE.hero : HUE.kept, up: k === 2 ? -1 : 1 })); P.figure(iso, 9, 15, 0, { h: 2.3, body: HUE.stone, t, face: -1 }); } },
    laptop_tokens: { hero: 'laptop', hue: 'model', label: 'TOKENS', anchor: [13.5, 4.5, 2],
      events: c => { ev(c.b[0], 'block', { gain: .5 }); ev(c.b[1], 'pen', { d: .5 }); for (let k = 0; k < 6; k++) ev(c.b[2] + k * .2, 'coin', { gain: .3, p: 1 + k * .05 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 5, 12, 0, I => { I.push(0, 0, 0, 0, 1.3); P.laptop(I, { lines: seg(t, c.b[0] + .2, c.b[1]) }); I.pop(); }); land(iso, t, c.b[1], 13.5, 4.5, 0, I => P.neural(I, { layers: 2 })); const rt = [[7.5, 11, .3], [13, 11, .3], [13, 7.5, .3]], la = seg(t, c.b[1], c.b[1] + .5); if (la > 0) P.route(iso, rt, la, { off: -t * 30 }); const n = Math.floor(clamp((t - c.b[2]) / .2, 0, 8)); for (let k = 0; k < n; k++) { const u = clamp((t - c.b[2] - k * .2) / .8); if (u < 1) { const { p } = P.polyAt(rt, eio(u)); P.token(iso, p[0], p[1], p[2], { s: .5 }); } } for (let k = 0; k < Math.min(6, n); k++) { iso.push(8 + (k % 3) * 1.8, 15 + Math.floor(k / 3) * 1.8, 0); P.coinStack(iso, { n: 2, c: HUE.cost, seed: k }); iso.pop(); } } },
    // ---------------------------------------------------------------- apps / phones
    phone_tiles: { hero: 'phone', hue: 'model', label: 'THE APP', anchor: [9, 9, 5.5],
      events: c => { ev(c.b[0], 'block', { gain: .6 }); for (let k = 0; k < 9; k += 2) ev(c.b[1] + k * .09, 'pop', { gain: .4 }); for (let k = 0; k < 3; k++) ev(c.b[2] + k * .2, 'plink', { p: 1.2 + k * .1, gain: .4 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => { I.push(0, 0, 0, 0, 1.5); P.phone(I, { tiles: seg(t, c.b[1], c.b[1] + .9) }); I.pop(); }); for (let k = 0; k < 3; k++) { const tb = c.b[2] + k * .2; if (t < tb) continue; const z = 3 + k * 1.6 + Math.min(1.2, (t - tb) * .4); land(iso, t, null, 12.5 + k * .8, 6 - k * .4, z, I => P.bubble(I, { w: 2.2 - k * .2, c: k === 1 ? pale('model', .5) : PAPER })); } } },
    phones_crowd: { hero: 'figureCrowd', hue: 'model', label: 'USERS', anchor: [9, 9, 2.6],
      events: c => { const a = accel(14, c.b[0], c.b[2], .55); for (let k = 0; k < 14; k += 3) ev(a[k], 'tick', { gain: .4, f: 1600 + k * 40 }); },
      draw(iso, t, c) { const a = accel(14, c.b[0], c.b[2], .55); for (let k = 0; k < 14; k++) { const st = P.landing(t, a[k], { H: 3, fall: .2 }); if (!st) continue; const r = Math.floor(k / 5), q = k % 5; P.figure(iso, 3.5 + q * 2.8 + (r % 2) * 1.2, 4 + r * 4.5, st.dz, { h: 2.3, body: k % 6 === 2 ? HUE.model : [HUE.stone, '#7E8796', '#9AA1AE'][k % 3], arm: 2.6, t: t + k * .2, face: k % 2 ? 1 : -1, tool: (g, ex, ey, h) => { g.fillStyle = '#3A3F4A'; g.fillRect(ex - .05 * h, ey - .14 * h, .1 * h, .18 * h); g.fillStyle = '#F3F1FA'; g.fillRect(ex - .035 * h, ey - .12 * h, .07 * h, .13 * h); } }); } } },
    // ---------------------------------------------------------------- money
    coins: { hero: 'coinStack', hue: 'kept', label: null, anchor: [10.5, 7.5, 3.4],
      events: c => { const a = accel(30, c.b[0], c.b[2], .55); for (let k = 0; k < 30; k += 3) ev(a[k], 'coin', { gain: .4, p: 1 + (k % 7) * .04 }); },
      draw(iso, t, c) { const a = accel(30, c.b[0], c.b[2], .55), st = [[5, 12, 6], [7.8, 9.5, 9], [10.5, 7.5, 12], [5, 7, 3]]; let k = 0; st.forEach(([x, y, n], q) => { let m = 0; for (let j = 0; j < n; j++, k++) if (t >= a[k]) m++; if (m) { iso.push(x, y, 0); P.coinStack(iso, { n, f: m / n, seed: q }); iso.pop(); } }); land(iso, t, c.b[3] - .3, 13.5, 13, 0, I => P.cashBrick(I)); } },
    bank: { hero: 'bank', hue: 'kept', label: 'BANK', anchor: [9, 7, 4.4],
      events: c => { ev(c.b[0], 'thud', { gain: .6 }); for (let k = 0; k < 4; k++) ev(c.b[1] + k * .3 + .4, 'coin', { gain: .4 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 7, 0, I => { I.push(0, 0, 0, 0, 1.3); P.bank(I, {}); I.pop(); }); const rt = [[3, 15, .1], [9, 15, .1], [9, 10, .1]]; const la = seg(t, c.b[1], c.b[1] + .4); if (la > 0) P.route(iso, rt, la, { off: -t * 25 }); for (let k = 0; k < 4; k++) { const u = seg(t, c.b[1] + k * .3, c.b[1] + k * .3 + .5); if (u > 0 && u < 1) { const { p } = P.polyAt(rt, eio(u)); P.coin(iso, p[0], p[1], .2, { s: .6 }); } } } },
    money_route: { hero: 'route', hue: 'kept', label: null, anchor: [14, 5, 4.5],
      events: c => { ev(c.b[0], 'block', { gain: .5 }); ev(c.b[1], 'pen', { d: .6 }); for (let k = 0; k < 5; k++) ev(c.b[2] + k * .22 + .5, 'coin', { gain: .35 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 4.5, 13, 0, I => P.house(I, {})); land(iso, t, c.b[0] + .2, 14, 5, 0, I => P.tower(I, { w: 3, d: 3, h: 5, c: 'model', seed: 2 })); const rt = [[6, 13, .1], [10, 13, .1], [10, 5.5, .1], [12, 5.5, .1]], la = seg(t, c.b[1], c.b[1] + .5); if (la > 0) P.route(iso, rt, la, { off: -t * 25 }); for (let k = 0; k < 5; k++) { const u = seg(t, c.b[2] + k * .22, c.b[2] + k * .22 + .7); if (u > 0 && u < 1) { const { p } = P.polyAt(rt, eio(u)); P.coin(iso, p[0], p[1], .15, { s: .55 }); } } } },
    vault: { hero: 'vault', hue: 'kept', label: null, anchor: [7, 9, 4.2],
      events: c => { ev(c.b[0], 'thud', { gain: .7 }); for (let k = 0; k < 6; k++) ev(c.b[1] + k * .1, 'coin', { gain: .35 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 7, 9, 0, I => P.vault(I, { s: 4.2 })); for (let k = 0; k < 6; k++) land(iso, t, c.b[1] + k * .1, 12 + (k % 3) * 1.8, 6 + Math.floor(k / 3) * 2, 0, I => P.coinStack(I, { n: 3 + k % 3, seed: k })); } },
    // ---------------------------------------------------------------- markets
    ticker: { hero: 'monitorWall', hue: 'kept', label: 'MARKETS', anchor: [9, 6, 6.5],
      events: c => { ev(c.b[0], 'block', { gain: .5 }); ev(c.b[1], 'pen', { d: .6 }); ev(c.b[2], 'tick', { f: 2200 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 6, 0, I => { I.box(-6, -.4, 0, 12, .8, .6, T3('#7B808C')); for (let k = 0; k < 3; k++) { I.push(-4 + k * 4, 0, 0); P.monitor(I, { w: 3.6, h: 2.4, z0: .6, f: seg(t, c.b[1] + k * .15, c.b[1] + .8 + k * .15), seed: k + 9, c: k === 1 ? HUE.loss : HUE.kept, up: k === 1 ? -1 : 1 }); I.pop(); } }); const sa = seg(t, c.b[2], c.b[2] + .4); if (sa > 0) iso.box(3, 9, 4.2, 12 * sa, .3, .6, T3('cost'), { decal: I => { for (let k = 0; k < 8; k++) P.quad(I, [[3.3 + k * 1.45 - ((t * 2) % 1.45), 9.31, 4.35], [3.9 + k * 1.45 - ((t * 2) % 1.45), 9.31, 4.35], [3.9 + k * 1.45 - ((t * 2) % 1.45), 9.31, 4.65], [3.3 + k * 1.45 - ((t * 2) % 1.45), 9.31, 4.65]], k % 3 ? HUE.kept : HUE.loss); } }); } },
    trading: { hero: 'tradingDesk', hue: 'kept', label: 'TRADING FLOOR', anchor: [6, 6, 3],
      events: c => { for (let k = 0; k < 4; k++) ev(c.b[0] + k * .15, 'block', { gain: .4 }); ev(c.b[2], 'tick', { f: 2000 }); },
      draw(iso, t, c) { for (let k = 0; k < 4; k++) { const x = 5 + (k % 2) * 7, y = 6 + Math.floor(k / 2) * 6.5; land(iso, t, c.b[0] + k * .15, x, y, 0, I => { I.box(-2, -1, 0, 4, 2, 1.1, T3('#C9A982')); I.push(0, -.3, 1.1, 0, .5); P.monitor(I, { z0: .2, seed: k, f: seg(t, c.b[1], c.b[1] + 1), c: k % 2 ? HUE.loss : HUE.kept, up: k % 2 ? -1 : 1 }); I.pop(); }); P.figure(iso, x + .5, y + 2, 0, { h: 2.2, body: [HUE.stone, '#7E8796'][k % 2], t: t + k, arm: 2.2 + Math.sin(t * 6 + k) * .2, face: -1 }); } } },
    // ---------------------------------------------------------------- people / offices
    office: { hero: 'tower', hue: 'stone', label: null, anchor: [7, 7, 9],
      events: c => { ev(c.b[0], 'thud', { gain: .5 }); ev(c.b[1], 'block', { gain: .4 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 7, 7, 0, I => P.tower(I, { w: 4, d: 4, h: 9, seed: 3 })); land(iso, t, c.b[1], 12.5, 5, 0, I => P.tower(I, { w: 3, d: 3, h: 5.5, seed: 8, c: 'model' })); land(iso, t, c.b[1] + .2, 13, 12.5, 0, I => P.tree(I, { s: 1.2 })); for (let k = 0; k < 3; k++) { const u = ((t - c.t0) * .12 + k / 3) % 1; P.figure(iso, lerp(16, 9.5, u), 13.8 - k * .9, 0, { h: 2.1, body: [HUE.stone, '#7E8796', HUE.model][k], t: t + k, walk: true, face: -1 }); } } },
    team: { hero: 'teamTable', hue: 'stone', label: null, anchor: [9, 9, 2.4],
      events: c => { ev(c.b[0], 'block', { gain: .6 }); for (let k = 0; k < 4; k++) ev(c.b[1] + k * .15, 'tick', { gain: .4, f: 1500 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => { I.box(-4, -2, 1.2, 8, 4, .2, T3('#C9A982')); for (const [x, y] of [[-3.8, -1.8], [3.6, -1.8], [-3.8, 1.6], [3.6, 1.6]]) I.box(x, y, 0, .2, .2, 1.2, T3('#8E7458')); I.push(-1.5, 0, 1.4, 0, .5); P.laptop(I, {}); I.pop(); I.push(2, .3, 1.4, 0, .5); P.laptop(I, { lines: .5 }); I.pop(); }); [[5, 13, 1], [8, 13.4, 1], [11, 13.2, -1], [13.5, 9.5, -1]].forEach(([x, y, f], k) => { const st = P.landing(t, c.b[1] + k * .15, { H: 2 }); if (st) P.figure(iso, x, y, st.dz, { h: 2.4, body: k === 1 ? HUE.hero : [HUE.stone, '#7E8796', '#9AA1AE'][k % 3], t: t + k, arm: 1.6 + Math.sin(t * 3 + k) * .3, face: f }); }); } },
    crowd: { hero: 'figureCrowd', hue: 'stone', label: null, anchor: [9, 9, 2.6],
      events: c => { const a = accel(18, c.b[0], c.b[2], .5); for (let k = 0; k < 18; k += 3) ev(a[k], 'tick', { gain: .35, f: 1400 + k * 30 }); },
      draw(iso, t, c) { const a = accel(18, c.b[0], c.b[2], .5); for (let k = 0; k < 18; k++) { const st = P.landing(t, a[k], { H: 3, fall: .2 }); if (!st) continue; const r = Math.floor(k / 6), q = k % 6; P.figure(iso, 3 + q * 2.4 + (r % 2), 4 + r * 4.5, st.dz, { h: 2.2, body: [HUE.stone, '#7E8796', '#9AA1AE', '#B8BDC6'][k % 4], t: t + k * .3, face: k % 2 ? 1 : -1, walk: k % 3 === 0 }); } } },
    // ---------------------------------------------------------------- time
    hourglass: { hero: 'hourglass', hue: 'hero', label: null, anchor: [9, 9, 5],
      events: c => { ev(c.b[0], 'block', { gain: .6 }); ev(c.b[1], 'tick', { f: 1200 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => { I.push(0, 0, 0, 0, 1.2); P.hourglass(I, { f: clamp((t - c.b[0]) / Math.max(2, c.t1 - c.b[0] + 1)) }); I.pop(); }); for (let k = 0; k < 3; k++) land(iso, t, c.b[1] + k * .2, 14, 5 + k * 2.2, 0, I => P.coinStack(I, { n: 3 - k, seed: k })); } },
    clock: { hero: 'clock', hue: 'hero', label: null, anchor: [6, 9, 5.4],
      events: c => { ev(c.b[0], 'block', { gain: .5 }); for (let k = 0; k < 4; k++) ev(c.b[1] + k * .5, 'tick', { f: 1300, gain: .4 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 6, 9, 0, I => P.clock(I, { t: t * 4 })); land(iso, t, c.b[1], 12.5, 9, 0, I => P.calendar(I, { lit: Math.floor(clamp((t - c.b[1]) / 1.5) * 9) })); } },
    // ---------------------------------------------------------------- growth / structure
    blocks: { hero: 'blocks', hue: 'model', label: null, anchor: [9, 9, 4],
      events: c => { for (let k = 0; k < 6; k++) ev(c.b[0] + k * .14, 'block', { gain: .45, p: 1 + k * .05 }); },
      draw(iso, t, c) { iso.push(9, 9, 0, 0, 1.5); P.blocks(iso, { t, t0: c.b[0], n: 6 }); iso.pop(); } },
    rocket: { hero: 'rocket', hue: 'hero', label: null, anchor: [9, 9, 7],
      events: c => { ev(c.b[0], 'thud', { gain: .6 }); ev(c.b[2], 'whoosh', { gain: .7, d: 1 }); },
      draw(iso, t, c) { const lift = Math.pow(Math.max(0, t - c.b[2]), 2) * .8; land(iso, t, c.b[0], 9, 9, 0, I => P.rocket(I, { lift })); if (t > c.b[2]) for (let k = 0; k < 5; k++) { const u = ((t - c.b[2]) * 1.2 + k / 5) % 1; iso.sphere(9 + (hash(k) - .5) * 3 * u, 9 + (hash(k + 3) - .5) * 3 * u, .4 + u * .6, .6 + u * 1.2, tri('#F1F1EC', .3, .1), { hi: false }); } } },
    // ---------------------------------------------------------------- roads / choices
    toll: { hero: 'tollBooth', hue: 'cost', label: null, anchor: [8, 8, 3.3],
      events: c => { ev(c.b[0], 'block', { gain: .6 }); ev(c.b[1], 'coin', { gain: .6 }); ev(c.b[1] + .2, 'servo', { d: .4, up: 1 }); },
      draw(iso, t, c) { iso.box(2, 9.5, 0, 14, 3.6, .05, T3('#9AA1AE')); land(iso, t, c.b[0], 8, 8, 0, I => P.tollBooth(I, { arm: seg(t, c.b[1] + .2, c.b[1] + .6) - seg(t, c.b[2] + .8, c.b[2] + 1.2) })); const u = seg(t, c.b[2] - .3, c.b[2] + 1.2); land(iso, t, null, lerp(3, 17, eio(u)), 11.3, .05, I => P.truck(I, { c: HUE.compute })); } },
    signpost: { hero: 'signpost', hue: 'hero', label: null, anchor: [9, 9, 5.2],
      events: c => { ev(c.b[0], 'block', { gain: .5 }); for (let k = 0; k < 3; k++) ev(c.b[1] + k * .3, 'pen', { d: .3 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 9, 9, 0, I => P.signpost(I, { n: 3 })); const ends = [[16, 9, 0], [9, 2, 0], [2.5, 15.5, 0]]; ends.forEach((e, k) => { const a = seg(t, c.b[1] + k * .3, c.b[1] + k * .3 + .4); if (a > 0) P.route(iso, [[9, 9, .05], [e[0], e[1], .05]], a, { off: -t * 20 }); }); } },
    trucks: { hero: 'truck', hue: 'compute', label: null, anchor: [9, 9, 2.4],
      events: c => { ev(c.b[0], 'pen', { d: .5 }); ev(c.b[1], 'servo', { d: .6 }); },
      draw(iso, t, c) { const rt = [[2, 14, .05], [9, 14, .05], [9, 4, .05], [16, 4, .05]], la = seg(t, c.b[0], c.b[0] + .5); if (la > 0) P.route(iso, rt, la, { off: -t * 20 }); for (let k = 0; k < 2; k++) { const u = clamp(((t - c.b[0]) * .18 + k * .45 + .08) % 1); if (t > c.b[0]) { const { p } = P.polyAt(rt, u); land(iso, t, null, p[0], p[1], p[2], I => P.truck(I, { c: k ? HUE.kept : HUE.compute }), { rot: 0 }); } } land(iso, t, c.b[1], 15, 14, 0, I => P.factory(I, { t, w: 4.5, d: 3.2 })); } },
    // ---------------------------------------------------------------- gym / print / ai / homes
    barbell: { hero: 'barbell', hue: 'cost', label: null, anchor: [9, 9, 2.8],
      events: c => { ev(c.b[0], 'thud', { gain: .7 }); ev(c.b[1], 'servo', { d: .6, up: 1 }); },
      draw(iso, t, c) { const lift = 1.2 * eio(seg(t, c.b[1], c.b[1] + .7)) - .3 * Math.max(0, Math.sin((t - c.b[1]) * 3)) * seg(t, c.b[1] + .7, c.b[1] + 1); land(iso, t, c.b[0], 9, 9, 0, I => P.barbell(I, { lift })); P.figure(iso, 9, 10.6, 0, { h: 2.8, body: HUE.cost, arm: 3.1, t }); for (let k = 0; k < 4; k++) land(iso, t, c.b[2] + k * .12, 3, 4 + k * 1.2, 0, I => I.cyl(0, 0, 0, .9, .3, T3('cost'), { n: 16 })); } },
    press: { hero: 'press', hue: 'model', label: null, anchor: [6, 7, 3],
      events: c => { ev(c.b[0], 'thud', { gain: .5 }); const a = accel(8, c.b[1], c.b[3], .55); a.forEach(x => ev(x, 'paper', { gain: .3 })); },
      draw(iso, t, c) { land(iso, t, c.b[0], 6, 7, 0, I => P.press(I, { t })); const a = accel(8, c.b[1], c.b[3], .55); let m = 0; a.forEach(x => { if (t >= x) m++; }); if (m) { iso.push(13, 12, 0); P.books(iso, { n: 8, f: m / 8 }); iso.pop(); } } },
    neural: { hero: 'neural', hue: 'model', label: 'AI MODEL', anchor: [9, 9, 5],
      events: c => { for (let k = 0; k < 3; k++) ev(c.b[k], 'block', { gain: .5, p: 1 + k * .1 }); ev(c.b[3], 'plink', { p: 1.4 }); },
      draw(iso, t, c) { let f = 0; for (let k = 0; k < 3; k++) if (t >= c.b[k]) f = (k + 1) / 3; if (f > 0) { iso.push(9, 9, 0, 0, 1.2); P.neural(iso, { layers: 3, f }); iso.pop(); } } },
    homes: { hero: 'house', hue: 'stone', label: null, anchor: [7, 8, 2.8],
      events: c => { for (let k = 0; k < 4; k++) ev(c.b[0] + k * .15, 'block', { gain: .4 }); ev(c.b[2], 'coin', { gain: .5 }); },
      draw(iso, t, c) { [[5, 6], [9, 5], [6, 11], [11, 10]].forEach(([x, y], k) => land(iso, t, c.b[0] + k * .15, x, y, 0, I => P.house(I, { c: k % 2 ? 'stone' : 'model' }))); land(iso, t, c.b[2], 14.5, 14, 0, I => P.coinStack(I, { n: 4 })); land(iso, t, c.b[1], 15, 5, 0, I => P.tree(I, { s: 1.4 })); } },
    factory: { hero: 'factory', hue: 'stone', label: 'FACTORY', anchor: [8, 8, 4],
      events: c => { ev(c.b[0], 'thud', { gain: .6 }); for (let k = 0; k < 4; k++) ev(c.b[1] + k * .15, 'block', { gain: .4 }); },
      draw(iso, t, c) { land(iso, t, c.b[0], 8, 8, 0, I => P.factory(I, { t })); for (let k = 0; k < 4; k++) land(iso, t, c.b[1] + k * .15, 14 + (k % 2) * 1.6, 12 + Math.floor(k / 2) * 1.6, 0, I => P.crate(I, {})); } },
  };
  // secondary props and small life motion for the sparser tableaux (scenery only: no numbers, no extra money unless the
  // tableau is already about money). Drawn after the main build, landing on the later beats so the board keeps filling.
  const PH = (g, ex, ey, h) => { g.fillStyle = '#3A3F4A'; g.fillRect(ex - .05 * h, ey - .14 * h, .1 * h, .18 * h); g.fillStyle = '#F3F1FA'; g.fillRect(ex - .035 * h, ey - .12 * h, .07 * h, .13 * h); };
  const GREYS = [HUE.stone, '#7E8796', '#9AA1AE', '#B8BDC6'];
  const walker = (iso, t, c, pts, k, o = {}) => { if (t < c.b[0]) return; const L = P.polyLen(pts), u = (((t - c.t0) * (o.sp || 1.1)) / L + k * .37) % 1, { p } = P.polyAt(pts, u); const nx = P.polyAt(pts, Math.min(1, u + .02)).p; P.figure(iso, p[0], p[1], p[2], { h: o.h || 2, body: o.body || GREYS[k % 4], t: t + k * .3, walk: true, face: (nx[0] - p[0]) - (nx[1] - p[1]) >= 0 ? 1 : -1, tool: o.tool }); };
  const EXTRA = {
    phone_tiles(iso, t, c) {
      [[4.5, 13.5, 1], [13.5, 13.8, -1], [3.8, 5, 1]].forEach(([x, y, f], k) => { const st = P.landing(t, c.b[1] + k * .18, { H: 2.5, fall: .2 }); if (st) P.figure(iso, x, y, st.dz, { h: 2.2, body: GREYS[k], arm: 2.6, t: t + k, face: f, tool: PH }); });
      land(iso, t, c.b[2], 15, 10.5, 0, I => { I.box(-.6, -.6, 0, 1.2, 1.2, .5, T3('#9AA1AE')); I.box(-.07, -.07, .5, .14, .14, 2.6, T3('#7B808C')); I.sphere(0, 0, 3.2, .2, T3(Math.floor(t * 1.5) % 2 ? '#F4FAFF' : '#59606E'), { hi: false }); });
      const la = seg(t, c.b[2] + .2, c.b[2] + .6); if (la > 0) for (let k = 0; k < 2; k++) { const r = .8 + ((t * .9 + k * .5) % 1) * 2.2; iso.line3(Array.from({ length: 9 }, (_, q) => { const a = -1.9 + q * .3; return [15 + Math.cos(a) * r, 10.5 + Math.sin(a) * r * .02, 3.2 + Math.sin(a) * r * .6]; }), INK, 1.4, { a: la * (1 - ((t * .9 + k * .5) % 1)) * .7 }); }
    },
    hourglass(iso, t, c) {
      land(iso, t, c.b[2], 4.5, 13, 0, I => { I.box(-1.3, -.35, .45, 2.6, .7, .12, T3('#C9A982')); I.box(-1.2, -.3, 0, .15, .6, .45, T3('#7B808C')); I.box(1.05, -.3, 0, .15, .6, .45, T3('#7B808C')); });
      [[3.8, 13.6], [5.2, 13.5]].forEach(([x, y], k) => { const st = P.landing(t, c.b[2] + .2 + k * .15, { H: 2 }); if (st) P.figure(iso, x, y, st.dz + .2, { h: 2, body: GREYS[k + 1], t: t + k, arm: 1.2 + Math.sin(t * 1.3 + k) * .15, face: -1 }); });
      walker(iso, t, c, [[2, 4, 0], [7, 3, 0], [7, 3, 0]], 0, { sp: .7 });
    },
    clock(iso, t, c) { walker(iso, t, c, [[2, 15, 0], [16, 15, 0]], 0, { sp: 1.6 }); walker(iso, t, c, [[16, 3.5, 0], [9, 3.5, 0]], 1, { sp: 1.2 }); },
    bank(iso, t, c) {
      for (let k = 0; k < 3; k++) walker(iso, t, c, [[2.5, 15.5, 0], [6.5, 15.5, 0], [6.5, 11.5, 0]], k, { sp: 1.0 });
      [[3, 4], [15, 4.5]].forEach(([x, y], k) => land(iso, t, c.b[2] + k * .15, x, y, 0, I => { I.box(-.8, -.8, 0, 1.6, 1.6, .25, T3('#B8BDC6')); I.box(-.12, -.12, .25, .24, .24, 2.4, T3('#7B808C')); I.box(-.35, -.35, 2.65, .7, .7, .2, T3(Math.floor(t * 1.4 + k) % 2 ? '#F4FAFF' : '#59606E')); }));
    },
    vault(iso, t, c) { const st = P.landing(t, c.b[2], { H: 2 }); if (st) P.figure(iso, 3.2, 12.5, st.dz, { h: 2.3, body: '#5A5F6B', hat: 'cap', t, face: 1, arm: .25 + Math.max(0, Math.sin(t * 1.7)) * .3 }); land(iso, t, c.b[2] + .2, 3, 5, 0, I => P.crate(I, { s: 1.1, c: '#B9C2D0' })); },
    blocks(iso, t, c) {
      for (let k = 0; k < 2; k++) walker(iso, t, c, [[2.5, 14.5, 0], [6, 14.5, 0], [6, 12, 0]], k, { sp: .8, tool: (g, ex, ey, h) => { g.fillStyle = '#B9C2D0'; g.fillRect(ex - .1 * h, ey - .2 * h, .2 * h, .14 * h); } });
      land(iso, t, c.b[1], 14.5, 13.5, 0, I => { for (let q = 0; q < 3; q++) { I.push((q % 2) * 1.1 - .5, Math.floor(q / 2) * 1.1 - .5, 0); P.crate(I, { s: 1, c: '#C9A060' }); I.pop(); } });
      land(iso, t, c.b[2], 14.5, 4, 0, I => { I.box(-.5, -.5, 0, 1, 1, 6, T3('#9AA1AE')); const sw = Math.sin(t * .6) * .4; I.push(0, 0, 6, sw); I.box(-4.5, -.3, 0, 6, .6, .5, T3('#7B808C')); I.box(-4.2, -.05, -2.2, .1, .1, 2.2, T3('#231A2C')); I.box(-4.6, -.4, -2.6, .8, .8, .4, T3('#B9C2D0')); I.pop(); });
    },
    neural(iso, t, c) {
      [[3.5, 14.5], [14.5, 3.5]].forEach(([x, y], k) => land(iso, t, c.b[1] + k * .2, x, y, 0, I => P.rack(I, { h: 3, t, seed: 11 + k })));
      if (t > c.b[2]) [[3.5, 14.5], [14.5, 3.5]].forEach(([x, y], k) => { const rt = [[x, y, 3], [9, 9, 3.4]], la = seg(t, c.b[2], c.b[2] + .5); iso.line3(P.polyAt(rt, la).pts, INK, 1.4, { dash: [4, 4], off: -t * 30, a: .7 }); if (la >= 1) for (let q = 0; q < 2; q++) { const u = ((t - c.b[2]) * .7 + q * .5 + k * .25) % 1, { p } = P.polyAt(rt, u); P.token(iso, p[0], p[1], p[2], { s: .4, c: HUE.model }); } });
    },
    signpost(iso, t, c) { walker(iso, t, c, [[9, 9.6, .05], [16, 9.6, .05]], 0, { sp: .9 }); walker(iso, t, c, [[9.6, 9, .05], [9.6, 2, .05]], 1, { sp: .7 }); land(iso, t, c.b[2], 4, 4, 0, I => P.tree(I, { s: 1 })); land(iso, t, c.b[2] + .15, 14.5, 14.5, 0, I => P.tree(I, { s: 1.2 })); },
    rocket(iso, t, c) { land(iso, t, c.b[1], 12, 9, 0, I => { I.box(-.6, -.6, 0, 1.2, 1.2, 8, T3('#9AA1AE')); for (let q = 1; q < 6; q++) I.box(-1.8, -.15, q * 1.4, 1.8, .3, .2, T3('#7B808C')); }); walker(iso, t, c, [[3, 14, 0], [7, 14, 0]], 0, { sp: .8 }); },
    chip_big(iso, t, c) { for (let k = 0; k < 2; k++) walker(iso, t, c, [[2, 15.5, 0], [15, 15.5, 0]], k, { sp: 1.2, body: HUE.compute }); },
    wafer(iso, t, c) { land(iso, t, c.b[1], 3, 3.5, 0, I => P.rack(I, { h: 2.6, t, seed: 21 })); walker(iso, t, c, [[2, 15.5, 0], [8, 15.5, 0]], 0, { sp: .8 }); },
    barbell(iso, t, c) { land(iso, t, c.b[2] + .3, 14.5, 13.5, 0, I => { I.box(-1.6, -.4, 0, 3.2, .8, .9, T3('#7B808C')); }); },
    homes(iso, t, c) { walker(iso, t, c, [[2, 15.5, 0], [12, 15.5, 0]], 0, { sp: .8 }); walker(iso, t, c, [[8, 2.5, 0], [8, 15, 0]], 1, { sp: .6 }); },
    power(iso, t, c) { walker(iso, t, c, [[2, 15.5, 0], [10, 15.5, 0]], 0, { sp: .8, body: HUE.compute }); },
    factory(iso, t, c) { const u = ((t - c.b[1]) * .25) % 1; if (t > c.b[1]) land(iso, t, null, lerp(3, 16, eio(u < .5 ? u * 2 : 2 - u * 2)), 15.3, 0, I => P.truck(I, { c: '#9AA1AE' })); },
  };
  for (const [k, v] of Object.entries(TB)) { v.name = k; if (EXTRA[k]) { const d0 = v.draw; v.draw = (iso, t, c) => { d0(iso, t, c); EXTRA[k](iso, t, c); }; } }

  const CATS = [
    [/data cent|server|rack|supercomput|infrastructure|compute|cloud|aisle/i, ['dc_cut', 'rack_rows', 'cloud_racks']],
    [/power|energy|electric|grid|plant/i, ['power']],
    [/chip|gpu|semiconductor|circuit|processor|wafer|silicon/i, ['chip_big', 'wafer', 'fab']],
    [/neural|brain|\bmodel\b|algorithm|ai lab|abstract/i, ['neural']],
    [/code|coding|developer|programmer|editor|laptop|software|engineer|keyboard|hacker/i, ['desk_dev', 'laptop_tokens', 'screens']],
    [/phone|app\b|apps|chatbot|mobile|teen|smartphone|social/i, ['phone_tiles', 'phones_crowd']],
    [/stock|ticker|trading|market|exchange|wall street|chart|graph|screen/i, ['ticker', 'trading', 'screens']],
    [/coin|money|dollar|cash|bank|financ|invest|fund|payment|price|wallet|bill|cost|toll/i, ['coins', 'money_route', 'bank', 'vault']],
    [/toll|highway|road|crossroad|signpost|path|choice|decision|fork/i, ['toll', 'signpost']],
    [/truck|ship|deliver|logistic|warehouse|shipping/i, ['trucks', 'factory']],
    [/office|team|startup|company|meeting|boardroom|celebrat|staff|support|founder|workers|employees/i, ['team', 'office']],
    [/people|crowd|users|customer|person|audience|student|fans/i, ['crowd', 'phones_crowd']],
    [/hourglass|clock|time|late night|night|deadline|calendar|waiting|sand/i, ['hourglass', 'clock']],
    [/block|build|stack|growth|grow|scale|lego/i, ['blocks']],
    [/rocket|launch|space/i, ['rocket']],
    [/gym|weight|lift|barbell|bodybuild|heavy/i, ['barbell']],
    [/print|book|press|copy|copies|newspaper/i, ['press']],
    [/factory|manufactur|industr/i, ['factory', 'fab']],
    [/home|house|family|consumer|household/i, ['homes']],
  ];
  const FALLBACK = ['blocks', 'coins', 'office', 'signpost', 'crowd', 'neural', 'homes', 'hourglass', 'money_route', 'trucks', 'factory', 'screens'];
  let lastName = null;
  function pick(str, i, small = false) {
    const [prompt, text] = String(str).split(' || ');
    const cand = [];
    for (const src of [prompt, text || '']) for (const [re, list] of CATS) if (re.test(src)) for (const n of list) if (!cand.includes(n)) cand.push(n);
    for (const n of FALLBACK) if (!cand.includes(n)) cand.push(n);
    let tb = null;
    for (const n of cand) { const x = TB[n]; if (n !== lastName && K.canUse(x.hero)) { tb = x; break; } }
    if (!tb) tb = TB[cand.filter(n => n !== lastName).sort((a, b) => (K.used[TB[a].hero] || 0) - (K.used[TB[b].hero] || 0))[0]];
    K.use(tb.hero); lastName = tb.name;
    return tb;
  }
  // proper-noun headline from the narration (company names as plain text), else ''
  const STOPW = new Set("I I'll I'm I've I'd Where Who Which While Because Although Once Still Back Over Until Since Nobody Nothing Everything Everyone Hold Imagine Look Meanwhile Instead Worse Those These Up Down Out Into Also More Less Only Very Much Well Again Too Same Any Each Both Other Another Such Fair Watch Second Third Like Do Does Did Is Was Are Were Be Been Had Has Have Can Could Would Should Will May Might Must Said Says Never Always Already Almost About Around Across Against Along Among Without Within Though Through During Under Above Below Between Next Last Later Earlier Soon Finally Eventually Years Days Months Weeks The A An And But So In On At Of For To It Its It's He She They We You This That Then There Here What When Why How Now By As If Or One Two Three First Even Just Every Our His Her Their Some Many Most All After Before From With Yes No Not Let Let's Remember Picture Think Today Pause Suppose Keep Take Either Critics Analysts Investors Researchers Rivals Engineers Many Under Each Every Here's That's There's It's Some None Cap Raise Eat Build Charge Own Subsidize".split(' '));
  function salient(txt) {
    const toks = String(txt).replace(/[“”"]/g, '').split(/\s+/), cands = []; let cur = [];
    toks.forEach((w, k) => {
      const bare = w.replace(/[^A-Za-z0-9'’&.-]/g, '').replace(/[.]+$/, ''), sentStart = k === 0 || /[.!?:]$/.test(toks[k - 1]);
      const isCap = /^[A-Z][A-Za-z0-9'’&.-]+$/.test(bare), allCaps = /^[A-Z0-9&.-]{2,}$/.test(bare.replace(/['’]s$/, ''));
      const cap = isCap && !STOPW.has(bare.replace(/['’]s$/, '')) && (!sentStart || allCaps);
      if (cap) cur.push(bare.replace(/['’]s$/, '')); else { if (cur.length) cands.push(cur); cur = []; }
      if (cap && /[,.;:!?]$/.test(w)) { cands.push(cur); cur = []; }
    });
    if (cur.length) cands.push(cur);
    const ph = cands.map(c => c.slice(0, 3).join(' ')).filter(p => p.length >= 3 && p.length <= 24 && !/^AI$/.test(p));
    return ph.length ? ph.sort((a, b) => b.length - a.length)[0].toUpperCase() : '';
  }
  return { TABLEAUX: TB, pick, salient };
}

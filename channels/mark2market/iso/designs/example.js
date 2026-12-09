// Example hand design (ai-startups ch02_s001, "App → Model lab → Cloud → Chips"): one dollar coin hops down a staircase of
// four terraces, one company layer per step, each step landing on a spoken word. Copy this file's shape for new designs.
export default {
  ch02_s001(K, i, s) {
    const { P, U, HUE, T3, INK, seg, eio, back, beats, wtry, ev } = K;
    // build times: on the words when they are spoken, else evenly placed content-word beats (never throw for timing)
    const fb = beats(i, 5);
    const T = ['app', 'phone', 'chip', 'data'].map((w, k) => wtry(i, w) ?? fb[k + 1]);
    T.splice(1, 0, (T[0] + T[1]) / 2);           // model lab sits between app and phone in the voice-over
    T.length = 4;
    const LAYERS = [['THE APP', 'model', I => { I.push(0, 0, 0, 0, 1.2); P.phone(I, {}); I.pop(); }],
                    ['MODEL LAB', 'model', I => P.neural(I, { layers: 2 })],
                    ['CLOUD', 'compute', I => P.cloud(I, { s: .9 })],
                    ['CHIPS', 'compute', I => P.chip(I, { s: 3.2, c: HUE.compute })]];
    // terraces: x runs along the stair, each 5 cells wide and 0.8 lower than the last
    const step = k => ({ x: 1 + k * 5, z: 3.2 - k * .8 });
    T.forEach((t, k) => { ev(t - .25, 'block', { gain: .6 }); ev(t + .05, 'coin', { gain: .7, p: 1 + k * .06 }); });
    ev(s.start + .1, 'pen', { d: .5 });
    return {
      board: { w: 22, d: 12, hue: 'model', name: '' },
      frame: { x: 11, y: 6, z: 4, k: K.kFit(22, 12, 980), sy: 40 },
      world(iso, t) {
        LAYERS.forEach(([, hue, draw], k) => {
          const { x, z } = step(k), a = seg(t, T[k] - .35, T[k] + .1);
          if (a <= 0) return;
          iso.box(x, 2, 0, 4.6, 8, z * back(a, 1.3), T3(K.pale(hue, .55)));     // terrace rises out of the board
          P.put(iso, t, T[k], x + 2.3, 4.6, z, draw);                               // its prop drops on, with squash
        });
        // the coin: hops from terrace to terrace, arriving on each word
        let k = 0; while (k < 3 && t >= T[k + 1] - .35) k++;
        if (t >= T[0]) {
          const A = step(k), B = step(Math.min(3, k + 1)), u = k < 3 ? eio(seg(t, T[k + 1] - .35, T[k + 1])) : 0;
          const x = A.x + 2.3 + (B.x - A.x) * u, z = A.z + (B.z - A.z) * u + Math.sin(u * Math.PI) * 1.5;
          P.coin(iso, x, 8, z + .05, { s: .9, c: HUE.hero });
        }
        const la = seg(t, s.start + .1, s.start + .6);
        if (la > 0) P.route(iso, [[3.3, 8, 3.25], [8.3, 8, 2.45], [13.3, 8, 1.65], [18.3, 8, .85]], la, { layer: iso.L0 + .5 });
      },
      overlay(g, iso, t) {
        LAYERS.forEach(([name], k) => {
          const { x, z } = step(k), [ax, ay] = iso.L(x + 2.3, 4.6, z + 2.6);
          U.pinAt(g, ax, ay, { a: seg(t, T[k] + .1, T[k] + .7), up: 70 + (k % 2) * 60, len: 40, lines: [name], ts: 24 });
        });
      },
    };
  },
};

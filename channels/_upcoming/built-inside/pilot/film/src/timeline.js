// Built Inside look pilot: what happens when. Pure functions of film time t (s), shared by the page and by the node
// checks (src/framecheck.mjs). Two films use the same model: the 45 s hero scene (spec H1-H6, 16:9) and the vertical
// Short (spec V01-V15, 9:16), whose shots are keyed to the narration's line starts (cues).
export const ss = u => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));
export const lerp = (a, b, u) => a + (b - a) * u;
const clamp01 = u => Math.max(0, Math.min(1, u));
export const seg = (t, a, b) => clamp01((t - a) / (b - a));

// ---- watch time: integrate a film-speed curve once (1 ms film steps, Simpson) and look it up ---------------------------
function integrate(speed, dur, w0) {
  const n = Math.ceil(dur * 1000), h = dur / n, W = new Float64Array(n + 1);
  W[0] = w0;
  for (let i = 0; i < n; i++) { const a = i * h; W[i + 1] = W[i] + (h / 6) * (speed(a) + 4 * speed(a + h / 2) + speed(a + h)); }
  return t => { const u = Math.max(0, Math.min(n, t / h)), i = Math.min(n - 1, Math.floor(u)); return W[i] + (W[i + 1] - W[i]) * (u - i); };
}
const logRamp = (a, b, u) => Math.exp(lerp(Math.log(a), Math.log(b), ss(u)));

// ================================================= HERO (45 s) ==========================================================
export function heroTimeline(kin) {
  const DUR = 45;
  const R = kin.R;
  // the stop at 5.5 s lands on the balance's extreme (theta = -300 deg at w = 0.6875 s); the macro beat is beat 6 (an
  // entry beat centred on w = 0.75 s) and its unlocking starts exactly at t = 31.0 s
  const W_STOP = 0.6875, W_UNLOCK = 0.75 + R.tUS / 1000;
  const T_GO = 29.6, T_UN = 31.0, T_SLOW_END = 38.4;
  const bumpA = ((W_UNLOCK - W_STOP) - (1 / 1000) * (T_UN - T_GO) / 2) / ((T_UN - T_GO) / 2);
  function speed(t) {
    if (t < 5.0) return 1 / 8;
    if (t < 5.5) return (1 / 8) * (1 - ss((t - 5.0) / 0.5));
    if (t < T_GO) return 0;
    if (t < T_UN) { const u = (t - T_GO) / (T_UN - T_GO); return bumpA * Math.sin(Math.PI * u) ** 2 + (1 / 1000) * ss(u); }
    if (t < T_SLOW_END) return 1 / 1000;
    if (t < 42.0) return logRamp(1 / 1000, 1 / 30, (t - T_SLOW_END) / (42.0 - T_SLOW_END));
    return logRamp(1 / 30, 1 / 8, (t - 42.0) / 2.5);
  }
  const w0 = W_STOP - (5.0 / 8 + (1 / 8) * 0.25);   // integral of speed over 0..5.5 s is 0.625 + 0.03125
  const W = integrate(speed, DUR, w0);

  // explode: bridges lift 5.5-7.0 (staggered 0.15 s), parts 7.0-11.5 in disassembly order, back 27.4-29.4
  function explode(t) {
    const up = (a, d = 1.5) => ss(seg(t, a, a + d)), down = (a, d = 1.4) => 1 - ss(seg(t, a, a + d));
    const part = (a, b) => (t < 20 ? up(a) : down(b));
    const br = [0, 1, 2].map(i => { const u = seg(t, 5.5 + 0.15 * i, 5.5 + 0.15 * i + 1.2); return u * u * u; });
    return {
      bridges: br,
      balance: part(7.0, 28.0), fork: part(8.0, 27.8), escape: part(9.0, 27.6), fourth: part(10.0, 27.4),
    };
  }
  // camera keys: az/el in degrees (spec frame, az 0 = from the -y side), dist in mm, target in spec (x, y, z),
  // vx = horizontal view offset as a fraction of the frame width (labels column), fov vertical degrees
  const PLATE = [0, -1.2, 0.3], STACK = [-2.9, 3.4, 6.4], MACRO = [-3.37, 3.55, 1.0];  // macro target 0.2 mm toward the exit stone
  const K = [
    { t: 0.0, az: -30, el: 35, d: 58, tg: PLATE, vx: 0, fov: 26 },
    { t: 5.0, az: -30, el: 35, d: 51, tg: PLATE, vx: 0, fov: 26, ease: 'lin' },
    { t: 12.0, az: -30, el: 22, d: 58, tg: STACK, vx: 0.16, fov: 26 },
    { t: 27.0, az: 120, el: 28, d: 58, tg: STACK, vx: 0.16, fov: 26, ease: 'orbit' },
    { t: 30.0, az: 58, el: 80, d: 12.0, tg: MACRO, vx: 0, fov: 26 },
    { t: 42.0, az: 58, el: 80, d: 11.4, tg: MACRO, vx: 0, fov: 26, ease: 'lin' },
    { t: 44.5, az: -30, el: 35, d: 52, tg: PLATE, vx: 0, fov: 26 },
    { t: 45.0, az: -30, el: 35, d: 52, tg: PLATE, vx: 0, fov: 26 },
  ];
  function camera(t) {
    let i = 0; while (i < K.length - 2 && t >= K[i + 1].t) i++;
    const a = K[i], b = K[i + 1], u0 = seg(t, a.t, b.t);
    let u;
    if (b.ease === 'lin') u = u0;
    else if (b.ease === 'orbit') {         // constant 10 deg/s with 0.6 s soft start and end
      const D = b.t - a.t, e = 0.6 / D, vmax = 1 / (1 - e);
      u = u0 < e ? vmax * u0 * u0 / (2 * e) : u0 > 1 - e ? 1 - vmax * (1 - u0) ** 2 / (2 * e) : vmax * (u0 - e / 2);
    } else u = ss(u0);
    // H4 and H6 move fast across big changes in distance: interpolate distance in log space
    const d = Math.exp(lerp(Math.log(a.d), Math.log(b.d), u));
    return { az: lerp(a.az, b.az, u), el: lerp(a.el, b.el, u), d, tg: a.tg.map((x, k) => lerp(x, b.tg[k], u)), vx: lerp(a.vx, b.vx, u), fov: lerp(a.fov, b.fov, u) };
  }
  const LABELS = [
    { no: '01', name: 'FOURTH WHEEL', spec: '1 turn per minute', part: 'fourth', t: 13.0 },
    { no: '02', name: 'ESCAPE WHEEL', spec: '15 teeth · Ø ≈ 5 mm', part: 'escape', t: 15.0 },
    { no: '03', name: 'PALLET FORK', spec: 'entry + exit ruby jewels', part: 'fork', t: 17.0 },
    { no: '04', name: 'ROLLER + IMPULSE JEWEL', spec: 'ruby pin, flicks the fork', part: 'roller', t: 19.0 },
    { no: '05', name: 'BALANCE WHEEL', spec: 'Ø ≈ 9.5 mm · 4 Hz', part: 'balance', t: 21.0 },
    { no: '06', name: 'HAIRSPRING', spec: 'flat spiral · 12–15 turns', part: 'hairspring', t: 23.0 },
  ];
  const PHASES = ['UNLOCK', 'IMPULSE', 'DROP', 'LOCK'];
  function overlays(t, s) {
    const o = { labels: [], tag: null, strip: null, counter: null, caption: null, title: 0, disclaimer: 0, source: 0, dim: 0 };
    // labels: 13-27 s; the newest is primary for 2 s, earlier ones secondary; all fade 27.0-27.4
    const out = 1 - seg(t, 27.0, 27.4);
    for (const L of LABELS) {
      if (t < L.t || out <= 0) continue;
      const next = LABELS.find(x => x.t > L.t);
      const primary = !next || t < next.t;
      o.labels.push({ ...L, a: Math.min(seg(t, L.t, L.t + 0.35), out), primary });
    }
    o.dim = Math.min(seg(t, 15.2, 15.6), 1 - seg(t, 18.6, 19.0));           // the one dimension line: escape wheel diameter
    o.disclaimer = Math.min(1, seg(t, 0.4, 0.9)) * (1 - seg(t, 26.6, 27.0));
    o.source = Math.max(o.disclaimer, Math.min(seg(t, 30.2, 30.6), 1 - seg(t, 41.6, 42.0)));
    // speed tag
    const sp = speed(t);
    if (t < 5.4) o.tag = 'SPEED 1/8';
    else if (t >= 29.9 && t < 44.9) o.tag = sp > 0 ? `SPEED 1/${niceDen(1 / sp)}` : null;
    else if (t >= 44.9) o.tag = 'SPEED 1/8';
    // H5: phase strip and counter from the kinematic state of beat 6
    if (t >= 30.3 && t < 41.0) {
      const a = Math.min(seg(t, 30.3, 30.7), 1 - seg(t, 40.6, 41.0));
      let active = -1;
      const ph = s.phase;
      if (s.k === 6) {
        if (ph === 'unlock' || ph === 'catch') active = 0;
        else if (ph === 'impulse') active = 1;
        else if (ph === 'drop') active = 2;
        else if (ph === 'lock') active = 3;
        else if (ph === 'free' && t < 39.6) active = 3;          // LOCK held (spec check E10: at least 0.5 s)
      }
      o.strip = { words: PHASES, active, a };
      const ms = Math.max(0, Math.min(R.tRE - R.tUS, (W(t) - W_UNLOCK) * 1000));
      o.counter = { text: `t = ${ms.toFixed(1)} ms`, a };
    }
    if (t >= 38.6 && t < 42.2) o.caption = { text: 'free swing: about 95% of every tick', a: Math.min(seg(t, 38.6, 39.0), 1 - seg(t, 41.8, 42.2)) };
    o.title = seg(t, 42.6, 43.1);
    return o;
  }
  // which parts take the orange accent (labels in H3; the acting parts in H5)
  function accents(t, s, kinR) {
    const a = { parts: new Set(), teeth: new Set(), stones: new Set(), jewel: false };
    for (const L of LABELS) { const nx = LABELS.find(x => x.t > L.t); if (t >= L.t && t < (nx ? nx.t : 27.0)) a.parts.add(L.part); }
    if (s.k === 6 && t > 30.5 && t < 39.6) {
      const ph = s.phase;
      if (ph === 'unlock' || ph === 'catch' || ph === 'impulse') { a.stones.add('acting'); a.jewel = true; a.teeth.add('acting'); }
      if (ph === 'impulse') { a.parts.add('lever'); }
      if (ph === 'drop' || ph === 'lock' || (ph === 'free' && t < 39.2)) { a.stones.add('landing'); a.teeth.add('landing'); }
    }
    return a;
  }
  // ghosting (check E1): in the macro the hairspring is hidden and the balance and impulse roller become outlines
  function ghost(t) { return t >= 28.9 && t < 42.6; }
  return { DUR, W, speed, explode, camera, overlays, accents, ghost, LABELS, W_UNLOCK, T_UN, mode: 'hero' };
}

function niceDen(x) {          // 1/x speed shown with two significant figures (8, 12, 30, 1000, 2400)
  if (x >= 995 && x <= 1050) return 1000;
  if (x < 20) return Math.round(x);
  const p = Math.pow(10, Math.floor(Math.log10(x)) - 1);
  return +(Math.round(x / p) * p).toPrecision(2);
}

// camera keys -> world position and target (spec (x, y, z) -> world (x, z, -y)); az 0 looks from the -y side
export function camPose(c) {
  const D2R = Math.PI / 180, el = c.el * D2R, az = c.az * D2R;
  const tg = [c.tg[0], c.tg[2], -c.tg[1]];
  const pos = [tg[0] + c.d * Math.cos(el) * Math.sin(az), tg[1] + c.d * Math.sin(el), tg[2] + c.d * Math.cos(el) * Math.cos(az)];
  return { pos, tg };
}

// ================================================= SHORT (vertical) =====================================================
// The Short's 17 sentences, split as pipeline/narrate.py splits narration.txt. cues = the 17 sentence starts and the end of
// the narration (seconds; short_build.py reads them from the voice's .sentences.json). Without cues they are estimated.
export const SHORT_SENTENCES = [
  'Eight times a second, it stops.', "That's not a fault.", "It's the clock.", 'A spring drives it.',
  'Two ruby jewels on a lever lock it.', 'The whole gear train freezes.', 'So what lets it go?', 'Not a gear.', 'A swing.',
  'This balance wheel swings most of a turn each way.', 'Now slow it down a thousand times.',
  'Passing the middle, its ruby pin flicks the fork.', 'A tooth slides across a jewel, and the fork kicks the balance.',
  'The wheel moves half a tooth.', 'Then another tooth hits the other jewel.',
  'All of it in about seven thousandths of a second.', 'Locked.',
];
// caption cards (4 words at most): [sentence, share of the sentence where the card starts, text]
export const SHORT_CARDS = [
  [0, 0, '<b>8×</b> A SECOND'], [1, 0, 'NOT A FAULT'], [2, 0, "IT'S THE <b>CLOCK</b>"], [3, 0, 'A <b>SPRING</b> DRIVES IT'],
  [4, 0, 'TWO <b>RUBY</b> JEWELS'], [4, 0.72, '<b>LOCK</b> IT'], [5, 0, 'WHOLE TRAIN <b>FREEZES</b>'], [6, 0, 'WHAT LETS IT GO?'],
  [7, 0, 'NOT A GEAR.'], [8, 0, 'A <b>SWING</b>.'], [9, 0, 'THE <b>BALANCE</b> WHEEL'], [9, 0.5, 'MOST OF A <b>TURN</b>'], [10, 0, 'SLOW IT DOWN <b>1000×</b>'],
  [11, 0, 'THE <b>RUBY PIN</b>'], [11, 0.65, 'FLICKS THE FORK'], [12, 0, 'A TOOTH <b>SLIDES</b>'], [12, 0.55, 'FORK <b>KICKS</b> BALANCE'],
  [13, 0, '<b>HALF</b> A TOOTH'], [14, 0, 'ANOTHER TOOTH <b>HITS</b>'], [15, 0, 'ALL OF IT'], [15, 0.46, '<b>7</b> THOUSANDTHS'], [15, 0.74, 'OF A <b>SECOND</b>'], [16, 0, '<b>LOCKED.</b>'],
];
export function shortCuesDefault() {
  const c = []; let t = 0.12;
  for (const x of SHORT_SENTENCES) { c.push(+t.toFixed(3)); t += 0.33 * x.split(' ').length + 0.12 + (x.endsWith('?') ? 0.3 : 0.12); }
  c.push(+(t - 0.12).toFixed(3));
  return c;
}
export function shortTimeline(kin, cuesIn) {
  const N = SHORT_SENTENCES.length;
  const s = cuesIn && cuesIn.length === N + 1 ? cuesIn : shortCuesDefault();
  const DUR = Math.round((s[N] + 0.5) * 30) / 30;
  const R = kin.R;
  const at = (i, f) => s[i] + f * (s[i + 1] - s[i]);
  // ---- watch time: anchors (t, w, speed) joined by cubic Hermite segments, each checked to be monotone ---------------
  const wS = 0.030;                                    // first frame: 30 ms after a beat's centre, locked, free swing
  const A = [];
  const last = () => A[A.length - 1];
  const push = (t, w, v) => { A.push({ t, w, v }); return last(); };
  const lin = (t, v) => push(t, last().w + (t - last().t) * v, v);
  const ramp = (t, v) => push(t, last().w + (t - last().t) * (last().v + v) / 2, v);
  push(0, wS, 1);
  lin(s[1], 1);                                        // real speed through the hook: it stops 8 times a second
  ramp(s[1] + 1.0, 1 / 8);
  // the last jump before "freezes": beat k1 locks about 0.3 s before sentence 5
  const k1 = Math.round((last().w + (s[5] - 0.3 - last().t) / 8 - R.tRE / 1000) * 8);
  const wL = k1 / 8 + R.tRE / 1000;
  push(last().t + (wL - last().w) * 8, wL, 1 / 8);
  // freeze: the train stays locked through "freezes / what lets it go / not a gear" while the balance swings out and
  // back; beat k1 + 1 unlocks on "A swing."
  const a3 = last(), tU = s[8] + 0.1, wU = (k1 + 1) / 8 + R.tUS / 1000;
  const vF = (wU - a3.w - 0.6 * (1 / 8) / 2) / (tU - a3.t - 0.6 / 2);
  ramp(a3.t + 0.6, vF);
  push(tU, wU, vF);
  lin(tU + (R.tRE - R.tUS) / 1000 / vF + 0.1, vF);      // unlock, impulse, drop and lock at the freeze speed
  ramp(Math.max(s[9] + 0.3, last().t + 0.4), 1 / 8);
  lin(s[10], 1 / 8);
  // the macro beat: slow down through "Now slow it down a thousand times."; it unlocks 0.5 s into sentence 11
  const a8 = last(), tUnl = s[11] + 0.5;
  const km = Math.ceil((a8.w + (tUnl - a8.t) / 20 - R.tUS / 1000) * 8 - 1e-9), wc = km / 8;
  const vU = (R.tUE - R.tUS) / 1000 / (s[12] - tUnl);
  push(tUnl, wc + R.tUS / 1000, vU);
  const tDrop = at(14, 0.47);                          // the dropping tooth lands on the other jewel on "hits"
  const vI = (R.tDE - R.tUE) / 1000 / (tDrop - s[12]);
  push(s[12], wc + R.tUE / 1000, (vU + vI) / 2);       // the impulse starts with "A tooth slides"
  push(tDrop, wc + R.tDE / 1000, vI);
  push(tDrop + 0.35, wc + R.tRE / 1000, 1 / 1000);
  const tBack = s[16] - 0.25;
  lin(tBack, 1 / 1000);
  // back to real speed on "Locked."; the last frame is the first frame plus whole double beats (a clean loop)
  const tN = Math.min(tBack + 0.8, DUR - 0.15);
  const n = Math.ceil((last().w + (tN - tBack) * 0.5 + (DUR - tN) - wS) / 0.25);
  const wEnd = wS + n * 0.25;
  push(tN, wEnd - (DUR - tN), 1);
  push(DUR, wEnd, 1);
  function W(t) {
    if (t <= 0) return A[0].w + t;
    if (t >= DUR) return wEnd + (t - DUR);
    let i = 0; while (i < A.length - 2 && t >= A[i + 1].t) i++;
    const a = A[i], b = A[i + 1], h = b.t - a.t; if (h <= 0) return b.w;
    const u = Math.max(0, Math.min(1, (t - a.t) / h)), u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * a.w + (u3 - 2 * u2 + u) * h * a.v + (-2 * u3 + 3 * u2) * b.w + (u3 - u2) * h * b.v;
  }
  const speed = t => (W(t + 0.0005) - W(t - 0.0005)) / 0.001;
  const explode = () => ({ bridges: [1, 1, 1] });
  // ---- cameras: one framing per shot, cuts on the words; eased move only from the hook to the wide view ---------------
  const Bc = kin.geom.Bc;
  const CAM = {
    MV: { az: 0, el: 88, d: 23, tg: [-3.57, 2.0, 0.9] },        // top: escape wheel, lever and roller (balance ghosted)
    WV: { az: -22, el: 50, d: 46, tg: [-2.2, 1.6, 0.6] },       // the whole escapement
    TR: { az: -10, el: 64, d: 30, tg: [-1.7, -0.3, 0.5] },      // the train: fourth wheel, pinion, escape wheel
    FV: { az: 0, el: 84, d: 13.5, tg: [-3.57, 1.55, 1.0] },     // both pallet stones (balance ghosted)
    W2: { az: 18, el: 50, d: 44, tg: [-2.4, 2.2, 0.6] },        // train frozen, balance swinging
    RV: { az: 0, el: 80, d: 15, tg: [-3.57, 4.9, 1.2] },        // roller and fork (balance ghosted)
    BV: { az: 0, el: 74, d: 37, tg: [Bc[0], Bc[1], 1.7] },      // the balance from above, with its swing arc
    M2: { az: 0, el: 86, d: 26, tg: [-3.57, 2.6, 1.0] },        // macro: the whole lever, stones above the caption band
    FT: { az: 0, el: 86, d: 12.5, tg: [-3.57, 5.2, 1.1] },      // macro: fork and impulse jewel
    FB: { az: 0, el: 86, d: 13, tg: [-3.57, 1.45, 0.9] },       // macro: stones and teeth
    FW: { az: 0, el: 86, d: 16, tg: [-3.57, 1.2, 0.9] },        // macro: stones and the wheel's 12 degree arc
  };
  const KEYS = [
    [s[0], 'MV'], [s[1], 'MV', 'move'], [s[1] + 1.4, 'WV'], [s[3], 'TR', 'cut'], [s[4], 'FV', 'cut'], [s[5], 'W2', 'cut'],
    [s[7], 'RV', 'cut'], [s[9], 'BV', 'cut'], [s[10], 'M2', 'cut'], [s[11], 'FT', 'cut'], [s[12], 'FB', 'cut'],
    [at(12, 0.5), 'FT', 'cut'], [s[13], 'FW', 'cut'], [s[14], 'FB', 'cut'], [s[15], 'M2', 'cut'], [tBack, 'MV', 'cut'], [DUR + 1, 'MV'],
  ];
  const keyAt = i => ({ ...CAM[KEYS[i][1]], fov: 30, vx: 0 });
  function camera(t) {
    let i = 0; while (i < KEYS.length - 2 && t >= KEYS[i + 1][0]) i++;
    const a = keyAt(i), b = keyAt(i + 1), next = KEYS[i + 1];
    if (next[2] === 'cut' || KEYS[i][1] === next[1]) {        // hold the shot until the cut, with a slow push-in
      const u = seg(t, KEYS[i][0], Math.min(next[0], DUR));
      return { ...a, d: a.d * (1 - 0.035 * u) };
    }
    const u = ss(seg(t, KEYS[i][0], next[0]));
    return { az: lerp(a.az, b.az, u), el: lerp(a.el, b.el, u), d: Math.exp(lerp(Math.log(a.d), Math.log(b.d), u)), tg: a.tg.map((x, k) => lerp(x, b.tg[k], u)), vx: 0, fov: 30 };
  }
  // ---- overlays ------------------------------------------------------------------------------------------------------
  function overlays(t) {
    const o = { labels: [], tag: null, strip: null, counter: null, caption: null, title: 0, disclaimer: 1, source: 0, dim: 0 };
    const sp = speed(t);
    o.tag = sp > 0.6 ? 'REAL SPEED' : sp > 0.0002 ? `SPEED 1/${niceDen(1 / sp)}` : null;
    return o;
  }
  function accents(t, st) {
    const a = { parts: new Set(), teeth: new Set(), stones: new Set(), jewel: false };
    const ph = st.phase;
    if (t < s[1] || t >= tBack) a.teeth.add('acting');
    if (t >= s[3] && t < s[4]) { const u = (t - s[3]) / (s[4] - s[3]); if (u < 0.6) a.parts.add('fourth'); else { a.parts.add('escPinion'); a.parts.add('escape'); } }
    if (t >= s[4] && t < s[5]) { a.stones.add('acting'); if (t < at(4, 0.72)) a.stones.add('landing'); else a.teeth.add('acting'); }
    if (t >= s[5] && t < s[6]) { a.parts.add('fourth'); a.parts.add('escape'); a.parts.add('escPinion'); }
    if (t >= s[8] - 0.1 && t < s[9]) { a.jewel = true; if (ph === 'unlock' || ph === 'catch' || ph === 'impulse') a.parts.add('lever'); }
    if (t >= s[9] && t < s[9] + 1.0) a.parts.add('balance');
    if (t >= s[10] && t < tBack) {
      if (ph === 'unlock' || ph === 'catch') { a.stones.add('acting'); a.jewel = true; a.teeth.add('acting'); }
      if (ph === 'impulse') { a.stones.add('acting'); a.jewel = true; a.teeth.add('acting'); a.parts.add('lever'); }
      if (t >= tDrop - 0.5 && t < s[15]) { a.stones.add('landing'); a.teeth.add('landing'); }
    }
    return a;
  }
  const ghost = t => t < s[1] + 0.5 || (t >= s[3] && t < s[5]) || (t >= s[7] && t < s[9]) || t >= s[10];
  const cardT = SHORT_CARDS.map(([i, f]) => (f ? at(i, f) : s[i]));
  function captionAt(t) {
    for (let k = SHORT_CARDS.length - 1; k >= 0; k--) if (t >= cardT[k] || k === 0) {
      return { html: SHORT_CARDS[k][2], a: k === 0 ? 1 : Math.min(1, seg(t, cardT[k], cardT[k] + 0.1)), id: String(k) };
    }
    return null;
  }
  return { DUR, W, speed, explode, camera, overlays, accents, ghost, captionAt, cues: s, anchors: A, macroBeat: km, freezeBeat: k1 + 1,
    tDrop, tU, vF, LABELS: [], mode: 'short', hideBridges: true, hideMark: true,
    arcs: { balance: [s[9], s[10]], wheel: [s[13], s[15]] }, bar: [s[15], tBack] };
}

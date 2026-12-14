// Built Inside look pilot: kinematics of the Swiss lever escapement (pure JS; the page imports it, and node runs it for
// the numbers in the report: `node src/kincheck.mjs`).
// Every input comes from ../escapement-spec.json, corrected per ../escapement-check.md:
//   E3  the lever angle is computed each frame from the impulse jewel against the slot side in contact (right side while
//       the jewel unlocks, left side while the fork drives it), never keyed from a fixed ratio; the fork "catches up"
//       with the jewel between unlocking and impulse (Horopedia, S12).
//   E2  impulse order: the stone's locking corner first slides up the tooth's impulse plane (the club), then the tooth's
//       heel slides along the stone's impulse face.
//   E5  the stone impulse faces are derived from the motion (wheel step against stone travel), not copied from a book;
//       the tooth/stone split of the lift is an output, never shown on screen.
//   E6  draw 12.5 deg measured from the line through the locking corner perpendicular to the wheel radius (Playtner's
//       line from the pallet centre to the corner, which is that tangent in the 60 deg tangent layout); the recoil it
//       causes during unlocking is computed and checked against 0.15-0.25 deg (S12) / 0.25 deg (check).
// 2D spec frame: mm; origin on the movement axis; +y from the escape wheel toward the balance; angles in degrees,
// positive counter-clockwise seen from +z (the bridge side). The escape wheel turns clockwise: phi = clockwise advance.
export const D2R = Math.PI / 180, R2D = 180 / Math.PI;
const { sin, cos, hypot, asin, PI } = Math;
export const rot = ([x, y], a) => [x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)];
export const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
export const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
export const len = a => hypot(a[0], a[1]);
export const U = d => [cos(d * D2R), sin(d * D2R)];

export const SPEC = {
  E: [-3.57, 0], P: [-3.57, 2.80], L: 2.8,            // escape wheel, pallet arbor (S22: 2.8 mm), fork acting length (S11 rule)
  RL: 2.8 * cos(30 * D2R),                             // locking circle 2.425 mm (tangent layout, 60 deg span, S10/S11)
  RH: 2.58,                                            // heel circle: outside diameter 5.16 mm (S21 says about 5 mm). Raised
                                                       // from 2.50 because with 2.50 the club and the derived stone face
                                                       // overlap by 0.075 mm (src/framecheck.mjs); 2.58 is the smallest clear
                                                       // value, and the lift then divides 6.4 deg tooth / 5.1 deg stone
  top: 4.5,                                            // tooth top (club) 4.5 deg of wheel angle (S11)
  N: 15, pitch: 24,                                    // 15 teeth, 24 deg (S04, S10)
  draw: 12.5, bank: 7, totalLock: 2.0, drop: 1.5,      // deg: S23 example; 14 deg bank to bank (S12/S19); lock 1.5 + run 0.5; drop S10/S11
  slot: 0.33, jewelA: 0.15, jewelB: 0.10,              // slot width (estimate); impulse jewel 0.30 mm wide (derived), ellipse
  A: 300, f: 4, lift: 50,                              // amplitude deg (S03), 4 Hz (S01), lift angle 50 deg (S01)
  dropMs: 0.5, runMs: 0.2, catchMs: 0.1,               // estimates (spec section 5; check E10)
};

function bis(f, a, b, it = 70) {
  let fa = f(a), fb = f(b);
  if (!(fa * fb <= 0)) return NaN;
  for (let i = 0; i < it; i++) { const m = (a + b) / 2, fm = f(m); if (fa * fm <= 0) { b = m; fb = fm; } else { a = m; fa = fm; } }
  return (a + b) / 2;
}
// first root of f in [a, b] (scanned for a sign change)
function root(f, a, b, n = 240) {
  let x0 = a, f0 = f(a);
  for (let i = 1; i <= n; i++) {
    const x1 = a + (b - a) * i / n, f1 = f(x1);
    if (f0 === 0) return x0;
    if (f0 * f1 <= 0) return bis(f, x0, x1);
    x0 = x1; f0 = f1;
  }
  return NaN;
}
const ss = u => u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u);
function table(x0, x1, n, fn) {           // sampled y(x) on a uniform grid, linear lookup
  const xs = [], ys = [];
  for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n; xs.push(x); ys.push(fn(x)); }
  return x => {
    const u = (x - x0) / (x1 - x0) * n, i = Math.max(0, Math.min(n - 1, Math.floor(u))), fr = Math.max(0, Math.min(1, u - i));
    return ys[i] + (ys[i + 1] - ys[i]) * fr;
  };
}

export function makeKin(over = {}) {
  const K = { ...SPEC, ...over };
  const { E, P, RL, RH } = K;
  const T = a => [E[0] + RL * cos(a * D2R), E[1] + RL * sin(a * D2R)];                   // tooth locking corner
  const H = a => [E[0] + RH * cos((a + K.top) * D2R), E[1] + RH * sin((a + K.top) * D2R)]; // tooth heel (4.5 deg behind)
  const toW = (pL, psi) => add(P, rot(sub(pL, P), psi * D2R));                            // lever frame -> world
  const toL = (pW, psi) => add(P, rot(sub(pW, P), -psi * D2R));
  const vW = (vL, psi) => rot(vL, psi * D2R);
  const UNL = K.bank - K.totalLock;                       // 5 deg: the lever angle where each stone's corner meets the tooth
  // stones in the lever frame (= world at psi 0). Corner on the locking circle at the unlocking angle, tangent layout;
  // locking-face normal = the tooth's direction of travel turned 12.5 deg toward the wheel centre (draw).
  const st = {
    e: { S: toL(T(120), +UNL), n: U(30 - K.draw - UNL), nom: 120 },
    x: { S: toL(T(60), -UNL), n: U(-30 - K.draw + UNL), nom: 60 },
  };
  const onFace = (s, psi) => root(a => dot(sub(T(a), toW(s.S, psi)), vW(s.n, psi)), s.nom - 3, s.nom + 3);
  const onRamp = (s, psi) => root(a => cross(sub(H(a), T(a)), sub(toW(s.S, psi), T(a))), s.nom - 10, s.nom + 0.5);
  const onStone = (s, psi) => root(a => cross(sub(toW(s.Sl, psi), toW(s.S, psi)), sub(H(a), toW(s.S, psi))), s.nom - 14, s.nom + 0.5);

  // --- the wheel against the stones ------------------------------------------------------------------------------
  const R = {};
  R.aRestE = onFace(st.e, +K.bank); R.aRestX = onFace(st.x, -K.bank);
  R.recoilE = onFace(st.e, +UNL) - R.aRestE;               // backward (anticlockwise) turn of the wheel while unlocking
  R.recoilX = onFace(st.x, -UNL) - R.aRestX;
  R.psi1E = root(p => len(sub(toW(st.e.S, p), E)) - RH, UNL, -K.bank);    // stone corner reaches the tooth heel
  R.psi1X = root(p => len(sub(toW(st.x.S, p), E)) - RH, -UNL, K.bank);
  R.aLandX = onFace(st.x, -(K.bank - 0.5)); R.aLandE = onFace(st.e, +(K.bank - 0.5));   // lock 1.5 deg at the drop
  R.adv1 = R.aRestE - 48 - R.aRestX;                       // wheel advance in an entry beat (the tooth 2 pitches back lands on the exit stone)
  R.adv2 = R.aRestX + 72 - R.aRestE;                       // ... in an exit beat
  R.landE = R.aRestE - 48 - R.aLandX;                      // beat-relative wheel angle when the tooth lands (entry beat)
  R.landX = R.aRestX + 72 - R.aLandE;
  R.endE = R.landE - K.drop; R.endX = R.landX - K.drop;    // end of impulse: the wheel then drops 1.5 deg freely
  const PSI_END = K.bank - 0.5;                            // 6.5: the lever where the impulse ends (lock 1.5 at the drop)
  st.e.Sl = toL(H(R.aRestE - R.endE), -PSI_END);           // let-off corner = where the heel leaves the stone
  st.x.Sl = toL(H(R.aRestX - R.endX), +PSI_END);
  for (const k of ['e', 'x']) {                            // stone width across the locking face, length of the impulse face
    const s = st[k], w = Math.abs(dot(sub(s.Sl, s.S), s.n));
    s.width = w; s.faceLen = len(sub(s.Sl, s.S));
  }
  // beat-relative wheel advance as a function of the lever angle, through unlock and impulse
  const phiE = psi => R.aRestE - (psi >= UNL ? onFace(st.e, psi) : psi >= R.psi1E ? onRamp(st.e, psi) : onStone(st.e, psi));
  const phiX = psi => R.aRestX - (psi <= -UNL ? onFace(st.x, psi) : psi <= R.psi1X ? onRamp(st.x, psi) : onStone(st.x, psi));
  const tPhiE = table(-PSI_END, K.bank, 1350, phiE), tPhiX = table(-K.bank, PSI_END, 1350, phiX);
  const tRunE = table(-K.bank, -PSI_END, 50, p => R.aRestE - 48 - onFace(st.x, p));       // lock and run on the exit stone
  const tRunX = table(PSI_END, K.bank, 50, p => R.aRestX + 72 - onFace(st.e, p));
  R.impTravelE = R.endE - (-R.recoilE); R.impTravelX = R.endX - (-R.recoilX);
  R.splitE = [UNL - R.psi1E, R.psi1E + PSI_END];            // lever deg on the tooth plane / on the stone face
  R.splitX = [R.psi1X + UNL, PSI_END - R.psi1X];

  // --- the balance against the lever (jewel in the slot) ----------------------------------------------------------
  function geomJewel(r) {
    const Bc = [P[0], P[1] + K.L + r];
    const J = th => add(Bc, [r * sin(th * D2R), -r * cos(th * D2R)]);
    const delta = (psi, th) => {
      const n = U(psi), j = J(th), u = U(th), v = [sin(th * D2R), -cos(th * D2R)];
      const h = hypot(K.jewelA * dot(n, u), K.jewelB * dot(n, v));
      return { d: dot(sub(j, P), n), c: K.slot / 2 - h };
    };
    const psiA = th => root(p => { const q = delta(p, th); return q.d - q.c; }, -14, 14);   // right side: jewel drives (unlock)
    const psiB = th => root(p => { const q = delta(p, th); return q.d + q.c; }, -14, 14);   // left side: fork drives (impulse)
    const thUS = root(th => psiA(th) - K.bank, -60, 0), thUE = root(th => psiA(th) - UNL, -60, 10);
    const thIE = root(th => psiB(th) + PSI_END, -10, 60);
    return { Bc, J, psiA, psiB, thUS, thUE, thIE, lift: thIE - thUS };
  }
  // impulse radius chosen so the computed lift is the sourced 50 deg (S01) with the 14 deg lever (check E3)
  K.r = over.r ?? root(r => geomJewel(r).lift - K.lift, 0.6, 1.1);
  const G = geomJewel(K.r);
  R.Bc = G.Bc; R.r = K.r; R.lift = G.lift;
  R.thUS = G.thUS; R.thUE = G.thUE; R.thIE = G.thIE;
  const tPsiA = table(G.thUS - 0.5, G.thUE + 0.5, 400, G.psiA), tPsiB = table(G.thUE - 0.5, G.thIE + 0.5, 1200, G.psiB);
  const W = 2 * PI * K.f;                                  // rad/s
  const tauOf = th => asin(th / K.A) / W * 1000;           // ms from the centre crossing (|th| < A)
  R.tUS = tauOf(G.thUS); R.tUE = tauOf(G.thUE); R.tIE = tauOf(G.thIE);
  R.tCU = R.tUE + K.catchMs; R.tDE = R.tIE + K.dropMs; R.tRE = R.tDE + K.runMs;
  R.liftMs = R.tIE - R.tUS;
  // stone-phase boundary in time: the impulse switches from the tooth plane to the stone face at psi1
  R.tP1E = tauOf(root(th => G.psiB(th) - R.psi1E, G.thUE, G.thIE));

  const PHI0 = k => Math.floor((k + 1) / 2) * R.adv1 + Math.floor(k / 2) * R.adv2;   // total advance before beat k
  // the state of the escapement at watch time w (seconds). Beat k is centred on w = k / 8 s; even k: entry beat
  // (balance anticlockwise, entry stone unlocks), odd k: exit beat (mirror).
  function state(w) {
    const k = Math.round(w * 2 * K.f), tau = (w - k / (2 * K.f)) * 1000, entry = ((k % 2) + 2) % 2 === 0;
    const theta = K.A * sin(W * w), th = entry ? theta : -theta;        // th rises through the beat either way
    const sg = entry ? 1 : -1;
    let psi, rel, phase, contact = null;
    if (tau < R.tUS) { psi = K.bank; rel = 0; phase = 'rest'; }
    else if (tau < R.tUE) { psi = tPsiA(th); phase = 'unlock'; contact = 'drive'; }
    else if (tau < R.tIE) {
      const pB = tPsiB(th);
      psi = tau < R.tCU ? UNL + (pB - UNL) * ss((tau - R.tUE) / K.catchMs) : pB;
      phase = tau < R.tCU ? 'catch' : 'impulse'; contact = tau < R.tCU ? null : 'fork';
    }
    else if (tau < R.tDE) { psi = -PSI_END; phase = 'drop'; }
    else if (tau < R.tRE) { psi = -PSI_END - 0.5 * ss((tau - R.tDE) / K.runMs); phase = 'lock'; }
    else { psi = -K.bank; phase = 'free'; }
    // psi so far is in the entry sense (+7 -> -7 through every beat); the exit beat is its mirror image in the world.
    // The wheel (beat-relative advance) comes from the tables of the stone that acts in this beat, at the world angle.
    const psiW = sg * psi;
    if (phase === 'rest') rel = 0;
    else if (phase === 'unlock' || phase === 'catch' || phase === 'impulse') rel = entry ? tPhiE(psiW) : tPhiX(psiW);
    else if (phase === 'drop') { const u = (tau - R.tIE) / K.dropMs; rel = entry ? R.endE + (R.landE - R.endE) * u * u : R.endX + (R.landX - R.endX) * u * u; }
    else if (phase === 'lock') rel = entry ? tRunE(psiW) : tRunX(psiW);
    else rel = entry ? R.adv1 : R.adv2;
    const sub1 = phase === 'impulse' ? (tau < R.tP1E ? 'plane' : 'face') : null;
    return { k, entry, tau, theta, psi: psiW, phi: PHI0(k) + rel, rel, phase, sub: sub1, contact, tFromUnlock: tau - R.tUS };
  }
  // world position of the acting tooth etc. for overlays (spec 2D)
  const geom = { T, H, toW, toL, st, E, P, Bc: G.Bc, J: G.J, r: K.r };
  return { K, R, state, geom, UNL, PSI_END, alpha0: R.aRestE };
}

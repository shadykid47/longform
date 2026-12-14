// Built Inside look pilot: procedural model of the Swiss lever escapement (escapement-spec.json, corrected per
// escapement-check.md). THREE is passed in, so node can build and measure the scene without a browser
// (src/framecheck.mjs). Units: mm.
// Shapes are drawn in the spec's plan frame (x, y) around each part's own arbor, extruded along +z (spec), then turned
// with rotateX(-PI/2): spec (x, y, z) -> world (x, z, -y). rotation.y = a is a spec rotation of a counter-clockwise
// seen from +z (the bridge side, where the viewer is).
import { D2R, rot, add, sub, dot, len } from './kin.js';

export const Z = {                                   // spec z levels (mm); see the notes in ../README.md
  plate: [-1.2, 0],
  fourthPinion: [0.10, 0.30], fourth: [0.35, 0.50], fourthArbor: [-0.2, 1.30],
  escPinion: [0.30, 0.60], esc: [0.80, 0.92], escArbor: [-0.2, 1.30],
  lever: [0.96, 1.16], stone: [0.74, 1.10], leverArbor: [-0.2, 1.35], guard: [0.74, 0.90], bank: [0, 1.20],
  safety: [0.74, 0.86], pipe: [0.74, 1.30], impulse: [1.20, 1.34], jewel: [0.98, 1.20],
  balArm: [1.50, 1.70], balRim: [1.50, 2.00], balHub: [1.40, 1.75], staff: [0.66, 2.62],
  spring: [2.20, 2.35], collet: [2.15, 2.40], stud: [2.20, 2.55],
  palletBridge: [1.36, 1.48], trainBridge: [1.30, 1.62], cock: [2.58, 3.05],
};

export function buildModel(THREE, kin, { bevel = false, curve = 48 } = {}) {
  const G = kin.geom, P = G.P, E = G.E, Bc = G.Bc;
  const V = (x, y) => new THREE.Vector2(x, y);
  const root = new THREE.Group(); root.name = 'movement';
  const meshes = [];
  const parts = {};
  const plan = { stones: {} };                      // plan polygons (spec frame) for the node collision check
  // --- helpers ---------------------------------------------------------------------------------------------------------
  function extrude(shape, z0, z1, { segs = curve, bev = bevel } = {}) {
    const t = z1 - z0, b = bev ? Math.min(0.012, t * 0.12) : 0;
    const g = new THREE.ExtrudeGeometry(shape, {
      depth: t - 2 * b, curveSegments: segs, steps: 1,
      bevelEnabled: b > 0, bevelThickness: b, bevelSize: b * 0.8, bevelSegments: 1,
    });
    g.translate(0, 0, z0 + b);
    g.rotateX(-Math.PI / 2);
    g.computeVertexNormals();
    return g;
  }
  function mesh(geo, role, part, extra = {}) {
    const m = new THREE.Mesh(geo, null);
    m.userData = { role, part, ...extra };
    m.castShadow = true; m.receiveShadow = true;
    meshes.push(m);
    return m;
  }
  const poly = pts => { const s = new THREE.Shape(); pts.forEach((p, i) => i ? s.lineTo(p[0], p[1]) : s.moveTo(p[0], p[1])); s.closePath(); return s; };
  const circ = (r, n = 64, cx = 0, cy = 0) => { const a = []; for (let i = 0; i < n; i++) { const t = (i / n) * 2 * Math.PI; a.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]); } return a; };
  const holeOf = pts => { const h = new THREE.Path(); pts.slice().reverse().forEach((p, i) => i ? h.lineTo(p[0], p[1]) : h.moveTo(p[0], p[1])); h.closePath(); return h; };
  const disc = (r, n = 96, holes = []) => { const s = poly(circ(r, n)); for (const h of holes) s.holes.push(holeOf(h)); return s; };
  const cyl = (r, z0, z1, n = 24) => { const g = new THREE.CylinderGeometry(r, r, z1 - z0, n); g.translate(0, (z0 + z1) / 2, 0); return g; };
  // a stadium (rounded bar) between two plan points
  function bar(a, b, w, n = 16) {
    const d = sub(b, a), L = len(d), u = [d[0] / L, d[1] / L], nrm = [-u[1], u[0]], r = w / 2, pts = [];
    const ang0 = Math.atan2(nrm[1], nrm[0]);
    for (let i = 0; i <= n; i++) { const t = ang0 - Math.PI * i / n; pts.push([b[0] + r * Math.cos(t), b[1] + r * Math.sin(t)]); }
    for (let i = 0; i <= n; i++) { const t = ang0 + Math.PI - Math.PI * i / n; pts.push([a[0] + r * Math.cos(t), a[1] + r * Math.sin(t)]); }
    return pts;
  }
  // spoke windows of a wheel: n spokes of width w between the hub radius rh and the rim radius rr
  function windows(n, w, rh, rr, phase = 0, segs = 24) {
    const out = [];
    for (let k = 0; k < n; k++) {
      const a0 = phase + (k / n) * 2 * Math.PI, a1 = phase + ((k + 1) / n) * 2 * Math.PI;
      const pts = [];
      const off = w / 2;
      const ain = [a0 + Math.asin(off / rh), a1 - Math.asin(off / rh)], aout = [a0 + Math.asin(off / rr), a1 - Math.asin(off / rr)];
      for (let i = 0; i <= segs; i++) { const t = aout[0] + (aout[1] - aout[0]) * i / segs; pts.push([rr * Math.cos(t), rr * Math.sin(t)]); }
      for (let i = 0; i <= segs; i++) { const t = ain[1] - (ain[1] - ain[0]) * i / segs; pts.push([rh * Math.cos(t), rh * Math.sin(t)]); }
      out.push(pts);
    }
    return out;
  }
  // a plain spur gear outline (watch-style rounded teeth): z teeth, module m
  function gearPts(z, m, { add_ = 1.25, ded = 1.6, tipFrac = 0.42, rootFrac = 0.5, phase = 0 } = {}) {
    const rp = z * m / 2, ra = rp + add_ * m, rf = rp - ded * m, pts = [], pitch = 2 * Math.PI / z;
    for (let k = 0; k < z; k++) {
      const c = phase + k * pitch;                    // tooth centre
      const ht = pitch * tipFrac / 2, hp = pitch * 0.25, hr = pitch * rootFrac / 2;
      const seq = [[c - pitch / 2 + 0.0001, rf], [c - hp - (hr - hp) * 0.2, rf + (rp - rf) * 0.35], [c - hp, rp], [c - ht, ra - 0.25 * m],
        [c - ht * 0.45, ra], [c + ht * 0.45, ra], [c + ht, ra - 0.25 * m], [c + hp, rp], [c + hp + (hr - hp) * 0.2, rf + (rp - rf) * 0.35]];
      for (const [a, r] of seq) pts.push([r * Math.cos(a), r * Math.sin(a)]);
    }
    return pts;
  }
  const group = (name, parent = root) => { const g = new THREE.Group(); g.name = name; parent.add(g); return g; };
  const place = (obj, [x, y]) => { obj.position.set(x, 0, -y); return obj; };

  // --- plate, settings, banking pins ---------------------------------------------------------------------------------
  const plateG = group('plate');
  plateG.add(mesh(extrude(disc(12.8, 160), Z.plate[0], Z.plate[1], { segs: 160 }), 'plate', 'plate'));
  for (const c of [[0, 0], E, P, Bc]) {                       // jewel settings (chatons) on the plate
    const ch = mesh(cyl(0.34, 0, 0.04, 28), 'chaton', 'plate'); place(ch, c); plateG.add(ch);
    const jw = mesh(cyl(0.2, 0.04, 0.07, 20), 'ruby', 'plate'); place(jw, c); plateG.add(jw);
  }
  // banking pins: the stem (half width 0.125) rests on them at +/-7 deg, 1.0 mm out from the arbor
  const STEM_W = 0.25, BANK_D = 1.0, BANK_R = 0.055;
  for (const s of [1, -1]) {
    const ps = s * kin.K.bank * D2R, dir = [-Math.sin(ps), Math.cos(ps)], nrm = s > 0 ? [-Math.cos(ps), -Math.sin(ps)] : [Math.cos(ps), Math.sin(ps)];
    const c = add(P, add([dir[0] * BANK_D, dir[1] * BANK_D], [nrm[0] * (STEM_W / 2 + BANK_R), nrm[1] * (STEM_W / 2 + BANK_R)]));
    const b = mesh(cyl(BANK_R, Z.bank[0], Z.bank[1], 18), 'steel', 'plate'); place(b, c); plateG.add(b);
  }
  parts.plate = { group: plateG };

  // --- fourth wheel (112 teeth, m 0.06) with its pinion ---------------------------------------------------------------
  const fourthX = group('x_fourth'), fourth = group('fourth', fourthX);   // x_*: explode offset, inner: rotation
  {
    const pts = gearPts(112, 0.06);
    const s = poly(pts);
    for (const h of windows(4, 0.32, 0.62, 2.95, Math.PI / 4)) s.holes.push(holeOf(h));
    fourth.add(mesh(extrude(s, ...Z.fourth, { segs: 8 }), 'gold', 'fourth'));
    fourth.add(mesh(extrude(poly(gearPts(8, 0.07, { add_: 1.1, ded: 1.4, tipFrac: 0.5 })), ...Z.fourthPinion, { segs: 8 }), 'steel', 'fourth'));
    fourth.add(mesh(cyl(0.08, ...Z.fourthArbor), 'steel', 'fourth'));
    fourth.add(mesh(cyl(0.5, Z.fourth[1], Z.fourth[1] + 0.06, 32), 'steel', 'fourth'));   // collet on the wheel
  }
  place(fourthX, [0, 0]);
  parts.fourth = { group: fourth, x: fourthX, anchor: [2.2, -2.2, 0.5], seat: [0, 0] };

  // --- escape wheel: 15 club teeth (locking corner on the 2.425 circle, heel on 2.5 at +4.5 deg, locking face
  // undercut 24 deg so only the corner touches the stone), 4 spokes; 7-leaf pinion below -------------------------------
  const escX = group('x_escape'), esc = group('escape', escX);
  {
    const RL = kin.K.RL, RH = kin.K.RH, RR = 1.86, pts = [], teeth = [];
    const P2 = (r, a) => [r * Math.cos(a * D2R), r * Math.sin(a * D2R)];
    for (let k = 0; k < 15; k++) {
      const a = k * 24;                              // tooth k: locking corner at angle a in the wheel's own frame
      // locking face: from the corner inward, leaning back (counter-clockwise) 24 deg from the radius
      const T = P2(RL, a), u = [-Math.cos(a * D2R), -Math.sin(a * D2R)], tc = [-Math.sin(a * D2R), Math.cos(a * D2R)];
      const d = [u[0] * Math.cos(24 * D2R) + tc[0] * Math.sin(24 * D2R), u[1] * Math.cos(24 * D2R) + tc[1] * Math.sin(24 * D2R)];
      let s0 = 0, s1 = 1; for (let i = 0; i < 50; i++) { const m = (s0 + s1) / 2; if (len(add(T, [d[0] * m, d[1] * m])) > RR) s0 = m; else s1 = m; }
      const F0 = add(T, [d[0] * s0, d[1] * s0]), aF0 = Math.atan2(F0[1], F0[0]) / D2R;
      const aPrevBack = (k - 1) * 24 + 4.5 + 9.5;
      let a0 = aPrevBack, a1 = aF0; while (a1 < a0) a1 += 360;
      for (let i = 0; i <= 8; i++) pts.push(P2(RR, a0 + (a1 - a0) * i / 8));
      // the tooth itself: face root -> corner -> club (impulse plane) -> heel -> concave back -> root
      const tp = [F0, add(T, [d[0] * 0.02, d[1] * 0.02]), T];
      const Hh = P2(RH, a + 4.5);
      for (let i = 1; i <= 4; i++) { const f = i / 4; tp.push([T[0] + (Hh[0] - T[0]) * f, T[1] + (Hh[1] - T[1]) * f]); }
      tp.push(P2(RH - 0.025, a + 4.5 + 0.6));
      const B0 = P2(RR, a + 4.5 + 9.5), C = P2(2.13 + (RH - 2.5) * 0.5, a + 4.5 + 2.2), Hb = P2(RH - 0.03, a + 4.5 + 0.9);
      for (let i = 1; i <= 7; i++) { const t = i / 7, q = (1 - t) * (1 - t), w = 2 * t * (1 - t), e = t * t;
        tp.push([q * Hb[0] + w * C[0] + e * B0[0], q * Hb[1] + w * C[1] + e * B0[1]]); }
      pts.push(...tp);
      // the tooth mesh closes below the root circle, inside the rim, so tooth and rim read as one part
      const aB0 = a + 14, aF = Math.atan2(F0[1], F0[0]) / D2R + (a > 180 ? 360 : 0);
      const tooth = [...tp, P2(RR - 0.06, aB0), P2(RR - 0.06, aF)];
      teeth.push(tooth);
    }
    const s = poly(pts);
    plan.esc = pts;
    // body: the rim to the root circle, 4 spokes, hub; then the 15 teeth as their own meshes (one can take the accent)
    const body = disc(RR, 15 * 24, windows(4, 0.2, 0.42, 1.6, Math.PI / 4 + 0.13));
    esc.add(mesh(extrude(body, ...Z.esc, { segs: 1 }), 'steel', 'escape'));
    const toothMeshes = [];
    teeth.forEach((tp, k) => {
      const ar = (tp[1][0] - tp[0][0]) * (tp[2][1] - tp[0][1]) - (tp[2][0] - tp[0][0]) * (tp[1][1] - tp[0][1]);
      const m = mesh(extrude(poly(tp), ...Z.esc, { segs: 1 }), 'steel', 'escape', { tooth: k });
      esc.add(m); toothMeshes.push(m);
    });
    plan.toothMeshes = toothMeshes;
    void s;
    esc.add(mesh(extrude(poly(gearPts(7, 0.06, { add_: 0.9, ded: 1.5, tipFrac: 0.55 })), ...Z.escPinion, { segs: 6 }), 'steel', 'escape', { pinion: true }));
    esc.add(mesh(cyl(0.07, ...Z.escArbor), 'steel', 'escape'));
    esc.add(mesh(cyl(0.3, Z.esc[1], Z.esc[1] + 0.05, 28), 'steel', 'escape'));
    // one tooth carries a dot in the accent colour so the 12 deg step reads forward (spec render note)
    const dot_ = mesh(cyl(0.08, Z.esc[1], Z.esc[1] + 0.004, 16), 'mark', 'escape'); dot_.position.set(2.2, 0, 0); esc.add(dot_);
  }
  place(escX, E);
  parts.escape = { group: esc, x: escX, anchor: [-2.0, -1.4, 0.92], seat: E };

  // --- pallet fork (lever) and its two stones, built in the lever frame (origin on the pallet arbor, stem toward +y) --
  const forkX = group('x_fork'), fork = group('fork', forkX);
  const toLev = p => sub(p, P);
  const stones = {};
  {
    const LZ = Z.lever;
    // stones: locking face through S (normal n), impulse face S -> Sl, back edge parallel to the locking face
    for (const k of ['e', 'x']) {
      const st = G.st[k], S = toLev(st.S), Sl = toLev(st.Sl), n = st.n;
      let e = [-n[1], n[0]]; if (dot(e, sub(st.S, E)) < 0) e = [-e[0], -e[1]];          // along the face, away from the wheel
      const Lst = 0.95, w = dot(sub(Sl, S), n);                                       // signed width across the face
      const Sb = add(S, [e[0] * Lst, e[1] * Lst]), Slb = add(S, add([e[0] * Lst, e[1] * Lst], [n[0] * w, n[1] * w]));
      // tip: the impulse face from S to Sl, then back along the far side to the arm
      const back = add(Sl, [e[0] * (Lst - dot(sub(Sl, S), e)), e[1] * (Lst - dot(sub(Sl, S), e))]);
      const pts = [S, Sl, back, Sb];
      const area = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1]);
      const sh = poly(area > 0 ? pts : pts.slice().reverse());
      plan.stones[k] = pts;
      const m = mesh(extrude(sh, ...Z.stone, { segs: 1 }), 'ruby', 'fork', { stone: k });
      fork.add(m); stones[k] = m;
      // the arm that holds the stone: from the arbor hub to the stone's back half
      const mid = add(S, add([e[0] * (Lst * 0.62), e[1] * (Lst * 0.62)], [n[0] * w / 2, n[1] * w / 2]));
      fork.add(mesh(extrude(poly(bar([0, 0], mid, 0.42)), ...LZ, { segs: 1 }), 'steel', 'fork'));
      // a jaw around the stone's back end
      const jaw = [add(Sb, [-n[0] * 0.06 * Math.sign(w), -n[1] * 0.06 * Math.sign(w)]), add(Slb, [n[0] * 0.06 * Math.sign(w), n[1] * 0.06 * Math.sign(w)])];
      const j0 = add(jaw[0], [-e[0] * 0.45, -e[1] * 0.45]), j1 = add(jaw[1], [-e[0] * 0.45, -e[1] * 0.45]);
      const jp = [j0, jaw[0], jaw[1], j1];
      const ja = (jp[1][0] - jp[0][0]) * (jp[2][1] - jp[0][1]) - (jp[2][0] - jp[0][0]) * (jp[1][1] - jp[0][1]);
      fork.add(mesh(extrude(poly(ja > 0 ? jp : jp.slice().reverse()), ...LZ, { segs: 1 }), 'steel', 'fork'));
    }
    // hub, stem, fork head with two horns and the slot (0.33 mm), guard pin under the slot mouth
    fork.add(mesh(extrude(poly(circ(0.34, 40)), ...LZ, { segs: 1 }), 'steel', 'fork'));
    fork.add(mesh(extrude(poly(bar([0, 0], [0, 2.55], STEM_W)), ...LZ, { segs: 1 }), 'steel', 'fork'));
    // slot walls straight from 2.61 to 2.91 mm (the jewel touches them between 2.78 and 2.89), then the horns flare out
    // so the jewel can sweep in at the mouth (checked in src/framecheck.mjs over whole beats)
    const sw = kin.K.slot / 2, y0 = 2.45, yb = 2.62;
    const bot = [[-0.47, y0], [0.47, y0], [0.47, yb], [-0.47, yb]];
    fork.add(mesh(extrude(poly(bot), ...LZ, { segs: 1 }), 'steel', 'fork'));
    const horn = [[sw, yb - 0.01], [0.47, yb - 0.01], [0.52, 2.80], [0.55, 2.98], [0.50, 3.10], [0.44, 3.12], [sw + 0.1575, 3.03], [sw, 2.91]];
    plan.horns = [horn, horn.map(([x, y]) => [-x, y]).reverse()]; plan.slotBottom = bot;
    for (const hp of plan.horns) fork.add(mesh(extrude(poly(hp), ...LZ, { segs: 1 }), 'steel', 'fork'));
    // dart plate under the slot (below the jewel's tip) carrying the guard pin, which works against the safety roller
    fork.add(mesh(extrude(poly([[-0.14, 2.5], [0.14, 2.5], [0.14, 3.12], [-0.14, 3.12]]), 0.90, LZ[0], { segs: 1 }), 'steel', 'fork'));
    const gp = mesh(cyl(0.03, Z.guard[0], 0.90, 12), 'steel', 'fork'); gp.position.set(0, 0, -3.10); fork.add(gp);
    fork.add(mesh(cyl(0.07, ...Z.leverArbor), 'steel', 'fork'));
  }
  place(forkX, P);
  parts.fork = { group: fork, x: forkX, anchor: [-3.57 + 0.0, 2.8 + 1.4, 1.16], stones, seat: P };

  // --- double roller: safety roller (passing crescent toward the jewel), pipe, impulse roller, impulse jewel ----------
  const balX = group('x_balance');                              // roller, balance and hairspring explode as one coaxial group
  const rollX = group('x_roller', balX), roller = group('roller', rollX);
  const r = kin.K.r;
  {
    // safety roller r 0.43 with a crescent (circle r 0.20 centred 0.42 out toward the jewel, at -y)
    const sp = [];
    for (let i = 0; i < 96; i++) {
      const t = (i / 96) * 2 * Math.PI, p = [0.43 * Math.cos(t), 0.43 * Math.sin(t)];
      const c = [0, -0.46], dd = len(sub(p, c));
      if (dd < 0.2) { const k = 0.2 / dd; sp.push(add(c, [(p[0] - c[0]) * k, (p[1] - c[1]) * k])); } else sp.push(p);
    }
    roller.add(mesh(extrude(poly(sp), ...Z.safety, { segs: 1 }), 'steel', 'roller'));
    roller.add(mesh(cyl(0.22, ...Z.pipe, 28), 'steel', 'roller'));
    const imp = mesh(extrude(disc(0.875, 72), ...Z.impulse, { segs: 1 }), 'steel', 'roller', { ghostable: true }); roller.add(imp);
    // impulse jewel: elliptical section 0.30 x 0.20 mm, hanging from the roller into the slot (at -y when theta = 0)
    const ell = []; for (let i = 0; i < 40; i++) { const t = i / 40 * 2 * Math.PI; ell.push([kin.K.jewelA * Math.cos(t), -r + kin.K.jewelB * Math.sin(t)]); }
    const jw = mesh(extrude(poly(ell), ...Z.jewel, { segs: 1 }), 'ruby', 'roller', { impulseJewel: true }); roller.add(jw);
    parts.roller = { group: roller, x: rollX, impulse: imp, jewel: jw, anchor: null, seat: Bc };
  }
  // --- balance: smooth rim, two arms, hub on the staff ---------------------------------------------------------------
  const balRX = group('x_bal', balX), bal = group('balance', balRX);
  {
    bal.add(mesh(extrude(disc(4.75, 160, [circ(4.35, 160)]), ...Z.balRim, { segs: 160 }), 'bronze', 'balance', { ghostable: true }));
    bal.add(mesh(extrude(poly(bar([-4.45, 0], [4.45, 0], 0.45)), ...Z.balArm, { segs: 1 }), 'bronze', 'balance', { ghostable: true }));
    bal.add(mesh(cyl(0.38, ...Z.balHub, 32), 'bronze', 'balance', { ghostable: true }));
    bal.add(mesh(cyl(0.06, ...Z.staff, 12), 'steel', 'balance', { ghostable: true }));
  }
  // --- hairspring: 13 turns, r 0.45 -> 3.0, blade 0.033 x 0.15, outer end in the stud at 30 deg -----------------------
  const hsX = group('x_spring', balX), hs = group('hairspring', hsX);
  const SPR = { turns: 13, rin: 0.45, rout: 3.0, t: 0.033, a_out: 30, n: 13 * 72 };
  const springGeo = new THREE.BufferGeometry();
  {
    const n = SPR.n + 1, pos = new Float32Array(n * 4 * 3), idx = [];
    for (let i = 0; i < n - 1; i++) {
      const a = i * 4, b = (i + 1) * 4;
      // verts per point: 0 inner-bottom, 1 inner-top, 2 outer-top, 3 outer-bottom
      idx.push(a + 0, b + 0, b + 1, a + 0, b + 1, a + 1);     // inner wall
      idx.push(a + 3, a + 2, b + 2, a + 3, b + 2, b + 3);     // outer wall
      idx.push(a + 1, b + 1, b + 2, a + 1, b + 2, a + 2);     // top
      idx.push(a + 0, a + 3, b + 3, a + 0, b + 3, b + 0);     // bottom
    }
    springGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    springGeo.setIndex(idx);
    const sm = mesh(springGeo, 'spring', 'hairspring'); sm.castShadow = false; sm.frustumCulled = false; hs.add(sm);
    hs.userData.spring = sm;
  }
  const collet = group('collet', hs);
  collet.add(mesh(cyl(0.45, ...Z.collet, 32), 'steel', 'hairspring'));
  const studP = [SPR.rout * Math.cos(SPR.a_out * D2R), SPR.rout * Math.sin(SPR.a_out * D2R)];
  { const st = mesh(new THREE.BoxGeometry(0.42, Z.stud[1] - Z.stud[0], 0.3), 'steel', 'hairspring'); st.position.set(studP[0] + 0.12, (Z.stud[0] + Z.stud[1]) / 2, -studP[1]); hs.add(st); }
  place(balX, Bc);
  parts.balance = { group: bal, x: balRX, anchor: [Bc[0] - 4.6, Bc[1] - 1.2, 2.0], seat: Bc };
  parts.hairspring = { group: hs, x: hsX, collet, anchor: [Bc[0] + 2.2, Bc[1] - 1.6, 2.35], seat: Bc };
  parts.roller.anchor = [Bc[0], Bc[1] - r, 1.1];
  parts.balX = balX;
  function updateSpring(theta) {                                   // theta (rad): the inner end turns with the balance
    const pos = springGeo.attributes.position.array, n = SPR.n;
    const h0 = Z.spring[0], h1 = Z.spring[1], ht = SPR.t / 2;
    for (let i = 0; i <= n; i++) {
      const s = i / n, rr = SPR.rin + (SPR.rout - SPR.rin) * s;
      const a = SPR.a_out * D2R + 2 * Math.PI * SPR.turns * (s - 1) + theta * (1 - s);
      const c = Math.cos(a), sn = Math.sin(a);
      const ri = rr - ht, ro = rr + ht, o = i * 12;
      // spec (x, y, z) -> world (x, z, -y)
      pos[o] = ri * c; pos[o + 1] = h0; pos[o + 2] = -ri * sn;
      pos[o + 3] = ri * c; pos[o + 4] = h1; pos[o + 5] = -ri * sn;
      pos[o + 6] = ro * c; pos[o + 7] = h1; pos[o + 8] = -ro * sn;
      pos[o + 9] = ro * c; pos[o + 10] = h0; pos[o + 11] = -ro * sn;
    }
    springGeo.attributes.position.needsUpdate = true;
    springGeo.computeVertexNormals();
    springGeo.computeBoundingSphere();
  }
  updateSpring(0);

  // --- bridges: train wheel bridge, pallet bridge, balance cock (plain, no engraving), blued screws ---------------------
  const bridgesX = group('x_bridges');
  const bridges = [];
  {
    const tb = group('trainBridge', bridgesX);
    const tbS = poly(bar([-3.57, 0], [0, 0], 1.25)); tb.add(mesh(extrude(tbS, ...Z.trainBridge, { segs: 1 }), 'bridge', 'bridges'));
    tb.add(mesh(extrude(poly(bar([-1.8, -0.2], [-1.2, -8.6], 2.2)), ...Z.trainBridge, { segs: 1 }), 'bridge', 'bridges'));
    const pb = group('palletBridge', bridgesX);
    pb.add(mesh(extrude(poly(bar(P, [-8.9, 3.4], 0.95)), ...Z.palletBridge, { segs: 1 }), 'bridge', 'bridges'));
    const ck = group('cock', bridgesX);
    const far = [Bc[0] + 8.0 * Math.cos(30 * D2R), Bc[1] + 8.0 * Math.sin(30 * D2R)];
    ck.add(mesh(extrude(poly(bar(Bc, far, 1.7)), ...Z.cock, { segs: 1 }), 'bridge', 'bridges'));
    ck.add(mesh(extrude(disc(1.15, 48), ...Z.cock, { segs: 1 }), 'bridge', 'bridges').translateX(Bc[0]).translateZ(-Bc[1]));
    const sc = (c, zt) => { const m = mesh(cyl(0.42, zt, zt + 0.12, 24), 'screw', 'bridges'); place(m, c); m.position.y = 0; return m; };
    tb.add(sc([-1.75, 0], Z.trainBridge[1])); tb.add(sc([-1.3, -7.4], Z.trainBridge[1]));
    pb.add(sc([-7.9, 3.2], Z.palletBridge[1]));
    ck.add(sc([far[0] - 1.0 * Math.cos(30 * D2R), far[1] - 1.0 * Math.sin(30 * D2R)], Z.cock[1]));
    for (const [g, c, z] of [[tb, E, Z.trainBridge[1]], [tb, [0, 0], Z.trainBridge[1]], [pb, P, Z.palletBridge[1]], [ck, Bc, Z.cock[1]]]) {
      const jw = mesh(cyl(0.16, z, z + 0.03, 20), 'ruby', 'bridges'); place(jw, c); g.add(jw);
    }
    bridges.push(tb, pb, ck);
  }
  parts.bridges = { group: bridgesX, list: bridges };

  // --- pose -----------------------------------------------------------------------------------------------------------
  // s: kinematic state from kin.state(w); ex: explode fractions {fourth, escape, fork, roller, balance, hairspring, bridges[]}
  // exploded offsets (dx, dy, dz): the spec's dx, dy; its dz (1.2 ... 19 mm) compressed to about 0.6x so the parts read
  // larger in the orbit (first stills: a 21 mm stack of 5-9 mm parts left them too small); order and spacing unchanged
  const OFF = {
    fourth: [0.6, -0.6, 0.9], escape: [-0.6, -0.6, 2.4], fork: [0, 0.6, 4.4],
    roller: [-1.2, 1.8, 6.8], balance: [-1.2, 1.8, 9.2], hairspring: [-1.2, 1.8, 11.6], bridges: [0, 0, 45],
  };
  const setOff = (obj, base, o, f) => { obj.position.set(base[0] + o[0] * f, o[2] * f, -(base[1] + o[1] * f)); };
  function pose(s, ex = {}) {
    // rotations: escape wheel clockwise by phi; fourth wheel counter-clockwise phi/16 (7/112); lever psi; balance theta
    const phiE = -(s.phi) * D2R;
    esc.rotation.y = phiE + ESC_PHASE;
    fourth.rotation.y = (s.phi / 16) * D2R + FOURTH_PHASE;
    fork.rotation.y = s.psi * D2R;
    const th = s.theta * D2R;
    roller.rotation.y = th; bal.rotation.y = th; collet.rotation.y = th;
    updateSpring(th);
    setOff(fourthX, [0, 0], OFF.fourth, ex.fourth || 0);
    setOff(escX, E, OFF.escape, ex.escape || 0);
    setOff(forkX, P, OFF.fork, ex.fork || 0);
    // the balance group: one coaxial stack (roller, balance, hairspring), each to its own height
    const fb = ex.balance || 0;
    balX.position.set(Bc[0] + OFF.balance[0] * fb, 0, -(Bc[1] + OFF.balance[1] * fb));
    rollX.position.set(0, OFF.roller[2] * (ex.roller ?? fb), 0);
    balRX.position.set(0, OFF.balance[2] * fb, 0);
    hsX.position.set(0, OFF.hairspring[2] * (ex.hairspring ?? fb), 0);
    (ex.bridges || [0, 0, 0]).forEach((f, i) => bridges[i].position.set(0, OFF.bridges[2] * f, 0));
  }
  // tooth 0's locking corner sits at angle 0 in the wheel's own frame; at phi = 0 the entry stone holds a tooth at
  // aRestE: turn the wheel so that a tooth is there (tooth k at k*24 deg; 120 = 5 x 24, so offset = aRestE - 120)
  const ESC_PHASE = (kin.R.aRestE - 120) * D2R;
  // fourth wheel phase: put a tooth gap on the line of centres toward the escape pinion (cosmetic mesh)
  const FOURTH_PHASE = Math.PI / 112;
  // world point of an anchor that rides on a part (leader lines). Anchors are spec points of the assembled, unturned
  // part; they are carried by the part's turning group, so a dot on the fork stays on the stem and the jewel's dot on
  // the jewel.
  const ROT = { fourth, escape: esc, fork, roller, balance: bal, hairspring: hs };
  function anchorWorld(id) {
    const p = parts[id]; if (!p || !p.anchor) return null;
    const [x, y, z] = p.anchor, seat = p.seat || [0, 0], obj = ROT[id] || p.group;
    obj.updateWorldMatrix(true, false);
    return new THREE.Vector3(x - seat[0], z, -(y - seat[1])).applyMatrix4(obj.matrixWorld);
  }
  return { root, meshes, parts, pose, anchorWorld, plan, ESC_PHASE, OFF, Z, SPR, updateSpring, groups: { esc, fourth, fork, roller, bal, hs, balX } };
}

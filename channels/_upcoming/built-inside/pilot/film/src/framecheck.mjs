// Offline checks without a browser (`node src/framecheck.mjs`): builds the model with three.js in node and tests
// (1) stones against the escape wheel teeth through whole beats (2D, plan view): any overlap is a modelling error;
// (2) the jewel against the fork slot and horns; (3) framing (see timeline checks further down, when present).
import * as THREE from '/root/lemo-opuscar/node_modules/three/build/three.module.js';
import { makeKin, D2R, rot, add, sub } from './kin.js';
import { buildModel } from './model.js';
const kin = makeKin();
const M = buildModel(THREE, kin);
const { E, P } = kin.geom;
function inside(pt, poly) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi) c = !c;
  }
  return c;
}
function distToPoly(pt, poly) {
  let best = 1e9;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[j], b = poly[i], ab = sub(b, a), ap = sub(pt, a);
    const t = Math.max(0, Math.min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / (ab[0] ** 2 + ab[1] ** 2 || 1)));
    const d = Math.hypot(ap[0] - ab[0] * t, ap[1] - ab[1] * t); if (d < best) best = d;
  }
  return best;
}
// densify a polygon's edges so vertex-in-polygon tests catch edge crossings
const dens = (poly, step = 0.01) => { const o = []; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step)); for (let k = 0; k < n; k++) o.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); } return o; };
const escD = dens(M.plan.esc), stD = { e: dens(M.plan.stones.e), x: dens(M.plan.stones.x) };
let worst = { d: 0 }, minGap = { d: 9 };
for (let w = -0.0625; w < 0.1875; w += 0.00002) {
  const s = kin.state(w);
  const a = -s.phi * D2R + M.ESC_PHASE;                  // wheel turn (rad, CCW +)
  const wheel = escD.map(p => add(E, rot(p, a)));
  const wheelPoly = M.plan.esc.map(p => add(E, rot(p, a)));
  for (const k of ['e', 'x']) {
    const stone = stD[k].map(p => add(P, rot(sub(p, [0, 0]), s.psi * D2R)));
    const stonePoly = M.plan.stones[k].map(p => add(P, rot(p, s.psi * D2R)));
    for (const p of stone) if (inside(p, wheelPoly)) { const d = distToPoly(p, wheelPoly); if (d > worst.d) worst = { d, w, k, phase: s.phase, tau: s.tau, who: 'stone pt in tooth' }; }
    for (const p of wheel) if (inside(p, stonePoly)) { const d = distToPoly(p, stonePoly); if (d > worst.d) worst = { d, w, k, phase: s.phase, tau: s.tau, who: 'tooth pt in stone' }; }
  }
}
console.log('max stone/tooth overlap (mm):', worst.d.toFixed(4), JSON.stringify(worst));
// (2) impulse jewel against the fork (slot sides, slot bottom, horns) and the guard pin against the safety roller,
// through two whole beats including the free swing
{
  const sw = kin.K.slot / 2, r = kin.K.r, Bc = kin.geom.Bc;
  const horns = M.plan.horns, bottom = M.plan.slotBottom;
  let worstJ = 0, at = null, minGuard = 9, guardAt = null;
  for (let w = -0.0625; w < 0.1875; w += 0.00001) {
    const s = kin.state(w), th = s.theta * D2R, ps = s.psi * D2R;
    const jew = []; for (let i = 0; i < 48; i++) { const t = i / 48 * 2 * Math.PI; jew.push(add(Bc, rot([kin.K.jewelA * Math.cos(t), -r + kin.K.jewelB * Math.sin(t)], th))); }
    for (const pl of [...horns, bottom]) {
      const wp = pl.map(p => add(P, rot(p, ps)));
      for (const q of jew) if (inside(q, wp)) { const d = distToPoly(q, wp); if (d > worstJ) { worstJ = d; at = { tau: s.tau.toFixed(3), phase: s.phase, k: s.k }; } }
    }
    // guard pin (r 0.03 at 3.2 on the stem) against the safety roller (r 0.43, crescent r 0.20 centred 0.46 out at the jewel)
    const g = add(P, rot([0, 3.10], ps)), gl = rot(sub(g, Bc), -th);          // pin centre in the roller frame
    const dC = Math.hypot(gl[0], gl[1]), dN = Math.hypot(gl[0], gl[1] + 0.46), inNotch = dN < 0.2;
    const clear = Math.max(dC - 0.43, 0.2 - dN) - 0.03;                          // clear: outside the disc or inside the crescent
    if (clear < minGuard) { minGuard = clear; guardAt = { tau: s.tau.toFixed(3), phase: s.phase, inNotch, dC: dC.toFixed(3) }; }
  }
  console.log('max jewel overlap with fork (mm):', worstJ.toFixed(4), JSON.stringify(at));
  console.log('min guard pin clearance (mm, negative = collision):', minGuard.toFixed(4), JSON.stringify(guardAt));
}
// (3) hero framing: project parts at key times with the film's camera (16:9) and print screen boxes in % of the frame
{
  const { heroTimeline, camPose } = await import('./timeline.js');
  const TL = heroTimeline(kin);
  const Wd = 1920, Hd = 1080;
  const cam = new THREE.PerspectiveCamera(26, Wd / Hd, 0.5, 2000);
  const box = new THREE.Box3(), v = new THREE.Vector3();
  const pick = names => M.root.children.filter(o => names.includes(o.name));
  const sbox = objs => {
    let x0 = 9, y0 = 9, x1 = -9, y1 = -9;
    for (const o of objs) o.traverse(m => {
      if (!m.isMesh || !m.visible) return;
      const pos = m.geometry.attributes.position; m.updateWorldMatrix(true, false);
      for (let i = 0; i < pos.count; i += 7) { v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld).project(cam); if (v.z > 1) continue; x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, v.y); y1 = Math.max(y1, v.y); }
    });
    return `x ${(50 + 50 * x0).toFixed(0)}-${(50 + 50 * x1).toFixed(0)}% y ${(50 - 50 * y1).toFixed(0)}-${(50 - 50 * y0).toFixed(0)}%`;
  };
  const pt = (spec) => { v.set(spec[0], spec[2], -spec[1]).project(cam); return `(${(50 + 50 * v.x).toFixed(0)}%, ${(50 - 50 * v.y).toFixed(0)}%)`; };
  for (const t of [0, 5, 8, 12, 15, 20, 26.9, 28.5, 30, 31, 35, 38, 42, 43.5, 45]) {
    const w = TL.W(t), s = kin.state(w), ex = TL.explode(t), c = TL.camera(t), p = camPose(c);
    M.pose(s, ex); M.root.updateMatrixWorld(true);
    cam.fov = c.fov; cam.position.set(...p.pos); cam.lookAt(...p.tg); cam.clearViewOffset();
    if (c.vx) cam.setViewOffset(Wd, Hd, c.vx * Wd, 0, Wd, Hd);
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    const mech = sbox(pick(['x_fourth', 'x_escape', 'x_fork', 'x_balance']));
    const plate = sbox(pick(['plate']));
    const extra = t >= 30 && t <= 42 ? ` | E ${pt([...kin.geom.E, 0.9])} P ${pt([...kin.geom.P, 1.1])} Bc ${pt([...kin.geom.Bc, 1.3])} entry stone ${pt([-4.78, 2.1, 1.0])} exit stone ${pt([-2.36, 2.1, 1.0])}` : '';
    console.log(`t ${String(t).padStart(4)} w ${w.toFixed(5)} ${s.phase.padEnd(7)} theta ${s.theta.toFixed(0).padStart(5)} | mech ${mech} | plate ${plate}${extra}`);
  }
}
// (4) Short framing (1080x1920): where the key points sit in each shot; the caption band is y 61-68 %, the safe area
// is x 6-88 %, y 12-80 % (phone UI covers the rest)
{
  const { shortTimeline, camPose } = await import('./timeline.js');
  const S = shortTimeline(kin, []);
  const cam = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.5, 2000), v = new THREE.Vector3();
  const pt = (spec) => { v.set(spec[0], spec[2], -spec[1]).project(cam); return `(${(50 + 50 * v.x).toFixed(0)},${(50 - 50 * v.y).toFixed(0)})`; };
  const c = S.cues, mid = (i) => (c[i] + c[i + 1]) / 2;
  const shots = [['MV hook', 1.0], ['WV clock', mid(2)], ['TR spring', mid(3)], ['FV jewels', mid(4)], ['W2 freezes', mid(5)],
    ['RV not a gear', mid(7)], ['BV swings', mid(9)], ['M2 slow', mid(10)], ['FT ruby pin', mid(11)], ['FB tooth slides', c[12] + 0.3],
    ['FW half a tooth', mid(13)], ['FB hits', mid(14)], ['M2 7 ms', mid(15)], ['MV locked', S.DUR - 0.1]];
  for (const [name, t] of shots) {
    const cc = S.camera(t), p = camPose(cc);
    cam.fov = cc.fov; cam.position.set(...p.pos); cam.lookAt(...p.tg); cam.clearViewOffset(); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    console.log(`short ${name.padEnd(16)} t ${t.toFixed(1).padStart(5)} | E ${pt([...kin.geom.E, 0.9])} P ${pt([...kin.geom.P, 1.1])} Bc ${pt([...kin.geom.Bc, 1.3])} jewel ${pt([kin.geom.Bc[0], kin.geom.Bc[1] - kin.geom.r, 1.2])} stones ${pt([-4.78, 2.1, 1.0])} ${pt([-2.36, 2.1, 1.0])} 4th ${pt([0, 0, 0.5])} balRim+x ${pt([kin.geom.Bc[0] + 4.75, kin.geom.Bc[1], 1.8])}`);
  }
}

// Numbers for the pilot report and the check corrections: `node src/kincheck.mjs`.
import { makeKin, R2D } from './kin.js';
const k = makeKin();
const R = k.R, f = x => (typeof x === 'number' ? +x.toFixed(4) : x);
console.log('impulse radius r (mm, solved for 50 deg lift):', f(R.r));
console.log('lift (deg):', f(R.lift), ' balance angles: unlock start', f(R.thUS), 'unlock end', f(R.thUE), 'impulse end', f(R.thIE));
console.log('times from centre (ms): unlock start', f(R.tUS), 'unlock end', f(R.tUE), 'impulse end', f(R.tIE), 'drop end', f(R.tDE), 'lock end', f(R.tRE));
console.log('lift duration (ms):', f(R.liftMs));
console.log('recoil while unlocking (deg of wheel): entry', f(R.recoilE), 'exit', f(R.recoilX));
console.log('rest wheel angles (deg): entry tooth corner at', f(R.aRestE), ' exit tooth corner at', f(R.aRestX));
console.log('advance per beat (deg): entry beat', f(R.adv1), 'exit beat', f(R.adv2), 'sum', f(R.adv1 + R.adv2));
console.log('impulse wheel travel (deg): entry', f(R.impTravelE), 'exit', f(R.impTravelX));
console.log('lever split on tooth plane / stone face (deg): entry', R.splitE.map(f), 'exit', R.splitX.map(f));
console.log('stone width across locking face (mm): entry', f(k.geom.st.e.width), 'exit', f(k.geom.st.x.width));
console.log('impulse face length (mm): entry', f(k.geom.st.e.faceLen), 'exit', f(k.geom.st.x.faceLen));
// sample a beat
const rows = [];
for (let w = -0.0625; w <= 0.0625 + 1e-9; w += 0.0005) {
  const s = k.state(w);
  if (s.phase !== 'rest' && s.phase !== 'free') rows.push([+(s.tau).toFixed(2), s.phase, s.sub || '', +s.theta.toFixed(2), +s.psi.toFixed(3), +s.rel.toFixed(3)]);
}
console.log('tau_ms phase sub theta psi wheel_rel');
for (const r of rows) console.log(r.join(' '));
// continuity across a whole second: max per-ms jump of phi and psi
let mj = 0, mp = 0, prev = k.state(0);
for (let w = 0.0001; w < 1.0; w += 0.0001) {
  const s = k.state(w);
  mj = Math.max(mj, Math.abs(s.phi - prev.phi)); mp = Math.max(mp, Math.abs(s.psi - prev.psi)); prev = s;
}
console.log('max step per 0.1 ms over 1 s: wheel', f(mj), 'deg, lever', f(mp), 'deg');
const s1 = k.state(1.0), s0 = k.state(0);
console.log('wheel turn in 1 s (deg):', f(s1.phi - s0.phi), '(expected 8 beats x 12 = 96 deg if 15 teeth: 360/15/2 per beat)');

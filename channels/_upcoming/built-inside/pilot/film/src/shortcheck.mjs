// Short timeline facts for short_build.py (plain node, no browser): duration, caption and camera change times, lock
// events with the playback speed at each, and the loop check (first and last frame show the same pose).
//   node src/shortcheck.mjs [cue,cue,...]      (17 sentence starts and the narration end, seconds; none = estimated)
import { makeKin } from './kin.js';
import { shortTimeline, SHORT_CARDS, SHORT_SENTENCES } from './timeline.js';

const cues = (process.argv[2] || '').split(',').filter(Boolean).map(Number);
const kin = makeKin();
const S = shortTimeline(kin, cues);
const R = kin.R;
const s = S.cues;
const at = (i, f) => s[i] + f * (s[i + 1] - s[i]);

// t where the watch time reaches w (W is monotone): bisection
function tOf(w) {
  let a = 0, b = S.DUR;
  if (w < S.W(a) || w > S.W(b)) return null;
  for (let i = 0; i < 60; i++) { const m = (a + b) / 2; if (S.W(m) < w) a = m; else b = m; }
  return (a + b) / 2;
}
const k0 = Math.ceil(S.W(0) * 8), k1 = Math.floor(S.W(S.DUR) * 8);
const locks = [];
for (let k = k0; k <= k1; k++) {
  const t = tOf(k / 8 + R.tDE / 1000);
  if (t !== null) locks.push({ t: +t.toFixed(4), beat: k, speed: +S.speed(t).toPrecision(3) });
}
// picture changes: caption cards and camera cuts
const cards = SHORT_CARDS.map(([i, f]) => +(f ? at(i, f) : s[i]).toFixed(3));
const cuts = [];
let prev = JSON.stringify(S.camera(0));
for (let t = 1 / 30; t < S.DUR; t += 1 / 30) {
  const c = S.camera(t), j = JSON.stringify({ az: c.az, el: c.el, tg: c.tg });
  if (j !== JSON.stringify({ az: JSON.parse(prev).az, el: JSON.parse(prev).el, tg: JSON.parse(prev).tg })) cuts.push(+t.toFixed(3));
  prev = JSON.stringify(c);
}
const changes = [...new Set([0, ...cards, ...cuts, S.DUR].map(x => +x.toFixed(2)))].sort((a, b) => a - b);
let maxGap = 0, gapAt = 0;
for (let i = 1; i < changes.length; i++) if (changes[i] - changes[i - 1] > maxGap) { maxGap = changes[i] - changes[i - 1]; gapAt = changes[i - 1]; }
const a = kin.state(S.W(0)), b = kin.state(S.W(S.DUR - 1e-6));
const loop = { theta: [+a.theta.toFixed(2), +b.theta.toFixed(2)], psi: [+a.psi.toFixed(3), +b.psi.toFixed(3)],
  phiMod24: [+(a.phi % 24).toFixed(3), +(b.phi % 24).toFixed(3)] };
loop.ok = Math.abs(loop.theta[0] - loop.theta[1]) < 0.5 && Math.abs(loop.psi[0] - loop.psi[1]) < 0.01 && Math.abs(loop.phiMod24[0] - loop.phiMod24[1]) < 0.05;
console.log(JSON.stringify({
  dur: S.DUR, sentences: SHORT_SENTENCES.length, cues: s, cards, cuts, maxPictureGap: +maxGap.toFixed(2), maxPictureGapAt: gapAt,
  freeze: { beat: S.freezeBeat, unlockAt: +S.tU.toFixed(3), speed: `1/${Math.round(1 / S.vF)}` },
  macro: { beat: S.macroBeat, dropAt: +S.tDrop.toFixed(3) }, locks, loop,
}));

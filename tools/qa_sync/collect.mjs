// Sync QA collector: loads each chapter of a prepped iso renderer in headless chromium and records, every 0.5 s, the
// on-screen text (window.TEXTS), plus acts, build events and captions, to <dir>/data/chNN.json, and one frame per act
// to <dir>/frames/. Run it through tools/qa_sync/run.sh, which preps a scratch copy and serves it.
//   QA_URL=http://127.0.0.1:<port>/iso/index.html node collect.mjs <dir> ch01 ch02 ...
import { chromium } from '/root/lemo-opuscar/node_modules/playwright-core/index.mjs';
import fs from "fs";
const T = process.argv[2], chs = process.argv.slice(3);
fs.mkdirSync(`${T}/data`, { recursive: true }); fs.mkdirSync(`${T}/frames`, { recursive: true });
const b = await chromium.launch();
for (const ch of chs) {
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => console.log(ch, 'ERR', e.message));
  await p.goto(`${process.env.QA_URL || 'http://127.0.0.1:8112/iso/index.html'}?ch=${ch}`); await p.waitForFunction(() => window.READY, null, { timeout: 120000 });
  const base = await p.evaluate(() => ({ dur: window.DUR, acts: window.ACTS, ev: window.EV, caps: window.CAPS }));
  const samples = await p.evaluate(dur => { const out = []; for (let t = 0; t < dur; t += 0.5) out.push([t, window.TEXTS(t).map(x => [x.id, x.text])]); return out; }, base.dur);
  fs.writeFileSync(`${T}/data/${ch}.json`, JSON.stringify({ ...base, samples }));
  for (const a of base.acts) {
    const t = a.t0 + Math.min(Math.max((a.t1 - a.t0) * 0.6, 0.5), a.t1 - a.t0 - 0.05);
    await p.evaluate(t => window.render(t), t);
    await p.screenshot({ path: `${T}/frames/${ch}_${String(Math.round(a.t0 * 10)).padStart(5, '0')}_${a.id}.jpg`, type: 'jpeg', quality: 55 });
  }
  console.log(ch, base.acts.length, 'acts', samples.length, 'samples');
  await p.close();
}
await b.close();

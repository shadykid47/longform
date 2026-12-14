// Export Built Inside channel art to channels/built-inside/brand/out/. Usage: node channels/built-inside/brand/export.mjs
// Uses playwright-core and the headless browser from the Lemo-Opuscar library (LIB, default ~/lemo-opuscar).
// Copied from channels/fallen-crowns/brand/export.mjs (same contract: index.html?a=banner|avatar sets window.READY).
import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
const HERE = path.dirname(fileURLToPath(import.meta.url)), SITE = path.resolve(HERE, '..');
const LIB = process.env.LIB || path.join(os.homedir(), 'lemo-opuscar');
const { chromium } = createRequire(path.join(LIB, 'package.json'))('playwright-core');
const { EXE, ARGS } = await import(path.join(LIB, 'core/render/browser.mjs'));
const OUT = path.join(HERE, 'out'); fs.mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.ttf': 'font/ttf' };
const srv = http.createServer((q, r) => {
  const p = path.join(SITE, decodeURIComponent(new URL(q.url, 'http://x').pathname));
  if (!p.startsWith(SITE) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
}).listen(0);
const port = srv.address().port, browser = await chromium.launch({ executablePath: EXE, args: ARGS });
for (const [a, w, h, file] of [['banner', 2560, 1440, 'banner_2560x1440.png'], ['avatar', 1080, 1080, 'avatar_1080.png']]) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  page.on('pageerror', e => { console.error('[pageerror]', e.message); process.exit(1); });
  await page.goto(`http://127.0.0.1:${port}/brand/index.html?a=${a}`);
  await page.waitForFunction('window.READY === true', null, { timeout: 60000 });
  await page.screenshot({ path: path.join(OUT, file) }); console.log('wrote', path.join(OUT, file)); await page.close();
}
await browser.close(); srv.close();

/** Checks the path tracer's light against exact answers and against Blender Cycles.
 *  Needs Playwright with Chromium. node tests/light/check.cjs [passes] [--scene scene.json] */
const fs = require('fs'), http = require('http'), os = require('os'), path = require('path'), { execFileSync } = require('child_process'), { chromium } = require('playwright');
const here = __dirname, out = fs.mkdtempSync(path.join(os.tmpdir(), 'light-')), passes = +(process.argv[2] ?? 256) || 256, dump = process.argv.indexOf('--scene');
execFileSync('npx', ['vite', 'build', here, '--base', './', '--outDir', out, '--emptyOutDir', '--logLevel', 'error'], { cwd: path.join(here, '../..'), stdio: 'inherit' });
const serve = http.createServer((q, a) => { const f = path.join(out, q.url === '/' ? 'index.html' : path.normalize(q.url.split('?')[0])); if (!f.startsWith(out) || !fs.existsSync(f)) { a.writeHead(404); return a.end(); } a.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : 'text/html' }); a.end(fs.readFileSync(f)); });
(async () => {
  await new Promise(r => serve.listen(0, r)); const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), page = async () => { const p = await b.newPage(); p.setDefaultTimeout(110000); p.on('pageerror', e => console.log(e.message)); await p.goto(`http://localhost:${serve.address().port}/`); await p.waitForFunction(() => window.light); return p; };
  let bad = 0; const say = (ok, t) => { if (!ok) bad++; console.log(ok ? 'ok  ' : 'BAD ', t); };
  if (dump > 0) { const p = await page(), r = await p.evaluate(async () => ({ ...light.SCENE, matrix: (await light.still(1)).cam })); fs.writeFileSync(process.argv[dump + 1], JSON.stringify(r)); }
  else await Promise.all([
    ...[['matt', 0.002], ['mirror', 0.01], ['coat', 0.02]].map(async ([k, tol]) => { const px = await (await page()).evaluate(k => light.furnace(k), k), W = 200, H = 150; let s = 0, n = 0; for (let y = 55; y < 95; y++) for (let x = 80; x < 120; x++) { s += px[(y * W + x) * 4]; n++; } say(Math.abs(s / n - 1) < tol, `white room, ${k}: ${(s / n).toFixed(4)} of the light comes back (exact answer 1)`); }),
    (async () => {
      const { px } = await (await page()).evaluate(n => light.still(n), passes), ref = JSON.parse(fs.readFileSync(path.join(here, 'reference.json'), 'utf8')), W = 200, H = 150; let worst = 0, sum = 0, n = 0; const all = [0, 0];
      // Compare 10 by 10 blocks, so noise averages out and any real error in the light shows.
      for (let by = 0; by < H / 10; by++) for (let bx = 0; bx < W / 10; bx++) { const a = [0, 0, 0], c = [0, 0, 0]; for (let y = 0; y < 10; y++) for (let x = 0; x < 10; x++) { const i = (by * 10 + y) * W + bx * 10 + x; for (let k = 0; k < 3; k++) { a[k] += px[i * 4 + k] / 100; c[k] += ref[i * 3 + k] / 100; } } const l = v => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], A = l(a), C = l(c); all[0] += A; all[1] += C; const e = Math.abs(A - C) / Math.max(C, 0.05); worst = Math.max(worst, e); sum += e; n++; }
      say(Math.abs(all[0] / all[1] - 1) < 0.01, `total light against Cycles: ${((all[0] / all[1] - 1) * 100).toFixed(2)} %`); say(sum / n < 0.02, `average block differs by ${((sum / n) * 100).toFixed(2)} %, worst ${(worst * 100).toFixed(1)} %`); if (process.env.SAVE) fs.writeFileSync(process.env.SAVE, JSON.stringify(px));
    })(),
  ]);
  await b.close(); serve.close(); fs.rmSync(out, { recursive: true, force: true }); process.exit(bad ? 1 : 0);
})();

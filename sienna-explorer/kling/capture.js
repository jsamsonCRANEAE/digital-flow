// Records motion clips from the viewer, frame by frame, so the timing is exact on any computer.
//   node capture.js lift engine blueprint            writes captures/<name>.mp4
//   node capture.js --look blueprint                 writes three stills instead, to check the framing
// Needs Playwright with Chromium, and ffmpeg. Use the clips as motion references in Kling, or as they are.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'web'), OUT = process.env.OUT ?? path.join(__dirname, 'captures');
const W = 1280, H = 720, FPS = 24;
// from, to: camera path as [x back, y right, z up] in meters from the front axle. cam runs start, middle, end.
const SHOTS = {
  lift: { secs: 6, cam: [[-3.7, -3.2, 1.5], [-3.2, -2.0, 1.35], [-1.6, .55, 1.3]], aim: [[1.3, 0, .8], [1.2, 0, 1.6], [1.5, 0, 2.05]], fov: [44, 48, 58], set: t => ({ lift: 1.75 * ease(t / .62) }) },
  engine: { secs: 6, xray: true, cam: [[-1.9, -1.5, 1.5], [-2.1, .2, 1.5], [-1.8, 1.7, 1.6]], aim: [[-.1, 0, .72], [-.05, 0, .85], [-.05, 0, .9]], fov: [44, 48, 50], set: t => ({ engine: ease((t - .08) / .8) }) },
  blueprint: { secs: 6, style: 'blueprint', cam: [[-4.3, -4.4, 2.5], [-5.0, -4.6, 3.0], [-3.4, -6.2, 3.4]], aim: [[1.4, 0, .85], [1.4, 0, 1.4], [1.4, 0, 1.55]], fov: [40, 52, 54], set: t => ({ explode: ease((t - .08) / .75) }) }
};
const ease = t => { t = Math.min(1, Math.max(0, t)); return t * t * t * (t * (6 * t - 15) + 10); };
const curve = (p, t) => { const f = (a, b, c) => (1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t * t * c; return Array.isArray(p[0]) ? p[0].map((_, i) => f(p[0][i], p[1][i], p[2][i])) : f(...p); };

(async () => {
  const args = process.argv.slice(2), still = args.includes('--look'), names = args.filter(a => SHOTS[a]);
  if (!names.length) { console.log('Choose from: ' + Object.keys(SHOTS).join(', ')); process.exit(1); }
  const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
  const srv = http.createServer((q, r) => fs.readFile(path.join(WEB, decodeURIComponent(q.url.split('?')[0])), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(q.url)] ?? 'application/octet-stream' }); r.end(d); })).listen(0);
  await new Promise(r => srv.on('listening', r));
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const n of names) {
    const s = SHOTS[n], page = await browser.newPage({ viewport: { width: W, height: H } });
    await page.goto(`http://localhost:${srv.address().port}/index.html`);
    await page.waitForFunction(() => window.sienna, null, { timeout: 60000 });
    await page.addStyleTag({ content: 'body>*:not(#view){display:none!important}' });
    await page.evaluate(({ style, xray }) => {
      const a = sienna;
      a.renderer.setAnimationLoop(null);
      if (style) a.look.style = style;
      if (xray) { a.van.xray = true; a.van.look(); }
      const c = a.renderer.domElement;
      window.shot = (set, p, q, fov) => {
        for (const [k, v] of Object.entries(set)) a.van.set(k, v, true);
        a.van.step(1e-4);
        a.camera.clearViewOffset(); a.camera.fov = fov; a.camera.aspect = c.width / c.height;
        a.camera.position.set(p[0], p[2], -p[1]); a.camera.lookAt(q[0], q[2], -q[1]); a.camera.updateProjectionMatrix();
        a.renderer.shadowMap.needsUpdate = true;
        a.look.render();
        const o = Object.assign(document.createElement('canvas'), { width: c.width, height: c.height }), g = o.getContext('2d');
        g.filter = getComputedStyle(c).filter;                             // the photo style is graded in CSS
        g.drawImage(c, 0, 0);
        return o.toDataURL('image/jpeg', .94);
      };
    }, { style: s.style, xray: s.xray });
    const grab = async t => Buffer.from((await page.evaluate(([a, b, c, d]) => shot(a, b, c, d), [s.set(t), curve(s.cam, ease(t)), curve(s.aim, ease(t)), curve(s.fov, ease(t))])).split(',')[1], 'base64');
    if (still) for (const t of [0, .5, 1]) fs.writeFileSync(path.join(OUT, `${n}_${t * 10}.jpg`), await grab(t));
    else {
      const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(OUT, n + '.mp4')], { stdio: ['pipe', 'inherit', 'inherit'] });
      const N = s.secs * FPS;
      for (let i = 0; i < N; i++) if (!ff.stdin.write(await grab(i / (N - 1)))) await new Promise(r => ff.stdin.once('drain', r));
      ff.stdin.end();
      await new Promise(r => ff.on('close', r));
    }
    console.log('done ' + n);
    await page.close();
  }
  await browser.close();
  srv.close();
})().catch(e => { console.error(e); process.exit(1); });

// Drives the viewer the way a person would. Run: node tests/viewer.test.js [desktop | panels | engine | pieces | works | factory | care | fuses | film | phone]   (needs Playwright with Chromium)
// With no name it runs all ten, one after the other. They do not depend on each other, so they can also run side by side.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', 'web');
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.mp4': 'video/mp4' };
const only = process.argv[2];
let bad = 0, n = 0, last = Date.now();
const ok = (c, name, extra = '') => { n++; if (!c) bad++; console.log(`${c ? 'pass' : 'FAIL'}  ${((Date.now() - last) / 1000).toFixed(1).padStart(5)} s  ${name}${c ? '' : '  ' + extra}`); last = Date.now(); };

(async () => {
  const srv = http.createServer((q, r) => {
    const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]));
    fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream' }); r.end(d); });
  }).listen(0);
  await new Promise(r => srv.on('listening', r));
  const url = `http://localhost:${srv.address().port}/index.html`;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const still = p => p.evaluate(() => { const a = sienna; a.renderer.setAnimationLoop(null); let t = performance.now(); a.run = s => { const r = a.look.render; const q = a.factory.draw; a.look.render = a.factory.draw = () => {}; for (let i = 0; i < s * 20; i++) a.frame(t += 50); a.look.render = r; a.factory.draw = q; a.touch(); a.frame(t += 50); }; });
  const open = async ({ hash, ...opt }) => {
    const c = await browser.newContext(opt), p = await c.newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message));
    p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto(url + (hash || ''));
    await p.waitForFunction(() => window.sienna, null, { timeout: 60000 });
    // step time by hand so a slow software renderer cannot make the test flaky
    await still(p);
    return { p, errs, run: s => p.evaluate(s => sienna.run(s), s) };
  };

  if (!only || only === 'desktop') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    ok(await p.evaluate(() => sienna.van.parts.size === 381 && !sienna.van.missing.length), 'all 381 parts load');
    ok(await p.evaluate(() => { const P = sienna.van.parts, m = sienna.van.mats, was = m.clad.color.getHex(); sienna.van.paint([.7, .7, .7], 0); const same = m.clad.color.getHex() === was; sienna.van.paint([.220, .0085, .0022], .35); return same && P.has('antenna') && P.has('fog_cover_r') && ![...P.keys()].some(k => /^fog_[rl]$/.test(k)); }), 'it is a CE: pole antenna, no fog lights, and the side panels stay gray in every color');
    const len = await p.evaluate(() => { const b = sienna.van.box(['bumper_f', 'bumper_r']); return b.max.x - b.min.x; });
    ok(Math.abs(len - 4.93) < .01, 'overall length is within 10 mm of the published 4,930 mm', String(len));
    const ht = await p.evaluate(() => sienna.van.box(['roof_rail_l']).max.y);
    ok(Math.abs(ht - 1.71) < .01, 'overall height with rack is the published 1,710 mm', String(ht));

    // a single pixel without a number spreads through the glow and blacks out the picture, so there must be none, wherever you stand
    const holes = await p.evaluate(async () => {
      const a = sienna, T = await import('three'), r = a.renderer, V = T.Vector3, B = (x, y, z) => new V(x, z, -y), out = [], cam = a.camera, was = [cam.position.clone(), cam.quaternion.clone()];
      const { width: w, height: h } = a.look.composer.renderTarget1, buf = new Float32Array(w * h * 4), rt = new T.WebGLRenderTarget(w, h, { type: T.FloatType, samples: 4 });
      for (const [f, t] of [[[-4.6, 3.6, 1.7], [7.6, -3.2, 1]], [[-4.95, -2.75, 1.75], [1.1, 0, .7]], [[7.4, -2.6, 1.6], [-5, 2.2, .4]], [[1.4, 4.2, 1.7], [1.4, -4, .2]]]) {
        cam.position.copy(B(...f)); cam.lookAt(B(...t)); cam.updateMatrixWorld();
        a.look.mirror.render(a.scene, cam, a.look.floors);
        r.setRenderTarget(rt); r.clear(); r.render(a.scene, cam); r.readRenderTargetPixels(rt, 0, 0, w, h, buf); r.setRenderTarget(null);
        let n = 0; for (const v of buf) if (!Number.isFinite(v)) n++;
        if (n) out.push(`${f}: ${n}`);
      }
      rt.dispose(); cam.position.copy(was[0]); cam.quaternion.copy(was[1]); cam.updateMatrixWorld();
      return out;
    });
    ok(!holes.length, 'every pixel of the garage has a number', holes.join(' | '));

    // the floor mirrors the van where a mirror would: the same spot of the van, seen in the floor, lies on the straight line to its mirror image
    const mir = await p.evaluate(async () => {
      const { real } = await import('./js/real.js'), a = sienna, V = a.camera.position.clone().constructor, c = a.look.mirror.cam;
      a.look.render();
      const on = real.uMirror.value, q = a.van.box(['grille', 'bumper_f']).getCenter(new V()), m = q.clone().setY(-q.y);
      const eye = a.camera.getWorldPosition(new V()), t = eye.y / (eye.y - m.y), onFloor = eye.clone().lerp(m, t);
      const A = onFloor.clone().applyMatrix4(c.matrixWorldInverse).applyMatrix4(c.projectionMatrix), B = q.clone().applyMatrix4(c.matrixWorldInverse).applyMatrix4(c.projectionMatrix);
      const floor = a.look.floors[0].material, dull = [floor.roughness], gl = a.renderer.getContext(), shot = () => { const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8Array(w * (h >> 2) * 4); a.look.render(); gl.readPixels(0, 0, w, h >> 2, gl.RGBA, gl.UNSIGNED_BYTE, d); return d; }, lit = shot(); a.look.shine = false; a.look.render(); const off = real.uMirror.value; dull.push(floor.roughness); const dim = shot(); a.look.shine = true;
      let seen = 0; for (let i = 0; i < lit.length; i += 4) if (Math.abs(lit[i] - dim[i]) + Math.abs(lit[i + 1] - dim[i + 1]) + Math.abs(lit[i + 2] - dim[i + 2]) > 24) seen++;
      seen = +(seen / (lit.length / 4)).toFixed(3);
      return { seen, on, off, dull, gap: Math.hypot(A.x - B.x, A.y - B.y) };
    });
    const plain = await p.evaluate(async () => { const { real } = await import('./js/real.js'), l = sienna.look; sienna.style('cad'); l.render(); const c = [real.uShade.value, real.uMirror.value]; sienna.style('photo'); l.render(); return [...c, real.uShade.value, real.uMirror.value]; });
    ok(plain.join() === '0,0,1,1', 'the CAD view gets none of the garage light', plain.join());
    ok(mir.on === 1 && mir.off === 0 && mir.dull[0] < mir.dull[1] && mir.seen > .01 && mir.gap < 1e-4, 'the floor on screen mirrors the van in the right place, and the switch turns it off', JSON.stringify(mir));

    // walk mode: the hood opens when clicked
    await p.click('#mode [data-k=walk]'); await run(3);
    ok(await p.evaluate(() => sienna.mover.mode) === 'walk', 'walk mode starts');
    await p.getByRole('button', { name: 'Front', exact: true }).click(); await run(3);
    const at = await p.evaluate(() => { const v = sienna.van.box(['hood']).getCenter(sienna.camera.position.clone()).project(sienna.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; });
    await p.mouse.click(...at); await run(2);
    ok(await p.evaluate(() => sienna.van.now.hood) === 1, 'clicking the hood opens it');

    // walking: moves, and cannot pass through the van
    const x0 = await p.evaluate(() => sienna.mover.pos.x);
    await p.keyboard.down('KeyW'); await run(6); await p.keyboard.up('KeyW');
    const x1 = await p.evaluate(() => [sienna.mover.pos.x, sienna.mover.pos.z]);
    ok(x1[0] > x0 + .5, 'W walks forward', `${x0} -> ${x1}`);
    ok(!(x1[0] > -.95 && x1[0] < 3.98 && Math.abs(x1[1]) < .93), 'the van is solid', String(x1));

    // under the van, then the lift must not come down on you
    await p.getByRole('button', { name: 'Under the van' }).click(); await run(9);
    ok(await p.evaluate(() => sienna.mover.underVan() && sienna.van.now.lift > 1.7), 'the lift goes up and you walk under');
    await p.locator('#s-lift').fill('0'); await run(.1);
    ok(await p.evaluate(() => sienna.van.now.lift > 1.7), 'the van waits while you are underneath');
    await run(8);
    ok(await p.evaluate(() => sienna.van.now.lift < .01 && !sienna.mover.underVan()), 'it comes down once you are clear');

    // taking it apart, and putting it back exactly
    await p.locator('#s-explode').fill('1'); await run(4);
    ok(await p.evaluate(() => sienna.van.box(['roof']).min.y > 2.8), 'the exploded view lifts the roof clear');
    await p.getByRole('button', { name: 'Put everything back' }).click(); await run(5);
    ok(await p.evaluate(() => [...sienna.van.parts.values()].every(q => q.group.position.distanceTo(q.org) < 1e-4)), 'every part returns to its place');

    // the mechanic simulator: right tool, right order, and everything goes back
    await p.click('#tab-wrench'); await run(.2);
    ok(await p.evaluate(() => { const S = sienna.shop.data.parts; return [...sienna.van.parts.keys()].every(k => S[k].fx.length && S[k].v && S[k].fx.every(f => sienna.shop.tools[f.t])); }), 'every part has fasteners, a tool from the shop and a place to stand');
    // Toyota takes the battery with its tray and the cruise control actuator out before the starter (ACRM033, 19-25), so that job is a chain of seven
    ok(await p.evaluate(() => [['oil_filter', 1], ['air_filter', 1], ['battery', 3], ['starter', 8], ['alternator', 3]].every(([k, n]) => sienna.shop.chain([k]).length <= n)), 'everyday jobs do not ask for half the van');
    await p.evaluate(() => sienna.select('wheel_fr', true)); await run(3);
    await p.evaluate(() => sienna.shop.doOne('wheel_fr'));
    ok(await p.evaluate(() => !sienna.shop.task && /Lug nuts/.test(document.querySelector('#toast').textContent)), 'the wheel will not come off before its nuts');
    await p.evaluate(() => { sienna.select('lugs_fr', true); sienna.shop.doOne('lugs_fr'); });
    ok(await p.evaluate(() => !sienna.shop.task && /wheel cover/i.test(document.querySelector('#toast').textContent)), 'the nuts are out of reach until the wheel cover is pried off');
    await p.evaluate(() => { sienna.select('cap_fr', true); sienna.shop.doOne('cap_fr'); }); await run(9);
    ok(await p.evaluate(() => sienna.shop.isOff('cap_fr')), 'the wheel cover comes off');
    await p.evaluate(() => { sienna.select('lugs_fr', true); sienna.shop.hold('phillips'); sienna.shop.doOne('lugs_fr'); });
    ok(await p.evaluate(() => !sienna.shop.task && /does not fit/.test(document.querySelector('#toast').textContent)), 'a screwdriver does not fit a wheel nut');
    await p.evaluate(() => sienna.shop.hold(null)); await run(3);
    const nut = await p.evaluate(() => { const f = sienna.van.get('lugs_fr').fx[1], v = sienna.shop.world(f).p.project(sienna.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; });
    await p.mouse.click(...nut); await run(3);
    ok(await p.evaluate(() => sienna.van.get('lugs_fr').fx.map(f => f.u).join()) === '0,1,0,0,0', 'clicking one nut undoes just that nut');
    await p.getByRole('button', { name: 'Finish taking it off' }).click(); await run(9);
    ok(await p.evaluate(() => sienna.shop.isOff('lugs_fr') && !sienna.shop.need('wheel_fr')), 'the other nuts follow, and the wheel is free');
    await p.evaluate(() => { sienna.shop.rules = false; sienna.shop.hold('hammer'); sienna.select('alternator', true); }); await run(3);
    await p.evaluate(() => sienna.shop.doOne('alternator')); await run(9);
    ok(await p.evaluate(() => sienna.shop.isOff('alternator')), 'with the rules off, any tool takes off any part');
    await p.evaluate(() => { sienna.shop.rules = true; sienna.shop.hold(null); sienna.shop.allBack(); }); await run(8);
    const jobs = await p.evaluate(() => {
      const a = sienna, sh = a.shop, bad = []; let t = performance.now() + 1e6;
      const R = a.look.render, go = () => { let n = 0; while (sh.task && n++ < 5000) a.frame(t += 50); a.run(1); };
      a.look.render = () => {}; a.van.quick = true;
      for (const j of sh.data.jobs) {
        const list = sh.jobLeft(j);
        for (const id of list) if (id !== '@engine') for (const q of sh.svc(id).needs) if (list.includes(q) && list.indexOf(q) > list.indexOf(id)) bad.push(j.id + ': ' + id + ' before ' + q);
        sh.doChain(list); go();
        if (sh.jobLeft(j).length) bad.push(j.id + ': unfinished ' + sh.jobLeft(j).slice(0, 4));
        const box = [...a.van.off].filter(([k, o]) => o.goal).map(([k, o]) => sh.hull(k).translate(o.spot).expandByScalar(-.01));
        for (let i = 0; i < box.length; i++) for (let k = i + 1; k < box.length; k++) if (box[i].intersectsBox(box[k])) bad.push(j.id + ': parts pile up');
        sh.allBack(); go();
        if (sh.taken.length || a.van.off.size) bad.push(j.id + ': not put back');
      }
      a.look.render = R; a.van.quick = false;
      return bad;
    });
    ok(!jobs.length, 'all jobs run to the end in a workable order and go back together', jobs.slice(0, 5).join('; '));
    await p.getByRole('tab', { name: 'Van' }).click(); await p.getByRole('button', { name: 'Put everything back' }).click(); await run(5);

    // stories: every step, forward and back
    const st = await p.evaluate(async () => {
      const { STORIES } = await import('./js/stories.js'), miss = [], log = [], a = sienna, R = a.look.render;
      a.look.render = () => {};                                // the steps are checked by numbers; drawing each one would only queue up work
      for (const s of STORIES) {
        sienna.start(s.id);
        for (let i = 0; i < s.steps.length; i++) {
          const q = s.steps[i];
          for (const id of [...(q.hot ?? []), ...(q.show ?? []), ...q.view.ids, ...Object.keys(q.jobs ?? {}), ...(Array.isArray(q.back) ? q.back : [])]) if (!sienna.van.get(id)) miss.push(s.id + ':' + id);
          sienna.goStep(i); sienna.run(2);
          const c = sienna.camera.position;
          if (![c.x, c.y, c.z].every(Number.isFinite)) log.push(s.id + i);
        }
        if (s.id === 'belt') { const off = [...sienna.van.jobs.values()].filter(j => j.t > .001).length; if (off) log.push('belt leaves ' + off + ' parts off'); }
        sienna.stop(); sienna.run(3);
      }
      a.look.render = R; a.run(1);
      return { miss, log };
    });
    ok(!st.miss.length, 'stories only name parts that exist', st.miss.join());
    ok(!st.log.length, 'every story step plays and the belt job ends reassembled', st.log.join());

    ok(!errs.length, 'no errors in the console', errs.join(' | '));
  }

  if (!only || only === 'panels') {
    // clips: open, close
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    ok(await p.locator('#tab-factory').count() === 0, 'the factory sketch stays hidden unless asked for');
    await p.click('#tab-stories');
    const C = JSON.parse(fs.readFileSync(path.join(ROOT, 'clips/clips.json')));
    await p.waitForSelector('.clip');
    if (C.length) {
      await p.getByRole('button', { name: C[0].title, exact: true }).waitFor();
      ok((await Promise.all(C.map(c => p.getByRole('button', { name: c.title, exact: true }).count()))).every(n => n === 1), 'every clip is listed');
      await p.getByRole('button', { name: C[0].title, exact: true }).click();
      ok(await p.evaluate(() => document.querySelector('dialog').open), 'a clip opens');
      await p.keyboard.press('Escape'); await p.waitForTimeout(200);
      ok(await p.evaluate(() => { const d = document.querySelector('dialog'); return !d.open && !d.querySelector('video').hasAttribute('src'); }), 'Escape closes it');
    }

    // parts: search, measure, keep
    await p.click('#tab-parts');
    await p.getByLabel('Find a part').fill('alternator');
    await p.locator('.list button', { hasText: /^Alternator$/ }).click(); await run(2);
    ok(await p.evaluate(() => sienna.van.selected) === 'alternator', 'search finds the alternator');
    await p.fill('#m-l', '150'); await p.fill('#m-w', '140'); await p.fill('#m-h', '165');
    await p.getByRole('button', { name: 'Save' }).click();
    ok(await p.evaluate(() => sienna.van.srcOf(sienna.van.get('alternator'))) === 'meas', 'a saved measurement marks the part as measured');
    ok(await p.evaluate(() => JSON.parse(localStorage.getItem('sienna-measurements')).alternator.l) === 150, 'measurements are stored');

    // a published update reloads the page: the open part and typed sizes come back
    await p.fill('#m-l', '151');
    await p.addInitScript(d => { window.claude = { hot: { snapshot() {}, ready: f => f(d) } }; }, { tab: 'parts', part: 'alternator', size: ['151', '140', '165'] });
    await p.reload(); await p.waitForFunction(() => window.sienna, null, { timeout: 60000 });
    ok(await p.evaluate(() => sienna.van.selected === 'alternator' && document.querySelector('#m-l').value === '151'), 'half-typed sizes survive a page update');

    // looks
    await p.click('#tab-look');
    for (const s of ['Ink', 'Blueprint', 'Photo']) { await p.getByRole('button', { name: s, exact: true }).click(); }
    await p.getByRole('switch', { name: /Truth colors/ }).click();
    ok(await p.locator('.key b').first().textContent() !== '', 'truth colors show a count');
    await p.focus('#tab-look'); await p.keyboard.press('ArrowRight');
    ok(await p.evaluate(() => document.activeElement.id) === 'tab-parts', 'arrow keys move between tabs');
    // ray tracing: one pass of the real model, on screen, then off again
    await p.setViewportSize({ width: 320, height: 200 });
    const rt = await p.evaluate(async () => {
      const a = sienna, T = a.trace; a.renderer.setAnimationLoop(null); a.reset(); for (let i = 0, t = performance.now(); i < 60; i++) a.frame(t += 50);
      await T.set(true); T.build(); T.view(); T.pt.tiles.set(1, 1);
      for (let i = 0; i < 900 && T.pt.samples < 1; i++) { T.pt.renderSample(); if (T.pt.isCompiling) await new Promise(r => setTimeout(r, 100)); }
      T.samples = T.pt.samples; T.paint(a.renderer);
      const gl = a.renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d);
      let sum = 0, red = 0; for (let i = 0; i < d.length; i += 4) { sum += d[i] + d[i + 1] + d[i + 2]; if (d[i] > 60 && d[i] > 2 * d[i + 1]) red++; }
      const n = T.samples; T.set(false); return { tris: T.tris, n, mean: sum / w / h / 3, red };
    });
    ok(rt.tris > 5e5 && rt.n >= 1 && rt.mean > 40 && rt.mean < 215 && rt.red > 100, 'ray tracing draws the lit van', JSON.stringify(rt));
    ok(!errs.length, 'no errors in the console', errs.join(' | '));
  }

  if (!only || only === 'engine') {
    // the engine bench: every piece on its own, stepped apart and together
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    const got = [];
    p.on('request', r => got.push(r.url()));
    await p.click('#tab-engine');
    await p.waitForFunction(() => sienna.lab.state === 'ready', null, { timeout: 60000 }); await run(2);
    ok(got.some(u => u.includes('lab_model.json')), 'the engine is fetched only when its tab is opened');
    ok(!got.some(u => /lab_(?!model)/.test(u)), 'the fine detail waits until an assembly is opened');
    const far = await p.evaluate(() => { const L = sienna.lab; return [...L.asm.values()].filter(a => !a.pieces.some(q => q.far.length)).map(a => a.id); });
    ok(!far.length, 'every assembly shows on the whole engine', far.join());
    await p.evaluate(() => { const L = sienna.lab; L.show({ kind: 'asm', asm: L.asm.keys().next().value }); }); 
    await p.waitForFunction(() => { const L = sienna.lab, a = L.asm.get(L.view.asm); return a.full && a.pieces.every(q => q.meshes === q.near && q.near.every(m => m.visible) && q.far.every(m => !m.visible)); }, null, { timeout: 60000 });
    ok(got.filter(u => /lab_(?!model)/.test(u)).length === 1, 'opening an assembly fetches its fine detail, and only its own');
    await p.evaluate(() => { const L = sienna.lab; L.show({ kind: 'engine' }); return Promise.all([...L.asm.keys()].map(k => L.detail(k))); });
    ok(await p.evaluate(() => [...sienna.lab.piece.values()].every(q => q.meshes === q.far && q.near.every(m => !m.visible))), 'the whole engine keeps its light shapes');
    const all = await p.evaluate(() => { const L = sienna.lab; return { n: L.piece.size, bare: [...L.piece.values()].filter(q => !q.near.length || !q.name).map(q => q.id), dumb: [...L.asm.values()].filter(a => !a.steps.length || a.steps.some(s => !s.do || !s.back)).map(a => a.id) }; });
    ok(all.n && !all.bare.length, `all ${all.n} engine pieces have a shape and a name`, all.bare.join());
    ok(!all.dumb.length, 'every step says what to do in both directions', all.dumb.join());
    const trip = await p.evaluate(() => {                       // apart and together again, every assembly
      const L = sienna.lab, still = [], lost = [], m = L.root.matrix.clone();
      for (const a of L.asm.values()) {
        L.show({ kind: 'asm', asm: a.id });
        const n = a.steps.length;
        for (const q of a.pieces) L.each(q, n, (w, j) => { if (w && a.when.has(q.id + '|' + j) && a.when.get(q.id + '|' + j)[0] < n - 1 && Math.hypot(w.elements[12] - q.at[j].elements[12], w.elements[13] - q.at[j].elements[13], w.elements[14] - q.at[j].elements[14]) < .004) still.push(q.id + j); });
        L.T = L.goal = n; L.layout(); L.T = L.goal = 0; L.layout();
        for (const q of a.pieces) q.meshes[0].getMatrixAt(0, m), m.elements.some((x, i) => Math.abs(x - q.at[0].clone().multiply(q.meshes[0].userData.rel).elements[i]) > 1e-5) && lost.push(q.id);
      }
      return { still, lost };
    });
    ok(!trip.still.length, 'every piece named in a step really comes away (the last one stays on the bench)', trip.still.slice(0, 5).join());
    ok(!trip.lost.length, 'every piece goes back exactly where it was', trip.lost.slice(0, 5).join());
    const off = await p.evaluate(() => {                        // each piece alone, framed in the free part of the screen
      const L = sienna.lab, v = L.camera.position.clone(), bad = [];
      for (const q of L.piece.values()) {
        L.open(q.id); L.fly = null; L.frameUp(true); L.camera.position.copy(L.home()); L.orbit.target.set(0, 0, 0); L.camera.lookAt(0, 0, 0); L.settle(); L.root.updateMatrixWorld(true); L.camera.updateMatrixWorld(true);
        const b = L.box(), f = sienna.free, xs = [], ys = [];
        for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(L.root.matrix).project(L.camera); xs.push((v.x + 1) / 2 * innerWidth); ys.push((1 - v.y) / 2 * innerHeight); }
        const w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys);
        if (Math.min(...xs) < -8 || Math.max(...xs) > f.w + 8 || Math.min(...ys) < -8 || Math.max(...ys) > innerHeight + 8 || Math.max(w / f.w, h / f.h) < .3) bad.push(q.id);
      }
      return bad;
    });
    ok(!off.length, 'every piece fills the view when looked at alone', off.slice(0, 6).join());
    const cut = await p.evaluate(() => {      // the words of a step must never run under the slider below them
      const L = sienna.lab, bad = [];
      for (const a of L.asm.keys()) {
        L.show({ kind: 'asm', asm: a });
        for (const back of [false, true]) for (let i = 0; i <= L.steps().length; i++) {
          L.back = back; L.T = L.goal = i; L.card();
          const c = document.querySelector('#labcard'), s = c.nextElementSibling;
          if (c.lastElementChild.getBoundingClientRect().bottom > s.getBoundingClientRect().top) bad.push(`${a} step ${i}${back ? ' back' : ''}`);
        }
        L.back = false; L.T = L.goal = 0;
      }
      return bad;
    });
    ok(!cut.length, 'no step text runs under the slider', cut.slice(0, 8).join());
    const hook = await p.evaluate(() => {                       // a workshop part shows only while the piece it cannot live with is off
      const L = sienna.lab, out = [], shown = (q, T) => { let k = 0; L.each(q, T, m => { if (m) k++; }); return k; };
      L.show({ kind: 'engine' });
      for (const q of L.piece.values()) if (q.waits) { const k = L.order.indexOf(q.waits); out.push(shown(q, 0) === 0 && shown(q, k + 1) === q.at.length); }
      return out;
    });
    ok(hook.length === 2 && hook.every(Boolean), 'the lifting hook waits until the engine cover is off', JSON.stringify(hook));
    await p.evaluate(() => { const L = sienna.lab; L.show({ kind: 'engine' }); L.show({ kind: 'asm', asm: 'pistons_r' }); }); await run(2);
    const n = await p.evaluate(() => sienna.lab.steps().length);
    await p.getByRole('button', { name: 'Do this step' }).click(); await run(5);
    ok(await p.evaluate(() => sienna.lab.T) === 1, 'one press does one step');
    await p.getByRole('button', { name: 'Play all' }).click(); await run(60);
    ok(await p.evaluate(() => sienna.lab.T) === n && await p.getByText('It is all apart').count() === 1, 'playing takes it all apart');
    await p.getByRole('button', { name: 'Put together' }).click(); await p.getByRole('button', { name: 'Play all' }).click(); await run(60);
    ok(await p.evaluate(() => sienna.lab.T) === 0 && await p.getByText('It is back together').count() === 1, 'and puts it back together');
    const at = await p.evaluate(() => { const L = sienna.lab, q = L.piece.get('piston'), v = L.camera.position.clone().setFromMatrixPosition(q.at[0]); v.y += .012; v.applyMatrix4(L.root.matrix).project(L.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; });
    await p.mouse.click(...at); await run(2);
    ok(await p.evaluate(() => sienna.lab.view.kind) === 'piece', 'clicking a piece opens it alone', await p.evaluate(() => JSON.stringify(sienna.lab.view)));
    const c0 = await p.evaluate(() => sienna.lab.camera.position.toArray());
    await p.mouse.move(400, 400); await p.mouse.down(); await p.mouse.move(560, 430, { steps: 4 }); await p.mouse.up(); await run(1);
    ok(await p.evaluate(c => Math.hypot(...sienna.lab.camera.position.toArray().map((x, i) => x - c[i])) > .3 && sienna.lab.view.kind === 'piece', c0), 'dragging turns the piece');
    await p.keyboard.press('Escape'); await run(1);
    ok(await p.evaluate(() => sienna.lab.view.kind) === 'asm', 'Escape goes back to the assembly');
    await p.keyboard.press('Escape'); await run(1);
    await p.fill('#labq', 'ring'); await run(.1);
    ok(await p.locator('#lablist button').count() >= 2, 'a piece can be found by name');
    await p.click('#tab-van'); await run(1);
    ok(await p.evaluate(() => !sienna.lab.on && sienna.look.scene === sienna.scene && sienna.look.pass.camera === sienna.camera && getComputedStyle(document.querySelector('#mode')).display !== 'none'), 'the van is back when you leave the bench');
    ok(!errs.length, 'no errors in the console', errs.join(' | '));
    await p.context().close();
  }

  const hall = fs.existsSync(path.join(ROOT, 'assets/hall.json'));
  if (!hall && (!only || only === 'factory')) console.log('skipped: the factory sketch has not been built (./build.sh factory)');
  if (hall && (!only || only === 'factory')) {
    // the factory: block vans on a line where every position follows from the clock
    const { p, errs, run } = await open({ viewport: { width: 900, height: 600 }, hash: '#factory' });
    await p.click('#tab-factory');
    await p.waitForFunction(() => sienna.factory.state === 'ready' && sienna.factory.on, null, { timeout: 60000 }); await run(.5);
    ok(await p.evaluate(() => { const f = sienna.factory; return Object.keys(f.group).length > 20 && f.cars.length === 12; }), 'the hall and twelve block vans load');
    ok(await p.evaluate(() => { const f = sienna.factory; for (let t = 0; t < 27; t += .25) { const k = Array.from({ length: 12 }, (_, j) => f.car(j, t).k); if (new Set(k).size !== 12) return false; } return true; }), 'every station always has exactly one van');
    const gap = await p.evaluate(() => { const f = sienna.factory; let m = 99; for (let t = 0; t < 9; t += .05) { const x = Array.from({ length: 12 }, (_, j) => f.car(j, t)).filter(c => c.k > 0).map(c => c.x).sort((a, b) => a - b); for (let i = 1; i < x.length; i++) m = Math.min(m, x[i] - x[i - 1]); } return m; });
    ok(gap > 5.2, 'vans never touch each other', String(gap));
    const jump = await p.evaluate(() => {                 // one van from the press to the door, 30 pictures a second: nothing that shows may move faster than 8 m/s
      const f = sienna.factory, last = {}, bad = {};
      for (let t = 0; t < 108; t += 1 / 30) {
        const c = f.car(0, t);
        for (const g in f.group) { const d = f.load(g, c), l = last[g]; if (d && l) { const v = Math.hypot(c.x + d[0] - l[0], d[1] - l[1], d[2] - l[2]) * 30; if (v > 8 && c.k > 0) bad[g] = [+t.toFixed(2), +v.toFixed(1)]; } last[g] = d && [c.x + d[0], d[1], d[2]]; }
      }
      return bad;
    });
    ok(!Object.keys(jump).length, 'no part of the van ever jumps', JSON.stringify(jump));
    const reach = await p.evaluate(() => { const f = sienna.factory; let far = 0, step = 0; const last = []; for (let t = 9; t < 27; t += 1 / 30) f.bots.forEach((b, i) => { const { p } = f.target(i, t); far = Math.max(far, Math.hypot(Math.hypot(p[0] - b.x, p[1] - b.y) - .48, p[2] - .9)); if (last[i]) step = Math.max(step, Math.hypot(...p.map((v, a) => v - last[i][a])) * 30); last[i] = p; }); return [far, step]; });
    ok(reach[0] < 2.51 && reach[1] < 9, 'the robots reach everything they hold, without a jerk', String(reach));
    const t0 = await p.evaluate(() => sienna.factory.t);
    await run(1);
    ok(await p.evaluate(t => sienna.factory.t > t + .9, t0), 'the line runs');
    await p.getByRole('button', { name: 'Stop the line' }).click(); await run(1);
    ok(await p.evaluate(() => { const f = sienna.factory, t = f.t; sienna.run(1); return f.t === t && !f.playing; }), 'it stops when told');
    await p.getByRole('button', { name: 'Glass and seats' }).click(); await run(2);
    ok(await p.evaluate(() => /windshield/.test(document.querySelector('#facsay').textContent) && document.querySelectorAll('#facsteps .on').length === 1), 'a station says what happens there');
    const at = await p.evaluate(() => { const f = sienna.factory, c = f.cars.find(q => q.k === 6), v = f.camera.position.clone().set(c.x + 3.2, .95, .9).project(f.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight, c.j]; });
    await p.mouse.click(at[0], at[1]); await run(2);
    ok(await p.evaluate(() => sienna.factory.view) === 'ride', 'clicking a van rides with it');
    await p.getByRole('button', { name: 'Start the line' }).click();
    const off = await p.evaluate(() => { const f = sienna.factory; sienna.run(14); const c = f.car(f.ride); return Math.abs(f.orbit.target.x - (c.x + 1.5)); });
    ok(off < .05, 'the camera stays with the van', String(off));
    const calls = await p.evaluate(() => { sienna.factory.draw(); return sienna.renderer.info.render.calls; });
    ok(calls < 90, 'the whole factory is drawn in few steps', String(calls));
    await p.click('#tab-van'); await run(1);
    ok(await p.evaluate(() => !sienna.factory.on && !sienna.mover.off && !document.body.classList.contains('fac')), 'leaving brings the workshop back');
    // the clean CAD view
    await p.click('#tab-look');
    await p.getByRole('button', { name: 'CAD', exact: true }).click(); await run(.5);
    ok(await p.evaluate(() => sienna.look.style) === 'cad', 'the CAD view turns on');
    ok(!errs.length, 'no errors in the console', errs.join(' | '));
    await p.context().close();
  }

  if (!only || only === 'care') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 }, acceptDownloads: true });
    await p.click('#tab-care');
    await p.waitForSelector('#code');
    const D = await p.evaluate(() => { const d = sienna.care.data, has = i => sienna.van.parts.has(i); return { n: d.codes.length, bad: d.codes.filter(c => !c.check.length || c.check.some(x => !has(x[1])) || c.wire.some(w => !d.wires[w]) || !d.sources[c.src]).map(c => c.code), wires: Object.keys(d.wires).length, bare: d.codes.filter(c => !c.wire.length).length, guess: d.guess.every(w => d.wires[w]) }; });
    ok(D.n >= 50 && !D.bad.length && D.wires === 39 && !D.bare && D.guess, 'every fault code points to parts and to a wire that exist', JSON.stringify(D));
    // a wire begins at the part it belongs to and ends at the computer
    const far = await p.evaluate(() => { const { care, van } = sienna, own = Object.fromEntries(Object.entries(care.data.plugs).map(([w, [id]]) => [w, id]));
      return Object.entries(own).filter(([w, id]) => { const q = care.data.wires[w], b = van.box([id]).expandByScalar(.06), v = p => b.min.clone().set(p[0], p[2], -p[1]); return !b.containsPoint(v(q[0])) && !b.containsPoint(b.min.clone().set(q[0][0], q[0][2], q[0][1])) || !van.box(['ecu']).expandByScalar(.1).containsPoint(b.min.clone().set(q.at(-1)[0], q.at(-1)[2], q.at(-1)[1])) && !van.box(['ecu']).expandByScalar(.1).containsPoint(v(q.at(-1))); }).map(x => x[0]); });
    ok(!far.length, 'every wire runs from its own part to the engine computer', far.join());
    await p.fill('#code', 'p0303');
    ok(await p.locator('#codes button').count() === 1, 'typing a code finds it');
    await p.click('#codes button'); await run(2);
    const s = await p.evaluate(() => ({ hot: sienna.van.get('plug_3').state, next: sienna.van.get('coil_3').state, other: sienna.van.get('coil_5').state, body: sienna.van.get('hood').state, lines: sienna.care.lines.children.length }));
    ok(s.hot === 'hot' && s.next === 'next' && s.other === 'solid' && s.body === 'ghost' && s.lines === 8, 'P0303 lights up plug, coil and both wires of cylinder 3, through the body', JSON.stringify(s));
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_code.png' });
    await p.getByRole('button', { name: 'Write what you did in the log' }).click();
    ok(await p.inputValue('#l-what') === 'P0303: Misfire on cylinder 3' && await p.inputValue('#l-pick') === 'plug_3' && await p.evaluate(() => sienna.van.get('hood').state === 'solid' && !sienna.care.lines.children.length), 'the log form knows the code and the part, and the lights are off');
    await p.fill('#l-date', '2020-05-04'); await p.fill('#l-miles', '151200'); await p.fill('#l-note', 'Denso');
    await p.getByRole('button', { name: 'Write it down' }).click();
    await p.getByRole('button', { name: 'Write an entry' }).click();
    await p.fill('#l-date', '2999-01-01'); await p.fill('#l-what', 'from the future');
    await p.evaluate(() => document.querySelector('form').noValidate = true);
    await p.getByRole('button', { name: 'Write it down' }).click();
    ok(await p.evaluate(() => sienna.care.log.length === 1), 'a day in the future is refused');
    await p.fill('#l-date', '2024-01-15'); await p.fill('#l-what', ''); await p.selectOption('#l-pick', 'job:belt');
    await p.getByRole('button', { name: 'Write it down' }).click();
    const L = await p.evaluate(() => sienna.care.log.map(e => [e.date, e.miles, e.what, e.parts.join('+')]));
    ok(L.length === 2 && L[0][3].includes('timing_belt') && L[0][3].includes('water_pump') && L[1][1] === 151200, 'a job writes down all its parts, newest first', JSON.stringify(L));
    await p.getByRole('switch', { name: /real age/ }).click();
    const A = await p.evaluate(() => { const { van, wear } = sienna, u = id => van.get(id).meshes[0].material !== van.get(id).meshes[0].userData.base; return { wear, belt: van.ages.get('timing_belt'), plug: van.ages.get('plug_3'), own: u('timing_belt'), old: u('crank_pulley') }; });
    ok(A.wear > .95 && A.belt < .3 && A.plug > A.belt && A.plug < .5 && A.own && !A.old, 'at its real age only the replaced parts look younger', JSON.stringify(A));
    if (process.env.SHOT) { await run(.5); await p.screenshot({ path: process.env.SHOT + '_log.png' }); }
    const [dl] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Save a copy' }).click()]);
    const file = await dl.path();
    await p.reload(); await p.waitForFunction(() => window.sienna, null, { timeout: 60000 }); await still(p);
    ok(await p.evaluate(() => sienna.care.log.length === 2 && sienna.care.real), 'the log is still there after a reload');
    await p.click('#tab-care'); await p.waitForSelector('#code');
    await p.evaluate(() => { for (const e of [...sienna.care.log]) sienna.care.drop(e.id); sienna.ui.draw(); });
    await p.setInputFiles('input[type=file]', { name: 'log.json', mimeType: 'application/json', buffer: fs.readFileSync(file) });
    await p.waitForFunction(() => sienna.care.log.length === 2);
    await p.setInputFiles('input[type=file]', { name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{"log":[{"date":"2020-01-01","parts":["<img>"],"what":""},{"date":"x"},7]}') });
    await p.waitForTimeout(200);
    ok(await p.evaluate(() => sienna.care.log.length === 2), 'a saved copy brings the log back, and nonsense in a file is ignored');
    await p.evaluate(() => sienna.app?.select?.('timing_belt', true) ?? sienna.select('timing_belt', true));
    ok(/Replaced \d+ (years|months?) ago/.test(await p.textContent('#body')), 'the card of a part says when it was replaced');
    const N = await p.evaluate(async () => { const d = await (await fetch('assets/numbers.json')).json(), bad = []; for (const [i, L] of Object.entries(d.parts)) for (const r of L) if (!sienna.van.parts.has(i) || !/^([0-9A-Z]{5}-[0-9A-Z]{5}(-[0-9A-Z]{2})?)?$/.test(r.num) || r.now && !/^[0-9A-Z]{5}-[0-9A-Z]{5}/.test(r.now) || !r.page || !r.name) bad.push(i); return { n: Object.keys(d.parts).length, bad }; });
    ok(N.n > 270 && !N.bad.length, 'part numbers have the shape of Toyota numbers and belong to parts of the van', JSON.stringify(N));
    await p.evaluate(() => sienna.select('oil_filter', true));
    await p.waitForFunction(() => document.querySelector('#body .num'));
    ok((await p.textContent('#body .num')) === '90915-YZZD1' && /Replaces 90915-20003/.test(await p.textContent('#body')), 'the oil filter shows its number and the one it replaces');
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_part.png' });
    // what is due: Toyota's schedule against the log
    await p.click('#tab-care');
    const D0 = await p.evaluate(() => { const c = sienna.care, bad = c.plan.items.filter(x => !x.parts.length || x.parts.some(i => !sienna.van.parts.has(i)) || !(x.miles > 0 || x.hard) || x.miles && x.months * 1250 !== x.miles && x.id !== 'canister' || !(x.page > 15 && x.page < 42) || x.job && !sienna.shop.data.jobs.some(j => j.id === x.job)); return { n: c.plan.items.length, bad: bad.map(x => x.id) }; });
    ok(D0.n === 22 && !D0.bad.length, 'the schedule: every step has its parts, its page, and miles that go with its months', JSON.stringify(D0));
    const due = await p.evaluate(async () => {
      const { today } = await import('./js/care.js'), c = sienna.care, x = id => c.plan.items.find(q => q.id === id), ago = m => { const d = new Date(); d.setMonth(d.getMonth() - m); return d.toISOString().slice(0, 10); }, keep = [c.log, c.today, c.hard], s = id => { const d = c.due(x(id)); return d && [d.state, d.left ?? d.was ?? null]; };
      c.log = []; c.hard = false; c.setMiles(142000);
      const out = { empty: s('belt'), bolts: s('bolts'), first: s('belts') };
      c.add({ date: ago(3), miles: 135000, what: 'Oil', parts: ['oil_filter'], due: ['oil'] });
      out.oil = s('oil');                                               // 135,000 + 7,500 - 142,000 = 500 left: coming up
      c.setMiles(142600); out.over = s('oil');
      c.add({ date: ago(80), miles: 91000, what: 'Belt', parts: ['timing_belt'] });
      out.age = s('belt');                                              // 39,000 miles left, but more than 72 months old
      c.add({ date: ago(10), miles: 138000, what: 'Coolant', parts: ['radiator'], fresh: false, due: ['coolant'] });
      out.coolant = s('coolant')[0]; out.look = c.of('radiator')[0].fresh;
      c.setHard(true); out.hard = [s('bolts')[0], c.due(x('oil')).every.join()]; c.setHard(false);
      out.order = c.duties()[0].d.state;
      c.log = keep[0]; c.today = keep[1]; c.store();
      return out;
    });
    ok(JSON.stringify(due) === JSON.stringify({ empty: ['none', 90000], bolts: null, first: ['none', 135000], oil: ['soon', 500], over: ['due', -100], age: ['due', 38400], coolant: 'ok', look: false, hard: ['none', '5000,4'], order: 'due' }), 'miles, months and hard use are reckoned right, whichever comes first', JSON.stringify(due));
    await p.evaluate(() => { const { care, ui } = sienna; care.log = []; care.store(); ui.draw(); });
    await p.fill('#miles', '142000'); await p.press('#miles', 'Tab');
    ok(/Nothing in your log/.test(await p.textContent('#duties')) && await p.locator('#duties button', { hasText: 'Timing belt' }).count() === 1 && /Last wanted at 90,000/.test(await p.textContent('#duties')), 'with the miles in, it says what Toyota wanted when');
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_due.png' });
    await p.evaluate(() => { const b = [...document.querySelectorAll('#duties button')].find(b => /Timing belt/.test(b.textContent)); b.closest('details')?.setAttribute('open', ''); b.scrollIntoView(); });
    await p.locator('#duties button', { hasText: 'Timing belt' }).click();
    await run(2);
    ok(await p.evaluate(() => sienna.van.get('timing_belt').state === 'hot') && /Every 90,000 miles or 72 months/.test(await p.textContent('#body')) && await p.getByRole('button', { name: 'Putting it back' }).isVisible(), 'a step shows its place in the van, how often, and its films');
    if (process.env.SHOT) { await p.evaluate(() => sienna.look.render()); await p.screenshot({ path: process.env.SHOT + '_duty.png' }); }
    await p.getByRole('button', { name: 'Write it down as done' }).click();
    await p.getByRole('button', { name: 'Write it down', exact: true }).click();
    ok(await p.evaluate(() => { const c = sienna.care, e = c.log[0]; return e.due[0] === 'belt' && e.fresh && e.miles === 142000 && e.what === 'Timing belt, new' && c.due(c.plan.items[0]).state === 'ok' && sienna.van.get('timing_belt').state !== 'hot'; }), 'written down once, it is taken care of');
    ok(await p.evaluate(() => { const c = sienna.care, f = JSON.parse(c.file()); c.log = []; return c.merge(f) > 0 && c.log[0].due?.[0] === 'belt'; }), 'and a saved copy keeps that');
    ok(!errs.length, 'care: no errors in the console', errs.join(' | '));
    await p.context().close();
  }
  if (!only || only === 'fuses') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    await p.click('#tab-care');
    await p.getByRole('button', { name: 'Find the fuse' }).click();
    await p.waitForSelector('#cfind');
    const D = await p.evaluate(() => { const { fuses: F, van } = sienna, d = F.data, has = i => van.parts.has(i); return { n: d.fuses.length, slots: Object.keys(d.boxes).map(k => F.in(k).length), bad: [...Object.entries(d.circuits).filter(([, c]) => !c.parts.every(has)).map(c => c[0]), ...Object.values(d.boxes).filter(b => ![b.part, b.fuses, b.lid ?? b.part].every(has)).map(b => b.name)] }; });
    ok(D.n === 54 && D.slots.join() === '22,9,20,1' && !D.bad.length, 'the four boxes hold their fuses, and every circuit points to parts of the van', JSON.stringify(D));
    // the reasoning: what one fuse kills, and what it cannot have killed
    const R = await p.evaluate(() => { const F = sienna.fuses, first = m => F.suspects(new Map(Object.entries(m))).map(q => q.f.n), names = n => [...F.dead(n)]; return {
      wipers: first({ wipers: 'dead' }).slice(0, 3), both: first({ wipers: 'dead', turn: 'dead' })[0], cabin: first({ wipers: 'dead', gauges: 'ok', turn: 'ok' }), lamp: first({ low_l: 'dead', low_r: 'ok' }), park: first({ park: 'dead', plate: 'dead', tail: 'dead' })[0],
      main: names(44).sort().join(), chain: F.above(24).map(f => f.n).join(), top: [52, 53, 51].every(n => F.dead(n).has('wipers')), none: first({ horn: 'ok' }).length, odd: first({ horn: 'dead', windows: 'dead' }).length > 1 }; });
    ok(JSON.stringify(R) === JSON.stringify({ wipers: [24, 51, 53], both: 51, cabin: [24], lamp: [19], park: 29, main: 'drl,low_l,low_r', chain: '51,53,52', top: true, none: 0, odd: true }), 'the fuse that explains it comes first, one that would have killed more is ruled out', JSON.stringify(R));
    // by hand: two marks, and the fuse is there
    await p.fill('#cfind', 'wipers');
    await p.locator('[data-c=wipers][data-v=dead]').click();
    ok(/24 WIPER/.test(await p.locator('#suspects .list button').first().textContent()) && await p.locator('#suspects .list button').count() > 1, 'one mark: the wiper fuse comes first');
    await p.fill('#cfind', 'turn');
    ok(await p.evaluate(() => document.activeElement?.id === 'cfind' && document.activeElement.value === 'turn'), 'the cursor stays in the field while the list changes');
    await p.locator('[data-c=turn][data-v=ok]').click();
    ok(await p.locator('#suspects .list button').count() === 1 && await p.evaluate(() => document.activeElement?.dataset.v === 'ok'), 'turn signals still work: only one fuse is left');
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_find.png' });
    await p.locator('#suspects .list button').click(); await run(2);
    const C = await p.evaluate(() => ({ t: document.querySelector('#fusetitle').textContent, lit: sienna.van.get('wiper_motor').state, box: sienna.van.get('fuses_3').state, lid: sienna.van.get('coin_box').state, body: sienna.van.get('hood').state, spot: sienna.fuses.spot.children.length, up: /51 AM1/.test(document.querySelector('#body').textContent) }));
    ok(C.t === 'WIPER, 25 A' && C.lit === 'hot' && C.box === 'solid' && C.lid === 'hidden' && C.body === 'ghost' && C.spot === 3 && C.up, 'its card: the parts it feeds glow, the lid is off, and it says what stands before it', JSON.stringify(C));
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_card.png' });
    // the lamp marker sits on the fuse itself
    const at = await p.evaluate(() => { const f = sienna.fuses.get(24), m = sienna.fuses.spot.children[0]; m.updateWorldMatrix(true, false); const e = m.matrixWorld.elements, c = sienna.van.root.worldToLocal(sienna.camera.position.clone().set(e[12], e[13], e[14])); return Math.hypot(c.x - f.p[0], c.y - f.p[2], c.z + f.p[1]); });
    ok(at < .0005, 'the light stands where the fuse is', String(at));
    // parts in the dash are looked at from the seats
    const seat = await p.evaluate(() => { const a = sienna, bad = []; for (const id of ['cluster', 'radio', 'climate', 'clock', 'switch_row', 'fuses_3']) { a.focus([id]); const c = a.van.box([id]).getCenter(a.camera.position.clone()); a.run(3); if (a.camera.position.x < c.x) bad.push(id); } return bad; });
    ok(!seat.length, 'what sits in the dash is shown from the seats', seat.join());
    // the drawing of a box: every slot can be tapped and reached with the keys
    await p.locator('.back').click(); await run(1);
    ok(await p.locator('.fmap [data-n]').count() === 20 && await p.locator('.fmap [data-n="24"]').getAttribute('aria-label') === '24, WIPER, 25 ampere', 'the box behind the dash shows its 20 fuses');
    ok(await p.evaluate(() => { const v = sienna.van, solid = i => v.get(i).meshes.filter(m => !m.userData.base.transparent), L = i => solid(i).every(m => m.material !== m.userData.base), none = i => v.get(i).meshes.every(m => m.material === m.userData.base); const on = L('fuses_3') && none('fuses_2'); sienna.fuses.clear(); const off = none('fuses_3'); sienna.fuses.open({ box: 'dash' }); return on && off; }), 'a lamp shines on the fuses under the dash, and only there');
    await p.locator('.fmap [data-n="28"]').focus(); await p.keyboard.press('Enter');
    ok(await p.textContent('#fusetitle') === 'STOP, 15 A', 'a slot opens with the keyboard');
    // a tap in the van: straight on a fuse of the side box
    await p.evaluate(() => sienna.fuses.open({ box: 'side' })); await run(3);
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_box.png' });
    const xy = await p.evaluate(() => { const a = sienna, f = a.fuses.get(9), v = a.van.root.localToWorld(a.camera.position.clone().set(f.p[0], f.p[2] + .0042, -f.p[1])).project(a.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; });
    await p.evaluate(([x, y]) => sienna.pick(x, y), xy);
    ok(await p.textContent('#fusetitle') === 'HORN, 10 A', 'a tap on the horn’s fuse in the van opens its card', await p.textContent('#fusetitle'));
    // relays: on the map, in the van, and as the next suspect when the fuse is whole
    await p.evaluate(() => sienna.fuses.open({ box: 'side' })); await run(3);
    ok(await p.locator('.fmap [data-r]').count() === 11 && await p.locator('.fmap [data-r="side:10"]').getAttribute('aria-label') === 'Starter relay', 'the long box shows its 11 relays by name');
    const rl = await p.evaluate(() => { const a = sienna, r = a.fuses.relay('side:10'), v = a.van.root.localToWorld(a.camera.position.clone().set(r.p[0], r.p[2] + r.s[2] / 2 - .0003, -r.p[1])).project(a.camera); a.pick((v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight); return [document.querySelector('#fusetitle').textContent, a.van.get('starter').state, a.fuses.spot.children.length, /28300-10020/.test(document.querySelector('#body').textContent)]; });
    ok(JSON.stringify(rl) === JSON.stringify(['Starter', 'hot', 3, true]), 'a tap on the starter relay in the van names it and lights up the starter', JSON.stringify(rl));
    if (process.env.SHOT) { await run(2); await p.screenshot({ path: process.env.SHOT + '_relay.png' }); }
    const nx = await p.evaluate(() => { const F = sienna.fuses; F.marks.clear(); F.marks.set('horn', 'dead'); F.open({ find: true }); return [...document.querySelectorAll('#suspects .list')].map(l => l.textContent); });
    ok(nx.length === 2 && /9 HORN/.test(nx[0]) && /^Horn/.test(nx[1]), 'a dead horn: first its fuse, then its relay', JSON.stringify(nx));
    const same = await p.evaluate(() => { const F = sienna.fuses, bad = []; for (const k of Object.keys(F.data.boxes)) for (const r of F.relays(k)) { F.open({ r: r.id }); if (document.querySelector('#fusetitle').textContent !== r.name || /undefined|null/.test(document.querySelector('#body').textContent)) bad.push(r.id); } return bad; });
    ok(!same.length, 'every relay has its card', same.join());
    // plugs: every fault code knows its wires, colors as words and as stripes, and where each one ends
    const pl = await p.evaluate(async () => {
      const a = sienna, P = a.plugs, q = s => document.querySelector(s);
      await a.care.load(); await P.load(); a.fuses.leave();
      const none = a.care.data.codes.filter(c => c.wire.length && !c.wire.every(w => P.of(w).length)).map(c => c.code), bad = [];
      for (const k of Object.keys(P.data.plugs)) { P.open({ k }); if (q('#plugtitle').textContent !== P.data.plugs[k].name || /undefined|null|https/.test(q('#body').textContent) || q('#body').querySelectorAll('.pins li').length !== P.data.plugs[k].pins.length) bad.push(k); }
      P.open({ k: 'crank_sensor' }); const one = [...document.querySelectorAll('.pins li')].map(l => l.textContent), lit = a.care.lines.children.length;
      P.open({ ecu: true }); const pins = document.querySelectorAll('.pins li').length;
      P.open(null); const gone = a.care.lines.children.length;
      a.care.show(a.care.data.codes.find(c => c.code === 'P0301')); a.ui.draw(); const code = q('#plugs').textContent; a.care.show(null); a.ui.draw();
      a.select('intake_hose'); a.ui.open('parts'); const door = [...document.querySelectorAll('#body .btn')].some(b => b.textContent === 'Plug and wire colors'); a.select(null); a.ui.open('care');
      return { none, bad, one, lit, pins, gone, code, door };
    });
    ok(!pl.none.length && !pl.bad.length && pl.pins === 98 && pl.door, 'every fault code has its plug, every plug its page, the computer its 98 pins', JSON.stringify([pl.none, pl.bad, pl.pins, pl.door]));
    ok(/^1black with a white stripe.*E11, pin 16/.test(pl.one[0]) && pl.lit > 0 && !pl.gone, 'the crank sensor: black with a white stripe to E11-16, its way lit, and dark again afterwards', JSON.stringify([pl.one, pl.lit, pl.gone]));
    ok(/Ignition coil 1.*blue with a red stripe.*Injector 1/.test(pl.code), 'misfire on 1 shows coil and injector with their colors', pl.code.slice(0, 200));
    if (process.env.SHOT) { await p.evaluate(() => sienna.plugs.open({ k: 'air_meter' })); await run(2); await p.screenshot({ path: process.env.SHOT + '_plug.png' }); await p.evaluate(() => sienna.plugs.open(null)); }
    await p.evaluate(() => sienna.fuses.open({ n: 42 }));
    await p.evaluate(() => sienna.fuses.open({ r: 'side:0' }));
    ok(/Empty slot/.test(await p.textContent('#body')) && !/Its pins|Fuses to check/.test(await p.textContent('#body')) && await p.evaluate(() => sienna.fuses.switching(['fans']).every(r => !r.empty) && sienna.fuses.data.boxes.side.names.filter(r => r.empty).length === 2), 'the two relays of the towing package are not in this van');
    await p.evaluate(() => sienna.fuses.open({ n: 42 }));
    ok(/With it the slot holds 40 A, without it 30 A/.test(await p.textContent('#body')), 'a slot that depends on the towing package says so');
    await p.click('#tab-van'); await run(.5);
    ok(await p.evaluate(() => !sienna.fuses.at && !sienna.fuses.spot.children.length && sienna.van.get('hood').state === 'solid' && sienna.van.get('fuse_lid_2').state === 'solid'), 'leaving the tab puts the lid back and switches the light off');
    await p.evaluate(() => sienna.select('fuses_2', true));
    await p.getByRole('button', { name: 'What each fuse feeds' }).click();
    ok(await p.textContent('#fusetitle') === 'Long box beside the battery', 'the card of the fuses leads to their box');
    ok(!errs.length, 'fuses: no errors in the console', errs.join(' | '));
    await p.context().close();
  }
  if (!only || only === 'live') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    await p.click('#tab-care');
    ok(await p.locator('#circuits .list button').count() === 6, 'six circuits on the first page of Care');
    await p.locator('#circuits').getByRole('button', { name: /Radiator fans/ }).click();
    await p.waitForSelector('#livetitle');
    const D = await p.evaluate(() => { const L = sienna.live, C = L.data.circuits, van = sienna.van, box = van.box([...van.parts.keys()]).expandByScalar(.02), out = [], doors = [];
      for (const [k, c] of Object.entries(C)) for (const e of c.e) if (e.slot && L.door(e.slot)?.textContent !== `Watch the circuit: ${c.name.replace(/^[A-Z](?!\/)/, x => x.toLowerCase())}`) doors.push(e.slot);
      for (const w of L.wires) for (const q of w.P) if (!box.containsPoint(q)) out.push(w.id);
      return { doors, out, drawn: L.wires.length, due: C.fans.w.filter(w => w.p).length, pins: document.querySelectorAll('.net .pin').length, named: Object.values(C.fans.n).filter(q => q[2]).length }; });
    ok(!D.doors.length && !D.out.length && D.drawn === D.due && D.drawn > 15 && D.pins === D.named, 'every relay leads to its circuit, the wires stay inside the van, and every pin can be tapped', JSON.stringify(D));
    // by hand: warm up the coolant, and the fans turn, in the van and on the drawing
    const turned = () => p.evaluate(() => ['fan_l', 'fan_r'].map(i => sienna.van.parts.get(i).group.quaternion.x));
    const rest = await turned();
    await p.locator('#live-temp').fill('96'); await run(1);
    const slow = await turned();
    ok(/^Slow/.test(await p.textContent('#livetell')) && slow.every((x, i) => Math.abs(x - rest[i]) > .01), 'at 96 °C both fans run slowly', `${rest} ${slow}`);
    await p.locator('.net [data-p=f33]').click();
    ok(/6\.\d V/.test(await p.textContent('#livemeter')) && /pin 3\..*white with a red stripe/.test(await p.textContent('#livemeter')), 'the meter reads the pin and names its wire', await p.textContent('#livemeter'));
    await p.locator('.net [data-p=f13]').focus(); await p.keyboard.press('Enter');
    ok(await p.evaluate(() => sienna.live.probe === 'f13'), 'the meter works from the keyboard as well');
    await p.locator('#live-temp').fill('100');
    ok(/^Fast/.test(await p.textContent('#livetell')), 'at 100 °C they run fast');
    await p.locator('[data-k=key][data-i="0"]').click();
    ok(/^Key off/.test(await p.textContent('#livetell')) && await p.evaluate(() => sienna.live.wires.every(w => !w.v)), 'key off: no current anywhere');
    await p.locator('[data-k=key][data-i="1"]').click();
    // in traffic the fans hold the temperature by themselves
    await p.locator('[data-k=idle]').click(); await run(30);
    const hot = await p.evaluate(() => sienna.live.c.temp); await p.locator('[data-k=idle]').click();
    ok(hot > 80 && hot < 100, 'idling in traffic the fans keep the coolant between 83 and 98 °C', String(hot));
    // break something
    await p.locator('#live-temp').fill('30');
    await p.locator('#livefaults [data-f=plug]').click();
    ok(/^Fast/.test(await p.textContent('#livetell')) && await p.locator('#livetable .list button').count() > 1 && await p.locator('#livefaults [data-f=plug]').getAttribute('aria-pressed') === 'true', 'plug off the temperature switch: fast when cold, and the meter shows where');
    await p.getByRole('button', { name: 'Hide a fault from me' }).click();
    const q = await p.evaluate(() => ({ id: sienna.live.quiz.f.id, other: sienna.live.C.f.find(f => f !== sienna.live.quiz.f).id, tells: !!document.querySelector('.net .dead') }));
    await p.locator(`#livequiz [data-f=${q.other}]`).click();
    ok(!q.tells && /^Not that/.test(await p.textContent('#livequiz [role=status]')) && await p.locator(`#livequiz [data-f=${q.other}]`).isDisabled(), 'a hidden fault does not show, and a wrong guess is ruled out');
    await p.locator(`#livequiz [data-f=${q.id}]`).click();
    ok(/^Right\./.test(await p.textContent('#livefaults [role=status]')), 'the right guess is praised');
    // the enlarged drawing is the same drawing
    await p.click('#livesize');
    const big = await p.locator('#livebig .net').boundingBox();
    ok(big.width > 380 && await p.locator('.net').count() === 1 && await p.evaluate(() => { const a = document.querySelector('#livebig').getBoundingClientRect(), b = document.querySelector('#panel').getBoundingClientRect(); return a.right <= b.left + 1; }), 'enlarged, the diagram stands beside the panel', JSON.stringify(big));
    await p.locator('#livebig .btn').click();
    // all six draw and settle, and the empty battery rattles
    for (const k of ['pump', 'start', 'charge', 'ac', 'spark']) {
      await p.evaluate(k => sienna.live.open(k), k); await run(.5);
      ok(await p.evaluate(() => { const L = sienna.live; return L.S.settled && L.wires.length > 3 && document.querySelectorAll('.net path').length > 30 && [...document.querySelectorAll('.net path')].every(q => !/NaN|undefined/.test(q.getAttribute('d'))); }), `${k}: draws and comes to rest`);
    }
    const R = await p.evaluate(() => { const L = sienna.live; L.open('start'); L.hit(L.C.f.find(f => f.id === 'bat')); L.set('key', 2); let n = 0, was = L.S.on.sol; for (let i = 0; i < 60; i++) { L.step(.033); if (L.S.on.sol !== was) { n++; was = L.S.on.sol; } } return { n, text: document.querySelector('#livetell').textContent }; });
    ok(R.n > 6 && /^Rattling/.test(R.text), 'an empty battery makes the starter rattle', JSON.stringify(R));
    // the real plug with its wires, up close
    const N = await p.evaluate(async () => { const a = sienna, P = a.plugs; await a.care.load(); a.live.leave(); const bad = []; for (const k of a.care.data.real) { P.open({ k }); P.near(k); a.go?.(0); const w = a.care.data.wires[k][0], v = a.camera.position.constructor, q = a.mover.fly ? null : 1; if (![...document.querySelectorAll('#body .btn')].some(b => b.textContent === 'Look at the plug') || a.care.lines.children.length) bad.push(k); } const st = a.van.stateOf(a.van.get('engine_cover') ?? { id: 'hood' }); P.leave(); return { n: a.care.data.real.length, bad, st }; });
    ok(N.n >= 25 && !N.bad.length && N.st === 'ghost', 'every plug of the engine can be looked at up close', JSON.stringify(N));
    // two turns of the crankshaft: six sparks in the firing order, each with an answer; without coil 3 one answer is missing
    const Z = await p.evaluate(() => { const L = sienna.live, go = f => { L.open('spark'); if (f) L.hit(L.C.f.find(q => q.id === f)); L.ang = 0; const s = [], a = []; let was = 0; for (let i = 0; i < 460; i++) { L.step(.025); const n = L.c.ans; if (n && n !== was) { if (L.S.on[`coil_${n}*`]) s.push(n); if (L.volts('ef') < 1) a.push(n); } was = n; } return [s.join(''), a.join('')]; }; return { good: go(), three: go('coil3'), igf: go('igf'), crank: go('crank'), text: document.querySelector('#livetell').textContent, scope: document.querySelectorAll('#livescope path').length }; });
    ok(Z.good.join() === '123456,123456' && Z.three.join() === '12456,12456' && Z.igf.join() === '123456,' && Z.crank.join() === ',' && /No call, no spark/.test(Z.text) && Z.scope === 9, 'six sparks in the firing order, and each fault takes away what it should', JSON.stringify(Z));
    // away and back
    await p.click('#tab-van');
    ok(await p.evaluate(() => { const L = sienna.live, v = sienna.van; return !L.at && !L.group && !v.turns && !v.xray && !document.querySelector('.net') && [...v.parts.values()].every(q => v.stateOf(q) === 'solid'); }), 'leaving Care clears the wires and the glass van');
    await p.evaluate(async () => { sienna.ui.open('care'); await sienna.fuses.load(); sienna.fuses.open({ r: 'side:8' }); });
    await p.getByRole('button', { name: 'Watch the circuit: radiator fans' }).click();
    ok(await p.evaluate(() => sienna.live.at === 'fans'), 'the card of a relay leads to its circuit');
    ok(!errs.length, 'no errors with the live circuits', errs.join(' | ').slice(0, 300));
    await p.context().close();
    const f = await open({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
    await f.p.evaluate(async () => { sienna.ui.open('care'); await sienna.live.load(); sienna.live.open('fans'); });
    const w = await f.p.evaluate(() => { const a = document.querySelector('.netbox .net').getBoundingClientRect(), s = a.width / 344; sienna.live.enlarge(); const b = document.querySelector('#livebig').getBoundingClientRect(); return { a: a.width, tap: 20 * s, side: document.documentElement.scrollWidth, b: [b.left, b.right, b.top, b.bottom] }; });
    ok(w.a > 300 && w.side <= 390 && w.b[0] >= 0 && w.b[1] <= 390 && w.b[2] >= 0 && w.b[3] <= 844 && !f.errs.length, 'on a phone the diagram fits, small and enlarged', JSON.stringify(w));
    await f.p.context().close();
  }
  if (!only || only === 'film') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 }, acceptDownloads: true });
    // a van with something open, lifted and off has to come back exactly like that
    await p.click('#tab-wrench');
    await p.evaluate(() => { const a = sienna; a.shop.doChain(['wheel_rr'].flatMap(i => a.shop.chain([i])), { watch: false }); });
    await run(60);
    await p.evaluate(() => { sienna.van.set('hood', 1); sienna.van.set('lift', .6); }); await run(4);
    const state = () => p.evaluate(() => { const { van, shop, camera } = sienna, r = x => +x.toFixed(4); return JSON.stringify([van.now, van.target, [...van.off.keys()], shop.taken, [...van.parts.values()].flatMap(q => q.group.position.toArray().map(r)), [...van.parts.values()].flatMap(q => q.fx.map(f => f.u)), camera.position.toArray().map(r), Object.values(van.lift).map(g => g.visible), sienna.look.style, van.host, [...van.parts.values()].map(q => q.state)]); });
    const before = await state();
    await p.click('#tab-stories');
    await p.locator('.clip').click();
    await p.waitForFunction(() => sienna.film.on);
    ok(await p.evaluate(() => getComputedStyle(document.querySelector('#panel')).display === 'none' && !document.querySelector('#film').hidden), 'the film takes over the window');
    const at = t => p.evaluate(t => { const f = sienna.film, r = x => +x.toFixed(5); f.play(false); f.seek(t); f.pose(f.t); return JSON.stringify([sienna.camera.position.toArray().map(r), sienna.camera.fov, sienna.van.now, sienna.van.theta, [...sienna.van.parts.values()].flatMap(q => q.group.position.toArray().map(r))]); }, t);
    const a1 = await at(26.3); await at(60); await at(3); const a2 = await at(26.3);
    ok(a1 === a2, 'a moment looks the same however you get there');
    const words = await p.evaluate(() => { const f = sienna.film; return f.film.at.map((a, i) => { f.seek(a + f.film.shots[i].d * .6); f.pose(f.t); f.controls(); return f.said.textContent; }); });
    ok(words.every(w => w.length > 5) && new Set(words).size === words.length, 'every shot says something, also to a screen reader', JSON.stringify(words));
    ok(/(\d\d) of \1 match/.test(words.join()) && /381 parts/.test(words.join()), 'its numbers come from the model');
    await p.keyboard.press('Escape');
    await p.click('#tab-wrench'); await run(.2);
    const after = await state();
    ok(before === after, 'closing it gives back the van as it was', (() => { const A = JSON.parse(before), B = JSON.parse(after); return A.map((x, i) => JSON.stringify(x) === JSON.stringify(B[i]) ? '' : i).join(' '); })());
    // every repair film: right order, nothing forgotten, all bolts of what came off are undone, the camera always somewhere real
    const J = await p.evaluate(async () => {
      const a = sienna, { film, shop, van } = a, bad = [], n = [];
      for (const j of shop.data.jobs.filter(j => j.id !== 'all')) {
        await film.start('job', j);
        const F = film.film, ids = F.steps.map(s => s.id), eng = shop.data.engine.parts;
        ids.forEach((id, i) => { if (id === 'block' && j.id === 'engine') return; for (const q of shop.svc(id).needs) if (!ids.slice(0, i).includes(q) && ids.indexOf(q) !== i) { let h = q; while (h && !ids.slice(0, i).includes(h)) h = shop.svc(h).rides; if (!h) bad.push(`${j.id}: ${id} before ${q}`); } });
        for (let i = 0; i < F.shots.length; i += Math.max(1, F.shots.length >> 3)) { film.seek(F.at[i] + .3); film.pose(film.t); if (![...a.camera.position.toArray(), a.camera.fov].every(Number.isFinite) || a.camera.position.y < .05) bad.push(`${j.id}: camera ${i}`); }
        film.seek(F.len); film.pose(F.len);
        const want = j.id === 'engine' ? ['block'] : j.parts;
        if (!want.every(id => shop.gone(id) && van.off.get(id)?.t === 1 || van.off.has(shop.svc(id).rides))) bad.push(`${j.id}: not off`);
        for (const s of F.steps) if (s.fx.some(f => f.f.u !== 1)) bad.push(`${j.id}: ${s.id} still held`);
        n.push(j.id + ' ' + ids.length + ' ' + Math.round(F.len) + 's');
        film.stop();
      }
      return { bad, n };
    });
    ok(!J.bad.length && J.n.length === 16, 'sixteen repair films: order, bolts and camera hold', J.bad.slice(0, 8).join('; '));
    console.log('      ' + J.n.join(', '));
    // and every one the other way round: starts with all of it off, ends with all of it on, and says Toyota's torque
    const Z = await p.evaluate(async () => {
      const { film, shop, van, camera } = sienna, bad = [], n = [];
      for (const j of shop.data.jobs.filter(j => j.id !== 'all')) {
        await film.start('back', j);
        const F = film.film, last = F.steps.length;
        film.seek(0); film.pose(0);
        if (van.off.size !== last || F.steps.some(s => s.fx.some(f => f.f.u !== 1))) bad.push(`${j.id}: does not start apart`);
        const at = F.shots.map((s, i) => [s, F.at[i]]).slice(1, -1), seen = [];
        for (const [s, a] of at) {
          const x = F.steps[s.step], q = x.pull ? [] : shop.tight(x.id), text = s.cap.s.join(' ');
          seen.push(s.step);
          if (/hammer|puller|Pry bar|fork|Trim clip|impact gun|filter wrench/i.test(text) && !x.pull) bad.push(`${j.id}: ${x.id} goes back with ${text}`);
          if (q.length > 3 ? !/different torques/.test(text) : q.some(w => !text.includes(w)) || !q.length && / N·m/.test(text)) bad.push(`${j.id}: torque of ${x.id}`);
          if (x.fx.length && x.out[1] > x.fx[0].a + 1e-6) bad.push(`${j.id}: ${x.id} is bolted before it is there`);
          film.seek(a + s.d - .01); film.pose(film.t);
          if (van.off.has(x.id) || x.fx.some(f => f.f.u !== 0) || ![...camera.position.toArray()].every(Number.isFinite)) bad.push(`${j.id}: ${x.id} not back`);
        }
        if (seen.join() !== seen.map((_, i) => last - 1 - i).join()) bad.push(`${j.id}: order`);
        film.seek(F.len); film.pose(F.len);
        if (van.off.size || shop.pull || [...van.parts.values()].some(p => p.fx.some(f => f.u))) bad.push(`${j.id}: not whole at the end`);
        n.push(j.id + ' ' + Math.round(F.len) + 's');
        film.stop();
      }
      return { bad, n };
    });
    ok(!Z.bad.length && Z.n.length === 16, 'and sixteen films that put it back: order, bolts, torque', Z.bad.slice(0, 8).join('; '));
    // brakes: the caliper hangs from a wire, the hose stays closed and follows
    const H = await p.evaluate(async () => {
      const { film, shop, van } = sienna;
      await film.start('job', shop.data.jobs.find(j => j.id === 'brakes'));
      film.seek(film.film.len); film.pose(film.t);
      const c = van.get('caliper_fr'), hose = c.fx.at(-1).u, up = c.group.position.y - c.org.y, m = van.hose, a = m.m.geometry.attributes.position;
      let far = 0; for (let i = 0; i < a.count; i++) far = Math.max(far, Math.abs(m.k[i]));
      const text = film.film.shots.flatMap(s => s.cap?.s ?? []).join(' '); film.stop();
      return { hose, up, far, bent: m.was, text };
    });
    ok(H.hose === 0 && Math.abs(H.up - .16) < 1e-6 && H.far === 1 && !/brake fluid/.test(H.text) && /never by its hose/.test(H.text), 'for brake pads the caliper hangs up and its hose stays on', JSON.stringify(H));
    // and the same with your own hands
    await p.evaluate(() => { const { shop } = sienna; shop.clear(); shop.enter(true); shop.job = shop.data.jobs.find(j => j.id === 'brakes'); shop.doChain(shop.jobLeft(shop.job)); }); await run(140);
    const W = await p.evaluate(() => { const { shop, van } = sienna; return [!shop.task, shop.isOff('pads_fr') && shop.isOff('pads_fl'), van.get('caliper_fl').fx.at(-1).u, shop.drained.has('brake'), van.off.get('caliper_fl').hung, JSON.parse(localStorage.getItem('sienna-garage')).includes('caliper_fl~')]; });
    ok(W.join() === 'true,true,0,false,true,true', 'the wrench does it the same way', W.join());
    await p.evaluate(() => { const { shop } = sienna; shop.tryBack('pads_fl'); }); await run(30);
    await p.evaluate(() => { const { shop } = sienna; shop.tryBack('caliper_fl'); }); await run(30);
    ok(await p.evaluate(() => { const { shop, van } = sienna; return !shop.task && !shop.isOff('caliper_fl') && van.get('caliper_fl').fx.every(f => f.u === 0); }), 'and puts it back');
    // the job on paper
    await p.evaluate(() => { const { shop, ui } = sienna; shop.clear(); shop.job = null; sienna.van.selected = null; ui.open('wrench'); shop.job = shop.data.jobs.find(j => j.id === 'alt'); ui.draw(); });
    await p.getByRole('button', { name: 'Job sheet to print' }).click();
    await p.waitForSelector('#paper[open]');
    const Q = await p.evaluate(async () => {
      const { line, sheet } = await import('./js/sheet.js'), { shop } = sienna, bad = [], t = document.querySelector('#paper div:last-child').shadowRoot.textContent;
      for (const j of shop.data.jobs.filter(j => j.id !== 'all')) {
        const L = line(shop, j), el = sheet(sienna, j), n = el.querySelectorAll('ol li').length, x = el.textContent;
        if (L.join() !== shop.jobLeft(j).filter(i => i !== '@engine').join()) bad.push(j.id + ' order');
        if (n !== 2 * (L.length + (j.id === 'engine'))) bad.push(`${j.id} ${n} lines`);
        if (/undefined|null|NaN/.test(x)) bad.push(j.id + ' words');
        for (const i of L) for (const w of shop.tight(i)) if (!x.includes(w.split(' N·m')[0].replace('not in our books', '______'))) bad.push(`${j.id} torque of ${i}: ${w}`);
      }
      const N = (await (await fetch('assets/notes.json')).json()).parts, b = sheet(sienna, shop.data.jobs.find(j => j.id === 'belt')).textContent;
      for (const [i, n] of Object.entries(N)) {
        if (!sienna.van.parts.has(i)) bad.push(`note for ${i}`);
        for (const [w, no] of n.new ?? []) if (!w || !/^([0-9A-Z]{5}-[0-9A-Z]{5}(, )?)+$/.test(no)) bad.push(`${i} ${no}`);
        for (const [w, src] of n.on ?? []) if (w.length < 20 || !/^(RM|ACRM)\d+\w+ \d\d-\d+/.test(src)) bad.push(`${i} ${src}`);
        for (const c of n.check ?? []) if (c.length !== 5 || !c[1] && !c[2] || !/^(RM|ACRM)\d+\w+ \d\d-\d+/.test(c[4])) bad.push(`${i} ${c[0]}`);
      }
      if (!/two full turns/.test(b) || !/16271-20020/.test(b) || !/617 to 853/.test(b) || !/647 to 843/.test(b) || !/Yours: _/.test(b)) bad.push('belt sheet without Toyota’s notes');
      return { bad, alt: /27060-0A040/.test(t) && /Battery cables/.test(t) && /Ratchet, 3\/8 in, 14 mm/.test(t) && /1 bolt, 14 mm: 58 N·m/.test(t) && /1 bolt, 12 mm: 18 N·m/.test(t) };
    });
    ok(!Q.bad.length && Q.alt, 'every job has a sheet with all its steps, off and on', JSON.stringify(Q));
    // on paper a long one starts at the top of the first page, and nothing but the sheet is there
    await p.evaluate(() => { document.querySelector('#paper').close(); return sienna.ui.paper(sienna.shop.data.jobs.find(j => j.id === 'belt')); });
    await p.waitForSelector('#paper[open]');
    await p.emulateMedia({ media: 'print' });
    const top = await p.evaluate(() => { const d = document.querySelector('#paper[open]'), r = d.getBoundingClientRect(), a = d.lastElementChild.shadowRoot.querySelector('article').getBoundingClientRect(); return { top: r.top, all: a.height <= r.height + 1, high: a.height > innerHeight, clear: getComputedStyle(document.querySelector('canvas')).display === 'none' || !document.querySelector('canvas').offsetParent }; });
    await p.emulateMedia({ media: null });
    ok(Math.abs(top.top) < 1 && top.all && top.high && top.clear, 'printed, a long sheet starts at the top of page one', JSON.stringify(top));
    const file = p.waitForEvent('download');
    await p.getByRole('button', { name: 'Save as a file' }).click();
    const paper = fs.readFileSync(await (await file).path(), 'utf8');
    ok(/^<!DOCTYPE html>/.test(paper) && /Lay out/.test(paper) && !/<script|https?:/.test(paper), 'and saves as one file that needs nothing else', paper.slice(0, 80));
    if (process.env.SHOT) { await p.screenshot({ path: process.env.SHOT + '_paper.png' }); await p.pdf({ path: process.env.SHOT + '_paper.pdf', format: 'Letter' }); }
    await p.getByRole('button', { name: 'Close', exact: true }).click();
    // every fault code film
    const K = await p.evaluate(async () => {
      const { film, care, camera } = sienna, bad = [];
      for (const c of care.data.codes) {
        await film.start('code', c);
        const F = film.film;
        for (const i of [0, 1, F.shots.length - 1]) { film.seek(F.at[i] + F.shots[i].d * .7); film.pose(film.t); if (![...camera.position.toArray(), camera.fov].every(Number.isFinite)) bad.push(c.code); }
        if (F.shots.length !== c.check.length + 2 + !!c.wire.length || F.shots.some(s => /undefined|null|NaN/.test(JSON.stringify({ c: s.cap, t: s.title })))) bad.push(c.code + ' shots');
        film.stop();
      }
      return { bad, n: care.data.codes.length, lines: care.lines.children.length };
    });
    ok(!K.bad.length && K.n >= 50 && K.lines === 0, `${K.n} fault code films run and leave no wire behind`, K.bad.slice(0, 8).join());
    // saving gives a video file
    await p.evaluate(async () => { const { film, care } = sienna; await film.start('code', care.data.codes[0]); film.film.len = 1.2; film.film.cues = []; });
    if (await p.getByRole('button', { name: 'Save video' }).count()) {
      const got = p.waitForEvent('download', { timeout: 60000 });
      await p.getByRole('button', { name: 'Save video' }).click();
      await p.evaluate(async () => { const f = sienna.film; while (f.rec) { f.frame(performance.now()); await new Promise(r => setTimeout(r, 60)); } });
      const d = await got, size = fs.statSync(await d.path()).size;
      ok(/^sienna-.+\.(mp4|webm)$/.test(d.suggestedFilename()) && size > 5000, 'Save video gives a video file', `${d.suggestedFilename()} ${size}`);
    }
    ok(!errs.length, 'no errors in the console', errs.slice(0, 3).join(' | '));
    if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_film.png' });
    await p.close();
    // a phone held upright: the words stand under the picture
    const q = await open({ viewport: { width: 390, height: 800 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
    await q.p.evaluate(async () => { await sienna.film.start('job', sienna.shop.data.jobs.find(j => j.id === 'alt')); const f = sienna.film; f.play(false); f.seek(6); f.draw(); });
    ok(await q.p.evaluate(() => { const f = sienna.film; return f.T.y > f.F.y + f.F.h && f.F.w === 390 && document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('#film button')].every(b => { const r = b.getBoundingClientRect(); return r.height >= 44 && r.right <= innerWidth && r.left >= 0; }); }), 'on a phone the words stand under the picture and every button is in reach');
    if (process.env.SHOT) await q.p.screenshot({ path: process.env.SHOT + '_film_phone.png' });
    ok(!q.errs.length, 'no errors on the phone', q.errs.slice(0, 3).join(' | '));
  }

  // the 3D build of a part: its pieces, how it works, and how it sits on the van
  if (!only || only === 'pieces') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } }), got = [];
    p.on('request', r => got.push(r.url()));
    await p.evaluate(() => sienna.select('caliper_fl'));
    ok(!got.some(u => u.includes('pieces.json')) && await p.isVisible('#build'), 'the card of a part offers its 3D build and loads nothing for it yet');
    await p.click('#build');
    await p.waitForFunction(() => sienna.lab.part && !sienna.lab.part.wait, null, { timeout: 30000 }); await run(2);
    const s0 = await p.evaluate(() => { const L = sienna.lab; return { on: L.on, kind: L.view.kind, n: L.steps().length, head: document.querySelector('#parttitle').textContent, tabs: [...document.querySelectorAll('#buildtabs button')].map(b => b.textContent).join() }; });
    ok(s0.on && s0.kind === 'asm' && s0.n > 1 && s0.head === 'Brake caliper, front left' && s0.tabs === 'Pieces,How it works,On the van', 'it opens on the bench with three views', JSON.stringify(s0));
    await p.evaluate(() => { const L = sienna.lab; L.go(L.steps().length); }); await run(6);
    const wide = await p.evaluate(() => { const L = sienna.lab; return [L.T === L.steps().length, L.box().getSize(new L.c.constructor()).length() / L.box(0).getSize(new L.c.constructor()).length()]; });
    ok(wide[0] && wide[1] > 1.25, 'step by step it comes apart', String(wide));
    const by = await p.evaluate(() => {
      const L = sienna.lab, a = L.asm.get(L.view.asm), said = [], toast = sienna.ui.toast; sienna.ui.toast = t => said.push(t);
      L.back = false; L.T = L.goal = 0; L.hands = true; L.miss = 0;
      const id = k => a.steps[k].p[0][0], pick = k => { L.tryPiece(L.piece.get(id(k))); L.T = L.goal; };
      pick(1); const wrong = L.goal; pick(0); const right = L.goal;
      for (let k = 1; k < a.steps.length; k++) pick(k);
      sienna.ui.toast = toast; L.hands = false;
      return [wrong, right, L.goal === a.steps.length, said];
    });
    ok(by[0] === 0 && by[1] === 1 && by[2] && /not yet/.test(by[3][0]) && /1 wrong pick/.test(by[3].at(-1)), 'by hand it takes the right piece only', JSON.stringify(by));
    await p.click('#buildtabs [data-k=fit]'); await run(1);
    const fit = await p.evaluate(() => { const L = sienna.lab, s = L.s, at = () => s.bolts.map(b => b.g.o.matrix.elements.slice(12, 15)), a = at(), q = L.rig.p('caliper_fl').o.matrix.elements.slice(12, 15); L.set('out', 1); L.run(.05); const b = at(), w = L.rig.p('caliper_fl').o.matrix.elements.slice(12, 15), d = (x, y) => Math.hypot(...x.map((v, k) => v - y[k])); return [a.length, Math.min(...a.map((x, i) => d(x, b[i]))), d(q, w), document.querySelector('#body').innerText.includes('What holds it')]; });
    ok(fit[0] > 0 && fit[1] > .03 && fit[2] > .05 && fit[3], 'on the van its fasteners come out, and then the part', String(fit));
    await p.evaluate(() => { [...document.querySelectorAll('#body button')].find(b => b.textContent === 'Back to the van').click(); }); await run(.3);
    ok(await p.evaluate(() => !sienna.lab.on && !sienna.lab.part && sienna.van.selected === 'caliper_fl' && !!document.querySelector('#build')), 'and back to the van, with the same part chosen');

    // every part of the van, cut into the pieces of the book. In four goes, so that no single one runs long
    const cut = { n: 0, pieces: 0, bad: [], names: 0 };
    await p.evaluate(async () => { const L = sienna.lab; await L.library(); await L.info(); await Promise.all([...new Set(Object.values(L.book).filter(b => b.asm).map(b => b.asm))].map(a => L.detail(a))); });
    for (let k = 0; k < 4; k++) {
      const c = await p.evaluate(k => {
        const L = sienna.lab, ids = [...sienna.van.parts.keys()], out = { n: 0, pieces: 0, bad: [], names: 0 };
        ids.forEach((id, i) => {
          if (i % 4 !== k) return;
          const a = L.cut(id), b = L.book[id], part = sienna.van.get(id);
          out.n++; out.pieces += a.pieces.length;
          if (!a.pieces.length) out.bad.push(id + ' has no pieces');
          if (a.lost) out.bad.push(`${id}: ${a.lost} bodies of the book not in the model`);
          if (part.bodies) { const far = Math.max(...part.bodies.map(q => q.off)); if (far > .0035) out.bad.push(`${id}: a body ${(far * 1000).toFixed(1)} mm from its place in the book`); const tri = part.bodies.reduce((s, q) => s + q.idx.length, 0), was = part.meshes.reduce((s, m) => s + (m.geometry.index?.count ?? m.geometry.attributes.position.count), 0); if (tri !== was) out.bad.push(`${id}: ${was - tri} corners lost`); }
          for (const q of a.pieces) { if (!q.name || !(q.fn || q.about)) out.bad.push(`${id}: ${q.id} says nothing`); if (q.out.some(v => !Number.isFinite(v.x + v.y + v.z))) out.bad.push(`${id}: ${q.id} goes nowhere`); }
          const seen = new Set(a.steps.flatMap(s => s.p.map(x => x[0])));
          if (a.steps.length && !b.asm && seen.size >= a.pieces.length) out.bad.push(`${id}: nothing is left on the bench`);
          if (a.steps.some(s => !s.do)) out.bad.push(`${id}: a step without words`);
        });
        return out;
      }, k);
      cut.n += c.n; cut.pieces += c.pieces; cut.bad.push(...c.bad);
    }
    ok(cut.n === 381 && !cut.bad.length, `all ${cut.n} parts come apart into ${cut.pieces} named pieces, and no surface is lost`, cut.bad.slice(0, 8).join(' | '));
    ok(!errs.length, 'no errors in the console', errs.join(' | '));
    await p.context().close();
  }

  if (!only || only === 'works') {
    const { p, errs, run } = await open({ viewport: { width: 1200, height: 760 } });
    await p.evaluate(async () => { const L = sienna.lab; await L.library(); await L.info(); await Promise.all([...new Set(L.works.flatMap(w => w.pieces ?? []))].map(a => L.detail(a))); });
    const who = await p.evaluate(() => { const L = sienna.lab, ids = [...sienna.van.parts.keys()], fits = (id, k) => id === k || id.replace(/_(r|l|f)$/, '') === k || id.replace(/_(fr|fl|rr|rl)$/, '') === k; return [ids.filter(id => !L.worksOf(id).length), L.works.flatMap(w => w.for.filter(k => !ids.some(id => fits(id, k))).map(k => `${w.name}: ${k}`)), L.works.length]; });
    ok(!who[0].length && !who[1].length, `every part takes part in one of the ${who[2]} mechanisms`, JSON.stringify(who));
    // every mechanism at both ends of every lever, switch and slider
    const bad = await p.evaluate(() => {
      const L = sienna.lab, bad = [], ids = [...sienna.van.parts.keys()];
      for (const w of L.works) for (const id of [...new Set([ids.find(id => L.worksOf(id).includes(w)), ids.findLast(id => L.worksOf(id).includes(w))])]) {
        const say = t => bad.push(`${w.name} (${id}): ${t}`);
        try {
          L.part = { id, tab: 'works', name: '' }; L.enter(); L.begin(w);
          const s = L.s, look = t => {
            for (let k = 0; k < 3; k++) L.run(.05);
            if (L.rig.all.some(g => g.o.matrix.elements.some(x => !Number.isFinite(x) || Math.abs(x) > 40))) say(`${t}: a piece flies off`);
            if (L.rig.flows.some(f => !Number.isFinite(f.at + f.L) || f.q.children[0].geometry.attributes.position.array.some(x => !Number.isFinite(x)))) say(`${t}: a flow is broken`);
            const words = [w.tell?.(s), ...(w.meters?.(s) ?? []).flat(), ...L.inputs().filter(i => i.type === 'range').map(i => L.show1(i, s[i.k]))].join(' ');
            if (/undefined|NaN|null|Infinity/.test(words)) say(`${t}: says "${words}"`);
          };
          look('at rest');
          for (const i of L.inputs()) for (const v of i.type === 'range' ? [i.min, i.max] : i.type === 'pick' ? i.of.map(x => x[0]) : i.type === 'switch' ? [1, 0] : [1]) { L.set(i.k, v); look(`${i.name} ${v}`); }
          for (const v of (typeof w.views === 'function' ? w.views(s) : w.views) ?? []) { const b = L.spot(v); if (!b || b.isEmpty() || !Number.isFinite(b.min.x + b.max.y)) say(`no place for the look "${v.name}"`); }
          if (L.rig.bounds().isEmpty()) say('nothing on the bench');
          if (!w.about || !w.tell) say('explains nothing');
        } catch (e) { say(e.message); }
      }
      return bad;
    });
    ok(!bad.length, 'each one moves from end to end, and nothing flies off', bad.slice(0, 8).join(' | '));
    // links keep their length: checked on the finished picture, not on the numbers that made it
    const len = await p.evaluate(() => {
      const L = sienna.lab, V = L.c.constructor, J = L.J, bad = [], P = a => new V(a[0], a[2], -a[1]);
      const go = (id, name) => { L.part = { id, tab: 'works', name: '' }; L.enter(); L.begin(L.works.find(w => w.name === name)); return L.s; }, mir = (p, y) => [p[0], p[1] * y, p[2]];
      const on = (g, p) => P(p).applyMatrix4(g.m), gap = (what, a, b, most) => { const d = a.distanceTo(b) * 1000; if (!(d < most)) bad.push(`${what} ${d.toFixed(1)} mm apart`); };
      let s = go('strut_f_r', 'Front suspension'); L.set('one', 0);
      for (const z of [-70, -30, 40, 70]) { L.set('z', z); L.run(.05); const S = J.strut; gap(`ball joint at ${z}`, on(L.rig.p('lca_r'), S.ball), on(L.rig.p('knuckle_fr'), S.ball), .2); gap(`strut rod at ${z}`, on(L.rig.p('strut_f_r', 'Rod'), S.top), P(S.top), .2); const u = on(L.rig.p('strut_f_r', 'Rod'), S.top).sub(on(L.rig.p('strut_f_r', 'Rod'), S.low)).normalize(), k = on(L.rig.p('knuckle_fr'), S.top).sub(on(L.rig.p('knuckle_fr'), S.low)).normalize(); if (u.angleTo(k) > .004) bad.push(`strut bent at ${z}`); }
      s = go('steering_rack', 'Steering');
      for (const a of [-540, -200, 300, 540]) { L.set('a', a); L.run(.05); for (const y of [1, -1]) { const t = mir(J.rack.tie, y), q = y > 0 ? 'r' : 'l'; gap(`tie rod ${q} at ${a}`, on(L.rig.p('tie_rod_' + q), t), on(L.rig.p('knuckle_f' + q), t), 1); } }
      s = go('wiper_motor', 'Windshield wipers'); const W = J.wiper;
      for (const th of [.5, 1.7, 3.1, 4.4, 5.9]) { s.th = th; L.pose(0); const m = n => L.rig.p('wiper_motor', n), q = (n, k) => L.rig.p('wiper_motor', n, k); gap(`wiper crank at ${th}`, on(m('Crank'), W.jc), on(m('Drive rod'), W.jc), .3); gap(`wiper lever at ${th}`, on(q('Levers', 1), W.jb), on(m('Drive rod'), W.jb), 1); gap(`long rod at ${th}`, on(q('Levers', 0), W.ja), on(m('Long rod'), W.ja), 1); }
      s = go('jack', 'The jack'); for (const v of [0, .4, 1]) { L.set('v', v); L.run(.05); const [mx, my] = J.jack.mid, [a, b] = J.jack.links[3].map(p => [p[0], my, p[1]]); gap(`jack screw at ${v}`, on(L.rig.p('jack', 'Screw'), [b[0], my, J.jack.mid[2]]), on(L.rig.p('jack', 'Side pins', 0), [b[0], my, J.jack.mid[2]]), .2); gap(`jack arm at ${v}`, on(L.rig.p('jack', 'Upper arms', 1), b), on(L.rig.p('jack', 'Side pins', 0), b), .3); gap(`jack head at ${v}`, on(L.rig.p('jack', 'Upper arms', 1), a), on(L.rig.p('jack', 'Head'), a), .3); }
      s = go('trans_case', 'Automatic gearbox'); const w = L.work, g = x => (s.g = x, w.speeds(s)), out = x => 1 / g(x).ringO;
      const r = [1, 2, 3, 4, 'R'].map(out); [2.810, 1.549, 1, .735, -2.296].forEach((x, i) => { if (Math.abs(r[i] / x - 1) > .012) bad.push(`gear ${i + 1} is ${r[i].toFixed(3)}, not ${x}`); });
      return bad;
    });
    ok(!len.length, 'balls stay in their sockets, rods keep their length, and the gears give the known ratios', len.slice(0, 8).join(' | '));
    // On the van: all parts, in and out
    const fit = await p.evaluate(() => {
      const L = sienna.lab, bad = [];
      for (const [id, part] of sienna.van.parts) try {
        L.part = { id, tab: 'fit', name: '' }; L.enter(); L.begin(L.fit(id));
        const a = L.rig.p(id).o.matrix.elements.slice(12, 15); L.set('out', 1); L.run(.05); const b = L.rig.p(id).o.matrix.elements.slice(12, 15), d = Math.hypot(...a.map((x, k) => x - b[k]));
        if (!(d > .05 && d < 1.4)) bad.push(`${id} moves ${d.toFixed(2)} m`);
        if (L.s.bolts.length !== part.fx.length) bad.push(id + ' lost a fastener');
        if (!L.fitTab(part).length || /undefined|NaN/.test(L.work.tell(L.s))) bad.push(id + ' says nothing');
      } catch (e) { bad.push(`${id}: ${e.message}`); }
      L.close(true); return bad;
    });
    ok(!fit.length, 'every part can be taken off and put back on the bench', fit.slice(0, 8).join(' | '));
    // through the page itself: a slider, a switch, another part
    await p.evaluate(() => sienna.lab.build('thermostat', 'works')); await run(1);
    const T = await p.evaluate(() => { const L = sienna.lab; L.lookAt(null); return [L.work.name, L.s.look === null]; });
    await p.fill('#w-T', '60'); await run(.4); const cold = await p.evaluate(() => [document.querySelector('#worktell').textContent, sienna.lab.s.short.on, sienna.lab.s.hot.on]);
    await p.fill('#w-T', '95'); await run(.4); await p.waitForTimeout(300); await run(.3); const warm = await p.evaluate(() => [document.querySelector('#worktell').textContent, sienna.lab.s.short.on, sienna.lab.s.hot.on]);
    ok(T[0] === 'Cooling' && T[1] && /^Cold/.test(cold[0]) && cold[1] && !cold[2] && /^Warm/.test(warm[0]) && !warm[1] && warm[2], 'the thermostat opens the way to the radiator when it is warm', JSON.stringify([T, cold, warm]));
    // the words catch up with the picture even when things change quickly and then stand still
    await p.evaluate(() => sienna.lab.build('rotor_fr', 'works')); await p.fill('#w-p', '0.6'); await run(5); await p.waitForTimeout(300); await run(.3);
    const stop = await p.evaluate(() => [document.querySelector('#worktell').textContent, document.querySelector('#workmeters dd').textContent]);
    ok(/^Standing/.test(stop[0]) && stop[1] === '0 mph', 'braked to a stop, the words say so too', JSON.stringify(stop));
    // the drawing styles leave out what is only outlined, and the closer look you are at is the one marked
    const looks = await p.evaluate(async () => {
      const a = sienna, L = a.lab, out = [];
      await L.build('pads_fr', 'works'); out.push(document.querySelector('#looks [aria-pressed=true]')?.textContent);
      for (const s of ['cad', 'ink', 'blueprint', 'photo']) { a.look.style = s; L.dirty = 2; a.look.render(); out.push([...L.rig.parts.values()].every(r => r.meshes.every(m => m.visible))); }
      return out;
    });
    ok(looks[0] === 'Front brake' && looks.slice(1).every(Boolean), 'it opens close to the part, and every drawing style can show it', JSON.stringify(looks));
    await p.click('#tab-van'); await run(.3);
    ok(await p.evaluate(() => !sienna.lab.part && !sienna.lab.on && !sienna.lab.rig.root.visible), 'another tab closes the build');
    ok(!errs.length, 'no errors in the console', errs.join(' | '));
    await p.context().close();
  }

  if (!only || only === 'phone') {
    for (const [w, hh] of [[360, 740], [412, 915], [844, 390]]) {
      const { p, errs, run } = await open({ viewport: { width: w, height: hh }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${w}x${hh}: no sideways scroll`);
      const small = [];
      for (const t of ['van', 'wrench', 'engine', 'care', 'stories', 'look', 'parts']) {
        await p.tap('#tab-' + t); await run(.1);
        if (t === 'engine') { await p.waitForFunction(() => sienna.lab.state === 'ready', null, { timeout: 60000 }); await run(.1); }
        small.push(...await p.evaluate(t => [...document.querySelectorAll('button,input,select,textarea')].filter(e => e.offsetParent && e.id !== 'grip' && !e.closest('dialog')).map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.height < 43.5 || r.left < -1 || r.right > innerWidth + 1).map(([e, r]) => `${t}:${e.textContent || e.id}:${Math.round(r.height)}`), t));
      }
      ok(!small.length, `${w}x${hh}: buttons are big enough and on screen`, small.slice(0, 5).join());
      await p.tap('#mode [data-k=walk]'); await run(3);
      const s = await p.locator('#stick').boundingBox();
      ok(s && s.y + s.height <= hh, `${w}x${hh}: the walking stick is on screen`);
      const a = await p.evaluate(() => sienna.mover.pos.toArray());
      await p.evaluate(() => { const e = document.querySelector('#stick'), r = e.getBoundingClientRect(); e.setPointerCapture = () => {}; const f = (t, y) => e.dispatchEvent(new PointerEvent(t, { pointerId: 7, clientX: r.left + 56, clientY: r.top + y, bubbles: true, cancelable: true })); f('pointerdown', 56); f('pointermove', 96); });
      await run(1);
      const b = await p.evaluate(() => { sienna.mover.stick = { x: 0, y: 0 }; return sienna.mover.pos.toArray(); });
      ok(Math.hypot(a[0] - b[0], a[2] - b[2]) > .4, `${w}x${hh}: the stick walks`, `${a} ${b}`);
      ok(!errs.length, `${w}x${hh}: no errors in the console`, errs.join(' | '));
      await p.context().close();
    }
  }
  await browser.close();
  srv.close();
  console.log(`\n${n - bad} of ${n} passed`);
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error('ERROR', e.message); process.exit(1); });

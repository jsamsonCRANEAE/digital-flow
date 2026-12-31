import * as THREE from 'three';
import { B, Ba, fetchBytes, environment, parseModel, buildRoom, wear, quality, LIGHT } from './world.js';
import { Van } from './van.js';
import { Mover } from './move.js';
import { Look } from './look.js';
import { UI, $ } from './ui.js';
import { Shop } from './shop.js';
import { Trace } from './trace.js';
import { Lab } from './lab.js';
import { Factory } from './factory.js';
import { Care } from './care.js';
import { Fuses } from './fuses.js';
import { Plugs } from './plugs.js';
import { Live } from './live.js';
import { Film } from './film.js';
import { STORIES, VIEWS } from './stories.js';
import SIZES from './sizes.js';
import { real } from './real.js';

// What stays solid while the timing belt story runs, besides the engine itself
const BAY = new Set(['alternator', 'ac_compressor', 'ps_pump', 'belt_alt', 'belt_ps', 'starter', 'trans_case', 'battery', 'battery_tray', 'battery_support', 'battery_clamp', 'battery_cables', 'fuse_box', 'fuse_box_2', 'fuse_lid', 'fuse_lid_2', 'fuses', 'fuses_2', 'air_inlet', 'ac_receiver', 'cooler_lines', 'atf_tube', 'rear_washer_pump', 'airbox', 'intake_hose', 'breather_hose', 'resonator', 'radiator', 'radiator_mounts', 'radiator_cap', 'fan_shroud', 'fan_shroud_2', 'fan_l', 'fan_r', 'hose_upper', 'hose_lower', 'hose_clamps', 'mount_upper', 'mount_left', 'bell_cover', 'shaft_bracket', 'mount_front', 'mount_rear', 'mount_damper', 'water_pump', 'thermostat', 'water_outlet', 'ps_reservoir', 'overflow', 'washer', 'cruise_actuator', 'throttle_cables', 'throttle_hoses', 'heater_hoses', 'slim_hose', 'bypass_hose', 'inlet_housing', 'fuel_rail', 'injectors', 'exhaust_manifold_r', 'exhaust_manifold_f', 'af_sensors', 'knock_sensors', 'crank_sensor', 'cam_valves', 'coil_1', 'coil_2', 'coil_3', 'coil_4', 'coil_5', 'coil_6']);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const phone = matchMedia('(max-width:820px)');
const touch = matchMedia('(pointer:coarse)').matches;

async function boot() {
  quality.low = phone.matches || touch;
  const bar = $('#load .bar'), total = SIZES.reduce((a, s) => a + s[1], 0);
  const canvas = $('#view');
  canvas.classList.add('photo');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.CustomToneMapping;
  renderer.toneMappingExposure = 1;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const files = await fetchBytes(SIZES, n => {
    const p = Math.min(100, 100 * n / total);
    bar.firstElementChild.style.width = p + '%';
    bar.setAttribute('aria-valuenow', Math.round(p));
  });
  $('#loadmsg').textContent = 'Setting up the workshop';
  const [vanB, json, liftB, roomB, jpg, env, toolB, svc] = files;
  const [vanG, liftG, roomG, envT, toolG] = await Promise.all([parseModel(vanB), parseModel(liftB), parseModel(roomB), environment(renderer, env), parseModel(toolB)]);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(.02, .022, .025);
  scene.environment = envT;
  scene.environmentIntensity = 1;
  const room = await buildRoom(roomG, jpg);
  room.traverse(o => { o.userData.stage = true; });
  const van = new Van(vanG, liftG, JSON.parse(new TextDecoder().decode(json)));
  van.quick = calm;
  // soften reflections where the shop lights cannot reach
  for (const k of ['cloth', 'cloth_dark', 'cloth_light', 'carpet', 'trim_tan', 'trim_dark', 'dial', 'screen']) if (van.mats[k]) van.mats[k].envMapIntensity = .62;
  const sun = new THREE.DirectionalLight(0xfff6ea, 1.1);
  sun.position.copy(B(.4, -1.3, 7));
  sun.target.position.copy(B(1.4, 0, 0));
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, { left: -4.6, right: 4.6, top: 4.6, bottom: -4.6, near: .5, far: 9 });
  sun.shadow.mapSize.set(phone.matches ? 1024 : 2048, phone.matches ? 1024 : 2048);
  sun.shadow.radius = 5;
  sun.shadow.bias = -.0006;
  sun.shadow.normalBias = .012;
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 10.4), new THREE.ShadowMaterial({ opacity: .62 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.copy(B(1.4, 0, .003));
  floor.receiveShadow = true;
  floor.userData.stage = floor.userData.clear = true;
  scene.add(room, van.root, ...Object.values(van.lift), sun, sun.target, floor);

  const camera = new THREE.PerspectiveCamera(50, 1, .03, 60);
  // a work lamp comes on under the van and in the driver seat, where the ceiling lights do not reach
  const lamp = new THREE.PointLight(0xfff1dc, 0, 5, 1.6);
  camera.add(lamp);
  lamp.position.set(.25, -.2, 0);
  scene.add(camera);
  const mover = new Mover(camera, canvas, van);
  const LAMPS = [-2.4, .3, 3, 5.7].flatMap((x, i) => [-2.55, 0, 2.55].map(y => [x, y, 4.665, i % 3 ? 1 : LIGHT.dim / LIGHT.lamp]));      // place, and how bright against the brightest
  const WINDOWS = [...[-4.4, -1.6, 1.2, 4].map(x => [[x + .95, 5.15, 4], 1.9, 1.3, [0, -1, 0]]), ...[1.5, 2.1].map(z => [[-5.56, 0, z], 4.5, .52, [1, 0, 0]])];
  const slab = [];                                                 // the shop floor itself. It mirrors, so it must not be in its own mirror picture
  room.traverse(o => { if (o.isMesh && (o.material.name === 'g_floor' || o.material.name === 'g_line')) { o.receiveShadow = true; slab.push(o); } });
  const look = new Look(renderer, scene, camera, van, { lamps: LAMPS.map(Ba), power: LAMPS.map(l => l[3]), windows: WINDOWS.map(w => Ba(w[0])), floors: [...slab, floor] });
  look.stage = [room, floor];
  look.ao = look.shine = look.glow = !phone.matches && !touch;
  if (!quality.low) floor.material.opacity = .30;                  // the rest of the shadow is the soft one the floor works out by itself

  const app = { van, mover, look, room, floor, sun, renderer, scene, camera, story: null, step: 0, solo: null, wear: 0, paint: 0 };
  let dirty = 3, frames = 0, slow = 0, pr = Math.min(devicePixelRatio || 1, phone.matches ? 1.6 : 2);
  app.touch = () => { dirty = Math.max(dirty, 2); };
  const shop = app.shop = new Shop(app, toolG, JSON.parse(new TextDecoder().decode(svc)));
  scene.add(shop.group);
  look.stage.push(shop.group);
  app.care = new Care(app);
  app.fuses = new Fuses(app);
  app.plugs = new Plugs(app);
  app.live = new Live(app);
  const trace = app.trace = new Trace(app);
  app.stage = look.stage;
  const lab = app.lab = new Lab(app), factory = app.factory = new Factory(app);
  const film = app.film = new Film(app);
  app.lamp = lamp;
  Object.defineProperty(app, 'pr', { get: () => pr });
  app.lamps = LAMPS;
  app.windows = WINDOWS;
  Object.defineProperty(app, 'version', { get: () => `${van.rev} ${shop.rev} ${shop.on} ${app.wear} ${app.paint}` });

  app.resize = () => {
    if (film.on) return film.layout();
    const w = innerWidth, H = innerHeight;
    const css = getComputedStyle(document.documentElement);
    const sheet = phone.matches && H > 480 ? parseFloat(css.getPropertyValue('--sheet')) : 0;
    const side = sheet ? 0 : $('#panel').getBoundingClientRect().width + 14;
    app.free = { w: w - side, h: H - sheet * .92 };
    camera.aspect = w / H;
    const portrait = app.free.w / app.free.h < .9;
    camera.fov = portrait ? 62 : 50;
    camera.setViewOffset(w, H, side / 2, sheet * .46, w, H);
    camera.updateProjectionMatrix();
    look.resize(w, H, pr);
    lab.resize();
    factory.resize();
    app.touch();
  };

  // ---- moving the camera -----------------------------------------------------------------------------------------
  const inRoom = p => p.set(THREE.MathUtils.clamp(p.x, -5.2, 8), THREE.MathUtils.clamp(p.y, .14, 5), THREE.MathUtils.clamp(p.z, -4.75, 4.75));
  app.focus = (ids, { dir, fit = 1.4, min = 0 } = {}) => {
    const b = van.settledBox(ids), c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()).max(new THREE.Vector3(min, min, min));
    if (!dir && ids.length === 1 && van.now.explode < .02 && c.x > .35 && c.x < 1.05 && Math.abs(c.z) < .75 && c.y - van.target.lift > .45 && c.y - van.target.lift < 1.15) dir = shop.svc(ids[0])?.v;      // what sits in the dash is looked at from the seats, not through the windshield
    const d = dir ? B(...dir) : c.clone().sub(B(1.4, 0, .75 + van.target.lift)).setY(0).normalize().multiplyScalar(1).add(new THREE.Vector3(0, .42, 0));
    if (d.lengthSq() < .3) d.set(-.8, .5, .8);
    d.normalize();
    const side = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(side, d);
    const ext = v => Math.abs(v.x) * s.x + Math.abs(v.y) * s.y + Math.abs(v.z) * s.z;
    const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), f = app.free;
    const dist = Math.max(.34, fit * Math.max(ext(up) / (2 * t * f.h / innerHeight), ext(side) / (2 * t * f.w / innerHeight)) + ext(d) / 2);
    mover.go(inRoom(c.clone().addScaledVector(d, dist)), c, { orbit: true, still: calm });
    ui.sync();
  };
  app.goTo = k => {
    const v = VIEWS[k];
    if (app.story) app.stop(true);
    for (const [q, x] of Object.entries(v.set ?? {})) van.set(q, x);
    const back = v.orbit && phone.matches ? 1.35 : 1, to = B(...v.to), from = B(...v.from).sub(to).multiplyScalar(back).add(to);
    if (k === 'under' && van.now.lift < 1.6) {                         // wait for the hoist before stepping in
      mover.go(B(-1.9, 2.6, 1.62), B(.6, 0, 1.4), { orbit: false, still: calm });
      app.after = () => { if (van.now.lift > 1.6) { app.after = null; mover.go(from, to, { orbit: false, still: calm }); } };
    } else { app.after = null; mover.go(inRoom(from), to, { orbit: !!v.orbit, sit: v.sit ?? null, still: calm }); }
    if (phone.matches && ui.sheet !== 'min') ui.setSheet('min');
    ui.sync();
  };
  app.mode = m => { app.after = null; if (m === 'walk' && mover.mode === 'orbit') { const p = camera.position; mover.setMode('walk'); if (mover.blocked(p.x, p.z) || p.y > 2.4) app.goTo('front'); } else mover.setMode(m); ui.sync(); hint(); app.touch(); };

  // ---- opening, lifting, exploding ---------------------------------------------------------------------------------
  app.toggle = k => { van.set(k, van.target[k] > .5 ? 0 : 1); ui.sync(); };
  let waiting = null;
  app.slide = (k, v) => {
    if (k === 'lift' && v < van.target.lift && v < 1.6 && (mover.underVan() || waiting)) {
      if (!waiting) { ui.toast('Stepping out from under the van first.'); mover.stepOut(); }
      waiting = v;
      ui.sync();
      return;
    }
    if (k === 'explode' && v > 0 && van.target.explode === 0) {
      if (mover.mode === 'walk') mover.go(B(-5.15, -3.4, 2.5), B(1.2, 0, 1.95), { orbit: true, still: calm });
    }
    if (k === 'engine' && v > 0 && van.target.engine === 0 && van.target.explode < .1 && !van.xray) { van.xray = true; van.look(); app.focus(['block', 'plenum', 'oil_pan'], { dir: [-1, .75, .45], fit: 1.7 }); }
    van.set(k, v);
    ui.sync();
  };
  app.reset = () => {
    app.stop(true);
    if (!shop.task) shop.clear();
    shop.job = null;
    for (const k in van.target) van.set(k, 0);
    van.xray = false; app.solo = null; van.selected = null; van.stateOf = () => 'solid';
    van.look();
    app.goTo('overview');
    ui.draw();
  };

  // ---- parts -----------------------------------------------------------------------------------------------------
  app.select = (id, go) => {
    van.selected = id;
    if (ui.tab === 'wrench') {
      if (shop.task) return;
      shop.look();
      if (id && go) shop.goSee(id);
      ui.draw();
      $('#body').scrollTop = 0;
      return;
    }
    if (!id && app.solo) app.isolate(app.solo);
    van.look();
    if (id) {
      const p = van.get(id);
      const hidden = p.system !== 'Body' && p.system !== 'Glass & lights' && p.system !== 'Wheels' && van.target.explode < .3;
      if (go && hidden && !van.xray) { van.xray = true; van.look(); }
      if (go) app.focus([id], { fit: 2.2 });
      if (ui.tab !== 'parts') ui.open('parts'); else ui.draw();
      $('#body').scrollTop = 0;
    } else ui.draw();
  };
  app.isolate = id => {
    app.solo = app.solo === id ? null : id;
    van.stateOf = app.solo ? p => p.id === app.solo ? 'solid' : 'hidden' : () => 'solid';
    van.look();
    if (app.solo) app.focus([id], { fit: 1.5 });
    ui.draw();
  };
  const ray = new THREE.Raycaster();
  app.pick = (x, y) => {
    ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), camera);
    if (shop.on && ui.tab === 'wrench' && !app.story) {
      const was = van.selected, id = shop.task ? null : shop.pick(x, y, ray);
      if (id && van.get(id) && id !== was) app.select(id);
      return id;
    }
    const hit = ray.intersectObjects(van.meshes.filter(m => { const p = van.get(m.userData.id); return p.group.visible && p.state !== 'ghost'; }), false)[0];
    if (!hit) return null;
    const id = hit.object.userData.id, p = van.get(id), door = p.hinge && { hood: 'hood', hatch: 'hatch', door_l: 'doors', door_r: 'doors', slide_l: 'slides', slide_r: 'slides' }[p.hinge];
    if (door && van.now.explode < .02 && !app.story && !van.truth && !app.solo && (van.selected === null) && mover.mode === 'walk') { app.toggle(door); return id; }
    if (app.story) { ui.toast(p.name); return id; }
    const slot = app.fuses.near(hit.point, id);                                             // a tap on one fuse means that fuse, not the whole row
    if (slot && ui.tab === 'care' && app.fuses.at) { app.fuses.open(slot.open); return id; }
    app.select(id);
    return id;
  };
  let press = null;
  canvas.addEventListener('pointerdown', e => { press = [e.clientX, e.clientY, performance.now()]; canvas.focus({ preventScroll: true }); if (ui.hintShown) ui.hintDrag = true; });
  canvas.addEventListener('pointerup', e => { if (press && Math.hypot(e.clientX - press[0], e.clientY - press[1]) < 6 && performance.now() - press[2] < 500) (factory.on ? factory : lab.on ? lab : app).pick(e.clientX, e.clientY); press = null; });

  // ---- stories ---------------------------------------------------------------------------------------------------
  app.start = id => {
    app.story = STORIES.find(s => s.id === id);
    app.solo = null; van.selected = null; app.after = null;
    app.keep = { xray: van.xray };
    if (shop.task) shop.stop();
    van.offTo = 0;
    van.xray = false;
    if (mover.underVan()) mover.stepOut();
    app.goStep(0);
  };
  app.goStep = n => {
    const S = app.story, s = S.steps[n];
    app.step = n;
    const set = { hood: 0, hatch: 0, doors: 0, slides: 0, lift: 0, explode: 0, engine: 0, ...S.base, ...s.set };
    for (const [k, v] of Object.entries(set)) van.set(k, v);
    // replay every step up to this one, so Back works as well as Next
    const out = {};
    for (const q of S.steps.slice(0, n + 1)) {
      Object.assign(out, q.jobs);
      for (const id of q.back === 'all' ? Object.keys(out) : q.back ?? []) delete out[id];
    }
    van.clearJobs();
    for (const [id, to] of Object.entries(out)) van.job(id, to, true);
    van.running = !!s.run && !calm;
    const hot = new Set(s.hot), show = new Set(s.show), rest = s.rest ?? S.rest;
    const outline = p => p.system === 'Body' || p.system === 'Glass & lights' || p.system === 'Wheels';
    van.stateOf = p => hot.has(p.id) ? 'hot' : show.has(p.id) || rest === 'solid' ? 'solid'
      : rest === 'engine' ? (p.system === 'Engine' ? 'solid' : outline(p) ? 'ghost' : 'hidden')
      : rest === 'bay' ? (out[p.id] && !s.jobs?.[p.id] ? 'hidden' : p.system === 'Engine' || BAY.has(p.id) || /^(tire|wheel|cap|lugs)_fr$/.test(p.id) || out[p.id] ? 'solid' : outline(p) || /_fr$|^(strut|spring|knuckle)_f_r$/.test(p.id) ? 'ghost' : 'hidden')
      : outline(p) ? 'ghost' : 'hidden';
    van.look();
    app.focus([...new Set([...s.view.ids, ...Object.keys(s.jobs ?? {})])], s.view);
    if (ui.tab !== 'stories') ui.open('stories'); else ui.draw();
    $('#body').scrollTop = 0;
    $('#steptitle')?.focus({ preventScroll: true });
    hint();
  };
  app.stop = quiet => {
    if (!app.story) return;
    app.story = null;
    van.offTo = 1;
    van.clearJobs();
    van.running = false;
    van.theta = 0;
    van.xray = false;
    van.stateOf = () => 'solid';
    for (const k in van.target) van.set(k, 0);
    shop.look();
    ui.draw();
    if (!quiet) app.goTo('overview');
  };
  app.style = k => { look.style = k; canvas.classList.toggle('photo', k === 'photo'); document.body.classList.toggle('ink', k === 'ink' || k === 'cad'); app.touch(); ui.draw(); };
  app.setWear = v => { app.wear = v; wear.value = v; app.touch(); };

  // ---- hint and joystick --------------------------------------------------------------------------------------------
  const stick = $('#stick'), hintE = $('#hint');
  let hinted = false;
  function hint() {
    const walk = mover.mode === 'walk';
    stick.hidden = !(walk && touch);
    hintE.classList.toggle('st', walk && touch);
    if (hinted || app.story) { hintE.hidden = true; return; }
    hintE.textContent = walk ? (touch ? 'Drag to look. Use the stick to walk. Tap the hood, a door or the hatch to open it.' : 'Drag to look and use W A S D to walk. Click the hood, a door or the hatch to open it.') : (touch ? 'Drag to turn, pinch to zoom. Tap a part to see what it does.' : 'Drag to turn, scroll to zoom. Click a part to see what it does.');
    hintE.hidden = false;
  }
  const endHint = () => { hinted = true; setTimeout(() => { hintE.hidden = true; }, 2500); };
  let sid = null;
  const move = e => {
    if (e.pointerId !== sid) return;
    const r = stick.getBoundingClientRect(), x = (e.clientX - r.left - 56) / 42, y = (e.clientY - r.top - 56) / 42, n = Math.max(1, Math.hypot(x, y));
    mover.stick = { x: x / n, y: y / n };
    stick.firstElementChild.style.transform = `translate(${x / n * 32}px,${y / n * 32}px)`;
    e.preventDefault();
  };
  stick.addEventListener('pointerdown', e => { sid = e.pointerId; stick.setPointerCapture(sid); move(e); if (!hinted) endHint(); });
  stick.addEventListener('pointermove', move);
  for (const t of ['pointerup', 'pointercancel']) stick.addEventListener(t, e => { if (e.pointerId === sid) { sid = null; mover.stick = { x: 0, y: 0 }; stick.firstElementChild.style.transform = ''; } });
  addEventListener('keydown', e => { if (factory.on || film.on) return; if (!hinted && /Key[WASD]/.test(e.code)) endHint(); if (lab.on) { if (e.key === 'Escape' && !$('#cinema').open) lab.up(); return; } if (e.key === 'Escape' && !$('#cinema').open) { if (van.selected) app.select(null); } if (e.code === 'KeyE' && shop.on && ui.tab === 'wrench' && van.selected && !/INPUT|SELECT/.test(e.target.tagName)) shop.doOne(van.selected); });

  mover.onMode = () => { ui?.sync(); hint(); };
  let ui = null;
  ui = app.ui = new UI(app);
  app.resize();
  addEventListener('resize', () => { ui.setSheet(ui.sheet); app.resize(); });
  fetch('assets/specs.json').then(r => r.ok ? r.json() : null).then(s => { ui.specs = s; if (ui.tab === 'parts') ui.draw(); }).catch(() => {});
  fetch('clips/clips.json').then(r => r.ok ? r.json() : []).then(c => { ui.clips = c; if (ui.tab === 'stories') ui.draw(); }).catch(() => {});
  shop.look();
  {
    const v = VIEWS.overview, to = B(...v.to), k = phone.matches ? 1.35 : 1;
    mover.setMode('orbit', true);
    mover.place(inRoom(B(...v.from).sub(to).multiplyScalar(k).add(to)), to);
  }
  hint();
  ui.sync();

  let last = performance.now();
  app.frame = now => {
    const dt = Math.max(0, Math.min(.05, (now - last) / 1000));
    last = now;
    if (film.on) { film.frame(now); return; }
    if (factory.on) { factory.frame(dt); return; }
    if (lab.on) { lab.frame(dt); return; }
    if (app.live.step(dt)) dirty = Math.max(dirty, 2);
    const work = shop.step(dt), a = van.step(dt), b = mover.step(dt);
    if (work || a || b) shop.place();
    if (app.after) app.after();
    if (waiting !== null && !mover.fly && !mover.underVan()) { van.set('lift', waiting); waiting = null; ui.sync(); }
    if (a || work) { renderer.shadowMap.needsUpdate = true; real.uLift.value = van.now.lift; sun.shadow.radius = 5 + 2 * van.now.lift; }
    const p = camera.position, overBay = van.now.hood > .5 && van.now.explode < .1 && p.x < .6 && p.x > -2.4 && Math.abs(p.z) < 1.3 && p.y < 2.6 + van.now.lift;
    const glow = mover.underVan() ? 2.6 : mover.sit ? .5 : overBay ? .9 : 0;
    if (Math.abs(glow - lamp.intensity) > .01) { lamp.intensity += (glow - lamp.intensity) * Math.min(1, dt * 5); dirty = Math.max(dirty, 2); }
    if (a || b || work || van.running) dirty = Math.max(dirty, 2);
    if (trace.on) { if (trace.frame(dirty > 0 || !!mover.fly, dt)) return; }
    if (!dirty) return;
    dirty--;
    look.render();
    app.calls = renderer.info.render.calls;
    frames++;
    // drop resolution if the device cannot keep up
    if (a || b) { slow = slow * .92 + dt * .08; if (frames > 50 && slow > .042 && pr > .8) { if (look.shine) { look.shine = false; if (ui.tab === 'look') ui.draw(); } else if (look.ao && pr <= 1.2) { look.ao = false; if (ui.tab === 'look') ui.draw(); } else { pr = Math.max(.8, pr * .8); app.resize(); } frames = 0; slow = 0; } }
  };
  renderer.setAnimationLoop(app.frame);
  $('#load').classList.add('done');
  setTimeout(() => $('#load').remove(), 500);
  window.sienna = app;

  // if the published page updates while it is open, keep the open tab, the chosen part and half-typed sizes
  const SIZE = ['m-l', 'm-w', 'm-h'], hot = window.claude?.hot;
  hot?.snapshot?.(() => ({ tab: ui.tab, part: van.selected, size: SIZE.map(i => document.getElementById(i)?.value ?? '') }));
  const back = d => {
    if (d?.part && van.get(d.part)) app.select(d.part); else if (d?.tab) ui.open(d.tab);
    SIZE.forEach((i, n) => { const e = document.getElementById(i); if (e && d?.size?.[n]) e.value = d.size[n]; });
  };
  if (hot?.ready) hot.ready(back); else back(hot?.data);
}

boot().catch(e => {
  console.error(e);
  const gl = /WebGL|context/i.test(e.message);
  $('#loadmsg').textContent = gl ? 'This page needs 3D graphics, and this browser has them turned off. Try another browser or device.' : `The van did not load (${e.message}). Check your connection and reload the page.`;
});

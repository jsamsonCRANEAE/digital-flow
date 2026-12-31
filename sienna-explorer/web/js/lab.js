// The engine bench: every piece of the engine on its own, in a photo studio. Pick an assembly, step it apart or together, or turn one piece in your hand.
// Everything is drawn about 1.2 units across whatever its real size, so shadows, reflections and ray tracing work the same for a valve keeper as for the block.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { fetchBytes, parseModel, addPlace } from './world.js';
import { h, $, backTo } from './ui.js';
import { Rig } from './rig.js';
import { builder } from './build.js';

const V3 = THREE.Vector3, M4 = THREE.Matrix4, Q = THREE.Quaternion;
const R0 = .62, ONE = new V3(1, 1, 1), NONE = new M4().makeScale(0, 0, 0), UP = new V3(0, 1, 0);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = t => t * t * (3 - 2 * t);
const vec = (a, i = 0) => new V3(a[i], a[i + 2], -a[i + 1]);                                                   // engine axes (z up) to three.js (y up)
const pose = a => new M4().compose(vec(a), new Q(a[3], a[5], -a[4], a[6]).normalize(), ONE);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const cite = s => String(s ?? '').replace(/\bRM(\d+E),? (?:page )?(\d+-\d+)/g, 'Toyota manual RM$1, page $2');
const ftlb = n => n < 14 ? `${Math.round(n * 8.851)} in·lbf` : `${Math.round(n * .7376)} ft·lbf`;

// What bare metal mirrors on the bench: a gray room with a row of long soft lights overhead, one on each side and a dim one behind the camera
function studio(renderer) {
  const s = new THREE.Scene(), box = new THREE.BoxGeometry(), put = (v, x, y, z, w, h, d) => {
    const m = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: new THREE.Color(v, v, v * 1.02), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.scale.set(w, h, d); s.add(m);
  };
  put(.30, 0, 0, 0, 20, 12, 20);
  put(.16, 0, -5.9, 0, 19, .1, 19);
  for (const [x, v] of [[-4.6, 7], [-1.2, 9], [2.2, 8], [5.4, 5]]) put(v, x, 5.7, 0, 1.5, .1, 7);                       // strips with dark between them, so that polished metal shows clear bands instead of one white patch
  put(3.2, -9.7, 1.5, 2, .1, 6, 5);
  put(2.0, 9.7, 1, -3, .1, 7, 3);
  put(1.6, 2, 1.5, 9.7, 5, 5, .1);
  put(1.3, -3, 2, -9.7, 7, 3, .1);
  const g = new THREE.PMREMGenerator(renderer), t = g.fromScene(s, .035).texture;
  g.dispose(); s.traverse(o => o.material?.dispose()); box.dispose();
  return t;
}

export class Lab {
  constructor(app) {
    Object.assign(this, { app, on: false, state: 'off', got: 0, T: 0, goal: 0, back: false, playing: false, rev: 0, k: 1, c: new V3(), drop: .6, spin: false, view: { kind: 'engine' }, dirty: 2, q: '', films: {}, asm: new Map(), piece: new Map(), order: [], part: null, vals: {}, hands: false });
    this.camera = new THREE.PerspectiveCamera(32, 1, .01, 60);
    const lab = this;
    this.face = {                                               // what the ray tracer and the drawing styles need to know, in the shape they know it from the van
      renderer: app.renderer, camera: this.camera, shop: { held: null }, look: app.look, van: { get: id => lab.piece.get(id), selected: null, lift: {} },
      get ui() { return app.ui; }, get free() { return app.free; }, get version() { return `lab ${lab.rev} ${app.wear}`; }, get unit() { return lab.k; }, touch: () => { lab.dirty = 2; },
      studio: [                                                 // soft lights: color, power, width, height, place. Bare metal is mostly a picture of these
        [[1, .985, .95], 10, 2.4, 1.6, [-1.0, 3.2, 1.2]],       // over the top
        [[1, .98, .94], 6, .8, 2.6, [-3.3, 1.5, .2]],           // tall strip on the left
        [[.95, .97, 1], 4.5, 1.5, 2.0, [-.2, 1.5, 3.6]],        // beside the camera
        [[.93, .96, 1], 7, .7, 2.6, [3.0, 1.4, .8]],            // tall strip on the right
        [[1, .97, .92], 8, 2.0, .5, [.6, 2.3, -3.0]]            // edge light from behind
      ]
    };
  }

  // ---- loading ---------------------------------------------------------------------------------------------------
  async load() {
    if (this.state !== 'off') return;
    this.state = 'load';
    try {
      const [, [model]] = await Promise.all([this.info(), fetchBytes([['lab_model.json', 0]], n => { this.got = n; const e = $('#labgot'); if (e) e.textContent = `${(n / 1e6).toFixed(1)} MB so far`; })]);
      this.dress(await parseModel(model), [...this.piece.values()].filter(p => !p.a.van), 'far');
      this.wear();
      this.state = 'ready';
    } catch (e) { console.error(e); this.state = 'off'; this.failed = e.message; }
    if (this.app.ui.tab === 'engine') { this.enter(); this.show(this.view); this.camera.position.copy(this.home()); }
  }
  // What the bench knows of the engine's pieces, without their shapes. A van part made of such pieces needs no more
  info() { return this.known ??= fetchBytes([['lab.json', 0]], () => {}).then(([b]) => { this.stage(); this.fill(JSON.parse(new TextDecoder().decode(b))); }).catch(e => { this.known = null; throw e; }); }

  // The studio itself: backdrop, light, camera
  stage() {
    if (this.scene) return;
    const { app } = this, scene = this.scene = this.face.scene = new THREE.Scene();
    scene.background = new THREE.Color(.16, .165, .17);
    scene.environment = studio(app.renderer);
    this.root = new THREE.Group();
    this.root.matrixAutoUpdate = false;
    // seamless backdrop: flat floor that curves up into a wall
    const pts = [[0, 0], [2.4, 0]];
    for (let a = 1; a <= 14; a++) pts.push([2.4 + 2.6 * Math.sin(a / 14 * Math.PI / 2), 2.6 * (1 - Math.cos(a / 14 * Math.PI / 2))]);
    pts.push([5, 7]);
    const cove = this.cove = new THREE.Mesh(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), 72), new THREE.MeshStandardMaterial({ name: 'cove', color: new THREE.Color(.155, .16, .165), roughness: .96, metalness: 0, side: THREE.BackSide, envMap: scene.environment, envMapIntensity: .42 }));
    // A pool of light in the middle that falls off to the edges, as on a photographer's table. A trace of grain keeps the fall-off free of rings
    cove.material.onBeforeCompile = s => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPool;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPool=(modelMatrix*vec4(position,1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPool;').replace('#include <tonemapping_fragment>', `float pr=length(vPool.xz*vec2(.92,1.)),pool=exp(-pr*pr*.30);
gl_FragColor.rgb*=mix(vec3(.20,.225,.25),vec3(1.34,1.32,1.28),pool);
gl_FragColor.rgb*=1.+.030*(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5);
#include <tonemapping_fragment>`);
    };
    cove.receiveShadow = true;
    cove.userData.stage = true;
    const sun = this.sun = new THREE.DirectionalLight(0xfff6ea, 1.5);
    sun.position.set(-1.5, 3.4, 1.7);
    sun.castShadow = true;
    Object.assign(sun.shadow.camera, { left: -1.5, right: 1.5, top: 1.5, bottom: -1.5, near: .5, far: 8 });
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.radius = 6;
    sun.shadow.bias = -.0004;
    sun.shadow.normalBias = .006;
    scene.add(this.root, cove, sun, sun.target);
    this.ghost = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: { c: { value: new THREE.Color(.62, .80, .94) } },
      vertexShader: 'varying vec3 n,v;void main(){mat4 m=modelViewMatrix;\n#ifdef USE_INSTANCING\nm=m*instanceMatrix;\n#endif\nvec4 p=m*vec4(position,1.);n=mat3(m)*normal;v=-p.xyz;gl_Position=projectionMatrix*p;}',
      fragmentShader: 'varying vec3 n,v;uniform vec3 c;void main(){float f=1.-abs(dot(normalize(n),normalize(v)));gl_FragColor=vec4(c,.05+.50*pow(f,2.6));\n#include <colorspace_fragment>\n}'
    });
    this.shell = new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 });
    this.rig = new Rig(this);
    this.orbit = new OrbitControls(this.camera, app.renderer.domElement);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: .1, minDistance: .10, maxDistance: 6.5, enabled: false, zoomSpeed: .9, autoRotateSpeed: 1.6, enablePan: true });
    this.resize();
    this.camera.position.copy(this.home());
  }
  fill(data) {
    for (const a of data.asm) this.asm.set(a.id, { ...a, places: a.places.map(pose), lean: a.lean?.map(pose), pieces: [], when: new Map() });
    this.order = data.order.filter(id => this.asm.has(id));
    for (const d of data.pieces) {
      const a = this.asm.get(d.asm);
      const p = { ...d, id: d.id, at: d.at.map(pose), out: d.at.map((_, i) => vec(d.out, i * 3)), via: (d.via ?? []).map(v => d.at.map((_, i) => vec(v, i * 3))), a, meshes: [], state: 'solid', asmId: d.asm };
      p.tone = (1 + this.piece.size % 300) / 640;
      this.piece.set(d.id, p);
      a.pieces.push(p);
    }
    this.engine = data.asm.map(a => this.asm.get(a.id));
    for (const a of this.engine) this.plan(a);
    this.total = this.engine.reduce((n, a) => n + a.count, 0);
  }
  // When every copy of every piece leaves
  plan(a) {
    a.steps.forEach((s, i) => {
      const all = s.p.flatMap(([id, n]) => (n ?? this.piece.get(id).at.map((_, j) => j)).map(j => [id, j]));
      all.forEach(([id, j], k) => a.when.set(id + '|' + j, [i, s.apart ? k : 0, s.apart ? all.length : 1]));
      s.time = s.apart ? Math.min(3.4, 1 + .22 * all.length) : 1.25;
      s.count = all.length;
    });
    a.count = a.pieces.reduce((n, p) => n + p.at.length, 0) * a.places.length;
  }

  // Give pieces their shape: one instanced mesh per piece and material, with a slot for every copy in every place.
  // 'far' is the coarse shape for the whole engine, and only of pieces that show from outside; 'near' is the full one, loaded with its assembly.
  dress(gltf, pieces, set) {
    const { app } = this, nodes = new Map(), geos = new Map();
    gltf.scene.updateMatrixWorld(true);
    pieces = [...pieces];
    const known = new Set(pieces.map(p => p.mesh ?? p.id));
    gltf.scene.traverse(o => { if (known.has(o.name) && !nodes.has(o.name)) nodes.set(o.name, o); });
    for (const p of pieces) {
      const src = p.mesh ?? p.id;
      if (!geos.has(src)) {
        const list = [];
        nodes.get(src)?.traverse(m => { if (m.isMesh) list.push({ g: m.geometry, rel: m.matrixWorld.clone(), mat: m.material.name }); });
        // grain is painted by place. Small pieces are looked at from closer, so theirs is finer, measured from the middle of the piece
        const lo = new V3(...p.box), hi = new V3(...p.box.slice(3)), fine = clamp(.22 / lo.distanceTo(hi), 1, 14), mid = lo.add(hi).multiplyScalar(.5), P = p.at[0], at = vec(mid.toArray()).applyMatrix4(P);
        const near = new M4().makeTranslation(at.x, at.y, at.z).scale(new V3(fine, fine, fine)).multiply(new M4().makeTranslation(-at.x, -at.y, -at.z)).multiply(P);
        for (const e of list) addPlace(new THREE.Mesh(e.g), near.clone().multiply(e.rel));
        geos.set(src, list);
      }
      p[set] = geos.get(src).map(({ g, rel, mat }) => {
        const base = app.van.mats[mat], q = new THREE.InstancedMesh(g, base, p.at.length * p.a.places.length);
        q.userData = { id: p.id, base, rel, tint: mat };
        q.frustumCulled = q.visible = false;
        q.receiveShadow = !(base.transparent && base.opacity < .6);
        q.onBeforeRender = (r, s, c, _, m) => { if (m === app.look.idMat) { m.uniforms.id.value = p.tone; m.uniformsNeedUpdate = true; } };
        this.root.add(q);
        return q;
      });
    }
  }
  // The full shapes of one assembly. Until they are here its outside is shown in the coarse shapes
  detail(id) {
    const a = this.asm.get(id);
    return a.near ??= (async () => {
      try {
        const [m] = await fetchBytes([[`lab_${id}.json`]], () => {});
        this.dress(await parseModel(m), a.pieces, 'near');
        a.full = true;
        if (this.view.asm === id) { this.wear(); this.settle(); this.dirty = 3; this.app.renderer.shadowMap.needsUpdate = true; this.app.ui.draw(); }
      } catch (e) { console.warn(e); a.near = null; a.missed = true; if (this.view.asm === id) this.app.ui.draw(); }
    })();
  }

  // ---- entering and leaving ----------------------------------------------------------------------------------------
  enter() {
    if (this.on) return;
    if (!this.part && this.state !== 'ready') { if (this.state === 'off') this.load(); return; }
    const { app } = this;
    this.on = true;
    app.mover.off = true;
    app.mover.orbit.enabled = false;
    this.orbit.enabled = true;
    app.look.aim({ scene: this.scene, camera: this.camera, van: this.face.van, stage: [this.cove] });
    this.swap(this.face);
    document.body.classList.add('lab');
    this.resize();
    this.dirty = 3;
  }
  leave() {
    if (!this.on) return;
    const { app } = this;
    this.on = this.playing = false;
    app.mover.off = false;
    app.mover.orbit.enabled = app.mover.mode === 'orbit';
    this.orbit.enabled = false;
    app.look.aim({ scene: app.scene, camera: app.camera, van: app.van, stage: app.stage });
    this.swap(app);
    document.body.classList.remove('lab', 'moving');
    app.renderer.shadowMap.needsUpdate = true;
    app.touch();
  }
  swap(face) { const t = this.app.trace; t.app = face; t.stamp = -1; t.still = 0; t.samples = 0; if (t.on && t.pt) t.state = 'wait'; }

  resize() {
    const { free } = this.app, w = innerWidth, H = innerHeight, c = this.camera;
    if (!free) return;
    c.aspect = w / H;
    c.fov = free.w / free.h < .9 ? 44 : 32;
    c.setViewOffset(w, H, (w - free.w) / 2, (H - free.h) / 2, w, H);
    c.updateProjectionMatrix();
    this.dirty = 2;
  }
  home(dir = new V3(-.78, .46, .74)) {
    const { free } = this.app, t = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)), f = Math.min(free.h, free.w) / innerHeight;
    return dir.clone().normalize().multiplyScalar(R0 / Math.sin(Math.atan(t * f)) * 1.02);
  }

  // ---- what is on show -----------------------------------------------------------------------------------------------
  // engine: the whole thing, assembly by assembly.  asm: one assembly.  piece: one piece, alone or in place
  show(view, { T = 0, keep = false } = {}) {
    const same = view.kind === this.view.kind && view.asm === this.view.asm;
    this.view = view;
    document.body.classList.toggle('moving', view.kind === 'work');
    if (view.kind === 'work' && this.app.trace.on) this.app.ui.rays(false);
    if (!keep) { this.T = this.goal = T; this.playing = false; }
    this.wear();
    if (view.kind !== 'work') this.quiet();
    if (view.asm && !this.asm.get(view.asm).full && !this.asm.get(view.asm).van) this.detail(view.asm);
    this.face.van.selected = null;
    this.app.renderer.info.render.frame++;                      // else three.js thinks pieces that just stopped casting a shadow were already sent to the graphics card, and draws them once in their old place
    this.frameUp(false);
    if (!same || view.dir || view.kind === 'piece') this.fly = { a: this.camera.position.clone(), t0: this.orbit.target.clone(), b: this.home(view.dir && new V3(view.dir[0], view.dir[2], -view.dir[1])), t: calm ? 1 : 0 };
    this.app.ui.draw();
    $('#body').scrollTop = 0;
  }
  // Every piece that is on show in the shape and material this view needs, all others hidden
  wear() {
    const { view } = this;
    for (const p of this.piece.values()) {
      const s = p.state = view.kind === 'engine' ? (p.a.van ? 'hidden' : 'solid') : view.kind === 'work' ? 'hidden' : view.kind === 'asm' ? (p.asmId === view.asm ? 'solid' : 'hidden') : p.id === view.piece ? 'solid' : view.place && p.asmId === view.asm ? 'ghost' : 'hidden';
      const on = (view.kind !== 'engine' && p.near || p.far) ?? [];
      if (on !== p.meshes) for (const m of p.meshes) m.visible = false;
      p.meshes = on;
      for (const m of on) { m.visible = s !== 'hidden'; m.material = s === 'ghost' ? this.ghost : this.lit?.has(p.id) ? this.app.van.hotMat(m.userData.base, true) : m.userData.base; m.castShadow = s === 'solid' && !(m.userData.base.transparent && m.userData.base.opacity < .6); m.userData.clear = s === 'ghost'; }
    }
  }
  steps() { return this.view.kind === 'engine' ? this.order.map(id => { const a = this.asm.get(id); return { ...a.off, asm: id, time: 1.1, count: a.count }; }) : this.view.kind === 'asm' ? this.asm.get(this.view.asm).steps : []; }

  // How far along its way a copy is when the clock stands at T
  along(w, T) {
    if (!w) return 0;
    const [i, k, m] = w, t = clamp(T - i);
    if (m < 2) return t;
    const span = Math.max(.24, 1 / (1 + (m - 1) * .5));
    return clamp((t - k / (m - 1) * (1 - span)) / span);
  }

  // Where copy j of a piece sits, t of the way out
  moved(p, j, t, to) {
    to.copy(p.at[j]);
    if (t <= 0) return to;
    const e = to.elements, z = new V3(e[4], e[5], e[6]), d = new V3(), end = p.out[j];
    let t2 = ease(t), from = new V3();
    if (p.th) {                                                 // back the thread out first, then carry it away
      const [, pitch, L] = p.th, A = .5, u = Math.min(1, t / A), turn = Math.min(L / pitch, 9);
      from = z.clone().multiplyScalar(L);
      const s = u * u * (1.5 - .5 * u);
      to.multiply(new M4().makeRotationY(s * turn * 2 * Math.PI));
      if (t < A) return to.setPosition(d.set(e[12], e[13], e[14]).addScaledVector(z, L * s));
      t2 = 1 - (1 - (t - A) / (1 - A)) ** 2.2;
    }
    const way = [from, ...p.via.map(v => v[j]), end], n = way.length - 1, len = way.slice(1).map((q, i) => q.distanceTo(way[i]) + 1e-9), sum = len.reduce((a, b) => a + b, 0);
    let s = t2 * sum, i = 0;
    while (i < n - 1 && s > len[i]) s -= len[i++];
    d.copy(way[i]).lerp(way[i + 1], clamp(s / len[i]));
    return to.setPosition(d.x + p.at[j].elements[12], d.y + p.at[j].elements[13], d.z + p.at[j].elements[14]);
  }

  // Call f(matrix, copy slot) for every copy that shows
  each(p, T, f) {
    const v = this.view, a = p.a, n = p.at.length, m = new M4(), s = new M4();
    if (v.kind === 'piece') {
      for (let j = 0; j < n; j++) f(p.state === 'solid' && j > 0 && !v.place ? null : this.moved(p, j, 0, m), j);
      for (let j = n; j < n * a.places.length; j++) f(null, j);
      return;
    }
    if (v.kind === 'asm') {
      for (let j = 0; j < n; j++) f(this.moved(p, j, this.along(a.when.get(p.id + '|' + j), T), m), j);
      for (let j = n; j < n * a.places.length; j++) f(null, j);
      return;
    }
    if (p.waits && T < this.order.indexOf(p.waits) + .9) { for (let j = 0; j < n * a.places.length; j++) f(null, j); return; }   // a workshop part that goes on once the other is off
    const i = this.order.indexOf(a.id), t = i < 0 ? 0 : ease(clamp(T - i));
    a.places.forEach((pl, q) => {
      const d = a.off ? vec(a.off.out).applyMatrix4(new M4().extractRotation(pl)).multiplyScalar(t) : new V3();
      s.makeTranslation(d.x, d.y, d.z).multiply(pl);
      for (let j = 0; j < n; j++) f(p.lean && a.lean ? m.multiplyMatrices(s, a.lean[q]).multiply(p.at[j]) : m.copy(p.at[j]).premultiply(s), q * n + j);
    });
  }

  layout() {
    const w = new M4();
    for (const p of this.piece.values()) {
      if (p.state === 'hidden') continue;
      this.each(p, this.T, (m, i) => { for (const q of p.meshes) q.setMatrixAt(i, m ? w.multiplyMatrices(m, q.userData.rel) : NONE); });
      for (const q of p.meshes) { q.instanceMatrix.needsUpdate = true; q.boundingSphere = q.boundingBox = null; }
    }
    this.rev++;
  }

  box(T = this.T, all) {
    if (this.view.kind === 'work') { const b = this.spot(this.s?.look) ?? this.rig.bounds(), k = this.s?.look ? 1 : this.work?.room; return k ? b.expandByVector(b.getSize(new V3()).multiplyScalar((k - 1) / 2)) : b; }
    const b = new THREE.Box3(), v = new V3();
    for (const p of this.piece.values()) if (p.state === 'solid' || (all && p.state === 'ghost')) this.each(p, T, m => {
      if (m) for (let i = 0; i < 8; i++) b.expandByPoint(v.set(p.box[i & 1 ? 3 : 0], p.box[i & 2 ? 5 : 2], -p.box[i & 4 ? 4 : 1]).applyMatrix4(m));
    });
    return b;
  }

  // Aim the studio at what is on show, at the size it will have once the current step is done
  frameUp(now) {
    const T = this.view.kind === 'piece' ? 0 : Math.max(this.T, this.goal), b = this.box(T, this.view.place);
    if (b.isEmpty()) return;
    const s = b.getSize(new V3()), k = R0 / (s.length() / 2);
    const c = b.getCenter(new V3()), ground = this.view.kind === 'work' ? this.work?.ground : undefined;      // a mechanism that hangs lower than its close-up says where its floor is
    this.want = { c, k, drop: ground === undefined ? s.y * k / 2 + .07 : (c.y - ground) * k };
    if (now || calm) { this.c.copy(this.want.c); this.k = k; this.drop = this.want.drop; }
    this.dirty = 2;
  }

  // ---- stepping -------------------------------------------------------------------------------------------------------
  go(T, play = false) { this.goal = clamp(T, 0, this.steps().length); this.playing = play; this.frameUp(false); this.app.ui.draw(); }
  next() { const t = this.goal; this.go(this.back ? Math.ceil(t) - 1 : Math.floor(t) + 1); }
  prev() { const t = this.goal; this.go(this.back ? Math.floor(t) + 1 : Math.ceil(t) - 1); }
  play() {
    if (this.playing) { this.playing = false; this.goal = this.T; this.app.ui.draw(); return; }
    const n = this.steps().length, end = this.back ? 0 : n;
    if (this.T === end) { this.T = this.back ? n : 0; this.layout(); }
    this.go(end, true);
  }

  frame(dt) {
    const { app } = this, n = this.steps();
    let moved = false;
    if (this.T !== this.goal) {
      const i = clamp(this.goal > this.T ? Math.floor(this.T) : Math.ceil(this.T) - 1, 0, n.length - 1), far = Math.abs(this.goal - this.T) > 1.01 && !this.playing;
      const v = dt / (n[i]?.time ?? 1) * (far ? 6 : 1);
      this.T = calm ? this.goal : this.goal > this.T ? Math.min(this.goal, this.T + v) : Math.max(this.goal, this.T - v);
      moved = true;
      if (this.playing || far) { const s = $('#labT'); if (s) { s.value = this.T; s.style.setProperty('--v', 100 * this.T / n.length + '%'); } }
      if (this.T === this.goal) { this.playing = false; this.frameUp(false); app.ui.draw(); } else if (this.playing && Math.floor(this.T) !== Math.floor(this.T - Math.sign(this.goal - this.T) * v)) this.said = -1;
      if (this.playing && this.stepNow() !== this.said) { this.said = this.stepNow(); this.card(); }
    }
    const w = this.want, f = calm ? 1 : 1 - Math.exp(-dt * 4.2);
    if (w && (Math.abs(w.k / this.k - 1) > .0008 || w.c.distanceTo(this.c) * w.k > .0006 || Math.abs(w.drop - this.drop) > .0008)) {
      this.k *= (w.k / this.k) ** f; this.c.lerp(w.c, f); this.drop += (w.drop - this.drop) * f;
      moved = true;
    }
    if (this.view.kind === 'work' && this.run(dt)) moved = true;
    if (moved || this.dirty > 0) this.settle();
    if (this.fly) {
      const y = this.fly;
      y.t = Math.min(1, y.t + dt / .9);
      const e = ease(y.t);
      this.orbit.target.copy(y.t0).multiplyScalar(1 - e);
      const r = THREE.MathUtils.lerp(y.a.length(), y.b.length(), e);
      this.camera.position.copy(y.a).lerp(y.b, e).setLength(r);
      if (y.t >= 1) this.fly = null;
      moved = true;
    }
    this.orbit.autoRotate = this.spin && !this.fly;
    if (this.orbit.update(dt)) moved = true;
    if (moved) { this.dirty = Math.max(this.dirty, 2); app.renderer.shadowMap.needsUpdate = true; }
    this.ruler();
    if (app.trace.on && app.trace.frame(this.dirty > 0, dt)) return;
    if (this.dirty <= 0) return;
    this.dirty--;
    app.look.render();
  }
  stepNow() { return this.back ? clamp(Math.ceil(this.T) - 1, 0, 999) : clamp(Math.floor(this.T), 0, this.steps().length - 1); }
  settle() {
    this.root.matrix.makeScale(this.k, this.k, this.k).multiply(new M4().makeTranslation(-this.c.x, -this.c.y, -this.c.z));
    this.root.matrixWorldNeedsUpdate = true;
    this.rig.root.matrix.copy(this.root.matrix);
    this.rig.root.matrixWorldNeedsUpdate = true;
    this.cove.position.y = -this.drop;
    this.layout();
  }

  // A scale bar, true at the distance of the middle of the picture
  ruler() {
    const e = $('#scale'), d = this.camera.position.distanceTo(this.orbit.target), px = innerHeight / (2 * Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)) * d) * this.k / 1000;      // pixels per millimeter
    const mm = [.5, 1, 2, 5, 10, 20, 50, 100, 200, 500].find(m => m * px > 56) ?? 500, t = `${mm} mm`;
    e.style.width = mm * px + 'px';
    if (e.textContent !== t) e.textContent = t;
  }

  // ---- picking ----------------------------------------------------------------------------------------------------------
  pick(x, y) {
    this.scene.updateMatrixWorld();                       // the last picture may be older than the last move
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), this.camera);
    const hit = ray.intersectObjects([...this.piece.values()].filter(p => p.state === 'solid').flatMap(p => p.meshes), false)[0];
    if (!hit) return null;
    const p = this.piece.get(hit.object.userData.id);
    if (this.view.kind === 'engine') this.show({ kind: 'asm', asm: p.asmId });
    else if (this.view.kind === 'asm') { if (this.hands) this.tryPiece(p); else this.open(p.id); }
    return p.id;
  }
  open(id) { const p = this.piece.get(id), from = this.view.kind === 'asm' ? { T: this.goal, back: this.back } : this.view.from; this.show({ kind: 'piece', asm: p.asmId, piece: id, place: false, from }); }
  up() {
    const v = this.view;
    if (v.kind === 'piece') this.show({ kind: 'asm', asm: v.asm }, { T: v.from?.T ?? 0 });
    else if (this.part) this.close();
    else if (v.kind === 'asm') this.show({ kind: 'engine' });
    else return false;
    return true;
  }

  // ---- panel --------------------------------------------------------------------------------------------------------------
  panel() {
    if (this.part) return this.partPanel();
    if (this.state !== 'ready') return [h('h2', {}, 'Engine bench'),
      this.failed ? h('p', { class: 'warn' }, `The engine did not load (${this.failed}). Check your connection.`) : h('p', {}, 'Loading every piece of the 3.0 V6.'),
      this.failed ? h('button', { type: 'button', class: 'btn', onclick: () => { this.failed = null; this.load(); this.app.ui.draw(); } }, 'Try again') : h('p', { id: 'labgot', class: 'sub', role: 'status' }, '')];
    return this[this.view.kind + 'Panel']();
  }
  enginePanel() {
    const list = h('div', { class: 'list', id: 'lablist' });
    const fill = () => {
      const s = this.q.trim().toLowerCase();
      list.replaceChildren(...(s ? [...this.piece.values()].filter(p => !p.a.van && (p.name + ' ' + (p.toyota ?? '') + ' ' + p.a.name).toLowerCase().includes(s)).map(p => this.row(p, p.a.name))
        : this.engine.map(a => h('button', { type: 'button', onclick: () => this.show({ kind: 'asm', asm: a.id }) }, h('span', {}, a.name), h('small', {}, a.count === 1 ? '1 piece' : `${a.count} pieces`)))));
      if (!list.childElementCount) list.append(h('p', { class: 'sub' }, 'No piece has that name.'));
    };
    fill();
    return [
      h('div', {}, h('h2', {}, '3.0 V6 engine (1MZ-FE)'), h('p', { class: 'sub' }, `${this.total.toLocaleString('en-US')} pieces in ${this.engine.length} assemblies. Choose one to open it up, or click it on the engine.`)),
      ...(this.order.length ? this.player() : []),
      h('div', {}, h('label', { for: 'labq', class: 'vh' }, 'Find a piece'), h('input', { type: 'search', id: 'labq', placeholder: 'Find a piece, like keeper or rotor', value: this.q, oninput: e => { this.q = e.target.value; fill(); } })),
      list
    ];
  }
  asmPanel() {
    const a = this.asm.get(this.view.asm), film = this.films[a.id];
    return [
      h('div', { class: 'top' }, backTo('All assemblies', () => this.up()), h('h2', {}, a.name), h('p', { class: 'sub' }, a.about)),
      h('p', { class: 'sub' }, this.score(a.pieces)),
      this.waiting(a),
      ...this.player(),
      film && h('button', { type: 'button', class: 'btn', onclick: () => this.app.ui.play(film) }, 'Watch the Blender film'),
      h('div', {}, h('h3', {}, 'Pieces'), h('div', { class: 'list' }, a.pieces.map(p => this.row(p)))),
      a.note && h('p', { class: 'sub' }, a.note),
      h('p', { class: 'sub' }, 'Order and torques come from the Toyota pages named in the steps. Those pages name few ordinary tools, so most sockets and some of the advice are normal shop practice, not Toyota’s words.')
    ];
  }
  waiting(a) {
    if (a.full) return null;
    return a.near || !a.missed ? h('p', { class: 'sub', role: 'status' }, 'Loading the inside and the fine detail.')
      : h('div', { class: 'stack' }, h('p', { class: 'warn' }, 'The inside and the fine detail did not load. Check your connection.'), h('button', { type: 'button', class: 'btn', onclick: () => { a.missed = false; this.detail(a.id); this.app.ui.draw(); } }, 'Try again'));
  }
  score(list) { const n = list.filter(p => p.check && p.check.verdict !== 'changed').length, r = list.filter(p => p.check?.verdict === 'right').length; return n ? `Inspected ${n} of ${list.length} pieces. Sizes confirmed on ${r}.` : 'Not inspected yet.'; }
  row(p, under) {
    const n = p.at.length * p.a.places.length;
    return h('button', { type: 'button', onclick: () => this.open(p.id) }, h('span', {}, p.name, under && h('small', { class: 'under' }, under)), h('small', {}, n > 1 ? `× ${n}` : ''));
  }
  player() {
    const n = this.steps().length;
    if (!n) return [];
    const way = (b, t) => h('button', { type: 'button', 'aria-pressed': String(this.back === b), onclick: () => { this.back = b; const end = b ? n : 0; if (this.goal === (b ? 0 : n)) { this.T = this.goal = end; } this.go(this.goal); } }, t);
    return [
      h('div', { class: 'in seg', role: 'group', 'aria-label': 'Direction' }, way(false, 'Take apart'), way(true, 'Put together')),
      h('div', { id: 'labcard', class: 'live', 'aria-live': 'polite' }, this.cardBody()),
      h('div', { class: 'slide' }, h('label', { for: 'labT', class: 'vh' }, 'How far apart'), h('input', { type: 'range', id: 'labT', min: '0', max: String(n), step: '0.01', value: String(this.T), style: `--v:${100 * this.T / n}%`,
        oninput: e => { this.playing = false; this.T = this.goal = +e.target.value; e.target.style.setProperty('--v', 100 * this.T / n + '%'); this.frameUp(false); this.layout(); this.card(); }, onchange: e => { const v = Math.round(e.target.value); if (Math.abs(v - this.T) < .5) this.go(v); } })),
      h('div', { class: 'row go' }, h('button', { type: 'button', class: 'btn', disabled: this.goal === (this.back ? n : 0), onclick: () => this.prev() }, 'Back'),
        h('button', { type: 'button', class: 'btn', onclick: () => this.play() }, this.playing ? 'Pause' : 'Play all'),
        h('button', { type: 'button', class: 'btn go', disabled: this.goal === (this.back ? 0 : n) && !this.playing, onclick: () => this.next() }, 'Do this step'))
    ];
  }
  card() { $('#labcard')?.replaceChildren(...[this.cardBody()].flat().filter(Boolean)); }
  cardBody() {
    const S = this.steps(), n = S.length, done = this.goal === this.T && this.T === (this.back ? 0 : n);
    if (this.view.asm && this.asm.get(this.view.asm).van) return this.partCard(S, n, done);
    if (done) return [h('p', { class: 'sub' }, `${n} of ${n}`), h('p', {}, this.back ? 'It is back together.' : 'It is all apart. Choose a piece to look at it alone.')];
    const i = this.playing ? this.stepNow() : this.back ? clamp(Math.ceil(this.T) - 1, 0, n - 1) : clamp(Math.floor(this.T), 0, n - 1), s = S[i], q = s.torque;
    const text = this.back ? s.back || 'Fit it again in the same place.' : s.do;
    return [
      h('p', { class: 'sub' }, `Step ${this.back ? n - i : i + 1} of ${n}`),
      h('p', { class: 'say' }, text),
      s.tool && h('p', { class: 'sub' }, `Tool: ${s.tool}`),
      this.back && q && h('p', {}, h('b', {}, `${q[0]} N·m (${ftlb(q[0])})`), q[1] ? `, ${q[1]}` : ''),
      s.care && h('p', { class: 'warn' }, s.care),
      s.src && h('p', { class: 'sub' }, `From ${cite(s.src)}`),
      s.asm && h('button', { type: 'button', class: 'btn', onclick: () => this.show({ kind: 'asm', asm: s.asm }) }, `Open up: ${this.asm.get(s.asm).name}`)
    ].filter(Boolean);
  }
  piecePanel() {
    const p = this.piece.get(this.view.piece), a = p.a, L = a.pieces, i = L.indexOf(p), n = p.at.length * a.places.length, sz = p.size;
    const step = d => this.open(L[(i + d + L.length) % L.length].id), num = v => v < 10 ? v.toFixed(1) : Math.round(v);
    return [
      h('div', { class: 'top' }, backTo(`Back to ${a.name}`, () => this.up()), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name), h('p', { class: 'sub' }, [p.toyota && p.toyota.toLowerCase() !== p.name.toLowerCase() && `Toyota calls it ${p.toyota}.`, n > 1 && `This engine has ${n}.`].filter(Boolean).join(' '))),
      (p.fn || p.about) && h('p', {}, p.fn || p.about),
      this.waiting(a),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(!!this.view.place), onclick: () => { this.show({ ...this.view, place: !this.view.place }, { keep: true }); } }, 'Show in place'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.spin), onclick: e => { this.spin = !this.spin; e.currentTarget.setAttribute('aria-pressed', this.spin); this.dirty = 2; } }, 'Turn slowly')),
      ...this.proof(p),
      h('dl', {}, h('dt', {}, 'Model size'), h('dd', {}, sz.map(num).join(' × ') + ' mm')),
      p.note && h('p', { class: 'sub' }, p.note),
      h('div', { class: 'nav' }, h('button', { type: 'button', class: 'btn', onclick: () => step(-1) }, 'Previous piece'), h('button', { type: 'button', class: 'btn go', onclick: () => step(1) }, 'Next piece'))
    ].filter(Boolean);
  }

  // How far this piece can be trusted, size by size: what was measured on the model against what is published
  proof(p) {
    const c = p.check, li = (b, v, s, bad) => h('li', { class: 'size' + (bad ? ' off' : '') }, h('b', {}, b), h('span', {}, v), h('small', {}, s));
    if (!c || c.verdict === 'changed') return [h('p', { class: 'warn' }, c ? 'Corrected after its last inspection. Not measured again yet.' : 'Not inspected yet. Treat its shape as a draft.'), p.sizes?.length && h('div', {}, h('h3', {}, 'Published sizes'), h('ul', { class: 'fx' }, p.sizes.map(([l, v, u, k, s]) => li(l, `${v} ${u}${k === 'limit' ? ' limit' : ''}`, cite(s)))))];
    const say = { right: 'Inspected: the sizes that could be checked are right.', fix: 'Inspected: something is off and will be corrected.', unconfirmed: 'Inspected: no fault found, but its shape or a main size is not published anywhere. Only the real part can prove it.' }, part = (k, t) => {
      const z = c.sizes.filter(s => k.includes(s[4]));
      return z.length ? h('div', {}, h('h3', {}, t), h('ul', { class: 'fx' }, z.map(([w, b, m, u, , ok, s]) => li(w, `${m} ${u}`.trim(), [b && `should be ${b} ${u}`.trim(), cite(s)].filter(Boolean).join(', '), ok === false)))) : null;
    };
    return [h('p', { class: c.verdict === 'right' ? 'okay' : 'warn' }, say[c.verdict] ?? say.unconfirmed, c.verdict === 'fix' && c.fix ? ' ' + c.fix : ''),
      part(['toyota'], 'Measured against Toyota'), part(['drawing', 'derived', 'listing'], 'Scaled, worked out or from a parts list'),
      c.eye.length || c.sizes.some(s => s[4] === 'eye') ? h('div', {}, h('h3', {}, 'Judged by eye'), h('p', { class: 'sub' }, [...c.eye, ...c.sizes.filter(s => s[4] === 'eye').map(s => s[0])].join('. ') + '.')) : null];
  }
}

Object.assign(Lab.prototype, builder);

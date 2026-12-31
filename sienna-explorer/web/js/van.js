// State of the van: which part is where, how it looks, and how it moves.
import * as THREE from 'three';
import { B, Ba, makeMaterials, addPlace } from './world.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion;
const AX = [null, new V3(0, 0, -1), new V3(0, 1, 0)];           // Blender Y and Z axes in three.js space
// The file stores surface directions in 8 bits, too coarse for paint and glass, where lamps would mirror as jagged lines. Those carry a finer copy, two numbers on an unfolded octahedron (blender/pack.py)
function fine(g) {
  const f = g.attributes._fine, n = f?.count ?? 0, a = new Float32Array(3 * n);
  if (!f) return;
  for (let i = 0; i < n; i++) {
    let x = f.getX(i), y = f.getY(i);
    const z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)];
    const l = Math.hypot(x, y, z);
    a[3 * i] = x / l; a[3 * i + 1] = y / l; a[3 * i + 2] = z / l;
  }
  g.deleteAttribute('_fine');
  g.setAttribute('normal', new THREE.BufferAttribute(a, 3));
}
export const SRC = { meas: 'Measured on a real van', pub: 'Published size', pho: 'Measured in photos', der: 'Worked out from published numbers', est: 'Estimated by eye' };
export const SRC_COL = { meas: '#1f8f4d', pub: '#2563c9', pho: '#7a4fd0', der: '#2aa7b8', est: '#cdb891' };
const RANK = { 'Glass & lights': 0, Body: 0, Wheels: .1, Interior: .35, Electrical: .55, Cooling: .55, Brakes: .3, 'Fuel & exhaust': .5, 'Suspension & steering': .4, Transmission: .75, Engine: .8 };
const ease = t => t * t * (3 - 2 * t);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

export class Van {
  constructor(gltf, lift, data) {
    this.data = data;
    this.root = new THREE.Group();
    this.mats = makeMaterials(data.materials);
    this.parts = new Map();
    this.meshes = [];
    this.target = { hood: 0, hatch: 0, doors: 0, slides: 0, lift: 0, explode: 0, engine: 0 };
    this.now = { ...this.target };
    this.jobs = new Map();                                       // part id -> {to: Vector3, t, goal}
    this.off = new Map();                                        // part id -> how it came off and where it sits now (see shop.js)
    this.host = {};                                              // part id -> the part it leaves with
    this.offK = 1;                                               // 0 while a story shows the van whole
    this.offTo = 1;
    this.rev = 0;                                                // goes up whenever anything on the van moves or changes looks
    this.running = false;
    this.theta = 0;
    this.truth = false;
    this.xray = false;
    this.selected = null;
    this.stateOf = () => 'solid';
    this.measured = {};
    this.ghost = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { c: { value: new THREE.Color(.55, .78, .95) }, k: { value: 1 } },
      vertexShader: 'varying vec3 n,v;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalMatrix*normal;v=-p.xyz;gl_Position=projectionMatrix*p;}',
      fragmentShader: 'varying vec3 n,v;uniform vec3 c;uniform float k;void main(){float f=1.-abs(dot(normalize(n),normalize(v)));gl_FragColor=vec4(c,(.008+.20*pow(f,2.6))*k*smoothstep(.15,2.2,length(v)));\n#include <colorspace_fragment>\n}'
    });
    this.truthMats = Object.fromEntries(Object.entries(SRC_COL).map(([k, c]) => [k, new THREE.MeshStandardMaterial({ color: c, roughness: .55 })]));
    this.hot = new Map();
    this.old = new Map();                                  // materials of parts that have an age of their own
    this.ages = null;

    gltf.scene.updateMatrixWorld(true);
    const byId = new Map(data.parts.map(p => [p.id, p]));
    const nodes = [];
    gltf.scene.traverse(o => { if (o.name && byId.has(o.name) && !(o.parent && byId.has(o.parent.name))) nodes.push(o); });
    for (const o of nodes) {
      const p = byId.get(o.name), org = Ba(p.origin), g = new THREE.Group();
      g.position.copy(org);
      const inv = new THREE.Matrix4().makeTranslation(-org.x, -org.y, -org.z);
      const rec = { ...p, group: g, meshes: [], org, off: Ba(p.ex), eng: p.en ? Ba(p.en) : null, rest: new V3() };
      const list = [];
      o.traverse(m => { if (m.isMesh) list.push(m); });
      for (const m of list) {
        const rel = inv.clone().multiply(m.matrixWorld);
        const base = this.mats[m.material.name];
        fine(m.geometry);
        const q = new THREE.Mesh(m.geometry, base);
        q.matrixAutoUpdate = false;
        q.matrix.copy(rel);
        q.userData = { id: p.id, base, tint: m.material.name };
        q.castShadow = q.receiveShadow = !(base.transparent && base.opacity < .6);
        if ('kind' in base.userData) addPlace(q, m.matrixWorld);
        g.add(q);
        rec.meshes.push(q);
        this.meshes.push(q);
      }
      this.parts.set(p.id, rec);
      this.root.add(g);
    }
    this.missing = data.parts.filter(p => !this.parts.has(p.id)).map(p => p.id);
    // hoist
    this.lift = {};
    lift.scene.updateMatrixWorld(true);
    for (const o of [...lift.scene.children]) {
      const g = new THREE.Group();
      o.updateMatrixWorld(true);
      g.add(o);
      o.traverse(m => { if (m.isMesh) { addPlace(m, m.matrixWorld); m.material = this.mats[m.material.name] ?? m.material; m.castShadow = m.receiveShadow = true; } });
      this.lift[o.name] = g;
    }
    this.initProp(data.prop);
    this.initGas();
    this.dirty = true;
    this.apply();
  }

  initProp([tip, open]) {
    const p = this.parts.get('hood_prop');
    const a = Ba(tip).sub(p.org).normalize(), b = Ba(open).sub(p.org).normalize();
    this.propQ = new Q().setFromUnitVectors(a, b);
  }

  // Coloured gas columns show what each cylinder is doing while the engine turns
  initGas() {
    this.gas = [];
    const g = new THREE.CylinderGeometry(.0425, .0425, 1, 32);
    for (let n = 1; n <= 6; n++) {
      const t = this.parts.get('piston_' + n).tag;
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ transparent: true, opacity: .6, depthWrite: false }));
      m.visible = false;
      m.renderOrder = 3;
      m.userData.gas = true;
      this.gas.push({ n, t, m });
      this.root.add(m);
    }
  }

  get(id) { return this.parts.get(id); }
  srcOf(p) { return this.measured[p.id] ? 'meas' : p.src; }
  set(k, v, now) { this.target[k] = v; if (now) this.now[k] = v; this.dirty = true; }

  job(id, to, on) {
    const j = this.jobs.get(id) ?? { t: 0, to: Ba(to) };
    j.goal = on ? 1 : 0;
    j.to = Ba(to);
    this.jobs.set(id, j);
    this.dirty = true;
  }
  clearJobs() { for (const j of this.jobs.values()) j.goal = 0; this.dirty = true; }

  hinge(h) {
    const d = this.data.hinges[h], k = h === 'hood' ? 'hood' : h === 'hatch' ? 'hatch' : h.startsWith('door') ? 'doors' : 'slides', t = this.now[k];
    if (d.slide) return { q: null, t: B(d.slide[0] * t, d.slide[1] * Math.min(1, t * 4), 0) };
    return { p: Ba(d.p), q: new Q().setFromAxisAngle(AX[d.axis], THREE.MathUtils.degToRad(d.deg) * t) };
  }

  step(dt) {
    let moving = false;
    const sp = { hood: 1.3, hatch: 1.1, doors: 1.4, slides: 1.1, lift: .55, explode: .62, engine: .8 };
    for (const k in this.now) {
      const d = this.target[k] - this.now[k];
      if (Math.abs(d) > 1e-5) {
        this.now[k] += Math.sign(d) * Math.min(Math.abs(d), sp[k] * dt * (this.quick ? 50 : 1));
        moving = true;
      }
    }
    for (const j of this.jobs.values()) {
      const d = j.goal - j.t;
      if (Math.abs(d) > 1e-5) { j.t += Math.sign(d) * Math.min(Math.abs(d), dt * (this.quick ? 50 : 1.1)); moving = true; }
    }
    for (const [id, o] of this.off) {
      const d = o.goal - o.t;
      if (d) { o.t += Math.sign(d) * Math.min(Math.abs(d), dt * o.v * (this.quick ? 50 : 1)); moving = true; }
      if (o.t === 0 && !o.goal) this.off.delete(id);
    }
    if (this.offK !== this.offTo) { this.offK += Math.sign(this.offTo - this.offK) * Math.min(Math.abs(this.offTo - this.offK), dt * (this.quick ? 50 : 1.2)); moving = true; }
    if (this.running) { this.theta += dt * 2.6; moving = true; }
    if (moving || this.dirty) { this.apply(); this.dirty = false; return true; }
    return false;
  }

  apply() {
    this.rev++;
    const s = this.now, H = {};
    for (const h in this.data.hinges) H[h] = this.hinge(h);
    const Y = new V3(0, 0, -1);
    for (const p of this.parts.values()) {
      const pos = p.org.clone(), q = new Q();
      const t = p.tag;
      if (t && t.anim) this.animate(p, t, pos, q, Y);
      if (this.turns?.[p.id] !== undefined) q.setFromAxisAngle(new V3(1, 0, 0), this.turns[p.id]);                  // a fan of a live circuit
      if (t === 'prop') q.slerp(this.propQ, ease(s.hood));
      if (p.hinge) {
        const h = H[p.hinge];
        if (h.q) { pos.sub(h.p).applyQuaternion(h.q).add(h.p); q.premultiply(h.q); } else pos.add(h.t);
      }
      const rk = RANK[p.system] ?? .5;
      const e = ease(clamp(s.explode * (1 + .4) - rk * .4));
      pos.addScaledVector(p.off, s.explode >= 1 ? 1 : e);
      if (p.eng && s.engine) pos.addScaledVector(p.eng, ease(s.engine));
      const j = this.jobs.get(p.id);
      if (j) pos.addScaledVector(j.to, ease(j.t));
      p.home = { pos, q };
      p.now = null;
    }
    for (const p of this.parts.values()) {
      const n = this.place(p);
      p.group.position.copy(n.pos);
      p.group.quaternion.copy(n.q);
    }
    this.struts(H.hatch);
    this.hoses();
    this.root.position.y = s.lift;
    const out = Math.min(1, s.explode * 2.5) * 1.7;
    for (const [k, g] of Object.entries(this.lift)) {
      g.position.z = k.endsWith('_r') ? -out : out;
      g.position.y = k.includes('carriage') ? s.lift : 0;
    }
    for (const { n, t, m } of this.gas) {
      m.visible = this.running && s.engine < .02;
      if (!m.visible) continue;
      const a = Math.PI / 6 * t.bank, dir = B(Math.sin(a), 0, Math.cos(a));
      const top = .214, bot = this.pistonH(t) + .0225, c = Ba(t.c);
      m.scale.y = Math.max(.001, top - bot);
      m.position.copy(c).addScaledVector(dir, (top + bot) / 2);
      m.quaternion.setFromUnitVectors(new V3(0, 1, 0), dir);
      const ph = (((this.theta - (n - 1) * 2 * Math.PI / 3) % (4 * Math.PI)) + 4 * Math.PI) % (4 * Math.PI) / Math.PI;
      m.material.color.set(['#ff6a00', '#8d8478', '#3aa0ff', '#9a4dff'][Math.floor(ph)]);
      m.material.opacity = ph < 1 ? .9 - .45 * ph : .5;
    }
  }

  // Where a part is now: in the van, riding on something that came off, or on its way to the table
  place(p) {
    if (p.now) return p.now;
    let { pos, q } = p.home;
    const hp = this.parts.get(this.host[p.id]);
    if (hp && this.offK && (this.off.has(hp.id) || this.off.has(this.host[hp.id]))) {
      const h = this.place(hp), back = hp.home.q.clone().invert();
      const turn = h.q.clone().multiply(back);
      pos = pos.clone().sub(hp.home.pos).applyQuaternion(turn).add(h.pos);
      q = turn.multiply(q);
    }
    const o = this.off.get(p.id);
    if (o && o.t * this.offK > 0) {
      const t = o.t * this.offK, lead = o.first ? .3 : 0, a = ease(clamp((t / o.cut - lead) / (1 - lead))), b = ease(clamp((t - o.cut) / (1 - o.cut)));
      const d = o.d.clone().applyQuaternion(q), mid = pos.clone().addScaledVector(d, o.r), to = o.spot.clone();
      if (o.first) { const f = o.first.clone().applyQuaternion(q); mid.add(f); pos = pos.clone().addScaledVector(f, ease(clamp(t / o.cut / .3))); }      // a short move that frees it, then the way out
      if (!o.hung) to.y -= this.now.lift;                      // the table stands on the floor, a hung part goes up with the van
      if (o.spin) q = new Q().setFromAxisAngle(d, a * o.spin).multiply(q);
      if (b > 0) {
        pos = mid.clone().lerp(to, b);
        pos.y += Math.sin(b * Math.PI) * o.arc;
        q = q.clone().slerp(new Q(), b);
      } else pos = pos.clone().addScaledVector(d, o.r * a);
    }
    p.now = { pos, q };
    return p.now;
  }

  pistonH(t) {
    const a = t.psi - this.theta - Math.PI / 6 * t.bank;
    return t.r * Math.cos(a) + Math.sqrt(t.L ** 2 - (t.r * Math.sin(a)) ** 2);
  }

  animate(p, t, pos, q, Y) {
    const th = this.theta;
    if (t.anim === 'crank' || t.anim === 'cam') {
      const r = t.anim === 'cam' ? -th / 2 : -th, c = Ba(t.c);
      q.setFromAxisAngle(Y, r);
      c.z = pos.z;
      pos.sub(c).applyQuaternion(q).add(c);
    } else if (t.anim === 'fan') {
      const c = Ba(t.c);
      q.setFromAxisAngle(new V3(1, 0, 0), th * 2.2);
      c.x = pos.x;
      pos.sub(c).applyQuaternion(q).add(c);
    } else {
      const b = Math.PI / 6 * t.bank, dir = B(Math.sin(b), 0, Math.cos(b));
      const a0 = t.psi, a1 = t.psi - th, c = Ba(t.c);
      const h0 = this.restH ??= new Map();
      if (!h0.has(p.id)) { const k = this.theta; this.theta = 0; h0.set(p.id, this.pistonH(t)); this.theta = k; }
      const dh = this.pistonH(t) - h0.get(p.id);
      if (t.anim === 'piston') pos.addScaledVector(dir, dh);
      else {
        const pin = a => c.clone().add(B(t.r * Math.sin(a), 0, t.r * Math.cos(a)));
        const w0 = c.clone().addScaledVector(dir, h0.get(p.id)), w1 = c.clone().addScaledVector(dir, this.pistonH(t));
        const p0 = pin(a0), p1 = pin(a1);
        q.setFromUnitVectors(w0.sub(p0).normalize(), w1.sub(p1).normalize());
        pos.sub(p0).applyQuaternion(q).add(p1);
      }
    }
  }

  // The two front brake hoses follow a caliper that hangs from its wire, or are left where they were when it is off for good
  hoses() {
    const L = ['caliper_fr', 'caliper_fl'].map(id => { const p = this.parts.get(id), o = this.off.get(id); return o?.hung && p.now ? p.now.pos.clone().sub(p.home.pos) : new V3(); });
    if (!this.hose && !L.some(d => d.lengthSq())) return;
    if (!this.hose) {
      const m = this.parts.get('brake_lines').meshes.find(m => m.userData.tint === 'rubber'), a = m.geometry.attributes.position, org = this.parts.get('brake_lines').org, v = new V3(), n = a.count, k = new Float32Array(n), rest = new Float32Array(n * 3);
      const from = [.022, .561, .535], to = [-.108, .690, .392], d = to.map((x, i) => x - from[i]), len = d.reduce((s, x) => s + x * x, 0);          // from the bracket on the body to the caliper
      for (let i = 0; i < n; i++) {
        v.fromBufferAttribute(a, i).toArray(rest, i * 3);
        v.applyMatrix4(m.matrix).add(org);
        const q = ease(clamp(((v.x - from[0]) * d[0] + (Math.abs(v.z) - from[1]) * d[1] + (v.y - from[2]) * d[2]) / len));
        k[i] = v.z < 0 ? q : -q;                                              // passenger side positive
      }
      m.geometry = m.geometry.clone();
      m.geometry.setAttribute('position', new THREE.BufferAttribute(rest.slice(), 3));
      m.frustumCulled = false;
      this.hose = { m, k, rest, back: new THREE.Matrix3().setFromMatrix4(m.matrix).invert(), was: '' };
    }
    const h = this.hose, key = L.map(d => d.toArray()).join();
    if (key === h.was) return;
    h.was = key;
    const D = L.map(d => d.clone().applyMatrix3(h.back)), a = h.m.geometry.attributes.position;
    for (let i = 0; i < h.k.length; i++) { const e = D[h.k[i] >= 0 ? 0 : 1], w = Math.abs(h.k[i]); a.setXYZ(i, h.rest[i * 3] + e.x * w, h.rest[i * 3 + 1] + e.y * w, h.rest[i * 3 + 2] + e.z * w); }
    a.needsUpdate = true;
  }

  // Gas struts telescope: the tube stays aimed at the hatch end, the rod slides out of it
  struts(h) {
    const p = this.parts.get('hatch_struts');
    const [a, b0] = this.data.strut.map(q => B(...q)), b1 = b0.clone().sub(h.p).applyQuaternion(h.q).add(h.p);
    const q = new Q().setFromUnitVectors(b0.clone().sub(a).normalize(), b1.clone().sub(a).normalize());
    p.meshes.forEach(m => {
      m.userData.rest ??= m.matrix.clone();
      const w = m.userData.tint === 'chrome' ? [b0, b1] : [a, a];
      const T = (v, s) => new THREE.Matrix4().makeTranslation(v.x * s, v.y * s, v.z * s);
      m.matrix.copy(T(p.org, -1)).multiply(T(w[1], 1)).multiply(new THREE.Matrix4().makeRotationFromQuaternion(q)).multiply(T(w[0], -1)).multiply(T(p.org, 1)).multiply(m.userData.rest);
    });
  }

  // ---- looks ---------------------------------------------------------------------------------------------------
  hotMat(base, amber) {
    const key = amber ? base.uuid + 'n' : base;
    if (!this.hot.has(key)) {
      const m = base.clone();
      // the glow follows the edges, where you look along the surface, so the part keeps its own color in the middle
      m.onBeforeCompile = (s, r) => {
        base.onBeforeCompile(s, r);
        s.fragmentShader = s.fragmentShader.replace('#include <lights_physical_fragment>', 'totalEmissiveRadiance*=.55+6.5*pow(1.-abs(dot(normalize(normal),normalize(vViewPosition))),2.4);\n#include <lights_physical_fragment>');
      };
      m.customProgramCacheKey = () => 'rim' + base.customProgramCacheKey();
      m.emissive = new THREE.Color(amber ? '#ff9a1f' : '#ff3b20');
      m.emissiveIntensity = amber ? .16 : .24;
      if (m.transparent) m.opacity = Math.max(m.opacity, .55);
      this.hot.set(key, m);
    }
    const m = this.hot.get(key);
    m.color.copy(base.color);
    return m;
  }

  // A part with an age of its own (replaced one day, says the service log): the same material, but worn only that much
  aged(base, id) {
    const a = this.ages?.get(id);
    if (a == null) return base;
    const k = Math.round(a * 24) / 24, key = `${base.uuid} ${k}`;
    if (!this.old.has(key)) {
      const m = base.clone();
      m.onBeforeCompile = (s, r) => { base.onBeforeCompile(s, r); s.uniforms.uWear = { value: k }; };
      m.customProgramCacheKey = () => base.customProgramCacheKey();
      this.old.set(key, m);
    }
    const m = this.old.get(key);
    m.color.copy(base.color);
    m.metalness = base.metalness;
    return m;
  }

  look() {
    const own = this.parts.get(this.selected), behind = own && this.xray && this.now.explode < .3 && !['Body', 'Glass & lights', 'Wheels'].includes(own.system) ? this.box([own.id]) : null;
    for (const p of this.parts.values()) {
      let st = this.stateOf(p);
      if (behind && st === 'solid' && /^(tire|wheel|cap|lugs)_/.test(p.id) && behind.intersectsBox(this.box([p.id]))) st = 'ghost';      // what sits behind a wheel is seen through it
      if (st === 'solid' && this.xray && (p.system === 'Body' || p.system === 'Glass & lights')) st = 'ghost';
      const sel = p.id === this.selected;
      if (sel && st === 'ghost') st = 'solid';
      p.state = st;
      p.group.visible = st !== 'hidden';
      for (const m of p.meshes) {
        const b = this.aged(m.userData.base, p.id);
        m.material = st === 'ghost' ? this.ghost : sel || st === 'hot' || st === 'next' ? this.hotMat(this.truth ? this.truthMats[this.srcOf(p)] : b, st === 'next' && !sel) : this.truth && !(b.transparent && b.opacity < .5) ? this.truthMats[this.srcOf(p)] : b;
        m.castShadow = st !== 'ghost' && !(b.transparent && b.opacity < .6);
        m.renderOrder = st === 'ghost' ? 5 : 0;
        m.userData.clear = st === 'ghost' || m.material.transparent;
      }
    }
    this.dirty = true;
  }

  paint(rgb, metal, twoTone = 1) {
    const M = this.mats, t = this.data.materials.tan;
    M.paint.color.setRGB(...rgb);
    M.paint.metalness = metal;
    M.tan.color.setRGB(...(twoTone ? t.c : rgb));
    M.tan.metalness = twoTone ? t.m : metal;
    M.paint_in.color.setRGB(...rgb.map(c => c * .7));
    M.primer.color.setRGB(...rgb.map(c => c * .77));
    this.look();
  }

  box(ids) {
    const b = new THREE.Box3();
    this.root.updateMatrixWorld(true);
    for (const id of ids) for (const m of this.parts.get(id).meshes) {
      m.geometry.boundingBox ?? m.geometry.computeBoundingBox();
      b.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld));
    }
    return b;
  }

  // Where a part will end up once running animations finish
  settledBox(ids) {
    const keep = { ...this.now }, jt = [...this.jobs.values()].map(j => j.t), ot = [...this.off.values()].map(o => o.t);
    Object.assign(this.now, this.target);
    for (const j of this.jobs.values()) j.t = j.goal;
    for (const o of this.off.values()) o.t = o.goal;
    this.apply();
    const b = this.box(ids);
    Object.assign(this.now, keep);
    [...this.jobs.values()].forEach((j, i) => { j.t = jt[i]; });
    [...this.off.values()].forEach((o, i) => { o.t = ot[i]; });
    this.apply();
    this.root.updateMatrixWorld(true);
    return b;
  }
}

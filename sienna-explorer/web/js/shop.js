// The mechanic simulator: real tools, one bolt at a time, in an order the geometry allows.
import * as THREE from 'three';
import { B, Ba, makeMaterials } from './world.js';
import { play } from './sound.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, UP = new V3(0, 1, 0);
const ease = t => t * t * (3 - 2 * t), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const HAND = { name: 'By hand', use: 'Plugs, clips, hoses and anything loose', kind: 'hand' };
const FX = { hex: 'fx_hex', nut: 'fx_nut', lug: 'fx_lug', screw: 'fx_screw', clip: 'fx_clip', clamp: 'fx_clamp', flare: 'fx_flare', plug: 'fx_plug', weld: 'fx_weld' };
export const nm = tq => `${tq[1]} N·m (${tq[1] < 14 ? Math.round(tq[1] * 8.851) + ' in·lbf' : Math.round(tq[1] * .7376) + ' ft·lbf'})${tq[2] ? ` plus ${tq[2]}°` : ''}`;
export const OFF_ONLY = new Set(['hammer', 'puller', 'prybar', 'fork', 'trim', 'filter', 'cutter']);       // these take things off. What they undo goes back on by hand
const TURNS = { turn: 5, impact: 9, spin: 6 };
const TIME = { turn: .75, impact: .42, spin: .62, pry: .30, squeeze: .36, strike: .46, cut: .34, pull: .5, heavy: 1.1, hand: .34 };
export const FLUID = {
  oil: ['drain', 'Drain the engine oil', 'About 4.7 liters with the filter, per the owner’s manual.'], coolant: ['drain', 'Drain the coolant', 'Only with a cold engine. The system holds about 10.4 liters, per the owner’s manual.'],
  atf: ['drain', 'Drain the transmission fluid', ''], ps: ['drain', 'Drain the power steering fluid', ''], brake: ['drain', 'Catch the brake fluid', 'It strips paint. Bleed the brakes afterward.'],
  fuel: ['drain', 'Relieve fuel pressure and drain the tank', 'No sparks, no flames, battery disconnected.'], refrigerant: ['acm', 'Recover the A/C refrigerant', 'A licensed shop does this. Venting it is illegal in the United States.']
};
const SAVE = 'sienna-garage';
// floor and table space for parts, as x0, x1, y0, y1, height in van coordinates
const CELL = .05;

export class Shop {
  constructor(app, gltf, data) {
    this.app = app;
    this.van = app.van;
    this.data = data;
    this.tools = { hand: HAND, ...data.tools };
    this.on = false;
    this.rules = true;                                     // the tool has to fit and the order has to work
    this.held = null;                                      // null: pick the right tool automatically
    this.job = null;
    this.loose = new Map();                                // part id -> undone flags, one per fastener
    this.drained = new Set();
    this.taken = [];                                       // ids in the order they came off
    this.task = null;
    this.pull = false;                                     // engine and transaxle out as one
    this.fast = 1;
    this.rev = 0;
    this.group = new THREE.Group();
    this.group.visible = true;
    this.nodes = new Map();
    this.fixed = new Set();
    const M = makeMaterials(this.van.data.materials, true);         // shop tools are clean
    gltf.scene.updateMatrixWorld(true);
    for (const o of [...gltf.scene.children]) {
      o.traverse(m => { if (m.isMesh) { m.material = M[m.material.name] ?? m.material; m.castShadow = m.receiveShadow = true; m.userData.clear = false; } });
      if (o.name.startsWith('fx_')) { this.nodes.set(o.name, o); continue; }
      const g = new THREE.Group();                           // the packed model keeps its own scale, so pose a holder instead
      g.add(o);
      this.nodes.set(o.name, g);
    }
    this.group.add(this.nodes.get('tables'));
    this.home = {};
    const C = new M4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1), D = C.clone().invert();
    for (const [k, t] of Object.entries(data.tools)) {
      const [a, b, c] = t.rot.map(THREE.MathUtils.degToRad);
      const R = new M4().makeRotationZ(c).multiply(new M4().makeRotationY(b)).multiply(new M4().makeRotationX(a));
      this.home[k] = { pos: Ba(t.home), q: new Q().setFromRotationMatrix(C.clone().multiply(R).multiply(D)) };
      const o = this.nodes.get('tool_' + k);
      o.traverse(m => { m.userData.tool = k; });
      this.group.add(o);
      this.park(k);
    }
    this.sock = this.nodes.get('socket');
    this.sock.visible = false;
    this.group.add(this.sock);
    // every fastener, as one instanced mesh per kind and material
    this.items = [];
    const kinds = {};
    for (const p of this.van.parts.values()) {
      const s = data.parts[p.id];
      this.van.host[p.id] = s.rides ?? null;
      p.fx = [];
      s.fx.forEach((g, gi) => g.p.forEach((c, i) => {
        const f = { part: p, group: g, gi, at: Ba(c), d: Ba(g.d).normalize(), size: g.k === 'lug' || g.k === 'hex' || g.k === 'nut' || g.k === 'flare' ? (parseFloat(g.s) || 12) / 10 : 1, u: 0, kind: g.k ? FX[g.k] : null };
        f.rest = new Q().setFromUnitVectors(UP, f.d);
        f.i = p.fx.length;
        p.fx.push(f);
        if (f.kind) (kinds[f.kind] ??= []).push(f);
      }));
      const b = new THREE.Box3();
      for (const m of p.meshes) { m.geometry.computeBoundingBox(); b.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrix)); }
      p.rel = b;                                           // bounding box around the part's own origin
    }
    this.inst = [];
    for (const [k, list] of Object.entries(kinds)) this.nodes.get(k).traverse(m => {
      if (!m.isMesh) return;
      const q = new THREE.InstancedMesh(m.geometry, m.material, list.length);
      q.frustumCulled = false;
      q.castShadow = false;
      q.receiveShadow = true;
      q.userData.fx = true;
      this.inst.push({ q, list, base: m.matrixWorld.clone() });
      this.van.root.add(q);
    });
    // rings that show where the chosen part's fasteners are, even behind other parts
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(64 * 3), 3));
    const c = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }), x = c.getContext('2d');
    x.strokeStyle = 'rgba(0,0,0,.55)'; x.lineWidth = 11; x.beginPath(); x.arc(32, 32, 23, 0, 7); x.stroke();
    x.strokeStyle = '#fff'; x.lineWidth = 6; x.stroke();
    this.rings = new THREE.Points(g, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: 22, sizeAttenuation: false, transparent: true, depthTest: false, depthWrite: false, color: '#ffb02e' }));
    this.rings.frustumCulled = false;
    this.rings.renderOrder = 20;
    this.rings.userData.stage = this.rings.userData.clear = true;
    this.rings.visible = false;
    this.van.root.add(this.rings);
    this.place();
  }

  park(k) {
    const o = this.nodes.get('tool_' + k), h = this.home[k];
    o.position.copy(h.pos);
    o.quaternion.copy(h.q);
    o.scale.setScalar(1);
  }

  // ---- facts about a part --------------------------------------------------------------------------------------
  svc(id) { return this.data.parts[id]; }
  isOff(id) { return !!this.van.off.get(id)?.goal; }
  // off itself, or gone along with something that came off
  gone(id) { for (let k = id; k; k = this.van.host[k]) if (this.isOff(k)) return true; return this.pull && this.isOff('block') && this.data.engine.parts.includes(id); }
  left(id) { return this.van.get(id).fx.filter(f => f.u < 1); }
  // what must come off first
  blockers(id) {
    let n = this.svc(id).needs;
    if (this.pull && this.isOff('block') && this.data.engine.parts.includes(id)) n = n.filter(q => this.data.engine.parts.includes(q));
    return n.filter(q => !this.gone(q));
  }
  // what must go back on first: anything that needed this part out of the way
  waiting(id) { return this.taken.filter(q => q !== id && this.isOff(q) && this.svc(q).needs.includes(id) && !this.svc(q).bench); }
  chain(ids) {
    const all = new Set(), add = id => { if (all.has(id) || this.gone(id) && !ids.includes(id) || this.isOff(id)) return; for (const q of this.blockers(id)) add(q); all.add(id); };
    ids.forEach(add);
    const o = id => id === 'battery_cables' ? -1 : this.svc(id).o;               // the battery is cut off before anything else is touched
    return [...all].sort((a, b) => o(a) - o(b));
  }
  jobParts(j) { return j.parts[0] === '*' ? [...this.van.parts.keys()] : j.parts[0] === '@engine' ? this.data.engine.needs : j.parts; }
  jobLeft(j) {
    const c = this.chain(this.jobParts(j)).filter(id => !this.gone(id) || this.svc(id).bench);
    if (j.id === 'engine' && !this.pull) c.push('@engine');
    return c;
  }
  toolFor(f) { return f.group.t; }
  // The tool that does a fastener up again: Toyota's torque asks for the torque wrench
  tq(f) { return f.group.tq ?? this.svc(f.part.id).tq; }
  // What a part is tightened to, in words. One number when all its bolts agree, else one for each size; '' when no book of ours gives any
  tight(id) {
    const s = this.svc(id), B = s.fx.filter(g => ['hex', 'nut', 'lug', 'flare'].includes(g.k));
    if (s.tq) return [nm(s.tq)];
    if (!B.some(g => g.tq)) return [];
    const m = new Map();
    for (const g of B) { const w = `${g.k === 'nut' ? 'nut' : g.k === 'flare' ? 'line nut' : 'bolt'}|${g.s === '12pt' ? '12-point' : g.t === 'hex' ? `${g.s} mm hex` : `${g.s} mm`}`, k = `${w}|${g.tq ?? ''}`, q = m.get(k) ?? { w, n: 0, tq: g.tq }; q.n += g.p.length; m.set(k, q); }
    const all = [...m.values()], one = all.length === 1;
    return all.map(q => { const [a, b] = q.w.split('|'); return one ? nm(q.tq) : `${q.n} ${a}${q.n > 1 ? 's' : ''}, ${b}: ${q.tq ? nm(q.tq) : 'not in our books'}`; });
  }
  toolBack(f, tq = this.tq(f)) { const t = f.group.t; return tq && tq[1] >= 15 && ['impact', 'ratchet', 'breaker'].includes(t) ? 'torque' : OFF_ONLY.has(t) ? 'hand' : t === 'impact' ? 'ratchet' : t; }
  toolName(g) {
    const n = this.tools[g.t].name;
    if (g.t === 'hand' || !g.s) return n;
    return `${n}, ${/^\d+$/.test(g.s) ? g.s + ' mm' : g.s === '12pt' ? '12-point' : g.s}`;
  }
  fits(f) { return !this.rules || !this.held || this.held === f.group.t || f.group.t === 'hand'; }

  // ---- getting at it -------------------------------------------------------------------------------------------
  access(id) {
    if (id === '@engine') return { hood: 1, lift: 1.3, doors: 0, slides: 0, dir: [-.9, -.8, .25], fit: 1.35 };
    const p = this.van.get(id), s = this.svc(id), c = p.rel.getCenter(new V3()).add(p.org), z = p.rel.getSize(new V3());
    const t = this.van.target, a = { hood: t.hood, doors: t.doors, slides: t.slides, hatch: t.hatch, lift: t.lift };
    if (this.gone(id)) return { ...a, dir: [-.6, c.z > 0 ? .5 : -.5, .7], fit: 2 };
    for (const k of s.open ?? []) a[k] = 1;
    // raise the van until you can stand (or sit on a stool) where the camera has to be
    const reach = Math.max(.6, Math.max(z.x, z.y, z.z) * 1.9), eye = c.y + s.v[2] * reach, wheels = p.system === 'Wheels' || p.system === 'Brakes' || p.system === 'Suspension';
    const ok = l => eye + l > (s.v[2] < -.2 ? .55 : .5) && eye + l < 2.35 && (!wheels || l >= .8);
    if (!ok(a.lift) || a.lift > 0 && !wheels && ok(0)) a.lift = [0, .4, .85, 1.3, 1.75].find(ok) ?? 1.75;
    return { ...a, dir: s.v, fit: 1.5 };
  }
  goSee(id) {
    const a = this.access(id), v = this.van;
    for (const k of ['hood', 'lift', 'doors', 'slides', 'hatch']) if (a[k] !== undefined && !(k !== 'lift' && this.isOff(k))) v.set(k, a[k]);
    if (this.app.mover.underVan() && a.lift < 1.6) this.app.mover.stepOut();
    if (id === '@engine') this.app.focus(['block', 'plenum', 'hood_latch'], a); else this.app.focus([id], { ...a, min: .3 });
  }

  // ---- the clock: one task at a time, written as generators that yield seconds ------------------------------------
  run(gen) { if (this.task) return false; this.task = gen; this.wait = 0; this.app.ui.work?.busy(); this.app.touch(); return true; }
  stop() { this.halt = true; }
  step(dt) {
    if (this.task) {
      let left = dt * this.fast * (this.van.quick ? 40 : 1);
      for (let n = 0; this.task && left > 0 && n < 400; n++) {
        if (this.wait > left) { this.wait -= left; left = 0; } else {
          left -= this.wait;
          const r = this.task.next(this.wait);
          this.wait = 0;
          if (r.done) { this.task = null; this.halt = false; this.fast = 1; this.sock.visible = false; this.save(); this.look(); this.app.ui.draw(); } else this.wait = r.value ?? 0;
        }
      }
      this.rev++;
    }
    return !!this.task;
  }

  // Move something over time
  *tween(sec, fn) { for (let t = 0; t < sec;) { fn(ease(clamp(t / sec))); yield 1 / 60; t += 1 / 60; } fn(1); }

  // ---- pose of a fastener and of the tool on it --------------------------------------------------------------------
  world(f) {
    const g = f.part.group;
    const d = f.d.clone().applyQuaternion(g.quaternion);
    return { p: f.at.clone().applyQuaternion(g.quaternion).add(g.position).add(this.van.root.position), d };
  }
  toolPose(f, tool, roll = 0, back = 0) {
    const { p, d } = this.world(f), cam = this.app.camera;
    const toCam = cam.position.clone().sub(p).normalize(), right = new V3(1, 0, 0).applyQuaternion(cam.quaternion), up = new V3(0, 1, 0).applyQuaternion(cam.quaternion);
    const h = right.multiplyScalar(.8).add(up.multiplyScalar(-.35)).add(toCam.multiplyScalar(.7));
    h.addScaledVector(d, -h.dot(d));
    if (h.lengthSq() < 1e-4) h.set(d.y, d.z, d.x).addScaledVector(d, -(d.y * d.x + d.z * d.y + d.x * d.z));
    h.normalize().applyAxisAngle(d, roll);
    const z = new V3().crossVectors(h, d);
    const q = new Q().setFromRotationMatrix(new M4().makeBasis(h, d, z));
    const seat = (f.kind === 'fx_hex' || f.kind === 'fx_lug' || f.kind === 'fx_flare' ? .001 : .002) + f.u * .03;
    return { pos: p.addScaledVector(d, seat + back), q };
  }
  usesSocket(t) { return t === 'ratchet' || t === 'breaker' || t === 'impact' || t === 'torque'; }

  *toolTo(f, tool, sec) {
    const o = this.nodes.get('tool_' + tool);
    if (!o) return;
    const a = o.position.clone(), qa = o.quaternion.clone();
    this.active = tool;
    this.sock.visible = this.usesSocket(tool);
    yield* this.tween(sec, k => {
      const e = this.toolPose(f, tool, 0, .05 * (1 - k) + .004);
      o.position.lerpVectors(a, e.pos, k);
      o.quaternion.slerpQuaternions(qa, e.q, k);
      this.socketOn(o, f);
    });
  }
  socketOn(o, f) {
    if (!this.sock.visible) return;
    const k = f.kind === 'fx_hex' || f.kind === 'fx_lug' ? f.size : 1.2;
    this.sock.position.copy(o.position);
    this.sock.quaternion.copy(o.quaternion);
    this.sock.scale.set(k, 1, k);
  }
  *toolHome(tool, sec = .35) {
    const o = this.nodes.get('tool_' + tool);
    this.sock.visible = false;
    this.active = null;
    if (!o) return;
    if (this.held === tool) return;
    const a = o.position.clone(), qa = o.quaternion.clone(), h = this.home[tool];
    yield* this.tween(sec, k => { o.position.lerpVectors(a, h.pos, k); o.quaternion.slerpQuaternions(qa, h.q, k); });
  }

  // Where the tool is at k of one fastener's work, from 0 to 1. The films use this too
  swing(f, tool, k, back) {
    const kind = this.tools[tool].kind, o = this.nodes.get('tool_' + tool), T = TURNS[kind] ?? 0, s = back ? 1 : -1;
    let roll = 0, lift = 0, tilt = 0;
    if (kind === 'turn') { const w = k * T; roll = s * -(Math.abs((w % 1) * 2 - 1) - .5) * 1.15; }
    else if (kind === 'impact') roll = Math.sin(k * 90) * .012;
    else if (kind === 'spin') roll = s * k * T;
    else if (kind === 'pry') tilt = Math.sin(k * Math.PI) * .5;
    else if (kind === 'strike') lift = Math.abs(Math.cos(k * Math.PI)) * .11;
    else if (kind === 'cut') lift = (1 - Math.sin(k * Math.PI)) * .03;
    const e = this.toolPose(f, tool, roll, lift);
    o.position.copy(e.pos);
    o.quaternion.copy(e.q);
    if (tilt) o.quaternion.multiply(new Q().setFromAxisAngle(new V3(0, 0, 1), tilt));
    if (kind === 'squeeze') o.scale.set(1 - .16 * Math.sin(k * Math.PI), 1, 1);
    this.socketOn(o, f);
    if (this.sock.visible) this.sock.quaternion.multiply(new Q().setFromAxisAngle(UP, s * k * T));
  }

  // Undo (or do up) one fastener
  *turn(f, tool, back, sec) {
    const kind = this.tools[tool].kind, o = this.nodes.get('tool_' + tool);
    play(kind, sec / Math.max(1, this.fast));
    if (kind === 'heavy') {                                   // the jack or crane rolls in and takes the weight
      const w = this.world(f).p, a = o.position.clone(), q0 = o.quaternion.clone();
      const to = tool === 'crane' ? new V3(w.x - .75, 0, w.z) : new V3(w.x, 0, w.z), q1 = tool === 'crane' ? new Q().setFromAxisAngle(UP, Math.PI) : new Q();
      yield* this.tween(sec, k => { o.position.lerpVectors(a, to, k); o.quaternion.slerpQuaternions(q0, q1, k); f.u = back ? 1 - k : k; });
      return;
    }
    yield* this.tween(sec, k => { f.u = back ? 1 - k : k; if (o) this.swing(f, tool, k, back); });
    if (o) o.scale.setScalar(1);
    f.spun = 0;
    play(back ? (kind === 'turn' ? 'click' : 'set') : 'drop');
  }

  *drain(what) {
    if (!what || this.drained.has(what)) return;
    const [cart, title] = FLUID[what], o = this.nodes.get('tool_' + cart);
    this.app.ui.toast(title);
    const a = o.position.clone(), to = cart === 'acm' ? B(-1.6, .6, 0) : B(what === 'fuel' ? 1.9 : 0, what === 'fuel' ? .4 : .1, 0);
    if (this.van.now.lift < .9 && cart === 'drain') to.copy(B(-1.55, .4, 0));
    yield* this.tween(.7, k => o.position.lerpVectors(a, to, k));
    play('drain', .8 / this.fast);
    yield .8;
    yield* this.tween(.6, k => o.position.lerpVectors(to, a, k));
    this.drained.add(what);
  }

  // ---- taking off and putting back -----------------------------------------------------------------------------------
  // A caliper that only has to make room hangs from a wire, its hose still on. In a job about it, or when you pick it yourself, it comes off for good
  hangs(id) { return !!this.svc(id).hang && !!this.job && !this.job.parts.includes(id) && this.job.parts[0] !== '*'; }
  hung(id) { const g = this.svc(id).hang; return g && { spot: this.van.get(id).org.clone().add(Ba(g)), arc: 0, hung: true }; }
  tied(f) { return !!this.svc(f.part.id).hang && f.gi === this.svc(f.part.id).fx.length - 1; }                        // the hose
  *takeOff(id, hang = this.hangs(id)) {
    const p = this.van.get(id), s = this.svc(id);
    if (this.isOff(id)) return;
    while (this.van.now.hood !== this.van.target.hood || this.van.now.lift !== this.van.target.lift) { yield .05; if (this.halt) return; }
    if (!hang) yield* this.drain(s.prep);
    const last = yield* this.undo(p, hang);
    if (last === false) return;
    if (last) this.back = this.toolHome(last, .3);
    this.pullOut(id, hang ? this.hung(id) : undefined);
    if (this.back) { yield* this.back; this.back = null; }
    yield s.flex ? .3 : .45;
  }
  // Undo what still holds a part. Gives the last tool in use, or false when stopped halfway
  *undo(p, hang) {
    let last = null;
    const n = p.fx.length, quick = n > 16 ? .3 : n > 8 ? .5 : n > 4 ? .75 : 1;
    for (const f of p.fx) {
      if (f.u >= 1 || hang && this.tied(f)) continue;
      if (this.halt) { if (last) yield* this.toolHome(last); return false; }
      const t = this.rules || !this.held || f.group.t === 'hand' ? f.group.t : this.held;
      if (last && last !== t) yield* this.toolHome(last, .2);
      if (t !== 'hand' && this.tools[t].kind !== 'heavy') yield* this.toolTo(f, t, last === t ? .16 * quick + .04 : .42);
      last = t;
      yield* this.turn(f, t, false, TIME[this.tools[t].kind] * quick);
    }
    return last;
  }
  // The way a part takes from the van to its place in the shop
  way(id, how = {}) {
    const s = this.svc(id);
    return { goal: 1, t: this.van.off.get(id)?.t ?? 0, v: .85, d: Ba(s.d).normalize(), r: s.r ? Math.max(s.r, .06) + .05 : .26, cut: .38, arc: .35, spin: s.self ? 14 : 0, first: s.first ? Ba(s.first) : null, ...how, spot: how.spot ?? this.findSpot(id) };
  }
  pullOut(id, how) {
    this.van.off.set(id, this.way(id, how));
    if (!this.taken.includes(id)) this.taken.push(id);
    this.van.dirty = true;
    this.look();
    setTimeout(() => play('set'), 900 / this.fast);
  }
  *putBack(id) {
    const o = this.van.off.get(id), p = this.van.get(id);
    if (!o) return;
    o.goal = 0;
    const whole = id === 'block' && this.pull;                // the front frame carries it, so its bolts go back in
    if (whole) { while (this.van.off.has('block')) yield .05; this.pull = false; this.data.engine.parts.forEach(k => { if (k !== 'block') this.van.host[k] = this.svc(k).rides ?? null; }); }
    while (this.van.off.has(id)) yield .03;
    this.taken = this.taken.filter(q => q !== id);
    const fx = whole ? this.data.engine.free.flatMap(k => this.isOff(k) ? [] : this.van.get(k).fx) : p.fx, n = fx.length, quick = (n > 16 ? .22 : n > 8 ? .4 : n > 4 ? .6 : .8);
    let last = null;
    for (const f of [...fx].reverse()) {
      const t = this.toolBack(f);
      if (!f.u) continue;                                      // never undone: the hose of a caliper that hung from a wire
      if (f.group.t === 'cutter') { f.u = 0; continue; }
      if (last && last !== t) yield* this.toolHome(last, .2);
      if (t !== 'hand' && this.tools[t].kind !== 'heavy') yield* this.toolTo(f, t, last === t ? .12 * quick + .03 : .35);
      last = t;
      yield* this.turn(f, t, true, TIME[this.tools[t].kind] * quick);
    }
    if (last) yield* this.toolHome(last, .25);
  }
  pulled() { this.pull = true; for (const k of this.data.engine.parts) if (k !== 'block' && !this.van.host[k]) this.van.host[k] = 'block'; }      // from now on all of it rides on the block
  down() { const E = this.data.engine; return { first: Ba(E.first), d: B(0, 0, -1), r: E.down, cut: .55, arc: 0, v: .3, spot: B(-3.05, -this.van.get('block').org.z, .9) }; }
  *engineOut() {
    // engine, gearbox and front frame come down together, as in Toyota's manual: the jack takes the weight, the frame's bolts come out, and it all goes down and forward
    const E = this.data.engine, j = this.nodes.get('tool_tjack'), b = this.van.get('block'), at = x => new V3(x, 0, b.org.z);
    while (this.van.now.lift !== this.van.target.lift) { yield .05; if (this.halt) { this.lifting = false; return; } }
    for (const id of E.free) {
      if (this.isOff(id)) continue;
      const last = yield* this.undo(this.van.get(id));
      if (last && last !== 'tjack') yield* this.toolHome(last, .3);
      if (last === false) { this.lifting = false; return; }
    }
    const a = j.position.clone(), qa = j.quaternion.clone(), q1 = new Q();
    play('heavy', 1);
    yield* this.tween(1.2, k => { j.position.lerpVectors(a, at(b.org.x), k); j.quaternion.slerpQuaternions(qa, q1, k); });
    this.pulled();
    this.pullOut('block', this.down());
    const o = this.van.off.get('block');
    play('heavy', 3);
    while (o.t < 1) { j.position.copy(at(b.group.position.x)); yield .02; }
    j.position.copy(at(o.spot.x));
    this.lifting = false;
  }

  // ---- what the person asks for ---------------------------------------------------------------------------------------
  // The next thing to do before this part can come off; null when nothing is in the way
  need(id) { return this.rules && id !== '@engine' ? this.blockers(id)[0] ?? null : null; }
  doOne(id) {
    if (this.task) return;
    if (id === '@engine') { this.van.selected = 'block'; this.lifting = true; return this.run(this.engineOut()); }
    if (this.isOff(id)) return this.tryBack(id);
    const b = this.need(id);
    if (b) return this.app.ui.toast(`First take off: ${this.van.get(b).name}.`);
    const bad = this.left(id).find(f => !this.fits(f));
    if (bad) return this.app.ui.toast(`${this.tools[this.held].name} does not fit. This takes: ${this.toolName(bad.group)}.`);
    this.run(this.takeOff(id));
  }
  doBolt(f) {
    if (this.task || f.u >= 1) return;
    const id = f.part.id, b = this.need(id);
    if (b) return this.app.ui.toast(`First take off: ${this.van.get(b).name}.`);
    if (!this.fits(f)) return this.app.ui.toast(`${this.tools[this.held].name} does not fit. This takes: ${this.toolName(f.group)}.`);
    const self = this;
    this.run((function* () {
      if (!self.hangs(id) || self.tied(f)) yield* self.drain(self.svc(id).prep);
      const t = self.rules || !self.held || f.group.t === 'hand' ? f.group.t : self.held;
      if (t !== 'hand' && self.tools[t].kind !== 'heavy') yield* self.toolTo(f, t, .35);
      yield* self.turn(f, t, false, TIME[self.tools[t].kind]);
      if (self.left(id).some(q => !self.hangs(id) || !self.tied(q))) { if (t !== 'hand') yield* self.toolHome(t, .3); } else yield* self.takeOff(id);
      if (self.active === t) yield* self.toolHome(t, .3);
    })());
  }
  doChain(ids, { watch = true, fast = null } = {}) {
    if (this.task) return;
    const self = this, list = [...ids];
    this.fast = fast ?? (list.length > 60 ? 9 : list.length > 14 ? 4 : list.length > 5 ? 2 : 1.3);
    this.run((function* () {
      let seen = 0;
      for (const id of list) {
        if (self.halt) return;
        if (id !== '@engine' && self.gone(id) && !self.svc(id).bench) continue;
        self.van.selected = id === '@engine' ? 'block' : id;
        self.look();
        self.app.ui.work?.step(id, ++seen, list.length);
        if (watch) { self.goSee(id); yield list.length > 60 ? .3 : 1.3 * Math.min(1, self.fast * .6); }
        yield* id === '@engine' ? self.engineOut() : self.takeOff(id, self.svc(id).hang && (self.hangs(id) || !self.job && id !== list.at(-1)));
      }
    })());
  }
  tryBack(id) {
    if (this.task) return;
    const w = this.rules ? this.waiting(id) : [];
    if (w.length) return this.app.ui.toast(`Fit this first: ${this.van.get(w[w.length - 1]).name}.`);
    if (this.rules && this.svc(id).bench && !this.isOff(this.van.host[id])) return;
    this.run(this.putBack(id));
  }
  allBack() {
    if (this.task || !this.taken.length) return;
    const self = this;
    this.fast = 1;
    // everything flies home at once, last off first on
    this.run((function* () {
      const list = [...self.taken].reverse(), gap = Math.min(.12, 3 / list.length);
      for (const id of list) {
        const o = self.van.off.get(id);
        if (o) { o.goal = 0; o.v = .9; if (id === 'block') o.v = .5; }
        yield gap;
      }
      while (self.van.off.size) yield .05;
      self.clear();
    })());
  }
  clear() {
    this.van.off.clear();
    this.taken = [];
    this.pull = false;
    this.drained.clear();
    for (const p of this.van.parts.values()) { this.van.host[p.id] = this.svc(p.id).rides ?? null; for (const f of p.fx) f.u = 0; }
    if (this.nodes) for (const t of ['crane', 'tjack']) this.park(t);
    this.van.dirty = true;
    this.save();
  }
  // Put a finished state back without animation
  restore(ids) {
    for (const x of ids) {
      const hang = x.endsWith('~'), id = hang ? x.slice(0, -1) : x;
      if (id === '@engine' || !this.van.get(id) || this.isOff(id)) continue;
      for (const f of this.van.get(id).fx) f.u = hang && this.tied(f) ? 0 : 1;
      this.pullOut(id, hang ? this.hung(id) : undefined);
      this.van.off.get(id).t = 1;
    }
    this.van.dirty = true;
    this.look();
  }
  save() { try { if (this.taken.length && !this.pull) localStorage.setItem(SAVE, JSON.stringify(this.taken.map(id => this.van.off.get(id)?.hung ? id + '~' : id))); else localStorage.removeItem(SAVE); } catch { /* storage is off */ } }
  saved() { try { return JSON.parse(localStorage.getItem(SAVE)) ?? []; } catch { return []; } }

  // ---- laying parts out -------------------------------------------------------------------------------------------------
  zones() {
    const { at, size } = this.data.tables, t = at.map(([x, y]) => ({ x0: x - size[0] / 2, x1: x + size[0] / 2, y0: y - size[1] / 2, y1: y + size[1] / 2, h: size[2], table: true }));
    return [...t, { x0: 4.45, x1: 5.95, y0: -4.2, y1: 4.2, h: 0 }, { x0: -5.3, x1: -2.1, y0: -4.3, y1: 2.9, h: 0 }, { x0: -2.0, x1: 4.35, y0: -4.45, y1: -2.45, h: 0 }, { x0: -1.6, x1: 4.35, y0: 2.45, y1: 4.35, h: 0 }, { x0: 6.0, x1: 7.5, y0: 1.4, y1: 4.5, h: 0 }];
  }
  // Footprint of a part together with whatever still rides on it, relative to its origin, in van axes
  hull(id) {
    const b = this.van.get(id).rel.clone(), o = this.van.get(id).org;
    for (const p of this.van.parts.values()) if (this.van.host[p.id] === id && !this.isOff(p.id)) b.union(p.rel.clone().translate(p.org.clone().sub(o)));
    return b;
  }
  findSpot(id) {
    const b = this.hull(id), w = b.max.x - b.min.x, l = b.max.z - b.min.z, h = b.max.y - b.min.y, small = Math.max(w, l) < .62 && h < .55;
    const put = [];
    for (const [k, o] of this.van.off) if (k !== id) { const c = this.hull(k).translate(o.spot); put.push([c.min.x, c.max.x, -c.max.z, -c.min.z, c.max.y]); }
    let best = null;
    const pad = .025;
    for (const z of this.zones()) {
      const nx = Math.max(1, Math.floor((z.x1 - z.x0 - w) / CELL) + 1), ny = Math.max(1, Math.floor((z.y1 - z.y0 - l) / CELL) + 1), over = Math.max(0, w - (z.x1 - z.x0)) + Math.max(0, l - (z.y1 - z.y0));
      const X1 = Math.max(z.x1, z.x0 + w) + pad, Y1 = Math.max(z.y1, z.y0 + l) + pad;               // a big panel can hang over the edge of its zone
      const near = put.filter(p => p[1] > z.x0 - pad && p[0] < X1 && p[3] > z.y0 - pad && p[2] < Y1);
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        const x = z.x0 + i * CELL, y = z.y0 + j * CELL;
        let top = z.h;
        for (const p of near) if (p[0] < x + w + pad && p[1] > x - pad && p[2] < y + l + pad && p[3] > y - pad && p[4] > top) top = p[4];
        const stack = top - z.h, cost = stack * 6 + over * 8 + (z.table === small ? 0 : z.table ? 5 : .9) + .05 * Math.hypot(x + w / 2 - 3.2, y + l / 2) + (top + h > 2.6 ? 4 : 0);
        if (!best || cost < best.cost) best = { cost, x, y, top };
      }
    }
    return new V3(best.x - b.min.x, best.top + .004 - b.min.y, -(best.y) - b.max.z);
  }

  // ---- looks --------------------------------------------------------------------------------------------------------------
  enter(on) {
    if (this.on === on) return;
    this.on = on;
    this.van.offTo = this.van.offTo ?? 1;
    if (!on) this.halt = !!this.task;
    this.look();
    this.app.touch();
  }
  look() {
    if (this.app.story) return;
    if (this.on) {
      const sel = this.van.selected, next = new Set(sel && this.rules && !this.isOff(sel) ? this.blockers(sel) : []);
      this.van.stateOf = p => next.has(p.id) ? 'next' : 'solid';
    }
    this.van.look();
    this.place();
  }
  // Write every fastener's matrix, and ride along with whatever the parts are doing
  place() {
    const show = this.on && !this.app.story, own = this.app.look?.style !== 'photo';
    for (const p of this.van.parts.values()) if (this.svc(p.id).own && p.state !== 'hidden' && p.state !== 'ghost') p.group.visible = !show || !!this.van.off.get(p.id);
    for (const { q } of this.inst) q.visible = show;
    this.rings.visible = false;
    if (!show) return;
    const m = new M4(), s = new V3(), z = new M4().makeScale(0, 0, 0);
    for (const { q, list, base } of this.inst) {
      list.forEach((f, i) => {
        const g = f.part.group, o = this.van.off.get(f.part.id);
        if (f.u >= 1 || !(g.visible || this.svc(f.part.id).own) || f.part.state === 'ghost' || o) { q.setMatrixAt(i, z); return; }
        const d = f.d.clone().applyQuaternion(g.quaternion), r = g.quaternion.clone().multiply(f.rest);
        if (f.u) r.multiply(new Q().setFromAxisAngle(UP, -f.u * 30));
        const c = f.at.clone().applyQuaternion(g.quaternion).add(g.position).addScaledVector(d, f.u * .03);
        q.setMatrixAt(i, m.compose(c, r, s.setScalar(f.size)).multiply(base));
      });
      q.instanceMatrix.needsUpdate = true;
    }
    const sel = this.van.selected;
    if (sel && !this.isOff(sel) && !this.need(sel)) {
      const a = this.rings.geometry.attributes.position, L = this.left(sel).slice(0, 64);
      L.forEach((f, i) => { const w = this.world(f); w.p.sub(this.van.root.position).addScaledVector(w.d, .006); a.setXYZ(i, w.p.x, w.p.y, w.p.z); });
      a.needsUpdate = true;
      this.rings.geometry.setDrawRange(0, L.length);
      this.rings.visible = L.length > 0;
    }
    if (this.active == null && this.held) this.carry();
  }
  // Hold the chosen tool at the lower edge of the view
  carry() {
    const o = this.nodes.get('tool_' + this.held);
    if (!o || this.tools[this.held].kind === 'heavy' || this.tools[this.held].kind === 'drain') return;
    const c = this.app.camera, f = this.app.free ?? { w: innerWidth, h: innerHeight };
    c.updateMatrixWorld();
    const n = new V3(f.w * .84 / innerWidth * 2 - 1, 1 - f.h * .90 / innerHeight * 2, .5).unproject(c).sub(c.position).normalize();
    o.position.copy(c.position).addScaledVector(n, .62);
    o.quaternion.copy(c.quaternion).multiply(new Q().setFromEuler(new THREE.Euler(-.9, .35, .5)));
  }
  hold(k) {
    if (this.task) return;
    if (this.held && this.nodes.has('tool_' + this.held)) this.park(this.held);
    this.held = k;
    this.rev++;
    this.place();
    this.app.touch();
    if (k && k !== 'hand') play('hand');
  }

  // ---- pointing at things ---------------------------------------------------------------------------------------------------
  pick(x, y, ray) {
    const cam = this.app.camera, sel = this.van.selected;
    if (sel && !this.task && !this.isOff(sel)) {
      let near = null;
      for (const f of this.left(sel)) {
        const v = this.world(f).p.project(cam);
        if (v.z > 1) continue;
        const d = Math.hypot((v.x + 1) / 2 * innerWidth - x, (1 - v.y) / 2 * innerHeight - y);
        if (d < 20 && (!near || d < near.d)) near = { f, d };
      }
      if (near) { this.doBolt(near.f); return sel; }
    }
    const tools = [];
    this.group.traverse(o => { if (o.isMesh && o.userData.tool && o.visible) tools.push(o); });
    const t = ray.intersectObjects(tools, false)[0];
    const parts = ray.intersectObjects(this.van.meshes.filter(m => { const p = this.van.get(m.userData.id); return p.group.visible && p.state !== 'ghost'; }), false)[0];
    if (t && (!parts || t.distance < parts.distance)) {
      const k = t.object.userData.tool;
      this.hold(this.held === k ? null : k);
      this.app.ui.toast(this.held ? `${this.tools[k].name}. ${this.tools[k].use}.` : 'Back on the wall. The right tool is picked for you again.');
      this.app.ui.draw();
      return k;
    }
    return parts?.object.userData.id ?? null;
  }
}

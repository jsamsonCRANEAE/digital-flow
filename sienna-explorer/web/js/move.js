// Two ways to get around: walk through the shop, or orbit a point.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { B } from './world.js';

const EYE = 1.62, R = .28;
// Solid things in the shop, as x0, x1, y0, y1 in van coordinates
const SOLID = [[-1.25, 3.05, 4.45, 5.3], [-4.0, -2.45, -5.3, -4.55], [3.2, 4.0, -5.3, -4.55], [-.05, 2.65, -5.3, -4.65], [-2.4, -1.0, -5.3, -4.35], [7.6, 8.5, -4.3, -2.9], [7.75, 8.5, .55, 3.1], [6.07, 7.03, -3.5, -1.4], [6.07, 7.03, -.95, 1.15], [-4.6, -2.8, 3.65, 4.55]];
const ROOM = [-5.3, 8.1, -4.95, 4.95];

export class Mover {
  constructor(camera, el, van) {
    Object.assign(this, { camera, el, van, mode: 'walk', keys: new Set(), stick: { x: 0, y: 0 }, yaw: 0, pitch: 0, fly: null, sit: null });
    this.pos = new THREE.Vector3();
    this.orbit = new OrbitControls(camera, el);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: .12, minDistance: .12, maxDistance: 8.5, maxPolarAngle: 2.7, enabled: false, zoomSpeed: .9 });
    this.orbit.addEventListener('change', () => { this.moved = true; });
    const down = new Map();
    el.addEventListener('pointerdown', e => { down.set(e.pointerId, [e.clientX, e.clientY]); this.fly = this.mode === 'walk' ? null : this.fly; });
    addEventListener('pointermove', e => {
      const p = down.get(e.pointerId);
      if (!p || this.off || this.mode !== 'walk') return;
      const k = e.pointerType === 'touch' ? .0052 : .0034;
      this.yaw += (e.clientX - p[0]) * k;
      this.pitch = THREE.MathUtils.clamp(this.pitch + (e.clientY - p[1]) * k, -1.45, 1.45);
      down.set(e.pointerId, [e.clientX, e.clientY]);
      this.moved = true;
    });
    for (const t of ['pointerup', 'pointercancel']) addEventListener(t, e => down.delete(e.pointerId));
    const typing = e => /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && e.target.type !== 'range';
    const K = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', KeyD: 'r', ArrowLeft: 'tl', ArrowRight: 'tr', ShiftLeft: 'run', KeyC: 'duck' };
    addEventListener('keydown', e => { if (typing(e) || e.target.type === 'range' || e.target.closest?.('[role=tablist]') || e.metaKey || e.ctrlKey) return; const k = K[e.code]; if (k && this.mode === 'walk') { this.keys.add(k); e.preventDefault(); } });
    addEventListener('keyup', e => { const k = K[e.code]; if (k) this.keys.delete(k); });
    addEventListener('blur', () => this.keys.clear());
    this.eye = EYE;
  }

  look(from, to) {
    const d = to.clone().sub(from);
    this.yaw = Math.atan2(-d.x, -d.z);
    this.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
  }

  place(from, to) {                                  // jump without animation
    this.fly = null;
    this.camera.position.copy(from);
    this.pos.copy(from);
    this.eye = from.y;
    this.look(from, to);
    this.orbit.target.copy(to);
    this.camera.lookAt(to);
    this.moved = true;
  }

  go(from, to, { orbit = this.mode === 'orbit', sit = null, time = 1.25, still = false } = {}) {
    if (orbit !== (this.mode === 'orbit')) this.setMode(orbit ? 'orbit' : 'walk', true);
    this.sit = sit;
    const dir = new THREE.Vector3();
    this.camera.getWorldDirection(dir);
    const a = this.mode === 'orbit' ? this.orbit.target.clone() : this.camera.position.clone().addScaledVector(dir, 2);
    if (still) { this.place(from, to); return; }
    this.fly = { p0: this.camera.position.clone(), p1: from.clone(), t0: a, t1: to.clone(), t: 0, d: time };
  }

  setMode(m, quiet) {
    if (m === this.mode) return;
    this.mode = m;
    this.orbit.enabled = m === 'orbit';
    if (m === 'orbit') {
      const d = new THREE.Vector3();
      this.camera.getWorldDirection(d);
      this.orbit.target.copy(this.camera.position).addScaledVector(d, 3);
    } else {
      const d = new THREE.Vector3();
      this.camera.getWorldDirection(d);
      this.pos.copy(this.camera.position);
      this.look(this.pos, this.pos.clone().add(d));
      if (!quiet) this.eye = this.camera.position.y;
    }
    this.sit = null;
    this.onMode?.(m);
    this.moved = true;
  }

  // Is this floor point (three.js x, z) blocked, and how low is the ceiling there?
  blocked(x, z) {
    const y = -z, s = this.van.now;
    for (const [a, b, c, d] of SOLID) if (x > a - R && x < b + R && y > c - R && y < d + R) return true;
    const out = Math.min(1, s.explode * 2.5) * 1.7;
    for (const k of [-1, 1]) if (Math.abs(x - 1.45) < .16 + R && Math.abs(y - k * (1.66 + out)) < .16 + R) return true;
    if (s.explode < .25 && s.lift < 1.2 && x > -.98 - R && x < 3.98 + R && Math.abs(y) < .93 + R) return true;
    return false;
  }

  ceiling(x, z) {
    const s = this.van.now;
    return s.explode < .25 && s.lift >= .5 && x > -1.2 && x < 4.2 && Math.abs(z) < 1.05 ? s.lift + .15 : 9;
  }

  underVan() { return this.mode === 'walk' && !this.sit && this.ceiling(this.pos.x, this.pos.z) < 9; }

  stepOut() {                                       // clear the footprint before the van comes down
    const side = this.pos.z > 0 ? 1 : -1;
    const to = new THREE.Vector3(this.pos.x < 1.5 ? -.2 : 3.3, EYE, side * 2.5);
    this.go(to, new THREE.Vector3(1.4, 1, 0), { orbit: false });
  }

  step(dt) {
    const c = this.camera;
    if (this.fly) {
      const f = this.fly;
      f.t = Math.min(1, f.t + dt / f.d);
      const k = f.t < .5 ? 4 * f.t ** 3 : 1 - (-2 * f.t + 2) ** 3 / 2;
      const p = f.p0.clone().lerp(f.p1, k), t = f.t0.clone().lerp(f.t1, k);
      c.position.copy(p);
      c.lookAt(t);
      if (f.t >= 1) this.place(f.p1, f.t1);
      return true;
    }
    if (this.mode === 'orbit') {
      this.moved = false;
      this.orbit.update();
      c.position.x = THREE.MathUtils.clamp(c.position.x, -5.4, 8.2);
      c.position.z = THREE.MathUtils.clamp(c.position.z, -5, 5);
      c.position.y = THREE.MathUtils.clamp(c.position.y, .06, 5.1);
      return this.moved;
    }
    const k = this.keys;
    let f = (k.has('f') ? 1 : 0) - (k.has('b') ? 1 : 0) - this.stick.y, s = (k.has('r') ? 1 : 0) - (k.has('l') ? 1 : 0) + this.stick.x;
    const turn = (k.has('tl') ? 1 : 0) - (k.has('tr') ? 1 : 0);
    this.yaw += turn * dt * 1.7;
    let act = this.moved || !!turn;
    this.moved = false;
    if (f || s) {
      this.sit = null;
      const n = Math.max(1, Math.hypot(f, s)), v = (k.has('run') ? 3.2 : 1.75) * dt / n;
      const dx = (-Math.sin(this.yaw) * f + Math.cos(this.yaw) * s) * v, dz = (-Math.cos(this.yaw) * f - Math.sin(this.yaw) * s) * v;
      const inside = this.blocked(this.pos.x, this.pos.z);     // let someone who started inside a solid walk out
      if (inside || !this.blocked(this.pos.x + dx, this.pos.z)) this.pos.x += dx;
      if (inside || !this.blocked(this.pos.x, this.pos.z + dz)) this.pos.z += dz;
      this.pos.x = THREE.MathUtils.clamp(this.pos.x, ROOM[0], ROOM[1]);
      this.pos.z = THREE.MathUtils.clamp(this.pos.z, ROOM[2], ROOM[3]);
      act = true;
    }
    const want = this.sit ? this.sit + this.van.now.lift : Math.min(k.has('duck') ? .85 : EYE, Math.max(.45, this.ceiling(this.pos.x, this.pos.z) - .16));
    if (Math.abs(want - this.eye) > .002) { this.eye += (want - this.eye) * Math.min(1, dt * 7); act = true; }
    c.position.set(this.pos.x, this.eye, this.pos.z);
    c.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    return act;
  }
}

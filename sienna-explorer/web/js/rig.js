// The rig of the bench: takes parts of the van, or pieces of the engine bench, stands them where they belong and lets a mechanism move them.
// Points and directions are given in van meters (x to the rear, y to the passenger's side, z up), just as the parts were drawn.
import * as THREE from 'three';

const V3 = THREE.Vector3, M4 = THREE.Matrix4, Q = THREE.Quaternion, ONE = new V3(1, 1, 1);
export const at = a => new V3(a[0], a[2], -a[1]);
const back = v => [v.x, -v.z, v.y];
const T = (v, s = 1) => new M4().makeTranslation(v.x * s, v.y * s, v.z * s);
const key = (a, i) => `${a.getX(i)},${a.getY(i)},${a.getZ(i)}`;

// Loose bodies of one part of the van: [{ mesh, geo, mat, c, s }], c and s are middle and size in van meters
export function bodies(part) {
  if (part.bodies) return part.bodies;
  const out = [], v = new V3();
  for (const m of part.meshes) {
    const g = m.geometry, P = g.attributes.position, I = g.index ? g.index.array : Uint32Array.from({ length: P.count }, (_, i) => i), up = new Int32Array(P.count).map((_, i) => i), seen = new Map();
    const top = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
    for (let i = 0; i < P.count; i++) { const k = key(P, i), j = seen.get(k); if (j === undefined) seen.set(k, i); else up[top(i)] = top(j); }
    for (let i = 0; i < I.length; i += 3) { const a = top(I[i]); up[top(I[i + 1])] = a; up[top(I[i + 2])] = a; }
    const sets = new Map(), M = T(part.org).multiply(m.matrix);
    for (let i = 0; i < I.length; i += 3) { const k = top(I[i]); let L = sets.get(k); if (!L) sets.set(k, L = []); L.push(I[i], I[i + 1], I[i + 2]); }
    for (const L of sets.values()) {
      const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
      for (const i of L) back(v.fromBufferAttribute(P, i).applyMatrix4(M)).forEach((x, k) => { if (x < lo[k]) lo[k] = x; if (x > hi[k]) hi[k] = x; });
      out.push({ mesh: m, idx: L, mat: m.material.name || m.userData.tint, tint: m.userData.tint, lo, hi, c: lo.map((x, k) => (x + hi[k]) / 2), s: lo.map((x, k) => hi[k] - x) });
    }
  }
  return part.bodies = out;
}
// One geometry out of some bodies of the same mesh. It shares the points with the van's own model
export function some(list) {
  const g = new THREE.BufferGeometry(), src = list[0].mesh.geometry, n = list.reduce((a, b) => a + b.idx.length, 0), I = new Uint32Array(n);
  for (const [k, a] of Object.entries(src.attributes)) g.setAttribute(k, a);
  let o = 0;
  for (const b of list) { I.set(b.idx, o); o += b.idx.length; }
  g.setIndex(new THREE.BufferAttribute(I, 1));
  return g;
}
// Which body belongs to which row of the piece book: sets b.row and b.n (its place in that row)
export function sort(part, rows) {
  const B = bodies(part);
  if (B.done) return B;
  const want = rows.flatMap((r, row) => r.b.map((w, n) => ({ row, n, m: w.m, c: w.c.map(x => x / 1e4), s: w.s.map(x => x / 1e4) }))), pairs = [];
  const far = (b, w) => b.c.reduce((a, x, k) => a + Math.abs(x - w.c[k]) + .5 * Math.abs(b.s[k] - w.s[k]), 0);
  for (const b of B) for (const w of want) if (b.tint === w.m) pairs.push([far(b, w), b, w]);
  pairs.sort((a, b) => a[0] - b[0]);
  const used = new Set();
  for (const [d, b, w] of pairs) if (b.row === undefined && !used.has(w)) { b.row = w.row; b.n = w.n; b.off = d; used.add(w); }
  for (const b of B) if (b.row === undefined) { const p = pairs.find(q => q[1] === b); b.row = p ? p[2].row : 0; b.n = p ? p[2].n : 0; b.off = p ? p[0] : 9; }
  B.done = true;
  B.lost = want.filter(w => !used.has(w)).length;
  return B;
}

// Something that can be moved. Moves add up in the order they are given, all about fixed places in the van
export class Grip {
  constructor(o, rest = new M4()) { Object.assign(this, { o, rest, m: new M4(), kids: [] }); o.matrixAutoUpdate = false; o.matrix.copy(rest); }
  reset() { this.m.identity(); return this; }
  put() { this.o.matrix.multiplyMatrices(this.m, this.rest); this.o.matrixWorldNeedsUpdate = true; }
  move(v, k = 1) { this.m.premultiply(T(at(v), k)); return this; }
  turn(p, axis, a) { const q = at(p); this.m.premultiply(T(q, -1)).premultiply(new M4().makeRotationAxis(at(axis).normalize(), a)).premultiply(T(q)); return this; }
  // Carry the line from a to b over to the line from c to d
  aim(a, b, c, d) { const A = at(a), C = at(c), q = new Q().setFromUnitVectors(at(b).sub(A).normalize(), at(d).sub(C).normalize()); this.m.premultiply(T(A, -1)).premultiply(new M4().makeRotationFromQuaternion(q)).premultiply(T(C)); return this; }
  // Make it k times as long along a direction, the point p stays
  grow(p, dir, k) {
    const q = at(p), r = new M4().makeRotationFromQuaternion(new Q().setFromUnitVectors(new V3(0, 1, 0), at(dir).normalize())), i = r.clone().invert();
    this.m.premultiply(T(q, -1)).premultiply(i).premultiply(new M4().makeScale(1, k, 1)).premultiply(r).premultiply(T(q));
    return this;
  }
  like(g) { this.m.premultiply(g.m); return this; }
}

const shown = o => { for (; o; o = o.parent) { if (o.userData.top) return true; if (!o.visible) return false; } return true; };
const DOT = new THREE.SphereGeometry(1, 10, 8), HEAD = new THREE.ConeGeometry(1, 2.4, 10);

export class Rig {
  constructor(lab) {
    this.lab = lab;
    this.root = new THREE.Group();
    this.root.matrixAutoUpdate = false;
    this.root.visible = false;
    this.root.userData.top = true;
    lab.scene.add(this.root);
    this.clear();
  }
  clear() {
    for (const o of [...this.root.children]) this.root.remove(o);
    for (const f of this.flows ?? []) f.q.dispose();
    for (const o of this.own ?? []) o.dispose();
    Object.assign(this, { parts: new Map(), all: [], flows: [], own: [], bent: [], mats: new Map(), names: {} });
  }

  // ---- what is on the bench --------------------------------------------------------------------------------------
  // how: solid, ghost (only its outline), glass (you see through it). split: every piece can move alone
  add(id, how = 'solid', split = false) {
    const { lab } = this, part = lab.app.van.get(id);
    if (!part) throw new Error('no part ' + id);
    if (this.parts.has(id)) return this.parts.get(id).grip;
    const g = new THREE.Group(), rec = { id, how, part, grip: new Grip(g), pieces: [], meshes: [] };
    const mesh = (geo, src, into) => {
      const m = new THREE.Mesh(geo, src.userData.base);
      m.matrixAutoUpdate = false;
      m.matrix.copy(T(part.org)).multiply(src.matrix);
      m.userData = { id, base: src.userData.base, tint: src.userData.tint };
      m.frustumCulled = false;
      m.onBeforeRender = (r, s, c, _, mat) => { if (mat === lab.app.look.idMat) { mat.uniforms.id.value = rec.tone; mat.uniformsNeedUpdate = true; } };
      into.add(m);
      rec.meshes.push(m);
      return m;
    };
    rec.tone = (1 + this.parts.size % 300) / 640;
    this.all.push(rec.grip);
    if (!split) for (const m of part.meshes) mesh(m.geometry, m, g);
    else {
      const rows = lab.book?.[id]?.asm ? null : lab.book?.[id]?.p, B = rows ? sort(part, rows) : bodies(part);
      const piece = (list, name) => {
        const o = new THREE.Group(), p = { name, grip: new Grip(o), bodies: [] };
        g.add(o);
        this.all.push(p.grip);
        const single = list.length <= 26;
        for (const L of single ? list.map(b => [b]) : [...new Set(list.map(b => b.mesh))].map(m => list.filter(b => b.mesh === m))) {
          const w = new THREE.Group(), k = new Grip(w), e = some(L);
          this.own.push(e);
          o.add(w);
          mesh(e, L[0].mesh, w);
          this.all.push(k);
          p.bodies.push({ grip: k, c: L[0].c, s: L[0].s, lo: L[0].lo, hi: L[0].hi, mat: L[0].tint, n: L[0].n ?? 0 });
        }
        p.bodies.sort((a, b) => a.n - b.n);
        rec.pieces.push(p);
      };
      if (rows) rows.forEach((r, i) => { const L = B.filter(b => b.row === i); if (L.length) piece(L, r.n); });
      else B.forEach((b, i) => piece([b], String(i)));
    }
    this.root.add(g);
    this.parts.set(id, rec);
    this.dress(rec);
    return rec.grip;
  }
  // A piece of the engine bench, every copy of it a grip of its own
  bench(id, how = 'solid') {
    const { lab } = this, k = 'b:' + id;
    if (this.parts.has(k)) return this.parts.get(k).copies;
    const p = lab.piece.get(id);
    if (!p?.near) throw new Error('piece not loaded: ' + id);
    const rec = { id: k, how, copies: [], meshes: [], tone: (1 + this.parts.size % 300) / 640 };
    p.a.places.forEach(pl => p.at.forEach(m => {
      const o = new THREE.Group(), g = new Grip(o, pl.clone().multiply(m));
      for (const src of p.near) {
        const e = new THREE.Mesh(src.geometry, src.userData.base);
        e.matrixAutoUpdate = false;
        e.matrix.copy(src.userData.rel);
        e.userData = { base: src.userData.base, tint: src.userData.tint };
        e.frustumCulled = false;
        e.onBeforeRender = (r, s, c, _, mat) => { if (mat === lab.app.look.idMat) { mat.uniforms.id.value = rec.tone; mat.uniformsNeedUpdate = true; } };
        o.add(e);
        rec.meshes.push(e);
      }
      this.root.add(o);
      this.all.push(g);
      rec.copies.push(g);
    }));
    this.parts.set(k, rec);
    this.dress(rec);
    return rec.copies;
  }
  // The grip of a part, of a named piece of it, or of one body of that piece
  p(id, name, body) {
    const r = this.parts.get(id);
    if (!r) throw new Error('not on the bench: ' + id);
    if (name === undefined) return r.grip;
    const p = typeof name === 'number' ? r.pieces[name] : r.pieces.find(q => q.name === name);
    if (!p) throw new Error(`${id} has no piece "${name}"`);
    if (body === undefined) return p.grip;
    if (!p.bodies[body]) throw new Error(`${id}, ${name}: no body ${body}`);
    return p.bodies[body].grip;
  }
  // All bodies of a part (or of a piece) that a test picks out by middle, size and finish
  find(id, test, name) { const r = this.parts.get(id); return r.pieces.filter(p => name === undefined || p.name === name).flatMap(p => p.bodies).filter(b => test(b.c, b.s, b.mat, b)); }
  box(id) {
    const q = this.lab.app.van.get(id), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], v = new V3();
    for (const m of q.meshes) { m.geometry.boundingBox ?? m.geometry.computeBoundingBox(); const b = m.geometry.boundingBox, M = T(q.org).multiply(m.matrix); for (let i = 0; i < 8; i++) back(v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(M)).forEach((x, k) => { lo[k] = Math.min(lo[k], x); hi[k] = Math.max(hi[k], x); }); }
    return { lo, hi, c: lo.map((x, k) => (x + hi[k]) / 2) };
  }

  // ---- looks --------------------------------------------------------------------------------------------------------
  dress(r) {
    const { lab } = this, van = lab.app.van;
    for (const m of r.meshes) {
      const b = m.userData.base, clear = b.transparent && b.opacity < .6;
      m.material = r.how === 'ghost' ? lab.ghost : r.how === 'glass' ? this.glass(b) : r.hot && !clear ? van.hotMat(b, true) : b;
      m.castShadow = m.receiveShadow = r.how === 'solid' && !clear;
      m.userData.clear = r.how !== 'solid' || m.material.transparent;
      m.renderOrder = r.how === 'ghost' ? 5 : r.how === 'glass' ? 4 : 0;
    }
  }
  glass(b) {
    const k = 'glass' + b.uuid;
    if (!this.mats.has(k)) { const m = new THREE.MeshStandardMaterial({ color: b.color, roughness: .35, metalness: 0, transparent: true, opacity: .24, depthWrite: false }); this.mats.set(k, m); this.own.push(m); }
    return this.mats.get(k);
  }
  look(id, how) { const r = this.parts.get(id); if (r && r.how !== how) { r.how = how; this.dress(r); } }
  mark(ids) { for (const r of this.parts.values()) { const h = ids.includes(r.id); if (!!r.hot !== h) { r.hot = h; this.dress(r); } } }
  // Let a thing glow: hot metal, a lamp, a pressed line. k from 0 to 1
  glow(g, color, k) {
    g.o.traverse(m => {
      if (!m.isMesh) return;
      let e = m.userData.glow;
      if (!e) {
        if (k <= 0) return;
        e = m.userData.glow = m.userData.base.clone();
        e.onBeforeCompile = m.userData.base.onBeforeCompile;
        e.customProgramCacheKey = m.userData.base.customProgramCacheKey;
        e.emissive = new THREE.Color();
        this.own.push(e);
      }
      e.emissive.set(color).multiplyScalar(k);
      const r = this.parts.get(m.userData.id);
      m.material = k > .002 ? e : r?.how === 'glass' ? this.glass(m.userData.base) : m.userData.base;
    });
  }
  // Points along a path that move with what flows there. color and speed can change at any time
  flow(name, path, { color = '#4db3ff', size = .006, gap = .055, arrow = false, fade = .06 } = {}) {
    if (this.names[name]) return this.names[name];
    const P = path.map(at), len = [0];
    for (let i = 1; i < P.length; i++) len.push(len[i - 1] + P[i].distanceTo(P[i - 1]));
    const L = len.at(-1), n = Math.max(2, Math.ceil(L / gap)), q = new THREE.InstancedMesh(arrow ? HEAD : DOT, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: .95, depthTest: false, depthWrite: false, toneMapped: false }), n);
    q.frustumCulled = false;
    q.renderOrder = 12;
    q.userData.clear = q.userData.stage = true;
    this.root.add(q);
    const f = { q, P, len, L, n, size, arrow, fade, at: 0, speed: 0, on: true, color: c => q.material.color.set(c) };
    this.flows.push(f);
    this.own.push(q.material);
    return this.names[name] = f;
  }
  // Something of your own: a beam, a spark, a bag
  extra(name, make) { if (!this.names[name]) { const o = make(); o.userData.clear = o.userData.stage = true; const g = this.names[name] = new Grip(o, new M4()); this.root.add(o); this.all.push(g); if (o.geometry) this.own.push(o.geometry, o.material); } return this.names[name]; }
  // A ring about an axis, a ball: steel when it has a color of its own, else light
  torus(c, R, w, axis = [1, 0, 0], steel) {
    const g = new THREE.TorusGeometry(R, w, 10, 40).applyMatrix4(new M4().makeRotationFromQuaternion(new Q().setFromUnitVectors(new V3(0, 0, 1), at(axis).normalize()))).translate(...at(c).toArray());
    return new THREE.Mesh(g, steel ? new THREE.MeshStandardMaterial({ color: steel, metalness: .8, roughness: .35 }) : new THREE.MeshBasicMaterial({ color: '#8fd0ff', transparent: true, opacity: .5, depthWrite: false, toneMapped: false }));
  }
  pipe(R) { return new THREE.Mesh(new THREE.CylinderGeometry(R, R, 1, 28), new THREE.MeshBasicMaterial({ transparent: true, opacity: .5, depthWrite: false, toneMapped: false })); }
  slab(k) { return new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: '#e0a030', transparent: true, opacity: .45, depthWrite: false, roughness: .2 })); }
  // Crank, pistons, rods, camshafts and belt pulleys of the van stand where they are at an angle of the crankshaft
  engine(id, th) { const van = this.lab.app.van, p = van.get(id), pos = p.org.clone(), q = new Q(), keep = van.theta; van.theta = th; van.animate(p, p.tag, pos, q, new V3(0, 0, -1)); van.theta = keep; this.parts.get(id).grip.m.premultiply(T(p.org, -1)).premultiply(new M4().makeRotationFromQuaternion(q)).premultiply(T(pos)); }
  // All corners of a bench piece where it stands
  camPoints(id) { const g = this.parts.get('b:' + id).copies[0], out = [], v = new V3(); for (const m of g.o.children) { const P = m.geometry.attributes.position, M = g.rest.clone().multiply(m.matrix), seen = new Set(); for (let i = 0; i < P.count; i++) { const k = key(P, i); if (seen.has(k)) continue; seen.add(k); out.push(back(v.fromBufferAttribute(P, i).applyMatrix4(M))); } } return out; }
  ball(R, color) { return new THREE.Mesh(new THREE.SphereGeometry(R, 32, 22), new THREE.MeshStandardMaterial({ color, roughness: .9, transparent: true, opacity: .93 })); }
  beam(name, from, dir, len, wide, color) {
    return this.extra(name, () => {
      const g = new THREE.ConeGeometry(wide, len, 28, 1, true), m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false }));
      g.translate(0, -len / 2, 0);
      g.applyMatrix4(new M4().makeRotationFromQuaternion(new Q().setFromUnitVectors(new V3(0, -1, 0), at(dir).normalize())));
      g.translate(...at(from).toArray());
      m.renderOrder = 11;
      return m;
    });
  }
  // Bend a part: f gets a point of it in van meters and returns where it goes
  bend(id, f) {
    const r = this.parts.get(id), v = new V3();
    for (const m of r.meshes) {
      if (!m.userData.rest) {
        const P = m.geometry.attributes.position, a = new Float32Array(P.count * 3), g = new THREE.BufferGeometry();
        for (let i = 0; i < P.count; i++) v.fromBufferAttribute(P, i).applyMatrix4(m.matrix).toArray(a, i * 3);
        for (const [k, x] of Object.entries(m.geometry.attributes)) if (k !== 'position') g.setAttribute(k, x);
        g.setIndex(m.geometry.index);
        g.setAttribute('position', new THREE.BufferAttribute(a.slice(), 3));
        const N = m.geometry.attributes.normal, b = new Float32Array(N.count * 3), nm = new THREE.Matrix3().getNormalMatrix(m.matrix);
        for (let i = 0; i < N.count; i++) v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize().toArray(b, i * 3);
        g.setAttribute('normal', new THREE.BufferAttribute(b, 3));
        m.geometry = g;
        m.matrix.identity();
        m.userData.rest = a;
        this.own.push(g);
      }
      const a = m.userData.rest, P = m.geometry.attributes.position;
      for (let i = 0; i < P.count; i++) { const q = f([a[i * 3], -a[i * 3 + 2], a[i * 3 + 1]]); P.setXYZ(i, q[0], q[2], -q[1]); }
      P.needsUpdate = true;
    }
  }

  // ---- every picture -----------------------------------------------------------------------------------------------
  start() { for (const g of this.all) g.reset(); }
  end(dt) {
    for (const g of this.all) g.put();
    const M = new M4(), v = new V3(), d = new V3(), q = new Q(), s = new V3(), Y = new V3(0, 1, 0);
    for (const f of this.flows) {
      f.q.visible = f.on;
      if (!f.on) continue;
      f.at = ((f.at + f.speed * dt) % f.L + f.L) % f.L;
      const step = f.L / f.n;
      for (let i = 0; i < f.n; i++) {
        const x = (f.at + i * step) % f.L;
        let j = 1;
        while (j < f.len.length - 1 && f.len[j] < x) j++;
        const u = (x - f.len[j - 1]) / (f.len[j] - f.len[j - 1] || 1), k = Math.min(1, x / f.fade, (f.L - x) / f.fade) * f.size;
        v.copy(f.P[j - 1]).lerp(f.P[j], u);
        if (f.arrow) q.setFromUnitVectors(Y, d.copy(f.P[j]).sub(f.P[j - 1]).normalize().multiplyScalar(f.speed < 0 ? -1 : 1));
        f.q.setMatrixAt(i, M.compose(v, q, s.setScalar(Math.max(1e-6, k))));
      }
      f.q.instanceMatrix.needsUpdate = true;
    }
    this.root.updateMatrixWorld(true);
  }
  // Size of what is shown solid, in the space of the bench
  bounds() {
    const b = new THREE.Box3(), M = new M4();
    this.root.updateMatrixWorld(true);
    const inv = this.root.matrixWorld.clone().invert();
    for (const r of this.parts.values()) if (r.how !== 'ghost') for (const m of r.meshes) {
      if (!shown(m)) continue;
      m.geometry.boundingBox ?? m.geometry.computeBoundingBox();
      if (m.geometry.index && m.geometry.index.count < m.geometry.attributes.position.count * .5) { this.tight(m); }
      b.union((m.userData.tight ?? m.geometry.boundingBox).clone().applyMatrix4(M.multiplyMatrices(inv, m.matrixWorld)));
    }
    return b;
  }
  tight(m) { if (m.userData.tight) return; const b = m.userData.tight = new THREE.Box3(), v = new V3(), P = m.geometry.attributes.position, I = m.geometry.index.array; for (const i of I) b.expandByPoint(v.fromBufferAttribute(P, i)); }
}

import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { build, lamps, MAT_TEXELS, oct, OVERLAY, pack, PAGE, survey, table, WIDE } from '../src/rt/gather';
import { LIGHTS } from '../src/rt/light';
import { chances, lookHash, placeHash, share, Watch } from '../src/rt/tracer';

const M = (o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial(o), box = (m = M()) => new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), m);
/** Nearest hit by walking the packed tree, the way the shader does. */
function shoot(g: ReturnType<typeof build>, o: number[], d: number[]) {
  let best = Infinity, tri = -1, deep = 0; const st = [0], N = g.nodes, P = g.pos;
  while (st.length) {
    deep = Math.max(deep, st.length); const n = st.pop()! * 8; let a = 0, b = best; for (let k = 0; k < 3; k++) { const i = 1 / (d[k] || 1e-9), x = (N[n + k] - o[k]) * i, y = (N[n + 4 + k] - o[k]) * i; a = Math.max(a, Math.min(x, y)); b = Math.min(b, Math.max(x, y)); } if (a > b) continue;
    if (N[n + 3] >= 0) { st.push(n / 8 + 1, n / 8 + N[n + 7]); continue; }
    for (let k = N[n + 7]; k < N[n + 7] - N[n + 3]; k++) { const v = [0, 4, 8].map(q => new THREE.Vector3(P[k * 12 + q], P[k * 12 + q + 1], P[k * 12 + q + 2])), hit = new THREE.Ray(new THREE.Vector3(...o), new THREE.Vector3(...d)).intersectTriangle(v[0], v[1], v[2], false, new THREE.Vector3()); if (hit) { const t = hit.distanceTo(new THREE.Vector3(...o)); if (t < best) { best = t; tri = k; } } }
  }
  return { t: best, tri, deep };
}

describe('gathering the scene for ray tracing', () => {
  it('takes what is on show and leaves out hidden things, pick targets and overlays', () => {
    const s = new THREE.Scene(), hid = box(), pick = box(new THREE.MeshBasicMaterial({ visible: false }) as never), halo = box(new THREE.MeshBasicMaterial({ depthTest: false }) as never), over = box(), tag = new THREE.Sprite(); hid.visible = false; over.layers.enable(OVERLAY); s.add(box(), hid, pick, halo, over, tag); expect(survey(s).solids).toHaveLength(1);
  });
  it('lists instances one by one, each with its own colour, and drops the ones scaled to nothing', () => {
    const q = new THREE.InstancedMesh(new THREE.BoxGeometry(), M(), 3), m = new THREE.Matrix4(); q.setMatrixAt(0, m.makeTranslation(1, 0, 0)); q.setMatrixAt(1, m.makeTranslation(2, 0, 0)); q.setMatrixAt(2, m.makeScale(0, 0, 0)); ['#f00', '#0f0', '#00f'].forEach((c, i) => q.setColorAt(i, new THREE.Color(c))); const s = new THREE.Scene(); s.add(q); const r = survey(s); expect(r.solids).toHaveLength(2); expect(r.src).toHaveLength(2); expect(r.solids[1].at.elements[12]).toBeCloseTo(2);
  });
  it('hits the same surface at the same distance as three.js does', () => {
    const s = new THREE.Scene(), at: THREE.Mesh[] = []; for (let i = 0; i < 40; i++) { const b = new THREE.Mesh(i % 2 ? new THREE.SphereGeometry(0.5, 12, 8) : new THREE.BoxGeometry(1, 1, 1), M({ side: THREE.DoubleSide })); b.position.set((i * 7) % 11 - 5, (i * 5) % 9 - 4, (i * 3) % 7 - 3); b.rotation.set(i, i * 2, 0); if (i === 3) b.scale.x = -1; at.push(b); s.add(b); }
    const { solids } = survey(s), g = build(solids), ray = new THREE.Raycaster(); let hits = 0, deep = 0; for (let i = 0; i < 300; i++) { const o = [Math.sin(i) * 9, Math.cos(i * 1.7) * 9, 9], d = new THREE.Vector3(Math.sin(i * 3.1) * 4 - o[0], Math.cos(i * 2.3) * 3 - o[1], -o[2]).normalize(); ray.set(new THREE.Vector3(...(o as [number, number, number])), d); const t = ray.intersectObjects(at)[0], r = shoot(g, o, d.toArray()); deep = Math.max(deep, r.deep); if (t) { hits++; expect(r.t).toBeCloseTo(t.distance, 3); expect(solids[g.mat[r.tri]].o.material).toBe((t.object as THREE.Mesh).material); } else expect(r.t).toBe(Infinity); } expect(hits).toBeGreaterThan(80); expect(deep).toBeLessThanOrEqual(g.depth + 1);
  });
  it('fills whole texture rows', () => { const s = new THREE.Scene(); s.add(box()); const g = build(survey(s).solids); for (const a of [g.pos, g.nuv, g.nodes]) expect(a.length % (WIDE * 4)).toBe(0); expect(g.tris).toBe(12); });
  it('packs directions without losing them', () => { for (const v of [[1, 0, 0], [0, 0, -1], [-0.3, 0.5, -0.8], [0.6, -0.6, 0.5]]) { const n = new THREE.Vector3(...(v as [number, number, number])).normalize(), [a, b] = oct(n.x, n.y, n.z), q = new THREE.Vector3(a, b, 1 - Math.abs(a) - Math.abs(b)), t = Math.max(-q.z, 0); q.x += q.x >= 0 ? -t : t; q.y += q.y >= 0 ? -t : t; expect(q.normalize().distanceTo(n)).toBeLessThan(1e-6); } });
  it('packs label pictures without any overlap', () => { const z = Array.from({ length: 90 }, (_, i) => [40 + (i * 97) % 700, 20 + (i * 53) % 500] as [number, number]), { spots, pages } = pack(z); expect(pages).toBeGreaterThan(1); spots.forEach((a, i) => { expect(a.x + a.w).toBeLessThan(PAGE); expect(a.y + a.h).toBeLessThan(PAGE); for (const b of spots.slice(i + 1)) expect(a.page !== b.page || a.x + a.w < b.x || b.x + b.w < a.x || a.y + a.h < b.y || b.y + b.h < a.y).toBe(true); }); });
});

describe('light and materials', () => {
  it('treats clear covers as glass, printed film as part see-through, and plain colour as ink unless it is lit', () => {
    const film = M({ transparent: true, opacity: 0.9, roughness: 0.6 }), sign = new THREE.MeshBasicMaterial({ color: '#0a0' }) as never as THREE.MeshStandardMaterial; sign.userData.lit = 2; const ink = new THREE.MeshBasicMaterial({ color: '#0a0' }) as never as THREE.MeshStandardMaterial;
    const { data, lum } = table([M({ transparent: true, opacity: 0.3, roughness: 0.1 }), film, M(), sign, ink].map(m => ({ m, key: m.uuid })), new Map()), kind = (i: number) => data[i * MAT_TEXELS * 4 + 11]; expect([0, 1, 2].map(kind)).toEqual([2, 1, 0]); expect(lum[3]).toBeGreaterThan(0.3); expect(lum[4]).toBe(0);
  });
  it('picks lamps in proportion to the light they give', () => {
    const s = new THREE.Scene(), a = box(M({ emissive: '#fff', emissiveIntensity: 1 })), b = box(M({ emissive: '#fff', emissiveIntensity: 3 })); b.position.x = 3; s.add(a, b, box()); const v = survey(s), g = build(v.solids), l = lamps(g, table(v.src, new Map()).lum); expect(l.count).toBe(24); expect(l.total).toBeCloseTo(24, 3); let p = 0, big = 0; for (let i = 0; i < 24; i++) { const c = l.data[i * 4 + 1]; if (g.pos[l.data[i * 4] * 12] > 2) big += c - p; p = c; } expect(p).toBeCloseTo(1, 5); expect(big).toBeCloseTo(0.75, 4);
  });
  it('charts the surroundings so chances add to one and none is zero', () => { const l = new Float32Array(2048); l[100] = 50; l[2000] = 5; const d = chances(l); let s = 0; for (let i = 0; i < 2048; i++) { expect(d[i * 4 + 1]).toBeGreaterThan(0); s += d[i * 4 + 1]; } expect(s).toBeCloseTo(1, 4); expect(d[2047 * 4]).toBe(1); expect(d[100 * 4 + 1] / d[2000 * 4 + 1]).toBeCloseTo(10, 0); });
  it('uses the real width of the sun', () => { expect(LIGHTS.day.size).toBeCloseTo(0.533 / 2, 2); });
});

describe('when to start the picture again', () => {
  const run = (w: Watch, ...f: Record<string, number>[]) => f.map(x => w.check(Object.entries(x)));
  it('waits for a lever to finish moving, and ignores a motor that never stops', () => { const w = new Watch(); expect(run(w, { lever: 1, motor: 1 }, { lever: 1, motor: 2 }, { lever: 2, motor: 3 }, { lever: 3, motor: 4 }, { lever: 3, motor: 5 }, { lever: 3, motor: 6 })).toEqual([false, false, false, false, true, false]); });
  it('sees parts come and go', () => { expect(run(new Watch(), { a: 1 }, { a: 1, b: 1 }, { a: 1, b: 1 }, { b: 1 })).toEqual([false, true, false, true]); });
  it('tells apart small moves and small changes of colour', () => { const a = new THREE.Matrix4(), b = new THREE.Matrix4().makeTranslation(0.001, 0, 0); expect(placeHash(a.elements)).not.toBe(placeHash(b.elements)); const m = M({ emissive: '#0f0', emissiveIntensity: 0 }), h = lookHash(m); m.emissiveIntensity = 1; expect(lookHash(m)).not.toBe(h); });
  it('does a fair share of work on fast and slow machines', () => { let r = 24; for (let i = 0; i < 30; i++) r = share(r, 4, 17, 800); expect(r).toBe(3200); r = 800; for (let i = 0; i < 30; i++) r = share(r, 900, 300, 800); expect(r).toBe(20); expect(share(100, 400, 300, 800)).toBeGreaterThan(100); });
});

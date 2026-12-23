import { candela, type Photo } from './ies';

/** Works out the light arriving anywhere in a room: straight from the lamps, with shadows, and bounced between every surface.
 *  Metres and lux. x runs right along the back wall, y toward the front, z up. */
export interface Block { x0: number; y0: number; z0: number; x1: number; y1: number; z1: number; rho: number }
/** `turn` is degrees clockwise on the plan; at 0 the lamp's length runs along x. `gain` scales its light. */
export interface Lamp { p: Photo; x: number; y: number; z: number; turn: number; gain: number }
export interface RoomIn { w: number; d: number; h: number; ceil: number; wall: number; floor: number; blocks: Block[]; lamps: Lamp[] }
type V = [number, number, number];
/** A flat square of surface: corner, two edges, the way it faces, and how much light it sends back. */
interface Patch { c: V; e: V; f: V; n: V; a: number; rho: number }
const RAD = Math.PI / 180, EPS = 1e-3;

export class RoomLight {
  readonly patches: Patch[] = []; /** Light landing on each patch, lux. */ E = new Float64Array(0); /** Worst gap in the sum of what a patch can see, before it is evened out. A closed room should give 0. */ gap = 0; passes = 0;
  private bx: Float64Array; private cells: { lamp: Lamp; cs: number; sn: number }[];
  constructor(readonly room: RoomIn, readonly step = 0) {
    this.bx = new Float64Array(room.blocks.length * 6); room.blocks.forEach((b, i) => this.bx.set([b.x0, b.y0, b.z0, b.x1, b.y1, b.z1], i * 6)); this.cells = room.lamps.map(l => ({ lamp: l, cs: Math.cos(l.turn * RAD), sn: Math.sin(l.turn * RAD) }));
    // Squares of about a third of a metre, which is fine enough under a shelf. Large rooms get larger ones, to stay quick.
    let s = step || 0.35; for (;;) { this.cut(s); if (step || this.patches.length <= 1500) break; s *= 1.12; this.patches.length = 0; }
  }
  /** Is anything in the way between two points? */
  blocked(ax: number, ay: number, az: number, x: number, y: number, z: number) {
    const b = this.bx, ix = 1 / (x - ax || 1e-12), iy = 1 / (y - ay || 1e-12), iz = 1 / (z - az || 1e-12);
    for (let i = 0; i < b.length; i += 6) { let lo = 1e-6, hi = 1 - 1e-6, p = (b[i] - ax) * ix, q = (b[i + 3] - ax) * ix; if (p < q) { if (p > lo) lo = p; if (q < hi) hi = q; } else { if (q > lo) lo = q; if (p < hi) hi = p; } if (lo > hi) continue; p = (b[i + 1] - ay) * iy; q = (b[i + 4] - ay) * iy; if (p < q) { if (p > lo) lo = p; if (q < hi) hi = q; } else { if (q > lo) lo = q; if (p < hi) hi = p; } if (lo > hi) continue; p = (b[i + 2] - az) * iz; q = (b[i + 5] - az) * iz; if (p < q) { if (p > lo) lo = p; if (q < hi) hi = q; } else { if (q > lo) lo = q; if (p < hi) hi = p; } if (lo < hi) return true; }
    return false;
  }
  /** Is this point within a machine? */
  solid(x: number, y: number, z: number) { return this.inside(x, y, z); }
  private inside(x: number, y: number, z: number) { const b = this.bx; for (let i = 0; i < b.length; i += 6) if (x > b[i] && x < b[i + 3] && y > b[i + 1] && y < b[i + 4] && z > b[i + 2] && z < b[i + 5]) return true; return false; }
  private cut(s: number) {
    const { w, d, h, ceil, wall, floor, blocks } = this.room;
    const face = (c: V, e: V, f: V, n: V, rho: number) => { const L = Math.hypot(...e), M = Math.hypot(...f), a = Math.max(1, Math.round(L / s)), b = Math.max(1, Math.round(M / s)); for (let i = 0; i < a; i++) for (let j = 0; j < b; j++) { const q: Patch = { c: [0, 1, 2].map(k => c[k] + (e[k] * i) / a + (f[k] * j) / b) as V, e: e.map(x => x / a) as V, f: f.map(x => x / b) as V, n, a: (L * M) / a / b, rho }, m = this.mid(q); if (m[0] > 0 && m[0] < w && m[1] > 0 && m[1] < d && m[2] > 0 && m[2] < h && !this.inside(...m)) this.patches.push(q); } };
    face([0, 0, 0], [w, 0, 0], [0, d, 0], [0, 0, 1], floor); face([0, 0, h], [w, 0, 0], [0, d, 0], [0, 0, -1], ceil); face([0, 0, 0], [w, 0, 0], [0, 0, h], [0, 1, 0], wall); face([0, d, 0], [w, 0, 0], [0, 0, h], [0, -1, 0], wall); face([0, 0, 0], [0, d, 0], [0, 0, h], [1, 0, 0], wall); face([w, 0, 0], [0, d, 0], [0, 0, h], [-1, 0, 0], wall);
    for (const b of blocks) { const X = b.x1 - b.x0, Y = b.y1 - b.y0, Z = b.z1 - b.z0, r = b.rho; face([b.x0, b.y0, b.z1], [X, 0, 0], [0, Y, 0], [0, 0, 1], r); face([b.x0, b.y0, b.z0], [X, 0, 0], [0, Y, 0], [0, 0, -1], r); face([b.x0, b.y0, b.z0], [X, 0, 0], [0, 0, Z], [0, -1, 0], r); face([b.x0, b.y1, b.z0], [X, 0, 0], [0, 0, Z], [0, 1, 0], r); face([b.x0, b.y0, b.z0], [0, Y, 0], [0, 0, Z], [-1, 0, 0], r); face([b.x1, b.y0, b.z0], [0, Y, 0], [0, 0, Z], [1, 0, 0], r); }
  }
  private mid(p: Patch): V { return [p.c[0] + (p.e[0] + p.f[0]) / 2 + p.n[0] * EPS, p.c[1] + (p.e[1] + p.f[1]) / 2 + p.n[1] * EPS, p.c[2] + (p.e[2] + p.f[2]) / 2 + p.n[2] * EPS]; }
  /** Straight from the lamps. A lamp is cut into pieces no wider than a quarter of the distance, since makers measure it from far away. */
  direct(x: number, y: number, z: number, n: V, only = -1) {
    let E = 0; for (let q = 0; q < this.cells.length; q++) {
      if (only >= 0 && q !== only) continue; const { lamp: L, cs, sn } = this.cells[q], [across, along] = L.p.open, R = Math.hypot(L.x - x, L.y - y, L.z - z), near = Math.max(0.05, R - Math.hypot(across, along) / 2) / 4, na = Math.max(1, Math.min(48, Math.ceil(along / near))), nb = Math.max(1, Math.min(48, Math.ceil(across / near))); let I = 0;
      if ((L.x - x) * n[0] + (L.y - y) * n[1] + (L.z - z) * n[2] + (across + along) / 2 <= 0) continue;
      for (let i = 0; i < na; i++) for (let j = 0; j < nb; j++) { const u = ((i + 0.5) / na - 0.5) * along, v = ((j + 0.5) / nb - 0.5) * across, lx = L.x + u * cs - v * sn, ly = L.y + u * sn + v * cs, dx = lx - x, dy = ly - y, dz = L.z - z, r2 = dx * dx + dy * dy + dz * dz, r = Math.sqrt(r2), c = (dx * n[0] + dy * n[1] + dz * n[2]) / r; if (c <= 0) continue; const th = Math.acos(Math.max(-1, Math.min(1, dz / r))) / RAD, px = -dx * cs - dy * sn, py = -(dx * sn - dy * cs), cd = candela(L.p, th, Math.atan2(-py, px) / RAD); if (cd > 0 && !this.blocked(x, y, z, lx, ly, L.z)) I += (cd * c) / r2; }
      E += (I / na / nb) * L.gain;
    } return E;
  }
  /** Share of everything a point can see that one patch fills, counting only the part in front of it (Lambert's formula). */
  private form(x: number, y: number, z: number, n: V, p: Patch) {
    const mx = p.c[0] + (p.e[0] + p.f[0]) / 2 - x, my = p.c[1] + (p.e[1] + p.f[1]) / 2 - y, mz = p.c[2] + (p.e[2] + p.f[2]) / 2 - z, back = mx * p.n[0] + my * p.n[1] + mz * p.n[2]; if (back >= 0) return 0; const r2 = mx * mx + my * my + mz * mz, ahead = mx * n[0] + my * n[1] + mz * n[2];
    if (r2 > 30 * p.a && ahead > 0.25 * Math.sqrt(r2)) return (ahead * -back * p.a) / (Math.PI * r2 * r2);
    const q: V[] = [], s: V[] = [[0, 0, 0], p.e, [p.e[0] + p.f[0], p.e[1] + p.f[1], p.e[2] + p.f[2]], p.f].map(o => [p.c[0] + o[0] - x, p.c[1] + o[1] - y, p.c[2] + o[2] - z]) as V[], up = s.map(v => v[0] * n[0] + v[1] * n[1] + v[2] * n[2]);
    for (let i = 0; i < 4; i++) { const j = (i + 1) & 3; if (up[i] >= 0) q.push(s[i]); if (up[i] > 0 !== up[j] > 0 && up[i] !== up[j]) { const t = up[i] / (up[i] - up[j]); if (t > 0 && t < 1) q.push([s[i][0] + (s[j][0] - s[i][0]) * t, s[i][1] + (s[j][1] - s[i][1]) * t, s[i][2] + (s[j][2] - s[i][2]) * t]); } } if (q.length < 3) return 0;
    let F = 0; for (let i = 0; i < q.length; i++) { const a = q[i], b = q[(i + 1) % q.length], cx = a[1] * b[2] - a[2] * b[1], cy = a[2] * b[0] - a[0] * b[2], cz = a[0] * b[1] - a[1] * b[0], l = Math.hypot(cx, cy, cz); if (l < 1e-12) continue; F += (Math.atan2(l, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) * (cx * n[0] + cy * n[1] + cz * n[2])) / l; } return Math.abs(F) / (2 * Math.PI);
  }
  /** How much of a patch a point can see past the furniture, 0 to 1. */
  private sees(x: number, y: number, z: number, p: Patch, fine: boolean) { const { c, e, f, n } = p; if (!fine) return this.blocked(x, y, z, c[0] + (e[0] + f[0]) / 2 + n[0] * EPS, c[1] + (e[1] + f[1]) / 2 + n[1] * EPS, c[2] + (e[2] + f[2]) / 2 + n[2] * EPS) ? 0 : 1; let k = 0; for (const u of [1 / 6, 0.5, 5 / 6]) for (const v of [1 / 6, 0.5, 5 / 6]) if (!this.blocked(x, y, z, c[0] + e[0] * u + f[0] * v + n[0] * EPS, c[1] + e[1] * u + f[1] * v + n[1] * EPS, c[2] + e[2] * u + f[2] * v + n[2] * EPS)) k++; return k / 9; }
  private row(x: number, y: number, z: number, n: V, out: Float32Array | Float64Array, at: number) { let sum = 0; const P = this.patches; for (let j = 0; j < P.length; j++) { const p = P[j], F = this.form(x, y, z, n, p); if (F <= 1e-9) { out[at + j] = 0; continue; } const g = F * this.sees(x, y, z, p, F > 0.004); out[at + j] = g; sum += g; } return sum; }
  /** Follows the light round the room until it settles. Hands back now and then so a page stays responsive. */
  *solve(): Generator<number, void> {
    const P = this.patches, N = P.length, D = new Float64Array(N), F = new Float32Array(N * N); let t = 0, closes = 0;
    for (let i = 0; i < N; i++) { const p = P[i], m = this.mid(p); const near = Math.min(...this.cells.map(({ lamp: l }) => Math.hypot(l.x - m[0], l.y - m[1], l.z - m[2]))), g = Math.max(2, Math.min(6, Math.ceil((4 * Math.sqrt(p.a)) / Math.max(0.05, near)))); for (let a = 0; a < g; a++) for (let b = 0; b < g; b++) { const u = (a + 0.5) / g, v = (b + 0.5) / g; D[i] += this.direct(p.c[0] + p.e[0] * u + p.f[0] * v + p.n[0] * EPS, p.c[1] + p.e[1] * u + p.f[1] * v + p.n[1] * EPS, p.c[2] + p.e[2] * u + p.f[2] * v + p.n[2] * EPS, p.n) / g / g; } const s = this.row(...m, p.n, F, i * N); if (s > 0.05) { closes += Math.abs(s - 1) * p.a; t += p.a; for (let j = 0; j < N; j++) F[i * N + j] /= s; } if (i % 24 === 23) yield i / N; }
    this.gap = t ? closes / t : 0; let E = D.slice(), top = 0; for (const v of D) top = Math.max(top, v); for (this.passes = 0; this.passes < 200; this.passes++) { let move = 0; const B = E.map((e, j) => e * P[j].rho), G = new Float64Array(N); for (let i = 0; i < N; i++) { let s = 0; for (let j = 0, k = i * N; j < N; j++) s += F[k + j] * B[j]; G[i] = D[i] + s; move = Math.max(move, Math.abs(G[i] - E[i])); } E = G; if (move <= top * 1e-5) break; if (this.passes % 8 === 7) yield 1; } this.E = E;
  }
  run() { for (const _ of this.solve()) void _; return this; }
  private buf = new Float64Array(0);
  /** Bounced light at a point, once solved. */
  bounced(x: number, y: number, z: number, n: V) { const P = this.patches; if (this.buf.length !== P.length) this.buf = new Float64Array(P.length); const s = this.row(x, y, z, n, this.buf, 0); if (s < 0.02) return 0; let E = 0; for (let j = 0; j < P.length; j++) if (this.buf[j]) E += this.buf[j] * this.E[j] * P[j].rho; return E / s; }
  at(x: number, y: number, z: number, n: V = [0, 0, 1]) { const direct = this.direct(x, y, z, n), bounced = this.bounced(x, y, z, n); return { direct, bounced, all: direct + bounced }; }
}

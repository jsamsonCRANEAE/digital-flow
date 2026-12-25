import type { Door, LabDev, LabProject, Rot } from './types';
import { eq } from './catalog';

/** Axis-aligned rectangle on the floor, m. */
export interface Rect { x0: number; y0: number; x1: number; y1: number }
export const turn = (rot: Rot, x: number, y: number): [number, number] => (rot === 0 ? [x, y] : rot === 90 ? [-y, x] : rot === 180 ? [-x, -y] : [y, -x]);
export const box = (d: LabDev, l: number, r: number, b: number, f: number): Rect => { const [w, dp] = eq(d).size, p = turn(d.rot, -w / 2 - l, -dp / 2 - b), q = turn(d.rot, w / 2 + r, dp / 2 + f); return { x0: d.x + Math.min(p[0], q[0]), x1: d.x + Math.max(p[0], q[0]), y0: d.y + Math.min(p[1], q[1]), y1: d.y + Math.max(p[1], q[1]) }; };
export const foot = (d: LabDev) => box(d, 0, 0, 0, 0);
export const keep = (d: LabDev) => { const c = eq(d).clear; return box(d, c.l, c.r, c.b, c.f); };
export const over = (a: Rect, b: Rect, e = 0.005) => Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > e && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > e;
/** Hangs from the roof, so the floor under it is free. */
export const hangs = (d: LabDev) => eq(d).up !== undefined;
/** Where a person stands to use it. */
export const front = (d: LabDev): [number, number] => { const [fx, fy] = turn(d.rot, 0, eq(d).size[1] / 2 + 0.4); return [d.x + fx, d.y + fy]; };
export const doorPos = (r: LabProject['room'], o: Door): { x: number; y: number; nx: number; ny: number } => o.wall === 'n' ? { x: o.at, y: 0, nx: 0, ny: 1 } : o.wall === 's' ? { x: o.at, y: r.d, nx: 0, ny: -1 } : o.wall === 'w' ? { x: 0, y: o.at, nx: 1, ny: 0 } : { x: r.w, y: o.at, nx: -1, ny: 0 };

/** Grid step, m: 0.1 up to 10,000 m² of floor, and coarser beyond, so a very large building still answers quickly. */
export const fine = (r: { w: number; d: number }) => Math.max(0.1, Math.min(0.25, 0.1 * Math.sqrt((r.w * r.d) / 1e4)));

/** Walking distances on a grid that keeps a person's half-width clear of every object. */
export class Floor {
  readonly nx: number; readonly ny: number; private solid: Uint8Array; private fields = new Map<number, Float32Array>();
  constructor(readonly lab: LabProject, readonly half = 0.25, readonly s = fine(lab.room)) {
    this.nx = Math.ceil(lab.room.w / s); this.ny = Math.ceil(lab.room.d / s); this.solid = new Uint8Array(this.nx * this.ny);
    const { w, d } = lab.room, rs = lab.devs.filter(q => !q.ghost && !hangs(q)).map(foot), r2 = (half - s * 0.35) ** 2;
    for (let j = 0; j < this.ny; j++) for (let i = 0; i < this.nx; i++) {
      const x = (i + 0.5) * s, y = (j + 0.5) * s; if (x < half - s / 2 || y < half - s / 2 || x > w - half + s / 2 || y > d - half + s / 2) this.solid[j * this.nx + i] = 1;
    }
    for (const r of rs) for (let j = Math.max(0, Math.floor((r.y0 - half) / s) - 1), J = Math.min(this.ny - 1, Math.ceil((r.y1 + half) / s) + 1); j <= J; j++) for (let i = Math.max(0, Math.floor((r.x0 - half) / s) - 1), I = Math.min(this.nx - 1, Math.ceil((r.x1 + half) / s) + 1); i <= I; i++) {
      const x = (i + 0.5) * s, y = (j + 0.5) * s, dx = Math.max(r.x0 - x, 0, x - r.x1), dy = Math.max(r.y0 - y, 0, y - r.y1); if (dx * dx + dy * dy < r2) this.solid[j * this.nx + i] = 1;
    }
  }
  /** Closest open cell, or -1 when there is none within reach. */
  cell(p: [number, number], reach = 0.6): number {
    const ci = Math.floor(p[0] / this.s), cj = Math.floor(p[1] / this.s), R = Math.ceil(reach / this.s); let best = -1, bd = 1e9;
    for (let j = Math.max(0, cj - R); j <= Math.min(this.ny - 1, cj + R); j++) for (let i = Math.max(0, ci - R); i <= Math.min(this.nx - 1, ci + R); i++) { if (this.solid[j * this.nx + i]) continue; const q = (i - ci) ** 2 + (j - cj) ** 2; if (q < bd) { bd = q; best = j * this.nx + i; } }
    return best;
  }
  private field(from: number) {
    const old = this.fields.get(from); if (old) return old; const D = new Float32Array(this.solid.length).fill(Infinity), { nx, ny, s } = this; D[from] = 0;
    const hk: number[] = [0], hv: number[] = [from];
    const push = (k: number, v: number) => { let i = hk.length; hk.push(k); hv.push(v); while (i) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; };
    while (hk.length) {
      const k = hk[0], v = hv[0], lk = hk.pop()!, lv = hv.pop()!; if (hk.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= hk.length) break; if (c + 1 < hk.length && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; } hk[i] = lk; hv[i] = lv; }
      if (k > D[v] + 1e-6) continue; const i = v % nx, j = (v / nx) | 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= nx || b >= ny) continue; const w = b * nx + a; if (this.solid[w] || (di && dj && (this.solid[j * nx + a] || this.solid[b * nx + i]))) continue; const c = Math.fround(k + (di && dj ? Math.SQRT2 : 1) * s); /* the same rounding as the stored field, or far cells look already done */ if (c < D[w] - 1e-6) { D[w] = c; push(c, w); } }
    }
    this.fields.set(from, D); return D;
  }
  private clear(a: [number, number], b: [number, number]) { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / (this.s * 0.5)); for (let k = 0; k <= n; k++) { const x = a[0] + ((b[0] - a[0]) * k) / (n || 1), y = a[1] + ((b[1] - a[1]) * k) / (n || 1); if (this.solid[Math.min(this.ny - 1, Math.floor(y / this.s)) * this.nx + Math.min(this.nx - 1, Math.floor(x / this.s))]) return false; } return true; }
  /** Shortest walk as a list of corners, or null when there is no way through. */
  path(a: [number, number], b: [number, number]): [number, number][] | null {
    const ca = this.cell(a), cb = this.cell(b); if (ca < 0 || cb < 0) return null; const D = this.field(ca); if (!Number.isFinite(D[cb])) return null;
    const { nx, ny, s } = this, at = (v: number): [number, number] => [((v % nx) + 0.5) * s, (((v / nx) | 0) + 0.5) * s], pts = [at(cb)]; let v = cb;
    while (v !== ca) { const i = v % nx, j = (v / nx) | 0; let n = v; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const p = i + di, q = j + dj; if (p < 0 || q < 0 || p >= nx || q >= ny) continue; const w = q * nx + p; if (di && dj && (this.solid[j * nx + p] || this.solid[q * nx + i])) continue; if (D[w] < D[n]) n = w; } if (n === v) break; v = n; pts.push(at(v)); }
    pts.reverse(); const out = [pts[0]]; for (let i = 0; i < pts.length - 1;) { let k = pts.length - 1; while (k > i + 1 && !this.clear(pts[i], pts[k])) k = Math.max(i + 1, k - Math.max(1, (k - i) >> 3)); out.push(pts[k]); i = k; }
    return out;
  }
  /** Is there a way through? Quick when many places are asked about from the same `a`. */
  joins(a: [number, number], b: [number, number], reach = 0.6) { const ca = this.cell(a, reach), cb = this.cell(b, reach); return ca >= 0 && cb >= 0 && Number.isFinite(this.field(ca)[cb]); }
  /** The open spot with the longest walk to the nearest of these places, and how far that is. */
  farthest(to: [number, number][]): { p: [number, number]; m: number } | null {
    const fs = to.map(p => this.cell(p)).filter(c => c >= 0).map(c => this.field(c)); let k = -1, m = 0; if (!fs.length) return null;
    for (let v = 0; v < this.solid.length; v++) { let n = Infinity; for (const f of fs) if (f[v] < n) n = f[v]; if (n > m && Number.isFinite(n)) { m = n; k = v; } }
    if (k < 0) return null; const p: [number, number] = [((k % this.nx) + 0.5) * this.s, (((k / this.nx) | 0) + 0.5) * this.s]; return { p, m: Math.min(...to.map(t => this.length(t, p))) };
  }
  length(a: [number, number], b: [number, number]) { const p = this.path(a, b); return p ? p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1]), 0) : Infinity; }
  open(p: [number, number]) { return this.cell(p, 0.6) >= 0; }
}
/** Distances between every pair of stations, from the walking grid. */
export function distances(lab: LabProject, s = fine(lab.room)) {
  const f = new Floor(lab, 0.25, s), at = new Map<string, [number, number]>(), M = new Map<string, number>(); for (const d of lab.devs) { const c = hangs(d) ? f.cell([d.x, d.y], Math.max(...eq(d).size) / 2) : -1; at.set(d.id, c < 0 ? front(d) : [((c % f.nx) + 0.5) * s, (((c / f.nx) | 0) + 0.5) * s]); } /* work with a crane happens on the open floor under it */
  for (const d of lab.devs) if (d.ghost) at.set(d.id, at.get(d.ghost) ?? [d.x, d.y]);
  return { f, at, dist: (a: string, b: string) => { if (a === b) return 0; const k = a < b ? a + '|' + b : b + '|' + a; let v = M.get(k); if (v === undefined) { const p = at.get(a), q = at.get(b); v = p && q ? f.length(p, q) : 0; if (!Number.isFinite(v)) v = p && q ? 1.6 * Math.hypot(p[0] - q[0], p[1] - q[1]) : 0; M.set(k, v); } return v; } };
}

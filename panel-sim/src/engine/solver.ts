/**
 * Sparse symmetric LDL^T with a fixed pattern.
 * Panel netlists are nearly trees, so a greedy minimum-degree order keeps fill tiny and one
 * factorisation costs microseconds. That is what lets the whole panel run at a 1 ms step.
 */
export class SymPattern {
  readonly n: number;
  readonly pos: Int32Array;
  readonly order: Int32Array;
  readonly Lp: Int32Array;
  readonly Li: Int32Array;
  readonly prog: Int32Array;
  private idx = new Map<number, number>();

  constructor(n: number, pairs: [number, number][]) {
    this.n = n;
    const adj: Set<number>[] = Array.from({ length: n }, () => new Set<number>());
    for (const [a, b] of pairs) if (a !== b && a >= 0 && b >= 0) { adj[a].add(b); adj[b].add(a); }
    this.pos = new Int32Array(n).fill(-1);
    this.order = new Int32Array(n);
    const cols: number[][] = [];
    const buckets: Set<number>[] = [];
    const bucket = (d: number) => (buckets[d] ??= new Set());
    for (let i = 0; i < n; i++) bucket(adj[i].size).add(i);
    for (let k = 0; k < n; k++) {
      let d = 0;
      while (!buckets[d]?.size) d++;
      const v = buckets[d].values().next().value as number;
      buckets[d].delete(v);
      this.pos[v] = k;
      this.order[k] = v;
      const nb = [...adj[v]];
      cols.push(nb);
      for (const u of nb) bucket(adj[u].size).delete(u);
      for (const u of nb) adj[u].delete(v);
      for (let i = 0; i < nb.length; i++)
        for (let j = i + 1; j < nb.length; j++) { adj[nb[i]].add(nb[j]); adj[nb[j]].add(nb[i]); }
      for (const u of nb) bucket(adj[u].size).add(u);
    }
    this.Lp = new Int32Array(n + 1);
    const li: number[] = [];
    for (let k = 0; k < n; k++) {
      const rows = cols[k].map(u => this.pos[u]).sort((a, b) => a - b);
      for (const r of rows) { this.idx.set(r * n + k, li.length); li.push(r); }
      this.Lp[k + 1] = li.length;
    }
    this.Li = Int32Array.from(li);
    // For each eliminated pair (p,q) record where its update lands: >=0 in L, <0 is ~diagonal.
    const prog: number[] = [];
    for (let k = 0; k < n; k++)
      for (let p = this.Lp[k]; p < this.Lp[k + 1]; p++)
        for (let q = p; q < this.Lp[k + 1]; q++)
          prog.push(p === q ? ~this.Li[p] : this.idx.get(this.Li[q] * n + this.Li[p])!);
    this.prog = Int32Array.from(prog);
  }

  /** Index into L for the entry coupling two nodes. */
  slot(a: number, b: number): number {
    const i = this.pos[a], j = this.pos[b];
    return this.idx.get(i > j ? i * this.n + j : j * this.n + i)!;
  }
}

export class RealLDL {
  D: Float64Array; L: Float64Array; private W: Float64Array; private y: Float64Array;
  constructor(readonly s: SymPattern) {
    this.D = new Float64Array(s.n); this.L = new Float64Array(s.Li.length);
    this.W = new Float64Array(s.Li.length); this.y = new Float64Array(s.n);
  }
  factor() {
    const { n, Lp, prog } = this.s, { D, L, W } = this;
    let c = 0;
    for (let k = 0; k < n; k++) {
      const inv = 1 / D[k];
      for (let p = Lp[k]; p < Lp[k + 1]; p++) W[p] = L[p];
      for (let p = Lp[k]; p < Lp[k + 1]; p++) {
        const l = (L[p] = W[p] * inv);
        for (let q = p; q < Lp[k + 1]; q++) {
          const t = prog[c++];
          if (t < 0) D[~t] -= l * W[q]; else L[t] -= l * W[q];
        }
      }
    }
  }
  solve(b: Float64Array, x: Float64Array) {
    const { n, Lp, Li, order } = this.s, { D, L, y } = this;
    for (let k = 0; k < n; k++) y[k] = b[order[k]];
    for (let k = 0; k < n; k++) { const v = y[k]; if (v) for (let p = Lp[k]; p < Lp[k + 1]; p++) y[Li[p]] -= L[p] * v; }
    for (let k = n - 1; k >= 0; k--) {
      let v = y[k] / D[k];
      for (let p = Lp[k]; p < Lp[k + 1]; p++) v -= L[p] * y[Li[p]];
      y[k] = v;
    }
    for (let k = 0; k < n; k++) x[order[k]] = y[k];
  }
}

/** Complex-symmetric (not Hermitian) variant for the phasor domain. */
export class ComplexLDL {
  Dr: Float64Array; Di: Float64Array; Lr: Float64Array; Li_: Float64Array;
  private Wr: Float64Array; private Wi: Float64Array; private yr: Float64Array; private yi: Float64Array;
  constructor(readonly s: SymPattern) {
    const n = s.n, m = s.Li.length;
    this.Dr = new Float64Array(n); this.Di = new Float64Array(n);
    this.Lr = new Float64Array(m); this.Li_ = new Float64Array(m);
    this.Wr = new Float64Array(m); this.Wi = new Float64Array(m);
    this.yr = new Float64Array(n); this.yi = new Float64Array(n);
  }
  factor() {
    const { n, Lp, prog } = this.s, { Dr, Di, Lr, Li_, Wr, Wi } = this;
    let c = 0;
    for (let k = 0; k < n; k++) {
      const m = Dr[k] * Dr[k] + Di[k] * Di[k], ir = Dr[k] / m, ii = -Di[k] / m;
      for (let p = Lp[k]; p < Lp[k + 1]; p++) { Wr[p] = Lr[p]; Wi[p] = Li_[p]; }
      for (let p = Lp[k]; p < Lp[k + 1]; p++) {
        const lr = (Lr[p] = Wr[p] * ir - Wi[p] * ii), li = (Li_[p] = Wr[p] * ii + Wi[p] * ir);
        for (let q = p; q < Lp[k + 1]; q++) {
          const t = prog[c++], ur = lr * Wr[q] - li * Wi[q], ui = lr * Wi[q] + li * Wr[q];
          if (t < 0) { Dr[~t] -= ur; Di[~t] -= ui; } else { Lr[t] -= ur; Li_[t] -= ui; }
        }
      }
    }
  }
  solve(br: Float64Array, bi: Float64Array, xr: Float64Array, xi: Float64Array) {
    const { n, Lp, Li, order } = this.s, { Dr, Di, Lr, Li_, yr, yi } = this;
    for (let k = 0; k < n; k++) { yr[k] = br[order[k]]; yi[k] = bi[order[k]]; }
    for (let k = 0; k < n; k++) {
      const a = yr[k], b = yi[k];
      if (a || b) for (let p = Lp[k]; p < Lp[k + 1]; p++) {
        yr[Li[p]] -= Lr[p] * a - Li_[p] * b; yi[Li[p]] -= Lr[p] * b + Li_[p] * a;
      }
    }
    for (let k = n - 1; k >= 0; k--) {
      const m = Dr[k] * Dr[k] + Di[k] * Di[k];
      let a = (yr[k] * Dr[k] + yi[k] * Di[k]) / m, b = (yi[k] * Dr[k] - yr[k] * Di[k]) / m;
      for (let p = Lp[k]; p < Lp[k + 1]; p++) {
        const c = yr[Li[p]], d = yi[Li[p]];
        a -= Lr[p] * c - Li_[p] * d; b -= Lr[p] * d + Li_[p] * c;
      }
      yr[k] = a; yi[k] = b;
    }
    for (let k = 0; k < n; k++) { xr[order[k]] = yr[k]; xi[order[k]] = yi[k]; }
  }
}

import { ComplexLDL, RealLDL, SymPattern } from './solver';

/** Leakage from every node to earth. 1 GOhm: keeps floating circuits solvable, like real insulation. */
const GMIN = 1e-9;
export const EARTH = -1;

/**
 * One two-terminal element, described in both domains at once.
 *   DC:  i = g*v + j           AC: I = (yr + j*yi)*V + (jr + j*ji)      (positive from a to b)
 * AC quantities are RMS phasors at line frequency.
 */
export class Branch {
  g = 0; j = 0; yr = 0; yi = 0; jr = 0; ji = 0;
  v = 0; i = 0; vr = 0; vi = 0; ir = 0; ii = 0;
  constructor(readonly a: number, readonly b: number) {}
  /** Pure resistance in both domains. */
  ohm(r: number) { this.g = this.yr = 1 / r; this.yi = 0; return this; }
  open(g = 1e-10) { this.g = this.yr = g; this.yi = 0; this.j = this.jr = this.ji = 0; return this; }
  get vac() { return Math.hypot(this.vr, this.vi); }
  get iac() { return Math.hypot(this.ir, this.ii); }
  /** True RMS of the DC + AC combination. */
  get irms() { return Math.hypot(this.i, this.ir, this.ii); }
  get vrms() { return Math.hypot(this.v, this.vr, this.vi); }
  /** Real power absorbed. */
  get watts() { return this.v * this.i + this.vr * this.ir + this.vi * this.ii; }
}

export class Network {
  n = 0;
  readonly branches: Branch[] = [];
  Vdc = new Float64Array(0); Vr = new Float64Array(0); Vi = new Float64Array(0);
  private bd!: Float64Array; private br!: Float64Array; private bi!: Float64Array;
  private pat!: SymPattern; private dc!: RealLDL; private ac!: ComplexLDL;
  private slot!: Int32Array; private pa!: Int32Array; private pb!: Int32Array;
  private lg!: Float64Array; private lr!: Float64Array; private li!: Float64Array;
  private fresh = true;
  factorCount = 0;

  node() { return this.n++; }
  branch(a: number, b: number) { const b_ = new Branch(a, b); this.branches.push(b_); return b_; }

  build() {
    const { n, branches } = this, m = branches.length;
    this.pat = new SymPattern(n, branches.map(b => [b.a, b.b] as [number, number]));
    this.dc = new RealLDL(this.pat); this.ac = new ComplexLDL(this.pat);
    this.Vdc = new Float64Array(n); this.Vr = new Float64Array(n); this.Vi = new Float64Array(n);
    this.bd = new Float64Array(n); this.br = new Float64Array(n); this.bi = new Float64Array(n);
    this.lg = new Float64Array(m); this.lr = new Float64Array(m); this.li = new Float64Array(m);
    this.slot = Int32Array.from(branches, b => (b.a >= 0 && b.b >= 0 && b.a !== b.b ? this.pat.slot(b.a, b.b) : -1));
    this.pa = Int32Array.from(branches, b => (b.a >= 0 ? this.pat.pos[b.a] : -1));
    this.pb = Int32Array.from(branches, b => (b.b >= 0 ? this.pat.pos[b.b] : -1));
    this.fresh = true;
  }

  solve() {
    const { branches: B, lg, lr, li, pa, pb, slot, dc, ac } = this, m = B.length;
    let dDirty = this.fresh, aDirty = this.fresh;
    for (let k = 0; k < m; k++) {
      const b = B[k];
      if (Math.abs(b.g - lg[k]) > 1e-7 * Math.abs(lg[k])) dDirty = true;
      if (Math.abs(b.yr - lr[k]) + Math.abs(b.yi - li[k]) > 1e-7 * (Math.abs(lr[k]) + Math.abs(li[k]))) aDirty = true;
    }
    if (dDirty) {
      dc.D.fill(GMIN); dc.L.fill(0);
      for (let k = 0; k < m; k++) {
        const g = (lg[k] = B[k].g); if (pa[k] === pb[k]) continue;
        if (pa[k] >= 0) dc.D[pa[k]] += g; if (pb[k] >= 0) dc.D[pb[k]] += g; if (slot[k] >= 0) dc.L[slot[k]] -= g;
      }
      dc.factor(); this.factorCount++;
    }
    if (aDirty) {
      ac.Dr.fill(GMIN); ac.Di.fill(0); ac.Lr.fill(0); ac.Li_.fill(0);
      for (let k = 0; k < m; k++) {
        const r = (lr[k] = B[k].yr), i = (li[k] = B[k].yi); if (pa[k] === pb[k]) continue;
        if (pa[k] >= 0) { ac.Dr[pa[k]] += r; ac.Di[pa[k]] += i; }
        if (pb[k] >= 0) { ac.Dr[pb[k]] += r; ac.Di[pb[k]] += i; }
        if (slot[k] >= 0) { ac.Lr[slot[k]] -= r; ac.Li_[slot[k]] -= i; }
      }
      ac.factor(); this.factorCount++;
    }
    this.fresh = false;
    const { bd, br, bi, Vdc, Vr, Vi } = this;
    bd.fill(0); br.fill(0); bi.fill(0);
    for (let k = 0; k < m; k++) {
      const b = B[k];
      if (b.j) { if (b.a >= 0) bd[b.a] -= b.j; if (b.b >= 0) bd[b.b] += b.j; }
      if (b.jr || b.ji) {
        if (b.a >= 0) { br[b.a] -= b.jr; bi[b.a] -= b.ji; }
        if (b.b >= 0) { br[b.b] += b.jr; bi[b.b] += b.ji; }
      }
    }
    dc.solve(bd, Vdc); ac.solve(br, bi, Vr, Vi);
    for (let k = 0; k < m; k++) {
      const b = B[k], a = b.a, c = b.b;
      b.v = (a >= 0 ? Vdc[a] : 0) - (c >= 0 ? Vdc[c] : 0);
      b.vr = (a >= 0 ? Vr[a] : 0) - (c >= 0 ? Vr[c] : 0);
      b.vi = (a >= 0 ? Vi[a] : 0) - (c >= 0 ? Vi[c] : 0);
      b.i = b.g * b.v + b.j;
      b.ir = b.yr * b.vr - b.yi * b.vi + b.jr;
      b.ii = b.yr * b.vi + b.yi * b.vr + b.ji;
    }
  }

  /** Small-signal DC resistance between two nodes at the present switch states. */
  resistance(a: number, b: number) {
    this.solve();
    const i = new Float64Array(this.n), x = new Float64Array(this.n);
    if (a === b) return 0;
    i[a] = 1; i[b] = -1;
    this.dc.solve(i, x);
    return x[a] - x[b];
  }
}

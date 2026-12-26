// The bar of metal as a height map with its grid points pulled onto the cutter's edge, so walls come out true.
// Each point has a height h, a sideways nudge (ox, oy) and s, the distance the cutter had travelled when it left.
export class Stock {
  constructor(L, W, cell, top, bottom) {
    this.c = cell; this.m = 3; this.nx = Math.round(L / cell) + 2 * this.m + 1; this.ny = Math.round(W / cell) + 2 * this.m + 1;
    this.x0 = -(this.nx - 1) / 2 * cell; this.y0 = -(this.ny - 1) / 2 * cell; const n = this.nx * this.ny;
    this.h = new Float32Array(n); this.ox = new Float32Array(n); this.oy = new Float32Array(n); this.s = new Float32Array(n); this.out = new Uint8Array(n); this.k = new Uint8Array(n); this.kind = 1;
    this.bx = null; this.by = null; this.under = null; this.top = top; this.bottom = bottom; this.L = L; this.W = W; this.reset();
  }
  reset() {
    const { nx, ny, c } = this, hx = this.L / 2, hy = this.W / 2; this.dirty = [0, 0, nx - 1, ny - 1]; this.removed = 0; this.s.fill(-1); this.k.fill(0);
    for (let j = 0, i = 0; j < ny; j++) for (let k = 0; k < nx; k++, i++) {
      const x = this.x0 + k * c, y = this.y0 + j * c, o = Math.abs(x) > hx || Math.abs(y) > hy; this.out[i] = o ? 1 : 0; this.h[i] = o ? this.bottom : this.top;
      const near = Math.abs(Math.abs(x) - hx) < c || Math.abs(Math.abs(y) - hy) < c; this.ox[i] = near && Math.abs(Math.abs(x) - hx) < c ? Math.sign(x) * hx - x : 0; this.oy[i] = near && Math.abs(Math.abs(y) - hy) < c ? Math.sign(y) * hy - y : 0;
    }
    this.bx = this.ox.slice(); this.by = this.oy.slice();
  }
  // Second setup: the same metal seen from the back. under = finished front face, mirrored in y
  static flipped(a, T, below) {
    const f = new Stock(a.L, a.W, a.c, below, 1), { nx, ny } = f; f.under = new Float32Array(nx * ny); f.us = new Float32Array(nx * ny); f.uk = new Uint8Array(nx * ny);
    for (let j = 0; j < ny; j++) for (let k = 0; k < nx; k++) { const i = j * nx + k, q = (ny - 1 - j) * nx + k; f.us[i] = a.s[q]; f.uk[i] = a.k[q]; f.under[i] = a.out[q] ? 1 : -T - a.h[q]; f.ox[i] = f.bx[i] = a.ox[q]; f.oy[i] = f.by[i] = -a.oy[q]; }
    return f;
  }
  isVoid(i) { return this.out[i] === 1 || (this.under !== null && this.h[i] <= this.under[i] + 1e-4); }
  // Sweep a flat cutter of radius R along one straight move. S0 = path length at its start. Returns mm3 removed.
  sweep(ax, ay, az, bx, by, bz, R, S0) {
    if (Math.min(az, bz) >= this.top) return 0;
    const len = Math.hypot(bx - ax, by - ay), parts = Math.abs(bx - ax) > 1 && Math.abs(by - ay) > 1 ? Math.ceil(len / (R + 2)) : 1; let v = 0;
    for (let q = 0; q < parts; q++) { const u = q / parts, w = (q + 1) / parts; v += this._sweep(ax + (bx - ax) * u, ay + (by - ay) * u, az + (bz - az) * u, ax + (bx - ax) * w, ay + (by - ay) * w, az + (bz - az) * w, R, S0 + len * u); }
    this.removed += v; return v;
  }
  _sweep(ax, ay, az, bx, by, bz, R, S0) {
    const { c, nx, ny, x0, y0, h, ox, oy, s, out, under } = this, B = R + c, dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy, l = Math.sqrt(l2);
    const i0 = Math.max(0, Math.ceil((Math.min(ax, bx) - B - x0) / c)), i1 = Math.min(nx - 1, Math.floor((Math.max(ax, bx) + B - x0) / c));
    const j0 = Math.max(0, Math.ceil((Math.min(ay, by) - B - y0) / c)), j1 = Math.min(ny - 1, Math.floor((Math.max(ay, by) + B - y0) / c)); if (i0 > i1 || j0 > j1) return 0;
    const d0 = this.dirty; d0[0] = Math.min(d0[0], i0); d0[1] = Math.min(d0[1], j0); d0[2] = Math.max(d0[2], i1); d0[3] = Math.max(d0[3], j1);
    let vol = 0; const eps = 1e-4;
    for (let j = j0; j <= j1; j++) { const y = y0 + j * c; for (let k = i0; k <= i1; k++) {
      const x = x0 + k * c, i = j * nx + k;
      let t = l2 > 0 ? ((x - ax) * dx + (y - ay) * dy) / l2 : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
      const px = x - ax - dx * t, py = y - ay - dy * t, r2 = px * px + py * py; if (r2 >= B * B) continue;
      const r = Math.sqrt(r2), d = r - R, z = l2 > 0 ? az + (bz - az) * t : Math.min(az, bz), H = h[i];
      if (d <= 0) {
        const fresh = H > z + eps;
        if (fresh) { if (!out[i]) { const lo = under ? Math.max(z, Math.min(H, under[i])) : z; vol += (H - lo) * c * c; } h[i] = out[i] ? Math.min(H, z) : z; }
        else if (H < z - eps) continue;
        this.k[i] = this.kind;
        if (l > 0) { const al = ((x - ax) * dx + (y - ay) * dy) / l, la = ((x - ax) * dy - (y - ay) * dx) / l; s[i] = S0 + Math.min(l, al + Math.sqrt(Math.max(0, R * R - la * la))); } else s[i] = S0;
        if (out[i] && !under) continue;
        if (-d < c && r > 1e-6 && !(under && this.baseHeld(i))) { const nxv = -px / r * d, nyv = -py / r * d; // re-pull the point if it is new or if the edge it sat on has just been cut away
          let gone = false; if (!fresh && (ox[i] !== 0 || oy[i] !== 0)) { const sx = x + ox[i], sy = y + oy[i]; let q = l2 > 0 ? ((sx - ax) * dx + (sy - ay) * dy) / l2 : 0; q = q < 0 ? 0 : q > 1 ? 1 : q; gone = Math.hypot(sx - ax - dx * q, sy - ay - dy * q) < R - 0.004; }
          if (fresh || gone) { ox[i] = nxv; oy[i] = nyv; } }
        else { ox[i] = this.bx[i]; oy[i] = this.by[i]; }
      } else if (H > z + eps && !out[i]) {
        const nxv = -px / r * d, nyv = -py / r * d, o2 = ox[i] * ox[i] + oy[i] * oy[i]; if (this.bx[i] !== 0 || this.by[i] !== 0) continue;
        if (o2 === 0 || nxv * nxv + nyv * nyv < o2) { ox[i] = nxv; oy[i] = nyv; }
      }
    } }
    return vol;
  }
  save() { return { h: this.h.slice(), ox: this.ox.slice(), oy: this.oy.slice(), s: this.s.slice(), k: this.k.slice() }; }
  load(q) { for (const n in q) this[n].set(q[n]); this.dirty = [0, 0, this.nx - 1, this.ny - 1]; }
  baseHeld(i) { return this.bx[i] !== 0 || this.by[i] !== 0; }
}

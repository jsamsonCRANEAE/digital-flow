/* Signal-processing core. Plain functions, double precision, no dependencies.
 * Conventions (each one checked in test/): one-sided PSD in unit²/Hz; phase is response minus
 * reference, positive = response leads; kurtosis is m4/m2² about the mean (Gaussian = 3).      */
(function (root) {
'use strict';
const D = {};
const TAU = 2 * Math.PI;
D.G_SI = 9.80665;                       // m/s² per G, exact by definition

/* ---------- FFT: radix-2, in place ---------- */
const plans = new Map();
class FFT {
  constructor(n) {
    if (n < 2 || (n & (n - 1))) throw new Error('FFT length must be a power of two, got ' + n);
    this.n = n;
    this.cos = new Float64Array(n / 2); this.sin = new Float64Array(n / 2);
    for (let i = 0; i < n / 2; i++) { this.cos[i] = Math.cos(TAU * i / n); this.sin[i] = Math.sin(TAU * i / n); }
    this.rev = new Uint32Array(n);
    let bits = Math.log2(n) | 0;
    for (let i = 0; i < n; i++) { let r = 0; for (let b = 0; b < bits; b++) if (i & (1 << b)) r |= 1 << (bits - 1 - b); this.rev[i] = r >>> 0; }
  }
  run(re, im) {
    const { n, cos, sin, rev } = this;
    for (let i = 0; i < n; i++) { const j = rev[i]; if (j > i) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
    for (let i = 0; i < n; i += 2) {
      const a = re[i + 1], b = im[i + 1];
      re[i + 1] = re[i] - a; im[i + 1] = im[i] - b; re[i] += a; im[i] += b;
    }
    for (let size = 4; size <= n; size <<= 1) {
      const half = size >> 1, step = n / size;
      for (let i = 0; i < n; i += size) {
        for (let j = i, k = 0; j < i + half; j++, k += step) {
          const c = cos[k], s = sin[k], q = j + half;
          const tr = re[q] * c + im[q] * s, ti = im[q] * c - re[q] * s;
          re[q] = re[j] - tr; im[q] = im[j] - ti; re[j] += tr; im[j] += ti;
        }
      }
    }
  }
}
D.fft = n => { let p = plans.get(n); if (!p) plans.set(n, p = new FFT(n)); return p; };
D.nextPow2 = x => { let n = 2; while (n < x) n *= 2; return n; };

/* ---------- windows (periodic form, as used for averaging spectra) ---------- */
const cosSum = a => (n, N) => { let v = 0; for (let k = 0; k < a.length; k++) v += (k & 1 ? -1 : 1) * a[k] * Math.cos(TAU * k * n / N); return v; };
const WINDOWS = {
  hann: cosSum([0.5, 0.5]),
  hamming: cosSum([0.54, 0.46]),
  blackman: cosSum([0.42, 0.5, 0.08]),
  blackmanharris: cosSum([0.35875, 0.48829, 0.14128, 0.01168]),
  flattop: cosSum([0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368]),
  rectangular: () => 1,
};
D.windowNames = Object.keys(WINDOWS);
D.window = (name, N) => { const f = WINDOWS[name]; if (!f) throw new Error('Unknown window ' + name); const w = new Float64Array(N); for (let i = 0; i < N; i++) w[i] = f(i, N); return w; };
/* Equivalent noise bandwidth in bins. */
D.enbw = w => { let s = 0, s2 = 0; for (const v of w) { s += v; s2 += v * v; } return w.length * s2 / (s * s); };

/* ---------- special functions for chi-square confidence limits ---------- */
D.lgamma = x => {
  const c = [676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - D.lgamma(1 - x);
  x -= 1; let a = 0.99999999999980993; const t = x + 7.5;
  for (let i = 0; i < 8; i++) a += c[i] / (x + i + 1);
  return 0.5 * Math.log(TAU) + (x + 0.5) * Math.log(t) - t + Math.log(a);
};
/* Regularised lower incomplete gamma P(a,x). */
D.gammaP = (a, x) => {
  if (!(x > 0)) return 0;
  const lead = Math.exp(-x + a * Math.log(x) - D.lgamma(a));
  if (x < a + 1) { let sum = 1 / a, t = sum; for (let n = 1; n < 200000; n++) { t *= x / (a + n); sum += t; if (t < sum * 1e-16) break; } return Math.min(1, sum * lead); }
  let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
  for (let i = 1; i < 200000; i++) { const an = -i * (i - a); b += 2; d = 1 / (an * d + b || 1e-300); c = b + an / c || 1e-300; const del = d * c; h *= del; if (Math.abs(del - 1) < 1e-15) break; }
  return 1 - lead * h;
};
D.chi2cdf = (x, k) => D.gammaP(k / 2, x / 2);
D.chi2inv = (p, k) => {
  let lo = 0, hi = k + 20 * Math.sqrt(2 * k) + 50;
  for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; if (D.chi2cdf(m, k) < p) lo = m; else hi = m; if (hi - lo < 1e-12 * hi) break; }
  return (lo + hi) / 2;
};
/* Multipliers that turn a PSD estimate into its confidence limits. */
D.psdCI = (dof, conf = 0.95) => { const a = (1 - conf) / 2; return { lo: dof / D.chi2inv(1 - a, dof), hi: dof / D.chi2inv(a, dof) }; };
/* Probability that one line of a perfectly controlled test reads outside +up/-down dB purely from averaging. */
D.outOfTolChance = (dof, upDb, downDb) => (1 - D.gammaP(dof / 2, Math.pow(10, upDb / 10) * dof / 2)) + D.gammaP(dof / 2, Math.pow(10, -Math.abs(downDb) / 10) * dof / 2);

/* Welch (1967) effective degrees of freedom, including correlation of overlapped windowed frames. */
D.welchDOF = (w, step, K) => {
  let s0 = 0; for (const v of w) s0 += v * v;
  let sum = 0;
  for (let m = 1; m < K && m * step < w.length; m++) { let c = 0; for (let i = 0; i + m * step < w.length; i++) c += w[i] * w[i + m * step]; const r = c / s0; sum += (1 - m / K) * r * r; }
  return 2 * K / (1 + 2 * sum);
};

const tick = () => new Promise(r => setTimeout(r));

/* ---------- Averaged auto and cross spectra ----------
 * Returns gxx[c] and, for each pair kept, S = mean(conj(X_i) X_j) scaled as a one-sided density.
 * pairs: 'all' keeps every i<j; a number keeps only pairs with that reference channel.        */
D.spectra = async (chs, fs, o = {}) => {
  const L = chs[0].length, C = chs.length;
  let N = o.N || 4096; while (N > L && N > 16) N /= 2;
  if (N > L) throw new Error('Record is too short to analyse');
  const w = D.window(o.window || 'hann', N), step = Math.max(1, Math.round(N * (1 - (o.overlap ?? 0.5))));
  const K = Math.floor((L - N) / step) + 1, M = N / 2 + 1, fft = D.fft(N);
  let sw2 = 0; for (const v of w) sw2 += v * v;
  const scale = 1 / (fs * sw2 * K);
  const gxx = chs.map(() => new Float64Array(M)), pairs = new Map();
  const keep = (i, j) => o.pairs === 'all' || i === o.pairs || j === o.pairs;
  if (o.pairs !== undefined) for (let i = 0; i < C; i++) for (let j = i + 1; j < C; j++) if (keep(i, j)) pairs.set(i * C + j, { i, j, re: new Float64Array(M), im: new Float64Array(M) });
  const XR = chs.map(() => new Float64Array(M)), XI = chs.map(() => new Float64Array(M));
  const zr = new Float64Array(N), zi = new Float64Array(N);
  let t0 = Date.now();
  for (let k = 0; k < K; k++) {
    const at = k * step;
    for (let c = 0; c < C; c += 2) {                     // two real channels per complex FFT
      const a = chs[c], b = c + 1 < C ? chs[c + 1] : null;
      let ma = 0, mb = 0;
      if (o.detrend !== false) { for (let n = 0; n < N; n++) { ma += a[at + n]; if (b) mb += b[at + n]; } ma /= N; mb /= N; }
      for (let n = 0; n < N; n++) { zr[n] = (a[at + n] - ma) * w[n]; zi[n] = b ? (b[at + n] - mb) * w[n] : 0; }
      fft.run(zr, zi);
      const ar = XR[c], ai = XI[c], br = b && XR[c + 1], bi = b && XI[c + 1];
      for (let m = 0; m < M; m++) {
        const q = m === 0 ? 0 : N - m, r1 = zr[m], r2 = zr[q], i1 = zi[m], i2 = zi[q];
        ar[m] = (r1 + r2) / 2; ai[m] = (i1 - i2) / 2;
        if (b) { br[m] = (i1 + i2) / 2; bi[m] = (r2 - r1) / 2; }
      }
    }
    for (let c = 0; c < C; c++) { const g = gxx[c], r = XR[c], i = XI[c]; for (let m = 0; m < M; m++) g[m] += r[m] * r[m] + i[m] * i[m]; }
    for (const p of pairs.values()) {
      const ar = XR[p.i], ai = XI[p.i], br = XR[p.j], bi = XI[p.j], pr = p.re, pi = p.im;
      for (let m = 0; m < M; m++) { pr[m] += ar[m] * br[m] + ai[m] * bi[m]; pi[m] += ar[m] * bi[m] - ai[m] * br[m]; }
    }
    if ((k & 31) === 31 && Date.now() - t0 > 40) { o.onProgress && o.onProgress((k + 1) / K); await tick(); t0 = Date.now(); }
  }
  const one = a => { for (let m = 0; m < M; m++) a[m] *= scale * (m === 0 || m === M - 1 ? 1 : 2); };
  gxx.forEach(one); for (const p of pairs.values()) { one(p.re); one(p.im); }
  const f = new Float64Array(M); for (let m = 0; m < M; m++) f[m] = m * fs / N;
  return { f, df: fs / N, N, K, step, gxx, pairs, C, dof: D.welchDOF(w, step, K), enbw: D.enbw(w) };
};
/* H1 transfer function from channel x to channel y, with coherence and its random error. */
D.frf = (S, x, y) => {
  const M = S.f.length, re = new Float64Array(M), im = new Float64Array(M), coh = new Float64Array(M), err = new Float64Array(M);
  if (x === y) { re.fill(1); coh.fill(1); return { f: S.f, re, im, coh, err }; }
  const p = S.pairs.get(Math.min(x, y) * S.C + Math.max(x, y)); if (!p) return null;
  const sg = x < y ? 1 : -1, gx = S.gxx[x], gy = S.gxx[y], nd = S.dof / 2;
  for (let m = 0; m < M; m++) {
    const r = p.re[m], i = sg * p.im[m];
    re[m] = gx[m] > 0 ? r / gx[m] : 0; im[m] = gx[m] > 0 ? i / gx[m] : 0;
    coh[m] = gx[m] > 0 && gy[m] > 0 ? Math.min(1, (r * r + i * i) / (gx[m] * gy[m])) : 0;
    err[m] = coh[m] > 0 ? Math.sqrt((1 - coh[m]) / (2 * nd * coh[m])) : Infinity;     // Bendat & Piersol: relative magnitude error = phase error in rad
  }
  return { f: S.f, re, im, coh, err };
};
D.mag = H => H.re.map((r, i) => Math.hypot(r, H.im[i]));
D.phaseDeg = H => H.re.map((r, i) => Math.atan2(H.im[i], r) * 180 / Math.PI);
D.wrap180 = d => { d = ((d + 180) % 360 + 360) % 360 - 180; return d === -180 ? 180 : d; };
D.unwrap = a => { const o = Float64Array.from(a); let off = 0; for (let i = 1; i < a.length; i++) { const d = a[i] - a[i - 1]; if (d > 180) off -= 360; else if (d < -180) off += 360; o[i] = a[i] + off; } return o; };

/* ---------- integrating a PSD ---------- */
/* Line width of every bin; handles the half-width DC line VibrationVIEW writes and uneven spacing. */
D.lineWidths = f => { const n = f.length, d = new Float64Array(n); if (n < 2) return d; const ds = []; for (let i = 1; i < n; i++) ds.push(f[i] - f[i - 1]); const med = ds.slice().sort((a, b) => a - b)[ds.length >> 1]; const even = ds.slice(1).every(v => Math.abs(v - med) < 1e-3 * med); for (let i = 0; i < n; i++) d[i] = even ? med : ((f[Math.min(n - 1, i + 1)] - f[Math.max(0, i - 1)]) / 2); return d; };
/* RMS over [lo,hi]. order 0 = as measured, −1 = integrated once (velocity), −2 = twice (displacement); gScale converts units. */
D.bandRms = (f, p, lo = 0, hi = Infinity, order = 0, gScale = 1) => {
  const d = D.lineWidths(f); let s = 0;
  for (let i = 0; i < f.length; i++) if (f[i] >= lo && f[i] <= hi && (order === 0 || f[i] > 0)) { const w = order === 0 ? 1 : Math.pow(TAU * f[i], 2 * order); s += (p[i] || 0) * w * d[i]; }
  return Math.sqrt(s) * gScale;
};
/* Interpolate a breakpoint table on straight lines in log-log; zero outside. */
D.interpLogLog = (tab, f) => {
  if (!tab.length || f < tab[0][0] || f > tab[tab.length - 1][0]) return 0;
  for (let i = 1; i < tab.length; i++) if (f <= tab[i][0]) { const [f0, a0] = tab[i - 1], [f1, a1] = tab[i]; if (f1 === f0) return a1; if (!(a0 > 0 && a1 > 0)) return a0 + (a1 - a0) * (f - f0) / (f1 - f0); return Math.exp(Math.log(a0) + Math.log(a1 / a0) * Math.log(f / f0) / Math.log(f1 / f0)); }
  return tab[tab.length - 1][1];
};

/* ---------- amplitude statistics ---------- */
const moments = (n, s1, s2, s3, s4) => {               // power sums -> central moments
  const m = s1 / n, a2 = s2 / n, a3 = s3 / n, a4 = s4 / n;
  const m2 = a2 - m * m, m3 = a3 - 3 * m * a2 + 2 * m * m * m, m4 = a4 - 4 * m * a3 + 6 * m * m * a2 - 3 * m * m * m * m;
  return { m, sd: Math.sqrt(Math.max(0, m2)), skew: m2 > 0 ? m3 / Math.pow(m2, 1.5) : 0, kurt: m2 > 0 ? m4 / (m2 * m2) : NaN };
};
D.stats = (x, blocks = 20) => {
  const n = x.length; let mean = 0, max = -Infinity, min = Infinity, imax = 0, imin = 0;
  for (let i = 0; i < n; i++) { const v = x[i]; mean += v; if (v > max) { max = v; imax = i; } if (v < min) { min = v; imin = i; } }
  mean /= n;
  const B = Math.max(2, Math.min(blocks, Math.floor(n / 8))), P = [];
  for (let b = 0; b < B; b++) {
    const a = Math.floor(b * n / B), z = Math.floor((b + 1) * n / B); let s1 = 0, s2 = 0, s3 = 0, s4 = 0;
    for (let i = a; i < z; i++) { const v = x[i] - mean, q = v * v; s1 += v; s2 += q; s3 += q * v; s4 += q * q; }
    P.push([z - a, s1, s2, s3, s4]);
  }
  const T = P.reduce((a, b) => a.map((v, i) => v + b[i])), all = moments(...T);
  // delete-one-block jackknife: honest spread even when the signal is non-Gaussian or non-stationary
  const loo = P.map(p => moments(...T.map((v, i) => v - p[i]))), se = key => { const u = loo.reduce((s, q) => s + q[key], 0) / B; return Math.sqrt((B - 1) / B * loo.reduce((s, q) => s + (q[key] - u) ** 2, 0)); };
  const ac = max - mean, dc = mean - min, peak = Math.max(ac, dc);
  return { n, mean, rms: all.sd, rmsTotal: Math.sqrt(all.sd ** 2 + mean * mean), skew: all.skew, kurt: all.kurt, kurtSE: se('kurt'), rmsSE: se('sd'), max, min, peak, peakSigned: ac >= dc ? ac : -dc, peakAt: ac >= dc ? imax : imin, crest: all.sd > 0 ? peak / all.sd : NaN };
};
/* Sampling error of kurtosis/skewness for a *Gaussian* record with this spectrum:
 * var(k) = 24/N Σρ⁴, var(s) = 6/N Σρ³ (Lomnicki 1961). Neighbouring samples are correlated, so N alone is far too optimistic. */
D.gaussSE = (f, psd, fs, n) => {
  const M = psd.length, N = (M - 1) * 2, re = new Float64Array(N), im = new Float64Array(N);
  for (let m = 0; m < M; m++) { const v = psd[m] / (m === 0 || m === M - 1 ? 1 : 2); re[m] = v; if (m > 0 && m < M - 1) re[N - m] = v; }
  re[0] = 0; D.fft(N).run(re, im);
  const r0 = re[0]; let s4 = 1, s3 = 1;
  for (let k = 1; k < N / 2; k++) { const r = re[k] / r0; s4 += 2 * r ** 4; s3 += 2 * r ** 3; }
  return { kurt: Math.sqrt(24 * s4 / n), skew: Math.sqrt(6 * Math.max(s3, 0.1) / n), nEff: n / s4 };
};
/* Expected largest |peak|/σ of a Gaussian record: n = 2·ν0·T extremes, Davenport (1964). */
D.expectedCrest = (f, psd, T) => { let m0 = 0, m2 = 0; for (let i = 0; i < f.length; i++) { m0 += psd[i]; m2 += psd[i] * f[i] * f[i]; } const nu = Math.sqrt(m2 / m0), n = Math.max(3, 2 * nu * T), a = Math.sqrt(2 * Math.log(n)); return { nu0: nu, mean: a + 0.5772 / a, sd: Math.PI / Math.sqrt(6) / a }; };
D.rolling = (x, fs, winS, hopS) => {
  const W = Math.max(8, Math.min(x.length, Math.round(winS * fs))), H = Math.max(1, Math.round((hopS || winS / 2) * fs)), t = [], rms = [], kurt = [], peak = [];
  for (let a = 0; a + W <= x.length; a += H) {
    let m = 0; for (let i = a; i < a + W; i++) m += x[i]; m /= W;
    let s2 = 0, s4 = 0, p = 0; for (let i = a; i < a + W; i++) { const v = x[i] - m, q = v * v; s2 += q; s4 += q * q; if (q > p) p = q; }
    t.push((a + W / 2) / fs); rms.push(Math.sqrt(s2 / W)); kurt.push(s2 > 0 ? W * s4 / (s2 * s2) : NaN); peak.push(Math.sqrt(p));
  }
  return { t, rms, kurt, peak };
};
D.histogram = (x, mean, sd, lim = 6, bins = 121) => {
  const c = new Float64Array(bins), w = 2 * lim / bins; let n = 0;
  for (let i = 0; i < x.length; i++) { const b = Math.floor(((x[i] - mean) / sd + lim) / w); if (b >= 0 && b < bins) c[b]++; n++; }
  const z = [], y = []; for (let b = 0; b < bins; b++) { z.push(-lim + (b + .5) * w); y.push(c[b] / (n * w)); } return { z, y };
};
/* Flat-topping: consecutive samples stuck at the extreme value. */
D.clipping = (x, st) => {
  const tol = 1e-6 * (st.max - st.min); let hi = 0, lo = 0, run = 0, runs = 0;
  for (let i = 0; i < x.length; i++) { const h = x[i] >= st.max - tol, l = x[i] <= st.min + tol; if (h) hi++; if (l) lo++; if (h || l) { run++; if (run === 3) runs++; } else run = 0; }
  return { hi, lo, runs };
};

/* ---------- single-degree-of-freedom responses (Smallwood 1981 ramp-invariant, absolute acceleration) ---------- */
D.sdofCoef = (fn, Q, fs) => {
  const z = 1 / (2 * Q), wn = TAU * fn, wd = wn * Math.sqrt(1 - z * z), T = 1 / fs, E = Math.exp(-z * wn * T), K = wd * T, C = E * Math.cos(K), S = E * Math.sin(K), Sp = S / K;
  return { b0: 1 - Sp, b1: 2 * (Sp - C), b2: E * E - Sp, a1: -2 * C, a2: E * E };
};
D.sdof = (x, fn, Q, fs, tail = 0) => {
  const { b0, b1, b2, a1, a2 } = D.sdofCoef(fn, Q, fs), y = new Float64Array(x.length + tail); let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < y.length; i++) { const v = i < x.length ? x[i] : 0, r = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = r; y[i] = r; }
  return y;
};
/* Shock response spectrum: maximax absolute acceleration, primary plus residual (one free cycle after the record). */
D.srs = (x, fs, fns, Q = 10) => {
  const pos = [], neg = [], max = [];
  for (const fn of fns) {
    const { b0, b1, b2, a1, a2 } = D.sdofCoef(fn, Q, fs), n = x.length + Math.ceil(fs / fn) + 10; let x1 = 0, x2 = 0, y1 = 0, y2 = 0, hi = 0, lo = 0;
    for (let i = 0; i < n; i++) { const v = i < x.length ? x[i] : 0, r = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = r; if (r > hi) hi = r; else if (r < lo) lo = r; }
    pos.push(hi); neg.push(-lo); max.push(Math.max(hi, -lo));
  }
  return { f: fns, pos, neg, max };
};
/* Kurtosis that actually reaches a resonance: kurtosis of the SDOF response at each fn. */
D.kurtosisResponse = async (x, fs, fns, Q = 10) => {
  const out = [];
  for (const fn of fns) {
    const { b0, b1, b2, a1, a2 } = D.sdofCoef(fn, Q, fs), skip = Math.min(Math.floor(x.length / 4), Math.ceil(5 * Q / (Math.PI * fn) * fs));
    let x1 = 0, x2 = 0, y1 = 0, y2 = 0, n = 0, s1 = 0, s2 = 0, s3 = 0, s4 = 0;
    for (let i = 0; i < x.length; i++) { const v = x[i], r = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = r; if (i >= skip) { const q = r * r; n++; s1 += r; s2 += q; s3 += q * r; s4 += q * q; } }
    out.push(moments(n, s1, s2, s3, s4).kurt); await tick();
  }
  return { f: fns, kurt: out };
};
D.octaves = (lo, hi, per = 6) => { const n = Math.max(1, Math.round(per * Math.log2(hi / lo))), a = []; for (let i = 0; i <= n; i++) a.push(lo * Math.pow(hi / lo, i / n)); return a; };

/* Gaussian narrow-band fatigue damage spectrum, up to a constant that cancels when tests are compared. */
D.fds = (f, psd, fns, Q, b, T) => {
  const d = D.lineWidths(f), z = 1 / (2 * Q);
  return fns.map(fn => { let s = 0; const wn = TAU * fn; for (let i = 0; i < f.length; i++) { if (!(f[i] > 0)) continue; const r = f[i] / fn; s += psd[i] * d[i] / (wn ** 4 * ((1 - r * r) ** 2 + (2 * z * r) ** 2)); } return fn * T * Math.pow(s, b / 2); });
};

/* ---------- resonances ---------- */
/* Local maxima of a positive curve ranked by prominence in dB. */
D.peaks = (f, y, { lo = 0, hi = Infinity, minDb = 3 } = {}) => {
  const L = Array.from(y, v => 20 * Math.log10(Math.max(v, 1e-30))), out = [];
  for (let i = 1; i < L.length - 1; i++) {
    if (f[i] < lo || f[i] > hi || !(L[i] > L[i - 1] && L[i] >= L[i + 1])) continue;
    let a = L[i], b = L[i], j = i - 1, k = i + 1;
    while (j >= 0 && f[j] >= lo && L[j] <= L[i]) { if (L[j] < a) a = L[j]; j--; } while (k < L.length && f[k] <= hi && L[k] <= L[i]) { if (L[k] < b) b = L[k]; k++; }
    const prom = L[i] - Math.max(a, b); if (prom >= minDb) out.push({ i, f: f[i], y: y[i], prom });
  }
  return out;
};
/* Half-power (−3 dB) bandwidth with interpolated crossings. */
D.halfPower = (f, y, i) => {
  const t = y[i] * y[i] / 2; let a = i, b = i;
  while (a > 0 && y[a] * y[a] > t) a--; while (b < y.length - 1 && y[b] * y[b] > t) b++;
  if (y[a] * y[a] > t || y[b] * y[b] > t) return null;
  const x = (p, q) => f[p] + (t - y[p] ** 2) * (f[q] - f[p]) / (y[q] ** 2 - y[p] ** 2), f1 = x(a, a + 1), f2 = x(b, b - 1);
  return { f1, f2, bw: f2 - f1, Q: f[i] / (f2 - f1) };
};
/* Solve A x = b by Gaussian elimination with partial pivoting. */
const solve = (A, b) => {
  const n = b.length; A = A.map((r, i) => [...r, b[i]]);
  for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; if (Math.abs(A[p][c]) < 1e-300) return null; [A[c], A[p]] = [A[p], A[c]]; for (let r = 0; r < n; r++) if (r !== c) { const k = A[r][c] / A[c][c]; for (let j = c; j <= n; j++) A[r][j] -= k * A[c][j]; } }
  return A.map((r, i) => r[n] / r[i]);
};
/* Complex rational fit around a peak (Sanathanan–Koerner). Uses magnitude and phase of many lines, not two −3 dB points. */
D.fitMode = (f, H, i, wt) => {
  const y = k => Math.hypot(H.re[k], H.im[k]), top = y(i); let a = i, b = i;
  while (a > 1 && i - a < 60 && y(a - 1) > 0.45 * top) a--; while (b < f.length - 2 && b - i < 60 && y(b + 1) > 0.45 * top) b++;
  while (b - a < 8) { if (a > 1) a--; if (b < f.length - 2) b++; if (a <= 1 && b >= f.length - 2) break; }
  const f0 = f[i]; let den = null, x = null;
  for (let it = 0; it < 25; it++) {
    const A = Array.from({ length: 5 }, () => new Array(5).fill(0)), r = new Array(5).fill(0);
    for (let k = a; k <= b; k++) {
      const u = f[k] / f0, hr = H.re[k], hi = H.im[k], w0 = wt ? wt[k] : 1, dr = den ? 1 - den[1] * u * u : 1, di = den ? den[0] * u : 0, w = w0 / (dr * dr + di * di);
      // b0 + b1 ju − b2 u² − H a1 ju + H a2 u² = H
      const R = [1, 0, -u * u, hi * u, hr * u * u], I = [0, u, 0, -hr * u, hi * u * u];
      for (let p = 0; p < 5; p++) { r[p] += w * (R[p] * hr + I[p] * hi); for (let q = 0; q < 5; q++) A[p][q] += w * (R[p] * R[q] + I[p] * I[q]); }
    }
    x = solve(A, r); if (!x || !x.every(Number.isFinite)) return null;
    const nd = [x[3], x[4]]; if (den && Math.abs(nd[0] - den[0]) + Math.abs(nd[1] - den[1]) < 1e-10) { den = nd; break; } den = nd;
  }
  if (!(den[1] > 0)) return null;
  const fn = f0 / Math.sqrt(den[1]), zeta = den[0] / (2 * Math.sqrt(den[1]));
  if (!(zeta > 0 && zeta < 0.7) || Math.abs(fn / f0 - 1) > 0.2) return null;
  let e = 0, s = 0; for (let k = a; k <= b; k++) { const u = f[k] / f0, nr = x[0] - x[2] * u * u, ni = x[1] * u, dr = 1 - den[1] * u * u, di = den[0] * u, q = dr * dr + di * di, hr = (nr * dr + ni * di) / q, hi = (ni * dr - nr * di) / q; e += (hr - H.re[k]) ** 2 + (hi - H.im[k]) ** 2; s += H.re[k] ** 2 + H.im[k] ** 2; }
  return { fn, zeta, Q: 1 / (2 * zeta), resid: Math.sqrt(e / s), lines: b - a + 1 };
};

/* ---------- swept sine: tracked amplitude, phase and distortion ---------- */
D.sineTrack = async (chs, fs, ref, { cycles = 12, fmin = 3, maxHarm = 5 } = {}) => {
  const x = chs[ref], L = x.length, out = { f: [], t: [], amp: chs.map(() => []), phase: chs.map(() => []), thd: chs.map(() => []) };
  const dem = (y, at, W, f, rate = 0) => { // Hann-weighted demodulation that follows the sweep; phase referred to block centre
    let re = 0, im = 0, sw = 0; const w = TAU * f / fs, c = (W - 1) / 2;
    for (let n = 0; n < W; n++) { const h = 0.5 - 0.5 * Math.cos(TAU * (n + .5) / W), u = n - c, a = w * u + Math.PI * rate * (u / fs) ** 2, v = y[at + n] * h; re += v * Math.cos(a); im -= v * Math.sin(a); sw += h; }
    return [2 * re / sw, 2 * im / sw];
  };
  const acquire = at => { const N = Math.min(D.nextPow2(fs / fmin * 4), 1 << 17); if (at + N > L) return null; const re = new Float64Array(N), im = new Float64Array(N); for (let n = 0; n < N; n++) re[n] = x[at + n] * (0.5 - 0.5 * Math.cos(TAU * n / N)); D.fft(N).run(re, im); let p = 1, best = 0; const g = k => Math.hypot(re[k], im[k]); for (let k = 2; k < N / 2 - 1; k++) { const v = g(k); if (v > best) { best = v; p = k; } } const a = Math.log(g(p - 1) + 1e-300), b = Math.log(best + 1e-300), c = Math.log(g(p + 1) + 1e-300); return (p + 0.5 * (a - c) / (a - 2 * b + c)) * fs / N; };
  let at = 0, f = acquire(0), t0 = Date.now(), rate = 0;
  while (f && at < L) {
    let W = 0, ok = true;
    for (let it = 0; it < 4; it++) {                   // refine frequency from the phase advance between two half-blocks
      W = Math.max(128, Math.round(cycles * fs / f)); if (at + W > L) { ok = false; break; }
      const h = W >> 1, q = h >> 1, ph = [0, q, 2 * q].map(o => { const z = dem(x, at + o, h, f, rate); return Math.atan2(z[1], z[0]) - TAU * f * o / fs; }), wr = v => Math.atan2(Math.sin(v), Math.cos(v));
      const d1 = wr(ph[1] - ph[0]), d2 = wr(ph[2] - ph[1]), df = (d1 + d2) * fs / (TAU * 2 * q); rate = (d2 - d1) * (fs / q) ** 2 / TAU; if (Math.abs(rate) * W / fs > 0.3 * f) rate = 0; f += df; if (!(f > fmin / 2 && f < fs / 2.2)) { ok = false; break; } if (Math.abs(df) < 1e-7 * f) break;
    }
    if (!ok) { if (at + W > L) break; at += Math.round(fs / fmin); f = acquire(at); continue; }
    let e = 0, m = 0; for (let n = 0; n < W; n++) m += x[at + n]; m /= W; for (let n = 0; n < W; n++) e += (x[at + n] - m) ** 2;
    const r = dem(x, at, W, f, rate), ra = Math.hypot(...r);
    if (ra * ra / 2 < 0.5 * e / W) { const g = acquire(at); if (!g || Math.abs(g / f - 1) < 0.02) { at += W; continue; } f = g; rate = 0; continue; }
    out.f.push(f); out.t.push((at + W / 2) / fs);
    chs.forEach((y, c) => {
      const q = c === ref ? r : dem(y, at, W, f, rate), a = Math.hypot(...q); out.amp[c].push(a); out.phase[c].push(D.wrap180((Math.atan2(q[1], q[0]) - Math.atan2(r[1], r[0])) * 180 / Math.PI));
      let h2 = 0; for (let k = 2; k <= maxHarm && k * f < fs / 2.2; k++) { const z = dem(y, at, W, k * f, k * rate); h2 += z[0] ** 2 + z[1] ** 2; } out.thd[c].push(a > 0 ? 100 * Math.sqrt(h2) / a : NaN);
    });
    at += W; f = Math.max(fmin / 2, f + rate * W / fs); if (Date.now() - t0 > 40) { await tick(); t0 = Date.now(); }
  }
  return out;
};

/* ---------- time integration and shock pulses ---------- */
D.cumtrapz = (x, fs, k = 1) => { const y = new Float64Array(x.length); for (let i = 1; i < x.length; i++) y[i] = y[i - 1] + k * (x[i] + x[i - 1]) / (2 * fs); return y; };
D.pulse = (x, fs, frac = 0.1) => {
  let p = 0; for (let i = 0; i < x.length; i++) if (Math.abs(x[i]) > Math.abs(x[p])) p = i;
  const s = Math.sign(x[p]) || 1, lim = frac * Math.abs(x[p]); let a = p, b = p;
  while (a > 0 && s * x[a] > lim) a--; while (b < x.length - 1 && s * x[b] > lim) b++;
  const cross = (i, j) => (i + (lim - s * x[i]) / (s * x[j] - s * x[i]) * (j - i)) / fs;
  const t1 = a < p ? cross(a, a + 1) : a / fs, t2 = b > p ? cross(b, b - 1) : b / fs; let area = 0; for (let i = a + 1; i <= b; i++) area += (x[i] + x[i - 1]) / (2 * fs);
  let ring = 0; for (let i = 0; i < x.length; i++) if (i < a - (b - a) || i > b + (b - a)) ring = Math.max(ring, Math.abs(x[i]));
  return { at: p, t: p / fs, peak: x[p], t1, t2, width: t2 - t1, area, ringing: ring / Math.abs(x[p]) };
};
/* Pure delay between channels from a coherence-weighted straight line through the phase. */
D.delay = (H, lo, hi, minCoh = 0.9) => {
  const ph = D.unwrap(D.phaseDeg(H)); let s = 0, sx = 0, sy = 0, sxx = 0, sxy = 0, n = 0;
  for (let i = 0; i < H.f.length; i++) if (H.f[i] >= lo && H.f[i] <= hi && H.coh[i] >= minCoh) { const w = H.coh[i] / Math.max(1e-6, 1 - H.coh[i]); s += w; sx += w * H.f[i]; sy += w * ph[i]; sxx += w * H.f[i] ** 2; sxy += w * H.f[i] * ph[i]; n++; }
  if (n < 5) return null; const den = s * sxx - sx * sx, m = (s * sxy - sx * sy) / den, c = (sy - m * sx) / s; let e = 0;
  for (let i = 0; i < H.f.length; i++) if (H.f[i] >= lo && H.f[i] <= hi && H.coh[i] >= minCoh) { const w = H.coh[i] / Math.max(1e-6, 1 - H.coh[i]); e += w * (ph[i] - c - m * H.f[i]) ** 2; }
  return { delay: -m / 360, offset: D.wrap180(c), resid: Math.sqrt(e / s), n };
};
D.median = a => { const b = Array.from(a).filter(Number.isFinite).sort((p, q) => p - q); return b.length ? (b[(b.length - 1) >> 1] + b[b.length >> 1]) / 2 : NaN; };

root.VA = root.VA || {}; root.VA.dsp = D;
if (typeof module !== 'undefined') module.exports = root.VA;
})(typeof globalThis !== 'undefined' ? globalThis : this);

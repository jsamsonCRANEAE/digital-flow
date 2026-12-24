/* Turns a Test plus its Setup into results and ranked findings. No drawing here. */
(function (root) {
'use strict';
const VA = root.VA, D = VA.dsp, A = {};
const db20 = r => 20 * Math.log10(r), db10 = r => 10 * Math.log10(r);
const fx = (v, d = 3) => { if (!Number.isFinite(v)) return '–'; const a = Math.abs(v); if (a === 0) return '0'; if (a >= 1e5 || a < 1e-3) { const [m, e] = v.toExponential(2).split('e'); return Number(m) + '×10' + (+e < 0 ? '⁻' : '') + String(Math.abs(e)).replace(/\d/g, k => '⁰¹²³⁴⁵⁶⁷⁸⁹'[k]); } return String(Number(v.toPrecision(a >= 100 && d < 4 ? Math.max(d, 3) : d))); };
const hz = f => (f >= 1000 ? fx(f, 4) : fx(f, f >= 100 ? 4 : 3)) + ' Hz', pct = v => Math.abs(v) < 0.05 ? '0%' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0) + '%', sdb = v => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(2) + ' dB';
const deg = v => Number.isFinite(v) ? (v < -0.5 ? '−' : '') + Math.abs(Math.round(v)) + '°' : '–';
Object.assign(A, { fx, hz, pct, deg, sdb, db20, db10 });

/* m/s² per channel unit, for velocity and displacement */
A.accelSI = u => { const k = String(u).toLowerCase().replace(/\s/g, ''); return { g: 9.80665, gn: 9.80665, gpk: 9.80665, 'g(peak)': 9.80665, 'm/s²': 1, 'm/s^2': 1, 'm/s2': 1, 'ft/s²': 0.3048, 'in/s²': 0.0254, 'in/s^2': 0.0254 }[k] || null; };

A.defaults = T => ({ type: 'auto', control: (T.controls && T.controls[0]) || 0, demand: [], tol: 3, abort: 6, dof: 120, kurt: '', minutes: '', N: 0, window: 'hann', overlap: 0.5, Q: 10, b: 6, tones: [], driveAxis: '', roles: T.channels.map((_, c) => c === ((T.controls && T.controls[0]) || 0) ? 'control' : ''), axes: T.channels.map(() => ''), concerns: [], names: T.channels.map(c => c.label), units: T.channels.map(c => c.unit), scale: T.channels.map(() => 1), invert: T.channels.map(() => false), on: T.channels.map(() => true) });

const guessType = (x, fs) => {
  const st = D.stats(x), W = Math.max(64, Math.round(fs * 0.25)), ks = []; for (let a = 0; a + W <= x.length && ks.length < 60; a += Math.max(W, Math.floor(x.length / 60))) ks.push(D.rolling(x.subarray ? x.subarray(a, a + W) : x.slice(a, a + W), fs, W / fs, W / fs).kurt[0]);
  if (st.kurt > 25 && st.crest > 10) return 'shock'; const k = D.median(ks); return k < 1.75 && k > 1.3 ? 'sine' : 'random';
};
const longestSweep = f => { let best = [0, 0], a = 0, s = 0; for (let i = 1; i <= f.length; i++) { const d = i < f.length ? Math.sign(f[i] - f[i - 1]) : 0; if (i === f.length || (s && d && d !== s)) { if (i - a > best[1] - best[0]) best = [a, i]; a = i - 1; s = 0; } else if (!s) s = d; } return best; };

A.run = async (T, S, onProgress) => {
  const C = T.channels.length, R = { T, S, C, names: S.names, units: S.units, on: S.on, ref: Math.min(S.control, C - 1), findings: [], checks: [] }, ref = R.ref;
  const gain = c => (Number(S.scale[c]) || 1) * (S.invert[c] ? -1 : 1);
  const x = T.wave ? T.wave.map((w, c) => gain(c) === 1 ? w : Float64Array.from(w, v => v * gain(c))) : null; R.x = x; R.fs = T.fs; R.seconds = x ? x[0].length / T.fs : 0;
  R.type = S.type !== 'auto' ? S.type : T.type !== 'recording' ? T.type : x && T.fs ? guessType(x[ref], T.fs) : 'random';
  R.full = !!(x && T.fs && !T.snapshot);                                          // a real recording, not one screen of data

  /* spectra */
  if (x && T.fs && R.type !== 'shock' && x[0].length >= 64) {
    let N = Number(S.N) || 0; if (!N) { N = 4096; const L = x[0].length; while (N < 32768 && T.fs / N > 2.5) N *= 2; while (N > 256 && T.fs / N < 0.6) N /= 2; while (N > 256 && L / N < 8) N /= 2; }
    R.sp = await D.spectra(x, T.fs, { N, window: S.window, overlap: Number(S.overlap), pairs: C <= 12 ? 'all' : ref, onProgress });
  }
  const sp = T.spec;
  if (R.sp && (R.full || !sp)) { R.f = R.sp.f; R.psd = R.sp.gxx; R.dof = R.sp.dof; }
  else if (sp) { R.f = sp.f; R.psd = (sp.psd || []).map((p, c) => p && gain(c) !== 1 ? p.map(v => v * gain(c) ** 2) : p); R.dof = Number(S.dof) || 120; R.storedPsd = true; }
  if (R.type === 'random' || R.type === 'sor') R.rand = true;
  if (R.f && (R.rand || R.type === 'fdr')) {
    R.control = R.storedPsd && sp.control ? sp.control : R.psd && R.psd[ref]; const tab = (S.demand || []).filter(r => r[0] > 0 && r[1] > 0).sort((a, b) => a[0] - b[0]);
    const lim = (s, k) => R.demand.map(d => d * Math.pow(10, s * Number(k) / 10));
    if (tab.length > 1) { R.demand = Float64Array.from(R.f, f => D.interpLogLog(tab, f)); R.band = [tab[0][0], tab[tab.length - 1][0]]; Object.assign(R, { hi: lim(1, S.tol), lo: lim(-1, S.tol), ahi: lim(1, S.abort), alo: lim(-1, S.abort) }); R.demandFrom = 'setup'; }
    else if (sp && sp.demand && sp.demand.some(v => v > 0)) { R.demand = sp.demand; const nz = [...R.f].filter((_, i) => sp.demand[i] > 0); R.band = [nz[0], nz[nz.length - 1]]; if (sp.hi) Object.assign(R, { hi: sp.hi, lo: sp.lo, ahi: sp.ahi, alo: sp.alo }); else if (T.type === 'random') Object.assign(R, { hi: lim(1, S.tol), lo: lim(-1, S.tol), ahi: lim(1, S.abort), alo: lim(-1, S.abort) }); R.demandFrom = 'file'; }
  }
  if (R.f && !R.band && R.psd && R.psd[ref]) { const p = R.psd[ref]; let mx = 0; for (let i = 1; i < p.length; i++) mx = Math.max(mx, p[i] * R.f[i] ** 0); const ok = [...R.f.keys()].filter(i => i > 0 && p[i] > mx * 1e-3); R.band = ok.length ? [R.f[ok[0]], R.f[ok[ok.length - 1]]] : [R.f[1], R.f[R.f.length - 1]]; }
  if (R.rand && R.control && R.band) tones(R);
  /* the channel spectra VibrationVIEW saves can be from after the stop, while the control trace is held at level */
  if (R.storedPsd && sp.control && R.psd[ref]) { const a = D.bandRms(R.f, R.psd[ref], ...R.band), b = D.bandRms(R.f, sp.control, ...R.band); R.offLevel = Math.abs(db20(a / b)) > 3 ? { ch: a, control: b } : null; }

  /* swept sine */
  if (R.type === 'sine') {
    if (T.sine) { const s = T.sine; R.sine = { f: s.f, control: s.control, demand: s.demand, hi: s.hi, lo: s.lo, ahi: s.ahi, alo: s.alo, amp: s.amp.map((a, c) => a.map(v => v * Math.abs(gain(c)))), phase: s.phase && s.phase.map((p, c) => Float64Array.from(p, (v, i) => D.wrap180(v - s.phase[ref][i] + (gain(c) < 0 ? 180 : 0) - (gain(ref) < 0 ? 180 : 0)))), rawPhase: s.phase, thd: null }; }
    else if (x) { const t = await D.sineTrack(x, T.fs, ref); if (t.f.length > 3) { const [a, b] = longestSweep(t.f), cut = v => { const q = Float64Array.from(v.slice(a, b)); return t.f[a] > t.f[b - 1] ? q.reverse() : q; }; R.sine = { f: cut(t.f), t: cut(t.t), amp: t.amp.map(cut), phase: t.phase.map(cut), thd: t.thd.map(cut), all: t }; R.sine.control = R.sine.amp[ref];
      const tab = (S.demand || []).filter(r => r[0] > 0 && r[1] > 0).sort((p, q) => p[0] - q[0]); if (tab.length > 1) { R.sine.demand = R.sine.f.map(f => D.interpLogLog(tab, f)); const k = (s, v) => R.sine.demand.map(d => d * Math.pow(10, s * Number(v) / 20)); Object.assign(R.sine, { hi: k(1, S.tol), lo: k(-1, S.tol), ahi: k(1, S.abort), alo: k(-1, S.abort) }); } } }
    if (R.sine) R.band = [Math.min(R.sine.f[0], R.sine.f[R.sine.f.length - 1]), Math.max(R.sine.f[0], R.sine.f[R.sine.f.length - 1])];
  }

  /* per-channel statistics */
  R.ch = []; for (let c = 0; c < C; c++) {
    const o = { c, name: S.names[c], unit: S.units[c], on: S.on[c] }; R.ch.push(o);
    if (x && T.fs) { Object.assign(o, D.stats(x[c])); if (R.sp) { const g = D.gaussSE(R.sp.f, R.sp.gxx[c], T.fs, x[c].length); o.gaussSE = g.kurt; o.k0 = R.tones && R.tones.length ? toneKurt(R, c) : 3; o.z = (o.kurt - o.k0) / g.kurt; o.nEff = g.nEff; o.expect = D.expectedCrest(R.sp.f, R.sp.gxx[c], R.seconds); } if (R.full) { o.clip = D.clipping(x[c], o); if (R.type !== 'shock') o.roll = D.rolling(x[c], T.fs, Math.min(R.seconds / 6, Math.max(1, 200 / (R.band ? R.band[0] : 20)))); } }
    const st = T.stored, sk = st.channel_kurtosis, sr = st.channel_rms || st.input_rms;
    if (!R.full) { // exported tests: prefer the values averaged over the run at level
      const h = T.hist, lv = h && h.control && h.demand ? [...h.t.keys()].filter(i => h.control[i] > 0.9 * h.demand[h.demand.length - 1]) : []; o.kurtFrom = 'one saved block';
      if (R.tones && R.tones.length) o.k0 = toneKurt(R, c); else o.k0 = 3;
      if (h && h.kurt && h.kurt[c] && lv.length > 10) { const tail = lv.slice(-Math.ceil(lv.length / 2)); o.kurt = D.median(tail.map(i => h.kurt[c][i])); o.kurtSE = NaN; o.z = NaN; o.gaussSE = NaN; o.kurtFrom = 'kurtosis history at level'; const l = tail.filter(i => i < h.level[c].length); o.rms = D.median(l.map(i => h.level[c][i])) * Math.abs(gain(c)); o.crest = NaN; }
      else if (sk && Number.isFinite(sk[c])) { o.kurt = sk[c]; o.kurtSE = NaN; o.z = NaN; o.kurtFrom = 'value stored by VibrationVIEW'; if (sr) o.rms = sr[c] * Math.abs(gain(c)); }
    }
    const si = A.accelSI(o.unit); if (R.psd && R.psd[c] && si && !R.offLevel && R.type !== 'sine') { const lo = Math.max(R.band ? R.band[0] / 2 : 1, 1); o.vel = D.bandRms(R.f, R.psd[c], lo, Infinity, -1, si); o.disp = 6 * D.bandRms(R.f, R.psd[c], lo, Infinity, -2, si); if (o.rms === undefined) o.rms = D.bandRms(R.f, R.psd[c]); }
    if (R.sine) { let i = 0; const a = R.sine.amp[c]; for (let k = 1; k < a.length; k++) if (a[k] > a[i]) i = k; o.sinePeak = a[i]; o.sinePeakF = R.sine.f[i]; if (R.sine.thd) { let j = 0; const q = R.sine.thd[c]; for (let k = 1; k < q.length; k++) if (q[k] > q[j]) j = k; o.thd = q[j]; o.thdF = R.sine.f[j]; } }
  }

  /* transfer functions, phase and resonances against the reference channel */
  R.H = []; for (let c = 0; c < C; c++) {
    let H = null; if (c === ref) { R.H.push(null); continue; }
    if (R.sine) { const s = R.sine, a = s.amp[c], r = s.amp[ref], ph = s.phase && s.phase[c]; H = { f: s.f, re: a.map((v, i) => v / r[i] * (ph ? Math.cos(ph[i] * Math.PI / 180) : 1)), im: a.map((v, i) => ph ? v / r[i] * Math.sin(ph[i] * Math.PI / 180) : 0), coh: null, err: null, phase: !!ph, from: 'sine' }; }
    else if (R.sp && (R.full || !sp)) { H = D.frf(R.sp, ref, c); if (H) H.phase = true; }
    else if (sp && R.psd[c] && R.psd[ref] && !R.offLevel) { // averaged level ratio from the file; phase only from the short waveform it keeps
      const mx = R.psd[ref].reduce((a, v) => Math.max(a, v || 0), 0); H = { f: R.f, re: Float64Array.from(R.psd[c], (v, i) => R.psd[ref][i] > mx * 1e-6 ? Math.sqrt(v / R.psd[ref][i]) : NaN), im: new Float64Array(R.f.length), coh: null, err: null, phase: false, from: 'spectra' };
      const lvl = R.ch[ref].rms, now = x && D.stats(x[ref]).rms; if (R.sp && now && lvl && Math.abs(db20(now / D.bandRms(R.f, R.psd[ref]))) < 3) { H.snap = D.frf(R.sp, ref, c); if (H.snap) H.snap.phase = true; }
    }
    R.H.push(H);
  }
  R.modes = []; const lv = c => R.ch[c].rms || R.ch[c].sinePeak || 0, top = lv(ref);
  for (let c = 0; c < C; c++) {
    const H = R.H[c], o = R.ch[c]; if (c === ref) continue;
    if (H && H.coh && R.band) { const v = []; for (let i = 0; i < H.f.length; i++) if (H.f[i] >= R.band[0] && H.f[i] <= R.band[1]) v.push(H.coh[i]); o.coh = D.median(v); o.lowCoh = v.filter(q => q < 0.8).length / v.length; }
    o.dead = top > 0 && lv(c) < 0.02 * top && !(o.coh > 0.5) && (!R.offLevel || o.kurtFrom === 'kurtosis history at level'); if (o.dead) { continue; }
    if (H && H.snap && R.band) { const v = []; for (let i = 0; i < H.snap.f.length; i++) if (H.snap.f[i] >= R.band[0] && H.snap.f[i] <= R.band[1]) v.push(H.snap.coh[i]); o.coh = D.median(v); }
    if (!H || !R.band || R.type === 'shock' || R.type === 'syscheck') continue;
    const y = D.mag(H).map(v => Number.isFinite(v) ? v : 0), need = (k) => H.err ? Math.max(3, 35 * Math.min(1, H.err[k])) : 3;
    for (const p of D.peaks(H.f, y, { lo: R.band[0], hi: R.band[1], minDb: 3 }).filter(p => p.y > 1.4 && p.prom >= need(p.i)).sort((a, b) => b.prom - a.prom).slice(0, 8)) {
      const seen = H.coh ? H.coh[p.i] : H.snap ? (A.phaseAt(R, c, p.f) || {}).coh : 1; if (!(seen > 0.4)) continue;
      const hp = D.halfPower(H.f, y, p.i), fit = H.phase ? D.fitMode(H.f, H, p.i, H.coh ? H.coh.map(v => v * v / Math.max(1e-4, 1 - v)) : null) : null, good = fit && fit.resid < 0.25;
      const fn = good ? fit.fn : p.f, Q = good ? fit.Q : hp ? hp.Q : NaN, df = H.f[Math.min(H.f.length - 1, p.i + 1)] - H.f[p.i], lines = fn / Q / df;
      if (good && R.modes.some(m => m.c === c && Math.abs(m.fn / fn - 1) < 0.5 / Q)) continue;
      R.modes.push({ c, fn, Q, gain: p.y, qHalf: hp ? hp.Q : NaN, phase: (A.phaseAt(R, c, p.f) || {}).p ?? NaN, coh: H.coh ? H.coh[p.i] : NaN, lines, role: S.roles[c], i: p.i, fit: good });
    }
  }
  R.modes.sort((a, b) => a.c - b.c || a.fn - b.fn);
  /* narrow resonance and plenty of data: halve the line spacing and look again */
  if ((!Number(S.N) || S.refine) && R.full && R.rand && R.sp.N < 32768 && x[0].length / R.sp.N > 60 && R.modes.some(m => m.lines < 8)) { const finer = await A.run(T, { ...S, N: R.sp.N * 2, refine: true }, onProgress); finer.S = S; return finer; }
  for (const o of R.ch) { // polarity and time skew, judged well below the first resonance where a stiff path moves in step
    const H0 = R.H[o.c], H = H0 && (H0.phase ? H0 : H0.snap); if (!H || o.dead || !R.band || !sameAxis(S, o.c, ref)) continue; const first = Math.min(...R.modes.filter(m => m.c === o.c).map(m => m.fn), R.band[1]), hi = Math.min(R.band[1], Math.max(first * 0.4, R.band[0] * 1.6)), ph = [];
    for (let i = 0; i < H.f.length; i++) if (H.f[i] >= R.band[0] && H.f[i] <= hi && (!H.coh || H.coh[i] > 0.8)) ph.push(Math.atan2(H.im[i], H.re[i])); if (ph.length < 3) continue;
    const a = Math.atan2(ph.reduce((s, p) => s + Math.sin(p), 0), ph.reduce((s, p) => s + Math.cos(p), 0)) * 180 / Math.PI; o.lowPhase = a; o.lowBand = [R.band[0], hi]; o.inverted = Math.abs(a) > 150;
    if (H.coh && R.full) { const d = D.delay(H, R.band[0], hi, 0.9); if (d && d.resid < 5) o.lag = d; }
  }
  if (R.full && R.rand) for (const m of R.modes.filter(m => Number.isFinite(m.Q)).slice(0, 6)) { m.kurtIn = (await D.kurtosisResponse(x[ref], T.fs, [m.fn], Math.max(1, m.Q))).kurt[0]; }
  if (R.type === 'shock' && x) await shock(R, T, S, x);
  compliance(R); verify(R); findings(R); return R;
};

const sameAxis = (S, a, b) => !S.axes[a] || !S.axes[b] || S.axes[a] === S.axes[b];
/* Gain and phase of channel c against the reference at one frequency, from whichever source the test has. */
A.phaseAt = (R, c, f) => {
  if (c === R.ref) return { g: 1, p: 0, coh: 1 }; const H = R.H[c]; if (!H) return null; const at = F => { let a = 0, b = F.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (F[m] <= f) a = m; else b = m; } return f - F[a] < F[b] - f ? a : b; };
  const i = at(H.f), g = Math.hypot(H.re[i], H.im[i]), P = H.phase ? H : H.snap; if (!P) return { g, p: NaN, coh: NaN }; const k = P === H ? i : at(P.f), coh = P.coh ? P.coh[k] : 1;
  return { g, p: coh > 0.5 ? Math.atan2(P.im[k], P.re[k]) * 180 / Math.PI : NaN, coh, err: P.err ? P.err[k] * 180 / Math.PI : NaN };
};
/* Tones standing on a random background. A tone is only as wide as the analysis window; a resonance is wider. */
const tones = R => {
  const p = R.control, f = R.f, df = f[2] - f[1], n = p.length, bgAt = k => D.median([...p.slice(Math.max(1, k - 20), Math.max(1, k - 4)), ...p.slice(k + 5, k + 21)]), found = [], given = (R.S.tones || []).filter(t => t[0] > 0);
  const measure = k => { const bg = bgAt(k); let s = 0, m = 0; for (let i = Math.max(1, k - 3); i <= Math.min(n - 1, k + 3); i++) { const v = Math.max(0, p[i] - bg) * df; s += v; m += v * f[i]; } return { f: s ? m / s : f[k], amp: Math.sqrt(2 * s), ratio: p[k] / bg, k }; };
  if (given.length) for (const [tf, ta] of given) { let k = Math.round((tf - f[1]) / df) + 1; k = Math.min(n - 2, Math.max(2, k)); for (const j of [k - 1, k + 1]) if (p[j] > p[k]) k = j; found.push({ ...measure(k), f: tf, want: ta }); }
  else if (R.type === 'sor' || R.S.type === 'auto') for (let k = 3; k < n - 3; k++) { if (f[k] < R.band[0] || f[k] > R.band[1] || !(p[k] > p[k - 1] && p[k] >= p[k + 1])) continue; const bg = bgAt(k); if (!(p[k] > 10 * bg)) continue; let w = 1; for (let j = k - 1; p[j] - bg > 0.25 * (p[k] - bg) && w < 9; j--) w++; for (let j = k + 1; p[j] - bg > 0.25 * (p[k] - bg) && w < 9; j++) w++; if (w <= 4 && (!R.demand || p[k] > 4 * R.demand[k])) found.push(measure(k)); }
  const total = 2 * D.bandRms(f, p, ...R.band) ** 2; if (!given.length) for (let i = found.length - 1; i >= 0; i--) { const hum = [50, 60].some(b => Math.abs(found[i].f - b * Math.round(found[i].f / b)) <= df); if (found[i].amp ** 2 < (hum ? 0.05 : 0.01) * total) found.splice(i, 1); }
  R.locked = harmonic(found.map(t => t.f), df);
  R.tones = found; if (found.length) { if (R.type === 'random' && !given.length) R.guessedTones = true; R.type = 'sor'; }
};
/* Tones whose frequencies cancel four at a time (3:1, a+b=c+d, …) are phase-locked, and then kurtosis depends on their phases. */
const harmonic = (f, tol) => { for (let a = 0; a < f.length; a++) for (let b = a; b < f.length; b++) for (let c = b; c < f.length; c++) for (let d = 0; d < f.length; d++) { if (a !== d && b !== d && c !== d && Math.abs(f[a] + f[b] + f[c] - f[d]) < tol) return true; if (d > c && Math.abs(f[a] + f[d] - f[b] - f[c]) < tol && !(a === b && c === d)) return true; if (b > a && c > b && (Math.abs(2 * f[b] - f[a] - f[c]) < tol)) return true; } return false; };
/* Independent parts add their fourth cumulants: each sine of mean square s contributes −1.5 s². */
const toneKurt = (R, c) => { const p = R.psd[c]; if (!p) return 3; const df = R.f[2] - R.f[1]; let tot = 0, q = 0; for (let i = 1; i < p.length; i++) tot += (p[i] || 0) * df; for (const t of R.tones) { const bg = D.median([...p.slice(Math.max(1, t.k - 20), Math.max(1, t.k - 4)), ...p.slice(t.k + 5, t.k + 21)]); let s = 0; for (let i = Math.max(1, t.k - 3); i <= t.k + 3; i++) s += Math.max(0, p[i] - bg) * df; q += s * s; } return tot > 0 ? 3 - 1.5 * q / (tot * tot) : 3; };

const shock = async (R, T, S, x) => {
  const fs = T.fs, Q = Number(S.Q) || 10, len = x[0].length / fs, lo = Math.max(1, 1 / len / 2), hi = Math.min(fs / 6, 10000), fns = D.octaves(T.shock && T.shock.srsF ? T.shock.srsF[0] : lo, T.shock && T.shock.srsF ? T.shock.srsF[T.shock.srsF.length - 1] : hi, 6);
  R.shock = { Q, srsF: T.shock && T.shock.srsF ? T.shock.srsF : fns, ch: [] };
  for (let c = 0; c < x.length; c++) { const p = D.pulse(x[c], fs), si = A.accelSI(S.units[c]) || 1; R.shock.ch.push({ ...p, dv: p.area * si, srs: D.srs(x[c], fs, R.shock.srsF, Q).max }); }
  if (T.shock && T.shock.demand) { const d = D.pulse(T.shock.demand, fs); R.shock.demand = { ...d, dv: d.area * (A.accelSI(S.units[R.ref]) || 1), srs: D.srs(T.shock.demand, fs, R.shock.srsF, Q).max }; }
};

/* What a window reads from an ideal profile: each line collects its neighbours, so the first and last line of a sharp band read low (−0.8 dB with Hann). */
const windowed = (d, name, N) => {
  const w = D.window(name, N), g = []; for (let k = 0; k <= 4; k++) { let re = 0, im = 0; for (let i = 0; i < N; i++) { re += w[i] * Math.cos(2 * Math.PI * k * i / N); im += w[i] * Math.sin(2 * Math.PI * k * i / N); } g.push(re * re + im * im); }
  const tot = g[0] + 2 * (g[1] + g[2] + g[3] + g[4]); return d.map((v, i) => { let s = 0; for (let k = -4; k <= 4; k++) s += (d[i + k] || 0) * g[Math.abs(k)]; return s / tot; });
};
const compliance = R => {
  const o = R.sine ? { f: R.sine.f, y: R.sine.control, d: R.sine.demand, hi: R.sine.hi, lo: R.sine.lo, ahi: R.sine.ahi, alo: R.sine.alo, k: 20 } : R.demand ? { f: R.f, y: R.control, d: R.demand, hi: R.hi, lo: R.lo, ahi: R.ahi, alo: R.alo, k: 10 } : null;
  if (!o || !o.d || !o.y) return; const seen = o.k === 10 && R.sp && !R.storedPsd ? windowed(o.d, R.S.window, R.sp.N) : null, dev = [], out = [], ab = [], tone = i => o.k === 10 && R.tones && R.tones.some(t => Math.abs(t.k - i) <= 4); let w = null, n = 0;
  for (let i = 0; i < o.f.length; i++) { if (!(o.d[i] > 0) || !(o.f[i] >= R.band[0] - 1e-6 && o.f[i] <= R.band[1] + 1e-6) || tone(i)) { dev.push(NaN); continue; } n++; const fixed = seen ? o.y[i] * o.d[i] / seen[i] : o.y[i], e = o.k * Math.log10(fixed / o.d[i]); dev.push(e); if (!w || Math.abs(e) > Math.abs(w.e)) w = { e, f: o.f[i] }; if (o.hi && (fixed > o.hi[i] || fixed < o.lo[i])) out.push(o.f[i]); if (o.ahi && (fixed > o.ahi[i] || fixed < o.alo[i])) ab.push(o.f[i]); }
  const mean = dev.filter(Number.isFinite), u = mean.reduce((a, b) => a + b, 0) / mean.length, sd = Math.sqrt(mean.reduce((a, b) => a + (b - u) ** 2, 0) / mean.length);
  R.comp = { hasTol: !!o.hi, f: o.f, dev, n, out, ab, worst: w, sd, mean: u };
  if (o.k === 10 && o.hi) { const i = dev.findIndex(Number.isFinite), up = db10(o.hi[i] / o.d[i]), dn = -db10(o.lo[i] / o.d[i]); R.comp.tol = [up, dn]; R.comp.expect = n * D.outOfTolChance(R.dof, up, dn); R.comp.impliedDof = 2 * (4.342945 / sd) ** 2; }
  if (o.k === 10) { const a = D.bandRms(R.f, R.control, ...R.band), b = D.bandRms(R.f, R.demand, ...R.band); R.comp.rms = a; R.comp.demandRms = b; R.comp.rmsDb = db20(a / b); }
};

/* Recompute what VibrationVIEW already computed, wherever the file holds both. */
const verify = R => {
  const { T } = R, s = T.stored, add = (what, ours, theirs, unit = '') => { if (Number.isFinite(ours) && Number.isFinite(theirs) && theirs !== 0) R.checks.push({ what, ours, theirs, unit, err: ours / theirs - 1 }); };
  if (R.S.scale.some(v => Number(v) !== 1)) return; const G = 9.80665 / 0.0254;
  if (T.type === 'random' && T.spec && T.spec.demand) { const { f, demand, control } = T.spec, df = f[2] - f[1], b = [...f.keys()].filter(i => demand[i] > 0), lo = f[b[0]], hi = f[b[b.length - 1]];
    if (s.demand_rms) { add('Demand level', D.bandRms(f, demand), s.demand_rms, 'G RMS'); add('Demand velocity', D.bandRms(f, demand, 1, Infinity, -1, G), s.demand_velocity, 'in/s RMS'); add('Demand displacement (6σ)', 6 * D.bandRms(f, demand, 1, Infinity, -2, G), s.demand_disp_pp, 'in pk-pk'); add('Control level, demand band ± one line', D.bandRms(f, control, lo - 1.01 * df, hi + 1.01 * df), s.control_rms, 'G RMS'); } }
  if (T.type === 'shock' && T.shock && T.shock.srs) { const r = D.srs(T.shock.control, T.fs, T.shock.srsF, 10).max; let w = 0; r.forEach((v, i) => { if (Math.abs(v / T.shock.srs[i] - 1) > Math.abs(r[w] / T.shock.srs[w] - 1)) w = i; }); if (Math.abs(r[w] / T.shock.srs[w] - 1) < 0.05) add(`Shock response spectrum, worst of ${r.length} points (${hz(T.shock.srsF[w])})`, r[w], T.shock.srs[w], 'G'); }
  if (T.type === 'sine' && T.wave && T.hist && T.hist.f && s.curr_accel) { /* the saved block is a pure tone: its fitted amplitude should equal the tracked level */
    const x = T.wave[R.ref], f = T.hist.f[T.hist.f.length - 1], n = x.length, amp = fr => { let re = 0, im = 0, w = 0; for (let i = 0; i < n; i++) { const h = .5 - .5 * Math.cos(2 * Math.PI * (i + .5) / n), a = 2 * Math.PI * fr * i / T.fs; re += x[i] * h * Math.cos(a); im += x[i] * h * Math.sin(a); w += h; } return 2 * Math.hypot(re, im) / w; }; let best = 0; for (let k = -40; k <= 40; k++) best = Math.max(best, amp(f * (1 + k * 1e-4))); add('Sine level from the saved waveform (sweep still moving)', best, s.curr_accel[R.ref], 'G peak'); }
};

/* ---------- findings ---------- */
const findings = R => {
  const F = R.findings, { S, T, ch, ref } = R, nm = c => S.names[c], add = (sev, area, title, detail, next, x = {}) => F.push({ sev, area, title, detail, next, ...x }), live = ch.filter(o => o.on && !o.dead), cp = R.comp;
  /* control */
  if (cp && R.type !== 'shock') {
    const near = l => l.length === 1 ? hz(l[0]) : `${hz(l[0])} to ${hz(l[l.length - 1])}`;
    if (cp.ab.length) add('act', 'Control', `Control crossed the abort limit on ${cp.ab.length} of ${cp.n} lines`, `Worst line is ${sdb(cp.worst.e)} from demand at ${hz(cp.worst.f)}. Affected lines: ${near(cp.ab)}.`, 'Check the fixture and control accelerometer near that frequency before trusting this run.', { f: cp.worst.f });
    if (cp.out.length && cp.out.length > cp.ab.length) {
      const e = cp.expect, chance = e !== undefined && D.gammaP(cp.out.length, e) > 0.01; // Poisson: P(at least this many by luck)
      if (e === undefined) add('check', 'Control', `${cp.out.length} of ${cp.n} points are outside tolerance`, `Worst is ${sdb(cp.worst.e)} at ${hz(cp.worst.f)}; range ${near(cp.out)}.`, 'Slow the sweep or adjust compression through that range.', { f: cp.worst.f });
      else if (chance) add('note', 'Control', `${cp.out.length} ${cp.out.length > 1 ? 'lines are' : 'line is'} outside tolerance, which averaging alone can produce`, `At ${Math.round(R.dof)} degrees of freedom a perfectly controlled test shows ${fx(e, 2)} of ${cp.n} lines outside +${cp.tol[0].toFixed(1)}/−${cp.tol[1].toFixed(1)} dB on average. Worst is ${sdb(cp.worst.e)} at ${hz(cp.worst.f)}.`, 'Average for longer before treating this as a control problem.', { f: cp.worst.f });
      else add('check', 'Control', `${cp.out.length} of ${cp.n} lines ${cp.out.length > 1 ? 'are' : 'is'} outside tolerance, more than chance explains`, `Averaging at ${Math.round(R.dof)} degrees of freedom accounts for about ${e < 0.05 ? 'none' : fx(e, 2)}. Worst is ${sdb(cp.worst.e)} at ${hz(cp.worst.f)}.`, 'Look for a resonance or anti-resonance at the control point there.', { f: cp.worst.f });
    }
    if (!cp.out.length && !cp.ab.length && cp.hasTol) add('pass', 'Control', `Control stayed inside tolerance on all ${cp.n} ${R.type === 'sine' ? 'points' : 'lines'}`, `Worst ${R.type === 'sine' ? 'point' : 'line'} is ${sdb(cp.worst.e)} at ${hz(cp.worst.f)}.${cp.rmsDb !== undefined ? ` Overall level is ${fx(cp.rms, 4)} G RMS against ${fx(cp.demandRms, 4)} demanded (${sdb(cp.rmsDb)}).` : ''}`, '');
    if (cp.rmsDb !== undefined && Math.abs(cp.rmsDb) > 1) add('check', 'Control', `Overall level is ${sdb(cp.rmsDb)} from demand`, `${fx(cp.rms, 4)} G RMS measured, ${fx(cp.demandRms, 4)} G RMS demanded in ${hz(R.band[0])} to ${hz(R.band[1])}.`, 'Confirm the test was at full level and the sensitivity is right.');
  } else if (R.rand && !R.demand && R.control) add('note', 'Setup', 'No demand profile, so tolerance was not judged', 'A recording does not carry the test profile.', 'Enter the breakpoints in Setup, or open the matching .vrd file and copy its profile.');
  if (R.tones && R.tones.length) {
    const t = R.tones, given = t.some(q => q.want); add('note', 'Control', given ? `${t.length} sine ${t.length > 1 ? 'tones ride' : 'tone rides'} on the random background` : `This looks like sine-on-random, with ${t.length > 1 ? 'tones' : 'a tone'} at ${t.slice(0, 5).map(q => hz(q.f)).join(', ')}`, `Measured ${t.slice(0, 6).map(q => `${fx(q.amp)} G peak at ${hz(q.f)}`).join('; ')}. Lines next to a tone are left out of the random tolerance check.`, given ? '' : 'Enter the tone frequencies and levels in Setup to check them. If these are not tones, set the type to Random.', { f: t[0].f });
    for (const q of t) if (q.want) { const e = db20(q.amp / q.want); if (Math.abs(e) > 1.5) add(Math.abs(e) > 3 ? 'act' : 'check', 'Control', `The ${hz(q.f)} tone is ${sdb(e)} from its level`, `${fx(q.amp)} G peak measured, ${fx(q.want)} G peak asked for.`, 'If this tone sweeps, an averaged spectrum smears it and reads low. Check it against a recording.', { f: q.f }); }
  }
  for (const k of S.concerns || []) add('note', 'Photo', k.title, k.why || '', k.next || 'Seen in a setup photo by Claude. Confirm on the bench.');
  if (T.stop && !/complete|normal|finish/i.test(T.stop)) add(/abort|limit|error|fail|lost|exceed/i.test(T.stop) ? 'act' : 'note', 'Setup', `The run ended with “${T.stop}”`, T.profile ? `Profile: ${T.profile}.` : '', /button/i.test(T.stop) ? 'Someone stopped it by hand. Check the time at level against the test plan.' : 'Find out why before counting this run.');
  if (R.offLevel) add('check', 'Setup', 'The saved channel spectra are not from full level', `${nm(ref)} reads ${fx(R.offLevel.ch)} G RMS while the control trace reads ${fx(R.offLevel.control, 4)} G RMS. VibrationVIEW kept updating the inputs after the stop.`, 'Use the level and kurtosis histories here. For transfer functions, open a .vfw recording or a file saved while running.');
  /* channels */
  const dead = ch.filter(o => o.dead && o.on); if (dead.length) add('check', 'Channels', `${dead.map(o => o.name).join(', ')} ${dead.length > 1 ? 'look' : 'looks'} unconnected`, `Signal is under 2% of ${nm(ref)} and unrelated to it${dead.some(o => T.channels[o.c].sens === 10) ? ', and the sensitivity is a round 10 mV/G' : ''}.`, 'Check cable, sensor power and channel setup, or switch the channel off in Setup.');
  if (R.full) for (const o of live) {
    if (o.clip && o.clip.runs && o.crest > 1.6) add('act', 'Channels', `${o.name} is clipped`, `${o.clip.hi + o.clip.lo} samples sit flat at the limit (${fx(o.max)} and ${fx(o.min)} ${o.unit}).`, 'Raise the input range or fit a lower-sensitivity sensor. Peaks, kurtosis and SRS from this channel are too low.', { c: o.c });
    if (Math.abs(o.mean) > 0.2 * o.rms && R.type !== 'shock') add('check', 'Channels', `${o.name} has a DC offset of ${fx(o.mean)} ${o.unit}`, `That is ${(100 * Math.abs(o.mean) / o.rms).toFixed(0)}% of its RMS. Statistics here are taken about the mean.`, 'Check the sensor’s bias voltage and warm-up time.', { c: o.c });
    if (o.roll && o.roll.rms.length > 5 && R.rand) { const a = o.roll.rms, m = D.median(a), q = a.length >> 2, d = db20(D.median(a.slice(-q || -1)) / D.median(a.slice(0, q || 1))); if (Math.abs(d) > 1) add('check', 'Channels', `${o.name} drifted ${sdb(d)} during the record`, `Median RMS went from ${fx(D.median(a.slice(0, q || 1)))} to ${fx(D.median(a.slice(-q || -1)))} ${o.unit}.`, 'Trim start-up and shutdown, or look for loosening if the level was steady.', { c: o.c }); }
  }
  /* mains hum: a narrow line well above its neighbours that the reference does not share */
  if (R.full && R.sp && R.rand) for (const o of live) for (const base of [50, 60]) { const p = R.psd[o.c], k = Math.round(base / R.sp.df); if (k < 6 || k > p.length - 8 || base < R.band[0]) continue; const near = [...p.slice(k - 6, k - 2), ...p.slice(k + 3, k + 7)], r = Math.max(p[k - 1], p[k], p[k + 1]) / D.median(near), q = R.psd[ref], rr = Math.max(q[k - 1], q[k], q[k + 1]) / D.median([...q.slice(k - 6, k - 2), ...q.slice(k + 3, k + 7)]); if (r > 6 && (o.c === ref || r > 3 * rr)) add('check', 'Channels', `${o.name} shows ${base} Hz mains pickup`, `The line stands ${sdb(db10(r))} above its neighbours.`, 'Check for a ground loop; isolate the sensor base.', { c: o.c, f: base }); }
  /* kurtosis */
  if (R.rand) {
    const o = ch[ref], k = o.kurt, want = Number(S.kurt) || 0;
    if (Number.isFinite(k)) {
      const se = o.kurtSE, tail = Number.isFinite(se) ? ` ± ${fx(1.96 * se, 2)}` : '';
      if (want) { const off = Math.abs(k - want), lim = Math.max(0.1 * want, Number.isFinite(se) ? 2 * se : 0); add(off > lim ? 'check' : 'pass', 'Kurtosis', `Control kurtosis is ${fx(k)}${off > lim ? `, not the ${fx(want)} you asked for` : `, on target (${fx(want)})`}`, `Measured ${fx(k, 4)}${tail} from ${o.kurtFrom || 'the whole record'}.`, off > lim ? 'Check the Kurtosion setting, transition frequency and amplifier headroom.' : '', { c: ref }); }
      else if (R.locked) add('note', 'Kurtosis', `Control kurtosis is ${fx(k)}, with harmonically related tones`, `Independent tones at this level would give ${fx(o.k0)}. These are locked together, so the value depends on their relative phase and is not judged.`, 'Compare it with an earlier good run of the same profile.', { c: ref });
      else if (R.tones && R.tones.length) { const d = k - o.k0; add(Math.abs(d) > 0.3 && !(Math.abs(o.z) < 4) ? 'check' : 'pass', 'Kurtosis', `Control kurtosis is ${fx(k)}; tones at this level predict ${fx(o.k0)}`, 'A sine alone has kurtosis 1.5 and Gaussian random has 3, so sine-on-random belongs in between.', Math.abs(d) > 0.3 && !(Math.abs(o.z) < 4) ? (d > 0 ? 'Higher than predicted: look for impacts, or a background with added kurtosis.' : 'Lower than predicted: look for clipped peaks or an unlisted tone.') : '', { c: ref }); }
      else if (o.z > 4 && k > 3.2) add('note', 'Kurtosis', `Control is peakier than Gaussian: kurtosis ${fx(k)}${tail}`, `A Gaussian record this long would land within ±${fx(1.96 * o.gaussSE, 2)} of 3.`, 'If that was not intended, look for impacts or rattles. If it was, enter the target in Setup.', { c: ref });
      else if (o.z < -4 && k < 2.8) add('check', 'Kurtosis', `Control peaks are cut short: kurtosis ${fx(k)}${tail}`, `Below 3 means sigma clipping, amplifier saturation, or a tone in the signal. ${o.expect && Number.isFinite(o.crest) ? `Largest peak is ${fx(o.crest)}σ where about ${fx(o.expect.mean)}σ is expected.` : ''}`, 'Check the drive’s sigma-clipping setting and amplifier headroom.', { c: ref });
      else add('pass', 'Kurtosis', `Control is Gaussian: kurtosis ${fx(k)}${tail}`, Number.isFinite(o.gaussSE) ? `Within the ±${fx(1.96 * o.gaussSE, 2)} scatter around 3 expected for a record this long.` : `Taken from the ${o.kurtFrom}.`, '', { c: ref });
      for (const r of live) { if (r.c === ref || !Number.isFinite(r.kurt) || !R.full) continue; const s = Math.hypot(r.kurtSE, se), d = r.kurt - k; if (d > 4 * s && d > 0.5) add('act', 'Kurtosis', `${r.name} is peakier than the input that drives it`, `Kurtosis ${fx(r.kurt)} against ${fx(k)} at ${nm(ref)}. A linear structure lowers kurtosis or keeps it; it does not add peaks.`, 'Look for looseness, rattle or contact near that sensor. Compare its peaks in the time view.', { c: r.c }); }
      const m = R.modes.filter(m => Number.isFinite(m.kurtIn)).sort((a, b) => b.gain - a.gain)[0];
      if (m && k > 3.5) { const kept = (m.kurtIn - 3) / (k - 3); add(kept < 0.5 ? 'check' : 'pass', 'Kurtosis', kept < 0.5 ? `Only ${Math.max(0, Math.round(100 * kept))}% of the added kurtosis reaches the ${hz(m.fn)} resonance` : `The added kurtosis reaches the ${hz(m.fn)} resonance`, `Input kurtosis is ${fx(k)}. After a resonance with Q ${fx(m.Q)} it is ${fx(m.kurtIn)}; ${kept < 0.5 ? 'the narrow filter averages the peaks back towards Gaussian' : 'the peaks last long enough to build up there'}.`, kept < 0.5 ? `The part sees nearly Gaussian loading. Lower the transition frequency below about ${hz(m.fn / m.Q)} (the resonance bandwidth) and repeat.` : '', { c: m.c, f: m.fn }); }
    }
  }
  /* phase */
  for (const o of live) {
    if (o.inverted) add('act', 'Phase', `${o.name} reads upside down`, `It sits ${Math.abs(o.lowPhase).toFixed(0)}° from ${nm(ref)} between ${hz(o.lowBand[0])} and ${hz(o.lowBand[1])}, below its first resonance, where a stiff path should move together.`, 'Check the sensor’s direction, then tick Invert for this channel in Setup. If it is a control-average input, its signal is cancelling the others.', { c: o.c });
    if (o.lag && Math.abs(o.lag.delay) > 1.5 / T.fs && Math.abs(o.lag.delay) * R.band[1] * 360 > 10) add('check', 'Phase', `${o.name} is ${o.lag.delay > 0 ? 'late' : 'early'} by ${fx(Math.abs(o.lag.delay) * 1e6)} µs`, `Its phase falls in a straight line with frequency, which is a time shift. It adds ${fx(Math.abs(o.lag.delay) * R.band[1] * 360)}° at ${hz(R.band[1])}.`, 'Look for different filters or a second recorder on that channel. Correct it before comparing phases.', { c: o.c });
    if (o.lowCoh > 0.2 && R.full && R.rand && !o.dead) add('check', 'Phase', `${o.name} follows ${nm(ref)} poorly over ${(100 * o.lowCoh).toFixed(0)}% of the band`, `Median coherence is ${fx(o.coh, 2)}. Phase and gain are uncertain where it is under 0.8.`, 'Suspect another vibration source, looseness, cross-axis motion or a weak signal.', { c: o.c });
  }
  const seen = new Set(); if (C2(R)) for (const m of [...R.modes].sort((a, b) => b.gain - a.gain).slice(0, 4)) for (const q of live) { if (q.c === m.c || q.c === ref || q.inverted || ch[m.c].inverted || !sameAxis(S, m.c, q.c)) continue; const h = A.phaseAt(R, q.c, m.fn); if (!h || !Number.isFinite(h.p) || !Number.isFinite(m.phase)) continue; const g = h.g, p = D.wrap180(h.p - m.phase), key = [m.c, q.c].sort().join() + Math.round(Math.log2(m.fn) * 8); if (Math.abs(p) > 120 && g > 0.5 && !seen.has(key)) { seen.add(key); add('note', 'Phase', `${nm(m.c)} and ${q.name} move in opposite directions at ${hz(m.fn)}`, `They are ${Math.abs(p).toFixed(0)}° apart with gains of ${fx(m.gain)} and ${fx(g)}. That is a bending or rocking shape, not a rigid bounce.`, 'Parts between those points take the bending. Put a sensor at the expected node to confirm.', { c: m.c, f: m.fn }); } }
  /* resonances */
  const big = [...R.modes].sort((a, b) => b.gain - a.gain).slice(0, 5);
  for (const m of big.filter(m => !(m.gain > 1.5 && ['fixture', 'table'].includes(S.roles[m.c]))).slice(0, 4)) add('note', 'Resonance', `${nm(m.c)} resonates at ${hz(m.fn)}, amplifying ${fx(m.gain)}×`, `Q is ${fx(m.Q)} (${fx(50 / m.Q, 2)}% damping)${Number.isFinite(m.phase) && R.H[m.c].phase ? `, phase there is ${deg(m.phase)}` : ''}.`, m.gain > 5 ? 'Check fatigue margin at this frequency, and consider response limiting.' : '', { c: m.c, f: m.fn });
  const coarse = big.filter(m => m.lines < 4 && R.sp && R.type !== 'sine'); if (coarse.length) add('check', 'Resonance', `Frequency lines are too coarse for ${coarse.length > 1 ? coarse.length + ' resonances' : 'the ' + hz(coarse[0].fn) + ' resonance'}`, `Its half-power width covers ${fx(coarse[0].lines, 2)} lines of ${fx(R.sp.df)} Hz. Below about 4, Q and peak gain read low.`, 'Use more lines in Spectra, if the record is long enough.', { f: coarse[0].fn });
  /* what the setup says each sensor is for */
  for (const m of R.modes.filter(m => (S.roles[m.c] === 'fixture' || S.roles[m.c] === 'table') && m.gain > 1.5).slice(0, 3)) add('check', 'Setup', `The ${S.roles[m.c]} itself resonates at ${hz(m.fn)}, inside the test band`, `${nm(m.c)} moves ${fx(m.gain)}× the control point, so parts mounted near it do not see the specified input there. Q is ${fx(m.Q)}.`, 'Stiffen the fixture, move the control sensor, or average several control points.', { c: m.c, f: m.fn });
  if (S.driveAxis && !R.shock) for (const o of live) { const ax = S.axes[o.c], H = R.H[o.c]; if (!ax || ax === S.driveAxis || o.c === ref || !H || !R.band) continue; const y = D.mag(H), ok = [...H.f.keys()].filter(i => H.f[i] >= R.band[0] && H.f[i] <= R.band[1] && Number.isFinite(y[i])); if (!ok.length) continue; let w = ok[0]; for (const i of ok) if (y[i] > y[w]) w = i; const over = ok.filter(i => y[i] > 0.45).length / ok.length, mount = ['control', 'table', 'fixture'].includes(S.roles[o.c]);
    add(mount && over > 0.02 ? 'check' : 'note', 'Setup', `Cross-axis motion at ${o.name} reaches ${Math.round(100 * y[w])}% of the ${S.driveAxis} input, at ${hz(H.f[w])}`, `It is above 45% over ${(100 * over).toFixed(0)}% of the band.${mount ? ' MIL-STD-810 method 514 guidance is to keep it under 0.45× the drive axis at the mounting points; confirm in the revision you test to.' : ''}`, mount && over > 0.02 ? 'Check that the load is centred on the armature and the slip table bearings are sound.' : '', { c: o.c, f: H.f[w] }); }
  /* sine quality */
  if (R.sine && R.sine.thd) { const o = ch[ref]; if (o.thd > 10) add('check', 'Control', `Control distortion reaches ${fx(o.thd)}% at ${hz(o.thdF)}`, 'Harmonics 2 to 5 relative to the drive frequency.', 'Above about 10%, an unfiltered control signal under-tests the part. Use a tracking filter, and check for looseness near this frequency.', { f: o.thdF }); else add('pass', 'Control', `Control distortion stays under ${fx(Math.max(o.thd, 0.1), 2)}%`, `Highest at ${hz(o.thdF)}.`, ''); }
  /* averaging */
  if (R.sp && R.full && R.rand) { const ci = D.psdCI(R.dof), h = db10(ci.hi), l = db10(ci.lo); add(h > 1.5 ? 'check' : 'pass', 'Accuracy', `Each spectrum line is good to ${sdb(l)} / ${sdb(h)}`, `95% limits from ${Math.round(R.dof)} degrees of freedom (${R.sp.K} frames of ${fx(R.sp.N / R.fs)} s).`, h > 1.5 ? 'Use fewer lines or a longer record for steadier spectra.' : ''); }
  if (R.rand && !R.full) { const sn = R.H.some(H => H && H.snap); add('note', 'Accuracy', sn ? 'Phase here is indicative only' : 'This file holds no usable phase', sn ? `A random data file keeps ${fx(R.seconds * 1000)} ms of waveform. That gives ${R.sp.K} short averages at ${fx(R.sp.df)} Hz spacing. Levels, spectra and kurtosis are fully averaged.` : 'It stores averaged spectra, and the waveform it keeps was not taken at level.', 'Record with RecorderVIEW during the run and open the .vfw for precise phase and coherence. Sine sweep files (.vsd) already store phase.'); }
  /* shock */
  if (R.shock) { const s = R.shock.ch[ref], d = R.shock.demand;
    if (d) { const e = 100 * (Math.abs(s.peak) / Math.abs(d.peak) - 1), v = 100 * (s.dv / d.dv - 1); add(Math.abs(e) > 15 || Math.abs(v) > 10 ? 'check' : 'pass', 'Control', `Pulse peaked at ${fx(Math.abs(s.peak))} G, ${pct(e)} from demand`, `Width ${fx(s.width * 1000)} ms against ${fx(d.width * 1000)} ms, velocity change ${fx(s.dv)} m/s against ${fx(d.dv)} m/s (${pct(v)}), all at 10% of peak.`, Math.abs(e) > 15 || Math.abs(v) > 10 ? 'Run equalisation again. Shock standards commonly allow about ±15 to 20% on peak and ±10 to 15% on velocity change; check yours.' : ''); }
    else add('note', 'Shock', `${nm(ref)} peaked at ${fx(Math.abs(s.peak))} ${ch[ref].unit}`, `Pulse width ${fx(s.width * 1000)} ms at 10% of peak, velocity change ${fx(s.dv)} m/s.`, 'Compare its response spectrum with your specification below.');
    for (const o of ch) { if (o.c === ref || !o.on) continue; const q = R.shock.ch[o.c], g = Math.abs(q.peak / s.peak); if (g < 0.02) { o.dead = true; continue; } if (g > 1.2) add('note', 'Shock', `${o.name} sees ${fx(g)}× the input peak`, `${fx(Math.abs(q.peak))} ${o.unit}, ${fx((q.t - s.t) * 1000)} ms after ${nm(ref)}.`, 'Its natural period is close to the pulse length. A stiffer mount lowers this.', { c: o.c }); }
    const dd = ch.filter(o => o.dead && o.on); if (dd.length && !dead.length) add('check', 'Channels', `${dd.map(o => o.name).join(', ')} ${dd.length > 1 ? 'look' : 'looks'} unconnected`, `Peak is under 2% of ${nm(ref)}.`, 'Check cable, sensor power and channel setup.');
    if (R.fs && R.shock.srsF[R.shock.srsF.length - 1] > R.fs / 10) add('note', 'Accuracy', `The top of the response spectrum is near the sampling limit`, `Above ${hz(R.fs / 10)} there are fewer than 10 samples per cycle, so peaks can read low.`, 'Record faster if you need accurate values up there.'); }
  for (const n of T.notes) add('note', 'Setup', n.split('. ')[0].replace(/\.$/, ''), n.split('. ').slice(1).join('. '), '');
  const rank = { act: 0, check: 1, note: 2, pass: 3 }; F.sort((a, b) => rank[a.sev] - rank[b.sev]);
};
const C2 = R => R.C > 2 && R.type !== 'shock';

/* ---------- a series of tests ---------- */
A.compare = (rs, opt = {}) => {
  const kin = rs.filter(R => R.type === rs[0].type), base = rs[0], out = { rows: [], findings: [], modes: [] }, F = out.findings, last = rs[rs.length - 1], nm = R => R.S.title || R.T.name;
  const find = (R, name, c) => { const i = R.names.indexOf(name); return i >= 0 ? i : c < R.C && !R.names.some(n => base.names.includes(n)) ? c : -1; };
  base.ch.forEach((o, c) => {
    const idx = rs.map(R => find(R, o.name, c)), cs = rs.map((R, i) => idx[i] >= 0 ? R.ch[idx[i]] : null); if (cs.some(v => !v) || cs.every(v => v.dead || !v.on)) return;
    out.rows.push({ name: o.name, unit: o.unit, c: idx, rms: cs.map((v, i) => rs[i].sine ? v.sinePeak : v.rms), kurt: cs.map((v, i) => rs[i].rand ? v.kurt : NaN), kurtSE: cs.map(v => v.kurtSE), crest: cs.map(v => v.crest) });
    for (const m of base.modes.filter(m => m.c === c)) {
      const tr = rs.map((R, i) => i ? R.modes.filter(q => q.c === idx[i] && Math.abs(Math.log2(q.fn / m.fn)) < 0.35).sort((a, b) => Math.abs(Math.log(a.fn / m.fn)) + 0.3 * Math.abs(Math.log(a.gain / m.gain)) - Math.abs(Math.log(b.fn / m.fn)) - 0.3 * Math.abs(Math.log(b.gain / m.gain)))[0] || null : m);
      out.modes.push({ name: o.name, c, tr }); const e = tr[tr.length - 1]; if (!e) { if (m.gain > 2 && rs.length > 1) F.push({ sev: 'check', area: 'Series', title: `The ${hz(m.fn)} resonance of ${o.name} is gone in ${nm(last)}`, detail: `It amplified ${fx(m.gain)}× in ${nm(base)}.`, next: 'Check the sensor and mounting first, then inspect the part.' }); continue; }
      const d = 100 * (e.fn / m.fn - 1), res = 100 * Math.max(0.005, 0.5 * m.fn / Math.max(1, m.Q) / Math.max(1, m.lines) / m.fn), q = 100 * (e.Q / m.Q - 1);
      if (Math.abs(d) > Math.max(1, res)) F.push({ sev: Math.abs(d) >= (opt.shift || 5) ? 'act' : 'check', area: 'Series', title: `${o.name} resonance ${d < 0 ? 'fell' : 'rose'} ${pct(Math.abs(d)).slice(1)}, from ${hz(m.fn)} to ${hz(e.fn)}`, detail: `${d < 0 ? 'For the same mass, stiffness is now' : 'Stiffness over mass changed to'} about ${Math.round(100 * (e.fn / m.fn) ** 2)}% of the first run${Number.isFinite(q) && Math.abs(q) > 15 ? `, and Q went from ${fx(m.Q)} to ${fx(e.Q)}` : ''}.`, next: d < 0 ? 'A falling frequency is the usual sign of a crack, a loosening joint or a softening mount. Inspect before continuing.' : 'A rising frequency suggests added stiffness or lost mass. Check that the setup was the same.', c, f: e.fn });
    }
    const a = cs[0], b = cs[rs.indexOf(kin[kin.length - 1])], dk = b.kurt - a.kurt, s = Math.hypot(a.kurtSE || 0, b.kurtSE || 0); if (c !== base.ref && s && Math.abs(dk) > 4 * s && Math.abs(dk) > 0.5 && base.rand) F.push({ sev: dk > 0 ? 'act' : 'note', area: 'Series', title: `${o.name} kurtosis went from ${fx(a.kurt)} to ${fx(b.kurt)}`, detail: `The change is ${fx(Math.abs(dk) / s, 2)} times its sampling error, more than chance explains.`, next: dk > 0 ? 'Growing kurtosis at constant level usually means new impacts: looseness, wear or a crack opening and closing.' : '', c });
  });
  const lv = out.rows.find(r => r.c[0] === base.ref); if (lv && kin.length > 1 && lv.rms.every(v => v > 0)) { const d = lv.rms.filter((_, i) => rs[i].type === base.type).map(v => db20(v / lv.rms[0])), w = d.reduce((a, b) => Math.abs(b) > Math.abs(a) ? b : a, 0); F.push(Math.abs(w) > 0.5 ? { sev: 'check', area: 'Series', title: `Input level varied by ${sdb(w)} across the ${base.type} tests`, detail: `At ${lv.name}. Response changes smaller than this may only reflect the input.`, next: 'Compare transfer functions rather than raw levels.' } : { sev: 'pass', area: 'Series', title: `Input level repeated within ${Math.max(0.01, Math.abs(w)).toFixed(2)} dB across the ${base.type} tests`, detail: `At ${lv.name}, so response changes come from the part, not the drive.`, next: '' }); }
  if (new Set(rs.map(r => r.type)).size > 1) F.push({ sev: 'note', area: 'Series', title: 'Level and kurtosis are compared only within the same test type', detail: `This series holds ${[...new Set(rs.map(r => ({ sor: 'sine-on-random', sine: 'sine sweep', fdr: 'field data', syscheck: 'system check' })[r.type] || r.type))].join(', ').replace(/, ([^,]*)$/, ' and $1')} tests. Resonances are compared across all of them.`, next: '' });
  if (!out.modes.length) F.push({ sev: 'note', area: 'Series', title: 'No resonance could be tracked across these tests', detail: 'The first test shows no clear peak, or its file holds no transfer data.', next: 'Open .vfw recordings with the same channel names.' });
  const rank = { act: 0, check: 1, note: 2, pass: 3 }; F.sort((a, b) => rank[a.sev] - rank[b.sev]); return out;
};
VA.analyze = A; if (typeof module !== 'undefined') module.exports = VA;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* node --test test/*.test.js        No packages needed. Reference answers: SciPy (reference.json) and VibrationVIEW's own sample files. */
'use strict';
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
require('../js/dsp.js'); require('../js/readers.js'); require('../js/analyze.js');
const { dsp: D, readers: R, analyze: A } = globalThis.VA, ref = JSON.parse(fs.readFileSync(path.join(__dirname, 'reference.json')));
const bytes = f => { const b = fs.readFileSync(path.join(__dirname, 'fixtures', f)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); };
const open = f => R.open(bytes(f), f), rel = (a, b) => Math.abs(a - b) / Math.max(Math.abs(b), 1e-300);
const near = (a, b, tol, what = '') => assert.ok(rel(a, b) <= tol || Math.abs(a - b) < 1e-300, `${what} got ${a}, want ${b} (${rel(a, b).toExponential(1)} > ${tol})`);
const all = (a, b, tol, what) => { const top = Math.max(...b.map(Math.abs)); b.forEach((v, i) => assert.ok(Math.abs(a[i] - v) <= tol * Math.max(Math.abs(v), 1e-7 * top), `${what}[${i}] got ${a[i]}, want ${v}`)); };
const every = (a, k) => Array.from(a).filter((_, i) => i % k === 0);
const raw = new Float32Array(bytes('two_channel.f32')), X = [0, 1].map(c => Float64Array.from({ length: raw.length / 2 }, (_, i) => raw[2 * i + c]));
let seed = 1; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return (seed + 0.5) / 4294967296; }, gauss = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());

test('averaged spectra match SciPy for every window', async () => {
  for (const w of Object.keys(ref.welch)) { const s = await D.spectra([X[0]], ref.fs, { N: 1024, window: w === 'boxcar' ? 'rectangular' : w }); all(every(s.gxx[0], 8), ref.welch[w], 1e-6, w); }
  const s = await D.spectra([X[1]], ref.fs, { N: 2048, overlap: 0.75 }); all(every(s.gxx[0], 16), ref.welch75, 1e-6, '75% overlap');
});
test('cross spectrum, phase sign and coherence match SciPy', async () => {
  const s = await D.spectra(X, ref.fs, { N: 1024, pairs: 'all' }), p = s.pairs.get(1), H = D.frf(s, 0, 1);
  all(every(p.re, 8), ref.csd_re, 1e-5, 'csd re'); all(every(p.im, 8), ref.csd_im, 1e-5, 'csd im'); all(every(H.coh, 8).slice(1), ref.coh.slice(1), 1e-5, 'coherence');
  const back = D.frf(s, 1, 0), i = 60; near(Math.atan2(back.im[i], back.re[i]), -Math.atan2(H.im[i], H.re[i]), 1e-12, 'phase reverses when the reference is swapped');
});
test('mean, RMS, skewness, kurtosis and peak match SciPy', () => X.forEach((x, c) => { const s = D.stats(x), [m, sd, sk, k, pk] = ref.stats[c]; assert.ok(Math.abs(s.mean - m) < 1e-15); near(s.rms, sd, 1e-12); near(s.skew, sk, 1e-9); near(s.kurt, k, 1e-12); near(s.peak, pk, 1e-12); }));
test('chi-square quantiles and incomplete gamma match SciPy', () => { for (const [k, q, v] of ref.chi2) near(D.chi2inv(q, k), v, 1e-9, `chi2 ${k} ${q}`); for (const [a, x, v] of ref.gammaP) assert.ok(Math.abs(D.gammaP(a, x) - v) < 1e-12, `P(${a},${x})`); });
test('shock response spectrum matches a fine-step ODE solution', () => { const fs = 100000, T = 0.011, x = Float64Array.from({ length: 1101 }, (_, i) => i / fs < T ? 10 * Math.sin(Math.PI * i / fs / T) : 0); for (const [f, Q, v] of ref.srs) near(D.srs(x, fs, [f], Q).max[0], v, 1e-3, `SRS ${f} Hz`); });

test('native .vrd/.vsd/.vkd/.vfd/.vyd: every checksum passes and data equals the official .mat export bit for bit', async () => {
  for (const [m, n, keys] of [['random_data_and_matlab.mat', 'random_data_and_matlab.vrd', ['spec', 'hist', 'pdf']], ['sine_data_and_matlab.mat', 'sine_data_and_matlab.vsd', ['sine', 'hist']], ['shock_data_for_matlab.mat', 'shock_data_for_matlab.vkd', ['hist']], ['fdr_for_matlab.mat', 'fdr_for_matlab.vfd', ['hist', 'pdf', 'spec']], ['syscheck_for_matlab.mat', 'syscheck_for_matlab.vyd', []]]) {
    const a = await open(m), b = await open(n); assert.equal(b.type, a.type); assert.ok(b.integrity.total > 500); assert.equal(b.channels.length, a.channels.length); near(b.fs, a.fs, 1e-9); let compared = 0;
    const same = (p, q, w) => { if (p == null || typeof p === 'number' || typeof p === 'string') return; assert.ok(q, w + ' missing'); if (Array.isArray(p)) return p.forEach((v, i) => same(v, q[i], w + i)); for (let i = 0; i < p.length; i++) if (Number.isFinite(p[i]) && p[i] !== q[i]) assert.fail(`${n} ${w}[${i}] ${q[i]} ≠ ${p[i]}`); compared += p.length; };
    same(a.wave, b.wave, 'wave'); for (const k of keys) for (const q of Object.keys(a[k])) same(a[k][q], b[k][q], k + '.' + q); assert.ok(compared > 5000);
  }
});
test('a damaged native file is refused, never half read', async () => {
  const b = bytes('random_data_and_matlab.vrd'); new Uint8Array(b)[30000] ^= 1; await assert.rejects(R.open(b, 'x.vrd'), /checksum/);
  await assert.rejects(R.open(bytes('random_data_and_matlab.vrd').slice(0, 200000), 'x.vrd'), /ends early/);
});
test('recomputed levels agree with the numbers VibrationVIEW stored', async () => {
  for (const [f, n] of [['random_data_and_matlab.vrd', 4], ['shock_data_for_matlab.mat', 1]]) { const T = await open(f), r = await A.run(T, A.defaults(T)); assert.equal(r.checks.length, n); for (const c of r.checks) assert.ok(Math.abs(c.err) < 5e-7, `${c.what}: ${c.ours} vs ${c.theirs}`); }
  const T = await open('sine_data_and_matlab.vsd'), r = await A.run(T, A.defaults(T)); assert.ok(Math.abs(r.checks[0].err) < 1e-3);
  assert.deepEqual(r.ch.map(c => !!c.dead), [false, true, true, true]);
});
test('VFW recording, MATLAB 5, UFF 58, WAV and text readers', async () => {
  const v = await open('recording.vfw'); assert.equal(v.wave[0].length, 15744); near(v.fs, 1999.9892578125, 1e-12); assert.equal(v.channels[0].label, 'Ch1');
  for (const f of ['v5.mat', 'v5z.mat']) { const V = await R.mat5(bytes(f)); assert.deepEqual([...V.channel.data], [0, 3, 6, 9, 1, 4, 7, 10, 2, 5, 8, 11]); assert.deepEqual([...V.i16.data], [1, -2, 3]); assert.equal(String.fromCharCode(...V.label1.data), 'Table Z'); }
  for (const f of ['ascii.uff', 'binary.uff']) { const T = await open(f); assert.equal(T.channels.length, 2); near(T.fs, ref.fs, 1e-5); T.wave.forEach((w, c) => ref.uff[c].forEach((q, i) => assert.ok(Math.abs(w[i] - q) < 1e-5 * 3, f))); }
  const C = R.text('Time (s);A [G];B [G]\n' + Array.from({ length: 50 }, (_, i) => `${(i / 1000).toFixed(3)};${(i * .5).toFixed(2)};-1,25`.replace(/\./g, ',')).join('\n'), 'eu.csv'); near(C.fs, 1000, 1e-9); assert.equal(C.wave[0][3], 1.5); assert.equal(C.wave[1][3], -1.25); assert.equal(C.channels[0].label, 'A');
  const P = R.text('Frequency (Hz),Demand,Control,Arm\n' + Array.from({ length: 40 }, (_, i) => `${20 + i},0.01,0.011,0.05`).join('\n'), 'psd.csv'); assert.equal(P.type, 'random'); assert.equal(P.channels.length, 1); assert.equal(P.spec.demand[5], 0.01);
  const w = new DataView(new ArrayBuffer(52)); 'RIFF'.split('').forEach((c, i) => w.setUint8(i, c.charCodeAt())); 'WAVEfmt '.split('').forEach((c, i) => w.setUint8(8 + i, c.charCodeAt())); w.setUint32(16, 16, true); w.setUint16(20, 1, true); w.setUint16(22, 2, true); w.setUint32(24, 8000, true); w.setUint16(34, 16, true); 'data'.split('').forEach((c, i) => w.setUint8(36 + i, c.charCodeAt())); w.setUint32(40, 8, true); [16384, -16384, 8192, 0].forEach((q, i) => w.setInt16(44 + 2 * i, q, true)); const W = R.wav(w.buffer, 'a.wav'); assert.deepEqual([[...W.wave[0]], [...W.wave[1]]], [[.5, .25], [-.5, 0]]);
});
test('Gaussian scatter of kurtosis: formula against 400 simulated records', async () => {
  const fs = 2048, n = 8192, k = [], b = 0.9; let s0; for (let t = 0; t < 400; t++) { let y1 = 0, y2 = 0; const x = new Float64Array(n); for (let i = -200; i < n; i++) { const y = gauss() + 1.7 * y1 - b * y2; y2 = y1; y1 = y; if (i >= 0) x[i] = y; } k.push(D.stats(x).kurt); if (!t) s0 = x; }
  const m = k.reduce((a, v) => a + v) / k.length, sd = Math.sqrt(k.reduce((a, v) => a + (v - m) ** 2, 0) / k.length); let se = 0; const S = await D.spectra([s0], fs, { N: 1024 }); se = D.gaussSE(S.f, S.gxx[0], fs, n).kurt;
  assert.ok(Math.abs(se / sd - 1) < 0.2, `predicted ${se}, simulated ${sd}`); assert.ok(se > 1.5 * Math.sqrt(24 / n), 'the independent-sample formula would be far too optimistic here');
});
test('degrees of freedom and confidence limits hold on simulated noise', async () => {
  const fs = 1024, x = Float64Array.from({ length: 1 << 18 }, gauss), s = await D.spectra([x], fs, { N: 1024, overlap: 0.5 }); let inside = 0; const ci = D.psdCI(s.dof), g = [...s.gxx[0]].slice(2, -2); for (const v of g) if (v * ci.lo < 2 / fs && v * ci.hi > 2 / fs) inside++;
  assert.ok(Math.abs(inside / g.length - 0.95) < 0.03, inside / g.length); const u = g.reduce((a, b) => a + b) / g.length, va = g.reduce((a, b) => a + (b - u) ** 2, 0) / g.length; near(2 * u * u / va, s.dof, 0.2, 'measured DOF'); near(s.dof / s.K, 2 / (1 + 2 * (1 / 6) ** 2), 0.01, 'Hann 50% overlap');
});
test('resonance frequency, Q and phase recovered from a known single mode', async () => {
  const fs = 4096, x = Float64Array.from({ length: 1 << 18 }, gauss); for (const [fn, Q] of [[142, 18], [330, 40], [61, 8]]) { const y = D.sdof(x, fn, Q, fs), s = await D.spectra([x, y], fs, { N: 8192, pairs: 'all' }), H = D.frf(s, 0, 1), p = D.peaks(H.f, D.mag(H), { lo: 20, hi: 1500 }).sort((a, b) => b.y - a.y)[0], m = D.fitMode(H.f, H, p.i, H.coh); near(m.fn, fn, 0.002, 'fn'); near(m.Q, Q, 0.05, 'Q'); assert.ok(Math.abs(Math.atan2(H.im[p.i], H.re[p.i]) * 180 / Math.PI + 90) < 12, 'phase near −90°'); }
});
test('swept sine: tracked level, phase and distortion against a synthetic sweep', async () => {
  const fs = 8192, T = 60, n = fs * T, f0 = 10, k = Math.log(2000 / f0) / T, a = new Float64Array(n), b = new Float64Array(n), lag = 70 * Math.PI / 180; for (let i = 0; i < n; i++) { const t = i / fs, p = 2 * Math.PI * f0 * (Math.exp(k * t) - 1) / k; a[i] = 2 * Math.sin(p) + 0.1 * Math.sin(3 * p); b[i] = 5 * Math.sin(p - lag); }
  const s = await D.sineTrack([a, b], fs, 0); assert.ok(s.f.length > 300); assert.ok(s.f[0] < 11 && s.f[s.f.length - 1] > 1900);
  s.f.forEach((f, i) => { near(f, f0 * Math.exp(k * s.t[i]), 1e-3, 'frequency'); near(s.amp[0][i], 2, 0.002, 'level at ' + f); near(s.amp[1][i], 5, 0.002); assert.ok(Math.abs(s.phase[1][i] + 70) < 1, 'phase ' + s.phase[1][i]); if (f < 1000) assert.ok(Math.abs(s.thd[0][i] - 5) < 0.4, 'THD ' + s.thd[0][i]); });
});
const blankT = (wave, fs) => ({ ...VA.blankTest('t', 'test'), fs, wave, channels: wave.map((_, i) => VA.channel('Ch' + (i + 1))) });
test('sine-on-random: tones found, measured, kept out of tolerance, and kurtosis predicted', async () => {
  const fs = 4096, n = 1 << 18, x = Float64Array.from({ length: n }, (_, i) => gauss() * 0.7 + 1.5 * Math.sin(2 * Math.PI * 80.3 * i / fs) + 1.0 * Math.sin(2 * Math.PI * 250.7 * i / fs)), T = blankT([x], fs), S = A.defaults(T); S.demand = [[20, 0.98 / 4096], [1500, 0.98 / 4096]];
  const r = await A.run(T, S); assert.equal(r.type, 'sor'); assert.equal(r.tones.length, 2); assert.ok(!r.locked); near(r.tones[0].amp, 1.5, 0.02); near(r.tones[1].amp, 1.0, 0.02); near(r.ch[0].kurt, r.ch[0].k0, 0.02, 'kurtosis'); assert.equal(r.comp.ab.length, 0); assert.ok(r.comp.worst.e < 3);
  const h = blankT([Float64Array.from({ length: n }, (_, i) => gauss() * 0.7 + 1.5 * Math.sin(2 * Math.PI * 80.3 * i / fs) + Math.sin(2 * Math.PI * 240.9 * i / fs))], fs), hr = await A.run(h, A.defaults(h)); assert.equal(hr.tones.length, 2, 'a tone near a mains multiple is still found'); assert.ok(hr.locked, 'a 3:1 pair is recognised as locked');
  const g = blankT([Float64Array.from({ length: n }, gauss)], fs), q = await A.run(g, A.defaults(g)); assert.equal(q.type, 'random', 'plain random is not mistaken for sine-on-random');
});
test('findings: inverted sensor, late channel, clipping, dead channel, rattle', async () => {
  const fs = 8192, n = 1 << 18, w = Float64Array.from({ length: n + 64 }, gauss), lp = D.sdof(w, 1500, 1, fs), x = lp.slice(32, 32 + n), inv = Float64Array.from(D.sdof(x, 900, 10, fs), v => -v), late = lp.slice(28, 28 + n), top = 2 * D.stats(x).rms, clip = x.map(v => Math.max(-top, Math.min(top, v))), dead = Float64Array.from({ length: n }, () => 1e-4 * gauss()), rat = x.map((v, i) => v + (i % 2500 === 0 ? 12 * top : 0));
  const T = blankT([x, inv, late, clip, dead, rat], fs), r = await A.run(T, A.defaults(T)), has = (re, sev) => assert.ok(r.findings.some(f => re.test(f.title) && f.sev === sev), re + '\n' + r.findings.map(f => f.sev + ' ' + f.title).join('\n'));
  has(/Ch2 reads upside down/, 'act'); has(/Ch3 is late by 488/, 'check'); has(/Ch4 is clipped/, 'act'); has(/Ch5 looks unconnected/, 'check'); has(/Ch6 is peakier/, 'act'); assert.ok(!r.findings.some(f => /Ch1.*(upside|clipped|unconnected)/.test(f.title)));
});
test('series: a softened resonance is reported with its size', async () => {
  const fs = 4096, mk = async (fn, Q) => { const x = Float64Array.from({ length: 1 << 17 }, gauss), T = blankT([x, D.sdof(x, fn, Q, fs)], fs); return A.run(T, A.defaults(T)); }, c = A.compare([await mk(142, 18), await mk(141.9, 18), await mk(126, 24)]);
  const f = c.findings.find(f => /resonance fell/.test(f.title)); assert.ok(f && f.sev === 'act' && /fell 11%/.test(f.title), JSON.stringify(c.findings)); const s = A.compare([await mk(142, 18), await mk(142, 18)]); assert.ok(!s.findings.some(f => /resonance (fell|rose)/.test(f.title)));
});

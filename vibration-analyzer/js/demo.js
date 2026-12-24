/* A worked example made in the browser: one bracket on a shaker, tested three times. Every number is simulated from
 * known resonances, so the analysis can be judged against the truth: bracket 142 Hz Q 18 before, 126 Hz Q 24 after. */
(function (root) {
'use strict';
const VA = root.VA, D = VA.dsp;
const rng = s => { const u = () => { s = (s * 1664525 + 1013904223) >>> 0; return (s + 0.5) / 4294967296; }; let z = null; return () => { if (z !== null) { const v = z; z = null; return v; } const r = Math.sqrt(-2 * Math.log(u())), a = 2 * Math.PI * u(); z = r * Math.sin(a); return r * Math.cos(a); }; };
const PROFILE = [[20, 0.01], [80, 0.04], [350, 0.04], [2000, 0.007]];
/* Gaussian noise with a given PSD: random phases on every line of one long period. */
const shaped = (N, fs, tab, g) => { const re = new Float64Array(N), im = new Float64Array(N); for (let k = 1; k < N / 2; k++) { const a = Math.sqrt(D.interpLogLog(tab, k * fs / N) * fs / N) / 2, x = a * g(), y = a * g(); re[k] = x; im[k] = y; re[N - k] = x; im[N - k] = -y; } D.fft(N).run(re, im); return re; };
const rig = (x, fs, seed, o) => {
  const g = rng(seed), n = x.length, noise = (y, s) => { const z = new Float32Array(n); for (let i = 0; i < n; i++) z[i] = y[i] + s * g(); return z; };
  const fix = D.sdof(x, 1180, 14, fs), arm = D.sdof(fix, o.arm[0], o.arm[1], fs), lid = D.sdof(fix, 318, 22, fs);
  if (o.rattle) { const h = 1.9 * D.stats(arm).rms; let last = -1e9; for (let i = 1; i < n; i++) if (arm[i] > h && arm[i - 1] <= h && i - last > fs * 0.05) { last = i; const a = (1.4 + 0.8 * Math.abs(g())) * h; for (let k = 0; k < 0.006 * fs && i + k < n; k++) arm[i + k] += a * Math.exp(-k / (0.0012 * fs)) * Math.sin(2 * Math.PI * 1400 * k / fs + 1.2); } }
  return [noise(x, 0.01), noise(fix, 0.01), noise(arm, 0.01), noise(lid.map(v => -v), 0.01)];
};
const pack = (name, wave, fs, time) => { const T = VA.blankTest(name, 'Simulated recording'); T.fs = fs; T.wave = wave; T.demo = true; T.time = time; ['Ch1', 'Ch2', 'Ch3', 'Ch4'].forEach(l => T.channels.push(VA.channel(l))); return T; };
VA.demo = () => {
  const fs = 8192, N = 1 << 18, x1 = shaped(N, fs, PROFILE, rng(11)), x2 = shaped(N, fs, PROFILE, rng(23)), T0 = Date.UTC(2026, 11, 14, 14, 5);
  const n = fs * 95, sw = new Float64Array(n), k = Math.log(2000 / 20) / (n / fs); for (let i = 0; i < n; i++) sw[i] = Math.sin(2 * Math.PI * 20 * (Math.exp(k * i / fs) - 1) / k);
  const rigInfo = { names: ['Table control', 'Fixture corner', 'Bracket tip', 'Lid centre'], roles: ['control', 'fixture', 'part', 'part'], axes: ['Z', 'Z', 'Z', 'Z'], driveAxis: 'Z' };
  return { rig: rigInfo, tests: [
    { T: pack('Random, before', rig(x1, fs, 5, { arm: [142, 18] }), fs, T0), S: { demand: PROFILE } },
    { T: pack('Sine sweep', rig(sw, fs, 6, { arm: [141, 18] }), fs, T0 + 5400e3), S: { type: 'sine', demand: [[20, 1], [2000, 1]] } },
    { T: pack('Random, after 2 h', rig(x2, fs, 7, { arm: [126, 24], rattle: true }), fs, T0 + 14400e3), S: { demand: PROFILE } } ] };
};
})(typeof globalThis !== 'undefined' ? globalThis : this);

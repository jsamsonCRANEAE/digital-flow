// Made-up prices for tests and the offline demo. Nothing here predicts anything.
import { DAY } from './math.js';
import { categoryOf } from './universe.js';

export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** Daily bars for each symbol: a shared market that drifts between good and bad spells, plus each coin's own noise. */
export function simulate(symbols, days, { seed = 7, start = Date.UTC(2024, 0, 1) } = {}) {
  const r = rng(seed), normal = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r());
  const kind = { bitcoin: [1, 0.012, 6e4], major: [1.2, 0.025, 100], ai: [1.4, 0.04, 5], meme: [1.6, 0.06, 0.01], other: [1.2, 0.04, 2] };
  const out = Object.fromEntries(symbols.map(s => [s, []])), last = Object.fromEntries(symbols.map(s => [s, kind[categoryOf(s)][2]]));
  let good = true;
  for (let i = 0; i < days; i++) {
    if (r() < 1 / 70) good = !good;
    const market = (good ? 0.003 : -0.003) + 0.022 * normal();
    for (const s of symbols) {
      const [beta, own] = kind[categoryOf(s)], o = last[s], c = o * Math.exp(beta * market + own * normal()), wick = own + 0.01;
      out[s].push({ t: start + i * DAY, o, c, h: Math.max(o, c) * (1 + wick * r() * 0.5), l: Math.min(o, c) * (1 - wick * r() * 0.5), v: 2e7 / c });
      last[s] = c;
    }
  }
  return out;
}

/** Turn {SYM: bars[]} into [[t, {SYM: bar}]] in date order. */
export function byDay(hist) {
  const days = new Map();
  for (const [sym, bars] of Object.entries(hist)) for (const b of bars) { if (!days.has(b.t)) days.set(b.t, {}); days.get(b.t)[sym] = b; }
  return [...days].sort((a, b) => a[0] - b[0]);
}

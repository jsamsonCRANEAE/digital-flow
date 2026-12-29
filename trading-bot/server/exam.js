// The one-time exam described in EXAM.md.
//   node server/exam.js          compare on the design years only
//   node server/exam.js --sit    score 2024 onwards. Writes data/exam.json and refuses to run twice.
import { existsSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { LIMITS } from '../engine/bot.js';
import { DAY, mean, stdev } from '../engine/math.js';
import { CATEGORIES } from '../engine/universe.js';
import { DESIGN, EXAM, loadMarket, longRun, measure, show } from './lab.js';

export const CANDIDATE = { maxRoom: 0.08, confirmDays: 50, maxPositions: 10, riskSlots: 5 };
const END = Date.UTC(2026, 11, 29), file = fileURLToPath(new URL('../data/exam.json', import.meta.url)), sit = process.argv.includes('--sit');
if (sit && existsSync(file)) { console.error('The exam has been sat. EXAM.md allows one sitting.'); process.exit(1); }

const market = await loadMarket(), logs = r => r.navs.slice(1).map((v, i) => Math.log(v / r.navs[i]));
const vol = rules => stdev(logs(longRun(market, rules))), scale = vol({}) / vol(CANDIDATE);
const costs = (k, f) => { const slips = Object.values(CATEGORIES).map(c => c.slip); Object.values(CATEGORIES).forEach(c => { c.slip *= k; }); try { return f(LIMITS.fee * k); } finally { Object.values(CATEGORIES).forEach((c, i) => { c.slip = slips[i]; }); } };

/** Candidate minus starting point, at equal risk, in 30-day blocks. */
function lead(a, b) {
  const x = logs(a), y = logs(b), d = y.map((v, i) => v * scale - x[i]), n = Math.floor(d.length / 30), blocks = Array.from({ length: n }, (_, i) => d.slice(i * 30, i * 30 + 30).reduce((p, q) => p + q, 0));
  return { points: mean(d) * 365, t: mean(blocks) / (stdev(blocks) / Math.sqrt(n)), blocks: n };
}
function compare(span) {
  const run = rules => longRun(market, rules, span), a = run({}), b = run(CANDIDATE);
  const late = lead(run({ late: true }), run({ ...CANDIDATE, late: true })), dear = costs(1.5, fee => lead(run({ fee }), run({ ...CANDIDATE, fee })));
  const days = market.days.filter(([t]) => t >= span.from && t < span.to);
  show('bitcoin, held', measure([1, ...days.map(([, x]) => x.BTC.c / days[0][1].BTC.o)], days)); show('starting point', a); show('candidate', b);
  show('starting point, stops slipping a quarter of the way to the low', run({ stopSlip: 0.25 })); show('candidate, stops slipping the same', run({ ...CANDIDATE, stopSlip: 0.25 }));
  return { a, b, main: lead(a, b), late, dear };
}

const r = compare(sit ? { from: EXAM, to: END } : { from: DESIGN, to: EXAM }), p = x => `${(x * 100).toFixed(1)}`;
console.log(`\nlead at equal risk: ${p(r.main.points)} points a year, block t ${r.main.t.toFixed(2)} over ${r.main.blocks} blocks | a day late ${p(r.late.points)} | costs x1.5 ${p(r.dear.points)} | risk scale ${scale.toFixed(2)}`);
if (sit) {
  const marks = [['at least 5 points a year ahead', r.main.points >= 0.05], ['block t of at least 1.69', r.main.t >= 1.69], ['dip no more than 2 points deeper', r.b.dip <= r.a.dip + 0.02], ['ahead a day late', r.late.points > 0], ['ahead at 1.5 times the costs', r.dear.points > 0]], passed = marks.every(m => m[1]);
  marks.forEach(([m, ok]) => console.log(`${ok ? 'pass' : 'FAIL'}  ${m}`)); console.log(passed ? 'PASSED' : 'FAILED: the current rules stay');
  const brief = ({ cagr, dip, sharpe, calmar, byYear, trades }) => ({ cagr, dip, sharpe, calmar, byYear, trades: trades.length, right: trades.filter(t => t.pnl > 0).length / trades.length });
  writeFileSync(file, JSON.stringify({ sat: new Date().toISOString().slice(0, 10), candidate: CANDIDATE, start: brief(r.a), upgraded: brief(r.b), lead: r.main, late: r.late.points, dear: r.dear.points, marks, passed }, null, 1));
}

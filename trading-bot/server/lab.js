// The test bench for new ideas. One long run instead of many overlapping ones, so ideas can be compared like for like.
//   node server/lab.js '{"stopRanges":4}' '{"moodDays":50}'      design years only: 2018 to 2023
//   node server/lab.js --final '{...}'                           the exam, 2024 onwards. Look once, after choosing.
import { readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Bot, LIMITS, MIX, newState } from '../engine/bot.js';
import { DAY, mean, stdev } from '../engine/math.js';
import { byDay } from '../engine/sim.js';
import { NOT_CANDIDATES, categoryOf } from '../engine/universe.js';
import { busiestAt } from './backtest.js';
import { download } from './history.js';

export const EXAM = Date.UTC(2024, 0, 1), DESIGN = Date.UTC(2018, 0, 1);
const dir = fileURLToPath(new URL('../data/cache', import.meta.url));

export async function loadMarket({ count = 30 } = {}) {
  const hist = await download({ dir, frozen: true, coins: readdirSync(dir).map(f => f.slice(0, -5)).filter(c => !NOT_CANDIDATES.has(c)) }), days = byDay(hist).filter(([, b]) => b.BTC), picks = new Map();
  return { hist, days, choose: t => { const m = new Date(t); const k = Date.UTC(m.getUTCFullYear(), m.getUTCMonth(), 1); if (!picks.has(k)) picks.set(k, busiestAt(hist, k, count)); return picks.get(k); } };
}

/** Trade one account from `from` to `to`. At the loss limit it simply carries on, so the whole period counts. */
export function longRun(market, rules = {}, { from = DESIGN, to = EXAM, preset = 'balanced' } = {}) {
  const { days, choose } = market, start = days.findIndex(d => d[0] >= from), end = days.findIndex(d => d[0] >= to), stop = end < 0 ? days.length : end;
  const bot = new Bot({ ...newState({ preset, goalPct: 10 }), rules }, { categoryOf: s => categoryOf(s.split('.')[0]), every: DAY }), hist = {};
  for (let i = Math.max(0, start - LIMITS.keepHistory); i < start; i++) for (const [sym, b] of Object.entries(days[i][1])) (hist[sym] ??= []).push(b);
  bot.warm(hist);
  const navs = [1], used = [];
  for (let i = start; i < stop; i++) {
    const [t, bars] = days[i];
    bot.only = choose(t);
    bot.step(t, bars);
    if (['asking', 'goal'].includes(bot.s.phase) && !Object.keys(bot.s.positions).length) { if (bot.s.phase === 'asking') bot.answer('continue'); else bot.setGoal(10); }
    navs.push(bot.nav); used.push(bot.invested / bot.equity);
  }
  return { ...measure(navs, days.slice(start, stop)), exposure: mean(used), trades: bot.s.trades, navs, times: days.slice(start, stop).map(d => d[0]) };
}

export function measure(navs, days) {
  const rets = navs.slice(1).map((v, i) => v / navs[i] - 1), years = rets.length / 365; let top = 1, dip = 0; const byYear = {};
  navs.forEach(v => { top = Math.max(top, v); dip = Math.max(dip, 1 - v / top); });
  rets.forEach((r, i) => { const y = new Date(days[i][0]).getUTCFullYear(); byYear[y] = (byYear[y] ?? 1) * (1 + r); });
  const cagr = navs.at(-1) ** (1 / years) - 1;
  return { cagr, dip, sharpe: mean(rets) / stdev(rets) * Math.sqrt(365), calmar: cagr / dip, byYear: Object.fromEntries(Object.entries(byYear).map(([y, v]) => [y, v - 1])) };
}

/** The plain alternative: a fixed share in bitcoin, the rest in cash, evened out monthly with the same fee. */
export function mixRun(days, share = MIX) {
  const month = t => new Date(t).getUTCMonth(), navs = [1];
  let cash = 1 - share, btc = share * (1 - LIMITS.fee) / days[0][1].BTC.o, m = month(days[0][0]);
  for (const [t, { BTC: { c } }] of days) {
    if (month(t) !== m) {
      m = month(t);
      const gap = share * (cash + btc * c) - btc * c;
      btc += (gap > 0 ? gap * (1 - LIMITS.fee) : gap) / c;
      cash -= gap > 0 ? gap : gap * (1 - LIMITS.fee);
    }
    navs.push(cash + btc * c);
  }
  return measure(navs, days);
}

export function show(name, r) {
  const p = x => `${(x * 100).toFixed(1)}%`, w = r.trades?.filter(t => t.pnl > 0) ?? [], l = r.trades?.filter(t => t.pnl <= 0) ?? [];
  console.log(`${name}\n  a year ${p(r.cagr)} | deepest dip ${p(r.dip)} | Sharpe ${r.sharpe.toFixed(2)} | Calmar ${r.calmar.toFixed(2)}${r.trades ? ` | ${r.trades.length} trades, ${p(w.length / r.trades.length)} right, average win ${p(mean(w.map(t => t.pct)))}, average loss ${p(mean(l.map(t => t.pct)))} | in market ${p(r.exposure)}` : ''}\n  ${Object.entries(r.byYear).map(([y, v]) => `${y} ${p(v)}`).join('  ')}`);
}

/** How the three bots and the plain mix did over long unbroken runs. For information: nobody is picked or tuned on it. */
export async function fleetTable() {
  const market = await loadMarket(), END = market.days.at(-1)[0] + DAY, out = { spans: {} };
  for (const [name, from, to] of [['early', DESIGN, EXAM], ['recent', EXAM, END]]) {
    const days = market.days.filter(([t]) => t >= from && t < to), row = {}, keep = ({ cagr, dip, sharpe, byYear, trades }) => ({ cagr, dip, sharpe, byYear, ...(trades ? { trades: trades.length, right: trades.filter(t => t.pnl > 0).length / trades.length } : {}) });
    for (const preset of ['careful', 'balanced', 'bold']) row[preset] = { ...keep(longRun(market, {}, { from, to, preset })), slipped: keep(longRun(market, { stopSlip: 0.25 }, { from, to, preset })).cagr };
    row.mix = keep(mixRun(days)); row.bitcoin = keep(measure([1, ...days.map(([, b]) => b.BTC.c / days[0][1].BTC.o)], days));
    out.spans[name] = row;
  }
  return out;
}

if (process.argv.includes('--fleet') && process.argv[1] === fileURLToPath(import.meta.url)) {
  const t = await fleetTable(), p = x => `${(x * 100).toFixed(1)}%`;
  for (const [span, rows] of Object.entries(t.spans)) for (const [k, r] of Object.entries(rows)) console.log(`${span.padEnd(7)}${k.padEnd(10)}a year ${p(r.cagr).padStart(6)}  deepest dip ${p(r.dip).padStart(6)}  Sharpe ${r.sharpe.toFixed(2)}${r.trades ? `  ${r.trades} trades, ${p(r.right)} right, stops slipping ${p(r.slipped)}` : ''}`);
  writeFileSync(fileURLToPath(new URL('../data/fleet.json', import.meta.url)), JSON.stringify(t));
} else if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), exam = args.includes('--final'), span = exam ? { from: EXAM, to: Infinity } : {};
  const market = await loadMarket(), span2 = market.days.filter(([t]) => t >= (span.from ?? DESIGN) && t < (span.to ?? EXAM)), first = span2[0][1].BTC.o;
  show('bitcoin, held', measure([1, ...span2.map(([, b]) => b.BTC.c / first)], span2));
  show('25% bitcoin, 75% cash', mixRun(span2));
  for (const rules of ['{}', ...args.filter(a => a !== '--final')]) show(rules === '{}' ? 'current rules' : rules, longRun(market, JSON.parse(rules), span));
}

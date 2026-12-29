// "Would this have made money?" - asked from every possible starting month, not one lucky one.
//   node server/backtest.js            uses data/cache, downloading what is missing
import { writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { Bot, LIMITS, PRESETS, newState } from '../engine/bot.js';
import { DAY, median } from '../engine/math.js';
import { STUDENTS } from '../engine/learn.js';
import { byDay } from '../engine/sim.js';
import { CATEGORIES, WATCHLIST, categoryOf } from '../engine/universe.js';
import { allCoins, download } from './history.js';

const base = sym => sym.split('.')[0];
const category = sym => categoryOf(base(sym));

/** The coins that were busiest at the time, judged only on the 30 days before `t`. Includes coins that later died. */
export function busiestAt(hist, t, count) {
  const rows = [];
  for (const [sym, bars] of Object.entries(hist)) {
    const end = bars.findLastIndex(b => b.t < t);
    if (end < 29 || bars[end].t < t - 2 * DAY) continue;
    rows.push([sym, median(bars.slice(end - 29, end + 1).map(b => b.c * b.v))]);
  }
  return new Set(rows.sort((a, b) => b[1] - a[1]).slice(0, count).map(r => r[0]).concat('BTC'));
}

/** One owner, one starting day: run until the goal, the loss limit, or `days` are up. The owner always says no to more cash. */
export function trial(days, startIndex, { length = 365, preset = 'balanced', goalPct = 0.25, choose, rules }) {
  const bot = new Bot({ ...newState({ preset, goalPct }), rules }, { categoryOf: category }), warmFrom = Math.max(0, startIndex - LIMITS.keepHistory);
  const hist = {};
  for (let i = warmFrom; i < startIndex; i++) for (const [sym, b] of Object.entries(days[i][1])) (hist[sym] ??= []).push(b);
  bot.warm(hist);
  const first = days[startIndex][1].BTC.o;
  let i = startIndex, outcome = 'neither', end = null, month = null;
  for (; i < Math.min(days.length, startIndex + length); i++) {
    const [t, bars] = days[i], m = new Date(t).getUTCMonth();
    if (choose && m !== month) { bot.only = choose(t); month = m; }
    bot.step(t, bars);
    if (outcome === 'neither' && bot.s.phase === 'goal') { outcome = 'goal'; end = i; }
    if (outcome === 'neither' && bot.s.phase === 'asking') { outcome = 'limit'; end = i; }
    if (end !== null && i > end && !Object.keys(bot.s.positions).length) break;
  }
  const lastDay = Math.min(i, days.length - 1);
  // The yardstick: the same money left in bitcoin for the whole year.
  const year = days.slice(startIndex, startIndex + length).map(d => d[1].BTC.c / first - 1), up = year.findIndex(x => x >= goalPct), down = year.findIndex(x => x <= -PRESETS[preset].lossLimit);
  return { start: days[startIndex][0], outcome, days: (end ?? lastDay) - startIndex + 1, ret: bot.equity / 1000 - 1, worst: bot.s.worst,
    trades: bot.s.trades.length, wins: bot.s.trades.filter(x => x.pnl > 0).length, fees: bot.s.fees / 1000, btc: year.at(-1), btcGoal: up >= 0, btcGoalFirst: up >= 0 && (down < 0 || up < down) };
}

export function summary(rows) {
  const n = rows.length, share = f => rows.filter(f).length;
  const rets = rows.map(r => r.ret);
  return { runs: n, goal: share(r => r.outcome === 'goal'), neither: share(r => r.outcome === 'neither'), limit: share(r => r.outcome === 'limit'),
    profitable: share(r => r.ret > 0), beatBtc: share(r => r.ret > r.btc), medianRet: median(rets), meanRet: rets.reduce((a, b) => a + b, 0) / n,
    btcGoal: share(r => r.btcGoal), btcGoalFirst: share(r => r.btcGoalFirst),
    bestRet: Math.max(...rets), worstRet: Math.min(...rets), medianBtc: median(rows.map(r => r.btc)), worstBtc: Math.min(...rows.map(r => r.btc)),
    medianDays: median(rows.map(r => r.days)), trades: rows.reduce((a, r) => a + r.trades, 0), wins: rows.reduce((a, r) => a + r.wins, 0), medianFees: median(rows.map(r => r.fees)) };
}

/** The first day of every month that has a full year after it and enough history before it. */
export function monthlyStarts(days, length = 365, warm = 120) {
  return days.flatMap(([t], i) => i >= warm && i + length <= days.length && new Date(t).getUTCDate() === 1 ? [i] : []);
}

export function study(hist, { costs = 1, ...opts } = {}) {
  if (costs !== 1) { LIMITS.fee *= costs; for (const c of Object.values(CATEGORIES)) c.slip *= costs; }   // each study has its own thread
  const days = byDay(hist).filter(([, b]) => b.BTC), starts = monthlyStarts(days), cache = new Map();
  const choose = opts.count ? t => cache.get(t) ?? cache.set(t, busiestAt(hist, t, opts.count)).get(t) : null;
  const rows = starts.map(i => trial(days, i, { ...opts, choose }));
  const years = [...new Set(rows.map(r => new Date(r.start).getUTCFullYear()))].map(year => ({ year, ...summary(rows.filter(r => new Date(r.start).getUTCFullYear() === year)) }));
  return { years, from: days[starts[0]][0], to: days[Math.min(days.length - 1, starts.at(-1) + 364)][0], ...summary(rows), rows };
}

const dir = fileURLToPath(new URL('../data/cache', import.meta.url)), out = name => fileURLToPath(new URL(`../data/${name}`, import.meta.url));
const watchlistOf = hist => Object.fromEntries(Object.entries(hist).filter(([k]) => WATCHLIST.includes(base(k))));

if (!isMainThread && workerData?.study) {
  const { coins, opts, watchlist } = workerData.study, hist = await download({ dir, coins });   // reads the files the main thread just saved
  parentPort.postMessage(study(watchlist ? watchlistOf(hist) : hist, opts));
}

if (isMainThread && process.argv[1] === fileURLToPath(import.meta.url)) {
  const coins = await allCoins(), hist = await download({ dir, coins, log: console.log }), list = watchlistOf(hist);
  if (process.argv.includes('--download-only')) process.exit();
  const inWorker = data => new Promise((ok, no) => new Worker(new URL(import.meta.url), { workerData: { study: data } }).once('message', ok).once('error', no));
  const plan = [...Object.keys(PRESETS).map(preset => [`busiest30-${preset}`, { coins, opts: { count: 30, preset } }]), ['busiest30-balanced-double-costs', { coins, opts: { count: 30, preset: 'balanced', costs: 2 } }],
    ['watchlist-balanced', { coins: WATCHLIST, watchlist: true, opts: { preset: 'balanced' } }]];
  // How each student's rules would have done from the same starting months: one of the hurdles before a rule may change.
  const pupils = STUDENTS.filter(s => s.id !== 'control');
  plan.push(...pupils.map(s => [`student-${s.id}`, { coins, opts: { count: 30, preset: 'balanced', rules: s.rules } }]));
  const p = x => `${(x * 100).toFixed(1)}%`, results = { made: new Date().toISOString().slice(0, 10), fee: LIMITS.fee, coins: Object.keys(hist).length, studies: {} };
  const answers = []; let next = 0;
  await Promise.all(Array.from({ length: 4 }, async () => { while (next < plan.length) { const i = next++; answers[i] = await inWorker(plan[i][1]); } }));
  const brief = ({ runs, goal, neither, limit, medianRet, meanRet, worstRet }) => ({ runs, goal, neither, limit, medianRet, meanRet, worstRet });
  plan.forEach(([name], i) => {
    if (name.startsWith('student-')) { (results.students ??= { control: brief(answers[1]) })[name.slice(8)] = brief(answers[i]); return console.log(name, brief(answers[i])); }
    const r = results.studies[name] = answers[i];
    console.log(`\n${name}: ${r.runs} starting months\n  goal ${r.goal}, neither ${r.neither}, loss limit ${r.limit} | profitable ${r.profitable}, beat bitcoin ${r.beatBtc}\n  return: median ${p(r.medianRet)}, mean ${p(r.meanRet)}, worst ${p(r.worstRet)}, best ${p(r.bestRet)} | bitcoin median ${p(r.medianBtc)}, worst ${p(r.worstBtc)}\n  ${r.trades} trades, ${p(r.wins / r.trades)} winners, median fees ${p(r.medianFees)} of the starting cash\n  bitcoin alone touched the goal in ${r.btcGoal}, and in ${r.btcGoalFirst} did so before falling to the loss limit`);
    if (name === 'busiest30-balanced') for (const y of r.years) console.log(`    started ${y.year}: goal ${y.goal}, neither ${y.neither}, limit ${y.limit}, median ${p(y.medianRet)}, bitcoin median ${p(y.medianBtc)}`);
  });
  await writeFile(out('results.json'), JSON.stringify(results));
  const sig = x => Number(x.toPrecision(5)), rows = ['date,coin,open,high,low,close,volume'], since = Date.UTC(2020, 5, 1);
  for (const [t, bars] of byDay(list)) if (t >= since) for (const [sym, b] of Object.entries(bars)) rows.push([new Date(t).toISOString().slice(0, 10), sym, sig(b.o), sig(b.h), sig(b.l), sig(b.c), sig(b.v)].join());
  await writeFile(out('candles.csv'), rows.join('\n') + '\n');
  console.log(`\nWrote data/results.json and data/candles.csv (${rows.length - 1} rows)`);
}

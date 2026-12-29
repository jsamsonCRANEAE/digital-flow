// The scout: every day it glances at every dollar coin on the exchange and picks a few to study closely.
// It only decides what gets studied. A coin earns a place on the trading list by one tested rule: being among the
// 30 that traded the most dollars over the last month. Letting in 60 or more turned a small gain into a loss since 2024.
import { DAY } from './math.js';

export const SCOUT = {
  study: 25,          // coins studied closely each day, beside the busiest
  floor: 5e4,         // dollars traded today; below this there is nothing to study
  freshDays: 14,      // how long a coin counts as newly listed
  surge: 3,           // today's trading against its usual level
};

export const newMemory = () => ({ known: {}, usual: {}, looked: {} });

/** Choose today's coins: new listings first, then sudden surges, then whichever was studied longest ago, so everyone gets a turn. */
export function pickScouts({ tickers, busy, memory, t, rules = SCOUT }) {
  const first = !Object.keys(memory.known).length, skip = new Set(busy), why = {};
  for (const sym of Object.keys(tickers)) memory.known[sym] ??= first ? 0 : t;   // on the first day nothing is "new"
  const pool = Object.keys(tickers).filter(s => !skip.has(s) && (tickers[s].dollars ?? 0) >= rules.floor);
  const surge = s => memory.usual[s] ? tickers[s].dollars / memory.usual[s] : 0;
  const take = (list, reason, most) => { for (const s of list) { if (most-- <= 0 || Object.keys(why).length >= rules.study) return; why[s] ??= reason; } };
  take(pool.filter(s => memory.known[s] && t - memory.known[s] < rules.freshDays * DAY).sort((a, b) => tickers[b].dollars - tickers[a].dollars), 'new', 8);
  take(pool.filter(s => surge(s) >= rules.surge).sort((a, b) => surge(b) - surge(a)), 'surge', 8);
  take(pool.sort((a, b) => (memory.looked[a] ?? 0) - (memory.looked[b] ?? 0) || tickers[b].dollars - tickers[a].dollars), 'turn', Infinity);
  for (const [s, x] of Object.entries(tickers)) memory.usual[s] = memory.usual[s] ? memory.usual[s] * 0.8 + (x.dollars ?? 0) * 0.2 : x.dollars ?? 0;
  for (const s of Object.keys(why)) memory.looked[s] = t;
  return why;
}

/** Who came and who went. */
export const rosterChange = (before, after) => ({ joined: after.filter(s => !before.includes(s)), left: before.filter(s => !after.includes(s)) });

// How Coolhead learns without fooling itself.
//   1. Students: versions of the bot that differ by ONE rule trade their own practice money on the same prices.
//   2. Calls: every verdict its research gives is written down, then graded 14 days later against bitcoin.
//   3. Reviews: every finished trade gets a short note on what went right or wrong.
// Nothing here changes a rule. It can only build a case; the owner decides.
import { DAY, mean } from './math.js';

export const STUDENTS = [
  { id: 'control', name: 'Current rules', what: 'The yardstick for the others', rules: {} },
  { id: 'patient', name: 'Patient', what: 'Gives coins more room before selling', rules: { stopRanges: 4 } },
  { id: 'quick', name: 'Quick', what: 'Sells sooner when a coin dips', rules: { stopRanges: 2 } },
  { id: 'early', name: 'Early bird', what: 'Buys up to 5% under the recent high, not 3%', rules: { nearHigh: 0.95 } },
  { id: 'weather', name: 'Fast weather', what: 'Judges the market on 50 days of bitcoin, not 100', rules: { moodDays: 50 } },
  { id: 'serious', name: 'No memes', what: 'Never buys meme coins', rules: { skip: ['meme'] } },
  { id: 'restless', name: 'No time-outs', what: 'Keeps buying after a losing streak or a bad day', rules: { losingStreak: 1e9, badDay: 1e9 } },
];

/** Set before the study began, so the bar cannot be lowered to suit a favourite. */
export const HURDLES = { days: 60, trades: 15, ahead: 0.03, dip: 0.02, history: 0.01 };
export const GRADE_DAYS = 14, ENOUGH_CALLS = 20;

const p1 = x => `${x < 0 ? '−' : '+'}${Math.abs(x * 100).toFixed(1)}%`;

/** May this student's rule be proposed to the owner? Every hurdle must be cleared. `navs` are [time, value of $1] pairs, one a day. */
export function judge(student, control, history) {
  const ret = x => x.navs.length ? x.navs.at(-1)[1] - 1 : 0, half = x => x.navs.length ? x.navs[x.navs.length >> 1][1] : 1;
  const days = student.navs.length ? (student.navs.at(-1)[0] - student.navs[0][0]) / DAY : 0;
  const ahead = ret(student) - ret(control), first = half(student) - half(control);
  const past = history?.[student.id] && history.control ? history[student.id].meanRet - history.control.meanRet : null;
  const checks = [
    ['60 days side by side', days >= HURDLES.days, `${Math.floor(days)} so far`],
    ['15 finished trades', student.trades >= HURDLES.trades, `${student.trades} so far`],
    ['3 points ahead of the current rules', ahead >= HURDLES.ahead, p1(ahead)],
    ['Ahead in both halves, not one lucky spell', first > 0 && ahead - first > 0, `${p1(first)}, then ${p1(ahead - first)}`],
    ['No deeper dips', student.worst <= control.worst + HURDLES.dip, `${(student.worst * 100).toFixed(1)}% against ${(control.worst * 100).toFixed(1)}%`],
    ['No worse over 2018 to 2025', past !== null && past >= -HURDLES.history, past === null ? 'not tested' : `${p1(past)} on average`],
  ].map(([name, ok, now]) => ({ name, ok, now }));
  return { ret: ret(student), ahead, days, checks, cleared: checks.every(c => c.ok) };
}

export const VERDICTS = {
  pass: 'Passed every check', high: 'Rejected: too far under its high', month: 'Rejected: down over the month',
  trend: 'Rejected: no uptrend', stretch: 'Rejected: rising too fast',
};

/** Write down today's verdicts. A coin is logged again only when its verdict changes or the last one has been graded. Verdicts flip often, so many calls cover the same days: see `apart`. */
export function logCalls(calls, research, t, btc, friendly) {
  for (const r of research) {
    if (!VERDICTS[r.code] || r.sym === 'BTC') continue;
    const last = calls.findLast(c => c.sym === r.sym);
    if (last && last.code === r.code && t - last.t < GRADE_DAYS * DAY) continue;
    calls.push({ t, sym: r.sym, code: r.code, price: r.price, btc, friendly });
  }
}

/** Grade calls whose 14 days are up. `closes` maps a coin to {closing time: price}. */
export function gradeCalls(calls, closes, now) {
  let graded = 0;
  for (const c of calls) {
    const due = c.t + GRADE_DAYS * DAY;
    if (c.ret !== undefined || due > now) continue;
    const end = closes[c.sym]?.[due], btc = closes.BTC?.[due];
    if (end && btc) { c.ret = end / c.price - 1; c.btcRet = btc / c.btc - 1; graded++; }
    else if (now - due > 7 * DAY) c.ret = null;   // no price to grade with: say so rather than guess
  }
  return graded;
}

/** How many calls are really separate evidence: at most one per coin per fortnight. */
const apart = l => new Set(l.map(c => `${c.sym} ${Math.floor(c.t / (GRADE_DAYS * DAY))}`)).size;

/** The report card: did coins that passed really do better than coins that were turned away? */
export function reportCard(calls) {
  const done = calls.filter(c => typeof c.ret === 'number'), edge = l => l.length ? mean(l.map(c => c.ret - c.btcRet)) : null;
  const rows = Object.entries(VERDICTS).map(([code, label]) => {
    const l = done.filter(c => c.code === code);
    return { code, label, open: calls.filter(c => c.code === code && c.ret === undefined).length, graded: l.length, move: l.length ? mean(l.map(c => c.ret)) : null, edge: edge(l) };
  });
  const yes = done.filter(c => c.code === 'pass'), no = done.filter(c => c.code !== 'pass'), enough = apart(yes) >= ENOUGH_CALLS && apart(no) >= ENOUGH_CALLS;
  return { rows, graded: done.length, enough, gap: yes.length && no.length ? edge(yes) - edge(no) : null, firstDue: calls.length ? calls[0].t + GRADE_DAYS * DAY : null };
}

/** A plain note about one finished trade. */
export function reviewTrade(t) {
  const days = Math.max(1, Math.round((t.out - t.in) / DAY)), held = `Held ${days} day${days === 1 ? '' : 's'}, ${p1(t.pct)}.`;
  if (t.pct > 0) return { lesson: 'winner', text: `${t.sym}: ${held} Its best close was ${p1(t.best)}, ${t.best > t.pct ? `so ${((t.best - t.pct) * 100).toFixed(0)} points were given back before the exit` : 'and it sold above that'}.` };
  if (t.best < 0.03) return { lesson: 'false start', text: `${t.sym}: ${held} It never got going after I bought: a false start.` };
  return { lesson: 'gave it back', text: `${t.sym}: ${held} It had been up ${p1(t.best)} and I gave it all back.` };
}

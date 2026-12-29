// Each test here failed before the fix it guards. They cover ninety days with nobody watching: late wakes, missed wakes, odd coins.
import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Bot, newState } from '../engine/bot.js';
import { evaluate } from '../engine/research.js';
import { NOT_CANDIDATES } from '../engine/universe.js';
import { reportCard, reviewTrade } from '../engine/learn.js';
import { DAY } from '../engine/math.js';
import { Practice } from '../server/practice.js';
import { Live } from '../server/live.js';

const MIN5 = 3e5, HOUR = 36e5;
const bar = (t, o, c, v = 1e8 / c) => ({ t, o, c, h: Math.max(o, c) * 1.02, l: Math.min(o, c) * 0.98, v });
/** Daily bars from a list of closes, starting at day 0. */
const bars = closes => closes.map((c, i) => bar(i * DAY, i ? closes[i - 1] : c, c));
/** A gentle climb with a wobble: passes every check on most days. */
const climb = (n, from = 100, rate = 0.004) => Array.from({ length: n }, (_, i) => from * (1 + rate) ** i * (1 + 0.012 * Math.sin(i)));

/** A feed in Kraken's shape. Prices inside a day run in a straight line from open to close unless `shape` says otherwise. */
function feed(clock, hist, { candidates = () => Object.keys(hist), shape = {} } = {}) {
  const price = (s, t) => { const b = hist[s].find(x => x.t === Math.floor((t - 1) / DAY) * DAY); if (!b) return 0; const x = ((t - 1) % DAY + 1) / DAY; return shape[s]?.(b, x) ?? b.o + (b.c - b.o) * x; };
  const f = { fetched: [], price, pairs: new Map(Object.keys(hist).map(s => [s, {}])), async loadPairs() {}, candidates: () => candidates(clock.now),
    async tickers() { return Object.fromEntries([...f.pairs.keys()].map(s => [s, { price: price(s, clock.now) }]).filter(([, x]) => x.price)); },
    async daily(s, now) { f.fetched.push(s); if (!f.pairs.has(s)) throw new Error(`${s} is not traded`); if (f.broken === s) throw new Error('down'); return hist[s].filter(b => b.t + DAY <= now); },
    async tape(s, since, now) {   // the same steps server/kraken.js uses
      if (!f.pairs.has(s)) return [];
      const step = [5, 60, 1440].find(m => now - since < 700 * m * 6e4) * 6e4, out = [];
      for (let t = (Math.floor(since / step) + 1) * step; t <= now; t += step) out.push({ t, c: price(s, t) });
      return out;
    } };
  return f;
}
async function open(clock, f) { return new Practice({ dir: await mkdtemp(join(tmpdir(), 'audit-')), feed: f, now: () => clock.now }).load(); }
const hold = (p, sym, price, stop, at) => { const s = p.main.s; s.pending = []; s.positions = {}; s.cash = 1000; s.positions[sym] = { sym, cat: 'major', qty: 200 / price, entry: price, cost: 200, high: price, stop, at, score: 1 }; s.cash -= 200; s.prices[sym] = price; };

test('pressing stop sells at the next price, never at a price from before the button was pressed', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, btc = climb(200), sol = climb(200);
  sol[150] = sol[149] * 0.6;   // SOL crashes 40% through the day
  const f = feed(clock, { BTC: bars(btc), SOL: bars(sol) }), p = await open(clock, f);
  await p.run(); hold(p, 'SOL', sol[149], sol[149] * 0.1, clock.now);
  clock.now = 150 * DAY + 18 * HOUR;   // six in the evening: the owner sees the crash and presses stop
  const pressed = clock.now;
  await p.command(['halt']);
  clock.now = 151 * DAY + 12 * 6e4; await p.run();
  const sale = p.main.s.trades.at(-1);
  assert.ok(sale.out > pressed, `pressed at ${new Date(pressed).toISOString()} but "sold" at ${new Date(sale.out).toISOString()}, ${(sale.pct * 100).toFixed(1)}%`);
});

test('a coin that only became busy after a missed wake is not bought in the days before it was busy', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, sol = climb(200), pump = climb(200);
  for (let i = 154; i < 200; i++) pump[i] = pump[153] * 1.6;   // jumps 60% on day 154: that is what makes it busy
  const f = feed(clock, { BTC: bars(climb(200)), SOL: bars(sol), PUMP: bars(pump) }, { candidates: now => now > 154 * DAY ? ['BTC', 'SOL', 'PUMP'] : ['BTC', 'SOL'] });
  const p = await open(clock, f); await p.run();
  clock.now += 5 * DAY; await p.run();   // four wakes missed
  const early = [...p.main.s.trades, ...Object.values(p.main.s.positions).map(x => ({ sym: x.sym, in: x.at }))].filter(x => x.sym === 'PUMP' && x.in < 154 * DAY);
  assert.equal(early.length, 0, `bought PUMP on day ${early[0]?.in / DAY}, three days before anyone could have known to look at it`);
});

test('a coin that is no longer busy leaves the shortlist even while an old verdict waits for its grade', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, names = Array.from({ length: 30 }, (_, i) => `C${i}`);
  const f = feed(clock, Object.fromEntries([['BTC', bars(climb(220))], ...names.map((n, i) => [n, bars(climb(220, 10 + i))])]), { candidates: now => ['BTC', ...names.slice(Math.floor(now / DAY) - 150).slice(0, 3)] });
  const p = await open(clock, f);
  for (let d = 0; d < 25; d++) { await p.run(); clock.now += DAY; }
  assert.ok(p.main.research.length <= 4 + Object.keys(p.main.s.positions).length, `${p.main.research.length} coins researched when only 4 are on the list`);
});

test('after more than a month asleep it still honours stops and never holds more than six coins', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, names = Array.from({ length: 9 }, (_, i) => `C${i}`), dip = climb(200); dip[155] = dip[154] * 0.5; dip[156] = dip[154];
  const hist = { BTC: bars(climb(200)), ETH: bars(dip), ...Object.fromEntries(names.map((n, i) => [n, bars(climb(200, 10 + i, i % 2 ? 0.004 : 0.001 * (i + 1)))])) }, f = feed(clock, hist), p = await open(clock, f);
  await p.run(); hold(p, 'ETH', dip[149], dip[149] * 0.9, clock.now);
  clock.now += 32 * DAY; await p.run();
  const eth = p.main.s.trades.find(t => t.sym === 'ETH');
  assert.ok(eth?.out < 157 * DAY, `ETH halved on day 155 through its stop, but was held until day ${eth ? Math.floor(eth.out / DAY) : 'forever'}`);
  assert.ok(Object.keys(p.main.s.positions).length <= 6, `holds ${Object.keys(p.main.s.positions).length} coins`);
});

test('a new dollar coin nobody has listed yet is recognised by its flat price', () => {
  const flat = Array.from({ length: 90 }, (_, i) => ({ t: i * DAY, o: 0.99974, h: 0.99979, l: 0.99971, c: 0.9997 + i * 1e-6, v: 2e6 }));   // as SOFID traded on Kraken in December 2026
  const r = evaluate('NEWUSD', 'other', flat);
  assert.equal(r.ok, false, `passed with a score of ${r.score}: "${r.why}"`);
  assert.ok(NOT_CANDIDATES.has('PAX'), 'the backtest traded PAX, a dollar coin, 15 times and lost 15 times');
});

test('a losing sale is never called a kept gain', () => {
  const bot = new Bot(newState()), s = bot.s;
  s.positions.X = { sym: 'X', cat: 'other', qty: 1, entry: 50, cost: 50.4, high: 60, stop: 50.2, at: 0 }; s.cash -= 50.4; s.prices.X = 55;
  bot.tick(1, { X: 50.1 });
  assert.ok(s.trades[0].pnl < 0); assert.doesNotMatch(s.journal.at(-1).text, /kept the gain/, s.journal.at(-1).text);
});

test('a trade sold above its best close did not give anything back', () => {
  assert.doesNotMatch(reviewTrade({ sym: 'X', in: 0, out: 3 * DAY, pct: 0.12, best: 0.05 }).text, /-\d/);
});

test('coins that could not be read are not counted as scanned', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, f = feed(clock, { BTC: bars(climb(200)), SOL: bars(climb(200)), ETH: bars(climb(200)) }), p = await open(clock, f);
  f.broken = 'SOL'; await p.run();
  assert.equal(p.d.scanned, 2);
});

test('the wake-up summary covers everything since the last wake, not just one day', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, eth = climb(200); eth[151] = eth[150] * 0.5;
  const f = feed(clock, { BTC: bars(climb(200)), ETH: bars(eth) }), p = await open(clock, f);
  await p.run(); hold(p, 'ETH', eth[149], eth[149] * 0.8, clock.now);
  clock.now += 5 * DAY; await p.run();
  assert.ok(p.main.s.trades.length); assert.match(p.summary(), /Sold ETH/);
});

test('the local server checks the day\'s low when it was switched off over a single midnight', async () => {
  const clock = { now: 150 * DAY + 13 * HOUR }, sol = bars(climb(200)); sol[150].l = sol[150].o * 0.5;   // a deep dip during day 150, fully recovered
  const f = feed(clock, { BTC: bars(climb(200)), SOL: sol }), file = join(await mkdtemp(join(tmpdir(), 'audit-')), 'state.json');
  const make = () => new Live({ feed: f, file, now: () => clock.now, log() {} }), a = make(); await a.load({}); await a.beat(); assert.equal(a.error, null);
  const s = a.bot.s; s.pending = []; s.positions = { SOL: { sym: 'SOL', cat: 'major', qty: 1, entry: sol[149].c, cost: sol[149].c, high: sol[149].c, stop: sol[150].o * 0.8, at: clock.now, score: 1 } }; s.cash = 1000 - sol[149].c; await a.save();
  clock.now += DAY; const b = make(); await b.load({}); await b.beat(); assert.equal(b.error, null);
  assert.equal(b.bot.s.trades.length, 1, 'SOL halved while it was off and the stop was ignored');
});

test('a dip through the stop that is over within five minutes still sells at the stop, as in the backtest', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, eth = bars(climb(200)), f = feed(clock, { BTC: bars(climb(200)), ETH: eth }), p = await open(clock, f), plain = f.tape;
  f.tape = async (...a) => (await plain(...a)).map(x => ({ ...x, o: x.c, l: a[0] === 'ETH' && x.t === 150 * DAY + 15 * HOUR ? x.c * 0.85 : x.c }));
  await p.run(); const at = eth[149].c, stop = at * 0.93; hold(p, 'ETH', at, stop, clock.now);
  clock.now += DAY; await p.run();
  const sale = p.main.s.trades.find(t => t.sym === 'ETH');
  assert.equal(sale?.out, 150 * DAY + 15 * HOUR); assert.ok(Math.abs(sale.exit - stop * 0.999) < 1e-9);
});

test('a coin taken off the exchange while held does not stop the bot from ever waking again', async () => {
  const clock = { now: 150 * DAY + 12 * 6e4 }, f = feed(clock, { BTC: bars(climb(200)), ETH: bars(climb(200)) }), p = await open(clock, f);
  await p.run(); hold(p, 'ETH', 100, 50, clock.now); f.pairs.delete('ETH');
  for (let d = 0; d < 4; d++) { clock.now += DAY; await p.run(); }
  assert.equal(p.main.s.trades.at(-1).why, 'stopped trading on the exchange'); assert.equal(p.main.s.lastBar, 153 * DAY);
});

test('one coin changing its mind every day is not twenty separate pieces of evidence', () => {
  const calls = Array.from({ length: 50 }, (_, i) => ({ t: i * DAY, sym: 'SOL', code: i % 2 ? 'pass' : 'high', price: 1, btc: 1, ret: 0.1, btcRet: 0 }));
  assert.equal(reportCard(calls).enough, false);
  assert.equal(reportCard(calls.map((c, i) => ({ ...c, sym: `C${i}` }))).enough, true);
});

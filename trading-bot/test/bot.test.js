import test from 'node:test';
import assert from 'node:assert/strict';
import { Bot, LIMITS, PRESETS, newState } from '../engine/bot.js';
import { DAY } from '../engine/math.js';
import { byDay, simulate } from '../engine/sim.js';
import { CATEGORIES, WATCHLIST } from '../engine/universe.js';
import { busiest, evaluate, marketMood, rank } from '../engine/research.js';

const near = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) <= e * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const path = (closes, start = 0) => closes.map((c, i) => ({ t: start + i * DAY, o: i ? closes[i - 1] : c, h: c * 1.01, l: c * 0.99, c, v: 1e9 / c }));
const climb = (n, rate = 0.01, from = 100) => Array.from({ length: n }, (_, i) => from * (1 + rate) ** i * (1 + 0.012 * Math.sin(i)));

/** Run the whole engine on simulated prices, checking the books after every day. */
function run(seed, opts = {}, onDay = () => {}) {
  const bot = new Bot(newState(opts));
  for (const [t, bars] of byDay(simulate(WATCHLIST, 700, { seed }))) { bot.step(t, bars); onDay(bot, t); }
  return bot;
}

test('the books always balance, over many simulated markets', () => {
  for (let seed = 1; seed <= 25; seed++) {
    run(seed, {}, bot => {
      const s = bot.s, open = Object.values(s.positions);
      const realised = s.trades.reduce((x, t) => x + t.pnl, 0), cost = open.reduce((x, p) => x + p.cost, 0);
      near(s.cash, s.deposits + realised - cost);
      assert.ok(s.cash >= -1e-9, 'never borrows');
      assert.ok(open.length <= LIMITS.maxPositions);
      assert.ok(open.every(p => p.stop > 0 && p.qty > 0));
    });
  }
});

test('it never adds money by itself', () => {
  for (let seed = 1; seed <= 25; seed++) assert.equal(run(seed).s.deposits, 1000);
});

test('after the loss limit it sells everything, asks, and buys nothing until answered', () => {
  let seen = 0;
  for (let seed = 1; seed <= 60; seed++) {
    let askedAt = null;
    run(seed, { preset: 'bold', goalPct: 5 }, (bot, t) => {
      if (bot.s.phase !== 'asking') return;
      askedAt ??= t;
      assert.ok(bot.s.request);
      assert.ok(!bot.s.pending.some(o => o.side === 'buy'));
      if (t > askedAt) assert.equal(Object.keys(bot.s.positions).length, 0);
      assert.equal(bot.research.length, WATCHLIST.length, 'research never stops');
    });
    if (askedAt) seen++;
  }
  assert.ok(seen >= 3, `only ${seen} runs reached the loss limit`);
});

function asking() {
  for (let seed = 1; seed <= 200; seed++) {
    const bot = new Bot(newState({ preset: 'bold', goalPct: 5 }));
    for (const [t, bars] of byDay(simulate(WATCHLIST, 700, { seed }))) {
      const before = bot.s.phase;
      bot.step(t, bars);
      if (before === 'asking') return { bot, t };
    }
  }
  assert.fail('no run asked');
}

test('approving adds exactly that cash, and does not count as profit', () => {
  const { bot } = asking(), profit = bot.profit, nav = bot.nav, equity = bot.equity;
  bot.answer('approve', 100);
  assert.equal(bot.s.deposits, 1100); near(bot.equity, equity + 100); near(bot.profit, profit); near(bot.nav, nav);
  assert.equal(bot.s.phase, 'trading'); assert.equal(bot.s.request, null); near(bot.s.stake, bot.equity);
});

test('it refuses more than the owner\'s ceiling, and nonsense amounts', () => {
  const { bot } = asking();
  assert.throws(() => bot.answer('approve', 501), /ceiling/);
  assert.throws(() => bot.answer('approve', -5), /above zero/);
  assert.throws(() => bot.answer('approve', NaN), /above zero/);
  assert.throws(() => bot.answer('maybe'), /Unknown/);
  assert.equal(bot.s.deposits, 1000); assert.ok(bot.s.request);
  assert.ok(bot.request.amount <= bot.capLeft && bot.request.amount > 0);
});

test('after a no it only researches, and waits two weeks before asking again', () => {
  const { bot, t } = asking();
  bot.answer('research');
  const later = byDay(simulate(WATCHLIST, 300, { seed: 3, start: t + DAY }));
  for (const [d, bars] of later) {
    bot.step(d, bars);
    assert.equal(Object.keys(bot.s.positions).length, 0);
    if (d - t < LIMITS.askAgainDays * DAY) assert.equal(bot.s.phase, 'researching');
  }
});

test('stop is final: it sells, and never asks to come back', () => {
  const bot = run(4); bot.halt();
  for (const [d, bars] of byDay(simulate(WATCHLIST, 300, { seed: 3, start: bot.s.t + DAY }))) bot.step(d, bars);
  assert.equal(bot.s.phase, 'researching'); assert.equal(Object.keys(bot.s.positions).length, 0);
  bot.resume(); assert.equal(bot.s.phase, 'trading');
});

test('reaching the goal banks it and waits for a new one', () => {
  let bot, goalDay;
  for (let seed = 1; seed < 100 && !goalDay; seed++) { goalDay = null; bot = run(seed, { goalPct: 0.05 }, (b, t) => { if (b.s.phase === 'goal') goalDay ??= t; }); }
  assert.ok(goalDay); assert.equal(bot.s.phase, 'goal'); assert.equal(bot.invested, 0);
  bot.setGoal(0.1); assert.equal(bot.s.phase, 'trading'); near(bot.target, bot.equity * 1.1);
});

test('three losses in a row trigger a break with no buying', () => {
  const bot = new Bot(newState());
  for (let i = 0; i < 3; i++) {
    bot.s.positions.X = { sym: 'X', cat: 'other', qty: 1, entry: 50, cost: 50, high: 50, stop: 49, at: 0 };
    bot.s.prices.X = 50; bot.s.cash -= 50; bot.s.dayNav = 0;
    bot.tick(i + 1, { X: 48 });
  }
  assert.equal(bot.s.phase, 'cooling'); assert.equal(bot.s.coolUntil, 3 + LIMITS.coolDays * DAY);
});

test('a stop that is jumped over fills at the worse open, not at the stop', () => {
  const bot = new Bot(newState());
  bot.s.positions.X = { sym: 'X', cat: 'other', qty: 1, entry: 50, cost: 50, high: 50, stop: 45, at: 0 }; bot.s.cash -= 50;
  bot.step(DAY, { X: { t: DAY, o: 30, h: 31, l: 29, c: 30, v: 1 } });
  near(bot.s.trades[0].exit, 30 * (1 - CATEGORIES.other.slip));
});

test('it does not chase a price that has run away', () => {
  const bot = new Bot(newState());
  bot.s.pending = [{ side: 'buy', sym: 'X', cost: 50, signal: 10, range: 1, score: 80 }];
  bot.fill(1, { X: 11.5 });
  assert.equal(Object.keys(bot.s.positions).length, 0); assert.equal(bot.s.journal.at(-1).kind, 'skip');
});

test('it buys an uptrend only when bitcoin is friendly', () => {
  const up = climb(150, 0.006), down = climb(150, -0.004);
  for (const [btc, expected] of [[up, true], [down, false]]) {
    const bot = new Bot(newState());
    for (const [t, bars] of byDay({ BTC: path(btc), SOL: path(up) })) bot.step(t, bars);
    assert.equal(Boolean(bot.s.positions.SOL || bot.s.trades.length), expected);
  }
});

test('no peeking: what a day does after the open cannot change what was bought at the open', () => {
  const days = byDay(simulate(WATCHLIST, 500, { seed: 11 })), bot = new Bot(newState());
  let checked = 0;
  days.forEach(([t, bars], i) => {
    if (bot.s.pending.some(o => o.side === 'buy')) {
      const twin = new Bot(structuredClone(bot.s)); twin.warm(structuredClone(bot.hist));
      const crash = Object.fromEntries(Object.entries(bars).map(([k, x]) => [k, { ...x, h: x.o, l: x.o / 2, c: x.o / 2 }]));
      twin.step(t, crash);
      bot.step(t, bars);
      const buys = b => b.s.journal.filter(j => j.t === t && (j.kind === 'buy' || j.kind === 'skip')).map(j => j.text);
      assert.deepEqual(buys(twin), buys(bot));
      if (buys(bot).some(x => x.startsWith('Bought'))) { checked++; assert.ok(twin.equity < bot.equity); }
    } else bot.step(t, bars);
  });
  assert.ok(checked > 10, `only ${checked} days checked`);
});

test('research explains itself and spots new, thin and falling coins', () => {
  assert.match(evaluate('X', 'other', path(climb(20))).why, /Too new/);
  assert.match(evaluate('X', 'other', path(climb(150)).map(b => ({ ...b, v: 1 / b.c }))).why, /thinly/);
  assert.match(evaluate('X', 'other', path(climb(150, -0.01))).why, /50-day/);
  assert.equal(evaluate('X', 'other', path(climb(150, 0.004))).ok, true);
  assert.equal(marketMood(path(climb(50))).known, false);
});

test('saving and reloading the state changes nothing', () => {
  const days = byDay(simulate(WATCHLIST, 400, { seed: 5 })), a = new Bot(newState()); let b;
  days.forEach(([t, bars], i) => {
    if (i === 250) { b = new Bot(JSON.parse(JSON.stringify(a.s))); b.warm(a.hist); }
    a.step(t, bars); b?.step(t, bars);
  });
  assert.deepEqual(JSON.parse(JSON.stringify(a.s)), JSON.parse(JSON.stringify(b.s)));
});

test('bad settings are refused', () => {
  for (const o of [{ startCash: 1 }, { goalPct: 0 }, { preset: 'yolo' }, { preset: 'constructor' }, { startCash: 100, maxTotal: 50 }]) assert.throws(() => newState(o), RangeError);
  assert.deepEqual(Object.keys(PRESETS), ['careful', 'balanced', 'bold']);
});

test('a coin counts as large only while it is among the ten busiest', () => {
  const hist = Object.fromEntries(Array.from({ length: 14 }, (_, i) => [`C${i}`, path(climb(150)).map(b => ({ ...b, v: (i + 1) * 1e8 / b.c }))]));
  const large = rank(hist, () => 'other').filter(r => r.cat === 'major').map(r => r.sym).sort();
  assert.deepEqual(large, ['C10', 'C11', 'C12', 'C13', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9']);
  assert.deepEqual(busiest(hist, 2), ['BTC', 'C13', 'C12']);
});

test('the untested upgrade stays switched off', () => {
  const b = new Bot(newState());
  assert.deepEqual([b.rules.maxRoom, b.rules.confirmDays, b.rules.maxPositions, b.rules.late, b.rules.stopSlip], [0, 0, 6, false, 0]); assert.ok(b.rules.riskSlots > b.rules.maxPositions);
});

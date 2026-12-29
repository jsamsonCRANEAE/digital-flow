import test from 'node:test';
import assert from 'node:assert/strict';
import { Bot, PRESETS, newState } from '../engine/bot.js';
import { DAY } from '../engine/math.js';
import { byDay, simulate } from '../engine/sim.js';
import { WATCHLIST } from '../engine/universe.js';

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-6 * Math.max(1, Math.abs(b)), `${a} is not close to ${b}`);
const first = month => Date.UTC(2027, month, 1);

test('the simple mix pays fees and is evened out on the first of the month', () => {
  const bot = new Bot(newState());
  bot.tick(first(0), { BTC: 100 });
  near(bot.view().mix, 750 + 250 * 0.992);
  bot.tick(first(0) + 10 * DAY, { BTC: 200 });
  near(bot.view().mix, 750 + 496);
  bot.tick(first(1), { BTC: 200 });
  near(bot.view().mix, 1246 - (496 - 0.25 * 1246) * 0.008);
  near(bot.s.mix.btc * 200, 0.25 * 1246);
});

test('an account opened before the mix existed gets the same mix, worked out from its start', () => {
  const prices = [100, 120, 150], fresh = new Bot(newState()), older = new Bot(newState());
  prices.forEach((p, i) => fresh.tick(first(0) + i * DAY, { BTC: p }));
  prices.slice(0, 2).forEach((p, i) => older.tick(first(0) + i * DAY, { BTC: p }));
  older.s.mix = undefined;
  older.s.series = older.s.series.map(p => ({ ...p, x: undefined }));
  older.tick(first(0) + 2 * DAY, { BTC: 150 });
  near(older.view().mix, fresh.view().mix);
  near(older.s.series[1].x, fresh.s.series[1].x);
});

test('cash the owner adds goes into the mix as well', () => {
  const bot = new Bot(newState());
  bot.tick(first(0), { BTC: 100 });
  bot.s.phase = 'asking'; bot.s.request = { id: 1, t: first(0) };
  const before = bot.s.mix.cash + bot.s.mix.btc * 100;
  bot.answer('approve', 100);
  near(bot.s.mix.cash + bot.s.mix.btc * 100, before + 75 + 25 * 0.992);
});

test('each bot really handles risk its own way', () => {
  const made = Object.fromEntries(Object.keys(PRESETS).map(p => [p, new Bot(newState({ preset: p }))]));
  assert.deepEqual(made.careful.rules.skip, ['meme']);
  assert.deepEqual(made.balanced.rules.skip, []);
  assert.deepEqual([made.careful, made.balanced, made.bold].map(b => [b.rules.losingStreak, b.rules.coolDays, b.rules.badDay, b.floor]), [[2, 10, 0.04, 920], [3, 5, 0.04, 880], [4, 5, 0.07, 800]]);
  const memes = { careful: 0, bold: 0 };
  for (let seed = 1; seed <= 12; seed++) for (const preset of Object.keys(memes)) {
    const bot = new Bot(newState({ preset, goalPct: 5 }));
    for (const [t, bars] of byDay(simulate(WATCHLIST, 500, { seed }))) bot.step(t, bars);
    memes[preset] += bot.s.trades.filter(x => x.cat === 'meme').length;
  }
  assert.equal(memes.careful, 0);
  assert.ok(memes.bold > 0);
});

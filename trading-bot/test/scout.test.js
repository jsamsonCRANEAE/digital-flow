import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DAY } from '../engine/math.js';
import { SCOUT, newMemory, pickScouts, rosterChange } from '../engine/scout.js';
import { simulate } from '../engine/sim.js';
import { Practice } from '../server/practice.js';

const coins = (n, dollars) => Object.fromEntries(Array.from({ length: n }, (_, i) => [`C${i}`, { price: 1, dollars: dollars(i) }]));

test('new listings and sudden surges are studied first, and tiny coins never', () => {
  const memory = newMemory(), day1 = coins(60, i => 1e5 + i);
  const first = pickScouts({ tickers: day1, busy: ['C0'], memory, t: DAY });
  assert.equal(Object.keys(first).length, SCOUT.study); assert.ok(!first.C0); assert.ok(!Object.values(first).includes('new'), 'nothing is new on the first day');
  const day2 = { ...day1, C5: { price: 1, dollars: 9e5 }, FRESH: { price: 1, dollars: 2e5 }, DUST: { price: 1, dollars: 100 } };
  const second = pickScouts({ tickers: day2, busy: ['C0'], memory, t: 2 * DAY });
  assert.equal(second.FRESH, 'new'); assert.equal(second.C5, 'surge'); assert.ok(!second.DUST);
});

test('every coin gets its turn within a few days', () => {
  const memory = newMemory(), seen = new Set(), tickers = coins(100, () => 1e5);
  for (let d = 1; d <= 4; d++) Object.keys(pickScouts({ tickers, busy: [], memory, t: d * DAY })).forEach(s => seen.add(s));
  assert.equal(seen.size, 100);
});

/** Forty coins; NEWBIE is quiet at first and then becomes one of the busiest. */
async function setup() {
  const names = ['BTC', ...Array.from({ length: 40 }, (_, i) => `K${i}`), 'NEWBIE'], hist = simulate(names, 330, { seed: 4, start: 0 }), clock = { now: 150 * DAY + 6e5 };
  names.forEach((s, n) => hist[s].forEach((b, i) => { b.v = (s === 'NEWBIE' ? (i > 152 ? 9e8 : 1e5) : 5e7 - n * 1e6) / b.c; }));
  const today = () => Math.floor(clock.now / DAY), at = (s, t) => hist[s][Math.floor((t - 1) / DAY)];
  const feed = { pairs: new Map(names.map(s => [s, {}])), async loadPairs() {}, candidates: (t, n) => Object.entries(t).sort((a, b) => b[1].dollars - a[1].dollars).slice(0, n).map(x => x[0]),
    async tickers() { return Object.fromEntries(names.map(s => [s, { price: at(s, clock.now).o, dollars: hist[s][today() - 1].c * hist[s][today() - 1].v }])); },
    async daily(s, now) { return hist[s].filter(b => b.t + DAY <= now); },
    async tape(s, since, now) { const out = []; for (let t = (Math.floor(since / 36e5) + 1) * 36e5; t <= now; t += 36e5) out.push({ t, o: at(s, t).o, l: at(s, t).o, c: at(s, t).o }); return out; } };
  const dir = await mkdtemp(join(tmpdir(), 'scout-'));
  return { clock, open: () => new Practice({ dir, feed, now: () => clock.now, scan: 35 }).load() };
}

test('a coin that becomes busy joins the list by itself, one leaves, and the notebook says so', async () => {
  const { clock, open } = await setup(), p = await open(); await p.run();
  assert.ok(!p.d.list.includes('NEWBIE')); assert.equal(p.d.list.length, 30);
  let day = null;
  for (let d = 0; d < 40 && !day; d++) { clock.now += DAY; await p.run(); if (p.d.list.includes('NEWBIE')) day = d; }
  assert.ok(day >= 10, `joined after ${day} days; one busy day must not be enough`); assert.equal(p.d.list.length, 30);
  const s = p.snapshot().scout; assert.deepEqual(s.joined.map(x => x.sym), ['NEWBIE']); assert.equal(s.left.length, 1); assert.equal(s.total, 42);
  assert.ok(p.d.notes.some(n => n.kind === 'scout' && n.text.includes('NEWBIE'))); assert.match(p.summary(), /JOINED: NEWBIE/);
});

test('a blocked coin is sold, stays off the list, and can be let back in', async () => {
  const { clock, open } = await setup(), p = await open(); await p.run();
  const bot = p.fleet[2].bot; bot.s.positions.K3 = { sym: 'K3', cat: 'other', qty: 1, entry: bot.s.prices.K3, cost: bot.s.prices.K3, high: bot.s.prices.K3, stop: 0, at: 0 }; bot.s.cash -= bot.s.prices.K3;
  p.act(['block', 'k3']); clock.now += DAY; await p.run();
  assert.ok(!bot.s.positions.K3); assert.equal(bot.s.trades.at(-1).why, 'you blocked it'); assert.ok(!p.d.list.includes('K3'));
  p.act(['unblock', 'K3']); clock.now += DAY; await p.run(); assert.ok(p.d.list.includes('K3'));
  assert.throws(() => p.act(['block', 'BTC']), /bitcoin/i); assert.throws(() => p.act(['block', 'NOPE']), /not/);
});

test('a profile is kept with its coin and does not count as a weekly review', async () => {
  const { open } = await setup(), p = await open(); await p.run();
  p.act(['profile', 'K1', 'A test coin. No red flags found.']);
  assert.equal(p.snapshot().profiles.K1.text, 'A test coin. No red flags found.'); assert.ok(!p.d.notes.some(n => n.kind === 'claude'));
});

test('roster changes', () => assert.deepEqual(rosterChange(['A', 'B'], ['B', 'C']), { joined: ['C'], left: ['A'] }));

test('it scouts once a day, however often it is woken', async () => {
  const { clock, open } = await setup(), p = await open(); await p.run();
  const list = [...p.d.list], usual = JSON.stringify(p.d.scout.memory);
  clock.now += 5 * 36e5; await p.run();
  assert.deepEqual(p.d.list, list); assert.equal(JSON.stringify(p.d.scout.memory), usual);
  clock.now += DAY; await p.run(); assert.notEqual(JSON.stringify(p.d.scout.memory), usual);
});

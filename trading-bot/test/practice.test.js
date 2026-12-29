import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Practice } from '../server/practice.js';
import { Kraken } from '../server/kraken.js';
import { DAY } from '../engine/math.js';
import { simulate } from '../engine/sim.js';
import { GRADE_DAYS, STUDENTS, gradeCalls, judge, logCalls, reportCard, reviewTrade } from '../engine/learn.js';

const MIN5 = 3e5, COINS = ['BTC', 'ETH', 'SOL', 'DOGE', 'PEPE', 'FET'];

/** A market whose five-minute prices really do make up its daily bars. */
function market(clock, seed = 5) {
  const hist = simulate(COINS, 420, { seed, start: 0 });
  const priceAt = (sym, t) => {   // open, then low, then high, then close, in straight lines
    const b = hist[sym][Math.min(419, Math.floor((t - 1) / DAY))], x = ((t - 1) % DAY + 1) / DAY, pts = [b.o, b.l, b.h, b.c], i = Math.min(2, Math.floor(x * 3)), f = x * 3 - i;
    return pts[i] + (pts[i + 1] - pts[i]) * f;
  };
  return { hist, fail: null, pairs: new Map(COINS.map(c => [c, {}])), async loadPairs() {}, candidates: () => COINS,
    async tickers() { return Object.fromEntries(COINS.map(c => [c, { price: priceAt(c, clock.now) }])); },
    async daily(sym, now) { if (this.fail === sym) throw new Error('down'); return hist[sym].filter(b => b.t + DAY <= now); },
    async tape(sym, since, now) { const out = []; for (let t = (Math.floor(since / MIN5) + 1) * MIN5; t <= now; t += MIN5) out.push({ t, c: priceAt(sym, t) }); return out; } };
}
async function setup(seed, day = 150) {
  const clock = { now: day * DAY + 12 * 6e4 - 2 * 6e4 }, dir = await mkdtemp(join(tmpdir(), 'practice-')), feed = market(clock, seed);
  const open = () => new Practice({ dir, feed, now: () => clock.now, history: { control: { meanRet: 0.1 }, patient: { meanRet: 0.1 } } }).load();
  return { clock, dir, feed, open };
}

test('waking once a day gives the same account as watching all day long', async () => {
  let traded = 0;
  for (const seed of [2, 5, 8]) {
    const a = await setup(seed), b = await setup(seed), once = await a.open(), often = await b.open();
    await once.run(); await often.run();
    for (let d = 0; d < 70; d++) {
      a.clock.now += DAY; await once.run();
      for (let h = 0; h < 6; h++) { b.clock.now += DAY / 6; await often.run(); }
      assert.ok(Math.abs(once.main.equity - often.main.equity) < 1e-6, `day ${d}: ${once.main.equity} against ${often.main.equity}`);
    }
    assert.deepEqual(once.d.main.trades, often.d.main.trades); traded += once.d.main.trades.length;
  }
  assert.ok(traded > 10, `only ${traded} trades`);
});

test('after days asleep it still sells where the market was, and the chart never runs backwards', async () => {
  const { clock, open } = await setup(5), p = await open();
  await p.run();
  for (const gap of [1, 1, 5, 1, 12, 1, 1, 3, 1, 9, 2, 1, 1, 7]) { clock.now += gap * DAY; await p.run(); }
  const ts = p.d.main.series.map(x => x.t);
  assert.ok(ts.every((t, i) => !i || t > ts[i - 1])); assert.equal(p.d.main.lastBar, Math.floor(clock.now / DAY) * DAY - DAY);
  for (const { s } of p.students) assert.ok(s.navs.every(([t], i) => !i || t - s.navs[i - 1][0] === DAY), 'one mark a day, none missed');
});

test('saving and waking up again changes nothing; notes and report are written', async () => {
  const { clock, dir, open } = await setup(8); let p = await open();
  const q = await setup(8), steady = await q.open();
  for (let d = 0; d < 60; d++) { await p.run(); await p.save(); p = await open(); await steady.run(); clock.now += DAY; q.clock.now += DAY; }
  assert.deepEqual(JSON.parse(JSON.stringify(p.d.main)), JSON.parse(JSON.stringify(steady.d.main)));
  const live = JSON.parse(await readFile(join(dir, 'live.json'), 'utf8')), book = await readFile(join(dir, 'NOTEBOOK.md'), 'utf8');
  assert.equal(live.day, 60); assert.equal(live.league.length, STUDENTS.length); assert.ok(live.report.graded > 0);
  assert.equal(live.notes.filter(n => n.kind === 'trade').length, p.d.main.trades.length); assert.match(book, /Day 60 of 90/);
});

test('if a coin it holds cannot be read, it stops rather than guesses', async () => {
  const { clock, feed, open } = await setup(5), p = await open(); await p.run();
  feed.fail = 'BTC'; clock.now += DAY; const before = JSON.stringify(p.d);
  await assert.rejects(p.run(), /down/); assert.equal(JSON.stringify(p.d), before);
});

const navs = (days, end) => Array.from({ length: days + 1 }, (_, i) => [i * DAY, 1 + (end - 1) * i / days]);
const pupil = o => ({ id: 'patient', navs: navs(70, 1.08), trades: 20, worst: 0.05, ...o }), control = { navs: navs(70, 1.02), trades: 20, worst: 0.05 }, past = { control: { meanRet: 0.12 }, patient: { meanRet: 0.12 } };
test('a rule is proposed only when every hurdle is cleared', () => {
  assert.equal(judge(pupil(), control, past).cleared, true);
  const lucky = navs(70, 1.08).map(([t], i) => [t, i <= 35 ? 1.08 : 1.08 - 0.0001 * i]);
  for (const [why, o, h] of [['too soon', { navs: navs(40, 1.2) }, past], ['too few trades', { trades: 9 }, past], ['barely ahead', { navs: navs(70, 1.04) }, past], ['deep dips', { worst: 0.09 }, past], ['one lucky spell', { navs: lucky }, past],
    ['worse in the past', {}, { control: { meanRet: 0.12 }, patient: { meanRet: 0.05 } }], ['never tested', {}, null]]) assert.equal(judge(pupil(o), control, h).cleared, false, why);
});

test('a rule changes only with a cleared proposal and a yes', async () => {
  const { open } = await setup(5), p = await open(); await p.run();
  assert.throws(() => p.act(['adopt', 'patient']), /not cleared/); assert.throws(() => p.act(['adopt', 'control']), /No student/);
  p.d.proposal = { id: 'patient', t: 0 }; const money = p.main.equity; p.act(['adopt', 'patient']);
  assert.equal(p.main.rules.stopRanges, 4); assert.equal(p.main.equity, money);
  assert.equal(p.students.find(s => s.id === 'quick').bot.rules.stopRanges, 2); assert.equal(p.students.find(s => s.id === 'weather').bot.rules.stopRanges, 4);
});

test('calls are graded against bitcoin after 14 days, not before', () => {
  const calls = [], r = (sym, code) => ({ sym, code, price: 10 });
  logCalls(calls, [r('BTC', 'pass'), r('SOL', 'pass'), r('FET', 'trend'), r('NEW', 'new')], DAY, 100, true);
  logCalls(calls, [r('SOL', 'pass'), r('FET', 'high')], 2 * DAY, 100, true);
  assert.deepEqual(calls.map(c => c.sym + c.code), ['SOLpass', 'FETtrend', 'FEThigh']);
  const due = DAY + GRADE_DAYS * DAY, closes = { SOL: { [due]: 13 }, FET: { [due]: 9 }, BTC: { [due]: 110 } };
  assert.equal(gradeCalls(calls, closes, due - 1), 0); assert.equal(gradeCalls(calls, closes, due), 2);
  const card = reportCard(calls); assert.ok(Math.abs(card.rows[0].edge - 0.2) < 1e-9); assert.ok(Math.abs(card.gap - 0.4) < 1e-9); assert.equal(card.enough, false);
});

test('trade notes say what happened', () => {
  const t = { sym: 'X', in: 0, out: 3 * DAY };
  assert.equal(reviewTrade({ ...t, pct: -0.1, best: 0.01 }).lesson, 'false start'); assert.equal(reviewTrade({ ...t, pct: -0.02, best: 0.2 }).lesson, 'gave it back'); assert.match(reviewTrade({ ...t, pct: 0.1, best: 0.3 }).text, /20 points/);
});

test('reads Kraken five-minute rows, and longer ones after a long gap', async () => {
  const asked = [], now = 100 * DAY, k = new Kraken({ gap: 0, fetch: async u => { const m = Number(new URL(u).searchParams.get('interval')); asked.push(m); return { ok: true, json: async () => ({ error: [], result: { SOLUSD: [2, 1, 0].map(i => [now / 1000 - i * m * 60, '1', '1', '1', '5', '1', '1', 1]), last: 0 } }) }; } });
  k.pairs.set('SOL', { name: 'SOLUSD' });
  const rows = await k.tape('SOL', now - DAY, now); await k.tape('SOL', now - 10 * DAY, now); await k.tape('SOL', now - 60 * DAY, now);
  assert.deepEqual(asked, [5, 60, 1440]); assert.deepEqual(rows, [{ t: now - MIN5, o: 1, l: 1, c: 5 }, { t: now, o: 1, l: 1, c: 5 }], 'the unfinished five minutes are left out');
});

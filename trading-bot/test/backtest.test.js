import test from 'node:test';
import assert from 'node:assert/strict';
import { busiestAt, study } from '../server/backtest.js';
import { splitAtGaps } from '../server/history.js';
import { DAY } from '../engine/math.js';
import { simulate } from '../engine/sim.js';
import { WATCHLIST } from '../engine/universe.js';

test('coins are picked using only what was known at the time', () => {
  const flat = v => Array.from({ length: 100 }, (_, i) => ({ t: i * DAY, o: 1, h: 1, l: 1, c: 1, v: v(i) }));
  const hist = { BTC: flat(() => 100), OLD: flat(() => 50), LATER: flat(i => i < 60 ? 1 : 1e9), DEAD: flat(() => 500).slice(0, 40) };
  assert.deepEqual([...busiestAt(hist, 60 * DAY, 2)].sort(), ['BTC', 'OLD']);
  assert.ok(busiestAt(hist, 95 * DAY, 2).has('LATER'));
  assert.ok(busiestAt(hist, 35 * DAY, 1).has('DEAD'), 'coins that died later still count while alive');
});

test('a relaunched ticker is treated as a new coin', () => {
  const at = d => ({ t: d * DAY });
  assert.deepEqual(Object.keys(splitAtGaps('LUNA', [at(1), at(2), at(20), at(21)])), ['LUNA', 'LUNA.2']);
});

test('every trial ends in exactly one outcome', () => {
  const r = study(simulate(WATCHLIST, 1100, { seed: 2 }), { count: 10 });
  assert.equal(r.goal + r.neither + r.limit, r.runs); assert.ok(r.runs > 15);
});

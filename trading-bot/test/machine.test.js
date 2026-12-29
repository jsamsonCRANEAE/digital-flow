// The animation must never tell a different story from the account.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Bot, newState } from '../engine/bot.js';
import { byDay, simulate } from '../engine/sim.js';
import { WATCHLIST } from '../engine/universe.js';

let next = null, now = 0;
const pen = () => ({ fillRect() {}, drawImage() {}, fillStyle: '', globalAlpha: 1, imageSmoothingEnabled: true });
const canvas = width => { const g = pen(); return { clientWidth: width, style: {}, getContext: () => g }; };
Object.assign(globalThis, { matchMedia: () => ({ matches: false }), ResizeObserver: class { observe() {} }, requestAnimationFrame: f => { next = f; return 1; }, self: globalThis,
  document: { hidden: false, createElement: () => canvas(10) } });
const { createMachine } = await import('../web/machine.js');
const frames = n => { for (let i = 0; i < n; i++) { now += 50; const f = next; next = null; f(now); } };
const syms = bot => Object.keys(bot.s.positions).sort();

for (const width of [1200, 380]) test(`the tubes match the coins really held, whatever happens (${width} wide)`, () => {
  let buys = 0, sells = 0, checked = 0;
  for (let seed = 1; seed <= 4; seed++) {
    const caption = { textContent: '' }, machine = createMachine(canvas(width), caption), bot = new Bot(newState({ preset: 'bold', goalPct: 5 }));
    let first = true;
    for (const [t, bars] of byDay(simulate(WATCHLIST, 330, { seed }))) {
      const lines = bot.s.journal.length;
      bot.step(t, bars);
      if (first) machine.reset(bot.view(), true); else machine.sync(bot.view(), true);
      first = false;
      const said = bot.s.journal.slice(lines); buys += said.filter(j => j.kind === 'buy').length; sells += said.filter(j => j.kind === 'win' || j.kind === 'loss').length;
      if (said.length) { let n = 0; while (machine.busy() && n++ < 2000) frames(1); assert.ok(n < 2000, 'the animation finishes'); frames(3); assert.deepEqual(machine.held, syms(bot)); checked++; } else frames(1);
    }
    assert.notEqual(caption.textContent, '');
  }
  assert.ok(buys > 30 && sells > 30 && checked > 30, `${buys} buys, ${sells} sells, ${checked} checks`);
});

test('a flood of trades is cut short, not queued for ever, and still ends in the right place', () => {
  const machine = createMachine(canvas(1200), { textContent: '' }), bot = new Bot(newState({ goalPct: 5 })), days = byDay(simulate(WATCHLIST, 500, { seed: 2 }));
  machine.reset(bot.view()); for (const [t, bars] of days) bot.step(t, bars);
  machine.sync(bot.view()); let n = 0; while (machine.busy() && n++ < 1500) frames(1);
  assert.ok(n < 1500); frames(3); assert.deepEqual(machine.held, syms(bot));
});

test('acting out old trades returns to the real account afterwards', () => {
  const machine = createMachine(canvas(1200), { textContent: '' }), bot = new Bot(newState({ goalPct: 5 }));
  for (const [t, bars] of byDay(simulate(WATCHLIST, 260, { seed: 8 }))) bot.step(t, bars);
  assert.equal(machine.recall(bot.view()), true); let n = 0; while (machine.busy() && n++ < 1500) frames(1); frames(3); assert.deepEqual(machine.held, syms(bot));
});

// The page must tell the truth about the saved account. It runs here in a stand-in browser: just enough of one to read the words.
import test from 'node:test';
import assert from 'node:assert/strict';
import { cp, mkdtemp, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { Bot, newState } from '../engine/bot.js';
import { STUDENTS, judge, reportCard } from '../engine/learn.js';
import { DAY } from '../engine/math.js';

const root = fileURLToPath(new URL('..', import.meta.url)), dir = await mkdtemp(join(tmpdir(), 'page-'));
await cp(join(root, 'engine'), join(dir, 'engine'), { recursive: true }); await cp(join(root, 'web/machine.js'), join(dir, 'machine.js')); await writeFile(join(dir, 'package.json'), '{"type":"module"}');
let copy = 0;

/** Open the page on a saved account and return the words in each part. */
async function show(snap) {
  const made = {}, node = () => new Proxy({ dataset: {}, style: {}, classList: { toggle() {} }, clientWidth: 800, clientHeight: 400, textContent: '', innerHTML: '', hidden: false }, { get: (o, k) => k in o ? o[k] : k === 'querySelectorAll' ? () => [] : k === 'querySelector' ? () => null : k === 'closest' ? () => node() : typeof k === 'string' ? () => {} : undefined });
  const before = Object.fromEntries(['document', 'fetch', 'ResizeObserver', 'matchMedia', 'cancelAnimationFrame'].map(k => [k, globalThis[k]]));
  Object.assign(globalThis, { document: { getElementById: id => made[id] ??= node(), addEventListener() {} }, ResizeObserver: class { observe() {} }, matchMedia: () => ({ matches: false }), cancelAnimationFrame() {}, self: globalThis,
    fetch: async path => path === 'data/live/live.json' ? { ok: true, headers: { get: () => 'application/json' }, json: async () => JSON.parse(JSON.stringify(snap)) } : { ok: false } });
  try {
    const file = join(dir, `app${++copy}.js`); await cp(join(root, 'web/app.js'), file); await import(pathToFileURL(file)); await new Promise(r => setTimeout(r, 30));
    return Object.fromEntries(Object.entries(made).map(([k, n]) => [k, `${n.textContent} ${n.innerHTML}`.replace(/<[^>]+>/g, ' ')]));
  } finally { Object.assign(globalThis, before); }
}

function saved({ phase = 'trading', holding = [], friendly = true, updated = Date.now(), pupils = [] } = {}) {
  const bot = new Bot(newState()), s = bot.s; s.t = updated; s.phase = phase; bot.mood = { ok: friendly, known: true, gap: friendly ? 0.1 : -0.1, avg: 100, price: friendly ? 110 : 90 };
  for (const sym of holding) { s.positions[sym] = { sym, cat: 'major', qty: 2, entry: 100, cost: 200, high: 100, stop: 80, at: updated - DAY }; s.prices[sym] = 100; s.cash -= 200; }
  s.series = [0, 1, 2].map(i => ({ t: updated - (2 - i) * DAY, v: 1000, in: 0, d: 1000, b: 1000, p: phase, m: friendly }));
  const card = { navs: [[updated, 1]], trades: 0, worst: 0 };
  return { updated, started: updated - 5 * DAY, day: 6, days: 90, scanned: 40, view: bot.view(), report: reportCard([]), notes: [], proposal: null, adopted: [],
    league: STUDENTS.map(x => ({ id: x.id, name: x.name, what: x.what, trades: 0, worst: 0, holding: pupils, ...judge({ id: x.id, ...card }, card) })) };
}

test('it does not say the goal is banked while coins are still held', async () => {
  const still = await show(saved({ phase: 'goal', holding: ['ETH'] }));
  assert.doesNotMatch(still.say, /safely in cash/); assert.doesNotMatch(still.ask, /sold everything|banked/);
  const done = await show(saved({ phase: 'goal' })); assert.match(done.say, /safely in cash/); assert.match(done.ask, /sold everything/);
});

test('it does not blame an unfriendly market when students are already holding coins', async () => {
  assert.doesNotMatch((await show(saved({ pupils: ['ETH'] }))).learnLead, /Nobody has traded|unfriendly/);
  assert.doesNotMatch((await show(saved())).learnLead, /unfriendly/);
  assert.match((await show(saved({ friendly: false }))).learnLead, /unfriendly/);
});

test('it says so when the daily check has been missed', async () => {
  assert.match((await show(saved({ updated: Date.now() - 3 * DAY }))).mode, /missed/i);
  assert.doesNotMatch((await show(saved({ updated: Date.now() - 20 * 36e5 }))).mode, /missed/i);
});

test('it does not say it is waiting for a coin when it is waiting for the owner', async () => {
  for (const phase of ['goal', 'asking', 'researching']) assert.doesNotMatch((await show(saved({ phase }))).holds, /waiting for a coin|Until bitcoin/, phase);
  assert.match((await show(saved())).holds, /waiting for a coin/);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile, readdir, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { request } from 'node:http';
import { Kraken } from '../server/kraken.js';
import { Live } from '../server/live.js';
import { app } from '../server/index.js';
import { DAY } from '../engine/math.js';
import { simulate } from '../engine/sim.js';

const COINS = { BTC: ['XXBTZUSD', 'XBTUSD', 'XBT/USD'], DOGE: ['XDGUSD', 'XDGUSD', 'XDG/USD'], SOL: ['SOLUSD', 'SOLUSD', 'SOL/USD'], FET: ['FETUSD', 'FETUSD', 'FET/USD'] };

/** A stand-in for Kraken that answers in Kraken's own format. */
function fakeKraken(clock, seed = 5) {
  const hist = simulate(Object.keys(COINS), 500, { seed, start: 0 }), fake = { down: false, calls: 0, hist };
  const today = () => Math.floor(clock.now / DAY);
  fake.fetch = async url => {
    fake.calls++;
    if (fake.down) throw new Error('network down');
    const u = new URL(url), json = result => ({ ok: true, json: async () => ({ error: [], result }) });
    if (u.pathname.endsWith('AssetPairs')) return json({ ...Object.fromEntries(Object.values(COINS).map(([k, altname, wsname]) => [k, { altname, wsname, status: 'online' }])),
      USDTZUSD: { altname: 'USDTUSD', wsname: 'USDT/USD', status: 'online' }, XXBTZEUR: { altname: 'XBTEUR', wsname: 'XBT/EUR', status: 'online' }, OLDUSD: { altname: 'OLDUSD', wsname: 'OLD/USD', status: 'cancel_only' } });
    if (u.pathname.endsWith('Ticker')) return json(Object.fromEntries(Object.entries(COINS).map(([s, [k]]) => [k, { c: [String(hist[s][today()].o), '1'], v: ['1', '1000000'], p: ['1', String(hist[s][today()].o)] }])));
    const sym = Object.keys(COINS).find(s => COINS[s][1] === u.searchParams.get('pair'));
    return json({ [COINS[sym][0]]: hist[sym].slice(0, today() + 1).map(b => [b.t / 1000, b.o, b.h, b.l, b.c, b.c, b.v, 9].map((x, i) => i && i < 7 ? String(x) : x)), last: 1 });
  };
  return fake;
}

async function setup(day = 200) {
  const clock = { now: day * DAY + 3600e3 }, fake = fakeKraken(clock), file = join(await mkdtemp(join(tmpdir(), 'coolhead-')), 'state.json');
  const make = () => new Live({ feed: new Kraken({ fetch: fake.fetch, gap: 0 }), file, now: () => clock.now, log() {} });
  const live = make(); await live.load({});
  return { clock, fake, file, live, make };
}

test('reads Kraken: renames XBT and XDG, drops euros, stablecoins, closed markets and today\'s unfinished bar', async () => {
  const { clock, fake } = await setup(), k = new Kraken({ fetch: fake.fetch, gap: 0 });
  await k.loadPairs();
  assert.deepEqual([...k.pairs.keys()].sort(), ['BTC', 'DOGE', 'FET', 'SOL']);
  const bars = await k.daily('BTC', clock.now);
  assert.equal(bars.length, 200); assert.equal(bars.at(-1).t, 199 * DAY); assert.equal(typeof bars[0].c, 'number');
});

test('runs day after day, trades, and survives a restart', async () => {
  const { clock, live, file, make } = await setup(120);
  for (let i = 0; i < 150; i++) { await live.beat(); assert.equal(live.error, null); clock.now += DAY; }
  assert.ok(live.bot.s.series.every((x, i, l) => !i || x.t > l[i - 1].t), 'the chart never runs backwards');
  assert.ok(live.bot.s.trades.length > 3, `only ${live.bot.s.trades.length} trades`);
  const again = make(); await again.load({});
  assert.deepEqual(again.bot.s, JSON.parse(await readFile(file, 'utf8')));
  await again.beat(); await live.beat();
  assert.equal(again.error, null); assert.equal(again.bot.equity, live.bot.equity);
});

test('after days switched off it does not pretend to have bought in the past', async () => {
  const { clock, live, make } = await setup(120);
  await live.beat();
  const bought = live.bot.s.journal.filter(j => j.kind === 'buy').length;
  clock.now += 40 * DAY;
  const again = make(); await again.load({}); await again.beat();
  const wake = clock.now;
  for (const j of again.bot.s.journal.filter(j => j.kind === 'buy').slice(bought)) assert.equal(j.t, wake);
  assert.equal(again.bot.s.lastBar, 159 * DAY);
});

test('when prices stop, it says so and changes nothing', async () => {
  const { clock, fake, live } = await setup();
  await live.beat();
  const before = JSON.stringify(live.bot.s);
  fake.down = true; clock.now += 60e3;
  await live.beat();
  assert.match(live.error, /network down/); assert.equal(JSON.stringify(live.bot.s), before);
  fake.down = false; await live.beat(); assert.equal(live.error, null);
});

test('a damaged state file stops the start instead of wiping the account', async () => {
  const { file, make } = await setup();
  await writeFile(file, '{"cash":');
  await assert.rejects(make().load({}), /Move it aside/);
});

test('the server answers only this computer, checks actions, and hides the state file', async () => {
  const { live, file } = await setup();
  await live.beat();
  let port; const server = app({ live, port: () => port });
  await new Promise(r => server.listen(0, '127.0.0.1', r)); port = server.address().port;
  const call = (path, { method = 'GET', headers = {}, body } = {}) => new Promise((ok, no) => {
    const q = request({ host: '127.0.0.1', port, path, method, headers: { host: `localhost:${port}`, ...headers } }, r => { let s = ''; r.on('data', c => s += c).on('end', () => ok({ code: r.statusCode, body: s })); });
    q.on('error', no); q.end(body);
  });
  const post = (o, headers = {}) => call('/api/action', { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body: JSON.stringify(o) });
  try {
    assert.equal(JSON.parse((await call('/api/state')).body).mode, 'live');
    assert.equal((await call('/api/state', { headers: { host: 'evil.example' } })).code, 403);
    assert.equal((await post({ type: 'halt' }, { origin: 'http://evil.example' })).code, 403);
    assert.equal((await post({ type: 'halt' }, { 'content-type': 'text/plain' })).code, 405);
    for (const p of ['/data/state.json', '/../package.json', '/%2e%2e/package.json', '/engine/..%2fpackage.json', '/data/cache/x.json']) assert.equal((await call(p)).code, 404, p);
    assert.equal((await call('/engine/bot.js')).code, 200);
    assert.equal((await post({ type: 'answer', choice: 'approve', amount: 9 })).code, 400);
    assert.equal(JSON.parse((await post({ type: 'halt' })).body).view.phase, 'researching');
    assert.equal(JSON.parse((await post({ type: 'new', startCash: 500, goalPct: 0.1, preset: 'careful', maxTotal: 500 })).body).view.deposits, 500);
    assert.equal((await readdir(join(file, '..'))).filter(f => /^state-\d+\.json$/.test(f)).length, 1, 'the old account is kept');
  } finally { server.close(); await live.busy; await live.saving; }
});

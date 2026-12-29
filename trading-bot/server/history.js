// Binance's public price archive: years of daily bars for every coin it ever listed against USDT, including dead ones.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { DAY } from '../engine/math.js';
import { NOT_CANDIDATES } from '../engine/universe.js';

const BASE = 'https://data-api.binance.vision/api/v3';

async function get(path) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(`${BASE}/${path}`, { signal: AbortSignal.timeout(30000) });
      if (r.ok) return await r.json();
      throw new Error(`${r.status} for ${path}`);
    } catch (e) { if (i >= 4) throw e; await new Promise(r => setTimeout(r, 1000 * 2 ** i)); }
  }
}

/** Every coin ever paired with USDT, trading or not. Leveraged tokens and stablecoins are left out. */
export async function allCoins() {
  const pairs = (await get('exchangeInfo')).symbols.filter(s => s.quoteAsset === 'USDT').map(s => s.baseAsset), have = new Set(pairs);
  return pairs.filter(b => /^[A-Z0-9]+$/.test(b) && !NOT_CANDIDATES.has(b) && !['UP', 'DOWN', 'BULL', 'BEAR'].some(x => b.endsWith(x) && (have.has(b.slice(0, -x.length)) || b === x)));
}

export async function dailyBars(coin, { dir, now = Date.now(), frozen = false }) {
  const file = join(dir, `${coin}.json`), today = Math.floor(now / DAY) * DAY;
  try { const c = JSON.parse(await readFile(file, 'utf8')); if (frozen || c.upTo === today) return c.bars; } catch { /* not cached yet */ }
  const bars = [];
  for (let from = 0; ;) {
    const rows = await get(`klines?symbol=${coin}USDT&interval=1d&limit=1000&startTime=${from}`);
    for (const r of rows) if (r[0] < today) bars.push({ t: r[0], o: +r[1], h: +r[2], l: +r[3], c: +r[4], v: +r[5] });
    if (rows.length < 1000) break;
    from = rows.at(-1)[0] + 1;
  }
  await mkdir(dir, { recursive: true });
  await writeFile(file, JSON.stringify({ upTo: today, bars }));
  return bars;
}

/** A gap of three days or more means a relaunch or a new coin under an old ticker (LUNA did this), so history restarts under a new name. */
export function splitAtGaps(coin, bars) {
  const out = {};
  let name = coin, n = 1;
  bars.forEach((b, i) => { if (i && b.t - bars[i - 1].t >= 3 * DAY) name = `${coin}.${++n}`; (out[name] ??= []).push(b); });
  return out;
}

/** `frozen` uses the files already saved, whatever their date, so a test can be repeated exactly. */
export async function download({ dir, coins, log = () => {}, frozen = false }) {
  coins ??= await allCoins();
  const hist = {}; let next = 0, done = 0;
  await Promise.all(Array.from({ length: 6 }, async () => {
    while (next < coins.length) {
      const coin = coins[next++];
      Object.assign(hist, splitAtGaps(coin, await dailyBars(coin, { dir, frozen })));
      if (++done % 50 === 0) log(`${done} of ${coins.length} coins`);
    }
  }));
  return hist;
}

// Kraken's public market data. No account and no key: this file cannot place an order.
import { DAY } from '../engine/math.js';
import { NOT_CANDIDATES, WATCHLIST } from '../engine/universe.js';

const RENAME = { XBT: 'BTC', XDG: 'DOGE' };
const wait = ms => new Promise(r => setTimeout(r, ms));

export class Kraken {
  constructor({ base = 'https://api.kraken.com', fetch = globalThis.fetch, gap = 1100 } = {}) {
    Object.assign(this, { base, fetch, gap, pairs: new Map(), byKey: new Map(), last: 0 });
  }

  async #get(path) {
    for (let tries = 0; ; tries++) {
      await wait(Math.max(0, this.last + this.gap - Date.now()));   // about one call a second, as Kraken asks
      this.last = Date.now();
      try {
        const res = await this.fetch.call(undefined, `${this.base}/0/public/${path}`, { signal: AbortSignal.timeout(15000) });
        if (!res.ok) throw new Error(`Kraken answered ${res.status}`);
        const body = await res.json();
        if (body.error?.length) throw new Error(`Kraken: ${body.error.join(', ')}`);
        return body.result;
      } catch (e) {
        if (tries >= 2) throw e;
        await wait(this.gap * 3 * (tries + 1));
      }
    }
  }

  /** Every coin with an open US dollar market. */
  async loadPairs() {
    const pairs = new Map();
    for (const [key, p] of Object.entries(await this.#get('AssetPairs'))) {
      const [b, q] = (p.wsname ?? '').split('/');
      if (q !== 'USD' || p.status !== 'online') continue;
      const sym = RENAME[b] ?? b;
      if (/^[A-Z0-9]+$/.test(sym) && !NOT_CANDIDATES.has(sym)) pairs.set(sym, { key, name: p.altname });
    }
    if (!pairs.has('BTC')) throw new Error('Kraken did not list bitcoin; not trusting this answer');
    this.pairs = pairs;
    this.byKey = new Map([...pairs].map(([sym, p]) => [p.key, sym]));
  }

  /** Last price and dollars traded in 24 hours, for every coin, in one call. */
  async tickers() {
    const out = {};
    for (const [key, t] of Object.entries(await this.#get('Ticker'))) {
      const sym = this.byKey.get(key), price = Number(t.c?.[0]);
      if (sym && price > 0) out[sym] = { price, dollars: Number(t.v?.[1]) * Number(t.p?.[1]) || 0 };
    }
    return out;
  }

  /** The watchlist plus the busiest other coins. */
  candidates(tickers, count = 40) {
    const busy = Object.entries(tickers).sort((a, b) => b[1].dollars - a[1].dollars).map(([s]) => s);
    return [...new Set([...WATCHLIST.filter(s => tickers[s]), ...busy])].slice(0, Math.max(count, WATCHLIST.length));
  }

  /** What the market really did since `since`: the first, lowest and last price in every five minutes (hourly or daily if the gap is too long for Kraken's 720 rows). */
  async tape(sym, since, now = Date.now()) {
    const p = this.pairs.get(sym);
    if (!p) return [];
    const minutes = [5, 60, 1440].find(m => now - since < 700 * m * 6e4) ?? 1440;
    const result = await this.#get(`OHLC?pair=${encodeURIComponent(p.name)}&interval=${minutes}`);
    const rows = Object.entries(result).find(([k]) => k !== 'last')?.[1] ?? [];
    return rows.map(r => ({ t: (r[0] + minutes * 60) * 1000, o: +r[1], l: +r[3], c: +r[4] })).filter(x => x.t > since && x.t <= now && x.c > 0);
  }

  /** Finished daily bars, oldest first. Kraken's last row is today's unfinished bar, so it is dropped. */
  async daily(sym, now = Date.now()) {
    const p = this.pairs.get(sym);
    if (!p) throw new Error(`${sym} is not traded against dollars on Kraken`);
    const result = await this.#get(`OHLC?pair=${encodeURIComponent(p.name)}&interval=1440`);
    const rows = Object.entries(result).find(([k]) => k !== 'last')?.[1] ?? [];
    return rows.map(r => ({ t: r[0] * 1000, o: +r[1], h: +r[2], l: +r[3], c: +r[4], v: +r[6] })).filter(b => b.t + DAY <= now && b.c > 0);
  }
}

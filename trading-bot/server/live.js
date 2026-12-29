import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';
import { Bot, newState } from '../engine/bot.js';
import { DAY } from '../engine/math.js';
import { busiest } from '../engine/research.js';

/** Runs the bot on live prices with pretend money. */
export class Live {
  constructor({ feed, file, now = Date.now, log = console.log, scan = 45 }) {
    Object.assign(this, { feed, file, now, log, scan, tracked: [], bot: null, ready: false, busy: null, lastOk: null, error: null, progress: 'Starting' });
  }

  async load(defaults) {
    let state;
    try { state = JSON.parse(await readFile(this.file, 'utf8')); } catch (e) {
      if (e.code !== 'ENOENT') throw new Error(`Could not read ${this.file}: ${e.message}. Move it aside to start fresh.`);
      state = newState(defaults);
    }
    this.bot = new Bot(state, { every: 6e5 });
  }

  /** Write to a side file, then swap, so a crash can never leave half a state. */
  save() {
    const body = JSON.stringify(this.bot.s);
    return this.saving = (this.saving ?? Promise.resolve()).catch(() => {}).then(async () => {
      await mkdir(dirname(this.file), { recursive: true });
      await writeFile(this.file + '.tmp', body);
      await rename(this.file + '.tmp', this.file);
    });
  }

  /** Fetch daily history for every candidate. A coin we hold must not be skipped; any other may be. */
  async #history() {
    await this.feed.loadPairs();
    const tickers = await this.feed.tickers(), held = Object.keys(this.bot.s.positions), must = new Set(['BTC', ...held]);
    this.tracked = [...new Set([...must, ...this.feed.candidates(tickers, this.scan)])];
    const hist = {};
    let done = 0;
    for (const sym of this.tracked) {
      this.progress = `Researching ${sym}, ${++done} of ${this.tracked.length}`;
      try { hist[sym] = await this.feed.daily(sym, this.now()); } catch (e) {
        if (must.has(sym) && this.feed.pairs.has(sym)) throw e;
        this.log(`skipped ${sym}: ${e.message}`);
      }
    }
    return hist;
  }

  /** Bring the bot up to the last finished day. */
  async catchUp() {
    const bot = this.bot, hist = await this.#history(), last = hist.BTC.at(-1)?.t;
    if (!last) throw new Error('No bitcoin history came back');
    const from = bot.s.lastBar ?? last - DAY;
    const seen = Object.fromEntries(Object.entries(hist).map(([k, b]) => [k, b.filter(x => x.t <= from)]));
    bot.hist = {}; bot.warm(seen);
    bot.only = new Set([...busiest(hist), ...Object.keys(bot.s.positions)]);   // the same 30-coin rule as the tests
    for (let t = from + DAY; t <= last; t += DAY) {
      const bars = Object.fromEntries(Object.entries(hist).flatMap(([k, b]) => { const x = b.find(y => y.t === t); return x ? [[k, x]] : []; }));
      const missedWhileOff = last - from > DAY || !(this.now() - this.lastOk < 36e5);   // nobody was watching over midnight, so check the day's low
      if (missedWhileOff) { bot.s.pending = bot.s.pending.filter(o => o.side === 'sell'); bot.step(t + DAY, bars, t); }   // stops still count; no buying in the past
      else bot.close(t + DAY, bars, t);   // stamped with the moment the day ended
    }
    if (!bot.research.length) bot.look(last);   // restarted mid-day: nothing new to decide, just show the research
    this.ready = true;
    this.progress = null;
  }

  /** One heartbeat: a new day if there is one, then current prices. Failures are shown, never guessed around. */
  beat() {
    return this.busy ??= (async () => {
      try {
        const s = this.bot.s;
        if (!this.ready || this.now() - ((s.lastBar ?? 0) + 2 * DAY) > 120e3) await this.catchUp();
        const tickers = await this.feed.tickers();
        this.bot.tick(this.now(), Object.fromEntries(Object.entries(tickers).filter(([k]) => this.tracked.includes(k)).map(([k, v]) => [k, v.price])));
        this.lastOk = this.now(); this.error = null;
        await this.save();
      } catch (e) { this.error = e.message; this.log(`prices unavailable: ${e.message}`); }
    })().finally(() => { this.busy = null; });
  }

  async act({ type, ...a }) {
    const bot = this.bot;
    if (type === 'answer') bot.answer(a.choice, a.amount);
    else if (type === 'goal') bot.setGoal(a.goalPct);
    else if (type === 'halt') bot.halt();
    else if (type === 'resume') bot.resume();
    else if (type === 'new') {
      const fresh = new Bot(newState(a), { every: 6e5 });
      await this.busy;
      await rename(this.file, this.file.replace(/\.json$/, `-${this.now()}.json`)).catch(e => { if (e.code !== 'ENOENT') throw e; });
      this.bot = fresh; this.ready = false;
      this.beat();
    } else throw new RangeError(`Unknown action "${type}"`);
    await this.save();
  }

  status() { return { mode: 'live', view: this.bot.view(), lastOk: this.lastOk, error: this.error, progress: this.progress, scanned: this.tracked.length }; }
}

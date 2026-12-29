// Coolhead's brain. No network, no clock, no randomness: prices go in, decisions come out.
// The live server, the backtest and the browser replay all run this same file.
//
// Phases
//   trading      may open positions
//   cooling      a rough patch: keeps researching, opens nothing until `coolUntil`
//   asking       loss limit hit: everything sold, waiting for the owner's answer about more cash
//   researching  the owner said no (or pressed stop): research only
//   goal         profit goal reached: everything sold, waiting for a new goal
import { DAY, atr, sma } from './math.js';
import { RULES, marketMood, rank } from './research.js';
import { CATEGORIES, categoryOf as defaultCategory } from './universe.js';

export const PRESETS = {
  careful:  { label: 'Careful',  risk: 0.0075, lossLimit: 0.08, what: 'Small bets, no meme coins, and a long break after two losses', rules: { skip: ['meme'], losingStreak: 2, coolDays: 10 } },
  balanced: { label: 'Balanced', risk: 0.0150, lossLimit: 0.12, what: 'Medium bets, a few meme coins, and a break after three losses', rules: {} },
  // Bigger bets swing more, so what counts as a bad day is wider too; otherwise it would rest on ordinary days.
  bold:     { label: 'Bold',     risk: 0.0250, lossLimit: 0.20, what: 'Large bets, meme coins, and more patience with losses', rules: { losingStreak: 4, badDay: 0.07 } },
};

export const LIMITS = {
  fee: 0.008,          // charged on every buy and every sell (Kraken Pro's entry-level taker rate, July 2026)
  minOrder: 10,
  maxPositions: 6,
  riskSlots: 99,       // new bets share a budget of this many full-size bets (99 = no sharing)
  late: false,         // stress test: fill every order a day later than decided
  stopSlip: 0,         // stress test: fill stops this share of the way from the stop to the day's low
  stopRanges: 3,       // stop sits 3 normal daily moves under the highest close
  stopRangesTight: 2,  // ...2 when the whole market turns unfriendly
  badDay: 0.04,        // account down 4% in a day: cool off
  losingStreak: 3,     // three losses in a row: cool off
  coolDays: 5,
  coinLockDays: 5,     // leave a coin alone after selling it
  askAgainDays: 14,    // after a "no", the soonest it may raise its hand again
  keepHistory: 260,
  skip: [],            // kinds of coin never to buy
};

/** The yardstick: this share in bitcoin, the rest in cash, evened out monthly. Chosen because it had the Balanced bot's own deepest dip from 2024 to 2026. */
export const MIX = 0.25;

const money = x => (x < 0 ? '−$' : '$') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: Math.abs(x) < 100 ? 2 : 0, maximumFractionDigits: Math.abs(x) < 100 ? 2 : 0 });
const pct = x => `${x < 0 ? '−' : '+'}${Math.abs(x * 100).toFixed(1)}%`;

export function newState({ startCash = 1000, goalPct = 0.25, preset = 'balanced', maxTotal = startCash * 1.5 } = {}) {
  if (!(startCash >= 50)) throw new RangeError('Starting cash must be at least $50');
  if (!(goalPct > 0 && goalPct <= 10)) throw new RangeError('Goal must be between 0% and 1000%');
  if (!Object.hasOwn(PRESETS, preset)) throw new RangeError(`Unknown preset "${preset}"`);
  if (!(maxTotal >= startCash)) throw new RangeError('The most you will ever put in cannot be less than the starting cash');
  return {
    v: 1, preset, phase: 'trading', t: null, lastBar: null, startCash, maxTotal,
    deposits: startCash, cash: startCash, stake: startCash, units: startCash, peak: 1, top: 1, dayNav: 1, worst: 0,
    goal: { pct: goalPct, from: startCash }, goalsMet: 0, streak: 0, coolUntil: 0, saidNoAt: null,
    positions: {}, pending: [], locks: {}, prices: {}, missing: {},
    request: null, requests: [], trades: [], journal: [], series: [], bench: null, fees: 0, seq: 0,
  };
}

export class Bot {
  constructor(state, { categoryOf = defaultCategory, every = 0 } = {}) {
    this.s = state;
    this.rules = { ...RULES, ...LIMITS, ...PRESETS[state.preset].rules, ...state.rules };   // an account may carry its own lessons
    this.every = every;                                     // least time between points kept for the chart
    this.categoryOf = categoryOf;
    this.hist = {};
    this.research = [];
    this.only = null;    // optional Set: restrict research to these coins
    this.mood = { ok: false, known: false, gap: 0 };
  }

  get preset() { return PRESETS[this.s.preset]; }
  get invested() { return Object.values(this.s.positions).reduce((v, p) => v + p.qty * (this.s.prices[p.sym] ?? p.entry), 0); }
  get equity() { return this.s.cash + this.invested; }
  get nav() { return this.equity / this.s.units; }
  get floor() { return this.s.stake * (1 - this.preset.lossLimit); }
  get target() { return this.s.goal.from * (1 + this.s.goal.pct); }
  get profit() { return this.equity - this.s.deposits; }
  get capLeft() { return Math.max(0, this.s.maxTotal - this.s.deposits); }
  get drawdown() { return 1 - this.nav / Math.max(this.s.peak, this.nav); }

  // ---- time ---------------------------------------------------------------

  /** Load history without trading on it. */
  warm(hist) {
    for (const [sym, bars] of Object.entries(hist)) this.hist[sym] = bars.slice(-this.rules.keepHistory);
  }

  /** One finished day: fill yesterday's orders at the open, honour stops, then think at the close. */
  step(t, bars, bar = t) {
    const price = side => Object.fromEntries(Object.entries(bars).map(([k, b]) => [k, b[side]]));
    if (!this.rules.late) this.fill(t, price('o'));
    for (const p of Object.values(this.s.positions)) {
      const b = bars[p.sym];
      if (b && b.l <= p.stop) { const at = Math.min(b.o, p.stop); this.#stopOut(t, p, at - this.rules.stopSlip * (at - b.l)); }
    }
    if (this.rules.late) this.fill(t, price('c'));
    this.close(t, bars, bar);
  }

  /** The daily close: update history, stops, research and tomorrow's orders. `bar` is the day's label when `t` is the moment it closed. */
  close(t, bars, bar = t) {
    const s = this.s;
    s.t = t; s.lastBar = bar;
    for (const [sym, b] of Object.entries(bars)) {
      const h = this.hist[sym] ??= [];
      if (h.length && h.at(-1).t >= b.t) continue;
      h.push(b);
      if (h.length > this.rules.keepHistory) h.shift();
      s.prices[sym] = b.c;
      delete s.missing[sym];
    }
    this.look(bar);
    for (const p of Object.values(s.positions)) {
      const b = bars[p.sym];
      if (!b) {   // a coin that stops trading is assumed to be half gone
        if ((s.missing[p.sym] = (s.missing[p.sym] ?? 0) + 1) >= 3) this.#sell(t, p, s.prices[p.sym] * 0.5, 'stopped trading on the exchange');
        continue;
      }
      p.high = Math.max(p.high, b.c);
      const range = atr(this.hist[p.sym]);
      if (range) p.stop = Math.max(p.stop, p.high - range * (this.mood.ok ? this.rules.stopRanges : this.rules.stopRangesTight));
    }
    this.#guard(t);
    s.dayNav = this.nav;
    this.#plan(t);
    this.#record(t);
  }

  /** Refresh the research. Reads only: it never creates an order. */
  look(t) {
    this.mood = marketMood(this.hist.BTC, this.rules);
    this.research = rank(Object.fromEntries(Object.entries(this.hist).filter(([sym, h]) => (!this.only || this.only.has(sym)) && h.at(-1)?.t >= t - 2 * DAY)), this.categoryOf, this.rules);
  }

  /** Between closes (live only): honour stops, fill waiting orders, watch the limits. `spans` holds each coin's first and lowest price since the last tick, where known, so a stop goes off when it is touched, as in the backtest. */
  tick(t, prices, spans = {}) {
    const s = this.s;
    s.t = t;
    for (const p of Object.values(s.positions)) {
      const x = spans[p.sym];
      if (x?.l > 0 && x.l <= p.stop) this.#stopOut(t, p, Math.min(x.o, p.stop));
    }
    for (const [sym, p] of Object.entries(prices)) if (p > 0) s.prices[sym] = p;
    this.fill(t, prices);
    for (const p of Object.values(s.positions)) {
      const now = prices[p.sym];
      if (now && now <= p.stop) this.#stopOut(t, p, now);
    }
    this.#guard(t);
    this.#record(t);
  }

  /** Fill waiting orders at the given prices. Sells go first so their cash can be used. */
  fill(t, prices) {
    const s = this.s, wait = [];
    s.t = t;
    for (const o of s.pending.filter(o => o.side === 'sell')) {
      const p = s.positions[o.sym];
      if (!p) continue;
      if (prices[o.sym] > 0) this.#sell(t, p, prices[o.sym], o.why); else wait.push(o);
    }
    for (const o of s.pending.filter(o => o.side === 'buy')) if (s.phase === 'trading' && prices[o.sym] > 0) this.#buy(t, o, prices[o.sym]);
    s.pending = wait;
  }

  // ---- the owner's answers ------------------------------------------------

  /** Answer a cash request: 'approve' (adds cash), 'continue' (trade what is left) or 'research' (no). */
  answer(choice, amount) {
    const s = this.s, r = this.request;
    if (!r) throw new Error('There is no open request');
    if (choice === 'approve') {
      const add = Math.round((amount ?? r.amount) * 100) / 100;
      if (!(add > 0)) throw new RangeError('Enter an amount above zero');
      if (add > this.capLeft + 0.005) throw new RangeError(`That would go past your ${money(s.maxTotal)} ceiling. ${money(this.capLeft)} is left.`);
      s.units += add / this.nav;
      s.cash += add; s.deposits += add; s.goal.from += add;
      if (s.bench && s.prices.BTC) s.bench.btc += add / s.prices.BTC;
      if (s.mix && s.prices.BTC) { s.mix.cash += add * (1 - MIX); s.mix.btc += add * MIX * (1 - this.rules.fee) / s.prices.BTC; }
      r.added = add;
      this.#note('cash', `You approved ${money(add)}. Total put in: ${money(s.deposits)}.`);
    } else if (choice === 'continue') this.#note('cash', `You said to carry on with the ${money(this.equity)} that is left.`);
    else if (choice === 'research') this.#note('cash', 'You said no. Research only; nothing will be bought.');
    else throw new RangeError(`Unknown answer "${choice}"`);
    r.answer = choice; r.answeredAt = s.t;
    s.requests.push(r); s.request = null;
    if (choice === 'research') { s.phase = 'researching'; s.saidNoAt = s.t; } else this.#restart();
  }

  /** After a goal is met, or any time: aim for a new profit on top of today's value. */
  setGoal(goalPct) {
    if (!(goalPct > 0 && goalPct <= 10)) throw new RangeError('Goal must be between 0% and 1000%');
    const s = this.s;
    s.goal = { pct: goalPct, from: this.equity };
    this.#note('goal', `New goal: grow ${money(this.equity)} to ${money(this.target)}.`);
    if (s.phase === 'goal') this.#restart();
  }

  /** The stop button: sell everything at the next price and only research. */
  halt() {
    this.#sellAll('you pressed stop');
    this.s.request = null;
    this.s.phase = 'researching'; this.s.saidNoAt = null;   // a stop is final: it will not ask to come back
    this.#note('stop', 'You pressed stop. Selling everything; research only.');
  }

  resume() {
    if (this.s.phase !== 'researching') throw new Error('The bot is not stopped');
    this.#note('stop', `You switched trading back on with ${money(this.equity)}.`);
    this.#restart();
  }

  // ---- inside -------------------------------------------------------------

  #restart() {
    const s = this.s;
    s.phase = 'trading'; s.stake = this.equity; s.streak = 0; s.saidNoAt = null; s.peak = this.nav; s.dayNav = this.nav;
  }

  #note(kind, text, extra) {
    this.s.journal.push({ id: ++this.s.seq, t: this.s.t, kind, text, ...extra });
    if (this.s.journal.length > 600) this.s.journal.splice(0, 100);
  }

  #buy(t, o, price) {
    const s = this.s, cat = o.cat ?? this.categoryOf(o.sym);
    if (price > o.signal + o.range) return this.#note('skip', `${o.sym} jumped before I could buy. I don't chase.`, { sym: o.sym });
    const cost = Math.min(o.cost, s.cash);
    if (cost < this.rules.minOrder || s.positions[o.sym]) return;
    const entry = price * (1 + CATEGORIES[cat].slip), fee = cost * this.rules.fee;
    s.cash -= cost; s.fees += fee;
    s.prices[o.sym] = price;
    const p = s.positions[o.sym] = { sym: o.sym, cat, qty: (cost - fee) / entry, entry, cost, high: price, stop: price - o.range * this.rules.stopRanges, at: t, score: o.score };
    this.#note('buy', `Bought ${money(cost)} of ${o.sym}. Will sell if it falls ${pct(p.stop / entry - 1).slice(1)}.`, { sym: o.sym, cat });
  }

  #sell(t, p, price, why) {
    const s = this.s, exit = price * (1 - CATEGORIES[p.cat].slip), gross = p.qty * exit, fee = gross * this.rules.fee, back = gross - fee, pnl = back - p.cost;
    delete s.positions[p.sym]; delete s.missing[p.sym];
    s.cash += back; s.fees += fee; s.locks[p.sym] = t + this.rules.coinLockDays * DAY;
    s.t = t;
    s.trades.push({ sym: p.sym, cat: p.cat, in: p.at, out: t, entry: p.entry, exit, cost: p.cost, pnl, pct: pnl / p.cost, why, best: p.high / p.entry - 1, score: p.score });
    this.#note(pnl >= 0 ? 'win' : 'loss', `Sold ${p.sym} for ${pnl >= 0 ? 'a gain' : 'a loss'} of ${money(Math.abs(pnl))} (${pct(pnl / p.cost)}): ${why}.`, { sym: p.sym, cat: p.cat, pnl, pct: pnl / p.cost });
    s.streak = pnl >= 0 ? 0 : s.streak + 1;
    if (s.phase === 'trading' && s.streak >= this.rules.losingStreak) this.#cool(t, `${s.streak} losses in a row`);
  }

  /** Name the exit by what is really left after costs: a stop above the entry can still lose money. */
  #stopOut(t, p, price) {
    const back = p.qty * price * (1 - CATEGORIES[p.cat].slip) * (1 - this.rules.fee);
    this.#sell(t, p, price, back >= p.cost ? 'trailing stop kept the gain' : p.stop > p.entry ? 'trailing stop, but costs took the gain' : 'stop loss');
  }

  #sellAll(why) {
    this.s.pending = Object.keys(this.s.positions).map(sym => ({ side: 'sell', sym, why }));
  }

  #cool(t, reason) {
    const s = this.s;
    s.phase = 'cooling'; s.coolUntil = t + this.rules.coolDays * DAY; s.streak = 0;
    s.pending = s.pending.filter(o => o.side === 'sell');
    this.#note('cool', `${reason[0].toUpperCase()}${reason.slice(1)}. Taking ${this.rules.coolDays} days off buying; still researching.`);
  }

  #guard(t) {
    const s = this.s, value = this.equity;
    s.peak = Math.max(s.peak, this.nav);
    s.top = Math.max(s.top, this.nav);          // `peak` restarts with each fresh start; `top` never does
    s.worst = Math.max(s.worst, 1 - this.nav / s.top);
    if (s.phase === 'cooling' && t >= s.coolUntil) {
      s.phase = 'trading';
      this.#note('cool', 'Break over. Looking for trades again.');
    }
    if (s.phase === 'trading' || s.phase === 'cooling') {
      if (value >= this.target) {
        s.phase = 'goal'; s.goalsMet++;
        this.#sellAll('goal reached');
        return this.#note('goal', `Goal reached: ${money(value)}. Selling everything to bank it.`);
      }
      if (value <= this.floor) {
        s.phase = 'asking';
        this.#sellAll('loss limit reached');
        this.#note('ask', `Down to ${money(value)}, my loss limit. Selling everything and asking before I go on.`);
        return this.#ask(t);
      }
      if (s.phase === 'trading' && s.dayNav && this.nav / s.dayNav - 1 <= -this.rules.badDay) this.#cool(t, `account fell ${pct(this.nav / s.dayNav - 1).slice(1)} in a day`);
    }
    if (s.phase === 'researching' && s.saidNoAt !== null && t - s.saidNoAt >= this.rules.askAgainDays * DAY) {
      const ready = this.research.filter(r => r.ok);
      if (this.mood.ok && ready.length >= 2) {
        s.phase = 'asking';
        this.#note('ask', `Research found ${ready.length} good candidates in a friendly market. Asking again.`);
        this.#ask(t);
      }
    }
  }

  #ask(t) { this.s.request = { id: ++this.s.seq, t }; }

  /** The open request, worked out from today's facts, so it stays true however long the owner takes. */
  get request() {
    const s = this.s;
    if (!s.request) return null;
    const amount = Math.floor(Math.min(Math.max(0, s.stake - this.equity), this.capLeft));
    const ready = this.research.filter(r => r.ok).map(r => r.sym), wins = s.trades.filter(x => x.pnl > 0).length;
    return {
      ...s.request, amount: amount >= this.rules.minOrder ? amount : 0, wins, losses: s.trades.length - wins, friendly: this.mood.ok, ready,
      sold: !Object.keys(s.positions).length, go: this.mood.ok && ready.length >= 2,
      advice: !this.mood.ok ? 'Wait. Bitcoin is below its 100-day average, and most coins fall with it.'
        : ready.length < 2 ? 'Wait. The market is friendly, but fewer than two coins pass my checks.'
          : 'Reasonable to go on. The market is friendly and several coins pass my checks. More losses are still possible.',
    };
  }

  #plan(t) {
    const s = this.s;
    const leaving = new Set(s.pending.filter(o => o.side === 'sell').map(o => o.sym));
    for (const p of Object.values(s.positions)) {
      const avg = sma(this.hist[p.sym] ?? [], 50);   // a coin taken off the exchange has no history to read
      if (!leaving.has(p.sym) && avg && s.prices[p.sym] < avg) { s.pending.push({ side: 'sell', sym: p.sym, why: 'uptrend ended' }); leaving.add(p.sym); }
    }
    if (s.phase !== 'trading' || !this.mood.buy) return;
    const value = this.equity, held = Object.values(s.positions).filter(p => !leaving.has(p.sym));
    const group = {};
    for (const p of held) group[p.cat] = (group[p.cat] ?? 0) + p.qty * s.prices[p.sym];
    let slots = this.rules.maxPositions - held.length, cash = s.cash;
    const able = this.research.filter(r => r.ok && !s.positions[r.sym] && !((s.locks[r.sym] ?? 0) > t) && !this.rules.skip.includes(r.cat));
    const share = Math.min(1, this.rules.riskSlots / Math.max(1, held.length + Math.min(slots, able.length)));
    const risk = this.preset.risk * share * (this.drawdown >= this.preset.lossLimit / 2 ? 0.5 : 1);   // half size when things go badly
    for (const r of able) {
      if (!slots) break;
      const c = CATEGORIES[r.cat], room = c.maxGroup * value - (group[r.cat] ?? 0);
      const cost = Math.min(value * risk / (this.rules.stopRanges * r.atr / r.price), c.maxEach * value, room, cash);
      if (cost < this.rules.minOrder) continue;
      s.pending.push({ side: 'buy', sym: r.sym, cat: r.cat, cost, signal: r.price, range: r.atr, score: r.score });
      group[r.cat] = (group[r.cat] ?? 0) + cost; cash -= cost; slots--;
    }
  }

  /** What the same money would be worth in the plain mix, paying the same fee when it is evened out on the first of the month. */
  #mixValue(t) {
    const s = this.s, now = s.prices.BTC, fee = this.rules.fee, month = new Date(t).toISOString().slice(0, 7);
    if (!s.bench || !now) return null;
    if (!s.mix) {   // starts where the bitcoin comparison started, also for an account opened before this existed
      s.mix = { cash: s.deposits * (1 - MIX), btc: s.bench.btc * MIX * (1 - fee), month: new Date(s.series[0]?.t ?? t).toISOString().slice(0, 7) };
      for (const p of s.series) p.x = p.b === null ? null : s.mix.cash + s.mix.btc * p.b / s.bench.btc;
    }
    const m = s.mix;
    if (m.month !== month) {
      const gap = MIX * (m.cash + m.btc * now) - m.btc * now;   // above zero: buy bitcoin; below: sell some
      m.btc += (gap > 0 ? gap * (1 - fee) : gap) / now;
      m.cash -= gap > 0 ? gap : gap * (1 - fee);
      m.month = month;
    }
    return m.cash + m.btc * now;
  }

  #record(t) {
    const s = this.s;
    if (!s.bench && s.prices.BTC) s.bench = { btc: s.deposits / s.prices.BTC };
    const mix = this.#mixValue(t);
    const point = { t, v: this.equity, in: this.invested, d: s.deposits, b: s.bench ? s.bench.btc * s.prices.BTC : null, x: mix, p: s.phase, m: this.mood.ok };
    if (s.series.at(-1)?.t === t || s.series.length > 1 && t - s.series.at(-2).t < this.every) s.series[s.series.length - 1] = point; else s.series.push(point);
    if (s.series.length > 6000) s.series = s.series.filter((x, i) => i > 3000 || i % 2 === 0);
  }

  /** Everything a screen needs. */
  view() {
    const s = this.s, wins = s.trades.filter(x => x.pnl > 0).length;
    return {
      t: s.t, phase: s.phase, preset: s.preset, equity: this.equity, cash: s.cash, invested: this.invested, deposits: s.deposits, startCash: s.startCash,
      profit: this.profit, target: this.target, goal: s.goal, floor: this.floor, stake: s.stake, maxTotal: s.maxTotal, capLeft: this.capLeft,
      drawdown: this.drawdown, worst: s.worst, fees: s.fees, coolUntil: s.coolUntil, goalsMet: s.goalsMet, mood: this.mood, request: this.request,
      wins, losses: s.trades.length - wins, trades: s.trades.slice(-60), journal: s.journal.slice(-120), series: s.series,
      bench: s.series.at(-1)?.b ?? null, mix: s.series.at(-1)?.x ?? null, pending: s.pending, research: this.research,
      positions: Object.values(s.positions).map(p => ({ ...p, price: s.prices[p.sym], value: p.qty * s.prices[p.sym], pnl: p.qty * s.prices[p.sym] - p.cost })),
    };
  }
}

// The three-month practice run. Wake it whenever you like:
//   node server/practice.js                      catch up to this minute on Kraken's real prices
//   node server/practice.js answer approve 100 bold   (or: answer continue bold | answer research bold)
//   node server/practice.js goal 25 bold | halt bold | resume bold | adopt <challenger>
// Three bots run side by side: careful, balanced and bold. Leave the name out and `halt` or `resume` covers all of them;
// `answer` and `goal` go to the one that is waiting, if only one is.
//   node server/practice.js note "Title" "What was learned"
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Bot, PRESETS, newState } from '../engine/bot.js';
import { HURDLES, STUDENTS, gradeCalls, judge, logCalls, reportCard, reviewTrade } from '../engine/learn.js';
import { DAY } from '../engine/math.js';
import { busiest } from '../engine/research.js';
import { Kraken } from './kraken.js';

export const STUDY_DAYS = 90;
const HOUR = 36e5, HOURLY = 700 * HOUR;   // Kraken's hourly record reaches back 720 hours
const nextMidnight = t => (Math.floor(t / DAY) + 1) * DAY;

/** The other two bots. Before anyone has traded they start as exact copies of the Balanced one, so all three begin at the same moment. */
function sibling(main, preset) {
  const untouched = !main.trades.length && !Object.keys(main.positions).length && !main.pending.length && main.deposits === main.startCash;
  return untouched ? { ...structuredClone(main), preset, rules: undefined } : { ...newState({ startCash: main.startCash, preset, goalPct: main.goal.pct, maxTotal: main.maxTotal }), t: main.t, lastBar: main.lastBar };
}

export class Practice {
  constructor({ dir, feed, now = Date.now, log = () => {}, scan = 45, defaults = {} }) {
    Object.assign(this, { dir, feed, now, log, scan, defaults });
  }

  #bot(state, every) { return new Bot(state, { every }); }

  #enrol() {
    const base = this.d.main.rules ?? {}, main = this.d.main;
    this.d.students = Object.fromEntries(STUDENTS.map(s => [s.id, { navs: [], state: { ...newState({ startCash: main.startCash, preset: main.preset, goalPct: 10, maxTotal: main.startCash }), rules: { ...base, ...s.rules } } }]));
  }

  async load() {
    const file = join(this.dir, 'account.json');
    try { this.d = JSON.parse(await readFile(file, 'utf8')); } catch (e) {
      if (e.code !== 'ENOENT') throw new Error(`Could not read ${file}: ${e.message}`);
      this.d = { v: 1, started: null, seen: null, main: newState({ startCash: 1000, goalPct: 0.25, maxTotal: 1500, ...this.defaults }), calls: [], notes: [], reviewed: 0, look: { research: [], mood: { ok: false, known: false, gap: 0 } }, adopted: [] };
      this.#enrol();
    }
    this.d.fleet ??= Object.fromEntries(['careful', 'bold'].map(id => [id, { reviewed: 0, state: sibling(this.d.main, id) }]));
    return this.#wake();
  }

  #wake() {
    this.main = this.#bot(this.d.main, 2 * 36e5);
    const others = Object.fromEntries(Object.entries(this.d.fleet).map(([id, f]) => [id, this.#bot(f.state, 2 * 36e5)]));
    this.fleet = Object.keys(PRESETS).map(id => ({ id, name: PRESETS[id].label, what: PRESETS[id].what, bot: id === this.d.main.preset ? this.main : others[id] })).filter(f => f.bot);
    for (const { bot } of this.fleet) Object.assign(bot, { research: this.d.look.research, mood: this.d.look.mood });
    this.students = Object.entries(this.d.students).map(([id, s]) => ({ id, s, bot: this.#bot(s.state, DAY) }));
    return this;
  }

  get bots() { return [...this.fleet.map(f => f.bot), ...this.students.map(s => s.bot)]; }

  note(kind, title, text, t = this.now()) { this.d.notes.push({ t, kind, title, text }); }

  /** Catch up from the last look to this minute, using prices the market really had. */
  async run() {
    const now = this.now(), d = this.d, first = d.seen === null, from = d.seen ?? now;
    if (now <= from && !first) return;
    this.woke = from;
    await this.feed.loadPairs();
    const tickers = await this.feed.tickers(), held = () => new Set(this.bots.flatMap(b => [...Object.keys(b.s.positions), ...b.s.pending.map(o => o.sym)]));
    // Today's busiest coins may only be used for a close that has just happened. An older one gets the list from the last wake: a coin is often busy because it already jumped.
    const found = this.feed.candidates(tickers, this.scan), late = Math.floor((now - HOUR) / DAY) * DAY > from;
    const must = new Set(['BTC', ...held()]), owed = d.calls.filter(c => c.ret === undefined).map(c => c.sym);
    const tracked = [...new Set([...must, ...found, ...(late ? d.list ?? [] : []), ...owed])], hist = {}, closes = {};
    for (const sym of tracked) {
      try { hist[sym] = await this.feed.daily(sym, now); closes[sym] = Object.fromEntries(hist[sym].slice(-60).map(b => [b.t + DAY, b.c])); }
      catch (e) { if (must.has(sym) && this.feed.pairs.has(sym)) throw e; this.log(`skipped ${sym}: ${e.message}`); }   // never guess about a coin we hold
    }
    const list = busiest(Object.fromEntries(found.concat('BTC').filter(sym => hist[sym]).map(sym => [sym, hist[sym]]))), before = d.list ?? list;   // the same 30-coin rule as the tests
    const dayOf = t => Object.fromEntries(Object.entries(hist).flatMap(([k, l]) => { const b = l.find(x => x.t === t); return b ? [[k, b]] : []; }));
    const lastBar = d.main.lastBar ?? Math.floor(now / DAY) * DAY - 2 * DAY;
    for (const b of this.bots) { b.hist = {}; b.warm(Object.fromEntries(Object.entries(hist).map(([k, l]) => [k, l.filter(x => x.t <= lastBar)]))); }

    const tapes = new Map(), tape = async sym => { if (!tapes.has(sym)) tapes.set(sym, await this.feed.tape(sym, from, now)); return tapes.get(sym); };
    const shortlist = t => { const l = now - t < HOUR || first ? list : before; for (const b of this.bots) b.only = new Set([...l, ...Object.keys(b.s.positions)]); };   // coins read only to grade an old verdict are not candidates
    const asleep = now - from >= HOURLY;
    let at = from;
    if (first) { d.started = now; shortlist(now); await this.#close(Math.floor(now / DAY) * DAY, dayOf(Math.floor(now / DAY) * DAY - DAY), closes); }
    while (at < now) {
      const until = Math.min(nextMidnight(at), now), feeds = {};
      if (!asleep) for (const sym of new Set(['BTC', ...held()])) feeds[sym] = (await tape(sym)).filter(x => x.t > at && x.t < until);   // the price at midnight belongs to the daily close
      const times = [...new Set(Object.values(feeds).flatMap(l => l.map(x => x.t)))].sort((a, b) => a - b), place = {};
      for (const t of times) {
        const prices = {}, spans = {};
        for (const [sym, l] of Object.entries(feeds)) { let i = place[sym] ?? 0; while (i < l.length && l[i].t <= t) { spans[sym] = l[i]; prices[sym] = l[i++].c; } place[sym] = i; }
        this.#tick(t, prices, spans);
      }
      if (until % DAY === 0) { shortlist(until); await this.#close(until, dayOf(until - DAY), closes, asleep); }
      at = until;
    }
    this.#tick(now, Object.fromEntries(Object.entries(tickers).filter(([k]) => hist[k]).map(([k, v]) => [k, v.price])));
    d.seen = now; d.list = list; d.scanned = found.filter(sym => hist[sym]).length;
    this.#review();
  }

  #tick(t, prices, spans) {
    for (const b of this.bots) b.tick(t, prices, spans);
    this.#carryOn();
  }

  #carryOn() {
    for (const { bot } of this.students) if (bot.s.phase === 'asking' && !Object.keys(bot.s.positions).length) bot.answer('continue');   // students never get more cash
  }

  /** `whole`: nobody saw this day's prices, so live it by the backtest's rules, from its open and low. */
  async #close(t, bars, closes, whole = false) {
    if (!bars.BTC) throw new Error(`Kraken has no finished bitcoin price for ${new Date(t - DAY).toISOString().slice(0, 10)} yet. Try again in a few minutes.`);
    for (const b of this.bots) if (whole) b.step(t, bars, t - DAY); else b.close(t, bars, t - DAY);
    if (whole) this.#carryOn();
    for (const { s, bot } of this.students) { s.navs.push([t, bot.nav]); bot.s.journal = bot.s.journal.slice(-20); }
    gradeCalls(this.d.calls, closes, t);
    logCalls(this.d.calls, this.main.research, t, bars.BTC.c, this.main.mood.ok);
  }

  /** Turn finished trades into notes, and speak up when a student has earned a hearing. */
  #review() {
    const d = this.d;
    for (const { id, name, bot } of this.fleet) {
      const book = id === d.main.preset ? d : d.fleet[id];
      for (const t of bot.s.trades.slice(book.reviewed)) { const r = reviewTrade(t); this.note('trade', `${name}: ${r.lesson}`, r.text, t.out); }
      book.reviewed = bot.s.trades.length;
    }
    // Looking every day would hand the prize to whoever was lucky that day, so the challenger is judged once, after a full year.
    const best = d.started && d.seen - d.started >= HURDLES.days * DAY && this.league().filter(s => s.cleared).sort((a, b) => b.ahead - a.ahead)[0];
    if (best && d.proposal?.id !== best.id) {
      d.proposal = { id: best.id, t: d.seen };
      this.note('proposal', `${best.name} has earned a hearing`, `It cleared every hurdle and is ${(best.ahead * 100).toFixed(1)} points ahead of my current rules. ${best.what}. I will only change if you say yes.`);
    } else if (!best) d.proposal = null;
  }

  league() {
    const card = ({ s, bot }) => ({ id: null, navs: s.navs, trades: bot.s.trades.length, worst: bot.s.worst }), control = card(this.students.find(s => s.id === 'control'));
    return this.students.map(x => { const { name, what } = STUDENTS.find(s => s.id === x.id), c = { ...card(x), id: x.id }; return { id: x.id, name, what, trades: c.trades, worst: c.worst, holding: Object.keys(x.bot.s.positions), ...judge(c, control) }; });
  }

  /** The owner agreed to a new rule: the main account takes it on, and a new class starts from there. */
  adopt(id) {
    const s = STUDENTS.find(x => x.id === id);
    if (!s || id === 'control') throw new RangeError(`No student called "${id}"`);
    if (this.d.proposal?.id !== id) throw new Error(`${s.name} has not cleared every hurdle yet, so its rules stay a study`);
    this.d.main.rules = { ...this.d.main.rules, ...s.rules };
    this.d.adopted.push({ id, t: this.now() }); this.d.proposal = null;
    this.note('rule', `New rule: ${s.name}`, `You agreed. ${s.what}. The comparison starts again from here.`);
    this.#enrol(); this.#wake();
  }

  /** What the owner asks for happens now, not at the last wake: live up to this minute first, then do it. */
  async command(args) {
    if (args[0] !== 'note') await this.run();
    if (args.length) this.act(args);
  }

  /** Which bots an instruction is for. It never guesses between two that are both waiting. */
  #whom(cmd, id) {
    if (id) return this.fleet.filter(f => f.id === id);
    if (cmd === 'halt') return this.fleet;
    const ready = this.fleet.filter(({ bot }) => cmd === 'answer' ? bot.s.request : bot.s.phase === (cmd === 'goal' ? 'goal' : 'researching'));
    if (!ready.length) throw new Error(cmd === 'answer' ? 'No bot is asking anything' : cmd === 'goal' ? 'Say which bot: careful, balanced or bold' : 'No bot is stopped');
    if (cmd !== 'resume' && ready.length > 1) throw new Error(`Say which bot: ${ready.map(f => f.id).join(' or ')}`);
    return ready;
  }

  act(args) {
    const named = args[0] !== 'note' && args.length > 1 && this.fleet.some(f => f.id === args.at(-1)), [cmd, a, b] = named ? args.slice(0, -1) : args, each = run => this.#whom(cmd, named ? args.at(-1) : null).forEach(f => run(f.bot));
    if (cmd === 'answer') each(m => m.answer(a, b === undefined ? undefined : Number(b)));
    else if (cmd === 'goal') each(m => m.setGoal(Number(a) / 100));
    else if (cmd === 'halt') each(m => m.halt());
    else if (cmd === 'resume') each(m => m.resume());
    else if (cmd === 'adopt') this.adopt(a);
    else if (cmd === 'note') { if (!a || !b) throw new Error('A note needs a title and some text'); this.note('claude', a, b); }
    else throw new Error(`Unknown command "${cmd}"`);
  }

  snapshot() {
    const d = this.d;
    return { updated: d.seen, started: d.started, day: d.started ? Math.floor((d.seen - d.started) / DAY) + 1 : 0, days: STUDY_DAYS, scanned: d.scanned, view: this.main.view(),
      bots: this.fleet.map(({ id, name, what, bot }) => ({ id, name, what, view: { ...bot.view(), research: undefined } })),
      league: this.league(), report: reportCard(d.calls), notes: d.notes.slice(-80), proposal: d.proposal ?? null, adopted: d.adopted };
  }

  async save() {
    const d = this.d;
    d.look = { research: this.main.research, mood: this.main.mood };
    await mkdir(this.dir, { recursive: true });
    for (const [name, body] of [['account.json', JSON.stringify(d)], ['live.json', JSON.stringify(this.snapshot())], ['NOTEBOOK.md', this.notebook()]]) {
      await writeFile(join(this.dir, name + '.tmp'), body); await rename(join(this.dir, name + '.tmp'), join(this.dir, name));
    }
  }

  notebook() {
    const s = this.snapshot(), day = t => new Date(t).toISOString().slice(0, 10), p = x => x === null ? '–' : `${x < 0 ? '−' : '+'}${Math.abs(x * 100).toFixed(1)}%`;
    return `# Coolhead's notebook\n\nDay ${s.day} of ${s.days}, practice money only. Last look: ${new Date(s.updated).toISOString().slice(0, 16).replace('T', ' ')} UTC.\n\n` +
      `## Three bots, three ways of handling risk\n\n| Bot | How it handles risk | Now | Put in | Simple mix | All bitcoin | Deepest dip | Trades | State |\n|---|---|---|---|---|---|---|---|---|\n${s.bots.map(({ name, what, view: v }) => `| ${name} | ${what} | $${v.equity.toFixed(2)} | $${v.deposits} | $${v.mix?.toFixed(2)} | $${v.bench?.toFixed(2)} | ${(v.worst * 100).toFixed(1)}% | ${v.wins + v.losses} | ${v.phase} |`).join('\n')}\n\nThe simple mix is 25% bitcoin and 75% cash, evened out monthly.\n\n` +
      `## The challenger\n\nIt runs beside the Balanced bot.\n\n| Version | What it does | Result | Trades | Hurdles cleared |\n|---|---|---|---|---|\n${s.league.map(x => `| ${x.name} | ${x.what} | ${p(x.ret)} | ${x.trades} | ${x.id === 'control' ? '–' : `${x.checks.filter(c => c.ok).length} of ${x.checks.length}`} |`).join('\n')}\n\n` +
      `## Were its verdicts right?\n\n| Verdict | Graded | Waiting | Move in 14 days | Against bitcoin |\n|---|---|---|---|---|\n${s.report.rows.map(r => `| ${r.label} | ${r.graded} | ${r.open} | ${p(r.move)} | ${p(r.edge)} |`).join('\n')}\n\n` +
      `## Notes\n\n${[...this.d.notes].reverse().map(n => `**${day(n.t)}, ${n.title}.** ${n.text}`).join('\n\n') || 'None yet.'}\n`;
  }

  summary() {
    const s = this.snapshot(), v = s.view, e = [];
    for (const { name, view: w } of s.bots) {
      if (w.request) e.push(`NEEDS ANSWER: ${name} is down to $${w.equity.toFixed(2)} and asks for $${w.request.amount}. Advice: ${w.request.advice}`);
      if (w.phase === 'goal') e.push(`NEEDS ANSWER: ${name} reached its goal with $${w.equity.toFixed(2)}. It wants a new goal.`);
    }
    if (s.proposal) e.push(`NEEDS ANSWER: wants to adopt "${s.proposal.id}".`);
    if (s.day > STUDY_DAYS) e.push('STUDY OVER: time for the three-month review.');
    const since = Math.min(this.now() - 1.1 * DAY, this.woke ?? Infinity);
    return [`Day ${s.day} of ${s.days} | market ${v.mood.ok ? 'friendly' : 'unfriendly'} (${(v.mood.gap * 100).toFixed(1)}%) | ${s.scanned} coins, ${v.research.filter(r => r.ok).length} pass`,
      ...s.bots.map(({ name, view: w }) => `${name.padEnd(9)}$${w.equity.toFixed(2)} of $${w.deposits} | simple mix $${w.mix?.toFixed(2)} | all bitcoin $${w.bench?.toFixed(2)} | ${w.phase} | holding ${w.positions.map(p => `${p.sym} $${p.value.toFixed(0)} (${(p.pnl / p.cost * 100).toFixed(1)}%)`).join(', ') || 'nothing'}`),
      `Versions: ${s.league.map(x => `${x.name} ${(x.ret * 100).toFixed(1)}%/${x.trades}t`).join(', ')}`, `Calls: ${s.report.graded} graded, ${s.report.rows.reduce((a, r) => a + r.open, 0)} waiting`,
      ...s.bots.flatMap(({ name, view: w }) => w.journal.filter(j => j.t > since).map(j => `  ${new Date(j.t).toISOString().slice(5, 16)} ${name}: ${j.text}`)), ...e].join('\n');
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const at = p => fileURLToPath(new URL(p, import.meta.url));
  const practice = await new Practice({ dir: at('../data/live'), feed: new Kraken(), log: console.log }).load(), args = process.argv.slice(2);
  await practice.command(args);
  await practice.save();
  console.log(practice.summary());
}

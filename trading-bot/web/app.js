import { Bot, LIMITS, PRESETS, newState } from './engine/bot.js';
import { DAY } from './engine/math.js';
import { CATEGORIES } from './engine/universe.js';
import { createMachine } from './machine.js';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const usd = (x, d = Math.abs(x) < 100 ? 2 : 0) => (x < -0.004 ? '−$' : '$') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (x, d = 1) => `${x < 0 ? '−' : '+'}${Math.abs(x * 100).toFixed(d)}%`;
const price = x => '$' + (x >= 100 ? x.toLocaleString('en-US', { maximumFractionDigits: 0 }) : Number(x.toPrecision(4)).toString().includes('e') ? x.toFixed(10).replace(/0+$/, '') : Number(x.toPrecision(4)));
let live = false, snap = null, account = null;   // `live`: this computer's own server. `account`: the saved cloud practice run. `snap`: it, when on screen.
const date = (t, o = { day: 'numeric', month: 'short', year: 'numeric' }) => new Date(t).toLocaleDateString('en-US', live || snap ? o : { ...o, timeZone: 'UTC' });
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

const PHASE = {
  hold: ['Holding coins', 'var(--sky)'], hunt: ['In cash, looking', 'var(--wait)'], cooling: ['Cooling off', 'var(--rest)'],
  asking: ['Waiting for your answer', 'var(--pink)'], goal: ['Goal reached', '#fff'], researching: ['Research only', 'var(--off)'],
};
const phaseOf = p => p.p === 'trading' || p.p === 'cooling' && p.in > 0 ? (p.in > 0.01 ? 'hold' : 'hunt') : p.p;

// ---- where the numbers come from ------------------------------------------

/** Past prices, run through the real engine inside this page. */
class Replay {
  constructor(days) { this.days = days; this.log = []; this.runs = 0; }
  begin(opts, start) {
    const bot = new Bot(newState(opts)), hist = {};
    for (let i = Math.max(0, start - LIMITS.keepHistory); i < start; i++) for (const [s, b] of Object.entries(this.days[i][1])) (hist[s] ??= []).push(b);
    bot.warm(hist); bot.s.t = this.days[start - 1][0]; bot.look(bot.s.t);
    Object.assign(this, { bot, opts, start, i: start, runs: this.runs + 1 });
  }
  get done() { return this.i >= this.days.length; }
  get waiting() { return ['asking', 'goal'].includes(this.bot.s.phase) && !Object.keys(this.bot.s.positions).length; }
  step() { if (this.done || this.waiting) return false; this.bot.step(...this.days[this.i++]); return true; }
  run() { while (this.step()); }
  do(a) { if (a.type === 'answer') this.bot.answer(a.choice, a.amount); else if (a.type === 'goal') this.bot.setGoal(a.goalPct); else if (a.type === 'halt') this.bot.halt(); else this.bot.resume(); }
  act(a) { this.do(a); this.log.push({ ...a, i: this.i }); }
  /** Play the same run again up to day `to`, giving the same answers. */
  rebuild(log, to) {
    this.begin(this.opts, this.start); this.log = log;
    for (const a of log) { while (this.i < a.i && this.step()); this.do(a); }
    while (this.i < to && this.step());
  }
  undo() { const log = this.log.slice(0, -1); this.rebuild(log, this.log.at(-1).i); }
  view() { return this.bot.view(); }
}

let replay = null, view = null, status = null, playing = 0, speed = 0, scene = '', showBtc = true, showMix = true, who = 'balanced', tests = null, cat = 'all', kind = 'all', more = false, starts = [], asked = 0;

async function send(action) {
  if (snap) throw new Error('Answer in the chat with Claude.');
  if (!live) { replay.act(action); return; }
  const r = await fetch('api/action', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(action) }), j = await r.json();
  if (!r.ok) throw new Error(j.error);
  status = j;
}

const machine = createMachine($('machine'), $('reel'));
if (!machine.running) $('pause').textContent = 'Start the machine';

// ---- drawing ---------------------------------------------------------------

function headline(v) {
  const n = v.positions.length, move = Math.abs(v.profit) < 0.5 ? 'Even' : `${v.profit > 0 ? 'Up' : 'Down'} ${usd(Math.abs(v.profit), 0)}`;
  if (live && status.progress && !v.series.length) return 'Reading the market';
  if (v.phase === 'asking') return `${move}, and asking before going on`;
  if (v.phase === 'goal') return `Goal reached. ${move}, ${n ? 'selling at the next price' : 'safely in cash'}`;
  if (v.phase === 'researching') return `Research only. ${usd(v.equity, 0)} ${n ? 'being moved to cash' : 'resting in cash'}`;
  if (v.phase === 'cooling') return `${move}, cooling off until ${date(v.coolUntil, { day: 'numeric', month: 'short' })}`;
  if (n) return `${move}, holding ${plural(n, 'coin')}`;
  return v.mood.ok ? `${move}. Nothing worth buying today` : `${move}. Sitting out a falling market`;
}

/** The bot on screen. The research is the same for all of them, so it is saved once. */
const seen = () => { const b = snap.bots?.find(x => x.id === who); return b ? { ...b.view, research: snap.view.research } : snap.view; };
const botName = () => snap?.bots?.find(x => x.id === who)?.name ?? 'Coolhead';

function draw() {
  view = live ? status.view : snap ? seen() : replay.view();
  const v = view;
  $('say').textContent = headline(v);
  $('sub').textContent = `${snap?.bots ? `The ${botName()} bot has ${usd(v.equity)}` : `${usd(v.equity)} now`}, from ${usd(v.deposits, 0)} put in. The goal is ${usd(v.target, 0)}; at ${usd(v.floor, 0)} it stops and asks.`;
  $('mode').textContent = snap ? Date.now() - snap.updated > 30 * 36e5 ? `Out of date: a daily check was missed. Prices are from ${new Date(snap.updated).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}.` : `Live Kraken prices up to ${new Date(snap.updated).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}. Practice money.` : live
    ? status.progress ?? (status.error ? `Prices delayed: ${status.error}. Last update ${status.lastOk ? new Date(status.lastOk).toLocaleTimeString() : 'none yet'}` : `Live Kraken prices, practice money. ${new Date(status.lastOk).toLocaleTimeString()}`)
    : `Replay of real past prices, practice money. ${date(v.t)}`;
  const now = live ? 'live' : snap ? `${who}:${snap.updated}` : `replay${replay.runs}`;   // a different account or run starts the machine afresh
  if (now === scene) machine.sync(v); else { scene = now; machine.reset(v, !live && !snap); }
  $('recall').hidden = !snap || !v.journal.some(j => j.sym);
  drawControls(); drawAsk(v); drawChart(v); drawHolds(v); drawWatch(v); drawJournal(v); drawTrades(v); drawFleet(); drawScout(); drawLearn();
}

function drawControls() {
  const needs = view.request || view.phase === 'goal' ? `<button class="main" data-do="reply">${view.request ? 'Answer its question' : 'Set the next goal'}</button>` : '';
  document.title = `${live && needs ? 'Needs you: ' : ''}Coolhead trading bot`;
  const html = snap
    ? `${needs}<span class="small">Checked once a day on every five-minute price. To check now, stop it or change it, tell Claude in your chat.</span>`
    : live
    ? `${needs}${view.phase === 'researching' ? '<button class="main" data-do="resume">Switch trading on</button>' : '<button data-do="halt">Stop and sell everything</button>'}<button data-do="setup">New account</button>`
    : `${needs}<button${needs ? '' : ' class="main"'} data-do="play"${replay.waiting ? ' disabled' : ''}>${playing ? 'Pause' : replay.done ? 'Play from the start' : 'Play'}</button>
       <button data-do="day"${replay.waiting || replay.done ? ' disabled' : ''}>Next day</button>
       <button data-do="end"${replay.waiting || replay.done ? ' disabled' : ''}>Skip ahead</button>
       <select id="speed" aria-label="Playing speed">${[[0, 'Watch every trade'], [10, 'Steady'], [40, 'Fast']].map(([n, l]) => `<option value="${n}"${n === speed ? ' selected' : ''}>${l}</option>`).join('')}</select>
       <button data-do="setup">Change setup</button>${replay.log.length ? '<button data-do="undo">Undo my last answer</button>' : ''}${view.request || !asked ? '' : '<button data-do="ask">See it ask for cash</button>'}`;
  if ($('controls').dataset.now !== html) { const f = document.activeElement?.dataset?.do; $('controls').innerHTML = html; $('controls').dataset.now = html; if (f) $('controls').querySelector(`[data-do=${f}]`)?.focus(); }
}

function drawAsk(v) {
  const box = $('ask'), r = v.request, key = r ? `${who}:${r.id}:${r.amount}:${r.sold}:${r.ready}` : v.phase === 'goal' ? `${who}:goal${v.goalsMet}:${v.positions.length}` : '';
  box.hidden = !key;
  if (box.dataset.now === key) return;
  box.dataset.now = key; box.classList.toggle('banked', !r);
  if (snap && key) queueMicrotask(() => { const row = box.querySelector('.row'); if (row) row.outerHTML = `<p><strong>Answer in your chat with Claude:</strong> ${r ? `${r.amount ? `“${botName()}: approve $${r.amount}”, ` : ''}“${botName()}: carry on with what is left” or “${botName()}: only research”.` : `“${botName()}: new goal 25%”, or any other number.`}</p>`; });
  if (r) box.innerHTML = `<div class="two"><div>
      <h2>${r.amount ? `May I use ${usd(r.amount, 0)} more?` : 'I have reached your spending ceiling'}</h2>
      <p>I am down ${usd(v.stake - v.equity, 0)} on the ${usd(v.stake, 0)} I was working with, which is my loss limit. ${r.sold ? 'Everything is sold, so nothing is at risk while you decide.' : 'I am selling everything at the next price.'} I keep researching either way.</p>
      ${r.amount ? '' : `<p>You said ${usd(v.maxTotal, 0)} was the most you would ever put in, so I will not ask for more.</p>`}
      <div class="row">${r.amount ? `<label>Amount <input id="more" type="number" inputmode="decimal" min="1" max="${v.capLeft}" step="any" value="${r.amount}"></label><button class="main" data-answer="approve">Approve</button>` : ''}
      <button data-answer="continue">Trade with what is left</button><button data-answer="research">No, only research</button></div><p class="err" role="alert"></p></div>
      <ul><li><span>My advice</span><b>${esc(r.advice)}</b></li><li><span>Left in cash</span><b>${usd(v.equity)}</b></li><li><span>Trades so far</span><b>${plural(r.wins, 'win')}, ${r.losses} ${r.losses === 1 ? 'loss' : 'losses'}</b></li>
      <li><span>Passing my checks now</span><b>${r.ready.length ? esc(r.ready.slice(0, 8).join(', ')) : 'No coins'}</b></li><li><span>Still allowed by your ceiling</span><b>${usd(v.capLeft, 0)}</b></li></ul></div>`;
  else if (key) box.innerHTML = `<h2>${usd(v.equity, 0)} ${v.positions.length ? 'reached' : 'banked'}. What next?</h2><p>${v.positions.length ? 'I am selling everything at the next price, so the final figure will differ a little.' : 'I sold everything and stopped, so the gain cannot slip away.'} Set a new goal and I will start again from here.</p>
      <div class="row"><label>New goal, in percent <input id="next" type="number" inputmode="decimal" min="1" max="1000" step="any" value="${+(v.goal.pct * 100).toFixed(2)}"></label><button class="main" data-answer="goal">Keep going</button></div><p class="err" role="alert"></p>`;
}

const svg = $('chart');
let geo = null;
function drawChart(v) {
  const W = svg.clientWidth, H = svg.clientHeight, S = v.series;
  if (!W) return;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const last = S.at(-1);
  $('legend').innerHTML = `<span><i style="background:var(--sky)"></i>${esc(botName())} <b>${usd(v.equity)}</b></span><label><input type="checkbox" id="mix"${showMix ? ' checked' : ''}><span><i style="background:var(--mix)"></i>25% bitcoin, 75% cash <b>${last?.x ? usd(last.x) : '–'}</b></span></label><label><input type="checkbox" id="btc"${showBtc ? ' checked' : ''}><span><i style="background:var(--btc)"></i>All in bitcoin <b>${last?.b ? usd(last.b) : '–'}</b></span></label>`;
  $('phases').innerHTML = Object.entries(PHASE).map(([, [l, c]]) => `<span><i style="background:${c}"></i>${l}</span>`).join('');
  if (S.length < 2) { svg.innerHTML = `<text x="0" y="40">The line starts here after the first few prices.</text>`; geo = null; return; }
  const L = 58, R = 10, t0 = S[0].t, t1 = Math.max(last.t, live || snap ? last.t : t0 + 60 * DAY), x = t => L + (t - t0) / (t1 - t0) * (W - L - R);
  const ribbon = 16, axis = 24, mid = Math.round(H * 0.15), gap = 34, topH = H - ribbon - axis - mid - gap * 2 - 12;
  let lo = Math.min(v.floor, v.target), hi = Math.max(v.floor, v.target);
  for (const p of S) { lo = Math.min(lo, p.v, showBtc && p.b || p.v, showMix && p.x || p.v); hi = Math.max(hi, p.v, showBtc && p.b || p.v, showMix && p.x || p.v); }
  const pad = (hi - lo) * 0.07; lo = Math.max(0, lo - pad); hi += pad;
  const y = n => 12 + (hi - n) / (hi - lo) * topH, y2 = 12 + topH + gap, y3 = y2 + mid + gap;
  const raw = (hi - lo) / 4, mag = 10 ** Math.floor(Math.log10(raw)), tick = [1, 2, 2.5, 5, 10].map(m => m * mag).find(m => m >= raw);
  const stride = Math.max(1, Math.floor(S.length / (W * 1.5))), pts = S.filter((_, i) => i % stride === 0 || i === S.length - 1);
  const line = f => pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.t).toFixed(1)} ${f(p).toFixed(1)}`).join('');
  let g = '';
  for (let n = Math.ceil(lo / tick) * tick; n < hi; n += tick) g += `<line x1="${L}" x2="${W - R}" y1="${y(n)}" y2="${y(n)}" stroke="#1b3d5f"/><text x="${L - 10}" y="${y(n) + 4}" text-anchor="end">${n >= 1e4 ? `$${+(n / 1e3).toFixed(1)}K` : usd(n, 0)}</text>`;
  const name = (n, label, below) => `<text class="on" x="${L + 6}" y="${y(n) + (below ? 17 : -7)}" stroke="var(--sea)" stroke-width="5" stroke-linejoin="round" paint-order="stroke">${label}</text>`;
  const ref = n => `<line x1="${L}" x2="${W - R}" y1="${y(n)}" y2="${y(n)}" stroke="var(--soft)" stroke-width="1.5" stroke-dasharray="6 4"/>`;
  g += ref(v.target) + ref(v.floor);
  if (showBtc && last.b) g += `<path d="${line(p => y(p.b ?? p.d))}" fill="none" stroke="var(--btc)" stroke-width="2" stroke-linejoin="round"/>`;
  if (showMix && last.x) g += `<path d="${line(p => y(p.x ?? p.d))}" fill="none" stroke="var(--mix)" stroke-width="2" stroke-linejoin="round"/>`;
  g += `<path d="${line(p => y(p.v))}" fill="none" stroke="var(--sky)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${x(last.t)}" cy="${y(last.v)}" r="5" fill="var(--sky)" stroke="var(--sea)" stroke-width="2"/>`;
  g += name(v.target, `Goal ${usd(v.target, 0)}`) + name(v.floor, `Stop and ask ${usd(v.floor, 0)}`, true);
  const share = p => y2 + mid * (1 - Math.min(1, p.in / Math.max(p.v, 1)));
  g += `<text class="on" x="${L}" y="${y2 - 9}">Money in the market</text><line x1="${L}" x2="${W - R}" y1="${y2 + mid}" y2="${y2 + mid}" stroke="#3a5d80"/><line x1="${L}" x2="${W - R}" y1="${y2}" y2="${y2}" stroke="#1b3d5f"/>
    <text x="${L - 10}" y="${y2 + 5}" text-anchor="end">100%</text><text x="${L - 10}" y="${y2 + mid + 4}" text-anchor="end">0%</text>
    <path d="${line(share)}L${x(last.t)} ${y2 + mid}L${x(t0)} ${y2 + mid}Z" fill="var(--sky)" opacity=".22"/><path d="${line(share)}" fill="none" stroke="var(--sky)" stroke-width="1.5"/>`;
  g += `<text class="on" x="${L}" y="${y3 - 9}">What it was doing</text>`;
  for (let i = 0, from = 0; i <= S.length; i++) if (i === S.length || phaseOf(S[i]) !== phaseOf(S[from])) { const a = x(S[from].t), b = i < S.length ? x(S[i].t) : x(last.t) + 1; g += `<rect x="${a}" y="${y3}" width="${Math.max(1, b - a)}" height="${ribbon}" fill="${PHASE[phaseOf(S[from])][1]}"/>`; from = i; }
  const span = (t1 - t0) / DAY, count = Math.max(2, Math.min(7, Math.floor(W / 130)));
  for (let i = 0; i <= count; i++) { const t = t0 + (t1 - t0) * i / count; g += `<text x="${x(t)}" y="${H - 4}" text-anchor="${i ? i === count ? 'end' : 'middle' : 'start'}">${span < 3 ? new Date(t).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : date(t, span < 200 ? { day: 'numeric', month: 'short' } : { month: 'short', year: 'numeric' })}</text>`; }
  g += `<line id="cross" y1="6" y2="${y3 + ribbon}" stroke="#fff" visibility="hidden"/>`;
  svg.innerHTML = g;
  geo = { S, x, W, t0, t1, L, R };
  if ($('months').closest('details').open) drawMonths(v);
}

function drawMonths(v) {
  const by = new Map(); for (const p of v.series) by.set(date(p.t, live || snap ? { day: 'numeric', month: 'short', year: 'numeric' } : { month: 'short', year: 'numeric' }), p);
  $('months').innerHTML = `<thead><tr><th>End of</th><th>${esc(botName())}</th><th>Simple mix</th><th>Bitcoin</th><th>In the market</th></tr></thead><tbody>${[...by].reverse().map(([m, p]) => `<tr><td>${m}</td><td>${usd(p.v, 0)}</td><td>${p.x ? usd(p.x, 0) : '–'}</td><td>${p.b ? usd(p.b, 0) : '–'}</td><td>${(p.in / p.v * 100).toFixed(0)}%</td></tr>`).join('')}</tbody>`;
}

let at = null;
function point(i) {
  if (!geo || i === null) { $('tip').hidden = true; $('cross')?.setAttribute('visibility', 'hidden'); at = null; return; }
  at = Math.max(0, Math.min(geo.S.length - 1, i));
  const p = geo.S[at], x = geo.x(p.t), c = $('cross');
  c.setAttribute('x1', x); c.setAttribute('x2', x); c.setAttribute('visibility', 'visible');
  $('tip').innerHTML = `<strong>${live || snap ? new Date(p.t).toLocaleString() : date(p.t)}</strong><div>${esc(botName())}<b>${usd(p.v)}</b></div>${p.x ? `<div>Simple mix<b>${usd(p.x)}</b></div>` : ''}${p.b ? `<div>Bitcoin<b>${usd(p.b)}</b></div>` : ''}<div>In the market<b>${(p.in / p.v * 100).toFixed(0)}%</b></div><div>${PHASE[phaseOf(p)][0]}</div>`;
  $('tip').hidden = false;
  $('tip').style.left = `${Math.max(0, x > geo.W / 2 ? x - 230 : x + 14)}px`;
}
svg.addEventListener('pointermove', e => {
  if (!geo) return;
  const t = geo.t0 + (e.offsetX - geo.L) / (geo.W - geo.L - geo.R) * (geo.t1 - geo.t0), S = geo.S;
  let a = 0, b = S.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (S[m].t < t) a = m; else b = m; }
  point(t - S[a].t < S[b].t - t ? a : b);
});
svg.addEventListener('pointerleave', () => point(null));
svg.addEventListener('blur', () => point(null));
svg.addEventListener('keydown', e => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d && geo) { e.preventDefault(); point((at ?? geo.S.length) + d * (e.shiftKey ? 30 : 1)); } });

function drawHolds(v) {
  const leaving = new Set(v.pending.filter(o => o.side === 'sell').map(o => o.sym)), buying = v.pending.filter(o => o.side === 'buy');
  $('holds').innerHTML = [...v.positions].sort((a, b) => b.value - a.value).map(p => {
    const lo = Math.min(p.stop, p.price, p.entry), hi = Math.max(p.high, p.entry, p.price) * 1.01, at = n => ((n - lo) / (hi - lo) * 100).toFixed(1);
    return `<div class="hold"><div><span><strong>${esc(p.sym)}</strong><span class="tag">${CATEGORIES[p.cat].label}</span></span><span><strong>${usd(p.value)}</strong> <span class="tag">${pct(p.pnl / p.cost)}</span></span></div>
      <div class="track"><i style="left:${at(p.stop)}%;width:${Math.max(0, at(p.price) - at(p.stop))}%"></i><u style="left:${at(p.entry)}%" title="Bought at ${price(p.entry)}"></u></div>
      <div class="ends"><span>Sells at ${price(p.stop)}</span><span>Bought at ${price(p.entry)}</span><span>Now ${price(p.price)}</span></div>${leaving.has(p.sym) ? '<p class="fine">Selling at the next price.</p>' : ''}</div>`;
  }).join('') || `<p>Nothing right now. ${usd(v.cash)} is in cash.</p>${waiting(v)}`;
  if (v.positions.length) $('holds').innerHTML += `<p class="fine">${usd(v.cash)} in cash. Each bar runs from the price where it sells up to today's price. The white mark is what it paid; once the bar starts past the mark, a gain is locked in unless the price jumps.</p>`;
  if (buying.length) $('holds').innerHTML += `<p class="fine">Buying at the next price: ${buying.map(o => `${esc(o.sym)} (${usd(o.cost, 0)})`).join(', ')}.</p>`;
}

/** With nothing held, show how far the market is from the point where buying can start again. */
function waiting(v) {
  const { price: now, avg, ok } = v.mood, last = v.trades.at(-1);
  if (!avg || ['goal', 'asking', 'researching'].includes(v.phase)) return '';
  const top = Math.max(now, avg) * 1.08;
  return `<div class="hold"><div><strong>${ok ? 'The market is friendly' : 'What it is waiting for'}</strong><span class="tag">${ok ? '' : `Bitcoin must rise ${((avg / now - 1) * 100).toFixed(0)}%`}</span></div>
    <div class="track"><i style="left:0;width:${now / top * 100}%"></i><u style="left:${avg / top * 100}%"></u></div>
    <div class="ends"><span>Bitcoin now ${price(now)}</span><span>100-day average ${price(avg)}</span></div></div>
    <p>${ok ? v.phase === 'cooling' ? `It is taking a break from buying until ${date(v.coolUntil)}.` : 'It is waiting for a coin to pass every check.' : 'Until bitcoin is back above that average, it keeps researching and buys nothing. The average falls a little each day while prices stay low.'}</p>${last ? `<p class="fine">Its last sale was ${esc(last.sym)} on ${date(last.out)}, for ${last.pnl < 0 ? 'a loss' : 'a gain'} of ${usd(Math.abs(last.pnl))}.</p>` : ''}`;
}

function drawWatch(v) {
  const list = v.research.filter(r => cat === 'all' || r.cat === cat), ok = v.research.filter(r => r.ok).length;
  $('mood').textContent = !v.research.length ? 'Fetching price history.' : `${v.mood.ok ? 'Friendly market' : 'Unfriendly market, so no buying'}: bitcoin is ${Math.abs(v.mood.gap * 100).toFixed(0)}% ${v.mood.gap > 0 ? 'above' : 'below'} its 100-day average. ${ok} of ${plural(v.research.length, 'coin')} ${ok === 1 ? 'passes' : 'pass'} every check.`;
  $('cats').innerHTML = [['all', 'All'], ...Object.entries(CATEGORIES).map(([k, c]) => [k, c.label + (k === 'bitcoin' ? '' : 's')])].filter(([k]) => k === 'all' || v.research.some(r => r.cat === k)).map(([k, l]) => `<button type="button" data-cat="${k}" aria-pressed="${k === cat}">${l}</button>`).join('');
  $('watch').innerHTML = list.slice(0, more ? 99 : 7).map(r => `<div class="coin${r.ok ? ' yes' : ''}"><span><strong>${esc(r.sym)}</strong><span class="tag">${price(r.price)}${r.month === null ? '' : `, ${pct(r.month, 0)} in 30 days`}</span></span><span class="meter" title="Score ${r.score} of 100"><i style="width:${r.score}%"></i></span><b>${r.score}</b><p>${esc(r.why)}</p>${snap?.profiles?.[r.sym] ? `<p class="about">${esc(snap.profiles[r.sym].text)}</p>` : ''}</div>`).join('') + (list.length > 7 ? `<button type="button" data-more>${more ? 'Show fewer' : `Show all ${list.length}`}</button>` : '');
}

const TRADES = ['buy', 'win', 'loss', 'skip'];
function drawJournal(v) {
  $('kinds').innerHTML = [['all', 'Everything'], ['trades', 'Trades'], ['big', 'Big decisions']].map(([k, l]) => `<button type="button" data-kind="${k}" aria-pressed="${k === kind}">${l}</button>`).join('');
  const list = v.journal.filter(j => kind === 'all' || (kind === 'trades') === TRADES.includes(j.kind)).slice(-60).reverse();
  $('journal').innerHTML = list.map(j => `<li><time>${date(j.t)}</time><span class="${TRADES.includes(j.kind) ? '' : 'big'}">${esc(j.text)}</span></li>`).join('') || '<li><span style="grid-column:1/-1">Nothing to report yet.</span></li>';
}

function drawTrades(v) {
  const n = v.wins + v.losses;
  $('tally').textContent = n ? `${plural(v.wins, 'win')} and ${v.losses} ${v.losses === 1 ? 'loss' : 'losses'}. Fees so far: ${usd(v.fees)}. Deepest dip from a high: ${(v.worst * 100).toFixed(1)}%.` : 'No finished trades yet.';
  $('trades').innerHTML = n ? `<thead><tr><th>Coin</th><th>Result</th><th>Change</th><th class="why">Why it sold</th></tr></thead><tbody>${v.trades.slice(-14).reverse().map(t => `<tr><td>${esc(t.sym)}</td><td>${t.pnl > 0 ? '+' : ''}${usd(t.pnl)}</td><td>${pct(t.pct)}</td><td class="why">${esc(t.why[0].toUpperCase() + t.why.slice(1))}</td></tr>`).join('')}</tbody>` : '';
}

$('rules').innerHTML = [
  ['It checks the weather first', 'If bitcoin is below its 100-day average, it buys nothing. Most coins sink with it.'],
  ['It buys strength, never hope', 'A coin must be above its 50-day average, up over the month and near its recent high. It never buys more of a loser.'],
  ['It decides the exit before the entry', `Every coin has a selling price from the first minute, three normal days' movement below its high. That price only moves up.`],
  ['It bets small', `One bad trade should cost about 0.75% of the account on Careful, 1.5% on Balanced and 2.5% on Bold. Meme coins are capped at ${CATEGORIES.meme.maxEach * 100}% each, and Careful buys none.`],
  ['It walks away', `After two, three or four losses in a row (Careful, Balanced, Bold), or a bad day, it stops buying for 5 to 10 days. After a bigger dip it halves its bets.`],
  ['It asks before using your money', `At its loss limit (8% on Careful, 12% on Balanced, 20% on Bold) it sells everything and asks. It cannot add cash itself, or go past the ceiling you set.`],
].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');

function drawProof(r, exam) {
  const s = r.studies['busiest30-balanced'], list = r.studies['watchlist-balanced'], dear = r.studies['busiest30-balanced-double-costs'], n = s.runs, box = $('proof');
  const parts = [['Reached +25%', 'goal', '#0a2540'], ['Neither within a year', 'neither', '#2f6a97'], ['Hit the loss limit', 'limit', '#c21a50']];
  const late = s.years.slice(-2), lateGoal = late[0].goal + late[1].goal, lateRuns = late[0].runs + late[1].runs;
  const bars = [...s.years].reverse().map(y => `<div class="year"><b>${y.year}</b><div class="split" role="img" aria-label="Started in ${y.year}: ${parts.map(([l, k]) => `${l.toLowerCase()} ${y[k]}`).join(', ')}">${parts.filter(([, k]) => y[k]).map(([l, k, bg]) => `<i style="flex:${y[k]} 0 0;background:${bg}" title="${l}: ${y[k]} of ${y.runs}">${y[k]}</i>`).join('')}</div><span>${pct(y.medianRet)}</span><span>${pct(y.medianBtc, 0)}</span></div>`).join('');
  box.innerHTML = `<h2>Tested from ${n} starting months, it reached its goal ${s.goal} times. In the last ${lateRuns}, only ${lateGoal}</h2>
    <div class="keys">${parts.map(([l, , bg]) => `<span><i style="background:${bg}"></i>${l}</span>`).join('')}</div>
    <div class="years"><div class="year head"><span>Year</span><span>How the 12 runs started that year ended</span><span>Typical result</span><span>Bitcoin</span></div>${bars}</div>
    <div class="pairs"><div><strong>${pct(s.worstRet, 0)}</strong>Coolhead's worst year</div><div><strong>${pct(s.worstBtc, 0)}</strong>Worst year just holding bitcoin</div><div><strong>${s.btcGoal} of ${n}</strong>Times bitcoin alone touched +25%, more often than Coolhead</div><div><strong>${pct(dear.medianRet)}</strong>Typical result if trading cost twice as much, down from ${pct(s.medianRet)}</div></div>
    <h2>An expert review built an upgrade. It failed the exam, so it was not installed</h2>
    <div class="years exam">${[['Years it was built on, 2018 to 2023', 0.06], ['Years it had never seen, 2024 to 2026', exam.lead.points]].map(([l, x]) => `<div class="year"><span>${l}</span><div class="zero"><i class="${x < 0 ? 'down' : 'up'}" style="width:${Math.abs(x) / 0.07 * 50}%"></i></div><b>${pct(x)}</b></div>`).join('')}</div>
    <p class="fine">Points a year ahead of the current rules, at equal risk. The pass mark was +5, fixed in advance.</p>
    <div class="two"><div><h3>What this says</h3><p>Its strength is losing less when markets fall, not winning more when they rise. Run straight through from 2024, one account grew ${pct(exam.start.cagr)} a year with a deepest dip of ${(exam.start.dip * 100).toFixed(0)}%. Holding bitcoin grew +5.1% a year with a dip of 65%, and a plain mix of 25% bitcoin and 75% cash grew +3.5% with the same dip as Coolhead. If stops fill a little worse than planned, Coolhead lost 0.8% a year.</p>
      <p>By caution level, it reached the goal in ${['careful', 'balanced', 'bold'].map(k => `${r.studies[`busiest30-${k}`].goal} (${PRESETS[k].label})`).join(', ')} of ${n} runs.</p></div>
    <div><h3>How it was tested</h3><p>Each run lasted up to a year, and the owner refused more cash every time. Coins were the 30 busiest on Binance at that moment, including ones that later died. Every order paid a ${(r.fee * 100).toFixed(1)}% fee and a slightly worse price. The buying and selling rules were written before the prices were seen and have not changed. An audit found no peeking at the future, and in 2018 to 2023 the bot beat random coin picks. Outside the 2020 to 2021 boom, there was no clear evidence of skill. The runs overlap, so they are far fewer than ${n} independent tests.</p>
      <p>The replay uses a hand-picked list of coins, which reached the goal in ${list.goal} of ${list.runs}. That flatters it: those coins were picked knowing they survived.</p></div></div>`;
  box.hidden = false;
}

/** What the daily search across the whole exchange turned up. */
function drawScout() {
  const s = snap?.scout;
  $('scout').hidden = !s;
  if (!s) return;
  const big = x => x === null ? '–' : x >= 1e6 ? `$${(x / 1e6).toFixed(1)}M` : `$${Math.round(x / 1e3)}K`;
  $('scoutLead').textContent = `Each day it checks every dollar coin on Kraken (${s.total} at the last look) and studies about 25 beyond the busiest. A coin joins the bots' list once it is among the 30 most traded of the month${s.bar ? `, now about ${big(s.bar)} a day` : ''}. Nobody can talk it onto the list. In tests since 2024, letting in 60 coins turned a small gain into a loss.`;
  const row = (x, tag, text) => `<div class="near"><strong>${esc(x.sym)}</strong><b>${tag}</b><p>${text}</p></div>`;
  $('roster').innerHTML = s.joined.map(x => row(x, 'Joined', `${big(x.dollars)} a day. ${esc(x.why)}.`)).join('') + s.left.map(x => row({ sym: x }, 'Left', 'No longer among the 30 most traded.')).join('')
    + s.fresh.map(x => row(x, 'New on Kraken', `${esc(x.why)}.`)).join('') + s.surges.map(x => row(x, 'Sudden surge', `Trading at least three times its usual. ${esc(x.why)}.`)).join('')
    + (snap.blocked?.length ? `<p class="fine">Blocked by you: ${esc(snap.blocked.join(', '))}.</p>` : '') || '<p>No changes today.</p>';
  $('next').innerHTML = s.next.map(x => row(x, `${big(x.dollars)} a day`, `${x.month === null ? '' : `${pct(x.month, 0)} in 30 days. `}${esc(x.why)}.`)).join('') || '<p>Nobody is close.</p>';
}

/** The three practice bots side by side, with how each risk style did in the tests. */
function drawFleet() {
  const bots = snap?.bots;
  $('fleet').hidden = !bots;
  if (!bots) return;
  const v = bots[0].view, state = b => ({ asking: 'Needs your answer', goal: 'Goal reached', cooling: 'Taking a break', researching: 'Stopped' })[b.phase] ?? (b.positions.length ? `Holding ${plural(b.positions.length, 'coin')}` : b.mood.ok ? 'In cash, looking' : 'In cash, waiting');
  $('fleetLead').textContent = 'Same prices and same buying signals. The bet size, the loss limit and the breaks differ, and Careful buys no meme coins. Tap one to see its account.';
  $('bots').innerHTML = bots.map(({ id, name, what, view: b }) => {
    const past = ['early', 'recent'].map((k, i) => { const r = tests?.spans[k][id]; return r ? `<span class="then"><span>${i ? 'Test since 2024' : 'Test 2018 to 2023'}</span><span>${pct(r.cagr)} a year, dip ${(r.dip * 100).toFixed(0)}%</span></span>` : ''; }).join('');
    const urgent = b.request || b.phase === 'goal';
    return `<button type="button" data-bot="${esc(id)}" aria-pressed="${id === who}"><strong>${esc(name)}</strong><big>${usd(b.equity, 0)}</big><span class="${urgent ? 'wait' : ''}">${state(b)}</span><span class="what">${esc(what)}. Stops and asks at ${usd(b.floor, 0)}.</span>${past}</button>`;
  }).join('');
  const m = tests?.spans.recent;
  $('fleetNote').textContent = `The simple mix would have ${v.mix ? usd(v.mix) : 'the same'}.${m ? ` Since 2024 it grew ${pct(m.mix.cagr)} a year in the tests, and ${['careful', 'balanced', 'bold'].some(k => m[k].cagr > m.mix.cagr) ? 'not every bot beat it' : 'none of the three bots beat it'}. Risk rules change how bumpy the ride is. They do not create an edge.` : ''}`;
}

/** Only the saved practice run has a challenger and a notebook. */
function drawLearn() {
  $('learn').hidden = !snap;
  if (!snap) return;
  const { league, report, notes, day, days, proposal } = snap, big = Math.max(0.02, ...league.map(s => Math.abs(s.ret)));
  const top = [...league].sort((a, b) => b.ret - a.ret), trades = league.reduce((n, s) => n + s.trades, 0);
  $('learnTitle').textContent = proposal ? `It wants to change a rule` : `Day ${Math.min(day, days)} of ${days} in school`;
  $('learnLead').textContent = proposal ? `“${league.find(s => s.id === proposal.id).name}” cleared every hurdle. Tell Claude in your chat whether to adopt it. Nothing changes until you do.`
    : trades ? 'It writes down what happens, tests one challenger, and asks you before it changes a rule.' : league.some(s => s.holding.length) ? 'The first trades are open and none has finished yet. Its verdicts on each coin are being graded meanwhile.' : `Nobody has traded yet: ${snap.view.mood.ok ? 'the market is friendly, but no coin has been bought' : 'the market is unfriendly'}, and sitting still is also a decision being tested. Its verdicts on each coin are being graded meanwhile.`;
  $('league').innerHTML = top.map(s => `<div class="league"><strong>${esc(s.name)}</strong><span class="zero" aria-hidden="true"><i class="${s.ret < 0 ? 'down' : 'up'}" style="width:${Math.abs(s.ret) / big * 50}%"></i></span><b>${Math.abs(s.ret) < 5e-4 ? '0.0%' : pct(s.ret)}</b><p>${esc(s.what)}. ${plural(s.trades, 'trade')}${s.id === 'control' ? '' : `, ${s.checks.filter(c => c.ok).length} of ${s.checks.length} hurdles cleared`}${s.holding.length ? `, holding ${esc(s.holding.slice(0, 6).join(', '))}` : ''}.</p></div>`).join('');
  $('report').innerHTML = report.rows.map(r => `<div class="verdict"><strong>${esc(r.label)}</strong><b>${r.edge === null ? '–' : pct(r.edge)}</b><p>${r.graded ? `${plural(r.graded, 'call')} graded. The coins moved ${pct(r.move)} in 14 days.` : 'Nothing graded yet.'} ${r.open} waiting.</p></div>`).join('')
    + `<p class="fine">${report.graded ? `The figure is how much the coins beat bitcoin by over 14 days. ${report.enough ? (report.gap > 0 ? 'An early sign that its checks pick better coins than they reject.' : 'An early sign that its checks are not picking better coins.') : 'Too few calls to trust yet.'} Over 90 days this points the wrong way about one time in six.` : `Each verdict is graded against bitcoin after 14 days. The first grades arrive ${report.firstDue ? `on ${date(report.firstDue)}` : 'in two weeks'}.`}</p>`;
  $('notes').innerHTML = [...notes].reverse().slice(0, 24).map(n => `<li><strong>${esc(n.title)}</strong><time>${date(n.t)}</time><p>${esc(n.text)}</p></li>`).join('') || '<li>Nothing written yet.</li>';
}

// ---- buttons ---------------------------------------------------------------

function stop() { cancelAnimationFrame(playing); playing = 0; }
function play() {
  machine.pace({ 0: 1.2, 10: 2, 40: 4 }[speed] ?? 1);
  if (replay.done) replay.begin(replay.opts, replay.start), replay.log = [];
  let owed = 0, before = performance.now();
  const frame = now => {
    if (!speed && machine.busy()) { before = now; playing = requestAnimationFrame(frame); return; }   // let each trade finish
    owed += Math.min(0.25, (now - before) / 1000) * (speed || 9); before = now;
    let moved = false;
    while (owed >= 1) { owed--; if (!replay.step()) { stop(); draw(); if (replay.waiting) $('ask').scrollIntoView({ block: 'nearest' }); return; } moved = true; if (!speed && replay.bot.s.journal.at(-1)?.t === replay.bot.s.t) { owed = 0; break; } }
    if (moved) draw();
    playing = requestAnimationFrame(frame);
  };
  playing = requestAnimationFrame(frame);
}

document.addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset;
  if (d.cat) { cat = d.cat; more = false; drawWatch(view); $('cats').querySelector(`[data-cat=${cat}]`)?.focus(); }
  else if (d.view) show(d.view);
  else if (d.bot) { who = d.bot; point(null); draw(); $('bots').querySelector(`[data-bot=${who}]`)?.focus({ preventScroll: true }); }
  else if (d.kind) { kind = d.kind; drawJournal(view); $('kinds').querySelector(`[data-kind=${kind}]`)?.focus(); }
  else if ('more' in d) { more = !more; drawWatch(view); $('watch').querySelector('[data-more]')?.focus(); }
  else if (d.answer) {
    const err = $('ask').querySelector('.err');
    try {
      await send(d.answer === 'goal' ? { type: 'goal', goalPct: Number($('next').value) / 100 } : { type: 'answer', choice: d.answer, ...(d.answer === 'approve' ? { amount: Number($('more').value) } : {}) });
      draw(); $('controls').querySelector('button:not(:disabled)')?.focus();
    } catch (x) { err.textContent = x.message; }
  } else if (d.do === 'play') { if (playing) stop(); else play(); draw(); }
  else if (d.do === 'reply') { $('ask').scrollIntoView({ block: 'center' }); $('ask').querySelector('input,button')?.focus({ preventScroll: true }); }
  else if (d.do === 'pause') b.textContent = machine.toggle() ? 'Pause the machine' : 'Start the machine';
  else if (d.do === 'recall') { machine.recall(view); $('pause').textContent = 'Pause the machine'; }
  else if (d.do === 'day') { stop(); replay.step(); draw(); }
  else if (d.do === 'end') { stop(); replay.run(); draw(); }
  else if (d.do === 'ask') { stop(); replay.log = []; replay.begin({ startCash: 1000, goalPct: 0.25, maxTotal: 1500, preset: 'balanced' }, asked); replay.run(); draw(); $('ask').scrollIntoView({ block: 'center' }); $('ask').querySelector('button')?.focus({ preventScroll: true }); }
  else if (d.do === 'undo') { stop(); replay.undo(); draw(); }
  else if (d.do === 'setup') { stop(); draw(); openSetup(); }
  else if (d.do === 'halt') { if (d.sure) { await send({ type: 'halt' }); draw(); } else { b.dataset.sure = 1; b.textContent = 'Press again to sell everything'; } }
  else if (d.do === 'resume') { await send({ type: 'resume' }); draw(); }
  else if (b.id === 'setupNo') $('setup').close();
  else if (b.id === 'copy') { try { await navigator.clipboard.writeText($('cmd').textContent); b.textContent = 'Copied'; } catch { b.textContent = 'Select the text to copy'; } setTimeout(() => { b.textContent = 'Copy'; }, 2000); }
});
document.addEventListener('change', e => { if (e.target.id === 'btc') { showBtc = e.target.checked; drawChart(view); $('btc').focus(); } if (e.target.id === 'mix') { showMix = e.target.checked; drawChart(view); $('mix').focus(); } if (e.target.id === 'speed') { speed = Number(e.target.value); machine.pace({ 0: 1.2, 10: 2, 40: 4 }[speed]); } });
$('months').closest('details').addEventListener('toggle', () => drawMonths(view));

$('preset').innerHTML = Object.entries(PRESETS).map(([k, p]) => `<option value="${k}">${p.label}: stops and asks after losing ${p.lossLimit * 100}%</option>`).join('');
function openSetup() {
  const o = live ? { startCash: view.startCash, goalPct: view.goal.pct, maxTotal: view.maxTotal, preset: view.preset } : replay.opts;
  $('cash').value = o.startCash; $('goal').value = +(o.goalPct * 100).toFixed(2); $('most').value = o.maxTotal; $('preset').value = o.preset;
  $('fromBox').hidden = live; $('setupTitle').textContent = live ? 'New practice account' : 'New run';
  if (!live) { $('from').innerHTML = starts.map(([i, l]) => `<option value="${i}">${l}</option>`).join(''); $('from').value = replay.start; }
  $('setupError').textContent = ''; $('setup').showModal();
}
$('setupForm').addEventListener('submit', async e => {
  e.preventDefault();
  const o = { startCash: Number($('cash').value), goalPct: Number($('goal').value) / 100, maxTotal: Number($('most').value), preset: $('preset').value };
  try {
    if (live) await send({ type: 'new', ...o });
    else { newState(o); replay.log = []; replay.begin(o, Number($('from').value)); }
    $('setup').close(); draw();
    if (!live) { if (matchMedia('(prefers-reduced-motion: reduce)').matches) { replay.run(); draw(); } else { play(); draw(); } }
  } catch (x) { $('setupError').textContent = x.message; }
});

// ---- start -----------------------------------------------------------------

async function prices() {
  const r = await fetch('data/candles.csv'); if (!r.ok) throw new Error(`price file: ${r.status}`);
  const reader = r.body.getReader(), dec = new TextDecoder(); let text = '', got = 0;
  for (;;) { const { done, value } = await reader.read(); if (done) break; got += value.length; text += dec.decode(value, { stream: true }); $('sub').textContent = `${(got / 1e6).toFixed(1)} MB read`; }
  const days = new Map();
  for (const row of text.split('\n').slice(1)) { if (!row) continue; const [d, s, o, h, l, c, v] = row.split(','), t = Date.parse(d + 'T00:00:00Z'); if (!days.has(t)) days.set(t, {}); days.get(t)[s] = { t, o: +o, h: +h, l: +l, c: +c, v: +v }; }
  return [...days].sort((a, b) => a[0] - b[0]);
}

async function openReplay(saved) {
  if (replay) return;
  const days = await prices(), idx = t => days.findIndex(d => d[0] >= t), end = days.at(-1)[0];
  starts = [[Math.max(121, idx(end - 364 * DAY)), 'The last 12 months']];
  for (let y = new Date(end).getUTCFullYear(); y >= 2020; y--) for (const [m, name] of [[6, 'July'], [0, 'January']]) { const i = idx(Date.UTC(y, m, 1)); if (i > 120 && i < days.length - 60) starts.push([i, `${name} ${y}`]); }
  asked = Math.max(0, idx(Date.UTC(2024, 2, 1)));   // a real stretch, kept because it goes wrong: the loss limit is hit within six months
  if (asked) starts.push([asked, 'March 2024 (it hits its loss limit)']);
  replay = new Replay(days);
  replay.begin(saved?.opts ?? { startCash: 1000, goalPct: 0.25, maxTotal: 1500, preset: 'balanced' }, saved?.start < days.length ? saved.start : starts[0][0]);
  if (saved?.log) replay.rebuild(saved.log, saved.i); else replay.run();
}

async function show(name, saved) {
  stop();
  if (name === 'replay') {
    try { await openReplay(saved); } catch (e) { $('say').textContent = 'The price history did not load'; $('sub').textContent = `${e.message}. Reload the page to try again.`; return; }
    snap = null;
  } else snap = account;
  for (const b of $('views').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.view === name);
  point(null); cat = 'all'; more = false; $('ask').dataset.now = ''; $('controls').dataset.now = '';
  draw();
}

async function json(path) { try { const r = await fetch(path, { cache: 'no-cache' }); return r.ok && !/html/.test(r.headers.get('content-type')) ? await r.json() : null; } catch { return null; } }

async function boot(saved) {
  const server = await json('api/state');
  if (server?.mode === 'live') {
    live = true; status = server; draw();
    setInterval(async () => { try { status = await (await fetch('api/state')).json(); if (!document.querySelector('[data-sure]')) draw(); } catch { $('mode').textContent = 'The bot is not running. Start it again with npm start.'; } }, 5000);
  } else {
    [account, tests] = await Promise.all([json('data/live/live.json'), json('data/fleet.json')]);
    who = account?.bots?.find(b => b.view.request || b.view.phase === 'goal')?.id ?? 'balanced';   // open on the bot that needs an answer
    $('views').hidden = !account;
    await show(account && saved?.at !== 'replay' ? 'account' : 'replay', saved);
    self.claude?.hot?.snapshot(() => replay ? { at: snap ? 'account' : 'replay', opts: replay.opts, start: replay.start, i: replay.i, log: replay.log } : { at: 'account' });
  }
  const sized = new ResizeObserver(() => view && drawChart(view)); sized.observe(svg);
  Promise.all([json('data/results.json'), json('data/exam.json')]).then(([r, exam]) => r && exam && drawProof(r, exam));
}
const hot = self.claude?.hot;
if (hot?.ready) hot.ready(d => boot(d ?? null)); else boot(hot?.data ?? null);

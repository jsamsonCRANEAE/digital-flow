import { Bot, LIMITS, PRESETS, newState } from './engine/bot.js';
import { DAY } from './engine/math.js';
import { CATEGORIES } from './engine/universe.js';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const usd = (x, d = Math.abs(x) < 100 ? 2 : 0) => (x < -0.004 ? '−$' : '$') + Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (x, d = 1) => `${x < 0 ? '−' : '+'}${Math.abs(x * 100).toFixed(d)}%`;
const price = x => '$' + (x >= 100 ? x.toLocaleString('en-US', { maximumFractionDigits: 0 }) : Number(x.toPrecision(4)).toString().includes('e') ? x.toFixed(10).replace(/0+$/, '') : Number(x.toPrecision(4)));
let live = false;
const date = (t, o = { day: 'numeric', month: 'short', year: 'numeric' }) => new Date(t).toLocaleDateString('en-US', live ? o : { ...o, timeZone: 'UTC' });
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

const PHASE = {
  hold: ['Holding coins', 'var(--sky)'], hunt: ['In cash, looking', 'var(--wait)'], cooling: ['Cooling off', 'var(--rest)'],
  asking: ['Waiting for your answer', 'var(--pink)'], goal: ['Goal reached', '#fff'], researching: ['Research only', 'var(--off)'],
};
const phaseOf = p => p.p === 'trading' || p.p === 'cooling' && p.in > 0 ? (p.in > 0.01 ? 'hold' : 'hunt') : p.p;

// ---- where the numbers come from ------------------------------------------

/** Past prices, run through the real engine inside this page. */
class Replay {
  constructor(days) { this.days = days; this.log = []; }
  begin(opts, start) {
    const bot = new Bot(newState(opts)), hist = {};
    for (let i = Math.max(0, start - LIMITS.keepHistory); i < start; i++) for (const [s, b] of Object.entries(this.days[i][1])) (hist[s] ??= []).push(b);
    bot.warm(hist); bot.s.t = this.days[start - 1][0]; bot.look(bot.s.t);
    Object.assign(this, { bot, opts, start, i: start });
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

let replay = null, view = null, status = null, playing = 0, speed = 10, showBtc = true, cat = 'all', kind = 'all', more = false, starts = [];

async function send(action) {
  if (!live) { replay.act(action); return; }
  const r = await fetch('api/action', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(action) }), j = await r.json();
  if (!r.ok) throw new Error(j.error);
  status = j;
}

// ---- drawing ---------------------------------------------------------------

function headline(v) {
  const n = v.positions.length, move = Math.abs(v.profit) < 0.5 ? 'Even' : `${v.profit > 0 ? 'Up' : 'Down'} ${usd(Math.abs(v.profit), 0)}`;
  if (live && status.progress && !v.series.length) return 'Reading the market';
  if (v.phase === 'asking') return `${move}, and asking before going on`;
  if (v.phase === 'goal') return `Goal reached. ${move}, safely in cash`;
  if (v.phase === 'researching') return `Research only. ${usd(v.equity, 0)} ${n ? 'being moved to cash' : 'resting in cash'}`;
  if (v.phase === 'cooling') return `${move}, cooling off until ${date(v.coolUntil, { day: 'numeric', month: 'short' })}`;
  if (n) return `${move}, holding ${plural(n, 'coin')}`;
  return v.mood.ok ? `${move}. Nothing worth buying today` : `${move}. Sitting out a falling market`;
}

function draw() {
  view = live ? status.view : replay.view();
  const v = view;
  $('say').textContent = headline(v);
  $('sub').textContent = `${usd(v.equity)} now, from ${usd(v.deposits, 0)} put in. The goal is ${usd(v.target, 0)}; at ${usd(v.floor, 0)} it stops and asks.`;
  $('mode').textContent = live
    ? status.progress ?? (status.error ? `Prices delayed: ${status.error}. Last update ${status.lastOk ? new Date(status.lastOk).toLocaleTimeString() : 'none yet'}` : `Live Kraken prices, practice money. ${new Date(status.lastOk).toLocaleTimeString()}`)
    : `Replay of real past prices, practice money. ${date(v.t)}`;
  drawControls(); drawAsk(v); drawChart(v); drawHolds(v); drawWatch(v); drawJournal(v); drawTrades(v);
}

function drawControls() {
  const html = live
    ? `${view.phase === 'researching' ? '<button class="main" data-do="resume">Switch trading on</button>' : '<button data-do="halt">Stop and sell everything</button>'}<button data-do="setup">New account</button>`
    : `<button class="main" data-do="play"${replay.waiting ? ' disabled' : ''}>${playing ? 'Pause' : replay.done ? 'Play from the start' : 'Play'}</button>
       <button data-do="day"${replay.waiting || replay.done ? ' disabled' : ''}>Next day</button>
       <button data-do="end"${replay.waiting || replay.done ? ' disabled' : ''}>Skip ahead</button>
       <select id="speed" aria-label="Playing speed">${[[3, 'Slow'], [10, 'Steady'], [40, 'Fast']].map(([n, l]) => `<option value="${n}"${n === speed ? ' selected' : ''}>${l}</option>`).join('')}</select>
       <button data-do="setup">Change setup</button>${replay.log.length ? '<button data-do="undo">Undo my last answer</button>' : ''}`;
  if ($('controls').dataset.now !== html) { const f = document.activeElement?.dataset?.do; $('controls').innerHTML = html; $('controls').dataset.now = html; if (f) $('controls').querySelector(`[data-do=${f}]`)?.focus(); }
}

function drawAsk(v) {
  const box = $('ask'), r = v.request, key = r ? `${r.id}:${r.amount}:${r.sold}:${r.ready}` : v.phase === 'goal' ? `goal${v.goalsMet}` : '';
  box.hidden = !key;
  if (box.dataset.now === key) return;
  box.dataset.now = key; box.classList.toggle('banked', !r);
  if (r) box.innerHTML = `<div class="two"><div>
      <h2>${r.amount ? `May I use ${usd(r.amount, 0)} more?` : 'I have reached your spending ceiling'}</h2>
      <p>I am down ${usd(v.stake - v.equity, 0)} on the ${usd(v.stake, 0)} I was working with, which is my loss limit. ${r.sold ? 'Everything is sold, so nothing is at risk while you decide.' : 'I am selling everything at the next price.'} I keep researching either way.</p>
      ${r.amount ? '' : `<p>You said ${usd(v.maxTotal, 0)} was the most you would ever put in, so I will not ask for more.</p>`}
      <div class="row">${r.amount ? `<label>Amount <input id="more" type="number" inputmode="decimal" min="1" max="${v.capLeft}" step="any" value="${r.amount}"></label><button class="main" data-answer="approve">Approve</button>` : ''}
      <button data-answer="continue">Trade with what is left</button><button data-answer="research">No, only research</button></div><p class="err" role="alert"></p></div>
      <ul><li>My advice<b>${esc(r.advice)}</b></li><li>Left in cash<b>${usd(v.equity)}</b></li><li>Trades so far<b>${plural(r.wins, 'win')}, ${r.losses} ${r.losses === 1 ? 'loss' : 'losses'}</b></li>
      <li>Passing my checks now<b>${r.ready.length ? esc(r.ready.slice(0, 8).join(', ')) : 'No coins'}</b></li><li>Still allowed by your ceiling<b>${usd(v.capLeft, 0)}</b></li></ul></div>`;
  else if (key) box.innerHTML = `<h2>${usd(v.equity, 0)} banked. What next?</h2><p>I sold everything and stopped, so the gain cannot slip away. Set a new goal and I will start again from here.</p>
      <div class="row"><label>New goal, in percent <input id="next" type="number" inputmode="decimal" min="1" max="1000" step="any" value="${+(v.goal.pct * 100).toFixed(2)}"></label><button class="main" data-answer="goal">Keep going</button></div><p class="err" role="alert"></p>`;
}

const svg = $('chart');
let geo = null;
function drawChart(v) {
  const W = svg.clientWidth, H = svg.clientHeight, S = v.series;
  if (!W) return;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const last = S.at(-1);
  $('legend').innerHTML = `<span><i style="background:var(--sky)"></i>Coolhead <b>${usd(v.equity)}</b></span><label><input type="checkbox" id="btc"${showBtc ? ' checked' : ''}><span><i style="background:var(--btc)"></i>Same money left in bitcoin <b>${last?.b ? usd(last.b) : '–'}</b></span></label>`;
  $('phases').innerHTML = Object.entries(PHASE).map(([, [l, c]]) => `<span><i style="background:${c}"></i>${l}</span>`).join('');
  if (S.length < 2) { svg.innerHTML = `<text x="0" y="40">The line starts here after the first few prices.</text>`; geo = null; return; }
  const L = 58, R = 10, t0 = S[0].t, t1 = Math.max(last.t, live ? last.t : t0 + 60 * DAY), x = t => L + (t - t0) / (t1 - t0) * (W - L - R);
  const ribbon = 16, axis = 24, mid = Math.round(H * 0.15), gap = 34, topH = H - ribbon - axis - mid - gap * 2 - 12;
  let lo = Math.min(v.floor, v.target), hi = Math.max(v.floor, v.target);
  for (const p of S) { lo = Math.min(lo, p.v, showBtc && p.b || p.v); hi = Math.max(hi, p.v, showBtc && p.b || p.v); }
  const pad = (hi - lo) * 0.07; lo = Math.max(0, lo - pad); hi += pad;
  const y = n => 12 + (hi - n) / (hi - lo) * topH, y2 = 12 + topH + gap, y3 = y2 + mid + gap;
  const raw = (hi - lo) / 4, mag = 10 ** Math.floor(Math.log10(raw)), tick = [1, 2, 2.5, 5, 10].map(m => m * mag).find(m => m >= raw);
  const stride = Math.max(1, Math.floor(S.length / (W * 1.5))), pts = S.filter((_, i) => i % stride === 0 || i === S.length - 1);
  const line = f => pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.t).toFixed(1)} ${f(p).toFixed(1)}`).join('');
  let g = '';
  for (let n = Math.ceil(lo / tick) * tick; n < hi; n += tick) g += `<line x1="${L}" x2="${W - R}" y1="${y(n)}" y2="${y(n)}" stroke="#1b3d5f"/><text x="${L - 10}" y="${y(n) + 4}" text-anchor="end">${n >= 1e4 ? `$${+(n / 1e3).toFixed(1)}K` : usd(n, 0)}</text>`;
  const ref = (n, label, below) => `<line x1="${L}" x2="${W - R}" y1="${y(n)}" y2="${y(n)}" stroke="var(--soft)" stroke-width="1.5" stroke-dasharray="6 4"/><text class="on" x="${L + 6}" y="${y(n) + (below ? 17 : -7)}" stroke="var(--sea)" stroke-width="4" paint-order="stroke">${label}</text>`;
  g += ref(v.target, `Goal ${usd(v.target, 0)}`) + ref(v.floor, `Stop and ask ${usd(v.floor, 0)}`, true);
  if (showBtc && last.b) g += `<path d="${line(p => y(p.b ?? p.d))}" fill="none" stroke="var(--btc)" stroke-width="2" stroke-linejoin="round"/>`;
  g += `<path d="${line(p => y(p.v))}" fill="none" stroke="var(--sky)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${x(last.t)}" cy="${y(last.v)}" r="5" fill="var(--sky)" stroke="var(--sea)" stroke-width="2"/>`;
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
  const by = new Map(); for (const p of v.series) by.set(date(p.t, live ? { day: 'numeric', month: 'short', year: 'numeric' } : { month: 'short', year: 'numeric' }), p);
  $('months').innerHTML = `<thead><tr><th>End of</th><th>Coolhead</th><th>Bitcoin</th><th>In the market</th></tr></thead><tbody>${[...by].reverse().map(([m, p]) => `<tr><td>${m}</td><td>${usd(p.v, 0)}</td><td>${p.b ? usd(p.b, 0) : '–'}</td><td>${(p.in / p.v * 100).toFixed(0)}%</td></tr>`).join('')}</tbody>`;
}

let at = null;
function point(i) {
  if (!geo || i === null) { $('tip').hidden = true; $('cross')?.setAttribute('visibility', 'hidden'); at = null; return; }
  at = Math.max(0, Math.min(geo.S.length - 1, i));
  const p = geo.S[at], x = geo.x(p.t), c = $('cross');
  c.setAttribute('x1', x); c.setAttribute('x2', x); c.setAttribute('visibility', 'visible');
  $('tip').innerHTML = `<strong>${live ? new Date(p.t).toLocaleString() : date(p.t)}</strong><div>Coolhead<b>${usd(p.v)}</b></div>${p.b ? `<div>Bitcoin<b>${usd(p.b)}</b></div>` : ''}<div>In the market<b>${(p.in / p.v * 100).toFixed(0)}%</b></div><div>${PHASE[phaseOf(p)][0]}</div>`;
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
    const lo = Math.min(p.stop, p.price), hi = Math.max(p.high, p.entry, p.price) * 1.01, at = n => ((n - lo) / (hi - lo) * 100).toFixed(1);
    return `<div class="hold"><div><span><strong>${esc(p.sym)}</strong><span class="tag">${CATEGORIES[p.cat].label}</span></span><span><strong>${usd(p.value)}</strong> <span class="tag">${pct(p.pnl / p.cost)}</span></span></div>
      <div class="track"><i style="left:0;width:${at(p.price)}%"></i><u style="left:${at(p.entry)}%" title="Bought at ${price(p.entry)}"></u></div>
      <div class="ends"><span>Sells at ${price(p.stop)}</span><span>Bought at ${price(p.entry)}</span><span>Now ${price(p.price)}</span></div>${leaving.has(p.sym) ? '<p class="fine">Selling at the next price.</p>' : ''}</div>`;
  }).join('') || `<p>Nothing right now. ${usd(v.cash)} is in cash.</p>`;
  if (v.positions.length) $('holds').innerHTML += `<p class="fine">${usd(v.cash)} in cash. The bar runs from the price where it sells to the highest price seen. The white mark is what it paid.</p>`;
  if (buying.length) $('holds').innerHTML += `<p class="fine">Buying at the next price: ${buying.map(o => `${esc(o.sym)} (${usd(o.cost, 0)})`).join(', ')}.</p>`;
}

function drawWatch(v) {
  const list = v.research.filter(r => cat === 'all' || r.cat === cat), ok = v.research.filter(r => r.ok).length;
  $('mood').textContent = !v.research.length ? 'Fetching price history.' : `${v.mood.ok ? 'Friendly market' : 'Unfriendly market, so no buying'}: bitcoin is ${Math.abs(v.mood.gap * 100).toFixed(0)}% ${v.mood.gap > 0 ? 'above' : 'below'} its 100-day average. ${ok} of ${plural(v.research.length, 'coin')} ${ok === 1 ? 'passes' : 'pass'} every check.`;
  $('cats').innerHTML = [['all', 'All'], ...Object.entries(CATEGORIES).map(([k, c]) => [k, c.label + (k === 'bitcoin' ? '' : 's')])].filter(([k]) => k === 'all' || v.research.some(r => r.cat === k)).map(([k, l]) => `<button type="button" data-cat="${k}" aria-pressed="${k === cat}">${l}</button>`).join('');
  $('watch').innerHTML = list.slice(0, more ? 99 : 7).map(r => `<div class="coin${r.ok ? ' yes' : ''}"><span><strong>${esc(r.sym)}</strong><span class="tag">${price(r.price)}${r.month === null ? '' : `, ${pct(r.month, 0)} in 30 days`}</span></span><span class="meter" title="Score ${r.score} of 100"><i style="width:${r.score}%"></i></span><b>${r.score}</b><p>${esc(r.why)}</p></div>`).join('') + (list.length > 7 ? `<button type="button" data-more>${more ? 'Show fewer' : `Show all ${list.length}`}</button>` : '');
}

const TRADES = ['buy', 'win', 'loss', 'skip'];
function drawJournal(v) {
  $('kinds').innerHTML = [['all', 'Everything'], ['trades', 'Trades'], ['big', 'Big decisions']].map(([k, l]) => `<button type="button" data-kind="${k}" aria-pressed="${k === kind}">${l}</button>`).join('');
  const list = v.journal.filter(j => kind === 'all' || (kind === 'trades') === TRADES.includes(j.kind)).slice(-60).reverse();
  $('journal').innerHTML = list.map(j => `<li><time>${date(j.t)}</time><span class="${TRADES.includes(j.kind) ? '' : 'big'}">${esc(j.text)}</span></li>`).join('') || '<li><span>Nothing to report yet.</span></li>';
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
  ['It bets small', `One bad trade should cost about 1.5% of the account on Balanced. Meme coins are capped at ${CATEGORIES.meme.maxEach * 100}% each and ${CATEGORIES.meme.maxGroup * 100}% together.`],
  ['It walks away', `After ${LIMITS.losingStreak} losses in a row, or a ${LIMITS.badDay * 100}% drop in a day, it stops buying for ${LIMITS.coolDays} days. After a bigger dip it halves its bets.`],
  ['It asks before using your money', `At its loss limit (12% on Balanced) it sells everything and asks. It cannot add cash itself, or go past the ceiling you set.`],
].map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');

function drawProof(r) {
  const s = r.studies['busiest30-balanced'], list = r.studies['watchlist-balanced'], n = s.runs, box = $('proof');
  const parts = [['Reached +25%', s.goal, '#0a2540', '#fff'], ['Neither within a year', s.neither, '#2f6a97', '#fff'], ['Hit the loss limit', s.limit, '#c21a50', '#fff']];
  const rows = ['careful', 'balanced', 'bold'].map(k => [PRESETS[k].label, r.studies[`busiest30-${k}`]]);
  box.innerHTML = `<h2>Tried from ${n} starting months, it reached its goal in ${s.goal} and hit its loss limit in ${s.limit}</h2>
    <div class="split" role="img" aria-label="${parts.map(p => `${p[0]}: ${p[1]} of ${n}`).join('. ')}">${parts.filter(p => p[1]).map(([l, c, bg, fg]) => `<i style="flex:${c} 0 0;background:${bg};color:${fg}" title="${l}: ${c} of ${n}">${c / n > 0.06 ? c : ''}</i>`).join('')}</div>
    <div class="keys">${parts.map(([l, , bg]) => `<span><i style="background:${bg}"></i>${l}</span>`).join('')}</div>
    <div class="pairs"><div><strong>${pct(s.medianRet)}</strong>Typical result for Coolhead</div><div><strong>${pct(s.medianBtc)}</strong>Typical result for just holding bitcoin over the same days</div><div><strong>${pct(s.worstRet, 0)}</strong>Coolhead's worst result</div><div><strong>${pct(s.worstBtc, 0)}</strong>Bitcoin's worst result</div></div>
    <div class="scroll"><table><thead><tr><th>Caution</th><th>Goal</th><th>Neither</th><th>Loss limit</th><th>Typical</th><th>Made money</th></tr></thead><tbody>${rows.map(([l, x]) => `<tr><td>${l}</td><td>${x.goal}</td><td>${x.neither}</td><td>${x.limit}</td><td>${pct(x.medianRet)}</td><td>${x.profitable} of ${x.runs}</td></tr>`).join('')}</tbody></table></div>
    <p>Each run started on the first of a month, from ${date(s.rows[0].start, { month: 'long', year: 'numeric' })} to ${date(s.rows.at(-1).start, { month: 'long', year: 'numeric' })}, and lasted up to a year. The owner said no to more cash every time. Coins were the 30 busiest on Binance at that moment, including ones that later died. Each buy and sell paid a ${(r.fee * 100).toFixed(1)}% fee plus a worse price. The runs overlap, so they are not ${n} independent tests.</p>
    <p>With today's hand-picked watchlist instead, it reached the goal in ${list.goal} of ${list.runs}. That number flatters it, because those coins were chosen knowing they survived. The replay above uses that same watchlist, so read it with the same doubt. Past prices do not promise anything.</p>`;
  box.hidden = false;
}

// ---- buttons ---------------------------------------------------------------

function stop() { cancelAnimationFrame(playing); playing = 0; }
function play() {
  if (replay.done) replay.begin(replay.opts, replay.start), replay.log = [];
  let owed = 0, before = performance.now();
  const frame = now => {
    owed += Math.min(0.25, (now - before) / 1000) * speed; before = now;
    let moved = false;
    while (owed >= 1) { owed--; if (!replay.step()) { stop(); draw(); if (replay.waiting) $('ask').scrollIntoView({ block: 'nearest' }); return; } moved = true; }
    if (moved) draw();
    playing = requestAnimationFrame(frame);
  };
  playing = requestAnimationFrame(frame);
}

document.addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset;
  if (d.cat) { cat = d.cat; more = false; drawWatch(view); $('cats').querySelector(`[data-cat=${cat}]`)?.focus(); }
  else if (d.kind) { kind = d.kind; drawJournal(view); $('kinds').querySelector(`[data-kind=${kind}]`)?.focus(); }
  else if ('more' in d) { more = !more; drawWatch(view); $('watch').querySelector('[data-more]')?.focus(); }
  else if (d.answer) {
    const err = $('ask').querySelector('.err');
    try {
      await send(d.answer === 'goal' ? { type: 'goal', goalPct: Number($('next').value) / 100 } : { type: 'answer', choice: d.answer, ...(d.answer === 'approve' ? { amount: Number($('more').value) } : {}) });
      draw(); $('controls').querySelector('button:not(:disabled)')?.focus();
    } catch (x) { err.textContent = x.message; }
  } else if (d.do === 'play') { if (playing) stop(); else play(); draw(); }
  else if (d.do === 'day') { stop(); replay.step(); draw(); }
  else if (d.do === 'end') { stop(); replay.run(); draw(); }
  else if (d.do === 'undo') { stop(); replay.undo(); draw(); }
  else if (d.do === 'setup') { stop(); draw(); openSetup(); }
  else if (d.do === 'halt') { if (d.sure) { await send({ type: 'halt' }); draw(); } else { b.dataset.sure = 1; b.textContent = 'Press again to sell everything'; } }
  else if (d.do === 'resume') { await send({ type: 'resume' }); draw(); }
  else if (b.id === 'setupNo') $('setup').close();
  else if (b.id === 'copy') { try { await navigator.clipboard.writeText($('cmd').textContent); b.textContent = 'Copied'; } catch { b.textContent = 'Select the text to copy'; } setTimeout(() => { b.textContent = 'Copy'; }, 2000); }
});
document.addEventListener('change', e => { if (e.target.id === 'btc') { showBtc = e.target.checked; drawChart(view); $('btc').focus(); } if (e.target.id === 'speed') speed = Number(e.target.value); });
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

async function boot(saved) {
  try { const r = await fetch('api/state'); const j = /json/.test(r.headers.get('content-type')) ? await r.json() : null; if (j?.mode === 'live') { live = true; status = j; } } catch { /* no local server: replay */ }
  if (live) {
    draw();
    setInterval(async () => { try { status = await (await fetch('api/state')).json(); if (!document.querySelector('[data-sure]')) draw(); } catch { $('mode').textContent = 'The bot is not running. Start it again with npm start.'; } }, 5000);
  } else {
    try {
      const days = await prices(), idx = t => days.findIndex(d => d[0] >= t), end = days.at(-1)[0];
      starts = [[Math.max(121, idx(end - 364 * DAY)), 'The last 12 months']];
      for (let y = new Date(end).getUTCFullYear(); y >= 2020; y--) for (const [m, name] of [[6, 'July'], [0, 'January']]) { const i = idx(Date.UTC(y, m, 1)); if (i > 120 && i < days.length - 60) starts.push([i, `${name} ${y}`]); }
      replay = new Replay(days);
      replay.begin(saved?.opts ?? { startCash: 1000, goalPct: 0.25, maxTotal: 1500, preset: 'balanced' }, saved?.start < days.length ? saved.start : starts[0][0]);
      if (saved?.log) replay.rebuild(saved.log, saved.i); else replay.run();
      draw();
      self.claude?.hot?.snapshot(() => ({ opts: replay.opts, start: replay.start, i: replay.i, log: replay.log }));
    } catch (e) { $('say').textContent = 'The price history did not load'; $('sub').textContent = `${e.message}. Reload the page to try again.`; return; }
  }
  const sized = new ResizeObserver(() => view && drawChart(view)); sized.observe(svg);
  fetch('data/results.json').then(r => r.ok ? r.json() : null).then(r => r && drawProof(r)).catch(() => {});
}
const hot = self.claude?.hot;
if (hot?.ready) hot.ready(d => boot(d?.opts ? d : null)); else boot(hot?.data?.opts ? hot.data : null);

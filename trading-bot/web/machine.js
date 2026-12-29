// The bot drawn as a machine, in low-resolution pixel art. Every part shows something real:
//   hopper  the coins being researched          arch   the five checks, one lamp each
//   gate    bitcoin against its 100-day average  tubes  the coins held; the red pawl is the selling price and only climbs
//   tray    the cash                             robot  what the bot is doing
// It invents nothing: trades come from the journal, idle inspections from today's research.

const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const PAL = {
  steel: ['#0b1018', '#1b2434', '#2f3b55', '#4c5b7c', '#7d8dab', '#b9c7d8', '#eef4f8'],
  dark: ['#05090a', '#0d1518', '#18242a', '#2a3a42', '#455a63'],
  brass: ['#1d1708', '#463816', '#7a652a', '#b0964a', '#dcc67c', '#fbf0bd'],
  red: ['#2a0708', '#641315', '#a92425', '#e24a41', '#ff9b86'],
  mint: ['#06201a', '#0f4236', '#1f7a60', '#45c795', '#a5ffd9'],
  cash: ['#0c2413', '#1c4d27', '#347a3f', '#66b466', '#b6eba0'],
  bitcoin: ['#3a1c03', '#7d3f08', '#c96a10', '#f7931a', '#ffd08a'],
  major: ['#0c1f3d', '#1b417a', '#3470c0', '#6aabf1', '#cfe6ff'],
  ai: ['#20123f', '#43277f', '#7148c4', '#a487f0', '#e2d6ff'],
  meme: ['#3d0b25', '#7f1d50', '#c93c82', '#f27fb0', '#ffd3e6'],
  other: ['#062a2a', '#0f5654', '#1f8f88', '#4fcabb', '#c4fff3'],
};
const MINT = '#6ff0bd', DIM = '#23594a', CREAM = '#f4efd9', INK = '#12201c';
// 5x7 letters, one byte per column, top row in the lowest bit.
const FONT = Object.fromEntries(('0 3E5149453E 1 00427F4000 2 4261514946 3 2141454B31 4 1814127F10 5 2745454539 6 3C4A494930 7 0171090503 8 3649494936 9 064949291E A 7E1111117E B 7F49494936 C 3E41414122 D 7F4141221C ' +
  'E 7F49494941 F 7F09090901 G 3E4149497A H 7F0808087F I 00417F4100 J 2040413F01 K 7F08142241 L 7F40404040 M 7F020C027F N 7F0408107F O 3E4141413E P 7F09090906 Q 3E4151215E R 7F09192946 S 4649494931 T 01017F0101 ' +
  'U 3F4040403F V 1F2040201F W 3F4038403F X 6314081463 Y 0708700807 Z 6151494543 $ 242A7F2A12 % 2313086462 + 08083E0808 - 0808080808 . 0060600000 , 0050300000 : 0036360000 ? 0201510906 ! 00005F0000 / 2010080402').split(' ')
  .reduce((a, x, i, l) => i % 2 ? a : [...a, [x, l[i + 1].match(/../g).map(h => parseInt(h, 16))]], []));

/** Which lamp goes red for each verdict, and how to say it. */
const CHECKS = { new: [1, 'too new to judge'], peg: [1, 'tied to a currency'], thin: [1, 'too thinly traded'], trend: [2, 'no uptrend'], month: [3, 'down over the month'], high: [4, 'too far under its high'], stretch: [5, 'rising too fast'] };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), ease = k => k * k * (3 - 2 * k), lerp = (a, b, k) => a + (b - a) * k;
const signed = x => `${x < 0 ? '-' : '+'}$${Math.abs(x) < 100 ? Math.abs(x).toFixed(2) : Math.round(Math.abs(x))}`;

export function createMachine(canvas, caption) {
  const ctx = canvas.getContext?.('2d');
  if (!ctx) return { sync() {}, reset() {}, busy: () => false, pace() {}, toggle: () => false };
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let W = 0, H = 0, L = {}, back = null, view = null, running = !calm.matches, onScreen = true, rate = 1, last = 0, clock = 0, idleAt = 0, turn = 0, seen = 0, moving = 0;
  let utc = false, slots = Array(6).fill(null), actors = [], queue = [], sparks = [], floats = [], card = null, lamps = { lit: 0, red: 0 }, gate = 0, needle = 0, flip = 0, dust = [];
  const coins = new Map(), light = (lit, red = 0) => { lamps = { lit, red, until: clock + 0.6 }; };

  // ---- drawing tools -------------------------------------------------------
  const dot = (g, c, x, y, w = 1, h = 1) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), w, h); };
  /** Fill a shape pixel by pixel. `f` gives brightness 0-1, or -1 for a hole; in-between shades are dithered. */
  function shape(g, x, y, w, h, pal, f) {
    x = Math.round(x); y = Math.round(y);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const b = f((i + 0.5) / w, (j + 0.5) / h, i, j);
      if (b < 0) continue;
      const v = clamp(b, 0, 0.999) * (pal.length - 1), k = Math.floor(v);
      dot(g, pal[k + (v - k > (BAYER[((y + j) & 3) * 4 + ((x + i) & 3)] + 0.5) / 16 ? 1 : 0)], x + i, y + j);
    }
  }
  const round = u => { const a = (u - 0.32) * 1.5; return clamp(0.92 - a * a * 1.5, 0.05, 1); };   // light falling on a cylinder from the left
  const box = (g, x, y, w, h, pal, top = 0.75, low = 0.3) => { dot(g, '#020504', x - 1, y - 1, w + 2, h + 2); shape(g, x, y, w, h, pal, (u, v, i, j) => j === 0 ? 0.98 : i === 0 ? top + 0.1 : i === w - 1 || j === h - 1 ? 0.12 : lerp(top, low, v) - u * 0.12); };
  function text(g, s, x, y, c, k = 1) {
    x = Math.round(x);
    for (const ch of String(s).toUpperCase()) { const m = FONT[ch]; if (m) m.forEach((col, i) => { for (let r = 0; r < 7; r++) if (col >> r & 1) dot(g, c, x + i * k, y + r * k, k, k); }); x += (ch === ' ' ? 4 : 6) * k; }
  }
  const wide = (s, k = 1) => [...String(s)].reduce((n, ch) => n + (ch === ' ' ? 4 : 6), -1) * k;
  const layer = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });

  function coin(sym, cat) {
    const key = sym + cat;
    if (!coins.has(key)) {
      const c = layer(13, 13), g = c.getContext('2d'), pal = PAL[cat] ?? PAL.other;
      shape(g, 0, 0, 13, 13, pal, (u, v) => { const d = Math.hypot(u - 0.5, v - 0.5) * 2; return d > 1 ? -1 : d > 0.84 ? 0.12 : d > 0.7 ? 0.9 - (u + v) * 0.35 : 0.68 - (u + v - 1) * 0.35; });
      text(g, sym[0], 4, 3, '#0a0a0a'); text(g, sym[0], 4, 3, '#ffffff');
      coins.set(key, c);
    }
    return coins.get(key);
  }

  // ---- the parts that never move -------------------------------------------
  function build() {
    const narrow = canvas.clientWidth < 620;
    W = narrow ? 200 : 344; H = narrow ? 214 : 186;
    canvas.width = W; canvas.height = H; canvas.style.aspectRatio = `${W}/${H}`;
    const belt = narrow ? 92 : 78, tubes = narrow ? 106 : 204, step = narrow ? 15 : 22;
    L = { narrow, belt, spout: narrow ? 19 : 38, arch: narrow ? 52 : 102, gate: narrow ? 85 : 162, tube: i => tubes + i * step + 6, top: belt + 12, tall: narrow ? 68 : 56, tray: { x: tubes - 3, y: narrow ? 186 : 160, w: step * 6 + (narrow ? 0 : 2) }, bin: { x: narrow ? 46 : 90, y: narrow ? 184 : 158 }, bot: { x: narrow ? 8 : 22, y: narrow ? 160 : 134 }, tv: narrow ? { x: 36, y: 112, w: 62, h: 44 } : { x: 124, y: 98, w: 70, h: 46 } };
    back = layer(W, H);
    const g = back.getContext('2d');
    shape(g, 0, 0, W, H, ['#030706', '#06100d', '#0a1a15', '#10271f'], (u, v) => clamp(0.95 - Math.hypot(u - 0.5, (v - 0.55) * 0.9) * 1.5, 0, 1));
    for (const [x, y, a, b] of [[5, 28, 1, 1], [W - 6, 28, -1, 1], [5, H - 6, 1, -1], [W - 6, H - 6, -1, -1]]) { dot(g, DIM, a > 0 ? x : x - 7, y, 8, 1); dot(g, DIM, x, b > 0 ? y : y - 7, 1, 8); }
    // posts and belt frame
    for (const x of narrow ? [L.gate + 12] : [L.arch + 34, L.gate + 14]) shape(g, x, belt + 8, 4, H - belt - 16, PAL.dark, u => round(u) * 0.8);
    box(g, 8, belt + 1, W - 16, 8, PAL.steel, 0.5, 0.2);
    // hopper
    const hw = narrow ? 30 : 46, hh = narrow ? 24 : 26, hy = belt - 13 - hh - 7;
    shape(g, L.spout - hw / 2, hy, hw, hh, PAL.brass, (u, v) => { const half = lerp(0.5, 6.5 / hw, v); return Math.abs(u - 0.5) > half ? -1 : round((u - 0.5) / (half * 2) + 0.5) * (1 - v * 0.25); });
    shape(g, L.spout - 6, hy + hh, 13, 7, PAL.brass, u => round(u) * 0.8);
    dot(g, '#0a0803', L.spout - hw / 2 + 2, hy, hw - 4, 2);
    L.hop = { y: hy, w: hw };
    // arch with the five lamps
    box(g, L.arch - 15, belt - 38, 31, 14, PAL.steel, 0.72, 0.4);
    shape(g, L.arch - 15, belt - 24, 5, 24, PAL.steel, u => round(u)); shape(g, L.arch + 11, belt - 24, 5, 24, PAL.steel, u => round(u) * 0.8);
    // gate frame and dial
    shape(g, L.gate - 8, belt - 25, 3, 25, PAL.steel, u => round(u)); shape(g, L.gate + 6, belt - 25, 3, 25, PAL.steel, u => round(u) * 0.8);
    shape(g, L.gate - 9, belt - 45, 19, 19, PAL.steel, (u, v) => { const d = Math.hypot(u - 0.5, v - 0.5) * 2; return d > 1 ? -1 : d > 0.82 ? 0.9 - (u + v) * 0.4 : 0.03; });
    // the account's own screen, hung from the belt
    const m = L.tv; shape(g, m.x + 8, belt + 9, 3, m.y - belt - 9, PAL.dark, round); shape(g, m.x + m.w - 11, belt + 9, 3, m.y - belt - 9, PAL.dark, round);
    box(g, m.x, m.y, m.w, m.h, PAL.steel, 0.62, 0.28); dot(g, '#020605', m.x + 3, m.y + 3, m.w - 6, m.h - 6); for (let y = m.y + 14; y < m.y + m.h - 4; y += 8) for (let x = m.x + 4; x < m.x + m.w - 4; x += 3) dot(g, '#0f2a23', x, y);
    // the robot's platform, and its desk where there is room
    box(g, L.bot.x - 6, L.bot.y + 26, narrow ? 33 : 58, 6, PAL.steel, 0.55, 0.2); for (const x of narrow ? [L.bot.x + 8] : [L.bot.x, L.bot.x + 42]) shape(g, x, L.bot.y + 32, 4, H - L.bot.y - 40, PAL.dark, round);
    if (!narrow) box(g, L.bot.x + 29, L.bot.y + 13, 20, 13, PAL.steel, 0.7, 0.3);
    // tubes, with ratchet teeth down the left side
    for (let i = 0; i < 6; i++) {
      const x = L.tube(i) - 7;
      dot(g, '#020504', x - 1, L.top - 1, 16, L.tall + 2);
      shape(g, x, L.top, 14, L.tall, ['#07100f', '#0e1f1c', '#1a3832', '#3c6e63', '#a8e6d5'], (u, v, a) => a === 0 || a === 13 ? 0.62 : a === 11 ? 0.55 : 0.16 + (1 - v) * 0.1);
      for (let y = 3; y < L.tall - 2; y += 4) { dot(g, '#7a652a', x, L.top + y, 2, 1); dot(g, '#dcc67c', x, L.top + y + 1, 1, 1); }
    }
    // cash tray and reject bin
    box(g, L.tray.x, L.tray.y, L.tray.w, 15, PAL.steel, 0.5, 0.18); dot(g, '#030605', L.tray.x + 3, L.tray.y + 2, L.tray.w - 6, 9);
    box(g, L.bin.x, L.bin.y, narrow ? 24 : 30, 16, PAL.dark, 0.9, 0.4); text(g, 'NO', L.bin.x + (narrow ? 7 : 10), L.bin.y + 5, '#6f8a93');
    dust = Array.from({ length: 26 }, (_, i) => ({ x: (i * 73) % W, y: (i * 41) % H, s: 1 + i % 3 }));
  }

  // ---- moving things -------------------------------------------------------
  const level = (price, entry) => Math.tanh((price / entry - 1) * 2) / 2 + 0.5, inTube = f => L.top + L.tall - 14 - f * (L.tall - 16);
  /** Run a list of [seconds, during(k), after()] steps. */
  const act = (steps, busy = true) => actors.push({ steps, i: 0, t: 0, busy });
  const roll = (c, to, s) => { let from; return [s, k => { from ??= c.x; c.x = lerp(from, to, k); c.y = L.belt - 13; moving = clock + 0.1; }]; };
  const enter = c => [0.28, k => { c.x = L.spout - 6; c.y = lerp(L.belt - 24, L.belt - 13, k * k); }];
  const burst = (x, y, pal, n) => { for (let i = 0; i < n; i++) sparks.push({ x, y, vx: Math.cos(i * 2.4) * (18 + i % 5 * 9), vy: -30 - i % 7 * 11, t: 0, c: pal[2 + i % 3] }); };
  const when = e => e.past ? `Earlier, ${new Date(e.t).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}: ` : '';
  const say = s => { if (caption) caption.textContent = s; };

  function buy(e) {
    let i = slots.findIndex(s => s?.sym === e.sym); if (i < 0) i = slots.findIndex(s => !s); if (i < 0) return;
    slots[i] = { sym: e.sym, cat: e.cat, coming: true, at: 0.5, stop: 0.2 };
    const c = { x: L.spout - 6, y: 0, img: coin(e.sym, e.cat) };
    act([enter(c), roll(c, L.arch - 6, 0.4), [0.5, k => light(Math.ceil(k * 5))], roll(c, L.gate - 6, 0.3), roll(c, L.tube(i) - 6, 0.25 + i * 0.06),
      [0.3, k => { c.y = lerp(L.belt - 13, inTube(0.5), k * k); }, () => { if (slots[i]) slots[i].coming = false; burst(L.tube(i), L.top + 4, PAL.mint, 6); }]].map(s => [s[0], k => { s[1](k); c.show = true; }, s[2]]));
    actors.at(-1).coin = c;
    say(`${when(e)}Buys ${e.sym}. All five lamps are lit and the gate is open.`);
  }

  function sell(e) {
    let i = slots.findIndex(s => s?.sym === e.sym); if (i < 0) { i = slots.findIndex(s => !s); if (i < 0) i = 0; slots[i] = { sym: e.sym, cat: e.cat, at: 0.5, stop: 0.45 }; }
    const s = slots[i], good = e.kind === 'win', c = { x: L.tube(i) - 6, y: inTube(s.at), img: coin(e.sym, e.cat) }, from = c.y;
    s.coming = false; s.leaving = true;
    act([[0.35, k => { s.blink = k * 6 % 1 > 0.4; }, () => { slots[i] = null; c.show = true; }], [0.32, k => { c.y = lerp(from, L.tray.y - 4, k * k); }, () => { c.show = false; burst(L.tube(i), L.tray.y, good ? PAL.cash : PAL.red, good ? 22 : 9); if (e.pnl !== undefined) floats.push({ s: signed(e.pnl), x: L.tube(i), y: L.tray.y - 12, t: 0, c: good ? '#b6eba0' : '#ff9b86' }); }], [0.45, () => {}]]);
    actors.at(-1).coin = c;
    const why = e.text?.split('): ')[1] ?? '', stopped = /stop/.test(why) && !/you/.test(why);
    say(`${when(e)}Sells ${e.sym} for a ${good ? 'gain' : 'loss'}${e.pct === undefined ? '' : ` of ${Math.abs(e.pct * 100).toFixed(1)}%`}. ${stopped ? `The price fell to the red pawl${good ? ', which had already climbed past what it paid' : ', so the tube let go'}.` : why ? `Reason: ${why}` : ''}`);
  }

  /** Nothing to trade: show one real inspection from today's research. */
  function inspect(r) {
    const [red, why] = CHECKS[r.code] ?? [0], c = { x: 0, y: 0, img: coin(r.sym, r.cat), show: true }, end = L.bin.x + (L.narrow ? 6 : 9);
    const steps = [enter(c), roll(c, L.arch - 6, 0.7), [red ? red * 0.16 : 0.8, k => light(red ? Math.floor(k * (red - 0.01)) : Math.ceil(k * 5))]];
    if (red) steps.push([0.4, () => light(red - 1, red)], [0.55, k => { flip = 1 - Math.abs(k - 0.3) * 1.6; c.x = lerp(L.arch - 6, end, k); c.y = L.belt - 13 - Math.sin(k * Math.PI) * 16 + k * k * (L.bin.y - L.belt + 10); }]);
    else steps.push(roll(c, L.gate - 20, 0.5), [1.6, k => { c.y = L.belt - 13; c.x = L.gate - 20 + (k < 0.15 ? Math.sin(k * 40) : 0); }], [0.5, k => { c.show = k * 8 % 1 > 0.5; }]);
    act(steps, false); actors.at(-1).coin = c;
    say(red ? `Looks at ${r.sym}. Lamp ${red} goes red: ${why}.` : `${r.sym} lights all five lamps, but the gate is shut while bitcoin is below its 100-day average.`);
  }

  function start(e) {
    if (e.kind === 'buy') buy(e); else if (e.kind === 'win' || e.kind === 'loss') sell(e);
    else if (e.kind === 'skip') { say(`Lets ${e.sym ?? 'a coin'} go. It jumped too far to chase.`); act([[0.6, () => light(4, 5)]]); }
    else if (e.kind === 'cool' && /days off/.test(e.text)) { say(e.text); show(['TAKING', 'A BREAK'], 1.4); }
    else if (e.kind === 'goal' && /reached/.test(e.text)) { say(e.text); show(['GOAL', 'REACHED'], 2); for (let i = 0; i < 6; i++) burst(L.tray.x + i * L.tray.w / 6, L.tray.y, PAL.cash, 14); }
    else if (e.kind === 'ask') { say(e.text); show(['MAY I', 'GO ON?'], 2); }
  }
  const show = (lines, s) => act([[s, () => { card = lines; }, () => { card = null; }]]);

  // ---- one frame -----------------------------------------------------------
  function update(dt) {
    clock += dt; if (clock > (lamps.until ?? 0)) lamps = { lit: 0, red: 0 };
    flip = Math.max(0, flip - dt * 4);
    if (queue.length > 14) queue.splice(0, queue.length - 14);
    const waiting = actors.filter(a => a.busy);
    if (queue.length && (!waiting.length || queue[0].kind === 'buy' && waiting.every(a => a.coin && a.steps.length === 6) && waiting.at(-1).i > 1)) start(queue.shift());
    for (const a of actors) { a.t += dt; while (a.i < a.steps.length) { const [s, during, after] = a.steps[a.i], k = clamp(a.t / s, 0, 1); during(ease(k)); if (k < 1) break; after?.(); a.t -= s; a.i++; } }
    actors = actors.filter(a => a.i < a.steps.length);
    for (const p of sparks) { p.t += dt; p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 150 * dt; } sparks = sparks.filter(p => p.t < 0.8);
    for (const f of floats) f.t += dt; floats = floats.filter(f => f.t < 1.3);
    if (view) {
      gate += ((view.mood.ok ? 1 : 0) - gate) * Math.min(1, dt * 5); needle += (clamp(view.mood.gap * 3, -1, 1) - needle) * Math.min(1, dt * 4);
      if (!actors.some(a => a.busy) && !queue.length) settle();
      for (const s of slots) { const p = s && view.positions.find(x => x.sym === s.sym); if (p) { s.at += (level(p.price, p.entry) - s.at) * Math.min(1, dt * 6); s.stop += (level(p.stop, p.entry) - s.stop) * Math.min(1, dt * 6); } }
      if (!actors.length && !queue.length && clock > idleAt) {
        idleAt = clock + 1.1;
        const list = view.phase === 'trading' || view.phase === 'cooling' || view.phase === 'researching' ? view.research.filter(r => CHECKS[r.code] || r.ok && !view.mood.ok) : [];
        if (list.length) inspect(list[turn++ * 7 % list.length]);
      }
    }
  }
  /** With nothing in motion, the tubes match the account exactly. */
  function settle() {
    const want = view.positions.map(p => p.sym);
    slots = slots.map(s => s && want.includes(s.sym) ? { ...s, coming: false, leaving: false } : null);
    for (const p of view.positions) if (!slots.some(s => s?.sym === p.sym)) { const i = slots.findIndex(s => !s); if (i >= 0) slots[i] = { sym: p.sym, cat: p.cat, at: level(p.price, p.entry), stop: level(p.stop, p.entry) }; }
  }

  function robot(g, x, y) {
    const phase = view?.phase, hop = phase === 'goal' ? Math.round(Math.abs(Math.sin(clock * 6)) * 3) : 0; y -= hop;
    shape(g, x + 4, y + 20, 4, 6 + hop, PAL.dark, round); shape(g, x + 13, y + 20, 4, 6 + hop, PAL.dark, round);
    box(g, x + 2, y + 13, 17, 9, PAL.steel, 0.7, 0.35); dot(g, view?.mood.ok ? '#45c795' : '#e24a41', x + 9, y + 16, 3, 3);
    box(g, x, y, 21, 12, PAL.steel, 0.9, 0.55); dot(g, '#04100c', x + 3, y + 3, 15, 6);
    const blink = clock % 3.4 > 3.25, eye = phase === 'asking' ? '#ff9b86' : phase === 'cooling' ? '#9fdcff' : MINT;
    if (phase === 'trading' && !view.mood.ok) { dot(g, '#000', x + 3, y + 4, 6, 3); dot(g, '#000', x + 12, y + 4, 6, 3); dot(g, '#6a8a9a', x + 4, y + 4, 2, 1); dot(g, '#6a8a9a', x + 13, y + 4, 2, 1); dot(g, '#000', x + 9, y + 4, 3, 1); }   // sunglasses: calmly waiting
    else { dot(g, eye, x + 5, y + (blink ? 6 : 4), 3, blink ? 1 : 3); dot(g, eye, x + 13, y + (blink ? 6 : 4), 3, blink ? 1 : 3); }
    if (phase === 'cooling') { shape(g, x + 5, y - 5, 11, 5, ['#4d8fb8', '#9fdcff', '#ffffff'], (u, v) => Math.abs(u - 0.5) * 2 > v + 0.35 ? -1 : 1 - u * 0.8); }
    else { dot(g, '#7d8dab', x + 10, y - 4, 1, 4); dot(g, phase === 'asking' && clock % 0.6 < 0.3 ? '#ff5c5c' : '#dcc67c', x + 9, y - 6, 3, 3); }
    const up = phase === 'asking' || phase === 'goal'; dot(g, '#7d8dab', x + 20, y + (up ? 5 : 14), 2, 9); dot(g, '#b9c7d8', x + 20, y + (up ? 3 : 22), 3, 3); dot(g, '#7d8dab', x - 1, y + 14, 2, 9);
  }

  function paint() {
    const g = ctx, v = view; g.imageSmoothingEnabled = false; g.drawImage(back, 0, 0);
    for (const d of dust) dot(g, d.s > 2 ? '#2c5a4c' : '#173a30', (d.x + clock * d.s * 2) % W, (d.y + Math.sin(clock * 0.4 + d.x) * 3 + H) % H);
    // readouts
    const bw = L.narrow ? 59 : 104, mid = W - 2 * bw - 20, frame = (x, w) => { dot(g, MINT, x, 6, w, 1); dot(g, MINT, x, 21, w, 1); dot(g, MINT, x, 6, 1, 16); dot(g, MINT, x + w - 1, 6, 1, 16); };
    frame(5, bw); frame(W - 5 - bw, bw);
    if (v) {
      const when = new Date(v.t ?? 0), day = when.toLocaleDateString('en-US', { ...(utc ? { timeZone: 'UTC' } : {}), month: 'short', day: 'numeric', ...(L.narrow ? {} : { year: 'numeric' }) }), held = v.positions.length;
      text(g, day, 5 + Math.round((bw - wide(day)) / 2), 10, MINT);
      const state = { asking: 'ASKING', goal: 'BANKED', cooling: 'COOLING', researching: 'STOPPED' }[v.phase] ?? (held ? `${held} HELD` : v.mood.ok ? 'LOOKING' : 'WAITING');
      text(g, state, W - 5 - bw + Math.round((bw - wide(state)) / 2), 10, v.phase === 'asking' && clock % 0.8 < 0.4 ? '#ff9b86' : MINT);
      const n = Math.floor(mid / 5), full = clamp((v.equity - v.floor) / Math.max(1, v.target - v.floor), 0, 1);   // from the loss limit to the goal
      for (let i = 0; i < n; i++) { const h = 3 + Math.round(i / n * 11); dot(g, i / n <= full ? MINT : DIM, bw + 11 + i * 5, 21 - h, 3, h); }
    }
    // hopper contents, spout glow
    for (let i = 0; i < 5; i++) { const r = v?.research[(i * 3 + Math.floor(clock / 4)) % Math.max(1, v.research.length)]; if (r) g.drawImage(coin(r.sym, r.cat), 0, 0, 13, 8, Math.round(L.spout - L.hop.w / 2 + 3 + i * (L.hop.w - 18) / 4), L.hop.y - 7 + Math.round(Math.sin(clock * 2 + i) * 0.8), 13, 8); }
    // belt
    const run = clock < moving ? clock * 34 : 0;
    dot(g, '#0a0f12', 8, L.belt - 1, W - 16, 4); for (let x = 0; x < W - 18; x += 6) dot(g, '#3a4c55', 9 + (x + run) % (W - 18), L.belt - 1, 3, 1);
    for (let x = 14; x < W - 10; x += 18) { shape(g, x - 3, L.belt + 2, 7, 7, PAL.steel, (u, w) => { const d = Math.hypot(u - 0.5, w - 0.5) * 2; return d > 1 ? -1 : 0.85 - (u + w) * 0.4; }); const a = run / 3.5; dot(g, '#0b1018', x + Math.cos(a) * 2, L.belt + 5 + Math.sin(a) * 2); }
    // lamps, scanning light
    for (let i = 0; i < 5; i++) { const on = i < lamps.lit, bad = lamps.red === i + 1; dot(g, bad ? '#ff5c4d' : on ? MINT : '#16302a', L.arch - 12 + i * 5, L.belt - 33, 4, 4); if (bad || on) dot(g, '#ffffff', L.arch - 12 + i * 5, L.belt - 33, 1, 1); }
    if (lamps.lit || lamps.red) for (let y = L.belt - 24; y < L.belt - 1; y += 2) dot(g, lamps.red ? '#7a2520' : '#1f7a60', L.arch - 9 + (y + Math.floor(clock * 20)) % 4, y, 19, 1);
    if (flip > 0) dot(g, '#dcc67c', L.arch + 9 - flip * 8, L.belt - 6, 8, 3);
    // the weather gate
    const drop = Math.round((1 - gate) * 22); for (let y = 0; y < drop; y++) for (let x = 0; x < 11; x++) dot(g, (x + y >> 2) % 2 ? '#e24a41' : '#f4efd9', L.gate - 5 + x, L.belt - 24 + y);
    const na = -Math.PI / 2 + needle * 1.2; for (let r = 0; r < 7; r++) dot(g, v?.mood.ok ? MINT : '#ff7a66', L.gate + Math.cos(na) * r, L.belt - 36 + Math.sin(na) * r); dot(g, '#fbf0bd', L.gate - 1, L.belt - 37, 2, 2);
    // tubes
    slots.forEach((s, i) => {
      if (!s) return;
      const x = L.tube(i); if (!s.coming && !(s.leaving && s.blink)) g.drawImage(coin(s.sym, s.cat), x - 6, Math.round(inTube(s.at)));
      const py = Math.round(inTube(s.stop) + 13); if (!s.coming) { dot(g, '#e24a41', x - 7, py, 5, 2); dot(g, '#ff9b86', x - 7, py, 3, 1); dot(g, '#a92425', x + 2, py, 5, 2); }
      if (!L.narrow) text(g, s.sym.slice(0, 3), x - Math.floor(wide(s.sym.slice(0, 3)) / 2), L.top + L.tall + 4, '#8fb8ab');
    });
    // the screen: what the account is worth, and its line
    if (v) {
      const m = L.tv, pts = v.series.slice(-240), n = m.w - 10, all = pts.map(p => p.v), lo = Math.min(...all, v.stake * 0.98), hi = Math.max(...all, v.stake * 1.02), at = x => m.y + m.h - 6 - (x - lo) / (hi - lo) * (m.h - 22);
      text(g, `$${Math.round(v.equity).toLocaleString('en-US')}`, m.x + 6, m.y + 5, MINT);
      for (let i = 0, was = null; i < n && pts.length; i++) { const y = Math.round(at(pts[Math.min(pts.length - 1, Math.floor(i / n * pts.length))].v)); dot(g, MINT, m.x + 5 + i, was === null ? y : Math.min(y, was), 1, Math.max(1, Math.abs(y - (was ?? y)))); was = y; }
      if (clock % 1 < 0.6 && pts.length) dot(g, '#ffffff', m.x + 4 + n, at(all.at(-1)) - 1, 2, 2);
    }
    // the desk: a lever that opens the gate, and lights that follow the belt
    if (!L.narrow) { const x = L.bot.x + 39, y = L.bot.y + 13, a = lerp(-0.9, 0.9, gate); for (let r = 0; r < 9; r++) dot(g, '#b9c7d8', x + Math.sin(a) * r, y - Math.cos(a) * r, 2, 1); dot(g, '#e24a41', x + Math.sin(a) * 9 - 1, y - Math.cos(a) * 9 - 1, 4, 3); for (let i = 0; i < 3; i++) dot(g, (Math.floor(clock * 3) + i) % 3 === 0 && clock < moving + 0.6 ? MINT : '#1a3b32', x - 7 + i * 5, y + 5, 3, 2); }
    // cash
    const notes = v ? Math.round(clamp(v.cash / Math.max(1, v.equity), 0, 1) * Math.floor((L.tray.w - 8) / 7)) : 0;
    for (let i = 0; i < notes; i++) shape(g, L.tray.x + 4 + i * 7, L.tray.y + 3, 6, 8, PAL.cash, (u, w, a, b) => b % 3 === 2 ? 0.1 : 0.8 - u * 0.3);
    robot(g, L.bot.x, L.bot.y);
    const sign = card ?? (!actors.length && !queue.length ? v?.phase === 'asking' ? (v.request?.amount ? ['MAY I USE', `$${v.request.amount} MORE?`] : ['WHAT', 'NEXT?']) : v?.phase === 'goal' && !v.positions.length ? ['GOAL', 'REACHED'] : null : null);
    for (const a of actors) if (a.coin?.show) g.drawImage(a.coin.img, Math.round(a.coin.x), Math.round(a.coin.y));
    for (const p of sparks) dot(g, p.c, p.x, p.y, p.t < 0.4 ? 2 : 1, p.t < 0.4 ? 2 : 1);
    for (const f of floats) { const x = clamp(f.x - wide(f.s) / 2, 4, W - wide(f.s) - 4), y = Math.round(f.y - f.t * 16); dot(g, '#04100c', x - 2, y - 2, wide(f.s) + 4, 11); text(g, f.s, x, y, f.c); }
    if (sign) { const w = Math.max(...sign.map(s => wide(s, 2))) + 20, h = sign.length * 18 + 12, x = Math.round((W - w) / 2), y = L.belt - 8; dot(g, '#0a0f0d', x + 3, y + 3, w, h); dot(g, CREAM, x, y, w, h); dot(g, '#c9c2a4', x, y + h - 2, w, 2); sign.forEach((s, i) => text(g, s, x + Math.round((w - wide(s, 2)) / 2), y + 8 + i * 18, i ? '#c8432f' : INK, 2)); }
    for (let y = 1; y < H; y += 3) { g.globalAlpha = 0.1; dot(g, '#000', 0, y, W, 1); } g.globalAlpha = 1;
  }

  function frame(now) {
    requestAnimationFrame(frame);
    if (!running || !onScreen || document.hidden || now - last < 40) { if (now - last > 400) last = now; return; }
    const dt = Math.min(0.1, (now - last) / 1000); last = now;
    update(dt * rate); paint();
  }
  const shape0 = new ResizeObserver(() => { if (canvas.clientWidth && (canvas.clientWidth < 620) !== L.narrow) { build(); paint(); } }); shape0.observe(canvas);
  if (self.IntersectionObserver) { const watch = new IntersectionObserver(l => { onScreen = l.at(-1).isIntersecting; }); watch.observe(canvas); }
  build(); requestAnimationFrame(frame);

  return {
    /** Tell the machine about the account. New journal lines become movements. */
    sync(v, inUtc = utc) {
      view = v; utc = inUtc;
      const fresh = v.journal.filter(j => j.id > seen); seen = v.journal.at(-1)?.id ?? seen;
      if (running) queue.push(...fresh.map(j => ({ cat: v.positions.find(p => p.sym === j.sym)?.cat ?? v.trades.findLast(t => t.sym === j.sym)?.cat ?? 'other', ...j }))); else { settle(); gate = v.mood.ok ? 1 : 0; needle = clamp(v.mood.gap * 3, -1, 1); paint(); }
    },
    /** Another account or another moment: show it as it is, with no catching up. */
    reset(v, inUtc = utc) { view = v; utc = inUtc; seen = v.journal.at(-1)?.id ?? 0; actors = []; queue = []; sparks = []; floats = []; card = null; slots = Array(6).fill(null); settle(); gate = v.mood.ok ? 1 : 0; needle = clamp(v.mood.gap * 3, -1, 1); lamps = { lit: 0, red: 0 }; idleAt = clock + 0.5; say(v.phase === 'asking' ? 'Everything is sold. It is waiting for your answer.' : v.phase === 'goal' ? 'Goal reached and banked. It is waiting for a new goal.' : ''); paint(); },
    /** Act out the last few trades of an account that is not moving right now. */
    recall(v, n = 10) { this.reset(v); const list = v.journal.filter(j => ['buy', 'win', 'loss'].includes(j.kind)).slice(-n); if (!list.length) return false; slots = Array(6).fill(null); queue = list.map(j => ({ cat: v.positions.find(p => p.sym === j.sym)?.cat ?? v.trades.findLast(t => t.sym === j.sym)?.cat ?? 'other', ...j, past: true })); if (!running) running = true; return true; },
    busy: () => running && onScreen && !document.hidden && (queue.length > 0 || actors.some(a => a.busy)),
    pace(x) { rate = x; },
    toggle() { running = !running; return running; },
    get running() { return running; },
    get held() { return slots.filter(s => s && !s.leaving).map(s => s.sym).sort(); },
  };
}

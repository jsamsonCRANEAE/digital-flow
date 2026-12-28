// The design loop for the electronics and the phone link. Goals first, then one change at a time.
// tag S = from a datasheet, ST's pin data or a price page seen on 2026-12-28 (most as search extracts). tag M = measured in our own simulator. tag A = assumed.
import { readFileSync } from 'node:fs'; import { pathToFileURL } from 'node:url';
import { rng, CELL as _c } from './model.mjs';
const USE = readFileSync(new URL('./data/use.jsonl', import.meta.url), 'utf8').trim().split('\n').map(JSON.parse);
export const use = n => USE.find(u => u.name === n);

export const IN = {
  quick:   { lo: 1.2, mid: 3.1,  hi: 9,    tag: 'S', name: 'Energy per quick redraw, mJ', src: 'the maker rates this display at 4.5 mW. Low: 0.26 s. Likely: 0.7 s with start-up. High: three times that, until measured' },
  full:    { lo: 9,   mid: 9.6,  hi: 28,   tag: 'S', name: 'Energy per full redraw, mJ', src: 'the same, for 2.1 s' },
  usable:  { lo: 434, mid: 465,  hi: 496,  tag: 'S', name: 'Usable cell capacity, mAh', src: '70 to 80% of a 620 mAh CR2450, from pulse tests' },
  leak:    { lo: 1,   mid: 3,    hi: 6,    tag: 'A', name: 'Leakage of a 100 uF capacitor left on, uA' },
  refill:  { lo: 0.8, mid: 1.5,  hi: 2.3,  tag: 'S', name: 'Refilling that capacitor each redraw, uA', src: 'calculated from 200 uF on the drawing' },
  motion:  { lo: 2.4, mid: 3.1,  hi: 4,    tag: 'S', name: 'Motion sensor, watching for a wrist lift, uA', src: 'BMA400' },
  awake:   { lo: 0.3, mid: 0.45, hi: 0.9,  tag: 'M', name: 'Chip awake, averaged over the day, uA', src: 'our emulator: 85 uC a lift' },
  other:   { lo: 0.8, mid: 1.1,  hi: 2.0,  tag: 'A', name: 'Self-discharge, switches, pull-ups, uA' },
  fcc:     { lo: 1000, mid: 1800, hi: 3000, tag: 'S', name: 'Emissions test, no radio, $', src: 'vendor guides, not quotes' },
  fccMod:  { lo: 2000, mid: 3500, hi: 10000, tag: 'S', name: 'Lab, ready-approved Bluetooth module, $', src: 'vendor guides, not quotes' },
  fccOwn:  { lo: 3000, mid: 9000, hi: 20000, tag: 'S', name: 'Lab, our own radio and antenna, $', src: 'vendor guides, not quotes' },
};
const SIG = 12000, APPLE = 99, GOOGLE = 25;
// io = pins it has. flash and RAM in KB. wait = weeks for parts
export const CHIP = {
  wba23: { name: 'STM32WBA23, Bluetooth built in', ua: 0.98, io: 20, flash: 512, ram: 96, cost: 2.12 + 1.5, wait: 15, radio: 1 },
  u031:  { name: 'STM32U031', ua: 0.63, io: 27, flash: 64, ram: 12, cost: 1.3, wait: 1 },
  u073:  { name: 'STM32U073', ua: 1.35, io: 27, flash: 256, ram: 40, cost: 1.88, wait: 1 },
  u073m: { name: 'STM32U073 with a Bluetooth module', ua: 1.35 + 0.6, io: 27, flash: 256, ram: 40, cost: 1.88 + 9, wait: 4, radio: 2 },
};
// jobs = things the phone can do on BOTH iPhone and Android with nothing to install: time and zone, alarms, a message to yourself
export const LINK = {
  always: { name: 'Bluetooth, always connected', ua: [5.3, 7.7, 15.4], jobs: 1, live: 1, pins: 0, kb: 140, ram: 32, cost: 0, radio: 1 },
  sync:   { name: 'Bluetooth, only when asked', ua: [0.05, 0.6, 0.9], jobs: 1, live: 0, pins: 0, kb: 140, ram: 32, cost: 0, radio: 1 },
  nfc:    { name: 'Tap with an NFC tag', ua: [0.05, 0.1, 0.4], jobs: 0, live: 0, pins: 2, kb: 4, ram: 1, cost: 4.5, app: 1 },
  light:  { name: 'Light from a phone screen', ua: [0, 0.02, 0.05], jobs: 3, live: 0, pins: 2, kb: 1, ram: 0.2, cost: 0.7 },
  none:   { name: 'Knob only', ua: [0, 0, 0], jobs: 0, live: 0, pins: 0, kb: 0, ram: 0, cost: 0 },
};
// g = strength on a 100 g mass, from the makers. ma = pull on the cell while running
export const BUZZ = {
  erm:   { name: 'Coin motor, straight from the cell', g: 0.25, ma: 30, cost: 2.9, pins: 1 },
  full:  { name: 'Flat motor and driver, full strength', g: 1.0, ma: 44, cost: 4.2, pins: 1 },
  soft:  { name: 'Flat motor and driver, turned down', g: 0.55, ma: 5.4, cost: 4.2, pins: 1 },
  piezo: { name: 'Sounder only', g: 0, ma: 8.5, cost: 1, pins: 1 },
};
export const FIRST = { chip: 'wba23', link: 'always', buzz: 'full', supply: 'on', knob: 'always', tick: 'minute' };
export const CHANGES = [
  { name: 'Send settings by light from a phone screen', set: { link: 'light' }, catch: 'No live alerts. The watch comes off to sync, about 11 seconds for the time' },
  { name: 'Tap the phone on an NFC tag', set: { link: 'nfc' } },
  { name: 'Bluetooth only when asked', set: { link: 'sync' } },
  { name: 'No phone link at all', set: { link: 'none' } },
  { name: 'Use the STM32U073', set: { chip: 'u073' }, catch: 'Bluetooth later means a new board, or a module on the spare pads' },
  { name: 'Use the smaller STM32U031', set: { chip: 'u031' } },
  { name: 'Add a ready-approved Bluetooth module', set: { chip: 'u073m' } },
  { name: 'Turn the motor down to half strength', set: { buzz: 'soft' }, catch: 'Half strength still has to wake someone. Wear it for a week first' },
  { name: 'Use a plain coin motor', set: { buzz: 'erm' } },
  { name: 'Use a sounder, no motor', set: { buzz: 'piezo' } },
  { name: 'Cut the display power between redraws', set: { supply: 'cut' }, catch: 'The old picture has to be sent again before each quick redraw' },
  { name: 'Watch the knob only after a movement', set: { knob: 'lift' }, catch: 'A knob turned with no other movement is missed for a moment' },
  { name: 'Redraw on a wrist lift, not every minute', set: { tick: 'lift' }, catch: 'A missed lift shows an old time until the next idle redraw' },
];
export const GOALS = [
  { k: 'months',  name: 'Battery life, on average', unit: 'months', min: 24, why: 'Two years before you open the back' },
  { k: 'sure',    name: 'Chance it lasts 18 months or more', unit: '%', min: 90, why: 'The display could use more than its maker says, so allow for that' },
  { k: 'panel',   name: 'Rated display life', unit: 'years', min: 5, why: 'The most its maker rates it for' },
  { k: 'grams',   name: 'Alarm strength on the wrist', unit: 'g', min: 0.5, why: 'My guess at what you would notice. Needs a wear test' },
  { k: 'jobs',    name: 'Phone jobs with nothing to install', unit: 'of 3', min: 3, why: 'Time, alarms and a message, on iPhone and Android alike' },
  { k: 'fees',    name: 'Tests and fees before the first sale', unit: '$', max: 3000, why: 'About 20 watches at $150 each' },
  { k: 'memory',  name: 'Memory used at launch', unit: '%', max: 50, why: 'Half left for features you add later' },
  { k: 'spare',   name: 'Pins left over', unit: 'pins', min: 4, why: 'Enough to add a radio or a sounder' },
  { k: 'pull',    name: 'Hardest pull on the coin cell', unit: 'mA', max: 15, why: 'A cold or old cell sags under more' },
  { k: 'wait',    name: 'Longest wait for a part', unit: 'weeks', max: 4, why: 'Your first own board should not wait on one chip' },
];
export const FW = { flash: 38.0, ram: 16.0 };                        // KB, from the real build: make fw
const tri = (i, u) => { const w = i.hi - i.lo, c = (i.mid - i.lo) / w; return u < c ? i.lo + Math.sqrt(u * w * (i.mid - i.lo)) : i.hi - Math.sqrt((1 - u) * w * (i.hi - i.mid)); };
const T3 = ([lo, mid, hi], u) => hi > lo ? tri({ lo, mid, hi }, u) : lo;
export function draws(s, wearer) {                                    // redraws a day, from years of simulated wear
  const w = use(wearer); return s.tick === 'minute' ? { quick: 1200, full: 240 } : { quick: w.quick, full: w.full, pulses: w.pulses, phone: w.phone_s };
}
export function power(s, v, wearer = 'typical') {
  const c = CHIP[s.chip], d = draws(s, wearer), avg = mj => mj / 1000 / 3 / 86400 * 1e6;
  const lines = { 'Drawing the display': avg(d.quick * v.quick + d.full * v.full), 'Display supply': s.supply === 'on' ? v.leak + 1 : v.refill, 'Motion sensor': v.motion * 17 / 24 + .8 * 7 / 24, 'Chip asleep': c.ua, 'Chip awake': v.awake, 'Alarm motor': BUZZ[s.buzz].ma * 1000 * 18 / 86400, 'Knob sensor': s.knob === 'always' ? 9 : 1.9, 'Phone link': v.link, 'Cell and switches': v.other };
  const ua = Object.values(lines).reduce((a, b) => a + b, 0); return { ua, lines, months: v.usable * 1000 / ua / 24 / 30.4 };
}
export function score(s, { runs = 3000, wearer = 'typical', seed = 11 } = {}) {
  const r = rng(seed), c = CHIP[s.chip], l = LINK[s.link], b = BUZZ[s.buzz]; let months = 0, ok = 0, fees = 0; const lines = {}, M = [];
  if (l.radio && !c.radio) return null;                                // no radio to run it on
  for (let i = 0; i < runs; i++) {
    const v = {}; for (const k in IN) v[k] = tri(IN[k], r()); const u = r(); v.quick = tri(IN.quick, u); v.full = tri(IN.full, u); v.link = T3(l.ua, r());
    const p = power(s, v, wearer); months += p.months / runs; ok += p.months >= 18; M.push(p.months); for (const k in p.lines) lines[k] = (lines[k] || 0) + p.lines[k] / runs;
    fees += (l.radio ? (c.radio === 1 ? v.fccOwn : v.fccMod) + SIG : v.fcc) / runs;
  }
  M.sort((a, b2) => a - b2); if (l.radio || l.app) fees += APPLE + GOOGLE; const d = draws(s, wearer);
  const pins = 2 + 2 + 2 + 7 + 2 + 3 + b.pins + l.pins;                 // crystal, reset and boot, programming, display, bus, interrupts
  return { months, sure: 100 * ok / runs, panel: Math.min(5, 1e6 / (d.quick + d.full) / 365), grams: b.g, jobs: l.jobs, fees, memory: 100 * Math.max((FW.flash + l.kb) / c.flash, (FW.ram + l.ram) / c.ram), spare: Math.min(c.io, 99) - (c.radio === 1 ? pins - 2 : pins), pull: b.ma, wait: c.wait, live: l.live, parts: c.cost + l.cost + b.cost, lines, range: [M[Math.round(.05 * (runs - 1))], M[Math.round(.95 * (runs - 1))]] };
}
export const met = (g, r) => g.max !== undefined ? r[g.k] <= g.max + 1e-9 : r[g.k] >= g.min - 1e-9;
export const miss = r => GOALS.reduce((t, g) => t + (met(g, r) ? 0 : Math.log(1 + Math.abs(r[g.k] - (g.max ?? g.min)) / (g.max ?? g.min))), 0);
export function run(first = FIRST) {
  let s = { ...first }, r = score(s); const start = { set: s, r }, steps = [];
  const tries = () => CHANGES.filter(c => Object.keys(c.set).some(k => s[k] !== c.set[k])).map(c => { const q = score({ ...s, ...c.set }); return q ? { c, q, broke: GOALS.filter(g => met(g, r) && !met(g, q)), gain: miss(r) - miss(q) } : { c, q, broke: [], gain: -1 }; });
  for (;;) { const best = tries().filter(t => t.q && !t.broke.length && t.gain > 1e-6).sort((a, b) => b.gain - a.gain)[0]; if (!best) break; s = { ...s, ...best.c.set }; r = best.q; steps.push({ name: best.c.name, catch: best.c.catch, r, left: GOALS.filter(g => !met(g, r)).map(g => g.k) }); }
  // Every goal is met, so spend the slack on what the brief asked for: a longer-lasting battery, at no cost to any goal
  for (;;) { const best = tries().filter(t => t.q && !t.broke.length && miss(t.q) <= miss(r) + 1e-9 && t.q.months > r.months * 1.01).sort((a, b) => b.q.months - a.q.months)[0]; if (!best) break; s = { ...s, ...best.c.set }; r = best.q; steps.push({ name: best.c.name, catch: best.c.catch, r, left: [], extra: true }); }
  const rejected = tries().map(t => ({ name: t.c.name, r: t.q, why: !t.q ? 'Needs a chip with a radio' : t.broke.length ? 'Would fail: ' + t.broke.map(g => g.name.toLowerCase()).join(', ') : 'No goal needs it, and the battery lasts no longer' }));
  return { start, steps, set: s, r, rejected };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const o = run(), f = r => GOALS.map(g => `${g.k} ${r[g.k].toFixed(g.k === 'grams' ? 2 : 0)}${met(g, r) ? '' : '*'}`).join('  ');
  console.log('start', f(o.start.r)); for (const x of o.steps) console.log('+', x.name, '\n     ', f(x.r)); console.log(o.set, o.r.range, o.r.lines, 'parts', o.r.parts); for (const x of o.rejected) console.log('no:', x.name, '|', x.why);
  for (const w of USE) { const q = score(o.set, { wearer: w.name }); console.log(w.name, q.months.toFixed(1), q.range.map(x => x.toFixed(0)), q.sure.toFixed(0), q.panel); }
  for (const link of ['always', 'sync']) { const q = score({ ...o.set, chip: 'u073m', link }); console.log('with module', link, q.months.toFixed(1), q.range.map(x => x.toFixed(0)), q.fees.toFixed(0)); }
}

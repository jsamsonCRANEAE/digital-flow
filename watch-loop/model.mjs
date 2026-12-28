// Watch business model. Money in US dollars, time in hours unless a name says days.
// tag S = seen in a search on 2026-12-28 (src names it). tag A = assumed, waiting for a real number.
// lo, mid, hi is a three-point guess: the runs draw most often near mid. Results are the average of the runs, not the mid values,
// because most prices can run over further than they can run under.
export const INPUTS = {
  mvRetail:  { lo: 70,  mid: 93,  hi: 140, tag: 'S', name: 'Seiko NH38 movement, bought singly', src: 'eBay, Crystal Times, Nomods' },
  mvTrade:   { lo: 64,  mid: 64,  hi: 80,  tag: 'S', name: 'Seiko NH38 movement, trade account', src: 'HPS1Source' },
  mvQuartz:  { lo: 10,  mid: 18,  hi: 30,  tag: 'A', name: 'Quartz movement' },
  caseBasic: { lo: 20,  mid: 29,  hi: 45,  tag: 'S', name: 'Bought steel case with sapphire, basic', src: 'eBay' },
  caseBetter:{ lo: 45,  mid: 54,  hi: 70,  tag: 'S', name: 'Bought steel case with sapphire, better', src: 'eBay' },
  crystal:   { lo: 30,  mid: 46,  hi: 51,  tag: 'S', name: 'Sapphire crystal, for a case we cut', src: 'eBay' },
  metal:     { lo: 12,  mid: 20,  hi: 35,  tag: 'A', name: 'Metal, cutters, crown and gaskets for a case we cut' },
  dial:      { lo: 20,  mid: 33,  hi: 55,  tag: 'S', name: 'Dial', src: 'eBay, Etsy' },
  hands:     { lo: 16.5,mid: 20,  hi: 25,  tag: 'S', name: 'Hands', src: 'eBay' },
  strapBasic:{ lo: 13,  mid: 19,  hi: 30,  tag: 'S', name: 'Leather strap, plain', src: 'Watchdives, Long Island Watch' },
  strapFine: { lo: 55,  mid: 65,  hi: 90,  tag: 'S', name: 'Leather strap, handmade', src: 'Etsy' },
  supplies:  { lo: 2,   mid: 3,   hi: 6,   tag: 'A', name: 'Finishing supplies per case' },
  ship:      { lo: 12,  mid: 16,  hi: 24,  tag: 'A', name: 'Box and insured shipping' },
  scrap:     { lo: 0.03,mid: 0.08,hi: 0.18,tag: 'A', name: 'Parts spoiled, share of parts cost' },
  returns:   { lo: 0.02,mid: 0.06,hi: 0.15,tag: 'A', name: 'Watches that come back for repair' },
  tester:    { lo: 49,  mid: 49,  hi: 97,   tag: 'S', name: 'Pressure tester, 6 bar', src: 'eBay' },
  startKit:  { lo: 12,  mid: 20,  hi: 35,  tag: 'A', name: 'First abrasives and test etchant' },
  tools:     { lo: 40,  mid: 65,  hi: 120, tag: 'A', name: 'Hand tools: press, holder, hand setter' },
  mill:      { lo: 3824,mid: 5606,hi: 9060,tag: 'S', name: 'Home-built mill, parts to finish it', src: 'Your mill twin' },
  hAssemble: { lo: 0.75,mid: 1.25,hi: 2.25,tag: 'A', name: 'Hours: assemble and regulate' },
  hWeather:  { lo: 0.5, mid: 0.75,hi: 1.5, tag: 'A', name: 'Hours: weather the case' },
  hTest:     { lo: 0.3, mid: 0.5, hi: 0.8, tag: 'A', name: 'Hours: pressure and timing test, hands on' },
  hAdmin:    { lo: 0.4, mid: 0.6, hi: 1.0, tag: 'A', name: 'Hours: pack, post, answer questions' },
  hSell:     { lo: 0.5, mid: 1.0, hi: 3.0, tag: 'A', name: 'Hours: find each buyer' },
  hCut:      { lo: 1.5, mid: 2.5, hi: 5.0, tag: 'A', name: 'Hours: tend the mill and deburr, per case' },
  dParts:    { lo: 5,   mid: 7,   hi: 12,  tag: 'A', name: 'Days: parts arrive' },
  dMill:     { lo: 90,  mid: 180, hi: 365, tag: 'A', name: 'Days: finish and prove the mill' },
};
export const FEES = { etsy: { pct: 0.095, flat: 0.45 }, direct: { pct: 0.03, flat: 0.30 } };  // Etsy 6.5% + 3% + $0.25 + $0.20 listing. Direct: assumed card fee

export const FIRST = { make: 'cut', movement: 'retail', caseKit: 'better', strap: 'fine', channel: 'etsy', price: 345, stock: 10, lead: 'watch', group: 1 };

export const mids = () => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => [k, i.mid]));
const tri = (i, u) => { const w = i.hi - i.lo, c = (i.mid - i.lo) / w; return u < c ? i.lo + Math.sqrt(u * w * (i.mid - i.lo)) : i.hi - Math.sqrt((1 - u) * w * (i.hi - i.mid)); };
// flat = every value in the range is equally likely, the way the mill twin draws. Harsher here, since the ranges stretch further up than down.
export const draw = (rnd, scale = {}, flat = false) => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => { const u = rnd(); return [k, (flat ? i.lo + (i.hi - i.lo) * u : tri(i, u)) * (scale[k] ?? 1)]; }));
export const averages = () => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => [k, (i.lo + i.mid + i.hi) / 3]));
export function rng(seed) { return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

export function unit(s, v) {
  const movement = v[{ retail: 'mvRetail', trade: 'mvTrade', quartz: 'mvQuartz' }[s.movement]];
  const kase = s.make === 'cut' ? v.metal + v.crystal : s.caseKit === 'basic' ? v.caseBasic : v.caseBetter;
  const strap = s.strap === 'fine' ? v.strapFine : v.strapBasic, f = FEES[s.channel];
  const lines = { Movement: movement, Case: kase, 'Dial and hands': v.dial + v.hands, Strap: strap, 'Finish, box, shipping': v.supplies + v.ship };
  const parts = movement + kase + v.dial + v.hands + strap;
  lines['Spoiled parts and repairs'] = v.scrap * parts + v.returns * (movement + v.ship);
  lines['Selling fees'] = f.pct * s.price + f.flat;
  const cost = Object.values(lines).reduce((a, b) => a + b, 0);
  const saved = s.group > 1 ? 0.8 : 1;                                   // A: working in groups of five saves a fifth of bench time
  const hours = saved * (v.hAssemble + v.hWeather + v.hTest + (s.make === 'cut' ? v.hCut : 0)) + v.hAdmin + v.hSell + (s.channel === 'direct' ? 0.5 : 0);
  return { lines, parts, cost, left: s.price - cost, hours, perHour: (s.price - cost) / hours };
}
export function start(s, v) {
  const u = unit(s, v), cutting = s.make === 'cut';
  const kase = s.caseKit === 'basic' ? v.caseBasic : v.caseBetter;
  const stock = s.stock * u.parts;                                        // watches built before anyone has paid
  if (s.lead === 'case' && !cutting) return { cash: kase + v.tester + v.startKit + stock, days: v.dParts + 4 };        // one sample case, the tester, abrasives
  const sample = u.parts;
  return { cash: (cutting ? v.mill : 0) + v.tester + v.tools + v.startKit + sample + stock, days: v.dParts * 1.4 + 7 + (cutting ? v.dMill : 0) };
}

export const GOALS = [
  { k: 'cash',  name: 'Cash out before a customer pays', unit: '$', max: 100, why: 'Your venture rule. List prices, before tax and shipping' },
  { k: 'days',  name: 'Days until something is for sale', unit: 'days', max: 14, why: 'Your rule for every venture run' },
  { k: 'price', name: 'Watch price', unit: '$', max: 405, why: 'Middle of the $376 to $435 asked for Out of Order\'s distressed automatic' },
  { k: 'left',  name: 'Money left per watch', unit: '$', min: 150, why: 'Seven watches a month would then make about $1,000' },
  { k: 'hours', name: 'Your hours per watch', unit: 'h', max: 5, why: 'Two a week in the 8 to 10 hours you have' },
  { k: 'odds',  name: 'Chance a watch pays $25 an hour or more', unit: '%', min: 90, why: 'So a bad month does not mean working for nothing' },
];
// Cash and days use the listed prices, since the first order is a choice you make. Everything else is the average of the runs.
export function score(s, runs = 2000, scale = {}, flat = false) {
  const v = mids(); for (const k in scale) v[k] *= scale[k]; const b = start(s, v), r = rng(7), L = [], H = [], lines = {}; let ok = 0, left = 0, hours = 0;
  for (let i = 0; i < runs; i++) { const q = unit(s, draw(r, scale, flat)); if (q.perHour >= 25) ok++; left += q.left / runs; hours += q.hours / runs; for (const k in q.lines) lines[k] = (lines[k] || 0) + q.lines[k] / runs; L.push(q.left); H.push(q.perHour); }
  L.sort((a, b) => a - b); H.sort((a, b) => a - b); const at = (a, p) => a[Math.round(p * (runs - 1))];
  return { cash: b.cash, days: b.days, price: s.price, left, hours, odds: 100 * ok / runs, perHour: left / hours, range: { left: [at(L, .05), at(L, .95)], perHour: [at(H, .05), at(H, .95)] }, unit: { lines } };
}
export const met = (g, r) => g.max !== undefined ? r[g.k] <= g.max + 1e-9 : r[g.k] >= g.min - 1e-9;
export const miss = r => GOALS.reduce((t, g) => t + (met(g, r) ? 0 : Math.log(1 + Math.abs(r[g.k] - (g.max ?? g.min)) / (g.max ?? g.min))), 0);

// The first product: a bought case, weathered, pressure tested and sold bare. Its price is a guess to be tested, not a market price.
export const CASE_PRICE = 95;
export function caseUnit(v, price = CASE_PRICE, channel = 'etsy') {
  const f = FEES[channel], cost = v.caseBasic * (1 + v.scrap) + v.supplies + 0.5 * v.ship + f.pct * price + f.flat, hours = 0.8 * (v.hWeather + 0.5 * v.hTest) + 0.6 * v.hAdmin + 0.5 * v.hSell;
  return { cost, left: price - cost, hours, perHour: (price - cost) / hours };
}
// Swing each input from low to high, one at a time, and see how far pay per hour moves
export function sensitivity(s) {
  const base = averages();
  return Object.keys(INPUTS).map(k => { const [a, b] = ['lo', 'hi'].map(e => unit(s, { ...base, [k]: INPUTS[k][e] }).perHour); return { k, name: INPUTS[k].name, tag: INPUTS[k].tag, move: Math.abs(a - b), worst: Math.min(a, b) }; }).filter(x => x.move > 0.01).sort((a, b) => b.move - a.move);
}

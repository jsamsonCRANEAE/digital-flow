// Rugged e-ink watch: business and endurance model. US dollars, hours, days, joules.
// tag S = seen in a search or datasheet on 2026-12-28 (src names it). tag A = assumed, waiting for a real number.
// lo, mid, hi is a three-point guess: the runs draw most often near mid. Results are the average of the runs, not the mid values,
// because most prices can run over further than they can run under.
export const INPUTS = {
  panel:     { lo: 8,   mid: 12,  hi: 19,  tag: 'S', name: '1.54 in e-ink display', src: 'RobotShop, eBay' },
  board:     { lo: 25,  mid: 43,  hi: 65,  tag: 'S', name: 'Your STM32 board, assembled', src: 'one EEVblog order of 50; ten will cost more' },
  sense:     { lo: 7,   mid: 8.5, hi: 12,  tag: 'S', name: 'Motor and driver, motion, knob and light sensors', src: 'DigiKey and Mouser prices, 1 to 100 pieces' },
  radio:     { lo: 5,   mid: 9,   hi: 11,  tag: 'S', name: 'Bluetooth module', src: 'DigiKey, ST store' },
  coin:      { lo: 2,   mid: 3,   hi: 6,   tag: 'A', name: 'CR2450 coin cell and holder' },
  lipo:      { lo: 8,   mid: 12,  hi: 20,  tag: 'A', name: 'Rechargeable cell, charger and contacts' },
  plates:    { lo: 35,  mid: 48,  hi: 75,  tag: 'A', name: 'Laser-cut parts for one case, bought for five' },
  shopMill:  { lo: 70,  mid: 120, hi: 200, tag: 'A', name: 'A machine shop mills the case in one piece, in tens. No quote yet' },
  metal:     { lo: 12,  mid: 22,  hi: 38,  tag: 'A', name: 'Steel bar and cutters for a milled case' },
  sapphire:  { lo: 15,  mid: 35,  hi: 60,  tag: 'S', name: 'Flat sapphire window, cut to size', src: 'Esslinger blank is $59.95' },
  mineral:   { lo: 5,   mid: 10,  hi: 20,  tag: 'S', name: 'Hardened mineral glass window', src: 'Esslinger, $9.95' },
  seals:     { lo: 32,  mid: 53,  hi: 70,  tag: 'A', name: 'Screws, O-ring, glue, paint, film, foam, knob' },
  coat:      { lo: 10,  mid: 18,  hi: 35,  tag: 'A', name: 'A local shop blasts and coats the case, per case, five at a time' },
  strapBasic:{ lo: 13,  mid: 19,  hi: 30,  tag: 'S', name: 'Plain strap', src: 'Watchdives, Long Island Watch' },
  supplies:  { lo: 2,   mid: 3,   hi: 6,   tag: 'A', name: 'Finishing supplies' },
  ship:      { lo: 12,  mid: 16,  hi: 24,  tag: 'A', name: 'Box and insured shipping' },
  scrap:     { lo: 0.05,mid: 0.12,hi: 0.25,tag: 'A', name: 'Parts spoiled, share of parts cost' },
  returns:   { lo: 0.03,mid: 0.08,hi: 0.2, tag: 'A', name: 'Watches that come back for repair' },
  tester:    { lo: 49,  mid: 49,  hi: 97,  tag: 'S', name: 'Pressure tester, 6 bar', src: 'eBay' },
  kit:       { lo: 65,  mid: 72,  hi: 85,  tag: 'S', name: 'Desk kit: ready-made boards, two displays, magnet', src: 'four shops, see the build book' },
  printCase: { lo: 38,  mid: 72,  hi: 115, tag: 'A', name: 'The case printed in plastic, with screws, cells and a strap' },
  firstCase: { lo: 450, mid: 570, hi: 760, tag: 'A', name: 'First steel case: cut parts, glue, paint and screws, in the packs you must buy. Under half of it is seen prices' },
  tools:     { lo: 150, mid: 340, hi: 450, tag: 'A', name: 'Tools you may not have' },
  proto:     { lo: 150, mid: 350, hi: 700, tag: 'A', name: 'First run of your own board' },
  lab:       { lo: 1000,mid: 1800,hi: 3000,tag: 'S', name: 'Emissions test every watch needs, radio or not', src: 'vendor guides, not quotes' },
  radioLab:  { lo: 13124,mid: 14124,hi: 19124,tag: 'S', name: 'Extra for Bluetooth: $12,000 listing fee, module test, app fees', src: 'Bluetooth SIG fee schedule, vendor guides, Apple, Google' },
  mill:      { lo: 3824,mid: 5606,hi: 9060,tag: 'S', name: 'Home-built mill, parts to finish it', src: 'Your mill twin' },
  hBuild:    { lo: 4,   mid: 6,   hi: 10,  tag: 'A', name: 'Hours: glue, file, drill, fit, seal and program' },
  hWeather:  { lo: 2,   mid: 3,   hi: 5,   tag: 'A', name: 'Hours: round the edge, paint, mark and weather' },
  hTest:     { lo: 0.5, mid: 0.8, hi: 1.5, tag: 'A', name: 'Hours: leak, cold and timing tests, hands on' },
  hAdmin:    { lo: 0.4, mid: 0.6, hi: 1.0, tag: 'A', name: 'Hours: pack, post, answer questions' },
  hSell:     { lo: 0.5, mid: 1.0, hi: 3.0, tag: 'A', name: 'Hours: find each buyer' },
  hCut:      { lo: 1.5, mid: 2.5, hi: 5.0, tag: 'A', name: 'Hours: tend the mill and deburr, per case' },
  dPlates:   { lo: 5,   mid: 8,   hi: 12,  tag: 'S', name: 'Days: cut plates arrive', src: 'SendCutSend, 2 to 4 working days plus post' },
  dBoard:    { lo: 90,  mid: 150, hi: 240, tag: 'A', name: 'Days: design, make and debug your board' },
  dMill:     { lo: 90,  mid: 180, hi: 365, tag: 'A', name: 'Days: finish and prove the mill' },
  jPart:     { lo: 1.2, mid: 3.1, hi: 9,   tag: 'S', name: 'Energy per quick redraw, mJ. A full one takes about 3.5 times as much', src: 'the display maker, up to three times worse until measured' },
  sleep:     { lo: 8.1, mid: 9.9, hi: 12.7, tag: 'S', name: 'Everything except the display, microamps', src: 'part by part in engineer.mjs' },
  radioUa:   { lo: 5.3, mid: 7.7, hi: 15.4,tag: 'S', name: 'Bluetooth, always connected, microamps', src: 'ST and Nordic measurements' },
  glances:   { lo: 80,  mid: 160, hi: 350, tag: 'A', name: 'Times a day you look at it' },
};
export const FEES = { etsy: { pct: 0.095, flat: 0.45 }, direct: { pct: 0.03, flat: 0.30 } };  // Etsy 6.5% + 3% + $0.25 + $0.20 listing. Direct: assumed card fee
export const PANEL_LIFE = { refreshes: 1e6, years: 5, partialPerFull: 5 };                    // Good Display GDEY0154D67 sheet
export const BUDGET = PANEL_LIFE.refreshes / PANEL_LIFE.years / 365;                         // redraws a day that spend the panel's rated life exactly at its rated age
export const CELL = { coin: 620 * 3 * 3.6 * 0.75, lipo: 200 * 3.7 * 3.6 * 0.85 };              // J. CR2450 is 620 mAh; Watchy's pack is 200 mAh. A: the usable share

export const FIRST = { make: 'cut', link: 'bluetooth', power: 'lipo', tick: 'minute', window: 'sapphire', strap: 'fitted', channel: 'etsy', price: 225, stock: 10, lead: 'watch', water: 'tester', group: 1, finish: 'hand' };

export const mids = () => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => [k, i.mid]));
export const averages = () => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => [k, (i.lo + i.mid + i.hi) / 3]));
const tri = (i, u) => { const w = i.hi - i.lo, c = (i.mid - i.lo) / w; return u < c ? i.lo + Math.sqrt(u * w * (i.mid - i.lo)) : i.hi - Math.sqrt((1 - u) * w * (i.hi - i.mid)); };
// flat = every value in the range is equally likely, the way the mill twin draws. Harsher here, since the ranges stretch further up than down.
export const draw = (rnd, scale = {}, flat = false) => Object.fromEntries(Object.entries(INPUTS).map(([k, i]) => { const u = rnd(); return [k, (flat ? i.lo + (i.hi - i.lo) * u : tri(i, u)) * (scale[k] ?? 1)]; }));
export function rng(seed) { return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

export function unit(s, v) {
  const board = v.board + v.sense + (s.link === 'bluetooth' ? v.radio : 0), cell = s.power === 'lipo' ? v.lipo : v.coin, kase = s.make === 'cut' ? v.metal : s.make === 'shop' ? v.shopMill : v.plates, glass = v[s.window], strap = s.strap === 'none' ? 0 : v.strapBasic, shop = s.finish === 'shop', f = FEES[s.channel];
  const parts = v.panel + board + cell + kase + glass + v.seals + strap;
  const lines = { 'E-ink display': v.panel, 'Board, chip and sensors': board, Battery: cell, 'Steel case': kase, 'Window, seals, screws': glass + v.seals, Strap: strap, 'Finish, box, shipping': v.supplies + v.ship + (shop ? v.coat : 0), 'Spoiled parts and repairs': v.scrap * parts + v.returns * (v.panel + board + v.ship), 'Selling fees': f.pct * s.price + f.flat };
  const cost = Object.values(lines).reduce((a, b) => a + b, 0), saved = s.group > 1 ? 0.8 : 1;       // A: working in groups of five saves a fifth of bench time
  const hours = saved * ((v.hBuild + v.hWeather * (shop ? .4 : 1)) * (s.make === 'plates' ? 1 : .4) + v.hTest + (s.make === 'cut' ? v.hCut : 0)) + v.hAdmin + v.hSell + (s.channel === 'direct' ? 0.5 : 0);
  return { lines, parts, cost, left: s.price - cost, hours, perHour: (s.price - cost) / hours };
}
// How long the battery and the panel last. 'minute' redraws every minute all day. 'glance' redraws when the wrist lifts and now and then while worn.
// SEEN comes from running the real firmware through five simulated years for each kind of wearer: looks a day, quick redraws, full redraws.
export const SEEN = [[80, 187.1, 56.8], [160, 228.8, 63.8], [350, 333.2, 73.2]], FULL = 3.5;
export function redraws(g) { const i = g < SEEN[1][0] ? 0 : 1, [a, b] = [SEEN[i], SEEN[i + 1]], t = (g - a[0]) / (b[0] - a[0]); return [a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }
export function endurance(s, v) {
  const [quick, full] = s.tick === 'minute' ? [1440, 1440 / PANEL_LIFE.partialPerFull] : redraws(v.glances), ua = v.sleep + (s.link === 'bluetooth' ? v.radioUa : 0);
  const perDay = (quick + full * FULL) * v.jPart / 1e3 + ua * 1e-6 * 3 * 86400;
  return { redraws: quick + full, perDay, battery: CELL[s.power] / perDay / 30.4, panel: Math.min(PANEL_LIFE.years, PANEL_LIFE.refreshes / (quick + full) / 365) };
}
export function start(s, v) {
  const u = unit(s, v), cutting = s.make === 'cut', stock = s.stock * u.parts, water = s.water === 'tester' ? v.tester : 0;     // stock: watches built before anyone has paid
  const mill = cutting ? v.mill : 0, lab = v.lab + (s.link === 'bluetooth' ? v.radioLab : 0), steel = (cutting ? v.metal + v.seals : v.firstCase) + v.tools + mill + water;
  if (s.lead === 'plastic') return { cash: v.kit + v.printCase + mill + stock, days: cutting ? v.dMill : 13 };                   // the working watch in a printed case. Proves the look and the software, not the toughness. No promise of a ship date without a way to make the case
  if (s.lead === 'reserve') return { cash: v.kit + steel + stock, days: (cutting ? v.dMill : v.dPlates + 14) + 4 };               // a real display sealed in a real steel case: two weeks of glue and paint
  return { cash: v.kit + steel + lab + v.proto + u.parts + stock, days: Math.max(cutting ? v.dMill : 0, v.dBoard) + 14 };
}

export const GOALS = [
  { k: 'cash',    name: 'Cash out before a customer pays', unit: '$', max: 100, why: 'Your venture rule. List prices, before tax and shipping' },
  { k: 'days',    name: 'Days until you can take a reservation', unit: 'days', max: 14, why: 'Your venture rule' },
  { k: 'price',   name: 'Watch price', unit: '$', max: 300, why: 'A third above the $225 Pebble Time 2' },
  { k: 'left',    name: 'Money left per watch', unit: '$', min: 150, why: 'Seven a month would then make about $1,000' },
  { k: 'hours',   name: 'Your hours per watch', unit: 'h', max: 5, why: 'Two a week in the 8 to 10 hours you have' },
  { k: 'odds',    name: 'Chance a watch pays $25 an hour or more', unit: '%', min: 90, why: 'So a bad month is not work for nothing' },
  { k: 'battery', name: 'Battery life', unit: 'months', min: 24, why: 'Well past the 30 days Pebble claims' },
  { k: 'panel',   name: 'Rated display life', unit: 'years', min: 5, why: 'The most its maker rates it for' },
];
// Cash and days use the listed prices, since the first order is a choice you make. Everything else is the average of the runs.
export function score(s, runs = 2000, scale = {}, flat = false) {
  const v = mids(); for (const k in scale) v[k] *= scale[k]; const b = start(s, v), r = rng(7), L = [], H = [], B = [], lines = {}; let ok = 0, left = 0, hours = 0, battery = 0, panel = 0;
  for (let i = 0; i < runs; i++) { const d = draw(r, scale, flat), q = unit(s, d), e = endurance(s, d); if (q.perHour >= 25) ok++; left += q.left / runs; hours += q.hours / runs; battery += e.battery / runs; panel += e.panel / runs; for (const k in q.lines) lines[k] = (lines[k] || 0) + q.lines[k] / runs; L.push(q.left); H.push(q.perHour); B.push(e.battery); }
  for (const a of [L, H, B]) a.sort((x, y) => x - y); const at = a => [a[Math.round(.05 * (runs - 1))], a[Math.round(.95 * (runs - 1))]];
  return { cash: b.cash, days: b.days, price: s.price, left, hours, odds: 100 * ok / runs, battery, panel: Math.round(panel * 100) / 100, perHour: left / hours, range: { left: at(L), perHour: at(H), battery: at(B) }, unit: { lines } };
}
export const met = (g, r) => g.max !== undefined ? r[g.k] <= g.max + 1e-9 : r[g.k] >= g.min - 1e-9;
export const miss = r => GOALS.reduce((t, g) => t + (met(g, r) ? 0 : Math.log(1 + Math.abs(r[g.k] - (g.max ?? g.min)) / (g.max ?? g.min))), 0);

// Swing each input from low to high, one at a time, and see how far pay per hour moves
export function sensitivity(s) {
  const base = averages();
  return Object.keys(INPUTS).map(k => { const [a, b] = ['lo', 'hi'].map(e => unit(s, { ...base, [k]: INPUTS[k][e] }).perHour); return { k, name: INPUTS[k].name, tag: INPUTS[k].tag, move: Math.abs(a - b), worst: Math.min(a, b) }; }).filter(x => x.move > 0.01).sort((a, b) => b.move - a.move);
}

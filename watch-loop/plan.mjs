// From bench to a watch you can sell: phases, gates, cost and calendar. Run: node plan.mjs
import { pathToFileURL } from 'node:url'; import { rng } from './model.mjs';
const tri = ([lo, mid, hi], u) => { const w = hi - lo, c = (mid - lo) / w; return u < c ? lo + Math.sqrt(u * w * (mid - lo)) : hi - Math.sqrt((1 - u) * w * (hi - mid)); };
export const WEEK = [8, 9, 10];                                        // hours a week you have
// hours and days are [best, likely, worst]. days = waiting on post, factories, labs or wear, which runs beside the hours. again = chance a gate fails and costs another round
export const PHASES = [
  { id: 'bench', name: 'On your desk', makes: 'Every part working, wired to a ready-made board', hours: [14, 20, 34], days: [8, 12, 18], again: .15, gate: 'One quick redraw costs 9 mJ or less, five phones out of six set the time by light, and the knob reads through a scrap of steel and glass', buys: [['Test board', 14], ['Two displays and an adapter', 15], ['Knob, motion, motor and light boards, cables', 37], ['Ring magnet', 4], ['Wire and pins', 5]] },
  { id: 'plastic', name: 'Plastic case', makes: 'The whole case from a 3D printer, with the real display behind the window', hours: [4, 7, 14], days: [3, 6, 12], again: .4, gate: 'Display, coin cell, knob and a paper copy of the board all fit, and you like it on your wrist', buys: [['Printing, screws, cells and a strap', [38, 72, 115]]] },
  { id: 'board', name: 'Your own board', makes: 'Four small boards that fit the case and run the same software', hours: [16, 26, 50], days: [14, 21, 35], again: .5, gate: '7 microamps or less asleep, every part answers, and nothing pulls the cell below 2.3 volts', buys: [['Four boards, made and assembled, with post and duty', [260, 360, 700]], ['Resistors, wire, cutters, if you own none', 25], ['Programmer', 12], ['Meter that reads microamps, if you own none', 107]] },
  { id: 'wear', name: 'Wear it in plastic', makes: 'A complete working watch, on your wrist for 30 days', hours: [5, 8, 15], days: [30, 32, 42], again: .3, gate: 'No missed alarm and no wrong time in 30 days, the charge used points to 24 months or more, and you still reach for it', buys: [['Soft foam, tape', 22]] },
  { id: 'steel', name: 'Steel case, empty', makes: 'The real case, glued, painted and sealed with nothing inside', hours: [19, 27, 42], days: [14, 21, 35], again: .4, gate: 'Dry inside after a night under water, then again after 3 bar in the tester', buys: [['Cut parts, glue, paint, screws, in the packs you must buy', [450, 570, 760]], ['Tools you may not have', [150, 340, 450]], ['Pressure tester', 49]] },
  { id: 'proto', name: 'Your watch, in steel', makes: 'The board and display you have worn, moved into the tested case', hours: [5, 8, 15], days: [5, 9, 18], again: .25, gate: 'Dry after both water tests with everything inside, and after a week on your wrist', buys: [['Spare display, O-rings', 10]] },
  { id: 'pilot', name: 'Second board and lab tests', makes: 'Five finished watches, one of them given up to the labs and the drop test', hours: [30, 45, 80], days: [35, 50, 90], again: .25, gate: 'Passes the emissions test, the battery-door test and three 1 m drops', buys: [['Second board run, ten boards', [250, 450, 800]], ['Five cases, displays and parts', [700, 1000, 1500]], ['Emissions test', [1000, 1800, 3000]], ['Battery-door safety test, no price found', [500, 1200, 3000]]] },
  { id: 'sell', name: 'First sales', makes: 'Five watches a batch, each posted with its own test results', hours: [22, 30, 45], days: [7, 10, 21], again: 0, gate: 'Five paid watches out, none back in the first month', buys: [] },
];
const sum = (b, pick) => b.reduce((t, [, c]) => t + (Array.isArray(c) ? pick(c) : c), 0);
export const spend = p => sum(p.buys, c => (c[0] + c[1] + c[2]) / 3);
export function simulate(runs = 20000, seed = 5) {
  const r = rng(seed), end = PHASES.map(() => []), total = []; let hours = 0;
  for (let i = 0; i < runs; i++) { let day = 0, cost = 0; const perDay = tri(WEEK, r()) / 7;
    PHASES.forEach((p, k) => { const h = tri(p.hours, r()), d = tri(p.days, r()); let t = Math.max(h / perDay, d + .4 * h / perDay), c = sum(p.buys, x => tri(x, r())); hours += h / runs; if (r() < p.again) { t += Math.max(.5 * h / perDay, .8 * d); c += .5 * sum(p.buys, x => tri(x, r())); hours += .5 * h / runs; } day += t; cost += c; end[k].push(day); });     // a second round takes half the hours, most of the wait and half the money
    total.push(cost); }
  const at = (a, q) => a.sort((x, y) => x - y)[Math.round(q * (runs - 1))], mean = a => a.reduce((x, y) => x + y, 0) / runs;
  return { phases: PHASES.map((p, k) => ({ id: p.id, weeks: [at(end[k], .1), at(end[k], .5), at(end[k], .9)].map(x => x / 7), spend: spend(p) })), cost: { mean: mean(total), range: [at(total, .1), at(total, .9)] }, hours };
}
// what the watch must do, how we will know, and what we know today. now: sim = shown in simulation, sum = calculated, open = not tested in any form
export const NEEDS = [
  ['Right time whenever you look', 'Zero wrong minutes in 30 days of wear', 'sim', 'No stale time in 1.4 million simulated looks'],
  ['Battery lasts 24 months on average', 'Charge used over 30 days of wear, on a meter', 'sum', '$MONTHS'],
  ['Display lasts its rated 5 years', 'Redraw count read off the watch', 'sim', '244 to 406 redraws a day against 547 allowed'],
  ['Alarms ring on time and are felt', 'Every alarm in 30 days, one week of waking by it', 'sim', 'Timing tested through clock changes, cold, snooze and a flat cell. The feel is not'],
  ['iPhone and Android set it, nothing to install', 'Six real phones, 50 tries each', 'sim', '$LIGHT'],
  ['Keeps time within 10 seconds a month', 'Compare with your phone after 30 days', 'sim', 'Learns its own crystal error, to under 3 seconds a month'],
  ['Knob works through solid steel and glass', 'Turn, press, then hold a phone magnet near', 'sum', 'About 4 millitesla at the sensor, 80 times the Earth\u2019s field'],
  ['Stays dry', 'A night under water, then 3 bar in the tester', 'open', 'An O-ring runs inside all six screws, squeezed 21 to 29 percent, on paper'],
  ['Survives a drop', 'Three 1 m drops onto wood, filmed', 'open', 'No maker gives a figure for this display'],
  ['Never shows a wrong time when cold or flat', 'Freezer, and a drained cell', 'sim', 'Stops drawing below 5 \u00b0C and says so. Alarms still ring'],
  ['Children cannot reach the battery', 'UL 4200A at a lab', 'open', 'Screws must stay with the back. That is designed, not tested'],
  ['Legal to sell', 'Emissions test at a lab', 'open', 'The slow-clock exemption does not fit this chip, which starts at 4 MHz'],
];
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) { const s = simulate(); for (const [i, p] of s.phases.entries()) console.log(PHASES[i].name.padEnd(28), p.weeks.map(x => x.toFixed(0)).join(' / '), 'weeks  $' + p.spend.toFixed(0)); console.log('total $', s.cost.mean.toFixed(0), s.cost.range.map(x => x.toFixed(0)), 'hours', s.hours.toFixed(0), 'watches at $153 to pay it back', (s.cost.mean / 153).toFixed(0)); }

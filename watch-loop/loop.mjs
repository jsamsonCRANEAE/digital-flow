// The design loop: try every change, keep the one that helps most, and never keep one that fails a goal already met.
import { FIRST, GOALS, score, met, miss } from './model.mjs';
import { pathToFileURL } from 'node:url';
export const CHANGES = [
  { id: 'buy',    name: 'Buy the first cases. Cut them later',            set: { make: 'buy' }, catch: 'Your mark is the finish and the testing until the mill runs' },
  { id: 'case',   name: 'Sell weathered bare cases first',                set: { lead: 'case' }, needs: s => s.make === 'buy', catch: 'A smaller first product, for people who build their own watches' },
  { id: 'order',  name: 'Build to order, no stock of ten',                set: { stock: 0 }, catch: 'Buyers pay up front and wait, so the ship date must be honest' },
  { id: 'price',  name: 'Price the watch at $395, up from $345',          set: { price: 395 }, catch: 'Needs photos and test results that earn it' },
  { id: 'price2', name: 'Price the watch at $495',                        set: { price: 495 }, catch: '' },
  { id: 'trade',  name: 'Open a trade account for movements',             set: { movement: 'trade' }, catch: 'Paperwork, and maybe a minimum order' },
  { id: 'strap',  name: 'Fit a plain leather strap',                      set: { strap: 'basic' }, catch: 'Offer the handmade strap as an extra' },
  { id: 'basic',  name: 'Start from the $29 case',                        set: { caseKit: 'basic' }, needs: s => s.make === 'buy', catch: 'Check every one on arrival; quality will vary' },
  { id: 'direct', name: 'Sell direct, not through Etsy',                  set: { channel: 'direct' }, catch: 'You find every buyer yourself' },
  { id: 'group',  name: 'Do bench work in groups of five',                set: { group: 5 }, needs: s => s.make === 'buy', catch: 'Only once orders come in fives' },
  { id: 'quartz', name: 'Use a quartz movement',                          set: { movement: 'quartz' }, bar: 'Puts a button battery in the watch, which brings in the federal battery rule: tested case, warnings and a certificate' },
];
export function run(first = FIRST) {
  let s = { ...first }, r = score(s); const steps = [], start = { set: s, r };
  for (let round = 1; round <= 20; round++) {
    const tried = CHANGES.filter(c => !c.bar && (!c.needs || c.needs(s)) && Object.keys(c.set).some(k => s[k] !== c.set[k])).map(c => {
      const q = score({ ...s, ...c.set }), broke = GOALS.filter(g => met(g, r) && !met(g, q)); return { c, q, broke, gain: miss(r) - miss(q) };
    });
    const good = tried.filter(t => !t.broke.length && t.gain > 1e-6).sort((a, b) => b.gain - a.gain)[0];
    if (!good) return { start, steps, set: s, r, rejected: reject(s, r) };
    s = { ...s, ...good.c.set }; r = good.q; steps.push({ id: good.c.id, name: good.c.name, catch: good.c.catch, r, left: GOALS.filter(g => !met(g, r)).map(g => g.k) });
  }
  return { start, steps, set: s, r, rejected: reject(s, r) };
}
function reject(s, r) {
  return CHANGES.filter(c => (!c.needs || c.needs(s)) && Object.keys(c.set).some(k => s[k] !== c.set[k])).map(c => {
    if (c.bar) return { name: c.name, why: c.bar }; const q = score({ ...s, ...c.set }), broke = GOALS.filter(g => met(g, r) && !met(g, q));
    return { name: c.name, why: broke.length ? `Would fail: ${broke.map(g => g.name.toLowerCase()).join(', ')}` : miss(q) < miss(r) - 1e-6 ? 'Helps, but less than what was kept' : 'Helps no goal that is still missed', r: q };
  });
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const o = run(), f = r => GOALS.map(g => `${g.k} ${r[g.k].toFixed(g.k === 'hours' ? 1 : 0)}${met(g, r) ? '' : '*'}`).join('  ') + `  $/h ${r.perHour.toFixed(0)}`;
  console.log('start      ', f(o.start.r)); for (const x of o.steps) console.log('+ ' + x.name + '\n            ', f(x.r)); console.log('final', o.set, o.r.range, o.r.unit.lines); for (const x of o.rejected) console.log('no:', x.name, '|', x.why);
}

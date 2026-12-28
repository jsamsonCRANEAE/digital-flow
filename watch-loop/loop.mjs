// The design loop: try every change, keep the one that helps most, and never keep one that fails a goal already met.
import { FIRST, GOALS, score, met, miss } from './model.mjs';
import { pathToFileURL } from 'node:url';
export const CHANGES = [
  { id: 'radio',   name: 'Drop Bluetooth',                                set: { link: 'none' }, catch: 'No phone alerts. Set the time with the knob, or by light from a phone screen' },
  { id: 'coin',    name: 'Run on a coin cell, no charger',                set: { power: 'coin' }, catch: 'Brings in the button-battery rule: a back that needs a tool, warnings and a certificate' },
  { id: 'tick',    name: 'Redraw on a wrist lift, not every minute',      set: { tick: 'glance' }, catch: 'Can read a few minutes old, 15 at most, if the motion sensor misses a lift. Press the knob to refresh it' },
  { id: 'plates',  name: 'Stack the case from laser-cut plate',           set: { make: 'plates' }, catch: 'More joints to seal, so bond the front four for good' },
  { id: 'plastic', name: 'Show a working one in a printed case, then take reservations', set: { lead: 'plastic' }, catch: 'It proves the look and the software. Say plainly that the steel case is not proven yet' },
  { id: 'reserve', name: 'Prove one sealed steel test piece, then take reservations', set: { lead: 'reserve' }, catch: 'Nobody has a watch until your own board works' },
  { id: 'shop',    name: 'Have a machine shop mill the case in one piece', set: { make: 'shop' }, catch: 'Needs a real quote. Your own mill can take it over later' },
  { id: 'order',   name: 'Build to order, no stock of ten',               set: { stock: 0 }, catch: 'Buyers wait, so the ship date must be honest' },
  { id: 'bucket',  name: 'First water test in a bucket',                  set: { water: 'bucket' }, catch: 'Buy the pressure tester before you ship one' },
  { id: 'price',   name: 'Price it at $295, up from $225',                set: { price: 295 }, catch: 'Dearer than a Pebble that does more, so toughness has to be shown' },
  { id: 'price2',  name: 'Price it at $395',                              set: { price: 395 }, catch: '' },
  { id: 'glass',   name: 'Use mineral glass, not sapphire',               set: { window: 'mineral' }, catch: 'Scratches sooner. Offer sapphire as an extra' },
  { id: 'strap',   name: 'Sell it without a strap',                       set: { strap: 'none' }, catch: 'Standard 22 mm lugs, so buyers fit their own' },
  { id: 'direct',  name: 'Sell direct, not through Etsy',                 set: { channel: 'direct' }, catch: 'You find every buyer yourself' },
  { id: 'finish',  name: 'Send cases out to be blasted and coated',       set: { finish: 'shop' }, needs: s => s.group > 1, catch: 'It must be a cold-cure spray: an oven coat softens the glue. Ask about minimum batches' },
  { id: 'group',   name: 'Do bench work in groups of five',               set: { group: 5 }, catch: 'Only once orders come in fives' },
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

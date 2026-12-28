// node cnc-mill/small/bore.mjs   Why the bearing bore passes or fails on the drawn mill, with many more random machines.
import { readFileSync } from 'node:fs';
import { score, price, odds } from './tryall.mjs';
import { OPTIONS } from './parts.mjs';
import { INPUTS, FRAMES } from '../twin/src/params.js';
import { plan } from '../twin/src/job.js';
import { analyse, inspect } from '../twin/src/predict.js';
const d = { ...JSON.parse(readFileSync(new URL('./result.json', import.meta.url))).best.design, extras: 'care' };
for (const screws of ['shop', 'direct']) {
  const x = { ...d, screws }, p = price(x); score(x); console.log(`\n${OPTIONS.screws[screws].name}: likely $${p.likely.toFixed(0)}, ${(100 * odds(x, 20000).win).toFixed(1)}% chance of being cheaper, ${score(x).perf.k.toFixed(1)} N/um`);
  for (const [name, o] of [['as scored, feed 0.03 mm a tooth', {}], ['feed 0.02 mm a tooth', { fz: 0.02 }], ['10 mm cutter', { D: 10 }], ['10 mm cutter, feed 0.02', { D: 10, fz: 0.02 }]]) {
    Object.assign(INPUTS.p_small, { lo: 637, mid: 750, hi: 750 }); const b = OPTIONS.screws[screws].backlash; Object.assign(INPUTS.backlash, { lo: b[0], mid: b[1], hi: b[2] });
    const s = { frame: 'small', spin: 'belt', stiff: 1, filled: true, mat: 'alu', D: 8, rpm: 6000, fz: 0.03, ap: 4, ae: 0.6, calibrated: true, spring: true, gauge: true, ...o }, j = plan(s), a = analyse(s, j, true), i = inspect(s, j, a, 4000), w = [...i].sort((m, n) => m.p - n.p);
    console.log(`  ${name}: ${w.slice(0, 2).map(q => `${q.name} ${(q.p * 100).toFixed(1)}%`).join(', ')}, ${(j.total / 60).toFixed(0)} min${a.stop ? ' STOPS ' + a.stop.why : ''}`);
  }
}

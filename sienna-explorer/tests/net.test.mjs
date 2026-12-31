// The live circuits without a page: do they obey Kirchhoff, Toyota's temperatures and their own texts?
import fs from 'fs';
import { solve, states, silent } from '../web/js/net.js';
const D = JSON.parse(fs.readFileSync(new URL('../web/assets/live.json', import.meta.url))).circuits, F = JSON.parse(fs.readFileSync(new URL('../web/assets/fuses.json', import.meta.url))).fuses;
let bad = 0, n = 0;
const ok = (yes, what, more = '') => { n++; if (!yes) { bad++; console.log('FAIL', what, more); } };
for (const [k, C] of Object.entries(D)) {
  let pins = 0;
  const all = C.clock ? states(C).flatMap(c => [c, ...[1, 2, 3, 4, 5, 6].flatMap(i => [{ ...c, igt: i }, { ...c, ans: i }])]) : states(C);
  for (const c of all) for (const f of [null, ...C.f]) {
    const S = solve(C, c, f ? { [f.hit]: f.how } : {});
    if (!S.settled) { ok(k === 'start' && f?.id === 'bat', `${k}: relays come to rest`, JSON.stringify(c) + (f?.id ?? '')); continue; }
    // what flows into a pin flows out again
    const sum = Object.fromEntries(Object.keys(C.n).map(p => [p, 0])), add = (p, i) => { if (p in sum) sum[p] += i; };
    for (const w of C.w) { const i = S.I[w.id] ?? 0; add(w.a, -i); add(w.b, i); }
    for (const e of C.e) {
      const i = S.I[e.id] ?? 0;
      if (e.t === 'feed') add(e.a, i);
      else if (e.t === 'battery') add(e.a, S.I['+bat'] + i);
      else if (e.t === 'relay') { const j = S.I[e.id + '~']; add(e.coil[0], -j); add(e.coil[1], j); if (S.on[e.id] ? e.no : e.nc) { add(S.on[e.id] ? e.no : e.nc, -i); add(e.com, i); } }
      else if (e.t === 'signal') add(e.a, i);
      else if (e.t === 'coilpack') { const a = S.I[e.id + 'i'], b = S.I[e.id + 'f'] ?? 0; add(e.igt, -a); add(e.igf, -b); add(e.b, -i); add(e.gnd, a + b + i); }
      else if (e.t === 'alternator') { add(e.b, i); add(e.ig, -S.I.ig); add(e.s, -S.I.s); add(e.l, -(S.I.l ?? 0)); if (S.on[e.id]) add(e.b, S.I.l ?? 0); }
      else if (e.a) { add(e.a, -i); if (e.b) add(e.b, i); }
    }
    for (const [p, i] of Object.entries(sum)) { pins++; ok(Math.abs(i) < .02, `${k}: current is lost at ${p}`, `${i} A, ${JSON.stringify(c)} ${f?.id ?? ''}`); }
    for (const e of C.e) if (e.t === 'fuse') ok(Math.abs(S.I[e.id] ?? 0) < F.find(x => x.n === e.n).amps, `${k}: fuse ${e.n} would blow`, `${S.I[e.id]} A`);
    for (const [p, v] of Object.entries(S.V)) ok(v > -.05 && v < 14.6, `${k}: ${v} V at ${p}`);
  }
  // every fault shows at some pin, except where the last part in the row is broken: the page says so
  for (const f of C.f) { const e = C.e.find(x => x.id === f.hit); ok(silent(C, f) === ['pump', 'comp', 'lamp'].includes(e?.id), `${k}: ${f.name}: ${silent(C, f) ? 'shows at no pin' : 'shows at a pin'}`); }
  ok(pins > 100, `${k}: pins looked at`);
}
const f1 = x => Math.round(x * 10) / 10, fans = (c, hits, was) => { const S = solve(D.fans, { key: 1, ac: 0, ...c }, hits ?? {}, was); return [f1(S.V.lp - S.V.lm), f1(S.V.rp - S.V.rm), S]; };
// Toyota's switches: No. 1 opens above 98 °C and closes below 88, No. 2 closes above 94 and opens below 83
{
  let S = null; const seen = [];
  for (const t of [70, 93, 95, 97, 99, 90, 87, 84, 82]) { const r = fans({ temp: t }, null, S); S = r[2]; seen.push(r[0] > 9 && r[1] > 9 ? 'fast' : r[0] > 4 && r[1] > 4 ? 'slow' : r[0] + r[1] < .1 ? 'off' : '?'); }
  ok(seen.join() === 'off,off,slow,slow,fast,fast,slow,slow,off', 'the fans follow the coolant with Toyota’s gaps', seen.join());
}
ok(fans({ temp: 40, ac: 1 })[0] > 5 && fans({ temp: 40, ac: 1 })[0] < 7, 'A/C on: slow, even when cold');
ok(fans({ temp: 30 }, { ect1: 'open' })[0] > 10, 'plug off switch No. 1: fast, even when cold');
{ const [l, r] = fans({ temp: 105 }, { F42: 'open' }); ok(l > 10 && r < .1 && fans({ temp: 96 }, { F42: 'open' })[0] < .1, 'fuse 42 blown: one fan fast, no slow speed'); }
const pump = (key, hits) => { const S = solve(D.pump, { key }, hits ?? {}); return S.V.pp - S.V.pm; };
ok(pump(0) < .1 && pump(1) < .1 && pump(2) > 12, 'the pump runs only while the engine turns');
ok(solve(D.pump, { key: 2 }, { fc: 'open' }).V.fc > 11 && solve(D.pump, { key: 2 }).V.fc < 1, 'no crank signal: pin 3 of the computer stays at 12 V');
const crank = (gear, hits) => solve(D.start, { key: 2, gear }, hits ?? {});
ok([0, 1, 2, 3].map(g => (crank(g).I.starter ?? 0) > 80).join() === 'true,false,true,false', 'it cranks in P and N only');
ok(!crank(0, { battery: 'weak' }).settled, 'a weak battery makes the magnetic switch rattle');
const ch = (c, hits) => solve(D.charge, { load: 0, ...c }, hits ?? {});
ok(Math.abs(ch({ key: 1 }).I.lamp) > .1 && Math.abs(ch({ key: 2 }).I.lamp) < .02 && Math.abs(ch({ key: 0 }).I.lamp) < .01, 'the battery lamp: on with the key, out with the engine');
ok(ch({ key: 2 }).I.battery < -3 && ch({ key: 0, load: 1 }).I.battery > 10 && ch({ key: 2 }).V.bp > 13.2 && ch({ key: 2 }).V.bp < 15, 'the engine fills the battery with Toyota’s 13.2 to 15 V');
ok(Math.abs(ch({ key: 2 }, { gen: 'open' }).I.lamp) > .1, 'a dead alternator leaves the lamp on');
const ac = (c, hits) => solve(D.ac, { key: 2, ac: 1, gas: 1, ...c }, hits ?? {}).I.comp ?? 0;
ok(ac({}) > 2 && [{ key: 1 }, { ac: 0 }, { gas: 0 }, { gas: 2 }].every(c => ac(c) < .01), 'the clutch needs engine, button and pressure');
// ignition: one coil at a time, called with 5 V, and it answers
{
  const sp = (c, hits) => solve(D.spark, { key: 2, ...c }, hits ?? {}), charges = S => [1, 2, 3, 4, 5, 6].filter(i => S.on[`coil_${i}`]).join('');
  ok([1, 2, 3, 4, 5, 6].map(i => charges(sp({ igt: i }))).join() === '1,2,3,4,5,6', 'each call wakes its own coil and no other');
  ok(sp({}).V.ef > 4.9 && [1, 2, 3, 4, 5, 6].every(i => sp({ ans: i }).V.ef < .5), 'the answer line rests at 5 V and every coil pulls it down');
  ok(sp({ ans: 3 }, { coil_3: 'open' }).V.ef > 4.9 && sp({ ans: 1 }, { coil_3: 'open' }).V.ef < .5, 'a dead coil 3 is the only one that does not answer');
  ok(charges(sp({ igt: 2 }, { crank: 'open' })) === '' && charges(sp({ igt: 2 }, { G_g121: 'open' })) === '', 'no crank signal or no ground: no coil charges');
}
console.log(bad ? `${bad} of ${n} failed` : `PASS ${Object.keys(D).length} circuits, ${n} checks`);
process.exit(bad ? 1 : 0);

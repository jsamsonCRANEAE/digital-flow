// node test/run.mjs   Checks the page's physics against sizing.py, a second chatter method and hand sums.
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import * as P from '../src/physics.js';
import { chatterLimit } from './formula.mjs';
import { plan } from '../src/job.js';
import { Stock } from '../src/stock.js';
import { analyse, inspect } from '../src/predict.js';
import { PART, STOCK } from '../src/params.js';
let bad = 0; const ok = (n, c, d = '') => { console.log((c ? 'ok    ' : 'FAIL  ') + n + (d ? '   ' + d : '')); if (!c) bad++; };
const near = (a, b, t) => Math.abs(a / b - 1) < t;

// 1. Same stiffness as the Python, for both frames it describes
const eng = fileURLToPath(new URL('../../engineering', import.meta.url));
const py = JSON.parse(execFileSync('python3', ['-c', `
import sys, json; sys.path.insert(0, sys.argv[1]); import sizing as s
o = {}
for n, g in (('GEOM', s.GEOM), ('SMALL', s.SMALL)):
    c = s.machine(g, 180e3, 1/250e3, 60e3, 80e3, 150e3); o[n] = dict(g=g, k={a: 1/sum(p.values()) for a, p in c.items()})
o['tool'] = {str(d): s.tool_k(d, 2.8*d+3) for d in (6, 8, 10)}; print(json.dumps(o))`, eng], { encoding: 'utf8' }));
for (const n of ['GEOM', 'SMALL']) { const c = P.machine(py[n].g, 180e3, 1 / 250e3, 60e3, 80e3, 150e3); for (const a of 'XYZ') ok(`stiffness ${n} ${a} matches sizing.py`, near(1 / P.sum(c[a]), py[n].k[a], 1e-9), (py[n].k[a] / 1e3).toFixed(2) + ' N/um'); }
for (const d of [6, 8, 10]) ok(`cutter ${d} mm matches sizing.py`, near(P.toolK(d, 2.8 * d + 3), py.tool[d], 1e-9));

// 2. Energy: mean torque x speed must equal cutting force per area x metal removed, plus rubbing
{ const D = 8, z = 3, ap = 6, ae = 2, fz = 0.05, rpm = 15000, F = P.forces(D, z, ap, ae, fz, 38, 720), T = 800 * F.mean[0] * D / 2 / 1e3, want = 800 * ap * ae * rpm * z * fz / 60e3; ok('power equals force per area times metal rate', near(T * 2 * Math.PI * rpm / 60, want, 0.02), want.toFixed(0) + ' W'); }

// 3. Chatter: stepping through time agrees with the closed formula where both apply (no rubbing term)
const v = P.draw(), set = { frame: 'designed', spin: 'small', stiff: 1, filled: true, mat: 'alu', D: 6, rpm: 18000, fz: 0.04, ap: 5, ae: 0.6, calibrated: true, spring: false, gauge: false };
for (const [D, ae, rpm] of [[8, 2, 15000], [8, 2, 20000], [10, 2.5, 12000], [8, 8, 15000], [8, 2, 6000]]) {
  const ms = P.modes(set, v, D, 25), fst = Math.PI - Math.acos(1 - 2 * ae / D), a = chatterLimit(ms, 3, fst, 800, v.kr, rpm).ap, b = P.limitByTime({ ms, z: 3, D, ae, fz: 0.05, rpm, kc: 800, kr: v.kr }, 11);
  ok(`chatter depth D${D} ae ${ae} ${rpm} rpm`, near(a, b, 0.2), `formula ${a.toFixed(2)} mm, stepping ${b.toFixed(2)} mm`);
}
// 4. A static push gives the static deflection
{ const ms = P.modes(set, v, 8, 25), s = P.dynGains(ms.x, 900)[0][0], c = P.compliance(set, v); ok('dynamic model reduces to the static one', near(ms.x.reduce((q, m) => q + m[0], 0), c.X + 1 / P.toolK(8, 25), 1e-9) && s > 0); }

// 5. Metal removed in the simulated job equals bar minus finished part
{ const j = plan(set); let st = new Stock(STOCK.L, STOCK.W, 0.4, STOCK.above, -(PART.T + STOCK.below)), tot = 0, crash = 0;
  for (const o of j.ops) { if (o.id === 'flip') st = Stock.flipped(st, PART.T, STOCK.below); if (!o.segs) continue; let L = 0; for (let i = 0; i < o.segs.length; i += 9) { const s = o.segs.subarray(i, i + 9), q = st.sweep(s[0], s[1], s[2], s[3], s[4], s[5], o.D / 2, L); tot += q; if (!s[6]) crash += q; L += Math.hypot(s[3] - s[0], s[4] - s[1], s[5] - s[2]); } }
  const p = PART, c = Math.PI / 4, A = p.L * p.W - (4 - Math.PI) * p.corner ** 2, part = A * (p.T - p.bossH) + c * p.bossD ** 2 * p.bossH - c * p.boreD ** 2 * p.boreDepth - c * p.thruD ** 2 * (p.T - p.boreDepth) - 2 * ((p.pocketL - p.pocketW) * p.pocketW + c * p.pocketW ** 2) * p.pocketDepth - 4 * c * (p.holeD ** 2 * (p.T - p.bossH - p.cboreDepth) + p.cboreD ** 2 * p.cboreDepth);
  const want = STOCK.L * STOCK.W * (STOCK.above + p.T + STOCK.below) - part; ok('metal removed adds up', near(tot, want, 0.015), `${(tot / 1e3).toFixed(1)} of ${(want / 1e3).toFixed(1)} cm3`); ok('no rapid move ploughs through metal', crash < 5, crash.toFixed(1) + ' mm3'); }

// 6. The controls do what they should
const run = o => { const s = { ...set, ...o }, j = plan(s), a = analyse(s, j); return { a, i: Object.fromEntries(inspect(s, j, a, 200).map(d => [d.id, d])) }; };
const base = run({}), soft = run({ stiff: 0.25 }), stall = run({ spin: 'big', D: 10, ap: 12, ae: 5, rpm: 12000, fz: 0.08 }), trip = run({ ap: 12, ae: 3, fz: 0.08 }), slot = run({ ap: 7, ae: 1.6 }), gauge = run({ gauge: true, spring: true });
ok('default job runs to the end', !base.a.stop); ok('a softer machine makes a longer part', soft.i.len.err > base.i.len.err * 1.4, `${(base.i.len.err * 1e3).toFixed(0)} to ${(soft.i.len.err * 1e3).toFixed(0)} um`);
ok('a greedy cut stalls the spindle', stall.a.stop?.why === 'stall'); ok('a greedy cut trips the small drive or stalls it', ['trip', 'stall'].includes(trip.a.stop?.why), trip.a.stop?.why); ok('rated torque of the 120 V spindle is 0.60 N.m', near(P.availTorque('small', 18000), 0.597, 0.01)); ok('a deep wide cut chatters', Object.values(slot.a.res).some(r => r.vib > 0)); ok('gauging the bore rescues the bearing fit', gauge.i.bore.p > 0.8 && base.i.bore.p < 0.3, `${base.i.bore.p.toFixed(2)} to ${gauge.i.bore.p.toFixed(2)}`);
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);

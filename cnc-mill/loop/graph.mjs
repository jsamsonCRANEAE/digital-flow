// The check graph. Each node works out one thing from its inputs, and reruns only when those inputs change.
// Physics comes from ../twin/src, prices from ../engineering/bom.csv.
import { readFileSync } from 'node:fs';
import { FRAMES, INPUTS, SPINDLES } from '../twin/src/params.js';
import * as X from '../twin/src/physics.js';
import { plan } from '../twin/src/job.js';
import { analyse, inspect, chatterOdds } from '../twin/src/predict.js';

const file = p => readFileSync(new URL(p, import.meta.url), 'utf8');
export const GOALS = JSON.parse(file('./goals.json'));
export const MEASURED = JSON.parse(file('./measured.json')).values;
const csv = t => { const rows = t.trim().split(/\r?\n/).map(l => [...l.matchAll(/("([^"]*)"|[^,]*)(,|$)/g)].map(m => m[2] ?? m[1])), h = rows.shift(); return rows.map(r => Object.fromEntries(h.map((k, i) => [k, r[i]]))); };
export const BOM = csv(file('../engineering/bom.csv'));

// The design as it stands in the 3D model
export const START = { travelX: 400, travelY: 300, wall: 9.5, motion: 'shop', board: 'linuxcnc', guardFrame: 'tslot', stand: 'bought', spindle: 'k15', capW: 1500, spring: false, gauge: false, ae: 0.6, ap: 5, fz: 0.04 };

// 0.8 kW spindle: same speed, less torque. Shaft limit and nose stiffness are assumptions.
SPINDLES.k08 = { ...SPINDLES.small, label: '0.8 kW, 120 V', P: 800 };
SPINDLES.k15 = { ...SPINDLES.small };
const BASE_INPUTS = structuredClone(INPUTS);
const setRange = (k, lo, mid, hi) => Object.assign(INPUTS[k], { lo, mid, hi });
function inputsFor(d) {                         // assumptions that depend on what is bought or how it is bolted
  for (const k in BASE_INPUTS) Object.assign(INPUTS[k], BASE_INPUTS[k]);
  if (d.motion === 'direct') setRange('backlash', 0.006, 0.015, 0.03);                                      // A: cheaper single-nut screws
  if (d.spindle === 'k08') { const s = BASE_INPUTS.k_spindle; setRange('k_spindle', s.lo * 0.8, s.mid * 0.8, s.hi * 0.8); }   // A: 65 mm body
  const lim = Math.min(d.capW, d.spindle === 'k08' ? 800 : 1500); setRange('p_small', Math.min(800, lim), Math.min(1000, lim), Math.min(1200, lim));
  for (const [k, m] of Object.entries(MEASURED)) { if (!INPUTS[k]) throw Error(`measured.json: no input called ${k}`); setRange(k, m.value - m.plusMinus, m.value, m.value + m.plusMinus); }
}

const memo = new Map(); export const stats = { ran: 0, reused: 0 };
const node = (name, keys, fn) => d => { const id = name + JSON.stringify(keys.map(k => d[k])); if (memo.has(id)) { stats.reused++; return memo.get(id); } stats.ran++; inputsFor(d); const r = fn(d); memo.set(id, r); return r; };

const FRAME_KEYS = ['travelX', 'travelY', 'wall'];
export const geometry = node('geometry', FRAME_KEYS, d => {
  const dx = 400 - d.travelX, dy = 300 - d.travelY, mm6 = 2 * (833.6 - dy) + 2 * 528.2 + 772.4 - dx, mm4 = 2 * (850 - dx), kg = d.wall > 9 ? [42.7, 25.7] : [28.3, 18.2];
  // the columns and floor beams move in together, so the Y rails close up by the same amount
  const frame = { ...(d.wall < 9 ? FRAMES.thin : FRAMES.designed), span: 620 - dx, y_rail_s: 300 - dx, y_screw_L: 300 - dy / 2, x_screw_L: 400 - dx / 2 };
  return { frame, mm6, mm4, feet6: Math.ceil(mm6 / 304.8 + 0.3), tubeKg: (mm6 * kg[0] + mm4 * kg[1]) / 1000, beamGap: 2 * 157.6 - 152.4 - dx };
});
export const cost = node('cost', [...FRAME_KEYS, 'motion', 'board', 'guardFrame', 'stand', 'spindle'], d => {
  const g = geometry(d), thin = d.wall < 9, lines = BOM.map(b => {
    let v = [+b.low, +b.likely, +b.high]; const mul = k => v = v.map(x => x * k), put = (...p) => v = p;
    if (b.id === 'tube6') mul(g.feet6 / 12 * (thin ? 19.02 / 28.71 : 1));                     // by weight per foot
    if (b.id === 'tube4' && thin) put(130, 161, 200);                                         // $160.99 listing, 6 ft
    if (b.id === 'screws' && thin) v = v.map(x => x + 30);                                    // nut plates behind the thin walls
    if (b.id === 'rails' && d.motion === 'direct') put(230, 270, 420);                        // lowest listed sets
    if (b.id === 'ballscrews' && d.motion === 'direct') put(120, 130, 260);                   // listings from about $40 each
    if (b.id === 'card' && d.board === 'grblhal') put(58, 65, 125);                           // $27.99 board + $31.50 processor
    if (b.id === 'tslot' && d.guardFrame === 'angle') put(45, 70, 120);                       // $1 to $2 a foot, 40 ft
    if (b.id === 'stand' && d.stand === 'bolted') put(110, 160, 260);                         // estimate
    if (b.id === 'spindle' && d.spindle === 'k08') put(245, 300, 540);                        // listings $245, $350.95, $540
    return { id: b.id, item: b.item, v };
  });
  const t = [0, 1, 2].map(i => 1.1 * lines.reduce((s, l) => s + l.v[i], 0)); return { lines, low: t[0], likely: t[1], high: t[2] };
});
const asSet = d => { FRAMES.trial = geometry(d).frame; return { frame: 'trial', spin: d.spindle, stiff: 1, filled: true, mat: 'alu', D: 6, rpm: 18000, fz: d.fz, ap: d.ap, ae: d.ae, calibrated: true, spring: d.spring, gauge: d.gauge }; };
export const stiffness = node('stiffness', [...FRAME_KEYS, 'motion', 'spindle'], d => {
  const s = asSet(d), k = v => { const c = X.compliance(s, v); return Math.min(1 / c.X, 1 / c.Y, 1 / c.Z) / 1e3; }, r = X.rng(11), all = Array.from({ length: 400 }, () => k(X.draw(r))).sort((a, b) => a - b);
  return { mid: k(X.draw()), lo: all[20], hi: all[379] };
});
export const circuit = node('circuit', ['spindle', 'capW'], d => ({ amps: Math.min(d.capW, d.spindle === 'k08' ? 800 : 1500) / 0.75 / 0.65 / 120 }));   // A: 75% efficient, 0.65 power factor
export const job = node('job', [...FRAME_KEYS, 'motion', 'spindle', 'capW', 'spring', 'gauge', 'ae', 'ap', 'fz'], d => {
  const s = asSet(d), j = plan(s), a = analyse(s, j, true), i = inspect(s, j, a, 600), P = Object.values(a.res).map(r => r.P);
  return { min: j.total / 60, stop: a.stop && `${a.stop.why} in "${a.stop.op.name}"`, sizes: Object.fromEntries(i.map(q => [q.name, q.cut ? q.p : 0])), chatter: a.stop ? 1 : chatterOdds(s, j, a, 'step', 25), peakW: Math.max(...P), drills: j.canDrill };
});

export function check(d) {
  const c = cost(d), k = stiffness(d), a = circuit(d), j = job(d), worst = Object.entries(j.sizes).sort((x, y) => x[1] - y[1])[0];
  const got = { cost: c.likely, stiffness: k.mid, circuit: a.amps, sizes: worst[1] * 100, chatter: j.chatter * 100, time: j.stop ? 999 : j.min }, gates = {};
  for (const [id, g] of Object.entries(GOALS.goals)) { const v = got[id], miss = g.max !== undefined ? Math.max(0, v / g.max - 1) : Math.max(0, 1 - v / g.min); gates[id] = { value: v, pass: miss < 1e-9, miss }; }
  return { gates, miss: Object.values(gates).reduce((s, g) => s + g.miss, 0), worstSize: worst[0], detail: { cost: c, stiffness: k, job: j, geometry: geometry(d) } };
}

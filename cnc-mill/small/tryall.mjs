// node cnc-mill/small/tryall.mjs   Builds every combination of the options, scores each against the Taig, keeps the best.
import { readFileSync, writeFileSync } from 'node:fs';
import { FRAMES, INPUTS, SPINDLES } from '../twin/src/params.js';
import * as X from '../twin/src/physics.js';
import { plan } from '../twin/src/job.js';
import { analyse, inspect, chatterOdds } from '../twin/src/predict.js';
import { FIXED, OPTIONS } from './parts.mjs';
const R = JSON.parse(readFileSync(new URL('./rules.json', import.meta.url), 'utf8')), T = R.taig, E_ST = 205e3;
const SIZE = { X: 12, Y: 6.5, Z: 6.5, tableW: 14, tableD: 9 };                    // inches. The size we design to
SPINDLES.k15 = { ...SPINDLES.small }; SPINDLES.k08 = { ...SPINDLES.small, P: 800 }; SPINDLES.belt = { label: 'belt', P: 750, baseHz: 108, weakBelow: 1000, shaft: 'p_small', maxD: 10, nut: 34, collet: 'ER20' };
const BASE = structuredClone(INPUTS), range = (k, a) => Object.assign(INPUTS[k], { lo: a[0], mid: a[1], hi: a[2] });

// Taig, by the same kind of sums: slim steel column bending, gib slides, 12 mm screws. All ranges are guesses.
export function taig(u) {
  const p = (lo, hi) => lo + (hi - lo) * u(), b = p(51, 70), t = p(4.8, 6.4), L = p(250, 340), I = (b ** 4 - (b - 2 * t) ** 4) / 12;
  const column = L ** 3 / (3 * E_ST * I), screw = 1 / X.series(E_ST * 78.5 / 250, p(30, 60) * 1e3, p(40, 100) * 1e3), slides = 2 / (p(25, 70) * 1e3), base = 1 / (p(40, 120) * 1e3), nose = 1 / (p(35, 80) * 1e3);
  return 1 / (column + screw + slides + base + nose) / 1e3;
}
const mid = () => 0.5; export const TAIG_K = taig(mid);
const frame = d => ({ bridge_b: 101.6, bridge_t: 6.35, col_b: 101.6, col_t: 6.35, span: SIZE.tableW * 25.4 + 60 + 101.6, col_h: 300, tip_drop: 190, tip_out: 206, rail_out: 155, yaw: 150, x_rail_s: OPTIONS.bridge[d.bridge].rail, x_block_s: 130, z_over: 180, z_block_s: 130, part_h: 100, y_rail_s: 230, screw_root: 12.9, screw_L: 350, x_screw_L: 330, y_screw_L: 230, z_screw_L: 200, joint_scale: 0.5 * OPTIONS.alu[d.alu].joint });
const column = d => ({ kind: 'column', col_b: 152.4, col_t: 6.35, col_h: 400, z_over: 180, reach: 241, rail_out: 165, saddle: 60, part_h: 100, x_rail_s: 120, y_rail_s: 200, z_rail_s: 110, z_block_s: 130, screw_root: 12.9, x_screw_L: 330, y_screw_L: 230, z_screw_L: 200, joint_scale: 0.5 * OPTIONS.alu[d.alu].joint, bridge_b: 152.4, bridge_t: 6.35, ...(OPTIONS.frame[d.frame].four ? { col_b: 101.6, y_rail_s: 160, reach: 216 } : {}), ...(OPTIONS.frame[d.frame].drawn ? DRAWN : {}) });
// Sizes read off the finished 3D design (version 1798436330-beb0), mid travel. The riser box adds one more bolted joint.
const DRAWN = { col_h: 425, z_over: 175, reach: 242, rail_out: 60, x_rail_s: 90, y_rail_s: 212, z_rail_s: 104, z_block_s: 130, saddle: 71, part_h: 87, foot: 2, x_screw_L: 227, y_screw_L: 110, z_screw_L: 150 };
const REAL = { X: 11.57, Y: 6.16, Z: 6.97, table: 166 };      // the drawn mill's travels and table
SPINDLES.router = { ...SPINDLES.small, P: 500, baseHz: 400 };
const memo = new Map();
function perform(d) {
  const isCol = !!OPTIONS.frame[d.frame].column, key = isCol + ['alu', 'screws', 'spindle', isCol ? 'frame' : 'bridge', 'extras'].map(k => d[k]).join(); if (memo.has(key)) return memo.get(key);
  for (const k in BASE) Object.assign(INPUTS[k], BASE[k]); range('backlash', OPTIONS.screws[d.screws].backlash);
  const sp = OPTIONS.spindle[d.spindle]; FRAMES.small = isCol ? column(d) : frame(d);
  // a mill with two spindles makes the part on whichever does it better
  const jobs = /Fast|Router/.test(d.spindle) ? [sp.job, 'belt'] : [sp.job], tries = jobs.map(jb => run(d, sp, jb)); const r = tries.sort((p, q) => (q.sizes >= R.sizes_pct && q.chatter <= 5) - (p.sizes >= R.sizes_pct && p.chatter <= 5) || p.min - q.min)[0]; memo.set(key, r); return r;
}
function run(d, sp, jb) {
  for (const k in BASE) if (k !== 'backlash') Object.assign(INPUTS[k], BASE[k]); const W = Math.min(jb === 'router' ? 500 : sp.amps, 930); range('p_small', [W * 0.85, W, W]); if (jb === 'router') range('k_spindle', [18, 36, 54]);      // A: a hand router's nose is softer
  const belt = jb === 'belt', care = !!OPTIONS.extras[d.extras].care, s = { frame: 'small', spin: jb, stiff: 1, filled: true, mat: 'alu', D: belt ? OPTIONS.extras[d.extras].D ?? 8 : 6, rpm: belt ? Math.min(sp.top, 6000) : 18000, fz: 0.03, ap: belt ? 4 : 5, ae: 0.6, calibrated: true, spring: care, gauge: care };
  const c = X.compliance(s, X.draw()), k = Math.min(1 / c.X, 1 / c.Y, 1 / c.Z) / 1e3, j = plan(s), a = analyse(s, j, true), i = inspect(s, j, a, 1500), w = [...i].sort((p, q) => (p.cut ? p.p : 0) - (q.cut ? q.p : 0))[0];
  return { on: jb, k, sizes: a.stop ? 0 : (w.cut ? w.p : 0) * 100, worst: w.name, min: j.total / 60, stop: a.stop && a.stop.why, chatter: a.stop ? 100 : chatterOdds(s, j, a, 'step', 20) * 100 };
}
export function price(d) {
  const lines = { ...FIXED }; for (const k in OPTIONS) Object.assign(lines, OPTIONS[k][d[k]].cost);
  const tools = OPTIONS.frame[d.frame].tools, sum = i => 1.1 * Object.values(lines).reduce((s, l) => s + l[i], 0) + tools[i];
  if (OPTIONS.frame[d.frame].column) delete lines.railplate;
  return { lines, tools, low: sum(0), likely: sum(1), high: sum(2) };
}
// Chance of beating the Taig's price: each line drawn from its range, half moving together (a bad year for prices hits all)
export function odds(d, runs = 3000) {
  const p = price(d), L = Object.values(p.lines), rnd = X.rng(5), tri = ([a, m, b], u) => { const f = (m - a) / (b - a || 1); return u < f ? a + Math.sqrt(u * (b - a) * (m - a)) : b - Math.sqrt((1 - u) * (b - a) * (b - m)); }; let win = 0; const all = [];
  for (let i = 0; i < runs; i++) { const g = rnd(), u = () => (rnd() < 0.5 ? g : rnd()); const t = 1.1 * L.reduce((s, l) => s + tri(l, u()), 0) + tri(p.tools, u()); all.push(t); if (t < T.price) win++; }
  all.sort((a, b) => a - b); return { win: win / runs, p10: all[runs * 0.1 | 0], p90: all[runs * 0.9 | 0] };
}
export function score(d) {
  const z = OPTIONS.frame[d.frame].drawn ? REAL : { ...SIZE, table: SIZE.tableW * SIZE.tableD };
  const p = price(d), f = perform(d), sp = OPTIONS.spindle[d.spindle], amps = Math.min(sp.amps, 930) / 0.75 / 0.65 / 120;
  const g = { price: p.likely < T.price, travel: z.X > T.travelX_in && z.Y > T.travelY_in && z.Z > T.travelZ_in, table: z.table > T.table_in2, power: sp.W > T.power_W, topSpeed: sp.top > T.topSpeed_rpm, lowTorque: sp.low > T.lowTorque_Nm, collet: sp.collet > T.collet_in, screws: 16 > T.screw_mm, stiffness: f.k >= R.stiffnessTimes * TAIG_K, sizes: f.sizes >= R.sizes_pct, chatter: f.chatter <= 5, circuit: amps <= R.maxAmps };
  if (g.price) { const o = odds(d); g.priceOdds = o.win >= R.costOdds; g.o = o; } else { g.priceOdds = false; g.o = { win: 0, p10: p.low, p90: p.high }; }
  const { o, ...goals } = g; return { d, goals, odds: o, fails: Object.values(goals).filter(x => !x).length, price: p, perf: f, amps };
}
const only = Object.fromEntries((typeof process !== 'undefined' ? process.argv.slice(2) : []).map(a => a.split('=')));
export function all() { let L = [{}]; for (const k in OPTIONS) L = L.flatMap(d => Object.keys(OPTIONS[k]).map(v => ({ ...d, [k]: v }))); return L.filter(d => Object.entries(only).every(([k, v]) => d[k] === v)).filter(d => !(OPTIONS.frame[d.frame].column && d.bridge === 'tall')); }      // a column mill has no bridge

if (process.argv[1]?.endsWith('tryall.mjs')) {
  const t0 = Date.now(), S = all().map(score).sort((a, b) => a.fails - b.fails || b.odds.win - a.odds.win), pass = S.filter(s => !s.fails), b = S[0], u = X.rng(3), tk = Array.from({ length: 2000 }, () => taig(u)).sort((x, y) => x - y);
  console.log(`${S.length} designs in ${((Date.now() - t0) / 1e3).toFixed(0)} s. ${pass.length} beat the Taig on every rule.`);
  console.log(`Taig stiffness estimate ${TAIG_K.toFixed(1)} (${tk[200].toFixed(1)} to ${tk[1800].toFixed(1)}) N/um`);
  for (const s of S.slice(0, 5)) console.log(`\nmisses: ${Object.entries(s.goals).filter(([, v]) => !v).map(([k]) => k).join(', ') || 'none'}\n  ${Object.entries(s.d).map(([k, v]) => k + '=' + v).join(' ')}\n  likely $${s.price.likely.toFixed(0)} (80% range $${s.odds.p10.toFixed(0)} to $${s.odds.p90.toFixed(0)}), chance under $${T.price}: ${(s.odds.win * 100).toFixed(0)}%, ${s.perf.k.toFixed(1)} N/um, worst size ${s.perf.sizes.toFixed(0)}% (${s.perf.worst}), chatter ${s.perf.chatter.toFixed(0)}%, ${s.perf.min.toFixed(0)} min`);
  const cheapest = [...S].sort((x, y) => x.price.likely - y.price.likely)[0]; console.log(`\ncheapest of all: $${cheapest.price.likely.toFixed(0)}, misses ${Object.entries(cheapest.goals).filter(([, v]) => !v).map(([k]) => k).join(', ')}`);
  writeFileSync(new URL('./result.json', import.meta.url), JSON.stringify({ tried: S.length, passed: pass.length, size: SIZE, taigStiffness: [TAIG_K, tk[200], tk[1800]].map(x => +x.toFixed(2)), best: { design: b.d, names: Object.fromEntries(Object.entries(b.d).map(([k, v]) => [k, OPTIONS[k][v].name])), goals: b.goals, cost: { low: b.price.low, likely: b.price.likely, high: b.price.high, ...b.odds, lines: b.price.lines, tools: b.price.tools }, perf: b.perf, amps: b.amps } }, null, 1));
}

// Can the planned benchtop mill cut a watch case? Uses the cutting physics from the mill twin, unchanged, with the e-ink watch case in the vise.
import { pathToFileURL } from 'node:url';
import { params as P, physics as X } from './physics.mjs';

// The case, in mm: a square-shouldered steel case, milled from one bar, round a 1.54 in e-ink display (31.8 x 37.32 x 1.0).
// The laser-cut version is the same shape in five plates and a seal: 1.52 front, 1.52 window frame, 3.18 + 4.75 body, 0.5 seal, 2.0 clear back = 13.5 thick.
// Sizes follow cad/watch.py, which checks that everything fits.
export const PANEL = { w: 31.8, l: 37.32, t: 1.0 };
export const CASE = { w: 42, l: 48, lugs: 60, lugW: 5.6, h: 13.5, winW: 35.4, winL: 39.4, winD: 1.6, view: 28.5, lip: 1.5, inW: 33, inL: 38.5 };
export const STACK = { plates: [1.52, 1.52, 3.18, 4.75, 2.0], seal: 0.5, window: 1.5, inside: { display: 1.0, cushion: 0.5, board: 0.8, cell: 5.0 } };
export const BAR = { L: 64, W: 46, H: 14 };
export const SEAT_TOL = 0.05;                                   // A: half-width allowed on the window recess, set by the glue line
// Cutting force numbers. S rows are published values, the ranges and edge forces are assumed.
export const METALS = {
  brass: { label: 'Lead-free brass', kc: [630, 700, 900], ke: [10, 18, 30], pd: [0.2, 0.7, 1.3], vc: 150, flutes: 3, cuts: { careful: { D: 3, ap: 2, ae: 0.15, fz: 0.015 }, brisk: { D: 4, ap: 4, ae: 0.6, fz: 0.025 } }, src: 'ISCAR lists 700 N/mm2 for brass' },
  steel: { label: 'Stainless steel', kc: [1900, 2030, 2300], ke: [30, 50, 80], pd: [0.4, 1.0, 1.8], vc: 76, flutes: 4, cuts: { careful: { D: 3, ap: 2, ae: 0.15, fz: 0.012 }, brisk: { D: 6, ap: 3, ae: 0.6, fz: 0.036 } }, src: 'MMC lists 2,030 N/mm2 for austenitic stainless' },
};
const FIN = 0.15, PI = Math.PI;                                 // metal left for the finishing pass
const FRAME = { frame: 'thin', spin: 'small', stiff: 1, filled: true, calibrated: true };   // the loop's pick for the mill
const pick = (r, u) => u === null ? r[1] : r[0] + (r[2] - r[0]) * u;
const inputs = (m, rnd) => { const v = X.draw(rnd), M = METALS[m]; v.kc = pick(M.kc, rnd ? rnd() : null); v.ke = pick(M.ke, rnd ? rnd() : null); v.pd = pick(M.pd, rnd ? rnd() : null); return v; };

export function volume() {
  const c = CASE, bar = BAR.L * BAR.W * BAR.H, body = c.w * c.l * c.h + 2 * (c.lugs - c.l) * c.lugW * c.h, hole = c.winW * c.winL * c.winD + c.view ** 2 * c.lip + c.inW * c.inL * (c.h - c.winD - c.lip);
  return { bar, kept: body - hole, cut: bar - body + hole };
}
const LAP = 2 * (CASE.w + CASE.l + CASE.winW + CASE.winL + CASE.inW + CASE.inL);       // once round every wall

export function job(o) {
  const M = { ...METALS[o.metal], ...METALS[o.metal].cuts[o.cut || 'careful'], ...(o.over || {}) }, D = M.D, R = D / 2, stick = Math.max(X.stickOut(D), CASE.h + 4), rpm = Math.min(24000, M.vc * 1e3 / (PI * D)), ap = M.ap, ae = M.ae, feed = rpm * M.flutes * M.fz;
  const F = X.forces(D, M.flutes, ap, ae, M.fz), v = inputs(o.metal), ms = X.modes(FRAME, v, D, stick), rub = { z: M.flutes, D, ae, fz: M.fz, rpm };
  let peak = 0, T = 0; for (const s of F.inst) { peak = Math.max(peak, (v.kc * s[0] + v.ke * s[1])); } T = (v.kc * F.mean[0] + v.ke * F.mean[1]) * R / 1e3;
  const bend = peak * (stick - ap / 2) / (PI * (P.CARBIDE.core * D) ** 3 / 32), power = T * 2 * PI * rpm / 60, torque = 100 * T / X.availTorque('small', rpm);
  // chatter across 60 machines built to the assumed ranges
  const r = X.rng(5); let bad = 0; const N = 60; for (let i = 0; i < N; i++) { const q = inputs(o.metal, r); if (X.shake({ ms: X.modes(FRAME, q, D, stick), ...rub, ap, kc: q.kc, kr: q.kr, pd: q.pd, teeth: 220 }) > X.SHAKY) bad++; }
  const mrr = ap * ae * feed, rough = volume().cut / mrr, finish = 4 * LAP / (feed * 0.6) * (o.spring ? 2 : 1), cut = rough * 1.5 + finish + 6;   // four finishing laps of every wall. A: half again for air moves, 6 min for small holes
  // window recess: metal left behind by the finishing pass, cutter radius error, backlash. Gauging then re-cutting replaces most of it
  const grid = [0.01, 0.04, 0.1, 0.18, 0.28].map(a => X.wallHarmonics(X.forces(D, M.flutes, CASE.winD, a, M.fz * 0.6))), AE = [0.01, 0.04, 0.1, 0.18, 0.28], ft = rpm * M.flutes / 60, rq = X.rng(11); let ok = 0; const runs = 800, errs = [];
  for (let i = 0; i < runs; i++) {
    const q = inputs(o.metal, rq), m2 = X.modes(FRAME, q, D, stick), G = X.dynGains(m2.y, ft), U = () => 2 * rq() - 1;
    const at = a0 => { const a = Math.max(AE[0], Math.min(AE.at(-1), a0)); let j = 1; while (j < AE.length - 1 && AE[j] < a) j++; const u = (a - AE[j - 1]) / (AE[j] - AE[j - 1]), e = n => X.wallErrFrom(grid[n], G, q.kc, q.ke, q.kr); return (e(j - 1) * (1 - u) + e(j) * u) * Math.min(1, a0 / AE[0]); };
    let left = at(FIN); if (o.spring) left = at(Math.max(0, left));
    const e = o.gauge ? U() * P.GAUGE + 0.4 * U() * q.backlash : -2 * left + 2 * q.cutter_r + q.lead_cal / 300 * CASE.winL + U() * q.backlash; errs.push(e); if (Math.abs(e) <= SEAT_TOL) ok++;
  }
  errs.sort((a, b) => a - b);
  return { rpm, feed, ap, ae, stick, peak, power, torque, bend, chatter: 100 * bad / N, mrr, cut, seat: 100 * ok / runs, seat95: [errs[20], errs[779]] };
}
export const CASE_GOALS = [
  { k: 'cut', name: 'Cutting time per case', unit: 'min', max: 60, why: 'One evening has to cover setup, cutting and cleaning up' },
  { k: 'chatter', name: 'Mills that would chatter', unit: '%', max: 5, why: 'Same limit as your mill twin' },
  { k: 'seat', name: 'Chance the window fits its recess', unit: '%', min: 90, why: 'Same limit as your mill twin' },
  { k: 'torque', name: 'Share of the spindle\'s twist used', unit: '%', max: 75, why: 'Small spindles are weak at the slow speeds steel needs' },
  { k: 'bend', name: 'Stress in the cutter', unit: 'MPa', max: 1500, why: 'Same limit as your mill twin' },
];
export const CASE_FIRST = { metal: 'steel', cut: 'careful', gauge: false, spring: false };
export const CASE_CHANGES = [
  { name: 'Take a brisker cut with a stouter cutter', set: { cut: 'brisk' }, catch: 'Louder, and a slip costs a cutter' },
  { name: 'Cut brass in place of stainless', set: { metal: 'brass' }, catch: 'Heavier, and needs a steel back to keep brass off the skin' },
  { name: 'Gauge the window recess and re-cut it', set: { gauge: true }, catch: 'Needs a bore gauge, and a few minutes a case' },
  { name: 'Repeat the finishing pass', set: { spring: true }, catch: 'A minute or two more' },
];
const ok = (g, r) => g.max !== undefined ? r[g.k] <= g.max : r[g.k] >= g.min, miss = r => CASE_GOALS.reduce((t, g) => t + (ok(g, r) ? 0 : Math.log(1 + Math.abs(r[g.k] - (g.max ?? g.min)) / (g.max ?? g.min))), 0);
export function caseLoop() {
  let s = { ...CASE_FIRST }, r = job(s); const start = { set: s, r }, steps = [];
  for (;;) {
    const t = CASE_CHANGES.filter(c => Object.keys(c.set).some(k => s[k] !== c.set[k])).map(c => { const q = job({ ...s, ...c.set }); return { c, q, broke: CASE_GOALS.filter(g => ok(g, r) && !ok(g, q)), gain: miss(r) - miss(q) }; }).filter(x => !x.broke.length && x.gain > 1e-6).sort((a, b) => b.gain - a.gain)[0];
    if (!t) return { start, steps, set: s, r }; s = { ...s, ...t.c.set }; r = t.q; steps.push({ name: t.c.name, catch: t.c.catch, r });
  }
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log('volume mm3', volume()); const show = r => Object.entries(r).map(([k, x]) => k + ' ' + (Array.isArray(x) ? x.map(y => y.toFixed(3)) : x.toFixed(k === 'ae' || k === 'power' ? 2 : 0))).join('  ');
  const o = caseLoop(); console.log('start', show(o.start.r)); for (const s of o.steps) console.log('+', s.name, '\n     ', show(s.r)); console.log(o.set);
  for (const metal of ['steel', 'brass']) for (const cut of ['careful', 'brisk']) console.log(metal, cut, show(job({ metal, cut, gauge: true })));
}

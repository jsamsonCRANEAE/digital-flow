import { describe, expect, it } from 'vitest';
import { checkLab } from '../src/lab/check';
import { LAB_EXAMPLES } from '../src/lab/examples';
import { evaluate, staffing } from '../src/lab/flow';
import { distances, foot, over } from '../src/lab/floor';
import { ideas, loadCurve, rank, roadmap, shorten, sure, swap, travelPer, tryIdeas } from '../src/lab/study';
import type { LabProject } from '../src/lab/types';
import { lab, prod, step } from './lab-helpers';

const ex = (id: string) => LAB_EXAMPLES.find(x => x.id === id)!.make(), z = { reps: 6, weeks: 12, warm: 4 }, on = () => {}, go = () => false, codes = (l: LabProject) => checkLab(l).map(f => f.code);
const put = (part: string, m: object = {}) => ({ id: 'X9', part, x: 6, y: 5, rot: 0 as const, props: {}, ...m });
describe('layout check', () => {
  const ok = () => lab([], [['B1', 'bench'], ['B2', 'bench']]);
  it('stays quiet on a sound room', () => expect(checkLab(ok()).filter(f => f.sev !== 'info')).toEqual([]));
  const plant: [string, (l: LabProject) => void][] = [
    ['OVERLAP', l => { l.devs[1].x = l.devs[0].x + 0.3; }], ['OUTSIDE', l => { l.devs[0].x = 0.1; }], ['HEIGHT', l => { l.room.h = 1.2; }], ['CLEARANCE', l => { l.devs.push(put('te-1027c', { y: 0.85 })); }], ['PANEL-CLEAR', l => { l.devs.push(put('epanel', { y: 0.1 }), { ...put('shelf', { y: 0.7 }), id: 'S' }); }],
    ['NO-EXIT', l => { l.room.doors = []; }], ['NO-WAY', l => { l.devs.push(put('wall', { y: 4, props: { size: [12, 0.1, 2.4] } })); }], ['EXIT-WIDTH', l => { l.devs.push(put('wall', { x: 5.68, y: 4, props: { size: [11.35, 0.1, 2.4] } })); }], ['CART', l => { l.devs.push(put('wall', { x: 5.59, y: 4, props: { size: [11.18, 0.1, 2.4] } })); }],
    ['DOOR-FIT', l => { l.room.doors[0].w = 0.91; l.devs.push(put('te-1027c')); }], ['POWER', l => { l.room.kva = 1; }], ['COOLING', l => { l.room.coolKw = 0.1; }], ['FLOOR', l => { l.room.floorKpa = 0.5; }], ['SPILL', l => { l.devs.push(put('dewar')); }],
    ['OXYGEN', l => { l.room.fresh = 50; l.devs.push(put('sig-m170')); l.products = [prod(5, [step('t', 'Thermal chamber', { kind: 'thermal', load: 8, thermal: { lo: -55, hi: 85, dwell: 10, ramp: 0, cycles: 5, ref: 'air', tol: 2 } })])]; }],
    ['NO-STATION', l => { l.products = [prod(5, [step('t', 'Leak test')])]; }], ['NO-STAFF', l => { l.staff = []; l.products = [prod(5, [step('t', 'Bench', { attend: 'full' })])]; }], ['STAFF', l => { l.shift = { start: 7, hours: 8, days: 5 }; l.products = [prod(60, [step('t', 'Bench', { attend: 'full', run: 60, kind: 'manual' })])]; }],
    ['CAPACITY', l => { l.products = [prod(400, [step('t', 'Bench', { run: 60 })])]; }], ['TOO-LONG', l => { l.shift = { start: 7, hours: 8, days: 5 }; l.products = [prod(1, [step('t', 'Bench', { run: 700, attend: 'shift' })])]; }],
  ];
  it.each(plant)('finds a planted %s', (code, f) => { expect(codes(ok())).not.toContain(code); const l = ok(); f(l); expect(codes(l)).toContain(code); });
  it('checks tests against machines', () => {
    const th = { lo: -40, hi: 85, dwell: 10, ramp: 15, cycles: 2, ref: 'air' as const, tol: 2 }, l = lab([prod(5, [step('t', 'Thermal chamber', { kind: 'thermal', load: 90, thermal: th })], { kg: 9, size: [0.3, 0.3, 0.2] })], [['T', 'te-1027c']]); expect(codes(l)).toEqual(expect.arrayContaining(['RAMP', 'LOAD-FIT', 'SHORT-SOAK'])); l.products[0].watts = 80; expect(codes(l)).toContain('SELF-HEAT'); l.products[0].route[0].thermal!.lo = -90; expect(codes(l)).toContain('CANNOT');
    const v = (k: number, n: number) => lab([prod(5, [step('v', 'Shaker', { kind: 'vibe', load: n, vibe: { psd: [[k > 50 ? 5 : 10, 0.01 * k], [2000, 0.01 * k]], axes: 1, perAxis: 5, reconfig: 0, fixtureKg: 20 } })], { kg: 50 })], [['S', 'ud-s402']]); expect(codes(v(1, 1))).not.toContain('FORCE'); expect(codes(v(9, 2))).toContain('FORCE'); expect(codes(v(1, 8))).toContain('PAYLOAD'); expect(codes(v(90, 1))).toContain('STROKE');
  });
  it('compares the model with the real lab', () => { const l = lab([prod(20, [step('a', 'Bench')])], [['B', 'bench']]); l.actual.week = 10; expect(checkLab(l, evaluate(l, z)).map(f => f.code)).toContain('REALITY'); });
});
describe('sample labs', () => {
  it('has a sound layout in the two good ones and problems in the crowded one', () => { for (const id of ['screening', 'rf']) expect(checkLab(ex(id)).filter(f => ['OVERLAP', 'OUTSIDE', 'CLEARANCE', 'PANEL-CLEAR', 'EXIT-WIDTH', 'NO-WAY', 'CANNOT', 'NO-STATION'].includes(f.code)).map(f => f.title)).toEqual([]); expect(codes(ex('crowded'))).toEqual(expect.arrayContaining(['PANEL-CLEAR', 'CLEARANCE', 'POWER', 'COOLING', 'SPILL', 'DOOR-FIT', 'FORCE'])); });
});
describe('improvement finder', () => {
  it('names people, not chambers, as the limit of the screening lab', async () => { const l = ex('screening'), t = await tryIdeas(l, z, on, go), by = (id: string) => t.trials.find(x => x.idea.id === id)!; expect(t.base.keepsUp).toBe(false); expect(Math.max(...staffing(l).map(s => s.use))).toBeGreaterThan(0.95); expect(sure(by('hire:Technician').week)).toBe(true); expect(by('hire:Technician').week.m).toBeGreaterThan(4); expect(by('add:Thermal chamber').week.m).toBeLessThan(0.5); expect(rank(t.trials, t.base)[0].week.m).toBeGreaterThan(by('smed:Shaker').week.m); }, 30000);
  it('finds a true machine limit when there is one', async () => { const l = lab([prod(200, [step('a', 'Test rack', { run: 60 })], { arrCv: 0.5 })], [['A1', 'ate']]), t = await tryIdeas(l, z, on, go); expect(rank(t.trials, t.base)[0].idea.id).toBe('add:Test rack'); expect(rank(t.trials, t.base)[0].week.m).toBeCloseTo(32, -1); });
  it('stacks changes until the lab keeps up, then only looks at how people work', async () => {
    const l = ex('screening'), m = await roadmap(l, z, ['free', 'people'], on, go), end = m[m.length - 1]; expect(m[0].r.keepsUp).toBe(false); expect(m[0].tight).toMatchObject({ name: 'Technician', people: true }); expect(end.r.keepsUp).toBe(true); expect(m.some(s => s.trial?.idea.kind === 'buy')).toBe(false);
    m.forEach((s, i) => { if (i && m[i - 1].r.keepsUp) expect(s.trial!.idea.kind).toBe('free'); }); expect(new Set(m.map(s => s.trial?.idea.id)).size).toBe(m.length); expect(JSON.stringify(l)).toBe(JSON.stringify(ex('screening')));
  }, 40000);
  it('does not tell a lab that keeps up to add people', async () => { const m = await roadmap(ex('rf'), { reps: 5, weeks: 12, warm: 4 }, ['free', 'people'], on, go); expect(m[0].r.keepsUp).toBe(true); for (const s of m.slice(1)) expect(s.trial!.idea.kind).toBe('free'); }, 40000);
  it('buys machines one after another when machines are the limit', async () => { const l = lab([prod(400, [step('a', 'Test rack', { run: 60 })], { arrCv: 0.3 })], [['A1', 'ate']], { staff: [{ role: 'Technician', count: 4 }] }), m = await roadmap(l, z, ['buy'], on, go); expect(m.map(s => s.trial?.idea.id)).toEqual([undefined, 'add:Test rack', 'add:Test rack']); expect(m[2].r.keepsUp).toBe(true); expect(m[2].r.week.m).toBeCloseTo(400, -1); }, 40000);
  it('never changes the lab it studies', () => { const l = ex('rf'), s = JSON.stringify(l); for (const i of ideas(l)) i.make(l); expect(JSON.stringify(l)).toBe(s); });
  it('shows lead time climbing as the lab fills up', async () => { const l = lab([prod(160, [step('a', 'Test rack', { run: 60, cv: 1 })], { arrCv: 1 })], [['A1', 'ate']]), c = await loadCurve(l, { reps: 6, weeks: 30, warm: 6 }, on, go, [0.5, 0.8, 1.3]); expect(c[1].lead.m).toBeGreaterThan(c[0].lead.m * 1.5); expect(c[2].keepsUp).toBe(false); expect(c[2].week.m).toBeCloseTo(168, -1); });
});
describe('shorter walks', () => {
  it('swaps machines back to back', () => { const l = ex('screening'), s = swap(l, 'IN1', 'BE1'); expect(s.devs.find(d => d.id === 'IN1')!.rot).toBe(270); expect(JSON.stringify(swap(s, 'IN1', 'BE1').devs)).toBe(JSON.stringify(l.devs)); });
  it('cuts the walk without making the layout worse', async () => { const l = ex('screening'), r = await shorten(l, on, go), n = (q: LabProject) => checkLab(q).filter(f => ['OVERLAP', 'OUTSIDE', 'CLEARANCE', 'PANEL-CLEAR'].includes(f.code)).length; expect(r.after).toBeLessThan(r.before * 0.85); expect(n(r.lab)).toBeLessThanOrEqual(n(l)); expect(r.lab.devs.find(d => d.id === 'SH1')).toEqual(l.devs.find(d => d.id === 'SH1')); expect(travelPer(l, distances(l).dist)).toBeCloseTo(r.before, 5); r.lab.devs.forEach((a, i) => r.lab.devs.slice(i + 1).forEach(b => expect(over(foot(a), foot(b), 0.02)).toBe(false))); });
});

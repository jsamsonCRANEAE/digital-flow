import { describe, expect, it } from 'vitest';
import { ability, BUCKETS, Calendar, capacity, evaluate, gamma, simulate, visits } from '../src/lab/flow';
import { LAB_PARTS } from '../src/lab/catalog';
import { lab, prod, step } from './lab-helpers';

const W = 10080, zero = () => 0;

describe('calendar', () => {
  const c = new Calendar(8, 5);
  it('knows when the lab is open', () => { expect(c.open(0)).toBe(true); expect(c.open(480)).toBe(false); expect(c.open(4 * 1440 + 100)).toBe(true); expect(c.open(5 * 1440 + 100)).toBe(false); expect(c.next(500)).toBe(1440); expect(c.next(4 * 1440 + 480)).toBe(W); });
  it('adds and counts working time across nights and weekends', () => { expect(c.add(400, 100)).toBe(1460); expect(c.add(0, 2400)).toBe(4 * 1440 + 480); expect(c.add(0, 2401)).toBe(W + 1); expect(c.work(0, W)).toBe(2400); expect(c.work(400, 1460)).toBe(100); expect(new Calendar(24, 7).add(5, 1e5)).toBe(100005); });
});

describe('queueing theory', () => {
  // One hour of work per unit at 80 % load. Exact answers: M/M/1 5 h, M/D/1 3 h, M/M/3 by Erlang C.
  const big = { reps: 10, weeks: 300, warm: 30 }, at = (rho: number, c: number) => (rho * c * W) / 60;
  const run = (cv: number, c: number, rho: number) => evaluate(lab([prod(at(rho, c), [step('a', 'Bench', { run: 60, cv })], { arrCv: 1 })], Array.from({ length: c }, (_, k) => [`B${k}`, 'bench'] as [string, string])), big, zero);
  it('matches M/M/1', () => { const r = run(1, 1, 0.8); expect(Math.abs(r.lead.m - 300)).toBeLessThan(Math.max(12, 1.5 * r.lead.ci)); expect(r.stations[0].run / 168).toBeCloseTo(0.8, 1); });
  it('matches M/D/1', () => { const r = run(0, 1, 0.8); expect(Math.abs(r.lead.m - 180)).toBeLessThan(Math.max(8, 1.5 * r.lead.ci)); });
  it('matches M/M/3', () => { const a = 2.4, p0 = 1 / (1 + a + a ** 2 / 2 + (a ** 3 / 6) * (3 / 0.6)), wq = ((a ** 3 / 6) * (3 / 0.6) * p0 * 60) / (3 - a); const r = run(1, 3, 0.8); expect(Math.abs(r.lead.m - 60 - wq)).toBeLessThan(Math.max(6, 1.5 * r.lead.ci)); });
  it("obeys Little's law", () => { const r = run(0.5, 2, 0.85); expect(r.wip.m / ((r.week.m / W) * r.lead.m)).toBeCloseTo(1, 1); });
  it('draws spreads with the right mean and size', () => { let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, x = Array.from({ length: 40000 }, () => gamma(0.4, r)), m = x.reduce((a, b) => a + b) / x.length; expect(m).toBeCloseTo(1, 1); expect(Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length)).toBeCloseTo(0.4, 1); });
});

describe('the lab rules', () => {
  const z = { reps: 2, weeks: 20, warm: 4 }, day = { shift: { start: 0, hours: 8, days: 5 } };
  it('accounts for every minute of lead time', () => {
    const r = simulate({ lab: lab([prod(30, [step('a', 'Bench', { kind: 'manual', attend: 'full', run: 40, setup: 5, cv: 0.3 }), step('b', 'Test rack', { run: 200, setup: 10, unload: 5, load: 3, wait: 300, attend: 'none', cv: 0.2, yield: 0.8, fail: 'r' }), step('r', 'Bench', { kind: 'manual', attend: 'full', run: 60, rework: true })], { arrCv: 0.5, lot: 2 })], [['B1', 'bench'], ['A1', 'ate']], day), dist: (a, b) => (a === b ? 0 : 12) }, { seed: 3, weeks: 40, warm: 4 });
    expect(BUCKETS.reduce((s, b) => s + r.spent[b], 0)).toBeCloseTo(r.lead, 4); for (const b of BUCKETS) expect(r.spent[b]).toBeGreaterThan(0);
  });
  it('runs a chamber overnight only when it may be left alone', () => {
    const mk = (attend: 'none' | 'shift') => evaluate(lab([prod(9, [step('a', 'Test rack', { run: 420, setup: 20, unload: 10, attend })])], [['A1', 'ate']], day), z, zero), left = mk('none'), watched = mk('shift');
    expect(watched.week.m).toBeLessThanOrEqual(5.01); expect(watched.keepsUp).toBe(false); expect(left.week.m).toBeCloseTo(9, 0); expect(left.keepsUp).toBe(true);
  });
  it('keeps the person at an attended test and frees them from an unattended one', () => {
    const mk = (attend: 'full' | 'none') => evaluate(lab([prod(10, [step('a', 'Test rack', { run: 100, setup: 10, attend })])], [['A1', 'ate']], day), z, zero).ops[0]; expect(mk('full').attend).toBeCloseTo((10 * 100) / 60, 0); expect(mk('none').attend).toBe(0); expect(mk('none').hands).toBeCloseTo((10 * 10) / 60, 0);
  });
  it('waits for a full load, but only as long as it is told to', () => {
    const mk = (wait: number) => evaluate(lab([prod(42, [step('a', 'Test rack', { run: 30, load: 4, wait })])], [['A1', 'ate']]), z, zero); const full = mk(1e6), none = mk(0); expect(full.stations[0].fill).toBeCloseTo(1, 5); expect(none.stations[0].fill).toBeCloseTo(0.25, 5); expect(full.spent.batch).toBeCloseTo((240 * 3) / 2, -1); expect(full.lead.m).toBeGreaterThan(none.lead.m);
  });
  it('repairs machines at the published availability', () => { const l = lab([prod(500, [step('a', 'Test rack', { run: 60 })])], [['A1', 'ate']]); l.devs[0].props = { mtbf: 40, mttr: 10 }; const r = evaluate(l, { reps: 6, weeks: 60, warm: 2 }, zero); expect(r.stations[0].run / 168).toBeCloseTo(0.8, 1); expect(r.stations[0].down / 168).toBeCloseTo(0.2, 1); });
  it('sends failures round the rework loop as often as the arithmetic says', () => {
    const p = prod(60, [step('a', 'Test rack', { run: 10, yield: 0.7, fail: 'r' }), step('r', 'Bench', { run: 10, rework: true })]), v = visits(p), r = evaluate(lab([p], [['A1', 'ate'], ['B1', 'bench']]), { reps: 4, weeks: 60, warm: 2 }, zero);
    expect(v[0]).toBeCloseTo(1.39); expect(v[1]).toBeCloseTo(0.39); expect(r.stations[0].runs / 60).toBeCloseTo(1.39, 1); expect(r.stations[1].runs / 60).toBeCloseTo(0.39, 1); expect(r.scrap.m / 60).toBeCloseTo(0.027, 1); expect(r.fpy.m).toBeCloseTo(0.7 / 0.973, 1);
  });
  it('charges walking to the technician', () => { const p = prod(20, [step('a', 'Bench', { kind: 'manual', attend: 'full', run: 5 }), step('b', 'Test rack', { run: 5, attend: 'full' })]), r = evaluate(lab([p], [['B1', 'bench'], ['A1', 'ate']]), z, (a, b) => (a === b ? 0 : 30)); expect(r.walkM.m).toBeCloseTo(60, 0); expect(r.spent.move).toBeCloseTo(1, 1); });
  it('agrees with the hand calculation of station hours', () => { const l = lab([prod(40, [step('a', 'Bench', { kind: 'manual', attend: 'full', run: 30, setup: 5 }), step('b', 'Test rack', { run: 90, setup: 6, unload: 4, load: 2, wait: 1e6 })])], [['B1', 'bench'], ['A1', 'ate']]), r = evaluate(l, z, zero), c = capacity(l); for (const g of c) { const s = r.stations.find(x => x.group === g.group)!; expect(s.run + s.setup + s.hold).toBeCloseTo(g.need, 0); } });
  it('leaves a half-loaded machine overnight unless people stay', () => {
    // 220 min a cycle in a 480 min shift: the third load starts at 440 and is 20 min short of done at closing time.
    const mk = (stay: number) => evaluate(lab([prod(30, [step('a', 'Test rack', { run: 160, setup: 60, attend: 'none' })])], [['A1', 'ate']], { ...day, stay }), z, zero), go = mk(0), stay = mk(60);
    expect(stay.stations[0].hold).toBeLessThan(go.stations[0].hold); expect(stay.over.m).toBeGreaterThan(go.over.m); expect(go.over.m).toBe(0); expect(stay.week.m).toBeGreaterThan(go.week.m); for (const r of [go, stay]) for (const o of r.outs) expect(BUCKETS.reduce((s, b) => s + o.spent[b], 0)).toBeCloseTo(o.lead, 4);
    const segs = go.outs[0]; expect(segs.trace).toBeUndefined(); const tr = evaluate(lab([prod(30, [step('a', 'Test rack', { run: 160, setup: 60, attend: 'none' })])], [['A1', 'ate']], day), z, zero, 2).trace!, c = new Calendar(8, 5); for (const s of tr.segs) if (s.s === 'setup') { expect(c.open((s.t0 + s.t1) / 2)).toBe(true); }
  });
  it('says what a unit waits for: a machine, or a person beside a free machine', () => {
    const p = prod(60, [step('a', 'Test rack', { run: 150, attend: 'full' })], { arrCv: 1 }), mk = (racks: number, people: number) => evaluate(lab([p], Array.from({ length: racks }, (_, k) => [`A${k}`, 'ate'] as [string, string]), { staff: [{ role: 'Technician', count: people }] }), z, zero);
    const few = mk(4, 1), tight = mk(1, 4); expect(few.spent.people).toBeGreaterThan(30); expect(few.spent.machine).toBeCloseTo(0, 6); expect(tight.spent.machine).toBeGreaterThan(30); expect(tight.spent.people).toBeCloseTo(0, 6); expect(few.spent.people).toBeCloseTo(tight.spent.machine, 4);
  });
  it('finishes less when overloaded, unless people finish units before starting new ones', () => {
    const p = (demand: number) => prod(demand, ['a', 'b', 'c'].map(id => step(id, 'Test rack', { run: 60, attend: 'full' }))), mk = (demand: number, rule: 'oldest' | 'finish') => evaluate(lab([p(demand)], [['A1', 'ate'], ['A2', 'ate']], { rule }), z, zero).week.m, cap = 168 / 3;
    expect(mk(2 * cap, 'finish')).toBeCloseTo(cap, 0); expect(mk(2 * cap, 'oldest')).toBeLessThan(0.8 * cap); expect(mk(0.7 * cap, 'oldest')).toBeCloseTo(0.7 * cap, 0);
  });
  it('is repeatable, and what-if runs meet the same luck', () => { const l = lab([prod(30, [step('a', 'Test rack', { run: 100, cv: 0.5 })], { arrCv: 1 })], [['A1', 'ate']]), a = evaluate(l, z, zero), b = evaluate(l, z, zero); expect(a.lead.m).toBe(b.lead.m); const f = structuredClone(l); f.products[0].route[0].run = 99; const c = evaluate(f, z, zero); expect(c.outs[0].released).toBe(a.outs[0].released); expect(c.lead.m).toBeLessThan(a.lead.m); });
  it('refuses machines that cannot do the test', () => { const s = step('t', 'Thermal chamber', { kind: 'thermal', load: 4, thermal: { lo: -90, hi: 85, dwell: 10, ramp: 5, cycles: 2, ref: 'air', tol: 2 } }), d = (part: string) => ({ id: 'x', part, x: 0, y: 0, rot: 0 as const, props: {} }); expect(ability(d('te-1027c'), s, prod(1, [s])).ok).toBe(false); expect(ability(d('sig-m170'), s, prod(1, [s])).ok).toBe(true); expect(LAB_PARTS.length).toBeGreaterThan(20); });
});

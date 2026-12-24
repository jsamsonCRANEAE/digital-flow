import { describe, expect, it } from 'vitest';
import type { Project } from '../../src/types';
import { firstPanel } from '../../src/bench/jobs';
import { newSim, StepRunner } from '../../src/engine/runner';
import { review } from '../../src/engine/review';
import { lengthFn } from '../../src/scene/geometry';
import { get } from '../example-suite';
import { asPredicted, blind, boxFit, boxOnWorstDay, coolingFor, dayWarn, heatChecked, heatToAdd, judge, plan, riseAt, stamp, wireFit, type Plan, type Reading } from '../../src/build/measure';
import { withVals } from './all';

const at = (p: Plan, id: string) => p.readings.find(r => r.id === id)!;
const fake = (o: Partial<Reading> = {}): Reading => ({ id: 'x', no: 'M1', stage: 'rest', kind: 'v', what: '', how: '', at: [], want: 24, rests: '', low: [], high: [], ...o });
const none = { heat: { rise: 10, room: 25 } } as Plan;

describe('what the model says each reading should be', () => {
  it('splits the supply current over its fuses the way Kirchhoff would', async () => {
    const p = (await plan(firstPanel()))!; expect(p.runs).toBe(true); expect(p.stuck).toBeNull();
    expect(at(p, 'a:F1:run').want + at(p, 'a:F2:run').want).toBeCloseTo(at(p, 'a:PS1:run').want, 2);
    expect(at(p, 'a:PS1:run').want).toBeGreaterThan(at(p, 'a:PS1:rest').want + 0.05); // the lamp, the relay and the light are on
  });
  it('follows the supply and the room on the day', async () => {
    const base = get('heater'), a = (await plan(base))!, b = (await plan(withVals(base, { supply: '218.4', room: '21.5' })))!; // 5 % high
    expect(at(b, 'a:CB1:run').want / at(a, 'a:CB1:run').want).toBeCloseTo(1.05, 2); expect(at(a, 'ohm:HTR1').want).toBeCloseTo(120 ** 2 / 500, 3); expect(at(b, 'ohm:HTR1').want).toBe(at(a, 'ohm:HTR1').want);
    expect(b.heat.room).toBe(21.5); expect(at(b, 'box').want).toBeCloseTo(21.5 + b.heat.rise, 6); expect(b.heat.worst.room).toBe(base.ambient);
  }, 30_000);
  it('uses the heat of a heater that is holding, not one that is warming up', async () => {
    const pr = get('heater'), s = newSim(pr, lengthFn(pr)), r = new StepRunner(s, pr.safety!.setup); while (!r.done) { s.step(); r.tick(); } while (s.t < 120) s.step(); let e = 0; for (let i = 0; i < 20000; i++) { s.step(); e += s.pEnc; }
    const p = (await plan(pr))!; expect(p.heat.watts / (e / 20000)).toBeCloseTo(1, 2); expect(at(p, 'a:PS1:run').want).toBeGreaterThan(1.6);
  }, 60_000);
  it('says so when the machine never runs', async () => { const p = (await plan(get('broken')))!; expect(p.stuck).toMatch(/never reaches its running state/); expect(p.readings.some(r => r.stage === 'run' || r.stage === 'soak')).toBe(false); }, 30_000);
  it('can be called off', async () => expect(await plan(firstPanel(), () => true)).toBeNull());
});

describe('calling a gap', () => {
  const j = (s: string, r = fake(), m = {}) => judge(r, none, { vals: { x: s, room: '25.0' }, ...m });
  it('needs the gap to stand with the instrument at the end of its range', () => {
    expect(j('24.31')!.verdict).toBe('ok'); expect(j('26.10')!.verdict).toBe('off'); expect(j('25.20')!.verdict).toBe('unsure'); expect(j('22.80')!.verdict).toBe('unsure'); expect(j('21.0')!.verdict).toBe('off');
    expect(j('25.20', fake(), { acc: { v: 0 }, flag: { v: 4 } })!.verdict).toBe('off');
  });
  it('counts how finely it was read', () => { const a = { acc: { v: 0 } }; expect(j('24', fake(), a)!.u).toBeCloseTo(0.5); expect(j('24.0', fake(), a)!.u).toBeCloseTo(0.05); expect(j('24,00', fake(), a)!.u).toBeCloseTo(0.005); });
  it('leaves out what is not a reading', () => { for (const s of ['', ' ', 'OL', '12 V', '1e3', '--']) expect(j(s), s).toBeNull(); });
  it('judges the box on its rise, and only with the room read', () => { const r = fake({ kind: 'c', want: 35 }); expect(j('37.0', r)!.gap / j('37.0', r)!.base).toBeCloseTo(0.2); expect(judge(r, none, { vals: { x: '37.0' } })).toBeNull(); });
  it('stops at a supply that is not the one on the drawing', () => { const p = firstPanel(); expect(dayWarn(withVals(p, { supply: '240' }))).toMatch(/Stop/); expect(dayWarn(withVals(p, { supply: '117.8', room: '22' }))).toBeNull(); expect(dayWarn(withVals(get('motor'), { supply: '240' }))).toMatch(/Stop/); expect(dayWarn(withVals(get('motor'), { supply: '214' }))).toBeNull(); });
});

describe('the box test', () => {
  it('warns that a small panel makes too little heat, and says how much would do', async () => {
    const pr = firstPanel(), p = (await plan(pr))!, m = { vals: {} }; expect(p.heat.rise).toBeLessThan(2); expect(blind(at(p, 'box'), p, m)).toBe(true);
    const add = heatToAdd(p, m)!; expect(add.ok).toBe(true); const q = (await plan(withVals(pr, { extra: String(add.watts) })))!; expect(blind(at(q, 'box'), q, m)).toBe(false); expect(heatToAdd(q, m)).toBeNull(); expect(at(q, 'box').want).toBeCloseTo(add.box, 1);
  });
  it('warms the way the simulator does', () => {
    const pr = firstPanel(), s = newSim(pr, lengthFn(pr)); s.run(4); const w = s.pEnc, t0 = s.tEnc; s.thermalSpeed = 600; s.run(6); // an hour of warming in six seconds
    const e = s.enc.p, h = { watts: w, extra: 0, k: e.k, area: e.area, cap: e.heatCap, hours: 1 }; expect((s.tEnc - t0) / riseAt(h)).toBeCloseTo(1, 1);
  });
  it('works a cooling figure back out of any rise it could have caused', () => {
    for (const watts of [5, 40, 90]) for (const k of [1.5, 3.3, 5.5, 12, 30]) for (const hours of [0.5, 2, 9]) { const h = { watts, extra: 10, k, area: 0.93, cap: 9870, hours }; expect(coolingFor({ ...h, k: 5.5 }, riseAt(h))! / k).toBeCloseTo(1, 6); }
    const h = { watts: 40, extra: 0, k: 5.5, area: 0.93, cap: 9870, hours: 0.1 }; expect(coolingFor(h, 2)).toBeNull(); expect(coolingFor(h, 0)).toBeNull();
  });
  it('gives a reason when there is no figure to be had', async () => {
    const pr = withVals(firstPanel(), { extra: '35', room: '24.0' }), p = (await plan(pr))!, fit = (box: string) => boxFit(p, { vals: { ...pr.measured!.vals, box } });
    expect(fit('23.8')).toMatch(/no warmer/); expect(fit('24.9')).toMatch(/only good to/); expect(fit('150')).toMatch(/could manage/); expect(typeof fit('36.0')).toBe('object'); expect(boxFit(p, { vals: {} })).toBeNull();
  });
});

describe('learning from a real panel', () => {
  /** A stand-in for the real thing: the same design in a world where boxes cool worse and wire runs longer. */
  const world = { k: 4.1, wire: 1.17, from: 'the world' }, digits = { mm: 0, ohm: 1, v: 2, a: 3, c: 1 } as const;
  const measure = async (pr: Project, day: Record<string, string>) => { const real = (await plan({ ...withVals(pr, day), fit: world }))!; return { ...day, ...Object.fromEntries(real.readings.map(r => [r.id, r.want.toFixed(digits[r.kind])])) }; };
  it('finds the figures the real panel was made with, and nothing else wrong', async () => {
    const pr = firstPanel(), day = { supply: '118.6', room: '22.4', hours: '3', extra: '35' }, q = withVals(pr, await measure(pr, day)), p = (await plan(q))!, m = q.measured!, J = p.readings.map(r => [r, judge(r, p, m)!] as const);
    expect(J.filter(([r]) => r.kind === 'v' || r.kind === 'a').every(([, j]) => j.verdict === 'ok')).toBe(true); expect(judge(at(p, 'box'), p, m)!.verdict).toBe('off'); expect(heatChecked(p, m)).toBe('ok');
    const w = wireFit(q, p, m)!, b = boxFit(p, m)!; expect(w.factor).toBeCloseTo(world.wire, 2); expect(w.now / w.was).toBeCloseTo(world.wire, 2); if (typeof b === 'string') throw new Error(b); expect(b.k).toBeCloseTo(world.k, 1); expect(b.lo!).toBeLessThan(world.k); expect(b.hi!).toBeGreaterThan(world.k); expect(b.hi!).toBeLessThan(5.5);
    // The heat the page itself recommends is enough to show a box that cools a quarter worse.
    expect(heatToAdd((await plan(withVals(pr, { room: '22.4' })))!, { vals: {} })!.watts).toBeLessThanOrEqual(35);
    const d = boxOnWorstDay(p, b.k); expect(d.t).toBeCloseTo(review({ ...pr, fit: { k: b.k, from: '' } }, lengthFn(pr)).thermal.tEnc, 6);
    // Once used, the page still shows what was predicted before; a fresh design starts from the corrected figures.
    const used: Project = { ...q, fit: { k: b.k, wire: w.factor, from: pr.name }, measured: { ...m, base: null } }; expect(asPredicted(used).fit).toBeUndefined(); expect((await plan(used))!.readings.map(r => r.want)).toEqual(p.readings.map(r => r.want));
    const next = (await plan({ ...withVals(pr, day), fit: used.fit }))!; for (const r of next.readings) expect(judge(r, next, m)!.verdict, r.id).toBe('ok');
  }, 30_000);
  it('needs three wires, and notices when the design has moved on', async () => {
    const pr = firstPanel(), p = (await plan(pr))!, c = p.readings.filter(r => r.kind === 'mm'), m = { vals: Object.fromEntries(c.slice(0, 2).map(r => [r.id, '500'])) }; expect(wireFit(pr, p, m)).toBeNull();
    const q = structuredClone(pr); q.name = 'Renamed'; q.devs[1].desc = 'Another label'; expect(stamp(q)).toBe(stamp(pr)); q.wires.pop(); expect(stamp(q)).not.toBe(stamp(pr));
  });
});

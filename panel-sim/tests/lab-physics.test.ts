import { describe, expect, it } from 'vitest';
import { area, fits, G, grms, LBF, n2Gas, o2Spill, o2Steady, runProfile, runVibe, SCREEN, speed, travel } from '../src/lab/physics';
import { labPart, kva } from '../src/lab/catalog';
import { Floor, foot, front, keep, over } from '../src/lab/floor';
import type { ThermalProfile } from '../src/lab/types';
import { lab } from './lab-helpers';

const te = labPart('te-1027c').ch!, prof = (m: Partial<ThermalProfile> = {}): ThermalProfile => ({ lo: -40, hi: 85, dwell: 10, ramp: 0, cycles: 1, ref: 'air', tol: 2, ...m }), light = { kg: 0.001, size: [0.01, 0.01, 0.01] as [number, number, number], cp: 900, h: 30, watts: 0 }, box = { kg: 4, size: [0.3, 0.25, 0.12] as [number, number, number], cp: 900, h: 30, watts: 0 };

describe('chamber', () => {
  // Minutes from TestEquity's 1027C-EZ manual, page 7-1, and 1016C manual, page 7-1, after a soak at the start temperature.
  const soak = (id: string, from: number, down: boolean, u: Parameters<typeof runProfile>[2]) => { const r = runProfile(labPart(id).ch!, prof({ lo: down ? -72 : from, hi: 130, dwell: 1 }), u, 1, from), i = down ? 0 : r.trace.findIndex(q => q[0] > 1.01); return (to: number) => r.trace.slice(i).find(q => (down ? q[2] <= to : q[2] >= to))![0] - (down ? 0 : 1); };
  const lb80 = { kg: 36.29, size: [0.4, 0.4, 0.2] as [number, number, number], cp: 900, h: 59 / 0.64, watts: 0 };
  it.each([
    ['1027C with 80 lb of aluminium, 85 °C down', 'te-1027c', 85, lb80, { 23: 15, 0: 26, [-20]: 35, [-40]: 48, [-55]: 59, [-65]: 68 }, 0.12],
    ['1027C empty, 85 °C down', 'te-1027c', 85, light, { 23: 9, 0: 15, [-20]: 21, [-40]: 28, [-55]: 35, [-65]: 40 }, 0.17],
    ['1027C empty, 23 °C down', 'te-1027c', 23, light, { [-40]: 11, [-55]: 14, [-65]: 18 }, 0.3],
    ['1027C empty, -40 °C up', 'te-1027c', -40, light, { 50: 11, 85: 17, 125: 24 }, 0.07],
    ['1016C empty, 85 °C down', 'te-1016c', 85, light, { 0: 12, [-20]: 17, [-40]: 23, [-55]: 29, [-65]: 35 }, 0.12],
  ] as const)('repeats the published times: %s', (_, id, from, u, pub, tol) => { const at = soak(id, from, from > 0, u as any); for (const [to, min] of Object.entries(pub)) expect(Math.abs(at(+to) - min) / min, `${from} to ${to}: ${at(+to).toFixed(1)} against ${min} min`).toBeLessThan(tol); });

  it('follows a slow programmed ramp exactly', () => { const r = runProfile(te, prof({ ramp: 2, dwell: 30, cycles: 4 }), light, 1); expect(r.up).toBeCloseTo(2, 1); expect(r.down).toBeCloseTo(2, 1); expect(r.cycle).toBeCloseTo(2 * (125 / 2 + 30), -1); });
  it('slows down as it is loaded', () => { const a = runProfile(te, prof({ ramp: 5, ref: 'product' }), box, 2), b = runProfile(te, prof({ ramp: 5, ref: 'product' }), box, 24); expect(b.cycle).toBeGreaterThan(a.cycle * 1.3); expect(b.up).toBeLessThan(a.up); });
  it('makes the product lag by its own time constant', () => { const r = runProfile(te, prof({ ref: 'product', dwell: 1 }), box, 1), tau = (box.kg * box.cp) / (box.h * area(box.size)) / 60; const swing = r.toTemp / 2; expect(swing).toBeGreaterThan(tau * 1.5); expect(swing).toBeLessThan(tau * 8); });
  it('scales with the number of cycles', () => { const one = runProfile(te, prof({ cycles: 8, ramp: 4 }), box, 6), two = runProfile(te, prof({ cycles: 16, ramp: 4 }), box, 6); expect(two.min - one.min).toBeCloseTo(8 * one.cycle, 3); });
  it('lets a powered unit sit above the air', () => { const r = runProfile(te, prof({ ref: 'product' }), { ...box, watts: 60 }, 4); expect(r.rise).toBeCloseTo(60 / (30 * area(box.size)), 5); expect(r.reaches).toBe(true); });
  it('admits when it cannot get there', () => { expect(runProfile(te, prof({ lo: -72 }), { ...box, watts: 400 }, 12).reaches).toBe(false); expect(runProfile(te, prof({ hi: 180 }), light, 1).reaches).toBe(false); });
  it('uses nitrogen only in nitrogen chambers, and at least the heat balance', () => { const s = labPart('sig-m170').ch!, r = runProfile(s, prof({ cycles: 5, ramp: 10 }), box, 6); expect(r.ln2Kg).toBeGreaterThan((5 * 125 * (s.ca + 6 * 4 * 900)) / (199e3 + 1040 * 280)); expect(runProfile(te, prof(), box, 6).ln2Kg).toBe(0); });
  it('counts how many units fit', () => { expect(fits([1, 1, 1], [0.45, 0.45, 0.45], 0.03)).toBe(8); expect(fits([0.2, 0.2, 0.2], [0.3, 0.3, 0.1])).toBe(0); });
});
describe('shaker', () => {
  it('gets the screening profile right', () => { expect(grms(SCREEN)).toBeCloseTo(6.06, 2); });
  it('matches a flat spectrum in closed form', () => { const p: [number, number][] = [[20, 0.1], [2000, 0.1]]; expect(grms(p)).toBeCloseTo(Math.sqrt(198), 6); const x = Math.sqrt(((0.1 * G * G) / (2 * Math.PI) ** 4) * ((20 ** -3 - 2000 ** -3) / 3)); expect(travel(p)).toBeCloseTo(6000 * x, 6); expect(speed(p)).toBeCloseTo(3 * Math.sqrt(((0.1 * G * G) / (2 * Math.PI) ** 2) * (1 / 20 - 1 / 2000)), 6); });
  it('finds the force from moving mass times level', () => { const s = labPart('ud-s402').sh!, v = { psd: SCREEN, axes: 3, perAxis: 10, reconfig: 15, fixtureKg: 20 }, r = runVibe(s, v, 5, 2); expect(r.force).toBeCloseTo((s.armKg + 30) * 6.057 * G, -1); expect(r.min).toBe(60); expect(r.ok).toBe(true); expect(s.random / LBF).toBeCloseTo(4000); expect(runVibe(s, { ...v, psd: SCREEN.map(([f, a]) => [f, a * 16]) }, 40, 2).ok).toBe(false); });
});
describe('nitrogen and power', () => {
  it('dilutes air by the well-mixed balance', () => { expect(o2Steady(1000, 0)).toBeCloseTo(20.9); expect(o2Steady(1000, 100)).toBeCloseTo(19); expect(o2Spill(100, 0)).toBeCloseTo(20.9); expect(o2Spill(1000, 180)).toBeCloseTo(20.9 * (1 - 0.12528)); expect(n2Gas(807)).toBeCloseTo(696); });
  it('adds three-phase power correctly', () => expect(kva(labPart('te-1027c').elec)).toBeCloseTo(12.61, 2));
});
describe('floor', () => {
  const l = lab([], [['A', 'bench'], ['B', 'bench']]);
  it('turns footprints and clearances with the equipment', () => { const d = { ...l.devs[0], part: 'te-1027c', x: 5, y: 5 }, r = foot(d); expect(r.x1 - r.x0).toBeCloseTo(49 * 0.0254); const q = foot({ ...d, rot: 90 }); expect(q.y1 - q.y0).toBeCloseTo(49 * 0.0254); expect(front({ ...d, rot: 180 })[1]).toBeLessThan(5); const k = keep({ ...d, rot: 90 }); expect(k.x1 - q.x1).toBeCloseTo(24 * 0.0254); expect(over(r, r)).toBe(true); });
  it('walks straight when it can and round things when it must', () => { const f = new Floor(l); expect(f.length([1, 8], [9, 8])).toBeCloseTo(8, 0); const m = { ...l, devs: [{ id: 'W', part: 'wall', x: 6, y: 4, rot: 90 as const, props: { size: [8, 0.12, 2.4] as [number, number, number] } }] }, g = new Floor(m); expect(g.length([4, 2], [8, 2])).toBeGreaterThan(11); const shut = { ...m, devs: [{ ...m.devs[0], y: 5, props: { size: [10, 0.12, 2.4] as [number, number, number] } }] }; expect(new Floor(shut).path([4, 2], [8, 2])).toBeNull(); });
});

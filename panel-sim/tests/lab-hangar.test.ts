import { describe, expect, it } from 'vitest';
import { LAB_PARTS } from '../src/lab/catalog';
import { checkLab } from '../src/lab/check';
import { LAB_EXAMPLES } from '../src/lab/examples';
import { distances, fine, Floor, hangs } from '../src/lab/floor';
import { plan, simulate } from '../src/lab/flow';
import { shorten } from '../src/lab/study';
import type { LabProject } from '../src/lab/types';
import { hung, lightOf } from '../src/lux/bench';
import { lab, prod, step } from './lab-helpers';

const hangar = () => LAB_EXAMPLES.find(e => e.id === 'hangar')!.make(), room = (w: number, d: number, h: number, more: Partial<LabProject['room']> = {}) => ({ w, d, h, doors: [{ wall: 's' as const, at: w / 2, w: 1.8, h: 2.1, exit: true }], kva: 2000, coolKw: 500, fresh: 90000, floorKpa: 50, ...more });
const codes = (l: LabProject) => checkLab(l).map(f => f.code), put = (l: LabProject, id: string, part: string, x: number, y: number, props = {}) => { l.devs.push({ id, part, x, y, rot: 0, props }); return l; };

describe('walking in a very large building', () => {
  it('reaches every open spot of an empty hall, however far', () => {
    for (const [w, d] of [[72, 48], [150, 120], [200, 200]]) { const f = new Floor({ ...lab([], []), room: room(w, d, 12) }), far = f.farthest([[1, 1]])!; expect(far.m).toBeCloseTo(Math.hypot(w - 1.4, d - 1.4), -0.3); expect(Math.abs(f.length([1, 1], [w - 1, d - 1]) / Math.hypot(w - 2, d - 2) - 1)).toBeLessThan(0.02); expect(f.joins([1, 1], [w - 1, 1])).toBe(true); }
  });
  it('keeps the fine grid for any normal building', () => { expect(fine({ w: 14, d: 10 })).toBe(0.1); expect(fine({ w: 100, d: 100 })).toBe(0.1); expect(fine({ w: 200, d: 200 })).toBeCloseTo(0.2); });
  it('still walks round things', () => { const l = put({ ...lab([], []), room: room(100, 60, 12) }, 'W', 'wall', 50, 25, { size: [0.2, 50, 3] }), f = new Floor(l); expect(f.length([30, 5], [70, 5])).toBeGreaterThan(2 * Math.hypot(20, 45)); });
});
describe('overhead cranes', () => {
  const base = () => put({ ...lab([], []), room: room(40, 30, 12) }, 'CN1', 'crane', 20, 12);
  it('leaves the floor under it free', () => { const l = put(base(), 'J', 'jig', 20, 6); expect(codes(l)).not.toContain('OVERLAP'); expect(hangs(l.devs[0])).toBe(true); expect(new Floor(l).length([20, 9], [20, 25])).toBeCloseTo(16, 0); });
  it('finds what it would hit, with 3 in to spare', () => { expect(codes(put(base(), 'J', 'jig', 20, 6, { size: [9, 1.8, 7.9] }))).not.toContain('CRANE-CLEAR'); expect(codes(put(base(), 'J', 'jig', 20, 6, { size: [9, 1.8, 7.95] }))).toContain('CRANE-CLEAR'); expect(codes(put(base(), 'J', 'jig', 20, 27, { size: [9, 1.8, 7.95] }))).not.toContain('CRANE-CLEAR'); });
  it('knows when it does not fit under the roof', () => { const l = base(); l.room.h = 9; expect(codes(l)).toContain('HEIGHT'); });
  it('refuses a lift beyond its rating', () => { const l = base(); l.products = [prod(1, [step('l', 'Overhead crane', { load: 2 })], { kg: 2600 })]; expect(codes(l)).toContain('LIFT'); l.products[0].kg = 2400; expect(codes(l)).not.toContain('LIFT'); });
  it('two cranes may share floor only at different heights', () => { const l = put(base(), 'CN2', 'crane', 22, 12); expect(codes(l)).toContain('OVERLAP'); l.devs[1].props = { up: 5 }; expect(codes(l)).not.toContain('OVERLAP'); });
  it('is a station people can walk to', () => { const l = put(put(base(), 'J', 'jig', 20, 12.5), 'B', 'bench', 5, 5), D = distances(l); expect(D.dist('CN1', 'B')).toBeGreaterThan(8); expect(D.dist('CN1', 'B')).toBeLessThan(25); });
});
describe('a big building asks for more', () => {
  it('measures the longest way out', () => { const l = { ...lab([], []), room: room(120, 60, 12) }; const f = checkLab(l).find(x => x.code === 'EXIT-FAR')!; expect(f.title).toMatch(/8[0-9] m/); l.room.doors.push({ wall: 'e', at: 30, w: 1, h: 2.1, exit: true }, { wall: 'w', at: 30, w: 1, h: 2.1, exit: true }); expect(codes(l)).not.toContain('EXIT-FAR'); });
  it('sees a rack the forklift cannot drive to', () => { const l = { ...lab([], []), room: room(40, 20, 8) }; put(l, 'FL1', 'truck', 5, 10); put(l, 'PR1', 'prack', 35, 1); expect(codes(l)).not.toContain('TRUCK'); put(l, 'W1', 'wall', 20, 4.6, { size: [0.2, 9.2, 3] }); put(l, 'W2', 'wall', 20, 15.6, { size: [0.2, 8.8, 3] }); expect(codes(l)).toContain('TRUCK'); });
  it('hangs high bays, clear of the crane', () => { const l = put({ ...lab([], []), room: room(40, 30, 14) }, 'CN1', 'crane', 20, 12, { up: 11.5 }), h = hung(l, lightOf(l)); expect(h.length).toBeGreaterThan(20); expect(h.every(x => x.lamp === 'bay' && x.z >= 13.1 && x.z < 14)).toBe(true); });
});
describe('the sample hangar', () => {
  it('has a sound layout and keeps up', () => { const l = hangar(), f = checkLab(l); expect(f.filter(x => x.sev === 'error')).toEqual([]); expect(f.map(x => x.code).sort()).toEqual(['RAMP', 'UNUSED']); const o = simulate(plan(l), { seed: 1, weeks: 40, warm: 8 }); expect(o.week).toBeGreaterThan(26); expect(o.done.every((n, i) => Math.abs(n / l.products[i].demand - 1) < 0.2)).toBe(true); });
  it('notices what a move breaks', () => { const l = hangar(); l.devs.find(d => d.id === 'FC1')!.props = { size: [6.5, 4.4, 8.2] }; l.devs.find(d => d.id === 'PB1')!.x = 46; const c = codes(l); expect(c).toContain('CRANE-CLEAR'); expect(c).toContain('OVERLAP'); });
  it('marks every hangar size as typical or says where it was read', () => { const l = LAB_PARTS.filter(p => p.cat === 'Hangar and warehouse'); expect(l.length).toBe(10); for (const p of l) expect(p.prov === 'typical' || !!p.src, p.id).toBe(true); });
  it('never lets the layout search move the crane or anything pinned', async () => { const l = hangar(); let n = 0; const r = await shorten(l, () => {}, () => ++n > 40, 1); for (const d of l.devs.filter(d => d.pinned || d.part === 'crane')) { const e = r.lab.devs.find(x => x.id === d.id)!; expect([e.x, e.y, e.rot]).toEqual([d.x, d.y, d.rot]); } });
});

import { describe, expect, it } from 'vitest';
import { LAB_EXAMPLES } from '../src/lab/examples';
import { LAB_PARTS } from '../src/lab/catalog';
import { labReport } from '../src/lab/report';
import type { LabProject, Rot } from '../src/lab/types';
import { blocks, grid, hung, lightKey, lightOf, luxNow, meterFit, remedies, TASKS, taskOf, where } from '../src/lux/bench';
import { lightFinds } from '../src/lux/finds';
import { STOCK } from '../src/lux/lamps';

const make = (i: number) => LAB_EXAMPLES[i].make(), at = (l: LabProject, id: string) => luxNow(l, false).benches.find(b => b.id === id)!;
describe('light at each bench', () => {
  it('measures in open air: no measuring point is inside the machine it belongs to, whichever way it faces', () => { for (const p of LAB_PARTS) for (const rot of [0, 90, 180, 270] as Rot[]) { const l = { ...make(3), devs: [{ id: 'X', part: p.id, x: 5, y: 5, rot, props: {} }] }, w = where(l.devs[0]); if (!w) continue; for (const [x, y, z] of w.pts) for (const b of blocks(l, 0.3)) expect(x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1 && z > b.z0 && z < b.z1, `${p.id} ${rot}`).toBe(false); } });
  it('gives every kind of place a target that exists', () => { for (const p of LAB_PARTS) expect(TASKS[taskOf({ id: 'X', part: p.id, x: 0, y: 0, rot: 0, props: {} })]).toBeDefined(); expect(taskOf({ id: 'X', part: 'bench', x: 0, y: 0, rot: 0, props: {}, task: 'fine' })).toBe('fine'); });
  it('keeps a bench lamp over its bench when the bench moves and turns', () => { const l = make(0); l.light = lightOf(l); const b = l.devs.find(d => d.id === 'BE1')!, was = at(l, 'BE1').direct; b.x = 7; b.y = 5; b.rot = 0; const lamp = hung(l, l.light).find(v => v.dev === 'BE1')!; expect(Math.hypot(lamp.x - 7, lamp.y - 5)).toBeLessThan(0.3); expect(at(l, 'BE1').direct).toBeGreaterThan(was * 0.7); });
  it('gives twice the light for twice the lamps, and less as walls darken', () => { const l = make(0); l.light = { ...lightOf(l), lamps: lightOf(l).lamps.filter(v => !v.dev) }; const one = at(l, 'IN1').avg, two = at({ ...l, light: { ...l.light, lamps: [...l.light.lamps, ...l.light.lamps] } }, 'IN1').avg, dim = at({ ...l, light: { ...l.light, wall: 0.1, ceil: 0.3 } }, 'IN1').avg; expect(two / one).toBeCloseTo(2, 3); expect(dim).toBeLessThan(one * 0.9); });
  it('spaces a grid evenly, half a gap from the walls', () => { const g = grid({ w: 12, d: 8 } as LabProject['room'], 'x', 3, 2, 3, 0); expect(g.map(v => v.x)).toEqual([2, 6, 10, 2, 6, 10]); expect(g.map(v => v.y)).toEqual([2, 2, 2, 6, 6, 6]); });
  it('names the dark places, and its fixes reach the targets they claim', () => {
    const l = make(0), now = luxNow(l, false), f = lightFinds(l, now), dark = now.benches.filter(b => b.need && b.avg * 0.8 < b.need * 0.995).map(b => b.id); expect(dark.length).toBeGreaterThan(0); expect(f.flatMap(v => v.refs).sort()).toEqual([...dark].sort());
    const g = remedies(l, now); let r = g.next(); while (!r.done) r = g.next(); expect(r.value.length).toBeGreaterThan(0); for (const m of r.value) { const again = luxNow({ ...l, light: m.light }, false), low = again.benches.filter(b => b.need && b.avg * 0.8 < b.need * 0.995).map(b => b.id); expect(low).toEqual(m.low); expect(m.watts).toBeCloseTo(again.watts - now.watts, 6); } expect(r.value.some(m => !m.low.length)).toBe(true);
  }, 60000);
  it('learns from meter readings and points at the bench that does not fit', () => { const l = make(0), x = luxNow(l, false), set = (id: string, k: number) => { l.devs.find(d => d.id === id)!.meter = x.benches.find(b => b.id === id)!.avg * k; }; expect(meterFit(l, x)).toBeNull(); set('BE1', 0.7); set('AT1', 0.72); set('DK1', 0.71); set('IN1', 0.4); const f = meterFit(l, x)!; expect(f.keep).toBeCloseTo(0.705, 2); expect(f.odd).toEqual(['IN1']); });
  it('starts again only for changes that touch the light', () => { const l = make(0), k = lightKey(l), a = structuredClone(l); a.products[0].demand = 99; a.devs[0].meter = 300; a.light = { ...lightOf(a), keep: 0.6 }; expect(lightKey(a)).toBe(k); a.devs[0].x += 0.1; expect(lightKey(a)).not.toBe(k); });
  it('writes the light into the report', () => { const l = make(0), h = labReport(l, null, [], null, null, null, luxNow(l, false)); expect(h).toContain('Light where people work'); expect(h).toContain('Not yet checked with a light meter'); });
  it('runs on every example, closing the light in each room to a few percent', () => { for (const e of LAB_EXAMPLES) { const x = luxNow(e.make()); expect(x.gap).toBeLessThan(0.04); expect(Math.min(...x.map.v)).toBeGreaterThan(0); expect(x.benches.every(b => b.low > 0 && b.low <= b.avg)).toBe(true); } }, 60000);
  it('comes with lamps for the ceiling and for a bench', () => { expect(STOCK.some(s => !s.bench)).toBe(true); expect(STOCK.some(s => s.bench)).toBe(true); });
});

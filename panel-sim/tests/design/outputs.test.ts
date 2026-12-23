import { describe, expect, it } from 'vitest';
import { getPart } from '../../src/catalog';
import { design } from '../../src/design';
import { dxf, holes, sheet } from '../../src/design/drawing';
import { blankNeed, newItem, PRESETS, problems } from '../../src/design/need';
import { order, spend, stock } from '../../src/design/order';
import { made } from '../design-helpers';
import { EXAMPLES } from '../../src/projects';
import { frame } from '../../src/scene/geometry';

const preset = (id: string) => PRESETS.find(p => p.id === id)!.make();
describe('Order list', () => {
  it('cuts stock lengths without wishing for metal that is not there', () => { expect(stock([600, 600, 300], 1000)).toBe(2); expect(stock([600, 600, 600], 1000)).toBe(3); expect(stock([2500], 1000)).toBe(3); expect(stock([500, 500], 1000)).toBe(1); expect(stock([], 1000)).toBe(0); });
  for (const id of ['conveyor', 'heat', 'stand', 'monitor']) it(`buys whole packs and adds up: ${id}`, () => {
    const pr = made(preset(id)).project, o = order(pr);
    for (const l of o.lines) { if (l.unit === 'each') { expect(l.order * l.pack, l.mpn).toBeGreaterThanOrEqual(l.need); expect((l.order - 1) * l.pack, l.mpn).toBeLessThan(l.need); } expect(l.order, l.mpn).toBeGreaterThan(0); if (l.price) expect(l.usd).toBeCloseTo(l.unit === 'ft' ? (l.order / 500) * l.price.usd : l.order * l.price.usd, 6); else expect(l.usd).toBeNull(); }
    expect(o.usd).toBeCloseTo(o.lines.reduce((a, l) => a + (l.usd ?? 0), 0), 6); expect(o.unpriced).toBe(o.lines.filter(l => !l.price).length); expect(spend(pr, o).reduce((a, x) => a + x.usd, 0)).toBeCloseTo(o.usd, 6);
    // Every part in the panel is on the list, and no field device is priced as if it were known.
    const refs = new Set([...o.lines, ...o.field].flatMap(l => l.refs)); for (const d of pr.devs) if (getPart(d.part).model !== 'mains') expect(refs.has(d.id), d.id).toBe(true); for (const l of o.field) expect(l.usd).toBeNull();
  });
  it('says so when a part is no longer sold', () => { const gone = EXAMPLES.flatMap(e => order(e.make()).lines).filter(l => l.retired); for (const l of gone) expect(getPart(l.retired!.use!).mpn).toBeTruthy(); });
  it('never puts a discontinued part in a new design', () => { for (const p of PRESETS.slice(0, 4)) { const o = order(made(p.make()).project); expect(o.lines.filter(l => l.retired).map(l => l.mpn)).toEqual([]); } });
  it('never folds two different motors into one line', () => { const o = order(made(preset('conveyor')).project), m = o.field.filter(l => l.mpn.startsWith('Three-phase motor')); expect(m.map(l => [l.mpn.match(/([\d.]+) hp/)![1], l.need, l.refs.join()])).toEqual([['1', 1, 'M1'], ['2', 1, 'M2']]); });
  it('works on every example', () => { for (const e of EXAMPLES) { const o = order(e.make()); expect(o.lines.length, e.id).toBeGreaterThan(3); expect(Number.isFinite(o.usd)).toBe(true); } });
});
describe('Layout drawing', () => {
  const d = made(preset('heat')), pr = d.project, f = frame(pr);
  it('puts the handle hole in line with the disconnect behind it', () => { const ds = pr.devs.find(x => x.id === 'DS1')!, h = holes(pr).find(x => x.id === 'DS1')!; expect([h.x, h.y]).toEqual([ds.x, ds.y]); });
  it('keeps door holes on the door and clear of each other', () => { const hs = holes(pr); for (const h of hs) { expect(Math.abs(h.x)).toBeLessThan(f.w / 2 - 30); expect(Math.abs(h.y)).toBeLessThan(f.h / 2 - 30); for (const g of hs) if (g !== h) expect(Math.hypot(g.x - h.x, g.y - h.y), `${g.id} ${h.id}`).toBeGreaterThan(48); } });
  it('draws a balanced SVG and a DXF with one circle for each hole', () => {
    const s = sheet(pr); expect(s).not.toMatch(/NaN|undefined/); expect((s.match(/<g /g) ?? []).length).toBe((s.match(/<\/g>/g) ?? []).length);
    const x = dxf(pr).split('\r\n'); expect(x.join()).not.toMatch(/NaN|undefined/); expect(x.length % 2).toBe(1); expect(x.filter((v, i) => i % 2 && v === 'CIRCLE').length).toBe(holes(pr).length);
  });
});
describe('Briefs it should refuse', () => {
  const bad = (o: Parameters<typeof blankNeed>[0]) => { const r = design(blankNeed(o)); return r.ok ? '' : r.problems.join(' '); };
  it('explains each refusal', () => {
    expect(bad({})).toMatch(/at least one thing/); expect(bad({ isc: 22000, items: [newItem('switch', '208')] })).toMatch(/10 kA/); expect(bad({ supply: '120', items: [newItem('motor', '120')] })).toMatch(/three-phase/);
    expect(bad({ supply: '480', items: [{ ...newItem('heater', '480'), volts: 277, watts: 9000 } as any] })).toMatch(/Split it into 2 zones/); expect(bad({ ambient: 58, items: [newItem('switch', '208')] })).toMatch(/50 °C/);
    expect(bad({ items: [{ ...newItem('heater', '208'), limit: 121 } as any] })).toMatch(/high limit/);
  });
  it('honours a part the user chose, and drops it when it stops fitting', () => {
    const n = preset('heat'); n.over['ssr:HTR1'] = 'grsh-30'; const a = made(n), p = a.eng.picks.find(x => x.key === 'ssr:HTR1')!; expect(p.part).toBe('grsh-30'); expect(p.mine).toBe(true); expect(a.project.devs.find(x => x.id === p.devs[0])!.part).toBe('grsh-30');
    n.over = { disc: 'disc-40' }; n.items.push({ ...newItem('motor', '480'), hp: 15 } as any); const b = design(n); if (b.ok) expect(getPart(b.design.eng.picks.find(x => x.key === 'disc')!.part).p.amps).toBeGreaterThanOrEqual(b.design.eng.feeder.amps); expect(problems(n)).toEqual([]);
  });
});

import { describe, expect, it } from 'vitest';
import { app } from '../../src/ui/store';
import { firstPanel } from '../../src/bench/jobs';
import { design } from '../../src/design';
import { order } from '../../src/design/order';
import { PRESETS } from '../../src/design/need';
import { wireLength } from '../../src/scene/geometry';
import { buildSheet } from '../../src/build/sheet';
import { readingsCsv } from '../../src/build/MeasurePage';
import { plan } from '../../src/build/measure';
import { made } from './all';

describe('putting a measured figure to use', () => {
  it('changes this design, the brief and the next design, and comes out again cleanly', () => {
    app.open(made(0)); const before = structuredClone(app.pr), len = wireLength(app.pr, app.pr.wires[20]);
    app.record(m => { m.vals.room = '22'; }); expect(app.pr.measured!.of).toBeTruthy(); app.correct('k', 4); app.correct('wire', 1.2);
    expect(app.pr.fit).toEqual({ k: 4, wire: 1.2, from: before.name }); expect(app.pr.measured!.base).toBeNull(); expect(app.brief.fit).toEqual(app.pr.fit); expect(wireLength(app.pr, app.pr.wires[20]) / len).toBeCloseTo(1.2, 9); expect(app.sim.wires.get(app.pr.wires[20].id)!.len / len).toBeCloseTo(1.2, 9);
    const a = design(PRESETS[0].make()), b = design(app.brief); if (!a.ok || !b.ok) throw new Error('no design'); expect(b.design.project.fit).toEqual(app.pr.fit);
    const rise = (d: typeof a.design) => d.tEnc - d.project.ambient; if (a.design.box === b.design.box) expect(rise(b.design) / rise(a.design)).toBeGreaterThan(1.2);
    app.correct('wire', null); expect(app.pr.fit).toEqual({ k: 4, from: before.name }); app.correct('k', null); expect(app.pr.fit).toBeUndefined(); expect(app.brief.fit).toBeUndefined(); expect('base' in app.pr.measured!).toBe(false); expect(app.pr.need).toEqual(before.need); expect(app.pr.wires).toEqual(before.wires);
  }, 30_000);
  it('keeps an inherited figure when a new one is taken back', () => { app.open({ ...firstPanel(), fit: { k: 4.6, from: 'Panel one' } }); app.correct('k', 5.1); expect(app.pr.measured!.base).toEqual({ k: 4.6, from: 'Panel one' }); app.correct('k', null); expect(app.pr.fit).toEqual({ k: 4.6, from: 'Panel one' }); });
  it('writes readings down without disturbing the running panel, and undo takes them back', () => { app.open(firstPanel()); const s = app.sim; app.record(m => { m.vals.supply = '118'; }); expect(app.sim).toBe(s); expect(app.pr.measured!.vals.supply).toBe('118'); app.undo(); expect(app.pr.measured).toBeUndefined(); });
  it('orders more wire for a panel whose wire runs long', () => { const p = made(1), wire = (q: typeof p) => order(q).lines.filter(l => l.unit === 'ft' || /wire/i.test(l.name)).reduce((s, l) => s + l.need, 0); expect(wire({ ...p, fit: { wire: 1.5, from: '' } })).toBeGreaterThan(wire(p)); });
  it('keeps names from the project out of the markup, and out of formulas in the CSV', async () => {
    const p = firstPanel(); p.name = '<script>x</script>'; p.devs[1].desc = '<img src=x>'; const q = (await plan(p))!, html = buildSheet(p, q, null); expect(html).not.toMatch(/<script|<img src=x/); expect(readingsCsv({ ...p, measured: { vals: { supply: '=1+1' } } }, q)).toContain("'=1+1");
  });
});

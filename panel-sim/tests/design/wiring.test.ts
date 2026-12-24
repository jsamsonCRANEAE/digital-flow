import { describe, expect, it } from 'vitest';
import { getPart } from '../../src/catalog';
import { design } from '../../src/design';
import { review } from '../../src/engine/review';
import { newSim } from '../../src/engine/runner';
import { blankNeed, newItem } from '../../src/design/need';
import { randomNeed } from './random-need';

const made = Array.from({ length: 90 }, (_, i) => design(randomNeed(6001 + i))).flatMap(d => (d.ok ? [d.design.project] : []));

describe('wiring rules over many designs', () => {
  it('has enough designs to mean something', () => expect(made.length).toBeGreaterThan(50));
  it('never uses a motor switch as the main disconnect', () => { for (const p of made) for (const d of p.devs) expect(getPart(d.part).p.ul508, `${p.name} ${d.id}`).toBeFalsy(); });
  it('puts no more wires under a screw than its maker allows, and only in sizes that fit', () => {
    for (const p of made) { const on = new Map<string, number[]>(); for (const w of p.wires) for (const t of [w.a, w.b]) on.set(t, [...(on.get(t) ?? []), w.awg]);
      for (const [t, g] of on) { const [id, k] = t.split(':'), d = p.devs.find(x => x.id === id); if (!d) continue; const s = getPart(d.part).terms.find(x => x.id === k)!, at = `${p.name} ${t} ${d.part} ${g}`;
        expect(g.length, at).toBeLessThanOrEqual(s.maxWires ?? 8); const r = g.length > 1 && s.two ? s.two : s.awg; if (r) for (const a of g) { expect(a, at).toBeLessThanOrEqual(r[0]); expect(a, at).toBeGreaterThanOrEqual(r[1]); } } }
  });
  it('grounds every controller and heat sink that has a ground screw', () => { for (const p of made) for (const d of p.devs) if (['plc', 'crio', 'dinssr'].includes(getPart(d.part).look)) expect(p.wires.some(w => w.a === `${d.id}:PE` || w.b === `${d.id}:PE`), `${p.name} ${d.id}`).toBe(true); });
  it('fans a big feeder out from a distribution block', () => { const big = made.filter(p => p.devs.some(d => d.part === 'pdb-175')); expect(big.length).toBeGreaterThan(5); for (const p of big) expect(review(p).findings.filter(f => f.sev === 'error').map(f => f.title)).toEqual([]); }, 120000);
});

describe('a broken thermocouple', () => {
  it('never sends a CLICK heater to full power', () => {
    const r = design(blankNeed({ name: 'Oven', supply: '120', ctl: 'click', items: [{ ...newItem('heater', '120'), name: 'Zone', watts: 1000, volts: 120, sp: 150 } as any] })); if (!r.ok) throw new Error(r.problems.join()); const p = r.design.project, s = newSim(p, undefined, 0.002);
    const press = (dev: string) => { s.apply({ op: 'act', dev, v: true }); s.run(0.2); s.apply({ op: 'act', dev, v: false }); s.run(0.3); };
    s.run(3); press('PB3'); press('PB1'); s.run(1); const htr = p.devs.find(d => getPart(d.part).model === 'heater')!.id, tc = p.devs.find(d => getPart(d.part).model === 'tc')!.id;
    expect(s.models.get(htr)!.watts).toBeGreaterThan(700); s.setFault(tc, 'open'); s.run(4); let most = 0; for (let i = 0; i < 1500; i++) { s.step(); most = Math.max(most, s.models.get(htr)!.watts); } expect(most).toBeLessThan(5);
  }, 60000);
});

import { describe, expect, it } from 'vitest';
import { review } from '../../src/engine/review';
import { byHand, RIGS, suggest, type Rig } from '../../src/phys/rig';
import { line } from '../../src/phys/example';
import { lengthFn } from '../../src/scene/geometry';
import { get } from '../example-suite';
import { CAT, dry, go, up } from './rig-help';

describe('which machine suits which panel', () => {
  it('reads it from the parts', () => {
    expect(suggest(get('heater'), CAT).map(r => [r.kind, r.on.proc])).toEqual([['block', 'P1']]); expect(suggest(get('pressure'), CAT).map(r => r.kind)).toEqual(['vessel']); expect(suggest(get('motor'), CAT)).toMatchObject([{ kind: 'conveyor', on: { motor: 'M1' } }]);
  });
  it('sorts the sensors of the three-machine example by their names', () => {
    const p = line(), r = suggest(p, CAT), name = (id: string) => p.devs.find(d => d.id === id)?.desc; expect(r.map(x => x.kind)).toEqual(['conveyor', 'pump', 'cylinder']);
    expect([r[0].on.start, r[0].on.end, r[1].on.lt, r[2].on.back, r[2].on.out].map(name)).toEqual(['Box at the start', 'Box at the end', 'Tank level', 'Pusher back', 'Pusher out']);
    for (const d of r) for (const [role, , model] of RIGS[d.kind].on) if (d.on[role]) expect(CAT(p.devs.find(x => x.id === d.on[role])!.part).model).toBe(model);
  });
});

describe('belt, pump and air cylinder on one panel', () => {
  const p = line(), defs = suggest(p, CAT);
  it('passes the design check', () => expect(review(p, lengthFn(p)).findings.filter(f => f.sev === 'error').map(f => f.title)).toEqual([]));
  it('moves the box past both sensors, fills the tank and strokes the cylinder', () => {
    const s = up(p, defs); go(s, p.safety!.setup); const seen = new Set<string>(), on = (id: string) => (s.models.get(id)!.state as any).target; let lvl = 0;
    for (let i = 0; i < 6000; i++) { s.step(); for (const r of ['start', 'end']) if (on(defs[0].on[r])) seen.add(r); if (on(defs[2].on.out)) seen.add('out'); lvl = (s.rigs.get('R2') as Rig).out.level; }
    expect([...seen].sort()).toEqual(['end', 'out', 'start']); expect(lvl).toBeGreaterThan(9); const lt = s.models.get(defs[1].on.lt)!; expect(lt.sense).toBeCloseTo(lvl, 0);
    expect(Math.abs(s.volts(`${defs[1].on.lt}:+`, `${defs[1].on.lt}:-`).dc)).toBeGreaterThan(8); expect(s.unconverged).toBe(0);
  });
  it('leaves out only the tests that set a machine\'s own sensors by hand', () => expect(p.tests.filter(t => byHand(t, defs, p)).map(t => t.name)).toEqual(['Each sensor lands on its own input', 'Each reading matches its process']));
  for (const t of p.tests.filter(t => !byHand(t, defs, p))) it(`dry run: ${t.name}`, () => dry(p, t, defs, 0.002), 120000);
});

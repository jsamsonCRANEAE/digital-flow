import { describe, expect, it } from 'vitest';
import type { Motor } from '../../src/engine/models';
import { suggest, type Rig } from '../../src/phys/rig';
import { get } from '../example-suite';
import { CAT, dry, go, up } from './rig-help';

describe('the motor example with a real belt behind it', () => {
  const p = get('motor'), defs = suggest(p, CAT);
  it('runs up, turns the belt and carries the box', () => {
    const s = up(p, defs); go(s, p.safety!.setup); s.run(2); const r = s.rigs.get('R1') as Rig, m = s.models.get('M1') as Motor;
    expect(r.out.rpm).toBeGreaterThan(1740); expect(r.out.rpm).toBeLessThan(1800); expect(m.w).toBeCloseTo((r.out.rpm * Math.PI) / 30, 6);
    expect(r.out.v).toBeCloseTo((r.out.rpm * Math.PI / 30 / 20) * 0.05, 2); expect(Math.abs(r.out.slip)).toBeLessThan(5); expect(s.unconverged).toBe(0);
  });
  it('power into the shaft is power into the belt over the gearbox loss, plus the bearing', () => {
    const s = up(p, defs); go(s, p.safety!.setup); s.run(3); const o = (s.rigs.get('R1') as Rig).out, w = (o.rpm * Math.PI) / 30; let P = 0, N = 0; for (let i = 0; i < 1000; i++) { s.step(); P += (s.rigs.get('R1') as Rig).out.tau * w; N++; }
    expect(P / N / ((o.pull * o.v) / 0.9 + (0.05 + 1e-4 * w) * w)).toBeCloseTo(1, 2);
  });
  it('a heavier box draws more current', () => { const amps = [10, 150].map(load => { const s = up(p, [{ ...defs[0], p: { ...defs[0].p, load, mu: 0.4 } }]); go(s, p.safety!.setup); s.run(1); let a = 0; for (let i = 0; i < 200; i++) { s.step(); a += (s.models.get('M1') as Motor).amps / 200; } return a; }); expect(amps[1]).toBeGreaterThan(amps[0] * 1.1); });
  for (const t of p.tests) it(`its own dry run still passes: ${t.name}`, () => dry(p, t, defs), 120000);
});


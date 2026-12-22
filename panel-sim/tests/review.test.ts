import { describe, expect, it } from 'vitest';
import { lengthFn } from '../src/scene/geometry';
import { get } from './example-suite';
import { review } from '../src/engine/review';
import { outputCheckout } from '../src/engine/runner';

describe('broken on purpose', () => {
  const codes = (p = get('broken')) => review(p, lengthFn(p)).findings.map(f => f.code);
  it('reports each planted mistake', () => { const c = codes(); for (const k of ['WIRE-PROT', 'TC-POL', 'PE-DEV', 'DIODE-REV', 'COLOR', 'SSR-HOT']) expect(c).toContain(k); });
  it('admits it cannot judge the E-stop while the reversed diode keeps the panel dark', () => expect(codes()).toContain('ESTOP-UNK'));
  it('then finds the software-only E-stop once the diode is fixed', () => {
    const p = get('broken'), k = p.wires.find(w => w.a === 'K1:A1' && w.b === 'D1:A')!, a = p.wires.find(w => w.a === 'K1:A2' && w.b === 'D1:K')!;
    k.b = 'D1:K'; a.b = 'D1:A'; expect(codes(p)).toContain('ESTOP-SOFT');
  });
});
it('output checkout maps each output to the load it moves', () => {
  const pr = get('heater'), rows = outputCheckout(pr, lengthFn(pr));
  expect(rows.find(r => r.tag === 'Mod3/DO0')!.responds).toContain('SSR1'); expect(rows.find(r => r.tag === 'Mod3/DO2')!.responds).toEqual(['PL2']);
});

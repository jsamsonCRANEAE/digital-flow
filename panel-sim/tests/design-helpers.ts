import { describe, expect, it } from 'vitest';
import { getPart } from '../src/catalog';
import { type Design, design } from '../src/design';
import type { Need } from '../src/design/need';
import { review } from '../src/engine/review';
import { ringOut, runTest } from '../src/engine/runner';
import { lengthFn } from '../src/scene/geometry';

export const made = (n: Need): Design => { const r = design(n); if (!r.ok) throw new Error(r.problems.join(' | ')); return r.design; };

/** What every generated panel has to pass before anyone is told to buy parts for it. */
export function designSuite(name: string, need: () => Need) {
  describe(name, () => {
    const d = made(need()), pr = d.project, len = lengthFn(pr);
    it('refers only to terminals that exist, and lands no more wires than fit', () => {
      for (const w of pr.wires) for (const t of [w.a, w.b]) { const [id, ...r] = t.split(':'), dev = pr.devs.find(x => x.id === id); expect(dev, t).toBeTruthy(); expect(getPart(dev!.part).terms.map(x => x.id), t).toContain(r.join(':')); }
      expect(new Set(pr.devs.map(x => x.id)).size).toBe(pr.devs.length);
    });
    it('routes every wire with a sane length', () => { for (const w of pr.wires) { const l = len(w); expect(l, `${w.id} ${w.a} ${w.b}`).toBeGreaterThan(0.08); expect(l, `${w.id} ${w.a} ${w.b}`).toBeLessThan(9); } });
    it('passes the design review with no errors or warnings', () => {
      const r = review(pr, len); expect(r.findings.filter(f => f.sev !== 'info').map(f => `${f.code}: ${f.title} | ${f.detail}`)).toEqual([]);
      // The quick heat estimate used to size the box must not undercut the simulated one.
      expect(d.tEnc).toBeGreaterThan(r.thermal.tEnc - 2);
    });
    for (const t of pr.tests) it(`dry run: ${t.name}`, async () => { const r = await runTest(pr, t, { wireLen: len, dt: 0.002 }); expect(r.steps.filter(s => s.ok === false).map(s => `${s.i} ${JSON.stringify(s.step)} ${s.msg}`)).toEqual([]); expect(r.pass).toBe(true); });
    it('rings out clean', () => { expect(ringOut(pr, len).filter(x => !x.ok).map(x => `${x.w.id} ${x.ohms}`)).toEqual([]); });
  });
}

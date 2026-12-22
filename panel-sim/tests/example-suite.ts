import { describe, expect, it } from 'vitest';
import { EXAMPLES } from '../src/projects';
import { review } from '../src/engine/review';
import { newSim, ringOut, runTest, StepRunner } from '../src/engine/runner';
import { lengthFn } from '../src/scene/geometry';
import { getPart } from '../src/catalog';

export const get = (id: string) => EXAMPLES.find(e => e.id === id)!.make();
/** Checks every worked example has to pass. One file per example so they run in parallel. */
export function exampleSuite(id: string) {
  describe(id, () => {
  const pr = get(id), len = lengthFn(pr);
  it('refers only to terminals that exist', () => { for (const w of pr.wires) for (const t of [w.a, w.b]) { const [d, ...r] = t.split(':'); expect(getPart(pr.devs.find(x => x.id === d)!.part).terms.map(x => x.id), t).toContain(r.join(':')); } });
  it('routes every wire with a sane length', () => { for (const w of pr.wires) { const l = len(w); expect(l, w.id).toBeGreaterThan(0.09); expect(l, w.id).toBeLessThan(6); } });
  it('passes the design review with no errors', () => { const r = review(pr, len); const e = r.findings.filter(f => f.sev !== 'info').map(f => `${f.code}: ${f.title} | ${f.detail}`); expect(e).toEqual([]); });
  for (const t of pr.tests) it(`dry run: ${t.name}`, async () => { const r = await runTest(pr, t, { wireLen: len, dt: 0.002 }); expect(r.steps.filter(s => s.ok === false).map(s => `${s.i} ${JSON.stringify(s.step)} ${s.msg}`)).toEqual([]); expect(r.pass).toBe(true); }, 60000);
  it('every step settles at 1 ms and at 2 ms', () => { for (const dt of [0.001, 0.002]) { const s = newSim(pr, len, dt), r = new StepRunner(s, pr.safety!.setup); while (s.t < 25) { s.step(); r.tick(); } expect(s.unconverged).toBe(0); } });
  it('rings out clean', () => { expect(ringOut(pr, len).filter(x => !x.ok).map(x => `${x.w.id} ${x.ohms} ${x.expected}`)).toEqual([]); });
});
}

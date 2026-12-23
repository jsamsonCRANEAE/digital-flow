import { describe, expect, it } from 'vitest';
import { getPart } from '../../src/catalog';
import { design } from '../../src/design';
import { review } from '../../src/engine/review';
import { lengthFn } from '../../src/scene/geometry';
import { randomNeed } from './random-need';

/* Random briefs: whatever is asked for, the answer is a clean panel or a plain refusal. */
describe('Random briefs, set b', () => {
  for (let i = 0; i < 16; i++) { const s = 5001 + i * 2; it(`brief ${s}`, () => {
    const r = design(randomNeed(s)); if (!r.ok) { expect(r.problems[0].length).toBeGreaterThan(20); return; } const pr = r.design.project;
    for (const w of pr.wires) for (const t of [w.a, w.b]) { const [id, ...q] = t.split(':'); expect(getPart(pr.devs.find(x => x.id === id)!.part).terms.some(x => x.id === q.join(':')), t).toBe(true); }
    expect(review(pr, lengthFn(pr)).findings.filter(f => f.sev !== 'info').map(f => `${f.code}: ${f.title}`)).toEqual([]);
  }); }
});

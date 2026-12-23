import { describe, expect, it } from 'vitest';
import { jobs } from '../../src/bench/jobs';
import { review } from '../../src/engine/review';
import { runTest } from '../../src/engine/runner';
import { lengthFn } from '../../src/scene/geometry';

describe('jobs to build by hand', () => {
  for (const j of jobs()) it(`${j.name}: the drawing itself is sound`, async () => {
    const len = lengthFn(j.target), r = review(j.target, len);
    expect(r.findings.filter(f => f.sev === 'error' || f.sev === 'warn').map(f => `${f.code} ${f.title} ${f.refs.join(' ')} ${f.detail}`)).toEqual([]);
    for (const t of j.target.tests) { const x = await runTest(j.target, t, { wireLen: len }); expect(x.steps.filter(s => s.ok === false).map(s => `${t.name}: ${s.msg}`)).toEqual([]); expect(x.pass).toBe(true); }
  }, 60000);
});

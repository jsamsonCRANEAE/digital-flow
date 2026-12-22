import { describe, expect, it } from 'vitest';
import { lengthFn } from '../src/scene/geometry';
import { get } from './example-suite';
import { runFmea } from '../src/engine/runner';

describe('FMEA', () => {
  it('finds that a single welded contactor defeats the heater E-stop, and that the dual-channel button does not', async () => {
    const pr = get('heater'), rows = await runFmea(pr, pr.safety!, { wireLen: lengthFn(pr) });
    const v = (t: string, m: string) => rows.find(x => x.target === t && x.mode === m)!.verdict;
    expect(v('K1', 'weldAll')).toBe('dangerous'); expect(v('ES1', 'weld')).not.toBe('dangerous'); expect(v('SSR1', 'short')).not.toBe('dangerous'); expect(v('SR1', 'weld')).not.toBe('dangerous');
    expect(rows.filter(x => x.verdict === 'dangerous').map(x => x.target)).toEqual(['K1']);
    expect(rows.filter(x => x.verdict === 'setup-failed')).toEqual([]);
  }, 120000);
});

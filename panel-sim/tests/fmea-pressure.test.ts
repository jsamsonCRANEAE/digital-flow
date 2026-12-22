import { describe, expect, it } from 'vitest';
import { lengthFn } from '../src/scene/geometry';
import { get } from './example-suite';
import { runFmea } from '../src/engine/runner';

describe('FMEA', () => {
  it('the pressure stand survives a welded safety contact', async () => {
    const pr = get('pressure'), rows = await runFmea(pr, pr.safety!, { wireLen: lengthFn(pr) });
    expect(rows.find(x => x.target === 'SR1')!.verdict).not.toBe('dangerous');
  }, 120000);
});

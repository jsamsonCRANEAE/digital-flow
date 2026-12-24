import { describe, expect, it } from 'vitest';
import { detach, suggest } from '../../src/phys/rig';
import { get } from '../example-suite';
import { CAT, dry, up } from './rig-help';

describe('heat and pressure', () => {
  for (const id of ['heater', 'pressure']) { const p = get(id), defs = suggest(p, CAT); for (const t of p.tests) it(`${id}: ${t.name}`, () => dry(p, t, defs, 0.002), 120000); }
  it('the simple model takes over again when the physics is switched off', () => { const p = get('heater'), s = up(p, suggest(p, CAT)); s.run(0.5); expect(s.procs.get('P1')!.ext).toBe(true); detach(s); expect(s.procs.get('P1')!.ext).toBe(false); s.run(0.1); expect(s.rigs.size).toBe(0); });
});


import { expect } from 'vitest';
import { getPart } from '../../src/catalog';
import { newSim, runTest, StepRunner } from '../../src/engine/runner';
import { attach, detach } from '../../src/phys/rig';
import { lengthFn } from '../../src/scene/geometry';
import type { Project, RigDef, TestDef } from '../../src/types';
import { start } from '../phys-helpers';

export const make = start(), CAT = getPart;
export const up = (p: Project, defs: RigDef[], dt = 0.001) => { const s = newSim(p, lengthFn(p), dt), bad = attach(s, make, defs); expect(bad).toEqual([]); return s; };
export const go = (s: ReturnType<typeof newSim>, steps: Project['tests'][0]['steps']) => { const r = new StepRunner(s, steps); while (!r.done && s.t < 60) { s.step(); r.tick(); } expect(r.results.filter(x => x.ok === false).map(x => `${JSON.stringify(x.step)} ${x.msg}`)).toEqual([]); };
/** A panel's own dry-run test, with the machines joined on. */
export const dry = async (p: Project, t: TestDef, defs: RigDef[], dt?: number) => { const r = await runTest(p, t, { wireLen: lengthFn(p), dt, prepare: s => attach(s, make, defs), done: detach }); expect(r.bad ?? []).toEqual([]); expect(r.steps.filter(x => x.ok === false).map(x => `${x.i} ${JSON.stringify(x.step)} ${x.msg}`)).toEqual([]); };

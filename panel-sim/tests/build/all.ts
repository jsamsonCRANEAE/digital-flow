import type { Project } from '../../src/types';
import { firstPanel } from '../../src/bench/jobs';
import { design } from '../../src/design';
import { PRESETS } from '../../src/design/need';
import { EXAMPLES } from '../../src/projects';

export const made = (i: number, more = {}): Project => { const r = design({ ...PRESETS[i].make(), ...more }); if (!r.ok) throw new Error(r.problems.join(' ')); return r.design.project; };
export const panels: [string, () => Project][] = [['First PLC panel', firstPanel], ...EXAMPLES.map((e): [string, () => Project] => [e.id, e.make]), ...PRESETS.flatMap((p, i): [string, () => Project][] => (design(p.make()).ok ? [[`designed: ${p.name}`, () => made(i)]] : []))];
export const withVals = (p: Project, vals: Record<string, string>, more = {}): Project => ({ ...p, measured: { vals, ...more } });

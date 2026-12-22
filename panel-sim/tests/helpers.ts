import type { Dev, ProcDef, Project, Wire } from '../src/types';
import { getPart } from '../src/catalog';
import { Sim } from '../src/engine/sim';

export const dev = (id: string, part: string, props: any = {}, more: Partial<Dev> = {}): Dev => ({ id, part, zone: getPart(part).mount === 'field' ? 'field' : 'panel', x: 0, y: 0, props, ...more });
let n = 0;
export const w = (a: string, b: string, awg = 14, len = 1): Wire => ({ id: `W${++n}`, a, b, awg, color: 'BK', len });
export const project = (devs: Dev[], wires: Wire[], more: Partial<Project> = {}): Project => ({
  v: 1, name: 't', desc: '', enclosure: { part: 'enc-24x24', rails: [] }, supply: { vll: 208, hz: 60, isc: 5000, phases: 3 }, ambient: 25,
  devs, wires, procs: [], ladder: {}, diagrams: {}, tests: [], ...more,
});
export const mk = (devs: Dev[], wires: Wire[], more: Partial<Project> = {}) => new Sim(project(devs, wires, more), getPart);
export const proc = (id: string, kind: ProcDef['kind'], p: Record<string, number>): ProcDef => ({ id, name: id, kind, p });
/** Mains + breaker + 24 V supply. */
export const dc24 = () => ({
  devs: [dev('PWR', 'mains'), dev('CB1', 'mcb-c5-1p'), dev('PS1', 'psv24-120s')],
  wires: [w('PWR:L1', 'CB1:1'), w('CB1:2', 'PS1:L'), w('PWR:N', 'PS1:N'), w('PWR:G', 'PS1:PE'), w('PWR:G', 'ENC:PE'), w('PS1:-', 'ENC:PE')],
});
export const logs = (s: Sim) => s.events.map(e => `${e.t.toFixed(3)} ${e.sev} ${e.dev ?? ''} ${e.msg}`);

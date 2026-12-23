import type { LabProject } from '../lab/types';
import type { LabFinding } from '../lab/check';
import { lightOf, TASKS, type Lux } from './bench';

const lx = (v: number) => `${v < 100 ? v.toFixed(0) : (Math.round(v / 5) * 5).toLocaleString('en-US')} lux`, list = (v: string[]) => (v.length > 1 ? `${v.slice(0, -1).join(', ')} and ${v[v.length - 1]}` : v[0]);
export { lx };
/** Places too dark for the work, for the layout check. */
export function lightFinds(l: LabProject, x: Lux | null): LabFinding[] {
  if (!x) return []; const keep = lightOf(l).keep, by = new Map<string, { id: string; e: number }[]>(); for (const b of x.benches) if (b.need && b.avg * keep < b.need * 0.995 && l.devs.some(d => d.id === b.id)) (by.get(b.task) ?? by.set(b.task, []).get(b.task)!).push({ id: b.id, e: b.avg * keep });
  return [...by].map(([t, v]) => { const k = TASKS[t], ids = v.map(b => b.id); return { sev: v.some(b => b.e < k.lux * 0.5) ? 'error' as const : 'warn' as const, code: 'DIM', title: `${list(ids)} ${ids.length > 1 ? 'are' : 'is'} too dark for ${k.name.toLowerCase()}`, detail: `${v.map(b => `${b.id} gets ${lx(b.e)}`).join('; ')}. ${lx(k.lux)} is the usual level.`, fix: 'Open the Light tab and look for a fix.', refs: ids, basis: k.basis }; });
}

import type { Dev, PartDef, Project } from '../types';
import { NI_PARTS, PLC_PARTS } from './controllers';
import { ENCLOSURES, gndBar, PANEL_PARTS, strip } from './panel';
import { SOURCED } from './sourced';
import { FIELD_PARTS } from './field';

export const PARTS: PartDef[] = [...NI_PARTS, ...PLC_PARTS, ...PANEL_PARTS, ...SOURCED, ...FIELD_PARTS, ...ENCLOSURES];
const byId = new Map(PARTS.map(p => [p.id, p]));
export const getPart = (id: string): PartDef => {
  const p = byId.get(id);
  if (p) return p;
  // Terminal strips and ground bars are cut to length, so any size exists.
  const m = /^(tb|tbh|gnd)-(\d{1,2})$/.exec(id), made = m && +m[2] > 0 ? (m[1] === 'gnd' ? gndBar(+m[2]) : strip(+m[2], m[1] === 'tbh')) : null;
  if (!made) throw new Error(`Unknown part ${id}`);
  byId.set(id, made); return made;
};

/** Slot-mounted parts sit on their parent. Returns the centre in the parent's plane, mm. */
export function devPos(pr: Project, d: Dev): { x: number; y: number; z: number; zone: Dev['zone'] } {
  if (!d.parent) return { x: d.x, y: d.y, z: 0, zone: d.zone };
  const par = pr.devs.find(x => x.id === d.parent);
  if (!par) return { x: d.x, y: d.y, z: 0, zone: d.zone };
  const pp = getPart(par.part), base = devPos(pr, par);
  if (pp.p.kind === 'crio') return { x: base.x + pp.p.slot0 + (d.slot! - 0.5) * pp.p.pitch, y: base.y, z: pp.size[2] - getPart(d.part).size[2] + 12, zone: base.zone };
  let x = base.x + pp.size[0] / 2;
  for (const s of pr.devs.filter(q => q.parent === d.parent && q.slot! < d.slot!)) x += getPart(s.part).size[0];
  return { x: x + getPart(d.part).size[0] / 2, y: base.y, z: 0, zone: base.zone };
}

/** Manufacturer and part number without saying the maker twice, as in "NI 9217". */
export const fullName = (p: PartDef) => (p.mpn.startsWith(p.mfr) ? p.mpn : `${p.mfr} ${p.mpn}`);

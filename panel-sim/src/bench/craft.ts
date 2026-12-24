import type { Project } from '../types';
import { getPart } from '../catalog';

/** What a maker asks for at one screw. */
export interface Joint {
  strip: [number, number]; nm: [number, number]; ferrule: 'no' | 'may' | 'must';
  /** Which of the figures are the maker's own. The rest are usual for that size of screw. */
  maker: 'both' | 'torque' | 'none'; src: string; note?: string;
  /** Held by a spring, so there is no screw to tighten. */ push?: boolean;
  /** A lead moulded on at the factory: there is no joint to make. */ lead?: boolean;
}
export const LBIN = 0.112985;
/** Below `weak` of the least torque a joint is loose; above `over` of the most it does damage. These two limits are this tool's own. */
export const NM = { weak: 0.8, over: 1.35, operator: 0.508 };
type R = [number, number];
const lb = (a: number, b = a): R => [+(a * LBIN).toFixed(3), +(b * LBIN).toFixed(3)], one = (v: number): R => [v, v];
const DOC = {
  click: 'CLICK PLC Hardware User Manual, 6th edition, pages 2-113 and 3-26', eaton: 'AutomationDirect catalogue, Eaton FAZ-NA breakers, page tCPR-117', fuji: 'Fuji Electric SC-E and TK-E02 instruction manuals', block: 'AutomationDirect Konnect-It single terminal blocks, table on page 1', fuse: 'AutomationDirect Konnect-It fuse blocks, page 1', diode: 'AutomationDirect terminal block catalogue, page tTBL-8',
  gnd: 'Penn-Union NA-411-1 cut sheet, page 1', ul98: 'Socomec UL 98 compact switch sheet, AutomationDirect sircomul98compactnf', pdb: 'Edison PB1043 table, AutomationDirect edisonpb', murr: 'Murrelektronik interface relay sheets, AutomationDirect', gq: 'Gefran GQ user manual, 05/2024, terminals table', rhino: 'RHINO installation sheet for this supply, page 1', crio9053: 'NI cRIO-9053 specifications',
  psa75: 'RHINO PSA-12-75 and PSA-24-75 installation sheet, page 1', psa120: 'RHINO PSA-24-120 installation sheet, page 1', psr120: 'RHINO PSR-24-120-3 installation sheet, page 1', dold: 'Dold LG 5925 data sheet, page 31', socomec: 'Socomec SIRCO M instruction sheet, page 2', relay: 'AutomationDirect relay sockets, page tREL-21', gcx: 'AutomationDirect 22 mm pushbuttons, page tPIL-3', gefran: 'Gefran GRS-H user manual, 06/2024, page 14', ni: 'NI data sheet for this module', crio: 'NI cRIO-9056 specifications, page 11',
};
const TYPICAL = 'Usual for this size of screw. Use the sheet that comes with your part';
const known = (strip: R, nm: R, src: string, more: Partial<Joint> = {}): Joint => ({ strip, nm, ferrule: 'may', maker: 'both', src, ...more });
/** The maker gives a torque and no strip length. */
const turn = (strip: R, nm: R, src: string, more: Partial<Joint> = {}): Joint => ({ strip, nm, ferrule: 'may', maker: 'torque', src: `Torque: ${src}. Strip length: usual for this clamp, the maker's sheet gives none`, ...more });
/** The maker prints only a ceiling. The lower end is this tool's own. */
const most = (strip: R, max: number, src: string): Joint => turn(strip, [+(max * 0.7).toFixed(2), max], `${src}, which prints only the most, ${max} N·m`);
const typical = (strip: R = [8, 9], nm: R = [0.5, 0.8], more: Partial<Joint> = {}): Joint => ({ strip, nm, ferrule: 'may', maker: 'none', src: TYPICAL, ...more });
const FLEX = 'The sheet says flexible wire needs a ferrule here.';

/** The joint at one terminal, for a wire of this size. */
export function joint(p: Project, ref: string, awg = 14): Joint {
  const d = p.devs.find(x => x.id === ref.split(':')[0]), q = d && getPart(d.part), t = ref.slice(ref.indexOf(':') + 1), id = q?.id ?? '';
  switch (q?.look) {
    case 'plc': case 'plcx': if (/^V[+-]$/.test(t) && q.look === 'plc') return typical([7, 7], lb(2, 2.2), { src: 'The manual gives no figures for the 4-pin power plug. These are its figures for the block beside it' }); return known([7, 7], /^c0-04/.test(id) ? lb(1.7) : lb(2, 2.2), DOC.click);
    case 'mcb': return turn([11, 13], one(awg <= 6 ? 4.1 : awg <= 10 ? 2.8 : 2.4), DOC.eaton, { ferrule: 'no', note: 'Eaton does not recommend ferrules in this breaker.' });
    case 'strip': return /^tbh/.test(id) ? known([12, 12], one(0.8), DOC.block) : known([10, 10], one(0.4), DOC.block);
    case 'fusetb': return q.model === 'diode' ? known([9, 9], one(0.4), DOC.diode) : known([12, 12], one(0.8), DOC.fuse);
    case 'psu':
      if (id === 'psa-24-75') return known([5, 5], one(0.56), DOC.psa75, { ferrule: 'must', note: `${FLEX} It gives 5 mm of strip and lists ferrules with 8 to 10 mm pins, and does not explain the difference.` });
      if (id === 'psa-24-120') return known([7, 7], /^[+-]/.test(t) ? one(0.45) : [0.62, 0.79], DOC.psa120, { ferrule: 'must', note: FLEX });
      if (id === 'psr-24-120-3') return known([8, 8], one(0.54), DOC.psr120, { ferrule: 'must', note: FLEX });
      if (id === 'psa-24-240') return known([7, 7], /^[+-]/.test(t) ? one(0.45) : [0.62, 0.79], DOC.rhino, { ferrule: 'must', note: FLEX });
      if (id === 'psa-24-480') return known([8, 8], one(0.59), DOC.rhino, { ferrule: 'must', note: FLEX });
      if (/^psr-24-/.test(id)) return known([8, 8], one(0.54), DOC.rhino, { ferrule: 'must', note: FLEX });
      if (id === 'ndr-240-24') return known([8, 8], one(0.51), DOC.rhino, { ferrule: 'must', note: FLEX });
      if (id === 'hdr-15-5') return known([4, 5], one(0.51), DOC.rhino, { ferrule: 'must', note: FLEX });
      if (id === 'psv24-120s') return known([7, 7], /^[+-]/.test(t) ? one(0.68) : one(1.01), DOC.rhino, { ferrule: 'must', note: FLEX });
      return typical();
    case 'safety': return known([8, 8], one(0.8), DOC.dold);
    case 'disc': if (/^main-/.test(id)) return turn([12, 14], one(awg > 0 ? 4 : 4.5), DOC.ul98); return id === 'disc-40' ? known([9, 9], one(3), DOC.socomec) : id === 'disc-63' ? known([12, 12], one(4.5), DOC.socomec) : typical([9, 12], [2.5, 3]);
    case 'contactor': case 'overload': return /^[1-6]$/.test(t) ? known([11, 11], [1.2, 1.5], DOC.fuji) : known([10, 10], [0.8, 1], DOC.fuji);
    case 'pdb': return t.length === 1 ? turn([16, 18], one(13.6), DOC.pdb) : turn([11, 13], one(awg <= 6 ? 4 : awg === 8 ? 2.8 : 2.3), DOC.pdb);
    case 'slim': return turn([7, 8], one(0.2), DOC.murr);
    case 'puck': return /^ssr-(d2425|g3na)/.test(id) ? /^A/.test(t) ? turn([7, 7], [0.5, 0.6], DOC.gq) : known([11, 11], [2, 2.4], DOC.gq) : typical();
    case 'relay': return most([8, 9], 1, DOC.relay);
    case 'pb': case 'sel': case 'estop': case 'pilot': return most([8, 9], 0.8, DOC.gcx);
    case 'dinssr': if (t === 'PE') return known([8, 10], [1.5, 2.5], DOC.gefran, { note: 'An M5 screw on the heatsink. Use a ring or fork lug.' }); return /^A/.test(t) ? known([8, 10], [0, 0], DOC.gefran, { push: true }) : known([11, 11], [2.5, 3], DOC.gefran);
    case 'cmod': return /ni-(9201|9203|9263|9265|9421|9472)/.test(id) ? known([13, 13], [0.5, 0.6], DOC.ni) : id === 'ni-9211' ? known([7, 7], one(0.3), DOC.ni) : id === 'ni-9217' ? known([6, 6], [0.22, 0.25], DOC.ni) : typical([6, 7], [0.22, 0.3]);
    case 'crio': if (t === 'PE') return typical([6, 8], [0.5, 0.5], { note: 'NI asks for a ring lug under the ground screw on the side of the chassis.' }); return known([6, 6], [0.2, 0.25], id === 'crio-9056' ? DOC.crio : DOC.crio9053);
    case 'gnd': return turn([10, 12], one(awg >= 8 ? 2.26 : 3.5), DOC.gnd);
    case 'prox': return typical(undefined, undefined, { lead: true });
    default: return typical();
  }
}
/** Panel wire that is tightened this much holds. */
export const holds = (j: Joint, nm: number) => j.push || j.lead || nm >= j.nm[0] * NM.weak;

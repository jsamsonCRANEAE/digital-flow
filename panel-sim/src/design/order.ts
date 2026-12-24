import type { Dev, PartDef, Project } from '../types';
import { getPart } from '../catalog';
import { type Price, wireMpn } from '../catalog/prices';
import { COLORS } from '../engine/wiredata';
import { DUCT_W, frame, wireLength } from '../scene/geometry';
import { buyList, priceOf } from './price';

export interface Line {
  group: 'Enclosure' | 'Parts' | 'Rail, duct and hardware' | 'Wire' | 'Field devices';
  mfr: string; mpn: string; name: string;
  /** How many the panel uses, how many of the sold unit to order, and what that unit holds. */
  need: number; unit: string; order: number; pack: number;
  usd: number | null; price?: Price; refs: string[]; note?: string; retired?: PartDef['retired'];
}
export interface Order { lines: Line[]; usd: number; unpriced: number; field: Line[]; oldest: string }

/** Shortest-waste cutting of stock lengths, longest piece first. */
export function stock(cuts: number[], len: number): number {
  const left: number[] = [];
  for (const c of [...cuts].sort((a, b) => b - a)) { let r = c; while (r > len) { left.push(0); r -= len; } const i = left.findIndex(x => x >= r); if (i >= 0) left[i] -= r; else left.push(len - r); }
  return left.length;
}
export const isField = (pr: Project, ref: string) => pr.devs.find(d => d.id === ref.split(':')[0])?.zone === 'field';

/** What a device has to be, from the ratings it was given, so that two different motors never share a line. */
function spec(d: Dev, p: PartDef): string | null {
  const q: Record<string, any> = { ...p.p, ...d.props };
  switch (p.model) {
    case 'motor': return `Three-phase motor, ${q.hp} hp, ${q.volts} V, ${q.fla} A full load`;
    case 'heater': return `Heater, ${q.wattsIn} W at ${q.volts} V`;
    case 'valve': return p.p.air ? `Air valve, 5-port 2-position, spring return, 24 VDC, ${q.coilW} W coil` : `${p.id === 'valve-no' ? 'Normally open' : 'Normally closed'} solenoid valve, 24 VDC, ${q.coilW} W coil`;
    case 'xmtr': return `Two-wire transmitter, 4 to 20 mA, ${q.lo ?? 0} to ${q.hi ?? 100} ${q.unit ?? ''}`.trim();
    case 'procsw': return `High-limit switch, opens at ${q.trip} °C`;
    case 'load': return `${d.desc ?? 'Device'}, 24 VDC, ${q.wattsIn} W`;
    default: return null;
  }
}
/** Everything to buy for a panel, rounded up to whole packs, with what it costs and what nobody has priced yet. */
export function order(pr: Project): Order {
  const m = new Map<string, Line>(), field = new Map<string, Line>(), f = frame(pr);
  const add = (group: Line['group'], mpn: string, need: number, p: Partial<Line> & { mfr: string; name: string }, ref?: string) => {
    const x = m.get(mpn); if (x) { x.need += need; if (ref && !x.refs.includes(ref)) x.refs.push(ref); return x; }
    const price = priceOf(mpn), l: Line = { group, mpn, need, unit: 'each', order: 0, pack: price?.pack ?? 1, usd: null, refs: ref ? [ref] : [], ...(price ? { price } : {}), ...p, ...(price ? { mfr: price.mfr, name: price.name } : {}) }; m.set(mpn, l); return l;
  };
  for (const [mpn, q] of buyList(pr.enclosure.part)) { const e = getPart(pr.enclosure.part); add('Enclosure', mpn, q, { mfr: e.mfr, name: mpn === e.mpn ? e.name : 'Subpanel' }); }
  for (const d of pr.devs) {
    const p = getPart(d.part); if (p.model === 'mains') continue;
    const sp = spec(d, p);
    if (d.zone === 'field' || p.model === 'load') { const k = sp ?? d.part, x = field.get(k) ?? { group: 'Field devices', mfr: p.mfr, mpn: sp ?? p.mpn, name: sp ? '' : p.name, need: 0, unit: 'each', order: 0, pack: 1, usd: null, refs: [] } satisfies Line; x.need++; x.refs.push(d.id); if (sp && d.desc && p.model !== 'load') x.name += (x.name ? ', ' : '') + d.desc; field.set(k, x); continue; }
    // A 200 mm shaft does not reach the door of a 12 in deep box.
    const deep = (getPart(pr.enclosure.part).p.clear ?? 0) - p.size[2] > 200, list = buyList(d.part).map(([m, q]): [string, number] => [m === '14070520' && deep ? '14070532' : m, q]);
    for (const [mpn, q] of list) { const l = add('Parts', mpn, q, { mfr: p.mfr, name: list.length > 1 && mpn !== p.mpn ? `Part of ${p.name}` : p.name }, d.id); if (p.retired) l.retired = p.retired; }
  }

  /* ---- what the catalog parts sit on and in ---- */
  const din = pr.devs.filter(d => d.zone === 'panel' && !d.parent && getPart(d.part).mount === 'din'), HW = 'Rail, duct and hardware' as const;
  const rail = f.iw - 2 * (DUCT_W + 10), rails = stock(f.rails.map(() => rail), 1000), ducts = stock([...f.ducts.map(() => f.iw - 2 * DUCT_W - 8), f.ih - 10, f.ih - 10], 2000);
  add(HW, 'DN-R35S1-2', rails, { mfr: 'AutomationDirect', name: 'DIN rail', note: `${f.rails.length} cuts of ${(rail / 25.4).toFixed(1)} in from 1 m lengths` });
  add(HW, 'T1-1022G-1', ducts, { mfr: 'Iboco', name: 'Wire duct', note: `${f.ducts.length} horizontal and 2 vertical runs from 2 m lengths` });
  const strips = din.filter(d => getPart(d.part).look === 'strip'), used = new Set(din.map(d => Math.round(d.y)));
  if (din.length) add(HW, 'KN-EB3-10', used.size * 2 + strips.length, { mfr: 'Konnect-It', name: 'End bracket', note: 'Two for each rail in use and one between terminal strips' });
  let bars = 0, heavy = 0, long = false; for (const s of strips) for (const g of (s.props.jumpers ?? []) as number[][]) { const n = Math.ceil(g.length / 10); if (g.length > 10) long = true; if (s.part.startsWith('tbh')) heavy += n; else bars += n; }
  if (bars) add(HW, 'KN-10J12', bars, { mfr: 'Konnect-It', name: 'Jumper bar', note: `Cut to length.${long ? ' Strips over 10 poles need a second bar, with a wire link between the two.' : ''}` });
  if (heavy) add(HW, 'KN-10J8', heavy, { mfr: 'Konnect-It', name: 'Jumper bar', note: 'Cut to length.' });
  add(HW, 'Labels', 1, { mfr: 'Any', name: 'Wire markers, terminal markers and part labels', unit: 'set', note: `${pr.wires.length * 2} wire ends to mark` });

  const wire = new Map<string, { m: number; ends: number }>();
  for (const w of pr.wires) if (!isField(pr, w.a) && !isField(pr, w.b)) { const k = `${w.awg}|${w.color}`, x = wire.get(k) ?? { m: 0, ends: 0 }; x.m += w.len ?? wireLength(pr, w); x.ends += 2; wire.set(k, x); }
  for (const [k, x] of [...wire].sort((a, b) => parseInt(a[0]) - parseInt(b[0]))) {
    const [g, c] = k.split('|'), awg = +g, ft = Math.ceil((x.m * 1.15) / 0.3048), w = wireMpn(awg, c), tone = (COLORS[c]?.name ?? c).toLowerCase();
    add('Wire', w?.mpn ?? `${awg} AWG ${tone}`, ft, { mfr: 'Any', name: `Stranded copper wire, 600 V`, unit: 'ft', note: `${awg} AWG ${tone}, ${x.ends} ends. Measured from the 3D routes plus 15 %.${w?.solid ? ` The sheet lists no striped ${awg} AWG, so this is solid green.` : ''}${w ? '' : ' Not on the wire price sheet.'}` });
  }
  const runs = pr.wires.filter(w => isField(pr, w.a) !== isField(pr, w.b)).length;

  const lines = [...m.values()]; let usd = 0, unpriced = 0, oldest = '';
  for (const l of lines) { l.order = l.unit === 'each' ? Math.ceil(l.need / l.pack - 1e-9) : l.need; if (l.price) { l.usd = l.unit === 'ft' ? (l.order / l.pack) * l.price.usd : l.order * l.price.usd; usd += l.usd; } else unpriced++; }
  const when = (s: string) => Date.parse(s) || Infinity, dated = lines.filter(l => l.price && !l.price.est); if (dated.length) oldest = dated.reduce((a, b) => (when(b.price!.on) < when(a.price!.on) ? b : a)).price!.on;
  const fl = [...field.values()].map(l => ({ ...l, order: l.need })); if (runs) fl.push({ group: 'Field devices', mfr: 'Any', mpn: 'Field cable', name: 'Cable from the terminals to each device', need: runs, unit: 'cores', order: runs, pack: 1, usd: null, refs: [], note: 'Length depends on your plant' });
  const G = ['Enclosure', 'Parts', 'Rail, duct and hardware', 'Wire']; lines.sort((a, b) => G.indexOf(a.group) - G.indexOf(b.group) || (a.group === 'Parts' ? (b.usd ?? 0) - (a.usd ?? 0) : 0));
  return { lines, usd, unpriced, field: fl, oldest };
}

const KIND: [RegExp, string][] = [[/PLC|Controllers|C Series/, 'Controller'], [/Power|protection/, 'Power and protection'], [/Relays|Solid state/, 'Contactors and relays'], [/Safety|Operators/, 'Safety and door controls'], [/Terminals/, 'Terminals']];
/** Where the priced money goes, largest first. */
export function spend(pr: Project, o: Order): { what: string; usd: number }[] {
  const m = new Map<string, number>();
  for (const l of o.lines) if (l.usd) { const d = pr.devs.find(x => x.id === l.refs[0]), cat = d ? getPart(d.part).cat : '', k = l.group === 'Parts' ? KIND.find(([q]) => q.test(cat))?.[1] ?? 'Other' : l.group; m.set(k, (m.get(k) ?? 0) + l.usd); }
  return [...m].map(([what, usd]) => ({ what, usd })).sort((a, b) => b.usd - a.usd);
}

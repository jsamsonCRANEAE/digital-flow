import type { Dev, Project, Wire } from '../types';
import { devPos, getPart, PARTS } from '../catalog';
import { ENCLOSURES } from '../catalog/panel';
import { place } from '../design/place';
import { DUCT_W, frame } from '../scene/geometry';
import { holds, joint, NM, type Joint } from './craft';

/** One end of a wire as the hands left it. */
export interface End { strip: number; ferrule: boolean; nm: number }
export interface HandWire { id: string; a: string; b: string; awg: number; color: string; ea: End; eb: End }
export interface Hole { id: number; face: 'door' | 'floor'; x: number; y: number; dia: number; clean: boolean; late: boolean }
export type EntryId = 'mains' | 'field';
export interface Entry { jacket: number; nm: number }
export type StepId = 'choose' | 'rails' | 'mount' | 'holes' | 'fit' | 'wire' | 'field' | 'power';
export const STEPS: [StepId, string][] = [['choose', 'Choose parts'], ['rails', 'Rail and duct'], ['mount', 'Mount parts'], ['holes', 'Punch holes'], ['fit', 'Put it together'], ['wire', 'Wire the panel'], ['field', 'Field wires'], ['power', 'Power up']];

/** Everything done at the bench so far. The drawing (`target`) follows the parts you chose. */
export interface Work {
  v: 1; job: string; step: StepId; target: Project;
  parts: Record<string, string>; box: string | null;
  rails: { y: number; len: number }[]; ducts: number[];
  at: Record<string, { x: number; y: number; parent?: string; slot?: number }>;
  holes: Hole[]; ops: Record<string, { hole: number; nm: number }>; plateIn: boolean;
  entries: Partial<Record<EntryId, Entry>>; wires: HandWire[];
}
export const begin = (job: string, target: Project): Work => ({ v: 1, job, step: 'choose', target: structuredClone(target), parts: {}, box: null, rails: [], ducts: [], at: {}, holes: [], ops: {}, plateIn: false, entries: {}, wires: [] });
export const isWork = (w: any): w is Work => w?.v === 1 && Array.isArray(w.wires) && Array.isArray(w.holes) && Array.isArray(w.target?.devs) && Array.isArray(w.target?.wires);

/* ---------------------------------------------------------------- what the drawing asks for */
export const devOf = (p: Project, id: string) => p.devs.find(d => d.id === id);
export const zoneOf = (p: Project, ref: string): 'panel' | 'door' | 'field' | 'mains' => { const d = devOf(p, ref.split(':')[0]); return !d ? 'panel' : d.part === 'mains' ? 'mains' : devPos(p, d).zone; };
/** Wires that stay on the plate can be run on the bench. The rest wait for the box or the field. */
export const reach = (p: Project, w: { a: string; b: string }): 'plate' | 'door' | 'field' => { const z = [zoneOf(p, w.a), zoneOf(p, w.b)]; return z.some(q => q === 'field' || q === 'mains') ? 'field' : z.includes('door') ? 'door' : 'plate'; };
export const railLen = (p: Project) => frame(p).iw - 2 * (DUCT_W + 3);
/** The rail a part sits on in the drawing: 0 is the top one. */
export const railOf = (rails: number[], y: number) => rails.reduce((b, r, i) => (Math.abs(r - y) < Math.abs(rails[b] - y) ? i : b), 0);
export const plateParts = (p: Project) => p.devs.filter(d => d.zone === 'panel' && d.part !== 'mains');
export const doorParts = (p: Project) => p.devs.filter(d => d.zone === 'door');
export const discs = (p: Project) => p.devs.filter(d => getPart(d.part).look === 'disc');
export const entriesOf = (p: Project): EntryId[] => (['mains', 'field'] as EntryId[]).filter(e => p.wires.some(w => [w.a, w.b].some(t => zoneOf(p, t) === e)));
/** Where each cable comes in through the floor of the box. The 3D routes use the same two places. */
export const entryX = (p: Project, e: EntryId) => { const { w } = frame(p); return e === 'mains' ? -w / 2 + 78 : w / 2 - 79; };

/* ---------------------------------------------------------------- choosing */
export interface Choice { id: string; role: string; ask: string; options: string[] }
const ROLE: Record<string, [string, (d: Dev) => string]> = {
  psu: ['24 V supply', () => 'Turns the incoming supply into 24 VDC for everything on the control side.'],
  mcb: ['Breaker', d => `Feeds: ${d.desc ?? d.id}. It has to protect the wire after it without tripping on a normal start.`],
  fusetb: ['Fuse', d => `Feeds: ${d.desc ?? d.id}. It should blow before the thin wire after it gets hot.`],
  contactor: ['Contactor', d => `Switches: ${d.desc ?? d.id}.`], overload: ['Overload relay', d => `Protects: ${d.desc ?? d.id}. The dial has to reach the motor's full-load current.`],
  dinssr: ['Solid state relay', d => `Switches: ${d.desc ?? d.id}. What it carries depends on how hot the box gets.`], disc: ['Main switch', () => 'Cuts the whole panel off. Its handle comes through the door.'],
  pb: ['Pushbutton', d => `Door button: ${d.desc ?? d.id}. Mind the contact behind it as well as the colour.`],
};
const rating = (id: string) => { const p = getPart(id).p; return p.amps ?? p.iout ?? p.flaMax ?? 0; };
const spread = (ids: string[], keep: string, n = 4) => { if (ids.length <= n) return ids; const k = ids.indexOf(keep), want = new Set([k]); for (const q of [k + 1, ids.length - 1, k - 1, k + 2, 0, k + 3, k - 2]) if (want.size < n && ids[q]) want.add(q); return ids.filter((_, i) => want.has(i)); };
/** Parts of the same kind whose terminals line up with the drawing's, by name or, for buttons, by position. */
const stands = (a: string, b: string) => { const p = getPart(a), q = getPart(b); return p.look === q.look && p.model === q.model && !!p.p.fuse === !!q.p.fuse && (p.p.poles ?? 1) === (q.p.poles ?? 1) && p.terms.length === q.terms.length && (p.look === 'pb' || p.terms.every((t, i) => t.id === q.terms[i].id)); };
/** Which parts need a decision. Terminal strips, bars and modules come with the job. */
export function choices(p: Project): Choice[] {
  const out: Choice[] = [];
  for (const d of p.devs) {
    const q = getPart(d.part), r = ROLE[q.look]; if (!r || q.model === 'diode' || d.zone === 'field') continue;
    const all = PARTS.filter(x => !x.retired && x.id !== 'mains' && stands(x.id, d.part) && (q.look !== 'mcb' || String(x.id).startsWith(d.part.slice(0, 5)))).map(x => x.id).sort((a, b) => rating(a) - rating(b));
    if (!all.includes(d.part)) all.push(d.part); if (all.length < 2) continue;
    out.push({ id: d.id, role: r[0], ask: r[1](d), options: spread(all, d.part) });
  }
  const boxes = [...ENCLOSURES].sort((a, b) => a.p.area - b.p.area).map(b => b.id), k = boxes.indexOf(p.enclosure.part);
  if (k >= 0) out.push({ id: 'box', role: 'Enclosure', ask: 'Holds every part with room for duct and fingers, and sheds the heat they make.', options: spread(boxes, p.enclosure.part) });
  return out;
}
/** Swap a part in the drawing. Buttons keep their wires on the matching screw. */
export function swap(p: Project, id: string, part: string): Project {
  const q = structuredClone(p); if (id === 'box') { q.enclosure.part = part; return q; }
  const d = devOf(q, id)!, was = getPart(d.part).terms, now = getPart(part).terms; d.part = part;
  if (was.some((t, i) => t.id !== now[i].id)) for (const w of q.wires) for (const e of ['a', 'b'] as const) { const [x, t] = w[e].split(':'); if (x === id) w[e] = `${id}:${now[was.findIndex(s => s.id === t)].id}`; }
  return q;
}
/** Lays the drawing out again after a different part or box was picked. A string says why it cannot be done. */
export function redraw(p: Project, box = p.enclosure.part): Project | string {
  const q = structuredClone(p), r = place(q.devs, getPart(box)); if (typeof r === 'string') return r;
  q.enclosure = { part: box, rails: r.rails.map(v => +v.toFixed(1)), ducts: r.ducts.map(v => +v.toFixed(1)) };
  for (const d of q.devs) { const s = r.pos.get(d.id); if (s) Object.assign(d, s); } return q;
}

/* ---------------------------------------------------------------- the panel as built */
/** What stands on the bench right now, as a project the rest of DryRun can check, draw and run. */
export function asProject(w: Work): Project {
  const t = w.target, devs: Dev[] = [];
  for (const d of t.devs) {
    if (d.zone === 'field') { devs.push(d); continue; }
    if (d.zone === 'door') { const o = w.ops[d.id], h = o && w.holes.find(x => x.id === o.hole); if (h) devs.push({ ...d, x: h.x, y: h.y }); continue; }
    const a = w.at[d.id]; if (a) devs.push({ ...d, x: a.x, y: a.y, ...(d.parent ? { parent: a.parent ?? d.parent, slot: a.slot ?? d.slot } : {}) });
  }
  const has = (r: string) => r === 'ENC:PE' || devs.some(d => d.id === r.split(':')[0]);
  const wires: Wire[] = w.wires.filter(x => has(x.a) && has(x.b)).map(({ id, a, b, awg, color }) => ({ id, a, b, awg, color })), rails = w.rails.map(r => r.y).sort((a, b) => b - a), ducts = [...w.ducts].sort((a, b) => b - a);
  return { ...t, name: `${t.name}, built by hand`, enclosure: { part: t.enclosure.part, rails: rails.length ? rails : t.enclosure.rails, ...(ducts.length === rails.length + 1 ? { ducts } : rails.length ? {} : { ducts: t.enclosure.ducts }) }, devs, wires };
}

/* ---------------------------------------------------------------- what bad joints do */
export type JointFault = 'open' | 'loose';
/** How a joint behaves once it carries current. Null when it is good enough to work. */
export function endFault(p: Project, ref: string, e: End, awg = 14): JointFault | null {
  const j = joint(p, ref, awg); if (j.lead) return null; if (e.strip <= j.strip[0] - 3) return 'open';
  return !holds(j, e.nm) ? 'loose' : e.strip <= j.strip[0] - 2 ? 'loose' : null;
}
export function faults(w: Work): { id: string; mode: JointFault; at: string }[] {
  const out: { id: string; mode: JointFault; at: string }[] = [];
  for (const x of w.wires) { const f = [[x.a, x.ea], [x.b, x.eb]].map(([r, e]) => [r as string, endFault(w.target, r as string, e as End, x.awg)] as const), bad = f.find(q => q[1] === 'open') ?? f.find(q => q[1]); if (bad) out.push({ id: x.id, mode: bad[1]!, at: bad[0] }); }
  return out;
}

/* ---------------------------------------------------------------- rules of the hands */
/** Why a part cannot go here, or null. Only what is physically impossible is refused: a poor choice is allowed and discussed afterwards. */
export function blocked(w: Work, id: string, x: number, y: number): string | null {
  const d = devOf(w.target, id)!, p = getPart(d.part), f = frame(asProject(w)), [a, h] = p.size;
  if (p.mount === 'din') { const r = w.rails[railOf(w.rails.map(q => q.y), y)]; if (!r) return 'There is no rail to snap it on to'; if (Math.abs(x) + a / 2 > r.len / 2 + 0.5) return 'It hangs off the end of the rail'; }
  else if (Math.abs(x) + a / 2 > f.iw / 2 || Math.abs(y) + h / 2 > f.ih / 2) return 'It hangs over the edge of the plate';
  const right = (q: Dev, qx: number) => qx + getPart(q.part).size[0] / 2 + w.target.devs.filter(c => c.parent === q.id && getPart(q.part).look === 'plc').reduce((s, c) => s + getPart(c.part).size[0], 0);
  for (const q of plateParts(w.target)) { const o = w.at[q.id]; if (q.id === id || !o || q.parent) continue; const [qa, qh] = getPart(q.part).size; if (Math.abs(o.y - y) < (qh + h) / 2 - 1 && x - a / 2 < right(q, o.x) - 0.4 && right(d, x) > o.x - qa / 2 + 0.4) return `${q.id} is in the way`; }
  return null;
}
export const nextSlot = (w: Work, parent: string) => { const used = new Set(Object.values(w.at).filter(a => a.parent === parent).map(a => a.slot)); let s = Math.min(...w.target.devs.filter(d => d.parent === parent).map(d => d.slot!)); while (used.has(s)) s++; return s; };
/** Can the wire physically go in this screw? */
export function wontGo(p: Project, ref: string, awg: number, there: number): string | null {
  const d = devOf(p, ref.split(':')[0]), t = d && getPart(d.part).terms.find(x => x.id === ref.slice(ref.indexOf(':') + 1)), g = t?.awg; if (!d || !t) return ref === 'ENC:PE' ? null : 'There is no such screw';
  if (g && awg < g[1]) return `${awg} AWG is too thick for this screw. It takes ${g[0]} to ${g[1]} AWG.`;
  if (there >= Math.max(2, t.maxWires ?? 2) + 1) return 'There is no room left under this screw'; return null;
}

/* ---------------------------------------------------------------- the helper */
/** Someone working beside you who follows the drawing. */
export const byDrawing = {
  rails: (w: Work) => { w.rails = w.target.enclosure.rails.map(y => ({ y, len: railLen(w.target) })); w.ducts = [...(frame(w.target).ducts)]; },
  mount: (w: Work) => { for (const d of plateParts(w.target)) if (!w.at[d.id]) { const y = getPart(d.part).mount === 'din' && w.rails.length ? w.rails[railOf(w.rails.map(r => r.y), d.y)].y : d.y; if (d.parent) w.at[d.id] = { x: d.x, y: d.y, parent: d.parent, slot: d.slot }; else if (!blocked(w, d.id, d.x, y)) w.at[d.id] = { x: d.x, y }; } },
  holes: (w: Work) => { let n = Math.max(0, ...w.holes.map(h => h.id)); for (const q of holesWanted(w.target)) if (!w.holes.some(h => h.face === q.face && Math.hypot(h.x - q.x, h.y - q.y) < 12)) w.holes.push({ id: ++n, face: q.face, x: q.x, y: q.y, dia: q.dia, clean: true, late: w.plateIn }); },
  fit: (w: Work) => { w.plateIn = true; for (const d of doorParts(w.target)) if (!w.ops[d.id]) { const h = freeHole(w, d); if (h) w.ops[d.id] = { hole: h.id, nm: NM.operator } } },
};
export interface Want { face: Hole['face']; x: number; y: number; dia: number; what: string; dev?: string }
/** Every round hole the drawing calls for. The main switch handle has its own template and is cut with it. */
export const holesWanted = (p: Project): Want[] => [...doorParts(p).map((d): Want => ({ face: 'door', x: d.x, y: d.y, dia: 22.5, what: d.desc ?? d.id, dev: d.id })), ...entriesOf(p).map((e): Want => ({ face: 'floor', x: entryX(p, e), y: 0, dia: 22.5, what: e === 'mains' ? 'Power cable' : 'Field cables', dev: e }))];
/** The empty hole nearest to where a door part belongs. */
export const freeHole = (w: Work, d: Dev) => w.holes.filter(h => h.face === 'door' && h.dia >= 22 && !Object.values(w.ops).some(o => o.hole === h.id)).sort((a, b) => Math.hypot(a.x - d.x, a.y - d.y) - Math.hypot(b.x - d.x, b.y - d.y))[0];
/** Finishes the wires of one kind the way the last one was made: your strip error, your torque, your ferrule habit. */
export function likeLast(w: Work, kind: (r: ReturnType<typeof reach>) => boolean): number {
  const last = w.wires.at(-1), pr = asProject(w), here = (r: string) => pr.devs.some(d => d.id === r.split(':')[0]); let n = 0;
  // The end you made last that was a real screw joint sets the habit.
  const j = last && joint(w.target, last.a, last.awg), k = last && joint(w.target, last.b, last.awg), use: [End, Joint] | null = !last ? null : !j!.lead && !j!.push ? [last.ea, j!] : !k!.lead && !k!.push ? [last.eb, k!] : null;
  const off = use ? { d: use[0].strip - Math.max(use[1].strip[0], Math.min(use[1].strip[1], use[0].strip)), t: use[0].nm / ((use[1].nm[0] + use[1].nm[1]) / 2), f: use[0].ferrule } : { d: 0, t: 1, f: false };
  const end = (ref: string, awg: number): End => { const q = joint(w.target, ref, awg); return { strip: +((q.strip[0] + q.strip[1]) / 2 + (q.lead ? 0 : off.d)).toFixed(1), ferrule: q.ferrule === 'must' || (q.ferrule === 'may' && off.f), nm: +(((q.nm[0] + q.nm[1]) / 2) * (q.lead ? 1 : off.t)).toFixed(3) }; };
  for (const t of w.target.wires) if (!w.wires.some(x => x.id === t.id) && kind(reach(w.target, t)) && here(t.a) && here(t.b)) { w.wires.push({ id: t.id, a: t.a, b: t.b, awg: t.awg, color: t.color, ea: end(t.a, t.awg), eb: end(t.b, t.awg) }); n++; }
  return n;
}
/** How far along each step is, as done of wanted. */
export function progress(w: Work): Record<StepId, [number, number]> {
  const t = w.target, c = choices(t), wants = holesWanted(t), wires = (k: string[]) => t.wires.filter(x => k.includes(reach(t, x))), made = (l: Wire[]) => l.filter(x => w.wires.some(y => y.id === x.id)).length, inner = wires(['plate', 'door']), outer = wires(['field']), e = entriesOf(t);
  return { choose: [c.filter(x => (x.id === 'box' ? w.box : w.parts[x.id])).length, c.length], rails: [w.rails.length + w.ducts.length, 2 * t.enclosure.rails.length + 1], mount: [Object.keys(w.at).length, plateParts(t).length], holes: [w.holes.length, wants.length], fit: [Object.keys(w.ops).length + +w.plateIn, doorParts(t).length + 1], wire: [made(inner), inner.length], field: [made(outer) + Object.keys(w.entries).length, outer.length + e.length], power: [0, 0] };
}

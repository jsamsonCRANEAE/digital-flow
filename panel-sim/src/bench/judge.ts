import type { Dev, Finding, PartDef, Project } from '../types';
import { getPart } from '../catalog';
import { costOf } from '../design/price';
import { between, FINGER, place } from '../design/place';
import { review } from '../engine/review';
import { AWG, COLORS } from '../engine/wiredata';
import { DUCT_W, frame, lengthFn, partFrontZ } from '../scene/geometry';
import { joint, LBIN, NM } from './craft';
import { asProject, devOf, doorParts, endFault, entriesOf, holesWanted, plateParts, railLen, railOf, reach, redraw, swap, type Choice, type End, type HandWire, type Hole, type StepId, type Work } from './work';

export type Film = 'rail' | 'snap' | 'punch' | 'strip' | 'clamp' | 'gland';
export type Sev = 'right' | 'note' | 'wrong' | 'danger';
/** One line of "what you did" beside "how it should be". */
export interface Row { what: string; yours: string; right: string; sev: Sev }
export interface Diff { id: string; title: string; rows: Row[]; why: string[]; src?: string; film?: Film; pics?: { yours: string; right: string; note: string }; refs: string[] }
const RANK: Sev[] = ['right', 'note', 'wrong', 'danger'];
export const worst = (d: Diff): Sev => d.rows.reduce<Sev>((a, r) => (RANK.indexOf(r.sev) > RANK.indexOf(a) ? r.sev : a), 'right');
export const inches = (mm: number) => { const s = Math.round((Math.abs(mm) / 25.4) * 16), w = Math.floor(s / 16); let n = s % 16, d = 16; while (n && n % 2 === 0) { n /= 2; d /= 2; } return `${w || !n ? w : ''}${w && n ? ' ' : ''}${n ? `${n}/${d}` : ''} in`; };
const mm = (v: number) => `${v.toFixed(1).replace(/\.0$/, '')} mm`;
export const torqueText = (nm: number) => `${nm.toFixed(2)} N·m (${(nm / LBIN).toFixed(1)} lb·in)`;
const span = (a: number, b: number, f: (v: number) => string) => (Math.abs(b - a) < 1e-6 ? f(a) : `${f(a)} to ${f(b)}`);
const nmSpan = (a: number, b: number) => (Math.abs(b - a) < 1e-6 ? torqueText(a) : `${a.toFixed(2)} to ${b.toFixed(2)} N·m (${(a / LBIN).toFixed(1)} to ${(b / LBIN).toFixed(1)} lb·in)`);

/* ---------------------------------------------------------------- choosing */
const key = (f: Finding) => `${f.code}|${f.refs.join()}`;
const keep = (p: Project) => review(p, lengthFn(p)).findings.filter(f => f.sev === 'error' || f.sev === 'warn');
export const facts = (p: PartDef): string => { const q = p.p; return [p.model === 'ocpd' ? `${q.amps} A` : p.model === 'psu' ? `24 V, ${q.iout} A` : p.look === 'contactor' ? `${q.amps} A, motors to ${q.ac3} A` : p.model === 'overload' ? `${q.flaMin} to ${q.flaMax} A` : p.model === 'enclosure' ? `${(p.size[0] / 25.4).toFixed(0)} x ${(p.size[1] / 25.4).toFixed(0)} x ${(p.size[2] / 25.4).toFixed(0)} in` : p.model === 'operator' ? `${q.contacts.map((c: any) => (c.t === 'nc' ? 'normally closed' : 'normally open')).join(', ')}` : q.amps ? `${q.amps} A` : ''][0]; };
const usd = (id: string) => { const c = costOf(id); return c === null ? 'no price' : `$${c.toFixed(2)}`; };

/** Tries your part in the finished design and reports what changes. */
export function judgeChoice(drawing: Project, c: Choice, pick: string): Diff {
  const ref = c.id === 'box' ? drawing.enclosure.part : devOf(drawing, c.id)!.part, a = getPart(pick), b = getPart(ref), rows: Row[] = [], why: string[] = [];
  const show = (p: PartDef) => `${p.mpn.split(' + ')[0]}${facts(p) ? `, ${facts(p)}` : ''}`;
  if (pick === ref) return { id: c.id, title: c.role, rows: [{ what: 'Part', yours: show(a), right: show(b), sev: 'right' }], why: [`This is the one on the drawing. ${usd(pick)}.`], refs: c.id === 'box' ? [] : [c.id] };
  let sev: Sev = 'note';
  if (c.id === 'box') {
    const r = place(drawing.devs, a); if (typeof r === 'string') { sev = 'wrong'; why.push(`${r}.`); }
    else { const hot = keep({ ...(redraw(drawing, pick) as Project) }).filter(f => f.code === 'ENC-HOT'); if (hot.length) { sev = 'wrong'; why.push(hot[0].detail); } else why.push(a.p.area > b.p.area ? 'It fits with more room than the job needs. Spare rail is worth having: panels grow.' : 'It fits.'); }
  } else if (a.look === 'pb') {
    const nc = (p: PartDef) => p.p.contacts[0].t === 'nc', hue = (p: PartDef) => p.name.match(/green|red|blue/)?.[0];
    if (nc(a) !== nc(b)) { sev = 'danger'; why.push(nc(b) ? 'Its contact is open at rest, so the Stop signal is a wire that has to carry current to work. If that wire breaks or a screw works loose, nothing tells you, and Stop does nothing. Closed at rest, a broken wire stops the machine by itself.' : 'Its contact is closed at rest, so the input is on before anyone touches the button, and it drops out when the button is pressed.'); }
    if (hue(a) !== hue(b)) { if (sev === 'note') sev = 'wrong'; why.push('Colour is an instruction to someone in a hurry. The usual scheme, in IEC 60204-1 and NFPA 79, is green for start, red for stop and blue for reset.'); }
  } else {
    const base = new Set(keep(drawing).map(key)), now = keep(swap(drawing, c.id, pick)).filter(f => !base.has(key(f)));
    if (now.length) { sev = now.some(f => f.sev === 'error') ? 'danger' : 'wrong'; for (const f of now.slice(0, 2)) why.push(`${f.title}. ${f.detail}`); }
    else why.push(`It works too: the design check finds nothing new.`);
  }
  rows.push({ what: 'Part', yours: show(a), right: show(b), sev }); const w = a.size[0] - b.size[0];
  if (c.id !== 'box' && Math.abs(w) > 1) rows.push({ what: 'Width on the rail', yours: mm(a.size[0]), right: mm(b.size[0]), sev: 'note' });
  if (usd(pick) !== usd(ref)) rows.push({ what: 'Price', yours: usd(pick), right: usd(ref), sev: 'note' });
  return { id: c.id, title: c.role, rows, why, refs: c.id === 'box' ? [] : [c.id] };
}

/* ---------------------------------------------------------------- rail, duct, parts */
const FINGER_SRC = 'DryRun layout rule: 14 mm, or the clearance the maker asks for if that is more';
export function judgeRails(w: Work): Diff[] {
  const t = w.target, f = frame(t), L = railLen(t), out: Diff[] = [], max = f.iw - 2 * DUCT_W - 4, rails = [...w.rails].sort((a, b) => b.y - a.y), ducts = [...w.ducts].sort((a, b) => b - a);
  const on = (i: number) => plateParts(t).filter(d => !d.parent && getPart(d.part).mount === 'din' && railOf(t.enclosure.rails, d.y) === i);
  t.enclosure.rails.forEach((y, i) => {
    const r = rails[i], reach = (d: Dev) => getPart(d.part).size[1] / 2 + Math.max(FINGER, getPart(d.part).gap?.[1] ?? 0), who = [...on(i)].sort((a, b) => reach(b) - reach(a))[0], half = who ? reach(who) : 17.5 + FINGER, ask = who ? Math.max(FINGER, getPart(who.part).gap?.[1] ?? 0) : FINGER, rows: Row[] = [], why: string[] = [];
    if (!r) { out.push({ id: `rail${i}`, title: `Rail ${i + 1}`, rows: [{ what: 'Rail', yours: 'not fitted', right: `${y >= 0 ? '+' : '-'}${inches(y)} from the centre`, sev: 'wrong' }], why: [], film: 'rail', refs: [] }); return; }
    const need = on(i).reduce((s, d) => s + getPart(d.part).size[0], 0), long = r.len > max, short = r.len < need + 4;
    rows.push({ what: 'Length', yours: `${mm(r.len)} (${inches(r.len)})`, right: `${mm(L)} (${inches(L)})`, sev: long || short ? 'wrong' : Math.abs(r.len - L) < 6 ? 'right' : 'note' });
    if (long) why.push('It is longer than the gap between the side ducts, so it will sit on them and not on the plate.'); if (short) why.push(`The parts for this rail add up to ${mm(need)} before any gaps.`); else if (!long && L - r.len >= 6) why.push(`It could be ${mm(L - r.len)} longer. Spare rail costs almost nothing now, and a new part later will want it.`);
    const above = ducts.filter(d => d > r.y).at(-1), below = ducts.find(d => d < r.y), up = above === undefined ? Infinity : above - DUCT_W / 2 - r.y - half + ask, dn = below === undefined ? Infinity : r.y - half + ask - (below + DUCT_W / 2), room = Math.min(up, dn);
    rows.push({ what: 'Height from the centre', yours: `${r.y >= 0 ? '+' : '-'}${inches(r.y)}`, right: `${y >= 0 ? '+' : '-'}${inches(y)}`, sev: Math.abs(r.y - y) < 4 ? 'right' : 'note' });
    if (Number.isFinite(room)) { rows.push({ what: who ? `Clear space from ${who.id} to the duct` : 'Clear space to the duct', yours: mm(Math.max(0, room)), right: `${ask} mm or more`, sev: room >= ask - 0.6 ? 'right' : 'wrong' }); if (room < ask - 0.6) why.push(ask > FINGER ? `${who.id} will sit ${room < 0 ? 'under the duct' : `${mm(room)} from the ${up < dn ? 'upper' : 'lower'} duct`}, and its maker asks for ${ask} mm. It has no fan: the air that rises past it is all the cooling it gets.` : `The ${up < dn ? 'upper' : 'lower'} screws end up ${room < 0 ? 'under the duct' : `${mm(room)} from it`}. You would be bending wire round a corner with no room for a screwdriver.`); }
    if (!why.length) why.push(Math.abs(r.y - y) < 4 ? 'Square, clear of the duct, and where the drawing puts it.' : 'Not where the drawing puts it, but the clearances work, so this is a choice and not a mistake.');
    out.push({ id: `rail${i}`, title: `Rail ${i + 1}`, rows, why, src: ask > FINGER ? getPart(who.part).src : FINGER_SRC, film: 'rail', refs: [] });
  });
  const miss = t.enclosure.rails.length + 1 - ducts.length; if (miss > 0) out.push({ id: 'duct', title: 'Wire duct', rows: [{ what: 'Runs across', yours: `${ducts.length}`, right: `${t.enclosure.rails.length + 1}`, sev: 'wrong' }], why: ['Every row of screws needs a duct beside it. Without one the wires cross the parts below.'], film: 'rail', refs: [] });
  return out;
}
export function judgeMount(w: Work): Diff[] {
  const t = w.target, f = frame(asProject(w)), out: Diff[] = [], rails = w.rails.map(r => r.y).sort((a, b) => b - a);
  const wide = (d: Dev) => t.devs.filter(c => c.parent === d.id && getPart(d.part).look === 'plc').reduce((s, c) => s + getPart(c.part).size[0], 0);
  for (const d of plateParts(t)) {
    const a = w.at[d.id], p = getPart(d.part), rows: Row[] = [], why: string[] = []; let src: string | undefined;
    if (!a) { out.push({ id: d.id, title: `${d.id}, ${d.desc ?? p.name}`, rows: [{ what: 'Part', yours: 'not mounted', right: 'on the plate', sev: 'wrong' }], why: [], film: 'snap', refs: [d.id] }); continue; }
    if (d.parent) { const ok = a.slot === d.slot; rows.push({ what: 'Slot', yours: `${a.slot}`, right: `${d.slot}`, sev: ok ? 'right' : 'wrong' }); why.push(ok ? 'In the slot the program expects.' : 'A module takes its addresses from its slot. The program will read and write the wrong module.'); out.push({ id: d.id, title: `${d.id}, ${d.desc ?? p.name}`, rows, why, film: 'snap', refs: [d.id] }); continue; }
    if (p.mount === 'din') { const mine = railOf(rails, a.y), his = railOf(t.enclosure.rails, d.y); rows.push({ what: 'Rail', yours: `${mine + 1}`, right: `${his + 1}`, sev: mine === his ? 'right' : 'note' });
      const above = f.ducts.filter(y => y > a.y).at(-1) ?? f.ih / 2, below = f.ducts.find(y => y < a.y) ?? -f.ih / 2, room = Math.min(above - DUCT_W / 2 - a.y, a.y - below - DUCT_W / 2) - p.size[1] / 2, need = Math.max(FINGER, p.gap?.[1] ?? 0);
      if (room < need - 0.6) { rows.push({ what: 'Room above and below', yours: mm(room), right: `${need} mm or more`, sev: 'wrong' }); why.push(p.gap?.[1] ? 'Its maker asks for this much clear space. It has no fan, so rising air is all the cooling it gets.' : 'There is no room between its screws and the duct for fingers and a bend of wire.'); src = p.gap?.[1] ? p.src : FINGER_SRC; }
    } else { const off = Math.hypot(a.x - d.x, a.y - d.y); rows.push({ what: 'Place', yours: off < 15 ? 'as drawn' : `${mm(off)} from the drawing`, right: 'as drawn', sev: off < 15 ? 'right' : 'note' }); }
    // Neighbours on the same rail.
    let least = Infinity, who = '', want = 0, boss: PartDef | null = null;
    for (const q of plateParts(t)) { const o = w.at[q.id]; if (q.id === d.id || !o || q.parent || Math.abs(o.y - a.y) > 30) continue; const qp = getPart(q.part), g = o.x > a.x ? o.x - qp.size[0] / 2 - (a.x + p.size[0] / 2 + wide(d)) : a.x - p.size[0] / 2 - (o.x + qp.size[0] / 2 + wide(q)), n = between(p, qp); if (n.mm > 1 && g < n.mm - 0.6 && g - n.mm < least - want) { least = g; who = q.id; want = n.mm; boss = n.maker; } }
    if (Number.isFinite(least)) { rows.push({ what: `Gap to ${who}`, yours: mm(Math.max(0, least)), right: `${want} mm or more`, sev: boss ? 'wrong' : 'note' }); why.push(boss ? `The maker of ${boss.mpn.split(' + ')[0]} asks for this distance. Parts that make heat need air at their sides: packed tight they run hot and age early.` : 'A little air at the sides keeps parts cooler, and leaves room for a label and an end stop.'); src = boss ? (boss as PartDef).src : 'DryRun layout rule, where the maker gives no figure'; }
    if (!why.length) why.push(rows.every(r => r.sev === 'right') ? 'Hooked over the top edge, pressed until it clicked, with room around it.' : 'Not where the drawing has it, but it has the room it needs. Update the drawing, or the next person will trust it and be wrong.');
    out.push({ id: d.id, title: `${d.id}, ${d.desc ?? p.name}`, rows, why, src, film: 'snap', refs: [d.id] });
  }
  return out;
}

/* ---------------------------------------------------------------- holes and fitting */
const HOLE_SRC = 'A 22 mm operator takes a 22.5 mm (7/8 in) hole';
export const pilotFor = (dia: number) => (dia < 20 ? 8 : 11);
export function judgeHole(w: Work, h: Hole): Diff {
  const t = w.target, wants = holesWanted(t).filter(q => q.face === h.face).sort((a, b) => Math.hypot(a.x - h.x, a.y - h.y) - Math.hypot(b.x - h.x, b.y - h.y)), q = wants[0], rows: Row[] = [], why: string[] = [], off = q ? Math.hypot(q.x - h.x, q.y - h.y) : 0;
  if (!q || off > 40) return { id: `h${h.id}`, title: 'A hole the drawing does not have', rows: [{ what: 'Hole', yours: `${h.dia} mm`, right: 'none here', sev: 'wrong' }], why: ['Every extra hole is a way in for dust, water and fingers. Close it with a hole plug of the same rating as the box.'], film: 'punch', refs: [] };
  const small = h.dia < 22, big = h.dia > 23.5;
  rows.push({ what: 'Hole size', yours: mm(h.dia), right: mm(q.dia), sev: small || big ? 'wrong' : 'right' });
  if (small) why.push('The part will not go through. You can still open it up with the right punch.'); if (big) why.push(h.dia > 29 ? 'The part drops through and its gasket cannot reach the metal. A hole cannot be made smaller: this needs a reducing washer or a new door.' : 'The part sits off centre and its gasket barely covers the edge, so the box loses its seal.');
  if (h.face === 'door') { rows.push({ what: 'Across from the centre', yours: `${h.x < 0 ? '-' : ''}${inches(h.x)}`, right: `${q.x < 0 ? '-' : ''}${inches(q.x)}`, sev: Math.abs(h.x - q.x) <= 2 ? 'right' : Math.abs(h.x - q.x) < 6 ? 'note' : 'wrong' }, { what: 'Up from the centre', yours: `${h.y < 0 ? '-' : ''}${inches(h.y)}`, right: `${q.y < 0 ? '-' : ''}${inches(q.y)}`, sev: Math.abs(h.y - q.y) <= 2 ? 'right' : Math.abs(h.y - q.y) < 6 ? 'note' : 'wrong' });
    if (off > 2) why.push(`It is ${mm(off)} from its mark. Eyes find a crooked row of buttons at once. Centre-punch the mark first, so the drill cannot walk.`);
    const clash = behind(w, h.x, h.y); if (clash) { rows.push({ what: 'Behind the door', yours: `meets ${clash.id}`, right: 'clear', sev: 'danger' }); why.push(`The contact block behind this hole reaches ${mm(clash.over)} into ${clash.id} when the door shuts.`); }
    const near = w.holes.filter(o => o.face === 'door' && o.id !== h.id).map(o => Math.hypot(o.x - h.x, o.y - h.y)).sort((a, b) => a - b)[0]; if (near < 40) { rows.push({ what: 'Distance to the next hole', yours: mm(near), right: '40 mm or more', sev: 'wrong' }); why.push('The caps or the contact blocks behind them will touch.'); } }
  rows.push({ what: 'Edge', yours: h.clean ? 'deburred' : 'burr left on', right: 'deburred', sev: h.clean ? 'right' : 'wrong' }); if (!h.clean) why.push('A burr lifts the gasket off the paint, and it cuts wire insulation and hands.');
  if (h.late) { rows.push({ what: 'When', yours: 'with the plate in the box', right: 'before the plate goes in', sev: 'danger' }); why.push('Steel chips fall on whatever is below. One in a relay or a power supply can sit there a long time before it shorts something. Take the plate out first, or cover it completely and vacuum after.'); }
  if (!why.length) why.push('Right size, on its mark, clean edge.');
  const pic = !h.clean && !small && !big ? 'hole_burr' : small ? 'hole_16' : big ? (h.dia > 28 ? 'hole_30' : 'hole_25') : 'hole_22';
  const size = ({ hole_16: 16, hole_25: 25.4, hole_30: 30.5 } as Record<string, number>)[pic], drawn = size && Math.abs(size - h.dia) > 0.5 ? `. Yours is ${mm(h.dia)}; the picture is ${mm(size)}` : '';
  return { id: `h${h.id}`, title: `Hole for ${q.what}`, rows, why, src: HOLE_SRC, film: 'punch', pics: pic === 'hole_burr' ? { yours: pic, right: 'hole_clean', note: 'The black seal of a 22 mm button against the door, close up and cut open. Look for the gap. The burr is drawn 1 mm high so you can see it; most are smaller' } : { yours: pic, right: 'hole_22', note: q.dev && t.devs.some(d => d.id === q.dev) ? `A 22 mm button in the hole, cut open${drawn}` : `The same hole with a 22 mm button in it, cut open${drawn}` }, refs: q.dev ? [q.dev] : [] };
}
/** The part a contact block would hit when the door shuts, and by how much. */
export function behind(w: Work, x: number, y: number): { id: string; over: number } | null {
  const pr = asProject(w), f = frame(pr); let hit: { id: string; over: number } | null = null;
  for (const d of plateParts(pr)) { const p = getPart(d.part), a = d.parent ? pr.devs.find(q => q.id === d.parent) : d; if (!a || d.parent) continue; if (Math.abs(x - d.x) < p.size[0] / 2 + 15 && Math.abs(y - d.y) < p.size[1] / 2 + 15) { const over = 15 + partFrontZ(p.look, p.size) + 62 - f.d; if (over > 0 && over > (hit?.over ?? 0)) hit = { id: d.id, over }; } }
  return hit;
}
export function judgeHoles(w: Work): Diff[] {
  const out = w.holes.map(h => judgeHole(w, h)), t = w.target;
  for (const q of holesWanted(t)) if (!w.holes.some(h => h.face === q.face && Math.hypot(h.x - q.x, h.y - q.y) <= 40)) out.push({ id: `want-${q.dev}`, title: `Hole for ${q.what}`, rows: [{ what: 'Hole', yours: 'not cut', right: mm(q.dia), sev: 'wrong' }], why: [], film: 'punch', refs: [] });
  return out;
}
export function judgeFit(w: Work): Diff[] {
  const out: Diff[] = [{ id: 'plate', title: 'Backplate', rows: [{ what: 'Plate', yours: w.plateIn ? 'bolted in' : 'still on the bench', right: 'bolted in', sev: w.plateIn ? 'right' : 'wrong' }], why: [w.plateIn ? 'Four nuts on the studs, down to bare metal. The plate is the earth of everything on it, so paint under a nut is a fault waiting for the day it is needed.' : 'The door and field wires need the plate in the box.'], refs: [] }];
  for (const d of doorParts(w.target)) {
    const o = w.ops[d.id], h = o && w.holes.find(x => x.id === o.hole), title = `${d.id}, ${d.desc ?? getPart(d.part).name}`;
    if (!o || !h) { out.push({ id: d.id, title, rows: [{ what: 'Operator', yours: 'not fitted', right: 'in the door', sev: 'wrong' }], why: [], film: 'punch', refs: [d.id] }); continue; }
    const off = Math.hypot(h.x - d.x, h.y - d.y), rows: Row[] = [{ what: 'Which hole', yours: off < 20 ? 'its own' : 'another part\'s', right: 'its own', sev: off < 20 ? 'right' : 'wrong' }], why: string[] = [];
    const lo = NM.operator * 0.6, hi = NM.operator * 1.05; rows.push({ what: 'Mounting screw', yours: torqueText(o.nm), right: `up to ${torqueText(NM.operator)}`, sev: o.nm > hi ? 'wrong' : o.nm < lo ? 'wrong' : 'right' });
    if (off >= 20) why.push('An operator reads the label, not the wire number. Swapped buttons are the kind of mistake that hurts somebody.');
    why.push(o.nm > hi ? 'Over-tightened, the plastic body cracks. The maker prints this as a warning.' : o.nm < lo ? 'It will turn in the hole, work its wires loose, and let water past the gasket.' : 'Snug, square and sealed.');
    out.push({ id: d.id, title, rows, why, src: 'AutomationDirect 22 mm pushbuttons, page tPIL-1: 4.5 lb·in at most', film: 'punch', refs: [d.id] });
  }
  return out;
}

/* ---------------------------------------------------------------- wires */
/** What each colour promises the next person, after NFPA 79. White with a blue stripe for 0 V is common US practice; I could not check it against the standard's own text. */
export const MEANS: Record<string, string> = { BK: 'live power conductor', RD: 'live AC control wire', BU: 'live DC control wire', WH: 'neutral, grounded AC', 'WH/BU': '0 V, grounded DC', GN: 'equipment ground', 'GN/YE': 'equipment ground', OG: 'stays live with the main switch off', YE: 'stays live with the main switch off (older panels)' };
const picName = (d: number, t: 'loose' | 'right' | 'over') => { const k = Math.max(-4, Math.min(6, Math.round(d))); return `clamp_${k < 0 ? 'm' : k > 0 ? 'p' : ''}${Math.abs(k)}_${t}`; };
export const stripOff = (e: End, s: [number, number]) => (e.strip < s[0] ? e.strip - s[0] : e.strip > s[1] ? e.strip - s[1] : 0);
export const tightness = (nm: number, r: [number, number]): 'loose' | 'right' | 'over' => (nm < r[0] * NM.weak ? 'loose' : nm > r[1] * NM.over ? 'over' : 'right');
export function judgeEnd(w: Work, ref: string, e: End, awg = 14): Diff {
  const j = joint(w.target, ref, awg), rows: Row[] = [], why: string[] = [], off = stripOff(e, j.strip), t = j.push ? 'right' : tightness(e.nm, j.nm);
  if (j.lead) return { id: ref, title: `End at ${ref}`, rows: [{ what: 'Lead', yours: 'factory made', right: 'factory made', sev: 'right' }], why: ['The cable is moulded on. There is no joint for you to make at this end.'], refs: [ref] };
  rows.push({ what: 'Stripped length', yours: mm(e.strip), right: span(...j.strip, mm), sev: Math.abs(off) <= 1 ? 'right' : off <= -3 || off >= 4 ? 'danger' : 'wrong' });
  if (off <= -3) why.push(`${mm(-off)} short: the clamp has closed on insulation, and that holds it off the copper. The bench treats this as open. A real one may ring out today and open later, as the plastic gives.`); else if (off < -1) why.push(`${mm(-off)} short: the edge of the clamp bites insulation, so it cannot close properly on the copper.`);
  else if (off > 3) why.push(`${mm(off)} long: bare copper stands out of the terminal, where a finger or the next wire can touch it.`); else if (off > 1) why.push(`${mm(off)} long: bare copper shows behind the clamp. A deep terminal may still cover it. A shallow one will not.`);
  if (j.push) rows.push({ what: 'Clamp', yours: 'spring', right: 'spring', sev: 'right' }); else rows.push({ what: 'Screw', yours: torqueText(e.nm), right: nmSpan(...j.nm), sev: t === 'right' ? (e.nm < j.nm[0] * 0.95 || e.nm > j.nm[1] * 1.1 ? 'note' : 'right') : t === 'loose' ? 'danger' : 'wrong' });
  if (t === 'loose') why.push('Loose. It can pass every test on the day. Under load the joint heats, moves as it warms and cools, and gets looser.'); if (t === 'over') why.push('Over-tight. Strands are cut or crushed, so the copper left has to carry it all, and the screw is damaged for the next person.');
  if (e.ferrule && j.ferrule === 'no') { rows.push({ what: 'Ferrule', yours: 'fitted', right: 'none', sev: 'wrong' }); why.push(j.note ?? 'The maker does not allow one here.'); } else if (!e.ferrule && j.ferrule === 'must') { rows.push({ what: 'Ferrule', yours: 'none', right: 'fitted', sev: 'wrong' }); why.push(`${j.note ?? ''} Loose strands spread under the screw, and one that escapes can touch the next terminal.`.trim()); } else if (e.ferrule) rows.push({ what: 'Ferrule', yours: 'fitted', right: 'fine here', sev: 'right' });
  if (!why.length) why.push('Copper fills the clamp, insulation meets it, and the screw is at its figure. Give it a tug and it stays.');
  return { id: ref, title: `End at ${ref}`, rows, why, src: j.src, film: 'clamp', pics: j.push ? undefined : { yours: picName(off, t), right: 'clamp_0_right', note: `One common screw terminal, cut open, with your error in strip length and torque${e.ferrule ? ', drawn without the ferrule' : ''}${t === 'over' ? '. How much it cuts is our estimate' : ''}` }, refs: [ref] };
}
/** Screws that are the same point: both sides of a terminal, a jumpered group, a bar. */
export function samePoint(p: Project): (a: string, b: string) => boolean {
  const up = new Map<string, string>(), find = (x: string): string => { const u = up.get(x); return !u || u === x ? x : find(u); }, join = (a: string, b: string) => up.set(find(a), find(b));
  for (const d of p.devs) { const q = getPart(d.part); if (q.model === 'pdb') { for (const x of q.terms) if (x.id.length > 1) join(`${d.id}:${x.id[0]}`, `${d.id}:${x.id}`); } else if (q.look === 'strip') { for (let i = 1; i <= q.p.poles; i++) join(`${d.id}:${i}A`, `${d.id}:${i}B`); for (const g of (d.props.jumpers ?? []) as number[][]) for (const i of g.slice(1)) join(`${d.id}:${g[0]}A`, `${d.id}:${i}A`); } else if (q.look === 'gnd') for (const t of q.terms) join(`${d.id}:${t.id}`, 'ENC:PE'); }
  return (a, b) => a === b || find(a) === find(b);
}
/** Which of the wires you ran the breaker or fuse feeding them would not protect, by the design check's own rule. */
let lastThin: [string, Map<string, string>] = ['', new Map()];
function unprotected(w: Work): Map<string, string> {
  const g = new Map(w.wires.map(x => [x.id, x.awg])), k = `${w.job}|${w.wires.map(x => `${x.id}${x.awg}`)}`; if (lastThin[0] === k) return lastThin[1];
  const p = { ...w.target, wires: w.target.wires.map(x => ({ ...x, awg: g.get(x.id) ?? x.awg })) }, out = new Map<string, string>();
  for (const f of review(p, lengthFn(p)).findings) if (f.code === 'WIRE-PROT') for (const id of f.refs.slice(1)) out.set(id, f.title.split(' does not')[0]);
  lastThin = [k, out]; return out;
}
export function judgeWire(w: Work, x: HandWire, same = samePoint(w.target)): Diff {
  const t = w.target.wires.find(q => q.id === x.id), rows: Row[] = [], why: string[] = [];
  if (!t) return { id: x.id, title: `${x.id}, ${x.a} to ${x.b}`, rows: [{ what: 'Wire', yours: 'added', right: 'not on the drawing', sev: 'wrong' }], why: ['Take it out, or draw it. A wire nobody drew is the first thing to mislead whoever finds the fault.'], film: 'clamp', refs: [x.id] };
  let [a, b] = [x.a, x.b]; if (!(same(a, t.a) && same(b, t.b)) && same(a, t.b) && same(b, t.a)) [a, b] = [b, a]; // which way round a wire is run makes no difference
  for (const [n, y, r] of [['From', a, t.a], ['To', b, t.b]] as const) { const ok = y === r, eq = same(y, r); rows.push({ what: n, yours: y, right: r, sev: ok ? 'right' : eq ? 'note' : 'danger' }); if (!ok && eq) why.push(`${y} is the same point as ${r}, so it works. The drawing and the wire label now disagree, though.`); if (!eq) why.push(`${y} is a different point in the circuit. Find it now with a meter, not later with a breaker.`); }
  const thin = x.awg > t.awg, by = thin ? unprotected(w).get(x.id) : undefined; rows.push({ what: 'Size', yours: `${x.awg} AWG`, right: `${t.awg} AWG`, sev: x.awg === t.awg ? 'right' : by ? 'danger' : thin ? 'wrong' : 'note' });
  if (thin) why.push(by ? `${x.awg} AWG is good for ${AWG[x.awg].amps} A, and what feeds it is ${by}. It would let the wire overheat without tripping.` : `${x.awg} AWG is good for ${AWG[x.awg].amps} A. The drawing asks for ${t.awg} AWG, good for ${AWG[t.awg].amps} A. The design check finds no breaker or fuse here that is too big for it, but it is not the wire that was drawn.`); else if (x.awg < t.awg) why.push('Thicker than needed is safe, but it is stiff, fills the duct and pulls on small screws.');
  rows.push({ what: 'Colour', yours: COLORS[x.color]?.name ?? x.color, right: COLORS[t.color]?.name ?? t.color, sev: x.color === t.color ? 'right' : /GN/.test(x.color) !== /GN/.test(t.color) ? 'danger' : 'wrong' });
  if (x.color !== t.color) why.push(`${COLORS[x.color]?.name ?? x.color} means ${MEANS[x.color] ?? 'nothing agreed'}. On the drawing this one is ${MEANS[t.color] ?? COLORS[t.color]?.name}. The next person will believe the colour.`);
  const ends = [judgeEnd(w, x.a, x.ea, x.awg), judgeEnd(w, x.b, x.eb, x.awg)], bad = ends.sort((p, q) => RANK.indexOf(worst(q)) - RANK.indexOf(worst(p)))[0];
  for (const e of ends) for (const r of e.rows) if (r.sev !== 'right') rows.push({ ...r, what: `${r.what} at ${e.id}` });
  for (const e of ends) if (worst(e) !== 'right') for (const y of e.why) if (!why.includes(y)) why.push(y);
  if (!why.length) why.push('Right wire, right screws, right size and colour, both ends sound.');
  return { id: x.id, title: `${x.id}, ${t.a} to ${t.b}`, rows, why, src: bad.src, film: bad.rows.some(r => r.what === 'Stripped length' && r.sev !== 'right') ? 'strip' : 'clamp', pics: bad.pics, refs: [x.id, x.a, x.b] };
}
export function judgeWires(w: Work, kinds: ReturnType<typeof reach>[]): Diff[] {
  const same = samePoint(w.target), mine = w.wires.filter(x => kinds.includes(reach(w.target, w.target.wires.find(t => t.id === x.id) ?? x))), out = mine.map(x => judgeWire(w, x, same));
  for (const t of w.target.wires) if (kinds.includes(reach(w.target, t)) && !w.wires.some(x => x.id === t.id)) out.push({ id: t.id, title: `${t.id}, ${t.a} to ${t.b}`, rows: [{ what: 'Wire', yours: 'not run', right: `${t.awg} AWG ${COLORS[t.color]?.name.toLowerCase()}`, sev: 'wrong' }], why: [], film: 'clamp', refs: [t.a, t.b] });
  return out;
}
/** Jacket inside the box, mm, and dome-nut torque, N·m. */
export const GLAND = { jacket: [5, 10] as [number, number], nm: [3.5, 4.5] as [number, number], src: 'Torque: AutomationDirect, Bimed BSPBX-22-W 1/2 in nylon gland, page tWIR-168, 4.0 ± 0.5 N·m. Jacket length: usual practice' };
export function judgeEntry(w: Work, id: 'mains' | 'field'): Diff {
  const e = w.entries[id], title = id === 'mains' ? 'Power cable entry' : 'Field cable entry', rows: Row[] = [], why: string[] = [];
  if (!e) return { id, title, rows: [{ what: 'Cord grip', yours: 'not fitted', right: 'tight on the jacket', sev: 'wrong' }], why: [], film: 'gland', refs: [] };
  const [lo, hi] = GLAND.jacket, short = e.jacket < 2, t = tightness(e.nm, GLAND.nm);
  rows.push({ what: 'Jacket inside the box', yours: mm(e.jacket), right: `${lo} to ${hi} mm`, sev: short ? 'danger' : e.jacket < lo || e.jacket > 25 ? 'note' : 'right' }, { what: 'Dome nut', yours: torqueText(e.nm), right: nmSpan(...GLAND.nm), sev: t === 'right' ? 'right' : t === 'loose' ? 'danger' : 'wrong' });
  if (short) why.push('The rubber is closing on loose cores. It cannot seal round them and it cannot hold them, so a pull on the cable lands on your screws.'); if (e.jacket > 25) why.push('More jacket than needed is safe, only bulky.');
  if (t === 'loose') why.push('The cable can slide. The first person to trip on it pulls a wire out of a terminal, and water runs in along the jacket.'); if (t === 'over') why.push('Over-tight, a nylon grip strips its thread or cuts into the jacket.'); if (!why.length) why.push('The jacket passes the rubber, the rubber grips the jacket, and the screws inside carry no load.');
  return { id, title, rows, why, src: GLAND.src, film: 'gland', pics: { yours: short ? 'gland_short' : t === 'loose' ? 'gland_loose' : 'gland_right', right: 'gland_right', note: 'A cord grip in the wall of the box, cut open' }, refs: [] };
}

/** Your work beside the drawing, one step at a time. */
export function compare(w: Work, s: StepId): Diff[] {
  if (s === 'rails') return judgeRails(w); if (s === 'mount') return judgeMount(w); if (s === 'holes') return judgeHoles(w); if (s === 'fit') return judgeFit(w);
  if (s === 'wire') return judgeWires(w, ['plate', 'door']); if (s === 'field') return [...entriesOf(w.target).map(e => judgeEntry(w, e)), ...judgeWires(w, ['field'])];
  if (s === 'power') return (['rails', 'mount', 'holes', 'fit', 'wire', 'field'] as StepId[]).flatMap(k => compare(w, k)); return [];
}
export const tally = (d: Diff[]) => { const n: Record<Sev, number> = { right: 0, note: 0, wrong: 0, danger: 0 }; for (const x of d) n[worst(x)]++; return n; };
export { endFault };

import type { PartDef, Project, Step } from '../types';
import { fullName, getPart } from '../catalog';
import { COLORS } from '../engine/wiredata';
import { describeStep } from '../engine/runner';
import { review } from '../engine/review';
import { joint, LBIN, NM, type Joint } from '../bench/craft';
import { inches, torqueText } from '../bench/judge';
import { lengthFn, SLACK, TAIL } from '../scene/geometry';
import { isField } from '../design/order';
import { addWords, type Plan, readingsOf, STAGES, type Stage, supplyAt, UNIT } from './measure';

/** Whose joint it is to make: a screw here, a spring, a lead fitted at the factory, or somebody else's terminal. */
export type Held = 'screw' | 'push' | 'lead' | 'site' | 'stud' | 'part';
export interface Landing { ref: string; dev: string; wires: string[]; /** Thickest wire under it. */ awg: number; how: Held; j: Joint }
/** Every terminal with a wire on it, in the order the parts sit in the drawing. */
export function landings(pr: Project): Landing[] {
  const at = new Map<string, { wires: string[]; awg: number }>();
  for (const w of pr.wires) for (const t of [w.a, w.b]) { const x = at.get(t) ?? { wires: [], awg: w.awg }; x.wires.push(w.id); x.awg = Math.min(x.awg, w.awg); at.set(t, x); }
  const order = new Map(pr.devs.map((d, i) => [d.id, i]));
  return [...at].map(([ref, x]): Landing => {
    const dev = ref.split(':')[0], d = pr.devs.find(q => q.id === dev), j = joint(pr, ref, x.awg);
    return { ref, dev, ...x, j, how: !d ? 'stud' : getPart(d.part).model === 'mains' ? 'site' : j.lead ? 'lead' : j.push ? 'push' : d.zone === 'field' && j.maker === 'none' ? 'part' : 'screw' };
  }).sort((a, b) => (order.get(a.dev) ?? -1) - (order.get(b.dev) ?? -1) || a.ref.localeCompare(b.ref, undefined, { numeric: true }));
}
const NO_FIGURE: Partial<Record<Held, string>> = { site: 'The building supply. Its terminal belongs to the electrician who feeds it.', stud: 'The ground stud of the box takes a ring lug under a nut. Use the figure on the box maker\'s sheet.', part: 'No figure for this part. Take it from the sheet or the label on the part itself.' };

export interface CutRow { id: string; a: string; b: string; awg: number; color: string; /** Null when the run goes out to the field, where the drawing cannot know the distance. */ mm: number | null; given: boolean }
export function cuts(pr: Project): CutRow[] { const len = lengthFn(pr); return pr.wires.map(w => ({ id: w.id, a: w.a, b: w.b, awg: w.awg, color: w.color, given: w.len !== undefined, mm: w.len !== undefined ? Math.round(w.len * 1000) : isField(pr, w.a) || isField(pr, w.b) ? null : Math.round(len(w) * 1000) })); }

/** Things that are set or fitted rather than wired. A right panel with a wrong dial is still wrong. */
export function settings(pr: Project): { id: string; what: string; set: string }[] {
  return pr.devs.flatMap(d => { const p = getPart(d.part), q: Record<string, any> = { ...p.p, ...d.props }, row = (set: string) => [{ id: d.id, what: d.desc ?? p.name, set }]; return p.model === 'ocpd' ? row(q.fuse ? `Fit a ${q.amps} A fuse` : `Breaker marked ${q.amps} A${q.poles > 1 ? `, ${q.poles} poles` : ''}`) : p.model === 'overload' ? row(`Dial at ${q.fla} A, then check that against the motor plate`) : p.model === 'strip' && q.jumpers?.length ? row(`Jumpers across ${(q.jumpers as number[][]).map(g => g.join(', ')).join(' and ')}`) : []; });
}

/** One step of a test as something a person does with their hands, or null when there is nothing to do. */
export function doing(pr: Project, steps: Step[], i: number): string | null {
  const s = steps[i]; if (s.op === 'wait') return null; if (s.op === 'tag') return `Set "${s.tag}" in ${s.dev} to ${s.v === true ? 'on' : s.v === false ? 'off' : s.v}`; if (s.op !== 'act') return describeStep(s);
  const d = pr.devs.find(x => x.id === s.dev), look = d ? getPart(d.part).look : '', nm = d?.desc ? `${d.desc} (${s.dev})` : s.dev, near = (k: number, v: boolean) => { const t = steps[k]; return t?.op === 'act' && t.dev === s.dev && t.v === v; };
  if (typeof s.v !== 'boolean') return `Set ${nm} to ${s.v}`;
  if (look === 'pb') return s.v ? (near(i + 1, false) || (steps[i + 1]?.op === 'wait' && near(i + 2, false)) ? `Press ${nm} and let go` : `Press and hold ${nm}`) : near(i - 1, true) || (steps[i - 1]?.op === 'wait' && near(i - 2, true)) ? null : `Let go of ${nm}`;
  if (look === 'prox') return s.v ? `Put a part in front of ${nm}` : `Take the part away from ${nm}`;
  if (look === 'estop') return s.v ? `Push in ${nm}` : `Reset ${nm}`;
  return s.v ? `Operate ${nm}` : `Put ${nm} back`;
}
/** The steps that bring it to its running state, in words. */
export const startWords = (pr: Project): string[] => { const go = pr.safety?.setup ?? pr.run ?? []; return go.flatMap((s, i) => (s.op === 'until' || s.op === 'check' || s.op === 'hold' ? [`Wait for: ${s.note ?? s.e}`] : doing(pr, go, i) ?? [])); };
/** Dry-run tests that can be repeated by hand. Ones that inject a fault or fake a reading are left to somebody who can plan that safely. */
export const handTests = (pr: Project) => pr.tests.filter(t => t.steps.some(s => s.op === 'check' || s.op === 'until' || s.op === 'hold') && t.steps.every(s => !['fault', 'clear', 'force', 'proc', 'mains'].includes(s.op)));

const h = (s: unknown) => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const mm = (x: number) => `${x} mm (${inches(x)})`;
const strip = (r: Joint['strip']) => (r[0] === r[1] ? `${r[0]} mm` : `${r[0]} to ${r[1]} mm`);
const turn = ([a, b]: Joint['nm']) => (a === b ? torqueText(a) : `${a.toFixed(2)} to ${torqueText(b)}`.replace(/\((.*) lb·in\)/, (_, x) => `(${(a / LBIN).toFixed(1)} to ${x} lb·in)`));
const FER = { no: 'None', may: 'If you like', must: 'Yes, on flexible wire' } as const;
const FROM = { both: 'Maker', torque: 'Maker, torque only', none: 'Usual for the size' } as const;
const box = '<i class="bx"></i>', blank = (w = 90) => `<i class="ln" style="min-width:${w}px"></i>`, read = (u: string, w = 90) => `<span class="nw">${blank(w)} ${u}</span>`;
const table = (head: string[], rows: string[][]) => `<table><thead><tr>${head.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
const CSS = `body{font:13px/1.45 Inter,Arial,sans-serif;color:#111;max-width:1000px;margin:28px auto;padding:0 20px}h1{font-size:26px;margin:0}h2{font-size:18px;margin:30px 0 6px;border-bottom:2px solid #111;padding-bottom:4px;break-after:avoid}h3{font-size:14px;margin:18px 0 4px;break-after:avoid}p{margin:4px 0 8px;max-width:80ch}table{border-collapse:collapse;width:100%}th{text-align:left;font-size:12px;color:#444;padding:4px 8px 4px 0;border-bottom:1px solid #111;vertical-align:bottom}td{padding:5px 8px 5px 0;border-bottom:1px solid #ddd;vertical-align:top;font-variant-numeric:tabular-nums}tr{break-inside:avoid}thead{display:table-header-group}small{color:#555}.bx{display:inline-block;width:14px;height:14px;border:1.5px solid #111;border-radius:2px;vertical-align:-2px}.ln{display:inline-block;border-bottom:1px solid #555;height:16px;vertical-align:baseline}.who{display:grid;grid-template-columns:1fr 1fr;gap:10px 28px;margin:14px 0}.who div{display:flex;gap:8px;align-items:flex-end}.who .ln{flex:1}.stop{border:2px solid #b3140f;padding:8px 12px;margin:12px 0;break-inside:avoid}.stop b{color:#b3140f}.nw{white-space:nowrap}.sw{display:inline-block;width:11px;height:11px;border:1px solid #777;margin-right:5px;vertical-align:-1px}.weak{color:#8a4b00}img{width:100%;margin:12px 0}ol,ul{margin:4px 0 8px;padding-left:20px}@media print{body{margin:0;max-width:none;padding:0}h2.pg{break-before:page}}@page{margin:14mm}`;

export function buildSheet(pr: Project, plan: Plan | null, shot: string | null, now = new Date()): string {
  const L = landings(pr), src = [...new Set(L.filter(l => l.how === 'screw' || l.how === 'push').map(l => l.j.src))], byRef = new Map(L.map(l => [l.ref, l])), doors = pr.devs.filter(d => d.zone === 'door'), sup = supplyAt(pr), name = (id: string) => { const d = pr.devs.find(x => x.id === id); return d ? `${h(id)}${d.desc ? ` <small>${h(d.desc)}</small>` : ''}` : 'Box'; };
  const end = (t: string) => { const l = byRef.get(t)!; return l.how === 'lead' ? `<b>${h(t)}</b><br><small>Factory lead</small>` : l.how === 'screw' || l.how === 'push' ? `<b>${h(t)}</b><br><small>${strip(l.j.strip)}${l.j.ferrule === 'must' ? ', ferrule' : l.j.ferrule === 'no' ? ', no ferrule' : ''}</small>` : `<b>${h(t)}</b><br><small>${l.how === 'site' ? 'Supply terminal' : l.how === 'stud' ? 'Ring lug' : 'See the part'}</small>`; };
  const F = review(pr, lengthFn(pr)).findings, errs = F.filter(f => f.sev === 'error'), warns = F.filter(f => f.sev === 'warn'), listed = (x: typeof F) => `<ul>${x.map(f => `<li><b>${h(f.title)}.</b> ${h(f.fix)}</li>`).join('')}</ul>`;
  const more = plan && !plan.stuck ? addWords(plan, readingsOf(pr)) : null;
  const no = new Map((plan?.readings ?? []).map(r => [r.id, r.no])), C = cuts(pr), weak = L.filter(l => l.how === 'screw' && l.j.maker !== 'both').length;
  const groups = pr.devs.map(d => ({ d, p: getPart(d.part) as PartDef, l: L.filter(l => l.dev === d.id) })).filter(g => g.l.length);
  const stud = L.filter(l => l.how === 'stud'), reads = (s: Stage) => (plan?.readings ?? []).filter(r => r.stage === s), start = startWords(pr);
  const readTable = (s: Stage) => (reads(s).length ? `<h3>${h(STAGES[s][0])}</h3><p>${h(STAGES[s][1])}</p>${s === 'run' && start.length ? `<ol>${start.map(x => `<li>${h(x)}</li>`).join('')}</ol>` : ''}${table(['No.', 'What to read', 'Model says', 'You read'], reads(s).map(r => [r.no, `${h(r.what)}<br><small>${h(r.how)}</small>`, `${fmt(r.want, r.kind)} ${UNIT[r.kind]}`, read(UNIT[r.kind])]))}` : '');
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${h(pr.name)}: build sheet</title><style>${CSS}</style></head><body>
<h1>${h(pr.name)}: build sheet</h1><p>${h(pr.desc)}</p><p><small>Printed ${h(now.toLocaleString())} from the drawing. ${pr.supply.vll} V ${pr.supply.phases === 3 ? 'three-phase' : `line to line, ${sup.volts.toFixed(0)} V to neutral`}, ${pr.supply.hz} Hz.</small></p>
<div class="who">${['Panel serial number', 'Date started', 'Built by', 'Checked by (somebody else)', 'Torque driver, and when it was last checked', 'Meter, and when it was last checked'].map(x => `<div>${x} ${blank()}</div>`).join('')}</div>
<p><b>This sheet comes from a simulation.</b> The sheet that comes with each part wins wherever the two disagree. It does not replace inspection, your local code, a risk assessment, or your lockout procedure.</p>${errs.length ? `<div class="stop"><b>Do not build from this yet. The design check found ${errs.length} ${errs.length === 1 ? 'fault' : 'faults'}.</b> Fix them in the design, then print a new sheet.${listed(errs)}</div>` : ''}${warns.length ? `<p><b>The design check also has ${warns.length} ${warns.length === 1 ? 'warning' : 'warnings'}.</b> Settle each one, or write down why it can stand.</p>${listed(warns)}` : ''}${F.some(f => f.sev !== 'info') ? '' : '<p>The design check found no faults and no warnings when this was printed.</p>'}${shot ? `<img alt="The panel as drawn" src="${shot}">` : ''}
<h2>1. Cut and strip</h2><p>Lengths follow the route through the duct, with ${SLACK * 100} % slack and ${TAIL} mm at each end${pr.fit?.wire ? `, times ${pr.fit.wire.toFixed(2)} as measured on ${h(pr.fit.from)}` : ''}. Cut the first of each kind, lay it in, and look before you cut the rest. <b>Rows marked "To fit" have no length on purpose.</b> Lay the wire in the duct, leave the slack you like, cut it, then write down what you cut. If the sheet told you the length, your reading could only agree with it.</p>
${table(['Wire', 'Size and colour', 'From, and strip', 'To, and strip', 'Cut to', 'You cut', 'Landed', 'Rings out'], C.map(w => [`<b>${h(w.id)}</b>`, `<i class="sw" style="background:${COLORS[w.color]?.hex ?? '#fff'}"></i>${w.awg} AWG ${h(COLORS[w.color]?.name ?? w.color)}`, end(w.a), end(w.b), w.mm === null ? '<small>Measure on site</small>' : no.has(`len:${w.id}`) ? 'To fit' : mm(w.mm), no.has(`len:${w.id}`) ? `<span class="nw">${no.get(`len:${w.id}`)} ${read('mm', 56)}</span>` : '', box, box]))}
<h2 class="pg">2. Every screw</h2><p>${L.filter(l => l.how === 'screw').length} screws${L.some(l => l.how === 'push') ? ` and ${L.filter(l => l.how === 'push').length} spring terminals` : ''} have a wire on them. Tighten to the figure, tug the wire, then initial.${weak ? ` <span class="weak">Rows marked "Usual" or "torque only" are not wholly the maker's figures.</span> For those, write the figure from the part's own sheet before you start.` : ''} Numbers in brackets point to the sources at the end.</p>
${groups.map(g => { const own = g.l.filter(l => l.how === 'screw' || l.how === 'push'), other = g.l.find(l => NO_FIGURE[l.how]), notes = [...new Set(own.map(l => l.j.note).filter(Boolean))]; return `<h3>${name(g.d.id)} <small>${h(fullName(g.p))}</small></h3>${other ? `<p><small>${NO_FIGURE[other.how]}</small> ${g.l.map(l => `${h(l.ref.split(':')[1])} ${box}`).join(' &nbsp; ')}</p>` : ''}${g.l.some(l => l.how === 'lead') ? `<p><small>Its lead is fitted at the factory. Nothing to tighten at this end.</small></p>` : ''}${notes.map(n => `<p><small>${h(n)}</small></p>`).join('')}${own.length ? table(['Terminal', 'Wires', 'Strip', 'Ferrule', 'Tighten to', 'Figures from', 'Your driver', 'Tug', 'Initials'], own.map(l => [`<b>${h(l.ref.split(':')[1])}</b>`, l.wires.map(h).join(', '), strip(l.j.strip), FER[l.j.ferrule], l.how === 'push' ? 'Spring, no screw' : turn(l.j.nm), `<span class="${l.j.maker === 'both' ? '' : 'weak'}">${FROM[l.j.maker]}</span> [${src.indexOf(l.j.src) + 1}]`, l.how === 'push' ? '' : `${blank(54)}`, box, blank(40)])) : ''}`; }).join('')}
${stud.length ? `<h3>Box</h3><p><small>${NO_FIGURE.stud}</small> ${stud.map(l => `${h(l.ref)}: ${l.wires.map(h).join(', ')} ${box}`).join(' &nbsp; ')}</p>` : ''}
${doors.length ? `<h3>Door parts, mounting screws</h3><p><small>These hold the part to the door, and take less than it feels: no more than ${torqueText(NM.operator)}. Each needs a 22.5 mm hole.</small></p>${table(['Part', 'Label on the door', 'No more than', 'Your driver', 'Initials'], doors.map(d => [`<b>${h(d.id)}</b> <small>${h(getPart(d.part).mpn)}</small>`, h(d.desc), torqueText(NM.operator), blank(54), blank(40)]))}` : ''}
${settings(pr).length ? `<h2>3. Set and fit</h2>${table(['Part', 'What it is', 'Set or fit', 'Done'], settings(pr).map(s => [`<b>${h(s.id)}</b>`, h(s.what), h(s.set), box]))}` : ''}
<h2 class="pg">4. Before power</h2><div class="stop"><b>Power off, locked out, and proved dead.</b> Try the meter on something you know is live, then on the panel, then on the live thing again.</div>
${table(['Check', 'Expect', 'You read', 'Initials'], [
    ['Box, door and back plate to the incoming ground', 'Close to zero. Hold the leads together first and take that off. Ask what limit your standard sets', read('Ω'), blank(40)],
    ...pr.devs.filter(d => d.zone !== 'field' && getPart(d.part).terms.some(t => t.id === 'PE') && byRef.has(`${d.id}:PE`)).map(d => [`${name(d.id)} ground terminal to the incoming ground`, 'The same', read('Ω'), blank(40)]),
    ...pr.devs.filter(d => getPart(d.part).model === 'psu').map(d => [`${name(d.id)}: + to -, fuses in`, 'Climbs as the supply charges from the meter. A steady reading near zero is a short', read('Ω'), blank(40)]),
    [`${h(sup.a)} to ground, breakers and main switch on`, 'Open, or very high', read('Ω'), blank(40)], [`${h(sup.a)} to ${h(sup.b)}, breakers and main switch on`, 'Not near zero. Motors, heaters and supplies all show something here', read('Ω'), blank(40)],
    ['Every wire in part 1 rings out, and nothing else is joined to it', 'All ticked', box, blank(40)], ['No loose strands, offcuts, filings or tools in the box', 'Clean', box, blank(40)],
  ])}
${readTable('off')}
<h2 class="pg">5. Readings with power on</h2><div class="stop"><b>Stop here unless you are qualified to work on this voltage.</b> This part is done live, by a qualified person, with the protection your site asks for. Put covers back wherever a reading does not need them off.</div>
${plan ? `<p>Type these into the Build and measure tab afterwards, under the same numbers. The model is run again for the supply and the room you had, so write those down as well.</p>${table(['The day', 'You read'], [[`Supply, ${h(sup.a)} to ${h(sup.b)}. The drawing says ${sup.volts.toFixed(0)} V`, read('V')], ['Room, away from the panel', read('°C')], ['Hours powered, door shut, before the last reading', read('h')], ['Heat added on purpose, if any: volts times amps into the heater, once it is warm', read('W')]])}${plan.stuck ? `<p><b>${h(plan.stuck)}</b></p>` : ''}${(['rest', 'run', 'soak'] as Stage[]).map(readTable).join('')}${more ? `<p><b>Add heat, or this last one will not tell you much.</b> ${h(more)}</p>` : ''}` : ''}
${handTests(pr).length ? `<h2>6. Does it do its job</h2><p>The dry-run tests that can be repeated by hand. Tests that inject a fault are left out: plan those with somebody who knows the machine.</p>${handTests(pr).map(t => `<h3>${h(t.name)}</h3>${table(['Do', 'Should see', 'Pass', 'Fail'], pairs(pr, t.steps).map(([d, s]) => [d.map(h).join('<br>') || '<small>Nothing more</small>', h(s), box, box]))}`).join('')}` : ''}
<h2>Signed</h2><div class="who">${['Built by', 'Date', 'Checked by (somebody else)', 'Date', 'Powered up by', 'Date'].map(x => `<div>${x} ${blank()}</div>`).join('')}</div>
<h2>Where the figures come from</h2><ol>${src.map(s => `<li>${h(s)}</li>`).join('')}</ol><p><small>"Usual for the size" means no maker's figure was found for that part. It is a starting point, not a specification.</small></p></body></html>`;
}
/** Splits a test into what to do and what should then be seen. */
function pairs(pr: Project, steps: Step[]): [string[], string][] {
  const out: [string[], string][] = []; let d: string[] = [];
  steps.forEach((s, i) => { if (s.op === 'check' || s.op === 'until' || s.op === 'hold') { out.push([d, `${s.note ?? s.e}${s.op === 'until' ? ` (within ${s.s} s)` : s.op === 'hold' ? ` (for ${s.s} s)` : ''}`]); d = []; } else { const w = doing(pr, steps, i); if (w) d.push(w); } });
  return out;
}
/** Digits to match the kind of instrument, so the model does not look finer than it is. */
export const fmt = (x: number, k: keyof typeof UNIT) => (k === 'mm' ? x.toFixed(0) : k === 'c' ? x.toFixed(1) : k === 'v' ? (Math.abs(x) < 100 ? x.toFixed(1) : x.toFixed(0)) : k === 'ohm' ? (x < 100 ? x.toFixed(1) : x.toFixed(0)) : x < 1 ? x.toFixed(3) : x.toFixed(2));

import type { PartDef, Project } from '../types';
import { getPart } from '../catalog';
import { review } from '../engine/review';
import { lengthFn } from '../scene/geometry';
import { engineer, type Engineered, TooBig } from './engineer';
import { type Need, problems, SUPPLY } from './need';
import { bench, type BoxOption, chooseBox, type Placed } from './place';
import { type Program, program, tests } from './program';

export type { Need } from './need';
export interface Design { project: Project; eng: Engineered; prog: Program; boxes: BoxOption[]; box: string; bestBox: string; placed: Placed; tEnc: number; watts: number; notes: string[] }
export type DesignResult = { ok: true; design: Design } | { ok: false; problems: string[]; boxes?: BoxOption[] };

/** Heat released in the box with every load fully on. The design review works the same figure out from simulation. */
export function heat(E: Engineered): number {
  let w = 0; const amps = new Map(E.units.heaters.map(h => [h.ssr, h.amps]));
  // Power contacts and breaker poles warm up with the square of the current, on every pole that carries it.
  const through = (ks: string[], cb: string | undefined, a: number, poles: number) => { w += ks.length * poles * a * a * 0.01; const p = cb && getPart(cb).p; if (p) w += poles * a * a * (p.r ?? 0.12 / p.amps); };
  const cbOf = (dev: string) => E.picks.find(p => p.key === `cb:${dev}`)?.part;
  for (const h of E.units.heaters) { const cb = cbOf(h.dev); through(h.ks, cb, h.amps, cb?.endsWith('2p') ? 2 : 1); }
  for (const m of E.units.motors) through(m.ks, cbOf(m.dev), m.flc, 3);
  for (const d of E.devs) {
    if (d.zone !== 'panel' && !d.parent) continue;
    const p = getPart(d.part), q: Record<string, any> = { ...p.p, ...d.props };
    if (p.model === 'psu') { const all = q.vout * q.iout * (1 / q.eff - 1), idle = Math.min(q.idleW ?? 1.5, 0.4 * all); w += idle + (all - idle) * (E.dc.amps / q.iout); }
    else if (p.model === 'ssrac') w += q.vf * (amps.get(d.id) ?? 0);
    else if (p.model === 'relay') w += q.coilW;
    else if (p.model === 'safety') w += q.coilW;
    else if (p.model === 'ctrl') w += q.wattsIn;
    else if (p.model === 'load') w += q.wattsIn;
    else if (p.model === 'io') w += q.idleW ?? 0.5;
    else if (p.model === 'ocpd' && q.fuse) w += 0.3;
    else if (p.model === 'overload') w += 5.1; // 1.7 VA on each of three poles at the setting
  }
  return w * 1.05;
}

export function design(n: Need): DesignResult {
  const bad = problems(n); if (bad.length) return { ok: false, problems: bad };
  try {
    // The parts depend on how hot the box gets, and that depends on the parts, so go round until it settles.
    let t = n.ambient + 6;
    for (let pass = 0; pass < 8; pass++) {
      const E = engineer(n, t), watts = heat(E); let tMax = 999, by = '';
      for (const d of E.devs) { const p: PartDef = getPart(d.part); if ((d.zone === 'panel' || d.parent) && p.tMax && p.tMax < tMax) { tMax = p.tMax; by = `${d.id} (${p.mpn.split(' ')[0]})`; } }
      const c = chooseBox(E.devs, watts, n.ambient, n.spareRoom, tMax, by, n.over.box, n.fit?.k);
      if (!('best' in c)) {
        const hot = c.list.every(b => !b.ok && !b.why.startsWith('Needs') && !b.why.startsWith('The controller')) || c.list.at(-1)!.why.startsWith('Too hot');
        return { ok: false, boxes: c.list, problems: [hot ? `No sealed box here sheds ${watts.toFixed(0)} W at ${n.ambient} °C ambient. Use a cooler room, a fan or air conditioner, or mount the heat sinks outside. None of those is modelled here.` : 'The parts do not fit the largest box here with the spare room you asked for. Ask for less spare room, or split the job into two panels.'] };
      }
      const tEnc = n.ambient + watts / ((n.fit?.k ?? getPart(c.use).p.k) * getPart(c.use).p.area);
      if (tEnc > t + 0.5 && pass < 7) { t = Math.ceil(tEnc + 0.5); continue; }
      return { ok: true, design: finish(n, E, c, tEnc, watts) };
    }
  } catch (e) { if (e instanceof TooBig || /^No /.test((e as Error).message)) return { ok: false, problems: [(e as Error).message] }; throw e; }
  return { ok: false, problems: ['The box temperature never settled. Try a lower ambient.'] };
}

function finish(n: Need, E: Engineered, c: { list: BoxOption[]; best: string; use: string; placed: Placed }, tEnc: number, watts: number): Design {
  const S = SUPPLY[n.supply], prog = program(n, E), t = tests(E, prog.tags), spots = bench(E.devs);
  const devs = E.devs.map(d => { const q = c.placed.pos.get(d.id) ?? spots.get(d.id); return q ? { ...d, ...q } : d; });
  const notes = [...E.notes];
  notes.push(`Ask for a ${E.feeder.amps} A breaker on the building feeder. The disconnect and the ${E.feeder.awg} AWG incoming wires rely on it.`);
  if (E.units.motors.length + E.units.heaters.length && !n.dual) notes.push('Each motor and heater has one contactor. If that contactor welds, the stop button no longer cuts that load; the reset loop only catches it afterwards. Where the risk assessment asks for more, turn on "Two contactors in series".');
  if (E.units.heaters.length) notes.push('A breaker is too slow to save a solid state relay from a shorted heater. Add semiconductor fuses if a dead relay would cost you a shift.');
  if (E.units.temps.some(u => (u.i as any).sensor === 'tc') || E.units.heaters.some(h => h.i.sensor === 'tc')) notes.push('Run thermocouple extension wire of the matching type all the way to the module.');
  if (E.io.kind === 'click' && E.io.mods.some(m => m.part === 'c0-04thm')) notes.push('Jumper every unused thermocouple channel to COM on the CLICK module, as its manual says.');
  const count = (a: unknown[], s: string) => (a.length ? `${a.length} ${s}${a.length > 1 ? 's' : ''}` : ''), U = E.units;
  const project: Project = {
    v: 1, name: n.name || 'New panel', desc: `Designed from a brief: ${[count(U.motors, 'motor'), count(U.heaters, 'heater zone'), count(U.valves, 'valve'), count([...U.prox, ...U.switches], 'switch input'), count([...U.xmtrs, ...U.temps], 'analog reading'), count(U.loads, '24 V device')].filter(Boolean).join(', ')} on ${S.label}.`,
    enclosure: { part: c.use, rails: c.placed.rails.map(r => +r.toFixed(1)), ducts: c.placed.ducts.map(r => +r.toFixed(1)) }, supply: { vll: S.vll, hz: 60, isc: n.isc, phases: S.phases }, ambient: n.ambient,
    devs, wires: E.wires, procs: E.procs, ladder: prog.ladder, diagrams: prog.diagrams, tests: t.tests, ...(t.safety ? { safety: t.safety } : {}), need: structuredClone(n), ...(n.fit ? { fit: { ...n.fit } } : {}),
  };
  return { project, eng: E, prog, boxes: c.list, box: c.use, bestBox: c.best, placed: c.placed, tEnc, watts, notes };
}
export const reviewDesign = (d: Design) => review(d.project, lengthFn(d.project));

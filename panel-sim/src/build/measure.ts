import type { Fit, Measured, PartDef, Project, Wire } from '../types';
import { getPart } from '../catalog';
import { Circuit } from '../engine/circuit';
import { newSim, StepRunner } from '../engine/runner';
import { nominalAmps, review, supplyTerms } from '../engine/review';
import { lengthFn, SLACK, TAIL } from '../scene/geometry';
import { isField } from '../design/order';

/**
 * What to measure on the real panel, what the model says each reading should be, and what a gap between
 * the two points to. The build sheet and the Measure tab both print from the same plan, so M4 on paper is M4 on screen.
 */
export type Kind = 'mm' | 'ohm' | 'v' | 'a' | 'c';
export type Stage = 'cut' | 'off' | 'rest' | 'run' | 'soak';
export const UNIT: Record<Kind, string> = { mm: 'mm', ohm: 'Ω', v: 'V', a: 'A', c: '°C' };
export const STAGES: Record<Stage, [title: string, when: string]> = {
  cut: ['While you cut the wire', 'Power off. Lay each of these in the duct, leave the slack you like and cut it to fit, not to a printed length. Then lay it straight against a tape before you strip it.'],
  off: ['Before power', 'Power off and locked out, parts cold. Lift one wire off the part first, so nothing else is in the path.'],
  rest: ['Powered, nothing started', 'Live work, for a qualified person. Wait until the controller has started, and start nothing.'],
  run: ['Running', 'Live work, for a qualified person. Read these in the first minute after starting, while everything is full on.'],
  soak: ['After it has warmed through', 'Door shut the whole time, with the probe hanging in the air near the top of the box and touching nothing.'],
};
/** What each instrument is usually good to, and the gap worth flagging. Both are starting figures to be replaced. */
export const KINDS: Record<Kind, { tool: string; acc: number; pct: boolean; flag: number; of: string }> = {
  mm: { tool: 'Tape', acc: 2, pct: false, flag: 15, of: 'length' }, ohm: { tool: 'Meter on ohms', acc: 1, pct: true, flag: 10, of: 'resistance' }, v: { tool: 'Meter on volts', acc: 1, pct: true, flag: 5, of: 'voltage' },
  a: { tool: 'Meter or clamp on amps', acc: 3, pct: true, flag: 15, of: 'current' }, c: { tool: 'Thermometer, one reading against the next', acc: 0.5, pct: false, flag: 20, of: 'rise above the room' },
};
export interface So { text: string; bad?: boolean }
export interface Reading {
  id: string; no: string; stage: Stage; kind: Kind; what: string; how: string; at: string[]; want: number;
  /** What the prediction leans on. */ rests: string;
  /** Where to look first when the reading comes out under or over. */ low: string[]; high: string[];
  /** What this reading changes, if anything. */ so?: (x: number) => So | null;
}
export interface Heat { watts: number; extra: number; k: number; area: number; cap: number; room: number; hours: number; rise: number; /** Hours until it has all but settled. */ settle: number; limit: number; by: string; /** The design check's own case: hottest room, everything on. */ worst: { room: number; watts: number } }
export interface Plan { readings: Reading[]; heat: Heat; /** Set when the machine never reached its running state. */ stuck: string | null; runs: boolean; wire: { n: number; mm: number } }

/* ---------------------------------------------------------------- the day */
/** The conditions on the day. They are inputs, not predictions: the model is run under them. */
export interface Day { volts: number; room: number; hours: number; extra: number }
export const num = (s: string | undefined): number => { const t = (s ?? '').trim().replace(',', '.'); return /^[+-]?(\d+\.?\d*|\.\d+)$/.test(t) ? +t : NaN; };
/** The supply reading that sets the scale: line to line on three phases, line to neutral on one. */
export const supplyAt = (pr: Project) => { const id = pr.devs.find(d => d.part === 'mains')?.id ?? '', three = pr.supply.phases === 3; return { a: `${id}:L1`, b: `${id}:${three ? 'L2' : 'N'}`, volts: three ? pr.supply.vll : pr.supply.vll / Math.sqrt(3) }; };
/** Past this a reading is another supply, not a high or low day on this one: 240 V is not a strong 208. */
const FAR = 0.12;
export const readingsOf = (pr: Project): Measured => { const m = pr.measured; return m && typeof m.vals === 'object' && m.vals ? m : { vals: {} }; };
export function dayOf(pr: Project): Day {
  const v = readingsOf(pr).vals, or = (k: string, d: number, lo: number, hi: number) => { const x = num(v[k]); return x >= lo && x <= hi ? x : d; }, s = supplyAt(pr).volts, e = getPart(pr.enclosure.part).p;
  return { volts: or('supply', s, s * (1 - FAR), s * (1 + FAR)), room: or('room', pr.ambient, -20, 60), hours: or('hours', settleHours({ k: asPredicted(pr).fit?.k ?? e.k, area: e.area, cap: e.heatCap }), 0.1, 72), extra: or('extra', 0, 0, 2000) };
}
/** Something is off with a condition itself, before any prediction is made from it. */
export function dayWarn(pr: Project): string | null {
  const v = readingsOf(pr).vals, s = supplyAt(pr).volts, x = num(v.supply), r = num(v.room), h = num(v.hours), e = num(v.extra);
  if (Math.abs(x - s) > s * FAR) return `${x} V is not the ${s.toFixed(0)} V this panel was drawn for. Stop and find out which supply this is before you go on. The predictions below still use ${s.toFixed(0)} V.`;
  if (r > 60 || r < -20) return `A room at ${r} °C is outside what this page covers. The predictions still use ${pr.ambient} °C.`;
  if (h < 0.1 || h > 72) return 'Give the hours it ran as a number from 0.1 to 72. The predictions still use the usual wait.';
  if (e < 0 || e > 2000) return 'Give the added heat as a number from 0 to 2000 W. The predictions still use none.';
  return null;
}
/** The design as it was predicted: with whatever corrections were in force before these readings changed them. */
export const asPredicted = (pr: Project): Project => { const m = readingsOf(pr); return m.base === undefined ? pr : { ...pr, fit: m.base ?? undefined }; };
const shape = (pr: Project) => [pr.enclosure, pr.supply, pr.devs.map(d => ({ ...d, desc: 0 })), pr.wires, pr.procs, pr.ladder, pr.diagrams, pr.safety ?? 0];
const hash = (s: string) => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h.toString(36); };
/** Names the design the readings belong to, so a later change to it does not pass unnoticed. */
export const stamp = (pr: Project) => hash(JSON.stringify(shape(pr)));
export const planKey = (pr: Project) => hash(JSON.stringify([shape(pr), pr.ambient, asPredicted(pr).fit ?? 0, dayOf(pr)]));

/* ---------------------------------------------------------------- heat */
type Warm = Pick<Heat, 'watts' | 'extra' | 'k' | 'area' | 'cap' | 'hours'>;
/** Hours until the box is within about 3 % of where it will settle, to the half hour above. */
const settleHours = (h: Pick<Heat, 'k' | 'area' | 'cap'>) => Math.max(1, Math.ceil((3.5 * h.cap) / (h.k * h.area) / 1800) / 2);
/** Warming from room temperature, for a box that loses heat through its skin. */
export const riseAt = (h: Warm, k = h.k) => ((h.watts + h.extra) / (k * h.area)) * (1 - Math.exp((-h.hours * 3600 * k * h.area) / h.cap));
/** The cooling figure that would give this rise, or null if no figure could: the heat put in by then would not be enough. */
export function coolingFor(h: Warm, rise: number): number | null {
  if (!(rise > 0) || !(h.watts + h.extra > 0) || rise >= riseAt(h, 1e-3)) return null;
  let lo = 1e-3, hi = 1e3; if (rise <= riseAt(h, hi)) return null;
  for (let i = 0; i < 80; i++) { const m = Math.sqrt(lo * hi); riseAt(h, m) > rise ? (lo = m) : (hi = m); }
  return Math.sqrt(lo * hi);
}

/* ---------------------------------------------------------------- the plan */
const A = (x: number) => (x < 0.0995 ? `${(x * 1000).toFixed(0)} mA` : `${x.toFixed(2)} A`);
const PROVE: Record<PartDef['prov'], string> = { datasheet: 'data sheet', search: 'web listing', typical: 'typical figure', site: 'your site' };
const list = (x: string[]) => (x.length < 2 ? x.join('') : `${x.slice(0, -1).join(', ')} and ${x.at(-1)}`);
const breathe = () => new Promise<void>(r => setTimeout(r));
const pick = <T,>(x: T[], n: number) => (x.length <= n ? x : Array.from({ length: n }, (_, i) => x[Math.round((i * (x.length - 1)) / (n - 1))]));

/** Wires whose length the drawing decides: both ends in the box or on its door, and no length typed over it. */
export const drawn = (pr: Project) => pr.wires.filter(w => w.len === undefined && !isField(pr, w.a) && !isField(pr, w.b));

export async function plan(p0: Project, stop: () => boolean = () => false): Promise<Plan | null> {
  const pr0 = asPredicted(p0), day = dayOf(pr0), pr: Project = { ...pr0, ambient: day.room }, len = lengthFn(pr), sup = supplyAt(pr), R: Omit<Reading, 'no'>[] = [];
  const C = new Circuit(pr, getPart), q = (id: string): Record<string, any> => { const x = C.parts.get(id)!; return { ...x.p.p, ...x.d.props }; }, name = (id: string) => { const d = C.parts.get(id)?.d; return d?.desc ? `${id}, ${d.desc}` : id; };
  let last = Date.now(); const air = async () => { if (Date.now() - last > 24) { await breathe(); last = Date.now(); } return stop(); };

  /* wire */
  const ws = drawn(pr).map(w => ({ w, mm: Math.round(len(w) * 1000) })).sort((a, b) => b.mm - a.mm), wire = { n: ws.length, mm: ws.reduce((s, x) => s + x.mm, 0) };
  for (const { w, mm } of pick(ws, 6)) R.push({
    id: `len:${w.id}`, stage: 'cut', kind: 'mm', what: `Length of ${w.id}, ${w.a} to ${w.b}`, how: '', at: [w.id], want: mm,
    rests: `The route drawn through the duct, plus ${SLACK * 100} % slack and ${TAIL} mm at each end`,
    low: ['It took a shorter way than the drawing, or was cut tight. A wire under tension works a screw loose.'], high: ['You leave more slack than the model does, or the wire went another way round.'],
  });

  /* parts that are plain resistors */
  const ohmic = pr.devs.flatMap(d => { const p = getPart(d.part), x = q(d.id); return p.model === 'heater' ? [{ d, p, v: x.volts, w: x.wattsIn, t: ['1', '2'] }] : p.model === 'valve' ? [{ d, p, v: x.coilV, w: x.coilW, t: ['1', '2'] }] : []; }).filter(x => x.v > 0 && x.w > 0);
  for (const { d, p, v, w, t } of pick(ohmic, 5)) R.push({
    id: `ohm:${d.id}`, stage: 'off', kind: 'ohm', what: `Resistance of ${name(d.id)}`, how: `Lift the wire off ${d.id}:${t[0]}, then measure across ${t.join(' and ')}.`, at: [d.id], want: (v * v) / w,
    rests: `${w} W at ${v} V (${PROVE[p.prov]})`, low: ['It will draw more current than planned. Check the breaker and whatever switches it.'], high: p.model === 'heater' ? ['It gives less heat than planned. One element of several may be open.'] : ['It pulls with less force than planned. Check it is the coil that was ordered.'],
    so: x => ({ text: `Makes ${((v * v) / x).toFixed(0)} W at ${v} V, against ${w} W in the design` }),
  });

  /* live */
  const sim = newSim(pr, len); sim.mains.scale = day.volts / sup.volts;
  const psus = C.of('psu'), prots = C.of('ocpd'), feed = pr.wires.filter(w => w.a === sup.a || w.b === sup.a);
  // A branch is what hangs on its live side. The return side is common to everything, so the walk stops there.
  const back = [...psus.map(x => `${x.d.id}:-`), ...['N', 'G'].map(t => sup.a.replace(/L1$/, t))], from = (t: string, past = false) => C.region([t], past, x => back.some(b => C.same(x, b))).terms;
  /** The parts on a branch that are drawing something now, largest first. */
  const loads = (terms: Set<string>, now: Seen['now']) => pr.devs.map(d => ({ d, p: getPart(d.part) })).filter(x => (supplyTerms[x.p.model] ?? (x.p.model === 'lamp' ? x.p.terms.map(t => t.id) : [])).some(t => terms.has(`${x.d.id}:${t}`))).map(x => ({ ...x, a: /^(prox|xmtr)$/.test(x.p.model) ? nominalAmps(x.p, q(x.d.id)) : /^(relay|ssrac|ssrdc)$/.test(x.p.model) ? (now.get(x.d.id)!.on ? nominalAmps(x.p, q(x.d.id)) : 0) : now.get(x.d.id)!.watts / 24 })).filter(x => x.a > 0.002).sort((a, b) => b.a - a.a);
  /** Mean over a second, and the highest tenth of a second, so a load that pulses does not hide. */
  const watch = async (secs: number) => {
    const get = [...psus.flatMap(({ d }) => [() => sim.models.get(d.id)!.state.volts as number, () => sim.models.get(d.id)!.state.amps as number]), ...prots.map(({ d }) => () => (sim.models.get(d.id) as any).poles[0].irms as number), () => feed.reduce((s, w) => s + (sim.wires.get(w.id)?.b.irms ?? 0), 0), () => sim.pEnc];
    const sum = get.map(() => 0), hi = get.map(() => 0), part = get.map(() => 0), n = Math.round(secs / sim.dt), bin = Math.round(0.1 / sim.dt);
    for (let i = 1; i <= n; i++) { sim.step(); get.forEach((g, k) => { const x = g(); sum[k] += x; part[k] += x; if (i % bin === 0) { hi[k] = Math.max(hi[k], part[k] / bin); part[k] = 0; } }); if (await air()) return null; }
    const mean = sum.map((s, k) => (hi[k] > (s / n) * 1.1 ? hi[k] : s / n)); let k = 0;
    return { psu: new Map(psus.map(({ d }) => [d.id, { v: mean[k++], a: mean[k++] }])), prot: new Map(prots.map(({ d }) => [d.id, mean[k++]])), mains: mean[k++], watts: sum[k] / n, now: new Map([...sim.models].map(([id, m]) => [id, { on: !!m.state.on, watts: m.watts }])) };
  };
  type Seen = NonNullable<Awaited<ReturnType<typeof watch>>>;
  const outs = (id: string, t: string) => pr.wires.filter(w => [w.a, w.b].some(x => x === `${id}:${t}` || x === `${id}:${t}2`)).map(w => w.id);
  const add = (st: 'rest' | 'run', s: Seen, full: boolean) => {
    for (const { d } of psus) {
      const x = s.psu.get(d.id)!, pp = q(d.id), out = outs(d.id, '+'), L = loads(from(`${d.id}:+`, true), s.now), soft = L.filter(l => l.p.prov !== 'datasheet').slice(0, 3);
      if (st === 'rest') R.push({
        id: `v:${d.id}`, stage: st, kind: 'v', what: `Output of ${name(d.id)}`, how: `DC volts, red on ${d.id}:+, black on ${d.id}:-.`, at: [d.id], want: x.v, rests: `The ${pp.vout} V printed on the supply`,
        low: ['If the supply has a trim screw, turn it while you watch the meter.', 'If its current is high as well, it may be at its limit.'], high: ['If the supply has a trim screw, turn it down while you watch the meter.'],
      });
      if (x.a > 0.005) R.push({
        id: `a:${d.id}:${st}`, stage: st, kind: 'a', what: `Current out of ${name(d.id)}`, how: `${out.length > 1 ? `Close a DC clamp round ${list(out)} together` : `Close a DC clamp round ${out[0] ?? 'the + wire'}`}${x.a < 0.5 ? '. This is a small current for a clamp: zero it first, or power down and put the meter in series' : ''}.`, at: [d.id, ...out], want: x.a,
        rests: `What each part draws. The largest: ${L.slice(0, 3).map(l => `${l.d.id} ${A(l.a)} (${PROVE[l.p.prov]})`).join(', ') || 'none listed'}`,
        low: ['Makers usually print the most a part can draw, so a lower reading is the safe side.', 'Check that everything that should be on is on.'], high: [soft.length ? `Start with the parts whose figures did not come from a data sheet: ${list(soft.map(l => l.d.id))}.` : 'Look for a part that is wired but not on the drawing.', 'Then take one fuse out at a time and see which branch has the extra.'],
        so: a => ({ text: `Uses ${((a / pp.iout) * 100).toFixed(0)} % of the supply's ${pp.iout} A`, bad: a > 0.8 * pp.iout }),
      });
    }
    if (!full) return;
    const seen: number[] = [...s.psu.values()].map(x => x.a);
    for (const { d } of prots) {
      const a = s.prot.get(d.id)!, pp = q(d.id), out = outs(d.id, '2'), r = from(`${d.id}:2`), on = (model: string) => C.of(model).find(y => y.p.terms.some(t => t.id !== 'PE' && r.has(`${y.d.id}:${t.id}`)))?.d, motor = on('motor'), heat = on('heater'), sup1 = on('psu'), L = loads(r, s.now), dc = !!pp.fuse && !sup1 && !motor && !heat;
      if (a < 0.02 || seen.some(y => Math.abs(y - a) < 0.004 * a)) continue; seen.push(a);
      R.push({
        id: `a:${d.id}:${st}`, stage: st, kind: 'a', what: `Current through ${name(d.id)}`, how: pp.fuse && a < 0.5 ? `Power down, lift the fuse, bridge its holder with the meter on amps, and start again. Put the fuse back straight after: until then the branch has only the meter's own fuse.` : `Close the clamp round ${out[0] ?? `the wire on ${d.id}:2`}${(pp.poles ?? 1) > 1 ? ', the first pole' : ''}${a < 0.5 ? '. This is small for a clamp: loop the wire through it five times and divide by five' : ''}.`, at: [d.id, ...out], want: a,
        rests: motor ? `${motor.id} carrying ${((q(motor.id).load ?? 1) * 100).toFixed(0)} % of its full load, which is a guess until you know the machine` : heat ? `${heat.id} at ${q(heat.id).wattsIn} W and ${q(heat.id).volts} V, on today's supply` : sup1 ? `What ${sup1.id} gives out, at ${(q(sup1.id).eff * 100).toFixed(0)} % efficiency and a power factor of ${q(sup1.id).pf ?? 0.95}` : L.length ? `What each part draws: ${L.slice(0, 3).map(l => `${l.d.id} ${A(l.a)} (${PROVE[l.p.prov]})`).join(', ')}` : 'What hangs on this branch',
        low: motor ? ['The motor is carrying less than the model assumes. That is the safe side.'] : heat ? ['Compare with the resistance reading: same story means the heater, a different one means a weak joint or low supply.'] : sup1 ? ['The supply is lightly loaded or better than its sheet. That is the safe side.'] : ['A part on this branch is off, or draws less than its sheet says.'],
        high: motor ? ['The load is heavier than assumed. Read the full-load amps on the motor plate and set the overload to that, not to this reading.'] : heat ? ['Check the resistance of the heater, then the supply voltage.'] : sup1 ? ['Small supplies take their current in short peaks. Only a true-RMS meter reads that right.', 'Then compare the current out of the supply.'] : [`Something on this branch draws more than its figure${dc ? '. Take one load off at a time' : ''}.`],
        so: x => ({ text: `${((x / pp.amps) * 100).toFixed(0)} % of the ${pp.fuse ? 'fuse' : 'breaker'}'s ${pp.amps} A`, bad: x > 0.8 * pp.amps }),
      });
    }
    if (s.mains > 0.02 && feed.length && !seen.some(y => Math.abs(y - s.mains) < 0.004 * s.mains)) R.push({
      id: `a:mains:${st}`, stage: st, kind: 'a', what: 'Current taken from the building on L1', how: `Close an AC clamp round ${list(feed.map(w => w.id))}. Use a true-RMS one.`, at: feed.map(w => w.id), want: s.mains, rests: 'Everything on that line added up, with each supply\'s efficiency and power factor',
      low: ['Usually the 24 V side draws less than printed. Compare the current out of the supply.'], high: ['Small supplies take their current in short peaks. Only a true-RMS meter reads that right.', 'Then compare the branch readings to see which one has the extra.'],
    });
  };
  let stuck: string | null = null, watts = 0, holds = true; const go = pr.safety?.setup ?? pr.run;
  // At rest: long enough for the slowest controller to have started.
  for (let i = 0; i < 4000; i++) { sim.step(); if (i % 40 === 0 && await air()) return null; }
  const rest = await watch(1); if (!rest) return null; watts = rest.watts;
  const dark = psus.filter(({ d }) => !(rest.psu.get(d.id)!.v > 1)).map(x => x.d.id);
  if (dark.length) stuck = `${list(dark)} ${dark.length > 1 ? 'give' : 'gives'} no output in the simulator, so there is nothing to compare live readings with. Clear the design check first.`;
  else {
    add('rest', rest, !go);
    if (go) {
      const r = new StepRunner(sim, go); while (!r.done && sim.t < 90) { sim.step(); r.tick(); if (await air()) return null; }
      const bad = r.results.find(x => x.ok === false);
      if (bad || !r.done || (pr.safety && sim.eval(pr.safety.safe))) stuck = `The machine never reaches its running state in the simulator${bad?.msg ? ` (${bad.msg})` : ''}, so there is nothing to compare running readings with. Clear the design check first.`;
      else {
        for (let i = 0; i < 1500; i++) { sim.step(); if (i % 40 === 0 && await air()) return null; }
        const run = await watch(1); if (!run) return null; add('run', run, true); watts = run.watts;
        // Heaters go full on at first and then only hold. The box is warmed by the holding state, so run on until the heat inside stops changing.
        if (pr.procs.some(p => p.kind === 'thermal') && pr.devs.some(d => getPart(d.part).model === 'heater')) {
          sim.dt = 0.005; let was = 0, calm = 0, t = pr.procs.map(() => NaN); holds = false;
          for (let n = 0; n < 40 && calm < 2; n++) {
            let e = 0; for (let i = 0; i < 2000; i++) { sim.step(); e += sim.pEnc; if (i % 20 === 0 && await air()) return null; }
            const now = pr.procs.map(p => sim.procs.get(p.id)!.v), still = pr.procs.every((p, k) => p.kind !== 'thermal' || Math.abs(now[k] - t[k]) < 0.5);
            watts = e / 2000; calm = still && Math.abs(watts - was) < 0.01 * watts ? calm + 1 : 0; was = watts; t = now;
          }
          holds = calm >= 2;
        }
      }
    }
  }

  /* the box */
  const e = getPart(pr.enclosure.part).p, th = review(pr0, lengthFn(pr0)).thermal, h0 = { watts, extra: day.extra, k: pr.fit?.k ?? (e.k as number), area: e.area as number, cap: e.heatCap as number, hours: day.hours };
  const heat: Heat = { ...h0, room: day.room, rise: riseAt(h0), settle: settleHours(h0), limit: th.limit, by: th.limitedBy, worst: { room: pr0.ambient, watts: th.watts } };
  if (!stuck) R.push({
    id: 'box', stage: 'soak', kind: 'c', what: `Air inside the box after ${+day.hours.toFixed(1)} h ${go ? 'running' : 'powered'}`, how: 'Use the same thermometer for the room and the box, so an error it has cancels out.', at: [], want: day.room + heat.rise,
    rests: `${(watts + day.extra).toFixed(watts + day.extra < 10 ? 1 : 0)} W inside${holds ? '' : ', with the heaters still warming up when the model stopped looking'}, and ${+heat.k.toFixed(1)} W/m²K lost through ${heat.area.toFixed(2)} m² of skin (${pr.fit?.k ? `measured on ${pr.fit.from}` : 'the usual figure for painted steel in still air, back against a wall'})`,
    low: ['Air may be moving over the box, or it stands clear of the wall.', 'The door may have been opened, or it had not warmed through.'], high: ['Look at what is around the box: something warm nearby, sun on it, or no room for air to rise.', 'Check the probe is not close to a part that runs hot.'],
  });
  return { readings: R.map((r, i) => ({ ...r, no: `M${i + 1}` })), heat, stuck, runs: !!go, wire };
}

/* ---------------------------------------------------------------- comparing */
export type Verdict = 'ok' | 'off' | 'unsure';
export interface Judged { x: number; /** Reading less prediction. */ gap: number; /** How far the reading itself could be out. */ u: number; /** The gap worth flagging. */ lim: number; base: number; verdict: Verdict }
const accOf = (m: Measured, k: Kind) => { const x = m.acc?.[k]; return typeof x === 'number' && x >= 0 && x < 1000 ? x : KINDS[k].acc; };
const flagOf = (m: Measured, k: Kind) => { const x = m.flag?.[k]; return typeof x === 'number' && x > 0 && x < 1000 ? x : KINDS[k].flag; };
export const limits = (m: Measured, k: Kind) => ({ acc: accOf(m, k), flag: flagOf(m, k) });
/** Half of the last digit typed: a reading of 24.1 could have been anything from 24.05 to 24.15. */
const half = (s: string | undefined) => { const t = (s ?? '').trim().replace(',', '.'), i = t.indexOf('.'); return 0.5 * 10 ** (i < 0 ? 0 : -(t.length - i - 1)); };
const baseOf = (r: Reading, h: Heat) => (r.kind === 'c' ? h.rise : r.want);
const unsureBy = (m: Measured, r: Reading, x: number) => (r.kind === 'c' ? 2 * accOf(m, 'c') : KINDS[r.kind].pct ? (accOf(m, r.kind) / 100) * Math.abs(x) : accOf(m, r.kind));
/** The reading agrees or differs only if it would still do so with the instrument at the end of its range. In between, nobody can say. */
export function judge(r: Reading, p: Plan, m: Measured): Judged | null {
  const x = num(m.vals[r.id]); if (Number.isNaN(x) || (r.kind === 'c' && Number.isNaN(num(m.vals.room)))) return null;
  const base = baseOf(r, p.heat), gap = x - r.want, u = unsureBy(m, r, x) + half(m.vals[r.id]) + (r.kind === 'c' ? half(m.vals.room) : 0), lim = (flagOf(m, r.kind) / 100) * Math.abs(base), g = Math.abs(gap);
  return { x, gap, u, lim, base, verdict: g + u <= lim ? 'ok' : g - u > lim ? 'off' : 'unsure' };
}
/** True when the instrument is too coarse for this reading to agree, however close it lands. Worth knowing before the two-hour wait. */
export const blind = (r: Reading, p: Plan, m: Measured) => unsureBy(m, r, r.want) >= (flagOf(m, r.kind) / 100) * Math.abs(baseOf(r, p.heat));
/** Watts of known heat to add when the box test is blind, and the box temperature that would give. Enough that the thermometer takes up only half of the gap worth flagging, so a real difference shows. */
export function heatToAdd(p: Plan, m: Measured): { watts: number; box: number; ok: boolean } | null {
  const h = p.heat, u = 2 * accOf(m, 'c'), f = flagOf(m, 'c') / 100, need = (2 * (u + 0.1)) / f, per = riseAt({ ...h, watts: 1, extra: 0 }); if (h.rise > u / f) return null;
  const watts = Math.max(5, Math.ceil((need / per - h.watts) / 5) * 5), box = h.room + (h.watts + watts) * per; return { watts, box, ok: box < h.limit - 5 };
}
/** Why the box reading cannot settle anything as things stand, and what would let it. */
export function addWords(p: Plan, m: Measured): string | null {
  const x = heatToAdd(p, m), a = accOf(m, 'c'); if (!x) return null;
  const why = `The model expects the box to rise ${p.heat.rise.toFixed(1)} °C, and two readings good to ${a} °C each can be ${+(2 * a).toFixed(2)} °C out between them.`;
  return x.ok ? `${why} Put about ${x.watts} W of known heat in the box and the test can settle it. Use a panel heater made for the job, and count the watts as volts times amps once it is warm. The box would then sit near ${x.box.toFixed(0)} °C.` : `${why} Adding enough heat to settle it would take the box to ${x.box.toFixed(0)} °C, too near the ${p.heat.limit} °C limit of ${p.heat.by}. Use a finer thermometer instead.`;
}
/** What the box reading means for the worst day it was designed for. */
export function boxOnWorstDay(p: Plan, k: number): { t: number; limit: number; by: string; bad: boolean } { const h = p.heat, t = h.worst.room + h.worst.watts / (k * h.area); return { t, limit: h.limit, by: h.by, bad: t > h.limit - 5 }; }

/* ---------------------------------------------------------------- learning from it */
export interface WireFit { n: number; factor: number; lo: number; hi: number; /** Metres of panel wire in this design, as drawn and as corrected. */ was: number; now: number }
export interface BoxFit { k: number; was: number; /** The range the thermometer leaves open. Null where the readings set no limit. */ lo: number | null; hi: number | null }
/** Real length over drawn length, from at least three wires. */
export function wireFit(pr: Project, p: Plan, m: Measured): WireFit | null {
  const b = asPredicted(pr).fit?.wire ?? 1, got = p.readings.filter(r => r.kind === 'mm').flatMap(r => { const x = num(m.vals[r.id]); return x > 0 ? [{ x, want: r.want }] : []; }); if (got.length < 3) return null;
  const r = got.map(g => (g.x / g.want) * b), factor = (got.reduce((s, g) => s + g.x, 0) / got.reduce((s, g) => s + g.want, 0)) * b;
  return { n: got.length, factor, lo: Math.min(...r), hi: Math.max(...r), was: p.wire.mm / 1000, now: ((p.wire.mm / 1000) * factor) / b };
}
/** The cooling figure the box reading implies. A string says why there is none. */
export function boxFit(p: Plan, m: Measured): BoxFit | string | null {
  const r = p.readings.find(x => x.kind === 'c'), j = r && judge(r, p, m); if (!j) return null;
  const rise = j.x - p.heat.room; if (rise <= 0) return 'The box reads no warmer than the room, so there is nothing to work a cooling figure from. Check it was powered and the probe was inside.';
  if (rise <= j.u) return `The rise is ${rise.toFixed(1)} °C and the thermometer is only good to ${j.u.toFixed(1)} °C over two readings, so no cooling figure can be taken from it.`;
  const k = coolingFor(p.heat, rise); if (k === null) return 'The box warmed more than the heat inside could manage in that time, however badly it cooled. The heat is higher than the model thinks, or the probe was near something hot.';
  return { k, was: p.heat.k, lo: coolingFor(p.heat, rise + j.u), hi: coolingFor(p.heat, rise - j.u) };
}
/** Whether the heat figure behind a cooling correction has itself been checked. */
export function heatChecked(p: Plan, m: Measured): 'ok' | 'off' | 'none' {
  const j = p.readings.filter(r => /^a:/.test(r.id) && r.what.startsWith('Current out of')).map(r => judge(r, p, m)).filter(x => !!x); return !j.length ? 'none' : j.some(x => x!.verdict === 'off') ? 'off' : 'ok';
}
export const newFit = (pr: Project, f: { k?: number; wire?: number }): Fit => ({ ...(asPredicted(pr).fit ?? {}), ...f, from: pr.name });
export const wireOf = (pr: Project, id: string): Wire | undefined => pr.wires.find(w => w.id === id);

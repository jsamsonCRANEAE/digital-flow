import type { LabDev, LabProject } from './types';
import { eq } from './catalog';
import { ability, combine, est, plan, simulate, useOf, visits, type Est, type Out, type Result, type Size } from './flow';
import { distances, foot, hangs, keep, over, turn } from './floor';
import { fits } from './physics';

/* ------------------------------------------------------------- what would help */
export interface Idea { id: string; label: string; how: string; kind: 'free' | 'people' | 'buy' | 'spec' | 'limit'; make: (l: LabProject) => LabProject; still?: boolean }
export const KINDS: Record<Idea['kind'], string> = { free: 'Change how you work', people: 'Add people or hours', buy: 'Buy equipment', spec: 'Needs the test owner to agree', limit: 'Upper limit, not a plan' };
/** Every change worth trying on this lab, one at a time. */
export function ideas(lab: LabProject): Idea[] {
  const out: Idea[] = [], ed = (f: (l: LabProject) => void) => (l: LabProject) => { const c = structuredClone(l); f(c); return c; }, steps = lab.products.flatMap(p => p.route.map(s => ({ p, s }))), groups = [...new Set(steps.map(x => x.s.group))];
  const each = (l: LabProject, g: string, f: (s: LabProject['products'][0]['route'][0], p: LabProject['products'][0]) => void) => l.products.forEach(p => p.route.filter(s => s.group === g).forEach(s => f(s, p)));
  for (const g of groups) {
    const ms = lab.devs.filter(d => eq(d).group === g), ss = steps.filter(x => x.s.group === g); if (!ms.length) continue; const best = ms.find(d => ss.every(x => ability(d, x.s, x.p).ok)) ?? ms[0], hands = ss.reduce((a, x) => a + x.s.setup + x.s.handle + x.s.unload + x.s.change, 0);
    if (!['Receiving', 'Shipping'].includes(g)) out.push({ id: `add:${g}`, label: `One more ${g.toLowerCase()} station`, how: `Same as ${best.id}`, kind: 'buy', make: ed(l => { let id = `${best.id}+`; while (l.devs.some(d => d.id === id)) id += '+'; l.devs.push({ ...structuredClone(best), id, ghost: best.id }); }) });
    if (hands >= 4) out.push({ id: `smed:${g}`, label: `Halve hook-up time at ${g.toLowerCase()}`, how: 'Quick-connect harnesses, fixtures loaded off-line, cables staged beforehand', kind: 'free', make: ed(l => each(l, g, s => { s.setup /= 2; s.handle /= 2; s.unload /= 2; s.change /= 2; })) });
    if (ss.some(x => x.s.attend === 'shift' && x.s.kind !== 'manual')) out.push({ id: `night:${g}`, label: `Let ${g.toLowerCase()} runs continue with nobody there`, how: `Independent over-temperature cut-out, automatic data logging, a written unattended-run procedure${ms.some(d => eq(d).ch?.ln2) ? ', and for liquid nitrogen an oxygen monitor with an alarm outside the door and an automatic shut-off valve' : ''}`, kind: 'free', make: ed(l => each(l, g, s => { if (s.kind !== 'manual' && s.attend === 'shift') s.attend = 'none'; })) });
    if (ss.some(x => x.s.attend === 'full' && x.s.kind === 'fixed')) out.push({ id: `auto:${g}`, label: `Automate the ${g.toLowerCase()} run`, how: 'The technician hooks up, starts it and leaves; the rack logs and stops itself', kind: 'free', make: ed(l => each(l, g, s => { if (s.kind === 'fixed' && s.attend === 'full') s.attend = 'shift'; })) });
    const roomy = ss.filter(x => x.s.kind === 'thermal').map(x => ({ x, n: Math.max(0, ...ms.filter(d => ability(d, x.s, x.p).ok).map(d => fits(eq(d).ch!.vol, x.p.size))) })).filter(q => q.n > q.x.s.load);
    if (roomy.length) out.push({ id: `fill:${g}`, label: `Load ${g.toLowerCase()} as full as it will hold`, how: roomy.map(q => `${q.x.p.name}: ${q.n} instead of ${q.x.s.load}. Heavier loads ramp slower; that is included`).join('. '), kind: 'free', make: ed(l => roomy.forEach(q => { const s = l.products.find(p => p.id === q.x.p.id)!.route.find(s => s.id === q.x.s.id)!; s.load = q.n; })) });
    if (ss.some(x => x.s.wait > 0 && x.s.load > 1)) out.push({ id: `nowait:${g}`, label: `Start ${g.toLowerCase()} runs part full`, how: 'Do not hold units back to fill the load', kind: 'free', make: ed(l => each(l, g, s => { s.wait = 0; })) });
    if (ss.some(x => x.s.yield < 0.99)) out.push({ id: `yield:${g}`, label: `Halve failures at ${g.toLowerCase()}`, how: 'Find out first how many failures are the unit and how many are the cable, fixture or limit', kind: 'free', make: ed(l => each(l, g, s => { s.yield = 1 - (1 - s.yield) / 2; })) });
    if (ms.some(d => eq(d).mtbf) && ss.length) out.push({ id: `mtbf:${g}`, label: `Halve repair time at ${g.toLowerCase()}`, how: 'Spares on the shelf and a service agreement', kind: 'free', make: ed(l => l.devs.filter(d => eq(d).group === g).forEach(d => { d.props.mttr = (eq(d).mttr ?? 8) / 2; })) });
    if (ss.some(x => (x.s.thermal?.ramp ?? 0) > 0)) out.push({ id: `ramp:${g}`, label: `Ramp ${g.toLowerCase()} as fast as it can`, how: 'Changes the stress on the unit, so the test specification has to change', kind: 'spec', make: ed(l => each(l, g, s => { if (s.thermal) s.thermal.ramp = 0; })) });
    if (ss.some(x => (x.s.thermal?.cycles ?? 0) >= 4)) out.push({ id: `cyc:${g}`, label: `One quarter fewer cycles at ${g.toLowerCase()}`, how: 'Only if your failure records show the last cycles find nothing', kind: 'spec', make: ed(l => each(l, g, s => { if (s.thermal && s.thermal.cycles >= 4) s.thermal.cycles = Math.round(s.thermal.cycles * 0.75); })) });
  }
  if (steps.some(x => x.s.attend === 'none' && x.s.kind !== 'manual')) {
    if (lab.stay < 60) out.push({ id: 'stay', label: 'Never leave a machine half loaded overnight', how: 'People stay up to an hour late to finish loading, so the run goes on while they sleep. The overtime is counted in Results', kind: 'people', make: ed(l => { l.stay = 60; }) });
    if (lab.rule !== 'alone') out.push({ id: 'alone', label: 'Load machines that can run alone before anything else', how: 'A priority rule on the board: start the overnight run first, then go back to attended tests', kind: 'free', make: ed(l => { l.rule = 'alone'; }) });
  }
  if (lab.rule !== 'finish' && lab.products.some(p => p.route.filter(s => !s.rework).length > 1)) out.push({ id: 'finish', label: 'Finish units before starting new ones', how: 'Whoever comes free takes the unit closest to shipping, not the one that has waited longest', kind: 'free', make: ed(l => { l.rule = 'finish'; }) });
  for (const r of lab.staff) out.push({ id: `hire:${r.role}`, label: `One more ${r.role.toLowerCase()}`, how: 'Same shift', kind: 'people', make: ed(l => void l.staff.find(x => x.role === r.role)!.count++) });
  if (lab.shift.hours <= 12) out.push({ id: 'shift', label: 'Run a second shift', how: `The same number of people again, ${lab.shift.hours * 2} h a day`, kind: 'people', make: ed(l => { l.shift.hours = Math.min(24, l.shift.hours * 2); }) });
  if (lab.shift.days <= 5) out.push({ id: 'sat', label: 'Work one more day a week', how: 'Everyone, a normal shift', kind: 'people', make: ed(l => { l.shift.days++; }) });
  if (lab.products.some(p => p.arrCv > 0.1 || p.lot > 1)) out.push({ id: 'level', label: 'Release units one at a time, evenly', how: 'Production hands over a steady trickle instead of lots', kind: 'free', make: ed(l => l.products.forEach(p => { p.arrCv = 0; p.lot = 1; })) });
  out.push({ id: 'teleport', label: 'No walking at all', how: 'The most any new layout could ever gain you', kind: 'limit', still: true, make: l => structuredClone(l) });
  return out;
}
export interface Trial { idea: Idea; week: Est; lead: Est; wip: Est; r: Result }
let slice = 0;
/** Lets the page draw and react, but only after a stretch of work, so a slow display does not slow the study. */
export const pause = () => { const t = performance.now(); if (t - slice < 60) return; return new Promise<void>(r => setTimeout(() => { slice = performance.now(); r(); }, 0)); };
/** Tries each idea against the same arrivals, times and failures as today, so small effects are not drowned by luck. */
export async function tryIdeas(lab: LabProject, z: Size, on: (done: number, all: number, t: Trial[]) => void, stop: () => boolean, list = ideas(lab), near = distances(lab).dist): Promise<{ base: Result; trials: Trial[] }> {
  const run = async (l: LabProject, d: typeof near) => { const p = plan(l, d), o: Out[] = []; for (let k = 0; k < z.reps; k++) { o.push(simulate(p, { seed: k + 1, weeks: z.weeks, warm: z.warm })); await pause(); if (stop()) break; } return o; };
  const via = (l: LabProject): typeof near => { const g = new Map(l.devs.filter(d => d.ghost).map(d => [d.id, d.ghost!])), at = (s: string) => { while (g.has(s)) s = g.get(s)!; return s; }; return g.size ? (a, b) => near(at(a), at(b)) : near; };
  const base = await run(lab, via(lab)), trials: Trial[] = []; on(0, list.length, trials);
  for (const [i, idea] of list.entries()) { if (stop()) break; const l = idea.make(lab), o = await run(l, idea.still ? () => 0 : via(l)); if (o.length < z.reps) break; const diff = (f: (x: Out) => number) => est(o.map((x, k) => f(x) - f(base[k]))); trials.push({ idea, week: diff(x => x.week), lead: diff(x => x.lead), wip: diff(x => x.wip), r: combine(l, o) }); on(i + 1, list.length, [...trials]); }
  return { base: combine(lab, base), trials };
}
/** True when the difference is bigger than the luck in it. */
export const sure = (e: Est) => Number.isFinite(e.m) && Math.abs(e.m) > (e.ci || 0) && Math.abs(e.m) > 1e-6;
/** Best first: by output when the lab is behind, by lead time when it keeps up. */
export const rank = (t: Trial[], base: Result) => [...t].sort((a, b) => (base.keepsUp ? score(b.lead, -1) - score(a.lead, -1) : score(b.week, 1) - score(a.week, 1)));
const score = (e: Est, s: number) => (sure(e) ? e.m * s : 0);

/** What is closest to its limit: a kind of person or a kind of machine, and how much of its time is taken. */
export function tightest(l: LabProject, r: Result): { name: string; use: number; people: boolean } | null {
  const open = l.shift.hours * l.shift.days, by = new Map<string, number[]>(); for (const s of r.stations) if (s.runs > 0) by.set(s.group, [...(by.get(s.group) ?? []), useOf(l, s)]);
  const all = [...r.ops.filter(o => o.count > 0).map(o => ({ name: o.role, use: (o.hands + o.attend + o.walk) / open, people: true })), ...[...by].map(([name, u]) => ({ name, use: u.reduce((a, b) => a + b, 0) / u.length, people: false }))]; return all.sort((a, b) => b.use - a.use)[0] ?? null;
}
export interface Stage { trial: Trial | null; r: Result; tight: ReturnType<typeof tightest> }
const EFFORT: Idea['kind'][] = ['free', 'people', 'buy', 'spec', 'limit'];
/** Stacks changes: takes the best one, runs the lab with it, looks again. Between near-equals it takes the cheaper kind. Once the lab keeps up, only changes to how people work are tried. */
export async function roadmap(lab: LabProject, z: Size, kinds: Idea['kind'][], on: (s: Stage[], done: number, all: number) => void, stop: () => boolean, most = 5): Promise<Stage[]> {
  const near = distances(lab).dist, used = new Set<string>(), out: Stage[] = []; let l = lab;
  for (let k = 0; k <= most && !stop(); k++) {
    const ok = out[k]?.r.keepsUp, list = k === most ? [] : ideas(l).filter(i => !i.still && kinds.includes(i.kind) && (!ok || i.kind === 'free') && !used.has(i.id)), { base, trials } = await tryIdeas(l, z, (d, n) => on(out, d, n), stop, list, near); if (stop()) break; if (!k) out.push({ trial: null, r: base, tight: tightest(l, base) });
    const gain = (t: Trial) => (base.keepsUp ? (sure(t.lead) ? -t.lead.m / base.lead.m : 0) : sure(t.week) ? t.week.m / Math.max(1, base.demand) : 0), fit = trials.filter(t => !base.keepsUp || t.idea.kind === 'free'), top = Math.max(0, ...fit.map(gain)); if (top < (base.keepsUp ? 0.08 : 0.02)) break;
    const best = fit.filter(t => gain(t) >= 0.85 * top && gain(t) > 0).sort((a, b) => EFFORT.indexOf(a.idea.kind) - EFFORT.indexOf(b.idea.kind) || gain(b) - gain(a))[0]; l = best.idea.make(l); if (!/^(hire|add):/.test(best.idea.id)) used.add(best.idea.id); out.push({ trial: best, r: best.r, tight: tightest(l, best.r) }); on([...out], 0, 1);
  }
  return out;
}

/* --------------------------------------------------------- how much can it take */
export interface Load { x: number; demand: number; week: Est; lead: Est; wip: Est; keepsUp: boolean }
export async function loadCurve(lab: LabProject, z: Size, on: (p: Load[]) => void, stop: () => boolean, xs = [0.4, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.35, 1.5]): Promise<Load[]> {
  const near = distances(lab).dist, out: Load[] = [];
  for (const x of xs) { const l = structuredClone(lab); l.products.forEach(p => { p.demand *= x; }); const p = plan(l, near), o: Out[] = []; for (let k = 0; k < z.reps; k++) { o.push(simulate(p, { seed: k + 1, weeks: z.weeks, warm: z.warm })); await pause(); if (stop()) return out; } const r = combine(l, o); out.push({ x, demand: r.demand, week: r.week, lead: r.lead, wip: r.wip, keepsUp: r.keepsUp }); on([...out]); }
  return out;
}

/* ---------------------------------------------------------------- shorter walks */
/** Metres walked per released unit if every leg goes by the shortest open path. */
export function travelPer(lab: LabProject, dist: (a: string, b: string) => number) {
  let tot = 0, dem = 0; const src = lab.devs.find(d => eq(d).group === 'Receiving'), at = (g: string) => lab.devs.filter(d => !d.ghost && eq(d).group === g), mean = (a: LabDev[], b: LabDev[]) => { let s = 0, n = 0; for (const x of a) for (const y of b) { s += dist(x.id, y.id); n++; } return n ? s / n : 0; };
  for (const p of lab.products) { const v = visits(p), main = p.route.map((s, i) => ({ s, i })).filter(x => !x.s.rework), legs: [LabDev[], LabDev[], number, number][] = []; let prev = src ? [src] : at(main[0]?.s.group ?? ''); for (const { s, i } of main) { const here = at(s.group); legs.push([prev, here, 1, s.load]); const r = s.fail ? p.route.findIndex(q => q.id === s.fail) : -1; if (r >= 0) legs.push([here, at(p.route[r].group), 2 * (v[i] - 1), 1]); prev = here; } for (const [a, b, n, load] of legs) tot += (p.demand * n * 2 * Math.ceil(load / p.carry) * mean(a, b)) / load; dem += p.demand; }
  return dem ? tot / dem : 0;
}
/** Exchange two machines, keeping each one's back where the other's was. */
export function swap(lab: LabProject, a: string, b: string): LabProject { const l = structuredClone(lab), A = l.devs.find(d => d.id === a)!, B = l.devs.find(d => d.id === b)!, back = (d: LabDev) => { const [x, y] = turn(d.rot, 0, -eq(d).size[1] / 2); return [d.x + x, d.y + y]; }, pa = back(A), pb = back(B), ra = A.rot, rb = B.rot; for (const [d, p, r] of [[A, pb, rb], [B, pa, ra]] as const) { const [x, y] = turn(r, 0, eq(d).size[1] / 2); d.x = p[0] + x; d.y = p[1] + y; d.rot = r; } return l; }
const clashes = (l: LabProject) => { const ds = l.devs.filter(d => !d.ghost && !hangs(d)); let n = 0; ds.forEach((a, i) => { const f = foot(a), k = keep(a); if (f.x0 < 0 || f.y0 < 0 || f.x1 > l.room.w || f.y1 > l.room.d) n += 10; ds.forEach((b, j) => { if (i === j) return; if (j > i && over(f, foot(b), 0.02)) n += 10; if (over(k, foot(b), 0.03)) n++; }); if (k.x0 < -0.03 || k.y0 < -0.03 || k.x1 > l.room.w + 0.03 || k.y1 > l.room.d + 0.03) n++; }); return n; };
export interface Relayout { before: number; after: number; swaps: [string, string][]; lab: LabProject }
/** Swaps pairs of machines while that shortens the walk and breaks no clearance that is intact now. */
export async function shorten(lab: LabProject, on: (k: number) => void, stop: () => boolean, rounds = 4): Promise<Relayout> {
  const walk = (l: LabProject) => travelPer(l, distances(l, l.room.w * l.room.d > 1500 ? 0.3 : 0.2).dist), before = walk(lab); let cur = lab, best = before; const swaps: Relayout['swaps'] = [], used = new Set(lab.products.flatMap(p => p.route.map(s => s.group)).concat('Receiving', 'Shipping'));
  for (let r = 0; r < rounds && !stop(); r++) {
    const ids = cur.devs.filter(d => !d.pinned && !d.ghost && !hangs(d) && !['wall', 'column', 'epanel'].includes(d.part)), base = clashes(cur); let win: { l: LabProject; w: number; s: [string, string] } | null = null, n = 0; const pairs = ids.flatMap((a, i) => ids.slice(i + 1).filter(b => (used.has(eq(a).group) || used.has(eq(b).group)) && a.part !== b.part).map(b => [a.id, b.id] as [string, string]));
    for (const s of pairs) { if (stop()) break; const l = swap(cur, ...s); if (clashes(l) <= base) { const w = walk(l); if (w < (win?.w ?? best) - 0.3) win = { l, w, s }; } if (++n % 6 === 0) { on((r + n / pairs.length) / rounds); await pause(); } }
    if (!win) break; cur = win.l; best = win.w; swaps.push(win.s);
  }
  on(1); const d = (l: LabProject) => travelPer(l, distances(l).dist); return { before: d(lab), after: d(cur), swaps, lab: cur };
}

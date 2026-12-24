import type { PartDef, Project, RigDef, TestDef } from '../types';
import { Heater, Motor, Prox, Valve, Xmtr } from '../engine/models';
import type { Sim } from '../engine/sim';

/** One running model. Rumoca's own session class fits this. */
export interface Session { step(dt: number): void; set_inputs(json: string): void; get(name: string): number | undefined; free?(): void }
/** Builds a model from the library with some of its figures changed. SI units. */
export type Make = (model: string, params: Record<string, number>, inputs: Record<string, number>) => Session;

/** How often the panel and the machine swap values, s. */
export const SWAP = 0.005;
/** A cylinder that has stood still this long, with its valve and load unchanged, is left alone until something changes, s. Its air has long settled by then. */
const REST = 8;
export type Kind = RigDef['kind'];
/** key, label, unit on screen, usual value, what to multiply by for SI, least, most */
type Fig = [key: string, label: string, unit: string, def: number, si: number, min: number, max: number];
type Out = [key: string, label: string, unit: string, digits: number];
interface Spec {
  name: string; model: string; blurb: string; /** Parts it can be joined to: role, label, which panel model fits, and whether it cannot run without it. */ on: [role: string, label: string, model: string, must: boolean][];
  figs: Fig[]; outs: Out[]; typical: string;
}

export const RIGS: Record<Kind, Spec> = {
  conveyor: {
    name: 'Belt conveyor', model: 'Conveyor', blurb: 'Motor shaft, gearbox, drum, a belt that stretches, and a box held only by friction.',
    on: [['motor', 'Driven by', 'motor', true], ['start', 'Sensor at the loading end', 'prox', false], ['end', 'Sensor at the far end', 'prox', false]],
    figs: [['load', 'Box', 'kg', 10, 1, 0, 200], ['ratio', 'Gearbox ratio', 'to 1', 20, 1, 1, 200], ['R', 'Drum radius', 'mm', 50, 1e-3, 10, 300], ['belt', 'Belt and rollers', 'kg', 8, 1, 0.5, 200], ['mu', 'Bed friction', '', 0.05, 1, 0, 1], ['grip', 'Belt grip on the box', '', 0.4, 1, 0.01, 1.5], ['eff', 'Gearbox efficiency', '%', 90, 0.01, 20, 100], ['len', 'Length', 'm', 1.5, 1, 0.4, 20]],
    outs: [['rpm', 'Motor speed', 'rpm', 0], ['tau', 'Motor torque', 'N·m', 2], ['v', 'Belt speed', 'm/s', 3], ['pos', 'Box position', 'm', 2], ['pull', 'Belt pull', 'N', 1], ['slip', 'Box slip', 'mm/s', 1]],
    typical: 'Friction, belt mass and stiffness are usual values, not a maker\'s.',
  },
  pump: {
    name: 'Pump, pipe and tank', model: 'PumpTank', blurb: 'A centrifugal pump lifting water through a check valve, a pipe and a valve into a tank that can drain. Shutting the valve fast makes a water hammer.',
    on: [['motor', 'Driven by', 'motor', true], ['valve', 'Valve in the line', 'valve', false], ['lt', 'Level transmitter', 'xmtr', false], ['pt', 'Pressure transmitter', 'xmtr', false]],
    figs: [['H0', 'Head with no flow', 'm', 25, 1, 1, 100], ['qMax', 'Flow with no head', 'L/min', 200, 1 / 6e4, 5, 5000], ['rise', 'Lift to the tank', 'm', 1.5, 1, 0, 50], ['L', 'Pipe length', 'm', 6, 1, 0.5, 500], ['D', 'Pipe bore', 'mm', 26.6, 1e-3, 5, 200], ['K', 'Bends and fittings, K', '', 4, 1, 0, 100], ['c', 'Pressure wave speed', 'm/s', 1400, 1, 200, 1480], ['Kv', 'Valve flow factor Kv', 'm³/h', 10, 1, 0.05, 500], ['vol', 'Tank', 'L', 60, 1e-3, 1, 10000], ['drain', 'Drain open', '%', 0, 0.01, 0, 100]],
    outs: [['rpm', 'Motor speed', 'rpm', 0], ['tau', 'Motor torque', 'N·m', 2], ['lpm', 'Flow', 'L/min', 1], ['bar', 'Pressure at the pump', 'bar', 2], ['peak', 'Highest pressure at the valve', 'bar', 1], ['head', 'Head', 'm', 1], ['level', 'Tank level', '%', 1], ['Re', 'Reynolds number', '', 0]],
    typical: 'No small pump with an open curve was found, so this curve is a usual shape. Put in the two ends of your own pump\'s curve.',
  },
  cylinder: {
    name: 'Air cylinder', model: 'Cylinder', blurb: 'A double-acting cylinder on a 5/2 valve, with speed controls on the exhaust. Air is squeezed, heats and cools.',
    on: [['valve', 'Shifted by', 'valve', true], ['back', 'Sensor, pulled in', 'prox', false], ['out', 'Sensor, pushed out', 'prox', false]],
    figs: [['bore', 'Bore', 'mm', 32, 1e-3, 6, 320], ['rod', 'Rod', 'mm', 12, 1e-3, 2, 100], ['stroke', 'Stroke', 'mm', 100, 1e-3, 5, 2000], ['ps', 'Supply', 'bar', 6, 1e5, 1, 10], ['Cv', 'Valve Cv', '', 0.78, 4e-8, 0.02, 20], ['choke', 'Speed control open', '%', 30, 0.01, 1, 100], ['mass', 'Mass moved', 'kg', 2, 1, 0.1, 500], ['push', 'Load against it', 'N', 50, 1, 0, 50000]],
    outs: [['mm', 'Rod out', 'mm', 1], ['v', 'Speed', 'm/s', 3], ['pA', 'Pressure behind', 'bar', 2], ['pB', 'Pressure in front', 'bar', 2], ['force', 'Force from the air', 'N', 0], ['used', 'Free air used', 'L', 2]],
    typical: 'Bore, rod and stroke start as a NITRA G32M100MD-MC, and Cv as an AVS-5211-24D valve. Seal friction is a usual value.',
  },
  vessel: {
    name: 'Pressure vessel', model: 'Vessel', blurb: 'Air through a fill valve and out through a vent. It heats as it is squeezed in, then cools and the gauge drops.',
    on: [], figs: [['V', 'Volume', 'L', 10, 1e-3, 0.05, 5000], ['ps', 'Supply', 'psi', 100, 6894.757, 5, 3000], ['C1', 'Way in, Cv with its restrictor', '', 0.18, 4e-8, 0.001, 50], ['C2', 'Way out, Cv', '', 3, 4e-8, 0.001, 50], ['leak', 'Leak', '% of the way in', 0, 0.01, 0, 100], ['hA', 'Heat to the wall', 'W/K', 1.2, 1, 0, 500]],
    outs: [['psi', 'Pressure', 'psi', 1], ['degC', 'Air temperature', '°C', 1]],
    typical: 'Heat to the wall is a usual value. It sets how long the pressure keeps sinking after the fill valve shuts.',
  },
  block: {
    name: 'Heated block', model: 'Block', blurb: 'A heating element inside metal, losing heat to still air, by radiation and to whatever it is bolted to.',
    on: [], figs: [['Cb', 'Block heat capacity', 'J/K', 320, 1, 5, 1e6], ['Ch', 'Element heat capacity', 'J/K', 15, 1, 0.5, 1e4], ['Gh', 'Element to block', 'W/K', 12, 1, 0.1, 1e4], ['area', 'Outside surface', 'cm²', 300, 1e-4, 5, 1e6], ['side', 'Height', 'mm', 60, 1e-3, 5, 3000], ['eps', 'Surface emissivity', '', 0.8, 1, 0.02, 1], ['Gx', 'Bolted to something cold', 'W/K', 0.7, 1, 0, 1000], ['soak', 'Heat the work takes', 'W', 0, 1, 0, 1e5]],
    outs: [['bodyC', 'Block', '°C', 1], ['sheathC', 'Element', '°C', 1], ['lost', 'Lost to air', 'W', 1]],
    typical: 'Heat capacity comes from the process settings of your panel. The rest are usual values.',
  },
};
const PATM = 101325;

const need = (s: Sim, id: string | undefined, K: any) => { const m = id ? s.models.get(id) : undefined; return m instanceof K ? m : null; };

/** One machine joined to a running panel. Every 5 ms the panel's volts and contacts go in, and speed, position, pressure and heat come back to its sensors. */
export class Rig {
  get kind() { return this.d.kind; }
  /** A figure as shown on screen. */
  fig(k: string) { return this.d.p[k] ?? RIGS[this.d.kind].figs.find(f => f[0] === k)![3]; }
  out: Record<string, number> = {}; readonly ses: Session; private acc = 0; private sum: Record<string, number> = {}; private f: Record<string, number> = {}; private shaft = { w: 0 };
  private motor: Motor | null; private valve: Valve | null; private slow = 0; private skid = 0; private s: Sim; private set = NaN; private d: RigDef; private made: Make;
  /** Seconds of panel time it has run, and how long the engine took over them. */
  ran = 0; cost = 0;
  constructor(d: RigDef, s: Sim, make: Make) {
    this.d = d; this.s = s; this.made = make; const S = RIGS[d.kind]; for (const [k, , , def, si] of S.figs) this.f[k] = (d.p[k] ?? def) * si;
    this.motor = need(s, d.on.motor, Motor) as Motor | null; this.valve = need(s, d.on.valve, Valve) as Valve | null;
    for (const [role, label, , must] of S.on) if (must && !s.models.has(d.on[role] ?? '')) throw new Error(`${d.name}: choose what it is ${label.toLowerCase()}`);
    if (this.motor) this.motor.shaft = this.shaft; const pr = this.proc(); if (pr) { pr.ext = true; this.set = pr.v; }
    try { this.ses = make(S.model, this.params(), this.inputs()); this.read(); } catch (e) { this.release(); throw new Error(`${d.name} did not start: ${(e as Error)?.message ?? e}`, { cause: e }); }
  }
  private proc() { return this.d.on.proc ? this.s.procs.get(this.d.on.proc) ?? null : null; }
  /** The library's own names and units. */
  params(): Record<string, number> {
    const f = this.f, pick = (...k: string[]) => Object.fromEntries(k.map(x => [x, f[x]])), J = (this.motor?.p.inertia ?? 0.004) + 5e-4;
    switch (this.d.kind) {
      case 'conveyor': return { ...pick('ratio', 'eff', 'R', 'belt', 'mu', 'grip'), J };
      case 'pump': { const P0 = this.power() * 0.35, P1 = this.power() * 1.05; return { ...pick('H0', 'rise', 'L', 'D', 'K', 'c'), Kv: this.valve ? 0.865 * (this.valve.p.cv ?? 4.3) : f.Kv, Hq: f.H0 / f.qMax ** 2, P0, Pq: (P1 - P0) / f.qMax, w0: 184.3, area: f.vol / 0.6, hole: 2.5e-4, J }; }
      case 'cylinder': return { ...pick('bore', 'rod', 'stroke', 'choke', 'mass'), ps: f.ps + PATM, C: f.Cv };
      case 'vessel': return { ...pick('V', 'C1', 'C2', 'hA'), ps: f.ps + PATM, Ta: this.s.ambient + 273.15, p0: Math.max(0, this.proc()?.v ?? 0) * 6894.757 + PATM, Cl: f.leak * f.C1 };
      case 'block': return { ...pick('Cb', 'Ch', 'Gh', 'area', 'side', 'eps', 'Gx'), T0: (this.proc()?.v ?? this.s.ambient) + 273.15, tau: 0.05 };
    }
  }
  /** Shaft power the pump takes at full flow: enough for its best point at a usual 55 %. */
  private power() { return (998.2 * 9.80665 * (this.f.H0 * 2) / 3 * (this.f.qMax * 0.577)) / 0.55; }
  private get jam() { return this.motor?.fault === 'jam' ? 1 : 0; }
  inputs(): Record<string, number> {
    const f = this.f, n = this.acc || 1, avg = (k: string) => (this.sum[k] ?? 0) / n, drive = () => { const w = this.shaft.w, m = this.motor!, h = 0.05, t = m.torque(w); return { tau: t, kd: -(m.torque(w + h) - m.torque(w - h)) / (2 * h), wr: w, jam: this.jam }; };
    switch (this.d.kind) {
      case 'conveyor': return { ...drive(), load: f.load };
      case 'pump': return { ...drive(), valve: this.valve ? avg('open') : 1, drain: f.drain };
      case 'cylinder': return { sol: avg('open'), push: f.push, jam: 0 };
      case 'vessel': return { fill: avg('fill'), vent: avg('vent'), leak: 0 };
      case 'block': return { watts: avg('q'), Ta: this.s.ambient + 273.15, soak: f.soak };
    }
  }
  tick(dt: number) {
    const pr = this.proc(), add = (k: string, v: number) => { this.sum[k] = (this.sum[k] ?? 0) + v * dt; };
    if (pr) { add('q', pr.q); add('fill', pr.fill); add('vent', pr.vent); } if (this.valve) add('open', this.valve.open);
    this.acc += dt; if (this.acc < SWAP - 1e-9) return;
    try { this.swap(pr); } catch (e) { this.stop(); this.s.rigs.delete(this.d.id); this.s.log('error', `${this.d.name} stopped: ${(e as Error).message ?? e}`, undefined, 'rig' + this.d.id); }
  }
  private swap(pr: { v: number } | null) {
    const t0 = performance.now(), h = this.acc; if (pr && pr.v !== this.set) this.jump();
    const inp = this.steady(this.inputs()), said = JSON.stringify(Object.entries(inp)); if (said !== this.told) { this.ses.set_inputs(said); this.told = said; this.quiet = 0; }
    if (this.quiet < REST) { this.ses.step(h); this.read(); this.quiet = this.d.kind === 'cylinder' && Math.abs(this.out.v) < 1e-5 ? this.quiet + h : 0; }
    this.cost += performance.now() - t0; this.ran += h; this.watch(h); this.acc = 0; this.sum = {};
  }
  private told = ''; private last: Record<string, number> | null = null; /** How long a cylinder has stood still with nothing changed. */ private quiet = 0;
  /** Keeps the torque line it already has while the new one says the same, to a ten-thousandth of the motor's rating. Every new input makes the solver start its step again. */
  private steady(i: Record<string, number>) {
    const o = this.last; if (o && this.motor && 'tau' in i && Math.abs(o.tau - o.kd * (i.wr - o.wr) - i.tau) < 1e-4 * ((this.motor.p.hp * 746) / 184) && Math.abs(i.kd - o.kd) < 0.01 * Math.abs(o.kd) + 1e-4) return { ...i, tau: o.tau, kd: o.kd, wr: o.wr }; return (this.last = i);
  }
  /** A test step put the process somewhere else, so the model starts again from there. */
  private jump() { this.told = ''; this.last = null; this.ses.free?.(); (this as { ses: Session }).ses = this.made(RIGS[this.d.kind].model, this.params(), this.inputs()); }
  private g(k: string) { const v = this.ses.get(k); if (v === undefined || !Number.isFinite(v)) throw new Error(`${this.d.name}: the engine gave no value for ${k}`); return v; }
  private see(role: string, v: boolean) { const m = need(this.s, this.d.on[role], Prox) as Prox | null; if (m) m.target = v; }
  private feel(role: string, v: (m: Xmtr) => number) { const m = need(this.s, this.d.on[role], Xmtr) as Xmtr | null; if (!m) return; m.sense = v(m); const p = this.s.procs.get(m.p.proc); if (p) { p.ext = true; p.v = m.sense; } }
  private read() {
    const g = (k: string) => this.g(k), o: Record<string, number> = {}, f = this.f;
    if (this.motor) { this.shaft.w = g('w'); o.rpm = (this.shaft.w * 30) / Math.PI; o.tau = this.motor.torque(this.shaft.w); }
    switch (this.d.kind) {
      case 'conveyor': { o.v = g('v'); o.pull = g('pull'); o.slip = g('slip') * 1000; o.pos = ((g('x') % f.len) + f.len) % f.len; const near = (at: number) => Math.abs(o.pos - at * f.len) < 0.125; this.see('start', near(0.12)); this.see('end', near(0.88)); break; }
      case 'pump': for (const k of ['lpm', 'bar', 'peak', 'head', 'level', 'Re']) o[k] = g(k); this.feel('lt', m => m.p.lo + (o.level / 100) * (m.p.hi - m.p.lo)); this.feel('pt', m => (m.p.unit === 'bar' ? o.bar : o.bar * 14.50377)); break;
      case 'cylinder': o.mm = g('x') * 1000; for (const k of ['v', 'pA', 'pB', 'force', 'used']) o[k] = g(k); this.see('back', o.mm < 3); this.see('out', o.mm > f.stroke * 1000 - 3); break;
      case 'vessel': { o.psi = g('psi'); o.degC = g('degC'); const p = this.proc(); if (p) this.set = p.v = Math.max(0, o.psi); break; }
      case 'block': { for (const k of ['bodyC', 'sheathC', 'lost']) o[k] = g(k); const p = this.proc(); if (p) { this.set = p.v = o.bodyC; for (const m of this.s.models.values()) if (m instanceof Heater && m.p.proc === p.d.id) m.sense = o.sheathC; } break; }
    }
    this.out = o;
  }
  /** Things a person standing beside it would notice. */
  private watch(dt: number) {
    const o = this.out, s = this.s, id = this.d.on.motor;
    if (this.d.kind === 'pump') {
      this.slow = o.rpm > 1000 && o.lpm < 2 ? this.slow + dt : 0; if (this.slow > 10) s.log('warn', `${this.d.name}: the pump has run for ${Math.round(this.slow)} s with nowhere to push the water. It will heat up`, id, 'dead' + this.d.id);
      const most = this.valve?.p.pMax, hit = o.peak * 14.50377; if (most && hit > most) s.log('warn', `${this.valve!.dev.id} shut on moving water: ${hit.toFixed(0)} psi of water hammer, and it takes ${most} psi at most. Close it slower, use a wider or shorter pipe, or stop the pump first`, this.valve!.dev.id, 'hammer' + this.d.id);
      if (o.level > 100.5) s.log('error', `${this.d.name}: the tank is overflowing`, id, 'over' + this.d.id);
      const pMin = this.valve?.p.pMin; if (pMin && this.valve!.open > 0.5 && o.rpm > 1000) { const q = o.lpm * 0.06, drop = (q / (0.865 * this.valve!.p.cv)) ** 2 * 14.5; if (drop < pMin) s.log('info', `${this.valve!.dev.id} has only ${drop.toFixed(1)} psi across it. Its maker asks for ${pMin} psi to keep it open`, this.valve!.dev.id, 'pmin' + this.d.id); }
    }
    this.skid = this.d.kind === 'conveyor' && Math.abs(o.slip) > 20 && this.f.load > 0 ? this.skid + dt : 0; if (this.skid > 0.3) s.log('warn', `${this.d.name}: the box is slipping on the belt at ${Math.abs(o.slip).toFixed(0)} mm/s`, id, 'slip' + this.d.id);
  }
  /** Lets go of the panel. The simple models take over from here. */
  stop() { this.release(); this.ses.free?.(); }
  private release() {
    if (this.motor) this.motor.shaft = null; const p = this.proc(); if (p) p.ext = false; for (const r of ['lt', 'pt']) { const m = this.s.models.get(this.d.on[r] ?? ''); if (!m) continue; m.sense = null; const q = this.s.procs.get(m.p.proc); if (q) q.ext = false; }
    if (p) for (const m of this.s.models.values()) if (m instanceof Heater && m.p.proc === p.d.id) m.sense = null;
  }
}

/** Starts every machine of a project on a simulation. Gives back what could not be started, in words. */
export function attach(s: Sim, make: Make, defs: RigDef[] = s.project.rigs ?? []): string[] {
  const bad: string[] = []; for (const d of defs) try { s.rigs.set(d.id, new Rig(d, s, make)); } catch (e) { bad.push((e as Error).message ?? String(e)); } return bad;
}
export function detach(s: Sim) { for (const r of s.rigs.values()) (r as Rig).stop(); s.rigs.clear(); }

/** What a machine sets for itself: its sensors, and the process values they read. */
export function driven(d: RigDef, p: Project): { devs: string[]; procs: string[] } {
  const devs = RIGS[d.kind].on.filter(([, , m]) => m === 'prox' || m === 'xmtr').map(([r]) => d.on[r]).filter(Boolean); return { devs, procs: devs.map(x => p.devs.find(q => q.id === x)?.props?.proc as string | undefined).filter((x): x is string => !!x) };
}
/** A test that sets a sensor or its reading by hand cannot also have the machine setting it. Those tests check the wiring, and run without the machines. */
export function byHand(t: TestDef, defs: RigDef[], p: Project): boolean { const all = defs.map(d => driven(d, p)); return t.steps.some(s => (s.op === 'act' && all.some(a => a.devs.includes(s.dev))) || (s.op === 'proc' && all.some(a => a.procs.includes(s.proc)))); }

/** Machines that would suit the parts already in a panel. */
export function suggest(p: Project, cat: (id: string) => PartDef): RigDef[] {
  const of = (m: string) => p.devs.filter(d => cat(d.part).model === m), used = new Set<string>(), out: RigDef[] = [], add = (kind: Kind, name: string, on: Record<string, string>, f: Record<string, number> = {}) => { for (const x of Object.values(on)) used.add(x); out.push({ id: `R${out.length + 1}`, name, kind, p: f, on }); };
  /** Free sensors, with those whose name fits the job first. */
  const pick = (m: string, re: RegExp[], ok: (d: Project['devs'][0]) => boolean) => { const free = of(m).filter(d => !used.has(d.id) && ok(d)), got: (Project['devs'][0] | undefined)[] = []; for (const r of re) { const d = free.find(x => !got.includes(x) && r.test(`${x.desc ?? ''} ${x.props?.unit ?? ''}`)); got.push(d); } return got; };
  const prox = (...re: RegExp[]) => pick('prox', re, d => !d.props?.link), xm = (...re: RegExp[]) => pick('xmtr', re, d => !p.procs.some(q => q.id === d.props?.proc && q.kind === 'pressure' && of('valve').some(v => v.props?.proc === q.id)));
  for (const q of p.procs) {
    if (q.kind === 'thermal' && of('heater').some(d => d.props?.proc === q.id)) add('block', q.name, { proc: q.id }, { Cb: q.p.c ?? 320, Gx: +Math.max(0, (q.p.ua ?? 1.1) - 0.42).toFixed(2) });
    if (q.kind === 'pressure' && of('valve').some(d => d.props?.proc === q.id)) add('vessel', q.name, { proc: q.id }, { ps: q.p.supply ?? 100 });
  }
  for (const d of of('motor')) {
    const n = `${d.desc ?? d.id}`, hp = { ...cat(d.part).p, ...d.props }.hp ?? 1; if (/pump/i.test(n)) { const [a, b] = xm(/level|%|tank/i, /pressure|psi|bar/i); add('pump', n, { motor: d.id, ...(a ? { lt: a.id } : {}), ...(b ? { pt: b.id } : {}) }, { qMax: Math.round(200 * hp), D: +(26.6 * Math.sqrt(hp)).toFixed(1), vol: Math.round(60 * hp) }); }
    else { const [a, b] = prox(/start|load|entry|infeed|upstream/i, /end|far|exit|out-?feed|stop|downstream/i); add('conveyor', n, { motor: d.id, ...(a ? { start: a.id } : {}), ...(b ? { end: b.id } : {}) }, { load: Math.round(10 * hp), belt: Math.round(8 * hp) }); }
  }
  for (const d of of('valve')) if (!used.has(d.id) && !d.props?.proc) { const [a, b] = prox(/back|home|retract|pulled|\bin\b/i, /\bout\b|extend|pushed|forward/i), own = cat(d.part).p.cv; add('cylinder', `${(d.desc ?? d.id).replace(/ valve$/i, '')} cylinder`, { valve: d.id, ...(a ? { back: a.id } : {}), ...(b ? { out: b.id } : {}) }, own && own < 2 ? { Cv: own } : {}); }
  return out;
}

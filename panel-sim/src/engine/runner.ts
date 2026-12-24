import type { Project, Safety, Step, TestDef, Wire } from '../types';
import { getPart } from '../catalog';
import { Sim } from './sim';

export interface StepResult { i: number; step: Step; t: number; ok: boolean | null; msg: string }
export interface TestResult { id: string; name: string; pass: boolean; steps: StepResult[]; events: Sim['events']; simTime: number; wall: number; /** Machines that did not start. The test then cannot pass: it was not the test that was asked for. */ bad?: string[] }

export const describeStep = (s: Step): string => {
  switch (s.op) {
    case 'act': return `Operate ${s.dev} → ${s.v === true ? 'on' : s.v === false ? 'off' : s.v}`;
    case 'tag': return `Set ${s.dev} "${s.tag}" = ${s.v}`;
    case 'force': return s.v === null ? `Release force on ${s.dev} ${s.tag}` : `Force ${s.dev} ${s.tag} = ${s.v}`;
    case 'fault': return `Inject fault on ${s.target}: ${s.mode}`;
    case 'clear': return `Clear fault on ${s.target}`;
    case 'proc': return `Set process ${s.proc} to ${s.v}`;
    case 'mains': return s.on ? `Mains on${s.scale && s.scale !== 1 ? ` at ${(s.scale * 100).toFixed(0)} %` : ''}` : 'Mains off';
    case 'wait': return `Wait ${s.s} s`;
    case 'until': return `Within ${s.s} s: ${s.note ?? s.e}`;
    case 'check': return `Check: ${s.note ?? s.e}`;
    case 'hold': return `For ${s.s} s: ${s.note ?? s.e}`;
  }
};

/** Executes steps against a Sim one millisecond at a time, so it can run live in 3D or flat out. */
export class StepRunner {
  i = 0; private t0 = -1; results: StepResult[] = []; done = false;
  constructor(readonly sim: Sim, readonly steps: Step[]) { if (!steps.length) this.done = true; }
  private finish(ok: boolean | null, msg = '') { this.results.push({ i: this.i, step: this.steps[this.i], t: this.sim.t, ok, msg }); this.i++; this.t0 = -1; if (this.i >= this.steps.length) this.done = true; }
  /** Call once per simulation step, after sim.step(). Immediate steps all complete in one call. */
  tick() {
    for (let guard = 0; guard < 200 && !this.done; guard++) {
      const s = this.steps[this.i], sim = this.sim, first = this.t0 < 0;
      if (first) this.t0 = sim.t;
      const el = sim.t - this.t0 + 1e-9;
      try {
        if (s.op === 'wait') { if (el < s.s) return; this.finish(null); }
        else if (s.op === 'until') { if (sim.eval(s.e)) this.finish(true, `after ${el.toFixed(2)} s`); else if (el >= s.s) this.finish(false, `still false after ${s.s} s`); else return; }
        else if (s.op === 'check') { const ok = !!sim.eval(s.e); this.finish(ok, ok ? '' : `was false: ${s.e}`); }
        else if (s.op === 'hold') { if (!sim.eval(s.e)) this.finish(false, `broke after ${el.toFixed(3)} s`); else if (el >= s.s) this.finish(true); else return; }
        else { sim.apply(s); this.finish(null); return; }
      } catch (e) { this.finish(false, (e as Error).message); }
    }
  }
  get pass() { return this.results.every(r => r.ok !== false); }
}

export const newSim = (pr: Project, wireLen?: (w: Wire) => number, dt = 0.001) => new Sim(pr, getPart, { dt, wireLen });
const breathe = () => new Promise<void>(r => setTimeout(r));

export async function runTest(pr: Project, t: TestDef, o: { wireLen?: (w: Wire) => number; dt?: number; onProgress?: (i: number) => void; /** Joins machines to the simulation before it starts. */ prepare?: (s: Sim) => string[] | void; /** Lets them go again. */ done?: (s: Sim) => void } = {}): Promise<TestResult> {
  const sim = newSim(pr, o.wireLen, o.dt), bad = o.prepare?.(sim) ?? [], r = new StepRunner(sim, t.steps), t0 = Date.now(), n = sim.rigs.size;
  let last = Date.now();
  while (!r.done && sim.t < 3600) {
    sim.step(); r.tick();
    if (Date.now() - last > 30) { o.onProgress?.(r.i); await breathe(); last = Date.now(); }
  }
  const kept = sim.rigs.size === n; o.done?.(sim);
  return { id: t.id, name: t.name, pass: r.pass && r.done && !bad.length && kept, steps: r.results, events: sim.events, simTime: sim.t, wall: Date.now() - t0, ...(bad.length ? { bad } : {}) };
}

/* ------------------------------------------------------------------ FMEA */

export type Verdict = 'dangerous' | 'safe-trip' | 'safe' | 'no-effect' | 'setup-failed';
export interface FmeaRow { target: string; mode: string; label: string; verdict: Verdict; effect: string; events: string[] }

export function faultList(pr: Project, wires: boolean): { target: string; mode: string; label: string }[] {
  const sim = newSim(pr), out: { target: string; mode: string; label: string }[] = [];
  for (const m of sim.models.values()) for (const f of m.faults) out.push({ target: m.dev.id, mode: f.id, label: f.label });
  if (wires) for (const w of pr.wires) out.push({ target: w.id, mode: 'open', label: `Wire ${w.a} → ${w.b} open` });
  return out;
}

/**
 * Bring the machine up, break one thing, then press the E-stop. If the hazard is still live
 * afterwards the fault is dangerous: a single failure defeats the safety function.
 */
export async function runFmea(pr: Project, sf: Safety, o: { wires?: boolean; wireLen?: (w: Wire) => number; onRow?: (r: FmeaRow, k: number, n: number) => void; stop?: () => boolean } = {}): Promise<FmeaRow[]> {
  const list = faultList(pr, !!o.wires), rows: FmeaRow[] = [];
  let last = Date.now();
  for (const [k, f] of list.entries()) {
    if (o.stop?.()) break;
    const sim = newSim(pr, o.wireLen);
    const go = async (steps: Step[]) => { const r = new StepRunner(sim, steps); while (!r.done && sim.t < 600) { sim.step(); r.tick(); if (Date.now() - last > 30) { await breathe(); last = Date.now(); } } return r; };
    const up = await go(sf.setup);
    const row: FmeaRow = { ...f, verdict: 'safe', effect: '', events: [] };
    if (!up.pass || sim.eval(sf.safe)) { row.verdict = 'setup-failed'; row.effect = up.results.find(r => r.ok === false)?.msg ?? 'The machine never reached its running state'; }
    else {
      const n0 = sim.events.length, t0 = sim.t;
      sim.setFault(f.target, f.mode);
      while (sim.t < t0 + 1.5) sim.step();
      const already = !!sim.eval(sf.safe);
      await go(sf.demand);
      const t1 = sim.t; let cleared = sim.eval(sf.safe) ? 0 : -1;
      while (cleared < 0 && sim.t < t1 + sf.within) { sim.step(); if (sim.eval(sf.safe)) cleared = sim.t - t1; }
      // Must also stay safe: a load that drops out and comes back is still a hazard.
      while (cleared >= 0 && sim.t < t1 + sf.within + 0.3) { sim.step(); if (!sim.eval(sf.safe)) cleared = -2; }
      row.events = sim.events.slice(n0).map(e => `${e.dev ? e.dev + ': ' : ''}${e.msg}`);
      if (cleared < 0) { row.verdict = 'dangerous'; row.effect = `Hazard still energised ${sf.within} s after the demand`; }
      else if (already) { row.verdict = 'safe-trip'; row.effect = 'The fault itself removes power from the hazard'; }
      else { row.verdict = row.events.length ? 'safe' : 'no-effect'; row.effect = `Safe ${(cleared * 1000).toFixed(0)} ms after the demand${row.events.length ? '' : '; the fault gave no sign it was there'}`; }
    }
    rows.push(row); o.onRow?.(row, k + 1, list.length);
  }
  return rows;
}

/* ------------------------------------------------------------ Generated I/O checkout */

/** Point-to-point ring-out of every wire, with the power off, the way an electrician does it. */
export function ringOut(pr: Project, wireLen?: (w: Wire) => number): { w: Wire; ohms: number; expected: number; ok: boolean }[] {
  const sim = newSim(pr, wireLen);
  sim.mains.on = false; sim.run(0.2);
  return [...sim.wires.values()].map(x => { const o = sim.ohms(x.w.a, x.w.b); return { w: x.w, ohms: o, expected: x.r, ok: o <= x.r * 1.05 + 0.01 }; });
}

/** For every controller output: force it, watch which loads respond, release it. */
export function outputCheckout(pr: Project, wireLen?: (w: Wire) => number) {
  const rows: { ctrl: string; tag: string; responds: string[] }[] = [];
  const sim = newSim(pr, wireLen);
  sim.run(3);
  for (const c of sim.controllers) for (const ch of c.channels.filter(q => q.p.isOut)) {
    const wired = pr.wires.some(w => [w.a, w.b].includes(`${ch.p.m.dev.id}:${(ch.p.s as any).a}`));
    if (!wired) continue;
    for (const q of c.channels) if (q.p.isOut) c.force.set(q.tag, 0);
    sim.run(0.15);
    const snap = () => new Map([...sim.models].map(([id, m]) => [id, JSON.stringify([m.state.on, m.state.led, m.state.open])]));
    const a = snap();
    c.force.set(ch.tag, ch.p.s.t === 'aov' ? 5 : ch.p.s.t === 'aoi' ? 12 : 1);
    sim.run(0.25);
    const b = snap();
    rows.push({ ctrl: c.dev.id, tag: ch.tag, responds: [...b].filter(([id, v]) => a.get(id) !== v && sim.models.get(id) !== c && !sim.models.get(id)!.dev.parent).map(([id]) => id) });
  }
  return rows;
}

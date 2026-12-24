import type { PartDef, ProcDef, Project, Severity, SimEvent, Step, Wire } from '../types';
import { evaluate, type Env } from '../logic/expr';
import { Branch, EARTH, Network } from './network';
import { SwitchEl } from './elements';
import type { Model } from './model';
import * as M from './models';
import { Controller, IoModule } from './controllers';
import { AWG } from './wiredata';

const KINDS: Record<string, new (s: Sim, d: any, p: PartDef) => Model> = {
  mains: M.Mains, ocpd: M.Ocpd, disc: M.Disconnect, psu: M.Psu, xfmr: M.Transformer, strip: M.Strip, pdb: M.Pdb, gnd: M.GroundBar, diode: M.DiodePart, load: M.Load,
  relay: M.Relay, overload: M.Overload, safety: M.SafetyRelay, operator: M.Operator, procsw: M.ProcSwitch, ssrac: M.SsrAc, ssrdc: M.SsrDc,
  lamp: M.Lamp, heater: M.Heater, motor: M.Motor, valve: M.Valve, tc: M.Thermocouple, rtd: M.Rtd, xmtr: M.Xmtr, prox: M.Prox,
  ctrl: Controller, io: IoModule,
};

export class Proc {
  /** Set when a machine's physics works out the value. */ ext = false;
  v: number; q = 0; fill = 0; vent = 0; pump = 0; peak: number; extra = 0;
  constructor(readonly d: ProcDef, amb: number) { this.v = d.p.v0 ?? (d.kind === 'thermal' ? amb : 0); this.peak = this.v; }
  step(dt: number, amb: number) {
    const p = this.d.p;
    if (this.ext) { /* the machine sets it */ } else if (this.d.kind === 'thermal') this.v += ((this.q - p.ua * (this.v - amb)) / p.c) * dt;
    else if (this.d.kind === 'pressure') this.v += (p.kf * this.fill * Math.max(0, p.supply - this.v) - (p.kv * this.vent + (p.leak ?? 0)) * this.v) * dt;
    else this.v = Math.max(0, Math.min(p.max ?? 100, this.v + (p.rate * this.pump - p.drain * Math.sqrt(Math.max(0, this.v) / 100)) * dt));
    this.peak = Math.max(this.peak, this.v);
    this.q = this.fill = this.vent = this.pump = 0;
  }
}

export interface WireSim { w: Wire; b: Branch; len: number; r: number; temp: number; fault: string | null; short: Branch; peak: number; iAvg: number; melted: boolean }

export interface SimOptions { dt?: number; wireLen?: (w: Wire) => number; quiet?: boolean }

export class Sim {
  readonly net = new Network();
  readonly models = new Map<string, Model>();
  readonly wires = new Map<string, WireSim>();
  readonly procs = new Map<string, Proc>();
  private termNode = new Map<string, number>();
  readonly chassis: number;
  t = 0; dt: number; hz: number; w: number;
  ambient: number; tEnc: number; pEnc = 0;
  /** Heat-up is accelerated so a one-hour soak can be watched. Electrical timing is not. */
  thermalSpeed = 1;
  mains = { on: true, scale: 1 };
  events: SimEvent[] = [];
  /** Steps whose switch states never settled. Should stay at zero; shown in the status bar if not. */
  unconverged = 0;
  private lastLog = new Map<string, number>();
  readonly enc: PartDef;
  private list: Model[] = [];
  /** Machines run by the Modelica engine. See src/phys/rig.ts. */
  rigs = new Map<string, { tick(dt: number): void; out: Record<string, number> }>();

  constructor(public project: Project, readonly catalog: (id: string) => PartDef, opt: SimOptions = {}) {
    this.dt = opt.dt ?? 0.001;
    this.hz = project.supply.hz; this.w = 2 * Math.PI * this.hz;
    this.ambient = this.tEnc = project.ambient;
    this.enc = catalog(project.enclosure.part);
    this.chassis = this.net.node();
    this.termNode.set('ENC:PE', this.chassis);
    for (const d of project.devs) for (const t of catalog(d.part).terms) this.termNode.set(`${d.id}:${t.id}`, this.net.node());
    for (const p of project.procs) this.procs.set(p.id, new Proc(p, project.ambient));
    for (const d of project.devs) {
      const part = catalog(d.part), K = KINDS[part.model];
      if (K) this.models.set(d.id, new K(this, d, part));
    }
    // Parts look up their controller while building tags, so load programs once everything exists.
    this.list = [...this.models.values()].sort((a, b) => +(b instanceof Controller) - +(a instanceof Controller));
    for (const w of project.wires) {
      const a = this.termNode.get(w.a), b = this.termNode.get(w.b);
      if (a === undefined || b === undefined) continue;
      const len = w.len ?? opt.wireLen?.(w) ?? 1, r = (AWG[w.awg].ohmKm / 1000) * len + 0.002;
      this.wires.set(w.id, { w, b: this.net.branch(a, b).ohm(r), len, r, temp: this.ambient, fault: null, short: this.net.branch(a, this.chassis).open(1e-10), peak: 0, iAvg: 0, melted: false });
    }
    // Free-standing machine frames and the enclosure have only stray leakage until someone lands a ground wire.
    this.net.branch(this.chassis, EARTH).open(1e-8);
    this.net.build();
  }

  term(dev: string, t: string): number {
    const n = this.termNode.get(`${dev}:${t}`);
    if (n === undefined) throw new Error(`No terminal ${dev}:${t}`);
    return n;
  }
  hasTerm(ref: string) { return this.termNode.has(ref); }
  nodeOf(ref: string): number {
    const n = this.termNode.get(ref);
    if (n === undefined) throw new Error(`No terminal ${ref}`);
    return n;
  }

  log(sev: Severity, msg: string, dev?: string, key = msg) {
    const k = `${dev}|${key}`, last = this.lastLog.get(k);
    if (last !== undefined && this.t - last < 5) { this.lastLog.set(k, this.t); return; }
    this.lastLog.set(k, this.t);
    this.events.push({ t: this.t, sev, dev, msg });
    if (this.events.length > 500) this.events.shift();
  }

  step() {
    const dt = this.dt, L = this.list;
    for (const m of L) m.pre(dt);
    let settled = false;
    for (let k = 0; k < 60 && !settled; k++) {
      this.net.solve();
      let ch = false;
      SwitchEl.clampOk = false;
      if (k < 15) for (const m of L) ch = m.iter() || ch;
      else for (let i = 0; i < L.length && !ch; i++) ch = L[(i + k) % L.length].iter(); // one switch at a time breaks limit cycles
      if (!ch) { SwitchEl.clampOk = true; for (const m of L) ch = m.iter() || ch; }
      settled = !ch;
    }
    if (!settled) this.unconverged++;
    for (const m of L) m.post(dt);
    let p = 0;
    for (const m of L) if (m.dev.zone === 'panel' || m.dev.parent) p += m.watts;
    for (const x of this.wires.values()) {
      const i = x.b.irms, a = AWG[x.w.awg];
      x.iAvg += (i - x.iAvg) * Math.min(1, dt / 0.5);
      if (this.t > 0.5) x.peak = Math.max(x.peak, x.iAvg);
      // Adiabatic copper heating plus cooling set so rated ampacity gives a 45 K rise.
      const k = 0.005 / (a.mm2 * a.mm2), tau = 45 / (k * a.amps * a.amps), extra = x.fault === 'loose' ? 4 : 1;
      x.temp += (k * extra * i * i - (x.temp - this.tEnc) / tau) * dt;
      if (x.temp > 250 && !x.melted) { x.melted = true; x.b.open(); this.log('error', `Wire ${x.w.id} (${x.w.awg} AWG) burned open at ${i.toFixed(0)} A`, undefined, 'melt' + x.w.id); }
      else if (x.temp > 90 && !x.melted) this.log('warn', `Wire ${x.w.id} insulation is over 90 °C carrying ${i.toFixed(1)} A on ${x.w.awg} AWG`, undefined, 'hot' + x.w.id);
    }
    this.pEnc = p;
    const e = this.enc.p;
    this.tEnc += ((p - (this.project.fit?.k ?? e.k) * e.area * (this.tEnc - this.ambient)) / e.heatCap) * dt * this.thermalSpeed;
    for (const r of this.rigs.values()) r.tick(dt);
    for (const x of this.procs.values()) x.step(dt, this.ambient);
    const vc = this.net.Vdc[this.chassis], va = Math.hypot(this.net.Vr[this.chassis], this.net.Vi[this.chassis]);
    if (va > 30 || Math.abs(vc) > 60) this.log('error', `Shock hazard: the enclosure is at ${Math.max(va, Math.abs(vc)).toFixed(0)} V to earth`, undefined, 'shock');
    this.t += dt;
  }
  run(seconds: number) { const n = Math.round(seconds / this.dt); for (let i = 0; i < n; i++) this.step(); }

  /** What a DMM would show between two terminals. */
  volts(a: string, b: string) {
    const p = this.nodeOf(a), q = this.nodeOf(b), n = this.net;
    return { dc: n.Vdc[p] - n.Vdc[q], ac: Math.hypot(n.Vr[p] - n.Vr[q], n.Vi[p] - n.Vi[q]) };
  }
  /** Resistance of the network as it stands. Only meaningful de-energised, as with a real meter. */
  ohms(a: string, b: string) { return this.net.resistance(this.nodeOf(a), this.nodeOf(b)); }

  setWireFault(id: string, f: string | null) {
    const x = this.wires.get(id); if (!x) return;
    x.fault = f; x.melted = false;
    if (f === 'open') x.b.open(); else x.b.ohm(f === 'loose' ? x.r + 1.5 : x.r);
    f === 'short' ? x.short.ohm(0.02) : x.short.open(1e-10);
  }
  setFault(target: string, mode: string | null) {
    const m = this.models.get(target);
    if (m) m.setFault(mode); else if (this.wires.has(target)) this.setWireFault(target, mode); else throw new Error(`No part or wire called ${target}`);
  }
  get controllers() { return [...this.models.values()].filter((m): m is Controller => m instanceof Controller); }

  private ctrl(dev: string) { const c = this.models.get(dev); if (!(c instanceof Controller)) throw new Error(`${dev} is not a controller`); return c; }
  /** Apply an instantaneous test step. */
  apply(s: Step) {
    switch (s.op) {
      case 'act': { const m = this.models.get(s.dev); if (!m) throw new Error(`No part ${s.dev}`); m.act(s.v); break; }
      case 'tag': this.ctrl(s.dev).write(s.tag, +s.v); break;
      case 'force': { const c = this.ctrl(s.dev); s.v === null ? c.force.delete(s.tag) : c.force.set(s.tag, +s.v); break; }
      case 'fault': this.setFault(s.target, s.mode); break;
      case 'clear': this.setFault(s.target, null); break;
      case 'proc': { const p = this.procs.get(s.proc); if (!p) throw new Error(`No process ${s.proc}`); p.v = s.v; break; }
      case 'mains': this.mains.on = s.on; this.mains.scale = s.scale ?? 1; break;
    }
  }

  /** Names available to assertions: V, VAC, I, T, on, state, tag, proc, enc, dead. */
  env: Env = {
    id: n => { if (n === 't') return this.t; if (n === 'Tenc') return this.tEnc; throw new Error(`Unknown name ${n}`); },
    call: (f, a) => {
      const s = String(a[0]), mdl = () => { const m = this.models.get(s); if (!m) throw new Error(`No part ${s}`); return m; };
      switch (f) {
        case 'V': return this.volts(s, String(a[1])).dc;
        case 'VAC': return this.volts(s, String(a[1])).ac;
        case 'I': { const w = this.wires.get(s); if (!w) throw new Error(`No wire ${s}`); return w.b.irms; }
        case 'T': return mdl().temp;
        case 'W': return mdl().watts;
        case 'on': return +!!mdl().state.on;
        case 'state': { const v = mdl().state[String(a[1])]; if (v === undefined) throw new Error(`${s} has no state "${a[1]}"`); return +v; }
        case 'dead': return +!!mdl().dead;
        case 'tag': return this.ctrl(s).tags.get(String(a[1])) ?? NaN;
        case 'proc': { const p = this.procs.get(s); if (!p) throw new Error(`No process ${s}`); return p.v; }
        case 'rig': { const v = this.rigs.get(s)?.out[String(a[1])]; if (v === undefined) throw new Error(`No machine ${s} with "${a[1]}", or its physics is not running`); return v; }
      }
      throw new Error(`Unknown function ${f}`);
    },
  };
  eval(e: string) { return evaluate(e, this.env); }
}

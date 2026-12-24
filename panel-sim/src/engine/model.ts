import type { Dev, PartDef, Severity } from '../types';
import type { Branch } from './network';
import type { Sim } from './sim';

export interface FaultMode { id: string; label: string }

/** Base class for every simulated part. */
export abstract class Model {
  readonly p: Record<string, any>;
  /** Permanently destroyed; the string says how. */
  dead: string | null = null;
  fault: string | null = null;
  /** Heat released into the surroundings, W. */
  watts = 0;
  /** Representative hot-spot temperature, degC. */
  temp = 25;
  /** degC per W to ambient and thermal time constant in s. */
  rth = 2; tau = 300;
  /** What a machine's physics says this sensor sees. Used in place of the simple process model when it is set. */
  sense: number | null = null;
  protected brs: Branch[] = [];
  constructor(readonly sim: Sim, readonly dev: Dev, readonly part: PartDef) {
    this.p = { ...part.p, ...dev.props };
    this.rth = this.p.rth ?? 2;
    this.temp = sim.ambient;
  }
  protected br(a: string, b: string): Branch {
    const x = this.sim.net.branch(this.sim.term(this.dev.id, a), this.sim.term(this.dev.id, b));
    this.brs.push(x);
    return x;
  }
  protected node() { return this.sim.net.node(); }
  protected brN(a: number, b: number): Branch { const x = this.sim.net.branch(a, b); this.brs.push(x); return x; }
  n(t: string) { return this.sim.term(this.dev.id, t); }
  log(sev: Severity, msg: string, key = msg) { this.sim.log(sev, msg, this.dev.id, key); }
  kill(how: string, msg: string) {
    if (this.dead) return;
    this.dead = how;
    this.log('error', msg);
    this.onDead();
  }
  protected onDead() {}

  pre(_dt: number) {}
  /** Update nonlinear state from the latest solution. Return true to solve again. */
  iter(): boolean { return false; }
  post(_dt: number) {}
  /** Ambient the part sits in. */
  get tAmb() { return this.dev.zone === 'panel' || this.dev.parent ? this.sim.tEnc : this.sim.ambient; }
  heat(dt: number) {
    const target = this.tAmb + this.watts * this.rth;
    this.temp += (target - this.temp) * Math.min(1, (dt * this.sim.thermalSpeed) / this.tau);
  }
  /** Steady-state hot spot at the present dissipation. */
  get tFinal() { return this.tAmb + this.watts * this.rth; }

  /** Operator action: press, turn, toggle, reset. */
  act(_v: string | number | boolean) {}
  /** Positions for the 3D view and expressions. */
  get state(): Record<string, number | boolean | string> { return {}; }
  get faults(): FaultMode[] { return []; }
  setFault(id: string | null) { this.fault = id; }
}

import { Branch } from './network';

/** Two-state diode. Forward from a to b. Blocks AC (phasor domain has no half-waves). */
export class DiodeEl {
  on = false;
  constructor(readonly br: Branch, readonly vf = 0.75, readonly r = 0.02) { this.set(false); }
  private set(on: boolean) {
    this.on = on;
    this.br.g = on ? 1 / this.r : 1e-9; this.br.j = on ? -this.vf / this.r : 0;
    this.br.yr = 1e-9; this.br.yi = 0;
  }
  iter() {
    if (!this.on && this.br.v > this.vf + 1e-6) { this.set(true); return true; }
    if (this.on && this.br.i < -1e-9) { this.set(false); return true; }
    return false;
  }
}

/**
 * A switch that behaves like real silicon or metal when it opens on an inductive load:
 * voltage rises until something conducts. If nothing external clamps it, the switch itself
 * avalanches (or arcs) at vClamp and has to absorb the stored energy.
 */
export class SwitchEl {
  /** Avalanche is the last resort: sim.step() only permits it once every diode has settled. */
  static clampOk = false;
  closed = false;
  mode: 'on' | 'off' | 'cp' | 'cn' | 'bd' = 'off';
  /** Energy absorbed in the current clamp event, joules. */
  joules = 0;
  peakV = 0;
  /** Forced by a fault or by damage. */
  stuck: null | 'open' | 'closed' = null;
  constructor(
    readonly br: Branch, public rOn: number,
    readonly o: { vClamp: number; leakG?: number; bodyDiode?: boolean },
  ) { this.apply(); }
  get isOn() { return this.stuck ? this.stuck === 'closed' : this.closed; }
  apply() {
    const b = this.br, on = this.isOn, g0 = this.o.leakG ?? 1e-10;
    if (on) this.mode = 'on'; else if (this.mode === 'on') this.mode = 'off';
    const rc = 0.5;
    switch (this.mode) {
      case 'on': b.g = 1 / this.rOn; b.j = 0; break;
      case 'off': b.g = g0; b.j = 0; break;
      case 'cp': b.g = 1 / rc; b.j = -this.o.vClamp / rc; break;
      case 'cn': b.g = 1 / rc; b.j = this.o.vClamp / rc; break;
      case 'bd': b.g = 20; b.j = 0.8 * 20; break;
    }
    b.yr = on ? 1 / this.rOn : g0; b.yi = 0; b.jr = b.ji = 0;
  }
  iter(): boolean {
    const b = this.br, m = this.mode;
    let n = m;
    if (m === 'off') {
      if (this.o.bodyDiode && b.v < -0.8) n = 'bd';
      else if (SwitchEl.clampOk && b.v > this.o.vClamp) n = 'cp';
      else if (SwitchEl.clampOk && !this.o.bodyDiode && b.v < -this.o.vClamp) n = 'cn';
    } else if (m === 'cp' && b.i < 0) n = 'off';
    else if ((m === 'cn' || m === 'bd') && b.i > 0) n = 'off';
    if (n === m) return false;
    this.mode = n; this.apply();
    return true;
  }
  /** Returns true on the step a clamp event ends. */
  track(dt: number): boolean {
    if (this.mode === 'cp' || this.mode === 'cn') {
      this.joules += Math.abs(this.br.v * this.br.i) * dt;
      this.peakV = Math.max(this.peakV, Math.abs(this.br.v));
      return false;
    }
    if (this.joules > 0) { this.lastJ = this.joules; this.lastV = this.peakV; this.joules = this.peakV = 0; return true; }
    return false;
  }
  lastJ = 0; lastV = 0;
}

/** Winding with resistance and inductance. DC side is a backward-Euler companion, AC side is R + jwL. */
export class CoilEl {
  private i0 = 0;
  constructor(readonly br: Branch, readonly r: number, readonly l: number, readonly w: number) {}
  pre(dt: number, open = false) {
    const b = this.br;
    if (open) { b.open(); this.i0 = 0; return; }
    const x = this.w * this.l, m = this.r * this.r + x * x;
    b.g = 1 / (this.r + this.l / dt);
    b.j = b.g * (this.l / dt) * this.i0;
    b.yr = this.r / m; b.yi = -x / m;
  }
  post() { this.i0 = this.br.i; }
}

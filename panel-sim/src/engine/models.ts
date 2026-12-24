import type { Branch } from './network';
import { EARTH } from './network';
import { CoilEl, DiodeEl, SwitchEl } from './elements';
import { Model, type FaultMode } from './model';
import { pt100, tcEmf } from './sensors';
import { curveAt } from '../catalog/curve';

const TAU = 2 * Math.PI;

/* ------------------------------------------------------------------ Power */

/** Building supply: stiff phasor sources behind the available fault current, neutral bonded to earth. */
export class Mains extends Model {
  private L: { b: Branch; ph: number; id: string }[] = [];
  private r = 0.01;
  override temp = 25;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    const s = this.sim.project.supply, ids = s.phases === 3 ? ['L1', 'L2', 'L3'] : ['L1'];
    this.r = s.vll / Math.sqrt(3) / s.isc;
    this.L = ids.map((id, k) => ({ b: this.br(id, 'N'), ph: (-k * TAU) / 3, id }));
    this.br('N', 'G').ohm(0.005);
    this.brN(this.n('G'), EARTH).ohm(1e-4);
  }
  override pre() {
    const v = (this.sim.project.supply.vll / Math.sqrt(3)) * this.sim.mains.scale;
    for (const l of this.L) {
      const live = this.sim.mains.on && this.fault !== 'loss' + l.id;
      if (!live) { l.b.open(1e-9); continue; }
      l.b.g = l.b.yr = 1 / this.r; l.b.yi = 0;
      l.b.jr = (-v * Math.cos(l.ph)) / this.r; l.b.ji = (-v * Math.sin(l.ph)) / this.r;
    }
  }
  override get faults(): FaultMode[] { return this.L.map(l => ({ id: 'loss' + l.id, label: `Lose phase ${l.id}` })); }
  override get state() { return { on: this.sim.mains.on }; }
}

/** Thermal-magnetic breaker or fuse. The thermal element is a first-order I^2 accumulator. */
export class Ocpd extends Model {
  poles: Branch[];
  on = true; tripped = false;
  theta = 0;
  fuse: boolean;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.fuse = !!this.p.fuse;
    this.poles = Array.from({ length: this.p.poles ?? 1 }, (_, k) => this.br(String(2 * k + 1), String(2 * k + 2)));
  }
  get rating() { return this.p.amps as number; }
  get closed() { return this.on && !this.tripped; }
  override pre() {
    const r = this.p.r ?? 0.12 / Math.max(1, this.rating);
    for (const b of this.poles) this.closed ? b.ohm(r) : b.open(1e-10);
  }
  override post(dt: number) {
    const i = Math.max(...this.poles.map(b => b.irms)), x = i / this.rating;
    this.watts = this.poles.reduce((s, b) => s + (this.closed ? b.irms * b.vrms : 0), 0);
    this.heat(dt);
    if (!this.closed) { this.theta *= 1 - dt / 60; return; }
    const tau = this.p.tripTau ?? 60, lim = this.p.tripLevel ?? 1.44;
    this.theta += ((x * x - this.theta) * dt) / tau;
    if (x > (this.p.instant ?? 7.5) || this.theta > lim || this.fault === 'nuisance') {
      this.tripped = true;
      const how = x > (this.p.instant ?? 7.5) ? `short circuit, ${i.toFixed(0)} A` : `overload, ${i.toFixed(1)} A on a ${this.rating} A rating`;
      this.log('error', `${this.fuse ? 'Fuse blew' : 'Breaker tripped'}: ${this.fault === 'nuisance' ? 'injected trip' : how}`);
      if (i > (this.p.kaic ?? 10) * 1000) this.kill('ruptured', `Interrupted ${(i / 1000).toFixed(1)} kA, above its ${this.p.kaic} kA interrupting rating`);
    }
  }
  override act(v: any) {
    if (this.dead) return;
    if (this.fuse) { this.on = true; this.tripped = false; this.theta = 0; return; }
    const want = v === 'toggle' ? !this.closed : !!v;
    this.on = want; this.tripped = false;
  }
  override get state() { return { on: this.closed, tripped: this.tripped, amps: Math.max(...this.poles.map(b => b.irms)) }; }
  override get faults(): FaultMode[] { return [{ id: 'nuisance', label: this.fuse ? 'Blow the fuse' : 'Nuisance trip' }]; }
}

/** AC/DC switching supply: constant-power input, regulated output with current limit. */
export class Psu extends Model {
  private inp: Branch[]; private out: Branch;
  private mode: 'off' | 'cv' | 'cc' | 'blk' = 'off';
  private tUp = 0; private hold = 0; private tCc = 0; private hic = 0;
  dcok = false; iout = 0; vout = 0;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    // A three-phase supply is a delta load here. On two phases it carries on, at whatever share of full output its maker allows.
    this.inp = this.p.three ? [this.br('L1', 'L2'), this.br('L2', 'L3'), this.br('L3', 'L1')] : [this.br('L', 'N')]; this.out = this.br('+', '-');
    this.br('PE', this.p.three ? 'L1' : 'L').open(1e-9);
    if (this.p.outs2) { this.br('+', '+2').ohm(5e-4); this.br('-', '-2').ohm(5e-4); }
  }
  override pre(dt: number) {
    const vHi = Math.max(...this.inp.map(b => b.vac)), low = Math.min(...this.inp.map(b => b.vac)), lost = this.inp.length > 1 && low < 0.7 * vHi, vin = lost && this.p.twoPhase ? vHi : low, ok = !this.dead && this.fault !== 'dead' && vin > this.p.vinMin * 0.95;
    if (vHi > this.p.vinMax * 1.25) this.kill('overvoltage', `Input saw ${vHi.toFixed(0)} VAC; rated ${this.p.vinMin}-${this.p.vinMax} VAC`);
    if (ok) { this.tUp += dt; this.hold = this.p.holdMs / 1000; } else { this.hold -= dt; if (this.hold <= 0) this.tUp = 0; }
    this.lost = lost && ok; this.hic = Math.max(0, this.hic - dt);
    const run = this.tUp > (this.p.startMs ?? 500) / 1000 && this.hold > 0 && this.hic <= 0 && !this.dead;
    if (!run) this.mode = 'off'; else if (this.mode === 'off') this.mode = 'cv';
    this.setOut();
    const pout = this.vout * this.iout, pin = ok ? pout + this.loss(pout) : 0;
    const y = ok ? Math.max(pin / this.inp.reduce((s, b) => s + b.vac ** 2, 1), 1e-6) : 1e-8;
    for (const b of this.inp) {
      if (Math.abs(y - b.yr) > 0.02 * b.yr || !ok) { b.yr = y; b.yi = -y * Math.tan(Math.acos(this.p.pf ?? 0.95)); }
      b.g = 1e-8;
    }
  }
  private setOut() {
    const o = this.out, E = this.p.vset ?? this.p.vout, R = 0.008;
    o.yr = 1e-3; o.yi = 0.05;
    if (this.mode === 'cv') { o.g = 1 / R; o.j = -E / R; }
    else if (this.mode === 'cc') { o.g = this.p.droop ?? 1e-4; o.j = -(this.ilim + o.g * E); }
    else { o.g = 1e-6; o.j = 0; }
  }
  /** Heat at an output power: a small part that is always there, and the rest in step with the load, adding up to the maker's efficiency at full load. */
  private loss(pout: number) { const full = this.p.vout * this.p.iout, all = full * (1 / this.p.eff - 1), idle = Math.min(this.p.idleW ?? 1.5, 0.4 * all); return idle + (all - idle) * Math.min(2, pout / full); }
  private lost = false;
  get ilim() { return this.p.iout * (this.p.limit ?? 1.1) * (this.lost ? this.p.twoPhase ?? 1 : 1); }
  override iter() {
    const o = this.out, E = this.p.vset ?? this.p.vout, m = this.mode;
    if (m === 'cv' && -o.i > this.ilim) this.mode = 'cc';
    else if (m === 'cv' && o.i > 1e-3) this.mode = 'blk';
    else if (m === 'cc' && o.v > E) this.mode = 'cv';
    else if (m === 'blk' && o.v < E) this.mode = 'cv';
    else return false;
    this.setOut();
    return true;
  }
  override post(dt: number) {
    this.vout = Math.max(0, this.out.v); this.iout = this.mode === 'off' ? 0 : Math.max(0, -this.out.i);
    this.dcok = this.vout > 0.9 * this.p.vout && this.mode !== 'off';
    this.watts = this.mode === 'off' ? 0 : this.loss(this.vout * this.iout);
    this.heat(dt);
    if (this.mode === 'cc') {
      this.tCc += dt;
      this.log('warn', `Output in current limit at ${this.iout.toFixed(1)} A, voltage pulled down to ${this.vout.toFixed(1)} V`, 'cc');
      if ((this.p.ocp === 'hiccup' || (this.p.ocp === 'fold' && this.vout < 0.8 * this.p.vout)) && this.tCc > 0.1) { this.hic = 1.5; this.tCc = 0; }
    } else this.tCc = 0;
  }
  override get state() { return { on: this.dcok, volts: this.vout, amps: this.iout, limiting: this.mode === 'cc' }; }
  override get faults(): FaultMode[] { return [{ id: 'dead', label: 'Supply fails (no output)' }]; }
}

/** Two-winding control transformer as a symmetric nodal stamp. */
export class Transformer extends Model {
  private w: { b: Branch; k: number }[]; private mag: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    const N = this.p.vpri / this.p.vsec;
    const zs = (this.p.vsec ** 2 / this.p.va) * (this.p.zpu ?? 0.05), y = 1 / (zs * N * N);
    this.w = ([['H1', 'H2', y], ['X1', 'X2', y * N * N], ['H1', 'X1', y * N], ['H1', 'X2', -y * N], ['H2', 'X1', -y * N], ['H2', 'X2', y * N]] as const)
      .map(([p, q, k]) => ({ b: this.br(p, q), k }));
    this.mag = this.br('H1', 'H2');
    for (const { b, k } of this.w) { b.yr = k * 0.6; b.yi = -k * 0.8; }
    this.w[0].b.g = 1 / ((this.p.vpri ** 2 / this.p.va) * 0.03); this.w[1].b.g = 1 / ((this.p.vsec ** 2 / this.p.va) * 0.03);
    const ym = (0.08 * this.p.va) / this.p.vpri ** 2;
    this.mag.yr = ym * 0.3; this.mag.yi = -ym;
  }
  override post(dt: number) {
    this.watts = Math.max(0, this.w.reduce((s, x) => s + x.b.watts, 0) + this.mag.watts);
    this.heat(dt);
  }
}

/* --------------------------------------------------------------- Passives */

/** Terminal strip: poles 1..n, sides A and B, with optional jumper bars. */
export class Strip extends Model {
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    for (let k = 1; k <= this.p.poles; k++) this.br(`${k}A`, `${k}B`).ohm(5e-4);
    for (const grp of (this.p.jumpers ?? []) as number[][])
      for (let i = 1; i < grp.length; i++) this.br(`${grp[i - 1]}A`, `${grp[i]}A`).ohm(3e-4);
  }
  override post(dt: number) { this.watts = this.brs.reduce((s, b) => s + Math.abs(b.watts), 0); this.heat(dt); }
}

/** Distribution block: every hole on a pole is one lump of metal. */
export class Pdb extends Model {
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); for (const t of this.part.terms) if (t.id.length > 1) this.br(t.id[0], t.id).ohm(1e-4); }
  override post(dt: number) { this.watts = this.brs.reduce((s, b) => s + Math.abs(b.watts), 0); this.heat(dt); }
}

/** Ground bar bolted to the backplate: every terminal is the enclosure. */
export class GroundBar extends Model {
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    for (const t of this.part.terms) this.brN(this.n(t.id), this.sim.chassis).ohm(3e-4);
  }
}

/** Flyback diode. A junction cooked by overcurrent fuses into a short first, so whatever protects the supply has to clear it. */
export class DiodePart extends Model {
  private d: DiodeEl; private tHot = 0;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.d = new DiodeEl(this.br('A', 'K'), 0.8, 0.03); for (const x of ['A', 'K']) if (this.part.terms.some(t => t.id === `${x}2`)) this.br(x, `${x}2`).ohm(5e-4); }
  override iter() { return this.dead || this.fault === 'open' ? false : this.d.iter(); }
  override pre() { if (this.dead) this.d.br.ohm(0.03); else if (this.fault === 'open') this.d.br.open(); }
  override post(dt: number) {
    this.watts = Math.abs(this.d.br.watts); this.heat(dt);
    this.tHot = this.d.br.i > this.p.imax * 10 ? this.tHot + dt : 0;
    if (this.tHot > 0.02) this.kill('blown', `Diode carried ${this.d.br.i.toFixed(0)} A forward and shorted: it is fitted backwards across the supply`);
  }
  override get faults(): FaultMode[] { return [{ id: 'open', label: 'Diode open' }]; }
}

/** Generic two-wire load: HMI, network switch, fan, heater strip. */
export class Load extends Model {
  b: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.b = this.br('+', '-'); }
  get nominalR() { return this.p.volts ** 2 / this.p.wattsIn; }
  override pre() { this.dead ? this.b.open() : this.b.ohm(this.nominalR); }
  override post(dt: number) {
    const x = this.b.vrms / this.p.volts;
    if (x > 1.6) this.kill('overvoltage', `${this.b.vrms.toFixed(0)} V applied to a ${this.p.volts} V device`);
    if (this.p.polarised && this.b.v < -3) this.kill('reversed', `Supply polarity reversed (${this.b.v.toFixed(1)} V)`);
    this.watts = this.b.watts; this.heat(dt);
  }
  get running() { return !this.dead && this.b.vrms > 0.7 * this.p.volts; }
  override get state() { return { on: this.running, volts: this.b.vrms }; }
}

/* ------------------------------------------------------------ Coils & contacts */

export class Contact {
  sw: SwitchEl;
  ops = 0; private tClose = 1;
  constructor(private m: Model, br: Branch, readonly type: 'no' | 'nc', readonly o: { amps: number; weld?: number; dcBreak?: number; r?: number; leakG?: number }) {
    this.sw = new SwitchEl(br, o.r ?? 0.01, { vClamp: 350, ...(o.leakG ? { leakG: o.leakG } : {}) });
    this.sw.closed = type === 'nc'; this.sw.apply();
  }
  drive(energised: boolean) {
    const want = this.type === 'no' ? energised : !energised;
    if (want === this.sw.closed) return;
    if (!want && !this.sw.stuck) {
      const i = Math.abs(this.sw.br.i);
      if (i > (this.o.dcBreak ?? this.o.amps)) this.m.log('warn', `Contact opened ${i.toFixed(1)} A DC, above its ${this.o.dcBreak ?? this.o.amps} A DC breaking rating`, 'dcbreak');
    }
    this.sw.closed = want; this.sw.apply(); this.ops++; if (want) this.tClose = 0;
  }
  post(dt: number) {
    const i = this.sw.br.irms;
    if (this.tClose < 0.02) {
      this.tClose += dt;
      if (this.sw.isOn && i > (this.o.weld ?? this.o.amps * 20) && !this.sw.stuck) {
        this.sw.stuck = 'closed'; this.m.log('error', `Contact welded shut: closed onto ${i.toFixed(0)} A`, 'weld');
      }
    }
    if (this.sw.track(dt) && this.sw.lastJ > 0.02)
      this.m.log('warn', `Contact arced breaking an inductive load: ${this.sw.lastV.toFixed(0)} V, ${(this.sw.lastJ * 1000).toFixed(0)} mJ. Fit a suppressor at the coil`, 'arc');
  }
  get watts() { return this.sw.isOn ? this.sw.br.irms ** 2 * this.sw.rOn : 0; }
}

/** Shared electromagnet: relay, contactor and valve coils. */
export class Magnet {
  coil: CoilEl; diode?: DiodeEl; iNom: number; x = 0; pulled = false; private burn = 0; open = false;
  private chatter = 0;
  constructor(private m: Model, br: Branch, dBr: Branch | null) {
    const p = m.p, w = m.sim.w;
    let r: number, l: number;
    if (p.coil === 'ac') { const z = p.coilV ** 2 / p.coilVA; r = z * 0.35; l = (z * 0.937) / w; this.iNom = p.coilV / z; }
    else { r = p.coilV ** 2 / p.coilW; l = r * (p.coilTau ?? 0.012); this.iNom = p.coilV / r; }
    this.coil = new CoilEl(br, r, l, w);
    if (dBr) this.diode = new DiodeEl(dBr);
  }
  pre(dt: number) { this.coil.pre(dt, this.open); }
  iter() { return this.diode?.iter() ?? false; }
  post(dt: number) {
    this.coil.post();
    const p = this.m.p, b = this.coil.br, dc = Math.abs(b.i) / this.iNom, ac = b.iac / this.iNom;
    const acCoil = p.coil === 'ac', drive = acCoil ? Math.max(ac, dc) : dc;
    if (!acCoil && ac > 0.15 && dc < 0.5) {
      this.chatter += dt; this.pulled = Math.floor(this.chatter * 120) % 2 === 0;
      this.m.log('error', `DC coil is being fed AC (${b.vac.toFixed(0)} V): it buzzes and overheats`, 'accoil');
    } else {
      if (drive >= (p.pick ?? 0.72)) this.pulled = true;
      if (drive <= (p.drop ?? 0.15)) this.pulled = false;
    }
    const t = (this.pulled ? p.tOn ?? 10 : p.tOff ?? 5) / 1000;
    this.x = Math.max(0, Math.min(1, this.x + ((this.pulled ? 1 : -1) * dt) / t));
    const pr = b.irms ** 2 * this.coil.r / (this.iNom ** 2 * this.coil.r);
    this.burn = Math.max(0, this.burn + (pr - 2) * dt);
    if (this.burn > 5 && !this.open) {
      this.open = true;
      this.m.kill('coil burnt', `Coil burnt out: ${b.vrms.toFixed(0)} V on a ${p.coilV} V ${acCoil ? 'AC' : 'DC'} coil`);
    }
  }
  get watts() { return this.coil.br.irms ** 2 * this.coil.r; }
}

export class Relay extends Model {
  mag: Magnet; contacts: Contact[];
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    const sup = this.p.supp === 'diode';
    this.mag = new Magnet(this, this.br('A1', 'A2'), sup ? this.br('A2', 'A1') : null);
    this.contacts = (this.p.contacts as { a: string; b: string; t: 'no' | 'nc'; amps?: number; dcBreak?: number }[]).map(c =>
      new Contact(this, this.br(c.a, c.b), c.t, { amps: c.amps ?? this.p.amps, weld: this.p.weld, dcBreak: c.dcBreak ?? this.p.dcBreak, r: this.p.rContact }));
    this.tau = 600;
  }
  override pre(dt: number) {
    this.mag.pre(dt);
    const on = this.fault === 'stuckOpen' ? false : this.mag.x > 0.5;
    // Positively guided contacts: while a power pole is welded, a normally closed one cannot close.
    const held = this.p.linked && this.contacts.some(c => c.type === 'no' && c.sw.stuck === 'closed');
    for (const c of this.contacts) c.drive(on || (held && c.type === 'nc'));
  }
  override iter() { let ch = this.mag.iter(); for (const c of this.contacts) ch = c.sw.iter() || ch; return ch; }
  override post(dt: number) {
    this.mag.post(dt);
    for (const c of this.contacts) c.post(dt);
    if (this.mag.diode && this.mag.diode.br.i > 5) this.kill('diode blown', 'Suppression diode shorted the output: A1/A2 polarity is reversed on a relay with a built-in diode');
    this.watts = this.mag.watts + this.contacts.reduce((s, c) => s + c.watts, 0);
    this.heat(dt);
  }
  override setFault(id: string | null) {
    super.setFault(id);
    this.mag.open = id === 'coilOpen' || !!this.dead;
    const no = this.contacts.filter(c => c.type === 'no');
    for (const c of this.contacts) { c.sw.stuck = null; c.sw.apply(); }
    if (id === 'weld') { no[0].sw.stuck = 'closed'; no[0].sw.apply(); }
    if (id === 'weldAll') for (const c of no) { c.sw.stuck = 'closed'; c.sw.apply(); }
  }
  get welded() { return this.contacts.some(c => c.sw.stuck === 'closed'); }
  override get state() { return { on: this.mag.x > 0.5, x: this.mag.x, welded: this.welded, ops: this.contacts[0]?.ops ?? 0 }; }
  override get faults(): FaultMode[] {
    return [{ id: 'weldAll', label: 'Main contacts welded' }, { id: 'weld', label: 'One pole welded' }, { id: 'coilOpen', label: 'Coil open' }, { id: 'stuckOpen', label: 'Will not pull in' }];
  }
}

/** Motor overload relay, trip class 10A. Fuji gives the loss as volt-amps per pole at the dial setting; the time constant fits the cold curve in its catalogue. */
export class Overload extends Model {
  heaters: Branch[]; nc: Contact; no: Contact; theta = 0; tripped = false;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.heaters = [['1', '2'], ['3', '4'], ['5', '6']].map(([x, y]) => this.br(x, y).ohm((this.p.va ?? 1.7) / Math.max(0.5, this.p.fla ** 2)));
    this.nc = new Contact(this, this.br('95', '96'), 'nc', { amps: 5 });
    this.no = new Contact(this, this.br('97', '98'), 'no', { amps: 5 });
  }
  override pre() { this.nc.drive(this.tripped); this.no.drive(this.tripped); }
  override iter() { return [this.nc.sw.iter(), this.no.sw.iter()].some(Boolean); }
  override post(dt: number) {
    const i = this.heaters.map(b => b.irms), hi = Math.max(...i), lo = Math.min(...i), x = hi / this.p.fla;
    const loss = hi > 0.3 * this.p.fla && lo < 0.3 * hi;
    this.theta += ((x * x * (loss ? 1.6 : 1) - this.theta) * dt) / (this.p.tripTau ?? 145);
    if (!this.tripped && this.theta > 1.32) { this.tripped = true; this.log('error', `Overload tripped at ${hi.toFixed(1)} A (set to ${this.p.fla} A)${loss ? ', phase loss' : ''}`); }
    this.watts = this.heaters.reduce((s, b) => s + b.watts, 0); this.heat(dt);
  }
  override act() { if (this.theta < 1) this.tripped = false; else this.log('info', 'Overload is still too hot to reset'); }
  override get state() { return { tripped: this.tripped, on: !this.tripped, load: this.theta }; }
  override get faults(): FaultMode[] { return [{ id: 'nctrip', label: 'Trip contact opens' }]; }
  override setFault(id: string | null) { super.setFault(id); if (id === 'nctrip') this.tripped = true; }
}

/** Dual-channel safety relay with monitored reset. */
export class SafetyRelay extends Model {
  private sup: Branch; private s12: Branch; private s22: Branch; private s34: Branch; private outs: Contact[];
  on = false; ch1 = false; ch2 = false; private armed = false; private tMove = 0; private mustCycle = false; private rst = false; private tDis = 0; private src: Branch[];
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.sup = this.br('A1', 'A2').ohm(24 ** 2 / this.p.coilW);
    this.src = [this.br('A1', 'S11').ohm(60), this.br('A1', 'S33').ohm(60)];
    this.br('S21', 'A2').ohm(60);
    this.s12 = this.br('S12', 'A2').ohm(750); this.s22 = this.br('A1', 'S22').ohm(750); this.s34 = this.br('S34', 'A2').ohm(4700);
    this.outs = (this.p.contacts as any[]).map(c => new Contact(this, this.br(c.a, c.b), c.t, { amps: this.p.amps, dcBreak: this.p.dcBreak }));
  }
  override pre() { for (const c of this.outs) c.drive(this.on); }
  override iter() { let ch = false; for (const c of this.outs) ch = c.sw.iter() || ch; return ch; }
  override post(dt: number) {
    for (const c of this.outs) c.post(dt);
    // 24 V nominal, 0.9 to run; each channel needs about 20 V at the relay, so a long or corroded E-stop loop really does drop it out.
    const pw = this.sup.v > 0.9 * 24;
    this.ch1 = pw && this.s12.v > this.vMin; this.ch2 = pw && this.s22.v > this.vMin;
    const r = pw && this.s34.v > 11, edge = this.p.reset === 'auto' ? r : this.rst && !r;
    this.rst = r;
    if (!this.ch1 && !this.ch2) this.mustCycle = false;
    if (this.ch1 !== this.ch2 && pw) { this.tDis += dt; if (this.tDis > 0.5 && !this.mustCycle) { this.mustCycle = true; this.log('error', 'Safety channels disagree: locked out until both channels open', 'disc'); } } else this.tDis = 0;
    if (!(this.ch1 && this.ch2)) this.armed = false;
    else if (!this.armed && !this.on && edge && !this.mustCycle) {
      if (this.fault === 'weld') this.log('error', 'Reset refused: internal monitoring found a welded contact. Replace the safety relay', 'monitor'); else this.armed = true;
    }
    this.tMove = this.armed === this.on ? 0 : this.tMove + dt * 1000;
    if (this.tMove >= (this.armed ? this.p.tOn : this.p.tOff)) { this.on = this.armed; this.tMove = 0; }
    if (this.p.i2) { const sq = this.outs.filter(c => c.type === 'no').reduce((s, c) => s + c.sw.br.irms ** 2, 0), lim = curveAt(this.p.i2, this.tAmb); if (sq > lim) this.log('warn', `Its contacts carry too much together: the squares add up to ${sq.toFixed(0)} A², and ${lim.toFixed(0)} A² is the limit at ${this.tAmb.toFixed(0)} °C`, 'i2'); }
    this.watts = this.sup.watts; this.heat(dt);
  }
  private get vMin() { return this.p.vCh ?? 20; }
  // Each output is two force-guided contacts in series, so one weld cannot hold it closed. It is caught at the next reset instead.
  override get state() { return { on: this.on, ch1: this.ch1, ch2: this.ch2, lockout: this.mustCycle }; }
  override get faults(): FaultMode[] { return [{ id: 'weld', label: 'One internal contact welded' }]; }
}

/** Panel operators and field switches: pushbutton, selector, E-stop, limit, door switch. */
export class Operator extends Model {
  contacts: Contact[]; on = false;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.on = !!this.p.start;
    this.contacts = (this.p.contacts as any[]).map(c => new Contact(this, this.br(c.a, c.b), c.t, { amps: this.p.amps ?? 10, dcBreak: this.p.dcBreak ?? 2.5 }));
  }
  override pre() { for (const c of this.contacts) c.drive(this.on); }
  override iter() { let ch = false; for (const c of this.contacts) ch = c.sw.iter() || ch; return ch; }
  override post(dt: number) { for (const c of this.contacts) c.post(dt); }
  override act(v: any) { this.on = v === 'toggle' ? !this.on : !!v; }
  override setFault(id: string | null) {
    super.setFault(id);
    this.contacts.forEach((c, i) => { c.sw.stuck = id === 'weld' && i === 0 ? 'closed' : id === 'open' && i === 0 ? 'open' : null; c.sw.apply(); });
  }
  override get state() { return { on: this.on }; }
  override get faults(): FaultMode[] { return [{ id: 'weld', label: 'Contact 1 stuck closed' }, { id: 'open', label: 'Contact 1 stuck open' }]; }
}

/** Main disconnect: load-break poles with no protection of their own. */
export class Disconnect extends Model {
  poles: Branch[]; on = true; private i2 = 0;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.poles = [1, 3, 5].map(k => this.br(`${k}`, `${k + 1}`)); }
  override pre() { this.poles.forEach((b, i) => (this.on && !(this.fault === 'pole' && i === 0) ? b.ohm(0.001) : b.open(1e-10))); }
  override post(dt: number) {
    const i = Math.max(...this.poles.map(b => b.irms));
    // Both Socomec sheets take 1 % off for each degree above 40.
    const lim = this.p.amps * (1 - 0.01 * Math.max(0, this.tAmb - 40));
    // It is heat that harms it, so a motor starting does not count. The minute is a usual time for a switch this size, not from its sheet.
    this.i2 += (i * i - this.i2) * (dt / 60); const hot = Math.sqrt(this.i2);
    if (hot > lim * 1.05) this.log('warn', `Disconnect carries ${hot.toFixed(0)} A; it is good for ${lim.toFixed(0)} A at ${this.tAmb.toFixed(0)} °C`, 'oc');
    this.watts = this.poles.reduce((s, b) => s + b.irms ** 2 * 0.001, 0); this.heat(dt);
  }
  override act(v: any) { this.on = v === 'toggle' ? !this.on : !!v; }
  override get state() { return { on: this.on }; }
  override get faults(): FaultMode[] { return [{ id: 'pole', label: 'First pole open' }]; }
}

/** Snap-action limit driven by a process value: high-limit thermostat, pressure switch, float. */
export class ProcSwitch extends Model {
  c: Contact; tripped = false;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.c = new Contact(this, this.br('1', '2'), this.p.ct ?? 'nc', { amps: this.p.amps ?? 10 }); }
  override pre() {
    const v = this.sense ?? this.sim.procs.get(this.p.proc)?.v ?? 25;
    if (v >= this.p.trip) { if (!this.tripped) this.log('warn', `Limit switch opened at ${v.toFixed(0)}`, 'trip'); this.tripped = true; }
    else if (!this.p.manual && v < this.p.trip - (this.p.hyst ?? 5)) this.tripped = false;
    this.c.drive(this.tripped);
  }
  override iter() { return this.c.sw.iter(); }
  override post(dt: number) { this.c.post(dt); }
  override act() { this.tripped = false; }
  override setFault(id: string | null) { super.setFault(id); this.c.sw.stuck = id === 'weld' ? 'closed' : null; this.c.sw.apply(); }
  override get state() { return { on: !this.tripped, tripped: this.tripped }; }
  override get faults(): FaultMode[] { return [{ id: 'weld', label: 'Contact stuck closed' }]; }
}

/* ------------------------------------------------------- Solid state relays */

/** Input stage: roughly constant current above the turn-on voltage, LED blocks reverse. */
class SsrInput {
  private cc = false; drive = false;
  constructor(readonly br: Branch, readonly p: Record<string, any>) { this.set(); }
  private set() {
    const { iin, von } = this.p;
    if (this.cc) { this.br.g = 1e-5; this.br.j = iin - von * 1e-5; } else { this.br.g = iin / von; this.br.j = 0; }
    this.br.yr = iin / von / 4;
  }
  iter() {
    const v = this.br.v, cc = v > this.p.von * (this.cc ? 0.999 : 1.001);
    if (cc === this.cc) return false;
    this.cc = cc; this.set(); return true;
  }
  post() {
    if (this.br.v >= this.p.von) this.drive = true;
    if (this.br.v <= this.p.voff) this.drive = false;
  }
}

export class SsrAc extends Model {
  private inp: SsrInput; out: Branch;
  on = false; hot = false; private tPend = 0; private ron = 0.05;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.inp = new SsrInput(this.br('A1', 'A2'), this.p);
    this.out = this.br('L1', 'T1');
    this.rth = this.p.rjc + (this.p.heatsink ?? this.p.rBare);
    this.tau = 120;
  }
  override pre(dt: number) {
    const b = this.out;
    const want = this.fault === 'short' || this.dead === 'shorted' ? true : this.fault === 'open' || this.dead === 'open' || this.hot ? false : this.inp.drive;
    if (want !== this.on) {
      // Zero-cross parts turn on at the next voltage zero; every thyristor turns off at the next current zero.
      this.tPend += dt;
      const half = 0.5 / this.sim.hz, atZero = this.sim.t % half < dt;
      const dcHeld = this.on && Math.abs(b.i) > 0.05;
      if (dcHeld && !want) this.log('error', `Output will not turn off: a triac/SCR SSR latches on DC (${Math.abs(b.i).toFixed(1)} A still flowing). Use a DC-output SSR`, 'dclatch');
      else if (!want ? atZero : !this.p.zeroCross || atZero) { this.on = want; this.tPend = 0; }
    } else this.tPend = 0;
    if (this.on) {
      const i = Math.max(b.irms, 1e-4), r = Math.max(this.p.ront, this.p.vf / i);
      if (Math.abs(r - this.ron) > 0.02 * this.ron) this.ron = r;
      b.g = b.yr = 1 / Math.min(this.ron, 5e3); b.yi = 0;
    } else { b.g = 1e-9; b.yr = 1e-9; b.yi = this.p.leak / this.p.vmax; }
  }
  override iter() {
    let ch = this.inp.iter();
    if (this.on) {
      const i = Math.max(this.out.irms, 1e-4), r = Math.min(5e3, Math.max(this.p.ront, this.p.vf / i));
      if (Math.abs(r - this.ron) > 0.15 * this.ron) { this.ron = Math.sqrt(r * this.ron); this.out.g = this.out.yr = 1 / this.ron; ch = true; }
    }
    return ch;
  }
  override post(dt: number) {
    this.inp.post();
    const i = this.out.irms, v = this.out.vrms;
    if (this.inp.br.v > this.p.vinMax * 1.3 || this.inp.br.vac > this.p.vinMax * 1.3) this.kill('open', `Control input saw ${this.inp.br.vrms.toFixed(0)} V; rated ${this.p.vinMin}-${this.p.vinMax} VDC`);
    this.watts = this.on ? Math.min(v * i, (this.p.vf + this.p.ront * i) * i) : 0;
    this.heat(dt);
    // Some units watch their own temperature: they switch off when too hot and come back once cool. The 15 °C between is typical.
    if (this.p.selfGuard) { if (!this.hot && this.temp > 125) { this.hot = true; this.log('error', `Too hot at ${i.toFixed(1)} A: its own thermal guard switched the output off`, 'hot'); } else if (this.hot && this.temp < 110) this.hot = false; }
    if (!this.dead) {
      if (this.temp > 130) this.kill('shorted', `Junction passed 130 °C at ${i.toFixed(1)} A: failed shorted, the load is now permanently on`);
      else if (i > this.p.itsm) this.kill('shorted', `Surge of ${i.toFixed(0)} A exceeded the ${this.p.itsm} A one-cycle rating: failed shorted`);
      else if (!this.on && v > this.p.vmax * 1.5) this.kill('shorted', `Blocking ${v.toFixed(0)} V, above its ${this.p.vmax} V rating`);
    }
    if (this.on && this.inp.drive && i > 1e-3 && i < this.p.imin) this.log('warn', `Load current ${(i * 1000).toFixed(0)} mA is below the ${this.p.imin * 1000} mA minimum: the output may misfire`, 'imin');
  }
  override get state() { return { on: this.on, led: this.inp.drive, amps: this.out.irms, tj: this.temp }; }
  override get faults(): FaultMode[] { return [{ id: 'short', label: 'Output failed shorted' }, { id: 'open', label: 'Output failed open' }]; }
}

export class SsrDc extends Model {
  private inp: SsrInput; sw: SwitchEl;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.inp = new SsrInput(this.br('A1', 'A2'), this.p);
    this.sw = new SwitchEl(this.br('+', '-'), this.p.ron, { vClamp: this.p.vmax * 1.15, bodyDiode: true, leakG: this.p.leak / this.p.vmax });
    this.rth = this.p.rjc + (this.p.heatsink ?? this.p.rBare); this.tau = 120;
  }
  override pre() { this.sw.closed = this.inp.drive; this.sw.stuck = this.fault === 'short' || this.dead === 'shorted' ? 'closed' : this.fault === 'open' || this.dead === 'open' ? 'open' : null; this.sw.apply(); }
  override iter() { const a = this.inp.iter(); return this.sw.iter() || a; }
  override post(dt: number) {
    this.inp.post();
    const b = this.sw.br, i = b.irms;
    if (this.inp.br.vrms > this.p.vinMax * 1.3) this.kill('open', `Control input saw ${this.inp.br.vrms.toFixed(0)} V; rated ${this.p.vinMin}-${this.p.vinMax} VDC`);
    this.watts = this.sw.isOn ? i * i * this.p.ron : 0; this.heat(dt);
    if (this.temp > 130) this.kill('shorted', `Junction passed 130 °C at ${i.toFixed(1)} A: failed shorted`);
    if (i > this.p.itsm) this.kill('shorted', `Surge of ${i.toFixed(0)} A exceeded the ${this.p.itsm} A rating: failed shorted`);
    if (b.vac > 20) this.kill('shorted', `AC (${b.vac.toFixed(0)} V) applied to a DC-output SSR`);
    if (this.sw.track(dt)) {
      const mj = this.sw.lastJ * 1000;
      this.log('warn', `Turn-off kick reached ${this.sw.lastV.toFixed(0)} V and put ${mj.toFixed(0)} mJ into the output. Fit a flyback diode at the load`, 'kick');
      if (mj > this.p.eas) this.kill('shorted', `Avalanche energy ${mj.toFixed(0)} mJ exceeded ${this.p.eas} mJ: failed shorted`);
    }
    if (this.sw.mode === 'bd' && Math.abs(b.i) > 0.5) this.log('error', 'Output polarity reversed: current flows through the body diode and cannot be switched off', 'rev');
  }
  override get state() { return { on: this.sw.isOn, led: this.inp.drive, amps: this.sw.br.irms, tj: this.temp }; }
  override get faults(): FaultMode[] { return [{ id: 'short', label: 'Output failed shorted' }, { id: 'open', label: 'Output failed open' }]; }
}

/* --------------------------------------------------------------- Field loads */

export class Lamp extends Model {
  private seg: { b: Branch; id: string }[]; glow: Record<string, number> = {};
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.seg = ((this.p.segs ?? [['X1', 'X2', 'on']]) as string[][]).map(([x, y, id]) => ({ b: this.br(x, y).ohm(this.p.volts ** 2 / this.p.wattsIn), id }));
  }
  override post(dt: number) {
    for (const s of this.seg) {
      if (this.dead) { s.b.open(); this.glow[s.id] = 0; continue; }
      if (s.b.vrms > 1.7 * this.p.volts) this.kill('burnt', `${s.b.vrms.toFixed(0)} V applied to a ${this.p.volts} V lamp`);
      this.glow[s.id] = Math.max(0, Math.min(1.2, (s.b.vrms / this.p.volts - 0.25) / 0.75));
    }
    this.watts = this.seg.reduce((q, s) => q + s.b.watts, 0); this.heat(dt);
  }
  override get state() { const o: Record<string, any> = {}; for (const k in this.glow) o[k] = this.glow[k] > 0.4; return o; }
}

export class Heater extends Model {
  b: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.b = this.br('1', '2'); this.brN(this.n('PE'), this.n('1')).open(1e-8); }
  override pre() { this.dead || this.fault === 'open' ? this.b.open(1e-9) : this.b.ohm(this.p.volts ** 2 / this.p.wattsIn); }
  override post() {
    this.watts = this.b.watts;
    const pr = this.sim.procs.get(this.p.proc);
    if (pr) { pr.q += this.watts; this.temp = this.sense ?? pr.v + this.watts * (this.p.sheath ?? 0.06); }
    if (this.temp > (this.p.tBurn ?? 760)) this.kill('burnt', `Heater sheath reached ${this.temp.toFixed(0)} °C and burnt out`);
  }
  get energised() { return this.watts > 0.05 * this.p.wattsIn; }
  override get state() { return { on: this.energised, watts: this.watts }; }
  override get faults(): FaultMode[] { return [{ id: 'open', label: 'Element open' }]; }
}

/** Three-phase induction motor: per-phase equivalent circuit, torque from sequence voltages. */
export class Motor extends Model {
  ph: Branch[]; w = 0; private star: number; dir = 1;
  /** Set when a machine's physics works out the speed. The motor then only makes torque. */ shaft: { w: number } | null = null; private v1 = 0; private v2 = 0;
  private z: { r1: number; x1: number; r2: number; x2: number; xm: number }; private ws: number;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.star = this.node();
    this.ph = ['T1', 'T2', 'T3'].map(t => this.brN(this.n(t), this.star));
    this.brN(this.n('PE'), this.star).open(1e-8);
    const vph = this.p.volts / Math.sqrt(3), zl = vph / (this.p.lra * this.p.fla);
    this.z = { r1: 0.25 * zl, x1: 0.45 * zl, r2: 0.25 * zl, x2: 0.45 * zl, xm: 2 * (vph / this.p.fla) };
    this.ws = ((TAU * this.sim.hz) / this.p.poles) * 2;
    this.tau = 900;
  }
  private zin(s: number) {
    const { r1, x1, r2, x2, xm } = this.z, a = r2 / Math.max(Math.abs(s), 1e-7);
    // (a + jx2) || jxm
    const d = a * a + (x2 + xm) ** 2, zr = (a * xm * xm) / d, zi = (xm * (a * a + x2 * (x2 + xm))) / d;
    return { r: r1 + zr, x: x1 + zi, rag: zr };
  }
  override pre() {
    const s = 1 - Math.abs(this.w) / this.ws, z = this.zin(s), m = z.r * z.r + z.x * z.x;
    const yr = z.r / m, yi = -z.x / m;
    for (const b of this.ph) {
      if (this.dead || this.fault === 'open') { b.open(1e-9); continue; }
      if (Math.abs(yr - b.yr) + Math.abs(yi - b.yi) > 0.01 * (b.yr + Math.abs(b.yi))) { b.yr = yr; b.yi = yi; }
      b.g = 1 / this.z.r1;
    }
  }
  override post(dt: number) {
    const [A, B, C] = this.ph, h = Math.sqrt(3) / 2;
    const rot = (s: number) => [
      (A.vr + (-0.5 * B.vr - s * h * B.vi) + (-0.5 * C.vr + s * h * C.vi)) / 3,
      (A.vi + (-0.5 * B.vi + s * h * B.vr) + (-0.5 * C.vi - s * h * C.vr)) / 3];
    const v1 = Math.hypot(...(rot(1) as [number, number])), v2 = Math.hypot(...(rot(-1) as [number, number]));
    this.v1 = v1; this.v2 = v2; const te = this.torque(this.w);
    const wr = this.ws * 0.965, tr = (this.p.hp * 746) / wr, x = this.w / wr;
    const jam = this.fault === 'jam';
    const tl = jam ? 0 : tr * (this.p.load ?? 0.7) * (0.15 * Math.tanh(x * 20) + 0.85 * x * Math.abs(x));
    const J = this.p.inertia ?? (tr * 0.35) / wr;
    this.w = this.shaft ? this.shaft.w : jam ? 0 : this.w + ((te - tl) / J) * dt;
    if (!this.shaft && Math.abs(this.w) < 0.5 && Math.abs(te) < 0.01 * tr) this.w = 0;
    this.dir = Math.sign(this.w) || this.dir;
    const pin = this.ph.reduce((s, b) => s + b.watts, 0);
    this.watts = Math.max(0, pin - te * this.w);
    this.rth = 100 / (this.p.hp * 746 * 0.25); this.heat(dt);
    if (this.temp > 200) this.kill('burnt', `Winding passed 200 °C: motor burnt out (${this.amps.toFixed(1)} A, ${this.p.fla} A nameplate)`);
    const pr = this.sim.procs.get(this.p.proc); if (pr) pr.pump += Math.max(0, this.w / wr);
  }
  /** Shaft torque at any speed, with the voltage it has now. */
  torque(w: number) {
    if (this.dead || this.fault === 'open') return 0; const part = (v: number, s: number) => { const z = this.zin(s); return (Math.sign(s || 1) * ((3 * v * v) / (z.r * z.r + z.x * z.x)) * z.rag) / this.ws; };
    return part(this.v1, 1 - w / this.ws) - part(this.v2, 1 + w / this.ws);
  }
  get amps() { return Math.max(...this.ph.map(b => b.irms)); }
  get energised() { return this.amps > 0.1 * this.p.fla; }
  override get state() { return { on: this.energised, rpm: (this.w * 60) / TAU, amps: this.amps }; }
  override get faults(): FaultMode[] { return [{ id: 'jam', label: 'Shaft jammed' }, { id: 'open', label: 'Winding open' }]; }
}

export class Valve extends Model {
  mag: Magnet;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.mag = new Magnet(this, this.br('1', '2'), null); }
  override pre(dt: number) { this.mag.pre(dt); }
  override post(dt: number) {
    this.mag.post(dt); this.watts = this.mag.watts; this.heat(dt);
    const pr = this.sim.procs.get(this.p.proc);
    if (pr) { if (this.p.role === 'vent') pr.vent += this.open; else pr.fill += this.open; }
  }
  /** Port opening 0..1. A normally-open vent dumps when it loses power, the fail-safe choice. */
  get open() { const x = this.fault === 'stuckOpen' ? 1 : this.fault === 'stuckClosed' ? 0 : this.p.no ? 1 - this.mag.x : this.mag.x; return x; }
  get energised() { return this.mag.pulled; }
  override setFault(id: string | null) { super.setFault(id); this.mag.open = id === 'coilOpen' || !!this.dead; }
  override get state() { return { on: this.mag.pulled, open: this.open > 0.5, x: this.open }; }
  override get faults(): FaultMode[] { return [{ id: 'stuckOpen', label: 'Stuck open' }, { id: 'stuckClosed', label: 'Stuck closed' }, { id: 'coilOpen', label: 'Coil open' }]; }
}

/* ------------------------------------------------------------------ Sensors */

/** A probe takes time to warm through. `tau` is how long it takes to follow 63 % of a step, from its sheet. */
class Probe extends Model {
  protected feel(dt: number) { const v = this.sense ?? this.sim.procs.get(this.p.proc)?.v ?? this.sim.ambient; this.temp = this.sim.t < 0.05 || !this.p.tau ? v : this.temp + (v - this.temp) * (1 - Math.exp(-dt / this.p.tau)); return this.temp; }
  override get state() { return { t: this.temp }; }
}

export class Thermocouple extends Probe {
  private b: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.b = this.br('+', '-'); }
  override pre(dt: number) {
    const t = this.feel(dt), r = 12;
    if (this.fault === 'open') { this.b.open(1e-10); return; }
    const e = this.fault === 'short' ? 0 : (tcEmf(this.p.tc, t) - tcEmf(this.p.tc, this.sim.tEnc)) / 1000;
    this.b.g = this.b.yr = 1 / r; this.b.j = -e / r;
  }
  override get faults(): FaultMode[] { return [{ id: 'open', label: 'Junction open' }, { id: 'short', label: 'Leads pinched short' }]; }
}

export class Rtd extends Probe {
  private b: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.b = this.br('A', 'B'); this.br('B', 'B2').ohm(0.01); if (this.part.terms.some(t => t.id === 'A2')) this.br('A', 'A2').ohm(0.01); }
  override pre(dt: number) { this.feel(dt); this.fault === 'open' ? this.b.open() : this.b.ohm(pt100(this.temp)); }
  override get faults(): FaultMode[] { return [{ id: 'open', label: 'Element open' }]; }
}

/** Two-wire loop-powered transmitter: a current sink with a minimum operating voltage. */
export class Xmtr extends Model {
  private b: Branch; ma = 4; private lin = true;
  constructor(...a: ConstructorParameters<typeof Model>) { super(...a); this.b = this.br('+', '-'); this.set(); }
  private set() {
    const i = this.ma / 1000;
    if (this.lin) { this.b.g = i / this.p.vMinLoop; this.b.j = 0; } else { this.b.g = 1e-7; this.b.j = i; }
    this.b.yr = 1e-7;
  }
  override pre() {
    const v = this.sense ?? this.sim.procs.get(this.p.proc)?.v ?? 0;
    this.ma = this.fault === 'low' ? 3.5 : this.fault === 'high' ? 21.5 : Math.max(3.8, Math.min(20.5, 4 + (16 * (v - this.p.lo)) / (this.p.hi - this.p.lo)));
    if (this.fault === 'open') this.b.open(); else this.set();
  }
  override iter() {
    if (this.fault === 'open') return false;
    const lin = this.b.v < this.p.vMinLoop;
    if (lin === this.lin) return false;
    this.lin = lin; this.set(); return true;
  }
  override post() {
    if (this.b.v > 2 && this.lin && this.sim.t > 1) this.log('warn', `Only ${this.b.v.toFixed(1)} V across the transmitter; it needs ${this.p.vMinLoop} V to regulate`, 'loop');
  }
  override get state() { return { ma: this.ma, volts: this.b.v }; }
  override get faults(): FaultMode[] { return [{ id: 'low', label: 'Fails low (3.5 mA)' }, { id: 'high', label: 'Fails high (21.5 mA)' }, { id: 'open', label: 'Loop open' }]; }
}

/** Three-wire inductive sensor. PNP sources from brown; NPN sinks to blue. */
export class Prox extends Model {
  private sup: Branch; sw: SwitchEl; target = false; private ang = 0;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.sup = this.br('BN', 'BU').ohm(24 / 0.01);
    this.sw = new SwitchEl(this.p.out === 'pnp' ? this.br('BN', 'BK') : this.br('BK', 'BU'), 6, { vClamp: 60, leakG: 1e-6 });
  }
  override pre(dt: number) {
    const m = this.sim.models.get(this.p.link);
    if (m instanceof Motor) { this.ang += m.w * dt * (this.p.ppr ?? 1); this.target = Math.sin(this.ang) > 0.5; }
    this.sw.closed = this.sup.v > 9 && this.target && !this.dead; this.sw.stuck = this.fault === 'stuck' ? 'closed' : this.fault === 'open' ? 'open' : null; this.sw.apply();
  }
  override iter() { return this.sw.iter(); }
  override post(dt: number) {
    if (this.sup.v < -3) this.kill('reversed', 'Brown and blue leads are swapped');
    if (this.sw.br.i > this.p.imax * 2) this.kill('output shorted', `Output carried ${(this.sw.br.i * 1000).toFixed(0)} mA; rated ${this.p.imax * 1000} mA`);
    this.sw.track(dt);
  }
  override act(v: any) { this.target = v === 'toggle' ? !this.target : !!v; }
  override get state() { return { on: this.sw.isOn, target: this.target }; }
  override get faults(): FaultMode[] { return [{ id: 'stuck', label: 'Output stuck on' }, { id: 'open', label: 'Output dead' }]; }
}

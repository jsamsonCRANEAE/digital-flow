import type { Branch } from './network';
import { DiodeEl, SwitchEl } from './elements';
import { Model, type FaultMode } from './model';
import { Contact } from './models';
import { pt100Temp, tcEmf, tcTemp, type TcType } from './sensors';
import { LadderRuntime } from '../logic/ladder';
import { DiagramRuntime } from '../logic/diagram';

/** Catalog description of one I/O channel. */
export type PointSpec = { tag: string } & (
  | { t: 'di'; a: string; c: string; r: number; von: number; voff: number; vmax: number; bi?: boolean; ms: number }
  | { t: 'dosrc'; a: string; s: string; c: string; ron: number; imax: number; trip: number; burn?: number; burnMs?: number; vclamp: number; eas: number; ms: number; /** Has its own diode from COM to the output. */ fly?: boolean }
  | { t: 'dosink'; a: string; c: string; ron: number; imax: number; trip: number; burn?: number; burnMs?: number; vclamp: number; eas: number; ms: number }
  | { t: 'rly'; a: string; c: string; amps: number; dcBreak?: number; weld?: number; r?: number; leakG?: number; ms: number }
  | { t: 'aiv'; a: string; c: string; range: number; r: number; vmax: number; bits: number }
  | { t: 'aii'; a: string; c: string; r: number; imax: number; bits: number; lo?: number }
  /** `ms` is how often a new reading arrives, `open` what a broken sensor reads (nothing at all when left out), `vmax` the volts it survives. */
  | { t: 'tc'; a: string; c: string; ms?: number; open?: number; vmax?: number }
  | { t: 'rtd'; ex?: string; a: string; b: string; c: string; ma: number; ms?: number; open?: number; vmax?: number; rMax?: number }
  | { t: 'aov'; a: string; c: string; lo: number; hi: number; imax: number; rout?: number }
  | { t: 'aoi'; a: string; s: string; c: string; vcomp?: number }
  | { t: 'ttl'; a: string; c: string; dir: 'in' | 'out'; imax: number }
);
const OUT = new Set(['dosrc', 'dosink', 'rly', 'aov', 'aoi']);

export class Point {
  val = 0; b!: Branch; private sw?: SwitchEl; private ct?: Contact; private flt = 0; private ex?: Branch; private vs?: Branch; private tHot = 0; private fly?: DiodeEl; private tNew = 1e9; tripped = false;
  readonly isOut: boolean;
  constructor(readonly m: IoModule, readonly s: PointSpec) {
    this.isOut = OUT.has(s.t) || (s.t === 'ttl' && s.dir === 'out');
    const br = (x: string, y: string) => m.pbr(x, y);
    switch (s.t) {
      case 'di': this.b = br(s.a, s.c).ohm(s.r); break;
      case 'dosrc': this.b = br(s.s, s.a); this.sw = new SwitchEl(this.b, s.ron, { vClamp: s.vclamp, bodyDiode: true, leakG: 1e-7 }); if (s.fly) this.fly = new DiodeEl(br(s.c, s.a)); break;
      case 'dosink': this.b = br(s.a, s.c); this.sw = new SwitchEl(this.b, s.ron, { vClamp: s.vclamp, bodyDiode: true, leakG: 1e-7 }); break;
      case 'rly': this.b = br(s.a, s.c); this.ct = new Contact(m, this.b, 'no', { amps: s.amps, dcBreak: s.dcBreak, weld: s.weld, r: s.r, leakG: s.leakG }); break;
      case 'aiv': this.b = br(s.a, s.c).ohm(s.r); break;
      case 'aii': this.b = br(s.a, s.c).ohm(s.r); break;
      case 'tc': this.b = br(s.a, s.c).ohm(20e6); this.b.j = -5e-8; break; // small burnout current pulls an open input off scale
      case 'rtd': this.ex = br(s.ex ?? s.a, s.c).open(1e-8); if (!s.ex) this.exOpen = this.wire3 = true; this.ex3 = br(s.a, s.c).open(1e-8); this.b = br(s.a, s.b).ohm(10e6); this.vs = br(s.b, s.c).open(1e-8); break;
      case 'aov': this.b = br(s.a, s.c); break;
      case 'aoi': this.b = br(s.s, s.a); this.b.open(1e-8); this.vs = br(s.s, s.c).open(1e-8); break;
      case 'ttl': this.b = br(s.a, s.c); break;
    }
  }
  /** Slow converters only have something new to say every so often. */
  private fresh(dt: number, ms = 0) { this.tNew += dt * 1000; if (!this.m.powered) { this.tNew = ms - 20; return true; } if (this.tNew < ms) return false; this.tNew = 0; return true; }
  pre() {
    const s = this.s, off = !this.m.powered || !this.m.extOk, v = off || this.tripped ? 0 : this.val;
    if (this.sw) { this.sw.closed = !!v; this.sw.apply(); }
    else if (this.ct) this.ct.drive(!!v);
    else if (s.t === 'aov') { const e = Math.max(s.lo, Math.min(s.hi, v)), r = s.rout ?? 0.5; this.b.g = this.b.yr = 1 / r; this.b.j = -e / r; }
    else if (s.t === 'aoi') this.setAoi(v);
    else if (s.t === 'ttl') { if (s.dir === 'out') { const r = 90; this.b.g = this.b.yr = 1 / r; this.b.j = -(v ? 4.8 : 0) / r; } else this.b.ohm(1e6); }
    else if (s.t === 'rtd') { this.lit = !off; this.setEx(); }
  }
  /** RTD excitation: 1 mA from EX, or from RTD+ when EX carries nothing (a three-wire probe). Limited to 5 V when open. */
  private ex3?: Branch; private lit = false; private exOpen = false; private ex3Open = false; private wire3 = false;
  private setEx() {
    const i = (this.s as Extract<PointSpec, { t: 'rtd' }>).ma / 1000, set = (b: Branch, on: boolean, open: boolean) => { b.g = b.yr = !on ? 1e-8 : open ? 0.1 : 1e-8; b.j = !on ? 0 : open ? -0.5 : -i; };
    set(this.ex!, this.lit && !!(this.s as Extract<PointSpec, { t: 'rtd' }>).ex, this.exOpen); set(this.ex3!, this.lit && this.wire3, this.ex3Open);
  }
  /** Current source while there is headroom, a steep knee as it runs out, off below that so a dead supply is never back-fed. */
  private reg: 'cc' | 'knee' | 'off' = 'cc';
  private get headroom() { const s = this.s as Extract<PointSpec, { t: 'aoi' }>; return Math.max(2.5, this.vs!.v - (s.vcomp ?? 1e3)); }
  private setAoi(mA: number) {
    const i = Math.max(0, Math.min(20, mA)) / 1000, g = i / 0.5;
    if (this.reg === 'cc') { this.b.g = 1e-8; this.b.j = i; } else if (this.reg === 'knee') { this.b.g = Math.max(1e-8, g); this.b.j = i - g * this.headroom; } else { this.b.g = 1e-8; this.b.j = 0; }
  }
  iter() {
    if (this.sw) { const a = this.fly?.iter() ?? false; return this.sw.iter() || a; }
    if (this.ct) return this.ct.sw.iter();
    if (this.s.t === 'aoi') { const h = this.headroom, reg = this.b.v >= h ? 'cc' : this.b.v > h - 0.7 ? 'knee' : this.reg === 'cc' ? 'knee' : 'off'; if (reg !== this.reg) { this.reg = reg; this.setAoi(this.m.powered ? this.val : 0); return true; } }
    if (this.s.t === 'rtd' && this.lit) {
      const i = this.s.ma / 1000, flip = (b: Branch, open: boolean) => (open ? -b.i > i : b.v > 5), a = !!this.s.ex && flip(this.ex!, this.exOpen), c = this.wire3 && flip(this.ex3!, this.ex3Open);
      if (a) this.exOpen = !this.exOpen; if (c) this.ex3Open = !this.ex3Open; if (a || c) { this.setEx(); return true; }
    }
    return false;
  }
  post(dt: number) {
    const s = this.s, b = this.b, m = this.m, nm = `${m.dev.id}:${(s as any).a}`;
    if (s.t === 'di') {
      const v = s.bi ? Math.abs(b.v) : b.v, want = v >= s.von ? 1 : v <= s.voff ? 0 : this.val;
      this.flt = want !== this.val ? this.flt + dt * 1000 : 0;
      if (this.flt >= s.ms) { this.val = want; this.flt = 0; }
      if (b.vrms > s.vmax * 1.2) m.kill('input destroyed', `${nm} saw ${b.vrms.toFixed(0)} V; the input is rated ${s.vmax} V`);
      else if (!s.bi && b.v < -5) m.log('warn', `${nm} is wired backwards for a sinking input (${b.v.toFixed(1)} V): it will never read on`, 'direv' + s.a);
      else if (v > s.voff && v < s.von && this.flt === 0) m.log('warn', `${nm} sits at ${v.toFixed(1)} V, between off (${s.voff} V) and on (${s.von} V)`, 'digrey' + s.a);
    } else if (s.t === 'dosrc' || s.t === 'dosink') {
      const i = b.i, sw = this.sw!;
      if (sw.isOn && i > s.trip && !this.tripped) { this.tripped = true; m.log('error', `${nm} shut down on overcurrent (${i.toFixed(2)} A)`, 'trip' + s.a); }
      if (this.tripped && !this.val) this.tripped = false;
      // Worst case: where the maker says an output may be damaged before it trips, it is.
      // A supply that sags and recovers makes it chatter, so the heat of each burst is only slowly forgotten.
      this.tHot = s.burn && sw.isOn && i > s.burn ? this.tHot + dt * 1000 : Math.max(0, this.tHot - dt * 100);
      if (this.tHot > (s.burnMs ?? 20)) m.kill('output destroyed', `${nm} carried ${i.toFixed(1)} A; it is rated ${s.imax} A and ${s.trip < 1e3 ? `is only sure to shut itself off above ${s.trip} A` : 'has no built-in protection'}`);
      if (sw.isOn && i > s.imax * 1.02 && i <= s.trip) m.log('warn', `${nm} carries ${i.toFixed(2)} A; the channel is rated ${s.imax} A`, 'oc' + s.a);
      if (b.vac > 20) m.kill('output destroyed', `${nm}: ${b.vac.toFixed(0)} VAC applied to a DC transistor output`);
      if (sw.track(dt)) {
        const mj = sw.lastJ * 1000;
        if (mj > 0.5) m.log('warn', `${nm} absorbed a ${sw.lastV.toFixed(0)} V, ${mj.toFixed(0)} mJ turn-off kick. Fit a flyback diode at the load`, 'kick' + s.a);
        if (mj > s.eas) m.kill('output destroyed', `${nm}: turn-off energy ${mj.toFixed(0)} mJ exceeded ${s.eas} mJ`);
      }
    } else if (s.t === 'rly') this.ct!.post(dt);
    else if (s.t === 'aiv') {
      const q = (2 * s.range) / 2 ** s.bits;
      this.val = Math.round(Math.max(-s.range * 1.05, Math.min(s.range * 1.05, b.v)) / q) * q;
      if (b.vrms > s.vmax) m.kill('input destroyed', `${nm} saw ${b.vrms.toFixed(0)} V; damage limit ${s.vmax} V`);
      else if (Math.abs(b.v) > s.range * 1.05) m.log('warn', `${nm} is over range at ${b.v.toFixed(1)} V (±${s.range} V input)`, 'ovr' + s.a);
    } else if (s.t === 'aii') {
      const q = 40 / 2 ** s.bits; this.val = Math.round(Math.max(s.lo ?? -22, Math.min(22, b.i * 1000)) / q) * q;
      if (Math.abs(b.i) * 1000 > s.imax) m.kill('input destroyed', `${nm} carried ${(b.i * 1000).toFixed(0)} mA: a current input was connected straight across the supply`);
      else if (Math.abs(b.i) > 0.022) m.log('warn', `${nm} carries ${(b.i * 1000).toFixed(0)} mA, far beyond its 20 mA range: it looks connected straight across the supply`, 'ovi' + s.a);
      if (!m.extOk) this.val = 0;
    } else if (s.t === 'tc') {
      const ty = (m.dev.props.tc?.[s.tag] ?? m.p.tc0 ?? 'K') as TcType, mv = b.v * 1000;
      if (this.fresh(dt, s.ms)) this.val = Math.abs(mv) > 85 ? s.open ?? NaN : tcTemp(ty, mv + tcEmf(ty, m.sim.tEnc));
      if (Math.abs(b.v) > (s.vmax ?? 30)) m.kill('input destroyed', `${nm} saw ${b.v.toFixed(0)} V on a thermocouple input`);
    } else if (s.t === 'rtd') {
      this.wire3 = this.lit && this.exOpen; const bad = !this.lit || (this.wire3 && this.ex3Open);
      const r = bad ? NaN : (b.v - (this.wire3 ? this.vs!.v : 0)) / (s.ma / 1000); if (this.fresh(dt, s.ms)) this.val = !this.lit ? NaN : !(r > 10 && r < (s.rMax ?? 390.5)) ? s.open ?? NaN : pt100Temp(r);
      if (Math.max(Math.abs(b.v), Math.abs(this.vs!.v)) > (s.vmax ?? 30)) m.kill('input destroyed', `${nm} saw more than ${s.vmax ?? 30} V on an RTD input`);
    }
    else if (s.t === 'aov') { if (m.powered && Math.abs(b.i) > s.imax * 1.05) m.log('warn', `${nm} is driving ${(b.i * -1000).toFixed(1)} mA; the output is rated ${s.imax * 1000} mA`, 'aoc' + s.a); }
    else if (s.t === 'aoi') { if (m.powered && this.val > 1 && b.i * 1000 < this.val * 0.95) m.log('warn', `${nm} only reaches ${(b.i * 1000).toFixed(1)} of ${this.val.toFixed(1)} mA: the loop resistance is too high${s.vcomp ? ` for its ${s.vcomp} V compliance` : ''}, or its supply is missing`, 'aoi' + s.a); }
    else if (s.t === 'ttl') {
      if (s.dir === 'in') this.val = b.v > 2 ? 1 : b.v < 0.8 ? 0 : this.val;
      else if (this.val && b.v < 2.4 && m.powered) m.log('warn', `${nm} sags to ${b.v.toFixed(1)} V: the load needs more than the ${s.imax * 1000} mA this TTL output can source`, 'ttl' + s.a);
      if (Math.abs(b.v) > 30) m.kill('channel destroyed', `${nm} saw ${b.v.toFixed(0)} V on a 5 V TTL line`);
    }
  }
}

/** Any module with I/O points. Used directly for C Series and PLC expansion modules. */
export class IoModule extends Model {
  points: Point[]; private ext?: Branch;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    const dirs = this.dev.props.dirs ?? {};
    this.points = (this.p.points as PointSpec[]).map(s => new Point(this, (s.t === 'ttl' ? { ...s, dir: dirs[s.tag] ?? s.dir } : s) as PointSpec));
    if (this.p.ext) this.ext = this.br(this.p.ext.a, this.p.ext.c).ohm(this.p.ext.ohm);
    for (const [x, y] of (this.p.ties ?? []) as [string, string][]) this.br(x, y).ohm(2e-3);
  }
  pbr(x: string, y: string) { return this.br(x, y); }
  /** Some modules need a separate field supply before their I/O works. */
  get extOk() { return !this.ext || this.ext.v > this.p.ext.min * 0.95; }
  get host(): Controller | undefined { const h = this.dev.parent ? this.sim.models.get(this.dev.parent) : undefined; return h instanceof Controller ? h : undefined; }
  get powered() { return !this.dead && !!this.host?.alive; }
  tagOf(s: PointSpec) {
    const h = this.host;
    if (!h) return s.tag;
    return h.kind === 'crio' ? `Mod${this.dev.slot}/${s.tag}` : s.tag.replace(/^([A-Z]+)0/, `$1${this.dev.slot}`);
  }
  override pre(_dt: number) { for (const p of this.points) p.pre(); }
  override iter() { let c = false; for (const p of this.points) c = p.iter() || c; return c; }
  override post(dt: number) { for (const p of this.points) p.post(dt);
    if (this.powered && !this.extOk && this.points.some(p => (p.s.t === 'dosink' && p.val) || (p.s.t === 'aii' && Math.abs(p.b.i) > 5e-4))) this.log('error', `No 24 V between ${this.p.ext.a === 'V' ? '+V' : this.p.ext.a} and ${this.p.ext.c}: this I/O cannot work without its field supply`, 'ext');
    if (this.ext && !this.dead) {
      const v = this.ext.v, x = this.p.ext;
      if (x.noRev && v < -3) this.kill('reversed', `${x.a} is reversed (${v.toFixed(1)} V): this module has no protection against that`);
      else if (x.max && this.ext.vrms > x.max * 1.2) this.kill('overvoltage', `${x.a} saw ${this.ext.vrms.toFixed(0)} V; rated ${x.min}-${x.max} VDC`);
    }
    this.watts = (this.powered ? this.p.idleW ?? 0.5 : 0) + this.points.reduce((s, p) => s + (p.s.t === 'di' ? p.b.watts : 0), 0); this.heat(dt); }
  protected override onDead() { for (const p of this.points) { p.b.open(1e-9); p.val = 0; } }
  override get state() { const o: Record<string, any> = {}; for (const p of this.points) o[p.s.tag] = p.val; return o; }
}

/** PLC CPU or cRIO chassis: takes 24 V, boots, executes logic, owns the tag table. */
export class Controller extends IoModule {
  readonly kind: 'plc' | 'crio';
  tags = new Map<string, number>(); force = new Map<string, number>();
  alive = false; run = true; private tBoot = 0; private acc = 0; private sup: Branch;
  ladder?: LadderRuntime; loops: DiagramRuntime[] = [];
  private io: { tag: string; p: Point }[] | null = null;
  constructor(...a: ConstructorParameters<typeof Model>) {
    super(...a);
    this.kind = this.p.kind;
    this.sup = this.br('V+', 'V-').open(1e-7);
  }
  override get powered() { return this.alive && !this.dead; }
  /** Power the modules beside it use, W. */
  private get modW() { let w = 0; for (const c of new Set(this.channels.map(x => x.p.m))) if (c !== this) w += c.p.idleW ?? 0; return w; }
  get channels() {
    if (!this.io) {
      const mods: IoModule[] = [this, ...[...this.sim.models.values()].filter((m): m is IoModule => m instanceof IoModule && m !== this && m.dev.parent === this.dev.id)];
      this.io = mods.flatMap(m => m.points.map(p => ({ tag: m.tagOf(p.s), p })));
    }
    return this.io;
  }
  /** Load or replace the program without resetting the rest of the panel. */
  load() {
    const pr = this.sim.project;
    this.loops = (pr.diagrams[this.dev.id] ?? []).map(d => new DiagramRuntime(d));
    this.ladder = this.kind === 'plc' ? new LadderRuntime(pr.ladder[this.dev.id] ?? [], this.tags) : undefined;
    for (const { d } of this.loops) for (const n of d.nodes)
      if ((n.t === 'ctl' || n.t === 'btn') && !this.tags.has(n.p.name)) this.tags.set(n.p.name, +n.p.def);
    for (const c of this.channels) if (!this.tags.has(c.tag)) this.tags.set(c.tag, 0);
  }
  override pre(dt: number) {
    const v = this.sup.v;
    if (v < -3) { if (this.kind === 'crio') this.log('error', `Supply polarity reversed (${v.toFixed(1)} V). It is protected, so it only stays off`, 'rev'); else this.kill('reversed', `Supply polarity reversed (${v.toFixed(1)} V)`); }
    if (this.sup.vrms > this.p.vMax * 1.3) this.kill('overvoltage', `Supply terminals saw ${this.sup.vrms.toFixed(0)} V; rated ${this.p.vMin}-${this.p.vMax} VDC`);
    const ok = !this.dead && this.fault !== 'hang' && v >= this.p.vMin;
    if (ok || (this.fault === 'hang' && this.alive)) this.tBoot += dt; else {
      if (this.alive && this.sim.t > 1) this.log('error', `Controller lost power (${v.toFixed(1)} V)`, 'brown');
      this.tBoot = 0;
    }
    const alive = this.tBoot >= this.p.bootS;
    if (alive && !this.alive) { this.tags.clear(); this.load(); for (const [k, x] of this.keep) this.tags.set(k, x); }
    this.alive = alive;
    // A CLICK CPU feeds the logic side of every module beside it. NI's figure already covers a full chassis.
    const w = this.p.wattsIn + (this.kind === 'plc' ? this.modW : 0), y = this.dead || v < this.p.vMin * 0.8 ? 1e-5 : w / Math.max(v * v, 20);
    if (Math.abs(y - this.sup.g) > 0.03 * this.sup.g) this.sup.g = y;
    if (alive && this.fault !== 'hang') this.execute(dt);
    if (!alive || !this.run) for (const c of this.channels) if (c.p.isOut) c.p.val = this.force.get(c.tag) && alive ? this.force.get(c.tag)! : 0;
    super.pre(dt);
  }
  /** Operator-set values survive a reboot, as they would on a real HMI. */
  keep = new Map<string, number>();
  write(tag: string, v: number) { this.tags.set(tag, v); if (this.loops.some(l => l.d.nodes.some(n => (n.t === 'ctl' || n.t === 'btn') && n.p.name === tag))) this.keep.set(tag, v); }
  private readIo() { for (const c of this.channels) if (!c.p.isOut) this.tags.set(c.tag, this.force.get(c.tag) ?? c.p.val); }
  private writeIo() { for (const c of this.channels) if (c.p.isOut) { const v = this.force.get(c.tag) ?? this.tags.get(c.tag) ?? 0; c.p.val = Number.isNaN(v) ? 0 : v; } }
  private execute(dt: number) {
    if (this.kind === 'plc') {
      this.acc += dt; const T = this.p.scanMs / 1000;
      if (this.acc + 1e-9 < T) return;
      this.readIo(); if (this.run) { this.ladder!.scan(this.acc); this.writeIo(); } this.acc = 0;
      return;
    }
    let ran = false;
    for (const l of this.loops) {
      l.acc += dt;
      if (l.acc + 1e-9 < l.d.ms / 1000) continue;
      l.acc = Math.max(0, l.acc - l.d.ms / 1000); if (l.acc > 0.1) l.acc = 0;
      if (!ran) { this.readIo(); ran = true; }
      if (this.run) l.tick({ t: this.sim.t, get: k => this.tags.get(k) ?? 0, set: (k, v) => void this.tags.set(k, v) });
    }
    if (!ran && this.loops.length === 0) { this.readIo(); }
    if (this.run) this.writeIo();
  }
  override post(dt: number) { super.post(dt); this.watts = this.alive ? Math.max(0, this.sup.watts - this.modW) : 0; }
  override act(v: any) { this.run = v === 'toggle' ? !this.run : !!v; }
  override get state() { return { on: this.alive, run: this.alive && this.run && this.fault !== 'hang', ...super.state }; }
  override get faults(): FaultMode[] { return [{ id: 'hang', label: 'Program hangs, outputs frozen' }]; }
}

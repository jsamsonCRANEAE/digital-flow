import { costOf } from './price';
import type { Dev, Project, Wire } from '../types';
import { getPart } from '../catalog';
import { AWG } from '../engine/wiredata';
import { nominalAmps } from '../engine/review';
import { FLC, hazardous, type Item, type Need, qtyOf, SUPPLY } from './need';
import { type IoPlan, planIo, type Sig } from './io';
import { type Pick, Picker, pickContactor, pickDisconnect, pickHeaterBreaker, pickMotorBreaker, pickOverload, pickSsr, pickSupply } from './pick';

export interface HeaterU { n: number; i: Extract<Item, { k: 'heater' }>; amps: number; dev: string; ssr: string; ks: string[]; sensor: string; ts: string; proc: string }
export interface MotorU { n: number; i: Extract<Item, { k: 'motor' }>; flc: number; dev: string; ks: string[]; ol: string }
export interface PointU { id: string; name: string; i: Item }
export interface Units { heaters: HeaterU[]; motors: MotorU[]; valves: PointU[]; prox: PointU[]; switches: PointU[]; xmtrs: PointU[]; temps: PointU[]; loads: PointU[]; estops: string[]; guards: string[] }
export interface Engineered {
  devs: Dev[]; wires: Wire[]; procs: Project['procs']; units: Units; io: IoPlan; other: IoPlan; picks: Pick[]; safe: boolean;
  feeder: { amps: number; awg: number; load: number }; dc: { amps: number; part: string }; notes: string[];
}

/** Smallest wire whose ampacity covers `amps`, never thinner than `min` AWG. */
/** What a fuse, breaker or lug takes decides more than ampacity does. */
export const wireFor = (amps: number, min = 14) => Object.keys(AWG).map(Number).filter(g => g <= min).sort((a, b) => b - a).find(g => AWG[g].amps >= amps - 1e-9)!;
const fuseFor = (a: number) => [['fuse-glass-1', 1], ['fuse-glass-2', 2], ['fuse-glass-4', 4], ['fuse-glass-6', 6]].find(([, r]) => (r as number) >= a * 1.3)?.[0] as string ?? 'fuse-glass-6';
const FEEDERS = [20, 25, 30, 35, 40, 45, 50, 60];

/** Groups things that share a supply so no group passes `max` amps. */
function groupBy<T>(list: T[], amps: (t: T) => number, max: number): T[][] {
  const out: { l: T[]; a: number }[] = [];
  for (const t of [...list].sort((x, y) => amps(y) - amps(x))) { const g = out.find(o => o.a + amps(t) <= max + 1e-9); if (g) { g.l.push(t); g.a += amps(t); } else out.push({ l: [t], a: amps(t) }); }
  return out.map(o => o.l);
}

export class TooBig extends Error {}

class Build {
  devs: Dev[] = []; wires: Wire[] = []; private n = 100; private count: Record<string, number> = {};
  dev(id: string, part: string, desc: string, props: Record<string, any> = {}, at: Partial<Dev> = {}) { const m = getPart(part).mount; this.devs.push({ id, part, zone: m === 'field' ? 'field' : m === 'door' ? 'door' : 'panel', x: 0, y: 0, desc, props, ...at }); return id; }
  next(p: string) { return `${p}${(this.count[p] = (this.count[p] ?? 0) + 1)}`; }
  w(awg: number, color: string, ...ts: string[]) { for (let i = 1; i < ts.length; i++) this.wires.push({ id: `W${this.n++}`, a: ts[i - 1], b: ts[i], awg, color }); }
}
/** A jumpered terminal strip that grows as wires need somewhere to land. Long ones split into linked strips. */
class Bus {
  private cur!: Dev; private k = 0; private strips: { d: Dev; used: number }[] = [];
  constructor(private b: Build, private desc: string, private link: [awg: number, color: string], private heavy = false, private max = 20) { this.open(); }
  private open() { this.cur = { id: this.b.next('TB'), part: '', zone: 'panel', x: 0, y: 0, desc: this.desc, props: {} }; this.k = 0; this.b.devs.push(this.cur); this.strips.push({ d: this.cur, used: 0 }); }
  take(): string {
    // The last pole of a full strip carries the link to the next one.
    if (this.k === this.max * 2 - 1) { const from = `${this.cur.id}:${this.max}B`; this.strips.at(-1)!.used = this.max * 2; this.open(); this.b.w(this.link[0], this.link[1], from, this.take()); }
    const t = `${this.cur.id}:${(this.k >> 1) + 1}${this.k % 2 ? 'B' : 'A'}`; this.k++; this.strips.at(-1)!.used = this.k; return t;
  }
  close(spare = 1) { for (const [i, s] of this.strips.entries()) { const n = Math.max(2, Math.ceil(s.used / 2) + (i === this.strips.length - 1 ? spare : 0)); s.d.part = `${this.heavy ? 'tbh' : 'tb'}-${n}`; s.d.props = { jumpers: [Array.from({ length: n }, (_, j) => j + 1)] }; } }
}
/** Separate feed-through terminals: panel side on A, field side on B. */
class Through {
  private cur?: Dev; private k = 0;
  constructor(private b: Build, private desc: string, private heavy = false, private max = 20) {}
  pass(): [string, string] { if (!this.cur || this.k === this.max) { this.close(0); this.cur = { id: this.b.next('TB'), part: '', zone: 'panel', x: 0, y: 0, desc: this.desc, props: {} }; this.b.devs.push(this.cur); this.k = 0; } this.k++; return [`${this.cur.id}:${this.k}A`, `${this.cur.id}:${this.k}B`]; }
  close(spare = 1) { if (this.cur) this.cur.part = `${this.heavy ? 'tbh' : 'tb'}-${this.k + spare}`; }
}

export function engineer(n: Need, t: number): Engineered {
  const S = SUPPLY[n.supply], b = new Build(), P = new Picker(n.over), notes: string[] = [], safe = hazardous(n), three480 = n.supply === '480';
  const estopN = safe ? Math.max(1, n.estops) : 0, guardN = safe ? n.guards : 0;
  if (hazardous(n) && n.estops < 1) notes.push('You asked for no emergency stop, but this panel can move or heat something, so one was added. Remove it only after a risk assessment says you can.');

  if (!safe && n.estops + n.guards > 0) notes.push('Nothing on this panel moves, heats or releases pressure, so there is nothing for an emergency stop or guard switch to cut. They were left out: a stop button that stops nothing gives false comfort.');

  /* ---- list everything out ---- */
  const each = <K extends Item['k']>(k: K, p: string): PointU[] => n.items.filter(i => i.k === k).flatMap(i => Array.from({ length: qtyOf(i) }, (_, q) => ({ i, name: qtyOf(i) > 1 ? `${i.name} ${q + 1}` : i.name }))).map((x, j) => ({ ...x, id: `${p}${j + 1}` }));
  const U: Units = { heaters: [], motors: [], valves: each('valve', 'SV'), prox: each('prox', 'B'), switches: each('switch', 'LS'), xmtrs: each('xmtr', 'PT'), temps: each('temp', 'TE'), loads: each('load', 'LD'), estops: Array.from({ length: estopN }, (_, i) => `ES${i + 1}`), guards: Array.from({ length: guardN }, (_, i) => `GS${i + 1}`) };
  let k = 0; const kn = (dual: boolean) => { k++; return dual ? [`K${k}A`, `K${k}B`] : [`K${k}`]; };
  for (const i of n.items) if (i.k === 'heater') { const q = U.heaters.length + 1; U.heaters.push({ n: q, i, amps: i.watts / i.volts, dev: `HTR${q}`, ssr: `SSR${q}`, ks: kn(n.dual), sensor: `${i.sensor === 'tc' ? 'TC' : 'RT'}${q}`, ts: `TS${q}`, proc: `P${q}` }); }
  for (const i of n.items) if (i.k === 'motor') { const q = U.motors.length + 1; U.motors.push({ n: q, i, flc: FLC[n.supply === '480' ? 460 : 208][i.hp], dev: `M${q}`, ks: kn(n.dual), ol: `OL${q}` }); }

  /* ---- switched safety loads, split so one relay contact never breaks more than it can ---- */
  const coilA = nominalAmps(getPart('kc-e02'), getPart('kc-e02').p), va = (v: PointU) => (v.i as Extract<Item, { k: 'valve' }>).watts / 24;
  type SL = { key: string; amps: number };
  const safeLoads: SL[] = [...U.heaters.map(h => ({ key: h.dev, amps: coilA * h.ks.length })), ...U.motors.map(m => ({ key: m.dev, amps: coilA * m.ks.length })), ...U.valves.map(v => ({ key: v.id, amps: va(v) }))];
  const sg = groupBy(safeLoads, x => x.amps, 3), groupOf = (key: string) => sg.findIndex(g => g.some(x => x.key === key));
  if (sg.length > 2) throw new TooBig(`The valves and contactors together draw ${safeLoads.reduce((a, x) => a + x.amps, 0).toFixed(1)} A. One safety relay can switch about 6 A of them. Split the job into two panels, or use lower-power valves.`);

  /* ---- signals and controller ---- */
  const limit = (kind: 'click' | 'crio') => (kind === 'click' ? 0.8 : 0.6), sigs = (kind: 'click' | 'crio'): Sig[] => [
    { key: 'start', label: 'Start button', kind: 'di' }, { key: 'stop', label: 'Stop button', kind: 'di' }, ...(safe ? [{ key: 'safe', label: 'Safety relay is on', kind: 'di' } as Sig] : []),
    ...[...U.heaters, ...U.motors].map(x => ({ key: `fb:${x.dev}`, label: `${x.ks.join(' and ')} pulled in`, kind: 'di' }) as Sig),
    ...U.prox.map(x => ({ key: x.id, label: x.name, kind: 'di', npn: kind === 'click' && (x.i as any).out === 'npn' }) as Sig), ...U.switches.map(x => ({ key: x.id, label: x.name, kind: 'di' }) as Sig),
    ...U.heaters.map(h => ({ key: `ssr:${h.dev}`, label: `${h.i.name} solid state relay`, kind: 'do' }) as Sig),
    ...U.valves.filter(v => va(v) > limit(kind)).map(v => ({ key: `slim:${v.id}`, label: `${v.name} driver`, kind: 'do' }) as Sig),
    { key: 'run', label: 'Running light', kind: 'do' }, { key: 'fault', label: 'Fault light', kind: 'do' },
    ...U.motors.map(m => ({ key: `run:${m.dev}`, label: `${m.i.name} contactor`, kind: 'sdo', amps: coilA, group: groupOf(m.dev) }) as Sig),
    ...U.valves.filter(v => va(v) <= limit(kind)).map(v => ({ key: v.id, label: v.name, kind: 'sdo', amps: va(v), group: groupOf(v.id) }) as Sig),
    ...U.heaters.map(h => ({ key: h.sensor, label: `${h.i.name} temperature`, kind: h.i.sensor }) as Sig), ...U.temps.map(x => ({ key: x.id, label: x.name, kind: (x.i as any).sensor }) as Sig), ...U.xmtrs.map(x => ({ key: x.id, label: x.name, kind: 'ma' }) as Sig),
  ];
  const click = planIo('click', sigs('click'), n.spareIo, n.fast), crio = planIo('crio', sigs('crio'), n.spareIo, n.fast);
  const io = n.ctl === 'click' ? click : n.ctl === 'crio' ? crio : click.no ? crio : click, other = io === click ? crio : click;
  if (io.no) throw new TooBig(n.ctl === 'auto' ? `Neither controller fits: CLICK is out because ${click.no}, and CompactRIO because ${crio.no}. Split the job into two panels.` : `${io.kind === 'click' ? 'CLICK' : 'CompactRIO'} does not fit: ${io.no}. Let the designer choose the controller, or trim the I/O.`);
  const isClick = io.kind === 'click', at = (key: string) => io.at.get(key)!;

  /* ---- 24 V budget ---- */
  const na = (part: string, p: Record<string, any> = {}) => nominalAmps(getPart(part), { ...getPart(part).p, ...p });
  const slimValves = U.valves.filter(v => io.at.has(`slim:${v.id}`)), npnRelay = isClick ? [] : U.prox.filter(x => (x.i as any).out === 'npn');
  const field: { u: PointU; a: number }[] = [...U.prox.map(u => ({ u, a: na('prox-pnp') })), ...U.xmtrs.map(u => ({ u, a: na('xmtr-p') })), ...U.loads.map(u => ({ u, a: (u.i as Extract<Item, { k: 'load' }>).watts / 24 }))];
  const bigLoad = field.find(x => x.a > 4.7); if (bigLoad) throw new TooBig(`${bigLoad.u.name} draws ${bigLoad.a.toFixed(1)} A at 24 V, more than one fused circuit here carries. Give it its own supply.`);
  const fieldGroups = groupBy(field, x => x.a, 4.7), ctlAmps = na(io.part) + 0.025 * io.mods.length + 2 * na('pilot-green') + U.heaters.length * na('grsh-25') + slimValves.length * na('ssr-slim') + npnRelay.length * na('relay-slim');
  const safeAmps = safeLoads.reduce((a, x) => a + x.amps, 0) + (safe ? na('safety') : 0), dcAmps = ctlAmps + safeAmps + field.reduce((a, x) => a + x.a, 0);
  if (dcAmps > 15.5) throw new TooBig(`The 24 V loads add up to ${dcAmps.toFixed(1)} A, beyond the largest supply here at 80 %. Split them across two panels.`);

  /* ---- power circuits ---- */
  b.dev('PWR', 'mains', `Incoming ${S.label}`);
  const psuPart = pickSupply(P, three480, dcAmps, t), pp = getPart(psuPart).p, ph = [0, 0, 0], lightest = () => (S.phases === 1 ? 0 : ph.indexOf(Math.min(...ph)));
  const psuIn = (dcAmps * 24) / pp.eff / pp.pf, psuPh = three480 ? -1 : lightest();
  if (three480) for (const q of [0, 1, 2]) ph[q] += psuIn / (480 * Math.sqrt(3)); else ph[psuPh] += psuIn / S.vln;
  let neutral = three480 ? 0 : psuIn / S.vln; const lnPh = [0, 0, 0]; if (!three480) lnPh[psuPh] = neutral;
  const legs = U.heaters.map(h => {
    if (h.i.volts === S.vln) { const q = lightest(); ph[q] += h.amps; lnPh[q] += h.amps; return [q]; }
    const pair = [[0, 1], [1, 2], [2, 0]].reduce((a, x) => (ph[x[0]] + ph[x[1]] < ph[a[0]] + ph[a[1]] - 1e-9 ? x : a)); for (const q of pair) ph[q] += h.amps; return pair;
  });
  for (const m of U.motors) for (const q of [0, 1, 2]) ph[q] += m.flc;
  neutral = Math.max(...lnPh);
  const load = Math.max(...ph), want = Math.max(load * 1.25, 1), feederA = FEEDERS.find(a => a >= want);
  if (!feederA) throw new TooBig(`The busiest phase carries ${load.toFixed(0)} A, which needs a feeder above 60 A. That is past the disconnect and wire sizes covered here. Split the loads across two panels.`);
  // The UL 98 switch only takes stranded wire from 10 AWG up. Above 10 AWG a breaker screw takes one wire, so the feeder has to fan out from a block.
  const fa = wireFor(feederA, 10), fan = fa < 10, na8 = Math.max(8, wireFor(Math.max(20, neutral * 1.25)));
  if (AWG[na8].amps < neutral * 1.25) throw new TooBig(`The neutral carries ${neutral.toFixed(0)} A, more than the terminals here take. Move some heaters to line-to-line voltage or split the panel.`);

  const DS = b.dev('DS1', pickDisconnect(P, feederA, load, t), 'Main disconnect'), last = [`${DS}:2`, `${DS}:4`, `${DS}:6`], pe = feederA <= 20 ? 12 : feederA <= 60 ? 10 : 8;
  for (let q = 0; q < (S.phases === 3 ? 3 : 1); q++) b.w(fa, 'BK', `PWR:L${q + 1}`, `${DS}:${2 * q + 1}`);
  let blocks = 0, holes = [0, 0, 0], left = 0; const phases = S.phases === 3 ? 3 : 1;
  const block = () => { const id = b.dev(`PD${++blocks}`, 'pdb-175', blocks > 1 ? `Power distribution ${blocks}` : 'Power distribution'); for (let q = 0; q < phases; q++) { b.w(fa, 'BK', last[q], `${id}:${q + 1}`); last[q] = `${id}:${q + 1}d`; } holes = [0, 0, 0]; };
  const feed = (cb: string, on: number[]) => {
    left--;
    if (!fan) { on.forEach((q, i) => { const to = `${cb}:${2 * i + 1}`; b.w(fa, 'BK', last[q], to); last[q] = to; }); return; }
    // The fourth hole is kept for a link to another block, unless this is the last breaker.
    if (!blocks || on.some(q => holes[q] >= (left ? 3 : 4))) block();
    const g = Math.max(6, wireFor(getPart(b.devs.find(d => d.id === cb)!.part).p.amps));
    on.forEach((q, i) => b.w(g, 'BK', `PD${blocks}:${q + 1}${'abcd'[holes[q]++]}`, `${cb}:${2 * i + 1}`));
  };
  left = 1 + U.heaters.length + U.motors.length;
  if (fan) P.list.push({ key: 'pdb', role: 'Distribution block', serves: 'Every breaker', devs: [], part: 'pdb-175', why: `The feeder is ${fa} AWG. A breaker screw takes only one wire that thick, so the feeder cannot hop from breaker to breaker. It lands on a block, and each breaker gets its own wire.`, options: [], mine: false, best: '' });
  const GB: string[] = [], gnd = (awg: number, to: string) => { GB.push(to); b.w(awg, 'GN/YE', `GB1:${GB.length}`, to); };
  b.w(pe, 'GN/YE', 'PWR:G', 'GB1:1'); GB.push('PWR:G');

  /* 24 V supply */
  const cb1 = b.dev('CB1', three480 ? 'mcb-c4-3p' : 'mcb-c20-1p', '24 V supply'); let cbN = 1;
  const cbPs = three480 ? 'mcb-c4-3p' : 'mcb-c20-1p';
  P.list.push({ key: 'cb1', role: 'Breaker', serves: '24 V supply', devs: ['CB1'], part: cbPs, why: three480 ? 'The supply\'s own sheet lists a 4 A three-pole breaker.' : 'The supply\'s own sheet asks for at least a 20 A breaker, because it gulps current for an instant at switch-on.', options: [{ part: cbPs, usd: costOf(cbPs), ok: true, why: three480 ? '4 A, three-pole' : '20 A' }], mine: false, best: cbPs });
  const PS = b.dev('PS1', psuPart, '24 VDC supply'), pw = three480 ? 14 : 12, dcw = pp.iout > 12 ? 12 : pp.iout > 6 ? 14 : 16;
  const NB = three480 && !U.heaters.some(h => h.i.volts === S.vln) ? null : new Bus(b, 'Neutral', [na8, 'WH'], true, 12);
  if (NB) b.w(na8, 'WH', 'PWR:N', NB.take());
  if (three480) { feed(cb1, [0, 1, 2]);['L1', 'L2', 'L3'].forEach((q, i) => b.w(pw, 'BK', `${cb1}:${2 * i + 2}`, `${PS}:${q}`)); } else { feed(cb1, [psuPh]); b.w(pw, 'BK', `${cb1}:2`, `${PS}:L`); b.w(pw, 'WH', NB!.take(), `${PS}:N`); }

  /* fuses and 24 V buses */
  let fN = 0; const spareT = Math.max(1, Math.round(n.spareIo / 10));
  // Each fuse block takes one wire a side, so the supply feeds them from a jumpered strip.
  const raw = new Bus(b, '+24 V before the fuses', [dcw, 'BU']); b.w(dcw, 'BU', `${PS}:+`, raw.take());
  const fused = (a: number, desc: string) => { const f = b.dev(`F${++fN}`, fuseFor(a), desc); b.w(dcw, 'BU', raw.take(), `${f}:1`); return `${f}:2`; };
  const zero = new Bus(b, '0 V', [dcw, 'WH/BU']); b.w(dcw, 'WH/BU', `${PS}:-`, zero.take());
  const plus = new Bus(b, '+24 V control', [18, 'BU']); b.w(18, 'BU', fused(ctlAmps, 'Controller, lights, buttons'), plus.take());
  const safeBus: Bus[] = [];

  /* safety chain */
  const sigT = new Through(b, 'Field signals'), powT = new Through(b, 'Field power', true), reset: string[] = [];
  if (safe) {
    const SR = b.dev('SR1', 'safety', 'E-stop and guard safety relay'), fuse = fused(safeLoads.filter(x => groupOf(x.key) === 0).reduce((a, x) => a + x.amps, 0) + 0.1, 'Safety relay and switched bus');
    b.w(18, 'BU', fuse, `${SR}:A1`); b.w(18, 'WH/BU', zero.take(), `${SR}:A2`);
    sg.forEach((g, i) => { const bus = new Bus(b, `+24 V switched by the safety relay${sg.length > 1 ? ` (${i + 1})` : ''}`, [18, 'BU']); safeBus.push(bus); const [x, y] = [['13', '14'], ['23', '24']][i]; b.w(18, 'BU', i ? fused(g.reduce((a, q) => a + q.amps, 0), 'Second switched bus') : `${SR}:A1`, `${SR}:${x}`); b.w(18, 'BU', `${SR}:${y}`, bus.take()); });
    for (const [s, a, z, ea, ez] of [['S11', '1', '2', '1', '2'], ['S21', '3', '4', '1b', '2b']]) {
      let from = `${SR}:${s}`;
      for (const e of U.estops) { b.w(18, 'BU', from, `${e}:${ea}`); from = `${e}:${ez}`; }
      for (const g of U.guards) { const [i1, o1] = sigT.pass(), [i2, o2] = sigT.pass(); b.w(18, 'BU', from, i1); b.w(18, 'BU', o1, `${g}:${a}`); b.w(18, 'BU', `${g}:${z}`, o2); from = i2; }
      b.w(18, 'BU', from, `${SR}:${s === 'S11' ? 'S12' : 'S22'}`);
    }
    b.w(18, 'BU', plus.take(), `${SR}:33`); b.w(18, 'BU', `${SR}:34`, at('safe').t.a);
    U.estops.forEach((e, i) => b.dev(e, 'estop', i ? `Emergency stop ${i + 1}` : 'Emergency stop')); U.guards.forEach((g, i) => b.dev(g, 'limit', guardN > 1 ? `Guard door ${i + 1}` : 'Guard door'));
  }

  /* one contactor with its flyback diode and its place in the reset loop */
  const coil = (id: string, part: string, desc: string, from: string) => { b.dev(id, part, desc); const d = b.dev(b.next('D'), 'diode-tb', `${id} flyback diode`); b.w(18, 'BU', from, `${id}:A1`, `${d}:K`); b.w(18, 'WH/BU', zero.take(), `${id}:A2`, `${d}:A`); reset.push(id); return `${d}:K2`; };
  const feedback = (ks: string[], key: string) => { b.w(18, 'BU', plus.take(), `${ks[0]}:53`); ks.forEach((q, i) => i && b.w(18, 'BU', `${ks[i - 1]}:54`, `${q}:53`)); b.w(18, 'BU', `${ks.at(-1)!}:54`, at(key).t.a); };
  /** Runs poles through each contactor in series. */
  const through = (awg: number, from: string[], ks: string[]) => ks.reduce((f, q) => f.map((x, i) => { b.w(awg, 'BK', x, `${q}:${2 * i + 1}`); return `${q}:${2 * i + 2}`; }), from);

  U.heaters.forEach((h, j) => {
    const poles = legs[j].length, name = h.i.name, bp = pickHeaterBreaker(P, `cb:${h.dev}`, name, `CB${cbN + 1}`, h.amps, poles), cb = b.dev(`CB${++cbN}`, bp, name), awg = wireFor(getPart(bp).p.amps);
    feed(cb, legs[j]);
    const kp = pickContactor(P, `k:${h.dev}`, name, h.ks, h.amps, false), bus = safeBus[groupOf(h.dev)], out = through(awg, legs[j].map((_, i) => `${cb}:${2 * i + 2}`), h.ks);
    const sp = pickSsr(P, `ssr:${h.dev}`, name, h.ssr, h.amps, t); b.dev(h.ssr, sp, name); gnd(Math.max(10, Math.min(14, awg)), `${h.ssr}:PE`);
    const [pi, po] = powT.pass(), [ri, ro] = powT.pass();
    b.w(awg, 'BK', out[0], `${h.ssr}:L1`); b.w(awg, 'BK', `${h.ssr}:T1`, pi); b.w(awg, 'BK', po, `${h.dev}:1`);
    b.w(awg, poles === 2 ? 'BK' : 'WH', poles === 2 ? out[1] : NB!.take(), ri); b.w(awg, poles === 2 ? 'BK' : 'WH', ro, `${h.dev}:2`);
    b.dev(h.dev, 'heater-500', name, { volts: h.i.volts, wattsIn: h.i.watts, proc: h.proc, sheath: 30 / h.i.watts }); gnd(awg, `${h.dev}:PE`);
    // The high-limit switch sits in the contactor coil circuit, so it works with the controller unplugged.
    b.dev(h.ts, 'tstat', `${name} high limit`, { proc: h.proc, trip: h.i.limit }); const [ti, to] = sigT.pass(), [qi, qo] = sigT.pass(); b.w(18, 'BU', bus.take(), ti); b.w(18, 'BU', to, `${h.ts}:1`); b.w(18, 'BU', `${h.ts}:2`, qo);
    h.ks.reduce((from, q, i) => coil(q, kp, `${name} safety contactor${i ? ' 2' : ''}`, from), qi); feedback(h.ks, `fb:${h.dev}`);
    const s = at(`ssr:${h.dev}`).t.a; if (isClick) { b.w(18, 'BU', plus.take(), `${h.ssr}:A1`); b.w(18, 'BU', `${h.ssr}:A2`, s); } else { b.w(18, 'BU', s, `${h.ssr}:A1`); b.w(18, 'WH/BU', `${h.ssr}:A2`, zero.take()); }
  });
  U.motors.forEach(m => {
    const name = m.i.name, bp = pickMotorBreaker(P, `cb:${m.dev}`, name, `CB${cbN + 1}`, m.flc), cb = b.dev(`CB${++cbN}`, bp, name), awg = wireFor(getPart(bp).p.amps), kp = pickContactor(P, `k:${m.dev}`, name, m.ks, m.flc, true), op = pickOverload(P, `ol:${m.dev}`, name, m.ol, m.flc), bus = safeBus[groupOf(m.dev)];
    feed(cb, [0, 1, 2]);
    const out = through(awg, ['2', '4', '6'].map(x => `${cb}:${x}`), m.ks); b.dev(m.ol, op, `${name} overload`, { fla: m.flc });
    b.dev(m.dev, 'motor-1hp', name, { hp: m.i.hp, volts: three480 ? 460 : 208, fla: m.flc, inertia: +(0.00451 * m.i.hp).toFixed(5) });
    out.forEach((x, i) => { const [pi, po] = powT.pass(); b.w(awg, 'BK', x, `${m.ol}:${2 * i + 1}`); b.w(awg, 'BK', `${m.ol}:${2 * i + 2}`, pi); b.w(awg, 'BK', po, `${m.dev}:T${i + 1}`); }); gnd(awg, `${m.dev}:PE`);
    b.w(18, 'BU', at(`run:${m.dev}`).t.a, `${m.ol}:95`); m.ks.reduce((from, q, i) => coil(q, kp, `${name} contactor${i ? ' 2' : ''}`, from), `${m.ol}:96`); feedback(m.ks, `fb:${m.dev}`); void bus;
  });
  U.valves.forEach(v => {
    const [pi, po] = sigT.pass(), d = b.next('D'), i = v.i as Extract<Item, { k: 'valve' }>, slim = io.at.has(`slim:${v.id}`); b.dev(d, 'diode-tb', `${v.id} flyback diode`);
    if (slim) {
      const id = b.dev(b.next('CR'), 'ssr-slim', `${v.name} driver`), s = at(`slim:${v.id}`).t.a; b.w(18, 'BU', safeBus[groupOf(v.id)].take(), `${id}:+`); b.w(18, 'BU', `${id}:-`, `${d}:K`);
      if (isClick) { b.w(18, 'BU', plus.take(), `${id}:A1`); b.w(18, 'BU', `${id}:A2`, s); } else { b.w(18, 'BU', s, `${id}:A1`); b.w(18, 'WH/BU', `${id}:A2`, zero.take()); }
    } else b.w(18, 'BU', at(v.id).t.a, `${d}:K`);
    b.w(18, 'BU', `${d}:K2`, pi); b.w(18, 'WH/BU', zero.take(), `${d}:A`);
    b.dev(v.id, i.rest === 'air' ? 'valve-air' : i.rest === 'no' ? 'valve-no' : 'valve-nc', v.name, { coilW: i.watts }); b.w(18, 'BU', po, `${v.id}:1`); b.w(18, 'WH/BU', `${v.id}:2`, zero.take());
  });
  const slimWhy = (v: PointU[]) => v.length && P.list.push({ key: 'slim', role: 'Valve driver', serves: v.map(x => x.name).join(', '), devs: b.devs.filter(d => d.part === 'ssr-slim').map(d => d.id), part: 'ssr-slim', why: 'These valves draw more than a controller output should switch, so each gets a small DC solid state relay.', options: [], mine: false, best: '' }); slimWhy(slimValves);

  /* ---- controller, buttons, lights ---- */
  const cpu = b.dev(io.id, io.part, 'Controller'); io.mods.forEach(m => b.dev(m.id, m.part, m.desc, {}, { parent: cpu, slot: m.slot, zone: 'panel' }));
  b.w(18, 'BU', plus.take(), `${cpu}:V+`); b.w(18, 'WH/BU', zero.take(), `${cpu}:V-`);
  // CLICK's plug takes nothing thicker than 16 AWG and the ground bar nothing thinner than 14, so a terminal goes between.
  if (isClick) { const [gi, go] = sigT.pass(); gnd(14, gi); b.w(16, 'GN/YE', go, `${cpu}:PE`); } else gnd(14, `${cpu}:PE`);
  for (const c of io.commons) b.w(18, c.to === '0' ? 'WH/BU' : 'BU', c.to === '0' ? zero.take() : c.to === '24' ? plus.take() : safeBus[c.to === 'safe1' ? 1 : 0].take(), c.ref);
  b.dev('PB1', 'pb-green', 'Start'); b.w(18, 'BU', plus.take(), 'PB1:3'); b.w(18, 'BU', 'PB1:4', at('start').t.a);
  b.dev('PB2', 'pb-red', 'Stop'); b.w(18, 'BU', plus.take(), 'PB2:1'); b.w(18, 'BU', 'PB2:2', at('stop').t.a);
  if (safe) {
    b.dev('PB3', 'pb-blue', 'Safety reset'); let from = 'SR1:S33';
    // Every contactor's normally closed contact is in the reset loop: one that welded shut keeps the panel from resetting.
    for (const q of reset) { b.w(18, 'BU', from, `${q}:61`); from = `${q}:62`; }
    b.w(18, 'BU', from, 'PB3:3'); b.w(18, 'BU', 'PB3:4', 'SR1:S34');
  }
  for (const [id, part, desc, key] of [['PL1', 'pilot-green', 'Running', 'run'], ['PL2', 'pilot-red', 'Fault', 'fault']]) { b.dev(id, part, desc); const s = at(key).t.a; if (isClick) { b.w(18, 'BU', plus.take(), `${id}:X1`); b.w(18, 'BU', `${id}:X2`, s); } else { b.w(18, 'BU', s, `${id}:X1`); b.w(18, 'WH/BU', `${id}:X2`, zero.take()); } }

  /* ---- sensors ---- */
  const fieldBus = fieldGroups.map((g, i) => { const bus = new Bus(b, `+24 V sensors and devices${fieldGroups.length > 1 ? ` (${i + 1})` : ''}`, [18, 'BU']); b.w(18, 'BU', fused(g.reduce((a, x) => a + x.a, 0), 'Sensors and 24 V devices'), bus.take()); return bus; }), busOf = (u: PointU) => fieldBus[fieldGroups.findIndex(g => g.some(x => x.u === u))];
  for (const u of U.prox) {
    const npn = (u.i as any).out === 'npn', [pi, po] = sigT.pass(); b.dev(u.id, npn ? 'prox-npn' : 'prox-pnp', u.name); b.w(18, 'BU', busOf(u).take(), `${u.id}:BN`); b.w(18, 'WH/BU', `${u.id}:BU`, zero.take()); b.w(18, 'BU', `${u.id}:BK`, po);
    if (npnRelay.includes(u)) { const r = b.dev(b.next('CR'), 'relay-slim', `${u.name} inverter`); b.w(18, 'BU', busOf(u).take(), `${r}:A1`); b.w(18, 'BU', `${r}:A2`, pi); b.w(18, 'BU', plus.take(), `${r}:11`); b.w(18, 'BU', `${r}:14`, at(u.id).t.a); } else b.w(18, 'BU', pi, at(u.id).t.a);
  }
  for (const u of U.switches) { const [pi, po] = sigT.pass(); b.dev(u.id, 'switch-no', u.name); b.w(18, 'BU', plus.take(), `${u.id}:3`); b.w(18, 'BU', `${u.id}:4`, po); b.w(18, 'BU', pi, at(u.id).t.a); }
  const procs: Project['procs'] = [];
  U.xmtrs.forEach((u, j) => { const i = u.i as Extract<Item, { k: 'xmtr' }>, id = `X${j + 1}`, [pi, po] = sigT.pass(); procs.push({ id, name: u.name, kind: 'pressure', unit: i.unit, p: { supply: 0, kf: 0, kv: 0, leak: 0, v0: (i.lo + i.hi) / 2 } }); b.dev(u.id, 'xmtr-p', u.name, { lo: i.lo, hi: i.hi, unit: i.unit, proc: id }); b.w(18, 'BU', busOf(u).take(), `${u.id}:+`); b.w(18, 'BU', `${u.id}:-`, po); b.w(18, 'BU', pi, at(u.id).t.a); });
  const probe = (id: string, kind: 'tc' | 'rtd', desc: string, proc: string) => {
    const c = at(id).t; b.dev(id, kind === 'tc' ? 'tc-k' : c.x ? 'rtd-100' : 'rtd-100-3', desc, { proc });
    // Thermocouple and RTD leads run straight to the module. A plain copper terminal in the way adds error.
    if (kind === 'tc') { b.w(20, 'YE', `${id}:+`, c.p); b.w(20, 'RD', `${id}:-`, c.n); } else if (c.x) { b.w(20, 'RD', `${id}:A`, c.x); b.w(20, 'RD', `${id}:A2`, c.p); b.w(20, 'WH', `${id}:B2`, c.n); b.w(20, 'WH', `${id}:B`, c.c); } else { b.w(20, 'RD', `${id}:A`, c.p); b.w(20, 'WH', `${id}:B2`, c.n); b.w(20, 'WH', `${id}:B`, c.c); }
  };
  for (const h of U.heaters) {
    // Placeholder process: reaches setpoint in about 40 s and can run past the high limit if nothing stops it.
    const dT = h.i.sp - n.ambient; procs.push({ id: h.proc, name: h.i.name, kind: 'thermal', p: { c: (h.i.watts * 40) / dT, ua: Math.min((0.3 * h.i.watts) / dT, h.i.watts / (1.6 * (h.i.limit - n.ambient))) } }); probe(h.sensor, h.i.sensor, `${h.i.name} temperature`, h.proc);
  }
  U.temps.forEach((u, j) => { const id = `T${j + 1}`; procs.push({ id, name: u.name, kind: 'thermal', p: { c: 1e6, ua: 0, v0: 40 + 5 * j } }); probe(u.id, (u.i as any).sensor, u.name, id); });
  for (const u of U.loads) { b.dev(u.id, 'load-24', u.name, { wattsIn: (u.i as Extract<Item, { k: 'load' }>).watts }); b.w(18, 'BU', busOf(u).take(), `${u.id}:+`); b.w(18, 'WH/BU', `${u.id}:-`, zero.take()); }

  gnd(pw, `${PS}:PE`); gnd(Math.min(14, dcw), zero.take());
  b.dev('GB1', `gnd-${GB.length + 2}`, 'Ground bar');
  for (const x of [raw, zero, plus, ...safeBus, ...fieldBus]) x.close(spareT); NB?.close(1); sigT.close(spareT); powT.close(1);
  return { devs: b.devs, wires: b.wires, procs, units: U, io, other, picks: P.list, safe, feeder: { amps: feederA, awg: fa, load }, dc: { amps: dcAmps, part: psuPart }, notes };
}

import type { Diagram, GNode } from '../types';

/**
 * Dataflow runtime in the spirit of a LabVIEW timed loop: nodes fire once per iteration in
 * dependency order, and a Feedback Node is the only legal way to close a cycle.
 */
export type PortT = 'b' | 'n';
export interface BlockCtx { get(tag: string): number; set(tag: string, v: number): void; dt: number; t: number }
export interface BlockDef {
  name: string; group: 'I/O' | 'Panel' | 'Numeric' | 'Compare' | 'Boolean' | 'Timing' | 'Control' | 'Signal';
  in: [string, PortT][]; out: [string, PortT][];
  params: { k: string; label: string; def: any; kind?: 'tag-in' | 'tag-out' }[];
  run(i: number[], p: any, s: any, c: BlockCtx): number[];
}
const b = (x: unknown) => (x ? 1 : 0);
const D = (d: BlockDef) => d;
const bin = (name: string, group: BlockDef['group'], f: (a: number, b: number) => number, inT: PortT, outT: PortT) =>
  D({ name, group, in: [['x', inT], ['y', inT]], out: [['', outT]], params: [], run: ([x, y]) => [f(x, y)] });

export const BLOCKS: Record<string, BlockDef> = {
  in: D({ name: 'I/O read', group: 'I/O', in: [], out: [['', 'n']], params: [{ k: 'tag', label: 'Channel', def: '', kind: 'tag-in' }], run: (_i, p, _s, c) => [c.get(p.tag)] }),
  out: D({ name: 'I/O write', group: 'I/O', in: [['', 'n']], out: [], params: [{ k: 'tag', label: 'Channel', def: '', kind: 'tag-out' }], run: ([x], p, _s, c) => { c.set(p.tag, x); return []; } }),
  ctl: D({ name: 'Numeric control', group: 'Panel', in: [], out: [['', 'n']], params: [{ k: 'name', label: 'Name', def: 'Setpoint' }, { k: 'def', label: 'Default', def: 0 }, { k: 'min', label: 'Min', def: 0 }, { k: 'max', label: 'Max', def: 100 }], run: (_i, p, _s, c) => [c.get(p.name)] }),
  btn: D({ name: 'Boolean control', group: 'Panel', in: [], out: [['', 'b']], params: [{ k: 'name', label: 'Name', def: 'Enable' }, { k: 'def', label: 'Default', def: 0 }], run: (_i, p, _s, c) => [b(c.get(p.name))] }),
  ind: D({ name: 'Numeric indicator', group: 'Panel', in: [['', 'n']], out: [], params: [{ k: 'name', label: 'Name', def: 'Value' }, { k: 'unit', label: 'Unit', def: '' }], run: ([x], p, _s, c) => { c.set(p.name, x); return []; } }),
  led: D({ name: 'Boolean indicator', group: 'Panel', in: [['', 'b']], out: [], params: [{ k: 'name', label: 'Name', def: 'Alarm' }], run: ([x], p, _s, c) => { c.set(p.name, b(x)); return []; } }),
  num: D({ name: 'Constant', group: 'Numeric', in: [], out: [['', 'n']], params: [{ k: 'v', label: 'Value', def: 0 }], run: (_i, p) => [+p.v] }),
  add: bin('Add', 'Numeric', (x, y) => x + y, 'n', 'n'), sub: bin('Subtract', 'Numeric', (x, y) => x - y, 'n', 'n'),
  mul: bin('Multiply', 'Numeric', (x, y) => x * y, 'n', 'n'), div: bin('Divide', 'Numeric', (x, y) => x / y, 'n', 'n'),
  scale: D({ name: 'Scale', group: 'Numeric', in: [['', 'n']], out: [['', 'n']], params: [{ k: 'x0', label: 'In low', def: 4 }, { k: 'x1', label: 'In high', def: 20 }, { k: 'y0', label: 'Out low', def: 0 }, { k: 'y1', label: 'Out high', def: 100 }], run: ([x], p) => [+p.y0 + ((x - p.x0) * (p.y1 - p.y0)) / (p.x1 - p.x0)] }),
  gt: bin('Greater?', 'Compare', (x, y) => b(x > y), 'n', 'b'), lt: bin('Less?', 'Compare', (x, y) => b(x < y), 'n', 'b'),
  rng: D({ name: 'In range?', group: 'Compare', in: [['x', 'n']], out: [['', 'b']], params: [{ k: 'lo', label: 'Low', def: 0 }, { k: 'hi', label: 'High', def: 100 }], run: ([x], p) => [b(x >= p.lo && x <= p.hi)] }),
  hys: D({ name: 'Hysteresis', group: 'Compare', in: [['x', 'n']], out: [['', 'b']], params: [{ k: 'on', label: 'On at', def: 50 }, { k: 'off', label: 'Off at', def: 45 }], run: ([x], p, s) => { const up = +p.on > +p.off; if (up ? x >= p.on : x <= p.on) s.q = 1; else if (up ? x <= p.off : x >= p.off) s.q = 0; return [s.q ?? 0]; } }),
  sel: D({ name: 'Select', group: 'Compare', in: [['T', 'n'], ['s', 'b'], ['F', 'n']], out: [['', 'n']], params: [], run: ([t, s, f]) => [s ? t : f] }),
  and: bin('AND', 'Boolean', (x, y) => b(x && y), 'b', 'b'), or: bin('OR', 'Boolean', (x, y) => b(x || y), 'b', 'b'), xor: bin('XOR', 'Boolean', (x, y) => b(!!x !== !!y), 'b', 'b'),
  not: D({ name: 'NOT', group: 'Boolean', in: [['', 'b']], out: [['', 'b']], params: [], run: ([x]) => [b(!x)] }),
  latch: D({ name: 'Latch (reset wins)', group: 'Boolean', in: [['S', 'b'], ['R', 'b']], out: [['Q', 'b']], params: [], run: ([S, R], _p, s) => { if (R) s.q = 0; else if (S) s.q = 1; return [s.q ?? 0]; } }),
  edge: D({ name: 'Rising edge', group: 'Boolean', in: [['', 'b']], out: [['', 'b']], params: [], run: ([x], _p, s) => { const r = b(x && !s.p); s.p = x; return [r]; } }),
  ton: D({ name: 'On delay', group: 'Timing', in: [['', 'b']], out: [['', 'b']], params: [{ k: 'ms', label: 'Delay, ms', def: 500 }], run: ([x], p, s, c) => { s.a = x ? (s.a ?? 0) + c.dt * 1000 : 0; return [b(x && s.a >= p.ms)]; } }),
  pulse: D({ name: 'Pulse train', group: 'Timing', in: [['en', 'b']], out: [['', 'b']], params: [{ k: 'ms', label: 'Period, ms', def: 1000 }], run: ([e], p, _s, c) => [b(e && (c.t * 1000) % p.ms < p.ms / 2)] }),
  fb: D({ name: 'Feedback node', group: 'Timing', in: [['', 'n']], out: [['', 'n']], params: [{ k: 'init', label: 'Initial', def: 0 }], run: ([x], p, s) => { const o = s.z ?? +p.init; s.z = x; return [o]; } }),
  pid: D({ name: 'PID', group: 'Control', in: [['en', 'b'], ['SP', 'n'], ['PV', 'n']], out: [['CV %', 'n']], params: [{ k: 'kp', label: 'Kp, %/unit', def: 2 }, { k: 'ki', label: 'Ki, %/unit/s', def: 0.05 }, { k: 'kd', label: 'Kd, %·s/unit', def: 0 }], run: ([en, sp, pv], p, s, c) => {
    if (!en || Number.isNaN(pv)) { s.i = 0; s.pv = pv; return [0]; }
    const e = sp - pv, raw = p.kp * e + (s.i ?? 0) - (p.kd * (pv - (Number.isNaN(s.pv) ? pv : s.pv ?? pv))) / c.dt, cv = Math.max(0, Math.min(100, raw));
    if (raw === cv || Math.sign(e) !== Math.sign(raw - cv)) s.i = (s.i ?? 0) + p.ki * e * c.dt;
    s.pv = pv; return [cv];
  } }),
  tpo: D({ name: 'Time-proportioning output', group: 'Control', in: [['%', 'n']], out: [['', 'b']], params: [{ k: 'ms', label: 'Window, ms', def: 1000 }], run: ([x], p, _s, c) => [b(((c.t * 1000) % p.ms) / p.ms < x / 100)] }),
  ramp: D({ name: 'Rate limiter', group: 'Control', in: [['', 'n']], out: [['', 'n']], params: [{ k: 'rate', label: 'Units per s', def: 5 }], run: ([x], p, s, c) => { const d = p.rate * c.dt; s.y = s.y === undefined ? x : s.y + Math.max(-d, Math.min(d, x - s.y)); return [s.y]; } }),
  lpf: D({ name: 'Low-pass filter', group: 'Signal', in: [['', 'n']], out: [['', 'n']], params: [{ k: 'tau', label: 'Time constant, s', def: 0.2 }], run: ([x], p, s, c) => { s.y = s.y === undefined || Number.isNaN(s.y) ? x : s.y + ((x - s.y) * c.dt) / (+p.tau + c.dt); return [s.y]; } }),
  sine: D({ name: 'Sine generator', group: 'Signal', in: [], out: [['', 'n']], params: [{ k: 'hz', label: 'Hz', def: 1 }, { k: 'amp', label: 'Amplitude', def: 1 }, { k: 'off', label: 'Offset', def: 0 }], run: (_i, p, _s, c) => [+p.off + p.amp * Math.sin(2 * Math.PI * p.hz * c.t)] }),
};

/** Dependency order, or the ids stuck in a cycle that has no feedback node. */
export function schedule(d: Diagram): { order: GNode[]; cycle: string[] } {
  const by = new Map(d.nodes.map(n => [n.id, n])), left = new Map<string, Set<string>>();
  for (const n of d.nodes) left.set(n.id, new Set(n.t === 'fb' ? [] : d.wires.filter(w => w.to[0] === n.id && by.has(w.from[0])).map(w => w.from[0])));
  const order: GNode[] = [];
  for (let go = true; go;) {
    go = false;
    for (const [id, s] of left) if (![...s].some(x => left.has(x))) { order.push(by.get(id)!); left.delete(id); go = true; }
  }
  return { order, cycle: [...left.keys()] };
}

export class DiagramRuntime {
  readonly order: GNode[]; readonly cycle: string[];
  vals = new Map<string, number[]>();
  private st = new Map<string, any>();
  private src = new Map<string, ([string, number] | null)[]>();
  acc = 0; iterations = 0;
  constructor(readonly d: Diagram) {
    const s = schedule(d); this.order = s.order; this.cycle = s.cycle;
    for (const n of d.nodes) {
      this.src.set(n.id, (BLOCKS[n.t]?.in ?? []).map((_, k) => d.wires.find(w => w.to[0] === n.id && w.to[1] === k)?.from ?? null));
      this.st.set(n.id, {}); this.vals.set(n.id, []);
    }
  }
  tick(c: Omit<BlockCtx, 'dt'>) {
    if (this.cycle.length) return; // LabVIEW would refuse to run: broken arrow
    const dt = this.d.ms / 1000, ctx: BlockCtx = { ...c, get: c.get, set: c.set, dt, t: c.t };
    for (const n of this.order) {
      const ins = this.src.get(n.id)!.map(f => (f ? this.vals.get(f[0])?.[f[1]] ?? 0 : 0));
      this.vals.set(n.id, BLOCKS[n.t].run(ins, n.p, this.st.get(n.id), ctx));
    }
    this.iterations++;
  }
}

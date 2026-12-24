import type { Dev, PartDef, Project, Wire } from '../types';
import type { PointSpec } from './controllers';

/** Static view of the wiring: which terminals are the same net, and what each net is fed from. */
export class Circuit {
  private up = new Map<string, string>();
  readonly parts = new Map<string, { d: Dev; p: PartDef }>();
  readonly byTerm = new Map<string, Wire[]>();
  constructor(readonly pr: Project, readonly cat: (id: string) => PartDef, through: 'wires' | 'closed' = 'wires') {
    for (const d of pr.devs) this.parts.set(d.id, { d, p: cat(d.part) });
    for (const w of pr.wires) { this.join(w.a, w.b); for (const t of [w.a, w.b]) this.byTerm.set(t, [...(this.byTerm.get(t) ?? []), w]); }
    for (const { d, p } of this.parts.values()) if (p.model === 'gnd') this.join('ENC:PE', `${d.id}:${p.terms[0].id}`);
    for (const { d, p } of this.parts.values()) for (const [a, b] of this.links(d, p, through)) this.join(`${d.id}:${a}`, `${d.id}:${b}`);
  }
  /** Terminal pairs joined inside a part. 'closed' also follows switches, contacts and fuses. */
  links(d: Dev, p: PartDef, mode: 'wires' | 'closed'): [string, string][] {
    const q = { ...p.p, ...d.props }, out: [string, string][] = [...((q.ties ?? []) as [string, string][])];
    if (p.model === 'strip') {
      for (let k = 1; k <= q.poles; k++) out.push([`${k}A`, `${k}B`]);
      for (const g of (q.jumpers ?? []) as number[][]) for (let i = 1; i < g.length; i++) out.push([`${g[i - 1]}A`, `${g[i]}A`]);
    }
    if (p.model === 'pdb') for (const t of p.terms) if (t.id.length > 1) out.push([t.id[0], t.id]);
    if (p.model === 'diode') for (const x of ['A', 'K']) if (p.terms.some(t => t.id === `${x}2`)) out.push([x, `${x}2`]);
    if (p.model === 'gnd') for (const t of p.terms.slice(1)) out.push([p.terms[0].id, t.id]);
    if (mode === 'closed') {
      if (p.model === 'ocpd') for (let k = 0; k < q.poles; k++) out.push([`${2 * k + 1}`, `${2 * k + 2}`]);
      if (p.model === 'disc') out.push(['1', '2'], ['3', '4'], ['5', '6']);
      if (p.model === 'overload') out.push(['1', '2'], ['3', '4'], ['5', '6'], ['95', '96']);
      if (['relay', 'operator', 'safety'].includes(p.model)) for (const c of q.contacts) out.push([c.a, c.b]);
      if (p.model === 'procsw') out.push(['1', '2']);
      if (p.model === 'ssrac') out.push(['L1', 'T1']);
      if (p.model === 'ssrdc') out.push(['+', '-']);
      for (const s of (q.points ?? []) as PointSpec[]) { if (s.t === 'dosrc') out.push([s.s, s.a]); if (s.t === 'dosink' || s.t === 'rly') out.push([s.a, s.c]); }
    }
    return out;
  }
  root(t: string): string { const u = this.up.get(t); if (u === undefined || u === t) return t; const r = this.root(u); this.up.set(t, r); return r; }
  private join(a: string, b: string) { const x = this.root(a), y = this.root(b); if (x !== y) this.up.set(x, y); }
  same(a: string, b: string) { return this.root(a) === this.root(b); }
  /** All device terminals on the net of t. */
  net(t: string): string[] {
    const r = this.root(t), out: string[] = [];
    for (const { d, p } of this.parts.values()) for (const x of p.terms) if (this.root(`${d.id}:${x.id}`) === r) out.push(`${d.id}:${x.id}`);
    return out;
  }
  /** Everything reachable from `start` with contacts closed. Stops at breakers and fuses unless told to look past them, and at any terminal `wall` turns away. */
  region(start: string[], past = false, wall: (t: string) => boolean = () => false) {
    const terms = new Set(start), wires = new Set<Wire>(), stack = [...start];
    while (stack.length) {
      const t = stack.pop()!, [id, tid] = t.split(/:(.*)/s), x = this.parts.get(id);
      for (const w of this.byTerm.get(t) ?? []) { wires.add(w); const o = w.a === t ? w.b : w.a; if (!terms.has(o) && !wall(o)) { terms.add(o); stack.push(o); } }
      if (!x || (x.p.model === 'ocpd' && !past) || x.p.model === 'mains') continue;
      for (const [a, b] of this.links(x.d, x.p, 'closed')) for (const [m, n] of [[a, b], [b, a]]) if (m === tid && !terms.has(`${id}:${n}`) && !wall(`${id}:${n}`)) { terms.add(`${id}:${n}`); stack.push(`${id}:${n}`); }
    }
    return { terms, wires };
  }
  wired(t: string) { return this.byTerm.has(t); }
  of(model: string) { return [...this.parts.values()].filter(x => x.p.model === model); }
}

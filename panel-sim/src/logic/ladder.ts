import type { LNode, LOut, Rung } from '../types';
import { evaluate, type Env } from './expr';

export interface TimerState { acc: number; done: boolean; last?: boolean }

/** Scans a ladder program over a flat tag table, the way a small PLC does: read, solve top to bottom, write. */
export class LadderRuntime {
  /** Power state of every element after the last scan, for the live view. */
  flow = new WeakMap<object, boolean>();
  timers = new Map<string, TimerState>();
  private prev = new WeakMap<object, boolean>();
  private pid = new WeakMap<object, { i: number; pv: number }>();
  errors: string[] = [];
  constructor(public rungs: Rung[], readonly tags: Map<string, number>) {}

  private env: Env = {
    id: n => {
      const v = this.tags.get(n);
      if (v === undefined) throw new Error(`Unknown tag ${n}`);
      return v;
    },
    call: n => { throw new Error(`Unknown function ${n}`); },
  };
  private ev(e: string) { try { return evaluate(e, this.env); } catch (x) { this.err((x as Error).message); return NaN; } }
  private err(m: string) { if (!this.errors.includes(m)) this.errors.push(m); }

  private node(n: LNode, inp: boolean): boolean {
    let r = false;
    switch (n.k) {
      case 'ser': r = inp; for (const c of n.c) r = this.node(c, r); break;
      case 'par': for (const c of n.c) r = this.node(c, inp) || r; if (!n.c.length) r = inp; break;
      case 'cmp': r = inp && !!this.ev(n.e); break;
      default: {
        const v = !!(this.tags.get(n.t) ?? 0), p = this.prev.get(n) ?? v;
        this.prev.set(n, v);
        r = inp && (n.k === 'no' ? v : n.k === 'nc' ? !v : n.k === 're' ? v && !p : !v && p);
      }
    }
    this.flow.set(n, r);
    return r;
  }

  private out(o: LOut, on: boolean, dt: number) {
    this.flow.set(o, on);
    const T = this.tags;
    switch (o.k) {
      case 'out': T.set(o.t, +on); break;
      case 'set': if (on) T.set(o.t, 1); break;
      case 'rst': if (on) T.set(o.t, 0); break;
      case 'math': if (on) { const v = this.ev(o.e); if (!Number.isNaN(v)) T.set(o.t, v); } break;
      case 'ton': case 'tof': {
        const s = this.tm(o.t);
        if (o.k === 'ton') { s.acc = on ? Math.min(o.ms, s.acc + dt * 1000) : 0; s.done = on && s.acc >= o.ms; }
        else { s.acc = on ? 0 : Math.min(o.ms, s.acc + dt * 1000); s.done = on || (s.last !== undefined && s.acc < o.ms && s.done); }
        s.last = on; T.set(o.t, +s.done); T.set(o.t.replace(/^T/, 'TD'), s.acc);
        break;
      }
      case 'ctu': {
        const s = this.tm(o.t);
        if (on && !s.last) s.acc++;
        s.last = on;
        if (o.rst && T.get(o.rst)) s.acc = 0;
        s.done = s.acc >= o.n; T.set(o.t, +s.done); T.set(o.t.replace(/^CT/, 'CTD'), s.acc);
        break;
      }
      case 'pid': {
        if (!on) { this.pid.delete(o); T.set(o.t, 0); break; }
        const pv = this.ev(o.pv), sp = this.ev(o.sp), s = this.pid.get(o) ?? { i: 0, pv }, e = sp - pv;
        const p = o.kp * e, d = (-o.kd * (pv - s.pv)) / dt, raw = p + s.i + d, cv = Math.max(0, Math.min(100, raw));
        if (raw === cv || Math.sign(e) !== Math.sign(raw - cv)) s.i += o.ki * e * dt;
        s.pv = pv; this.pid.set(o, s); if (!Number.isNaN(cv)) T.set(o.t, cv);
      }
    }
  }
  private tm(t: string) { let s = this.timers.get(t); if (!s) this.timers.set(t, (s = { acc: 0, done: false })); return s; }

  scan(dt: number) {
    this.tags.set('SC1', 1); // always on
    for (const r of this.rungs) { const p = this.node(r.in, true); for (const o of r.out) this.out(o, p, dt); }
  }
}

/** Every tag a program reads or writes, for cross-checking against real I/O. */
export function ladderTags(rungs: Rung[]) {
  const reads = new Set<string>(), writes = new Set<string>();
  const ids = (e: string) => { for (const m of e.matchAll(/"[^"]*"|\b[A-Z][A-Z]*\d+\b/g)) if (!m[0].startsWith('"')) reads.add(m[0]); };
  const walk = (n: LNode) => { if (n.k === 'ser' || n.k === 'par') n.c.forEach(walk); else if (n.k === 'cmp') ids(n.e); else reads.add((n as { t: string }).t); };
  for (const r of rungs) {
    walk(r.in);
    for (const o of r.out) { writes.add(o.t); if (o.k === 'math') ids(o.e); if (o.k === 'pid') { ids(o.pv); ids(o.sp); } if (o.k === 'ctu' && o.rst) reads.add(o.rst); }
  }
  return { reads, writes };
}

import type { LabDev, LabProject, Product, Step } from './types';
import { eq } from './catalog';
import { distances } from './floor';
import { fits, runProfile, runVibe } from './physics';

/* ------------------------------------------------------------------ calendar */
const DAY = 1440, WEEK = 7 * DAY;
/** Working hours. Time zero is the start of Monday's shift. */
export class Calendar {
  readonly on: number; constructor(readonly hours: number, readonly days: number) { this.on = Math.min(24, Math.max(0.5, hours)) * 60; }
  get weekMin() { return this.on * this.days; }
  open(t: number) { const w = ((t % WEEK) + WEEK) % WEEK; return w / DAY < this.days && w % DAY < this.on - 1e-9; }
  next(t: number) { if (this.open(t)) return t; let d = Math.floor(t / DAY) * DAY; while (!this.open(d) || d < t) d += DAY; return d; }
  /** When the shift running at t ends. Round-the-clock shifts join up. */
  close(t: number) { let e = Math.floor(t / DAY) * DAY + this.on; for (let k = 0; k < 7 && this.on >= DAY && this.open(e); k++) e += DAY; return this.on >= DAY && this.days === 7 ? Infinity : e; }
  /** The moment that many working minutes after t have been used up. */
  add(t: number, m: number) { if (m <= 0) return t; t = this.next(t); for (;;) { const c = this.close(t); if (t + m <= c + 1e-9) return t + m; m -= c - t; t = this.next(c); } }
  /** Working minutes between two moments. */
  work(a: number, b: number) { const f = (t: number) => { const w = Math.floor(t / WEEK), r = t - w * WEEK, d = Math.floor(r / DAY); return w * this.weekMin + Math.min(d, this.days) * this.on + (d < this.days ? Math.min(this.on, r - d * DAY) : 0); }; return b > a ? f(b) - f(a) : 0; }
}

/* -------------------------------------------------------------------- random */
const mix = (h: number) => { h = Math.imul(h ^ (h >>> 16), 0x7feb352d); h = Math.imul(h ^ (h >>> 15), 0x4182bed5); return (h ^ (h >>> 16)) >>> 0; };
/** A private stream for each thing that varies, so a what-if run meets the same luck as the baseline. */
const stream = (...k: number[]) => { let a = 0x9e3779b9; for (const x of k) a = mix((a ^ Math.floor(x)) + 0x9e3779b9 + (a << 6)); return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
/** Gamma variate with mean 1 and the given spread. A spread of 1 is the exponential distribution. */
export function gamma(cv: number, r: () => number): number {
  if (cv <= 0) return 1; const k = 1 / (cv * cv); let boost = 1, a = k; if (a < 1) { boost = Math.pow(Math.max(1e-12, r()), 1 / a); a += 1; }
  const d = a - 1 / 3, c = 1 / Math.sqrt(9 * d); for (;;) { let x: number, v: number; do { const u = Math.max(1e-12, r()); x = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r()); v = (1 + c * x) ** 3; } while (v <= 0); const u = Math.max(1e-12, r()); if (Math.log(u) < 0.5 * x * x + d - d * v + d * Math.log(v)) return (d * v * boost) / k; }
}

/* ---------------------------------------------------------------- run times */
/** Can this machine do this step at all, how many fit, and how long does a run of n take? */
export function ability(d: LabDev, s: Step, p: Product): { ok: boolean; cap: number; min: (n: number) => number; ln2: (n: number) => number; why?: string } {
  const e = eq(d), none = () => 0;
  if (s.kind === 'thermal' && s.thermal) {
    if (!e.ch) return { ok: false, cap: 0, min: none, ln2: none, why: 'is not a chamber' }; const room = fits(e.ch.vol, p.size), th = s.thermal; if (!room) return { ok: false, cap: 0, min: none, ln2: none, why: `is too small for ${p.name}` };
    if (th.lo < e.ch.lo || th.hi > e.ch.hi) return { ok: false, cap: 0, min: none, ln2: none, why: `only covers ${e.ch.lo} to ${e.ch.hi} °C` };
    const cap = Math.min(s.load, room), full = runProfile(e.ch, th, p, cap); if (!full.reaches) return { ok: false, cap: 0, min: none, ln2: none, why: 'cannot reach temperature with this load' };
    return { ok: true, cap, min: n => runProfile(e.ch!, th, p, n).min, ln2: n => runProfile(e.ch!, th, p, n).ln2Kg };
  }
  if (s.kind === 'vibe' && s.vibe) { if (!e.sh) return { ok: false, cap: 0, min: none, ln2: none, why: 'is not a shaker' }; const v = runVibe(e.sh, s.vibe, p.kg, s.load); return { ok: v.ok, cap: s.load, min: () => v.min, ln2: none, why: v.ok ? undefined : 'is overloaded by this test' }; }
  return { ok: true, cap: Math.max(1, s.load), min: n => s.run + s.perUnit * n, ln2: none };
}
export const nextStep = (p: Product, i: number) => { for (let k = i + 1; k < p.route.length; k++) if (!p.route[k].rework) return k; return -1; };
export const MAX_TRIES = 3;
/** Average number of times a released unit goes through each step, counting repeats and rework. */
export function visits(p: Product): number[] {
  const v = p.route.map(() => 0); let reach = 1;
  p.route.forEach((s, i) => { if (s.rework) return; const f = 1 - s.yield, to = s.fail ? p.route.findIndex(q => q.id === s.fail) : -1; if (to < 0) { v[i] += reach; reach *= s.yield; } else { v[i] += reach * (1 + f + f * f); v[to] += reach * (f + f * f); reach *= 1 - f ** MAX_TRIES; } });
  return v;
}

/* ----------------------------------------------------------------- simulation */
export type State = 'run' | 'setup' | 'hold' | 'down';
export const BUCKETS = ['test', 'redo', 'handle', 'move', 'batch', 'machine', 'people', 'closed'] as const;
export type Bucket = (typeof BUCKETS)[number];
type Tally = Record<Bucket, number>;
export interface Seg { dev: string; t0: number; t1: number; s: State; p: number; step: number; n: number }
export interface Walk { op: number; t0: number; t1: number; from: string; via: string; to: string; n: number; p: number }
export interface Mark { u: number; t: number; at: string; s: 'wait' | 'in' | 'gone'; p: number }
export interface Trace { t0: number; t1: number; segs: Seg[]; walks: Walk[]; marks: Mark[]; ops: string[] }
export interface Station { id: string; group: string; run: number; setup: number; hold: number; down: number; runs: number; fill: number }
export interface Out {
  week: number; released: number; lead: number; p90: number; wip: number; grow: number; fpy: number; scrap: number; walkM: number; ln2: number; over: number;
  spent: Tally; stations: Station[]; ops: { role: string; walk: number; hands: number; attend: number }[]; queue: Record<string, number>; done: number[]; trace?: Trace;
}
interface Unit { id: number; p: number; i: number; born: number; at: number; loc: string; tries: number; failed: boolean; ret: number; w: Tally; q: number[] }
interface Mach { d: LabDev; free: boolean; b0: number; b1: number; last: string; life: number; fails: number; st: Station }
interface Op { k: number; role: string; free: boolean; loc: string; walk: number; hands: number; attend: number }
interface Q { p: number; i: number; s: Step; key: string; u: Unit[]; m: { m: Mach; a: ReturnType<typeof ability> }[]; timer: number; int: number; last: number; acc: number[]; snap: number[] }
const blank = (): Tally => ({ test: 0, redo: 0, handle: 0, move: 0, batch: 0, machine: 0, people: 0, closed: 0 });

export interface Plan { lab: LabProject; dist: (a: string, b: string) => number }
export const plan = (lab: LabProject, near?: (a: string, b: string) => number): Plan => ({ lab, dist: near ?? distances(lab).dist });

/**
 * One run of the lab: units arrive, queue, and move through their routes on real machines with real people.
 * Every event is computed exactly; there is no time step.
 */
export function simulate({ lab, dist }: Plan, o: { seed: number; weeks: number; warm: number; trace?: number }): Out {
  const cal = new Calendar(lab.shift.hours, lab.shift.days), T0 = o.warm * WEEK, T1 = T0 + o.weeks * WEEK, clip = (a: number, b: number) => Math.max(0, Math.min(b, T1) - Math.max(a, T0));
  const machs: Mach[] = lab.devs.filter(d => eq(d).group).map((d, k) => ({ d, free: true, b0: 0, b1: 0, last: '', life: eq(d).mtbf ? eq(d).mtbf! * 60 * -Math.log(1 - stream(o.seed, 7, k)()) : Infinity, fails: 0, st: { id: d.id, group: eq(d).group, run: 0, setup: 0, hold: 0, down: 0, runs: 0, fill: 0 } }));
  const ops: Op[] = lab.staff.flatMap(r => Array.from({ length: r.count }, () => r.role)).map((role, k) => ({ k, role, free: true, loc: lab.devs.find(d => eq(d).group === 'Bench')?.id ?? lab.devs[0]?.id ?? '', walk: 0, hands: 0, attend: 0 }));
  const qs: Q[] = lab.products.flatMap((p, pi) => p.route.map((s, i) => ({ p: pi, i, s, key: `${pi}.${i}`, u: [], m: machs.filter(m => eq(m.d).group === s.group).map(m => ({ m, a: ability(m.d, s, p) })).filter(x => x.a.ok), timer: -1, int: 0, last: 0, acc: [0, 0, 0], snap: [] }))), qOf = new Map(qs.map(q => [q.key, q]));
  const src = lab.devs.find(d => eq(d).group === 'Receiving')?.id ?? '';
  // Event queue
  const ht: number[] = [], hf: { n: number; f: () => void }[] = []; let seq = 0, now = 0;
  const less = (a: number, b: number) => ht[a] < ht[b] || (ht[a] === ht[b] && hf[a].n < hf[b].n), sw = (a: number, b: number) => { [ht[a], ht[b]] = [ht[b], ht[a]]; [hf[a], hf[b]] = [hf[b], hf[a]]; };
  const at = (t: number, f: () => void) => { ht.push(t); hf.push({ n: seq++, f }); let i = ht.length - 1; while (i && less(i, (i - 1) >> 1)) { sw(i, (i - 1) >> 1); i = (i - 1) >> 1; } };
  const pop = () => { const t = ht[0], f = hf[0].f; sw(0, ht.length - 1); ht.pop(); hf.pop(); for (let i = 0; ;) { let c = 2 * i + 1; if (c >= ht.length) break; if (c + 1 < ht.length && less(c + 1, c)) c++; if (!less(c, i)) break; sw(i, c); i = c; } now = t; f(); };
  // Measurements
  let uid = 0, alive = 0, wipInt = 0, wipT = 0, good = 0, firstPass = 0, ended = 0, scrap = 0, released = 0, metres = 0, ln2 = 0, over = 0, wip0 = 0; const leads: number[] = [], spent = blank(), done = lab.products.map(() => 0);
  const tr: Trace | undefined = o.trace ? { t0: T0, t1: T0 + o.trace * WEEK, segs: [], walks: [], marks: [], ops: ops.map(x => x.role) } : undefined, inTr = (a: number, b: number) => tr && b > tr.t0 && a < tr.t1;
  const wip = (d: number) => { wipInt += alive * clip(wipT, now); wipT = now; alive += d; }, mark = (u: Unit, at_: string, s: Mark['s'], t = now) => { if (tr && t < tr.t1) tr.marks.push({ u: u.id, t, at: at_, s, p: u.p }); };
  const seg = (m: Mach, a: number, b: number, s: State, p: number, step: number, n: number) => { if (b <= a) return; m.st[s] += clip(a, b); if (inTr(a, b)) tr!.segs.push({ dev: m.d.id, t0: a, t1: b, s, p, step, n }); };
  /** Books a span that people work through: the part when the lab is shut counts as waiting. */
  const span = (m: Mach | null, a: number, b: number, s: State, k: Bucket, us: Unit[], p = 0, step = 0, late = false) => { if (late) { for (const u of us) u.w[k] += b - a; if (m) seg(m, a, b, s, p, step, us.length); return; } const w = cal.work(a, b); for (const u of us) { u.w[k] += w; u.w.closed += b - a - w; } if (m) { const w1 = cal.work(Math.max(a, T0), Math.min(b, T1)), c = clip(a, b); m.st[s] += Math.min(c, w1); m.st.hold += Math.max(0, c - w1); if (inTr(a, b)) shifts(a, b, (x, y, on) => tr!.segs.push({ dev: m.d.id, t0: x, t1: y, s: on ? s : 'hold', p, step, n: us.length })); } };
  /** Cuts a span at every opening and closing time. */
  const shifts = (a: number, b: number, f: (x: number, y: number, on: boolean) => void) => { for (let x = a, g = 0; x < b - 1e-9 && g < 400; g++) { const on = cal.open(x), y = Math.min(b, on ? cal.close(x) : cal.next(x)); f(x, y, on); x = y; } };
  /** Hands-on work that ends just after closing is finished; anything longer is left for the next shift. */
  const hand = (t: number, m: number) => { const c = cal.close(t), late = m > 0 && cal.open(t) && t + m > c && t + m <= c + lab.stay; if (late && now >= T0 && now <= T1) over += t + m - c; return { e: late ? t + m : cal.add(t, m), late }; };
  const join = (u: Unit, i: number) => { u.i = i; u.at = now; const q = qOf.get(`${u.p}.${i}`)!; u.q = [...q.acc]; q.int += q.u.length * clip(q.last, now); q.last = now; q.u.push(u); mark(u, u.loc || src, 'wait'); };
  const leave = (u: Unit, ok: boolean) => { wip(-1); mark(u, u.loc, 'gone'); if (now < T0 || now > T1) return; if (!ok) { scrap++; return; } good++; done[u.p]++; if (!u.failed) firstPass++; ended++; leads.push(now - u.born); for (const b of BUCKETS) spent[b] += u.w[b]; };
  const walkTo = (op: Op, via: string, to: string, trips: number, n: number, p: number) => { const m = dist(op.loc, via) + (via === to ? 0 : (2 * trips - 1) * dist(via, to)), t = m / lab.walk, e = cal.add(now, t); if (now >= T0 && now <= T1) metres += m; op.walk += cal.work(Math.max(now, T0), Math.min(e, T1)); if (inTr(now, e)) tr!.walks.push({ op: op.k, t0: now, t1: e, from: op.loc, via, to, n, p }); op.loc = to; return e; };
  const near = (role: string, loc: string) => { let b: Op | null = null, bd = 1e9; for (const x of ops) if (x.free && x.role === role) { const d = dist(x.loc, loc); if (d < bd) { bd = d; b = x; } } return b; };

  type Job = { m: Mach; q: Q; us: Unit[]; end: number }; const waiting: Job[] = [];
  const settle = (j: Job) => {
    const { m, q, us } = j, s = q.s, P = lab.products[q.p];
    for (const u of us) {
      u.loc = m.d.id; const pass = s.yield >= 1 || stream(o.seed, 3, u.id, q.i, u.tries)() < s.yield;
      if (s.rework) { join(u, u.ret); continue; }
      if (pass) { u.tries = 0; const n = nextStep(P, q.i); if (n < 0) leave(u, true); else join(u, n); continue; }
      u.failed = true; u.tries++; const to = s.fail ? P.route.findIndex(x => x.id === s.fail) : -1; if (to < 0 || u.tries >= MAX_TRIES) leave(u, false); else { u.ret = q.i; join(u, to); }
    }
    if (m.life <= 0) { const e = eq(m.d), r = stream(o.seed, 5, machs.indexOf(m), ++m.fails), fix = (e.mttr ?? 8) * 60 * gamma(0.7, r); m.life = e.mtbf! * 60 * -Math.log(1 - r()); m.b0 = now; m.b1 = now + fix; seg(m, now, now + fix, 'down', q.p, q.i, 0); at(now + fix, () => { m.free = true; }); } else m.free = true;
  };
  const unload = (j: Job): boolean => {
    if (!cal.open(now)) return false; const op = near(j.q.s.role, j.m.d.id); if (!op) return false; op.free = false;
    span(j.m, j.end, now, 'hold', 'people', j.us, j.q.p, j.q.i); const a = walkTo(op, j.m.d.id, j.m.d.id, 1, 0, j.q.p), { e, late } = hand(a, j.q.s.unload); span(j.m, now, a, 'hold', 'move', j.us, j.q.p, j.q.i); span(j.m, a, e, 'setup', 'handle', j.us, j.q.p, j.q.i, late); op.hands += cal.work(Math.max(a, T0), Math.min(e, T1));
    at(e, () => { op.free = true; settle(j); }); return true;
  };
  const start = (q: Q): boolean => {
    const { s, u } = q; if (!u.length) return false; let best: Q['m'][0] | null = null, bd = 1e9;
    for (const x of q.m) if (x.m.free) { const d = dist(u[0].loc || src || x.m.d.id, x.m.d.id); if (d < bd - 1e-9) { bd = d; best = x; } } if (!best) return false;
    const { m, a } = best, k = Math.min(u.length, a.cap); if (k < a.cap && s.wait > 0 && now < u[0].at + s.wait - 1e-6) { if (q.timer !== u[0].at) { q.timer = u[0].at; at(u[0].at + s.wait, () => { q.snap = [now, ...q.acc]; }); } return false; }
    const hands = s.setup + s.handle * k + (m.last && m.last !== q.key ? s.change : 0), needs = hands > 0 || s.attend === 'full', open = cal.open(now); if ((needs || s.attend !== 'none') && !open) return false;
    const mean = a.min(k), P = lab.products[q.p]; if (s.kind !== 'manual' && s.attend !== 'none') { const todo = hands + mean; if (now + todo > cal.close(now) + 1e-6 && todo <= cal.on) return false; }
    const op = needs ? near(s.role, u[0].loc || m.d.id) : null; if (needs && !op) return false;
    q.int += q.u.length * clip(q.last, now); q.last = now; const us = u.splice(0, k), first = us[0], full = us[us.length - 1].at, ready = k < a.cap && s.wait > 0 ? Math.max(full, first.at + s.wait) : full;
    m.free = false; m.st.runs += now >= T0 && now <= T1 ? 1 : 0; m.st.fill += now >= T0 && now <= T1 ? k / a.cap : 0; if (now >= T0 && now <= T1) ln2 += a.ln2(k);
    const b0 = Math.min(now, ready), from = q.snap[0] === b0 ? q.snap.slice(1) : us[us.length - 1].q, rest = q.acc.map((v, i) => v - from[i]); let cut = rest[0] + rest[1] + rest[2] - (now - b0); for (const i of [1, 2, 0]) { const c = Math.min(rest[i], Math.max(0, cut)); rest[i] -= c; cut -= c; }
    for (const x of us) { x.w.batch += b0 - x.at; x.w.people += rest[0]; x.w.machine += rest[1]; x.w.closed += rest[2]; }
    let tA = now, tS = now, late = false; if (op) { op.free = false; tA = walkTo(op, first.loc || src || m.d.id, m.d.id, Math.ceil(k / Math.max(1, P.carry)), k, q.p); ({ e: tS, late } = hand(tA, hands)); op.hands += cal.work(Math.max(tA, T0), Math.min(tS, T1)); }
    span(m, now, tA, 'setup', 'move', us, q.p, q.i); span(m, tA, tS, 'setup', 'handle', us, q.p, q.i, late); m.last = q.key; for (const x of us) mark(x, m.d.id, 'in', tA);
    const R = mean * gamma(s.cv, stream(o.seed, 2, first.id, q.i, first.tries, first.failed ? 1 : 0)), again = !!s.rework, bk = (x: Unit): Bucket => (again || x.tries > 0 ? 'redo' : 'test'); let tE: number;
    if (s.kind === 'manual') { tE = cal.add(tS, R); const w = cal.work(tS, tE); for (const x of us) { x.w[bk(x)] += w; x.w.closed += tE - tS - w; } const at0 = tr?.segs.length ?? 0; span(m, tS, tE, 'run', 'test', [], q.p, q.i); for (let x = at0; tr && x < tr.segs.length; x++) tr.segs[x].n = k; } else { tE = tS + R; m.b0 = tS; m.b1 = tE; for (const x of us) x.w[bk(x)] += R; seg(m, tS, tE, 'run', q.p, q.i, k); }
    m.life -= tE - tS; const j: Job = { m, q, us, end: tE };
    if (op && s.attend === 'full') { const e = s.kind === 'manual' ? cal.add(tE, s.unload) : tE + s.unload; op.attend += clip(tS, tE) - (s.kind === 'manual' ? clip(tS, tE) - cal.work(Math.max(tS, T0), Math.min(tE, T1)) : 0); op.hands += cal.work(Math.max(tE, T0), Math.min(e, T1)); if (s.kind !== 'manual' && now >= T0 && now <= T1) over += Math.max(0, e - cal.close(now)); if (s.kind === 'manual') span(m, tE, e, 'setup', 'handle', us, q.p, q.i); else { for (const x of us) x.w.handle += s.unload; seg(m, tE, e, 'setup', q.p, q.i, k); } at(e, () => { op.free = true; settle(j); }); }
    else { if (op) at(tS, () => { op.free = true; }); at(tE, () => { if (s.unload > 0) waiting.push(j); else settle(j); }); }
    return true;
  };
  const nth = (q: Q) => q.i / lab.products[q.p].route.length;
  /** While units wait, asks all the time what they wait for: a person if any machine stands ready or finished, else a machine. */
  const tick = (t: number) => { if (t <= now) return; const w = cal.work(now, t), c = t - now - w; for (const q of qs) { if (!q.u.length) continue; const idle = q.m.some(x => x.m.free || waiting.some(j => j.m === x.m)); q.acc[idle ? 0 : 1] += w; if (c > 0) q.acc[!idle && q.m.length && q.m.every(x => x.m.b0 <= now && x.m.b1 > now) ? 1 : 2] += c; } };
  const dispatch = () => { for (let go = true; go;) { go = false; for (let i = 0; i < waiting.length; i++) if (unload(waiting[i])) { waiting.splice(i, 1); go = true; break; } if (go) continue; const c = qs.filter(q => q.u.length && q.m.some(x => x.m.free)).sort((a, b) => (lab.rule === 'alone' ? +(b.s.attend === 'none') - +(a.s.attend === 'none') : lab.rule === 'finish' ? nth(b) - nth(a) : 0) || a.u[0].at - b.u[0].at || a.i - b.i); for (const q of c) if (start(q)) { go = true; break; } } };
  // Arrivals
  lab.products.forEach((p, pi) => {
    if (!(p.demand > 0) || !p.route.length) return; const gap = (cal.weekMin * p.lot) / p.demand, first = nextStep(p, -1); let n = 0; if (first < 0) return;
    const come = () => { wip(p.lot); for (let k = 0; k < p.lot; k++) { const u: Unit = { id: pi * 1e6 + uid++, p: pi, i: first, born: now, at: now, loc: src, tries: 0, failed: false, ret: 0, w: blank(), q: [] }; join(u, first); } if (now >= T0 && now <= T1) released += p.lot; at(cal.add(now, gap * gamma(p.arrCv, stream(o.seed, 1, pi, ++n))), come); };
    at(cal.add(0, gap * (pi / Math.max(1, lab.products.length)) * 0.5), come);
  });
  const bell = () => { at(cal.next(Math.floor(now / DAY) * DAY + DAY), bell); }; at(0, bell); at(T0, () => { wip(0); wip0 = alive; });
  let guard = 0; while (ht.length && ht[0] <= T1) { const t = ht[0]; tick(t); while (ht.length && ht[0] <= t) pop(); dispatch(); if (++guard > 4e6) break; }
  now = T1; wip(0); for (const q of qs) q.int += q.u.length * clip(q.last, T1); leads.sort((a, b) => a - b); const span_ = T1 - T0, W = o.weeks, avg = (f: number) => (good ? f / good : 0);
  for (const b of BUCKETS) spent[b] = avg(spent[b]);
  return {
    week: good / W, released: released / W, lead: leads.length ? leads.reduce((a, b) => a + b, 0) / leads.length : NaN, p90: leads.length ? leads[Math.min(leads.length - 1, Math.floor(leads.length * 0.9))] : NaN, wip: wipInt / span_, grow: (alive - wip0) / W, fpy: ended ? firstPass / ended : NaN, scrap: scrap / W, walkM: avg(metres), ln2: ln2 / W, over: over / 60 / W,
    spent, stations: machs.map(m => ({ ...m.st, run: m.st.run / 60 / W, setup: m.st.setup / 60 / W, hold: m.st.hold / 60 / W, down: m.st.down / 60 / W, fill: m.st.runs ? m.st.fill / m.st.runs : 0, runs: m.st.runs / W })), ops: ops.map(x => ({ role: x.role, walk: x.walk / 60 / W, hands: x.hands / 60 / W, attend: x.attend / 60 / W })), queue: Object.fromEntries(qs.map(q => [q.key, q.int / span_])), done: done.map(d => d / W), trace: tr,
  };
}

/* ------------------------------------------------------------------ averages */
export interface Est { m: number; ci: number }
const T95 = [NaN, 12.71, 4.3, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23, 2.2, 2.18, 2.16, 2.14, 2.13, 2.12, 2.11, 2.1, 2.09, 2.09];
/** Mean and 95 % confidence half-width over independent runs. */
export const est = (x: number[]): Est => { const v = x.filter(Number.isFinite), n = v.length; if (!n) return { m: NaN, ci: NaN }; const m = v.reduce((a, b) => a + b, 0) / n; if (n < 2) return { m, ci: NaN }; const sd = Math.sqrt(v.reduce((s, q) => s + (q - m) ** 2, 0) / (n - 1)); return { m, ci: ((T95[n - 1] ?? 1.98) * sd) / Math.sqrt(n) }; };
export interface Result { outs: Out[]; week: Est; lead: Est; p90: Est; wip: Est; grow: Est; fpy: Est; scrap: Est; walkM: Est; ln2: Est; over: Est; demand: number; keepsUp: boolean; spent: Tally; stations: Station[]; ops: { role: string; count: number; walk: number; hands: number; attend: number }[]; queue: Record<string, number>; done: number[]; trace?: Trace }
export function combine(lab: LabProject, outs: Out[]): Result {
  const e = (k: keyof Out) => est(outs.map(o => o[k] as number)), n = outs.length, mean = (f: (o: Out) => number) => outs.reduce((s, o) => s + f(o), 0) / n, demand = lab.products.reduce((s, p) => s + p.demand, 0), grow = e('grow'), week = e('week');
  const roles = lab.staff.map((r, k) => { const off = lab.staff.slice(0, k).reduce((s, x) => s + x.count, 0), g = (f: 'walk' | 'hands' | 'attend') => (r.count ? mean(o => o.ops.slice(off, off + r.count).reduce((s, x) => s + x[f], 0)) / r.count : 0); return { role: r.role, count: r.count, walk: g('walk'), hands: g('hands'), attend: g('attend') }; });
  return {
    outs, week, lead: e('lead'), p90: e('p90'), wip: e('wip'), grow, fpy: e('fpy'), scrap: e('scrap'), walkM: e('walkM'), ln2: e('ln2'), over: e('over'), demand, keepsUp: grow.m < 0.03 * demand || grow.m - (grow.ci || 0) < 0,
    spent: Object.fromEntries(BUCKETS.map(b => [b, mean(o => (Number.isFinite(o.spent[b]) ? o.spent[b] : 0))])) as Tally, stations: outs[0].stations.map((s, i) => ({ ...s, ...Object.fromEntries((['run', 'setup', 'hold', 'down', 'runs', 'fill'] as const).map(k => [k, mean(o => o.stations[i][k])])) })), ops: roles, queue: Object.fromEntries(Object.keys(outs[0].queue).map(k => [k, mean(o => o.queue[k])])), done: lab.products.map((_, i) => mean(o => o.done[i])), trace: outs[0].trace,
  };
}
export interface Size { reps: number; weeks: number; warm: number }
export const evaluate = (lab: LabProject, z: Size, near?: Plan['dist'], trace = 0): Result => { const p = plan(lab, near); return combine(lab, Array.from({ length: z.reps }, (_, k) => simulate(p, { seed: k + 1, weeks: z.weeks, warm: z.warm, trace: k ? 0 : trace }))); };

/** Hours each kind of station is needed against the hours it can work: a floor, before any queueing. */
export function capacity(lab: LabProject) {
  const cal = new Calendar(lab.shift.hours, lab.shift.days), g = new Map<string, { group: string; need: number; have: number; count: number; capable: number; steps: string[] }>();
  for (const p of lab.products) { const v = visits(p); p.route.forEach((s, i) => {
    if (!(p.demand > 0) && !v[i]) return; const ms = lab.devs.filter(d => eq(d).group === s.group), as = ms.map(d => ability(d, s, p)).filter(a => a.ok), r = g.get(s.group) ?? { group: s.group, need: 0, have: 0, count: ms.length, capable: 0, steps: [] }; r.steps.push(s.name); r.capable = Math.max(r.capable, as.length);
    if (as.length) { const a = as[0], full = Math.min(a.cap, s.load), runs = (p.demand * v[i]) / full, run = a.min(full); r.need += (runs * (s.setup + s.handle * full + run + s.unload)) / 60; r.have = Math.max(r.have, as.length * (s.attend === 'none' ? 168 : cal.weekMin / 60)); }
    g.set(s.group, r);
  }); }
  return [...g.values()].map(r => ({ ...r, use: r.have ? r.need / r.have : Infinity }));
}
/** Hands-on and watching hours each role is needed, against the hours it is there. Walking is left out. */
export function staffing(lab: LabProject) {
  const have = (lab.shift.hours * lab.shift.days), need = new Map(lab.staff.map(r => [r.role, 0]));
  for (const p of lab.products) { const v = visits(p); p.route.forEach((s, i) => { const a = lab.devs.filter(d => eq(d).group === s.group).map(d => ability(d, s, p)).find(x => x.ok); if (!a) return; const n = Math.max(1, Math.min(a.cap, s.load)), t = s.setup + s.handle * n + s.unload + (s.attend === 'full' ? a.min(n) : 0); need.set(s.role, (need.get(s.role) ?? 0) + (p.demand * v[i] * t) / n / 60); }); }
  return lab.staff.map(r => ({ role: r.role, count: r.count, need: need.get(r.role)!, have: have * r.count, use: r.count ? need.get(r.role)! / (have * r.count) : need.get(r.role)! ? Infinity : 0 }));
}
/** Share of the hours a station could work that it is occupied. */
export function useOf(lab: LabProject, s: Station) { const alone = lab.products.some(p => p.route.some(q => q.group === s.group && q.attend === 'none')); return Math.min(1, (s.run + s.setup + s.down) / (alone ? 168 : Math.max(1, lab.shift.hours * lab.shift.days))); }

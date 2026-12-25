import { useSyncExternalStore } from 'react';
import type { Project } from '../types';
import { getPart } from '../catalog';
import { newSim, runTest, type TestResult } from '../engine/runner';
import type { Sim } from '../engine/sim';
import { AWG } from '../engine/wiredata';
import { lengthFn } from '../scene/geometry';
import { app } from '../ui/store';
import { DUCT_W, frame } from '../scene/geometry';
import { setSpace } from '../ui/space';
import { joint, NM } from './craft';
import { compare, GLAND, judgeChoice, judgeEntry, judgeFit, judgeHole, judgeMount, judgeRails, judgeWire, samePoint, worst, type Diff } from './judge';
import { jobs, type Job } from './jobs';
import type { Aim, Hand, Shop, ShopEvents, Spot } from './shop';
import { asProject, begin, blocked, byDrawing, choices, devOf, discs, doorParts, entriesOf, faults, isWork, likeLast, plateParts, railLen, reach, redraw, swap, wontGo, zoneOf, type Choice, type End, type EntryId, type StepId, type Work } from './work';

/** The wire in your hands, landed one end at a time. `strip` and `ferrule` are for the end you are about to land. */
export interface Run { id: string; awg: number; color: string; strip: number; ferrule: boolean; from: string | null; to: string | null; ea: End | null; eb: End | null }
/** A screw being turned. */
export interface Turn { what: string; max: number; nm: number; on: boolean; ref?: string; done: (nm: number) => void }
export interface Check { missing: { id: string; a: string; b: string }[]; bridged: string[]; tests: TestResult[]; loose: { id: string; mode: string; at: string }[] }
export const PUNCHES: [number, string][] = [[16, '16 mm'], [22.5, '22.5 mm (1/2 in conduit)'], [25.4, '25.4 mm'], [28.3, '28.3 mm (3/4 in conduit)'], [30.5, '30.5 mm']];
const KEY = 'dryrun.bench.v1', load = (): { job: string; works: Record<string, Work> } => { try { const q = JSON.parse(localStorage.getItem(KEY) ?? ''); if (q?.works && typeof q.job === 'string') return { job: q.job, works: Object.fromEntries(Object.entries(q.works).filter(([, w]) => isWork(w))) as Record<string, Work> }; } catch { /* first visit */ } return { job: 'first', works: {} }; };
const near = (v: number) => Math.round(v * 2) / 2;

class Bench {
  jobs: Job[] = jobs(app.pr); job: Job; w: Work; private works: Record<string, Work>; private undoS: string[] = []; private redoS: string[] = [];
  /** The result of the last thing you did, beside how it should be. */
  diff: Diff | null = null; film: string | null = null; list: { step: StepId; d: Diff[] } | null = null;
  /** Whether the maker's figures are showing before you try. */ peek = false;
  choice = 0; cut = 330; tool: 'rail' | 'duct' = 'rail'; part: string | null = null; dia = 22.5; mark: { face: 'door' | 'floor'; x: number; y: number } | null = null; op: string | null = null; run: Run | null = null; jacket = 0; entry: EntryId | null = null;
  /** How hard the driver is gripped, 0 to 1. A trigger can ease on to a screw; a mouse button cannot. */ grasp = 1;
  driver: 'feel' | 'set' = 'feel'; setTo = 0.5; turn: Turn | null = null; punching = 0;
  sim: Sim | null = null; on = false; check: Check | null = null; busy = false; pressed: string | null = null; hint = ''; aim: Aim = null; at = { x: 0, y: 0 };
  toast: { text: string; k: number } | null = null; shop: Shop | null = null; private subs = new Set<() => void>(); private n = 0; private last = 0;

  constructor() { const s = load(); this.works = s.works; this.job = this.jobs.find(j => j.id === s.job) ?? this.jobs[0]; this.w = this.works[this.keyOf(this.job)] ?? begin(this.job.id, this.job.target); this.cut = near(railLen(this.w.target)) - 20; }
  sub = (f: () => void) => { this.subs.add(f); return () => { this.subs.delete(f); }; }; ver = () => this.n;
  emit() { this.n++; for (const f of [...this.subs]) f(); }
  set(p: Partial<Bench>) { Object.assign(this, p); this.hands(); this.emit(); }
  say(text: string) { const k = Date.now(); this.toast = { text, k }; this.emit(); setTimeout(() => { if (this.toast?.k === k) { this.toast = null; this.emit(); } }, 4600); }
  private keyOf(j: Job) { return j.id === 'open' ? `open:${j.name}` : j.id; }
  private save() { this.works[this.keyOf(this.job)] = this.w; try { localStorage.setItem(KEY, JSON.stringify({ job: this.job.id, works: this.works })); } catch { /* not kept */ } }
  get snapshot() { return { job: this.job.id, w: this.w }; }
  restore(s: { job: string; w: Work }) { const j = this.jobs.find(x => x.id === s.job); if (!j || !isWork(s.w)) return; this.job = j; this.w = s.w; this.save(); this.fresh(); }
  /** Reads the design open in Panel again, in case it changed since. */
  refresh() { this.jobs = jobs(app.pr); const j = this.jobs.find(x => x.id === this.job.id); if (j && this.keyOf(j) === this.keyOf(this.job)) this.job = j; else if (this.job.id === 'open') this.pick(this.jobs[0].id); }
  pick(id: string) { this.save(); this.job = this.jobs.find(j => j.id === id) ?? this.jobs[0]; this.w = this.works[this.keyOf(this.job)] ?? begin(this.job.id, this.job.target); this.undoS = []; this.redoS = []; this.save(); this.fresh(); }
  restart() { this.push(); this.w = begin(this.job.id, this.job.target); this.save(); this.fresh(); this.say('A clean bench. Undo brings the old one back.'); }
  private fresh() { this.off(); this.drop(); this.diff = null; this.list = null; this.check = null; this.choice = 0; this.cut = near(railLen(this.w.target)) - 20; this.shop?.setWork(this.w, true); this.step(this.w.step, true); }

  /* ---------------------------------------------------------------- undo */
  private push() { this.undoS.push(JSON.stringify(this.w)); if (this.undoS.length > 80) this.undoS.shift(); this.redoS = []; }
  get canUndo() { return this.undoS.length > 0; } get canRedo() { return this.redoS.length > 0; }
  undo(back = true) { const [a, b] = back ? [this.undoS, this.redoS] : [this.redoS, this.undoS], s = a.pop(); if (!s) return; b.push(JSON.stringify(this.w)); const step = this.w.step; this.w = { ...JSON.parse(s), step }; this.drop(); this.diff = null; this.list = null; this.after(true); }
  /** Every change goes through here, so it can be undone, saved and drawn. */
  private change(f: (w: Work) => void, d?: () => Diff | null) { this.push(); this.off(); this.check = null; const w = structuredClone(this.w); f(w); this.w = w; if (d) { this.diff = d(); this.list = null; const n = this.diff?.film ?? null; this.film = n && !this.seen.has(n) ? n : null; if (n) this.seen.add(n); } this.after(false); }
  private after(fresh: boolean) { this.save(); this.shop?.setWork(this.w, fresh); if (this.w.step === 'choose') this.shelf(); this.hands(); this.emit(); }

  /* ---------------------------------------------------------------- moving through the job */
  step(s: StepId, now = false) {
    if (s !== 'power') this.off(); if (this.w.step === 'choose' && s !== 'choose') { const r = this.settle(); if (r) { this.say(r); return; } }
    this.w = { ...this.w, step: s }; this.save(); this.drop(); this.diff = null; this.list = null; const t = this.w.target;
    if (s === 'mount') this.part = plateParts(t).find(d => !this.w.at[d.id])?.id ?? null; if (s === 'fit') this.op = this.w.plateIn ? this.nextOp() : null; if (s === 'field') this.entry = entriesOf(t).find(e => !this.w.entries[e]) ?? null; if (s === 'wire' || s === 'field') this.nextRun(false);
    if (s === 'choose') this.shelf(); const spot: Record<StepId, Spot> = { choose: 'shelf', rails: 'plate', mount: 'plate', holes: 'door', fit: this.w.plateIn ? 'door' : 'plate', wire: this.w.plateIn ? 'inside' : 'plate', field: this.entry ? 'floor' : 'field', power: 'field' };
    this.shop?.go(spot[s], now); this.hands(); this.emit();
  }
  /** Puts down whatever is in your hands. */
  drop() { this.part = null; this.mark = null; this.op = null; this.run = null; this.turn = null; this.entry = null; this.punching = 0; if (this.shop) { this.shop.work = null; this.shop.setMark(null); } }
  /** What the hands hold follows from the step and the choices made in the panel. */
  private hands() {
    const s = this.w.step; let h: Hand = null; if (s === 'rails') h = this.tool === 'rail' ? { k: 'rail', len: this.cut } : { k: 'duct' }; else if (s === 'mount' && this.part) h = { k: 'part', id: this.part }; else if (s === 'holes' && !this.mark) h = { k: 'punch', dia: this.dia }; else if (s === 'fit' && this.op) h = { k: 'op', id: this.op };
    else if ((s === 'wire' || s === 'field') && this.run) h = { k: 'wire', awg: this.run.awg, color: this.run.color, from: this.run.from && !this.run.to ? this.run.from : null };
    this.shop?.setHand(h); this.shop?.setMark(this.mark && { ...this.mark, dia: this.dia });
  }

  /* ---------------------------------------------------------------- choosing */
  get list0(): Choice[] { return this.cached('choices', this.job.target, () => choices(this.job.target)); }
  private memo = new Map<string, { of: unknown; v: any }>(); private cached<T>(k: string, of: unknown, f: () => T): T { const m = this.memo.get(k); if (m && m.of === of) return m.v; const v = f(); this.memo.set(k, { of, v }); return v; }
  get now(): Choice | undefined { return this.list0[this.choice]; }
  picked(c = this.now) { return !c ? null : c.id === 'box' ? this.w.box : this.w.parts[c.id] ?? null; }
  verdict(c: Choice, id: string) { return this.cached(`v:${c.id}:${id}`, this.job, () => judgeChoice(this.job.target, c, id)); }
  goChoice(i: number) { this.choice = Math.max(0, Math.min(this.list0.length - 1, i)); this.diff = null; this.list = null; this.shelf(); this.emit(); }
  shelf() { const c = this.now, p = this.picked(); this.shop?.setShelf(c?.options ?? [], id => this.card(id), p); }
  card(id: string) { const p = getPart(id), c = this.verdict(this.now!, id); return [p.mpn.split(' + ')[0], c.rows[0].yours.split(', ').slice(1).join(', ') || p.name.split(',')[0]]; }
  take(id: string) { const c = this.now; if (!c) return; this.change(w => { if (c.id === 'box') w.box = id; else w.parts[c.id] = id; }, () => this.verdict(c, id)); }
  /** Draws the panel for the parts that were taken off the shelf. */
  private settle(): string | null {
    let p = this.job.target, moved = false; for (const c of this.list0) { const id = this.picked(c), ref = c.id === 'box' ? p.enclosure.part : devOf(p, c.id)!.part; if (!id || id === ref) continue; p = swap(p, c.id, id); moved = true; }
    if (moved) { const r = redraw(p); if (typeof r === 'string') return `These parts do not fit that box. ${r}.`; p = r; } if (JSON.stringify(p) !== JSON.stringify(this.w.target)) { this.w = { ...this.w, target: structuredClone(p) }; this.shop?.setWork(this.w, true); this.cut = near(railLen(p)) - 20; } return null;
  }

  /* ---------------------------------------------------------------- the taps */
  use(a: Aim) {
    const s = this.w.step, w = this.w; if (s === 'choose') { if (a?.k === 'shelf') this.take(a.id); return; }
    if (s === 'power') { if (a?.k === 'dev') this.touch(a.id, a.act); return; } if (!a) return;
    if (s === 'rails' && a.k === 'plate') this.placeRail(a.y);
    else if (s === 'mount' && a.k === 'plate' && this.part) this.mount(this.part, a.x, a.y);
    else if (s === 'mount' && a.k === 'dev' && w.at[a.id]) this.show(judgeMount(w).find(d => d.id === a.id)!);
    else if (s === 'holes' && (a.k === 'door' || a.k === 'floor')) this.set({ mark: { face: a.k, x: near(a.x), y: near(a.y) }, diff: null, list: null }); else if (s === 'holes' && a.k === 'hole') this.file(a.id);
    else if (s === 'fit' && a.k === 'hole') this.seat(a.id); else if (s === 'fit' && a.k === 'dev' && w.ops[a.id]) this.show(judgeFit(w).find(d => d.id === a.id)!);
    else if ((s === 'wire' || s === 'field') && a.k === 'term') this.land(a.id); else if ((s === 'wire' || s === 'field') && a.k === 'wire' && !this.run?.from) this.show(judgeWire(w, w.wires.find(x => x.id === a.id)!));
  }
  /** Films play by themselves the first time you meet a skill, and on request after that. */
  private seen = new Set<string>(); playFilm(n: string) { this.film = n; this.seen.add(n); this.emit(); }
  show(d: Diff | null) { this.diff = d; this.film = null; this.list = null; this.emit(); }
  placeRail(y: number) {
    const w = this.w, f = frame(asProject(w)), rail = this.tool === 'rail', half = rail ? 17.5 : DUCT_W / 2, gone = [...w.rails.map(r => [r.y, 17.5]), ...w.ducts.map(d => [d, DUCT_W / 2])].find(([v, h]) => Math.abs(v - y) < h + half - 0.5);
    if (gone) { this.say('Something is already there'); return; } if (Math.abs(y) + half > f.ih / 2) { this.say('It hangs over the edge of the plate'); return; } const v = near(y);
    this.change(q => { if (rail) q.rails.push({ y: v, len: this.cut }); else q.ducts.push(v); q.rails.sort((a, b) => b.y - a.y); q.ducts.sort((a, b) => b - a); });
    const t = this.w.target.enclosure.rails.length; if (rail && this.w.rails.length >= t) this.tool = 'duct'; this.hands(); if (this.w.rails.length === t && this.w.ducts.length === t + 1) this.seeAll('rails'); else { this.diff = null; this.emit(); }
  }
  takeOff(k: 'rail' | 'duct', i: number) { this.change(w => { if (k === 'rail') w.rails.splice(i, 1); else w.ducts.splice(i, 1); }); this.tool = k; this.diff = null; this.list = null; this.hands(); this.emit(); }
  mount(id: string, x: number, y: number) {
    const w = this.w, d = devOf(w.target, id)!, s = this.shop?.settle(d, near(x), near(y)) ?? { x: near(x), y: near(y) }; if (s.parent) { if (!w.at[s.parent]) { this.say(`${id} plugs into ${s.parent}. Mount that first.`); return; } } else { const no = blocked(w, id, s.x, s.y); if (no) { this.say(no); return; } }
    this.change(q => { q.at[id] = s.parent ? { x: s.x, y: s.y, parent: s.parent, slot: s.slot } : { x: s.x, y: s.y }; }, () => judgeMount(this.w).find(q => q.id === id) ?? null); this.part = plateParts(this.w.target).find(q => !this.w.at[q.id])?.id ?? null; this.hands(); this.emit();
  }
  /** Takes a part off again, with the wires on it. */
  unmount(id: string) { const n = this.w.wires.filter(x => [x.a, x.b].some(r => r.startsWith(`${id}:`))).length; this.change(w => { delete w.at[id]; for (const c of w.target.devs) if (c.parent === id) delete w.at[c.id]; w.wires = w.wires.filter(x => ![x.a, x.b].some(r => { const d = r.split(':')[0]; return d !== 'ENC' && plateParts(w.target).some(q => q.id === d) && !w.at[d]; })); }); this.diff = null; this.set({ part: id }); if (n) this.say(`${id} is off, and so are its ${n} wires`); }

  /* ---- holes ---- */
  punch() {
    const m = this.mark; if (!m || this.punching) return; const face = m.face, f = frame(asProject(this.w)), lim = m.face === 'door' ? [f.w / 2 - 14, f.h / 2 - 14] : [f.w / 2 - 20, Math.min(50, f.d - 82)]; if (Math.abs(m.x) + this.dia / 2 > lim[0] || Math.abs(m.y) + this.dia / 2 > lim[1] + this.dia / 2) { this.say('Too close to the edge for the punch'); return; }
    const over = this.w.holes.find(h => h.face === m.face && Math.hypot(h.x - m.x, h.y - m.y) < (h.dia + this.dia) / 2 + 3), same = over && Math.hypot(over.x - m.x, over.y - m.y) < 8 && over.dia < this.dia; if (over && !same) { this.say('It would run into the hole beside it'); return; }
    const done = () => { let id = 0; this.punching = 0; if (this.shop) this.shop.work = null; this.change(w => { if (same) w.holes = w.holes.filter(h => h.id !== over!.id); id = Math.max(0, ...w.holes.map(h => h.id)) + 1; w.holes.push({ id, ...m, dia: this.dia, clean: false, late: w.plateIn }); }, () => judgeHole(this.w, this.w.holes.at(-1)!)); this.mark = null; this.hands(); this.emit(); };
    this.punching = 0.001; this.emit(); const s = this.shop; if (!s) { done(); return; } s.play(1.5, k => { s.work = { hole: m, face, k }; }, done);
  }
  file(id: number) { const h = this.w.holes.find(x => x.id === id); if (!h) return; if (h.clean) { this.show(judgeHole(this.w, h)); return; } this.change(w => { w.holes.find(x => x.id === id)!.clean = true; }, () => judgeHole(this.w, this.w.holes.find(x => x.id === id)!)); }
  plug(id: number) { this.change(w => { w.holes = w.holes.filter(h => h.id !== id); for (const k of Object.keys(w.ops)) if (w.ops[k].hole === id) { delete w.ops[k]; w.wires = w.wires.filter(x => ![x.a, x.b].some(r => r.startsWith(`${k}:`))); } }); this.diff = null; this.emit(); }
  newDoor() { this.change(w => { w.holes = w.holes.filter(h => h.face !== 'door'); const gone = Object.keys(w.ops); w.ops = {}; w.wires = w.wires.filter(x => ![x.a, x.b].some(r => gone.includes(r.split(':')[0]))); }); this.diff = null; this.say('A new door. Order the next one with the holes drawn on it.'); }

  /* ---- fitting ---- */
  nextOp() { return doorParts(this.w.target).find(d => !this.w.ops[d.id])?.id ?? null; }
  plate(inside: boolean) { this.change(w => { w.plateIn = inside; if (!inside) w.wires = w.wires.filter(x => reach(w.target, x) === 'plate'); }); this.op = inside ? this.nextOp() : null; this.diff = judgeFit(this.w)[0]; this.shop?.go(inside ? 'inside' : 'plate'); this.hands(); this.emit(); }
  seat(hole: number) {
    const id = this.op, h = this.w.holes.find(x => x.id === hole); if (!id || !h) return; if (h.face !== 'door') { this.say('That hole is for a cable'); return; } if (h.dia < 22) { this.say(`It will not go through a ${h.dia} mm hole. Open it up with a bigger punch.`); return; }
    this.change(w => { w.ops[id] = { hole, nm: 0 }; }); this.diff = null; this.op = null; this.hands(); this.start({ what: `Mounting screw behind ${id}`, max: NM.operator, done: nm => { this.change(w => { w.ops[id].nm = nm; }, () => judgeFit(this.w).find(d => d.id === id) ?? null); this.op = this.nextOp(); this.hands(); this.emit(); } });
  }
  unseat(id: string) { this.change(w => { delete w.ops[id]; w.wires = w.wires.filter(x => ![x.a, x.b].some(r => r.startsWith(`${id}:`))); }); this.diff = null; this.set({ op: id }); }

  /* ---- a screw under the driver ---- */
  private start(t: Omit<Turn, 'nm' | 'on'>) { this.turn = { ...t, nm: 0, on: false }; this.emit(); }
  hold(): boolean { if (!this.turn) return false; if (this.driver === 'set') { this.click(); return true; } this.turn.on = true; this.emit(); return true; }
  release() { if (this.pressed) { const d = this.pressed; this.pressed = null; this.sim?.apply({ op: 'act', dev: d, v: false }); this.emit(); } const t = this.turn; if (!t?.on) return; t.on = false; if (this.shop) this.shop.work = null; if (t.nm > t.max * 0.06) this.finish(); else this.emit(); }
  finish() { const t = this.turn; if (!t) return; this.turn = null; if (this.shop) this.shop.work = null; t.done(+t.nm.toFixed(3)); }
  /** A torque driver slips at its setting, however hard you push. */
  click() { const t = this.turn; if (!t) return; t.nm = Math.max(t.nm, this.setTo); this.finish(); }

  /* ---- wires ---- */
  get kinds() { return this.w.step === 'field' ? ['field'] : ['plate', 'door']; }
  get todo() { return this.w.target.wires.filter(t => this.kinds.includes(reach(this.w.target, t))); }
  here(ref: string) { return ref === 'ENC:PE' || asProject(this.w).devs.some(d => d.id === ref.split(':')[0]); }
  startRun(id: string, lean = true) {
    const t = this.w.target.wires.find(x => x.id === id); if (!t) return; if (this.w.wires.some(x => x.id === id)) { this.show(judgeWire(this.w, this.w.wires.find(x => x.id === id)!)); if (lean) this.shop?.leanTo(t.a); return; }
    const old = this.run; this.turn = null; this.run = { id, awg: old?.awg ?? 18, color: old?.color ?? 'BK', strip: old?.strip ?? 8, ferrule: old?.ferrule ?? false, from: null, to: null, ea: null, eb: null }; if (lean) this.shop?.leanTo(t.a); this.hands(); this.emit();
  }
  nextRun(lean = true) { const t = this.todo.find(x => !this.w.wires.some(y => y.id === x.id) && this.here(x.a) && this.here(x.b)); if (t) this.startRun(t.id, lean); else { this.run = null; this.hands(); this.emit(); } }
  tune(p: Partial<Run>) { if (this.run) { this.run = { ...this.run, ...p }; this.hands(); this.emit(); } }
  private there(ref: string) { return this.w.wires.reduce((n, x) => n + +(x.a === ref) + +(x.b === ref), 0) + +(this.run?.from === ref); }
  land(ref: string) {
    const r = this.run; if (!r || this.turn) return; if (r.from && !r.to && r.from === ref) return; const no = wontGo(this.w.target, ref, r.awg, this.there(ref)); if (no) { this.say(no); return; }
    const first = !r.from; if (first) r.from = ref; else r.to = ref; const j = joint(this.w.target, ref, r.awg), next = (nm: number) => { const e: End = { strip: j.lead ? j.strip[0] : r.strip, ferrule: !j.lead && r.ferrule, nm }; if (first) r.ea = e; else r.eb = e; if (first) { this.hands(); this.emit(); const t = this.w.target.wires.find(x => x.id === r.id); if (t) this.shop?.leanTo(samePoint(this.w.target)(ref, t.a) || ref === t.a ? t.b : t.a); } else this.finishRun(); };
    this.hands(); this.shop?.leanTo(ref); if (j.push || j.lead) { next(0); if (j.lead) this.say('A factory-made lead: nothing to strip or tighten at this end'); return; } this.start({ what: `Screw ${ref}`, max: j.nm[1], ref, done: next });
  }
  private finishRun() {
    const r = this.run!; this.change(w => { w.wires.push({ id: r.id, a: r.from!, b: r.to!, awg: r.awg, color: r.color, ea: r.ea!, eb: r.eb! }); }, () => judgeWire(this.w, this.w.wires.at(-1)!)); this.nextRun(false);
  }
  pull(id: string) { this.change(w => { w.wires = w.wires.filter(x => x.id !== id); }); this.diff = null; this.startRun(id); }
  grip(id: EntryId) { if (!this.w.holes.some(h => h.face === 'floor' && h.dia >= 21.3 && Math.abs(h.x - this.entryAt(id)) < 14)) { this.say('There is no hole for it yet. Punch one in the floor of the box first.'); return; } this.entry = id; this.shop?.go('floor'); this.start({ what: 'Dome nut of the cord grip', max: GLAND.nm[1], done: nm => { this.change(w => { w.entries[id] = { jacket: this.jacket, nm }; }, () => judgeEntry(this.w, id)); this.entry = entriesOf(this.w.target).find(e => !this.w.entries[e]) ?? null; this.emit(); } }); }
  entryAt(id: EntryId) { const { w } = frame(this.w.target); return id === 'mains' ? -w / 2 + 78 : w / 2 - 79; }
  ungrip(id: EntryId) { this.change(w => { delete w.entries[id]; }); this.diff = null; this.set({ entry: id }); }

  /* ---------------------------------------------------------------- the helper */
  /** Does the rest of a step by the drawing. */
  rest(s: StepId) {
    this.drop(); this.change(w => { if (s === 'choose') for (const c of this.list0) { if (c.id === 'box') w.box ??= this.job.target.enclosure.part; else w.parts[c.id] ??= devOf(this.job.target, c.id)!.part; } if (s === 'rails') byDrawing.rails(w); if (s === 'mount') { if (!w.rails.length) byDrawing.rails(w); byDrawing.mount(w); } if (s === 'holes') byDrawing.holes(w); if (s === 'fit') { byDrawing.holes(w); byDrawing.fit(w); }
      if (s === 'field') for (const e of entriesOf(w.target)) w.entries[e] ??= { jacket: 7, nm: 4 }; if (s === 'wire' || s === 'field') { const last = w.wires; w.wires = []; const keep = new Set(last.map(x => x.id)); w.wires = []; likeLast(w, k => (s === 'field' ? k === 'field' : k !== 'field')); w.wires = [...last, ...w.wires.filter(x => !keep.has(x.id))]; } });
    this.seeAll(s);
  }
  /** Finishes the wires with the habits of your last one. */
  mine() { let n = 0; const s = this.w.step; this.run = null; this.turn = null; this.change(w => { n = likeLast(w, k => (s === 'field' ? k === 'field' : k !== 'field')); }); this.seeAll(s); if (!n) this.say('Nothing left that can be reached from here'); }
  seeAll(s: StepId = this.w.step) { this.diff = null; this.film = null; this.list = { step: s, d: s === 'choose' ? this.list0.filter(c => this.picked(c)).map(c => this.verdict(c, this.picked(c)!)) : compare(this.w, s) }; this.emit(); }

  /* ---------------------------------------------------------------- power */
  /** The step list a tired joint adds to a test. */
  private hurt() { return faults(this.w).map(f => ({ op: 'fault' as const, target: f.id, mode: f.mode })); }
  async tryIt() {
    if (this.busy) return; this.busy = true; this.check = null; this.emit(); const w = this.w, p = asProject(w), len = lengthFn(p), loose = faults(w), tests: TestResult[] = [];
    // Continuity: the drawing's wires against the points that are really joined.
    const up = new Map<string, string>(), find = (x: string): string => { const u = up.get(x); return !u || u === x ? x : find(u); }, same = samePoint(w.target), refs = [...new Set([...w.target.wires, ...p.wires].flatMap(x => [x.a, x.b]))], join = (a: string, b: string) => up.set(find(a), find(b)), open = new Set(loose.filter(f => f.mode === 'open').map(f => f.id));
    for (const [i, a] of refs.entries()) for (const b of refs.slice(i + 1)) if (same(a, b)) join(a, b); const own = new Map(up); for (const x of p.wires) if (!open.has(x.id)) join(x.a, x.b); const missing = w.target.wires.filter(x => find(x.a) !== find(x.b)).map(({ id, a, b }) => ({ id, a, b }));
    up.clear(); for (const [k, v] of own) up.set(k, v); for (const x of w.target.wires) join(x.a, x.b); const bridged: string[] = []; for (const x of p.wires) if (find(x.a) !== find(x.b)) bridged.push(`${x.id} joins ${x.a} to ${x.b}. The drawing keeps them apart.`);
    for (const t of p.tests) { try { tests.push(await runTest(p, { ...t, steps: [...this.hurt(), ...t.steps] }, { wireLen: len })); } catch (e) { tests.push({ id: t.id, name: t.name, pass: false, steps: [{ i: 0, ok: false, msg: (e as Error).message }], events: [], simTime: 0, wall: 0 } as unknown as TestResult); } if (this.w !== w) { this.busy = false; this.emit(); return; } }
    this.check = { missing, bridged, tests, loose }; this.busy = false; this.emit();
  }
  power(on: boolean) { if (!on) { this.off(); this.emit(); return; } try { const p = asProject(this.w); this.sim = newSim(p, lengthFn(p)); for (const f of this.hurt()) if (this.sim.wires.has(f.target)) this.sim.setWireFault(f.target, f.mode); this.sim.mains.on = true; for (const d of discs(p)) this.sim.apply({ op: 'act', dev: d.id, v: true }); this.on = true; } catch (e) { this.say((e as Error).message); this.off(); } this.emit(); }
  private off() { this.sim = null; this.on = false; this.pressed = null; this.shop?.dim(); }
  touch(id: string, act?: string) { const s = this.sim; if (!s || !act) { if (act === 'mains') this.power(!this.on); return; } if (act === 'mains') { this.power(false); return; } if (act === 'press') return; const m = s.models.get(id); if (m) s.apply({ op: 'act', dev: id, v: !(m.state.target ?? m.state.on) }); this.emit(); }
  press(id: string, v: boolean) { if (!this.sim) return; this.sim.apply({ op: 'act', dev: id, v }); this.pressed = v ? id : null; this.emit(); }
  toPanel() { const p = asProject(this.w) as Project; app.open(structuredClone(p)); setSpace('panel'); }

  /* ---------------------------------------------------------------- the view talks back */
  events: ShopEvents = {
    use: (a: Aim) => this.use(a), aim: (a: Aim, x: number, y: number) => { const t = this.words(a); if (t !== this.hint) { this.hint = t; this.aim = a; this.at = { x, y }; this.emit(); } else { this.aim = a; this.at = { x, y }; } }, release: () => this.release(),
    hold: (a: Aim) => { if (this.turn) return this.hold(); if (this.w.step === 'power' && this.sim && a?.k === 'dev' && a.act === 'press') { this.press(a.id, true); return true; } return false; },
  };
  /** Says what the eye is on, the way a tape or a label would. */
  private words(a: Aim): string {
    if (!a) return ''; const p = this.w.target, s = this.w.step, tape = (v: number, neg: string, pos: string) => `${(Math.abs(v) / 25.4).toFixed(2)} in ${v < 0 ? neg : pos}`;
    if (a.k === 'shelf') return getPart(a.id).name; if (a.k === 'plate') { if (s === 'rails') return `${tape(a.y, 'below', 'above')} the centre line`; if (s === 'mount' && this.part) { const d = devOf(p, this.part)!, q = this.shop?.settle(d, near(a.x), near(a.y)); const no = q && !q.parent ? blocked(this.w, this.part, q.x, q.y) : null; return no ?? `${tape(a.x, 'left', 'right')} of centre`; } return ''; }
    if (a.k === 'door' || a.k === 'floor') return s === 'holes' ? `${tape(a.x, 'left', 'right')}, ${tape(a.y, a.k === 'door' ? 'below' : 'behind', a.k === 'door' ? 'above' : 'in front')}` : '';
    if (a.k === 'hole') { const h = this.w.holes.find(x => x.id === a.id); return !h ? '' : s === 'holes' ? (h.clean ? `${h.dia} mm hole` : `${h.dia} mm hole. Tap to deburr it.`) : `${h.dia} mm hole`; }
    if (a.k === 'term') { const [d, t] = a.id.split(':'), q = devOf(p, d); return q ? `${d} screw ${t}, ${q.desc ?? getPart(q.part).name}` : 'Ground stud on the plate'; }
    if (a.k === 'wire') { const w = this.w.wires.find(x => x.id === a.id); return w ? `${w.id}, ${w.a} to ${w.b}, ${AWG[w.awg] ? `${w.awg} AWG` : ''}` : ''; }
    if (a.k === 'rail') return `Rail ${a.id + 1}`; if (a.k === 'duct') return 'Wire duct'; const d = devOf(p, (a as { id: string }).id); return d ? `${d.id}, ${d.desc ?? getPart(d.part).name}` : '';
  }
  /** Called every frame. */
  loop(t: number) {
    const dt = Math.min(0.1, (t - this.last) / 1000 || 0.016); this.last = t; const q = this.turn, s = this.shop;
    if (q?.on) { // A screw runs down freely, then the torque climbs quickly: reaching the figure takes about two seconds, and half a second more is too much.
      const g = dt * this.grasp; q.nm = q.nm < q.max * 0.06 ? q.nm + g * q.max * 0.09 : q.nm + (g * q.max) / 1.35; if (q.nm > q.max * 2.2) q.nm = q.max * 2.2; if (s) s.work = q.ref ? { ref: q.ref, rate: this.grasp * (q.nm < q.max * 0.06 ? 9 : 9 * Math.max(0.04, 1 - q.nm / q.max)) } : null; this.emit();
    }
    if (this.sim && this.on) { let acc = Math.min(dt, 0.05); const t0 = performance.now(); try { while (acc > 0 && performance.now() - t0 < 14) { this.sim.step(); acc -= this.sim.dt; } } catch (e) { this.say((e as Error).message); this.off(); } if (Math.floor(t / 250) !== Math.floor((t - dt * 1000) / 250)) this.emit(); }
    s?.frame(dt, this.sim);
  }
  /** True when every joint, hole and part of a step is right or a fair choice. */
  sound(s: StepId) { return compare(this.w, s).every(d => ['right', 'note'].includes(worst(d))); }
  zone(ref: string) { return zoneOf(this.w.target, ref); }
}
export const bench = new Bench(); (globalThis as { dryrunBench?: Bench }).dryrunBench = bench;
export const useBench = () => { useSyncExternalStore(bench.sub, bench.ver); return bench; };

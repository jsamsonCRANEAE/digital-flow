import { useSyncExternalStore } from 'react';
import type { LabDev, LabProject, Rot, Step } from './types';
import { eq, LAB_PARTS, labPart } from './catalog';
import { Calendar, combine, plan, simulate, useOf, type Out, type Result, type Size } from './flow';
import { checkLab, type LabFinding } from './check';
import { distances, foot, hangs, keep, over } from './floor';
import { loadCurve, pause, roadmap, shorten, tryIdeas, type Idea, type Load, type Relayout, type Stage, type Trial } from './study';
import { LAB_EXAMPLES, newStep } from './examples';
import { lightKey, lightOf, luxOf, meterFit, remedies, type Lux, type Remedy } from '../lux/bench';
import { readIes } from '../lux/ies';
import { lightFinds } from '../lux/finds';
import type { LabScene, LabView } from './scene';

export type LabTab = 'process' | 'results' | 'improve' | 'capacity' | 'time' | 'physics' | 'layout' | 'light' | 'compare' | 'list' | 'parts' | 'inspect';
const KEY = 'dryrun.lab.v1', SIZE: Size = { reps: 10, weeks: 12, warm: 4 };
export const isLab = (p: any): p is LabProject => p?.kind === 'lab' && Array.isArray(p.devs) && Array.isArray(p.products) && !!p.room && !!p.shift;
/** Fills gaps in a file from an older or hand-edited project, and rejects equipment that does not exist. */
export function tidy(p: LabProject): LabProject { const d = LAB_EXAMPLES[3].make(), q = { ...d, ...structuredClone(p), room: { ...d.room, ...p.room }, shift: { ...d.shift, ...p.shift } }; q.devs.forEach(x => { labPart(x.part); x.props ??= {}; }); q.products.forEach(x => { x.route = (x.route ?? []).map(s => ({ ...newStep(s.id, s.name, s.group), ...s })); }); q.saved ??= []; q.costs ??= {}; q.actual ??= {}; return q; }

class LabStore {
  lab!: LabProject; sel: string | null = null; tab: LabTab = 'process'; view: LabView = 'real'; undoS: LabProject[] = []; redoS: LabProject[] = [];
  res: Result | null = null; busy = false; finds: LabFinding[] = []; use = new Map<string, number>();
  prod = 0; step: string | null = null; trials: { list: Trial[]; base: Result; done: number; all: number; running: boolean; ver: number } | null = null; curve: { pts: Load[]; running: boolean; ver: number } | null = null; move: { k: number; r: Relayout | null; ver: number } | null = null;
  road: { list: Stage[]; done: number; all: number; running: boolean; ver: number } | null = null; allow: Idea['kind'][] = ['free', 'people'];
  lux: Lux | null = null; luxBusy = false; fixes: { list: Remedy[]; k: number; key: string } | null = null; private luxKey = ''; private luxJob = 0; private plain: LabFinding[] = [];
  cmp = new Map<string, Result>(); t = 0; playing = true; speed = 60; scene: LabScene | null = null; hover: { id: string; x: number; y: number } | null = null; toast: { text: string; k: number } | null = null;
  ver = 0; rev = 0; private subs = new Set<() => void>(); private slow = new Set<() => void>(); private job = 0; private timer = 0; private last = 0; private beat = 0; private stopB = false; private lead = 0;
  constructor() { let p: LabProject | null = null; try { const s = localStorage.getItem(KEY); if (s) p = tidy(JSON.parse(s)); } catch { p = null; } this.open(p ?? LAB_EXAMPLES[0].make(), true); }
  subscribe = (f: () => void) => { this.subs.add(f); return () => void this.subs.delete(f); }; subscribeSlow = (f: () => void) => { this.slow.add(f); return () => void this.slow.delete(f); };
  emit() { this.rev++; for (const f of this.subs) f(); }
  set(p: Partial<LabStore>) { Object.assign(this, p); this.emit(); }
  say(text: string) { this.toast = { text, k: Date.now() }; this.emit(); const k = this.toast.k; setTimeout(() => { if (this.toast?.k === k) { this.toast = null; this.emit(); } }, 4600); }
  open(p: LabProject, first = false) { if (!first) { this.undoS.push(this.lab); this.redoS = []; } this.lab = p; this.sel = null; this.prod = 0; this.step = p.products[0]?.route[0]?.id ?? null; this.trials = this.curve = this.move = this.road = null; this.cmp.clear(); this.res = null; this.scene?.setLab(p, true); this.fixes = null; this.after(0); }
  private after(wait = 260) { this.ver++; void this.shine(); try { localStorage.setItem(KEY, JSON.stringify(this.lab)); } catch { /* storage may be unavailable */ } this.job++; clearTimeout(this.timer); this.busy = true; this.timer = window.setTimeout(() => this.run(), wait); this.emit(); }
  /** Every change goes through here so it can be undone and the simulation refreshed. */
  edit(f: (l: LabProject) => void) { this.undoS.push(this.lab); if (this.undoS.length > 80) this.undoS.shift(); this.redoS = []; const l = structuredClone(this.lab); f(l); this.lab = l; this.sync(); this.after(); }
  private sync() { if (this.sel && !this.lab.devs.some(d => d.id === this.sel)) this.sel = null; this.prod = Math.min(this.prod, Math.max(0, this.lab.products.length - 1)); this.scene?.setLab(this.lab); this.scene?.select(this.sel); }
  undo() { const p = this.undoS.pop(); if (!p) return; this.redoS.push(this.lab); this.lab = p; this.sync(); this.after(); }
  redo() { const p = this.redoS.pop(); if (!p) return; this.undoS.push(this.lab); this.lab = p; this.sync(); this.after(); }
  private async run() {
    const id = ++this.job, l = this.lab, outs: Out[] = []; let p; try { p = plan(l, distances(l).dist); } catch (e) { this.busy = false; this.say((e as Error).message); return; }
    const work = l.products.some(q => q.demand > 0 && q.route.length); if (work) for (let k = 0; k < SIZE.reps; k++) { outs.push(simulate(p, { seed: k + 1, weeks: SIZE.weeks, warm: SIZE.warm, trace: k ? 0 : 2 })); await pause(); if (this.job !== id) return; }
    this.res = outs.length ? combine(l, outs) : null; this.use = new Map(this.res?.stations.filter(s => s.runs > 0 || l.products.some(q => q.route.some(x => x.group === s.group))).map(s => [s.id, useOf(l, s)]) ?? []); this.plain = checkLab(l, this.res); this.finds = [...this.plain, ...lightFinds(l, this.lux)]; this.busy = false; if (this.res?.trace) { const { t0, t1 } = this.res.trace; if (this.t < t0 || this.t > t1) this.t = t0 + 30; } this.scene?.setResult(this.res, this.use); this.scene?.highlight([]); this.emit();
  }
  /** Works out the light again when something that affects it has changed. */
  private async shine() {
    const l = this.lab, key = lightKey(l); if (key !== this.luxKey) { this.luxKey = key; const id = ++this.luxJob; this.luxBusy = true; this.fixes = null; await pause(); const g = luxOf(l); let t = performance.now(); for (;;) { if (this.luxJob !== id) return; const r = g.next(); if (r.done) { this.lux = r.value; break; } if (performance.now() - t > 12) { await pause(); t = performance.now(); } } this.luxBusy = false; }
    if (this.luxBusy || !this.lux) return; this.finds = [...this.plain, ...lightFinds(this.lab, this.lux)]; this.scene?.setLux(this.lux); this.emit();
  }
  editLight(f: (q: ReturnType<typeof lightOf>) => void) { this.edit(l => { const q = structuredClone(lightOf(l)); f(q); l.light = q; }); }
  /** Adds a maker's lamp file to the project after checking that it can be read. Returns its name in the project. */
  addLamp(text: string) { const p = readIes(text), was = lightOf(this.lab).files.find(f => f.text === text); if (was) return was.id; const id = (p.cat || p.name || 'Lamp').slice(0, 40), taken = new Set(lightOf(this.lab).files.map(f => f.id)); let n = id, k = 2; while (taken.has(n)) n = `${id} ${k++}`; this.editLight(q => void q.files.push({ id: n, text })); return n; }
  async doLight() { if (!this.lux) return; const l = this.lab, key = this.luxKey, g = remedies(l, this.lux); this.fixes = { list: [], k: 0.01, key }; this.emit(); let t = performance.now(), n = 0; for (;;) { if (this.luxKey !== key || !this.fixes) return; const r = g.next(); if (r.done) { this.fixes = { list: r.value, k: 1, key }; break; } if (performance.now() - t > 12) { await pause(); t = performance.now(); if (++n % 12 === 0) { this.fixes = { list: [], k: Math.max(0.01, Math.min(0.99, r.value)), key }; this.emit(); } } } this.emit(); }
  meterFit() { return this.lux && meterFit(this.lab, this.lux); }
  loop(now: number) { const dt = Math.min(0.1, (now - this.last) / 1000 || 0); this.last = now; const tr = this.res?.trace; if (this.playing && tr) { this.t += dt * this.speed; const c = new Calendar(this.lab.shift.hours, this.lab.shift.days); if (!c.open(this.t) && this.t < tr.t1) this.t += dt * this.speed * 11; if (this.t >= tr.t1) this.t = tr.t0; } this.scene?.frame(this.t, dt); if (now - this.beat > 250) { this.beat = now; for (const f of this.slow) f(); } }
  /* equipment */
  pick(id: string | null) { this.sel = id; this.scene?.select(id); if (matchMedia('(max-width: 980px)').matches && id && this.tab === 'parts') this.tab = 'inspect'; this.emit(); }
  show(ids: string[]) { this.scene?.highlight(ids); if (ids[0]) { this.sel = ids[0]; this.scene?.select(ids[0]); this.scene?.focus(ids[0]); } this.emit(); }
  setView(v: LabView) { this.view = v; if (this.scene) { this.scene.view = v; this.scene.drawOver(); this.scene.select(this.sel); } this.emit(); }
  private name(part: string) { const pre: Record<string, string> = { 'te-1027c': 'TC', 'te-1016c': 'TC', 'ud-s452': 'SH', 'sig-m170': 'SG', 'sig-m10': 'SG', 'ud-s202': 'SH', 'ud-s402': 'SH', 'ud-k180': 'SH', slip: 'SL', amp: 'AM', blower: 'BL', ate: 'AT', 'crio-rack': 'CR', leak: 'LK', hipot: 'HP', bench: 'BE', inspect: 'IN', 'rack-in': 'RX', 'rack-out': 'SX', shelf: 'FS', desk: 'DK', dewar: 'LN', epanel: 'DP', wall: 'WA', column: 'CO', crane: 'CN', jet: 'AC', cradle: 'FC', jig: 'WJ', autoclave: 'AV', booth: 'PB', tracker: 'LT', stand: 'WP', prack: 'PR', truck: 'FL' }, p = pre[part] ?? 'EQ'; let n = 1; while (this.lab.devs.some(d => d.id === p + n)) n++; return p + n; }
  /** Nearest open spot to a point that breaks no clearance, trying all four directions. */
  spot(part: string, near: [number, number], props: LabDev['props'] = {}): { x: number; y: number; rot: Rot } | null {
    const R = this.lab.room, step = Math.max(0.1, Math.max(R.w, R.d) / 200), others = this.lab.devs.filter(d => !hangs(d)).map(d => ({ f: foot(d), k: keep(d) })); let best: { x: number; y: number; rot: Rot } | null = null, bd = Infinity;
    for (const rot of [0, 90, 180, 270] as Rot[]) for (let x = 0.1; x < R.w; x += step) for (let y = 0.1; y < R.d; y += step) { const c = Math.hypot(x - near[0], y - near[1]); if (c >= bd) continue; const d: LabDev = { id: '?', part, x, y, rot, props }, f = foot(d), k = keep(d); if (k.x0 < 0 || k.y0 < 0 || k.x1 > R.w || k.y1 > R.d) continue; if (others.some(o => over(k, o.f, 0.01) || over(f, o.k, 0.01))) continue; bd = c; best = { x: +x.toFixed(2), y: +y.toFixed(2), rot }; }
    return best;
  }
  add(part: string, near?: [number, number], props: LabDev['props'] = {}): boolean { const p = labPart(part), R = this.lab.room; if (p.up !== undefined && !Object.keys(props).length) props = { size: [Math.min(p.size[0], +(R.w - 1).toFixed(1)), Math.min(p.size[1], +(R.d - 1).toFixed(1)), p.size[2]], up: +Math.max(2, Math.min(p.up, R.h - p.size[2] - 0.2)).toFixed(1) }; const at = p.up !== undefined ? { x: R.w / 2, y: R.d / 2, rot: 0 as Rot } : this.spot(part, near ?? [R.w / 2, R.d / 2], props), id = this.name(part); this.edit(l => void l.devs.push({ id, part, props: structuredClone(props), ...(at ?? { x: l.room.w / 2, y: l.room.d / 2, rot: 0 as Rot }) })); this.pick(id); this.say(at ? `${id} added. Drag it where you want it; R turns it` : `${id} added, but there is no free spot for ${p.mpn} with its clearances`); return !!at; }
  dup() { const d = this.lab.devs.find(x => x.id === this.sel); if (d) this.add(d.part, [d.x, d.y], d.props); }
  remove() { const id = this.sel; if (id) { this.sel = null; this.edit(l => { l.devs = l.devs.filter(d => d.id !== id); }); } }
  turn() { const id = this.sel; if (id) this.edit(l => { const d = l.devs.find(x => x.id === id)!; d.rot = ((d.rot + 90) % 360) as Rot; const f = foot(d); if (f.x0 < 0) d.x -= f.x0; if (f.x1 > l.room.w) d.x -= f.x1 - l.room.w; if (f.y0 < 0) d.y -= f.y0; if (f.y1 > l.room.d) d.y -= f.y1 - l.room.d; }); }
  nudge(x: number, y: number) { const id = this.sel; if (id) this.edit(l => { const d = l.devs.find(q => q.id === id)!; d.x = +(d.x + x).toFixed(3); d.y = +(d.y + y).toFixed(3); }); }
  /* process */
  editStep(id: string, f: (s: Step) => void) { this.edit(l => { const s = l.products[this.prod]?.route.find(x => x.id === id); if (s) f(s); }); }
  groups() { return [...new Set([...this.lab.devs.map(d => eq(d).group), ...LAB_PARTS.map(p => p.group)])].filter(Boolean); }
  /* studies */
  stop() { this.stopB = true; }
  async doIdeas() { const ver = this.ver, my = ++this.lead; this.stopB = false; const off = () => this.stopB || this.lead !== my || this.ver !== ver; this.trials = { list: [], base: this.res!, done: 0, all: 1, running: true, ver }; this.emit(); const r = await tryIdeas(this.lab, SIZE, (done, all, list) => { if (off()) return; this.trials = { list, base: this.res!, done, all, running: true, ver }; this.emit(); }, off); if (this.lead !== my) return; this.trials = r.trials.length ? { list: r.trials, base: r.base, done: r.trials.length, all: r.trials.length, running: false, ver } : null; this.emit(); }
  async doRoad() { const ver = this.ver, my = ++this.lead; this.stopB = false; const off = () => this.stopB || this.lead !== my || this.ver !== ver; this.road = { list: [], done: 0, all: 1, running: true, ver }; this.emit(); const r = await roadmap(this.lab, SIZE, this.allow, (list, done, all) => { if (off()) return; this.road = { list: [...list], done, all, running: true, ver }; this.emit(); }, off); if (this.lead !== my) return; this.road = off() ? null : { list: r, done: 1, all: 1, running: false, ver }; this.emit(); }
  /** Makes the whole plan real, as one step to undo, and keeps the lab of today to compare with. */
  applyRoad() { const l = this.road?.list; if (!l) return; const n = this.undoS.length, was = this.lab; this.save('Before the plan'); for (const s of l) if (s.trial) this.apply(s.trial); this.undoS = [...this.undoS.slice(0, n), was]; this.pick(null); this.tab = 'compare'; this.say('Plan applied. The lab of today is saved as Before the plan'); }
  async doCurve() { const ver = this.ver, my = ++this.lead; this.stopB = false; const off = () => this.stopB || this.lead !== my || this.ver !== ver; this.curve = { pts: [], running: true, ver }; this.emit(); const p = await loadCurve(this.lab, SIZE, pts => { if (!off()) { this.curve = { pts, running: true, ver }; this.emit(); } }, off); if (this.lead !== my) return; this.curve = { pts: p, running: false, ver }; this.emit(); }
  async doShorten() { const ver = this.ver, my = ++this.lead; this.stopB = false; const off = () => this.stopB || this.lead !== my || this.ver !== ver; this.move = { k: 0, r: null, ver }; this.emit(); const r = await shorten(this.lab, k => { if (!off()) { this.move = { k, r: null, ver }; this.emit(); } }, off); if (this.lead !== my) return; this.move = off() ? null : { k: 1, r, ver }; this.emit(); }
  /** Makes an idea real. New equipment is put in the nearest spot that keeps every clearance. */
  apply(t: Trial) { const l = t.idea.make(this.lab), g = l.devs.find(d => d.ghost); if (g) { const src = this.lab.devs.find(d => d.id === g.ghost)!; this.add(src.part, [src.x, src.y], src.props); return; } this.undoS.push(this.lab); this.redoS = []; this.lab = l; this.sync(); this.after(0); this.say(`Applied: ${t.idea.label}`); }
  adopt(l: LabProject, text: string) { this.undoS.push(this.lab); this.redoS = []; this.lab = structuredClone(l); this.sync(); this.after(0); this.say(text); }
  /* scenarios */
  save(name: string) { this.edit(l => { const { saved, ...rest } = structuredClone(this.lab); void saved; l.saved = [...l.saved.filter(s => s.name !== name), { name, lab: { ...rest, saved: [] } }].slice(-6); }); this.say(`Saved as ${name}`); }
  async compare() { for (const s of this.lab.saved) { const k = JSON.stringify(s.lab); if (this.cmp.has(k)) continue; const p = plan(s.lab), o: Out[] = []; for (let i = 0; i < SIZE.reps; i++) { o.push(simulate(p, { seed: i + 1, weeks: SIZE.weeks, warm: SIZE.warm })); await pause(); } this.cmp.set(k, combine(s.lab, o)); this.emit(); } }
}
export const labs = new LabStore();
export const useLab = () => { useSyncExternalStore(labs.subscribe, () => labs.rev); return labs; };
let slowN = 0; labs.subscribeSlow(() => { slowN++; });
/** Also refreshes four times a second, for the clock. */
export const useClock = () => { useLab(); useSyncExternalStore(labs.subscribeSlow, () => slowN); return labs; };
export const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
/** Simulated minute as a day and clock time. */
export const when = (l: LabProject, t: number, t0 = 0) => { const m = t + l.shift.start * 60, w = Math.floor((m - t0) / 10080), d = Math.floor(m / 1440) % 7, h = Math.floor((m % 1440) / 60), q = Math.floor(m % 60); return `Week ${w + 1} ${DAYS[d]} ${String(h).padStart(2, '0')}:${String(q).padStart(2, '0')}`; };

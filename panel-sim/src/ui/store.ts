import { useSyncExternalStore } from 'react';
import type { Dev, Measured, Project, RigDef, Step, TestDef, Wire, Zone } from '../types';
import { getPart, refresh } from '../catalog';
import { Sim } from '../engine/sim';
import { describeStep, StepRunner, type FmeaRow, type TestResult } from '../engine/runner';
import type { Review } from '../engine/review';
import { Circuit } from '../engine/circuit';
import { EXAMPLES } from '../projects';
import { frame, lengthFn } from '../scene/geometry';
import type { Hover, Mode, PanelScene, ViewMode } from '../scene/scene';
import { type Need, PRESETS } from '../design/need';
import { quiet } from '../quiet/state';
import { stamp } from '../build/measure';
import { attach, detach, RIGS, suggest, type Make } from '../phys/rig';

export type Tab = 'physics' | 'measure' | 'design' | 'layout' | 'logic' | 'operate' | 'scope' | 'review' | 'dryrun' | 'faults' | 'wiring' | 'bom' | 'log' | 'parts' | 'inspect';
export interface Channel { e: string; label: string; unit: string }
export const SCOPE_DT = 0.02, SCOPE_N = 6000;
const KEY = 'dryrun.project.v1', BRIEF = 'dryrun.brief.v1';
const PREFIX: Record<string, string> = { ocpd: 'CB', psu: 'PS', xfmr: 'T', relay: 'K', overload: 'OL', safety: 'SR', ssrac: 'SSR', ssrdc: 'SSR', strip: 'TB', gnd: 'GB', diode: 'D', operator: 'SW', lamp: 'PL', heater: 'HTR', motor: 'M', valve: 'SV', tc: 'TC', rtd: 'RTD', xmtr: 'PT', prox: 'B', procsw: 'TS', load: 'LD', ctrl: 'PLC', io: 'IO', mains: 'PWR', disc: 'DS' };

class Store {
  pr!: Project; sim!: Sim; scene: PanelScene | null = null;
  running = true; speed = 1; actual = 1; thermal = 1;
  sel: { kind: 'dev' | 'wire'; id: string } | null = null; mode: Mode = 'select'; view: ViewMode = 'real'; tab: Tab = 'logic';
  probes: [string | null, string | null] = [null, null]; hover: Hover | null = null; meter: 'v' | 'ohm' = 'v';
  wireAwg = 18; wireColor = 'BU'; toast: { text: string; k: number } | null = null;
  review: Review | null = null; reviewing = false; results = new Map<string, TestResult>(); testing: string | null = null;
  fmea: { rows: FmeaRow[]; done: number; total: number; running: boolean; wires: boolean } | null = null; private stopF = false;
  /** The test open in the dry-run tab. */
  testSel: string | null = null;
  live: { test: TestDef; r: StepRunner } | null = null; rec: { steps: Step[]; t: number } | null = null;
  mystery: { target: string; mode: string; label: string; solved: boolean | null } | null = null;
  scope: Channel[] = []; data: Float32Array[] = []; head = 0; count = 0; window = 30; scopeRun = true;
  bridge: { state: 'off' | 'connecting' | 'on' | 'error'; ws?: WebSocket; url: string } = { state: 'off', url: 'ws://localhost:8502' };
  undoS: string[] = []; redoS: string[] = [];
  /** Set once the Modelica engine is loaded and wanted. Machines then run with every simulation shown on screen. */
  phys: Make | null = null; rigBad: string[] = [];
  /** The job the designer is working from. */
  brief: Need = PRESETS[0].make();
  private subs = new Set<() => void>(); private liveSubs = new Set<() => void>(); ver = 0; liveVer = 0; private lastLive = 0; private acc = 0; private sAcc = 0; private len!: (w: Wire) => number;

  constructor() {
    let pr: Project | null = null;
    try { const s = localStorage.getItem(KEY); if (s) { pr = refresh(JSON.parse(s)); pr!.devs.forEach(d => getPart(d.part)); } } catch { pr = null; }
    this.open(pr ?? EXAMPLES[0].make(), true);
    if (!this.pr.need) try { const s = localStorage.getItem(BRIEF); if (s) { const n = JSON.parse(s) as Need; if (Array.isArray(n.items) && n.over) this.brief = n; } } catch { /* start from the preset */ }
  }
  sub = (f: () => void) => { this.subs.add(f); return () => this.subs.delete(f); };
  subLive = (f: () => void) => { this.liveSubs.add(f); return () => this.liveSubs.delete(f); };
  emit() { this.ver++; for (const f of this.subs) f(); }
  set(p: Partial<Store>) { Object.assign(this, p); this.emit(); }
  say(text: string) { this.toast = { text, k: Date.now() }; this.emit(); const k = this.toast.k; setTimeout(() => { if (this.toast?.k === k) { this.toast = null; this.emit(); } }, 4200); }

  /* ------------------------------------------------------------- project */
  open(pr: Project, prime = false) {
    this.pr = pr; this.sel = null; this.probes = [null, null]; this.review = null; this.results.clear(); this.fmea = null; this.live = null; this.mystery = null; this.undoS = []; this.redoS = []; this.mode = 'select';
    if (pr.need) this.brief = structuredClone(pr.need);
    this.restart(); this.defaultScope(); if (prime) this.prime();
    this.scene?.setProject(this.pr, true); this.syncMachines(); this.syncScene(); this.save(); this.emit();
  }
  /** Runs the panel up to its working state, so it opens alive. */
  private prime() { const go = this.pr.safety?.setup ?? this.pr.run; if (!go) return; const r = new StepRunner(this.sim, go); while (!r.done && this.sim.t < 30) { this.sim.step(); this.sample(); r.tick(); } }
  setBrief(n: Need) { this.brief = n; try { localStorage.setItem(BRIEF, JSON.stringify(n)); } catch { /* storage may be unavailable */ } this.emit(); }
  /** Swaps in a designed panel. Undo brings the old one back. */
  build(p: Project) { this.push(); this.sel = null; this.probes = [null, null]; this.sim.mains.on = true; this.mode = 'select'; this.apply(structuredClone(p)); this.defaultScope(); this.prime(); this.scene?.setProject(this.pr, true); this.syncMachines(); this.syncScene(); this.emit(); void this.doReview(); }
  restart() {
    this.len = lengthFn(this.pr); const on = this.sim?.mains.on ?? true; if (this.sim) detach(this.sim);
    this.sim = new Sim(this.pr, getPart, { wireLen: this.len }); this.sim.thermalSpeed = this.thermal; this.sim.mains.on = on; this.live = null; this.head = this.count = 0; this.mystery = null; if (this.phys) this.join();
  }
  private save() { try { localStorage.setItem(KEY, JSON.stringify(this.pr)); } catch { /* storage may be unavailable */ } }
  /** Structural edit: rebuilds the circuit and the scene. */
  edit(f: (p: Project) => void) { this.push(); const p = structuredClone(this.pr); f(p); this.apply(p); }
  private apply(p: Project) {
    this.pr = p; this.review = null; this.results.clear(); this.fmea = null; this.restart(); this.scene?.setProject(p); this.syncMachines(); if (this.sel && !(this.sel.kind === 'dev' ? p.devs : p.wires).some(x => x.id === this.sel!.id)) this.sel = null;
    for (const i of [0, 1] as const) if (this.probes[i] && !this.sim.hasTerm(this.probes[i]!)) this.probes[i] = null; this.scene?.setProbes(this.probes); this.scene?.select(this.sel?.kind ?? null, this.sel?.id ?? null); this.save(); this.emit();
  }
  /** Program or notes edit: hot-loads into the running controllers. */
  editSoft(f: (p: Project) => void) { this.push(); const p = structuredClone(this.pr); f(p); this.pr = p; this.sim.project = p; for (const c of this.sim.controllers) c.load(); this.review = null; this.save(); this.emit(); }
  /** Notes about the real panel. Nothing in the simulation depends on them, so it runs on undisturbed. */
  record(f: (m: Measured) => void) { this.push(); const p = structuredClone(this.pr), m = (p.measured = p.measured?.vals ? p.measured : { vals: {} }); f(m); if (!Object.keys(m.vals).length) delete m.of; else m.of ??= stamp(p); this.pr = p; this.sim.project = p; this.save(); this.emit(); }
  /** Puts a figure measured on this panel in place of a standard one, or takes it out again. The next panel designed starts from it too. */
  correct(key: 'k' | 'wire', v: number | null) {
    this.edit(p => {
      const m = (p.measured ??= { vals: {} }), base = m.base === undefined ? p.fit ?? null : m.base, f = { ...(p.fit ?? {}), from: p.name } as NonNullable<Project['fit']>;
      if (v !== null) f[key] = v; else if (base?.[key] !== undefined) f[key] = base[key]; else delete f[key];
      const own = f.k !== base?.k || f.wire !== base?.wire; if (own) { m.base = base; p.fit = f; } else { delete m.base; if (base) p.fit = base; else delete p.fit; }
      if (p.need) { if (p.fit) p.need.fit = p.fit; else delete p.need.fit; }
    });
    const n = structuredClone(this.brief); if (this.pr.fit) n.fit = structuredClone(this.pr.fit); else delete n.fit; this.setBrief(n); void this.doReview();
  }
  /* ------------------------------------------------------------ machines */
  /** The machines of this panel: the ones set up by hand, or else those its parts suggest. */
  get rigs(): RigDef[] { return this.pr.rigs ?? suggest(this.pr, getPart); }
  private join() { detach(this.sim); this.rigBad = this.phys ? attach(this.sim, this.phys, this.rigs) : []; this.syncMachines(); }
  syncMachines() { this.scene?.setMachines(this.phys ? this.rigs.filter(r => this.sim.rigs.has(r.id)) : [], this.sim); }
  /** Switches the physics on or off, and starts the panel again so that everything begins at rest. */
  setPhys(m: Make | null) { this.phys = m; this.restart(); this.prime(); this.defaultScope(); this.emit(); }
  /** Changes the machines. Undo brings them back. */
  editRigs(f: (r: RigDef[]) => void) { this.push(); const p = structuredClone(this.pr); p.rigs = structuredClone(this.rigs); f(p.rigs); this.pr = p; this.sim.project = p; this.join(); this.save(); this.emit(); }
  chartRig(d: RigDef) { this.setScope(RIGS[d.kind].outs.slice(0, 6).map(([k, l, u]) => ({ e: `rig("${d.id}","${k}")`, label: `${d.name}: ${l.toLowerCase()}`, unit: u }))); this.set({ tab: 'scope', scopeRun: true }); }
  private push() { this.undoS.push(JSON.stringify(this.pr)); if (this.undoS.length > 60) this.undoS.shift(); this.redoS = []; }
  undo() { const s = this.undoS.pop(); if (s) { this.redoS.push(JSON.stringify(this.pr)); this.apply(JSON.parse(s)); } }
  redo() { const s = this.redoS.pop(); if (s) { this.undoS.push(JSON.stringify(this.pr)); this.apply(JSON.parse(s)); } }

  freeId(prefix: string) { let n = 1; while (this.pr.devs.some(d => d.id === prefix + n)) n++; return prefix + n; }
  add(partId: string) {
    const p = getPart(partId), kind = p.model === 'ocpd' && p.p.fuse ? 'F' : p.p.kind === 'crio' ? 'NI' : p.look === 'estop' ? 'ES' : p.look === 'pb' ? 'PB' : p.look === 'slim' && p.model === 'relay' ? 'CR' : PREFIX[p.model] ?? 'U', id = this.freeId(kind);
    if (p.model === 'mains' && this.pr.devs.some(d => d.part === 'mains')) return this.say('This panel already has an incoming supply');
    let d: Dev = { id, part: partId, zone: 'panel', x: 0, y: 0, props: {} };
    if (p.mount === 'slot') {
      const want = p.look === 'cmod' ? 'crio' : 'plc', host = this.pr.devs.find(h => getPart(h.part).p.kind === want && this.pr.devs.filter(c => c.parent === h.id).length < (getPart(h.part).p.slots ?? 8));
      if (!host) return this.say(want === 'crio' ? 'Add a CompactRIO chassis with a free slot first' : 'Add a CLICK CPU first');
      const used = this.pr.devs.filter(c => c.parent === host.id).map(c => c.slot!); let s = 1; while (used.includes(s)) s++; d = { ...d, parent: host.id, slot: s };
    } else if (p.mount === 'panel' || p.mount === 'din') {
      const f = frame(this.pr), boxes = this.pr.devs.filter(x => x.zone === 'panel' && !x.parent).map(x => { const q = getPart(x.part).size; return { x: x.x, y: x.y, w: q[0] + (getPart(x.part).p.kind === 'plc' ? this.pr.devs.filter(c => c.parent === x.id).length * 52 : 0), h: q[1] }; });
      const spot = () => { for (const y of f.rails) for (let x = -f.iw / 2 + 36 + p.size[0] / 2; x < f.iw / 2 - 36 - p.size[0] / 2; x += 3) if (boxes.every(b => Math.abs(b.x - x) >= (b.w + p.size[0]) / 2 + 0.5 || Math.abs(b.y - y) >= (b.h + p.size[1]) / 2)) return { x, y }; return null; }, s = spot();
      if (!s) return this.say('No free rail space: move parts or choose a larger enclosure'); Object.assign(d, s);
    } else { const zone: Zone = p.mount === 'door' ? 'door' : 'field', f = frame(this.pr), pts = this.pr.devs.filter(x => x.zone === zone), nx = zone === 'door' ? 5 : 6, W = zone === 'door' ? f.w - 160 : 820, H = zone === 'door' ? f.h - 220 : 380, step = zone === 'door' ? 80 : 130; let best: [number, number] = [0, 0]; out: for (let r = 0; r < 5; r++) for (let c = 0; c < nx; c++) { const x = -W / 2 + (c * W) / (nx - 1), y = H / 2 - r * step; if (pts.every(q => Math.hypot(q.x - x, q.y - y) > step * 0.8)) { best = [x, y]; break out; } } d = { ...d, zone, x: best[0], y: best[1] }; }
    this.edit(q => { q.devs.push(d); if (p.p.kind === 'plc') q.ladder[id] = []; if (p.p.kind === 'crio') q.diagrams[id] = [{ name: 'Main loop', target: 'RT', ms: 10, nodes: [], wires: [] }]; }); this.pick('dev', id); this.say(`${id} added. Select it and drag to move it`);
  }
  remove() {
    const s = this.sel; if (!s) return;
    this.edit(p => { if (s.kind === 'wire') p.wires = p.wires.filter(w => w.id !== s.id); else { const gone = new Set([s.id, ...p.devs.filter(d => d.parent === s.id).map(d => d.id)]); p.devs = p.devs.filter(d => !gone.has(d.id)); p.wires = p.wires.filter(w => ![w.a, w.b].some(t => gone.has(t.split(':')[0]))); } });
  }
  rename(from: string, to: string) {
    if (from === to) return; if (!/^[A-Za-z][\w-]*$/.test(to) || to === 'ENC') return this.say('Use letters, digits, - and _, starting with a letter'); if (this.pr.devs.some(d => d.id === to)) return this.say(`${to} is already used`);
    this.edit(p => {
      for (const d of p.devs) { if (d.id === from) d.id = to; if (d.parent === from) d.parent = to; if (d.props.link === from) d.props.link = to; }
      for (const w of p.wires) for (const k of ['a', 'b'] as const) if (w[k].startsWith(from + ':')) w[k] = to + w[k].slice(from.length);
      for (const m of [p.ladder, p.diagrams] as Record<string, unknown>[]) if (from in m) { m[to] = m[from]; delete m[from]; }
      const fix = <T,>(x: T): T => JSON.parse(JSON.stringify(x), (k, v) => (typeof v !== 'string' ? v : (k === 'dev' || k === 'target') && v === from ? to : ['e', 'safe'].includes(k) ? v.replaceAll(`"${from}"`, `"${to}"`).replaceAll(`"${from}:`, `"${to}:`) : v)); p.tests = fix(p.tests); if (p.safety) p.safety = fix(p.safety);
    }); this.pick('dev', to);
  }
  wire(a: string, b: string) {
    if (this.pr.wires.some(w => (w.a === a && w.b === b) || (w.a === b && w.b === a))) return this.say('Those terminals are already wired together');
    let n = 100; const ids = new Set(this.pr.wires.map(w => w.id)); while (ids.has('W' + n)) n++; this.edit(p => void p.wires.push({ id: 'W' + n, a, b, awg: this.wireAwg, color: this.wireColor })); this.pick('wire', 'W' + n); this.say(`W${n}: ${a} to ${b}`);
  }
  move(id: string, x: number, y: number) { this.edit(p => { const d = p.devs.find(q => q.id === id)!; d.x = Math.round(x); d.y = d.zone === 'panel' && getPart(d.part).mount === 'din' && this.scene ? this.scene.snapY(y) : Math.round(y); }); }

  /* --------------------------------------------------------------- view */
  pick(kind: 'dev' | 'wire' | null, id: string | null, fly = false) {
    this.sel = kind && id ? { kind, id } : null; this.scene?.select(kind, id); this.scene?.highlight([]); if (fly && kind === 'dev' && id) this.scene?.focus(id);
    if (kind === 'wire' && id) { const w = this.pr.wires.find(x => x.id === id); if (w) this.net(w.a); } if (matchMedia('(max-width: 980px)').matches && id && this.tab === 'parts') this.tab = 'inspect'; this.emit();
  }
  /** Highlight every wire and terminal on the same electrical node. */
  net(t: string) { const c = new Circuit(this.pr, getPart), ts = c.net(t), s = new Set(ts); this.scene?.highlight(this.pr.wires.filter(w => s.has(w.a) || c.same(w.a, t)).map(w => w.id), ts); return ts; }
  show(refs: string[]) { const w = refs.filter(r => this.pr.wires.some(x => x.id === r)), d = refs.find(r => this.pr.devs.some(x => x.id === r)); if (d) this.pick('dev', d, true); else if (w[0]) this.pick('wire', w[0]); this.scene?.highlight(w); }
  setMode(m: Mode) { this.mode = m; this.scene?.setMode(m); this.emit(); }
  setView(v: ViewMode) { this.view = v; if (this.scene) this.scene.view = v; this.emit(); }
  probe(t: string) { this.probes = this.probes[0] && !this.probes[1] ? [this.probes[0], t] : [t, null]; this.scene?.setProbes(this.probes); this.emit(); }
  syncScene() { const s = this.scene; if (!s) return; s.setMode(this.mode); s.view = this.view; s.setProbes(this.probes); s.select(this.sel?.kind ?? null, this.sel?.id ?? null); }

  /* ---------------------------------------------------------- operations */
  do(s: Step) { try { this.sim.apply(s); if (this.rec) { const dt = +(this.sim.t - this.rec.t).toFixed(1); if (dt >= 0.1) this.rec.steps.push({ op: 'wait', s: dt }); this.rec.steps.push(s); this.rec.t = this.sim.t; } } catch (e) { this.say((e as Error).message); } this.emit(); }
  /** The mains switch as a person throws it. Off is always immediate; on waits for the pause in Quiet mode, unless a test is being recorded. */
  mains() {
    const on = !this.sim.mains.on, go = () => { if (this.sim.mains.on !== on) this.do({ op: 'mains', on }); }; if (!on || !quiet.on || this.rec) return go();
    const s = this.pr.supply, e = this.review?.findings.filter(f => f.sev === 'error').length;
    quiet.open({ k: 'switch', supply: `This puts ${s.vll} V, ${s.phases === 3 ? 'three' : 'single'}-phase on the panel`, findings: e === undefined ? 'The design check has not been run since the last change.' : e ? `The design check found ${e} ${e === 1 ? 'error' : 'errors'}.` : 'The design check found no errors.', go });
  }
  act(dev: string, v: 'toggle' | boolean) { if (this.pr.devs.find(d => d.id === dev)?.part === 'mains') this.mains(); else if (v === 'toggle') { const m = this.sim.models.get(dev)!, on = !!(m.state.target ?? m.state.on); this.do({ op: 'act', dev, v: !on }); } else this.do({ op: 'act', dev, v }); }
  startRec() { this.restart(); this.rec = { steps: [], t: 0 }; this.running = true; this.emit(); }
  stopRec() { const r = this.rec; this.rec = null; if (r?.steps.length) { this.editSoft(p => void p.tests.push({ id: 't' + Date.now(), name: `Recorded test ${p.tests.length + 1}`, steps: r.steps })); this.say('Recorded. Add checks to turn it into a pass/fail test'); } this.emit(); }
  runLive(t: TestDef) { this.restart(); this.sim.mains.on = true; this.live = { test: t, r: new StepRunner(this.sim, t.steps) }; this.running = true; this.emit(); }
  setThermal(x: number) { this.thermal = this.sim.thermalSpeed = x; this.emit(); }
  stopFmea() { this.stopF = true; }
  async doFmea(wires: boolean) {
    if (!this.pr.safety) return; const { runFmea } = await import('../engine/runner'); this.stopF = false; this.running = false; this.fmea = { rows: [], done: 0, total: 1, running: true, wires }; this.emit();
    await runFmea(this.pr, this.pr.safety, { wires, wireLen: this.len, stop: () => this.stopF, onRow: (r, k, n) => { this.fmea = { rows: [...this.fmea!.rows, r], done: k, total: n, running: true, wires }; this.emit(); } }); this.fmea = { ...this.fmea!, running: false }; this.running = true; this.emit();
  }
  async doReview() { this.reviewing = true; this.emit(); await new Promise(r => setTimeout(r, 30)); const { review } = await import('../engine/review'); try { this.review = review(this.pr, this.len); } catch (e) { this.say(`Review stopped: ${(e as Error).message}`); } this.reviewing = false; this.emit(); }
  async doTests(list: TestDef[], machines = false) { const { runTest } = await import('../engine/runner'); const was = this.running; this.running = false; for (const t of list) { this.testing = t.id; this.results.delete(t.id); this.emit(); this.results.set(t.id, await runTest(this.pr, t, { wireLen: this.len, ...(machines && this.phys ? { prepare: (s: Sim) => attach(s, this.phys!, this.rigs), done: detach } : {}) })); } this.testing = null; this.running = was; this.emit();
    if (quiet.on && list.length > 1) quiet.open({ k: 'result', open: id => this.set({ tab: 'dryrun', testSel: id }), list: list.map(t => { const r = this.results.get(t.id)!, s = r?.steps.find(x => x.ok === false); return { id: t.id, name: t.name, pass: !!r?.pass, at: s && `Step ${s.i + 1}, ${describeStep(t.steps[s.i])}: ${s.msg}` }; }) });
  }
  hideFault(all: { target: string; mode: string; label: string }[]) { const c = all.filter(f => !['nuisance', 'jam'].includes(f.mode)), f = c[Math.floor(Math.random() * c.length)]; this.restart(); if (this.pr.safety) { const r = new StepRunner(this.sim, this.pr.safety.setup); while (!r.done && this.sim.t < 30) { this.sim.step(); r.tick(); } } this.sim.setFault(f.target, f.mode); this.sim.events = []; this.mystery = { ...f, solved: null }; this.running = true; this.emit(); }

  /* --------------------------------------------------------------- scope */
  defaultScope() {
    const c: Channel[] = []; for (const p of this.pr.procs) c.push({ e: `proc("${p.id}")`, label: p.name, unit: p.unit ?? (p.kind === 'thermal' ? '°C' : p.kind === 'pressure' ? 'psi' : '%') });
    for (const d of this.pr.devs) { const m = getPart(d.part).model; if (m === 'heater') c.push({ e: `W("${d.id}")`, label: `${d.id} power`, unit: 'W' }); if (m === 'motor') c.push({ e: `state("${d.id}","rpm")`, label: `${d.id} speed`, unit: 'rpm' }, { e: `state("${d.id}","amps")`, label: `${d.id} current`, unit: 'A' }); if (m === 'valve') c.push({ e: `state("${d.id}","x")`, label: `${d.id} opening`, unit: '0-1' }); }
    const ps = this.pr.devs.find(d => getPart(d.part).model === 'psu'); if (ps) c.push({ e: `V("${ps.id}:+","${ps.id}:-")`, label: `${ps.id} output`, unit: 'V' }); if (this.phys && c.length < 4) for (const d of this.rigs) for (const [k, l, u] of RIGS[d.kind].outs.slice(-2)) c.push({ e: `rig("${d.id}","${k}")`, label: `${d.name}: ${l.toLowerCase()}`, unit: u }); this.setScope(c.slice(0, 5));
  }
  setScope(c: Channel[]) { this.scope = c; this.data = c.map(() => new Float32Array(SCOPE_N).fill(NaN)); this.head = this.count = 0; this.emit(); }
  private sample() { this.sAcc += this.sim.dt; if (this.sAcc + 1e-9 < SCOPE_DT) return; this.sAcc = 0; if (!this.scopeRun) return; this.scope.forEach((c, i) => { let v = NaN; try { v = this.sim.eval(c.e); } catch { /* shown as a gap */ } this.data[i][this.head] = v; }); this.head = (this.head + 1) % SCOPE_N; this.count = Math.min(SCOPE_N, this.count + 1); }

  /* ---------------------------------------------------------------- loop */
  private last = 0; private drawn = 0;
  loop = (now: number) => {
    const dt = Math.min(0.1, (now - (this.last || now)) / 1000); this.last = now;
    if (this.running && !document.hidden) {
      this.acc = Math.min(this.acc + dt * this.speed, 0.4 * this.speed); const t0 = performance.now(), s0 = this.sim.t;
      try { while (this.acc >= this.sim.dt) { this.sim.step(); this.acc -= this.sim.dt; this.sample(); if (this.live && !this.live.r.done) { this.live.r.tick(); if (this.live.r.done) this.emit(); } if ((this.sim.t * 1000 | 0) % 8 === 0 && performance.now() - t0 > 11) { this.acc = Math.min(this.acc, 0.05); break; } } } catch (e) { this.running = false; this.say(`Simulation stopped: ${(e as Error).message}`); }
      if (dt > 0) this.actual += ((this.sim.t - s0) / dt - this.actual) * 0.05;
    }
    // While tests run nothing moves on screen, so it is drawn only four times a second and the tests get the rest.
    if (!this.testing || now - this.drawn > 250) { this.drawn = now; this.scene?.frame(this.sim, dt, this.running); }
    if (now - this.lastLive > 110) { this.lastLive = now; this.liveVer++; for (const f of this.liveSubs) f(); this.pushBridge(); }
  };

  /* -------------------------------------------------------------- bridge */
  connect() {
    this.bridge.ws?.close(); const ws = new WebSocket(this.bridge.url); this.bridge = { ...this.bridge, state: 'connecting', ws }; this.emit();
    ws.onopen = () => { this.bridge = { ...this.bridge, state: 'on' }; this.emit(); this.say('Bridge connected. External code can now drive the panel'); }; ws.onerror = () => { this.bridge = { ...this.bridge, state: 'error' }; this.emit(); }; ws.onclose = () => { if (this.bridge.ws === ws && this.bridge.state !== 'error') { this.bridge = { ...this.bridge, state: 'off' }; this.emit(); } };
    ws.onmessage = m => { try { const q = JSON.parse(String(m.data)); if (q.type !== 'write') return; const c = this.sim.controllers.find(x => x.dev.id === q.dev); if (!c || typeof q.v !== 'number' || !c.tags.has(q.tag)) return; const io = c.channels.find(x => x.tag === q.tag); if (io?.p.isOut) c.force.set(q.tag, q.v); else if (!io) c.write(q.tag, q.v); } catch { /* ignore malformed frames */ } };
  }
  disconnect() { this.bridge.ws?.close(); for (const c of this.sim.controllers) c.force.clear(); this.bridge = { ...this.bridge, state: 'off', ws: undefined }; this.emit(); }
  private pushBridge() { const b = this.bridge; if (b.state !== 'on' || b.ws?.readyState !== 1) return; b.ws.send(JSON.stringify({ type: 'tags', t: this.sim.t, ctrl: this.sim.controllers.map(c => ({ dev: c.dev.id, alive: c.alive, tags: [...c.tags].map(([k, v]) => { const io = c.channels.find(x => x.tag === k); return { k, v: Number.isNaN(v) ? null : io ? io.p.val : v, dir: io ? (io.p.isOut ? 'out' : 'in') : 'var', bool: io ? ['di', 'dosrc', 'dosink', 'rly', 'ttl'].includes(io.p.s.t) : false }; }) })) })); }
}
export const app = new Store();
export const useApp = () => { useSyncExternalStore(app.sub, () => app.ver); return app; };
/** Re-renders about nine times a second with fresh simulation values. */
export const useLive = () => { useSyncExternalStore(app.sub, () => app.ver); useSyncExternalStore(app.subLive, () => app.liveVer); return app; };
(globalThis as any).dryrun = app;

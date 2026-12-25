import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type { Dev, Project, RigDef, Wire } from '../types';
import { devPos, getPart } from '../catalog';
import { AWG, COLORS } from '../engine/wiredata';
import type { Sim } from '../engine/sim';
import { buildPart, doorHandle, MAT, type PartView } from './parts';
import { dress, garden, roomMap, tint } from '../quiet/skin';
import { OVERLAY } from '../rt/gather';
import { LIGHTS, Surround, type Around, type LightKey } from '../rt/light';
import { Tracer, type Rig } from '../rt/tracer';
import { Machines } from './machines';
import { onPage, steer, type Mark, type Stage, type Steer } from '../pad/steer';
import { BENCH, DUCT_H, DUCT_W, frame, partFrontZ, route, termPos, toWorld, type Frame, type V } from './geometry';

export type Mode = 'select' | 'wire' | 'probe';
export type ViewMode = 'real' | 'volts' | 'amps' | 'heat';
export interface Hover { kind: 'term' | 'wire' | 'dev'; id: string; x: number; y: number }
export interface SceneEvents {
  onSelect(kind: 'dev' | 'wire' | null, id: string | null): void;
  onAct(dev: string, v: 'toggle' | boolean): void;
  onWire(a: string, b: string): void;
  onProbe(ref: string): void;
  onMove(dev: string, x: number, y: number): void;
  onHover(h: Hover | null): void;
}
const DOOR_OPEN = 1.95;
const heat = (t: number, lo: number, hi: number) => { const x = Math.max(0, Math.min(1, (t - lo) / (hi - lo))); return new THREE.Color().setHSL(0.6 - 0.6 * x, 0.85, 0.5); };

export class PanelScene implements Stage {
  readonly r: THREE.WebGLRenderer; readonly cam: THREE.PerspectiveCamera; readonly ctl: OrbitControls;
  private scene = new THREE.Scene(); private root = new THREE.Group(); private panel = new THREE.Group(); private doorG = new THREE.Group(); private shell = new THREE.Group();
  private pr!: Project; private f!: Frame;
  private views = new Map<string, PartView & { dev: Dev }>();
  private wires = new Map<string, { w: Wire; mesh: THREE.Mesh; mat: THREE.MeshStandardMaterial; pts: V[]; door: boolean; len: number }>();
  private wireG = new THREE.Group(); private terms: string[] = []; private screws?: THREE.InstancedMesh; private halos?: THREE.InstancedMesh; private pick?: THREE.InstancedMesh;
  private dots: THREE.InstancedMesh; private leads: Record<'red' | 'black', THREE.Group>;
  private smoke = new Map<string, THREE.Points>();
  private door = DOOR_OPEN; doorTarget = DOOR_OPEN;
  mode: Mode = 'select'; view: ViewMode = 'real'; editable = true;
  private sel: { kind: 'dev' | 'wire'; id: string } | null = null; private selBox = new THREE.BoxHelper(new THREE.Object3D(), '#ff4a1c');
  private marks = new Set<string>(); private hi = new Set<string>(); private wireFrom: string | null = null; private probes: [string | null, string | null] = [null, null];
  private ray = new THREE.Raycaster(); private ptr = new THREE.Vector2(9, 9); private ptrPx = { x: 0, y: 0 }; private hover: Hover | null = null;
  private down: { x: number; y: number; act?: { dev: string; kind: string }; drag?: { dev: Dev; plane: THREE.Plane; off: THREE.Vector3; moved: boolean; from: [number, number] } } | null = null;
  private fly: { p: THREE.Vector3; t: THREE.Vector3; k: number; p0: THREE.Vector3; t0: THREE.Vector3 } | null = null; private phase = 0; private slow = 0; private ro: ResizeObserver;

  constructor(readonly el: HTMLElement, private ev: SceneEvents) {
    this.r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.toneMapping = THREE.NeutralToneMapping; this.r.toneMappingExposure = 0.86;
    this.r.setPixelRatio(Math.min(2, devicePixelRatio)); el.appendChild(this.r.domElement); this.r.domElement.style.cssText = 'display:block;width:100%;height:100%;touch-action:none';
    this.cam = new THREE.PerspectiveCamera(34, 1, 0.1, 200); this.ctl = new OrbitControls(this.cam, this.r.domElement);
    Object.assign(this.ctl, { enableDamping: true, dampingFactor: 0.12, minDistance: 1.2, maxDistance: 75, maxPolarAngle: 1.75, zoomToCursor: true });
    this.sur = new Surround(this.r); this.tracer = new Tracer(this.r, this.scene, this.cam, () => this.rig);
    this.root.scale.setScalar(0.01); this.scene.add(this.root); this.root.add(this.shell, this.panel, this.doorG, this.wireG, this.machines.g);
    const key = this.key; key.position.set(-5, 11, 13); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02;
    Object.assign(key.shadow.camera, { left: -10, right: 13, top: 9, bottom: -9, near: 1, far: 45 }); this.scene.add(key); key.target.position.set(2, -1, 0); this.scene.add(key.target);
    const fill = this.fill; fill.position.set(12, 5, 9); this.scene.add(fill);
    this.dots = new THREE.InstancedMesh(new THREE.SphereGeometry(2.1, 8, 6), new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false }), 1400); this.dots.count = 0; this.dots.frustumCulled = false; this.root.add(this.dots);
    const lead = (c: string) => { const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.4 }); const tip = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 1.1, 16, 12), MAT.screw), h = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 2.6, 46, 16), m), gd = new THREE.Mesh(new THREE.CylinderGeometry(5.4, 5.4, 2, 20), m); tip.rotation.x = h.rotation.x = gd.rotation.x = Math.PI / 2; tip.rotation.x = -Math.PI / 2; tip.position.z = 8; h.position.z = 39; gd.position.z = 18; g.add(tip, h, gd); g.visible = false; g.rotation.set(-0.5, 0.35, 0); this.root.add(g); return g; };
    this.leads = { red: lead('#d0201c'), black: lead('#17181a') };
    this.selBox.visible = false; (this.selBox.material as THREE.LineBasicMaterial).depthTest = false; this.selBox.layers.enable(OVERLAY); this.scene.add(this.selBox);
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(el); this.bind(); this.setTheme(false);
  }
  setTheme(dark: boolean) { this.dark = dark; this.mood(); }
  /** Porcelain, copper and raked sand in place of the plain workshop. Labels, wires, lamps and safety colours stay as they are. */
  setQuiet(on: boolean) {
    if (on === this.quiet) return; this.quiet = on; this.restoreBodies(); for (const g of [this.shell, this.panel, this.doorG]) dress(g, on);
    if (on && !this.quietEnv) roomMap(this.r, t => { this.quietEnv = t; this.mood(); }); this.mood();
  }
  private dark = false; private quiet = false; private sur: Surround; private quietEnv: Around | null = null; private rig: Rig | null = null; private light: LightKey = 'shop';
  /** Follows light rays once the view is still. */
  readonly tracer: Tracer; rays = false;
  setLight(l: LightKey) { if (l === 'lamps') l = 'shop'; if (l !== this.light) { this.light = l; this.mood(); } }
  private sandG: THREE.Group | null = null; private floor: THREE.Mesh | null = null;
  private key = new THREE.DirectionalLight('#fff6ea', 2.0); private fill = new THREE.DirectionalLight('#dfe9ff', 0.6);
  private mood() {
    const d = this.dark, q = this.quiet, k = this.light, l = LIGHTS[k], shop = k === 'shop', bg = new THREE.Color(q ? (d ? '#1b2036' : '#c9c0b4') : d ? '#1a1e22' : '#cdd3d8').multiplyScalar(k === 'dark' ? 0.05 : 1);
    this.scene.background = bg; this.scene.fog = q ? new THREE.Fog(bg, 20, 62) : new THREE.Fog(bg, 26, 60); this.haze = [this.scene.fog.near, this.scene.fog.far]; this.floorMat.color.set(d ? '#2a2f34' : '#aeb5bb');
    const e = q && k !== 'day' ? this.quietEnv : null, a = e ?? (k === 'day' ? this.sur.sky() : this.sur.room()); this.scene.environment = a.soft; this.scene.environmentIntensity = (shop ? (e ? (d ? 0.62 : 1.25) : l.env) : e ? l.env * 2.5 : l.env) / a.mean;
    this.key.color.set(shop && q ? (d ? '#c3ceff' : '#ffeedd') : l.color); this.key.intensity = shop && q ? (d ? 2 : 2.5) : l.power; this.key.position.set(...(shop && q ? [-4.5, 8, 15] : l.dir) as V).setLength(18); this.keyAt.copy(this.key.position); this.shift = 0; this.key.target.position.x = 2;
    this.fill.color.set(q ? '#c9d6ff' : '#dfe9ff'); this.fill.intensity = shop && q ? 0.45 : l.fill;
    // The traced picture needs no fill light: it finds the bounced light for itself.
    this.rig = { dir: this.key.position.clone().sub(this.key.target.position), color: this.key.color, power: this.key.intensity, size: shop && q ? 2.5 : l.size, env: a.cube, chart: a.chart, gain: this.scene.environmentIntensity, glow: l.glow }; this.tracer.dirty();
    if (this.floor) this.floor.visible = !q; if (q && !this.sandG && this.f) { this.sandG = garden(); this.sandG.position.set(0, -this.f.h / 2 - 780, -40); this.shell.add(this.sandG); } if (this.sandG) { this.sandG.visible = q; if (q) tint(d); }
  }
  /** Gives heat-coloured bodies their own material back. */
  private restoreBodies() { for (const v of this.views.values()) for (const b of v.body) if (b.userData.orig) { (b as THREE.Mesh).material = b.userData.orig; delete b.userData.orig; } }
  private floorMat = new THREE.MeshStandardMaterial({ color: '#aeb5bb', roughness: 0.75, metalness: 0.05 });
  private resize() { const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1; this.r.setSize(w, h, false); this.cam.aspect = w / h; this.cam.fov = w / h < 0.9 ? 46 : 34; this.cam.updateProjectionMatrix(); }
  /* ---------------------------------------------------------------- machines */
  readonly machines = new Machines(); private rigs: RigDef[] = []; private keyAt = new THREE.Vector3(); private shift = 0;
  /** Machines beside the bench. They must already be running in the simulation given. */
  setMachines(d: RigDef[], sim?: Sim) { this.rigs = d; if (this.f) this.machines.set(d, sim ?? null, this.f.bench[0] + BENCH.w / 2 + 420, -this.f.h / 2 - 780, 0); this.tracer.dirty(); }
  /** Shadows are only drawn in a box round the panel. The box goes along when you look at the machines. */
  private follow() { const x = this.ctl.target.x, s = this.machines.any && x > 14 ? x - 2 : 0; if (Math.abs(s - this.shift) < (s ? 1.5 : 0.01)) return; this.shift = s; this.key.position.copy(this.keyAt); this.key.position.x += s; this.key.target.position.x = 2 + s; this.key.target.updateMatrixWorld(); const f = this.scene.fog as THREE.Fog; f.near = s ? 70 : this.haze[0]; f.far = s ? 160 : this.haze[1]; }
  private haze = [26, 60];
  dispose() { this.ro.disconnect(); this.tracer.dispose(); this.ctl.dispose(); this.r.dispose(); this.r.domElement.remove(); }

  /* ---------------------------------------------------------------- building */
  setProject(pr: Project, fresh = false) {
    this.pr = pr; this.f = frame(pr);
    this.buildShell();
    for (const v of this.views.values()) v.group.removeFromParent();
    this.views.clear(); for (const s of this.smoke.values()) s.removeFromParent(); this.smoke.clear();
    for (const d of pr.devs) this.addPart(d);
    if (this.quiet) for (const g of [this.shell, this.panel, this.doorG]) dress(g, true); this.mood();
    this.buildTerms(); this.buildWires();
    if (fresh) this.preset('iso', true);
    this.refreshSel();
  }
  private addPart(d: Dev) {
    const p = getPart(d.part), v = buildPart(p, d), c = devPos(this.pr, d);
    if (p.look === 'mains') { const q = toWorld(this.f, 'field', 'mains', 0, 0, [0, 0, 0], 0, 0); v.group.position.set(...q); this.panel.add(v.group); }
    else if (c.zone === 'door') { v.group.position.set(c.x + this.f.w / 2, c.y, 3); this.doorG.add(v.group); }
    else if (c.zone === 'field') { v.group.position.set(this.f.bench[0] + c.x, this.f.bench[1], this.f.bench[2] - c.y); v.group.rotation.x = -Math.PI / 2; this.panel.add(v.group); }
    else { v.group.position.set(c.x, c.y, (p.mount === 'din' ? 15 : 9) + c.z); this.panel.add(v.group); }
    if (p.look === 'disc' && c.zone === 'panel') {
      const hd = doorHandle(d), len = Math.max(10, this.f.d - 15 - p.size[2] - 4), shaft = new THREE.Mesh(new THREE.BoxGeometry(6, 6, len), MAT.steel); hd.group.position.set(c.x + this.f.w / 2, c.y, 2); this.doorG.add(hd.group); shaft.position.z = p.size[2] + len / 2; shaft.userData = { dev: d.id, act: 'toggle' }; v.group.add(shaft); v.move = hd.move;
    }
    this.views.set(d.id, { ...v, dev: d });
  }
  private buildShell() {
    const f = this.f, g = this.shell; g.clear(); this.doorG.clear(); this.sandG = null;
    const paint = new THREE.MeshStandardMaterial({ color: '#9aa1a6', roughness: 0.55, metalness: 0.15 }), white = new THREE.MeshStandardMaterial({ color: '#eceeea', roughness: 0.62 }), duct = new THREE.MeshStandardMaterial({ color: '#b9bec2', roughness: 0.7 });
    const box = (w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number, p: THREE.Object3D = g) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; p.add(o); return o; };
    const t = 2.5, { w, h, d } = f;
    box(w, h, t, paint, 0, 0, -16); box(t, h, d + 16, paint, -w / 2, 0, d / 2 - 8); box(t, h, d + 16, paint, w / 2, 0, d / 2 - 8); box(w, t, d + 16, paint, 0, h / 2, d / 2 - 8); box(w, t, d + 16, paint, 0, -h / 2, d / 2 - 8);
    for (const s of [-1, 1]) { box(12, h, 2, paint, s * (w / 2 - 6), 0, d - 2); box(w, 12, 2, paint, 0, s * (h / 2 - 6), d - 2); }
    box(f.iw, f.ih, 3, white, 0, 0, 0);
    const rg = railGeo(f.iw - 2 * (DUCT_W + 10));
    for (const y of f.rails) { const o = new THREE.Mesh(rg, MAT.din); o.position.set(0, y, 1.5); o.castShadow = o.receiveShadow = true; g.add(o); }
    // slotted duct: floor plus fingers
    const fingers: THREE.Matrix4[] = [], m = new THREE.Matrix4();
    const run = (x0: number, y0: number, len: number, vert: boolean) => { box(vert ? DUCT_W : len, vert ? len : DUCT_W, 2, duct, x0, y0, 3); for (let k = -len / 2 + 6; k < len / 2 - 3; k += 10) for (const e of [-1, 1]) fingers.push(m.clone().makeRotationZ(vert ? Math.PI / 2 : 0).setPosition(vert ? x0 + (e * DUCT_W) / 2 : x0 + k, vert ? y0 + k : y0 + (e * DUCT_W) / 2, 3 + DUCT_H / 2)); };
    for (const y of f.ducts) run(0, y, f.iw - 2 * DUCT_W - 8, false); for (const e of [-1, 1]) run(e * f.vx, 0, f.ih - 10, true);
    const fi = new THREE.InstancedMesh(new THREE.BoxGeometry(6.2, 1.6, DUCT_H), duct, fingers.length); fingers.forEach((q, i) => fi.setMatrixAt(i, q)); fi.castShadow = fi.receiveShadow = true; g.add(fi);
    // chassis stud, cable glands
    const stud = new THREE.Mesh(new THREE.CylinderGeometry(4, 4, 14, 6), MAT.brass); stud.rotation.x = Math.PI / 2; stud.position.set(-f.iw / 2 + 50, -f.ih / 2 + 26, 8); g.add(stud);
    for (const x of [-w / 2 + 78, w / 2 - 79]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(20, 20, 24, 8), MAT.black); c.position.set(x, -h / 2 - 8, 67); c.castShadow = true; g.add(c); }
    // door
    const door = box(w - 2, h - 2, 2.5, paint, w / 2, 0, 0, this.doorG); door.userData.door = true; box(w - 30, h - 30, 1, white, w / 2, 0, -2.2, this.doorG); for (const y of [-h * 0.3, h * 0.3]) box(8, 40, 8, MAT.steel, 0, y, 1, this.doorG);
    const latch = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 8, 24), MAT.steel); latch.rotation.x = Math.PI / 2; latch.position.set(w - 24, 0, 5); latch.userData.door = true; this.doorG.add(latch); this.doorG.position.set(-w / 2, 0, d);
    // strut stand, bench, floor
    const fy = -h / 2 - 780; for (const x of [-w / 2 + 60, w / 2 - 60]) { box(41, h + 820, 41, MAT.din, x, -390, -40); } for (const y of [h / 2 - 60, -h / 2 + 60]) box(w + 60, 41, 20, MAT.din, 0, y, -30);
    const [bx, by, bz] = f.bench, top = new THREE.MeshStandardMaterial({ color: '#44606e', roughness: 0.8 }); box(BENCH.w, 24, BENCH.d, top, bx, by - 12, bz); box(BENCH.w + 6, 28, 6, MAT.dark, bx, by - 13, bz + BENCH.d / 2); for (const a of [-1, 1]) for (const b of [-1, 1]) box(45, by - 24 - fy, 45, MAT.dark, bx + a * (BENCH.w / 2 - 40), (by - 24 + fy) / 2, bz + b * (BENCH.d / 2 - 40));
    const tray = box(BENCH.w - 20, 3, 46, MAT.din, bx, by + 1.5, bz - BENCH.d / 2 + 36); tray.receiveShadow = true;
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(48000, 48000), this.floorMat); fl.rotation.x = -Math.PI / 2; fl.position.set(0, fy, 0); fl.receiveShadow = true; fl.userData.ground = true; g.add(fl); this.floor = fl;
  }
  private termWorld(ref: string) { return termPos(this.pr, this.f, ref, this.door); }
  private buildTerms() {
    for (const m of [this.screws, this.halos, this.pick]) if (m) { m.removeFromParent(); m.dispose(); }
    this.terms = ['ENC:PE', ...this.pr.devs.flatMap(d => getPart(d.part).terms.map(t => `${d.id}:${t.id}`))];
    const n = this.terms.length, sg = new THREE.CylinderGeometry(1.75, 1.75, 1.4, 14); sg.rotateX(Math.PI / 2);
    this.screws = new THREE.InstancedMesh(sg, MAT.screw, n); this.halos = new THREE.InstancedMesh(new THREE.TorusGeometry(3.1, 0.55, 8, 22), new THREE.MeshBasicMaterial({ color: '#ffffff', toneMapped: false, depthTest: false, transparent: true, opacity: 0.95 }), n);
    this.pick = new THREE.InstancedMesh(new THREE.SphereGeometry(3.3, 8, 6), new THREE.MeshBasicMaterial({ visible: false }), n);
    for (const m of [this.screws, this.halos, this.pick]) { m.frustumCulled = false; this.root.add(m); } this.halos.renderOrder = 5; this.placeTerms();
  }
  private placeTerms() {
    const o = new THREE.Object3D();
    this.terms.forEach((t, i) => {
      const p = this.termWorld(t)!; o.position.set(...p.pos); o.rotation.set(0, 0, 0); o.scale.setScalar(1);
      const zone = p.dev ? (p.dev.part === 'mains' ? 'panel' : devPos(this.pr, p.dev).zone) : 'panel';
      if (zone === 'field') o.rotation.x = -Math.PI / 2; if (zone === 'door') o.rotation.y = -this.door; o.updateMatrix(); this.screws!.setMatrixAt(i, o.matrix); this.pick!.setMatrixAt(i, o.matrix);
      const show = this.marks.has(t) || this.mode !== 'select' || (this.hover?.kind === 'term' && this.hover.id === t), sc = this.marks.has(t) || this.hover?.id === t ? 1.25 : this.mode === 'select' ? 0 : 0.72; o.scale.setScalar(show ? sc : 0); o.updateMatrix(); this.halos!.setMatrixAt(i, o.matrix);
      this.halos!.setColorAt(i, new THREE.Color(t === this.wireFrom ? '#ff4a1c' : t === this.probes[0] ? '#ff2a20' : t === this.probes[1] ? '#111111' : this.hover?.id === t ? '#ffffff' : this.marks.has(t) ? '#ffcf33' : '#7fd3ff'));
    });
    for (const m of [this.screws!, this.halos!, this.pick!]) { m.instanceMatrix.needsUpdate = true; m.computeBoundingSphere(); } this.halos!.instanceColor!.needsUpdate = true;
  }
  buildWires() {
    this.wireG.clear(); for (const x of this.wires.values()) x.mesh.geometry.dispose(); this.wires.clear();
    for (const w of this.pr.wires) this.addWire(w); this.refreshSel();
  }
  private addWire(w: Wire) {
    const pts = route(this.pr, this.f, w, this.door); if (pts.length < 2) return;
    const c = COLORS[w.color] ?? COLORS.BK, mat = new THREE.MeshStandardMaterial({ color: c.hex, roughness: 0.45 }), g = tube(pts, AWG[w.awg].od / 2);
    if (w.color === 'GN/YE' || w.color === 'WH/BU') { mat.map = stripe(w.color); mat.color.set('#fff'); }
    const mesh = new THREE.Mesh(g, mat); mesh.castShadow = true; mesh.receiveShadow = true; mesh.userData.wire = w.id; this.wireG.add(mesh);
    const isDoor = [w.a, w.b].some(t => this.pr.devs.find(d => d.id === t.split(':')[0])?.zone === 'door'); let len = 0; for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1], pts[i][2] - pts[i - 1][2]);
    this.wires.set(w.id, { w, mesh, mat, pts, door: isDoor, len });
  }
  /* --------------------------------------------------------------- selection */
  select(kind: 'dev' | 'wire' | null, id: string | null) { this.sel = kind && id ? { kind, id } : null; this.refreshSel(); }
  highlight(ids: string[], terms: string[] = []) { this.hi = new Set(ids); this.marks = new Set(terms); this.placeTerms(); this.refreshSel(); }
  setWireFrom(t: string | null) { this.wireFrom = t; this.placeTerms(); }
  setProbes(p: [string | null, string | null]) { this.probes = p; this.placeTerms(); }
  setMode(m: Mode) { this.mode = m; this.wireFrom = null; this.placeTerms(); }
  private refreshSel() {
    const v = this.sel?.kind === 'dev' ? this.views.get(this.sel.id) : undefined;
    if (v) { this.root.updateMatrixWorld(true); this.selBox.setFromObject(v.group); this.selBox.visible = true; } else this.selBox.visible = false;
    for (const [id, x] of this.wires) { const on = this.sel?.id === id || this.hi.has(id); x.mat.emissive.set(on ? '#ff4a1c' : '#000000'); x.mat.emissiveIntensity = on ? 0.75 : 0; }
  }
  preset(k: 'iso' | 'front' | 'bench' | 'door' | 'wide' | 'machines', snap = false) {
    const f = this.f, u = 0.01, asp = this.cam.aspect < 1 ? 1.55 : 1, H = f.h * u, W = f.w * u, bx = f.bench[0] * u, by = f.bench[1] * u, bz = f.bench[2] * u; let p: V, t: V;
    if (k === 'machines' && this.machines.any) { const m = this.machines, c = m.g.position, w = m.width * u, x = c.x * u + w / 2, y = c.y * u; p = this.frameUp(x, y + 8, w + 1.5, 17); t = [x, y + 7.6, 0]; }
    else if (k === 'front') { p = [0, 0, H * 1.95 * asp + 1]; t = [0, 0, 0]; } else if (k === 'bench') { p = [bx - 1, by + 7.5 * asp, bz + 10 * asp]; t = [bx, by, bz]; }
    else if (k === 'door') { this.doorTarget = 0; p = [0, 0.3, H * 1.8 * asp + f.d * u + 1]; t = [0, 0, f.d * u]; } else if (k === 'wide') { p = [W * 0.9 + 3, 5.5, 23 * asp]; t = [bx * 0.42, -1.4, 0]; } else { p = [3.4, 1.6, H * 2.05 * asp + 1.5]; t = [0.9, -0.25, 0]; }
    if (snap) { this.cam.position.set(...p); this.ctl.target.set(...t); this.ctl.update(); this.fly = null; } else this.flyTo(p, t);
  }
  /** Where to stand so that a width and a height both fit. */
  private frameUp(x: number, y: number, w: number, h: number): V { const k = Math.tan((this.cam.fov * Math.PI) / 360), d = Math.max(w / 2 / (k * this.cam.aspect), h / 2 / k); return [x - d * 0.1, y + d * 0.12, d + 2.5]; }
  /** Goes up to one machine. */
  lookAt(id: string) { const m = this.machines.at(id); if (!m) return; const c = this.machines.g.position, x = (c.x + m.x) * 0.01, y = c.y * 0.01 + 8.2; this.flyTo(this.frameUp(x, y, m.w * 0.01 + 1, 17), [x, y, 0]); }
  focus(id: string) { const v = this.views.get(id); if (!v) return; const b = new THREE.Box3().setFromObject(v.group), c = b.getCenter(new THREE.Vector3()), s = Math.max(1.1, b.getSize(new THREE.Vector3()).length()), z = v.dev.zone; const d = z === 'field' ? new THREE.Vector3(-0.1, 0.9, 1) : z === 'door' && this.doorTarget > 0 ? new THREE.Vector3(1, 0.1, 0.2) : new THREE.Vector3(0.12, 0.12, 1); const p = c.clone().add(d.normalize().multiplyScalar(s * 2.6 + 0.8)); this.flyTo([p.x, p.y, p.z], [c.x, c.y, c.z]); }
  private flyTo(p: V, t: V) { if (matchMedia('(prefers-reduced-motion: reduce)').matches) { this.cam.position.set(...p); this.ctl.target.set(...t); return; } this.fly = { p: new THREE.Vector3(...p), t: new THREE.Vector3(...t), k: 0, p0: this.cam.position.clone(), t0: this.ctl.target.clone() }; }
  snapshot() { if (!this.tracer.pass) this.r.render(this.scene, this.cam); return this.r.domElement.toDataURL('image/png'); }
  get doorOpen() { return this.doorTarget > 0.1; }

  /* ------------------------------------------------------------- interaction */
  private bind() {
    const c = this.r.domElement;
    c.addEventListener('pointermove', e => { this.setPtr(e); const d = this.down; if (d?.drag) this.drag(d.drag); else if (!d) this.updateHover(); });
    c.addEventListener('pointerleave', () => { this.ptr.set(9, 9); if (this.hover) { this.hover = null; this.ev.onHover(null); this.placeTerms(); } });
    c.addEventListener('pointerdown', e => {
      if (e.button) return; this.setPtr(e); this.fly = null; const h = this.cast(); this.down = { x: e.clientX, y: e.clientY };
      if (this.mode !== 'select' || !h) return;
      if (h.act) { this.down.act = { dev: h.dev!, kind: h.act }; this.ctl.enabled = false; if (h.act === 'press') this.ev.onAct(h.dev!, true); c.setPointerCapture(e.pointerId); return; }
      const v = h.dev ? this.views.get(h.dev) : undefined;
      if (v && this.editable && this.sel?.id === h.dev && !v.dev.parent && v.dev.part !== 'mains') { const n = v.dev.zone === 'field' ? new THREE.Vector3(0, 1, 0) : v.dev.zone === 'door' ? new THREE.Vector3(Math.sin(-this.door), 0, Math.cos(this.door)) : new THREE.Vector3(0, 0, 1), plane = new THREE.Plane().setFromNormalAndCoplanarPoint(n, h.point); this.down.drag = { dev: v.dev, plane, off: h.point.clone(), moved: false, from: [v.dev.x, v.dev.y] }; this.ctl.enabled = false; c.setPointerCapture(e.pointerId); }
    });
    const up = (e: PointerEvent) => {
      const d = this.down; this.down = null; this.ctl.enabled = true; if (!d || e.button) return; this.setPtr(e);
      if (d.act) { if (d.act.kind === 'press') this.ev.onAct(d.act.dev, false); else this.ev.onAct(d.act.dev, 'toggle'); this.ev.onSelect('dev', d.act.dev); return; }
      if (d.drag?.moved) { const v = d.drag.dev, x = v.x, y = v.y; [v.x, v.y] = d.drag.from; this.ev.onMove(v.id, x, y); return; } // put the original back first so undo can return to it
      if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > 5) return; const h = this.cast();
      if (this.mode === 'wire') { if (!h?.term) { this.setWireFrom(null); return; } if (!this.wireFrom) this.setWireFrom(h.term); else { if (h.term !== this.wireFrom) this.ev.onWire(this.wireFrom, h.term); this.setWireFrom(null); } return; }
      if (this.mode === 'probe') { if (h?.term) this.ev.onProbe(h.term); return; }
      if (h?.wire) this.ev.onSelect('wire', h.wire); else if (h?.dev) this.ev.onSelect('dev', h.dev); else if (h?.door) this.doorTarget = this.doorOpen ? 0 : DOOR_OPEN; else this.ev.onSelect(null, null);
    };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', () => { if (this.down?.act?.kind === 'press') this.ev.onAct(this.down.act.dev, false); this.down = null; this.ctl.enabled = true; });
  }
  private drag(d: { dev: Dev; plane: THREE.Plane; off: THREE.Vector3; moved: boolean; from: [number, number] }) {
    const q = new THREE.Vector3(); this.ray.setFromCamera(this.ptr, this.cam); if (!this.ray.ray.intersectPlane(d.plane, q)) return; const dx = (q.x - d.off.x) * 100, dy = (q.y - d.off.y) * 100, dz = (q.z - d.off.z) * 100, v = d.dev, p = getPart(v.part);
    if (!d.moved && Math.hypot(dx, dy, dz) < 3) return; d.moved = true;
    if (v.zone === 'field') { v.x += dx; v.y -= dz; } else if (v.zone === 'door') { const c = Math.cos(this.door), s = Math.sin(this.door); v.x += dx * c + dz * s; v.y += dy; } else { v.x += dx; v.y += dy; }
    d.off.copy(q); const lim = v.zone === 'field' ? [BENCH.w / 2 - 40, BENCH.d / 2 - 40] : v.zone === 'door' ? [this.f.w / 2 - 30, this.f.h / 2 - 30] : [this.f.iw / 2 - p.size[0] / 2, this.f.ih / 2]; v.x = Math.max(-lim[0], Math.min(lim[0], v.x)); v.y = Math.max(-lim[1], Math.min(lim[1], v.y));
    const g = this.views.get(v.id)!.group; const y = v.zone === 'panel' && p.mount === 'din' ? this.snapY(v.y) : v.y; if (v.zone === 'field') g.position.set(this.f.bench[0] + v.x, this.f.bench[1], this.f.bench[2] - v.y); else if (v.zone === 'door') g.position.set(v.x + this.f.w / 2, v.y, 3); else g.position.set(v.x, y, g.position.z);
    for (const c of this.pr.devs) if (c.parent === v.id) { const cp = devPos({ ...this.pr, devs: this.pr.devs.map(x => (x === v ? { ...v, y } : x)) }, c); this.views.get(c.id)!.group.position.set(cp.x, cp.y, this.views.get(c.id)!.group.position.z); }
    this.refreshSel();
  }
  snapY(y: number) { return this.f.rails.reduce((a, b) => (Math.abs(b - y) < Math.abs(a - y) ? b : a)); }
  /* what a game controller needs: the camera, what there is to pick, and what a press would pick */
  get canvas() { return this.r.domElement; }
  steer(s: Steer) { this.fly = null; steer(this.cam, this.ctl, s); }
  spots(): Mark[] {
    this.cam.updateMatrixWorld(); const b = this.r.domElement.getBoundingClientRect(), out: Mark[] = [], add = (m: Mark | null) => { if (m) out.push(m); }, q = new THREE.Vector3(), M = new THREE.Matrix4();
    if (this.mode === 'select') for (const [id, v] of this.views) { const o = new THREE.Box3().setFromObject(v.group); o.getCenter(q); if (v.dev.zone === 'field') q.y = o.max.y; else if (v.dev.zone === 'panel') q.z = o.max.z; add(onPage(q, this.cam, b, id)); } /* the face you see, not the middle: that hides behind its neighbours */ else this.terms.forEach((t, i) => { this.pick!.getMatrixAt(i, M); add(onPage(q.setFromMatrixPosition(M).applyMatrix4(this.root.matrixWorld), this.cam, b, t)); }); return out;
  }
  under(x: number, y: number) { const p = this.ptr.clone(), px = this.ptrPx; this.setPtr({ clientX: x, clientY: y }); const h = this.cast(); this.ptr.copy(p); this.ptrPx = px; return h ? h.term ?? h.dev ?? null : null; }
  private setPtr(e: { clientX: number; clientY: number }) { const b = this.r.domElement.getBoundingClientRect(); this.ptrPx = { x: e.clientX - b.left, y: e.clientY - b.top }; this.ptr.set((this.ptrPx.x / b.width) * 2 - 1, -(this.ptrPx.y / b.height) * 2 + 1); }
  private cast(): { term?: string; wire?: string; dev?: string; act?: string; door?: boolean; point: THREE.Vector3 } | null {
    this.ray.setFromCamera(this.ptr, this.cam);
    const objs: THREE.Object3D[] = [this.pick!, this.wireG, this.doorG, this.panel, this.shell], hits = this.ray.intersectObjects(objs, true); if (!hits.length) return null;
    // Terminals are small and sit just inside housings: let them win if they are close behind the surface.
    const near = hits.find(h => h.object !== this.pick)?.distance ?? 1e9, t = hits.find(h => h.object === this.pick && h.distance < near + 0.12); if (t && this.mode !== 'select') return { term: this.terms[t.instanceId!], point: t.point };
    const h = hits.find(q => q.object !== this.pick); if (!h) return null; const u = h.object.userData; return { wire: u.wire, dev: u.dev, act: u.act, door: u.door, point: h.point };
  }
  private updateHover() {
    const h = this.cast(); let n: Hover | null = null; if (h?.term) n = { kind: 'term', id: h.term, ...this.ptrPx }; else if (h?.wire) n = { kind: 'wire', id: h.wire, ...this.ptrPx }; else if (h?.dev) n = { kind: 'dev', id: h.dev, ...this.ptrPx };
    this.r.domElement.style.cursor = h?.act && this.mode === 'select' ? 'pointer' : this.mode !== 'select' ? 'crosshair' : h?.dev || h?.wire || h?.door ? 'pointer' : 'grab';
    const ch = n?.id !== this.hover?.id; if (ch || n) { this.hover = n; this.ev.onHover(n); } if (ch && this.mode !== 'select') this.placeTerms();
  }

  /* ------------------------------------------------------------------- frame */
  frame(sim: Sim, dt: number, running: boolean) {
    if (this.fly) { const f = this.fly; f.k = Math.min(1, f.k + dt / 0.7); const e = 1 - (1 - f.k) ** 3; this.cam.position.lerpVectors(f.p0, f.p, e); this.ctl.target.lerpVectors(f.t0, f.t, e); if (f.k >= 1) this.fly = null; }
    this.ctl.update();
    if (Math.abs(this.door - this.doorTarget) > 1e-3) { const s = dt * 3.2; this.door += Math.max(-s, Math.min(s, this.doorTarget - this.door)); for (const [id, x] of [...this.wires]) if (x.door) { this.wireG.remove(x.mesh); x.mesh.geometry.dispose(); this.wires.delete(id); this.addWire(x.w); } this.placeTerms(); this.refreshSel(); }
    this.doorG.rotation.y = -this.door;
    for (const [id, v] of this.views) {
      const m = sim.models.get(id); if (!m) continue; const st: Record<string, any> = { ...m.state, dead: !!m.dead }; if (v.dev.part.startsWith('heater')) st.heat = Math.max(0, Math.min(1, (m.temp - 60) / 350)); if (getPart(v.dev.part).model === 'safety') st.pwr = (st.ch1 || st.ch2 || sim.volts(`${id}:A1`, `${id}:A2`).dc > 18);
      for (const l of v.leds) { const q = st[l.key]; l.mat.emissiveIntensity = (typeof q === 'number' ? Math.max(0, Math.min(1, q)) : q ? 1 : 0) * l.gain * 0.5; }
      v.move?.(st, dt); this.puff(id, v, !!m.dead, dt);
    }
    const busy = this.machines.any && this.machines.update(sim, dt, running); this.follow();
    this.colourWires(sim, dt, running); this.placeLeads(); this.tracer.draw(this.rays && this.view === 'real' && this.mode === 'select', busy || !!this.fly || !!this.down || Math.abs(this.door - this.doorTarget) > 1e-3);
  }
  private colourWires(sim: Sim, dt: number, running: boolean) {
    this.phase += running ? dt : 0; this.slow += dt; const upd = this.slow > 0.1; if (upd) this.slow = 0; let n = 0; const o = new THREE.Object3D(), col = new THREE.Color(), gnd = 'ENC:PE';
    for (const [id, x] of this.wires) {
      const s = sim.wires.get(id); if (!s) continue; const i = s.b.irms;
      if (upd) {
        const striped = x.w.color.includes('/') && this.view === 'real'; if (x.mat.map && !striped) { x.mat.map = null; x.mat.needsUpdate = true; } else if (!x.mat.map && striped) { x.mat.map = stripe(x.w.color); x.mat.needsUpdate = true; }
        if (this.view === 'real') x.mat.color.set(s.melted ? '#2b1a12' : striped ? '#fff' : (COLORS[x.w.color] ?? COLORS.BK).hex);
        else if (this.view === 'volts') { const v = sim.volts(x.w.a, gnd); x.mat.color.set(v.ac > 25 ? '#e8251a' : Math.abs(v.dc) > 3 ? (v.dc > 0 ? '#2f7df0' : '#a04fe0') : '#8d949a'); } else if (this.view === 'amps') { const q = i / AWG[x.w.awg].amps; x.mat.color.copy(i < 0.002 ? col.set('#868d93') : heat(q, 0, 1)); } else x.mat.color.copy(heat(s.temp, 20, 90));
      }
      if ((this.view === 'amps' || this.view === 'volts') && i > 0.004) {
        const ac = s.b.iac > Math.abs(s.b.i), gap = 46, k = Math.floor(x.len / gap), sp = 40 + 130 * Math.min(1, Math.log10(1 + i * 8) / 2), dir = ac ? 0 : Math.sign(s.b.i), off = ac ? Math.sin(this.phase * 9) * 9 : ((this.phase * sp * dir) % gap + gap) % gap;
        for (let q = 0; q < k && n < 1400; q++) { at(x.pts, x.len, q * gap + off + (ac ? gap / 2 : 0), o.position); o.scale.setScalar(AWG[x.w.awg].od * 0.36); o.updateMatrix(); this.dots.setMatrixAt(n, o.matrix); this.dots.setColorAt(n, col.set(ac ? '#ffd7d2' : '#e3f0ff')); n++; }
      }
    }
    this.dots.count = n; this.dots.instanceMatrix.needsUpdate = true; if (this.dots.instanceColor) this.dots.instanceColor.needsUpdate = true;
    if (upd && this.view === 'heat') for (const [id, v] of this.views) { const m = sim.models.get(id); if (!m) continue; const c = heat(m.temp, 20, 110); for (const b of v.body) { const mm = b as THREE.Mesh; mm.userData.orig ??= mm.material; if (!(mm.userData.heat instanceof THREE.MeshStandardMaterial)) mm.userData.heat = new THREE.MeshStandardMaterial({ roughness: 0.7 }); (mm.userData.heat as THREE.MeshStandardMaterial).color.copy(c); if (!((mm.userData.orig as THREE.MeshStandardMaterial).map)) mm.material = mm.userData.heat; } }
    else if (upd) this.restoreBodies();
  }
  private puff(id: string, v: PartView & { dev: Dev }, dead: boolean, dt: number) {
    let s = this.smoke.get(id);
    if (dead && !s) { const g = new THREE.BufferGeometry(), a = new Float32Array(42 * 3); for (let i = 0; i < 42; i++) a[i * 3 + 1] = Math.random() * 130; g.setAttribute('position', new THREE.BufferAttribute(a, 3)); s = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.42, map: soft(), transparent: true, opacity: 0.34, color: '#4a4d50', depthWrite: false })); this.root.add(s); this.smoke.set(id, s); }
    if (!s) return; s.visible = dead; const b = new THREE.Vector3(); v.group.getWorldPosition(b); s.position.set(b.x * 100, b.y * 100, b.z * 100 + (v.dev.zone === 'field' ? 0 : partFrontZ('', getPart(v.dev.part).size))); const p = s.geometry.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) { let y = p.getY(i) + dt * 46; if (y > 150) { y = 0; p.setX(i, (Math.random() - 0.5) * 12); p.setZ(i, (Math.random() - 0.5) * 12); } p.setY(i, y); p.setX(i, p.getX(i) + Math.sin(y * 0.05 + i) * dt * 9); } p.needsUpdate = true;
  }
  private placeLeads() { (['red', 'black'] as const).forEach((k, i) => { const t = this.probes[i], g = this.leads[k], p = t && this.mode === 'probe' ? this.termWorld(t) : null; g.visible = !!p; if (p) { g.position.set(...p.pos); g.rotation.set(-0.5, (i ? -1 : 1) * 0.4, 0); if (p.dev?.zone === 'field') g.rotation.x = -1.9; } }); }
}

/* ---------------------------------------------------------------- geometry helpers */
export function railGeo(len: number) { const s = new THREE.Shape(); ([[-17.5, 7.5], [-13.5, 7.5], [-13.5, 1], [13.5, 1], [13.5, 7.5], [17.5, 7.5], [17.5, 6.4], [14.6, 6.4], [14.6, 0], [-14.6, 0], [-14.6, 6.4], [-17.5, 6.4]] as const).forEach(([y, z], i) => (i ? s.lineTo(z, y) : s.moveTo(z, y))); const g = new THREE.ExtrudeGeometry(s, { depth: len, bevelEnabled: false }); g.applyMatrix4(new THREE.Matrix4().set(0, 0, 1, -len / 2, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1)); g.computeVertexNormals(); const ix = g.index; if (!ix) { const p = g.attributes.position; for (let i = 0; i < p.count; i += 3) for (const q of [0, 1, 2]) { const a = p.getComponent(i + 1, q); p.setComponent(i + 1, q, p.getComponent(i + 2, q)); p.setComponent(i + 2, q, a); } g.computeVertexNormals(); } return g; }
/** Rounds the corners of a polyline, then sweeps a circle along it. */
export function tube(pts: V[], r: number) {
  const P = pts.map(p => new THREE.Vector3(...p)).filter((p, i, a) => !i || p.distanceTo(a[i - 1]) > 0.5), path = new THREE.CurvePath<THREE.Vector3>(); let prev = P[0];
  for (let i = 1; i < P.length - 1; i++) { const a = P[i - 1], b = P[i], c = P[i + 1], R = Math.min(16, a.distanceTo(b) * 0.48, b.distanceTo(c) * 0.48), s = b.clone().add(a.clone().sub(b).setLength(R)), e = b.clone().add(c.clone().sub(b).setLength(R)); path.add(new THREE.LineCurve3(prev, s)); path.add(new THREE.QuadraticBezierCurve3(s, b, e)); prev = e; }
  path.add(new THREE.LineCurve3(prev, P.at(-1)!)); const smp: THREE.Vector3[] = []; for (const c of path.curves) { const n = c instanceof THREE.LineCurve3 ? 1 : 5; for (let k = 0; k < n; k++) smp.push(c.getPoint(k / n)); } smp.push(P.at(-1)!); const u = smp.filter((p, i) => !i || p.distanceTo(smp[i - 1]) > 0.2); return sweep(u, r);
}
function sweep(p: THREE.Vector3[], r: number, k = 7) {
  const pos: number[] = [], nor: number[] = [], uv: number[] = [], idx: number[] = [], T = p.map((_, i) => p[Math.min(p.length - 1, i + 1)].clone().sub(p[Math.max(0, i - 1)]).normalize()); let N = new THREE.Vector3(0, 0, 1); if (Math.abs(N.dot(T[0])) > 0.9) N.set(1, 0, 0); N.sub(T[0].clone().multiplyScalar(N.dot(T[0]))).normalize(); let L = 0;
  p.forEach((q, i) => { if (i) { L += q.distanceTo(p[i - 1]); N = N.clone().sub(T[i].clone().multiplyScalar(N.dot(T[i]))); if (N.lengthSq() < 1e-6) N.set(0.3, 0.8, 0.5).cross(T[i]); N.normalize(); } const B = T[i].clone().cross(N); for (let j = 0; j <= k; j++) { const a = (j / k) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), n = [N.x * c + B.x * s, N.y * c + B.y * s, N.z * c + B.z * s]; nor.push(...n); pos.push(q.x + n[0] * r, q.y + n[1] * r, q.z + n[2] * r); uv.push(j / k, L / 14); } if (i) for (let j = 0; j < k; j++) { const a = (i - 1) * (k + 1) + j, b = a + k + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); return g;
}
function at(p: V[], len: number, s: number, out: THREE.Vector3) { s = ((s % len) + len) % len; for (let i = 1; i < p.length; i++) { const a = p[i - 1], b = p[i], l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); if (s <= l || i === p.length - 1) { const k = l ? Math.min(1, s / l) : 0; out.set(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k); return; } s -= l; } }
const stripes = new Map<string, THREE.Texture>();
export function stripe(c: string) { let t = stripes.get(c); if (!t) { const v = document.createElement('canvas'); v.width = 64; v.height = 8; const x = v.getContext('2d')!; x.fillStyle = c === 'GN/YE' ? '#1f8a3b' : '#f1f1ed'; x.fillRect(0, 0, 64, 8); x.fillStyle = c === 'GN/YE' ? '#f0cf1c' : '#1d57c4'; x.fillRect(0, 0, 20, 8); t = new THREE.CanvasTexture(v); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; stripes.set(c, t); } return t; }
let softT: THREE.Texture | null = null;
function soft() { if (!softT) { const v = document.createElement('canvas'); v.width = v.height = 64; const x = v.getContext('2d')!, g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); softT = new THREE.CanvasTexture(v); } return softT; }

import * as THREE from 'three';
import type { Dev, Project } from '../types';
import { devPos, getPart } from '../catalog';
import { AWG, COLORS } from '../engine/wiredata';
import type { Sim } from '../engine/sim';
import { buildPart, doorHandle, MAT, type PartView } from '../scene/parts';
import { railGeo, stripe, tube } from '../scene/scene';
import { BENCH, DUCT_H, DUCT_W, frame, route, termPos, type Frame, type V } from '../scene/geometry';
import { LIGHTS, Surround } from '../rt/light';
import { joint } from './craft';
import { onPage, type Mark } from '../pad/steer';
import { asProject, blocked, discs, doorParts, entriesOf, entryX, plateParts, railOf, reach, zoneOf, type EntryId, type Work } from './work';

/** Where to stand. */
export type Spot = 'shelf' | 'plate' | 'door' | 'floor' | 'inside' | 'field';
/** What the eye is on. Plate, door and floor give the place in millimetres from the centre. */
export type Aim = { k: 'plate' | 'door' | 'floor'; x: number; y: number } | { k: 'hole' | 'rail' | 'duct'; id: number } | { k: 'dev'; id: string; act?: string } | { k: 'term' | 'wire' | 'shelf'; id: string } | null;
/** What is in the hand. */
export type Hand = null | { k: 'rail'; len: number } | { k: 'duct' | 'file' } | { k: 'part' | 'op'; id: string } | { k: 'punch'; dia: number } | { k: 'grip'; id: EntryId } | { k: 'wire'; awg: number; color: string; from: string | null };
export interface ShopEvents { use(a: Aim): void; /** True if this starts work that lasts as long as the button is held. */ hold(a: Aim): boolean; release(): void; aim(a: Aim, x: number, y: number): void }

/** Held things sit this much closer to the eye, and are that much smaller, so they never cut into what is behind them. */
const NEAR = 0.3;
const U = 0.01, OPEN = 1.95, EYE = 16.2, V3 = THREE.Vector3;
const M = (c: string, r = 0.7, m = 0, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, ...o });
const S = { paint: M('#b4babd', 0.55, 0.1), white: M('#eceeea', 0.62), duct: M('#b9bec2'), wall: M('#e3e2dc', 0.95), floor: M('#9a9c9b', 0.8), top: M('#44606e', 0.8), wood: M('#b08a5c', 0.7), peg: M('#d9d4c8', 0.9), leg: M('#3a4046', 0.6), burr: M('#e9e2cf', 0.25, 1), grip: M('#c5341a', 0.4), rubber: M('#17181a', 0.75), ghost: new THREE.MeshStandardMaterial({ color: '#7fd3ff', transparent: true, opacity: 0.55, roughness: 0.6 }) };
const label = (w: number, h: number, draw: (c: CanvasRenderingContext2D) => void, res = 6) => { const v = document.createElement('canvas'); v.width = w * res; v.height = h * res; const c = v.getContext('2d')!; c.scale(res, res); c.fillStyle = '#fbfaf5'; c.fillRect(0, 0, w, h); c.textBaseline = 'middle'; draw(c); const t = new THREE.CanvasTexture(v); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: 0.8 })); };
const ease = (k: number) => 1 - (1 - k) ** 3;

/** A room with a shelf, a bench and a box on a stand, seen from where you stand. One unit is 100 mm. */
export class Shop {
  readonly r: THREE.WebGLRenderer; readonly cam = new THREE.PerspectiveCamera(44, 1, 0.04, 120);
  private scene = new THREE.Scene(); private easel = new THREE.Group(); private boxP = new THREE.Group(); private plate = new THREE.Group(); private shell = new THREE.Group(); private doorG = new THREE.Group(); private outer = new THREE.Group(); private shelf = new THREE.Group();
  private parts = new Map<string, PartView & { dev: Dev; key: string; at: string }>(); private wires = new Map<string, { g: THREE.Group; key: string }>();
  private w!: Work; private pr!: Project; private f!: Frame; private shellKey = ''; private plateKey = ''; private hand: Hand = null; private ghost: THREE.Object3D | null = null; private ghostKey = ''; private held = new THREE.Group(); private lead: THREE.Mesh | null = null;
  private terms: string[] = []; private halo?: THREE.InstancedMesh; private pickT?: THREE.InstancedMesh; private termKey = '';
  private yaw = 0; private pitch = 0; private walk: { p0: THREE.Vector3; p1: THREE.Vector3; y0: number; y1: number; a0: number; a1: number; k: number; T: number } | null = null; private keys = new Set<string>(); private bob = 0;
  private ptr = new THREE.Vector2(9, 9); private px = { x: 0, y: 0 }; private ray = new THREE.Raycaster(); private down: { x: number; y: number; yaw: number; pitch: number; held: boolean; moved: boolean; id: number } | null = null; private pinch = new Map<number, { x: number; y: number }>(); private pinch0 = 0;
  private anims: { t: number; T: number; f: (k: number) => void; done?: () => void }[] = []; private ro: ResizeObserver; private angle = 0; private driver = this.makeDriver(); private punchSet = this.makePunch(); private centre = new THREE.Group(); private mark = new THREE.Group();
  aimAt: Aim = null; door = 0; spot: Spot = 'shelf';
  /** Where the driver is working, and how fast it turns. */
  work: { ref: string; rate: number } | { hole: { x: number; y: number }; face: 'door' | 'floor'; k: number } | null = null;

  constructor(readonly el: HTMLElement, private ev: ShopEvents) {
    this.r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.toneMapping = THREE.NeutralToneMapping; this.r.toneMappingExposure = 0.92; this.r.setPixelRatio(Math.min(2, devicePixelRatio));
    el.appendChild(this.r.domElement); this.r.domElement.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline-offset:-3px'; this.r.domElement.tabIndex = 0; this.r.domElement.setAttribute('aria-label', 'The workshop. Drag to look, W A S D to walk, scroll to lean in.');
    const a = new Surround(this.r).room(); this.scene.environment = a.soft; this.scene.environmentIntensity = 0.62 / a.mean; this.scene.background = new THREE.Color('#d6d6d1');
    this.scene.add(new THREE.HemisphereLight('#ffffff', '#d8d0c2', 0.55)); const key = new THREE.DirectionalLight('#fff6ea', 1.7); key.position.set(-4, 30, 14); key.target.position.set(2, 10, -4); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0005; key.shadow.normalBias = 0.02; Object.assign(key.shadow.camera, { left: -32, right: 30, top: 24, bottom: -20, near: 1, far: 60 }); this.scene.add(key, key.target);
    const fill = new THREE.DirectionalLight(LIGHTS.shop.color, 1.15); fill.position.set(-22, 15, 9); fill.target.position.set(4, 12, 0); this.scene.add(fill, fill.target); const back = new THREE.DirectionalLight('#eaf1ff', 0.7); back.position.set(20, 16, 12); back.target.position.set(-8, 11, -2); this.scene.add(back, back.target);
    this.easel.position.set(0, 13.5, -12.2); this.easel.rotation.x = -0.18; this.easel.scale.setScalar(U); this.boxP.position.set(24.5, 13.8, 0); this.boxP.rotation.y = -Math.PI / 2; this.boxP.scale.setScalar(U); this.shelf.position.set(-25.5, 10.4, -1); this.shelf.rotation.y = Math.PI / 2; this.shelf.scale.setScalar(U);
    this.scene.add(this.easel, this.boxP, this.shelf, this.cam); this.easel.add(this.plate); this.boxP.add(this.shell, this.doorG, this.outer); this.cam.add(this.held); this.room(); this.easel.add(this.driver); this.driver.visible = false; this.boxP.add(this.punchSet); this.punchSet.visible = false; this.shell.add(this.centre); this.scene.add(this.mark);
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(el); this.bind(); this.resize();
  }
  dispose() { this.ro.disconnect(); removeEventListener('keydown', this.onKey); removeEventListener('keyup', this.offKey); this.r.dispose(); this.r.domElement.remove(); }
  private resize() { const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1; this.r.setSize(w, h, false); this.cam.aspect = w / h; this.cam.fov = w < h ? 58 : 44; this.cam.updateProjectionMatrix(); this.grasp(); }
  /** Keeps whatever is in the hands in the lower corners of the view, whatever its shape. */
  private grasp() { const h = Math.tan((this.cam.fov * Math.PI) / 360) * 1.9, w = h * this.cam.aspect; for (const o of this.held.children) if (o.userData.side === 'r') o.position.set(w * 0.6, -h * 0.5, -1.9); else o.position.set(-w * 0.8, -h * 0.74, -1.9); this.held.scale.setScalar(NEAR); }

  /* ---------------------------------------------------------------- the room */
  private box(w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number, p: THREE.Object3D) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; p.add(o); return o; }
  private room() {
    const g = this.scene, b = (...a: [number, number, number, THREE.Material, number, number, number]) => this.box(...a, g);
    const fl = b(64, 0.2, 48, S.floor, 0, -0.1, 2); fl.castShadow = false; for (const [w, d, x, z] of [[64, 0.4, 0, -17.2], [64, 0.4, 0, 26]] as const) b(w, 28, d, S.wall, x, 14, z).castShadow = false; for (const x of [-29, 30]) b(0.4, 28, 48, S.wall, x, 14, 2).castShadow = false;
    // Bench along the wall you face first, with a pegboard and an easel that holds the plate at eye level.
    b(26, 0.4, 7.5, S.wood, 0, 9, -13.2); for (const x of [-12.4, 12.4]) for (const z of [-16.4, -10]) b(0.5, 9, 0.5, S.leg, x, 4.4, z); b(25, 0.3, 5.6, S.wood, 0, 2.4, -13.4); b(26, 9.5, 0.2, S.peg, 0, 16.5, -16.9); const mat = b(13, 0.06, 6, S.top, 0, 9.23, -12.9); mat.castShadow = false;
    const dots = new THREE.InstancedMesh(new THREE.CircleGeometry(0.05, 8), M('#6b665c'), 25 * 9), m = new THREE.Matrix4(); for (let i = 0; i < 225; i++) dots.setMatrixAt(i, m.makeTranslation(-12.5 + (i % 25) * 1.04, 12.4 + Math.floor(i / 25) * 1.02, -16.79)); g.add(dots);
    // Hand tools on the pegboard, for company.
    for (const [x, c] of [[-10.8, S.grip], [-10, MAT.blue], [-9.2, MAT.yellow]] as const) { const t = this.makeDriver(c as THREE.MeshStandardMaterial); t.scale.setScalar(U); t.rotation.x = Math.PI / 2; t.position.set(x, 17.5, -16.4); t.traverse(o => { o.castShadow = true; }); g.add(t); }
    b(0.5, 3.2, 0.12, MAT.steel, 9.4, 17.4, -16.6); b(2.4, 0.5, 0.12, MAT.steel, 10.35, 16.05, -16.6); const roll = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.22, 10, 28), MAT.black); roll.position.set(11, 18.9, -16.5); g.add(roll);
    // Spools of wire at the end of the bench.
    ['BK', 'RD', 'BU', 'WH', 'GN'].forEach((c, i) => { const s = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.7, 28), M(COLORS[c].hex, 0.5)); s.rotation.z = Math.PI / 2; s.position.set(9 + (i % 3) * 1.1, 9.86 + Math.floor(i / 3) * 0.01, -15.2 + Math.floor(i / 3) * 1.6); s.castShadow = true; g.add(s); });
    // Shelf on the left wall.
    b(3.6, 0.3, 34, S.wood, -26.6, 10.25, -1); b(3.6, 0.3, 34, S.wood, -26.6, 4, -1); for (const z of [-17, 15.6]) b(3.4, 10.2, 0.3, S.leg, -26.6, 5.1, z); b(0.15, 9, 34, S.peg, -28.6, 15, -1);
    for (const x of [-14, 0, 14]) { const l = b(8, 0.12, 1.6, new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff8ee', emissiveIntensity: 1.6 }), x, 27.4, -4); l.castShadow = false; }
  }
  private makeDriver(grip: THREE.Material = S.grip) { const g = new THREE.Group(), c = (r1: number, r2: number, h: number, z: number, m: THREE.Material) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r1, r2, h, 20), m); o.rotation.x = Math.PI / 2; o.position.z = z + h / 2; g.add(o); }; c(1.6, 1.6, 90, 4, MAT.steel); this.box(3.4, 0.8, 6, MAT.steel, 0, 0, 3, g); c(6, 5.2, 10, 92, MAT.black); c(9, 8, 46, 102, grip); c(9, 7, 16, 148, grip); c(5.5, 8, 8, 164, MAT.black); return g; }
  private makePunch() { const g = new THREE.Group(), c = (r: number, h: number, z: number, m: THREE.Material, s = 36) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, s), m); o.rotation.x = Math.PI / 2; o.position.z = z + h / 2; g.add(o); return o; }; c(18, 26, 2, MAT.steel); c(5, 74, -30, MAT.screw, 20); const n = c(11, 12, 34, MAT.dark, 6); n.name = 'nut'; const h = this.box(120, 10, 7, MAT.steel, 55, 0, 41, n); h.rotation.x = -Math.PI / 2; h.position.set(55, 0, 0); return g; }

  /* ---------------------------------------------------------------- what has been built */
  /** Brings the room into line with the work. Only what changed is rebuilt. */
  setWork(w: Work, fresh = false) {
    this.w = w; this.pr = asProject(w); this.f = frame(this.pr); const f = this.f;
    (w.plateIn ? this.boxP : this.easel).add(this.plate);
    const pk = JSON.stringify([w.target.enclosure.part, w.rails, w.ducts]); if (pk !== this.plateKey) { this.plateKey = pk; this.buildPlate(); }
    const sk = JSON.stringify([w.target.enclosure.part, w.holes, w.entries, w.plateIn, Object.values(w.ops).map(o => o.hole)]); if (sk !== this.shellKey) { this.shellKey = sk; this.buildShell(); }
    // Parts
    const seen = new Set<string>();
    for (const d of this.pr.devs) {
      seen.add(d.id); const p = getPart(d.part), key = `${d.part}|${d.desc}|${JSON.stringify(d.props)}`, c = devPos(this.pr, d), at = [c.x, c.y, c.z, c.zone, f.d, f.w].join(); let v = this.parts.get(d.id);
      if (v && v.key !== key) { v.group.removeFromParent(); this.parts.delete(d.id); v = undefined; }
      const isNew = !v; if (!v) { v = { ...buildPart(p, d), dev: d, key, at: '' }; this.parts.set(d.id, v); v.group.traverse(o => { o.userData.pick = { k: 'dev', id: d.id, act: o.userData.act }; }); }
      v.dev = d; if (v.at === at) continue; v.at = at;
      if (p.look === 'mains') { v.group.position.set(-f.w / 2 - 190, -f.h / 2 + 170, 40); this.outer.add(v.group); }
      else if (c.zone === 'door') { v.group.position.set(c.x + f.w / 2, c.y, 3); this.doorG.add(v.group); if (isNew && !fresh) this.play(0.45, k => { v!.group.position.z = 3 + (1 - ease(k)) * 60; }); }
      else if (c.zone === 'field') { v.group.position.set(f.bench[0] + c.x, f.bench[1], f.bench[2] - c.y); v.group.rotation.x = -Math.PI / 2; this.outer.add(v.group); }
      else { const z = (p.mount === 'din' ? 15 : 9) + c.z; v.group.position.set(c.x, c.y, z); this.plate.add(v.group); if (isNew && !fresh) this.snap(v.group, c.x, c.y, z, p.mount === 'din'); }
    }
    for (const [id, v] of this.parts) if (!seen.has(id)) { v.group.removeFromParent(); this.parts.delete(id); }
    for (const c of [...this.doorG.children]) if (c.userData.handle) c.removeFromParent();
    if (w.plateIn) for (const d of discs(this.pr)) { const v = this.parts.get(d.id); if (!v) continue; const h = doorHandle(d), o = h.group; o.userData.handle = true; o.traverse(q => { q.userData.pick = { k: 'dev', id: d.id, act: q.userData.act }; }); o.position.set(d.x + f.w / 2, d.y, 2); this.doorG.add(o); v.move = h.move; }
    // Wires
    const live = new Set<string>();
    for (const x of w.wires) {
      const n = this.pr.wires.find(q => q.id === x.id); if (!n) continue; live.add(x.id); const doorish = reach(this.pr, x) === 'door' || [x.a, x.b].some(t => zoneOf(this.pr, t) === 'door'), key = JSON.stringify([x, pk, w.plateIn, f.w, f.d, this.parts.get(x.a.split(':')[0])?.at, this.parts.get(x.b.split(':')[0])?.at, doorish ? +this.angle.toFixed(2) : 0]), old = this.wires.get(x.id);
      if (old?.key === key) continue; old?.g.removeFromParent(); old?.g.traverse(o => (o as THREE.Mesh).geometry?.dispose()); this.wires.set(x.id, { g: this.addWire(x, !old && !fresh), key });
    }
    for (const [id, v] of this.wires) if (!live.has(id)) { v.g.removeFromParent(); this.wires.delete(id); }
    this.buildTerms(); this.setHand(this.hand, true);
  }
  private addWire(x: Work['wires'][number], grow: boolean) {
    const g = new THREE.Group(), pts = route(this.pr, this.f, x, this.angle); (reach(this.pr, x) === 'plate' ? this.plate : this.boxP).add(g); if (pts.length < 2) return g;
    const r = AWG[x.awg].od / 2, striped = x.color.includes('/'), m = M(striped ? '#fff' : COLORS[x.color].hex, 0.45, 0, striped ? { map: stripe(x.color) } : {}), o = new THREE.Mesh(tube(pts, r), m); o.castShadow = o.receiveShadow = true; o.userData.pick = { k: 'wire', id: x.id }; g.add(o);
    // Copper that is bare outside the clamp can be seen, because that is how you find it on a real panel.
    for (const [ref, e] of [[x.a, x.ea], [x.b, x.eb]] as const) { const t = termPos(this.pr, this.f, ref, this.angle), j = joint(this.w.target, ref, x.awg), bare = e.strip - j.strip[1]; if (!t || j.lead || bare < 1) continue; const c = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.06, r * 1.06, bare + 2, 12), MAT.copper), d = new V3(...t.dir).normalize(); c.quaternion.setFromUnitVectors(new V3(0, 1, 0), d); c.position.set(...t.pos).addScaledVector(d, (bare + 2) / 2); g.add(c); }
    if (grow) { const n = o.geometry.index!.count; this.play(0.7, k => o.geometry.setDrawRange(0, Math.floor((n * ease(k)) / 3) * 3), () => o.geometry.setDrawRange(0, Infinity)); }
    return g;
  }
  private buildPlate() {
    for (const c of [...this.plate.children]) if (c.userData.plate) c.removeFromParent();
    const w = this.w, f = this.f, put = (o: THREE.Object3D, pick?: object) => { o.userData.plate = true; if (pick) o.traverse(q => { q.userData.pick = pick; }); this.plate.add(o); return o; };
    put(this.box(f.iw, f.ih, 3, S.white, 0, 0, 0, this.plate), { k: 'plate' }); for (const x of [-1, 1]) for (const y of [-1, 1]) { const s = new THREE.Mesh(new THREE.CylinderGeometry(5, 5, 3, 6), MAT.screw); s.rotation.x = Math.PI / 2; s.position.set(x * (f.iw / 2 - 12), y * (f.ih / 2 - 12), 3); if (w.plateIn) put(s); }
    const stud = new THREE.Mesh(new THREE.CylinderGeometry(4, 4, 14, 6), MAT.brass); stud.rotation.x = Math.PI / 2; stud.position.set(-f.iw / 2 + 50, -f.ih / 2 + 26, 8); put(stud);
    // Scribed centre lines, as laid out before drilling.
    for (const v of [true, false]) { const l = this.box(v ? 0.5 : f.iw - 6, v ? f.ih - 6 : 0.5, 0.2, M('#4d7fc4', 0.9), 0, 0, 1.6, this.plate); l.castShadow = false; put(l); }
    w.rails.forEach((r, i) => { const g = this.railMesh(r.len); g.position.set(0, r.y, 1.5); put(g, { k: 'rail', id: i }); });
    w.ducts.forEach((y, i) => { const g = this.ductMesh(f.iw - 2 * DUCT_W - 8); g.position.set(0, y, 0); put(g, { k: 'duct', id: i }); }); if (w.ducts.length) for (const e of [-1, 1]) { const g = this.ductMesh(f.ih - 10); g.rotation.z = Math.PI / 2; g.position.set(e * f.vx, 0, 0); put(g); }
  }
  private railMesh(len: number, m: THREE.Material = MAT.din) { const g = new THREE.Group(), o = new THREE.Mesh(railGeo(len), m); o.castShadow = o.receiveShadow = true; g.add(o); const n = Math.max(2, Math.round(len / 200) + 1); for (let i = 0; i < n; i++) { const s = new THREE.Mesh(new THREE.CylinderGeometry(4, 4, 2.4, 18), m === MAT.din ? MAT.screw : m); s.rotation.x = Math.PI / 2; s.position.set(-len / 2 + 14 + (i * (len - 28)) / (n - 1), 0, 2); g.add(s); } return g; }
  private ductMesh(len: number, m: THREE.Material = S.duct) { const g = new THREE.Group(); this.box(len, DUCT_W, 2, m, 0, 0, 3, g); const n = Math.floor((len - 9) / 10), fi = new THREE.InstancedMesh(new THREE.BoxGeometry(6.2, 1.6, DUCT_H), m, n * 2), q = new THREE.Matrix4(); for (let i = 0; i < n; i++) for (const e of [0, 1]) fi.setMatrixAt(i * 2 + e, q.makeTranslation(-len / 2 + 6 + i * 10, (e - 0.5) * DUCT_W, 3 + DUCT_H / 2)); fi.castShadow = fi.receiveShadow = true; g.add(fi); return g; }
  private sheet(w: number, h: number, t: number, holes: { x: number; y: number; r: number }[], m: THREE.Material) { const s = new THREE.Shape([new THREE.Vector2(-w / 2, -h / 2), new THREE.Vector2(w / 2, -h / 2), new THREE.Vector2(w / 2, h / 2), new THREE.Vector2(-w / 2, h / 2)]); for (const q of holes) { const p = new THREE.Path(); p.absarc(q.x, q.y, q.r, 0, Math.PI * 2, true); s.holes.push(p); } const g = new THREE.ExtrudeGeometry(s, { depth: t, bevelEnabled: false, curveSegments: 40 }); g.translate(0, 0, -t / 2); const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o; }
  private buildShell() {
    const f = this.f, w = this.w, g = this.shell, t = 2, { w: W, h: H, d: D } = f; g.clear(); for (const c of [...this.doorG.children]) if (c.userData.sheet) c.removeFromParent(); for (const c of [...this.outer.children]) if (c.userData.sheet) c.removeFromParent(); const b = (...a: [number, number, number, THREE.Material, number, number, number]) => this.box(...a, g);
    b(W, H, t, S.paint, 0, 0, -16); for (const e of [-1, 1]) b(t, H, D + 16, S.paint, (e * W) / 2, 0, D / 2 - 8); b(W, t, D + 16, S.paint, 0, H / 2, D / 2 - 8); for (const e of [-1, 1]) { b(12, H, 2, S.paint, e * (W / 2 - 6), 0, D - 2); b(W, 12, 2, S.paint, 0, e * (H / 2 - 6), D - 2); } for (const x of [-1, 1]) for (const y of [-1, 1]) if (!w.plateIn) { const s = new THREE.Mesh(new THREE.CylinderGeometry(3, 3, 22, 12), MAT.screw); s.rotation.x = Math.PI / 2; s.position.set(x * (f.iw / 2 - 12), y * (f.ih / 2 - 12), -5); g.add(s); }
    // Floor of the box: its local up points into the room below, so holes are laid out as seen from underneath.
    const fh = w.holes.filter(h => h.face === 'floor'), bot = this.sheet(W, D + 16, t, fh.map(h => ({ x: h.x, y: h.y + 67 - (D / 2 - 8), r: h.dia / 2 })), S.paint); bot.rotation.x = Math.PI / 2; bot.position.set(0, -H / 2, D / 2 - 8); bot.userData.pick = { k: 'floor' }; g.add(bot);
    for (const e of entriesOf(w.target)) if (!fh.some(h => Math.abs(h.x - entryX(w.target, e)) < 14)) { const r = new THREE.Mesh(new THREE.RingGeometry(10.6, 11.4, 40), new THREE.MeshBasicMaterial({ color: '#1f5fbf', side: THREE.DoubleSide })); r.rotation.x = Math.PI / 2; r.position.set(entryX(w.target, e), -H / 2 - t / 2 - 0.3, 67); g.add(r); }
    const spot = (h: Work['holes'][number], par: THREE.Object3D, p: V, rx: number) => { const c = new THREE.Mesh(new THREE.CircleGeometry(h.dia / 2 + 3, 32), new THREE.MeshBasicMaterial({ visible: false, side: THREE.DoubleSide })); c.rotation.x = rx; c.position.set(...p); c.userData = { pick: { k: 'hole', id: h.id }, sheet: true }; par.add(c); const e = new THREE.Mesh(new THREE.TorusGeometry(h.dia / 2, h.clean ? 0.35 : 0.9, 8, h.clean ? 48 : 22), h.clean ? MAT.steel : S.burr); e.rotation.x = rx; e.position.set(...p); e.userData.sheet = true; par.add(e); };
    for (const h of fh) spot(h, g, [h.x, -H / 2 - 1.2, 67 + h.y], Math.PI / 2);
    for (const e of Object.keys(w.entries) as EntryId[]) { const x = entryX(w.target, e), m = MAT.black, c = (r: number, len: number, y: number, s: number) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, s), m); o.position.set(x, y, 67); o.castShadow = true; g.add(o); }; c(13.5, 5, -H / 2 + 4, 6); c(13.5, 9, -H / 2 - 6, 6); c(12, 16, -H / 2 - 18, 24); const jacket = new THREE.Mesh(new THREE.CylinderGeometry(6, 6, 34 + w.entries[e]!.jacket, 20), M('#5b6167', 0.6)); jacket.position.set(x, -H / 2 - 34 + (34 + w.entries[e]!.jacket) / 2, 67); g.add(jacket); }
    // Door, with real holes
    const dh = w.holes.filter(h => h.face === 'door'), used = new Set(Object.values(w.ops).map(o => o.hole)), dr = this.sheet(W - 2, H - 2, t, dh.map(h => ({ x: h.x, y: h.y, r: h.dia / 2 })), S.paint); dr.position.set(W / 2, 0, 0); dr.userData = { pick: { k: 'door' }, sheet: true }; this.doorG.add(dr); for (const h of dh) if (!used.has(h.id)) spot(h, this.doorG, [h.x + W / 2, h.y, 1.2], 0);
    for (const y of [-H * 0.3, H * 0.3]) this.box(8, 40, 8, MAT.steel, 0, y, 1, this.doorG).userData.sheet = true; const la = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 8, 24), MAT.steel); la.rotation.x = Math.PI / 2; la.position.set(W - 24, 0, 5); la.userData = { pick: { k: 'door' }, sheet: true }; this.doorG.add(la); this.doorG.position.set(-W / 2, 0, D);
    this.centre = new THREE.Group(); this.centre.userData.sheet = true; for (const v of [true, false]) { const l = this.box(v ? 0.6 : W - 40, v ? H - 40 : 0.6, 0.2, M('#4d7fc4', 0.9), W / 2, 0, 1.3, this.centre); l.castShadow = false; } this.doorG.add(this.centre); this.centre.visible = !used.size;
    // Stand and field bench
    const fy = -1380, [bx, by, bz] = f.bench, o = (...a: [number, number, number, THREE.Material, number, number, number]) => { this.box(...a, this.outer).userData.sheet = true; }; for (const x of [-W / 2 + 60, W / 2 - 60]) o(41, H / 2 + 60 - fy, 41, MAT.din, x, (H / 2 + 60 + fy) / 2, -40); for (const y of [H / 2 - 60, -H / 2 + 60]) o(W + 60, 41, 20, MAT.din, 0, y, -30);
    o(BENCH.w, 24, BENCH.d, S.top, bx, by - 12, bz); for (const a of [-1, 1]) for (const c of [-1, 1]) o(45, by - 24 - fy, 45, S.leg, bx + a * (BENCH.w / 2 - 40), (by - 24 + fy) / 2, bz + c * (BENCH.d / 2 - 40));
  }
  /** Hooks over the top lip of the rail, swings down and clicks. */
  private snap(o: THREE.Object3D, x: number, y: number, z: number, din: boolean) { if (!din) { this.play(0.35, k => o.position.set(x, y, z + (1 - ease(k)) * 60)); return; } const px = 17.5, pz = z - 7; this.play(0.55, k => { const a = k < 0.45 ? 0.34 : 0.34 * (1 - Math.min(1, (k - 0.45) / 0.4) ** 2) - (k > 0.85 ? 0.014 * Math.sin(((k - 0.85) / 0.15) * Math.PI) : 0), back = k < 0.45 ? (1 - ease(k / 0.45)) * 90 : 0, c = Math.cos(a), s = Math.sin(a); o.rotation.x = a; o.position.set(x, y + px - (px * c - (z - pz) * -s) + 0, pz + (z - pz) * c - px * s * -1 * -1 + back); }, () => { o.rotation.x = 0; o.position.set(x, y, z); }); }
  play(T: number, f: (k: number) => void, done?: () => void) { if (matchMedia('(prefers-reduced-motion: reduce)').matches) { f(1); done?.(); return; } f(0); this.anims.push({ t: 0, T, f, done }); }

  /* ---------------------------------------------------------------- terminals */
  private buildTerms() {
    const list = ['ENC:PE', ...this.pr.devs.filter(d => d.part === 'mains' || d.zone !== 'field' || this.w.plateIn).flatMap(d => getPart(d.part).terms.map(t => `${d.id}:${t.id}`))], k = list.join() + this.w.plateIn;
    if (k !== this.termKey) { this.termKey = k; this.terms = list; for (const m of [this.halo, this.pickT]) { m?.removeFromParent(); m?.dispose(); } this.halo = new THREE.InstancedMesh(new THREE.TorusGeometry(2.5, 0.42, 8, 22), new THREE.MeshBasicMaterial({ color: '#fff', toneMapped: false, depthTest: false, transparent: true, opacity: 0.95 }), list.length); this.pickT = new THREE.InstancedMesh(new THREE.SphereGeometry(2.7, 8, 6), new THREE.MeshBasicMaterial({ visible: false }), list.length); for (const m of [this.halo, this.pickT]) { m.frustumCulled = false; m.matrixAutoUpdate = false; this.scene.add(m); } this.halo.renderOrder = 5; }
    this.placeTerms();
  }
  /** The group a terminal moves with, in the panel's own millimetres. */
  private home(ref: string) { const z = zoneOf(this.pr, ref); return z === 'panel' && !this.w.plateIn ? this.easel : this.boxP; }
  termWorld(ref: string) { const t = termPos(this.pr, this.f, ref, this.angle); if (!t) return null; const h = this.home(ref), z = zoneOf(this.pr, ref), n = z === 'field' ? new V3(0, 1, 0) : z === 'door' ? new V3(Math.sin(this.angle), 0, -Math.cos(this.angle)) : new V3(0, 0, 1); h.updateWorldMatrix(true, false); return { p: h.localToWorld(new V3(...t.pos)), n: n.transformDirection(h.matrixWorld) }; }
  private placeTerms() {
    if (!this.halo || !this.pickT) return; const o = new THREE.Object3D(), hand = this.hand, on = hand?.k === 'wire', white = new THREE.Color('#ffffff'), blue = new THREE.Color('#7fd3ff'), red = new THREE.Color('#ff4a1c'), aim = this.aimAt?.k === 'term' ? this.aimAt.id : '';
    this.terms.forEach((t, i) => { const q = this.termWorld(t); if (!q) return; o.position.copy(q.p); o.quaternion.setFromUnitVectors(new V3(0, 0, 1), q.n); o.scale.setScalar(U); o.updateMatrix(); this.pickT!.setMatrixAt(i, o.matrix); const from = on && hand.from === t, s = from ? 1.3 : t === aim ? 1.25 : on ? 0.75 : 0; o.scale.setScalar(U * s || 1e-6); o.updateMatrix(); this.halo!.setMatrixAt(i, o.matrix); this.halo!.setColorAt(i, from ? red : t === aim ? white : blue); });
    for (const m of [this.halo, this.pickT]) { m.instanceMatrix.needsUpdate = true; m.computeBoundingSphere(); } if (this.halo.instanceColor) this.halo.instanceColor.needsUpdate = true;
  }

  /* ---------------------------------------------------------------- the shelf */
  setShelf(ids: string[], note: (id: string) => string[], picked: string | null) {
    this.shelf.clear(); if (!ids.length) return; const boxes = getPart(ids[0]).model === 'enclosure', gap = boxes ? 120 : 70, ws = ids.map(i => Math.max(getPart(i).size[0], boxes ? 0 : 74)), W = ws.reduce((a, b) => a + b + gap, -gap); let x = -W / 2; this.shelfW = W; this.shelfH = Math.max(...ids.map(i => getPart(i).size[1]));
    ids.forEach((id, i) => {
      const p = getPart(id), g = new THREE.Group(), cx = x + ws[i] / 2; x += ws[i] + gap; this.shelf.add(g); g.position.set(cx, 0, 0);
      if (boxes) { const s = 1; this.box(p.size[0] * s, p.size[1] * s, p.size[2] * 0.6, S.paint, 0, (p.size[1] * s) / 2 + 2, -40, g); const l = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 6, 20), MAT.steel); l.rotation.x = Math.PI / 2; l.position.set(p.size[0] / 2 - 26, p.size[1] / 2, p.size[2] * 0.3 - 37); g.add(l); }
      else { const v = buildPart(p, { id: '', part: id, zone: 'panel', x: 0, y: 0, desc: '', props: {} }).group; v.position.set(0, p.size[1] / 2 + 14 + (p.mount === 'door' ? 14 : 0), p.mount === 'door' ? 30 : 0); g.add(v); if (p.mount === 'door') this.box(44, 70, 3, S.paint, 0, 35, 28, g); }
      const lines = note(id), card = label(Math.max(70, ws[i] * 0.9), 25, c => { c.fillStyle = '#101214'; c.textAlign = 'center'; lines.forEach((t, k) => { c.font = `${k ? 500 : 700} ${k ? 5 : 6}px Inter, Arial, sans-serif`; c.fillText(t, Math.max(70, ws[i] * 0.9) / 2, 5.5 + k * 7, Math.max(66, ws[i] * 0.86)); }); }, 9); card.position.set(0, -12, 106 - 60); card.rotation.x = -0.35; card.position.z = 100; g.add(card);
      if (picked === id) { const r = this.box(Math.max(74, ws[i]) + 20, 3, 150, new THREE.MeshStandardMaterial({ color: '#ff4a1c', emissive: '#ff4a1c', emissiveIntensity: 0.5 }), 0, -1, 10, g); r.castShadow = false; }
      g.traverse(o => { o.userData.pick = { k: 'shelf', id }; });
    });
    if (this.spot === 'shelf') this.go('shelf');
  }
  private shelfW = 600; private shelfH = 120;

  /* ---------------------------------------------------------------- the hand */
  setHand(h: Hand, keep = false) {
    this.hand = h; const key = JSON.stringify([h && { ...h, from: null }, keep ? this.plateKey : '', this.w.plateIn]); if (key !== this.ghostKey) {
      this.ghostKey = key; this.ghost?.removeFromParent(); this.ghost = null; this.held.clear(); const blue = (o: THREE.Object3D) => { o.traverse(q => { const m = q as THREE.Mesh; if (m.isMesh) { m.material = S.ghost; m.castShadow = false; } q.userData.pick = undefined; q.raycast = () => {}; }); return o; };
      if (h?.k === 'rail') this.ghost = blue(this.railMesh(h.len, S.ghost)); else if (h?.k === 'duct') this.ghost = blue(this.ductMesh(this.f.iw - 2 * DUCT_W - 8, S.ghost));
      else if (h?.k === 'part') { const d = this.w.target.devs.find(q => q.id === h.id)!; this.ghost = buildPart(getPart(d.part), d).group; this.ghost.traverse(q => { q.raycast = () => {}; q.castShadow = false; }); }
      else if (h?.k === 'punch') { const g = new THREE.Group(), r = h.dia / 2, ln = (a: number, b: number, c: number, d: number) => { const m = new THREE.Mesh(new THREE.BoxGeometry(Math.max(0.5, Math.abs(c - a)), Math.max(0.5, Math.abs(d - b)), 0.4), new THREE.MeshBasicMaterial({ color: '#e0301a' })); m.position.set((a + c) / 2, (b + d) / 2, 0); m.raycast = () => {}; g.add(m); }; ln(-r - 10, 0, r + 10, 0); ln(0, -r - 10, 0, r + 10); const c = new THREE.Mesh(new THREE.RingGeometry(r - 0.4, r + 0.4, 48), new THREE.MeshBasicMaterial({ color: '#e0301a', side: THREE.DoubleSide })); c.raycast = () => {}; g.add(c); this.ghost = g; }
      if (this.ghost) { this.ghost.visible = false; (h!.k === 'punch' ? this.boxP : this.easel).add(this.ghost); }
      const dr = h?.k === 'wire' || h?.k === 'op' || h?.k === 'grip' ? this.makeDriver() : null; if (dr) { dr.scale.setScalar(U * 0.62); dr.rotation.set(0.62, 0.5, 0); dr.userData.side = 'r'; this.held.add(dr); }
      if (h?.k === 'wire') { const c = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.028, 8, 40), M(h.color.includes('/') ? '#fff' : COLORS[h.color].hex, 0.45, 0, h.color.includes('/') ? { map: stripe(h.color) } : {})); c.rotation.set(0.9, 0.3, 0); c.userData.side = 'l'; this.held.add(c); }
      this.grasp();
    }
    if (this.lead && (h?.k !== 'wire' || !h.from)) { this.lead.removeFromParent(); this.lead.geometry.dispose(); this.lead = null; } this.placeTerms();
  }
  /** Marks a place on the door or under the floor before it is cut. */
  setMark(m: { face: 'door' | 'floor'; x: number; y: number; dia: number } | null) { this.mark.clear(); this.mark.removeFromParent(); if (!m) return; const c = new THREE.Mesh(new THREE.RingGeometry(m.dia / 2 - 0.5, m.dia / 2 + 0.5, 48), new THREE.MeshBasicMaterial({ color: '#e0301a', side: THREE.DoubleSide })), d = new THREE.Mesh(new THREE.CircleGeometry(1.4, 16), new THREE.MeshBasicMaterial({ color: '#111', side: THREE.DoubleSide })); for (const o of [c, d]) o.raycast = () => {}; this.mark.add(c, d); this.boxP.add(this.mark); if (m.face === 'door') { this.mark.position.set(m.x, m.y, this.f.d + 1.6); this.mark.rotation.x = 0; } else { this.mark.position.set(m.x, -this.f.h / 2 - 1.8, 67 + m.y); this.mark.rotation.x = Math.PI / 2; } }

  /* ---------------------------------------------------------------- moving about */
  private fit(w: number, h: number) { const t = Math.tan((this.cam.fov * Math.PI) / 360); return Math.max(h / 2 / t, w / 2 / (t * this.cam.aspect)) * U; }
  go(s: Spot, now = false) {
    this.spot = s; const f = this.f ?? { w: 400, h: 500, d: 229, iw: 330, ih: 430, bench: [833, -284, 180] as V }, wp = (g: THREE.Object3D, x: number, y: number, z: number) => { g.updateWorldMatrix(true, false); return g.localToWorld(new V3(x, y, z)); };
    this.door = s === 'inside' ? OPEN : s === 'field' ? OPEN : 0; let p: THREE.Vector3, t: THREE.Vector3;
    if (s === 'shelf') { const d = Math.max(4.2, this.fit(this.shelfW + 90, this.shelfH + 90) * 1.12); t = wp(this.shelf, 0, this.shelfH * 0.42, 0); p = t.clone().add(new V3(d, Math.min(2.4, d * 0.28), 0)); }
    else if (s === 'plate') { const d = this.fit(f.iw + 90, f.ih + 70) + 0.6, g = this.w?.plateIn ? this.boxP : this.easel; t = wp(g, 0, 0, 30); p = wp(g, 0, 20, 30 + d * 100); }
    else if (s === 'door') { const d = this.fit(f.w + 70, f.h + 60) + 0.4; t = wp(this.boxP, 0, 0, f.d); p = wp(this.boxP, 0, 20, f.d + d * 100); }
    else if (s === 'floor') { t = wp(this.boxP, 0, -f.h / 2, 80); p = wp(this.boxP, 0, -f.h / 2 - Math.max(300, this.fit(f.w * 0.8, 200) * 62), f.d + Math.max(240, this.fit(f.w * 0.9, 200) * 62)); }
    else if (s === 'inside') { const d = this.fit(f.w * 1.55, f.h + 40) + 0.4; t = wp(this.boxP, -f.w * 0.16, 0, 60); p = wp(this.boxP, -f.w * 0.1, 30, f.d + d * 88); }
    else { const d = this.fit(f.w + 1050, f.h + 200) * 0.82; t = wp(this.boxP, f.w * 0.62, -f.h * 0.32, 120); p = wp(this.boxP, f.w * 0.55, f.h * 0.35, 180 + d * 100); }
    this.moveTo(p, t, now);
  }
  /** Leans in on a screw, or on anything else by its place in the room. */
  leanTo(ref: string) { const q = this.termWorld(ref); if (!q) return; const z = zoneOf(this.pr, ref); if (z !== 'panel' || this.w.plateIn) this.door = OPEN; if (z === 'door' && this.angle < OPEN - 0.05) { const a = this.angle; this.angle = OPEN; const r = this.termWorld(ref)!; this.angle = a; q.p = r.p; q.n = r.n; } const d = this.cam.aspect < 1 ? 3 : 2.5; this.moveTo(q.p.clone().addScaledVector(q.n, d).add(new V3(0, z === 'field' ? 0.6 : 0.7, z === 'field' ? 0 : 0)).add(z === 'field' ? new V3(-1.6, 0, 0) : new V3()), q.p); }
  private moveTo(p: THREE.Vector3, t: THREE.Vector3, now = false) { const d = t.clone().sub(p).normalize(), a1 = Math.asin(d.y), y = Math.atan2(-d.x, -d.z), y1 = this.yaw + ((((y - this.yaw + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI; if (now || matchMedia('(prefers-reduced-motion: reduce)').matches) { this.cam.position.copy(p); this.yaw = y1; this.pitch = a1; this.walk = null; return; } this.walk = { p0: this.cam.position.clone(), p1: p, y0: this.yaw, y1, a0: this.pitch, a1, k: 0, T: Math.min(1.6, 0.45 + this.cam.position.distanceTo(p) * 0.05) }; }
  /** Leans along the line of sight. */
  lean(k: number) { this.walk = null; this.ray.setFromCamera(Math.abs(this.ptr.x) > 1 ? new THREE.Vector2(0, 0) : this.ptr, this.cam); const d = this.ray.ray.direction, h = this.ray.intersectObjects(this.scene.children, true).find(q => (q.object as THREE.Mesh).isMesh && !this.held.getObjectById(q.object.id)), far = h ? h.distance : 10, s = k > 0 ? Math.min(k * far * 0.5, Math.max(0, far - 1.1)) : k * Math.max(1.2, far * 0.5); this.cam.position.addScaledVector(d, s); const p = this.cam.position; p.set(Math.max(-27, Math.min(28, p.x)), Math.max(1.5, Math.min(25, p.y)), Math.max(-16, Math.min(24, p.z))); }
  private onKey = (e: KeyboardEvent) => { const t = e.target as HTMLElement; if (/INPUT|SELECT|TEXTAREA/.test(t.tagName) || e.ctrlKey || e.metaKey || e.altKey) return; const k = e.key.toLowerCase(); if ('wasd'.includes(k) || (t === this.r.domElement && e.key.startsWith('Arrow'))) { this.keys.add(k); this.walk = null; e.preventDefault(); } };
  private offKey = (e: KeyboardEvent) => { this.keys.delete(e.key.toLowerCase()); };

  /* ---------------------------------------------------------------- eyes and hands */
  private bind() {
    const c = this.r.domElement; addEventListener('keydown', this.onKey); addEventListener('keyup', this.offKey);
    c.addEventListener('wheel', e => { e.preventDefault(); this.setPtr(e); this.lean(e.deltaY < 0 ? 0.35 : -0.35); }, { passive: false });
    c.addEventListener('pointerdown', e => { if (e.button > 0 && e.button !== 2) return; c.focus({ preventScroll: true }); this.setPtr(e); this.pinch.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (this.pinch.size === 2) { const [a, b] = [...this.pinch.values()]; this.pinch0 = Math.hypot(a.x - b.x, a.y - b.y); if (this.down?.held) this.ev.release(); this.down = null; return; } this.walk = null; c.setPointerCapture(e.pointerId); this.look(); const held = e.button === 0 && this.ev.hold(this.aimAt); this.down = { x: e.clientX, y: e.clientY, yaw: this.yaw, pitch: this.pitch, held, moved: false, id: e.pointerId }; });
    c.addEventListener('pointermove', e => { this.setPtr(e); if (this.pinch.has(e.pointerId)) this.pinch.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (this.pinch.size === 2) { const [a, b] = [...this.pinch.values()], d = Math.hypot(a.x - b.x, a.y - b.y); this.lean((d - this.pinch0) / 160); this.pinch0 = d; return; } const q = this.down; if (!q || q.held) return; const dx = e.clientX - q.x, dy = e.clientY - q.y; if (!q.moved && Math.hypot(dx, dy) < 6) return; q.moved = true; const k = (this.cam.fov * Math.PI) / 180 / (this.el.clientHeight || 1); this.yaw = q.yaw + dx * k; this.pitch = Math.max(-1.35, Math.min(1.35, q.pitch + dy * k)); });
    const up = (e: PointerEvent) => { this.pinch.delete(e.pointerId); const q = this.down; this.down = null; if (!q) return; if (q.held) { this.ev.release(); return; } if (q.moved || e.type === 'pointercancel' || e.button > 0) return; this.setPtr(e); this.look(); this.ev.use(this.aimAt); if (e.pointerType === 'touch') this.ptr.set(9, 9); };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up); c.addEventListener('pointerleave', () => { if (!this.down) { this.ptr.set(9, 9); } }); c.addEventListener('contextmenu', e => e.preventDefault());
  }
  private setPtr(e: { clientX: number; clientY: number }) { const b = this.r.domElement.getBoundingClientRect(); this.px = { x: e.clientX - b.left, y: e.clientY - b.top }; this.ptr.set((this.px.x / b.width) * 2 - 1, -(this.px.y / b.height) * 2 + 1); }
  private on(g: THREE.Object3D, n: V, d: number): THREE.Vector3 | null { g.updateWorldMatrix(true, false); const P = new THREE.Plane().setFromNormalAndCoplanarPoint(new V3(...n).transformDirection(g.matrixWorld), g.localToWorld(new V3(...n).multiplyScalar(d))), q = this.ray.ray.intersectPlane(P, new V3()); return q && g.worldToLocal(q); }
  /** Works out what the pointer is on, given what is in the hand. */
  look() {
    const f = this.f, h = this.hand; let a: Aim = null; if (!f) return; if (Math.abs(this.ptr.x) <= 1 && Math.abs(this.ptr.y) <= 1) {
      this.cam.updateMatrixWorld(); this.ray.setFromCamera(this.ptr, this.cam);
      if (h?.k === 'rail' || h?.k === 'duct' || h?.k === 'part') { const q = this.on(this.w.plateIn ? this.boxP : this.easel, [0, 0, 1], h.k === 'part' ? 40 : 6); if (q && Math.abs(q.x) < f.iw / 2 + 30 && Math.abs(q.y) < f.ih / 2 + 30) a = { k: 'plate', x: q.x, y: q.y }; }
      else {
        const hits = this.ray.intersectObjects([this.shelf, this.plate, this.shell, this.doorG, this.outer, ...[...this.wires.values()].map(v => v.g), ...(this.pickT ? [this.pickT] : [])], true), near = hits.find(q => q.object !== this.pickT && (q.object as THREE.Mesh).isMesh), t = hits.find(q => q.object === this.pickT && q.distance < (near?.distance ?? 1e9) + 0.14);
        if (t && (h?.k === 'wire' || h?.k === undefined)) a = { k: 'term', id: this.terms[t.instanceId!] };
        const hole = hits.find(q => q.object.userData.pick?.k === 'hole' && q.distance < (near?.distance ?? 1e9) + 0.3), g = near && ((near.object.userData.pick ?? null) as { k: string; id?: any; act?: string } | null);
        if (!a && hole && h?.k !== 'punch') a = hole.object.userData.pick; else if (!a && g) { if (g.k === 'plate') { const q = (this.w.plateIn ? this.boxP : this.easel).worldToLocal(near!.point.clone()); a = { k: 'plate', x: q.x, y: q.y }; } else if (g.k === 'door') { const q = this.doorG.worldToLocal(near!.point.clone()); a = { k: 'door', x: q.x - f.w / 2, y: q.y }; } else if (g.k === 'floor') { const q = this.boxP.worldToLocal(near!.point.clone()); a = { k: 'floor', x: q.x, y: q.z - 67 }; } else a = g as Aim; }
      }
    }
    const was = JSON.stringify(this.aimAt?.k === 'term' ? this.aimAt : null); this.aimAt = a; if (was !== JSON.stringify(a?.k === 'term' ? a : null)) this.placeTerms(); this.ev.aim(a, this.px.x, this.px.y);
    const o = this.ghost; if (o) {
      o.visible = false; if (h?.k === 'rail' && a?.k === 'plate') { o.visible = true; o.position.set(0, a.y, 1.5); } else if (h?.k === 'duct' && a?.k === 'plate') { o.visible = true; o.position.set(0, a.y, 0); }
      else if (h?.k === 'punch' && (a?.k === 'door' || a?.k === 'floor')) { o.visible = true; if (a.k === 'door') { o.position.set(a.x, a.y, f.d + 1.6); o.rotation.x = 0; } else { o.position.set(a.x, -f.h / 2 - 1.8, 67 + a.y); o.rotation.x = Math.PI / 2; } }
      else if (h?.k === 'part' && a?.k === 'plate') { const d = this.w.target.devs.find(q => q.id === h.id)!, p = getPart(d.part), s = this.settle(d, a.x, a.y); o.visible = true; if (s.parent) { const q = devPos({ ...this.pr, devs: [...this.pr.devs, { ...d, parent: s.parent, slot: s.slot }] }, { ...d, parent: s.parent, slot: s.slot }); o.position.set(q.x, q.y, 15 + q.z + 14); } else o.position.set(s.x, s.y, (p.mount === 'din' ? 15 : 9) + 14); (this.w.plateIn ? this.boxP : this.easel).add(o); }
      this.r.domElement.style.cursor = o.visible ? 'crosshair' : 'grab';
    } else this.r.domElement.style.cursor = !a ? 'grab' : a.k === 'dev' && !a.act ? 'grab' : a.k === 'plate' || a.k === 'door' || a.k === 'floor' ? 'grab' : 'pointer';
  }
  /** Where a part would land: DIN parts drop to the nearest rail, modules slide on to their controller. */
  settle(d: Dev, x: number, y: number): { x: number; y: number; parent?: string; slot?: number } {
    const p = getPart(d.part); if (d.parent) { const used = new Set(Object.values(this.w.at).filter(q => q.parent === d.parent).map(q => q.slot)); let s = Math.min(...this.w.target.devs.filter(q => q.parent === d.parent).map(q => q.slot!)); while (used.has(s)) s++; return { x: 0, y: 0, parent: d.parent, slot: s }; }
    if (p.mount !== 'din' || !this.w.rails.length) return { x, y }; return { x, y: this.w.rails[railOf(this.w.rails.map(r => r.y), y)].y };
  }
  can(id: string, x: number, y: number) { return blocked(this.w, id, x, y); }

  /** Walks forward and sideways, by shares of a full stride. */
  stroll(f: number, s: number, dt: number) { const v = 13 * dt, p = this.cam.position; this.walk = null; p.x += (-Math.sin(this.yaw) * f + Math.cos(this.yaw) * s) * v; p.z += (-Math.cos(this.yaw) * f - Math.sin(this.yaw) * s) * v; this.bob += dt * 9 * Math.min(1, Math.hypot(f, s)); const q = Math.min(1, dt * 7); p.y += (EYE + Math.sin(this.bob) * 0.12 - p.y) * q; p.x += (Math.max(-21, Math.min(19, p.x)) - p.x) * q; p.z += (Math.max(-7.5, Math.min(20, p.z)) - p.z) * q; }

  /* what a game controller needs: turning the head, and what there is to aim at */
  get canvas() { return this.r.domElement; }
  turn(x: number, y: number) { this.walk = null; this.yaw -= x; this.pitch = Math.max(-1.35, Math.min(1.35, this.pitch - y)); }
  /** Looks at a place on the page, as if a finger were there. */
  point(x: number, y: number) { this.setPtr({ clientX: x, clientY: y }); }
  /** Small things worth helping the aim towards. Nothing while laying out rails, parts or holes: finding the right place is the exercise. */
  spots(): Mark[] {
    const h = this.hand; if (!this.f || h?.k === 'rail' || h?.k === 'duct' || h?.k === 'part' || h?.k === 'punch') return []; this.cam.updateMatrixWorld(); const b = this.r.domElement.getBoundingClientRect(), out: Mark[] = [], q = new V3(), add = (p: THREE.Vector3, id: string) => { const m = onPage(p, this.cam, b, id); if (m) out.push(m); };
    if (this.w.step === 'choose') { for (const o of this.shelf.children) if (o.userData.pick?.k === 'shelf') add(new THREE.Box3().setFromObject(o).getCenter(q), `shelf ${o.userData.pick.id}`); return out; }
    if (this.pickT) for (const t of this.terms) { const p = this.termWorld(t); if (p) add(q.copy(p.p), t); }
    this.boxP.traverse(o => { if (o.userData.pick?.k === 'hole') add(o.getWorldPosition(q), `hole ${o.userData.pick.id}`); }); if (!this.pickT || h?.k !== 'wire') for (const [id, v] of this.parts) if (v.group.parent) add(new THREE.Box3().setFromObject(v.group).getCenter(q), id);
    return out;
  }

  /* ---------------------------------------------------------------- each frame */
  frame(dt: number, sim: Sim | null) {
    const c = this.cam, w = this.walk; for (const a of [...this.anims]) { a.t += dt; const k = Math.min(1, a.t / a.T); a.f(k); if (k >= 1) { this.anims.splice(this.anims.indexOf(a), 1); a.done?.(); } }
    if (w) { w.k = Math.min(1, w.k + dt / w.T); const e = w.k * w.k * (3 - 2 * w.k); c.position.lerpVectors(w.p0, w.p1, e); if (w.T > 0.9) c.position.y += Math.sin(w.k * Math.PI * w.T * 3.4) * 0.07 * Math.sin(w.k * Math.PI); this.yaw = w.y0 + (w.y1 - w.y0) * e; this.pitch = w.a0 + (w.a1 - w.a0) * e; if (w.k >= 1) this.walk = null; }
    const K = this.keys; if (K.size) this.stroll(+(K.has('w') || K.has('arrowup')) - +(K.has('s') || K.has('arrowdown')), +(K.has('d') || K.has('arrowright')) - +(K.has('a') || K.has('arrowleft')), dt);
    c.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    if (Math.abs(this.angle - this.door) > 1e-3) { const s = dt * 3; this.angle += Math.max(-s, Math.min(s, this.door - this.angle)); this.doorG.rotation.y = -this.angle; if (this.w?.wires.some(x => [x.a, x.b].some(t => zoneOf(this.pr, t) === 'door'))) this.setWork(this.w, true); else this.placeTerms(); } else this.doorG.rotation.y = -this.angle;
    if (!this.down || this.down.held) { if (!this.down?.held) this.look(); }
    this.tools(dt); if (sim) this.live(sim, dt); this.r.render(this.scene, c);
  }
  private tools(dt: number) {
    const k = this.work, d = this.driver, p = this.punchSet; d.visible = false; p.visible = false; this.held.visible = !k; const h = this.hand;
    if (k && 'ref' in k) { const q = this.termWorld(k.ref); if (q) { this.scene.attach(d); d.scale.setScalar(U); d.position.copy(q.p); d.quaternion.setFromUnitVectors(new V3(0, 0, 1), q.n); d.rotateZ((this.spin -= dt * k.rate)); d.visible = true; } }
    else if (k) { p.visible = true; if (k.face === 'door') { p.position.set(k.hole.x, k.hole.y, this.f.d + 1); p.rotation.set(0, 0, 0); } else { p.position.set(k.hole.x, -this.f.h / 2 - 1, 67 + k.hole.y); p.rotation.set(Math.PI / 2, 0, 0); } const n = p.getObjectByName('nut')!; n.rotation.y = -k.k * 14; p.position.addScaledVector(k.face === 'door' ? new V3(0, 0, 1) : new V3(0, -1, 0), (1 - Math.min(1, k.k * 3)) * 40); }
    if (h?.k === 'wire' && h.from) { const q = this.termWorld(h.from), t = termPos(this.pr, this.f, h.from, this.angle); if (q && t) { const a = q.p, out = new V3(...t.dir).transformDirection(this.home(h.from).matrixWorld), hh = Math.tan((this.cam.fov * Math.PI) / 360) * 1.9, e = this.cam.localToWorld(new V3(-hh * this.cam.aspect * 0.78, -hh * 0.62, -1.9).multiplyScalar(0.55)), c = new THREE.CubicBezierCurve3(a, a.clone().addScaledVector(out, 0.5).addScaledVector(q.n, 0.25), e.clone().add(new V3(0, -0.5, 0)), e), g = new THREE.TubeGeometry(c, 26, (AWG[h.awg].od / 2) * U, 7); if (!this.lead) { this.lead = new THREE.Mesh(g, M(h.color.includes('/') ? '#fff' : COLORS[h.color].hex, 0.45, 0, h.color.includes('/') ? { map: stripe(h.color) } : {})); this.lead.raycast = () => {}; this.scene.add(this.lead); } else { this.lead.geometry.dispose(); this.lead.geometry = g; } } }
  }
  private spin = 0;
  private live(sim: Sim, dt: number) {
    for (const [id, v] of this.parts) { const m = sim.models.get(id); if (!m) continue; const st: Record<string, any> = { ...m.state, dead: !!m.dead }; if (v.dev.part.startsWith('heater')) st.heat = Math.max(0, Math.min(1, (m.temp - 60) / 350)); if (getPart(v.dev.part).model === 'safety') st.pwr = st.ch1 || st.ch2 || sim.volts(`${id}:A1`, `${id}:A2`).dc > 18; for (const l of v.leds) { const q = st[l.key]; l.mat.emissiveIntensity = (typeof q === 'number' ? Math.max(0, Math.min(1, q)) : q ? 1 : 0) * l.gain * 0.5; } v.move?.(st, dt); }
  }
  /** Lamps go dark when the power is off. */
  dim() { for (const v of this.parts.values()) for (const l of v.leds) l.mat.emissiveIntensity = 0; }
  flash(ids: string[]) { for (const id of ids) { const v = this.parts.get(id.split(':')[0]); if (!v) continue; const b = new THREE.BoxHelper(v.group, '#ff4a1c'); (b.material as THREE.LineBasicMaterial).depthTest = false; b.raycast = () => {}; this.scene.add(b); this.play(1.6, k => { b.visible = Math.floor(k * 8) % 2 === 0 || k > 0.8; b.update(); }, () => b.removeFromParent()); } }
  snapshot() { this.r.render(this.scene, this.cam); return this.r.domElement.toDataURL('image/png'); }
  get parked() { return !this.walk && !this.anims.length && Math.abs(this.angle - this.door) < 1e-3; }
  /** Screen place of a point given in panel millimetres: used by the walk-through tests and by hints. */
  toScreen(at: { ref: string } | { plate: [number, number] } | { door: [number, number] } | { floor: [number, number] } | { shelf: number }) {
    let p: THREE.Vector3; if ('ref' in at) { const q = this.termWorld(at.ref); if (!q) return null; p = q.p; } else if ('plate' in at) { const g = this.w.plateIn ? this.boxP : this.easel; g.updateWorldMatrix(true, false); p = g.localToWorld(new V3(at.plate[0], at.plate[1], this.hand?.k === 'part' ? 40 : 6)); } else if ('door' in at) p = this.doorG.localToWorld(new V3(at.door[0] + this.f.w / 2, at.door[1], 1)); else if ('floor' in at) p = this.boxP.localToWorld(new V3(at.floor[0], -this.f.h / 2, 67 + at.floor[1])); else { const g = this.shelf.children[at.shelf]; g.updateWorldMatrix(true, false); p = g.localToWorld(new V3(0, 40, 20)); }
    this.cam.updateMatrixWorld(); const v = p.project(this.cam), b = this.r.domElement.getBoundingClientRect(); return { x: b.left + ((v.x + 1) / 2) * b.width, y: b.top + ((1 - v.y) / 2) * b.height, seen: v.z < 1 && Math.abs(v.x) < 1 && Math.abs(v.y) < 1 };
  }
}
export { doorParts, plateParts };

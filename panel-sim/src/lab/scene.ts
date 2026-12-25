import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { OVERLAY } from '../rt/gather';
import { LIGHTS, Surround, type LightKey } from '../rt/light';
import { Tracer, type Rig } from '../rt/tracer';
import type { LabDev, LabProject } from './types';
import { eq } from './catalog';
import { Calendar, nextStep, type Result, type Seg, type Trace, type Walk, type Mark } from './flow';
import { distances, doorPos, foot, front, hangs, keep, over, turn, type Floor, type Rect } from './floor';
import { buildLook, person, textTex, type Lamp } from './looks';
import { onPage, steer, type Mark as Place, type Stage, type Steer } from '../pad/steer';
import { hung, lightOf, luxColor, MAP_Z, where, type Lux } from '../lux/bench';
import { candela, type Photo } from '../lux/ies';

export type LabView = 'real' | 'use' | 'paths' | 'space' | 'lux';
export interface LabEvents { onSelect(id: string | null): void; onMove(id: string, x: number, y: number): void; onHover(h: { id: string; x: number; y: number } | null): void }
interface View { g: THREE.Group; d: LabDev; lamp?: Lamp; tag: THREE.Sprite; pad?: THREE.Mesh; segs: Seg[]; k: number }
const ramp = (x: number) => new THREE.Color('#cfe2f7').lerp(new THREE.Color('#0d3f7d'), Math.max(0, Math.min(1, x)));

/** The lab floor. One scene unit is one metre; x runs along the back wall and z comes toward the viewer. */
export class LabScene implements Stage {
  readonly r: THREE.WebGLRenderer; readonly cam: THREE.PerspectiveCamera; readonly ctl: OrbitControls; view: LabView = 'real';
  private scene = new THREE.Scene(); private room = new THREE.Group(); private eqG = new THREE.Group(); private over = new THREE.Group(); private live = new THREE.Group();
  private lab!: LabProject; private views = new Map<string, View>(); private walls: { o: THREE.Object3D; nx: number; nz: number; x: number; z: number }[] = [];
  private sel: string | null = null; private hi = new Set<string>(); private box = new THREE.BoxHelper(new THREE.Object3D(), '#ff4a1c'); private key: THREE.DirectionalLight; private fill: THREE.DirectionalLight; private night = 0;
  private ray = new THREE.Raycaster(); private ptr = new THREE.Vector2(9, 9); private px = { x: 0, y: 0 }; private ro: ResizeObserver; private hover: string | null = null;
  private drag: { d: LabDev; off: THREE.Vector3; moved: boolean; from: [number, number]; sx: number; sy: number } | null = null; private down: { x: number; y: number } | null = null;
  private fly: { p: THREE.Vector3; t: THREE.Vector3; p0: THREE.Vector3; t0: THREE.Vector3; k: number } | null = null;
  private trace?: Trace; private cal = new Calendar(8, 5); private folk: { g: THREE.Group; cart: THREE.Group; w: Walk[]; paths: Map<string, [number, number][]> }[] = []; private marks: { p: number; m: Mark[] }[] = []; private crates: THREE.InstancedMesh; private floor?: Floor; private at = new Map<string, [number, number]>(); private use = new Map<string, number>(); private dark = false;
  constructor(readonly el: HTMLElement, private ev: LabEvents) {
    this.r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); this.r.shadowMap.enabled = true; this.r.shadowMap.type = THREE.PCFShadowMap; this.r.toneMapping = THREE.NeutralToneMapping; this.r.toneMappingExposure = 0.92; this.r.setPixelRatio(Math.min(2, devicePixelRatio)); el.appendChild(this.r.domElement); this.r.domElement.style.cssText = 'display:block;width:100%;height:100%;touch-action:none';
    this.cam = new THREE.PerspectiveCamera(36, 1, 0.1, 200); this.ctl = new OrbitControls(this.cam, this.r.domElement); Object.assign(this.ctl, { enableDamping: true, dampingFactor: 0.12, minDistance: 1.5, maxDistance: 60, maxPolarAngle: 1.5, zoomToCursor: true });
    this.sur = new Surround(this.r); this.tracer = new Tracer(this.r, this.scene, this.cam, () => this.rig && (this.light === 'lamps' ? this.rig : { ...this.rig, power: this.key.intensity, gain: this.scene.environmentIntensity }));
    this.key = new THREE.DirectionalLight('#fff7ec', 1.9); this.key.castShadow = true; this.key.shadow.mapSize.set(2048, 2048); this.key.shadow.bias = -0.0005; this.key.shadow.normalBias = 0.03; this.fill = new THREE.DirectionalLight('#dfe9ff', 0.5); this.scene.add(this.key, this.key.target, this.fill, this.room, this.eqG, this.over, this.live);
    this.crates = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: 0.65 }), 700); this.crates.count = 0; this.crates.castShadow = true; this.crates.frustumCulled = false; this.crates.setColorAt(0, new THREE.Color('#fff')); this.live.add(this.crates);
    this.box.visible = false; this.box.layers.enable(OVERLAY); this.scene.add(this.box); this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(el); this.bind(); this.setTheme(false);
  }
  /** `quiet` swaps the cool workshop surround for the sand and dusk of Quiet mode. */
  setTheme(dark: boolean, quiet = false) { this.dark = dark; this.scene.background = new THREE.Color(quiet ? (dark ? '#1b2036' : '#c9c0b4') : dark ? '#1a1e22' : '#cdd3d8').multiplyScalar(this.light === 'dark' ? 0.05 : 1); this.themed = [dark, quiet]; if (this.lab) this.setLab(this.lab); }
  private sur: Surround; private rig: Rig | null = null; private light: LightKey = 'shop'; private themed: [boolean, boolean] = [false, false]; private lit = { key: 1.9, env: 0.55 };
  /** Follows light rays once the view is still. */
  readonly tracer: Tracer; rays = false; private lastT = NaN;
  setLight(l: LightKey) { if (l !== this.light) { this.light = l; this.setTheme(...this.themed); } }
  private lux: Lux | null = null; private ups = new THREE.Group(); private ceil?: THREE.Mesh;
  setLux(x: Lux) { this.lux = x; if (this.light === 'lamps' && this.lab) this.mood(); this.drawOver(); }
  /** The lamps as they hang, each giving off its measured light. The picture is exposed so white paper under 500 lux looks white. */
  private hang() {
    const q = lightOf(this.lab), mats = new Map<string, THREE.MeshStandardMaterial>(), tin = new THREE.MeshStandardMaterial({ color: '#dfe3e4', roughness: 0.5 }), warm = new THREE.Color('#fff6ea'), real = this.light === 'lamps'; this.ups = new THREE.Group(); this.ups.userData.lamps = true;
    for (const l of hung(this.lab, q)) {
      const [across, along] = l.p.open.map(v => Math.max(0.04, v)), k = `${l.lamp}|${l.turn % 360}`, a = (l.turn * Math.PI) / 180; let m = mats.get(k); if (!m) { m = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.5, emissive: warm.clone().multiplyScalar(1 / (0.2126 * warm.r + 0.7152 * warm.g + 0.0722 * warm.b)), emissiveIntensity: real ? ((l.p.lumens * q.keep) / (across * along)) / 500 : 0.9 }); if (real) m.userData.beam = { table: beamOf(l.p), cs: Math.cos(a), sn: Math.sin(a) }; mats.set(k, m); }
      const g = new THREE.Group(), put = (o: THREE.Mesh) => { o.userData.shell = !l.dev; g.add(o); return o; }, face = put(new THREE.Mesh(new THREE.PlaneGeometry(along, across), m)), top = Math.min(0.05, this.lab.room.h - l.z - 0.004); face.rotation.x = Math.PI / 2; if (top > 0.003) put(new THREE.Mesh(new THREE.BoxGeometry(along + 0.015, top, across + 0.015), tin)).position.y = top / 2 + 0.002;
      g.position.set(this.X(l.x), l.z, this.Z(l.y)); g.rotation.y = -a; if (l.dev) { const d = this.lab.devs.find(v => v.id === l.dev)!, s = q.lamps.find(v => v.id === l.id)!, dp = eq(d).size[1], back = -dp / 2 + 0.03 - s.y; for (const x of [-1, 1]) { const px = x * Math.max(0.1, along / 2 - 0.12), post = put(new THREE.Mesh(new THREE.BoxGeometry(0.03, l.z - 0.86, 0.03), tin)), arm = put(new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.025, Math.abs(back)), tin)); post.position.set(px, -(l.z - 0.86) / 2 + 0.03, back); arm.position.set(px, 0.045, back / 2); post.castShadow = arm.castShadow = true; } g.traverse(o => { o.userData.dev = l.dev; }); this.room.add(g); } else this.ups.add(g);
    } this.room.add(this.ups);
  }
  private mood() {
    const l = LIGHTS[this.light], a = this.light === 'day' ? this.sur.sky() : this.sur.room(), shop = this.light === 'shop', real = this.light === 'lamps', bright = real && this.lux ? (this.lux.map.v.reduce((s, v) => s + v, 0) / this.lux.map.v.length) * lightOf(this.lab).keep / 500 : 1, R = Math.max(this.lab.room.w, this.lab.room.d); this.scene.environment = a.soft; this.scene.userData.shut = real; this.lit = real ? { key: 1.5 * Math.min(3, bright), env: 0.5 * Math.min(3, bright) } : { key: shop ? 1.9 : l.power, env: (shop ? 0.55 : l.env) / a.mean }; this.key.color.set(l.color); this.fill.intensity = shop ? 0.5 : l.fill;
    if (shop) this.key.position.set(-R * 0.35, R * 0.9 + 4, R * 0.55); else this.key.position.set(...l.dir).setLength(R * 1.2 + 4); this.rig = { dir: this.key.position.clone(), color: this.key.color, power: real ? 0 : this.lit.key, size: l.size, env: a.cube, chart: a.chart, gain: real ? 0 : this.lit.env, glow: l.glow > 1 ? l.glow * 0.25 : 1 }; /* a lit window or bench lamp is far bigger than a pilot light */ this.tracer.dirty();
  }
  private resize() { const w = this.el.clientWidth || 1, h = this.el.clientHeight || 1; this.r.setSize(w, h, false); this.cam.aspect = w / h; this.cam.fov = w / h < 0.9 ? 48 : 36; this.cam.updateProjectionMatrix(); }
  dispose() { this.ro.disconnect(); this.tracer.dispose(); this.ctl.dispose(); this.r.dispose(); this.r.domElement.remove(); }
  private X = (x: number) => x - this.lab.room.w / 2; private Z = (y: number) => y - this.lab.room.d / 2;

  /* ------------------------------------------------------------------ build */
  setLab(lab: LabProject, fresh = false) {
    const was = this.lab?.room, now = lab.room, grew = !!was && (was.w !== now.w || was.d !== now.d || was.h !== now.h); this.lab = lab; const R = Math.max(now.w, now.d, now.h); this.ctl.maxDistance = Math.max(60, R * 3.2); this.cam.far = Math.max(200, R * 8); this.cam.updateProjectionMatrix(); this.buildRoom(); this.eqG.clear(); this.views.clear(); this.floor = undefined;
    for (const d of lab.devs) { const p = eq(d), { g, lamp } = buildLook(p); g.position.set(this.X(d.x), 0, this.Z(d.y)); g.rotation.y = (-d.rot * Math.PI) / 180; g.traverse(o => { o.userData.dev = d.id; }); const tag = new THREE.Sprite(new THREE.SpriteMaterial({ map: textTex(d.id, 2.2, '#ffffff', '#15191d'), depthTest: false, toneMapped: false, transparent: true, opacity: 0.92 })); tag.position.set(0, (p.up ?? 0) + p.size[2] + (lamp && p.up === undefined ? 0.62 : 0.28), 0); tag.userData.y = tag.position.y; tag.renderOrder = 4; tag.layers.enable(OVERLAY); tag.userData.dev = d.id; g.add(tag); this.eqG.add(g); this.views.set(d.id, { g, d, lamp, tag, segs: [], k: 0 }); }
    if (fresh) this.preset('iso', true); else if (grew) this.preset('iso'); this.near = 0; this.drawOver(); this.select(this.sel);
  }
  private buildRoom() {
    const { w, d, h, doors } = this.lab.room, g = this.room; g.clear(); this.walls = []; const L = this.dark;
    const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; x.fillStyle = L ? '#3a4046' : '#c9cdcf'; x.fillRect(0, 0, 256, 256); x.strokeStyle = L ? '#30353a' : '#bcc1c4'; x.lineWidth = 2; for (let i = 0; i <= 256; i += 128) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 256); x.moveTo(0, i); x.lineTo(256, i); x.stroke(); } x.strokeStyle = L ? '#4b5259' : '#aab0b4'; x.lineWidth = 3; x.strokeRect(0, 0, 256, 256); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(w, d); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ map: t, roughness: 0.55 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl); const slab = new THREE.Mesh(new THREE.BoxGeometry(w + 0.3, 0.2, d + 0.3), new THREE.MeshStandardMaterial({ color: L ? '#2a2f34' : '#9aa1a6', roughness: 0.9 })); slab.position.y = -0.12; g.add(slab);
    const wm = new THREE.MeshStandardMaterial({ color: L ? '#5b636a' : '#e6e8e7', roughness: 0.9 }), base = new THREE.MeshStandardMaterial({ color: '#6d757c', roughness: 0.8 }), T = 0.12;
    for (const s of ['n', 's', 'e', 'w'] as const) {
      const len = s === 'n' || s === 's' ? w : d, W = new THREE.Group(), low = new THREE.Group(), ds = doors.filter(o => o.wall === s).sort((a, b) => a.at - b.at), cuts: [number, number][] = []; let p = 0; for (const o of ds) { cuts.push([p, o.at - o.w / 2]); p = o.at + o.w / 2; } cuts.push([p, len]);
      const put = (m: THREE.Mesh, a: number, y: number, to: THREE.Group) => { m.position.set(a - len / 2, y, 0); m.receiveShadow = true; to.add(m); };
      for (const [a, b] of cuts) if (b - a > 0.02) { put(new THREE.Mesh(new THREE.BoxGeometry(b - a, h, T), wm), (a + b) / 2, h / 2, W); put(new THREE.Mesh(new THREE.BoxGeometry(b - a, 0.1, T + 0.02), base), (a + b) / 2, 0.05, low); }
      for (const o of ds) { put(new THREE.Mesh(new THREE.BoxGeometry(o.w, Math.max(0.05, h - o.h), T), wm), o.at, h - (h - o.h) / 2, W); const sign = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.2), new THREE.MeshBasicMaterial({ map: textTex(o.exit ? 'EXIT' : 'DOOR', 2.5, '#ffffff', o.exit ? '#0a7a2f' : '#56606a'), toneMapped: false, side: THREE.DoubleSide })); if (o.exit) sign.material.userData.lit = 0.7; sign.position.set(o.at - len / 2, o.h + 0.2, T / 2 + 0.01); W.add(sign); if (o.w > 3.7) { this.gate(low, o.at - len / 2, o.w, o.h, len, T); continue; } const n = o.w > 1.3 ? 2 : 1, lw = o.w / n; for (let i = 0; i < n; i++) { const hinge = new THREE.Group(), side = i ? 1 : -1, leaf = new THREE.Mesh(new THREE.BoxGeometry(lw, o.h, 0.045), new THREE.MeshStandardMaterial({ color: '#6b7f8c', roughness: 0.6 })); leaf.position.set((-side * lw) / 2, o.h / 2, 0); hinge.position.set(o.at - len / 2 + (side * o.w) / 2, 0, 0); hinge.rotation.y = -side * 1.35 * (n === 1 ? 1 : 1); hinge.add(leaf); leaf.castShadow = true; low.add(hinge); } const mat = new THREE.Mesh(new THREE.PlaneGeometry(o.w, 0.9), new THREE.MeshBasicMaterial({ color: o.exit ? '#1fa34a' : '#8b949c', transparent: true, opacity: 0.35 })); mat.rotation.x = -Math.PI / 2; mat.position.set(o.at - len / 2, 0.012, 0.5); low.add(mat); }
      // Local +z points into the room for every wall.
      const [px, pz, ry] = s === 'n' ? [0, -d / 2 - T / 2, 0] : s === 's' ? [0, d / 2 + T / 2, Math.PI] : s === 'w' ? [-w / 2 - T / 2, 0, Math.PI / 2] : [w / 2 + T / 2, 0, -Math.PI / 2]; const flip = s === 's' || s === 'w'; for (const q of [W, low]) { q.position.set(px, 0, pz); q.rotation.y = ry; if (flip) q.children.forEach(o => { o.position.x *= -1; if ((o as THREE.Group).isGroup) { o.rotation.y *= -1; (o as THREE.Group).children.forEach(l => { l.position.x *= -1; }); } }); g.add(q); } this.walls.push({ o: W, nx: s === 'e' ? 1 : s === 'w' ? -1 : 0, nz: s === 's' ? 1 : s === 'n' ? -1 : 0, x: w / 2, z: d / 2 });
    }
    // A ceiling only matters to the real lamps: it sends their light back down. It is lifted off when you look in from above.
    this.ceil = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.95 })); this.ceil.rotation.x = Math.PI / 2; this.ceil.position.y = h; this.ceil.userData.shell = true; g.add(this.ceil); for (const { o } of this.walls) o.traverse(q => { q.userData.shell = true; });
    if (this.light === 'lamps') { const q = lightOf(this.lab), grey = (m: THREE.MeshStandardMaterial, rho: number, own = 1) => { m.color.setRGB(rho / own, rho / own, rho / own); }; grey(this.ceil.material as THREE.MeshStandardMaterial, q.ceil); grey(wm, q.wall); grey(fl.material, q.floor, new THREE.Color(L ? '#3a4046' : '#c9cdcf').g); } this.hang();
    const R = Math.max(w, d); this.mood(); this.fill.position.set(R, R * 0.5, -R * 0.3); Object.assign(this.key.shadow.camera, { left: -R * 0.75, right: R * 0.75, top: R * 0.75, bottom: -R * 0.75, near: 0.5, far: R * 3 + 12 }); this.key.shadow.normalBias = 0.03 * Math.max(1, R / 12); this.key.shadow.camera.updateProjectionMatrix();
  }
  /** A wide door, open: its leaves stand stacked outside each side, over a striped threshold. */
  private gate(to: THREE.Group, x: number, w: number, h: number, len: number, T: number) {
    const n = Math.max(1, Math.ceil(w / 2 / 5)), lw = w / 2 / n, m = new THREE.MeshStandardMaterial({ color: '#8fa0ab', roughness: 0.5, metalness: 0.3 }), rib = new THREE.MeshStandardMaterial({ color: '#6b7f8c', roughness: 0.6 }), y = new THREE.MeshStandardMaterial({ color: '#e5b515', roughness: 0.6 }), k = new THREE.MeshStandardMaterial({ color: '#1b1e21', roughness: 0.7 });
    for (const s of [-1, 1]) for (let i = 0; i < n; i++) { const at = Math.max(-len / 2 + lw / 2, Math.min(len / 2 - lw / 2, x + s * (w / 2 + lw / 2 - 0.25))), g = new THREE.Group(), leaf = new THREE.Mesh(new THREE.BoxGeometry(lw, h, 0.08), m); g.position.set(at, h / 2, -T / 2 - 0.12 - i * 0.16); leaf.castShadow = true; g.add(leaf); for (let j = 1; j < 4; j++) { const r = new THREE.Mesh(new THREE.BoxGeometry(lw, 0.1, 0.1), rib); r.position.y = -h / 2 + (j * h) / 4; g.add(r); } to.add(g); }
    for (let i = 0, c = Math.round(w / 0.5); i < c; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(w / c, 0.006, 0.22), i % 2 ? k : y); b.position.set(x - w / 2 + ((i + 0.5) * w) / c, 0.004, T / 2 + 0.11); to.add(b); }
  }
  /** Keeps the name tags readable from far off in a big building. */
  private near = 0; private tags() { const d = this.cam.position.distanceTo(this.ctl.target), k = Math.max(1, Math.min(10, d / 21)), n = Math.max(0.1, d / 60); if (Math.abs(n / this.cam.near - 1) > 0.05) { this.cam.near = n; this.cam.updateProjectionMatrix(); } /* from far off, thin layers on the floor need the depth steps this frees */ if (Math.abs(k - this.near) < 0.02) return; this.near = k; for (const v of this.views.values()) this.fitTag(v); }
  private fitTag(v: View) { const s = v.tag.userData.s as [number, number] | undefined, k = Math.max(1, this.near); if (s) v.tag.scale.set(s[0] * k, s[1] * k, 1); v.tag.position.y = (v.tag.userData.y as number) + (k - 1) * 0.13; }
  /** Floor markings: clearances, walking routes or how busy each station is. */
  drawOver() {
    this.over.clear(); if (!this.lab) return; for (const v of this.views.values()) this.write(v, v.d.id);
    const flat = (r: Rect, color: THREE.ColorRepresentation, o: number, y = 0.008) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(Math.max(0.01, r.x1 - r.x0), Math.max(0.01, r.y1 - r.y0)), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: o, depthWrite: false, toneMapped: false })); m.rotation.x = -Math.PI / 2; m.position.set(this.X((r.x0 + r.x1) / 2), y, this.Z((r.y0 + r.y1) / 2)); this.over.add(m); return m; }, ds = this.lab.devs.filter(d => !hangs(d));
    const zone = (d: LabDev) => { const k = keep(d), bad = ds.some(b => b !== d && over(k, foot(b), 0.03)) || k.x0 < -0.03 || k.y0 < -0.03 || k.x1 > this.lab.room.w + 0.03 || k.y1 > this.lab.room.d + 0.03; flat(k, bad ? '#e0301e' : '#1c7ed6', bad ? 0.4 : 0.2, bad ? 0.012 : 0.009); };
    if (this.view === 'space') ds.forEach(zone); else { const s = this.lab.devs.find(d => d.id === this.sel); if (s && hangs(s)) flat(foot(s), '#e5b515', 0.16); else if (s) zone(s); }
    if (this.view === 'use') for (const v of this.views.values()) { const u = this.use.get(v.d.id); if (u === undefined) continue; if (hangs(v.d)) { this.write(v, `${v.d.id} ${(u * 100).toFixed(0)} %`); continue; } const f = foot(v.d); flat({ x0: f.x0 - 0.16, y0: f.y0 - 0.16, x1: f.x1 + 0.16, y1: f.y1 + 0.16 }, ramp(u), 0.95, 0.014); this.write(v, `${v.d.id} ${(u * 100).toFixed(0)} %`); }
    if (this.view === 'paths') this.drawPaths(); if (this.view === 'lux') this.drawLux();
  }
  private drawLux() {
    const x = this.lux; if (!x) return; const { w, d } = this.lab.room, q = lightOf(this.lab), { nx, ny, v } = x.map, c = document.createElement('canvas'), s = Math.min(40, 640 / Math.max(w, d)); c.width = Math.round(w * s); c.height = Math.round(d * s); const g = c.getContext('2d')!, im = g.createImageData(c.width, c.height), rgb = new Map<string, number[]>(), at = (i: number, j: number) => v[Math.max(0, Math.min(ny - 1, j)) * nx + Math.max(0, Math.min(nx - 1, i))];
    for (let j = 0; j < c.height; j++) for (let i = 0; i < c.width; i++) { const a = ((i + 0.5) / c.width) * nx - 0.5, b = ((j + 0.5) / c.height) * ny - 0.5, i0 = Math.floor(a), j0 = Math.floor(b), u = a - i0, t = b - j0, k = luxColor(((at(i0, j0) * (1 - u) + at(i0 + 1, j0) * u) * (1 - t) + (at(i0, j0 + 1) * (1 - u) + at(i0 + 1, j0 + 1) * u) * t) * q.keep); let z = rgb.get(k); if (!z) rgb.set(k, (z = [1, 3, 5].map(n => parseInt(k.slice(n, n + 2), 16)))); im.data.set([...z, 255], (j * c.width + i) * 4); }
    g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: t, toneMapped: false })); m.rotation.x = -Math.PI / 2; m.position.y = 0.007; this.over.add(m);
    for (const b of x.benches) { const e = this.views.get(b.id), p = e && where(e.d); if (!e || !p) continue; if (b.flat) { const [x0, y0, x1, y1] = p.box, o = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0), new THREE.MeshBasicMaterial({ color: luxColor(b.avg * q.keep), toneMapped: false })); o.rotation.x = -Math.PI / 2; o.position.set(this.X((x0 + x1) / 2), p.z + 0.004, this.Z((y0 + y1) / 2)); this.over.add(o); } if (b.need) this.write(e, `${b.id} ${b.avg * q.keep < 100 ? (b.avg * q.keep).toFixed(0) : Math.round((b.avg * q.keep) / 5) * 5} lux`); }
    for (const l of hung(this.lab, q)) { if (l.dev) continue; const [a, b] = l.p.open, o = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(Math.max(0.1, b), Math.max(0.1, a))), new THREE.LineBasicMaterial({ color: '#f2a600', toneMapped: false })); o.rotation.set(-Math.PI / 2, 0, (-l.turn * Math.PI) / 180); o.position.set(this.X(l.x), l.z, this.Z(l.y)); this.over.add(o); } void MAP_Z;
  }
  private write(v: View, text: string) { const a = Math.max(1.6, text.length * 0.62), s = text.length > 5 ? 0.3 : 0.24; v.tag.material.map = textTex(text, a, '#ffffff', '#15191d'); v.tag.userData.s = [s * a, s]; this.fitTag(v); }
  private drawPaths() {
    const D = distances(this.lab), eqs = (g: string) => this.lab.devs.filter(d => !d.ghost && eq(d).group === g), legs = new Map<string, { a: string; b: string; n: number; c: string }>();
    for (const p of this.lab.products) { let i = nextStep(p, -1), prev = eqs('Receiving'); while (i >= 0) { const s = p.route[i], here = eqs(s.group); for (const a of prev) for (const b of here) if (a !== b) { const k = `${a.id}|${b.id}|${p.id}`, n = (p.demand / Math.min(p.carry, Math.max(1, s.load))) / prev.length / here.length; legs.set(k, { a: a.id, b: b.id, n: (legs.get(k)?.n ?? 0) + n, c: p.color }); } if (here.length) prev = here; i = nextStep(p, i); } }
    const max = Math.max(1e-6, ...[...legs.values()].map(l => l.n)); let y = 0.02; const y0 = this.lab.products.length;
    for (const l of legs.values()) { const p = D.f.path(D.at.get(l.a)!, D.at.get(l.b)!); if (!p) continue; y += 0.0006; const w = (0.035 + 0.13 * (l.n / max)) * Math.max(1, Math.max(this.lab.room.w, this.lab.room.d) / 22), pi = this.lab.products.findIndex(q => q.color === l.c), off = (pi - (y0 - 1) / 2) * 0.07; const m = new THREE.Mesh(ribbon(p.map(([a, b]) => [this.X(a) + off, this.Z(b) + off]), w), new THREE.MeshBasicMaterial({ color: l.c, transparent: true, opacity: 0.8, side: THREE.DoubleSide, toneMapped: false })); m.position.y = y; this.over.add(m); }
  }
  setResult(r: Result | null, use: Map<string, number>) {
    this.use = use; this.trace = r?.trace; this.cal = new Calendar(this.lab.shift.hours, this.lab.shift.days); for (const f of this.folk) f.g.removeFromParent(); this.folk = []; this.marks = [];
    for (const v of this.views.values()) { v.segs = (this.trace?.segs ?? []).filter(s => s.dev === v.d.id).sort((a, b) => a.t0 - b.t0); v.k = 0; }
    if (this.trace) { const { f, at } = distances(this.lab); this.floor = f; this.at = at; this.trace.ops.forEach((role, k) => { const p = person(['#f4f6f7', '#7fa7c9', '#c9b27f'][Math.max(0, this.lab.staff.findIndex(s => s.role === role)) % 3]); this.live.add(p.g); this.folk.push({ ...p, w: this.trace!.walks.filter(w => w.op === k), paths: new Map() }); }); const by = new Map<number, Mark[]>(); for (const m of this.trace.marks) (by.get(m.u) ?? by.set(m.u, []).get(m.u)!).push(m); this.marks = [...by.values()].map(m => ({ p: m[0].p, m })); }
    this.drawOver();
  }
  select(id: string | null) { this.sel = id; const v = id ? this.views.get(id) : undefined; if (v) { v.tag.visible = false; v.g.updateMatrixWorld(true); this.box.setFromObject(v.g); v.tag.visible = true; } this.box.visible = !!v; this.drawOver(); this.paint(); }
  highlight(ids: string[]) { this.hi = new Set(ids); this.paint(); }
  private paint() { const dim = new Set(this.view === 'lux' && this.lux ? this.lux.benches.filter(b => b.need && b.avg * lightOf(this.lab).keep < b.need * 0.995).map(b => b.id) : []); for (const [id, v] of this.views) v.tag.material.color.set(this.hi.has(id) || dim.has(id) ? '#ff8a5c' : '#ffffff'); }
  /* ----------------------------------------------------------------- camera */
  /** Backs the camera off until every corner of the room is in view and clear of the controls on top of the picture. */
  preset(k: 'iso' | 'plan', snap = false) {
    const { w, d, h } = this.lab.room, H = this.r.domElement.clientHeight || 500, W = this.r.domElement.clientWidth || 800, top = 1 - (2 * (W < 760 ? 150 : 46)) / H, low = -1 + (2 * 66) / H, dir = (k === 'plan' ? new THREE.Vector3(0, 1, 0.006) : new THREE.Vector3(-0.2, 1.02, 1.12)).normalize(), c = this.cam.clone(), p = new THREE.Vector3(), t = new THREE.Vector3(), q = new THREE.Vector3();
    for (let R = 3; R < Math.max(160, Math.max(w, d) * 6); R *= 1.03) {
      for (let z = -0.8; z <= 0.8; z += 0.05) { t.set(0, 0, z * d); p.copy(t).addScaledVector(dir, R); c.position.copy(p); c.lookAt(t); c.updateMatrixWorld(); if ([-1, 1].every(a => [-1, 1].every(b => [0, b < 0 && k === 'iso' ? h : 0].every(y => { q.set((a * w) / 2, y, (b * d) / 2).project(c); return Math.abs(q.x) < 0.95 && q.y < top && q.y > low; })))) return this.to(p.clone(), t.clone(), snap); }
    }
    this.to(p.clone(), t.clone(), snap);
  }
  focus(id: string) { const v = this.views.get(id); if (!v) return; const [x, z] = turn(v.d.rot, 0.35, 1), p = eq(v.d), s = Math.max(...p.size) * (p.up === undefined ? 1.7 : 1.1) + 1.4, high = p.up === undefined ? 0.8 : p.up * 0.6; this.to(new THREE.Vector3(v.g.position.x + x * s, s * 0.85, v.g.position.z + z * s), new THREE.Vector3(v.g.position.x, high, v.g.position.z)); }
  private to(p: THREE.Vector3, t: THREE.Vector3, snap = false) { if (snap || matchMedia('(prefers-reduced-motion: reduce)').matches) { this.cam.position.copy(p); this.ctl.target.copy(t); this.ctl.update(); this.fly = null; } else this.fly = { p, t, p0: this.cam.position.clone(), t0: this.ctl.target.clone(), k: 0 }; }
  snapshot() { if (!this.tracer.pass) this.r.render(this.scene, this.cam); return this.r.domElement.toDataURL('image/png'); }
  /* what a game controller needs: the camera, what there is to pick, and what a press would pick */
  get canvas() { return this.r.domElement; }
  steer(s: Steer) { this.fly = null; steer(this.cam, this.ctl, s); }
  spots(): Place[] { this.cam.updateMatrixWorld(); const b = this.r.domElement.getBoundingClientRect(), q = new THREE.Vector3(); return [...this.views].flatMap(([id, v]) => { const p = eq(v.d); return onPage(q.set(v.g.position.x, p.up === undefined ? p.size[2] / 2 : p.up + p.size[2] - 0.45, v.g.position.z), this.cam, b, id) ?? []; }); }
  under(x: number, y: number) { const b = this.r.domElement.getBoundingClientRect(); this.ray.setFromCamera(new THREE.Vector2(((x - b.left) / b.width) * 2 - 1, -((y - b.top) / b.height) * 2 + 1), this.cam); return (this.ray.intersectObjects(this.eqG.children, true).find(h => h.object.userData.dev)?.object.userData.dev as string) ?? null; }
  /* ------------------------------------------------------------------ mouse */
  private bind() {
    const c = this.r.domElement, plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), q = new THREE.Vector3(), set = (e: PointerEvent) => { const b = c.getBoundingClientRect(); this.px = { x: e.clientX - b.left, y: e.clientY - b.top }; this.ptr.set((this.px.x / b.width) * 2 - 1, -(this.px.y / b.height) * 2 + 1); }, hit = () => { this.ray.setFromCamera(this.ptr, this.cam); for (const h of this.ray.intersectObjects(this.eqG.children, true)) if (h.object.userData.dev) return h.object.userData.dev as string; return null; };
    c.addEventListener('pointermove', e => {
      set(e); const g = this.drag; if (g) {
        this.ray.setFromCamera(this.ptr, this.cam); if (!this.ray.ray.intersectPlane(plane, q)) return; if (!g.moved && Math.hypot(e.clientX - g.sx, e.clientY - g.sy) < 5) return; g.moved = true; const s = e.shiftKey ? 0.01 : 0.05, R = this.lab.room; g.d.x = Math.round((q.x + g.off.x + R.w / 2) / s) * s; g.d.y = Math.round((q.z + g.off.z + R.d / 2) / s) * s;
        const f = foot(g.d); if (f.x0 < 0) g.d.x -= f.x0; if (f.x1 > R.w) g.d.x -= f.x1 - R.w; if (f.y0 < 0) g.d.y -= f.y0; if (f.y1 > R.d) g.d.y -= f.y1 - R.d; this.views.get(g.d.id)!.g.position.set(this.X(g.d.x), 0, this.Z(g.d.y)); this.select(g.d.id); return;
      }
      if (!this.down) { const h = hit(); c.style.cursor = h ? 'move' : 'grab'; this.hover = h; this.ev.onHover(h ? { id: h, ...this.px } : null); }
    });
    c.addEventListener('pointerleave', () => { if (this.hover) { this.hover = null; this.ev.onHover(null); } });
    c.addEventListener('pointerdown', e => { if (e.button) return; set(e); this.fly = null; this.down = { x: e.clientX, y: e.clientY }; const h = hit(), d = this.lab.devs.find(x => x.id === h); if (!d) return; this.ctl.enabled = false; c.setPointerCapture(e.pointerId); this.ray.ray.intersectPlane(plane, q); this.drag = { d, off: new THREE.Vector3(this.X(d.x) - q.x, 0, this.Z(d.y) - q.z), moved: false, from: [d.x, d.y], sx: e.clientX, sy: e.clientY }; });
    const up = (e: PointerEvent) => { const g = this.drag, d = this.down; this.drag = null; this.down = null; this.ctl.enabled = true; if (g?.moved) { const { x, y } = g.d; [g.d.x, g.d.y] = g.from; this.ev.onMove(g.d.id, x, y); return; } if (d && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) this.ev.onSelect(g?.d.id ?? null); };
    c.addEventListener('pointerup', up); c.addEventListener('pointercancel', () => { if (this.drag) [this.drag.d.x, this.drag.d.y] = this.drag.from; this.drag = this.down = null; this.ctl.enabled = true; });
  }
  /* --------------------------------------------------------------- playback */
  /** Draws the lab as it is at simulated minute t. */
  frame(t: number, dt: number) {
    if (this.fly) { const f = this.fly; f.k = Math.min(1, f.k + dt / 0.7); const e = 1 - (1 - f.k) ** 3; this.cam.position.lerpVectors(f.p0, f.p, e); this.ctl.target.lerpVectors(f.t0, f.t, e); if (f.k >= 1) this.fly = null; } this.ctl.update(); this.tags();
    for (const w of this.walls) { const c = this.cam.position; w.o.visible = !(w.nx ? c.x * w.nx > w.x - 0.4 : c.z * w.nz > w.z - 0.4); }
    if (this.lab && this.ceil) { const under = this.cam.position.y < this.lab.room.h; this.ceil.visible = under && this.light === 'lamps'; this.ups.visible = under; }
    if (this.trace && this.lab) this.play(t); const shut = this.trace && !this.cal.open(t) ? 1 : 0; this.night += (shut - this.night) * Math.min(1, dt * 5); this.key.intensity = this.lit.key * (1 - 0.763 * this.night); this.scene.environmentIntensity = this.lit.env * (1 - 0.545 * this.night); const run = t !== this.lastT; this.lastT = t; this.tracer.draw(this.rays && this.view === 'real', !!this.fly || !!this.down || run);
  }
  private play(t: number) {
    const busy = new Map<string, Seg>(); for (const [id, v] of this.views) { if (v.k >= v.segs.length || (v.segs[v.k] && v.segs[v.k].t0 > t)) v.k = 0; while (v.k < v.segs.length && v.segs[v.k].t1 <= t) v.k++; const s = v.segs[v.k], on = s && s.t0 <= t ? s.s : null; if (on) busy.set(id, s); if (v.lamp) for (const k of Object.keys(v.lamp) as (keyof Lamp)[]) v.lamp[k].emissiveIntensity = on === k ? 2.6 : 0; }
    const spots = new Map<string, number>(); this.folk.forEach((o, i) => {
      let w: Walk | undefined; for (const x of o.w) { if (x.t0 > t) break; w = x; } const here = w ? w.to : ''; let pos: [number, number], dir = 0, moving = false, load = false; const home = this.at.get(here) ?? [this.lab.room.w / 2 + i * 0.5, this.lab.room.d - 0.8] as [number, number];
      if (w && t < w.t1) { let p = o.paths.get(String(w.t0)); const A = this.at.get(w.from), B = this.at.get(w.via), C = this.at.get(w.to); if (!p) { const a = A && B && w.from !== w.via ? this.floor!.path(A, B) ?? [] : [], b = B && C && w.via !== w.to ? this.floor!.path(B, C) ?? [] : []; p = [...a, ...b]; (p as any).cut = a.length; o.paths.set(String(w.t0), p); } const tot = this.cal.work(w.t0, w.t1) || 1, k = this.cal.work(w.t0, t) / tot; if (p.length > 1) { let L = 0; const seg = p.slice(1).map((q, n) => { const l = Math.hypot(q[0] - p![n][0], q[1] - p![n][1]); L += l; return l; }); let s = k * L, n = 0; while (n < seg.length - 1 && s > seg[n]) s -= seg[n++]; const a = p[n], b = p[n + 1], u = seg[n] ? s / seg[n] : 0; pos = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]; dir = Math.atan2(b[0] - a[0], b[1] - a[1]); moving = true; load = w.n > 0 && n >= ((p as any).cut ?? 0) - 1; } else pos = home; }
      else pos = home; if (!moving) { const v = this.views.get(here), c = spots.get(here) ?? 0; spots.set(here, c + 1); if (v) { const [sx, sz] = turn(v.d.rot, c * 0.5, 0), [fx, fz] = turn(v.d.rot, 0, -1); pos = [pos[0] + sx, pos[1] + sz]; dir = Math.atan2(fx, fz); } }
      o.g.visible = this.cal.open(t) || moving; o.g.position.set(this.X(pos[0]), moving ? Math.abs(Math.sin(t * 9)) * 0.015 : 0, this.Z(pos[1])); o.g.rotation.y = dir; o.cart.visible = moving && load;
    });
    let n = 0; const slot = new Map<string, number>(), o = new THREE.Object3D(), col = new THREE.Color(), src = this.lab.devs.find(d => eq(d).group === 'Receiving')?.id ?? '';
    for (const u of this.marks) {
      let m: Mark | undefined; for (const x of u.m) { if (x.t > t) break; m = x; } if (!m || m.s === 'gone' || n >= 700) continue; const P = this.lab.products[u.p]; if (!P) continue; const [w, d, h] = P.size.map(v => Math.max(0.09, v)) as [number, number, number];
      if (m.s === 'in') continue; const id = m.at || src, v = this.views.get(id), k = slot.get(id) ?? 0; slot.set(id, k + 1); let lx: number, ly: number, lz: number, base: [number, number, 0 | 90 | 180 | 270];
      if (!v) { base = [1, this.lab.room.d - 1, 0]; lx = (k % 6) * (w + 0.05); lz = 0; ly = Math.floor(k / 6) * (h + 0.01); }
      else { const p = eq(v.d); base = [v.d.x, v.d.y, v.d.rot]; if (p.up !== undefined) { lx = 0; ly = 0.02; lz = k * (d + 0.4); } else if (Math.max(w, d) > 1.2) { const up = Math.max(1, Math.floor(1.8 / (h + 0.1))); lx = 0; ly = 0.12 + (k % up) * (h + 0.1); lz = p.size[1] / 2 + 0.35 + d / 2 + Math.floor(k / up) * (d + 0.3); } else if (p.look === 'shelf') { const nx = Math.max(1, Math.floor(p.size[0] / (w + 0.04))), per = nx * Math.max(1, Math.floor(0.45 / (h + 0.01))); const lev = Math.floor(k / per), r = k % per; lx = -p.size[0] / 2 + w / 2 + 0.03 + (r % nx) * (w + 0.04); ly = 0.145 + (lev % 4) * 0.55 + Math.floor(r / nx) * (h + 0.01); lz = 0.05; } else { const nx = 2, ny = Math.max(1, Math.floor(1.1 / (h + 0.01))), c = Math.floor(k / (nx * ny)); lx = p.size[0] / 2 - w / 2 - (k % nx) * (w + 0.03); ly = 0.02 + (Math.floor(k / nx) % ny) * (h + 0.012); lz = p.size[1] / 2 + 0.32 + d / 2 + c * (d + 0.03); } }
      const [wx, wz] = turn(base[2], lx, lz); o.position.set(this.X(base[0] + wx), ly + h / 2, this.Z(base[1] + wz)); o.rotation.set(0, (-base[2] * Math.PI) / 180, 0); o.scale.set(w, h, d); o.updateMatrix(); this.crates.setMatrixAt(n, o.matrix); this.crates.setColorAt(n, col.set(P.color)); n++;
    }
    this.crates.count = n; this.crates.instanceMatrix.needsUpdate = true; if (this.crates.instanceColor) this.crates.instanceColor.needsUpdate = true; void busy; void front; void doorPos;
  }
}
/** A flat strip along a path, with an arrowhead at the end. */
function ribbon(p: [number, number][], w: number) {
  const v: number[] = [], quad = (a: number[], b: number[], c: number[], d: number[]) => v.push(...a, ...b, ...c, ...a, ...c, ...d), L = p.length - 1, end = p[L], pre = p[L - 1] ?? end, el = Math.hypot(end[0] - pre[0], end[1] - pre[1]) || 1, ux = (end[0] - pre[0]) / el, uz = (end[1] - pre[1]) / el, hd = Math.min(el * 0.8, w * 1.6 + 0.12), stop: [number, number] = [end[0] - ux * hd, end[1] - uz * hd], q = [...p.slice(0, L), stop];
  for (let i = 0; i < q.length - 1; i++) { const [a, b] = [q[i], q[i + 1]], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = ((b[1] - a[1]) / l) * w * 0.5, nz = (-(b[0] - a[0]) / l) * w * 0.5; quad([a[0] + nx, 0, a[1] + nz], [b[0] + nx, 0, b[1] + nz], [b[0] - nx, 0, b[1] - nz], [a[0] - nx, 0, a[1] - nz]); if (i) for (let k = 0; k < 8; k++) { const t0 = (k * Math.PI) / 4, t1 = ((k + 1) * Math.PI) / 4; v.push(a[0], 0, a[1], a[0] + Math.cos(t0) * w * 0.5, 0, a[1] + Math.sin(t0) * w * 0.5, a[0] + Math.cos(t1) * w * 0.5, 0, a[1] + Math.sin(t1) * w * 0.5); } }
  const hw = w * 0.9 + 0.05; v.push(stop[0] - uz * hw, 0, stop[1] + ux * hw, end[0], 0, end[1], stop[0] + uz * hw, 0, stop[1] - ux * hw); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); return g;
}
/** Share of a lamp's light by direction, on an even grid the shader can read: one is the average of a plain glowing face. */
const beams = new WeakMap<Photo, Float32Array>();
function beamOf(p: Photo) { let t = beams.get(p); if (!t) { t = new Float32Array(181 * 37); for (let j = 0; j < 37; j++) for (let i = 0; i < 181; i++) t[j * 181 + i] = (candela(p, i, j * 10) * Math.PI) / p.lumens; beams.set(p, t); } return t; }

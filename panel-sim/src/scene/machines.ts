import * as THREE from 'three';
import type { RigDef } from '../types';
import type { Sim } from '../engine/sim';
import { RIGS, type Rig } from '../phys/rig';
import { MAT } from './parts';

/** The machines a panel moves, standing on the floor beside its bench. Millimetres, y up from the floor. Everything that moves is set from the physics, not animated on its own. */
interface Item { d: RigDef; g: THREE.Group; w: number; move(o: Record<string, number>, dt: number, r: Rig): void; board: { c: CanvasRenderingContext2D; t: THREE.CanvasTexture; said: string } }
const M = (c: string, rough = 0.6, metal = 0, o: THREE.MeshStandardMaterialParameters = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal, ...o });
const FRAME = M('#7b868f', 0.5, 0.4), RUBBER = M('#1d2023', 0.8), GLASS = M('#dfeaf0', 0.08, 0, { transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide }), WATER = M('#2f86c9', 0.15, 0, { transparent: true, opacity: 0.72 }), CARD = M('#b98d5a', 0.85), TAPE = M('#d9c08a', 0.6), TABLE = M('#44606e', 0.8), LEG = M('#2a2e33', 0.6), PAINT = M('#2f5d7c', 0.45, 0.2);
const put = (p: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = !(m as THREE.MeshStandardMaterial).transparent; o.receiveShadow = true; p.add(o); return o; };
const box = (p: THREE.Object3D, w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number) => put(p, new THREE.BoxGeometry(w, h, d), m, x, y, z);
const cyl = (p: THREE.Object3D, r: number, l: number, m: THREE.Material, x: number, y: number, z: number, ax: 'x' | 'y' | 'z' = 'y', seg = 32) => { const o = put(p, new THREE.CylinderGeometry(r, r, l, seg), m, x, y, z); if (ax === 'x') o.rotation.z = -Math.PI / 2; if (ax === 'z') o.rotation.x = Math.PI / 2; return o; };
const lamp = (p: THREE.Object3D, x: number, y: number, z: number) => { const m = M('#3a2a12', 0.4, 0, { emissive: '#ffa01f', emissiveIntensity: 0 }); put(p, new THREE.SphereGeometry(7, 14, 10), m, x, y, z); return (on: boolean) => { m.emissiveIntensity = on ? 2.4 : 0; }; };
const canvas = (w: number, h: number, draw: (c: CanvasRenderingContext2D) => void) => { const v = document.createElement('canvas'); v.width = w; v.height = h; const c = v.getContext('2d')!; draw(c); const t = new THREE.CanvasTexture(v); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, t }; };
/** A stripe pattern that slides along, for a belt or for water in a clear pipe. */
const slide = (base: string, mark: string, share: number, n: number, along: 'x' | 'y') => { const { t } = canvas(along === 'x' ? 128 : 8, along === 'x' ? 8 : 128, c => { c.fillStyle = base; c.fillRect(0, 0, 128, 128); c.fillStyle = mark; along === 'x' ? c.fillRect(0, 0, 128 * share, 8) : c.fillRect(0, 0, 8, 128 * share); }); t.wrapS = t.wrapT = THREE.RepeatWrapping; along === 'x' ? t.repeat.set(n, 1) : t.repeat.set(1, n); return t; };
/** Round gauge. The needle sweeps 270 degrees. */
function gauge(p: THREE.Object3D, x: number, y: number, z: number, max: number, unit: string, r = 52) {
  const { t } = canvas(256, 256, c => {
    c.fillStyle = '#f7f7f2'; c.beginPath(); c.arc(128, 128, 126, 0, 7); c.fill(); c.strokeStyle = '#1b1d1f'; c.fillStyle = '#1b1d1f'; c.textAlign = 'center'; c.textBaseline = 'middle';
    for (let i = 0; i <= 20; i++) { const a = ((135 + (i / 20) * 270) * Math.PI) / 180, big = i % 4 === 0; c.lineWidth = big ? 5 : 2; c.beginPath(); c.moveTo(128 + Math.cos(a) * 112, 128 + Math.sin(a) * 112); c.lineTo(128 + Math.cos(a) * (big ? 92 : 101), 128 + Math.sin(a) * (big ? 92 : 101)); c.stroke(); if (big) { c.font = '600 22px Inter, sans-serif'; c.fillText(String(+((i / 20) * max).toPrecision(2)), 128 + Math.cos(a) * 71, 128 + Math.sin(a) * 71); } }
    c.font = '600 22px Inter, sans-serif'; c.fillText(unit, 128, 186);
  });
  cyl(p, r + 5, 24, MAT.steel, x, y, z, 'z'); const f = put(p, new THREE.CircleGeometry(r, 40), new THREE.MeshStandardMaterial({ map: t, roughness: 0.5 }), x, y, z + 12.6); f.castShadow = false;
  const n = new THREE.Group(); n.position.set(x, y, z + 14.5); p.add(n); box(n, 4, r * 0.86, 1.5, MAT.red, 0, r * 0.32, 0); cyl(n, 6, 3, MAT.black, 0, 0, 0, 'z', 16); return (v: number) => { n.rotation.z = ((135 - 270 * Math.max(-0.02, Math.min(1.04, v / max))) * Math.PI) / 180; };
}
const top = (v: number) => { const p = 10 ** Math.floor(Math.log10(v)); return [1, 1.6, 2, 2.5, 4, 6, 10].map(x => x * p).find(x => x >= v * 1.15) ?? v; };
const legs = (g: THREE.Group, w: number, d: number, h: number, m = LEG) => { for (const a of [-1, 1]) for (const b of [-1, 1]) box(g, 42, h, 42, m, a * (w / 2 - 40), h / 2, b * (d / 2 - 30)); };
const table = (g: THREE.Group, w: number, d = 420, h = 760) => { box(g, w, 28, d, TABLE, 0, h - 14, 0); legs(g, w, d, h - 28); };

function motor(g: THREE.Object3D, x: number, y: number, z: number, ax: 'x' | 'z', r = 62, l = 200) {
  const q = new THREE.Group(); q.position.set(x, y, z); if (ax === 'z') q.rotation.y = -Math.PI / 2; g.add(q); cyl(q, r, l, PAINT, 0, 0, 0, 'x'); for (let i = 0; i < 14; i++) { const a = (i / 14) * Math.PI * 2; const f = box(q, l * 0.86, 7, 4, PAINT, 0, Math.sin(a) * (r + 2), Math.cos(a) * (r + 2)); f.rotation.x = -a; } box(q, l * 0.4, 46, 70, PAINT, 0, r + 18, 0); cyl(q, r + 4, 26, MAT.dark, l / 2 + 12, 0, 0, 'x');
  const fan = new THREE.Group(); fan.position.set(l / 2 + 26, 0, 0); q.add(fan); for (let i = 0; i < 3; i++) { const b = box(fan, 3, (r - 6) * 2, 12, MAT.light, 0, 0, 0); b.rotation.x = (i / 3) * Math.PI; }
  // Real speed would only flicker on a screen, so the fan is shown at a hundredth of it.
  return (rpm: number, dt: number) => { fan.rotation.x += ((rpm * Math.PI) / 30 / 20) * dt; };
}

const BUILD: Record<RigDef['kind'], (g: THREE.Group, r: Rig) => { w: number; move: Item['move'] }> = {
  conveyor(g, r) {
    const real = r.fig('len') * 1000, L = Math.max(700, Math.min(3000, real)), H = 800, R = Math.max(26, Math.min(70, r.fig('R'))), m = r.fig('load'), S = Math.max(110, Math.min(300, 170 * Math.cbrt(m / 10))), W = 340;
    for (const s of [-1, 1]) box(g, L, 74, 14, FRAME, 0, H - R, s * (W / 2 + 12)); const n = Math.max(2, Math.round(L / 1100) + 1); for (let i = 0; i < n; i++) for (const s of [-1, 1]) { const x = -L / 2 + 120 + (i / (n - 1)) * (L - 240); box(g, 44, H - R - 30, 44, LEG, x, (H - R - 30) / 2, s * (W / 2 + 12)); }
    const t = slide('#24282c', '#4b545c', 0.06, L / 160, 'x'); put(g, new THREE.PlaneGeometry(L, W), new THREE.MeshStandardMaterial({ map: t, roughness: 0.8 }), 0, H + 2, 0).rotation.x = -Math.PI / 2; box(g, L, 3, W, RUBBER, 0, H, 0); box(g, L, 3, W, RUBBER, 0, H - 2 * R, 0);
    const drums = [-1, 1].map(s => { const d = new THREE.Group(); d.position.set((s * L) / 2, H - R, 0); g.add(d); cyl(d, R + 1.6, W, RUBBER, 0, 0, 0, 'z', 40); cyl(d, R - 6, W + 16, MAT.steel, 0, 0, 0, 'z', 40); box(d, 7, R * 1.2, W + 18, MAT.orange, 0, R * 0.2, 0); return d; });
    box(g, 120, 120, 90, FRAME, L / 2, H - R, W / 2 + 74); const spin = motor(g, L / 2, H - R, W / 2 + 226, 'z'); const b = new THREE.Group(); g.add(b); box(b, S * 1.2, S * 0.8, S, CARD, 0, H + 4 + S * 0.4, 0); box(b, S * 1.21, S * 0.81, 34, TAPE, 0, H + 4 + S * 0.4, 0); b.visible = m > 0;
    const eyes = [0.12, 0.88].map(k => { const x = (k - 0.5) * L; box(g, 22, 150, 22, FRAME, x, H + 40, -W / 2 - 34); cyl(g, 9, 58, MAT.brass, x, H + 86, -W / 2 - 14, 'z'); return lamp(g, x, H + 122, -W / 2 - 34); }), near = (p: number, k: number) => Math.abs(p - k * real / 1000) < 0.125;
    return { w: L + 260, move(o, dt) { t.offset.x = (t.offset.x - (o.v * 1000 * dt) / 160) % 1; for (const d of drums) d.rotation.z -= (o.v / (R / 1000)) * dt; spin(o.rpm, dt); b.position.x = (o.pos / (real / 1000) - 0.5) * L; eyes[0](near(o.pos, 0.12)); eyes[1](near(o.pos, 0.88)); } };
  },
  pump(g, r) {
    const D = Math.max(15, Math.min(60, r.fig('D') * 0.75)), y1 = 1080, tx = 520, px = -210;
    for (const [w, d, x, z] of [[520, 12, -560, 170], [520, 12, -560, -170], [12, 352, -820, 0], [12, 352, -300, 0]]) box(g, w, 330, d, GLASS, x, 175, z); box(g, 520, 14, 352, FRAME, -560, 7, 0); box(g, 506, 200, 334, WATER, -560, 114, 0);
    box(g, 520, 24, 230, FRAME, px + 130, 60, 0); for (const s of [-1, 1]) box(g, 40, 50, 230, LEG, px + 130 + s * 200, 25, 0); cyl(g, 92, 74, MAT.steel, px, 170, 0, 'x'); cyl(g, 14, 90, MAT.steel, px + 70, 170, 0, 'x'); const spin = motor(g, px + 220, 170, 0, 'x', 72, 220); cyl(g, D, 160, MAT.steel, px - 90, 170, 0, 'x');
    const flow = [slide('#7fb9e2', '#2f86c9', 0.5, 8, 'y'), slide('#7fb9e2', '#2f86c9', 0.5, 6, 'y')], wet = flow.map(m => new THREE.MeshStandardMaterial({ map: m, roughness: 0.2, transparent: true, opacity: 0.9 })), run = tx - px - 60;
    const up = put(g, new THREE.CylinderGeometry(D * 0.8, D * 0.8, y1 - 250, 24), wet[0], px, 250 + (y1 - 250) / 2, 0); cyl(g, D, y1 - 250, GLASS, px, 250 + (y1 - 250) / 2, 0); const over = put(g, new THREE.CylinderGeometry(D * 0.8, D * 0.8, run, 24), wet[1], px + run / 2, y1, 0); over.rotation.z = -Math.PI / 2; cyl(g, D, run, GLASS, px + run / 2, y1, 0, 'x'); put(g, new THREE.SphereGeometry(D * 1.25, 20, 14), MAT.steel, px, y1, 0); cyl(g, D, 70, MAT.steel, tx - 60, y1 - 22, 0);
    box(g, 74, 64, 60, MAT.brass, px + run * 0.45, y1, 0); box(g, 44, 60, 46, MAT.black, px + run * 0.45, y1 + 60, 0); const open = lamp(g, px + run * 0.45, y1 + 72, 24); cyl(g, 9, 60, MAT.steel, px + 40, 470, 0, 'x'); const dial = gauge(g, px + 96, 470, 0, top(r.fig('H0') * 0.0979), 'bar');
    const base = 330, h = 600; for (const a of [-1, 1]) for (const b of [-1, 1]) box(g, 36, base, 36, LEG, tx + a * 120, base / 2, b * 120); box(g, 320, 18, 320, FRAME, tx, base, 0); cyl(g, 190, h, GLASS, tx, base + 9 + h / 2, 0, 'y', 48); const w = cyl(g, 184, 1, WATER, tx, 0, 0, 'y', 48); for (let i = 0; i <= 4; i++) box(g, 26, 3, 3, MAT.dark, tx, base + 9 + (i / 4) * h, 191); cyl(g, 26, 60, MAT.steel, tx + 90, base + h + 40, 0);
    const jet = cyl(g, 9, base - 10, WATER, tx + 150, base / 2, 90, 'y', 14);
    return { w: 1680, move(o, dt) { const v = (o.lpm / 6e4 / ((Math.PI / 4) * (r.fig('D') / 1000) ** 2)) * 1000 * dt * 0.25; flow[0].offset.y = (flow[0].offset.y - v / ((y1 - 250) / 8)) % 1; flow[1].offset.y = (flow[1].offset.y - v / (run / 6)) % 1; up.visible = over.visible = true; spin(o.rpm, dt); dial(o.bar); open(o.lpm > 1); const k = Math.max(0.002, Math.min(1.03, o.level / 100)); w.scale.y = k * h; w.position.y = base + 9 + (k * h) / 2; jet.visible = r.fig('drain') > 0 && o.level > 0.5; } };
  },
  cylinder(g, r) {
    const st = r.fig('stroke'), S = Math.max(0.15, Math.min(4, 300 / st)), V = st * S, B = Math.max(44, Math.min(170, r.fig('bore') * S)), rod = Math.max(9, Math.min(B * 0.6, r.fig('rod') * S)), y = 760 + B / 2 + 26, x0 = -430; table(g, 1120);
    for (const x of [x0 - 14, x0 + V + 44]) box(g, 28, B + 22, B + 22, MAT.din, x, y, 0); cyl(g, B / 2 + 3, V + 30, GLASS, x0 + (V + 30) / 2, y, 0, 'x', 40); for (const a of [-1, 1]) for (const b of [-1, 1]) cyl(g, 4, V + 40, MAT.steel, x0 + (V + 30) / 2, y + a * (B / 2 + 5), b * (B / 2 + 5), 'x', 12);
    const air = [0, 1].map(() => M('#3f8fe0', 0.3, 0, { transparent: true, opacity: 0.1, depthWrite: false })), A = cyl(g, B / 2, 1, air[0], x0, y, 0, 'x', 32), C = cyl(g, B / 2, 1, air[1], x0, y, 0, 'x', 32), q = new THREE.Group(); g.add(q); cyl(q, B / 2 - 1, 22, MAT.dark, x0 + 13, y, 0, 'x', 40); cyl(q, rod / 2, V + 90, MAT.steel, x0 + 24 + (V + 90) / 2, y, 0, 'x', 24);
    const s = Math.max(70, Math.min(190, 90 * Math.cbrt(r.fig('mass') / 2))); box(q, s, s, s, MAT.orange, x0 + 24 + V + 90 + s / 2, 760 + s / 2 + 6, 0); box(g, V + 330, 6, 60, MAT.steel, x0 + V + 250, 763, 0);
    const eyes = [x0 + 13, x0 + 13 + V].map(x => { box(g, 34, 16, 18, MAT.black, x, y + B / 2 + 18, 0); return lamp(g, x, y + B / 2 + 32, 0); }), ps = r.fig('ps'), dial = gauge(g, -330, 1100, -150, top(ps), 'bar'); box(g, 12, 330, 12, LEG, -330, 930, -160); dial(ps);
    for (const x of [x0 - 14, x0 + V + 44]) cyl(g, 5, 130, PAINT, x, y - 20, -B / 2 - 60, 'z', 12); box(g, 190, 60, 60, MAT.din, x0 + V / 2 + 15, 800, -160);
    return { w: 1180, move(o) { const x = o.mm * S; q.position.x = x; A.scale.y = Math.max(0.5, x + 2); A.position.x = x0 + (x + 2) / 2; const c = Math.max(0.5, V + 30 - x - 24); C.scale.y = c; C.position.x = x0 + x + 24 + c / 2; air[0].opacity = 0.04 + 0.6 * Math.min(1, Math.max(0, o.pA / ps)); air[1].opacity = 0.04 + 0.6 * Math.min(1, Math.max(0, o.pB / ps)); eyes[0](o.mm < 3); eyes[1](o.mm > st - 3); } };
  },
  vessel(g, r) {
    const R = 150, h = 460, y = 720; for (let i = 0; i < 3; i++) { const a = (i / 3) * Math.PI * 2 + 0.5; box(g, 36, 420, 36, LEG, Math.cos(a) * 105, 210, Math.sin(a) * 105); } put(g, new THREE.CapsuleGeometry(R, h - 120, 14, 40), M('#d8dde0', 0.35, 0.5), 0, y, 0); cyl(g, R + 4, 14, MAT.steel, 0, y, 0, 'y', 48);
    const dial = gauge(g, 0, y + 150, R + 30, top(r.fig('ps')), 'psi', 66); cyl(g, 10, 60, MAT.steel, 0, y + 150, R - 4, 'z'); const v = [-1, 1].map(s => { cyl(g, 13, 330, MAT.steel, s * 290, y - 40, 0, 'x'); box(g, 60, 56, 50, MAT.brass, s * 300, y - 40, 0); box(g, 40, 62, 44, MAT.black, s * 300, y + 20, 0); return lamp(g, s * 300, y + 34, 24); });
    return { w: 940, move(o, _dt, now) { dial(o.psi); const i = now.inputs(); v[0](i.fill > 0.5); v[1](i.vent > 0.5); } };
  },
  block(g, r) {
    table(g, 760); const s = Math.max(70, Math.min(260, 120 * Math.cbrt(r.fig('Cb') / 900))), hot = M('#8d9399', 0.45, 0.6, { emissive: '#ff3a10', emissiveIntensity: 0 }), y = 760 + 40 + s / 2; box(g, s * 1.8, 40, s, M('#e8e4da', 0.9), -80, 780, 0); box(g, s * 1.8, s, s, MAT.alu, -80, y, 0); cyl(g, s * 0.1, s * 2.4, hot, -80, y, 0, 'x'); for (const a of [-1, 1]) cyl(g, 4, 90, MAT.red, -80 + s * 1.2 + 45, y + a * 6, 0, 'x', 10); cyl(g, 4, 120, MAT.steel, -80, y + s / 2 + 40, 0);
    cyl(g, 17, 300, GLASS, 240, 760 + 170, 0); const c = cyl(g, 11, 1, MAT.red, 240, 0, 0); put(g, new THREE.SphereGeometry(20, 20, 14), MAT.red, 240, 778, 0); for (let i = 0; i <= 6; i++) box(g, i % 2 ? 12 : 22, 2, 2, MAT.dark, 268, 790 + i * 40, 0);
    // Metal only starts to glow near 525 °C.
    return { w: 820, move(o) { const h = Math.max(2, Math.min(270, (o.bodyC / 300) * 240 + 12)); c.scale.y = h; c.position.y = 780 + h / 2; hot.emissiveIntensity = Math.max(0, Math.min(1.6, (o.sheathC - 525) / 150)); } };
  },
};

/** Left off the boards: true, but not what you look at from across the room. */
const HIDE = new Set(['tau', 'Re', 'head']);
export const say = (v: number, dg: number) => v.toLocaleString('en-US', { minimumFractionDigits: dg, maximumFractionDigits: dg }).replace(/^-(?=0(\.0*)?$)/, '');

export class Machines {
  readonly g = new THREE.Group(); private items: Item[] = []; /** From the left edge of the first to the right edge of the last. */ width = 0; private since = 0; private made = '';
  /** Places the machines. Those whose figures have not changed are left alone. */
  set(defs: RigDef[], sim: Sim | null, x: number, y: number, z: number) {
    this.g.position.set(x, y, z); const key = JSON.stringify(defs.map(d => [d.id, d.kind, d.name, d.p])); if (key === this.made) return; this.made = key; this.clear(); let at = 0;
    for (const d of defs) { const r = sim?.rigs.get(d.id) as Rig | undefined; if (!r) continue; const g = new THREE.Group(), b = BUILD[d.kind](g, r); g.position.x = at + b.w / 2; at += b.w + 220; this.g.add(g); this.items.push({ d, g, ...b, board: this.board(g) }); } this.width = Math.max(0, at - 220);
  }
  clear() { this.g.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) m.geometry.dispose(); }); this.g.clear(); this.items = []; this.width = 0; }
  /** Middle and width of one machine, from the left edge of the first. */
  at(id: string) { const i = this.items.find(q => q.d.id === id); return i ? { x: i.g.position.x, w: i.w } : null; }
  get any() { return this.items.length > 0; }
  /** A board behind each one with its name and what it is doing. */
  private board(g: THREE.Group) { const { c, t } = canvas(760, 330, () => {}), W = 780; for (const s of [-1, 1]) box(g, 26, 1330, 26, LEG, s * (W / 2 - 60), 665, -330); box(g, W + 16, (W * 330) / 760 + 16, 14, LEG, 0, 1490, -318); const o = put(g, new THREE.PlaneGeometry(W, (W * 330) / 760), new THREE.MeshStandardMaterial({ map: t, roughness: 0.7, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.35 }), 0, 1490, -310); o.castShadow = false; return { c, t, said: '' }; }
  private write(it: Item, o: Record<string, number>) {
    const rows = RIGS[it.d.kind].outs.filter(q => !HIDE.has(q[0])).slice(0, 4).map(([k, l, u, dg]) => [l, `${say(o[k] ?? 0, dg)} ${u}`]), said = it.d.name + rows.map(r => r[1]).join(); if (said === it.board.said) return; it.board.said = said; const { c, t } = it.board;
    c.fillStyle = '#12161a'; c.fillRect(0, 0, 760, 330); c.textBaseline = 'middle'; c.textAlign = 'left'; c.fillStyle = '#fff'; c.font = '600 46px Inter, sans-serif'; c.fillText(it.d.name, 28, 46, 700); rows.forEach(([l, v], i) => { const x = i % 2 ? 390 : 28, y = 112 + Math.floor(i / 2) * 112; c.fillStyle = '#a9b4be'; c.font = '500 30px Inter, sans-serif'; c.fillText(l, x, y, 340); c.fillStyle = '#fff'; c.font = '600 50px Inter, sans-serif'; c.fillText(v, x, y + 46, 340); }); t.needsUpdate = true;
  }
  /** Sets everything from the physics. Says whether something is on the move. */
  update(sim: Sim, dt: number, running: boolean): boolean {
    this.since += dt; const say = this.since > 0.2; if (say) this.since = 0; let busy = false;
    for (const it of this.items) { const r = sim.rigs.get(it.d.id) as Rig | undefined; if (!r) continue; const o = r.out; it.move(o, running ? dt : 0, r); if (say) this.write(it, o); if (running && (Math.abs(o.v ?? 0) > 2e-3 || Math.abs(o.rpm ?? 0) > 5 || Math.abs(o.lpm ?? 0) > 0.5)) busy = true; } return busy;
  }
}

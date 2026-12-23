import * as THREE from 'three';
import { around, type Around } from '../rt/light';
import { cube } from '../rt/tracer';
import room from './img/room.jpg?inline';
import sand from './img/sand.jpg?inline';
import sandN from './img/sand_n.jpg?inline';
import ring from './img/ring.jpg?inline';
import ringN from './img/ring_n.jpg?inline';

/** The porcelain-and-copper look for the live panel. Its reflections and its sand are baked from the Blender scenes in /art. */
export type Role = 'glaze' | 'cobalt' | 'copper' | 'keep';
/** Colour that carries meaning stays: lamps, wires, printed labels, clear covers, and safety red, yellow, orange and green. */
export function role(m: { color: THREE.Color; metalness: number; transparent: boolean; map: unknown; emissive: THREE.Color }): Role {
  if (m.map || m.transparent || m.emissive.getHex()) return 'keep';
  if (m.metalness >= 0.5) return 'copper';
  const h = { h: 0, s: 0, l: 0 }; m.color.getHSL(h, THREE.SRGBColorSpace);
  if (h.s > 0.45 && h.l > 0.12 && (h.h < 0.5 || h.h > 0.9)) return 'keep';
  return h.l < 0.3 || h.s > 0.3 ? 'cobalt' : 'glaze';
}
const cache = new Map<string, THREE.MeshPhysicalMaterial>();
function made(r: Exclude<Role, 'keep'>, m: THREE.MeshStandardMaterial) {
  const l = m.color.getHSL({ h: 0, s: 0, l: 0 }, THREE.SRGBColorSpace).l, k = `${r}${r === 'glaze' ? Math.round(l * 8) : r === 'cobalt' ? Math.round(l * 6) : m.roughness > 0.4 ? 1 : 0}`; let q = cache.get(k);
  if (!q) {
    q = r === 'copper' ? new THREE.MeshPhysicalMaterial({ color: '#f6b08c', metalness: 1, roughness: m.roughness > 0.4 ? 0.36 : 0.24 })
      : new THREE.MeshPhysicalMaterial({ color: r === 'glaze' ? new THREE.Color('#f4f2ec').multiplyScalar(0.8 + 0.2 * l) : new THREE.Color('#16317f').lerp(new THREE.Color('#3f63b8'), l), roughness: 0.42, clearcoat: 1, clearcoatRoughness: 0.08 });
    cache.set(k, q);
  }
  return q;
}
/** Puts the look on, or takes it off, everything under a node. The original material waits in userData. */
export function dress(root: THREE.Object3D, on: boolean) {
  root.traverse(o => {
    const m = o as THREE.Mesh, u = m.userData; if (!m.isMesh || u.ground || u.wire || u.act) return; // buttons and handles keep the colour an operator reads
    if (!on) { if (u.plain) { m.material = u.plain; delete u.plain; } return; }
    const s = m.material as THREE.MeshStandardMaterial; if (u.plain || !s.isMeshStandardMaterial) return; const r = role(s); if (r === 'keep') return; u.plain = s; m.material = made(r, s);
  });
}

const load = (u: string, colour: boolean) => { const t = new THREE.TextureLoader().load(u); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; return t; };
/** One baked tile is ten raked lines; the ringed piece is four tiles square, so its edges meet the straight raking. */
export const TILE = 640, RING = 4;
let ground: { flat: THREE.MeshStandardMaterial; ring: THREE.MeshStandardMaterial } | null = null;
export function garden() {
  if (!ground) {
    const f = load(sand, true), n = load(sandN, false); for (const t of [f, n]) t.repeat.set(32, 32); const o = { roughness: 0.95, metalness: 0, normalScale: new THREE.Vector2(1, 1) };
    ground = { flat: new THREE.MeshStandardMaterial({ ...o, map: f, normalMap: n }), ring: new THREE.MeshStandardMaterial({ ...o, map: load(ring, true), normalMap: load(ringN, false), polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }) };
  }
  const g = new THREE.Group();
  ([[ground.flat, 32, 0], [ground.ring, RING, 0.6]] as const).forEach(([m, k, y]) => { const p = new THREE.Mesh(new THREE.PlaneGeometry(TILE * k, TILE * k), m); p.rotation.x = -Math.PI / 2; p.position.y = y; p.receiveShadow = true; p.userData.ground = true; g.add(p); });
  return g;
}
export const tint = (dark: boolean) => { garden(); for (const m of [ground!.flat, ground!.ring]) m.color.set(dark ? '#5b6796' : '#ffffff'); };
/** The rendered sand garden, ready for reflections. */
export const roomMap = (r: THREE.WebGLRenderer, done: (env: Around) => void) => new THREE.TextureLoader().load(room, t => { t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace; const p = new THREE.PMREMGenerator(r); done(around(r, p.fromEquirectangular(t).texture, cube(r, t))); p.dispose(); t.dispose(); });

import * as THREE from 'three';
import { chances, cube, Tracer, type Rig } from '../../src/rt/tracer';

/** Two small scenes with known answers. check.cjs opens this page; reference.py renders the second scene in Blender Cycles. */
export const SCENE = { size: [200, 150] as [number, number], cam: { from: [3.2, 2.4, 5.2], to: [0.2, 0.45, 0], fov: 34 }, sun: { dir: [-4, 7, 5], power: 2.5, size: 5, color: [1, 0.93, 0.82] }, sky: 0.6, lamp: { at: [1.7, 0.9, 0.2], size: 0.5, glow: [6, 3, 1] } };
async function run(scene: THREE.Scene, cam: THREE.PerspectiveCamera, rig: Partial<Rig>, passes: number, bounces: number) {
  const [w, h] = SCENE.size, r = new THREE.WebGLRenderer({ preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(w, h, false); const s = new THREE.Scene(); s.background = new THREE.Color(1, 1, 1);
  const t = new Tracer(r, scene, cam, () => ({ dir: new THREE.Vector3(0, 1, 0), color: new THREE.Color(1, 1, 1), power: 0, size: 5, env: cube(r, s, 64), chart: chances(new Float32Array(2048).fill(1)), gain: 1, glow: 1, ...rig })); t.bounces = bounces; await t.shoot(passes);
  const px = new Float32Array(w * h * 4); r.readRenderTargetPixels(t.picture, 0, 0, w, h, px); t.dispose(); r.dispose(); return Array.from(px);
}
const flat = (r: number, g: number, b: number, o = {}) => new THREE.MeshPhysicalMaterial({ color: new THREE.Color(r, g, b), roughness: 1, specularIntensity: 0, ...o }), put = (s: THREE.Scene, g: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); s.add(o); return o; };
/** White things in a white room must vanish: every bit of light that arrives is sent back out. */
export async function furnace(kind: 'matt' | 'mirror' | 'coat') {
  const s = new THREE.Scene(), c = new THREE.PerspectiveCamera(30, 4 / 3, 0.1, 100); s.background = new THREE.Color(0, 0, 0); c.position.set(0, 0, 6); const m = kind === 'matt' ? flat(1, 1, 1) : kind === 'mirror' ? new THREE.MeshStandardMaterial({ color: '#fff', metalness: 1, roughness: 0.1 }) : flat(1, 1, 1, { clearcoat: 1, clearcoatRoughness: 0.1 }); put(s, new THREE.SphereGeometry(1, 96, 64), m, 0, 0, 0);
  return run(s, c, {}, 64, 5);
}
export async function still(passes: number) {
  const s = new THREE.Scene(), c = new THREE.PerspectiveCamera(SCENE.cam.fov, SCENE.size[0] / SCENE.size[1], 0.1, 100); s.background = new THREE.Color(0, 0, 0); c.position.set(...(SCENE.cam.from as [number, number, number])); c.lookAt(...(SCENE.cam.to as [number, number, number])); c.updateMatrixWorld();
  const g = put(s, new THREE.PlaneGeometry(12, 12), flat(0.5, 0.5, 0.5), 0, 0, 0); g.rotation.x = -Math.PI / 2; put(s, new THREE.BoxGeometry(1, 1.4, 1), flat(0.7, 0.12, 0.08), -0.9, 0.7, -0.6); put(s, new THREE.SphereGeometry(0.5, 128, 96), new THREE.MeshStandardMaterial({ color: new THREE.Color(0.9, 0.6, 0.4), metalness: 1, roughness: 0.35 }), 0.5, 0.5, 0.5);
  const l = put(s, new THREE.PlaneGeometry(SCENE.lamp.size, SCENE.lamp.size), flat(0, 0, 0, { emissive: new THREE.Color(...(SCENE.lamp.glow as [number, number, number])) }), ...(SCENE.lamp.at as [number, number, number])); l.rotation.y = -Math.PI / 2;
  const k = SCENE.sun; return { px: await run(s, c, { dir: new THREE.Vector3(...(k.dir as [number, number, number])), color: new THREE.Color(...(k.color as [number, number, number])), power: k.power, size: k.size, gain: SCENE.sky }, passes, 5), cam: c.matrixWorld.toArray() };
}
Object.assign(window, { light: { SCENE, furnace, still } });

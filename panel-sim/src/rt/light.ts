import * as THREE from 'three';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { useSyncExternalStore } from 'react';
import { chances, cube, type Status, type Tracer } from './tracer';

/** The light in the room, shared by the quick picture and the traced one. */
export type LightKey = 'shop' | 'day' | 'dark' | 'lamps';
export interface Light {
  name: string;
  /** Direction toward the light, its colour, and how strongly it lights a surface facing it. */
  dir: [number, number, number]; color: string; power: number;
  /** Half the angle the light fills, in degrees. The sun's is 0.27; a large ceiling panel's is several. */
  size: number;
  /** Strength of the light from all round, and of the lamps on the panel, as the camera would expose for them. */
  env: number; fill: number; glow: number;
}
export const LIGHTS: Record<LightKey, Light> = {
  shop: { name: 'Workshop', dir: [-5, 11, 13], color: '#fff6ea', power: 2, size: 5, env: 0.5, fill: 0.6, glow: 1 },
  day: { name: 'Daylight', dir: [5, 8, 13], color: '#ffe9c9', power: 4.2, size: 0.27, env: 0.42, fill: 0, glow: 1 },
  dark: { name: 'Lights out', dir: [-5, 11, 13], color: '#aebcff', power: 0.14, size: 5, env: 0.07, fill: 0, glow: 160 },
  /** The Lab only: the lamps in the project, with their measured light. */
  lamps: { name: 'Your lamps', dir: [0.01, 1, 0.02], color: '#fff6ea', power: 0, size: 5, env: 0, fill: 0, glow: 1 },
};
type State = { on: boolean; light: LightKey; status: Status; done: number };
const read = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } }, save = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* private window */ } };
class Lighting {
  state: State = { on: read('dryrun.trace') === '1', light: (read('dryrun.light') as LightKey) in LIGHTS ? (read('dryrun.light') as LightKey) : 'shop', status: 'off', done: 0 }; private subs = new Set<() => void>();
  sub = (f: () => void) => { this.subs.add(f); return () => { this.subs.delete(f); }; };
  /** Keeps a 3D view in step with the settings, and the settings in step with its progress. */
  drive(s: { rays: boolean; setLight(l: LightKey): void; tracer: Tracer }) { const f = () => { s.rays = this.state.on; s.setLight(this.state.light); }, t = s.tracer; f(); t.onChange = () => { this.state = { ...this.state, status: t.status, done: Math.min(1, t.pass / t.target) }; for (const q of [...this.subs]) q(); }; const un = this.sub(f); return () => { un(); t.onChange = undefined; }; }
  set(p: Partial<Pick<State, 'on' | 'light'>>) { this.state = { ...this.state, ...p }; save('dryrun.trace', this.state.on ? '1' : '0'); save('dryrun.light', this.state.light); for (const f of [...this.subs]) f(); }
}
export const lighting = new Lighting();
export const useLighting = () => useSyncExternalStore(lighting.sub, () => lighting.state);

/** A clear sky without its sun, which is lit separately so its shadows are the right width. */
export function skyScene(dir: [number, number, number]) {
  const s = new THREE.Scene(), k = new Sky(), u = (k.material as THREE.ShaderMaterial).uniforms; k.scale.setScalar(1000); u.rayleigh.value = 0.7; u.mieCoefficient.value = 0.012; u.mieDirectionalG.value = 0.8; u.sunPosition.value.set(...dir); u.showSunDisc.value = 0; u.cloudCoverage.value = 0; s.add(k);
  // Balanced half way between sun and shade, as a camera would be, so white paint in shadow stays near white.
  const m = k.material as THREE.ShaderMaterial; m.fragmentShader = m.fragmentShader.replace('#include <tonemapping_fragment>', 'gl_FragColor.rgb = mix(vec3(dot(gl_FragColor.rgb, vec3(.2126, .7152, .0722))), gl_FragColor.rgb, .45);\n#include <tonemapping_fragment>');
  const g = new THREE.Mesh(new THREE.CircleGeometry(900, 48), new THREE.MeshBasicMaterial({ color: '#8d8a84' })); g.rotation.x = -Math.PI / 2; g.position.y = -4; s.add(g); return s;
}
/** What surrounds the scene: blurred for the quick picture; as a cube, with a chart of its bright parts, for the traced one. */
export interface Around { soft: THREE.Texture; cube: THREE.CubeTexture; chart: Float32Array; mean: number }
export class Surround {
  private made = new Map<string, Around>(); constructor(private r: THREE.WebGLRenderer) {}
  room() { return this.get('room', () => new RoomEnvironment(), 0.03); }
  sky() { return this.get('sky', () => skyScene(LIGHTS.day.dir), 0); }
  private get(k: string, f: () => THREE.Scene, blur: number): Around { let a = this.made.get(k); if (!a) { const s = f(), c = cube(this.r, s), p = new THREE.PMREMGenerator(this.r), l = survey(this.r, c); a = { soft: p.fromScene(s, blur, 0.1, 2000).texture, cube: c, chart: chances(l), mean: k === 'sky' ? l.slice(1024).reduce((x, y) => x + y, 0) / 1024 : 1 }; p.dispose(); this.made.set(k, a); } return a; }
}
export const around = (r: THREE.WebGLRenderer, soft: THREE.Texture, c: THREE.CubeTexture): Around => ({ soft, cube: c, chart: chances(survey(r, c)), mean: 1 });
/** Brightness of a cube in 64 by 32 cells of equal area, from straight down to straight up. */
function survey(r: THREE.WebGLRenderer, c: THREE.CubeTexture) {
  const t = new THREE.WebGLRenderTarget(64, 32, { type: THREE.FloatType }), s = new THREE.Scene(), m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, toneMapped: false, uniforms: { c: { value: c } }, vertexShader: 'out vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: 'in vec2 u; out vec4 o; uniform samplerCube c; void main(){ vec3 a = vec3(0.); for (int i = 0; i < 16; i++) { vec2 v = u + (vec2(i & 3, i >> 2) - 1.5) / 4. / vec2(64., 32.); float y = v.y * 2. - 1., f = (v.x - .5) * 6.2831853, q = sqrt(max(0., 1. - y * y)); a += textureLod(c, vec3(q * cos(f), y, q * sin(f)), 2.).rgb; } o = vec4(a / 16., 1.); }' }), g = new THREE.PlaneGeometry(2, 2), q = new THREE.Mesh(g, m); q.frustumCulled = false; s.add(q);
  const old = r.getRenderTarget(), px = new Float32Array(64 * 32 * 4), out: number[] = []; r.setRenderTarget(t); r.render(s, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); r.setRenderTarget(old); r.readRenderTargetPixels(t, 0, 0, 64, 32, px); t.dispose(); m.dispose(); g.dispose(); for (let i = 0; i < px.length; i += 4) out.push(0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]); return out;
}

import * as THREE from 'three';
import { atlas, build, lamps, MAT_TEXELS, OVERLAY, PAGE, pictures, survey, table, WIDE, type Geo, type Source } from './gather';
import { CLEAN, trace, VERT } from './shader';

export interface Rig { dir: THREE.Vector3; color: THREE.Color; power: number; size: number; env: THREE.CubeTexture; /** Brightness of the surroundings, cell by cell. */ chart: Float32Array; gain: number; glow: number }
export type Status = 'off' | 'no' | 'wait' | 'work' | 'done';
/** How many rows to trace next: enough to take about as long as this machine's ordinary frame, and never so few that a pass takes for ever. */
export const share = (rows: number, took: number, usual: number, height: number) => Math.max(Math.ceil(height / 40), Math.min(height * 4, Math.round(rows * Math.max(0.5, Math.min(1.6, Math.max(26, usual * 1.5) / took)))));
/** The first pass good enough to show. */
const FIRST = 4;
const floats = (d: Float32Array, w = WIDE) => { const t = new THREE.DataTexture(d, w, d.length / 4 / w, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t; };
const hash = (h: number, x: number) => { h ^= Math.round(x * 4096); h = Math.imul(h, 16777619); return (h >>> 0) ^ (h >>> 13); };
export const placeHash = (m: ArrayLike<number>) => { let h = 2166136261; for (let i = 0; i < 16; i++) h = hash(h, m[i]); return h; };
export const lookHash = (m: THREE.MeshStandardMaterial) => { let h = 2166136261; const c = m.color, e = m.emissive; if (c) h = hash(hash(hash(h, c.r), c.g), c.b); if (e) { const k = m.emissiveIntensity; h = hash(hash(hash(h, e.r * k), e.g * k), e.b * k); } h = hash(hash(hash(h, m.opacity), m.roughness ?? 0), m.map?.id ?? 0); return hash(h, m.map?.version ?? 0); };
/** Notices when something moves or changes and then settles. Things that never settle, such as a turning motor, are left at the moment they were caught. */
export class Watch {
  private seen = new Map<string, { h: number; busy: boolean; n: number }>(); private tick = 0;
  check(now: Iterable<[string, number]>) { let hit = false; this.tick++; const first = this.tick === 1; for (const [k, h] of now) { const r = this.seen.get(k); if (!r) { this.seen.set(k, { h, busy: false, n: this.tick }); if (!first) hit = true; continue; } r.n = this.tick; if (r.h !== h) { r.h = h; r.busy = true; } else if (r.busy) { r.busy = false; hit = true; } } for (const [k, r] of this.seen) if (r.n !== this.tick) { this.seen.delete(k); hit = true; } return hit; }
  reset() { this.seen.clear(); this.tick = 0; }
}

/** Draws a scene the quick way while it is moving, and traces it once it is still. */
export class Tracer {
  target = 400; status: Status = 'off'; pass = 0; onChange?: () => void; bounces = 5;
  private geo?: Geo; private src: Source[] = []; private mat?: THREE.ShaderMaterial; private show: THREE.ShaderMaterial; private quad: THREE.Mesh; private qs = new THREE.Scene(); private qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private a?: THREE.WebGLRenderTarget; private b?: THREE.WebGLRenderTarget; private tidy: [THREE.WebGLRenderTarget, THREE.WebGLRenderTarget] | null = null; private clean: THREE.ShaderMaterial; /** Smooth the noise that is left. */ smooth = true; private nextShow = 0; private usual = 17; private last = 0; private row = 0; private rows = 24; private fence: WebGLSync | null = null; private t0 = 0; private view = new THREE.Matrix4(); private seen = new THREE.Matrix4(); private still = 0; private lastCheck = 0; private lastMat = 0;
  private moves = new Watch(); private looks = new Watch(); private staleGeo = true; private staleMat = true; private pics = ''; private spots = new Map<THREE.Texture, { x: number; y: number; w: number; h: number; page: number }>(); private bg = new THREE.Color(); private own: THREE.Texture[] = []; private compiled = false; private said = ''; private chart?: Float32Array;
  /** False when this browser or graphics driver cannot do it. */
  able: boolean;
  constructor(readonly r: THREE.WebGLRenderer, readonly scene: THREE.Scene, readonly cam: THREE.PerspectiveCamera, private rig: () => Rig | null) {
    this.able = !!r.extensions.get('EXT_color_buffer_float');
    this.show = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthTest: false, depthWrite: false, uniforms: { t: { value: null }, k: { value: 1 } }, vertexShader: VERT, fragmentShader: `in vec2 vUv; layout(location = 0) out vec4 pc_fragColor;\n#define gl_FragColor pc_fragColor\nuniform sampler2D t; uniform float k; void main(){ gl_FragColor = vec4(texture(t, vUv).rgb, k);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
    this.clean = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false, uniforms: { c: { value: null }, a: { value: null }, n: { value: null }, gap: { value: 1 }, first: { value: 1 }, last: { value: 0 }, passes: { value: 1 } }, vertexShader: VERT, fragmentShader: CLEAN });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.show); this.quad.frustumCulled = false; this.qs.add(this.quad);
  }
  /** Something changed that the picture should show at once. */
  dirty(what: 'all' | 'look' = 'all') { if (what === 'all') this.staleGeo = true; this.staleMat = true; this.again(); }
  private again() { this.pass = 0; this.row = 0; this.nextShow = FIRST; if (this.fence) { (this.r.getContext() as WebGL2RenderingContext).deleteSync(this.fence); this.fence = null; } }
  private say(s: Status) { this.status = s; const k = `${s}${s === 'work' ? Math.floor(this.pass / 4) : ''}`; if (k !== this.said) { this.said = k; this.onChange?.(); } }

  /** Call in place of renderer.render. `on` asks for tracing; `busy` says the scene is meant to be moving. */
  draw(on: boolean, busy: boolean, now = performance.now()) {
    const { r, scene, cam } = this; if (!on || !this.able) { if (this.pass) this.again(); r.render(scene, cam); this.say(on ? 'no' : 'off'); return; }
    cam.updateMatrixWorld(); this.view.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); let moved = false; for (let i = 0; i < 16; i++) if (Math.abs(this.view.elements[i] - this.seen.elements[i]) > 2e-5) moved = true;
    if (moved || busy) { this.seen.copy(this.view); this.still = now; this.again(); }
    if (now - this.still < 260) { r.render(scene, cam); if (this.last) this.usual += (Math.min(1000, now - this.last) - this.usual) * 0.2; this.last = now; this.say('wait'); return; } this.last = 0;
    if (now - this.lastCheck > 180) { this.lastCheck = now; this.look(now); }
    this.prepare(); if (!this.mat || !this.compiled) { r.render(scene, cam); this.say('wait'); return; }
    if (this.pass < this.target) this.work(now); if (!this.able) return;
    // Show the picture at 4, 6, 8, 12, 16, 24 passes and so on: later passes change it less and less.
    if (this.pass >= this.nextShow) { this.present(); while (this.nextShow <= this.pass) this.nextShow += Math.max(1, 1 << (Math.floor(Math.log2(this.nextShow)) - 1)); if (this.pass < this.target) this.nextShow = Math.min(this.nextShow, this.target); } this.say(this.pass >= this.target ? 'done' : 'work');
  }
  private look(now: number) {
    const { solids, src } = survey(this.scene), it = solids.map(s => [s.o.uuid + (s.at === s.o.matrixWorld ? '' : `/${s.at.elements[12].toFixed(3)},${s.at.elements[13].toFixed(3)},${s.at.elements[14].toFixed(3)}`), placeHash(s.at.elements)] as [string, number]);
    if (this.moves.check(it)) { this.staleGeo = this.staleMat = true; this.again(); }
    if (this.looks.check(src.map(s => [s.key, lookHash(s.m)] as [string, number]))) this.staleMat = true;
    // A blinking lamp would restart the picture for ever, so changes of colour alone wait their turn.
    if (this.staleMat && this.pass && now - this.lastMat > 3000) this.again();
  }
  private prepare() {
    if (this.pass || this.row) return; const rig = this.rig(); if (!rig) return; let made = false;
    if (this.staleGeo || !this.geo) { const s = survey(this.scene); this.src = s.src; const g = build(s.solids), deep = !this.geo || stack(g) !== stack(this.geo); this.geo = g; if (!this.mat || deep) { this.material(g); made = true; } this.put('tNodes', floats(g.nodes)); this.put('tPos', floats(g.pos)); this.put('tNuv', floats(g.nuv)); this.staleGeo = false; this.staleMat = true; }
    if (this.staleMat || made) {
      const ts = pictures(this.src), k = ts.map(t => `${t.id}.${t.version}`).join(); if (k !== this.pics || made) { const at = atlas(ts), t = new THREE.DataArrayTexture(at.data, PAGE, PAGE, at.pages); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; this.put('tPic', t); this.spots = at.at; this.pics = k; }
      const m = table(this.src, this.spots), l = lamps(this.geo, m.lum); this.put('tMat', floats(m.data, MAT_TEXELS)); const bm = new Float32Array(Math.max(1, m.beams.length) * 37 * 181 * 4); m.beams.forEach((t, k) => t.forEach((v, i) => { bm[(k * 37 * 181 + i) * 4] = v; })); this.put('tBeam', floats(bm, 181)); this.put('tLamp', floats(l.data)); const u = this.mat!.uniforms; u.lampN.value = l.count; u.lampSum.value = l.total; this.staleMat = false; this.lastMat = performance.now();
    }
    const u = this.mat!.uniforms, f = this.scene.fog as THREE.Fog | null; this.cam.updateMatrixWorld(); u.camW.value.copy(this.cam.matrixWorld); u.invP.value.copy(this.cam.projectionMatrixInverse); u.tEnv.value = rig.env; if (this.chart !== rig.chart || !u.tChart.value) { this.chart = rig.chart; this.put('tChart', floats(rig.chart, 64)); } u.envGain.value = rig.gain; u.glow.value = rig.glow; u.keyDir.value.copy(rig.dir).normalize(); u.keyE.value.copy(rig.color).multiplyScalar(rig.power); u.keyCos.value = Math.cos((rig.size * Math.PI) / 180); u.bg.value.copy(this.scene.background as THREE.Color); u.fogNear.value = f ? f.near : 1e8; u.fogFar.value = f ? f.far : 2e8; u.bounces.value = this.bounces;
    // Lamps matter little under full light and are nearly everything in the dark. Shadow rays are shared out to suit.
    const pl = u.lampN.value ? (!rig.power && !rig.gain ? 1 : rig.power < 0.2 ? 0.7 : 0.1) : 0, sky = rig.gain * chartMean(rig.chart) * 3, key = rig.power; u.pLamp.value = pl; u.pSky.value = (1 - pl) * (sky + key ? Math.max(0.15, Math.min(key ? 0.75 : 1, sky / (sky + key))) : 0);
    this.size();
  }
  private put(k: string, t: THREE.Texture) { const u = this.mat!.uniforms, old = u[k].value as THREE.Texture | null; if (old) { old.dispose(); this.own = this.own.filter(x => x !== old); } u[k].value = t; this.own.push(t); }
  private material(g: Geo) {
    const names = ['tNodes', 'tPos', 'tNuv', 'tMat', 'tLamp', 'tPic', 'tChart', 'tBeam'], old = this.mat, u: Record<string, THREE.IUniform> = {}; for (const n of [...names, 'tEnv', 'prevC', 'prevA', 'prevN']) u[n] = { value: names.includes(n) ? old?.uniforms[n].value ?? null : null };
    Object.assign(u, { camW: { value: new THREE.Matrix4() }, invP: { value: new THREE.Matrix4() }, size: { value: new THREE.Vector2() }, keyDir: { value: new THREE.Vector3() }, keyE: { value: new THREE.Color() }, bg: { value: new THREE.Color() } }); for (const n of ['pass', 'lampN', 'bounces', 'lampSum', 'envGain', 'glow', 'keyCos', 'fogNear', 'fogFar', 'pLamp', 'pSky', 'still']) u[n] = { value: 0 };
    old?.dispose(); this.mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: u, vertexShader: VERT, fragmentShader: trace(stack(g)), depthTest: false, depthWrite: false, blending: THREE.NoBlending }); this.compiled = false;
    const probe = new THREE.Scene(); probe.add(new THREE.Mesh(this.quad.geometry, this.mat)); const m = this.mat; void this.r.compileAsync(probe, this.qc).then(() => { if (this.mat === m) this.compiled = true; });
  }
  private size() {
    const s = this.r.getDrawingBufferSize(new THREE.Vector2()), k = Math.min(1, Math.sqrt(2.2e6 / (s.x * s.y))), w = Math.max(1, Math.round(s.x * k)), h = Math.max(1, Math.round(s.y * k)); if (this.a?.width === w && this.a.height === h) return; this.a?.dispose(); this.b?.dispose(); const smooth = !!this.r.extensions.get('OES_texture_float_linear');
    const make = () => { const t = new THREE.WebGLRenderTarget(w, h, { count: 3, type: THREE.FloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); t.textures[1].type = t.textures[2].type = THREE.HalfFloatType; if (smooth) t.textures[0].minFilter = t.textures[0].magFilter = THREE.LinearFilter; t.scissorTest = true; return t; }; this.a = make(); this.b = make(); this.tidy?.forEach(t => t.dispose()); const plain = () => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }); this.tidy = [plain(), plain()];
  }
  /** Traces a share of the picture, then hands back so the page stays responsive. */
  private work(now: number, all = 0) {
    const gl = this.r.getContext() as WebGL2RenderingContext, a = this.a!, b = this.b!, u = this.mat!.uniforms;
    if (this.fence) { const s = gl.clientWaitSync(this.fence, 0, 0); if (s === gl.TIMEOUT_EXPIRED) return; gl.deleteSync(this.fence); this.fence = null; const ms = Math.max(1, now - this.t0); this.rows = share(this.rows, ms, this.usual, a.height); }
    this.t0 = now; let left = all || this.rows; const dbg = this.r.debug, was = dbg.onShaderError; dbg.onShaderError = () => { this.able = false; }; const old = this.r.getRenderTarget(), auto = this.r.autoClear; this.r.autoClear = false; this.quad.material = this.mat!; u.size.value.set(a.width, a.height);
    while (left > 0 && this.pass < this.target) {
      const n = Math.min(left, a.height - this.row), [from, to] = this.pass & 1 ? [b, a] : [a, b]; u.pass.value = this.pass + 1; [u.prevC.value, u.prevA.value, u.prevN.value] = from.textures; to.scissor.set(0, this.row, a.width, n); this.r.setRenderTarget(to); this.r.render(this.qs, this.qc); this.row += n; left -= n; if (this.row >= a.height) { this.row = 0; this.pass++; }
    }
    dbg.onShaderError = was; this.quad.material = this.show; this.r.setRenderTarget(old); this.r.autoClear = auto; this.fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush();
  }
  /** Traces a set number of passes at once, for tests and saved pictures. */
  async shoot(passes: number) { this.cam.updateMatrixWorld(); this.dirty(); this.prepare(); while (!this.compiled) { await new Promise(f => setTimeout(f, 20)); } this.target = passes; while (this.pass < passes) { this.work(performance.now(), this.a!.height); (this.r.getContext() as WebGL2RenderingContext).finish(); await new Promise(f => setTimeout(f)); } this.present(); }
  /** The target that holds the last whole pass. */
  get picture() { return this.pass & 1 ? this.b! : this.a!; }
  private tidied() {
    const src = this.picture.textures, t = this.tidy!, u = this.clean.uniforms, old = this.r.getRenderTarget(); u.a.value = src[1]; u.n.value = src[2]; u.passes.value = this.pass; this.quad.material = this.clean; const steps = 5;
    for (let i = 0; i < steps; i++) { u.c.value = i ? t[(i - 1) & 1].texture : src[0]; u.gap.value = 1 << i; u.first.value = i ? 0 : 1; u.last.value = i === steps - 1 ? 1 : 0; this.r.setRenderTarget(t[i & 1]); this.r.render(this.qs, this.qc); } this.r.setRenderTarget(old); return t[(steps - 1) & 1].texture;
  }
  private present() {
    const k = Math.min(1, (this.pass - FIRST + 2) / 6), { r, scene, cam } = this; if (!this.pass) return; if (k < 1) r.render(scene, cam); const auto = r.autoClear; r.autoClear = false; this.show.uniforms.t.value = this.smooth && this.pass > 1 ? this.tidied() : this.picture.textures[0]; this.show.uniforms.k.value = k; this.quad.material = this.show; r.render(this.qs, this.qc);
    if (k === 1) { const bg = scene.background, m = cam.layers.mask, sh = r.shadowMap.autoUpdate; scene.background = null; r.shadowMap.autoUpdate = false; cam.layers.set(OVERLAY); r.clearDepth(); r.render(scene, cam); cam.layers.mask = m; scene.background = bg; r.shadowMap.autoUpdate = sh; } r.autoClear = auto;
  }
  dispose() { this.again(); for (const t of this.own) t.dispose(); this.a?.dispose(); this.b?.dispose(); this.tidy?.forEach(t => t.dispose()); this.mat?.dispose(); this.clean.dispose(); this.show.dispose(); this.quad.geometry.dispose(); }
}
/** Average brightness, kept in the chart's spare channel. */
export const chartMean = (c: Float32Array) => c[2];
/** Turns the brightness of equal-area cells into a running total of chances. A tenth is spread evenly so nothing is ever missed. */
export function chances(lum: ArrayLike<number>) { const n = lum.length, d = new Float32Array(n * 4); let s = 0, c = 0; for (let i = 0; i < n; i++) s += lum[i]; for (let i = 0; i < n; i++) { const p = s > 0 ? (0.9 * lum[i]) / s + 0.1 / n : 1 / n; c += p; d[i * 4] = i === n - 1 ? 1 : c; d[i * 4 + 1] = p; d[i * 4 + 2] = s / n; } return d; }
const stack = (g: Geo) => (g.depth <= 22 ? 24 : g.depth <= 30 ? 32 : g.depth + 4);
/** A room to be lit by, as a cube whose blurred levels stand in for rough reflections. */
export function cube(r: THREE.WebGLRenderer, from: THREE.Scene | THREE.Texture, size = 256) {
  const t = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), tm = r.toneMapping; r.toneMapping = THREE.NoToneMapping;
  if (from instanceof THREE.Texture) { t.fromEquirectangularTexture(r, from); } else { const c = new THREE.CubeCamera(0.1, 2000, t); c.update(r, from); } r.toneMapping = tm; return t.texture as THREE.CubeTexture;
}

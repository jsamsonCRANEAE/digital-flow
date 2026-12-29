// Live ray tracing: every reflection, shadow and bounce of light is followed through the real model on the graphics chip.
// Hold still and the picture sharpens. Built on three-gpu-pathtracer and three-mesh-bvh (MIT), see vendor/trace.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { DETAIL, KIND } from './detail.js';
import { SEALED } from './look.js';
import { LIGHT } from './world.js';
import { wear } from './world.js';

const GOAL = 600, PIXELS = 2.2e6;

export class Trace {
  constructor(app) {
    Object.assign(this, { app, floorGain: null, on: false, state: 'off', stamp: -1, still: 0, samples: 0, blur: true });
  }

  // Can this machine do it at all?
  static able(renderer) {
    const gl = renderer.getContext();
    return !!gl.getExtension('EXT_color_buffer_float') && gl.getParameter(gl.MAX_TEXTURE_SIZE) >= 4096;
  }

  async load() {
    if (this.pt) return;
    const [{ WebGLPathTracer }, bvh] = await Promise.all([import('three-gpu-pathtracer'), import('three-mesh-bvh')]);
    this.bvh = bvh;
    const warn = console.warn;
    console.warn = () => {};                                   // the library announces a newer WebGPU version on every start
    const pt = new WebGLPathTracer(this.app.renderer);
    console.warn = warn;
    Object.assign(pt, { renderToCanvas: false, rasterizeScene: false, renderDelay: 0, fadeDuration: 0, minSamples: 0, dynamicLowRes: false, bounces: 7, transmissiveBounces: 10, filterGlossyFactor: .25, synchronizeRenderSize: true });
    pt.textureSize.set(2048, 2048);
    pt.tiles.set(3, 3);
    const m = pt._pathTracer.material;
    m.uniforms.uWear = wear;
    m.uniforms.uPix = { value: .001 };
    const put = (a, b) => { if (!m.fragmentShader.includes(a)) throw new Error('path tracer changed: ' + a); m.fragmentShader = m.fragmentShader.replace(a, b); };
    put('#define SKIP_SURFACE 0', `uniform float uWear;uniform float uPix;bool seenByCamera;\n${DETAIL}\n#define SKIP_SURFACE 0`);
    put('clearcoatNormal *= surfaceHit.side;', `clearcoatNormal *= surfaceHit.side;
      if ( vertexColor.w > 99.0 ) { if ( ! seenByCamera ) emission = vec3( 0.0 ); }        // lamps and windows are sampled as lights instead
      else if ( vertexColor.w > 0.5 ) {
        surfaceDetail( floor( vertexColor.w + 0.5 ), vertexColor.xyz, baseNormal.y, uWear, albedo.rgb, roughness, metalness, clearcoat );
        vec3 dg = surfaceSlope( floor( vertexColor.w + 0.5 ), vertexColor.xyz, uPix * surfaceHit.dist );
        dg = vec3( dg.x, dg.z, - dg.y );
        normal = normalize( normal - ( dg - dot( dg, normal ) * normal ) );
        if ( clearcoat > 0.0 ) clearcoatNormal = normal;
      }`);
    put('SurfaceRecord surf;', 'seenByCamera = state.firstRay || state.transmissiveRay;\nSurfaceRecord surf;');
    put('gl_FragColor.a *= opacity;', 'gl_FragColor.rgb = min( gl_FragColor.rgb, vec3( 14.0 ) );\ngl_FragColor.a *= opacity;');
    m.needsUpdate = true;
    if (this.app.renderer.extensions.has('OES_texture_float_linear')) for (const t of [pt._pathTracer._primaryTarget, ...pt._pathTracer._blendTargets]) t.texture.minFilter = t.texture.magFilter = THREE.LinearFilter;
    this.pt = pt;
    this.quad = new FullScreenQuad(new THREE.ShaderMaterial({
      depthTest: false, depthWrite: false, transparent: true,
      uniforms: { map: { value: null }, s: { value: 2 }, th: { value: .1 }, o: { value: 1 } },
      vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
      // edge-keeping blur that fades out as the picture cleans itself up; compares tones on a log scale so bright spots calm down
      fragmentShader: `varying vec2 u;uniform sampler2D map;uniform float s,th,o;
        vec3 L(vec3 c){return log(1.+c*4.);}
        void main(){vec2 px=1./vec2(textureSize(map,0));vec3 c=max(texture2D(map,u).rgb,0.),lc=L(c);vec3 a=c;
          if(s>.3){float w=0.;a=vec3(0.);int R=int(ceil(s*1.8));
            vec3 m=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)m+=L(max(texture2D(map,u+vec2(x,y)*px).rgb,0.));m/=9.;lc=mix(lc,m,min(1.,s*.6));
            for(int y=-R;y<=R;y++)for(int x=-R;x<=R;x++){vec2 d=vec2(x,y);vec3 q=max(texture2D(map,u+d*px).rgb,0.),e=L(q)-lc;
              float k=exp(-dot(d,d)/(2.*s*s)-dot(e,e)/(2.*th*th));a+=q*k;w+=k;}
            a=w>1e-4?a/w:c;}
          gl_FragColor=vec4(a,1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          gl_FragColor.a=o;}`
    }));
  }

  // Everything you can see, as one mesh the tracer can search
  gather() {
    const { scene, van, shop } = this.app, list = [];
    scene.updateMatrixWorld(true);
    const seen = o => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
    let slab = null;                                              // the bare floor, not the lines painted on it
    scene.traverse(o => { if (o.isMesh && o.material.name === 'g_floor') slab = o; });
    const mats = [], index = new Map();
    const swap = (o, m, ghost) => {                              // live materials to physical ones
      const key = m.uuid + (ghost ? 'g' : '');
      if (index.has(key)) return index.get(key);
      let k = 0, r;
      if (ghost) r = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(.93, .955, .97), roughness: .02, transmission: 1, ior: 1.2 });
      else if (m.name === 'g_lamp' || m.name === 'g_dim') { r = new THREE.MeshStandardMaterial({ color: 0, emissive: new THREE.Color(...LIGHT.warm), emissiveIntensity: m.name === 'g_dim' ? LIGHT.dim : LIGHT.lamp }); k = 100; }
      else if (m.name === 'g_sky') { r = new THREE.MeshStandardMaterial({ color: 0, emissive: new THREE.Color(...LIGHT.cool), emissiveIntensity: LIGHT.sky }); k = 100; }
      else if (m.name === 'g_floor' || m.name === 'g_line') { r = new THREE.MeshStandardMaterial({ map: m.emissiveMap, color: new THREE.Color().setScalar(this.floorGain ??= this.paintOf(slab, m.emissiveMap.image)), roughness: SEALED }); k = KIND.g_floor; }
      else if (['glass', 'privacy', 'lens'].includes(m.name)) r = new THREE.MeshPhysicalMaterial({ color: m.name === 'privacy' ? new THREE.Color(.30, .32, .33) : m.name === 'lens' ? new THREE.Color(.985, .985, .985) : new THREE.Color(.90, .94, .925), roughness: 0, transmission: 1, ior: 1.5 });
      else { r = m.clone(); r.onBeforeCompile = () => {}; k = m.userData.kind ?? 0; }
      if (m.name === 'chrome' || m.name === 'mirror') r.roughness = .03;
      const e = { r, k, i: mats.length };
      mats.push(r);
      index.set(key, e);
      return e;
    };
    scene.traverse(o => {
      if (!o.isMesh || !o.geometry.attributes.normal || !seen(o)) return;
      const part = o.userData.id && van.get(o.userData.id), ghost = part && part.state === 'ghost';
      if (o.userData.tool && o.userData.tool === shop.held) return;     // it follows the camera, so it would never hold still
      const m = ghost ? o.userData.base : o.material;
      if (!m.isMeshStandardMaterial && !['g_lamp', 'g_dim', 'g_sky'].includes(m.name)) return;
      if (o.isInstancedMesh) {
        const a = new THREE.Matrix4();
        for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, a); if (Math.abs(a.determinant()) > 1e-30) list.push({ o, m, ghost, M: a.clone().premultiply(o.matrixWorld) }); }
      } else list.push({ o, m, ghost, M: o.matrixWorld });
    });
    let nv = 0, ni = 0;
    for (const { o } of list) { nv += o.geometry.attributes.position.count; ni += (o.geometry.index ?? o.geometry.attributes.position).count; }
    const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), C = new Float32Array(nv * 4), U = new Float32Array(nv * 2), K = new Uint8Array(nv), I = new Uint32Array(ni);
    let v0 = 0, i0 = 0;
    const p = new THREE.Vector3(), n3 = new THREE.Matrix3();
    for (const { o, m, M, ghost } of list) {
      const g = o.geometry, a = g.attributes, e = swap(o, m, ghost), n = a.position.count, flip = M.determinant() < 0;
      n3.getNormalMatrix(M);
      for (let i = 0; i < n; i++) {
        p.fromBufferAttribute(a.position, i).applyMatrix4(M); p.toArray(P, (v0 + i) * 3);
        if (a.vp) { C[(v0 + i) * 4] = a.vp.array[i * 3]; C[(v0 + i) * 4 + 1] = a.vp.array[i * 3 + 1]; C[(v0 + i) * 4 + 2] = a.vp.array[i * 3 + 2]; } else { C[(v0 + i) * 4] = p.x; C[(v0 + i) * 4 + 1] = -p.z; C[(v0 + i) * 4 + 2] = p.y; }
        C[(v0 + i) * 4 + 3] = e.k;
        p.fromBufferAttribute(a.normal, i).applyMatrix3(n3).normalize().toArray(N, (v0 + i) * 3);
        if (a.uv) { U[(v0 + i) * 2] = a.uv.getX(i); U[(v0 + i) * 2 + 1] = a.uv.getY(i); }
      }
      K.fill(e.i, v0, v0 + n);
      const ix = g.index, c = ix ? ix.count : n;
      for (let i = 0; i < c; i += 3) {
        const q = ix ? [ix.getX(i), ix.getX(i + 1), ix.getX(i + 2)] : [i, i + 1, i + 2];
        I[i0] = v0 + q[0]; I[i0 + 1] = v0 + q[flip ? 2 : 1]; I[i0 + 2] = v0 + q[flip ? 1 : 2]; i0 += 3;
      }
      v0 += n;
    }
    const G = new THREE.BufferGeometry(), B = (a, s) => new THREE.BufferAttribute(a, s);
    G.setIndex(B(I, 1));
    G.setAttribute('position', B(P, 3)); G.setAttribute('normal', B(N, 3)); G.setAttribute('color', B(C, 4)); G.setAttribute('uv', B(U, 2)); G.setAttribute('materialIndex', B(K, 1));
    G.setAttribute('tangent', G.attributes.normal);
    return { geometry: G, materials: mats, tris: ni / 3 };
  }

  // The workshop picture holds light times paint. Find the gain that turns the floor back into paint of the right shade (14% gray).
  paintOf(o, image) {
    const c = Object.assign(document.createElement('canvas'), { width: 512, height: 512 }), g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(image, 0, 0, 512, 512);
    const d = g.getImageData(0, 0, 512, 512).data, a = o.geometry.attributes, ix = o.geometry.index, n = new THREE.Vector3(), M = new THREE.Matrix3().getNormalMatrix(o.matrixWorld);
    let sum = 0, w = 0;
    const P = [0, 1, 2].map(() => new THREE.Vector3());
    for (let i = 0; i < ix.count; i += 3) {
      const q = [ix.getX(i), ix.getX(i + 1), ix.getX(i + 2)];
      if (n.fromBufferAttribute(a.normal, q[0]).applyMatrix3(M).normalize().y < .9) continue;
      q.forEach((k, j) => P[j].fromBufferAttribute(a.position, k).applyMatrix4(o.matrixWorld));
      const area = P[1].clone().sub(P[0]).cross(P[2].clone().sub(P[0])).length(), S = 12;
      for (let u = 0; u < S; u++) for (let v = 0; v < S - u; v++) {
        const s = (u + .33) / S, t = (v + .33) / S, r = 1 - s - t, x = a.uv.getX(q[0]) * r + a.uv.getX(q[1]) * s + a.uv.getX(q[2]) * t, y = a.uv.getY(q[0]) * r + a.uv.getY(q[1]) * s + a.uv.getY(q[2]) * t;
        const k = (Math.min(511, Math.max(0, y * 512 | 0)) * 512 + Math.min(511, Math.max(0, x * 512 | 0))) * 4;
        sum += area * ((d[k + 1] / 255 + .055) / 1.055) ** 2.4; w += area;
      }
    }
    return .143 / (sum / w);
  }

  // Focus on the chosen part, or on whatever is in the middle of the view
  focus() {
    const { camera, van, free } = this.app, f = new THREE.Vector3();
    camera.getWorldDirection(f);
    if (van.selected) { const c = van.box([van.selected]).getCenter(new THREE.Vector3()).sub(camera.position).dot(f); if (c > .1) return c; }
    const r = new THREE.Raycaster();
    r.setFromCamera(new THREE.Vector2(free.w / innerWidth - 1, 1 - free.h / innerHeight), camera);
    const h = this.tree.raycastFirst(r.ray, THREE.DoubleSide);
    return h ? h.point.sub(camera.position).dot(f) : 4;
  }

  build() {
    const { geometry, materials, tris } = this.gather(), { camera, lamps, windows } = this.app;
    const bvh = new this.bvh.MeshBVH(geometry, { strategy: this.bvh.SAH, targetLeafSize: 2, indirect: true });
    this.tree = bvh;
    const stage = new THREE.Scene();
    const { studio } = this.app;
    stage.background = studio ? new THREE.Color(.16, .165, .17) : new THREE.Color(.02, .022, .025);
    stage.environment = null;
    const light = (c, power, w, h, at, to) => { const l = new THREE.RectAreaLight(new THREE.Color(...c), power, w, h); l.position.copy(at); l.lookAt(to); stage.add(l); return l; };
    for (const [c, power, w, h, at] of studio ?? []) light(c, power, w, h, new THREE.Vector3(...at), new THREE.Vector3());
    for (const [x, y, z, k] of studio ? [] : lamps) light(LIGHT.warm, LIGHT.lamp * k, LIGHT.long, LIGHT.wide, new THREE.Vector3(x, z - .02, -y), new THREE.Vector3(x, 0, -y));
    for (const [c, w, h, n] of studio ? [] : windows) { const at = new THREE.Vector3(c[0], c[2], -c[1]); light(LIGHT.cool, LIGHT.sky, w, h, at, at.clone().add(new THREE.Vector3(n[0], n[2], -n[1]))); }
    this.fill = light([1, .97, .92], 10, 1, 1, new THREE.Vector3(0, 3, 0), new THREE.Vector3());      // a soft box that follows the camera, as a photographer would carry
    this.stage = stage;
    stage.updateMatrixWorld(true);
    this.mats?.forEach(m => m.dispose());
    this.mats = materials;
    this.tris = tris;
    this.pt._updateFromResults(stage, camera, { materials, geometry, bvh, bvhChanged: true, needsMaterialIndexUpdate: true });
    this.stamp = this.app.version;
  }

  async set(on) {
    this.on = on;
    this.still = 0;
    this.samples = 0;
    if (!on) { this.state = 'off'; this.app.touch(); return; }
    this.state = 'load';
    try { await this.load(); this.state = 'wait'; } catch (e) { console.error(e); this.on = false; this.state = 'off'; this.app.ui.toast('Ray tracing could not start on this device.'); }
    this.app.touch();
    this.app.ui.draw();
  }

  view() {                                                       // the camera moved: keep the model, start the picture over
    const { camera, renderer } = this.app;
    this.pt.camera = camera;
    this.pt.updateCamera();
    const m = this.pt._pathTracer.material, s = renderer.getDrawingBufferSize(new THREE.Vector2());
    this.pt.renderScale = Math.min(1, Math.sqrt(PIXELS / (s.x * s.y)));     // very sharp screens get a slightly softer picture, much sooner
    m.uniforms.uPix.value = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / (s.y * this.pt.renderScale) / (this.app.unit ?? 1);
    const c = m.physicalCamera;
    c.bokehSize = this.blur ? 2.6 : 0;                           // a lens opening of a few millimeters, focused on what is in the middle
    c.focusDistance = this.focus();
    c.apertureBlades = 0;
    m.setDefine('FEATURE_DOF', this.blur ? 1 : 0);
    const d = c.focusDistance, at = o => new THREE.Vector3(...o).multiplyScalar(d).applyQuaternion(camera.quaternion).add(camera.position), l = this.fill;
    l.position.copy(at([.75, .55, -.10]));
    if (!this.app.studio) l.position.y = Math.min(4.4, Math.max(.15, l.position.y));
    l.lookAt(at([0, 0, -1]));
    l.width = l.height = .38 * d;
    this.stage.updateMatrixWorld(true);
    this.pt.updateLights();
  }

  // Called once per frame. Returns true when it drew the picture itself.
  frame(moving, dt) {
    if (!this.on || !this.pt || this.app.look.style !== 'photo') return false;
    const { camera, renderer } = this.app;
    if (moving) { this.still = 0; if (this.state !== 'wait') { this.state = 'wait'; this.tell(); } this.samples = 0; return false; }
    this.still += dt;
    if (this.stamp !== this.app.version) {
      if (this.still < .45) return false;
      if (this.state !== 'build') { this.state = 'build'; this.hold = 2; this.tell(); }
      if (this.hold-- > 0) return false;                        // let the message appear before the page is busy
      this.build();
      this.view();
      this.state = 'run';
    } else if (this.state !== 'run' && this.state !== 'done') {
      if (this.still < .12) return false;
      this.view();
      this.state = 'run';
    }
    if (this.state === 'run') {
      // keep each frame short: smaller tiles on slow graphics chips
      this.ms = (this.ms ?? 60) * .9 + Math.min(dt * 1000, 400) * .1;
      const t = this.pt.tiles;
      if (this.pt.samples % 1 < .001) { if (this.ms > 90 && t.x < 8) { t.addScalar(1); this.ms = 60; } else if (this.ms < 24 && t.x > 1) { t.addScalar(-1); this.ms = 40; } }
      this.pt.renderSample();
      this.samples = this.pt.samples;
      if (this.samples >= GOAL) { this.state = 'done'; }
      this.tell();
    }
    if (this.samples < 1) return false;
    this.paint(renderer);
    return true;
  }
  paint(renderer) {
    const u = this.quad.material.uniforms, n = this.samples;
    u.map.value = this.pt.target.texture;
    u.s.value = Math.max(0, 2.8 * (1 - Math.log2(n) / 9.2));
    u.th.value = .07 + .55 / Math.sqrt(n);
    u.o.value = 1;
    renderer.setRenderTarget(null);
    this.quad.render(renderer);
  }
  tell() {
    const n = Math.floor(this.samples), t = { load: 'Ray tracing: loading', wait: 'Ray tracing: hold still', build: 'Ray tracing: reading the model', run: n < 1 ? 'Ray tracing: first pass' : `Ray tracing: pass ${n} of ${GOAL}`, done: 'Ray tracing: finished' }[this.state] ?? '';
    if (t !== this.said) { this.said = t; this.app.ui.traceNote?.(t); }
  }
}

// Loads the van, the lift and the Cycles-lit workshop, and builds materials from parts.json.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DETAIL, KIND } from './detail.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const A = 'assets/';
// Blender (x back, y right, z up) to three.js (y up)
export const B = (x, y, z) => new THREE.Vector3(x, z, -y);
export const Ba = a => B(a[0], a[1], a[2]);

export async function fetchBytes(list, onProgress) {
  const got = list.map(() => 0);
  return Promise.all(list.map(async ([url], i) => {
    const r = await fetch(A + url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    if (!r.body) return new Uint8Array(await r.arrayBuffer());
    const rd = r.body.getReader(), parts = [];
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      parts.push(value);
      got[i] += value.length;
      onProgress(got.reduce((a, b) => a + b, 0));
    }
    const out = new Uint8Array(got[i]);
    let o = 0;
    for (const p of parts) { out.set(p, o); o += p.length; }
    return out;
  }));
}

const image = async (bytes, type) => createImageBitmap(new Blob([bytes], { type }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });

export async function environment(renderer, bytes) {
  const im = await image(bytes, 'image/png');
  const c = Object.assign(document.createElement('canvas'), { width: im.width, height: im.height });
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(im, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height).data, W = c.width, H = c.height;
  const lut = new Uint16Array(256), k = Math.log2(1 + 16 * 64);
  for (let i = 0; i < 256; i++) lut[i] = THREE.DataUtils.toHalfFloat((2 ** (i / 255 * k) - 1) / 64);
  const out = new Uint16Array(W * H * 4), one = THREE.DataUtils.toHalfFloat(1);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const s = (y * W + x) * 4, t = ((H - 1 - y) * W + x) * 4;
    out[t] = lut[d[s]]; out[t + 1] = lut[d[s + 1]]; out[t + 2] = lut[d[s + 2]]; out[t + 3] = one;
  }
  const tex = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.HalfFloatType);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.magFilter = tex.minFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  const pm = new THREE.PMREMGenerator(renderer);
  const env = pm.fromEquirectangular(tex).texture;
  tex.dispose();
  return env;
}

// build.sh wraps each GLB in JSON, because the published page may not load .glb files
export function parseModel(text) {
  const s = JSON.parse(new TextDecoder().decode(text)).base64;
  const bytes = Uint8Array.fromBase64?.(s) ?? Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const l = new GLTFLoader();
  l.setMeshoptDecoder(MeshoptDecoder);
  return l.parseAsync(bytes.buffer, '');
}

// ---- materials -------------------------------------------------------------------------------------------------
export const wear = { value: 0 };
export const quality = { low: false };             // phones get coarser grain and no bumps
// Remember where every vertex sits on the van at rest, so surface detail stays put when parts move
export function addPlace(mesh, M) {
  const p = mesh.geometry.attributes.position, a = new Float32Array(p.count * 3), v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(M);
    a[i * 3] = v.x; a[i * 3 + 1] = -v.z; a[i * 3 + 2] = v.y;
  }
  mesh.geometry.setAttribute('vp', new THREE.BufferAttribute(a, 3));
}
const GLASS = new Set(['privacy', 'glass', 'lens']);

function weathered(m, k, floor) {
  const clear = GLASS.has(m.name);
  m.userData.kind = k;
  m.onBeforeCompile = s => {
    s.uniforms.uWear = wear;
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${floor ? '' : 'attribute vec3 vp;\n'}varying vec3 vP;\nvarying vec3 vW;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${floor ? 'vec4 vq=modelMatrix*vec4(position,1.);vP=vec3(vq.x,-vq.z,vq.y);' : 'vP=vp;'}\nvW=mat3(modelMatrix)*normal;`);
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;\nvarying vec3 vW;\nuniform float uWear;\n' + (quality.low ? '#define LOW\n' : '') + DETAIL)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nfloat wC=1.;')
      .replace('#include <metalnessmap_fragment>', clear
        ? `#include <metalnessmap_fragment>
          float wD=clamp((smoothstep(.95,.18,vP.z+(fb(vP*5.)-.5)*.9)*uWear*.75+smoothstep(.45,.8,fb(vP*5.))*uWear*.18)*(.65+fb(vP*23.+7.)*.7),0.,.92);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.115,.088,.062),wD);diffuseColor.a=max(diffuseColor.a,wD*.8);roughnessFactor=mix(roughnessFactor,.9,wD);`
        : `#include <metalnessmap_fragment>
          surfaceDetail(${k}.,vP,normalize(vW).y,uWear,diffuseColor.rgb,roughnessFactor,metalnessFactor,wC);`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
        #ifdef USE_CLEARCOAT
        material.clearcoat*=wC;
        #endif`);
    if (!clear && !quality.low) f = f.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          {vec3 g=surfaceSlope(${k}.,vP,length(fwidth(vP))*.7);g=(viewMatrix*vec4(g.x,g.z,-g.y,0.)).xyz;normal=normalize(normal-(g-dot(g,normal)*normal));}`)
      .replace('#include <clearcoat_normal_fragment_begin>', '#ifdef USE_CLEARCOAT\nvec3 clearcoatNormal=normal;\n#endif');
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'detail-' + k + clear + !!floor;
  return m;
}

export function makeMaterials(defs, clean) {
  const out = {};
  for (const [k, d] of Object.entries(defs)) {
    const glassy = d.alpha !== undefined && d.alpha < .5;
    const phys = d.coat || glassy;
    const m = new (phys ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)({ name: k, color: new THREE.Color().setRGB(...d.c), metalness: d.m, roughness: Math.max(d.r, .04) });
    if (d.coat) { m.clearcoat = 1; m.clearcoatRoughness = .04; }
    if (d.alpha !== undefined) { m.transparent = true; m.opacity = d.alpha; m.depthWrite = d.alpha > .6; }
    if (k === 'orange' || k === 'bulb') { m.emissive.setRGB(...d.c); m.emissiveIntensity = .35; }
    if (!clean && (KIND[k] || GLASS.has(k))) weathered(m, KIND[k] ?? 0);
    out[k] = m;
  }
  return out;
}

// ---- workshop --------------------------------------------------------------------------------------------------
export async function buildRoom(gltf, jpg) {
  const im = await image(jpg, 'image/jpeg');
  const map = new THREE.Texture(im);
  map.flipY = false;                               // glTF UVs start at the top left
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  map.needsUpdate = true;
  const g = gltf.scene;
  g.traverse(o => {
    if (!o.isMesh) return;
    const n = o.material.name;
    if (n === 'g_lamp') o.material = new THREE.MeshBasicMaterial({ name: n, color: new THREE.Color(1, .98, .94).multiplyScalar(7) });
    else if (n === 'g_sky') o.material = new THREE.MeshBasicMaterial({ name: n, color: new THREE.Color(.70, .84, 1).multiplyScalar(4) });
    else {
      const r = { g_floor: .30, g_dado: .55, g_red: .35, g_blue: .4, g_steel: .45 }[n] ?? .8;
      o.material = new THREE.MeshStandardMaterial({ name: n, color: 0, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 1.5, roughness: r, metalness: 0, envMapIntensity: n === 'g_floor' ? .55 : .35 });
      if (n === 'g_floor') weathered(o.material, KIND.g_floor, true);
    }
  });
  return g;
}

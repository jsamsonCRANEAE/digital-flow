// Loads the van, the lift and the Cycles-lit workshop, and builds materials from parts.json.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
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
const WEAR = new Set(['paint', 'tan', 'privacy', 'trim', 'glass', 'alu', 'chrome', 'lens', 'black']);
const NOISE = `
varying vec3 vP;
uniform float uWear;
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
 mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return vn(p)*.5+vn(p*2.1)*.25+vn(p*4.3)*.125+vn(p*8.7)*.0625+vn(p*17.)*.0625;}`;

function weathered(m, kind) {
  m.onBeforeCompile = s => {
    s.uniforms.uWear = wear;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 vp;\nvarying vec3 vP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=vp;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + NOISE)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        float wA=min(abs(length(vP.xz-vec2(0.,.334))-.385),abs(length(vP.xz-vec2(2.9,.334))-.385));
        float n1=fb(vP*5.),n2=fb(vP*23.+7.);
        float dirt=smoothstep(.95,.18,vP.z+(n1-.5)*.9)*uWear*.75+smoothstep(.45,.8,n1)*uWear*.18;
        dirt=clamp(dirt*(.65+n2*.7),0.,.92);
        float rust=${kind === 'paint' ? `smoothstep(.42,.80,uWear)*smoothstep(.50,.66,n2*.55+n1*.35+.32*exp(-pow(wA/.045,2.))+.26*smoothstep(.40,.27,vP.z)+(uWear-.8)*.25)` : '0.'};
        float fade=${kind === 'paint' ? 'smoothstep(.95,1.5,vP.z)*uWear*(.35+.4*n1)' : '0.'};
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(dot(diffuseColor.rgb,vec3(.33)))*1.5+.06,fade*.7);
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.115,.088,.062),dirt);
        diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.17,.058,.020),vec3(.07,.026,.013),n2),rust);
        diffuseColor.a=max(diffuseColor.a,dirt*.8);
        float wK=max(max(dirt,rust),fade*.9);
        roughnessFactor=mix(roughnessFactor,.9,wK);`)
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-wK;')
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
        #ifdef USE_CLEARCOAT
        material.clearcoat*=1.-wK;
        #endif`);
  };
  m.customProgramCacheKey = () => 'wear-' + kind;
  return m;
}

export function makeMaterials(defs) {
  const out = {};
  for (const [k, d] of Object.entries(defs)) {
    const glassy = d.alpha !== undefined && d.alpha < .5;
    const phys = d.coat || glassy;
    const m = new (phys ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial)({ name: k, color: new THREE.Color().setRGB(...d.c), metalness: d.m, roughness: Math.max(d.r, .04) });
    if (d.coat) { m.clearcoat = 1; m.clearcoatRoughness = .04; }
    if (d.alpha !== undefined) { m.transparent = true; m.opacity = d.alpha; m.depthWrite = d.alpha > .6; }
    if (k === 'orange' || k === 'bulb') { m.emissive.setRGB(...d.c); m.emissiveIntensity = .35; }
    if (WEAR.has(k)) weathered(m, k === 'paint' || k === 'tan' ? 'paint' : 'other');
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
    if (n === 'g_lamp') o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .98, .94).multiplyScalar(7) });
    else if (n === 'g_sky') o.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(.70, .84, 1).multiplyScalar(4) });
    else {
      const r = { g_floor: .30, g_dado: .55, g_red: .35, g_blue: .4, g_steel: .45 }[n] ?? .8;
      o.material = new THREE.MeshStandardMaterial({ name: n, color: 0, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 1.5, roughness: r, metalness: 0, envMapIntensity: n === 'g_floor' ? .55 : .35 });
    }
  });
  return g;
}

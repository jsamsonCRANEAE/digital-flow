// Loads the van, the lift and the Cycles-lit workshop, and builds materials from parts.json.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DETAIL, KIND } from './detail.js';
import { real, ROOF, THIN } from './real.js';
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

// What the van hides from the ceiling lamps: under it, behind the bumper, deep in the engine bay. The sides still let light in, more so when it is up on the hoist
const SHADE = `
  float open=1.;
  if(uShade>0.){vec3 wn=normalize(vW)*(gl_FrontFacing?1.:-1.);open=mix(1.,mix(mix(.34,.64,smoothstep(.1,1.0,vO.y)),1.,roof(vO,wn,.30)),uShade);}
  #ifdef USE_ENVMAP
  if(THIN>0.)iblIrradiance=iblIrradiance*(1.-THIN*.35)+THIN*.8*getIBLIrradiance(-geometryNormal)*sqrt(max(diffuseColor.rgb,0.));
  #endif
  iblIrradiance*=open;radiance*=mix(open,1.,.25);
  #ifdef USE_CLEARCOAT
  clearcoatRadiance*=mix(open,1.,.35);
  #endif`;
const FLOOR = `
uniform float uMirror;uniform sampler2D tMirror,tMirrorD;uniform mat4 mMirror;uniform vec4 uMirrorK;`;
const FLOOR_BAKE = `
  {float R=.20+.42*uLift,s=roof(vO+vec3(0.,.01,0.),vec3(0.,1.,0.),R);totalEmissiveRadiance*=mix(1.,mix(.34,1.,s),uShade);
  float a=fb(vP*.7+5.),b=fb(vP*9.),c=vn(vP*vec3(210.,210.,1.))*smoothstep(.006,.001,length(fwidth(vP.xy)));totalEmissiveRadiance*=(.80+.40*a)*(.95+.10*b)*(1.-.10*c);
  // saw cuts: the slab was poured in one go and cut into fields of 2.8 by 2.6 meters, so that it cracks where nobody minds
  vec2 F=vec2(2.8,2.6),q=(fract((vP.xy-vec2(.15,1.3))/F+.5)-.5)*F,w=max(fwidth(vP.xy),vec2(1e-4)),j=(1.-smoothstep(vec2(.0022),.0022+w*1.1,abs(q)))*min(vec2(1.),.0062/w);
  totalEmissiveRadiance*=1.-.62*max(j.x,j.y);}`;
const FLOOR_SHINE = `
  if(uMirror>.5){vec4 q=mMirror*vec4(vO,1.);vec2 c=q.xy/q.w,A=vec2(float(textureSize(tMirror,0).y)/float(textureSize(tMirror,0).x),1.);
    float t=interleavedGradientNoise(gl_FragCoord.xy)*6.2832,ro=material.roughness*material.roughness*.9,far=0.;
    vec3 wn=normalize((vec4(geometryNormal,0.)*viewMatrix).xyz);c+=vec2(wn.x,wn.z)*.35/max(q.w,.6);
    for(int i=0;i<5;i++){float a=float(i)*2.39996+t;float z=texture2D(tMirrorD,c+vec2(cos(a),sin(a))*A*ro*.10*sqrt(float(i)/4.)).x;
      far+=min(uMirrorK.x*uMirrorK.y/(uMirrorK.y-z*(uMirrorK.y-uMirrorK.x))-q.w,6.);}
    far=max(far/5.,0.);float px=ro*far/(q.w+far)*uMirrorK.z,lod=max(log2(max(px,1.))-1.7,0.);vec3 m=vec3(0.);
    for(int i=0;i<18;i++){float a=float(i)*2.39996+t*1.7,r=sqrt((float(i)+.5)/18.)*px/float(textureSize(tMirror,0).y);m+=min(textureLod(tMirror,c+vec2(cos(a),sin(a))*A*r,lod).rgb,vec3(9.));}
    radiance=m/18.;}`;

function weathered(m, k, floor) {
  const clear = GLASS.has(m.name), thin = THIN[m.name] ?? 0;
  m.userData.kind = k;
  m.onBeforeCompile = s => {
    s.uniforms.uWear = wear;
    Object.assign(s.uniforms, real);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${floor ? '' : 'attribute vec3 vp;\n'}varying vec3 vP;\nvarying vec3 vW;\nvarying vec3 vO;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${floor ? 'vec4 vq=modelMatrix*vec4(position,1.);vP=vec3(vq.x,-vq.z,vq.y);' : 'vP=vp;'}\nvW=mat3(modelMatrix)*normal;\nvO=(modelMatrix*vec4(position,1.)).xyz;`);
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;\nvarying vec3 vW;\nvarying vec3 vO;\nuniform float uWear;\n' + (quality.low ? '#define LOW\n' : '') + (k === 1 ? '#define LOOKS 24\n' : '') + DETAIL)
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
    if (!quality.low) f = f.replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n' + ROOF + (floor ? FLOOR : ''))
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (floor ? FLOOR_BAKE : ''))
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n' + (floor ? FLOOR_SHINE : SHADE.replace(/THIN/g, thin.toFixed(2))));
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => 'detail-' + k + clear + !!floor + thin;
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
    if (!clean && (KIND[k] || GLASS.has(k) || THIN[k])) weathered(m, KIND[k] ?? 0);
    out[k] = m;
  }
  return out;
}

// Walls, benches, cabinets and the hoist: the baked picture has their light, this adds what a hand would feel. grain per meter, depth of the grain, blotches, how much the shine varies, bare metal
const ROOM = { g_wall: [420, .05, .06, .1, 0], g_dado: [420, .05, .10, .3, 0], g_door: [60, .05, .10, .3, 0], g_ceil: [150, .06, .06, .1, 0], g_steel: [420, .05, .16, .5, .8], g_white: [420, .03, .10, .5, 0], g_blue: [160, .035, .14, .6, 0], g_red: [160, .03, .12, .6, 0], g_wood: [90, .14, .30, .4, 0], g_box: [240, .10, .16, .1, 0], g_rubber: [300, .16, .16, .2, 0], g_dark: [420, .08, .16, .4, 0], g_truss: [200, .06, .16, .3, 0], g_yellow: [160, .06, .20, .4, 0], g_slate: [300, .035, .10, .5, 0], g_tan: [240, .05, .10, .3, 0] };
function surface(m, f, deep, blot, shine, metal) {
  if (metal) { m.metalness = 1; m.color.setScalar(.5 * metal); m.emissiveIntensity *= 1 - .55 * metal; }
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=(modelMatrix*vec4(position,1.)).xyz;');
    const G = f.toFixed(1), n = v => v.toFixed(3);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vO;\n' + DETAIL)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        float rA=fb(vO*1.3+2.),rB=fb(vO*14.);roughnessFactor=clamp(roughnessFactor*(1.+${n(shine)}*(rB*.7+rA*.6-.65)*2.),.12,1.);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        float px=length(fwidth(vO));vec3 rg=vg(vO*${G})*${n(deep)}*smoothstep(.9,.2,px*${G})+vg(vO*${n(f * .13)})*${n(deep * .5)}*smoothstep(.9,.2,px*${n(f * .13)});
        rg=(viewMatrix*vec4(rg,0.)).xyz;vec3 rN=normal;normal=normalize(normal-(rg-dot(rg,normal)*normal));`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {vec3 sky=normalize((viewMatrix*vec4(.25,.9,.35,0.)).xyz);
        totalEmissiveRadiance*=(1.-${n(blot)}*.5+${n(blot)}*(rA*.6+rB*.4))*(1.+1.6*dot(normal-rN,sky))*mix(.80,1.,smoothstep(0.,.45,vO.y+rA*.4-.12));}`);
  };
  m.customProgramCacheKey = () => 'room' + [f, deep, blot, shine];
}

// The workshop's light, as garage.py bakes it: strength of the lamps over the bay, of those toward the walls and of the sky, size of a lamp, colors
export const LIGHT = { lamp: 42, dim: 13, sky: 3.0, long: 2.34, wide: .13, warm: [1, .965, .91], cool: [.58, .75, 1] };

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
    if (n === 'g_lamp' || n === 'g_dim') o.material = new THREE.MeshBasicMaterial({ name: n, color: new THREE.Color(...LIGHT.warm).multiplyScalar(n === 'g_dim' ? 3.6 : 5.5) });
    else if (n === 'g_sky') o.material = new THREE.MeshBasicMaterial({ name: n, color: new THREE.Color(...LIGHT.cool).multiplyScalar(2.6) });
    else {
      const r = { g_floor: .30, g_line: .30, g_dado: .5, g_red: .32, g_blue: .42, g_slate: .42, g_steel: .42, g_door: .5, g_truss: .55 }[n] ?? .8, ground = n === 'g_floor' || n === 'g_line';
      o.material = new THREE.MeshStandardMaterial({ name: n, color: 0, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 1.5, roughness: r, metalness: 0, envMapIntensity: ground ? .55 : n === 'g_ceil' || n === 'g_wall' ? .12 : .35 });
      if (ground) weathered(o.material, KIND.g_floor, true);
      else if (ROOM[n] && !quality.low) surface(o.material, ...ROOM[n]);
    }
  });
  return g;
}

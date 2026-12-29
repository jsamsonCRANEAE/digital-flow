// Drawing styles: the lit workshop, a clean CAD view, an ink service manual, and a blueprint.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { real, Mirror, Haze } from './real.js';
import { quality } from './world.js';

const LINES = {
  vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
  fragmentShader: `
varying vec2 u;uniform sampler2D tN,tD,tC;uniform vec2 px;uniform float near,far,w,plan;
float dz(vec2 p){float d=texture2D(tD,p).x;return near*far/(far-d*(far-near));}
vec3 nn(vec4 a){return normalize(a.xyz*2.-1.);}
void main(){
  vec4 c=texture2D(tN,u);float z=dz(u),e=0.;vec3 n=nn(c);
  float bg=step(c.a,.0005);
  vec2 D[4];D[0]=vec2(1,0);D[1]=vec2(0,1);D[2]=vec2(.7,.7);D[3]=vec2(-.7,.7);
  for(int i=0;i<4;i++){
    vec2 o=D[i]*px*w*.5;vec4 a=texture2D(tN,u+o),b=texture2D(tN,u-o);
    float za=dz(u+o),zb=dz(u-o);
    float id=max(step(.0005,abs(a.a-c.a)),step(.0005,abs(b.a-c.a)));
    float dd=smoothstep(.006,.022,abs(za+zb-2.*z)/z);
    float nd=smoothstep(.12,.55,1.-dot(nn(a),nn(b)))*step(.0005,a.a)*step(.0005,b.a);
    e=max(e,max(id*.95,max(dd,nd*.75)));
  }
  e*=mix(1.,.55,smoothstep(3.,14.,z));
  float hot=step(.5,c.a),l=dot(n,normalize(vec3(.35,.75,.55)))*.5+.5;
  vec3 paper,col,ink;
  if(plan>1.5){                                                        // CAD: plain colors, thin dark edges, light backdrop
    paper=mix(vec3(.90,.92,.94),vec3(.60,.66,.73),smoothstep(.0,1.,u.y));ink=vec3(.07,.09,.12);
    vec4 q=texture2D(tC,u);
    col=pow(1.-exp(-1.5*max(q.rgb,0.)),vec3(1./2.2));col=max(mix(vec3(dot(col,vec3(.3,.59,.11))),col,1.28),0.);
    col=col*mix(.86,1.06,smoothstep(.1,.95,l))+paper*(1.-clamp(q.a,0.,1.));
    if(hot>.5)col=mix(col,vec3(1.,.55,.12),.55);
    gl_FragColor=vec4(mix(col,ink,e*.62),1.);return;
  }
  if(plan<.5){
    paper=vec3(.965,.962,.945);ink=vec3(.09,.10,.12);
    float t=mix(.80,1.,smoothstep(.40,.46,l))*mix(.92,1.,smoothstep(.66,.72,l));
    col=paper*t;
    vec2 q=gl_FragCoord.xy;float h=abs(fract((q.x+q.y)/(5.*w))-.5)*2.;
    col=mix(col,ink,(1.-smoothstep(.12,.34,h))*(1.-smoothstep(.20,.34,l))*.55);
    if(hot>.5)col=mix(col,vec3(.80,.16,.11),.62)*mix(.82,1.,smoothstep(.35,.6,l));
  }else{
    vec2 g=abs(fract(gl_FragCoord.xy/(26.*w))-.5);float gl=smoothstep(.485,.5,max(g.x,g.y))*.10;
    paper=vec3(.085,.24,.43)+gl;ink=vec3(.90,.95,1.);
    col=vec3(.10,.27,.47)+l*.07;
    if(hot>.5)col=mix(col,vec3(1.,.72,.35),.55);
  }
  col=mix(col,paper,bg);
  gl_FragColor=vec4(mix(col,ink,e),1.);
}`
};

export const SEALED = .13;                                          // roughness of the sealed shop floor

export class Look {
  constructor(renderer, scene, camera, van, { lamps, power, windows, floors }) {
    Object.assign(this, { renderer, scene, camera, van, style: 'photo', ao: true, shine: true, glow: true, home: scene, floors, stage: [] });
    this.mirror = new Mirror(renderer);
    this.composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }));
    this.composer.addPass(this.pass = new RenderPass(scene, camera));
    this.gtao = new GTAOPass(scene, camera, 4, 4);
    this.gtao.updateGtaoMaterial({ radius: .22, distanceExponent: 1.4, thickness: .6, scale: 1.15, samples: 12 });
    this.gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 });
    const hideClear = this.gtao._overrideVisibility, self = this;
    this.gtao._overrideVisibility = function () {      // glass, ghosts and helpers must not cast corner shading
      hideClear.call(this);
      self.scene.traverse(o => { if (o.isMesh && o.visible && o.userData.clear) { o.visible = false; this._visibilityCache.push(o); } });
    };
    this.composer.addPass(this.gtao);
    this.composer.addPass(this.haze = new Haze(this.gtao.depthTexture, lamps, power, windows));
    this.composer.addPass(this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .040, .40, 2.4));
    this.composer.addPass(new OutputPass());
    this.haze.camera = camera;
    this.idMat = new THREE.ShaderMaterial({
      side: THREE.DoubleSide, uniforms: { id: { value: 0 } },
      vertexShader: 'varying vec3 n;void main(){mat4 m=modelViewMatrix;\n#ifdef USE_INSTANCING\nm=m*instanceMatrix;\n#endif\nn=mat3(m)*normal;gl_Position=projectionMatrix*m*vec4(position,1.);}',
      fragmentShader: 'varying vec3 n;uniform float id;void main(){vec3 m=normalize(n);if(!gl_FrontFacing)m=-m;gl_FragColor=vec4(m*.5+.5,id);}'
    });
    let i = 0;
    for (const p of van.parts.values()) {
      const base = ++i / 640;
      for (const m of p.meshes) m.onBeforeRender = (r, s, c, g, mat) => {
        if (mat !== this.idMat) return;
        mat.uniforms.id.value = base + (p.state === 'hot' || p.id === van.selected ? .5 : 0);
        mat.uniformsNeedUpdate = true;
      };
    }
    for (const g of Object.values(van.lift)) g.traverse(m => {
      if (m.isMesh) m.onBeforeRender = (r, s, c, _, mat) => { if (mat === this.idMat) { mat.uniforms.id.value = 300 / 640; mat.uniformsNeedUpdate = true; } };
    });
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture: new THREE.DepthTexture(4, 4, THREE.FloatType) });
    this.rtC = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    this.plain = new Map();
    this.lines = new FullScreenQuad(new THREE.ShaderMaterial({ ...LINES, depthTest: false, depthWrite: false, uniforms: { tC: { value: this.rtC.texture }, tN: { value: this.rt.texture }, tD: { value: this.rt.depthTexture }, px: { value: new THREE.Vector2() }, near: { value: .03 }, far: { value: 60 }, w: { value: 1.5 }, plan: { value: 0 } } }));
  }

  // Point the same drawing styles at another scene (the engine bench) and back
  aim({ scene, camera, van, stage }) {
    Object.assign(this, { scene, camera, van, stage });
    this.pass.scene = this.gtao.scene = scene;
    this.pass.camera = this.gtao.camera = this.haze.camera = camera;
  }

  resize(w, h, pr) {
    this.renderer.setPixelRatio(pr);
    this.renderer.setSize(w, h, false);
    this.composer.setPixelRatio(pr);
    this.composer.setSize(w, h);
    this.mirror.resize(w * pr, h * pr);
    this.rt.setSize(Math.round(w * pr), Math.round(h * pr));
    this.rtC.setSize(Math.round(w * pr), Math.round(h * pr));
    const u = this.lines.material.uniforms;
    u.px.value.set(1 / (w * pr), 1 / (h * pr));
    this.wide = u.w.value = Math.max(1.4, pr * 1.25);
  }

  // The CAD view paints every part in its own plain color: no dirt, no grain, no shadows. Near-black parts are lifted so their edges can be seen
  colors(off) {
    const r = this.renderer, was = [], glass = off.filter(o => o.isMesh && o.userData.base?.transparent && this.van.get(o.userData.id)?.state !== 'ghost' && this.van.get(o.userData.id)?.state !== 'hidden' && o.userData.how !== 'ghost' || o.userData.how === 'glass');
    glass.forEach(o => { o.visible = true; });
    this.scene.traverse(o => {
      if (!o.isMesh || !o.visible || !o.material?.color) return;
      const m = o.material;
      let c = this.plain.get(m);
      if (!c) this.plain.set(m, c = new THREE.MeshStandardMaterial({ side: m.side, metalness: (m.metalness ?? 0) * .4, roughness: Math.max(.42, m.roughness ?? .6), transparent: m.transparent, opacity: m.opacity, depthWrite: m.depthWrite }));
      const lum = .2126 * m.color.r + .7152 * m.color.g + .0722 * m.color.b, up = Math.max(0, .085 - lum) * .9;
      c.color.setRGB(m.color.r + up, m.color.g + up, m.color.b + up * 1.12);
      was.push([o, m, o.receiveShadow]);
      o.material = c; o.receiveShadow = false;
    });
    r.setRenderTarget(this.rtC);
    r.setClearColor(0, 0);
    r.clear();
    r.render(this.scene, this.camera);
    for (const [o, m, s] of was) { o.material = m; o.receiveShadow = s; }
    glass.forEach(o => { o.visible = false; });
  }

  render() {
    const r = this.renderer, home = this.scene === this.home && this.style === 'photo';
    real.uShade.value = home ? 1 : 0;                              // the engine bench and the drawing styles get none of the garage's light
    if (!home) real.uMirror.value = 0;
    if (this.style === 'photo') {
      if (home && this.shine && !quality.low) this.mirror.render(this.scene, this.camera, this.floors); else real.uMirror.value = 0;
      for (const f of this.floors) if (f.material.name === 'g_floor' || f.material.name === 'g_line') f.material.roughness = real.uMirror.value ? SEALED : .30;      // without the mirror the room is only a coarse picture, so the floor hides it behind a softer sheen
      this.haze.enabled = this.bloom.enabled = home && this.glow;
      if (this.ao) this.composer.render();
      else r.render(this.scene, this.camera);
      return;
    }
    const off = [];
    this.scene.traverse(o => {
      if (o.isMesh && o.visible && (o.userData.gas || o.userData.stage || o.userData.how === 'ghost' || o.userData.how === 'glass' || (o.userData.id && (this.van.get(o.userData.id)?.state === 'ghost' || (o.userData.base.transparent && o.userData.base.opacity < .5))))) { o.visible = false; off.push(o); }
    });
    for (const g of this.stage) if (g.visible) { g.visible = false; off.push(g); }
    const bg = this.scene.background, auto = r.shadowMap.autoUpdate;
    this.scene.background = null;
    this.scene.overrideMaterial = this.idMat;
    r.setRenderTarget(this.rt);
    r.setClearColor(0x808080, 0);
    r.clear();
    r.render(this.scene, this.camera);
    this.scene.overrideMaterial = null;
    if (this.style === 'cad') this.colors(off);
    r.setRenderTarget(null);
    this.scene.background = bg;
    r.shadowMap.autoUpdate = auto;
    off.forEach(o => { o.visible = true; });
    const u = this.lines.material.uniforms;
    u.near.value = this.camera.near; u.far.value = this.camera.far; u.plan.value = { cad: 2, blueprint: 1 }[this.style] ?? 0;
    u.w.value = this.wide * (this.style === 'cad' ? .72 : 1);
    this.lines.render(r);
  }
}

// Light that the plain renderer leaves out: the floor mirrors the van, the ceiling lamps cannot reach under it, thin plastic lets light through,
// lamps glow and the air near them is a little hazy. Everything here can be switched off and is off on phones.
import * as THREE from 'three';
import { FullScreenQuad, Pass } from 'three/addons/postprocessing/Pass.js';

// Film-style brightness curve: half ACES, for deep color and real blacks, half AgX, which keeps black plastic parts readable in a dark engine bay
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\( vec3 color \) \{ return color; \}/,
  'vec3 CustomToneMapping( vec3 color ) { return mix( AgXToneMapping( color * 1.6 ), ACESFilmicToneMapping( color * 1.12 ), .5 ); }');

export const real = {
  uShade: { value: 1 },                                             // how much the van keeps the ceiling lights away. 0 on the engine bench
  uLift: { value: 0 },                                              // height of the hoist in meters: the higher the van, the softer its shadow
  uMirror: { value: 0 }, tMirror: { value: null }, tMirrorD: { value: null }, mMirror: { value: new THREE.Matrix4() }, uMirrorK: { value: new THREE.Vector4() }
};
export const THIN = { tank: .62, reservoir: .55, aged: .42, red: .55, amber: .6 };        // share of the light that comes through from behind

// How much of the ceiling a point can see: twelve looks (LOOKS, more on paint, where the pattern of too few would show) at the shadow map of the lamp overhead, spread over a disk held in front of the surface
export const ROOF = `
#ifndef LOOKS
#define LOOKS 12
#endif
uniform float uShade,uLift;
#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0 && defined(SHADOWMAP_TYPE_PCF)
uniform mat4 directionalShadowMatrix[NUM_DIR_LIGHT_SHADOWS];
float roof(vec3 w,vec3 n,float R){
  vec4 c=directionalShadowMatrix[0]*vec4(w+n*R,1.);vec3 X=directionalShadowMatrix[0][0].xyz*R,Z=directionalShadowMatrix[0][2].xyz*R;
  float t=interleavedGradientNoise(gl_FragCoord.xy)*6.2832,s=0.;
  for(int i=0;i<LOOKS;i++){float a=float(i)*2.39996+t,r=sqrt((float(i)+.5)/float(LOOKS));vec3 q=c.xyz+X*cos(a)*r+Z*sin(a)*r;
    s+=q.x<0.||q.x>1.||q.y<0.||q.y>1.||q.z>1.?1.:texture(directionalShadowMap[0],vec3(q.xy,q.z-.002));}
  return s/float(LOOKS);}
#else
float roof(vec3 w,vec3 n,float R){return 1.;}
#endif`;

// Second picture of the workshop, seen from below the floor. The floor shader blurs it by its own roughness and the distance to what it mirrors
export class Mirror {
  constructor(renderer) {
    this.renderer = renderer;
    this.cam = new THREE.PerspectiveCamera();
    this.cam.matrixAutoUpdate = false;
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthTexture: new THREE.DepthTexture(4, 4, THREE.FloatType) });
    real.tMirror.value = this.rt.texture; real.tMirrorD.value = this.rt.depthTexture;
  }
  resize(w, h) { this.rt.setSize(Math.max(4, Math.round(w / 2)), Math.max(4, Math.round(h / 2))); }
  render(scene, camera, hide) {
    camera.updateMatrixWorld();                                    // the camera may have moved since the last picture
    const r = this.renderer, c = this.cam, e = camera.matrixWorld.elements;
    if (e[13] < .02) { real.uMirror.value = 0; return; }
    // turn the camera over at the floor. Its picture comes out swapped left to right, so the sideways shift of the lens swaps too
    c.matrixWorld.set(-e[0], e[4], e[8], e[12], e[1], -e[5], -e[9], -e[13], -e[2], e[6], e[10], e[14], 0, 0, 0, 1);
    c.matrixWorldInverse.copy(c.matrixWorld).invert();
    c.near = camera.near; c.far = camera.far;
    c.projectionMatrix.copy(camera.projectionMatrix);
    c.projectionMatrix.elements[8] *= -1;
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    real.mMirror.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    real.uMirrorK.value.set(camera.near, camera.far, this.rt.height * camera.projectionMatrix.elements[5] / 2, 0);
    const was = hide.filter(o => o.visible);
    was.forEach(o => { o.visible = false; });
    real.uMirror.value = 0;
    r.setRenderTarget(this.rt); r.clear(); r.render(scene, c); r.setRenderTarget(null);
    was.forEach(o => { o.visible = true; });
    real.uMirror.value = 1;
  }
}

// Haze: light scattered toward the eye by the air around every lamp and window. For a small lamp in even air the sum along the line of sight has an exact answer (two arctangents)
export class Haze extends Pass {
  constructor(depth, lamps, power, windows) {
    super();
    this.quad = new FullScreenQuad(this.material = new THREE.ShaderMaterial({
      uniforms: { tDiffuse: { value: null }, tD: { value: depth }, iP: { value: new THREE.Matrix4() }, W: { value: new THREE.Matrix4() }, L: { value: lamps }, P: { value: power }, V: { value: windows }, k: { value: .00007 } },
      vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse,tD;uniform mat4 iP,W;uniform vec3 L[${lamps.length}],V[${windows.length}];uniform float P[${lamps.length}],k;
        float air(vec3 q,vec3 d,float T){float b=dot(d,q),s=inversesqrt(max(dot(q,q)-b*b,.04));return s*(atan((T+b)*s)-atan(b*s));}
        void main(){vec4 c=texture2D(tDiffuse,u);if(!(c.r+c.g+c.b<1e5))c.rgb=vec3(0.);      // a pixel without a number would spread through the glow and black out the picture
          vec4 p=iP*vec4(u*2.-1.,texture2D(tD,u).x*2.-1.,1.);p.xyz/=p.w;float T=min(length(p.xyz),14.);
          vec3 o=W[3].xyz,d=normalize(mat3(W)*p.xyz);float a=0.,b=0.;
          for(int i=0;i<${lamps.length};i++)a+=P[i]*air(o-L[i],d,T);for(int i=0;i<${windows.length};i++)b+=air(o-V[i],d,T);
          gl_FragColor=vec4(c.rgb*exp(-T*k*.35)+k*(a*vec3(1.,.97,.91)+b*.9*vec3(.78,.89,1.)),c.a);}`
    }));
  }
  render(renderer, write, read) {
    const u = this.material.uniforms;
    u.tDiffuse.value = read.texture; u.iP.value.copy(this.camera.projectionMatrixInverse); u.W.value.copy(this.camera.matrixWorld);
    renderer.setRenderTarget(this.renderToScreen ? null : write);
    this.quad.render(renderer);
  }
  dispose() { this.material.dispose(); this.quad.dispose(); }
}

// Do Unreal's materials compute the same surface as the page? The code blocks of blender/surface.py are compiled as HLSL, carried back to a browser shader by their compiled form, and run beside
// the page's own formulas on 65,536 places of the van. Needs spirv-cross (apt) and Microsoft's compiler dxc, the one Unreal uses (NuGet: Microsoft.Direct3D.DXC, also runs under Wine).
//   DXC=dxc NODE_PATH=$(npm root -g) node tests/surface.test.js
const { execFileSync, execSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const { chromium } = require('playwright');
const root = path.join(__dirname, '..'), py = k => execFileSync('python3', ['-B', path.join(root, 'blender/surface.py'), k], { encoding: 'utf8', maxBuffer: 1 << 26 });
const { nodes, wide } = JSON.parse(py('nodes')), glsl = py('glsl'), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'surface-'));
const F = n => 'float' + (n > 1 ? n : '');

// One pixel is one place: three pictures of random numbers hold place, kind, wear, direction, color, roughness ...
const GIVE = `P=(a.xyz*vec3(5.2,1.9,1.75)-vec3(1.1,.95,0.));K=floor(a.w*14.);N=normalize(b.xyz*2.-1.);W=b.w;C=c.xyz;R=c.w;M=d.x;D=d.y;S=pow(10.,-d.z*4.-1.);A=d.w;`;
const ROOMS = `A=A<.2?0.:60.+400.*A;B=.05+.1*M;F=.2*D;Q=.6*R;`;
const TESTS = {
  Surface: ['vec3 c=C;float r=R,m=M,o=1.;surfaceDetail(K,P,N.z,W,c,r,m,o);X=vec4(c,r);Y=vec4(m,0.,0.,0.);', 'X=float4(v,oRough);Y=float4(oMetal,0,0,0);'],
  Paint: ['K=1.;vec3 c=C*mix(.70,1.05,smoothstep(.05,.85,D));float r=R,m=M,o=1.;surfaceDetail(K,P,N.z,W,c,r,m,o);X=vec4(c,r);Y=vec4(m,o,0.,0.);', 'X=float4(v,oRough);Y=float4(oMetal,oCoat,0,0);', 'K=1;'],
  Slope: ['X=vec4(surfaceSlope(K,P,S),0.);Y=vec4(0.);', 'X=float4(v,0);Y=0;'],
  Flakes: ['X=vec4(surfaceSlope(K,P,S)+flakeSlope(P,S),0.);Y=vec4(0.);', 'X=float4(v,0);Y=0;'],
  Glass: [`float wD=clamp((smoothstep(.95,.18,P.z+(fb(P*5.)-.5)*.9)*W*.75+smoothstep(.45,.8,fb(P*5.))*W*.18)*(.65+fb(P*23.+7.)*.7),0.,.92);
    X=vec4(mix(C,vec3(.115,.088,.062),wD),mix(R,.9,wD));Y=vec4(max(A,wD*.8),0.,0.,0.);`, 'X=float4(v,oRough);Y=float4(oAlpha,0,0,0);'],
  Room: ['vec3 c=C;float r=R;roomDetail(vec4(A,B,F,Q),vec3(P.x,P.z,-P.y),c,r);X=vec4(c,r);Y=vec4(0.);', 'X=float4(v,oRough);Y=0;', ROOMS],
  RoomSlope: ['vec3 g=roomSlope(vec4(A,B,F,Q),vec3(P.x,P.z,-P.y),S);X=vec4(g.x,-g.z,g.y,0.);Y=vec4(0.);', 'X=float4(v,0);Y=0;', ROOMS]
};
const hl = s => s.replace(/\bvec(\d)/g, 'float$1').replace(/\bfloat3\((\.[\d]+)\)/g, '((float3)$1)');
const VARS = 'vec3 P,N,C;float K,W,R,M,D,S,A,B,F,Q;B=F=Q=0.;';

function unreal(name, spoil = x => x) {                                             // the way Unreal wraps a Custom node: a function whose inputs and further results are its parameters
  const n = nodes[name], w = [], t = path.join(dir, name);
  const sig = [...n.inputs.map(i => `${F(wide[i] ?? 1)} ${i}`), ...n.more.map(m => `inout float ${m}`)].join(',');
  fs.writeFileSync(t + '.hlsl', `Texture2D<float4> t0:register(t0);Texture2D<float4> t1:register(t1);Texture2D<float4> t2:register(t2);Texture2D<float4> t3:register(t3);
${F(n.size)} CustomExpression0(${sig}){\n${spoil(n.code)}\n}
void main(float4 fc:SV_Position,out float4 X:SV_Target0,out float4 Y:SV_Target1){int3 q=int3(fc.xy,0);float4 a=t0.Load(q),b=t1.Load(q),c=t2.Load(q),d=t3.Load(q);
${hl(VARS + GIVE + (TESTS[name][2] ?? ''))}
${n.more.map(m => `float ${m}=0;`).join('')}${F(n.size)} v=CustomExpression0(${[...n.inputs, ...n.more].join(',')});${TESTS[name][1]}}`);
  execSync(`${process.env.DXC ?? 'dxc'} -spirv -T ps_6_6 -E main ${name}.hlsl -Fo ${name}.spv`, { cwd: dir, stdio: 'pipe' });
  return execFileSync('spirv-cross', ['--version', '300', '--es', t + '.spv'], { encoding: 'utf8' });
}
const page = name => `#version 300 es\nprecision highp float;precision highp int;uniform highp sampler2D t0,t1,t2,t3;layout(location=0) out vec4 X;layout(location=1) out vec4 Y;
${glsl}
void main(){ivec2 q=ivec2(gl_FragCoord.xy);vec4 a=texelFetch(t0,q,0),b=texelFetch(t1,q,0),c=texelFetch(t2,q,0),d=texelFetch(t3,q,0);${VARS}${GIVE}${TESTS[name][2]?.replace('K=1;', 'K=1.;') ?? ''}{${TESTS[name][0].replace(/\bvec3 c=/, 'vec3 c_=').replace(/([,(])c([,)])/g, '$1c_$2')}}}`;

(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  await p.evaluate(() => {
    const N = 256, g = window.g = Object.assign(document.createElement('canvas'), { width: N, height: N }).getContext('webgl2');
    if (!g.getExtension('EXT_color_buffer_float')) throw Error('no float pictures');
    let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 4; i++) {
      g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, g.createTexture());
      g.texImage2D(g.TEXTURE_2D, 0, g.RGBA32F, N, N, 0, g.RGBA, g.FLOAT, Float32Array.from({ length: N * N * 4 }, rnd));
      g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.NEAREST); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.NEAREST);
    }
    g.activeTexture(g.TEXTURE8); g.bindFramebuffer(g.FRAMEBUFFER, g.createFramebuffer());
    for (let i = 0; i < 2; i++) { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, g.RGBA32F, N, N); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0 + i, g.TEXTURE_2D, t, 0); }
    g.drawBuffers([g.COLOR_ATTACHMENT0, g.COLOR_ATTACHMENT1]); g.viewport(0, 0, N, N);
    window.run = fs => {
      const pr = g.createProgram();
      for (const [t, src] of [[g.VERTEX_SHADER, '#version 300 es\nvoid main(){gl_Position=vec4(vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.),0.,1.);}'], [g.FRAGMENT_SHADER, fs]]) {
        const sh = g.createShader(t); g.shaderSource(sh, src); g.compileShader(sh);
        if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(sh));
        g.attachShader(pr, sh);
      }
      g.linkProgram(pr); if (!g.getProgramParameter(pr, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(pr));
      g.useProgram(pr);
      for (let i = 0, n = g.getProgramParameter(pr, g.ACTIVE_UNIFORMS); i < n; i++) { const u = g.getActiveUniform(pr, i); g.uniform1i(g.getUniformLocation(pr, u.name), +u.name.match(/t([0-3])/)[1]); }
      g.clearColor(7, 7, 7, 7); g.clear(g.COLOR_BUFFER_BIT); g.drawArrays(g.TRIANGLES, 0, 3);     // wiped first: a shader that draws nothing must not pass on what the last one left
      return [0, 1].map(i => { const o = new Float32Array(N * N * 4); g.readBuffer(g.COLOR_ATTACHMENT0 + i); g.readPixels(0, 0, N, N, g.RGBA, g.FLOAT, o); return o; });
    };
    window.compare = (x, y) => {
      const A = run(x), B = run(y); let worst = 0, off = 0, bad = 0, lo = 1e9, hi = -1e9;
      A.forEach((a, k) => a.forEach((v, i) => { const d = Math.abs(v - B[k][i]); if (!(d < 1e9)) bad++; worst = Math.max(worst, d); if (d > 1 / 512) off++; lo = Math.min(lo, v); hi = Math.max(hi, v); }));
      return { worst, off, bad, span: [lo, hi] };
    };
  });
  let fail = 0;
  for (const name of Object.keys(TESTS)) {
    const r = await p.evaluate(([x, y]) => compare(x, y), [page(name), unreal(name)]);
    const ok = !r.bad && r.off <= 60 && r.span[1] > r.span[0];     // a grain of noise can land on the other side of a cell edge by rounding: at most 60 of half a million numbers
    fail += !ok;
    console.log(`${ok ? 'ok   ' : 'FAIL '} ${name}: largest difference ${r.worst.toExponential(1)}, ${r.off} of 524288 numbers off by more than half a step of 8-bit color, values ${r.span.map(v => v.toFixed(3)).join(' to ')}`);
  }
  const r = await p.evaluate(([x, y]) => compare(x, y), [page('Surface'), unreal('Surface', x => x.replace('p*23.+7.', 'p*23.+7.01'))]);
  const seen = r.off > 1000;                                      // the test has to notice a grain that is moved by half a millimeter
  fail += !seen;
  console.log(`${seen ? 'ok   ' : 'FAIL '} a small error put in on purpose is noticed: ${r.off} numbers off, largest ${r.worst.toFixed(3)}`);
  await b.close();
  fs.rmSync(dir, { recursive: true });
  console.log(fail ? `${fail} failed` : `${Object.keys(TESTS).length + 1} of ${Object.keys(TESTS).length + 1} passed`);
  process.exit(fail ? 1 : 0);
})();

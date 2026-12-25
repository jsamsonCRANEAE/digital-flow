// A noren, the split curtain in a workshop doorway. Each cloth is a menu item: dyed indigo, the words left white by rice paste, a line of sashiko stitching that turns gold when you reach for it.
import * as THREE from 'three';

const VERT = `uniform float uT, uPh, uSel, uOpen, uSide, uW, uH; varying vec2 vUv; varying vec3 vP;
void main() { vUv = uv; float d = 1. - uv.y, x = position.x; vec3 p = position;
  float gather = smoothstep(0., 1., uOpen);
  float fold = sin(x / uW * 11. + uPh) * .020 + sin(x / uW * 23. + uPh * 2.3 + uT * .5) * .006;
  p.z += fold * (.25 + .75 * d) * (1. + gather * 5.) * uW * 2.;
  p.z += (sin(uT * .8 + uPh + d * 2.2) * .035 + sin(uT * 1.7 + uPh * 3. + x * 3.) * .010) * d * d * uH;
  float hand = exp(-pow(x / uW * 2.1, 2.) - pow((d - .62) * 2.2, 2.));
  p.z -= uSel * hand * .26 * uH; p.y += uSel * hand * d * .05 * uH; p.z -= uSel * d * d * .05 * uH;
  p.x = mix(p.x, uSide * uW * .5 + p.x * .22, gather) + uSide * gather * d * .12 * uW + sin(uT * .6 + uPh) * d * d * .012 * uH;
  p.y += gather * d * .06 * uH;
  vec4 q = modelMatrix * vec4(p, 1.); vP = q.xyz; gl_Position = projectionMatrix * viewMatrix * q; }`;
const FRAG = `uniform sampler2D uInk; uniform float uSel, uPh, uFade; uniform vec2 uPx; varying vec2 vUv; varying vec3 vP;
float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
void main() { vec3 N = normalize(cross(dFdx(vP), dFdy(vP))); if (N.z < 0.) N = -N; vec2 c = vUv * uPx;
  vec4 ink = texture2D(uInk, vUv);
  float slub = n(vec2(c.x * .09 + uPh * 9., c.y * .9)) * .5 + n(vec2(c.x * .9, c.y * .07 + uPh * 5.)) * .5, thread = (sin(c.x * 2.4) * .5 + .5) * .06 + (sin(c.y * 2.4) * .5 + .5) * .06;
  float vat = n(vUv * vec2(3., 4.) + uPh * 3.);                                   // the dye never takes evenly
  vec3 ai = mix(vec3(.050, .070, .150), vec3(.098, .132, .262), vat * .55 + slub * .45) * (.90 + thread);
  vec3 white = vec3(.93, .90, .82) * (.86 + slub * .16);
  vec3 col = mix(ai, white, ink.r * (.93 + slub * .07));
  float stitch = ink.g; col = mix(col, mix(vec3(.42, .49, .72), vec3(1., .78, .36), uSel), stitch);
  float key = clamp(dot(N, normalize(vec3(-.55, .45, .8))), 0., 1.), rim = pow(1. - abs(N.z), 2.);
  float lit = .30 + 1.02 * key; col *= lit; col += vec3(.95, .62, .34) * .045 * (1. - ink.r) * (1. - vUv.y) + rim * vec3(.10, .13, .25);
  col *= 1. + uSel * .28; float edge = smoothstep(0., .012, min(vUv.x, 1. - vUv.x)); col *= .72 + .28 * edge;
  gl_FragColor = vec4(pow(col, vec3(1. / 1.12)), uFade); }`;

// The words, painted once: red channel is the paste-resist lettering, green the stitches
function paint([ja, en], W, H) { const k = Math.min(2, devicePixelRatio || 1), c = document.createElement('canvas'); c.width = W * k; c.height = H * k; const g = c.getContext('2d'); g.scale(k, k); g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  g.strokeStyle = '#0f0'; g.lineWidth = 2.4; g.lineCap = 'round'; g.setLineDash([9, 8]); g.strokeRect(13, 26, W - 26, H - 42);
  const s = Math.min(W * .5, H * .27); g.setLineDash([]); g.fillStyle = '#f00'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `700 ${s}px "Shippori Mincho", serif`; const L = [...ja], y0 = H * .42 - (L.length - 1) * s * .54; L.forEach((q, i) => g.fillText(q, W / 2, y0 + i * s * 1.08));
  let f = Math.min(27, W * .13); g.font = `500 ${f}px "Zen Kaku Gothic New", sans-serif`; while (g.measureText(en).width > W - 48 && f > 12) g.font = `500 ${--f}px "Zen Kaku Gothic New", sans-serif`; g.fillText(en, W / 2, H * .83);
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t; }

export function noren(canvas, words) {
  const R = new THREE.WebGLRenderer({canvas, alpha: true, antialias: true, powerPreference: 'high-performance'}), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 1, 9000); R.setClearColor(0, 0);
  let cloth = [], W = 0, H = 0, box = [], sel = -1, open = 0, goal = 0, t = Math.random() * 60, tall = 0;
  function hang() { W = innerWidth; H = innerHeight; R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.setSize(W, H, false); cam.aspect = W / H; const D = H / 2 / Math.tan(12 * Math.PI / 180); cam.position.z = D; cam.far = D * 3; cam.near = D / 9; cam.updateProjectionMatrix();
    for (const c of cloth) { scene.remove(c); c.geometry.dispose(); c.material.uniforms.uInk.value.dispose(); c.material.dispose(); }
    const n = words.length, gap = Math.max(4, W * .004), over = W * .012, w = (W + 2 * over - gap * (n - 1)) / n, top = Math.max(58, H * .085); tall = Math.min(H * .60, w * 2.5); box = [];
    cloth = words.map((q, i) => { const m = new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: FRAG, transparent: true, side: THREE.DoubleSide, uniforms: {uT: {value: t}, uPh: {value: i * 1.7 + .4}, uSel: {value: 0}, uOpen: {value: open}, uSide: {value: i < (n - 1) / 2 ? -1 : 1}, uW: {value: w}, uH: {value: tall}, uInk: {value: paint(q, w, tall)}, uPx: {value: new THREE.Vector2(w, tall)}, uFade: {value: 1}}});
      const g = new THREE.PlaneGeometry(w, tall, 40, 36); g.translate(0, -tall / 2, 0); const o = new THREE.Mesh(g, m); o.frustumCulled = false; const x = -W / 2 - over + w / 2 + i * (w + gap); o.position.set(x, H / 2 - top, 0); scene.add(o); box.push([x + W / 2 - w / 2, top, w, tall]); return o; }); }
  return {
    get box() { return box; }, get tall() { return tall; }, get open() { return open; }, hang, words(w) { words = w; hang(); }, pick(i) { sel = i; }, part(v) { goal = v ? 1 : 0; }, now(v) { open = goal = v ? 1 : 0; },
    frame(dt) { if (innerWidth !== W || innerHeight !== H) { hang(); this.moved?.(); } t += dt; open += Math.sign(goal - open) * Math.min(Math.abs(goal - open), dt / (goal ? .85 : .6)); const e = 1 - Math.exp(-dt * 7), n = cloth.length;
      cloth.forEach((c, i) => { const u = c.material.uniforms; u.uT.value = t; u.uSel.value += ((i === sel && !goal ? 1 : 0) - u.uSel.value) * e; const s = open * open * (3 - 2 * open); u.uOpen.value = s; const far = i < (n - 1) / 2 ? -1 : 1, rank = far < 0 ? i : n - 1 - i; c.position.x += (box[i][0] - W / 2 + box[i][2] / 2 + far * s * (W * .16 + rank * box[i][2] * .92) - c.position.x); u.uFade.value = 1 - Math.max(0, open - .72) / .28; });
      R.render(scene, cam); },
    end() { R.dispose(); }
  };
}

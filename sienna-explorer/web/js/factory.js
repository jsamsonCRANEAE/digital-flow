// The factory: your van as blocks, going down an assembly line in a hall lit in Cycles.
// Every position is a plain function of the clock, so the line can be slowed, stopped or played from any moment and always looks the same.
// Inside `root` everything uses the van's axes: x to the rear, y to the passenger side, z up. Vans travel toward -x.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { fetchBytes, parseModel, B } from './world.js';
import { h, $ } from './ui.js';

const P = 7.5, TAKT = 9, MOVE = 2.7, MID = 1.5;                       // length of a station, seconds a van spends at each, seconds of that on the move, middle of the van behind its front axle
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
const ease = t => { t = clamp(t); return t * t * t * (t * (6 * t - 15) + 10); };
const span = (w, a, b) => ease((w - a) / (b - a));
const hash = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const X = k => -k * P + P / 2;                                       // middle of station k
const M4 = THREE.Matrix4, V3 = THREE.Vector3;

export const STATIONS = [
  ['Press shop', 'A press stamps flat steel sheet into body panels.'],
  ['Body weld', 'Robots spot-weld the floor, sides, front and roof into one shell.'],
  ['Doors and hood', 'Doors, hood and hatch are hung, so they get painted with the body.'],
  ['Paint', 'Primer goes on as the body rolls in. Then the paint arch sweeps over it in the color that van was ordered in.'],
  ['Cabin', 'The doors come off again so people can reach in. Dash, carpet, wiring and the engine bay parts go in.'],
  ['Engine and underbody', 'The body is lifted. Engine, transmission, suspension, exhaust and tank come up from below as one load.'],
  ['Glass and seats', 'A robot sets the windshield. The seats go in through the open doorways.'],
  ['Wheels and bumpers', 'Wheels, bumpers, lamps, mirrors and the roof rack go on.'],
  ['Doors back, first start', 'The same doors return to the same van. Fluids go in and the engine runs for the first time.'],
  ['Roller test', 'The wheels turn on rollers while speed, brakes and lights are checked.'],
  ['Water test', 'Jets spray the body from every side to find leaks. Then the van drives out.']
];
const NS = STATIONS.length, NC = NS + 1;                              // the last beat is driving out of the hall
const COATS = [[[.215, .010, .006], [.350, .305, .225]], [[.72, .72, .70]], [[.46, .47, .48]], [[.018, .045, .12]], [[.215, .010, .006]], [[.018, .075, .045]], [[.36, .31, .235]]];

// ---- blocks --------------------------------------------------------------------------------------------------------
// Turn filled cells into as few flat rectangles as possible. cells: [x, y, z, color index]; tones: [r, g, b, kind], kind 1 takes the van's color, 2 its lower color, 3 the color inside the body, 4 shows its own color once painted, 5 is fitted after paint
function mesh(cells, tones, cell, off = [0, 0, 0]) {
  const map = new Map(), key = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + z + 512, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const c of cells) { map.set(key(c[0], c[1], c[2]), c[3] + 1); for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], c[a]); hi[a] = Math.max(hi[a], c[a]); } }
  const pos = [], nor = [], col = [], idx = [], q = [0, 0, 0];
  for (let d = 0; d < 3; d++) {
    const u = (d + 1) % 3, v = (d + 2) % 3, W = hi[u] - lo[u] + 1, H = hi[v] - lo[v] + 1, m = new Int16Array(W * H);
    for (const s of [1, -1]) for (let k = lo[d]; k <= hi[d]; k++) {
      for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
        q[d] = k; q[u] = lo[u] + i; q[v] = lo[v] + j;
        const c = map.get(key(q[0], q[1], q[2])) ?? 0;
        q[d] = k + s;
        m[j * W + i] = c && !map.has(key(q[0], q[1], q[2])) ? c : 0;
      }
      for (let j = 0; j < H; j++) for (let i = 0; i < W;) {
        const c = m[j * W + i];
        if (!c) { i++; continue; }
        let w = 1, t = 1;
        while (i + w < W && m[j * W + i + w] === c) w++;
        grow: for (; j + t < H; t++) for (let n = 0; n < w; n++) if (m[(j + t) * W + i + n] !== c) break grow;
        for (let a = 0; a < t; a++) for (let n = 0; n < w; n++) m[(j + a) * W + i + n] = 0;
        const b = pos.length / 3, tone = tones[c - 1];
        for (const [x, y] of [[0, 0], [w, 0], [w, t], [0, t]]) {
          q[d] = k + (s > 0 ? 1 : 0); q[u] = lo[u] + i + x; q[v] = lo[v] + j + y;
          pos.push(q[0] - off[0], q[1] - off[1], q[2] - off[2]);
          nor.push(d === 0 ? s : 0, d === 1 ? s : 0, d === 2 ? s : 0);
          col.push(...tone);
        }
        s > 0 ? idx.push(b, b + 1, b + 2, b, b + 2, b + 3) : idx.push(b, b + 2, b + 1, b, b + 3, b + 2);
        i += w;
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pos).map(x => x * cell), 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(nor), 3));
  g.setAttribute('tone', new THREE.BufferAttribute(new Float32Array(col), 4));
  g.setIndex(idx);
  return g;
}
// Cells of plain boxes, for the machines: [x0, y0, z0, x1, y1, z1, color index] in cells
function boxes(list) {
  const m = new Map();
  for (const [a, b, c, d, e, f, k] of list) for (let x = a; x < d; x++) for (let y = b; y < e; y++) for (let z = c; z < f; z++) m.set(x + ',' + y + ',' + z, [x, y, z, k]);
  return [...m.values()];
}

// One material for every block: a fine bevel on each cell and a slightly different tone from cell to cell. It fades with distance, so far vans stay calm
function blockMaterial(cell, painted) {
  const m = new THREE.MeshStandardMaterial({ roughness: .5, metalness: .05, envMapIntensity: .9 });
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 tone;\n${painted ? 'attribute vec3 iA,iB,iT;varying vec3 vA,vB,vT;' : ''}\nvarying vec4 vTone;varying vec3 vL,vM;varying float vX;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvTone=tone;vL=position/${cell.toFixed(4)};vM=normal;vX=(modelMatrix*instanceMatrix*vec4(position,1.)).x;${painted ? 'vA=iA;vB=iB;vT=iT;' : ''}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec4 vTone;varying vec3 vL,vM;varying float vX;\n${painted ? 'varying vec3 vA,vB,vT;' : ''}\nfloat hh(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}`)
      .replace('#include <color_fragment>', `
        vec3 id=floor(vL-vM*.5);float r1=hh(id);vec3 base=vTone.rgb;float shine=0.;
        ${painted ? `if(vTone.a>4.5&&vT.y<900.||r1>vT.z)discard;
        if(vTone.a>.5){
          float x=vX+(r1-.5)*.22;vec3 steel=vec3(.40,.415,.43)*(.92+.16*r1);bool coat=x<vT.y;float k=vTone.a;
          base=coat?(k<1.5?vA:k<2.5?vB:k<3.5?vA*.72:base):x<vT.x?vec3(.50,.51,.50):steel;shine=coat?(k<2.5?1.:0.):x<vT.x?0.:.6;
        }` : ''}
        vec3 e3=abs(fract(vL)-.5)*(1.-abs(vM));float w=max(length(fwidth(vL)),.0001),near=smoothstep(.55,.12,w);
        float edge=smoothstep(.5-max(.075,w),.5,max(e3.x,max(e3.y,e3.z)));
        diffuseColor.rgb=base*(1.+(r1-.5)*.13*near)*(1.-.30*edge*near);`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.22,shine);')
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>\n${painted ? 'if(vTone.a>.5&&vX>vT.y&&vX>vT.x)metalnessFactor=.55;' : ''}`);
  };
  m.customProgramCacheKey = () => `block${cell}${!!painted}`;
  return m;
}

export class Factory {
  constructor(app) {
    Object.assign(this, { app, on: false, state: 'off', t: 0, speed: 1, playing: !calm, ride: null, view: 'line', dirty: 3, fly: null, tour: 0 });
    this.camera = new THREE.PerspectiveCamera(46, 1, .1, 160);
  }

  async start() {
    if (this.state !== 'off') return;
    this.state = 'load';
    try {
      const [van, hall, light] = await fetchBytes([['factory_van.json'], ['hall.json'], ['hall.jpg']], () => {});
      const im = await createImageBitmap(new Blob([light], { type: 'image/jpeg' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
      this.build(JSON.parse(new TextDecoder().decode(van)), await parseModel(hall), im);
      this.state = 'ready';
    } catch (e) { console.error(e); this.state = 'off'; this.failed = e.message; }
    if (this.app.ui.tab === 'factory') { this.enter(); this.app.ui.draw(); }
  }

  // ---- the hall ------------------------------------------------------------------------------------------------------
  hall(gltf, im) {
    const map = new THREE.Texture(im), g = new THREE.Group(), n = NS + 2, m = new M4(), mats = {};
    map.flipY = false; map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; map.needsUpdate = true;
    const rough = { h_floor: .26, h_duct: .4, h_steel: .5, h_red: .35, h_blue: .35, h_green: .35, h_yellow: .4, h_white: .45 };
    const mat = k => mats[k] ??= k === 'h_lamp' || k === 'h_tube' ? new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .985, .95).multiplyScalar(k === 'h_lamp' ? 9 : 6) })
      : k === 'h_sky' ? new THREE.MeshBasicMaterial({ color: new THREE.Color(.74, .86, 1).multiplyScalar(3.2) })
      : new THREE.MeshStandardMaterial({ color: 0, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 1.5, roughness: rough[k] ?? .8, metalness: 0, envMapIntensity: k === 'h_floor' ? .75 : .3 });
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse(o => {
      if (!o.isMesh) return;
      let top = o; while (top.parent !== gltf.scene) top = top.parent;
      const k = top.name, q = new THREE.InstancedMesh(o.geometry, mat(o.material.name), k.startsWith('end') ? 1 : n);
      if (k.startsWith('end')) q.setMatrixAt(0, m.makeTranslation(k.startsWith('end_in') ? 2 * P : -NS * P, 0, 0));
      else for (let i = 0; i < n; i++) q.setMatrixAt(i, m.makeTranslation((1 - i) * P, 0, 0));
      q.frustumCulled = false;
      g.add(q);
    });
    return g;
  }

  build(van, gltf, im) {
    const { app } = this, scene = this.scene = new THREE.Scene(), root = this.root = new THREE.Group();
    root.rotation.x = -Math.PI / 2;
    const hall = this.hall(gltf, im);
    // what the paint and the floor mirror is the hall itself, seen from beside the line
    const pm = new THREE.PMREMGenerator(app.renderer), eye = new THREE.Scene();
    eye.add(hall); hall.position.set(4 * P - 1, -1.3, 1.2);
    scene.environment = pm.fromScene(eye, 0, .1, 120).texture;
    pm.dispose();
    hall.position.set(0, 0, 0);
    scene.background = new THREE.Color(.55, .60, .66);
    scene.fog = new THREE.Fog(new THREE.Color(.50, .54, .58), 45, 210);
    const sun = new THREE.DirectionalLight(0xfffaf0, 1.5), fill = new THREE.HemisphereLight(0xf4f7ff, 0x6b6a66, 1.0);
    sun.position.set(2, 10, 5);
    scene.add(hall, root, sun, fill);

    // the van, in the loads the line fits
    const raw = {}, body = /^(shell|doors_|hood|hatch)/, own = { paint: 1, tan: 2, paint_in: 3, primer: 3 }, late = /glass|privacy|trim|cloth|plastic|white|lens|chrome|mirror/;
    const loose = van.mats.map(([k, r, g, b]) => [r, g, b, own[k] ?? 0]), fixed = van.mats.map(([k, r, g, b]) => [r, g, b, own[k] ?? (late.test(k) ? 5 : 4)]), isBody = new Set();
    for (const [g, s] of Object.entries(van.groups)) {
      const a = Uint8Array.from(atob(s), c => c.charCodeAt(0));
      raw[g] = Array.from({ length: a.length / 4 }, (_, i) => [a[i * 4] - van.off[0], a[i * 4 + 1] - van.off[1], a[i * 4 + 2] - van.off[2], a[i * 4 + 3]]);
      if (body.test(g)) isBody.add(g);
    }
    const split = (g, f) => { for (const c of raw[g]) { const k = f(c); (raw[k] ??= []).push(c); if (isBody.has(g)) isBody.add(k); } delete raw[g]; };
    split('shell', ([x, y, z]) => z <= 8 && Math.abs(y + .5) < 14 ? 'floor' : z >= 24 ? 'roof' : y >= 10 ? 'side_r' : y <= -11 ? 'side_l' : x < 20 ? 'front' : 'back');
    split('trim', ([x, , z]) => x < 8 && z < 17 ? 'trim_f' : x > 57 && z < 16 ? 'trim_b' : 'trim_t');
    split('lamps', ([x]) => x < 20 ? 'lamps_f' : 'lamps_b');
    this.block = blockMaterial(van.cell, true);
    this.group = {};
    for (const [g, c] of Object.entries(raw)) {
      const geo = mesh(c, isBody.has(g) ? fixed : loose, van.cell), wheel = /^wheel_/.test(g);
      if (wheel) { geo.computeBoundingBox(); const m = geo.boundingBox.getCenter(new V3()); geo.translate(-m.x, -m.y, -m.z); this.hub ??= {}; this.hub[g] = m; }
      this.group[g] = this.inst(geo, this.block, NC, true);
    }
    this.machines(van.cell);
    this.signs();
    this.effects();

    this.orbit = new OrbitControls(this.camera, app.renderer.domElement);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: .08, minDistance: 2.2, maxDistance: 40, maxPolarAngle: 1.52, enabled: false, zoomSpeed: .9, enablePan: true });
    this.orbit.addEventListener('start', () => { this.fly = null; if (this.view === 'line') { this.view = 'free'; this.app.ui.draw(); } });
    this.resize();
    this.go('line', true);
    this.place();
  }

  inst(geo, mat, n, painted) {
    if (painted) { geo.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute('iT', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3)); }
    const q = new THREE.InstancedMesh(geo, mat, n);
    q.frustumCulled = false;
    this.root.add(q);
    return q;
  }

  // ---- machines ------------------------------------------------------------------------------------------------------
  machines(c) {
    const T = [[.80, .33, .03, 0], [.045, .05, .055, 0], [.42, .44, .46, 0], [.80, .52, .04, 0], [.05, .20, .24, 0], [.80, .80, .78, 0], [.60, .03, .02, 0], [.05, .13, .34, 0], [.55, .36, .25, 0], [.10, .11, .13, 0], [.90, .92, .30, 0]];
    const mat = blockMaterial(c, false), part = (list, n, off) => this.inst(mesh(boxes(list), T, c, off), mat, n);
    // robot: foot, turning body, two arms, tool. Each part has its own joint at the origin
    const R = this.bots = [
      ...[-1, 1].flatMap(s => [-1.55, 1.55].map(x => ({ k: 1, x, y: s * 2.95, job: 'weld', s }))),
      ...[-1, 1].map(s => ({ k: 2, x: .4, y: s * 3.0, job: 'hang', s })),
      { k: 6, x: -2.7, y: -2.6, job: 'glass', s: -1 }, { k: 6, x: -2.7, y: 2.6, job: 'glass', s: 1 },
      ...[-1, 1].flatMap(s => [-1.45, 1.35].map(x => ({ k: 7, x, y: s * 3.1, job: 'wheel', s })))
    ], n = R.length;
    this.arm = {
      foot: part([[-6, -6, 0, 6, 6, 2, 1], [-4, -4, 2, 4, 4, 6, 1]], n),
      body: part([[-5, -5, 6, 5, 5, 10, 0], [-3, -5, 10, 3, -3, 16, 0], [-3, 3, 10, 3, 5, 16, 0], [-7, -2, 8, -3, 2, 14, 1]], n),
      one: part([[-3, -3, -3, 3, 3, 3, 1], [3, -2, -2, 18, 2, 2, 0], [6, -3, -1, 15, 3, 1, 0], [18, -3, -3, 24, 3, 3, 1]], n),
      two: part([[-3, -2, -2, 5, 2, 4, 0], [5, -1, -1, 19, 1, 1, 0], [5, -2, 0, 12, 2, 1, 1], [19, -2, -2, 23, 2, 2, 1]], n),
      tool: part([[-1, -1, -1, 4, 1, 1, 2], [3, -1, -3, 5, 1, 3, 9], [5, -1, 2, 8, 1, 3, 2], [5, -1, -3, 8, 1, -2, 2]], n)
    };
    // what a van stands on, and the posts it rests on until it has wheels
    this.plate = part([[-20, -22, -2, 66, 21, 0, 9], [-20, -22, -1, 66, -21, 1, 3], [-20, 20, -1, 66, 21, 1, 3], [-20, -21, -1, -19, 20, 1, 3], [65, -21, -1, 66, 20, 1, 3]], NC);
    this.posts = part([...[8, 38].flatMap(x => [-9, 6].map(y => [x, y, 0, x + 3, y + 3, 3, 2]))], NC);
    // press
    const u = Math.round(P / c / 2) - 8;
    this.press = part([[-u, -24, 0, u, 24, 9, 4], ...[-1, 1].flatMap(a => [-1, 1].map(b => [a > 0 ? u - 8 : -u, b > 0 ? 24 : -30, 0, a > 0 ? u : 8 - u, b > 0 ? 30 : -24, 56, 4])), [-u, -30, 48, u, 30, 56, 4], [-u + 10, -8, 56, u - 10, 8, 62, 1], [-u, -31, 26, 8 - u, -30, 34, 3], [u - 8, -31, 26, u, -30, 34, 3]], 1);
    this.ram = part([[-u + 9, -21, 0, u - 9, 21, 5, 2], [-u + 11, -19, -3, u - 11, 19, 0, 1], ...[-1, 1].flatMap(a => [-1, 1].map(b => [a * 26 - 2, b * 14 - 2, 5, a * 26 + 2, b * 14 + 2, 34, 5]))], 1);
    this.sheet = part([[-39, -16, 0, 40, 15, 1, 2]], 1);
    this.coil = part([...Array.from({ length: 21 }, (_, i) => { const z = i - 10, r = Math.round(Math.sqrt(110 - z * z)); return [-r, -14, z + 12, r, 14, z + 13, 2]; }), [-3, -17, 0, 3, -14, 14, 3], [-3, 14, 0, 3, 17, 14, 3]], 1);
    // paint: the arch that sweeps along the van
    this.arch = part([[-3, -29, 0, 3, -25, 44, 5], [-3, 25, 0, 3, 29, 44, 5], [-3, -29, 40, 3, 29, 45, 5], [-2, -25, 8, 2, -22, 11, 7], [-2, -25, 20, 2, -22, 23, 7], [-2, 22, 8, 2, 25, 11, 7], [-2, 22, 20, 2, 25, 23, 7], [-2, -10, 37, 2, -7, 40, 7], [-2, 7, 37, 2, 10, 40, 7]], 1);
    // carts that bring the loads
    this.cart = part([[-22, -13, 1, 22, 13, 3, 9], [-21, -12, 3, 21, 12, 4, 3], [-23, -4, 1, -22, 4, 3, 10], [22, -4, 1, 23, 4, 3, 10], ...[-18, 14].flatMap(x => [-12, 9].map(y => [x, y, 0, x + 4, y + 3, 1, 1]))], 3);
    // roller stand and water arches
    this.roll = part(Array.from({ length: 7 }, (_, i) => { const z = i - 3, r = Math.round(Math.sqrt(13 - z * z)); return [-r, -9, z, r + 1, 9, z + 1, i % 2 ? 2 : 1]; }), 8);
    this.wash = part([[-1, -27, 0, 1, -25, 40, 7], [-1, 25, 0, 1, 27, 40, 7], [-1, -27, 38, 1, 27, 40, 7]], 4);
    // people
    const F = this.folk = [[2, -3.0, -2.3, 1], [4, -.9, -2.7, 1], [4, 3.1, 2.3, -1], [5, 3.3, -2.5, 1], [6, 1.2, -2.75, 1], [6, 3.0, 2.3, -1], [7, 3.4, 1.7, -1], [8, -.6, -2.75, 1], [8, .9, 2.75, -1], [9, -3.4, -2.5, 1], [10, -3.4, 2.6, -1], [3, 4.3, -3.4, 1]];
    this.man = part([[-2, -2, 0, 0, 0, 13, 9], [1, -2, 0, 3, 0, 13, 9], [-2, -2, 13, 3, 1, 23, 7], [-1, -2, 24, 2, 1, 28, 8], [-2, -3, 27, 3, 2, 29, 5], [-2, -2, 18, 3, 1, 19, 10]], F.length, [.5, -.5, 0]);
    this.hand = part([[-1, -1, -9, 1, 1, 1, 7], [-1, -1, -11, 1, 1, -9, 8]], F.length * 2);
    // paint booth: glass walls in a steel frame
    const glass = new THREE.MeshStandardMaterial({ color: 0xbfd6e2, transparent: true, opacity: .13, roughness: .08, depthWrite: false, side: THREE.DoubleSide }), W = new THREE.InstancedMesh(new THREE.BoxGeometry(P - .3, .03, 2.9), glass, 2);
    [-1, 1].forEach((s, i) => W.setMatrixAt(i, new M4().makeTranslation(X(3), s * 2.05, 1.5)));
    this.root.add(W);
    const f = Math.round((P - .3) / c / 2);
    const booth = part([...[-1, 1].flatMap(s => [-f, -Math.round(f / 3), Math.round(f / 3), f - 1].map(x => [x, s * 34 - 1, 0, x + 1, s * 34 + 1, 50, 2])), ...[-1, 1].flatMap(s => [0, 49].map(z => [-f, s * 34 - 1, z, f, s * 34 + 1, z + 1, 2])), ...[-f, -Math.round(f / 3), Math.round(f / 3), f - 1].map(x => [x, -34, 49, x + 1, 34, 50, 2])], 1);
    booth.setMatrixAt(0, new M4().makeTranslation(X(3), 0, 0));
    this.press.setMatrixAt(0, new M4().makeTranslation(X(0), 0, 0));
    this.coil.setMatrixAt(0, new M4().makeTranslation(X(0) + 6.6, 0, 0));
    for (let i = 0; i < 4; i++) this.wash.setMatrixAt(i, new M4().makeTranslation(X(10) - 2.4 + i * 1.6, 0, 0));
    // soft shadow under each van
    const cv = Object.assign(document.createElement('canvas'), { width: 128, height: 64 }), x2 = cv.getContext('2d');
    x2.filter = 'blur(7px)'; x2.fillStyle = '#000'; x2.fillRect(17, 15, 94, 34);
    this.shade = new THREE.InstancedMesh(new THREE.PlaneGeometry(6.6, 3.2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, opacity: .72, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), NC);
    this.shade.frustumCulled = false;
    this.root.add(this.shade);
  }

  // Boards over the line, one per station on each side, and the bar that fills while the work goes on
  signs() {
    const w = 1024, r = 96, cv = Object.assign(document.createElement('canvas'), { width: w, height: r * NS }), g = cv.getContext('2d');
    g.fillStyle = '#101418'; g.fillRect(0, 0, w, r * NS);
    g.textBaseline = 'middle';
    STATIONS.forEach(([n], i) => {
      g.font = '600 60px "Barlow Semi Condensed",Barlow,sans-serif';
      g.fillStyle = '#ffd34a'; g.textAlign = 'right'; g.fillText(String(i + 1), 100, r * i + r * .46);
      g.fillStyle = '#eef3f6'; g.textAlign = 'left'; g.fillText(n, 140, r * i + r * .46);
    });
    const map = new THREE.CanvasTexture(cv);
    map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const pos = [], uv = [], idx = [], L = 3.4, H = .36, z = 3.02;
    for (let i = 0; i < NS; i++) for (const s of [-1, 1]) {
      const b = pos.length / 3, y = s * 2.46, x0 = X(i) - s * -L / 2, x1 = X(i) + s * -L / 2;                   // text runs left to right for someone standing outside the line
      for (const [x, zz, a, c] of [[x0, z, 0, 0], [x1, z, 1, 0], [x1, z + H, 1, 1], [x0, z + H, 0, 1]]) { pos.push(x, y, zz); uv.push(a, 1 - (i + 1 - c) / NS); }
      idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx);
    const face = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map, side: THREE.DoubleSide, color: new THREE.Color(1.5, 1.5, 1.5) }));
    face.frustumCulled = false;
    const back = new THREE.InstancedMesh(new THREE.BoxGeometry(L + .1, .09, H + .22), new THREE.MeshStandardMaterial({ color: 0x15191d, roughness: .5 }), NS * 2);
    this.bar = new THREE.InstancedMesh(new THREE.BoxGeometry(1, .012, .035), new THREE.MeshBasicMaterial({ color: new THREE.Color(.25, 2.2, .7) }), NS * 2);
    for (let i = 0; i < NS; i++) [-1, 1].forEach((s, j) => back.setMatrixAt(i * 2 + j, new M4().makeTranslation(X(i), s * 2.41, z + H / 2 - .03)));
    for (const q of [back, this.bar]) q.frustumCulled = false;
    this.root.add(face, back, this.bar);
  }

  // Sparks, paint mist and water are points whose whole flight follows from the clock
  effects() {
    const pts = (n, size, color, add, opacity) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage));
      const p = new THREE.Points(g, new THREE.PointsMaterial({ size, color, transparent: true, opacity, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, fog: false }));
      p.frustumCulled = false;
      this.root.add(p);
      return p;
    };
    this.spark = pts(4 * 34, .045, new THREE.Color(7, 3.4, .9), true, 1);
    this.flash = pts(4, .55, new THREE.Color(3, 3.4, 4.2), true, .85);
    const cv = Object.assign(document.createElement('canvas'), { width: 64, height: 64 }), g = cv.getContext('2d'), q = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    q.addColorStop(0, '#fff'); q.addColorStop(.35, 'rgba(255,255,255,.45)'); q.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = q; g.fillRect(0, 0, 64, 64);
    const soft = new THREE.CanvasTexture(cv);
    this.flash.material.map = soft;
    this.mist = pts(220, .34, 0xffffff, false, .20); this.mist.material.map = soft;
    this.rain = pts(520, .05, new THREE.Color(.75, .88, 1), false, .8);
    this.beam = pts(4, .75, new THREE.Color(3.4, 3.3, 2.9), true, .9); this.beam.material.map = soft;
  }

  // ---- where everything is at clock time t -------------------------------------------------------------------------------
  // Van j: k is the station it is at or rolling to, m how far it has rolled there, w how far the work there is, x the place of its front axle
  car(j, t = this.t) {
    const u = t / TAKT + j, c = Math.floor(u / NC), v = u - c * NC, k = Math.floor(v), f = (v - k) * TAKT, m = k === NS ? 0 : ease(f / MOVE), w = clamp((f - MOVE) / (TAKT - MOVE));
    const go = k === NS ? 5.5 * (f - 1 + Math.exp(-f)) / P : m;                     // out of the door it pulls away like a car, always ahead of the next one
    return { j, k, m, w, f, n: c * NC - j, x: X(k - 1) - go * P - MID, out: k === NS ? f / TAKT : 0 };
  }
  lift(k, m, w) { return k === 1 ? .56 * (1 - m) : k === 0 ? .56 : k === 5 ? lerp(1.25 * span(w, 0, .16), .30, span(w, .46, .66)) * (1 - span(w, .86, 1)) : 0; }

  // How far load g is from its place on the van and how much of it shows, or null while it is not there yet. Loads build up block by block just before they start to move
  load(g, c) {
    const { k, w } = c, z = this.lift(k, c.m, w), at = (n, f) => k < n ? null : k > n ? [0, 0, z, 1] : f();
    const show = a => clamp((c.f - MOVE - a * (TAKT - MOVE)) / .6 + 1), come = (a, b, d) => { const e = 1 - span(w, a, b), s = show(a); return s > 0 ? [d[0] * e, d[1] * e, z + d[2] * e, s] : null; };
    switch (g) {
      case 'floor': return k === 0 && w < .38 ? null : [0, 0, z, 1];
      case 'side_r': case 'side_l': return at(1, () => come(.10, .32, [0, g === 'side_r' ? 3.4 : -3.4, .25]));
      case 'front': return at(1, () => come(.15, .37, [-2.6, 0, .5]));
      case 'back': return at(1, () => come(.15, .37, [2.2, 0, .5]));
      case 'roof': return at(1, () => come(.26, .50, [0, 0, 1.7]));
      case 'doors_r': case 'doors_l': {
        const s = g === 'doors_r' ? 1 : -1;
        if (k === 4) return [0, s * 1.05 * span(w, 0, .16), z, 1];
        if (k > 4 && k < 8) return [0, s * 1.05, z, 1];
        if (k === 8) return [0, s * 1.05 * (1 - span(w, .08, .42)), z, 1];
        return at(2, () => come(.10, .50, [0, s * 2.6, .15]));
      }
      case 'hood': return at(2, () => come(.30, .66, [-1.0, 0, 1.7]));
      case 'hatch': return at(2, () => come(.44, .84, [2.0, 0, .9]));
      case 'cabin': return at(4, () => come(.14, .55, [0, 4.6, .12]));
      case 'bay': return at(4, () => come(.48, .88, [-2.6, 0, .9]));
      case 'power': case 'under': return at(5, () => show(.10) > 0 ? [0, 5.4 * (1 - span(w, .10, .40)), w < .66 ? .30 : z, show(.10)] : null);
      case 'glass': return at(6, () => come(.10, .44, [-1.35, 0, 1.25]));
      case 'seats': return at(6, () => come(.28, .78, [0, 4.8, .22]));
      case 'trim_f': case 'lamps_f': return at(7, () => come(.34, .66, [-2.1, 0, .1]));
      case 'trim_b': case 'lamps_b': return at(7, () => come(.44, .76, [2.1, 0, .1]));
      case 'trim_t': return at(7, () => come(.60, .94, [0, 0, 1.5]));
      case 'spare': return at(7, () => come(.15, .3, [0, 0, -.1]));
    }
    if (g.startsWith('wheel')) return at(7, () => come(.10, .46, [0, g[7] === 'r' ? 2.2 : -2.2, .12]));
    return [0, 0, z, 1];
  }
  turn(c) { return c.k === 9 ? 95 * (span(c.w, .06, .95) - 0) * 1.0 : c.k === NS ? (X(NS - 1) - MID - c.x) / .33 : 0; }

  // Weld robot i: a new spot on the seam every 0.8 s, the electrodes closed for the second half of it
  weld(i, t) {
    const R = this.bots[i], q = t / .8 + i * .37, n = Math.floor(q), f = q - n, pt = m => [R.x * .82 + (hash(m * 3 + i) - .5) * 1.3, R.s * (1.02 + .05 * hash(m + 5)), .55 + .85 * hash(m * 7 + i * 2)];
    const a = pt(n), b = pt(n + 1), e = ease(f / .5);
    return { p: [lerp(a[0], b[0], e), lerp(a[1], b[1], e) + R.s * .16 * Math.sin(Math.PI * clamp(f / .5)), lerp(a[2], b[2], e)], hot: f > .52 && f < .94 };
  }
  target(i, t) {
    const R = this.bots[i], u = t / TAKT, f = (u - Math.floor(u)) * TAKT, w = clamp((f - MOVE) / (TAKT - MOVE)), home = [R.x * .9, R.y - R.s * 1.05, 1.75];
    let p = home, on = 0, hot = false;
    if (R.job === 'weld') { const q = this.weld(i, t); p = q.p; on = span(w, .30, .42) * (1 - span(w, .90, .98)); hot = q.hot && on > .98; }
    else if (R.job === 'hang') { p = [R.x, R.s * (1.12 + 2.6 * .5 * (1 - span(w, .10, .50))), 1.05]; on = span(f, .2, MOVE) * (1 - span(w, .54, .72)); }
    else if (R.job === 'glass') { const e = 1 - span(w, .10, .44); p = [-1.15 - 1.35 * e, R.s * .62, 1.42 + 1.25 * e]; on = span(f, .4, MOVE) * (1 - span(w, .46, .66)); }
    else if (R.job === 'wheel') { p = [R.x, R.s * (1.12 + 1.35 * (1 - span(w, .10, .46))), .36]; on = span(f, .2, MOVE) * (1 - span(w, .56, .76)); }
    return { p: p.map((v, a) => lerp(home[a], v, on)), hot };
  }

  place() {
    const t = this.t, m = new M4(), q = new M4(), NONE = new M4().makeScale(0, 0, 0), ph = t / TAKT - Math.floor(t / TAKT), f = ph * TAKT, w = clamp((f - MOVE) / (TAKT - MOVE));
    const cars = this.cars = Array.from({ length: NC }, (_, j) => this.car(j));
    const arch = X(3) + lerp(-2.95, 2.95, span(w, .06, .94)) - 0;
    for (const [g, mesh] of Object.entries(this.group)) {
      const pre = /^(trim|lamps|power|under|cabin|bay|seats|spare|wheel|glass)/.test(g), hub = this.hub[g], a = mesh.geometry.attributes;
      for (const c of cars) {
        const d = this.load(g, c), i = c.j;
        if (!d || c.out > .6) { mesh.setMatrixAt(i, NONE); continue; }
        const shake = c.k === 9 ? .004 * Math.sin(t * 61 + i) * span(c.w, .1, .3) : 0;
        if (hub) m.makeRotationY(-this.turn(c)).setPosition(c.x + d[0] + hub.x, d[1] + hub.y, d[2] + hub.z); else m.makeTranslation(c.x + d[0], d[1], d[2] + shake);
        mesh.setMatrixAt(i, m);
        const coat = COATS[Math.floor(hash(c.n) * 2.999) === 0 ? 0 : Math.floor(hash(c.n + 3) * COATS.length)];
        a.iA.setXYZ(i, ...coat[0]); a.iB.setXYZ(i, ...(coat[1] ?? coat[0]));
        a.iT.setXYZ(i, pre || c.k > 3 ? 1e3 : c.k === 3 ? X(3) + 3.1 : -1e3, pre || c.k > 3 ? 1e3 : c.k === 3 && c.m >= 1 ? arch : -1e3, d[3] * 1.01);
      }
      mesh.instanceMatrix.needsUpdate = a.iA.needsUpdate = a.iB.needsUpdate = a.iT.needsUpdate = true;
    }
    for (const c of cars) {
      const last = c.k === NS, sink = last ? -.25 * ease(c.f / 3) : c.k === 1 ? -.25 * (1 - c.m) : 0, x = last ? X(NS - 1) - MID : c.x;
      this.plate.setMatrixAt(c.j, c.k === 0 ? NONE : m.makeTranslation(x, 0, sink));
      this.posts.setMatrixAt(c.j, c.k === 0 || c.k > 7 || (c.k === 7 && c.w > .5) ? NONE : m.makeTranslation(c.x, 0, sink + Math.max(0, this.lift(c.k, c.m, c.w)) * (c.k === 5 ? 1 : 0) - (c.k === 7 ? .2 * span(c.w, .42, .5) : 0)));
      this.shade.setMatrixAt(c.j, c.k === 0 || c.out > .6 ? NONE : m.makeTranslation(c.x + MID, 0, .012 + Math.max(0, sink)));
    }
    this.plate.instanceMatrix.needsUpdate = this.posts.instanceMatrix.needsUpdate = this.shade.instanceMatrix.needsUpdate = true;
    // press
    const hit = span(w, .14, .34) - span(w, .42, .66);
    this.ram.setMatrixAt(0, m.makeTranslation(X(0), 0, lerp(2.2, .98, hit)));
    this.sheet.setMatrixAt(0, w > .345 ? NONE : m.makeTranslation(X(0) + 5.2 * (1 - ease(f / MOVE)), 0, .60));
    this.ram.instanceMatrix.needsUpdate = this.sheet.instanceMatrix.needsUpdate = true;
    this.arch.setMatrixAt(0, m.makeTranslation(w > 0 ? arch : X(3) + lerp(2.95, -2.95, ease(f / MOVE)), 0, 0));
    this.arch.instanceMatrix.needsUpdate = true;
    // carts: the engine from one side, the seats and the cabin from the other
    const shuttle = (a, b, c2, d) => 1 - span(w, a, b) + span(w, c2, d);
    [[5, 5.4 * (w < .5 ? 1 - span(w, .10, .40) : span(w, .68, .84))], [6, lerp(1.9, 4.8, clamp(shuttle(.28, .62, .74, .95)))], [4, lerp(1.9, 4.6, clamp(shuttle(.14, .46, .58, .8)))]]
      .forEach(([k, y], i) => this.cart.setMatrixAt(i, m.makeTranslation(X(k), y, .0)));
    this.cart.instanceMatrix.needsUpdate = true;
    // rollers turn with the wheels on them
    const on9 = cars.find(c => c.k === 9), spin = on9 ? this.turn(on9) * 1.6 : 0;
    [0, 2.90].forEach((ax, a) => [-.22, .22].forEach((dx, b) => [-.80, .80].forEach((y, s) => this.roll.setMatrixAt(a * 4 + b * 2 + s, m.makeRotationY(spin).setPosition(X(9) - MID + ax + dx, y, -.10)))));
    this.roll.instanceMatrix.needsUpdate = true;
    this.robots(t);
    this.people(t, w);
    // boards
    for (let i = 0; i < NS; i++) [-1, 1].forEach((s, j) => { const L = 3.3 * Math.max(.002, w); this.bar.setMatrixAt(i * 2 + j, m.makeScale(L, 1, 1).setPosition(X(i) + s * (3.3 - L) / 2, s * 2.468, 2.985)); });
    this.bar.instanceMatrix.needsUpdate = true;
    this.particles(t, w, arch, cars);
  }

  robots(t) {
    const L1 = 1.26, L2 = 1.26, TL = .48, SH = .90, m = new M4(), r = new M4(), A = this.arm;
    this.tips = this.bots.map((R, i) => {
      const { p, hot } = this.target(i, t), bx = X(R.k) + R.x, dx = X(R.k) + p[0] - bx, dy = p[1] - R.y, yaw = Math.atan2(dy, dx);
      const d = Math.max(.25, Math.hypot(dx, dy) - TL), hgt = p[2] - SH, D = clamp(Math.hypot(d, hgt), .5, L1 + L2 - .01), up = Math.atan2(hgt, d), a = Math.acos(clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1, 1)), b = Math.acos(clamp((L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2), -1, 1));
      const q1 = up + a, q2 = q1 - (Math.PI - b), ex = L1 * Math.cos(q1), ez = SH + L1 * Math.sin(q1), wx = ex + L2 * Math.cos(q2), wz = ez + L2 * Math.sin(q2);
      const base = new M4().makeRotationZ(yaw).setPosition(bx, R.y, 0), put = (g, x, z, ang) => g.setMatrixAt(i, m.copy(base).multiply(r.makeRotationY(-ang).setPosition(x, 0, z)));
      A.foot.setMatrixAt(i, m.makeTranslation(bx, R.y, 0));
      put(A.body, 0, 0, 0); put(A.one, 0, SH, q1); put(A.two, ex, ez, q2); put(A.tool, wx, wz, 0);
      return { p: [X(R.k) + p[0], p[1], p[2]], hot };
    });
    for (const g of Object.values(A)) g.instanceMatrix.needsUpdate = true;
  }

  people(t, w) {
    const m = new M4(), r = new M4();
    this.folk.forEach(([k, x, y, s], i) => {
      const busy = Math.sin(Math.PI * clamp(w * 1.15)) ** .5, step = .28 * Math.sin(t * .7 + i * 2.1), yaw = (s > 0 ? Math.PI / 2 : -Math.PI / 2) + .25 * Math.sin(t * .5 + i), bob = .012 * Math.sin(t * 5.2 + i) * busy;
      const base = new M4().makeRotationZ(yaw - Math.PI / 2).setPosition(X(k) + x + step, y, bob);
      this.man.setMatrixAt(i, base);
      [-1, 1].forEach((a, j) => this.hand.setMatrixAt(i * 2 + j, m.copy(base).multiply(r.makeRotationX(lerp(.12, 1.25, busy) + .22 * Math.sin(t * 5.2 + i + a) * busy).setPosition(a * .20, -.03, 1.33))));
    });
    this.man.instanceMatrix.needsUpdate = this.hand.instanceMatrix.needsUpdate = true;
  }

  particles(t, w, arch, cars) {
    const far = [0, 0, -50], S = this.spark.geometry.attributes.position, F = this.flash.geometry.attributes.position, K = 34, life = .5;
    for (let i = 0; i < 4; i++) {
      const tip = this.tips[i];
      F.setXYZ(i, ...(tip.hot && hash(Math.floor(t * 40) + i) > .25 ? tip.p : far));
      for (let j = 0; j < K; j++) {
        const u = t / life + j / K, n = Math.floor(u), age = (u - n) * life, tb = t - age, o = this.target(i, tb), id = i * K + j;
        if (!o.hot) { S.setXYZ(id, ...far); continue; }
        const a = hash(n * 1.7 + id) * 6.283, v = 1.1 + 2.2 * hash(n + id * 2.3), side = this.bots[i].s;
        S.setXYZ(id, X(1) + o.p[0] + Math.cos(a) * v * age, o.p[1] + side * v * age * .7, Math.max(.03, o.p[2] + Math.sin(a) * v * age - 4.9 * age * age));
      }
    }
    S.needsUpdate = F.needsUpdate = true;
    const M = this.mist.geometry.attributes.position, on3 = cars.find(c => c.k === 3), spray = w > .06 && w < .94;
    if (on3) { const c = COATS[Math.floor(hash(on3.n) * 2.999) === 0 ? 0 : Math.floor(hash(on3.n + 3) * COATS.length)][0]; this.mist.material.color.setRGB(c[0] * 1.6 + .12, c[1] * 1.6 + .12, c[2] * 1.6 + .12); }
    for (let i = 0; i < M.count; i++) {
      const u = t / .7 + hash(i), n = Math.floor(u), a = u - n, s = i % 3;
      if (!spray) { M.setXYZ(i, ...far); continue; }
      const r1 = hash(n + i * 1.3), r2 = hash(n * 2 + i);
      s < 2 ? M.setXYZ(i, arch + (r2 - .5) * .5 * a, (s ? 1 : -1) * lerp(1.35, .98, a), .35 + 1.3 * r1) : M.setXYZ(i, arch + (r2 - .5) * .5 * a, (r1 - .5) * 1.7, lerp(2.2, 1.72, a));
    }
    M.needsUpdate = true;
    const W = this.rain.geometry.attributes.position, wet = w > .05 && w < .93;
    for (let i = 0; i < W.count; i++) {
      const u = t / .55 + hash(i * 1.1), n = Math.floor(u), a = u - n, s = i % 3, x = X(10) - 2.4 + 1.6 * (i % 4) + (hash(n + i) - .5) * .5 * a;
      if (!wet) { W.setXYZ(i, ...far); continue; }
      s < 2 ? W.setXYZ(i, x, (s ? 1 : -1) * lerp(1.5, .98, Math.min(1, a * 1.6)), Math.max(.03, .5 + 1.5 * hash(n * 3 + i) - (a > .6 ? (a - .6) * 3.2 : 0))) : W.setXYZ(i, x, (hash(n * 5 + i) - .5) * 1.9, lerp(2.25, 1.72, a));
    }
    W.needsUpdate = true;
    const L = this.beam.geometry.attributes.position;
    [8, 9].forEach((k, a) => { const c = cars.find(q => q.k === k), on = c && (k > 8 || c.w > .55); [-1, 1].forEach((s, b) => L.setXYZ(a * 2 + b, ...(on ? [c.x - .93, s * .68, .72] : far))); });
    L.needsUpdate = true;
  }

  // ---- entering and leaving -------------------------------------------------------------------------------------------------
  enter() {
    if (this.on || this.state !== 'ready') { if (this.state === 'off' && !this.failed) this.start(); return; }
    const { app } = this;
    if (app.trace.on) app.ui.rays(false);
    this.on = true;
    app.mover.off = true;
    app.mover.orbit.enabled = false;
    this.orbit.enabled = true;
    document.body.classList.add('fac');
    this.slow = 0; this.seen = 0;
    this.resize();
  }
  leave() {
    if (!this.on) return;
    const { app } = this;
    this.on = false;
    app.mover.off = false;
    app.mover.orbit.enabled = app.mover.mode === 'orbit';
    this.orbit.enabled = false;
    document.body.classList.remove('fac');
    app.resize();
    app.renderer.shadowMap.needsUpdate = true;
    app.touch();
  }
  resize() {
    const { free, renderer } = this.app, w = innerWidth, H = innerHeight, c = this.camera;
    if (!free) return;
    c.aspect = w / H;
    c.fov = free.w / free.h < .9 ? 62 : 46;
    c.setViewOffset(w, H, (w - free.w) / 2, (H - free.h) / 2, w, H);
    c.updateProjectionMatrix();
    if (this.on) { this.pr ??= Math.min(devicePixelRatio || 1, 2); renderer.setPixelRatio(this.pr); renderer.setSize(w, H, false); }
    this.dirty = 3;
  }

  // ---- camera -------------------------------------------------------------------------------------------------------------------
  // 'line' glides down the hall and back, a number stands at that station, 'ride' travels with one van, 'free' is where the person left it
  glide(s) {
    const a = .5 - .5 * Math.cos(s / 46), x = lerp(9.5, X(NS - 1) - 1, a), way = Math.sin(s / 46), y = -7.4 + 1.1 * Math.sin(s / 7.3), z = 3.3 + .9 * Math.sin(s / 11 + 1);
    return [[x, y, z], [x - 7.5 - 1.5 * way, .3, .9]];
  }
  go(view, now) {
    this.view = view;
    this.ride = view === 'ride' ? (this.ride ?? this.nearest()) : null;
    const tall = this.app.free && this.app.free.w / this.app.free.h < .9 ? 1.25 : 1;
    const [from, to] = view === 'line' ? this.glide(this.tour) : view === 'ride' ? [[this.car(this.ride).x + MID - 5.6 * tall, -5.6 * tall, 2.7], [this.car(this.ride).x + MID, 0, .9]] : [[X(view) - 3.6 * tall, -6.4 * tall, 2.9], [X(view), 0, .95]];
    this.fly = { a: this.camera.position.clone(), b: B(...from), c: this.orbit.target.clone(), d: B(...to), t: now || calm ? 1 : 0, x: 0 };
    if (now) { this.camera.position.copy(this.fly.b); this.orbit.target.copy(this.fly.d); this.fly = null; }
    this.last = this.ride != null ? this.car(this.ride).x : null;
    this.dirty = 3;
  }
  nearest() { const x = this.orbit.target.x; return this.cars.filter(c => c.k > 0 && c.k < 9).sort((a, b) => Math.abs(a.x + MID - x) - Math.abs(b.x + MID - x))[0].j; }

  frame(dt) {
    if (this.playing) { this.t += dt * this.speed; this.place(); this.dirty = 2; }
    if (this.ride != null) {
      const c = this.car(this.ride), dx = c.x - this.last;
      if (c.k === 0 || c.k === NS && c.out > .28) { this.ride = this.cars.find(q => q.k === 1).j; this.go('ride'); }               // the van has left: ride with the next one
      else if (dx) { this.last = c.x; this.camera.position.x += dx; this.orbit.target.x += dx; if (this.fly) for (const p of [this.fly.a, this.fly.b, this.fly.c, this.fly.d]) p.x += dx; }
    }
    if (this.view === 'line' && !calm) {
      this.tour += dt;
      const [from, to] = this.glide(this.tour);
      if (this.fly) { this.fly.b.copy(B(...from)); this.fly.d.copy(B(...to)); } else { this.camera.position.copy(B(...from)); this.orbit.target.copy(B(...to)); }
      this.dirty = 2;
    }
    if (this.fly) {
      const y = this.fly;
      y.t = Math.min(1, y.t + dt / 1.5);
      const e = ease(y.t);
      this.camera.position.copy(y.a).lerp(y.b, e); this.orbit.target.copy(y.c).lerp(y.d, e);
      if (y.t >= 1) this.fly = null;
      this.dirty = 2;
    }
    if (this.orbit.update(dt)) this.dirty = 2;
    const p = this.camera.position;
    p.set(clamp(p.x, -NS * P + .6, 2 * P - .6), clamp(p.y, .3, 5.2), clamp(p.z, -12.4, 12.4));
    this.tell();
    if (this.dirty <= 0) return;
    this.dirty--;
    this.draw();
    // draw fewer pixels if this device cannot keep the line smooth
    if (this.playing && dt < .05) { this.slow = this.slow * .95 + dt * .05; if (++this.seen > 70 && this.slow > .026 && this.pr > .75) { this.pr = Math.max(.75, this.pr * .82); this.seen = 0; this.resize(); } }
  }
  draw() { this.app.renderer.render(this.scene, this.camera); }
  pick(x, y) {
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), this.camera);
    const hit = ray.intersectObjects(['floor', 'side_l', 'side_r', 'roof', 'doors_l', 'doors_r', 'hood', 'hatch'].map(g => { const m = this.group[g]; m.boundingSphere = null; return m; }), false)[0];
    if (hit) { this.ride = hit.instanceId; this.go('ride'); this.app.ui.draw(); }
  }

  // ---- panel ---------------------------------------------------------------------------------------------------------------------
  tell() {
    const k = this.ride != null ? this.car(this.ride).k : typeof this.view === 'number' ? this.view : null;
    if (k === this.told) return;
    this.told = k;
    const e = $('#facsay'), s = STATIONS[k];
    if (e) e.replaceChildren(...this.say(k));
    document.querySelectorAll('#facsteps li').forEach((li, i) => li.classList.toggle('on', i === k));
  }
  say(k) {
    if (k == null) return [h('p', {}, 'Eleven stations, one van at each. Choose a station below, or click a van to ride with it.')];
    const s = STATIONS[k] ?? ['Out the door', 'Finished. It drives out under its own power.'];
    return [h('p', { class: 'say' }, s[0]), h('p', {}, s[1])];
  }
  panel() {
    if (this.state !== 'ready') return [h('h2', {}, 'Factory'),
      this.failed ? h('p', { class: 'warn' }, `The factory did not load (${this.failed}). Check your connection.`) : h('p', { role: 'status' }, 'Opening the factory.'),
      this.failed && h('button', { type: 'button', class: 'btn', onclick: () => { this.failed = null; this.start(); this.app.ui.draw(); } }, 'Try again')];
    const seg = (label, list, on, fn) => h('div', { class: 'in seg', role: 'group', 'aria-label': label }, list.map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(on(k)), onclick: () => { fn(k); this.app.ui.draw(); } }, t)));
    this.told = undefined;
    return [
      h('div', {}, h('h2', {}, 'Assembly line'), h('p', { class: 'sub' }, 'Your van, built from the blocks up.')),
      h('div', { id: 'facsay', class: 'stack', 'aria-live': 'polite', style: 'min-height:104px' }),
      h('div', { class: 'row' },
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.view === 'line'), onclick: () => { this.go('line'); this.app.ui.draw(); } }, 'Whole line'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.view === 'ride'), onclick: () => { this.go('ride'); this.app.ui.draw(); } }, 'Ride with a van')),
      h('div', { class: 'row' }, h('button', { type: 'button', class: 'btn go', onclick: () => { this.playing = !this.playing; this.app.ui.draw(); } }, this.playing ? 'Stop the line' : 'Start the line')),
      seg('Speed', [[.5, 'Slow'], [1, 'Normal'], [2, 'Fast']], k => this.speed === k, k => { this.speed = k; }),
      h('ol', { class: 'steps', id: 'facsteps' }, STATIONS.map(([n], i) => h('li', {}, h('button', { type: 'button', onclick: () => { this.go(i); this.app.ui.draw(); } }, n)))),
      h('p', { class: 'sub' }, 'The blocks are 6 cm wide and come from the same van as the other tabs. The stations follow the usual order in a car plant. They are not a survey of the plant that built your van, and the machines are drawn freely.')
    ];
  }
}

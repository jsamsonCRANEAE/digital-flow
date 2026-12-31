// Shot lists. The reel is directed by hand. The repair and fault code films direct themselves from the same tables the Wrench and Care tabs use.
// Places are in van coordinates: x rearward from the front axle, y to the passenger side, z up, meters. A camera key is [place, looks at, lens in mm].
import * as THREE from 'three';
import { B, Ba } from './world.js';
import { FLUID } from './shop.js';

const V3 = THREE.Vector3, clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const inRoom = p => p.set(clamp(p.x, -5.3, 8.1), clamp(p.y, .10, 4.9), clamp(p.z, -4.95, 4.95));

// A camera rail through two or more keys
function rail(...keys) {
  const p = keys.map(k => k[0].isVector3 ? k[0] : Ba(k[0])), a = keys.map(k => k[1].isVector3 ? k[1] : Ba(k[1])), mm = keys.map(k => k[2]), n = keys.length - 1;
  const go = (L, k) => n > 1 ? new THREE.CatmullRomCurve3(L, false, 'catmullrom', .5).getPoint(k) : L[0].clone().lerp(L[1] ?? L[0], k);
  return k => { const i = Math.min(n - 1, Math.floor(k * n)), f = k * n - i; return { p: go(p, k), a: go(a, k), mm: n ? mm[i] + (mm[i + 1] - mm[i]) * f : mm[0] }; };
}

// Does an open hood, door or hatch stand between the camera and the part?
const ray = new THREE.Raycaster();
function behind(van, from, to, ids) {
  const d = to.clone().sub(from), far = d.length();
  ray.set(from, d.normalize());
  ray.far = far;
  return ray.intersectObjects(van.meshes.filter(m => van.get(m.userData.id).hinge && !ids.includes(m.userData.id)), false).length > 0;
}

// Where to stand so that these parts fill the picture, with a slow drift in
function stand(van, ids, { dir, mm = 24, fit = 1.9, min = .3, drift = .07 }) {
  const b = van.settledBox(ids), c = b.getCenter(new V3()), s = b.getSize(new V3()).max(new V3(min, min, min)), d = B(...dir).normalize();
  const side = new V3().crossVectors(d, new V3(0, 1, 0)).normalize(), up = new V3().crossVectors(side, d), ext = v => Math.abs(v.x) * s.x + Math.abs(v.y) * s.y + Math.abs(v.z) * s.z, h = 18 / mm;
  let r = Math.max(.36, fit * Math.max(ext(up) / (2 * h * 9 / 16), ext(side) / (2 * h)) + ext(d) / 2);
  for (let i = 0; i < 6 && r > .42 && behind(van, inRoom(c.clone().addScaledVector(d, r)), c, ids); i++) r *= .84;
  const turn = new THREE.Quaternion().setFromAxisAngle(new V3(0, 1, 0), drift);
  const p0 = inRoom(c.clone().addScaledVector(d, r)), p1 = inRoom(c.clone().addScaledVector(d.clone().applyQuaternion(turn), r * (1 - drift)));
  return { path: rail([p0, c, mm], [p1, c, mm]), dir: d, r };
}
// From the last camera to this one: a short move if it is near, a cut if it is not
function join(last, cam, d = .95) {
  if (!last) return cam;
  const a = last.path(1), b = cam.path(0), v0 = a.p.clone().sub(a.a).normalize(), v1 = b.p.clone().sub(b.a).normalize();
  if (a.p.distanceTo(b.p) < 2.6 && v0.dot(v1) > .1) cam.from = { ...a, d };
  return cam;
}
const number = (care, id) => { const L = care.num?.parts[id]; return L?.length === 1 ? L[0].now ?? L[0].num : null; };
const many = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

// ---- a repair, part by part: coming off, or going back on -----------------------------------------------------------------------
export const FILL = { oil: 'engine oil', coolant: 'coolant', atf: 'gearbox fluid', ps: 'power steering fluid', brake: 'brake fluid, then bleed the brakes', refrigerant: 'A/C refrigerant, in a licensed shop' };
export function job(app, j, back) {
  const { van, shop, care } = app, ids = shop.jobLeft(j), E = shop.data.engine, hangs = id => !!shop.svc(id)?.hang && !j.parts.includes(id), N = ids.length;
  const still = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v));
  // first through the job as it comes off: where each part goes, and where to stand
  let hold = {};
  const R = ids.map((id, i) => {
    const eng = id === '@engine', key = eng ? 'block' : id, a = shop.access(id), goal = still({ hood: a.hood ?? hold.hood, lift: a.lift, doors: a.doors, slides: a.slides, hatch: a.hatch });
    hold = goal;
    for (const k in van.target) van.now[k] = van.target[k] = goal[k] ?? 0;
    van.apply();
    van.root.updateMatrixWorld(true);
    const cam = eng ? { path: rail([[-3.9, -3.1, 1.5], [-.3, 0, 1.55], 26], [[-4.6, -3.0, 1.35], [-1.0, 0, 1.25], 24]) }
      : hangs(id) ? stand(van, [key], { dir: [-.75, van.get(id).org.z < 0 ? .95 : -.95, .05], fit: 1.5, min: .36 })      // from outside: it is the hanging that matters
      : stand(van, [key], { dir: a.dir, fit: Math.max(1.7, a.fit * 1.25) });
    const way = eng ? shop.way('block', shop.down()) : shop.way(id, hangs(id) ? shop.hung(id) : undefined);
    van.off.set(key, { ...way, t: 1 });
    return { id, i, key, eng, s: shop.svc(key), goal, cam, way, fx: eng ? E.free.flatMap(k => van.get(k).fx) : hangs(id) ? van.get(id).fx.filter(f => !shop.tied(f)) : van.get(id).fx };
  });
  // then shot by shot, in the order it is shown
  const steps = [], shots = [], drained = new Set(), line = back ? [...R].reverse() : R, full = R.reduce((s, r) => s + 2.9 + .35 * Math.min(5, r.fx.length), 0), fast = clamp(120 / full, .5, 1);
  let set = back ? R.at(-1).goal : {}, last = null;
  line.forEach((r, n0) => {
    const { id, eng, key, s, goal, cam, way } = r, fx = back ? [...r.fx].reverse() : r.fx, tq = eng ? [] : shop.tight(id);
    const does = f => back ? shop.toolBack(f) : f.group.t, toolOf = f => { const t = does(f), k = shop.tools[t].kind; return t === 'hand' || k === 'heavy' || k === 'drain' ? null : t; };
    const beats = Math.min(5, fx.length), move = n0 ? .9 : .4, warn = eng ? null : s.warn, d = (eng ? 9 : 2.9 + .35 * beats) * (eng ? 1 : fast) + (warn ? 1.6 : 0) + (back && tq.length ? .8 : 0), pull = eng ? 5 : 1.15 * fast + .1;
    const T0 = back ? move + pull : move + (warn ? .8 : 0), w = beats ? (d - pull - (back ? move + .35 : T0)) / beats : 0;
    const list = fx.map((f, n) => { const g = Math.floor(n * beats / fx.length), first = n === Math.ceil(g * fx.length / beats), a0 = T0 + g * w + w * .1; return { f, a: a0, b: a0 + w * .8, tool: first ? toolOf(f) : null }; });
    const out = back ? [move * .55, move * .55 + pull - (eng ? .4 : .1)] : [d - pull, d - (eng ? .4 : 0)];
    steps[r.i] = { id: key, way, fx: list, out, pull: eng };
    const S = {}, g = new Map(), sub = [], num = eng ? null : number(care, id), fluid = s.prep && !drained.has(s.prep) && !eng && !hangs(id) ? FLUID[s.prep] : null;
    for (const k of ['hood', 'lift', 'doors', 'slides', 'hatch']) S[k] = (set[k] ?? 0) === (goal[k] ?? 0) ? goal[k] ?? 0 : [set[k] ?? 0, goal[k] ?? 0, 0, Math.min(1.2, d * .4)];
    for (const f of fx) { const t = shop.toolName({ ...f.group, t: does(f) }); g.set(t, (g.get(t) ?? 0) + 1); }
    const tools = [...g].slice(0, 2).map(([t, n], i) => t === 'By hand' ? (i ? 'by hand' : t) : `${n} × ${t}`).join(' and ');
    if (fluid) { drained.add(s.prep); if (!back) sub.push(`${fluid[1]} first.`); }
    if (tools) sub.push(tools);
    if (back) {
      const bolts = fx.some(f => ['hex', 'nut', 'lug', 'flare'].includes(f.group.k));
      if (tq.length) sub.push(tq.length > 3 ? `${tq.length} different torques. The job sheet has them all.` : tq.length > 1 ? tq.join('; ') : `Tighten to ${tq[0]}`);
      else if (bolts) sub.push('No torque in our books. Take it from your manual.');
      if (num) sub.push(`Toyota ${num}`);
    } else {
      if (hangs(id)) sub.push('The hose stays on. Hang the caliper from a wire, never by its hose.');
      if (tq.length === 1 || num) sub.push([num ? `Toyota ${num}` : null, tq.length === 1 ? `Goes back on at ${tq[0]}` : null].filter(Boolean).join('. '));
    }
    if (warn) sub.push(warn);
    const cues = list.filter(f => f.tool).map(f => ({ t: f.a, kind: shop.tools[f.tool].kind, len: f.b - f.a }));
    cues.push(back ? { t: out[1] - .1, kind: eng ? 'heavy' : 'set', len: .2 } : { t: d - pull + .25, kind: eng ? 'heavy' : 'set', len: eng ? 3 : .2 });
    if (back && tq.length) cues.push({ t: list.at(-1)?.b ?? d - .4, kind: 'click', len: .1 });
    shots.push({ d, set: S, step: r.i, cam: join(last, cam, move), look: back ? [{ hot: [] }, { t: out[1], hot: eng ? [] : [key] }] : [{ hot: eng ? [] : [key] }, { t: d - pull, hot: [] }], cap: { k: `${j.name}, ${n0 + 1} of ${N}`, t: eng ? (back ? 'Raise the engine in' : 'Lower the engine out') : van.get(id).name, s: sub, at: n0 ? .15 : .3 }, cues, stop: 8 });
    set = goal;
    last = cam;
  });
  // opening: the whole van, then in; and the end: what it looks like now
  const many_ = `${many(N, 'part')} ${back ? 'to go back on' : 'off'}, ${many(R.reduce((s, r) => s + r.fx.length, 0), 'fastener')} ${back ? 'to do up' : 'undone'}`, S0 = Object.fromEntries(Object.entries(shots[0].set).map(([k, v]) => [k, typeof v === 'number' ? v : v[0]])), up = S0.lift ?? 0, lift = set.lift ?? 0, all = N - 1 + .5;
  const fill = [...drained].map(k => FILL[k]).filter(Boolean);
  shots.unshift({ d: 3.6, set: S0, step: back ? all : -1, cam: { path: rail([[-4.6, -2.9, 1.7 + up * .3], [1.0, 0, .85 + up * .8], 26], [[-4.1, -2.4, 1.6 + up * .3], [.8, 0, .85 + up * .8], 27]) }, title: { t: back ? `${j.name}: back together` : j.name, s: many_, at: .5 }, stop: 5.6 });
  const E1 = back ? Object.fromEntries(Object.entries(set).map(([k, v]) => [k, [v, 0, .2, 2.6]])) : set, h1 = back ? 0 : lift;
  shots.push({ d: 5, set: E1, step: back ? -1 : all, cam: { path: rail([[-4.4, -3.0, 1.7 + h1 * .3], [.6, 0, .8 + h1 * .8], 26], [[-4.8, -3.3, 1.8 + h1 * .3], [.8, 0, .85 + h1 * .8], 26]) }, title: back ? { t: 'Back together', s: `${fill.length ? `Now fill up: ${fill.join(', ')}. ` : ''}Check every torque against your van’s own manual.`, at: .4 } : { t: 'It is off', s: 'It goes back on in the reverse order. Check sockets and torques against your van’s own manual.', at: .4 }, stop: 8 });
  const used = new Set(steps.flatMap(x => x.fx.map(f => f.tool)).filter(Boolean));
  if (steps.some(x => x.pull)) used.add('tjack');
  van.off.clear();
  for (const k in van.target) van.now[k] = van.target[k] = 0;
  return { id: j.id + (back ? '-back' : ''), title: j.name, shots, steps, back: !!back, tools: [...used], in: .6, out: 0 };
}

// ---- a fault code: what it means, the way of its wire, what to check ------------------------------------------------------------
export function code(app, c) {
  const { van, care } = app, ids = [...new Set(c.check.map(x => x[1]))], main = ids.filter(i => !/^harness/.test(i)), first = main[0] ?? ids[0], shots = [], name = id => van.get(id).name;
  care.draw(c);
  const ctr = id => van.box([id]).getCenter(new V3()), see = id => { const p = ctr(id), out = p.clone().sub(B(1.2, 0, .6)); return p.x < .7 ? [-.8, p.z > 0 ? -.5 : .5, .55] : [out.x, -out.z, .5]; };
  shots.push({ d: 4.2, set: {}, cam: { path: rail([[-3.6, -2.3, 1.75], [.35, 0, .75], 28], [[-2.9, -1.75, 1.6], [.2, 0, .74], 30]) }, look: { ghost: true, xray: true, hot: main }, title: { t: c.code, s: `${c.title}. ${c.says}`, at: .4, y: .66 } });
  if (c.wire.length) {
    const W = c.wire.map(w => care.data.wires[w].map(Ba)), P = W[0], curve = new THREE.CatmullRomCurve3(P, false, 'centripetal'), len = curve.getLength(), d = clamp(4 + len * 1.2, 5, 8), off = new V3(-.62, .42, .30), src = P[0], end = P.at(-1);
    const [near, label] = care.data.plugs[c.wire[0]];
    shots.push({
      d: d + 2.2, set: {}, wire: [1.2, d], cam: { ease: [1.2, d], path: k => { const a = curve.getPointAt(k); return { p: a.clone().addScaledVector(off, 1 + .25 * Math.sin(k * Math.PI)), a, mm: 28 }; } }, look: { ghost: true, xray: true, hot: [near], solid: ['ecu'] },
      marks: [{ p: src, t: label, s: label === name(near) ? number(care, near) : null, d: [.10, -.16], at: .3, to: 2.6 }, { p: end, t: 'Engine computer', s: number(care, 'ecu'), d: [.10, -.16], at: d - .3 }],
      cap: { k: c.code, t: W.length > 1 ? `Follow the wires: ${W.length} of them` : 'Follow the wire', s: `${label} to engine computer. ${care.data.guess.includes(c.wire[0]) ? 'Plug and way are estimates.' : 'The way in between is an estimate.'}` }, stop: 11
    });
  }
  c.check.forEach(([what, id], i) => {
    const wire = /^harness/.test(id), cam = wire ? { path: rail([[-1.9, -.9, 1.45], [0, 0, .75], 26], [[-1.75, -.7, 1.4], [0, 0, .75], 26]) } : stand(van, [id], { dir: see(id), mm: 30, fit: 2.1, min: .22 });
    shots.push({ d: 3, set: {}, wire: wire && c.wire.length ? [-1, 0] : null, cam: join(shots.length > 1 && i ? shots.at(-1).cam : null, cam, .8), look: { ghost: true, xray: true, hot: [id] }, cap: { k: `${c.code}, check ${i + 1} of ${c.check.length}`, t: what, s: [name(id), number(care, id) ? `Toyota ${number(care, id)}` : null].filter(Boolean).join(', ') }, stop: 11 });
  });
  shots.push({ d: 4.2, set: {}, cam: { path: rail([[-3.4, 2.2, 1.6], [.4, 0, .75], 28], [[-3.7, 2.4, 1.7], [.5, 0, .75], 28]) }, look: { xray: true, hot: main }, title: { t: 'Test before you buy', s: `A code names a circuit, not a broken part. From ${care.data.sources[c.src].name}.`, at: .4, y: .7 } });
  return { id: c.code, title: `${c.code}: ${c.title}`, shots, in: .6, out: 0 };
}

// ---- the reel -------------------------------------------------------------------------------------------------------------------
export function reel(app) {
  const { van, care, ui } = app, c = id => () => van.get(id).group.localToWorld(van.get(id).rel.getCenter(new V3())), n = {}, spec = ui.specs?.rows ?? [], good = spec.filter(r => r.ok).length;
  for (const p of van.parts.values()) { const k = van.srcOf(p); n[k] = (n[k] ?? 0) + 1; }
  const slot = i => { const [x, y, z] = app.fuses.data.boxes.side.names[i].p; return B(x, y, z); };              // a relay in the long box
  const long = van.box(['bumper_f', 'bumper_r']);                                      // the drawing measures the model; the numbers on it are the published ones
  const shots = [
    { d: 5.4, stop: 2.8, cam: { path: rail([[-1.75, -1.15, .52], [-.45, -.45, .66], 50], [[-1.95, -.62, .60], [-.55, -.30, .66], 46]) }, title: { t: '2003 Toyota Sienna', s: 'A reference model, part by part', at: 1.1 } },
    { d: 5.2, stop: 4, clear: true, cam: { path: rail([[-4.3, -3.0, .85], [1.0, 0, .78], 32], [[-3.2, -3.9, 1.05], [1.2, 0, .78], 30]) }, cap: { t: 'Shape and color from the real van', s: 'Measured in photos of the same model, held to the published length.' } },
    {
      d: 6, clear: true, style: 'cad', cam: { path: rail([[1.62, -17, .52], [1.62, 0, .52], 80], [[1.62, -17, .52], [1.62, 0, .52], 86]) }, cap: { t: 'Outside sizes as published', s: 'Length, wheelbase and height, in millimeters.' },
      dims: [{ a: B(long.min.x, 0, .42), b: B(long.max.x, 0, .42), o: new V3(0, -.86, 0), t: '4,930', at: .5 }, { a: B(0, -.8, .334), b: B(2.9, -.8, .334), o: new V3(0, -.50, 0), t: '2,900', at: 1.1 }, { a: B(3.7, -.56, 0), b: B(3.7, -.56, van.box(['roof_rail_l']).max.y), o: B(.62, 0, 0), t: '1,710', at: 1.7 }]
    },
    { d: 6, stop: 5.6, set: { hood: [0, 1, .1, 2.2] }, cam: { ease: [0, 6], path: rail([[-2.7, -1.0, 1.25], [-.35, -.05, .85], 28], [[-1.75, -.45, 1.75], [-.2, 0, .82], 26], [[-1.35, .1, 1.85], [-.12, .05, .8], 27]) }, cap: { t: 'Under the hood, part by part', s: 'Most parts carry Toyota’s own part number.' }, cues: [{ t: .3, kind: 'pull', len: .3 }],
      marks: [{ p: c('alternator'), t: 'Alternator', s: number(care, 'alternator'), d: [-.10, -.10], at: 2.8 }, { p: c('plenum'), t: 'Intake plenum', s: number(care, 'plenum'), d: [-.12, -.22], at: 3.2 }, { p: c('master_cyl'), t: van.get('master_cyl').name, s: number(care, 'master_cyl'), d: [.06, -.13], at: 3.6 }] },
    { d: 6, stop: 5.6, set: { hood: 1 }, look: { gone: ['fuse_lid', 'fuse_lid_2'] }, cam: { ease: [0, 6], path: rail([[-.95, -.75, 1.50], [-.30, -.62, .84], 30], [[-.62, -.62, 1.28], [-.29, -.68, .85], 30]) }, cap: { t: '54 fuses, each in its slot', s: 'Say what went dead, and the van shows the fuse.' } },
    { d: 5.6, stop: 2.8, set: { hood: [1, 0, 0, .1] }, look: { gone: ['seat_driver', 'seat_pass'] }, cam: { ease: [0, 5.6], path: rail([[1.72, -.06, 1.24], [.84, -.16, .88], 22], [[1.42, .0, 1.10], [.84, -.04, .84], 24]) }, cap: { t: 'The dash, dial by dial', s: 'Drawn after the 2003 owner’s manual.' } },
    { d: 6.4, stop: 8, run: 5.2, cam: { path: rail([[-1.75, -1.05, 1.05], [-.1, .03, .60], 34], [[-1.72, 1.15, 1.0], [-.08, .03, .60], 34]) }, look: { ghost: true, xray: true, solid: ['crankshaft', 'timing_belt', 'cams_f', 'cams_r', 'cam_pulley_f', 'cam_pulley_r', 'crank_sprocket', 'flexplate', 'valves_f', 'valves_r', ...[1, 2, 3, 4, 5, 6].flatMap(i => ['piston_' + i, 'rod_' + i, 'plug_' + i])] }, cap: { t: 'The 3.0 liter V6, turning', s: 'Bore 87.5 mm, stroke 83.0 mm. Orange pushes, gray clears out, blue draws in, violet squeezes.' } },
    { d: 6, stop: 8, set: { engine: [0, 1, .3, 3.6] }, cam: { path: rail([[-2.1, 1.3, 1.25], [-.1, 0, .8], 26], [[-2.35, .35, 1.4], [-.05, 0, .86], 24]) }, look: { ghost: true, xray: true, solid: ['Engine'] }, cap: { t: 'Checked against published sizes', s: spec.length ? `${good} of ${spec.length} match the model.` : 'Compared one by one.' } },
    { d: 7, stop: 5.6, set: { lift: [0, 1.75, 0, 3.4] }, cam: { ease: [.2, 6.8], path: rail([[-4.4, -1.9, 1.35], [.6, 0, 1.0], 26], [[-2.6, -.7, 1.15], [.9, 0, 1.75], 24], [[-1.0, .30, 1.10], [1.3, 0, 2.02], 21]) }, cues: [{ t: 0, kind: 'heavy', len: 3.3 }], cap: { t: 'Room to look underneath', s: 'Exhaust, fuel tank, axles, brake and fuel lines, down to the nuts.' }, marks: [{ p: c('catalyst'), t: 'Catalytic converter', d: [-.12, .10], at: 4.9 }, { p: c('fuel_tank'), t: 'Fuel tank', d: [.10, .10], at: 5.2 }] },
    { d: 7, stop: 8, live: { k: 'fans', plan: [[0, { key: 0, temp: 40, ac: 0 }], [.9, { key: 1, temp: 80, ac: 0 }], [2.5, { key: 1, temp: 96, ac: 0 }], [4.7, { key: 1, temp: 101, ac: 0 }]] }, cam: { ease: [.2, 6.8], path: rail([[.62, .55, 1.62], [-.36, -.18, .66], 27], [[.18, .36, 1.34], [-.42, -.14, .62], 27]) }, look: { ghost: true, xray: true, solid: ['fan_l', 'fan_r', 'fuse_box_2', 'fuses_2', 'thermostat'], gone: ['fuse_lid_2'] }, cap: { t: 'Circuits that work', s: 'Real relays, real wire colors. Only the way of the wires is an estimate.' }, marks: [{ p: slot(3), t: 'Relay No. 3 pulls in: slow', d: [.05, -.16], at: 2.7, to: 4.5 }, { p: slot(2), t: 'No. 1 and 2 let go: fast', d: [.05, -.16], at: 4.9 }] },
    { d: 6.4, stop: 11, set: { explode: [0, 1, .2, 4.6] }, cam: { path: rail([[-4.7, -2.4, 1.6], [1.3, 0, .9], 26], [[-5.2, -3.7, 2.7], [1.3, 0, 1.75], 21]) }, cap: { t: `${van.parts.size} parts`, s: 'Each one can be looked at, measured, and taken off with the right tool.' }, look: {} },
    { d: 6.4, stop: 11, set: { explode: 1 }, cam: { path: rail([[-5.2, -3.7, 2.7], [1.3, 0, 1.75], 21], [[-4.6, -4.6, 3.1], [1.3, 0, 1.75], 21]) }, look: [{}, { t: .5, truth: true }], legend: ['meas', 'pub', 'der', 'pho', 'est'].filter(k => n[k]).map(k => ({ k, n: n[k], t: { meas: 'Measured on a real van', pub: 'Published size', der: 'Worked out from published numbers', pho: 'Measured in photos', est: 'Estimated by eye' }[k] })), cap: { t: 'It tells you how sure it is', s: 'Every part carries the source of its size.' } },
    { d: 6.6, stop: 4, clear: true, set: { explode: [1, 0, 0, 3.0] }, cam: { path: rail([[-4.9, 3.3, 2.0], [1.2, 0, 1.25], 24], [[-3.9, 2.6, 1.05], [.9, 0, .80], 30]) }, title: { t: '2003 Sienna', s: 'Every size says where it comes from', at: 3.2, y: .74 } }
  ];
  return { id: 'reel', title: 'The van, part by part', shots, in: 1.4, out: 1 };
}

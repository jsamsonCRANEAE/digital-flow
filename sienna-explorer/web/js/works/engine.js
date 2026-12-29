// Mechanisms of the engine, its helpers and the electrics. How a mechanism is written is explained in ../works.js.
import { D, add, sub, mix, clamp, ease, turned, near, unit, norm, dot, cross } from './kit.js';

const UP = [0, 0, 1], RIGHT = [0, 1, 0], BACK = [1, 0, 0], TAU = 2 * Math.PI;
const CRANK = [-.107, 0, .470], LEAN = 15.8 * Math.PI / 180;
const van = p => add(turned(p, CRANK, RIGHT, LEAN), [-.053, -.002, -.036]);                      // from the engine bench into the van
const rpm = { k: 'rpm', type: 'range', name: 'Engine speed', min: 0, max: 5000, v: 900, step: 50, say: v => v < 1 ? 'Off' : `${Math.round(v)} rpm` };
const all = (s, a) => s.lab.asm.get(a).pieces.map(p => p.id);
const only = (r, ids, n = 0) => { for (const i of ids) r.parts.get('b:' + i).copies.forEach((g, k) => { g.o.visible = k === n; }); };
const line = (...p) => p;

export const ENGINE = [
  {
    for: ['crankshaft', 'piston_1', 'piston_2', 'piston_3', 'piston_4', 'piston_5', 'piston_6', 'rod_1', 'rod_2', 'rod_3', 'rod_4', 'rod_5', 'rod_6', 'block', 'main_caps', 'gasket', 'head', 'flexplate', 'crank_pulley', 'rear_seal', 'engine_cover'], name: 'How the engine makes power', dir: [-.75, -.75, .5],
    about: 'Suck, squeeze, bang, blow: each cylinder does these four in two turns of the crankshaft. Six cylinders take turns, so one of them always pushes.',
    role: { crankshaft: 'turns the up and down of the pistons into rotation.', block: 'holds the six cylinders and the crankshaft in line.', main_caps: 'clamp the crankshaft in the block. They take the full push of every firing.', gasket: 'seals fire, oil and coolant between block and head.', head: 'closes the cylinders and holds valves and plugs.', flexplate: 'hands the power to the gearbox.', crank_pulley: 'drives the belts, and its rubber ring swallows the jerks of the crankshaft.', rear_seal: 'keeps the oil in where the crankshaft leaves the engine.', engine_cover: 'only makes it look tidy and quieter.', ...Object.fromEntries([1, 2, 3, 4, 5, 6].flatMap(n => [['piston_' + n, 'is pushed down by the burning gas once in every two turns.'], ['rod_' + n, 'links the piston to the crankshaft.']])) },
    solid: s => ['crankshaft', 'flexplate', 'crank_pulley', ...[1, 2, 3, 4, 5, 6].flatMap(n => ['piston_' + n, 'rod_' + n]), ...(['main_caps', 'rear_seal'].includes(s.id) ? [s.id] : [])], ghost: ['block', 'head_r', 'head_f', 'oil_pan'],
    inputs: [{ k: 'a', type: 'range', name: 'Turn the crankshaft', min: 0, max: 720, loop: true, auto: 90, step: 1, say: v => `${Math.round(v)}° of 720°` }],
    init(r, s) { s.gas = [1, 2, 3, 4, 5, 6].map(n => { const t = s.van.get('piston_' + n).tag; return { n, t, g: r.extra('gas' + n, () => r.pipe(.0425)) }; }); },
    pose(r, s) {
      const th = s.a * Math.PI / 180, v = s.van; for (const q of r.parts.values()) if (q.part?.tag?.anim) r.engine(q.id, th);
      const keep = v.theta; v.theta = th;
      for (const { n, t, g } of s.gas) { const a = Math.PI / 6 * t.bank, d = [Math.sin(a), 0, Math.cos(a)], top = .214, bot = v.pistonH(t) + .0225, c = t.c, ph = (((th - (n - 1) * TAU / 3) % (2 * TAU)) + 2 * TAU) % (2 * TAU) / Math.PI, k = Math.floor(ph); g.rest.makeScale(1, Math.max(.002, top - bot), 1); g.aim([0, 0, 0], UP, add(c, d, (top + bot) / 2), add(c, d, (top + bot) / 2 + 1)); g.o.material.color.set(['#ff6a00', '#8d8478', '#3aa0ff', '#9a4dff'][k]); g.o.material.opacity = k === 0 ? .85 - .45 * ph : .45; if (n === s.own) s.ph = k; if (k === 0) s.fire = n; }
      v.theta = keep; s.own = +(s.id.match(/_(\d)$/)?.[1] ?? 1);
    },
    tell: s => ['Power: the burning gas pushes the piston down. This is the only stroke that gives anything.', 'Exhaust: the piston comes up and pushes the burnt gas out.', 'Intake: the piston goes down and draws in air and fuel.', 'Compression: both valves are shut, and the piston squeezes the mixture to about a tenth.'][s.ph ?? 0].replace(/^/, `Cylinder ${s.own ?? 1}. `),
    meters: s => [['Pushing now', `cylinder ${s.fire ?? 1}`], ['Firing order', '1 2 3 4 5 6']],
    note: 'Orange is burning gas, gray is exhaust, blue is fresh air and fuel, purple is squeezed. Stroke, rod length and crank angles are the model’s own.'
  },
  {
    for: ['valves', 'cams', 'head', 'cam_valves', 'valve_cover', 'oil_cap'], name: 'Valves and camshafts',
    views: [{ name: 'First cylinder', of: s => [.06, s.first[0].y - .02, s.C.in[2] - .06, .09], dir: [-.35, 1, .25] }], dir: [-.75, .75, .4], pieces: ['heads_r', 'cams_r'],
    about: 'The camshafts turn at half the speed of the crankshaft. Their egg-shaped lobes push the valves open, and springs shut them again.',
    role: { valves: 'let the mixture in and the exhaust out.', cams: 'their shape decides when a valve opens, how far and how long.', head: 'carries it all.', valve_cover: 'keeps the oil in that splashes around the camshafts.', cam_valves: 'send oil to the controller on the intake camshaft.', oil_cap: 'closes the hole where you pour the oil in.' },
    inputs: [{ k: 'a', type: 'range', name: 'Turn the crankshaft', min: 0, max: 720, loop: true, auto: 100, step: 1, say: v => `${Math.round(v)}° of 720°` }],
    init(r, s) {
      r.bench('head', 'ghost'); for (const i of ['valve_in', 'valve_ex', 'retainer', 'keeper', 'lifter', 'shim', 'valve_spring', 'valve_spring_in', 'valve_spring_ex', 'cam_in', 'cam_ex', 'sub_gear']) r.bench(i); r.bench('spring_seat', 'glass');
      const P = id => s.lab.piece.get(id), C = { in: at3(P('cam_in')), ex: at3(P('cam_ex')) };
      s.C = C; s.set = [];
      for (const k of ['in', 'ex']) {
        const cam = r.camPoints('cam_' + k), c = C[k], L = P('valve_' + k).at.length;
        for (let j = 0; j < L; j++) {
          const q = pose3(P('valve_' + k).at[j]), d = q.z, y = q.p[1], pts = cam.filter(v => Math.abs(v[1] - y) < .006), h = [];
          for (let i = 0; i < 180; i++) { const w = i / 180 * TAU, a = Math.cos(w), b = Math.sin(w); let m = -1; for (const v of pts) { const X = v[0] - c[0], Z = v[2] - c[2], u = (X * a + Z * b) * d[0] + (Z * a - X * b) * d[2]; if (u > m) m = u; } h.push(m); }
          const base = Math.min(...h); s.set.push({ k, j, d, y, p: q.p, h: h.map(x => Math.max(0, x - base - .0003)) });
        }
      }
      const like = (id, f) => { const L = P(id), G = r.parts.get('b:' + id).copies; return G.map((g, j) => { const q = pose3(L.at[j]), v = s.set.reduce((a, b) => cost(q, b) < cost(q, a) ? b : a); return { g, v, q }; }); }, cost = (q, v) => Math.abs(q.p[1] - v.y) * 4 + Math.abs(dot(q.z, v.d) < 0 ? 1 + dot(q.z, v.d) : 1 - dot(q.z, v.d)) + (v.k === 'in' ? Math.abs(q.p[0] - .02) : Math.abs(q.p[0] - .08));
      s.move = ['valve_in', 'valve_ex', 'retainer', 'keeper', 'lifter', 'shim'].flatMap(i => like(i)); s.springs = ['valve_spring', 'valve_spring_in', 'valve_spring_ex'].flatMap(i => like(i).map(e => ({ ...e, len: P(i).size[2] / 1000 })));
      s.first = [...s.set].sort((a, b) => b.y - a.y);
    },
    pose(r, s) {
      const w = s.a * Math.PI / 360, lift = v => { const x = ((v.k === 'in' ? w : -w) / TAU % 1 + 1) % 1 * 180, i = Math.floor(x), f = x - i; return v.h[i % 180] * (1 - f) + v.h[(i + 1) % 180] * f; };
      r.bench('cam_ex')[0].turn(s.C.ex, RIGHT, -w); r.bench('sub_gear')[0].turn(s.C.ex, RIGHT, -w); r.bench('cam_in')[0].turn(s.C.in, RIGHT, w);
      const L = new Map(s.set.map(v => [v, lift(v)]));
      for (const { g, v } of s.move) g.move(v.d, L.get(v) - v.h[0]);
      for (const { g, v, q, len } of s.springs) g.grow(q.p, v.d, 1 - (L.get(v) - v.h[0]) / len);
      const at1 = k => Math.max(...s.first.filter(v => v.k === k).slice(0, 2).map(v => L.get(v))); s.i = at1('in'); s.e = at1('ex');
    },
    tell: s => s.i > .0006 && s.e > .0006 ? 'Both are open for a moment: the leaving exhaust helps to pull the fresh air in.' : s.i > .0006 ? 'The intake valves of the first cylinder are open. Fresh air rushes in.' : s.e > .0006 ? 'The exhaust valves of the first cylinder are open. The burnt gas leaves.' : 'All shut at the first cylinder: it is squeezing or burning.',
    meters: s => [['Intake valve, first cylinder', `${(1000 * (s.i ?? 0)).toFixed(1)} mm open`], ['Exhaust valve, first cylinder', `${(1000 * (s.e ?? 0)).toFixed(1)} mm open`]],
    note: 'How far each valve opens is measured on the drawn lobes at every angle, not made up. Lobe heights are Toyota’s: 42.16 mm for intake, 42.01 mm for exhaust.'
  },
  {
    for: ['cams', 'cam_valves', 'cam_pulley'], name: 'Variable valve timing', dir: [-.5, -1, .3], pieces: ['controller'],
    about: 'The intake camshaft hangs in its gear by oil. The computer lets oil in on one side of three vanes and out on the other, and the camshaft turns ahead of its gear.',
    role: { cam_valves: 'its slide sends the oil to one side of the vanes or the other.', cams: 'the intake camshaft carries the vanes.', cam_pulley: 'keeps turning at half the crankshaft’s speed, whatever the controller does.' },
    inputs: [{ k: 'v', type: 'range', name: 'Intake valves open earlier', min: 0, max: 30, auto: 14, step: .5, say: v => `${Math.round(v)}° at the camshaft, ${Math.round(v * 2)}° at the crankshaft` }],
    init(r, s) { const L = all(s, 'controller'); for (const i of L) r.bench(i, i === 'ctl_housing' ? 'glass' : ['vvt_rotor', 'lock_nut'].includes(i) ? 'ghost' : 'solid'); only(r, L.filter(i => !['ctl_bolt', 'ctl_seal', 'ctl_seal_spring'].includes(i))); for (const i of ['ctl_bolt', 'ctl_seal', 'ctl_seal_spring']) { const c = r.parts.get('b:' + i).copies; c.forEach((g, k) => { g.o.visible = k < c.length / 2; }); } s.c = at3(s.lab.piece.get('ctl_vane')); s.oil = [0, 1, 2].map(k => { const a0 = k * TAU / 3 + .5; return r.flow('oil' + k, Array.from({ length: 9 }, (_, i) => [s.c[0] + .027 * Math.cos(a0 + i * .10), s.c[1] - .012, s.c[2] + .027 * Math.sin(a0 + i * .10)]), { color: '#ffb02e', size: .0022, gap: .006 }); }); },
    pose(r, s, J, dt) { const a = s.v * Math.PI / 180, v = dt ? (s.v - (s.was ?? s.v)) / dt : 0; if (dt) s.was = s.v; for (const i of ['ctl_vane', 'ctl_seal', 'ctl_seal_spring', 'vvt_rotor', 'lock_nut', 'ctl_lock_pin', 'ctl_lock_spring']) for (const g of r.bench(i)) g.turn(s.c, RIGHT, a); if (s.v > .5) for (const g of r.bench('ctl_lock_pin')) g.move([0, -.004, 0]); s.oil.forEach(f => { f.on = Math.abs(v) > 1; f.speed = Math.sign(v) * .03; }); },
    tell: s => s.v < .6 ? 'At rest, a pin locks the vanes to the housing. So it starts without rattling.' : s.v < 12 ? 'Oil pressure has pushed the pin back. The vanes move ahead.' : s.v < 24 ? 'Middle speeds: the intake opens earlier. More air, more pull, less fuel.' : 'As far as it goes: 30 degrees at the camshaft.',
    note: 'The 30 degrees are Toyota’s. The oil in the chambers is only hinted at.'
  },
  {
    for: ['timing_belt', 'cam_pulley', 'crank_sprocket', 'idler', 'tensioner', 'timing_cover_i', 'timing_cover_u', 'timing_cover_l', 'water_pump', 'crank_sensor'], name: 'Timing belt', dir: [-.45, 1, .3], pieces: ['timing', 'tensioner', 'cooling'],
    about: 'A toothed belt with 211 teeth ties the camshafts to the crankshaft: 24 teeth below, 48 above, so the camshafts turn exactly half as fast. If it slips one tooth, the engine runs badly. If it breaks, the van stops.',
    role: { tensioner: 'an oil-filled plunger keeps the belt tight as it warms up and wears.', idler: 'guides the belt round the corner.', water_pump: 'runs on the smooth back of the same belt.', cam_pulley: 'has 48 teeth, twice as many as the crankshaft’s sprocket.', crank_sprocket: 'has 24 teeth and carries the wheel that the crankshaft sensor reads.', crank_sensor: 'counts the teeth of a wheel on the crankshaft and tells the computer where the pistons are.', timing_cover_i: 'keeps dirt and oil off the belt.', timing_cover_u: 'keeps dirt and oil off the belt.', timing_cover_l: 'keeps dirt and oil off the belt.' },
    inputs: [{ k: 'a', type: 'range', name: 'Turn the crankshaft', min: 0, max: 720, loop: true, auto: 70, step: 1, say: v => `${Math.round(v)}° of 720°` }],
    init(r, s, J) {
      for (const i of ['crank_sprocket', 'cam_pulley_rh', 'cam_pulley_lh', 'cam_pulley_bolt', 'timing_idler_1', 'timing_idler_2', 'idler_1_arm', 'idler_1_pivot', 'idler_1_bolt', 'idler_2_bolt', 'crank_pulley_bolt', ...all(s, 'tensioner').filter(i => i !== 'tens_body'), 'pump_pulley']) r.bench(i);
      r.bench('timing_belt', 'glass'); r.bench('tens_body', 'glass'); r.bench('pump_body', 'ghost'); r.bench('timing_cover_3', 'ghost');
      s.dots = r.flow('belt', [...J.belt, J.belt[0]], { color: '#ffb02e', size: .0042, gap: .024, fade: 1e-6 }); s.per = 1.688 / 211;
      const P = i => at3(s.lab.piece.get(i)); s.ax = { c: P('crank_pulley_bolt'), r: P('cam_pulley_bolt'), l: at3(s.lab.piece.get('cam_pulley_bolt'), 1), i1: P('timing_idler_1'), i2: P('timing_idler_2'), w: P('pump_pulley') };
    },
    pose(r, s) {
      const w = -s.a * Math.PI / 180, run = -w * .0306; r.bench('crank_sprocket')[0].turn(s.ax.c, RIGHT, w); r.bench('crank_pulley_bolt')[0].turn(s.ax.c, RIGHT, w);
      r.bench('cam_pulley_rh')[0].turn(s.ax.r, RIGHT, w / 2); r.bench('cam_pulley_lh')[0].turn(s.ax.l, RIGHT, w / 2); r.bench('cam_pulley_bolt')[0].turn(s.ax.r, RIGHT, w / 2); r.bench('cam_pulley_bolt')[1].turn(s.ax.l, RIGHT, w / 2);
      r.bench('timing_idler_1')[0].turn(s.ax.i1, RIGHT, run / .0317); r.bench('timing_idler_2')[0].turn(s.ax.i2, RIGHT, run / .0317); r.bench('pump_pulley')[0].turn(s.ax.w, RIGHT, run / .0282);
      s.dots.speed = 0; s.dots.at = ((s.belt ?? 1) * run % s.dots.L + s.dots.L) % s.dots.L;
    },
    tell: s => s.a < 12 || s.a > 708 ? 'Cylinder 1 is at the top, and all three marks stand straight up. This is how a new belt goes on.' : Math.abs(s.a - 360) < 12 ? 'One full turn of the crankshaft: the camshafts have made only half a turn.' : 'The crankshaft pulls, the tensioner keeps the slack side tight.',
    meters: s => [['Crankshaft', `${(s.a / 360).toFixed(2)} turns`], ['Camshafts', `${(s.a / 720).toFixed(2)} turns`]],
    note: 'Belt path after Toyota’s drawing. The dots ride with the belt.'
  },
  {
    for: ['oil_pump', 'oil_filter', 'oil_pan', 'oil_pickup', 'dipstick', 'oil_cap'], name: 'Oil circuit',
    views: [{ name: 'Rotors', of: s => [...s.c, .055], dir: [-.35, 1, .1] }], dir: [-1, .5, .15], pieces: ['oil_pump', 'oil'],
    about: 'The crankshaft turns a rotor with ten lobes inside a ring with eleven hollows. The pockets between them grow, draw oil in, shrink and press it out.',
    role: { oil_pump: 'sits right on the nose of the crankshaft.', oil_filter: 'catches the metal dust and soot. Change it with the oil.', oil_pan: 'holds the stock of oil and cools it.', oil_pickup: 'sucks the oil through a sieve at the lowest point.', dipstick: 'shows the level. Read it a few minutes after the engine has stopped.', oil_cap: 'closes the hole where you pour the oil in.' },
    inputs: [{ ...rpm, v: 1500 }],
    init(r, s) {
      for (const i of ['rotor_drive', 'rotor_driven', 'relief_valve', 'relief_spring', 'relief_plug', 'oil_strainer', 'oil_filter', 'filter_union']) r.bench(i); r.bench('oil_pump_body', 'ghost'); r.bench('oil_pan_1', 'ghost'); r.bench('oil_pan_2', 'ghost'); if (s.id === 'dipstick') { r.bench('dipstick'); r.bench('dipstick_guide'); }
      s.c = at3(s.lab.piece.get('rotor_drive')); s.q = at3(s.lab.piece.get('rotor_driven')); const c = s.c, o = r.lab.piece.get('oil_strainer');
      s.f = [r.flow('up', line([-.06, .20, .27], [-.05, .22, .33], [-.05, .30, .37], [-.05, .344, .40], [-.075, .344, .445]), { color: '#d79a2b', size: .006, gap: .025 }), r.flow('out', line([-.139, .344, .455], [-.17, .335, .49], [-.231, .331, .49], [-.235, .25, .51], [-.235, .156, .52], [-.29, .156, .52]), { color: '#ffb02e', size: .006, gap: .025 }), r.flow('main', line([-.27, .156, .52], [-.20, .156, .53], [-.107, .156, .60], [-.107, .28, .60], [-.107, -.03, .60]), { color: '#ffcf5a', size: .005, gap: .03 }), r.flow('back', line([-.107, .05, .47], [-.12, .08, .38], [-.09, .15, .28]), { color: '#a8741d', size: .005, gap: .04 })];
    },
    step(s, dt) { s.th = (s.th ?? 0) + dt * Math.min(9, s.rpm / 200); return s.rpm > 0; }, live: s => s.rpm > 0,
    pose(r, s) { r.bench('rotor_drive')[0].turn(s.c, RIGHT, -(s.th ?? 0)); r.bench('rotor_driven')[0].turn(s.q, RIGHT, -(s.th ?? 0) * 10 / 11); const v = s.rpm / 5000, open = clamp((s.rpm - 2600) / 2400); r.bench('relief_valve')[0].move([0, 0, -.009 * open]); r.bench('relief_spring')[0].grow(at3(s.lab.piece.get('relief_plug')), UP, 1 - .2 * open); s.f.forEach((f, i) => { f.on = s.rpm > 0; f.speed = .06 + .30 * v; }); },
    tell: s => s.rpm < 1 ? 'Off. A valve in the filter keeps it full, so the next start is not dry.' : s.rpm < 1200 ? 'Idling: just enough pressure to keep every bearing floating on oil.' : s.rpm < 2700 ? 'More speed, more oil.' : 'Too much pressure now: it pushes the relief valve back, and the surplus runs off to the inlet.',
    note: 'Ten lobes and eleven hollows are counted on Toyota’s drawing. The speed is shown slowed down. From which engine speed the relief valve opens is estimated.'
  },
  {
    for: ['radiator', 'thermostat', 'water_pump', 'hose_upper', 'hose_lower', 'fan', 'fan_shroud', 'fan_shroud_2', 'radiator_cap', 'overflow', 'overflow_hose', 'overflow_bottle', 'water_outlet', 'inlet_housing', 'bypass_hose', 'heater_hoses', 'hose_clamps', 'radiator_mounts', 'slim_hose'], name: 'Cooling',
    views: [{ name: 'Thermostat', of: 'thermostat', k: 3.4, for: ['thermostat', 'bypass_hose', 'inlet_housing'], dir: [-.4, -.7, .8] }, { name: 'Radiator', of: 'radiator', k: 1.1, for: ['radiator', 'radiator_cap', 'fan', 'fan_shroud', 'fan_shroud_2', 'radiator_mounts'], dir: [-1, -.4, .3] }], dir: [-1, -.55, .6],
    about: 'The pump sends coolant through the engine. A valve with wax inside, the thermostat, decides whether it takes the short way back or the long way through the radiator.',
    role: { thermostat: 'opens at 80 to 84 °C, that is 176 to 183 °F.', radiator: 'gives the heat to the air.', water_pump: 'is driven by the timing belt.', fan: 'pulls air through the radiator when the van stands still.', radiator_cap: 'lets pressure build, so the coolant boils only far above 100 °C.', overflow: 'takes up what expands and gives it back.', overflow_hose: 'leads to the reservoir and back.', bypass_hose: 'is the short way for cold coolant.', heater_hoses: 'always carry coolant, so the cabin warms up early.', fan_shroud: 'makes the fan draw through the whole radiator.', fan_shroud_2: 'makes the fan draw through the whole radiator.', hose_upper: 'brings the hot coolant to the radiator.', hose_lower: 'brings the cooled coolant back.', slim_hose: 'we have not identified its job yet.', overflow_bottle: 'hangs on the overflow hose. We have not identified its job yet.', water_outlet: 'collects the hot coolant of both heads.', inlet_housing: 'leads the coolant from the thermostat to the pump.' },
    solid: s => ['water_outlet', 'thermostat', 'water_pump', 'fan_r', 'fan_l', 'radiator_cap', ...(['hose_clamps', 'radiator_mounts', 'slim_hose', 'overflow_bottle', 'inlet_housing', 'bypass_hose'].includes(s.id) ? [s.id] : [])], glass: ['hose_upper', 'hose_lower', 'heater_hoses', 'overflow', 'overflow_hose', 'inlet_housing'], ghost: ['radiator', 'block', 'head_r', 'head_f', 'hvac', 'fan_shroud', 'fan_shroud_2'],
    inputs: [{ k: 'T', type: 'range', name: 'Coolant temperature', min: 20, max: 122, v: 88, auto: 10, step: 1, say: v => `${Math.round(v)} °C, ${Math.round(v * 1.8 + 32)} °F` }],
    init(r, s, J) {
      const P = J.paths, w = van; s.hot = r.flow('up', P.hose_upper[0], { size: .012, gap: .05 }); s.cool = r.flow('low', P.hose_lower[0], { size: .012, gap: .05 });
      s.rad = [-.28, -.10, .10, .28].map((y, i) => r.flow('rad' + i, [[-.5895, y, .80], [-.5895, y, .33]], { size: .010, gap: .05 }));
      s.air = [-.25, 0, .25].flatMap((y, i) => [.45, .62].map((z, k) => r.flow(`air${i}${k}`, [[-.95, y, z], [-.45, y, z]], { color: '#bfe3ff', size: .007, gap: .07, arrow: true })));
      s.jacket = [1, -1].map(b => r.flow('jacket' + b, [w([-.121, .31, .60]), w([-.107 + .05 * b, .20, .60]), w([-.107 + .10 * b, .05, .66]), w([-.107 + .11 * b, .18, .74]), w([-.10, .313, .80]), P.hose_upper[0][0]], { size: .011, gap: .05 }));
      s.short = r.flow('short', [P.hose_upper[0][0], w([-.105, .20, .70]), w([-.105, .04, .702]), w([-.105, -.05, .702]), w([-.107, .10, .66]), w([-.121, .31, .634])], { size: .010, gap: .045 });
      s.ret = r.flow('ret', [P.hose_lower[0].at(-1), w([-.105, -.05, .70]), w([-.107, .10, .66]), w([-.121, .31, .634])], { size: .011, gap: .05 });
      s.heat = [r.flow('h0', P.heater_hoses[0], { size: .008, gap: .045 }), r.flow('h1', P.heater_hoses[1], { size: .008, gap: .045 })]; s.over = r.flow('over', P.overflow_hose[0], { size: .006, gap: .03 });
    },
    live: true,
    pose(r, s, J, dt) {
      const o = s.o = clamp((s.T - 82) / 13), fan = s.on = s.T >= 98 ? 1 : s.T <= 88 ? 0 : s.on ?? 0, c = k => k > .5 ? mixc('#ffb02e', '#ff3b20', (k - .5) * 2) : mixc('#3aa0ff', '#ffb02e', k * 2), H = clamp((s.T - 20) / 80), G = clamp(H - .30);
      s.fan = near(s.fan ?? 0, fan, dt || 0, 1.5); s.ang = (s.ang ?? 0) + (dt || 0) * 16 * s.fan; for (const [i, k] of [[0, 'fan_l'], [1, 'fan_r']]) r.p(k).turn(J.fan[i], BACK, s.ang);
      s.hot.color(c(H)); s.cool.color(c(G)); s.ret.color(c(G)); s.short.color(c(H)); s.rad.forEach(f => f.color(c((H + G) / 2))); s.jacket.forEach(f => f.color(c(H))); s.heat.forEach((f, i) => f.color(c(H - .12 * i)));
      for (const f of [s.hot, s.cool, s.ret, ...s.rad]) { f.on = o > .02; f.speed = .10 + .40 * o; } s.short.on = o < .98; s.short.speed = .40 * (1 - o) + .05; s.jacket.forEach(f => { f.speed = .35; }); s.heat[0].speed = .30; s.heat[1].speed = -.30;
      s.air.forEach(f => { f.on = o > .02; f.speed = .3 + .7 * s.fan; }); s.over.on = s.T > 112; s.over.speed = .10; r.glow(r.p('radiator_cap'), '#ff3b20', s.T > 112 ? .7 : 0);
    },
    tell: s => s.T < 78 ? 'Cold: the thermostat is shut. The coolant takes the short way, so the engine warms up fast. The heater already gets some.' : s.T < 84 ? 'The wax begins to melt and swells. The valve to the radiator opens a crack.' : s.T <= 112 && s.on ? 'Standing in traffic: the fans are on and pull air through. They stop when it is cooler again.' : s.T <= 112 ? 'Warm: this is where the engine likes to run. The coolant goes through the radiator, and the airstream does the rest.' : 'Too hot. The pressure lifts the cap, and coolant runs over into the reservoir. Stop, and never open the cap now.',
    meters: s => [['Thermostat', `${Math.round(100 * (s.o ?? 0))}% open`], ['Fans', (s.fan ?? 0) > .5 ? 'on' : 'off']],
    note: 'Thermostat: Toyota opens it at 80 to 84 °C and wants 10 mm at 95 °C. Fans: on by 98 °C and off again by 88 °C, Toyota’s test values for this engine in the Camry. When it boils over is estimated. The ways inside the block are only hinted at.'
  },
  {
    for: ['alternator', 'belt_alt', 'bracket_alt', 'battery', 'battery_cables'], name: 'How the alternator makes current', dir: [-.7, .8, .35], pieces: ['alternator'],
    about: 'A magnet turns inside a ring of copper wire, and that makes current in the wire. The regulator feeds the magnet just enough to keep the voltage steady.',
    role: { alternator: 'feeds everything while the engine runs.', belt_alt: 'turns it, together with the A/C compressor.', bracket_alt: 'lets you tighten the belt.', battery: 'only starts the engine and helps out at idle. The alternator fills it again.', battery_cables: 'carry the charge to the battery.' },
    inputs: [{ ...rpm, v: 1500 }, { k: 'load', type: 'range', name: 'What is switched on', min: 5, max: 100, v: 30, step: 1, say: v => v < 20 ? `${Math.round(v)} A, just the engine` : v < 45 ? `${Math.round(v)} A, with lights` : v < 75 ? `${Math.round(v)} A, with fan and rear defogger` : `${Math.round(v)} A, everything at once` }],
    init(r, s) {
      s.spin = ['alt_nut', 'alt_pulley', 'alt_shaft', 'alt_fan_front', 'alt_pole', 'alt_field', 'alt_fan_rear', 'alt_slip', 'alt_cover_in', 'alt_cover_out'];
      for (const i of [...s.spin, 'alt_regulator', 'alt_brush', 'alt_brush_spring', 'alt_rect_pos', 'alt_rect_neg', 'alt_diode_pos', 'alt_diode_neg']) r.bench(i); r.bench('alt_stator', 'glass'); for (const i of ['alt_frame_front', 'alt_frame_rear', 'alt_cover', 'alt_brush_holder', 'alt_rect_block']) r.bench(i, 'ghost');
      const c = s.c = at3(s.lab.piece.get('alt_shaft')), ring = Array.from({ length: 25 }, (_, i) => [c[0] + .056 * Math.cos(i * TAU / 24), .3615, c[2] + .056 * Math.sin(i * TAU / 24)]);
      s.f = [r.flow('coil', ring, { color: '#ffd23a', size: .0032, gap: .012, fade: 1e-6 }), r.flow('out', [[c[0] + .03, .3615, c[2] + .05], [c[0] + .02, .31, c[2] + .05], [-.3813, .298, .6424], [-.40, .298, .676]], { color: '#ffd23a', size: .0034, gap: .010 }), r.flow('field', [[-.422, .292, .5788], [c[0] - .02, .2905, c[2]], [c[0], .30, c[2]], [c[0], .34, c[2]]], { color: '#7ad0ff', size: .0026, gap: .008 })];
    },
    step(s, dt) { s.th = (s.th ?? 0) + dt * Math.min(16, s.rpm / 110); s.ph = (s.ph ?? 0) + dt; return s.rpm > 0; }, live: s => s.rpm > 0,
    pose(r, s) {
      const cap = clamp((s.rpm * 2.6 - 1000) / 4200) * 100, amp = s.amp = s.rpm < 500 ? 0 : Math.min(s.load, cap), k = amp / 100; s.short = s.load > cap;
      for (const i of s.spin) for (const g of r.bench(i)) g.turn(s.c, RIGHT, -(s.th ?? 0)); r.glow(r.bench('alt_pole')[0], '#3a8cff', s.rpm > 400 ? .5 * clamp(s.load / Math.max(8, cap)) : 0); r.glow(r.bench('alt_pole')[1], '#ff4a3a', s.rpm > 400 ? .5 * clamp(s.load / Math.max(8, cap)) : 0);
      s.f[0].on = s.f[1].on = amp > 0; s.f[0].speed = Math.sin((s.ph ?? 0) * 9) * .25 * (.3 + k); s.f[1].speed = .05 + .25 * k; s.f[2].on = s.rpm > 400; s.f[2].speed = .02 + .08 * clamp(s.load / Math.max(8, cap));
    },
    tell: s => s.rpm < 500 ? 'Standing still: no current. Everything now runs from the battery.' : s.short ? 'It cannot keep up at this speed. The battery gives the rest, and slowly runs down.' : 'The current in the ring swings back and forth. Eight diodes turn it into a steady one, and the voltage stays put.',
    meters: s => [['Gives', `${Math.round(s.amp ?? 0)} A of ${s.load} A`], ['Voltage', s.rpm < 500 ? 'battery only, about 12.6 V' : s.short ? 'falling below 13 V' : 'about 14 V']],
    note: 'It is rated 100 A. Toyota wants 13.2 to 15.0 V for this engine in the Camry. How much it gives at low speed is a typical curve, not a test.'
  },
  {
    for: ['starter', 'starter_cable', 'battery', 'battery_cables', 'flexplate', 'bell_cover'], name: 'Starting the engine',
    views: [{ name: 'Small gear', of: s => [...s.c.p, .07], dir: [-.75, .3, .5] }], dir: [-.6, -.6, .5], pieces: ['starter', 'crank'],
    about: 'The key sends a small current to a magnet. The magnet throws a small gear into the toothed rim of the engine and at the same moment closes a heavy switch for the motor.',
    role: { starter_cable: 'is thick, because more current flows here than anywhere else in the van.', battery: 'gives a few hundred amps for a second or two.', battery_cables: 'lead the current back.', flexplate: 'has 122 teeth, by our count.', bell_cover: 'closes the housing round the toothed rim.' },
    inputs: [{ k: 'key', type: 'switch', name: 'Turn the key to START' }],
    init(r, s) {
      s.push = ['sta_plunger', 'sta_contact_disc', 'sta_ball', 'sta_pinion_shaft', 'sta_pinion', 'sta_pinion_ring', 'sta_stop', 'sta_pinion_spring', 'sta_spring_retainer']; s.arm = ['sta_armature']; s.idl = ['sta_idler', 'sta_idler_cage', 'sta_idler_roller']; s.clu = ['sta_clutch_gear', 'sta_roller', 'sta_clutch_cover', 'sta_clutch_sleeve', 'sta_clutch_washer'];
      for (const i of [...s.push, ...s.arm, ...s.idl, ...s.clu, 'sta_brush', 'sta_brush_field', 'sta_contact_battery', 'sta_contact_motor', 'sta_field_coil']) r.bench(i); r.bench('sta_switch_coil', 'glass'); for (const i of ['sta_yoke', 'sta_switch_body', 'sta_housing', 'sta_end_cover']) r.bench(i, 'ghost'); r.bench('flex_plate');
      const P = i => at3(s.lab.piece.get(i)); s.c = { p: P('sta_pinion'), a: P('sta_armature'), i: P('sta_idler'), f: P('flex_plate') }; s.x = 0; s.w = 0; s.th = 0;
      s.f = r.flow('amp', [[-.30, -.234, .61], [-.247, -.234, .601], [-.2208, -.234, .597], [-.185, -.234, .592], [-.20, -.25, .63], [-.2111, -.24, .6583], [-.2111, -.20, .6583]], { color: '#ffd23a', size: .0035, gap: .010 });
    },
    step(s, dt) { const was = s.x; s.x = clamp(s.x + dt * (s.key ? 5 : -7)); s.w = near(s.w, s.key && s.x > .9 ? 1 : 0, dt, s.key ? 5 : 3); s.th += dt * s.w * 1.1; return s.key || s.x > 0 || s.w > .004; },
    pose(r, s) {
      const a = s.th * 122 / 13, y = [0, 1, 0]; for (const i of s.push) for (const g of r.bench(i)) { if (/pinion|stop|spring_ret/.test(i)) g.turn(s.c.p, RIGHT, a); g.move(y, .0145 * ease(s.x)); }
      for (const i of s.clu) for (const g of r.bench(i)) g.turn(s.c.p, RIGHT, a); for (const i of s.idl) for (const g of r.bench(i)) g.turn(s.c.i, RIGHT, -a * 40 / 25); for (const i of s.arm) for (const g of r.bench(i)) g.turn(s.c.a, RIGHT, a * 40 / 9);
      r.bench('flex_plate')[0].turn(s.c.f, RIGHT, -s.th); r.glow(r.bench('sta_switch_coil')[0], '#ffb02e', s.key ? .8 : 0); s.f.on = s.w > .05 || s.key && s.x > .9; s.f.speed = .35;
    },
    tell: s => !s.key ? (s.x > .02 ? 'Key released: a spring pulls the gear back out before the running engine can spin the starter to pieces.' : 'At rest. The small gear stands clear of the rim.') : s.x < .9 ? 'The magnet pulls the plunger, and the plunger pushes the gear forward.' : s.w < .6 ? 'The gear is in mesh, the copper disc closes the switch, and the full current flows.' : 'The motor turns 4.4 times for one turn of the small gear, and that gear turns over nine times for one turn of the engine.',
    note: '14.5 mm of travel, and 9, 25 and 40 teeth in the gears, are worked out from Toyota’s section of this starter type. The rim’s 122 teeth are worked out too, not counted.'
  },
  {
    for: ['ac_compressor'], name: 'Inside the compressor', dir: [-.7, .75, .35], pieces: ['compressor'],
    about: 'A slanted disc turns on the shaft and pushes five double pistons to and fro. That makes ten small cylinders.',
    inputs: [{ ...rpm, v: 900 }, { k: 'on', type: 'switch', name: 'A/C on', v: 1 }],
    init(r, s) {
      s.belt = ['ac_rotor', 'ac_rotor_bearing', 'ac_rotor_ring']; s.shaft = ['ac_hub', 'ac_hub_bolt', 'ac_washer', 'ac_shaft', 'ac_swash']; for (const i of [...s.belt, ...s.shaft, 'ac_piston', 'ac_shoe']) r.bench(i); r.bench('ac_coil', 'solid'); for (const i of ['ac_front_cylinder', 'ac_rear_cylinder', 'ac_front_housing', 'ac_rear_housing']) r.bench(i, 'ghost'); r.look('b:ac_rotor', 'glass');
      const P = i => s.lab.piece.get(i); s.c = at3(P('ac_shaft')); s.mid = at3(P('ac_swash'))[1]; s.n = pose3(P('ac_shoe').at[0]).z; if (s.n[1] < 0) s.n = s.n.map(x => -x); s.pis = P('ac_piston').at.map(m => pose3(m).p); s.sho = P('ac_shoe').at.map(m => pose3(m).p);
      s.f = [r.flow('in', [[-.40, .30, .55], [-.35, .305, .50], [-.33, .30, .46]], { color: '#5ab4ff', size: .004, gap: .012 }), r.flow('out', [[-.31, .29, .47], [-.335, .31, .52], [-.36, .32, .58]], { color: '#ff5a30', size: .004, gap: .012 })];
    },
    step(s, dt) { const w = Math.min(9, s.rpm / 140); s.b = (s.b ?? 0) + dt * w; s.e = near(s.e ?? (s.on ? 1 : 0), s.on ? 1 : 0, dt, 9); s.a = (s.a ?? 0) + dt * w * s.e; return s.rpm > 0; }, live: s => s.rpm > 0,
    pose(r, s) {
      const y = [0, 1, 0]; for (const i of s.belt) for (const g of r.bench(i)) g.turn(s.c, RIGHT, -(s.b ?? 0)); for (const i of s.shaft) for (const g of r.bench(i)) g.turn(s.c, RIGHT, -(s.a ?? 0)); r.bench('ac_hub')[0].move(y, -.0006 * (s.e ?? 0));
      const n1 = turned(s.n, [0, 0, 0], RIGHT, -(s.a ?? 0)), h = (n, p) => -(n[0] * (p[0] - s.c[0]) + n[2] * (p[2] - s.c[2])) / n[1];
      r.bench('ac_piston').forEach((g, j) => g.move(y, h(n1, s.pis[j]) - h(s.n, s.pis[j]))); r.bench('ac_shoe').forEach((g, j) => { const p = s.sho[j], d = h(n1, p) - h(s.n, p), q = [p[0], p[1], p[2]]; g.aim(q, add(q, s.n), add(q, [0, d, 0]), add(add(q, [0, d, 0]), n1)); });
      r.glow(r.bench('ac_coil')[0], '#ffb02e', .8 * (s.e ?? 0)); s.f.forEach(f => { f.on = (s.e ?? 0) > .5 && s.rpm > 0; f.speed = .04 + s.rpm / 30000; });
    },
    tell: s => s.rpm < 1 ? 'The engine is off, so the belt stands still.' : s.on ? 'The magnet has pulled the front plate against the pulley. Now the shaft turns, and the pistons pump.' : 'The pulley turns free on its bearing, and the shaft stands still. The compressor costs no power.',
    note: 'The disc’s slant of 20 degrees and 22 mm of stroke follow from the listed 177 cc. Toyota does not show the inside.'
  },
  {
    for: ['ps_pump', 'bracket_ps'], name: 'Inside the steering pump', dir: [.55, -.9, .35], pieces: ['ps_pump'],
    about: 'Ten small blades slide in a rotor. The hole around them is slightly oval, so the pockets between the blades grow and shrink twice in every turn.',
    role: { bracket_ps: 'holds the pump and lets you tighten its belt.' },
    inputs: [{ ...rpm, v: 900 }, { k: 'turn', type: 'range', name: 'How hard you steer', min: 0, max: 1, v: .2, say: v => v < .1 ? 'Straight ahead' : v > .85 ? 'Against the stop' : 'Steering' }],
    init(r, s) {
      s.spin = ['ps_nut', 'ps_pulley', 'ps_shaft', 'ps_rotor', 'ps_snap']; for (const i of [...s.spin, 'ps_vane', 'ps_valve', 'ps_spring']) r.bench(i); r.bench('ps_cam', 'glass'); for (const i of ['ps_front', 'ps_rear', 'ps_union']) r.bench(i, 'ghost');
      const c = s.c = at3(s.lab.piece.get('ps_rotor')), L = s.lab.piece.get('ps_vane').at.map(m => pose3(m).p), Q = L.map(p => [Math.atan2(p[2] - c[2], p[0] - c[0]), Math.hypot(p[0] - c[0], p[2] - c[2])]); let A = 0, B = 0, M = 0; for (const [f, d] of Q) { M += d / 10; A += d * Math.cos(2 * f) / 5; B += d * Math.sin(2 * f) / 5; } s.V = Q; s.rad = f => M + A * Math.cos(2 * f) + B * Math.sin(2 * f); s.phi = Math.atan2(B, A) / 2;
      s.f = [0, 1].map(k => r.flow('oil' + k, Array.from({ length: 10 }, (_, i) => { const f = s.phi - .9 + k * Math.PI + i * .2; return [c[0] + .0215 * Math.cos(-f), .3301, c[2] + .0215 * Math.sin(-f)]; }), { color: '#ff6a5a', size: .0024, gap: .006 })); s.o = r.flow('out', [[.1339, .3646, .5518], [.150, .3646, .5725], [.1913, .3646, .6266], [.23, .3646, .66]], { color: '#ff3b20', size: .0034, gap: .010 });
    },
    step(s, dt) { s.a = (s.a ?? 0) + dt * Math.min(8, s.rpm / 150); return s.rpm > 0; }, live: s => s.rpm > 0,
    pose(r, s) { const a = s.a ?? 0; for (const i of s.spin) for (const g of r.bench(i)) g.turn(s.c, RIGHT, -a); r.bench('ps_vane').forEach((g, j) => { const [f, d] = s.V[j], f1 = f + a, e = s.rad(f1) - d; g.move([Math.cos(f), 0, Math.sin(f)], e).turn(s.c, RIGHT, -a); }); const k = clamp((s.rpm - 900) / 3000); r.bench('ps_valve')[0].move(unit([-.61, 0, -.79]), .006 * k); s.f.forEach(f => { f.on = s.rpm > 0; f.speed = .05 + .1 * k; }); s.o.on = s.rpm > 0; s.o.speed = .05 + .06 * k; s.o.color(s.turn > .85 ? '#ff2010' : s.turn > .1 ? '#ff5a30' : '#ffa090'); },
    tell: s => s.rpm < 1 ? 'Engine off: no pressure. You can still steer, but it is heavy.' : s.turn > .85 ? 'Against the stop: the pressure is as high as it goes, and a small ball valve lets the rest through. You hear it hiss.' : s.turn > .1 ? 'You steer, the rack needs pressure, and the pump gives it.' : 'Straight ahead: the fluid just circles, almost without pressure.',
    note: 'The oval is fitted through the ten blades as they are drawn. How oval it is, is by eye.'
  },
  {
    for: ['throttle_body', 'throttle_cables', 'pedals', 'cruise_actuator', 'throttle_hoses'], name: 'Gas pedal to throttle', dir: [-.6, -.9, .5], pieces: ['throttle'],
    about: 'The pedal does not add fuel. It opens a flap and lets in more air, and the computer adds the fuel that fits.',
    role: { throttle_cables: 'pull the drum on the throttle shaft. This van still has a real cable.', pedals: 'the right pedal pulls the cable.', cruise_actuator: 'pulls a second cable to hold a set speed.', throttle_hoses: 'carry warm coolant, so the flap does not ice up.' },
    inputs: [{ k: 'p', type: 'range', name: 'Gas pedal', min: 0, max: 1, auto: .4, say: v => v < .01 ? 'Foot off' : `${Math.round(v * 100)}%` }, { k: 'cold', type: 'switch', name: 'Cold engine' }],
    init(r, s) {
      s.spin = ['throttle_shaft', 'throttle_plate', 'throttle_plate_screw', 'throttle_drum', 'throttle_drum_nut']; for (const i of [...s.spin, 'throttle_sensor', 'cable_bracket', 'accel_cable', 'idle_rotor', 'return_spring_outer', 'return_spring_inner', 'throttle_trans_wheel']) r.bench(i); for (const i of ['throttle_body', 'idle_valve']) r.bench(i, 'ghost');
      const q = pose3(s.lab.piece.get('throttle_shaft').at[0]); s.c = q.p; s.ax = q.z; const m = at3(s.lab.piece.get('throttle_plate')), d = unit([-.57, -.82, 0]).map(x => -x); s.m = m; s.air = [0, 1, 2, 3].map(i => { const o = [[0, 0, .022], [0, 0, -.022], [.015, -.0105, .012], [-.015, .0105, -.012]][i]; return r.flow('air' + i, [add(add(m, d, -.11), o), add(add(m, d, -.012), o), add(add(m, d, .012), o), add(add(m, d, .11), o)], { color: '#8fd0ff', size: .0045, gap: .018, arrow: true }); });
      const v = at3(s.lab.piece.get('idle_valve')); s.idle = r.flow('idle', [add(m, d, -.07), v, add(v, d, .02), add(m, d, .07)], { color: '#bfe3ff', size: .003, gap: .010 }); s.pull = r.flow('pull', [at3(s.lab.piece.get('accel_cable')), add(at3(s.lab.piece.get('accel_cable')), unit([-.57, -.82, 0]), .15)], { color: '#ffb02e', size: .0035, gap: .02, arrow: true });
    },
    pose(r, s, J, dt) { const a = s.p * 1.38, v = dt ? (s.p - (s.was ?? s.p)) / dt : 0; if (dt) { s.was = s.p; s.mv = near(s.mv ?? 0, Math.abs(v) > .03 ? Math.sign(v) : 0, dt, 9); } for (const i of s.spin) for (const g of r.bench(i)) g.turn(s.c, s.ax, a); r.bench('idle_rotor').forEach(g => g.turn(at3(s.lab.piece.get('idle_rotor')), unit([-.57, -.82, 0]), s.cold ? .7 : 0)); s.air.forEach(f => { f.on = s.p > .02; f.speed = .06 + .7 * s.p; }); s.idle.on = true; s.idle.speed = s.cold ? .14 : .05; s.pull.on = Math.abs(s.mv ?? 0) > .1; s.pull.speed = .10 * (s.mv ?? 0); },
    tell: s => s.p < .02 ? (s.cold ? 'Foot off, cold engine: the idle valve opens a side way for extra air, so it idles faster.' : 'Foot off: the flap is shut. The little air the engine needs to idle goes round it, through the idle valve.') : s.p < .5 ? 'The cable turns the drum, and the flap opens. A sensor on the shaft tells the computer how far.' : s.p < .97 ? 'Two springs pull it shut again as soon as you lift your foot.' : 'Wide open: the flap stands edge-on, and hardly anything is in the way.',
    meters: s => [['Flap', `${Math.round(9 + s.p * 79)}° open`]]
  },
  {
    for: ['intake_flap', 'plenum', 'intake_lower'], name: 'Two lengths of intake', dir: [.6, .9, .5], pieces: ['intake_upper'],
    about: 'Air rushing to a cylinder has a swing of its own. A flap in the plenum makes the way long for pull at low speed, and short for power at high speed.',
    role: { plenum: 'is the box in which the air collects.', intake_lower: 'leads it down to the six cylinders.' },
    inputs: [{ ...rpm, v: 2000, max: 5800, auto: 900 }],
    init(r, s) { s.turnIt = ['acis_shaft', 'acis_flap', 'acis_flap_screw', 'acis_lever', 'acis_adjuster']; for (const i of [...s.turnIt, 'acis_rod', 'acis_diaphragm', 'acis_spring', 'acis_vsv', 'vacuum_tank']) r.bench(i); r.bench('acis_actuator', 'glass'); r.bench('acis_frame', 'glass'); r.bench('plenum', 'ghost'); const q = pose3(s.lab.piece.get('acis_shaft').at[0]); s.c = q.p; s.o = 0; s.long = [0, 1].map(k => r.flow('long' + k, [[.08, -.02, .935], [.06 + .04 * k, .06, .96], [.06 + .04 * k, .18, .96], [.05, .20, .90], [-.02, .15, .86], [-.10, .15, .84]], { color: '#8fd0ff', size: .008, gap: .04, arrow: true })); s.short = r.flow('short', [[.08, .34, .935], [.082, .2557, .935], [.07, .16, .93], [-.02, .15, .88], [-.10, .15, .84]], { color: '#3aa0ff', size: .008, gap: .035, arrow: true }); },
    step(s, dt) { const go = s.rpm > 3900 || s.rpm < 1 ? 1 : 0, was = s.o; s.o = near(s.o, go, dt, 7); return Math.abs(s.o - was) > 1e-5; },
    pose(r, s) { const a = 1.45 * (1 - s.o); for (const i of s.turnIt) for (const g of r.bench(i)) g.turn(s.c, RIGHT, a - 1.45 * (s.rest ?? 0)); const d = unit([-.98, 0, -.19]), m = -.015 * (1 - s.o); for (const i of ['acis_rod', 'acis_diaphragm']) r.bench(i)[0].move(d, -m * 0 + m * -1 * .8); for (const f of s.long) { f.on = s.rpm > 0; f.speed = .1 + s.rpm / 9000; } s.short.on = s.o > .5 && s.rpm > 0; s.short.speed = .1 + s.rpm / 7000; r.glow(r.bench('acis_vsv')[0], '#ffb02e', s.o < .5 && s.rpm > 0 ? .5 : 0); },
    tell: s => s.rpm < 1 ? 'Engine off: no suction, and the spring holds the flap open.' : s.o < .5 ? 'Low speed: suction pulls the diaphragm, the flap shuts, and the air takes the long way. It arrives with more push.' : 'High speed: the flap opens, and the air takes the short way.',
    note: 'The engine speed at which the flap switches, 3,900 rpm here, is estimated.'
  },
  {
    for: ['injectors', 'fuel_rail'], name: 'Inside an injector', dir: [-.8, .7, .3], pieces: ['fuel'],
    about: 'An injector is an electric valve. The computer opens it for a few thousandths of a second. The longer it is open, the more fuel goes in.',
    role: { fuel_rail: 'keeps all six injectors under the same pressure.' },
    inputs: [{ k: 'p', type: 'range', name: 'Gas pedal', min: 0, max: 1, v: .2, say: v => `${(2.4 + v * 10).toFixed(1)} ms open each time` }, { k: 'slow', type: 'pick', name: 'Speed', of: [[1, 'Slow motion'], [4, 'Faster']], v: 1 }],
    init(r, s) { const L = all(s, 'fuel').filter(i => i.startsWith('injector_')); for (const i of L) r.bench(i, /shell|body|core|connector/.test(i) ? 'glass' : 'solid'); only(r, L); const q = pose3(s.lab.piece.get('injector_plunger').at[0]); s.q = q; const d = q.z, tip = add(q.p, d, -.004); s.spray = [-1, 0, 1].map(k => r.flow('spray' + k, [tip, add(add(tip, d, -.045), cross(d, RIGHT), .012 * k)], { color: '#ffd27a', size: .0014, gap: .004, fade: .006 })); s.fuel = r.flow('fuel', [add(q.p, d, .062), add(q.p, d, .002)], { color: '#ffb02e', size: .0014, gap: .005 }); },
    live: true,
    pose(r, s) { const T = 1.6 / s.slow, u = (s.t % T) / T, on = u < (2.4 + s.p * 10) / 25; s.open = on; for (const i of ['injector_plunger']) r.bench(i)[0].move(s.q.z, on ? .0012 : 0); r.bench('injector_spring')[0].grow(add(s.q.p, s.q.z, .045), s.q.z, on ? .91 : 1); r.glow(r.bench('injector_coil')[0], '#ffb02e', on ? 1 : 0); for (const f of s.spray) { f.on = on; f.speed = .10; } s.fuel.on = true; s.fuel.speed = on ? .05 : 0; },
    tell: s => s.p < .05 ? 'Idling: short pulses, a few drops each.' : s.p > .8 ? 'Full gas: open for almost half of the time.' : 'The coil pulls the needle up, fuel sprays as a mist. The spring shuts it again.',
    note: 'The needle lifts about a tenth of a millimeter. Here it lifts more so that you can see it. The opening times are typical.'
  },
  {
    for: ['coil_1', 'coil_2', 'coil_3', 'coil_4', 'coil_5', 'coil_6', 'plug_1', 'plug_2', 'plug_3', 'plug_4', 'plug_5', 'plug_6'], name: 'The spark', dir: [-.7, .8, .15], pieces: ['ignition'],
    about: 'Each plug has a coil of its own. The coil stores energy from 12 volts and lets it go all at once, as tens of thousands of volts.',
    inputs: [{ k: 'gap', type: 'range', name: 'Gap of the plug', min: .6, max: 1.8, v: 1.1, step: .05, say: v => `${v.toFixed(2)} mm` }, { k: 'slow', type: 'pick', name: 'Speed', of: [[1, 'Slow motion'], [4, 'Faster']], v: 1 }],
    init(r, s) { const L = all(s, 'ignition'); for (const i of L) r.bench(i, /coil_body|coil_boot|plug_insulator|plug_shell/.test(i) ? 'glass' : 'solid'); only(r, L); const q = pose3(s.lab.piece.get('plug_center').at[0]), c = pose3(s.lab.piece.get('coil_body').at[0]); s.tip = q.p; s.d = q.z; s.f = r.flow('hv', [add(c.p, c.z, .02), add(c.p, c.z, -.02), add(q.p, q.z, .05), add(q.p, q.z, .004)], { color: '#9fd8ff', size: .0022, gap: .010 }); s.sp = r.extra('spark', () => r.ball(.0022, '#e8f6ff')); s.sp.o.material.emissive.set('#8fd0ff'); s.sp.o.material.emissiveIntensity = 6; s.sp.o.position; },
    live: true,
    pose(r, s) { const T = 1.4 / s.slow, u = (s.t % T) / T, load = u < .72, fire = u >= .72 && u < .80 && s.gap < 1.62; s.fire = fire; s.load = load; r.glow(r.bench('coil_body')[0], '#ffb02e', load ? u : 0); s.f.on = u > .70 && u < .82; s.f.speed = .9; s.sp.rest.identity(); s.sp.move(add(s.tip, s.d, -.0012)); s.sp.o.visible = fire && Math.random() > .25; },
    tell: s => s.gap > 1.6 ? 'Worn too far: the gap is too wide, the spark does not jump, and the engine misfires. The coil suffers too.' : s.gap < .8 ? 'Too narrow: the spark is short and weak.' : s.load ? 'The computer lets current into the coil, and a magnetic field builds up.' : 'The current is cut off. The field collapses and drives the spark across the gap.',
    note: 'The gap for your plugs stands in the engine book of the Engine tab and on the label under the hood.'
  },
  {
    for: ['fuel_tank', 'fuel_pump', 'fuel_lines', 'fuel_rail', 'injectors', 'fuel_filler', 'canister'], name: 'Fuel, from tank to engine',
    views: [{ name: 'Tank', of: 'fuel_tank', k: 1.1, for: ['fuel_tank', 'fuel_pump', 'canister', 'fuel_filler'] }, { name: 'Engine', of: 'fuel_rail', k: 1.5, for: ['fuel_rail', 'injectors'], dir: [-.8, -.4, .7] }], dir: [.35, -1, .6],
    about: 'An electric pump in the tank keeps the rail at the engine under pressure. The vapor of the tank is caught in charcoal and burnt later.',
    role: { fuel_tank: 'holds 79 liters.', fuel_pump: 'hangs in the fuel, which cools it. Driving on empty wears it out.', fuel_lines: 'one brings fuel to the front, one leads vapor.', canister: 'its charcoal soaks up the vapor while the van is parked.', fuel_filler: 'its cap has to be tight, or the check engine light comes on.', fuel_rail: 'spreads the fuel to six injectors.', injectors: 'spray it onto the intake valves.' },
    solid: ['fuel_pump', 'fuel_rail', 'injectors', 'canister'], glass: ['fuel_tank', 'fuel_lines', 'fuel_filler'], ghost: ['intake_lower', 'plenum', 'floor'],
    inputs: [{ k: 'st', type: 'pick', name: 'The van is', of: [['park', 'Parked'], ['stop', 'Stalled'], ['run', 'Driving'], ['fill', 'Filling up']], v: 'run' }, { k: 'lv', type: 'range', name: 'Fuel in the tank', min: 0, max: 1, v: .6, say: v => `${Math.round(v * 79)} liters, ${(v * 20.9).toFixed(1)} gallons` }],
    init(r, s, J) { const P = J.paths, B = r.box('fuel_tank'), pu = r.box('fuel_pump').c, rail = r.box('fuel_rail').c, can = r.box('canister').c; s.B = B; s.main = r.flow('main', [pu, ...P.fuel_lines[0]], { color: '#ffb02e', size: .008, gap: .06 }); s.vap = r.flow('vap', [[B.c[0], B.c[1], B.hi[2]], [B.c[0], can[1], can[2] + .1], can], { color: '#c9b8ff', size: .009, gap: .05 }); s.purge = r.flow('purge', [can, ...P.fuel_lines[1].filter((_, i) => i > 0), rail], { color: '#c9b8ff', size: .007, gap: .08 }); s.fill = r.flow('fill', [...P.fuel_filler[0]].concat([[2.40, .45, .30]]), { color: '#ffb02e', size: .013, gap: .05 }); s.lev = r.extra('level', () => r.slab(.93)); },
    step(s, dt) { if (s.st === 'fill' && s.lv < 1) { s.lv = Math.min(1, s.lv + dt * .10); const e = document.querySelector('#w-lv'); if (e) { e.value = s.lv; e.style.setProperty('--v', s.lv * 100 + '%'); } const o = document.querySelector('output[for=w-lv]'); if (o) o.textContent = `${Math.round(s.lv * 79)} liters, ${(s.lv * 20.9).toFixed(1)} gallons`; return true; } return false; }, live: true,
    pose(r, s) { const run = s.st === 'run' && s.lv > .015; s.main.on = run; s.main.speed = .45; s.vap.on = s.st === 'park' || s.st === 'fill'; s.vap.speed = .06; s.purge.on = s.st === 'run'; s.purge.speed = .3; s.fill.on = s.st === 'fill' && s.lv < 1; s.fill.speed = .8; const B = s.B, h = (B.hi[2] - B.lo[2]) * .92 * s.lv; s.lev.rest.makeScale((B.hi[0] - B.lo[0]) * .90, Math.max(.0015, h), (B.hi[1] - B.lo[1]) * .86); s.lev.move([B.c[0], B.c[1], B.lo[2] + .006 + h / 2]); r.glow(r.p('fuel_pump'), '#ff9a1f', run ? .4 : 0); },
    tell: s => s.st === 'park' ? 'Parked: the sun warms the tank, and the vapor goes into the charcoal instead of into the air.' : s.st === 'stop' ? 'When the engine stalls or an airbag goes off, the pump stops by itself, so that no fuel is pumped out of a torn line. Turn the key to ACC or LOCK once, then start again.' : s.st === 'fill' ? (s.lv >= 1 ? 'Full. The nozzle shuts off by itself. Do not top up: liquid fuel ruins the charcoal.' : 'The fuel pushes the vapor out, and the charcoal takes it up. Engine off while you fill.') : s.lv <= .015 ? 'Empty: the pump draws air and runs hot.' : 'Driving: the pump holds the pressure. Now and then the computer lets the engine draw the vapor out of the charcoal and burn it.',
    meters: s => [['Pressure at the rail', s.st !== 'run' ? 'holds for a while, then falls' : '44 to 50 psi']],
    note: 'Pressure: Toyota’s value for the Camry of the same years. The pump’s own stop is from the 2003 owner’s manual. Our tank still lies lengthwise and has to be redrawn. The vapor lines are only hinted at.'
  },
  {
    for: ['airbox', 'air_filter', 'intake_hose', 'air_inlet', 'breather_hose', 'resonator', 'plenum', 'intake_lower', 'throttle_body'], name: 'The way of the air', dir: [-.9, -.8, .7],
    about: 'For every gallon of fuel the engine breathes some 9,000 gallons of air. It is cleaned, weighed, let in by the throttle and shared out to six cylinders.',
    role: { air_filter: 'a clogged one costs power, a missing one costs the engine.', intake_hose: 'the meter in it weighs the air with a hot wire.', airbox: 'holds the filter and quiets the intake.', air_inlet: 'takes in cool air, which is denser.', plenum: 'is the box where the air calms down.', intake_lower: 'leads the air to each cylinder.', throttle_body: 'its flap lets in as much as your foot asks for.', breather_hose: 'we have not identified its job yet.', resonator: 'we have not identified its job yet.' },
    solid: s => ['air_inlet', 'throttle_body', 'air_filter', ...(['breather_hose', 'resonator'].includes(s.id) ? [s.id] : [])], glass: ['airbox', 'intake_hose', 'plenum', 'intake_lower'], ghost: ['head_r', 'head_f', 'block'],
    inputs: [{ k: 'p', type: 'range', name: 'Gas pedal', min: 0, max: 1, v: .3, auto: .3, say: v => `${Math.round(v * 100)}%` }, { k: 'dirty', type: 'range', name: 'Dirt in the filter', min: 0, max: 1, v: 0, say: v => v < .1 ? 'New' : v > .85 ? 'Clogged' : `${Math.round(v * 100)}%` }],
    init(r, s, J) { const B = i => r.box(i), a = B('air_inlet'), f = B('air_filter'), h = J.paths.intake_hose[0], pl = B('plenum').c, main = [[a.lo[0] - .05, a.c[1], a.hi[2] - .05], [a.lo[0] + .02, a.c[1], a.hi[2] - .05], [a.hi[0] - .05, a.c[1], a.lo[2] + .03], [f.c[0], f.c[1], f.lo[2] - .06], [f.c[0], f.c[1], f.hi[2] + .04], h.at(-1), ...[...h].reverse().slice(1), van([.0331, -.1328, .922]), van([.08, -.02, .935]), van([.082, .134, .95])]; s.main = r.flow('main', main, { color: '#8fd0ff', size: .012, gap: .055, arrow: true }); s.run = [.268, .162, .057].flatMap((y, i) => [1, -1].map(b => r.flow(`run${i}${b}`, [van([.07, y, .945]), van([-.02 - .02 * (1 - b), y, .90]), van([-.107 + .03 * b, y, .83]), van([-.107 + .09 * b, y, .755])], { color: '#8fd0ff', size: .008, gap: .035, arrow: true }))); },
    pose(r, s) { const v = s.v = (.12 + .88 * s.p) * (1 - .55 * s.dirty); s.main.speed = .15 + 1.0 * v; s.run.forEach((f, i) => { f.speed = .1 + .7 * v; }); r.glow(r.p('air_filter'), '#7a4a10', s.dirty * .5); },
    tell: s => s.dirty > .85 ? 'Clogged: the engine has to suck hard, it loses power at full gas, and the mixture suffers.' : s.dirty > .4 ? 'It still works, but it is due. Hold it against the light: if none comes through, change it.' : s.p > .8 ? 'Full gas: the air roars through.' : 'The filter holds back dust that would grind the cylinders like sandpaper.',
    meters: s => [['Air', `${Math.round(100 * (s.v ?? .3))}% of what it could take`]]
  },
  {
    for: ['exhaust_manifold', 'front_pipe', 'catalyst', 'center_pipe', 'muffler', 'o2_sensors', 'af_sensors', 'exhaust_shield'], name: 'Exhaust and clean air',
    views: [{ name: 'Engine', of: 'front_pipe', k: 1.1, for: ['exhaust_manifold', 'front_pipe', 'af_sensors'] }], dir: [-.45, -1, .55],
    about: 'Three converters turn poison into harmless gas, but only if the mixture is exactly right. Sensors watch the exhaust, and the computer corrects the fuel all the time.',
    role: { af_sensors: 'measure how rich or lean the engine burns, one for each bank.', o2_sensors: 'checks behind the converter whether it still works.', catalyst: 'a honeycomb coated with precious metal. The gases react on it.', exhaust_manifold: 'collects the gas of three cylinders and has a small converter built in, so it gets hot fast.', front_pipe: 'joins both banks. Its braided piece lets the engine rock.', center_pipe: 'its can takes out one droning tone.', muffler: 'makes the sound waves cancel each other.', exhaust_shield: 'keeps the heat out of the floor.' },
    solid: ['exhaust_manifold_r', 'exhaust_manifold_f', 'af_sensors', 'o2_sensors'], glass: ['front_pipe', 'catalyst', 'center_pipe', 'muffler'], ghost: ['block', 'head_r', 'head_f', 'floor', 'ecu', ],
    inputs: [{ k: 'm', type: 'range', name: 'Mixture', min: -1, max: 1, v: 0, auto: .5, go: false, say: v => Math.abs(v) < .12 ? 'Just right' : v < 0 ? 'Lean: too much air' : 'Rich: too much fuel' }, { k: 'fix', type: 'switch', name: 'The computer corrects it', v: 1 }, { k: 'bad', type: 'switch', name: 'Worn out converter' }],
    init(r, s, J) { const P = J.paths, fr = r.box('exhaust_manifold_f').c, re = r.box('exhaust_manifold_r').c; const main = [...P.front_pipe[0], [.60, .006, .30], ...P.center_pipe[0], ...P.muffler[0], ...P.muffler[1]]; s.cut = main.findIndex(p => p[0] > .70); s.a = r.flow('a', [fr, P.front_pipe[0][0], ...main.slice(1, s.cut + 1)], { color: '#8d8478', size: .012, gap: .07 }); s.b = r.flow('b', main.slice(s.cut), { color: '#8fd0a0', size: .012, gap: .08 }); s.c = r.flow('c', [re, P.front_pipe[1][0], P.front_pipe[1].at(-1)], { color: '#8d8478', size: .011, gap: .06 }); const E = r.box('ecu').c, A = r.box('af_sensors').c, O = r.box('o2_sensors').c; s.sig = [r.flow('sA', [A, [.25, .2, .75], E], { color: '#ffd23a', size: .006, gap: .07 }), r.flow('sO', [O, [.55, .3, .5], E], { color: '#ffd23a', size: .006, gap: .07 }), r.flow('sF', [E, [.2, .3, .85], van([-.107, .16, .84])], { color: '#7ad0ff', size: .006, gap: .07 })]; },
    step(s, dt) { if (s.fix && Math.abs(s.m) > .02 && !s.play.m) { s.m = near(s.m, 0, dt, .8); if (Math.abs(s.m) < .02) s.m = 0; const e = document.querySelector('#w-m'); if (e && document.activeElement !== e) { e.value = s.m; e.style.setProperty('--v', (s.m + 1) * 50 + '%'); const o = document.querySelector('output[for=w-m]'); if (o) o.textContent = Math.abs(s.m) < .12 ? 'Just right' : s.m < 0 ? 'Lean: too much air' : 'Rich: too much fuel'; } return true; } return false; },
    pose(r, s) { const c = s.m > .12 ? '#3a3230' : s.m < -.12 ? '#ff9a4a' : '#8d8478', ok = !s.bad && Math.abs(s.m) < .15; for (const f of [s.a, s.c]) { f.color(c); f.speed = .6; } s.b.color(ok ? '#8fe0a0' : c); s.b.speed = .6; r.glow(r.p('af_sensors'), '#ffd23a', .3 + .4 * Math.abs(s.m)); r.glow(r.p('exhaust_manifold_r'), '#ff4a10', .14); r.glow(r.p('exhaust_manifold_f'), '#ff4a10', .14); r.glow(r.p('o2_sensors'), '#ff3b20', ok ? 0 : .8); s.sig.forEach((f, i) => { f.speed = .5; f.on = i !== 2 || !!s.fix; }); s.ok = ok; },
    tell: s => s.bad ? 'The rear sensor sees the same gas as the front ones. The computer notices: check engine light, code P0420.' : s.m > .12 ? 'Rich: soot and unburnt fuel. The front sensors report it' + (s.fix ? ', and the computer shortens the pulses of the injectors.' : ', but nobody listens. In time this melts the converter.') : s.m < -.12 ? 'Lean: too much oxygen, and nitrogen oxides get through' + (s.fix ? '. The computer adds fuel.' : '. The engine runs hot and may misfire.') : 'Just right: about 14.7 pounds of air for each pound of fuel. The converter cleans nearly everything.',
    note: 'How our exhaust runs past the tank is still open, see data/drawings.md.'
  },
  {
    for: ['ac_compressor', 'condenser', 'ac_receiver', 'ac_lines', 'hvac', 'climate', 'belt_alt'], name: 'Air conditioning',
    views: [{ name: 'Engine bay', of: 'condenser', k: 1.1, for: ['condenser', 'ac_receiver', 'ac_compressor'] }, { name: 'Cabin', of: 'hvac', k: 1.2, for: ['hvac', 'climate'], dir: [-.6, .8, .6] }], dir: [-.9, .8, .6],
    about: 'It does not make cold, it carries heat away. The refrigerant boils in the cabin and takes heat with it, and turns liquid again in front of the radiator and gives that heat to the air.',
    role: { ac_compressor: 'squeezes the gas, which makes it hot.', condenser: 'cools the hot gas until it turns liquid.', ac_receiver: 'stores the liquid and takes water out of it.', ac_lines: 'the thick pipe carries gas, the thin one liquid.', hvac: 'the refrigerant boils in here and cools the air that blows past.', climate: 'sets how much of the air is cooled and where it goes.', belt_alt: 'drives the compressor.' },
    solid: ['ac_compressor', 'ac_receiver'], glass: ['ac_lines', 'condenser', 'hvac'], ghost: ['radiator', 'dash', 'firewall'],
    inputs: [{ k: 'on', type: 'switch', name: 'A/C on', v: 1 }, { k: 'out', type: 'range', name: 'Air outside', min: 10, max: 45, v: 32, step: 1, say: v => `${Math.round(v)} °C, ${Math.round(v * 1.8 + 32)} °F` }],
    init(r, s, J) {
      const P = J.paths.ac_lines, cx = -.6715, z = [.62, .56, .50, .44, .38], H = r.box('hvac').c; s.hot = r.flow('hot', [...P[1], [-.30, .50, .72], ...P[5], [cx, .346, .66]].length ? [...P[6], ...P[4].slice(4), [cx, .33, .60]] : P[6], { color: '#ff4a20', size: .010, gap: .05 });
      s.con = r.flow('con', z.flatMap((q, i) => i % 2 ? [[cx, -.29, q], [cx, .31, q]] : [[cx, .31, q], [cx, -.29, q]]), { color: '#ff8a3a', size: .008, gap: .06 }); s.liq = [r.flow('l0', [[cx, .31, .40], ...P[8]], { color: '#ffd23a', size: .008, gap: .035 }), r.flow('l1', [...[...P[2]].reverse(), ...[...P[0]].reverse().slice(1)], { color: '#ffd23a', size: .008, gap: .055 })];
      s.eva = r.flow('eva', [[.33, .30, .82], [H[0], .26, H[2] + .07], [H[0], .10, H[2] + .03], [H[0], .26, H[2] - .02], [H[0], .10, H[2] - .06], [.342, .307, .808]], { color: '#4db3ff', size: .009, gap: .045 }); s.suc = r.flow('suc', [[.342, .307, .808], [.10, .45, .80], [-.243, .514, .7095], ...[...P[1]].reverse().slice(1)], { color: '#4db3ff', size: .011, gap: .06 });
      s.air = [0, 1, 2].map(i => r.flow('air' + i, [[H[0] - .06, H[1] - .2 + .12 * i, H[2]], [H[0] + .10, H[1] - .16 + .12 * i, H[2] + .03], [H[0] + .42, H[1] - .20 + .16 * i, H[2] + .20]], { color: '#8fe0ff', size: .008, gap: .06, arrow: true })); s.drip = r.flow('drip', [[.52, .245, .618], [.484, .245, .562], [.48, .245, .10]], { color: '#8fd0ff', size: .005, gap: .06 });
    },
    pose(r, s, J, dt) { s.e = near(s.e ?? s.on, s.on ? 1 : 0, dt || 0, 2); for (const f of [s.hot, s.con, ...s.liq, s.eva, s.suc]) { f.on = s.e > .03; f.speed = .35 * s.e; } s.air.forEach(f => { f.speed = .5; f.color(s.e > .5 ? '#6ad0ff' : '#ffd0a0'); }); s.drip.on = s.e > .6; s.drip.speed = .25; r.glow(r.p('ac_compressor'), '#ff9a1f', .4 * s.e); s.cool = s.out - (s.out > 12 ? 17 + (s.out - 25) * .2 : 3) * s.e; },
    tell: s => s.e < .5 ? 'Off: the fan blows air of outside temperature, and the refrigerant rests.' : 'Red: hot gas under high pressure. Yellow: liquid. Blue: cold gas on its way back. Water from the air drips out under the van.',
    meters: s => [['Air from the vents', `about ${Math.round(s.cool ?? s.out)} °C, ${Math.round((s.cool ?? s.out) * 1.8 + 32)} °F`]],
    note: 'Vent temperatures are typical, not measured. The runs through condenser and evaporator are simplified. Letting refrigerant out into the air is illegal in the United States.'
  },
  {
    for: ['hvac', 'climate', 'heater_hoses', 'cowl'], name: 'Heating and fan', dir: [.9, .6, .5],
    about: 'The heater gives away what the engine does not need: hot coolant runs through a small radiator, and a flap mixes warm and cold air.',
    role: { climate: 'its knobs move the flaps and set the fan.', heater_hoses: 'one brings hot coolant, the other takes it back.', cowl: 'fresh air comes in here, below the windshield.' },
    solid: ['climate'], split: ['hvac'], glass: ['heater_hoses'], ghost: ['dash', 'dash_beam', 'firewall', 'cowl'],
    inputs: [{ k: 'T', type: 'range', name: 'Temperature knob', min: 0, max: 1, v: .5, auto: .3, say: v => v < .1 ? 'Cold' : v > .9 ? 'Hot' : 'Mixed' }, { k: 'fan', type: 'pick', name: 'Fan', of: [[0, 'Off'], [.35, '1'], [.6, '2'], [.8, '3'], [1, '4']], v: .6 }, { k: 'to', type: 'pick', name: 'Air to', of: [['face', 'Face'], ['feet', 'Feet'], ['glass', 'Windshield']], v: 'face' }],
    init(r, s, J) { const H = r.box('hvac').c, P = J.paths; s.h = [r.flow('h0', [...P.heater_hoses[0], ...P.hvac[0]], { color: '#ff5a30', size: .008, gap: .045 }), r.flow('h1', [...[...P.hvac[1]].reverse(), ...[...P.heater_hoses[1]].reverse()], { color: '#ffb02e', size: .008, gap: .045 })]; const core = [H[0] + .02, -.10, H[2]]; s.air = Object.fromEntries(Object.entries({ face: [[.84, -.30, .93], [.84, 0, .95], [.84, .45, .93]], feet: [[.75, -.35, .50], [.75, .30, .50], [.75, .10, .52]], glass: [[.50, -.35, 1.08], [.50, 0, 1.10], [.50, .35, 1.08]] }).map(([k, L]) => [k, L.map((e, i) => r.flow(k + i, [[.30, .35, 1.05], [.42, .32, H[2] + .10], [H[0], .20, H[2]], core, add(core, [.05, .02 * i, .05]), mix(core, e, .7), e], { color: '#8fd0ff', size: .009, gap: .06, arrow: true }))])); },
    pose(r, s) { for (const [k, L] of Object.entries(s.air)) for (const f of L) { f.on = k === s.to && s.fan > 0; f.speed = .15 + .8 * s.fan; f.color(mixc('#5ab4ff', '#ff6a30', s.T)); } s.h.forEach(f => { f.speed = .3; }); },
    tell: s => !s.fan ? 'Fan off: only the airstream pushes a little air through.' : s.to === 'glass' ? 'To the windshield: with the A/C on, the air is dry, and mist clears much faster.' : s.T > .9 ? 'All the air goes through the heater core. If it stays cold, the coolant is low or the thermostat stands open.' : s.T < .1 ? 'The flap shuts the heater core off. The air goes past it.' : 'The flap lets part of the air through the heater core and mixes it with the rest.',
    note: 'The flaps are inside the housing and not drawn. The way of the air is only hinted at.'
  },
  {
    for: ['ecu', 'harness_engine', 'harness_body', 'knock_sensors', 'crank_sensor', 'cam_valves', 'af_sensors', 'intake_hose', 'rear_box'], name: 'The engine computer',
    views: [{ name: 'Computer', of: 'ecu', k: 2.2 }], dir: [-.7, -.75, .75],
    about: 'Sensors report, the computer decides, and valves and coils obey, for every single firing.',
    role: { harness_engine: 'carries every one of these signals.', knock_sensors: 'listen for pinging. The computer then lets the spark come later.', crank_sensor: 'tells where the pistons are. Without it the engine does not start.', cam_valves: 'with the camshaft sensors beside them.', af_sensors: 'report how rich or lean the engine burns.', intake_hose: 'the meter in it weighs the air.', harness_body: 'leads to the lamps, the doors and the tank.', rear_box: 'we have not identified what is inside yet.' },
    solid: s => ['ecu', ...(['knock_sensors', 'crank_sensor', 'cam_valves', 'af_sensors', 'intake_hose', 'rear_box'].includes(s.id) ? [s.id] : [])], glass: s => s.id.startsWith('harness') ? [s.id] : ['harness_engine'], ghost: ['block', 'head_r', 'head_f', 'plenum', 'trans_case', 'firewall'],
    inputs: [{ k: 'what', type: 'pick', name: 'Show', of: [['in', 'What it hears'], ['out', 'What it commands'], ['all', 'Both']], v: 'all' }, { k: 'one', type: 'pick', name: 'Follow one signal', of: [['', 'All'], ['crank_sensor', 'Crankshaft'], ['air_meter', 'Air'], ['temp_sensor', 'Temperature'], ['knock_1', 'Knock'], ['injector_1', 'Injector'], ['coil_1', 'Spark']], v: '' }],
    init(r, s) { s.w = []; for (const [k, p] of Object.entries(s.lab.app.care.data.wires)) { const out = /^(coil|injector|oil_valve|idle_valve|flap_valve|gear_solenoids|compressor|starter|purge|canister)/.test(k); if (p.length > 1) s.w.push({ k, out, f: r.flow('w' + k, p, { color: out ? '#ff9a1f' : '#5ac8ff', size: .0055, gap: .06 }) }); } },
    pose(r, s) { for (const q of s.w) { q.f.on = s.one ? q.k === s.one : s.what === 'all' || s.what === (q.out ? 'out' : 'in'); q.f.speed = q.out ? -.45 : .45; } r.glow(r.p('ecu'), '#ffd23a', .25 + .15 * Math.sin(s.t * 5)); },
    live: true,
    tell: s => ({ crank_sensor: 'A toothed wheel on the crankshaft passes the sensor. A gap in the teeth marks the place, so the computer knows when each piston comes up.', air_meter: 'How much air goes in decides how much fuel goes with it.', temp_sensor: 'A cold engine needs more fuel and a faster idle.', knock_1: 'Tiny microphones on the block. If the engine pings, the spark comes a little later.', injector_1: 'The answer: this injector opens, for this long.', coil_1: 'And this plug fires, at this moment.' })[s.one] ?? 'Blue comes in from the sensors, orange goes out to valves and coils.',
    note: 'The wires run as in the Care tab. Their routes are estimated, their ends are real plugs of the model.'
  },
  {
    for: ['fuse_box', 'fuses', 'fuse_box_2', 'battery', 'battery_cables', 'battery_clamp', 'battery_support', 'battery_tray', 'starter_cable', 'harness_body', 'rear_box'], name: 'Power and fuses',
    views: [{ name: 'Fuses', of: 'fuses', k: 1.8, for: ['fuses', 'fuse_box'], dir: [-.4, -.5, 1] }], dir: [-.8, -.9, .8],
    about: 'All current leaves the battery through thick cables and passes a fuse before it goes anywhere else. If a wire touches metal, the fuse melts and not the wire.',
    role: { fuses: 'a strip of metal that melts at a set current.', battery_clamp: 'keeps the battery from jumping.', battery_tray: 'catches spilled acid.', battery_support: 'carries the tray.', starter_cable: 'has no fuse: the starter needs too much. That is why the battery comes off first.', fuse_box_2: 'holds the large fuses.', battery_cables: 'the minus cable leads all the current back.' },
    solid: ['battery', 'battery_cables', 'starter_cable', 'fuse_box_2'], split: ['fuses'], glass: ['fuse_box'], ghost: ['battery_tray', 'battery_support', 'battery_clamp', 'starter', 'airbox'],
    inputs: [{ k: 'amp', type: 'range', name: 'Current through one 15 A fuse', min: 0, max: 40, v: 8, auto: 6, go: false, step: .5, say: v => `${v.toFixed(0)} A` }, { k: 'new', type: 'push', name: 'Put in a new fuse' }],
    changed(s, k) { if (k === 'new') { s.dead = 0; s.warm = 0; if (s.amp > 15) s.amp = 8; const e = document.querySelector('#w-amp'); if (e) { e.value = s.amp; e.style.setProperty('--v', s.amp * 2.5 + '%'); } const o = document.querySelector('output[for=w-amp]'); if (o) o.textContent = `${Math.round(s.amp)} A`; } },
    init(r, s, J) { const P = J.paths; s.warm = 0; s.dead = 0; s.fz = r.find('fuses', () => true, 'Blue fuses')[0]; s.f = [r.flow('plus', P.battery_cables[2], { color: '#ffd23a', size: .006, gap: .03 }), r.flow('load', [s.fz.c, add(s.fz.c, [0, 0, -.06]), add(s.fz.c, [.05, -.08, -.10]), [-.30, -.62, .70], [.30, -.70, .66]], { color: '#ffd23a', size: .006, gap: .045 }), r.flow('back', [...P.battery_cables[0]].reverse(), { color: '#7ad0ff', size: .006, gap: .035 })]; },
    step(s, dt) { if (s.dead) return false; const k = s.amp / 15; s.warm = clamp(s.warm + dt * (k > 1 ? (k * k - 1) * .9 : -.8)); if (s.warm >= 1) s.dead = 1; return s.amp > 0; },
    pose(r, s) { r.glow(s.fz.grip, s.dead ? '#000000' : '#ff5a10', s.dead ? 0 : s.warm * 1.4); if (s.dead) s.fz.grip.move([0, 0, .035]); s.f.forEach((f, i) => { f.on = !s.dead && s.amp > .2 || i !== 1 && s.amp > .2; f.speed = (.05 + s.amp / 60) * (s.dead && i !== 1 ? .3 : 1); }); },
    tell: s => s.dead ? 'Blown. That circuit is dead, everything else goes on. Find out why before you put in a new one, and never a stronger one.' : s.amp > 22 ? 'Far too much: the strip melts in a moment.' : s.amp > 15 ? 'A little too much: it warms up and gives way after a while.' : 'All is well: the strip stays cool.',
    note: 'How fast a fuse blows is simplified. Which fuse protects what stands in the lid of the box and in the owner’s manual.'
  },
  {
    for: ['cluster'], name: 'The gauges', dir: [1, 0, .25], about: 'Each needle is turned by a small motor. The signals come from the gearbox, the crankshaft, the float in the tank and the coolant.',
    split: ['cluster'], ghost: ['steering_wheel'],
    inputs: [{ k: 'v', type: 'range', name: 'Speed', min: 0, max: 110, v: 0, auto: 18, step: 1, say: v => `${Math.round(v)} mph` }, { k: 'fuel', type: 'range', name: 'Fuel', min: 0, max: 1, v: .7, say: v => `${Math.round(v * 100)}%` }, { k: 'T', type: 'range', name: 'Coolant', min: 20, max: 120, v: 88, step: 1, say: v => `${Math.round(v)} °C` }],
    init(r, s) { s.n = r.parts.get('cluster').pieces.find(p => p.name === 'Needles').bodies.map(b => b).sort((a, b) => a.c[1] - b.c[1]); s.big = [...s.n].sort((a, b) => Math.max(...b.s) - Math.max(...a.s)).slice(0, 2).sort((a, b) => a.c[1] - b.c[1]); s.lit = r.parts.get('cluster').pieces.find(p => p.name === 'Lamps and buttons').bodies; },
    pose(r, s) { const gear = s.v < 12 ? 1 : s.v < 28 ? 2 : s.v < 46 ? 3 : 4, ratio = [0, 2.81, 1.55, 1, .735][gear], rev = s.rev = Math.max(750, s.v * 336 * ratio * 3.916 / (26.3 * 1)) , val = new Map([[s.big[0], clamp(rev / 7000)], [s.big[1], clamp(s.v / 110)]]); s.n.forEach((b, i) => { const w = val.has(b) ? val.get(b) : b.c[1] < s.big[0].c[1] || i === 0 ? s.fuel : clamp((s.T - 40) / 80), long = b.s[2] > b.s[1], end = [b.c[0], b.c[1], b.c[2]], pivot = long ? [b.c[0], b.c[1], b.lo[2] + .004] : [b.c[0], b.c[1] + (b.s[1] / 2 - .004) * 1, b.c[2]]; b.grip.turn(pivot, BACK, -(w) * (val.has(b) ? 3.9 : 1.4)); }); s.lit.forEach((b, i) => r.glow(b.grip, s.T > 112 ? '#ff2010' : '#ff9a1f', i === 0 && (s.fuel < .1 || s.T > 112) ? 1 : 0)); },
    tell: s => s.T > 112 ? 'The needle is in the red. Stop, switch off, and let it cool.' : s.fuel < .1 ? 'Low fuel. Fill up soon: the pump in the tank needs the fuel to stay cool.' : s.v > 1 ? 'The faster needle, the engine speed, falls back at each shift, while the speed keeps climbing.' : 'Standing still with the engine idling.',
    meters: s => [['Engine', `${Math.round((s.rev ?? 750) / 10) * 10} rpm`]],
    note: 'The layout of our dials is a stand-in. Engine speed is worked out from tire size and gear ratios, with shifts assumed at 12, 28 and 46 mph.'
  }
];
const at3 = (p, n = 0) => pose3(p.at[n]).p;
function pose3(m) { const e = m.elements; return { p: [e[12], -e[14], e[13]], x: [e[0], -e[2], e[1]], y: [-e[8], e[10], -e[9]], z: [e[4], -e[6], e[5]] }; }
function mixc(a, b, t) { const h = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16)), A = h(a), B = h(b); return '#' + A.map((x, i) => Math.round(x + (B[i] - x) * clamp(t)).toString(16).padStart(2, '0')).join(''); }

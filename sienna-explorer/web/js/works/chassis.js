// Mechanisms of steering, suspension, brakes, wheels and the gearbox. How a mechanism is written is explained in ../works.js.
import { D, add, sub, mix, clamp, ease, turned, mirror, near, unit, norm, dot, wheelOf } from './kit.js';

const UP = [0, 0, 1], RIGHT = [0, 1, 0], BACK = [1, 0, 0];
const CORNER = c => ['tire', 'wheel', 'cap', 'lugs', 'hub'].map(k => `${k}_${c}`), FRONT = c => [...CORNER(c), `rotor_${c}`, `caliper_${c}`, `pads_${c}`, `dust_${c}`, `knuckle_${c}`], REAR = c => [...CORNER(c), `drum_${c}`, `shoes_${c}`];

// Where the front wheel's carrier goes when the lower arm swings: the strut slides through the point where its top is held
function carrier(J, y, z) {
  const S = J.strut, m = p => mirror(p, y), F = m(S.front), R = m(S.rear), B = m(S.ball), T = m(S.top), u = unit([S.axis[0], S.axis[1] * y, S.axis[2]]), ax = unit(sub(R, F));
  let a = 0;
  const L = D(add(F, ax, dot(sub(B, F), ax)), B);
  a = Math.asin(clamp(z / L, -.6, .6));
  const sg = Math.sign(turned(B, F, ax, .1)[2] - B[2]), B1 = turned(B, F, ax, sg * a), w = sub(T, B), h = dot(w, u), q = sub(w, u.map(x => x * h)), h1 = Math.sqrt(Math.max(1e-6, D(T, B1) ** 2 - dot(q, q)));
  return { arm: [F, ax, sg * a], B, B1, T, from: unit(add(q, u, h1)), to: unit(sub(T, B1)), dh: h1 - h, u };
}
const carry = (g, k) => g.aim(k.B, add(k.B, k.from), k.B1, add(k.B1, k.to));

export const CHASSIS = [
  {
    for: ['steering_wheel', 'column', 'inter_steer', 'steering_rack', 'tie_rod', 'knuckle', 'ps_pump', 'ps_reservoir', 'ps_hoses', 'belt_ps', 'ps_boot'], name: 'Steering',
    views: [{ name: 'Rack', of: s => [s.J.rack.eye[0], 0, s.J.rack.eye[2], .75], for: ['steering_rack', 'tie_rod', 'knuckle'], dir: [-.7, -.5, .8] }, { name: 'Pump and hoses', of: s => [.0, .28, .56, .5], for: ['ps_pump', 'ps_reservoir', 'ps_hoses', 'belt_ps'], dir: [-.8, .7, .6] }], dir: [-.9, -.75, .75],
    about: 'The wheel turns a pinion, the pinion pushes a toothed bar sideways, and the bar pushes both knuckles. Fluid from the pump does most of the work.',
    role: { ps_pump: 'driven by a belt, it keeps the fluid under pressure whenever the engine runs.', ps_reservoir: 'holds the stock of fluid for the pump.', inter_steer: 'leads the turning round the corner, from the column to the rack.', tie_rod: 'pushes and pulls the knuckle.', knuckle: 'turns about the line from the ball joint to the top of the strut.', column: 'carries the turning from your hands down to the floor.', belt_ps: 'turns the pump.' },
    solid: s => ['steering_wheel', 'column', 'inter_steer', 'steering_rack', 'tie_rod_r', 'tie_rod_l', ...['fr', 'fl'].flatMap(c => [`knuckle_${c}`, `hub_${c}`, `tire_${c}`, `wheel_${c}`]), 'ps_hoses', 'ps_pump', 'ps_reservoir', ...(s.id === 'belt_ps' ? ['belt_ps'] : []), ...(s.id === 'ps_boot' ? ['ps_boot'] : [])], ghost: ['subframe', 'lca_r', 'lca_l', 'strut_f_r', 'strut_f_l'],
    inputs: [{ k: 'a', type: 'range', name: 'Steering wheel', min: -540, max: 540, v: 0, auto: 260, step: 5, say: v => Math.abs(v) < 4 ? 'Straight ahead' : `${Math.abs(Math.round(v))}° ${v < 0 ? 'left' : 'right'}` }, { k: 'run', type: 'switch', name: 'Engine running', v: 1 }],
    init(r, s, J) { const P = J.paths.ps_hoses, m = J.rack.eye; s.feed = r.flow('feed', P[1], { color: '#ff6a5a', size: .009, gap: .06 }); s.home = r.flow('home', P[0], { color: '#ffb0a0', size: .008, gap: .06 }); s.push = [1, -1].map(y => r.flow('push' + y, [[m[0], .02 * y, m[2]], [m[0], .30 * y, m[2]]], { color: '#ff6a5a', size: .011, gap: .045 })); },
    pose(r, s, J, dt) {
      const travel = -.0455 * s.a / 360, c = J.column, w = s.a * Math.PI / 180;
      r.p('steering_wheel').turn(c.wheel, c.axis, -w);
      r.p('inter_steer').turn(c.joint, c.shaft, w);
      s.ang = [];
      for (const [q, y] of [['r', 1], ['l', -1]]) {
        const TE = mirror(J.rack.tie, y), IN = [J.rack.eye[0], .455 * y, J.rack.eye[2]], IN1 = add(IN, [0, travel, 0]), B = mirror(J.strut.ball, y), T = mirror(J.strut.top, y), ax = unit(sub(T, B)), L = D(IN, TE);
        let d = 0; for (let i = 0; i < 8; i++) { const f = x => D(turned(TE, B, ax, x), IN1) - L, h = 1e-3; d -= clamp(f(d) * 2 * h / (f(d + h) - f(d - h)), -.15, .15); }
        s.ang.push(-d * 57.3);
        for (const k of ['knuckle', 'hub', 'tire', 'wheel']) r.p(`${k}_f${q}`).turn(B, ax, d);
        r.p('tie_rod_' + q).aim(IN, TE, IN1, turned(TE, B, ax, d));
      }
      const v = dt ? (s.a - (s.was ?? s.a)) / dt : 0; if (dt) { s.was = s.a; s.eff = near(s.eff ?? 0, clamp(Math.abs(v) / 200), dt, 4); }
      s.feed.on = s.home.on = !!s.run; s.feed.speed = -.35 - .5 * (s.eff ?? 0); s.home.speed = -.35 - .5 * (s.eff ?? 0);
      s.push.forEach((f, i) => { const y = i ? -1 : 1; f.on = !!s.run && Math.abs(v) > 20 && Math.sign(v) === -y; f.speed = .5; });
    },
    tell: s => !s.run ? 'The engine is off: the pump stands still, and you have to do all the work. The wheels still turn, but it is heavy.' : Math.abs(s.a) > 530 ? 'At the end of the rack. Do not hold it here for long: the pump works against a closed valve and the fluid gets hot.' : Math.abs(s.a) < 5 ? 'Straight ahead. The fluid runs in a circle and does nothing.' : 'A valve on the pinion feels the twist of your hands and lets fluid push on the side you are steering to.',
    meters: s => [['Inner wheel', `${Math.max(...(s.ang ?? [0]).map(Math.abs)).toFixed(0)}°`], ['Outer wheel', `${Math.min(...(s.ang ?? [0]).map(Math.abs)).toFixed(0)}°`]],
    note: 'Three turns from stop to stop are estimated. The inner wheel turns more than the outer one because of where the rods sit, worked out here from the model’s own pivots.'
  },
  {
    for: ['strut_f', 'spring_f', 'mount_strut', 'lca', 'ball_joint', 'stab_bar', 'stab_link', 'knuckle', 'subframe', 'axle', 'inter_shaft', 'dust'], name: 'Front suspension', ground: -.075,
    views: s => [{ name: 'This side', of: [0, .70 * s.side, .55, .52], for: ['strut_f', 'spring_f', 'mount_strut', 'lca', 'ball_joint', 'stab_link', 'knuckle', 'dust', 'axle'], dir: [-.9, -.55 * s.side, .3] }], dir: s => [-.85, -s.side * .35, .35],
    about: 'The lower arm lets the wheel move only up and down. The spring carries the van, and the damper calms the spring.',
    role: { strut_f: 'the damper: it pushes oil through small holes and turns the bounce into heat.', spring_f: 'carries this corner of the van.', mount_strut: 'holds the top of the strut and lets it turn as you steer.', lca: 'swings on two rubber bushings and guides the wheel below.', ball_joint: 'lets the knuckle tilt and turn on the arm.', stab_bar: 'twists when one side moves and the other does not.', stab_link: 'ties the bar to the strut.', knuckle: 'joins wheel, strut and arm.', subframe: 'carries the lower arms.', axle: 'bends at both joints while it drives the wheel.', inter_shaft: 'keeps still while the outer shaft moves.' },
    solid: ['lca_r', 'lca_l', 'stab_link_r', 'stab_link_l', 'stab_bar', 'spring_f_r', 'spring_f_l', 'mount_strut_r', 'mount_strut_l', 'knuckle_fr', 'knuckle_fl', 'hub_fr', 'hub_fl', 'rotor_fr', 'rotor_fl', 'axle_r', 'axle_l', 'tie_rod_r', 'tie_rod_l'], split: ['strut_f_r', 'strut_f_l', 'ball_joint_r', 'ball_joint_l'], glass: ['tire_fr', 'tire_fl', 'wheel_fr', 'wheel_fl'], ghost: ['subframe', 'apron_r', 'apron_l', 'inter_shaft'],
    inputs: [{ k: 'z', type: 'range', name: s => 'Wheel', min: -70, max: 70, v: 0, step: 1, name: 'Wheel up and down', say: v => `${Math.abs(Math.round(v))} mm ${v < 0 ? 'down' : 'up'}` }, { k: 'one', type: 'switch', name: 'Only one side', v: 1 }, { k: 'old', type: 'switch', name: 'Worn out damper' }, { k: 'bump', type: 'push', name: 'Drive over a bump' }],
    changed(s, k) { if (k === 'bump') { s.v = 1500; s.shake = 1; } else if (k === 'z') { s.v = 0; s.shake = 0; } },
    step(s, dt) { if (!s.shake) return false; const w = 2 * Math.PI * 1.7, q = s.old ? .045 : .30; for (let i = 0; i < 4; i++) { const h = dt / 4; s.v += (-w * w * s.z - 2 * q * w * s.v) * h; s.z = clamp(s.z + s.v * h, -72, 72); } const e = document.querySelector('#w-z'); if (e) { e.value = s.z; e.style.setProperty('--v', (s.z + 70) / 1.4 + '%'); } if (Math.abs(s.z) < .4 && Math.abs(s.v) < 8) { s.z = 0; s.shake = 0; } return true; },
    pose(r, s, J) {
      const zs = { r: s.side > 0 || !s.one ? s.z : 0, l: s.side < 0 || !s.one ? s.z : 0 }, tw = {};
      for (const [q, y] of [['r', 1], ['l', -1]]) {
        const k = carrier(J, y, zs[q] / 1000), S = J.strut, m = p => mirror(p, y), c = 'f' + q;
        r.p('lca_' + q).turn(...k.arm);
        const bj = 'ball_joint_' + q; r.p(bj, 'Housing with its plate').turn(...k.arm); r.p(bj, 'Rubber boot').turn(...k.arm); carry(r.p(bj, 'Stud with castle nut and cotter pin'), k);      // the plate goes with the arm, the stud with the knuckle
        for (const id of [`knuckle_${c}`, `hub_${c}`, `rotor_${c}`, `tire_${c}`, `wheel_${c}`]) carry(r.p(id), k);
        const st = 'strut_f_' + q, seat = r.p(st, 'Damper tube'); carry(seat, k); carry(r.p(st, 'Dust boot and spring seat'), k);
        r.p(st, 'Rod').aim(k.T, sub(k.T, k.u), k.T, sub(k.T, turnedBy(k, k.u)));
        const L0 = .200, sp = r.p('spring_f_' + q); sp.grow(k.T, k.u, clamp(1 + k.dh / L0, .5, 1.5)).aim(k.T, sub(k.T, k.u), k.T, sub(k.T, turnedBy(k, k.u)));
        const l0 = m(S.link0), l1 = m(S.link1), l11 = moved(k, l1), O = m(S.bar), up = l11[2] - l1[2];
        tw[q] = Math.asin(clamp(up / (O[0] - l0[0]), -.5, .5));
        const l01 = turned([l0[0], l0[1], l0[2]], O, RIGHT, tw[q]);
        r.p('stab_link_' + q).aim(l0, l1, l01, l11);
        const a = r.box('axle_' + q), hub = J.wheel[c], out = [hub[0], hub[1], hub[2]], In = [J.gears.diff[0], y > 0 ? a.lo[1] : a.hi[1], J.gears.diff[2]];
        r.p('axle_' + q).aim(In, out, In, moved(k, out));
        const te = m(J.rack.tie), ti = [J.rack.eye[0], .455 * y, J.rack.eye[2]]; r.p('tie_rod_' + q).aim(ti, te, ti, moved(k, te));
        if (q === (s.side > 0 ? 'r' : 'l')) s.dh = k.dh;
      }
      if (s.tw !== tw.r * 999 + tw.l) { s.tw = tw.r * 999 + tw.l; const O = J.strut.bar; r.bend('stab_bar', p => { const u = clamp((p[1] + .42) / .84), a = tw.l + (tw.r - tw.l) * u; return turned(p, [O[0], p[1], O[2]], RIGHT, a); }); }
    },
    tell: s => s.shake ? (s.old ? 'Worn out: the wheel keeps hopping and loses the road. That means longer braking and cupped tires.' : 'The damper swallows the bounce in about one swing.') : s.z > 25 ? (s.one ? 'One wheel is up: the stabilizer bar twists and pulls the other side up a little, so the body leans less.' : 'Both wheels are up: the bar just turns in its rubbers and does nothing.') : s.z < -25 ? 'Hanging down, as on the hoist. The spring is still squeezed. Never undo the top nut.' : 'At rest. The spring carries the van.',
    meters: s => [['Strut', `${Math.abs(Math.round(1000 * (s.dh ?? 0)))} mm ${(s.dh ?? 0) <= 0 ? 'shorter' : 'longer'}`]],
    note: 'Swing and slide follow from the model’s pivots. How fast it bounces is typical for a van, not measured on this one.'
  },
  {
    for: ['torsion_beam', 'spring_r', 'shock_r', 'wheelhouses'], name: 'Rear suspension', ground: -.075,
    views: s => [{ name: 'This side', of: [2.95, .62 * s.side, .48, .48], for: ['spring_r', 'shock_r', 'wheelhouses'], dir: [.9, -.65 * s.side, .3] }], dir: s => [1, s.side * -.5, .4],
    about: 'Two arms joined by a beam that can twist. It swings on two rubber bushings in front of the wheels.',
    role: { spring_r: 'carries this corner and the load.', shock_r: 'calms the spring.', torsion_beam: 'keeps both wheels upright. When only one rises, the beam twists.' },
    solid: ['torsion_beam', 'spring_r_r', 'spring_r_l', 'hub_rr', 'hub_rl', 'drum_rr', 'drum_rl'], split: ['shock_r_r', 'shock_r_l'], glass: ['tire_rr', 'tire_rl', 'wheel_rr', 'wheel_rl'], ghost: ['rails', 'wheelhouses', 'floor'],
    inputs: [{ k: 'z', type: 'range', name: 'Wheel up and down', min: -80, max: 80, v: 0, step: 1, say: v => `${Math.abs(Math.round(v))} mm ${v < 0 ? 'down' : 'up'}` }, { k: 'one', type: 'switch', name: 'Only one side', v: 1 }, { k: 'old', type: 'switch', name: 'Worn out shocks' }, { k: 'bump', type: 'push', name: 'Drive over a bump' }],
    changed(s, k) { if (k === 'bump') { s.v = 1500; s.shake = 1; } else if (k === 'z') { s.v = 0; s.shake = 0; } },
    step(s, dt) { if (!s.shake) return false; const w = 2 * Math.PI * 1.8, q = s.old ? .045 : .30; for (let i = 0; i < 4; i++) { const h = dt / 4; s.v += (-w * w * s.z - 2 * q * w * s.v) * h; s.z = clamp(s.z + s.v * h, -82, 82); } const e = document.querySelector('#w-z'); if (e) { e.value = s.z; e.style.setProperty('--v', (s.z + 80) / 1.6 + '%'); } if (Math.abs(s.z) < .4 && Math.abs(s.v) < 8) { s.z = 0; s.shake = 0; } return true; },
    pose(r, s, J) {
      const q = J.rear, P = q.pivot, tw = {};
      for (const [k, y] of [['r', 1], ['l', -1]]) {
        const z = (s.side === y || !s.one ? s.z : s.z * .12) / 1000, a = -Math.asin(z / .3), w = p => turned(p, [P[0], 0, P[2]], RIGHT, a), m = p => mirror(p, y);
        tw[k] = a;
        for (const id of ['hub_r', 'drum_r', 'tire_r', 'wheel_r']) r.p(id + k).turn([P[0], 0, P[2]], RIGHT, a);
        const b = m(q.spring0), t = m(q.spring1), b1 = w(b); r.p('spring_r_' + k).grow(t, [0, 0, 1], D(b1, t) / D(b, t)).aim(t, b, t, b1);
        const c = m(q.shock0), d = m(q.shock1), c1 = w(c), id = 'shock_r_' + k, low = b => b.c[2] < (c[2] + d[2]) / 2 - .02 || b.s[2] > .22 && b.lo[2] < c[2] + .03;
        for (const b of r.find(id, () => true)) if (b.lo[2] < c[2] + .06) b.grip.aim(c, d, c1, d); else b.grip.aim(d, c, d, c1);
        if (s.side === y) s.dz = D(b1, t) - D(b, t);
      }
      if (s.tw !== tw.r * 999 + tw.l) { s.tw = tw.r * 999 + tw.l; r.bend('torsion_beam', p => { const u = clamp((p[1] + .45) / .9), a = tw.l + (tw.r - tw.l) * u; return turned(p, [P[0], p[1], P[2]], RIGHT, a); }); }
    },
    tell: s => s.shake ? (s.old ? 'Worn out: the rear hops on and on. On a wet road the wheel is in the air half the time.' : 'The shocks calm it within about one swing.') : s.z > 25 ? (s.one ? 'One wheel is up: the beam twists, and the twist pushes back like a stabilizer bar.' : 'Both up, as with a full load. The springs shorten, the beam stays straight.') : s.z < -25 ? 'Hanging down. The shocks stop it here.' : 'At rest.',
    meters: s => [['Spring', `${Math.abs(Math.round(1000 * (s.dz ?? 0)))} mm ${(s.dz ?? 0) <= 0 ? 'shorter' : 'longer'}`]],
    note: 'Pivots are the model’s own. How fast it bounces is typical, not measured.'
  },
  {
    for: ['pedals', 'booster', 'master_cyl', 'abs', 'brake_lines', 'caliper', 'pads', 'rotor', 'drum', 'shoes', 'dust', 'hub', 'abs_sensor'], name: 'Brakes',
    views: s => [{ name: 'Pedal', of: 'pedals', k: 1.1, for: ['pedals', 'booster', 'master_cyl'], dir: [.6, -.8, .3] }, { name: 'Front brake', of: 'rotor_f' + (s.side > 0 ? 'r' : 'l'), k: 1.05, for: ['caliper', 'pads', 'rotor', 'dust', 'abs_sensor'], dir: [-.75, .75 * s.side, .3] }, { name: 'Rear brake', of: 'drum_r' + (s.side > 0 ? 'r' : 'l'), k: 1.05, for: ['drum', 'shoes'], dir: [.35, s.side, .2] }], dir: s => /_(rr|rl)$/.test(s.id) || /drum|shoes/.test(s.id) ? [.9, s.side, .5] : [-.8, -.9, .55],
    about: 'Your foot pushes a piston, and the fluid passes that push on to all four wheels at once. Rubbing turns the van’s speed into heat.',
    role: { abs_sensor: 'counts the turns of its wheel. When one is about to lock, the ABS unit lets go of it.', pedals: 'the lever of the pedal makes your foot several times stronger.', booster: 'the engine’s suction pushes along with your foot.', master_cyl: 'two pistons feed two separate circuits, so one leak never takes all brakes.', abs: 'lets go of a wheel that is about to lock, many times a second.', brake_lines: 'carry the pressure. The fluid itself hardly moves.', caliper: 'its piston pushes the inner pad and pulls the outer one.', pads: 'rub on the rotor and wear away.', rotor: 'turns with the wheel and takes the heat.', drum: 'turns with the wheel. The shoes press against its inside.', shoes: 'are pushed outward against the drum.', dust: 'keeps spray off the rotor.', hub: 'carries rotor and wheel.' },
    solid: ['brake_lines', 'booster', 'master_cyl', 'abs', 'abs_sensor_r', 'abs_sensor_l', 'rotor_fr', 'rotor_fl', 'hub_fr', 'hub_fl', 'hub_rr', 'hub_rl'], split: ['pedals', 'pads_fr', 'pads_fl', 'caliper_fr', 'caliper_fl', 'shoes_rr', 'shoes_rl'], glass: ['drum_rr', 'drum_rl'], ghost: ['tire_fr', 'tire_fl', 'tire_rr', 'tire_rl', 'firewall'],
    inputs: [{ k: 'p', type: 'range', name: 'Brake pedal', min: 0, max: 1, auto: .5, go: false, say: v => v < .01 ? 'Foot off' : `${Math.round(v * 100)}%` }, { k: 'ice', type: 'switch', name: 'Icy road' }, { k: 'abs', type: 'switch', name: 'ABS works', v: 1 }],
    init(r, s) { s.v = 13.4; s.w = [13.4, 13.4]; s.a = [0, 0]; s.hot = 0; s.heat = 0; s.pads = ['fr', 'fl'].flatMap(c => r.find('pads_' + c, () => true).map(b => ({ b, d: Math.sign(r.box('rotor_' + c).c[1] * 0 + (c === 'fr' ? 1 : -1) * (b.c[1] - (r.box('rotor_' + c).c[1] + (c === 'fr' ? .012 : -.012)))) }))); s.shoe = ['rr', 'rl'].flatMap(c => r.find('shoes_' + c, (m, z, mat, b) => /Linings/.test('Linings') && (mat === 'friction' || mat === 'dark_steel' && z[0] < .1)).map(b => ({ b, d: Math.sign(b.c[0] - s.J.wheel[c][0]) }))); },
    live: s => s.v > .02 || s.p < .02,
    step(s, dt) {
      const mu = s.ice ? .12 : .9, ask = s.p * 11, lockAt = mu * 9.8 * 1.02;
      let press = s.p; const slip = ask > lockAt;
      if (slip && s.abs && s.v > 1) press = s.p * (.55 + .45 * Math.sign(Math.sin(s.t * 2 * Math.PI * 6)) * -1) * (lockAt / ask) * 1.4;
      s.press = clamp(press); s.locked = slip && !s.abs && s.v > .05; s.buzz = slip && !!s.abs && s.v > 1;
      const acc = Math.min(ask, mu * 9.8 * (s.locked ? .75 : .95));
      if (s.p > .02) s.v = Math.max(0, s.v - acc * dt); else s.v = Math.min(13.4, s.v + 2.6 * dt);
      s.heat = clamp(s.heat + (s.p > .02 && !s.locked ? acc * s.v * dt * .0022 : 0) - .015 * dt);
      const turn = s.locked ? 0 : s.v / .318; s.a[0] = (s.a[0] + turn * dt) % (2 * Math.PI);
      return true;
    },
    pose(r, s, J) {
      const P = J.pedal, a = .16 * s.p, f = s.press ?? 0, B = 'pedals';
      for (const n of ['Brake pedal']) r.p(B, n).turn(P.brake, RIGHT, a);
      r.p(B, 'Rubber pads', 0).turn(P.brake, RIGHT, a);
      const rod = turned(P.rod, P.brake, RIGHT, a); r.p(B, 'Push rod').move([rod[0] - P.rod[0], 0, 0]);
      for (const c of ['fr', 'fl', 'rr', 'rl']) { const w = J.wheel[c]; for (const id of c[0] === 'f' ? ['rotor_', 'hub_', 'tire_'] : ['drum_', 'hub_', 'tire_']) r.p(id + c).turn(w, RIGHT, -s.a[0]); }
      for (const { b, d } of s.pads) b.grip.move([0, -d * .0035 * (f - .25), 0]);
      for (const { b, d } of s.shoe) b.grip.move([d * .0035 * f, 0, 0]);
      r.glow(r.p('brake_lines'), '#ff3b20', .9 * f); r.glow(r.p('master_cyl'), '#ff3b20', .25 * f);
      for (const c of ['fr', 'fl']) r.glow(r.p('rotor_' + c), '#ff4a10', .9 * s.heat * s.heat);
      r.glow(r.p('abs'), '#ff9a1f', s.buzz && Math.sin(s.t * 38) > 0 ? .8 : 0);
    },
    tell: s => s.locked ? 'The wheels are locked and slide. The van goes straight on, however you steer.' : s.buzz ? 'ABS: valves let go and press again, several times a second. The pedal trembles. Keep pushing.' : s.v < .05 ? 'Standing. The pads hold the rotors still.' : s.p > .6 ? 'Hard braking: the front does most of the work, because the van’s weight leans forward.' : s.p > .02 ? 'The pads close on the front rotors, and the shoes press outward in the rear drums.' : 'Rolling. The pads just clear the rotors.',
    meters: s => [['Speed', `${Math.round((s.v ?? 0) * 2.237)} mph`], ['Pressure in the lines', `${Math.round(100 * (s.press ?? 0))}%`], ['Front rotors', s.heat > .55 ? 'very hot' : s.heat > .2 ? 'hot' : 'warm']],
    note: 'Pads and shoes move about a tenth of a millimeter on the real van. Here they move further so that you can see it. Braking on dry road and ice uses typical grip, not a test of this van.'
  },
  {
    for: ['parking_pedal', 'parking_cable', 'shoes', 'drum'], name: 'Parking brake', plain: true,
    views: s => [{ name: 'Pedal', of: 'parking_pedal', k: 1.2, for: ['parking_pedal'], dir: [.4, -1, .3] }, { name: 'Rear brake', of: 'drum_r' + (s.side > 0 ? 'r' : 'l'), k: 1.1, for: ['drum', 'shoes'], dir: [.35, s.side, .2] }], dir: [.75, -.8, .55],
    about: 'A pedal of its own pulls a steel cable. The cable spreads the same shoes that the rear brakes use, without any fluid.',
    split: ['parking_pedal', 'shoes_rr', 'shoes_rl'], solid: ['parking_cable'], glass: ['drum_rr', 'drum_rl'], ghost: ['floor', 'torsion_beam'],
    inputs: [{ k: 'p', type: 'range', name: 'Parking brake pedal', min: 0, max: 1, auto: .5, say: v => v < .02 ? 'Released' : v > .98 ? 'Set' : `${Math.round(v * 11)} of 11 clicks` }],
    init(r, s, J) { s.pull = J.paths.parking_cable.map((p, i) => r.flow('pull' + i, p, { color: '#ffb02e', size: .010, gap: .16 })); s.shoe = ['rr', 'rl'].flatMap(c => r.find('shoes_' + c, (m, z, mat) => mat === 'friction' || mat === 'dark_steel' && z[0] < .1).map(b => ({ b, d: Math.sign(b.c[0] - J.wheel[c][0]) }))); },
    pose(r, s, J, dt) {
      const q = J.pedal, a = .62 * s.p, tooth = Math.PI / 60; r.p('parking_pedal', 'Pedal and toothed plate').turn(q.park, RIGHT, a); r.p('parking_pedal', 'Rubber pad').turn(q.park, RIGHT, a);
      r.p('parking_pedal', 'Pawl').turn(q.pawl, RIGHT, -.10 * Math.abs(Math.sin(a / tooth * Math.PI)) * (s.p > .01 && s.p < .99 ? 1 : 0));
      const v = dt ? (s.p - (s.was ?? s.p)) / dt : 0; if (dt) { s.was = s.p; s.mv = near(s.mv ?? 0, Math.abs(v) > .02 ? Math.sign(v) : 0, dt, 8); }
      s.pull.forEach(f => { f.on = s.p > .02; f.speed = -.35 * (s.mv ?? 0); });
      for (const { b, d } of s.shoe) b.grip.move([d * .004 * clamp((s.p - .25) / .75), 0, 0]);
      for (const c of ['rr', 'rl']) r.glow(r.p('drum_' + c), '#ff9a1f', s.p > .9 ? .4 : 0);
    },
    tell: s => s.p < .02 ? 'Released: a spring pulls the pedal up.' : s.p < .3 ? 'The first clicks only take up the slack.' : s.p < .9 ? 'Click by click a pawl drops into the teeth and keeps the pedal from coming back.' : 'Set. The steel cable holds the van even if all brake fluid were gone. Push once more to release it.',
    note: 'The number of clicks is estimated.'
  },
  {
    for: ['tire', 'wheel', 'cap', 'lugs', 'hub', 'jack', 'spare', 'spare_carrier'], name: 'Change a wheel', plain: true, dir: s => [.5, s.side, .3],
    about: 'Five nuts press the wheel on the hub. Tighten them in a star, never round the circle, so the wheel sits flat.',
    role: { cap: 'comes off first. It only snaps on.', jack: 'lifts the corner by the edge of the sill.', spare: 'is narrow. Drive no faster than 50 mph with it, says the owner’s manual.', spare_carrier: 'lowers the spare from under the floor.' },
    split: s => [`lugs_${wheelOf(s.id) ?? 'rr'}`], solid: s => { const c = wheelOf(s.id) ?? 'rr'; return [`tire_${c}`, `wheel_${c}`, `cap_${c}`, `hub_${c}`, c[0] === 'f' ? `rotor_${c}` : `drum_${c}`]; }, ghost: s => { const c = wheelOf(s.id) ?? 'rr'; return c[0] === 'f' ? [`fender_${c[1]}`, `liner_f_${c[1]}`] : [`side_${c[1]}`]; }, room: 1.35,
    inputs: s => [{ k: 'at', type: 'range', name: 'The job', min: 0, max: 1, auto: .10, step: .005, say: v => v < .08 ? 'On the ground' : v < .16 ? 'Pry off the cover' : v < .3 ? 'Loosen the nuts' : v < .42 ? 'Jack it up' : v < .55 ? 'Nuts off' : v < .7 ? 'Wheel off' : v < .82 ? 'Wheel on' : 'Tighten in a star' }],
    init(r, s) { const c = s.c = wheelOf(s.id) ?? 'rr', y = s.y = c[1] === 'r' ? 1 : -1, w = s.w = s.J.wheel[c], L = r.find('lugs_' + c, () => true); L.sort((a, b) => Math.atan2(a.c[2] - w[2], a.c[0] - w[0]) - Math.atan2(b.c[2] - w[2], b.c[0] - w[0])); s.nuts = [0, 2, 4, 1, 3].map(i => L[i]); },
    pose(r, s) {
      const v = s.at, c = s.c, y = s.y, u = (a, b) => clamp((v - a) / (b - a)), up = .055 * ease(u(.30, .42)) * (1 - ease(u(.80, .84)));
      const all = [`tire_${c}`, `wheel_${c}`, `cap_${c}`, `hub_${c}`, c[0] === 'f' ? `rotor_${c}` : `drum_${c}`];
      const off = ease(u(.55, .66)) * (1 - ease(u(.70, .78))), cap = ease(u(.08, .16));
      for (const id of [`tire_${c}`, `wheel_${c}`]) r.p(id).move([0, y * .34 * off, 0]);
      r.p(`cap_${c}`).move([.0, y * .30 * cap, -.05 * cap]).turn(s.w, RIGHT, 0);
      s.nuts.forEach((b, i) => { const loose = u(.16 + i * .028, .188 + i * .028), out = ease(u(.42 + i * .024, .47 + i * .024)), on = ease(u(.74 + i * .008, .78 + i * .008)), tight = u(.84 + i * .03, .87 + i * .03), k = Math.max(0, out - on); b.grip.turn(b.c, RIGHT, -y * (1.6 * loose + 22 * k - 1.6 * tight)).move([0, y * .22 * k, 0]); r.glow(b.grip, '#ff9a1f', loose > 0 && loose < 1 || tight > 0 && tight < 1 ? 1 : 0); });
      for (const id of all) r.p(id).move([0, 0, up]);
      r.p(`lugs_${c}`).move([0, 0, up]);
    },
    tell: s => s.at < .08 ? 'Flat ground, parking brake on, the other wheels blocked.' : s.at < .16 ? 'The cover only snaps on. Pry it off with the flat end of the wrench. Going back on, its cutout goes over the valve.' : s.at < .3 ? 'Half a turn each, while the tire still stands on the ground and cannot spin.' : s.at < .42 ? 'Now lift, until the tire just clears the ground. Never put any part of you under the van.' : s.at < .55 ? 'The nuts come off by hand.' : s.at < .7 ? 'Pull it straight toward you.' : s.at < .82 ? 'Wheel on, nuts on by hand, cone side to the wheel. Then let the van down.' : 'In a star: every nut across from the last one. 104 N·m, that is 77 ft·lbf.',
    note: 'Torque from the 2003 owner’s manual.'
  },
  {
    for: ['spare', 'spare_carrier'], name: 'Lower the spare', dir: [1, -.6, .2], about: 'The spare hangs under the floor on a chain. A small winch lets it down.',
    split: ['spare_carrier'], solid: ['spare'], ghost: ['floor', 'bumper_r', 'rails'],
    inputs: [{ k: 'v', type: 'range', name: 'Turn the winch', min: 0, max: 1, auto: .3, say: v => v < .01 ? 'Up' : v > .99 ? 'On the ground' : `${Math.round(v * 100)}%` }],
    init(r, s) { s.drop = r.box('spare').lo[2]; s.chain = r.find('spare_carrier', (c, z) => z[2] > .05 && c[2] < .36); const c = r.box('spare').c; s.x = c[0]; s.y = c[1]; s.line = r.flow('chain', [[c[0], c[1], .372], [c[0], c[1], .10]], { color: '#c8ccd0', size: .005, gap: .014, even: true }); },
    pose(r, s) { const d = [0, 0, -s.drop * s.v]; r.p('spare').move(d); for (const b of s.chain) b.grip.move(d); s.line.on = s.v > .03; s.line.speed = 0; },
    tell: s => s.v < .02 ? 'Held tight against the floor, so it does not rattle.' : s.v < .98 ? 'You turn the winch from inside, with the wheel wrench.' : 'Down. Tilt the plate at the end of the chain and pull it through the rim.',
    note: 'The chain is shown as a row of links.'
  },
  {
    for: ['jack'], name: 'The jack', dir: [.15, -1, .3], about: 'The screw pulls the two side joints together. The four arms fold up, and the head rises.',
    split: ['jack'], inputs: [{ k: 'v', type: 'range', name: 'Turn the screw', min: 0, max: 1, auto: .22, say: v => `${Math.round(v * 24)} turns` }],
    init(r, s) { s.b0 = r.box('jack').lo; },
    pose(r, s, J) {
      const [mx, my, mz] = J.jack.mid, L = J.jack.links, side0 = L[0][1], low0 = L[0][0], h0 = mz - low0[1], w0 = mx - side0[0], gap = mx - low0[0], len = Math.hypot(w0 - gap, h0), w = gap + (w0 - gap) * (1 - .72 * s.v), h = Math.sqrt(len * len - (w - gap) ** 2), K = 'jack', dz = h - h0, u0 = L[1][0][1] - mz, up1 = dz + Math.sqrt((w0 - gap) ** 2 + u0 * u0 - (w - gap) ** 2) - u0;      // the upper arms are a millimeter longer
      const foot = [low0[0], my, low0[1]];
      for (const [i, n, k] of [[0, 'Lower arms', 0], [1, 'Upper arms', 0], [2, 'Lower arms', 1], [3, 'Upper arms', 1]]) { const [p, q] = L[i], e = Math.sign(q[0] - mx), up = p[1] > mz, P = [p[0], my, p[1]], Q = [q[0], my, q[1]], P1 = [p[0], my, up ? p[1] + up1 : p[1]], Q1 = [mx + e * w, my, mz + dz]; r.p(K, n, k).aim(P, Q, P1, Q1); }
      r.p(K, 'Upper pins').move([0, 0, up1]); r.p(K, 'Head').move([0, 0, up1]);
      const S = r.parts.get(K).pieces.find(p => p.name === 'Side pins').bodies; for (const b of S) b.grip.move([Math.sign(b.c[0] - mx) * (w - w0), 0, dz]);
      r.p(K, 'Screw').turn([mx, my, mz], BACK, 24 * 2 * Math.PI * s.v).move([w - w0, 0, dz]);                    // its head leans on the right joint, the thread runs through the left one
      for (const n of ['Rubber band', 'Wheel wrench', 'Floor bracket']) r.parts.get(K).pieces.find(p => p.name === n).grip.o.visible = false;
      s.h = up1; s.gain = Math.abs((w - gap) / h);
    },
    tell: s => s.v < .3 ? 'Low and flat, the arms give a long lift for little screw travel, but the screw is hard to turn.' : s.v < .8 ? 'The steeper the arms stand, the easier it turns.' : 'High up it is easy to turn, but it stands on a small foot. That is why nobody goes under a van on a jack.',
    meters: s => [['Lift', `${Math.round(1000 * (s.h ?? 0))} mm`]],
    note: 'Size and thread are estimated. The arms keep their true length.'
  },
  {
    for: ['trans_case', 'torque_converter', 'trans_pump', 'clutches', 'planetary', 'overdrive', 'countershaft', 'differential', 'trans_end_case', 'trans_upper_cover', 'diff_carrier', 'diff_retainer', 'valve_body', 'trans_pan', 'bell_cover', 'inter_shaft', 'axle', 'shaft_bracket', 'flexplate'], name: 'Automatic gearbox', plain: true,
    views: [{ name: 'Gear sets', of: s => [s.J.gears.top[0], -.31, s.J.gears.top[2], .17], for: ['planetary', 'clutches'], dir: [-.8, -.5, .5] }, { name: 'Overdrive', of: s => [s.J.gears.top[0], -.42, s.J.gears.top[2], .13], for: ['overdrive', 'trans_end_case'], dir: [-.6, -.8, .4] }, { name: 'Differential', of: s => [...s.J.gears.diff, .16], for: ['differential', 'diff_carrier', 'diff_retainer', 'countershaft'], dir: [.8, -.5, .5] }], dir: [-.8, -.55, .6],
    about: 'Three planetary gear sets are always in mesh. The gearbox changes gear only by holding or joining their members with clutches and brakes.',
    role: { torque_converter: 'fluid drives the gearbox, so the engine can idle while you stand still.', trans_pump: 'turns with the engine and makes the pressure for every clutch.', clutches: 'fluid squeezes a stack of plates, and two members turn as one.', planetary: 'makes first, second, third and reverse.', overdrive: 'makes fourth: its sun is held, and the ring runs faster than the engine.', countershaft: 'takes the drive down to the differential.', differential: 'lets one front wheel turn faster than the other in a bend.', valve_body: 'sends the fluid to the right clutch at the right moment.', trans_case: 'some members are held against this case.', trans_pan: 'holds the stock of fluid.', axle: 'takes the drive to the wheel.', inter_shaft: 'bridges the longer way to the right wheel.', diff_carrier: 'carries the bearings of the differential.', trans_end_case: 'covers the overdrive unit.', flexplate: 'joins the crankshaft to the converter.' },
    solid: s => ['torque_converter', 'axle_r', 'axle_l', 'inter_shaft', ...(['valve_body', 'trans_pump', 'trans_pan'].includes(s.id) ? [s.id] : [])], split: ['planetary', 'overdrive', 'clutches', 'countershaft', 'differential'], ghost: ['trans_case', 'trans_end_case', 'diff_carrier', 'trans_pan', 'flexplate', 'bell_cover'],
    inputs: [{ k: 'g', type: 'pick', name: 'Gear', of: [['P', 'P'], ['R', 'R'], ['N', 'N'], [1, '1'], [2, '2'], [3, '3'], [4, '4']], v: 1 }, { k: 'rpm', type: 'range', name: 'Engine', min: 700, max: 4000, v: 1200, step: 50, say: v => `${Math.round(v)} rpm` }, { k: 'bend', type: 'range', name: 'Bend', min: -1, max: 1, v: 0, say: v => Math.abs(v) < .05 ? 'Straight' : v < 0 ? 'Left' : 'Right' }],
    init(r, s, J) {
      const G = J.gears, T = G.top, d = b => -(b.c[1] + .049) * 1000, R = (b, C) => Math.hypot(b.c[0] - C[0], b.c[2] - C[2]);      // d: how far behind the engine, in mm
      const P = r.find('planetary', () => true), O = r.find('overdrive', () => true), wide = b => Math.max(b.s[0], b.s[2]) * 1000;
      const set = (L, a, b, C) => { const M = L.filter(x => d(x) > a && d(x) < b); const cen = M.filter(x => R(x, C) < .004), pl = M.filter(x => R(x, C) >= .015 && x.s[1] * 1000 > 11 && wide(x) < 45); return { cen, pl }; };
      const f = set(P, 217, 240, T), q = set(P, 269, 291, T), o = set(O, 364, 387, T);
      const pick = (L, lo, hi, thick) => L.filter(x => wide(x) > lo && wide(x) < hi && (!thick || x.s[1] * 1000 < thick));
      s.sunF = pick(f.cen, 38, 60, 20); s.ringF = pick(f.cen, 84, 104, 20); s.sunR = pick(q.cen, 28, 46, 20); s.ringR = pick(q.cen, 78, 104, 20); s.sunO = pick(o.cen, 26, 44, 20); s.ringO = pick(o.cen, 90, 106, 20);
      s.pF = f.pl; s.pR = q.pl; s.pO = o.pl;
      const C = r.find('planetary', () => true, 'Carriers'); s.carF = C.filter(b => d(b) < 240); s.carR = C.filter(b => d(b) > 262); s.carO = r.find('overdrive', (c, z, m, b) => m === 'oiled_dark' && d(b) > 360 && d(b) < 388 && wide(b) < 84, 'Drum and carrier');
      s.input = r.find('planetary', (c, z) => z[1] > .12 && Math.max(z[0], z[2]) < .06);
      const K = r.find('clutches', (c, z, m) => m === 'friction'), KO = r.find('overdrive', (c, z, m) => m === 'friction'), rng = (L, a, b, w0 = 0, w1 = 999) => L.filter(x => d(x) > a && d(x) < b && wide(x) > w0 && wide(x) < w1);
      s.el = { C2: rng(K, 160, 186, 0, 140), B1: rng(K, 160, 182, 140), C1: rng(K, 197, 216), B2: rng(K, 238, 262), B3: rng(K, 276, 308), B0: rng(KO, 374, 398, 135), C0: rng(KO, 382, 398, 0, 130) };
      const E = r.find('countershaft', () => true); s.drive = E.filter(b => R(b, T) < .01); s.lay = E.filter(b => R(b, G.counter) < .012);
      const Q = r.find('differential', () => true); s.bev = Q.filter(b => R(b, G.diff) < .01 && b.s[1] < .03 && Math.max(b.s[0], b.s[2]) < .08); s.spid = Q.filter(b => R(b, G.diff) > .02 && R(b, G.diff) < .06 && Math.max(...b.s) < .06 && b.s[0] < .03); s.case = Q.filter(b => !s.bev.includes(b));
      s.an = {}; s.TB = { P: ['C0'], R: ['C0', 'C2', 'B3'], N: ['C0'], 1: ['C0', 'C1', 'F1', 'F2'], 2: ['C0', 'C1', 'B2', 'F0', 'F1'], 3: ['C0', 'C1', 'C2', 'B2', 'F0'], 4: ['C1', 'C2', 'B0', 'B2'] };
      s.TB[1] = ['C0', 'C1', 'F0', 'F2'];
    },
    live: true,
    speeds(s) {
      const t = s.J.gears.teeth, [sf, rf] = t.front, [sr, rr] = t.rear, [so, ro] = t.over, g = s.g, w = {}; let i = 1;
      w.in = 1;
      if (g === 1) { w.out = rf / (rf + sf + rr / sr * sf); w.sun = -rr / sr * w.out; w.ringF = 1; w.carR = 0; }
      else if (g === 2) { w.sun = 0; w.ringF = 1; w.out = rf / (rf + sf); w.carR = w.out * rr / (rr + sr); }
      else if (g === 3 || g === 4) { w.sun = w.ringF = w.out = w.carR = 1; }
      else if (g === 'R') { w.sun = 1; w.carR = 0; w.out = -sr / rr; w.ringF = (w.out * (rf + sf) - sf) / rf; }
      else { w.out = 0; w.sun = 0; w.carR = 0; w.ringF = 0; if (g === 'N' || g === 'P') w.in = 1; }
      w.carF = w.out; w.ringR = w.out;
      w.carO = w.out; w.sunO = g === 4 ? 0 : w.out; w.ringO = (w.carO * (ro + so) - w.sunO * so) / ro;
      const [cd, cn] = t.counter, [fp, fg] = t.final; w.lay = -w.ringO * cd / cn; w.diff = -w.lay * fp / fg;
      w.pF = w.carF - (w.sun - w.carF) * sf / 16; w.pR = w.carR - (w.sun - w.carR) * sr / 24; w.pO = w.carO - (w.sunO - w.carO) * so / 24;
      return w;
    },
    pose(r, s, J, dt) {
      const G = J.gears, T = G.top, w = s.w = this.speeds(s), k = s.rpm / 60 * 2 * Math.PI * .045, an = s.an, go = (n, v) => an[n] = ((an[n] ?? 0) + v * k * (dt || 0)) % (2 * Math.PI * 1e3);      // slowed down to about a twentieth
      const spin = (L, C, a) => { for (const b of L) b.grip.turn(C, RIGHT, a); };
      for (const n of ['in', 'sun', 'ringF', 'ringR', 'carF', 'carR', 'sunO', 'ringO', 'carO', 'lay', 'diff']) go(n, w[n]);
      const L = w.diff * (1 + .22 * s.bend), R = w.diff * (1 - .22 * s.bend); go('axL', L); go('axR', R); go('pF', w.pF - w.carF); go('pR', w.pR - w.carR); go('pO', w.pO - w.carO); go('eng', 1);
      r.p('torque_converter').turn(T, RIGHT, an.eng); if (r.parts.has('trans_pump') && 0) go('x', 0);
      spin(s.input, T, an.in);
      spin(s.sunF, T, an.sun); spin(s.sunR, T, an.sun); spin(s.ringF, T, an.ringF); spin(s.ringR, T, an.ringR); spin(s.carF, T, an.carF); spin(s.carR, T, an.carR); spin(s.sunO, T, an.sunO); spin(s.ringO, T, an.ringO); spin(s.carO, T, an.carO);
      for (const [P, own, car] of [[s.pF, an.pF, an.carF], [s.pR, an.pR, an.carR], [s.pO, an.pO, an.carO]]) for (const b of P) b.grip.turn(b.c, RIGHT, own).turn(T, RIGHT, car);
      spin(s.drive, T, an.ringO); spin(s.lay, G.counter, an.lay); spin(s.case, G.diff, an.diff);
      for (const b of s.bev) b.grip.turn(G.diff, RIGHT, b.c[1] < G.diff[1] ? an.axL : an.axR);
      r.p('axle_l').turn(J.wheel.fl.map((x, i) => i === 1 ? 0 : G.diff[i]), RIGHT, 0);
      for (const [id, a] of [['axle_l', an.axL], ['axle_r', an.axR], ['inter_shaft', an.axR]]) { const B = r.box(id), y = Math.abs(B.lo[1]) < Math.abs(B.hi[1]) ? [B.lo[1], B.hi[1]] : [B.hi[1], B.lo[1]], a0 = [G.diff[0], y[0], G.diff[2]], b0 = id === 'inter_shaft' ? [G.diff[0], y[1], G.diff[2]] : [0, y[1], .334]; r.p(id).turn(a0, sub(b0, a0).map(x => x * Math.sign(b0[1] - a0[1])), a); }
      const on = s.TB[s.g]; for (const [n, L] of Object.entries(s.el)) for (const b of L) r.glow(b.grip, '#ff9a1f', on.includes(n) ? .9 : 0, true);
    },
    tell: s => ({ P: 'Park: no clutch drives the wheels, and a pawl locks the notched wheel on the counter shaft.', R: 'Reverse: the clutch C2 drives the sun gears and the brake B3 holds the rear carrier, so the output turns backward.', N: 'Neutral: the engine turns the converter, but nothing is joined to the output.', 1: 'First: the clutch C1 drives the front ring gear. The rear carrier cannot turn backward, because a one-way clutch holds it. Slow and strong.', 2: 'Second: the brake B2 stops the sun gears. Nothing else changes, so the shift is smooth.', 3: 'Third: C1 and C2 together. All members turn as one block, 1 to 1.', 4: 'Fourth: the overdrive’s brake B0 holds its sun gear. The output now runs faster than the engine.' })[s.g],
    meters: s => { const w = s.w ?? { out: 1, ringO: 1, diff: 1 }, x = w.ringO; return [['Squeezed', s.TB?.[s.g].filter(k => k[0] !== 'F').join(', ') ?? ''], ['Turns of the engine for one of the counter gear', Math.abs(x) < 1e-6 ? 'none' : Math.abs(1 / x).toFixed(2)], ['Wheels', Math.abs(w.diff) < 1e-6 ? 'standing' : `${Math.round(Math.abs(w.diff) * s.rpm)} rpm`]]; },
    note: 'Which clutch works in which gear is Toyota’s own table for the A541E (page 40-1). Tooth counts are not printed there: the model’s are chosen to give the known ratios 2.81, 1.55, 1.00 and 0.73. Slip of the converter is left out.'
  },
  {
    for: ['shifter', 'trans_case'], name: 'Gear lever',
    views: [{ name: 'Lever', of: 'shifter', k: 1.1, for: ['shifter'], dir: [.7, -.55, .4] }], dir: [.6, -.75, .5],
    about: 'The lever pulls a cable, and the cable turns a shaft in the gearbox. A switch on that shaft tells the computer where the lever is.',
    split: ['shifter'], glass: ['trans_case'], ghost: ['steering_wheel', 'column', 'dash_beam', 'firewall'],
    inputs: [{ k: 'g', type: 'pick', name: 'Lever', of: [['P', 'P'], ['R', 'R'], ['N', 'N'], ['D', 'D'], ['2', '2'], ['L', 'L']], v: 'P' }, { k: 'key', type: 'switch', name: 'Turn the key to start' }, { k: 'foot', type: 'switch', name: 'Foot on the brake', v: 1 }],
    init(r, s, J) { s.x = 0; const a = J.paths.shifter[0]; s.pull = r.flow('cable', [...a, [.40, -.31, .62], [.10, -.36, .52], [-.20, -.34, .40], [-.331, -.282, .328]], { color: '#ffb02e', size: .009, gap: .07 }); },
    step(s, dt) { const i = 'PRND2L'.indexOf(s.g), was = s.x; s.x = near(s.x, i, dt, 9); s.sp = (s.x - was) / Math.max(dt, .001); return Math.abs(s.x - i) > .002; },
    pose(r, s, J) { const q = J.shifter, a = .105 * s.x; for (const n of ['Lever', 'Knob and boot', 'Overdrive button', 'Pivot and arm']) r.p('shifter', n).turn(q.a, sub(q.b, q.a), a); r.p('shifter', 'Cable end').move(sub(turned(q.end, q.a, sub(q.b, q.a), a), q.end)); s.pull.speed = clamp(s.sp ?? 0, -5, 5) * .06; s.pull.on = true; r.glow(r.p('trans_case'), '#ff9a1f', s.key && 'PN'.includes(s.g) ? .25 : 0); },
    tell: s => s.key ? ('PN'.includes(s.g) ? 'The switch on the gearbox is closed, and the starter may turn.' : 'Nothing happens: the switch on the gearbox is open. The starter only turns in P and N, so the van cannot jump forward.') : s.g === 'P' ? (s.foot ? 'Park. With your foot on the brake the lever can leave P.' : 'Park. Without a foot on the brake a small bolt holds the lever in P.') : { R: 'Reverse. The back-up lights come on.', N: 'Neutral. The wheels turn free.', D: 'Drive: the computer picks from first to fourth.', 2: 'Second at most, for downhill.', L: 'First only, for steep hills. The engine helps to brake.' }[s.g],
    note: 'The way of the cable from the column to the gearbox is estimated.'
  },
  {
    for: ['mount_left', 'mount_front', 'mount_rear', 'mount_damper', 'control_rod', 'mount_upper', 'subframe'], name: 'What holds the engine', plain: true, dir: [-.9, -.8, .5],
    about: 'When the engine pushes the wheels one way, it wants to turn over the other way. Soft rubber lets it move a little, stiffer rubber and a rod stop it.',
    role: { mount_left: 'carries the gearbox end.', mount_front: 'carries the front.', mount_rear: 'takes the push when you step on the gas.', mount_damper: 'is a small shock absorber for the engine.', control_rod: 'stops the top of the engine from rocking.', mount_upper: 'is the casting on the engine that the rod’s block stands on.' },
    split: ['control_rod'], solid: ['mount_left', 'mount_front', 'mount_rear', 'mount_damper', 'subframe', 'mount_upper'], ghost: ['block', 'head_r', 'head_f', 'oil_pan', 'plenum', 'trans_case', 'trans_end_case'],
    inputs: [{ k: 'g', type: 'range', name: 'Gas pedal', min: -1, max: 1, v: 0, auto: .8, say: v => v > .05 ? `${Math.round(v * 100)}% gas` : v < -.05 ? 'Reverse, or braking with the engine' : 'Idle' }],
    live: true,
    pose(r, s, J) { const T = J.gears.top, a = -.035 * s.g + .002 * Math.sin(s.t * 26); for (const q of r.parts.values()) if (q.how === 'ghost' || q.id === 'mount_upper') r.p(q.id).turn(T, RIGHT, a); for (const id of ['mount_left', 'mount_front', 'mount_rear', 'mount_damper']) r.p(id).turn(T, RIGHT, a * .45);
      const [E0, E1] = J.rod, E = turned(E0, T, RIGHT, a), R = n => r.p('control_rod', n);          // the engine takes the big eye along, the small one stays on the body
      for (const n of ['Engine mounting bracket No. 2', 'Strap', 'Strap screw', 'Rod bracket', 'Noise filter', 'Cross bolt and sleeve']) R(n).turn(T, RIGHT, a);
      for (const n of ['Rod', 'Big rubber eye']) R(n).aim(E0, E1, E, E1);
      r.glow(r.p('mount_rear'), '#ff9a1f', Math.abs(s.g) * .6); r.glow(R('Rod'), '#ff9a1f', Math.abs(s.g) * .5); },
    tell: s => Math.abs(s.g) < .06 ? 'At idle the rubber only swallows the shake.' : s.g > 0 ? 'Gas: the engine leans back. The rear mount and the rod on top hold it.' : 'The other way round. If a mount is torn, you hear a clunk each time you go from D to R.',
    note: 'The lean is drawn about twice as large as it is.'
  },
  {
    for: ['atf_tube', 'cooler_lines', 'trans_pan', 'trans_pump', 'valve_body'], name: 'Gearbox fluid', dir: [-1, -.6, .5],
    about: 'One fluid does it all: it drives, it squeezes the clutches, it cools and it lubricates. The hot fluid runs through a small cooler in the radiator and back.',
    split: ['atf_tube'], solid: ['cooler_lines', 'trans_pump'], glass: ['trans_case', 'trans_pan'], ghost: ['radiator', 'torque_converter'],
    inputs: [{ k: 'hot', type: 'range', name: 'Temperature', min: 20, max: 90, v: 75, auto: 12, go: false, say: v => `${Math.round(v)} °C, ${Math.round(v * 1.8 + 32)} °F` }, { k: 'stick', type: 'range', name: 'Pull the dipstick', min: 0, max: 1, auto: .4, go: false, say: v => v < .01 ? 'In' : v > .99 ? 'Out' : 'Coming out' }],
    init(r, s, J) { const P = J.paths.cooler_lines; s.a = [[P[2], P[0]], [P[3], P[1]]].map(([x, y], i) => r.flow('line' + i, [...x.filter((_, j) => j < x.length - 1), ...y.slice(1)], { color: i ? '#ff8a5a' : '#ff3b20', size: .008, gap: .035 })); s.cool = r.flow('cool', [[-.578, .105, .326], [-.578, .03, .326], [-.578, -.045, .326]], { color: '#ff6a40', size: .008, gap: .03 }); s.up = r.flow('up', [[-.16, -.24, .20], [-.16, -.22, .30], [-.16, -.17, .434]], { color: '#ff5a30', size: .008, gap: .03 }); },
    pose(r, s, J) { const f = .25 + (s.hot - 20) / 160; s.a[0].speed = f; s.a[1].speed = -f; s.cool.speed = f; s.up.speed = f; const p = J.paths.atf_tube[0], d = unit(sub(p[0], p[1])); for (const n of ['Dipstick', 'Orange grip']) r.p('atf_tube', n).move(d, .42 * ease(s.stick)); },
    tell: s => s.stick > .5 ? 'Wipe it, push it in, pull it again. Read the mark for hot when the engine has run for a while, idling in P.' : s.hot < 50 ? 'Cold: the fluid is thick and takes less room, so the stick shows less.' : 'Warm: the fluid has grown, so the HOT mark counts. If it smells burnt or looks brown, the clutches are wearing.',
    note: 'Which of the two lines is the way out is assumed.'
  }
];
function turnedBy(k, u) { const a = k.from, b = k.to, c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], s = norm(c), w = Math.atan2(s, dot(a, b)); return s < 1e-9 ? u : turned(u, [0, 0, 0], c, w); }
function moved(k, p) { return add(k.B1, turnedBy(k, sub(p, k.B))); }

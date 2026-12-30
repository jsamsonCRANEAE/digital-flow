// Mechanisms of the body, the cabin and the lamps. How a mechanism is written is explained in ../works.js.
import { D, add, sub, mix, clamp, ease, turned, wheelOf } from './kit.js';

const RIGHT = [0, 1, 0], UP = [0, 0, 1], BACK = [1, 0, 0];

const DRAWER = s => ['console', 'aux_box', 'ashtray'].includes(s.id);
export const BODY = [
  {
    for: ['window_lift', 'window_motor', 'door_f_glass'], name: 'Front window', dir: s => [-.35, -s.side, .25],
    about: 'A motor lifts the glass with one arm. A second arm, crossed over the first, keeps the glass level.',
    role: { window_motor: 'its small gear turns the toothed end of the lifting arm.', window_lift: 'turns the motor’s slow turning into a straight lift.', door_f_glass: 'rides on the top rail and slides between the door’s skins.' },
    split: ['window_lift', 'window_motor'], solid: ['door_f_glass'], ghost: ['door_f', 'door_f_trim'],
    inputs: [{ k: 'v', type: 'range', name: 'Window', min: 0, max: 1, auto: .22, say: v => v < .01 ? 'Shut' : v > .99 ? 'Open' : `${Math.round(v * 100)}% open` }],
    pose(r, s, J) {
      const W = s.two('window_lift'), O = s.two('window_motor'), m = p => [p[0], s.side * p[1], p[2]], w = J.window, P = m(w.pivot), M = m(w.mid), A = m(w.top1), B = m(w.top2), L = m(w.low);
      const len = Math.hypot(A[0] - P[0], A[2] - P[2]), a0 = Math.atan2(A[2] - P[2], A[0] - P[0]), z1 = A[2] - .485 * s.v, a1 = Math.asin((z1 - P[2]) / len), da = a1 - a0, ax = [0, -1, 0];      // about -y, so that a positive angle lifts the arm
      const tip = [P[0] + len * Math.cos(a1), A[1], z1], M1 = turned(M, P, ax, da), low = Math.hypot(L[0] - M[0], L[2] - M[2]), b0 = Math.atan2(M[2] - L[2], M[0] - L[0]), b1 = Math.PI - Math.asin(clamp((M1[2] - L[2]) / low, -1, 1)), L1 = [M1[0] - low * Math.cos(b1), L[1], L[2]], db = b1 - b0;
      const drop = [0, s.side * .02 * s.v, z1 - A[2]], pin = n => r.p(W, 'Pins and rollers', n);
      r.p(W, 'Lifting arm').turn(P, ax, da);
      r.p(W, 'Second arm').turn(M, ax, db).move(sub(M1, M));
      r.p(W, 'Top rail').move(drop);
      r.p(s.two('door_f_glass')).move(drop);
      pin(0).turn(P, ax, da); pin(1).turn(M, ax, da).move(sub(M1, M)); pin(2).move(sub(tip, A)); pin(3).move([turned(B, M, ax, db)[0] + M1[0] - M[0] - B[0], 0, z1 - B[2]]); pin(4).move(sub(L1, L));
      r.p(W, 'Spring').turn(P, ax, da * .5);
      r.p(O, 'Pinion').turn(m(w.motor), ax, -da * 9.1);
    },
    tell: s => s.v < .01 ? 'The switch is off. The worm gear in the motor holds the glass up, so nobody can push it down.' : s.v > .99 ? 'The glass is all the way down in the door.' : 'The motor turns the toothed arm. Both arms fold like scissors, and the rail stays level.',
    meters: s => [['Glass', `${Math.round(485 * s.v)} mm down`], ['Lifting arm', `${Math.round(44 - 88 * s.v * .99)}° ${s.v > .5 ? 'below level' : 'above level'}`]],
    note: 'The arms move about the pivots of the model, whose shape follows Toyota’s drawing. Travel and gear ratio follow from that shape.'
  },
  {
    for: ['door_lock', 'door_f', 'door_s', 'hatch_lock'], name: 'Door lock',
    views: [{ name: 'Latch', of: s => [1.555, s.side * s.J.lock.loop[1], s.J.lock.loop[2], .085], for: ['door_lock', 'hatch_lock', 'door_f', 'door_s'], dir: s => [.5, -.75 * s.side, .45] }], dir: s => [.55, -s.side, .3], room: 1.25,
    about: 'A fork in the door closes round a steel loop on the pillar. A pawl drops behind the fork, and only a pull at a handle lets it go.',
    role: { door_lock: 'fork, pawl and levers are all in this case.', door_f: 'carries the lock at its rear edge.', door_s: 'has locks of its own. We show the front door’s.', hatch_lock: 'the hatch has a lock of the same kind, upside down. We show the front door’s.' },
    split: ['door_lock'], ghost: ['door_f', 'body_shell'],
    init(r, s) { const L = s.two('door_lock'); if (r.parts.get(s.two('door_f'))) r.parts.get(L).wide = true; r.look('body_shell', 'ghost'); r.add('body_shell', 'ghost'); s.loop = r.extra('loop', () => r.torus([1.5585, s.side * s.J.lock.loop[1], s.J.lock.loop[2]], .0070, .0034, [0, 0, 1], '#c9ccd0')); s.open = 1; s.latched = 0; },
    inputs: [{ k: 'door', type: 'range', name: 'Door', min: 0, max: 1, v: 1, auto: .35, go: false, say: v => v < .01 ? 'Shut' : `${Math.round(v * 60)} mm open` }, { k: 'pull', type: 'switch', name: 'Pull the handle' }, { k: 'lock', type: 'switch', name: 'Lock knob down' }],
    step(s, dt) { const free = s.pull && !s.lock; if (s.door < .02 && !free) s.latched = 1; if (free) s.latched = 0; if (s.latched && s.door > .02) { s.door = 0; delete s.play.door; const e = document.querySelector('#w-door'); if (e) e.value = 0; } return true; },
    pose(r, s, J, dt) {
      const L = s.two('door_lock'), out = [0, s.side * .06 * s.door, 0], c = J.lock.claw, P = [c[0], s.side * c[1], c[2] - .004], shut = 1 - clamp(s.door / .28);
      s.pawl = (s.pawl ?? 0) + ((s.pull ? 1 : 0) - (s.pawl ?? 0)) * Math.min(1, (dt || .016) * 12);
      for (const id of [L, s.two('door_f')]) r.p(id).move(out);
      r.p(L, 'Fork').turn(P, BACK, s.side * (1 - shut) * -1.15);
      r.p(L, 'Rods').move([-.010 * s.pawl, 0, 0]);
      r.glow(r.p(L, 'Fork'), s.latched ? '#ff9a1f' : '#2f7fff', .35);
    },
    tell: s => s.lock && s.pull ? 'Locked: the handle moves the rods, but the lever inside turns idle. The door stays shut.' : s.latched ? 'Shut. The pawl holds the fork, and the fork holds the loop. You cannot pull the door open.' : s.pull ? 'The handle pulls the rods, the pawl lets go, and the fork is free to turn.' : s.door < .28 ? 'The loop pushes the fork round. In a moment the pawl drops in.' : 'Open. The mouth of the fork faces the loop on the pillar.',
    note: 'The door moves only the last 60 millimeters here. The pawl sits inside the case and is not drawn.'
  },
  {
    for: ['rear_wiper', 'rear_wiper_motor', 'rear_nozzle', 'rear_washer_pump'], name: 'Rear wiper and washer',
    views: [{ name: 'Linkage', of: 'rear_wiper_motor', k: 1.15, for: ['rear_wiper_motor'], dir: [-1, -.3, .35] }], dir: [1, -.35, .3],
    about: 'The motor swings a small crank. A long rod carries that swing across the hatch to the shaft of the wiper arm.',
    role: { rear_washer_pump: 'sits on the washer tank in the engine bay and pushes fluid 4.7 meters to the back window.', rear_nozzle: 'turns the stream into a jet that lands on the glass.', rear_wiper: 'the spring in its arm presses the rubber on the glass.' },
    split: ['rear_wiper_motor'], solid: ['rear_wiper', 'rear_nozzle'], glass: ['hatch_glass'], ghost: s => ['hatch', ...(s.id === 'rear_washer_pump' ? ['washer'] : [])],
    inputs: [{ k: 'on', type: 'switch', name: 'Wiper', v: 1 }, { k: 'wash', type: 'switch', name: 'Washer' }],
    init(r, s, J) {
      if (s.id === 'rear_washer_pump') r.add('rear_washer_pump');
      const q = J.rear_wiper, n = q.nozzle, B = r.box('rear_washer_pump').c;
      s.jet = J.rear_wiper.glass.map((g, i) => r.flow('jet' + i, Array.from({ length: 12 }, (_, k) => { const u = k / 11, m = mix(n, g, u), o = .10 * Math.sin(Math.PI * u); return [m[0] + o, m[1], m[2] + o * .3]; }), { color: '#8fd0ff', size: .005, gap: .035 }));
      s.pipe = r.flow('pipe', [B, [B[0] + .05, .70, .62], ...J.paths.harness_body[1].filter(p => p[0] < 3.4), [3.45, .60, 1.30], [3.49, .30, 1.55], J.paths.rear_nozzle[0].at(-1), J.paths.rear_nozzle[0][0], n], { color: '#8fd0ff', size: .009, gap: .10 });
      s.a = 0; s.way = 1;
    },
    step(s, dt) { const run = s.on || s.a > .001; if (run) { s.a += dt * s.way * 1.75; if (s.a >= 1.745) { s.a = 1.745; s.way = -1; } if (s.a <= 0) { s.a = 0; s.way = 1; } } return run || s.wash; },
    pose(r, s, J) {
      const q = J.rear_wiper, a = s.a, M = 'rear_wiper_motor', V1 = turned(q.lever, q.shaft, q.axis, a), rod = D(q.crank, q.lever);
      let b = -a; for (let i = 0; i < 6; i++) { const f = x => D(turned(q.crank, q.motor, q.motor_axis, x), V1) - rod, h = 1e-3; const d = (f(b + h) - f(b - h)) / (2 * h); if (Math.abs(d) < 1e-6) break; b -= clamp(f(b) / d, -.2, .2); }
      const C1 = turned(q.crank, q.motor, q.motor_axis, b);
      r.p('rear_wiper').turn(q.shaft, q.axis, a);
      r.p(M, 'Arm shaft').turn(q.shaft, q.axis, a);
      r.p(M, 'Crank and lever', 1).turn(q.shaft, q.axis, a);
      r.p(M, 'Crank and lever', 0).turn(q.motor, q.motor_axis, b);
      r.p(M, 'Link rod').aim(q.crank, q.lever, C1, V1);
      s.jet.forEach(f => { f.on = !!s.wash; f.speed = 1.3; });
      s.pipe.on = !!s.wash; s.pipe.speed = .9;
    },
    tell: s => s.wash ? 'The pump under the hood pushes fluid all the way back. The jet spreads over the glass.' : s.on ? 'Back and forth. At each turn the rubber flips over, so it always drags behind the arm.' : s.a > .01 ? 'Switched off, it still runs on to its resting place.' : 'At rest, along the lower edge of the glass.',
    meters: s => [['Arm', `${Math.round(s.a * 57.3)}°`]],
    note: 'The swing of 100 degrees, and the way of the washer hose, are estimated.'
  },
  {
    for: ['wipers', 'wiper_motor', 'washer_nozzles', 'washer', 'cowl'], name: 'Windshield wipers',
    views: [{ name: 'Linkage', of: 'wiper_motor', k: 1.1, for: ['wiper_motor'], dir: [-.7, -.3, 1] }], dir: [-1, -.35, .9],
    about: 'The motor’s crank goes round and round. Two rods and two levers turn that into a swing, the same for both arms.',
    role: { washer: 'its pump pushes fluid to the two nozzles.', washer_nozzles: 'aim two jets at the glass.', cowl: 'hides the motor and rods, and lets the rain run off.' },
    split: ['wiper_motor', 'wipers'], solid: s => s.id === 'washer' ? ['washer', 'washer_nozzles'] : ['washer_nozzles'], glass: ['windshield'], ghost: ['cowl'],
    inputs: [{ k: 'sp', type: 'pick', name: 'Wiper switch', of: [[0, 'Off'], [.45, 'Pause'], [1, 'Slow'], [1.6, 'Fast']], v: 1 }, { k: 'wash', type: 'switch', name: 'Washer' }],
    init(r, s, J) {
      const B = r.box('washer').lo, N = [[-.0, .322, 1.0], [-.0, -.372, 1.0]], w = r.box('washer_nozzles');
      s.jets = [.322, -.372].flatMap((y, i) => [-.16, .1].map((d, k) => r.flow(`jet${i}${k}`, Array.from({ length: 12 }, (_, q) => { const u = q / 11, a = [w.c[0], y, w.hi[2]], b = [.42, y + d, 1.26], m = mix(a, b, u); return [m[0] - .05 * Math.sin(Math.PI * u), m[1], m[2] + .16 * Math.sin(Math.PI * u)]; }), { color: '#8fd0ff', size: .005, gap: .035 })));
      s.pipe = s.id === 'washer' ? r.flow('pipe', [[-.417, .626, .60], [-.40, .66, .80], [-.25, .66, .90], [w.c[0] - .05, .40, .95], [w.c[0], .322, w.lo[2]]], { color: '#8fd0ff', size: .007, gap: .06 }) : null;
      s.th = 0; s.hold = 0;
    },
    step(s, dt) {
      const v = s.sp || (Math.abs(Math.sin(s.th / 2)) > .02 ? 1 : 0);
      if (s.sp === .45 && Math.abs(Math.sin(s.th / 2)) < .03 && s.hold < 2.2) { s.hold += dt; return true; }
      if (Math.abs(Math.sin(s.th / 2)) > .2) s.hold = 0;
      const was = s.th;
      if (v) { s.th += dt * (s.sp === .45 ? 1 : v) * 4.7; if (!s.sp && Math.floor(s.th / (2 * Math.PI)) !== Math.floor(was / (2 * Math.PI))) s.th = 0; }
      return !!v || s.wash;
    },
    pose(r, s, J) {
      const w = J.wiper, G = w.crank, c0 = w.jc, b0 = w.jb, P = w.b, th = -s.th, C = turned(c0, G, UP, th), flat = p => [p[0], p[1]], R = Math.hypot(...sub(flat(b0), flat(c0))), L = Math.hypot(b0[0] - P[0], b0[1] - P[1]);
      const d = Math.hypot(C[0] - P[0], C[1] - P[1]), base = Math.atan2(C[1] - P[1], C[0] - P[0]), k = Math.acos(clamp((d * d + L * L - R * R) / (2 * d * L), -1, 1)), was = Math.atan2(b0[1] - P[1], b0[0] - P[0]);
      const d0 = Math.hypot(c0[0] - P[0], c0[1] - P[1]), side = Math.sign(turnOf(was - Math.atan2(c0[1] - P[1], c0[0] - P[0]))) || 1;
      const f = turnOf(base + side * k - was), B1 = turned(b0, P, UP, f), A1 = turned(w.ja, w.a, UP, f), M = 'wiper_motor', N = [-.485, 0, .874];
      r.p(M, 'Crank').turn(G, UP, th); r.p(M, 'Nut').turn(G, UP, th);
      r.p(M, 'Levers', 0).turn(w.a, UP, f); r.p(M, 'Levers', 1).turn(P, UP, f);
      r.p(M, 'Wiper shafts', 0).turn(w.a, UP, f); r.p(M, 'Wiper shafts', 1).turn(P, UP, f);
      r.p(M, 'Drive rod').aim(c0, b0, C, B1); r.p(M, 'Long rod').aim(b0, w.ja, B1, A1);
      [[c0, C], [b0, B1], [w.ja, A1]].forEach(([p, q], n) => r.p(M, 'Ball joints', n).move(sub(q, p)));
      r.p('wipers', 'Driver\'s wiper').turn(w.tips[0], N, f); r.p('wipers', 'Passenger\'s wiper').turn(w.tips[1], N, f);
      s.f = f;
      s.jets.forEach(q => { q.on = !!s.wash; q.speed = 1.4; });
      if (s.pipe) { s.pipe.on = !!s.wash; s.pipe.speed = .6; }
    },
    tell: s => s.wash ? 'The pump sprays, the wipers spread the fluid and carry the dirt away.' : s.sp === .45 ? 'One wipe, then a pause for light rain.' : s.sp ? 'One full turn of the crank is one wipe up and one wipe down.' : 'Off. A contact in the motor lets it run on until the arms lie flat.',
    meters: s => [['Crank', `${Math.round((s.th * 57.3) % 360)}°`], ['Arms', `${Math.round(Math.abs(s.f ?? 0) * 57.3)}° up`]],
    note: 'Position under the cowl and the swing of 95 degrees are estimated. The rods keep their true length at every moment, so the motion follows from the linkage.'
  },
  {
    for: ['hood', 'hood_latch', 'hood_prop', 'hood_hinges', 'hood_seal'], name: 'Hood',
    views: [{ name: 'Latch', of: 'hood_latch', k: 1.5, for: ['hood_latch'], dir: [-1, -.5, .35] }], dir: [-1, -.8, .45],
    about: 'Two latches hold the hood: a claw that the cable releases, and a safety catch that you lift by hand.',
    role: { hood_seal: 'keeps engine fumes out of the air inlet of the cabin when the hood is shut.', hood_prop: 'stands in a hole of the hood and holds it up.' },
    split: ['hood_latch'], solid: ['hood', 'hood_prop', 'hood_hinges'], ghost: ['fender_r', 'fender_l', 'grille', 'rad_support'],
    inputs: [{ k: 'v', type: 'range', name: 'Open the hood', min: 0, max: 1, auto: .2, say: v => v < .02 ? 'Shut' : v < .14 ? 'Cable pulled' : v < .28 ? 'Safety catch' : v > .99 ? 'Open' : 'Lifting' }],
    pose(r, s, J) {
      const h = s.van.data.hinges.hood, cable = clamp(s.v / .10), pop = clamp((s.v - .06) / .08), lift = clamp((s.v - .16) / .08), up = ease(clamp((s.v - .28) / .62)), prop = ease(clamp((s.v - .55) / .40)), k = J.hood, y = [0, 1, 0], ax = [1, 0, 0];
      r.p('hood').turn(h.p, h.axis === 1 ? y : UP, (h.deg * Math.PI / 180) * (up + pop * .022 * (1 - up)));
      r.p('hood_latch', 'Pawl').turn(k.pawl, ax, .45 * cable * (1 - clamp((s.v - .3) / .1)));
      r.p('hood_latch', 'Claw').turn(k.claw, ax, 1.1 * pop);
      r.p('hood_latch', 'Safety catch').turn(k.catch, ax, -.42 * lift * (1 - up));
      const q = s.van.propQ, u = 2 * Math.acos(clamp(q.w, -1, 1)), v = Math.sin(u / 2) || 1;
      r.p('hood_prop').turn(back(s.van.get('hood_prop').org), [q.x / v, -q.z / v, q.y / v], u * prop);
      r.glow(r.p('hood_latch', 'Claw'), '#ff9a1f', pop < .5 ? .5 : 0); r.glow(r.p('hood_latch', 'Safety catch'), '#ff9a1f', pop > .5 && lift < .9 ? .5 : 0);
    },
    tell: s => s.v < .02 ? 'Shut. The claw grips a loop on the hood, and the pawl holds the claw.' : s.v < .14 ? 'The lever inside the van pulls the cable, the pawl turns away, and the hood jumps up a finger’s width.' : s.v < .28 ? 'Now only the safety catch holds it. You reach in and lift it.' : s.v < .9 ? 'The hood swings on its two hinges at the windshield.' : 'The rod stands in its hole and holds the hood.',
    note: 'The loop on the hood is not drawn.'
  },
  {
    for: ['hatch', 'hatch_struts', 'hatch_glass', 'hatch_trim', 'bumper_r', 'stoplight'], name: 'Hatch', dir: [1, -.9, .35],
    about: 'Two gas struts push the heavy hatch up. Shut, they push almost in line with the hinge, so they do not try to open it.',
    role: { stoplight: 'sits on the hatch and goes up with it.', hatch_trim: 'covers the lock and the wiper motor.' },
    solid: ['hatch', 'hatch_glass', 'hatch_trim', 'hatch_lock', 'hatch_lamp_r', 'hatch_lamp_l', 'rear_wiper', 'license_lamp', 'stoplight'], split: ['hatch_struts'], ghost: ['body_shell', 'side_r', 'side_l', 'roof', 'bumper_r'],
    inputs: [{ k: 'v', type: 'range', name: 'Open the hatch', min: 0, max: 1, auto: .25, say: v => v < .01 ? 'Shut' : v > .99 ? 'Open' : `${Math.round(v * 100)}%` }],
    pose(r, s) {
      const h = s.van.data.hinges.hatch, a = h.deg * Math.PI / 180 * ease(s.v), ax = h.axis === 1 ? RIGHT : UP, [lo, hi] = s.van.data.strut, hi1 = turned(hi, h.p, ax, a);
      for (const k of ['hatch', 'hatch_glass', 'hatch_trim', 'hatch_lock', 'hatch_lamp_r', 'hatch_lamp_l', 'rear_wiper', 'license_lamp', 'stoplight']) r.p(k).turn(h.p, ax, a);
      for (const b of r.find('hatch_struts', () => true)) { const c = b.mat === 'chrome' ? [hi, hi1] : [lo, lo], q = [Math.atan2(hi[2] - lo[2], hi[0] - lo[0]), Math.atan2(hi1[2] - lo[2], hi1[0] - lo[0])]; b.grip.turn(c[0], [0, -1, 0], q[1] - q[0]).move(sub(c[1], c[0])); }
      s.len = D(lo, hi1);
    },
    tell: s => s.v < .02 ? 'Shut. The lock in the middle holds it on a loop in the sill.' : s.v < .25 ? 'You lift the first bit yourself. Then the struts take over.' : s.v < .98 ? 'The gas pushes the rods out of the tubes, and the hatch rises by itself.' : 'Open. The struts carry it. Weak struts let it sink, so check them when it is cold.',
    meters: s => [['Length of a strut', `${Math.round(1000 * (s.len ?? .48))} mm`]]
  },
  {
    for: ['door_s', 'door_s_glass', 'door_s_trim', 'side'], name: 'Sliding door', dir: s => [.35, s.side, .3],
    about: 'The door hangs on three rollers: one at the top, one at the bottom and one in the track below the rear side glass. The tracks bend inward at the front, so the door first steps out and then slides back.',
    role: { side: 'carries the long track for the rear roller.' },
    solid: ['door_s', 'door_s_glass', 'door_s_trim'], ghost: ['side', 'door_f', 'body_shell', 'roof'],
    inputs: [{ k: 'v', type: 'range', name: 'Open the door', min: 0, max: 1, auto: .25, say: v => v < .01 ? 'Shut' : v > .99 ? 'Open' : `${Math.round(v * 100)}%` }],
    pose(r, s) { const h = s.van.data.hinges[`slide_${s.side > 0 ? 'r' : 'l'}`].slide, v = ease(s.v), t = [h[0] * v, h[1] * Math.min(1, v * 4), 0]; for (const k of ['door_s', 'door_s_glass', 'door_s_trim']) r.p(s.two(k)).move(t); },
    tell: s => s.v < .01 ? 'Shut and flush with the side.' : s.v < .28 ? 'Out first: the rollers follow the bend of the tracks.' : s.v < .99 ? 'Then straight back, close along the side of the van.' : 'Open. A catch holds it there, also on a hill.',
    note: 'The rollers are not drawn yet.'
  },
  {
    for: ['seat_driver', 'seat_pass', 'seat_2l', 'seat_2r', 'seat_3l', 'seat_3r'], name: 'Seat', dir: s => [-.8, s.id.endsWith('l') || s.id === 'seat_driver' ? -1 : 1, .4],
    about: 'The backrest turns on two hinges. Front seats slide on rails with a row of notches.',
    split: s => [s.id], ghost: ['floor'],
    inputs: s => [{ k: 'lean', type: 'range', name: 'Backrest', min: -1, max: 1, v: 0, auto: .5, go: false, say: v => v < -.05 ? `${Math.round(-v * (/_[23]/.test(s.id) ? 88 : 18))}° forward` : v > .05 ? `${Math.round(v * 30)}° back` : 'Upright' }, ...(/driver|pass/.test(s.id) ? [{ k: 'sl', type: 'range', name: 'Slide', min: -1, max: 1, v: 0, auto: .6, go: false, say: v => `${Math.round(Math.abs(v) * 110)} mm ${v < 0 ? 'forward' : 'back'}` }] : [{ k: 'out', type: 'range', name: 'Lift it out', min: 0, max: 1, auto: .4, go: false, say: v => v < .01 ? 'Latched' : v > .99 ? 'Out' : 'Coming out' }]), { k: 'head', type: 'range', name: 'Head restraint', min: 0, max: 1, v: 0, say: v => `${Math.round(v * 60)} mm up` }],
    pose(r, s) {
      const B = r.box(s.id), id = s.id, L = r.parts.get(id).pieces, frame = L.find(p => /^Frame/.test(p.name)).bodies[0], hinge = [frame.lo[0] + .465, B.c[1], frame.hi[2] - .045], a = s.lean < 0 ? s.lean * (/_[23]/.test(id) ? 1.53 : .31) : s.lean * .52;
      for (const p of L) if (/Backrest|Head|pocket|posts|Armrest|Collars/.test(p.name)) p.grip.turn(hinge, [0, 1, 0], a);
      const h = L.find(p => p.name === 'Head restraint'), up = [-Math.sin(.31 - 0) * -1, 0, Math.cos(.31)];
      const d = turned([.31, 0, .95], [0, 0, 0], [0, 1, 0], a).map(x => x * .06 * s.head); h.grip.move(d); L.find(p => p.name === 'Seat posts').grip.move(d);
      if (s.sl) for (const p of L) if (!/^Frame/.test(p.name)) p.grip.move([.11 * s.sl, 0, 0]);
      if (s.out) r.p(id).turn([frame.hi[0], B.c[1], frame.lo[2]], [0, 1, 0], -.35 * Math.min(1, s.out * 2)).move([0, 0, .45 * ease(clamp(s.out * 1.6 - .6))]);
    },
    tell: s => s.out > .01 ? 'The hooks at the feet let go of the bars in the floor. Tilt it, then lift it out. Two people make it easy.' : s.lean < -.6 ? 'Folded flat onto the cushion.' : s.lean > .4 ? 'Leaning back. For driving, sit upright: the belt only works then.' : 'Upright. Set the head restraint level with the top of your ears.',
    note: 'How far the seat slides and leans is estimated.'
  },
  {
    for: ['seat_belts', 'airbag_d', 'airbag_p', 'steering_wheel', 'dash', 'dash_beam'], name: 'In a crash',
    views: [{ name: 'Driver', of: [.95, -.38, .98, .62], for: ['airbag_d', 'steering_wheel'], dir: [.35, -1, .3] }], dir: [.6, .9, .45],
    about: 'A sensor feels the crash, the computer fires both front airbags, and the belts lock. All of it is over before you can blink. Here it runs in slow motion.',
    role: { dash_beam: 'takes the push of the airbags and holds the column.', dash: 'its lid over the passenger bag tears open along a thin line.', steering_wheel: 'the driver’s bag sits in its hub.' },
    solid: ['steering_wheel', 'airbag_d', 'airbag_p', 'seat_belts'], ghost: ['dash', 'seat_driver', 'seat_pass', 'column', 'dash_beam', 'windshield'],
    init(r, s) {
      const d = r.box('airbag_d').c, p = r.box('airbag_p');
      s.bags = [[d, [.8376, 0, .5463], .33, 'a'], [[p.c[0], p.c[1], p.hi[2]], [.62, 0, .78], .40, 'b']].map(([c, dir, R, n]) => ({ c, dir, R, g: r.extra('bag' + n, () => r.ball(R, '#e9e4d8')) }));
      for (const b of s.bags) b.g.rest.identity();
    },
    inputs: [{ k: 'ms', type: 'range', name: 'Time since the crash began', min: 0, max: 150, auto: 22, step: 1, say: v => `${Math.round(v)} ms` }],
    pose(r, s) {
      const t = s.ms, f = ease(clamp((t - 22) / 32)), out = clamp((t - 70) / 80), k = f * (1 - .45 * out);
      for (const b of s.bags) { b.g.o.visible = k > .02; b.g.rest.makeScale(Math.max(.01, k), Math.max(.01, k * .78), Math.max(.01, k)); b.g.aim([0, 0, 0], [0, 0, 1], b.c.map((x, i) => x + b.dir[i] * b.R * .62 * k), b.c.map((x, i) => x + b.dir[i] * (b.R * .62 * k + 1))); }
      r.glow(r.p('seat_belts'), '#ff9a1f', t > 8 && t < 120 ? .35 : 0);
    },
    tell: s => s.ms < 8 ? 'The bumper touches. Nobody in the van feels it yet.' : s.ms < 22 ? 'The sensors measure how fast the van slows down. The belts have locked.' : s.ms < 55 ? 'The gas fills the bags. You still move forward at the old speed.' : s.ms < 75 ? 'The bags are full just as you reach them.' : s.ms < 149 ? 'You sink in, and the gas leaves through holes in the back. That is what makes it soft.' : 'Over. A blink takes about twice as long.',
    note: 'The times are typical for front airbags, not measured on this van. Bags are drawn as plain shapes.'
  },
  {
    for: ['headlight', 'turn_signal', 'fog', 'taillight', 'hatch_lamp', 'license_lamp', 'stoplight', 'dome', 'door_lamp'], name: 'Lamps', dir: s => /^(tail|hatch|lic|stop)/.test(s.id) ? [1, -.55, .35] : /^(dome|door)/.test(s.id) ? [.7, -.8, .5] : [-1, -.6, .35], room: 1.05,
    about: 'Every lamp is a bulb, a mirror that aims it and a lens that colors it. The stalk, the pedal and the gear lever switch them.',
    solid: ['headlight_r', 'headlight_l', 'turn_signal_r', 'turn_signal_l', 'fog_r', 'fog_l', 'taillight_r', 'taillight_l', 'hatch_lamp_r', 'hatch_lamp_l', 'license_lamp', 'stoplight', 'dome', 'door_lamp_r', 'door_lamp_l'],
    ghost: ['hood', 'side_r', 'side_l', 'fender_r', 'fender_l', 'bumper_f', 'bumper_r', 'hatch', 'door_f_r', 'door_f_l', 'door_s_r', 'door_s_l', 'roof', 'windshield'],
    inputs: [{ k: 'main', type: 'pick', name: 'Light switch', of: [[0, 'Off'], [1, 'Parking'], [2, 'Low beam'], [3, 'High beam']], v: 2 }, { k: 'turn', type: 'pick', name: 'Turn signal', of: [[0, 'Off'], [-1, 'Left'], [1, 'Right'], [2, 'Hazard']] }, { k: 'fog', type: 'switch', name: 'Fog lights' }, { k: 'brake', type: 'switch', name: 'Brake pedal' }, { k: 'rev', type: 'switch', name: 'Reverse gear' }, { k: 'door', type: 'switch', name: 'A door is open' }],
    init(r, s) { for (const [i, y] of [[0, 1], [1, -1]]) { s['b' + i] = r.beam('low' + i, [-.80, y * .64, .738], [-1, 0, -.06], 2.6, .55, '#fff1cf'); s['f' + i] = r.beam('fog' + i, [-.90, y * .672, .361], [-1, 0, -.05], 1.3, .5, '#fff1cf'); s['r' + i] = r.beam('rev' + i, [3.86, y * .53, .945], [1, 0, -.12], 1.2, .4, '#ffffff'); } },
    live: s => !!s.turn,
    pose(r, s) {
      const blink = (s.t % .7) < .36, g = (id, c, k) => r.glow(r.p(id), c, k), tail = s.main ? .28 : 0, stop = s.brake ? 1.1 : 0;
      for (const [q, y] of [['r', 1], ['l', -1]]) {
        const w = blink && (s.turn === 2 || s.turn === y);
        g('headlight_' + q, '#fff0cc', s.main === 3 ? 1.5 : s.main === 2 ? .9 : 0);
        g('turn_signal_' + q, '#ff8a00', w ? 1.2 : s.main ? .22 : 0);
        g('fog_' + q, '#fff0cc', s.fog && s.main ? .9 : 0);
        g('taillight_' + q, '#ff1a10', w ? 1.3 : Math.max(tail, stop));
        g('hatch_lamp_' + q, s.rev ? '#ff8a80' : '#ff1a10', Math.max(tail, stop, s.rev ? .5 : 0));
        g('door_lamp_' + q, '#fff0cc', s.door ? 1 : 0);
        const i = y > 0 ? 0 : 1;
        s['b' + i].o.material.opacity = s.main === 3 ? .20 : s.main === 2 ? .11 : 0;
        s['f' + i].o.material.opacity = s.fog && s.main ? .10 : 0;
        s['r' + i].o.material.opacity = s.rev ? .12 : 0;
      }
      g('stoplight', '#ff1a10', stop); g('license_lamp', '#fff0cc', s.main ? .5 : 0); g('dome', '#fff0cc', s.door ? .8 : 0);
      if (s.main === 3) for (const i of [0, 1]) s['b' + i].turn([-.80, 0, .738], RIGHT, .05);
    },
    changed(s, k) { s.last = k; },
    tell: s => s.last === 'brake' && s.brake ? 'The pedal lets go of a small switch. Both rear lamps, the pair on the hatch and the high lamp come on, even without the key.' : s.last === 'rev' && s.rev ? 'The gear lever’s switch lights the white window low in the hatch lamps.' : s.turn === 2 ? 'Hazard: a relay clicks all four corners on and off together.' : s.turn ? 'A relay clicks the lamps of one side on and off. If it clicks twice as fast, one bulb is out.' : s.last === 'door' && s.door ? 'A switch in the door frame lights the cabin and the ground.' : s.fog && !s.main ? 'Fog lights only come on with the other lights.' : ['All off.', 'Parking lights: small bulbs in front, tail and plate lamps behind.', 'Low beam reaches the road ahead and drops off to the left, out of oncoming eyes.', 'High beam uses the second wire in the same bulb and throws the light far and level.'][s.main],
    note: 'Which lamps come on together follows the owner’s manual and US practice. The front turn signal also serves as parking light and side marker.'
  },
  {
    for: ['speaker_f', 'speaker_r', 'radio'], name: 'Sound', dir: s => [-.3, -s.side, .3],
    about: 'The radio sends a changing current through a coil on the cone. The magnet pushes that coil in and out, and the cone pushes the air.',
    split: s => s.id.startsWith('speaker_r') ? ['speaker_r'] : ['speaker_f'], solid: s => s.id === 'radio' ? ['radio'] : [], ghost: s => s.id.startsWith('speaker_r') ? ['quarter_trim'] : ['door_f'],
    inputs: [{ k: 'hz', type: 'range', name: 'Tone', min: 30, max: 400, v: 60, step: 1, say: v => `${Math.round(v)} Hz` }, { k: 'vol', type: 'range', name: 'Volume', min: 0, max: 1, v: .6, say: v => `${Math.round(v * 100)}%` }, { k: 'hear', type: 'switch', name: 'Let me hear it' }],
    live: s => s.vol > 0,
    init(r, s) { s.sp = s.two(s.id.startsWith('speaker_r') ? 'speaker_r' : 'speaker_f'); const c = r.box(s.sp).c; s.wave = [0, 1, 2].map(i => r.extra('wave' + i, () => r.torus([0, 0, 0], 1, .012))); s.c = c; },
    pose(r, s) {
      const a = Math.sin(s.t * 2 * Math.PI * Math.min(6, s.hz / 25)) * .006 * s.vol * Math.min(1.6, 90 / s.hz);
      r.p(s.sp, 'Cone').move([0, s.side * a, 0]);
      s.wave.forEach((g, i) => { const u = (s.t * .9 + i / 3) % 1; g.rest.identity(); g.o.visible = s.vol > .02; g.o.material.opacity = .5 * (1 - u) * s.vol; g.rest.makeScale(.05 + .16 * u, .05 + .16 * u, .05 + .16 * u); g.aim([0, 0, 0], [1, 0, 0], [s.c[0], s.c[1] - s.side * (.03 + .16 * u), s.c[2]], [s.c[0], s.c[1] - s.side * (1.03 + .16 * u), s.c[2]]); });
      s.tone?.(s.hear ? s.vol : 0, s.hz);
    },
    changed(s, k) { if (k === 'hear' && s.hear && !s.tone) s.tone = toneOf(); },
    stop(s) { s?.tone?.(0, 60, true); },
    tell: s => s.vol < .02 ? 'Silent: no current, the cone rests in the middle.' : s.hz < 90 ? 'Low notes need a lot of air, so the cone moves far.' : s.hz < 220 ? 'Middle notes: shorter strokes, more of them.' : 'High notes: the cone hardly moves, but many times a second.',
    note: 'The motion is slowed down and drawn larger than life.'
  },
  {
    for: ['horns'], name: 'Horn', dir: [-1, .5, .3], about: 'Current pulls a steel diaphragm in, and that very pull breaks the current. It snaps back, and the game starts over, hundreds of times a second.',
    split: ['horns'], ghost: ['grille', 'bumper_f_bar', 'rad_support', 'hood_latch'],
    inputs: [{ k: 'on', type: 'switch', name: 'Press the horn' }],
    live: s => !!s.on,
    init(r, s) { s.c = r.find('horns', () => true, 'Mouths').map(b => b.c); s.wave = s.c.flatMap((c, k) => [0, 1, 2].map(i => ({ c, k, i, g: r.extra(`w${k}${i}`, () => r.torus([0, 0, 0], 1, .012)) }))); },
    pose(r, s) {
      const a = s.on ? Math.sin(s.t * 60) * .0016 : 0;
      r.p('horns', 'Rims and nuts').move([a, 0, 0]); r.p('horns', 'Horns').move([-a, 0, 0]);
      for (const w of s.wave) { const u = (s.t * (1.4 + .3 * w.k) + w.i / 3) % 1; w.g.o.visible = !!s.on; w.g.o.material.opacity = .55 * (1 - u); w.g.rest.makeScale(.04 + .22 * u, .04 + .22 * u, .04 + .22 * u); w.g.aim([0, 0, 0], [1, 0, 0], [w.c[0] - .05 - .3 * u, w.c[1], w.c[2]], [w.c[0] - 1.05 - .3 * u, w.c[1], w.c[2]]); }
      s.tone?.(s.on ? .5 : 0, 415);
    },
    changed(s, k) { if (s.on && !s.tone) s.tone = toneOf([415, 350], 'sawtooth'); },
    stop(s) { s?.tone?.(0, 415, true); },
    tell: s => s.on ? 'Both sound at once, a high one and a low one. Two notes carry farther than one.' : 'The pad on the steering wheel closes a relay, and the relay feeds both horns.',
    note: 'The pitch you hear is typical, not measured on this van.'
  },
  {
    for: ['mirror', 'rear_mirror', 'visors'], name: 'Mirrors', dir: s => s.id.startsWith('mirror') ? [1, s.side * .25, .25] : [1, 0, -.05],
    about: 'A mirror sends light back at the angle it came in. Turn the glass by one degree, and what you see moves by two.',
    split: s => s.id === 'visors' ? ['visors'] : s.id === 'rear_mirror' ? ['rear_mirror'] : ['mirror'], ghost: s => s.id.startsWith('mirror') ? ['door_f', 'door_f_glass'] : ['windshield', 'headliner'],
    inputs: s => s.id === 'visors' ? [{ k: 'a', type: 'range', name: 'Fold it down', min: 0, max: 1, auto: .5, say: v => `${Math.round(v * 95)}°` }] : [{ k: 'a', type: 'range', name: 'Up and down', min: -1, max: 1, v: 0, auto: .8, go: false, say: v => `${(v * 8).toFixed(1)}°` }, { k: 'b', type: 'range', name: 'Left and right', min: -1, max: 1, v: 0, auto: .8, go: false, say: v => `${(v * 8).toFixed(1)}°` }, ...(s.id === 'rear_mirror' ? [{ k: 'n', type: 'switch', name: 'Night position' }] : [{ k: 'f', type: 'range', name: 'Fold the housing', min: 0, max: 1, auto: .6, go: false, say: v => `${Math.round(v * 60)}°` }])],
    pose(r, s) {
      if (s.id === 'visors') { for (const n of ['Visor boards', 'Vanity mirrors', 'Mirror covers']) r.parts.get('visors').pieces.find(p => p.name === n).bodies.forEach(b => { const B = r.parts.get('visors').pieces.find(p => p.name === 'Visor boards').bodies.find(q => Math.sign(q.c[1]) === Math.sign(b.c[1])); b.grip.turn([B.lo[0] + .012, 0, B.hi[2] - .006], RIGHT, 1.66 * s.a); }); return; }
      const id = s.id, inner = id === 'rear_mirror', G = r.parts.get(id).pieces.find(p => p.name === 'Mirror glass').bodies[0], c = G.c, all = inner ? ['Mirror glass', 'Housing', 'Night lever'] : ['Mirror glass'];
      for (const n of all) r.p(id, n).turn(c, RIGHT, -.14 * s.a - (s.n ? .075 : 0)).turn(c, UP, .14 * s.b);
      if (s.f) for (const n of ['Mirror glass', 'Housing']) { const F = r.parts.get(id).pieces.find(p => p.name === 'Foot').bodies[0].c; r.p(id, n).turn([F[0], F[1], 0], UP, s.side * 1.05 * s.f); }
    },
    tell: s => s.id === 'visors' ? (s.a > .6 ? 'Down against low sun. Unclip one end and it swings to the side window.' : 'Folded up under the headliner.') : s.n ? 'Night: the glass is a slight wedge. Tilted, only the weak reflection of its front face reaches you, and headlights no longer blind.' : s.f > .1 ? 'It gives way when something hits it, in either direction.' : 'Set the side mirrors so that you only just see your own van. The blind spot gets smaller.'
  },
  {
    for: ['glovebox', 'console', 'aux_box', 'ashtray', 'fuel_door', 'fuel_filler'], name: 'Flap and lock', dir: s => s.id.startsWith('fuel') ? [.5, -1, .3] : [1, .2, .35],
    about: 'A door on a hinge or a drawer, held by a small catch.',
    split: s => s.id.startsWith('fuel') ? ['fuel_door', 'fuel_filler'] : [s.id], solid: s => DRAWER(s) ? ['console', 'aux_box', 'ashtray', 'radio', 'switch_row', 'outlets'].filter(i => i !== s.id) : [], ghost: s => s.id.startsWith('fuel') ? ['side_l', 'fuel_tank'] : ['dash', 'dash_beam', 'hvac'],
    inputs: s => [{ k: 'v', type: 'range', name: DRAWER(s) ? 'Pull it out' : 'Open it', min: 0, max: 1, auto: .4, say: v => v < .01 ? 'Shut' : v > .99 ? 'Open' : `${Math.round(v * 100)}%` }, ...(s.id.startsWith('fuel') ? [{ k: 'cap', type: 'range', name: 'Unscrew the cap', min: 0, max: 1, auto: .4, go: false, say: v => v < .01 ? 'Tight' : v > .99 ? 'Off' : 'Turning' }] : [])],
    pose(r, s) {
      if (s.id === 'glovebox') { const B = r.box('glovebox'); r.p('glovebox').turn([B.hi[0] - .03, 0, B.lo[2] + .008], RIGHT, 1.05 * ease(s.v)); return; }
      if (DRAWER(s)) { r.p(s.id === 'ashtray' ? 'ashtray' : 'aux_box').move([(s.id === 'ashtray' ? .055 : .10) * ease(s.v), 0, 0]); return; }
      const d = r.box('fuel_door'), P = r.parts.get('fuel_filler').pieces.find(p => p.name === 'Cap').bodies[0], a = s.J.paths.fuel_filler[0], n = unitOf(sub(a[0], a[1])), door = Math.max(s.v, s.cap > .01 ? 1 : 0);
      r.p('fuel_door').turn([d.lo[0] + .006, d.hi[1] - .008, 0], UP, 1.75 * ease(door));
      r.p('fuel_filler', 'Cap').turn(P.c, n, 6 * s.cap).move(n.map(x => x * (.03 * Math.min(1, s.cap * 1.3) + .16 * ease(clamp(s.cap * 2 - 1)))));
    },
    tell: s => s.id === 'glovebox' ? 'Turn the lock, pull the catch, and the bin swings down with the door.' : DRAWER(s) ? s.id === 'ashtray' ? 'It slides out like a small drawer. Lift it over the stop to empty it.' : 'The box at the bottom pulls out by its notch.' : s.cap > .5 ? 'Off. If it hisses, wait until it stops: that is vapor pressure from the tank.' : s.cap > .01 ? 'A short turn is enough. When you close it, turn until it clicks, or the check engine light may come on.' : s.v > .5 ? 'A lever by the driver’s seat releases the door. A spring pushes it out a little.' : 'Flush with the side.'
  },
  {
    for: ['bumper_f', 'bumper_f_bar', 'rails', 'body_shell', 'floor', 'rockers', 'firewall', 'apron', 'rad_support', 'roof', 'wheelhouses', 'bumper_r_bar', 'fender', 'grille'], name: 'Where the force goes', dir: [-.75, -1, .55],
    about: 'This van has no separate frame. The whole body carries every load, and in a crash the front folds up so that the cabin does not have to.',
    role: { bumper_f: 'is only a skin. It springs back after a slow bump.', bumper_f_bar: 'is the first to push back and hands the force to both rails.', rails: 'fold like an accordion. That uses up the energy.', rockers: 'carry the force along below the doors.', floor: 'ties the two sides together.', firewall: 'spreads the force and keeps the engine out.', roof: 'carries part of the force above the doors.', apron: 'is the upper way for the force, over the wheel.', body_shell: 'its pillars pass the force up to the roof and down to the sill.', bumper_r_bar: 'does the same job for a crash from behind.', fender: 'only a skin. It is bolted on and carries nothing.', grille: 'only a skin. It carries nothing.', wheelhouses: 'take the push of the rear shocks.', rad_support: 'ties the two rails together at the front.' },
    solid: ['bumper_f_bar', 'rails', 'rockers', 'bumper_r_bar'], glass: ['floor', 'firewall', 'apron_r', 'apron_l', 'rad_support', 'body_shell', 'wheelhouses'], ghost: ['bumper_f', 'grille', 'fender_r', 'fender_l', 'roof', 'subframe', 'side_r', 'side_l', 'bumper_r'],
    init(r, s) {
      if (!['solid'].includes(r.parts.get(s.id)?.how)) r.look(s.id, 'solid');
      const F = (n, p, o) => [1, -1].map(y => r.flow(n + y, p.map(q => [q[0], q[1] * y, q[2]]), { size: .016, gap: .16, color: '#ff7a2f', ...o }));
      s.front = [...F('low', [[-.92, .46, .51], [-.55, .46, .50], [-.1, .45, .48], [.35, .43, .42], [.9, .60, .36], [1.4, .84, .37], [2.4, .84, .37]]), ...F('tun', [[.35, .43, .42], [.8, .40, .34], [1.6, .40, .33], [2.5, .45, .36]]), ...F('top', [[-.60, .64, .78], [-.1, .66, .86], [.35, .74, .98], [.62, .72, 1.25], [1.1, .58, 1.56], [2.2, .56, 1.62]])];
      s.rear = [...F('rlow', [[3.86, .45, .52], [3.4, .45, .50], [2.9, .47, .46], [2.4, .55, .38], [1.6, .84, .37], [.9, .84, .37]])];
    },
    inputs: [{ k: 'hit', type: 'pick', name: 'Push from', of: [['f', 'The front'], ['r', 'Behind'], ['w', 'The wheels']], v: 'f' }, { k: 'f', type: 'range', name: 'How hard', min: 0, max: 1, v: .4, auto: .35, say: v => v < .15 ? 'Parking bump' : v < .5 ? 'Slow crash' : v < .8 ? 'Hard crash' : 'Very hard crash' }],
    pose(r, s) {
      const k = s.f, w = s.hit === 'w';
      for (const q of s.front) { q.on = s.hit === 'f' && k > .12; q.speed = .5 + 1.2 * k; }
      for (const q of s.rear) { q.on = s.hit === 'r' && k > .12; q.speed = .5 + 1.2 * k; }
      const crush = s.hit === 'f' ? clamp((k - .3) / .7) : 0;
      if (s.bent !== crush) { s.bent = crush; const fold = p => p[0] < -.28 ? [-.28 + (p[0] + .28) * (1 - .42 * crush), p[1] + (p[0] < -.35 && p[2] < .75 ? .02 * crush * Math.sin(p[0] * 46) : 0), p[2] + (p[0] < -.35 && p[2] < .75 ? .018 * crush * Math.sin(p[0] * 46 + 1) : 0)] : p; for (const id of ['rails', 'bumper_f_bar', 'rad_support', 'apron_r', 'apron_l']) if (r.parts.has(id)) r.bend(id, fold); for (const id of ['bumper_f', 'grille', 'fender_r', 'fender_l']) if (r.parts.has(id)) r.bend(id, fold); }
      for (const id of ['bumper_f_bar']) r.glow(r.p(id), '#ff5a1f', s.hit === 'f' ? .25 + .5 * k : 0);
      r.glow(r.p('bumper_r_bar'), '#ff5a1f', s.hit === 'r' ? .25 + .5 * k : 0);
      r.glow(r.p('rails'), '#ff5a1f', w ? .3 + .3 * k : k > .12 ? .35 * k : 0); r.glow(r.p('rockers'), '#ff5a1f', k > .45 || w ? .35 * k : 0);
    },
    tell: s => s.hit === 'w' ? 'Every bump of the road goes from spring and strut into the body. That is why rust in the rails or towers is serious.' : s.f < .12 ? 'The plastic cover gives way and springs back. Nothing else is touched.' : s.hit === 'r' ? 'The beam spreads the push to both rails, and the rails pass it on to the sills.' : s.f < .5 ? 'The steel beam pushes on both rails. The fender and the grille carry nothing.' : 'The front rails fold. Above them the force goes over the wheel and up the windshield pillar into the roof. The cabin keeps its shape.',
    note: 'The paths follow how such bodies are built. How far the front folds is only an illustration, not a crash test of this van.'
  },
  {
    for: ['carpet', 'headliner', 'quarter_trim', 'door_f_trim', 'liner_f', 'quarter_glass', 'windshield', 'roof_rail', 'roof_bars', 'cowl_shield', 'exhaust_shield'], name: 'What it keeps out', dir: [-.8, -1, .6],
    about: 'The outer layer sheds rain, the steel carries, and the inner layer keeps noise and heat away from you.',
    role: { carpet: 'its pad swallows the noise of road and exhaust.', headliner: 'softens the drumming of rain on the roof.', liner_f: 'takes the stones and the spray of the front wheel.', windshield: 'is glued in, so it seals and stiffens the body at once.', quarter_glass: 'is glued in like the windshield.', roof_rail: 'carries the cross bars and hides the seam of the roof.', roof_bars: 'share the load on the roof between both rails.', cowl_shield: 'keeps rain off the engine.', exhaust_shield: 'throws the heat of the exhaust back, away from the floor.', door_f_trim: 'a sheet behind it leads water back out at the foot of the door.', quarter_trim: 'hides wires, belts and the wheel arch.' },
    solid: s => ['roof', 'windshield', 'headliner', 'carpet', 'quarter_trim_r', 'quarter_trim_l', 'quarter_glass_r', 'quarter_glass_l', 'liner_f_r', 'liner_f_l', 'door_f_trim_r', 'door_f_trim_l', 'cowl', 'roof_rail_r', 'roof_rail_l', 'roof_bars', 'exhaust_shield', ...(s.id === 'cowl_shield' ? ['cowl_shield'] : [])], ghost: ['body_shell', 'side_r', 'side_l', 'floor', 'fender_r', 'fender_l', 'hood', 'hatch'],
    init(r, s) { s.drops = Array.from({ length: 14 }, (_, i) => { const x = .5 + (i % 7) * .42, y = i < 7 ? -.3 : .3; return r.flow('rain' + i, [[x, y, 2.5], [x, y, 1.69], [x, Math.sign(y) * .62, 1.63], [x, Math.sign(y) * .86, 1.1], [x, Math.sign(y) * .95, .7], [x, Math.sign(y) * .95, .2]], { color: '#8fd0ff', size: .010, gap: .30 }); }); },
    inputs: [{ k: 'v', type: 'range', name: 'Peel it apart', min: 0, max: 1, auto: .3, go: false, v: .5, say: v => v < .01 ? 'Together' : v > .99 ? 'Apart' : `${Math.round(v * 100)}%` }, { k: 'rain', type: 'switch', name: 'Rain', v: 1 }],
    pose(r, s) { const v = ease(s.v); for (const q of r.parts.values()) if (q.how === 'solid') { const e = q.part.ex; r.p(q.id).move([0, e[1] * .55 * v, (e[2] > 2 ? (e[2] - 1.5) * .55 : e[2] * .25) * v]); } s.drops.forEach((f, i) => { f.on = !!s.rain; f.speed = 1.8 + (i % 3) * .2; }); },
    tell: s => s.v > .4 ? 'Outside the skin and the glass, inside the soft layers. The steel between them is only outlined.' : 'Together: no gap for water, wind or noise.'
  }
];
const turnOf = a => Math.atan2(Math.sin(a), Math.cos(a)), back = v => [v.x, -v.z, v.y], unitOf = v => { const n = Math.hypot(...v); return v.map(x => x / n); };
function toneOf(notes = [1], type = 'sine') {
  const C = new (window.AudioContext ?? window.webkitAudioContext)(), g = C.createGain(), O = notes.map(() => { const o = C.createOscillator(); o.type = type; o.connect(g); o.start(); return o; });
  g.gain.value = 0; g.connect(C.destination);
  return (vol, hz, end) => { g.gain.setTargetAtTime(vol * (type === 'sine' ? .35 : .06), C.currentTime, .03); O.forEach((o, i) => o.frequency.setTargetAtTime(notes.length > 1 ? notes[i] : hz, C.currentTime, .02)); if (end) setTimeout(() => C.close().catch(() => {}), 200); };
}

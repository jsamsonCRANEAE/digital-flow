// Current: from the battery through a fuse to the thing it feeds, and the switches in between. What hangs on which fuse comes from assets/fuses.json.
import { D, add, clamp, mix } from './kit.js';

const AMBER = '#ffd23a', COLD = '#7ad0ff';
// One fuse to try out in each box, and what it feeds
const TRY = { front: [19, 'low_l', 'Left low beam'], side: [9, 'horn', 'Horn'], dash: [28, 'stop', 'Brake lights'], ac: [39, 'ac', 'Clutch of the A/C'] };
const OF = { fuse_box: 'front', fuse_lid: 'front', fuses: 'front', fuse_box_2: 'side', fuse_lid_2: 'side', fuses_2: 'side', junction_dash: 'dash', fuses_3: 'dash', coin_box: 'dash', relay_holders: 'dash', relays_dash: 'dash', ac_fuse: 'ac' };
// A line between two points that hangs a little, so that nobody takes it for a drawn wire
const hang = (a, b, k = .12) => Array.from({ length: 9 }, (_, i) => { const u = i / 8, m = mix(a, b, u); return [m[0], m[1], m[2] - k * D(a, b) * 4 * u * (1 - u)]; });
const loads = (s, c) => s.F.circuits[c].parts.filter(i => s.lab.app.van.parts.has(i) && i !== s.id && !/_switch|^switch|^stalk|^dimmer$/.test(i));

// What each switch can do: [name, circuits it closes, what happens]
const DOES = {
  stalk_light: [['Off', [], 'Nothing is on.'], ['Parking lights', ['park', 'tail', 'plate'], 'Parking, tail and plate lights come on together. They share one fuse, number 29.'], ['Low beam', ['low_l', 'low_r'], 'Left and right have a fuse each, so one blown fuse leaves you the other lamp.'], ['High beam', ['high_l', 'high_r'], 'Push the stalk away. Again a fuse for each side.'], ['Turn signal', ['turn'], 'The flasher clicks. It has fuse number 36.']],
  stalk_wiper: [['Off', [], 'The wipers rest.'], ['Wipers', ['wipers'], 'Both wiper motors and both washers hang on one fuse, number 24. If everything is dead, look there first.'], ['Rear wiper', ['rear_wiper'], 'Twist the end of the stalk. The motor in the hatch runs.']],
  ignition_switch: [['Off', [], 'Only the clock, the alarm and the lights still get current.'], ['Turned on', ['gauges', 'wipers', 'radio', 'efi'], 'Behind the switch wake the fuses that hang on number 51 and number 11: gauges, wipers, radio, fuel injection.'], ['Start', ['efi', 'starter'], 'Now the starter gets its signal as well, and springs the key back when you let go.']],
  stop_switch: [['Foot off', [], 'The pedal holds the plunger in. The contacts are apart.'], ['Foot on the brake', ['stop'], 'The plunger comes out and the brake lights come on, key or no key. Their fuse is number 28.']],
  hazard_switch: [['Off', [], 'All four corners are dark.'], ['On', ['hazard'], 'All four corners blink together, even without the key. They have a fuse of their own, number 10.']],
  mirror_switch: [['Rest', [], 'Let go, and the motors stop.'], ['Tilt', ['mirror_move'], 'Two small motors in the mirror tilt the glass. They share fuse 38 with the lighter: a coin in the lighter can stop your mirrors.']],
  dimmer: [['Dark', [], 'The wheel all the way down.'], ['Bright', ['panel_light'], 'The lamps behind the gauges get the full current through fuse 35.']],
  switch_row: [['Rest', [], 'Nothing pressed.'], ['Quarter windows', ['quarter'], 'The rear quarter windows tilt open, where the van has power ones.'], ['Sliding door', ['slide'], 'The door runs by itself, where the van has power doors.'], ['Seat heater', ['seat_heat'], 'A wire in the cushion gets warm. Fuse number 1.']],
  window_switches: [['Rest', [], 'Let go, and the glass stops.'], ['Window', ['windows'], 'The motor in the door turns one way for up and the other way for down. The switch only swaps plus and minus.'], ['Locks', ['locks'], 'All locks move at once. Fuse number 34.']],
  window_switch_r: [['Rest', [], 'Let go, and the glass stops.'], ['Window', ['windows'], 'The passenger moves only the window on this side. The driver can switch this one off.'], ['Locks', ['locks'], 'All locks move at once. Fuse number 34.']],
  door_switch: [['Door shut', [], 'The door presses the button in. The contacts are apart.'], ['Door open', ['cabin', 'ajar'], 'The button comes out: the cabin light and the warning lamp in the dash come on.']],
  slide_switch: [['Door shut', [], 'The door presses the button in. The contacts are apart.'], ['Door open', ['cabin', 'ajar'], 'The button comes out: the cabin light and the warning lamp in the dash come on.']],
  slide_contact: [['Door open', [], 'The spring pins hang free. The lock in the door has no current now, and needs none.'], ['Door shut', ['locks'], 'Pins and pads meet. Now the lock in the sliding door can hear the switch in front.']],
  slide_pins: [['Door open', [], 'The pads are bare. The lock in the door has no current now, and needs none.'], ['Door shut', ['locks'], 'Pins and pads meet. Now the lock in the sliding door can hear the switch in front.']],
  flasher: [['Rest', [], 'No turn signal, no clicking.'], ['Turn signal', ['turn'], 'It opens and closes the circuit again and again. A bulb that is out makes it click faster.'], ['All four', ['hazard'], 'The hazard switch uses the same flasher, but another fuse, number 10. So the hazards can work when the turn signals do not.']],
  clock: [['Battery off', [], 'Without the battery it forgets the time.'], ['Always on', ['clock'], 'It gets current day and night, through fuse number 14.']],
  parking_switch: [['Brake off', [], 'The pedal pushes the plunger in.'], ['Brake on', ['gauges'], 'The plunger comes out and the red brake lamp lights up. If it stays on with the brake off, check the brake fluid too: it is the same lamp.']],
  outlets: [['Empty', [], 'Nothing plugged in.'], ['Phone charger', ['outlets'], 'The outlet has fuse number 32.'], ['Lighter pushed in', ['lighter'], 'The lighter has fuse number 38, together with the clock and the mirror switch.']],
  obd_plug: [['Empty', [], 'The computer keeps its codes to itself.'], ['Reader plugged in', ['efi'], 'The reader gets its current through fuse 31 and asks the engine computer. If a reader stays dark, look at that fuse first.']]
};
// What moves on the switch itself: [name of the piece, which body, how far]
const PRESS = { stop_switch: ['Plunger', [-.006, 0, 0]], parking_switch: ['Plunger', [.004, 0, 0]], hazard_switch: ['Button', [-.0011, 0, -.0017]], switch_row: ['Keys', [-.0020, 0, 0]], window_switches: ['Window keys', [0, 0, -.0016]], window_switch_r: ['Window key', [0, 0, -.0016]], outlets: ['Lighter', [-.005, 0, 0]] };

// What both mechanisms need to know before anything stands on the bench
function setup(s) {
  const { fuses, boxes } = s.F = s.lab.app.fuses.data;
  s.box = OF[s.id] ?? 'front'; s.case = boxes[s.box]; s.fuse = fuses.find(f => f.n === TRY[s.box][0]);
  s.key = s.id.replace(/^(door_switch|slide_switch|slide_contact|slide_pins)_[rl]$/, '$1');
  s.use = fuses.filter(f => f.only !== 'the towing package' && DOES[s.key]?.some(q => q[1].some(c => f.feeds.includes(c))));
}

export const POWER = [
  {
    for: [...Object.keys(OF), 'battery', 'battery_cables', 'battery_clamp', 'battery_support', 'battery_tray', 'starter_cable', 'harness_body', 'rear_box'], name: 'Power and fuses', setup,
    views: s => [{ name: 'Fuse', of: s => [...s.fuse.p, s.box === 'side' ? .075 : .055], for: Object.keys(OF), dir: s.box === 'dash' || s.box === 'ac' ? [1, .25, .3] : [-.45, -.4, 1] }], dir: s => s.box === 'dash' || s.box === 'ac' ? [.9, -.8, .5] : [-.8, -.9, .8],
    about: 'All current leaves the battery through thick cables and passes a fuse before it goes anywhere else. If a wire touches metal, the fuse melts and not the wire.',
    role: { battery_clamp: 'keeps the battery from jumping.', battery_tray: 'catches spilled acid.', battery_support: 'carries the tray.', starter_cable: 'has no fuse: the starter needs too much. That is why the battery comes off first.', fuse_box_2: 'holds the fuses that feed the other boxes.', junction_dash: 'hands the current out to the cabin.', coin_box: 'is the lid of the fuses in the cabin.', fuse_lid: 'keeps water off the fuses.', fuse_lid_2: 'keeps water off the fuses.', ac_fuse: 'stands alone, far left under the dash.', battery_cables: 'the minus cable leads all the current back.' },
    solid: s => ['battery', 'battery_cables', 'starter_cable', ...loads(s, TRY[s.box][1])], split: s => [s.case.fuses], glass: s => [s.case.part].filter(i => i !== s.case.fuses), ghost: s => [...(s.case.lid ? [s.case.lid] : []), 'battery_tray', 'battery_support', 'battery_clamp', 'starter', 'airbox'],
    inputs: s => [{ k: 'amp', type: 'range', name: `Current through fuse ${s.fuse.n}`, min: 0, max: s.fuse.amps * 2.5, v: s.fuse.amps * .5, auto: s.fuse.amps * .4, go: false, step: .5, say: v => `${v.toFixed(1)} A` }, { k: 'new', type: 'push', name: 'Put in a new fuse' }],
    changed(s, k) { if (k === 'new') { s.dead = 0; s.warm = 0; const m = s.fuse.amps; if (s.amp > m) s.amp = m * .5; const e = document.querySelector('#w-amp'); if (e) { e.value = s.amp; e.style.setProperty('--v', 100 * s.amp / (m * 2.5) + '%'); } const o = document.querySelector('output[for=w-amp]'); if (o) o.textContent = `${(+s.amp).toFixed(1)} A`; } },
    init(r, s, J) {
      s.warm = 0; s.dead = 0;
      const p = s.fuse.p, id = s.case.fuses, L = loads(s, TRY[s.box][1]), P = J.paths.battery_cables, plus = P[2][0];
      s.body = r.find(id, c => D(c, p) < .009);                                           // the fuse and its two feet
      s.L = L;
      s.f = [r.flow('plus', hang(plus, add(p, [0, 0, .004]), .05), { color: AMBER, size: .006, gap: .035 }), ...L.slice(0, 4).map((i, k) => r.flow('load' + k, hang(p, r.box(i).c), { color: AMBER, size: .006, gap: .045 })), r.flow('back', [...P[0]].reverse(), { color: COLD, size: .006, gap: .035 })];
    },
    step(s, dt) { if (s.dead) return false; const k = s.amp / s.fuse.amps; s.warm = clamp(s.warm + dt * (k > 1 ? (k * k - 1) * .9 : -.8)); if (s.warm >= 1) s.dead = 1; return s.amp > 0; },
    pose(r, s) {
      const on = !s.dead && s.amp > .2, out = s.box === 'dash' || s.box === 'ac' ? [.035, 0, 0] : [0, 0, .035];
      for (const b of s.body) { r.glow(b.grip, '#ff5a10', s.dead ? 0 : s.warm * 1.4); if (s.dead) b.grip.move(out); }
      for (const f of s.f) { f.on = on; f.speed = .05 + s.amp / s.fuse.amps * .22; }
      for (const i of s.L) r.glow(r.p(i), '#ffe2a0', on ? .5 : 0);
    },
    tell: s => s.dead ? `Blown. ${TRY[s.box][2]}: dead, everything else goes on. Find out why before you put in a new one, and never a stronger one.` : s.amp > s.fuse.amps * 1.5 ? 'Far too much: the strip melts in a moment.' : s.amp > s.fuse.amps ? 'A little too much: it warms up and gives way after a while.' : 'All is well: the strip stays cool.',
    meters: s => [['Fuse', `${s.fuse.n} ${s.fuse.name}, ${s.fuse.amps} A`], ['Feeds', TRY[s.box][2]]],
    note: 'Which fuse feeds what is from the 2003 owner’s manual. How fast it blows is simplified, and the glowing lines only show where the current goes, not where the wire lies: that waits for the wiring manual.'
  },
  {
    for: Object.keys(DOES), name: 'What it switches', setup, dir: s => /^(door|slide|window).*_r$/.test(s.id) ? [.5, -.9, .6] : [.8, .75, .6],
    views: [{ name: 'The switch', of: s => [...s.at, .07], for: Object.keys(DOES), dir: s => /^door_switch|^slide_pins/.test(s.id) ? [-1, -s.side * .6, .2] : /^slide/.test(s.id) ? [1, -s.side * .6, .2] : [1, .3, .55] }],
    about: 'A switch closes a gap in a wire. The current comes from the battery through a fuse to the switch and goes on to the thing you want to use.',
    split: s => [s.id], solid: s => ['battery', ...new Set(DOES[s.key].flatMap(q => q[1]).flatMap(c => c === 'starter' ? ['starter'] : loads(s, c)))],
    glass: s => [...new Set(s.use.map(f => s.F.boxes[f.box].fuses))].filter(i => i !== s.id), ghost: s => ['dash', 'steering_wheel', 'column', 'pedals', 'parking_pedal', ...(/^door_switch|^slide/.test(s.key) ? ['door_f_r', 'door_f_l', 'door_s_r', 'door_s_l'] : [])].filter(i => i !== s.id),
    inputs: s => [{ k: 'on', type: 'pick', name: 'Position', of: DOES[s.key].map((q, i) => [i, q[0]]), v: 1 }],
    init(r, s) {
      s.at = r.box(s.id).c;
      const bat = r.box('battery'), plus = [bat.c[0], bat.c[1] + .1, bat.hi[2]];
      s.ways = DOES[s.key].map(([, C], i) => C.flatMap(c => {
        const f = s.F.fuses.find(q => q.feeds.includes(c) && !q.only?.startsWith('the towing')) ?? s.F.fuses.find(q => q.n === 33), L = c === 'starter' ? ['starter'] : loads(s, c);
        return [r.flow(`a${i}${c}`, hang(plus, f.p, .05), { color: AMBER, size: .005, gap: .05 }), r.flow(`b${i}${c}`, hang(f.p, s.at), { color: AMBER, size: .005, gap: .045 }), ...L.slice(0, 5).map((l, k) => r.flow(`c${i}${c}${k}`, hang(s.at, r.box(l).c), { color: AMBER, size: .005, gap: .05 }))];
      }));
      s.hot = DOES[s.key].map(([, C]) => new Set(C.flatMap(c => c === 'starter' ? ['starter'] : loads(s, c))));
      s.every = new Set(s.hot.flatMap(q => [...q]));
    },
    pose(r, s) {
      const on = +s.on;
      s.ways.forEach((L, i) => { for (const f of L) { f.on = i === on; f.speed = .3; } });
      for (const i of s.every) r.glow(r.p(i), '#ffe2a0', s.hot[on].has(i) ? .6 : 0);
      const m = PRESS[s.key];
      if (m && on) { const L = r.find(s.id, () => true, m[0]); (s.key === 'switch_row' || s.key === 'window_switches' ? [L[Math.min(on - 1, L.length - 1)]] : s.key === 'window_switch_r' && on > 1 ? [] : L).forEach(b => b?.grip.move(m[1])); }
    },
    tell: s => DOES[s.key][+s.on][2],
    note: 'Which fuse feeds what is from the 2003 owner’s manual. Many of these switches only wake a relay, and the relay carries the real current: the Care tab shows where they sit. Where the wires lie waits for the wiring manual.'
  }
];

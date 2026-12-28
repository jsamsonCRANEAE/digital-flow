// Extracted unchanged from the user's 'Benchtop mill twin' page: machine parameters and cutting physics only.
// ======== params.js ========
const $params = (() => {
// Everything about the machine, the part, the cutter and the assumptions lives in this file.
// Units: mm, N, MPa (N/mm2), minutes unless a name says otherwise.

// ---- Structural geometry. Same names as GEOM in ../engineering/sizing.py ----
// designed = measured off the saved 3D design (version 1798270373-1b42); sheet = the first sizing sheet, kept for comparison; cheaper = the budget frame
const FRAMES = {
  designed: {
    label: '3D design: 6 x 6 in tube, 20 mm screws',
    bridge_b: 152.4, bridge_t: 9.5, col_b: 152.4, col_t: 9.5, span: 620, col_h: 330, tip_drop: 155,
    tip_out: 261, rail_out: 150, yaw: 150, x_rail_s: 120, x_block_s: 168, z_over: 230, z_block_s: 150, part_h: 128,
    y_rail_s: 300, screw_root: 16.9, z_root: 12.9, screw_L: 450, x_screw_L: 400, y_screw_L: 300, z_screw_L: 200,
  },
  sheet: {
    label: 'First sizing sheet: 6 x 6 in tube, 20 mm screws',
    bridge_b: 152.4, bridge_t: 9.5, col_b: 152.4, col_t: 9.5, span: 620, col_h: 330, tip_drop: 190,
    tip_out: 150, x_rail_s: 120, x_block_s: 170, z_over: 130, z_block_s: 130, part_h: 110,
    y_rail_s: 260, screw_root: 16.9, screw_L: 450,
  },
  // joint_scale: thin walls flex more round the bolts. The half is an assumption
  thin: {
    label: 'Loop pick: 6 x 6 in tube, 1/4 in wall', joint_scale: 0.5,
    bridge_b: 152.4, bridge_t: 6.35, col_b: 152.4, col_t: 6.35, span: 620, col_h: 330, tip_drop: 155,
    tip_out: 261, rail_out: 150, yaw: 150, x_rail_s: 120, x_block_s: 168, z_over: 230, z_block_s: 150, part_h: 128,
    y_rail_s: 300, screw_root: 16.9, z_root: 12.9, screw_L: 450, x_screw_L: 400, y_screw_L: 300, z_screw_L: 200,
  },
  cheaper: {
    label: 'Budget: 4 x 4 in tube, 16 mm screws',
    bridge_b: 101.6, bridge_t: 6.35, col_b: 101.6, col_t: 6.35, span: 620, col_h: 330, tip_drop: 190,
    tip_out: 150, x_rail_s: 80, x_block_s: 110, z_over: 130, z_block_s: 90, part_h: 110,
    y_rail_s: 260, screw_root: 12.9, screw_L: 450,
  },
};

// ---- The part: a flanged housing for a 6202 bearing (35 mm outside diameter, 11 mm wide) ----
// Origin: centre of the part, z = 0 on top of the boss, z negative into the metal.
const PART = {
  L: 120, W: 80, T: 20, corner: 8,
  bossD: 52, bossH: 6,
  boreD: 35, boreDepth: 11, thruD: 25,
  pocketX: 42, pocketL: 36, pocketW: 14, pocketDepth: 6,          // depth below the flange face
  holeX: 50, holeY: 30, holeD: 6.6, cboreD: 11, cboreDepth: 6.5,  // counterbored from the back
};
const STOCK = { L: 130, W: 88.9, above: 1, below: 7.6 };    // 3.5 x 1.125 in bar; the bottom 7.6 mm is held in the vise

// ---- The drawing: what the inspection checks. lo and hi are the tolerance limits about nominal ----
const DRAWING = [
  { id: 'len',    name: 'Overall length',        nom: PART.L,         lo: -0.05, hi: 0.05 },
  { id: 'wid',    name: 'Overall width',         nom: PART.W,         lo: -0.05, hi: 0.05 },
  { id: 'thk',    name: 'Thickness',             nom: PART.T,         lo: -0.05, hi: 0.05 },
  { id: 'boss',   name: 'Boss diameter',         nom: PART.bossD,     lo: -0.05, hi: 0.05 },
  { id: 'step',   name: 'Boss height',           nom: PART.bossH,     lo: -0.05, hi: 0.05 },
  { id: 'bore',   name: 'Bearing bore, H7 fit',  nom: PART.boreD,     lo: 0,     hi: 0.025 },
  { id: 'bored',  name: 'Bearing bore depth',    nom: PART.boreDepth, lo: -0.05, hi: 0.05 },
  { id: 'thru',   name: 'Through bore',          nom: PART.thruD,     lo: -0.10, hi: 0.10 },
  { id: 'pock',   name: 'Pocket width',          nom: PART.pocketW,   lo: -0.05, hi: 0.05 },
  { id: 'hole',   name: 'Hole spacing, long side', nom: 2 * PART.holeX, lo: -0.10, hi: 0.10 },
  { id: 'cbore',  name: 'Counterbore off hole centre', nom: 0,        lo: 0,     hi: 0.15, oneSided: true },
];

const MATERIALS = {
  alu:   { label: '6061 aluminium', kc: 'kc_alu', ke: 'ke_alu', pd: 'pd_alu', defaults: { D: 6, rpm: 18000, fz: 0.04, ap: 5, ae: 0.6 }, color: 0xd4d7d9 },
  steel: { label: '1018 steel',     kc: 'kc_st',  ke: 'ke_st', pd: 'pd_st',  defaults: { D: 6, rpm: 8000, fz: 0.025, ap: 4, ae: 0.4 }, color: 0xa6a8aa },
};

// ---- Every input that is not a dimension. tag: S = published listing or standard, G = design choice, A = assumption.
// lo..hi is the range the uncertainty runs draw from (uniform). mid is the value used for the single best estimate.
const INPUTS = {
  p_small:  { lo: 800, mid: 1000, hi: 1200, unit: 'W', tag: 'A', name: 'Steady shaft power, 1.5 kW spindle on 120 V', note: 'One vendor lists 14 A for such a drive. Needs its own 20 A circuit' },
  p_big:    { lo: 1500, mid: 1800, hi: 2200, unit: 'W', tag: 'A', name: 'Steady shaft power, 2.2 kW spindle on 240 V', note: 'Upgrade only' },
  k_block:  { lo: 100, mid: 180, hi: 230, unit: 'N/um',  tag: 'A', name: 'Stiffness of one rail block', note: 'Rail-maker table not yet checked' },
  joint:    { lo: 100, mid: 250, hi: 400, unit: 'N/um',  tag: 'A', name: 'Stiffness of all bolted joints together', note: 'Measure on the built frame' },
  k_spindle:{ lo: 30,  mid: 60,  hi: 90,  unit: 'N/um',  tag: 'A', name: 'Spindle nose stiffness', note: 'No maker figure for this class of spindle' },
  k_support:{ lo: 50,  mid: 80,  hi: 110, unit: 'N/um',  tag: 'A', name: 'Screw end-bearing stiffness', note: 'Push test on one axis settles it' },
  k_nut:    { lo: 90,  mid: 150, hi: 200, unit: 'N/um',  tag: 'A', name: 'Ball nut stiffness', note: '' },
  kc_alu:   { lo: 680, mid: 800, hi: 920, unit: 'N/mm2', tag: 'A', name: 'Cutting force per chip area, 6061', note: 'Same value as the sizing model' },
  kc_st:    { lo: 1700, mid: 2000, hi: 2300, unit: 'N/mm2', tag: 'A', name: 'Cutting force per chip area, 1018', note: 'Same value as the sizing model' },
  ke_alu:   { lo: 10,  mid: 18,  hi: 30,  unit: 'N/mm',  tag: 'A', name: 'Edge rubbing force, 6061', note: 'Added here. Rises as the cutter dulls' },
  ke_st:    { lo: 25,  mid: 40,  hi: 65,  unit: 'N/mm',  tag: 'A', name: 'Edge rubbing force, 1018', note: 'Added here. Rises as the cutter dulls' },
  kr:       { lo: 0.25, mid: 0.35, hi: 0.5, unit: '',    tag: 'A', name: 'Sideways force as a share of cutting force', note: '' },
  ka:       { lo: 0.15, mid: 0.25, hi: 0.35, unit: '',   tag: 'A', name: 'Lifting force as a share of cutting force', note: '' },
  m_frame:  { lo: 20,  mid: 30,  hi: 45,  unit: 'kg',    tag: 'A', name: 'Mass that moves in the main frame wobble', note: 'Tap test on the built frame' },
  z_filled: { lo: 0.02, mid: 0.03, hi: 0.05, unit: '',   tag: 'A', name: 'Frame damping ratio, tubes filled', note: 'Tap test on the built frame' },
  z_empty:  { lo: 0.006, mid: 0.01, hi: 0.015, unit: '', tag: 'A', name: 'Frame damping ratio, tubes empty', note: '' },
  f_spin:   { lo: 700, mid: 900, hi: 1200, unit: 'Hz',   tag: 'A', name: 'Spindle nose natural frequency', note: '' },
  z_spin:   { lo: 0.03, mid: 0.04, hi: 0.05, unit: '',   tag: 'A', name: 'Spindle damping ratio', note: '' },
  f_tool:   { lo: 0.45, mid: 0.6, hi: 0.75, unit: '',    tag: 'A', name: 'Cutter frequency, share of ideal clamped value', note: 'Collet is not a perfect clamp' },
  z_tool:   { lo: 0.017, mid: 0.023, hi: 0.035, unit: '', tag: 'A', name: 'Cutter damping ratio', note: 'Published tests on a carbide end mill gave 0.017 still and 0.027 cutting' },
  pd_alu:   { lo: 0.2, mid: 0.7, hi: 1.3, unit: '10^5 N/m', tag: 'A', name: 'Rubbing that calms chatter, 6061', note: 'No published 6061 figure found' },
  pd_st:    { lo: 0.4, mid: 1.0, hi: 1.8, unit: '10^5 N/m', tag: 'S', name: 'Rubbing that calms chatter, 1018', note: 'Published 1.3 to 1.8, measured on a much slower wobble than ours, so the range is widened down' },
  lead:     { lo: -0.05, mid: 0, hi: 0.05, unit: 'mm/300 mm', tag: 'S', name: 'Ball screw travel error, C7 grade limit', note: 'Before the screws are calibrated' },
  lead_cal: { lo: -0.015, mid: 0, hi: 0.015, unit: 'mm/300 mm', tag: 'A', name: 'Travel error left after calibrating', note: 'Against a gauge block' },
  backlash: { lo: 0.004, mid: 0.01, hi: 0.02, unit: 'mm', tag: 'A', name: 'Backlash left after compensation', note: 'Dial indicator test' },
  cutter_r: { lo: -0.006, mid: 0, hi: 0.006, unit: 'mm', tag: 'A', name: 'Error in the measured cutter radius', note: 'After one test cut, runout included' },
  probe:    { lo: -0.01, mid: 0, hi: 0.01, unit: 'mm',   tag: 'A', name: 'Error of one probe touch', note: '' },
  seat:     { lo: 0,   mid: 0.01, hi: 0.02, unit: 'mm',  tag: 'A', name: 'Gap under the flipped part in the vise', note: '' },
  grow:     { lo: 0,   mid: 0.01, hi: 0.02, unit: 'mm',  tag: 'A', name: 'Spindle growth as it warms up', note: '' },
  square:   { lo: -0.03, mid: 0, hi: 0.03, unit: 'mm/100 mm', tag: 'A', name: 'Bridge to table squareness', note: 'After setting with an indicator' },
};

// Rated torque = P / (2 pi baseHz). shaft names the assumed limit in INPUTS that the drive trips at.
const SPINDLES = {
  small: { label: '1.5 kW, 120 V', P: 1500, baseHz: 400, weakBelow: 6000, shaft: 'p_small', maxD: 6, nut: 19, collet: 'ER11' },   // S: rating; ER11 takes shanks to 7 mm
  big: { label: '2.2 kW, 240 V', P: 2200, baseHz: 400, weakBelow: 6000, shaft: 'p_big', maxD: 10, nut: 34, collet: 'ER20' },         // S: rating
};
const DRIVE = { lead: 5, eff: 0.9, torque: [[0, 3.0], [600, 1.6], [1000, 1.0]], rapid: 5000 };
const CARBIDE = { E: 600e3, rho: 14500e-9, breakMPa: 1500, core: 0.8 };     // A
const FLUTES = { alu: 3, steel: 4 };
const FINISH = { allow: 0.25, fzShare: 0.6, faceAllow: 0.3, helixPitch: { alu: 0.4, steel: 0.15 }, clear: 3 };   // G: planner's finishing cut
const DRILL = { rpm: { alu: 6000, steel: 3400 }, fr: { alu: 0.1, steel: 0.06 }, useBelow: 0.75, spareD: 5 };   // A
const GAUGE = 0.004;                                                        // A: error of a bore gauge set to a ring
const HAND = { material: 3, vise: 2, probe: 1.5, toolChange: 1.5, flip: 3, inspect: 6, gauge: 4 };   // A: minutes at a hobby bench

// ---- Machine shape for the 3D view, copied from the saved 3D design (version 1798270373-1b42). x right, y back, z up, z = 0 on the bench ----
const MACHINE = {
  tube: 152.4, wall: 9.5, bevel: 19,
  cross: { w: 101.6, L: 772, z0: 40, y: [-519.2, 150.8] }, feet: { x: 335, d: 60 },
  beam: { x: 157.6, y0: -605, y1: 228.6, z0: 141.6 },
  column: { x: 310, y: 152.4, z0: 141.6, z1: 669.8 },
  bridge: { L: 772, y: 0, z0: 517.4 },
  back: { W: 772, y0: 228.6, t: 6.35, z0: 300, z1: 670 },
  yRail: { x: 150, y0: -598, y1: 102, z: 297 }, yScrew: { z: 264.9, y0: -505, y1: 45 }, yMotor: { y0: 70, y1: 182 },
  table: { W: 406.4, D: 355.6, t: 25.4, z0: 327, blockX: 150, blockY: 130, pitch: 50, y: -261 },
  railPlate: { x0: -386, x1: 418, z0: 511, z1: 676, y0: -91.9, y1: -79.2 },
  xRail: { z: [533.6, 653.6], L: 700, y: -91.9, w: 23, h: 22, block: 84 }, xScrew: { y: -122, z: 593.6 }, xMotor: { x0: 418, x1: 530 },
  xPlate: { W: 254, z0: 478, z1: 935, y0: -151, y1: -131.9 },
  zRail: { x: 84, z0: 482, z1: 882, y: -157.3 }, zPlate: { W: 228.6, H: 240, z0: 482, y0: -206.4, y1: -187.3 },
  spindle: { d: 80, L: 210, y: -261.4, z0: 447, nose: 402, tip: 372 }, zMotor: { z0: 935, z1: 1075 },
  cabinet: { x: 203, y0: 238, y1: 390, z0: 230, z1: 738 },
  guard: { x: 411.6, y0: -647, y1: 143, z0: 141.6, z1: 860 },
  vise: { W: 100, top: 427, jaw: 26, L: 210 },
  paint: 0xdfe3e2, accent: 0x00857c,
};
const PART_Z = MACHINE.vise.top + PART.T + 1.5;     // height of the boss top when the bar sits in the vise

return { FRAMES, PART, STOCK, DRAWING, MATERIALS, INPUTS, SPINDLES, DRIVE, CARBIDE, FLUTES, FINISH, DRILL, GAUGE, HAND, MACHINE, PART_Z };
})();

// ======== physics.js ========
const $physics = (() => {
// Stiffness, force, power, chatter and size-error model. Stiffness is a line for line port of
// ../engineering/sizing.py; test/physics.test.mjs runs the Python and compares.
const { INPUTS, SPINDLES, DRIVE, CARBIDE, MATERIALS, FRAMES } = $params;

const E_ST = 205e3, G_ST = 79e3, PI = Math.PI;
const series = (...k) => 1 / k.reduce((s, x) => s + 1 / x, 0);
const tube = (b, t) => { const bi = b - 2 * t; return [(b ** 4 - bi ** 4) / 12, t * (b - t) ** 3]; };

function machine(g, kBlock, joint, kSpindle, kSupport, kNut) {
  const [Ib, Jb] = tube(g.bridge_b, g.bridge_t), [Ic] = tube(g.col_b, g.col_t);
  const L = g.span, H = g.col_h, h = g.tip_drop, As = PI / 4 * g.screw_root ** 2;
  // Optional fields (the 3D design fills them in; the sizing sheet lumps them): a length per screw, a thinner Z screw,
  // rail_out = tool axis to rail face, yaw = the same lever turning the X carriage when the tool is pushed sideways
  const kS = (len, root) => series(E_ST * (root ? PI / 4 * root ** 2 : As) / (len || g.screw_L), kSupport, kNut), kx4 = 4 * kBlock, out = g.rail_out || g.tip_out;
  const tilt = (arm, s) => 4 * kBlock * (s / 2) ** 2 / arm ** 2;
  const c = {
    Y: {
      'Bridge bending': L ** 3 / (192 * E_ST * Ib),
      'Bridge twist': h ** 2 * L / (4 * G_ST * Jb),
      'Columns': H ** 3 / (3 * E_ST * 2 * Ic),
      'Rail blocks': 1 / kx4 + 1 / tilt(h, g.x_rail_s) + 1 / kx4 + 1 / tilt(g.z_over, g.z_block_s),
      'Ball screw': 1 / kS(g.y_screw_L),
    },
    X: {
      'Columns': H ** 3 / (24 * E_ST * Ic),
      'Rail blocks': 1 / tilt(h, g.x_block_s) + 1 / kx4 + 1 / tilt(g.z_over, g.z_block_s) + 1 / kx4 + 1 / tilt(g.part_h, g.y_rail_s) + (g.yaw ? 1 / tilt(g.yaw, g.x_block_s) : 0),
      'Ball screw': 1 / kS(g.x_screw_L),
    },
    Z: {
      'Bridge bending': L ** 3 / (192 * E_ST * Ib),
      'Bridge twist': g.tip_out ** 2 * L / (4 * G_ST * Jb),
      'Rail blocks': 1 / kx4 + 1 / tilt(out, g.x_rail_s) + 1 / kx4,
      'Ball screw': 1 / kS(g.z_screw_L, g.z_root),
    },
  };
  for (const a in c) { c[a]['Bolted joints'] = joint; if (a !== 'Z') c[a]['Spindle bearings'] = 1 / kSpindle; }
  return c;
}
const sum = o => Object.values(o).reduce((s, x) => s + x, 0);
const toolK = (d, stick) => 3 * CARBIDE.E * (PI * (CARBIDE.core * d) ** 4 / 64) / stick ** 3;
const stickOut = (d, wall = 0) => Math.max(2.8 * d + 3, wall + 3);

// One full set of machine inputs, either the mid values or one random draw
function draw(rnd) {
  const v = {};
  for (const k in INPUTS) { const i = INPUTS[k]; v[k] = rnd ? i.lo + (i.hi - i.lo) * rnd() : i.mid; }
  return v;
}
function rng(seed) { return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// Tool-to-table compliance in mm/N, with the stiffness slider applied to the machine, not the cutter
function compliance(set, v) {
  const g = FRAMES[set.frame], c = machine(g, v.k_block * 1e3, 1 / (v.joint * (g.joint_scale || 1) * 1e3), v.k_spindle * 1e3, v.k_support * 1e3, v.k_nut * 1e3);
  const f = 1 / set.stiff, parts = {};
  for (const a in c) { parts[a] = {}; for (const n in c[a]) parts[a][n] = c[a][n] * f; }
  return { parts, X: sum(parts.X), Y: sum(parts.Y), Z: sum(parts.Z), spin: f / (v.k_spindle * 1e3) };
}

// ---- Milling forces: each flute cut into thin slices, climb milling, exit at the finished wall ----
// curve = +1/diameter for an outside arc, -1/diameter for an inside arc (bores wrap the cutter in more metal)
const effAe = (D, ae, curve) => Math.min(D, ae / Math.max(0.15, 1 + D * curve));
// Returns forces per unit of kc and of ke, so uncertainty runs can recombine them without re-simulating.
function forces(D, z, ap, ae, fz, helix = 38, NA = 180) {
  const R = D / 2, fst = PI - Math.acos(Math.max(-1, 1 - 2 * ae / D)), pitch = 2 * PI / z, nz = Math.max(4, Math.min(28, Math.ceil(ap / 0.6))), dz = ap / nz;
  const lag = Math.tan(helix * PI / 180) / R, o = [];
  // each entry: [T_c, T_e, Nwall_tc, Nwall_te, Nwall_rc, Nwall_re, Feed_tc, Feed_te, Feed_rc, Feed_re, areaOnly]
  for (let i = 0; i < NA; i++) {
    const s = new Float64Array(10);
    for (let k = 0; k < z; k++) for (let j = 0; j < nz; j++) {
      let p = (i / NA * pitch + k * pitch - lag * (j + 0.5) * dz) % (2 * PI); if (p < 0) p += 2 * PI;
      if (p <= fst || p >= PI) continue;
      const h = fz * Math.sin(p), sn = Math.sin(p), cs = Math.cos(p), a = h * dz;
      s[0] += a; s[1] += dz;
      // force on the cutter: -(t Ft + n Fr), with n = (sin, cos), t = (cos, -sin); wall side is y = -R at p = PI
      s[2] += a * sn; s[3] += dz * sn; s[4] -= a * cs; s[5] -= dz * cs;
      s[6] -= a * cs; s[7] -= dz * cs; s[8] -= a * sn; s[9] -= dz * sn;
    }
    o.push(s);
  }
  const mean = new Float64Array(10); for (const s of o) for (let q = 0; q < 10; q++) mean[q] += s[q] / NA;
  // Wall is generated by the slice that is at exit (p = PI) at each instant; collect the force at those instants
  const genPhase = [];
  for (let j = 0; j < nz; j++) { const a = (PI + lag * (j + 0.5) * dz) / pitch; genPhase.push(a - Math.floor(a)); }
  return { D, z, ap, ae, fz, fst, inst: o, mean, genPhase };
}
const wall = (s, kc, ke, kr) => kc * s[2] + ke * s[3] + kr * (kc * s[4] + ke * s[5]);     // + pushes the cutter off the wall
const feedF = (s, kc, ke, kr) => kc * s[6] + ke * s[7] + kr * (kc * s[8] + ke * s[9]);

function availTorque(spin, rpm) { const s = SPINDLES[spin]; return s.P / (2 * PI * s.baseHz) * Math.min(1, rpm / s.weakBelow); }
function thrust(feed) {
  const r = feed / DRIVE.lead, t = DRIVE.torque; let T = t.at(-1)[1];
  for (let i = 1; i < t.length; i++) if (r <= t[i][0]) { const u = (r - t[i - 1][0]) / (t[i][0] - t[i - 1][0]); T = t[i - 1][1] + u * (t[i][1] - t[i - 1][1]); break; }
  if (r > t.at(-1)[0]) T *= t.at(-1)[0] / r;
  return 2 * PI * DRIVE.eff * T / (DRIVE.lead / 1e3);
}

// ---- How the tool tip moves when shaken: three modes in series, whose static sum equals the stiffness above ----
const cx = { mul: (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]], add: (a, b) => [a[0] + b[0], a[1] + b[1]], sc: (a, s) => [a[0] * s, a[1] * s],
  inv: a => { const m = a[0] * a[0] + a[1] * a[1]; return [a[0] / m, -a[1] / m]; }, sqrt: a => { const m = Math.hypot(...a), r = Math.sqrt((m + a[0]) / 2), i = Math.sqrt(Math.max(0, (m - a[0]) / 2)); return [r, a[1] < 0 ? -i : i]; } };
function modes(set, v, D, stick) {
  const c = compliance(set, v), kt = toolK(D, stick), d = CARBIDE.core * D, A = PI * d * d / 4, I = PI * d ** 4 / 64;
  const ideal = 0.56 * Math.sqrt(CARBIDE.E * 1e3 * I / (CARBIDE.rho * A * stick ** 4));       // N/mm2 -> kg/(mm s2)
  const zf = set.filled ? v.z_filled : v.z_empty, fr = a => Math.sqrt(1 / (c[a] - c.spin) * 1e3 / v.m_frame) / (2 * PI);
  const m = a => [[c[a] - c.spin, fr(a), zf, 'frame'], [c.spin, v.f_spin, v.z_spin, 'spindle'], [1 / kt, ideal * v.f_tool, v.z_tool, 'cutter']];
  return { x: m('X'), y: m('Y') };
}
const frf = (ms, f) => ms.reduce((g, [c, fn, z]) => { const r = f / fn; return cx.add(g, cx.sc(cx.inv([1 - r * r, 2 * z * r]), c)); }, [0, 0]);
// ---- Size error of a finished wall, dynamics included ----
// The wall force repeats every tooth. Split it into harmonics, pass each through the machine's response, and read the
// cutter's position at the instants it generates the wall. Harmonic 0 is the steady push.
const NH = 24;
function wallHarmonics(F) {
  const N = F.inst.length, H = [];
  for (let h = 0; h <= NH; h++) {
    let gr = 0, gi = 0; for (const a of F.genPhase) { gr += Math.cos(2 * PI * h * a) / F.genPhase.length; gi += Math.sin(2 * PI * h * a) / F.genPhase.length; }
    const row = []; for (let q = 2; q < 10; q++) { let r = 0, i = 0; for (let n = 0; n < N; n++) { const w = F.inst[n][q], t = -2 * PI * h * n / N; r += w * Math.cos(t) / N; i += w * Math.sin(t) / N; } row.push([r * (h ? 2 : 1), i * (h ? 2 : 1)]); }
    H.push({ g: [gr, gi], c: row });
  }
  return H;
}
const dynGains = (ms, ft) => Array.from({ length: NH + 1 }, (_, h) => h ? frf(ms, h * ft) : [ms.reduce((s, m) => s + m[0], 0), 0]);
const wallErrFrom = (H, G, kc, ke, kr) => { let e = 0; for (let h = 0; h <= NH; h++) { const c = H[h].c, r = kc * (c[0][0] + kr * c[2][0]) + ke * (c[1][0] + kr * c[3][0]), i = kc * (c[0][1] + kr * c[2][1]) + ke * (c[1][1] + kr * c[3][1]); const p = cx.mul(cx.mul([r, i], G[h]), H[h].g); e += p[0]; } return e; };
function trace(H, G, kc, ke, kr, off, n = 90) {     // cutter position through one tooth period; off = 0 wall direction, 4 feed direction
  const o = new Float64Array(n); for (let h = 0; h <= NH; h++) { const c = H[h].c, r = kc * (c[off][0] + kr * c[off + 2][0]) + ke * (c[off + 1][0] + kr * c[off + 3][0]), i = kc * (c[off][1] + kr * c[off + 2][1]) + ke * (c[off + 1][1] + kr * c[off + 3][1]), p = cx.mul([r, i], G[h]); for (let k = 0; k < n; k++) { const t = 2 * PI * h * k / n; o[k] += p[0] * Math.cos(t) - p[1] * Math.sin(t); } }
  return o;
}

// ---- Chatter by stepping through time: the cutter re-cuts the waves its last tooth left. Slower than the formula
// above but it also catches the period-doubling kind that light cuts suffer, and it gives the size of the vibration.
function shake({ ms, z, D, ap, ae, fz, rpm, kc, kr, pd = 0, teeth = 200, res = 34 }) {
  const fmax = Math.max(...ms.x.map(m => m[1])), sp = Math.ceil(60 / (rpm * z) * fmax * res), dt = 60 / (rpm * z) / sp, fst = PI - Math.acos(Math.max(-1, 1 - 2 * ae / D)), N = sp * z;
  const mk = a => a.map(([c, f, zt]) => ({ w2c: (2 * PI * f) ** 2 * c, w2: (2 * PI * f) ** 2, d: 2 * zt * 2 * PI * f, q: 0, v: 0 })), X = mk(ms.x), Y = mk(ms.y), S = new Float64Array(N), sn = new Float64Array(N), cs = new Float64Array(N), on = new Uint8Array(N);
  for (let a = 0; a < N; a++) { const p = (a + 0.5) / N * 2 * PI; sn[a] = Math.sin(p); cs[a] = Math.cos(p); on[a] = p >= fst && p < PI ? 1 : 0; }
  const ex = Math.floor(N / 2) - 1, out = [], rub = pd * 1e5 * ap * 1e-3 / (PI * D * rpm / 60e3) * 1e-3; let x = 0, y = 0, vx = 0, vy = 0;
  for (let i = 0, n = teeth * sp; i < n; i++) {
    let Fx = 0, Fy = 0;
    for (let k = 0; k < z; k++) {
      const a = (i + k * sp) % N; if (!on[a]) continue; const s = sn[a], c = cs[a], u = x * s + y * c, h = fz * s + u - S[a];
      if (h > 0) { const Ft = kc * ap * h, Fp = rub * (vx * s + vy * c); Fx -= Ft * (c + kr * s) + Fp * s; Fy -= Ft * (kr * c - s) + Fp * c; S[a] = u; } else S[a] -= fz * s;
      if (a === ex) out.push(y);
    }
    x = y = vx = vy = 0;
    for (const m of X) { m.v = (m.v + dt * (m.w2c * Fx - m.w2 * m.q)) / (1 + dt * m.d); m.q += dt * m.v; x += m.q; vx += m.v; }
    for (const m of Y) { m.v = (m.v + dt * (m.w2c * Fy - m.w2 * m.q)) / (1 + dt * m.d); m.q += dt * m.v; y += m.q; vy += m.v; }
    if (!(Math.abs(y) < 5)) return 1;
  }
  const L = out.slice(-50); return (Math.max(...L) - Math.min(...L)) / 2;       // mm, tooth-to-tooth wobble of the wall
}
const SHAKY = 0.0015;
function limitByTime(o, steps = 8) { let lo = 0.05, hi = 45; for (let i = 0; i < steps; i++) { const m = Math.sqrt(lo * hi); shake({ ...o, ap: m }) > SHAKY ? hi = m : lo = m; } return Math.sqrt(lo * hi); }

// ---- One cutting operation at one set of inputs: what the gauges show ----
function cut(set, v, o) {
  const m = MATERIALS[set.mat], kc = v[m.kc], ke = v[m.ke], kr = v.kr, z = o.z, stick = o.stick, R = o.D / 2, feed = o.rpm * z * o.fz;
  const F = forces(o.D, z, o.ap, effAe(o.D, o.ae, o.curve || 0), o.fz), c = compliance(set, v), ms = modes(set, v, o.D, stick), ft = o.rpm * z / 60;
  let Tpk = 0, Fpk = 0; for (const s of F.inst) { Tpk = Math.max(Tpk, (kc * s[0] + ke * s[1]) * R / 1e3); Fpk = Math.max(Fpk, Math.hypot(wall(s, kc, ke, kr), feedF(s, kc, ke, kr))); }
  const T = (kc * F.mean[0] + ke * F.mean[1]) * R / 1e3, P = T * 2 * PI * o.rpm / 60, Fz = v.ka * (kc * F.mean[0] + ke * F.mean[1]) * 1, f0 = feedF(F.mean, kc, ke, kr);
  const H = wallHarmonics(F), GY = dynGains(ms.y, ft), GX = dynGains(ms.x, ft), ty = trace(H, GY, kc, ke, kr, 0), tx = trace(H, GX, kc, ke, kr, 4);
  let dpk = 0; for (let i = 0; i < ty.length; i++) dpk = Math.max(dpk, Math.hypot(tx[i], ty[i]));
  let e = 0, hi = -1e9, lo = 1e9; for (const a of F.genPhase) { const d = ty[Math.floor(a * ty.length) % ty.length]; e += d / F.genPhase.length; hi = Math.max(hi, d); lo = Math.min(lo, d); }
  return { feed, T, Tpk, Tav: availTorque(set.spin, o.rpm), P, Pav: v[SPINDLES[set.spin].shaft], Fpk, feedForce: Math.abs(f0), thrust: thrust(feed), dpk, Fz, lift: Fz * c.Z, wallErr: e, taper: hi - lo, bend: Fpk * (stick - o.ap / 2) / (PI * (CARBIDE.core * o.D) ** 3 / 32), mrr: o.ap * o.ae * feed / 1e3, F, H, ms, kc, ke, kr, pd: v[m.pd] };
}
function drillCut(set, v, o) {
  const m = MATERIALS[set.mat], T = v[m.kc] * o.fr * o.D ** 2 / 8 / 1e3, th = 0.6 * v[m.kc] * o.fr * o.D / 2, c = compliance(set, v);
  return { feed: o.rpm * o.fr, T, Tav: availTorque(set.spin, o.rpm), P: T * 2 * PI * o.rpm / 60, Pav: v[SPINDLES[set.spin].shaft], Fpk: th, feedForce: th, thrust: thrust(o.rpm * o.fr), dpk: th * c.Z, lift: th * c.Z, wallErr: 0, taper: 0, bend: 0, mrr: PI / 4 * o.D ** 2 * o.rpm * o.fr / 1e3 };
}

return { series, machine, sum, toolK, stickOut, draw, rng, compliance, effAe, forces, availTorque, thrust, cx, modes, frf, wallHarmonics, dynGains, wallErrFrom, shake, SHAKY, limitByTime, cut, drillCut };
})();


export const params = $params, physics = $physics;

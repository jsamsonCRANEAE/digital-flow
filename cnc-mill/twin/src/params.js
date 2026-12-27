// Everything about the machine, the part, the cutter and the assumptions lives in this file.
// Units: mm, N, MPa (N/mm2), minutes unless a name says otherwise.

// ---- Structural geometry. Same names as GEOM in ../engineering/sizing.py ----
// designed = measured off the saved 3D design (version 1798270373-1b42); sheet = the first sizing sheet, kept for comparison; cheaper = the budget frame
export const FRAMES = {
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
export const PART = {
  L: 120, W: 80, T: 20, corner: 8,
  bossD: 52, bossH: 6,
  boreD: 35, boreDepth: 11, thruD: 25,
  pocketX: 42, pocketL: 36, pocketW: 14, pocketDepth: 6,          // depth below the flange face
  holeX: 50, holeY: 30, holeD: 6.6, cboreD: 11, cboreDepth: 6.5,  // counterbored from the back
};
export const STOCK = { L: 130, W: 88.9, above: 1, below: 7.6 };    // 3.5 x 1.125 in bar; the bottom 7.6 mm is held in the vise

// ---- The drawing: what the inspection checks. lo and hi are the tolerance limits about nominal ----
export const DRAWING = [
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

export const MATERIALS = {
  alu:   { label: '6061 aluminium', kc: 'kc_alu', ke: 'ke_alu', pd: 'pd_alu', defaults: { D: 6, rpm: 18000, fz: 0.04, ap: 5, ae: 0.6 }, color: 0xd4d7d9 },
  steel: { label: '1018 steel',     kc: 'kc_st',  ke: 'ke_st', pd: 'pd_st',  defaults: { D: 6, rpm: 8000, fz: 0.025, ap: 4, ae: 0.4 }, color: 0xa6a8aa },
};

// ---- Every input that is not a dimension. tag: S = published listing or standard, G = design choice, A = assumption.
// lo..hi is the range the uncertainty runs draw from (uniform). mid is the value used for the single best estimate.
export const INPUTS = {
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
export const SPINDLES = {
  small: { label: '1.5 kW, 120 V', P: 1500, baseHz: 400, weakBelow: 6000, shaft: 'p_small', maxD: 6, nut: 19, collet: 'ER11' },   // S: rating; ER11 takes shanks to 7 mm
  big: { label: '2.2 kW, 240 V', P: 2200, baseHz: 400, weakBelow: 6000, shaft: 'p_big', maxD: 10, nut: 34, collet: 'ER20' },         // S: rating
};
export const DRIVE = { lead: 5, eff: 0.9, torque: [[0, 3.0], [600, 1.6], [1000, 1.0]], rapid: 5000 };
export const CARBIDE = { E: 600e3, rho: 14500e-9, breakMPa: 1500, core: 0.8 };     // A
export const FLUTES = { alu: 3, steel: 4 };
export const FINISH = { allow: 0.25, fzShare: 0.6, faceAllow: 0.3, helixPitch: { alu: 0.4, steel: 0.15 }, clear: 3 };   // G: planner's finishing cut
export const DRILL = { rpm: { alu: 6000, steel: 3400 }, fr: { alu: 0.1, steel: 0.06 }, useBelow: 0.75, spareD: 5 };   // A
export const GAUGE = 0.004;                                                        // A: error of a bore gauge set to a ring
export const HAND = { material: 3, vise: 2, probe: 1.5, toolChange: 1.5, flip: 3, inspect: 6, gauge: 4 };   // A: minutes at a hobby bench

// ---- Machine shape for the 3D view, copied from the saved 3D design (version 1798270373-1b42). x right, y back, z up, z = 0 on the bench ----
export const MACHINE = {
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
export const PART_Z = MACHINE.vise.top + PART.T + 1.5;     // height of the boss top when the bar sits in the vise

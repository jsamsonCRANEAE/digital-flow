import type { Provenance } from '../types';
/** Lab-floor data model. Metres, kilograms, minutes, degC. Plain JSON, like a panel project. */

export type Rot = 0 | 90 | 180 | 270;
export interface ChamberSpec {
  lo: number; hi: number;
  /** Usable workspace, m: width, depth, height. */
  vol: [number, number, number];
  /** Net heating available to the load and air, W. */
  heat: number;
  /** Live load the cooling holds at each air temperature, W: [degC, W], coldest first. */
  cool: [number, number][];
  /** Heat capacity of what follows the air at once (air, coil, thin liner), J/K. */
  ca: number;
  /** Walls and shelves that lag behind the air: heat capacity J/K, and conductance to the air W/K. */
  wall?: { c: number; g: number };
  /** How much more heat the compressor moves during a pull-down than the live load it can hold steadily. */
  pull?: number;
  /** Cooled by evaporating liquid nitrogen into the workspace instead of a compressor. */
  ln2?: boolean;
}
export interface ShakerSpec { sine: number; random: number; armKg: number; strokeMm: number; velMs?: number; maxKg?: number }
export interface Elec { v: number; ph: 1 | 3; a: number }
export interface LabPart {
  id: string; mfr: string; mpn: string; name: string; cat: string;
  /** The kind of station it serves as in a route, or empty for things units never stop at. */
  group: string;
  look: string;
  /** Width, depth, height, m. The front faces the viewer at rotation 0. */
  size: [number, number, number];
  kg: number;
  /** Service clearance the maker or the code asks for, m. */
  clear: { l: number; r: number; b: number; f: number };
  elec?: Elec;
  /** Hangs overhead: the clear height under it, m. People and carts pass below. */
  up?: number;
  /** Most it can lift, kg. */
  lift?: number;
  /** Most heat it puts into the room, W. */
  heatW: number;
  ch?: ChamberSpec; sh?: ShakerSpec;
  /** Mean hours of use between breakdowns, and hours to repair. Absent: never fails. */
  mtbf?: number; mttr?: number;
  prov: Provenance; src?: string; note?: string;
}
export interface LabDev {
  id: string; part: string; x: number; y: number; rot: Rot;
  /** Cannot be moved by the layout search. */
  pinned?: boolean;
  /** Overrides for the values in LabPart. */
  props: Partial<Pick<LabPart, 'group' | 'size' | 'kg' | 'elec' | 'heatW' | 'mtbf' | 'mttr' | 'name' | 'up' | 'lift'>>;
  /** Counted by the simulation but not standing on the floor: used for what-if runs. */
  ghost?: string;
  /** The kind of work done here, which sets the light it needs, and what a light meter really read, lux. */
  task?: string; meter?: number;
}
export interface ThermalProfile {
  lo: number; hi: number; dwell: number;
  /** Programmed ramp, degC/min. 0 means as fast as the chamber can. */
  ramp: number;
  cycles: number;
  /** What starts the dwell clock: the air sensor or a sensor on the product. */
  ref: 'air' | 'product';
  tol: number;
}
export interface VibeProfile { psd: [number, number][]; axes: number; perAxis: number; reconfig: number; fixtureKg: number }
export type Attend = 'full' | 'shift' | 'none';
export interface Step {
  id: string; name: string; group: string;
  kind: 'manual' | 'fixed' | 'thermal' | 'vibe';
  /** Most units in one run, and how long a part-full run waits for more, min. */
  load: number; wait: number;
  /** Per run and per unit at the start; per run at the end; when the previous run was something else. All min. */
  setup: number; handle: number; unload: number; change: number;
  /** Run time for manual and fixed steps, per run and per unit, min. */
  run: number; perUnit: number;
  /** Spread of the run time, as standard deviation over mean. */
  cv: number;
  /** Who has to be there while it runs. */
  attend: Attend;
  role: string;
  /** Share of units that pass, 0 to 1. */
  yield: number;
  /** Where a failed unit goes: a rework step's id, or empty for scrap. */
  fail?: string;
  /** Reached only by failed units. */
  rework?: boolean;
  thermal?: ThermalProfile; vibe?: VibeProfile;
}
export interface Product {
  id: string; name: string; color: string;
  /** Units a week, released in lots. */
  demand: number; lot: number;
  /** Spread of the gap between lots: 0 is a fixed drumbeat, 1 is random. */
  arrCv: number;
  kg: number; size: [number, number, number];
  /** Specific heat J/kgK, air-to-surface coefficient W/m2K, heat it makes when powered W. */
  cp: number; h: number; watts: number;
  /** Units moved in one trip. */
  carry: number;
  route: Step[];
}
/** One lamp. Its height is to the glowing face. Over a bench, x and y are from the middle of the bench as it faces you. */
export interface LampSpot { id: string; lamp: string; x: number; y: number; z: number; turn: number; dev?: string }
export interface LabLight {
  lamps: LampSpot[];
  /** Lamp files the user added, kept whole. */
  files: { id: string; text: string }[];
  /** Share of light each surface sends back. */
  ceil: number; wall: number; floor: number; kit: number;
  /** Share of the tested light still arriving after age and dirt. */
  keep: number;
}
export interface Door { wall: 'n' | 's' | 'e' | 'w'; at: number; w: number; h: number; exit: boolean }
export interface LabProject {
  kind: 'lab'; v: 1; name: string; desc: string;
  room: { w: number; d: number; h: number; doors: Door[]; kva: number; coolKw: number; fresh: number; floorKpa: number };
  shift: { start: number; hours: number; days: number };
  staff: { role: string; count: number }[];
  devs: LabDev[]; products: Product[];
  /** Walking speed with a cart, m/min. */
  walk: number;
  /** Minutes people stay past the shift to finish loading or unloading a machine. */
  stay: number;
  /** Who gets the next free person: the unit that has waited longest, a run that can go on alone, or the unit nearest the end. */
  rule: 'oldest' | 'alone' | 'finish';
  /** What the real lab does today, to check the model against. */
  actual: { week?: number; leadDays?: number };
  /** The user's own cost figures for each improvement. */
  costs: Record<string, number>;
  saved: { name: string; lab: LabProject }[];
  /** Absent in older files: a typical ceiling grid stands in. */
  light?: LabLight;
}

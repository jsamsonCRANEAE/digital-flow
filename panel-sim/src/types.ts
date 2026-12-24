/** Shared data model. Everything in a Project is plain JSON so it can be saved, diffed and reviewed. */

export type Zone = 'panel' | 'door' | 'field';
export type Dir = 'up' | 'down' | 'left' | 'right';

export interface TermDef {
  id: string;
  /** Position in mm from the part's centre, on its front face. */
  x: number; y: number; z: number;
  dir: Dir;
  /** Accepted conductor range, [largest AWG number i.e. thinnest, thickest]. */
  awg?: [number, number];
  maxWires?: number;
  /** The sizes the maker allows when two wires share the screw, thinnest first. Left out: the same as for one. */
  two?: [number, number];
  /** Safe to leave unwired. */
  opt?: boolean;
  /** Marked on the 3D part; falls back to id. */
  label?: string;
}

/** How a part's numbers were obtained. Shown in the UI for every part. */
export type Provenance = 'datasheet' | 'search' | 'typical' | 'site';

export interface PartDef {
  id: string;
  mfr: string;
  mpn: string;
  name: string;
  cat: string;
  /** Where it is normally bought. */
  vendor: string;
  model: string;
  mount: 'din' | 'panel' | 'door' | 'field' | 'slot';
  size: [number, number, number];
  terms: TermDef[];
  p: Record<string, any>;
  look: string;
  /** Upper operating ambient, degC. */
  tMax?: number;
  prov: Provenance;
  src?: string;
  /** Which numbers are class-typical rather than read from the source. */
  note?: string;
  /** What to order for one of these, as [part number, quantity]. Falls back to `mpn`. */
  buy?: [string, number][];
  /** Free air this part needs in mm: at each side, above, from any part that makes a lot of heat, and below where that differs from above. */
  gap?: [side: number, above: number, heat?: number, below?: number];
  /** Set when the maker or the shop no longer sells it. */
  retired?: { on: string; use?: string; src?: string };
}

export interface Dev {
  id: string;
  part: string;
  zone: Zone;
  x: number;
  y: number;
  parent?: string;
  slot?: number;
  desc?: string;
  props: Record<string, any>;
}

export interface Wire {
  id: string;
  a: string;
  b: string;
  awg: number;
  color: string;
  /** Run length in metres. Omitted: measured from the 3D route. */
  len?: number;
}

export interface ProcDef {
  id: string;
  name: string;
  kind: 'thermal' | 'pressure' | 'level';
  /** What it is read in, when that is not the usual unit of its kind. */
  unit?: string;
  p: Record<string, number>;
}

/** One machine: which kind, its figures in the units shown on screen, and which of the panel's parts it is joined to. */
export interface RigDef { id: string; name: string; kind: 'conveyor' | 'pump' | 'cylinder' | 'vessel' | 'block'; p: Record<string, number>; on: Record<string, string> }

/* ---- PLC ladder ---- */
export type LNode =
  | { k: 'ser' | 'par'; c: LNode[] }
  | { k: 'no' | 'nc' | 're' | 'fe'; t: string }
  | { k: 'cmp'; e: string };
export type LOut =
  | { k: 'out' | 'set' | 'rst'; t: string }
  | { k: 'ton' | 'tof'; t: string; ms: number }
  | { k: 'ctu'; t: string; n: number; rst?: string }
  | { k: 'math'; t: string; e: string }
  | { k: 'pid'; t: string; pv: string; sp: string; kp: number; ki: number; kd: number };
export interface Rung { note?: string; in: LNode; out: LOut[] }

/* ---- cRIO dataflow ---- */
export interface GNode { id: string; t: string; x: number; y: number; p: Record<string, any> }
export interface GWire { from: [string, number]; to: [string, number] }
export interface Diagram { name: string; target: 'RT' | 'FPGA'; ms: number; nodes: GNode[]; wires: GWire[] }

/* ---- Dry-run tests ---- */
export type Step =
  | { op: 'act'; dev: string; v: string | number | boolean }
  | { op: 'tag'; dev: string; tag: string; v: number | boolean }
  | { op: 'force'; dev: string; tag: string; v: number | boolean | null }
  | { op: 'fault'; target: string; mode: string }
  | { op: 'clear'; target: string }
  | { op: 'proc'; proc: string; v: number }
  | { op: 'mains'; on: boolean; scale?: number }
  | { op: 'wait'; s: number }
  | { op: 'until'; e: string; s: number; note?: string }
  | { op: 'check'; e: string; note?: string }
  | { op: 'hold'; e: string; s: number; note?: string };
export interface TestDef { id: string; name: string; why?: string; steps: Step[] }

export interface Safety {
  /** Bring the machine to its running state. */
  setup: Step[];
  /** The demand on the safety function, e.g. press the E-stop. */
  demand: Step[];
  /** Must be true within `within` seconds of the demand. */
  safe: string;
  within: number;
}

/** Corrections taken from readings on a real panel. They stand in for the standard figures. */
export interface Fit {
  /** Heat the box loses, W per m² per °C. */ k?: number;
  /** Real wire length over the length of the drawn route. */ wire?: number;
  /** The panel they were measured on. */ from: string;
}
/** What somebody read on the real panel, kept as typed because the number of digits says how finely it was read. */
export interface Measured {
  vals: Record<string, string>;
  /** How good each instrument is, and how big a gap is worth flagging. Missing ones use the starting figures. */
  acc?: Record<string, number>; flag?: Record<string, number>;
  by?: string; on?: string; meter?: string;
  /** The corrections in force when the readings were taken, set once these readings have been used to correct. Null means the standard figures. */
  base?: Fit | null;
  /** Marks the design the readings belong to. */
  of?: string;
}

export interface Project {
  v: 1;
  name: string;
  desc: string;
  /** `ducts` is set when the designer spaced the rails itself; otherwise ducts sit midway between rails. */
  enclosure: { part: string; rails: number[]; ducts?: number[] };
  supply: { vll: number; hz: number; isc: number; phases: 1 | 3 };
  ambient: number;
  devs: Dev[];
  wires: Wire[];
  procs: ProcDef[];
  /** Machines worked out by the Modelica engine, when it is loaded, in place of the simple models above. */
  rigs?: RigDef[];
  ladder: Record<string, Rung[]>;
  diagrams: Record<string, Diagram[]>;
  tests: TestDef[];
  safety?: Safety;
  /** How to bring it to its working state, for a panel with no hazard to define one. */
  run?: Step[];
  /** The brief this panel was designed from. */
  need?: import('./design/need').Need;
  fit?: Fit;
  measured?: Measured;
}

export type Severity = 'error' | 'warn' | 'info';
export interface SimEvent { t: number; sev: Severity; dev?: string; msg: string }
export interface Finding { code: string; sev: Severity; title: string; detail: string; fix: string; refs: string[]; basis?: string }

/** Turns what a game controller reports into named buttons and two sticks. No page code here, so all of it can be tested. */
export const KEYS = ['a', 'b', 'x', 'y', 'lb', 'rb', 'lt', 'rt', 'view', 'menu', 'ls', 'rs', 'up', 'down', 'left', 'right'] as const;
export type Key = (typeof KEYS)[number];
/** Where one input comes from: a button, an axis that travels between two values, or a hat that sits at one value while pressed. */
export type Src = { b: number } | { a: number; from: number; to: number } | { hat: number; at: number };
export type Axis = 'lx' | 'ly' | 'rx' | 'ry';
export interface Layout { keys: Partial<Record<Key, Src>>; axes: Partial<Record<Axis, { a: number; s: 1 | -1 }>> }
export interface Raw { id: string; mapping: string; index: number; connected: boolean; buttons: readonly { pressed: boolean; value: number }[]; axes: readonly number[] }

/** The order the W3C Gamepad specification gives for a "standard" controller. */
export const STANDARD: Layout = { keys: Object.fromEntries(KEYS.map((k, i) => [k, { b: i }])) as Record<Key, Src>, axes: { lx: { a: 0, s: 1 }, ly: { a: 1, s: 1 }, rx: { a: 2, s: 1 }, ry: { a: 3, s: 1 } } };
const cut = (v: number) => Math.max(0, Math.min(1, v));
export function value(g: Raw, s: Src | undefined): number {
  if (!s) return 0; if ('b' in s) { const b = g.buttons[s.b]; return b ? Math.max(cut(b.value), b.pressed && !b.value ? 1 : 0) : 0; }
  if ('hat' in s) { const v = g.axes[s.hat]; return v !== undefined && Math.abs(v - s.at) < 0.1 ? 1 : 0; }
  const v = g.axes[s.a]; return v === undefined ? 0 : cut((v - s.from) / (s.to - s.from));
}
export type XY = [number, number];
/** A resting stick is never quite at zero, so the middle is ignored, as a circle: a square one would pull slow diagonals to an axis. Past it, a gentle curve gives fine control. */
export function stick(x: number, y: number, dead = 0.16, curve = 1.8): XY { const m = Math.hypot(x, y); if (!(m > dead)) return [0, 0]; const k = Math.min(1, (m - dead) / (0.96 - dead)) ** curve / m; return [x * k, y * k]; }

export interface Now { v: Record<Key, number>; on: Record<Key, boolean>; /** Went down since the last look. */ hit: Set<Key>; up: Set<Key>; l: XY; r: XY; busy: boolean }
const REPEAT: Key[] = ['up', 'down', 'left', 'right'];
/** Remembers the last look, so a press is reported once, and a held D-pad repeats like a held key. */
export class Reader {
  private on = {} as Record<Key, boolean>; private next = {} as Partial<Record<Key, number>>;
  constructor(public layout: Layout = STANDARD, public dead = 0.16) {}
  /** What is held when a controller is first seen does not count as a press. */
  hush(g: Raw) { for (const k of KEYS) this.on[k] = value(g, this.layout.keys[k]) > 0.3; this.next = {}; }
  look(g: Raw, t: number): Now {
    const v = {} as Record<Key, number>, hit = new Set<Key>(), up = new Set<Key>(), ax = (k: Axis) => { const s = this.layout.axes[k]; return s ? (g.axes[s.a] ?? 0) * s.s : 0; };
    for (const k of KEYS) {
      v[k] = value(g, this.layout.keys[k]); const was = !!this.on[k], is = v[k] > (was ? 0.18 : 0.3); // two levels, so a finger resting on a trigger does not rattle
      if (is && !was) { hit.add(k); if (REPEAT.includes(k)) this.next[k] = t + 380; } else if (!is && was) { up.add(k); delete this.next[k]; } else if (is && this.next[k] !== undefined && t >= this.next[k]!) { hit.add(k); this.next[k] = t + 105; }
      this.on[k] = is;
    }
    const l = stick(ax('lx'), ax('ly'), this.dead), r = stick(ax('rx'), ax('ry'), this.dead);
    return { v, on: { ...this.on }, hit, up, l, r, busy: hit.size > 0 || KEYS.some(k => this.on[k]) || !!(l[0] || l[1] || r[0] || r[1]) };
  }
}

/* ------------------------------------------------------------------ what the buttons are called */
export type Make = 'xbox' | 'ps' | 'nin' | 'other';
export const makeOf = (id: string): Make => { const s = id.toLowerCase(); return /xbox|xinput|045e/.test(s) ? 'xbox' : /054c|dualsense|dualshock|playstation|^wireless controller/.test(s) ? 'ps' : /057e|nintendo|pro controller|joy-?con/.test(s) ? 'nin' : 'other'; };
const XB: Record<Key, string> = { a: 'A', b: 'B', x: 'X', y: 'Y', lb: 'LB', rb: 'RB', lt: 'LT', rt: 'RT', view: 'View', menu: 'Menu', ls: 'Left stick press', rs: 'Right stick press', up: 'Up', down: 'Down', left: 'Left', right: 'Right' };
/** Named by where they sit: the bottom button is A on an Xbox pad, a cross on a PlayStation one and B on a Nintendo one. */
export const NAMES: Record<Make, Record<Key, string>> = { xbox: XB, other: { ...XB, view: 'Select', menu: 'Start' }, ps: { ...XB, a: '✕', b: '○', x: '□', y: '△', lb: 'L1', rb: 'R1', lt: 'L2', rt: 'R2', view: 'Create', menu: 'Options' }, nin: { ...XB, a: 'B', b: 'A', x: 'Y', y: 'X', lb: 'L', rb: 'R', lt: 'ZL', rt: 'ZR', view: '−', menu: '+' } };
/** Swaps which of the bottom and right buttons says yes, for hands used to the other way round. */
export const swapped = (l: Layout): Layout => ({ ...l, keys: { ...l.keys, a: l.keys.b, b: l.keys.a } });

/* ------------------------------------------------------------------ a controller the browser does not know */
export type Ask = { k: Key; say: string } | { x: Axis; say: string };
export const ASKS: Ask[] = [
  { k: 'a', say: 'Press the bottom button of the four on the right' }, { k: 'b', say: 'Press the right one of those four' }, { k: 'x', say: 'Press the left one of those four' }, { k: 'y', say: 'Press the top one of those four' },
  { k: 'up', say: 'Press up on the D-pad' }, { k: 'down', say: 'Press down on the D-pad' }, { k: 'left', say: 'Press left on the D-pad' }, { k: 'right', say: 'Press right on the D-pad' },
  { k: 'lb', say: 'Press the left shoulder button' }, { k: 'rb', say: 'Press the right shoulder button' }, { k: 'lt', say: 'Pull the left trigger all the way' }, { k: 'rt', say: 'Pull the right trigger all the way' },
  { k: 'view', say: 'Press the small button left of centre' }, { k: 'menu', say: 'Press the small button right of centre' }, { x: 'lx', say: 'Push the left stick to the right' }, { x: 'ly', say: 'Pull the left stick down' }, { x: 'rx', say: 'Push the right stick to the right' }, { x: 'ry', say: 'Pull the right stick down' }, { k: 'ls', say: 'Press the left stick in' }, { k: 'rs', say: 'Press the right stick in' },
];
/** Asks for each input in turn and writes down what moved. Pressing the first button again skips one the controller lacks. */
export class Teach {
  i = 0; readonly out: Layout = { keys: {}, axes: {} }; private rest: number[] | null = null; private since = 0; private hot = ''; private wait = true;
  get ask(): Ask | null { return ASKS[this.i] ?? null; }
  skip() { if (this.ask) { this.i++; this.wait = true; this.hot = ''; } }
  /** Give it every frame. True once all are answered. */
  feed(g: Raw, t: number): boolean {
    this.rest ??= [...g.axes]; const q = this.ask; if (!q) return true; const b = g.buttons.findIndex(x => x.pressed || x.value > 0.6), R = this.rest;
    let a = -1, far = 0.55; g.axes.forEach((v, i) => { const d = Math.abs(v - (R[i] ?? 0)); if (d > far) { far = d; a = i; } });
    const key = b >= 0 ? `b${b}` : a >= 0 ? `a${a}${Math.abs(R[a]) > 1.05 ? g.axes[a].toFixed(1) : Math.sign(g.axes[a] - R[a])}` : ''; if (this.wait) { if (!key) this.wait = false; return false; } // wait for the last one to be let go
    if (!key || key !== this.hot) { this.hot = key; this.since = t; return false; } if (t - this.since < 90) return false;
    const first = this.out.keys.a, again = this.i > 0 && first && 'b' in first && b === first.b;
    if (!again) { if ('x' in q) { if (b >= 0 || Math.abs(R[a]) > 0.5) return false; this.out.axes[q.x] = { a, s: g.axes[a] > R[a] ? 1 : -1 }; } else this.out.keys[q.k] = b >= 0 ? { b } : Math.abs(R[a]) > 1.05 ? { hat: a, at: g.axes[a] } : { a, from: R[a], to: Math.abs(g.axes[a]) > 0.9 ? Math.sign(g.axes[a]) : g.axes[a] }; }
    this.skip(); return !this.ask;
  }
}

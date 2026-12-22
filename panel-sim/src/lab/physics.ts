import type { ChamberSpec, Product, ShakerSpec, ThermalProfile, VibeProfile } from './types';

/* ------------------------------------------------------------------ chamber */
export const LN2 = { hfg: 199e3, cp: 1040, tb: -195.8, rho: 807, expand: 696 };
/** Boiled in the supply line before it does any work. A typical allowance, not a rating. */
export const LN2_LOSS = 0.3;
const lerp = (t: [number, number][], x: number) => { if (x <= t[0][0]) return t[0][1]; for (let i = 1; i < t.length; i++) if (x <= t[i][0]) { const [a, u] = t[i - 1], [b, v] = t[i]; return u + ((x - a) / (b - a)) * (v - u); } return t[t.length - 1][1]; };
export const coolAt = (c: ChamberSpec, t: number) => lerp(c.cool, t);
export const area = ([w, d, h]: [number, number, number]) => 2 * (w * d + w * h + d * h);
export type Thermal = Pick<Product, 'kg' | 'size' | 'cp' | 'h' | 'watts'>;

/** How many units fit in a workspace with air gaps all round, one level per shelf. */
export function fits(vol: [number, number, number], s: [number, number, number], gap = 0.05) {
  const level = (w: number, d: number) => Math.floor((vol[0] - gap) / (w + gap)) * Math.floor((vol[1] - gap) / (d + gap));
  return Math.max(level(s[0], s[1]), level(s[1], s[0])) * Math.max(0, Math.floor(vol[2] / (s[2] + gap)));
}

export interface ProfileRun {
  /** Whole profile and one repeating cycle, min. */
  min: number; cycle: number;
  /** Split of one cycle: moving to temperature, and at temperature. */
  toTemp: number; dwell: number;
  /** Best sustained ramp of the air between 20 % and 80 % of the swing, degC/min. */
  up: number; down: number;
  /** False when the chamber can never get there with this load. */
  reaches: boolean;
  /** How far a powered product sits above the air once settled, degC. */
  rise: number;
  ln2Kg: number; coolKwh: number;
  /** First two cycles: minute, setpoint, air, product. */
  trace: [number, number, number, number][];
}
const memo = new Map<string, ProfileRun>();
/**
 * Air and product as two lumped masses, joined by surface convection. The controller follows the
 * programmed ramp until the chamber runs out of heating or cooling, which is what a loaded chamber does.
 */
export function runProfile(c: ChamberSpec, p: ThermalProfile, u: Thermal, n: number, start = 23): ProfileRun {
  const key = JSON.stringify([c, p, u.kg, u.size, u.cp, u.h, u.watts, n, start]), old = memo.get(key); if (old) return old;
  const g = n * u.h * area(u.size), cp = Math.max(1e-6, n * u.kg * u.cp), q = n * u.watts, rise = g ? q / g : 0;
  const wg = c.wall?.g ?? 0, wc = c.wall?.c ?? 1, dt = Math.max(0.1, Math.min(2, (0.15 * c.ca) / Math.max(g + wg, 1e-6), g ? (0.15 * cp) / g : 2));
  let ta = start, tp = start, tw = start, set = start, t = 0, ln2 = 0, ec = 0, stuck = false; const trace: ProfileRun['trace'] = [], rate = { up: 0, down: 0 }; let nextLog = 0;
  const legs: { to: number; move: number; hold: number }[] = [];
  const leg = (to: number) => {
    const t0 = t, a0 = ta, dir = Math.sign(to - ta) || 1; let held = 0, moved = 0, m0 = NaN, m1 = NaN;
    while (held < p.dwell * 60) {
      if (p.ramp > 0) set = dir > 0 ? Math.min(to, set + (p.ramp / 60) * dt) : Math.max(to, set - (p.ramp / 60) * dt); else set = to;
      const x = g * (ta - tp), y = wg * (ta - tw), want = (c.ca * (set - ta)) / Math.max(dt, 8) + x + y, w = Math.max(-coolAt(c, ta) * (held ? 1 : c.pull ?? 1), Math.min(c.heat, want));
      ta += ((w - x - y) * dt) / c.ca; tw += (y * dt) / wc; tp += ((x + q) * dt) / cp; t += dt;
      if (w < 0) { ec -= w * dt; if (c.ln2) ln2 += ((-w * dt) / (LN2.hfg + LN2.cp * (ta - LN2.tb))) * (1 + LN2_LOSS); }
      const f = (ta - a0) / (to - a0 || 1); if (f > 0.2 && m0 !== m0) m0 = t; if (f > 0.8 && m1 !== m1) m1 = t;
      const there = Math.abs(ta - to) <= Math.max(1, p.tol) && (p.ref === 'air' || Math.abs(tp - to - rise) <= p.tol);
      if (there || held) held += dt; else moved = t - t0;
      if (t >= nextLog && legs.length < 5) { trace.push([t / 60, set, ta, tp]); nextLog = t + 20; }
      if (!held && t - t0 > 12 * 3600) { stuck = true; break; }
    }
    const r = (0.6 * Math.abs(to - a0) * 60) / (m1 - m0); if (r === r) rate[dir > 0 ? 'up' : 'down'] = r;
    legs.push({ to, move: moved, hold: t - t0 - moved });
  };
  // Three cycles are enough for the pattern to repeat; the rest are copies of the last.
  const real = Math.min(3, p.cycles), marks = [0]; let l0 = 0, e0 = 0; for (let k = 0; k < real && !stuck; k++) { if (k === real - 1) { l0 = ln2; e0 = ec; } leg(p.lo); if (!stuck) leg(p.hi); marks.push(t); }
  const cyc = marks[marks.length - 1] - marks[marks.length - 2], extra = Math.max(0, p.cycles - real), last = legs.slice(-2), ln2C = ln2, ecC = ec;
  // Back to room temperature so the door can be opened without frost or burns.
  if (!stuck) { const keep = p.dwell, r = p.ref; p = { ...p, dwell: 1 / 60, ref: 'air' }; leg(start); legs.pop(); p = { ...p, dwell: keep, ref: r }; }
  const out: ProfileRun = { min: (t + extra * cyc) / 60, cycle: cyc / 60, toTemp: last.reduce((s, l) => s + l.move, 0) / 60, dwell: last.reduce((s, l) => s + l.hold, 0) / 60, ...rate, reaches: !stuck && p.lo >= c.lo && p.hi <= c.hi && q <= coolAt(c, p.lo), rise, ln2Kg: ln2C + extra * (ln2C - l0), coolKwh: (ecC + extra * (ecC - e0)) / 3.6e6, trace };
  if (memo.size > 600) memo.clear(); memo.set(key, out); return out;
}

/* ---------------------------------------------------------------- vibration */
export const G = 9.80665, LBF = 4.4482216;
/** Integral of a.f^m between two frequencies, for one straight line on log-log paper. */
const seg = ([f1, a1]: [number, number], [f2, a2]: [number, number], k: number) => { const m = Math.log(a2 / a1) / Math.log(f2 / f1), e = m + k + 1, c = a1 / f1 ** m; return Math.abs(e) < 1e-9 ? c * Math.log(f2 / f1) : (c * (f2 ** e - f1 ** e)) / e; };
const sum = (p: [number, number][], k: number) => p.slice(1).reduce((s, b, i) => s + seg(p[i], b, k), 0);
/** Overall level, g rms, of a random profile given as [Hz, g2/Hz] breakpoints. */
export const grms = (p: [number, number][]) => Math.sqrt(sum(p, 0));
/** Peak-to-peak table travel for 3-sigma peaks, mm. */
export const travel = (p: [number, number][]) => 6 * Math.sqrt(sum(p, -4)) * (G / (2 * Math.PI) ** 2) * 1000;
/** 3-sigma peak table speed, m/s. */
export const speed = (p: [number, number][]) => 3 * Math.sqrt(sum(p, -2)) * (G / (2 * Math.PI));
export interface VibeRun { g: number; force: number; use: number; travel: number; travelUse: number; speed: number; kg: number; min: number; ok: boolean }
export function runVibe(s: ShakerSpec, v: VibeProfile, unitKg: number, n: number): VibeRun {
  const g = grms(v.psd), kg = s.armKg + v.fixtureKg + unitKg * n, force = kg * g * G, use = force / s.random, tr = travel(v.psd), sp = speed(v.psd);
  return { g, force, use, travel: tr, travelUse: tr / s.strokeMm, speed: sp, kg, min: v.axes * v.perAxis + (v.axes - 1) * v.reconfig, ok: use <= 1 && tr <= s.strokeMm && (!s.velMs || sp <= s.velMs) && (!s.maxKg || v.fixtureKg + unitKg * n <= s.maxKg) };
}
/** The 6.06 g rms screening shape: 0.04 g2/Hz from 80 to 350 Hz with 3 dB/octave slopes. */
export const SCREEN: [number, number][] = [[20, 0.01], [80, 0.04], [350, 0.04], [2000, 0.007]];

/* ----------------------------------------------------------------- nitrogen */
/** Oxygen a well-mixed room settles at when nitrogen gas (m3/h) boils into fresh air (m3/h), %. */
export const o2Steady = (freshM3h: number, n2M3h: number) => (20.9 * freshM3h) / Math.max(1e-9, freshM3h + n2M3h);
/** Oxygen left if this many litres of liquid boil into a closed room, %. */
export const o2Spill = (roomM3: number, litres: number) => 20.9 * Math.max(0, 1 - (litres * LN2.expand) / 1000 / roomM3);
/** Gas at room conditions from a mass of liquid, m3. */
export const n2Gas = (kg: number) => (kg / LN2.rho) * LN2.expand;

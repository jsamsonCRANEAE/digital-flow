import type { PartDef, Project } from '../types';

export interface Curves { t: number[]; y: Record<string, number[]> }
export type WaveKind = 'ssr' | 'coil' | 'inrush' | 'motor';
type Fig = [key: string, label: string, unit: string, def: number, min: number, max: number];
export interface Lane { key: string; label: string; unit: string }
export interface Tell { label: string; value: string; note?: string }
interface Spec {
  name: string; model: string; blurb: string; figs: Fig[]; pick?: { key: string; label: string; opts: [number, string][] }; lanes: Lane[]; /** Worked out too, for the figures under the picture. */ extra?: string[]; typical: string;
  /** The library's own names, SI units, how long to run, and the spacing of the points. */
  run(f: Record<string, number>): { params: Record<string, number | boolean>; tEnd: number; dt: number };
  tell(c: Curves, f: Record<string, number>): Tell[];
}
/** Average over time. The solver puts extra points at every switching instant, so points must be weighted by the time they stand for. */
export const mean = (c: Curves, y: number[], a: number, b: number) => { let s = 0, T = 0; for (let i = 1; i < c.t.length; i++) if (c.t[i - 1] >= a - 1e-12 && c.t[i] <= b + 1e-12) { const h = c.t[i] - c.t[i - 1]; s += ((y[i] + y[i - 1]) / 2) * h; T += h; } return T ? s / T : 0; };
export const rms = (c: Curves, k: string, a: number, b: number) => Math.sqrt(mean(c, c.y[k].map(v => v * v), a, b));
const peak = (v: number[]) => v.reduce((m, x) => Math.max(m, Math.abs(x)), 0);
const n = (v: number, d = 1) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const HZ = 60;

export const WAVES: Record<WaveKind, Spec> = {
  ssr: {
    name: 'Solid state relay', model: 'SsrWave', blurb: 'A heater switched by an AC solid state relay, half cycle by half cycle.',
    figs: [['V', 'Supply', 'V AC', 120, 24, 600], ['W', 'Heater', 'W', 500, 10, 20000], ['on', 'Told to turn on at', 'ms', 20, 0, 60], ['off', 'Told to turn off at', 'ms', 72, 20, 95], ['Cs', 'Snubber', 'nF', 10, 1, 470]],
    pick: { key: 'zero', label: 'Turns on', opts: [[1, 'at the next zero crossing'], [0, 'at once']] },
    lanes: [{ key: 'load', label: 'Voltage at the heater', unit: 'V' }, { key: 'v', label: 'Voltage across the relay', unit: 'V' }, { key: 'i', label: 'Current', unit: 'A' }], extra: ['made'],
    run: f => ({ params: { V: f.V, f: HZ, R: (f.V * f.V) / f.W, tOn: f.on / 1000, tOff: Math.max(f.off, f.on + 1) / 1000, zero: f.zero > 0, Cs: f.Cs * 1e-9 }, tEnd: 0.1, dt: 5e-5 }),
    tell(c, f) {
      const a = c.y.made.findIndex(x => x > 0.5), b = c.y.made.findLastIndex(x => x > 0.5), off = Math.max(f.off, f.on + 1);
      if (a < 0) return [{ label: 'The relay', value: 'never turned on' }];
      const T0 = c.t[a], T1 = c.t[b], cyc = Math.floor((T1 - T0) * HZ) / HZ, heat = mean(c, c.y.v.map((v, i) => v * c.y.i[i]), T0, T0 + cyc), cut = Math.min(f.on / 1000, T0), leak = cut > 0.0085 ? rms(c, 'i', Math.max(0.001, cut - 1 / HZ), cut) * 1000 : NaN;
      return [{ label: 'Waits before it turns on', value: `${n(Math.max(0, T0 * 1000 - f.on))} ms`, note: 'At most half a cycle, 8.3 ms.' }, { label: 'Carries on after it is told to stop', value: `${n(Math.max(0, T1 * 1000 - off))} ms`, note: 'It only lets go when the current crosses zero.' },
        ...(cyc > 0 ? [{ label: 'Heat in the relay while on', value: `${n(heat)} W`, note: 'This is what the heat sink has to carry away.' }] : []), ...(leak === leak ? [{ label: 'Leaks while off', value: `${n(leak, 2)} mA`, note: 'Through the snubber. A solid state relay never isolates, even when it is off.' }] : [])];
    },
    typical: 'The 1.0 V drop and 0.02 ohm of the switch, and the snubber, are usual values.',
  },
  coil: {
    name: 'Coil let go', model: 'CoilWave', blurb: 'What a relay, contactor or valve coil does to the contact that switches it off.',
    figs: [['V', 'Supply', 'V DC', 24, 5, 250], ['W', 'Coil', 'W', 7, 0.2, 60], ['tau', 'Coil time constant', 'ms', 30, 1, 200], ['hold', 'Lets go below', '% of its current', 12, 5, 80]],
    pick: { key: 'guard', label: 'Protection', opts: [[0, 'none, a bare contact'], [1, 'a diode across the coil'], [2, 'a 43 V clamp']] },
    lanes: [{ key: 'contact', label: 'Voltage across the open contact', unit: 'V' }, { key: 'i', label: 'Coil current', unit: 'A' }],
    run(f) { const R = (f.V * f.V) / f.W, tau = f.tau / 1000, tOff = 0.01, tail = f.guard === 1 ? tau * Math.log(100 / f.hold) * 1.8 : Math.max(0.004, tau * 1.2); return { params: { V: f.V, R, L: R * tau, tOff: Math.max(tOff, 6 * tau), clamp: f.guard === 2 ? 43 : f.guard === 1 ? 1e6 : 330, diode: f.guard === 1 ? 1 : 0, hold: f.hold / 100 }, tEnd: Math.max(tOff, 6 * tau) + tail, dt: 2e-5 }; },
    tell(c, f) {
      const tOff = Math.max(0.01, (6 * f.tau) / 1000), I = f.W / f.V, k = c.t.findIndex((t, i) => t > tOff && c.y.i[i] < (f.hold / 100) * I), pk = peak(c.y.contact);
      return [{ label: 'Most volts across the contact', value: `${n(pk, 0)} V`, note: f.guard === 0 ? 'It would go higher, but at about 330 V the air breaks down and the contact arcs.' : f.guard === 1 ? 'The diode holds it just above the supply.' : 'The clamp holds it here.' },
        { label: 'Current falls below its holding level after', value: k < 0 ? 'longer than shown' : `${n((c.t[k] - tOff) * 1000)} ms`, note: f.guard === 1 ? 'A diode is kind to the contact and slow to let go. In a stop circuit that time counts.' : 'Add the time the moving parts take.' }, { label: 'Energy in the coil', value: `${n(0.5 * ((f.V * f.V) / f.W) * (f.tau / 1000) * I * I * 1000)} mJ`, note: 'All of it has to go somewhere each time.' }];
    },
    typical: 'Time constants are usual values: makers seldom print them. The 330 V is about the least voltage at which any air gap breaks down.',
  },
  inrush: {
    name: 'Supply inrush', model: 'InrushWave', blurb: 'The first gulp of a DC power supply, as its empty capacitor charges.',
    figs: [['V', 'Supply', 'V AC', 120, 90, 264], ['C', 'Input capacitor', 'µF', 200, 1, 4000], ['Rn', 'Inrush limiter, cold', 'ohm', 5, 0, 50], ['Rl', 'Wiring and mains', 'ohm', 0.3, 0.02, 5], ['P', 'Load', 'W', 60, 0, 1000], ['deg', 'Switched on at', '° of the cycle', 90, 0, 180]],
    lanes: [{ key: 'i', label: 'Current from the mains', unit: 'A' }, { key: 'vc', label: 'Capacitor', unit: 'V' }], extra: ['q'],
    run: f => ({ params: { V: f.V, f: HZ, phase: (f.deg * Math.PI) / 180, Rl: f.Rl, Rn: Math.max(0.01, f.Rn), C: f.C * 1e-6, P: f.P }, tEnd: 0.1, dt: 5e-5 }),
    tell(c) {
      const pk = peak(c.y.i), first = c.y.q[c.t.findIndex(t => t >= 1 / HZ)] ?? 0, late = rms(c, 'i', 0.1 - 2 / HZ, 0.1);
      return [{ label: 'Highest current', value: `${n(pk)} A`, note: 'A breaker\'s instant trip looks at this. Compare it with the curve on its sheet.' }, { label: 'Let-through in the first cycle', value: `${n(first, 2)} A²s`, note: 'A fuse melts on this. Its sheet gives the A²s it can take.' }, { label: 'Settles to', value: `${n(late, 2)} A`, note: `${n(pk / (late || 1), 0)} times less than the first peak. The peaks stay sharp: that is what a poor power factor looks like.` }];
    },
    typical: 'Makers print the inrush current, not the capacitor or limiter. These are usual values for a small supply.',
  },
  motor: {
    name: 'Motor start', model: 'MotorWave', blurb: 'A three-phase motor switched straight on, with every phase and the offset in the first cycles.',
    figs: [['V', 'Line voltage', 'V AC', 208, 100, 600], ['hp', 'Power', 'hp', 1, 0.1, 50], ['fla', 'Full load', 'A', 3.54, 0.2, 100], ['lra', 'Locked rotor', 'times full load', 7.9, 3, 12], ['J', 'Rotor and load', 'kg·m²', 0.01, 0.0005, 5], ['load', 'Load at full speed', '%', 60, 0, 150], ['deg', 'Switched on at', '° of phase A', 0, 0, 360]],
    lanes: [{ key: 'ia', label: 'Phase A', unit: 'A' }, { key: 'ib', label: 'Phase B', unit: 'A' }, { key: 'ic', label: 'Phase C', unit: 'A' }, { key: 'te', label: 'Torque', unit: 'N·m' }, { key: 'rpm', label: 'Speed', unit: 'rpm' }],
    run(f) { const w = 2 * Math.PI * HZ, z = f.V / Math.sqrt(3) / (f.lra * f.fla), T = (f.hp * 746) / 184; return { params: { V: f.V, f: HZ, phase: (f.deg * Math.PI) / 180, poles: 4, Rs: 0.25 * z, Rr: 0.25 * z, Lls: (0.45 * z) / w, Llr: (0.45 * z) / w, Lm: (2 * (f.V / Math.sqrt(3) / f.fla)) / w, J: f.J, TL: (T * f.load) / 100, w0: 184 }, tEnd: runTime(f), dt: 1e-4 }; },
    tell(c, f) {
      const pk = Math.max(peak(c.y.ia), peak(c.y.ib), peak(c.y.ic)), k = c.y.rpm.findIndex(v => v > 1650), T = (f.hp * 746) / 184;
      return [{ label: 'Highest current in any phase', value: `${n(pk)} A`, note: `The nameplate says ${n(f.lra * f.fla)} A locked rotor, but that is RMS. The first peak is ${n(pk / (f.lra * f.fla), 2)} times that.` }, { label: 'Reaches 1650 rpm after', value: k < 0 ? 'longer than shown' : `${n(c.t[k], 2)} s`, note: k < 0 ? 'Too much load or inertia for this motor.' : 'The overload has to put up with the starting current for this long.' },
        { label: 'Highest torque', value: `${n(peak(c.y.te))} N·m`, note: `${n(peak(c.y.te) / T)} times full load, and it swings at 60 Hz. Couplings and belts feel this at every start.` }];
    },
    typical: 'Worked out from the nameplate. How the resistance and leakage split between stator and rotor is a usual value.',
  },
};
/** Long enough to see it run up: rotor energy over the torque it has to spare, with room. */
const runTime = (f: Record<string, number>) => Math.min(3, Math.max(0.3, ((f.J * 188) / (((f.hp * 746) / 184) * Math.max(0.6, 2.2 - f.load / 100))) * 1.8));
export const defaults = (k: WaveKind) => ({ ...Object.fromEntries(WAVES[k].figs.map(([key, , , d]) => [key, d])), ...(WAVES[k].pick ? { [WAVES[k].pick!.key]: WAVES[k].pick!.opts[0][0] } : {}) });

/** Parts of the open panel this waveform is about, with the figures they bring. */
export function fromPanel(k: WaveKind, p: Project, cat: (id: string) => PartDef): { id: string; name: string; f: Record<string, number> }[] {
  return p.devs.flatMap(d => {
    const a = cat(d.part), q = { ...a.p, ...d.props } as Record<string, any>, it = (f: Record<string, number>) => [{ id: d.id, name: `${d.id}, ${d.desc ?? a.name}`, f }];
    if (k === 'ssr' && a.model === 'heater') return it({ V: q.volts, W: q.wattsIn });
    if (k === 'coil' && q.coil === 'dc' && q.coilW) return it({ V: q.coilV, W: q.coilW, tau: (q.coilTau ?? 0.012) * 1000, hold: Math.round((q.drop ?? 0.15) * 100) });
    if (k === 'motor' && a.model === 'motor' && q.poles === 4) return it({ V: q.volts, hp: q.hp, fla: q.fla, lra: q.lra, J: +((q.inertia ?? 0.0045) * 1.5).toPrecision(3) });
    if (k === 'inrush' && a.model === 'psu' && !q.three) return it({ V: q.vinMin > 150 ? 208 : 120, P: Math.round((q.vset ?? q.vout) * q.iout * 0.5) || 60 });
    return [];
  });
}

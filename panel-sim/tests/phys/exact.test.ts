import { describe, expect, it } from 'vitest';
import { start } from '../phys-helpers';

/** Answers that can be worked out on paper. The engine has to reach them from the library's equations alone. */
const make = start(), T0 = 298.15, ATM = 101325, g = 9.80665;
const run = (s: { step(dt: number): void }, t: number, dt = 0.01) => { for (let i = 0; i < Math.round(t / dt); i++) s.step(dt); };
const near = (a: number, b: number, tol: number) => expect(Math.abs(a / b - 1), `${a} against ${b}`).toBeLessThan(tol);

describe('air', () => {
  it('filling an empty vessel with no heat loss ends at 1.4 times the supply temperature', () => {
    // Energy in is cp·T0 for every kilogram, energy kept is cv·T, so T = (cp/cv)·T0 = 417.4 K. It starts at 1 % of the supply, which cools the answer slightly.
    const ps = 7e5, p0 = 7e3, s = make('Vessel', { V: 0.004, ps, C1: 3e-9, C2: 1e-8, hA: 0, Cl: 0, p0, Ta: T0 }, { fill: 1, vent: 0, leak: 0 }); run(s, 30);
    const p = s.get('psi')! * 6894.757 + ATM, m0 = p0 / T0, m1 = m0 + (p - p0) / (1.4 * T0); // m·T is p·V/R, and the heat balance gives the mass added
    near(p, ps, 1e-3); near(s.get('degC')! + 273.15, p / m1, 1e-3); expect(s.get('degC')! + 273.15).toBeGreaterThan(1.39 * T0 * 0.99);
  });
  it('while the flow is choked, pressure climbs in a straight line at gamma·C·ps·rho0·R·T0/V', () => {
    const V = 0.05, C = 3e-9, ps = 1.0e6, s = make('Vessel', { V, ps, C1: C, C2: 1e-8, hA: 0, Cl: 0, p0: ATM, Ta: T0 }, { fill: 1, vent: 0, leak: 0 });
    run(s, 2); const a = s.get('psi')!; run(s, 2); const b = s.get('psi')!, m = C * ps * 1.185 * Math.sqrt(293.15 / T0); // ISO 6358: kg/s through a choked path
    near(((b - a) * 6894.757) / 2, (1.4 * m * 287.05 * T0) / V, 4e-3);
  });
  it('left alone after a fill, it cools to the room and the gauge drops in the same proportion', () => {
    const s = make('Vessel', { V: 0.004, ps: 7.9e5, C1: 3e-9, C2: 1e-8, hA: 1.2, Cl: 0, p0: ATM, Ta: T0 }, { fill: 1, vent: 0, leak: 0 }); run(s, 3);
    const p = s.get('psi')! * 6894.757 + ATM, T = s.get('degC')! + 273.15; s.set_inputs('[["fill",0],["vent",0],["leak",0]]'); run(s, 60, 0.05);
    near(s.get('psi')! * 6894.757 + ATM, (p * T0) / T, 1e-3); expect(T - T0).toBeGreaterThan(20);
  });
  it('a cylinder held back pushes with pressure times area', () => {
    const bore = 0.032, rod = 0.012, ps = 6e5 + ATM, s = make('Cylinder', { bore, rod, stroke: 0.1, ps, C: 3e-8, choke: 0.3, mass: 2 }, { sol: 1, push: 5000, jam: 0 }); run(s, 3);
    near(s.get('force')!, 6e5 * (Math.PI / 4) * bore ** 2, 3e-3); expect(s.get('x')!).toBeLessThan(1e-3);
  });
  it('pushes and pulls what the maker prints for a 32 mm NITRA cylinder at 100 psi', () => {
    const lb = 4.4482216, ps = 100 * 6894.757 + ATM, s = make('Cylinder', { bore: 0.032, rod: 0.012, stroke: 0.1, ps, C: 3e-8, choke: 0.3, mass: 2 }, { sol: 1, push: 5000, jam: 0 }); run(s, 3); near(s.get('force')! / lb, 124.6, 3e-3);
    s.set_inputs('[["sol",1],["push",0],["jam",0]]'); run(s, 3); s.set_inputs('[["sol",0],["push",-5000],["jam",0]]'); run(s, 3); near(-s.get('force')! / lb, 107.1, 3e-3);
  });
  it('the free air a stroke uses is the swept volume at supply pressure', () => {
    const A1 = (Math.PI / 4) * 0.032 ** 2, ps = 6e5 + ATM, s = make('Cylinder', { bore: 0.032, rod: 0.012, stroke: 0.1, ps, C: 3e-8, choke: 0.3, mass: 2 }, { sol: 1, push: 0, jam: 0 }); run(s, 30, 0.02);
    // Litres of air at 1 bar and 20 °C: the stroke and the end space, less the atmosphere that was already there.
    const V = A1 * s.get('x')! + 8e-6, kg = (ps * V - ATM * 8e-6) / (287.05 * 293.15); near(s.get('used')!, (kg / 1.185) * 1000, 5e-3);
  });
});

describe('water', () => {
  const P = { H0: 25, Hq: 25 / (200 / 6e4) ** 2, w0: 184.3, L: 6, D: 0.0266, K: 4, rise: 1.5, Kv: 10, area: 0.1, J: 0.005, P0: 200, Pq: 1e5 };
  it('settles where the pump curve crosses what the pipe asks for', () => {
    const s = make('PumpTank', P, { tau: 3, kd: 5, wr: 180, valve: 1, drain: 0, jam: 0 }); run(s, 4);
    const w = s.get('w')!, q = s.get('lpm')! / 6e4, h = s.get('level')! / 100 * 0.6, n = w / P.w0, A = (Math.PI / 4) * P.D ** 2, v = q / A, Re = (998.2 * v * P.D) / 1.002e-3;
    let f = 0.02; for (let i = 0; i < 50; i++) f = (-2 * Math.log10(4.5e-5 / P.D / 3.7 + 2.51 / (Re * Math.sqrt(f)))) ** -2; // Colebrook, worked out separately
    const need = P.rise + h + ((f * P.L) / P.D + P.K) * (v * v) / (2 * g) + (((q * 3600) / P.Kv) ** 2 * 1e5) / (998.2 * g) * (998.2 / 1000);
    near(P.H0 * n * n - P.Hq * q * q, need, 0.02);
  });
  it('with the valve shut it makes its full head and moves nothing', () => {
    const s = make('PumpTank', P, { tau: 3, kd: 5, wr: 180, valve: 0, drain: 0, jam: 0 }); run(s, 4);
    near(s.get('head')!, P.H0 * (s.get('w')! / P.w0) ** 2, 5e-3); expect(Math.abs(s.get('lpm')!)).toBeLessThan(0.3);
  });
  it('shutting the valve at once raises the pressure by what Joukowsky found, and a slow one by far less', () => {
    const shut = (ms: number) => { const i = { tau: 3, kd: 5, wr: 180, valve: 1, drain: 0, jam: 0 }, s = make('PumpTank', P, i); run(s, 2); const v = s.get('lpm')! / 6e4 / ((Math.PI / 4) * P.D ** 2), p0 = s.get('pv')!; for (let t = 5; t <= 2000; t += 5) { s.set_inputs(JSON.stringify(Object.entries({ ...i, valve: Math.max(0, 1 - t / ms) }))); s.step(5e-3); } return { v, rise: s.get('peak')! - p0, left: s.get('lpm')! }; };
    const now = shut(1), full = (998.2 * 1400 * now.v) / 1e5; expect(now.rise).toBeGreaterThan(full * Math.exp((-Math.PI / 2) * 0.02) * 0.99); expect(now.rise).toBeLessThan(full); expect(Math.abs(now.left)).toBeLessThan(0.3);
    const slow = shut(1000); expect(slow.rise).toBeLessThan(full / 20); expect(shut(100).rise).toBeGreaterThan(slow.rise);
  });
  it('what goes in stays in: the level rises by the flow over the area', () => {
    const s = make('PumpTank', P, { tau: 3, kd: 5, wr: 180, valve: 1, drain: 0, jam: 0 }); run(s, 3); const a = s.get('level')!, q0 = s.get('lpm')!; run(s, 4); const q1 = s.get('lpm')!;
    near(((s.get('level')! - a) / 100) * 0.6 * P.area, ((q0 + q1) / 2 / 6e4) * 4, 3e-3);
  });
});

describe('heat and motion', () => {
  it('a block settles where what it loses is what goes in', () => {
    const s = make('Block', { Cb: 20, Ch: 2, Gh: 12, area: 0.03, side: 0.06, eps: 0.8, Gx: 0.7, T0: T0 }, { watts: 100, Ta: T0, soak: 0 }); run(s, 600, 0.1);
    const Tb = s.get('bodyC')!; near(s.get('lost')! + 0.7 * (Tb - 25), 100, 5e-3); near(s.get('sheathC')! - Tb, 100 / 12, 5e-3);
  });
  it('a belt runs at the motor speed over the ratio, and the pull is the friction it drags', () => {
    const mu = 0.05, belt = 8, load = 10, s = make('Conveyor', { ratio: 20, eff: 0.9, R: 0.05, belt, mu, grip: 0.4, J: 0.005 }, { tau: 0.5, kd: 0.5, wr: 180, load, jam: 0 }); run(s, 5);
    near(s.get('v')!, (s.get('w')! / 20) * 0.05, 1e-3); near(s.get('pull')!, mu * (belt + load) * g, 0.03); expect(Math.abs(s.get('slip')!)).toBeLessThan(0.02);
  });
  it('a model started again gives the same answers as a new one', () => {
    const p = { V: 0.0041, ps: 7.9e5, C1: 3e-9, C2: 1e-8, hA: 1.2, Cl: 0, p0: ATM, Ta: T0 }, i = { fill: 1, vent: 0, leak: 0 }, a = make('Vessel', p, i); run(a, 1.3); const x = a.get('psi'); a.free!();
    const b = make('Vessel', p, i); expect(b.get('psi')!).toBeCloseTo(0, 6); run(b, 1.3); expect(b.get('psi')).toBe(x);
  });
});

/** Models to start from. Each uses parts of the DryRun library, lib.mo. */
export const SAMPLES: { name: string; model: string; tEnd: number; show: string[]; src: string }[] = [
  { name: 'A DC motor lifts a load', model: 'Hoist', tEnd: 3, show: ['load.s', 'load.v', 'la.i'], src: `model Hoist "24 V for two seconds, then the lead is shorted and the load brakes itself"
  DryRun.Volts bat(u = if time < 2 then 24 else 0);
  DryRun.Ground gnd;
  DryRun.Resistor ra(R = 0.8);
  DryRun.Inductor la(L = 1e-3);
  DryRun.Emf mot(k = 0.12);
  DryRun.Inertia shaft(J = 4e-4);
  DryRun.Drum drum(R = 0.03, ratio = 25, eff = 0.85);
  DryRun.Mass load(m = 20, drag = 20*DryRun.g);
equation
  connect(bat.p, ra.p); connect(ra.n, la.p); connect(la.n, mot.p); connect(mot.n, bat.n); connect(bat.n, gnd.p);
  connect(mot.f, shaft.a); connect(shaft.b, drum.f); connect(drum.r, load.a);
end Hoist;
` },
  { name: 'Two tanks find one level', model: 'TwoTanks', tEnd: 60, show: ['a.h', 'b.h', 'p.v'], src: `model TwoTanks "Joined by 2 m of 12 mm pipe"
  DryRun.Tank a(area = 0.05, h0 = 0.5, out = 0);
  DryRun.Tank b(area = 0.02, h0 = 0, out = 0);
  DryRun.Pipe p(L = 2, D = 0.012);
equation
  connect(a.a, p.a); connect(p.b, b.a);
end TwoTanks;
` },
  { name: 'A table on springs, shaken', model: 'Shaker', tEnd: 4, show: ['x', 'base'], src: `model Shaker "A unit on a soft mount while the floor sweeps up from 1 Hz to 25 Hz"
  parameter Real m = 12 "kg";
  parameter Real f0 = 9 "Natural frequency, Hz";
  parameter Real zeta = 0.08 "Damping";
  Real x(start = 0, fixed = true); Real v(start = 0, fixed = true);
  Real base; Real phase(start = 0, fixed = true); Real f; Real force;
  constant Real pi = 3.141592653589793;
equation
  f = 1 + 6*time;
  der(phase) = 2*pi*f;
  base = 1e-3*sin(phase);
  force = m*(2*pi*f0)^2*(base - x) - 2*zeta*m*(2*pi*f0)*v;
  der(x) = v;
  m*der(v) = force;
end Shaker;
` },
];

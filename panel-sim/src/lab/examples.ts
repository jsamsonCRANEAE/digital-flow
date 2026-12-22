import type { LabDev, LabProject, Product, Rot, Step } from './types';
import { SCREEN } from './physics';

const d = (id: string, part: string, x: number, y: number, rot: Rot = 0, more: Partial<LabDev> = {}): LabDev => ({ id, part, x, y, rot, props: {}, ...more });
export const newStep = (id: string, name: string, group: string, more: Partial<Step> = {}): Step => ({ id, name, group, kind: 'manual', load: 1, wait: 0, setup: 5, handle: 0, unload: 0, change: 0, run: 20, perUnit: 0, cv: 0.25, attend: 'full', role: 'Technician', yield: 1, ...more });
export const newProduct = (id: string, name: string, color: string, more: Partial<Product> = {}): Product => ({ id, name, color, demand: 20, lot: 1, arrCv: 0.5, kg: 5, size: [0.3, 0.25, 0.12], cp: 900, h: 30, watts: 0, carry: 4, route: [], ...more });
const base = (name: string, desc: string, m: Partial<LabProject>): LabProject => ({ kind: 'lab', v: 1, name, desc, room: { w: 14, d: 10, h: 3.6, doors: [{ wall: 's', at: 7, w: 1.83, h: 2.13, exit: true }], kva: 225, coolKw: 35, fresh: 1200, floorKpa: 12 }, shift: { start: 7, hours: 8, days: 5 }, staff: [{ role: 'Technician', count: 2 }], devs: [], products: [], walk: 60, stay: 0, rule: 'oldest', actual: {}, costs: {}, saved: [], ...m });

function screening(): LabProject {
  const thermal = { lo: -40, hi: 71, dwell: 30, ramp: 5, cycles: 8, ref: 'product' as const, tol: 3 };
  return base('Screening lab, chambers and shaker', 'Power converters are tested, shaken, temperature cycled and tested again before shipping. The equipment is real; the times, yields and staffing are made up to be plausible. Replace them with yours.', {
    staff: [{ role: 'Technician', count: 2 }, { role: 'Inspector', count: 1 }],
    devs: [d('TC1', 'te-1027c', 1.2, 1.42), d('TC2', 'te-1027c', 3.15, 1.42), d('DP1', 'epanel', 7.4, 0.1), d('FS1', 'shelf', 5.5, 0.32), d('BL1', 'blower', 9.55, 0.8), d('SH1', 'ud-s402', 11.45, 1.1, 0, { pinned: true }), d('AM1', 'amp', 13.35, 1.1),
      d('AT1', 'ate', 1.4, 8.85, 180), d('AT2', 'ate', 2.7, 8.85, 180), d('IN1', 'inspect', 13.6, 7.1, 90), d('BE1', 'bench', 0.4, 5.2, 270), d('RX1', 'rack-in', 10.2, 9.67, 180), d('SX1', 'rack-out', 12, 9.67, 180), d('DK1', 'desk', 13.6, 4.4, 90)],
    products: [newProduct('conv', 'Power converter', '#257de0', { demand: 30, lot: 6, kg: 6, size: [0.32, 0.25, 0.12], watts: 20, carry: 3, route: [
      newStep('in', 'Receive and inspect', 'Inspection', { role: 'Inspector', setup: 3, run: 12 }),
      newStep('pre', 'Functional test', 'Test rack', { kind: 'fixed', setup: 14, run: 35, unload: 4, cv: 0.1, yield: 0.95, fail: 'rw' }),
      newStep('vib', 'Random vibration', 'Shaker', { kind: 'vibe', load: 2, wait: 120, setup: 25, handle: 4, unload: 12, change: 0, cv: 0.05, vibe: { psd: SCREEN, axes: 3, perAxis: 10, reconfig: 20, fixtureKg: 28 } }),
      newStep('tc', 'Temperature cycling', 'Thermal chamber', { kind: 'thermal', load: 6, wait: 960, setup: 20, handle: 5, unload: 20, cv: 0.02, attend: 'none', thermal }),
      newStep('post', 'Final functional test', 'Test rack', { kind: 'fixed', setup: 14, run: 35, unload: 4, cv: 0.1, yield: 0.92, fail: 'rw' }),
      newStep('rw', 'Find and fix', 'Bench', { rework: true, setup: 5, run: 75, cv: 0.6 }),
      newStep('out', 'Final inspection and pack', 'Inspection', { role: 'Inspector', setup: 3, run: 15 }),
    ] })],
  });
}
function rf(): LabProject {
  const th = (cycles: number) => ({ lo: -55, hi: 85, dwell: 15, ramp: 10, cycles, ref: 'product' as const, tol: 3 });
  return base('RF module lab, nitrogen chambers', 'Two module types share Sigma chambers cooled by liquid nitrogen and a cRIO test stand. Times and demand are made up. Look at the Layout check for what nitrogen does to the air in the room.', {
    room: { w: 11, d: 8, h: 3, doors: [{ wall: 's', at: 5.5, w: 0.91, h: 2.03, exit: true }], kva: 112, coolKw: 18, fresh: 700, floorKpa: 6 }, staff: [{ role: 'Technician', count: 2 }],
    devs: [d('SG1', 'sig-m170', 1.2, 0.6), d('SG2', 'sig-m170', 2.6, 0.6), d('SG3', 'sig-m10', 4, 0.5), d('LN1', 'dewar', 5.3, 0.35), d('DP1', 'epanel', 6.6, 0.1), d('CR1', 'crio-rack', 8.6, 0.5), d('AT1', 'ate', 10.35, 1.2), d('BE1', 'bench', 10.6, 4.6, 90), d('IN1', 'inspect', 0.4, 4.4, 270), d('RX1', 'rack-in', 2, 7.68, 180), d('SX1', 'rack-out', 8.6, 7.68, 180)],
    products: [newProduct('amp', 'Amplifier module', '#257de0', { demand: 60, lot: 12, kg: 0.9, size: [0.14, 0.1, 0.03], watts: 12, carry: 12, route: [
      newStep('kit', 'Inspect and fixture', 'Inspection', { setup: 2, run: 6 }), newStep('cold', 'Test over temperature', 'Thermal chamber', { kind: 'thermal', load: 12, wait: 480, setup: 20, handle: 2, unload: 12, change: 15, cv: 0.03, attend: 'shift', yield: 0.93, fail: 'fix', thermal: th(2) }),
      newStep('fix', 'Tune and repair', 'Bench', { rework: true, run: 45, cv: 0.6 }), newStep('acc', 'Acceptance test', 'Test rack', { kind: 'fixed', setup: 4, run: 12, unload: 2, cv: 0.1, yield: 0.98, fail: 'fix' })] }),
    newProduct('flt', 'Filter bank', '#f47230', { demand: 16, lot: 4, kg: 2.2, size: [0.2, 0.15, 0.05], carry: 6, route: [
      newStep('kit', 'Inspect and fixture', 'Inspection', { setup: 3, run: 10 }), newStep('cyc', 'Temperature cycling', 'Thermal chamber', { kind: 'thermal', load: 8, wait: 960, setup: 20, handle: 2, unload: 10, change: 15, cv: 0.03, attend: 'none', thermal: th(10) }), newStep('acc', 'Acceptance test', 'Test rack', { kind: 'fixed', setup: 6, run: 25, unload: 3, cv: 0.1, yield: 0.96, fail: 'fix' }), newStep('fix', 'Tune and repair', 'Bench', { rework: true, run: 60, cv: 0.6 })] })],
  });
}
function crowded(): LabProject {
  const l = screening(); l.name = 'Crowded lab with layout mistakes'; l.desc = 'The same work squeezed into a smaller room with planted mistakes: blocked aisles, a chamber against the wall, a blocked electrical panel and a shaker with no force to spare.';
  l.room = { w: 9.5, d: 7.5, h: 2.7, doors: [{ wall: 's', at: 4.8, w: 0.91, h: 2.03, exit: true }], kva: 75, coolKw: 12, fresh: 400, floorKpa: 6 };
  l.devs = [d('TC1', 'te-1027c', 0.75, 0.95), d('TC2', 'te-1027c', 2.15, 0.95), d('DP1', 'epanel', 3.6, 0.1), d('FS1', 'shelf', 3.8, 0.75), d('SH1', 'ud-s202', 6.2, 0.8), d('BL1', 'blower', 5.2, 0.6), d('AM1', 'amp', 7.5, 0.6), d('AT1', 'ate', 1.2, 6.5, 180), d('AT2', 'ate', 2.2, 6.5, 180), d('BE1', 'bench', 0.4, 3.6, 270), d('IN1', 'inspect', 9.1, 3.2, 90), d('LN1', 'dewar', 8.8, 0.4), d('DK1', 'desk', 5.2, 5.2), d('RX1', 'rack-in', 7, 7.18, 180), d('SX1', 'rack-out', 8.6, 7.18, 180)];
  const v = l.products[0].route.find(s => s.vibe)!; v.vibe!.fixtureKg = 60; v.vibe!.psd = SCREEN.map(([f, a]) => [f, a * 2.4]); l.products[0].demand = 40; return l;
}
const empty = () => base('Empty lab', 'A room with one door. Set its size, add equipment from the left, then describe the work in Process.', { products: [newProduct('u1', 'My unit', '#257de0', { route: [] })] });
export const LAB_EXAMPLES: { id: string; blurb: string; make: () => LabProject }[] = [
  { id: 'screening', blurb: 'Two TestEquity 1027C chambers, an Unholtz-Dickie S402 shaker, two test racks', make: screening },
  { id: 'rf', blurb: 'Sigma chambers on liquid nitrogen, two products, a cRIO test stand', make: rf },
  { id: 'crowded', blurb: 'Planted layout and capacity mistakes to find', make: crowded },
  { id: 'empty', blurb: 'Start from your own room', make: empty },
];

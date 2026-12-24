import type { Dev, GNode, GWire, Project, Wire } from '../types';
import { getPart } from '../catalog';

/* Compact builders for the worked examples. */
class B {
  devs: Dev[] = []; wires: Wire[] = []; private n = 100;
  d(id: string, part: string, x: number, y: number, desc = '', props: Record<string, any> = {}) { const m = getPart(part).mount; this.devs.push({ id, part, zone: m === 'field' ? 'field' : m === 'door' ? 'door' : 'panel', x, y, desc, props }); return this; }
  s(id: string, part: string, parent: string, slot: number, desc = '', props: Record<string, any> = {}) { this.devs.push({ id, part, zone: 'panel', x: 0, y: 0, parent, slot, desc, props }); return this; }
  /** w('14 BK', 'A:1 > B:2 > C:3') chains terminals, one wire per hop. */
  w(spec: string, ...chains: string[]) {
    const [g, c] = spec.split(' ');
    for (const ch of chains) { const t = ch.split('>').map(x => x.trim()); for (let i = 1; i < t.length; i++) this.wires.push({ id: `W${this.n++}`, a: t[i - 1], b: t[i], awg: +g, color: c }); }
    return this;
  }
}
const N = (id: string, t: string, x: number, y: number, p: Record<string, any> = {}): GNode => ({ id, t, x, y, p });
const L = (...s: string[]): GWire[] => s.map(q => { const [a, b] = q.split('>').map(x => x.trim()), [i, k] = b.split('.'), [o, m] = a.split('.'); return { from: [o, +(m ?? 0)], to: [i, +(k ?? 0)] }; });

/* ---------------------------------------------------------------- 1. Heater */
function heater(): Project {
  const b = new B();
  b.d('PWR', 'mains', 0, 0, 'Incoming 208Y/120 V')
    .d('CB1', 'mcb-c10-1p', -225, 165, 'Heater branch').d('CB2', 'mcb-c5-1p', -204, 165, 'Control power').d('PS1', 'ps-15', -160, 165, '24 VDC control supply')
    .d('F1', 'fuse-glass-4', -120, 165, 'Controller and I/O').d('F2', 'fuse-glass-2', -110, 165, 'Safety circuit')
    .d('SR1', 'safety', -80, 165, 'E-stop safety relay').d('K1', 'contactor-24', -35, 165, 'Heater safety contactor').d('D1', 'diode-tb', 0, 165, 'K1 flyback diode')
    .d('SSR1', 'ssr-d2425', 75, 165, 'Heater SSR', { heatsink: 2.1 })
    .d('NI1', 'crio-9056', -52, 0, 'Controller')
    .s('M1', 'ni-9211', 'NI1', 1, 'Thermocouples').s('M2', 'ni-9421', 'NI1', 2, 'Status inputs').s('M3', 'ni-9472', 'NI1', 3, 'Outputs')
    .d('TB1', 'tb-10', -190, -160, '+24 V distribution', { jumpers: [[1, 2, 3, 4], [5, 6, 7, 8]] }).d('TB2', 'tb-10', -115, -160, '0 V distribution', { jumpers: [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]] })
    .d('TB3', 'tb-10', -40, -160, 'Field terminals').d('GB1', 'gnd-bar', 90, -165, 'Ground bar')
    .d('ES1', 'estop', 90, 150, 'Emergency stop').d('PB1', 'pb-blue', -20, 150, 'Safety reset').d('PL1', 'pilot-green', -20, 60, 'Heating').d('PL2', 'pilot-red', 90, 60, 'Fault')
    .d('HTR1', 'heater-500', -120, 0, 'Load block heater', { proc: 'P1' }).d('TC1', 'tc-k', 60, 0, 'Block temperature', { proc: 'P1' }).d('TS1', 'tstat', 180, 0, 'Independent high limit', { proc: 'P1', trip: 120 });
  b.w('14 BK', 'PWR:L1 > CB1:1 > CB2:1', 'CB1:2 > K1:1', 'K1:2 > SSR1:L1', 'SSR1:T1 > TB3:1A', 'TB3:1B > HTR1:1', 'CB2:2 > PS1:L')
    .w('14 WH', 'PWR:N > TB3:2A', 'TB3:2B > HTR1:2', 'PWR:N > PS1:N')
    .w('14 GN/YE', 'PWR:G > GB1:1', 'GB1:2 > PS1:PE', 'GB1:3 > HTR1:PE', 'GB1:4 > TB2:10B', 'GB1:5 > NI1:PE')
    .w('16 BU', 'PS1:+ > F1:1', 'PS1:+ > F2:1', 'F1:2 > TB1:1A', 'F2:2 > TB1:5A')
    .w('16 WH/BU', 'PS1:- > TB2:1A')
    .w('18 BU', 'TB1:1B > NI1:V+', 'TB1:2B > M3:Vsup', 'TB1:3B > K1:53', 'K1:54 > M2:DI0', 'TB1:5B > SR1:A1', 'TB1:6B > SR1:13', 'SR1:14 > K1:A1', 'K1:A1 > D1:K',
      'SR1:S11 > TB3:5A', 'TB3:5B > TS1:1', 'TS1:2 > TB3:6B', 'TB3:6A > ES1:1', 'ES1:2 > SR1:S12', 'SR1:S21 > ES1:1b', 'ES1:2b > SR1:S22', 'SR1:S33 > PB1:3', 'PB1:4 > SR1:S34', 'M3:DO0 > SSR1:A1', 'M3:DO1 > PL1:X1', 'M3:DO2 > PL2:X1')
    .w('18 WH/BU', 'TB2:1B > NI1:V-', 'TB2:2B > M3:COM', 'TB2:3B > M2:COM', 'TB2:4B > SR1:A2', 'TB2:5B > K1:A2', 'K1:A2 > D1:A', 'TB2:6B > SSR1:A2', 'TB2:7B > PL1:X2', 'TB2:8B > PL2:X2')
    .w('20 YE', 'TC1:+ > TB3:8B', 'TB3:8A > M1:TC0+').w('20 RD', 'TC1:- > TB3:9B', 'TB3:9A > M1:TC0-');
  const setup = [{ op: 'until', e: 'on("NI1")', s: 5, note: 'cRIO has booted' }, { op: 'act', dev: 'PB1', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB1', v: false }, { op: 'until', e: 'on("K1")', s: 1, note: 'Safety contactor pulls in' }, { op: 'tag', dev: 'NI1', tag: 'Setpoint °C', v: 80 }, { op: 'tag', dev: 'NI1', tag: 'Enable', v: true }] as Project['tests'][0]['steps'];
  return {
    v: 1, name: 'Heater zone with cRIO and SSR', desc: 'A 500 W block heater under PID control. The safety relay, contactor and independent high-limit switch remove power without any help from software.',
    enclosure: { part: 'enc-24x24', rails: [165, 0, -160] }, supply: { vll: 208, hz: 60, isc: 5000, phases: 3 }, ambient: 25,
    devs: b.devs, wires: b.wires, procs: [{ id: 'P1', name: 'Heated block', kind: 'thermal', p: { c: 320, ua: 1.1 } }], ladder: {},
    diagrams: {
      NI1: [
        { name: 'Temperature control', target: 'RT', ms: 100, nodes: [
          N('tc', 'in', 20, 60, { tag: 'Mod1/TC0' }), N('f', 'lpf', 190, 60, { tau: 0.3 }), N('ok', 'rng', 360, 20, { lo: -20, hi: 110 }), N('k1', 'in', 20, 180, { tag: 'Mod2/DI0' }), N('en', 'btn', 20, 260, { name: 'Enable', def: 0 }),
          N('a1', 'and', 360, 190), N('a2', 'and', 500, 110), N('sp', 'ctl', 360, 290, { name: 'Setpoint °C', def: 60, min: 20, max: 100 }), N('pid', 'pid', 650, 160, { kp: 4, ki: 0.06, kd: 6 }), N('cv', 'ind', 830, 160, { name: 'Heater CV %', unit: '%' }),
          N('pv', 'ind', 360, 380, { name: 'Block °C', unit: '°C' }), N('nok', 'not', 500, 20), N('flt', 'led', 650, 20, { name: 'Sensor or over-temp fault' }), N('lamp', 'out', 830, 20, { tag: 'Mod3/DO2' })],
          wires: L('tc > f', 'f > ok', 'k1 > a1.0', 'en > a1.1', 'ok > a2.0', 'a1 > a2.1', 'a2 > pid.0', 'sp > pid.1', 'f > pid.2', 'pid > cv', 'f > pv', 'ok > nok', 'nok > flt', 'nok > lamp') },
        { name: 'SSR firing', target: 'FPGA', ms: 10, nodes: [N('cv', 'in', 20, 60, { tag: 'Heater CV %' }), N('tp', 'tpo', 200, 60, { ms: 1000 }), N('do', 'out', 420, 30, { tag: 'Mod3/DO0' }), N('pl', 'out', 420, 120, { tag: 'Mod3/DO1' })], wires: L('cv > tp', 'tp > do', 'tp > pl') }],
    },
    tests: [
      { id: 't1', name: 'Power-up leaves the heater off', why: 'Nothing should heat before an operator asks for it.', steps: [{ op: 'until', e: 'on("NI1")', s: 5, note: 'cRIO has booted' }, { op: 'check', e: 'V("PS1:+","PS1:-") > 23.5', note: '24 V supply is in tolerance' }, { op: 'check', e: '!on("K1")', note: 'Safety contactor is open' }, { op: 'hold', e: 'W("HTR1") < 1', s: 2, note: 'Heater draws nothing' }] },
      { id: 't2', name: 'Heats to setpoint and holds', steps: [...setup, { op: 'tag', dev: 'NI1', tag: 'Setpoint °C', v: 60 }, { op: 'until', e: 'proc("P1") > 57', s: 60, note: 'Block reaches 57 °C' }, { op: 'wait', s: 30 }, { op: 'hold', e: 'abs(proc("P1") - 60) < 4', s: 10, note: 'Within 4 °C of setpoint' }, { op: 'check', e: 'abs(tag("NI1","Block °C") - proc("P1")) < 1.5', note: 'Measured value agrees with the block' }] },
      { id: 't3', name: 'E-stop wins over a stuck output', why: 'The stop must work when software does not.', steps: [...setup, { op: 'force', dev: 'NI1', tag: 'Mod3/DO0', v: 1 }, { op: 'until', e: 'W("HTR1") > 400', s: 2, note: 'Heater is on at full power' }, { op: 'act', dev: 'ES1', v: true }, { op: 'until', e: 'W("HTR1") < 1', s: 0.2, note: 'Heater power is gone' }, { op: 'act', dev: 'ES1', v: false }, { op: 'hold', e: 'W("HTR1") < 1', s: 1, note: 'Releasing the E-stop does not restart it' }] },
      { id: 't4', name: 'Shorted SSR is caught by the high limit', why: 'SSRs usually fail shorted, so the PID loop loses control.', steps: [...setup, { op: 'until', e: 'W("HTR1") > 400', s: 3, note: 'Heating' }, { op: 'fault', target: 'SSR1', mode: 'short' }, { op: 'until', e: 'state("TS1","tripped")', s: 120, note: 'High-limit switch opens' }, { op: 'until', e: 'W("HTR1") < 1', s: 0.3, note: 'Heater power is gone' }, { op: 'check', e: 'proc("P1") < 125', note: 'Block stayed under 125 °C' }] },
      { id: 't5', name: 'Broken thermocouple shuts heating down', steps: [...setup, { op: 'until', e: 'W("HTR1") > 400', s: 3, note: 'Heating' }, { op: 'fault', target: 'TC1', mode: 'open' }, { op: 'until', e: 'tag("NI1","Sensor or over-temp fault") == 1', s: 1, note: 'Fault is annunciated' }, { op: 'wait', s: 0.2 }, { op: 'hold', e: 'W("HTR1") < 1', s: 2, note: 'Heater stays off' }] },
    ],
    safety: { setup: [...setup, { op: 'until', e: 'W("HTR1") > 100', s: 5, note: 'Heater is running' }], demand: [{ op: 'act', dev: 'ES1', v: true }], safe: 'W("HTR1") < 5', within: 0.5 },
  };
}

/* ----------------------------------------------------------- 2. Motor starter */
function motor(): Project {
  const b = new B();
  b.d('PWR', 'mains', 0, 0, 'Incoming 208 V 3-phase')
    .d('CB1', 'mcb-d10-3p', -200, 165, 'Motor branch').d('CB2', 'mcb-c5-1p', -160, 165, 'Control power').d('PS1', 'psa-24-120', -115, 165, '24 VDC supply').d('F1', 'fuse-glass-2', -76, 165, 'PLC and inputs').d('F2', 'fuse-glass-2', -66, 165, 'Outputs')
    .d('K1', 'contactor-24', -15, 165, 'Motor contactor').d('OL1', 'overload', 45, 165, 'Motor overload', { fla: 3.6 }).d('CR1', 'relay-slim', 90, 165, 'Interposing relay').d('D1', 'diode-tb', 104, 165, 'K1 flyback diode')
    .d('PLC1', 'c0-11dd1e-d', -120, 0, 'Controller')
    .d('TB1', 'tb-10', -190, -160, '+24 V distribution', { jumpers: [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]] }).d('TB2', 'tb-10', -115, -160, '0 V distribution', { jumpers: [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]] }).d('TB3', 'tb-10', -40, -160, 'Field terminals', { jumpers: [[8, 9, 10]] }).d('GB1', 'gnd-bar', 90, -165, 'Ground bar')
    .d('ES1', 'estop', 110, 150, 'Emergency stop').d('PB1', 'pb-green', -30, 150, 'Start').d('PB2', 'pb-red', 40, 150, 'Stop').d('PL1', 'pilot-green', -30, 70, 'Running').d('PL2', 'pilot-red', 40, 70, 'Fault')
    .d('M1', 'motor-1hp', -150, 0, 'Conveyor motor').d('B1', 'prox-pnp', 120, 0, 'Shaft rotation sensor', { link: 'M1', ppr: 1 });
  b.w('14 BK', 'PWR:L1 > CB1:1 > CB2:1', 'PWR:L2 > CB1:3', 'PWR:L3 > CB1:5', 'CB1:2 > K1:1', 'CB1:4 > K1:3', 'CB1:6 > K1:5', 'K1:2 > OL1:1', 'K1:4 > OL1:3', 'K1:6 > OL1:5', 'OL1:2 > TB3:1A', 'OL1:4 > TB3:2A', 'OL1:6 > TB3:3A', 'TB3:1B > M1:T1', 'TB3:2B > M1:T2', 'TB3:3B > M1:T3', 'CB2:2 > PS1:L')
    .w('14 WH', 'PWR:N > PS1:N').w('14 GN/YE', 'PWR:G > GB1:1', 'GB1:2 > PS1:PE', 'GB1:3 > M1:PE', 'GB1:4 > TB2:10B', 'GB1:5 > TB3:4A').w('16 GN/YE', 'TB3:4B > PLC1:PE')
    .w('16 BU', 'PS1:+ > F1:1', 'PS1:+ > F2:1', 'F1:2 > TB1:1A', 'F2:2 > ES1:1', 'ES1:2 > TB3:8A').w('16 WH/BU', 'PS1:- > TB2:1A')
    .w('18 BU', 'TB1:1B > PLC1:V+', 'TB1:3B > PB1:3', 'PB1:4 > PLC1:X1', 'TB1:4B > PB2:1', 'PB2:2 > PLC1:X2', 'TB1:5B > ES1:1b', 'ES1:2b > PLC1:X3', 'TB1:6B > OL1:97', 'OL1:98 > PLC1:X4', 'TB1:7B > K1:53', 'K1:54 > PLC1:X5', 'TB1:8B > B1:BN', 'B1:BK > PLC1:X6', 'TB1:9B > CR1:A1', 'CR1:A2 > PLC1:Y1', 'TB1:10B > PL1:X1 > PL2:X1', 'PL1:X2 > PLC1:Y2', 'PL2:X2 > PLC1:Y3', 'TB1:2B > PLC1:V', 'TB3:8B > OL1:95', 'OL1:96 > CR1:11', 'CR1:14 > K1:A1', 'K1:A1 > D1:K')
    .w('18 WH/BU', 'TB2:1B > PLC1:V-', 'TB2:2B > PLC1:C1', 'TB2:3B > PLC1:C2', 'TB2:4B > PLC1:C3', 'TB2:5B > B1:BU', 'TB2:6B > K1:A2', 'K1:A2 > D1:A');
  const no = (t: string) => ({ k: 'no' as const, t }), nc = (t: string) => ({ k: 'nc' as const, t });
  const boot = [{ op: 'until', e: 'on("PLC1")', s: 5, note: 'PLC is running' }, { op: 'wait', s: 0.2 }] as Project['tests'][0]['steps'];
  const start = [...boot, { op: 'act', dev: 'PB1', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB1', v: false }, { op: 'until', e: 'state("M1","rpm") > 1650', s: 3, note: 'Motor is up to speed' }] as Project['tests'][0]['steps'];
  return {
    v: 1, name: 'Conveyor motor starter with CLICK PLC', desc: 'A 1 hp three-phase motor with contactor, overload, seal-in start/stop, rotation sensing and a hardwired E-stop in the coil circuit.',
    enclosure: { part: 'enc-24x24', rails: [165, 0, -160] }, supply: { vll: 208, hz: 60, isc: 5000, phases: 3 }, ambient: 30, devs: b.devs, wires: b.wires, procs: [], diagrams: {},
    ladder: { PLC1: [
      { note: 'Motor run, sealed in. Stop and E-stop are wired normally closed so a broken wire stops the motor.', in: { k: 'ser', c: [{ k: 'par', c: [no('X001'), no('C1')] }, no('X002'), no('X003'), nc('C2')] }, out: [{ k: 'out', t: 'C1' }] },
      { note: 'Drive the interposing relay', in: { k: 'ser', c: [no('C1')] }, out: [{ k: 'out', t: 'Y001' }] },
      { note: 'No target seen for 600 ms', in: { k: 'ser', c: [no('C1'), nc('X006')] }, out: [{ k: 'ton', t: 'T1', ms: 600 }] },
      { note: 'Target parked in front of the sensor for 600 ms: also stopped', in: { k: 'ser', c: [no('C1'), no('X006')] }, out: [{ k: 'ton', t: 'T3', ms: 600 }] },
      { note: 'Ignore rotation for the first 2 s of starting', in: { k: 'ser', c: [no('C1')] }, out: [{ k: 'ton', t: 'T2', ms: 2000 }] },
      { note: 'Latch a fault on no rotation or overload trip', in: { k: 'par', c: [{ k: 'ser', c: [{ k: 'par', c: [no('T1'), no('T3')] }, no('T2')] }, no('X004')] }, out: [{ k: 'set', t: 'C2' }] },
      { note: 'Hold Stop with the overload healthy to clear the fault', in: { k: 'ser', c: [nc('X002'), nc('X004')] }, out: [{ k: 'rst', t: 'C2' }] },
      { note: 'Running light follows the contactor, not the command', in: { k: 'ser', c: [no('X005')] }, out: [{ k: 'out', t: 'Y002' }] },
      { note: 'Fault light', in: { k: 'ser', c: [no('C2')] }, out: [{ k: 'out', t: 'Y003' }] }] },
    tests: [
      { id: 't1', name: 'Start, seal in, stop', steps: [...start, { op: 'hold', e: 'on("K1")', s: 1, note: 'Stays running after Start is released' }, { op: 'check', e: 'state("M1","amps") < 4.2', note: 'Running current is near nameplate' }, { op: 'check', e: 'state("PL1","on")', note: 'Running light is lit' }, { op: 'act', dev: 'PB2', v: true }, { op: 'until', e: '!on("K1")', s: 0.3, note: 'Stop drops the contactor' }, { op: 'act', dev: 'PB2', v: false }, { op: 'hold', e: '!on("K1")', s: 0.5, note: 'Does not restart by itself' }] },
      { id: 't2', name: 'E-stop wins over a stuck PLC output', steps: [...start, { op: 'force', dev: 'PLC1', tag: 'Y001', v: 1 }, { op: 'act', dev: 'ES1', v: true }, { op: 'until', e: 'state("M1","amps") < 0.1', s: 0.3, note: 'Motor power is gone' }] },
      { id: 't3', name: 'Jammed shaft faults within a second', steps: [...start, { op: 'wait', s: 1.5 }, { op: 'fault', target: 'M1', mode: 'jam' }, { op: 'until', e: '!on("K1")', s: 1, note: 'Rotation loss drops the contactor' }, { op: 'until', e: 'state("PL2","on")', s: 0.3, note: 'Fault light comes on' }] },
      { id: 't4', name: 'Lost phase trips the overload', why: 'Single-phasing burns out motors behind a breaker that never notices.', steps: [...start, { op: 'wait', s: 1 }, { op: 'fault', target: 'PWR', mode: 'lossL3' }, { op: 'until', e: 'state("OL1","tripped")', s: 240, note: 'Overload trips' }, { op: 'until', e: 'state("M1","amps") < 0.1', s: 0.3, note: 'Motor is off' }, { op: 'check', e: '!dead("M1")', note: 'Motor survived' }] },
      { id: 't5', name: 'Broken Stop wire stops the motor', steps: [...start, { op: 'act', dev: 'PB2', v: true }, { op: 'until', e: '!on("K1")', s: 0.3, note: 'An open stop circuit is a stop' }] },
    ],
    safety: { setup: start, demand: [{ op: 'act', dev: 'ES1', v: true }], safe: 'state("M1","amps") < 0.1', within: 0.5 },
  };
}

/* --------------------------------------------------------- 3. Pressure stand */
function pressure(): Project {
  const b = new B();
  b.d('PWR', 'mains', 0, 0, 'Incoming 120 V')
    .d('CB1', 'mcb-c5-1p', -225, 165, 'Control power').d('PS1', 'ndr-240-24', -175, 165, '24 VDC supply').d('F1', 'fuse-glass-4', -132, 165, 'Controller and I/O').d('F2', 'fuse-glass-4', -122, 165, 'Valve power')
    .d('SR1', 'safety', -92, 165, 'E-stop safety relay').d('SSR1', 'ssr-slim', -60, 165, 'Fill valve driver').d('SSR2', 'ssr-slim', -50, 165, 'Vent valve driver').d('D1', 'diode-tb', -38, 165, 'Fill flyback').d('D2', 'diode-tb', -28, 165, 'Vent flyback')
    .d('NI1', 'crio-9053', -112, 0, 'Controller').s('M1', 'ni-9203', 'NI1', 1, 'Pressure').s('M2', 'ni-9421', 'NI1', 2, 'Status').s('M3', 'ni-9472', 'NI1', 3, 'Outputs')
    .d('TB1', 'tb-10', -190, -160, '+24 V distribution', { jumpers: [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]] }).d('TB2', 'tb-16', -90, -160, '0 V distribution', { jumpers: [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]] }).d('TB3', 'tb-10', 10, -160, 'Field terminals').d('GB1', 'gnd-bar', 110, -165, 'Ground bar')
    .d('ES1', 'estop', 110, 150, 'Emergency stop').d('PB1', 'pb-blue', 0, 150, 'Safety reset').d('PL1', 'pilot-green', 0, 60, 'Safe to approach').d('PL2', 'pilot-red', 110, 60, 'Pressurised')
    .d('SV1', 'valve-nc', -180, 0, 'Fill, fails shut', { proc: 'P1', role: 'fill' }).d('SV2', 'valve-no', -60, 0, 'Vent, fails open', { proc: 'P1', role: 'vent' }).d('PT1', 'xmtr-p', 60, 0, 'Vessel pressure', { proc: 'P1' });
  b.w('14 BK', 'PWR:L1 > CB1:1', 'CB1:2 > PS1:L').w('14 WH', 'PWR:N > PS1:N').w('14 GN/YE', 'PWR:G > GB1:1', 'GB1:2 > PS1:PE', 'GB1:3 > TB2:16B', 'GB1:4 > NI1:PE')
    .w('16 BU', 'PS1:+ > F1:1', 'PS1:+ > F2:1', 'F1:2 > TB1:1A', 'F2:2 > SR1:13', 'SR1:14 > SR1:23', 'SR1:24 > SSR1:+ > SSR2:+').w('16 WH/BU', 'PS1:- > TB2:1A')
    .w('18 BU', 'TB1:1B > NI1:V+', 'TB1:2B > M3:Vsup', 'TB1:3B > SR1:A1', 'TB1:4B > PT1:+', 'SR1:S11 > ES1:1', 'ES1:2 > SR1:S12', 'SR1:S21 > ES1:1b', 'ES1:2b > SR1:S22', 'SR1:S33 > PB1:3', 'PB1:4 > SR1:S34', 'M3:DO0 > SSR1:A1', 'M3:DO1 > SSR2:A1', 'M3:DO2 > PL1:X1', 'M3:DO3 > PL2:X1', 'SSR1:- > D1:K', 'D1:K2 > TB3:1A', 'TB3:1B > SV1:1', 'SSR2:- > D2:K', 'D2:K2 > TB3:3A', 'TB3:3B > SV2:1', 'TB3:5B > PT1:-', 'TB3:5A > M1:AI0', 'SSR2:+ > M2:DI0')
    .w('18 WH/BU', 'TB2:1B > NI1:V-', 'TB2:2B > M3:COM', 'TB2:3B > M2:COM', 'TB2:4B > M1:COM', 'TB2:5B > SR1:A2', 'TB2:6B > SSR1:A2', 'TB2:7B > SSR2:A2', 'TB2:8B > PL1:X2', 'TB2:9B > PL2:X2', 'TB2:10B > SV1:2', 'TB2:11B > SV2:2', 'TB2:12B > D1:A', 'TB2:13B > D2:A');
  const setup = [{ op: 'until', e: 'on("NI1")', s: 5, note: 'cRIO has booted' }, { op: 'act', dev: 'PB1', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB1', v: false }, { op: 'until', e: 'on("SR1")', s: 1, note: 'Safety relay resets' }, { op: 'tag', dev: 'NI1', tag: 'Target psi', v: 60 }, { op: 'tag', dev: 'NI1', tag: 'Run', v: true }] as Project['tests'][0]['steps'];
  return {
    v: 1, name: 'Pressure test stand', desc: 'A proof-pressure rig: the vent valve is normally open, so losing power, losing the controller or hitting the E-stop all dump the vessel.',
    enclosure: { part: 'enc-24x24', rails: [165, 0, -160] }, supply: { vll: 208, hz: 60, isc: 5000, phases: 1 }, ambient: 25, devs: b.devs, wires: b.wires,
    procs: [{ id: 'P1', name: 'Test vessel', kind: 'pressure', p: { supply: 100, kf: 0.12, kv: 1.6, leak: 0.004 } }], ladder: {},
    diagrams: { NI1: [{ name: 'Pressure sequence', target: 'FPGA', ms: 10, nodes: [
      N('pt', 'in', 20, 60, { tag: 'Mod1/AI0' }), N('ok', 'rng', 200, 0, { lo: 3.7, hi: 18.5 }), N('sc', 'scale', 200, 90, { x0: 4, x1: 20, y0: 0, y1: 100 }), N('pi', 'ind', 380, 60, { name: 'Vessel psi', unit: 'psi' }), N('sp', 'ctl', 200, 200, { name: 'Target psi', def: 50, min: 0, max: 90 }),
      N('run', 'btn', 20, 290, { name: 'Run', def: 0 }), N('pw', 'in', 20, 370, { tag: 'Mod2/DI0' }), N('a1', 'and', 200, 310), N('a2', 'and', 380, 270), N('lt', 'lt', 380, 170), N('a3', 'and', 560, 190),
      N('fill', 'out', 740, 170, { tag: 'Mod3/DO0' }), N('vent', 'out', 740, 270, { tag: 'Mod3/DO1' }), N('five', 'num', 380, 380, { v: 5 }), N('gt', 'gt', 560, 340), N('red', 'out', 740, 350, { tag: 'Mod3/DO3' }), N('inv', 'not', 740, 430), N('grn', 'out', 880, 430, { tag: 'Mod3/DO2' }), N('nok', 'not', 380, -20), N('fl', 'led', 560, -20, { name: 'Transmitter fault' })],
      wires: L('pt > ok', 'pt > sc', 'sc > pi', 'run > a1.0', 'pw > a1.1', 'a1 > a2.0', 'ok > a2.1', 'sc > lt.0', 'sp > lt.1', 'lt > a3.0', 'a2 > a3.1', 'a3 > fill', 'a2 > vent', 'sc > gt.0', 'five > gt.1', 'gt > red', 'gt > inv', 'inv > grn', 'ok > nok', 'nok > fl') }] },
    tests: [
      { id: 't1', name: 'Pressurise and hold', steps: [...setup, { op: 'until', e: 'proc("P1") > 59', s: 20, note: 'Reaches 59 psi' }, { op: 'wait', s: 2 }, { op: 'hold', e: 'abs(proc("P1") - 60) < 3', s: 10, note: 'Holds within 3 psi' }, { op: 'check', e: 'state("PL2","on")', note: 'Pressurised light is on' }] },
      { id: 't2', name: 'E-stop dumps the vessel', steps: [...setup, { op: 'until', e: 'proc("P1") > 59', s: 20, note: 'Reaches 59 psi' }, { op: 'force', dev: 'NI1', tag: 'Mod3/DO0', v: 1 }, { op: 'force', dev: 'NI1', tag: 'Mod3/DO1', v: 1 }, { op: 'act', dev: 'ES1', v: true }, { op: 'until', e: 'proc("P1") < 5', s: 3, note: 'Below 5 psi in 3 s with outputs stuck on' }] },
      { id: 't3', name: 'Broken pressure loop aborts', steps: [...setup, { op: 'until', e: 'proc("P1") > 59', s: 20, note: 'Reaches 59 psi' }, { op: 'fault', target: 'PT1', mode: 'open' }, { op: 'until', e: 'proc("P1") < 5', s: 3, note: 'Vents by itself' }, { op: 'check', e: 'tag("NI1","Transmitter fault") == 1', note: 'Fault is shown' }] },
      { id: 't4', name: 'Power loss fails safe', steps: [...setup, { op: 'until', e: 'proc("P1") > 59', s: 20, note: 'Reaches 59 psi' }, { op: 'mains', on: false }, { op: 'until', e: 'proc("P1") < 5', s: 4, note: 'Vents with no power at all' }] },
    ],
    safety: { setup: [...setup, { op: 'until', e: 'proc("P1") > 59', s: 20, note: 'Vessel is at pressure' }], demand: [{ op: 'act', dev: 'ES1', v: true }], safe: 'proc("P1") < 5', within: 3 },
  };
}

/* ------------------------------------------------------ 4. Broken on purpose */
function broken(): Project {
  const p = heater();
  p.name = 'Broken on purpose'; p.desc = 'The heater panel after a rushed Friday. Run the design review, then the dry-run tests, and see how many mistakes you can find before it meets real power.';
  const dev = (id: string) => p.devs.find(d => d.id === id)!, wire = (a: string, b: string) => p.wires.find(w => w.a === a && w.b === b)!;
  dev('CB1').part = 'mcb-c20-1p';
  dev('SSR1').props = { heatsink: 9 }; dev('HTR1').props.wattsIn = 1500;
  Object.assign(wire('TC1:+', 'TB3:8B'), { b: 'TB3:9B' }); Object.assign(wire('TC1:-', 'TB3:9B'), { b: 'TB3:8B' });
  p.wires = p.wires.filter(w => !(w.a === 'GB1:3' && w.b === 'HTR1:PE'));
  Object.assign(wire('D1:K', 'x') ?? {}, {}); Object.assign(wire('K1:A1', 'D1:K'), { b: 'D1:A' }); Object.assign(wire('K1:A2', 'D1:A'), { b: 'D1:K' });
  // E-stop moved into software: the contactor is held in directly and the button only feeds an input.
  p.wires = p.wires.filter(w => !['TB1:6B', 'SR1:14'].includes(w.a));
  p.wires.push({ id: 'W190', a: 'TB1:6B', b: 'K1:A1', awg: 18, color: 'BU' }, { id: 'W191', a: 'SR1:14', b: 'M2:DI1', awg: 18, color: 'GN' }, { id: 'W192', a: 'TB1:7B', b: 'SR1:13', awg: 18, color: 'BU' });
  p.safety!.setup = p.safety!.setup.filter(s => !(s.op === 'until' && s.e.includes('HTR1')));
  return p;
}

/* ------------------------------------------------------------------ 5. Blank */
function blank(): Project {
  const b = new B();
  b.d('PWR', 'mains', 0, 0, 'Incoming supply').d('CB1', 'mcb-c5-1p', -225, 165, 'Control power').d('PS1', 'psa-24-120', -180, 165, '24 VDC supply').d('GB1', 'gnd-bar', 90, -165, 'Ground bar')
    .w('14 BK', 'PWR:L1 > CB1:1', 'CB1:2 > PS1:L').w('14 WH', 'PWR:N > PS1:N').w('14 GN/YE', 'PWR:G > GB1:1', 'GB1:2 > PS1:PE');
  return { v: 1, name: 'New panel', desc: 'An empty enclosure with a breaker and a 24 V supply.', enclosure: { part: 'enc-24x24', rails: [165, 0, -160] }, supply: { vll: 208, hz: 60, isc: 5000, phases: 3 }, ambient: 25, devs: b.devs, wires: b.wires, procs: [], ladder: {}, diagrams: {}, tests: [] };
}

export const EXAMPLES: { id: string; make: () => Project; blurb: string }[] = [
  { id: 'heater', make: heater, blurb: 'NI cRIO-9056, thermocouple, PID, AC solid state relay, safety relay' },
  { id: 'motor', make: motor, blurb: 'CLICK PLC ladder, contactor, overload, three-phase motor' },
  { id: 'pressure', make: pressure, blurb: 'NI cRIO-9053, 4-20 mA loop, DC solid state relays, fail-safe vent' },
  { id: 'broken', make: broken, blurb: 'Seven wiring and sizing mistakes to find' },
  { id: 'blank', make: blank, blurb: 'Breaker, 24 V supply and an empty backplate' },
];

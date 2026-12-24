import type { PartDef } from '../types';
import { col, opt, part, row } from './build';

const CUT = (n: string) => `https://cdn.automationdirect.com/static/specs/cutsheet/${n}_cutsheet.pdf`;
const AD = 'https://cdn.automationdirect.com/static/specs/';
const T = { awg: [22, 12] as [number, number], maxWires: 2 }, OP = { awg: [22, 14] as [number, number], maxWires: 2 };
/** Contacts are [terminal, terminal, type, and the number printed on the block when two blocks share one]. */
const door = (id: string, mfr: string, mpn: string, name: string, look: string, size: [number, number, number], contacts: [string, string, 'no' | 'nc'][], p: Record<string, any> = {}, extra = ''): PartDef => part({
  id, mfr, mpn, name, cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'operator', mount: 'door', look, size,
  terms: contacts.flatMap(([a, b], i) => [{ id: a, x: -6 + (i % 2) * 12, y: 12, z: -45, dir: 'up' as const, ...OP, opt: i > 0, ...(a.length > 1 ? { label: a[0] } : {}) }, { id: b, x: -6 + (i % 2) * 12, y: -12, z: -45, dir: 'down' as const, ...OP, opt: i > 0, ...(b.length > 1 ? { label: b[0] } : {}) }]),
  p: { amps: 10, dcBreak: 1.5, behind: 45, contacts: contacts.map(([a, b, t]) => ({ a, b, t })), ...p }, tMax: 70, prov: 'datasheet', src: CUT(mpn.split(' ')[0]), ...(p.buy ? { buy: p.buy } : {}),
  note: `Contacts switch 10 A at 24 VAC, 6.5 A at 130 VAC, but only 1.5 A at 24 VDC. Good from -25 to +70 °C. It reaches 45 mm behind the door.${extra}`,
});
const pilot = (id: string, mpn: string, c: string, hex: string): PartDef => part({
  id: `pilot-${id}`, mfr: 'AutomationDirect', mpn, name: `22 mm ${c} LED pilot light, 24 VAC/DC`, cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'lamp', mount: 'door', look: 'pilot', size: [30, 40, 53],
  terms: [{ id: 'X1', x: -6, y: 0, z: -35, dir: 'down', ...OP }, { id: 'X2', x: 6, y: 0, z: -35, dir: 'down', ...OP }], p: { volts: 24, wattsIn: 0.62, behind: 39, hex }, tMax: 70, prov: 'datasheet', src: CUT(mpn), note: 'LED lamp, 26 mA. Good from -25 to +70 °C. It reaches 39 mm behind the door.',
});

export const FIELD_PARTS: PartDef[] = [
  door('pb-green', 'AutomationDirect', 'GCX1102', '22 mm green momentary pushbutton, 1 NO', 'pb', [30, 40, 57], [['3', '4', 'no']], { momentary: true, hex: '#1f9a48' }),
  door('pb-red', 'AutomationDirect', 'GCX1101', '22 mm red momentary pushbutton, 1 NC', 'pb', [30, 40, 57], [['1', '2', 'nc']], { momentary: true, hex: '#c9201c' }),
  door('pb-blue', 'AutomationDirect', 'GCX1104', '22 mm blue reset pushbutton, 1 NO', 'pb', [30, 40, 57], [['3', '4', 'no']], { momentary: true, hex: '#1c56c9' }),
  door('sel-2', 'AutomationDirect', 'GCX1300', '22 mm 2-position selector, 1 NO', 'sel', [30, 40, 72], [['3', '4', 'no']]),
  door('estop', 'AutomationDirect', 'GCX1131 + ECX1030-2', '40 mm twist-release E-stop, 2 NC', 'estop', [40, 40, 76], [['1', '2', 'nc'], ['1b', '2b', 'nc']], { buy: [['GCX1131', 1], ['ECX1030-2', 1]] }, ' The button comes with one NC contact; the second comes from an added ECX1030 block, which dual-channel wiring needs. Both blocks are marked 1 and 2, so label the wires.'),
  pilot('green', 'GCX1232-24L', 'green', '#19e36a'), pilot('red', 'GCX1231-24L', 'red', '#ff3b30'), pilot('amber', 'GCX1233-24L', 'yellow', '#ffc21a'),
  part({
    id: 'stack-3', mfr: 'WERMA', mpn: '64924002', name: 'LED stack light, red/yellow/green, 24 VAC/DC', cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'lamp', mount: 'field', look: 'stack', size: [70, 210, 70],
    terms: opt(['R', 'Y', 'G'], row(['C', 'R', 'Y', 'G'], 12, -95, 24, 'down', T)), p: { volts: 24, wattsIn: 0.6, segs: [['R', 'C', 'red'], ['Y', 'C', 'amber'], ['G', 'C', 'green']] }, tMax: 50, prov: 'datasheet', src: `${AD}wermapreassembled.pdf`,
    note: 'IP65. The sheet gives 25 mA, taken here as the draw of each colour. It can gulp up to 500 mA for an instant at switch-on, which is not modelled and is more than some PLC outputs allow. Terminal letters here are ours, not the maker\'s.',
  }),
  part({
    id: 'heater-500', mfr: 'Generic', mpn: 'Cartridge heater, 1/2 x 6 in, 120 V 500 W', name: 'Cartridge heater, 500 W at 120 VAC, in an aluminium block', cat: 'Loads', vendor: 'McMaster-Carr', model: 'heater', mount: 'field', look: 'heater', size: [180, 90, 90],
    terms: row(['1', '2', 'PE'], 22, -25, 40, 'down', { awg: [18, 10], maxWires: 1 }), p: { volts: 120, wattsIn: 500, tBurn: 760 }, prov: 'typical', note: 'A stand-in for the heater in your process: a plain cartridge in an aluminium block. Set its watts and volts to match yours. Heaters are made to order, so no one sheet fits; the burn-out temperature is typical.',
  }),
  part({
    id: 'motor-1hp', mfr: 'IronHorse', mpn: 'MTRP-001-3BD18', name: 'Three-phase induction motor, 1 hp, 1760 rpm, 208-230/460 V', cat: 'Loads', vendor: 'AutomationDirect', model: 'motor', mount: 'field', look: 'motor', size: [315, 188, 225],
    terms: row(['T1', 'T2', 'T3', 'PE'], 16, 40, 70, 'down', { awg: [18, 10], maxWires: 1 }), p: { hp: 1, volts: 208, fla: 3.54, lra: 7.9, poles: 4, load: 0.75, inertia: 0.00451, sf: 1.15 }, tMax: 40, prov: 'datasheet', src: 'https://cdn.automationdirect.com/static/manuals/ironhorsemanual/ironhorsem.pdf',
    note: 'The manual gives 3.2 A full load and 31 A locked rotor at 230 V, 1760 rpm, 85 % efficiency and a rotor of 0.107 lb·ft². The figures here are worked out for 208 V from those: 3.54 A for the same power, and 28 A locked rotor. That is almost 8 times full load, so a breaker that trips early will not let it start. The split between its inside resistances is typical.',
  }),
  ...([['valve-nc', false, 'normally closed', 'NS711YH16C9DG1', 100.8, 8], ['valve-no', true, 'normally open', 'NS712YH16C9DG1', 104.4, 7]] as const).map(([id, no, txt, mpn, h, pMin]) => part({
    id, mfr: 'GC Valves', mpn, name: `Solenoid valve for water, 1/2 in, 24 VDC 9 W, ${txt}`, cat: 'Loads', vendor: 'AutomationDirect', model: 'valve', mount: 'field', look: 'valve', size: [48, h, 66.6],
    terms: opt(['PE'], row(['1', '2', 'PE'], 14, 40, 26, 'up', { awg: [22, 14], maxWires: 1 })), p: { coil: 'dc', coilV: 24, coilW: 9, coilTau: 0.025, tOn: 95, tOff: 95, pick: 0.7, drop: 0.12, no, cv: 4.3, pMin, pMax: 150 }, tMax: 50, prov: 'datasheet', src: `${AD}gcwv71.pdf`,
    note: `Flow coefficient Cv 4.3. It is worked by the line pressure, so it needs at least ${pMin} psi across it to move, and takes 150 psi at most. The sheet gives 38 to 150 ms to respond without saying which way, so the middle is used both ways. Coil inductance, pull-in and drop-out are typical.`,
  })),
  part({
    id: 'valve-air', mfr: 'NITRA', mpn: 'AVS-5211-24D', name: 'Air valve for a cylinder, 5-port 2-position, spring return, 24 VDC 3 W', cat: 'Loads', vendor: 'AutomationDirect', model: 'valve', mount: 'field', look: 'valve', size: [22, 117.1, 66.7],
    terms: row(['1', '2'], 11, 40, 26, 'up', { awg: [22, 16], maxWires: 1 }), p: { coil: 'dc', coilV: 24, coilW: 3, coilTau: 0.015, tOn: 50, tOff: 50, pick: 0.7, drop: 0.12, no: false, cv: 0.78, pMin: 20, pMax: 115, air: true }, tMax: 60, prov: 'datasheet', src: CUT('AVS-5211-24D'),
    note: 'Sends air to one end of a cylinder and lets it out of the other. Without power a spring puts it back. Flow coefficient Cv 0.78, 20 to 115 psi. Check it is still sold: its cut sheet is from June 2026, but the current family sheet leaves it out and marks its 1/4 in sister as retired. The 50 ms is that sister\'s "min response". The size was read off the drawing. Coil inductance, pull-in and drop-out are typical.',
  }),
  part({
    id: 'load-24', mfr: 'Generic', mpn: 'Panel load, 24 VDC 12 W', name: 'Generic 24 VDC load (HMI, switch, camera)', cat: 'Loads', vendor: '-', model: 'load', mount: 'din', look: 'box', size: [50, 90, 60],
    terms: row(['+', '-'], 14, -38, 4, 'down', T), p: { volts: 24, wattsIn: 12, polarised: true }, tMax: 50, prov: 'typical', note: 'Stands for whatever else hangs on 24 V. Set its watts to match. As a real example, the C-more EA9-RHMI is 12 W, 42.5 x 135 x 109.5 mm on a DIN rail, and good to 50 °C.',
  }),
  /* ---- Sensors ---- */
  part({
    id: 'switch-no', mfr: 'Generic', mpn: 'Field switch, 1 NO dry contact', name: 'Limit, float or pressure switch, 1 NO dry contact', cat: 'Sensors', vendor: 'AutomationDirect, McMaster-Carr', model: 'operator', mount: 'field', look: 'limit', size: [40, 80, 40],
    terms: col(['3', '4'], 12, 0, 14, 'down', T, -10), p: { amps: 3, dcBreak: 2, contacts: [{ a: '3', b: '4', t: 'no' }] }, prov: 'typical', src: `${AD}prosensemps25switches.pdf`, note: 'Stands for a limit, float or pressure switch. Its contact rating, 3 A at 125 VAC and 2 A at 30 VDC, is from a real one: the ProSense MPS25-1C-D100A pressure switch, 10 to 100 psi.',
  }),
  part({
    id: 'tc-k', mfr: 'ProSense', mpn: 'THMK-C06-01', name: 'Type K thermocouple probe with head, 1/4 x 6 in, ungrounded', cat: 'Sensors', vendor: 'AutomationDirect', model: 'tc', mount: 'field', look: 'probe', size: [50, 60, 40],
    terms: row(['+', '-'], 16, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: { tc: 'K', tau: 2.9 }, prov: 'datasheet', src: `${AD}psthermoprobech.pdf`, note: 'Good to ±2.2 °C or 0.75 %, whichever is more, up to 927 °C. 2.9 s to follow 63 % of a step from 25 to 77 °C. Yellow is +, red is -. Voltage from the NIST ITS-90 type K polynomials. Drawn small: the real one is 289 mm long with a 95 mm head.',
  }),
  part({
    id: 'rtd-100', mfr: 'ProSense', mpn: 'RTD0100-10-010-H', name: 'Pt100 RTD probe, 4-wire, class A, 10 x 160 mm', cat: 'Sensors', vendor: 'AutomationDirect', model: 'rtd', mount: 'field', look: 'probe', size: [60, 60, 40],
    terms: row(['A', 'A2', 'B2', 'B'], 12, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: { tau: 1.4 }, prov: 'datasheet', src: `${AD}prosensertd.pdf`, note: 'Class A: ±(0.15 + 0.002 t) °C, from -40 to +150 °C. Half of a step in 1 s and 90 % in 3 s, in moving water. It ends in a four-pin M12 plug; check which pins pair up on its drawing. Drawn small.',
  }),
  part({
    id: 'rtd-100-3', mfr: 'ProSense', mpn: 'RTD1-C06-01', name: 'Pt100 RTD probe with head, 3-wire, class A, 1/4 x 6 in', cat: 'Sensors', vendor: 'AutomationDirect', model: 'rtd', mount: 'field', look: 'probe', size: [60, 60, 40],
    terms: row(['A', 'B2', 'B'], 12, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: { tau: 7 }, prov: 'datasheet', src: `${AD}psrtdprobech.pdf`, note: 'Class A: ±(0.15 + 0.002 t) °C, from -50 to +300 °C. 7 s to follow 63 % of a step from 25 to 77 °C. One white lead, two red. Push it in at least 76 mm. Drawn small.',
  }),
  part({
    id: 'xmtr-p', mfr: 'ProSense', mpn: 'SPT25-20-0100A', name: 'Loop-powered pressure transmitter, 0-100 psi, 4-20 mA', cat: 'Sensors', vendor: 'AutomationDirect', model: 'xmtr', mount: 'field', look: 'xmtr', size: [27, 80, 27],
    terms: row(['+', '-'], 10, 34, 10, 'up', { awg: [24, 16], maxWires: 1 }), p: { lo: 0, hi: 100, vMinLoop: 9, unit: 'psi' }, tMax: 80, prov: 'datasheet', src: `${AD}prosensespt25transmitters.pdf`, note: '±0.5 % of range, answers within 1 ms. Needs 9 to 36 V across it, so a 24 V loop drives up to 681 Ω. Red is +, black is the output; earth the bare shield at one end. What it reads above 100 psi is not in the sheet, so it stops at 20.5 mA here.',
  }),
  ...(['pnp', 'npn'] as const).map(o => part({
    id: `prox-${o}`, mfr: 'ProSense', mpn: o === 'pnp' ? 'PBM6-AP-1A' : 'PBM6-AN-1A', name: `M12 proximity sensor, 2 mm, ${o.toUpperCase()} (${o === 'pnp' ? 'sourcing' : 'sinking'})`, cat: 'Sensors', vendor: 'AutomationDirect', model: 'prox', mount: 'field', look: 'prox', size: [40, 50, 40],
    terms: row(['BN', 'BK', 'BU'], 12, -20, 12, 'down', { awg: [24, 16], maxWires: 1 }), p: { out: o, imax: 0.2, range: 2 }, tMax: 70, prov: 'datasheet', src: `${AD}prosensebasicm12.pdf`, note: 'Sees steel within 2 mm, up to 1000 times a second. 10 to 30 VDC, 200 mA, and its output protects itself. The sheet prints 10 mA of leakage, which looks like a misprint, so a usual figure is used.',
  })),
  part({
    id: 'tstat', mfr: 'Generic', mpn: 'High-limit thermostat, NC, manual reset', name: 'High-limit switch, opens on over-temperature, manual reset', cat: 'Safety', vendor: 'McMaster-Carr', model: 'procsw', mount: 'field', look: 'tstat', size: [50, 50, 35],
    terms: row(['1', '2'], 18, -18, 14, 'down', { awg: [20, 12], maxWires: 1 }), p: { trip: 230, hyst: 15, manual: true, ct: 'nc', amps: 10 }, prov: 'typical', note: 'A stand-in: we found no current manual-reset limit whose sheet could be opened. Order one listed as a high limit, set above your process and below what it can stand. The Stego 111009-00 is not one: it resets itself and stops at 60 °C.',
  }),
  part({
    id: 'limit', mfr: 'Comepi', mpn: 'SP2K61W02', name: 'Guard door safety switch, hinge lever, 2 NC positive opening', cat: 'Safety', vendor: 'AutomationDirect', model: 'operator', mount: 'field', look: 'limit', size: [30, 80, 43],
    terms: col(['1', '2', '3', '4'], 9, 0, 14, 'down', { awg: [18, 14], maxWires: 2 }, -10).map((t, i) => ({ ...t, label: ['11', '12', '21', '22'][i], ...(i > 1 ? { opt: true } : {}) })), p: { amps: 10, dcBreak: 2.8, contacts: [{ a: '1', b: '2', t: 'nc' }, { a: '3', b: '4', t: 'nc' }] }, tMax: 70, prov: 'datasheet', src: `${AD}comepisafetyswitches.pdf`, note: 'Contacts 11-12 and 21-22 are forced apart by the lever, 10 A, or 2.8 A at 24 VDC (DC-13). They start to open at 5° and are sure to be open at 30°. Fuse with 10 A gG. The title on one drawing says 1 NO + 1 NC; the sheet and the cut sheet say 2 NC, so check the one you get. Drawn without its 157 mm lever.',
  }),
];

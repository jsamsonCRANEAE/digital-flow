import type { PartDef } from '../types';
import { col, opt, part, row } from './build';

const CUT = (n: string) => `https://cdn.automationdirect.com/static/specs/cutsheet/${n}_cutsheet.pdf`;
const T = { awg: [22, 12] as [number, number], maxWires: 2 };
const door = (id: string, mfr: string, mpn: string, name: string, look: string, contacts: [string, string, 'no' | 'nc'][], p: Record<string, any> = {}, extra = ''): PartDef => part({
  id, mfr, mpn, name, cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'operator', mount: 'door', look, size: look === 'estop' ? [60, 60, 70] : [30, 30, 60],
  terms: contacts.flatMap(([a, b], i) => [{ id: a, x: -6 + (i % 2) * 12, y: 12, z: -45, dir: 'up' as const, ...T, opt: i > 0 }, { id: b, x: -6 + (i % 2) * 12, y: -12, z: -45, dir: 'down' as const, ...T, opt: i > 0 }]),
  p: { amps: 10, dcBreak: 1.5, contacts: contacts.map(([a, b, t]) => ({ a, b, t })), ...p }, tMax: 70, prov: 'datasheet', src: CUT(mpn.split(' ')[0]), ...(p.buy ? { buy: p.buy } : {}),
  note: `Contacts switch 10 A at 24 VAC, 6.5 A at 130 VAC, but only 1.5 A at 24 VDC.${extra} Temperature limit is typical.`,
});
const pilot = (id: string, mpn: string, c: string, hex: string): PartDef => part({
  id: `pilot-${id}`, mfr: 'AutomationDirect', mpn, name: `22 mm ${c} LED pilot light, 24 VAC/DC`, cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'lamp', mount: 'door', look: 'pilot', size: [30, 30, 50],
  terms: [{ id: 'X1', x: -6, y: 0, z: -35, dir: 'down', ...T }, { id: 'X2', x: 6, y: 0, z: -35, dir: 'down', ...T }], p: { volts: 24, wattsIn: 0.62, hex }, tMax: 60, prov: 'datasheet', src: CUT(mpn), note: 'LED lamp, 26 mA. Temperature limit is typical.',
});

export const FIELD_PARTS: PartDef[] = [
  door('pb-green', 'AutomationDirect', 'GCX1102', '22 mm green momentary pushbutton, 1 NO', 'pb', [['3', '4', 'no']], { momentary: true, hex: '#1f9a48' }),
  door('pb-red', 'AutomationDirect', 'GCX1101', '22 mm red momentary pushbutton, 1 NC', 'pb', [['1', '2', 'nc']], { momentary: true, hex: '#c9201c', buy: [['GCX1101', 1], ['ECX1030-2', 1]] }),
  door('pb-blue', 'AutomationDirect', 'GCX1104', '22 mm blue reset pushbutton, 1 NO', 'pb', [['3', '4', 'no']], { momentary: true, hex: '#1c56c9' }),
  door('sel-2', 'AutomationDirect', 'GCX1300', '22 mm 2-position selector, 1 NO', 'sel', [['3', '4', 'no']]),
  door('estop', 'AutomationDirect', 'GCX1131 + ECX1030-2', '40 mm twist-release E-stop, 2 NC', 'estop', [['1', '2', 'nc'], ['3', '4', 'nc']], { buy: [['GCX1131', 1], ['ECX1030-2', 1]] }, ' The button comes with one NC contact; the second comes from an added ECX1030 block, which dual-channel wiring needs.'),
  pilot('green', 'GCX1232-24L', 'green', '#19e36a'), pilot('red', 'GCX1231-24L', 'red', '#ff3b30'), pilot('amber', 'GCX1233-24L', 'yellow', '#ffc21a'),
  part({
    id: 'stack-3', mfr: 'Generic', mpn: 'Stack light, 3-tier 24 VDC', name: 'Stack light, red/amber/green, 24 VDC', cat: 'Operators and lights', vendor: 'AutomationDirect', model: 'lamp', mount: 'field', look: 'stack', size: [60, 220, 60],
    terms: opt(['R', 'Y', 'G'], row(['C', 'R', 'Y', 'G'], 12, -100, 24, 'down', T)), p: { volts: 24, wattsIn: 1.5, segs: [['R', 'C', 'red'], ['Y', 'C', 'amber'], ['G', 'C', 'green']] }, tMax: 50, prov: 'typical',
  }),
  part({
    id: 'heater-500', mfr: 'Generic', mpn: 'Cartridge heater, 1/2 x 6 in, 120 V 500 W', name: 'Cartridge heater, 500 W at 120 VAC, in an aluminium block', cat: 'Loads', vendor: 'McMaster-Carr', model: 'heater', mount: 'field', look: 'heater', size: [180, 90, 90],
    terms: row(['1', '2', 'PE'], 22, -25, 40, 'down', { awg: [18, 10], maxWires: 1 }), p: { volts: 120, wattsIn: 500, tBurn: 760 }, prov: 'typical',
  }),
  part({
    id: 'motor-1hp', mfr: 'Generic', mpn: '1 hp TEFC, 208 V 3-phase, 4-pole', name: 'Three-phase induction motor, 1 hp, 1750 rpm', cat: 'Loads', vendor: 'AutomationDirect, McMaster-Carr', model: 'motor', mount: 'field', look: 'motor', size: [260, 180, 170],
    terms: row(['T1', 'T2', 'T3', 'PE'], 16, 40, 70, 'down', { awg: [18, 10], maxWires: 1 }), p: { hp: 1, volts: 208, fla: 3.6, lra: 6.5, poles: 4, load: 0.75 }, tMax: 40, prov: 'typical',
  }),
  ...([['valve-nc', false, 'normally closed'], ['valve-no', true, 'normally open']] as const).map(([id, no, txt]) => part({
    id, mfr: 'Generic', mpn: `2-way solenoid valve, 24 VDC, ${txt}`, name: `Solenoid valve, 24 VDC 10 W, ${txt}`, cat: 'Loads', vendor: 'McMaster-Carr, AutomationDirect', model: 'valve', mount: 'field', look: 'valve', size: [70, 110, 60],
    terms: opt(['PE'], row(['1', '2', 'PE'], 14, 40, 26, 'up', { awg: [22, 14], maxWires: 1 })), p: { coil: 'dc', coilV: 24, coilW: 10, coilTau: 0.025, tOn: 25, tOff: 30, pick: 0.7, drop: 0.12, no }, tMax: 50, prov: 'typical',
  })),
  part({
    id: 'load-24', mfr: 'Generic', mpn: 'Panel load, 24 VDC 12 W', name: 'Generic 24 VDC load (HMI, switch, camera)', cat: 'Loads', vendor: '-', model: 'load', mount: 'din', look: 'box', size: [50, 90, 60],
    terms: row(['+', '-'], 14, -38, 4, 'down', T), p: { volts: 24, wattsIn: 12, polarised: true }, tMax: 60, prov: 'typical',
  }),
  /* ---- Sensors ---- */
  part({
    id: 'switch-no', mfr: 'Generic', mpn: 'Field switch, 1 NO dry contact', name: 'Limit, float or pressure switch, 1 NO dry contact', cat: 'Sensors', vendor: 'AutomationDirect, McMaster-Carr', model: 'operator', mount: 'field', look: 'limit', size: [40, 80, 40],
    terms: col(['3', '4'], 12, 0, 14, 'down', T, -10), p: { contacts: [{ a: '3', b: '4', t: 'no' }] }, prov: 'typical',
  }),
  part({
    id: 'tc-k', mfr: 'Generic', mpn: 'Type K probe, ungrounded', name: 'Type K thermocouple probe', cat: 'Sensors', vendor: 'McMaster-Carr, AutomationDirect', model: 'tc', mount: 'field', look: 'probe', size: [50, 60, 40],
    terms: row(['+', '-'], 16, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: { tc: 'K' }, prov: 'typical', note: 'EMF from the NIST ITS-90 type K polynomials.',
  }),
  part({
    id: 'rtd-100', mfr: 'Generic', mpn: 'Pt100 probe, 4-wire', name: 'Pt100 RTD probe, 4-wire, IEC 60751', cat: 'Sensors', vendor: 'McMaster-Carr', model: 'rtd', mount: 'field', look: 'probe', size: [60, 60, 40],
    terms: row(['A', 'A2', 'B2', 'B'], 12, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: {}, prov: 'typical',
  }),
  part({
    id: 'rtd-100-3', mfr: 'Generic', mpn: 'Pt100 probe, 3-wire', name: 'Pt100 RTD probe, 3-wire, IEC 60751', cat: 'Sensors', vendor: 'McMaster-Carr', model: 'rtd', mount: 'field', look: 'probe', size: [60, 60, 40],
    terms: row(['A', 'B2', 'B'], 12, -22, 14, 'down', { awg: [24, 16], maxWires: 1 }), p: {}, prov: 'typical',
  }),
  part({
    id: 'xmtr-p', mfr: 'Generic', mpn: 'Pressure transmitter, 0-100 psi, 4-20 mA', name: 'Loop-powered pressure transmitter, 0-100 psi', cat: 'Sensors', vendor: 'AutomationDirect, McMaster-Carr', model: 'xmtr', mount: 'field', look: 'xmtr', size: [40, 80, 40],
    terms: row(['+', '-'], 14, 34, 12, 'up', { awg: [24, 16], maxWires: 1 }), p: { lo: 0, hi: 100, vMinLoop: 10, unit: 'psi' }, tMax: 80, prov: 'typical',
  }),
  ...(['pnp', 'npn'] as const).map(o => part({
    id: `prox-${o}`, mfr: 'Generic', mpn: `M12 inductive, ${o.toUpperCase()} NO, 10-30 VDC`, name: `M12 proximity sensor, ${o.toUpperCase()} (${o === 'pnp' ? 'sourcing' : 'sinking'})`, cat: 'Sensors', vendor: 'AutomationDirect, DigiKey', model: 'prox', mount: 'field', look: 'prox', size: [40, 50, 40],
    terms: row(['BN', 'BK', 'BU'], 12, -20, 12, 'down', { awg: [24, 16], maxWires: 1 }), p: { out: o, imax: 0.2 }, tMax: 70, prov: 'typical',
  })),
  part({
    id: 'tstat', mfr: 'Generic', mpn: 'High-limit thermostat, NC, manual reset', name: 'High-limit switch, opens on over-temperature, manual reset', cat: 'Safety', vendor: 'McMaster-Carr', model: 'procsw', mount: 'field', look: 'tstat', size: [50, 50, 35],
    terms: row(['1', '2'], 18, -18, 14, 'down', { awg: [20, 12], maxWires: 1 }), p: { trip: 230, hyst: 15, manual: true, ct: 'nc', amps: 10 }, prov: 'typical',
  }),
  part({
    id: 'limit', mfr: 'Generic', mpn: 'Interlock switch, 2 NC', name: 'Guard door interlock switch, 2 NC', cat: 'Safety', vendor: 'AutomationDirect', model: 'operator', mount: 'field', look: 'limit', size: [40, 80, 40],
    terms: col(['1', '2', '3', '4'], 9, 0, 14, 'down', T, -10).map(t => (+t.id > 2 ? { ...t, opt: true } : t)), p: { contacts: [{ a: '1', b: '2', t: 'nc' }, { a: '3', b: '4', t: 'nc' }] }, prov: 'typical',
  }),
];

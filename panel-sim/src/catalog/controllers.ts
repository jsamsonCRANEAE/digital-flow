import type { PartDef } from '../types';
import { col, opt, part, row, seq } from './build';

const NI = 'https://www.ni.com/docs/en-US/bundle/';
const AD = 'https://cdn.automationdirect.com/static/specs/';
const pad = (n: number) => String(n).padStart(2, '0');

/* ---------------- NI CompactRIO ---------------- */
const crio = (mpn: string, slots: number, w: number, wattsIn: number, name: string): PartDef => part({
  id: mpn.toLowerCase(), mfr: 'NI', mpn, name, cat: 'Controllers', vendor: 'NI', model: 'ctrl', mount: 'din', look: 'crio',
  size: [w, 88.1, 109],
  terms: opt(['V2', 'C2'], col(['V+', 'V-', 'V2', 'C2'], 6, -w / 2 + 9, 1, 'down', { awg: [24, 12], maxWires: 1 }, -14)),
  p: { kind: 'crio', slots, pitch: 22.9, slot0: w / 2 - slots * 22.9 + 7, vMin: 9, vMax: 30, wattsIn, bootS: 1.5, points: [], idleW: 0, ties: [['V-', 'C2']] },
  tMax: 70, prov: 'typical', src: `${NI}${mpn.toLowerCase()}-specs/page/specs.html`,
});

const cmod = (mpn: string, name: string, pins: string[], optional: string[], p: Record<string, any>): PartDef => part({
  id: mpn.toLowerCase().replace(' ', '-'), mfr: 'NI', mpn, name, cat: 'C Series modules', vendor: 'NI', model: 'io', mount: 'slot', look: 'cmod',
  size: [22.5, 88, 71], terms: opt(optional, col(pins, 5.6, 0, 9, 'down', { awg: [24, 14], maxWires: 1 }, 2)),
  p: { idleW: 0.5, ...p }, tMax: 70, prov: 'typical', src: `${NI}${mpn.toLowerCase().replace(' ', '-')}-specs/page/specs.html`,
});

export const NI_PARTS: PartDef[] = [
  crio('cRIO-9056', 8, 219.5, 18, 'CompactRIO controller, 8 slots, 1.33 GHz dual-core, Artix-7 75T FPGA'),
  crio('cRIO-9053', 4, 128, 14, 'CompactRIO controller, 4 slots, 1.30 GHz dual-core, Artix-7 50T FPGA'),
  cmod('NI 9421', '8-ch 24 V sinking digital input, 100 µs', [...seq('DI', 8), 'NC', 'COM'], [...seq('DI', 8), 'NC'], {
    io: 'di', sink: true, points: seq('DI', 8).map(a => ({ tag: a, t: 'di', a, c: 'COM', r: 6000, von: 11, voff: 5, vmax: 40, ms: 0.1 })),
  }),
  cmod('NI 9472', '8-ch 24 V sourcing digital output, 0.75 A, 100 µs', [...seq('DO', 8), 'Vsup', 'COM'], seq('DO', 8), {
    io: 'do', points: seq('DO', 8).map(a => ({ tag: a, t: 'dosrc', a, s: 'Vsup', c: 'COM', ron: 0.16, imax: 0.75, trip: 1.5, vclamp: 54, eas: 100, ms: 0.1 })),
  }),
  cmod('NI 9482', '4-ch SPST relay output', ['CH0a', 'CH0b', 'CH1a', 'CH1b', 'CH2a', 'CH2b', 'CH3a', 'CH3b', 'NC1', 'NC2'], ['CH0a', 'CH0b', 'CH1a', 'CH1b', 'CH2a', 'CH2b', 'CH3a', 'CH3b', 'NC1', 'NC2'], {
    io: 'do', points: [0, 1, 2, 3].map(i => ({ tag: `CH${i}`, t: 'rly', a: `CH${i}a`, c: `CH${i}b`, amps: 1.5, ms: 1000 })),
  }),
  cmod('NI 9201', '8-ch ±10 V analog input, 12-bit', [...seq('AI', 8), 'NC', 'COM'], [...seq('AI', 8), 'NC'], {
    io: 'ai', points: seq('AI', 8).map(a => ({ tag: a, t: 'aiv', a, c: 'COM', range: 10, r: 1e6, vmax: 100, bits: 12 })),
  }),
  cmod('NI 9203', '8-ch ±20 mA analog input, 16-bit', [...seq('AI', 8), 'Vsup', 'COM'], [...seq('AI', 8), 'Vsup'], {
    io: 'ai', points: seq('AI', 8).map(a => ({ tag: a, t: 'aii', a, c: 'COM', r: 85, imax: 100, bits: 16 })),
  }),
  cmod('NI 9211', '4-ch thermocouple input, 24-bit, ±80 mV', ['TC0+', 'TC0-', 'TC1+', 'TC1-', 'TC2+', 'TC2-', 'TC3+', 'TC3-', 'NC', 'COM'], ['TC0+', 'TC0-', 'TC1+', 'TC1-', 'TC2+', 'TC2-', 'TC3+', 'TC3-', 'NC', 'COM'], {
    io: 'ai', tc0: 'K', points: [0, 1, 2, 3].map(i => ({ tag: `TC${i}`, t: 'tc', a: `TC${i}+`, c: `TC${i}-` })),
  }),
  cmod('NI 9217', '4-ch Pt100 RTD input, 24-bit', ['EX0', 'RTD0+', 'RTD0-', 'COM0', 'EX1', 'RTD1+', 'RTD1-', 'COM1'], ['EX0', 'RTD0+', 'RTD0-', 'COM0', 'EX1', 'RTD1+', 'RTD1-', 'COM1'], {
    io: 'ai', points: [0, 1].map(i => ({ tag: `RTD${i}`, t: 'rtd', ex: `EX${i}`, a: `RTD${i}+`, b: `RTD${i}-`, c: `COM${i}`, ma: 1 })),
  }),
  cmod('NI 9263', '4-ch ±10 V analog output, 16-bit', ['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3', 'NC1', 'NC2'], ['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3', 'NC1', 'NC2'], {
    io: 'ao', ties: [['COM0', 'COM1'], ['COM1', 'COM2'], ['COM2', 'COM3']], points: [0, 1, 2, 3].map(i => ({ tag: `AO${i}`, t: 'aov', a: `AO${i}`, c: `COM${i}`, lo: -10, hi: 10, imax: 0.001 })),
  }),
  cmod('NI 9265', '4-ch 0-20 mA analog output, 16-bit', ['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3', 'Vsup', 'COM'], ['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3'], {
    io: 'ao', ties: [['COM0', 'COM'], ['COM1', 'COM'], ['COM2', 'COM'], ['COM3', 'COM']], points: [0, 1, 2, 3].map(i => ({ tag: `AO${i}`, t: 'aoi', a: `AO${i}`, s: 'Vsup', c: 'COM' })),
  }),
  cmod('NI 9401', '8-ch 5 V TTL digital I/O', [...seq('DIO', 8), 'NC', 'COM'], [...seq('DIO', 8), 'NC', 'COM'], {
    io: 'ttl', points: seq('DIO', 8).map((a, i) => ({ tag: a, t: 'ttl', a, c: 'COM', dir: i < 4 ? 'in' : 'out', imax: 0.002 })),
  }),
];

/* ---------------- AutomationDirect CLICK ---------------- */
const di = (tag: string, a: string, c: string) => ({ tag, t: 'di', a, c, r: 5300, von: 19, voff: 7, vmax: 26.4, bi: true, ms: 3 });
const plcx = (mpn: string, name: string, top: string[], bot: string[], w: number, p: Record<string, any>): PartDef => part({
  id: mpn.toLowerCase(), mfr: 'AutomationDirect', mpn, name, cat: 'PLC', vendor: 'AutomationDirect', model: 'io', mount: 'slot', look: 'plcx',
  size: [w, 85, 77], terms: [...row(top, 4.2, 26, 8, 'up', { opt: true, awg: [28, 16] }), ...row(bot, 4.2, -26, 8, 'down', { opt: true, awg: [28, 16] })],
  p: { idleW: 0.6, ...p }, tMax: 55, prov: 'typical', src: `${AD}c0modules.pdf`,
});

export const PLC_PARTS: PartDef[] = [
  part({
    id: 'c0-11dd1e-d', mfr: 'AutomationDirect', mpn: 'C0-11DD1E-D', name: 'CLICK Ethernet PLC, 8 DC in, 6 sinking DC out', cat: 'PLC', vendor: 'AutomationDirect',
    model: 'ctrl', mount: 'din', look: 'plc', size: [70, 85, 77],
    terms: [...row(['V+', 'V-'], 6, -36, 6, 'down', { awg: [24, 14] }, -26), ...opt(['X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8'], row(['C1', ...seq('X', 4, 1), 'C2', ...seq('X', 4, 5)], 5, 30, 8, 'up', { awg: [28, 16] }, 8)), ...opt(['Y1', 'Y2', 'Y3', 'Y4', 'Y5', 'Y6'], row(['C3', ...seq('Y', 6, 1), 'V'], 5, -26, 8, 'down', { awg: [28, 16] }, 12))],
    p: {
      kind: 'plc', vMin: 20, vMax: 28, wattsIn: 3.4, bootS: 1, scanMs: 4, idleW: 0,
      points: [...[1, 2, 3, 4].map(i => di(`X0${pad(i)}`, `X${i}`, 'C1')), ...[5, 6, 7, 8].map(i => di(`X0${pad(i)}`, `X${i}`, 'C2')),
        ...[1, 2, 3, 4, 5, 6].map(i => ({ tag: `Y0${pad(i)}`, t: 'dosink', a: `Y${i}`, c: 'C3', ron: 0.5, imax: 0.1, trip: 1.5, vclamp: 45, eas: 5, ms: 0.5 }))],
    },
    tMax: 55, prov: 'typical', src: `${AD}c0plcs.pdf`,
  }),
  plcx('C0-08ND3', '8-pt 12-24 VDC input, sink/source', ['C1', 'X1', 'X2', 'X3', 'X4'], ['C2', 'X5', 'X6', 'X7', 'X8'], 26, {
    io: 'di', points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => di(`X0${pad(i)}`, `X${i}`, i < 5 ? 'C1' : 'C2')),
  }),
  plcx('C0-08TR', '8-pt relay output, 1 A', ['C1', 'Y1', 'Y2', 'Y3', 'Y4'], ['C2', 'Y5', 'Y6', 'Y7', 'Y8'], 26, {
    io: 'do', points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({ tag: `Y0${pad(i)}`, t: 'rly', a: `Y${i}`, c: i < 5 ? 'C1' : 'C2', amps: 1, ms: 15 })),
  }),
  plcx('C0-04AD-1', '4-ch 0-20 mA analog input, 13-bit', ['AI1', 'AI2', 'AI3', 'AI4'], ['COM', 'P24V', 'P0V'], 26, {
    io: 'ai', points: [1, 2, 3, 4].map(i => ({ tag: `AI0${pad(i)}`, t: 'aii', a: `AI${i}`, c: 'COM', r: 124, imax: 50, bits: 14 })),
  }),
  plcx('C0-04THM', '4-ch thermocouple input', ['TC1+', 'TC1-', 'TC2+', 'TC2-'], ['TC3+', 'TC3-', 'TC4+', 'TC4-'], 26, {
    io: 'ai', tc0: 'K', points: [1, 2, 3, 4].map(i => ({ tag: `AI0${pad(i)}`, t: 'tc', a: `TC${i}+`, c: `TC${i}-` })),
  }),
];

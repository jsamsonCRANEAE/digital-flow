import type { PartDef, TermDef } from '../types';
import { col, opt, part, relabel, row, seq } from './build';

const NI = 'https://download.ni.com/support/manuals/', NIW = 'https://docs-be.ni.com/bundle/';
const CLICK = 'https://cdn.automationdirect.com/static/manuals/c0userm/ch2.pdf';
const pad = (n: number) => String(n).padStart(2, '0');

/* ---------------- NI CompactRIO ---------------- */
const crio = (mpn: string, slots: number, w: number, name: string): PartDef => part({
  id: mpn.toLowerCase(), mfr: 'NI', mpn, name, cat: 'Controllers', vendor: 'NI', model: 'ctrl', mount: 'din', look: 'crio',
  size: [w, 89.6, 77.9], gap: [25.4, 25.4],
  terms: [...relabel({ 'V+': 'V', 'V-': 'C' }, col(['V+', 'V-'], 3.5, -w / 2 + 19.45, 1, 'down', { awg: [20, 14], maxWires: 1 }, -25.75)), { id: 'PE', x: -w / 2 + 4.85, y: -39.95, z: -20, dir: 'down', awg: [16, 10], maxWires: 1, label: 'ground screw' }],
  p: { kind: 'crio', slots, pitch: 26.8, slot0: +(w / 2 - slots * 26.8 - 6.1).toFixed(2), vMin: 9, vMax: 30, wattsIn: 30, bootS: 1.5, points: [], idleW: 0 },
  tMax: 45, prov: 'datasheet', src: `${NIW}${mpn.toLowerCase()}-specs`,
  note: '9 to 30 VDC, and safe against a reversed supply. 30 W is NI\'s maximum for a fully loaded system, used here as the worst case; standby is 3.4 W and NI recommends a 60 W supply. The 55 °C limit holds only when it is bolted flat to a metal panel; on a DIN rail NI takes 10 °C off, so 45 °C is used. Leave 25.4 mm on every side. The ground screw takes a ring lug on 16 AWG or thicker, 0.5 N·m. The start-up time is shortened. How far the modules stand out is read off the drawing.',
});

const cmod = (mpn: string, name: string, doc: string, terms: TermDef[], p: Record<string, any>, note: string): PartDef => part({
  id: mpn.toLowerCase().replace(' ', '-'), mfr: 'NI', mpn, name, cat: 'C Series modules', vendor: 'NI', model: 'io', mount: 'slot', look: 'cmod',
  size: [22.86, 88, 71], terms, p: { idleW: 0.5, ...p }, tMax: 70, prov: 'datasheet', src: doc.startsWith('http') ? doc : `${NI}${doc}.pdf`, note,
});
/** Front connector, pin 0 at the top, placed as on NI's drawings: ten screws at 5.08 mm, or sixteen at 3.81 mm. Every pin may stay empty unless it is in `need`. */
const pins = (ids: string[], need: string[] = [], awg: [number, number] = [26, 14]) => opt(ids.filter(x => !need.includes(x)), ids.length > 10 ? col(ids, 3.81, -2.92, 9, 'down', { awg, maxWires: 1 }, -0.25) : col(ids, 5.08, -2.05, 9, 'down', { awg, maxWires: 1 }, -5.45));
/** 25-pin D-sub: pins 1 to 13 in one row and 14 to 25 in the other, 2.77 mm apart. */
const dsub = (at: Record<string, number>): TermDef[] => Object.entries(at).map(([id, n]) => ({ id, x: n > 13 ? 1.42 : -1.42, y: (n > 13 ? 19.5 - n : 7 - n) * 2.77, z: 9, dir: 'down', awg: [28, 20], maxWires: 1, opt: true, label: `${id.startsWith('COM') ? 'COM' : id} (pin ${n})` }));
const COMS = [1, 3, 4, 6, 7, 9, 10, 12, 13];

export const NI_PARTS: PartDef[] = [
  crio('cRIO-9056', 8, 328.7, 'CompactRIO controller, 8 slots'),
  crio('cRIO-9053', 4, 221.4, 'CompactRIO controller, 4 slots'),
  cmod('NI 9421', '8-ch 24 V sinking digital input, 100 µs', '373504a_02', pins([...seq('DI', 8), 'NC', 'COM'], ['COM']), {
    idleW: 0.24, io: 'di', sink: true, points: seq('DI', 8).map(a => ({ tag: a, t: 'di', a, c: 'COM', r: 3600, von: 11, voff: 5, vmax: 40, ms: 0.1 })),
  }, 'On at 11 V and 3 mA or more, off at 5 V and 0.3 mA or less, 40 V limit. The real input limits itself to 7 mA; it is modelled as a fixed 3.6 kΩ.'),
  cmod('NI 9472', '8-ch 24 V sourcing digital output, 0.75 A, 100 µs', '373509b_02', pins([...seq('DO', 8), 'Vsup', 'COM'], ['Vsup', 'COM']), {
    idleW: 0.23, io: 'do', ext: { a: 'Vsup', c: 'COM', min: 6, max: 30, ohm: 1e5, noRev: true }, points: seq('DO', 8).map(a => ({ tag: a, t: 'dosrc', a, s: 'Vsup', c: 'COM', ron: 0.13, imax: 0.75, trip: 14, burn: 1.5, burnMs: 100, vclamp: 54, eas: 100, ms: 0.1, fly: true })),
  }, '0.75 A per channel, or 1.5 A for 100 ms. NI only promises a trip above 14 A and says the module may be damaged between 1.5 and 14 A, so that is treated as damage here. Each output has its own flyback diode inside, so NI says a coil needs none outside. Vsup takes 6 to 30 VDC and has no protection against being reversed.'),
  cmod('NI 9482', '4-ch SPST relay output', 'https://docs-be.ni.com/bundle/ni-9482-sbrio-9482-specs/raw/resource/enus/ni-9482-sbrio-9482-specs.pdf', pins(['CH0a', 'CH0b', 'CH1a', 'CH1b', 'CH2a', 'CH2b', 'CH3a', 'CH3b', 'NC1', 'NC2'], [], [24, 12]), {
    idleW: 0.58, io: 'do', points: [0, 1, 2, 3].map(i => ({ tag: `CH${i}`, t: 'rly', a: `CH${i}a`, c: `CH${i}b`, amps: 1.5, dcBreak: 1.5, r: 0.2, leakG: 4e-8, ms: 15 })),
  }, 'Resistive load: 1.5 A per channel with all four on, up to 2.5 A with one on, and 1 A at 60 VDC. One operation per second, 100,000 operations. The lower four-channel rating is used. 0.2 Ω a channel when closed, and up to 10 µA leaks when open.'),
  cmod('NI 9201', '8-ch ±10 V analog input, 12-bit', '373783a_02', pins([...seq('AI', 8), 'NC', 'COM'], ['COM']), {
    idleW: 1, io: 'ai', points: seq('AI', 8).map(a => ({ tag: a, t: 'aiv', a, c: 'COM', range: 10, r: 1e6, vmax: 100, bits: 12 })),
  }, '1 MΩ input, ±100 V overvoltage protection, 12 bits.'),
  cmod('NI 9203', '8-ch ±20 mA analog input, 16-bit', '374070a_02', pins([...seq('AI', 8), 'NC', 'COM'], ['COM']), {
    idleW: 0.399, io: 'ai', points: seq('AI', 8).map(a => ({ tag: a, t: 'aii', a, c: 'COM', r: 138, imax: 217, bits: 16 })),
  }, '138 Ω input. Survives ±30 V on one channel at a time, which is where the 217 mA limit comes from.'),
  cmod('NI 9211', '4-ch thermocouple input, 24-bit, ±80 mV', '373466a_02', pins(['TC0+', 'TC0-', 'TC1+', 'TC1-', 'TC2+', 'TC2-', 'TC3+', 'TC3-', 'NC', 'COM'], [], [24, 12]), {
    idleW: 0.17, io: 'ai', tc0: 'K', points: [0, 1, 2, 3].map(i => ({ tag: `TC${i}`, t: 'tc', a: `TC${i}+`, c: `TC${i}-`, ms: 420 })),
  }, '±80 mV, 20 MΩ, ±30 V overvoltage. Cold-junction error is 0.6 °C typical and 1.3 °C maximum from 0 to 70 °C; the simulated cold junction is exact. All four readings together take 420 ms.'),
  cmod('NI 9217', '4-ch Pt100 RTD input, 24-bit, 3 or 4 wire', '374187f', pins([0, 1, 2, 3].flatMap(i => [`EX${i}`, `RTD${i}+`, `RTD${i}-`, `COM${i}`]), [], [30, 14]), {
    idleW: 0.35, io: 'ai', ties: [['COM0', 'COM1'], ['COM1', 'COM2'], ['COM2', 'COM3']], points: [0, 1, 2, 3].map(i => ({ tag: `RTD${i}`, t: 'rtd', ex: `EX${i}`, a: `RTD${i}+`, b: `RTD${i}-`, c: `COM${i}`, ma: 1, rMax: 400, ms: 800 })),
  }, '1 mA excitation. Leave EX empty for a three-wire RTD and the module detects it and compensates for lead resistance. NI marks all four commons simply COM. Reads up to 400 Ω, about 850 °C. All four readings take 800 ms in the high-resolution mode used here, or 10 ms in high-speed mode. The 5 V open-circuit excitation voltage is typical.'),
  cmod('NI 9263', '4-ch ±10 V analog output, 16-bit', '373781b_02', pins(['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3', 'NC', 'COM']), {
    io: 'ao', ties: [['COM0', 'COM'], ['COM1', 'COM'], ['COM2', 'COM'], ['COM3', 'COM']], points: [0, 1, 2, 3].map(i => ({ tag: `AO${i}`, t: 'aov', a: `AO${i}`, c: `COM${i}`, lo: -10, hi: 10, imax: 0.001, rout: 2 })),
  }, '±1 mA per channel and 2 Ω output impedance, so it needs a load of 10 kΩ or more to reach 10 V. Withstands a short circuit indefinitely.'),
  cmod('NI 9265', '4-ch 0-20 mA analog output, 16-bit', '374067a_02', pins(['AO0', 'COM0', 'AO1', 'COM1', 'AO2', 'COM2', 'AO3', 'COM3', 'Vsup', 'COM'], ['Vsup', 'COM']), {
    io: 'ao', ties: [['COM0', 'COM'], ['COM1', 'COM'], ['COM2', 'COM'], ['COM3', 'COM']], points: [0, 1, 2, 3].map(i => ({ tag: `AO${i}`, t: 'aoi', a: `AO${i}`, s: 'Vsup', c: 'COM', vcomp: 12 })), idleW: 0.23,
  }, 'Needs 9 to 36 V on Vsup. Compliance is 12 V whatever the supply, so 20 mA only reaches loads up to 600 Ω.'),
  cmod('NI 9401', '8-ch 5 V TTL digital I/O', '374068a_02', dsub({ ...Object.fromEntries([14, 16, 17, 19, 20, 22, 23, 25].map((n, i) => [`DIO${i}`, n])), ...Object.fromEntries(COMS.map((n, i) => [i ? `COM${n}` : 'COM', n])) }), {
    idleW: 0.58, io: 'ttl', ties: COMS.slice(1).map(n => ['COM', `COM${n}`]), points: seq('DIO', 8).map(a => ({ tag: a, t: 'ttl', a, c: 'COM', dir: 'in', imax: 0.002 })),
  }, 'High above 2 V, low below 0.8 V, 4.3 V at 2 mA, ±30 V on one channel at a time. All eight wake up as inputs, and change direction in groups of four. The connector is a 25-pin D-sub; the seven pins with no use are not drawn. Pin spacing is the usual one for that connector.'),
];

/* ---------------- AutomationDirect CLICK ---------------- */
/** CLICK units carry one vertical terminal block at the right of the front face. */
const block = (ids: string[], x: number) => opt(ids, col(ids, 3.5, x, 8, 'down', { awg: [28, 16], maxWires: 1 }, ids.length > 11 ? -1.75 : -17.5));
/** CLICK asks for this much room to the door, anything on the door, and the walls of the box, mm. */
const AIR = 51;
const di = (tag: string, a: string, c: string, o: { r: number; von: number; voff: number; ms: number }) => ({ tag, t: 'di', a, c, vmax: 26.4, bi: true, ...o });
const plcx = (mpn: string, name: string, ids: string[], busMa: number, p: Record<string, any>, note?: string): PartDef => part({
  id: mpn.toLowerCase(), mfr: 'AutomationDirect', mpn, name, cat: 'PLC', vendor: 'AutomationDirect', model: 'io', mount: 'slot', look: 'plcx',
  size: [27, 85, 75], terms: relabel({ V: '+V', ...(p.labels ?? {}) }, block(ids, -6)), p: { idleW: busMa * 0.024, air: AIR, ...p }, tMax: 55, prov: 'datasheet', src: CLICK, note,
});
const C1 = { r: 3900, von: 19, voff: 2, ms: 0 }, C8 = { r: 4700, von: 8, voff: 3, ms: 2.5 };

export const PLC_PARTS: PartDef[] = [
  part({
    id: 'c0-11dd1e-d', gap: [8, 76, 76], mfr: 'AutomationDirect', mpn: 'C0-11DD1E-D', name: 'CLICK Ethernet PLC, 8 DC in, 6 sinking DC out', cat: 'PLC', vendor: 'AutomationDirect',
    model: 'ctrl', mount: 'din', look: 'plc', size: [53.5, 85, 75],
    // The power plug hangs under the case and runs front to back. One place on the I/O block, between X8 and C3, is blank.
    terms: [...(['V+', 'V-', 'NC1', 'PE'] as const).map((id, k): TermDef => ({ id, x: -11, y: -47, z: -12 - 3.5 * k, dir: 'down', awg: [28, 16], maxWires: 1, label: ['24V', '0V', 'N.C.', 'G'][k], ...(k === 2 ? { opt: true } : {}) })), ...relabel({ V: '+V' }, block(['C1', ...seq('X', 4, 1), 'C2', ...seq('X', 4, 5), 'NC', 'C3', ...seq('Y', 4, 1), 'C4', 'Y5', 'Y6', 'V'], 8.2))],
    p: {
      kind: 'plc', vMin: 20, vMax: 28, wattsIn: 3.4, bootS: 1, scanMs: 4, idleW: 0, air: AIR, ext: { a: 'V', c: 'C3', min: 20, ohm: 400 },
      points: [...[1, 2, 3, 4].map(i => di(`X0${pad(i)}`, `X${i}`, 'C1', C1)), ...[5, 6, 7, 8].map(i => di(`X0${pad(i)}`, `X${i}`, 'C2', C1)),
        ...[1, 2, 3, 4, 5, 6].map(i => ({ tag: `Y0${pad(i)}`, t: 'dosink', a: `Y${i}`, c: i < 5 ? 'C3' : 'C4', ron: 5, imax: 0.1, trip: 1e9, burn: 0.15, burnMs: 10, vclamp: 45, eas: 5, ms: 0.5 }))],
    },
    tMax: 55, prov: 'datasheet', src: CLICK,
    note: 'Outputs carry only 0.1 A each, and need 20 to 28 V on +V to work at all. Each has a 200 mW Zener diode but no fuse, so a shorted load destroys it here; the 150 mA for 10 ms inrush limit is taken as the damage point. The CPU also feeds every module beside it from its own 24 V plug. The G terminal must go to the single ground point. Leave 51 mm to the door and the box walls, and 76 mm to wire duct and anything hot. Scan and start-up times, clamp voltage and turn-off energy are typical values.',
  }),
  plcx('C0-08ND3', '8-pt 12-24 VDC input, sink/source', ['C1', ...seq('X', 4, 1), 'C2', ...seq('X', 4, 5), 'NC'], 30, {
    io: 'di', points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => di(`X0${pad(i)}`, `X${i}`, i < 5 ? 'C1' : 'C2', C8)),
  }),
  plcx('C0-08TR', '8-pt relay output, 1 A', ['C1', ...seq('Y', 4, 1), 'C2', ...seq('Y', 4, 5), 'NC'], 100, {
    io: 'do', points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({ tag: `Y0${pad(i)}`, t: 'rly', a: `Y${i}`, c: i < 5 ? 'C1' : 'C2', amps: 1, weld: 3, ms: 15 })),
  }, '1 A per point, 4 A per common, and no more than 3 A for 10 ms as it closes. Has no built-in fuse; the manual tells you to add one. Rated for 50,000 operations with a 1 A solenoid at 30 VDC, against 300,000 resistive.'),
  plcx('C0-16ND3', '16-pt 24 VDC input, sink/source', [1, 2, 3, 4].flatMap(g => [`C${g}`, ...seq('X', 4, 4 * g - 3)]), 40, {
    io: 'di', points: Array.from({ length: 16 }, (_, k) => di(`X0${pad(k + 1)}`, `X${k + 1}`, `C${(k >> 2) + 1}`, { r: 6000, von: 19, voff: 7, ms: 2.5 })),
  }, '4 mA at 24 V, on above 19 V, off below 7 V, four isolated commons of four points.'),
  plcx('C0-08TD1', '8-pt sinking output, 0.3 A', ['C1', ...seq('Y', 4, 1), 'C2', ...seq('Y', 4, 5), 'V'], 50, {
    io: 'do', ext: { a: 'V', c: 'C1', min: 21.6, ohm: 1600 }, ties: [['C1', 'C2']], points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({ tag: `Y0${pad(i)}`, t: 'dosink', a: `Y${i}`, c: i < 5 ? 'C1' : 'C2', ron: 5, imax: 0.3, trip: 1e9, burn: 1, burnMs: 10, vclamp: 45, eas: 5, ms: 0.5 })),
  }, '0.3 A per point, 15 mA from the +V terminal, which needs 21.6 to 26.4 VDC. Each output has a 200 mW Zener diode but no fuse, so a shorted load destroys the point here. The 1 A for 10 ms inrush limit is taken as the damage point; clamp voltage and turn-off energy are typical.'),
  plcx('C0-08TD2', '8-pt sourcing output, 0.3 A', ['V1', ...seq('Y', 4, 1), 'V2', ...seq('Y', 4, 5), 'C'], 50, {
    io: 'do', points: [1, 2, 3, 4, 5, 6, 7, 8].map(i => ({ tag: `Y0${pad(i)}`, t: 'dosrc', a: `Y${i}`, s: i < 5 ? 'V1' : 'V2', c: 'C', ron: 5, imax: 0.3, trip: 1e9, burn: 1, burnMs: 10, vclamp: 45, eas: 5, ms: 1 })),
  }, '0.3 A per point and 1.2 A for the whole module, with up to 1.5 V lost in the output. Needs an external fuse. The 1 A for 10 ms inrush limit is taken as the damage point; clamp voltage and turn-off energy are typical.'),
  plcx('C0-04RTD', '4-ch RTD input', [1, 2, 3, 4].flatMap(i => [`COM${2 * i - 1}`, `R${i}+`, `R${i}-`, `R${i}C`, `COM${2 * i}`]), 25, {
    io: 'ai', ties: [1, 2, 3, 4, 5, 6, 7].map(i => [`COM${i}`, `COM${i + 1}`]), points: [1, 2, 3, 4].map(i => ({ tag: `AI0${pad(i)}`, t: 'rtd', a: `R${i}+`, b: `R${i}-`, c: `R${i}C`, ma: 0.21, vmax: 50, open: 850, ms: 960 })),
  }, 'Three-wire RTD, set up here as Pt100, 210 µA excitation. The single lead goes to R+ and the paired leads to R- and RC. A broken probe reads full scale, 850 °C. Each channel takes 240 ms, so four take almost a second. Jumper R+, R- and RC together on unused channels.'),
  plcx('C0-04AD-1', '4-ch 0-20 mA analog input, 13-bit', ['AI1', 'AI2', 'AI3', 'AI4', 'COM', 'COM2', 'COM3', 'COM4', 'COM5', 'P24V', 'P0V'], 20, {
    // 14 bits over the ±20 mA span the engine uses is the manual's 2.44 µA per count.
    labels: { AI1: 'CH1', AI2: 'CH2', AI3: 'CH3', AI4: 'CH4', COM: '0V', COM2: '0V', COM3: '0V', COM4: '0V', COM5: '0V', P24V: '24V', P0V: '0V' },
    io: 'ai', ext: { a: 'P24V', c: 'COM', min: 20, ohm: 370 }, ties: [['COM', 'COM2'], ['COM2', 'COM3'], ['COM3', 'COM4'], ['COM4', 'COM5'], ['COM5', 'P0V']],
    points: [1, 2, 3, 4].map(i => ({ tag: `AI0${pad(i)}`, t: 'aii', a: `AI${i}`, c: 'COM', r: 124, imax: 44, bits: 14, lo: 0 })),
  }, '124 Ω input, 44 mA continuous limit. The module needs its own 24 V supply, up to 65 mA, on the last two terminals.'),
  plcx('C0-04THM', '4-ch thermocouple input', ['COM', 'TC1+', 'TC1-', 'TC2+', 'TC2-', 'COM2', 'TC3+', 'TC3-', 'TC4+', 'TC4-', 'COM3'], 25, {
    io: 'ai', tc0: 'K', ties: [['COM', 'COM2'], ['COM2', 'COM3']], points: [1, 2, 3, 4].map(i => ({ tag: `AI0${pad(i)}`, t: 'tc', a: `TC${i}+`, c: `TC${i}-`, vmax: 50, open: 0, ms: 1600 })),
  }, '0.1 °C resolution, more than 5 MΩ input. Take care: a broken thermocouple reads zero scale here, not high, so a heating loop that only looks at the reading would go to full power. The manual says a burn-out flag is set within 3 s. Each channel takes 400 ms, and the module needs up to 11 s after power-up, which is not modelled. Unused channels must be jumpered to COM on the real module.'),
];

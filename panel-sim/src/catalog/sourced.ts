import type { PartDef } from '../types';
import { part, row } from './build';
import { psu } from './panel';
export { curveAt } from './curve';

/** Parts the designer picks from, read from the maker's or AutomationDirect's own documents in December 2026. */
const AD = 'https://cdn.automationdirect.com/static/specs/';
const T = { awg: [22, 10] as [number, number], maxWires: 2 }, AUX = { awg: [18, 14] as [number, number], maxWires: 2 };
/** What each AchieVe sheet prints that differs from its neighbours. */
interface Psa { vinMin: number; holdMs: number; startMs: number; awgIn: [number, number]; awgOut: [number, number]; gap: PartDef['gap']; over: string }
const psa = (mpn: string, iout: number, w: number, d: number, eff: number, pf: number, o: Psa) => psu(mpn.toLowerCase(), 'AchieVe', mpn, `24 VDC ${iout} A DIN-rail supply`, 'AutomationDirect', [w, 123.6, d],
  { vinMax: 264, vout: 24, iout, eff, pf, tMax: 70, ocp: 'hiccup', limit: 1.05, cb: 20, derate: [40, 70, 0.5], vinMin: o.vinMin, holdMs: o.holdMs, startMs: o.startMs, awgIn: o.awgIn, awgOut: o.awgOut }, 'datasheet', `${AD}psaswitchingpowersupplies.pdf`,
  `Full current only up to 40 °C on 115 VAC, falling to half at 70 °C. Overload cuts in somewhere between 105 and ${o.over} % of rating; the low end is used. Needs a 20 A breaker ahead of it. Power factor is worked out from the input current at 115 VAC.`, { gap: o.gap });
const psr = (mpn: string, iout: number, w: number, d: number, eff: number, startMs: number, awgOut: [number, number], twoPhase: number): PartDef => ({
  ...psu(mpn.toLowerCase(), 'RHINO', mpn, `24 VDC ${iout} A DIN-rail supply, 480 VAC three-phase input`, 'AutomationDirect', [w, 124, d],
    { vinMin: 320, vinMax: 575, vout: 24, iout, eff, pf: 0.65, tMax: 70, ocp: 'fold', limit: 1.1, startMs, holdMs: 20, three: true, cb: 4, derate: [55, 70, 0.5], twoPhase }, 'datasheet', `${AD}rhinopsr.pdf`,
    `Runs straight from 480 VAC, so the panel needs no control transformer. Full current to 55 °C, half at 70 °C. It keeps running with one phase lost${twoPhase < 1 ? `, but only to ${twoPhase * 100} % of its output` : ''}. Overload holds the current until the voltage has sagged by about a fifth, then it switches off and tries again. Power factor is typical.`, { gap: [5, 80, 25, 40] }),
  // The input runs PE, L1, L2, L3 from the left, off centre, as on the maker's drawing.
  terms: [...row(['+', '-'], 9, 53, 4, 'up', { ...T, awg: awgOut, maxWires: 3 }), ...row(['PE', 'L1', 'L2', 'L3'], 6.45, -53, 4, 'down', { ...T, awg: [18, 10] }, w >= 65 ? -7.6 : 0)],
});

const grsh = (amps: number, w: number, d: number, curve: [number, number][], sink: number, itsm: number, selfGuard = false): PartDef => part({
  id: `grsh-${amps}`, mfr: 'Gefran', mpn: `GRSH-${amps}-48-D-0-0`, name: `Solid state relay with heat sink, ${amps} A, 24-480 VAC, 6-32 VDC control`, cat: 'Solid state relays', vendor: 'AutomationDirect', model: 'ssrac', mount: 'din', look: 'dinssr', size: [w, 110, d], gap: [20, 50],
  terms: [{ id: 'L1', x: 0, y: 37.5, z: -8, dir: 'up', awg: [18, 6], maxWires: 2 }, { id: 'A1', x: 0, y: -13, z: -2, dir: 'down', awg: [24, 15], maxWires: 1, label: '+' }, { id: 'A2', x: 0, y: -16.5, z: -2, dir: 'down', awg: [24, 15], maxWires: 1, label: '-' }, { id: 'T1', x: 0, y: -37.5, z: -8, dir: 'down', awg: [18, 6], maxWires: 2 },
    // The heat sink is bonded through an M5 screw at the top, on a ring lug.
    { id: 'PE', x: -4.5, y: 51, z: -40, dir: 'up', awg: [14, 10], maxWires: 1 }],
  p: { out: 'ac', amps, vmin: 24, vmax: 480, vinMin: 6, vinMax: 32, von: 5.1, voff: 5, iin: 0.009, vf: 1.2, ront: 0, leak: 0.003, imin: 0.1, itsm, zeroCross: true, rjc: 0.6, rBare: 20, heatsink: sink, curve, ...(selfGuard ? { selfGuard } : {}) }, tMax: 80, prov: 'datasheet', src: `${AD}grshrelays.pdf`,
  note: 'Current limit by temperature is read off the UL 508 curve in the manual. Loss is 1.2 W per amp. Leave 20 mm between units and 50 mm above and below. The heat sink must be grounded. ' + (selfGuard ? 'This size switches itself off when it gets too hot and comes back once cool. ' : 'This size has no thermal guard of its own. ') + 'The heat sink figure is chosen so that the junction reaches 125 °C on that curve; minimum load is typical. A breaker will not save the relay from a shorted load; only a fast semiconductor fuse does.',
});

const contactor = (id: string, mpn: string, ac3: number, th: number, main = { awg: [18, ac3 > 12 ? 10 : 12] as [number, number], maxWires: 2 }): PartDef => part({
  id, mfr: 'Fuji Electric', mpn: `${mpn}-24VDC + SZ-A11T`, name: `3-pole contactor, ${ac3} A motor duty, ${th} A resistive, 24 VDC coil, 1 NO + 1 NC auxiliary`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'contactor', size: [43, 80, 136], buy: [[`${mpn}-24VDC`, 1], ['SZ-A11T', 1]],
  terms: [...row(['A1', 'A2'], 15, 34, -48, 'up', AUX), ...row(['1', '3', '5'], 13, 21, -48, 'up', main), ...row(['2', '4', '6'], 13, -29, -48, 'down', main), ...row(['53', '61'], 10, 9.5, -6, 'up', AUX), ...row(['54', '62'], 10, -18.5, -6, 'down', AUX)].map(t => (['A1', 'A2', '1', '2'].includes(t.id) ? t : { ...t, opt: true })),
  p: { coil: 'dc', coilV: 24, coilW: 7, coilTau: 0.03, tOn: 47, tOff: 18, amps: th, ac3, weld: 15 * th, dcBreak: 5, supp: 'none', pick: 0.85, drop: 0.2, linked: true, contacts: [{ a: '1', b: '2', t: 'no' }, { a: '3', b: '4', t: 'no' }, { a: '5', b: '6', t: 'no' }, { a: '53', b: '54', t: 'no', amps: 6, dcBreak: 3 }, { a: '61', b: '62', t: 'nc', amps: 6, dcBreak: 3 }] }, tMax: 55, prov: 'datasheet', src: `${AD}fujimc9150.pdf`,
  note: 'Ratings, 7 W coil and timing are from the sheet. The auxiliary contacts (53-54 and 61-62) switch 6 A at 120 VAC or 3 A at 24 VDC. The normally closed one is treated as a mirror contact, so it stays open while a power pole is welded; the sheet does not say so. Confirm it with Fuji for this block before you count on it in a safety circuit. Welding current and where the screws sit front to back are typical.',
});
/** Fuji TK-E02 dial ranges, A. */
export const OL_RANGES: [string, number, number][] = [['145', 0.95, 1.45], ['220', 1.4, 2.2], ['260', 1.7, 2.6], ['340', 2.2, 3.4], ['420', 2.8, 4.2], ['600', 4, 6], ['800', 5, 8], ['900', 6, 9], ['1100', 7, 11], ['1300', 9, 13], ['1800', 12, 18], ['2200', 16, 22], ['2500', 20, 25]];
/** Terminals, size and loss of a TK-E02 on its own base, from the drawing. The base is what makes it a separate DIN part. */
export const OL_BODY = {
  size: [53, 72, 87] as [number, number, number], tMax: 55,
  terms: [...([['1', -17.5, 25.5], ['3', -4.5, 25.5], ['5', 8.5, 25.5], ['2', -7.2, -21.5], ['4', 5.8, -21.5], ['6', 18.8, -21.5]] as [string, number, number][]).map(([id, x, y]) => ({ id, x, y, z: -8, dir: y > 0 ? 'up' as const : 'down' as const, awg: [18, 12] as [number, number], maxWires: 2 })),
    ...([['98', -20.3, -8.7], ['97', -10.2, -8.7], ['95', -0.2, -5.9], ['96', 9.8, -5.9]] as [string, number, number][]).map(([id, x, y]) => ({ id, x, y, z: 4, dir: 'down' as const, ...AUX, opt: true }))],
  note: 'Dial range, class 10A, contacts and loss (1.7 VA a pole at the setting) are from the sheet. It normally plugs straight onto the contactor; here it stands on its own SZ-HCE base so the wiring can be seen. The trip curve is fitted to the cold curve in the catalogue, which spreads widely in practice.',
};
const overload = ([n, lo, hi]: [string, number, number]): PartDef => part({
  id: `ol-${n}`, mfr: 'Fuji Electric', mpn: `TK-E02-${n}`, name: `Thermal overload relay, ${lo} to ${hi} A, class 10A`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'overload', mount: 'din', look: 'overload', ...OL_BODY, buy: [[`TK-E02-${n}`, 1], ['SZ-HCE', 1]],
  p: { fla: +((lo + hi) / 2).toFixed(2), flaMin: lo, flaMax: hi }, prov: 'datasheet', src: `${AD}fujimcor.pdf`,
});
/** Socomec 2200 3xxx, UL 508: a motor's own disconnect. The maker's sheet says it is not for use as a panel's main switch. */
const disc = (mpn: string, amps: number, w: number, h: number, pitch: number, y: number, two: [number, number]): PartDef => part({
  id: `disc-${amps}`, mfr: 'Socomec', mpn, name: `Motor disconnect, 3-pole ${amps} A 600 VAC, UL 508, through-the-door handle`, cat: 'Power', vendor: 'AutomationDirect', model: 'disc', mount: 'din', look: 'disc', size: [w, h, 64], buy: [[mpn, 1], ['14841111', 1], ['14070520', 1]],
  terms: [0, 1, 2].flatMap(k => { const x = (k - 1) * pitch, t = { awg: [14, amps > 40 ? 1 : 4] as [number, number], maxWires: 2, two, opt: k > 0 }; return [{ id: `${2 * k + 1}`, x, y, z: -16, dir: 'up' as const, ...t }, { id: `${2 * k + 2}`, x, y: -y, z: -16, dir: 'down' as const, ...t }]; }),
  p: { amps, ul508: true }, tMax: 70, prov: 'datasheet', src: `${AD}sircomul508nf.pdf`, note: 'Load-break switch to UL 508, for one motor. The sheet says not to use it as the main switch of a panel: that needs a UL 98 one. It has no trip of its own, and holds a short circuit only behind class J fuses. Above 40 °C it carries 1 % less for each degree.',
});
/** Socomec compact non-fusible, UL 98: allowed as a panel's main disconnect. */
const main98 = (mpn: string, amps: number): PartDef => part({
  id: `main-${amps}`, mfr: 'Socomec', mpn, name: `Main disconnect, 3-pole ${amps} A 600 VAC, UL 98, through-the-door handle`, cat: 'Power', vendor: 'AutomationDirect', model: 'disc', mount: 'din', look: 'disc', size: [78, 131.4, 64], buy: [[mpn, 1], ['14841111', 1], ['14070520', 1]],
  terms: [0, 1, 2].flatMap(k => { const x = (k - 1) * 26, t = { awg: [10, 0] as [number, number], maxWires: 1, opt: k > 0 }; return [{ id: `${2 * k + 1}`, x, y: 46, z: -16, dir: 'up' as const, ...t }, { id: `${2 * k + 2}`, x, y: -46, z: -16, dir: 'down' as const, ...t }]; }),
  p: { amps }, tMax: 70, prov: 'datasheet', src: `${AD}sircomul98compactnf.pdf`, note: 'Load-break switch to UL 98, so it may be the main disconnect of a panel. It has no trip of its own: the breaker in the building feeder protects it. The lugs take 10 AWG stranded and thicker, and 12 AWG only as solid wire. Good for 100 kA behind class J fuses. Above 40 °C it carries 1 % less for each degree. The hole in the door must line up with the shaft, and stay 100 mm or more from the hinge.',
});

export const SOURCED: PartDef[] = [
  psa('PSA-24-75', 3.125, 27, 102, 0.89, 0.52, { vinMin: 85, holdMs: 16, startMs: 1200, awgIn: [18, 12], awgOut: [20, 12], gap: [10, 50], over: '133' }),
  psa('PSA-24-120', 5, 30, 116.8, 0.88, 0.56, { vinMin: 90, holdMs: 10, startMs: 500, awgIn: [18, 12], awgOut: [18, 12], gap: [5, 40, 15, 20], over: '150' }), psa('PSA-24-240', 10, 40, 116.8, 0.88, 0.95, { vinMin: 90, holdMs: 20, startMs: 500, awgIn: [18, 12], awgOut: [18, 12], gap: [5, 40, 15, 20], over: '150' }),
  psa('PSA-24-480', 20, 56, 116.8, 0.915, 0.97, { vinMin: 90, holdMs: 25, startMs: 500, awgIn: [14, 12], awgOut: [14, 12], gap: [5, 40, 25, 20], over: '150' }),
  psr('PSR-24-120-3', 5, 38, 125.3, 0.875, 500, [18, 10], 1), psr('PSR-24-240-3', 10, 50, 125.3, 0.895, 1000, [16, 10], 1), psr('PSR-24-480-3', 20, 65, 127.3, 0.94, 1000, [12, 10], 0.8),
  grsh(15, 17.5, 103, [[25, 20], [40, 15], [80, 8.5]], 3.56, 620), grsh(25, 17.5, 103, [[25, 30], [40, 25], [80, 15]], 1.9, 620), grsh(30, 17.5, 138, [[25, 35], [40, 30], [80, 18.5]], 1.42, 620), grsh(40, 35, 138, [[25, 50], [40, 40], [80, 25]], 0.9, 620), grsh(50, 35, 138, [[25, 60], [40, 50], [80, 30]], 0.65, 1600, true),
  contactor('kc-e02', 'SC-E02PG', 9, 20), contactor('kc-e03', 'SC-E03PG', 12, 20), contactor('kc-e04', 'SC-E04PG', 18, 25), contactor('kc-e05', 'SC-E05PG', 25, 32),
  ...OL_RANGES.map(overload), { ...overload(OL_RANGES[4]), id: 'overload', p: { fla: 3.6, flaMin: 2.8, flaMax: 4.2 } },
  main98('22013003', 30), main98('22013006', 60), disc('22003004', 40, 45, 85, 15, 27.1, [14, 12]), disc('22003006', 63, 52.5, 94.6, 17.5, 28.2, [10, 6]),
];

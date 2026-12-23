import type { PartDef } from '../types';
import { part, row } from './build';
import { psu } from './panel';

/** Parts the designer picks from, read from the maker's or AutomationDirect's own documents in December 2026. */
const AD = 'https://cdn.automationdirect.com/static/specs/';
const T = { awg: [22, 10] as [number, number], maxWires: 2 };
const DERATE = 'The sheet gives an operating range but no derating curve, so the designer assumes full current up to 50 °C falling to half at 70 °C.';

const psa = (mpn: string, iout: number, w: number, d: number, eff: number, pf: number) => psu(mpn.toLowerCase(), 'AchieVe', mpn, `24 VDC ${iout} A DIN-rail supply`, 'AutomationDirect', [w, 123.6, d],
  { vinMin: 85, vinMax: 264, vout: 24, iout, eff, pf, tMax: 60, ocp: 'hiccup', limit: 1.1, startMs: 500, holdMs: 16, cb: 20, derate: [50, 70, 0.5] }, 'datasheet', `${AD}psaswitchingpowersupplies.pdf`,
  `Width, efficiency, input current and the 20 A minimum breaker are from the sheet. ${DERATE} Power factor is worked out from the input current at 115 VAC. The overload point is typical.`);
const psr = (mpn: string, iout: number, w: number, d: number, eff: number): PartDef => ({
  ...psu(mpn.toLowerCase(), 'RHINO', mpn, `24 VDC ${iout} A DIN-rail supply, 480 VAC three-phase input`, 'AutomationDirect', [w, 124, d],
    { vinMin: 320, vinMax: 575, vout: 24, iout, eff, pf: 0.65, tMax: 60, ocp: 'cc', limit: 1.1, startMs: 500, holdMs: 20, three: true, cb: 4, derate: [50, 70, 0.5] }, 'datasheet', `${AD}rhinopsr.pdf`,
    `Runs straight from 480 VAC, so the panel needs no control transformer. Size, efficiency and input range are from the sheet. ${DERATE} Power factor and overload behaviour are typical, and it is taken to stop if a phase is lost.`),
  terms: [...row(['+', '-'], 9, 53, 4, 'up', { ...T, maxWires: 3 }), ...row(['L1', 'L2', 'L3', 'PE'], 8, -53, 4, 'down', { ...T, awg: [18, 10] })],
});

/** Continuous current allowed at an ambient, from [degC, A] points. */
export const curveAt = (pts: [number, number][], t: number) => {
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + ((t - x0) * (y1 - y0)) / (x1 - x0); }
  return 0;
};
const grsh = (amps: number, w: number, d: number, curve: [number, number][], rth: number, itsm: number): PartDef => part({
  id: `grsh-${amps}`, mfr: 'Gefran', mpn: `GRSH-${amps}-48-D-0-0`, name: `Solid state relay with heat sink, ${amps} A, 24-480 VAC, 6-32 VDC control`, cat: 'Solid state relays', vendor: 'AutomationDirect', model: 'ssrac', mount: 'din', look: 'dinssr', size: [w, 110, d], gap: [20, 50],
  terms: [{ id: 'L1', x: 0, y: 47, z: -8, dir: 'up', awg: [18, 6], maxWires: 2 }, { id: 'A1', x: -4, y: 38, z: -2, dir: 'up', awg: [24, 15], maxWires: 1, label: '+' }, { id: 'A2', x: 4, y: 38, z: -2, dir: 'up', awg: [24, 15], maxWires: 1, label: '-' }, { id: 'T1', x: 0, y: -47, z: -8, dir: 'down', awg: [18, 6], maxWires: 2 }],
  p: { out: 'ac', amps, vmin: 24, vmax: 480, vinMin: 6, vinMax: 32, von: 5.1, voff: 5, iin: 0.009, vf: 1.2, ront: 0, leak: 0.003, imin: 0.1, itsm, zeroCross: true, rjc: 0.6, rBare: 20, heatsink: +(rth - 0.6).toFixed(2), curve }, tMax: 80, prov: 'datasheet', src: `${AD}grshrelays.pdf`,
  note: 'Current limit by temperature is read off the UL 508 curve in the manual. Loss is 1.2 W per amp. Leave 20 mm between units and 50 mm above and below. Thermal resistance is worked out from the curve for a 125 °C junction; minimum load is typical. A breaker will not save the relay from a shorted load; only a fast semiconductor fuse does.',
});

const contactor = (id: string, mpn: string, ac3: number, th: number): PartDef => part({
  id, mfr: 'Fuji Electric', mpn: `${mpn}-24VDC + SZ-A11T`, name: `3-pole contactor, ${ac3} A motor duty, ${th} A resistive, 24 VDC coil, 1 NO + 1 NC auxiliary`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'contactor', size: [43, 80, 136], buy: [[`${mpn}-24VDC`, 1], ['SZ-A11T', 1]],
  terms: [...row(['A1', 'A2'], 15, 34, -48, 'up', T), ...row(['1', '3', '5'], 13, 21, -48, 'up', T), ...row(['2', '4', '6'], 13, -29, -48, 'down', T), ...row(['13', '21'], 13, 13, -6, 'up', T), ...row(['14', '22'], 13, -13, -6, 'down', T)].map(t => (['A1', 'A2', '1', '2'].includes(t.id) ? t : { ...t, opt: true })),
  p: { coil: 'dc', coilV: 24, coilW: 7, coilTau: 0.03, tOn: 47, tOff: 18, amps: th, ac3, weld: 15 * th, dcBreak: 5, supp: 'none', pick: 0.85, drop: 0.2, linked: true, contacts: [{ a: '1', b: '2', t: 'no' }, { a: '3', b: '4', t: 'no' }, { a: '5', b: '6', t: 'no' }, { a: '13', b: '14', t: 'no', amps: 5 }, { a: '21', b: '22', t: 'nc', amps: 5 }] }, tMax: 55, prov: 'datasheet', src: `${AD}fujimc9150.pdf`,
  note: 'Ratings, 7 W coil and timing are from the sheet. The normally closed auxiliary is treated as a mirror contact, so it stays open while a power pole is welded. Confirm that with Fuji for this block before you count on it in a safety circuit. Welding current and terminal positions are typical.',
});
/** Fuji TK-E02 dial ranges, A. */
export const OL_RANGES: [string, number, number][] = [['145', 0.95, 1.45], ['220', 1.4, 2.2], ['260', 1.7, 2.6], ['340', 2.2, 3.4], ['420', 2.8, 4.2], ['600', 4, 6], ['800', 5, 8], ['900', 6, 9], ['1100', 7, 11], ['1300', 9, 13], ['1800', 12, 18], ['2200', 16, 22], ['2500', 20, 25]];
const overload = ([n, lo, hi]: [string, number, number]): PartDef => part({
  id: `ol-${n}`, mfr: 'Fuji Electric', mpn: `TK-E02-${n}`, name: `Thermal overload relay, ${lo} to ${hi} A, class 10A`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'overload', mount: 'din', look: 'overload', size: [45, 70, 80],
  terms: [...row(['1', '3', '5'], 12, 29, -8, 'up', T), ...row(['2', '4', '6'], 12, -29, -8, 'down', T), ...row(['95', '96', '97', '98'], 9, -18, 4, 'down', { ...T, opt: true })],
  p: { fla: +((lo + hi) / 2).toFixed(2), flaMin: lo, flaMax: hi }, tMax: 55, prov: 'datasheet', src: `${AD}fujimcor.pdf`,
  note: 'Dial range, class and contacts are from the sheet. It really mounts directly on the contactor; it is drawn separately so the wiring can be seen. Size and the exact trip curve are typical.',
});
const disc = (mpn: string, amps: number, w: number, h: number, pitch: number, awg: [number, number]): PartDef => part({
  id: `disc-${amps}`, mfr: 'Socomec', mpn, name: `Main disconnect, 3-pole ${amps} A 600 VAC, through-the-door handle`, cat: 'Power', vendor: 'AutomationDirect', model: 'disc', mount: 'din', look: 'disc', size: [w, h, 64], buy: [[mpn, 1], ['14841111', 1], ['14070520', 1]],
  terms: [0, 1, 2].flatMap(k => { const x = (k - 1) * pitch, t = { awg, maxWires: 2, opt: k > 0 }; return [{ id: `${2 * k + 1}`, x, y: h / 2 - 8, z: -16, dir: 'up' as const, ...t }, { id: `${2 * k + 2}`, x, y: -h / 2 + 8, z: -16, dir: 'down' as const, ...t }]; }),
  p: { amps }, tMax: 60, prov: 'datasheet', src: `${AD}sircomul508nf.pdf`, note: 'Load-break switch to UL 508, 600 VAC. It has no trip of its own: the breaker in the building feeder protects it. Size and wire range are from the drawing and sheet. The handle hole in the door must line up with the shaft. Temperature limit is typical.',
});

export const SOURCED: PartDef[] = [
  psa('PSA-24-75', 3.125, 27, 94.9, 0.89, 0.52), psa('PSA-24-120', 5, 30, 115.2, 0.88, 0.56), psa('PSA-24-240', 10, 40, 115.2, 0.88, 0.95), psa('PSA-24-480', 20, 56, 115.2, 0.915, 0.97),
  psr('PSR-24-120-3', 5, 38, 123.4, 0.875), psr('PSR-24-240-3', 10, 50, 123.4, 0.895), psr('PSR-24-480-3', 20, 65, 125.5, 0.94),
  grsh(15, 17.5, 103, [[25, 20], [40, 15], [80, 8.5]], 4.7, 620), grsh(25, 17.5, 103, [[25, 30], [40, 25], [80, 15]], 2.83, 620), grsh(30, 17.5, 138, [[25, 35], [40, 30], [80, 18.5]], 2.36, 620), grsh(40, 35, 138, [[25, 50], [40, 40], [80, 25]], 1.77, 620), grsh(50, 35, 138, [[25, 60], [40, 50], [80, 30]], 1.42, 620),
  contactor('kc-e02', 'SC-E02PG', 9, 20), contactor('kc-e03', 'SC-E03PG', 12, 20), contactor('kc-e04', 'SC-E04PG', 18, 25), contactor('kc-e05', 'SC-E05PG', 25, 32),
  ...OL_RANGES.map(overload),
  disc('22003004', 40, 45, 75, 15, [14, 4]), disc('22003006', 63, 52.5, 85, 17.5, [14, 1]),
];

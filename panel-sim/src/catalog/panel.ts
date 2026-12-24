import type { PartDef, Provenance } from '../types';
import { opt, part, row } from './build';
import { BOXES, boxMpn, fazMpn } from './prices';

const AD = 'https://cdn.automationdirect.com/static/specs/', CUT = (n: string) => `${AD}cutsheet/${n}_cutsheet.pdf`;
const T = { awg: [22, 10] as [number, number], maxWires: 2 };
/** Fuji SC-E02 to E05: power screws, and the smaller coil and auxiliary ones. */
const MAIN = { awg: [18, 12] as [number, number], maxWires: 2 }, AUX = { awg: [18, 14] as [number, number], maxWires: 2 };

/** Loss of one pole at its rating, W, from the table on page 9 of Eaton's sheet. The rest are within 6 % of the usual 0.12 / amps. */
const R_C: Record<number, number> = { 4: 0.0875, 5: 0.076, 10: 0.018, 20: 0.00725, 30: 0.00333 }, R_D: Record<number, number> = { 2: 0.25, 3: 0.133, 4: 0.0875, 5: 0.06, 6: 0.0333, 8: 0.0187, 10: 0.015, 13: 0.0118, 15: 0.00667, 16: 0.00664, 20: 0.0045, 25: 0.00416, 30: 0.003 };

/** Murrelektronik slim modules: 14 AWG stranded or 12 AWG solid at most. */
const SLIM = { awg: [22, 14] as [number, number], maxWires: 2 };
const SR = { awg: [20, 12] as [number, number], maxWires: 2, two: [20, 14] as [number, number] };
export const psu = (id: string, mfr: string, mpn: string, name: string, vendor: string, size: [number, number, number], p: Record<string, any>, prov: Provenance, src: string, note: string, more: Partial<PartDef> = {}): PartDef => part({
  id, mfr, mpn, name, cat: 'Power supplies', vendor, model: 'psu', mount: 'din', look: 'psu', size,
  terms: [...row(['+', '-'], Math.min(9, size[0] / 4), size[1] / 2 - 9, 4, 'up', { ...T, maxWires: 3, ...(p.awgOut ? { awg: p.awgOut } : {}) }), ...row(p.inputs ?? ['L', 'N', 'PE'], Math.min(9, size[0] / 4), -size[1] / 2 + 9, 4, 'down', { ...T, ...(p.awgIn ? { awg: p.awgIn } : {}) })],
  p: { holdMs: 20, startMs: 500, limit: 1.1, ocp: 'cc', ...p }, tMax: p.tMax ?? 60, prov, src, note, ...more,
});
const mcb = (poles: number, amps: number, curve: string): PartDef => part({
  id: `mcb-${curve.toLowerCase()}${amps}-${poles}p`, mfr: 'Eaton', mpn: fazMpn(poles, curve, amps), name: `Miniature breaker, UL 489, ${poles}-pole ${amps} A, curve ${curve}`, cat: 'Circuit protection', vendor: 'AutomationDirect, DigiKey',
  model: 'ocpd', mount: 'din', look: 'mcb', size: [17.7 * poles, 105, 73],
  terms: Array.from({ length: poles }, (_, k) => { const x = (k - (poles - 1) / 2) * 17.7, t = { awg: [18, 6] as [number, number], maxWires: 2, two: [18, 10] as [number, number] }; return [{ id: `${2 * k + 1}`, x, y: 44, z: -8, dir: 'up' as const, ...t }, { id: `${2 * k + 2}`, x, y: -44, z: -8, dir: 'down' as const, ...t }]; }).flat(),
  p: { poles, amps, instant: curve === 'C' ? 7.5 : curve === 'D' ? 15 : 4, tripTau: 60, tripLevel: 1.44, kaic: 10, acMax: 277, ...((curve === 'D' ? R_D : R_C)[amps] ? { r: (curve === 'D' ? R_D : R_C)[amps] } : {}) }, tMax: 60, prov: 'datasheet', src: `${AD}eatonfazna.pdf`,
  note: `Trips instantly somewhere between ${curve === 'C' ? '5 and 10' : curve === 'D' ? '10 and 20' : '3 and 5'} times its rating (the middle is used here) and holds 1.13 times for an hour. Rated at 40 °C; it carries about 8 % less at 60 °C, which is not modelled. Two wires share a screw only from 18 to 10 AWG. Loss is from the maker's table.`,
});
/** GMA fuses: resistance, seconds to melt at a steady overload, and the most volts, from Bussmann's own sheet. */
const GMA: Record<number, [ohm: number, tau: number, ac: number]> = { 1: [0.3, 0.25, 250], 2: [0.125, 0.3, 250], 4: [0.0513, 0.45, 125], 6: [0.03, 0.6, 125] };
const fuse = (amps: number, kind: 'glass' | 'cc'): PartDef => part({
  id: `fuse-${kind}-${String(amps).replace('.', '_')}`, mfr: kind === 'cc' ? 'Edison' : 'Konnect-It', mpn: kind === 'cc' ? `HCTR${amps} + Class CC holder` : `KN-F10-10 + GMA${amps}`, name: kind === 'cc' ? `Class CC time-delay fuse, ${amps} A 600 VAC, in a DIN holder` : `Fused terminal block, ${amps} A fast 5x20 mm`, cat: 'Circuit protection', vendor: 'AutomationDirect',
  model: 'ocpd', mount: 'din', look: kind === 'cc' ? 'fusecc' : 'fusetb', size: kind === 'cc' ? [17.7, 90, 62] : [8, 64.2, 43.2],
  terms: [{ id: '1', x: 0, y: kind === 'cc' ? 38 : 26, z: -8, dir: 'up', ...T, ...(kind === 'cc' ? {} : { awg: [26, 8] as [number, number], maxWires: 1 }) }, { id: '2', x: 0, y: kind === 'cc' ? -38 : -26, z: -8, dir: 'down', ...T, ...(kind === 'cc' ? {} : { awg: [26, 8] as [number, number], maxWires: 1 }) }],
  p: { fuse: true, poles: 1, amps, instant: kind === 'cc' ? 30 : 10, tripTau: kind === 'cc' ? 40 : GMA[amps][1], tripLevel: 1.8, kaic: kind === 'cc' ? 200 : 1.5, ...(kind === 'cc' ? {} : { r: GMA[amps][0], acMax: GMA[amps][2] }) }, tMax: 75, prov: 'datasheet', src: kind === 'cc' ? CUT(`HCTR${amps}`) : CUT('KN-F10'), ...(kind === 'cc' ? {} : { buy: [['KN-F10-10', 1], [`GMA${amps}`, 1]] as [string, number][] }),
  note: kind === 'cc' ? 'Class, delay type, voltage and the 200 kA interrupting rating are from the maker\'s sheets. Holder size and melting time are typical for the class.' : `The block is rated 6.3 A and 300 V, but this fuse only ${GMA[amps][2]} VAC. One wire per screw. Resistance is the maker's; melting time is read off the maker's curve, within about 20 %. The fuse sheet gives interrupting ratings for AC only, so a cautious 1.5 kA is used on 24 VDC.`,
});

/** Feed-through strip of any length. `heavy` is the 50 A block for conductors above 12 AWG. */
export const strip = (n: number, heavy = false): PartDef => {
  const pitch = heavy ? 8 : 5.1, t = { awg: [26, heavy ? 8 : 12] as [number, number], maxWires: 1, opt: true }, mpn = heavy ? 'KN-T8GRY-20' : 'KN-T12GRY-25';
  return part({
    id: `${heavy ? 'tbh' : 'tb'}-${n}`, mfr: 'Konnect-It', mpn: `${mpn} x ${n}`, name: `Feed-through terminal strip, ${n} poles${heavy ? ', 50 A' : ''}`, cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'strip', mount: 'din', look: 'strip', size: [+(pitch * n + 1.3).toFixed(1), 44.2, 42.5], buy: [[mpn, n], ['KN-ECT6GRY-25', 1]],
    terms: Array.from({ length: n }, (_, k) => { const x = (k - (n - 1) / 2) * pitch; return [{ id: `${k + 1}A`, x, y: 17, z: -2, dir: 'up' as const, ...t }, { id: `${k + 1}B`, x, y: -17, z: -2, dir: 'down' as const, ...t }]; }).flat(),
    p: { poles: n, amps: heavy ? 50 : 20, pitch }, tMax: 85, prov: 'datasheet', src: heavy ? `${AD}konnectsinglereva.pdf` : CUT('KN-T12GRY-25'),
    note: `${heavy ? '50 A, 26 to 8 AWG, and 300 V in an industrial control panel (600 V only at limited ratings, UL group D)' : '20 A, 600 V, 26 to 12 AWG'}. One wire per screw: join points with jumper bars. The block is ${heavy ? 8 : 5} mm wide, and the strip ends in a 1.3 mm cover. Sold in packs of ${heavy ? 20 : 25}.`,
  });
};
/** A 10-position aluminium bar; other lengths in saved projects are drawn at the same pitch. */
export const gndBar = (n: number): PartDef => part({
  id: n === 8 ? 'gnd-bar' : `gnd-${n}`, mfr: 'Penn-Union', mpn: n <= 10 ? 'NA-411-1' : `NA-411-1 x ${Math.ceil(n / 10)}`, name: `Equipment ground bar bonded to the backplate, ${n} positions used`, cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'gnd', mount: 'panel', look: 'gnd', size: [+(n * 7.9 + 17.8).toFixed(1), 11.2, 8.4], buy: [['NA-411-1', Math.ceil(n / 10)]],
  terms: row(Array.from({ length: n }, (_, i) => `${i + 1}`), 7.9, 0, 4, 'up', { awg: [14, 4], maxWires: 1, opt: true }), p: {}, prov: 'datasheet', src: CUT('NA-411-1'), note: 'Tin-plated aluminium, ten screws at 7.9 mm, 14 to 4 AWG copper, one wire each. Scrape the paint under its two mounting screws. The sheet gives no current rating.',
});
/** Power distribution block: one thick wire in and four thinner ones out on each pole. */
const pdb = (): PartDef => part({
  id: 'pdb-175', mfr: 'Edison', mpn: 'PB1043', name: 'Power distribution block, 3-pole 175 A, 1 in and 4 out per pole', cat: 'Power', vendor: 'AutomationDirect', model: 'pdb', mount: 'panel', look: 'pdb', size: [66, 72.4, 44.5], buy: [['PB1043', 1], ['PBC23', 1]],
  terms: [0, 1, 2].flatMap(k => { const x = (k - 1) * 20.6; return [{ id: `${k + 1}`, x, y: 24, z: -10, dir: 'up' as const, awg: [8, 0] as [number, number], maxWires: 1, opt: k > 0 }, ...[0, 1, 2, 3].map(j => ({ id: `${k + 1}${'abcd'[j]}`, x: x + (j % 2 ? 5 : -5), y: j < 2 ? -18 : -26, z: j < 2 ? -8 : -18, dir: 'down' as const, awg: [14, 4] as [number, number], maxWires: 1, opt: true }))]; }),
  p: { amps: 175, kaic: 50 }, prov: 'datasheet', src: `${AD}edisonpb.pdf`, note: 'Copper wire, 2/0 to 8 AWG in and 4 to 14 AWG out, one wire per hole. Good for 50 kA behind the fuses listed in the sheet. It is an open block, so the clear cover (PBC23) is on the order list. Where the holes sit is read off the drawing.',
});

export const PANEL_PARTS: PartDef[] = [
  part({
    id: 'mains', mfr: 'Site', mpn: 'Building supply', name: 'Incoming supply from the building', cat: 'Power', vendor: '-', model: 'mains', mount: 'field', look: 'mains', size: [120, 160, 70],
    terms: row(['L1', 'L2', 'L3', 'N', 'G'], 20, -60, 6, 'down', { awg: [16, 4], maxWires: 3, opt: true }), p: {}, prov: 'site',
    note: 'This is the building, not a product. Voltage, frequency, phases and fault current come from the project settings, and the fault current has to come from the building\'s electrician or utility.',
  }),
  psu('ps-15', 'NI', 'PS-15', '24 VDC 5 A industrial supply for CompactRIO', 'NI', [32, 124, 117], { vinMin: 90, vinMax: 264, vout: 24, iout: 5, eff: 0.894, pf: 0.56, tMax: 70, derate: [60, 70, 0.75], ocp: 'cc', limit: 1.4, droop: 0.198, startMs: 900, holdMs: 80, inputs: ['N', 'L', 'PE'], awgIn: [20, 10], awgOut: [20, 10] }, 'datasheet', 'https://docs-be.ni.com/bundle/ps-15-power-supply/raw/resource/enus/ps-15-power-supply.pdf',
    '5 A up to 60 °C, falling to 3.75 A at 70 °C, or 6 A below 45 °C. The input runs N, L, PE from the left. Past about 7 A the voltage sags along the curve in the manual, to roughly 11 A into a short. The real input selects 90-132 or 180-264 VAC by itself; nothing between is allowed. A web search of NI\'s site says this supply is discontinued and points to 789817-01.', { gap: [5, 40, 15, 20] }),
  psu('psv24-120s', 'RHINO', 'PSV24-120S', '24 VDC 5 A DIN-rail supply', 'AutomationDirect', [40, 123.6, 117.6], { vinMin: 85, vinMax: 264, vout: 24, iout: 5, eff: 0.88, pf: 0.54, tMax: 70, derate: [40, 70, 0.5], ocp: 'cc', startMs: 200, holdMs: 20, awgIn: [18, 8], awgOut: [24, 12] }, 'datasheet', 'https://cdn.automationdirect.com/static/manuals/psxinstall/PSV24-120S.pdf',
    'Full 5 A only up to 40 °C on 115 VAC or 50 °C on 230 VAC, falling to half at 70 °C. The sheet asks for 50 mm of free air above and 18 cm below. The current limit starts between 105 and 150 % of rating. Power factor is worked out from the 2.2 A input current at 115 VAC.', { gap: [10, 50, undefined, 180], retired: { on: 'September 2025', use: 'psa-24-120', src: 'https://cdn.automationdirect.com/static/support/productadvisory/PA-PP-025.pdf' } }),
  psu('ndr-240-24', 'RHINO', 'PSR-24-240', '24 VDC 10 A DIN-rail supply', 'AutomationDirect', [40, 123.6, 116.8], { vinMin: 90, vinMax: 264, vout: 24, iout: 10, eff: 0.925, pf: 0.9, tMax: 70, derate: [60, 70, 0.75], ocp: 'hiccup', limit: 1.05, startMs: 500, holdMs: 30, idleW: 0.5 }, 'datasheet', 'https://cdn.automationdirect.com/static/manuals/psxinstall/psr24240.pdf',
    '92.5 % efficient at 115 VAC and 94.5 % at 230 VAC. Full current to 60 °C, then 2.5 % less for each degree. Overload cuts in between 105 and 150 % of rating, then it switches off and tries again; the low end is used. Power factor is worked out from the 2.5 A input current at 115 VAC. Older saved projects had a MEAN WELL NDR-240-24 here, whose sheet could not be opened to check.'),
  psu('hdr-15-5', 'RHINO', 'PSV5-15S', '5 VDC 3 A slim supply', 'AutomationDirect', [21, 75, 89.5], { vinMin: 85, vinMax: 264, vout: 5, iout: 3, eff: 0.78, pf: 0.5, tMax: 70, derate: [55, 70, 0.5], ocp: 'hiccup', startMs: 3000, holdMs: 20, idleW: 0.3 }, 'datasheet', 'https://cdn.automationdirect.com/static/manuals/psxinstall/PSV5-15S.pdf',
    '78 % efficient at 115 VAC, 4 W lost at full load and 0.3 W idle. Full current to 55 °C, half at 70 °C. Can take 3 s to start on 115 VAC. Power factor is typical. Older saved projects had a MEAN WELL HDR-15-5 here, whose sheet could not be opened to check.'),
  ...[5, 10, 15, 20, 25, 30].flatMap(a => [mcb(1, a, 'C'), mcb(2, a, 'C')]), ...[4, 10, 15, 30].map(a => mcb(3, a, 'C')), ...[2, 3, 4, 5, 6, 8, 10, 13, 15, 16, 20, 25, 30].map(a => mcb(3, a, 'D')),
  fuse(1, 'glass'), fuse(2, 'glass'), fuse(4, 'glass'), fuse(6, 'glass'), fuse(5, 'cc'), fuse(10, 'cc'), fuse(15, 'cc'),
  part({
    id: 'xfmr-120', mfr: 'BLOCK', mpn: 'CT-015-048-12-0', name: 'Control transformer 240 to 120 VAC, 150 VA', cat: 'Power supplies', vendor: 'AutomationDirect', model: 'xfmr', mount: 'panel', look: 'xfmr', size: [96, 122, 117.7],
    terms: [...row(['H1', 'H2'], 30, 52, 10, 'up', T), ...row(['X1', 'X2'], 30, -52, 10, 'down', T)], p: { vpri: 240, vsec: 120, va: 150, zpu: 0.118 }, tMax: 40, prov: 'datasheet', src: `${AD.replace('specs/', 'catalogs/')}tx-transformers-and-filters.pdf`,
    note: 'Impedance 11.8 %, so a 24 V supply starting up pulls its output down further than you may expect. 22.9 W is lost in all at full load. For a 240 V feed the two primary windings are joined H1-H3 and H2-H4 with the links supplied; only the two feed terminals are drawn. Magnetising current and the split of the loss are typical.',
  }),
  part({
    id: 'relay-ice', mfr: 'AutomationDirect', mpn: '782-2C-24D + 782-2C-SKT', name: 'DPDT ice-cube relay with socket, 24 VDC coil, 15 A', cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'relay', size: [29.7, 79.2, 69.3],
    // Four rows of two, as on the socket's own drawing. Two wires in one screw have to be the same size.
    terms: ([['44', -0.7, 35], ['14', 9.4, 35], ['42', -0.7, 23], ['12', 9.4, 23], ['A2', -9, -23], ['A1', 0.4, -23], ['41', -9, -35], ['11', 0.4, -35]] as [string, number, number][]).map(([id, x, y]) => ({ id, x, y, z: Math.abs(y) > 30 ? -52 : -40, dir: y > 0 ? 'up' as const : 'down' as const, awg: [20, 12] as [number, number], maxWires: 2, ...(id[0] === 'A' ? {} : { opt: true }) })),
    buy: [['782-2C-24D', 1], ['782-2C-SKT', 1]], p: { coil: 'dc', coilV: 24, coilW: 0.9, coilTau: 0.008, tOn: 20, tOff: 20, pick: 0.8, drop: 0.1, amps: 15, weld: 150, dcBreak: 15, supp: 'none', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }, { a: '41', b: '44', t: 'no' }, { a: '41', b: '42', t: 'nc' }] }, tMax: 55, prov: 'datasheet', src: `${AD}78relays.pdf`,
    note: '640 Ω coil, pulls in by 80 % and drops out at 10 % of nominal, 20 ms response, 15 A resistive at 28 VDC or 120 VAC (CSA gives 12 A at 28 VDC). Needs at least 10 mA at 17 VDC through its contacts. The socket prints two sets of numbers: 11/12/14 is 9/1/5, 41/42/44 is 12/4/8, A1 is 13 (+) and A2 is 14 (-). Coil inductance and welding current are typical.',
  }),
  part({
    id: 'relay-slim', mfr: 'Murrelektronik', mpn: '52000', name: 'Slim SPDT interface relay, 24 VDC, 6 A, built-in diode', cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'slim', size: [6.2, 90, 70.9],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...SLIM }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...SLIM }, { id: '11', x: 0, y: -34, z: -10, dir: 'down', opt: true, ...SLIM }, { id: '12', x: 0, y: -28, z: -5, dir: 'down', opt: true, ...SLIM }, { id: '14', x: 0, y: -22, z: 0, dir: 'down', opt: true, ...SLIM }],
    p: { coil: 'dc', coilV: 24, coilW: 0.35, coilTau: 0.006, tOn: 8, tOff: 20, pick: 0.8, amps: 6, weld: 40, dcBreak: 1, rContact: 0.1, supp: 'diode', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }] }, tMax: 60, prov: 'datasheet', src: 'https://cdn.automationdirect.com/static/manuals/fujitimersm/52000datasheet.pdf',
    note: 'Works from 19.2 to 30 VDC on 14 mA. 8 ms on, 20 ms off. 6 A up to about 30 °C, falling to 1 A at 60 °C; that slope is not modelled. It only switches 1 A at 24 VDC into a coil (DC-13), and needs 100 mA to keep its contacts clean. Drop-out voltage and welding current are typical, and where the screws sit is read off the drawing. Older saved projects had a Phoenix Contact 2966171 here, whose sheet could not be opened to check.',
  }),
  ...([['contactor-24', 'dc', 24, '24 VDC coil'], ['contactor-120', 'ac', 120, '120 VAC coil']] as const).map(([id, coil, v, txt]) => { const dc = coil === 'dc', d = dc ? 136 : 109, m = -48; return part({
    id, mfr: 'Fuji Electric', mpn: `${dc ? 'SC-E03PG-24VDC' : 'SC-E03P-110VAC'} + SZ-A20T`, name: `3-pole contactor, 12 A AC-3, ${txt}, with 2 NO auxiliary block`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'contactor', size: [43, 80, d], buy: [[dc ? 'SC-E03PG-24VDC' : 'SC-E03P-110VAC', 1], ['SZ-A20T', 1]],
    terms: [...row(['A1', 'A2'], 15, 34, m, 'up', AUX), ...row(['1', '3', '5'], 13, 21, m, 'up', MAIN), ...row(['2', '4', '6'], 13, -29, m, 'down', MAIN), ...row(['53', '63'], 10, 9.5, -6, 'up', AUX), ...row(['54', '64'], 10, -18.5, -6, 'down', AUX)].map(t => (['A1', 'A2', '1', '2'].includes(t.id) ? t : { ...t, opt: true })),
    p: { coil, coilV: v, coilW: dc ? 7 : 2.8, coilVA: 9, ac3: 12, coilTau: 0.03, tOn: dc ? 47 : 15, tOff: dc ? 18 : 10, amps: 20, weld: 300, dcBreak: 5, supp: 'none', pick: 0.85, drop: 0.2, contacts: [{ a: '1', b: '2', t: 'no' }, { a: '3', b: '4', t: 'no' }, { a: '5', b: '6', t: 'no' }, { a: '53', b: '54', t: 'no', amps: 6, dcBreak: 3 }, { a: '63', b: '64', t: 'no', amps: 6, dcBreak: 3 }] }, tMax: 55, prov: 'datasheet', src: `${AD}fujimc9150.pdf`,
    note: `12 A motor duty, 20 A thermal. ${dc ? 'The coil draws a steady 7 W (0.29 A), too much for many PLC outputs.' : 'The coil holds at 9 VA and 2.8 W; its 95 VA inrush is not modelled.'} This frame has no built-in auxiliary contact, so a front-mounted block (53-54, 63-64) is included. The auxiliary contacts switch 6 A at 120 VAC or 3 A at 24 VDC. Fuji asks for a 24-hour average of 35 °C or less around it. Welding current, DC breaking on the power poles and coil inductance are typical.`,
  }); }),
  part({
    id: 'safety', mfr: 'Dold', mpn: 'LG5925-48-61-24', name: 'E-stop safety relay, dual channel, monitored reset, 3 NO + 1 NC', cat: 'Safety', vendor: 'AutomationDirect', model: 'safety', mount: 'din', look: 'safety', size: [22.5, 90, 118.1],
    terms: [...row(['A1', '13', '23', '33'], 5.5, 37.3, -6, 'up', SR), ...row(['S33', 'S34', '41', '42'], 5.5, 27, 0, 'up', SR), ...row(['S11', 'S12', 'S21', 'S22'], 5.5, -27, 0, 'down', SR), ...row(['A2', '14', '24', '34'], 5.5, -37.3, -6, 'down', SR)].map(t => (['23', '24', '33', '34', '41', '42'].includes(t.id) ? { ...t, opt: true } : t)),
    p: { coilW: 1.7, amps: 8, i2: [[35, 256], [60, 58]], dcBreak: 4, tOn: 30, tOff: 50, reset: 'monitored', contacts: [{ a: '13', b: '14', t: 'no' }, { a: '23', b: '24', t: 'no' }, { a: '33', b: '34', t: 'no' }, { a: '41', b: '42', t: 'nc' }] }, tMax: 60, prov: 'datasheet', src: `${AD}safetyrelay2chestopsafetygates.pdf`,
    note: 'Modelled with cross-fault detection and manual start selected, which is how it is delivered. Outputs close when the reset button is let go and open 50 ms after the E-stop. They switch 3 A at 230 VAC (AC-15) or 2 A at 24 VDC (DC-13; 4 A if no more often than every 10 s). Each contact carries 8 A when cool, but the squares of all three together must stay under 256 A² to 35 °C, falling to 58 A² at 60 °C. Protect the outputs with 10 A gG or a 6 A curve B breaker. Contact 41-42 is for monitoring only.',
  }),
  /* ---- Solid state relays ---- */
  part({
    id: 'ssr-d2425', mfr: 'Gefran', mpn: 'GQ-25-24-D-1-3', name: 'AC solid state relay, 25 A, 24-230 VAC, 3-32 VDC control', cat: 'Solid state relays', vendor: 'AutomationDirect', model: 'ssrac', mount: 'panel', look: 'puck', size: [44.5, 58, 27.5],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [15, 10], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [15, 10], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '4/A1+' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '3/A2-' }],
    p: { out: 'ac', amps: 25, vmin: 24, vmax: 230, vinMin: 3, vinMax: 32, von: 2.7, voff: 1, iin: 0.013, vf: 0.95, ront: 0.02, leak: 0.008, imin: 0.3, itsm: 300, zeroCross: true, rjc: 1.25, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'datasheet', src: 'https://cdn.automationdirect.com/static/manuals/gefranrelays/gq_05_2024_manual.pdf',
    note: '25 A into a heater at 40 °C on the heat sink its manual lists (1.5 °C/W), but only 5 A into a motor. Loss is 1.45 W per amp, 8 mA leaks when off, and it needs 300 mA to hold on. The split of the 1.45 V drop and the bare thermal resistance are typical. Older saved projects had a Crydom D2425 here, whose sheet could not be opened to check.',
  }),
  part({
    id: 'ssr-g3na', mfr: 'Gefran', mpn: 'GQ-15-24-D-1-3', name: 'AC solid state relay, 15 A, 24-230 VAC, 3-32 VDC control', cat: 'Solid state relays', vendor: 'AutomationDirect', model: 'ssrac', mount: 'panel', look: 'puck', size: [44.5, 58, 27.5],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [15, 10], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [15, 10], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '4/A1+' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '3/A2-' }],
    p: { out: 'ac', amps: 15, vmin: 24, vmax: 230, vinMin: 3, vinMax: 32, von: 2.7, voff: 1, iin: 0.013, vf: 1.0, ront: 0.03, leak: 0.008, imin: 0.1, itsm: 200, zeroCross: true, rjc: 1.25, rBare: 12, heatsink: 2.6 }, tMax: 80, prov: 'datasheet', src: 'https://cdn.automationdirect.com/static/manuals/gefranrelays/gq_05_2024_manual.pdf',
    note: '15 A into a heater at 40 °C on the heat sink its manual lists (2.6 °C/W), but only 3 A into a motor. Loss is 1.45 W per amp, 8 mA leaks when off, and it needs 100 mA to hold on. The split of the 1.45 V drop and the bare thermal resistance are typical. Older saved projects had an Omron G3NA-210B here, whose sheet could not be opened to check.',
  }),
  part({
    id: 'ssr-d1d40', mfr: 'Sensata / Crydom', mpn: 'D1D40', name: 'DC solid state relay, 40 A, 1-100 VDC, 3.5-32 VDC control', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrdc', mount: 'panel', look: 'puck', size: [44.5, 57.2, 23],
    terms: [{ id: '+', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '+1' }, { id: '-', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '-2' }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'dc', amps: 40, vmin: 1, vmax: 100, vinMin: 3.5, vinMax: 32, von: 3.5, voff: 1, iin: 0.012, ron: 0.02, leak: 0.0003, itsm: 120, eas: 500, rjc: 0.65, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'search', src: 'https://octopart.com/part/sensata-crydom/D1D40',
    note: 'Not checked: the maker\'s sheet could not be opened, and no current part with an open sheet matches it. Only the 40 A, 1 to 100 VDC and 3.5 to 32 VDC control ratings were confirmed. On resistance, leakage, surge, turn-off energy and thermal resistance are typical.',
  }),
  part({
    id: 'ssr-slim', mfr: 'Murrelektronik', mpn: '52519', name: 'Slim DC solid state relay, 6 A, 5-48 VDC', cat: 'Solid state relays', vendor: 'AutomationDirect', model: 'ssrdc', mount: 'din', look: 'slim', size: [6.2, 78, 70.9],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...SLIM }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...SLIM }, { id: '+', x: 0, y: -28, z: -5, dir: 'down', ...SLIM, label: '13+' }, { id: '-', x: 0, y: -34, z: -10, dir: 'down', ...SLIM, label: '14' }],
    p: { out: 'dc', amps: 6, vmin: 5, vmax: 48, vinMin: 10, vinMax: 53, von: 10, voff: 5, iin: 0.01, ron: 0.0167, leak: 0.000025, itsm: 15, eas: 60, rjc: 8, rBare: 20 }, tMax: 60, prov: 'datasheet', src: 'https://cdn.automationdirect.com/static/manuals/fujitimersm/52519datasheet.pdf',
    note: 'On above 10 V, off below 5 V, 10 mA. Drops 0.1 V at 6 A, with no derating to 60 °C, but may switch only once a second at that load. Fit a 10 A slow fuse ahead of it. Turn-off energy, surge and thermal resistance are not in the sheet, so they are typical, and where the screws sit is read off the drawing. Older saved projects had a Phoenix Contact 2966634 here, whose sheet could not be opened to check.',
  }),
  /* ---- Connection ---- */
  ...[6, 10, 16].map(n => strip(n)), strip(6, true), gndBar(8), pdb(),
  part({
    id: 'diode-tb', mfr: 'Konnect-It', mpn: 'KN-D12DR1', name: 'Terminal block with flyback diode, 1N4007, 1 A, 300 V block', cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'diode', mount: 'din', look: 'fusetb', size: [5, 64, 60], buy: [['KN-D12DR1', 1], ['KN-ECDGRY', 1]],
    terms: ([['K', 21, -6, 'up'], ['K2', -21, -6, 'down'], ['A', 28, -24, 'up'], ['A2', -28, -24, 'down']] as [string, number, number, 'up' | 'down'][]).map(([id, y, z, dir]) => ({ id, x: 0, y, z, dir, awg: [26, 12] as [number, number], maxWires: 1, ...(id.length > 1 ? { opt: true, label: id[0] } : {}) })), p: { imax: 1 }, tMax: 85, prov: 'datasheet', src: `${AD}konnectdbl.pdf`,
    note: 'Double-level block with a 1N4007 between its levels: anode on the lower level, cathode on the upper. Both ends of a level are joined, and each takes one wire, 26 to 12 AWG. The diode stands 1000 V, the block 300 V. Good from -55 to +85 °C.',
  }),
];

/* ---- Enclosures ---- */
const DEPTH: Record<number, number> = { 8: 229, 12: 331 };
/** Clear room from the face of the back plate to the inside of the door, worked out from the maker's drawings. */
const CLEAR: Record<number, number> = { 8: 198, 12: 300 };
/** Steel in the box and its plate, J/K, from the drawings' sizes and gauges with textbook density and specific heat. */
const HEATCAP: Record<string, number> = { '16x16x8': 5800, '24x20x8': 10400, '24x24x8': 12200, '30x24x8': 14800, '30x30x8': 18100, '36x24x8': 17500, '36x24x12': 19700, '36x30x8': 21300, '36x30x12': 23700, '36x36x8': 25100, '36x36x12': 27700, '42x30x8': 24500, '42x30x12': 27200, '42x36x12': 31700, '48x36x12': 35700, '60x36x12': 43700 };
/** The plate is 3 in smaller than the box, and the sheet rounds 21 in to 533 mm. */
const plate = (inches: number) => (inches === 24 ? 533 : Math.round(inches * 25.4) - 76);
/** Boxes the first projects were saved with keep their short ids. */
const OLD: Record<string, [string, number[]]> = { '16x20x8': ['enc-20x16', [120, -30]], '24x24x8': ['enc-24x24', [165, 0, -160]], '24x30x8': ['enc-30x24', [240, 75, -95, -250]], '30x36x12': ['enc-36x30', [315, 130, -60, -255]] };
export const ENCLOSURES: PartDef[] = BOXES.map(([inH, inW, inD, , sub]) => {
  // Free area per the usual rule: all faces except the one against the wall.
  const w = Math.round(inW * 25.4), h = Math.round(inH * 25.4), d = DEPTH[inD], area = (w * h + 2 * h * d + 2 * w * d) * 1e-6, mpn = boxMpn(inH, inW, inD), old = OLD[`${inW}x${inH}x${inD}`], ih = h - 76, n = Math.max(1, Math.floor((ih - 40) / 160)), rails = old?.[1] ?? Array.from({ length: n }, (_, i) => Math.round(ih / 2 - (ih / n) * (i + 0.5)));
  return part({ id: old?.[0] ?? `enc-${inH}x${inW}x${inD}`, mfr: 'Wiegmann', mpn, name: `Steel wall-mount, NEMA 12/13, ${inH} x ${inW} x ${inD} in`, cat: 'Enclosures', vendor: 'AutomationDirect', model: 'enclosure', mount: 'panel', look: 'enc', size: [w, h, d], terms: [], buy: [[mpn, 1], [sub, 1]],
    p: { area, k: 5.5, clear: CLEAR[inD], heatCap: HEATCAP[`${inH}x${inW}x${inD}`] ?? 9000 * area + 1500, rails, inner: [plate(inW), plate(inH)], sub }, prov: 'datasheet', src: `${AD}n12sdwm.pdf`, note: `The backplate is the ${sub} subpanel, bought separately and 3 in smaller than the box each way. From the plate to the inside of the door there are ${CLEAR[inD]} mm, worked out from the drawings. Heat loss uses k = 5.5 W/m²K for painted sheet steel in still indoor air (Rittal).` });
});

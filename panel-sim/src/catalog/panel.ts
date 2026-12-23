import type { PartDef, Provenance } from '../types';
import { opt, part, row } from './build';
import { BOXES, boxMpn, fazMpn } from './prices';

const AD = 'https://cdn.automationdirect.com/static/specs/', CUT = (n: string) => `${AD}cutsheet/${n}_cutsheet.pdf`;
const T = { awg: [22, 10] as [number, number], maxWires: 2 };

export const psu = (id: string, mfr: string, mpn: string, name: string, vendor: string, size: [number, number, number], p: Record<string, any>, prov: Provenance, src: string, note: string, more: Partial<PartDef> = {}): PartDef => part({
  id, mfr, mpn, name, cat: 'Power supplies', vendor, model: 'psu', mount: 'din', look: 'psu', size,
  terms: [...row(['+', '-'], Math.min(9, size[0] / 4), size[1] / 2 - 9, 4, 'up', { ...T, maxWires: 3 }), ...row(['L', 'N', 'PE'], Math.min(9, size[0] / 4), -size[1] / 2 + 9, 4, 'down', T)],
  p: { holdMs: 20, startMs: 500, limit: 1.1, ocp: 'cc', ...p }, tMax: p.tMax ?? 60, prov, src, note, ...more,
});
const mcb = (poles: number, amps: number, curve: string): PartDef => part({
  id: `mcb-${curve.toLowerCase()}${amps}-${poles}p`, mfr: 'Eaton', mpn: fazMpn(poles, curve, amps), name: `Miniature breaker, UL 489, ${poles}-pole ${amps} A, curve ${curve}`, cat: 'Circuit protection', vendor: 'AutomationDirect, DigiKey',
  model: 'ocpd', mount: 'din', look: 'mcb', size: [17.7 * poles, 105, 73],
  terms: Array.from({ length: poles }, (_, k) => { const x = (k - (poles - 1) / 2) * 17.7, t = { awg: [18, 6] as [number, number], maxWires: 2 }; return [{ id: `${2 * k + 1}`, x, y: 44, z: -8, dir: 'up' as const, ...t }, { id: `${2 * k + 2}`, x, y: -44, z: -8, dir: 'down' as const, ...t }]; }).flat(),
  p: { poles, amps, instant: curve === 'C' ? 7.5 : curve === 'D' ? 15 : 4, tripTau: 60, tripLevel: 1.44, kaic: 10, acMax: 277 }, tMax: 60, prov: 'datasheet', src: `${AD}eatonfazna.pdf`,
  note: `Trips instantly somewhere between ${curve === 'C' ? '5 and 10' : curve === 'D' ? '10 and 20' : '3 and 5'} times its rating (the middle is used here) and holds 1.13 times for an hour. Rated at 40 °C; it carries about 8 % less at 60 °C, which is not modelled.`,
});
const fuse = (amps: number, kind: 'glass' | 'cc'): PartDef => part({
  id: `fuse-${kind}-${String(amps).replace('.', '_')}`, mfr: kind === 'cc' ? 'Edison' : 'Konnect-It', mpn: kind === 'cc' ? `HCTR${amps} + Class CC holder` : `KN-F10-10 + GMA${amps}`, name: kind === 'cc' ? `Class CC time-delay fuse, ${amps} A 600 VAC, in a DIN holder` : `Fused terminal block, ${amps} A fast 5x20 mm`, cat: 'Circuit protection', vendor: 'AutomationDirect',
  model: 'ocpd', mount: 'din', look: kind === 'cc' ? 'fusecc' : 'fusetb', size: kind === 'cc' ? [17.7, 90, 62] : [8, 64.2, 43.2],
  terms: [{ id: '1', x: 0, y: kind === 'cc' ? 38 : 26, z: -8, dir: 'up', ...T, ...(kind === 'cc' ? {} : { awg: [26, 8] as [number, number] }) }, { id: '2', x: 0, y: kind === 'cc' ? -38 : -26, z: -8, dir: 'down', ...T, ...(kind === 'cc' ? {} : { awg: [26, 8] as [number, number] }) }],
  p: { fuse: true, poles: 1, amps, instant: kind === 'cc' ? 30 : 10, tripTau: kind === 'cc' ? 40 : 6, tripLevel: 1.8, kaic: kind === 'cc' ? 200 : 1.5 }, tMax: 75, prov: 'datasheet', src: kind === 'cc' ? CUT(`HCTR${amps}`) : CUT('KN-F10'), ...(kind === 'cc' ? {} : { buy: [['KN-F10-10', 1], [`GMA${amps}`, 1]] as [string, number][] }),
  note: kind === 'cc' ? 'Class, delay type and voltage are from the cut sheet. Holder size, melting time and 200 kA interrupting rating are typical for the class.' : 'The block is rated 6.3 A and 300 V. Melting time is typical. The fuse sheet gives interrupting ratings for AC only, so a cautious 1.5 kA is used on 24 VDC.',
});

/** Feed-through strip of any length. `heavy` is the 50 A block for conductors above 12 AWG. */
export const strip = (n: number, heavy = false): PartDef => {
  const pitch = heavy ? 8 : 5.1, t = { awg: [26, heavy ? 8 : 12] as [number, number], maxWires: 2, opt: true }, mpn = heavy ? 'KN-T8GRY-20' : 'KN-T12GRY-25';
  return part({
    id: `${heavy ? 'tbh' : 'tb'}-${n}`, mfr: 'Konnect-It', mpn: `${mpn} x ${n}`, name: `Feed-through terminal strip, ${n} poles${heavy ? ', 50 A' : ''}`, cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'strip', mount: 'din', look: 'strip', size: [pitch * n, 50, 45], buy: [[mpn, n]],
    terms: Array.from({ length: n }, (_, k) => { const x = (k - (n - 1) / 2) * pitch; return [{ id: `${k + 1}A`, x, y: 17, z: -2, dir: 'up' as const, ...t }, { id: `${k + 1}B`, x, y: -17, z: -2, dir: 'down' as const, ...t }]; }).flat(),
    p: { poles: n, amps: heavy ? 50 : 20, pitch }, tMax: 105, prov: 'datasheet', src: heavy ? `${AD}konnectsingle.pdf` : CUT('KN-T12GRY-25'),
    note: `${heavy ? '50 A, 600 V, 26 to 8 AWG' : '20 A, 600 V, 26 to 12 AWG'}. The block is ${heavy ? 8 : 5} mm wide. Sold in packs of ${heavy ? 20 : 25}. Temperature limit and how many wires fit each screw are typical.`,
  });
};
export const gndBar = (n: number): PartDef => part({
  id: n === 8 ? 'gnd-bar' : `gnd-${n}`, mfr: 'Generic', mpn: `Ground bar, ${n} positions`, name: 'Equipment ground bar bonded to the backplate', cat: 'Terminals and wiring', vendor: 'McMaster-Carr, AutomationDirect', model: 'gnd', mount: 'panel', look: 'gnd', size: [10 * n + 10, 14, 14],
  terms: row(Array.from({ length: n }, (_, i) => `${i + 1}`), 10, 0, 6, 'up', { awg: [14, 4], maxWires: 1, opt: true }), p: {}, prov: 'typical',
});

export const PANEL_PARTS: PartDef[] = [
  part({
    id: 'mains', mfr: 'Site', mpn: 'Building supply', name: 'Incoming supply from the building', cat: 'Power', vendor: '-', model: 'mains', mount: 'field', look: 'mains', size: [120, 160, 70],
    terms: row(['L1', 'L2', 'L3', 'N', 'G'], 20, -60, 6, 'down', { awg: [16, 4], maxWires: 3, opt: true }), p: {}, prov: 'typical',
    note: 'Voltage, frequency, phases and fault current come from the project settings.',
  }),
  psu('ps-15', 'NI', 'PS-15', '24 VDC 5 A industrial supply for CompactRIO', 'NI', [32, 124, 117], { vinMin: 90, vinMax: 264, vout: 24, iout: 5, eff: 0.894, pf: 0.56, tMax: 60, ocp: 'cc', limit: 1.4, droop: 0.198, startMs: 900, holdMs: 80 }, 'datasheet', 'https://docs-be.ni.com/bundle/ps-15-power-supply/raw/resource/enus/ps-15-power-supply.pdf',
    '5 A up to 60 °C, or 6 A below 45 °C. Past about 7 A the voltage sags along the curve in the manual, to roughly 11 A into a short. The real input selects 90-132 or 180-264 VAC by itself; nothing between is allowed. A web search of NI\'s site says this supply is discontinued and points to 789817-01.'),
  psu('psv24-120s', 'RHINO', 'PSV24-120S', '24 VDC 5 A DIN-rail supply', 'AutomationDirect', [40, 123.6, 117.6], { vinMin: 85, vinMax: 264, vout: 24, iout: 5, eff: 0.88, pf: 0.6, tMax: 50, ocp: 'cc', startMs: 200, holdMs: 20 }, 'datasheet', 'https://cdn.automationdirect.com/static/manuals/psxinstall/PSV24-120S.pdf',
    'Full 5 A only up to 40 °C on 115 VAC or 50 °C on 230 VAC; it derates above that. The current limit starts between 105 and 150 % of rating. Power factor is worked out from the 2.2 A input current at 115 VAC.', { retired: { on: 'September 2025', use: 'psa-24-120', src: 'https://cdn.automationdirect.com/static/support/productadvisory/PA-PP-025.pdf' } }),
  psu('ndr-240-24', 'MEAN WELL', 'NDR-240-24', '24 VDC 10 A DIN-rail supply', 'DigiKey', [63, 125.2, 113.5], { vinMin: 90, vinMax: 264, vout: 24, iout: 10, eff: 0.885, pf: 0.98, tMax: 60, limit: 1.15 }, 'search', 'https://www.arrow.com/en/products/ndr-240-24/mean-well-enterprises',
    '88.5 % efficient; overload limit between 105 and 130 %. Input range, power factor and temperature limit are typical.'),
  psu('hdr-15-5', 'MEAN WELL', 'HDR-15-5', '5 VDC 2.4 A slim supply', 'DigiKey', [17.5, 90, 54.5], { vinMin: 85, vinMax: 264, vout: 5, iout: 2.4, eff: 0.8, pf: 0.5, tMax: 50, ocp: 'hiccup' }, 'search', 'https://farnell.com/datasheets/4499101.pdf',
    'Output, input range, width and 80 % efficiency come from distributor listings. Power factor, overload behaviour and temperature limit are typical.'),
  ...[5, 10, 15, 20, 25, 30].flatMap(a => [mcb(1, a, 'C'), mcb(2, a, 'C')]), ...[4, 10, 15, 30].map(a => mcb(3, a, 'C')), ...[2, 3, 4, 5, 6, 8, 10, 13, 15, 16, 20, 25, 30].map(a => mcb(3, a, 'D')),
  fuse(1, 'glass'), fuse(2, 'glass'), fuse(4, 'glass'), fuse(6, 'glass'), fuse(5, 'cc'), fuse(10, 'cc'), fuse(15, 'cc'),
  part({
    id: 'xfmr-120', mfr: 'Generic', mpn: 'Control transformer 480/240:120, 150 VA', name: 'Control transformer 240 to 120 VAC, 150 VA', cat: 'Power supplies', vendor: 'AutomationDirect', model: 'xfmr', mount: 'panel', look: 'xfmr', size: [95, 80, 90],
    terms: [...row(['H1', 'H2'], 30, 32, 10, 'up', T), ...row(['X1', 'X2'], 30, -32, 10, 'down', T)], p: { vpri: 240, vsec: 120, va: 150, zpu: 0.06 }, tMax: 40, prov: 'typical',
  }),
  part({
    id: 'relay-ice', mfr: 'AutomationDirect', mpn: '782-2C-24D + 782-2C-SKT', name: 'DPDT ice-cube relay with socket, 24 VDC coil, 15 A', cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'relay', size: [29.7, 79.2, 62],
    terms: [...opt(['12', '14', '22', '24'], row(['12', '22', '14', '24'], 6.6, 33, -12, 'up', T)), ...opt(['11', '21'], row(['A1', '11', '21', 'A2'], 6.6, -33, -12, 'down', T))],
    buy: [['782-2C-24D', 1], ['782-2C-SKT', 1]], p: { coil: 'dc', coilV: 24, coilW: 0.9, coilTau: 0.008, tOn: 20, tOff: 20, pick: 0.8, drop: 0.1, amps: 15, weld: 150, dcBreak: 15, supp: 'none', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }, { a: '21', b: '24', t: 'no' }, { a: '21', b: '22', t: 'nc' }] }, tMax: 55, prov: 'datasheet', src: `${AD}78relays.pdf`,
    note: '640 Ω coil, pulls in by 80 % and drops out at 10 % of nominal, 20 ms response, 15 A at 28 VDC or 120 VAC. Needs at least 10 mA at 17 VDC through its contacts. Overall depth, coil inductance and welding current are typical; the socket also prints its own terminal numbers.',
  }),
  part({
    id: 'relay-slim', mfr: 'Phoenix Contact', mpn: 'PLC-RSC-24DC/21 (2966171)', name: 'Slim SPDT interface relay, 24 VDC, 6 A, built-in diode', cat: 'Relays and contactors', vendor: 'DigiKey', model: 'relay', mount: 'din', look: 'slim', size: [6.2, 80, 94],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...T }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...T }, { id: '11', x: 0, y: -34, z: -10, dir: 'down', opt: true, ...T }, { id: '12', x: 0, y: -28, z: -5, dir: 'down', opt: true, ...T }, { id: '14', x: 0, y: -22, z: 0, dir: 'down', opt: true, ...T }],
    p: { coil: 'dc', coilV: 24, coilW: 0.216, coilTau: 0.006, tOn: 5, tOff: 8, pick: 0.77, amps: 6, weld: 40, dcBreak: 6, supp: 'diode', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }] }, tMax: 60, prov: 'search', src: 'https://www.phoenixcontact.com/product/2966171',
    note: '18.5 to 33.6 VDC input, 9 mA, 5 ms on and 8 ms off, 6 A continuous. Welding current, DC breaking capacity and terminal positions are typical.',
  }),
  ...([['contactor-24', 'dc', 24, '24 VDC coil'], ['contactor-120', 'ac', 120, '120 VAC coil']] as const).map(([id, coil, v, txt]) => { const dc = coil === 'dc', d = dc ? 136 : 109, m = dc ? -48 : -28; return part({
    id, mfr: 'Fuji Electric', mpn: `${dc ? 'SC-E03PG-24VDC' : 'SC-E03P-110VAC'} + SZ-A20T`, name: `3-pole contactor, 12 A AC-3, ${txt}, with 2 NO auxiliary block`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'contactor', size: [43, 80, d], buy: [[dc ? 'SC-E03PG-24VDC' : 'SC-E03P-110VAC', 1], ['SZ-A20T', 1]],
    terms: [...row(['A1', 'A2'], 15, 34, m, 'up', T), ...row(['1', '3', '5'], 13, 21, m, 'up', T), ...row(['2', '4', '6'], 13, -29, m, 'down', T), ...row(['13', '23'], 13, 13, -6, 'up', T), ...row(['14', '24'], 13, -13, -6, 'down', T)].map(t => (['A1', 'A2', '1', '2'].includes(t.id) ? t : { ...t, opt: true })),
    p: { coil, coilV: v, coilW: 7, coilVA: 9, coilTau: 0.03, tOn: dc ? 47 : 15, tOff: dc ? 18 : 10, amps: 20, weld: 300, dcBreak: 5, supp: 'none', pick: 0.85, drop: 0.2, contacts: [{ a: '1', b: '2', t: 'no' }, { a: '3', b: '4', t: 'no' }, { a: '5', b: '6', t: 'no' }, { a: '13', b: '14', t: 'no', amps: 6 }, { a: '23', b: '24', t: 'no', amps: 6 }] }, tMax: 55, prov: 'datasheet', src: `${AD}fujimc9150.pdf`,
    note: `12 A motor duty, 20 A thermal. ${dc ? 'The coil draws a steady 7 W (0.29 A), too much for many PLC outputs.' : 'The coil holds at 9 VA; its 95 VA inrush is not modelled.'} This frame has no built-in auxiliary contact, so a front-mounted block is included. Terminal numbers on the block, welding current, DC breaking and coil inductance are typical.`,
  }); }),
  part({
    id: 'overload', mfr: 'Fuji Electric', mpn: 'TK-E02-420', name: 'Thermal overload relay, 2.8 to 4.2 A, class 10A', cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'overload', mount: 'din', look: 'overload', size: [45, 70, 80],
    terms: [...row(['1', '3', '5'], 12, 29, -8, 'up', T), ...row(['2', '4', '6'], 12, -29, -8, 'down', T), ...row(['95', '96', '97', '98'], 9, -18, 4, 'down', { ...T, opt: true })],
    p: { fla: 3.6, flaMin: 2.8, flaMax: 4.2 }, tMax: 55, prov: 'datasheet', src: CUT('TK-E02-420'),
    note: 'Dial range, trip class, phase-loss sensitivity and 1 NO + 1 NC contacts are from the cut sheet. Size and the exact trip curve are typical. It really mounts directly on the contactor; it is drawn separately here so the wiring can be seen.',
  }),
  part({
    id: 'safety', mfr: 'Dold', mpn: 'LG5925-48-61-24', name: 'E-stop safety relay, dual channel, monitored reset, 3 NO + 1 NC', cat: 'Safety', vendor: 'AutomationDirect', model: 'safety', mount: 'din', look: 'safety', size: [22.5, 90, 118.1],
    terms: [...row(['A1', 'S11', 'S12', 'S33'], 5.2, 40, -6, 'up', T), ...row(['S21', 'S22', 'S34', 'A2'], 5.2, 32, 0, 'up', T), ...row(['13', '23', '33', '41'], 5.2, -32, 0, 'down', T), ...row(['14', '24', '34', '42'], 5.2, -40, -6, 'down', T)].map(t => (['23', '24', '33', '34', '41', '42'].includes(t.id) ? { ...t, opt: true } : t)),
    p: { coilW: 1.7, amps: 8, dcBreak: 4, tOn: 30, tOff: 50, reset: 'monitored', contacts: [{ a: '13', b: '14', t: 'no' }, { a: '23', b: '24', t: 'no' }, { a: '33', b: '34', t: 'no' }, { a: '41', b: '42', t: 'nc' }] }, tMax: 60, prov: 'datasheet', src: `${AD}safetyrelay2chestopsafetygates.pdf`,
    note: 'Modelled with cross-fault detection and manual start selected. Outputs open 50 ms after the button and switch 3 A at 230 VAC (AC-15) or 4 A at 24 VDC (DC-13), 8 A continuous. Check the real switch settings and terminal positions against the manual.',
  }),
  /* ---- Solid state relays ---- */
  part({
    id: 'ssr-d2425', mfr: 'Sensata / Crydom', mpn: 'D2425', name: 'AC solid state relay, 25 A, 24-280 VAC, 3-32 VDC control', cat: 'Solid state relays', vendor: 'DigiKey, McMaster-Carr', model: 'ssrac', mount: 'panel', look: 'puck', size: [44.5, 57.2, 23],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'ac', amps: 25, vmin: 24, vmax: 280, vinMin: 3, vinMax: 32, von: 3, voff: 1, iin: 0.01, vf: 0.85, ront: 0.012, leak: 0.010, imin: 0.04, itsm: 250, zeroCross: true, rjc: 1.02, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'search', src: 'https://www.artisantg.com/info/crydom_series_1_datasheet.pdf',
    note: 'Load range, 10 mA leakage, 40 mA minimum load, 250 A surge, 1.02 °C/W and the 1.6 V peak drop match the Series 1 table. Some later versions leak only 1 mA. Input current, thresholds and the heat sinks are typical.',
  }),
  part({
    id: 'ssr-g3na', mfr: 'Omron', mpn: 'G3NA-210B-UTU DC5-24', name: 'AC solid state relay, 10 A, 24-240 VAC, 5-24 VDC control', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrac', mount: 'panel', look: 'puck', size: [43, 58, 27],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 10], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 10], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'ac', amps: 10, vmin: 19, vmax: 264, vinMin: 4, vinMax: 30, von: 4, voff: 1, iin: 0.007, vf: 1.0, ront: 0.03, leak: 0.010, imin: 0.1, itsm: 150, zeroCross: true, rjc: 1.5, rBare: 13, heatsink: 3 }, tMax: 80, prov: 'search', src: 'https://www.ia.omron.com/data_pdf/cat/g3na_j166-e1_2_12.pdf',
    note: '10 A with a heat sink, 5 to 24 VDC control, 1.6 V maximum drop, 150 A surge. Sources disagree on leakage (5 or 10 mA), so the higher is used. Thresholds, load range and thermal resistance are typical.',
  }),
  part({
    id: 'ssr-d1d40', mfr: 'Sensata / Crydom', mpn: 'D1D40', name: 'DC solid state relay, 40 A, 1-100 VDC, 3.5-32 VDC control', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrdc', mount: 'panel', look: 'puck', size: [44.5, 57.2, 23],
    terms: [{ id: '+', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '+1' }, { id: '-', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '-2' }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'dc', amps: 40, vmin: 1, vmax: 100, vinMin: 3.5, vinMax: 32, von: 3.5, voff: 1, iin: 0.012, ron: 0.02, leak: 0.0003, itsm: 120, eas: 500, rjc: 0.65, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'search', src: 'https://octopart.com/part/sensata-crydom/D1D40',
    note: 'Only the 40 A, 1 to 100 VDC and 3.5 to 32 VDC control ratings were confirmed. On resistance, leakage, surge, turn-off energy and thermal resistance are typical.',
  }),
  part({
    id: 'ssr-slim', mfr: 'Phoenix Contact', mpn: 'PLC-OSC-24DC/24DC/2 (2966634)', name: 'Slim DC solid state relay, 3 A, 3-33 VDC', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrdc', mount: 'din', look: 'slim', size: [6.2, 80, 94],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...T }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...T }, { id: '+', x: 0, y: -28, z: -5, dir: 'down', ...T }, { id: '-', x: 0, y: -34, z: -10, dir: 'down', ...T }],
    p: { out: 'dc', amps: 3, vmin: 3, vmax: 33, vinMin: 19.2, vinMax: 28.8, von: 19.2, voff: 9.6, iin: 0.0085, ron: 0.067, leak: 0.00001, itsm: 15, eas: 60, rjc: 8, rBare: 20 }, tMax: 60, prov: 'search', src: 'https://www.phoenixcontact.com/en-us/products/solid-state-relay-module-plc-osc-24dc-24dc-2-2966634',
    note: 'On above 19.2 V, off below 9.6 V, 8.5 mA input; 3 to 33 VDC, 3 A, 15 A for 10 ms, 200 mV drop. Leakage, turn-off energy, thermal resistance and terminal positions are typical.',
  }),
  /* ---- Connection ---- */
  ...[6, 10, 16].map(n => strip(n)), strip(6, true), gndBar(8),
  part({
    id: 'diode-tb', mfr: 'Konnect-It', mpn: 'KN-D12DR1', name: 'Terminal block with flyback diode, 1N4007, 1 A 1000 V', cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'diode', mount: 'din', look: 'fusetb', size: [6.2, 60, 50],
    terms: [{ id: 'K', x: 0, y: 24, z: -6, dir: 'up', ...T }, { id: 'A', x: 0, y: -24, z: -6, dir: 'down', ...T }], p: { imax: 1 }, tMax: 85, prov: 'datasheet', src: `${AD}konnectdbl.pdf`,
    note: 'A double-level block with a 1N4007 between its levels, 26 to 12 AWG. Mark the cathode level when you label it. Size here is typical and the temperature limit is a cautious guess.',
  }),
];

/* ---- Enclosures ---- */
const DEPTH: Record<number, number> = { 8: 229, 10: 280, 12: 331, 16: 433 };
/** Boxes the first projects were saved with keep their short ids. */
const OLD: Record<string, [string, number[]]> = { '16x20x8': ['enc-20x16', [120, -30]], '24x24x8': ['enc-24x24', [165, 0, -160]], '24x30x8': ['enc-30x24', [240, 75, -95, -250]], '30x36x12': ['enc-36x30', [315, 130, -60, -255]] };
export const ENCLOSURES: PartDef[] = BOXES.map(([inH, inW, inD, , sub]) => {
  // Free area per the usual rule: all faces except the one against the wall.
  const w = Math.round(inW * 25.4), h = Math.round(inH * 25.4), d = DEPTH[inD], area = (w * h + 2 * h * d + 2 * w * d) * 1e-6, mpn = boxMpn(inH, inW, inD), old = OLD[`${inW}x${inH}x${inD}`], ih = h - 76, n = Math.max(1, Math.floor((ih - 40) / 160)), rails = old?.[1] ?? Array.from({ length: n }, (_, i) => Math.round(ih / 2 - (ih / n) * (i + 0.5)));
  return part({ id: old?.[0] ?? `enc-${inH}x${inW}x${inD}`, mfr: 'Wiegmann', mpn, name: `Steel wall-mount, NEMA 12/13, ${inH} x ${inW} x ${inD} in`, cat: 'Enclosures', vendor: 'AutomationDirect', model: 'enclosure', mount: 'panel', look: 'enc', size: [w, h, d], terms: [], buy: [[mpn, 1], [sub, 1]],
    p: { area, k: 5.5, heatCap: 9000 * area + 1500, rails, inner: [w - 76, h - 76], sub }, prov: 'datasheet', src: `${AD}n12sdwm.pdf`, note: `The backplate is the ${sub} subpanel, bought separately and 3 in smaller than the box each way. Heat loss uses k = 5.5 W/m²K for painted sheet steel in still indoor air (Rittal).` });
});

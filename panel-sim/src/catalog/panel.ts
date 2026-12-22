import type { PartDef } from '../types';
import { opt, part, row } from './build';

const AD = 'https://cdn.automationdirect.com/static/specs/';
const T = { awg: [22, 10] as [number, number], maxWires: 2 };

const psu = (id: string, mfr: string, mpn: string, name: string, vendor: string, size: [number, number, number], p: Record<string, any>, src?: string): PartDef => part({
  id, mfr, mpn, name, cat: 'Power supplies', vendor, model: 'psu', mount: 'din', look: 'psu', size,
  terms: [...row(['+', '-'], Math.min(9, size[0] / 4), size[1] / 2 - 9, 4, 'up', { ...T, maxWires: 3 }), ...row(['L', 'N', 'PE'], Math.min(9, size[0] / 4), -size[1] / 2 + 9, 4, 'down', T)],
  p: { holdMs: 20, startMs: 500, limit: 1.1, ocp: 'cc', ...p }, tMax: p.tMax ?? 60, prov: 'typical', src,
});
const mcb = (poles: number, amps: number, curve: string): PartDef => part({
  id: `mcb-${curve.toLowerCase()}${amps}-${poles}p`, mfr: 'Eaton', mpn: `FAZ-${curve}${amps}/${poles}-NA`, name: `Miniature breaker, UL 489, ${poles}-pole ${amps} A, curve ${curve}`, cat: 'Circuit protection', vendor: 'AutomationDirect, DigiKey',
  model: 'ocpd', mount: 'din', look: 'mcb', size: [17.7 * poles, 105, 70],
  terms: Array.from({ length: poles }, (_, k) => { const x = (k - (poles - 1) / 2) * 17.7; return [{ id: `${2 * k + 1}`, x, y: 44, z: -8, dir: 'up' as const, ...T }, { id: `${2 * k + 2}`, x, y: -44, z: -8, dir: 'down' as const, ...T }]; }).flat(),
  p: { poles, amps, instant: curve === 'C' ? 7.5 : curve === 'D' ? 15 : 4, tripTau: 60, tripLevel: 1.44, kaic: 10, acMax: 277 }, tMax: 75, prov: 'typical', src: `${AD}faz.pdf`,
});
const fuse = (amps: number, kind: 'glass' | 'cc'): PartDef => part({
  id: `fuse-${kind}-${amps}`, mfr: kind === 'cc' ? 'Edison' : 'Konnect-It', mpn: kind === 'cc' ? `CHCC1DU + HCTR${amps}` : `Fuse block + ${amps} A 5x20 fuse`, name: kind === 'cc' ? `Class CC holder with ${amps} A time-delay fuse` : `Fused terminal block, ${amps} A fast 5x20 mm`, cat: 'Circuit protection', vendor: 'AutomationDirect',
  model: 'ocpd', mount: 'din', look: kind === 'cc' ? 'fusecc' : 'fusetb', size: kind === 'cc' ? [17.7, 90, 62] : [8.2, 72, 58],
  terms: [{ id: '1', x: 0, y: kind === 'cc' ? 38 : 30, z: -8, dir: 'up', ...T }, { id: '2', x: 0, y: kind === 'cc' ? -38 : -30, z: -8, dir: 'down', ...T }],
  p: { fuse: true, poles: 1, amps, instant: kind === 'cc' ? 30 : 10, tripTau: kind === 'cc' ? 40 : 6, tripLevel: 1.8, kaic: kind === 'cc' ? 200 : 1.5 }, tMax: 75, prov: 'typical',
});

export const PANEL_PARTS: PartDef[] = [
  part({
    id: 'mains', mfr: 'Site', mpn: 'Building supply', name: 'Incoming supply from the building', cat: 'Power', vendor: '-', model: 'mains', mount: 'field', look: 'mains', size: [120, 160, 70],
    terms: row(['L1', 'L2', 'L3', 'N', 'G'], 20, -60, 6, 'down', { awg: [16, 4], maxWires: 3, opt: true }), p: {}, prov: 'typical',
    note: 'Voltage, frequency, phases and fault current come from the project settings.',
  }),
  psu('ps-15', 'NI', 'PS-15', '24 VDC 5 A industrial supply for CompactRIO', 'NI', [40, 124, 117], { vinMin: 90, vinMax: 264, vout: 24, iout: 5, eff: 0.9, pf: 0.95, tMax: 70, ocp: 'cc' }, 'https://www.ni.com/docs/en-US/bundle/ps-15-specs'),
  psu('psb24-120s', 'RHINO', 'PSB24-120S-P', '24 VDC 5 A DIN-rail supply', 'AutomationDirect', [50, 121, 120], { vinMin: 90, vinMax: 264, vout: 24, iout: 5, eff: 0.87, pf: 0.95, tMax: 50 }, `${AD}psbseries.pdf`),
  psu('ndr-240-24', 'MEAN WELL', 'NDR-240-24', '24 VDC 10 A DIN-rail supply', 'DigiKey', [63, 125.2, 113.5], { vinMin: 90, vinMax: 264, vout: 24, iout: 10, eff: 0.88, pf: 0.98, tMax: 60 }, 'https://www.meanwell.com/productPdf.aspx?i=478'),
  psu('hdr-15-5', 'MEAN WELL', 'HDR-15-5', '5 VDC 2.4 A slim supply', 'DigiKey', [17.5, 90, 54.5], { vinMin: 85, vinMax: 264, vout: 5, iout: 2.4, eff: 0.8, pf: 0.5, tMax: 50, ocp: 'hiccup' }, 'https://www.meanwell.com/productPdf.aspx?i=638'),
  mcb(1, 5, 'C'), mcb(1, 10, 'C'), mcb(1, 15, 'C'), mcb(1, 20, 'C'), mcb(3, 10, 'D'), mcb(3, 15, 'C'), mcb(3, 30, 'C'),
  fuse(1, 'glass'), fuse(2, 'glass'), fuse(4, 'glass'), fuse(5, 'cc'), fuse(10, 'cc'), fuse(15, 'cc'),
  part({
    id: 'xfmr-120', mfr: 'Generic', mpn: 'Control transformer 480/240:120, 150 VA', name: 'Control transformer 240 to 120 VAC, 150 VA', cat: 'Power supplies', vendor: 'AutomationDirect', model: 'xfmr', mount: 'panel', look: 'xfmr', size: [95, 80, 90],
    terms: [...row(['H1', 'H2'], 30, 32, 10, 'up', T), ...row(['X1', 'X2'], 30, -32, 10, 'down', T)], p: { vpri: 240, vsec: 120, va: 150, zpu: 0.06 }, tMax: 40, prov: 'typical',
  }),
  part({
    id: 'relay-ice', mfr: 'IDEC', mpn: 'RH2B-ULDC24V + SH2B-05', name: 'DPDT ice-cube relay, 24 VDC coil, 10 A', cat: 'Relays and contactors', vendor: 'DigiKey, McMaster-Carr', model: 'relay', mount: 'din', look: 'relay', size: [22, 70, 62],
    terms: [...opt(['12', '14', '22', '24'], row(['12', '22', '14', '24'], 5.4, 30, -12, 'up', T)), ...opt(['11', '21'], row(['A1', '11', '21', 'A2'], 5.4, -30, -12, 'down', T))],
    p: { coil: 'dc', coilV: 24, coilW: 0.9, coilTau: 0.008, tOn: 20, tOff: 20, amps: 10, weld: 100, dcBreak: 10, supp: 'none', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }, { a: '21', b: '24', t: 'no' }, { a: '21', b: '22', t: 'nc' }] }, tMax: 70, prov: 'typical',
  }),
  part({
    id: 'relay-slim', mfr: 'Phoenix Contact', mpn: 'PLC-RSC-24DC/21 (2966171)', name: 'Slim SPDT interface relay, 24 VDC, 6 A, built-in diode', cat: 'Relays and contactors', vendor: 'DigiKey', model: 'relay', mount: 'din', look: 'slim', size: [6.2, 80, 94],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...T }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...T }, { id: '11', x: 0, y: -34, z: -10, dir: 'down', opt: true, ...T }, { id: '12', x: 0, y: -28, z: -5, dir: 'down', opt: true, ...T }, { id: '14', x: 0, y: -22, z: 0, dir: 'down', opt: true, ...T }],
    p: { coil: 'dc', coilV: 24, coilW: 0.22, coilTau: 0.006, tOn: 5, tOff: 8, amps: 6, weld: 40, dcBreak: 6, supp: 'diode', contacts: [{ a: '11', b: '14', t: 'no' }, { a: '11', b: '12', t: 'nc' }] }, tMax: 60, prov: 'typical', src: 'https://www.phoenixcontact.com/en-us/products/relay-module-plc-rsc-24dc-21-2966171',
  }),
  ...([['contactor-24', 'dc', 24, '24 VDC coil'], ['contactor-120', 'ac', 120, '120 VAC coil']] as const).map(([id, coil, v, txt]) => part({
    id, mfr: 'Fuji Electric', mpn: coil === 'dc' ? 'SC-E03G-24VDC' : 'SC-E03-110VAC', name: `3-pole contactor, 12 A AC-3, ${txt}`, cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'relay', mount: 'din', look: 'contactor', size: [45, 80, coil === 'dc' ? 110 : 81],
    terms: [...row(['1', '3', '5', '13'], 10, 33, -10, 'up', T), ...row(['2', '4', '6', '14'], 10, -33, -10, 'down', T), { id: 'A1', x: -16, y: 22, z: 0, dir: 'up' as const, ...T }, { id: 'A2', x: -16, y: -22, z: 0, dir: 'down' as const, ...T }].map(t => (['13', '14', '3', '4', '5', '6'].includes(t.id) ? { ...t, opt: true } : t)),
    p: { coil, coilV: v, coilW: 3, coilVA: 9, coilTau: 0.03, tOn: 45, tOff: 15, amps: 20, weld: 300, dcBreak: 5, supp: 'none', pick: 0.7, contacts: [{ a: '1', b: '2', t: 'no' }, { a: '3', b: '4', t: 'no' }, { a: '5', b: '6', t: 'no' }, { a: '13', b: '14', t: 'no', amps: 10 }] }, tMax: 55, prov: 'typical', src: `${AD}fujicontactors.pdf`,
  })),
  part({
    id: 'overload', mfr: 'Fuji Electric', mpn: 'TR-E02 series', name: 'Thermal overload relay, class 10', cat: 'Relays and contactors', vendor: 'AutomationDirect', model: 'overload', mount: 'din', look: 'overload', size: [45, 70, 80],
    terms: [...row(['1', '3', '5'], 12, 29, -8, 'up', T), ...row(['2', '4', '6'], 12, -29, -8, 'down', T), ...row(['95', '96', '97', '98'], 9, -18, 4, 'down', { ...T, opt: true })],
    p: { fla: 3.6 }, tMax: 55, prov: 'typical',
  }),
  part({
    id: 'safety', mfr: 'Generic', mpn: 'Dual-channel safety relay, 24 VDC', name: 'E-stop safety relay, dual channel, monitored reset, 3 NO + 1 NC', cat: 'Safety', vendor: 'AutomationDirect, DigiKey', model: 'safety', mount: 'din', look: 'safety', size: [22.5, 99, 114],
    terms: [...row(['A1', 'S11', 'S12', 'S33'], 5.2, 44, -6, 'up', T), ...row(['S21', 'S22', 'S34', 'A2'], 5.2, 36, 0, 'up', T), ...row(['13', '23', '33', '41'], 5.2, -36, 0, 'down', T), ...row(['14', '24', '34', '42'], 5.2, -44, -6, 'down', T)].map(t => (['23', '24', '33', '34', '41', '42'].includes(t.id) ? { ...t, opt: true } : t)),
    p: { coilW: 3, amps: 6, reset: 'monitored', contacts: [{ a: '13', b: '14', t: 'no' }, { a: '23', b: '24', t: 'no' }, { a: '33', b: '34', t: 'no' }, { a: '41', b: '42', t: 'nc' }] }, tMax: 55, prov: 'typical',
    note: 'Behavioural model of the common topology (S11/S12, S21/S22, S33/S34). Check your device\'s own terminal functions.',
  }),
  /* ---- Solid state relays ---- */
  part({
    id: 'ssr-d2425', mfr: 'Sensata / Crydom', mpn: 'D2425', name: 'AC solid state relay, 25 A, 24-280 VAC, 3-32 VDC control', cat: 'Solid state relays', vendor: 'DigiKey, McMaster-Carr', model: 'ssrac', mount: 'panel', look: 'puck', size: [44.5, 57.2, 23],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'ac', amps: 25, vmin: 24, vmax: 280, vinMin: 3, vinMax: 32, von: 3, voff: 1, iin: 0.01, vf: 0.85, ront: 0.012, leak: 0.010, imin: 0.04, itsm: 250, zeroCross: true, rjc: 1.02, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'typical', src: 'https://www.sensata.com/products/relays/d2425-solid-state-relay',
  }),
  part({
    id: 'ssr-g3na', mfr: 'Omron', mpn: 'G3NA-210B-UTU DC5-24', name: 'AC solid state relay, 10 A, 24-240 VAC, 5-24 VDC control', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrac', mount: 'panel', look: 'puck', size: [43, 58, 27],
    terms: [{ id: 'L1', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 10], maxWires: 2 }, { id: 'T1', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 10], maxWires: 2 }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'ac', amps: 10, vmin: 19, vmax: 264, vinMin: 4, vinMax: 32, von: 4, voff: 1, iin: 0.007, vf: 1.0, ront: 0.03, leak: 0.005, imin: 0.1, itsm: 150, zeroCross: true, rjc: 1.5, rBare: 13, heatsink: 3 }, tMax: 80, prov: 'typical', src: 'https://omronfs.omron.com/en_US/ecb/products/pdf/en-g3na.pdf',
  }),
  part({
    id: 'ssr-d1d40', mfr: 'Sensata / Crydom', mpn: 'D1D40', name: 'DC solid state relay, 40 A, 1-100 VDC, 3.5-32 VDC control', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrdc', mount: 'panel', look: 'puck', size: [44.5, 57.2, 23],
    terms: [{ id: '+', x: -14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '+1' }, { id: '-', x: 14, y: 22, z: 2, dir: 'up', awg: [20, 8], maxWires: 2, label: '-2' }, { id: 'A1', x: -14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '+3' }, { id: 'A2', x: 14, y: -22, z: 2, dir: 'down', awg: [22, 12], maxWires: 2, label: '-4' }],
    p: { out: 'dc', amps: 40, vmin: 1, vmax: 100, vinMin: 3.5, vinMax: 32, von: 3.5, voff: 1, iin: 0.012, ron: 0.02, leak: 0.0003, itsm: 120, eas: 500, rjc: 0.65, rBare: 12, heatsink: 1.5 }, tMax: 80, prov: 'typical', src: 'https://www.sensata.com/products/relays/d1d40-dc-solid-state-relay',
  }),
  part({
    id: 'ssr-slim', mfr: 'Phoenix Contact', mpn: 'PLC-OSC-24DC/24DC/2 (2966634)', name: 'Slim DC solid state relay, 3 A, 3-33 VDC', cat: 'Solid state relays', vendor: 'DigiKey', model: 'ssrdc', mount: 'din', look: 'slim', size: [6.2, 80, 94],
    terms: [{ id: 'A1', x: 0, y: 34, z: -10, dir: 'up', ...T }, { id: 'A2', x: 0, y: 27, z: -4, dir: 'up', ...T }, { id: '+', x: 0, y: -28, z: -5, dir: 'down', ...T }, { id: '-', x: 0, y: -34, z: -10, dir: 'down', ...T }],
    p: { out: 'dc', amps: 3, vmin: 3, vmax: 33, vinMin: 19, vinMax: 29, von: 16, voff: 8, iin: 0.007, ron: 0.06, leak: 0.00001, itsm: 15, eas: 60, rjc: 8, rBare: 20 }, tMax: 60, prov: 'typical', src: 'https://www.phoenixcontact.com/en-us/products/solid-state-relay-module-plc-osc-24dc-24dc-2-2966634',
  }),
  /* ---- Connection ---- */
  ...[6, 10, 16].map(n => part({
    id: `tb-${n}`, mfr: 'Konnect-It', mpn: `KN-T12GRY x ${n}`, name: `Feed-through terminal strip, ${n} poles`, cat: 'Terminals and wiring', vendor: 'AutomationDirect', model: 'strip', mount: 'din', look: 'strip', size: [6.2 * n, 50, 45],
    terms: Array.from({ length: n }, (_, k) => { const x = (k - (n - 1) / 2) * 6.2; return [{ id: `${k + 1}A`, x, y: 17, z: -2, dir: 'up' as const, awg: [22, 12] as [number, number], maxWires: 2, opt: true }, { id: `${k + 1}B`, x, y: -17, z: -2, dir: 'down' as const, awg: [22, 12] as [number, number], maxWires: 2, opt: true }]; }).flat(),
    p: { poles: n, amps: 25 }, tMax: 105, prov: 'typical', src: `${AD}konnectitterminalblocks.pdf`,
  })),
  part({
    id: 'gnd-bar', mfr: 'Generic', mpn: 'Ground bar, 8 positions', name: 'Equipment ground bar bonded to the backplate', cat: 'Terminals and wiring', vendor: 'McMaster-Carr, AutomationDirect', model: 'gnd', mount: 'panel', look: 'gnd', size: [90, 14, 14],
    terms: row(['1', '2', '3', '4', '5', '6', '7', '8'], 10, 0, 6, 'up', { awg: [14, 4], maxWires: 1, opt: true }), p: {}, prov: 'typical',
  }),
  part({
    id: 'diode-tb', mfr: 'Generic', mpn: '1N4007 in DIN housing', name: 'Flyback diode, 1 A 1000 V', cat: 'Terminals and wiring', vendor: 'DigiKey', model: 'diode', mount: 'din', look: 'fusetb', size: [6.2, 60, 50],
    terms: [{ id: 'K', x: 0, y: 24, z: -6, dir: 'up', ...T }, { id: 'A', x: 0, y: -24, z: -6, dir: 'down', ...T }], p: { imax: 1 }, tMax: 100, prov: 'typical',
  }),
];

/* ---- Enclosures ---- */
const encl = (id: string, mfr: string, mpn: string, name: string, w: number, h: number, d: number, rails: number[], src?: string): PartDef => {
  // Free area per the usual rule: all faces except the one against the wall.
  const m = 1e-6, area = (w * h + 2 * h * d + 2 * w * d) * m;
  return part({ id, mfr, mpn, name, cat: 'Enclosures', vendor: 'AutomationDirect', model: 'enclosure', mount: 'panel', look: 'enc', size: [w, h, d], terms: [], p: { area, k: 5.5, heatCap: 9000 * area + 1500, rails, inner: [w - 76, h - 76] }, prov: 'typical', src, note: 'k = 5.5 W/m²K for painted sheet steel in still indoor air (Rittal).' });
};
export const ENCLOSURES: PartDef[] = [
  encl('enc-20x16', 'Hubbell-Wiegmann', '20 x 16 x 8 in', 'Steel wall-mount, NEMA 4/12, 20 x 16 x 8 in', 406, 508, 203, [120, -30]),
  encl('enc-24x24', 'Hubbell-Wiegmann', '24 x 24 x 8 in', 'Steel wall-mount, NEMA 4/12, 24 x 24 x 8 in', 610, 610, 203, [165, 0, -160]),
  encl('enc-30x24', 'Hubbell-Wiegmann', '30 x 24 x 8 in', 'Steel wall-mount, NEMA 4/12, 30 x 24 x 8 in', 610, 762, 203, [240, 75, -95, -250]),
  encl('enc-36x30', 'Hubbell-Wiegmann', '36 x 30 x 12 in', 'Steel wall-mount, NEMA 4/12, 36 x 30 x 12 in', 762, 914, 305, [315, 130, -60, -255]),
];

import type { Provenance } from '../types';
import type { LabDev, LabPart } from './types';

const IN = 0.0254, LB = 0.45359237, LBF = 4.4482216;
const inch = (w: number, d: number, h: number): [number, number, number] => [w * IN, d * IN, h * IN];
const clr = (f: number, b = 0, l = 0, r = l) => ({ f, b, l, r });
const P = (p: Omit<LabPart, 'prov' | 'clear' | 'heatW'> & Partial<Pick<LabPart, 'prov' | 'clear' | 'heatW'>>): LabPart => ({ prov: 'typical', clear: clr(0.9), heatW: 0, ...p });

const TE = 'https://www.testequity.com/UserFiles/documents/pdfs/1027C-EZ.pdf', TE16 = 'https://www.testequity.com/UserFiles/documents/pdfs/1016c-1027c-manual.pdf', UDC = 'https://www.udco.com/Customer-Content/www/CMS/files/General_Product_Catalog.pdf', SIG = 'https://www.intestthermal.com/sigmasystems/thermal-chambers/', UD = 'https://www.udco.com/products/electrodynamic-shaker-systems/';
/** Live-load table from TestEquity's manuals, the same for the 1016C and the 1027C. */
const TE_COOL: [number, number][] = [[-73, 0], [-65, 1050], [-55, 1450], [-40, 1750], [-20, 2300], [0, 2600], [23, 2900]];

export const LAB_PARTS: LabPart[] = [
  /* chambers */
  P({
    id: 'te-1027c', mfr: 'TestEquity', mpn: '1027C', name: 'Temperature chamber, 27 cu ft, -73 to 175 °C', cat: 'Thermal chambers', group: 'Thermal chamber', look: 'chamber', size: inch(49, 63, 79.25), kg: 1600 * LB,
    clear: clr(0.9, 24 * IN, 12 * IN), elec: { v: 208, ph: 3, a: 35 }, heatW: 27500 * 0.29307, mtbf: 1500, mttr: 24,
    ch: { lo: -73, hi: 175, vol: inch(40, 36.5, 32), heat: 4000, cool: TE_COOL, ca: 9200, wall: { c: 30000, g: 117 }, pull: 1.24 },
    prov: 'datasheet', src: TE, note: 'Read from TestEquity\'s operation and service manual: sizes, 1,600 lb, clearances of 12 in at the sides and 24 in behind, 35 A, live loads, transition times. Height includes the 6 in circulator motor housing; the door latch adds 3 in to the width. An older manual gives 1,410 lb, and TestEquity\'s web page is quoted with 18 in at the sides. Heat capacities are fitted to its transition times, empty and with an 80 lb load. Breakdown rate and space in front are typical.',
  }),
  P({
    id: 'te-1016c', mfr: 'TestEquity', mpn: '1016C', name: 'Temperature chamber, 16 cu ft, -73 to 175 °C', cat: 'Thermal chambers', group: 'Thermal chamber', look: 'chamber', size: inch(38, 56, 78.5), kg: 1130 * LB,
    clear: clr(0.9, 24 * IN, 12 * IN), elec: { v: 208, ph: 3, a: 35 }, heatW: 27500 * 0.29307, mtbf: 1500, mttr: 24,
    ch: { lo: -73, hi: 175, vol: inch(30, 30, 30), heat: 4000, cool: TE_COOL, ca: 15100, wall: { c: 23400, g: 49 }, pull: 1.26 },
    prov: 'datasheet', src: TE16, note: 'Read from TestEquity\'s operation and service manual: sizes, weight, clearances, 35 A, live loads, transition times. The door latch adds 3 in to the width. Heat capacities are fitted to its empty-chamber times; no loaded times are published. Breakdown rate, heater power and space in front are typical.',
  }),
  P({
    id: 'sig-m170', mfr: 'Sigma Systems', mpn: 'M170', name: 'Thermal chamber, LN2 cooled, 5.8 cu ft, -100 to 200 °C', cat: 'Thermal chambers', group: 'Thermal chamber', look: 'sigma', size: inch(24.5, 33.8, 57.6), kg: 180,
    clear: clr(0.9, 0.15, 0.1), elec: { v: 208, ph: 1, a: 30 }, heatW: 1500, mtbf: 2500, mttr: 16,
    ch: { lo: -100, hi: 200, vol: inch(20.5, 19.6, 25.1), heat: 4000, cool: [[-100, 6000], [-60, 12000]], ca: 12000, ln2: true },
    prov: 'search', src: SIG + 'm170-thermal-chamber', note: 'Sizes, range, 13 to 30 A and ramp rates (heating to 20, cooling to 60 °C/min) come from inTEST and reseller listings. Weight, heat capacity, clearances and breakdown rate are typical.',
  }),
  P({
    id: 'sig-m10', mfr: 'Sigma Systems', mpn: 'M10', name: 'Benchtop thermal chamber, LN2 cooled, 10 L, -100 to 200 °C, on a stand', cat: 'Thermal chambers', group: 'Thermal chamber', look: 'sigma-s', size: [0.75, 0.75, 1.45], kg: 75,
    clear: clr(0.9, 0.1, 0.05), elec: { v: 120, ph: 1, a: 20 }, heatW: 500, mtbf: 2500, mttr: 16,
    ch: { lo: -100, hi: 200, vol: inch(10, 7.5, 9), heat: 1400, cool: [[-100, 2000], [-60, 4000]], ca: 2400, ln2: true },
    prov: 'search', src: SIG + 'm10-thermal-chamber', note: 'Workspace, range and ramp rates (heating to 35, cooling to 100 °C/min) come from inTEST and reseller listings. The stand, weight, current and heat capacity are typical.',
  }),
  /* vibration */
  P({
    id: 'ud-s202', mfr: 'Unholtz-Dickie', mpn: 'S202', name: 'Shaker, 2,200 lbf, 2 in stroke', cat: 'Vibration', group: 'Shaker', look: 'shaker', size: [0.95, 0.85, 0.95], kg: 2000 * LB, clear: clr(0.9, 0.6, 0.6), heatW: 1500, mtbf: 800, mttr: 40,
    sh: { sine: 2200 * LBF, random: 1760 * LBF, armKg: 22 * LB, strokeMm: 50.8, maxKg: 272 }, prov: 'datasheet', src: UD + 's-series/shaker-s202/', note: 'Read from Unholtz-Dickie: 1,000 to 2,200 lbf depending on the amplifier (2,200 used here), 22 lb armature, 2 in stroke, 600 lb load support. The page gives no separate random rating; 80 % of sine is assumed, as on the S402. Body weight is from a used listing. Footprint, heat and breakdown rate are typical.',
  }),
  P({
    id: 'ud-s452', mfr: 'Unholtz-Dickie', mpn: 'S452-16', name: 'Shaker, 6,000 lbf, 17.5 in armature, 2 in stroke', cat: 'Vibration', group: 'Shaker', look: 'shaker', size: [1.2, 1.0, 1.05], kg: 1700, clear: clr(0.9, 0.6, 0.6), heatW: 3000, mtbf: 800, mttr: 40,
    sh: { sine: 6000 * LBF, random: 4800 * LBF, armKg: 60 * LB, strokeMm: 51, maxKg: 364 }, prov: 'datasheet', src: UD + 's-series/shaker-s452/', note: 'Read from Unholtz-Dickie: 4,500 to 6,000 lbf depending on the amplifier (6,000 used here), 60 lb armature, 2 in stroke, 800 lb load support. The page gives no separate random rating; 80 % of sine is assumed, as on the S402. Footprint, body weight, heat and breakdown rate are typical.',
  }),
  P({
    id: 'ud-s402', mfr: 'Unholtz-Dickie', mpn: 'S402', name: 'Shaker, 5,000 lbf sine, 4,000 lbf random, 2 in stroke', cat: 'Vibration', group: 'Shaker', look: 'shaker', size: [1.15, 0.95, 1.0], kg: 1500, clear: clr(0.9, 0.6, 0.6), heatW: 2500, mtbf: 800, mttr: 40,
    sh: { sine: 5000 * LBF, random: 4000 * LBF, armKg: 50 * LB, strokeMm: 51, maxKg: 364 }, prov: 'datasheet', src: UD + 's-series/shaker-s402/', note: 'Read from Unholtz-Dickie: force, 50 lb armature, stroke, 800 lb load support. Footprint, body weight, heat and breakdown rate are typical.',
  }),
  P({
    id: 'ud-k180', mfr: 'Unholtz-Dickie', mpn: 'K180', name: 'Shaker, 18,000 lbf, 3 in stroke', cat: 'Vibration', group: 'Shaker', look: 'shaker', size: [1.7, 1.3, 1.35], kg: 5200, clear: clr(1.0, 0.75, 0.75), heatW: 7000, mtbf: 800, mttr: 40,
    sh: { sine: 18000 * LBF, random: 18000 * LBF, armKg: 60, strokeMm: 76, maxKg: 1136 }, prov: 'datasheet', src: UD + 'k-series/', note: 'Read from Unholtz-Dickie: force, stroke, 2,500 lb load support, 95 kVA amplifier. Armature mass, footprint, body weight, heat and breakdown rate are typical: get them from your quotation before you check a floor or a force.',
  }),
  P({ id: 'slip', mfr: 'Unholtz-Dickie', mpn: 'ST slip table', name: 'Horizontal slip table, 24 x 24 in plate', cat: 'Vibration', group: '', look: 'slip', size: [1.0, 1.0, 0.95], kg: 1400, clear: clr(0.75, 0, 0.6), src: UDC, note: 'The catalog gives plates from 20 to 48 in square and 10 minutes to change between vertical and horizontal. It gives no footprint or weight: those are typical.' }),
  P({ id: 'amp', mfr: 'Generic', mpn: 'Shaker amplifier', name: 'Switching power amplifier and controller rack', cat: 'Vibration', group: '', look: 'rack', size: [0.61, 0.9, 1.9], kg: 450, clear: clr(0.914, 0.6), elec: { v: 480, ph: 3, a: 60 }, heatW: 4000 }),
  P({ id: 'blower', mfr: 'Generic', mpn: 'Cooling blower', name: 'Shaker cooling blower', cat: 'Vibration', group: '', look: 'blower', size: [0.9, 0.9, 1.2], kg: 160, clear: clr(0.6, 0.3), elec: { v: 480, ph: 3, a: 14 }, heatW: 1200, note: 'Usually ducted outside. Air it draws from the room has to be replaced.' }),
  /* test */
  P({ id: 'ate', mfr: 'Generic', mpn: 'ATE rack', name: 'Functional test rack with operator shelf', cat: 'Test stations', group: 'Test rack', look: 'ate', size: [0.75, 1.1, 1.95], kg: 320, clear: clr(0.9, 0.6), elec: { v: 120, ph: 1, a: 16 }, heatW: 1400, mtbf: 1200, mttr: 8 }),
  P({ id: 'crio-rack', mfr: 'DryRun', mpn: 'cRIO test stand', name: 'CompactRIO panel and bench, as built in the panel workspace', cat: 'Test stations', group: 'Test rack', look: 'criorack', size: [1.5, 0.75, 1.9], kg: 210, clear: clr(0.914, 0.1), elec: { v: 120, ph: 1, a: 12 }, heatW: 700, mtbf: 2000, mttr: 6 }),
  P({ id: 'leak', mfr: 'Generic', mpn: 'Leak tester', name: 'Helium leak detector on a cart', cat: 'Test stations', group: 'Leak test', look: 'cartbox', size: [0.7, 0.8, 1.15], kg: 110, clear: clr(0.8), elec: { v: 120, ph: 1, a: 12 }, heatW: 600, mtbf: 1500, mttr: 16 }),
  P({ id: 'hipot', mfr: 'Generic', mpn: 'Hipot station', name: 'Hipot and ground-bond test, guarded bench', cat: 'Test stations', group: 'Hipot', look: 'hipot', size: [1.2, 0.76, 1.6], kg: 95, clear: clr(0.9), elec: { v: 120, ph: 1, a: 8 }, heatW: 200 }),
  /* benches */
  P({ id: 'bench', mfr: 'Generic', mpn: 'ESD bench', name: 'ESD workbench, 72 x 30 in', cat: 'Benches and storage', group: 'Bench', look: 'bench', size: inch(72, 30, 58), kg: 110, elec: { v: 120, ph: 1, a: 8 }, heatW: 250 }),
  P({ id: 'inspect', mfr: 'Generic', mpn: 'Inspection station', name: 'Microscope and inspection bench', cat: 'Benches and storage', group: 'Inspection', look: 'inspect', size: inch(60, 30, 58), kg: 100, elec: { v: 120, ph: 1, a: 5 }, heatW: 200 }),
  P({ id: 'rack-in', mfr: 'Generic', mpn: 'Receiving rack', name: 'Rack where new units arrive', cat: 'Benches and storage', group: 'Receiving', look: 'shelf', size: inch(48, 24, 72), kg: 120, clear: clr(0.8) }),
  P({ id: 'rack-out', mfr: 'Generic', mpn: 'Shipping rack', name: 'Rack where finished units leave', cat: 'Benches and storage', group: 'Shipping', look: 'shelf', size: inch(48, 24, 72), kg: 120, clear: clr(0.8) }),
  P({ id: 'shelf', mfr: 'Generic', mpn: 'Fixture shelf', name: 'Fixture and cable storage', cat: 'Benches and storage', group: '', look: 'shelf', size: inch(48, 24, 72), kg: 200, clear: clr(0.8) }),
  P({ id: 'desk', mfr: 'Generic', mpn: 'Desk', name: 'Engineer\'s desk', cat: 'Benches and storage', group: '', look: 'desk', size: [1.5, 0.75, 1.2], kg: 60, clear: clr(0.8), elec: { v: 120, ph: 1, a: 4 }, heatW: 200 }),
  /* hangar and warehouse: sizes are typical unless the note says where they were read */
  P({ id: 'crane', mfr: 'Generic', mpn: 'Bridge crane, 5 t', name: 'Overhead bridge crane, 5 t. Set the floor it covers with width and depth', cat: 'Hangar and warehouse', group: 'Overhead crane', look: 'crane', size: [30, 18, 1.6], kg: 12000, clear: clr(0), up: 8, lift: 5000, elec: { v: 480, ph: 3, a: 30 }, heatW: 500, mtbf: 2000, mttr: 8, note: 'Typical. Width and depth are the floor it can reach; the clear height is what fits under it with the hook raised. Runway steel and roof loads are not checked.' }),
  P({ id: 'jet', mfr: 'Cessna', mpn: 'Citation CJ4 Gen3', name: 'Light business jet, 16.3 m long, 15.8 m span', cat: 'Hangar and warehouse', group: 'Aircraft bay', look: 'jet', size: [15.77, 16.26, 4.7], kg: 4700, clear: clr(1.5, 1.5, 1.5), prov: 'search', src: 'https://cessna.txtav.com/cj4-gen3', note: 'Length, span and height come from Textron Aviation through web search. Weight and working space are typical. The whole rectangle counts as taken, so nobody is routed under a wing.' }),
  P({ id: 'cradle', mfr: 'Generic', mpn: 'Fuselage cradle', name: 'Fuselage section on a cradle, 6 m', cat: 'Hangar and warehouse', group: 'Assembly cradle', look: 'cradle', size: [6.5, 4.4, 4.6], kg: 3500, clear: clr(1.5, 1.2, 1.2), elec: { v: 120, ph: 1, a: 20 }, heatW: 400 }),
  P({ id: 'jig', mfr: 'Generic', mpn: 'Panel jig', name: 'Upright assembly jig for an 8 m wing panel', cat: 'Hangar and warehouse', group: 'Assembly jig', look: 'jig', size: [9, 1.8, 3.8], kg: 6000, clear: clr(1.5, 1, 0.9), elec: { v: 120, ph: 1, a: 20 }, heatW: 400 }),
  P({ id: 'autoclave', mfr: 'Generic', mpn: 'Autoclave, 3 x 9 m', name: 'Composite autoclave, 3 m across and 9 m deep', cat: 'Hangar and warehouse', group: 'Autoclave', look: 'autoclave', size: [4.2, 11, 4.4], kg: 45000, clear: clr(9, 1.2, 1), elec: { v: 480, ph: 3, a: 600 }, heatW: 60000, mtbf: 1500, mttr: 24, note: 'Typical. The 9 m in front is for rolling a full-length tool out. It is a pressure vessel: siting, relief and nitrogen need their own review.' }),
  P({ id: 'booth', mfr: 'Generic', mpn: 'Paint booth', name: 'Open-front paint booth, 7 x 10 m', cat: 'Hangar and warehouse', group: 'Paint booth', look: 'booth', size: [7, 10, 5], kg: 6000, clear: clr(3, 1, 0.9), elec: { v: 480, ph: 3, a: 120 }, heatW: 8000, mtbf: 2000, mttr: 12, note: 'Typical. Solvent vapour, exhaust and the fire code for spray areas are not checked.' }),
  P({ id: 'tracker', mfr: 'Generic', mpn: 'Laser tracker', name: 'Laser tracker on a stand, for large parts', cat: 'Hangar and warehouse', group: 'Measuring', look: 'tracker', size: [0.9, 0.9, 1.6], kg: 60, clear: clr(1.5), elec: { v: 120, ph: 1, a: 5 }, heatW: 150, mtbf: 3000, mttr: 40 }),
  P({ id: 'stand', mfr: 'Generic', mpn: 'Work platform', name: 'Rolling work platform, 3 m deck', cat: 'Hangar and warehouse', group: '', look: 'stand', size: [2, 3.2, 4.1], kg: 450, clear: clr(0.9) }),
  P({ id: 'prack', mfr: 'Generic', mpn: 'Pallet rack bay', name: 'Pallet rack, one bay, eight pallets', cat: 'Hangar and warehouse', group: '', look: 'prack', size: inch(99, 42, 192), kg: 4300, clear: clr(3.66), note: 'A common bay: 96 in beams and 42 in frames. The 12 ft in front is the usual aisle for a counterbalance truck; your truck\'s sheet gives the real one. Weight is with 500 kg pallets, spread over the whole footprint. The posts press much harder than that.' }),
  P({ id: 'truck', mfr: 'Generic', mpn: 'Forklift, 2.5 t', name: 'Electric counterbalance forklift, 2.5 t', cat: 'Hangar and warehouse', group: '', look: 'truck', size: [1.2, 3.5, 2.2], kg: 4500, clear: clr(0.6), lift: 2500, elec: { v: 480, ph: 3, a: 15 }, heatW: 800 }),
  /* services */
  P({ id: 'dewar', mfr: 'Generic', mpn: 'LN2 dewar', name: 'Liquid nitrogen dewar, 180 L', cat: 'Room and services', group: '', look: 'dewar', size: [0.52, 0.52, 1.6], kg: 260, clear: clr(0.6) }),
  P({ id: 'epanel', mfr: 'Generic', mpn: 'Electrical panel', name: 'Distribution panel, keep the front clear', cat: 'Room and services', group: '', look: 'epanel', size: [0.76, 0.2, 1.9], kg: 90, clear: clr(0.914) }),
  P({ id: 'wall', mfr: 'Generic', mpn: 'Partition', name: 'Partition wall, 2 m', cat: 'Room and services', group: '', look: 'wall', size: [2, 0.12, 2.4], kg: 90, clear: clr(0) }),
  P({ id: 'column', mfr: 'Generic', mpn: 'Column', name: 'Building column', cat: 'Room and services', group: '', look: 'column', size: [0.4, 0.4, 3], kg: 0, clear: clr(0) }),
  P({ id: 'custom', mfr: 'Yours', mpn: 'Custom', name: 'Anything else: set its size, power and station', cat: 'Room and services', group: 'Custom', look: 'box', size: [1, 0.8, 1.6], kg: 200, elec: { v: 120, ph: 1, a: 10 }, heatW: 500 }),
];
const byId = new Map(LAB_PARTS.map(p => [p.id, p]));
export const labPart = (id: string) => { const p = byId.get(id); if (!p) throw new Error(`Unknown lab equipment ${id}`); return p; };
/** The part with this copy's own overrides applied. */
export const eq = (d: LabDev): LabPart => { const p = labPart(d.part); return Object.keys(d.props).length ? { ...p, ...d.props } : p; };
export const kva = (e?: { v: number; ph: 1 | 3; a: number }) => (e ? (e.v * e.a * (e.ph === 3 ? Math.sqrt(3) : 1)) / 1000 : 0);
export const LAB_PROV: Record<Provenance, string> = { datasheet: 'Datasheet', search: 'Read through web search', typical: 'Typical values', site: 'Set by your site' };

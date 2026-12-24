/**
 * List prices read from AutomationDirect's own price sheets, with the date printed in each file.
 * They are a budget, not a quote: the store page decides what you pay.
 */
export interface Price { mfr: string; name: string; usd: number; pack: number; on: string; src: string; /** Quoted by a web search instead of read from a price sheet. */ est?: boolean }
const S = 'https://cdn.automationdirect.com/static/specs/';
export const PRICES: Record<string, Price> = {};
const add = (mfr: string, sheet: string, on: string, rows: [mpn: string, name: string, usd: number, pack?: number][], est = false) => { for (const [mpn, name, usd, pack = 1] of rows) PRICES[mpn] = { mfr, name, usd, pack, on, src: sheet.startsWith('http') ? sheet : `${S}${sheet}.pdf`, ...(est ? { est } : {}) }; };

/* Eaton FAZ-NA, UL 489. Price by poles, curve and rating. */
const faz = (poles: number, curve: string, amps: number) => {
  const D = curve === 'D';
  if (poles === 1) return D && (amps <= 5 || amps >= 30) ? 44.5 : amps === 25 && !D ? 36 : 40;
  if (poles === 2) return amps <= 5 || amps >= 32 ? 86 : amps === 10 && !D ? 83 : 79;
  return amps >= 32 ? 136 : D ? (amps <= 5 ? 136 : 123) : amps >= 3 && amps <= 5 ? 132 : 123;
};
export const fazMpn = (poles: number, curve: string, amps: number) => `FAZ-${curve}${amps}-${poles}-NA${poles === 1 ? '-SP' : ''}`;
for (const poles of [1, 2, 3]) for (const curve of ['C', 'D']) for (const a of [1, 2, 3, 4, 5, 6, 7, 8, 10, 13, 15, 16, 20, 25, 30, 32]) add('Eaton', 'eatonfazna', '4 Dec 2026', [[fazMpn(poles, curve, a), `Breaker, UL 489, ${poles}-pole, curve ${curve}, ${a} A`, faz(poles, curve, a)]]);

add('Fuji Electric', 'fujimc9150', '3 Dec 2026', [
  ['SC-E02PG-24VDC', 'Contactor, 9 A AC-3, 24 VDC coil', 33.5], ['SC-E03PG-24VDC', 'Contactor, 12 A AC-3, 24 VDC coil', 53], ['SC-E04PG-24VDC', 'Contactor, 18 A AC-3, 24 VDC coil', 65], ['SC-E05PG-24VDC', 'Contactor, 25 A AC-3, 24 VDC coil', 76],
  ['SC-E03P-110VAC', 'Contactor, 12 A AC-3, 110 VAC coil', 36.5], ['SZ-A11T', 'Front auxiliary block, 1 NO + 1 NC', 18], ['SZ-A20T', 'Front auxiliary block, 2 NO', 18],
]);
add('Fuji Electric', 'fujimcor', '3 Dec 2026', [['SZ-HCE', 'Separate-mounting base for TK-E02', 11.75]]);
add('Socomec', 'sircomul98compactnf', 'Dec 2026', [['22013003', 'Main disconnect, UL 98, 3-pole 30 A', 75], ['22013006', 'Main disconnect, UL 98, 3-pole 60 A', 87]]);
add('Edison', 'edisonpb', 'Dec 2026', [['PB1043', 'Power distribution block, 3-pole 175 A', 65], ['PBC23', 'Clear cover for a 3-pole block', 8.5]]);
add('Penn-Union', 'cutsheet/NA-411-1_cutsheet', '17 Jul 2026', [['NA-411-1', 'Ground bar, 10 positions', 3.5]]);
add('RHINO', 'rhinopsr', '3 Dec 2026', [['PSR-24-240', '24 VDC supply, 10 A', 94]]);
add('RHINO', 'rhinopsv', 'Dec 2026', [['PSV5-15S', '5 VDC supply, 3 A', 36]]);
add('BLOCK', 'cutsheet/CT-015-048-12-0_cutsheet', '17 Aug 2026', [['CT-015-048-12-0', 'Control transformer, 150 VA', 85]]);
add('Murrelektronik', 'mesliminterfacerelays', 'Dec 2026', [['52000', 'Slim interface relay, 6 A', 12]]);
add('Murrelektronik', 'optocouplerrelays', 'Dec 2026', [['52519', 'Slim DC solid state relay, 6 A', 35.5]]);
add('Gefran', 'gqrelays', 'Dec 2026', [['GQ-15-24-D-1-3', 'Panel-mount solid state relay, 15 A', 24], ['GQ-25-24-D-1-3', 'Panel-mount solid state relay, 25 A', 25]]);
add('Fuji Electric', 'fujimcor', '3 Dec 2026', ['145', '220', '260', '340', '420', '600', '800', '900', '1100', '1300', '1800', '2200', '2500'].map(x => [`TK-E02-${x}`, 'Thermal overload relay, class 10A', 46]));
add('AchieVe', 'psaswitchingpowersupplies', '3 Dec 2026', [['PSA-24-75', '24 VDC supply, 3.125 A', 26], ['PSA-24-120', '24 VDC supply, 5 A', 30], ['PSA-24-240', '24 VDC supply, 10 A', 60], ['PSA-24-480', '24 VDC supply, 20 A', 120]]);
add('RHINO', 'rhinopsr', '3 Dec 2026', [['PSR-24-120-3', '24 VDC supply, 5 A, three-phase input', 105], ['PSR-24-240-3', '24 VDC supply, 10 A, three-phase input', 156], ['PSR-24-480-3', '24 VDC supply, 20 A, three-phase input', 267]]);
add('Gefran', 'grshrelays', '4 Nov 2026', [['GRSH-15-48-D-0-0', 'Solid state relay with heat sink, 15 A', 49.5], ['GRSH-25-48-D-0-0', 'Solid state relay with heat sink, 25 A', 65], ['GRSH-30-48-D-0-0', 'Solid state relay with heat sink, 30 A', 78], ['GRSH-40-48-D-0-0', 'Solid state relay with heat sink, 40 A', 90], ['GRSH-50-48-D-0-0', 'Solid state relay with heat sink, 50 A', 113]]);
add('Socomec', 'sircomul508nf', '4 Dec 2026', [['22003004', 'Disconnect switch, 3-pole 40 A', 35], ['22003006', 'Disconnect switch, 3-pole 63 A', 47], ['14841111', 'External handle, red/yellow, lockable', 29], ['14070520', 'Shaft, 200 mm', 8], ['14070532', 'Shaft, 320 mm', 9], ['14070532', 'Shaft, 320 mm', 9]]);
for (const [sheet, mpn, name, usd] of [['c011dd1ed', 'C0-11DD1E-D', 'CLICK Ethernet PLC, 8 in, 6 sinking out', 238], ['c008nd3', 'C0-08ND3', 'CLICK 8-point DC input', 55], ['c016nd3', 'C0-16ND3', 'CLICK 16-point DC input', 73], ['c008tr', 'C0-08TR', 'CLICK 8-point relay output', 65], ['c008td1', 'C0-08TD1', 'CLICK 8-point sinking output', 57], ['c008td2', 'C0-08TD2', 'CLICK 8-point sourcing output', 59],
  ['c004ad1', 'C0-04AD-1', 'CLICK 4-channel 0-20 mA input', 128], ['c004thm', 'C0-04THM', 'CLICK 4-channel thermocouple input', 217], ['c004rtd', 'C0-04RTD', 'CLICK 4-channel RTD input', 217]] as [string, string, string, number][]) add('AutomationDirect', sheet, '4 Dec 2026', [[mpn, name, usd]]);
add('AutomationDirect', '78relays', '4 Nov 2026', [['782-2C-24D', 'DPDT relay, 24 VDC coil', 7.25], ['782-2C-SKT', 'Relay socket', 5]]);
add('Dold', 'safetyrelay2chestopsafetygates', '14 Dec 2026', [['LG5925-48-61-24', 'E-stop safety relay', 143]]);
add('AutomationDirect', 'cents22mmpb', '3 Dec 2026', [['GCX1101', 'Pushbutton, red', 9], ['GCX1102', 'Pushbutton, green', 9], ['GCX1104', 'Pushbutton, blue', 9], ['GCX1131', 'E-stop button, 1 NC', 17.5], ['ECX1030-2', 'NC contact block', 8.75, 2], ['GCX1231-24L', 'Pilot light, red', 19.5], ['GCX1232-24L', 'Pilot light, green', 19.5], ['GCX1233-24L', 'Pilot light, yellow', 19.5]]);
add('AutomationDirect', 'https://www.automationdirect.com/adc/shopping/catalog/pushbuttons_-z-_switches_-z-_indicators', 'web search, Dec 2026', [['GCX1300', 'Selector switch, 2-position', 12]], true);
add('Konnect-It', 'konnectfuse', '12 Oct 2026', [['KN-F10-10', 'Fused terminal block, 5x20 mm', 35, 10]]);
add('Konnect-It', 'konnectsingle', '27 Mar 2026', [['KN-10J12', 'Jumper bar, 10-pole, for KN-T12', 13.5, 5], ['KN-EB3-10', 'End bracket', 7.5, 10]]);
add('Konnect-It', 'konnectdbl', '12 Oct 2026', [['KN-D12DR1', 'Terminal block with 1N4007 diode', 70, 20], ['KN-ECDGRY', 'End cover for double-level blocks', 16, 25]]);
add('Konnect-It', 'konnectsingle', '27 Mar 2026', [['KN-ECT6GRY-25', 'End cover for single-level blocks', 6.75, 25]]);
add('Konnect-It', 'https://www.automationdirect.com/adc/shopping/catalog/wire_-a-_cable_termination/terminal_blocks', 'web search, Dec 2026', [['KN-T12GRY-25', 'Terminal block, 26-12 AWG, gray', 9.75, 25]], true);
add('Konnect-It', 'https://www.automationdirect.com/adc/shopping/catalog/wire_-a-_cable_termination/terminal_blocks/single-level_feedthrough_terminal_blocks/kn-t8gry-20', 'web search, Dec 2026', [['KN-T8GRY-20', 'Terminal block, 26-8 AWG, gray', 17.5, 20]], true);
add('Konnect-It', 'konnectsingle', '27 Mar 2026', [['KN-10J8', 'Jumper bar, 10-pole, for KN-T8', 20.5, 5]]);
add('Bussmann', 'efusegma', '4 Dec 2026', [1, 2, 4, 6].map(x => [`GMA${x}`, `Fuse, fast, 5x20 mm glass, ${x} A`, 9, 5]));
add('AutomationDirect', 'dinrailscb', '12 Oct 2026', [['DN-R35S1-2', 'DIN rail, 35 mm slotted, 1 m', 9.25, 2]]);
add('Iboco', 'wireductt1', '8 Dec 2026', [['T1-1022G-1', 'Slotted wire duct with cover, 1 x 2.25 in, 2 m', 24.5]]);
/* Wiegmann single-door wall-mount boxes, and the subpanel that fits each one. */
export const BOXES: [h: number, w: number, d: number, usd: number, sub: string, subUsd: number][] = [
  [16, 16, 8, 395, 'NP1616', 42.5], [20, 16, 8, 424, 'NP2016', 51], [20, 20, 8, 445, 'NP2020', 61], [24, 20, 8, 478, 'NP2420', 79], [24, 24, 8, 516, 'NP2424', 91], [30, 24, 8, 573, 'NP3024', 110], [30, 30, 8, 641, 'NP3030', 155],
  [36, 24, 8, 726, 'NP3624', 132], [36, 24, 12, 782, 'NP3624', 132], [36, 30, 8, 782, 'NP3630', 175], [36, 30, 12, 843, 'NP3630', 175], [36, 36, 8, 843, 'NP3636', 206], [36, 36, 12, 910, 'NP3636', 206], [42, 30, 8, 841, 'NP4230', 201], [42, 30, 12, 908, 'NP4230', 201],
  [42, 36, 12, 994, 'NP4236', 236], [48, 36, 12, 1043, 'NP4836', 267], [60, 36, 12, 1214, 'NP6036', 328],
];
export const boxMpn = (h: number, w: number, d: number) => `N12${h}${w}${String(d).padStart(2, '0')}`;
for (const [h, w, d, usd, sub, su] of BOXES) { add('Wiegmann', 'n12sdwm', '13 May 2026', [[boxMpn(h, w, d), `Enclosure, NEMA 12, ${h} x ${w} x ${d} in`, usd]]); add('Wiegmann', 'encsubpanelsnp', '13 May 2026', [[sub, `Subpanel for ${h} x ${w} in`, su]]); }
const NI = 'https://www.ni.com/en/shop.html';
add('NI', NI, 'web search, Dec 2026', [['cRIO-9056', 'CompactRIO, 8 slots', 3427], ['cRIO-9053', 'CompactRIO, 4 slots', 2458], ['NI-9421', '8-channel sinking input', 213], ['NI-9472', '8-channel sourcing output', 213], ['NI-9203', '8-channel 20 mA input', 1217], ['NI-9217', '4-channel RTD input', 1198], ['NI-9211', '4-channel thermocouple input', 787]], true);

/* Type MTW wire. Prices are for 500 ft spools; the sheet stops at 10 AWG and has no striped wire above 14 AWG. */
const MTW: Record<number, [solid: number, striped: number | null]> = { 22: [29, 35], 20: [36, 41.5], 18: [49, 55], 16: [71, 77], 14: [104, 109], 12: [155, null], 10: [250, null] };
const TONE: Record<string, string> = { BK: 'BK', WH: 'WH', RD: 'RD', BU: 'BL', GN: 'GN', YE: 'YL', OG: 'OR', BN: 'BN', VT: 'PL', GY: 'GY', 'WH/BU': 'WB', 'GN/YE': 'GYL' };
/** The spool for a wire, and whether it had to be solid green instead of green/yellow. Null when the sheet has none. */
export function wireMpn(awg: number, color: string): { mpn: string; solid: boolean } | null {
  const p = MTW[awg], t = TONE[color]; if (!p || !t) return null; const striped = color.includes('/'), solid = striped && p[1] === null; if (solid && color !== 'GN/YE') return null;
  const mpn = `MTW${awg}${solid ? 'GN' : t}`; PRICES[mpn] ??= { mfr: 'AutomationDirect', name: 'Machine tool wire, stranded copper, 600 V', usd: striped && !solid ? p[1]! : p[0], pack: 500, on: '9 Dec 2026', src: `${S}wiremtw.pdf` }; return { mpn, solid };
}

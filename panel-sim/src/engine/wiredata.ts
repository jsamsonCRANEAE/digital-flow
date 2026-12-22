/**
 * Conductor data by AWG.
 * ohmKm: NEC Chapter 9 Table 8, stranded uncoated copper at 75 degC (18 AWG and larger).
 *        20-24 AWG scaled from standard 20 degC copper resistance to 75 degC.
 * amps:  design ampacity used by the checks. 18-24 AWG follow the NFPA 79 small-conductor values;
 *        14/12/10 AWG use the NEC 240.4(D) overcurrent limits, which govern in practice; 8 AWG and larger 75 degC.
 */
export const AWG: Record<number, { ohmKm: number; mm2: number; amps: number; od: number }> = {
  24: { ohmKm: 104, mm2: 0.205, amps: 2, od: 1.6 }, 22: { ohmKm: 65.4, mm2: 0.326, amps: 3, od: 1.8 },
  20: { ohmKm: 41.0, mm2: 0.518, amps: 5, od: 2.0 }, 18: { ohmKm: 26.1, mm2: 0.823, amps: 7, od: 2.2 },
  16: { ohmKm: 16.4, mm2: 1.31, amps: 10, od: 2.5 }, 14: { ohmKm: 10.3, mm2: 2.08, amps: 15, od: 2.9 },
  12: { ohmKm: 6.5, mm2: 3.31, amps: 20, od: 3.4 }, 10: { ohmKm: 4.07, mm2: 5.26, amps: 30, od: 4.2 },
  8: { ohmKm: 2.551, mm2: 8.37, amps: 50, od: 5.5 }, 6: { ohmKm: 1.608, mm2: 13.3, amps: 65, od: 6.6 },
  4: { ohmKm: 1.01, mm2: 21.15, amps: 85, od: 8.2 },
};
export const COLORS: Record<string, { hex: string; name: string }> = {
  BK: { hex: '#17181a', name: 'Black' }, RD: { hex: '#c5221f', name: 'Red' }, BU: { hex: '#1d57c4', name: 'Blue' },
  WH: { hex: '#eeeeea', name: 'White' }, 'WH/BU': { hex: '#b9cdf2', name: 'White/blue' }, GN: { hex: '#1f8a3b', name: 'Green' },
  'GN/YE': { hex: '#8fb52a', name: 'Green/yellow' }, OG: { hex: '#e8730c', name: 'Orange' }, YE: { hex: '#f0c419', name: 'Yellow' },
  BN: { hex: '#6b4226', name: 'Brown' }, VT: { hex: '#6b3fa0', name: 'Violet' }, GY: { hex: '#8b9096', name: 'Gray' },
};

/** Thermocouple and RTD curves. Coefficients: NIST ITS-90 thermocouple database; IEC 60751 for Pt100. */

// Type K, 0..1372 degC, mV, with the exponential term; and -270..0 degC.
const K_POS = [-0.176004136860e-1, 0.389212049750e-1, 0.185587700320e-4, -0.994575928740e-7, 0.318409457190e-9,
  -0.560728448890e-12, 0.560750590590e-15, -0.320207200030e-18, 0.971511471520e-22, -0.121047212750e-25];
const K_NEG = [0, 0.394501280250e-1, 0.236223735980e-4, -0.328589067840e-6, -0.499048287770e-8, -0.675090591730e-10,
  -0.574103274280e-12, -0.310888728940e-14, -0.104516093650e-16, -0.198892668780e-19, -0.163226974860e-22];
// Type J, -210..760 degC.
const J_ALL = [0, 0.503811878150e-1, 0.304758369300e-4, -0.856810657200e-7, 0.132281952950e-9,
  -0.170529583370e-12, 0.209480906970e-15, -0.125383953360e-18, 0.156317256970e-22];
const poly = (c: number[], t: number) => c.reduceRight((s, k) => s * t + k, 0);

export type TcType = 'K' | 'J';
/** EMF in mV with the reference junction at 0 degC. */
export function tcEmf(type: TcType, t: number): number {
  if (type === 'J') return poly(J_ALL, Math.max(-210, Math.min(760, t)));
  t = Math.max(-270, Math.min(1372, t));
  return t < 0 ? poly(K_NEG, t) : poly(K_POS, t) + 0.118597600000 * Math.exp(-0.118343200000e-3 * (t - 126.9686) ** 2);
}
/** Inverse by bisection on the monotonic part of the curve. */
export function tcTemp(type: TcType, mv: number): number {
  let lo = -200, hi = type === 'J' ? 760 : 1372;
  if (mv <= tcEmf(type, lo)) return lo;
  if (mv >= tcEmf(type, hi)) return hi;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (tcEmf(type, m) < mv) lo = m; else hi = m; }
  return (lo + hi) / 2;
}

const A = 3.9083e-3, B = -5.775e-7, C = -4.183e-12;
export const pt100 = (t: number) => 100 * (1 + A * t + B * t * t + (t < 0 ? C * (t - 100) * t ** 3 : 0));
export function pt100Temp(r: number): number {
  let lo = -200, hi = 850;
  if (r <= pt100(lo)) return lo; if (r >= pt100(hi)) return hi;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (pt100(m) < r) lo = m; else hi = m; }
  return (lo + hi) / 2;
}

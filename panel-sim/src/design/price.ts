import { getPart } from '../catalog';
import { type Price, PRICES } from '../catalog/prices';

export const priceOf = (mpn: string): Price | undefined => PRICES[mpn] ?? PRICES[mpn.replace(/^NI /, 'NI-')];
/** What to order for one part, as part numbers and quantities. */
export const buyList = (id: string): [string, number][] => { const p = getPart(id); return p.buy ?? [[p.mpn, 1]]; };
/** Cost of one part, or null when any piece of it has no price. Packs are split evenly. */
export function costOf(id: string): number | null {
  let t = 0;
  for (const [m, q] of buyList(id)) { const p = priceOf(m); if (!p) return null; t += (p.usd / p.pack) * q; }
  return t;
}
export const usd = (n: number | null | undefined) => {
  if (n == null) return 'no price';
  const cents = n < 100 && Math.abs(n - Math.round(n)) > 0.004 ? 2 : 0;
  return '$' + n.toLocaleString('en-US', { minimumFractionDigits: cents, maximumFractionDigits: cents });
};

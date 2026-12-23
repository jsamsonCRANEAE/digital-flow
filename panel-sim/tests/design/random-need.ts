import { blankNeed, type Item, type Need, newItem, SUPPLY, type SupplyId } from '../../src/design/need';

/** Repeatable random briefs, spread over everything the form allows. */
export function randomNeed(seed: number): Need {
  let s = (seed * 2654435761) >>> 0; const r = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const pick = <T,>(a: T[]) => a[Math.floor(r() * a.length)], int = (a: number, b: number) => a + Math.floor(r() * (b - a + 1));
  const supply = pick<SupplyId>(['120', '208', '480']), S = SUPPLY[supply], items: Item[] = [], ambient = pick([20, 25, 30, 35, 40]);
  const add = (i: Item, o: Record<string, unknown>) => items.push({ ...i, ...o } as Item);
  for (let k = int(0, supply === '120' ? 2 : 4); k > 0; k--) { const volts = pick(S.heat), sp = int(ambient + 25, 300); add(newItem('heater', supply), { name: `Zone ${k}`, volts, watts: int(1, 40) * 100 > volts * 20 ? volts * 10 : Math.max(200, int(1, 40) * 100 > volts * 20 ? volts * 10 : int(2, Math.min(60, Math.floor((volts * 22) / 100))) * 100), sensor: pick(['tc', 'rtd']), sp, limit: sp + int(20, 80) }); }
  if (S.hp.length) for (let k = int(0, 3); k > 0; k--) add(newItem('motor', supply), { name: `Drive ${k}`, hp: pick(S.hp.slice(0, supply === '208' ? 6 : 8)) });
  if (r() < 0.6) add(newItem('valve', supply), { qty: int(1, 6), watts: pick([4, 5, 10, 14, 20, 36]), rest: pick(['nc', 'no']) });
  if (r() < 0.4) add(newItem('load', supply), { qty: int(1, 2), watts: pick([5, 12, 30, 60]) });
  if (r() < 0.6) add(newItem('prox', supply), { name: 'PNP sensor', out: 'pnp', qty: int(1, 9) });
  if (r() < 0.4) add(newItem('prox', supply), { name: 'NPN sensor', out: 'npn', qty: int(1, 5) });
  if (r() < 0.5) add(newItem('switch', supply), { qty: int(1, 6) });
  if (r() < 0.5) add(newItem('xmtr', supply), { qty: int(1, 5), lo: pick([0, -15]), hi: pick([30, 100, 3000]) });
  if (r() < 0.5) add(newItem('temp', supply), { sensor: pick(['tc', 'rtd']), qty: int(1, 5) });
  if (!items.length) add(newItem('switch', supply), { qty: 2 });
  return blankNeed({ name: `Random ${seed}`, supply, ambient, items, ctl: pick(['auto', 'auto', 'click', 'crio']), fast: r() < 0.2, dual: r() < 0.3, estops: int(0, 3), guards: int(0, 2), spareIo: pick([0, 10, 20, 30]), spareRoom: pick([0, 10, 20, 30]) });
}

import type { Dir, PartDef, TermDef } from '../types';

export type T = Partial<TermDef>;
/** Evenly spaced row of terminals centred on x = 0. */
export const row = (ids: string[], pitch: number, y: number, z: number, dir: Dir, o: T = {}, x0 = 0): TermDef[] =>
  ids.map((id, i) => ({ id, x: x0 + (i - (ids.length - 1) / 2) * pitch, y, z, dir, awg: [24, 12], maxWires: 2, ...o }));
export const col = (ids: string[], pitch: number, x: number, z: number, dir: Dir, o: T = {}, y0 = 0): TermDef[] =>
  ids.map((id, i) => ({ id, x, y: y0 + ((ids.length - 1) / 2 - i) * pitch, z, dir, awg: [24, 14], maxWires: 1, ...o }));
export const opt = (ids: string[], ts: TermDef[]) => ts.map(t => (ids.includes(t.id) ? { ...t, opt: true } : t));
export const relabel = (m: Record<string, string>, ts: TermDef[]) => ts.map(t => (m[t.id] ? { ...t, label: m[t.id] } : t));
export const seq = (p: string, n: number, from = 0) => Array.from({ length: n }, (_, i) => `${p}${i + from}`);
export const part = (p: PartDef) => p;

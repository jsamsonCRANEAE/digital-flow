import type { Block, Lamp } from '../../src/lux/room';
import type { LabProject } from '../../src/lab/types';
import { LAB_EXAMPLES } from '../../src/lab/examples';
import { blocks, hung, lightOf, where } from '../../src/lux/bench';
import { lampFile } from '../../src/lux/lamps';

/** Rooms worked out twice: here by src/lux, and once by Radiance (radiance.py), with the makers' own lamp files. */
export type Point = [number, number, number, [number, number, number]];
export interface Case { name: string; room: { w: number; d: number; h: number; ceil: number; wall: number; floor: number; blocks: Block[]; lamps: { file: string; x: number; y: number; z: number; turn: number; gain: number }[] }; points: Point[]; at?: string[] }
const L = (file: string, x: number, y: number, z: number, turn = 0) => ({ file, x, y, z, turn, gain: 1 }), base = { w: 7, d: 4, h: 3, ceil: 0.8, wall: 0.5, floor: 0.2 }, up: [number, number, number] = [0, 0, 1];
const kit: Block[] = [{ x0: 0.3, y0: 0.3, z0: 0, x1: 1.5, y1: 1.9, z1: 2, rho: 0.4 }, { x0: 2.5, y0: 0.05, z0: 0.87, x1: 4.3, y1: 0.8, z1: 0.92, rho: 0.4 }, { x0: 2.5, y0: 0.05, z0: 1.27, x1: 4.3, y1: 0.35, z1: 1.3, rho: 0.4 }, { x0: 5.2, y0: 3.2, z0: 0, x1: 6.4, y1: 3.8, z1: 1.8, rho: 0.3 }];
const spots: Point[] = [[2.6, 0.2, 0.93, up], [3.4, 0.6, 0.93, up], [4.2, 0.7, 0.93, up], [2, 3, 0.93, up], [3.5, 2.5, 0.93, up], [5, 1.5, 0.93, up], [6.6, 2.4, 0.93, up], [1.52, 1.1, 1.2, [1, 0, 0]], [5.8, 3.18, 1.2, [0, -1, 0]], [3.4, 0.01, 1.8, [0, 1, 0]]];
export function lab(l: LabProject): Case { const q = lightOf(l), points: Point[] = [], at: string[] = []; for (const d of l.devs) { const w = where(d); if (w) for (const p of w.pts) { points.push([p[0], p[1], p[2], w.n as Point[3]]); at.push(d.id); } } return { name: 'lab', room: { ...l.room, ceil: q.ceil, wall: q.wall, floor: q.floor, blocks: blocks(l, q.kit), lamps: hung(l, q).map(v => L(v.lamp, v.x, v.y, v.z, v.turn)) }, points, at }; }
export const rooms = (): Case[] => [
  { name: 'panels', room: { ...base, blocks: kit, lamps: [L('troffer', 2, 2, 2.98), L('troffer', 5, 2, 2.98, 90)] }, points: spots },
  { name: 'strips', room: { ...base, blocks: kit, lamps: [L('strip', 3.4, 0.45, 1.7), L('striphi', 5, 2, 2.4, 35)] }, points: spots },
  { name: 'tall', room: { ...base, w: 9, d: 8, h: 6, blocks: kit, lamps: [L('bay', 4.5, 4, 5.2)] }, points: spots },
  { name: 'empty', room: { ...base, w: 6, d: 6, blocks: [], lamps: Array.from({ length: 9 }, (_, k) => L('troffer', (k % 3) * 2 + 1, Math.floor(k / 3) * 2 + 1, 2.999)) }, points: Array.from({ length: 36 }, (_, k) => [(k % 6) + 0.5, Math.floor(k / 6) + 0.5, 0.001, up] as Point), at: Array.from({ length: 36 }, () => 'the whole floor') },
  lab(LAB_EXAMPLES[0].make()),
];
export const lampsOf = (c: Case): Lamp[] => c.room.lamps.map(l => ({ ...l, p: lampFile({ lamps: [], files: [], ceil: 0, wall: 0, floor: 0, kit: 0, keep: 1 }, l.file)! }));

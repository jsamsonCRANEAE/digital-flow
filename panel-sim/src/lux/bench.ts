import type { LabDev, LabLight, LabPart, LabProject, LampSpot } from '../lab/types';
import { eq } from '../lab/catalog';
import { turn } from '../lab/floor';
import { lampFile, STOCK } from './lamps';
import { RoomLight, type Block, type Lamp } from './room';

type V = [number, number, number];
/* ------------------------------------------------------------------ targets */
export interface Task { name: string; lux: number; basis: string }
const EN = 'EN 12464-1:2011', LATER = 'The 2021 edition replaced it, so check yours';
/** Light each kind of work is usually given. The standards themselves are sold, so these were read from pages that quote them. */
export const TASKS: Record<string, Task> = {
  solder: { name: 'Soldering and inspection', lux: 1000, basis: 'IPC-A-610, about 1000 lm/m² at the work surface, as quoted by training firms' },
  adjust: { name: 'Electronics testing and adjusting', lux: 1500, basis: `${EN}, line 5.11.6. ${LATER}` },
  precision: { name: 'Precision assembly', lux: 1000, basis: `${EN}, electrical industry, as listed by DIALux. ${LATER}` },
  fine: { name: 'Fine assembly', lux: 750, basis: `${EN}, electrical industry, as listed by DIALux. ${LATER}` },
  medium: { name: 'Hooking up and medium assembly', lux: 500, basis: `${EN}, electrical industry, as listed by DIALux. ${LATER}` },
  rough: { name: 'Rough assembly and loading', lux: 300, basis: `${EN}, electrical industry, as listed by DIALux. ${LATER}` },
  screen: { name: 'Desk and screen work', lux: 500, basis: `${EN}, screen work, as quoted by Trilux. ${LATER}` },
  store: { name: 'Storage people work in', lux: 200, basis: `${EN}, line 5.4.1. ${LATER}` },
  walk: { name: 'Walking past', lux: 100, basis: `${EN}, circulation areas. ${LATER}` },
  none: { name: 'Not checked', lux: 0, basis: '' },
};
const USUAL: Record<string, string> = { bench: 'solder', inspect: 'solder', desk: 'screen', ate: 'medium', criorack: 'medium', hipot: 'medium', chamber: 'medium', sigma: 'medium', 'sigma-s': 'medium', shaker: 'medium', slip: 'medium', cartbox: 'medium', box: 'medium', shelf: 'store', prack: 'store', jig: 'medium', cradle: 'medium', jet: 'rough', autoclave: 'rough', booth: 'none', tracker: 'medium' };
export const taskOf = (d: LabDev) => (d.task && TASKS[d.task] ? d.task : USUAL[eq(d).look] ?? 'none');

/* ------------------------------------------------- what stands in the light */
type B6 = [number, number, number, number, number, number];
/** The parts of a machine that stop light, from its middle, as it faces you: x, y toward you, z up. */
function parts(p: LabPart): B6[] {
  const [w, d, h] = p.size, X = w / 2, Y = d / 2;
  switch (p.look) {
    case 'bench': return [[-X, -Y, 0.87, X, Y, 0.915], [-X, -Y + 0.01, 1.27, X, -Y + 0.31, 1.3]];
    case 'inspect': return [[-X, -Y, 0.87, X, Y, 0.915], [0.06, -0.14, 1.03, 0.58, -0.1, 1.35]];
    case 'desk': return [[-X, -Y, 0.72, X, Y, 0.755], [X - 0.44, -0.27, 0.08, X - 0.04, 0.27, 0.68], [-0.46, -0.16, 0.87, 0.06, -0.12, 1.19]];
    case 'ate': return [[-0.31, -0.55, 0.06, 0.31, 0.19, h], [-0.33, 0.19, 0.92, 0.33, 0.65, 0.955]];
    case 'criorack': return [[-X, -Y, 0.86, X, Y, 0.9], [-w * 0.24 - 0.31, -Y + 0.02, 1.02, -w * 0.24 + 0.31, -Y + 0.23, 1.8]];
    case 'hipot': return [[-X, -Y, 0.86, X, Y, 0.9]];
    case 'sigma-s': return [[-X, -Y, 0.8, X, Y, 0.84], [-0.29, -0.31, 0.84, -0.12 + 0.17, 0.25, 1.16]];
    case 'shelf': return [0, 1, 2, 3].map(i => [-X, -Y, 0.12 + i * 0.55, X, Y, 0.145 + i * 0.55]);
    case 'epanel': return [[-X, -Y, 0.7, X, Y, h]];
    case 'crane': return []; // girders are thin and move
    case 'prack': return [0, 1, 2, 3].map(i => [-X, -Y, 0.1 + (i * h) / 4.2, X, Y, 1.2 + (i * h) / 4.2]);
    case 'jig': return [[-X + 0.6, -0.1, 0.8, X - 0.6, 0.1, h - 0.6]];
    case 'cradle': return [[-X, -Y + 0.5, 1.1, X, Y - 0.5, h - 0.4]];
    case 'jet': return [[-0.95, -Y + 1, 1.0, 0.95, Y - 0.4, 2.9], [-X, -1.6, 1.05, X, 0.9, 1.3]];
    case 'tracker': return [[-0.15, -0.15, 0.9, 0.15, 0.15, h]];
    case 'stand': return [[-X, -Y + 1, h - 1.15, X, Y, h - 1.05]];
    case 'booth': return [[-X, -Y, 0, X, -Y + 0.8, h], [-X, -Y, 0, -X + 0.15, Y, h], [X - 0.15, -Y, 0, X, Y, h], [-X, -Y, h - 0.6, X, Y, h]];
    default: return [[-X, -Y, 0, X, Y, h]];
  }
}
const place = (d: LabDev, x: number, y: number): [number, number] => { const [a, b] = turn(d.rot, x, y); return [d.x + a, d.y + b]; };
export const blocks = (l: LabProject, kit: number): Block[] => l.devs.filter(d => !d.ghost).flatMap(d => parts(eq(d)).map(b => { const p = place(d, b[0], b[1]), q = place(d, b[3], b[4]); return { x0: Math.min(p[0], q[0]), y0: Math.min(p[1], q[1]), z0: b[2], x1: Math.max(p[0], q[0]), y1: Math.max(p[1], q[1]), z1: Math.min(b[5], l.room.h - 0.01), rho: kit }; }));

/** Where the meter goes: flat on the work surface, or upright against the face people read and reach into. */
export interface Place { flat: boolean; pts: V[]; n: V; box: [number, number, number, number]; z: number }
export function where(d: LabDev): Place | null {
  const p = eq(d), [w, dp, h] = p.size, X = w / 2, Y = dp / 2; let flat: [number, number, number, number, number] | null = null, face: [number, number, number, number] | null = null;
  switch (p.look) {
    case 'bench': flat = [-X + 0.2, -Y + 0.34, X - 0.2, Y - 0.04, 0.925]; break; case 'inspect': flat = [-X + 0.1, -0.04, X - 0.1, Y - 0.04, 0.925]; break; case 'desk': flat = [-X + 0.1, -0.04, X - 0.1, Y - 0.04, 0.765]; break;
    case 'ate': flat = [-0.3, 0.24, 0.3, 0.62, 0.965]; break; case 'criorack': case 'hipot': flat = [-X + 0.06, 0, X - 0.06, Y - 0.04, 0.91]; break; case 'shaker': case 'slip': flat = [-w * 0.22, -dp * 0.22, w * 0.22, dp * 0.22, h + 0.01]; break;
    case 'sigma-s': face = [-0.12, 0.28, 0.12, 1]; break; case 'cartbox': face = [0, Y + 0.02, 0.2, 0.9]; break; case 'wall': case 'column': case 'crane': return null; case 'jig': face = [0, 0.15, w * 0.35, 1.5]; break; case 'shelf': face = [0, Y + 0.02, w * 0.4, 1]; break; default: face = [0, Y + 0.02, w * 0.35, Math.min(1.3, h * 0.65)];
  }
  const pts: V[] = [], at = (x: number, y: number, z: number) => { const [a, b] = place(d, x, y); pts.push([a, b, z]); };
  if (flat) { const [x0, y0, x1, y1, z] = flat; for (let i = 0; i < 5; i++) for (let j = 0; j < 3; j++) at(x0 + ((x1 - x0) * (i + 0.5)) / 5, y0 + ((y1 - y0) * (j + 0.5)) / 3, z); const a = place(d, x0, y0), b = place(d, x1, y1); return { flat: true, pts, n: [0, 0, 1], box: [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])], z }; }
  const [x, y, r, z] = face!; for (const i of [-1, 0, 1]) for (const j of [-0.2, 0, 0.2]) at(x + i * r * 0.8, y, z + j); const n = turn(d.rot, 0, 1), a = place(d, x - r, y), b = place(d, x + r, y); return { flat: false, pts, n: [n[0], n[1], 0], box: [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])], z };
}

/* -------------------------------------------------------------------- lamps */
export const PLAIN = { ceil: 0.8, wall: 0.5, floor: 0.2, kit: 0.35, keep: 0.8 };
/** Rows of lamps, spaced so the gap to the wall is half the gap between lamps. */
export const grid = (room: LabProject['room'], lamp: string, across: number, deep: number, z: number, turned: number): LampSpot[] => Array.from({ length: across * deep }, (_, k) => ({ id: `L${k + 1}`, lamp, x: +(((k % across) + 0.5) * (room.w / across)).toFixed(3), y: +((Math.floor(k / across) + 0.5) * (room.d / deep)).toFixed(3), z: +z.toFixed(3), turn: turned }));
export const over = (d: LabDev, lamp: string, n: number): LampSpot => { const dp = eq(d).size[1]; return { id: `T${n}`, lamp, x: 0, y: +Math.min(0.12, dp / 2 - 0.2).toFixed(2), z: 1.7, turn: 0, dev: d.id }; };
/** High bays for a tall room, enough for roughly 500 lux on a flat bench once aged. Upright work gets less. Clear of any crane. */
const bays = (l: LabProject) => { const p = lampFile({ lamps: [], files: [], ...PLAIN }, 'bay')!, each = Math.sqrt((p.lumens * PLAIN.keep * 0.75) / 500), top = Math.max(0, ...l.devs.filter(d => eq(d).up !== undefined).map(d => eq(d).up! + eq(d).size[2])); return grid(l.room, 'bay', Math.max(1, Math.round(l.room.w / each)), Math.max(1, Math.round(l.room.d / each)), Math.min(l.room.h - 0.05, Math.max(l.room.h - 0.6, top + 0.1)), 0); };
/** The lamps in the project, or a plain starting guess: a 2 by 4 ft panel every 2.4 by 3 m, and one lamp over each repair bench. */
export function lightOf(l: LabProject): LabLight {
  if (l.light) return l.light; const nx = Math.max(1, Math.round(l.room.w / 3)), ny = Math.max(1, Math.round(l.room.d / 2.4)); let n = 0;
  return { ...PLAIN, files: [], lamps: [...(l.room.h > 5.5 ? bays(l) : grid(l.room, STOCK[0].id, nx, ny, l.room.h - 0.02, 0)), ...l.devs.filter(d => eq(d).look === 'bench').map(d => over(d, STOCK.find(s => s.bench)!.id, ++n))] };
}
/** Lamps as they hang in the room. Those over a bench go where the bench goes. */
export function hung(l: LabProject, q: LabLight): (Lamp & { id: string; dev?: string; lamp: string })[] {
  const out: (Lamp & { id: string; dev?: string; lamp: string })[] = []; for (const s of q.lamps) { const p = lampFile(q, s.lamp); if (!p) continue; let { x, y } = s, t = s.turn; if (s.dev) { const d = l.devs.find(v => v.id === s.dev); if (!d) continue; [x, y] = place(d, s.x, s.y); t += d.rot; } out.push({ id: s.id, dev: s.dev, lamp: s.lamp, p, x, y, z: Math.min(s.z, l.room.h - 0.01), turn: t, gain: 1 }); } return out;
}

/* ------------------------------------------------------------------ results */
export interface BenchLux { id: string; flat: boolean; task: string; need: number; /** Average, lowest and straight-from-the-lamps light with lamps as tested, lux. */ avg: number; low: number; direct: number }
export interface Lux { benches: BenchLux[]; /** Light at bench height over the whole floor. */ map: { nx: number; ny: number; z: number; v: Float32Array }; watts: number; lumens: number; gap: number; squares: number }
export const MAP_Z = 0.9;
/** Fixed steps for the light map, so two labs can be compared by eye. Darker is dimmer. */
export const LUX_STEPS = [100, 200, 300, 500, 750, 1000, 1500], LUX_COLORS = ['#0b2a55', '#154680', '#2463a8', '#3f82c8', '#6ba1dc', '#98c0eb', '#c6dcf6', '#f1f7fe'];
export const luxColor = (v: number) => { let i = 0; while (i < LUX_STEPS.length && v >= LUX_STEPS[i]) i++; return LUX_COLORS[i]; };
/** Everything that changes the light, and nothing else, so other edits do not start it again. */
export const lightKey = (l: LabProject) => { const q = lightOf(l); return JSON.stringify([l.room.w, l.room.d, l.room.h, q.lamps, q.files.map(f => [f.id, f.text.length]), q.ceil, q.wall, q.floor, q.kit, l.devs.filter(d => !d.ghost).map(d => [d.id, d.part, d.x, d.y, d.rot, d.props.size])]); };
export function* luxOf(l: LabProject, mapped = true): Generator<number, Lux> {
  const q = lightOf(l), lamps = hung(l, q), R = l.room, r = new RoomLight({ w: R.w, d: R.d, h: R.h, ceil: q.ceil, wall: q.wall, floor: q.floor, blocks: blocks(l, q.kit), lamps }); for (const k of r.solve()) yield k * 0.7;
  const benches: BenchLux[] = []; for (const d of l.devs) { if (d.ghost) continue; const p = where(d); if (!p) continue; const v = p.pts.map(a => r.at(a[0], a[1], a[2], p.n)), task = taskOf(d); benches.push({ id: d.id, flat: p.flat, task, need: TASKS[task].lux, avg: v.reduce((s, a) => s + a.all, 0) / v.length, low: Math.min(...v.map(a => a.all)), direct: v.reduce((s, a) => s + a.direct, 0) / v.length }); yield 0.7 + (0.1 * benches.length) / l.devs.length; }
  const s = Math.max(0.5, Math.sqrt((R.w * R.d) / 700)), nx = Math.max(2, Math.round(R.w / s)), ny = Math.max(2, Math.round(R.d / s)), v = new Float32Array(nx * ny); if (mapped) { for (let j = 0; j < ny; j++) { for (let i = 0; i < nx; i++) { const x = ((i + 0.5) * R.w) / nx, y = ((j + 0.5) * R.d) / ny; v[j * nx + i] = r.solid(x, y, MAP_Z) ? NaN : r.at(x, y, MAP_Z).all; } if (j % 2) yield 0.8 + (0.2 * j) / ny; } fill(v, nx, ny); }
  return { benches, map: { nx, ny, z: MAP_Z, v }, watts: lamps.reduce((a, x) => a + x.p.watts, 0), lumens: lamps.reduce((a, x) => a + x.p.lumens, 0), gap: r.gap, squares: r.patches.length };
}
/** Spreads the light round a machine over the spot it stands on, so the picture has no holes. */
function fill(v: Float32Array, nx: number, ny: number) { for (let k = 0; k < 40; k++) { const o = v.slice(); let left = false; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { if (!Number.isNaN(o[j * nx + i])) continue; let s = 0, n = 0; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = i + a, y = j + b; if (x < 0 || y < 0 || x >= nx || y >= ny || Number.isNaN(o[y * nx + x])) continue; s += o[y * nx + x]; n++; } if (n) v[j * nx + i] = s / n; else left = true; } if (!left) return; } for (let i = 0; i < v.length; i++) if (Number.isNaN(v[i])) v[i] = 0; }
export const luxNow = (l: LabProject, mapped = true): Lux => { const g = luxOf(l, mapped); for (;;) { const r = g.next(); if (r.done) return r.value; } };

/** What the meter readings say about the lamps: the share of tested light that really arrives, and how far the benches disagree about it. */
export function meterFit(l: LabProject, x: Lux) { const v = x.benches.map(b => ({ id: b.id, m: l.devs.find(d => d.id === b.id)?.meter ?? 0, c: b.avg })).filter(b => b.m > 0 && b.c > 0).map(b => ({ id: b.id, k: b.m / b.c })); if (!v.length) return null; const s = v.map(b => b.k).sort((a, b) => a - b), n = s.length, keep = n % 2 ? s[n >> 1] : (s[n / 2 - 1] + s[n / 2]) / 2; return { n, keep, lo: s[0], hi: s[n - 1], odd: v.filter(b => Math.abs(b.k / keep - 1) > 0.25).map(b => b.id) }; }

/* ---------------------------------------------------------------- remedies */
export interface Remedy { name: string; how: string; light: LabLight; added: number; watts: number; low: string[]; res: Lux }
const short = (x: Lux, keep: number) => x.benches.filter(b => b.need && b.avg * keep < b.need * 0.995).map(b => b.id);
/** Ways to reach the targets: a lamp over each dark bench, a brighter ceiling for everyone, or some of each. */
export function* remedies(l: LabProject, now: Lux): Generator<number, Remedy[]> {
  const q = lightOf(l), dark = short(now, q.keep), out: Remedy[] = []; if (!dark.length) return out; const [soft, strong] = STOCK.filter(s => s.bench).map(s => s.id).sort((a, b) => lampFile(q, a)!.lumens - lampFile(q, b)!.lumens), have = new Set(q.lamps.map(s => s.dev)); let n = 1; const id = () => { while (q.lamps.some(s => s.id === `T${n}`)) n++; return n++; };
  const near = dark.filter(i => { const d = l.devs.find(x => x.id === i)!; return !have.has(i) && now.benches.find(b => b.id === i)!.flat && !['shaker', 'slip'].includes(eq(d).look); }), base = q.lamps.filter(s => !s.dev);
  /** Raises the number of ceiling lamps until every place has enough, up to about four times as many. */
  function* ceiling(from: LabLight, was: Lux, name: string, also: string): Generator<number, Remedy | null> {
    const first = base[0]; if (!first) return null; const gap = (x: Lux) => Math.max(1, ...x.benches.filter(b => b.need).map(b => b.need / (b.avg * q.keep))); let need = Math.max(base.length + 1, Math.ceil(base.length * Math.min(3, gap(was)))), best: Remedy | null = null;
    for (let k = 0; k < 6; k++) { const across = Math.max(1, Math.round(Math.sqrt((need * l.room.w * 0.8) / l.room.d))), deep = Math.max(1, Math.ceil(need / across)), light = { ...from, lamps: [...grid(l.room, first.lamp, across, deep, first.z, first.turn), ...from.lamps.filter(s => s.dev)] }, res = yield* luxOf({ ...l, light }, false), low = short(res, q.keep); best = { name, how: `${also}${across} across by ${deep} deep on the ceiling, in place of the ${base.length} there now`, light, added: light.lamps.length - q.lamps.length, watts: res.watts - now.watts, low, res }; if (!low.length || across * deep > base.length * 4) break; need = Math.ceil(across * deep * Math.max(1.06, Math.min(1.6, gap(res)))); }
    return best;
  }
  let light: LabLight = { ...q, lamps: [...q.lamps, ...near.map(i => over(l.devs.find(d => d.id === i)!, soft, id()))] }, res = near.length ? yield* luxOf({ ...l, light }, false) : now, low = short(res, q.keep); const say = near.length ? [`One over ${near.join(', ')}`] : [];
  // A bench lamp that is not enough gets the stronger one before anyone touches the ceiling.
  const weak = light.lamps.filter(s => s.dev && low.includes(s.dev) && lampFile(q, s.lamp) && lampFile(q, s.lamp)!.lumens < lampFile(q, strong)!.lumens * 0.99).map(s => s.dev!); if (weak.length) { light = { ...light, lamps: light.lamps.map(s => (s.dev && weak.includes(s.dev) ? { ...s, lamp: strong } : s)) }; res = yield* luxOf({ ...l, light }, false); low = short(res, q.keep); say.push(`${near.length ? 'the' : 'The'} stronger strip over ${weak.join(', ')}`); }
  if (say.length) { const who = say.join(', with '); out.push({ name: near.length ? 'A lamp over each dark bench' : 'Stronger lamps over the benches', how: who, light, added: near.length, watts: res.watts - now.watts, low, res }); if (low.length) { const both = yield* ceiling(light, res, 'Some of each', `${who}, and `); if (both) out.push(both); } }
  const all = yield* ceiling(q, now, 'More lamps on the ceiling', ''); if (all) out.push(all); return out;
}

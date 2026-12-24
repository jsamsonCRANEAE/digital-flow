import type { Dev, Project, Wire } from '../types';
import { devPos, getPart } from '../catalog';
export type V = [number, number, number];

/**
 * Where everything is, in millimetres. No rendering here: the same routes that are drawn also set
 * wire length, so voltage drop in the simulation follows the layout.
 * World axes: x right, y up, z out of the backplate. Origin at the centre of the backplate.
 */
export const DUCT_W = 30, DUCT_H = 55, BENCH = { w: 1000, d: 600 };

export interface Frame { w: number; h: number; d: number; iw: number; ih: number; rails: number[]; ducts: number[]; vx: number; bench: V }
export function frame(pr: Project): Frame {
  const e = getPart(pr.enclosure.part), [w, h, d] = e.size, [iw, ih] = e.p.inner as [number, number];
  const rails = [...(pr.enclosure.rails.length ? pr.enclosure.rails : (e.p.rails as number[]))].sort((a, b) => b - a);
  const lim = ih / 2 - DUCT_W / 2 - 4, ducts = [Math.min(lim, rails[0] + 82)];
  for (let i = 1; i < rails.length; i++) ducts.push((rails[i - 1] + rails[i]) / 2);
  ducts.push(Math.max(-lim, rails.at(-1)! - 82));
  if (pr.enclosure.ducts?.length === rails.length + 1) ducts.splice(0, ducts.length, ...pr.enclosure.ducts);
  return { w, h, d, iw, ih, rails, ducts, vx: iw / 2 - DUCT_W / 2 - 2, bench: [w / 2 + 130 + BENCH.w / 2, -h / 2 - 30, 180] };
}

/** Local part coordinates to world, for a given zone. doorAngle in radians, 0 = shut. */
export function toWorld(f: Frame, zone: Dev['zone'], look: string, cx: number, cy: number, l: V, z0: number, door: number): V {
  if (look === 'mains') return [-f.w / 2 - 190 + l[0], -f.h / 2 + 170 + l[1], 40 + l[2]];
  if (zone === 'field') return [f.bench[0] + cx + l[0], f.bench[1] + l[2], f.bench[2] - (cy + l[1])];
  if (zone === 'door') {
    // Hinge at the left edge. Door-local x runs from the hinge.
    const u = cx + l[0] + f.w / 2, n = l[2] + 3, c = Math.cos(door), s = Math.sin(door);
    return [-f.w / 2 + u * c - n * s, cy + l[1], f.d + u * s + n * c];
  }
  return [cx + l[0], cy + l[1], 15 + z0 + l[2]];
}
export function partFrontZ(look: string, size: V): number { return look === 'gnd' ? 8 : size[2]; }

const hash = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return ((h >>> 0) % 1000) / 1000; };

export interface TermPos { pos: V; dir: V; dev?: Dev }
/** World position of a terminal such as "K1:A1". */
export function termPos(pr: Project, f: Frame, ref: string, door: number): TermPos | null {
  if (ref === 'ENC:PE') return { pos: [-f.iw / 2 + 50, -f.ih / 2 + 26, 14], dir: [0, 1, 0] };
  const i = ref.indexOf(':'), d = pr.devs.find(x => x.id === ref.slice(0, i));
  if (!d) return null;
  const p = getPart(d.part), t = p.terms.find(x => x.id === ref.slice(i + 1));
  if (!t) return null;
  const c = devPos(pr, d), front = p.mount === 'field' ? 0 : c.zone === 'door' ? 0 : partFrontZ(p.look, p.size);
  const at = (l: V) => toWorld(f, c.zone, p.look, c.x, c.y, l, c.z, door), l: V = [t.x, t.y, front + t.z];
  const pos = at(l), k: V = t.dir === 'up' ? [0, 1, 0] : t.dir === 'down' ? [0, -1, 0] : t.dir === 'left' ? [-1, 0, 0] : [1, 0, 0];
  const e = at([l[0] + k[0], l[1] + k[1], l[2]]);
  return { pos, dir: [e[0] - pos[0], e[1] - pos[1], e[2] - pos[2]], dev: d };
}

interface Leg { pts: V[]; hub: { x: number; y: number } }
function leg(pr: Project, f: Frame, ref: string, id: string, door: number): (Leg & { zone: string }) | null {
  const t = termPos(pr, f, ref, door); if (!t) return null;
  const { pos: p, dir: d } = t, j = hash(id), j2 = hash(id + 'z'), zd = 20 + j2 * 34, jy = (j - 0.5) * 20;
  const zone = !t.dev ? 'panel' : t.dev.part === 'mains' ? 'mains' : devPos(pr, t.dev).zone;
  const out = (k: number): V => [p[0] + d[0] * k, p[1] + d[1] * k, p[2] + d[2] * k];
  if (zone === 'panel') {
    const up = d[1] > 0.1, cand = f.ducts.filter(y => (up ? y > p[1] + 4 : y < p[1] - 4));
    const y = (cand.length ? (up ? Math.min(...cand) : Math.max(...cand)) : up ? f.ducts[0] : f.ducts.at(-1)!);
    // Front-facing connectors on controllers: the wire comes out towards you, drops in front of the part, then into the duct below.
    if (t.dev && ['crio', 'cmod', 'plc', 'plcx'].includes(getPart(t.dev.part).look)) { const q = getPart(t.dev.part), low = devPos(pr, t.dev).y - q.size[1] / 2 - 4, x = p[0] + (j - 0.5) * 8; return { zone, pts: [p, [p[0], p[1], p[2] + 6], [x, p[1] - 7, p[2] + 9 + j2 * 6], [x, low, p[2] + 6 + j2 * 5], [x, y + jy, Math.min(p[2], 74)], [x, y + jy, zd]], hub: { x, y } }; }
    return { zone, pts: [p, out(12), [p[0] + (j - 0.5) * 4, y + jy, Math.min(p[2], 74)], [p[0] + (j - 0.5) * 4, y + jy, zd]], hub: { x: p[0], y } };
  }
  if (zone === 'door') {
    const c = Math.cos(door), s = Math.sin(door), back = 16 + j * 10, u = 40 + j * 14;
    const onDoor = (uu: number, y: number): V => [-f.w / 2 + uu * c + back * s, y, f.d + uu * s - back * c];
    const y = f.ducts.reduce((a, b) => (Math.abs(b - p[1]) < Math.abs(a - p[1]) ? b : a)), uu = (p[0] + f.w / 2) * c + (p[2] - f.d) * s;
    return { zone, pts: [p, out(10), onDoor(uu, p[1] + d[1] * 24 + jy * 0.6), onDoor(u, p[1] + d[1] * 24 + jy * 0.6), onDoor(u, y + jy), [-f.w / 2 + 26 + j * 10, y + jy, f.d * 0.55], [-f.vx + (j - 0.5) * 16, y + jy, zd]], hub: { x: -f.vx, y } };
  }
  const left = zone === 'mains', gx = left ? -f.w / 2 + 70 + j * 16 : f.w / 2 - 90 + j * 22, by = f.ducts.at(-1)!;
  const inside: V[] = [[gx, -f.h / 2 - 34 - j * 10, 60 + j2 * 14], [gx, -f.h / 2 + 20, 60 + j2 * 14], [gx, by + jy, zd]];
  if (left) return { zone, pts: [p, out(16), [p[0] + (j - 0.5) * 8, -f.h / 2 - 34 - j * 10, 60 + j2 * 14], ...inside], hub: { x: gx, y: by } };
  const ty = f.bench[1] + 6 + j2 * 8, tz = f.bench[2] - BENCH.d / 2 + 26 + j * 24;
  return { zone, pts: [p, out(12), [p[0] + (j - 0.5) * 10, ty, p[2] + d[2] * 30 + (j - 0.5) * 8], [p[0] + (j - 0.5) * 10, ty, tz], [f.bench[0] - BENCH.w / 2 + 14 + j * 8, ty, tz], [f.w / 2 + 30 + j * 10, -f.h / 2 - 34 - j * 10, 60 + j2 * 14], ...inside], hub: { x: gx, y: by } };
}

/** Full route of a wire through duct, hinge loom, gland and bench tray. */
export function route(pr: Project, f: Frame, w: Wire, door = 0): V[] {
  const a = leg(pr, f, w.a, w.id, door), b = leg(pr, f, w.b, w.id, door);
  if (!a || !b) return [];
  const j = hash(w.id), jy = (j - 0.5) * 20, zd = 20 + hash(w.id + 'z') * 34;
  const near = Math.hypot(a.pts[0][0] - b.pts[0][0], a.pts[0][1] - b.pts[0][1], a.pts[0][2] - b.pts[0][2]);
  if (near < 46 && a.zone === b.zone) { // short jumper: a small loop straight between the two screws
    const m = a.pts[1].map((v, i) => (v + b.pts[1][i]) / 2) as V; return [a.pts[0], a.pts[1], [m[0], m[1], m[2] + 6], b.pts[1], b.pts[0]];
  }
  if (a.zone === 'field' && b.zone === 'field') return [...a.pts.slice(0, 4), ...b.pts.slice(0, 4).reverse()];
  const mid: V[] = [];
  if (Math.abs(a.hub.y - b.hub.y) > 1) {
    const cost = (x: number) => Math.abs(a.hub.x - x) + Math.abs(b.hub.x - x), vx = (cost(f.vx) < cost(-f.vx) ? 1 : -1) * f.vx + (j - 0.5) * 16;
    mid.push([vx, a.hub.y + jy, zd], [vx, b.hub.y + jy, zd]);
  }
  return [...a.pts, ...mid, ...b.pts.slice().reverse()];
}
export const pathLen = (p: V[]) => p.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - p[i][0], q[1] - p[i][1], q[2] - p[i][2]), 0);
/** Metres of wire including 8 % slack and two 40 mm tails. */
/** Slack left in every run, and what each end needs to reach into its terminal, mm. */
export const SLACK = 0.08, TAIL = 40;
export const lengthFn = (pr: Project) => { const f = frame(pr), k = pr.fit?.wire ?? 1; return (w: Wire) => ((pathLen(route(pr, f, w)) * (1 + SLACK) + 2 * TAIL) * k) / 1000; };
export const wireLength = (pr: Project, w: Wire): number => lengthFn(pr)(w);

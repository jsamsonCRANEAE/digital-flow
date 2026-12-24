import type { Dev, PartDef } from '../types';
import { ENCLOSURES } from '../catalog/panel';
import { getPart } from '../catalog';
import { costOf } from './price';

export interface Placed { rails: number[]; ducts: number[]; pos: Map<string, { x: number; y: number }>; free: number; handle: { x: number; y: number } | null }
export interface BoxOption { part: string; usd: number; ok: boolean; why: string; tEnc: number; free: number }

const DUCT = 30, EDGE = 6, VDUCT = 36;
/** Room between a part's terminals and the nearest duct, so a hand and a bend of wire fit. */
export const FINGER = 14;
interface Block { ids: string[]; w: number; h: number; side: number; above: number; below: number; heat: number; kind: string; depth: number }
/** `up` and `dn` are the room a row needs above and below its rail. */
interface Row { blocks: Block[]; up: number; dn: number; used: number }
/** Parts that warm their neighbours. */
export const HOT = ['psu', 'dinssr', 'puck', 'xfmr'];
const heat = (a: Block, b: Block) => Math.max(HOT.includes(b.kind) ? a.heat : 0, HOT.includes(a.kind) ? b.heat : 0), apart = (a: Block, b: Block) => Math.max(a.side, b.side, heat(a, b));
/** Where the next part can start on a rail: clear of its neighbour, and of anything hot further back. */
const startOf = (row: { b: Block; x1: number }[], b: Block, from: number) => row.reduce((x, q, i) => Math.max(x, q.x1 + (i === row.length - 1 ? apart(q.b, b) : heat(q.b, b))), from);
const fill = (bs: Block[], from = 0) => { const out: { b: Block; x0: number; x1: number }[] = []; for (const b of bs) { const x0 = startOf(out, b, from); out.push({ b, x0, x1: x0 + b.w }); } return out; };
/** Least gap between two parts side by side, and whether a maker set it. */
export const between = (p: PartDef, q: PartDef) => { const heat = Math.max(HOT.includes(q.look) ? p.gap?.[2] ?? 0 : 0, HOT.includes(p.look) ? q.gap?.[2] ?? 0 : 0), side = Math.max(sideOf(p), sideOf(q)); return { mm: Math.max(side, heat), maker: heat >= side ? (p.gap?.[2] && HOT.includes(q.look) ? p : q) : p.gap && p.gap[0] >= side && p.gap[0] > 8 ? p : q.gap && q.gap[0] >= side && q.gap[0] > 8 ? q : null }; };

/** What goes near what. Heat goes to the top so it leaves without cooking anything; field wiring lands at the bottom. */
const zoneOf = (d: Dev, p: PartDef) => (p.look === 'dinssr' ? 0 : ['disc', 'pdb', 'mcb', 'psu', 'fusetb', 'fusecc'].includes(p.look) && p.model !== 'diode' ? 1 : ['plc', 'crio', 'box'].includes(p.look) ? 3 : p.look === 'strip' || p.look === 'gnd' ? 4 : 2);
export const sideOf = (p: PartDef) => p.gap?.[0] ?? (p.look === 'psu' ? 10 : p.look === 'contactor' || p.look === 'plc' || p.look === 'crio' || p.look === 'disc' ? 8 : p.look === 'strip' || p.look === 'gnd' ? 8 : p.look === 'safety' || p.look === 'overload' ? 4 : 0.6);

/** How far a part and its wires stand off the plate. cRIO modules stand 30 mm proud of the chassis, and their screw plugs another 19. CLICK asks for 51 mm of air in front. */
export const depthOf = (p: PartDef) => p.size[2] + (p.look === 'crio' ? 30 + 19 : Math.max(0, (p.p.air ?? 15) - 15));
function blocks(devs: Dev[]): Block[][] {
  const zones: Block[][] = [[], [], [], [], []], order = ['disc', 'pdb', 'mcb', 'fusecc', 'fusetb', 'psu'];
  const main = devs.filter(d => d.zone === 'panel' && !d.parent);
  for (const d of main) {
    const p = getPart(d.part), kids = devs.filter(x => x.parent === d.id), side = p.look === 'plc' ? kids.reduce((a, x) => a + getPart(x.part).size[0], 0) : 0;
    zones[zoneOf(d, p)].push({ ids: [d.id], w: p.size[0] + side, h: p.size[1], side: sideOf(p), above: Math.max(p.gap?.[1] ?? 0, FINGER), below: Math.max(p.gap?.[3] ?? p.gap?.[1] ?? 0, FINGER), heat: p.gap?.[2] ?? 0, kind: p.look, depth: depthOf(p) });
  }
  zones[1].sort((a, b) => order.indexOf(a.kind) - order.indexOf(b.kind));
  return zones;
}
/** Fill rails left to right, starting a new one when the next part does not fit. */
function rows(zs: Block[][], usable: number): Row[] | null {
  const out: Row[] = [];
  for (const [z, bs] of zs.entries()) {
    let row: Row | null = null;
    // Relays may share the power rail's spare end, and the controller rail takes what is left of the relays.
    const prev = out.at(-1), join = (z === 2 || z === 3) && prev && prev.blocks[0].kind !== 'dinssr';
    for (const b of bs) {
      if (b.w > usable) return null;
      const upTo = (r: Row, more: Block[]) => fill([...r.blocks, ...more]).at(-1)!.x1, fits = (r: Row) => upTo(r, [b]) <= usable;
      if (!row && join && upTo(prev, bs) + bs.reduce((a, x) => a + (x.side > 1 ? 2 : 0), 0) <= usable) row = prev;
      if (!row || !fits(row)) { row = { blocks: [], up: 0, dn: 0, used: 0 }; out.push(row); }
      row.used = upTo(row, [b]); row.blocks.push(b); row.up = Math.max(row.up, b.h / 2 + b.above); row.dn = Math.max(row.dn, b.h / 2 + b.below);
    }
  }
  return out;
}

/** The door: buttons and lights in a grid, kept clear of deep parts behind them and of the disconnect handle. */
export function doorGrid(devs: Dev[]): { id: string; col: number; row: number }[] {
  const es = devs.filter(d => d.part === 'estop').map(d => d.id), small = ['PL1', 'PL2', 'PB1', 'PB2', 'PB3'].filter(id => devs.some(d => d.id === id)), out: { id: string; col: number; row: number }[] = [];
  const lights = small.filter(x => x.startsWith('PL')), btn = small.filter(x => x.startsWith('PB'));
  lights.forEach((id, i) => out.push({ id, col: i, row: 0 })); btn.forEach((id, i) => out.push({ id, col: i, row: 1 })); es.forEach((id, i) => out.push({ id, col: es.length === 1 && btn.length > 2 ? 1 : i, row: 2 }));
  return out;
}

export function place(devs: Dev[], box: PartDef): Placed | string {
  const [iw, ih] = box.p.inner as [number, number], [bw, bh] = box.size, room = box.p.clear as number, usable = iw - 2 * VDUCT, zs = blocks(devs), rs = rows(zs, usable);
  if (!rs) return 'The controller is wider than the backplate';
  const need = rs.reduce((a, r) => a + r.up + r.dn, 0) + DUCT * (rs.length + 1) + 2 * EDGE;
  if (need > ih) return `Needs ${Math.ceil(need / 25.4)} in of height for ${rs.length} rails; the plate has ${Math.floor(ih / 25.4)} in`;
  const deepest = Math.max(...rs.flatMap(r => r.blocks.map(b => b.depth))) + 15;
  if (deepest > room) return `Too shallow: the deepest part and its wires need ${deepest.toFixed(0)} mm, and the door closes ${room} mm off the plate`;
  // Surplus height becomes empty rails first (room to grow), then finger room.
  const SPARE = 90 + 2 * FINGER, extra = Math.min(2, Math.floor((ih - need) / (SPARE + DUCT)));
  for (let i = 0; i < extra; i++) rs.splice(rs.length - 1, 0, { blocks: [], up: 45 + FINGER, dn: 45 + FINGER, used: 0 });
  const slack = Math.min(16, (ih - need - extra * (SPARE + DUCT)) / (2 * rs.length)), rails: number[] = [], ducts: number[] = [], pos = new Map<string, { x: number; y: number }>();
  let y = ih / 2 - EDGE - Math.max(0, (ih - need - extra * (SPARE + DUCT) - slack * 2 * rs.length) / 2);
  ducts.push(y - DUCT / 2); y -= DUCT;
  const solid: { x0: number; x1: number; y0: number; y1: number; z: number }[] = [];
  for (const r of rs) {
    const ry = y - slack - r.up; rails.push(ry);
    // Spread the row a little when there is room, but keep breakers and terminals tight together.
    const loose = r.blocks.filter((b, i) => i && apart(r.blocks[i - 1], b) > 1).length, air = loose ? Math.min(14, (usable - r.used) / loose) : 0, set: { b: Block; x1: number }[] = [];
    for (const b of r.blocks) {
      const last = set.at(-1), g = last ? apart(last.b, b) : 0, x = Math.max(startOf(set, b, -usable / 2), last ? last.x1 + g + (g > 1 ? air : 0) : -usable / 2);
      const dev = devs.find(d => d.id === b.ids[0])!, own = getPart(dev.part).size[0];
      pos.set(b.ids[0], { x: +(x + own / 2).toFixed(1), y: +(ry - (b.kind === 'gnd' ? 6 : 0)).toFixed(1) }); solid.push({ x0: x, x1: x + b.w, y0: ry - b.h / 2, y1: ry + b.h / 2, z: b.depth + 15 }); set.push({ b, x1: x + b.w });
    }
    y -= r.up + r.dn + 2 * slack; ducts.push(y - DUCT / 2); y -= DUCT;
  }

  /* ---- door ---- */
  const grid = doorGrid(devs), COL = 70, ROW = 72, cols = Math.max(...grid.map(g => g.col), 0) + 1, dsPos = pos.get('DS1'), handle = dsPos ? { ...dsPos } : null, W = cols * COL, H = (Math.max(...grid.map(g => g.row), 0) + 1) * ROW;
  let spot: { x: number; y: number } | null = null;
  const clear = (cx: number, cy: number) => {
    for (const g of grid) {
      const gx = cx + (g.col - (cols - 1) / 2) * COL, gy = cy + H / 2 - ROW * (g.row + 0.5), p = getPart(devs.find(d => d.id === g.id)!.part), hw = p.size[0] / 2 + 6, deep = (p.p.behind ?? 45) + 12;
      if (handle && Math.hypot(gx - handle.x, gy - handle.y) < 85) return false;
      if (solid.some(s => gx + hw > s.x0 && gx - hw < s.x1 && gy + hw > s.y0 && gy - hw < s.y1 && s.z + deep > room)) return false;
    }
    return true;
  };
  for (let cy = bh / 2 - 70 - H / 2; cy >= -bh / 2 + 60 + H / 2 && !spot; cy -= 12) for (const cx of [0, bw / 2 - 60 - W / 2, -(bw / 2 - 90 - W / 2)]) if (Math.abs(cx) + W / 2 <= bw / 2 - 45 && clear(cx, cy)) { spot = { x: cx, y: cy }; break; }
  if (!spot) return 'The door buttons would hit parts behind them when it closes';
  for (const g of grid) pos.set(g.id, { x: +(spot.x + (g.col - (cols - 1) / 2) * COL).toFixed(1), y: +(spot.y + H / 2 - ROW * (g.row + 0.5)).toFixed(1) });

  const free = 1 - rs.reduce((a, r) => a + r.used, 0) / (rs.length * usable);
  return { rails, ducts, pos, free, handle };
}

/** Tries every box and keeps the reason each one passes or fails. */
export function chooseBox(devs: Dev[], watts: number, ambient: number, spareRoom: number, tMax: number, limitedBy: string, mine?: string, k?: number): { list: BoxOption[]; best: string; use: string; placed: Placed } | { list: BoxOption[] } {
  const got = new Map<string, Placed>();
  const list = ENCLOSURES.map((b): BoxOption => {
    const tEnc = ambient + watts / ((k ?? b.p.k) * b.p.area), usd = costOf(b.id) ?? 1e9, r = place(devs, b), base = { part: b.id, usd, tEnc };
    if (typeof r === 'string') return { ...base, ok: false, why: r, free: 0 };
    got.set(b.id, r);
    if (tEnc > tMax - 6) return { ...base, ok: false, free: r.free, why: `Too hot: about ${tEnc.toFixed(0)} °C inside, and ${limitedBy} is limited to ${tMax} °C` };
    if (r.free * 100 < spareRoom - 0.5) return { ...base, ok: false, free: r.free, why: `Fits, but only ${(r.free * 100).toFixed(0)} % of the rail is left` };
    return { ...base, ok: true, free: r.free, why: `${(r.free * 100).toFixed(0)} % of the rail is free, about ${tEnc.toFixed(0)} °C inside` };
  }).sort((a, b) => a.usd - b.usd);
  const best = list.find(x => x.ok); if (!best) return { list };
  const use = list.find(x => x.part === mine && x.ok) ? mine! : best.part;
  return { list, best: best.part, use, placed: got.get(use)! };
}

/** Field devices along the bench: loads at the back, sensors in front. */
export function bench(devs: Dev[]): Map<string, { x: number; y: number }> {
  const pos = new Map<string, { x: number; y: number }>(), f = devs.filter(d => d.zone === 'field' && d.part !== 'mains'), W = 940;
  // Pack in rows; anything that does not fit at full size still gets its own spot, a little closer.
  const lay = (list: Dev[], y0: number, dy: number) => { let x = -W / 2, y = y0; for (const d of list) { const w = getPart(d.part).size[0] + 26; if (x + w > W / 2) { x = -W / 2; y += dy; } pos.set(d.id, { x: +(x + w / 2).toFixed(0), y: +y.toFixed(0) }); x += w; } return y + dy; };
  const big = f.filter(d => ['motor', 'heater'].includes(getPart(d.part).look)), mid = f.filter(d => ['valve', 'limit', 'xmtr'].includes(getPart(d.part).look)), small = f.filter(d => !big.includes(d) && !mid.includes(d));
  let y = lay(big, 0, 215); y = lay(mid, y - (big.length ? 60 : 0), 120); y = lay(small, y - 20, 85);
  const ys = [...pos.values()].map(p => p.y), mid0 = (Math.min(...ys, 0) + Math.max(...ys, 0)) / 2; for (const p of pos.values()) p.y = +(-(p.y - mid0)).toFixed(0);
  return pos;
}

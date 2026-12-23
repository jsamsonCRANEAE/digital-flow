import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { STOCK } from '../src/lux/lamps';
import { candela, readIes } from '../src/lux/ies';
import { RoomLight } from '../src/lux/room';
import { lampsOf, rooms } from './light/lux-rooms';

/** From the makers' own reports, which their software worked out from the same tests: light, power, light within 30, 60 and 90 degrees of straight down, and the share that reaches the work in an empty room.
 *  By room ratio, then wall reflectance (70, 50, 30, 10 %), with ceiling 80 % and floor 20 %. The method behind the table assumes an even spread of lamps, so they are set close together here. */
const REPORT: Record<string, { no: string; lm: number; w: number; cu: Record<number, [number, number, number, number]> }> = {
  troffer: { no: 'P232322', lm: 5157, w: 50.3, cu: { 2: [99, 91, 84, 78], 3: [90, 79, 71, 65], 5: [76, 63, 54, 47], 8: [60, 47, 38, 32] } },
  panel: { no: 'P284414', lm: 2551, w: 19.6, cu: { 2: [98, 90, 83, 77], 3: [90, 79, 71, 64], 5: [75, 62, 53, 47], 8: [60, 46, 38, 32] } },
  bay: { no: 'P978928', lm: 26925, w: 152.8, cu: { 2: [103, 96, 90, 86], 3: [95, 86, 79, 73], 5: [81, 70, 62, 56], 8: [65, 53, 45, 40] } },
};
const photo = (id: string) => readIes(STOCK.find(s => s.id === id)!.text);
describe('the makers\' lamp files', () => {
  it('come from a named lab and report, untouched', () => { for (const s of STOCK) { const p = readIes(s.text); expect(p.report, s.id).toMatch(/^P\d+/); expect(p.maker).toMatch(/COOPER/); expect(p.cat.length).toBeGreaterThan(4); expect(p.lab).toMatch(/INNOVATION CENTER/); expect(s.url).toContain(encodeURIComponent(p.cat)); } });
  it('add up to the light and power each file and report states', () => { for (const s of STOCK) { const p = readIes(s.text), said = +/\[_ABSOLUTELUMENS\]\s*([\d.]+)/.exec(s.text)![1]; expect(Math.abs(p.lumens / said - 1), `${s.id} ${p.lumens} ${said}`).toBeLessThan(0.006); } for (const [id, r] of Object.entries(REPORT)) { const p = photo(id); expect(p.report).toContain(r.no); expect(Math.abs(p.lumens / r.lm - 1)).toBeLessThan(0.006); expect(p.watts).toBeCloseTo(r.w, 1); } });
  it('read the troffer as wider across than along, as its report shows', () => { const p = photo('troffer'); expect(candela(p, 45, 0)).toBeCloseTo(1107.7, 0); expect(candela(p, 45, 90)).toBeGreaterThan(1300); });
  it('match the maker\'s share of light reaching the work in an empty room', () => {
    const out: string[] = [], off: number[] = []; for (const [id, r] of Object.entries(REPORT)) for (const [rcr, row] of Object.entries(r.cu)) for (const [i, wall] of [0.7, 0.5, 0.3, 0.1].entries()) {
      const h = 3, s = (10 * h) / +rcr, n = Math.max(2, Math.ceil(s / (h * 0.5))), p = photo(id), room = new RoomLight({ w: s, d: s, h, ceil: 0.8, wall, floor: 0.2, blocks: [], lamps: Array.from({ length: n * n }, (_, k) => ({ p, x: ((k % n) + 0.5) * (s / n), y: (Math.floor(k / n) + 0.5) * (s / n), z: h - 0.001, turn: 0, gain: 1 })) }, s / 12).run(), m = 8; let e = 0; for (let a = 0; a < m; a++) for (let b = 0; b < m; b++) e += room.at(((a + 0.5) / m) * s, ((b + 0.5) / m) * s, 0.001, [0, 0, 1]).all / m / m;
      const cu = (e * s * s * 100) / (n * n * r.lm); off.push(cu / row[i] - 1); out.push(`${id} RCR ${rcr} walls ${wall}: ${cu.toFixed(1)} here, ${row[i]} in the report`);
    }
    if (process.env.SHOW) console.log(out.join('\n'), '\nmean', off.reduce((a, b) => a + b) / off.length, 'worst', Math.max(...off.map(Math.abs))); expect(Math.max(...off.map(Math.abs))).toBeLessThan(0.08);
  }, 60000);
});
describe('against Radiance', () => {
  const ref = new URL('./light/lux-reference.json', import.meta.url), cases = rooms(); if (process.env.LUX_ROOMS) writeFileSync(process.env.LUX_ROOMS, JSON.stringify(cases));
  for (const c of cases) it.runIf(existsSync(ref))(`gives the same light in the ${c.name} room`, () => {
    const want = JSON.parse(readFileSync(ref, 'utf8'))[c.name] as { direct: number[]; all: number[] }, r = new RoomLight({ ...c.room, lamps: lampsOf(c) }).run(), got = c.points.map(p => r.at(p[0], p[1], p[2], p[3])), by = new Map<string, [number, number]>(); c.points.forEach((_, i) => { const k = c.at?.[i] ?? String(i), v = by.get(k) ?? [0, 0]; by.set(k, [v[0] + got[i].all, v[1] + want.all[i]]); });
    const off = [...by].map(([k, [a, b]]) => ({ k, a, b, d: a / b - 1 })); if (process.env.SHOW) console.log(c.name, off.map(o => `\n  ${o.k} ${o.a.toFixed(0)} ${o.b.toFixed(0)} ${(o.d * 100).toFixed(1)} %`).join('')); for (const o of off) expect(Math.abs(o.d), `${c.name} ${o.k}: ${o.a} here, ${o.b} in Radiance`).toBeLessThan(c.name === 'lab' ? 0.03 : 0.06); expect(Math.abs(off.reduce((s, o) => s + o.d, 0) / off.length)).toBeLessThan(0.03);
  }, 30000);
});

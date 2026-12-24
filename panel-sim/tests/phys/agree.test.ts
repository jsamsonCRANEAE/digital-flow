import fs from 'node:fs';
import { describe, expect, it } from 'vitest';
import { initSync } from '../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_diffsol.js';
import { solve } from '../../src/phys/waves';
import { start, wavesFile } from '../phys-helpers';

/** The same equations worked out by OpenModelica, a separate program that shares no code with Rumoca. See openmodelica/README.md. */
const ref = JSON.parse(fs.readFileSync(new URL('./openmodelica/reference.json', import.meta.url), 'utf8')) as Record<string, Record<string, number[]> & { t: number[]; span: any }>;
const lib = fs.readFileSync(new URL('../../src/phys/lib.mo', import.meta.url), 'utf8'), make = start(); initSync({ module: wavesFile() });
const LIVE: Record<string, (t: number) => Record<string, number>> = {
  Conveyor: t => ({ tau: t < 2 ? 1.2 : 0.35, kd: 0.02, wr: 150, load: 10, jam: 0 }), PumpTank: t => ({ tau: 2.2, kd: 0.05, wr: 180, valve: t < 5 ? 1 : 0.4, drain: t < 7 ? 0 : 1, jam: 0 }),
  Cylinder: t => ({ sol: t >= 0.1 && t < 0.7 ? 1 : 0, push: 50, jam: 0 }), Vessel: t => ({ fill: t < 3 ? 1 : 0, vent: t >= 6 ? 1 : 0, leak: 0 }), Block: t => ({ watts: t < 40 ? 100 : 0, Ta: 298.15, soak: 0 }),
};
const WAVE: Record<string, [number, number]> = { SsrWave: [0.1, 5e-5], CoilWave: [0.08, 2e-5], InrushWave: [0.1, 5e-5], MotorWave: [0.5, 1e-4] };
/** Straight-line reading of a curve at the reference's times. */
const read = (T: number[], Y: number[], x: number[]) => { let j = 0; return x.map(t => { while (j < T.length - 2 && T[j + 1] < t) j++; const h = T[j + 1] - T[j]; return h > 0 ? Y[j] + ((Y[j + 1] - Y[j]) * (t - T[j])) / h : Y[j + 1]; }); };
const compare = (m: string, T: number[], y: Record<string, number[]>) => { for (const [k, v] of Object.entries(y)) { const a = read(T, v, ref[m].t), e = a.map((q, i) => q - ref[m][k][i]), rms = Math.sqrt(e.reduce((s, q) => s + q * q, 0) / e.length) / ref[m].span[k]; expect(rms, `${m}.${k}: ${(rms * 100).toFixed(3)} % of its range`).toBeLessThan(0.002); } };
const names = (m: string) => Object.keys(ref[m]).filter(k => k !== 't' && k !== 'span');

describe('Rumoca and OpenModelica agree', () => {
  for (const m of Object.keys(LIVE)) it(m, () => {
    const end = Math.max(...ref[m].t), dt = m === 'Block' ? 0.005 : 0.001, s = make(m, {}, LIVE[m](0)), T: number[] = [], y = Object.fromEntries(names(m).map(k => [k, [] as number[]])); let last = '';
    for (let i = 0; i * dt <= end + 2 * dt; i++) { T.push(i * dt); for (const k of names(m)) y[k].push(s.get(k)!); const j = JSON.stringify(Object.entries(LIVE[m]((i + 1e-6) * dt))); if (j !== last) { s.set_inputs(j); last = j; } s.step(dt); }
    compare(m, T, y);
  });
  for (const [m, [end, dt]] of Object.entries(WAVE)) it(m, () => { const c = solve(lib, m, {}, end, dt, names(m)); compare(m, c.t, c.y); });
});

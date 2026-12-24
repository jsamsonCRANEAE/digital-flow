import fs from 'node:fs';
import { describe, expect, it } from 'vitest';
import { initSync } from '../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_diffsol.js';
import { getPart } from '../../src/catalog';
import { defaults, fromPanel, mean, rms, WAVES, type WaveKind } from '../../src/phys/wave-specs';
import { SAMPLES } from '../../src/phys/samples';
import { runOwn, solve } from '../../src/phys/waves';
import { get } from '../example-suite';
import { start, wavesFile } from '../phys-helpers';

start(); initSync({ module: wavesFile() }); const lib = fs.readFileSync(new URL('../../src/phys/lib.mo', import.meta.url), 'utf8');
const go = (k: WaveKind, o: Record<string, number> = {}) => { const S = WAVES[k], f = { ...defaults(k), ...o } as Record<string, number>, r = S.run(f), want = [...S.lanes.map(l => l.key), ...(S.extra ?? [])], c = solve(lib, S.model, r.params, r.tEnd, r.dt, want); return { c, f, r, tell: S.tell(c, f) }; };
const near = (a: number, b: number, tol: number) => expect(Math.abs(a / b - 1), `${a} against ${b}`).toBeLessThan(tol), num = (s: string) => parseFloat(s.replace(/,/g, ''));

describe('solid state relay', () => {
  it('waits for the zero crossing, then carries the heater current until the next one after it is told to stop', () => {
    const { c, tell } = go('ssr', { on: 21, off: 71 }), I = (120 - 0.9 * 1.05) / 28.82; // the 1 V switch drop is square, so 0.9 of it counts against a sine
    near(rms(c, 'i', 0.0251, 0.0251 + 2 / 60), I, 0.002); near(num(tell[2].value), 0.9 * 1.03 * I, 0.08); near(num(tell[0].value), 25 - 21, 0.03); near(num(tell[1].value), 75 - 71, 0.03);
  });
  it('one that does not wait turns on at once', () => expect(num(go('ssr', { on: 21, zero: 0 }).tell[0].value)).toBeLessThan(0.15));
  it('leaks what its snubber lets through', () => { const { tell } = go('ssr', { Cs: 100, W: 200 }); near(num(tell.at(-1)!.value), 2 * Math.PI * 60 * 1e-7 * 120 * 1000, 0.06); });
});
describe('coil', () => {
  it('with a diode, the current dies away as the coil time constant says', () => {
    // L di/dt = -(R i + 0.7 + drop), so t = tau·ln((I + Vd/R)/(h·I + Vd/R)).
    const { tell, f } = go('coil', { guard: 1 }), R = 24 * 24 / 7, I = 24 / R, Vd = 0.7 / R, h = f.hold / 100; near(num(tell[1].value), 30 * Math.log((I + Vd) / (h * I + Vd)), 0.02); expect(num(tell[0].value)).toBeLessThan(26);
  });
  it('a clamp lets go several times sooner, and a bare contact sooner still, but at a price in volts', () => { const [bare, diode, clamp] = [0, 1, 2].map(guard => go('coil', { guard }).tell.map(t => num(t.value))); expect(clamp[1]).toBeLessThan(diode[1] / 2.5); expect(bare[1]).toBeLessThan(clamp[1]); expect(bare[0]).toBeGreaterThan(300); near(clamp[0], 43, 0.1); });
});
describe('inrush', () => {
  it('at the top of the wave, the first peak is all the voltage over all the resistance', () => { const { tell } = go('inrush'); near(num(tell[0].value), (120 * Math.SQRT2 - 1.6) / 5.3, 0.01); });
  it('is gentler when switched on at the zero crossing', () => expect(num(go('inrush', { deg: 0 }).tell[0].value)).toBeLessThan(num(go('inrush').tell[0].value)));
});
describe('motor start', () => {
  it('runs steadily where the torque of the equivalent circuit meets the load', () => {
    const { c, r } = go('motor'), P = r.params as Record<string, number>, w = (c.y.rpm.at(-1)! * Math.PI) / 30, ws = 60 * Math.PI, s = 1 - w / ws, X = 2 * Math.PI * 60, V = 208 / Math.sqrt(3);
    const a = P.Rr / s, xr = X * P.Llr, xm = X * P.Lm, d = a * a + (xr + xm) ** 2, zr = (a * xm * xm) / d, zi = (xm * (a * a + xr * (xr + xm))) / d, T = ((3 * V * V) / ((P.Rs + zr) ** 2 + (X * P.Lls + zi) ** 2)) * zr / ws;
    const end = c.t.at(-1)!, te = mean(c, c.y.te, end - 1 / 60, end); near(te, T, 0.02); near(te, P.TL * (w / 184) ** 2, 0.02); // both the circuit and the load agree
  });
  it('the first peak is above the nameplate locked-rotor figure, because of the offset', () => { const { tell } = go('motor'); expect(num(tell[0].value)).toBeGreaterThan(3.54 * 7.9 * 1.41); expect(num(tell[0].value)).toBeLessThan(3.54 * 7.9 * 2.6); });
  it('bigger motors reach speed inside the picture', () => { for (const [hp, fla, J] of [[5, 16.7, 0.03], [10, 30.8, 0.08]]) expect(go('motor', { hp, fla, J, lra: 6.5 }).tell[1].value).not.toMatch(/longer/); });
});
describe('figures from the panel', () => {
  it('finds the right parts', () => { expect(fromPanel('ssr', get('heater'), getPart).map(x => x.f)).toEqual([{ V: 120, W: 500 }]); expect(fromPanel('motor', get('motor'), getPart)[0].f).toMatchObject({ V: 208, hp: 1, fla: 3.54, lra: 7.9 }); expect(fromPanel('coil', get('pressure'), getPart).length).toBeGreaterThan(1); for (const id of ['heater', 'motor', 'pressure']) for (const x of fromPanel('inrush', get(id), getPart)) for (const v of Object.values(x.f)) expect(Number.isFinite(v)).toBe(true); });
});
describe('your own model', () => {
  for (const s of SAMPLES) it(`sample: ${s.name}`, () => { const c = runOwn(lib, s.src, s.model, s.tEnd); for (const k of s.show) { expect(c.y[k], k).toBeDefined(); expect(Math.max(...c.y[k]) - Math.min(...c.y[k]), k).toBeGreaterThan(0); } });
  it('says what is wrong in words', () => {
    const bad = (src: string) => { try { runOwn(lib, src, 'Bad', 1); return 'ran'; } catch (e) { return (e as Error).message; } };
    expect(bad('model Bad\n Real x(start = 0);\nequation\n der(x) = y;\nend Bad;')).toBe("Unresolved component reference: 'y'"); expect(bad('model Bad\n Real x; Real y;\nequation\n der(x) = 1;\nend Bad;')).toMatch(/1 equations for 2 unknowns/); expect(bad('model Bad\n Real x(start = 0)\nequation\n der(x) = 1;\nend Bad;')).toMatch(/Unexpected `equation`/);
  });
});

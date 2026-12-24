import { describe, expect, it } from 'vitest';
import { WasmSimulationSession } from '@cognipilot/rumoca';
import lib from '../../src/phys/lib.mo?raw';
import { leanly, share, tally } from '../../src/phys/lean';
import { start } from '../phys-helpers';

start();
const CASES: [string, string, Record<string, number>, (i: number) => Record<string, number>, string[]][] = [
  ['Conveyor', 'ratio = 20', { tau: 8, kd: 0.02, wr: 0, load: 10, jam: 0 }, i => ({ tau: i < 150 ? 8 : 0.1, kd: i < 150 ? 0.02 : 1.07, wr: i < 150 ? 0 : 188.4, load: i > 200 ? 40 : 10, jam: 0 }), ['w', 'pos', 'slip']],
  ['PumpTank', '', { tau: 6, kd: 0.03, wr: 0, valve: 1, drain: 0, jam: 0 }, i => ({ tau: i < 100 ? 6 : 2, kd: i < 100 ? 0.03 : 1, wr: i < 100 ? 0 : 180, valve: i < 250 ? 1 : 0, drain: i > 150 ? 1 : 0, jam: 0 }), ['w', 'level', 'lpm']],
  ['Cylinder', '', { sol: 0, push: 50, jam: 0 }, i => ({ sol: i % 200 < 100 ? 1 : 0, push: 50, jam: 0 }), ['x', 'v', 'pA', 'pB']],
  ['Vessel', '', { fill: 1, vent: 0, leak: 0 }, i => ({ fill: i < 200 ? 1 : 0, vent: i > 250 ? 1 : 0, leak: 0 }), ['psi', 'degC']],
  ['Block', '', { watts: 0, Ta: 298, soak: 0 }, i => ({ watts: i % 80 < 40 ? 500 : 0, Ta: 298, soak: 0 }), ['bodyC', 'sheathC']],
];
const make = (m: string, p: string, inp: Record<string, number>) => WasmSimulationSession.withInteractiveOptions(`${lib}\nmodel Live extends DryRun.${m}(${p}); end Live;`, 'Live', 1e-3, 'auto', 1e-6, 1e-6, JSON.stringify(Object.entries(inp)));
/** Every value as its 64 bits, so that "the same" means the same. */
const run = (s: WasmSimulationSession, inp: (i: number) => Record<string, number>, sig: string[]) => { const o: string[] = [], v = new DataView(new ArrayBuffer(8)); for (let i = 0; i < 400; i++) { s.set_inputs(JSON.stringify(Object.entries(inp(i)))); s.step(5e-3); for (const k of sig) { v.setFloat64(0, s.get(k)!); o.push(v.getBigUint64(0).toString(16)); } } return o; };

/** Says which run it was when the engine stops. */
const stage = <T>(n: string, f: () => T): T => { try { return f(); } catch (e) { throw new Error(`${n} run: ${(e as Error)?.message ?? e}`, { cause: e }); } };

/** Spoils the shared page before each call into a generated module. */
function spoiled<T>(f: () => T): { out: T; calls: () => number } {
  const I = WebAssembly.Instance; let calls = 0; const foul = () => { calls++; for (const p of tally.pages.values()) new Float64Array(p.buffer).fill(NaN); };
  WebAssembly.Instance = new Proxy(I, { construct(T0, a: [WebAssembly.Module, WebAssembly.Imports?]) { const r = new T0(...a), ex = Object.fromEntries(Object.entries(r.exports).map(([k, v]) => [k, typeof v === 'function' ? (...q: unknown[]) => { foul(); return (v as (...z: unknown[]) => unknown)(...q); } : v])); return new Proxy(r, { get: (t, k) => (k === 'exports' ? ex : Reflect.get(t, k, t)) }); } });
  try { return { out: f(), calls: () => calls }; } finally { WebAssembly.Instance = I; }
}

describe('one scratch page for all of the engine\'s modules', () => {
  for (const [m, p, inp, drive, sig] of CASES) it(`${m}: the same to the last bit, even with the page spoiled before every call`, () => {
    const plain = make(m, p, inp), want = stage('plain', () => run(plain, drive, sig)), n = tally.shared, kept = tally.asCame, s = leanly(() => make(m, p, inp)); expect(tally.shared - n).toBeGreaterThan(10); expect(tally.asCame).toBe(kept);
    expect(stage('shared', () => run(s, drive, sig))).toEqual(want); const bad = spoiled(() => leanly(() => make(m, p, inp))); expect(stage('spoiled', () => run(bad.out, drive, sig))).toEqual(want); expect(bad.calls()).toBeGreaterThan(1000);
    expect(new Set(want).size).toBeGreaterThan(100);
  }, 60000);
  it('two machines taking turns do not disturb each other', () => {
    const one = CASES[2], two = CASES[0], a = run(make(one[0], one[1], one[2]), one[3], one[4]), b = run(make(two[0], two[1], two[2]), two[3], two[4]), x = leanly(() => make(one[0], one[1], one[2])), y = leanly(() => make(two[0], two[1], two[2])), step = (c: typeof one, s: WasmSimulationSession, i: number) => { s.set_inputs(JSON.stringify(Object.entries(c[3](i)))); s.step(5e-3); };
    for (let i = 0; i < 400; i++) { step(one, x, i); step(two, y, i); } const hex = (v: number) => { const d = new DataView(new ArrayBuffer(8)); d.setFloat64(0, v); return d.getBigUint64(0).toString(16); };
    expect(one[4].map(k => hex(x.get(k)!))).toEqual(a.slice(-one[4].length)); expect(two[4].map(k => hex(y.get(k)!))).toEqual(b.slice(-two[4].length));
  }, 60000);
  it('leaves alone what is not of that shape', () => {
    const head = [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0]; expect(share(new Uint8Array(head))).toBeNull(); expect(share(new Uint8Array([1, 2, 3]))).toBeNull(); expect(share(new Uint8Array([...head, 5, 3, 1, 1, 1]))).toBeNull(); expect(share(new Uint8Array([...head, 5, 4, 1, 1, 1, 1]))).toBeNull();
    // A page with no stated most, and one that is cut short.
    const imp = [2, 15, 1, 3, 101, 110, 118, 6, 109, 101, 109, 111, 114, 121, 2, 0, 1]; expect(share(new Uint8Array([...head, ...imp, 5, 3, 1, 0, 1]))).toBeNull(); expect(share(new Uint8Array([...head, ...imp, 5, 9, 1, 1, 1, 1]))).toBeNull(); const ok = share(new Uint8Array([...head, ...imp, 5, 4, 1, 1, 1, 1])); expect(ok && WebAssembly.validate(ok.code as BufferSource)).toBe(true);
    expect(WebAssembly.Module.name).toBe('Module');
  });
});

import { describe, expect, it } from 'vitest';
import { ASKS, KEYS, makeOf, NAMES, Reader, STANDARD, stick, swapped, Teach, value, type Raw } from '../../src/pad/read';

const pad = (o: Partial<Raw> & { n?: number; on?: Record<number, number>; ax?: number[] } = {}): Raw => ({ id: 'x', mapping: 'standard', index: 0, connected: true, buttons: Array.from({ length: o.n ?? 17 }, (_, i) => ({ pressed: (o.on?.[i] ?? 0) > 0.5, value: o.on?.[i] ?? 0 })), axes: o.ax ?? [0, 0, 0, 0], ...o });
describe('the sticks', () => {
  it('rest at nothing, reach full travel, and keep their direction', () => { expect(stick(0.1, 0.1)).toEqual([0, 0]); expect(Math.hypot(...stick(1, 0))).toBeCloseTo(1, 6); expect(Math.hypot(...stick(0.72, 0.72))).toBeCloseTo(1, 6); for (const a of [0.2, 1, 2.6, 4]) { const [x, y] = stick(Math.cos(a) * 0.5, Math.sin(a) * 0.5); expect(Math.atan2(y, x)).toBeCloseTo(Math.atan2(Math.sin(a), Math.cos(a)), 6); } });
  it('start from zero at the edge of the ignored middle, and only ever grow', () => { let last = 0; for (let m = 0.161; m <= 1; m += 0.01) { const v = Math.hypot(...stick(m, 0)); expect(v).toBeGreaterThanOrEqual(last - 1e-12); last = v; } expect(Math.hypot(...stick(0.17, 0))).toBeLessThan(0.01); });
  it('a broken reading is no movement', () => expect(stick(NaN, 0)).toEqual([0, 0]));
});
describe('the buttons', () => {
  it('a press is told once, a D-pad repeats like a held key', () => {
    const r = new Reader(); r.hush(pad()); expect([...r.look(pad({ on: { 0: 1, 12: 1 } }), 0).hit].sort()).toEqual(['a', 'up']); expect([...r.look(pad({ on: { 0: 1, 12: 1 } }), 300).hit]).toEqual([]); expect([...r.look(pad({ on: { 0: 1, 12: 1 } }), 400).hit]).toEqual(['up']); expect([...r.look(pad({ on: { 0: 1, 12: 1 } }), 440).hit]).toEqual([]); expect([...r.look(pad({ on: { 0: 1, 12: 1 } }), 520).hit]).toEqual(['up']); expect([...r.look(pad(), 600).up].sort()).toEqual(['a', 'up']);
  });
  it('a finger resting on a trigger does not rattle', () => { const r = new Reader(); r.hush(pad()); let n = 0; for (const v of [0.1, 0.31, 0.25, 0.31, 0.22, 0.33, 0.1]) if (r.look(pad({ on: { 7: v } }), 0).hit.has('rt')) n++; expect(n).toBe(1); });
  it('what is held when it connects is not a press', () => { const r = new Reader(); r.hush(pad({ on: { 0: 1 } })); expect(r.look(pad({ on: { 0: 1 } }), 0).hit.size).toBe(0); r.look(pad(), 1); expect(r.look(pad({ on: { 0: 1 } }), 2).hit.has('a')).toBe(true); });
  it('fewer buttons or axes than expected is not an error', () => { const n = new Reader().look(pad({ n: 4, ax: [] }), 0); expect(n.busy).toBe(false); expect(value(pad({ n: 2 }), { b: 9 })).toBe(0); });
  it('swapping changes only which of two says yes', () => { const s = swapped(STANDARD); expect(s.keys.a).toEqual({ b: 1 }); expect(s.keys.b).toEqual({ b: 0 }); expect(s.keys.x).toEqual({ b: 2 }); expect(STANDARD.keys.a).toEqual({ b: 0 }); });
  it('names follow what is printed on each make', () => { expect(makeOf('Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 0b13)')).toBe('xbox'); expect(makeOf('DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)')).toBe('ps'); expect(makeOf('057e-2009-Pro Controller')).toBe('nin'); expect(makeOf('USB Gamepad')).toBe('other'); expect([NAMES.ps.a, NAMES.nin.a, NAMES.xbox.a]).toEqual(['✕', 'B', 'A']); for (const m of Object.values(NAMES)) expect(Object.keys(m).sort()).toEqual([...KEYS].sort()); });
});
/** An odd controller: buttons shuffled, triggers on an axis that rests at -1, and the D-pad on one hat axis that rests off the scale. */
describe('teaching a controller the browser does not know', () => {
  const REST = [0, 0, 0, -1, -1, 0, 3.29], HAT = { up: -1, right: -0.43, down: 0.14, left: 0.71 }, B: Record<string, number> = { a: 1, b: 2, x: 0, y: 3, lb: 4, rb: 5, view: 8, menu: 9, ls: 10, rs: 11 }, AX: Record<string, [number, number]> = { lt: [3, 1], rt: [4, 1], lx: [0, 1], ly: [1, -1], rx: [2, 1], ry: [5, 1] };
  const show = (k: string) => { const ax = [...REST]; if (k in HAT) ax[6] = HAT[k as keyof typeof HAT]; else if (AX[k]) ax[AX[k][0]] = AX[k][1]; return pad({ mapping: '', ax, on: k in B ? { [B[k]]: 1 } : {} }); }, idle = pad({ mapping: '', ax: REST });
  const run = (skip: string[] = []) => { const T = new Teach(); let t = 0; const feed = (g: Raw, ms: number) => { let d = false; for (let e = t + ms; t < e; t += 16) d = T.feed(g, t); return d; }; feed(idle, 50); for (const q of ASKS) { const k = 'k' in q ? q.k : q.x; feed(show(skip.includes(k) ? 'a' : k), 200); feed(idle, 60); } return T; };
  it('learns every input, and then reads each of them back', () => { const T = run(); expect(T.ask).toBeNull(); const r = new Reader(T.out); for (const k of KEYS) { const v = r.look(show(k), 0).v; for (const q of KEYS) expect([k, q, v[q] > 0.9]).toEqual([k, q, q === k]); } expect(new Reader(T.out).look(idle, 0).busy).toBe(false); expect(new Reader(T.out).look(show('ly'), 0).l[1]).toBeCloseTo(1, 6); expect(new Reader(T.out).look(show('rx'), 0).r).toEqual([1, 0]); });
  it('the first button skips what the controller lacks', () => { const T = run(['ls', 'rs']); expect(T.ask).toBeNull(); expect(T.out.keys.ls).toBeUndefined(); expect(T.out.keys.menu).toEqual({ b: 9 }); expect(new Reader(T.out).look(show('a'), 0).on.ls).toBe(false); });
  it('one long press answers one question', () => { const T = new Teach(); T.feed(idle, 0); for (let t = 16; t < 3000; t += 16) T.feed(show('a'), t); expect(T.i).toBe(1); });
});

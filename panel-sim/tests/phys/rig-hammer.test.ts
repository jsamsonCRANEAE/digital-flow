import { expect, it } from 'vitest';
import { design } from '../../src/design';
import { blankNeed, newItem, type Item } from '../../src/design/need';
import type { Rig } from '../../src/phys/rig';
import type { RigDef } from '../../src/types';
import { go, up } from './rig-help';

let id = 9300; const it2 = (i: Partial<Item> & Pick<Item, 'k'>) => ({ ...newItem(i.k, '208'), ...i, id: id++ }) as Item;
const r = design(blankNeed({ name: 'Hammer', supply: '208', ctl: 'click', items: [it2({ k: 'motor', name: 'Fill pump', hp: 1 }), it2({ k: 'valve', name: 'Fill valve', rest: 'nc' })] })); if (!r.ok) throw new Error(r.problems.join());
const p = r.design.project;
/** Runs the pump up, then stops the valve one way or another. */
const shut = (fault: string, L: number, D = 26.6) => {
  const s = up(p, [{ id: 'R1', name: 'Fill pump', kind: 'pump', p: { D, L, vol: 500 }, on: { motor: 'M1', valve: 'SV1' } } satisfies RigDef]), out = () => ({ ...(s.rigs.get('R1') as Rig).out }); go(s, p.safety!.setup); for (let i = 0; i < 1500; i++) s.step();
  const before = out(), at = (s.rigs.get('R1') as Rig).ses.get('pv')!; s.setFault('SV1', fault); for (let i = 0; i < 600; i++) s.step(); const after = out(), v = before.lpm / 6e4 / ((Math.PI / 4) * (D / 1000) ** 2); return { before, after, rise: after.peak - at, most: (998.2 * 1400 * v) / 1e5, said: s.events.filter(e => /water hammer/.test(e.msg)) };
};

it('a valve that jams shut in an instant hits its own limit, and the panel says so', () => {
  // The panel hands over the valve's average for each 5 ms, so the stop is spread over up to that long. For a pipe that rings at c/L that takes sin(x)/x off the surge, and the damping takes a little more.
  const x = ((1400 / 6) * 0.005) / 2, least = (Math.sin(x) / x) * Math.exp((-Math.PI / 2) * 0.02);
  const a = shut('stuckClosed', 6); expect(a.before.lpm).toBeGreaterThan(60); expect(Math.abs(a.after.lpm)).toBeLessThan(1); expect(a.rise).toBeGreaterThan(a.most * least * 0.99); expect(a.rise).toBeLessThan(a.most); expect(a.after.peak * 14.5).toBeGreaterThan(150); expect(a.said).toHaveLength(1); expect(a.said[0].dev).toBe('SV1');
}, 60000);
it('at its usual pace the same valve is within its limit on a short pipe, and a longer pipe hits harder', () => {
  const a = shut('coilOpen', 6), b = shut('coilOpen', 30); expect(Math.abs(a.after.lpm)).toBeLessThan(1); expect(a.after.peak).toBeGreaterThan(a.after.bar * 1.5); expect(a.after.peak * 14.5).toBeLessThan(150); expect(a.said).toHaveLength(0);
  expect(b.after.peak).toBeGreaterThan(a.after.peak * 1.3); expect(b.rise).toBeLessThan(b.most);
}, 60000);

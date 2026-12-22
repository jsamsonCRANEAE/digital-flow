import { describe, expect, it } from 'vitest';
import { PARTS, getPart } from '../src/catalog';
import { EDIT } from '../src/catalog/editable';
import { review } from '../src/engine/review';
import { get } from './example-suite';
import { lengthFn } from '../src/scene/geometry';
import { dc24, dev, logs, mk, w } from './helpers';

describe('catalog', () => {
  it('has unique ids and terminal names', () => {
    expect(new Set(PARTS.map(p => p.id)).size).toBe(PARTS.length);
    for (const p of PARTS) expect(new Set(p.terms.map(t => t.id)).size, p.id).toBe(p.terms.length);
  });
  it('names a source wherever it claims one, and says what is still typical', () => {
    for (const p of PARTS) if (p.prov !== 'typical') { expect(p.src, p.id).toMatch(/^https:\/\//); if (!['c0-08nd3'].includes(p.id)) expect(p.note, p.id).toBeTruthy(); }
  });
  it('offers only settings the engine reads', () => {
    for (const p of PARTS) for (const [k, , t] of EDIT[p.model] ?? []) if (t === 'n') expect(typeof (p.p[k] ?? (k === 'heatsink' ? p.p.rBare : undefined)), `${p.id}.${k}`).toBe('number');
  });
  it('points every I/O channel at real terminals', () => {
    for (const p of PARTS) for (const s of p.p.points ?? []) for (const k of ['a', 'b', 'c', 's', 'ex']) if (s[k]) expect(p.terms.map(t => t.id), `${p.id} ${s.tag}.${k}`).toContain(s[k]);
  });
});

describe('ratings that bite in the field', () => {
  const rack = (part: string, more: any[], wires: any[]) => { const d = dc24(); return mk([...d.devs, dev('NI1', 'crio-9056'), dev('M1', part, {}, { parent: 'NI1', slot: 1 }), ...more], [...d.wires, w('PS1:+', 'NI1:V+'), w('PS1:-', 'NI1:V-'), ...wires]); };
  /** A plain resistor made from the generic 24 V load. */
  const ohms = (id: string, r: number) => dev(id, 'load-24', { wattsIn: 576 / r });
  const loop = (r: number) => { const s = rack('ni-9265', [ohms('R1', r)], [w('PS1:+', 'M1:Vsup'), w('PS1:-', 'M1:COM'), w('M1:AO0', 'R1:+'), w('R1:-', 'M1:COM0')]); s.run(2.5); s.apply({ op: 'force', dev: 'NI1', tag: 'Mod1/AO0', v: 20 }); s.run(0.3); return { mA: (s.volts('R1:+', 'R1:-').dc / r) * 1000, log: logs(s).join('\n') }; };
  it('a 9265 holds 20 mA into 500 ohms but runs out of its 12 V compliance at 800', () => {
    const a = loop(500), b = loop(800);
    expect(a.mA).toBeCloseTo(20, 1); expect(a.log).not.toMatch(/compliance/);
    expect(b.mA).toBeGreaterThan(14.5); expect(b.mA).toBeLessThan(15.8); expect(b.log).toMatch(/12 V compliance/);
  });
  it('warns when a 9203 input sits straight across 24 V', () => {
    const s = rack('ni-9203', [], [w('PS1:+', 'M1:AI0', 20), w('M1:COM', 'PS1:-', 20)]); s.run(3); expect(logs(s).join('\n')).toMatch(/far beyond its 20 mA range/); expect(s.models.get('M1')!.dead).toBeFalsy();
  });
  const click = (wires: any[], more: any[] = []) => { const d = dc24(); return mk([...d.devs, dev('PLC1', 'c0-11dd1e-d'), ...more], [...d.wires, w('PS1:+', 'PLC1:V+', 16), w('PS1:-', 'PLC1:V-', 16), w('PLC1:C3', 'PS1:-', 16), ...wires]); };
  it('CLICK outputs stay dead until +V is wired, and the log says why', () => {
    const go = (v: boolean) => { const s = click([w('PS1:+', 'K1:A1'), w('K1:A2', 'PLC1:Y1', 16), ...(v ? [w('PS1:+', 'PLC1:V', 16)] : [])], [dev('K1', 'relay-ice')]); s.run(2.5); s.apply({ op: 'force', dev: 'PLC1', tag: 'Y001', v: 1 }); s.run(0.3); return s; };
    const ok = go(true), no = go(false); expect(ok.models.get('K1')!.state.on).toBe(true); expect(no.models.get('K1')!.state.on).toBe(false); expect(logs(no).join('\n')).toMatch(/No 24 V between \+V and C3/);
  });
  it('a CLICK output shorted to +24 V is destroyed', () => {
    const s = click([w('PS1:+', 'PLC1:V', 16), w('PS1:+', 'PLC1:Y1', 16)]); s.run(2.5); s.apply({ op: 'force', dev: 'PLC1', tag: 'Y001', v: 1 }); s.run(0.3); expect(s.models.get('PLC1')!.dead).toMatch(/output/);
  });
  it('the safety relay opens 50 ms after the button and refuses to restart by itself', () => {
    const d = dc24(), s = mk([...d.devs, dev('SR1', 'safety'), dev('ES1', 'estop'), dev('PB1', 'pb-blue')], [...d.wires, w('PS1:+', 'SR1:A1'), w('PS1:-', 'SR1:A2'), w('SR1:S11', 'ES1:1'), w('ES1:2', 'SR1:S12'), w('SR1:S21', 'ES1:3'), w('ES1:4', 'SR1:S22'), w('SR1:S33', 'PB1:3'), w('PB1:4', 'SR1:S34')]), on = () => s.models.get('SR1')!.state.on;
    s.run(1); expect(on()).toBe(false); s.apply({ op: 'act', dev: 'PB1', v: true }); s.run(0.2); expect(on()).toBe(false); s.apply({ op: 'act', dev: 'PB1', v: false }); s.run(0.1); expect(on()).toBe(true);
    s.apply({ op: 'act', dev: 'ES1', v: true }); s.run(0.03); expect(on()).toBe(true); s.run(0.04); expect(on()).toBe(false);
    s.apply({ op: 'act', dev: 'ES1', v: false }); s.run(0.5); expect(on()).toBe(false);
  });
  it('flags an overload dial that cannot reach the nameplate current', () => {
    const p = get('motor'); p.devs.find(d => d.id === 'OL1')!.props.fla = 6; expect(review(p, lengthFn(p)).findings.map(f => f.code)).toContain('OL-RANGE'); void getPart;
  });
});

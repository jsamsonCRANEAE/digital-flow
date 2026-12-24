import { describe, expect, it } from 'vitest';
import { Network, EARTH } from '../src/engine/network';
import { pt100, pt100Temp, tcEmf, tcTemp } from '../src/engine/sensors';
import { dc24, dev, logs, mk, proc, w } from './helpers';

const near = (a: number, b: number, rel = 0.01) => expect(Math.abs(a - b), `${a} vs ${b}`).toBeLessThanOrEqual(Math.abs(b) * rel + 1e-9);

describe('solver', () => {
  it('solves a random resistor mesh to Kirchhoff precision in both domains', () => {
    const net = new Network(), N = 60, nodes = Array.from({ length: N }, () => net.node());
    let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    const bs = nodes.map((a, i) => net.branch(a, i ? nodes[Math.floor(rnd() * i)] : EARTH).ohm(0.01 + rnd() * 100));
    for (let k = 0; k < 40; k++) bs.push(net.branch(nodes[Math.floor(rnd() * N)], nodes[Math.floor(rnd() * N)]).ohm(1 + rnd() * 1e4));
    bs[5].j = 2; bs[9].jr = 3; bs[9].ji = -1; bs.forEach((b, i) => { if (i % 3 === 0) b.yi = -b.yr * 0.7; });
    net.build(); net.solve();
    for (const n of nodes) {
      const sum = (f: (b: any) => number) => bs.reduce((q, b) => q + (b.a === n ? f(b) : 0) - (b.b === n ? f(b) : 0), 0);
      // Each node also leaks 1 nS to earth by design, so that current belongs in the balance.
      const g = 1e-9;
      expect(Math.abs(sum(b => b.i) + g * net.Vdc[n])).toBeLessThan(1e-9); expect(Math.abs(sum(b => b.ir) + g * net.Vr[n])).toBeLessThan(1e-9); expect(Math.abs(sum(b => b.ii) + g * net.Vi[n])).toBeLessThan(1e-9);
    }
  });
});

describe('sensor curves match published tables', () => {
  it('type K (NIST ITS-90)', () => { for (const [t, mv] of [[-100, -3.554], [0, 0], [100, 4.096], [500, 20.644], [1000, 41.276]]) expect(tcEmf('K', t)).toBeCloseTo(mv, 2); });
  it('type J (NIST ITS-90)', () => { for (const [t, mv] of [[100, 5.269], [500, 27.393]]) expect(tcEmf('J', t)).toBeCloseTo(mv, 2); });
  it('Pt100 (IEC 60751)', () => { for (const [t, r] of [[-100, 60.26], [0, 100], [100, 138.51], [400, 247.09]]) expect(pt100(t)).toBeCloseTo(r, 1); });
  it('inverts', () => { expect(tcTemp('K', tcEmf('K', 237))).toBeCloseTo(237, 3); expect(pt100Temp(pt100(-42))).toBeCloseTo(-42, 3); });
});

describe('power', () => {
  it('gives 120 V phase to neutral and 208 V phase to phase', () => {
    const s = mk([dev('PWR', 'mains')], []); s.run(0.02);
    near(s.volts('PWR:L1', 'PWR:N').ac, 208 / Math.sqrt(3)); near(s.volts('PWR:L1', 'PWR:L2').ac, 208);
  });
  it('draws V²/R into a heater and drops I·R in the wire', () => {
    const s = mk([dev('PWR', 'mains'), dev('H1', 'heater-500')], [w('PWR:L1', 'H1:1', 14, 30), w('PWR:N', 'H1:2', 14, 30)]); s.run(0.02);
    const rw = 2 * (0.0103 * 30 + 0.002), i = 120.09 / (28.8 + rw + 0.024);
    near([...s.wires.values()][0].b.irms, i, 0.005);
  });
  it('supply regulates, then folds into current limit', () => {
    const d = dc24(); const s = mk([...d.devs, dev('L1', 'load-24')], [...d.wires, w('PS1:+', 'L1:+'), w('PS1:-', 'L1:-')]); s.run(1);
    near(s.volts('L1:+', 'L1:-').dc, 24, 0.01); near((s.models.get('PS1') as any).iout, 0.5, 0.03);
    const o = mk([...d.devs, dev('L1', 'load-24', { wattsIn: 400 })], [...d.wires, w('PS1:+', 'L1:+'), w('PS1:-', 'L1:-')]); o.run(1);
    near((o.models.get('PS1') as any).iout, 5.5, 0.02); expect(o.volts('L1:+', 'L1:-').dc).toBeLessThan(10);
  });
  it('trips on a bolted fault within a few cycles and holds at rated current', () => {
    const short = mk([dev('PWR', 'mains'), dev('CB1', 'mcb-c10-1p')], [w('PWR:L1', 'CB1:1'), w('CB1:2', 'PWR:N')]); short.run(0.1);
    expect(short.models.get('CB1')!.state.tripped).toBe(true);
    const ok = mk([dev('PWR', 'mains'), dev('CB1', 'mcb-c5-1p'), dev('H1', 'heater-500')], [w('PWR:L1', 'CB1:1'), w('CB1:2', 'H1:1'), w('H1:2', 'PWR:N')]); ok.run(120);
    expect(ok.models.get('CB1')!.state.tripped).toBe(false);
  });
  it('burns an undersized wire when nothing protects it', () => {
    const s = mk([dev('PWR', 'mains')], [w('PWR:L1', 'PWR:N', 22, 2)]); s.run(1);
    expect(logs(s).join('\n')).toMatch(/burned open/);
  });
  it('flags a live, unearthed enclosure as a shock hazard', () => {
    const s = mk([dev('PWR', 'mains')], [w('PWR:L1', 'ENC:PE', 14, 1)]); s.run(0.05);
    expect(logs(s).join('\n')).toMatch(/Shock hazard/);
  });
});

describe('solid state relays', () => {
  const ac = (props: any, load: any, loadId = 'H1') => {
    const d = dc24();
    return mk([...d.devs, dev('S1', 'ssr-d2425', props), load, dev('SW', 'sel-2')], [...d.wires, w('PS1:+', 'SW:3'), w('SW:4', 'S1:A1'), w('S1:A2', 'PS1:-'), w('PWR:L2', 'S1:L1', 10), w('S1:T1', `${loadId}:1`, 10), w(`${loadId}:2`, 'PWR:N', 10)]);
  };
  it('switches a heater, drops its on-state voltage, and dissipates Vt·I', () => {
    const s = ac({}, dev('H1', 'heater-500')); s.run(0.8);
    expect(s.models.get('H1')!.state.on).toBe(false);
    s.apply({ op: 'act', dev: 'SW', v: true }); s.run(0.3);
    const v = s.volts('S1:L1', 'S1:T1').ac; expect(v).toBeGreaterThan(0.7); expect(v).toBeLessThan(1.1);
    near(s.models.get('S1')!.watts, v * 4.12, 0.05);
    s.apply({ op: 'act', dev: 'SW', v: false }); s.run(0.05); expect(s.models.get('H1')!.state.on).toBe(false);
  });
  it('leaks enough to leave most of the line voltage on a high-impedance load', () => {
    const s = ac({}, dev('H1', 'heater-500', { wattsIn: 1 })); s.run(0.8);
    expect(s.volts('H1:1', 'H1:2').ac).toBeGreaterThan(50);
  });
  it('overheats and fails shorted with no heatsink at high current', () => {
    const s = ac({ heatsink: 12 }, dev('H1', 'heater-500', { wattsIn: 2400 })); s.thermalSpeed = 50; s.run(0.8);
    s.apply({ op: 'act', dev: 'SW', v: true }); s.run(20);
    expect(s.models.get('S1')!.dead).toBe('shorted');
    s.apply({ op: 'act', dev: 'SW', v: false }); s.run(0.5); expect(s.models.get('H1')!.state.on).toBe(true);
  });
  it('an AC SSR latches on when used to switch DC', () => {
    const d = dc24(); const s = mk([...d.devs, dev('S1', 'ssr-d2425'), dev('L1', 'load-24', { wattsIn: 48 }), dev('SW', 'sel-2')], [...d.wires, w('PS1:+', 'SW:3'), w('SW:4', 'S1:A1'), w('S1:A2', 'PS1:-'), w('PS1:+', 'S1:L1'), w('S1:T1', 'L1:+'), w('L1:-', 'PS1:-')]);
    s.run(0.8); s.apply({ op: 'act', dev: 'SW', v: true }); s.run(0.2); expect(s.models.get('L1')!.state.on).toBe(true);
    s.apply({ op: 'act', dev: 'SW', v: false }); s.run(0.5); expect(s.models.get('L1')!.state.on).toBe(true);
    expect(logs(s).join('\n')).toMatch(/latches on DC/);
  });
});

describe('coils', () => {
  const rig = (diode: boolean, props = {}) => {
    const d = dc24();
    return mk([...d.devs, dev('S1', 'ssr-slim', props), dev('Y1', 'valve-nc'), dev('SW', 'sel-2'), dev('D1', 'diode-tb')],
      [...d.wires, w('PS1:+', 'SW:3'), w('SW:4', 'S1:A1'), w('S1:A2', 'PS1:-'), w('PS1:+', 'S1:+'), w('S1:-', 'Y1:1'), w('Y1:2', 'PS1:-'), ...(diode ? [w('D1:K', 'Y1:1'), w('D1:A', 'Y1:2')] : [])]);
  };
  const cycle = (s: any) => { s.run(0.8); s.apply({ op: 'act', dev: 'SW', v: true }); s.run(0.3); s.apply({ op: 'act', dev: 'SW', v: false }); };
  it('kicks the driver with ½LI² when there is no flyback diode, and not when there is', () => {
    const a = rig(false); cycle(a); a.run(0.1); expect(logs(a).join('\n')).toMatch(/kick/);
    const b = rig(true); cycle(b); b.run(0.1); expect(logs(b).join('\n')).not.toMatch(/kick/);
  });
  it('release times match the L/R closed form, with and without a flyback diode', () => {
    const rel = (d: boolean) => { const s = rig(d); cycle(s); const t = s.t; while (s.models.get('Y1')!.state.on && s.t < t + 1) s.step(); return s.t - t; };
    // i(t) from 1 to 0.12 of nominal against a reverse voltage vr: t = tau ln((1 + vr/V) / (0.12 + vr/V))
    const tau = 0.025, t = (vr: number) => tau * Math.log((1 + vr / 24) / (0.12 + vr / 24));
    expect(Math.abs(rel(true) - t(0.8))).toBeLessThan(0.004);
    expect(Math.abs(rel(false) - t(48 * 1.15 - 24))).toBeLessThan(0.004);
  });
  it('burns a 24 V coil on 120 VAC', () => {
    const s = mk([dev('PWR', 'mains'), dev('K1', 'relay-ice')], [w('PWR:L1', 'K1:A1'), w('PWR:N', 'K1:A2')]); s.run(0.2);
    expect(logs(s).join('\n')).toMatch(/being fed AC/); // reactance limits it to about 2.5x rated power, so it cooks rather than pops
    s.run(30);
    expect(s.models.get('K1')!.dead).toBe('coil burnt');
  });
});

describe('motor', () => {
  const rig = () => mk([dev('PWR', 'mains'), dev('CB1', 'mcb-c15-3p'), dev('OL1', 'overload', { fla: 3.6 }), dev('M1', 'motor-1hp')],
    [w('PWR:L1', 'CB1:1'), w('PWR:L2', 'CB1:3'), w('PWR:L3', 'CB1:5'), w('CB1:2', 'OL1:1'), w('CB1:4', 'OL1:3'), w('CB1:6', 'OL1:5'), w('OL1:2', 'M1:T1'), w('OL1:4', 'M1:T2'), w('OL1:6', 'M1:T3')]);
  it('starts at locked-rotor current and settles near nameplate', () => {
    const s = rig(); s.run(0.01); const i0 = s.models.get('M1')!.state.amps as number; expect(i0).toBeGreaterThan(24); expect(i0).toBeLessThan(30); // 28 A worked out from the maker's 31 A at 230 V
   
    s.run(3); const m = s.models.get('M1')!.state; expect(m.rpm).toBeGreaterThan(1650); expect(m.rpm).toBeLessThan(1800); expect(m.amps).toBeGreaterThan(2); expect(m.amps).toBeLessThan(4);
    expect(s.models.get('OL1')!.state.tripped).toBe(false);
  });
  it('runs backwards when two phases are swapped', () => {
    const s = mk([dev('PWR', 'mains'), dev('M1', 'motor-1hp')], [w('PWR:L2', 'M1:T1'), w('PWR:L1', 'M1:T2'), w('PWR:L3', 'M1:T3')]); s.run(2);
    expect(s.models.get('M1')!.state.rpm).toBeLessThan(-1600);
  });
  it('draws more current on phase loss and the overload trips', () => {
    const s = rig(); s.run(3); const i = s.models.get('M1')!.state.amps as number;
    s.apply({ op: 'fault', target: 'PWR', mode: 'lossL3' }); s.run(1); expect(s.models.get('M1')!.state.amps).toBeGreaterThan(i * 1.4);
    s.run(120); expect(s.models.get('OL1')!.state.tripped).toBe(true);
  });
});

describe('controllers and I/O', () => {
  const crio = () => { const d = dc24(); return { devs: [...d.devs, dev('NI1', 'crio-9056')], wires: [...d.wires, w('PS1:+', 'NI1:V+'), w('PS1:-', 'NI1:V-')] }; };
  const mod = (id: string, part: string, slot: number, props = {}) => dev(id, part, props, { parent: 'NI1', slot });
  it('reads a thermocouple through the 9211 with cold-junction compensation', () => {
    const d = crio(), P = [proc('P', 'thermal', { c: 1e6, ua: 0, v0: 180 })];
    const s = mk([...d.devs, mod('M1', 'ni-9211', 1), dev('TC', 'tc-k', { proc: 'P' })], [...d.wires, w('TC:+', 'M1:TC0+', 20), w('TC:-', 'M1:TC0-', 20)], { procs: P }); s.run(3);
    expect(s.controllers[0].tags.get('Mod1/TC0')!).toBeCloseTo(180, 0);
    const r = mk([...d.devs, mod('M1', 'ni-9211', 1), dev('TC', 'tc-k', { proc: 'P' })], [...d.wires, w('TC:-', 'M1:TC0+', 20), w('TC:+', 'M1:TC0-', 20)], { procs: P }); r.run(3);
    expect(r.controllers[0].tags.get('Mod1/TC0')!).toBeLessThan(-100);
    s.setFault('TC', 'open'); s.run(0.45); // one conversion of all its channels takes 420 ms
     expect(s.controllers[0].tags.get('Mod1/TC0')!).toBeNaN();
  });
  it('reads 12 mA from a loop transmitter at mid-scale', () => {
    const d = crio();
    const s = mk([...d.devs, mod('M1', 'ni-9203', 1), dev('PT', 'xmtr-p', { proc: 'P' })], [...d.wires, w('PS1:+', 'PT:+', 20), w('PT:-', 'M1:AI0', 20), w('M1:COM', 'PS1:-', 20)], { procs: [proc('P', 'pressure', { v0: 50, kf: 0, kv: 0, supply: 100 })] }); s.run(3);
    expect(s.controllers[0].tags.get('Mod1/AI0')!).toBeCloseTo(12, 1);
  });
  it('a sinking input sees PNP sensors but not NPN', () => {
    const d = crio(), go = (o: string) => { const s = mk([...d.devs, mod('M1', 'ni-9421', 1), dev('B1', 'prox-' + o)], [...d.wires, w('PS1:+', 'B1:BN'), w('PS1:-', 'B1:BU'), w('B1:BK', 'M1:DI0'), w('M1:COM', 'PS1:-')]); s.apply({ op: 'act', dev: 'B1', v: true }); s.run(3); return s.controllers[0].tags.get('Mod1/DI0'); };
    expect(go('pnp')).toBe(1); expect(go('npn')).toBe(0);
  });
  it('a 9472 drives an SSR input and needs Vsup to do it', () => {
    const d = crio(), go = (sup: boolean) => { const s = mk([...d.devs, mod('M1', 'ni-9472', 1), dev('S1', 'ssr-d2425')], [...d.wires, ...(sup ? [w('PS1:+', 'M1:Vsup')] : []), w('M1:COM', 'PS1:-'), w('M1:DO0', 'S1:A1'), w('S1:A2', 'PS1:-')]); s.run(2.5); s.apply({ op: 'force', dev: 'NI1', tag: 'Mod1/DO0', v: 1 }); s.run(0.2); return s.models.get('S1')!.state.led; };
    expect(go(true)).toBe(true); expect(go(false)).toBe(false);
  });
  it('a CLICK runs ladder: seal-in start/stop with a sinking output pulling in a relay', () => {
    const d = dc24();
    const s = mk([...d.devs, dev('PLC1', 'c0-11dd1e-d'), dev('K1', 'relay-ice'), dev('PB1', 'pb-green'), dev('PB2', 'pb-red')],
      [...d.wires, w('PS1:+', 'PLC1:V+', 16), w('PS1:-', 'PLC1:V-', 16), w('PLC1:C1', 'PS1:-', 16), w('PS1:+', 'PB1:3'), w('PB1:4', 'PLC1:X1', 16), w('PS1:+', 'PB2:1'), w('PB2:2', 'PLC1:X2', 16), w('PLC1:C3', 'PS1:-', 16), w('PLC1:V', 'PS1:+', 16), w('PS1:+', 'K1:A1'), w('K1:A2', 'PLC1:Y1', 16)],
      { ladder: { PLC1: [{ in: { k: 'ser', c: [{ k: 'par', c: [{ k: 'no', t: 'X001' }, { k: 'no', t: 'Y001' }] }, { k: 'no', t: 'X002' }] }, out: [{ k: 'out', t: 'Y001' }] }] } });
    s.run(3); expect(s.models.get('K1')!.state.on).toBe(false);
    s.apply({ op: 'act', dev: 'PB1', v: true }); s.run(0.2); s.apply({ op: 'act', dev: 'PB1', v: false }); s.run(0.2); expect(s.models.get('K1')!.state.on).toBe(true);
    s.apply({ op: 'act', dev: 'PB2', v: true }); s.run(0.2); expect(s.models.get('K1')!.state.on).toBe(false);
  });
  it('measures continuity like an ohmmeter with the power off', () => {
    const d = dc24(); const s = mk(d.devs, d.wires); s.mains.on = false; s.run(1);
    expect(s.ohms('PWR:L1', 'PS1:L')).toBeLessThan(0.2); expect(s.ohms('PWR:L1', 'PWR:N')).toBeGreaterThan(1e4);
  });
});

it('runs a small panel far faster than real time', () => {
  const d = dc24(); const s = mk(d.devs, d.wires); const t = performance.now(); s.run(10); expect(performance.now() - t).toBeLessThan(5000);
});

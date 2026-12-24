import type { Dev, Project, Step, Wire } from '../types';
import { getPart } from '../catalog';
import { design } from '../design';
import { blankNeed, type Item } from '../design/need';
import { bench as onBench, chooseBox } from '../design/place';

/** A panel to build by hand. `target` is the drawing: a finished design that passes its own checks. */
export interface Job { id: string; name: string; blurb: string; target: Project }

const dev = (id: string, part: string, desc: string, props: Record<string, any> = {}): Dev => { const m = getPart(part).mount; return { id, part, zone: m === 'field' ? 'field' : m === 'door' ? 'door' : 'panel', x: 0, y: 0, desc, props }; };

/** The first panel: one PLC, two buttons, a lamp, a sensor and a stack light. Nothing in it can move, heat or let go, so it needs no emergency stop. Small enough to build in one sitting, with every kind of joint in it. */
export function firstPanel(): Project {
  const devs: Dev[] = [
    dev('PWR', 'mains', 'Incoming 120 V'), dev('CB1', 'mcb-c5-1p', '24 V supply'), dev('PS1', 'psa-24-75', '24 VDC supply'), dev('F1', 'fuse-glass-1', 'Controller and inputs'), dev('F2', 'fuse-glass-1', 'Lamp, relay and station light'),
    dev('CR1', 'relay-slim', 'Station light relay'), dev('PLC1', 'c0-11dd1e-d', 'Controller'),
    dev('TB1', 'tb-6', '+24 V', { jumpers: [[1, 2, 3], [5, 6]] }), dev('TB2', 'tb-5', '0 V', { jumpers: [[1, 2, 3, 4, 5]] }), dev('TB3', 'tb-3', 'Field signals'), dev('GB1', 'gnd-5', 'Ground bar'),
    dev('PB1', 'pb-green', 'Start'), dev('PB2', 'pb-red', 'Stop'), dev('PL1', 'pilot-green', 'Running'), dev('B1', 'prox-pnp', 'Part sensor'), dev('LT1', 'stack-3', 'Station light'),
  ];
  let n = 100; const wires: Wire[] = [], w = (spec: string, ...runs: string[]) => { const [g, color] = spec.split(' '); for (const r of runs) { const t = r.split('>').map(x => x.trim()); for (let i = 1; i < t.length; i++) wires.push({ id: `W${n++}`, a: t[i - 1], b: t[i], awg: +g, color }); } };
  w('14 GN/YE', 'PWR:G > GB1:1', 'GB1:2 > PS1:PE'); w('14 BK', 'PWR:L1 > CB1:1', 'CB1:2 > PS1:L'); w('14 WH', 'PWR:N > PS1:N');
  w('16 BU', 'PS1:+ > F1:1', 'PS1:+ > F2:1', 'F1:2 > TB1:1A', 'F2:2 > TB1:5A'); w('16 WH/BU', 'PS1:- > TB2:1A'); w('14 GN/YE', 'GB1:3 > TB2:5A', 'GB1:4 > TB3:3A'); w('16 GN/YE', 'TB3:3B > PLC1:PE');
  w('18 BU', 'TB1:1B > PLC1:V+', 'TB1:2B > PLC1:V'); w('18 WH/BU', 'TB2:1B > PLC1:V-', 'TB2:2A > PLC1:C1', 'TB2:2B > PLC1:C3');
  w('18 BU', 'TB1:2A > PB1:3', 'PB1:4 > PLC1:X1', 'TB1:3A > PB2:1', 'PB2:2 > PLC1:X2', 'TB1:5B > PL1:X1', 'PL1:X2 > PLC1:Y1', 'TB1:6A > CR1:A1', 'CR1:A2 > PLC1:Y2', 'TB1:6B > CR1:11', 'CR1:14 > TB3:2A');
  w('18 BU', 'TB1:3B > B1:BN', 'B1:BK > TB3:1B', 'TB3:1A > PLC1:X3', 'TB3:2B > LT1:Y'); w('18 WH/BU', 'B1:BU > TB2:3B', 'LT1:C > TB2:4B');
  const box = chooseBox(devs, 14, 30, 20, 55, 'PLC1'); if (!('best' in box)) throw new Error('No box holds the first panel');
  const spots = onBench(devs); for (const d of devs) Object.assign(d, box.placed.pos.get(d.id) ?? spots.get(d.id) ?? {});
  const no = (t: string) => ({ k: 'no' as const, t }), out = (t: string) => [{ k: 'out' as const, t }];
  const boot: Step[] = [{ op: 'until', e: 'on("PLC1")', s: 5, note: 'The PLC is running' }, { op: 'wait', s: 0.2 }];
  const start: Step[] = [...boot, { op: 'act', dev: 'PB1', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB1', v: false }, { op: 'until', e: 'on("PL1")', s: 1, note: 'The green lamp comes on and stays on' }];
  return {
    v: 1, name: 'First PLC panel', desc: 'Start and Stop buttons, a running lamp, a part sensor and a stack light on one small PLC. The amber light shows while a part is in place, but only when the station is running.',
    enclosure: { part: box.use, rails: box.placed.rails.map(r => +r.toFixed(1)), ducts: box.placed.ducts.map(r => +r.toFixed(1)) }, supply: { vll: 208, hz: 60, isc: 5000, phases: 1 }, ambient: 30, devs, wires, procs: [], diagrams: {},
    ladder: { PLC1: [
      { note: 'Running. Stop is wired normally closed, so a broken wire stops the station.', in: { k: 'ser', c: [{ k: 'par', c: [no('X001'), no('C1')] }, no('X002')] }, out: out('C1') },
      { note: 'Running lamp', in: { k: 'ser', c: [no('C1')] }, out: out('Y001') },
      { note: 'Amber while a part is in place. The PLC output sinks current and the light needs it sourced, so a small relay stands between them.', in: { k: 'ser', c: [no('C1'), no('X003')] }, out: out('Y002') },
    ] },
    run: [...start, { op: 'act', dev: 'B1', v: true }, { op: 'until', e: 'state("LT1","amber")', s: 1, note: 'The amber light comes on with a part in place' }],
    tests: [
      { id: 'b1', name: 'Power-up leaves everything off', steps: [...boot, { op: 'check', e: 'V("PS1:+","PS1:-") > 23', note: 'The 24 V supply is up' }, { op: 'check', e: '!on("PL1") && !state("LT1","amber")', note: 'Both lights are off' }] },
      { id: 'b2', name: 'Start holds in, Stop drops it out', steps: [...start, { op: 'act', dev: 'PB2', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB2', v: false }, { op: 'wait', s: 0.2 }, { op: 'check', e: '!on("PL1")', note: 'Still off after Stop is let go' }] },
      { id: 'b3', name: 'Amber follows the sensor while running', steps: [...boot, { op: 'act', dev: 'B1', v: true }, { op: 'wait', s: 0.3 }, { op: 'check', e: '!state("LT1","amber")', note: 'No amber before Start' }, { op: 'act', dev: 'PB1', v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev: 'PB1', v: false }, { op: 'until', e: 'state("LT1","amber")', s: 1, note: 'Amber with a part in place' }, { op: 'act', dev: 'B1', v: false }, { op: 'until', e: '!state("LT1","amber")', s: 1, note: 'Amber goes out when the part leaves' }] },
      { id: 'b4', name: 'A broken Stop wire stops the station', why: 'This is the reason Stop is wired normally closed.', steps: [...start, { op: 'fault', target: 'PB2', mode: 'open' }, { op: 'wait', s: 0.3 }, { op: 'check', e: '!on("PL1")', note: 'The station has stopped' }] },
    ],
  };
}
const it = (o: object) => o as Item;
/** The same kind of station with a real emergency stop: a safety relay, a switched output supply and a main disconnect. */
function stopPanel(): Project {
  const r = design(blankNeed({ name: 'Clamp station with a safety relay', supply: '120', items: [it({ k: 'prox', id: 9001, name: 'Part sensor', out: 'pnp', qty: 1 }), it({ k: 'valve', id: 9002, name: 'Clamp valve', watts: 10, rest: 'nc', qty: 1 })] }));
  if (!r.ok) throw new Error(r.problems.join(' ')); return r.design.project;
}
/** Anything already designed can be built by hand, as long as it has parts, wires and a box. */
export const buildable = (p: Project) => p.devs.some(d => d.zone === 'panel') && p.wires.length > 0;
export function jobs(open?: Project): Job[] {
  const a = firstPanel(), b = stopPanel(), out: Job[] = [
    { id: 'first', name: a.name, blurb: `Start here. ${a.devs.length - 1} parts, ${a.wires.length} wires.`, target: a },
    { id: 'stop', name: b.name, blurb: `Adds an emergency stop, a safety relay and a main switch. ${b.devs.length - 1} parts, ${b.wires.length} wires.`, target: b },
  ];
  if (open && buildable(open)) out.push({ id: 'open', name: open.name, blurb: `The design open in Panel. ${open.devs.length} parts, ${open.wires.length} wires.`, target: structuredClone(open) });
  return out;
}

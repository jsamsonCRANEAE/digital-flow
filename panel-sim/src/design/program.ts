import type { Diagram, GNode, GWire, LNode, Project, Rung, Safety, Step, TestDef } from '../types';
import type { Engineered } from './engineer';
import type { Item, Need } from './need';

/** A working starter program: start and stop, fault latches, staggered starts, heat control. The sequence is yours to add. */
export interface Program { ladder: Project['ladder']; diagrams: Project['diagrams']; tags: TagUse; map: { tag: string; what: string }[] }
/** Where the tests find things in either controller. */
export interface TagUse { run: string; fault: string; temp: Record<string, string>; value: Record<string, string>; ask: Record<string, string> }

const no = (t: string): LNode => ({ k: 'no', t }), nc = (t: string): LNode => ({ k: 'nc', t }), cmp = (e: string): LNode => ({ k: 'cmp', e }), ser = (...c: LNode[]): LNode => ({ k: 'ser', c }), par = (...c: LNode[]): LNode => ({ k: 'par', c });
const sig = (x: number) => +x.toPrecision(3);
/** Lambda tuning for the simulated zone: it climbs dT in 40 s at full power, and an 8 s closed loop is wanted. */
const gains = (dT: number) => ({ kp: sig((100 * 40) / (8 * dT)), ki: sig((100 * 40) / (8 * dT) / 32), kd: 0 });
/**
 * Readings outside this band mean a broken sensor. CLICK's thermocouple module reads zero, not high, when a wire breaks,
 * so a heater whose program only looked for a high reading would go to full power and stay there.
 */
const band = (i: Item, ambient: number): [number, number] => (i.k === 'heater' ? [Math.max(2, Math.min(10, ambient - 15)), Math.max(i.limit * 1.5, i.limit + 100)] : [-50, 800]);

export function program(n: Need, E: Engineered): Program { return E.io.kind === 'click' ? click(n, E) : crio(n, E); }

function click(n: Need, E: Engineered): Program {
  const { units: U, io } = E, tag = (k: string) => io.at.get(k)!.tag, R: Rung[] = [], map: Program['map'] = [], faults: string[] = [];
  const tags: TagUse = { run: 'C1', fault: 'C2', temp: {}, value: {}, ask: {} };
  const say = (t: string, what: string) => { map.push({ tag: t, what }); return t; };
  const rung = (note: string, i: LNode, ...out: Rung['out']) => R.push({ note, in: i, out });
  say('C1', 'Running'); say('C2', 'Any fault is latched');
  let f = 10; const fault = (note: string, i: LNode, ms: number) => { f++; const c = say(`C${f}`, note), T = `T${f}`; rung(`Fault: ${note}`, i, { k: 'ton', t: T, ms }); rung('Latch it', ser(no(T)), { k: 'set', t: c }); rung('Hold Stop to clear it once the cause is gone', ser(nc(tag('stop')), nc(T)), { k: 'rst', t: c }); faults.push(c); };

  rung('Run, sealed in. Stop is wired normally closed, so a broken wire stops the machine.', ser(par(no(tag('start')), no('C1')), no(tag('stop')), ...(E.safe ? [no(tag('safe'))] : []), nc('C2')), { k: 'out', t: 'C1' });
  if (U.heaters.length) rung('Load the starting setpoints once after power-up', ser(nc('C9')), ...U.heaters.map(h => ({ k: 'math' as const, t: `DF${20 + h.n}`, e: `${h.i.sp}` })), { k: 'set', t: 'C9' });
  for (const h of U.heaters) {
    const ai = tag(h.sensor), pv = say(`DF${30 + h.n}`, `${h.i.name}, °C`), sp = say(`DF${20 + h.n}`, `${h.i.name} setpoint, °C`), cv = say(`DF${10 + h.n}`, `${h.i.name} output, %`), ok = `C${50 + h.n}`, T = `T${60 + h.n}`, dT = h.i.sp - n.ambient, [lo, hi] = band(h.i, n.ambient);
    tags.temp[h.dev] = pv;
    rung(`${h.i.name}: is the reading believable?`, ser(cmp(`${ai} > ${lo} && ${ai} < ${hi}`)), { k: 'out', t: ok }, { k: 'math', t: pv, e: ai });
    fault(`${h.i.name} sensor is broken`, ser(nc(ok)), 500);
    fault(`${h.i.name} contactor is open: high limit ${h.ts} tripped, or its coil failed`, ser(...(E.safe ? [no(tag('safe'))] : []), nc(tag(`fb:${h.dev}`))), 1000);
    rung(`${h.i.name}: PID. Gains suit the simulated process; tune them on the real one.`, ser(no('C1'), no(ok)), { k: 'pid', t: cv, pv: ai, sp, ...gains(dT) });
    rung('One-second window that restarts itself', ser(nc(T)), { k: 'ton', t: T, ms: 1000 });
    rung('On for that share of each second', ser(no('C1'), no(ok), cmp(`${cv} * 10 > TD${60 + h.n}`)), { k: 'out', t: tag(`ssr:${h.dev}`) });
  }
  U.motors.forEach((m, j) => {
    const cmd = say(`C${30 + m.n}`, `${m.i.name} is told to run`), T = `T${30 + m.n}`;
    if (j) { rung(`${m.i.name}: wait ${j} s so the motors do not all start at once`, ser(no('C1')), { k: 'ton', t: T, ms: j * 1000 }); rung(`${m.i.name}: run command`, ser(no('C1'), no(T)), { k: 'out', t: cmd }, { k: 'out', t: tag(`run:${m.dev}`) }); } else rung(`${m.i.name}: run command`, ser(no('C1')), { k: 'out', t: cmd }, { k: 'out', t: tag(`run:${m.dev}`) });
    fault(`${m.i.name} did not start or dropped out: overload ${m.ol}, coil or wiring`, ser(no(cmd), nc(tag(`fb:${m.dev}`))), 500);
  });
  U.valves.forEach((v, j) => { const ask = (tags.ask[v.id] = say(`C${101 + j}`, `Ask for ${v.name} (${v.id})`)); rung(`${v.name}: your sequence turns ${ask} on and off`, ser(no('C1'), no(ask)), { k: 'out', t: tag(io.at.has(v.id) ? v.id : `slim:${v.id}`) }); });
  U.xmtrs.forEach((x, j) => {
    const i = x.i as Extract<Item, { k: 'xmtr' }>, ai = tag(x.id), v = (tags.value[x.id] = say(`DF${50 + j}`, `${x.name}, ${i.unit}`));
    rung(`${x.name}: 4 to 20 mA to ${i.unit}`, ser(no('SC1')), { k: 'math', t: v, e: `scale(${ai}, 4, 20, ${i.lo}, ${i.hi})` }); fault(`${x.name} loop is broken or shorted`, ser(cmp(`${ai} < 3.6 || ${ai} > 21`)), 500);
  });
  U.temps.forEach((x, j) => { const ai = tag(x.id), v = (tags.value[x.id] = say(`DF${70 + j}`, `${x.name}, °C`)), ok = `C${71 + j}`, [lo, hi] = band(x.i, n.ambient), zero = x.i.k === 'temp' && x.i.sensor === 'tc'; rung(`${x.name}: is the reading believable?${zero ? ' This module reads exactly 0 when a wire breaks. If this point can really sit at 0 °C, use the module\'s burn-out flag instead.' : ''}`, ser(cmp(`${ai} > ${lo} && ${ai} < ${hi}${zero ? ` && ${ai} != 0` : ''}`)), { k: 'out', t: ok }, { k: 'math', t: v, e: ai }); fault(`${x.name} sensor is broken`, ser(nc(ok)), 500); });
  [...U.prox, ...U.switches].forEach((x, j) => { const c = say(`C${201 + j}`, `${x.name} (${x.id}) is made`); tags.value[x.id] = c; rung(`${x.name}`, ser(no(tag(x.id))), { k: 'out', t: c }); });
  rung('Any fault', faults.length ? par(...faults.map(no)) : ser(nc('SC1')), { k: 'out', t: 'C2' });
  rung('Running light', ser(no('C1')), { k: 'out', t: tag('run') }); rung('Fault light', ser(no('C2')), { k: 'out', t: tag('fault') });
  return { ladder: { [io.id]: R }, diagrams: {}, tags, map };
}

/** Lays out a dataflow diagram as it is built: each node goes one column right of its latest input. */
class Graph {
  nodes: GNode[] = []; wires: GWire[] = []; private col = new Map<string, number>(); private rows: number[] = []; private n = 0;
  add(t: string, p: Record<string, any>, ...ins: string[]): string {
    const id = `${t}${++this.n}`, c = ins.length ? Math.max(...ins.map(i => this.col.get(i)!)) + 1 : 0, y = this.rows[c] ?? 0; this.col.set(id, c); this.rows[c] = y + 1;
    this.nodes.push({ id, t, x: 20 + c * 180, y: 20 + y * 84, p }); ins.forEach((i, k) => this.wires.push({ from: [i, 0], to: [id, k] })); return id;
  }
  all(t: 'and' | 'or', ids: string[]) { return ids.reduce((a, b) => this.add(t, {}, a, b)); }
  make(name: string, target: Diagram['target'], ms: number): Diagram { return { name, target, ms, nodes: this.nodes, wires: this.wires }; }
}

function crio(n: Need, E: Engineered): Program {
  const { units: U, io } = E, tag = (k: string) => io.at.get(k)!.tag, map: Program['map'] = [], out: Diagram[] = [];
  const tags: TagUse = { run: 'Running', fault: 'Fault', temp: {}, value: {}, ask: {} }, say = (t: string, what: string) => { map.push({ tag: t, what }); return t; };
  const label = (id: string, name: string) => `${id} ${name}`;
  say('Running', 'The machine is running'); say('Fault', 'Any fault is latched');

  const g = new Graph(), start = g.add('in', { tag: tag('start') }), stop = g.add('in', { tag: tag('stop') }), held = g.add('not', {}, stop), safe = E.safe ? g.add('in', { tag: tag('safe') }) : '', faults: string[] = [], was = g.add('in', { tag: 'Running' });
  const fault = (name: string, what: string, bad: string, ms: number) => { const late = g.add('ton', { ms }, bad), fine = g.add('not', {}, late), clear = g.add('and', {}, held, fine), q = g.add('latch', {}, late, clear); g.add('led', { name: say(name, what) }, q); faults.push(q); };
  for (const h of U.heaters) {
    const pvN = (tags.temp[h.dev] = say(`Zone ${h.n} °C`, h.i.name)), okN = `Zone ${h.n} sensor OK`, dT = h.i.sp - n.ambient, [lo, hi] = band(h.i, n.ambient);
    const z = new Graph(), ai = z.add('in', { tag: tag(h.sensor) }), y = z.add('lpf', { tau: 0.3 }, ai), ok = z.add('rng', { lo, hi }, ai), run = z.add('in', { tag: 'Running' }), en = z.add('and', {}, run, ok), sp = z.add('ctl', { name: say(`Zone ${h.n} setpoint °C`, `${h.i.name} setpoint`), def: h.i.sp, min: 0, max: h.i.limit });
    const pid = z.add('pid', { ...gains(dT) }, en, sp, y); z.add('ind', { name: say(`Zone ${h.n} CV %`, `${h.i.name} output`), unit: '%' }, pid); z.add('ind', { name: pvN, unit: '°C' }, y); z.add('led', { name: okN }, ok);
    out.push(z.make(`Zone ${h.n} heat`, 'RT', 100));
    const p = new Graph(), cv = p.add('in', { tag: `Zone ${h.n} CV %` }), tp = p.add('tpo', { ms: 1000 }, cv); p.add('out', { tag: tag(`ssr:${h.dev}`) }, tp); out.push(p.make(`Zone ${h.n} SSR firing`, 'FPGA', n.fast ? 2 : 10));
    fault(`Zone ${h.n} sensor fault`, `${h.i.name}: thermocouple or RTD is broken`, g.add('not', {}, g.add('in', { tag: okN })), 500);
    const fb = g.add('not', {}, g.add('in', { tag: tag(`fb:${h.dev}`) })); fault(`Zone ${h.n} contactor open`, `${h.i.name}: high limit ${h.ts} tripped, or the coil failed`, E.safe ? g.add('and', {}, safe, fb) : fb, 1000);
  }
  U.motors.forEach((m, j) => { const cmd = j ? g.add('ton', { ms: j * 1000 }, was) : was; g.add('out', { tag: tag(`run:${m.dev}`) }, cmd); fault(`${m.dev} fault`, `${m.i.name} did not start or dropped out: overload ${m.ol}, coil or wiring`, g.add('and', {}, cmd, g.add('not', {}, g.add('in', { tag: tag(`fb:${m.dev}`) }))), 500); });
  U.xmtrs.forEach(x => { const i = x.i as Extract<Item, { k: 'xmtr' }>, ai = g.add('in', { tag: tag(x.id) }), nm = (tags.value[x.id] = say(label(x.id, i.unit), x.name)); g.add('ind', { name: nm, unit: i.unit }, g.add('scale', { x0: 4, x1: 20, y0: i.lo, y1: i.hi }, ai)); fault(`${x.id} fault`, `${x.name} loop is broken or shorted`, g.add('not', {}, g.add('rng', { lo: 3.6, hi: 21 }, ai)), 500); });
  U.temps.forEach(x => { const ai = g.add('in', { tag: tag(x.id) }), nm = (tags.value[x.id] = say(label(x.id, '°C'), x.name)), [lo, hi] = band(x.i, n.ambient); g.add('ind', { name: nm, unit: '°C' }, ai); fault(`${x.id} fault`, `${x.name} sensor is broken`, g.add('not', {}, g.add('rng', { lo, hi }, ai)), 500); });
  const any = faults.length ? g.all('or', faults) : g.add('num', { v: 0 }), healthy = g.all('and', [stop, g.add('not', {}, any), ...(safe ? [safe] : [])]);
  const run = g.add('and', {}, g.add('or', {}, start, was), healthy); g.add('led', { name: 'Running' }, run); g.add('led', { name: 'Fault' }, any); g.add('out', { tag: tag('run') }, run); g.add('out', { tag: tag('fault') }, any);
  out.unshift(g.make('Start, stop and faults', 'RT', 20));
  if (U.valves.length + U.prox.length + U.switches.length) {
    const v = new Graph(), r = U.valves.length ? v.add('in', { tag: 'Running' }) : '';
    for (const x of U.valves) { const nm = (tags.ask[x.id] = say(label(x.id, 'open'), `Ask for ${x.name}`)); v.add('out', { tag: tag(io.at.has(x.id) ? x.id : `slim:${x.id}`) }, v.add('and', {}, r, v.add('btn', { name: nm, def: 0 }))); }
    for (const x of [...U.prox, ...U.switches]) { const nm = (tags.value[x.id] = say(label(x.id, 'made'), x.name)); v.add('led', { name: nm }, v.add('in', { tag: tag(x.id) })); }
    out.push(v.make('Valves and sensors', 'FPGA', n.fast ? 2 : 10));
  }
  return { ladder: {}, diagrams: { [io.id]: out }, tags, map };
}

/** Dry-run tests that match the brief, so the design is checked before anything is bought. */
export function tests(E: Engineered, T: TagUse): { tests: TestDef[]; safety?: Safety } {
  const { units: U, io } = E, id = io.id, out: TestDef[] = [], test = (name: string, why: string, steps: Step[]) => out.push({ id: `d${out.length + 1}`, name, why, steps });
  const press = (dev: string): Step[] => [{ op: 'act', dev, v: true }, { op: 'wait', s: 0.2 }, { op: 'act', dev, v: false }];
  const boot: Step[] = [{ op: 'until', e: `on("${id}")`, s: 5, note: 'Controller has started' }, { op: 'wait', s: 0.3 }], reset: Step[] = E.safe ? [...press('PB3'), { op: 'until', e: 'on("SR1")', s: 1, note: 'Safety relay resets' }, { op: 'wait', s: 0.2 }] : [];
  const go: Step[] = [...boot, ...reset, ...press('PB1'), { op: 'until', e: `tag("${id}","${T.run}") == 1`, s: 1, note: 'Start button is accepted' }];
  const ask: Step[] = U.valves.map(v => ({ op: 'tag', dev: id, tag: T.ask[v.id], v: true }));
  const allOff = [...U.heaters.map(h => `W("${h.dev}") < 5`), ...U.motors.map(m => `state("${m.dev}","amps") < 0.1`), ...U.valves.map(v => `!state("${v.id}","on")`)].join(' && ');
  const upMotors: Step[] = U.motors.map((m, j) => ({ op: 'until', e: `state("${m.dev}","rpm") > 1600`, s: 6 + j, note: `${m.i.name} is up to speed` })), heating: Step[] = U.heaters.map(h => ({ op: 'until', e: `W("${h.dev}") > ${Math.round(h.i.watts * 0.7)}`, s: 6, note: `${h.i.name} is heating` })), valved: Step[] = U.valves.map(v => ({ op: 'until', e: `state("${v.id}","on")`, s: 1, note: `${v.name} is energised` }));
  const hazard = allOff.length > 0, faultLit: Step = { op: 'until', e: 'state("PL2","on")', s: 4, note: 'Fault light comes on' };

  test('Power-up leaves everything off', 'Nothing should move or heat before someone asks.', [...boot, { op: 'check', e: 'V("PS1:+","PS1:-") > 23.5', note: '24 V supply is in tolerance' }, ...(hazard ? [{ op: 'hold', e: allOff, s: 2, note: 'No load is energised' } as Step] : [])]);
  if (hazard) {
    test('Start brings everything up, Stop takes it down', '', [...go, ...ask, ...upMotors, ...heating, ...valved, { op: 'check', e: 'state("PL1","on")', note: 'Running light is lit' }, { op: 'act', dev: 'PB2', v: true }, { op: 'until', e: allOff, s: 0.5, note: 'Everything is off' }]);
    const force: Step[] = [...io.at].filter(([k]) => /^(ssr|run|slim):|^SV/.test(k)).map(([, c]) => ({ op: 'force', dev: id, tag: c.tag, v: 1 }));
    for (const [dev, name] of [...U.estops.map((e, i) => [e, U.estops.length > 1 ? `E-stop ${i + 1}` : 'E-stop']), ...U.guards.map((q, i) => [q, U.guards.length > 1 ? `Guard door ${i + 1}` : 'Guard door'])])
      test(`${name} beats stuck outputs`, 'The stop has to work when the software does not.', [...go, ...force, ...upMotors, ...heating, ...valved, { op: 'act', dev, v: true }, { op: 'until', e: allOff, s: 0.5, note: 'All power is gone' }, { op: 'act', dev, v: false }, { op: 'hold', e: allOff, s: 2, note: 'Nothing restarts by itself' }]);
    const k = [...U.heaters, ...U.motors][0];
    if (k) test('A welded contactor blocks the next reset', 'A weld is hidden until the day you need the stop. The reset loop looks for it every time.', [...go, { op: 'wait', s: 0.5 }, { op: 'fault', target: k.ks[0], mode: 'weldAll' }, { op: 'act', dev: 'ES1', v: true }, ...(k.ks.length > 1 ? [{ op: 'until', e: allOff, s: 0.5, note: 'The second contactor still cuts the power' } as Step] : [{ op: 'wait', s: 0.5 } as Step]), { op: 'act', dev: 'ES1', v: false }, { op: 'wait', s: 0.2 }, ...press('PB3'), { op: 'hold', e: '!on("SR1")', s: 1, note: 'Safety relay refuses to reset' }]);
  }
  for (const m of U.motors) test(`${m.i.name}: overload trips`, 'The controller has to notice, not just the contactor.', [...go, { op: 'until', e: `state("${m.dev}","rpm") > 1600`, s: 6 + U.motors.length, note: `${m.i.name} is up to speed` }, { op: 'fault', target: m.ol, mode: 'nctrip' }, { op: 'until', e: `state("${m.dev}","amps") < 0.1`, s: 0.5, note: 'Motor is off' }, faultLit]);
  for (const h of U.heaters) {
    const near: Step = { op: 'proc', proc: h.proc, v: Math.round(h.i.sp * 0.96) };
    test(`${h.i.name}: holds ${h.i.sp} °C`, '', [...go, near, { op: 'wait', s: 25 }, { op: 'hold', e: `abs(proc("${h.proc}") - ${h.i.sp}) < ${Math.max(4, Math.round(h.i.sp * 0.05))}`, s: 5, note: 'Within 5 % of setpoint' }, { op: 'check', e: `abs(tag("${id}","${T.temp[h.dev]}") - proc("${h.proc}")) < 3`, note: 'The reading agrees with the process' }]);
    test(`${h.i.name}: shorted relay is caught by the high limit`, 'Solid state relays usually fail shorted, so the controller can no longer turn the heat off.', [...go, near, { op: 'wait', s: 1 }, { op: 'fault', target: h.ssr, mode: 'short' }, { op: 'until', e: `state("${h.ts}","tripped")`, s: 240, note: 'High-limit switch opens' }, { op: 'until', e: `W("${h.dev}") < 5`, s: 0.5, note: 'Heater power is gone' }, faultLit]);
    test(`${h.i.name}: broken sensor stops the heat`, '', [...go, { op: 'until', e: `W("${h.dev}") > ${Math.round(h.i.watts * 0.7)}`, s: 3, note: 'Heating' }, { op: 'fault', target: h.sensor, mode: 'open' }, faultLit, { op: 'hold', e: `W("${h.dev}") < 5`, s: 2, note: 'Heater stays off' }]);
  }
  if (U.valves.length) test('Each valve answers its own command', 'Swapped valve wires are easy to make and hard to see.', [...go, ...U.valves.flatMap((v): Step[] => [{ op: 'tag', dev: id, tag: T.ask[v.id], v: true }, { op: 'until', e: `state("${v.id}","on")`, s: 1, note: `${v.name} turns on` }, { op: 'check', e: U.valves.filter(x => x !== v).map(x => `!state("${x.id}","on")`).join(' && ') || '1', note: 'No other valve moved' }, { op: 'tag', dev: id, tag: T.ask[v.id], v: false }, { op: 'until', e: `!state("${v.id}","on")`, s: 1, note: `${v.name} turns off` }])]);
  const inputs = [...U.prox, ...U.switches];
  if (inputs.length) test('Each sensor lands on its own input', '', [...boot, ...inputs.flatMap((x): Step[] => [{ op: 'act', dev: x.id, v: true }, { op: 'until', e: `tag("${id}","${T.value[x.id]}") == 1`, s: 0.5, note: `${x.name} is seen` }, { op: 'check', e: inputs.filter(y => y !== x).map(y => `tag("${id}","${T.value[y.id]}") == 0`).join(' && ') || '1', note: 'No other input changed' }, { op: 'act', dev: x.id, v: false }, { op: 'wait', s: 0.1 }])]);
  if (U.xmtrs.length + U.temps.length) {
    const rows = [...U.xmtrs.map((x, j) => { const i = x.i as Extract<Item, { k: 'xmtr' }>; return { x, proc: `X${j + 1}`, v: i.lo + (i.hi - i.lo) * (0.2 + (0.6 * (j + 1)) / (U.xmtrs.length + 1)), tol: Math.abs(i.hi - i.lo) * 0.01 }; }), ...U.temps.map((x, j) => ({ x, proc: `T${j + 1}`, v: 60 + 9 * j, tol: 2 }))];
    test('Each reading matches its process', 'Crossed sensor wires give two believable numbers in the wrong places.', [...boot, ...rows.map((r): Step => ({ op: 'proc', proc: r.proc, v: +r.v.toFixed(2) })), ...rows.map((r): Step => ({ op: 'until', s: 60, e: `abs(tag("${id}","${T.value[r.x.id]}") - ${r.v.toFixed(2)}) < ${r.tol.toFixed(3)}`, note: `${r.x.name} reads right` })), { op: 'fault', target: rows[0].x.id, mode: 'open' }, faultLit]);
  }
  return { tests: out, ...(hazard ? { safety: { setup: [...go, ...ask, ...upMotors, ...heating, ...valved], demand: [{ op: 'act', dev: 'ES1', v: true } as Step], safe: allOff, within: 0.5 } } : {}) };
}

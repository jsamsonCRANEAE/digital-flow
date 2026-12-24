import type { Dev, Finding, PartDef, Project, Severity, Wire } from '../types';
import { devPos, getPart } from '../catalog';
import { derateAt } from '../catalog/curve';
import { syntaxError } from '../logic/expr';
import { ladderTags } from '../logic/ladder';
import { BLOCKS, schedule } from '../logic/diagram';
import { Circuit } from './circuit';
import type { PointSpec } from './controllers';
import { Heater, Motor, Relay, type SsrAc, type SsrDc, Valve, Xmtr } from './models';
import { newSim, StepRunner } from './runner';
import { AWG } from './wiredata';

export interface Review {
  findings: Finding[];
  /** Predicted steady state at the operating point. */
  thermal: { watts: number; tEnc: number; limit: number; limitedBy: string };
  psus: { id: string; amps: number; rated: number }[];
  ms: number;
}

/** What this review does not look at. Shown next to the results so nobody mistakes a clean list for approval. */
export const NOT_COVERED = [
  'Short-circuit current rating (SCCR) of the assembled panel', 'Arc-flash incident energy and shock boundaries', 'EMC, surge and grounding-noise behaviour',
  'Wire bending space, duct fill and creepage/clearance distances', 'Listing or certification (UL 508A, IEC 61439, ISO 13849 / IEC 62061 performance level)', 'Hazardous-location rules (NEC 500, ATEX, intrinsic safety)',
];

const isHazard = (m: unknown): m is Heater | Motor | Valve => m instanceof Heater || m instanceof Motor || m instanceof Valve;

/** Nominal DC current of a part that hangs on a control supply. */
export function nominalAmps(p: PartDef, q: Record<string, any>): number {
  if (p.model === 'relay' && q.coil === 'dc') return q.coilW / q.coilV;
  if (p.model === 'valve') return q.coilW / q.coilV;
  if (p.model === 'lamp') return (q.wattsIn / q.volts) * (q.segs?.length ?? 1);
  if (p.model === 'load') return q.wattsIn / q.volts;
  if (p.model === 'ctrl') return q.wattsIn / 24;
  if (p.model === 'safety') return q.coilW / 24;
  if (p.model === 'ssrac' || p.model === 'ssrdc') return q.iin;
  if (p.model === 'prox') return 0.01;
  if (p.model === 'xmtr') return 0.02;
  return 0;
}
/** The two terminals a part takes its control power from. */
export const supplyTerms: Record<string, [string, string]> = { relay: ['A1', 'A2'], valve: ['1', '2'], load: ['+', '-'], ctrl: ['V+', 'V-'], safety: ['A1', 'A2'], ssrac: ['A1', 'A2'], ssrdc: ['A1', 'A2'], prox: ['BN', 'BU'], xmtr: ['+', '-'] };

export function review(pr: Project, wireLen?: (w: Wire) => number): Review {
  const t0 = Date.now(), F: Finding[] = [];
  const add = (code: string, sev: Severity, title: string, detail: string, fix: string, refs: string[], basis?: string) => F.push({ code, sev, title, detail, fix, refs, basis });
  const C = new Circuit(pr, getPart), CL = new Circuit(pr, getPart, 'closed');
  const q = (d: Dev, p: PartDef) => ({ ...p.p, ...d.props });
  const devs = [...C.parts.values()], mains = C.of('mains')[0]?.d.id, phases = pr.supply.phases === 3 ? ['L1', 'L2', 'L3'] : ['L1'];

  /* ---- operating point ---- */
  const sim = newSim(pr, wireLen, 0.002);
  const maxW = new Map<string, number>(), avgW = new Map<string, number>(), conI = new Map<string, number>(), loopV = new Map<string, number>();
  const runner = new StepRunner(sim, pr.safety?.setup ?? []);
  let settled = false; // heat is judged once starting surges have died away
  const tick = () => {
    sim.step();
    for (const [id, m] of sim.models) {
      const a = (avgW.get(id) ?? 0) + (m.watts - (avgW.get(id) ?? 0)) * 0.004; avgW.set(id, a);
      if (settled) maxW.set(id, Math.max(maxW.get(id) ?? 0, a));
      if (m instanceof Relay) for (const [k, c] of m.contacts.entries()) { const key = `${id}#${k}`; conI.set(key, Math.max(conI.get(key) ?? 0, sim.t > 1 ? ((conI.get(key + '~') ?? 0)) : 0)); conI.set(key + '~', (conI.get(key + '~') ?? 0) * 0.996 + c.sw.br.irms * 0.004); }
      if (m instanceof Xmtr && settled && sim.t > 4) loopV.set(id, Math.min(loopV.get(id) ?? 99, m.state.volts));
    }
  };
  while (!runner.done && sim.t < 120) { tick(); runner.tick(); }
  // Some supplies wait 3 s before they turn on.
  for (let k = 0, n = pr.safety ? 2500 : 3500; k < n; k++) { settled = k > n - 1700; tick(); }
  if (pr.safety && !runner.pass) add('RUN-UP', 'error', 'The machine does not reach its running state', runner.results.filter(r => r.ok === false).map(r => r.msg).join('; '), 'Run the start-up test in the Dry-run tests tab and follow the first failing step.', []);
  const seen = new Set<string>();
  for (const e of sim.events) if (e.sev === 'error' && !seen.has(e.dev + e.msg)) { seen.add(e.dev + e.msg); add('SIM', 'error', `${e.dev ?? 'Wiring'} fails when energised`, e.msg, 'Fix the wiring or rating before power-up, then re-run the review.', e.dev ? [e.dev] : [], 'Simulation at the operating point'); }

  /* ---- protection and conductors ---- */
  const region = (start: string[], past = false) => C.region(start, past);
  for (const { d, p } of C.of('ocpd')) {
    const pp = q(d, p), bad = new Set<Wire>();
    for (let k = 1; k <= pp.poles; k++) for (const w of region([`${d.id}:${2 * k}`]).wires) if (AWG[w.awg].amps < pp.amps) bad.add(w);
    if (bad.size) add('WIRE-PROT', 'error', `${d.id} (${pp.amps} A) does not protect ${bad.size === 1 ? 'a wire' : `${bad.size} wires`} downstream`, [...bad].slice(0, 6).map(w => `${w.id}: ${w.awg} AWG is good for ${AWG[w.awg].amps} A`).join('. '), `Use ${Object.keys(AWG).map(Number).sort((a, b) => b - a).find(g => AWG[g].amps >= pp.amps) ?? 4} AWG or larger, or a smaller fuse for that branch.`, [d.id, ...[...bad].map(w => w.id)], 'NFPA 79 small-conductor ampacities; NEC 240.4(D)');
    if (!pp.fuse && pp.kaic * 1000 < pr.supply.isc) add('AIC', 'error', `${d.id} cannot safely interrupt the available fault current`, `The supply can deliver ${(pr.supply.isc / 1000).toFixed(1)} kA; ${d.id} is rated ${pp.kaic} kA.`, 'Use a higher interrupting rating or current-limiting fuses upstream.', [d.id], 'NEC 110.9');
  }
  if (mains) {
    const r = region(phases.map(x => `${mains}:${x}`)), bad = new Set([...r.terms].map(t => t.split(':')[0]).filter(id => { const x = C.parts.get(id); return x && !['mains', 'ocpd', 'disc', 'strip', 'pdb'].includes(x.p.model); }));
    if (bad.size) add('NO-OCPD', 'error', 'Equipment is fed from the mains with no breaker or fuse', `${[...bad].join(', ')} can be traced straight back to the incoming supply.`, 'Put a breaker or fuse ahead of it, sized to the wire.', [...bad], 'NEC 240.4, UL 508A');
  }
  if (mains) for (const { d, p } of C.of('disc')) if (p.p.ul508 && C.region(phases.map(x => `${mains}:${x}`)).terms.has(`${d.id}:1`)) add('DISC-UL508', 'error', `${d.id} may not be the main switch of a panel`, `${p.mfr} ${p.mpn} is a UL 508 switch, meant for one motor behind a breaker. Its maker says not to use it as a main disconnect.`, 'Use a UL 98 switch, such as the Socomec 22013003 (30 A) or 22013006 (60 A).', [d.id], 'Maker\'s sheet, UL 508A');
  for (const x of sim.wires.values()) {
    const a = AWG[x.w.awg].amps, v = x.b.vac > x.b.v ? 120 : 24;
    if (x.peak > a * 1.001) add('WIRE-AMP', 'error', `${x.w.id} is overloaded`, `${x.w.a} to ${x.w.b} carries ${x.peak.toFixed(1)} A on ${x.w.awg} AWG, good for ${a} A.`, 'Use a larger conductor.', [x.w.id], 'Simulated current');
    else if (x.peak > a * 0.8) add('WIRE-AMP', 'warn', `${x.w.id} runs above 80 % of its ampacity`, `${x.peak.toFixed(1)} A on ${x.w.awg} AWG (${a} A).`, 'Go up one size for continuous loads.', [x.w.id], 'Simulated current');
    const drop = x.peak * x.r; if (drop > 0.03 * v) add('VDROP', 'warn', `${x.w.id} drops ${drop.toFixed(2)} V`, `${x.len.toFixed(1)} m of ${x.w.awg} AWG at ${x.peak.toFixed(1)} A loses ${((drop / v) * 100).toFixed(1)} % of a ${v} V circuit in one conductor.`, 'Use a larger conductor or shorten the run.', [x.w.id], '3 % design target');
  }
  for (const w of pr.wires) for (const t of [w.a, w.b]) {
    const [id, tid] = t.split(/:(.*)/s), td = C.parts.get(id)?.p.terms.find(x => x.id === tid);
    if (td?.awg && (w.awg > td.awg[0] || w.awg < td.awg[1])) add('AWG-FIT', 'warn', `${w.awg} AWG does not fit ${t}`, `The terminal takes ${td.awg[0]} to ${td.awg[1]} AWG.`, 'Change the gauge or land it on a terminal block first.', [w.id, id]);
  }
  for (const [t, ws] of C.byTerm) {
    const [id, tid] = t.split(/:(.*)/s), td = C.parts.get(id)?.p.terms.find(x => x.id === tid), mx = td?.maxWires ?? 8;
    if (td && ws.length > mx) add('TERM-FULL', 'warn', `${ws.length} wires under one screw at ${t}`, `Limit is ${mx}: ${ws.map(w => w.id).join(', ')}.`, 'Spread them across a jumpered terminal strip.', [id, ...ws.map(w => w.id)]);
    else if (td?.two && ws.length > 1 && ws.some(w => w.awg > td.two![0] || w.awg < td.two![1])) add('TERM-TWO', 'warn', `Two wires do not fit ${t} at that size`, `The screw takes one wire from ${td.awg![0]} to ${td.awg![1]} AWG, but two only from ${td.two[0]} to ${td.two[1]} AWG. It has ${ws.map(w => `${w.id} at ${w.awg}`).join(' and ')}.`, 'Give each wire its own screw, from a distribution block or a terminal strip.', [id, ...ws.map(w => w.id)], 'Maker\'s sheet');
  }

  /* ---- grounding ---- */
  if (mains) {
    const G = `${mains}:G`;
    if (!C.same('ENC:PE', G)) add('PE-ENC', 'error', 'The enclosure is not grounded', 'A live wire touching the box would leave it at line voltage instead of tripping a breaker.', 'Run a green or green/yellow conductor from the incoming ground to the ground bar.', [mains], 'NEC 250, NFPA 79 ch. 8');
    for (const { d, p } of devs) if (p.terms.some(t => t.id === 'PE' && !t.opt) && !C.same(`${d.id}:PE`, G)) add('PE-DEV', 'error', `${d.id} has no ground connection`, `${p.name} has a protective-earth terminal that does not lead back to ground.`, `Land ${d.id}:PE on the ground bar.`, [d.id], 'NEC 250');
    for (const { d } of C.of('psu')) if (!C.same(`${d.id}:-`, G)) add('DC-BOND', 'info', `${d.id} 0 V is floating`, 'With an ungrounded 24 V system, a first ground fault is silent and a second one can energise an output.', 'Bond 0 V to ground at one point, or fit a ground-fault monitor.', [d.id], 'NFPA 79 ch. 8');
  }

  /* ---- colours ---- */
  const peT = (t: string) => { const [id, tid] = t.split(/:(.*)/s); return id === 'ENC' || tid === 'PE' || (id === mains && tid === 'G') || C.parts.get(id)?.p.model === 'gnd'; };
  const cw = pr.wires.filter(w => peT(w.a) === peT(w.b)), NB = new Circuit({ ...pr, wires: cw }, getPart), NBC = new Circuit({ ...pr, wires: cw }, getPart, 'closed');
  const has = (c: Circuit, t: string, targets: string[]) => targets.some(x => c.same(t, x));
  const psuNeg = C.of('psu').map(x => `${x.d.id}:-`), psuPos = C.of('psu').map(x => `${x.d.id}:+`);
  const colour = new Map<string, string[]>();
  for (const w of cw) {
    const g = w.color === 'GN' || w.color === 'GN/YE'; let want = '';
    if (peT(w.a)) { if (!g) want = 'green or green/yellow (protective ground)'; }
    else if (g) want = 'anything but green: it is not a ground conductor';
    else if (mains && NB.same(w.a, `${mains}:N`)) { if (!['WH', 'GY'].includes(w.color)) want = 'white or gray (grounded neutral)'; }
    else if (has(NB, w.a, psuNeg)) { if (!['WH/BU', 'WH', 'BU'].includes(w.color)) want = 'white/blue (grounded 24 V return)'; }
    else if (has(NBC, w.a, psuPos) && !has(NBC, w.a, phases.map(x => `${mains}:${x}`))) { if (!['BU', 'BN', 'BK', 'WH', 'GY', 'YE', 'RD', 'WH/BU'].includes(w.color)) want = 'blue (DC control)'; if (w.awg <= 14 && w.color === 'BK') want = 'blue (DC control)'; }
    else if (mains && has(NBC, w.a, phases.map(x => `${mains}:${x}`)) && !['BK', 'RD', 'OG', 'YE'].includes(w.color)) want = 'black (AC power) or red (AC control)';
    if (want) colour.set(want, [...(colour.get(want) ?? []), w.id]);
  }
  for (const [want, ids] of colour) add('COLOR', want.startsWith('anything') ? 'error' : 'warn', `${ids.length === 1 ? 'A wire has' : `${ids.length} wires have`} a misleading colour`, `${ids.join(', ')} should be ${want}.`, 'Recolour in the wire inspector.', ids, 'Common NFPA 79 convention; customer standards may differ');

  /* ---- completeness ---- */
  for (const { d, p } of devs) {
    const miss = p.terms.filter(t => !t.opt && !C.wired(`${d.id}:${t.id}`));
    if (miss.length && p.terms.length) add('UNWIRED', miss.length === p.terms.filter(t => !t.opt).length ? 'warn' : 'error', `${d.id} has unwired terminals`, `${miss.map(t => t.label ?? t.id).join(', ')} on ${p.mpn}.`, 'Wire them, or remove the part.', [d.id]);
    const pts = (q(d, p).points ?? []) as PointSpec[], used = pts.filter(s => C.wired(`${d.id}:${(s as any).a}`));
    for (const need of new Set(used.flatMap(s => [(s as any).s, (s as any).c].filter(Boolean)) as string[]))
      if (C.net(`${d.id}:${need}`).length <= 1 + ((p.p.ties ?? []) as string[][]).filter(t => t.includes(need)).length && !C.wired(`${d.id}:${need}`) && !['tc', 'rtd'].includes(used[0].t)) add('MOD-REF', 'error', `${d.id} channels are used but ${need} is not wired`, `${p.mpn} cannot switch or measure without its ${need} reference.`, `Wire ${d.id}:${need}.`, [d.id]);
  }

  /* ---- I/O compatibility ---- */
  const points = devs.flatMap(({ d, p }) => ((q(d, p).points ?? []) as PointSpec[]).map(s => ({ d, p, s })));
  for (const { d, p } of C.of('prox')) {
    const out = q(d, p).out;
    for (const x of points) if (x.s.t === 'di' && C.same(`${d.id}:BK`, `${x.d.id}:${x.s.a}`)) {
      const comHigh = psuPos.some(t => CL.same(`${x.d.id}:${(x.s as any).c}`, t));
      if ((out === 'npn') !== comHigh) add('SINK-SRC', 'error', `${d.id} (${out.toUpperCase()}) cannot turn on ${x.d.id}:${x.s.a}`, out === 'npn' ? `An NPN sensor pulls down, but the input common is at 0 V, so nothing ever flows${x.s.bi ? '' : `. ${x.p.mpn} inputs are sinking only`}.` : 'A PNP sensor pulls up, but the input common is already at +24 V.', x.s.bi ? `Move ${x.d.id}:${x.s.c} to the other supply rail.` : 'Use the PNP version of the sensor.', [d.id, x.d.id]);
    }
  }
  const coils = [...C.of('relay').filter(x => q(x.d, x.p).coil === 'dc').map(x => ({ ...x, a: 'A1', b: 'A2' })), ...C.of('valve').map(x => ({ ...x, a: '1', b: '2' }))];
  const drivers = [...points.filter(x => x.s.t === 'dosrc' || x.s.t === 'dosink').map(x => ({ id: x.d.id, t: `${x.d.id}:${(x.s as any).a}`, imax: (x.s as any).imax as number, what: x.p.mpn })), ...C.of('ssrdc').flatMap(x => ['+', '-'].map(t => ({ id: x.d.id, t: `${x.d.id}:${t}`, imax: q(x.d, x.p).amps as number, what: x.p.mpn })))];
  for (const c of coils) {
    const A = `${c.d.id}:${c.a}`, B = `${c.d.id}:${c.b}`, cp = q(c.d, c.p);
    const dr = drivers.find(x => (C.same(x.t, A) && !has(C, A, [...psuPos, ...psuNeg])) || (C.same(x.t, B) && !has(C, B, [...psuPos, ...psuNeg])));
    const ds = C.of('diode').filter(x => (C.same(`${x.d.id}:K`, A) && C.same(`${x.d.id}:A`, B)) || (C.same(`${x.d.id}:K`, B) && C.same(`${x.d.id}:A`, A)));
    const posSide = has(CL, A, psuPos) ? A : B;
    for (const x of ds) if (!C.same(`${x.d.id}:K`, posSide)) add('DIODE-REV', 'error', `${x.d.id} is backwards`, `Its cathode (band) must face the positive side of ${c.d.id}. As wired it shorts the output the moment it turns on.`, 'Swap the two wires on the diode.', [x.d.id, c.d.id]);
    if (dr && !ds.length && cp.supp !== 'diode') add('FLYBACK', 'warn', `${c.d.id} has no flyback protection`, `${dr.what} switches a coil storing about ${(0.5 * ((cp.coilV ** 2 / cp.coilW) * (cp.coilTau ?? 0.012)) * (cp.coilW / cp.coilV) ** 2 * 1000).toFixed(0)} mJ. At turn-off that energy goes into the output transistor.`, `Fit a diode across ${c.d.id}: band to +24 V side.`, [c.d.id, dr.id], 'Inductive turn-off');
  }
  for (const dr of drivers) {
    let i = 0; const on: string[] = [];
    for (const { d, p } of devs) { const s = supplyTerms[p.model]; if (!s) continue; if (d.id !== dr.id && s.some(t => C.same(`${d.id}:${t}`, dr.t)) && !has(C, dr.t, [...psuPos, ...psuNeg])) { i += nominalAmps(p, q(d, p)); on.push(d.id); } }
    if (i > dr.imax) add('DO-LOAD', 'error', `${dr.t} is asked for ${i.toFixed(2)} A`, `${on.join(', ')} on ${dr.what}, rated ${dr.imax} A per point.`, 'Drive an interface relay or DC solid state relay instead.', [dr.id, ...on]);
  }
  // Outputs that can be damaged by a short the supply is too weak to turn into a trip.
  for (const { d, p } of devs) {
    const risky = points.filter(x => x.d.id === d.id && x.s.t === 'dosrc' && x.s.burn).map(x => x.s as Extract<PointSpec, { t: 'dosrc' }>); if (!risky.length) continue;
    const feed = C.of('psu').find(x => CL.same(`${x.d.id}:+`, `${d.id}:${risky[0].s}`)); if (!feed) continue;
    const pp = q(feed.d, feed.p), isc = pp.iout * (pp.limit ?? 1.1) + (pp.droop ?? 0) * pp.vout, small = C.of('ocpd').filter(x => q(x.d, x.p).fuse && q(x.d, x.p).amps <= 1).flatMap(x => [`${x.d.id}:1`, `${x.d.id}:2`]);
    const bare = risky.filter(s => C.wired(`${d.id}:${s.a}`) && ![s.a, s.s].some(t => small.some(f => C.same(f, `${d.id}:${t}`))));
    if (isc < risky[0].trip && bare.length) add('DO-SHORT', 'info', `A shorted ${d.id} output will not trip cleanly`, `${feed.d.id} can only push about ${isc.toFixed(0)} A into a short. ${p.mpn} is only sure to shut off above ${risky[0].trip} A and may be damaged from ${risky[0].burn} A up. The sagging 24 V can also restart everything on ${feed.d.id}. Unfused outputs: ${bare.map(s => s.a).join(', ')}.`, 'Give each output that leaves the panel its own fuse of 1 A or less.', [d.id, feed.d.id], 'NI 9472 datasheet, table 1');
  }
  for (const x of points) if (x.s.t === 'ttl') for (const y of [...C.of('ssrac'), ...C.of('ssrdc')]) if (C.same(`${x.d.id}:${x.s.a}`, `${y.d.id}:A1`) && q(y.d, y.p).iin > x.s.imax) add('TTL-DRIVE', 'error', `${x.d.id}:${x.s.a} is too weak for ${y.d.id}`, `${y.p.mpn} draws ${(q(y.d, y.p).iin * 1000).toFixed(0)} mA; ${x.p.mpn} sources ${x.s.imax * 1000} mA.`, 'Use a 24 V output module or a buffer transistor.', [x.d.id, y.d.id]);
  for (const { d, p } of C.of('tc')) for (const x of points) if (x.s.t === 'tc') {
    if (C.same(`${d.id}:+`, `${x.d.id}:${x.s.c}`) || C.same(`${d.id}:-`, `${x.d.id}:${x.s.a}`)) add('TC-POL', 'error', `${d.id} is wired backwards`, 'The reading will fall as the process heats up, and a heating loop will run away.', 'Swap the two leads. In the ANSI colour code the red lead is negative.', [d.id, x.d.id]);
    else if (C.same(`${d.id}:+`, `${x.d.id}:${x.s.a}`)) { const set = x.d.props.tc?.[x.s.tag] ?? x.p.p.tc0; if (set !== q(d, p).tc) add('TC-TYPE', 'error', `${x.d.id} ${x.s.tag} is set to type ${set}, probe is type ${q(d, p).tc}`, 'Readings will be wrong by tens of degrees.', 'Match the channel type to the probe.', [d.id, x.d.id]); }
  }
  for (const [id, v] of loopV) { const m = sim.models.get(id)!; if (v < m.p.vMinLoop) add('LOOP-V', 'error', `${id} does not have enough loop voltage`, `It sees ${v.toFixed(1)} V and needs ${m.p.vMinLoop} V.`, 'Check the loop supply and total loop resistance.', [id]); }

  /* ---- solid state relays ---- */
  for (const { d, p } of [...C.of('ssrac'), ...C.of('ssrdc')]) {
    const s = q(d, p), ac = p.model === 'ssrac', [ta, tb] = ac ? ['L1', 'T1'] : ['+', '-'], T = [`${d.id}:${ta}`, `${d.id}:${tb}`];
    const onAc = mains && T.some(t => has(CL, t, phases.map(x => `${mains}:${x}`))), onDc = T.some(t => has(CL, t, psuPos));
    if (ac && onDc && !onAc) add('SSR-TYPE', 'error', `${d.id} is an AC relay in a DC circuit`, 'Triacs and SCRs only turn off at a current zero, which never comes on DC. It will latch on.', 'Use a DC-output (MOSFET) solid state relay.', [d.id]);
    if (!ac && onAc) add('SSR-TYPE', 'error', `${d.id} is a DC relay in an AC circuit`, 'The body diode conducts every other half-cycle and the MOSFET sees reverse voltage.', 'Use an AC-output solid state relay.', [d.id]);
    const m = sim.models.get(d.id) as SsrAc | SsrDc, W = maxW.get(d.id) ?? 0;
    if (ac && !m.dead) {
      const loads = [...C.of('heater').filter(x => T.some(t => C.same(t, `${x.d.id}:1`) || C.same(t, `${x.d.id}:2`))).map(x => ({ x, z: q(x.d, x.p).volts ** 2 / q(x.d, x.p).wattsIn, v: q(x.d, x.p).volts })), ...C.of('relay').filter(x => q(x.d, x.p).coil === 'ac' && T.some(t => C.same(t, `${x.d.id}:A1`) || C.same(t, `${x.d.id}:A2`))).map(x => ({ x, z: q(x.d, x.p).coilV ** 2 / q(x.d, x.p).coilVA, v: q(x.d, x.p).coilV }))];
      for (const l of loads) {
        const zl = s.vmax / s.leak, frac = l.z / Math.hypot(l.z, zl), i = l.v / l.z;
        if (frac > 0.12) add('SSR-LEAK', 'warn', `${d.id} leaks enough to affect ${l.x.d.id}`, `Off-state leakage of ${s.leak * 1000} mA leaves about ${(frac * 100).toFixed(0)} % of line voltage on the load. A coil may never drop out.`, 'Add a bleeder resistor across the load or use an electromechanical relay.', [d.id, l.x.d.id]);
        if (i < s.imin) add('SSR-IMIN', 'warn', `${l.x.d.id} is too light for ${d.id}`, `${(i * 1000).toFixed(0)} mA against a ${s.imin * 1000} mA minimum load.`, 'Add a bleeder resistor.', [d.id, l.x.d.id]);
        if (i > s.amps) add('SSR-AMPS', 'error', `${d.id} is undersized`, `${l.x.d.id} draws ${i.toFixed(1)} A; rated ${s.amps} A before derating.`, 'Choose a larger relay.', [d.id, l.x.d.id]);
      }
    }
    // Worst case is the load fully on, not the duty cycle seen during run-up.
    const iOn = Math.max(...[...C.of('heater')].filter(x => T.some(t => C.same(t, `${x.d.id}:1`) || C.same(t, `${x.d.id}:2`))).map(x => q(x.d, x.p).wattsIn / q(x.d, x.p).volts), 0);
    const Wc = Math.max(W, ac ? (s.vf + s.ront * iOn) * iOn : iOn * iOn * s.ron);
    maxW.set(d.id, Wc);
  }

  /* ---- loading, thermal ---- */
  const psus = C.of('psu').map(({ d, p }) => {
    const pp = q(d, p), r = region([`${d.id}:+`], true).terms; let i = 0;
    for (const x of devs) { const s = supplyTerms[x.p.model]; if (s && (r.has(`${x.d.id}:${s[0]}`) || r.has(`${x.d.id}:${s[1]}`))) i += nominalAmps(x.p, q(x.d, x.p)); if (x.p.model === 'lamp' && x.p.terms.some(t => r.has(`${x.d.id}:${t.id}`))) i += nominalAmps(x.p, q(x.d, x.p)); }
    if (i > pp.iout) add('PSU-LOAD', 'error', `${d.id} is overloaded`, `Everything on it at once needs ${i.toFixed(2)} A; it supplies ${pp.iout} A.`, 'Use a larger supply or split the loads.', [d.id]);
    else if (i > 0.8 * pp.iout) add('PSU-LOAD', 'warn', `${d.id} has little headroom`, `${i.toFixed(2)} A connected of ${pp.iout} A.`, 'Aim for 80 % or less.', [d.id]);
    return { id: d.id, amps: i, rated: pp.iout as number };
  });
  let watts = 0; for (const { d } of devs) if (d.zone === 'panel' || d.parent) watts += maxW.get(d.id) ?? 0;
  const e = getPart(pr.enclosure.part).p, k = pr.fit?.k ?? e.k, cool = `P = k·A·ΔT, k = ${+k.toFixed(1)} W/m²K${pr.fit?.k ? `, measured on ${pr.fit.from}` : ''}`, tEnc = pr.ambient + watts / (k * e.area);
  let limit = 999, limitedBy = '-';
  for (const { d, p } of devs) if ((d.zone === 'panel' || d.parent) && p.tMax && p.tMax < limit) { limit = p.tMax; limitedBy = d.id; }
  if (tEnc > limit) add('ENC-HOT', 'error', `The enclosure settles at ${tEnc.toFixed(0)} °C`, `${watts.toFixed(0)} W inside at ${pr.ambient} °C ambient. ${limitedBy} is only rated to ${limit} °C.`, 'Use a larger enclosure, a filter fan, or move heat sinks outside.', [limitedBy], cool);
  else if (tEnc > limit - 5) add('ENC-HOT', 'warn', `The enclosure runs within 5 °C of a limit`, `Predicted ${tEnc.toFixed(0)} °C; ${limitedBy} is rated to ${limit} °C.`, 'Add margin before the summer finds it for you.', [limitedBy], cool);
  for (const x of psus) { const { d, p } = C.parts.get(x.id)!, pp = q(d, p), k = pp.derate ? derateAt(pp.derate, tEnc) : 1; if (k < 1 && x.amps <= x.rated && x.amps > x.rated * k) add('PSU-DERATE', 'error', `${d.id} cannot give that much at ${tEnc.toFixed(0)} °C`, `Its maker allows only ${(x.rated * k).toFixed(1)} A at that temperature, and ${x.amps.toFixed(1)} A is connected.`, 'Use a larger supply, or keep the box cooler.', [d.id], 'Maker\'s derating curve'); }
  for (const { d, p } of [...C.of('ssrac'), ...C.of('ssrdc')]) {
    const s = q(d, p), rth = s.rjc + (s.heatsink ?? s.rBare), W = maxW.get(d.id) ?? 0, tj = tEnc + W * rth;
    if (tj > 125) add('SSR-HOT', 'error', `${d.id} will overheat`, `${W.toFixed(1)} W through ${rth.toFixed(1)} °C/W puts the junction at ${tj.toFixed(0)} °C with the load fully on.`, 'Fit a larger heat sink or a higher-rated relay.', [d.id], 'Tj = Tenc + P·Rθ');
    else if (tj > 105) add('SSR-HOT', 'warn', `${d.id} runs hot`, `Junction about ${tj.toFixed(0)} °C with the load fully on.`, 'Improve the heat sink.', [d.id], 'Tj = Tenc + P·Rθ');
  }
  for (const { d, p } of C.of('relay')) for (const [k, c] of (q(d, p).contacts as any[]).entries()) { const i = conI.get(`${d.id}#${k}`) ?? 0, r = c.amps ?? q(d, p).amps; if (i > r * 1.02) add('CONTACT', 'error', `${d.id} contact ${c.a}-${c.b} is overloaded`, `${i.toFixed(1)} A through a ${r} A contact.`, 'Use a contactor.', [d.id]); }
  for (const { d, p } of C.of('motor')) {
    const fla = q(d, p).fla, ol = C.of('overload').find(x => ['2', '4', '6'].some(t => C.same(`${x.d.id}:${t}`, `${d.id}:T1`)));
    if (!ol) add('OL-NONE', 'error', `${d.id} has no overload protection`, 'A breaker sized for starting current will not protect a stalled or single-phased motor.', 'Add an overload relay between the contactor and the motor.', [d.id], 'NEC 430.32');
    else { const { fla: set, flaMin, flaMax } = q(ol.d, ol.p); if (set < flaMin || set > flaMax) add('OL-RANGE', 'error', `${ol.d.id} cannot be set to ${set} A`, `The dial on ${ol.p.mpn} only covers ${flaMin} to ${flaMax} A.`, 'Order the overload relay whose range contains the nameplate current.', [ol.d.id, d.id]); if (set > fla * 1.15) add('OL-SET', 'error', `${ol.d.id} is set too high for ${d.id}`, `Set to ${set} A; nameplate is ${fla} A.`, `Set the dial to ${fla} A.`, [ol.d.id, d.id], 'NEC 430.32'); else if (set < fla * 0.95) add('OL-SET', 'warn', `${ol.d.id} is set low`, `Set to ${set} A; nameplate is ${fla} A. Expect nuisance trips.`, `Set the dial to ${fla} A.`, [ol.d.id, d.id]); }
  }

  for (const { d, p } of devs) if (p.retired) add('RETIRED', 'info', `${d.id} is no longer sold`, `${p.mfr} ${p.mpn} was retired ${p.retired.on}.`, p.retired.use ? `Its named replacement is ${getPart(p.retired.use).mpn}. Check size and wiring: it is not identical.` : 'Pick a current part before ordering.', [d.id], p.retired.src);

  /* ---- layout ---- */
  const inner = e.inner as [number, number], box = devs.filter(x => (x.d.zone === 'panel' || x.d.parent) && x.p.size).map(x => { const c = devPos(pr, x.d); return { id: x.d.id, x: c.x, y: c.y, w: x.p.size[0], h: x.p.size[1], slot: x.p.mount === 'slot' && x.p.look === 'cmod' }; }).filter(b => !b.slot);
  for (const [i, a] of box.entries()) {
    if (Math.abs(a.x) + a.w / 2 > inner[0] / 2 || Math.abs(a.y) + a.h / 2 > inner[1] / 2) add('OFF-PLATE', 'error', `${a.id} hangs off the backplate`, `The plate is ${inner[0].toFixed(0)} × ${inner[1].toFixed(0)} mm.`, 'Move it or pick a larger enclosure.', [a.id]);
    for (const b of box.slice(i + 1)) if (Math.abs(a.x - b.x) < (a.w + b.w) / 2 - 0.6 && Math.abs(a.y - b.y) < (a.h + b.h) / 2 - 0.6) add('OVERLAP', 'error', `${a.id} and ${b.id} occupy the same space`, 'Their housings overlap on the backplate.', 'Drag one of them along the rail.', [a.id, b.id]);
  }
  // The free air a maker asks for, against the wire duct above and below.
  for (const { d, p } of devs) if (p.gap && d.zone === 'panel' && !d.parent) {
    const ds = pr.enclosure.ducts ?? [], up = Math.min(...ds.filter(y => y > d.y).map(y => y - 15 - d.y - p.size[1] / 2)), dn = Math.min(...ds.filter(y => y < d.y).map(y => d.y - p.size[1] / 2 - y - 15)), low = p.gap[3] ?? p.gap[1];
    if (up < p.gap[1] - 1 || dn < low - 1) add('AIR-GAP', 'info', `${d.id} is ${Math.max(0, up < p.gap[1] - 1 ? up : dn).toFixed(0)} mm from the wire duct`, `Its maker asks for ${low === p.gap[1] ? `${low} mm of clear space above and below` : `${p.gap[1]} mm of clear space above and ${low} mm below`}, so air can rise through it.`, 'Move the duct or the rail, or check the temperature inside once it runs.', [d.id], p.src);
  }
  const reach = (p: PartDef) => p.size[2] + (p.look === 'crio' ? 49 : 0) + (p.p.air ?? 15), dm = Math.max(...devs.filter(x => x.d.zone === 'panel').map(x => reach(x.p)), 0), room = e.clear as number;
  for (const { d, p } of devs) if (d.zone === 'door') for (const x of devs) if (x.d.zone === 'panel' && !x.d.parent) { const c = devPos(pr, x.d), z = reach(x.p) + (p.p.behind ?? 45); if (z > room && Math.abs(c.x - d.x) < (x.p.size[0] + p.size[0]) / 2 && Math.abs(c.y - d.y) < (x.p.size[1] + p.size[1]) / 2) add('DOOR-HIT', 'error', `${d.id} on the door meets ${x.d.id} behind it`, `Together with room for wires they need ${z.toFixed(0)} mm, and there are ${room} mm between the plate and the door.`, 'Move the button or light, or use a deeper box.', [d.id, x.d.id]); }
  if (dm > room) add('DEPTH', 'error', 'The door will not close', `The deepest part and its wires need ${dm.toFixed(0)} mm. The door closes ${room} mm off the plate.`, 'Use a deeper enclosure.', []);

  /* ---- logic against wiring ---- */
  for (const c of sim.controllers) {
    const id = c.dev.id, ch = new Map(c.channels.map(x => [x.tag, x])), rd = new Set<string>(), wr = new Set<string>();
    const wiredP = (x: { p: { m: { dev: Dev }; s: PointSpec } }) => C.wired(`${x.p.m.dev.id}:${(x.p.s as any).a}`);
    if (c.kind === 'plc') {
      const L = pr.ladder[id] ?? [], t = ladderTags(L); t.reads.forEach(x => rd.add(x)); t.writes.forEach(x => wr.add(x));
      const outs = L.flatMap((r, k) => r.out.filter(o => o.k === 'out').map(o => ({ t: o.t, k })));
      for (const [k, r] of L.entries()) { const walk = (n: any) => { if (n.c) n.c.forEach(walk); else if (n.k === 'cmp') { const m = syntaxError(n.e); if (m) add('LOGIC-ERR', 'error', `${id} rung ${k + 1} has an invalid expression`, m, 'Correct the expression.', [id]); } }; walk(r.in); for (const o of r.out) if (o.k === 'math') { const m = syntaxError(o.e); if (m) add('LOGIC-ERR', 'error', `${id} rung ${k + 1} has an invalid expression`, m, 'Correct the expression.', [id]); } }
      for (const o of new Set(outs.map(x => x.t))) { const u = outs.filter(x => x.t === o); if (u.length > 1) add('DUP-COIL', 'warn', `${o} is driven by ${u.length} rungs in ${id}`, `Rungs ${u.map(x => x.k + 1).join(', ')}: only the last one takes effect each scan.`, 'Combine the conditions into one rung.', [id]); }
    } else for (const d of pr.diagrams[id] ?? []) {
      const s = schedule(d); if (s.cycle.length) add('LOGIC-LOOP', 'error', `${id} "${d.name}" cannot run`, 'The diagram has a wire loop with no feedback node, so there is no valid execution order.', 'Insert a feedback node in the loop.', [id]);
      for (const n of d.nodes) { if (n.t === 'in') rd.add(n.p.tag); if (n.t === 'out') { if (wr.has(n.p.tag)) add('DUP-COIL', 'warn', `${n.p.tag} is written twice in ${id}`, 'Two write nodes race; the last to fire wins.', 'Merge the logic.', [id]); wr.add(n.p.tag); } if (!BLOCKS[n.t]) add('LOGIC-ERR', 'error', `${id} uses an unknown block "${n.t}"`, d.name, 'Delete it.', [id]); }
    }
    for (const t of [...rd, ...wr]) {
      const x = ch.get(t); if (x && !wiredP(x)) add('IO-OPEN', 'warn', `${id} uses ${t}, but nothing is wired to it`, 'The program refers to a channel with an empty terminal.', 'Wire the channel or remove it from the program.', [id, x.p.m.dev.id]);
      if (!x && /^(Mod\d+\/|X\d{3}$|Y\d{3}$|AI\d{3}$|AO\d{3}$)/.test(t)) add('IO-NONE', 'error', `${id} uses ${t}, which does not exist`, 'No installed module provides that channel.', 'Add the module or correct the address.', [id]);
    }
    for (const [t, x] of ch) if (wiredP(x) && !rd.has(t) && !wr.has(t)) add('IO-IDLE', 'info', `${t} on ${id} is wired but the program never uses it`, `Terminal ${x.p.m.dev.id}:${(x.p.s as any).a}.`, 'Use it, or label it as a spare.', [id, x.p.m.dev.id]);
  }

  /* ---- E-stop independence from software ---- */
  const estops = devs.filter(x => x.p.look === 'estop'), haz = [...sim.models.values()].filter(isHazard);
  if (haz.length && !estops.length) add('NO-ESTOP', 'warn', 'There is no emergency stop', `${haz.map(h => h.dev.id).join(', ')} can move, heat or release pressure.`, 'Do a risk assessment; most machines need one.', haz.map(h => h.dev.id), 'NFPA 79 ch. 10');
  if (estops.length && haz.length) {
    const s2 = newSim(pr, wireLen, 0.002), r2 = new StepRunner(s2, pr.safety?.setup ?? [{ op: 'wait', s: 3 }]);
    while (!r2.done && s2.t < 120) { s2.step(); r2.tick(); }
    for (const c of s2.controllers) for (const x of c.channels) if (x.p.isOut) c.force.set(x.tag, x.p.s.t === 'aov' ? 10 : x.p.s.t === 'aoi' ? 20 : 1);
    s2.run(0.4);
    const live = [...s2.models.values()].filter(isHazard).filter(m => m.energised).map(m => m.dev.id);
    const dark = haz.map(h => h.dev.id).filter(id => !live.includes(id));
    if (dark.length) add('ESTOP-UNK', 'warn', 'The E-stop could not be checked', `${dark.join(', ')} never energised, even with every output forced on, so there was nothing for the E-stop to stop. Another fault is hiding the answer.`, 'Clear the errors above, then run the review again.', dark, 'Simulated with all outputs forced on');
    for (const x of estops) s2.apply({ op: 'act', dev: x.d.id, v: true });
    s2.run(1);
    const still = [...s2.models.values()].filter(isHazard).filter(m => m.energised && live.includes(m.dev.id)).map(m => m.dev.id);
    if (still.length) add('ESTOP-SOFT', 'error', 'The E-stop depends on software', `With every controller output stuck on, pressing ${estops.map(x => x.d.id).join(' and ')} leaves ${still.join(', ')} energised.`, 'Break the power to these loads through a hardwired contactor or safety relay.', [...estops.map(x => x.d.id), ...still], 'NFPA 79 ch. 9 and 10; simulated with all outputs forced on');
  }
  const rank = { error: 0, warn: 1, info: 2 };
  F.sort((a, b) => rank[a.sev] - rank[b.sev]);
  return { findings: F, thermal: { watts, tEnc, limit, limitedBy }, psus, ms: Date.now() - t0 };
}

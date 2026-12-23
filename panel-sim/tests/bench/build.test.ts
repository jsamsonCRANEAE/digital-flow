import { describe, expect, it } from 'vitest';
import { getPart } from '../../src/catalog';
import { place } from '../../src/design/place';
import { firstPanel, jobs } from '../../src/bench/jobs';
import { EXAMPLES } from '../../src/projects';
import { asProject, begin, blocked, byDrawing, choices, entriesOf, faults, holesWanted, likeLast, progress, redraw, STEPS, swap, wontGo, type StepId, type Work } from '../../src/bench/work';
import { compare, judgeChoice, judgeEntry, judgeHole, judgeWire, tally, worst, type Diff } from '../../src/bench/judge';
import { joint } from '../../src/bench/craft';
import { review } from '../../src/engine/review';
import { runTest } from '../../src/engine/runner';
import { lengthFn } from '../../src/scene/geometry';

/** Builds a job with nothing but the helper. */
function built(target = firstPanel()): Work {
  const w = begin('x', target); for (const c of choices(target)) if (c.id === 'box') w.box = target.enclosure.part; else w.parts[c.id] = target.devs.find(d => d.id === c.id)!.part;
  byDrawing.rails(w); byDrawing.mount(w); byDrawing.holes(w); byDrawing.fit(w); likeLast(w, k => k !== 'field'); w.entries = Object.fromEntries(entriesOf(target).map(e => [e, { jacket: 7, nm: 4 }])); likeLast(w, () => true); return w;
}
const bad = (d: Diff[]) => d.filter(x => !['right', 'note'].includes(worst(x))).map(x => `${x.title}: ${x.rows.filter(r => r.sev !== 'right').map(r => `${r.what} ${r.yours} / ${r.right}`)}`);
const steps = STEPS.map(s => s[0]).filter(s => s !== 'choose') as StepId[];

describe('a panel built by the drawing', () => {
  for (const j of jobs()) it(`${j.name}: nothing is wrong at any step, and it runs`, async () => {
    const w = built(j.target); for (const s of steps) expect({ s, bad: bad(compare(w, s)) }).toEqual({ s, bad: [] });
    const g = progress(w); for (const [s] of STEPS) expect({ s, left: g[s][1] - g[s][0] }).toEqual({ s, left: 0 });
    const p = asProject(w); expect(faults(w)).toEqual([]); expect(review(p, lengthFn(p)).findings.filter(f => f.sev === 'error' || f.sev === 'warn').map(f => f.title)).toEqual([]);
    for (const t of p.tests) expect({ t: t.name, ok: (await runTest(p, t, { wireLen: lengthFn(p) })).pass }).toEqual({ t: t.name, ok: true });
  });
  it('keeps the clear space the PLC maker asks for', () => { const p = firstPanel(), d = p.devs.find(x => x.id === 'PLC1')!, h = getPart(d.part).size[1] / 2; for (const y of p.enclosure.ducts!) expect(Math.abs(y - d.y) - 15 - h).toBeGreaterThanOrEqual(76); });
});

describe('choosing', () => {
  const p = firstPanel(), c = choices(p), pick = (id: string, part: string) => judgeChoice(p, c.find(x => x.id === id)!, part);
  it('offers the right part each time and says so', () => { for (const x of c) { const ref = x.id === 'box' ? p.enclosure.part : p.devs.find(d => d.id === x.id)!.part; expect(x.options).toContain(ref); expect(worst(judgeChoice(p, x, ref))).toBe('right'); } });
  it('calls a normally open Stop button dangerous, and says why', () => { const d = pick('PB2', 'pb-green'); expect(worst(d)).toBe('danger'); expect(d.why.join(' ')).toMatch(/wire breaks/); });
  it('says what a box that is too small runs out of', () => { const d = pick('box', 'enc-16x16x8'); expect(worst(d)).toBe('wrong'); expect(d.why.join(' ')).toMatch(/height|wide|shallow/i); });
  it('does not call a different part that works a mistake', () => { const d = pick('PS1', 'psa-24-120'); expect(worst(d)).toBe('note'); });
  it('keeps every wire when a button is swapped', () => { const q = swap(p, 'PB1', 'pb-red'), t = getPart('pb-red').terms.map(x => `PB1:${x.id}`); expect(q.wires.filter(w => [w.a, w.b].some(r => r.startsWith('PB1:'))).every(w => [w.a, w.b].filter(r => r.startsWith('PB1:')).every(r => t.includes(r)))).toBe(true); });
  it('draws the panel again for a bigger box', () => { const q = redraw(p, 'enc-24x24'); expect(typeof q).toBe('object'); expect(typeof place(p.devs, getPart('enc-24x24'))).toBe('object'); });
});

describe('seeing the difference', () => {
  it('finds a short strip and a loose screw, and both change how the panel runs', () => {
    const w = built(), x = w.wires.find(q => [q.a, q.b].includes('TB1:1B'))!, e = x.a === 'TB1:1B' ? x.ea : x.eb; e.strip -= 4; expect(worst(judgeWire(w, x))).toBe('danger'); expect(faults(w)).toEqual([{ id: x.id, mode: 'open', at: 'TB1:1B' }]);
    e.strip += 4; e.nm = 0.2; expect(judgeWire(w, x).why.join(' ')).toMatch(/Loose/); expect(faults(w)[0].mode).toBe('loose'); expect(judgeWire(w, x).pics).toEqual({ yours: 'clamp_0_loose', right: 'clamp_0_right', note: expect.any(String) });
  });
  it('treats two screws of one jumpered strip as the same point, and other screws as a wrong wire', () => {
    const w = built(), x = w.wires.find(q => [q.a, q.b].includes('TB1:1B'))!, k = x.a === 'TB1:1B' ? 'a' : 'b'; x[k] = 'TB1:3B'; expect(worst(judgeWire(w, x))).toBe('note'); x[k] = 'TB1:5B'; expect(worst(judgeWire(w, x))).toBe('danger');
  });
  it('accepts a wire run the other way round', () => { const w = built(), x = w.wires[3]; [x.a, x.b, x.ea, x.eb] = [x.b, x.a, x.eb, x.ea]; expect(worst(judgeWire(w, x))).toBe('right'); });
  it('knows a green wire is never a live wire', () => { const w = built(), x = w.wires.find(q => q.color === 'BU')!; x.color = 'GN'; expect(worst(judgeWire(w, x))).toBe('danger'); });
  it('judges holes by size, place, edge and when they were cut', () => {
    const w = built(), h = w.holes[0], sev = () => worst(judgeHole(w, h)); expect(sev()).toBe('right'); h.dia = 28.3; expect(sev()).toBe('wrong'); h.dia = 22.5; h.x += 4; expect(sev()).toBe('note'); h.x -= 4; h.clean = false; expect(judgeHole(w, h).pics?.yours).toBe('hole_burr'); h.clean = true; h.late = true; expect(sev()).toBe('danger');
  });
  it('sees a cable gripped by its cores', () => { const w = built(); w.entries.mains = { jacket: 0, nm: 4 }; expect(judgeEntry(w, 'mains').pics?.yours).toBe('gland_short'); expect(worst(judgeEntry(w, 'mains'))).toBe('danger'); });
  it('notices a duct pushed up against the PLC', () => { const w = built(); w.ducts.sort((a, b) => b - a); w.ducts[0] -= 50; const d = compare(w, 'rails')[0]; expect(worst(d)).toBe('wrong'); expect(d.why.join(' ')).toMatch(/76 mm/); });
  it('counts what is left undone', () => { const w = begin('x', firstPanel()); for (const s of steps) expect(tally(compare(w, s)).wrong).toBeGreaterThan(0); });
});

describe('hands', () => {
  it('refuses only what cannot be done', () => { const w = begin('x', firstPanel()); expect(blocked(w, 'CB1', 0, 0)).toMatch(/no rail/); byDrawing.rails(w); expect(blocked(w, 'CB1', 0, w.rails[0].y)).toBeNull(); w.at.CB1 = { x: 0, y: w.rails[0].y }; expect(blocked(w, 'F1', 4, w.rails[0].y)).toMatch(/CB1/); expect(wontGo(w.target, 'PLC1:X1', 14, 0)).toMatch(/too thick/); });
  it('finishes the rest with the habits of the last wire', () => {
    const w = built(); w.wires = w.wires.slice(0, 1); const x = w.wires[0], j = joint(w.target, x.a, x.awg); x.ea = { strip: j.strip[0] - 2, nm: j.nm[0] * 0.5, ferrule: false }; expect(likeLast(w, () => true)).toBe(w.target.wires.length - 1);
    const q = w.wires.find(y => [y.a, y.b].includes('PLC1:X1'))!, e = q.a === 'PLC1:X1' ? q.ea : q.eb, k = joint(w.target, 'PLC1:X1', q.awg); expect(e.strip).toBeLessThan(k.strip[0]); expect(e.nm).toBeLessThan(k.nm[0] * 0.8);
  });
  it('has a place for every hole, clear of the others', () => { for (const j of jobs()) { const h = holesWanted(j.target).filter(q => q.face === 'door'); for (const [i, a] of h.entries()) for (const b of h.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeGreaterThanOrEqual(40); } });
});

describe('any design open in Panel', () => {
  for (const x of EXAMPLES) it(`${x.make().name} can be built by hand`, () => {
    const j = jobs(x.make()).find(q => q.id === 'open')!, w = built(j.target), g = progress(w); for (const [s] of STEPS) expect({ s, left: g[s][1] - g[s][0] }).toEqual({ s, left: 0 });
    for (const s of ['wire', 'field', 'holes', 'fit'] as StepId[]) expect({ s, bad: bad(compare(w, s)) }).toEqual({ s, bad: [] }); expect(asProject(w).wires.length).toBe(j.target.wires.length); expect(faults(w)).toEqual([]);
  });
});
describe('a loose screw', () => {
  it('can pass every test the job has, which is why it has to be found by hand', async () => {
    const w = built(); for (const x of w.wires) for (const e of [x.ea, x.eb]) e.nm *= 0.5; expect(faults(w).length).toBeGreaterThan(20); const p = asProject(w), hurt = faults(w).map(f => ({ op: 'fault' as const, target: f.id, mode: f.mode })), out: boolean[] = [];
    for (const t of p.tests) out.push((await runTest(p, { ...t, steps: [...hurt, ...t.steps] }, { wireLen: lengthFn(p) })).pass); expect(out).toEqual(p.tests.map(() => true)); expect(tally(compare(w, 'wire')).danger).toBeGreaterThan(20);
  });
});

describe('a wire that is too thin', () => {
  const size = (id: string, awg: number) => { const w = built(); w.wires.find(x => x.id === id)!.awg = awg; const d = judgeWire(w, w.wires.find(x => x.id === id)!); return { sev: d.rows.find(r => r.what === 'Size')!.sev, why: d.why.join(' ') }; };
  it('is dangerous when the breaker feeding it would not trip in time, and says which breaker', () => { const r = size('W103', 22); expect(r.sev).toBe('danger'); expect(r.why).toContain('CB1 (5 A)'); });
  it('is only wrong when a small fuse still protects it', () => { const r = size('W107', 18); expect(r.sev).toBe('wrong'); expect(r.why).toContain('no breaker or fuse here that is too big'); });
});

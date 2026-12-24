import { describe, expect, it } from 'vitest';
import { getPart } from '../../src/catalog';
import { landings, buildSheet, cuts, startWords } from '../../src/build/sheet';
import { plan } from '../../src/build/measure';
import { review } from '../../src/engine/review';
import { lengthFn } from '../../src/scene/geometry';
import { panels } from './all';

describe('the plan and the build sheet, on every panel here', () => {
  for (const [name, make] of panels) it(name, async () => {
    const pr = make(), p = (await plan(pr))!, R = p.readings;
    expect(new Set(R.map(r => r.id)).size).toBe(R.length); expect(R.map(r => r.no)).toEqual(R.map((_, i) => `M${i + 1}`));
    for (const r of R) { expect(Number.isFinite(r.want), r.id).toBe(true); expect(r.want, r.id).toBeGreaterThan(0); expect(r.rests.length * r.low.length * r.high.length, r.id).toBeGreaterThan(0); for (const x of r.at) expect(pr.devs.some(d => d.id === x) || pr.wires.some(w => w.id === x), `${r.id} points at ${x}`).toBe(true); }
    // The heat test is offered only when there is a running or powered state to test.
    expect(R.some(r => r.id === 'box')).toBe(!p.stuck); if (!p.stuck) expect(p.heat.rise).toBeGreaterThan(0);

    // Every end of every wire sits under exactly one landing, once.
    const L = landings(pr), ends = L.flatMap(l => l.wires.map(w => `${w}@${l.ref}`)); expect(ends.length).toBe(pr.wires.length * 2); expect(new Set(ends).size).toBe(ends.length);
    for (const l of L) if (l.how === 'screw') { expect(l.j.nm[0], l.ref).toBeGreaterThan(0); expect(l.j.nm[1]).toBeGreaterThanOrEqual(l.j.nm[0]); expect(l.j.src.length).toBeGreaterThan(8); }
    for (const l of L) if (l.how === 'part') { expect(pr.devs.find(d => d.id === l.dev)!.zone).toBe('field'); expect(l.j.maker).toBe('none'); }
    const C = cuts(pr); expect(C.length).toBe(pr.wires.length); for (const c of C) { const out = [c.a, c.b].some(t => pr.devs.find(d => d.id === t.split(':')[0])?.zone === 'field'); expect(c.mm === null, c.id).toBe(out && !c.given); }

    const html = buildSheet(pr, p, null, new Date(0)); expect(html).not.toMatch(/undefined|NaN|\[object|\[0\]/);
    for (const w of pr.wires) expect(html).toContain(`<b>${w.id}</b>`); for (const r of R) expect(html, r.no).toContain(r.no);
    // A wire that will be compared must not have its length printed: cutting to the sheet would prove the model right every time.
    const row = (id: string) => html.split('<tr>').find(x => x.startsWith(`<td><b>${id}</b>`))!; for (const r of R.filter(r => r.kind === 'mm')) { expect(row(r.at[0])).toContain('To fit'); expect(row(r.at[0])).not.toMatch(/\d mm \(/); }
    // A tidy sheet must not make a faulty design look finished.
    const bad = review(pr, lengthFn(pr)).findings.filter(f => f.sev === 'error'); if (bad.length) { expect(html).toContain('Do not build from this yet'); expect(html.indexOf('Do not build')).toBeLessThan(html.indexOf('1. Cut and strip')); } else expect(html).not.toContain('Do not build'); expect(html.includes('no faults and no warnings')).toBe(!review(pr, lengthFn(pr)).findings.some(f => f.sev !== 'info'));
    // One row to initial for every screw and spring.
    const rows = L.filter(l => l.how === 'screw' || l.how === 'push').length; expect(html.match(/<span class="(weak)?">(Maker|Maker, torque only|Usual for the size)<\/span> \[\d+\]/g)?.length ?? 0).toBe(rows);
    for (const d of pr.devs) if (d.zone === 'door') expect(getPart(d.part).mount).toBe('door');
    if (pr.safety ?? pr.run) expect(startWords(pr).length).toBeGreaterThan(1);
  }, 60_000);
});

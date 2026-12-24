import { describe, expect, it } from 'vitest';
import { PARTS, getPart, refresh } from '../src/catalog';
import { CHECKED } from '../src/catalog/checked';
import { derateAt } from '../src/catalog/curve';
import { priceOf } from '../src/design/price';
import { EXAMPLES } from '../src/projects';
import { AWG } from '../src/engine/wiredata';

const ids = (p: string) => getPart(p).terms.map(t => t.id), term = (p: string, t: string) => getPart(p).terms.find(x => x.id === t)!;

describe('parts against their sheets', () => {
  it('keeps a record for every part that claims a data sheet, except the ones it says were not checked', () => {
    for (const p of PARTS) if (p.prov === 'datasheet') expect(CHECKED[p.id], p.id).toBeTruthy();
    expect(getPart('ssr-d1d40').note).toMatch(/not checked/i); expect(CHECKED['ssr-d1d40']).toBeUndefined();
    const n = Object.values(CHECKED).reduce((s, c) => s + (c.n ?? 0), 0); expect(n).toBeGreaterThan(1500);
    for (const [id, c] of Object.entries(CHECKED)) { expect(() => getPart(id)).not.toThrow(); expect((c.ok?.length ?? 0) + (c.was?.length ?? 0), id).toBeGreaterThan(0); }
  });
  it('gives every terminal a wire range that exists, and never a two-wire range wider than one wire', () => {
    for (const p of PARTS) for (const t of p.terms) {
      if (t.awg) { expect(t.awg[0], `${p.id}:${t.id}`).toBeGreaterThanOrEqual(t.awg[1]); }
      if (t.two) { expect(t.awg, `${p.id}:${t.id}`).toBeTruthy(); expect(t.two[0]).toBeLessThanOrEqual(t.awg![0]); expect(t.two[1]).toBeGreaterThanOrEqual(t.awg![1]); expect(t.maxWires).toBeGreaterThan(1); }
    } void AWG;
  });
  it('prints the numbers the makers print', () => {
    expect(ids('relay-ice')).toEqual(expect.arrayContaining(['11', '12', '14', '41', '42', '44', 'A1', 'A2'])); expect(ids('relay-ice')).not.toContain('21');
    for (const c of ['contactor-24', 'contactor-120']) expect(ids(c)).toEqual(expect.arrayContaining(['53', '54', '63', '64']));
    for (const c of ['kc-e02', 'kc-e03', 'kc-e04', 'kc-e05']) expect(ids(c)).toEqual(expect.arrayContaining(['53', '54', '61', '62']));
    expect(ids('grsh-25')).toContain('PE'); expect(term('estop', '1b').label).toBe('1');
  });
  it('holds each wire clamp to its sheet', () => {
    for (const s of ['1A', '1B']) expect(term('tb-10', s).maxWires).toBe(1);
    expect(term('fuse-glass-2', '1').maxWires).toBe(1); expect(term('mcb-c5-1p', '1').two).toEqual([18, 10]); expect(term('safety', 'A1').two).toEqual([20, 14]);
    for (const t of ['1', '3', '5']) { expect(term('main-30', t).awg).toEqual([10, 0]); expect(term('main-30', t).maxWires).toBe(1); }
  });
  it('knows a motor switch from a main switch', () => { for (const a of [40, 63]) expect(getPart(`disc-${a}`).p.ul508).toBe(true); for (const a of [30, 60]) { expect(getPart(`main-${a}`).p.ul508).toBeUndefined(); expect(getPart(`main-${a}`).name).toMatch(/UL 98/); } });
  it('starts derating where the sheets do', () => {
    const at = (id: string, t: number) => derateAt(getPart(id).p.derate, t);
    expect(at('psa-24-480', 40)).toBe(1); expect(at('psa-24-480', 50)).toBeLessThan(1); expect(at('ps-15', 60)).toBe(1); expect(at('ps-15', 70)).toBeCloseTo(0.75, 6); expect(at('ps-15', 71)).toBe(0); expect(derateAt(undefined, 200)).toBe(1);
  });
  it('says when a broken wire reads as zero', () => { const f = (id: string) => getPart(id).p.points[0].open; expect(f('c0-04thm')).toBe(0); expect(f('c0-04rtd')).toBe(850); });
  it('prices the parts the designer now reaches for', () => { for (const m of ['22013003', '22013006', 'PB1043', 'PBC23', 'SZ-HCE', '52000', '52519', 'GQ-25-24-D-1-3', 'GQ-15-24-D-1-3', 'CT-015-048-12-0', 'PSV5-15S', 'PSR-24-240', 'NA-411-1', '14070532']) expect(priceOf(m)?.usd, m).toBeGreaterThan(0); });
});

describe('panels saved before the check', () => {
  it('moves old terminal numbers to the right ones, once', () => {
    const p = EXAMPLES[0].make(), old: any = JSON.parse(JSON.stringify(p).replaceAll('K1:53', 'K1:13').replaceAll('K1:54', 'K1:14').replaceAll('ES1:1b', 'ES1:3').replaceAll('ES1:2b', 'ES1:4'));
    expect(JSON.stringify(old)).toContain('K1:13'); const now = refresh(old); expect(now).toEqual(p); expect(refresh(now)).toEqual(p);
  });
  it('leaves other parts with the same numbers alone', () => { const p: any = EXAMPLES[1].make(); const a = JSON.stringify(refresh(p)); expect(a).toBe(JSON.stringify(p)); expect(a).toContain('PB1:3'); });
});

import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
import { params as P, physics as X } from '../mill/physics.mjs';
import { CASE, BAR, PANEL, STACK, volume, job, caseLoop, CASE_GOALS, METALS } from '../mill/case.mjs';
test('physics still gives the mill twin\'s published stiffness', () => { const c = X.compliance({ frame: 'thin', stiff: 1 }, X.draw()); const k = Math.min(...['X', 'Y', 'Z'].map(a => 1 / c[a] / 1e3)); assert.ok(Math.abs(k - 12.42) < 0.02, k); });
test('the display, board and cell fit the case, and the bar holds it', () => {
  assert.ok(CASE.inW - PANEL.w > 0.8 && CASE.inL - PANEL.l > 0.8); assert.ok(CASE.winW > CASE.view + 4 && CASE.w - CASE.winW > 5 && CASE.l - CASE.winL > 5); assert.ok(BAR.L > CASE.lugs && BAR.W > CASE.w && BAR.H > CASE.h);
  const p = STACK.plates, thick = p.reduce((a, b) => a + b, 0) + STACK.seal, room = p[2] + p[3] + STACK.seal, need = Object.values(STACK.inside).reduce((a, b) => a + b, 0); assert.ok(Math.abs(thick - CASE.h) < 0.05, thick); assert.ok(room > need, `${room} vs ${need}`); assert.ok(p[1] >= STACK.window);
});
test('metal removed is the bar less the case', () => { const v = volume(); assert.ok(Math.abs(v.bar - v.kept - v.cut) < 1e-6 && v.kept > 6000 && v.kept < 17000); });
test('cutting power worked by hand: shearing the chip plus rubbing along the edge', () => {
  const M = METALS.steel, c = M.cuts.brisk, r = job({ metal: 'steel', cut: 'brisk' }), arc = Math.acos(1 - 2 * c.ae / c.D);      // radians of each turn a flute spends in metal
  const shear = M.kc[1] * r.mrr / 60e3, edge = M.ke[1] * M.flutes * c.ap * arc / (2 * Math.PI) * (M.vc / 60); assert.ok(Math.abs(r.power - shear - edge) < 0.02 * r.power, `${r.power} vs ${shear} + ${edge}`);
});
test('case loop ends with every goal met and breaks none on the way', () => { const o = caseLoop(), ok = (g, r) => g.max !== undefined ? r[g.k] <= g.max : r[g.k] >= g.min; let r = o.start.r; for (const s of o.steps) { for (const g of CASE_GOALS) if (ok(g, r)) assert.ok(ok(g, s.r)); r = s.r; } assert.ok(CASE_GOALS.every(g => ok(g, o.r))); });
test('the mill check and the CAD agree on the case', () => { const c = JSON.parse(readFileSync(new URL('../cad/out/checks.json', import.meta.url))); assert.equal(c.overlaps.length, 0); assert.equal(c.size_mm.wide, CASE.w); assert.equal(c.size_mm.long, CASE.l); assert.equal(c.size_mm.across_lugs, CASE.lugs); assert.ok(Math.abs(c.size_mm.thick - CASE.h) < 0.05); });

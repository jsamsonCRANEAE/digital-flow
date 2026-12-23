import { readFileSync, existsSync } from 'node:fs';
import * as THREE from 'three';
import { afterEach, describe, expect, it } from 'vitest';
import { BEFORE_POWER, BREATH, cue, INHALE, quiet, SEATED } from '../src/quiet/state';
import { dress, role } from '../src/quiet/skin';
import { app } from '../src/ui/store';
import { EXAMPLES } from '../src/projects';

afterEach(() => { quiet.close(); quiet.set(false); app.rec = null; });
const fresh = () => { app.open(EXAMPLES[0].make()); app.sim.mains.on = false; };

describe('the pause before power', () => {
  it('holds the mains until the person closes the switch', () => {
    fresh(); quiet.set(true); app.mains(); expect(app.sim.mains.on).toBe(false);
    const m = quiet.show; expect(m?.k).toBe('switch'); if (m?.k !== 'switch') return; expect(m.supply).toContain('208 V'); expect(m.findings).toContain('has not been run'); m.go(); expect(app.sim.mains.on).toBe(true);
  });
  it('never delays switching off', () => { fresh(); app.sim.mains.on = true; quiet.set(true); app.mains(); expect(app.sim.mains.on).toBe(false); expect(quiet.show).toBeNull(); });
  it('stays out of the way outside Quiet mode and while recording a test', () => {
    fresh(); app.mains(); expect(app.sim.mains.on).toBe(true); app.mains(); quiet.set(true); app.rec = { steps: [], t: 0 }; app.mains(); expect(app.sim.mains.on).toBe(true); expect(quiet.show).toBeNull();
  });
  it('covers clicking the supply in the panel too', () => { fresh(); quiet.set(true); app.act(app.pr.devs.find(d => d.part === 'mains')!.id, 'toggle'); expect(quiet.show?.k).toBe('switch'); expect(app.sim.mains.on).toBe(false); });
  it('says what the design check found', async () => { fresh(); await app.doReview(); quiet.set(true); app.mains(); expect(quiet.show?.k === 'switch' && quiet.show.findings).toMatch(/found (no|\d+) errors?\./); });
  it('keeps the four steps in order: clear, warn, unlock, look', () => { expect(BEFORE_POWER.map(s => /jumpers|warned|lock and tag|looked/.exec(s)?.[0])).toEqual(['jumpers', 'warned', 'lock and tag', 'looked']); });
});

describe('test results', () => {
  it('names the failing test and step', async () => {
    fresh(); quiet.set(true); const p = structuredClone(app.pr); p.tests = [{ id: 'a', name: 'Holds true', steps: [{ op: 'check', e: '1 > 0' }] }, { id: 'b', name: 'Cannot be', steps: [{ op: 'wait', s: 0.1 }, { op: 'check', e: '1 > 2' }] }] as typeof p.tests; app.open(p);
    await app.doTests(app.pr.tests); const m = quiet.show; expect(m?.k).toBe('result'); if (m?.k !== 'result') return;
    expect(m.list.map(x => x.pass)).toEqual([true, false]); expect(m.list[1].at).toMatch(/^Step 2, /); m.open('b'); expect([app.tab, app.testSel]).toEqual(['dryrun', 'b']);
  });
  it('does not interrupt a single quick run', async () => { fresh(); quiet.set(true); await app.doTests(app.pr.tests.slice(0, 1)); expect(quiet.show).toBeNull(); });
});

describe('the porcelain look', () => {
  const M = (color: string, metalness = 0, o = {}) => new THREE.MeshStandardMaterial({ color, metalness, ...o });
  it('leaves every colour that carries meaning alone', () => {
    for (const c of ['#c21a17', '#f2c413', '#dd7a1e', '#ffd23a']) expect(role(M(c))).toBe('keep');
    expect(role(M('#2a2d2f', 0, { emissive: '#27e06b' }))).toBe('keep'); expect(role(M('#cfd8dc', 0, { transparent: true }))).toBe('keep'); expect(role(M('#ffffff', 0, { map: new THREE.Texture() }))).toBe('keep');
  });
  it('turns bodies to glaze and metal to copper', () => { expect([role(M('#d6d9dc')), role(M('#23262a')), role(M('#8d9399', 0.8))]).toEqual(['glaze', 'cobalt', 'copper']); });
  it('leaves buttons and handles the colour an operator reads', () => { const b = new THREE.Mesh(new THREE.BufferGeometry(), M('#1f4f9e')), m = b.material; b.userData.act = 'press'; dress(b, true); expect(b.material).toBe(m); });
  it('comes off exactly as it went on, and never touches wires', () => {
    const g = new THREE.Group(), a = new THREE.Mesh(new THREE.BufferGeometry(), M('#d6d9dc')), w = new THREE.Mesh(new THREE.BufferGeometry(), M('#23262a')), m = [a.material, w.material]; w.userData.wire = 'W1'; g.add(a, w);
    dress(g, true); dress(g, true); expect(a.material).not.toBe(m[0]); expect(w.material).toBe(m[1]); dress(g, false); expect([a.material, w.material]).toEqual(m); expect(a.userData.plain).toBeUndefined();
  });
});

describe('the films', () => {
  /** Length in seconds from an MP4's movie header. */
  const secs = (f: string) => { const b = readFileSync(f), i = b.indexOf('mvhd') + 4; return b[i] ? Number(b.readBigUInt64BE(i + 24)) / b.readUInt32BE(i + 20) : b.readUInt32BE(i + 16) / b.readUInt32BE(i + 12); };
  it('cues the breath in time with the film', () => { expect([cue(0), cue(INHALE - 0.1), cue(INHALE + 0.1), cue(BREATH + 0.1)]).toEqual(['Breathe in', 'Breathe in', 'Breathe out', 'Breathe in']); expect(secs('public/quiet/breath.mp4')).toBeCloseTo(BREATH, 1); });
  it('has every film the page asks for, each small enough to load quickly', () => { for (const [n, s] of [['breath', 10], ['switch', 3], ['current', 4], ['mend', 4.58]] as const) { const f = `public/quiet/${n}.mp4`; expect(existsSync(f), n).toBe(true); expect(secs(f)).toBeCloseTo(s, 1); expect(readFileSync(f).length).toBeLessThan(6e6); } });
  it('seats the blade before the end', () => { expect(SEATED).toBeGreaterThan(0.5); expect(SEATED).toBeLessThan(1); });
});

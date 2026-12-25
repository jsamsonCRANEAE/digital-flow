import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { order, type Box, type Way } from '../../src/pad/jump';
import { onPage, steer } from '../../src/pad/steer';

const b = (x: number, y: number, w = 60, h = 30): Box => ({ x0: x, y0: y, x1: x + w, y1: y + h });
describe('where the D-pad goes', () => {
  it('goes to the neighbour each way in a grid, and can come back', () => { const g: Box[] = []; for (let r = 0; r < 4; r++) for (let c = 0; c < 5; c++) g.push(b(c * 80, r * 45)); const step = (i: number, w: Way) => { const o = g.map((_, k) => k).filter(k => k !== i); return o[order(g[i], w, o.map(k => g[k]))[0]]; }; expect(step(6, 'right')).toBe(7); expect(step(6, 'left')).toBe(5); expect(step(6, 'up')).toBe(1); expect(step(6, 'down')).toBe(11); for (let i = 0; i < 20; i++) if (i % 5 < 4) expect(step(step(i, 'right'), 'left')).toBe(i); });
  it('a row\'s own button beats a nearer one on another line', () => { const from = b(280, 610, 28, 24), far = b(834, 607, 120, 34), tab = b(340, 470, 110, 40); expect(order(from, 'right', [tab, far])[0]).toBe(1); });
  it('leaves out what is behind, and what lies wrapped round it', () => { expect(order(b(100, 100), 'right', [b(0, 100), b(100, 0), b(0, 90, 500, 60)])).toEqual([]); });
  it('a key under a wide one is reached, and the wide one from it', () => { const keys = [0, 1, 2, 3].map(i => b(i * 70, 0)), bar = b(0, 40, 270, 30); expect(order(keys[3], 'down', [bar])).toEqual([0]); expect(order(bar, 'up', keys).length).toBe(4); });
  it('prefers this part of the page to another as near', () => { expect(order(b(0, 0), 'down', [b(0, 60), b(0, 62)], [true, false])[0]).toBe(1); });
  it('nothing there is nothing', () => expect(order(b(0, 0), 'up', [])).toEqual([]));
});
describe('steering the view', () => {
  const make = () => { const cam = new THREE.PerspectiveCamera(40, 1.5, 0.1, 100); cam.position.set(0, 3, 10); const c = { target: new THREE.Vector3(0, 1, 0), minDistance: 2, maxDistance: 30, minPolarAngle: 0, maxPolarAngle: 1.5 }; cam.lookAt(c.target); cam.updateMatrixWorld(); return { cam, c }; }, no = { turn: 0, tilt: 0, slideX: 0, slideY: 0, near: 0 };
  it('turning keeps the distance and what is looked at', () => { const { cam, c } = make(), d = cam.position.distanceTo(c.target); steer(cam, c, { ...no, turn: 0.7, tilt: 0.2 }); expect(cam.position.distanceTo(c.target)).toBeCloseTo(d, 9); expect(c.target.toArray()).toEqual([0, 1, 0]); expect(cam.position.x).toBeLessThan(-1); });
  it('stops at the same limits a mouse does', () => { const { cam, c } = make(); for (let i = 0; i < 400; i++) steer(cam, c, { ...no, near: 0.1, tilt: -0.1 }); expect(cam.position.distanceTo(c.target)).toBeCloseTo(2, 6); expect(cam.position.y).toBeGreaterThan(c.target.y); for (let i = 0; i < 400; i++) steer(cam, c, { ...no, near: -0.1, tilt: 0.1 }); expect(cam.position.distanceTo(c.target)).toBeCloseTo(30, 6); expect(Number.isFinite(cam.position.x)).toBe(true); });
  it('sliding moves both together', () => { const { cam, c } = make(), a = cam.position.clone().sub(c.target); steer(cam, c, { ...no, slideX: 0.2, slideY: 0.1 }); expect(cam.position.clone().sub(c.target).distanceTo(a)).toBeLessThan(1e-9); expect(c.target.x).toBeGreaterThan(0); expect(c.target.y).toBeLessThan(1); });
  it('finds a point on the page, and none behind the camera', () => { const { cam, c } = make(), r = { left: 100, top: 50, width: 600, height: 400 } as DOMRect, m = onPage(c.target, cam, r, 'q')!; expect([Math.round(m.x), Math.round(m.y)]).toEqual([400, 250]); expect(onPage(new THREE.Vector3(0, 3, 20), cam, r, 'q')).toBeNull(); });
});

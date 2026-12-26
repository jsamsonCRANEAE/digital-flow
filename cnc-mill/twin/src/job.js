// Turns the part, the stock and the slider settings into operations, toolpaths and times.
// Op 10 frame: z = 0 on the boss top. Op 20 frame (part flipped about X): z = 0 on the finished back face, y mirrored.
import { PART, STOCK, FINISH, FLUTES, HAND, DRIVE, DRILL, MATERIALS } from './params.js';
import { stickOut, availTorque, effAe } from './physics.js';

const TAU = Math.PI * 2;
class Path {
  constructor(feed) { this.p = []; this.feed = feed; this.c = null; }
  to(x, y, z, cut = 1, k = 1) { if (this.c) this.p.push([...this.c, x, y, z, cut, cut ? this.feed * k : DRIVE.rapid]); this.c = [x, y, z]; return this; }
  over(x, y, z, zc, up = 0.5) { if (this.c) { this.to(this.c[0], this.c[1], zc, 0); this.to(x, y, zc, 0); } else this.c = [x, y, zc]; this.to(x, y, Math.min(zc, z + up), 0); return this.to(x, y, z, 1, 0.5); }
  arc(cx, cy, r, a0, a1, z0, z1 = z0, k = 1, inside) {
    const n = Math.max(6, Math.ceil(Math.abs(a1 - a0) * Math.max(r, 1) / 1.2));
    for (let i = 1; i <= n; i++) { const a = a0 + (a1 - a0) * i / n, x = cx + r * Math.cos(a), y = cy + r * Math.sin(a), on = !inside || inside(x, y); this.to(x, y, z0 + (z1 - z0) * i / n, on ? 1 : 0, k); }
    return this;
  }
}
// rounded rectangle as points, clockwise seen from above (climb cutting round the outside)
function rrect(hx, hy, r) {
  const o = []; r = Math.max(0.01, r); const n = Math.max(8, Math.ceil(r * 2));
  for (const [sx, sy, a] of [[1, 1, Math.PI / 2], [1, -1, 0], [-1, -1, -Math.PI / 2], [-1, 1, Math.PI]])
    for (let i = 0; i <= n; i++) { const t = a - i / n * Math.PI / 2; o.push([sx * (hx - r) + r * Math.cos(t), sy * (hy - r) + r * Math.sin(t)]); }
  return o;
}
const layers = (z0, z1, ap) => { const n = Math.max(1, Math.ceil((z0 - z1) / ap - 1e-6)); return Array.from({ length: n }, (_, i) => z0 + (z1 - z0) * (i + 1) / n); };

export function plan(set) {
  const { D, ap, ae, fz, rpm, mat } = set, R = D / 2, z = FLUTES[mat], P = PART, S = STOCK, al = FINISH.allow, hp = FINISH.helixPitch[mat], stick = stickOut(D, 21);
  const feed = rpm * z * fz, ff = feed * FINISH.fzShare, zc = S.above + FINISH.clear, zEnd = -(P.T + 1), ops = [];
  const mill = (id, name, phase, phys, f, draw, extra = {}) => { const p = new Path(f); draw(p); ops.push({ id, name, phase, kind: 'mill', D, z, rpm, stick, fz: f / rpm / z, moves: p.p, ...phys, ...extra }); };
  const hand = (id, name, phase, min, act, extra = {}) => ops.push({ id, name, phase, kind: 'hand', min, act, moves: [], ...extra });
  const T1 = `${D} mm end mill`, inStock = (x, y) => Math.abs(x) < S.L / 2 + R && Math.abs(y) < S.W / 2 + R;

  hand('material', 'Pick up the 6061 bar'.replace('6061', mat === 'alu' ? '6061' : '1018'), 'Material', HAND.material, 'material');
  hand('vise', 'Clamp the bar, 7 mm of grip', 'Load vise', HAND.vise, 'vise');
  hand('probe', 'Find the bar and set zero', 'Probe', HAND.probe, 'probe');
  hand('t1', `Fit the ${T1}, touch off its length`, 'Op 10', HAND.toolChange, 'tool', { tool: 'mill' });

  const zt = layers(S.above, 0, 0.13 * D);
  mill('face', 'Face the top', 'Op 10', { ap: S.above / zt.length, ae: 0.7 * D }, feed, p => { for (const zz of zt) {
    let y = S.W / 2 + R - 0.7 * D, d = 1; p.over(-S.L / 2 - R - 2, y, zz, zc, 1.5);
    for (;;) { p.to(d * (S.L / 2 + R + 1), y, zz); if (y < -S.W / 2 + 0.3 * D - R) break; y -= 0.7 * D; p.to(d * (S.L / 2 + R + 1), y, zz, 0); d = -d; } }
  });
  const zs = layers(0, -P.bossH, ap);
  mill('step', 'Rough round the boss', 'Op 10', { ap: P.bossH / zs.length, ae }, feed, p => {
    for (const zz of zs) {
      let r = Math.hypot(S.L / 2, S.W / 2) + R - ae; const rEnd = P.bossD / 2 + al + R; p.over(r * Math.cos(0.6), r * Math.sin(0.6), zz, zc, ap + 0.5);
      for (; ; r = Math.max(rEnd, r - ae)) { p.to(r * Math.cos(0.6), r * Math.sin(0.6), zz, 1); p.arc(0, 0, r, 0.6, 0.6 - TAU, zz, zz, 1, inStock); if (r <= rEnd) break; }
    }
  });
  const zp = layers(-P.bossH, zEnd, ap);
  mill('prof', 'Rough the outline', 'Op 10', { ap: (-P.bossH - zEnd) / zp.length, ae }, feed, p => {
    const m = Math.max((S.L - P.L) / 2, (S.W - P.W) / 2) + R, n = Math.max(1, Math.ceil((m - R - al) / ae));
    for (const zz of zp) for (let i = 1; i <= n; i++) { const o = R + al + (m - R - al) * (1 - i / n), q = rrect(P.L / 2 + o, P.W / 2 + o, P.corner + o); if (i === 1) p.over(q[0][0], q[0][1], zz, zc, ap + 0.5); for (const [x, y] of q) p.to(x, y, zz); p.to(...q[0], zz); }
  });
  // enclosed features: helix in, then open out with the step cut down so the cutter never wraps in more than ae
  const helix = (p, cx, cy, r, z0, z1) => { const n = Math.ceil((z0 - z1) / hp); p.over(cx + r, cy, z0, zc); p.arc(cx, cy, r, 0, n * TAU, z0, z1, 0.6); p.arc(cx, cy, r, 0, TAU, z1, z1, 0.6); };
  const rh = 0.3 * D, grow = (p, r, rEnd, zz, cx = 0, cy = 0) => { while (r < rEnd - 1e-6) { const Dw = 2 * (r + R), s = Math.max(0.12, ae * Math.max(0.12, 1 - D / (Dw + 2 * ae))); r = Math.min(rEnd, r + s); p.to(cx + r, cy, zz); p.arc(cx, cy, r, 0, TAU, zz); } };
  mill('bhx', 'Spiral down through the centre', 'Op 10', { ap: hp, ae: D, curve: 0 }, feed, p => helix(p, 0, 0, rh, 0, zEnd));
  const z1 = layers(0, -P.boreDepth, ap), z2 = layers(-P.boreDepth, zEnd, ap);
  mill('bore', 'Rough both bores', 'Op 10', { ap: P.boreDepth / z1.length, ae }, feed, p => {
    for (const [ls, Dw] of [[z1, P.boreD], [z2, P.thruD]]) for (const zz of ls) { p.over(rh, 0, zz, zc); grow(p, rh, Dw / 2 - R - al, zz); p.to(0, 0, zz, 0); }
  });
  const zk = layers(-P.bossH, -P.bossH - P.pocketDepth, ap), rk = P.pocketW / 2 - al - R, half = P.pocketL / 2 - P.pocketW / 2;
  mill('phx', 'Spiral into both pockets', 'Op 10', { ap: hp, ae: D }, feed, p => { for (const s of [-1, 1]) helix(p, s * P.pocketX, -half, Math.min(rh, rk), -P.bossH, -P.bossH - P.pocketDepth); });
  mill('pock', 'Clear both pockets in small loops', 'Op 10', { ap: P.pocketDepth / zk.length, ae }, feed, p => {
    const st = Math.max(0.12, ae * Math.max(0.12, 1 - D / (P.pocketW - 2 * al))), n = Math.ceil(2 * half / st);
    for (const s of [-1, 1]) for (const zz of zk) { const r0 = Math.min(rh, rk); p.over(s * P.pocketX + r0, -half, zz, zc); grow(p, r0, rk, zz, s * P.pocketX, -half); for (let i = 0; i <= n; i++) { const y = -half + 2 * half * i / n; p.to(s * P.pocketX + rk, y, zz); p.arc(s * P.pocketX, y, rk, 0, TAU, zz); } }
  });
  const passes = set.spring ? 2 : 1, slot = (cx, r, hl) => { const q = []; for (let i = 0; i <= 16; i++) { const a = i / 16 * Math.PI; q.push([cx + r * Math.cos(a), hl + r * Math.sin(a)]); } for (let i = 0; i <= 16; i++) { const a = Math.PI + i / 16 * Math.PI; q.push([cx + r * Math.cos(a), -hl + r * Math.sin(a)]); } return q; };
  const ring = (id, name, wall, curve, f) => mill(id, name, 'Op 10', { ap: wall, ae: al, curve, finish: true }, ff, p => { for (let i = 0; i < passes; i++) f(p); });
  ring('fboss', 'Finish the boss', P.bossH, 1 / P.bossD, p => { const r = P.bossD / 2 + R; p.over(r + 1, 0, -P.bossH, zc); p.to(r, 0, -P.bossH); p.arc(0, 0, r, 0, -TAU, -P.bossH); });
  ring('fprof', 'Finish the outline', -P.bossH - zEnd, 0, p => { const q = rrect(P.L / 2 + R, P.W / 2 + R, P.corner + R); p.over(q[0][0] + 1, q[0][1] + 1, zEnd, zc); for (const [x, y] of q) p.to(x, y, zEnd); p.to(...q[0], zEnd); });
  ring('fthru', 'Finish the through bore', -P.boreDepth - zEnd, -1 / P.thruD, p => { const r = P.thruD / 2 - R; p.over(r - 1, 0, zEnd, zc); p.to(r, 0, zEnd); p.arc(0, 0, r, 0, TAU, zEnd); });
  ring('fbore', 'Finish the bearing bore', P.boreDepth, -1 / P.boreD, p => { const r = P.boreD / 2 - R; p.over(r - 1, 0, -P.boreDepth, zc); p.to(r, 0, -P.boreDepth); p.arc(0, 0, r, 0, TAU, -P.boreDepth); });
  if (set.gauge) { hand('gauge', 'Gauge the bore, correct the program', 'Op 10', HAND.gauge, 'gauge'); ring('fbore2', 'Re-cut the bearing bore to size', P.boreDepth, -1 / P.boreD, p => { const r = P.boreD / 2 - R; p.over(r - 1, 0, -P.boreDepth, zc); p.to(r, 0, -P.boreDepth); p.arc(0, 0, r, 0, TAU, -P.boreDepth); }); }
  ring('fpock', 'Finish the pockets', P.pocketDepth, -1 / P.pocketW, p => { for (const s of [-1, 1]) { const q = slot(s * P.pocketX, P.pocketW / 2 - R, half), zz = -P.bossH - P.pocketDepth; p.over(q[0][0] - 0.8, q[0][1], zz, zc); for (const [x, y] of q) p.to(x, y, zz); p.to(...q[0], zz); } });

  // holes: drill if the spindle has the torque, otherwise spiral them out with a small end mill
  const dr = DRILL.rpm[mat], f = DRILL.fr[mat], Tq = c => c * f * P.holeD ** 2 / 8 / 1e3, holes = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [a * P.holeX, b * P.holeY]);
  const kcMid = mat === 'alu' ? 800 : 2000, canDrill = Tq(kcMid) < DRILL.useBelow * availTorque(set.spin, dr);
  hand('t2', canDrill ? 'Fit the 6.6 mm drill, touch off' : 'Fit a 5 mm end mill for the holes', 'Op 10', HAND.toolChange, 'tool', { tool: canDrill ? 'drill' : 'small', D: canDrill ? P.holeD : DRILL.spareD });
  if (canDrill) { const p = new Path(dr * f); for (const [x, y] of holes) { p.over(x, y, -P.bossH + 0.5, zc); p.to(x, y, zEnd - 1.6); p.to(x, y, zc, 0); }
    ops.push({ id: 'drill', name: 'Drill the four holes', phase: 'Op 10', kind: 'drill', D: P.holeD, rpm: dr, fr: f, moves: p.p, ap: 0, ae: 0, z: 2, stick: 45 }); }
  else { const d = DRILL.spareD, p = new Path(feed * 0.8); for (const [x, y] of holes) { const r = (P.holeD - d) / 2; p.over(x + r, y, -P.bossH, zc); const n = Math.ceil((-P.bossH - zEnd + 0.6) / 0.25); p.arc(x, y, r, 0, n * TAU, -P.bossH, zEnd - 0.6, 0.6); }
    ops.push({ id: 'drill', name: 'Spiral out the four holes', phase: 'Op 10', kind: 'mill', D: d, z, rpm, stick: stickOut(d, 16), fz: fz * 0.8 * 0.6, ap: 0.25, ae: d, moves: p.p }); }

  hand('flip', 'Flip the part onto its boss, clamp', 'Flip part', HAND.flip, 'flip');
  hand('probe2', 'Touch the parallels to set the height', 'Op 20', HAND.probe, 'height');
  hand('t3', `Refit the ${T1}, touch off`, 'Op 20', HAND.toolChange, 'tool', { tool: 'mill' });
  const top = S.below, zf = layers(top, FINISH.faceAllow, ap), zc2 = top + FINISH.clear;
  const spiralIn = (p, step, zz) => { let hx = S.L / 2 + R - step, hy = S.W / 2 + R - step, first = true; for (;;) { const q = rrect(Math.max(hx, 0.02), Math.max(hy, 0.02), Math.min(3, Math.max(0.01, Math.min(hx, hy)))); if (first) p.over(q[0][0], q[0][1], zz, zc2, ap + 0.5); first = false; for (const [x, y] of q) p.to(x, y, zz); p.to(...q[0], zz); if (Math.min(hx, hy) <= 0.02) break; hx -= step; hy -= step; } };
  mill('stub', 'Mill off the clamped stub', 'Op 20', { ap: (top - FINISH.faceAllow) / zf.length, ae }, feed, p => { for (const zz of zf) spiralIn(p, ae, zz); });
  mill('fback', 'Finish the back face', 'Op 20', { ap: FINISH.faceAllow, ae: 0.6 * D, finish: true }, ff, p => spiralIn(p, 0.6 * D, 0));
  if (D < P.cboreD - 0.5) { hand('probe3', 'Find the centre of the through bore', 'Op 20', HAND.toolChange + HAND.probe, 'borefind'); hand('t4', `Refit the ${T1}, touch off`, 'Op 20', HAND.toolChange, 'tool', { tool: 'mill' }); }
  if (D < P.cboreD - 0.5) mill('cb', 'Counterbore the four holes', 'Op 20', { ap: hp, ae: Math.min(D, P.cboreD / 2) }, feed, p => { const r = P.cboreD / 2 - R; for (const [x, y] of holes) { p.over(x + r, y, 0, zc2); const n = Math.ceil(P.cboreDepth / hp); p.arc(x, y, r, 0, n * TAU, 0, -P.cboreDepth, 0.6); p.arc(x, y, r, 0, TAU, -P.cboreDepth, -P.cboreDepth, 0.6); } });
  hand('inspect', 'Measure it against the drawing', 'Inspect', HAND.inspect, 'inspect');

  // flatten to timed segments: x0 y0 z0 x1 y1 z1 cut t0 t1 (seconds)
  let t = 0; for (const o of ops) { o.t0 = t; if (o.kind === 'hand') { t += o.min * 60; o.segs = null; } else { const s = new Float64Array(o.moves.length * 9); let cutT = 0; o.moves.forEach((m, i) => { const L = Math.hypot(m[3] - m[0], m[4] - m[1], m[5] - m[2]), dt = L / m[7] * 60; s.set([m[0], m[1], m[2], m[3], m[4], m[5], m[6], t, t + dt], i * 9); t += dt; if (m[6]) cutT += dt; }); o.segs = s; o.cutT = cutT; } delete o.moves; o.t1 = t; }
  return { ops, total: t, stick, canDrill, feed, holes };
}

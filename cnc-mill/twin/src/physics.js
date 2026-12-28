// Stiffness, force, power, chatter and size-error model. Stiffness is a line for line port of
// ../engineering/sizing.py; test/physics.test.mjs runs the Python and compares.
import { INPUTS, SPINDLES, DRIVE, CARBIDE, MATERIALS, FRAMES } from './params.js';

const E_ST = 205e3, G_ST = 79e3, PI = Math.PI;
export const series = (...k) => 1 / k.reduce((s, x) => s + 1 / x, 0);
const tube = (b, t) => { const bi = b - 2 * t; return [(b ** 4 - bi ** 4) / 12, t * (b - t) ** 3]; };

// One stout column on a bed, X table on a Y saddle: the layout of the Taig and most small mills.
// h = how far the head's slide sits above the tool tip, H = height of that slide above the column foot, reach = spindle to column centre
function columnMill(g, kBlock, joint, kSpindle, kSupport, kNut) {
  const [I, J] = tube(g.col_b, g.col_t), EI = E_ST * I, H = g.col_h, h = g.z_over, r = g.reach, kx4 = 4 * kBlock, tilt = (arm, s) => 4 * kBlock * (s / 2) ** 2 / arm ** 2;
  const kS = (len, root) => series(E_ST * PI / 4 * (root || g.screw_root) ** 2 / len, kSupport, kNut);
  // push F at the tool = F at the slide plus a moment -F h: deflection at the tool, slope included
  const bend = (H ** 3 / 3 - h * H * H / 2 - h * (H * H / 2 - h * H)) / EI, c = {
    Y: { 'Column bending': bend, 'Rail blocks': 2 / kx4 + 1 / tilt(h, g.z_block_s) + 1 / tilt(g.part_h, g.x_rail_s) , 'Ball screw': 1 / kS(g.y_screw_L) },
    X: { 'Column bending': bend, 'Column twist': r * r * H / (G_ST * J), 'Rail blocks': 2 / kx4 + 1 / tilt(h, g.z_block_s) + 1 / tilt(g.rail_out, g.z_rail_s) + 1 / tilt(g.part_h + g.saddle, g.y_rail_s), 'Ball screw': 1 / kS(g.x_screw_L) },
    Z: { 'Column bending': r * r * H / EI, 'Rail blocks': 2 / kx4 + 1 / tilt(g.rail_out, g.z_block_s), 'Ball screw': 1 / kS(g.z_screw_L, g.z_root) },
  };
  for (const a in c) { c[a]['Bolted joints'] = joint + joint * (g.foot ?? 1); if (a !== 'Z') c[a]['Spindle bearings'] = 1 / kSpindle; }     // the foot counts as one more joint
  return c;
}
export function machine(g, kBlock, joint, kSpindle, kSupport, kNut) {
  if (g.kind === 'column') return columnMill(g, kBlock, joint, kSpindle, kSupport, kNut);
  const [Ib, Jb] = tube(g.bridge_b, g.bridge_t), [Ic] = tube(g.col_b, g.col_t);
  const L = g.span, H = g.col_h, h = g.tip_drop, As = PI / 4 * g.screw_root ** 2;
  // Optional fields (the 3D design fills them in; the sizing sheet lumps them): a length per screw, a thinner Z screw,
  // rail_out = tool axis to rail face, yaw = the same lever turning the X carriage when the tool is pushed sideways
  const kS = (len, root) => series(E_ST * (root ? PI / 4 * root ** 2 : As) / (len || g.screw_L), kSupport, kNut), kx4 = 4 * kBlock, out = g.rail_out || g.tip_out;
  const tilt = (arm, s) => 4 * kBlock * (s / 2) ** 2 / arm ** 2;
  const c = {
    Y: {
      'Bridge bending': L ** 3 / (192 * E_ST * Ib),
      'Bridge twist': h ** 2 * L / (4 * G_ST * Jb),
      'Columns': H ** 3 / (3 * E_ST * 2 * Ic),
      'Rail blocks': 1 / kx4 + 1 / tilt(h, g.x_rail_s) + 1 / kx4 + 1 / tilt(g.z_over, g.z_block_s),
      'Ball screw': 1 / kS(g.y_screw_L),
    },
    X: {
      'Columns': H ** 3 / (24 * E_ST * Ic),
      'Rail blocks': 1 / tilt(h, g.x_block_s) + 1 / kx4 + 1 / tilt(g.z_over, g.z_block_s) + 1 / kx4 + 1 / tilt(g.part_h, g.y_rail_s) + (g.yaw ? 1 / tilt(g.yaw, g.x_block_s) : 0),
      'Ball screw': 1 / kS(g.x_screw_L),
    },
    Z: {
      'Bridge bending': L ** 3 / (192 * E_ST * Ib),
      'Bridge twist': g.tip_out ** 2 * L / (4 * G_ST * Jb),
      'Rail blocks': 1 / kx4 + 1 / tilt(out, g.x_rail_s) + 1 / kx4,
      'Ball screw': 1 / kS(g.z_screw_L, g.z_root),
    },
  };
  for (const a in c) { c[a]['Bolted joints'] = joint; if (a !== 'Z') c[a]['Spindle bearings'] = 1 / kSpindle; }
  return c;
}
export const sum = o => Object.values(o).reduce((s, x) => s + x, 0);
export const toolK = (d, stick) => 3 * CARBIDE.E * (PI * (CARBIDE.core * d) ** 4 / 64) / stick ** 3;
export const stickOut = (d, wall = 0) => Math.max(2.8 * d + 3, wall + 3);

// One full set of machine inputs, either the mid values or one random draw
export function draw(rnd) {
  const v = {};
  for (const k in INPUTS) { const i = INPUTS[k]; v[k] = rnd ? i.lo + (i.hi - i.lo) * rnd() : i.mid; }
  return v;
}
export function rng(seed) { return () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// Tool-to-table compliance in mm/N, with the stiffness slider applied to the machine, not the cutter
export function compliance(set, v) {
  const g = FRAMES[set.frame], c = machine(g, v.k_block * 1e3, 1 / (v.joint * (g.joint_scale || 1) * 1e3), v.k_spindle * 1e3, v.k_support * 1e3, v.k_nut * 1e3);
  const f = 1 / set.stiff, parts = {};
  for (const a in c) { parts[a] = {}; for (const n in c[a]) parts[a][n] = c[a][n] * f; }
  return { parts, X: sum(parts.X), Y: sum(parts.Y), Z: sum(parts.Z), spin: f / (v.k_spindle * 1e3) };
}

// ---- Milling forces: each flute cut into thin slices, climb milling, exit at the finished wall ----
// curve = +1/diameter for an outside arc, -1/diameter for an inside arc (bores wrap the cutter in more metal)
export const effAe = (D, ae, curve) => Math.min(D, ae / Math.max(0.15, 1 + D * curve));
// Returns forces per unit of kc and of ke, so uncertainty runs can recombine them without re-simulating.
export function forces(D, z, ap, ae, fz, helix = 38, NA = 180) {
  const R = D / 2, fst = PI - Math.acos(Math.max(-1, 1 - 2 * ae / D)), pitch = 2 * PI / z, nz = Math.max(4, Math.min(28, Math.ceil(ap / 0.6))), dz = ap / nz;
  const lag = Math.tan(helix * PI / 180) / R, o = [];
  // each entry: [T_c, T_e, Nwall_tc, Nwall_te, Nwall_rc, Nwall_re, Feed_tc, Feed_te, Feed_rc, Feed_re, areaOnly]
  for (let i = 0; i < NA; i++) {
    const s = new Float64Array(10);
    for (let k = 0; k < z; k++) for (let j = 0; j < nz; j++) {
      let p = (i / NA * pitch + k * pitch - lag * (j + 0.5) * dz) % (2 * PI); if (p < 0) p += 2 * PI;
      if (p <= fst || p >= PI) continue;
      const h = fz * Math.sin(p), sn = Math.sin(p), cs = Math.cos(p), a = h * dz;
      s[0] += a; s[1] += dz;
      // force on the cutter: -(t Ft + n Fr), with n = (sin, cos), t = (cos, -sin); wall side is y = -R at p = PI
      s[2] += a * sn; s[3] += dz * sn; s[4] -= a * cs; s[5] -= dz * cs;
      s[6] -= a * cs; s[7] -= dz * cs; s[8] -= a * sn; s[9] -= dz * sn;
    }
    o.push(s);
  }
  const mean = new Float64Array(10); for (const s of o) for (let q = 0; q < 10; q++) mean[q] += s[q] / NA;
  // Wall is generated by the slice that is at exit (p = PI) at each instant; collect the force at those instants
  const genPhase = [];
  for (let j = 0; j < nz; j++) { const a = (PI + lag * (j + 0.5) * dz) / pitch; genPhase.push(a - Math.floor(a)); }
  return { D, z, ap, ae, fz, fst, inst: o, mean, genPhase };
}
const wall = (s, kc, ke, kr) => kc * s[2] + ke * s[3] + kr * (kc * s[4] + ke * s[5]);     // + pushes the cutter off the wall
const feedF = (s, kc, ke, kr) => kc * s[6] + ke * s[7] + kr * (kc * s[8] + ke * s[9]);

export function availTorque(spin, rpm) { const s = SPINDLES[spin]; return s.P / (2 * PI * s.baseHz) * Math.min(1, rpm / s.weakBelow); }
export function thrust(feed) {
  const r = feed / DRIVE.lead, t = DRIVE.torque; let T = t.at(-1)[1];
  for (let i = 1; i < t.length; i++) if (r <= t[i][0]) { const u = (r - t[i - 1][0]) / (t[i][0] - t[i - 1][0]); T = t[i - 1][1] + u * (t[i][1] - t[i - 1][1]); break; }
  if (r > t.at(-1)[0]) T *= t.at(-1)[0] / r;
  return 2 * PI * DRIVE.eff * T / (DRIVE.lead / 1e3);
}

// ---- How the tool tip moves when shaken: three modes in series, whose static sum equals the stiffness above ----
export const cx = { mul: (a, b) => [a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]], add: (a, b) => [a[0] + b[0], a[1] + b[1]], sc: (a, s) => [a[0] * s, a[1] * s],
  inv: a => { const m = a[0] * a[0] + a[1] * a[1]; return [a[0] / m, -a[1] / m]; }, sqrt: a => { const m = Math.hypot(...a), r = Math.sqrt((m + a[0]) / 2), i = Math.sqrt(Math.max(0, (m - a[0]) / 2)); return [r, a[1] < 0 ? -i : i]; } };
export function modes(set, v, D, stick) {
  const c = compliance(set, v), kt = toolK(D, stick), d = CARBIDE.core * D, A = PI * d * d / 4, I = PI * d ** 4 / 64;
  const ideal = 0.56 * Math.sqrt(CARBIDE.E * 1e3 * I / (CARBIDE.rho * A * stick ** 4));       // N/mm2 -> kg/(mm s2)
  const zf = set.filled ? v.z_filled : v.z_empty, fr = a => Math.sqrt(1 / (c[a] - c.spin) * 1e3 / v.m_frame) / (2 * PI);
  const m = a => [[c[a] - c.spin, fr(a), zf, 'frame'], [c.spin, v.f_spin, v.z_spin, 'spindle'], [1 / kt, ideal * v.f_tool, v.z_tool, 'cutter']];
  return { x: m('X'), y: m('Y') };
}
export const frf = (ms, f) => ms.reduce((g, [c, fn, z]) => { const r = f / fn; return cx.add(g, cx.sc(cx.inv([1 - r * r, 2 * z * r]), c)); }, [0, 0]);
// ---- Size error of a finished wall, dynamics included ----
// The wall force repeats every tooth. Split it into harmonics, pass each through the machine's response, and read the
// cutter's position at the instants it generates the wall. Harmonic 0 is the steady push.
const NH = 24;
export function wallHarmonics(F) {
  const N = F.inst.length, H = [];
  for (let h = 0; h <= NH; h++) {
    let gr = 0, gi = 0; for (const a of F.genPhase) { gr += Math.cos(2 * PI * h * a) / F.genPhase.length; gi += Math.sin(2 * PI * h * a) / F.genPhase.length; }
    const row = []; for (let q = 2; q < 10; q++) { let r = 0, i = 0; for (let n = 0; n < N; n++) { const w = F.inst[n][q], t = -2 * PI * h * n / N; r += w * Math.cos(t) / N; i += w * Math.sin(t) / N; } row.push([r * (h ? 2 : 1), i * (h ? 2 : 1)]); }
    H.push({ g: [gr, gi], c: row });
  }
  return H;
}
export const dynGains = (ms, ft) => Array.from({ length: NH + 1 }, (_, h) => h ? frf(ms, h * ft) : [ms.reduce((s, m) => s + m[0], 0), 0]);
export const wallErrFrom = (H, G, kc, ke, kr) => { let e = 0; for (let h = 0; h <= NH; h++) { const c = H[h].c, r = kc * (c[0][0] + kr * c[2][0]) + ke * (c[1][0] + kr * c[3][0]), i = kc * (c[0][1] + kr * c[2][1]) + ke * (c[1][1] + kr * c[3][1]); const p = cx.mul(cx.mul([r, i], G[h]), H[h].g); e += p[0]; } return e; };
function trace(H, G, kc, ke, kr, off, n = 90) {     // cutter position through one tooth period; off = 0 wall direction, 4 feed direction
  const o = new Float64Array(n); for (let h = 0; h <= NH; h++) { const c = H[h].c, r = kc * (c[off][0] + kr * c[off + 2][0]) + ke * (c[off + 1][0] + kr * c[off + 3][0]), i = kc * (c[off][1] + kr * c[off + 2][1]) + ke * (c[off + 1][1] + kr * c[off + 3][1]), p = cx.mul([r, i], G[h]); for (let k = 0; k < n; k++) { const t = 2 * PI * h * k / n; o[k] += p[0] * Math.cos(t) - p[1] * Math.sin(t); } }
  return o;
}

// ---- Chatter by stepping through time: the cutter re-cuts the waves its last tooth left. Slower than the formula
// above but it also catches the period-doubling kind that light cuts suffer, and it gives the size of the vibration.
export function shake({ ms, z, D, ap, ae, fz, rpm, kc, kr, pd = 0, teeth = 200, res = 34 }) {
  const fmax = Math.max(...ms.x.map(m => m[1])), sp = Math.ceil(60 / (rpm * z) * fmax * res), dt = 60 / (rpm * z) / sp, fst = PI - Math.acos(Math.max(-1, 1 - 2 * ae / D)), N = sp * z;
  const mk = a => a.map(([c, f, zt]) => ({ w2c: (2 * PI * f) ** 2 * c, w2: (2 * PI * f) ** 2, d: 2 * zt * 2 * PI * f, q: 0, v: 0 })), X = mk(ms.x), Y = mk(ms.y), S = new Float64Array(N), sn = new Float64Array(N), cs = new Float64Array(N), on = new Uint8Array(N);
  for (let a = 0; a < N; a++) { const p = (a + 0.5) / N * 2 * PI; sn[a] = Math.sin(p); cs[a] = Math.cos(p); on[a] = p >= fst && p < PI ? 1 : 0; }
  const ex = Math.floor(N / 2) - 1, out = [], rub = pd * 1e5 * ap * 1e-3 / (PI * D * rpm / 60e3) * 1e-3; let x = 0, y = 0, vx = 0, vy = 0;
  for (let i = 0, n = teeth * sp; i < n; i++) {
    let Fx = 0, Fy = 0;
    for (let k = 0; k < z; k++) {
      const a = (i + k * sp) % N; if (!on[a]) continue; const s = sn[a], c = cs[a], u = x * s + y * c, h = fz * s + u - S[a];
      if (h > 0) { const Ft = kc * ap * h, Fp = rub * (vx * s + vy * c); Fx -= Ft * (c + kr * s) + Fp * s; Fy -= Ft * (kr * c - s) + Fp * c; S[a] = u; } else S[a] -= fz * s;
      if (a === ex) out.push(y);
    }
    x = y = vx = vy = 0;
    for (const m of X) { m.v = (m.v + dt * (m.w2c * Fx - m.w2 * m.q)) / (1 + dt * m.d); m.q += dt * m.v; x += m.q; vx += m.v; }
    for (const m of Y) { m.v = (m.v + dt * (m.w2c * Fy - m.w2 * m.q)) / (1 + dt * m.d); m.q += dt * m.v; y += m.q; vy += m.v; }
    if (!(Math.abs(y) < 5)) return 1;
  }
  const L = out.slice(-50); return (Math.max(...L) - Math.min(...L)) / 2;       // mm, tooth-to-tooth wobble of the wall
}
export const SHAKY = 0.0015;
export function limitByTime(o, steps = 8) { let lo = 0.05, hi = 45; for (let i = 0; i < steps; i++) { const m = Math.sqrt(lo * hi); shake({ ...o, ap: m }) > SHAKY ? hi = m : lo = m; } return Math.sqrt(lo * hi); }

// ---- One cutting operation at one set of inputs: what the gauges show ----
export function cut(set, v, o) {
  const m = MATERIALS[set.mat], kc = v[m.kc], ke = v[m.ke], kr = v.kr, z = o.z, stick = o.stick, R = o.D / 2, feed = o.rpm * z * o.fz;
  const F = forces(o.D, z, o.ap, effAe(o.D, o.ae, o.curve || 0), o.fz), c = compliance(set, v), ms = modes(set, v, o.D, stick), ft = o.rpm * z / 60;
  let Tpk = 0, Fpk = 0; for (const s of F.inst) { Tpk = Math.max(Tpk, (kc * s[0] + ke * s[1]) * R / 1e3); Fpk = Math.max(Fpk, Math.hypot(wall(s, kc, ke, kr), feedF(s, kc, ke, kr))); }
  const T = (kc * F.mean[0] + ke * F.mean[1]) * R / 1e3, P = T * 2 * PI * o.rpm / 60, Fz = v.ka * (kc * F.mean[0] + ke * F.mean[1]) * 1, f0 = feedF(F.mean, kc, ke, kr);
  const H = wallHarmonics(F), GY = dynGains(ms.y, ft), GX = dynGains(ms.x, ft), ty = trace(H, GY, kc, ke, kr, 0), tx = trace(H, GX, kc, ke, kr, 4);
  let dpk = 0; for (let i = 0; i < ty.length; i++) dpk = Math.max(dpk, Math.hypot(tx[i], ty[i]));
  let e = 0, hi = -1e9, lo = 1e9; for (const a of F.genPhase) { const d = ty[Math.floor(a * ty.length) % ty.length]; e += d / F.genPhase.length; hi = Math.max(hi, d); lo = Math.min(lo, d); }
  return { feed, T, Tpk, Tav: availTorque(set.spin, o.rpm), P, Pav: v[SPINDLES[set.spin].shaft], Fpk, feedForce: Math.abs(f0), thrust: thrust(feed), dpk, Fz, lift: Fz * c.Z, wallErr: e, taper: hi - lo, bend: Fpk * (stick - o.ap / 2) / (PI * (CARBIDE.core * o.D) ** 3 / 32), mrr: o.ap * o.ae * feed / 1e3, F, H, ms, kc, ke, kr, pd: v[m.pd] };
}
export function drillCut(set, v, o) {
  const m = MATERIALS[set.mat], T = v[m.kc] * o.fr * o.D ** 2 / 8 / 1e3, th = 0.6 * v[m.kc] * o.fr * o.D / 2, c = compliance(set, v);
  return { feed: o.rpm * o.fr, T, Tav: availTorque(set.spin, o.rpm), P: T * 2 * PI * o.rpm / 60, Pav: v[SPINDLES[set.spin].shaft], Fpk: th, feedForce: th, thrust: thrust(o.rpm * o.fr), dpk: th * c.Z, lift: th * c.Z, wallErr: 0, taper: 0, bend: 0, mrr: PI / 4 * o.D ** 2 * o.rpm * o.fr / 1e3 };
}

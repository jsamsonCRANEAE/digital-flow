// Second opinion on chatter: the zeroth-order milling stability formula (Altintas and Budak), used only by the tests.
// With clearance-face rubbing added as extra damping it reads low, so it is a cautious bound there.
import { cx, frf } from '../src/physics.js';
const PI = Math.PI;
// Rubbing on the clearance face adds damping that grows with depth and falls with cutting speed (Tyler and Schmitz form).
function rubbed(ms, z, fst, C, ap, D, rpm) {
  if (!C) return ms; const v = PI * D * rpm / 60e3, k = C * 1e5 * ap * 1e-3 / v * 1e-3, n = z / (2 * PI), w = PI - fst, s2 = Math.sin(2 * fst) / 4, cc = w / 2 - s2, ss = w / 2 + s2;   // N s/mm
  const f = (a, q) => a.map(([c, fn, zt, nm]) => [c, fn, zt + k * n * q * c * 2 * PI * fn / 2, nm]); return { x: f(ms.x, ss), y: f(ms.y, cc) };
}
export function chatterLimitR(ms, z, fst, kc, kr, rpm, C, D) {     // depth at which the depth-dependent damping no longer keeps up
  let lo = 0.05, hi = 60; for (let i = 0; i < 9; i++) { const m = Math.sqrt(lo * hi); chatterLimit(rubbed(ms, z, fst, C, m, D, rpm), z, fst, kc, kr, rpm).ap > m ? lo = m : hi = m; } return Math.sqrt(lo * hi);
}
export function chatterLimit(ms, z, fst, kc, kr, rpm) {
  const P = p => [0.5 * (Math.cos(2 * p) - 2 * kr * p + kr * Math.sin(2 * p)), 0.5 * (-Math.sin(2 * p) - 2 * p + kr * Math.cos(2 * p)), 0.5 * (-Math.sin(2 * p) + 2 * p + kr * Math.cos(2 * p)), 0.5 * (-Math.cos(2 * p) - 2 * kr * p - kr * Math.sin(2 * p))];
  const e = P(PI), s = P(fst), [xx, xy, yx, yy] = e.map((q, i) => q - s[i]), det = xx * yy - xy * yx, T = 60 / (rpm * z);
  let best = { ap: 1e3, f: 0, mode: '' };
  const prev = [null, null];
  const all = [...ms.x, ...ms.y];
  // frequency grid concentrated around each mode, where chatter can live
  const F = [], top = Math.max(...all.map(m => m[1])) * 1.5; for (let f = 20; f < top; f *= 1.02) F.push(f);
  for (const [, fn] of all) for (let i = 0; i <= 90; i++) F.push(fn * (0.97 + 0.0035 * i));
  F.sort((a, b) => a - b); let last = null;
  for (const f of F) {
    const gx = frf(ms.x, f), gy = frf(ms.y, f), a0 = cx.sc(cx.mul(gx, gy), det), a1 = cx.add(cx.sc(gx, xx), cx.sc(gy, yy));
    let q = cx.sqrt(cx.add(cx.mul(a1, a1), cx.sc(a0, -4))); const i2 = cx.inv(cx.sc(a0, 2));
    if (last && q[0] * last[0] + q[1] * last[1] < 0) q = cx.sc(q, -1); last = q;      // follow the same root from step to step
    [1, -1].forEach((sg, r) => {
      const L = cx.sc(cx.mul(cx.add(a1, cx.sc(q, sg)), i2), -1), kap = L[1] / L[0], lim = -2 * PI * L[0] / (z * kc) * (1 + kap * kap);
      const eps = PI - 2 * Math.atan(kap), k = f * T - eps / (2 * PI), p = prev[r];
      if (p && Math.floor(k) !== Math.floor(p.k) && Math.abs(k - p.k) < 0.8 && Math.max(k, p.k) >= 0 && lim > 0 && p.lim > 0) {
        const u = Math.max(lim, p.lim); if (u < best.ap) best = { ap: u, f, mode: all.reduce((b, m) => Math.abs(m[1] - f) < Math.abs(b[1] - f) ? m : b)[3] };
      }
      prev[r] = { k, lim };
    });
  }
  return best;
}


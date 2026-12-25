/** Which control the D-pad goes to next. Plain rectangles in, an order out. */
export interface Box { x0: number; y0: number; x1: number; y1: number }
export type Way = 'up' | 'down' | 'left' | 'right';
/** Best first. A thing in line with where you are beats a nearer one off to the side, above all along a row; things behind you are left out. `apart` marks those in another part of the page, which cost a little more to go to. */
export function order(from: Box, way: Way, to: Box[], apart: boolean[] = []): number[] {
  const flat = way === 'left' || way === 'right', sign = way === 'right' || way === 'down' ? 1 : -1;
  // Seen along the way of travel: `a` runs that way, `b` across it.
  const see = (r: Box) => (flat ? { a0: sign > 0 ? r.x0 : -r.x1, a1: sign > 0 ? r.x1 : -r.x0, b0: r.y0, b1: r.y1 } : { a0: sign > 0 ? r.y0 : -r.y1, a1: sign > 0 ? r.y1 : -r.y0, b0: r.x0, b1: r.x1 }), f = see(from), fa = (f.a0 + f.a1) / 2, fb = (f.b0 + f.b1) / 2, got: [number, number][] = [];
  to.forEach((r, i) => {
    const q = see(r), ca = (q.a0 + q.a1) / 2, cb = (q.b0 + q.b1) / 2; if (ca <= fa + 1 || (q.a0 < f.a0 - 1 && q.a1 > f.a1 + 1)) return; // behind, level, or wrapped round this one
    const gap = Math.max(0, q.a0 - f.a1), lap = Math.min(f.b1, q.b1) - Math.max(f.b0, q.b0), off = lap > 0 ? 0 : -lap, small = Math.min(f.b1 - f.b0, q.b1 - q.b0), sunk = q.a0 < f.a1 - 2 && off === 0 && lap < small * 0.5; if (off > (ca - fa) * 2.2 + 8 || sunk) return;
    got.push([gap + Math.max(0, ca - fa) * 0.08 + off * (flat ? 7 : 2.4) + Math.abs(cb - fb) * (off ? 0.35 : 0.12) + (apart[i] ? 90 : 0), i]);
  });
  return got.sort((p, q) => p[0] - q[0]).map(q => q[1]);
}

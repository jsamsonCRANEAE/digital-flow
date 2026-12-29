// Small helpers for the mechanisms. Points are [x, y, z] in van meters.
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = t => t * t * (3 - 2 * t);
export const add = (a, b, k = 1) => a.map((x, i) => x + b[i] * k), sub = (a, b) => a.map((x, i) => x - b[i]), mix = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t);
export const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0), norm = a => Math.sqrt(dot(a, a)), unit = a => { const n = norm(a) || 1; return a.map(x => x / n); };
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const D = (a, b) => norm(sub(a, b));
// Where a point goes when it turns by w about an axis through c
export const turned = (p, c, axis, w) => { const u = unit(axis), v = sub(p, c), a = Math.cos(w), b = Math.sin(w), k = dot(u, v) * (1 - a), x = cross(u, v); return c.map((q, i) => q + v[i] * a + x[i] * b + u[i] * k); };
export const mirror = (p, s) => [p[0], p[1] * s, p[2]];
export const wheelOf = id => id.match(/_(fr|fl|rr|rl)$/)?.[1];
// Move v toward goal like a spring without swinging
export const near = (v, goal, dt, rate = 6) => v + (goal - v) * Math.min(1, dt * rate);

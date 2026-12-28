// node cnc-mill/small/stress.mjs   Tries to break the winner: other random draws, worse prices, softer parts.
import { readFileSync } from 'node:fs';
import * as X from '../twin/src/physics.js';
import { INPUTS } from '../twin/src/params.js';
import { price, score, taig, TAIG_K } from './tryall.mjs';
const R = JSON.parse(readFileSync(new URL('./rules.json', import.meta.url))), b = JSON.parse(readFileSync(new URL('./result.json', import.meta.url))).best, T = R.taig.price, p = price(b.design), L = Object.entries(p.lines);
const tri = ([a, m, c], u) => { const f = (m - a) / (c - a || 1); return u < f ? a + Math.sqrt(u * (c - a) * (m - a)) : c - Math.sqrt((1 - u) * (c - a) * (c - m)); };
function odds(seed, link, bump = 1) { const r = X.rng(seed); let w = 0; const n = 20000; for (let i = 0; i < n; i++) { const g = r(), u = () => (r() < link ? g : r()); if (1.1 * bump * L.reduce((s, [, l]) => s + tri(l, u()), 0) + tri(p.tools, u()) < T) w++; } return (100 * w / n).toFixed(0) + '%'; }
console.log(`likely $${p.likely.toFixed(0)}, against $${T}`);
console.log('chance of being cheaper, five random draws:', [1, 2, 3, 4, 5].map(s => odds(s, 0.5)).join(' '));
console.log('prices that never move together:', odds(1, 0), '  always move together:', odds(1, 1));
console.log('every price 5% higher:', odds(1, 0.5, 1.05), '  10% higher:', odds(1, 0.5, 1.1));
const listed = L.filter(([, l]) => l[3].startsWith('L')).reduce((s, [, l]) => s + l[1], 0), all = L.reduce((s, [, l]) => s + l[1], 0); console.log(`share of the parts cost backed by a listing: ${(100 * listed / all).toFixed(0)}%`);
// Stiffness against a spread of Taigs and of our own machine
const s = score(b.design), u = X.rng(9); let win = 0, win15 = 0; const n = 4000, set = { frame: 'small', stiff: 1 };
for (let i = 0; i < n; i++) { const c = X.compliance(set, X.draw(u)), k = Math.min(1 / c.X, 1 / c.Y, 1 / c.Z) / 1e3, t = taig(u); if (k > t) win++; if (k > 1.5 * t) win15++; }
console.log(`stiffness ${s.perf.k.toFixed(1)} against about ${TAIG_K.toFixed(1)}: stiffer in ${(100 * win / n).toFixed(0)}% of draws, 1.5 times stiffer in ${(100 * win15 / n).toFixed(0)}%`);

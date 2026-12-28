// node cnc-mill/small/target.mjs
// What must the shops' quotes total, shipping included, for us to be 80% sure of beating the Taig's price?
import { readFileSync } from 'node:fs';
import * as X from '../twin/src/physics.js';
import { price } from './tryall.mjs';

const T = JSON.parse(readFileSync(new URL('./rules.json', import.meta.url))).taig.price;
const tri = ([a, m, c], u) => {
  const f = (m - a) / (c - a || 1);
  return u < f ? a + Math.sqrt(u * (c - a) * (m - a)) : c - Math.sqrt((1 - u) * (c - a) * (c - m));
};
const base = { alu: 'slot', rails: 'direct', screws: 'direct', motors: 'open', spindle: 'beltSmall', board: 'grblhal', panel: 'simple', bridge: 'low', extras: 'big' };
const shop = ['tube', 'plates', 'alu'], runs = 20000;

for (const [frame, name] of [['drawn', 'built in place, no lifting plates'], ['drawnHoist', 'with lifting plates and hoist']]) {
  const p = price({ ...base, frame }), r = X.rng(4), left = [];
  const rest = Object.entries(p.lines).filter(([k]) => !shop.includes(k)).map(([, l]) => l);
  const guess = shop.reduce((s, k) => s + p.lines[k][1], 0);
  for (let i = 0; i < runs; i++) {
    const g = r(), u = () => (r() < 0.5 ? g : r());
    left.push(T - 1.1 * rest.reduce((s, l) => s + tri(l, u()), 0) - tri(p.tools, u()));
  }
  left.sort((a, b) => a - b);
  console.log(`${name}: my guess for the shop parts is $${Math.round(guess * 1.1)} delivered. Quotes of $${Math.round(left[runs * 0.2])} or less make us 80% sure; $${Math.round(left[runs * 0.5])} is an even bet`);
}

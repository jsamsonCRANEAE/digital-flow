// Would a kit pay better than a finished watch? Finished board, display, motor and knob magnet, with free files for a printed case. Run: node kit.mjs
// Uses the same part prices as model.mjs. The kit's own guesses are below. Answer: not below about $180.
import { INPUTS as I } from './model.mjs';
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const tri = ({ lo, mid, hi }) => { const u = rnd(), c = (mid - lo) / (hi - lo); return u < c ? lo + Math.sqrt(u * (hi - lo) * (mid - lo)) : hi - Math.sqrt((1 - u) * (hi - lo) * (hi - mid)); };
const K = { magnet: { lo: 2, mid: 4, hi: 7 }, box: { lo: 1, mid: 2, hi: 4 }, ship: { lo: 6, mid: 8, hi: 14 }, test: { lo: .2, mid: .35, hi: .7 }, pack: { lo: .2, mid: .3, hi: .5 }, sell: { lo: .2, mid: .5, hi: 1.5 } };      // all my guesses, dollars then hours
export function kit(price, n = 20000) {
  const left = [], rate = []; for (let i = 0; i < n; i++) { const parts = tri(I.panel) + tri(I.board) + tri(I.sense) + tri(K.magnet), l = price * (.97 - tri(I.returns)) - .3 - parts * (1 + tri(I.scrap)) - tri(K.box) - tri(K.ship), h = tri(K.test) + tri(K.pack) + tri(K.sell); left.push(l); rate.push(l / h); }
  const q = (a, p) => a.sort((x, y) => x - y)[Math.floor(p * a.length)]; return { price, left: q(left, .5), rate: q(rate, .5), poor: q(rate, .1) };
}
if (process.argv[1]?.endsWith('kit.mjs')) for (const p of [69, 99, 129, 149, 179, 199]) { const k = kit(p); console.log(`$${p}: leaves $${k.left.toFixed(0)} a kit, $${k.rate.toFixed(0)} an hour, $${k.poor.toFixed(0)} in a bad case`); }

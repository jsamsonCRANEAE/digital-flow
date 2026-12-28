// node cnc-mill/small/levers.mjs   What each way of saving takes off the likely cost of the mill built in place.
import { price, score } from './tryall.mjs';
import { OPTIONS } from './parts.mjs';

const base = { frame: 'drawn', alu: 'slot', rails: 'direct', screws: 'direct', motors: 'open', spindle: 'beltSmall', board: 'grblhal', panel: 'simple', bridge: 'low', extras: 'big' };
const usd = v => '$' + Math.round(v).toLocaleString('en-US'), full = price(base), cost = d => price({ ...base, ...d });
console.log(`built in place: cheapest ${usd(full.low)}, likely ${usd(full.likely)}, high ${usd(full.high)}`);
const noSmall = cost({ spindle: 'belt' }), tools = full.tools;
console.log(`no small second spindle: saves ${usd(full.likely - noSmall.likely)} (${score({ ...base, spindle: 'belt' }).goals.topSpeed ? 'keeps' : 'loses'} top speed)`);
console.log(`borrow every measuring tool: saves ${usd(tools[1])}`);
const L = full.lines, i = 1;
const big = 1.1 * L.spindle[i] - 0, tube = 1.1 * (L.tube[i] - OPTIONS.frame.column4.cost.tube[i]);
console.log(`small spindle only, aluminium only: saves ${usd(big + 1.1 * (L.collets[i] - 15))}`);
console.log(`lighter 4 in column: saves about ${usd(tube)}`);
console.log(`all of the first two: likely ${usd(noSmall.likely - tools[1])}`);
console.log(`aluminium only, light column, borrowed tools: likely ${usd(full.likely - tools[1] - big - 1.1 * (L.collets[i] - 15) - tube)}, cheapest ${usd(full.low - tools[0] - 1.1 * (L.spindle[0] + L.collets[0] - 10 + L.tube[0] - OPTIONS.frame.column4.cost.tube[0]))}`);

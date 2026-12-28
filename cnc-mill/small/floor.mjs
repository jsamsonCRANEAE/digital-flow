// node cnc-mill/small/floor.mjs   How low can the price go? The cheapest price found for every line.
import { readFileSync } from 'node:fs';
import { price } from './tryall.mjs';
import { OPTIONS } from './parts.mjs';
const b = JSON.parse(readFileSync(new URL('./result.json', import.meta.url))).best, p = price(b.design), L = { ...p.lines, ballscrews: OPTIONS.screws.direct.cost.ballscrews }, usd = v => '$' + Math.round(v).toLocaleString('en-US');
const core = ['spindle', 'fast', 'motors', 'board', 'rails', 'ballscrews'], rest = Object.keys(L).filter(k => !core.includes(k)), sum = (ks, i, M = L) => 1.1 * ks.reduce((t, k) => t + M[k][i], 0);
console.log(`the winner: every part at its cheapest ${usd(sum([...core, ...rest], 0) + p.tools[0])}, likely ${usd(p.likely)}`);
console.log(`  spindles, motors, controller, rails and screws alone: cheapest ${usd(sum(core, 0))}, likely ${usd(sum(core, 1))}`);
console.log(`  frame, table, control box, cables, hardware: cheapest ${usd(sum(rest, 0))}, likely ${usd(sum(rest, 1))}`);
const A = { ...L, tube: OPTIONS.frame.column4.cost.tube, collets: [10, 15, 25] }; delete A.spindle;
console.log(`aluminium only (small spindle, 4 in column): cheapest ${usd(sum(Object.keys(A), 0, A) + p.tools[0])}, likely ${usd(sum(Object.keys(A), 1, A) + p.tools[1])}`);

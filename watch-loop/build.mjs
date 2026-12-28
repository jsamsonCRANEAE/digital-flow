// Runs both loops and writes the page: node build.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { run } from './loop.mjs';
import { mids, averages, start, score, met, GOALS, caseUnit, sensitivity } from './model.mjs';
import { job, CASE_GOALS } from './mill/case.mjs';
import { IDEAS, DAYS, SOURCES } from './content.mjs';
const here = f => new URL(f, import.meta.url), slim = r => { const { unit, ...q } = r; return JSON.parse(JSON.stringify(q, (k, x) => typeof x === 'number' ? +x.toFixed(3) : x)); };
const o = run(), J = (metal, cut) => job({ metal, cut, gauge: true }), sc = J('steel', 'careful'), sb = J('steel', 'brisk'), bc = J('brass', 'careful'), bb = J('brass', 'brisk');
const table = [['Stainless, timid cut', sc], ['Brass, timid cut', bc], ['Stainless, brisk cut', sb], ['Brass, brisk cut', bb]].map(([name, r]) => ({ name, cut: r.cut }));
const data = { loop: { start: { r: slim(o.start.r) }, steps: o.steps.map(s => ({ name: s.name, catch: s.catch, r: slim(s.r) })), set: o.set, r: slim(o.r), rejected: o.rejected.map(({ name, why }) => ({ name, why })) }, sens: sensitivity(o.set), gap: start({ ...o.set, lead: 'watch' }, mids()).cash - o.r.cash, mill: { table, goals: CASE_GOALS, brass: slim(bb), steel: slim(sb) }, ideas: IDEAS, days: DAYS, sources: SOURCES };
const tough = score(o.set, 2000, {}, true), avgSell = averages().hSell; let k = 1; while (score(o.set, 2000, { hSell: k }).odds >= 90 && k < 4) k += 0.02;      // how much selling time the pay goal can take
Object.assign(data, { tough: slim(tough), sellAvg: +avgSell.toFixed(2), sellMax: +(avgSell * k).toFixed(1), caseRate: caseUnit(averages()).perHour, caseFor25: Array.from({ length: 80 }, (_, i) => 80 + i).find(p => caseUnit(averages(), p).perHour >= 25) });
const model = readFileSync(here('./model.mjs'), 'utf8').replace(/^export /gm, '');
const page = readFileSync(here('./page/template.html'), 'utf8').replace('/*DATA*/', () => JSON.stringify(data).replace(/</g, '\\u003c')).replace('/*MODEL*/', () => model);
writeFileSync(here('./page/index.html'), page); console.log(GOALS.map(g => `${g.k} ${o.r[g.k].toFixed(1)}/${tough[g.k].toFixed(1)}${met(g, tough) ? '' : '*'}`).join(' '), 'sell', data.sellAvg, data.sellMax, 'case', data.caseRate.toFixed(1), data.caseFor25);
console.log('page', page.length, 'steps', o.steps.length, 'gap', data.gap.toFixed(0), table.map(t => `${t.name} ${t.cut.toFixed(0)}`).join(', '));

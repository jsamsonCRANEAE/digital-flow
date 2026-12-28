// Runs both loops and writes the page: node build.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { run } from './loop.mjs';
import { mids, averages, start, score, met, GOALS, endurance, sensitivity } from './model.mjs';
import { job, CASE_GOALS } from './mill/case.mjs';
import { IDEAS, DAYS, LADDER, SOURCES } from './content.mjs';
const here = f => new URL(f, import.meta.url), slim = r => { const { unit, ...q } = r; return JSON.parse(JSON.stringify(q, (k, x) => typeof x === 'number' ? +x.toFixed(3) : x)); };
const o = run(), J = (metal, cut) => job({ metal, cut, gauge: true }), sc = J('steel', 'careful'), sb = J('steel', 'brisk'), bc = J('brass', 'careful'), bb = J('brass', 'brisk');
let need = o.set.price; while (need < 600) { const r = score({ ...o.set, price: need }); if (r.left >= 150 && r.odds >= 90) break; need += 5; }     // lowest price at which both money goals pass
const nr = score({ ...o.set, price: need }), v = averages(), e = tick => endurance({ ...o.set, tick }, v), noRadio = endurance({ ...o.set, tick: 'glance' }, v), withRadio = endurance({ ...o.set, tick: 'glance', link: 'bluetooth', power: 'lipo' }, v);
const data = { loop: { start: { r: slim(o.start.r) }, steps: o.steps.map(s => ({ name: s.name, catch: s.catch, r: slim(s.r) })), set: o.set, r: slim(o.r), rejected: o.rejected.map(({ name, why }) => ({ name, why })) }, need, needR: slim(nr), tough: slim(score(o.set, 2000, {}, true)), sens: sensitivity(o.set),
  life: { minute: e('minute'), glance: { ...e('glance'), battery: o.r.battery }, radio: withRadio.battery }, first: start({ ...o.set }, mids()).cash, proto: mids().proto, mill: { table: [['Stainless, timid cut', sc], ['Brass, timid cut', bc], ['Stainless, brisk cut', sb], ['Brass, brisk cut', bb]].map(([name, r]) => ({ name, cut: r.cut })), goals: CASE_GOALS, brass: slim(bb), steel: slim(sb) }, ideas: IDEAS, days: DAYS, ladder: LADDER.map(l => l.map(x => x === 'need' ? need : x)), sources: SOURCES };
const model = readFileSync(here('./model.mjs'), 'utf8').replace(/^export /gm, '');
const page = readFileSync(here('./page/template.html'), 'utf8').replace('/*DATA*/', () => JSON.stringify(data).replace(/</g, '\\u003c')).replace('/*MODEL*/', () => model);
const final = page.replaceAll('$NEED', '$' + need).replaceAll('$PROTO', JSON.parse(readFileSync(here('./proto/link.json'), 'utf8')).url).replaceAll('$MASS', Math.round(JSON.parse(readFileSync(here('./cad/out/checks.json'), 'utf8')).mass_g)); writeFileSync(here('./page/index.html'), final);
console.log(GOALS.map(g => `${g.k} ${o.r[g.k].toFixed(1)}/${data.tough[g.k].toFixed(1)}${met(g, o.r) ? '' : '*'}`).join(' '), '| need', need, nr.left.toFixed(0), nr.odds.toFixed(0), '| life', JSON.stringify(data.life), '|', data.mill.table.map(t => `${t.name} ${t.cut.toFixed(0)}`).join(', '), 'chatter', sb.chatter.toFixed(0), 'page', final.length);

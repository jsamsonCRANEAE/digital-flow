// Writes the build book page: node book/build.mjs
import { readFileSync, writeFileSync } from 'node:fs'; import { run, use, IN } from '../engineer.mjs'; import { STAGES, LEAD } from './stages.mjs';
const at = f => new URL(f, import.meta.url), o = run(), w = use('typical'), L = o.r.lines, rest = Object.entries(L).filter(([k]) => k !== 'Drawing the display').reduce((t, [, v]) => t + v, 0);
const data = { lead: LEAD, stages: STAGES, power: { nq: w.quick, nf: w.full, quick: +((IN.quick.lo + IN.quick.mid + IN.quick.hi) / 3).toFixed(2), full: +((IN.full.lo + IN.full.mid + IN.full.hi) / 3).toFixed(2), rest: +rest.toFixed(2), asleep: +(L['Chip asleep'] + 17 / 24 * 3.1 + 7 / 24 * .8).toFixed(2), mah: IN.usable.mid } };
const root = readFileSync(at('../page/template.html'), 'utf8').match(/:root\{color-scheme.*?\n:root\[data-theme=light\].*?\n/s)[0];
const page = readFileSync(at('./template.html'), 'utf8').replace('/*ROOT*/', () => root).replace('/*DATA*/', () => JSON.stringify(data).replace(/</g, '\\u003c')); writeFileSync(at('./index.html'), page); console.log('build book', STAGES.map(s => s.name).join(', '), page.length, 'bytes', JSON.stringify(data.power));

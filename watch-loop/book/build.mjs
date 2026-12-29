// Writes the build book page: node book/build.mjs
// Shopping lists come straight from the engineers' CSV files, so the book cannot drift from them.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { run, use, IN } from '../engineer.mjs'; import { STAGES, LEAD } from './stages.mjs';
const at = f => new URL(f, import.meta.url), read = f => readFileSync(at(f), 'utf8');
export function csv(text) {
  const rows = [[]]; let cell = '', quoted = false;
  for (let i = 0; i < text.length; i++) { const c = text[i]; if (quoted) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') quoted = false; else cell += c; } else if (c === '"') quoted = true; else if (c === ',') { rows.at(-1).push(cell); cell = ''; } else if (c === '\n') { rows.at(-1).push(cell.replace(/\r$/, '')); cell = ''; rows.push([]); } else cell += c; }
  if (cell || rows.at(-1).length) rows.at(-1).push(cell); const [head, ...body] = rows.filter(r => r.length > 1); return body.map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ''])));
}
const safe = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;'), id = t => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 40), usd = v => '$' + (+v).toFixed(+v % 1 ? 2 : 0);
// red only for something that could be the wrong part. A guessed price is just said so
const verdict = r => { const c = r.status.split(/[;,.]/).map(t => t.trim()).filter(t => t && !/^(guess|price (seen|a guess)|size seen|check|not needed.*)$/i.test(t)); return `${/guess/i.test(r.status) ? 'Price is a guess.' : 'Price seen ' + r.seen + '.'}${c.length ? `<span class="stop">Check: ${safe(c.join('; ').replace(/^check:?\s*/i, ''))}</span>` : ''}`; };
const LISTS = {
  order: () => csv(read('../mechanical/order/order.csv')).filter(r => +r.order > 0).map(r => ({ id: 'cut-' + id(r.file), name: safe(r.part), right: '× ' + r.order, note: `${safe(r.material)}, ${r.thickness_mm} mm (${r.menu_thickness_inch} in). ${r.tapping !== 'none' ? 'Tapping: ' + safe(r.tapping) + '. ' : ''}<code>${safe(r.file)}</code>` })),
  parts: () => csv(read('../mechanical/parts.csv')).filter(r => !/^(Laser-cut|Strap|Spring bars|Knob screw|Ring magnet|M2 nuts|Very soft foam)/.test(r.item) && +r.needed_for_one_watch > 0).map(r => ({ id: 'case-' + id(r.item), name: safe(r.item), right: r.pack_price_usd ? usd(r.pack_price_usd) : '', note: `${safe(r.spec)}. Sold as: ${safe(r.pack_you_must_buy)}. ${verdict(r)}` })),
  tools: () => csv(read('../mechanical/tools.csv')).filter(r => /buy|must have/.test(r.buy_or_have)).map(r => ({ id: 'tool-' + id(r.tool), name: safe(r.tool), right: r.price_usd_guess ? '$' + r.price_usd_guess : '', note: safe(r.for) })),
};
const fill = b => b.cols ? { cols: b.cols.map(c => c.map(fill)) } : b.k === 'csv' ? { k: 'ticks', a: LISTS[b.src]() } : b;
const stages = STAGES.map(s => ({ ...s, blocks: s.blocks.map(fill) })), all = stages.flatMap(s => s.blocks.flatMap(b => b.cols ? b.cols.flat() : [b])).flatMap(b => b.k === 'ticks' ? b.a.map(x => x.id) : b.k === 'steps' ? b.a.map(x => 'do-' + x[0]) : b.k === 'carts' ? b.a.flatMap(c => c[1].map(x => 'buy-' + x[0])) : []);
if (new Set(all).size !== all.length) throw new Error('two boxes share a name: ' + all.filter((x, i) => all.indexOf(x) !== i));
const o = run(), w = use('typical'), L = o.r.lines, rest = Object.entries(L).filter(([k]) => k !== 'Drawing the display').reduce((t, [, v]) => t + v, 0), avg = i => +((i.lo + i.mid + i.hi) / 3).toFixed(2);
const data = { lead: LEAD, stages, power: { nq: w.quick, nf: w.full, quick: avg(IN.quick), full: avg(IN.full), rest: +rest.toFixed(2), asleep: +(L['Chip asleep'] + 17 / 24 * 3.1 + 7 / 24 * .8).toFixed(2), mah: IN.usable.mid } };
const root = read('../page/template.html').match(/:root\{color-scheme.*?\n:root\[data-theme=light\].*?\n/s)[0];
const page = read('./template.html').replace('/*ROOT*/', () => root).replace('/*DATA*/', () => JSON.stringify(data).replace(/</g, '\\u003c'));
writeFileSync(at('./index.html'), page); console.log('build book:', stages.map(s => s.name).join(', '), '|', all.length, 'boxes |', page.length, 'bytes', existsSync(at('../electronics/order')) ? '' : '| no board order folder yet');

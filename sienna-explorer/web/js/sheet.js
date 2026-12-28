// A job on paper, to take to the van: tools to lay out, parts, fluids, every step off and on with its torque. Printed, or saved as a file that needs nothing else.
import { FLUID } from './shop.js';
import { FILL } from './shots.js';
import { h } from './ui.js';

const CSS = `article{font:11pt/1.4 Barlow,system-ui,sans-serif;color:#111;max-width:190mm;margin:0 auto;padding:6mm}h1{font-size:20pt;margin:0 0 1mm}h2{font-size:13pt;margin:6mm 0 2mm;break-after:avoid}p{margin:0 0 2mm}ul,ol{margin:0;padding-left:7mm}li{margin:0 0 1.6mm;break-inside:avoid}li small{display:block;color:#444;font-size:9.5pt}.tick{list-style:none;padding:0}.tick li{display:grid;grid-template-columns:5mm 7mm 1fr;gap:2mm}.tick li::before{content:"";width:4mm;height:4mm;border:.35mm solid #111;border-radius:.6mm;margin-top:.8mm}.tick b.n{font-variant-numeric:tabular-nums;font-weight:500;text-align:right}.tools{columns:2}.tq::before{content:'– '}li small.tip{color:#111}.warn{border-left:1mm solid #a3211a;padding-left:2mm}footer{margin-top:7mm;font-size:9pt;color:#444;border-top:.3mm solid #999;padding-top:2mm}@media print{article{padding:0;max-width:none}}`;

// Everything that has to come off for a job, in order, whatever is lying on the tables right now
export function line(shop, j) {
  const svc = shop.data.parts, E = shop.data.engine, all = new Set(), add = id => { if (all.has(id)) return; for (const q of svc[id].needs) add(q); all.add(id); };
  (j.parts[0] === '@engine' ? E.needs : j.parts).forEach(add);
  const o = id => id === 'battery_cables' ? -1 : svc[id].o;
  return [...all].sort((a, b) => o(a) - o(b));
}

// A thing to measure, in words: what is right, and where it is worn out
export const limit = ([, ok, max, unit]) => [ok ? `${ok}${unit && !/[a-z]$/i.test(ok) ? ' ' + unit : ''}` : null, max ? `${/least/.test(max) ? 'no less than ' + max.replace(' least', '') : 'no more than ' + max} ${unit}`.trim() : null].filter(Boolean).join(', ');

export function sheet(app, j) {
  const { shop, van, care } = app, ids = line(shop, j), eng = j.parts[0] === '@engine', svc = id => shop.svc(id), hangs = id => !!svc(id).hang && !j.parts.includes(id), name = id => van.get(id).name;
  const held = (id, back) => { const m = new Map(); for (const f of van.get(id).fx) { if (hangs(id) && shop.tied(f)) continue; const t = shop.toolName({ ...f.group, t: back ? shop.toolBack(f) : f.group.t }); m.set(t, (m.get(t) ?? 0) + 1); } return [...m]; };
  const say = L => L.map(([t, n], i) => t === 'By hand' ? (i ? 'by hand' : t) : n > 1 ? `${t} (${n} of them)` : t).join('; '), num = id => (care.num?.parts[id] ?? []).map(r => (r.now ?? r.num) + (r.spec ? ` (${r.spec})` : '')).filter(x => x.trim());
  const tools = new Set(), prep = new Set();
  for (const id of ids) { for (const back of [0, 1]) for (const [t] of held(id, back)) if (t !== 'By hand') tools.add(t); if (svc(id).prep && !hangs(id)) prep.add(svc(id).prep); }
  if (eng) tools.add(shop.tools.tjack.name);
  const tips = care.tips ?? {}, told = new Set(), fresh = new Map(), gauge = new Map();
  for (const id of ids) { for (const [w, no] of tips[id]?.new ?? []) fresh.set(w, no); for (const c of tips[id]?.check ?? []) gauge.has(c.join()) || gauge.set(c.join(), [name(id), c]); }
  const seen = new Set(), row = (n, id, back) => {
    const hints = back ? (tips[id]?.on ?? []).filter(([t]) => !told.has(t) && told.add(t)) : [];
    const s = svc(id), sub = [say(held(id, back))], bolts = van.get(id).fx.some(f => ['hex', 'nut', 'lug', 'flare'].includes(f.group.k));
    if (!back && s.prep && !hangs(id) && !seen.has(s.prep)) { seen.add(s.prep); sub.unshift(`${FLUID[s.prep][1]} first. ${FLUID[s.prep][2]}`.trim().replace(/\.$/, '')); }
    if (!back && hangs(id)) sub.push('The hose stays on. Hang the caliper from a wire, never by its hose.');
    const tq = back ? shop.tight(id).map(x => x.replace('not in our books', '______ (not in our books)')) : [];
    if (back && tq.length < 2) sub.push(tq.length ? `Tighten to ${tq[0]}` : bolts ? 'Torque: ______ (not in our books)' : '');
    return h('li', {}, h('b', { class: 'n' }, `${n}`), h('div', {}, h('b', {}, name(id)), h('small', {}, sub.filter(Boolean).join('. ')), tq.length > 1 ? tq.map(x => h('small', { class: 'tq' }, x)) : null, back && s.note && /tighten/i.test(s.note) ? h('small', {}, s.note) : null, hints.map(([t, src]) => h('small', { class: 'tip' }, `${t} (${src})`)), s.warn ? h('small', { class: 'warn' }, s.warn) : null));
  };
  const goal = eng ? [] : j.parts, off = ids.map((id, i) => row(i + 1, id, 0)), on = [...ids].reverse().map((id, i) => row(i + 1 + eng, id, 1)), lift = t => h('li', {}, h('b', { class: 'n' }, t[0]), h('div', {}, h('b', {}, t[1]), h('small', {}, t[2])));
  if (eng) { off.push(lift([`${ids.length + 1}`, 'Lower the engine, gearbox and front frame out', 'Take the weight on the jack, undo the bolts of the front frame, let it down and forward.'])); on.unshift(lift(['1', 'Raise the engine, gearbox and front frame in', 'Jack up, then the bolts of the front frame. Torque: ______ (not in our books)'])); }
  const fill = [...prep].map(k => FILL[k]).filter(Boolean);
  return h('article', {},
    h('h1', {}, j.name), h('p', {}, `2003 Toyota Sienna, 3.0 V6. ${ids.length} parts off and back on.`),
    h('p', {}, 'Date ____________   Miles ____________   Done by ____________________'),
    h('h2', {}, 'Lay out'), h('ul', { class: 'tools' }, [...tools].sort().map(t => h('li', {}, t))),
    goal.length ? [h('h2', {}, 'What this job is about'), h('ul', {}, goal.map(id => h('li', {}, name(id), h('small', {}, num(id).length ? `Toyota ${num(id).slice(0, 4).join(', ')}` : 'No Toyota number found yet'))))] : null,
    fill.length ? [h('h2', {}, 'Have ready'), h('p', {}, `${fill.join(', ')}.`.replace(/^./, c => c.toUpperCase()))] : null,
    fresh.size ? [h('h2', {}, 'Buy new'), h('ul', {}, [...fresh].map(([w, no]) => h('li', {}, w, h('small', {}, `Toyota ${no}`))))] : null,
    h('h2', {}, 'Off'), h('ol', { class: 'tick' }, off), h('h2', {}, 'On'), h('ol', { class: 'tick' }, on),
    fill.length ? h('p', {}, `Then fill up: ${fill.join(', ')}.`) : null,
    gauge.size ? [h('h2', {}, 'Look at and measure on the way'), h('ul', {}, [...gauge.values()].map(([who, c]) => h('li', {}, `${who}: ${c[0].replace(/^./, x => x.toLowerCase())}`, h('small', {}, `${limit(c)}. Yours: ____________ (${c[4]})`))))] : null,
    h('footer', {}, 'Made from the Sienna model. Engine torques come from Toyota’s manuals for this V6 in the Camry, not from the Sienna’s own manual. Socket sizes and bolt counts outside the engine are typical for a Toyota of this age. Part numbers are from a dealer catalog. Check all of it against the van’s own manual before you order or tighten anything.'));
}
export const page = (el, title) => `<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${title}</title><style>body{margin:0}@page{margin:12mm}${CSS}</style>${el.outerHTML}</html>`;
export { CSS };

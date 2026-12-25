// The stations: the jobs the workshop used to do for you. Each lives in files of its own, st_<id>.js and st_<id>.data.js, and brings its own place in the build, words and models.
// This file only finds them and fits them in. The contract is docs/STATIONS.md.
import {open, unzip} from './core.js';
const IDS = ['togi', 'rosette', 'hari', 'waku', 'heri', 'kasagi', 'koma'];      // in the order of a real build
const asked = (new URLSearchParams(location.search).get('st') || '').split(','), wanted = id => asked.includes(id) || asked.includes('all');   // ?st=togi shows a station that is still hidden

// ---------- the order of the build ----------
// The strip shows one stop at a time, with its neighbours as doors at both ends. A station stands before the tool it names: before a bench's first tool it is a stop of its own in the row, further in it is a door inside that bench's strip.
// homes: the old benches, {bench, kanji, label, go, tools}
export function rowOf(homes, stations) {
  const isTool = Array.isArray, row = homes.map(h => ({...h, list: h.tools.slice()}));
  for (const b of stations) for (const p of b.place) { const host = row.find(s => !s.place && s.tools.some(q => q[0] === p.before)), tools = b.tools.filter(q => p.tools.includes(q[0])), stop = {bench: b.name, kanji: p.kanji || b.kanji, label: p.label || b.label, go: tools[0][0], tools, list: tools, place: p};
    if (host.tools[0][0] === p.before) row.splice(row.indexOf(host), 0, stop); else { host.list.splice(host.list.findIndex(q => q[0] === p.before), 0, stop); stop.host = host; } }
  const legs = []; for (const s of row) for (const q of s.list) { if (!isTool(q)) legs.push({stop: q, tools: q.tools.map(t => t[0])}); else if (legs.at(-1)?.stop === s) legs.at(-1).tools.push(q[0]); else legs.push({stop: s, tools: [q[0]]}); }
  const walk = legs.flatMap(l => l.tools), of = t => legs.find(l => l.tools.includes(t))?.stop, near = q => q && (isTool(q) ? {go: q[0], kanji: q[1], label: q[2], tool: true} : q);
  return {row, legs, walk, of, stops: legs.map(l => l.stop).filter((s, i, a) => a.indexOf(s) === i),
    ends(s) { const L = s.host ? s.host.list : row, i = L.indexOf(s); return [near(L[i - 1]), near(L[i + 1])]; },
    leap(t, d) { const i = legs.findIndex(l => l.tools.includes(t)); return legs[i + d]?.tools[0]; }};   // the first tool of the next stretch, or of the one before
}

// Undo, saving and loading for a station, from its core's pack and unpack. more() and put(o) are for the few things that live only in the page
const keeperOf = (kit, own) => ({pack, unpack, more = () => ({}), put = () => {}, after = () => {}, deep = 40, digits = 7}) => {
  const now = () => ({p: Array.from(own.doubles(pack())), ...more()}), use = o => { own.poke(o.p); unpack(); put(o); after(); }, undo = [], first = JSON.stringify(now());
  return {undo, snap() { undo.push(now()); if (undo.length > deep) undo.shift(); }, forget() { undo.pop(); }, back() { const o = undo.pop(); if (!o) return false; use(o); kit.keep(); kit.slip(); kit.tray(); kit.hush(); return true; },
    save() { const o = now(); if (JSON.stringify(o) === first) return null; o.p = o.p.map(v => +v.toPrecision(digits)); return o; }, load(o) { if (o?.p?.length) use(o); }}; };

function check(b, id) { const no = t => { throw new Error(`station ${id}: ${t}`); }, T = b.tools.map(q => q[0]), P = b.place.flatMap(p => p.tools);
  for (const k of ['label', 'kanji', 'hold', 'ready', 'slip', 'tray', 'back', 'save', 'load', 'enter', 'leave', 'down', 'move', 'up', 'cursor', 'at', 'grip', 'view', 'frame', 'results']) if (b[k] == null) no(`has no ${k}`); if (b.name !== id) no('its name must be its id');
  for (const t of T) { if (!t.startsWith(id + '_')) no(`tool ${t} must begin with ${id}_`); if (!b.hold[t]) no(`hold has no words for ${t}`); if (P.filter(q => q === t).length !== 1) no(`tool ${t} must stand in place exactly once`); } if (P.length !== T.length) no('place names a tool it does not have'); }

export function stationsOf() {
  const list = [], kept = {}, made = {}, left = {}, last = {}, busy = new Set(); let kit;
  // ---------- what the stations tell the other benches ----------
  // carry('togi.iron', 1) is what your own iron can do, or 1 while the shop's work is on the guitar: before you have made anything, after you leave it to the shop, and where the station is hidden
  const carry = (name, neutral) => { const [id, k] = name.split('.'); return by(id) === 'you' ? made[id][k] ?? neutral : neutral; }, by = id => made[id] && !left[id] ? 'you' : 'shop';
  // Asks every station what it has made. Work that changes after it was left to the shop counts as yours again
  const read = () => { for (const b of list) { const r = b.results(), k = JSON.stringify(r); if (k === last[b.name]) continue; last[b.name] = k; delete left[b.name]; if (r) made[b.name] = r; else delete made[b.name]; } };
  Object.assign(carry, {by, has: id => !!made[id], leave(id) { left[id] = true; }, take(id) { delete left[id]; }});

  const drop = (id, e) => { console.error(`The station ${id} is left out, and the shop does its work.`, e); const i = list.findIndex(b => b.name === id); if (i >= 0) list.splice(i, 1); delete made[id]; };
  return {list, carry, read, drop, begun: id => busy.has(id), has: id => list.some(b => b.name === id),
    // Loads every station that shows. One that is broken is left out, and the workshop opens without it
    async open(k, models) { kit = k; const G = kit.DATA.stations = {}, got = await Promise.all(IDS.map(async id => { try { const m = await import(`./st_${id}.js`); if (!m.ON && !wanted(id)) return; const d = await import(`./st_${id}.data.js`), core = await open(await unzip(d.CORE)), own = {...core, id, guide: d.GUIDE}; own.keeper = keeperOf(kit, own); G[id] = d.GUIDE; await models(d.MODELS); if (m.CSS) document.head.append(kit.el('style', {textContent: m.CSS}));
        const b = m[id + 'Bench'](kit, own); check(b, id); return b; } catch (e) { drop(id, e); } })); list.push(...got.filter(Boolean)); return list; },
    ready(save) { Object.assign(kept, {st: save.st, carry: save.carry}); for (const b of list.slice()) try { b.ready(); b.load(save.st?.[b.name]); if (save.st?.[b.name]) busy.add(b.name); } catch (e) { drop(b.name, e); } read(); for (const b of list) if (save.carry?.[b.name]?.left) left[b.name] = true; },
    // Nothing at all while no station has been worked, so such a save is the same as it always was. What belongs to a station that is hidden now is passed on untouched
    save() { read(); const st = {...kept.st}, c = {...kept.carry}; for (const b of list) { const id = b.name, o = b.save(); if (o) { st[id] = o; busy.add(id); } else { delete st[id]; busy.delete(id); } if (made[id]) c[id] = {v: made[id], ...(left[id] && {left: true})}; else delete c[id]; } return {...(Object.keys(st).length && {st}), ...(Object.keys(c).length && {carry: c})}; }};
}

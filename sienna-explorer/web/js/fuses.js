// Fuses: the four boxes slot by slot, what hangs on each fuse, and which fuse explains what stopped working.
import * as THREE from 'three';
import { B } from './world.js';
import { h, $, backTo } from './ui.js';

const PAINT = { tan: '#cba671', brown: '#83502f', red: '#cf342c', blue: '#2f62b8', yellow: '#ecc531', clear: '#f3f4f2', green: '#3c9a58' };
const CASE = { 'dark gray': '#4b5157', gray: '#8f979d', black: '#24282b', 'brown-red': '#a8403a', 'blue-violet': '#4a3fa8', green: '#2f9a5c', 'pale green': '#c3d6c2' };      // relays, by their color in a photo of the box
const SURE = { toyota: 'Toyota’s own drawing of the box names it.', sheet: 'Its name is from a public list for this van, and the wiring sheet confirms what it does.', photo: 'Its name is from a public list for this van, and the color it has in a photo of the box fits Toyota’s catalog.', list: 'Its name is from a public list for this van. The slot fits the drawing in the owner’s manual.', older: 'Named after the same place in the boxes of the 1998 to 2000 vans.', open: 'Not settled yet. The wiring manual will tell.' };
const DARK = new Set(['brown', 'red', 'blue', 'green']);                                  // white numbers on these
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const ROOM = { fuse_box: 'front', fuse_lid: 'front', fuses: 'front', fuse_box_2: 'side', fuse_lid_2: 'side', fuses_2: 'side', junction_dash: 'dash', fuses_3: 'dash', coin_box: 'dash', relays_dash: 'dash', ac_fuse: 'ac' };      // parts that lead to a box

export class Fuses {
  constructor(app) {
    this.app = app;
    this.data = null;
    this.at = null;                                                                       // { box } or { n } or { find: true }
    this.marks = new Map();                                                               // circuit: 'dead' or 'ok'
    this.q = '';
    this.spot = new THREE.Group();
    this.spot.userData.stage = true;
    app.van.root.add(this.spot);
    const m = (color, opacity, depthTest) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest, depthWrite: false, toneMapped: false });
    this.mat = [m('#ffc21a', .95, false), m('#ffc21a', .16, false), m('#ffc21a', .38, false)];
  }

  async load() { return this.data ??= await (await fetch('assets/fuses.json')).json(); }
  get(n) { return this.data.fuses.find(f => f.n === n); }
  // The fuses of a box as they stand in a van without the towing package; the other two share their slots
  in(box) { return this.data.fuses.filter(f => f.box === box && f.only !== 'the towing package'); }
  twin(f) { return this.data.fuses.find(q => q !== f && q.box === f.box && q.at[0] === f.at[0] && q.at[1] === f.at[1]); }

  // ---- who stands behind whom -------------------------------------------------------------------------------------------
  above(n) { const f = this.data.fuses.find(q => q.behind.includes(n)); return f ? [f, ...this.above(f.n)] : []; }
  below(n) { return this.get(n).behind.flatMap(q => [this.get(q), ...this.below(q)]); }
  // Everything that goes dead with a fuse: what it feeds itself and what the fuses behind it feed
  dead(n) { return new Set([this.get(n), ...this.below(n)].flatMap(f => f.feeds)); }
  feeders(c) { return this.data.fuses.filter(f => f.feeds.includes(c)); }
  // Relays: those on the board of a box, and for the one behind the dash the four on its back. id: box and place in its list
  relays(box) { return [...this.data.boxes[box].names.map((n, i) => ({ ...n, id: `${box}:${i}`, box })), ...(box === 'dash' ? this.data.back.map((n, i) => ({ ...n, id: `back:${i}`, box, back: true })) : box === 'side' ? this.data.apart.map((n, i) => ({ ...n, id: `apart:${i}`, box })) : [])]; }
  relay(id) { return this.relays({ back: 'dash', apart: 'side' }[id.split(':')[0]] ?? id.split(':')[0]).find(r => r.id === id); }
  switching(circuits) { return Object.keys(this.data.boxes).flatMap(k => this.relays(k)).filter(r => !r.empty && r.c?.some(c => circuits.includes(c))); }
  // The fuses that explain what is dead. One that would also kill something that still works is out; one that would only touch it moves down.
  suspects(marks = this.marks) {
    const dead = [...marks].filter(q => q[1] === 'dead').map(q => q[0]), fine = [...marks].filter(q => q[1] === 'ok').map(q => q[0]);
    if (!dead.length) return [];
    return this.data.fuses.filter(f => f.name !== 'SPARE' && f.only !== 'the towing package').map(f => {
      const all = this.dead(f.n), gone = new Set([f.n, ...this.below(f.n).map(q => q.n)]), hit = dead.filter(c => all.has(c));
      return { f, hit: hit.length, own: hit.filter(c => f.feeds.includes(c)).length, size: all.size, out: fine.some(c => this.feeders(c).every(q => gone.has(q.n))), touch: fine.filter(c => all.has(c)).length };
    }).filter(q => q.hit && !q.out).sort((a, b) => b.hit - a.hit || a.touch - b.touch || a.size - b.size || a.f.n - b.f.n);
  }

  // ---- in the van --------------------------------------------------------------------------------------------------------
  clear() {
    for (const m of [...this.spot.children]) { m.geometry.dispose(); this.spot.remove(m); }
    if (this.lit) this.app.care.show(null);
    this.lit = false;
  }
  leave() { this.at = null; this.clear(); }
  point(f) {
    const M = new THREE.Matrix4().makeBasis(...f.a.map(v => B(...v))).setPosition(B(...f.p));
    for (const [i, g] of [[0, .0012], [1, .006]]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(...f.s.map(x => x + g)), this.mat[i]);
      m.matrixAutoUpdate = false;
      m.matrix.copy(M);
      m.renderOrder = 23 + i;
      this.spot.add(m);
    }
    const halo = new THREE.Mesh(new THREE.SphereGeometry(.048, 24, 16), this.mat[2]);             // so that it can be found from across the garage
    halo.position.copy(B(...f.p));
    halo.renderOrder = 22;
    this.spot.add(halo);
  }
  look(state, ids, opt) {
    const { app } = this, { van } = app;
    if (app.solo) app.isolate(app.solo);
    van.selected = null;
    van.xray = true;
    van.stateOf = state;
    van.look();
    this.lit = app.care.lit = true;
    if (this.at?.box === 'dash' || this.at?.box === 'ac') this.lamp(this.data.boxes[this.at.box]);
    app.focus(ids, opt);
    app.touch();
  }
  // It is dark under the dash: a shop lamp on the fuses, without which their colors cannot be told. van.look() takes it away again
  lamp(b) {
    this.lamps ??= new Map();
    for (const p of [b.fuses, b.part].map(i => this.app.van.get(i))) for (const m of p.meshes) {
      const base = m.material;
      if (!base.emissive || base.transparent) continue;
      if (!this.lamps.has(base)) {
        const c = base.clone();
        c.onBeforeCompile = base.onBeforeCompile;
        c.customProgramCacheKey = () => base.customProgramCacheKey();
        c.emissive = base.color.clone().multiplyScalar(.75).addScalar(.012);
        c.emissiveIntensity = 1;
        this.lamps.set(base, c);
      }
      m.material = this.lamps.get(base);
    }
  }
  open(at, say = true) {
    this.clear();
    this.at = at;
    if (at?.box) {
      const b = this.data.boxes[at.box], up = at.box === 'side' || at.box === 'front';
      this.look(p => p.id === b.lid ? 'hidden' : 'solid', [b.fuses], { fit: 1.25, dir: up ? [-.45, -.30, 1] : [1, .10, .12] });
    } else if (at?.n) {
      const f = this.get(at.n), b = this.data.boxes[f.box], ids = new Set((at.c ? [at.c] : [...this.dead(f.n)]).flatMap(c => this.data.circuits[c].parts));
      const x = [...ids].map(i => this.app.van.settledBox([i])).map(q => (q.min.x + q.max.x) / 2), rear = x.filter(v => v > 2).length > x.length / 2;      // stand where most of it shows
      this.look(p => p.id === b.lid ? 'hidden' : ids.has(p.id) ? 'hot' : 'solid', [b.fuses, ...ids], { fit: ids.size ? 1.2 : 2, dir: ids.size ? [rear ? 1 : -1, -.75, .55] : undefined });
      this.point(f);
    } else if (at?.r) {
      const r = this.relay(at.r), b = this.data.boxes[r.box], ids = new Set(r.parts ?? []), x = [...ids].map(i => this.app.van.settledBox([i])).map(q => (q.min.x + q.max.x) / 2), rear = x.filter(v => v > 2).length > x.length / 2, own = r.back ? 'relays_dash' : r.part ?? b.fuses;
      this.look(p => p.id === b.lid || r.back && p.id === 'dash' ? 'hidden' : ids.has(p.id) ? 'hot' : 'solid', [own, ...ids], { fit: ids.size ? 1.2 : 2, dir: ids.size ? [rear ? 1 : -1, -.75, .55] : undefined });
      this.point(r);
    }
    if (say) { this.app.ui.draw(); $('#body').scrollTop = 0; $('#fusetitle')?.focus({ preventScroll: true }); }
  }
  // A tap on a fuse in the van: the nearest slot, if it is near enough
  near(point, id) {
    const box = ROOM[id];
    if (!box || !this.data || this.data.boxes[box].fuses !== id && id !== 'relays_dash') return null;
    const q = this.app.van.root.worldToLocal(point.clone()), at = [q.x, -q.z, q.y], far = o => Math.max(...o.a.map((v, i) => Math.abs(v.reduce((s, x, k) => s + x * (at[k] - o.p[k]), 0)) - o.s[i] / 2));      // how far outside of its body
    const [d, o] = [...this.in(box).map(f => ({ ...f, open: { n: f.n } })), ...this.relays(box).map(r => ({ ...r, open: { r: r.id } }))].map(o => [far(o), o]).sort((a, b) => a[0] - b[0])[0];
    return d < .004 ? o : null;
  }

  // ---- the panel -----------------------------------------------------------------------------------------------------------
  amps(f) { return `${f.amps} A`; }
  color(f) { return f.type === 'A' ? this.data.colors[String(f.amps)] : null; }
  chip(f) { const c = this.color(f); return h('i', { class: 'fchip', style: `background:${c ? PAINT[c] : '#6d747a'}` }); }
  row(f, small) { return h('button', { type: 'button', onclick: () => this.open({ n: f.n }) }, h('span', { class: 'frow' }, this.chip(f), `${f.n} ${f.name}`), h('small', {}, small ?? this.amps(f))); }
  panel() {
    if (!this.data) { this.load().then(() => { if (this.app.ui.tab === 'care') this.app.ui.draw(); }, () => this.app.ui.toast('The fuses did not load. Check your connection.')); return this.at ? [h('p', { class: 'sub', role: 'status' }, 'Loading the fuses')] : null; }
    return this.at?.find ? this.finder() : this.at?.r ? this.relayCard(this.relay(this.at.r)) : this.at?.n ? this.card(this.get(this.at.n)) : this.at?.box ? this.box(this.at.box) : null;
  }
  // On the card of a part: the way to its slots
  door(id) {
    return ROOM[id] ? h('button', { type: 'button', class: 'btn', onclick: () => this.load().then(() => { this.app.ui.open('care'); this.open({ box: ROOM[id] }); }, () => this.app.ui.toast('The fuses did not load. Check your connection.')) }, 'What each fuse feeds') : null;
  }
  // The way in, on the first page of the Care tab
  home() {
    return h('div', { class: 'stack', id: 'fuses' }, h('h2', {}, 'Something went dead?'), h('p', {}, 'Radio, wipers, a window: say what stopped, and see which fuse explains it.'),
      h('button', { type: 'button', class: 'btn go', onclick: () => this.open({ find: true }) }, 'Find the fuse'),
      this.data ? h('div', {}, h('h3', {}, 'Look into a fuse box'), h('div', { class: 'list' }, Object.entries(this.data.boxes).map(([k, b]) => h('button', { type: 'button', onclick: () => this.open({ box: k }) }, b.name, h('small', {}, this.in(k).length === 1 ? '1 fuse' : `${this.in(k).length} fuses`))))) : null);
  }
  source() { const s = this.data.source; return h('p', { class: 'sub' }, 'Slots, amperes and what each fuse feeds are from the ', h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.name), '. It draws the relays without names. Those are from ', h('a', { href: this.data.relays_from.url, target: '_blank', rel: 'noopener' }, this.data.relays_from.name), ', their colors from a photo of the box and Toyota’s catalog.'); }

  finder() {
    const mark = (c, v) => { if (this.marks.get(c) === v) this.marks.delete(c); else this.marks.set(c, v); this.refresh(); };
    const groups = {}, q = this.q.trim().toLowerCase();
    for (const [k, c] of Object.entries(this.data.circuits)) if (!q || c.name.toLowerCase().includes(q) || this.marks.has(k)) (groups[c.group] ??= []).push([k, c]);
    const row = ([k, c]) => h('div', { class: 'mark' }, h('span', { id: 'c-' + k }, c.name), h('div', { role: 'group', 'aria-labelledby': 'c-' + k },
      h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.marks.get(k) === 'dead'), 'data-c': k, 'data-v': 'dead', onclick: () => mark(k, 'dead') }, 'Dead'),
      h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.marks.get(k) === 'ok'), 'data-c': k, 'data-v': 'ok', onclick: () => mark(k, 'ok') }, 'Works')));
    return [
      h('div', { class: 'stack' }, backTo('Care', () => { this.leave(); this.app.ui.draw(); }), h('h2', { id: 'fusetitle', tabindex: '-1' }, 'Find the fuse'), h('p', {}, 'Mark what is dead. Then try two or three other things and mark what still works: that rules fuses out.')),
      h('div', { class: 'stack', id: 'suspects', 'aria-live': 'polite' }, this.answer()),
      h('div', { class: 'stack' }, h('input', { type: 'search', id: 'cfind', placeholder: 'Wipers, horn, windows', autocomplete: 'off', 'aria-label': 'What stopped working', value: this.q, oninput: e => { this.q = e.target.value; this.refresh('cfind'); } }),
        Object.keys(groups).length ? Object.entries(groups).map(([g, L]) => q ? h('div', {}, h('h3', {}, g), L.map(row)) : h('details', { open: this.shut?.[g] ?? L.some(([k]) => this.marks.has(k)), ontoggle: e => { (this.shut ??= {})[g] = e.target.open; } }, h('summary', {}, `${g} (${L.length})`), L.map(row))) : h('p', { class: 'sub', role: 'status' }, 'Nothing by that name. Try another word.')),
      this.source()
    ];
  }
  refresh(id) {
    const y = $('#body').scrollTop, was = document.activeElement?.dataset ?? {}, key = was.c ? `[data-c="${was.c}"][data-v="${was.v}"]` : id ? '#' + id : null;
    this.app.ui.draw();
    $('#body').scrollTop = y;
    const e = key && $(key);
    if (e) { e.focus({ preventScroll: true }); if (id) e.setSelectionRange(e.value.length, e.value.length); }
  }
  answer() {
    const dead = [...this.marks.values()].filter(v => v === 'dead').length, L = this.suspects(), full = L.filter(q => q.hit === dead);
    if (!dead) return [h('p', { class: 'sub' }, 'Nothing marked yet.')];
    const why = q => q.touch ? 'explains it in part' : `${q.size} thing${q.size === 1 ? '' : 's'} on it`;
    return [h('h3', {}, full.length ? 'Look at these first' : 'No single fuse explains all of it'),
      full.length ? null : h('p', { class: 'sub' }, L.length ? 'Two faults at once, a bad ground or a loose plug can look like this. These explain a part of it.' : 'What still works rules every fuse out. Then it is a switch, a relay, a wire or the thing itself.'),
      h('div', { class: 'list' }, (full.length ? full : L).slice(0, 5).map(q => this.row(q.f, `${this.amps(q.f)}, ${why(q)}`))),
      this.next([...this.marks].filter(q => q[1] === 'dead').map(q => q[0])),
      h('button', { type: 'button', class: 'btn', onclick: () => { this.marks.clear(); this.shut = null; this.refresh(); } }, 'Start over')];
  }

  // When the fuse is whole: the relays on the way
  next(dead) {
    const L = this.switching(dead);
    return L.length ? h('div', {}, h('h3', {}, 'Fuse whole? Then the relay'), h('div', { class: 'list' }, L.slice(0, 4).map(r => this.relayRow(r)))) : null;
  }
  relayRow(r) { return h('button', { type: 'button', onclick: () => this.open({ r: r.id }) }, h('span', { class: 'frow' }, h('i', { class: 'fchip', style: `background:${CASE[r.look] ?? '#7b8288'}` }), r.name), h('small', {}, r.back ? 'on the back' : r.part ? 'in a box of its own' : r.look ?? '')); }
  relayCard(r) {
    if (!this.app.plugs.data) this.app.plugs.load().then(() => { if (this.at?.r === r.id) this.app.ui.draw(); }, () => {});
    const { data } = this, b = data.boxes[r.box], real = !/^(Noise|Plug|Block)/.test(r.name) && !r.empty, feeds = real ? [...new Set((r.c ?? []).flatMap(c => this.feeders(c)))].filter(f => f.only !== 'the towing package') : [];
    return [
      h('div', { class: 'stack' }, backTo(b.name, () => this.open({ box: r.box })), h('p', { class: 'sub' }, r.empty ? 'Empty slot' : real ? 'Relay' : 'Gray block'), h('h2', { id: 'fusetitle', tabindex: '-1' }, r.name), h('p', {}, r.say)),
      h('dl', {}, r.look && !r.empty ? [h('dt', {}, 'Looks like'), h('dd', { class: 'frow' }, h('i', { class: 'fchip', style: `background:${CASE[r.look]}` }), `Square block, ${r.look}`)] : null, h('dt', {}, 'Where'), h('dd', {}, r.back ? 'On the back of the junction block, toward the engine. The block has to come out.' : r.where ?? b.where), h('dt', {}, 'How sure'), h('dd', {}, SURE[r.sure]),
        r.num ? [h('dt', {}, 'Toyota number'), h('dd', {}, r.num)] : null),
      this.app.live.door(r.id),
      r.empty ? null : this.app.plugs.relay(r.id),
      r.num === data.same.num ? h('p', {}, `Toyota uses this same relay for many things: ${data.same.uses}. That gives you a free test. Ignition off, swap two of them. If the fault moves with the relay, the relay is bad.`) : null,
      feeds.length ? h('div', {}, h('h3', {}, 'Fuses to check first'), h('div', { class: 'list' }, feeds.slice(0, 6).map(f => this.row(f)))) : null,
      real ? h('p', {}, 'A relay is a switch worked by a coil: a thin wire from your switch wakes it, and it closes the thick wire to the thing itself. Most click when they work. Put a finger on it while somebody works the switch.') : null,
      this.source()
    ];
  }

  box(k) {
    const b = this.data.boxes[k], L = [...this.in(k)].sort((a, c) => a.n - c.n), map = h('div', { class: 'fmap' + (k === 'side' ? ' tall' : ''), onclick: e => this.tapped(e), onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.tapped(e); } } });
    map.innerHTML = this.drawing(k);
    return [
      h('div', { class: 'stack' }, backTo('Care', () => { this.leave(); this.app.ui.draw(); }), h('h2', { id: 'fusetitle', tabindex: '-1' }, b.name), h('p', {}, b.where)),
      h('div', { class: 'stack' }, map, h('p', { class: 'sub' }, k === 'side' || k === 'front' ? 'Seen from above, the front of the van is down. Tap a fuse or a relay, here or in the van.' : 'Seen from the driver’s seat. Tap a fuse or a block, here or in the van.')),
      h('div', { class: 'list' }, L.map(f => this.row(f))),
      h('div', {}, h('h3', {}, k === 'dash' ? 'Relays and blocks' : b.relays.length === 1 ? 'Relay' : 'Relays'), h('div', { class: 'list' }, this.relays(k).map(r => this.relayRow(r)))),
      this.source()
    ];
  }
  tapped(e) { const d = e.target.closest?.('[data-n],[data-r]')?.dataset; if (d?.r) this.open({ r: d.r }); else if (d?.n) this.open({ n: +d.n }); }
  drawing(k, on) {
    const b = this.data.boxes[k], X = b.outline.map(p => p[0]), Y = b.outline.map(p => p[1]), x0 = Math.min(...X) - 14, y0 = Math.min(...Y) - 14, w = Math.max(...X) - x0 + 14, hh = Math.max(...Y) - y0 + 14;
    const rect = (x, y, a, c, r, more) => `<rect x="${x - a / 2}" y="${y - c / 2}" width="${a}" height="${c}" rx="${r}" ${more}/>`;
    const fuse = f => {
      const c = this.color(f), lies = f.lies, [a, d] = f.size ?? (k === 'ac' ? [130, 60] : lies ? k === 'dash' ? [128, 52] : [84, 40] : [40, 84]), t = Math.min(d * .72, a * (f.n > 9 ? .74 : 1), 46);
      return `<g data-n="${f.n}" role="button" tabindex="0" aria-label="${esc(`${f.n}, ${f.name}, ${f.amps} ampere`)}"${on === f.n ? ' class="on"' : ''}>${rect(...f.at, a + 8, d + 8, 8, 'class="hit"')}${rect(...f.at, a, d, 7, `fill="${c ? PAINT[c] : '#6d747a'}"`)}<text x="${f.at[0]}" y="${f.at[1]}" font-size="${t}" fill="${!c || DARK.has(c) ? '#fff' : '#1c1f22'}">${f.n}</text></g>`;
    };
    return `<svg viewBox="${x0} ${y0} ${w} ${hh}" role="group" aria-label="${esc(b.name)}"><polygon class="case" points="${b.outline.map(p => p.join()).join(' ')}"/>${b.relays.map(([x, y, a, c], i) => { const r = b.names[i]; return `<g data-r="${k}:${i}" role="button" tabindex="0" aria-label="${esc(r.name + (/^(Noise|Plug|Block)/.test(r.name) ? '' : ' relay') + (r.empty ? ', empty' : ''))}">${rect(x, y, a + 8, c + 8, 11, 'class="hit"')}${rect(x, y, a, c, 9, r.empty ? 'class="blank"' : `class="relay" style="fill:${CASE[r.look] ?? '#7b8288'}"`)}${r.r ? `<text x="${x}" y="${y}" font-size="${Math.min(44, a * 1.55 / Math.max(2, r.r.length)).toFixed(1)}" fill="${r.empty ? '#9aa1a6' : r.look === 'pale green' || r.look === 'gray' ? '#1c1f22' : '#fff'}">${r.r}</text>` : ''}</g>`; }).join('')}${b.blank.map(([x, y]) => rect(x, y, k === 'dash' ? 128 : 40, k === 'dash' ? 52 : 84, 7, 'class="blank"')).join('')}${this.in(k).map(fuse).join('')}</svg>`;
  }

  card(f) {
    const { data } = this, b = data.boxes[f.box], c = this.color(f), up = this.above(f.n), down = f.behind.map(n => this.get(n)), spare = f.name === 'SPARE', two = this.twin(f), later = [...this.dead(f.n)].filter(k => !f.feeds.includes(k));
    const thing = k => { const q = data.circuits[k], on = this.at.c === k; return h('button', { type: 'button', 'aria-pressed': String(on), onclick: () => this.open({ n: f.n, c: on ? null : k }) }, q.name, h('small', {}, q.parts.length ? on ? 'shown' : 'show it' : 'not in the model')); };
    const others = f.feeds.filter(k => this.feeders(k).length > 1);
    return [
      h('div', { class: 'stack' }, backTo(b.name, () => this.open({ box: f.box })), h('p', { class: 'sub' }, `Fuse ${f.n}`), h('h2', { id: 'fusetitle', tabindex: '-1' }, spare ? `Spare, ${this.amps(f)}` : `${f.name}, ${this.amps(f)}`),
        spare ? h('p', {}, 'It feeds nothing. It waits here for the day another one blows.') : null),
      h('dl', {}, h('dt', {}, 'Looks like'), h('dd', { class: 'frow' }, this.chip(f), c ? `Small blade fuse, ${c}` : f.type === 'B' ? 'Square slow fuse with a window' : 'Large slow fuse'), h('dt', {}, 'Where'), h('dd', {}, b.where),
        two ? [h('dt', {}, 'Towing package'), h('dd', {}, `With it the slot holds ${Math.max(two.amps, f.amps)} A, without it ${Math.min(two.amps, f.amps)} A`)] : f.only ? [h('dt', {}, 'Only with'), h('dd', {}, f.only)] : null),
      f.feeds.length ? h('div', {}, h('h3', {}, 'What it feeds'), h('div', { class: 'list' }, f.feeds.map(thing)), others.length ? h('p', { class: 'sub' }, `${others.length === f.feeds.length && others.length > 1 ? 'All of these have' : others.length === 1 ? `${data.circuits[others[0]].name}: this has` : 'Some of these have'} more than one fuse, so one blown fuse may take only a part of ${others.length === 1 ? 'it' : 'them'}.`) : null) : null,
      down.length ? h('div', {}, h('h3', {}, 'Fuses behind it'), h('div', { class: 'list' }, down.map(q => this.row(q))), h('p', { class: 'sub' }, `If this one blows, ${down.length === 1 ? 'that one gets' : 'they all get'} no current${later.length ? `, and ${later.length} more thing${later.length === 1 ? ' goes' : 's go'} dead` : ''}.`)) : null,
      spare ? null : h('div', {}, h('h3', {}, 'Where its current comes from'), up.length ? h('div', { class: 'list' }, up.map(q => this.row(q))) : h('p', { class: 'sub' }, 'The owner’s manual names no fuse before it.')),
      spare ? null : h('p', {}, 'Ignition off, pull it, look at the strip inside. If it is broken, put in the same amperes. If that one blows too, there is a short, and a stronger fuse would only move the fire into the wire.'),
      h('button', { type: 'button', class: 'btn', onclick: () => { const id = b.fuses; this.leave(); this.app.ui.open('parts'); this.app.select(id); } }, 'Open the part card of these fuses'),
      this.source()
    ];
  }
}

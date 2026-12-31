// Plugs: which wire sits in which pin of a sensor's plug, its color, and where it ends. Facts from wiring sheets for this engine and generation, kept in data/wiring.json
import * as THREE from 'three';
import { h, backTo } from './ui.js';
import { B } from './world.js';

export const PAINT = { BLK: '#1d1f21', BLU: '#2f62c9', BRN: '#7a4a24', GRN: '#2f8f4a', GRY: '#8f979d', LTGRN: '#8ed16a', ORG: '#ee8424', PNK: '#ef9ab8', RED: '#cf2b2b', VIO: '#7b4bb0', WHT: '#f7f7f4', YEL: '#f2cf2a' };
const LIVE = new Set(['IG2', 'EFI', 'AFR', 'GAUGE', 'IGN', 'BATT', 'STOP', 'ALTS']);                   // ends that carry battery voltage with the key on

export class Plugs {
  constructor(app) { Object.assign(this, { app, data: null, at: null }); }
  load() { return this.wait ??= fetch('assets/wiring.json').then(r => r.json()).then(d => { this.data = d; }, e => { this.wait = null; throw e; }); }
  // The plugs of a wire of the van: one, but three sit at the charcoal canister
  of(wire) { return (this.data.also[wire] ?? [wire]).filter(k => this.data.plugs[k]); }
  on(part) { return Object.keys(this.data?.plugs ?? {}).filter(k => this.data.plugs[k].part === part); }
  words(c) { const [a, b] = c.split('/').map(x => this.data.colors[x]); return b ? `${a} with a ${b} stripe` : a; }
  chip(c) {
    const [a, b] = c.split('/').map(x => PAINT[x]);
    return h('i', { class: 'wchip', style: `background:${b ? `linear-gradient(${a} 36%,${b} 36% 64%,${a} 64%)` : a}` });
  }
  to(end) {
    if (/^E\d+-/.test(end)) { const [k, n] = end.split('-'); return `engine computer, plug ${k}, pin ${n} (${this.data.ecu[k][n][1]})`; }
    return this.data.ends[end] ?? end;
  }
  rows(pins) { return h('ul', { class: 'pins' }, pins.map(([n, c, name, to]) => h('li', {}, h('b', { class: 'num' }, n), this.chip(c), h('span', {}, this.words(c), h('small', {}, `${name}: ${this.to(to)}`))))); }
  // One plug as it stands on a card: its wires and a test that needs only a meter
  table(k, bare) {
    const p = this.data.plugs[k], hot = p.pins.filter(q => LIVE.has(q[3])), gnd = k !== 'alternator' && p.pins.find(q => /^G\d/.test(q[3]) || q[3] === 'E2');
    return h('div', { class: 'plug' }, bare ? null : [h('h3', {}, p.name), h('p', { class: 'sub' }, `${p.pins.length === 1 ? 'One wire' : `${p.pins.length} wires`}, ${p.where}.`)], this.rows(p.pins),
      hot.length && k !== 'ecu_power' ? h('p', { class: 'sub' }, `Quick test: pull the plug, key on, engine off. Between pin ${hot[0][0]} (${this.words(hot[0][1])}) and bare metal of the engine a meter should read about 12 volts.${gnd ? ` Then between pin ${hot[0][0]} and pin ${gnd[0]}: the same, or the ground wire is open.` : ''}`) : null,
      p.doubt ? h('p', { class: 'sub' }, p.doubt) : null);
  }
  // What the card of a fault code shows
  card(wires, then) {
    if (!this.data) { this.load().then(then, () => {}); return null; }
    const L = [...new Set(wires.flatMap(w => this.of(w)))];
    return L.length ? h('div', { class: 'stack', id: 'plugs' }, L.length > 3 ? h('details', {}, h('summary', {}, `Wire colors at the ${L.length} plugs`), L.map(k => this.table(k))) : L.map(k => this.table(k)), this.source()) : null;
  }
  source() { return h('p', { class: 'sub' }, this.data.note.replace(' Colors: first the wire, then its stripe.', ''), ' ', 'From: ', ...this.data.sources.flatMap((s, i) => [i ? ', ' : '', h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.name)]), '. Your own wiring manual has the last word.'); }
  // The pins of a relay, by its slot
  relay(slot) {
    const r = Object.values(this.data?.relays ?? {}).find(r => r.slot === slot);
    if (!r) return null;
    const what = { in: 'comes in', out: 'goes out', coil: 'coil', common: 'the fan', rest: 'at rest', 'rest or work': 'one of the two ways' };
    return h('div', {}, h('h3', {}, 'Its pins'), h('ul', { class: 'pins' }, r.pins.map(([n, c, k, to]) => h('li', {}, h('b', { class: 'num' }, n), c ? this.chip(c) : h('i', { class: 'wchip', style: 'background:transparent' }), h('span', {}, `${what[k][0].toUpperCase()}${what[k].slice(1)}: ${this.to(to)}`, c ? h('small', {}, this.words(c)) : null)))));
  }
  // On the card of a part
  door(id) {
    if (!this.data) { this.load().then(() => { const { ui, van } = this.app; if (ui.tab === 'parts' && van.selected === id && this.on(id).length + (id === 'ecu')) ui.draw(); }, () => {}); return null; }
    const L = this.on(id);
    return L.length || id === 'ecu' ? h('button', { type: 'button', class: 'btn', onclick: () => { this.app.ui.open('care'); this.open(id === 'ecu' ? { ecu: true } : L.length === 1 ? { k: L[0] } : { part: id }); } }, id === 'ecu' ? 'Every pin of its plugs' : 'Plug and wire colors') : null;
  }
  home() {
    return h('div', { class: 'stack', id: 'wiring' }, h('h2', {}, 'Which wire is it?'), h('p', {}, 'Colors, pins and ends of the engine’s wires, plug by plug.'), h('button', { type: 'button', class: 'btn', onclick: () => this.load().then(() => this.open({}), () => this.app.ui.toast('The wiring did not load. Check your connection.')) }, 'Look up a plug'));
  }
  open(at) {
    const { ui, care, van } = this.app;
    this.at = at;
    if (at?.k) {
      const p = this.data.plugs[at.k], wire = this.wire(at.k);
      care.show(null);
      care.lines.clear();
      van.selected = null; van.xray = true; van.stateOf = q => q.id === p.part ? 'hot' : q.id === 'ecu' ? 'next' : /^(abs_sensor|hub)_/.test(p.part) && /^(tire|wheel|cap|lugs|rotor|dust|caliper|pads|drum|shoes|hub_f)/.test(q.id) ? 'ghost' : 'solid'; van.look();
      if (wire) care.draw({ wire: [wire] });
      this.app.focus([p.part, ...(wire ? ['ecu'] : [])], { fit: wire ? 1.25 : 2.2, dir: wire ? [-.75, -.35, .75] : undefined });
    } else if (!at) care.show(null);
    ui.draw();
    const b = document.querySelector('#body'); if (b) b.scrollTop = 0;
    document.querySelector('#plugtitle')?.focus({ preventScroll: true });
    this.app.touch();
  }
  // Up close: the plug itself with its single wires, everything in front of it turned to glass
  near(k) {
    const { van, care } = this.app, p = this.data.plugs[k], w = this.wire(k), [a, b, c] = care.data.wires[w].slice(0, 3).map(q => B(...q)), along = (c ?? b).clone().sub(a).normalize(), side = new THREE.Vector3().crossVectors(along, new THREE.Vector3(0, 1, 0));
    if (side.length() < .2) side.set(-1, 0, 0);
    side.normalize(); if (side.x > 0) side.negate();                                        // from the front of the van
    care.lines.clear();
    van.selected = null; van.xray = true; van.stateOf = q => q.id === 'harness_engine' || q.id === p.part ? 'solid' : 'ghost'; van.look();
    const at = a.clone().lerp(b, .35), lift = new THREE.Vector3(0, van.now.lift, 0);
    this.app.mover.go(at.clone().addScaledVector(side, .085).add(new THREE.Vector3(0, .15, 0)).addScaledVector(along, .03).add(lift), at.add(lift), { orbit: true });
    this.app.touch();
  }
  wire(k) { return Object.keys(this.app.care.data?.wires ?? {}).find(w => this.of(w).includes(k)); }
  panel() {
    if (!this.at || !this.data) return null;
    const { data } = this, back = (t, at) => backTo(t, () => this.open(at)), title = t => h('h2', { id: 'plugtitle', tabindex: '-1' }, t);
    if (this.at.k) { const p = data.plugs[this.at.k]; return [h('div', { class: 'stack' }, back('All plugs', {}), title(p.name), h('p', {}, `${p.where[0].toUpperCase()}${p.where.slice(1)}.`)), this.app.care.data?.real?.includes(this.at.k) ? h('div', { class: 'grid' }, h('button', { type: 'button', class: 'btn', onclick: () => this.near(this.at.k) }, 'Look at the plug'), h('button', { type: 'button', class: 'btn', onclick: () => this.open(this.at) }, 'Show its way')) : null, this.table(this.at.k, true), this.source()]; }
    if (this.at.part) return [h('div', { class: 'stack' }, back('All plugs', {}), title(this.app.van.get(this.at.part).name)), ...this.on(this.at.part).map(k => this.table(k)), this.source()];
    if (this.at.ecu) {
      const ends = {};
      for (const [k, p] of Object.entries(data.plugs)) for (const q of p.pins) if (/^E\d+-/.test(q[3])) (ends[q[3]] ??= []).push(k);
      return [h('div', { class: 'stack' }, back('All plugs', {}), title('Engine computer, pin by pin'), h('p', {}, 'Five plugs. The sheets name 98 pins that are in use.')),
        ...Object.entries(data.ecu).map(([k, P]) => h('details', { open: k === 'E12' }, h('summary', {}, `Plug ${k} (${Object.keys(P).length} wires)`), h('ul', { class: 'pins' }, Object.entries(P).map(([n, [c, name]]) => h('li', {}, h('b', { class: 'num' }, n), this.chip(c), h('span', {}, `${this.words(c)}`, h('small', {}, `${name}${ends[`${k}-${n}`] ? `: ${ends[`${k}-${n}`].map(x => data.plugs[x].name).join(', ')}` : ''}`))))))), this.source()];
    }
    const G = {};
    for (const [k, p] of Object.entries(data.plugs)) (G[/^coil|^inj/.test(k) ? 'Coils and injectors' : k === 'alternator' ? 'Alternator' : /gear|drum|speed|brake|abs/.test(k) ? 'Gearbox, speed, brakes' : /purge|close|test|vapor|pump/.test(k) ? 'Fuel and fuel vapor' : k === 'ecu_power' ? 'Engine computer' : 'Engine sensors and valves'] ??= []).push(k);
    return [h('div', { class: 'stack' }, back('Care', null), title('Plugs and wires'), h('p', {}, 'Pick a plug. Its wires show with their colors, and the way to the computer lights up.')),
      ...Object.entries(G).map(([g, L]) => h('details', { open: g === 'Engine sensors and valves' }, h('summary', {}, `${g} (${L.length})`), h('div', { class: 'list' }, L.map(k => h('button', { type: 'button', onclick: () => this.open({ k }) }, data.plugs[k].name, h('small', {}, `${data.plugs[k].pins.length} ${data.plugs[k].pins.length === 1 ? 'wire' : 'wires'}`)))))),
      h('button', { type: 'button', class: 'btn', onclick: () => this.open({ ecu: true }) }, 'Engine computer, pin by pin'), this.source()];
  }
  leave() { if (this.at) { this.at = null; this.app.care.show(null); } }
}

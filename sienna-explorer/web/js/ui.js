// The control panel: Van, Wrench, Stories, Look and Parts tabs.
import { SRC, SRC_COL } from './van.js';
import { STORIES, VIEWS } from './stories.js';
import { FLUID } from './shop.js';
import { Trace } from './trace.js';
import { sound } from './sound.js';
import { quality } from './world.js';
import { today, years } from './care.js';
import { CSS, limit, page, sheet } from './sheet.js';

export const $ = s => document.querySelector(s);
export function h(tag, at = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(at)) {
    if (v === false || v == null) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style') e.style.cssText = v;
    else if (k in e && k !== 'list' && typeof v !== 'string') e[k] = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
}
// The page's own small drawings: 24 by 24, one line weight
const ICONS = {
  van: '<path d="M4.6 17H3.4a1 1 0 0 1-1-1v-2.6l2.3-1.2 3-4.1A2.4 2.4 0 0 1 9.600 7.100H18.700a2.200 2.200 0 0 1 2.200 1.800l.8 4.300V16a1 1 0 0 1-1 1h-1.300M9.200 17h5.800M4.900 12.200h16.600M12.600 7.200v5"/><circle cx="6.900" cy="17" r="2.100"/><circle cx="17.200" cy="17" r="2.100"/>',
  wrench: '<path d="M20.300 7.200l-3 3-2.900-.6-.6-2.900 3-3a5 5 0 0 0-6.500 6.300L4 16.300a2.500 2.500 0 0 0 3.600 3.600l6.400-6.300a5 5 0 0 0 6.300-6.400z"/>',
  engine: '<path d="M6.800 3.300h10.400v7.400H6.800zM6.800 5.900h10.400M6.800 8.200h10.400M10.900 10.700v3.100M13.100 10.700v3.100"/><circle cx="12" cy="17.200" r="3.500"/><circle cx="12" cy="17.200" r=".9"/>',
  care: '<path d="M8.700 4.700H6.500A1.700 1.700 0 0 0 4.800 6.400v12.900A1.700 1.700 0 0 0 6.500 21h11a1.700 1.700 0 0 0 1.700-1.700V6.400a1.700 1.700 0 0 0-1.700-1.700h-2.200M8.700 3h6.600v3.400H8.700zM8.600 13.600l2.500 2.500 4.400-5"/>',
  stories: '<rect x="3" y="4.800" width="18" height="14.400" rx="2"/><path d="M10.200 8.900v6.200l5-3.100z"/>',
  look: '<path d="M2.300 12S5.700 5.600 12 5.600 21.700 12 21.700 12 18.300 18.400 12 18.400 2.300 12 2.300 12z"/><circle cx="12" cy="12" r="2.900"/>',
  parts: '<path d="M12 2.900l7.900 4.550v9.100L12 21.100l-7.900-4.550v-9.100z"/><circle cx="12" cy="12" r="3.700"/>',
  factory: '<path d="M3.500 20V10.500l5 3v-3l5 3V6h7v14z"/>',
  build: '<path d="M12 9.700l6.300 3.400v5.300L12 21.800l-6.300-3.400v-5.300zM5.700 13.100l6.300 3.400 6.300-3.400M12 16.500v5.300M12 2.200v4.600M9.900 4.900L12 6.900l2.100-2"/>',
  back: '<path d="M14.700 5.500L8.200 12l6.500 6.500"/>',
  play: '<path fill="currentColor" d="M8.200 5.800v12.400l9.800-6.200z"/>',
  pause: '<path fill="currentColor" d="M7.400 6h2.900v12H7.400zM13.700 6h2.900v12h-2.900z"/>'
};
export function icon(name) { const e = document.createElement('span'); e.className = 'ic'; e.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`; return e; }
export const backTo = (text, go) => h('button', { type: 'button', class: 'back', onclick: go }, icon('back'), text);
const TQ = { sie: 'Toyota’s workshop sheets for the Sienna of these years', om: 'the 2003 Sienna owner’s manual', eng: 'Toyota’s repair manual for this engine, RM917E', cam: 'Toyota’s repair manual for this engine in the Camry, RM915E', aus: 'Toyota’s repair manual for the Australian Camry with this engine and gearbox, ACRM033V2', sis: 'Toyota’s repair manual for the 3.3 liter sister of this engine, RM1088E', box: 'Toyota’s repair manual for the gearbox A541E, August 2002' };
const torque = (shop, id) => {
  const L = shop.tight(id), s = shop.svc(id), src = [...new Set([s.tq, ...s.fx.map(g => g.tq)].filter(Boolean).map(q => TQ[q[0]]))].join(' and ');
  return L.length > 1 ? [h('ul', { class: 'fx tq' }, L.map(x => { const [a, b] = x.split(': '); return h('li', {}, h('b', {}, a), h('span', {}, b)); })), h('p', { class: 'sub' }, `From ${src}.`)] : L.length ? h('p', { class: 'sub', style: 'margin-top:8px' }, `Tighten to ${L[0].replace(/ plus (\d+)°/, ', then turn another $1°')}. From ${src}.`) : null;
};
const mm = v => Math.round(v * 1000).toLocaleString('en-US');
const KEY = 'sienna-measurements';
const PAINTS = [['Red over tan, as in your photo', [.220, .0085, .0022], .35, 1], ['Red', [.220, .0085, .0022], .35, 0], ['White', [.72, .72, .70], 0, 0], ['Silver', [.46, .47, .48], .75, 0], ['Dark blue', [.018, .045, .12], .45, 0], ['Dark green', [.018, .075, .045], .4, 0]];
const SOURCES = [['Length, width, height, wheelbase', 'https://www.truedelta.com/Toyota-Sienna/specs-275-2003', 'TrueDelta'], ['Track widths, ground clearance', 'https://www.thecarconnection.com/specifications/toyota_sienna_2003', 'The Car Connection'], ['Engine bore, stroke, layout', 'https://en.wikipedia.org/wiki/Toyota_MZ_engine', 'Wikipedia, Toyota MZ engine'], ['Wheel nut torque, center caps, fluids', 'https://assets.sia.toyota.com/publications/en/om-s/OM45410U/pdf/OM45410U.pdf', '2003 Sienna owner’s manual'], ['Engine sizes, bolt counts and torques', 'https://gitlab.com/ToyotaManuals/camryjun2004', 'Toyota RM917E and RM915E, copies on GitLab'], ['Wheel bolt circle', 'https://wheel-sizes.com/bolt-pattern/toyota/sienna/2003/', 'Wheel-Sizes'], ['Radiator size', 'https://www.mishimoto.com/2001-2003-toyota-sienna-replacement-radiator.html', 'Mishimoto'], ['Fuse box positions', 'https://www.autogenius.info/toyota-sienna-first-generation-mk1-xl10-2001-2003-fuse-box-diagram/', 'AutoGenius']];

export class UI {
  constructor(app) {
    this.app = app;
    this.tab = 'van';
    this.q = '';
    this.sys = '';
    try { this.meas = JSON.parse(localStorage.getItem(KEY)) ?? {}; } catch { this.meas = {}; }
    app.van.measured = this.meas;
    const tabs = [['van', 'Van'], ['wrench', 'Wrench'], ['engine', 'Engine'], ...(location.hash === '#factory' ? [['factory', 'Factory']] : []), ['care', 'Care'], ['stories', 'Stories'], ['look', 'Look'], ['parts', 'Parts']];
    $('#tabs').append(...tabs.map(([k, t]) => h('button', { type: 'button', role: 'tab', id: 'tab-' + k, 'data-k': k, 'aria-controls': 'body', onclick: () => this.open(k) }, icon(k), h('span', {}, t))));
    $('#tabs').addEventListener('keydown', e => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      const i = tabs.findIndex(t => t[0] === this.tab), n = tabs[(i + d + tabs.length) % tabs.length][0];
      this.open(n);
      $('#tab-' + n).focus();
      e.preventDefault();
    });
    $('#body').setAttribute('role', 'tabpanel');
    $('#rays').onclick = () => this.rays(!this.app.trace.on);
    if (!Trace.able(app.renderer)) $('#rays').remove();
    $('#mode').append(...[['walk', 'Walk'], ['orbit', 'Orbit']].map(([k, t]) => h('button', { type: 'button', 'data-k': k, onclick: () => app.mode(k) }, t)));
    this.sheet = matchMedia('(max-width:820px)').matches ? 'half' : 'full';
    $('#grip').addEventListener('click', () => this.setSheet(this.sheet === 'min' ? 'half' : 'min'));
    this.setSheet(this.sheet);
    this.open('van');
  }

  setSheet(s) {
    this.sheet = s;
    const px = s === 'min' ? 76 : Math.round(Math.min(innerHeight * .46, 400));
    document.documentElement.style.setProperty('--sheet', px + 'px');
    $('#grip').setAttribute('aria-expanded', s !== 'min');
    this.app.resize?.();
  }

  open(k) {
    const same = k === this.tab;
    if (this.app.lab?.part && k !== 'parts' && k !== 'look') this.app.lab.close(true);
    this.tab = k;
    if (k !== 'care') { this.app.fuses?.leave(); this.app.plugs?.leave(); this.app.live?.leave(); }
    if (!same && k !== 'care' && (this.app.care?.code || this.app.care?.lit)) { this.duty = null; this.app.care.show(null); }
    if (k === 'care' && this.app.story) this.app.stop(true);
    if ((k === 'wrench' || k === 'engine' || k === 'factory') && this.app.story) this.app.stop(true);
    if (k === 'factory') { this.app.lab.leave(); this.app.factory.enter(); } else this.app.factory.leave();
    if (k === 'engine') this.app.lab.enter(); else if (k !== 'look' && !this.app.lab.part) this.app.lab.leave();
    if (k === 'wrench' || k === 'van' || k === 'stories' || k === 'care') this.app.shop.enter(k === 'wrench');
    if (this.sheet === 'min') this.setSheet('half');
    document.querySelectorAll('#tabs button').forEach(b => { const on = b.dataset.k === k; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; });
    $('#body').setAttribute('aria-labelledby', 'tab-' + k);
    this.draw();
    if (!same) $('#body').scrollTop = 0;
  }

  draw() {
    const b = $('#body'), y = b.scrollTop;
    b.replaceChildren(...this[this.tab]().filter(Boolean));
    b.scrollTop = y;
    this.sync();
  }

  // Refresh pressed states and slider positions without rebuilding
  sync() {
    const { van, mover } = this.app;
    document.querySelectorAll('#mode button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === mover.mode));
    document.querySelectorAll('[data-t]').forEach(b => {
      const on = van.target[b.dataset.t] > .5;
      b.setAttribute('aria-pressed', on);
      b.textContent = `${on ? 'Close' : 'Open'} ${b.dataset.n}`;
    });
    document.querySelectorAll('input[data-s]').forEach(i => {
      const v = van.target[i.dataset.s];
      if (document.activeElement !== i || Math.abs(i.value - v) > .02) i.value = v;
      i.style.setProperty('--v', 100 * (i.value - i.min) / (i.max - i.min) + '%');
      i.closest('.slide').querySelector('output').textContent = i.dataset.s === 'lift' ? (v < .01 ? 'On the ground' : `${v.toFixed(2)} m up`) : v < .01 ? 'Together' : v > .99 ? 'Fully apart' : `${Math.round(v * 100)}%`;
    });
  }

  slider(key, name, max) {
    return h('div', { class: 'slide' }, h('label', { for: 's-' + key }, name, h('output', { for: 's-' + key })),
      h('input', { type: 'range', id: 's-' + key, min: '0', max: String(max), step: '0.01', 'data-s': key, oninput: e => this.app.slide(key, +e.target.value) }));
  }

  van() {
    const T = (k, n) => h('button', { type: 'button', class: 'btn', 'data-t': k, 'data-n': n, onclick: () => this.app.toggle(k) });
    return [
      h('div', { class: 'grid' }, T('hood', 'hood'), T('hatch', 'hatch'), T('doors', 'front doors'), T('slides', 'sliding doors')),
      this.slider('lift', 'Lift the van', 1.75),
      this.slider('explode', 'Take the van apart', 1),
      this.slider('engine', 'Take the engine apart', 1),
      h('div', {}, h('h3', {}, 'Go to'), h('div', { class: 'grid' }, Object.entries(VIEWS).map(([k, v]) => h('button', { type: 'button', class: 'btn', onclick: () => this.app.goTo(k) }, v.label)))),
      h('button', { type: 'button', class: 'btn', onclick: () => this.app.reset() }, 'Put everything back')
    ];
  }

  engine() { return this.app.lab.panel(); }
  factory() { return this.app.factory.panel(); }

  // ---- ray tracing -----------------------------------------------------------------------------------------------
  rays(on) {
    const { trace } = this.app;
    if (on && this.app.look.style !== 'photo') this.app.style('photo');
    trace.set(on);
    const e = $('#trace');
    e.hidden = !on;
    e.querySelector('button').onclick = () => this.savePicture();
    $('#hint').classList.toggle('off', on);
    $('#rays')?.setAttribute('aria-pressed', String(on));
    if (this.tab === 'look') this.draw();
  }
  traceNote(t) {
    const e = $('#trace'), { trace } = this.app;
    e.querySelector('p').textContent = t;
    e.querySelector('i').style.width = 100 * Math.min(1, trace.samples / 600) + '%';
    e.querySelector('button').disabled = trace.samples < 8;
  }
  savePicture() {
    const { trace, renderer } = this.app;
    if (trace.samples < 1) return;
    trace.paint(renderer);
    renderer.domElement.toBlob(b => {
      const a = h('a', { href: URL.createObjectURL(b), download: 'sienna-ray-traced.png' });
      document.body.append(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      this.toast('Picture saved to your downloads.');
    }, 'image/png');
  }

  // ---- Wrench: the mechanic simulator --------------------------------------------------------------------------------
  work = {
    busy: () => { if (this.tab === 'wrench') this.draw(); },
    step: (id, n, of) => { this.at = { id, n, of }; if (this.tab === 'wrench') this.draw(); }
  };
  wrench() {
    const { shop, van } = this.app, name = id => id === '@engine' ? 'Lower the engine out' : van.get(id).name;
    const list = (ids, max = 6) => h('div', { class: 'list' }, ids.slice(0, max).map(id => h('button', { type: 'button', onclick: () => this.app.select(id, true) }, name(id))), ids.length > max ? h('p', { class: 'sub', style: 'padding:8px' }, `and ${ids.length - max} more`) : null);
    const count = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
    if (shop.task) {
      const a = this.at;
      return [h('div', { class: 'stack' }, h('p', { class: 'sub', role: 'status' }, a ? `${a.n} of ${a.of}` : 'Working'), h('h2', {}, a ? name(a.id) : shop.lifting ? 'Lower the engine out' : van.selected ? name(van.selected) : 'Working'),
        a ? h('div', { class: 'prog solid' }, h('i', { style: `width:${100 * a.n / a.of}%` })) : null,
        h('button', { type: 'button', class: 'btn', onclick: e => { shop.stop(); e.currentTarget.disabled = true; } }, 'Stop after this part'))];
    }
    this.at = null;
    const off = shop.taken.length, held = shop.held, id = van.selected, out = [];
    if (shop.job && !id) out.push(...this.jobCard(shop.job, name));
    else if (id) out.push(...this.bench(van.get(id), name, list, count));
    else {
      const saved = off ? [] : shop.saved();
      out.push(h('p', {}, 'Click any part on the van to see what holds it. Click a ringed bolt to undo just that one.'),
        saved.length ? h('button', { type: 'button', class: 'btn', onclick: () => { shop.restore(saved); this.draw(); } }, `Pick up where you left off (${count(saved.length, 'part')} off)`) : null,
        h('div', {}, h('h3', {}, 'Jobs'), h('div', { class: 'list' }, shop.data.jobs.map(j => { const n = shop.jobLeft(j).length; return h('button', { type: 'button', onclick: () => { shop.job = j; this.draw(); $('#body').scrollTop = 0; } }, j.name, h('small', {}, n ? count(n, 'step') : 'Done')); }))));
    }
    if (off) out.push(h('div', {}, h('h3', {}, `${count(off, 'part')} off the van`), id ? null : list([...shop.taken].reverse(), 5), h('button', { type: 'button', class: 'btn wide', onclick: () => shop.allBack() }, 'Put everything back on')));
    out.push(h('div', {}, h('h3', {}, 'Tool in your hand'), h('div', { class: 'stack' },
      h('select', { 'aria-label': 'Tool in your hand', onchange: e => { shop.hold(e.target.value || null); this.draw(); } }, h('option', { value: '' }, 'Pick the right one for me'), Object.entries(shop.tools).filter(([k]) => k !== 'hand').map(([k, t]) => h('option', { value: k, selected: k === held }, t.name))),
      h('p', { class: 'sub' }, held ? shop.tools[held].use + '.' : 'You can also click a tool on the wall by the workbench to pick it up.'))));
    const sw = (on, t, sub, fn) => h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(on), onclick: () => { fn(!on); shop.look(); this.app.touch(); this.draw(); } }, h('span', {}, t, h('small', {}, sub)));
    out.push(h('div', {}, sw(shop.rules, 'Real shop rules', shop.rules ? 'The tool must fit, and parts come off in order' : 'Off: any tool takes off any part, in any order', v => { shop.rules = v; }),
      sw(sound.on, 'Sound', 'Ratchet, impact gun, clips', v => { sound.on = v; })));
    out.push(h('p', { class: 'sub' }, 'Engine bolt counts and torques come from Toyota’s repair manuals for this V6 in the Camry, not from the Sienna’s own manual. Socket sizes and all other bolt counts are typical for a Toyota of this age. Check your van’s manual before you order or tighten anything.'));
    return out;
  }

  // A film of this job or fault code, directed from the same tables
  watch(kind, x, text = 'Watch the film') { return h('button', { type: 'button', class: 'btn', onclick: () => this.app.film.start(kind, x) }, text); }
  // The job on paper
  async paper(j) {
    const { care } = this.app;
    for (const k of ['numbers', 'notes']) await new Promise(r => { if (care[k](r)) r(); });
    const el = sheet(this.app, j), d = h('dialog', { id: 'paper', 'aria-label': `Job sheet: ${j.name}` });
    const save = () => { const a = h('a', { href: URL.createObjectURL(new Blob([page(el, j.name)], { type: 'text/html' })), download: `sienna-${j.id}.html` }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); this.toast('Job sheet saved to your downloads.'); };
    const host = h('div');
    host.attachShadow({ mode: 'open' }).append(h('style', {}, CSS), el);                          // its own small world, so the page's style and the sheet's do not mix
    d.append(
      h('div', { class: 'row bar2' }, h('button', { type: 'button', class: 'btn go', onclick: () => window.print() }, 'Print'), h('button', { type: 'button', class: 'btn', onclick: save }, 'Save as a file'), h('button', { type: 'button', class: 'btn', onclick: () => d.close() }, 'Close')), host);
    d.addEventListener('close', () => d.remove());
    document.body.append(d);
    d.showModal();
  }
  both(j) { return j.id === 'all' ? null : h('div', {}, h('h3', {}, 'Films'), h('div', { class: 'grid' }, this.watch('job', j, 'Taking it off'), this.watch('back', j, 'Putting it back')), h('button', { type: 'button', class: 'btn', style: 'width:100%;margin-top:8px', onclick: () => this.paper(j) }, 'Job sheet to print')); }

  jobCard(j, name) {
    const { shop, van } = this.app, left = shop.jobLeft(j), nxt = left[0];
    const leave = backTo('All jobs', () => { shop.job = null; this.draw(); });
    if (!nxt) return [h('div', { class: 'stack' }, leave, h('h2', {}, j.name), h('p', {}, j.id === 'engine' ? 'Engine, gearbox and front frame stand on the jack. Keep going if you like: every part on them still comes off.' : 'It is off. Put everything back on when you have had a look.')), this.both(j)];
    return [h('div', { class: 'stack' }, leave, h('h2', {}, j.name), h('p', { class: 'sub' }, `${left.length} step${left.length > 1 ? 's' : ''} left`)),
      h('ol', { class: 'steps' }, left.slice(0, 7).map((id, i) => h('li', { class: i ? '' : 'on' }, h('button', { type: 'button', onclick: () => id === '@engine' ? shop.goSee(id) : this.app.select(id, true) }, name(id), id === '@engine' ? null : h('small', {}, this.holds(id)))))),
      left.length > 7 ? h('p', { class: 'sub' }, `Then ${left.length - 7} more.`) : null,
      h('div', { class: 'grid' }, h('button', { type: 'button', class: 'btn go', onclick: () => shop.doChain([nxt]) }, 'Do the next step'), h('button', { type: 'button', class: 'btn', onclick: () => shop.doChain(left) }, 'Do the whole job')),
      this.both(j)];
  }
  holds(id) {
    const { shop, van } = this.app, g = shop.svc(id).fx, n = van.get(id).fx.length;
    const t = [...new Set(g.map(x => shop.toolName(x)))];
    return t.length === 1 ? (g[0].t === 'hand' ? 'By hand' : `${n} × ${t[0]}`) : t.slice(0, 2).join(' and ');
  }

  bench(p, name, list, count) {
    const { shop, van } = this.app, s = shop.svc(p.id), off = shop.isOff(p.id), block = off ? [] : shop.blockers(p.id), wait = off ? shop.waiting(p.id) : [];
    const left = shop.left(p.id).length, chain = block.length && shop.rules ? shop.chain([p.id]) : [], fluid = !off && s.prep && !shop.drained.has(s.prep) ? FLUID[s.prep] : null;
    const kind = { lug: 'nut', nut: 'nut', hex: 'bolt', screw: 'screw', clip: 'clip', clamp: 'clamp', flare: 'line nut', plug: 'plug', weld: 'weld' };
    const rows = s.fx.map((g, gi) => { const L = p.fx.filter(f => f.gi === gi), n = L.filter(f => f.u < 1).length, w = kind[g.k];
      return h('li', { class: off || !n ? 'done' : '' }, h('b', {}, w ? `${L.length} ${w}${L.length > 1 ? 's' : ''}` : s.self ? 'Unscrews' : 'Lifts off'), h('span', {}, shop.toolName(g)), h('small', {}, off || !n ? 'Undone' : n < L.length ? `${n} left` : '')); });
    return [
      h('div', { class: 'stack' }, backTo(shop.job ? 'Back to the job' : 'Back', () => this.app.select(null)), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name),
        h('p', {}, off ? 'It is off the van.' : p.fn ?? ''), s.warn ? h('p', { class: 'warn' }, s.warn) : null, s.note ? h('p', { class: 'sub' }, s.note) : null),
      h('div', {}, h('h3', {}, 'What holds it'), h('ul', { class: 'fx' }, rows), shop.tight(p.id).length > 1 ? h('h3', { style: 'margin-top:14px' }, 'Torque') : null, torque(shop, p.id),
        fluid ? h('p', { class: 'sub', style: 'margin-top:8px' }, `${fluid[1]} first. ${fluid[2]}`) : null),
      this.tips(p.id),
      block.length && shop.rules ? h('div', {}, h('h3', {}, 'In the way'), list(block)) : null,
      wait.length && shop.rules ? h('div', {}, h('h3', {}, 'Goes back on before this'), list(wait)) : null,
      h('div', { class: 'grid' },
        off ? h('button', { type: 'button', class: 'btn go', disabled: wait.length > 0 && shop.rules, onclick: () => shop.tryBack(p.id) }, 'Put it back')
          : chain.length > 1 ? h('button', { type: 'button', class: 'btn go', onclick: () => shop.doChain(chain) }, `Clear the way and take it off (${count(chain.length, 'part')})`)
            : h('button', { type: 'button', class: 'btn go', onclick: () => shop.doOne(p.id) }, left < p.fx.length ? 'Finish taking it off' : 'Take it off'),
        h('button', { type: 'button', class: 'btn', onclick: () => shop.goSee(p.id) }, 'Go to it'))
    ];
  }

  // Toyota's word on putting it back: care, gaskets, what to measure
  tips(id) {
    const N = this.app.care.notes(() => { if (this.app.van.selected === id) this.draw(); })?.[id];
    if (!N) return null;
    return h('div', { class: 'stack', id: 'tips' },
      N.on ? [h('h3', {}, 'When it goes back on'), N.on.map(([t, src]) => h('p', {}, t, ' ', h('small', { class: 'sub' }, src)))] : null,
      N.new ? [h('h3', {}, 'Buy new'), h('ul', { class: 'fx tq' }, N.new.map(([w, no]) => h('li', {}, h('b', {}, w), h('span', {}, no))))] : null,
      N.check ? [h('h3', {}, 'Measure'), h('ul', { class: 'fx tq' }, N.check.map(c => h('li', {}, h('b', {}, c[0]), h('span', {}, limit(c), ' ', h('small', {}, c[4])))))] : null);
  }

  // ---- Care: fault codes and the service log ---------------------------------------------------------------------------
  care() {
    const { care, van, shop, fuses, plugs, live } = this.app, slots = live.panel() ?? plugs.panel() ?? fuses.panel();
    if (slots) return slots;
    if (!care.data) { care.load().then(() => { if (this.tab === 'care') this.draw(); }, () => this.toast('The fault codes did not load. Check your connection.')); return [h('p', { class: 'sub', role: 'status' }, 'Loading the fault codes')]; }
    return care.code ? this.codeCard(care.code) : this.logging ? this.logForm() : this.duty ? this.dutyCard(this.duty) : [
      h('div', { class: 'stack' }, h('h2', {}, 'Warning light on?'), h('p', {}, 'Type the code from your code reader. The parts it can mean light up, and so does their wire.'),
        h('input', { type: 'search', id: 'code', placeholder: 'P0301, misfire, sensor', autocapitalize: 'characters', autocomplete: 'off', spellcheck: false, 'aria-label': 'Fault code or word', value: this.cq ?? '', oninput: e => { this.cq = e.target.value; this.codes(); } }),
        h('div', { id: 'codes' }, this.codeList())),
      fuses.home(),
      live.home(),
      plugs.home(),
      this.dutyList(),
      h('div', { class: 'stack' }, h('h2', {}, 'Service log'),
        h('p', { class: 'sub' }, care.log.length ? `${care.log.length} ${care.log.length === 1 ? 'entry' : 'entries'}${care.odo() ? `, last reading ${care.odo().toLocaleString('en-US')} miles` : ''}.` : 'Write down what was done and when. Parts you replaced then look their own age, not the van’s.'),
        h('button', { type: 'button', class: 'btn go', onclick: () => this.write() }, 'Write an entry'),
        care.log.length ? h('ul', { class: 'log' }, care.log.map(e => this.logRow(e))) : null,
        h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(care.real), onclick: () => { care.setReal(!care.real); this.draw(); } }, h('span', {}, 'Show the van at its real age', h('small', {}, 'Everything as old as the van, except what the log says was replaced')))),
      h('div', { class: 'stack' }, h('p', { class: 'sub' }, 'The log is kept in this browser only. Save a copy now and then, and before you change phones or computers.'),
        h('div', { class: 'grid' }, h('button', { type: 'button', class: 'btn', disabled: !care.log.length, onclick: () => this.saveLog() }, 'Save a copy'),
          h('button', { type: 'button', class: 'btn', onclick: e => e.currentTarget.nextElementSibling.click() }, 'Load a copy'), h('input', { type: 'file', accept: '.json,application/json', hidden: true, 'aria-label': 'Log file', onchange: e => this.loadLog(e.target.files[0]) })))
    ];
  }
  // Toyota's schedule against the log
  dutyList() {
    const { care } = this.app, L = care.duties(), at = care.miles(), of = k => L.filter(q => q.d.state === k);
    const row = q => h('button', { type: 'button', onclick: () => { this.duty = q.x; care.light(q.x.parts); this.draw(); $('#body').scrollTop = 0; $('#dutytitle')?.focus({ preventScroll: true }); } }, q.x.name, h('small', {}, this.when(q.d)));
    const box = (t, k, open) => { const M = of(k); return M.length ? open ? h('div', {}, h('h3', {}, t), h('div', { class: 'list' + (k === 'due' ? ' due' : '') }, M.map(row))) : h('details', {}, h('summary', {}, `${t} (${M.length})`), h('div', { class: 'list' }, M.map(row))) : null; };
    return h('div', { class: 'stack', id: 'duties' }, h('h2', {}, 'What is due'),
      h('p', { class: 'sub' }, 'From Toyota’s own 2003 schedule for this van and your log.'),
      h('label', {}, 'Miles on the van today', h('input', { type: 'number', inputmode: 'numeric', min: '1', max: '999999', id: 'miles', placeholder: 'Read it off the dash', value: at ? String(at) : '', onchange: e => { care.setMiles(e.target.value); this.draw(); } })),
      h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(care.hard), onclick: () => { care.setHard(!care.hard); this.draw(); } }, h('span', {}, 'Hard use', h('small', {}, 'Dusty or rough roads, towing, a roof carrier, or short trips in freezing cold'))),
      box('Due now', 'due', true), box('Coming up', 'soon', true), box('Nothing in your log', 'none', !of('due').length && !!at), box('Taken care of', 'ok', false),
      h('p', { class: 'sub' }, h('a', { href: care.plan.source.url, target: '_blank', rel: 'noopener' }, 'Toyota’s guide'), at > care.plan.source.last ? ` ends at ${care.plan.source.last.toLocaleString('en-US')} miles. From there we go on with the same steps, which is our reading, not Toyota’s.` : ', as printed in May 2002.'));
  }
  when(d) {
    const n = x => Math.abs(x).toLocaleString('en-US'), days = x => x < 60 ? `${x} day${x === 1 ? '' : 's'}` : x < 730 ? `${Math.round(x / 30.4)} months` : `${Math.round(x / 365.25)} years`;
    if (d.state === 'none') return d.was ? `Last wanted at ${n(d.was)}` : `First at ${n(d.every[0])}`;
    if (d.left != null && d.left <= 0) return d.left ? `${n(d.left)} miles over` : 'Now';
    if (d.days <= 0) return d.days ? `${days(-d.days)} over` : 'Today';
    return d.left != null && d.left / d.every[0] < d.days / 30.4 / d.every[1] ? `In ${n(d.left)} miles` : `In ${days(d.days)}`;
  }
  dutyCard(x) {
    const { care, shop } = this.app, d = care.due(x), n = v => v.toLocaleString('en-US'), day = s => new Date(s + 'T12:00').toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }), job = x.job && shop.data.jobs.find(j => j.id === x.job);
    if (!d) { this.duty = null; return this.care(); }
    const what = { replace: 'Replace it', inspect: 'Inspect it', rotate: 'Rotate them', tighten: 'Tighten them' }[x.do];
    return [
      h('div', { class: 'stack' }, backTo('All that is due', () => { this.duty = null; care.show(null); this.draw(); }),
        h('h2', { id: 'dutytitle', tabindex: '-1' }, x.name), h('p', {}, x.say)),
      h('dl', {}, h('dt', {}, 'What to do'), h('dd', {}, what), h('dt', {}, 'How often'), h('dd', {}, `Every ${n(d.every[0])} miles or ${d.every[1]} months, whichever comes first${x.first && !(care.hard && x.hard) ? `. The first time at ${n(x.first[0])}` : ''}`),
        h('dt', {}, 'Last time'), h('dd', {}, d.last ? `${day(d.last.date)}${d.last.miles != null ? `, at ${n(d.last.miles)} miles` : ''}` : d.was ? `Nothing in your log. By the schedule it was wanted at ${n(d.was)} miles` : 'Nothing in your log'),
        d.last ? [h('dt', {}, 'Next time'), h('dd', {}, `${d.miles != null ? `${n(d.miles)} miles or ` : ''}${day(d.day)}`)] : null),
      h('div', { class: 'grid' }, h('button', { type: 'button', class: 'btn go', onclick: () => { care.show(null); this.duty = null; this.write({ pick: 'due:' + x.id, kind: x.do === 'replace' ? 'new' : 'checked' }); } }, 'Write it down as done'), h('button', { type: 'button', class: 'btn', onclick: () => care.light(x.parts) }, 'Show me where')),
      job ? this.both(job) : null,
      job ? h('button', { type: 'button', class: 'btn', onclick: () => { this.open('wrench'); shop.job = job; this.draw(); } }, 'Practice it') : null,
      h('p', { class: 'sub' }, h('a', { href: `${care.plan.source.url}#page=${x.page + 3}`, target: '_blank', rel: 'noopener' }, `Toyota’s guide, page ${x.page}`), '. Whoever does the work decides on the van itself.')
    ];
  }
  codeList() {
    const { care } = this.app, hit = care.find(this.cq ?? ''), out = [];
    if (!hit.length) return [h('p', { class: 'sub', role: 'status' }, 'Not in the list yet. It covers the engine and gearbox codes of this V6. The van’s own manual will add the rest.')];
    if (!(this.cq ?? '').trim()) return Object.entries(Object.groupBy ? Object.groupBy(hit, c => c.group) : hit.reduce((m, c) => ((m[c.group] ??= []).push(c), m), {})).map(([g, L]) => h('details', {}, h('summary', {}, `${g} (${L.length})`), h('div', { class: 'list' }, L.map(c => this.codeRow(c)))));
    out.push(h('div', { class: 'list' }, hit.slice(0, 12).map(c => this.codeRow(c))));
    if (hit.length > 12) out.push(h('p', { class: 'sub' }, `and ${hit.length - 12} more. Type a little more.`));
    return out;
  }
  codeRow(c) { return h('button', { type: 'button', onclick: () => { this.app.care.show(c); this.draw(); $('#body').scrollTop = 0; $('#codetitle')?.focus({ preventScroll: true }); } }, c.title, h('small', {}, c.code)); }
  codes() { $('#codes')?.replaceChildren(...this.codeList()); }
  codeCard(c) {
    const { care, van } = this.app, s = care.data.sources[c.src];
    return [
      h('div', { class: 'stack' }, backTo('All codes', () => { care.show(null); this.draw(); }),
        h('p', { class: 'sub' }, c.code), h('h2', { id: 'codetitle', tabindex: '-1' }, c.title), h('p', {}, c.says), this.watch('code', c)),
      h('div', {}, h('h3', {}, 'What to check, easy things first'), h('ol', { class: 'steps' }, c.check.map(([t, id], i) => h('li', { class: i ? '' : 'on' }, h('button', { type: 'button', onclick: () => this.app.focus([id], { fit: 2.2 }) }, t, h('small', {}, van.get(id).name)))))),
      this.app.plugs.card(c.wire, () => { if (this.tab === 'care' && care.code === c) this.draw(); }),
      h('p', { class: 'sub' }, c.wire.some(w => care.data.guess.includes(w)) ? 'The yellow line is the wire from the part to the engine computer. The place of its plug and its way are our estimate, the colors and pins are not.' : 'The yellow line is the wire from the part to the engine computer. Its plug stands where it belongs. The way in between is our estimate, the colors and pins are not.'),
      h('p', { class: 'sub' }, 'From: ', s.url ? h('a', { href: s.url, target: '_blank', rel: 'noopener' }, s.name) : s.name, `, ${s.note}. A code names a circuit, not a broken part: test before you buy.`),
      h('button', { type: 'button', class: 'btn', onclick: () => { const ids = c.check.map(x => x[1]).filter(i => !/harness|ecu/.test(i)); care.show(null); this.write({ what: `${c.code}: ${c.title}`, pick: ids[0] }); } }, 'Write what you did in the log')
    ];
  }
  // Toyota's number of a part, with its successor, and what tells several of them apart
  numbers(id) {
    const N = this.app.care.numbers(() => { if (this.tab === 'parts' && this.app.van.selected === id) this.draw(); }), L = N?.parts[id];
    if (!N) return null;
    if (!L) return h('div', {}, h('h3', {}, 'Toyota part number'), h('p', { class: 'sub' }, 'Not found yet for this part.'));
    return h('div', {}, h('h3', {}, `Toyota part number${L.length > 1 ? 's' : ''}`), h('ul', { class: 'log' }, L.map(r => h('li', {}, h('b', { class: 'num' }, r.now ?? (r.num || 'Several')), h('small', {}, [r.name, r.qty > 1 ? `${r.qty} needed` : null, r.spec || null, r.now ? `Replaces ${r.num}` : null].filter(Boolean).join('. ')),
        r.num && h('button', { type: 'button', class: 'btn quiet', 'aria-label': `Copy ${r.now ?? r.num}`, onclick: () => navigator.clipboard.writeText(r.now ?? r.num).then(() => this.toast('Copied.'), () => this.toast(r.now ?? r.num)) }, 'Copy')))),
      h('p', { class: 'sub' }, 'From a Toyota dealer catalog, 2003 Sienna 3.0L: ', h('a', { href: N.base + L[0].page, target: '_blank', rel: 'noopener' }, 'see the page'), '. Have the shop check it against your VIN before you buy.'));
  }
  write(e = {}) { this.logging = { date: today(), miles: this.app.care.miles() || '', what: '', pick: '', note: '', ...e }; if (this.tab === 'care') { this.draw(); $('#body').scrollTop = 0; } else this.open('care'); }
  logRow(e) {
    const { care, van } = this.app;
    return h('li', {}, h('b', {}, e.what || van.get(e.parts[0]).name), h('small', {}, [new Date(e.date + 'T12:00').toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }), e.miles != null ? `${e.miles.toLocaleString('en-US')} miles` : null, e.due ? null : e.parts.length ? (e.fresh ? 'replaced' : 'checked') : null].filter(Boolean).join(', ')),
      e.note ? h('p', { class: 'sub' }, e.note) : null,
      h('button', { type: 'button', class: 'btn quiet', 'aria-label': `Remove ${e.what || van.get(e.parts[0]).name}`, onclick: () => { care.drop(e.id); this.draw(); this.toast('Removed.'); } }, 'Remove'));
  }
  logForm() {
    const { care, van, shop } = this.app, f = this.logging, jobs = shop.data.jobs.filter(j => !['engine', 'all'].includes(j.id)), all = [...van.parts.values()].sort((a, b) => a.name.localeCompare(b.name));
    const at = (k, el) => { el.addEventListener('input', () => { f[k] = el.value; }); return el; };
    const send = e => {
      e.preventDefault();
      const j = jobs.find(j => 'job:' + j.id === f.pick), x = care.plan.items.find(x => 'due:' + x.id === f.pick), ids = x ? x.parts : j ? j.parts : f.pick ? [f.pick] : [], fresh = f.kind !== 'checked';
      const done = x && (x.do !== 'replace' || fresh), said = x && `${x.name}${{ replace: fresh ? ', new' : ', checked', inspect: ', checked', tighten: ', tightened' }[x.do] ?? ''}`;
      if (!care.add({ date: f.date, miles: f.miles, what: f.what || said || (j ? j.name : ''), parts: ids, fresh: x ? x.do === 'replace' && !x.fluid && fresh : fresh, note: f.note, due: done ? [x.id] : [] })) return this.toast('Say what was done, on a day that is not in the future.');
      this.logging = null;
      this.draw();
      this.toast(care.saved ? 'Written down.' : 'Kept for now. This browser will not store it, so save a copy.');
    };
    return [h('form', { class: 'stack', onsubmit: send },
      backTo('Back', () => { this.logging = null; this.draw(); }), h('h2', {}, 'What was done?'),
      h('label', {}, 'Job or part', at('pick', h('select', { id: 'l-pick' }, h('option', { value: '' }, 'Something else'), h('optgroup', { label: 'Toyota’s schedule' }, care.plan.items.filter(x => care.every(x)).map(x => h('option', { value: 'due:' + x.id, selected: f.pick === 'due:' + x.id }, x.name))), h('optgroup', { label: 'Jobs' }, jobs.map(j => h('option', { value: 'job:' + j.id, selected: f.pick === 'job:' + j.id }, j.name))), h('optgroup', { label: 'Parts' }, all.map(p => h('option', { value: p.id, selected: f.pick === p.id }, p.name)))))),
      h('label', {}, 'In your words', at('what', h('input', { type: 'text', id: 'l-what', maxlength: '120', value: f.what, placeholder: 'Oil change, 5W-30' }))),
      h('div', { class: 'seg in', role: 'group', 'aria-label': 'What happened to the part' }, [['new', 'Replaced'], ['checked', 'Checked or cleaned']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String((f.kind ?? 'new') === k), onclick: e => { f.kind = k; e.currentTarget.parentNode.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === e.currentTarget))); } }, t))),
      h('div', { class: 'grid' }, h('label', {}, 'Date', at('date', h('input', { type: 'date', id: 'l-date', max: today(), value: f.date }))), h('label', {}, 'Miles', at('miles', h('input', { type: 'number', inputmode: 'numeric', min: '0', max: '999999', id: 'l-miles', value: String(f.miles) })))),
      h('label', {}, 'Note', at('note', h('textarea', { id: 'l-note', rows: '3', maxlength: '500', placeholder: 'Part number, brand, what it looked like' }, f.note))),
      h('button', { class: 'btn go' }, 'Write it down'))];
  }
  saveLog() {
    const a = h('a', { href: URL.createObjectURL(new Blob([this.app.care.file()], { type: 'application/json' })), download: `sienna-log-${today()}.json` });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    this.toast('Copy saved to your downloads.');
  }
  async loadLog(f) {
    if (!f) return;
    try { const n = this.app.care.merge(JSON.parse(await f.text())); this.toast(n ? `${n} ${n === 1 ? 'entry' : 'entries'} added.` : 'Nothing new in that file.'); } catch { this.toast('That is not a log file.'); }
    this.draw();
  }
  history(id) {
    const L = this.app.care.of(id), last = L.find(e => e.fresh), y = last && years(last.date);
    return h('div', { class: 'stack' }, h('h3', { style: 'margin:0' }, 'Service log'), h('p', { class: 'sub' }, last ? `Replaced ${y < .12 ? 'just now' : y < 1.5 ? `${Math.max(1, Math.round(y * 12))} month${Math.round(y * 12) > 1 ? 's' : ''} ago` : `${Math.round(y)} years ago`}${last.miles != null ? `, at ${last.miles.toLocaleString('en-US')} miles` : ''}.` : L.length ? 'Checked, never replaced so far.' : 'Nothing written down yet.'),
      h('button', { type: 'button', class: 'btn', onclick: () => this.write({ pick: id }) }, 'Write in the log'));
  }

  stories() {
    const { story, step } = this.app;
    if (!story) {
      return [
        h('div', { class: 'stack' }, h('h3', { style: 'margin:0' }, 'Film'),
          h('button', { type: 'button', class: 'card clip', onclick: () => this.app.film.start('reel') }, h('img', { src: 'clips/reel.jpg', alt: '', loading: 'lazy' }), h('div', {}, h('b', {}, 'The van, part by part'), h('span', {}, 'A minute, played live. Pause it and scrub.'))),
          h('p', { class: 'sub' }, 'Repair jobs and fault codes have films too. Open one on the Wrench or Care tab.'),
          this.clips?.map(c => h('button', { type: 'button', class: 'btn', onclick: () => this.play(c) }, c.title))),
        h('div', { class: 'stack' }, h('h3', { style: 'margin:0' }, 'Step by step'), STORIES.map(s => h('button', { type: 'button', class: 'card', onclick: () => this.app.start(s.id) }, h('b', {}, s.title), h('span', {}, s.lead))))
      ];
    }
    const s = story.steps[step], last = step === story.steps.length - 1;
    return [h('div', { class: 'step' },
      h('div', { class: 'prog', role: 'img', 'aria-label': `Step ${step + 1} of ${story.steps.length}` }, story.steps.map((_, i) => h('i', { class: i <= step ? 'on' : '' }))),
      h('p', { class: 'sub' }, `${story.title}, ${step + 1} of ${story.steps.length}`),
      h('h2', { tabindex: '-1', id: 'steptitle' }, s.t), h('p', {}, s.p),
      s.run ? this.gasKey() : null,
      h('div', { class: 'nav' },
        h('button', { type: 'button', class: 'btn', onclick: () => step ? this.app.goStep(step - 1) : this.app.stop() }, step ? 'Back' : 'Leave'),
        last ? null : h('button', { type: 'button', class: 'btn go', onclick: () => this.app.goStep(step + 1) }, 'Next'),
        step ? h('button', { type: 'button', class: last ? 'btn go' : 'btn', onclick: () => this.app.stop() }, last ? 'Finish' : 'Leave') : null,
        s.job ? h('button', { type: 'button', class: 'btn', onclick: () => { const j = this.app.shop.data.jobs.find(j => j.id === s.job); this.open('wrench'); this.app.shop.job = j; this.draw(); } }, 'Do it yourself') : null))];
  }

  gasKey() {
    return h('div', { class: 'key', style: 'grid-template-columns:auto 1fr auto 1fr' }, [['#3aa0ff', 'Intake'], ['#9a4dff', 'Compression'], ['#ff6a00', 'Power'], ['#8d8478', 'Exhaust']].flatMap(([c, t]) => [h('i', { style: 'background:' + c }), h('span', {}, t)]));
  }

  play(c) {
    const d = $('#cinema'), v = d.querySelector('video');
    v.src = 'clips/' + c.file;
    v.poster = 'clips/' + c.poster;
    for (const t of v.textTracks) { t.mode = 'disabled'; while (t.cues?.length) t.removeCue(t.cues[0]); }
    if (c.captions) { const t = v.textTracks[0] ?? v.addTextTrack('captions', 'English', 'en'); t.mode = 'showing'; for (const q of c.captions) t.addCue(new VTTCue(...q)); }
    d.setAttribute('aria-label', c.title);
    d.showModal();
    v.play().catch(() => {});
    d.addEventListener('close', () => { v.pause(); v.removeAttribute('src'); v.load(); }, { once: true });
  }

  look() {
    const { van, look, lab } = this.app;
    const sw = (on, name, sub, fn) => h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(on), onclick: e => { const v = e.currentTarget.getAttribute('aria-checked') !== 'true'; e.currentTarget.setAttribute('aria-checked', v); fn(v); } }, h('span', {}, name, h('small', {}, sub)));
    const count = {};
    for (const p of van.parts.values()) { const s = van.srcOf(p); count[s] = (count[s] ?? 0) + 1; }
    return [
      h('div', {}, h('h3', {}, 'Style'), h('div', { class: 'seg in', role: 'group', 'aria-label': 'Style' }, [['photo', 'Photo'], ['cad', 'CAD'], ['ink', 'Ink'], ['blueprint', 'Blueprint']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(look.style === k), onclick: () => this.app.style(k) }, t)))),
      h('div', {},
        !lab.on && sw(van.xray, 'See through the body', 'Panels and glass turn to outlines', v => { van.xray = v; van.look(); }),
        !lab.on && sw(van.truth, 'Truth colors', 'Shows where each size came from', v => { van.truth = v; van.look(); this.draw(); }),
        look.style === 'photo' && Trace.able(this.app.renderer) && !document.body.classList.contains('moving') ? sw(this.app.trace.on, 'Ray tracing', 'Real light, bounce by bounce. Hold still and it sharpens. Needs a strong graphics chip', v => this.rays(v)) : null,
        this.app.trace.on ? sw(this.app.trace.blur, 'Camera blur', 'Keeps the middle sharp, like a photo lens', v => { this.app.trace.blur = v; this.app.trace.state = 'wait'; }) : null,
        look.style === 'photo' ? sw(look.ao, 'Soft corner shadows', 'Looks better, runs slower', v => { look.ao = v; this.app.touch(); }) : null,
        look.style === 'photo' && !lab.on && !quality.low ? sw(look.shine, 'Floor reflections', 'The sealed floor mirrors the van. Draws everything twice', v => { look.shine = v; this.app.touch(); }) : null,
        look.style === 'photo' && !lab.on ? sw(look.glow, 'Lamp glow and haze', 'Bright lamps bloom and the air near them shows. Needs soft corner shadows', v => { look.glow = v; this.app.touch(); }) : null),
      van.truth && !lab.on ? h('div', { class: 'stack' }, h('div', { class: 'key' }, Object.keys(SRC).filter(k => count[k]).flatMap(k => [h('i', { style: 'background:' + SRC_COL[k] }), h('span', {}, SRC[k]), h('b', {}, String(count[k]))])),
        h('p', { class: 'sub' }, 'Measure a part on your own van and enter it on the Parts tab. It turns green here.'),
        h('ul', { class: 'src' }, SOURCES.map(([t, u, n]) => h('li', {}, t + ': ', h('a', { href: u, target: '_blank', rel: 'noopener' }, n))))) : null,
      h('div', { class: 'slide' }, h('label', { for: 'wear' }, 'Age', h('output', { id: 'wearo' }, this.wearText())),
        h('input', { type: 'range', id: 'wear', min: '0', max: '1', step: '0.01', value: String(this.app.wear), style: `--v:${this.app.wear * 100}%`, oninput: e => { this.app.setWear(+e.target.value); e.target.style.setProperty('--v', e.target.value * 100 + '%'); $('#wearo').textContent = this.wearText(); } }),
        h('p', { class: 'sub' }, 'Dirt, fade and rust are painted by a formula, not copied from your van.')),
      !lab.on && h('div', {}, h('h3', {}, 'Paint'), h('div', { class: 'sw' }, PAINTS.map(([n, c, m, two], i) => h('button', { type: 'button', 'aria-label': n, title: n, 'aria-pressed': String(this.app.paint === i), style: `background:${two ? `linear-gradient(${css(c)} 0 62%,#b3a78c 62%)` : css(c)}`, onclick: () => { this.app.paint = i; van.paint(c, m, two); this.draw(); } }))))
    ];
  }
  wearText() { const y = Math.round(this.app.wear * 23); return y ? `${y} year${y > 1 ? 's' : ''} of hard use` : 'Clean, lightly used'; }

  parts() {
    const { van } = this.app, sel = van.selected && van.get(van.selected);
    if (this.app.lab.part) return this.app.lab.panel();
    if (sel) return this.part(sel);
    const all = [...van.parts.values()], sys = [...new Set(all.map(p => p.system))].sort();
    const list = h('div', { class: 'list' }), n = h('p', { class: 'sub', role: 'status' });
    const fill = () => {
      const q = this.q.trim().toLowerCase();
      const hit = all.filter(p => (!this.sys || p.system === this.sys) && (!q || (p.name + ' ' + p.system + ' ' + (p.fn ?? '')).toLowerCase().includes(q))).sort((a, b) => a.name.localeCompare(b.name));
      n.textContent = hit.length ? `${hit.length} parts` : 'No part matches. Try a shorter word.';
      list.replaceChildren(...hit.map(p => h('button', { type: 'button', onclick: () => this.app.select(p.id, true) }, p.name, h('i', { title: SRC[van.srcOf(p)], style: 'background:' + SRC_COL[van.srcOf(p)] }))));
    };
    fill();
    const done = Object.keys(this.meas).length;
    return [
      h('div', { class: 'stack' },
        h('input', { type: 'search', placeholder: 'Find a part', 'aria-label': 'Find a part', value: this.q, oninput: e => { this.q = e.target.value; fill(); } }),
        h('select', { 'aria-label': 'System', onchange: e => { this.sys = e.target.value; fill(); } }, h('option', { value: '' }, 'All systems'), sys.map(s => h('option', { value: s, selected: s === this.sys }, s)))),
      done ? h('div', { class: 'stack' }, h('p', { class: 'sub' }, `You have measured ${done} part${done > 1 ? 's' : ''}. Copy the list to send your numbers back for the next build.`), h('button', { type: 'button', class: 'btn', onclick: () => this.copy() }, 'Copy my measurements')) : null,
      this.specs && !this.q && !this.sys ? h('details', {}, h('summary', {}, `Checked against published numbers: ${this.specs.rows.filter(r => r.ok).length} of ${this.specs.rows.length} match`),
        h('p', { class: 'sub' }, 'Measured on the model itself, not copied from the spec sheet. Engine numbers are from Toyota’s repair manual for this V6 in the Camry. Everything not listed here is shaped from drawings, photos or by eye.'),
        h('ul', { class: 'fx' }, this.specs.rows.map(r => this.spec(r, true)))) : null,
      n, list];
  }

  part(p) {
    const { van } = this.app, m = this.meas[p.id], s = van.srcOf(p), size = m ? [m.l, m.w, m.h].map(v => v / 1000) : p.size;
    const act = { hood: 'hood', hatch: 'hatch', door_f: 'doors', door_s: 'slides' }[p.id.replace(/_[lr]$/, '')];
    const inp = ['l', 'w', 'h'].map((k, i) => h('input', { type: 'number', inputmode: 'numeric', min: '1', max: '6000', step: '1', id: 'm-' + k, value: m ? String(m[k]) : '', placeholder: String(Math.round(p.size[i] * 1000)) }));
    const spec = (this.specs?.rows ?? []).filter(r => r.ids.includes(p.id));
    const names = { door_f: ['front doors'], hood: ['hood'], hatch: ['hatch'], door_s: ['sliding doors'] }[p.id.replace(/_[lr]$/, '')];
    return [
      h('div', { class: 'stack' }, backTo('All parts', () => this.app.select(null)), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name), h('p', {}, p.fn ?? ''), p.note ? h('p', { class: 'sub' }, p.note) : null),
      h('div', {}, h('button', { type: 'button', class: 'btn go wide', id: 'build', style: 'margin:0', onclick: () => this.app.lab.build(p.id) }, icon('build'), 'Open 3D build'), h('p', { class: 'sub', style: 'margin-top:6px' }, 'Its pieces, how it works, and how it sits on the van.')),
      this.app.fuses.door(p.id),
      this.app.plugs.door(p.id),
      this.app.live.door(p.id),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn', onclick: () => this.app.focus([p.id], { fit: 1.7 }) }, 'Go to it'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.app.solo === p.id), onclick: () => this.app.isolate(p.id) }, this.app.solo === p.id ? 'Show the rest' : 'Show only this'),
        act ? h('button', { type: 'button', class: 'btn', 'data-t': act, 'data-n': names[0], onclick: () => this.app.toggle(act) }) : null),
      h('dl', {}, h('dt', {}, 'System'), h('dd', {}, p.system), h('dt', {}, 'Size'), h('dd', {}, `${size.map(mm).join(' × ')} mm`), h('dt', {}, 'Source'), h('dd', {}, h('span', { class: 'tag' }, h('i', { style: 'background:' + SRC_COL[s] }), SRC[s]))),
      this.numbers(p.id),
      this.app.shop.svc(p.id) && this.app.shop.tight(p.id).length ? h('div', {}, h('h3', {}, 'Torque'), torque(this.app.shop, p.id)) : null,
      spec.length ? h('div', {}, h('h3', {}, 'Checked against published numbers'), h('ul', { class: 'fx' }, spec.map(r => this.spec(r)))) : null,
      this.history(p.id),
      h('form', { class: 'stack', onsubmit: e => { e.preventDefault(); this.save(p, inp.map(i => +i.value)); } },
        h('h3', { style: 'margin:0' }, 'Measured it on your van?'),
        h('div', { class: 'trio' }, ['Length', 'Width', 'Height'].map((t, i) => h('label', {}, t + ' (mm)', inp[i]))),
        h('p', { class: 'sub' }, 'Length runs front to back, width side to side.'),
        h('div', { class: 'row' }, h('button', { class: 'btn' }, 'Save'), m ? h('button', { type: 'button', class: 'btn', onclick: () => this.save(p, null) }, 'Remove') : null))
    ];
  }

  spec(r, link) {
    const u = r.unit ? ' ' + r.unit : '';
    return h('li', { class: 'spec' }, link ? h('button', { type: 'button', onclick: () => this.app.select(r.ids[0], true) }, r.what) : h('b', {}, r.what), h('span', {}, `Spec ${r.want}${u}`), h('span', {}, r.got == null ? 'Not found in the model' : `Model ${r.got}${u}`), h('i', { class: r.ok ? 'yes' : 'no' }, r.ok ? 'Match' : 'Off'),
      link ? null : h('a', { href: this.specs.sources[r.src][1], target: '_blank', rel: 'noopener' }, this.specs.sources[r.src][0]));
  }

  save(p, v) {
    if (v && v.some(x => !(x > 0 && x <= 6000))) return this.toast('Enter all three sizes in millimeters.');
    if (v) this.meas[p.id] = { l: v[0], w: v[1], h: v[2] }; else delete this.meas[p.id];
    try { localStorage.setItem(KEY, JSON.stringify(this.meas)); this.toast(v ? 'Saved on this device.' : 'Removed.'); } catch { this.toast('Kept for now. This browser will not store it.'); }
    this.app.van.look();
    this.draw();
  }

  async copy() {
    const t = JSON.stringify(this.meas, null, 1);
    try { await navigator.clipboard.writeText(t); this.toast('Copied.'); } catch {
      const a = h('textarea', { readOnly: true, 'aria-label': 'Your measurements', style: 'width:100%;height:120px;font-size:16px' }, t);
      $('#body').prepend(a); a.select(); this.toast('Copy the selected text.');
    }
  }

  toast(t) {
    const e = $('#toast');
    e.textContent = t;
    e.classList.add('on');
    clearTimeout(this.tt);
    this.tt = setTimeout(() => e.classList.remove('on'), 2600);
  }
}
const css = c => `rgb(${c.map(x => Math.round(255 * (x <= .0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - .055))).join(',')})`;

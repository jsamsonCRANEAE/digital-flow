// The control panel: Van, Stories, Look and Parts tabs.
import { SRC, SRC_COL } from './van.js';
import { STORIES, VIEWS } from './stories.js';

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
const mm = v => Math.round(v * 1000).toLocaleString('en-US');
const KEY = 'sienna-measurements';
const PAINTS = [['Red over tan, as in your photo', [.215, .010, .006], .35, 1], ['Red', [.215, .010, .006], .35, 0], ['White', [.72, .72, .70], 0, 0], ['Silver', [.46, .47, .48], .75, 0], ['Dark blue', [.018, .045, .12], .45, 0], ['Dark green', [.018, .075, .045], .4, 0]];
const SOURCES = [['Length, width, height, wheelbase', 'https://www.truedelta.com/Toyota-Sienna/specs-275-2003', 'TrueDelta'], ['Track widths, ground clearance', 'https://www.thecarconnection.com/specifications/toyota_sienna_2003', 'The Car Connection'], ['Engine bore, stroke, layout', 'https://en.wikipedia.org/wiki/Toyota_MZ_engine', 'Wikipedia, Toyota MZ engine']];

export class UI {
  constructor(app) {
    this.app = app;
    this.tab = 'van';
    this.q = '';
    this.sys = '';
    try { this.meas = JSON.parse(localStorage.getItem(KEY)) ?? {}; } catch { this.meas = {}; }
    app.van.measured = this.meas;
    const tabs = [['van', 'Van'], ['stories', 'Stories'], ['look', 'Look'], ['parts', 'Parts']];
    $('#tabs').append(...tabs.map(([k, t]) => h('button', { type: 'button', role: 'tab', id: 'tab-' + k, 'data-k': k, 'aria-controls': 'body', onclick: () => this.open(k) }, t)));
    $('#tabs').addEventListener('keydown', e => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      const i = tabs.findIndex(t => t[0] === this.tab), n = tabs[(i + d + tabs.length) % tabs.length][0];
      this.open(n);
      $('#tab-' + n).focus();
      e.preventDefault();
    });
    $('#body').setAttribute('role', 'tabpanel');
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
    this.tab = k;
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

  stories() {
    const { story, step } = this.app;
    if (!story) {
      return [
        h('div', { class: 'stack' }, STORIES.map(s => h('button', { type: 'button', class: 'card', onclick: () => this.app.start(s.id) }, h('b', {}, s.title), h('span', {}, s.lead)))),
        this.clips?.length ? h('div', {}, h('h3', {}, 'Rendered clips'), h('div', { class: 'stack' }, this.clips.map(c => h('button', { type: 'button', class: 'card clip', onclick: () => this.play(c) }, h('img', { src: 'clips/' + c.poster, alt: '', loading: 'lazy' }), h('div', {}, h('b', {}, c.title), h('span', {}, c.made)))))) : null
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
        step ? h('button', { type: 'button', class: last ? 'btn go' : 'btn', onclick: () => this.app.stop() }, last ? 'Finish' : 'Leave') : null))];
  }

  gasKey() {
    return h('div', { class: 'key', style: 'grid-template-columns:auto 1fr auto 1fr' }, [['#3aa0ff', 'Intake'], ['#9a4dff', 'Compression'], ['#ff6a00', 'Power'], ['#8d8478', 'Exhaust']].flatMap(([c, t]) => [h('i', { style: 'background:' + c }), h('span', {}, t)]));
  }

  play(c) {
    const d = $('#cinema'), v = d.querySelector('video');
    v.src = 'clips/' + c.file;
    v.poster = 'clips/' + c.poster;
    d.setAttribute('aria-label', c.title);
    d.showModal();
    v.play().catch(() => {});
    d.addEventListener('close', () => { v.pause(); v.removeAttribute('src'); v.load(); }, { once: true });
  }

  look() {
    const { van, look } = this.app;
    const sw = (on, name, sub, fn) => h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(on), onclick: e => { const v = e.currentTarget.getAttribute('aria-checked') !== 'true'; e.currentTarget.setAttribute('aria-checked', v); fn(v); } }, h('span', {}, name, h('small', {}, sub)));
    const count = {};
    for (const p of van.parts.values()) { const s = van.srcOf(p); count[s] = (count[s] ?? 0) + 1; }
    return [
      h('div', {}, h('h3', {}, 'Style'), h('div', { class: 'seg in', role: 'group', 'aria-label': 'Style' }, [['photo', 'Photo'], ['ink', 'Ink'], ['blueprint', 'Blueprint']].map(([k, t]) => h('button', { type: 'button', 'aria-pressed': String(look.style === k), onclick: () => this.app.style(k) }, t)))),
      h('div', {},
        sw(van.xray, 'See through the body', 'Panels and glass turn to outlines', v => { van.xray = v; van.look(); }),
        sw(van.truth, 'Truth colors', 'Shows where each size came from', v => { van.truth = v; van.look(); this.draw(); }),
        look.style === 'photo' ? sw(look.ao, 'Soft corner shadows', 'Looks better, runs slower', v => { look.ao = v; this.app.touch(); }) : null),
      van.truth ? h('div', { class: 'stack' }, h('div', { class: 'key' }, Object.keys(SRC).filter(k => count[k]).flatMap(k => [h('i', { style: 'background:' + SRC_COL[k] }), h('span', {}, SRC[k]), h('b', {}, String(count[k]))])),
        h('p', { class: 'sub' }, 'Measure a part on your own van and enter it on the Parts tab. It turns green here.'),
        h('ul', { class: 'src' }, SOURCES.map(([t, u, n]) => h('li', {}, t + ': ', h('a', { href: u, target: '_blank', rel: 'noopener' }, n))))) : null,
      h('div', { class: 'slide' }, h('label', { for: 'wear' }, 'Age', h('output', { id: 'wearo' }, this.wearText())),
        h('input', { type: 'range', id: 'wear', min: '0', max: '1', step: '0.01', value: String(this.app.wear), style: `--v:${this.app.wear * 100}%`, oninput: e => { this.app.setWear(+e.target.value); e.target.style.setProperty('--v', e.target.value * 100 + '%'); $('#wearo').textContent = this.wearText(); } }),
        h('p', { class: 'sub' }, 'Dirt, fade and rust are painted by a formula, not copied from your van.')),
      h('div', {}, h('h3', {}, 'Paint'), h('div', { class: 'sw' }, PAINTS.map(([n, c, m, two], i) => h('button', { type: 'button', 'aria-label': n, title: n, 'aria-pressed': String(this.app.paint === i), style: `background:${two ? `linear-gradient(${css(c)} 0 62%,#b3a78c 62%)` : css(c)}`, onclick: () => { this.app.paint = i; van.paint(c, m, two); this.draw(); } }))))
    ];
  }
  wearText() { const y = Math.round(this.app.wear * 23); return y ? `${y} year${y > 1 ? 's' : ''} of use` : 'Showroom'; }

  parts() {
    const { van } = this.app, sel = van.selected && van.get(van.selected);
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
      n, list];
  }

  part(p) {
    const { van } = this.app, m = this.meas[p.id], s = van.srcOf(p), size = m ? [m.l, m.w, m.h].map(v => v / 1000) : p.size;
    const act = { hood: 'hood', hatch: 'hatch', door_f: 'doors', door_s: 'slides' }[p.id.replace(/_[lr]$/, '')];
    const inp = ['l', 'w', 'h'].map((k, i) => h('input', { type: 'number', inputmode: 'numeric', min: '1', max: '6000', step: '1', id: 'm-' + k, value: m ? String(m[k]) : '', placeholder: String(Math.round(p.size[i] * 1000)) }));
    const names = { door_f: ['front doors'], hood: ['hood'], hatch: ['hatch'], door_s: ['sliding doors'] }[p.id.replace(/_[lr]$/, '')];
    return [
      h('div', { class: 'stack' }, h('button', { type: 'button', class: 'btn', style: 'align-self:flex-start', onclick: () => this.app.select(null) }, 'All parts'), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name), h('p', {}, p.fn ?? ''), p.note ? h('p', { class: 'sub' }, p.note) : null),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn go', onclick: () => this.app.focus([p.id], { fit: 1.7 }) }, 'Go to it'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.app.solo === p.id), onclick: () => this.app.isolate(p.id) }, this.app.solo === p.id ? 'Show the rest' : 'Show only this'),
        act ? h('button', { type: 'button', class: 'btn', 'data-t': act, 'data-n': names[0], onclick: () => this.app.toggle(act) }) : null),
      h('dl', {}, h('dt', {}, 'System'), h('dd', {}, p.system), h('dt', {}, 'Size'), h('dd', {}, `${size.map(mm).join(' × ')} mm`), h('dt', {}, 'Source'), h('dd', {}, h('span', { class: 'tag' }, h('i', { style: 'background:' + SRC_COL[s] }), SRC[s]))),
      h('form', { class: 'stack', onsubmit: e => { e.preventDefault(); this.save(p, inp.map(i => +i.value)); } },
        h('h3', { style: 'margin:0' }, 'Measured it on your van?'),
        h('div', { class: 'trio' }, ['Length', 'Width', 'Height'].map((t, i) => h('label', {}, t + ' (mm)', inp[i]))),
        h('p', { class: 'sub' }, 'Length runs front to back, width side to side.'),
        h('div', { class: 'row' }, h('button', { class: 'btn' }, 'Save'), m ? h('button', { type: 'button', class: 'btn', onclick: () => this.save(p, null) }, 'Remove') : null))
    ];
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

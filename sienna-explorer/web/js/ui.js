// The control panel: Van, Wrench, Stories, Look and Parts tabs.
import { SRC, SRC_COL } from './van.js';
import { STORIES, VIEWS } from './stories.js';
import { FLUID } from './shop.js';
import { Trace } from './trace.js';
import { sound } from './sound.js';
import { quality } from './world.js';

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
const TQ = { om: 'the 2003 Sienna owner’s manual', eng: 'Toyota’s repair manual for this engine, RM917E', cam: 'Toyota’s repair manual for this engine in the Camry, RM915E', box: 'Toyota’s repair manual for the gearbox A541E, August 2002' };
const torque = ([src, n, deg]) => `Tighten to ${n} N·m (${n < 14 ? Math.round(n * 8.851) + ' in·lbf' : Math.round(n * .7376) + ' ft·lbf'})${deg ? `, then turn another ${deg}°` : ''}. From ${TQ[src]}.`;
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
    const tabs = [['van', 'Van'], ['wrench', 'Wrench'], ['engine', 'Engine'], ...(location.hash === '#factory' ? [['factory', 'Factory']] : []), ['stories', 'Stories'], ['look', 'Look'], ['parts', 'Parts']];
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
    this.tab = k;
    if ((k === 'wrench' || k === 'engine' || k === 'factory') && this.app.story) this.app.stop(true);
    if (k === 'factory') { this.app.lab.leave(); this.app.factory.enter(); } else this.app.factory.leave();
    if (k === 'engine') this.app.lab.enter(); else if (k !== 'look') this.app.lab.leave();
    if (k === 'wrench' || k === 'van' || k === 'stories') this.app.shop.enter(k === 'wrench');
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

  jobCard(j, name) {
    const { shop, van } = this.app, left = shop.jobLeft(j), nxt = left[0];
    const leave = h('button', { type: 'button', class: 'btn', style: 'align-self:flex-start', onclick: () => { shop.job = null; this.draw(); } }, 'All jobs');
    if (!nxt) return [h('div', { class: 'stack' }, leave, h('h2', {}, j.name), h('p', {}, j.id === 'engine' ? 'Engine, gearbox and front frame stand on the jack. Keep going if you like: every part on them still comes off.' : 'It is off. Put everything back on when you have had a look.'))];
    return [h('div', { class: 'stack' }, leave, h('h2', {}, j.name), h('p', { class: 'sub' }, `${left.length} step${left.length > 1 ? 's' : ''} left`)),
      h('ol', { class: 'steps' }, left.slice(0, 7).map((id, i) => h('li', { class: i ? '' : 'on' }, h('button', { type: 'button', onclick: () => id === '@engine' ? shop.goSee(id) : this.app.select(id, true) }, name(id), id === '@engine' ? null : h('small', {}, this.holds(id)))))),
      left.length > 7 ? h('p', { class: 'sub' }, `Then ${left.length - 7} more.`) : null,
      h('div', { class: 'grid' }, h('button', { type: 'button', class: 'btn go', onclick: () => shop.doChain([nxt]) }, 'Do the next step'), h('button', { type: 'button', class: 'btn', onclick: () => shop.doChain(left) }, 'Do the whole job'))];
  }
  holds(id) {
    const { shop, van } = this.app, g = shop.svc(id).fx, n = van.get(id).fx.length;
    const t = [...new Set(g.map(x => shop.toolName(x)))];
    return t.length === 1 ? (g[0].t === 'hand' ? 'By hand' : `${n} × ${t[0]}`) : t.slice(0, 2).join(' and ');
  }

  bench(p, name, list, count) {
    const { shop, van } = this.app, s = shop.svc(p.id), off = shop.isOff(p.id), block = off ? [] : shop.blockers(p.id), wait = off ? shop.waiting(p.id) : [];
    const left = shop.left(p.id).length, chain = block.length && shop.rules ? shop.chain([p.id]) : [], fluid = !off && s.prep && !shop.drained.has(s.prep) ? FLUID[s.prep] : null;
    const kind = { lug: 'nut', hex: 'bolt', screw: 'screw', clip: 'clip', clamp: 'clamp', flare: 'line nut', plug: 'plug', weld: 'weld' };
    const rows = s.fx.map((g, gi) => { const L = p.fx.filter(f => f.gi === gi), n = L.filter(f => f.u < 1).length, w = kind[g.k];
      return h('li', { class: off || !n ? 'done' : '' }, h('b', {}, w ? `${L.length} ${w}${L.length > 1 ? 's' : ''}` : s.self ? 'Unscrews' : 'Lifts off'), h('span', {}, shop.toolName(g)), h('small', {}, off || !n ? 'Undone' : n < L.length ? `${n} left` : '')); });
    return [
      h('div', { class: 'stack' }, h('button', { type: 'button', class: 'btn', style: 'align-self:flex-start', onclick: () => this.app.select(null) }, shop.job ? 'Back to the job' : 'Back'), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name),
        h('p', {}, off ? 'It is off the van.' : p.fn ?? ''), s.warn ? h('p', { class: 'warn' }, s.warn) : null, s.note ? h('p', { class: 'sub' }, s.note) : null),
      h('div', {}, h('h3', {}, 'What holds it'), h('ul', { class: 'fx' }, rows), s.tq ? h('p', { class: 'sub', style: 'margin-top:8px' }, torque(s.tq)) : null,
        fluid ? h('p', { class: 'sub', style: 'margin-top:8px' }, `${fluid[1]} first. ${fluid[2]}`) : null),
      block.length && shop.rules ? h('div', {}, h('h3', {}, 'In the way'), list(block)) : null,
      wait.length && shop.rules ? h('div', {}, h('h3', {}, 'Goes back on before this'), list(wait)) : null,
      h('div', { class: 'grid' },
        off ? h('button', { type: 'button', class: 'btn go', disabled: wait.length > 0 && shop.rules, onclick: () => shop.tryBack(p.id) }, 'Put it back')
          : chain.length > 1 ? h('button', { type: 'button', class: 'btn go', onclick: () => shop.doChain(chain) }, `Clear the way and take it off (${count(chain.length, 'part')})`)
            : h('button', { type: 'button', class: 'btn go', onclick: () => shop.doOne(p.id) }, left < p.fx.length ? 'Finish taking it off' : 'Take it off'),
        h('button', { type: 'button', class: 'btn', onclick: () => shop.goSee(p.id) }, 'Go to it'))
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
        look.style === 'photo' && Trace.able(this.app.renderer) ? sw(this.app.trace.on, 'Ray tracing', 'Real light, bounce by bounce. Hold still and it sharpens. Needs a strong graphics chip', v => this.rays(v)) : null,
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
      h('div', { class: 'stack' }, h('button', { type: 'button', class: 'btn', style: 'align-self:flex-start', onclick: () => this.app.select(null) }, 'All parts'), h('h2', { id: 'parttitle', tabindex: '-1' }, p.name), h('p', {}, p.fn ?? ''), p.note ? h('p', { class: 'sub' }, p.note) : null),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn go', onclick: () => this.app.focus([p.id], { fit: 1.7 }) }, 'Go to it'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.app.solo === p.id), onclick: () => this.app.isolate(p.id) }, this.app.solo === p.id ? 'Show the rest' : 'Show only this'),
        act ? h('button', { type: 'button', class: 'btn', 'data-t': act, 'data-n': names[0], onclick: () => this.app.toggle(act) }) : null),
      h('dl', {}, h('dt', {}, 'System'), h('dd', {}, p.system), h('dt', {}, 'Size'), h('dd', {}, `${size.map(mm).join(' × ')} mm`), h('dt', {}, 'Source'), h('dd', {}, h('span', { class: 'tag' }, h('i', { style: 'background:' + SRC_COL[s] }), SRC[s]))),
      spec.length ? h('div', {}, h('h3', {}, 'Checked against published numbers'), h('ul', { class: 'fx' }, spec.map(r => this.spec(r)))) : null,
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

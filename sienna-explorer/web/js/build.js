// The 3D build of one part of the van, on the same bench as the engine: its pieces, how it works, and how it sits on the van.
// What the pieces are called stands in assets/pieces.json (from data/pieces.txt), where things turn in assets/joints.json, and the mechanisms in works.js.
import * as THREE from 'three';
import { fetchBytes } from './world.js';
import { h, $, icon, backTo } from './ui.js';
import { at, bodies, some, sort } from './rig.js';
import { nm } from './shop.js';

const V3 = THREE.Vector3, M4 = THREE.Matrix4, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = t => t * t * (3 - 2 * t);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const read = b => JSON.parse(new TextDecoder().decode(b)), low = s => s[0].toLowerCase() + s.slice(1);
const TABS = [['pieces', 'Pieces'], ['works', 'How it works'], ['fit', 'On the van']];

export const builder = {
  // ---- opening and closing ------------------------------------------------------------------------------------------
  // The book of pieces, the pivots and the mechanisms come once, when the first part is opened
  library() {
    return this.lib ??= Promise.all([fetchBytes([['pieces.json', 0], ['joints.json', 0]], () => {}), import('./works.js'), this.app.care.load(), this.app.fuses.load()]).then(([[a, b], w]) => { this.book = read(a); this.J = read(b); this.works = w.WORKS; this.stage(); }).catch(e => { this.lib = null; throw e; });
  },
  async build(id, tab = 'pieces') {
    const { app } = this, { ui } = app, part = app.van.get(id);
    if (!part || app.film.on) return;
    if (app.trace.on) ui.rays(false);
    this.part = { id, tab, name: part.name, wait: true };
    if (app.story) app.stop(true);
    if (ui.tab !== 'parts') ui.open('parts'); else ui.draw();
    try {
      await this.library();
      const b = this.book[id];
      if (b.asm) { await this.info(); await this.detail(b.asm); if (!this.asm.get(b.asm).full) throw new Error('its pieces did not arrive'); }
    } catch (e) {
      console.warn(e);
      if (this.part?.id === id) { this.part.failed = e.message; ui.draw(); }
      return;
    }
    if (this.part?.id !== id) return;                             // another part was chosen meanwhile
    this.part.wait = false;
    this.enter();
    this.turnTo(tab);
    $('#parttitle')?.focus({ preventScroll: true });
  },
  close(quiet) {
    if (!this.part) return;
    this.part = null;
    this.hands = false;
    this.lit = null;
    this.quiet();
    this.work = null;
    this.view = { kind: 'engine' };
    if (this.piece.size) this.wear();
    this.leave();
    if (!quiet) { this.app.ui.draw(); $('#parttitle')?.focus({ preventScroll: true }); }
  },
  quiet() { if (this.rig) this.rig.root.visible = false; this.work?.stop?.(this.s); },
  turnTo(tab) {
    const { id } = this.part;
    this.part.tab = tab;
    this.hands = false;
    this.lit = null;
    if (tab === 'pieces') { const a = this.cut(id); this.back = false; this.show({ kind: 'asm', asm: a.id }); }
    else if (tab === 'works') { const L = this.worksOf(id); if (L.length) this.begin(this.part.work && L.includes(this.part.work) ? this.part.work : L[0]); else this.show({ kind: 'asm', asm: this.cut(id).id }); }
    else this.begin(this.fit(id));
  },
  worksOf(id) { const b = id.replace(/_(r|l|f)$/, ''), c = id.replace(/_(fr|fl|rr|rl)$/, ''); return this.works.filter(w => w.for.some(k => k === id || k === b || k === c)); },

  // ---- pieces -------------------------------------------------------------------------------------------------------
  // An assembly for the bench, made from one part of the van
  cut(id) {
    const key = 'van:' + id;
    if (this.asm.has(key)) return this.asm.get(key);
    const { app } = this, part = app.van.get(id), b = this.book[id], a = { id: key, van: id, name: part.name, about: part.fn ?? '', note: '', places: [new M4()], pieces: [], when: new Map(), steps: [], full: true };
    const make = (p, meshes, n) => {
      const q = { via: [], ...p, asmId: key, a, state: 'hidden', tone: (1 + a.pieces.length % 300) / 640 };
      q.near = meshes.map(({ g, rel, base, tint }) => {
        const m = new THREE.InstancedMesh(g, base, n);
        m.userData = { id: q.id, base, rel, tint };
        m.frustumCulled = m.visible = false;
        m.receiveShadow = !(base.transparent && base.opacity < .6);
        m.onBeforeRender = (r, s, c, _, mat) => { if (mat === app.look.idMat) { mat.uniforms.id.value = q.tone; mat.uniformsNeedUpdate = true; } };
        this.root.add(m);
        return m;
      });
      q.meshes = q.near;
      this.piece.set(q.id, q);
      a.pieces.push(q);
      return q;
    };
    if (b.asm) {                                                  // pieces of the engine bench
      const src = this.asm.get(b.asm), want = new Set(b.p);
      a.whole = src;
      for (const p of src.pieces) if (want.has(p.id)) make({ ...p, id: key + '|' + p.id, from: p, near: undefined, far: undefined }, p.near.map(m => ({ g: m.geometry, rel: m.userData.rel, base: m.userData.base, tint: m.userData.tint })), p.at.length);
      for (const s of src.steps) { const L = s.p.filter(([i]) => want.has(i)).map(([i, n]) => [key + '|' + i, n]); if (L.length) a.steps.push({ ...s, p: L, name: L.map(([i]) => this.piece.get(i).name).join(', ') }); }
      if (a.steps.length > 1) { const last = a.steps.at(-1); if (new Set(a.steps.flatMap(s => s.p.map(x => x[0]))).size === a.pieces.length) { a.core = last.name; a.steps.pop(); } }
      else a.steps = [];
    } else {
      const B = sort(part, b.p), rest = new M4().makeTranslation(part.org.x, part.org.y, part.org.z);
      a.lost = B.lost;
      b.p.forEach((row, i) => {
        const L = B.filter(q => q.row === i), ids = [];
        let o = 0;
        row.o.forEach((move, k) => {
          const mine = L.filter(q => q.n >= o && q.n < o + move.k);
          o += move.k;
          if (!mine.length) return;
          const lo = [0, 1, 2].map(x => Math.min(...mine.map(q => q.lo[x]))), hi = [0, 1, 2].map(x => Math.max(...mine.map(q => q.hi[x])));
          const meshes = [...new Set(mine.map(q => q.mesh))].map(m => ({ g: some(mine.filter(q => q.mesh === m)), rel: rest.clone().multiply(m.matrix), base: m.userData.base, tint: m.userData.tint }));
          const p = make({ id: `${key}|${i}${k ? '.' + k : ''}`, name: row.n, fn: row.t, twin: k > 0, many: L.length, at: [new M4()], out: [at(move.d.map(x => x / 1e4))], box: [...lo, ...hi], size: lo.map((x, j) => (hi[j] - x) * 1000), src: part.src }, meshes, 1);
          ids.push(p.id);
        });
        if (i < b.p.length - 1) a.steps.push({ p: ids.map(q => [q, null]), name: row.n, do: `Take off: ${low(row.n)}.`, back: `Fit: ${low(row.n)}.`, job: row.t });
        else a.core = row.n, a.coreJob = row.t;
      });
      a.note = b.note ?? '';
    }
    this.plan(a);
    this.asm.set(key, a);
    return a;
  },
  // In "I'll do it" you pick the pieces yourself, in an order that works
  tryPiece(p) {
    const S = this.steps(), n = S.length, i = this.back ? Math.ceil(this.goal) - 1 : Math.floor(this.goal), s = S[i];
    if (this.goal !== this.T || !s) return;
    const mine = S.findIndex(q => q.p.some(([id]) => id === p.id)), done = this.back ? mine > i : mine >= 0 && mine < i;
    if (mine === i) { this.lit = null; this.wear(); this.next(); if (this.goal === (this.back ? 0 : n)) this.app.ui.toast(this.miss ? `Done, with ${this.miss} wrong pick${this.miss > 1 ? 's' : ''}.` : 'Done, and every pick was right.'); return; }
    if (done) return;
    this.miss++;
    this.app.ui.toast(mine < 0 ? `${p.name}: this one stays on the bench.` : `${p.name}: not yet. ${this.back ? 'Something goes on before it.' : 'Something still holds it.'}`);
  },
  hint() {
    const S = this.steps(), s = S[this.back ? Math.ceil(this.goal) - 1 : Math.floor(this.goal)];
    this.lit = new Set(s?.p.map(([id]) => id));
    this.miss++;
    this.wear();
    this.dirty = 2;
  },
  partCard(S, n, done) {
    const a = this.asm.get(this.view.asm), i = this.playing ? this.stepNow() : this.back ? clamp(Math.ceil(this.T) - 1, 0, n - 1) : clamp(Math.floor(this.T), 0, n - 1), s = S[i];
    if (done) return [h('p', { class: 'sub' }, `${n} of ${n}`), h('p', { class: 'say' }, this.back ? 'It is back together.' : a.core ? `All apart. What is left: ${low(a.core)}.` : 'It is all apart.'), !this.back && a.coreJob && h('p', {}, a.coreJob)].filter(Boolean);
    if (this.hands) return [h('p', { class: 'sub' }, `Piece ${this.back ? n - i : i + 1} of ${n}`), h('p', { class: 'say' }, this.back ? 'Which piece goes on next? Pick it.' : 'Which piece comes off next? Pick it.'), h('button', { type: 'button', class: 'btn', onclick: () => this.hint() }, 'Show me')];
    return [
      h('p', { class: 'sub' }, `Step ${this.back ? n - i : i + 1} of ${n}`),
      h('p', { class: 'say' }, this.back ? s.back || 'Fit it again in the same place.' : s.do),
      s.job && h('p', {}, s.job),
      s.tool && h('p', { class: 'sub' }, `Tool: ${s.tool}`),
      this.back && s.torque && h('p', {}, h('b', {}, `${s.torque[0]} N·m`), s.torque[1] ? `, ${s.torque[1]}` : ''),
      s.care && h('p', { class: 'warn' }, s.care),
      s.src && h('p', { class: 'sub' }, `From ${String(s.src).replace(/\bRM(\d+E),? (?:page )?(\d+-\d+)/g, 'Toyota manual RM$1, page $2')}`)
    ].filter(Boolean);
  },

  // ---- how it works, and how it sits on the van ------------------------------------------------------------------------
  begin(w) {
    this.work?.stop?.(this.s);
    const { rig } = this, id = this.part.id, side = /_(l|fl|rl)$/.test(id) ? -1 : 1, s = this.s = { id, side, t: 0, play: {} };
    this.work = w;
    this.part.work = w.fit ? this.part.work : w;
    if (w.pieces && !w.pieces.every(a => this.asm.get(a)?.full)) {          // a mechanism made of bench pieces waits for their shapes
      this.view = { kind: 'work', asm: null };
      rig.root.visible = false;
      this.wear();
      this.fetching = true;
      this.app.ui.draw();
      this.info().then(() => Promise.all(w.pieces.map(a => this.detail(a)))).then(() => { if (this.work !== w || !this.part || this.view.kind !== 'work' || this.fetching !== true) return; if (w.pieces.every(a => this.asm.get(a).full)) this.begin(w); else { this.fetching = 'failed'; this.app.ui.draw(); } });
      return;
    }
    this.fetching = false;
    rig.clear();
    this.has = k => this.app.van.parts.has(k);
    const J = this.J, two = k => this.app.van.parts.has(k) ? k : this.app.van.parts.has(`${k}_${side > 0 ? 'r' : 'l'}`) ? `${k}_${side > 0 ? 'r' : 'l'}` : k;
    s.J = J; s.two = two; s.van = this.app.van; s.lab = this; s.calm = calm;
    w.setup?.(s);
    const val = x => typeof x === 'function' ? x(s, J, rig) : x ?? [];
    for (const k of val(w.solid)) rig.add(two(k));
    for (const k of val(w.split)) rig.add(two(k), 'solid', true);
    for (const k of val(w.glass)) if (!rig.parts.has(two(k))) rig.add(two(k), 'glass');
    for (const k of val(w.ghost)) if (this.has(two(k)) && !rig.parts.has(two(k))) rig.add(two(k), 'ghost');
    for (const i of this.inputs()) { s[i.k] = i.v ?? i.min ?? 0; if (i.auto && i.go !== false && !calm) s.play[i.k] = 1; }
    w.init?.(rig, s, J);
    // The part you came from is marked, unless it is so large that the mark would drown the rest
    const wide = b => Math.hypot(...b.hi.map((x, k) => x - b.lo[k])), base = id.replace(/_(r|l|f|fr|fl|rr|rl)$/, '');
    s.marked = !w.fit && !w.plain && rig.parts.has(id) && wide(rig.box(id)) < .9 && [...rig.parts.values()].filter(r => r.how === 'solid').length > 1;
    s.look = val(w.views).find(v => v.for?.some(k => k === id || k === base)) ?? null;
    if (s.marked) rig.mark([id]);
    rig.root.visible = true;
    this.fresh = 3;
    this.T = this.goal = 0;
    this.view = { kind: 'work' };
    this.pose(0);
    this.show({ kind: 'work', dir: val(s.look?.dir ?? w.dir).length ? val(s.look?.dir ?? w.dir) : [-.78, -.74, .46] });
    this.frameUp(true);
    this.said = '';
  },
  // A closer look at one place of the mechanism. of: a part, or [x, y, z, radius], or a function that gives one of them
  spot(v) {
    if (!v) return null;
    const { s, rig } = this, q = typeof v.of === 'function' ? v.of(s, s.J, rig) : v.of, b = new THREE.Box3();
    if (typeof q === 'string') { const e = rig.box(s.two(q)), c = at(e.c), d = at(e.hi.map((x, k) => (x - e.lo[k]) * (v.k ?? 1))); return b.setFromCenterAndSize(c, d.set(Math.abs(d.x), Math.abs(d.y), Math.abs(d.z))); }
    return b.setFromCenterAndSize(at(q), new V3(1, 1, 1).multiplyScalar(2 * q[3] / Math.sqrt(3)));
  },
  lookAt(v) {
    const { work: w, s } = this, val = x => typeof x === 'function' ? x(s, s.J, this.rig) : x;
    s.look = v;
    this.show({ kind: 'work', dir: val(v?.dir ?? w.dir) ?? [-.78, -.74, .46] }, { keep: true });
  },
  inputs() { return typeof this.work.inputs === 'function' ? this.work.inputs(this.s) : this.work.inputs ?? []; },
  pose(dt) {
    const { rig, work: w, s } = this;
    rig.start();
    w.pose?.(rig, s, s.J, dt);
    rig.end(calm ? 0 : dt);
  },
  // One picture further. Says whether anything moved
  run(dt) {
    const { work: w, s, rig } = this;
    if (!w || !s || this.fetching) return false;
    let going = this.fresh > 0;
    this.fresh = Math.max(0, this.fresh - 1);
    for (const i of this.inputs()) if (s.play[i.k]) {
      going = true;
      const span = i.max - i.min;
      if (i.loop) s[i.k] = i.min + ((s[i.k] - i.min + dt * i.auto) % span + span) % span;
      else { let v = s[i.k] + dt * i.auto * s.play[i.k]; if (v >= i.max || v <= i.min) { v = clamp(v, i.min, i.max); s.play[i.k] *= -1; } s[i.k] = v; }
      const e = $('#w-' + i.k);
      if (e && document.activeElement !== e) { e.value = s[i.k]; e.style.setProperty('--v', 100 * (s[i.k] - i.min) / span + '%'); }
      const o = $(`output[for=w-${i.k}]`);
      if (o) o.textContent = this.show1(i, s[i.k]);
    }
    s.t += dt;
    if (w.step?.(s, dt, rig)) going = true;
    if (w.live && !calm && (w.live === true || w.live(s))) going = true;
    if (!calm && rig.flows.some(f => f.on && f.speed)) going = true;
    if (!going) return false;
    this.pose(dt);
    this.speak();
    return true;
  },
  show1(i, v) { return i.say ? i.say(v, this.s) : `${Math.round(v * 10) / 10}${i.unit ?? ''}`; },
  set(k, v) { this.s[k] = v; delete this.s.play[k]; this.playMark(k); this.fresh = 3; this.work.changed?.(this.s, k); },
  speak() {
    const { work: w, s } = this, t = w.tell?.(s) ?? '', e = $('#worktell'), m = $('#workmeters');
    if (e && t !== this.said) { if (performance.now() - (this.saidAt ?? 0) < 260) this.fresh = Math.max(this.fresh, 1); else { this.said = t; this.saidAt = performance.now(); e.textContent = t; } }      // not faster than one can read, but never left behind
    if (m) (w.meters?.(s) ?? []).forEach(([, v], i) => { const d = m.querySelectorAll('dd')[i]; if (d && d.textContent !== String(v)) d.textContent = v; });
  },

  // The part where it sits: what surrounds it, what holds it, and which way it comes out
  fit(id) {
    const { app } = this, { van, shop } = app, part = van.get(id), sv = shop.svc(id), self = this;
    return this.fits ??= new Map(), this.fits.get(id) ?? (this.fits.set(id, {
      fit: true, for: [id], name: 'On the van', solid: [id], room: 1.7,
      ghost: (s, J, rig) => {
        const a = rig.box(id), pad = .012, near = [];
        for (const q of van.parts.keys()) {
          if (q === id || /^harness|_cable|^hood_clamps/.test(q)) continue;
          const b = rig.box(q), o = a.lo.map((x, k) => Math.min(a.hi[k], b.hi[k]) + pad - Math.max(x, b.lo[k]) + pad);
          if (o.every(x => x > 0)) near.push([o[0] * o[1] * o[2] / Math.max(1e-6, (b.hi[0] - b.lo[0]) * (b.hi[1] - b.lo[1]) * (b.hi[2] - b.lo[2])) + (sv.needs.includes(q) || van.host[id] === q ? 9 : 0), q]);
        }
        return near.sort((x, y) => y[0] - x[0]).slice(0, 14).map(x => x[1]);
      },
      inputs: [{ k: 'out', type: 'range', name: 'Take it out', min: 0, max: 1, step: .01, say: v => v < .01 ? 'In its place' : v > .99 ? 'Out' : v < .4 ? 'Undoing it' : 'On its way out', auto: .28, go: false }],
      init(rig, s) {
        const org = [part.org.x, -part.org.z, part.org.y], b = rig.box(id), size = Math.hypot(...b.hi.map((x, k) => x - b.lo[k]));
        s.reach = clamp(size * .75, .08, .9);
        s.bolts = part.fx.map((f, i) => {
          const o = new THREE.Group(), node = f.kind && shop.nodes.get(f.kind);
          if (node) node.traverse(m => { if (m.isMesh) { const c = new THREE.Mesh(m.geometry, van.hotMat(m.material, true)); c.matrixAutoUpdate = false; c.matrix.copy(m.matrixWorld); o.add(c); } });
          const g = rig.extra('bolt' + i, () => o), p = part.org.clone().add(f.at);
          g.rest = new M4().compose(p, f.rest, new V3(f.size, f.size, f.size));
          return { g, d: [f.d.x, -f.d.z, f.d.y], n: i };
        });
        s.org = org;
      },
      pose(rig, s) {
        const a = clamp(s.out / .4), b = ease(clamp((s.out - .4) / .6)), n = s.bolts.length, d = sv.d, f = sv.first;
        if (f && b) rig.p(id).move(f.map(x => x * Math.min(1, b * 4)));
        rig.p(id).move(d, s.reach * b);
        s.bolts.forEach((q, i) => { const u = ease(clamp(a * (1 + .5) - .5 * i / Math.max(1, n - 1))); q.g.move(q.d, .055 * u); });
      },
      tell: s => s.out < .01 ? (part.fx.length ? `Held by ${part.fx.length === 1 ? 'one fastener' : part.fx.length + ' fasteners'}, marked in orange.` : 'Nothing screws it down.') : s.out < .4 ? 'First everything that holds it comes undone.' : s.out < .99 ? `Then it comes out ${self.wayOf(sv.d)}.` : 'Out. To fit it, go the other way: part first, then the fasteners.'
    }), this.fits.get(id));
  },
  wayOf(d) { const k = d.map(Math.abs), i = k.indexOf(Math.max(...k)); return [['toward the front', 'toward the rear'], ['toward the driver’s side', 'toward the passenger’s side'], ['downward', 'upward']][i][+(d[i] > 0)]; },

  // ---- the panel -------------------------------------------------------------------------------------------------------
  partPanel() {
    const { part: q, app } = this, part = app.van.get(q.id);
    const head = backTo(this.view.kind === 'piece' && !q.wait ? `Back to ${part.name}` : 'Back to the van', () => this.view.kind === 'piece' ? this.up() : this.close());
    if (q.wait) return [h('div', { class: 'top' }, head, h('h2', { id: 'parttitle', tabindex: '-1' }, part.name)), q.failed ? h('p', { class: 'warn' }, `The 3D build did not load (${q.failed}). Check your connection.`) : h('p', { class: 'sub', role: 'status' }, 'Bringing it to the bench.'), q.failed && h('button', { type: 'button', class: 'btn', onclick: () => this.build(q.id, q.tab) }, 'Try again')];
    if (this.view.kind === 'piece') return this.onePiece(head);
    return [
      h('div', { class: 'top' }, head, h('h2', { id: 'parttitle', tabindex: '-1' }, part.name), q.tab === 'pieces' && h('p', { class: 'sub' }, part.fn ?? '')),
      h('div', { class: 'in seg', role: 'group', 'aria-label': 'What to look at', id: 'buildtabs' }, TABS.map(([k, t]) => h('button', { type: 'button', 'data-k': k, 'aria-pressed': String(q.tab === k), onclick: () => { this.turnTo(k); $(`#buildtabs [data-k=${k}]`)?.focus({ preventScroll: true }); } }, t))),
      ...this[q.tab + 'Tab'](part)];
  },
  piecesTab(part) {
    const a = this.cut(part.id), L = a.pieces.filter(p => !p.twin), n = a.steps.length;
    return [
      a.note && h('p', { class: 'sub' }, a.note),
      a.whole && a.whole.pieces.length > a.pieces.length && h('button', { type: 'button', class: 'btn', onclick: () => { const id = a.whole.id; this.close(true); this.app.ui.open('engine'); this.show({ kind: 'asm', asm: id }); } }, `See it with its neighbors: ${low(a.whole.name)}`),
      ...(n ? [...this.player(), h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(this.hands), onclick: () => { this.hands = !this.hands; this.miss = 0; this.lit = null; this.playing = false; const end = this.back ? n : 0; if (this.hands) { this.T = this.goal = end; } this.wear(); this.go(this.goal); } }, h('span', {}, 'Let me do it', h('small', {}, 'Pick the pieces yourself, in the right order')))] : [h('p', {}, L.length === 1 ? 'One piece. There is nothing to take apart.' : '')]),
      !this.hands && h('div', {}, h('h3', {}, L.length === 1 ? 'The piece' : `${L.length} pieces`), h('div', { class: 'list' }, L.map(p => h('button', { type: 'button', onclick: () => this.open(p.id) }, h('span', {}, p.name), h('small', {}, (p.many ?? p.at.length) > 1 ? `× ${p.many ?? p.at.length}` : ''))))),
      part.note && h('p', { class: 'sub' }, part.note)
    ].filter(Boolean);
  },
  onePiece(head) {
    const p = this.piece.get(this.view.piece), a = p.a, L = a.pieces.filter(q => !q.twin), i = L.indexOf(L.find(q => q.name === p.name)), step = d => this.open(L[(i + d + L.length) % L.length].id), num = v => v < 10 ? v.toFixed(1) : Math.round(v), n = p.many ?? p.at.length;
    return [
      h('div', { class: 'top' }, head, h('h2', { id: 'parttitle', tabindex: '-1' }, p.name), n > 1 && h('p', { class: 'sub' }, `${n} of them.`)),
      (p.fn || p.about) && h('p', {}, p.fn || p.about),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(!!this.view.place), onclick: () => { this.show({ ...this.view, place: !this.view.place }, { keep: true }); } }, 'Show in place'),
        h('button', { type: 'button', class: 'btn', 'aria-pressed': String(this.spin), onclick: e => { this.spin = !this.spin; e.currentTarget.setAttribute('aria-pressed', this.spin); this.dirty = 2; } }, 'Turn slowly')),
      ...(p.from ? this.proof(p.from) : []),
      h('dl', {}, h('dt', {}, 'Model size'), h('dd', {}, p.size.map(num).join(' × ') + ' mm')),
      p.from?.note && h('p', { class: 'sub' }, p.from.note),
      L.length > 1 && h('div', { class: 'nav' }, h('button', { type: 'button', class: 'btn', onclick: () => step(-1) }, 'Previous piece'), h('button', { type: 'button', class: 'btn go', onclick: () => step(1) }, 'Next piece'))
    ].filter(Boolean);
  },
  // The round button beside a slider lets it run by itself
  playMark(k) { const b = $('#wp-' + k), on = !!this.s.play[k]; if (b && b.getAttribute('aria-pressed') !== String(on)) { b.setAttribute('aria-pressed', String(on)); b.replaceChildren(icon(on ? 'pause' : 'play')); } },
  control(i) {
    const { s } = this;
    if (i.type === 'pick') return h('div', {}, h('h3', { id: 'wl-' + i.k }, i.name), h('div', { class: i.of.map(x => x[1]).join('').length + 3 * i.of.length > 36 ? 'chips' : 'in seg', role: 'group', 'aria-labelledby': 'wl-' + i.k }, i.of.map(([v, t]) => h('button', { type: 'button', 'aria-pressed': String(s[i.k] === v), onclick: e => { this.set(i.k, v); e.currentTarget.parentNode.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b === e.currentTarget)); if (typeof this.work.inputs === 'function') this.app.ui.draw(); } }, t))));
    if (i.type === 'switch') return h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(!!s[i.k]), onclick: e => { this.set(i.k, s[i.k] ? 0 : 1); e.currentTarget.setAttribute('aria-checked', String(!!s[i.k])); } }, h('span', {}, i.name, i.sub && h('small', {}, i.sub)));
    if (i.type === 'push') return h('button', { type: 'button', class: 'btn go', onclick: () => { this.set(i.k, (s[i.k] || 0) + 1); } }, i.name);
    return h('div', { class: 'slide' }, h('label', { for: 'w-' + i.k }, i.name, h('output', { for: 'w-' + i.k }, this.show1(i, s[i.k]))),
      h('div', { class: 'run' }, h('input', { type: 'range', id: 'w-' + i.k, min: String(i.min), max: String(i.max), step: String(i.step ?? (i.max - i.min) / 200), value: String(s[i.k]), style: `--v:${100 * (s[i.k] - i.min) / (i.max - i.min)}%`,
        oninput: e => { this.set(i.k, +e.target.value); e.target.style.setProperty('--v', 100 * (e.target.value - i.min) / (i.max - i.min) + '%'); $(`output[for=w-${i.k}]`).textContent = this.show1(i, s[i.k]); this.playMark(i.k); } }),
      i.auto && h('button', { type: 'button', class: 'round', id: 'wp-' + i.k, 'aria-label': `Run: ${i.name}`, 'aria-pressed': String(!!s.play[i.k]), onclick: e => { if (s.play[i.k]) delete s.play[i.k]; else s.play[i.k] = s[i.k] >= i.max ? -1 : 1; this.fresh = 3; this.playMark(i.k); } }, icon(s.play[i.k] ? 'pause' : 'play'))));
  },
  worksTab(part) {
    const { app, work: w, s } = this, L = this.worksOf(part.id);
    if (!L.length) return [h('p', {}, 'Nothing moves here.')];
    if (this.fetching) return [h('h3', {}, w.name), this.fetching === 'failed' ? h('p', { class: 'warn' }, 'The pieces for this did not load. Check your connection.') : h('p', { class: 'sub', role: 'status' }, 'Loading the pieces.'), this.fetching === 'failed' && h('button', { type: 'button', class: 'btn', onclick: () => this.begin(w) }, 'Try again')];
    const V = (typeof w.views === 'function' ? w.views(s) : w.views) ?? [], role = w.role?.[part.id] ?? w.role?.[part.id.replace(/_(r|l|f|fr|fl|rr|rl)$/, '')], others = [...this.rig.parts.values()].filter(r => r.part && r.how !== 'ghost' && r.id !== part.id).map(r => r.part).sort((a, b) => a.name.localeCompare(b.name));
    return [
      L.length > 1 && h('div', {}, h('h3', { id: 'wl-which' }, 'It takes part in'), h('div', { class: 'chips', role: 'group', 'aria-labelledby': 'wl-which' }, L.map(q => h('button', { type: 'button', 'aria-pressed': String(q === w), onclick: () => this.begin(q) }, q.name)))),
      h('div', { class: 'ctl' }, L.length < 2 && w.name !== part.name && h('h3', { style: 'margin:0' }, w.name), this.inputs().map(i => this.control(i)), this.rig.parts.has(part.id) && others.length > 0 && h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(!!s.marked), onclick: e => { s.marked = !s.marked; this.rig.mark(s.marked ? [part.id] : []); this.fresh = 3; e.currentTarget.setAttribute('aria-checked', String(s.marked)); } }, h('span', {}, 'Mark this part', h('small', {}, part.name)))),
      this.live(),
      V.length > 0 && h('div', {}, h('h3', { id: 'wl-look' }, 'Look at'), h('div', { class: 'chips', role: 'group', 'aria-labelledby': 'wl-look', id: 'looks' }, [null, ...V].map((v, i) => h('button', { type: 'button', 'aria-pressed': String(v?.name === s.look?.name), onclick: () => { this.lookAt(v); $(`#looks button:nth-child(${i + 1})`)?.focus({ preventScroll: true }); } }, v?.name ?? 'All of it')))),
      h('div', { class: 'text' }, h('p', {}, w.about), role && h('p', {}, h('b', {}, 'This part: '), role), w.note && h('p', { class: 'sub' }, w.note)),
      others.length > 0 && h('details', {}, h('summary', {}, `Works together with ${others.length} part${others.length > 1 ? 's' : ''}`), h('div', { class: 'list' }, others.map(p => h('button', { type: 'button', onclick: () => { app.van.selected = p.id; this.build(p.id, 'works'); } }, p.name))))
    ].filter(Boolean);
  },
  // What happens at this moment, in words and figures
  live() {
    const { work: w, s } = this;
    return h('div', { class: 'live' }, h('p', { class: 'say', id: 'worktell', 'aria-live': 'polite' }, this.said = w.tell?.(s) ?? ''),
      w.meters && h('dl', { class: 'fig', id: 'workmeters' }, w.meters(s).map(([k, v]) => h('div', {}, h('dt', {}, k), h('dd', {}, String(v))))));
  },
  fitTab(part) {
    const { app, s } = this, { shop, van } = app, sv = shop.svc(part.id), fx = sv.fx.filter(g => g.p.length), host = van.host[part.id];
    const tool = g => { const t = shop.tools[g.t]; return `${t?.name ?? g.t}${g.s ? `, ${/^T/.test(g.s) ? g.s : g.s + ' mm'}` : ''}`; };
    return [
      h('div', { class: 'ctl' }, this.inputs().map(i => this.control(i))),
      this.live(),
      fx.length > 0 && h('div', {}, h('h3', {}, 'What holds it'), h('ul', { class: 'fx hold' }, fx.map(g => h('li', {}, h('b', {}, `${g.p.length} ×`), h('span', {}, tool(g)), h('small', {}, g.tq ? nm(g.tq) : ''))))),
      host && van.get(host) && h('p', { class: 'sub' }, `It sits on this part and comes off with it: ${low(van.get(host).name)}.`),
      sv.needs.length > 0 && h('div', {}, h('h3', {}, 'What comes off first'), h('div', { class: 'list' }, sv.needs.map(k => h('button', { type: 'button', onclick: () => { van.selected = k; this.build(k, 'fit'); } }, van.get(k).name)))),
      sv.warn && h('p', { class: 'warn' }, sv.warn),
      sv.note && h('p', { class: 'sub' }, sv.note),
      h('div', { class: 'grid' },
        h('button', { type: 'button', class: 'btn go', onclick: () => { const id = part.id; this.close(true); app.select(id); app.film.start('job', { id: 'part', name: part.name, parts: [id] }); } }, 'Watch the job'),
        h('button', { type: 'button', class: 'btn', onclick: () => { const id = part.id; this.close(true); app.ui.open('wrench'); app.select(id, true); } }, 'Do it yourself')),
      h('p', { class: 'sub' }, 'The outlines around it are its neighbors.')
    ].filter(Boolean);
  }
};

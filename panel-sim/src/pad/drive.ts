import { useSyncExternalStore } from 'react';
import { app } from '../ui/store';
import { labs } from '../lab/store';
import { bench } from '../bench/store';
import { getSpace, type Space } from '../ui/space';
import { heard, tell } from '../ui/tell';
import type { Spot } from '../bench/shop';
import { clear, Hand, key, put, roller, stops } from './hand';
import { order, type Box, type Way } from './jump';
import { KEYS, makeOf, NAMES, Reader, STANDARD, swapped, Teach, type Key, type Layout, type Make, type Now, type Raw } from './read';
import type { Stage } from './steer';

type Entry = HTMLInputElement | HTMLTextAreaElement;
/** What the browser would show in a window of its own, which a controller cannot reach, is shown in the page instead. */
export type Sheet = { k: 'list'; el: HTMLSelectElement } | { k: 'text'; el: Entry; text: string; at: number; shift: boolean; signs: boolean } | { k: 'num'; el: HTMLInputElement; text: string; fresh: boolean } | { k: 'files'; el: HTMLInputElement; list: { name: string; at: number }[] | null } | { k: 'menu' } | { k: 'help' } | { k: 'teach'; t: Teach };
interface Prefs { speed: number; dead: number; buzz: boolean; hints: boolean; swap?: boolean; layouts: Record<string, Layout> }
const KEY = 'dryrun.pad', SPOTS: Spot[] = ['shelf', 'plate', 'door', 'floor', 'inside', 'field'];
const load = (): Prefs => { const d: Prefs = { speed: 1, dead: 0.16, buzz: true, hints: true, layouts: {} }; try { return { ...d, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') }; } catch { return d; } };
export type Hint = [Key[], string];
const box = (r: { left: number; top: number; right: number; bottom: number }): Box => ({ x0: r.left, y0: r.top, x1: r.right, y1: r.bottom }), at = (x: number, y: number): Box => ({ x0: x, y0: y, x1: x, y1: y });
const CONTROL = 'button,a[href],input,select,textarea,summary,.gn,[data-in]';

class Pads {
  prefs = load(); /** A controller is there. */ here: { id: string; make: Make; known: boolean } | null = null; /** It is what the person is using now, rather than a mouse or keys. */ on = false; blocked = false;
  sheet: Sheet | null = null; hints: Hint[] = []; /** In the Workbench: the sticks walk and look, rather than move a pointer. */ room = true; fine = false; slide = false; lit = '';
  readonly hand = new Hand(); /** The overlay draws itself from these every frame. */ draw: ((d: { x: number; y: number; ring: DOMRect | null; look: 'arrow' | 'aim' | 'jump'; held: boolean }) => void) | null = null;
  private readers = new Map<number, Reader>(); private cur = -1; private raf = 0; private last = 0; private space: Space | null = null; private jumped = false; private back: Element | null = null; private spotAt = 0; private near: { x: number; y: number } | null = null; private moving = false; private faults = -1; private feel = 0; private subs = new Set<() => void>(); private n = 0; private hintKey = ''; private squeeze: Key | null = null; private seen = 0;
  sub = (f: () => void) => { this.subs.add(f); return () => void this.subs.delete(f); }; ver = () => this.n; emit() { this.n++; for (const f of [...this.subs]) f(); }

  constructor() {
    if (typeof window === 'undefined' || typeof navigator.getGamepads !== 'function') return;
    try { navigator.getGamepads(); } catch { this.blocked = true; return; }
    addEventListener('gamepadconnected', () => this.start()); addEventListener('gamepaddisconnected', () => this.start()); addEventListener('blur', () => this.letGo()); document.addEventListener('visibilitychange', () => this.letGo());
    const back = (e: Event) => { if (this.on && e.isTrusted && !(e instanceof PointerEvent && e.type === 'pointermove' && Math.abs(e.movementX) + Math.abs(e.movementY) < 3)) this.rest(); }; for (const k of ['pointermove', 'pointerdown', 'keydown', 'wheel']) addEventListener(k, back, { capture: true, passive: true });
    addEventListener('click', e => { const t = e.target; if (!this.on || !(t instanceof HTMLInputElement) || t.type !== 'file') return; if (window.dryrunApp) { e.preventDefault(); void this.files(t); } else if (navigator.userActivation && !navigator.userActivation.isActive) { e.preventDefault(); this.say('The browser opens its file window only for a mouse, a key or a tap. Use one of those for this step.'); } }, true);
    this.start();
  }
  say(s: string) { tell(s); }
  set(p: Partial<Prefs>) { this.prefs = { ...this.prefs, ...p }; try { localStorage.setItem(KEY, JSON.stringify(this.prefs)); } catch { /* not kept */ } this.readers.clear(); this.emit(); }
  get swap() { return this.prefs.swap ?? this.here?.make === 'nin'; }
  /** What is printed on the button that does this job. */
  name(k: Key) { return NAMES[this.here?.make ?? 'xbox'][this.swap ? (k === 'a' ? 'b' : k === 'b' ? 'a' : k) : k]; }
  teach() { this.open({ k: 'teach', t: new Teach() }); }
  open(s: Sheet | null) { this.hand.drop(); this.sheet = s; this.emit(); }
  /** Puts the pointer on something, once it is on the page. */
  land(el: Element | null | undefined) { if (!el || !this.on) return; el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); const r = el.getBoundingClientRect(); this.jumped = true; this.hand.move(r.left + r.width / 2, r.top + r.height / 2); }
  buzz(strong: number, weak: number, ms: number) { if (!this.prefs.buzz) return; const g = this.pads()[this.cur] as (Gamepad & { vibrationActuator?: { playEffect?: (k: string, o: object) => Promise<unknown> } }) | null | undefined; try { void g?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: strong, weakMagnitude: weak })?.catch?.(() => {}); } catch { /* this one has no motor */ } }

  /* ---------------------------------------------------------------- every frame */
  private pads(): (Gamepad | null)[] { try { return [...navigator.getGamepads()]; } catch { return []; } }
  private start() { if (!this.raf) { this.last = performance.now(); this.raf = requestAnimationFrame(this.tick); } }
  private tick = (t: number) => {
    const dt = Math.min(0.15, Math.max(0, (t - this.last) / 1000)); /* a slow computer still gets the full pointer speed, down to 7 frames a second */ this.last = t; const all = this.pads(), live = all.filter((g): g is Gamepad => !!g && g.connected);
    if (this.cur >= 0 && !live.some(g => g.index === this.cur)) this.gone(); if (!live.length) { this.raf = 0; return; } this.raf = requestAnimationFrame(this.tick);
    for (const g of live) {
      let r = this.readers.get(g.index); if (!r) { r = new Reader(this.layout(g), this.prefs.dead); r.hush(g); this.readers.set(g.index, r); if (this.cur < 0) this.take(g); continue; }
      if (this.sheet?.k === 'teach' && g.index === this.cur) { const T = this.sheet.t, i = T.i; if (T.feed(g, t)) { this.set({ layouts: { ...this.prefs.layouts, [g.id]: T.out } }); this.take(g); this.wake(); this.open({ k: 'help' }); } else if (T.i !== i) { this.buzz(0.3, 0.3, 60); this.emit(); } continue; }
      if (window.dryrunApp && !document.hasFocus()) { r.hush(g); continue; } // another program is in front: the controller is not for us
      const n = r.look(g, t); if (!n.busy && g.index !== this.cur) continue; if (g.index !== this.cur) this.take(g);
      if (!this.on) { if (n.hit.size || Math.hypot(...n.l) + Math.hypot(...n.r) > 0.5) this.wake(); continue; } // the first press only says hello: it must not press something unseen
      this.act(n, dt, t);
    }
  };
  private layout(g: Raw): Layout { const l = this.prefs.layouts[g.id] ?? STANDARD; return (this.prefs.swap ?? makeOf(g.id) === 'nin') ? swapped(l) : l; }
  private take(g: Gamepad) { const known = g.mapping === 'standard' || !!this.prefs.layouts[g.id]; this.cur = g.index; this.here = { id: g.id, make: makeOf(g.id), known }; if (!known && this.sheet?.k !== 'teach') { this.on = true; this.sheet = { k: 'teach', t: new Teach() }; } this.emit(); }
  private wake() { this.on = true; this.space = null; document.documentElement.toggleAttribute('data-pad', this.prefs.hints); this.emit(); }
  /** The mouse or keyboard has been picked up: get out of the way. */
  rest() { if (!this.on) return; this.on = false; this.hand.leave(); this.loosen(); document.documentElement.removeAttribute('data-pad'); this.emit(); }
  /** Anything held is let go, so a dead battery cannot leave a button pressed. */
  private letGo() { this.hand.drop(); this.squeeze = null; this.loosen(); }
  private gone() { const was = this.on; this.letGo(); this.rest(); this.readers.delete(this.cur); this.cur = -1; this.here = null; if (this.sheet?.k === 'teach') this.sheet = null; if (was) this.say('The controller has gone. Whatever it was holding has been let go.'); this.emit(); }
  private loosen() { bench.grasp = 1; this.hand.fix = null; }

  private stage(): Stage | null { const k = getSpace(); return k === 'panel' ? app.scene : k === 'lab' ? labs.scene : null; }
  private get modal() { return [...document.querySelectorAll<HTMLElement>('dialog:modal')].pop() ?? null; }
  private act(n: Now, dt: number, t: number) {
    const lit = KEYS.filter(k => n.on[k]).join(' '); if (lit !== this.lit) { this.lit = lit; if (this.sheet?.k === 'help') this.emit(); }
    const sp = getSpace(); if (sp !== this.space) { this.space = sp; this.hand.drop(); this.room = sp === 'bench'; this.back = null; if (!this.modal) { const c = (sp === 'bench' ? bench.shop?.canvas : this.stage()?.canvas) ?? document.body, r = c.getBoundingClientRect(); this.jumped = false; this.hand.move(r.left + r.width / 2, r.top + r.height / 2); } }
    if (this.hand.held && this.hand.over && !this.hand.over.isConnected && !this.hand.fix) this.hand.drop();
    if (!this.hand.over?.isConnected || t - this.seen > 120) { this.seen = t; this.hand.again(); }
    const inRoom = this.room && sp === 'bench' && !!bench.shop && !this.modal;
    if (n.hit.has('menu')) { if (this.sheet?.k === 'text' || this.sheet?.k === 'num') this.done(); else this.open(this.sheet?.k === 'menu' ? null : { k: 'menu' }); }
    else if (n.hit.has('b')) this.cancel(inRoom);
    else if (inRoom) this.inRoom(n, Math.min(0.05, dt), t); /* short steps, so nobody walks through a bench */ else this.onPage(n, dt, t);
    this.sense(t); this.tell(inRoom);
    const el = inRoom ? null : this.hand.over?.closest(CONTROL), r = el && !el.matches(':disabled') ? el.getBoundingClientRect() : null;
    this.draw?.({ x: this.hand.x, y: this.hand.y, ring: r, look: inRoom ? 'aim' : this.jumped && r ? 'jump' : 'arrow', held: this.hand.held });
  }

  /* ---------------------------------------------------------------- pointing at the page */
  private onPage(n: Now, dt: number, t: number) {
    const h = this.hand, s = this.stage(), over = h.over, onStage = !!s && over === s.canvas, sh = this.sheet;
    if (sh?.k === 'text') { if (n.hit.has('x')) this.type('\b'); if (n.hit.has('y')) this.type(' '); if (n.hit.has('lb')) this.caret(-1); if (n.hit.has('rb')) this.caret(1); if (n.hit.has('lt')) this.shift(); }
    else if (sh?.k === 'num') { if (n.hit.has('x')) this.type('\b'); if (n.hit.has('lb')) this.bump(-1); if (n.hit.has('rb')) this.bump(1); }
    else if (!this.modal) {
      if (n.hit.has('view')) { this.swapSide(); return; } if (n.hit.has('lb')) this.tab(-1); if (n.hit.has('rb')) this.tab(1); if (n.hit.has('x')) this.tool(); if (n.hit.has('y')) this.close();
      if (n.hit.has('ls')) { this.fine = !this.fine; this.say(this.fine ? 'Slow pointer' : 'Pointer back to its usual speed'); } if (n.hit.has('rs')) { this.slide = !this.slide; this.say(this.slide ? 'The right stick slides the view' : 'The right stick turns the view'); }
    }
    for (const w of ['up', 'down', 'left', 'right'] as const) if (n.hit.has(w)) { if (h.held) h.move(h.x + (w === 'right' ? 4 : w === 'left' ? -4 : 0), h.y + (w === 'down' ? 4 : w === 'up' ? -4 : 0)); else this.jump(w); }
    const [x, y] = n.l; if (x || y) {
      if (t - this.spotAt > 60 && onStage && !h.held) { this.spotAt = t; this.near = this.nearest(s!, 16, false); } // small targets hold the pointer back a little, so it does not skate past
      const small = over?.closest('button,input,select,summary,.gn,[data-in]') || (onStage && this.near), v = innerWidth * 0.62 * this.prefs.speed * (this.fine ? 0.3 : 1) * (small && !h.held ? 0.55 : 1) * dt; this.jumped = false; this.moving = true; h.move(h.x + x * v, h.y + y * v);
    } else if (this.moving) { this.moving = false; if (onStage && !h.held) { const q = this.nearest(s!, app.mode !== 'select' && getSpace() === 'panel' ? 26 : 0, true); if (q) h.move(q.x, q.y); } }
    if (n.hit.has('a')) this.press(); if (n.up.has('a')) h.up();
    const [rx, ry] = n.r, zoom = n.v.rt - n.v.lt;
    if (onStage) { if (rx || ry || Math.abs(zoom) > 0.08) { s!.steer({ turn: this.slide ? 0 : rx * 2.4 * dt, tilt: this.slide ? 0 : ry * 1.7 * dt, slideX: this.slide ? rx * 0.8 * dt : 0, slideY: this.slide ? ry * 0.8 * dt : 0, near: Math.abs(zoom) > 0.08 ? zoom * 1.5 * dt : 0 }); if (h.held) h.move(h.x, h.y); } }
    else { for (const [v, across] of [[ry, false], [rx, true]] as const) if (v) roller(over, across)?.scrollBy({ [across ? 'left' : 'top']: v * 1500 * dt, behavior: 'instant' }); if (sh?.k !== 'text' && (n.hit.has('lt') || n.hit.has('rt'))) { const r = roller(over, false); r?.scrollBy({ top: (n.hit.has('rt') ? 0.8 : -0.8) * Math.min(innerHeight, r.clientHeight), behavior: 'instant' }); } if (rx || ry) h.move(h.x, h.y); }
  }
  private nearest(s: Stage, far: number, sure: boolean) { if (!far) return null; const h = this.hand; let best: { x: number; y: number; id: string } | null = null, d = far; for (const q of s.spots()) { const k = Math.hypot(q.x - h.x, q.y - h.y); if (k < d) { d = k; best = q; } } return best && (!sure || s.under?.(best.x, best.y) === best.id) ? best : null; }
  private jump(w: Way) {
    const h = this.hand, s = this.stage(), on = h.over?.closest(CONTROL) ?? null, onStage = !!s && h.over === s.canvas, all = stops(h.x, h.y).filter(q => q.el !== on && !q.el.contains(on)), marks = onStage && !this.modal ? s!.spots().filter(q => Math.hypot(q.x - h.x, q.y - h.y) > 5) : [], from = on ? box(on.getBoundingClientRect()) : at(h.x, h.y); let tries = 0;
    for (const i of order(from, w, [...all.map(q => box(q.r)), ...marks.map(q => at(q.x, q.y))], all.map(q => q.apart))) {
      if (i >= all.length) { const m = marks[i - all.length]; if (tries++ < 10 && s!.under?.(m.x, m.y) === m.id) { this.jumped = false; h.move(m.x, m.y); return; } continue; }
      const q = all[i]; if (!q.hid && !clear(q.el, q.r)) { const r = q.el.getBoundingClientRect(), v = q.el.parentElement?.getBoundingClientRect(); if (!v || (r.left + r.width / 2 > v.left && r.left + r.width / 2 < v.right)) continue; } this.land(q.el); return;
    }
    const r = roller(h.over, w === 'left' || w === 'right'), k = w === 'up' || w === 'left' ? -110 : 110; if (r) { r.scrollBy({ [w === 'up' || w === 'down' ? 'top' : 'left']: k, behavior: 'instant' }); h.move(h.x, h.y); }
  }
  private press() {
    const el = this.hand.over; let c = el?.closest<HTMLElement>('select,input,textarea') ?? null; if (!c) { const l = el?.closest('label'); if (l?.control && !el!.closest('button')) c = l.control; }
    if (c && !c.matches(':disabled')) {
      if (c instanceof HTMLSelectElement) return this.open({ k: 'list', el: c });
      if (c instanceof HTMLTextAreaElement && !c.readOnly) return this.open({ k: 'text', el: c, text: c.value, at: c.value.length, shift: false, signs: false });
      if (c instanceof HTMLInputElement && !c.readOnly) { if (c.type === 'number' || c.type === 'range') return this.open({ k: 'num', el: c, text: c.value, fresh: true }); if (['text', 'search', 'url', ''].includes(c.type)) return this.open({ k: 'text', el: c, text: c.value, at: c.value.length, shift: false, signs: false }); }
    }
    this.hand.down();
  }
  private cancel(inRoom: boolean) {
    if (this.hand.held) { this.letGo(); return; } if (this.sheet) { this.open(null); return; } const d = this.modal as HTMLDialogElement | null; if (d) { d.close(); return; }
    const m = document.querySelector('details.menu[open]'); if (m) { m.removeAttribute('open'); this.land(m.querySelector('summary')); return; }
    if (inRoom || getSpace() === 'bench') { if (bench.part || bench.op || bench.run || bench.turn || bench.mark || bench.entry) { bench.drop(); bench.set({}); } return; } key('Escape');
  }
  /** From the picture to the panels and back. */
  private swapSide() {
    const s = getSpace() === 'bench' ? bench.shop : this.stage(), h = this.hand, on = !!s && h.over === s.canvas; if (getSpace() === 'bench' && this.room) { this.room = false; this.hand.fix = null; this.land(this.back?.isConnected ? this.back : document.querySelector('aside.right button:not(:disabled),aside.right select,aside.right input')); this.emit(); return; }
    if (on) { this.land(this.back?.isConnected ? this.back : document.querySelector('[role=tab][aria-selected=true]')); return; } this.back = h.over?.closest(CONTROL) ?? null; if (getSpace() === 'bench') { this.room = true; this.emit(); return; }
    const r = s?.canvas.getBoundingClientRect(); if (r) { this.jumped = false; s!.canvas.scrollIntoView({ block: 'nearest' }); h.move(r.left + r.width / 2, r.top + r.height / 2); }
  }
  private tab(d: number) { const l = [...document.querySelectorAll<HTMLElement>(getSpace() === 'bench' ? '.steps button' : '[role=tab]')], i = l.findIndex(q => q.getAttribute('aria-selected') === 'true' || q.getAttribute('aria-current') === 'step'), q = l[(i + d + l.length) % l.length]; if (!q) return; q.click(); if (!(getSpace() === 'bench' && this.room)) this.land(q); }
  private tool() { const k = getSpace(); if (k === 'panel') { const m = ['select', 'wire', 'probe'] as const; app.setMode(m[(m.indexOf(app.mode) + 1) % 3]); this.hand.move(this.hand.x, this.hand.y); } else if (k === 'lab') { if (labs.sel) labs.turn(); else this.say('Pick a machine first, then this turns it.'); } else if (bench.turn) bench.set({ driver: bench.driver === 'feel' ? 'set' : 'feel' }); }
  private closer = '';
  /** Goes up to what is under the pointer or picked, and back out on the second press. */
  private close() { const k = getSpace(), s = this.stage(), h = this.hand, on = s && h.over === s.canvas ? s.under?.(h.x, h.y) : null, id = (on ? on.split(':')[0] : k === 'panel' ? (app.sel?.kind === 'dev' ? app.sel.id : null) : labs.sel) ?? ''; if (k === 'bench') return; if (id && id !== this.closer) { this.closer = id; if (k === 'panel') app.scene?.focus(id); else labs.scene?.focus(id); } else { this.closer = ''; if (k === 'panel') app.scene?.preset('iso'); else labs.scene?.preset('iso'); } }

  /* ---------------------------------------------------------------- standing in the Workbench */
  private leaning = false;
  private inRoom(n: Now, dt: number, t: number) {
    const s = bench.shop!, h = this.hand, r = s.canvas.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2; h.fix = s.canvas;
    if (n.hit.has('view')) { this.letGo(); this.swapSide(); return; } if (n.hit.has('lb')) this.tab(-1); if (n.hit.has('rb')) this.tab(1); if (n.hit.has('x')) this.tool();
    if (n.hit.has('left') || n.hit.has('right')) { const i = SPOTS.indexOf(s.spot); s.go(SPOTS[(i + (n.hit.has('right') ? 1 : -1) + SPOTS.length) % SPOTS.length]); this.leaning = false; bench.emit(); }
    if (n.hit.has('y')) { const q = bench.run, w = q && bench.w.target.wires.find(x => x.id === q.id); if (this.leaning || !w) { s.go(s.spot); this.leaning = false; } else { s.leanTo(q.from ? w.b : w.a); this.leaning = true; } }
    if (n.l[0] || n.l[1]) s.stroll(-n.l[1], n.l[0], dt);
    if (t - this.spotAt > 50 && !h.held) { this.spotAt = t; const f = Math.min(60, r.height * 0.075); let d = f; this.near = null; for (const q of s.spots()) { const k = Math.hypot(q.x - cx, q.y - cy); if (k < d) { d = k; this.near = q; } } }
    if (n.r[0] || n.r[1]) { const k = (this.near ? 0.5 : 1) * this.prefs.speed; s.turn(n.r[0] * 2.3 * k * dt, n.r[1] * 1.6 * k * dt); }
    const p = this.near && !h.held ? this.near : h.held ? h : { x: cx, y: cy }; h.x = p.x; h.y = p.y; s.point(p.x, p.y);
    if (n.hit.has('up') || n.hit.has('down')) s.lean(n.hit.has('up') ? 0.35 : -0.35); if (n.v.lt > 0.1) s.lean(n.v.lt * 1.6 * dt);
    if (!this.squeeze) { const k = n.hit.has('a') ? 'a' : n.hit.has('rt') ? 'rt' : null; if (k) { this.squeeze = k; h.down(); } } else if (!n.on[this.squeeze]) { this.squeeze = null; h.up(); }
    bench.grasp = this.squeeze === 'rt' ? Math.max(0.12, Math.min(1, (n.v.rt - 0.15) / 0.8)) : 1;
  }
  /** What the hands would feel, as far as two small motors can say it. */
  private sense(t: number) {
    const q = bench.turn; if (q?.on && t - this.feel > 70) { this.feel = t; const k = q.nm / q.max; this.buzz(Math.max(0, Math.min(1, (k - 0.75) * 1.6)), 0.12 + Math.min(0.88, k * 0.6), 90); }
    const f = getSpace() === 'panel' ? app.sim.events.filter(e => e.sev === 'error').length : 0; if (this.faults >= 0 && f > this.faults) this.buzz(1, 0.6, 260); this.faults = f;
  }

  /* ---------------------------------------------------------------- typing */
  type(c: string) {
    const s = this.sheet; if (s?.k === 'num') { let v = s.text; if (c === '\b') v = v.slice(0, -1); else if (c === '±') v = v.startsWith('-') ? v.slice(1) : '-' + v; else v = (s.fresh ? '' : v) + (c === '.' && !s.fresh && v.includes('.') ? '' : c); this.sheet = { ...s, text: v, fresh: false }; }
    else if (s?.k === 'text') { const cut = c === '\b' ? Math.max(0, s.at - 1) : s.at, put = c === '\b' ? '' : c; this.sheet = { ...s, text: s.text.slice(0, cut) + put + s.text.slice(s.at), at: cut + put.length, shift: false }; } this.emit();
  }
  caret(d: number) { const s = this.sheet; if (s?.k === 'text') { this.sheet = { ...s, at: Math.max(0, Math.min(s.text.length, s.at + d)) }; this.emit(); } }
  shift() { const s = this.sheet; if (s?.k === 'text') { this.sheet = { ...s, shift: !s.shift }; this.emit(); } }
  signs() { const s = this.sheet; if (s?.k === 'text') { this.sheet = { ...s, signs: !s.signs }; this.emit(); } }
  wipe() { const s = this.sheet; if (s?.k === 'text') this.sheet = { ...s, text: '', at: 0 }; else if (s?.k === 'num') this.sheet = { ...s, text: '', fresh: false }; this.emit(); }
  bump(d: number) { const s = this.sheet; if (s?.k !== 'num') return; const v = +s.text || 0, st = +s.el.step > 0 ? +s.el.step : Math.abs(v) >= 100 ? 10 : Math.abs(v) >= 1 || v === 0 ? 1 : 0.1, lo = s.el.min === '' ? -Infinity : +s.el.min, hi = s.el.max === '' ? Infinity : +s.el.max; this.sheet = { ...s, text: String(+Math.max(lo, Math.min(hi, v + d * st)).toFixed(6)), fresh: true }; this.emit(); }
  /** Writes the answer into the box on the page and tells it so. */
  done() {
    const s = this.sheet; if (s?.k !== 'text' && s?.k !== 'num') return; this.open(null); const el = s.el; if (!el.isConnected || (s.k === 'num' && (s.text === '' || !Number.isFinite(+s.text)))) { this.land(el.isConnected ? el : null); return; }
    requestAnimationFrame(() => { el.focus({ preventScroll: true }); put(el, s.text); requestAnimationFrame(() => { if (!(el instanceof HTMLTextAreaElement) && el.type !== 'range') key('Enter', el); if (el.isConnected) { el.blur(); this.land(el); } }); });
  }
  /** In the Windows program: the files in its folder, in place of the system's file window. */
  private async files(el: HTMLInputElement) {
    this.open({ k: 'files', el, list: null }); const ends = el.accept.split(',').map(s => s.trim().toLowerCase()).filter(s => s.startsWith('.')); let list: { name: string; at: number }[] = []; try { list = (await window.dryrunApp!.list()).filter(f => !ends.length || ends.some(e => f.name.toLowerCase().endsWith(e))); } catch { /* shown as none */ }
    if (this.sheet?.k === 'files') { this.sheet = { k: 'files', el, list }; this.emit(); }
  }
  async load(el: HTMLInputElement, name: string) { this.open(null); try { const b = await window.dryrunApp!.read(name), d = new DataTransfer(); d.items.add(new File([b as Uint8Array<ArrayBuffer>], name)); el.files = d.files; el.dispatchEvent(new Event('change', { bubbles: true })); } catch { this.say(`${name} could not be opened.`); } }
  choose(el: HTMLSelectElement, v: string) { this.open(null); if (el.isConnected) { put(el, v); requestAnimationFrame(() => this.land(el.isConnected ? el : null)); } }

  /* ---------------------------------------------------------------- the line of help along the bottom */
  private tell(inRoom: boolean) {
    const h = this.hand, s = this.stage(), sh = this.sheet, k = getSpace(), on = !!s && h.over === s.canvas; let l: Hint[];
    if (sh?.k === 'text') l = [[['a'], 'Type'], [['x'], 'Rub out'], [['y'], 'Space'], [['lt'], 'Capital'], [['lb', 'rb'], 'Move along'], [['menu'], 'Done'], [['b'], 'Leave as it was']]; else if (sh?.k === 'num') l = [[['a'], 'Type'], [['lb', 'rb'], 'Less, more'], [['x'], 'Rub out'], [['menu'], 'Done'], [['b'], 'Leave as it was']];
    else if (this.modal) l = [[['a'], 'Choose'], [['b'], 'Close']]; else if (inRoom) l = [[['a'], bench.turn ? 'Hold to tighten' : 'Use'], ...(bench.turn ? [[['rt'], 'Tighten by feel'], [['x'], 'Other driver']] as Hint[] : []), [['y'], bench.run ? 'Lean in' : 'Stand back'], [['b'], 'Put down'], [['view'], 'Job sheet'], [['left', 'right'], 'Stand'], [['lb', 'rb'], 'Step'], [['lt'], 'Closer']];
    else if (h.held) l = [[['a'], 'Let go to drop'], [['up', 'down', 'left', 'right'], 'Fine'], [['b'], 'Call it off']]; else l = [[['a'], on ? (k === 'panel' && app.mode === 'wire' ? 'Pick a terminal' : k === 'panel' && app.mode === 'probe' ? 'Touch a terminal' : 'Pick, or hold to drag') : 'Press'], [['b'], 'Back'], ...(k === 'panel' ? [[['x'], 'Next tool']] : k === 'lab' ? [[['x'], 'Turn it']] : []) as Hint[], ...(k !== 'bench' ? [[['y'], 'Look closer']] as Hint[] : []), [['lb', 'rb'], k === 'bench' ? 'Step' : 'Tab'], [['lt', 'rt'], on ? 'Zoom' : 'Page'], [['view'], k === 'bench' ? 'Back to the room' : on ? 'Panels' : '3D view']];
    if (!sh) l.push([['menu'], 'Menu']); const key = JSON.stringify(l) + this.swap + this.here?.make; if (key !== this.hintKey) { this.hintKey = key; this.hints = l; this.emit(); }
  }
}
export const pads = new Pads(); (globalThis as { dryrunPad?: Pads }).dryrunPad = pads;
export const usePads = () => { useSyncExternalStore(pads.sub, pads.ver); return pads; };
heard(s => { const k = getSpace(); (k === 'lab' ? labs : k === 'bench' ? bench : app).say(s); });

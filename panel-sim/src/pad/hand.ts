/**
 * A pointer moved by a controller. It sends the page the same events a mouse sends, so every button, drag, wire and
 * chart works without knowing the difference. Browsers let only real pointers hold on to an element (setPointerCapture),
 * so that one call is answered here for this pointer and passed on for all others.
 */
const ID = 9417, P = Element.prototype;
let cap: Element | null = null, ready = false;
function prepare() {
  if (ready) return; ready = true; const { setPointerCapture: set, releasePointerCapture: free, hasPointerCapture: has } = P;
  P.setPointerCapture = function (id) { if (id === ID) cap = this; else set.call(this, id); };
  P.releasePointerCapture = function (id) { if (id === ID) { if (cap === this) cap = null; } else free.call(this, id); };
  P.hasPointerCapture = function (id) { return id === ID ? cap === this : has.call(this, id); };
}
const FOCUS = 'button,a[href],input,select,textarea,summary,[tabindex]';
export class Hand {
  x = 0; y = 0; over: Element | null = null; private from: Element | null = null; /** Always act on this one, whatever lies over it. */ fix: Element | null = null;
  get held() { return !!this.from; }
  private init(more: PointerEventInit = {}): PointerEventInit { return { bubbles: true, cancelable: true, composed: true, view: window, clientX: this.x, clientY: this.y, screenX: this.x, screenY: this.y, pointerId: ID, pointerType: 'mouse', isPrimary: true, button: 0, buttons: this.from ? 1 : 0, ...more }; }
  private send(el: Element, type: string, more: PointerEventInit = {}) { return el.dispatchEvent(type.startsWith('pointer') ? new PointerEvent(type, this.init(more)) : new MouseEvent(type, this.init(more))); }
  private enter(el: Element | null) {
    const a = this.over; if (a === el) return; this.over = el; const up = (e: Element | null) => { const l: Element[] = []; for (; e; e = e.parentElement) l.push(e); return l; }, A = up(a), B = up(el);
    if (a?.isConnected) { this.send(a, 'pointerout', { relatedTarget: el, button: -1 }); this.send(a, 'mouseout', { relatedTarget: el }); for (const e of A) if (!B.includes(e)) e.dispatchEvent(new PointerEvent('pointerleave', this.init({ bubbles: false, relatedTarget: el, button: -1 }))); }
    if (el) { this.send(el, 'pointerover', { relatedTarget: a, button: -1 }); this.send(el, 'mouseover', { relatedTarget: a }); for (const e of B.reverse()) if (!A.includes(e)) e.dispatchEvent(new PointerEvent('pointerenter', this.init({ bubbles: false, relatedTarget: a, button: -1 }))); }
  }
  /** Goes to a place on the page. */
  move(x: number, y: number) { prepare(); this.x = Math.max(0, Math.min(innerWidth - 1, x)); this.y = Math.max(0, Math.min(innerHeight - 1, y)); if (cap && !cap.isConnected) cap = null; const el = cap ?? this.fix ?? document.elementFromPoint(this.x, this.y); this.enter(el); if (el) { this.send(el, 'pointermove', { button: -1 }); this.send(el, 'mousemove'); } }
  /** Looks again, in case the page has changed under a pointer that has not moved. */
  again() { if (cap || this.from) return; const el = this.fix ?? document.elementFromPoint(this.x, this.y); if (el !== this.over) this.move(this.x, this.y); }
  down() {
    prepare(); this.move(this.x, this.y); const el = this.over; if (!el || this.from) return; this.from = el; const go = this.send(el, 'pointerdown'); if (go) this.send(el, 'mousedown', { detail: 1 });
    const f = el.closest<HTMLElement>(FOCUS), was = document.activeElement as HTMLElement | null; if (f && f !== was) f.focus({ preventScroll: true }); else if (!f && was && was !== document.body) was.blur(); // leaving a box is what makes it keep what was typed
  }
  /** Lets go. A press that ends where it began is a click. */
  up(click = true) {
    const a = this.from; if (!a) return; const on = cap ?? this.over ?? a; this.from = null; if (on.isConnected) { this.send(on, 'pointerup'); this.send(on, 'mouseup', { detail: 1 }); } cap = null; if (!click || !a.isConnected || this.fix) return;
    const b = document.elementFromPoint(this.x, this.y); let t: Element | null = a; while (t && !(b && t.contains(b))) t = t.parentElement; if (t && !t.closest(':disabled')) this.send(t, 'click', { detail: 1 }); this.move(this.x, this.y);
  }
  /** Lets go of everything at once and does nothing else: the controller has gone, or the job was called off. */
  drop() { const a = cap ?? this.from; if (!a) return; if (a.isConnected) this.send(a, 'pointercancel'); this.up(false); }
  leave() { this.drop(); this.enter(null); }
}

/** Puts a value in a box the way typing does, so the page hears about it. */
export function put(el: HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement, v: string) { Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value')!.set!.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); if (el instanceof HTMLSelectElement || el.type === 'range') el.dispatchEvent(new Event('change', { bubbles: true })); }
/** Sends a key to whatever has the focus, or to the page. */
export function key(k: string, to: Element | null = document.activeElement, more: KeyboardEventInit = {}) { const e = to ?? document.body, i = { key: k, bubbles: true, cancelable: true, ...more }; e.dispatchEvent(new KeyboardEvent('keydown', i)); e.dispatchEvent(new KeyboardEvent('keyup', i)); }

const CAN = 'button:not(:disabled),a[href],input:not([type=file]):not([type=hidden]):not(:disabled),select:not(:disabled),textarea,summary,.canvas .gn,.canvas [data-in]';
export interface Stop { el: Element; r: DOMRect; /** Out of sight for now, in a list that can be scrolled to it. */ hid: boolean; /** In another part of the page from where you are. */ apart: boolean }
/** Every control that can be reached from here: those in sight, and those further along the list you are in. */
export function stops(x: number, y: number): Stop[] {
  const top = [...document.querySelectorAll<HTMLElement>('dialog:modal')].pop() ?? document.body, here = document.elementFromPoint(x, y), clips = new Map<Element, { r: DOMRect; up: Element | null } | null>(), W = innerWidth, H = innerHeight;
  const clip = (e: Element | null): { r: DOMRect; up: Element | null } | null => { if (!e || e === document.documentElement || e === document.body) return null; let c = clips.get(e); if (c === undefined) { const s = getComputedStyle(e), cuts = s.overflowX !== 'visible' || s.overflowY !== 'visible'; c = cuts ? { r: e.getBoundingClientRect(), up: e } : clip(e.parentElement); clips.set(e, c); } return c; };
  const out: Stop[] = []; for (const el of top.querySelectorAll(CAN)) {
    if (!el.checkVisibility({ visibilityProperty: true })) continue; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue; let c = clip(el.parentElement), x0 = Math.max(0, r.left), y0 = Math.max(0, r.top), x1 = Math.min(W, r.right), y1 = Math.min(H, r.bottom), mine = true, apart = false;
    while (c) { x0 = Math.max(x0, c.r.left); y0 = Math.max(y0, c.r.top); x1 = Math.min(x1, c.r.right); y1 = Math.min(y1, c.r.bottom); if (!(here && c.up!.contains(here))) { apart = true; mine = mine && x1 - x0 > 1 && y1 - y0 > 1; } c = clip(c.up!.parentElement); }
    const hid = !(x1 - x0 > Math.min(12, r.width * 0.5) && y1 - y0 > Math.min(12, r.height * 0.5)); if (hid && !mine) continue; out.push({ el, r, hid, apart });
  }
  return out;
}
/** Whether a press in the middle of this control would land on it. */
export const clear = (el: Element, r: DOMRect) => { const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!h && (el.contains(h) || h.contains(el) || (h instanceof HTMLLabelElement && h.control === el)); };
/** The nearest thing round here that scrolls the way you are pushing. */
export function roller(el: Element | null, across: boolean): Element | null { for (; el && el !== document.body && el !== document.documentElement; el = el.parentElement) { const s = getComputedStyle(el), o = across ? s.overflowX : s.overflowY; if ((o === 'auto' || o === 'scroll') && (across ? el.scrollWidth - el.clientWidth : el.scrollHeight - el.clientHeight) > 2) return el; } const d = document.scrollingElement!; return (across ? d.scrollWidth - d.clientWidth : d.scrollHeight - d.clientHeight) > 2 ? d : null; }

// Care: what a fault code points to, with the wire lit from sensor to computer, and the service log that lets the van age part by part.
import * as THREE from 'three';
import { B } from './world.js';

const LOG = 'sienna-log', REAL = 'sienna-real-age', MILES = 'sienna-miles', HARD = 'sienna-hard-use', LIFE = 23;                              // years after which a part looks as worn as it gets
const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
export const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };
export const years = (a, b = today()) => (Date.parse(b) - Date.parse(a)) / 31557600000;

// One line of the log, or null if it makes no sense. Also guards what comes in from a file
export function entry(e, known) {
  if (!e || typeof e !== 'object' || !/^\d{4}-\d\d-\d\d$/.test(e.date) || Number.isNaN(Date.parse(e.date)) || e.date > today() || e.date < '2002-01-01') return null;
  const miles = e.miles === '' || e.miles == null ? null : Math.round(+e.miles);
  if (miles != null && !(miles >= 0 && miles < 1e6)) return null;
  const parts = [...new Set((Array.isArray(e.parts) ? e.parts : []).filter(known))], what = String(e.what ?? '').trim().slice(0, 120), note = String(e.note ?? '').trim().slice(0, 500);
  const due = (Array.isArray(e.due) ? e.due : []).filter(d => /^[a-z_]{2,20}$/.test(d)).slice(0, 5);              // steps of Toyota's schedule that this took care of
  return what || parts.length ? { id: String(e.id ?? `${Date.now()}${Math.random()}`), date: e.date, miles, what, parts, fresh: e.fresh !== false, note, ...(due.length ? { due } : {}) } : null;
}

export class Care {
  constructor(app) {
    this.app = app;
    this.data = null;
    this.code = null;
    this.log = read(LOG, []).map(e => entry(e, id => app.van.parts.has(id))).filter(Boolean);
    this.real = read(REAL, false);
    this.today = read(MILES, null);                                                       // miles on the van, as last read off the dash
    this.hard = read(HARD, false) === true;
    this.lit = null;
    this.lines = new THREE.Group();
    this.lines.userData.stage = true;
    app.van.root.add(this.lines);
    this.mat = [[.0065, 1, 21], [.016, .22, 20]].map(([r, o, n]) => ({ r, n, m: new THREE.MeshBasicMaterial({ color: '#ffc21a', transparent: true, opacity: o, depthTest: false, depthWrite: false, toneMapped: false }) }));
    this.age();
  }

  async load() {
    const get = f => fetch(f).then(r => r.json());
    if (!this.data) [this.plan, this.data] = await Promise.all([get('assets/schedule.json'), get('assets/codes.json')]);
    return this.data;
  }
  // What Toyota asks for when a part goes back on, what to measure, and which gaskets are bought new: fetched when the first card or sheet asks for them
  notes(then) {
    if (this.tips) return this.tips;
    this.wait ??= fetch('assets/notes.json').then(r => r.json()).then(d => { this.tips = d.parts; }, () => { this.tips = {}; });
    this.wait.then(then);
    return null;
  }
  // Toyota's part numbers, fetched when the first card asks for them
  numbers(then) {
    if (this.num) return this.num;
    this.asked ??= fetch('assets/numbers.json').then(r => r.json()).then(d => { this.num = d; }, () => { this.num = { parts: {} }; });
    this.asked.then(then);
    return null;
  }
  find(q) {
    q = q.trim().toLowerCase();
    return this.data.codes.filter(c => !q || `${c.code} ${c.title} ${c.says} ${c.group}`.toLowerCase().includes(q));
  }

  // ---- fault codes -----------------------------------------------------------------------------------------------
  show(c) {
    const { van } = this.app;
    this.lines.clear();
    this.code = c;
    this.lit = null;
    if (!c) {
      van.stateOf = () => 'solid';
      van.xray = false;
      van.look();
      this.app.touch();
      return;
    }
    const ids = [...new Set(c.check.map(x => x[1]))], first = ids.find(i => i !== 'harness_engine' && i !== 'harness_body') ?? ids[0], set = new Set(ids);
    if (this.app.solo) this.app.isolate(this.app.solo);
    van.selected = null;
    van.xray = true;
    van.stateOf = p => p.id === first ? 'hot' : set.has(p.id) ? 'next' : 'solid';
    van.look();
    this.draw(c);
    this.app.focus(c.wire.length ? [first, 'ecu'] : [first], { fit: c.wire.length ? 1.25 : 2.4, dir: c.wire.length ? [-.75, -.35, .75] : undefined });
    this.app.touch();
  }

  draw(c) {
    this.lines.clear();
    for (const w of c.wire) {
      const pts = this.data.wires[w].map(p => B(...p)), curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
      for (const { r, n, m } of this.mat) {
        const t = new THREE.Mesh(new THREE.TubeGeometry(curve, pts.length * 3, r, 6), m);
        t.renderOrder = n;
        this.lines.add(t);
      }
      for (const p of [pts[0], pts.at(-1)]) {
        const s = new THREE.Mesh(new THREE.SphereGeometry(.017, 16, 12), this.mat[0].m);
        s.position.copy(p);
        s.renderOrder = 22;
        this.lines.add(s);
      }
    }
  }

  // ---- what is due, by Toyota's schedule and the log --------------------------------------------------------------------
  miles() { const n = this.today?.miles, o = this.odo(); return Math.max(n ?? 0, o) || null; }
  setMiles(n) {
    n = Math.round(+n);
    this.today = n > 0 && n < 1e6 ? { miles: n, date: today() } : null;
    keep(MILES, this.today);
  }
  setHard(on) { this.hard = on; keep(HARD, on); }
  every(x) { return this.hard && x.hard ? x.hard : x.miles ? [x.miles, x.months] : null; }
  // The last entry that took care of a step
  last(x) { return this.log.find(e => e.due?.includes(x.id) || e.parts.some(p => x.parts.includes(p)) && (x.do === 'replace' ? e.fresh && !x.fluid : x.do === 'inspect')); }
  due(x) {
    const e = this.every(x), at = this.miles();
    if (!e) return null;
    const L = this.last(x);
    if (!L) {                                                          // nothing written down: say when Toyota would have wanted it last
      const [a] = x.first && !(this.hard && x.hard) ? x.first : e, n = at >= a ? a + Math.floor((at - a) / e[0]) * e[0] : null;
      return { state: 'none', every: e, was: n };
    }
    const d = new Date(L.date + 'T12:00');
    d.setMonth(d.getMonth() + e[1]);
    const day = d.toISOString().slice(0, 10), miles = L.miles == null ? null : L.miles + e[0], left = miles == null || at == null ? null : miles - at, days = Math.round((Date.parse(day) - Date.parse(today())) / 864e5);
    return { state: left != null && left <= 0 || days <= 0 ? 'due' : left != null && left <= Math.max(500, e[0] * .1) || days <= Math.min(45, e[1] * 6) ? 'soon' : 'ok', every: e, miles, day, left, days, last: L };
  }
  duties() {
    const rank = { due: 0, soon: 1, none: 2, ok: 3 };
    return this.plan.items.map(x => ({ x, d: this.due(x) })).filter(q => q.d).sort((a, b) => rank[a.d.state] - rank[b.d.state]);
  }
  // Light up the parts of a step
  light(ids) {
    const { van } = this.app;
    this.show(null);
    if (this.app.solo) this.app.isolate(this.app.solo);
    this.lit = ids;
    van.selected = null;
    van.xray = !ids.some(i => ['Body', 'Glass & lights'].includes(van.get(i).system));
    van.stateOf = p => ids.includes(p.id) ? 'hot' : 'solid';
    van.look();
    this.app.focus(ids, { fit: ids.length > 2 ? 1.5 : 2.2 });
    this.app.touch();
  }

  // ---- service log -----------------------------------------------------------------------------------------------
  add(e) {
    const x = entry(e, id => this.app.van.parts.has(id));
    if (!x) return false;
    this.log.push(x);
    return this.store();
  }
  drop(id) { this.log = this.log.filter(e => e.id !== id); return this.store(); }
  store() {
    this.log.sort((a, b) => b.date.localeCompare(a.date) || (b.miles ?? 0) - (a.miles ?? 0));
    this.saved = keep(LOG, this.log);
    this.age();
    return true;
  }
  of(id) { return this.log.filter(e => e.parts.includes(id)); }
  odo() { return this.log.reduce((m, e) => Math.max(m, e.miles ?? 0), 0); }
  // Put in what a file holds, without doubling what is there already
  merge(list) {
    const have = new Set(this.log.map(e => e.id)), good = (Array.isArray(list) ? list : list?.log ?? []).map(e => entry(e, id => this.app.van.parts.has(id))).filter(e => e && !have.has(e.id));
    this.log.push(...good);
    this.store();
    return good.length;
  }
  file() { return JSON.stringify({ van: '2003 Toyota Sienna', saved: today(), log: this.log }, null, 1); }

  // At its real age everything is as old as the van, but for what the log says was replaced
  age() {
    const { van } = this.app, ages = new Map();
    if (this.real) for (const e of [...this.log].reverse()) if (e.fresh) for (const id of e.parts) ages.set(id, Math.min(1, Math.max(0, years(e.date) / LIFE)));
    van.ages = this.real ? ages : null;
    van.look();
  }
  setReal(on) {
    this.real = on;
    keep(REAL, on);
    this.age();
    this.app.setWear(on ? Math.min(1, years('2003-01-01') / LIFE) : 0);
  }
}

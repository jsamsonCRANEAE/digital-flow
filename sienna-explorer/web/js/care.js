// Care: what a fault code points to, with the wire lit from sensor to computer, and the service log that lets the van age part by part.
import * as THREE from 'three';
import { B } from './world.js';

const LOG = 'sienna-log', REAL = 'sienna-real-age', LIFE = 23;                              // years after which a part looks as worn as it gets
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
  return what || parts.length ? { id: String(e.id ?? `${Date.now()}${Math.random()}`), date: e.date, miles, what, parts, fresh: e.fresh !== false, note } : null;
}

export class Care {
  constructor(app) {
    this.app = app;
    this.data = null;
    this.code = null;
    this.log = read(LOG, []).map(e => entry(e, id => app.van.parts.has(id))).filter(Boolean);
    this.real = read(REAL, false);
    this.lines = new THREE.Group();
    this.lines.userData.stage = true;
    app.van.root.add(this.lines);
    this.mat = [[.0065, 1, 21], [.016, .22, 20]].map(([r, o, n]) => ({ r, n, m: new THREE.MeshBasicMaterial({ color: '#ffc21a', transparent: true, opacity: o, depthTest: false, depthWrite: false, toneMapped: false }) }));
    this.age();
  }

  async load() { this.data ??= await (await fetch('assets/codes.json')).json(); return this.data; }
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

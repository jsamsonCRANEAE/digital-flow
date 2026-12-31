// Circuits that work: turn the key, warm up the coolant, break something, and watch relays switch and current run, on a drawing and through the wires in the van.
// What hangs on what stands in blender/live.py. Every voltage and every current is worked out here and now by net.js.
import * as THREE from 'three';
import { h, backTo } from './ui.js';
import { B } from './world.js';
import { PAINT } from './plugs.js';
import { solve, differs, closed, silent } from './net.js';
import { play } from './sound.js';

const NAMES = { fans: ['Radiator fans', '3 relays'], pump: ['Fuel pump', '2 relays'], start: ['Starter', 'key to motor'], charge: ['Charging', 'battery lamp'], ac: ['A/C compressor clutch', '1 relay'], spark: ['Ignition', 'six coils, slow motion'] };
const DOOR = { 'side:5': 'fans', 'side:8': 'fans', 'side:2': 'fans', 'side:3': 'fans', fan_l: 'fans', fan_r: 'fans', 'side:7': 'pump', 'side:1': 'pump', fuel_pump: 'pump', 'side:10': 'start', starter: 'start', starter_cable: 'start', alternator: 'charge', battery: 'charge', 'apart:0': 'ac', ac_compressor: 'ac', rear_box: 'ac', crank_sensor: 'spark', ...Object.fromEntries([1, 2, 3, 4, 5, 6].map(i => [`coil_${i}`, 'spark'])) };      // relays and parts whose card leads to a circuit
const NS = 'http://www.w3.org/2000/svg', calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const s = (tag, at = {}, ...kids) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) if (v !== undefined && v !== null) e.setAttribute(k, v); for (const c of kids.flat()) if (c != null) e.append(c); return e; };
const $ = q => document.querySelector(q), clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), one = x => (Math.abs(x) < .05 ? 0 : x).toFixed(1);
const amps = a => Math.abs(a) < 1 ? `${Math.round(Math.abs(a) * 1000 / 10) * 10} mA` : Math.abs(a) < 20 ? `${one(Math.abs(a))} A` : `${Math.round(Math.abs(a))} A`;
const pace = (a, eps = .012) => Math.abs(a) < eps ? 0 : Math.sign(a) * (.30 + .24 * Math.log10(1 + Math.abs(a) * 20));                    // how fast the dots run: more current, faster, but a starter may not blur

// What the panel says about the circuit as it stands
const TELL = {
  fans: (S, c) => { const l = S.V.lp - S.V.lm, r = S.V.rp - S.V.rm, v = x => `${one(x)} V`; return c.key < 1 ? 'Key off. No relay gets current, both fans rest.' : l > 9 && r > 9 ? `Fast. Each fan has its own way to ground and gets ${v(l)}.` : l > 3 && r > 3 ? `Slow. The current runs through both fans one after the other, so each gets only ${v(l)}.` : l > 9 || r > 9 ? `Only the ${l > 9 ? 'driver’s' : 'passenger’s'} side fan turns, with ${v(Math.max(l, r))}.` : 'Both fans rest. Relays No. 1 and 2 are pulled in and hold the way shut.'; },
  pump: (S, c) => S.V.pp - S.V.pm > 6 ? `The pump runs on ${one(S.V.pp - S.V.pm)} V. Both relays are pulled in.` : c.key < 1 ? 'Key off. Only the memory of the computer gets a trickle.' : c.key < 2 && S.V.bp > 9 ? 'Key on, engine still. The computer is awake but keeps pin 3 open, so the pump waits.' : c.key < 2 ? 'Key on, but the computer gets no current on pin 16.' : 'The engine turns and the pump stands still.',
  start: (S, c) => !S.settled ? 'Rattling. The magnetic switch pulls in, the voltage collapses, it lets go, the voltage is back, and again.' : (S.I.starter ?? 0) > 20 ? `Cranking. About ${amps(S.I.starter)} through the thick cable, and the battery is down to ${one(S.V.bp)} V.` : c.key < 2 ? 'The starter waits. Turn the key to Start.' : S.V.g5 > 6 && S.V.g6 < 3 ? 'The gear switch is open. No signal gets past it, so nothing clicks.' : 'You hold the key at Start, and the starter does not turn.',
  charge: (S, c) => { const lamp = Math.abs(S.I.lamp ?? 0) > .05, b = S.I.battery ?? 0; return `${b < -.5 ? `The battery is being filled with ${amps(b)}` : b > .5 ? `The battery is feeding the van with ${amps(b)}` : 'The battery rests'}, ${one(S.V.bp)} V. The battery lamp is ${lamp ? 'on' : 'off'}.`; },
  ac: (S, c) => (S.I.comp ?? 0) > .5 ? 'The clutch holds and the compressor turns.' : c.key < 2 ? 'Without a running engine the computer does not let the clutch in.' : !c.ac ? 'A/C off. 12 volts wait at the relay.' : c.gas !== 1 ? `The refrigerant pressure is ${c.gas ? 'too high' : 'too low'}. The pressure switch is open, so nobody asks for the clutch.` : 'You asked for cold air, and the clutch does not pull.',
  spark: (S, c, hits) => { const i = c.igt || c.ans; return c.key < 1 ? 'Key off. The coils are without current.' : c.key < 2 ? 'Key on, engine still. 12 volts wait at all six coils, and nobody calls them.' : hits.crank ? 'The engine turns, but the computer does not see it. No call, no spark.' : c.igt ? S.on[`coil_${i}`] ? `Cylinder ${i}: 5 volts on the call wire. The coil charges with ${amps(S.I[`coil_${i}`])}.` : `Cylinder ${i} is called, but its coil does not charge.` : c.ans ? S.on[`coil_${i}*`] ? S.V.ef < 1 ? `Spark in cylinder ${i}. The coil pulls the answer wire down, and the computer knows.` : `Spark in cylinder ${i}, but the answer does not arrive. The computer notes P${1295 + 5 * i}.` : `Cylinder ${i}: no spark and no answer. The computer notes P${1295 + 5 * i}.` : 'The crankshaft turns on to the next cylinder.'; }
};

// A wire in the van: real color with its stripe wound round it, and pulses that run with the current
const WIRE = {
  vertexShader: `varying float t,v;varying vec3 n;uniform float L;void main(){t=uv.x*L;v=uv.y;n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader: `varying float t,v;varying vec3 n;uniform float L,at,amp,faint,hot;uniform vec3 a,b;
void main(){float st=smoothstep(.02,.0,abs(fract(v*2.+t*4.)-.5)-.10);vec3 c=mix(a,b,st);float lit=.42+.58*clamp(n.y*.5+.62+n.z*.25,0.,1.);
float p=fract((t-at)/.17),w=amp>0.?smoothstep(.0,.05,p)*smoothstep(.20,.06,p):0.,e=smoothstep(0.,.02,min(t,L-t));
vec3 o=mix(c*lit,vec3(1.35,1.08,.45),clamp(w+hot*.12,0.,1.)*e);gl_FragColor=vec4(o,faint>0.?faint*(.35+w):1.);
#include <colorspace_fragment>
}`
};

export class Live {
  constructor(app) { Object.assign(this, { app, data: null, at: null, c: {}, hits: {}, S: null, probe: null, t: 0, big: false, quiz: null, wires: [], spin: {} }); }
  load() { return this.wait ??= Promise.all([fetch('assets/live.json').then(r => r.json()), this.app.plugs.load(), this.app.fuses.load()]).then(([d]) => { this.data = d; }, e => { this.wait = null; throw e; }); }
  get C() { return this.data?.circuits[this.at]; }

  // ---- in and out ------------------------------------------------------------------------------------------------------
  home() {
    return h('div', { class: 'stack', id: 'circuits' }, h('h2', {}, 'Watch a circuit work'), h('p', {}, 'Turn the key, see the relays switch and the current run through wires in their real colors. Then break something and read the meter.'),
      h('div', { class: 'list' }, Object.entries(NAMES).map(([k, [name, sub]]) => h('button', { type: 'button', onclick: () => this.go(k) }, name, h('small', {}, sub)))));
  }
  door(id) { const k = DOOR[id]; return k ? h('button', { type: 'button', class: 'btn', onclick: () => { this.app.ui.open('care'); this.go(k); } }, `Watch the circuit: ${NAMES[k][0].toLowerCase().replace('a/c', 'A/C')}`) : null; }
  go(k) { this.load().then(() => this.open(k), () => this.app.ui.toast('The circuits did not load. Check your connection.')); }
  open(k) {
    const { ui, van, care } = this.app;
    this.clear();
    this.at = k;
    const C = this.C;
    this.c = Object.fromEntries(C.ctl.map(x => [x.k, x.v])); this.hits = {}; this.fault = null; this.quiz = null; this.probe = null; this.S = null; this.big = false;
    if (this.app.solo) this.app.isolate(this.app.solo);
    care.show(null);
    const set = new Set([...C.parts, ...C.e.map(e => e.part).filter(Boolean)]), boxes = new Set(C.e.flatMap(e => e.slot ? [e.slot.split(':')[0]] : e.n ? [this.app.fuses.get(e.n).box] : []));
    for (const b of boxes) { const q = this.app.fuses.data.boxes[b]; if (q) { set.add(q.part); if (q.fuses) set.add(q.fuses); } }
    const lids = new Set([...boxes].map(b => this.app.fuses.data.boxes[b]?.lid).filter(Boolean));
    van.selected = null; van.xray = true; van.stateOf = p => lids.has(p.id) ? 'hidden' : set.has(p.id) ? 'solid' : 'ghost'; van.look();
    this.lay();
    this.draw();
    this.run();
    this.app.focus(C.cam.on, { fit: C.cam.fit, dir: C.cam.dir });
    ui.draw();
    const b = $('#body'); if (b) b.scrollTop = 0;
    $('#livetitle')?.focus({ preventScroll: true });
  }
  clear() {
    if (this.group) { this.group.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); this.group.removeFromParent(); this.group = null; }
    this.wires = []; this.boxes = {}; this.svg = null; this.app.van.turns = null; $('#livebig')?.remove();
  }
  leave() { if (this.at) { this.at = null; this.clear(); this.app.care.show(null); this.app.van.dirty = true; } }

  // ---- the net ----------------------------------------------------------------------------------------------------------
  // Work the circuit out anew after a change, let relays click, and show it
  run(most) {
    const was = this.S, S = this.S = solve(this.C, this.c, this.hits, was, most ?? (was ? 40 : 60));
    if (was) for (const e of this.C.e) if (e.t === 'relay' && !!was.on[e.id] !== !!S.on[e.id]) { play('click'); break; }
    this.show();
  }
  set(k, v) { this.c[k] = v; this.run(); }
  // A fault: what the element or wire does from now on
  hit(f) { this.fault = f; this.hits = f ? { [f.hit]: f.how } : {}; this.S = null; this.run(); }
  volts(p) { return this.S?.V[p] ?? 0; }

  // ---- the drawing ------------------------------------------------------------------------------------------------------
  draw() {
    const C = this.C, [W, H] = C.size, n = C.n, xy = p => n[p], back = s('g'), mid = s('g'), top = s('g'), P = this.p = { wire: {}, arm: {}, coil: {}, turn: {}, glow: {}, dot: {}, led: {}, zap: {} };
    const label = (x, y, t, at = {}) => s('text', { x, y, 'text-anchor': 'middle', ...at }, t);
    const round = L => { let d = `M${L[0][0]} ${L[0][1]}`; for (let i = 1; i < L.length - 1; i++) { const [a, b, c] = [L[i - 1], L[i], L[i + 1]], u = Math.hypot(b[0] - a[0], b[1] - a[1]), w = Math.hypot(c[0] - b[0], c[1] - b[1]), r = Math.min(6, u / 2, w / 2); if (!u || !w) continue; d += `L${b[0] + (a[0] - b[0]) * r / u} ${b[1] + (a[1] - b[1]) * r / u}Q${b[0]} ${b[1]} ${b[0] + (c[0] - b[0]) * r / w} ${b[1] + (c[1] - b[1]) * r / w}`; } const z = L.at(-1); return `${d}L${z[0]} ${z[1]}`; };
    for (const w of C.w) {
      const d = round([xy(w.a), ...(w.v ?? []), xy(w.b)]), [a, b] = w.c.split('/').map(k => PAINT[k]), cable = w.c === 'CABLE', known = a || cable;
      back.append(...(known ? [s('path', { d, class: 'w0', 'stroke-width': cable ? 10 : 6.4 }), s('path', { d, class: 'w1', stroke: cable ? '#3a4045' : a, 'stroke-width': cable ? 7.6 : 4.4 }), b && s('path', { d, class: 'w1', stroke: b, 'stroke-width': 1.5 })].filter(Boolean) : [s('path', { d, class: w.c === '?' ? 'w2' : 'w3' })]));
      const f = [s('path', { d, class: 'f0' }), s('path', { d, class: 'f1' })];
      top.append(...f); P.wire[w.id] = { f, x: 0 };
    }
    const stud = ([x, y]) => s('circle', { cx: x, cy: y, r: 2.2, class: 'stud' });
    for (const e of C.e) {
      const a = typeof e.a === 'string' ? xy(e.a) : null, b = typeof e.b === 'string' ? xy(e.b) : null, side = e.side ?? 1, at = (dx, y, t, c) => label(a[0] + side * dx, y, t, { 'text-anchor': side > 0 ? 'start' : 'end', class: c });
      if (e.t === 'feed') { const k = e.under ? -1 : 1; mid.append(label(a[0], a[1] - 12 * k + (e.under ? 9 : 0), e.label, { class: 'b' }), s('path', { d: `M${a[0] - 5} ${a[1] - 8 * k}h10l-5 ${7 * k}z`, class: 'ink' })); }
      else if (e.t === 'fuse') {
        const f = this.app.fuses.get(e.n), hh = b[1] - a[1], g = s('g', { class: 'fuse' }, s('rect', { x: a[0] - 6, y: a[1] + 1, width: 12, height: hh - 2, rx: 3 }), s('path', { d: `M${a[0]} ${a[1] + 3}c5 ${hh * .25} -5 ${hh * .5} 0 ${hh - 6}` }), s('path', { class: 'x', d: `M${a[0] - 5} ${a[1] + hh / 2 - 5}l10 10m0-10l-10 10` }));
        g.firstChild.style.fill = this.app.fuses.chip(f).style.background;
        mid.append(g, at(11, a[1] + hh / 2 - 5, `${e.n}`, 'b'), at(11, a[1] + hh / 2 + 7, `${f.amps} A`)); P.arm[e.id] = { g };
      } else if (e.t === 'relay') {
        const [x, y, w, hh] = e.box, [c1, c2] = e.coil.map(xy), cm = xy(e.com), up = cm[1] <= y + 2, k = up ? 1 : -1, piv = [cm[0], cm[1] + k * 14], end = q => q && [xy(q)[0], xy(q)[1] - k * 13], no = end(e.no), nc = end(e.nc);
        const arm = s('path', { class: 'arm' }), coil = s('path', { class: 'coil', d: `M${c1[0]} ${y + 11}${'c9 0 9 7 0 7'.repeat(4)}` });
        mid.append(s('rect', { x, y, width: w, height: hh, rx: 6, class: 'box' }), s('path', { class: 'lead', d: `M${c1[0]} ${c1[1]}V${y + 11}M${c2[0]} ${c2[1]}V${y + 39}M${cm[0]} ${cm[1]}V${piv[1]}${no ? `M${xy(e.no)[0]} ${xy(e.no)[1]}V${no[1]}` : ''}${nc ? `M${xy(e.nc)[0]} ${xy(e.nc)[1]}V${nc[1]}` : ''}` }), coil, s('path', { class: 'pull', d: `M${c1[0] + (cm[0] > c1[0] ? 9 : -4)} ${y + 25}H${cm[0] + (cm[0] > c1[0] ? -3 : 3)}` }), stud(piv), no && stud(no), nc && stud(nc), arm, label((c1[0] + (cm[0] > c1[0] ? Math.min(cm[0], no?.[0] ?? 999, nc?.[0] ?? 999) : Math.max(cm[0], no?.[0] ?? 0))) / 2 + (cm[0] > c1[0] ? 3 : 0), y + 15, e.short === 'Magnetic switch' ? '' : e.short, { class: 'b' }));
        if (e.short === 'Magnetic switch') mid.append(label(x + w / 2, y + hh + 13, '', {}));
        P.arm[e.id] = { arm, piv, no: no ?? [nc[0] + (nc[0] > piv[0] ? -11 : 13), nc[1]], nc: nc ?? [no[0] - (no[0] > piv[0] + 4 ? 13 : -13), no[1]], x: null }; P.coil[e.id] = coil;
      } else if (e.t === 'motor' || e.t === 'lamp') {
        const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], g = e.t === 'motor' ? s('path', { class: 'fin', d: 'M0-9C5-7 4-2 0 0C-4 2-5 7 0 9M-9 0C-7-5-2-4 0 0C2 4 7 5 9 0' }) : s('path', { class: 'fin', d: 'M-7-7L7 7M-7 7L7-7' }), turn = s('g', { transform: `translate(${m})` }, g), ring = s('circle', { cx: m[0], cy: m[1], r: 14, class: e.t });
        mid.append(ring, turn, e.lab ? label(...e.lab, e.label, { class: 'b' }) : label(m[0] + side * 19, m[1] + 4, e.label, { 'text-anchor': side > 0 ? 'start' : 'end', class: 'b' }));
        if (e.t === 'motor') P.turn[e.id] = { g, e, x: 0, v: 0 }; else P.glow[e.id] = { ring, e };
      } else if (e.t === 'switch') {
        const p = [a[0], a[1] + 5], q = [b[0], b[1] - 5], arm = s('path', { class: 'arm' });
        mid.append(stud(p), stud(q), arm, at(12, (a[1] + b[1]) / 2 + 4, e.label ?? '', 'b')); P.arm[e.id] = { arm, piv: p, no: q, nc: [q[0] + (e.side ?? 1) * -11, q[1] - 2], x: null };
      } else if (e.t === 'driver' && !e.inside) {
        const arm = s('path', { class: 'arm' }), p = [a[0], a[1] + 12], q = [a[0], a[1] + 30];
        mid.append(s('rect', { x: a[0] - 34, y: a[1], width: 50, height: 44, rx: 6, class: 'box' }), s('path', { class: 'lead', d: `M${a[0]} ${a[1]}V${p[1]}M${q[0]} ${q[1]}v5m-6 0h12` }), stud(p), stud(q), arm, label(a[0] - 18, a[1] + 25, e.label, { class: 'b' })); P.arm[e.id] = { arm, piv: p, no: q, nc: [q[0] - 10, q[1] - 2], x: null };
      } else if (e.t === 'driver') { const l = s('circle', { cx: a[0], cy: a[1] + 12, r: 4, class: 'led' }); top.append(l); P.led[e.id] = l; }
      else if (e.t === 'ecu') back.append(s('rect', { x: e.box[0], y: e.box[1], width: e.box[2], height: e.box[3], rx: 7, class: 'ecu' }), label(e.box[0] + e.box[2] / 2, e.up ? e.box[1] + 18 : e.box[1] + e.box[3] - 7, e.label, { class: 'b on' }), ...Object.entries(e.pins).map(([k, t]) => label(xy(k)[0], xy(k)[1] + (e.up ? -10 : C.e.some(d => d.inside && d.a === k) ? 28 : 15), t, { class: 'on' })));
      else if (e.t === 'coilpack') {
        const [x, y, w, hh] = e.box, coil = s('path', { class: 'coil', d: `M${x + 29} ${y + 9}${'c8 0 8 7 0 7'.repeat(5)}` }), zap = s('path', { class: 'zap', transform: `translate(${x + 13} ${y + 35})`, d: 'M1-12L-7 2H-1L-3 12L7-3H1L4-12Z' });
        mid.append(s('rect', { x, y, width: w, height: hh, rx: 6, class: 'box' }), coil, label(x + 13, y + 19, String(e.n), { class: 'b' }), zap); P.coil[e.id] = coil; P.zap[e.id] = zap;
      } else if (e.t === 'ground') { const c = s('path', { class: 'gnd', d: `M${a[0]} ${a[1]}v5m-8 0h16m-13 4h10m-7 4h4` }); mid.append(c); P.arm[e.id] = { g: c }; }
      else if (e.t === 'battery') { const y = this.at === 'start' ? a[1] - 34 : a[1]; back.append(s('rect', { x: a[0] - 26, y, width: 52, height: 34, rx: 5, class: 'ecu' }), label(a[0], y + 21, 'Battery', { class: 'b on' })); }
      else if (e.t === 'alternator') { const [x, y, w, hh] = e.box, g = s('path', { class: 'fin', d: 'M0-15V15M-13-7.5L13 7.5M-13 7.5L13-7.5' }); back.append(s('rect', { x, y, width: w, height: hh, rx: 7, class: 'ecu' }), ...Object.entries(e.pins).map(([k, t]) => label(xy(k)[0], xy(k)[1] + 15, t, { class: 'on' }))); mid.append(s('circle', { cx: x + w / 2 - 24, cy: y + 48, r: 19, class: 'motor' }), s('g', { transform: `translate(${x + w / 2 - 24} ${y + 48})` }, g), label(x + w / 2 + 2, y + 53, e.label, { class: 'b on', 'text-anchor': 'start' })); P.turn[e.id] = { g, e, x: 0, v: 0 }; }
      else if (e.t === 'asks') { const l = s('path', { class: 'asks', d: `M${e.a}L${e.b[0]} ${e.b[1] - 5}` }); mid.append(l, s('path', { class: 'ink', d: `M${e.b[0] - 4} ${e.b[1] - 8}h8l-4 8z` }), label(e.a[0] - 7, (e.a[1] + e.b[1]) / 2, e.label, { 'text-anchor': 'end' })); P.led[e.id] = l; }
    }
    for (const [k, [x, y, name]] of Object.entries(n)) {
      if (!name) continue;
      const g = s('g', { class: 'pin', role: 'button', tabindex: 0, 'data-p': k, 'aria-label': `Meter on ${name}` }, s('circle', { cx: x, cy: y, r: 10, class: 'hit' }), s('circle', { cx: x, cy: y, r: 4, class: 'dot' }));
      g.addEventListener('click', () => this.touch(k)); g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); this.touch(k); } });
      P.dot[k] = g; top.append(g);
    }
    this.ring = s('circle', { r: 9.5, class: 'probe', visibility: 'hidden' });
    this.svg = s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'net', role: 'group', 'aria-label': `Diagram: ${C.name}` }, back, mid, top, this.ring);
  }
  // Put the red lead of the meter on a pin
  touch(k) { this.probe = this.probe === k ? null : k; if (this.quiz && this.probe) this.quiz.n++; this.show(); }

  // Everything that depends on the state: contacts, colors of the pins, readings, texts
  show() {
    const S = this.S, C = this.C, P = this.p;
    if (!P || !S) return;
    for (const e of C.e) {
      const q = P.arm[e.id], on = !!S.on[e.id];
      if (q?.arm) q.to = e.t === 'relay' ? on && this.hits[e.id] !== 'open' ? q.no : q.nc : on ? q.no : q.nc;
      if (q?.arm && q.x === null) { q.x = [...q.to]; this.swing(q, 1); }
      if (q?.g) q.g.classList.toggle('dead', !this.quiz && this.hits[e.id] === 'open');
      P.coil[e.id]?.classList.toggle('on', on);
      P.zap[e.id]?.classList.toggle('on', !!S.on[e.id + '*']);
      const z = this.zaps[e.id]; if (z) { z.visible = on || !!S.on[e.id + '*']; z.material.color.set(S.on[e.id + '*'] ? '#ffffff' : '#ff9d2a'); z.material.opacity = S.on[e.id + '*'] ? .95 : .55; z.scale.setScalar(S.on[e.id + '*'] ? 1.5 : 1); }
      const l = P.led[e.id]; if (l) l.classList.toggle('on', e.t === 'asks' ? closed(e.when, this.c, S.V) : on);
      const g = P.glow[e.id]; if (g) { const k = clamp(Math.abs(S.I[e.id] ?? 0) * (e.ohm > 5 ? 5 : .05)); g.ring.style.fill = k > .05 ? `color-mix(in srgb,${e.color ?? '#ff4a32'} ${Math.round(35 + 65 * k)}%,#fff)` : ''; }
      const t = P.turn[e.id]; if (t) t.v = e.t === 'alternator' ? this.c.key >= 2 && this.hits[e.id] !== 'open' ? 7 : 0 : ((S.I[e.id] ?? 0) * (e.ohm ?? 1)) * .75;
    }
    for (const [k, g] of Object.entries(P.dot)) g.style.setProperty('--v', `${Math.round(100 * clamp(this.volts(k) / 12))}%`);
    for (const w of C.w) { const f = P.wire[w.id], v = f.v = pace(S.I[w.id] ?? 0, C.eps); for (const q of f.f) q.style.display = v ? '' : 'none'; }
    for (const w of this.wires) { const i = S.I[w.id] ?? 0; w.v = pace(i, C.eps); w.u.amp.value = w.v ? 1 : 0; w.u.hot.value = this.probe && (w.a === this.probe || w.b === this.probe) ? 3 : 0; }
    for (const [id, m] of Object.entries(this.boxes)) { m.material.opacity = S.on[id] ? .62 : .16; m.material.color.set(S.on[id] ? '#ffb321' : '#c9d3da'); }
    const [x, y] = this.probe ? C.n[this.probe] : [0, 0]; this.ring.setAttribute('visibility', this.probe ? 'visible' : 'hidden'); this.ring.setAttribute('cx', x); this.ring.setAttribute('cy', y);
    if (this.lead) { const w = this.wires.find(q => q.a === this.probe) ?? this.wires.find(q => q.b === this.probe); this.lead.visible = !!w; if (w) this.lead.position.copy(w.a === this.probe ? w.P[0] : w.P.at(-1)); }
    const t = $('#livetell'); if (t) t.textContent = TELL[this.at](S, this.c, this.hits);
    const m = $('#livemeter'); if (m) m.replaceChildren(...this.reading());
    const o = $('#livetable'); if (o) o.replaceChildren(...this.table());
    const w = $('#livescope'); if (w && w.dataset.of !== `${this.c.key}${Object.keys(this.hits)}`) { w.dataset.of = `${this.c.key}${Object.keys(this.hits)}`; w.replaceChildren(this.scope()); }
    this.moving = true;
    this.app.touch();
  }
  swing(q, k) { q.x = q.x.map((v, i) => v + (q.to[i] - v) * k); q.arm.setAttribute('d', `M${q.piv}L${q.x}`); }
  reading() {
    const k = this.probe;
    if (!k) return [h('b', {}, '-- V'), h('span', {}, 'Tap a pin on the diagram. The black lead of the meter is on the battery’s minus.')];
    const cols = [...new Set(this.C.w.filter(w => (w.a === k || w.b === k) && !['', '?', 'CABLE'].includes(w.c)).map(w => w.c))], v = this.volts(k);
    return [h('b', { class: this.S.settled ? '' : 'jump' }, `${one(v)} V`), h('span', {}, `${this.C.n[k][2]}.`, ...cols.flatMap(c => [' ', this.app.plugs.chip(c), ` ${this.app.plugs.words(c)}`]))];
  }
  // Where the meter gives the fault away, against the same circuit in good order
  table() {
    if (!this.fault || this.quiz) return [];
    const { L } = differs(this.C, this.C.clock ? { ...this.c, key: 2, ...this.fault.look } : this.c, this.hits, null);
    return [h('h3', {}, this.C.clock ? 'What an oscilloscope shows' : 'What the meter shows'), this.C.clock ? h('p', { class: 'sub' }, `${this.fault.look.ans ? 'While the coil should answer' : 'While a coil is called'}. In real life these pulses are too short for a meter.`) : null, L.length ? h('div', { class: 'list reads' }, L.slice(0, this.C.clock ? 4 : 7).map(q => h('button', { type: 'button', onclick: () => this.touch(q.k) }, q.name, h('small', {}, `${one(q.bad)} V, should be ${one(q.good)} V`)))) : h('p', {}, silent(this.C, this.fault) ? 'Every pin reads as it should, and that is the clue. The voltage arrives, the ground is good, and the part does nothing: then it is the part itself.' : `With the controls as they are, no pin reads differently. ${this.at === 'fans' ? 'Warm up the coolant or switch the A/C on.' : 'Try the other positions of the controls.'}`)];
  }

  // ---- the wires in the van ---------------------------------------------------------------------------------------------
  lay() {
    const { van } = this.app, G = this.group = new THREE.Group(), F = this.app.fuses.data;
    G.userData.stage = true;
    this.boxes = {}; this.zaps = {};
    for (const e of this.C.e) if (e.t === 'coilpack') {
      const m = this.zaps[e.id] = new THREE.Mesh(new THREE.SphereGeometry(.017, 20, 14), new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
      van.settledBox([e.part]).getCenter(m.position); van.root.worldToLocal(m.position); m.renderOrder = 24; m.visible = false; G.add(m);
    }
    const L = this.C.w.filter(w => w.p);
    L.forEach((w, i) => {
      const g = i * 2.39996, z = 1 - 2 * (i + .5) / L.length, r = Math.sqrt(1 - z * z) * .0085, off = new THREE.Vector3(Math.cos(g) * r, z * .0085, Math.sin(g) * r);                          // side by side, like in a loom
      const n = w.p.length, P = w.p.map((q, j) => B(...q).addScaledVector(off, w.c === 'CABLE' ? 0 : clamp(Math.min(j, n - 1 - j) / 3))), curve = new THREE.CatmullRomCurve3(P, false, 'centripetal'), len = curve.getLength(), seg = Math.max(12, Math.round(len / .012));
      const thick = w.c === 'CABLE', [a, b] = w.c.split('/').map(k => PAINT[k] ?? '#24282b'), col = x => new THREE.Color(x), u = { L: { value: len }, at: { value: 0 }, amp: { value: 0 }, hot: { value: 0 }, a: { value: col(a) }, b: { value: col(b ?? a) } };
      const geo = new THREE.TubeGeometry(curve, seg, thick ? .0074 : .0030, thick ? 10 : 7);
      const make = (faint, order) => { const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ ...WIRE, uniforms: { ...u, faint: { value: faint } }, transparent: faint > 0, depthTest: !faint, depthWrite: !faint, toneMapped: false })); m.renderOrder = order; G.add(m); };
      make(0, 5); make(.34, 21);
      this.wires.push({ id: w.id, a: w.a, b: w.b, P, u, x: 0, v: 0 });
    });
    for (const e of this.C.e) if (e.slot) {
      const [b, i] = e.slot.split(':'), r = b === 'apart' ? F.apart[+i] : F.boxes[b].names[+i];
      if (!r?.p) continue;
      const m = new THREE.Mesh(new THREE.BoxGeometry(...r.s.map(x => x + .004)), new THREE.MeshBasicMaterial({ color: '#c9d3da', transparent: true, opacity: .16, depthTest: false, depthWrite: false, toneMapped: false }));
      m.position.copy(B(...r.p)); m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(...r.a.map(v => B(...v)))); m.renderOrder = 23; G.add(m); this.boxes[e.id] = m;
    }
    this.lead = new THREE.Mesh(new THREE.SphereGeometry(.011, 18, 12), new THREE.MeshBasicMaterial({ color: '#e5261a', depthTest: false, depthWrite: false, transparent: true, toneMapped: false })); this.lead.renderOrder = 25; this.lead.visible = false; G.add(this.lead);
    van.root.add(G);
  }
  // One frame. Says whether anything moved
  step(dt) {
    if (!this.at || !this.p || !this.S) return false;
    this.t += dt;
    if (!this.S.settled && this.t > .06) { this.t = 0; this.run(1); }                                // a relay that rattles
    if (this.c.idle) this.idle(dt);
    if (this.C.clock) this.crank(dt);
    let live = false;
    if (!calm) {
      for (const f of Object.values(this.p.wire)) if (f.v) { live = true; f.x = (f.x + f.v * dt * 105) % 1400; for (const q of f.f) q.style.strokeDashoffset = -f.x; }
      for (const w of this.wires) if (w.v) { live = true; w.x = (w.x + w.v * dt * .55) % 170; w.u.at.value = w.x; }
      const turns = {};
      for (const t of Object.values(this.p.turn)) {
        t.w = (t.w ?? 0) + (t.v - (t.w ?? 0)) * Math.min(1, dt * 1.6);
        if (Math.abs(t.w) > .02) { live = true; t.x = (t.x + t.w * dt * 57) % 360; t.g.setAttribute('transform', `rotate(${t.x})`); }
        if (/^fan_/.test(t.e.part ?? '')) turns[t.e.part] = this.spin[t.e.part] = (this.spin[t.e.part] ?? 0) + t.w * dt * 1.5;
      }
      if (Object.keys(turns).length && live) { this.app.van.turns = turns; this.app.van.dirty = true; }
    }
    for (const q of Object.values(this.p.arm)) if (q.arm && q.to && (Math.abs(q.x[0] - q.to[0]) > .1 || Math.abs(q.x[1] - q.to[1]) > .1)) { live = true; this.swing(q, calm ? 1 : Math.min(1, dt * 26)); }
    const m = this.moving; this.moving = false;
    return live || m;
  }
  // In a film: circuit k as it stands at time t. plan: [[from when, the controls]], so that every frame follows from its time alone. k = null clears the stage
  reel(k, plan, t) {
    if (!k) { if (this.shot) { this.clear(); this.at = this.shot = null; } return; }
    if (this.shot !== k) {
      this.clear(); this.at = this.shot = k; this.hits = {}; this.lay();
      let was = null;
      this.acts = plan.map(([from, c], i) => { was = solve(this.C, c, {}, was); return { from, to: plan[i + 1]?.[0] ?? 1e9, S: was }; });
    }
    const now = this.acts.findLast(a => a.from <= t) ?? this.acts[0], C = this.C, turns = {};
    for (const w of this.wires) {
      const i = now.S.I[w.id] ?? 0; w.u.amp.value = pace(i, C.eps) ? 1 : 0;
      w.u.at.value = this.acts.reduce((x, a) => x + pace(a.S.I[w.id] ?? 0, C.eps) * Math.max(0, Math.min(t, a.to) - a.from), 0) * .55 % 170;
    }
    for (const [id, m] of Object.entries(this.boxes)) { m.material.opacity = now.S.on[id] ? .62 : .16; m.material.color.set(now.S.on[id] ? '#ffb321' : '#c9d3da'); }
    for (const e of C.e) if (e.t === 'motor' && /^fan_/.test(e.part)) {
      let x = 0, v = 0;                                                                   // the fan runs up and down: worked through in small steps
      for (let q = 0; q < t; q += 1 / 60) { const a = this.acts.findLast(a => a.from <= q) ?? this.acts[0]; v += ((a.S.I[e.id] ?? 0) * e.ohm * .75 - v) / 60 * 1.6; x += v / 60 * 1.5; }
      turns[e.part] = x;
    }
    this.app.van.turns = Object.keys(turns).length ? turns : null;
  }
  // Turn the crankshaft in slow motion. Every 120 degrees the next cylinder is due: its coil charges, fires and answers
  crank(dt) {
    if (this.c.key === 2) this.ang = ((this.ang ?? 0) + dt * [0, 64, 300][this.c.pace]) % 720;
    const a = this.ang ?? 0, i = Math.floor(a / 120) + 1, x = a % 120, on = this.c.key === 2, igt = on && x >= 14 && x < 60 ? i : 0, ans = on && x >= 60 && x < 86 ? i : 0;
    this.cursor?.setAttribute('transform', `translate(${52 + a / 720 * 288})`);
    if (igt !== this.c.igt || ans !== this.c.ans) { this.c.igt = igt; this.c.ans = ans; this.S = solve(this.C, this.c, this.hits, this.S); this.show(); }
  }
  // What an oscilloscope would draw over two turns of the crankshaft
  scope() {
    const runs = this.c.key === 2, seen = runs && !this.hits.crank, X = a => (52 + a / 720 * 288).toFixed(1), L = [], text = (y, t) => s('text', { x: 6, y: y + 4 }, t);
    let d = `M${X(0)} 18`;
    if (seen) for (let a = 0; a <= 720; a += 1.25) { const q = a % 360; d += `L${X(a)} ${(18 - (q < 340 ? 10 * Math.sin(q / 10 * 2 * Math.PI) : 0)).toFixed(1)}`; } else d += `H${X(720)}`;      // 36 spaces, two of them empty
    L.push(text(18, 'Crank'), s('path', { d }));
    const pulse = (y, h0, from, to, on) => { let p = `M${X(0)} ${y}`; for (let i = 0; i < 6; i++) if (on(i + 1)) p += `H${X(i * 120 + from)}V${y - h0}H${X(i * 120 + to)}V${y}`; return s('path', { d: `${p}H${X(720)}` }); };
    for (let i = 1; i <= 6; i++) L.push(text(32 + i * 17, `Coil ${i}`), pulse(38 + i * 17, 11, 14, 60, q => seen && q === i));
    const heard = i => seen && !this.hits[`coil_${i}`] && !this.hits.G_g121 && !Object.keys(this.hits).some(k => /^w/.test(k));
    L.push(text(160, 'Answer'), pulse(this.c.key ? 154 : 166, this.c.key ? -12 : 0, 60, 86, heard));
    this.cursor = s('path', { class: 'now', d: 'M0 4V170' });
    return s('svg', { viewBox: '0 0 344 174', class: 'scope', role: 'img', 'aria-label': 'Oscilloscope: crankshaft sensor, the calls for six coils and their answers over two turns' }, L, this.cursor);
  }
  // Standing in traffic, many times faster than in real life: the engine heats, the fans cool
  idle(dt) {
    const S = this.S, v = (Math.max(0, S.V.lp - S.V.lm) + Math.max(0, S.V.rp - S.V.rm)) / 24;
    this.c.temp = clamp(this.c.temp + dt * (this.c.key ? 3.4 + 1.2 * this.c.ac - 9.5 * v : -1.5), 20, 118);
    const e = $('#live-temp'); if (e) { e.value = this.c.temp; this.stroke(e); }
    const was = JSON.stringify(S.on);
    this.S = solve(this.C, this.c, this.hits, S);
    if (JSON.stringify(this.S.on) !== was) { play('click'); this.show(); }
  }

  // ---- the panel --------------------------------------------------------------------------------------------------------
  stroke(e) { e.style.setProperty('--v', `${100 * (e.value - e.min) / (e.max - e.min)}%`); const o = e.closest('.ctl1')?.querySelector('output'); if (o) o.textContent = this.degrees(+e.value); }
  degrees(c) { return `${Math.round(c)} °C, ${Math.round(c * 1.8 + 32)} °F`; }
  control(x) {
    if (x.toggle) return h('button', { type: 'button', class: 'switch', role: 'switch', 'data-k': x.k, 'aria-checked': String(!!this.c[x.k]), onclick: e => { this.set(x.k, this.c[x.k] ? 0 : 1); e.currentTarget.setAttribute('aria-checked', String(!!this.c[x.k])); } }, h('span', {}, x.name, x.k === 'idle' ? h('small', {}, 'Runs much faster than in real life') : null));
    if (x.opts) return h('div', { class: 'ctl1' }, h('span', { class: 'lbl', id: 'll-' + x.k }, x.name), h('div', { class: 'in seg', role: 'group', 'aria-labelledby': 'll-' + x.k }, x.opts.map((t, i) => h('button', { type: 'button', 'data-k': x.k, 'data-i': i, 'aria-pressed': String(this.c[x.k] === i), onclick: e => { this.set(x.k, i); for (const q of e.currentTarget.parentNode.children) q.setAttribute('aria-pressed', String(q === e.currentTarget)); } }, t))));
    return h('div', { class: 'ctl1' }, h('label', { class: 'lbl', for: 'live-' + x.k }, x.name, h('output', { for: 'live-' + x.k }, this.degrees(this.c[x.k]))), h('input', { type: 'range', id: 'live-' + x.k, min: x.min, max: x.max, step: 1, value: this.c[x.k], style: `--v:${100 * (this.c[x.k] - x.min) / (x.max - x.min)}%`, oninput: e => { this.stroke(e.currentTarget); this.set(x.k, +e.currentTarget.value); } }));
  }
  enlarge() {
    this.big = !this.big;
    $('#livebig')?.remove();
    if (this.big) document.body.append(h('div', { id: 'livebig', role: 'region', 'aria-label': 'Diagram, enlarged' }, this.svg, h('button', { type: 'button', class: 'btn', onclick: () => { this.enlarge(); this.app.ui.draw(); $('#livesize')?.focus(); } }, 'Make it small again')));
    this.app.ui.draw();
  }
  // Which fault is it? The page breaks something and says nothing
  hide() {
    const L = this.C.f, f = L[Math.floor(Math.random() * L.length)];
    this.quiz = { f, n: 0, said: null, wrong: new Set() }; this.probe = null; this.hit(f); this.app.ui.draw();
  }
  guess(f) { const q = this.quiz; if (f === q.f) { this.quiz = null; this.hit(f); this.solved = q; } else { q.wrong.add(f.id); q.said = f; } this.app.ui.draw(); }
  faults() {
    const C = this.C, q = this.quiz;
    if (q) return h('div', { class: 'stack', id: 'livequiz' }, h('h3', {}, 'Something is broken'), h('p', { role: 'status' }, q.said ? `Not that: ${q.said.name[0].toLowerCase()}${q.said.name.slice(1)}. Look at the readings again.` : 'Work the controls and put the meter on some pins. When you know, say what it is.'), h('div', { class: 'list' }, C.f.map(f => h('button', { type: 'button', disabled: q.wrong.has(f.id), 'data-f': f.id, onclick: () => this.guess(f) }, f.name))), h('button', { type: 'button', class: 'btn', onclick: () => { this.quiz = null; this.hit(null); this.app.ui.draw(); } }, 'Give up'));
    const won = this.solved; this.solved = null;
    return h('div', { class: 'stack', id: 'livefaults' }, h('h3', {}, 'Break something'), won ? h('p', { role: 'status' }, `Right. You put the meter on ${won.n} ${won.n === 1 ? 'pin' : 'pins'}${won.wrong.size ? ` and guessed wrong ${won.wrong.size === 1 ? 'once' : won.wrong.size + ' times'}` : ''}.`) : null,
      h('div', { class: 'list pick', role: 'group', 'aria-label': 'Fault' }, [null, ...C.f].map(f => h('button', { type: 'button', 'data-f': f?.id ?? '', 'aria-pressed': String(this.fault === f), onclick: () => { this.hit(f); this.app.ui.draw(); } }, f?.name ?? 'All is well'))),
      this.fault ? h('p', {}, this.fault.why) : null, h('div', { id: 'livetable', class: 'stack' }, this.table()),
      h('button', { type: 'button', class: 'btn go', onclick: () => this.hide() }, 'Hide a fault from me'));
  }
  panel() {
    const C = this.C;
    if (!C) return null;
    return [h('div', { class: 'stack' }, backTo('Care', () => { this.leave(); this.app.ui.draw(); }), h('h2', { id: 'livetitle', tabindex: '-1' }, C.name), h('p', {}, C.say)),
      h('div', { class: 'stack' }, C.ctl.map(x => this.control(x))),
      h('div', { class: 'live' }, h('p', { id: 'livetell', role: C.clock ? null : 'status' }, TELL[this.at](this.S, this.c, this.hits)), h('div', { id: 'livemeter', class: 'dmm', role: C.clock ? null : 'status' }, this.reading())),
      h('div', { class: 'netbox' }, this.big ? h('p', { class: 'sub' }, 'The diagram is enlarged.') : this.svg, C.clock ? h('div', { id: 'livescope', 'data-of': `${this.c.key}${Object.keys(this.hits)}` }, this.scope()) : null, h('button', { type: 'button', class: 'btn', id: 'livesize', 'aria-pressed': String(this.big), onclick: () => this.enlarge() }, this.big ? 'Make it small again' : 'Enlarge the diagram')),
      this.faults(),
      h('p', { class: 'sub' }, C.doubt, ' Voltages follow from the circuit. The currents are typical for such parts, not measured. Pins, colors and connections are from: ', ...C.src.flatMap((i, k) => [k ? ', ' : '', h('a', { href: this.data.sources[i].url, target: '_blank', rel: 'noopener' }, this.data.sources[i].name)]), '. Your own wiring manual has the last word.')];
  }
}

// The film crew. A film is a list of shots, written as data (see shots.js), and every picture depends on its time alone:
// that is what lets you scrub, save a video, and record frame by frame at any quality.
import * as THREE from 'three';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { real } from './real.js';
import { SRC_COL } from './van.js';
import { play } from './sound.js';
import { reel, job, code } from './shots.js';

const V3 = THREE.Vector3, Q = THREE.Quaternion;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = t => t * t * t * (t * (6 * t - 15) + 10);
const span = (q, a, b) => clamp((q - a) / Math.max(1e-6, b - a));
const GRADE = 'contrast(1.14) saturate(1.18)';                       // the photo style is graded in CSS, a saved video has to do it itself
const BLOCK = new Set(['block', 'head_f', 'head_r', 'valve_cover_f', 'valve_cover_r', 'plenum', 'oil_pan', 'trans_case']);      // enough of the engine to see where things sit
const FONT = '"Barlow Semi Condensed",Barlow,sans-serif', TEXT = 'Barlow,sans-serif', RED = '#c22b22', GRAY = '#8b98a4';

// A camera lens: what is not in focus blurs, by the optics of a full-frame camera
class Lens extends Pass {
  constructor(depth) {
    super();
    this.quad = new FullScreenQuad(this.material = new THREE.ShaderMaterial({
      depthTest: false, depthWrite: false,
      uniforms: { tDiffuse: { value: null }, tD: { value: depth }, px: { value: new THREE.Vector2() }, near: { value: .03 }, far: { value: 60 }, focus: { value: 3 }, blur: { value: 0 }, top: { value: 12 } },
      vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse,tD;uniform vec2 px;uniform float near,far,focus,blur,top;
        float dz(vec2 p){float d=texture2D(tD,p).x;return near*far/(far-d*(far-near));}
        float size(float z){return min(abs(blur*(z-focus)/z),top);}
        void main(){float z=dz(u),s=size(z),r=top*.09,step=top*top/110.,n=1.,a=0.;vec4 c=texture2D(tDiffuse,u);vec3 sum=min(c.rgb,vec3(6.));
          for(int i=0;i<64;i++){if(r>=top)break;a+=2.39996323;vec2 p=u+vec2(cos(a),sin(a))*px*r;float zz=dz(p),ss=size(zz);
            if(zz>z)ss=min(ss,s*2.);sum+=mix(sum/n,min(texture2D(tDiffuse,p).rgb,vec3(6.)),smoothstep(r-.5,r+.5,ss));n+=1.;r+=step/r;}
          gl_FragColor=vec4(sum/n,c.a);}`
    }));
  }
  render(r, write, read) {
    const u = this.material.uniforms;
    u.tDiffuse.value = read.texture;
    u.px.value.set(1 / read.width, 1 / read.height);
    r.setRenderTarget(this.renderToScreen ? null : write);
    this.quad.render(r);
  }
  dispose() { this.material.dispose(); this.quad.dispose(); }
}

export class Film {
  constructor(app) {
    Object.assign(this, { app, on: false, film: null, t: 0, going: false, el: null });
    const { look } = app, i = look.composer.passes.length - 1;                    // in front of the output pass
    this.lens = new Lens(look.gtao.depthTexture);
    this.lens.enabled = false;
    look.composer.insertPass(this.lens, i);
  }

  // ---- getting in and out: the van you left is the van you come back to -------------------------------------------------
  async start(what, arg) {
    const { app } = this, { van, shop, care, mover, look } = app;
    if (this.on || this.busy) return;
    if (shop.task) return app.ui.toast('Wait until the wrench is done, or stop it first.');
    this.busy = true;
    try {
      await Promise.all([what === 'reel' ? app.live.load() : null, care.load(), new Promise(r => { if (care.numbers(r)) r(); }), ...['600 40px "Barlow Semi Condensed"', '500 20px Barlow', '400 20px Barlow'].map(f => document.fonts.load(f))]);
    } catch { this.busy = false; return app.ui.toast('The film did not load. Check your connection.'); }
    this.busy = false;
    if (app.trace.on) app.ui.rays(false);
    if (app.story) app.stop(true);
    app.lab.leave();
    app.factory.leave();
    const fx = [...van.parts.values()].flatMap(p => p.fx);
    this.keep = {
      style: look.style, cam: [app.camera.position.clone(), app.camera.quaternion.clone()], target: { ...van.target }, now: { ...van.now }, jobs: van.jobs, off: van.off, offK: van.offK, offTo: van.offTo, host: { ...van.host }, xray: van.xray, truth: van.truth,
      selected: van.selected, stateOf: van.stateOf, running: van.running, theta: van.theta, fx, u: fx.map(f => f.u), taken: shop.taken, pull: shop.pull, on: shop.on, held: shop.held, code: care.code, solo: app.solo, focus: document.activeElement
    };
    for (const k in van.now) van.now[k] = van.target[k] = 0;
    Object.assign(van, { jobs: new Map(), off: new Map(), offK: 1, offTo: 1, xray: false, truth: false, selected: null, stateOf: () => 'solid', running: false, theta: 0 });
    if (shop.held) shop.hold(null);
    Object.assign(shop, { taken: [], pull: false, on: false });
    for (const p of van.parts.values()) van.host[p.id] = shop.svc(p.id).rides ?? null;
    fx.forEach(f => { f.u = 0; });
    app.solo = null;
    mover.off = true;
    mover.orbit.enabled = false;
    mover.keys.clear();
    if (look.style !== 'photo') app.style('photo');
    van.look();
    this.on = true;
    this.film = this.cut({ reel, job, code, back: (a, j) => job(a, j, true) }[what](app, arg));
    shop.on = !!this.film.steps;
    this.mark = this.seen = null;
    this.open();
    this.layout();
    this.seek(0);
    this.play(true);
  }

  stop() {
    if (!this.on) return;
    const { app, keep: k } = this, { van, shop, care, mover } = app;
    this.save(false);
    this.play(false);
    this.on = false;
    this.lens.enabled = false;
    for (const t of Object.keys(shop.home)) shop.park(t);
    shop.sock.visible = false;
    Object.assign(van.target, k.target);
    Object.assign(van.now, k.now);
    Object.assign(van.host, k.host);
    Object.assign(van, { jobs: k.jobs, off: k.off, offK: k.offK, offTo: k.offTo, xray: k.xray, truth: k.truth, selected: k.selected, stateOf: k.stateOf, running: k.running, theta: k.theta });
    k.fx.forEach((f, i) => { f.u = k.u[i]; });
    Object.assign(shop, { taken: k.taken, pull: k.pull, on: k.on });
    app.solo = k.solo;
    app.live.reel(null);
    care.lines.visible = true;
    if (k.code) care.draw(k.code); else care.lines.clear();
    app.camera.position.copy(k.cam[0]);
    app.camera.quaternion.copy(k.cam[1]);
    mover.off = false;
    mover.orbit.enabled = mover.mode === 'orbit';
    for (const g of Object.values(van.lift)) g.visible = true;
    app.style(k.style);
    if (k.held) shop.hold(k.held);
    document.body.classList.remove('film');
    this.el.hidden = true;
    app.look.stage.push(...(this.cleared ?? []));
    van.look();
    shop.look();
    this.light(true);
    app.resize();
    app.ui.draw();
    k.focus?.isConnected ? k.focus.focus() : document.querySelector('#tab-' + app.ui.tab).focus();
  }

  // ---- the cutting room: shots become times, and every camera path is worked out once ------------------------------------
  cut(f) {
    let t = 0;
    f.at = f.shots.map(s => { const a = t; t += s.d; return a; });
    f.len = t;
    f.cues = f.shots.flatMap((s, i) => (s.cues ?? []).map(c => ({ ...c, t: c.t + f.at[i] }))).sort((a, b) => a.t - b.t);
    return f;
  }

  shotAt(t) {
    const { at, shots } = this.film;
    let i = shots.length - 1;
    while (i && t < at[i]) i--;
    return i;
  }

  // Everything on the stage, as it is at time t
  pose(t) {
    const { app, film } = this, { van, shop, care, camera } = app, i = this.shotAt(t), s = film.shots[i], q = Math.min(s.d, t - film.at[i]);
    this.s = s; this.q = q; this.i = i;
    for (const k in van.now) { const x = s.set?.[k] ?? 0; van.now[k] = van.target[k] = typeof x === 'number' ? x : x[0] + (x[1] - x[0]) * ease(span(q, x[2] ?? 0, x[3] ?? s.d)); }
    van.running = !!s.run;
    van.theta = s.run ? (t - film.at[i]) * s.run : 0;
    // parts and their fasteners: what is off already, what is being undone, what is still on
    let pulled = false;
    if (film.steps) {
      van.off.clear();
      film.steps.forEach((x, j) => {
        const on = j > (s.step ?? -1), now = j === s.step;
        const go = (a, b) => film.back ? 1 - span(q, a, b) : span(q, a, b);                       // going back on, everything runs the other way
        for (const f of x.fx) f.f.u = on ? 0 : now ? go(f.a, f.b) : 1;
        if (on) return;
        x.way.t = now ? go(x.out[0], x.out[1]) : 1;
        if (x.way.t > 0) van.off.set(x.id, x.way);
        if (x.pull && x.way.t > 0) pulled = true;
      });
      if (pulled !== shop.pull) {
        if (pulled) shop.pulled();
        else { shop.pull = false; for (const id of shop.data.engine.parts) if (id !== 'block') van.host[id] = shop.svc(id).rides ?? null; }
      }
    }
    // the set: some shots need the hoist out of the way, and one is a drawing
    for (const g of Object.values(van.lift)) g.visible = !s.clear;
    if (app.look.style !== (s.style ?? 'photo')) { app.look.style = s.style ?? 'photo'; app.renderer.domElement.classList.toggle('photo', !s.style); }
    // who is lit, who is a ghost
    const L = [].concat(s.look ?? {}), l = L.findLast(x => (x.t ?? 0) <= q) ?? L[0], key = `${film.id} ${i} ${L.indexOf(l)}`;
    if (key !== this.seen) {
      this.seen = key;
      const hot = new Set(l.hot), next = new Set(l.next), solid = new Set(l.solid), gone = new Set(l.gone), shell = p => p.system === 'Body' || p.system === 'Glass & lights' || p.system === 'Wheels' || BLOCK.has(p.id);
      van.xray = !!l.xray;
      van.truth = !!l.truth;
      van.stateOf = p => gone.has(p.id) ? 'hidden' : hot.has(p.id) ? 'hot' : next.has(p.id) ? 'next' : solid.has(p.id) || solid.has(p.system) || !l.ghost ? 'solid' : shell(p) ? 'ghost' : 'hidden';
      van.look();
    }
    care.lines.visible = !!s.wire;
    if (s.wire) {
      const k = ease(span(q, s.wire[0], s.wire[1]));
      for (const m of care.lines.children) {
        const n = m.geometry.index.count;
        if (m.geometry.type === 'TubeGeometry') m.geometry.setDrawRange(0, Math.round(n * k / 36) * 36);
      }
    }
    app.live.reel(s.live?.k ?? null, s.live?.plan, q);
    van.apply();
    // the camera, on its rail
    const c = s.cam, k = c.hold ? 0 : c.ease ? ease(span(q, c.ease[0], c.ease[1])) : q / s.d, at = c.path(k), p = at.p, a = at.a;
    if (c.from && q < c.from.d) { const e = ease(q / c.from.d), b = c.from; this.arc(p, a, b, e); }
    if (c.ease && q > c.ease[1]) p.lerp(a, .012 * (q - c.ease[1]) ** 2 / (1 + q - c.ease[1]));      // never dead still: it creeps in while you read
    camera.position.copy(p);
    camera.up.set(0, 1, 0);
    camera.lookAt(a);
    camera.aspect = 16 / 9;
    camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(18 / at.mm * 9 / 16));
    camera.clearViewOffset();
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    // focus and blur, as a 36 mm wide sensor sees it
    const f = at.mm / 1000, d = Math.max(.12, s.focus ? s.focus.distanceTo(p) : a.distanceTo(p)), W = app.look.composer.renderTarget1.width, u = this.lens.material.uniforms;
    this.lens.enabled = app.look.ao;
    u.near.value = camera.near; u.far.value = camera.far; u.focus.value = d;
    u.blur.value = f * f / ((s.stop ?? 5.6) * (d - f)) / .036 * W / 2;
    u.top.value = Math.max(3, W * .0075);
    if (film.steps) { this.tool(s, q); shop.place(); }
    this.light();
  }

  // Swing from where the last shot ended to where this one starts, round the thing you look at and not through it
  arc(p, a, b, e) {
    const to = a.clone().lerp(b.a, 1 - e), v0 = b.p.clone().sub(b.a), v1 = p.clone().sub(a), r = v0.length() * (1 - e) + v1.length() * e;
    const turn = new Q().setFromUnitVectors(v0.clone().normalize(), v1.clone().normalize());
    v0.normalize().applyQuaternion(new Q().slerp(turn, e)).multiplyScalar(r);
    a.copy(to);
    p.copy(to).add(v0);
    p.y = Math.max(p.y, .12);                                                                  // a swing from below to the side stays above the floor
  }

  // The hand tool that is at work, or on its way there
  tool(s, q) {
    const { shop } = this.app, x = this.film.steps[s.step];
    for (const k of this.film.tools) shop.park(k);
    shop.sock.visible = false;
    if (!x) return;
    if (x.pull) {
      const j = shop.nodes.get('tool_tjack'), b = this.app.van.get('block'), g = b.group.position.x, h = shop.home.tjack.pos, k = this.film.back ? 1 - ease(span(q, x.out[1] + .2, x.out[1] + 1.2)) : ease(span(q, x.out[0] - 1.4, x.out[0] - .1));
      j.position.lerpVectors(h, new V3(g, 0, b.org.z), k);
      j.quaternion.slerp(new Q(), k);
    }
    const L = x.fx.filter(f => f.tool);
    if (!L.length || q < L[0].a - .5 || q > L.at(-1).b + .35) return;
    const n = Math.max(0, L.findLastIndex(f => q >= f.a)), f = L[n], k = span(q, f.a, f.b), o = shop.nodes.get('tool_' + f.tool);
    if (!o) return;
    shop.sock.visible = shop.usesSocket(f.tool);
    shop.swing(f.f, f.tool, k, !!this.film.back);
    const h = shop.home[f.tool], blend = (from, qf, e) => { o.position.lerpVectors(from, o.position.clone(), e); o.quaternion.copy(qf.clone().slerp(o.quaternion.clone(), e)); };
    if (q < f.a && n === 0) blend(shop.toolPose(f.f, f.tool, 0, .30).pos, o.quaternion.clone(), ease(span(q, f.a - .5, f.a)));
    else if (k >= 1 && L[n + 1]) { const g = L[n + 1], e = ease(span(q, f.b, g.a)); if (g.tool === f.tool) { const to = shop.toolPose(g.f, g.tool, 0, .02); o.position.lerp(to.pos, e); o.quaternion.slerp(to.q, e); } }
    else if (k >= 1) { const away = shop.toolPose(f.f, f.tool, 0, .34); o.position.lerp(away.pos, ease(span(q, f.b, f.b + .35))); }
    if (h) shop.socketOn(o, f.f);
  }

  // Shadows follow what moves; a work lamp comes on under the van and over the open hood
  light(force) {
    const { app } = this, { van, camera } = app, n = van.now, now = [...Object.values(n), van.theta, this.seen, ...[...van.off.values()].map(o => o.t)].join();
    if (now !== this.mark || force) { this.mark = now; app.renderer.shadowMap.needsUpdate = true; real.uLift.value = n.lift; app.sun.shadow.radius = 5 + 2 * n.lift; }
    if (!this.on) return;
    const p = camera.position, under = p.y < n.lift + .2 && p.x > -1.2 && p.x < 4.2 && Math.abs(p.z) < 1.05, bay = n.hood > .5 && n.explode < .1 && p.x < .6 && p.x > -2.4 && Math.abs(p.z) < 1.3;
    app.lamp.intensity = this.s.lamp ?? (under ? 2.6 : bay ? .9 : 0);
  }

  // ---- running ------------------------------------------------------------------------------------------------------------
  frame(now) {
    const dt = Math.min(.25, Math.max(0, (now - (this.last ?? now)) / 1000));
    this.last = now;
    if (this.going) {
      const was = this.t, end = this.film.len;
      this.t = Math.min(end, was + dt);
      for (const c of this.film.cues) if (c.t > was && c.t <= this.t) play(c.kind, c.len);
      if (this.t >= end) { this.play(false); if (this.rec) this.save(true); }
      this.fresh = true;
    }
    if (!this.fresh) return;
    this.fresh = false;
    this.draw();
  }
  draw() {
    this.pose(this.t);
    this.app.look.render();
    const c = this.cv, x = c.getContext('2d');
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.clearRect(0, 0, c.width, c.height);
    x.scale(this.pr, this.pr);
    this.graphics(x, this.F, this.T);
    if (this.out) this.print(this.out);
    this.controls();
  }
  // Picture and graphics together on one canvas, for a video
  print(c, from = this.app.renderer.domElement) {
    const x = c.getContext('2d'), W = c.width, H = c.height, F = { x: 0, y: 0, w: W, h: H };
    x.setTransform(1, 0, 0, 1, 0, 0);
    x.globalAlpha = 1;
    x.filter = this.s.style ? 'none' : GRADE;
    x.drawImage(from, 0, 0, W, H);
    x.filter = 'none';
    this.graphics(x, F, null);
  }
  seek(t) { this.t = clamp(t, 0, this.film.len); this.fresh = true; }
  play(on) {
    if (on && this.t >= this.film.len) this.t = 0;
    this.going = on;
    this.fresh = true;
    if (this.el) this.button.textContent = on ? 'Pause' : this.t >= this.film?.len ? 'Play again' : 'Play';
  }

  // ---- saving: plays the film once and keeps what it shows ----------------------------------------------------------------
  static able() { return !!(window.MediaRecorder && HTMLCanvasElement.prototype.captureStream && 'filter' in CanvasRenderingContext2D.prototype); }
  save(on) {
    if (on === false) { if (this.rec) { this.rec.drop = true; this.rec.stop(); } return; }
    if (this.rec) { this.rec.stop(); return; }
    const type = ['video/mp4;codecs=avc1.640028', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'].find(m => MediaRecorder.isTypeSupported(m));
    this.out = Object.assign(document.createElement('canvas'), { width: 1280, height: 720 });
    this.layout();
    this.seek(0);
    this.draw();
    const rec = this.rec = new MediaRecorder(this.out.captureStream(30), { mimeType: type, videoBitsPerSecond: 12e6 }), bits = [];
    rec.ondataavailable = e => { if (e.data.size) bits.push(e.data); };
    rec.onstop = () => {
      this.rec = this.out = null;
      if (!rec.drop) {
        const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob(bits, { type })), download: `sienna-${this.film.id}.${type.includes('mp4') ? 'mp4' : 'webm'}` });
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 20000);
        this.app.ui.toast('Video saved to your downloads.');
      }
      if (this.on) { this.layout(); this.fresh = true; }
    };
    rec.start(1000);
    this.play(true);
  }

  // ---- the frame around it ------------------------------------------------------------------------------------------------
  open() {
    if (!this.el) {
      const mk = (t, at = {}, ...kids) => { const e = Object.assign(document.createElement(t), at); e.append(...kids); return e; };
      this.cv = mk('canvas');
      this.cv.setAttribute('aria-hidden', 'true');
      this.said = mk('p', { className: 'vh' });
      this.said.setAttribute('role', 'status');
      this.button = mk('button', { type: 'button', className: 'btn go', onclick: () => this.play(!this.going) }, 'Pause');
      this.range = mk('input', { type: 'range', min: '0', step: '0.01', oninput: e => { this.play(false); this.seek(+e.target.value); } });
      this.range.setAttribute('aria-label', 'Position in the film');
      this.clock = mk('output');
      this.saver = mk('button', { type: 'button', className: 'btn', onclick: () => this.rec ? this.save(false) : this.save() }, 'Save video');
      const close = mk('button', { type: 'button', className: 'btn', onclick: () => this.stop() }, 'Close');
      this.el = mk('div', { id: 'film' }, this.cv, this.said, mk('div', { className: 'strip' }, this.button, this.range, this.clock, ...(Film.able() ? [this.saver] : []), close));
      this.el.setAttribute('role', 'dialog');
      this.el.setAttribute('aria-modal', 'true');
      document.body.append(this.el);
      this.cv.addEventListener('click', () => { if (!this.rec) this.play(!this.going); });
      this.el.addEventListener('keydown', e => {
        const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
        if (e.key === 'Escape') this.stop();
        else if (e.key === ' ' && e.target.tagName !== 'BUTTON') { this.play(!this.going); e.preventDefault(); } else if (step && e.target !== this.range) {      // from shot to shot
          const { at } = this.film, i = this.shotAt(this.t);
          this.seek(step > 0 ? at[i + 1] ?? this.film.len : this.t - at[i] > 1 ? at[i] : at[Math.max(0, i - 1)]);
        } else return;
        e.stopPropagation();
      });
    }
    this.el.setAttribute('aria-label', this.film.title);
    this.el.hidden = false;
    document.body.classList.add('film');
    this.range.max = this.film.len;
    this.range.value = 0;
    this.button.focus({ preventScroll: true });
  }
  controls() {
    const { t, film } = this, m = x => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, '0')}`;
    this.range.value = t;
    this.range.style.setProperty('--v', 100 * t / film.len + '%');
    this.clock.textContent = `${m(t)} / ${m(film.len)}`;
    this.saver.textContent = this.rec ? 'Stop saving' : 'Save video';
    this.button.disabled = this.range.disabled = !!this.rec;
    const c = this.s.cap, say = [this.s.title?.t, c?.t, c?.s].flat().filter(Boolean).join('. ');
    if (say !== this.said.textContent) this.said.textContent = say;
  }
  layout() {
    const { app } = this, W = innerWidth, H = innerHeight, bar = W <= 560 ? 124 : 68, tall = W / H < 1.2, w = Math.min(W, (H - bar) * 16 / 9), h = w * 9 / 16;
    const F = this.F = { x: (W - w) / 2, y: tall ? Math.max(0, (H - bar - h) * .3) : (H - bar - h) / 2, w, h };
    this.T = tall ? { x: 18, y: F.y + h + 22, w: W - 36 } : null;                       // on a phone held upright the words stand under the picture
    this.pr = Math.min(devicePixelRatio || 1, 2);
    this.cv.width = W * this.pr;
    this.cv.height = H * this.pr;
    const v = app.renderer.domElement.style;
    for (const [k, x] of [['--fx', F.x], ['--fy', F.y], ['--fw', w], ['--fh', h]]) v.setProperty(k, x + 'px');
    if (this.out) app.look.resize(1280, 720, 1); else app.look.resize(Math.round(w), Math.round(h), Math.min(this.pr, app.pr));
    this.fresh = true;
  }

  // ---- motion graphics: titles, captions, call-outs, dimension lines, all pinned to the model -------------------------------
  graphics(x, F, T) {
    const { s, q, film, t, app } = this, plan = !!s.style, ink = plan ? '#14171a' : '#fff', soft = plan ? '#3a4046' : '#e9e6de', u = F.w / 1920, z = n => Math.max(n * u, n >= 60 ? 24 : n >= 36 ? 17 : 13);
    const at = p => { const v = p.clone().project(app.camera); return { x: F.x + (v.x + 1) / 2 * F.w, y: F.y + (1 - v.y) / 2 * F.h, ok: v.z < 1 }; };
    const text = (str, px, py, size, { font = TEXT, w = 400, c = ink, a = 'left', m = 1e9, shade = plan ? 0 : 1 } = {}) => {
      x.font = `${w} ${size}px ${font}`; x.textAlign = a; x.textBaseline = 'alphabetic';
      x.shadowColor = `rgba(0,0,0,${.75 * shade})`; x.shadowBlur = size * .35; x.shadowOffsetY = size * .04;
      const L = [];
      for (const word of String(str).split(' ')) { const try1 = L.length ? L.at(-1) + ' ' + word : word; if (L.length && x.measureText(try1).width <= m) L[L.length - 1] = try1; else L.push(word); }
      x.fillStyle = c;
      L.forEach((l, i) => x.fillText(l, px, py + i * size * 1.22));
      x.shadowColor = 'transparent';
      return { h: L.length * size * 1.22, w: Math.max(...L.map(l => x.measureText(l).width)) };
    };
    const tone = (px, py, w, k = 1) => { const h = Math.max(4, 9 * u); x.fillStyle = RED; x.fillRect(px, py, w * k, h * .64); x.fillStyle = GRAY; x.fillRect(px, py + h * .64, w * k, h * .36); };      // red over gray, like the van
    const seen = (a = 0, b = s.d, i = .45, o = .35) => ease(span(q, a, a + i)) * (1 - ease(span(q, b - o, b)));
    x.save();
    x.save();
    x.beginPath(); x.rect(F.x, F.y, F.w, F.h); x.clip();
    const words = !T && (s.cap || s.legend);
    if (words && !plan) { const g = x.createLinearGradient(0, F.y + F.h * .62, 0, F.y + F.h); g.addColorStop(0, 'rgba(8,9,10,0)'); g.addColorStop(1, 'rgba(8,9,10,.62)'); x.fillStyle = g; x.fillRect(F.x, F.y + F.h * .62, F.w, F.h * .38); }

    // dimension lines, drawn like on a plan: two witness lines, two arrows, the number in the gap
    for (const d of s.dims ?? []) {
      const k = ease(span(q, d.at ?? 0, (d.at ?? 0) + .9)), out = seen(0);
      if (!k) continue;
      const a0 = at(d.a), b0 = at(d.b), a = at(d.a.clone().add(d.o)), b = at(d.b.clone().add(d.o));
      if (!a.ok || !b.ok) continue;
      x.globalAlpha = Math.min(1, out + (q < s.d - .4 ? 1 : 0)) * Math.min(1, k * 3);
      x.strokeStyle = x.fillStyle = ink; x.lineWidth = Math.max(1.2, 2.4 * u); x.shadowColor = plan ? 'transparent' : 'rgba(0,0,0,.7)'; x.shadowBlur = 5 * u;
      const line = (p, r) => { x.beginPath(); x.moveTo(p.x, p.y); x.lineTo(r.x, r.y); x.stroke(); }, L = Math.hypot(b.x - a.x, b.y - a.y), ux = (b.x - a.x) / L, uy = (b.y - a.y) / L, mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      const over = 10 * u, ext = (p, r) => { const l = Math.hypot(r.x - p.x, r.y - p.y) || 1; return { x: r.x + (r.x - p.x) / l * over, y: r.y + (r.y - p.y) / l * over }; };
      line(a0, ext(a0, a)); line(b0, ext(b0, b));
      const size = z(34);
      x.font = `600 ${size}px ${FONT}`;
      const gap = (Math.abs(ux) > .5 ? x.measureText(d.t).width / 2 : size * .8) + 14 * u, e = Math.max(0, L / 2 - gap) * k;
      const p1 = { x: mid.x - ux * gap, y: mid.y - uy * gap }, p2 = { x: mid.x + ux * gap, y: mid.y + uy * gap };
      line(p1, { x: p1.x - ux * e, y: p1.y - uy * e }); line(p2, { x: p2.x + ux * e, y: p2.y + uy * e });
      if (k > .97) for (const [p, w] of [[a, 1], [b, -1]]) { const h = Math.max(8, 20 * u); x.beginPath(); x.moveTo(p.x, p.y); x.lineTo(p.x + (ux * h - uy * h * .26) * w, p.y + (uy * h + ux * h * .26) * w); x.lineTo(p.x + (ux * h + uy * h * .26) * w, p.y + (uy * h - ux * h * .26) * w); x.fill(); }
      x.shadowColor = 'transparent';
      text(d.t, mid.x, mid.y + size * .34, size, { font: FONT, w: 600, a: 'center' });
    }

    // call-outs: a ring on the thing, a line, its name
    for (const m of s.marks ?? []) {
      const a = seen(m.at ?? .5, m.to ?? s.d, .55);
      if (a <= 0) continue;
      const p = at(typeof m.p === 'function' ? m.p() : m.p);
      if (!p.ok) continue;
      const k = ease(span(q, m.at ?? .5, (m.at ?? .5) + .55)), r = Math.max(5, 11 * u), left = m.d[0] < 0, sz = z(32);
      x.font = `600 ${sz}px ${FONT}`;
      const wide = Math.max(x.measureText(m.t).width, m.s ? (x.font = `400 ${z(24)}px ${TEXT}`, x.measureText(m.s).width) : 0) + 56 * u, end = { x: clamp(p.x + m.d[0] * F.w, F.x + (left ? wide : 0), F.x + F.w - (left ? 0 : wide)), y: clamp(p.y + m.d[1] * F.h, F.y + sz * 1.5, F.y + F.h - sz * 2) };      // the name always fits in the picture
      const to = { x: p.x + (end.x - p.x) * k, y: p.y + (end.y - p.y) * k }, l = Math.hypot(to.x - p.x, to.y - p.y) || 1;
      x.globalAlpha = a; x.strokeStyle = ink; x.lineWidth = Math.max(1.2, 2.2 * u); x.shadowColor = 'rgba(0,0,0,.75)'; x.shadowBlur = 6 * u;
      x.beginPath(); x.arc(p.x, p.y, r, 0, 7); x.stroke();
      if (l > r) { x.beginPath(); x.moveTo(p.x + (to.x - p.x) / l * r, p.y + (to.y - p.y) / l * r); x.lineTo(to.x, to.y); x.lineTo(to.x + (left ? -1 : 1) * 26 * u, to.y); x.stroke(); }
      x.shadowColor = 'transparent';
      x.globalAlpha = a * ease(span(q, (m.at ?? .5) + .25, (m.at ?? .5) + .7));
      const tx = to.x + (left ? -1 : 1) * 36 * u;
      text(m.t, tx, to.y + sz * .32, sz, { font: FONT, w: 600, a: left ? 'right' : 'left' });
      if (m.s) text(m.s, tx, to.y + sz * .32 + z(24) * 1.25, z(24), { a: left ? 'right' : 'left', c: '#e4e2dc' });
    }

    // how far each color can be trusted
    if (s.legend) {
      const a = seen(.6), g0 = x.createLinearGradient(F.x, 0, F.x + F.w * .5, 0);
      g0.addColorStop(0, 'rgba(8,9,10,.78)'); g0.addColorStop(.55, 'rgba(8,9,10,.55)'); g0.addColorStop(1, 'rgba(8,9,10,0)');
      x.globalAlpha = a; x.fillStyle = g0; x.fillRect(F.x, F.y, F.w * .5, F.h);
      s.legend.forEach((g, i) => {
        const e = ease(span(q, .6 + i * .18, 1.1 + i * .18)), size = z(30), y0 = F.y + F.h * .10 + i * size * 1.75, px = F.x + F.w * .045;
        x.globalAlpha = a * e; x.fillStyle = SRC_COL[g.k]; x.beginPath(); x.arc(px + size * .36, y0 - size * .32, size * .36, 0, 7); x.fill();
        text(g.n, px + size * 2.55, y0, size, { font: FONT, w: 600, a: 'right' });
        text(g.t, px + size * 2.95, y0, size);
      });
      x.globalAlpha = 1;
    }

    // title card
    if (s.title) {
      const a = seen(s.title.at ?? .5, s.d, .9, .5), e = ease(span(q, s.title.at ?? .5, (s.title.at ?? .5) + 1.1)), size = Math.max(26, 112 * u), px = F.x + F.w * .06, y0 = F.y + F.h * (s.title.y ?? .74);
      const g = x.createLinearGradient(F.x, 0, F.x + F.w * .7, 0);
      g.addColorStop(0, 'rgba(8,9,10,.62)'); g.addColorStop(1, 'rgba(8,9,10,0)');
      x.globalAlpha = a; x.fillStyle = g; x.fillRect(F.x, F.y, F.w * .7, F.h);
      tone(px, y0 - size * 1.12, size * 2.2, e);
      const r = text(s.title.t, px, y0, size, { font: FONT, w: 600, m: F.w * .8 });
      if (s.title.s) text(s.title.s, px, y0 + r.h - size * 1.22 + z(40) * 1.45, z(40), { m: F.w * .7, c: '#efece4' });
    }
    x.globalAlpha = 1;
    x.restore();

    // captions
    if (s.cap) {
      const c = s.cap, a = seen(c.at ?? .25, s.d, .4, c.stay ? 0 : .3), px = T ? T.x : F.x + F.w * .045, m = T ? T.w : F.w * .62, big = T ? 25 : z(54), mid = T ? 17 : z(30), sub = [].concat(c.s ?? []);
      x.globalAlpha = a;
      if (T) {
        let y = T.y;
        if (c.k) { text(c.k, px, y + 13, 15, { c: '#c9c5ba', shade: 0 }); y += 28; }
        y += text(c.t, px, y + big * .85, big, { font: FONT, w: 600, m, shade: 0, c: '#fff' }).h + 6;
        for (const l of sub) y += text(l, px, y + mid, mid, { m, c: '#e4e2dc', shade: 0 }).h + 4;
      } else {
        let y = F.y + F.h * .945;
        x.font = `400 ${mid}px ${TEXT}`;
        for (const l of [...sub].reverse()) { const n = Math.ceil(x.measureText(l).width / m); y -= (n - 1) * mid * 1.22; text(l, px, y, mid, { m, c: soft }); y -= mid * 1.42; x.font = `400 ${mid}px ${TEXT}`; }
        y -= sub.length ? mid * .12 : 0;
        x.font = `600 ${big}px ${FONT}`;
        const n = Math.ceil(x.measureText(c.t).width / m);
        y -= (n - 1) * big * 1.22;
        text(c.t, px, y, big, { font: FONT, w: 600, m });
        tone(px, y - big * 1.12, big * 1.7, ease(span(q, c.at ?? .25, (c.at ?? .25) + .5)));
        if (c.k) text(c.k, F.x + F.w * .955, F.y + F.h * .08, z(28), { a: 'right', c: soft, w: 500 });
      }
      x.globalAlpha = 1;
    }
    // in from black, out to black, and the dips the shot list asks for
    const dark = Math.max(1 - ease(span(t, 0, film.in ?? .8)), film.out ? ease(span(t, film.len - film.out, film.len)) : 0, s.dip ? 1 - ease(span(q, 0, s.dip)) : 0);
    if (dark) { x.fillStyle = `rgba(0,0,0,${dark})`; x.fillRect(F.x, F.y, F.w, F.h); }
    x.restore();
  }
}

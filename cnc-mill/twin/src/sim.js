// Plays the plan: moves the machine, cuts the stock, keeps the clock. No drawing and no text in here.
import { MACHINE as M, PART, STOCK, PART_Z } from './params.js';
import { Stock } from './stock.js';
const CELL = 0.4, ease = u => u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u), seg = (u, a, b) => ease((u - a) / (b - a)), mix = (a, b, u) => a + (b - a) * u;
const Z2 = M.vise.top + PART.T - PART.bossH - 8, GR = 76, LOAD_Y = 150;

export class Sim {
  constructor() { this.t = 0; this.state = null; }
  load(job, an, set, keep) {
    const at = keep && this.job ? this.where() : null; this.job = job; this.an = an; this.set = set; this.snaps = new Map();
    this.end = an.stop ? an.stop.op.t0 + Math.min(8, (an.stop.op.t1 - an.stop.op.t0) * 0.25) : job.total; this.fresh(); this.t = 0;
    if (at) { const o = job.ops.find(q => q.id === at.id); if (o) this.seek(Math.min(this.end, o.t0 + (o.t1 - o.t0) * at.u)); }
  }
  where() { const o = this.op(); return { id: o.id, u: (this.t - o.t0) / (o.t1 - o.t0) }; }
  fresh() { this.a = new Stock(STOCK.L, STOCK.W, CELL, STOCK.above, -(PART.T + STOCK.below)); this.b = null; this.oi = 0; this.si = 0; this.f = 0; this.len = 0; this.live = this.a; }
  op() { const o = this.job.ops; let i = o.findIndex(q => this.t < q.t1 - 1e-9); return o[i < 0 ? o.length - 1 : i]; }
  // cut everything up to time t; returns mm3 removed
  cutTo(t) {
    let v = 0; const ops = this.job.ops;
    while (this.oi < ops.length) {
      const o = ops[this.oi]; if (o.id === 'flip' && t > (o.t0 + o.t1) / 2 && !this.b) { this.b = Stock.flipped(this.a, PART.T, STOCK.below); this.live = this.b; }
      if (o.segs) { const s = o.segs, st = this.live, r = this.an.res[o.id]; st.kind = r.vib ? 3 : o.finish ? 1 : 2;
        while (this.si < s.length / 9) { const i = this.si * 9; if (s[i + 7] >= t) break; const d = s[i + 8] - s[i + 7], u = d > 0 ? Math.min(1, (t - s[i + 7]) / d) : 1, w = this.f, L = Math.hypot(s[i + 3] - s[i], s[i + 4] - s[i + 1], s[i + 5] - s[i + 2]);
          v += st.sweep(mix(s[i], s[i + 3], w), mix(s[i + 1], s[i + 4], w), mix(s[i + 2], s[i + 5], w), mix(s[i], s[i + 3], u), mix(s[i + 1], s[i + 4], u), mix(s[i + 2], s[i + 5], u), o.D / 2, this.len + L * w); if (u < 1) { this.f = u; break; } this.f = 0; this.len += L; this.si++; } }
      if (t < o.t1 - 1e-9) break; if (o.segs && !this.snaps.has(this.oi)) this.snaps.set(this.oi, { q: this.live.save(), two: !!this.b, len: this.len, a: this.b ? null : undefined }); this.oi++; this.si = 0; this.f = 0;
    }
    return v;
  }
  seek(t) {
    t = Math.max(0, Math.min(this.end, t)); if (t < this.t || t > this.t + 60) {
      const ops = this.job.ops; let k = -1; for (const i of this.snaps.keys()) if (ops[i].t1 <= t && i > k) k = i; if (k > this.oi || t < this.t) {
        this.fresh(); if (k >= 0) { const s = this.snaps.get(k); if (s.two) { let last = -1; for (const [i, q] of this.snaps) if (!q.two && i > last) last = i; this.a.load(this.snaps.get(last).q); this.b = Stock.flipped(this.a, PART.T, STOCK.below); this.b.load(s.q); this.live = this.b; } else this.a.load(s.q); this.oi = k + 1; this.len = s.len; } } }
    this.t = t; return this.cutTo(t);
  }
  advance(d) { this.t = Math.min(this.end, this.t + d); return this.cutTo(this.t); }
  // Highlights pacing: each step starts slow enough to watch, then runs ahead
  pace(o, dt) {
    const d = o.t1 - o.t0, u = this.t - o.t0; if (o.kind === 'hand') return dt * d / (o.act === 'inspect' ? 14 : o.act === 'material' ? 3 : 3.4);
    const slow = 14; if (u < slow) return dt * 5.5; const left = Math.max(1, d - slow), W = Math.max(1.6, Math.min(5.5, left / 70)); return dt * (6 + 2 * left / W * Math.sqrt((u - slow) / left));
  }
  pose() {
    const o = this.op(), u = Math.max(0, Math.min(1, (this.t - o.t0) / (o.t1 - o.t0))), st = this.job.stick, two = !!this.b, hi = M.spindle.nose + 150 - st, z0 = two ? Z2 : PART_Z, w = two ? PART.W : STOCK.W, base = two ? Z2 - PART.T : PART_Z - PART.T - STOCK.below;
    const p = { x: 0, y: 0, tip: hi, stick: o.stick || st, door: 0, jaw: w, open: 0, par: base, px: 0, py: 0, pz: z0, rot: 0, spin: 0, cutting: 0, shot: 'wide', noTool: 0, drop: 0, tool: ['mill', this.set.D] };
    const lastTool = () => { for (let i = this.job.ops.indexOf(o) - 1; i >= 0; i--) { const q = this.job.ops[i]; if (q.act === 'tool') return this.toolOf(q); if (q.act === 'probe' || q.act === 'borefind' || q.act === 'height') return ['probe', 0]; } return ['probe', 0]; };
    if (o.segs) {
      const s = o.segs; let a = 0, b = s.length / 9 - 1; while (a < b) { const m = (a + b) >> 1; if (s[m * 9 + 8] < this.t) a = m + 1; else b = m; } const i = a * 9, d = s[i + 8] - s[i + 7], k = d > 0 ? Math.max(0, Math.min(1, (this.t - s[i + 7]) / d)) : 0;
      p.x = mix(s[i], s[i + 3], k); p.y = mix(s[i + 1], s[i + 4], k); p.pzTool = mix(s[i + 2], s[i + 5], k); p.tip = z0 + p.pzTool; p.spin = 1; p.cutting = s[i + 6]; p.tool = o.kind === 'drill' ? ['drill', o.D] : [this.set.mat === 'steel' ? 'mill4' : 'mill', o.D]; p.stick = o.stick; p.mist = 1;
      p.shot = { face: 'left', step: 'close', prof: 'low', bhx: 'over', bore: 'close', phx: 'low', pock: 'close', fboss: 'low', fprof: 'left', fthru: 'over', fbore: 'close', fbore2: 'close', fpock: 'low', drill: 'left', stub: u < 0.5 ? 'close' : 'low', fback: 'left', cb: 'close' }[o.id] || 'close'; p.lift = two ? -14 : 0;
    } else if (o.act === 'material') { p.onBench = 1; p.pz = GR + PART.T + STOCK.below + 60 * seg(u, 0.75, 1); p.shot = 'bench'; p.door = 1; p.y = LOAD_Y; p.noTool = 1; }
    else if (o.act === 'vise') { const d = seg(u, 0.1, 0.6); p.pz = z0 + 190 * (1 - d); p.py = -90 * (1 - d); p.open = 16 * (1 - seg(u, 0.68, 0.92)); p.y = LOAD_Y; p.x = -140; p.door = 1; p.shot = 'load'; p.noTool = 1; }
    else if (o.act === 'probe' || o.act === 'height' || o.act === 'borefind') {
      p.tool = ['probe', 0]; p.shot = o.act === 'borefind' ? 'over' : 'left'; const hx = STOCK.L / 2 + 2, hy = STOCK.W / 2 + 2, up = 14, dn = -5, top = STOCK.above, r = PART.thruD / 2 - 2; let P;
      if (o.act === 'probe') P = [[-hx - 14, 0, 50], [-hx - 14, 0, dn], [-hx, 0, dn], [-hx - 14, 0, dn], [-hx - 14, 0, up], [hx + 14, 0, up], [hx + 14, 0, dn], [hx, 0, dn], [hx + 14, 0, dn], [hx + 14, 0, up], [0, -hy - 12, up], [0, -hy - 12, dn], [0, -hy, dn], [0, -hy - 12, dn], [0, -hy - 12, up], [0, hy + 12, up], [0, hy + 12, dn], [0, hy, dn], [0, hy + 12, dn], [0, hy + 12, up], [0, 0, up], [0, 0, top], [0, 0, 50]];
      else if (o.act === 'height') P = [[52, 58, 50], [44, 47.5, 20], [44, 47.5, -6], [44, 47.5, 20], [-44, 47.5, 20], [-44, 47.5, -6], [-44, 47.5, 20], [0, 0, 50]];
      else P = [[0, 0, 60], [0, 0, -6], [-r, 0, -6], [r, 0, -6], [0, 0, -6], [0, -r, -6], [0, r, -6], [0, 0, -6], [0, 0, 60]];
      const f = Math.min(P.length - 1.001, u * (P.length - 1)), i = Math.floor(f), k = ease(f - i); [p.x, p.y, p.pzTool] = [0, 1, 2].map(q => mix(P[i][q], P[i + 1][q], k)); p.tip = z0 + p.pzTool; p.stick = 60; p.tip = Math.min(p.tip, M.spindle.nose + 150 - 60); }
    else if (o.act === 'tool') { const now = this.toolOf(o), old = lastTool(); p.shot = 'head'; p.y = LOAD_Y; p.door = 1; if (u < 0.42) { p.tool = old; p.drop = -110 * seg(u, 0.12, 0.38); p.noTool = u > 0.38; if (old[0] === 'probe') p.stick = 60; } else { p.tool = now; p.drop = -110 * (1 - seg(u, 0.5, 0.82)); p.noTool = u < 0.48; } }
    else if (o.act === 'gauge') { p.y = LOAD_Y; p.door = 1; p.shot = 'load'; }
    else if (o.act === 'flip') {
      const lift = seg(u, 0.18, 0.4) - seg(u, 0.66, 0.86), turn = seg(u, 0.36, 0.7) * Math.PI, wA = STOCK.W, half = (STOCK.above - PART.T - STOCK.below) / 2; p.y = LOAD_Y; p.door = 1; p.shot = 'load'; p.noTool = 1; p.x = -140; p.open = 18 * (seg(u, 0.02, 0.16) - seg(u, 0.88, 1)); p.jaw = mix(wA, PART.W, seg(u, 0.4, 0.6)); p.par = mix(PART_Z - PART.T - STOCK.below, Z2 - PART.T, u > 0.5 ? 1 : 0);
      const cz = mix(PART_Z + half, Z2 - half - PART.T, seg(u, 0.45, 0.65)) + 120 * lift; p.py = -30 * lift; if (!two) { p.pz = cz - half * Math.cos(turn); p.py += half * Math.sin(turn); p.rot = turn; } else { const c2 = -half - PART.T, r2 = turn - Math.PI; p.pz = cz - c2 * Math.cos(r2); p.py += c2 * Math.sin(r2); p.rot = r2; } }
    else if (o.act === 'inspect') { p.onBench = 1; p.rot = Math.PI; p.y = LOAD_Y; p.noTool = 1; p.door = 1; p.shot = 'part'; p.pz = GR + 0.2; const k = u * 3 % 1, touch = seg(k, 0.25, 0.45) - seg(k, 0.75, 0.95), i = Math.floor(u * 3), zt = [PART.T, PART.T - PART.bossH, PART.T - PART.bossH][Math.min(2, i)]; p.px = [4, -34, 62][Math.min(2, i)] * 0 + mix(-6, 26, seg(u, 0.05, 0.9)); p.turn = -0.35 + u * 0.7; p.gauge = GR + mix(PART.T + 34, zt + 8, touch) + (zt < PART.T ? 6 : 0); }
    if (this.an.stop && this.t >= this.end - 1e-6) { p.spin = this.an.stop.why === 'axis' ? 1 : 0; p.cutting = 0; p.mist = 0; }
    return { o, u, p };
  }
  toolOf(o) { return o.tool === 'drill' ? ['drill', PART.holeD] : o.tool === 'small' ? ['mill4', o.D] : [this.set.mat === 'steel' ? 'mill4' : 'mill', this.set.D]; }
}

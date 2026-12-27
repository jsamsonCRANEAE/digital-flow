// Runs the physics for every operation in the plan, then predicts each dimension on the drawing with its spread.
import { INPUTS, PART, DRAWING, FINISH, CARBIDE, MATERIALS, GAUGE } from './params.js';
import * as X from './physics.js';

const AE = [0.01, 0.04, 0.1, 0.18, 0.28, 0.42, 0.65];
export function verdict(r, ap) { return r.bend > CARBIDE.breakMPa ? 'break' : r.T > r.Tav ? 'stall' : r.P > r.Pav ? 'trip' : r.feedForce > r.thrust ? 'axis' : r.vib > X.SHAKY ? 'chatter' : 'ok'; }

// quick = test each cut only at its own depth. Same verdicts, but no chatter limit to show, and several times faster
export function analyse(set, job, quick = false) {
  const v = X.draw(), res = {}; let stop = null; const memo = {};
  for (const o of job.ops) {
    if (o.kind === 'hand') continue;
    if (o.kind === 'drill') { res[o.id] = { ...X.drillCut(set, v, o), vib: 0, lim: null }; }
    else {
      const r = X.cut(set, v, o), a = X.effAe(o.D, o.ae, o.curve || 0), key = [o.D, a.toFixed(3), o.fz.toFixed(4), o.rpm, o.stick].join(), q = { ms: r.ms, z: o.z, D: o.D, ae: a, fz: o.fz, rpm: o.rpm, kc: r.kc, kr: r.kr, pd: r.pd };
      r.lim = quick ? null : memo[key] ?? (memo[key] = X.limitByTime(q)); r.vib = quick || o.ap > r.lim * 0.85 ? Math.min(X.shake({ ...q, ap: o.ap, teeth: 260 }), 0.4) : 0; if (r.vib < X.SHAKY) r.vib = 0; res[o.id] = r;
    }
    const r = res[o.id]; r.state = verdict(r, o.ap); if (!stop && ['break', 'stall', 'trip', 'axis'].includes(r.state)) stop = { op: o, why: r.state };
  }
  return { res, stop, mid: v };
}

function sizeModel(set, job, an) {
  const op = Object.fromEntries(job.ops.map(o => [o.id, o])), { res } = an, mat = MATERIALS[set.mat], ftm = set.rpm * op.face.z / 60, stick = job.stick, D = set.D;
  // wall error as a function of the metal left for the finishing cut
  const grid = id => { const o = op[id]; return AE.map(ae => X.wallHarmonics(X.forces(o.D, o.z, o.ap, X.effAe(o.D, ae, o.curve || 0), o.fz))); };
  const G = { fboss: grid('fboss'), fprof: grid('fprof'), fthru: grid('fthru'), fbore: grid('fbore'), fpock: grid('fpock') }, rough = { fboss: 'step', fprof: 'prof', fthru: 'bore', fbore: 'bore', fpock: 'pock' };
  const stopped = an.stop ? job.ops.indexOf(an.stop.op) : 1e9, made = id => op[id] && job.ops.indexOf(op[id]) < stopped;
  const one = (rnd, fixed) => {
    const v = fixed || X.draw(rnd), U = rnd ? () => 2 * rnd() - 1 : () => 0, kc = v[mat.kc], ke = v[mat.ke], ms = X.modes(set, v, D, stick), gx = X.dynGains(ms.x, ftm), gy = X.dynGains(ms.y, ftm), gm = gx.map((g, i) => [(g[0] + gy[i][0]) / 2, (g[1] + gy[i][1]) / 2]), cz = X.compliance(set, v).Z;
    const at = (id, ae, g) => { const a = Math.max(AE[0], Math.min(AE.at(-1), ae)); let i = 1; while (i < AE.length - 1 && AE[i] < a) i++; const u = (a - AE[i - 1]) / (AE[i] - AE[i - 1]), e = j => X.wallErrFrom(G[id][j], g, kc, ke, v.kr); return (e(i - 1) * (1 - u) + e(i) * u) * Math.min(1, ae / AE[0]); };
    // metal left on a finished wall, per side. Negative means it cut too deep
    const left = (id, g) => {
      const r = res[rough[id]], er = X.wallErrFrom(r.H, g, kc, ke, v.kr), shakeR = r.vib * (rnd ? 0.4 + 0.6 * rnd() : 0.7); let ae = FINISH.allow + er - shakeR; if (ae <= 0) return ae;
      let e = at(id, ae, g); if (set.spring) e = at(id, Math.max(0, e), g);
      return e - res[id].vib * (rnd ? 0.4 + 0.6 * rnd() : 0.7);
    };
    const scale = (set.calibrated ? v.lead_cal : v.lead) / 300, bl = () => U() * v.backlash, rc = v.cutter_r, lift = id => { const r = res[id], F = v.ka * (kc * r.F.mean[0] + ke * r.F.mean[1]); return F * cz; };
    const outside = (id, g, n) => 2 * left(id, g) - 2 * rc + scale * n + bl(), inside = (id, g, n) => -2 * left(id, g) + 2 * rc + scale * n + bl();
    const warm = v.grow, sq = v.square / 100, f1 = lift('face');
    return {
      len: outside('fprof', gx, PART.L), wid: outside('fprof', gy, PART.W), boss: outside('fboss', gm, PART.bossD),
      bore: set.gauge ? AIM + U() * GAUGE + 0.4 * bl() : AIM + inside('fbore', gm, PART.boreD), thru: inside('fthru', gm, PART.thruD), pock: inside('fpock', gx, PART.pocketW),
      step: f1 - lift('step') + 0.3 * warm + scale * PART.bossH, bored: f1 - lift('bore') + 0.5 * warm + scale * PART.boreDepth,
      thk: -v.seat + lift('fback') + v.probe - 0.7 * warm + f1 + scale * PART.T,
      hole: scale * 2 * PART.holeX + bl(), cbore: Math.hypot(U() * 0.01 + 2 * sq * PART.holeY + bl() / 2, U() * 0.01 + bl() / 2),
    };
  };
  return { one, made, op, res };
}
const AIM = (() => { const b = DRAWING.find(d => d.id === 'bore'); return (b.lo + b.hi) / 2; })();      // the program aims for the middle of the H7 band
export const inspectAt = (set, job, an, v) => sizeModel(set, job, an).one(null, v);
export function inspect(set, job, an, runs = 500, seed = 7) {
  const { one, made, op, res } = sizeModel(set, job, an);
  const need = { len: 'fprof', wid: 'fprof', boss: 'fboss', bore: 'fbore', thru: 'fthru', pock: 'fpock', step: 'step', bored: 'bore', thk: 'fback', hole: 'drill', cbore: 'cb' }, tp = { bore: res.fbore.taper, thru: res.fthru.taper, boss: res.fboss.taper, len: res.fprof.taper, wid: res.fprof.taper, pock: res.fpock.taper };
  const mid = one(null), rnd = X.rng(seed), all = Array.from({ length: runs }, () => one(rnd));
  return DRAWING.map(d => {
    if (!made(need[d.id])) return { ...d, cut: false, missing: !op[need[d.id]] };
    const s = all.map(a => a[d.id]).sort((a, b) => a - b), q = p => s[Math.round(p * (runs - 1))], t = tp[d.id] || 0;
    const ok = e => e - t / 2 >= d.lo - 1e-9 && e + t / 2 <= d.hi + 1e-9, m = d.oneSided ? q(0.5) : mid[d.id], p = s.filter(ok).length / runs;
    return { ...d, cut: true, err: m, lo95: q(0.025), hi95: q(0.975), p, taper: t, grade: p >= 0.95 ? 'pass' : p >= 0.25 ? 'risk' : 'fail' };
  });
}
// Share of random machines (drawn from the assumed ranges) on which this operation chatters
export function chatterOdds(set, job, an, id, n = 24) {
  const o = job.ops.find(q => q.id === id), r = an.res[id], m = MATERIALS[set.mat], rnd = X.rng(3), a = X.effAe(o.D, o.ae, o.curve || 0); let c = 0;
  for (let i = 0; i < n; i++) { const v = X.draw(rnd); if (X.shake({ ms: X.modes(set, v, o.D, o.stick), z: o.z, D: o.D, ap: o.ap, ae: a, fz: o.fz, rpm: o.rpm, kc: v[m.kc], kr: v.kr, pd: v[m.pd], teeth: 220 }) > X.SHAKY) c++; }
  return c / n;
}
// Swing each uncertain input from its low to its high value, one at a time, and see how far a dimension moves
export function sensitivity(set, job, an, id) {
  const mat = MATERIALS[set.mat], skip = new Set([...Object.values(MATERIALS).filter(m => m !== mat).flatMap(m => [m.kc, m.ke, m.pd]), set.filled ? 'z_empty' : 'z_filled', set.calibrated ? 'lead' : 'lead_cal', 'p_small', 'p_big']);
  return Object.keys(INPUTS).filter(k => !skip.has(k)).map(k => { const e = [INPUTS[k].lo, INPUTS[k].hi].map(x => inspectAt(set, job, an, { ...X.draw(), [k]: x })[id]); return { k, name: INPUTS[k].name, move: k === 'backlash' ? 2 * INPUTS[k].hi : Math.abs(e[1] - e[0]) }; }).sort((a, b) => b.move - a.move);
}

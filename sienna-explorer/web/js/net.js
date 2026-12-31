// A circuit as a net of resistors: finds the voltage at every pin, the current in every wire, and which relays pull in. No drawing in here, so that tests can run it alone.
export const VOLT = { rest: 12.6, run: 14.2, weak: 11.9, pull: 7.5, drop: 3 };                    // battery at rest, regulated by the alternator, nearly empty; a relay pulls in and lets go about here
const R = { wire: .004, cable: .0008, track: .001, fuse: .004, contact: .004, ground: .002, feed: .002, coil: 90, battery: .012, charge: .14, weak: .06, alternator: .02, driver: .6, meter: 1e7 };

// Gauss with pivoting; A is symmetric and small
function gauss(A, y) {
  const n = y.length;
  for (let k = 0; k < n; k++) {
    let m = k;
    for (let i = k + 1; i < n; i++) if (Math.abs(A[i][k]) > Math.abs(A[m][k])) m = i;
    [A[k], A[m]] = [A[m], A[k]]; [y[k], y[m]] = [y[m], y[k]];
    for (let i = k + 1; i < n; i++) {
      const f = A[i][k] / A[k][k];
      if (f) { for (let j = k; j < n; j++) A[i][j] -= f * A[k][j]; y[i] -= f * y[k]; }
    }
  }
  for (let k = n - 1; k >= 0; k--) { for (let j = k + 1; j < n; j++) y[k] -= A[k][j] * y[j]; y[k] /= A[k][k]; }
  return y;
}

// Is a contact closed? c: what the controls say, V: the voltages so far, was: how it stood before (for switches with a gap)
export function closed(when, c, V, was) {
  for (const q of when ?? []) {
    const x = q.v !== undefined ? V[q.v] ?? 0 : c[q.k];
    if (q.min !== undefined && !(x >= q.min)) return false;
    if (q.any && !q.any.includes(+x)) return false;
    if (q.on !== undefined) {
      const yes = q.on > q.off ? x > q.on : x < q.on, no = q.on > q.off ? x < q.off : x > q.off;
      if (no || !yes && !(was ?? q.on < q.off)) return false;                                  // never asked before: take it as coming from cold
    }
  }
  return true;
}

// Solve circuit C with controls c. hits: {id of an element or wire: 'open' | 'weak'}. was: the last result, so that relays and switches remember how they stood.
// most: how many rounds the relays get to settle; a relay that lets go because it pulled in never does, and rattles.
export function solve(C, c, hits = {}, was = null, most = 40) {
  if (hits.crank === 'open') c = { ...c, igt: 0, ans: 0 };                                  // nobody sees the crankshaft turn: no coil is called
  const names = [...Object.keys(C.n), '+'], at = Object.fromEntries(names.map((k, i) => [k, i])), N = names.length;
  const S = { V: was?.V ?? {}, I: {}, on: { ...was?.on } }, bat = C.e.find(e => e.t === 'battery'), gen = C.e.find(e => e.t === 'alternator');
  let rest = 0;
  for (let turn = 0; turn < most; turn++) {
    const A = Array.from({ length: N }, () => new Float64Array(N)), y = new Float64Array(N), G = [];
    const link = (id, a, b, r) => { const g = 1 / r, i = at[a], j = b === null ? -1 : at[b]; A[i][i] += g; if (j >= 0) { A[j][j] += g; A[i][j] -= g; A[j][i] -= g; } G.push([id, a, b, g]); };
    const source = (id, a, v, r) => { A[at[a]][at[a]] += 1 / r; y[at[a]] += v / r; G.push([id, a, v, 1 / r, 1]); };
    for (let i = 0; i < N; i++) A[i][i] += 1 / R.meter;                                       // the meter itself lets a trace of current through: that is what an open wire reads like
    const ok = id => hits[id] !== 'open', next = {};
    const runs = gen ? ok(gen.id) && closed(gen.when, c, S.V, S.on[gen.id]) && (S.V[gen.ig] ?? 0) > 9 : c.key >= 2 && C.v !== 0 && !C.e.some(e => e.id === 'st');
    const weak = bat && hits[bat.id] === 'weak';
    if (bat) { source(bat.id, bat.a, weak ? VOLT.weak : VOLT.rest, weak ? R.weak : gen && S.on[gen.id] ? R.charge : R.battery); link('+bat', '+', bat.a, R.feed); }
    else source('+', '+', runs ? VOLT.run : VOLT.rest, R.battery);
    for (const w of C.w) if (ok(w.id)) link(w.id, w.a, w.b, w.c === '' ? R.track : w.c === 'CABLE' ? R.cable : R.wire);
    for (const e of C.e) {
      const on = closed(e.when, c, S.V, S.on[e.id]);
      if (e.t === 'feed') { next[e.id] = on; if (on && ok(e.id)) link(e.id, '+', e.a, R.feed); }
      else if (e.t === 'fuse') { next[e.id] = ok(e.id); if (ok(e.id)) link(e.id, e.a, e.b, R.fuse); }
      else if (e.t === 'switch') { next[e.id] = on && ok(e.id); if (next[e.id]) link(e.id, e.a, e.b, R.contact); }
      else if (e.t === 'driver') { next[e.id] = on && ok(e.id); if (next[e.id]) link(e.id, e.a, e.b ?? null, R.driver); }
      else if (e.t === 'ground') { if (ok(e.id)) link(e.id, e.a, null, R.ground); }
      else if (e.t === 'motor' || e.t === 'load' || e.t === 'lamp') { next[e.id] = on && ok(e.id); if (next[e.id]) link(e.id, e.a, e.b ?? null, e.ohm); }
      else if (e.t === 'relay') {
        link(e.id + '~', e.coil[0], e.coil[1], e.ohm ?? R.coil);
        const v = Math.abs((S.V[e.coil[0]] ?? 0) - (S.V[e.coil[1]] ?? 0)), pulled = S.on[e.id] ? v > (e.drop ?? VOLT.drop) : v > VOLT.pull;
        next[e.id] = pulled;
        if (pulled && e.no && ok(e.id)) link(e.id, e.no, e.com, R.contact);
        if (!pulled && e.nc) link(e.id, e.nc, e.com, R.contact);
      } else if (e.t === 'signal') { next[e.id] = on && ok(e.id); if (next[e.id]) source(e.id, e.a, e.volt, e.ohm); }
      else if (e.t === 'sense') next[e.id] = ok(e.id);
      else if (e.t === 'coilpack') {                                                         // a coil with its switch inside: 5 V on the call wire let the current through, and after the spark it pulls the answer line down
        link(e.id + 'i', e.igt, e.gnd, 1000);
        const fed = (S.V[e.b] ?? 0) - (S.V[e.gnd] ?? 0) > (S.on[e.id + '*'] ? 5 : 9);
        next[e.id] = ok(e.id) && (S.V[e.igt] ?? 0) - (S.V[e.gnd] ?? 0) > 2.5 && (fed || S.on[e.id]);
        if (next[e.id]) link(e.id, e.b, e.gnd, e.ohm);
        next[e.id + '*'] = ok(e.id) && c.ans === e.n && fed;
        if (next[e.id + '*']) link(e.id + 'f', e.igf, e.gnd, 12);
      } else if (e.t === 'alternator') {
        next[e.id] = runs;
        if (runs) source(e.id, e.b, VOLT.run, R.alternator);
        link('ig', e.ig, null, 120); link('s', e.s, null, 5000);
        if (runs) link('l', e.l, e.b, 400);                                                   // charging: the regulator lifts its end of the lamp to the same voltage
        else if ((S.V[e.ig] ?? 0) > 9 || hits[e.id] === 'open' && (S.V[e.ig] ?? 0) > 9) link('l', e.l, null, 2);
      }
    }
    const x = gauss(A, y), V = Object.fromEntries(names.map((k, i) => [k, Math.abs(x[i]) < 1e-4 ? 0 : x[i]]));
    const same = Object.keys(next).every(k => next[k] === S.on[k]) && names.every(k => Math.abs(V[k] - (S.V[k] ?? 99)) < 1e-3);
    S.V = V; S.on = next;
    S.I = {};
    for (const [id, a, b, g, src] of G) S.I[id] = src ? (b - V[a]) * g : (V[a] - (b === null ? 0 : V[b])) * g;
    rest = turn;
    S.settled = same;
    if (same) break;
  }
  S.turns = rest + 1;
  return S;
}

// The pins whose reading a fault changes by more than a volt, in the order of the net: what a meter would show with and without it
export function differs(C, c, hits, was) {
  const good = solve(C, c, {}, was), bad = solve(C, c, hits, was), seen = new Set(), L = [];
  for (const [k, [, , name]] of Object.entries(C.n)) {
    if (!name || Math.abs(good.V[k] - bad.V[k]) < 1) continue;
    const key = `${name}`;
    if (!seen.has(key)) { seen.add(key); L.push({ k, name, good: good.V[k], bad: bad.V[k] }); }
  }
  return { good, bad, L };
}

// Every way the controls can stand; a slider at a few places
export const states = C => C.ctl.reduce((L, x) => L.flatMap(c => (x.opts ? x.opts.map((_, i) => i) : x.toggle ? x.k === 'idle' ? [0] : [0, 1] : [30, 90, 96, 105]).map(v => ({ ...c, [x.k]: v }))), [{}]);
// A fault that changes no reading anywhere: the last part in the row is broken, and everything before it is in order
export const silent = (C, f) => !states(C).some(q => {
  const { bad, L } = differs(C, { ...q, ...f.look }, { [f.hit]: f.how }, null);
  return L.length || !bad.settled;
});

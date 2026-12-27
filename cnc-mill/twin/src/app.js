// Page wiring: controls in, readouts out.
import { FRAMES, PART, STOCK, DRAWING, MATERIALS, INPUTS, SPINDLES } from './params.js';
import * as X from './physics.js';
import { plan } from './job.js';
import { analyse, inspect, chatterOdds, sensitivity } from './predict.js';
import { Sim } from './sim.js';
import { makeScene } from './scene.js';

const $ = id => document.getElementById(id), still = matchMedia('(prefers-reduced-motion: reduce)').matches, um = v => Math.round(v * 1e3), sg = v => (v > 0 ? '+' : v < 0 ? '\u2212' : '') + Math.abs(v), clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const BASE = { frame: 'designed', spin: 'small', stiff: 1, filled: true, mat: 'alu', D: 6, rpm: 18000, fz: 0.04, ap: 5, ae: 0.6, calibrated: true, spring: false, gauge: false };
const PRESETS = [['Careful first job', {}], ['With the bore gauged', { gauge: true, spring: true }], ['Loop pick', { frame: 'thin', gauge: true, spring: true, fz: 0.03 }], ['Deep and wide', { ap: 7, ae: 1.6 }], ['Too greedy', { ap: 12, ae: 3, fz: 0.08 }], ['Flimsy frame', { stiff: 0.25 }], ['Mild steel', { mat: 'steel', ...MATERIALS.steel.defaults }], ['240 V spindle', { spin: 'big', D: 8, fz: 0.05, ap: 6, ae: 1 }]];
const SL = [
  { k: 'stiff', n: 'Machine stiffness', min: 0.15, max: 1.6, st: 0.05, f: v => `${Math.round(v * 100)}%`, h: 'Of what the design works out to' },
  { k: 'D', n: 'Cutter diameter', min: 4, max: 10, st: 1, f: v => `${v} mm`, h: '' },
  { k: 'ap', n: 'Depth of cut', min: 1, max: 15, st: 0.5, f: v => `${v} mm`, h: '' },
  { k: 'ae', n: 'Stepover', min: 0.2, max: 6, st: 0.1, f: v => `${v.toFixed(1)} mm`, h: '' },
  { k: 'fz', n: 'Feed per tooth', min: 0.01, max: 0.12, st: 0.005, f: v => `${v.toFixed(3)} mm`, h: '' },
  { k: 'rpm', n: 'Spindle speed', min: 5000, max: 24000, st: 500, f: v => `${v.toLocaleString('en-US')} rpm`, h: '' },
];
let set = { ...BASE }, job, an, ins, scene = null, playing = false, speed = 0, eng = 0; const sim = new Sim();

// ---- fixed parts of the page ----
$('gauges').innerHTML = [['p', 'Spindle power'], ['f', 'Cutting force'], ['d', 'Cutter tip moves'], ['c', 'Depth of cut']].map(([k, n]) => `<div class="g" id="g${k}"><div>${n}</div><b><span id="v${k}">0</span><small>${{ p: 'W', f: 'N', d: '\u00b5m', c: 'mm' }[k]}</small></b><u><i id="b${k}"></i></u><p id="n${k}"></p></div>`).join('');
$('presets').innerHTML = PRESETS.map(([n], i) => `<button class="c" data-i="${i}">${n}</button>`).join('');
$('frame').innerHTML = ['designed', 'thin', 'cheaper'].map(k => `<option value="${k}">${FRAMES[k].label}</option>`).join('');
$('sliders').innerHTML = SL.map(s => `<div class="f"><label for="s-${s.k}">${s.n}</label><output id="o-${s.k}" for="s-${s.k}"></output><input type="range" id="s-${s.k}" min="${s.min}" max="${s.max}" step="${s.st}">${s.h ? `<small>${s.h}</small>` : ''}</div>`).join('');
$('spins').innerHTML = Object.entries(SPINDLES).map(([k, s]) => `<button class="c" data-s="${k}">${s.label}</button>`).join('');
$('mats').innerHTML = Object.entries(MATERIALS).map(([k, m]) => `<button class="c" data-m="${k}">${m.label}</button>`).join('');
{ const fm = v => Math.abs(v) >= 100 ? Math.round(v) : +v.toPrecision(3), un = { 'N/um': 'N/\u00b5m', 'N/mm2': 'N/mm\u00b2', '10^5 N/m': '\u00d710\u2075 N/m' };
  $('inputs').innerHTML = Object.values(INPUTS).map(i => `<tr><td data-l="Input">${i.name}${i.unit ? `, ${un[i.unit] || i.unit}` : ''}</td><td data-l="Low">${fm(i.lo)}</td><td data-l="Used">${fm(i.mid)}</td><td data-l="High">${fm(i.hi)}</td><td data-l="Basis">${i.tag === 'S' ? 'Published' : 'Assumed'}</td><td data-l="Note">${i.note}</td></tr>`).join(''); }
drawing(); loopResult();

// What ../loop/run.mjs found the last time it ran. build.mjs puts it in the page.
function loopResult() {
  const L = JSON.parse($('loopdata').textContent), usd = v => '$' + Math.round(v).toLocaleString('en-US'), show = (g, v) => g.k === 'cost' ? usd(v) : `${['stiffness', 'circuit', 'sizes'].includes(g.k) ? (Math.floor(v * 10 + 1e-6) / 10).toFixed(1).replace(/\.0$/, '') : Math.round(v)}${g.unit === '%' ? '%' : ' ' + g.unit.replace('N/um', 'N/\u00b5m')}`, ok = g => g.max !== undefined ? g.now <= g.max : g.now >= g.min, miss = L.goals.filter(g => !ok(g)), cost = L.goals.find(g => g.k === 'cost');
  $('loopp').textContent = miss.length ? `${L.goals.length - miss.length} of ${L.goals.length} goals pass. Still missed: ${miss.map(g => g.name.toLowerCase()).join(', ')}.` : `All ${L.goals.length} goals pass.`;
  $('goals').innerHTML = '<thead><tr><th>Goal</th><th>Drawn</th><th>Loop</th></tr></thead><tbody>' + L.goals.map(g => `<tr><td>${g.name}<br><small>${g.max !== undefined ? 'At most' : 'At least'} ${show(g, g.max ?? g.min)}</small></td><td>${show(g, g.was)}</td><td class="${ok(g) ? '' : 'no'}">${show(g, g.now)}</td></tr>`).join('') + '</tbody>';
  const top = cost.was * 1.04; $('rounds').style.setProperty('--goal', cost.max / top * 100 + '%');
  $('rounds').innerHTML = [{ name: 'As drawn', cost: cost.was }, ...L.steps].map(s => `<div class="h"><span>${s.name}</span><b>${usd(s.cost)}</b><i><u style="width:${s.cost / top * 100}%"></u></i>${s.catch ? `<small>${s.catch}.</small>` : ''}</div>`).join('');
  $('loopk').textContent = `The line marks the ${usd(cost.max)} goal. Cost could land anywhere from ${usd(L.range[0])} to ${usd(L.range[2])}, since most prices are estimates or undated listings. The 3D view and the 3D mill still show the design as drawn.`;
}

function drawing() {
  const P = PART, k = 3, ox = 238, oy = 176, L = P.L * k / 2, W = P.W * k / 2, c = (x, y, d, s = '') => `<circle cx="${ox + x * k}" cy="${oy - y * k}" r="${d * k / 2}" ${s}/>`, li = (x1, y1, x2, y2) => `<path d="M${x1} ${y1}L${x2} ${y2}"/>`, hz = (x1, x2, y, t) => `<g class="q">${li(x1, y - 9, x1, y + 5)}${li(x2, y - 9, x2, y + 5)}${li(x1, y, x2, y)}</g><text x="${(x1 + x2) / 2}" y="${y - 5}" text-anchor="middle">${t}</text>`, vt = (y1, y2, x, t) => `<g class="q">${li(x - 5, y1, x + 9, y1)}${li(x - 5, y2, x + 9, y2)}${li(x, y1, x, y2)}</g><text x="${x - 6}" y="${(y1 + y2) / 2 + 4}" text-anchor="end">${t}</text>`;
  const lead = (x, y, x2, y2, t) => `<path class="q" d="M${x} ${y}L${x2} ${y2}h${x2 > x ? 10 : -10}"/><text x="${x2 + (x2 > x ? 14 : -14)}" y="${y2 + 4}" text-anchor="${x2 > x ? 'start' : 'end'}">${t}</text>`;
  const sy = 366, T = P.T * k, B = P.bossH * k, r = d => d * k / 2, body = `M${ox - L} ${sy + B}H${ox - r(P.bossD)}V${sy}H${ox - r(P.boreD)}V${sy + P.boreDepth * k}H${ox - r(P.thruD)}V${sy + T}H${ox - L}Z`, mir = `M${ox + L} ${sy + B}H${ox + r(P.bossD)}V${sy}H${ox + r(P.boreD)}V${sy + P.boreDepth * k}H${ox + r(P.thruD)}V${sy + T}H${ox + L}Z`;
  const hole = s => [-1, 1].map(q => c(q * P.holeX, s * P.holeY, P.holeD) + c(q * P.holeX, s * P.holeY, P.cboreD, 'stroke-dasharray="4 3"')).join('');
  $('draw').innerHTML = `<svg viewBox="0 0 560 470" role="img" aria-label="Top view and section of the bearing housing with sizes"><style>.o{fill:none;stroke:var(--ink);stroke-width:1.8}.q{fill:none;stroke:var(--teal);stroke-width:1}.s{fill:color-mix(in srgb,var(--teal) 26%,transparent);stroke:var(--ink);stroke-width:1.8}</style>
  <g class="o"><rect x="${ox - L}" y="${oy - W}" width="${2 * L}" height="${2 * W}" rx="${P.corner * k}"/>${c(0, 0, P.bossD)}${c(0, 0, P.boreD)}${c(0, 0, P.thruD)}${[-1, 1].map(s => `<rect x="${ox + (s * P.pocketX - P.pocketW / 2) * k}" y="${oy - P.pocketL * k / 2}" width="${P.pocketW * k}" height="${P.pocketL * k}" rx="${P.pocketW * k / 2}"/>`).join('')}${hole(1)}${hole(-1)}</g>
  ${hz(ox - L, ox + L, oy - W - 22, '120 \u00b10.05')}${vt(oy - W, oy + W, ox - L - 12, '80')}${lead(ox + r(P.bossD) * 0.7, oy - r(P.bossD) * 0.7, ox + L + 14, 74, '\u00d852 boss')}${lead(ox + r(P.boreD) * 0.96, oy - r(P.boreD) * 0.3, ox + L + 14, 128, '\u00d835 H7')}${lead(ox + r(P.thruD) * 0.9, oy + r(P.thruD) * 0.42, ox + L + 14, 196, '\u00d825 through')}${lead(ox + (P.pocketX + P.pocketW / 2) * k, oy + 30, ox + L + 14, 226, '14 wide pocket')}${lead(ox + (P.holeX + 3) * k, oy + (P.holeY + 1) * k, ox + L + 14, 280, '4 \u00d7 \u00d86.6')}
  <path class="s" d="${body}"/><path class="s" d="${mir}"/>${lead(ox + L, sy + T * 0.6, ox + L + 14, sy + 18, `${P.T} thick`)}${lead(ox + r(P.bossD), sy + B * 0.5, ox + L + 14, sy - 8, `${P.bossH} boss height`)}${lead(ox + r(P.boreD) - 1, sy + P.boreDepth * k, ox + L + 14, sy + 44, `${P.boreDepth} bore depth`)}<text x="${ox}" y="${sy + T + 26}" text-anchor="middle">Section through the middle</text></svg>`;
}

// ---- recompute everything the settings affect ----
function clampSet() { set.D = Math.min(set.D, SPINDLES[set.spin].maxD); set.ae = Math.min(set.ae, +(set.D * 0.6).toFixed(1)); }
function refresh(keep = true) {
  clampSet(); job = plan(set); an = analyse(set, job); ins = inspect(set, job, an); sim.load(job, an, set, keep); lastShown = null; scene?.clearChips(); scene?.metal(MATERIALS[set.mat].color); scene?.nut(SPINDLES[set.spin].nut); controls(); report(); bar(); if (!keep) scene?.snap();
}
function controls() {
  for (const s of SL) { const e = $('s-' + s.k); if (s.k === 'ae') e.max = +(set.D * 0.6).toFixed(1); if (s.k === 'D') e.max = SPINDLES[set.spin].maxD; e.value = set[s.k]; $('o-' + s.k).textContent = s.f(set[s.k]); e.setAttribute('aria-valuetext', s.f(set[s.k])); }
  $('frame').value = set.frame; for (const k of ['filled', 'calibrated', 'spring', 'gauge']) $(k).checked = set[k]; for (const b of $('mats').children) b.setAttribute('aria-pressed', b.dataset.m === set.mat);
  for (const b of $('spins').children) b.setAttribute('aria-pressed', b.dataset.s === set.spin);
  for (const b of $('presets').children) { const q = { ...BASE, ...PRESETS[b.dataset.i][1] }; b.setAttribute('aria-pressed', Object.keys(q).every(k => q[k] === set[k])); }
}
const WHY = { trip: r => `The cut draws ${Math.round(r.P)} W at the shaft and the drive can hold about ${Math.round(r.Pav)}.`, stall: r => `The cut needs ${r.T.toFixed(2)} N\u00b7m and the spindle has ${r.Tav.toFixed(2)} at this speed.`, axis: r => `The cut pushes back with ${Math.round(r.feedForce)} N and the feed motor can hold ${Math.round(r.thrust)}.`, break: r => `The cutter bends to ${Math.round(r.bend)} MPa, past the 1,500 we allow for carbide.` };
const STOPNAME = { trip: 'Spindle drive trips', stall: 'Spindle stalls', axis: 'Axis stalls', break: 'Cutter snaps' };
function report() {
  const made = ins.filter(d => d.cut), good = made.filter(d => d.grade === 'pass').length, weak = made.filter(d => d.grade !== 'pass'), chat = job.ops.filter(o => an.res[o.id]?.vib > 0), v = $('verdict'); v.className = '';
  let why = '';
  if (an.stop) { v.className = 'bad'; v.textContent = `${STOPNAME[an.stop.why]} during \u201c${an.stop.op.name.toLowerCase()}\u201d. No finished part.`; why = WHY[an.stop.why](an.res[an.stop.op.id]) + ' Take less depth, stepover or feed.'; }
  else { v.textContent = good === ins.length ? `All ${good} sizes should pass.` : `${good} of ${ins.length} sizes should pass.`; if (good < ins.length - 3) v.className = 'bad'; why = weak.filter(d => d.cut).slice(0, 3).map(d => `${d.name}: ${Math.round(d.p * 100)} in 100 chance of passing.`).join(' '); }
  if (chat.length) { why += ` Chatter is predicted in ${chat.length === 1 ? `\u201c${chat[0].name.toLowerCase()}\u201d` : `${chat.length} steps, first in \u201c${chat[0].name.toLowerCase()}\u201d`}. Expect noise, a ribbed surface and short cutter life.`; if (!an.stop) v.className = weak.length > 2 ? 'bad' : ''; }
  $('why').textContent = why.trim(); $('why').insertAdjacentHTML('beforeend', '<span id="oddt"></span>');
  $('sheet').innerHTML = ins.map(d => { const mid = (d.lo + d.hi) / 2, half = (d.hi - d.lo) / 2, sc = half * (d.oneSided ? 1.5 : 2), pos = x => Math.max(1, Math.min(99, 50 + (x - mid) / sc * 50)), lim = d.oneSided ? `within ${d.hi.toFixed(2)}` : d.lo === -d.hi ? `${d.nom} \u00b1${d.hi.toFixed(2)}` : `${d.nom} +${d.hi.toFixed(3)} / ${d.lo ? d.lo : '\u22120'}`;
    if (!d.cut) return `<div class="r fail"><div><b>${d.name}</b><span>${lim}</span></div><div class="t"><i class="z" style="left:${pos(d.lo)}%;right:${100 - pos(d.hi)}%"></i></div><em>${d.missing ? 'Skipped' : 'Not cut'}${d.missing ? '<small>cutter too big</small>' : ''}</em></div>`;
    return `<div class="r ${d.grade}"><div><b>${d.name}</b><span>${lim}; predicted ${(d.nom + d.err).toFixed(3)}</span></div><div class="t" title="95% range ${sg(um(d.lo95))} to ${sg(um(d.hi95))} \u00b5m"><i class="z" style="left:${pos(d.lo)}%;right:${100 - pos(d.hi)}%"></i><i class="l" style="left:${pos(d.lo95)}%;right:${100 - pos(d.hi95)}%"></i><i class="d" style="left:${pos(d.err)}%"></i></div><em>${{ pass: 'Pass', risk: 'May fail', fail: 'Likely fail' }[d.grade]}<small>${d.p > 0.99 ? 'over 99%' : d.p < 0.01 ? 'under 1%' : Math.round(d.p * 100) + '%'}</small></em></div>`; }).join('');
  const cutT = job.ops.reduce((s, o) => s + (o.segs ? o.t1 - o.t0 : 0), 0), handT = job.total - cutT, by = [...job.ops].sort((a, b) => (b.t1 - b.t0) - (a.t1 - a.t0)), mx = by[0].t1 - by[0].t0;
  $('time').innerHTML = `<div><b>${Math.round(job.total / 60)} min</b>whole job</div><div><b>${Math.round(cutT / 60)} min</b>cutting</div><div><b>${Math.round(handT / 60)} min</b>spindle idle, hands busy</div>`;
  $('steps').innerHTML = by.slice(0, 7).map(o => `<div class="h"><span>${o.name}</span><b>${((o.t1 - o.t0) / 60).toFixed(1)} min</b><i><u style="width:${(o.t1 - o.t0) / mx * 100}%"></u></i></div>`).join('') + '<p class="key">Hand times are assumed for a careful hobbyist. This spindle has no tool changer, so every cutter is swapped by hand.</p>';
  const c = X.compliance(set, X.draw()), rn = X.rng(11), sy = Array.from({ length: 240 }, () => 1 / X.compliance(set, X.draw(rn)).Y / 1e3).sort((a, b) => a - b); $('stiffp').textContent = `Pushed at the cutter, the machine should give 1 \u00b5m for every ${(1 / c.X / 1e3).toFixed(0)} N sideways, ${(1 / c.Y / 1e3).toFixed(0)} N front to back (${sy[12].toFixed(0)} to ${sy[227].toFixed(0)} across the guesses) and ${(1 / c.Z / 1e3).toFixed(0)} N up. The ${set.D} mm cutter, sticking out ${job.stick.toFixed(0)} mm to reach the bottom of the bore, gives 1 \u00b5m for every ${(X.toolK(set.D, job.stick) / 1e3).toFixed(1)} N${X.toolK(set.D, job.stick) * c.Y < 0.8 ? ', so it bends more than the whole machine' : ''}.`;
  const P = Object.entries(c.parts.Y).sort((a, b) => b[1] - a[1]); $('stiff').innerHTML = P.map(([n, x]) => `<div class="h"><span>${n}</span><b>${Math.round(x / c.Y * 100)}%</b><i><u style="width:${x / P[0][1] * 100}%"></u></i></div>`).join('') + '<p class="key">Share of the front-to-back give. Same sums as the sizing sheet, with levers taken from the 3D design.</p>';
  if (!an.stop) { const s = sensitivity(set, job, an, 'bore').slice(0, 6); $('sens').innerHTML = s.map(q => `<div class="h"><span>${q.name}</span><b>${um(q.move)} \u00b5m</b><i><u style="width:${q.move / s[0].move * 100}%"></u></i></div>`).join('') + '<p class="key">The whole H7 band is 25 \u00b5m wide.</p>'; } else $('sens').innerHTML = '<p>No bore to measure. The job stops before it is finished.</p>';
  clearTimeout(report.h); const now = job; report.h = setTimeout(() => { if (now !== job || an.stop) return; const p = chatterOdds(set, job, an, 'step'); const e = $('oddt'); if (e && !chat.length) e.textContent = p < 0.03 ? '' : ` Roughing chatters on about ${Math.round(p * 100)} of 100 machines built to these assumptions.`; }, 250);
}
const PH = ['Material', 'Load vise', 'Probe', 'Op 10', 'Flip part', 'Op 20', 'Inspect'];
function bar() {
  $('bar').innerHTML = PH.map((n, i) => { const o = job.ops.filter(q => q.phase === n), d = o.at(-1).t1 - o[0].t0; return `<button data-i="${i}" style="flex:${Math.max(0.075, d / job.total)} 1 0" title="Go to ${n}" aria-label="Go to ${n}"><i></i><span>${n}</span></button>`; }).join('');
}

// ---- per-frame readouts ----
let lastShown = null, hudT = 0;
function hud(s, force) {
  const { o, p } = s, stop = an.stop && sim.t >= sim.end - 1e-6; $('step').textContent = stop ? `${STOPNAME[an.stop.why]}. ${WHY[an.stop.why](an.res[o.id])}` : `${o.phase}: ${o.name}`; $('clock').textContent = `${clock(sim.t)} of ${clock(job.total)}`;
  $('dx').textContent = p.x.toFixed(2); $('dy').textContent = p.y.toFixed(2); $('dz').textContent = (p.pzTool ?? p.tip - 420).toFixed(2);
  [...$('bar').children].forEach((b, i) => { const q = job.ops.filter(z => z.phase === PH[i]), a = q[0].t0, e = q.at(-1).t1, u = Math.max(0, Math.min(1, (sim.t - a) / (e - a))); b.firstChild.style.width = u * 100 + '%'; b.classList.toggle('bad', !!(stop && u > 0 && u < 1)); });
  const r = an.res[o.id], e = r ? (stop ? 1 : Math.min(1, eng)) : 0, set1 = (k, v, frac, hot, note) => { $('v' + k).textContent = v; $('b' + k).style.width = Math.min(100, frac * 100) + '%'; $('g' + k).classList.toggle('hot', !!hot); $('n' + k).textContent = note; };
  set1('p', Math.round((r?.P || 0) * e), (r?.P || 0) * e / (r?.Pav || 1), r && (r.T > r.Tav || r.P > r.Pav), r ? `Of about ${Math.round(r.Pav).toLocaleString('en-US')} W. Twist ${r.T.toFixed(2)} of ${r.Tav.toFixed(2)} N\u00b7m` : 'Spindle stopped');
  set1('f', Math.round((r?.Fpk || 0) * e), (r?.Fpk || 0) * e / 500, r && r.feedForce > r.thrust, r ? 'Peak on each tooth' : 'Nothing cutting');
  set1('d', Math.round((r?.dpk || 0) * e * 1e3 + (r?.vib || 0) * e * 1e3), ((r?.dpk || 0) + (r?.vib || 0)) * e / 0.1, r?.vib > 0, r?.vib > 0 ? 'Chatter: growing on its own' : r ? 'Machine and cutter bending' : 'No load');
  if (r && r.lim) set1('c', o.ap.toFixed(1), o.ap / r.lim, r.vib > 0, `Chatter starts near ${r.lim > 40 ? '40+' : r.lim.toFixed(1)} mm`); else set1('c', '0.0', 0, false, o.kind === 'drill' ? 'Drilling' : 'No cut');
  const show = o.act === 'inspect' && !an.stop; if ($('card').hidden === show) { $('card').hidden = !show; $('dro').hidden = show; if (show) { const f = ins.filter(d => d.grade !== 'pass').length; $('card').innerHTML = `<h3>${f ? `${f} of ${ins.length} sizes may be out` : 'Every size should be in'}</h3><table><tr><th>Predicted</th><th class="n">Drawing</th><th>Size</th><th>95% range, \u00b5m</th></tr>${ins.map(d => `<tr class="${d.grade || 'fail'}"><td>${d.name.replace(', long side', '').replace(' off hole centre', ' offset').replace(', H7 fit', '')}</td><td class="n">${d.oneSided ? 'max ' + d.hi : d.nom}</td><td>${d.cut ? (d.nom + d.err).toFixed(3) : '-'}</td><td>${d.cut ? `${sg(um(d.lo95))} to ${sg(um(d.hi95))}` : '-'}</td></tr>`).join('')}</table>`; } }
}
let prev = performance.now(), vis = true;
function loop(now) {
  requestAnimationFrame(loop); const dt = Math.min(0.05, (now - prev) / 1e3); prev = now; if (!vis || !job) return;
  let v = 0, d = 0; if (playing) { d = speed ? dt * speed : sim.pace(sim.op(), dt); const t0 = sim.t; v = sim.advance(d); d = sim.t - t0; if (sim.t >= sim.end - 1e-6) { playing = false; keys(); hud(sim.pose()); } }
  const s = sim.pose(), r = an.res[s.o.id]; if (playing && d > 0) { const e = r && r.mrr ? Math.min(1, v / 1e3 / (d / 60) / r.mrr) : 0; eng += (e - eng) * (1 - Math.exp(-dt * 7)); }
  if (scene) { s.p.chips = playing && v > 0 ? Math.min(7, 0.4 + v * 0.05) : 0; s.p.cutting = playing && v > 0; if (!playing) s.p.spin = 0; s.p.mist = s.p.mist && playing; s.p.shake = playing && r?.vib > 0 ? 0.35 : 0; draw3d(dt, s); }
  hudT += dt; if (hudT > 0.09) { hudT = 0; hud(s); }
}
function draw3d(dt, s) { scene.setTool(...s.p.tool); if (lastShown !== sim.live || sim.live.dirty[2] >= sim.live.dirty[0]) { scene.showStock(sim.live); lastShown = sim.live; } scene.pose(s.p); scene.frame(dt, s.p); }
function keys() { $('play').textContent = playing ? 'Pause' : sim.t >= sim.end - 1e-6 ? 'Run again' : 'Play'; }

// ---- controls ----
let deb; const later = () => { clearTimeout(deb); deb = setTimeout(() => { refresh(true); keep(); }, 170); };
for (const s of SL) $('s-' + s.k).addEventListener('input', e => { set[s.k] = +e.target.value; $('o-' + s.k).textContent = s.f(set[s.k]); if (s.k === 'D') { clampSet(); $('s-ae').max = +(set.D * 0.6).toFixed(1); $('o-ae').textContent = SL[3].f(set.ae); } later(); });
for (const k of ['filled', 'calibrated', 'spring', 'gauge']) $(k).addEventListener('change', e => { set[k] = e.target.checked; later(); });
$('frame').addEventListener('change', e => { set.frame = e.target.value; later(); });
$('mats').addEventListener('click', e => { const m = e.target.dataset.m; if (!m || m === set.mat) return; Object.assign(set, { mat: m }, MATERIALS[m].defaults); refresh(true); keep(); });
$('spins').addEventListener('click', e => { const s = e.target.dataset.s; if (!s || s === set.spin) return; set.spin = s; refresh(true); keep(); keys(); });
$('presets').addEventListener('click', e => { const i = e.target.dataset.i; if (i === undefined) return; set = { ...BASE, ...PRESETS[i][1] }; refresh(true); if (an.stop) sim.seek(Math.max(0, sim.end - 5)); keep(); keys(); });
$('play').addEventListener('click', () => { if (sim.t >= sim.end - 1e-6) { sim.seek(0); lastShown = null; scene?.clearChips(); } playing = !playing; keys(); keep(); });
$('again').addEventListener('click', () => { sim.seek(0); lastShown = null; scene?.clearChips(); scene?.snap(); playing = true; keys(); });
$('speed').addEventListener('change', e => { speed = +e.target.value; keep(); });
$('bar').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const q = job.ops.filter(o => o.phase === PH[b.dataset.i]), a = q[0].t0, z = q.at(-1).t1, box = b.getBoundingClientRect(), u = e.detail ? (e.clientX - box.left) / box.width : 0; sim.seek(a + (z - a) * Math.max(0.002, Math.min(0.98, u))); lastShown = null; scene?.clearChips(); keys(); hud(sim.pose()); });
const view = w => { scene?.whole(w); $('fol').setAttribute('aria-pressed', !w); $('all').setAttribute('aria-pressed', w); }; $('fol').addEventListener('click', () => view(false)); $('all').addEventListener('click', () => view(true)); $('zin').addEventListener('click', () => scene?.zoom(0.78)); $('zout').addEventListener('click', () => scene?.zoom(1.28));
const keep = () => window.claude?.hot?.snapshot?.(() => ({ set, t: sim.t, speed, playing }));

async function start(d) {
  if (d?.set) { for (const k in BASE) if (typeof d.set[k] === typeof BASE[k] && (k !== 'frame' || FRAMES[d.set[k]]) && (k !== 'mat' || MATERIALS[d.set[k]]) && (k !== 'spin' || SPINDLES[d.set[k]])) set[k] = d.set[k]; speed = d.speed || 0; $('speed').value = speed; }
  refresh(false); const st = job.ops.find(o => o.id === 'step'); sim.seek(Math.min(sim.end, d?.t ?? st.t0 + (st.t1 - st.t0) * 0.62)); playing = d ? !!d.playing : !still; keys(); hud(sim.pose()); requestAnimationFrame(loop);
  try {
    const [T, { OrbitControls }] = await Promise.all([import('three'), import('three/addons/controls/OrbitControls.js')]);
    scene = makeScene(T, OrbitControls, $('view'), still); scene.onFree = () => { for (const b of ['fol', 'all']) $(b).setAttribute('aria-pressed', 'false'); }; scene.metal(MATERIALS[set.mat].color); scene.nut(SPINDLES[set.spin].nut); const fit = () => { const b = $('stage').getBoundingClientRect(); scene.size(b.width, b.height, $('foot').offsetHeight); }; new ResizeObserver(fit).observe($('stage')); fit(); $('note').hidden = true; window.__twin = { sim, scene, get set() { return set; }, get job() { return job; }, get an() { return an; }, pause: () => { playing = false; keys(); } };
  } catch (e) { $('note').textContent = 'The 3D view could not load here. Every number below still works.'; console.error(e); }
  new IntersectionObserver(q => { vis = q[0].isIntersecting; }, { rootMargin: '60px' }).observe($('stage')); keep();
}
window.claude?.hot?.ready ? window.claude.hot.ready(start) : start(window.claude?.hot?.data);

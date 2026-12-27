// node cnc-mill/loop/run.mjs   Checks the design, changes one thing, keeps it only if it helps, and repeats until every
// goal passes, nothing helps any more, or the round limit is hit. Writes result.json and RESULT.md.
import { writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { check, START, GOALS, MEASURED } from './graph.mjs';
import { MOVES } from './moves.mjs';

const G = GOALS.goals, fmt = (id, v) => id === 'cost' ? '$' + Math.round(v).toLocaleString('en-US') : `${['stiffness', 'circuit', 'sizes'].includes(id) && v % 1 ? (id === 'sizes' ? Math.floor(v * 10) / 10 : v).toFixed(1) : Math.round(v)} ${G[id].unit.replace('N/um', 'N/\u00b5m')}`.replace(' %', '%');
const breaks = (a, b) => Object.keys(a.gates).filter(k => a.gates[k].pass && !b.gates[k].pass), applies = (d, m) => Object.entries(m.set).some(([k, v]) => d[k] !== v), values = c => Object.fromEntries(Object.entries(c.gates).map(([k, g]) => [k, +g.value.toFixed(2)]));

// Better = more goals passed, then a smaller total miss. A gain too small to be worth its catch does not count.
const fails = c => Object.values(c.gates).filter(g => !g.pass).length, better = (a, b) => fails(a) < fails(b) || (fails(a) === fails(b) && a.miss < b.miss - GOALS.stop.minGain), order = (a, b) => fails(a.c) - fails(b.c) || a.c.miss - b.c.miss;

// One run from the drawn design. "force" is a first move to try before anything else, so an early choice can't trap the loop.
export function loop(start = START, force = null) {
  let d = { ...start }, now = check(d), used = [], rounds = [], end = null; const first = now;
  for (let n = 1; !end; n++) {
    if (now.miss === 0) { end = 'every goal passes'; break; }
    if (n > GOALS.stop.maxRounds) { end = 'round limit'; break; }
    const failing = Object.entries(now.gates).filter(([, g]) => !g.pass).sort((a, b) => b[1].miss - a[1].miss), free = MOVES.filter(m => applies(d, m)), turned = [];
    const tryOut = ms => { const t = Object.assign({ ...d }, ...ms.map(m => m.set)), c = check(t), b = breaks(now, c); if (b.length) turned.push({ move: ms.map(m => m.id).join(' + '), breaks: b }); return { ms, t, c, ok: !b.length && better(c, now) }; };
    const tried = free.map(m => tryOut([m])); let best = n === 1 && force ? tried.find(x => x.ms[0] === force && !breaks(now, x.c).length) : tried.filter(x => x.ok).sort(order)[0];
    if (!best) { end = 'no change helps any more'; rounds.push({ n, worst: failing[0][0], kept: null, turned: turned }); break; }
    const was = values(now); d = best.t; now = best.c; used.push(...best.ms); rounds.push({ n, worst: failing[0][0], kept: best.ms.map(m => m.id), was, now: values(now), turned: turned });
  }
  // Give back any change that turned out not to be needed
  const gaveBack = []; for (const m of [...used]) { const rest = used.filter(x => x !== m), t = Object.assign({ ...start }, ...rest.map(x => x.set)), c = check(t); if (!breaks(now, c).length && fails(c) <= fails(now) && c.miss <= now.miss + 1e-4) { used = rest; d = t; now = c; gaveBack.push(m.id); } }
  return { end, start: first, design: d, final: now, used, gaveBack, rounds };
}

// The whole search: run once freely, then once from each move that run left out, and keep the best finish.
// The restarts share the processor cores.
export async function search(start = START) {
  const free = loop(start), ids = MOVES.filter(m => !free.used.includes(m)).map(m => m.id), n = Math.max(1, Math.min(4, availableParallelism(), ids.length));
  const parts = await Promise.all(Array.from({ length: n }, (_, k) => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { start, ids: ids.filter((_, i) => i % n === k) } }); w.once('message', ok); w.once('error', no); })));
  const all = [free, ...parts.flat().map(r => ({ ...r, used: r.used.map(id => MOVES.find(m => m.id === id)) }))];
  return { ...all.sort((a, b) => order({ c: a.final }, { c: b.final }))[0], runs: all.length };
}
if (!isMainThread) parentPort.postMessage(workerData.ids.map(id => { const r = loop(workerData.start, MOVES.find(m => m.id === id)); return { ...r, used: r.used.map(m => m.id) }; }));

if (isMainThread && process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop())) {
  const r = await search(), f = r.final, c = f.detail.cost, pass = Object.values(f.gates).every(g => g.pass), row = k => `| ${G[k].name} | ${G[k].max !== undefined ? 'at most' : 'at least'} ${fmt(k, G[k].max ?? G[k].min)} | ${fmt(k, r.start.gates[k].value)} | ${fmt(k, f.gates[k].value)} | ${f.gates[k].pass ? 'passes' : '**misses**'} |`;
  const need = f.gates.cost.pass ? '' : `\nThe cost is still ${fmt('cost', c.likely - G.cost.max)} over. No other change on the list saves enough without failing another goal, so the rest needs a decision, not more searching.\n\nBiggest costs left: ${[...c.lines].sort((a, b) => b.v[1] - a.v[1]).slice(0, 5).map(l => `${l.item.split(',')[0].split(':')[0].toLowerCase()} $${Math.round(l.v[1])}`).join('; ')}.\n`;
  const ids = r.used.map(m => m.id), all = Object.values(MEASURED).length;
  writeFileSync(new URL('./RESULT.md', import.meta.url), `# Design loop result

Written by \`node cnc-mill/loop/run.mjs\`. It stopped because ${r.end}, after ${r.rounds.length} rounds. This is the best of ${r.runs} runs, each from a different first move.
${all ? `${all} real measurement(s) used.` : 'No real measurements yet, so every figure is a prediction.'}

| Goal | Target | As drawn | After the loop | |
|---|---|---|---|---|
${Object.keys(G).map(row).join('\n')}
${need}
Cost range after the loop: ${fmt('cost', c.low)} to ${fmt('cost', c.high)}. Weakest direction ${f.detail.stiffness.lo.toFixed(1)} to ${f.detail.stiffness.hi.toFixed(1)} N/\u00b5m on 9 machines in 10.

## Changes it kept

${r.used.map(m => `- **${m.name}.** Catch: ${m.catch[0].toLowerCase() + m.catch.slice(1)}.`).join('\n')}

## Changes it turned down

${MOVES.filter(m => !ids.includes(m.id)).map(m => { const t = r.rounds.flatMap(x => x.turned).find(x => x.move === m.id); return `- ${m.name}: ${t ? `would fail ${t.breaks.map(b => G[b].name.toLowerCase()).join(' and ')}` : r.gaveBack.includes(m.id) ? 'tried, then given back as not needed' : 'gain too small, or none'}.`; }).join('\n')}

## Never traded

${GOALS.locked.map(x => `- ${x}`).join('\n')}

## Waiting for the owner, and not in the cost

${GOALS.ownerDecides.map(x => `- ${x}`).join('\n')}
`);
  writeFileSync(new URL('./result.json', import.meta.url), JSON.stringify({ end: r.end, design: r.design, used: ids, gaveBack: r.gaveBack, frame: f.detail.geometry.frame, start: values(r.start), final: values(f), costRange: [c.low, c.likely, c.high].map(Math.round), startCost: Math.round(r.start.detail.cost.likely), tubeKg: [r.start, f].map(x => Math.round(x.detail.geometry.tubeKg)), rounds: r.rounds }, null, 1));
  for (const x of r.rounds) console.log(`round ${x.n}: worst is ${x.worst}. ${x.kept ? `Kept: ${x.kept.join(', ')}. Cost ${fmt('cost', x.now.cost)}` : 'Nothing more helps'}`);
  console.log(`\nStopped: ${r.end}. Given back: ${r.gaveBack.join(', ') || 'nothing'}.`); for (const k in G) console.log(`${f.gates[k].pass ? 'pass' : 'MISS'}  ${G[k].name}: ${fmt(k, r.start.gates[k].value)} -> ${fmt(k, f.gates[k].value)}`);
  process.exitCode = pass ? 0 : 2;
}

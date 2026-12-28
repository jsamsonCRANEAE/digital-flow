// node cnc-mill/loop/test.mjs   Checks that the loop plays fair.
import { check, cost, START, GOALS, BOM } from './graph.mjs';
import { MOVES } from './moves.mjs';
import { loop } from './run.mjs';
import { plan } from '../twin/src/job.js';
import { analyse, inspect } from '../twin/src/predict.js';
import { INPUTS } from '../twin/src/params.js';

let bad = 0;
const ok = (n, c, d = '') => { console.log((c ? 'ok    ' : 'FAIL  ') + n + (d ? '   ' + d : '')); if (!c) bad++; };
const line = (d, id) => cost(d).lines.find(l => l.id === id).v[1];

const likely = 1.1 * BOM.reduce((s, b) => s + +b.likely, 0);
ok('the drawn design costs what the parts list adds up to', Math.abs(cost(START).likely - likely) < 0.01, '$' + likely.toFixed(0));
const all = Object.assign({}, START, ...MOVES.map(m => m.set));
ok('no move makes the guard glass, safety parts or Z brake cheaper', ['glass', 'safety', 'zmotor', 'cabinet', 'doorlock', 'locktimer', 'roof'].every(id => MOVES.every(m => line({ ...START, ...m.set }, id) === line(START, id)) && line(all, id) === line(START, id)));
ok('no move cuts travel below the locked size', all.travelX >= 350 && all.travelY >= 200);
ok('every move changes the design and says what it costs you', MOVES.every(m => m.catch && Object.entries(m.set).some(([k, v]) => START[k] !== v)));

// The twin's "Loop pick" button must show the same sizes as the loop's own check
{
  const mine = check({ ...START, wall: 6.35, spring: true, gauge: true, fz: 0.03, capW: 930 }).detail.job.sizes;
  Object.assign(INPUTS.p_small, { lo: 800, mid: 1000, hi: 1200 });
  const s = { frame: 'thin', spin: 'small', stiff: 1, filled: true, mat: 'alu', D: 6, rpm: 18000, fz: 0.03, ap: 5, ae: 0.6, calibrated: true, spring: true, gauge: true }, j = plan(s), i = inspect(s, j, analyse(s, j), 600);
  ok('the page and the loop agree on every size', i.every(q => Math.abs(q.p - mine[q.name]) < 0.01), `bore ${(100 * mine['Bearing bore, H7 fit']).toFixed(1)}%`);
}

// Stopping: with cost as the only goal, an easy target ends at once and an impossible one is reported as missed
GOALS.goals = { cost: { ...GOALS.goals.cost, max: likely + 500 } };
ok('it stops at once when the goals are already met', loop().rounds.length === 0);
GOALS.goals = { cost: { ...GOALS.goals.cost, max: 1000 } };
const r = loop();
ok('it gives up on an impossible goal', r.end === 'no change helps any more' && !r.final.gates.cost.pass && r.final.gates.cost.value < likely - 500, `cheapest reached $${Math.round(r.final.gates.cost.value)}`);
console.log(bad ? `${bad} failed` : 'all passed');
process.exit(bad ? 1 : 0);

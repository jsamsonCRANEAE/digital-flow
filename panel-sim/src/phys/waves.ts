import { lower_model_to_solve_json } from '@cognipilot/rumoca';
import { simulate_solve_model_diffsol } from '../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_diffsol.js';
import { leanly } from './lean';
import type { Curves } from './wave-specs';

const run = (src: string, name: string, tEnd: number, dt: number) => { const r = JSON.parse(leanly(() => simulate_solve_model_diffsol(lower_model_to_solve_json(src, name, tEnd, dt, '{}')))).payload as { names: string[]; allData: number[][] }; if (!r?.names) throw new Error('The solver gave no answer.'); return r; };

/** One run of a waveform model from start to end. Rumoca turns the Modelica into equations, and its diffsol solver steps through them with an error it controls. */
export function solve(lib: string, model: string, params: Record<string, number | boolean>, tEnd: number, dt: number, want: string[]): Curves {
  const mods = Object.entries(params).map(([k, v]) => `${k} = ${typeof v === 'number' ? v.toExponential() : v}`).join(', ');
  const r = run(`${lib}\nmodel Run extends DryRun.${model}(${mods}); end Run;`, 'Run', tEnd, dt);
  const at = (k: string) => { const i = r.names.indexOf(k); if (i < 0) throw new Error(`The model has no ${k}`); return r.allData[i + 1]; };
  return { t: r.allData[0], y: Object.fromEntries(want.map(k => [k, at(k)])) };
}

/** A model somebody typed in. It may use the parts of the DryRun library. Every value it works out comes back. */
export function runOwn(lib: string, src: string, name: string, tEnd: number): Curves {
  try { const r = run(`${src}\n${lib}`, name, tEnd, tEnd / 1000); if (r.allData.some(a => a.some(v => !Number.isFinite(v)))) throw new Error('It ran away: some values became infinite.'); return { t: r.allData[0], y: Object.fromEntries(r.names.map((k, i) => [k, r.allData[i + 1]])) }; }
  catch (e) { throw new Error(plain(String((e as Error)?.message ?? e))); }
}
/** The compiler's message, without the parts that only make sense to its authors. */
export const plain = (m: string) => { const a = m.replace(/^Compilation error: /, '').split('\nRelated failures')[0].replace(/^(\w+) could not be compiled: /, '').trim(), b = /unbalanced model: (\d+) equations?, (\d+) unknowns?/.exec(m); return b ? `It has ${b[1]} equations for ${b[2]} unknowns. Every unknown needs one equation.` : a.charAt(0).toUpperCase() + a.slice(1); };

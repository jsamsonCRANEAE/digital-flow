import { lower_model_to_solve_json } from '@cognipilot/rumoca';
import { simulate_solve_model_diffsol } from '../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_diffsol.js';
import type { Curves } from './wave-specs';

/** One run of a waveform model from start to end. Rumoca turns the Modelica into equations, and its diffsol solver steps through them with an error it controls. */
export function solve(lib: string, model: string, params: Record<string, number | boolean>, tEnd: number, dt: number, want: string[]): Curves {
  const mods = Object.entries(params).map(([k, v]) => `${k} = ${typeof v === 'number' ? v.toExponential() : v}`).join(', ');
  const src = `${lib}\nmodel Run extends DryRun.${model}(${mods}); end Run;`, r = JSON.parse(simulate_solve_model_diffsol(lower_model_to_solve_json(src, 'Run', tEnd, dt, '{}'))).payload as { names: string[]; allData: number[][] };
  if (!r?.names) throw new Error('The solver gave no answer.');
  const at = (k: string) => { const i = r.names.indexOf(k); if (i < 0) throw new Error(`The model has no ${k}`); return r.allData[i + 1]; };
  return { t: r.allData[0], y: Object.fromEntries(want.map(k => [k, at(k)])) };
}

import init, { init as hook } from '@cognipilot/rumoca';
import initWaves from '../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_diffsol.js';
import { runOwn, solve } from './waves';
import lib from './lib.mo?raw';

export type Ask = { id: number; engine?: WebAssembly.Module; waves?: WebAssembly.Module } & ({ op: 'wave'; model: string; params: Record<string, number | boolean>; tEnd: number; dt: number; want: string[] } | { op: 'own'; src: string; name: string; tEnd: number });
let ready: Promise<unknown> | null = null;
onmessage = async (e: MessageEvent<Ask>) => {
  const q = e.data;
  try {
    if (q.engine && q.waves) ready ??= Promise.all([init({ module_or_path: q.engine }), initWaves({ module_or_path: q.waves })]).then(() => hook()); await ready;
    postMessage({ id: q.id, ok: q.op === 'wave' ? solve(lib, q.model, q.params, q.tEnd, q.dt, q.want) : runOwn(lib, q.src, q.name, q.tEnd) });
  } catch (x) { postMessage({ id: q.id, bad: (x as Error)?.message ?? String(x) }); }
};

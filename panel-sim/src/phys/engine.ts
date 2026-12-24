import { leanly } from './lean';
import init, { init as hook, WasmSimulationSession } from '@cognipilot/rumoca';
import type { Make, Session } from './rig';
import lib from './lib.mo?raw';

/** Loading and running Rumoca, the Modelica compiler and solver this page borrows. Nothing is fetched until it is asked for. */
export interface PartList { version: string; engine: Piece; waves: Piece }
interface Piece { bytes: number; sha256: string; parts: string[] }
export type Progress = (done: number, total: number) => void;

export const LIB = lib;
const TOL = 1e-6;

/** Builds a model with some of its figures changed. Models already built are kept and started again, so a restart costs nothing. */
const SPARES = 6;
export function maker(): Make {
  // Building a session takes a good part of a second, so the last few are kept, newest first.
  const spare: { key: string; s: WasmSimulationSession }[] = [];
  return (model, params, inputs) => {
    const mods = Object.entries(params).map(([k, v]) => { if (!Number.isFinite(v)) throw new Error(`${k} is not a number`); return `${k} = ${num(v)}`; }).join(', '), key = `${model}(${mods})`;
    const inp = JSON.stringify(Object.entries(inputs)); const i = spare.findIndex(x => x.key === key); let s = i < 0 ? undefined : spare.splice(i, 1)[0].s;
    if (s) { s.reset(); s.set_inputs(inp); } else s = leanly(() => WasmSimulationSession.withInteractiveOptions(`${lib}\nmodel Live extends DryRun.${model}(${mods}); end Live;`, 'Live', 1e-3, 'auto', TOL, TOL, inp));
    let open = true; const it = s; return { step: dt => it.step(dt), set_inputs: j => it.set_inputs(j), get: n => it.get(n), free: () => { if (open) { open = false; spare.unshift({ key, s: it }); while (spare.length > SPARES) spare.pop()!.s.free(); } } } satisfies Session;
  };
}
/** Modelica has no "1e-7" trouble, but it does want a dot or an exponent it knows. */
const num = (v: number) => String(v).replace(/^(-?\d+)$/, '$1.0');

let file = false; try { file = location.protocol === 'file:'; } catch { /* not in a page */ }
/** Why it cannot run here, in words, or null. */
export const blocked = (): string | null => (typeof WebAssembly !== 'object' ? 'This browser has no WebAssembly, which the physics engine needs.' : file ? 'This page was opened straight from a file, and a browser will not let such a page load the engine. Put the folder on any web server, or open the online copy.' : null);

let list: Promise<PartList> | null = null;
const parts = () => (list ??= fetch('phys/parts.json').then(r => { if (!r.ok) throw new Error(`The engine's file list was not found (${r.status}).`); return r.json() as Promise<PartList>; }).catch(e => { list = null; throw e; }));

/** Fetches one of the two files in parts, checks nothing went missing on the way, and compiles it. */
async function fetchModule(which: 'engine' | 'waves', on?: Progress): Promise<WebAssembly.Module> {
  const p = (await parts())[which], out = new Uint8Array(p.bytes); let at = 0;
  for (const name of p.parts) {
    const r = await fetch(`phys/${name}`); if (!r.ok || !r.body) throw new Error(`Part of the engine did not arrive (${name}, ${r.status}).`);
    for (const rd = r.body.getReader(); ;) { const { done, value } = await rd.read(); if (done) break; if (at + value.length > out.length) throw new Error('The engine file is longer than it should be.'); out.set(value, at); at += value.length; on?.(at, p.bytes); }
  }
  if (at !== p.bytes) throw new Error(`The engine file is ${at} bytes and should be ${p.bytes}.`);
  if (globalThis.crypto?.subtle) { const h = [...new Uint8Array(await crypto.subtle.digest('SHA-256', out))].map(x => x.toString(16).padStart(2, '0')).join(''); if (h !== p.sha256) throw new Error('The engine file was damaged on the way.'); }
  return WebAssembly.compile(out);
}
const kept: Partial<Record<'engine' | 'waves', Promise<WebAssembly.Module>>> = {};
export const module = (w: 'engine' | 'waves', on?: Progress) => (kept[w] ??= fetchModule(w, on).catch(e => { delete kept[w]; throw e; }));

let ready: Promise<Make> | null = null;
/** The engine, loaded once. */
export const engine = (on?: Progress): Promise<Make> => (ready ??= (async () => { const no = blocked(); if (no) throw new Error(no); await init({ module_or_path: await module('engine', on) }); hook(); return maker(); })().catch(e => { ready = null; throw e; }));

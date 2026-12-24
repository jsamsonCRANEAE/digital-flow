// Loads the C++ simulation core and gives it readable names. Same code the terminal tests run.
import {CORE} from './data.js';
const bin = Uint8Array.from(atob(CORE), c => c.charCodeAt(0));
let mem;
const wasi = new Proxy({}, {get: (_, k) => k === 'random_get' ? (p, n) => (crypto.getRandomValues(new Uint8Array(mem.buffer, p, n)), 0) : () => 0, has: () => true});
const {instance} = await WebAssembly.instantiate(bin, {wasi_snapshot_preview1: wasi});
export const x = instance.exports; mem = x.memory; x._initialize();
export const text = n => new TextDecoder().decode(new Uint8Array(mem.buffer, x.text_ptr(), n));
export const json = n => JSON.parse(text(n));
export const floats = n => new Float32Array(mem.buffer, x.buf_ptr(), n).slice();
export const doubles = n => new Float64Array(mem.buffer, x.pack_ptr(), n).slice();
export const poke = a => { const p = x.in_ptr(a.length); new Float64Array(mem.buffer, p, a.length).set(a); };
export const NX = 56, NY = 72, NS = 121;
export const grid = fn => { fn(); return floats(NX * NY); };

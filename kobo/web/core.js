// Loads the C++ simulation core and gives it readable names. Same code the terminal tests run. open() does the same for the small core of each station.
import {CORE} from './data.js';
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
export const unzip = s => new Response(new Blob([bytes(s)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
export async function open(bin) {
  let mem; const wasi = new Proxy({}, {get: (_, k) => k === 'random_get' ? (p, n) => (crypto.getRandomValues(new Uint8Array(mem.buffer, p, n)), 0) : () => 0, has: () => true});
  const {instance} = await WebAssembly.instantiate(bin, {wasi_snapshot_preview1: wasi}), x = instance.exports; mem = x.memory; x._initialize();
  const text = n => new TextDecoder().decode(new Uint8Array(mem.buffer, x.text_ptr(), n));
  return {x, text, json: n => JSON.parse(text(n)), floats: n => new Float32Array(mem.buffer, x.buf_ptr(), n).slice(), doubles: n => new Float64Array(mem.buffer, x.pack_ptr(), n).slice(),
    poke: a => { const p = x.in_ptr(a.length); new Float64Array(mem.buffer, p, a.length).set(a); }};
}
export const {x, text, json, floats, doubles, poke} = await open(bytes(CORE));
export const NX = 56, NY = 72, NS = 121;
export const grid = fn => { fn(); return floats(NX * NY); };

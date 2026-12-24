// Prepares the Modelica engine's two WebAssembly files for the web page.
// The engine comes with an editor's language server, code writers and more. This app calls a handful of its functions, so the rest,
// and whatever only they reached, is left out: 55 MB becomes 31. The code that stays is not optimised or changed.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';

const SRC = { engine: 'rumoca_bind_wasm_bg.wasm', waves: 'rumoca_bind_wasm_diffsol_bg.wasm' };
/** What the page calls, and what the glue code around it calls. */
const KEEP = /^(memory|__.*|init|wasm_init|lower_model_to_solve_json|wasmsimulationsession_(new|get|reset|set_inputs|step|time|withInteractiveOptions)|sin|cos|exp|log|log10|pow|atan2|tan|asin|acos|atan|sinh|cosh|tanh|abs)$/;
/** Hosts often refuse a file over 32 MB. */
const MOST = 32 * 1024 * 1024;
const sha = b => createHash('sha256').update(b).digest('hex');

const leb = (b, at) => { let r = 0, s = 1; for (;;) { const c = b[at++]; r += (c & 127) * s; s *= 128; if (c < 128) return [r, at]; } };
const num = n => { const o = []; do { const b = n % 128; n = Math.floor(n / 128); o.push(n ? b + 128 : b); } while (n); return Buffer.from(o); };
/** Goes through a module section by section. `f` gives back a new body, or null to drop the section, or undefined to keep it. */
function sections(b, f) {
  const out = [b.subarray(0, 8)]; let p = 8;
  while (p < b.length) { const [n, q] = leb(b, p + 1), body = b.subarray(q, q + n), r = f(b[p], body); if (r === undefined) out.push(b.subarray(p, q + n)); else if (r) out.push(Buffer.from([b[p]]), num(r.length), r); p = q + n; }
  return Buffer.concat(out);
}
/** Drops the "name" section. It only holds function names for debuggers. Code and data are untouched. */
export const strip = b => sections(b, (id, s) => { if (id !== 0) return; const [k, z] = leb(s, 0); return Buffer.from(s.subarray(z, z + k)).toString() === 'name' ? null : undefined; });
/** Takes names out of the list of what the module offers. */
export const unexport = (b, keep) => sections(b, (id, s) => { if (id !== 7) return; let [n, p] = leb(s, 0); const left = []; while (n--) { const a = p, [l, z] = leb(s, p); p = leb(s, z + l + 1)[1]; if (keep.test(Buffer.from(s.subarray(z, z + l)).toString())) left.push(s.subarray(a, p)); } return Buffer.concat([num(left.length), ...left]); });

/** Binaryen is told of no features beyond those the module itself says it uses. With --all-features it writes encodings that no browser reads yet. */
const OPT = ['--remove-unused-module-elements'];
/** The engine without what nothing here can reach. Binaryen takes half a minute over it, so the answer is kept. */
function slim(root, src) {
  const from = unexport(strip(src), KEEP), key = sha(Buffer.concat([from, Buffer.from(OPT.join())])).slice(0, 16), dir = path.join(root, 'node_modules/.cache/dryrun'), done = path.join(dir, `engine-${key}.wasm`); if (fs.existsSync(done)) return fs.readFileSync(done);
  fs.mkdirSync(dir, { recursive: true }); const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dryrun-')), a = path.join(tmp, 'a.wasm'), b = path.join(tmp, 'b.wasm');
  try { fs.writeFileSync(a, from); execFileSync(process.execPath, ['--max-old-space-size=6000', path.join(root, 'node_modules/binaryen/bin/wasm-opt'), ...OPT, a, '-o', b], { stdio: ['ignore', 'ignore', 'inherit'] }); const w = fs.readFileSync(b), t = `${done}.${process.pid}`; fs.writeFileSync(t, w); fs.renameSync(t, done); return w; } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}
const made = new Map();
/** One of the two files, as the page gets it. */
export function file(root, which) {
  const k = `${root}|${which}`; if (made.has(k)) return made.get(k); const src = fs.readFileSync(path.join(root, 'node_modules/@cognipilot/rumoca', SRC[which])), w = which === 'engine' ? slim(root, src) : strip(src);
  if (w.length > MOST) throw new Error(`${which}.wasm is ${w.length} bytes, over the 32 MB many hosts allow`); made.set(k, w); return w;
}
export function parts(root) {
  const dir = path.join(root, 'node_modules/@cognipilot/rumoca'), files = new Map(), version = JSON.parse(fs.readFileSync(path.join(dir, 'package.json'), 'utf8')).version, list = { version };
  for (const which of Object.keys(SRC)) { const w = file(root, which); files.set(`${which}.wasm`, w); list[which] = { file: `${which}.wasm`, bytes: w.length, sha256: sha(w) }; }
  files.set('parts.json', Buffer.from(JSON.stringify(list, null, 1)));
  files.set('LICENSE-rumoca.txt', fs.readFileSync(path.join(dir, 'LICENSE')));
  files.set('NOTICE-rumoca.txt', Buffer.from(`engine.wasm and waves.wasm come from @cognipilot/rumoca ${version} (https://github.com/CogniPilot/rumoca), under the Apache License 2.0 in LICENSE-rumoca.txt.\n\nThey were changed for DryRun. engine.wasm was ${SRC.engine}: the names for debuggers, the functions this page does not call and everything only those reached were taken out, with Binaryen. waves.wasm was ${SRC.waves}: the names for debuggers were taken out.\n`));
  return files;
}
/** Serves the files while developing, and writes them beside the page when building. */
export function physAssets() {
  let root = process.cwd(), all = null; const get = () => (all ??= parts(root));
  return {
    name: 'phys-assets', configResolved(c) { root = c.root; },
    // The glue code points at its own .wasm as a fallback. Left alone, that would put 55 MB inside the page.
    transform(code, id) { if (/@cognipilot[\\/]rumoca/.test(id)) return { code: code.replace(/new URL\('[^']+_bg\.wasm', import\.meta\.url\)/g, 'undefined'), map: null }; },
    configureServer(s) { s.middlewares.use('/phys/', (q, r, next) => { const n = q.url.replace(/^\//, '').split('?')[0], f = get().get(n); if (!f) return next(); if (n.endsWith('.wasm')) r.setHeader('Content-Type', 'application/wasm'); r.setHeader('Content-Length', f.length); r.end(f); }); },
    closeBundle() { const out = path.join(root, 'dist/phys'); fs.mkdirSync(out, { recursive: true }); for (const [n, b] of get()) fs.writeFileSync(path.join(out, n), b); },
  };
}

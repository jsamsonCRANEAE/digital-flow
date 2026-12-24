// Prepares the Modelica engine's two WebAssembly files for the web page.
// Debug names are left out, and what is left is cut into parts, because some hosts refuse files over 32 MB.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';

const PART = 24 * 1024 * 1024;
const SRC = { engine: 'rumoca_bind_wasm_bg.wasm', waves: 'rumoca_bind_wasm_diffsol_bg.wasm' };

/** Drops the "name" section. It only holds function names for debuggers. Code and data are untouched. */
export function strip(b) {
  const keep = [b.subarray(0, 8)]; let p = 8;
  const leb = at => { let r = 0, s = 1; for (;;) { const c = b[at++]; r += (c & 127) * s; s *= 128; if (c < 128) return [r, at]; } };
  while (p < b.length) {
    const [n, q] = leb(p + 1); let name = '';
    if (b[p] === 0) { const [k, z] = leb(q); name = b.subarray(z, z + k).toString(); }
    if (name !== 'name') keep.push(b.subarray(p, q + n));
    p = q + n;
  }
  return Buffer.concat(keep);
}
export function parts(root) {
  const dir = path.join(root, 'node_modules/@cognipilot/rumoca'), files = new Map(), list = {};
  for (const [k, f] of Object.entries(SRC)) {
    const w = strip(fs.readFileSync(path.join(dir, f))); list[k] = { bytes: w.length, sha256: createHash('sha256').update(w).digest('hex'), parts: [] };
    for (let i = 0; i * PART < w.length; i++) { const name = `${k}-${i + 1}.bin`; files.set(name, w.subarray(i * PART, (i + 1) * PART)); list[k].parts.push(name); }
  }
  files.set('parts.json', Buffer.from(JSON.stringify({ version: JSON.parse(fs.readFileSync(path.join(dir, 'package.json'), 'utf8')).version, ...list }, null, 1)));
  files.set('LICENSE-rumoca.txt', fs.readFileSync(path.join(dir, 'LICENSE')));
  return files;
}
/** Serves the parts while developing, and writes them beside the page when building. */
export function physAssets() {
  let root = process.cwd(), made = null; const get = () => (made ??= parts(root));
  return {
    name: 'phys-assets', configResolved(c) { root = c.root; },
    // The glue code points at its own .wasm as a fallback. Left alone, that would put 55 MB inside the page.
    transform(code, id) { if (/@cognipilot[\\/]rumoca/.test(id)) return { code: code.replace(/new URL\('[^']+_bg\.wasm', import\.meta\.url\)/g, 'undefined'), map: null }; },
    configureServer(s) { s.middlewares.use('/phys/', (q, r, next) => { const f = get().get(q.url.replace(/^\//, '').split('?')[0]); if (!f) return next(); r.setHeader('Content-Length', f.length); r.end(f); }); },
    closeBundle() { const out = path.join(root, 'dist/phys'); fs.mkdirSync(out, { recursive: true }); for (const [n, b] of get()) fs.writeFileSync(path.join(out, n), b); },
  };
}

import fs from 'node:fs';
import { expect, it } from 'vitest';
import { file, parts, strip } from '../../scripts/phys-assets.mjs';

const root = process.cwd(), full = fs.readFileSync(new URL('../../node_modules/@cognipilot/rumoca/rumoca_bind_wasm_bg.wasm', import.meta.url));
it('the engine that ships is one real module, small enough for hosts, that asks for nothing new', () => {
  const w = file(root, 'engine'); expect(w.length).toBeLessThan(32 * 1024 * 1024); expect(w.length).toBeLessThan(full.length * 0.65);
  const a = new WebAssembly.Module(strip(full) as BufferSource), b = new WebAssembly.Module(w as BufferSource), names = (l: { name: string }[]) => l.map(x => x.name), was = new Set(names(WebAssembly.Module.exports(a))), asks = new Set(names(WebAssembly.Module.imports(a)));
  expect(names(WebAssembly.Module.exports(b)).filter(n => !was.has(n))).toEqual([]); expect(names(WebAssembly.Module.imports(b)).filter(n => !asks.has(n))).toEqual([]); expect(names(WebAssembly.Module.exports(b)).some(n => /lsp|render_target|scenario/.test(n))).toBe(false);
});
it('the page is told the size and the fingerprint of each file, and the licence and the changes go along', () => { const p = parts(root), l = JSON.parse(new TextDecoder().decode(p.get('parts.json')!)); for (const k of ['engine', 'waves']) expect(p.get(l[k].file)!.length).toBe(l[k].bytes); expect(new TextDecoder().decode(p.get('LICENSE-rumoca.txt')!)).toMatch(/Apache License/); expect(new TextDecoder().decode(p.get('NOTICE-rumoca.txt')!)).toMatch(/They were changed/); });

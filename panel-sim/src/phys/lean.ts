/**
 * Rumoca turns each model into 20 or so tiny WebAssembly modules. Each works in the engine's own memory, which it imports, and also
 * declares one page of its own: it writes its results there first, then copies them across. A browser sets aside gigabytes of address
 * space for every declared memory, and Rumoca 0.11.1 does not let the modules go when a session is freed, so Chrome refuses more
 * after about 120. That is five or six machines, or two dry-run tests.
 *
 * Here the modules share one such page. The declaration becomes a second import, and since imported memories are numbered first the
 * page is still number 1 and no instruction changes. Sharing is right because one call runs at a time and a call reads nothing there
 * that it did not write itself. tests/phys/lean.test.ts fills the page with NaN before every call and wants the same answers to the bit.
 */
const NAME = 'dryrun_scratch', text = (s: string) => [s.length, ...[...s].map(c => c.charCodeAt(0))];
const leb = (n: number) => { const o: number[] = []; do { const b = n & 127; n >>>= 7; o.push(n ? b | 128 : b); } while (n); return o; };

/** The module with its page imported, and how that page was declared. Null when it is not the shape described above. */
export function share(u: Uint8Array): { code: Uint8Array; min: number; max: number } | null {
  let i = 8, bad = u.length < 8 || u[0] !== 0 || u[1] !== 0x61 || u[2] !== 0x73 || u[3] !== 0x6d; const num = () => { let r = 0, s = 0, x = 0; do { x = u[i++]; if (x === undefined || s > 28) { bad = true; return 0; } r += (x & 127) * 2 ** s; s += 7; } while (x & 128); return r; };
  let imp: { from: number; to: number; at: number; n: number } | null = null, own: { from: number; to: number; min: number; max: number } | null = null;
  while (i < u.length && !bad) {
    const from = i, id = u[i++], len = num(), to = i + len; if (bad || to > u.length) return null;
    if (id === 2) { const n = num(); imp = { from, to, at: i, n }; }
    // One memory, with a stated most, and no other flags.
    if (id === 5) { if (num() !== 1 || u[i++] !== 1) return null; const min = num(), max = num(); if (i !== to) return null; own = { from, to, min, max }; }
    i = to;
  }
  if (bad || !imp || !own || imp.to > own.from) return null;
  const extra = [...text('env'), ...text(NAME), 2, 1, ...leb(own.min), ...leb(own.max)], body = [...leb(imp.n + 1), ...u.subarray(imp.at, imp.to), ...extra], sec = [2, ...leb(body.length), ...body];
  const code = new Uint8Array(imp.from + sec.length + (own.from - imp.to) + (u.length - own.to)); code.set(u.subarray(0, imp.from)); code.set(sec, imp.from); let at = imp.from + sec.length; code.set(u.subarray(imp.to, own.from), at); at += own.from - imp.to; code.set(u.subarray(own.to), at);
  return { code, min: own.min, max: own.max };
}

const bytes = (b: BufferSource) => (b instanceof ArrayBuffer ? new Uint8Array(b) : new Uint8Array(b.buffer, b.byteOffset, b.byteLength));
/** One page for each size asked for, and which module wants which. */
const pages = new Map<string, WebAssembly.Memory>(), wants = new WeakMap<WebAssembly.Module, WebAssembly.Memory>();
/** For the tests. */
export const tally = { shared: 0, asCame: 0, pages };

/** Runs something that makes modules, with their scratch pages shared. The browser's own functions are back in place before it returns. */
export function leanly<T>(f: () => T): T {
  const M = WebAssembly.Module, I = WebAssembly.Instance;
  WebAssembly.Module = new Proxy(M, { construct(T0, [src]: [BufferSource]) {
    const s = share(bytes(src)); if (s) { let m: WebAssembly.Module | null = null; try { m = new T0(s.code as BufferSource); } catch { /* not what it looked like: use it as it came */ }
      // Only when it had one imported memory before, so that the page is number 1 as it was.
      if (m && M.imports(m).filter(x => x.kind === 'memory').length === 2) { const k = `${s.min},${s.max}`; let p = pages.get(k); if (!p) pages.set(k, (p = new WebAssembly.Memory({ initial: s.min, maximum: s.max }))); wants.set(m, p); tally.shared++; return m; } }
    tally.asCame++; return new T0(src);
  } });
  WebAssembly.Instance = new Proxy(I, { construct(T0, [m, imp]: [WebAssembly.Module, WebAssembly.Imports?]) { const p = wants.get(m); return new T0(m, p ? { ...imp, env: { ...(imp?.env ?? {}), [NAME]: p } } : imp); } });
  try { return f(); } finally { WebAssembly.Module = M; WebAssembly.Instance = I; }
}

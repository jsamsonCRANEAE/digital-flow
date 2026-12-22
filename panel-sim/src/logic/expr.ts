/** Small safe expression language used by ladder compare/math boxes and by dry-run assertions. */
export interface Env { id(name: string): number; call(name: string, args: (number | string)[]): number }
type Val = number | string;
type Fn = (e: Env) => Val;

const TOK = /\s*(?:(\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+)|"([^"]*)"|([A-Za-z_][\w.]*)|(<=|>=|==|!=|&&|\|\||[-+*/%<>!(),]))/y;
const cache = new Map<string, Fn>();

export class ExprError extends Error {}

export function compile(src: string): Fn {
  const hit = cache.get(src);
  if (hit) return hit;
  const toks: { k: 'n' | 's' | 'i' | 'o'; v: string }[] = [];
  TOK.lastIndex = 0;
  const text = src.trimEnd();
  while (TOK.lastIndex < text.length) {
    const at = TOK.lastIndex, m = TOK.exec(text);
    if (!m) throw new ExprError(`Unexpected "${text.slice(at).trim()[0]}" in: ${src}`);
    toks.push(m[1] != null ? { k: 'n', v: m[1] } : m[2] != null ? { k: 's', v: m[2] } : m[3] != null ? { k: 'i', v: m[3] } : { k: 'o', v: m[4] });
  }
  let p = 0;
  const is = (v: string) => toks[p]?.k === 'o' && toks[p].v === v;
  const need = (v: string) => { if (!is(v)) throw new ExprError(`Expected "${v}" in: ${src}`); p++; };
  const num = (v: Val) => (typeof v === 'number' ? v : NaN);
  const BIN: Record<string, [number, (a: number, b: number) => number]> = {
    '||': [1, (a, b) => +(!!a || !!b)], '&&': [2, (a, b) => +(!!a && !!b)],
    '==': [3, (a, b) => +(a === b)], '!=': [3, (a, b) => +(a !== b)],
    '<': [4, (a, b) => +(a < b)], '>': [4, (a, b) => +(a > b)], '<=': [4, (a, b) => +(a <= b)], '>=': [4, (a, b) => +(a >= b)],
    '+': [5, (a, b) => a + b], '-': [5, (a, b) => a - b],
    '*': [6, (a, b) => a * b], '/': [6, (a, b) => a / b], '%': [6, (a, b) => a % b],
  };
  const unary = (): Fn => {
    if (is('-')) { p++; const f = unary(); return e => -num(f(e)); }
    if (is('!')) { p++; const f = unary(); return e => +!num(f(e)); }
    const t = toks[p++];
    if (!t) throw new ExprError(`Incomplete expression: ${src}`);
    if (t.k === 'n') { const v = +t.v; return () => v; }
    if (t.k === 's') return () => t.v;
    if (t.k === 'i') {
      if (!is('(')) return e => e.id(t.v);
      p++;
      const args: Fn[] = [];
      if (!is(')')) for (;;) { args.push(binary(0)); if (!is(',')) break; p++; }
      need(')');
      const b = BUILTIN[t.v];
      return b ? e => b(...args.map(a => num(a(e)))) : e => e.call(t.v, args.map(a => a(e)));
    }
    if (t.v === '(') { const f = binary(0); need(')'); return f; }
    throw new ExprError(`Unexpected "${t.v}" in: ${src}`);
  };
  const binary = (min: number): Fn => {
    let l = unary();
    while (toks[p]?.k === 'o' && BIN[toks[p].v] && BIN[toks[p].v][0] > min) {
      const [prec, op] = BIN[toks[p++].v], a = l, b = binary(prec);
      l = e => op(num(a(e)), num(b(e)));
    }
    return l;
  };
  const f = binary(0);
  if (p < toks.length) throw new ExprError(`Unexpected "${toks[p].v}" in: ${src}`);
  cache.set(src, f);
  return f;
}

const BUILTIN: Record<string, (...a: number[]) => number> = {
  abs: Math.abs, min: Math.min, max: Math.max, sqrt: Math.sqrt, round: Math.round,
  clamp: (x, lo, hi) => Math.min(hi, Math.max(lo, x)),
  scale: (x, x0, x1, y0, y1) => y0 + ((x - x0) * (y1 - y0)) / (x1 - x0),
};

export const evaluate = (src: string, env: Env): number => {
  const v = compile(src)(env);
  return typeof v === 'number' ? v : NaN;
};
export const syntaxError = (src: string): string | null => {
  try { compile(src); return null; } catch (e) { return (e as Error).message; }
};

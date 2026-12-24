import { useEffect, useRef, useState } from 'react';
import type { Curves, Lane } from './wave-specs';

const nice = (lo: number, hi: number) => { const r = (hi - lo) / 3 || 1, p = 10 ** Math.floor(Math.log10(r)), s = [1, 2, 2.5, 5, 10].map(x => x * p).find(x => x >= r) ?? r, out: number[] = []; for (let v = Math.ceil(lo / s) * s; v <= hi + s * 1e-6; v += s) out.push(+v.toPrecision(12)); return out; };
export const fmt = (v: number) => (v === 0 ? '0' : Math.abs(v) >= 1000 ? v.toLocaleString('en-US', { maximumFractionDigits: 0 }) : Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : Math.abs(v) >= 0.1 ? v.toFixed(2) : Math.abs(v) >= 0.001 ? v.toFixed(4) : v.toExponential(1));

/** One lane per signal on one clock, like the Scope tab, so nothing ever needs a second scale. */
export function Lanes({ c, lanes, h = 104 }: { c: Curves; lanes: Lane[]; h?: number }) {
  const box = useRef<HTMLDivElement>(null), [w, setW] = useState(700), [at, setAt] = useState<number | null>(null);
  useEffect(() => { const ro = new ResizeObserver(() => setW(box.current?.clientWidth || 700)); ro.observe(box.current!); return () => ro.disconnect(); }, []);
  const L = 58, R = 12, H = lanes.length * h + 26, T = c.t.at(-1)!, k = T < 1 ? 1000 : 1, u = T < 1 ? 'ms' : 's', X = (t: number) => L + (t / T) * (w - L - R);
  const step = Math.max(1, Math.floor(c.t.length / 6000)), i = at === null ? null : (() => { const t = ((at - L) / (w - L - R)) * T; let a = 0, b = c.t.length - 1; while (a < b) { const m = (a + b) >> 1; if (c.t[m] < t) a = m + 1; else b = m; } return a; })();
  return <div className="lanes" ref={box}><svg width={w} height={H} role="img" aria-label={`${lanes.map(l => l.label).join(', ')} against time. Save as CSV for the values.`} onPointerMove={e => setAt(Math.max(L, Math.min(w - R, e.clientX - e.currentTarget.getBoundingClientRect().left)))} onPointerLeave={() => setAt(null)}>
    {nice(0, T * k).filter(v => X(v / k) <= w - R).map(v => <g key={v}><line x1={X(v / k)} x2={X(v / k)} y1={0} y2={H - 22} className="g" /><text x={X(v / k)} y={H - 6} textAnchor="middle">{fmt(v)}{v === 0 ? '' : ` ${u}`}</text></g>)}
    {lanes.map((l, n) => {
      const y = c.y[l.key]; let lo = Infinity, hi = -Infinity; for (const v of y) { if (v < lo) lo = v; if (v > hi) hi = v; } if (hi - lo < 1e-9 * Math.max(1, Math.abs(hi))) { lo -= 1; hi += 1; } const top = n * h + 24, bot = (n + 1) * h - 8, Y = (v: number) => bot - ((v - lo) / (hi - lo)) * (bot - top);
      let d = ''; for (let q = 0; q < y.length; q += step) d += `${q ? 'L' : 'M'}${X(c.t[q]).toFixed(1)} ${Y(y[q]).toFixed(1)}`;
      return <g key={l.key}><line x1={0} x2={w} y1={n * h + 0.5} y2={n * h + 0.5} className="g" />{nice(lo, hi).map(v => <g key={v}><line x1={L} x2={w - R} y1={Y(v)} y2={Y(v)} className={v === 0 ? 'z' : 'g'} /><text x={L - 7} y={Y(v) + 4} textAnchor="end">{fmt(v)}</text></g>)}
        <path d={d} className="s" /><text x={L} y={n * h + 16} className="n">{l.label}<tspan className="v" dx={8}>{i === null ? l.unit : `${fmt(y[i])} ${l.unit}`}</tspan></text>{i !== null && <circle cx={X(c.t[i])} cy={Y(y[i])} r={4} className="d" />}</g>;
    })}
    {i !== null && <><line x1={X(c.t[i])} x2={X(c.t[i])} y1={0} y2={H - 22} className="x" /><text x={Math.min(w - 34, Math.max(L + 20, X(c.t[i])))} y={H - 6} textAnchor="middle" className="n bg">{fmt(c.t[i] * k)} {u}</text></>}
  </svg></div>;
}

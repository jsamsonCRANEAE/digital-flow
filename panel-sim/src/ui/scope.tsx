import { useEffect, useRef, useState } from 'react';
import { app, SCOPE_DT, SCOPE_N, useApp } from './store';
import { syntaxError } from '../logic/expr';
import { csv, slug } from './exports';
import { Icon, offer, Seg } from './bits';

/** Strip-chart recorder: one lane per signal on a shared clock, so nothing ever needs a second y-axis. */
export function Scope() {
  const a = useApp(), cv = useRef<HTMLCanvasElement>(null), tip = useRef<number | null>(null), [e, setE] = useState(''), [err, setErr] = useState('');
  useEffect(() => {
    let id = 0; const c = cv.current!, x = c.getContext('2d')!;
    const draw = () => {
      id = requestAnimationFrame(draw); const w = c.clientWidth, h = c.clientHeight, d = Math.min(2, devicePixelRatio); if (!w || !h) return; if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
      const cs = getComputedStyle(c), ink = cs.getPropertyValue('--ink2'), grid = cs.getPropertyValue('--grid'), line = cs.getPropertyValue('--series'), text = cs.getPropertyValue('--ink'); x.setTransform(d, 0, 0, d, 0, 0); x.clearRect(0, 0, w, h);
      const n = app.scope.length; if (!n) return; const L = 62, R = 10, B = 22, lane = (h - B) / n, N = Math.round(app.window / SCOPE_DT), W = w - L - R; x.font = '12px Inter, sans-serif'; x.textBaseline = 'middle';
      const at = (i: number, k: number) => (k >= app.count ? NaN : app.data[i][(app.head - 1 - k + SCOPE_N * 2) % SCOPE_N]);
      for (let s = 0; s <= 6; s++) { const px = L + W - (s / 6) * W; x.strokeStyle = grid; x.lineWidth = 1; x.beginPath(); x.moveTo(px, 0); x.lineTo(px, h - B); x.stroke(); x.fillStyle = ink; x.textAlign = s === 0 ? 'right' : s === 6 ? 'left' : 'center'; x.fillText(s ? `-${((s / 6) * app.window).toFixed(app.window < 12 ? 1 : 0)} s` : 'now', px, h - B / 2 + 2); }
      for (let i = 0; i < n; i++) {
        const y0 = i * lane, top = y0 + 24, bot = y0 + lane - 8; let lo = Infinity, hi = -Infinity; for (let k = 0; k < N; k++) { const v = at(i, k); if (v === v) { if (v < lo) lo = v; if (v > hi) hi = v; } } if (lo > hi) { lo = 0; hi = 1; } const pad = Math.max((hi - lo) * 0.08, Math.abs(hi) * 0.02, 0.05); lo -= pad; hi += pad; const Y = (v: number) => bot - ((v - lo) / (hi - lo)) * (bot - top);
        x.strokeStyle = grid; x.beginPath(); x.moveTo(0, y0 + 0.5); x.lineTo(w, y0 + 0.5); x.stroke(); x.fillStyle = ink; x.textAlign = 'right'; const f = (v: number) => (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2)); if (bot - top > 26) x.fillText(f(hi - pad), L - 8, Y(hi - pad)); x.fillText(f(lo + pad), L - 8, Y(lo + pad));
        x.strokeStyle = line; x.lineWidth = 2; x.lineJoin = 'round'; x.beginPath(); let pen = false; const cols = Math.min(N, Math.floor(W)); for (let q = 0; q <= cols; q++) { const k0 = Math.floor((1 - q / cols) * (N - 1)), k1 = Math.floor((1 - Math.min(1, (q + 1) / cols)) * (N - 1)); let mn = Infinity, mx = -Infinity; for (let k = k0; k >= Math.min(k0, k1); k--) { const v = at(i, k); if (v === v) { mn = Math.min(mn, v); mx = Math.max(mx, v); } } const px = L + (q / cols) * W; if (mn > mx) { pen = false; continue; } pen ? x.lineTo(px, Y(mx)) : x.moveTo(px, Y(mx)); if (mn !== mx) x.lineTo(px, Y(mn)); pen = true; } x.stroke();
        const k = tip.current === null ? 0 : Math.round((1 - (tip.current - L) / W) * (N - 1)), v = k >= 0 && k < N ? at(i, k) : NaN; x.textAlign = 'left'; x.fillStyle = text; x.font = '600 13px Inter, sans-serif'; x.fillText(app.scope[i].label, L, y0 + 13); const tw = x.measureText(app.scope[i].label).width; x.font = '13px Inter, sans-serif'; x.fillStyle = ink; x.fillText(v === v ? `${f(v)} ${app.scope[i].unit}` : 'no signal', L + tw + 10, y0 + 13); x.font = '12px Inter, sans-serif';
        if (tip.current !== null && v === v) { x.fillStyle = line; x.beginPath(); x.arc(tip.current, Y(v), 4, 0, 7); x.fill(); }
      }
      if (tip.current !== null) { x.strokeStyle = ink; x.lineWidth = 1; x.beginPath(); x.moveTo(tip.current, 0); x.lineTo(tip.current, h - B); x.stroke(); }
    }; draw(); return () => cancelAnimationFrame(id);
  }, []);
  const add = () => { if (!e.trim()) return; const m = syntaxError(e); if (m) return setErr(m); try { app.sim.eval(e); } catch (q) { return setErr((q as Error).message); } setErr(''); app.setScope([...a.scope, { e, label: e, unit: '' }].slice(-6)); setE(''); };
  const dump = () => { const rows: unknown[][] = [['time_s', ...a.scope.map(c => `${c.label} ${c.unit}`.trim())]]; for (let k = a.count - 1; k >= 0; k--) rows.push([(a.sim.t - k * SCOPE_DT).toFixed(2), ...a.data.map(d => { const v = d[(a.head - 1 - k + SCOPE_N * 2) % SCOPE_N]; return Number.isNaN(v) ? '' : +v.toPrecision(6); })]); offer(`${slug(a.pr.name)}-scope.csv`, csv(rows), 'text/csv'); };
  return <div className="scope"><div className="row bar"><button type="button" onClick={() => app.set({ scopeRun: !a.scopeRun })}><Icon n={a.scopeRun ? 'pause' : 'play'} />{a.scopeRun ? 'Hold' : 'Record'}</button><Seg label="Time window" v={String(a.window)} set={v => app.set({ window: +v })} opts={[['5', '5 s'], ['30', '30 s'], ['120', '2 min']]} />
    <input id="scope-expr" className="grow" placeholder='Add a signal, e.g. V("K1:A1","K1:A2") or I("W120")' value={e} onChange={q => setE(q.target.value)} onKeyDown={q => q.key === 'Enter' && add()} aria-label="Signal expression" /><button type="button" onClick={add}><Icon n="plus" />Add</button><button type="button" onClick={dump}><Icon n="down" />CSV</button></div>{err && <p className="err">{err}</p>}
    <div className="chips">{a.scope.map((c, i) => <span className="chip" key={i} title={c.e}>{c.label}<button type="button" aria-label={`Remove ${c.label}`} onClick={() => app.setScope(a.scope.filter((_, k) => k !== i))}><Icon n="x" s={13} /></button></span>)}{!a.scope.length && <span className="muted">No signals. Add one above, or <button type="button" className="ref" onClick={() => app.defaultScope()}>restore the defaults</button>.</span>}</div>
    <canvas ref={cv} role="img" aria-label="Strip chart of the selected signals. Use CSV for the values as a table." onPointerMove={q => (tip.current = Math.max(62, q.clientX - q.currentTarget.getBoundingClientRect().left))} onPointerLeave={() => (tip.current = null)} /></div>;
}

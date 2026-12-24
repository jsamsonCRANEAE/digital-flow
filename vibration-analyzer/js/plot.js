/* Canvas line charts: log or linear axes, limits, bands, linked cursor, drag to zoom, table and CSV. */
(function (root) {
'use strict';
const VA = root.VA, $ = (h, cls, txt) => { const e = document.createElement(h); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; };
VA.el = $;
const SUP = '⁰¹²³⁴⁵⁶⁷⁸⁹', css = (el, v) => getComputedStyle(el).getPropertyValue(v).trim();
/* light-dark() custom properties come back unresolved, so colours are read through a real element */
const probe = {}; VA.color = name => { let p = probe[name]; if (!p) { p = probe[name] = $('i'); p.style.cssText = `position:absolute;width:0;height:0;visibility:hidden;color:var(${name})`; document.body.append(p); } return getComputedStyle(p).color; };
const tickText = v => { const a = Math.abs(v); if (a === 0) return '0'; if (a >= 1e4 || a < 1e-2) { const e = Math.floor(Math.log10(a) + 1e-9), m = v / 10 ** e; const p = '10' + (e < 0 ? '⁻' : '') + String(Math.abs(e)).replace(/\d/g, d => SUP[d]); return Math.abs(m - 1) < 1e-6 ? p : +m.toPrecision(3) + '×' + p; } return String(+v.toPrecision(6)).replace('-', '−'); };
const linTicks = (lo, hi, n) => { const raw = (hi - lo) / Math.max(1, n), p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].find(k => k * p >= raw) * p, a = []; for (let v = Math.ceil(lo / s - 1e-9) * s; v <= hi + s * 1e-9; v += s) a.push(Math.abs(v) < s * 1e-9 ? 0 : v); return a; };
const logTicks = (lo, hi, px, room, gap) => { const dec = Math.log10(hi / lo), per = px / dec, set = per * .3 > gap ? [1, 2, 5] : [1], every = Math.max(1, Math.ceil(room / per)), a = []; if (dec < 0.9) return linTicks(lo, hi, px / (room * 1.6)); for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) for (const m of set) { const v = m * 10 ** e; if (v >= lo * 0.999 && v <= hi * 1.001 && (m !== 1 || e % every === 0 || set.length > 1)) a.push(v); } return a; };
const nearest = (x, v) => { let a = 0, b = x.length - 1; if (b < 0) return -1; const up = x[b] >= x[0]; while (b - a > 1) { const m = (a + b) >> 1; if ((x[m] <= v) === up) a = m; else b = m; } return Math.abs(x[a] - v) < Math.abs(x[b] - v) ? a : b; };
VA.nearest = nearest;

/* Charts in one group share their cursor position and their zoom range. */
const groups = {}; let serial = 0; VA.group = n => groups[n] || (groups[n] = { at: null, zoom: null, charts: new Set(), set(v, src) { this.at = v; for (const c of this.charts) c.cursor(src); for (const f of this.subs) f(v); }, range(z) { this.zoom = z; for (const c of this.charts) c.draw(); }, subs: new Set() });
VA.clearCharts = () => { for (const g of Object.values(groups)) { for (const c of g.charts) c.stop(); g.charts.clear(); g.subs.clear(); } };

VA.chart = (host, sp) => {
  const G = VA.group(sp.group || 'own' + ++serial), fig = $('figure', 'chart'), head = $('div', 'chart-head'), words = $('div'), tools = $('div', 'tools'), box = $('div', 'plot'), cv = $('canvas'), ov = $('canvas', 'over'), tip = $('div', 'tip'), live = $('span', 'sr');
  words.append($('h3', '', sp.title)); if (sp.sub) words.append($('p', 'sub', sp.sub)); head.append(words, tools); fig.append(head);
  const hidden = new Set(), S = sp.series.filter(s => s.x && s.x.length), X = sp.x, Y = sp.y; box.style.height = (sp.height || 320) + 'px';
  const btn = (t, fn, label) => { const b = $('button', 'mini', t); b.type = 'button'; if (label) b.setAttribute('aria-label', label); b.onclick = fn; tools.append(b); return b; };
  const reset = btn('Reset zoom', () => G.range(null)); reset.hidden = true;
  const tableBtn = btn('Table', () => { const open = tableBtn.getAttribute('aria-pressed') === 'true'; tableBtn.setAttribute('aria-pressed', String(!open)); table.hidden = open; box.hidden = !open; if (!open) fillTable(); else draw(); }, 'Show ' + sp.title + ' as a table'); tableBtn.setAttribute('aria-pressed', 'false');
  btn('CSV', () => VA.save((sp.file || sp.title).replace(/[^\w-]+/g, '_') + '.csv', csv(), 'text/csv'), 'Save ' + sp.title + ' as CSV');
  if (S.filter(s => !s.quiet).length > 1 || sp.legend) { const L = $('div', 'legend'); for (const s of S) { const b = $('button', 'key'); b.type = 'button'; b.setAttribute('aria-pressed', 'true'); const i = $('i', s.dash ? 'dash' : ''); i.style.setProperty('--c', `var(${s.color})`); b.append(i, $('span', '', s.name)); b.onclick = () => { hidden.has(s) ? hidden.delete(s) : hidden.add(s); b.setAttribute('aria-pressed', String(!hidden.has(s))); draw(); }; L.append(b); } fig.append(L); }
  const table = $('div', 'scroll'); table.hidden = true; box.append(cv, ov, tip); fig.append(box, table, live); host.append(fig);
  box.tabIndex = 0; box.setAttribute('role', 'img'); box.setAttribute('aria-label', `${sp.title}. ${S.map(s => s.name).join(', ')}. Arrow keys move the reading line.`);

  let W = 0, H = 0, m = {}, x0, x1, y0, y1, drag = null, hover = false;
  const lx = X.log ? Math.log : v => v, ly = Y.log ? Math.log : v => v, ex = X.log ? Math.exp : v => v;
  const px = v => m.l + (lx(v) - lx(x0)) / (lx(x1) - lx(x0)) * (W - m.l - m.r), py = v => H - m.b - (ly(v) - ly(y0)) / (ly(y1) - ly(y0)) * (H - m.t - m.b), ux = p => ex(lx(x0) + (p - m.l) / (W - m.l - m.r) * (lx(x1) - lx(x0)));
  const full = () => { let a = Infinity, b = -Infinity; for (const s of S) if (!s.quiet || S.length === 1) { const p = s.x[0], q = s.x[s.x.length - 1]; let lo = Math.min(p, q); if (X.log && !(lo > 0)) lo = s.x[1]; a = Math.min(a, lo); b = Math.max(b, p, q); } return [X.lo ?? a, X.hi ?? b]; };
  const span = () => { // y range of what is on screen
    let a = Infinity, b = -Infinity; for (const s of S) if (!hidden.has(s) && !s.loose) for (let i = 0; i < s.x.length; i++) if (s.x[i] >= x0 && s.x[i] <= x1) { const v = s.y[i]; if (Number.isFinite(v) && (!Y.log || v > 0)) { if (v < a) a = v; if (v > b) b = v; } }
    if (!(b >= a)) { a = Y.log ? 0.1 : 0; b = 1; } if (Y.log) { b *= 1.6; a = Math.max(a / 1.4, b / 10 ** (Y.decades || 6)); if (b / a < 10) { const c = Math.sqrt(a * b); a = c / 3.2; b = c * 3.2; } } else { const p = (b - a || Math.abs(b) || 1) * 0.07; a -= p; b += p; } if ((sp.marks || []).length && Y.log) b *= (b / a) ** (26 / Math.max(80, H - 68)); return [Y.lo ?? a, Y.hi ?? b];
  };
  const draw = () => {
    if (box.hidden) return; W = box.clientWidth; H = box.clientHeight; if (W < 40) return; const dpr = Math.min(3, root.devicePixelRatio || 1); for (const c of [cv, ov]) { c.width = W * dpr; c.height = H * dpr; }
    const g = cv.getContext('2d'); g.scale(dpr, dpr); g.font = '500 13px ' + getComputedStyle(box).fontFamily; const ink = VA.color('--soft'), rule = VA.color('--line');
    [x0, x1] = full(); if (G.zoom) { const a = Math.max(x0, G.zoom[0]), b = Math.min(x1, G.zoom[1]); if (b > a) { x0 = a; x1 = b; } } reset.hidden = !G.zoom; if (!(x1 > x0)) x1 = x0 + 1; [y0, y1] = span();
    m = { l: 0, r: 12, t: 24, b: X.hide ? 12 : 44 }; const yt = Y.ticks || (Y.log ? logTicks(y0, y1, H - 60, 22, 26) : linTicks(y0, y1, Math.max(2.5, (H - m.t - m.b) / 40))); m.l = Math.max(...yt.map(v => g.measureText((Y.fmt || tickText)(v)).width), 34) + 10;
    g.fillStyle = ink; g.textAlign = 'left'; g.textBaseline = 'top'; g.fillText(Y.label, 0, 0); g.lineWidth = 1; g.strokeStyle = rule; g.textBaseline = 'middle'; g.textAlign = 'right';
    for (const v of yt) { const y = Math.round(py(v)) + .5; g.beginPath(); g.moveTo(m.l, y); g.lineTo(W - m.r, y); g.stroke(); g.fillText((Y.fmt || tickText)(v), m.l - 8, y); }
    const xt = X.log ? logTicks(x0, x1, W - m.l, 44, 34) : linTicks(x0, x1, (W - m.l) / 80); g.textAlign = 'center'; g.textBaseline = 'top'; let lastX = -99;
    for (const v of xt) { const x = Math.round(px(v)) + .5; g.beginPath(); g.moveTo(x, m.t); g.lineTo(x, H - m.b); g.stroke(); if (!X.hide) { const t = X.log && v >= 1000 ? +(v / 1000).toPrecision(4) + 'k' : tickText(v), w = g.measureText(t).width, at = Math.min(W - w / 2, Math.max(x, w / 2)); if (at - w / 2 > lastX + 8) { g.fillText(t, at, H - m.b + 7); lastX = at + w / 2; } } }
    if (!X.hide) { g.textAlign = 'right'; g.fillText(X.label, W - m.r, H - 17); }
    g.save(); g.beginPath(); g.rect(m.l, m.t - 2, W - m.l - m.r, H - m.t - m.b + 4); g.clip();
    for (const b of sp.bands || []) { g.fillStyle = VA.color(b.color); g.globalAlpha = .14; g.beginPath(); let on = false; const pts = []; for (let i = 0; i < b.x.length; i++) if (b.lo[i] > 0 || !Y.log) if (Number.isFinite(b.lo[i]) && Number.isFinite(b.hi[i])) pts.push(i); for (const i of pts) { const q = [px(b.x[i]), py(b.hi[i])]; on ? g.lineTo(...q) : g.moveTo(...q); on = true; } for (const i of pts.reverse()) g.lineTo(px(b.x[i]), py(Math.max(b.lo[i], Y.log ? y0 / 10 : -Infinity))); g.fill(); g.globalAlpha = 1; }
    for (const l of sp.lines || []) { if (l.y < y0 || l.y > y1) continue; const y = py(l.y); g.strokeStyle = ink; g.setLineDash([6, 4]); g.lineWidth = 1.5; g.beginPath(); g.moveTo(m.l, y); g.lineTo(W - m.r, y); g.stroke(); g.setLineDash([]); g.fillStyle = ink; g.textAlign = 'right'; g.textBaseline = 'bottom'; g.fillText(l.name, W - m.r - 4, y - 3); }
    for (const s of S) { if (hidden.has(s)) continue; g.strokeStyle = VA.color(s.color); g.lineWidth = s.w || (s.dash ? 1.5 : 2); g.lineJoin = g.lineCap = 'round'; g.setLineDash(s.dash ? [6, 4] : []); path(g, s); g.setLineDash([]); if (s.dots && s.x.length < 60) for (let i = 0; i < s.x.length; i++) if (Number.isFinite(s.y[i])) { g.beginPath(); g.arc(px(s.x[i]), py(s.y[i]), 4.5, 0, 7); g.fillStyle = VA.color(s.color); g.fill(); g.lineWidth = 2; g.strokeStyle = VA.color('--bg'); g.stroke(); g.strokeStyle = VA.color(s.color); } }
    let lastM = []; for (const k of (sp.marks || []).filter(k => k.x >= x0 && k.x <= x1)) { const x = px(k.x), w = g.measureText(k.name).width; g.strokeStyle = ink; g.lineWidth = 1; g.beginPath(); g.moveTo(x, m.t + 18); g.lineTo(x, H - m.b); g.globalAlpha = .55; g.stroke(); g.globalAlpha = 1; const a = Math.min(W - m.r - w, Math.max(m.l + 2, x - w / 2)); if (lastM.some(([p, q]) => a < q + 6 && a + w > p - 6)) continue; lastM.push([a, a + w]); g.fillStyle = VA.color('--bg'); g.fillRect(a - 3, m.t, w + 6, 17); g.fillStyle = VA.color('--ink'); g.textAlign = 'left'; g.textBaseline = 'top'; g.fillText(k.name, a, m.t + 1); }
    g.restore(); cursor();
  };
  /* one column of pixels keeps its first, lowest, highest and last sample, so no peak is lost */
  const path = (g, s) => {
    const { x, y } = s; g.beginPath(); let pen = false, col = null, lo, hi, last, prev = NaN; const flush = () => { if (col === null) return; if (hi - lo > .5) { g.lineTo(col, lo); g.lineTo(col, hi); } g.lineTo(col, last); };
    for (let i = 0; i < x.length; i++) { const a = x[i]; if ((a < x0 && x[i + 1] < x0) || (a > x1 && x[i - 1] > x1)) continue; const v = y[i]; if (!Number.isFinite(v) || (X.log && !(a > 0)) || (Y.log && !(v > 0) && !(s.floor))) { flush(); col = null; pen = false; continue; } if (Y.wrap && Math.abs(v - prev) > 180) { flush(); col = null; pen = false; } prev = v; const q = py(Y.log ? Math.max(v, y0 * 1e-3) : v), p = Math.round(px(a) * 2) / 2;
      if (!pen) { g.moveTo(p, q); pen = true; col = p; lo = hi = last = q; continue; } if (p !== col) { flush(); col = p; lo = hi = q; g.lineTo(p, q); } if (q < lo) lo = q; if (q > hi) hi = q; last = q; }
    flush(); g.stroke();
  };
  const cursor = src => {
    const g = ov.getContext('2d'), dpr = ov.width / (W || 1); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H); const at = G.at; const show = src === api || hover; if (at === null || at < x0 || at > x1) { tip.hidden = true; return; }
    const x = px(at); g.strokeStyle = VA.color('--ink'); g.lineWidth = 1; g.beginPath(); g.moveTo(x, m.t + ((sp.marks || []).length ? 18 : 0)); g.lineTo(x, H - m.b); g.stroke(); const rows = [];
    for (const s of S) { if (hidden.has(s)) continue; const i = nearest(s.x, at); if (i < 0) continue; const v = s.y[i]; rows.push([s, v]); if (Number.isFinite(v) && v >= y0 && v <= y1 && !s.dash) { g.beginPath(); g.arc(px(s.x[i]), py(v), 4, 0, 7); g.fillStyle = VA.color(s.color); g.fill(); g.lineWidth = 2; g.strokeStyle = VA.color('--bg'); g.stroke(); } }
    if (drag && drag.to !== undefined) { g.fillStyle = VA.color('--ink'); g.globalAlpha = .12; g.fillRect(Math.min(drag.from, drag.to), m.t, Math.abs(drag.to - drag.from), H - m.t - m.b); g.globalAlpha = 1; }
    tip.hidden = !show; if (!show) return; tip.replaceChildren($('b', '', (X.fmt || (v => VA.analyze.fx(v, 4) + (X.unit ? ' ' + X.unit : '')))(at))); for (const [s, v] of rows.slice(0, 14)) { const r = $('div'), i = $('i', s.dash ? 'dash' : ''); i.style.setProperty('--c', `var(${s.color})`); r.append(i, $('span', '', s.name), $('strong', '', Number.isFinite(v) ? (Y.tip || (v => VA.analyze.fx(v, 3) + (Y.unit ? ' ' + Y.unit : '')))(v) : '–')); tip.append(r); }
    const tw = tip.offsetWidth; tip.style.left = (x + 14 + tw > W ? Math.max(0, x - tw - 14) : x + 14) + 'px'; tip.style.top = m.t + 4 + 'px';
  };
  const where = e => { const r = box.getBoundingClientRect(); return Math.min(W - m.r, Math.max(m.l, e.clientX - r.left)); };
  box.onpointerdown = e => { if (e.button) return; hover = true; if (e.pointerType === 'mouse') { drag = { from: where(e) }; box.setPointerCapture(e.pointerId); } G.set(ux(where(e)), api); };
  box.onpointermove = e => { hover = true; const p = where(e); if (drag && Math.abs(p - drag.from) > 6) drag.to = p; G.set(ux(p), api); };
  box.onpointerup = () => { const d = drag; drag = null; if (d && d.to !== undefined) G.range([ux(d.from), ux(d.to)].sort((a, b) => a - b)); else cursor(api); };
  box.onpointerleave = () => { if (drag) return; hover = false; cursor(); }; box.onpointercancel = () => { drag = null; hover = false; cursor(); };
  box.ondblclick = () => G.range(null);
  box.onblur = () => { hover = false; cursor(); };
  box.onkeydown = e => { const k = e.key, step = e.shiftKey ? 40 : 6; if (k === 'ArrowLeft' || k === 'ArrowRight') { e.preventDefault(); hover = true; const p = G.at === null ? (m.l + W) / 2 : px(G.at); G.set(ux(Math.min(W - m.r, Math.max(m.l, p + (k === 'ArrowLeft' ? -step : step)))), api); live.textContent = tip.textContent; } else if (k === '+' || k === '=' || k === '-') { e.preventDefault(); const c = lx(G.at ?? ex((lx(x0) + lx(x1)) / 2)), f = k === '-' ? 2 : .5, z = [ex(c - (c - lx(x0)) * f), ex(c + (lx(x1) - c) * f)], a = full(); G.range(z[0] <= a[0] && z[1] >= a[1] ? null : z); } else if (k === 'Escape') { hover = false; cursor(); } };
  const xName = X.label, name = s => s.name + (Y.unit ? ` (${Y.unit})` : '');
  const csv = () => { const q = v => /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v, lead = /^[=+\-@]/, safe = v => q(lead.test(v) ? "'" + v : v), blocks = []; for (const s of S) { const b = blocks.find(b => b.x === s.x || (b.x.length === s.x.length && b.x[5] === s.x[5] && b.x[b.x.length - 1] === s.x[s.x.length - 1])); b ? b.s.push(s) : blocks.push({ x: s.x, s: [s] }); } const n = Math.max(...blocks.map(b => b.x.length)), out = [blocks.map(b => [xName, ...b.s.map(name)].map(safe).join(',')).join(',')]; for (let i = 0; i < n; i++) out.push(blocks.map(b => i < b.x.length ? [b.x[i], ...b.s.map(s => Number.isFinite(s.y[i]) ? s.y[i] : '')].join(',') : ','.repeat(b.s.length)).join(',')); return out.join('\n'); };
  const fillTable = () => { const t = $('table'), h = t.createTHead().insertRow(), use = S.filter(s => !hidden.has(s)), b = t.createTBody(); for (const n of [xName, ...use.map(name)]) h.append($('th', '', n)); const [a, z] = [x0, x1], n = 40; for (let i = 0; i <= n; i++) { const v = ex(lx(a) + (lx(z) - lx(a)) * i / n), r = b.insertRow(); let first = true; for (const s of use) { const k = nearest(s.x, v); if (first) { r.insertCell().textContent = VA.analyze.fx(s.x[k], 4); r.cells[0].className = 'name'; first = false; } r.insertCell().textContent = VA.analyze.fx(s.y[k], 4); } } table.replaceChildren(t, $('p', 'sub', 'About 40 rows across the range on screen. CSV holds every point.')); };
  const ro = new ResizeObserver(() => draw()); ro.observe(box);
  const api = { draw, cursor, stop() { ro.disconnect(); }, fig }; G.charts.add(api); draw(); return api;
};
/* redraw when the theme changes */
const again = () => { for (const g of Object.values(groups)) for (const c of g.charts) c.draw(); };
if (root.matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener('change', again);
new MutationObserver(again).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
if (document.fonts) document.fonts.ready.then(again);
})(globalThis);

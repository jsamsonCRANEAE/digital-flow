import type { Project } from '../types';
import { getPart } from '../catalog';
import { DUCT_W, frame } from '../scene/geometry';

/** Shop drawings, in millimetres, on white paper. Dimensions run from the centre lines, so a door a little smaller than the box does not shift them. */
export interface View { w: number; h: number; body: string }
export interface Hole { id: string; what: string; x: number; y: number; dia: string }
const esc = (s: string) => s.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`), IN = 25.4, inch = (mm: number) => (mm / IN).toFixed(2), n = (v: number) => +v.toFixed(1);
const T = (x: number, y: number, s: string, o: { size?: number; rot?: boolean; a?: string; b?: boolean; c?: string } = {}) => `<text x="${n(x)}" y="${n(y)}" font-size="${o.size ?? 13}" text-anchor="${o.a ?? 'middle'}"${o.b ? ' font-weight="600"' : ''} fill="${o.c ?? '#101214'}"${o.rot ? ` transform="rotate(-90 ${n(x)} ${n(y)})"` : ''} dominant-baseline="central">${esc(s)}</text>`;
const R = (x: number, y: number, w: number, h: number, a: string) => `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" ${a}/>`, L = (x1: number, y1: number, x2: number, y2: number, a = 'stroke="#101214" stroke-width="0.8"') => `<line x1="${n(x1)}" y1="${n(y1)}" x2="${n(x2)}" y2="${n(y2)}" ${a}/>`;
const CL = 'stroke="#1f5fbf" stroke-width="0.7" stroke-dasharray="14 4 3 4"', M = { l: 96, r: 34, t: 54, b: 62 };
/** Horizontal and vertical overall dimensions. */
const overall = (w: number, h: number) => `${L(0, h + 26, w, h + 26)}${L(0, h + 8, 0, h + 34)}${L(w, h + 8, w, h + 34)}${T(w / 2, h + 44, `${inch(w)} in (${w.toFixed(0)} mm)`)}`;
const CAT: Record<string, string> = { plc: '#dbe7f6', crio: '#dbe7f6', cmod: '#dbe7f6', dinssr: '#fbe3d6', psu: '#e4efdc', safety: '#fdf0c4', strip: '#eceff1', gnd: '#d7ecd9' };

/** The backplate as the person drilling it sees it: rails and ducts dimensioned from the horizontal centre line. */
export function plateView(pr: Project): View {
  const f = frame(pr), X = (x: number) => x + f.iw / 2, Y = (y: number) => f.ih / 2 - y; let s = R(0, 0, f.iw, f.ih, 'fill="#fff" stroke="#101214" stroke-width="1.6"');
  const duct = 'fill="#f1f3f4" stroke="#8b949c" stroke-width="0.8"';
  for (const y of f.ducts) s += R(X(-(f.iw - 2 * DUCT_W - 8) / 2), Y(y) - DUCT_W / 2, f.iw - 2 * DUCT_W - 8, DUCT_W, duct);
  for (const e of [-1, 1]) s += R(X(e * f.vx) - DUCT_W / 2, 5, DUCT_W, f.ih - 10, duct);
  const rl = f.iw - 2 * (DUCT_W + 10); for (const y of f.rails) s += R(X(-rl / 2), Y(y) - 17.5, rl, 35, 'fill="#fafbfb" stroke="#8b949c" stroke-width="0.8"') + L(X(-rl / 2) - 4, Y(y), X(rl / 2) + 4, Y(y), CL);
  for (const d of pr.devs.filter(x => x.zone === 'panel')) {
    const p = getPart(d.part); let x = d.x, y = d.y;
    if (d.parent) { if (p.look === 'cmod') continue; const h = pr.devs.find(q => q.id === d.parent)!, sib = pr.devs.filter(q => q.parent === h.id && q.slot! < d.slot!); x = h.x + getPart(h.part).size[0] / 2 + sib.reduce((a, q) => a + getPart(q.part).size[0], 0) + p.size[0] / 2; y = h.y; }
    const [w, h] = p.size, rot = w < d.id.length * 7.6 + 3; s += R(X(x) - w / 2, Y(y) - h / 2, w, h, `fill="${CAT[p.look] ?? '#fff'}" stroke="#101214" stroke-width="0.9"`) + T(X(x), Y(y), d.id, { rot, b: true, size: rot && w < 9 ? 7 : 12 });
  }
  // Rail heights, measured from the centre of the plate.
  s += L(-12, f.ih / 2, f.iw + 12, f.ih / 2, CL); for (const y of f.rails) s += L(-8, Y(y), -20, Y(y)) + T(-24, Y(y), `${y >= 0 ? '+' : '-'}${inch(Math.abs(y))}`, { a: 'end' });
  s += T(-24, f.ih / 2 + (f.rails.some(y => Math.abs(y) < 12) ? 14 : 0), '0', { a: 'end', c: '#1f5fbf' }) + T(-90, -34, 'Backplate, from the front. Rail heights are inches above or below its centre.', { a: 'start', b: true, size: 14 }) + T(-90, -16, `Rails ${inch(rl)} in long, 35 mm. Duct 1 in wide.`, { a: 'start' });
  return { w: f.iw, h: f.ih, body: s + overall(f.iw, f.ih) };
}
export function holes(pr: Project): Hole[] {
  const out: Hole[] = pr.devs.filter(d => d.zone === 'door').map(d => ({ id: d.id, what: d.desc ?? getPart(d.part).name, x: d.x, y: d.y, dia: '22 mm' }));
  for (const d of pr.devs) if (getPart(d.part).look === 'disc') out.push({ id: d.id, what: 'Disconnect handle, centred on the shaft', x: d.x, y: d.y, dia: 'Use the template with the handle' });
  return out.sort((a, b) => b.y - a.y || a.x - b.x);
}
export function doorView(pr: Project): View {
  const f = frame(pr), X = (x: number) => x + f.w / 2, Y = (y: number) => f.h / 2 - y, hs = holes(pr); let s = R(0, 0, f.w, f.h, 'fill="#fff" stroke="#101214" stroke-width="1.6"') + L(X(0), -5, X(0), f.h + 12, CL) + L(-12, Y(0), f.w + 12, Y(0), CL);
  for (const h of hs) { const disc = !h.dia.startsWith('2'), r = disc ? 32 : 11, cap = getPart(pr.devs.find(d => d.id === h.id)!.part).size[0] / 2; if (!disc) s += `<circle cx="${n(X(h.x))}" cy="${n(Y(h.y))}" r="${n(cap)}" fill="none" stroke="#8b949c" stroke-width="0.7" stroke-dasharray="3 2"/>`; s += `<circle cx="${n(X(h.x))}" cy="${n(Y(h.y))}" r="${r}" fill="${disc ? 'none' : '#fff'}" stroke="#101214" stroke-width="1.1"${disc ? ' stroke-dasharray="5 3"' : ''}/>${L(X(h.x) - r - 4, Y(h.y), X(h.x) + r + 4, Y(h.y), 'stroke="#101214" stroke-width="0.5"')}${L(X(h.x), Y(h.y) - r - 4, X(h.x), Y(h.y) + r + 4, 'stroke="#101214" stroke-width="0.5"')}${T(X(h.x), Y(h.y) + Math.max(r, disc ? 0 : cap) + 10, h.id, { b: true })}`; }
  s += T(-90, -34, 'Door, from the front. Hinge on the left.', { a: 'start', b: true, size: 14 }) + T(-90, -16, hs.length ? 'Solid circles are holes; dashed ones are the caps. Positions are in the table.' : 'Nothing is mounted in this door.', { a: 'start' });
  return { w: f.w, h: f.h, body: s + overall(f.w, f.h) };
}
export const svg = (v: View) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-M.l} ${-M.t} ${n(v.w + M.l + M.r)} ${n(v.h + M.t + M.b)}" font-family="Inter,Arial,sans-serif">${R(-M.l, -M.t, v.w + M.l + M.r, v.h + M.t + M.b, 'fill="#fff"')}${v.body}</svg>`;

/** One printable sheet: plate, door and the hole table, at true size in millimetres. */
export function sheet(pr: Project): string {
  const a = plateView(pr), b = doorView(pr), hs = holes(pr), e = getPart(pr.enclosure.part), top = 70, W = a.w + b.w + 2 * (M.l + M.r) + 330, H = Math.max(Math.max(a.h, b.h) + M.t + M.b + top, 200 + hs.length * 20), bx = M.l + a.w + M.r + M.l, tx = bx + b.w + M.r + 20;
  let s = T(20, 28, pr.name, { a: 'start', b: true, size: 20 }) + T(20, 52, `${e.mfr} ${e.mpn}, ${e.name}. Simulated design: check every dimension against the parts in your hand before you drill.`, { a: 'start', size: 14 });
  s += `<g transform="translate(${M.l} ${top + M.t})">${a.body}</g><g transform="translate(${bx} ${top + M.t})">${b.body}</g>` + T(tx, top + 20, 'Door holes, inches from the door centre', { a: 'start', b: true, size: 14 });
  const cols = [0, 48, 108, 168]; ['Part', 'Across', 'Up', 'Hole'].forEach((c, i) => (s += T(tx + cols[i], top + 44, c, { a: 'start', c: '#555d65' })));
  hs.forEach((h, i) => [h.id, inch(h.x), inch(h.y), h.dia.startsWith('2') ? h.dia : 'handle template'].forEach((c, k) => (s += T(tx + cols[k], top + 64 + i * 20, c, { a: 'start', b: !k }))));
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W.toFixed(0)}mm" height="${H.toFixed(0)}mm" viewBox="0 0 ${n(W)} ${n(H)}" font-family="Inter,Arial,sans-serif">${R(0, 0, W, H, 'fill="#fff"')}${s}</svg>`;
}

/** The same geometry as DXF (R12, millimetres) for a laser, a punch or CAD. The door sits to the right of the plate; each has its centre marked. */
export function dxf(pr: Project): string {
  const f = frame(pr), out: string[] = [], g = (...p: (string | number)[]) => { for (let i = 0; i < p.length; i += 2) out.push(String(p[i]), typeof p[i + 1] === 'number' ? (p[i + 1] as number).toFixed(3) : String(p[i + 1])); };
  const layers: [string, number][] = [['PLATE', 7], ['RAIL', 5], ['DUCT', 8], ['PARTS', 3], ['DOOR', 7], ['HOLES', 1], ['HANDLE', 6], ['CENTRE', 4], ['TEXT', 2]];
  g(0, 'SECTION', 2, 'HEADER', 9, '$ACADVER', 1, 'AC1009', 0, 'ENDSEC', 0, 'SECTION', 2, 'TABLES', 0, 'TABLE', 2, 'LAYER', 70, String(layers.length)); for (const [n, c] of layers) g(0, 'LAYER', 2, n, 70, '0', 62, String(c), 6, 'CONTINUOUS'); g(0, 'ENDTAB', 0, 'ENDSEC', 0, 'SECTION', 2, 'ENTITIES');
  const line = (l: string, x1: number, y1: number, x2: number, y2: number) => g(0, 'LINE', 8, l, 10, x1, 20, y1, 30, 0, 11, x2, 21, y2, 31, 0), rect = (l: string, x: number, y: number, w: number, h: number) => { const [a, b, c, d] = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; line(l, a, b, c, b); line(l, c, b, c, d); line(l, c, d, a, d); line(l, a, d, a, b); };
  const text = (x: number, y: number, s: string, h = 8) => g(0, 'TEXT', 8, 'TEXT', 10, x, 20, y, 30, 0, 40, h, 1, s.replace(/[^\x20-\x7e]/g, '')), cross = (x: number, y: number) => { line('CENTRE', x - 12, y, x + 12, y); line('CENTRE', x, y - 12, x, y + 12); };
  rect('PLATE', 0, 0, f.iw, f.ih); cross(0, 0); for (const y of f.rails) rect('RAIL', 0, y, f.iw - 2 * (DUCT_W + 10), 35); for (const y of f.ducts) rect('DUCT', 0, y, f.iw - 2 * DUCT_W - 8, DUCT_W); for (const e of [-1, 1]) rect('DUCT', e * f.vx, 0, DUCT_W, f.ih - 10);
  for (const d of pr.devs) if (d.zone === 'panel' && !d.parent) { const [w, h] = getPart(d.part).size; rect('PARTS', d.x, d.y, w, h); text(d.x - w / 2 + 1, d.y, d.id, Math.min(8, w / 3)); }
  const ox = f.iw / 2 + 100 + f.w / 2; rect('DOOR', ox, 0, f.w, f.h); cross(ox, 0);
  for (const h of holes(pr)) { const cut = h.dia.startsWith('2'); g(0, 'CIRCLE', 8, cut ? 'HOLES' : 'HANDLE', 10, ox + h.x, 20, h.y, 30, 0, 40, cut ? 11 : 32); text(ox + h.x + 14, h.y - 22, h.id); }
  text(-f.iw / 2, f.ih / 2 + 14, `BACKPLATE ${getPart(pr.enclosure.part).mpn}`, 10); text(ox - f.w / 2, f.h / 2 + 14, 'DOOR FROM THE FRONT, HINGE LEFT. MM. CHECK BEFORE CUTTING.', 10); g(0, 'ENDSEC', 0, 'EOF'); return out.join('\r\n') + '\r\n';
}

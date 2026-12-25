import { tell } from './tell';
import type { Project } from '../types';
import { fullName, getPart } from '../catalog';
import { AWG, COLORS } from '../engine/wiredata';
import { newSim, describeStep, type FmeaRow, type TestResult } from '../engine/runner';
import { PROV } from '../catalog/editable';
import { NOT_COVERED, type Review } from '../engine/review';
import { wireLength } from '../scene/geometry';

/** What the Windows program offers the page. Absent in a browser. */
export interface Shell { list(): Promise<{ name: string; size: number; at: number }[]>; read(name: string): Promise<Uint8Array>; save(name: string, data: Uint8Array): Promise<{ name: string; folder: string }>; folder(): Promise<unknown>; full(): Promise<void>; quit(): Promise<void>; linkState(): Promise<Link>; linkStart(open: boolean): Promise<Link>; linkStop(): Promise<Link> }
export interface Link { on: boolean; open?: boolean; trouble?: string }
declare global { interface Window { dryrunApp?: Shell; claude?: { use(n: string): Promise<any>; hot?: { snapshot?(f: () => unknown): void; ready?(f: (d: any) => void): void } } } }
/** Offers a file. Resolves to the text itself when the host will not save files, so the UI can show it to copy. */
export async function saveFile(name: string, data: string | Blob, type = 'text/plain'): Promise<string | null> {
  const blob = typeof data === 'string' ? new Blob([data], { type }) : data;
  if (window.dryrunApp) { try { const r = await window.dryrunApp.save(name, new Uint8Array(await blob.arrayBuffer())); tell(`Saved ${r.name} in ${r.folder}`); } catch (e) { tell(`That could not be saved: ${(e as Error).message.replace(/^Error invoking remote method '[^']*': (Error: )?/, '')}`); } return null; }
  if (window.claude?.use) { const d = await window.claude.use('downloads').catch(() => null); if (!d) return typeof data === 'string' ? data : 'Files cannot be saved from this view. Take a screenshot instead.'; try { await d.save({ filename: name, data: blob }); } catch { /* declined */ } return null; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); return null;
}
const q = (v: unknown) => { const s = String(v ?? ''); return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : /^[=+\-@]/.test(s) && Number.isNaN(+s) ? `'${s}` : s; };
export const csv = (rows: unknown[][]) => rows.map(r => r.map(q).join(',')).join('\r\n');
export const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export function bom(pr: Project) {
  const m = new Map<string, { qty: number; refs: string[]; p: ReturnType<typeof getPart> }>(); for (const id of [pr.enclosure.part, ...pr.devs.map(d => d.part)]) { const p = getPart(id); if (p.model === 'mains') continue; const r = m.get(id) ?? { qty: 0, refs: [], p }; r.qty++; m.set(id, r); }
  for (const d of pr.devs) m.get(d.part)?.refs.push(d.id); return [...m.values()];
}
export const wireCsv = (pr: Project) => csv([['Wire', 'From', 'To', 'AWG', 'Color', 'Length m', 'Ampacity A'], ...pr.wires.map(w => [w.id, w.a, w.b, w.awg, COLORS[w.color]?.name ?? w.color, (w.len ?? wireLength(pr, w)).toFixed(2), AWG[w.awg].amps])]);
export function ioRows(pr: Project) { const s = newSim(pr), out: { ctrl: string; tag: string; term: string; dir: string; to: string; desc: string }[] = []; for (const c of s.controllers) for (const x of c.channels) { const t = `${x.p.m.dev.id}:${(x.p.s as any).a}`, ws = pr.wires.filter(w => w.a === t || w.b === t); if (!ws.length) continue; const to = ws.map(w => (w.a === t ? w.b : w.a)), d = pr.devs.find(q => q.id === to[0].split(':')[0]); out.push({ ctrl: c.dev.id, tag: x.tag, term: t, dir: x.p.isOut ? 'Output' : 'Input', to: to.join(' '), desc: d?.desc ?? '' }); } return out; }
export const ioCsv = (pr: Project) => csv([['Controller', 'Channel', 'Terminal', 'Direction', 'Wired to', 'Description'], ...ioRows(pr).map(r => [r.ctrl, r.tag, r.term, r.dir, r.to, r.desc])]);

const h = (s: unknown) => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
export function reportHtml(pr: Project, rv: Review | null, tests: TestResult[], fmea: FmeaRow[] | null, shot: string | null) {
  const now = new Date(), sev = { error: 'Error', warn: 'Warning', info: 'Note' }, bad = tests.filter(t => !t.pass).length, verdict = { dangerous: 'Dangerous', 'safe-trip': 'Fails safe', safe: 'Safe, detected', 'no-effect': 'Safe, not detected', 'setup-failed': 'Not evaluated' };
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${h(pr.name)}: dry-run report</title><style>body{font:14px/1.5 Inter,Arial,sans-serif;color:#111;max-width:900px;margin:32px auto;padding:0 20px}h1{font-size:28px;margin:0}h2{font-size:18px;margin:32px 0 8px;border-bottom:2px solid #111;padding-bottom:4px}table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:5px 8px 5px 0;border-bottom:1px solid #ddd}img{width:100%;margin:16px 0}.b{color:#b3140f;font-weight:700}.g{color:#006c10;font-weight:700}small{color:#555}tr{break-inside:avoid}</style></head><body>
<h1>${h(pr.name)}</h1><p>${h(pr.desc)}</p><p><small>Dry-run report, ${h(now.toLocaleString())}. Supply ${pr.supply.vll} V ${pr.supply.hz} Hz, ${pr.supply.isc} A available fault current, ${pr.ambient} °C ambient.</small></p>${shot ? `<img alt="Panel layout" src="${shot}">` : ''}
<p><b>This is a simulation.</b> It does not replace inspection, a risk assessment or testing on the real panel by a qualified person.</p>
<h2>Dry-run tests: ${tests.length ? `${tests.length - bad} of ${tests.length} passed` : 'not run'}</h2>${tests.map(t => `<h3>${h(t.name)}: <span class="${t.pass ? 'g' : 'b'}">${t.pass ? 'Pass' : 'Fail'}</span></h3><table><tr><th>Time</th><th>Step</th><th>Result</th></tr>${t.steps.map(s => `<tr><td>${s.t.toFixed(2)} s</td><td>${h(describeStep(s.step))}</td><td class="${s.ok === false ? 'b' : ''}">${s.ok === null ? '' : s.ok ? 'Pass' : 'Fail'} ${h(s.msg)}</td></tr>`).join('')}</table>`).join('')}
<h2>Design review</h2>${rv ? `<p>${rv.thermal.watts.toFixed(0)} W inside; enclosure settles at ${rv.thermal.tEnc.toFixed(0)} °C against a ${rv.thermal.limit} °C limit set by ${h(rv.thermal.limitedBy)}.</p><table><tr><th>Severity</th><th>Finding</th><th>Action</th></tr>${rv.findings.map(f => `<tr><td class="${f.sev === 'error' ? 'b' : ''}">${sev[f.sev]}</td><td><b>${h(f.title)}</b><br>${h(f.detail)}${f.basis ? `<br><small>${h(f.basis)}</small>` : ''}</td><td>${h(f.fix)}</td></tr>`).join('') || '<tr><td colspan="3">No findings.</td></tr>'}</table><p><small>Not covered: ${NOT_COVERED.map(h).join('; ')}.</small></p>` : '<p>Not run.</p>'}
<h2>Single-fault analysis</h2>${fmea?.length ? `<table><tr><th>Part</th><th>Fault</th><th>Outcome</th><th>Detail</th></tr>${fmea.map(r => `<tr><td>${h(r.target)}</td><td>${h(r.label)}</td><td class="${r.verdict === 'dangerous' ? 'b' : ''}">${verdict[r.verdict]}</td><td>${h(r.effect)}</td></tr>`).join('')}</table>` : '<p>Not run.</p>'}
<h2>I/O list</h2><table><tr><th>Channel</th><th>Terminal</th><th>Direction</th><th>Wired to</th><th>Description</th></tr>${ioRows(pr).map(r => `<tr><td>${h(r.ctrl)} ${h(r.tag)}</td><td>${h(r.term)}</td><td>${r.dir}</td><td>${h(r.to)}</td><td>${h(r.desc)}</td></tr>`).join('')}</table>
<h2>Wire list</h2><table><tr><th>Wire</th><th>From</th><th>To</th><th>Size and colour</th><th>Length</th></tr>${pr.wires.map(w => `<tr><td>${h(w.id)}</td><td>${h(w.a)}</td><td>${h(w.b)}</td><td>${w.awg} AWG ${h(COLORS[w.color]?.name)}</td><td>${(w.len ?? wireLength(pr, w)).toFixed(2)} m</td></tr>`).join('')}</table>
<h2>Parts</h2><table><tr><th>Qty</th><th>Part</th><th>References</th><th>Data</th></tr>${bom(pr).map(r => `<tr><td>${r.qty}</td><td>${h(fullName(r.p))}<br><small>${h(r.p.name)}</small></td><td>${h(r.refs.join(' '))}</td><td>${PROV[r.p.prov]}</td></tr>`).join('')}</table></body></html>`;
}

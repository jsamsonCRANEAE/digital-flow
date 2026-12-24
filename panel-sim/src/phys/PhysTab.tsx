import { useEffect, useMemo, useRef, useState } from 'react';
import { getPart } from '../catalog';
import type { RigDef } from '../types';
import { app, useApp, useLive } from '../ui/store';
import { Field, Icon, Num, offer, Seg, Txt } from '../ui/bits';
import { csv, slug } from '../ui/exports';
import { blocked } from './engine';
import { byHand, RIGS, suggest, type Kind, type Rig } from './rig';
import { phys, usePhys } from './state';
import { defaults, fromPanel, WAVES, type Curves, type WaveKind } from './wave-specs';
import { SAMPLES } from './samples';
import { fmt, Lanes } from './Lanes';
import { say } from '../scene/machines';
import lib from './lib.mo?raw';
import './phys.css';

const MB = (b: number) => (b / 1e6).toFixed(0);
const Bar = ({ what }: { what: string }) => { const s = usePhys(); return <div className="load" role="status"><span>{what}{s.total ? `, ${MB(s.got)} of ${MB(s.total)} MB` : ''}</span><progress max={s.total || 1} value={s.total ? s.got : undefined} /></div>; };

export function PhysTab() {
  const s = usePhys();
  return <div className="phys"><div className="row bar wrap"><Seg label="Physics page" v={s.page} set={v => phys.set({ page: v })} opts={[['machines', 'Machines'], ['waves', 'Waveforms'], ['own', 'Your own model']]} />
    {s.page === 'machines' && s.phase === 'on' && <><button type="button" onClick={() => app.scene?.preset('machines')}>See them all</button><Tests /><button type="button" className="right" onClick={() => phys.off()}>Switch the physics off</button></>}</div>
    {s.page === 'machines' ? <Machines /> : s.page === 'waves' ? <Waves /> : <Own />}</div>;
}

/* ------------------------------------------------------------------ machines */
function Tests() {
  const a = useApp(), can = a.pr.tests.filter(t => !byHand(t, a.rigs, a.pr)), out = a.pr.tests.length - can.length; if (!can.length) return null;
  return <button type="button" disabled={!!a.testing} title={out ? `${out} left out: they set a machine's own sensors by hand, to check the wiring` : undefined} onClick={async () => { app.set({ tab: 'dryrun' }); await app.doTests(can, true); }}>{a.testing ? 'Testing' : `Dry-run ${can.length} ${can.length === 1 ? 'test' : 'tests'} with them`}</button>;
}
function Machines() {
  const s = usePhys(), a = useApp(), no = blocked();
  if (s.phase !== 'on') return <div className="pad start"><h2>Give the panel something real to move</h2>
    <p>A belt with mass, a pump on its curve, air that heats as it is squeezed. The panel drives them and its sensors feel the result. The sums are done by Rumoca, an open-source engine for the Modelica language, and it covers electrical, mechanical, liquid, air and heat in one go.</p>
    {no ? <p className="alarm"><Icon n="bad" s={16} />{no}</p> : s.phase === 'load' ? <Bar what="Fetching the engine" /> : s.phase === 'start' ? <Bar what="Starting the machines" /> : <>{s.phase === 'bad' && <p className="alarm"><Icon n="bad" s={16} />{s.msg}</p>}<button type="button" className="pri" onClick={() => void phys.on()}>Load the engine, 31 MB</button> <small>Your panel is started again so that everything begins at rest.</small></>}
    <p className="muted">Until then the panel uses simple stand-ins for its load, as it always has.</p>
    <Coming /></div>;
  return <div className="pad">{a.rigBad.map(b => <p key={b} className="alarm"><Icon n="bad" s={16} />{b}</p>)}{!a.rigs.length && <p>Nothing on this panel suggests a machine. Add one below, or open the example called Belt, pump and air cylinder.</p>}
    <div className="rigs">{a.rigs.map(d => <Card key={d.id} d={d} />)}</div><Add /></div>;
}
function Coming() { const a = useApp(), r = a.rigs; return r.length ? <p>This panel would get: {r.map(x => `${x.name} (${RIGS[x.kind].name.toLowerCase()})`).join(', ')}.</p> : null; }
function Add() {
  const a = useApp(), fits = (Object.keys(RIGS) as Kind[]).filter(k => RIGS[k].on.every(([, , m, must]) => !must || a.pr.devs.some(d => getPart(d.part).model === m)) && (k !== 'vessel' || a.pr.procs.some(p => p.kind === 'pressure')) && (k !== 'block' || a.pr.procs.some(p => p.kind === 'thermal')));
  const add = (k: Kind) => app.editRigs(r => { let n = 1; while (r.some(x => x.id === `R${n}`)) n++; const on: Record<string, string> = {}; for (const [role, , m, must] of RIGS[k].on) if (must) on[role] = (a.pr.devs.find(d => getPart(d.part).model === m && !r.some(x => Object.values(x.on).includes(d.id))) ?? a.pr.devs.find(d => getPart(d.part).model === m))!.id; const kind = k === 'vessel' ? 'pressure' : 'thermal'; if (k === 'vessel' || k === 'block') on.proc = a.pr.procs.find(p => p.kind === kind)!.id; r.push({ id: `R${n}`, name: RIGS[k].name, kind: k, p: {}, on }); });
  return <div className="row wrap addrig"><span className="muted">Add</span>{fits.map(k => <button key={k} type="button" onClick={() => add(k)}><Icon n="plus" s={15} />{RIGS[k].name}</button>)}{a.pr.rigs && JSON.stringify(a.pr.rigs) !== JSON.stringify(suggest(a.pr, getPart)) && <button type="button" onClick={() => app.editRigs(r => { r.splice(0, r.length, ...suggest(a.pr, getPart)); })}>Back to the suggested set</button>}</div>;
}
function Card({ d }: { d: RigDef }) {
  const a = useApp(), S = RIGS[d.kind], ed = (f: (r: RigDef) => void) => app.editRigs(all => f(all.find(x => x.id === d.id)!)), id = (k: string) => `rig-${d.id}-${k}`;
  const parts = (m: string) => a.pr.devs.filter(x => getPart(x.part).model === m), procs = a.pr.procs.filter(p => p.kind === (d.kind === 'vessel' ? 'pressure' : 'thermal'));
  return <section className="rig"><header className="row"><Txt id={id('name')} label="Machine name" v={d.name} set={v => ed(r => { r.name = v || S.name; })} w="100%" /><button type="button" onClick={() => app.scene?.lookAt(d.id)}>Look</button><button type="button" onClick={() => app.chartRig(d)}>Chart</button><button type="button" className="ic" aria-label={`Remove ${d.name}`} onClick={() => app.editRigs(all => { all.splice(all.findIndex(x => x.id === d.id), 1); })}><Icon n="trash" s={16} /></button></header>
    <Now d={d} /><p className="muted">{S.blurb}</p>
    {S.on.map(([role, label, m, must]) => <Field key={role} l={label} id={id(role)}><select id={id(role)} value={d.on[role] ?? ''} onChange={e => ed(r => { if (e.target.value) r.on[role] = e.target.value; else delete r.on[role]; })}>{!must && <option value="">nothing</option>}{parts(m).map(x => <option key={x.id} value={x.id}>{x.id}, {x.desc ?? getPart(x.part).name}</option>)}</select></Field>)}
    {(d.kind === 'vessel' || d.kind === 'block') && <Field l="Stands for" id={id('proc')}><select id={id('proc')} value={d.on.proc ?? ''} onChange={e => ed(r => { r.on.proc = e.target.value; })}>{procs.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Field>}
    <details><summary>Its figures</summary>{S.figs.map(([k, l, u, def, , lo, hi]) => <Field key={k} l={u ? `${l}, ${u}` : l} id={id(k)}><Num id={id(k)} v={d.p[k] ?? def} min={lo} max={hi} set={v => ed(r => { r.p[k] = v; })} /></Field>)}<p className="muted">{S.typical} Changing a figure starts this machine again from rest.</p></details></section>;
}
function Now({ d }: { d: RigDef }) {
  const a = useLive(), r = a.sim.rigs.get(d.id) as Rig | undefined; if (!r) return <p className="alarm"><Icon n="bad" s={16} />Not running</p>;
  return <dl className="nums">{RIGS[d.kind].outs.map(([k, l, u, dg]) => <div key={k}><dt>{l}</dt><dd>{say(r.out[k] ?? NaN, dg)} <small>{u}</small></dd></div>)}</dl>;
}

/* ----------------------------------------------------------------- waveforms */
const kept: Partial<Record<WaveKind, { f: Record<string, number>; c: Curves | null; old?: Curves | null; was?: Record<string, number> }>> = {};
function Waves() {
  const s = usePhys(), k = s.wave, S = WAVES[k], a = useApp(), [, bump] = useState(0), it = (kept[k] ??= { f: { ...defaults(k) }, c: null }), [err, setErr] = useState(''), no = phys.noWaves(), mine = useMemo(() => fromPanel(k, a.pr, getPart), [k, a.pr]);
  useEffect(() => setErr(''), [k]);
  const go = async () => { setErr(''); try { const r = S.run(it.f), used = { ...it.f }, c = await phys.run({ op: 'wave', model: S.model, params: r.params, tEnd: r.tEnd, dt: r.dt, want: [...S.lanes.map(l => l.key), ...(S.extra ?? [])] }); it.c = c; it.was = used; bump(n => n + 1); } catch (e) { setErr((e as Error).message); } };
  const set = (f: Record<string, number>) => { Object.assign(it.f, f); bump(n => n + 1); }, stale = !!it.c && JSON.stringify(it.was) !== JSON.stringify(it.f);
  return <div className="split rev phy2"><div className="side"><Field l="Look at" id="wv-kind"><select id="wv-kind" value={k} onChange={e => phys.set({ wave: e.target.value as WaveKind })}>{(Object.keys(WAVES) as WaveKind[]).map(x => <option key={x} value={x}>{WAVES[x].name}</option>)}</select></Field><p className="muted">{S.blurb}</p>
    {!!mine.length && <Field l="Figures from" id="wv-from"><select id="wv-from" value="" onChange={e => { const m = mine.find(x => x.id === e.target.value); if (m) set(m.f); }}><option value="">a part on this panel</option>{mine.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select></Field>}
    {S.pick && <Field l={S.pick.label} id="wv-pick"><select id="wv-pick" value={it.f[S.pick.key]} onChange={e => set({ [S.pick!.key]: +e.target.value })}>{S.pick.opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></Field>}
    {S.figs.map(([key, l, u, , lo, hi]) => <Field key={key} l={u ? `${l}, ${u}` : l} id={`wv-${key}`}><Num id={`wv-${key}`} v={it.f[key]} min={lo} max={hi} set={v => set({ [key]: v })} /></Field>)}
    {no ? <p className="alarm"><Icon n="bad" s={16} />{no}</p> : <div className="row"><button type="button" className="pri" disabled={!!s.busy} onClick={() => void go()}>{it.c ? 'Work it out again' : 'Work it out'}</button>{s.busy && <button type="button" onClick={() => phys.halt()}>Stop</button>}</div>}{s.busy && <Bar what={s.busy} />}{err && <p className="alarm"><Icon n="bad" s={16} />{err}</p>}<p className="muted">{S.typical}</p></div>
    <div className="pad">{!it.c ? <p className="muted">{no ? '' : `Set the figures and press Work it out.${s.phase === 'on' ? '' : ' The first time fetches the engine and its solver, 40 MB.'}`}</p> : <div className={stale ? 'stale' : ''}>{stale && <p className="muted">The figures have changed since this was worked out.</p>}
      <dl className="nums tells">{S.tell(it.c, it.was!).map(t => <div key={t.label}><dt>{t.label}</dt><dd>{t.value}</dd>{t.note && <small>{t.note}</small>}</div>)}</dl><Lanes c={it.c} lanes={S.lanes} /><button type="button" onClick={() => save(S.name, it.c!, S.lanes.map(l => l.key))}>Save as CSV</button></div>}</div></div>;
}
const save = (name: string, c: Curves, keys: string[]) => void offer(`${slug(name)}.csv`, csv([['time_s', ...keys], ...c.t.map((t, i) => [t, ...keys.map(k => c.y[k][i])])]), 'text/csv');

/* ------------------------------------------------------------------ your own */
const OWN = 'dryrun.modelica.v1';
const own: { src: string; tEnd: number; c: Curves | null; show: string[]; name: string } = (() => { const s = SAMPLES[0]; try { const q = JSON.parse(localStorage.getItem(OWN) ?? 'null'); if (q?.src) return { src: String(q.src), tEnd: +q.tEnd || 1, c: null, show: [], name: '' }; } catch { /* nothing kept */ } return { src: s.src, tEnd: s.tEnd, c: null, show: s.show, name: '' }; })();
function Own() {
  const s = usePhys(), [, bump] = useState(0), up = () => bump(n => n + 1), [err, setErr] = useState(''), [help, setHelp] = useState(false), no = phys.noWaves(), ta = useRef<HTMLTextAreaElement>(null);
  const put = (f: Partial<typeof own>) => { Object.assign(own, f); try { localStorage.setItem(OWN, JSON.stringify({ src: own.src, tEnd: own.tEnd })); } catch { /* not kept */ } up(); };
  const go = async () => {
    const names = [...own.src.matchAll(/^\s*model\s+(\w+)/gm)].map(m => m[1]), name = names.at(-1); setErr(''); if (!name) return setErr('Write a model first: a line "model Name", and "end Name;" to finish.');
    try { const c = await phys.run({ op: 'own', src: own.src, name, tEnd: own.tEnd }), keys = Object.keys(c.y), moves = (k: string) => c.y[k].some(v => Math.abs(v - c.y[k][0]) > 1e-9), was = own.show.filter(k => k in c.y); own.show = was.length ? was : keys.filter(k => moves(k)).sort((a, b) => a.split('.').length - b.split('.').length).slice(0, 4); own.c = c; own.name = name; up(); }
    catch (e) { setErr((e as Error).message); }
  };
  return <div className="split rev phy2 own"><div className="side"><div className="row wrap"><select aria-label="Start from a sample" value="" onChange={e => { const x = SAMPLES[+e.target.value]; if (x) put({ src: x.src, tEnd: x.tEnd, show: x.show, c: null }); setErr(''); }}><option value="">Start from a sample</option>{SAMPLES.map((x, i) => <option key={x.model} value={i}>{x.name}</option>)}</select></div>
    <textarea ref={ta} id="own-src" aria-label="Modelica model" spellCheck={false} rows={16} value={own.src} onChange={e => put({ src: e.target.value })} />
    <Field l="Run for, s" id="own-t"><Num id="own-t" v={own.tEnd} min={1e-4} max={1e5} set={v => put({ tEnd: v })} /></Field>
    {no ? <p className="alarm"><Icon n="bad" s={16} />{no}</p> : <div className="row"><button type="button" className="pri" disabled={!!s.busy} onClick={() => void go()}>Run it</button>{s.busy && <button type="button" onClick={() => phys.halt()}>Stop</button>}<button type="button" onClick={() => setHelp(!help)} aria-expanded={help}>{help ? 'Hide the library' : 'Show the library'}</button></div>}{s.busy && <Bar what={s.busy} />}{err && <p className="alarm"><Icon n="bad" s={16} />{err}</p>}
    <p className="muted">Modelica describes parts by their equations, and the engine works out which way round to solve them. Use the library's parts by name, such as <code>DryRun.Pipe</code>. Your text stays in this browser. The Modelica Standard Library is not loaded here.</p></div>
    <div className="pad">{help && <pre className="libmo" tabIndex={0}>{lib}</pre>}{!own.c ? !help && <p className="muted">Press Run it to see the curves.</p> : <><div className="chips">{own.show.map(k => <span className="chip" key={k}>{k}<button type="button" aria-label={`Remove ${k}`} onClick={() => { own.show = own.show.filter(x => x !== k); up(); }}><Icon n="x" s={13} /></button></span>)}
      <select aria-label="Add a value" value="" onChange={e => { if (e.target.value && own.show.length < 8) { own.show = [...own.show, e.target.value]; up(); } }}><option value="">Add a value</option>{Object.keys(own.c.y).filter(k => !own.show.includes(k)).map(k => <option key={k} value={k}>{k} (ends at {fmt(own.c!.y[k].at(-1)!)})</option>)}</select></div>
      {!!own.show.length && <Lanes c={own.c} lanes={own.show.map(k => ({ key: k, label: k, unit: '' }))} />}<button type="button" onClick={() => save(own.name, own.c!, Object.keys(own.c!.y))}>Save all as CSV</button></>}</div></div>;
}

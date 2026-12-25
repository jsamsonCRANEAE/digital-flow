import { useEffect, useRef, useState, type ReactNode } from 'react';
import { app, useApp, useLive, type Tab } from './store';
import { PanelScene } from '../scene/scene';
import { getPart, refresh } from '../catalog';
import { AWG, COLORS } from '../engine/wiredata';
import { EXAMPLES } from '../projects';
import { Icon, offer, Seg, TextDialog } from './bits';
import { slug } from './exports';
import { SpaceSwitch, setSpace } from './space';
import { darkNow, Menu } from './shell';
import { isLab, labs, tidy } from '../lab/store';
import { PadButton } from '../pad/Pad';
import { QuietMenu } from '../quiet/Quiet';
import { lighting } from '../rt/light';
import { LightBar } from '../rt/LightBar';
import { quiet } from '../quiet/state';
import { DesignTab, LayoutTab, OrderTab } from './design';
import { DryRun, Faults, Inspector, Library, Log, Operate, ReviewTab, Wiring } from './panels';
import { MeasureTab } from '../build/MeasurePage';
import { firstPanel } from '../bench/jobs';
import { Logic } from './logic';
import { Scope } from './scope';
import { PhysTab } from '../phys/PhysTab';
import { usePhys } from '../phys/state';
import { line } from '../phys/example';

const TABS: [Tab, string, () => ReactNode][] = [['design', 'Design', () => <DesignTab />], ['layout', 'Layout drawing', () => <LayoutTab />], ['logic', 'Logic', () => <Logic />], ['operate', 'Operate', () => <Operate />], ['scope', 'Scope', () => <Scope />], ['physics', 'Physics', () => <PhysTab />], ['review', 'Design check', () => <ReviewTab />], ['dryrun', 'Dry-run tests', () => <DryRun />], ['faults', 'Faults', () => <Faults />], ['wiring', 'Wiring', () => <Wiring />], ['bom', 'Order list', () => <OrderTab />], ['measure', 'Build and measure', () => <MeasureTab />], ['log', 'Events', () => <Log />]];


/** The examples, with the one from the Workbench: small enough to be the first you build for real. */
const SHOWN = [...EXAMPLES.slice(0, 1), { id: 'first', make: firstPanel, blurb: 'One small PLC, two buttons, a lamp, a sensor and a light. The one to build first for real.' }, { id: 'line', make: line, blurb: 'Two motors and an air valve on one CLICK PLC. Made for the Physics tab.' }, ...EXAMPLES.slice(1)];
/** The hosting page fills this in with its Share button; elsewhere it stays empty. */
declare module 'react' { namespace JSX { interface IntrinsicElements { 'claude-share': { children?: never } } } }
function Top() {
  const a = useApp(), file = useRef<HTMLInputElement>(null);
  const load = async (f?: File) => { if (!f) return; try { let p = JSON.parse(await f.text()); if (isLab(p)) { labs.open(tidy(p)); setSpace('lab'); return; } if (p.v !== 1 || !Array.isArray(p.devs) || !Array.isArray(p.wires)) throw new Error('not a DryRun project'); p = refresh(p); p.devs.forEach((d: { part: string }) => getPart(d.part)); getPart(p.enclosure.part); a.open({ procs: [], ladder: {}, diagrams: {}, tests: [], ...p }); a.say(`Opened ${p.name}`); } catch (e) { a.say(`Could not open that file: ${(e as Error).message}`); } };
  return <header className="top"><h1>DryRun</h1><SpaceSwitch /><Menu label={<span className="ell">{a.pr.name}</span>}><button type="button" onClick={() => a.set({ tab: 'design' })}><b>Design a panel for a job</b><small>Say what it runs. Get parts, a box, wiring, a program and tests.</small></button><hr /><p>Open an example</p>{SHOWN.map(x => <button key={x.id} type="button" onClick={() => a.open(x.make(), true)}><b>{x.make().name}</b><small>{x.blurb}</small></button>)}<hr /><button type="button" onClick={() => file.current?.click()}>Open a project file</button><button type="button" onClick={() => offer(`${slug(a.pr.name)}.dryrun.json`, JSON.stringify(a.pr, null, 1), 'application/json')}>Save project file</button><button type="button" onClick={() => { const u = a.scene?.snapshot(); if (u) offer(`${slug(a.pr.name)}.png`, new Blob([Uint8Array.from(atob(u.split(',')[1]), c => c.charCodeAt(0))], { type: 'image/png' })); }}>Save picture</button></Menu><input ref={file} id="open-file" type="file" accept=".json,application/json" hidden onChange={e => { load(e.target.files?.[0]); e.target.value = ''; }} />
    <div className="row"><button type="button" className="ic" aria-label="Undo" disabled={!a.undoS.length} onClick={() => a.undo()}><Icon n="undo" /></button><button type="button" className="ic" aria-label="Redo" disabled={!a.redoS.length} onClick={() => a.redo()}><Icon n="redo" /></button></div><Run /><PadButton /><QuietMenu /><claude-share /></header>;
}
function Run() {
  const a = useLive(), err = a.sim.events.filter(e => e.sev === 'error').length, m = a.pr.devs.some(d => d.part === 'mains');
  return <div className="run">{m && <button type="button" className={`mains ${a.sim.mains.on ? 'live' : ''}`} aria-pressed={a.sim.mains.on} onClick={() => a.mains()}><i />{a.sim.mains.on ? 'Mains on' : 'Mains off'}</button>}<button type="button" className="ic" aria-label={a.running ? 'Pause' : 'Run'} onClick={() => a.set({ running: !a.running })}><Icon n={a.running ? 'pause' : 'play'} /></button><button type="button" className="ic" aria-label="Restart the simulation" onClick={() => { a.restart(); a.setScope(a.scope); a.emit(); }}><Icon n="restart" /></button><select id="speed" aria-label="Simulation speed" value={a.speed} onChange={e => a.set({ speed: +e.target.value })}>{[0.02, 0.1, 1, 2, 5].map(s => <option key={s} value={s}>{s}×</option>)}</select><span className="clock" title={`Running at ${a.actual.toFixed(2)} times real time`}>{a.sim.t.toFixed(1)} s</span>{err > 0 && <button type="button" className="danger" onClick={() => a.set({ tab: 'log' })}><Icon n="bad" s={16} />{err}</button>}</div>;
}

function Meter() {
  const a = useLive(), [p, q] = a.probes; if (a.mode !== 'probe') return null; let main = '- - -', sub = 'Click two terminals', unit = '';
  if (p && q) { if (a.meter === 'ohm') { if (a.sim.mains.on) { main = 'LIVE'; sub = 'Switch the mains off before measuring resistance'; } else { const o = a.sim.ohms(p, q); main = o > 1e6 ? 'OL' : o > 1000 ? (o / 1000).toFixed(2) : o.toFixed(o < 10 ? 2 : 1); unit = o > 1e6 ? '' : o > 1000 ? 'kΩ' : 'Ω'; sub = o < 2 ? 'Continuity' : 'Resistance'; } } else { const v = a.sim.volts(p, q), ac = v.ac > Math.abs(v.dc) && v.ac > 0.5; main = (ac ? v.ac : v.dc).toFixed(Math.abs(ac ? v.ac : v.dc) < 1 ? 3 : 2); unit = ac ? 'V AC' : 'V DC'; sub = ac ? `${v.dc.toFixed(1)} V DC under it` : `${v.ac.toFixed(1)} V AC on it`; } }
  return <div className="meter"><div className="lcd"><b>{main}</b> <span>{unit}</span><small>{sub}</small></div><div className="row"><Seg label="Meter function" v={a.meter} set={v => a.set({ meter: v })} opts={[['v', 'Volts'], ['ohm', 'Ohms']]} /><button type="button" onClick={() => { a.set({ probes: [null, null] }); a.scene?.setProbes([null, null]); }}>Lift</button></div><p><i className="lead r" />{p ?? 'red lead'}<br /><i className="lead k" />{q ?? 'black lead'}</p></div>;
}
function Tip() {
  const a = useLive(), h = a.hover; if (!h) return null; let body: ReactNode = null;
  if (h.kind === 'term') { const [d, t] = h.id.split(':'), D = a.pr.devs.find(x => x.id === d), g = a.pr.devs.find(x => x.part === 'mains'); const v = a.sim.hasTerm(h.id) ? a.sim.volts(h.id, g ? g.id + ':G' : 'ENC:PE') : null; body = <><b>{h.id === 'ENC:PE' ? 'Enclosure ground stud' : `${d} terminal ${(D && getPart(D.part).terms.find(x => x.id === t)?.label) ?? t}`}</b>{v && <span>{v.ac > 2 ? `${v.ac.toFixed(0)} V AC` : `${v.dc.toFixed(1)} V DC`} to ground</span>}<span>{a.pr.wires.filter(w => w.a === h.id || w.b === h.id).map(w => w.id).join(', ') || 'no wire'}</span></>; }
  else if (h.kind === 'wire') { const w = a.pr.wires.find(x => x.id === h.id), x = a.sim.wires.get(h.id); if (!w) return null; body = <><b>{w.id}</b><span>{w.a} to {w.b}</span><span>{w.awg} AWG {COLORS[w.color]?.name}, {(x?.b.irms ?? 0).toFixed(2)} A</span></>; }
  else { const d = a.pr.devs.find(x => x.id === h.id); if (!d) return null; const p = getPart(d.part); body = <><b>{d.id}</b><span>{d.desc ?? p.name}</span><span>{p.mpn}, {(a.sim.models.get(d.id)?.temp ?? 0).toFixed(0)} °C</span></>; }
  return <div className="tip" style={{ left: h.x + 16, top: h.y + 14 }}>{body}</div>;
}
function View() {
  const a = useApp(), el = useRef<HTMLDivElement>(null), [fail, setFail] = useState(false);
  useEffect(() => {
    let s: PanelScene, id = 0; try { s = new PanelScene(el.current!, { onSelect: (k, i) => app.pick(k, i), onAct: (d, v) => app.act(d, v), onWire: (x, y) => app.wire(x, y), onProbe: t => app.probe(t), onMove: (d, x, y) => app.move(d, x, y), onHover: h => { app.hover = h; } }); } catch { setFail(true); const lp = (t: number) => { id = requestAnimationFrame(lp); app.loop(t); }; id = requestAnimationFrame(lp); return () => cancelAnimationFrame(id); }
    app.scene = s; const th = () => s.setTheme(darkNow()); th(); s.setProject(app.pr, true); app.syncMachines(); s.setQuiet(quiet.on); const uq = quiet.sub(() => s.setQuiet(quiet.on)); app.syncScene(); const ul = lighting.drive(s); const mo = new MutationObserver(th); mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); const mq = matchMedia('(prefers-color-scheme: dark)'); mq.addEventListener('change', th);
    const lp = (t: number) => { id = requestAnimationFrame(lp); app.loop(t); }; id = requestAnimationFrame(lp); return () => { cancelAnimationFrame(id); uq(); ul(); mo.disconnect(); mq.removeEventListener('change', th); s.dispose(); app.scene = null; };
  }, []);
  return <main className={`view m-${a.mode}`}><div ref={el} className="gl" />{fail && <p className="nogl">This browser could not start 3D graphics. The simulation, logic, tests and lists below still work.</p>}
    <div className="over"><div className="tools"><Seg label="Tool" v={a.mode} set={m => a.setMode(m)} opts={[['select', 'Select'], ['wire', 'Wire'], ['probe', 'Meter']]} />{a.mode === 'wire' && <div className="row"><select id="nw-awg" aria-label="Wire size" value={a.wireAwg} onChange={e => a.set({ wireAwg: +e.target.value })}>{Object.keys(AWG).sort((x, y) => +y - +x).map(k => <option key={k} value={k}>{k} AWG</option>)}</select><select id="nw-col" aria-label="Wire colour" value={a.wireColor} onChange={e => a.set({ wireColor: e.target.value })}>{Object.entries(COLORS).map(([k, v]) => <option key={k} value={k}>{v.name}</option>)}</select></div>}</div>
    <div className="tools r"><Seg label="Colour wires by" v={a.view} set={v => a.setView(v)} opts={[['real', 'Real'], ['volts', 'Volts'], ['amps', 'Amps'], ['heat', 'Heat']]} /><LightBar ready={() => { a.setView('real'); if (a.mode !== 'select') a.setMode('select'); }} /></div></div>
    <div className="tools b">{a.mode === 'wire' && <p className="hint"><span>Click a terminal, then the terminal it goes to. Esc cancels.</span></p>}<div className="seg" role="group" aria-label="Camera">{([['iso', 'Overview'], ['front', 'Panel'], ['bench', 'Field bench'], ['door', 'Door'], ...(a.phys && a.rigs.length ? [['machines', 'Machines'] as const] : [])] as const).map(([k, l]) => <button key={k} type="button" onClick={() => { a.scene?.preset(k); a.emit(); }}>{l}</button>)}</div><button type="button" onClick={() => { if (a.scene) { a.scene.doorTarget = a.scene.doorTarget > 0 ? 0 : 1.95; a.emit(); } }}><Icon n="door" s={16} />{(a.scene?.doorTarget ?? 1) > 0 ? 'Close door' : 'Open door'}</button></div>
    <Meter /><Tip /></main>;
}

export function App() {
  const a = useApp(), ph = usePhys(), [h, setH] = useState(() => { try { return +(localStorage.getItem('dryrun.dock') ?? 0) || Math.round(innerHeight * 0.38); } catch { return 320; } }), [narrow, setN] = useState(() => matchMedia('(max-width: 980px)').matches);
  useEffect(() => { const m = matchMedia('(max-width: 980px)'), f = () => setN(m.matches); m.addEventListener('change', f); return () => m.removeEventListener('change', f); }, []);
  useEffect(() => { if (!narrow && (a.tab === 'parts' || a.tab === 'inspect')) a.set({ tab: 'logic' }); }, [narrow]);
  useEffect(() => { const k = (e: KeyboardEvent) => { const t = e.target as HTMLElement; if (/INPUT|SELECT|TEXTAREA/.test(t.tagName) || t.closest('.canvas')) return; const z = e.ctrlKey || e.metaKey; if (z && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? a.redo() : a.undo(); } else if (z && e.key.toLowerCase() === 'y') { e.preventDefault(); a.redo(); } else if (z) return; else if (e.key === 'Delete' || e.key === 'Backspace') a.remove(); else if (e.key === 'Escape') { a.scene?.setWireFrom(null); a.setMode('select'); } else if (e.key === 'v') a.setMode('select'); else if (e.key === 'w') a.setMode('wire'); else if (e.key === 'm') a.setMode('probe'); }; addEventListener('keydown', k); return () => removeEventListener('keydown', k); }, []);
  const tabs = narrow ? [...TABS, ['parts', 'Parts', () => <Library />] as typeof TABS[0], ['inspect', 'Inspect', () => <Inspector />] as typeof TABS[0]] : TABS, cur = tabs.find(t => t[0] === a.tab) ?? tabs[0];
  const drag = (e: React.PointerEvent) => { const y = e.clientY, h0 = h, el = e.currentTarget; el.setPointerCapture(e.pointerId); const mv = (q: Event) => { const n = Math.max(120, Math.min(innerHeight - 260, h0 + y - (q as PointerEvent).clientY)); setH(n); try { localStorage.setItem('dryrun.dock', String(n)); } catch { /* not kept */ } }; el.addEventListener('pointermove', mv); el.addEventListener('pointerup', () => el.removeEventListener('pointermove', mv), { once: true }); };
  return <div className={`app ${narrow ? 'narrow' : ''} ${cur[0] === 'design' || cur[0] === 'layout' || (cur[0] === 'physics' && ph.page !== 'machines') ? 'designing' : ''}`} style={{ ['--dock' as any]: `${h}px` }}><Top />{!narrow && <nav className="left" aria-label="Parts library"><Library /></nav>}<View />{!narrow && <aside className="right" aria-label="Inspector"><Inspector /></aside>}
    <section className="dock"><div className="grip" onPointerDown={drag} role="separator" aria-orientation="horizontal" aria-label="Resize the lower panel" /><div className="tabs" role="tablist">{tabs.map(([k, l]) => <button key={k} id={`tab-${k}`} type="button" role="tab" aria-selected={cur[0] === k} onClick={() => a.set({ tab: k })}>{l}</button>)}</div><div className={`body t-${cur[0]}`} role="tabpanel" aria-labelledby={`tab-${cur[0]}`}>{cur[2]()}</div></section>
    {a.toast && <div className="toast" role="status">{a.toast.text}</div>}<TextDialog /></div>;
}

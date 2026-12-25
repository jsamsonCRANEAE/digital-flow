import { useEffect, useLayoutEffect, useRef, type ReactNode } from 'react';
import { Icon, Seg } from '../ui/bits';
import { app, useApp } from '../ui/store';
import { labs, useLab } from '../lab/store';
import { bench, useBench } from '../bench/store';
import { quiet, useQuiet } from '../quiet/state';
import { setSpace, useSpace, type Space } from '../ui/space';
import { key } from './hand';
import { pads, usePads, type Sheet } from './drive';
import { ASKS, KEYS, type Key } from './read';
import './pad.css';

const PLAIN: Partial<Record<Key, string>> = { up: '↑', down: '↓', left: '←', right: '→', ls: 'L stick', rs: 'R stick' };
/** A button drawn the way it is printed on the controller in hand. */
const Cap = ({ k }: { k: Key }) => <kbd className={`cap k-${k}`}>{PLAIN[k] ?? pads.name(k)}</kbd>;
export const PadButton = () => { const p = usePads(); return <button type="button" className={`ic padb ${p.here ? 'here' : ''}`} aria-label={p.here ? 'Game controller, connected' : 'Game controller'} title="Game controller" onClick={() => pads.open({ k: 'help' })}><Icon n="pad" /></button>; };

const SPEED: [string, string][] = [['0.6', 'Slow'], ['1', 'Normal'], ['1.5', 'Fast']];
const MAP: [Key[], string, string][] = [
  [['a'], 'Press, or hold to drag', 'Use, or hold to tighten'], [['b'], 'Back, cancel', 'Put down what is in your hand'], [['x'], 'Panel: next tool. Lab: turn the machine', 'Screwdriver or torque driver'], [['y'], 'Look closer, then back', 'Lean in to the screw, then back'],
  [['up', 'down', 'left', 'right'], 'Jump to the next control, part or terminal', 'Left, right: where to stand. Up, down: lean'], [['lb', 'rb'], 'Previous and next tab', 'Previous and next step'], [['lt', 'rt'], 'Zoom out and in, or turn the page', 'Closer. Tighten: the harder you pull, the faster it turns'],
  [['view'], 'From the 3D view to the panels and back', 'From the room to the job sheet and back'], [['menu'], 'Quick menu', 'Quick menu'], [['ls'], 'Slow pointer, on and off', ''], [['rs'], 'Right stick turns or slides the view', ''],
];
function Help() {
  const p = usePads(), h = p.here, lit = p.lit.split(' ');
  return <><header><h2>Game controller</h2><p role="status">{p.blocked ? 'This page is not allowed to read a controller. Open DryRun from its file, or on its own page.' : h ? <><b>Connected.</b> {h.id.replace(/\s*\(.*$/, '') || 'Controller'}{h.known ? '' : ', layout not known yet'}</> : 'No controller seen yet.'}</p></header>
    {!h && !p.blocked && <ol className="plain"><li>Pair it with this computer, tablet or phone in its Bluetooth settings, as you would headphones. The page cannot do that part.</li><li>Click once on this page, then press any button on the controller. Browsers keep it hidden until you do.</li><li>If nothing happens, close anything else that uses the controller, such as Steam, and reload.</li></ol>}
    <table className="t padmap"><thead><tr><th>Button</th><th>Panel, Lab, Physics and lists</th><th>Standing in the Workbench</th></tr></thead><tbody>
      <tr><td><kbd className="cap">Left stick</kbd></td><td>Move the pointer</td><td>Walk</td></tr><tr><td><kbd className="cap">Right stick</kbd></td><td>Turn the 3D view, or scroll the panel under the pointer</td><td>Look around</td></tr>
      {MAP.map(([k, a, b]) => <tr key={k[0]} className={k.some(q => lit.includes(q)) ? 'lit' : ''}><td>{k.map(q => <Cap key={q} k={q} />)}</td><td>{a}</td><td>{b}</td></tr>)}</tbody></table>
    <p className="muted">{h ? 'Press a button to see its row light up.' : 'Buttons are named as on an Xbox controller until yours is seen.'}</p>
    <div className="set"><div className="field"><span>Pointer and looking speed</span><Seg label="Pointer and looking speed" v={String(p.prefs.speed)} set={v => p.set({ speed: +v })} opts={SPEED} /></div>
      <div className="field"><span>If a stick drifts by itself</span><Seg label="Middle of the sticks to ignore" v={String(p.prefs.dead)} set={v => p.set({ dead: +v })} opts={[['0.16', 'Normal'], ['0.24', 'Ignore more'], ['0.34', 'Ignore a lot']]} /></div>
      <label className="row"><input type="checkbox" checked={p.prefs.buzz} onChange={e => p.set({ buzz: e.target.checked })} />Vibrate for faults and screws, where the browser allows it</label>
      <label className="row"><input type="checkbox" checked={p.prefs.hints} onChange={e => { p.set({ hints: e.target.checked }); document.documentElement.toggleAttribute('data-pad', p.on && e.target.checked); }} />Show what the buttons do along the bottom</label>
      <label className="row"><input type="checkbox" checked={p.swap} onChange={e => p.set({ swap: e.target.checked })} />Swap the bottom and right buttons</label></div>
    <p className="warn"><Icon n="info" s={15} />For the simulator only. Never use a wireless controller as an emergency stop or a safety control on a real machine: its signal and its battery can both drop out.</p>
    <div className="row end">{h && <button type="button" onClick={() => p.teach()}>Teach it the buttons</button>}{h && !!p.prefs.layouts[h.id] && <button type="button" onClick={() => { const { [h.id]: _, ...layouts } = p.prefs.layouts; p.set({ layouts }); }}>Forget what I taught</button>}<button type="button" className="pri" onClick={() => p.open(null)}>Done</button></div></>;
}
function TeachIt({ s }: { s: Extract<Sheet, { k: 'teach' }> }) { const q = s.t.ask; return <><header><h2>{q?.say ?? 'That is all of them'}</h2><p>{s.t.i + 1} of {ASKS.length}</p></header><progress max={ASKS.length} value={s.t.i} /><p>This browser does not know how this controller is laid out, so show it once. It is kept for next time.</p>{s.t.i > 0 && <p className="muted">Is that one missing? Press the bottom button again to skip it.</p>}<div className="row end"><button type="button" onClick={() => { s.t.skip(); if (!s.t.ask) pads.open(null); else pads.emit(); }}>Skip</button><button type="button" onClick={() => pads.open(null)}>Stop</button></div></>; }

const nameOf = (el: HTMLElement) => el.getAttribute('aria-label') ?? (el as HTMLInputElement).labels?.[0]?.textContent?.trim() ?? el.getAttribute('placeholder') ?? 'Choose';
function List({ el }: { el: HTMLSelectElement }) {
  const one = (o: HTMLOptionElement, i: number) => <button key={i} type="button" disabled={o.disabled} aria-current={o.selected || undefined} onClick={() => pads.choose(el, o.value)}>{o.selected && <Icon n="ok" s={16} />}{o.textContent || 'None'}</button>;
  return <><header><h2>{nameOf(el)}</h2></header><div className="opts">{[...el.children].map((c, i) => c instanceof HTMLOptGroupElement ? <section key={i}><h3>{c.label}</h3>{[...c.children].map((o, j) => one(o as HTMLOptionElement, j))}</section> : one(c as HTMLOptionElement, i))}</div></>;
}
function Files({ s }: { s: Extract<Sheet, { k: 'files' }> }) {
  useEffect(() => { if (s.list?.length) pads.land(document.querySelector('.s-files .opts button')); }, [s.list]);
  return <><header><h2>Open a file</h2><p>{s.list === null ? 'Looking in the DryRun folder' : s.list.length ? 'From the DryRun folder in Documents, newest first.' : 'There is nothing of this kind in the DryRun folder in Documents yet.'}</p></header><div className="opts">{s.list?.map(f => <button key={f.name} type="button" onClick={() => void pads.load(s.el, f.name)}>{f.name}<small>{new Date(f.at).toLocaleString()}</small></button>)}</div><div className="row end"><button type="button" onClick={() => pads.open(null)}>Close</button></div></>;
}
const ROWS = ['1234567890', 'qwertyuiop', 'asdfghjkl', 'zxcvbnm,.'], SIGNS = ['()[]{}"\':;', '=+-*/<>_^%', '&|!?@#$~\\`', ',.°Ωµ²·–€|'];
function Board({ s }: { s: Extract<Sheet, { k: 'text' }> }) {
  const long = s.el instanceof HTMLTextAreaElement, say = useRef<HTMLPreElement>(null); useLayoutEffect(() => { say.current?.querySelector('i')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }); });
  return <><header><h2>{nameOf(s.el)}</h2></header><pre className={`typed ${long ? 'long' : ''}`} ref={say}>{s.text.slice(0, s.at)}<i />{s.text.slice(s.at)}</pre>
    <div className="board">{(s.signs ? SIGNS : ROWS).map((r, i) => <div key={i}>{[...r].map((c, j) => { const q = s.shift ? c.toUpperCase() : c; return <button key={j} type="button" data-first={(!s.signs && c === 'g') || undefined} onClick={() => pads.type(q)}>{q}</button>; })}</div>)}
      <div><button type="button" className="w" aria-pressed={s.shift} onClick={() => pads.shift()}>Capital</button><button type="button" className="w" aria-pressed={s.signs} onClick={() => pads.signs()}>{s.signs ? 'Letters' : 'Signs'}</button><button type="button" className="sp" onClick={() => pads.type(' ')}>Space</button><button type="button" aria-label="Back along the text" onClick={() => pads.caret(-1)}>←</button><button type="button" aria-label="On along the text" onClick={() => pads.caret(1)}>→</button>{long && <button type="button" className="w" onClick={() => pads.type('\n')}>New line</button>}<button type="button" className="w" onClick={() => pads.type('\b')}>Rub out</button></div></div>
    <div className="row end"><button type="button" onClick={() => pads.wipe()}>Clear</button><button type="button" onClick={() => pads.open(null)}>Leave as it was</button><button type="button" className="pri" onClick={() => pads.done()}>Done</button></div></>;
}
function Digits({ s }: { s: Extract<Sheet, { k: 'num' }> }) {
  const { min, max } = s.el; return <><header><h2>{nameOf(s.el)}</h2>{(min !== '' || max !== '') && <p>{min !== '' && max !== '' ? `${min} to ${max}` : min !== '' ? `${min} or more` : `${max} or less`}</p>}</header><div className="row numrow"><button type="button" aria-label="Less" onClick={() => pads.bump(-1)}>−</button><output className={s.fresh ? 'fresh' : ''}>{s.text || ' '}</output><button type="button" aria-label="More" onClick={() => pads.bump(1)}>+</button></div>
    <div className="digits">{['7', '8', '9', '4', '5', '6', '1', '2', '3', '±', '0', '.'].map(c => <button key={c} type="button" data-first={c === '5' || undefined} onClick={() => pads.type(c)}>{c}</button>)}</div><div className="row end"><button type="button" onClick={() => pads.type('\b')}>Rub out</button><button type="button" onClick={() => pads.open(null)}>Leave as it was</button><button type="button" className="pri" onClick={() => pads.done()}>Done</button></div></>;
}

const B = ({ on, first, off, children }: { on: () => void; first?: boolean; off?: boolean; children: ReactNode }) => <button type="button" disabled={off} data-first={first || undefined} onClick={() => { pads.open(null); on(); }}>{children}</button>;
/** What is most wanted, two presses away from anywhere. */
function Quick() {
  const sp = useSpace(), a = useApp(), l = useLab(), b = useBench(), q = useQuiet();
  const del = () => requestAnimationFrame(() => { const f = document.activeElement; key('Delete', f?.closest('.canvas') ? f : document.body); });
  return <><header><h2>Quick menu</h2></header><div className="quick">
    <section><h3>Go to</h3>{([['lab', 'Lab'], ['panel', 'Panel'], ['bench', 'Workbench']] as [Space, string][]).map(([k, n]) => <B key={k} off={k === sp} on={() => setSpace(k)}>{n}</B>)}</section>
    {sp === 'panel' && <><section><h3>Run</h3>{a.pr.devs.some(d => d.part === 'mains') && <B first on={() => a.mains()}>{a.sim.mains.on ? 'Mains off' : 'Mains on'}</B>}<B on={() => a.set({ running: !a.running })}>{a.running ? 'Pause' : 'Run'}</B><B on={() => { a.restart(); a.setScope(a.scope); a.emit(); }}>Restart</B></section>
      <section><h3>Change</h3><B off={!a.undoS.length} on={() => a.undo()}>Undo</B><B off={!a.redoS.length} on={() => a.redo()}>Redo</B><B on={del}>Delete what is picked</B></section>
      <section><h3>Look at</h3>{([['iso', 'Overview'], ['front', 'Panel'], ['bench', 'Field bench'], ['door', 'Door'], ...(a.phys && a.rigs.length ? [['machines', 'Machines']] : [])] as ['iso' | 'front' | 'bench' | 'door' | 'machines', string][]).map(([k, n]) => <B key={k} on={() => a.scene?.preset(k)}>{n}</B>)}</section></>}
    {sp === 'lab' && <><section><h3>Run</h3><B first on={() => l.set({ playing: !l.playing })}>{l.playing ? 'Pause' : 'Play'}</B></section><section><h3>Change</h3><B off={!l.undoS.length} on={() => l.undo()}>Undo</B><B off={!l.redoS.length} on={() => l.redo()}>Redo</B><B off={!l.sel} on={() => l.turn()}>Turn it</B><B off={!l.sel} on={() => l.dup()}>Copy it</B><B off={!l.sel} on={() => l.remove()}>Delete it</B></section><section><h3>Look at</h3><B on={() => l.scene?.preset('iso')}>Overview</B><B on={() => l.scene?.preset('plan')}>From above</B></section></>}
    {sp === 'bench' && <section><h3>Change</h3><B first off={!b.canUndo} on={() => b.undo()}>Undo</B><B off={!b.canRedo} on={() => b.undo(false)}>Redo</B><B on={() => { b.drop(); b.set({}); }}>Put down what is in your hand</B></section>}
    <section><h3>More</h3><B on={() => (q.on ? quiet.open({ k: 'breath' }) : quiet.start())}>{q.on ? 'Take a breath' : 'Quiet mode'}</B><button type="button" onClick={() => pads.open({ k: 'help' })}>Controller</button>{window.dryrunApp && <><B on={() => void window.dryrunApp!.full()}>Full screen</B><B on={() => void window.dryrunApp!.quit()}>Close DryRun</B></>}</section></div></>;
}

function SheetBox({ s }: { s: Sheet }) {
  const r = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => { const d = r.current!; d.showModal(); if (s.k === 'help') { d.scrollTop = 0; const b = d.getBoundingClientRect(); if (pads.on) pads.hand.move(b.left + b.width / 2, b.top + Math.min(b.height / 2, 200)); return () => d.close(); } /* a page to read opens at its top */ pads.land(d.querySelector('[aria-current]') ?? d.querySelector('[data-first]:not(:disabled)') ?? [...d.querySelectorAll('button:not(:disabled)')].pop()); return () => d.close(); }, []);
  return <dialog ref={r} className={`padsheet s-${s.k}`} aria-label="Controller" onCancel={e => { e.preventDefault(); pads.open(null); }} onKeyDown={e => { e.stopPropagation(); if (e.key === 'Escape' && !e.nativeEvent.isTrusted) pads.open(null); }}>{s.k === 'list' ? <List el={s.el} /> : s.k === 'text' ? <Board s={s} /> : s.k === 'num' ? <Digits s={s} /> : s.k === 'files' ? <Files s={s} /> : s.k === 'menu' ? <Quick /> : s.k === 'teach' ? <TeachIt s={s} /> : <Help />}</dialog>;
}
/** The pointer, the ring round what it is on, and the line of help. It sits above everything, open windows included. */
export function PadLayer() {
  const p = usePads(), top = useRef<HTMLDivElement>(null), dot = useRef<HTMLElement>(null), ring = useRef<HTMLElement>(null), above = useRef<Element | null>(null);
  useEffect(() => {
    const el = top.current; if (!p.on || !el) return; const raise = () => { try { if (el.matches(':popover-open')) el.hidePopover(); el.showPopover(); } catch { /* an old browser: a high z-index does most of it */ } }; raise(); above.current = null;
    pads.draw = d => { const m = [...document.querySelectorAll('dialog:modal')].pop() ?? null; if (m !== above.current) { above.current = m; raise(); } const c = dot.current, g = ring.current; if (!c || !g) return; c.className = `padptr ${d.look} ${d.held ? 'held' : ''}`; c.style.transform = `translate(${d.x}px,${d.y}px)`; g.hidden = !d.ring; if (d.ring) { const q = d.ring, o = 3; Object.assign(g.style, { transform: `translate(${q.left - o}px,${q.top - o}px)`, width: `${q.width + o * 2}px`, height: `${q.height + o * 2}px` }); } };
    return () => { pads.draw = null; };
  }, [p.on]);
  return <>{p.sheet && <SheetBox key={p.sheet.k} s={p.sheet} />}{p.on && <div className="padtop" popover="manual" ref={top} aria-hidden="true"><i ref={ring} className="padring" hidden /><i ref={dot} className="padptr arrow" />{p.prefs.hints && <div className="padbar">{p.hints.map(([k, l], i) => <span key={i} className={k[0] === 'menu' && l === 'Menu' ? 'last' : ''}>{k.map(q => <Cap key={q} k={q} />)}{l}</span>)}</div>}</div>}</>;
}

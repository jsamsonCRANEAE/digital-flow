import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react';
import { getPart } from '../catalog';
import { AWG, COLORS } from '../engine/wiredata';
import { DUCT_W, frame } from '../scene/geometry';
import { Field, Icon, Num, offer, Seg, TextDialog } from '../ui/bits';
import { SheetButton } from '../build/MeasurePage';
import { slug } from '../ui/exports';
import { Menu } from '../ui/shell';
import { SpaceSwitch } from '../ui/space';
import { PadButton } from '../pad/Pad';
import { QuietMenu } from '../quiet/Quiet';
import { joint } from './craft';
import { costOf } from '../design/price';
import { behind, compare, GLAND, inches, judgeFit, MEANS, tally, torqueText, worst } from './judge';
import { DiffCard, Mark } from './how';
import { Shop, type Spot } from './shop';
import { bench, PUNCHES, useBench } from './store';
import { asProject, devOf, doorParts, entriesOf, holesWanted, plateParts, progress, railLen, railOf, reach, STEPS, type StepId } from './work';

const off = (v: number, neg: string, pos: string) => (Math.abs(v) < 0.8 ? 'on the centre line' : `${inches(v)} ${v < 0 ? neg : pos}`);
const KIND: Record<string, string> = { mcb: 'breaker', fusetb: 'fuse', fusecc: 'fuse', psu: 'power supply', strip: 'terminal strip', gnd: 'ground bar', plc: 'PLC', plcx: 'PLC module', crio: 'controller', cmod: 'module', slim: 'relay', relay: 'relay', safety: 'safety relay', contactor: 'contactor', overload: 'overload relay', dinssr: 'solid state relay', puck: 'solid state relay', disc: 'main switch', pb: 'button', estop: 'emergency stop', sel: 'selector', pilot: 'lamp', prox: 'sensor', mains: 'incoming supply' };
/** A screw in plain words. */
const screw = (ref: string) => { const [id, t] = ref.split(':'), d = devOf(bench.w.target, id); if (!d) return 'the ground stud'; const k = KIND[getPart(d.part).look]; return `${k ? `${k} ` : ''}${id}, screw ${t}${d.desc ? ` (${d.desc})` : ''}`; };
const name = (id: string) => { const d = devOf(bench.w.target, id); return d ? d.desc ?? getPart(d.part).name : id === 'ENC' ? 'Ground stud' : id; };
const Peek = ({ children }: { children: ReactNode }) => { const a = useBench(); return <div className="peek"><button type="button" aria-expanded={a.peek} onClick={() => a.set({ peek: !a.peek })}>{a.peek ? 'Hide the figures' : 'Look it up'}</button>{a.peek && <div>{children}</div>}</div>; };
const Swatch = ({ c }: { c: string }) => <i className="swatch" style={{ background: c.includes('/') ? `linear-gradient(115deg, ${COLORS[c.split('/')[0]]?.hex} 38%, ${COLORS[c.split('/')[1]]?.hex} 38% 62%, ${COLORS[c.split('/')[0]]?.hex} 62%)` : COLORS[c]?.hex }} />;

/* ---------------------------------------------------------------- one panel per step */
function Choose() {
  const a = useBench(), l = a.list0, c = a.now, got = a.picked(); if (!c) return null; const left = l.filter(x => !a.picked(x)).length;
  return <><p className="count">{a.choice + 1} of {l.length}</p><h3>{c.role}{c.id !== 'box' && <small> {c.id}</small>}</h3><p>{c.ask}</p>
    <div className="opts" role="group" aria-label={`${c.role}: parts on the shelf`}>{c.options.map(id => { const p = getPart(id), [m, f] = a.card(id), usd = costOf(id); return <button key={id} type="button" aria-pressed={got === id} onClick={() => a.take(id)}><b>{m}</b><span>{f || p.name}</span><span className="num">{usd === null ? '' : `$${usd.toFixed(2)}`}</span></button>; })}</div>
    <div className="row"><button type="button" disabled={!a.choice} onClick={() => a.goChoice(a.choice - 1)}>Back</button>{a.choice < l.length - 1 ? <button type="button" className="pri" disabled={!got} onClick={() => a.goChoice(a.choice + 1)}>Next part</button> : <button type="button" className="pri" disabled={left > 0} onClick={() => a.step('rails')}>To the bench</button>}</div></>;
}
function Rails() {
  const a = useBench(), t = a.w.target, f = frame(t), [y, setY] = useState(0), rail = a.tool === 'rail';
  return <><p>The plate is {inches(f.iw)} wide and {inches(f.ih)} high. The job needs {t.enclosure.rails.length} rails, with a duct above and below each one.</p>
    <Seg label="In your hand" v={a.tool} set={v => a.set({ tool: v })} opts={[['rail', 'Rail'], ['duct', 'Wire duct']]} />
    {rail && <Field l="Cut to, mm" id="b-cut"><Num id="b-cut" v={a.cut} min={60} max={1000} step={1} set={cut => a.set({ cut })} /></Field>}<Field l="Height from the centre, mm" id="b-y"><span className="row"><Num id="b-y" v={y} step={0.5} set={setY} /><button type="button" onClick={() => a.placeRail(y)}>Fix it here</button></span></Field>
    <ul className="items">{a.w.rails.map((r, i) => <li key={`r${i}`}><span>Rail {i + 1}, {off(r.y, 'below', 'above')}</span><small>{r.len} mm</small><button type="button" className="ic" aria-label={`Take rail ${i + 1} off`} onClick={() => a.takeOff('rail', i)}><Icon n="x" s={15} /></button></li>)}{a.w.ducts.map((d, i) => <li key={`d${i}`}><span>Duct {i + 1}, {off(d, 'below', 'above')}</span><button type="button" className="ic" aria-label={`Take duct ${i + 1} off`} onClick={() => a.takeOff('duct', i)}><Icon n="x" s={15} /></button></li>)}</ul>
    <Peek><p>Rail length: {railLen(t).toFixed(0)} mm. Side ducts take {DUCT_W} mm at each edge.</p><p>Rails: {t.enclosure.rails.map(r => off(r, 'below', 'above')).join(', ')}.</p><p>Ducts: {f.ducts.map(r => off(r, 'below', 'above')).join(', ')}.</p>{plateParts(t).filter(d => (getPart(d.part).gap?.[1] ?? 0) > 14).map(d => <p key={d.id}>{d.id} needs {getPart(d.part).gap![1]} mm clear above and below. Its maker says so.</p>)}</Peek></>;
}
function Mount() {
  const a = useBench(), t = a.w.target, [x, setX] = useState(0), [rail, setRail] = useState(0), rails = a.w.rails, order = [...plateParts(t)].sort((p, q) => (p.parent ? 1 : 0) - (q.parent ? 1 : 0) || railOf(t.enclosure.rails, p.y) - railOf(t.enclosure.rails, q.y) || p.x - q.x), d = a.part ? devOf(t, a.part) : null, p = d && getPart(d.part);
  return <><p>{d ? <>In your hand: <b>{d.id}</b>, {name(d.id)}. {d.parent ? `It plugs in beside ${d.parent}.` : p!.mount === 'din' ? 'It hooks over the top edge of a rail.' : 'It screws to the plate.'}</> : 'Everything on the list is mounted.'}</p>
    {!rails.length && <p className="err">There is no rail on the plate yet.</p>}
    {d && !d.parent && <Field l="Centre it at, mm" id="b-x"><span className="row"><Num id="b-x" v={x} step={0.5} set={setX} /><select id="b-rail" aria-label="Rail" value={rail} onChange={e => setRail(+e.target.value)}>{rails.map((_, i) => <option key={i} value={i}>rail {i + 1}</option>)}</select><button type="button" disabled={!rails.length} onClick={() => a.mount(d.id, x, p!.mount === 'din' ? rails[Math.min(rail, rails.length - 1)].y : d.y)}>Mount</button></span></Field>}
    {d?.parent && <button type="button" onClick={() => a.mount(d.id, 0, 0)}>Plug it in</button>}
    <ul className="items pickl">{order.map(q => { const on = a.w.at[q.id]; return <li key={q.id} aria-current={a.part === q.id || undefined}><button type="button" className="line" onClick={() => (on ? a.use({ k: 'dev', id: q.id }) : a.set({ part: q.id }))}><b>{q.id}</b> {name(q.id)}</button>{on ? <button type="button" className="ic" aria-label={`Take ${q.id} off`} onClick={() => a.unmount(q.id)}><Icon n="x" s={15} /></button> : <small>{getPart(q.part).size[0].toFixed(0)} mm wide</small>}</li>; })}</ul>
    {d && !d.parent && <Peek><p>The drawing puts {d.id} on rail {railOf(t.enclosure.rails, d.y) + 1}, centred {off(d.x, 'left of centre', 'right of centre')} ({d.x.toFixed(0)} mm).</p>{p!.gap && <p>Its maker asks for {p!.gap[0]} mm at the sides and {p!.gap[1]} mm above and below{p!.gap[2] ? `, and ${p!.gap[2]} mm from anything that makes heat` : ''}.</p>}</Peek>}</>;
}
function Holes() {
  const a = useBench(), t = a.w.target, want = holesWanted(t), m = a.mark, clash = m?.face === 'door' ? behind(a.w, m.x, m.y) : null, face = m?.face ?? 'door';
  return <><p>Tap the door to mark a hole. The cable holes go in the floor of the box: use Underneath.</p>
    <Field l="Punch" id="b-dia"><select id="b-dia" value={a.dia} onChange={e => a.set({ dia: +e.target.value })}>{PUNCHES.map(([d, n]) => <option key={d} value={d}>{n}</option>)}</select></Field>
    <Field l="Right of centre, mm" id="b-hx"><Num id="b-hx" v={m?.x ?? 0} step={0.5} set={x => a.set({ mark: { face, y: m?.y ?? 0, x } })} /></Field><Field l={face === 'door' ? 'Above centre, mm' : 'In front of the mark, mm'} id="b-hy"><Num id="b-hy" v={m?.y ?? 0} step={0.5} set={y => a.set({ mark: { face, x: m?.x ?? 0, y } })} /></Field>
    {m && <div className="row"><button type="button" className="pri" disabled={a.punching > 0} onClick={() => a.punch()}>Punch it</button><button type="button" onClick={() => a.set({ mark: null })}>Rub it out</button></div>}{clash && <p className="err">Look behind the door: {clash.id} is right there.</p>}
    <h4>The drawing asks for</h4><table className="t"><tbody>{want.map(q => <tr key={q.what}><td>{q.what}</td><td className="num">{off(q.x, 'left', 'right')}</td><td className="num">{q.face === 'door' ? off(q.y, 'below', 'above') : 'floor of the box'}</td></tr>)}</tbody></table>
    {a.w.holes.length > 0 && <ul className="items">{a.w.holes.map(h => <li key={h.id}><span>{h.dia} mm, {h.face === 'door' ? `${off(h.x, 'left', 'right')}` : 'floor'}</span>{!h.clean && <button type="button" onClick={() => a.file(h.id)}>Deburr</button>}<button type="button" onClick={() => a.plug(h.id)}>Plug it</button></li>)}</ul>}
    {a.w.holes.some(h => h.face === 'door') && <button type="button" onClick={() => a.newDoor()}>Start again with a new door</button>}
    <Peek><p>A 22 mm button takes a 22.5 mm hole, which is the size a 1/2 in conduit punch cuts. So does the thread of a 1/2 in cord grip.</p>{doorParts(t).map(d => <p key={d.id}>{name(d.id)}: {d.x.toFixed(1)} mm across, {d.y.toFixed(1)} mm up.</p>)}</Peek></>;
}
function Fit() {
  const a = useBench(), t = a.w.target;
  return <>{!a.w.plateIn ? <><p>The plate goes in over four studs. Anything still to be drilled or punched should be done before it does.</p><button type="button" className="pri" onClick={() => a.plate(true)}>Bolt the plate in</button></> : <p>{a.op ? <>In your hand: <b>{a.op}</b>, {name(a.op)}. Tap its hole in the door, then tighten the screw behind it.</> : 'Everything on the door is fitted.'}</p>}
    {a.w.plateIn && <ul className="items pickl">{doorParts(t).map(d => <li key={d.id} aria-current={a.op === d.id || undefined}><button type="button" className="line" onClick={() => (a.w.ops[d.id] ? a.show(judgeFit(a.w).find(q => q.id === d.id)!) : a.set({ op: d.id }))}><b>{d.id}</b> {name(d.id)}</button>{a.w.ops[d.id] && <button type="button" className="ic" aria-label={`Take ${d.id} out`} onClick={() => a.unseat(d.id)}><Icon n="x" s={15} /></button>}</li>)}</ul>}
    {a.w.plateIn && a.op && <Field l="Or by its hole" id="b-hole"><select id="b-hole" value="" onChange={e => a.seat(+e.target.value)}><option value="">Choose a hole</option>{a.w.holes.filter(h => h.face === 'door' && !Object.values(a.w.ops).some(o => o.hole === h.id)).map(h => <option key={h.id} value={h.id}>{h.dia} mm, {off(h.x, 'left', 'right')}, {off(h.y, 'below', 'above')}</option>)}</select></Field>}
    <Peek><p>The mounting screws take no more than {torqueText(0.508)}. That is less than it feels.</p></Peek>{a.w.plateIn && <button type="button" onClick={() => a.plate(false)}>Take the plate out</button>}</>;
}
function RunCard() {
  const a = useBench(), r = a.run, t = r && a.w.target.wires.find(w => w.id === r.id); if (!r || !t) return null;
  const end = !r.from ? t.a : t.b, dev = end.split(':')[0], j = joint(a.w.target, end, r.awg), terms = dev === 'ENC' ? ['PE'] : getPart(devOf(a.w.target, dev)!.part).terms.map(x => x.id), locked = !!r.from;
  return <section className="run-card"><header><h3>{t.id}</h3><span>{t.a} to {t.b}</span></header><p>From {screw(t.a)} to {screw(t.b)}.</p>
    <Field l="Wire size" id="b-awg"><select id="b-awg" disabled={locked} value={r.awg} onChange={e => a.tune({ awg: +e.target.value })}>{[22, 20, 18, 16, 14, 12, 10, 8].map(g => <option key={g} value={g}>{g} AWG, {AWG[g].amps} A</option>)}</select></Field>
    <div className="colors" role="group" aria-label="Wire colour">{Object.entries(COLORS).filter(([k]) => ['BK', 'RD', 'BU', 'WH', 'WH/BU', 'GN/YE', 'GN', 'OG'].includes(k)).map(([k, c]) => <button key={k} type="button" disabled={locked} aria-pressed={r.color === k} title={c.name} aria-label={c.name} onClick={() => a.tune({ color: k })}><Swatch c={k} /></button>)}</div>
    <fieldset><legend>{r.from ? 'Second' : 'First'} end, at {dev}</legend>{j.lead ? <p>This end is a factory-made lead. Nothing to strip.</p> : <><Field l="Strip, mm" id="b-strip"><span className="row"><input id="b-strip" type="range" min={2} max={18} step={0.5} value={r.strip} onChange={e => a.tune({ strip: +e.target.value })} /><output>{r.strip.toFixed(1)}</output></span></Field><label className="row"><input type="checkbox" checked={r.ferrule} onChange={e => a.tune({ ferrule: e.target.checked })} />Crimp a ferrule on it</label></>}
      <Field l="Put it under" id="b-term"><select id="b-term" value="" disabled={!!a.turn} onChange={e => e.target.value && a.land(`${dev}:${e.target.value}`)}><option value="">Choose a screw on {dev}</option>{terms.map(x => <option key={x} value={x}>{x}</option>)}</select></Field></fieldset>
    <div className="row wrap"><button type="button" onClick={() => a.shop?.leanTo(end)}>Lean in on {dev}</button>{r.from && <button type="button" onClick={() => a.startRun(r.id, false)}>Start this wire again</button>}</div>
    <Peek><p>Drawing: {t.awg} AWG, {COLORS[t.color]?.name.toLowerCase()} ({MEANS[t.color] ?? 'no agreed meaning'}).</p>{!j.lead && <p>{end}: strip {j.strip[0] === j.strip[1] ? j.strip[0] : `${j.strip[0]} to ${j.strip[1]}`} mm, {j.push ? 'spring clamp, no screw' : `tighten to ${j.nm[0] === j.nm[1] ? torqueText(j.nm[0]) : `${j.nm[0]} to ${j.nm[1]} N·m`}`}, {j.ferrule === 'no' ? 'no ferrule' : j.ferrule === 'must' ? 'ferrule on flexible wire' : 'a ferrule is optional'}.</p>}{!j.lead && <p className="src">{j.src}.</p>}</Peek></section>;
}
function Wires() {
  const a = useBench(), l = a.todo, w = a.w, live = asProject(w), here = (r: string) => r === 'ENC:PE' || live.devs.some(d => d.id === r.split(':')[0]), made = l.filter(t => w.wires.some(x => x.id === t.id)).length, field = w.step === 'field';
  return <>{field && <Entries />}{(!field || !a.turn) && <RunCard />}
    <h4>{made} of {l.length} wires in</h4><ul className="items pickl">{l.map(t => { const m = w.wires.some(x => x.id === t.id), can = here(t.a) && here(t.b); return <li key={t.id} aria-current={a.run?.id === t.id || undefined}><button type="button" className="line" disabled={!can && !m} onClick={() => a.startRun(t.id)}><b>{t.id}</b> {t.a} to {t.b}</button>{m ? <button type="button" className="ic" aria-label={`Pull ${t.id} out`} onClick={() => a.pull(t.id)}><Icon n="x" s={15} /></button> : !can && <small>{reach(w.target, t) === 'door' && !w.plateIn ? 'plate first' : 'part missing'}</small>}</li>; })}</ul></>;
}
function Entries() {
  const a = useBench(); return <>{entriesOf(a.w.target).map(e => { const on = a.w.entries[e]; return <div className="field" key={e}><span>{e === 'mains' ? 'Power cable' : 'Field cable'}</span>{on ? <button type="button" onClick={() => a.ungrip(e)}>Take it out</button> : <button type="button" aria-pressed={a.entry === e && !!a.turn} onClick={() => a.grip(e)}>Fit its cord grip</button>}</div>; })}
    {entriesOf(a.w.target).some(e => !a.w.entries[e]) && <><Field l="Jacket left inside the box, mm" id="b-jk"><span className="row"><input id="b-jk" type="range" min={0} max={30} step={1} value={a.jacket} onChange={e => a.set({ jacket: +e.target.value })} /><output>{a.jacket}</output></span></Field>{!a.run && <Peek><p>Jacket {GLAND.jacket[0]} to {GLAND.jacket[1]} mm inside, dome nut {GLAND.nm[0]} to {GLAND.nm[1]} N·m.</p></Peek>}</>}<hr /></>;
}
function Power() {
  const a = useBench(), t = a.w.target, c = a.check, s = a.sim, press = (id: string) => ({ onPointerDown: () => a.press(id, true), onPointerUp: () => a.press(id, false), onPointerLeave: () => a.pressed === id && a.press(id, false), onKeyDown: (e: KeyboardEvent) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); a.press(id, true); } }, onKeyUp: (e: KeyboardEvent) => { if (e.key === ' ' || e.key === 'Enter') a.press(id, false); } });
  const acts = asProject(a.w).devs.filter(d => ['pb', 'estop', 'sel', 'prox', 'limit'].includes(getPart(d.part).look)), ok = c && !c.missing.length && !c.bridged.length, pass = c?.tests.filter(x => x.pass).length ?? 0;
  return <><p>Check for dead shorts and missing wires with the power off. Then run the job's own tests on the panel you built, with every joint exactly as you left it.</p>
    <div className="row wrap"><button type="button" className="pri" disabled={a.busy} onClick={() => a.tryIt()}>{a.busy ? 'Checking' : 'Check and test it'}</button><button type="button" aria-pressed={a.on} onClick={() => a.power(!a.on)}>{a.on ? 'Switch it off' : 'Switch it on'}</button></div>
    {c && <div className="checks"><h4>Continuity, power off</h4>{ok ? <p><Mark s="right" text="Every wire on the drawing rings out" /></p> : <ul>{c.missing.map(m => <li key={m.id}><button type="button" className="ref" onClick={() => { a.step(['field'].includes(reach(t, m)) ? 'field' : 'wire'); a.startRun(m.id); }}>{m.id}</button> {m.a} to {m.b}: open</li>)}{c.bridged.map(b => <li key={b}><Mark s="danger" text="Short" /> {b}</li>)}</ul>}
      <h4>The job's tests: {pass} of {c.tests.length} pass</h4><ul>{c.tests.map(x => <li key={x.id}><Mark s={x.pass ? 'right' : 'danger'} text={x.pass ? 'Pass' : 'Fail'} /> {x.name}{!x.pass && <small> {x.steps.filter(q => q.ok === false)[0]?.msg ?? x.events.find(e => e.sev === 'error')?.msg ?? ''}</small>}</li>)}</ul>
      {c.loose.filter(l => l.mode === 'loose').length > 0 && <p><b>{c.loose.filter(l => l.mode === 'loose').length} loose {c.loose.filter(l => l.mode === 'loose').length === 1 ? 'joint' : 'joints'}{pass === c.tests.length ? ', and every test still passed.' : '.'}</b> A meter and a test cannot see a loose screw. Only a torque driver and a tug can.</p>}</div>}
    {a.on && s && <><h4>Live</h4><div className="row wrap">{acts.map(d => { const lk = getPart(d.part).look; return lk === 'pb' ? <button key={d.id} type="button" className="act" aria-pressed={a.pressed === d.id} {...press(d.id)}>{name(d.id)}</button> : <button key={d.id} type="button" className="act" aria-pressed={!!s.models.get(d.id)?.state.on} onClick={() => a.touch(d.id, 'toggle')}>{name(d.id)}</button>; })}</div><ul className="log">{s.events.slice(-5).reverse().map((e, i) => <li key={i}><small>{e.t.toFixed(1)} s</small> {e.msg}</li>)}</ul></>}
    <h4>Your work beside the drawing</h4><table className="t score"><tbody>{STEPS.slice(1, 7).map(([k, n]) => { const q = tally(compare(a.w, k)); return <tr key={k}><td><button type="button" className="ref" onClick={() => { a.step(k); a.seeAll(k); }}>{n}</button></td><td className="num">{q.right + q.note} good</td><td className="num">{q.wrong + q.danger ? <Mark s={q.danger ? 'danger' : 'wrong'} text={`${q.wrong + q.danger} to fix`} /> : ''}</td></tr>; })}</tbody></table>
    <button type="button" onClick={() => a.toPanel()}>Open what I built in Panel</button>
    <h4>Ready to build the real one?</h4><p>The build sheet has the strip length, torque and source for every screw, with boxes to fill in as you go. Then the Build and measure tab in Panel shows where the model was wrong.</p><SheetButton pr={() => t} shot={() => null} /></>;
}
const BODY: Record<StepId, () => ReactNode> = { choose: () => <Choose />, rails: () => <Rails />, mount: () => <Mount />, holes: () => <Holes />, fit: () => <Fit />, wire: () => <Wires />, field: () => <Wires />, power: () => <Power /> };

/* ---------------------------------------------------------------- the differences, all together */
function List() {
  const a = useBench(), l = a.list; if (!l) return null; const n = tally(l.d), bad = l.d.filter(d => !['right'].includes(worst(d))).sort((p, q) => +(worst(q) === 'danger') - +(worst(p) === 'danger') || +(worst(p) === 'note') - +(worst(q) === 'note')), good = l.d.length - bad.length;
  return <section className="all"><header><h3>The difference</h3><span>{good} right{n.note ? `, ${n.note} your call` : ''}{n.wrong + n.danger ? `, ${n.wrong + n.danger} to fix` : ''}</span></header>
    {bad.length === 0 && <p>Nothing to fix. It matches the drawing and the makers' figures.</p>}{bad.map(d => <details key={d.id} open={bad.length < 3}><summary><Mark s={worst(d)} /> {d.title}</summary><DiffCard d={d} /></details>)}</section>;
}
/** The screw under the driver. */
function TurnBox() {
  const a = useBench(), q = a.turn; if (!q) return null; const k = q.nm / q.max, feel = k < 0.07 ? 'Running down, no load yet' : k < 0.45 ? 'Getting firm' : k < 0.85 ? 'Firm' : k < 1.3 ? 'Very firm' : 'Straining', go = (e: PointerEvent<HTMLButtonElement>) => { e.currentTarget.setPointerCapture(e.pointerId); a.hold(); };
  return <div className="turnbox" role="group" aria-label={q.what}><b>{q.what}</b><Seg label="Tool" v={a.driver} set={driver => a.set({ driver })} opts={[['feel', 'Screwdriver'], ['set', 'Torque driver']]} />
    {a.driver === 'feel' ? <><div className="needle"><i style={{ width: `${Math.min(100, (k / 2.2) * 100)}%` }} /></div><p>{feel}. <span className="num">{torqueText(q.nm)}</span></p><button type="button" className="pri" onPointerDown={go} onPointerUp={() => a.release()} onPointerCancel={() => a.release()} onKeyDown={e => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); a.hold(); } }} onKeyUp={e => { if (e.key === ' ' || e.key === 'Enter') a.release(); }}>Hold to tighten</button></> : <><Field l="Set it to, N·m" id="b-nm"><Num id="b-nm" v={a.setTo} min={0.05} max={8} step={0.05} set={setTo => a.set({ setTo })} /></Field><p className="num">{torqueText(a.setTo)}</p><button type="button" className="pri" onClick={() => a.click()}>Turn until it clicks</button></>}</div>;
}

/* ---------------------------------------------------------------- frame */
const SPOTS: [Spot, string][] = [['shelf', 'Shelf'], ['plate', 'Plate'], ['door', 'Door'], ['floor', 'Underneath'], ['inside', 'Inside'], ['field', 'Field']];
function View() {
  const a = useBench(), el = useRef<HTMLDivElement>(null), [fail, setFail] = useState(false);
  useEffect(() => { let s: Shop | null = null, id = 0; try { s = new Shop(el.current!, bench.events); } catch { setFail(true); } bench.shop = s; if (s) { s.setWork(bench.w, true); bench.step(bench.w.step, true); } const lp = (t: number) => { id = requestAnimationFrame(lp); bench.loop(t); }; id = requestAnimationFrame(lp); return () => { cancelAnimationFrame(id); s?.dispose(); bench.shop = null; bench.power(false); }; }, []);
  return <section className="view" aria-label="The workshop"><div className="gl" ref={el} />{fail && <p className="nogl">This browser cannot show 3D. Everything can still be done from the panel beside this.</p>}
    <div className="tools stand"><Seg<Spot> label="Stand at" v={a.shop?.spot ?? 'shelf'} set={s => { a.shop?.go(s); a.emit(); }} opts={SPOTS} /></div>
    {a.hint && !a.turn && !a.punching && <div className="tip" style={{ left: Math.min(a.at.x + 16, (el.current?.clientWidth ?? 400) - 230), top: a.at.y + 18 }}>{a.hint}</div>}<TurnBox /><p className="keys">Drag to look. W A S D to walk. Scroll or pinch to lean in.</p></section>;
}
function Top() {
  const a = useBench(), img = () => { const u = a.shop?.snapshot(); if (u) void offer(`${slug(a.job.name)}-bench.png`, new Blob([Uint8Array.from(atob(u.split(',')[1]), c => c.charCodeAt(0))], { type: 'image/png' })); };
  return <header className="top"><h1>DryRun</h1><SpaceSwitch /><Menu label={<span className="ell">{a.job.name}</span>}><p>Build by hand</p>{a.jobs.map(j => <button key={j.id} type="button" onClick={() => a.pick(j.id)}><b>{j.name}</b><small>{j.blurb}</small></button>)}<hr /><button type="button" onClick={() => a.restart()}>Clear the bench and start again</button><button type="button" onClick={() => void offer(`${slug(a.job.name)}-built.dryrun.json`, JSON.stringify(asProject(a.w), null, 1), 'application/json')}>Save what I built</button><button type="button" onClick={img}>Save picture</button></Menu>
    <div className="row"><button type="button" className="ic" aria-label="Undo" disabled={!a.canUndo} onClick={() => a.undo()}><Icon n="undo" /></button><button type="button" className="ic" aria-label="Redo" disabled={!a.canRedo} onClick={() => a.undo(false)}><Icon n="redo" /></button></div><span className="grow" /><PadButton /><QuietMenu /><claude-share /></header>;
}
const HELP: Partial<Record<StepId, string>> = { choose: 'Take the rest off the drawing', rails: 'Lay it out by the drawing', mount: 'Mount the rest by the drawing', holes: 'Cut the rest by the drawing', fit: 'Fit the rest by the drawing', wire: 'Wire the rest by the drawing', field: 'Finish the field side by the drawing' };
export function BenchApp() {
  const a = useBench(), s = a.w.step, i = STEPS.findIndex(q => q[0] === s), p = progress(a.w), side = useRef<HTMLDivElement>(null), [narrow, setN] = useState(() => matchMedia('(max-width: 980px)').matches), wires = s === 'wire' || s === 'field', last = a.w.wires.length > 0;
  useEffect(() => { const m = matchMedia('(max-width: 980px)'), h = () => setN(m.matches); m.addEventListener('change', h); a.refresh(); a.emit(); return () => m.removeEventListener('change', h); }, []);
  useEffect(() => { if (a.diff || a.list) { const q = side.current, e = q?.querySelector<HTMLElement>('.diffcard,.all'); if (q && e && !narrow) { const r = e.getBoundingClientRect(), b = q.getBoundingClientRect(), dy = r.bottom - b.bottom + 14 > 0 ? Math.min(r.top - b.top - 14, r.bottom - b.bottom + 14) : 0; if (dy > 0) q.scrollBy({ top: dy, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); } } }, [a.diff, a.list]);
  return <div className={`app benchapp ${narrow ? 'narrow' : ''}`}><Top />
    <nav className="steps" aria-label="Steps">{STEPS.map(([k, n], q) => <button key={k} type="button" aria-current={k === s ? 'step' : undefined} className={p[k][1] && p[k][0] >= p[k][1] ? 'done' : ''} onClick={() => a.step(k)}><i>{p[k][1] && p[k][0] >= p[k][1] ? <Icon n="ok" s={14} /> : q + 1}</i>{n}{p[k][1] > 0 && <small>{Math.min(p[k][0], p[k][1])}/{p[k][1]}</small>}</button>)}</nav>
    <View /><aside className="right clip" ref={side}><h2>{s === 'power' ? 'Check, then power up' : STEPS[i][1]}</h2>{BODY[s]()}
      {a.diff && <DiffCard d={a.diff} />}<List />
      <footer>{s !== 'power' && s !== 'choose' && <button type="button" onClick={() => a.seeAll()}>Show me the difference</button>}{wires && last && <button type="button" onClick={() => a.mine()}>Finish the rest the way I did the last one</button>}{HELP[s] && <button type="button" onClick={() => a.rest(s)}>{HELP[s]}</button>}{s !== 'power' && s !== 'choose' && <button type="button" className="pri" onClick={() => a.step(STEPS[i + 1][0])}>Next: {STEPS[i + 1][1].toLowerCase()}</button>}</footer></aside>
    {a.toast && <div className="toast" role="status">{a.toast.text}</div>}<TextDialog say={t => bench.say(t)} /></div>;
}

import { useMemo, useState } from 'react';
import { getPart } from '../catalog';
import { type Design, design } from '../design';
import { doorView, dxf, holes, plateView, sheet, svg } from '../design/drawing';
import { type Item, type ItemKind, type Need, newItem, PRESETS, SUPPLY, type SupplyId } from '../design/need';
import { type Line, order, type Order, spend } from '../design/order';
import type { Pick } from '../design/pick';
import { usd } from '../design/price';
import { csv, slug } from './exports';
import { Field, Icon, Num, offer, Ref, Seg, Txt } from './bits';
import { app, useApp } from './store';

const KIND: Record<ItemKind, string> = { motor: 'Motor', heater: 'Heater zone', valve: 'Solenoid valve', load: '24 V device', prox: 'Proximity sensor', switch: 'Switch or float', xmtr: '4 to 20 mA transmitter', temp: 'Temperature reading' };
const boxName = (id: string) => { const [h, w, d] = getPart(id).name.match(/([\d.]+) x ([\d.]+) x ([\d.]+) in/)!.slice(1); return `${h} x ${w} x ${d} in`; };
const short = (id: string) => getPart(id).mpn.split(' + ')[0];

/* --------------------------------------------------------------- brief */
function Sel<T extends string | number>({ id, v, set, opts }: { id: string; v: T; set: (v: T) => void; opts: [T, string][] }) { return <select id={id} value={v} onChange={e => set(opts.find(o => String(o[0]) === e.target.value)![0])}>{!opts.some(o => o[0] === v) && <option value={v}>{v} (not available)</option>}{opts.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>; }
function ItemRow({ i, n, set, remove }: { i: Item; n: Need; set: (p: Partial<Item>) => void; remove: () => void }) {
  const S = SUPPLY[n.supply], id = (k: string) => `it-${i.id}-${k}`, num = (k: string, l: string, v: number, min: number, max: number) => <Field l={l} id={id(k)}><Num id={id(k)} v={v} min={min} max={max} w={78} set={x => set({ [k]: ['qty'].includes(k) ? Math.round(x) : x } as Partial<Item>)} /></Field>;
  return <fieldset className="item"><legend>{KIND[i.k]}</legend><div className="row"><Txt id={id('name')} label={`${KIND[i.k]} name`} v={i.name} set={v => set({ name: v })} w="100%" /><button type="button" className="ic" aria-label={`Remove ${i.name}`} onClick={remove}><Icon n="trash" s={16} /></button></div><div className="fg">
    {'qty' in i && num('qty', 'How many', i.qty, 1, 24)}
    {i.k === 'motor' && <Field l="Power" id={id('hp')}><Sel id={id('hp')} v={i.hp} set={v => set({ hp: v })} opts={S.hp.map(h => [h, `${h} hp`])} /></Field>}
    {i.k === 'heater' && <>{num('watts', 'Power, W', i.watts, 100, 12000)}<Field l="Voltage" id={id('volts')}><Sel id={id('volts')} v={i.volts} set={v => set({ volts: v })} opts={S.heat.map(h => [h, `${h} V`])} /></Field>{num('sp', 'Setpoint, °C', i.sp, 30, 600)}{num('limit', 'High limit, °C', i.limit, 40, 800)}</>}
    {(i.k === 'heater' || i.k === 'temp') && <Field l="Sensor" id={id('sensor')}><Sel id={id('sensor')} v={i.sensor} set={v => set({ sensor: v })} opts={[['tc', 'Thermocouple K'], ['rtd', 'Pt100 RTD']]} /></Field>}
    {(i.k === 'valve' || i.k === 'load') && num('watts', 'Power each, W', i.watts, 1, 200)}
    {i.k === 'valve' && <Field l="Kind" id={id('rest')}><Sel id={id('rest')} v={i.rest} set={v => set({ rest: v, ...(v === 'air' ? { watts: 3 } : i.rest === 'air' ? { watts: 9 } : {}) })} opts={[['nc', 'Water, shut without power'], ['no', 'Water, open without power'], ['air', 'Air, moves a cylinder']]} /></Field>}
    {i.k === 'prox' && <Field l="Output" id={id('out')}><Sel id={id('out')} v={i.out} set={v => set({ out: v })} opts={[['pnp', 'PNP (sourcing)'], ['npn', 'NPN (sinking)']]} /></Field>}
    {i.k === 'xmtr' && <>{num('lo', 'Reads at 4 mA', i.lo, -1e5, 1e5)}{num('hi', 'Reads at 20 mA', i.hi, -1e5, 1e6)}<Field l="Unit" id={id('unit')}><Txt id={id('unit')} v={i.unit} set={v => set({ unit: v })} w={78} /></Field></>}
  </div></fieldset>;
}
function Brief({ n, set }: { n: Need; set: (p: Partial<Need>) => void }) {
  const add = (k: ItemKind) => { const it = newItem(k, n.supply); it.id = Math.max(0, ...n.items.map(x => x.id)) + 1; set({ items: [...n.items, it] }); };
  // Voltages follow the supply, so changing it does not leave impossible loads behind.
  const supply = (s: SupplyId) => set({ supply: s, items: n.items.map(i => (i.k === 'heater' && !SUPPLY[s].heat.includes(i.volts) ? { ...i, volts: SUPPLY[s].heat.at(-1)! } : i)) });
  return <div className="brief"><h3>Start from</h3><div className="row wrap">{PRESETS.map(p => <button key={p.id} type="button" title={p.blurb} onClick={() => app.setBrief({ ...p.make(), ...(n.fit ? { fit: n.fit } : {}) })}>{p.name}</button>)}</div>
    {n.fit && <p style={{ marginTop: 10 }}>Using what you measured on {n.fit.from}: {[n.fit.k !== undefined && `box cooling ${n.fit.k.toFixed(1)} W/m²K`, n.fit.wire !== undefined && `wire ${n.fit.wire.toFixed(2)} times the route`].filter(Boolean).join(', ')}. The cooling figure holds for a similar box in a similar spot. <button type="button" onClick={() => set({ fit: undefined })}>Use the standard figures</button></p>}
    <h3>The job</h3><Field l="Name" id="n-name"><Txt id="n-name" v={n.name} set={v => set({ name: v })} w={190} /></Field><Field l="Supply" id="n-sup"><Sel id="n-sup" v={n.supply} set={supply} opts={(Object.keys(SUPPLY) as SupplyId[]).map(k => [k, SUPPLY[k].label])} /></Field>
    <Field l="Hottest room, °C" id="n-amb"><Num id="n-amb" v={n.ambient} min={0} max={60} set={v => set({ ambient: v })} /></Field><Field l="Fault current here, A" id="n-isc"><Num id="n-isc" v={n.isc} min={100} max={200000} set={v => set({ isc: v })} /></Field>
    <h3>What it runs and measures</h3>{n.items.map(i => <ItemRow key={i.id} i={i} n={n} set={p => set({ items: n.items.map(x => (x.id === i.id ? ({ ...x, ...p } as Item) : x)) })} remove={() => set({ items: n.items.filter(x => x.id !== i.id) })} />)}
    <select id="n-add" aria-label="Add something the panel runs or measures" value="" onChange={e => { if (e.target.value) add(e.target.value as ItemKind); }}><option value="">Add a load or a sensor…</option>{(Object.keys(KIND) as ItemKind[]).filter(k => k !== 'motor' || SUPPLY[n.supply].hp.length).map(k => <option key={k} value={k}>{KIND[k]}</option>)}</select>
    <h3>Stopping it safely</h3><Field l="Emergency stop buttons" id="n-es"><Num id="n-es" v={n.estops} min={0} max={3} set={v => set({ estops: Math.round(v) })} /></Field><Field l="Guard doors" id="n-gd"><Num id="n-gd" v={n.guards} min={0} max={3} set={v => set({ guards: Math.round(v) })} /></Field><Field l="Two contactors in series" id="n-dual"><input id="n-dual" type="checkbox" checked={n.dual} onChange={e => set({ dual: e.target.checked })} /></Field>
    <h3>Controller and room to grow</h3><Seg label="Controller" v={n.ctl} set={v => set({ ctl: v })} opts={[['auto', 'Best fit'], ['click', 'CLICK PLC'], ['crio', 'CompactRIO']]} /><Field l="Loops faster than 10 ms" id="n-fast"><input id="n-fast" type="checkbox" checked={n.fast} onChange={e => set({ fast: e.target.checked })} /></Field><Field l="Spare I/O, %" id="n-sio"><Num id="n-sio" v={n.spareIo} min={0} max={100} set={v => set({ spareIo: v })} /></Field><Field l="Spare rail, %" id="n-srm"><Num id="n-srm" v={n.spareRoom} min={0} max={80} set={v => set({ spareRoom: v })} /></Field></div>;
}

/* -------------------------------------------------------------- result */
interface Group { keys: string[]; serves: string[]; devs: string[]; p: Pick }
/** Loads that need the same part for the same reason read as one choice. */
const grouped = (ps: Pick[]) => { const m = new Map<string, Group>(); for (const p of ps) { const k = `${p.role}|${p.part}|${p.why}|${p.options.map(o => o.why).join()}`, g = m.get(k); if (g) { g.keys.push(p.key); g.serves.push(p.serves); g.devs.push(...p.devs); } else m.set(k, { keys: [p.key], serves: [p.serves], devs: [...p.devs], p }); } return [...m.values()]; };
function Choices({ d, over }: { d: Design; over: (keys: string[], part: string | null) => void }) {
  return <section><h3>Parts it chose, and why</h3>{grouped(d.eng.picks).map(g => { const id = `pk-${g.keys[0]}`; return <article className="pick" key={g.keys.join()}><div><h4>{g.p.role}{g.devs.length > 1 ? `, ${g.devs.length} of them` : ''}</h4><small>{g.serves.join(', ')}</small></div>
    <div><div className="row"><select id={id} aria-label={`${g.p.role} for ${g.serves.join(', ')}`} value={g.p.part} onChange={e => over(g.keys, e.target.value === g.p.best ? null : e.target.value)}>{g.p.options.map(x => <option key={x.part} value={x.part} disabled={!x.ok}>{short(x.part)}, {usd(x.usd)}: {x.why}</option>)}</select>{g.p.mine && <button type="button" onClick={() => over(g.keys, null)}>Use {short(g.p.best)}</button>}</div><p className="muted">{g.p.why}{g.p.mine ? ' This one is your choice.' : ''}</p></div></article>; })}</section>;
}
function Controllers({ d }: { d: Design }) {
  const rows = [d.eng.io, d.eng.other], L = { click: 'CLICK PLC', crio: 'CompactRIO' };
  return <section><h3>Controller</h3><table className="t"><tbody>{rows.map((r, i) => <tr key={r.kind}><td><b>{L[r.kind]}</b>{i === 0 && <><br /><small>Chosen</small></>}</td><td>{r.no ?? <>{[r.part, ...r.mods.map(m => m.part)].map(p => getPart(p).mpn).join(', ')}</>}</td><td className="num">{r.no ? '' : usd(r.usd)}</td></tr>)}</tbody></table><p className="muted">CompactRIO prices came from web searches, so treat them as a rough guide.</p></section>;
}
function Boxes({ d, use }: { d: Design; use: (part: string | null) => void }) {
  const [all, setAll] = useState(false), i = d.boxes.findIndex(b => b.part === d.box), list = all ? d.boxes : d.boxes.filter((_, k) => k >= i - 2 && k <= i + 3);
  return <section><h3>Enclosures it tried</h3><div className="wide"><table className="t boxes"><thead><tr><th>Height, width, depth</th><th className="num">With plate</th><th>Result</th><th /></tr></thead><tbody>{list.map(b => <tr key={b.part} className={b.part === d.box ? 'on' : ''}><td><b>{boxName(b.part)}</b><br /><small>{getPart(b.part).mpn}</small></td><td className="num">{usd(b.usd > 1e8 ? null : b.usd)}</td><td><span className={b.ok ? 'yes' : 'muted'}>{b.why}</span></td><td>{b.part === d.box ? <b>In use</b> : b.ok ? <button type="button" onClick={() => use(b.part === d.bestBox ? null : b.part)}>Use</button> : null}</td></tr>)}</tbody></table></div><button type="button" className="more" onClick={() => setAll(!all)}>{all ? 'Show fewer' : `Show all ${d.boxes.length}`}</button></section>;
}
function Spend({ d, o }: { d: Design; o: Order }) {
  const s = spend(d.project, o), top = s[0]?.usd ?? 1;
  return <section><h3>Where the money goes</h3><div className="spend">{s.map(x => <div key={x.what} title={`${x.what}: ${usd(Math.round(x.usd))}, ${((x.usd / o.usd) * 100).toFixed(0)} % of the priced parts`}><span>{x.what}</span><i><b style={{ width: `${(x.usd / top) * 100}%` }} /></i><span className="num">{usd(Math.round(x.usd))}</span></div>)}</div></section>;
}
const same = (a?: Need, b?: Need) => !!a && !!b && JSON.stringify(a) === JSON.stringify(b);
function Verdict({ n, again }: { n: Need; again: () => void }) {
  const a = useApp(); if (!same(a.pr.need, n)) return null; const r = a.review, bad = r?.findings.filter(f => f.sev !== 'info').length ?? 0, done = a.pr.tests.filter(t => a.results.has(t.id)), fail = done.filter(t => !a.results.get(t.id)!.pass).length;
  return <div className="built" role="status"><p><b>This panel is built and running above.</b> {!r ? 'Checking the design…' : bad ? `The design check found ${bad} thing${bad > 1 ? 's' : ''} to fix.` : 'The design check found no errors or warnings.'} {a.testing ? `Running test ${done.length + 1} of ${a.pr.tests.length}…` : done.length ? (fail ? `${fail} of ${done.length} tests failed.` : `All ${done.length} dry-run tests passed.`) : ''}</p>
    <div className="row wrap"><button type="button" className={done.length ? '' : 'pri'} disabled={!!a.testing} onClick={() => a.doTests(a.pr.tests)}><Icon n="play" s={16} />Run its {a.pr.tests.length} tests</button><button type="button" onClick={() => a.set({ tab: 'review' })}>Design check</button><button type="button" onClick={() => a.set({ tab: 'layout' })}>Layout drawing</button><button type="button" onClick={() => a.set({ tab: 'bom' })}>Order list</button><button type="button" onClick={again}>Build it again</button></div></div>;
}
export function DesignTab() {
  const a = useApp(), n = a.brief, r = useMemo(() => design(n), [n]), set = (p: Partial<Need>) => a.setBrief({ ...n, ...p });
  const over = (keys: string[], part: string | null) => { const o = { ...n.over }; for (const k of keys) if (part) o[k] = part; else delete o[k]; set({ over: o }); };
  const d = r.ok ? r.design : null, ord = useMemo(() => (d ? order(d.project) : null), [d]);
  return <div className="split des"><Brief n={n} set={set} /><div className="plan">{!r.ok ? <><h2>This cannot be designed yet</h2>{r.problems.map(p => <p key={p} className="alarm"><Icon n="bad" />{p}</p>)}{r.boxes && <p className="muted">Largest box tried: {boxName(r.boxes.at(-1)!.part)}. {r.boxes.at(-1)!.why}.</p>}</> : d && ord && <>
    <div className="headsum"><div><h2>{boxName(d.box)} panel, {d.eng.io.kind === 'click' ? 'CLICK PLC' : 'CompactRIO'}, about {usd(Math.round(ord.usd))} in panel parts</h2>
      <p className="muted">{ord.unpriced} line{ord.unpriced === 1 ? ' has' : 's have'} no price yet, and field devices are extra. It gives off {d.watts.toFixed(0)} W and settles near {d.tEnc.toFixed(0)} °C in a {n.ambient} °C room. Feed it from a {d.eng.feeder.amps} A breaker on {d.eng.feeder.awg} AWG.</p></div>{!same(a.pr.need, n) && <button type="button" className="pri" onClick={() => a.build(d.project)}>Build this panel</button>}</div>
    {same(a.pr.need, n) ? <Verdict n={n} again={() => a.build(d.project)} /> : <p className="muted">Building replaces everything in the 3D view, with wiring, a starter program and {d.project.tests.length} tests. Undo brings the old panel back.</p>}
    <div className="two"><div><Choices d={d} over={over} /></div><div><Spend d={d} o={ord} /><Boxes d={d} use={p => over(['box'], p)} /><Controllers d={d} /><section><h3>Know before you build</h3><ul>{d.notes.map(x => <li key={x}>{x}</li>)}<li>It does not work out a short-circuit rating (SCCR), a safety performance level or arc flash, and it is not a UL 508A listing. Someone qualified has to do those.</li></ul></section></div></div></>}</div></div>;
}

/* ------------------------------------------------------ layout drawing */
export function LayoutTab() {
  const a = useApp(), [v, setV] = useState<'plate' | 'door'>('plate'), pr = a.pr, hs = holes(pr), html = useMemo(() => svg(v === 'plate' ? plateView(pr) : doorView(pr)), [pr, v]), inch = (x: number) => (x / 25.4).toFixed(2);
  return <div className="pad"><div className="row wrap"><Seg label="View" v={v} set={setV} opts={[['plate', 'Backplate'], ['door', 'Door']]} /><button type="button" onClick={() => offer(`${slug(pr.name)}-layout.svg`, sheet(pr), 'image/svg+xml')}><Icon n="down" s={16} />SVG to print</button><button type="button" onClick={() => offer(`${slug(pr.name)}-layout.dxf`, dxf(pr), 'application/dxf')}><Icon n="down" s={16} />DXF for CAD or a punch</button><span className="muted">Both are full size, in millimetres.</span></div>
    <div className="sheet"><div className="paper" role="img" aria-label={v === 'plate' ? 'Backplate layout' : 'Door layout'} dangerouslySetInnerHTML={{ __html: html }} />{v === 'door' && <div><h3>Door holes</h3>{hs.length ? <table className="t"><thead><tr><th>Part</th><th className="num">Across, in</th><th className="num">Up, in</th><th>Hole</th></tr></thead><tbody>{hs.map(h => <tr key={h.id}><td><Ref t={h.id} /><br /><small>{h.what}</small></td><td className="num">{inch(h.x)}</td><td className="num">{inch(h.y)}</td><td>{h.dia}</td></tr>)}</tbody></table> : <p>No holes in this door.</p>}<p className="muted">Measured from the centre of the door. Check that each part clears what sits behind it before you punch.</p></div>}</div></div>;
}

/* ---------------------------------------------------------- order list */
const lineCsv = (l: Line) => [l.group, l.mfr, l.mpn, l.name, l.need, l.unit, l.order, l.pack, l.price?.usd ?? '', l.usd?.toFixed(2) ?? '', l.price ? `${l.price.on}${l.price.est ? ' (approximate)' : ''}` : 'no price found', l.price?.src ?? '', l.refs.join(' '), [l.retired ? `Discontinued ${l.retired.on}${l.retired.use ? `, use ${l.retired.use}` : ''}` : '', l.note ?? ''].filter(Boolean).join('. ')];
export const orderCsv = (pr: Parameters<typeof order>[0]) => { const o = order(pr); return csv([['Group', 'Maker', 'Part number', 'Description', 'Panel needs', 'Unit', 'Order', 'Pack of', 'Price each USD', 'Total USD', 'Price date', 'Price source', 'References', 'Notes'], ...o.lines.map(lineCsv), ...o.field.map(lineCsv)]); };
const Row = ({ l }: { l: Line }) => <tr><td className="num">{l.order}{l.unit !== 'each' ? ` ${l.unit}` : ''}{l.pack > 1 && l.unit === 'each' && <><br /><small>pack{l.order > 1 ? 's' : ''} of {l.pack}</small></>}</td><td><b>{l.mpn}</b><br /><small>{l.mfr}</small></td><td>{l.name}{l.pack > 1 && l.unit === 'each' && <><br /><small>The panel uses {l.need}</small></>}{l.note && <><br /><small>{l.note}</small></>}{l.retired && <><br /><span className="sev warn"><Icon n="bad" s={15} />Discontinued{l.retired.use ? `. Use ${getPart(l.retired.use).mpn}` : ''}</span></>}</td><td className="num">{l.usd == null ? <span className="muted">No price</span> : <b>{usd(l.usd)}</b>}{l.price && <><br /><small><a href={l.price.src} target="_blank" rel="noreferrer">{l.price.est ? 'about ' : ''}{usd(l.price.usd)} {l.unit === 'ft' ? `per ${l.pack} ft` : l.pack > 1 ? 'a pack' : 'each'}</a></small></>}</td><td>{l.refs.map(x => <Ref key={x} t={x} />)}</td></tr>;
export function OrderTab() {
  const a = useApp(), o = useMemo(() => order(a.pr), [a.pr]), head = <thead><tr><th className="num">Order</th><th>Part number</th><th>Description</th><th className="num">Total</th><th>References</th></tr></thead>;
  return <div className="pad"><div className="row wrap"><button type="button" onClick={() => offer(`${slug(a.pr.name)}-order.csv`, orderCsv(a.pr), 'text/csv')}><Icon n="down" s={16} />Order list as CSV</button><span><b>{usd(Math.round(o.usd))}</b> for the lines with a price. <span className="muted">{o.unpriced} without one.{o.oldest ? ` Prices were read from the makers' sheets; the oldest is dated ${o.oldest}.` : ''} Wire is costed by the foot used, though it is sold by the spool. Tax, freight and labour are extra.</span></span></div>
    <div className="wide"><table className="t order">{head}{[...new Set(o.lines.map(l => l.group))].map(g => <tbody key={g}><tr><th colSpan={5}>{g}</th></tr>{o.lines.filter(l => l.group === g).map(l => <Row key={l.mpn} l={l} />)}</tbody>)}</table></div>
    {!!o.field.length && <><h3>Devices you choose</h3><p className="muted">These depend on your machine, so only the ratings are given. Pick real ones to match, then set their ratings in the inspector and run the design check again.</p><div className="wide"><table className="t order">{head}<tbody>{o.field.map(l => <Row key={l.mpn} l={l} />)}</tbody></table></div></>}</div>;
}

import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Icon, Seg } from '../ui/bits';
import { Menu } from '../ui/shell';
import { BEFORE_POWER, BREATH, cue, quiet, SEATED, useQuiet, type Moment } from './state';
import breathStill from './img/breath.jpg?inline';
import openStill from './img/switch_open.jpg?inline';
import shutStill from './img/switch_shut.jpg?inline';
import currentStill from './img/current.jpg?inline';
import mendStill from './img/mend.jpg?inline';
import './quiet.css';

type Name = 'breath' | 'switch' | 'current' | 'mend';
const STILL: Record<Name, string> = { breath: breathStill, switch: openStill, current: currentStill, mend: mendStill };
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** The films sit beside the page in quiet/. Fetching one whole makes it loop without a hitch; opened straight from disk, where fetch is refused, the player reads the file itself. */
const films = new Map<Name, Promise<string>>();
const film = (n: Name) => { let f = films.get(n); if (!f) { const src = `quiet/${n}.mp4`; films.set(n, (f = location.protocol === 'file:' ? Promise.resolve(src) : fetch(src).then(r => { if (!r.ok) throw new Error(String(r.status)); return r.blob(); }).then(b => URL.createObjectURL(new Blob([b], { type: 'video/mp4' }))).catch(() => src))); } return f; };

function Film({ name, loop = false, play = true, rate = 1, still, onTime, onEnd }: { name: Name; loop?: boolean; play?: boolean; rate?: number; still?: string; onTime?: (t: number, len: number) => void; onEnd?: () => void }) {
  const v = useRef<HTMLVideoElement>(null), [src, setSrc] = useState<string | null>(null), [bad, setBad] = useState(false), cb = useRef({ onTime, onEnd }); cb.current = { onTime, onEnd }; const flat = calm() || bad;
  useEffect(() => { if (calm()) return; let on = true; film(name).then(u => on && setSrc(u)); return () => { on = false; }; }, [name]);
  useEffect(() => { const e = v.current; if (!e || !src || flat) return; e.playbackRate = rate; if (play) e.play().catch(() => setBad(true)); else e.pause(); }, [src, play, rate, flat]);
  // Without a film the same moments still have to pass, so a clock stands in for it.
  useEffect(() => { if (!flat || !play) return; const t0 = performance.now(), len = loop ? BREATH : 1.2, id = setInterval(() => { const t = ((performance.now() - t0) / 1000) * (loop ? rate : 1); cb.current.onTime?.(loop ? t % len : t, len); if (!loop && t >= len) { clearInterval(id); cb.current.onEnd?.(); } }, 100); return () => clearInterval(id); }, [flat, play, rate, loop]);
  useEffect(() => { if (flat || !play) return; let id = 0; const f = () => { const e = v.current; if (e && e.duration) cb.current.onTime?.(e.currentTime, e.duration); id = requestAnimationFrame(f); }; id = requestAnimationFrame(f); return () => cancelAnimationFrame(id); }, [flat, play, src]);
  return <div className="film" aria-hidden="true"><img className={name} src={still ?? STILL[name]} alt="" />{src && !flat && <video className={name} ref={v} src={src} muted playsInline loop={loop} preload="auto" poster={still ?? STILL[name]} onError={() => setBad(true)} onEnded={() => cb.current.onEnd?.()} />}</div>;
}

function Breath() {
  const [min, setMin] = useState('1'), [pace, setPace] = useState('6'), [play, setPlay] = useState(true), [word, setWord] = useState('Breathe in'), [left, setLeft] = useState(60), done = left <= 0;
  useEffect(() => { if (!play || done) return; const id = setInterval(() => setLeft(s => Math.max(0, s - 1)), 1000); return () => clearInterval(id); }, [play, done]);
  return <><Film name="breath" loop play={play} rate={+pace / 6} onTime={t => setWord(cue(t))} />
    <div className="qsay"><h2 aria-live="off">{done ? 'Ready when you are' : play ? word : 'Paused'}</h2>
      <p>{done ? 'What is the one thing on this panel that most needs your attention?' : `Follow the copper ring. ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')} left`}</p>
      <div className="row wrap mid"><Seg label="Length" v={min} set={m => { setMin(m); setLeft(+m * 60); }} opts={[['1', '1 min'], ['3', '3 min'], ['5', '5 min']]} /><Seg label="Breaths a minute" v={pace} set={setPace} opts={[['5', '5 a minute'], ['6', '6'], ['7', '7']]} /><button type="button" onClick={() => setPlay(!play)}><Icon n={play ? 'pause' : 'play'} s={16} />{play ? 'Pause' : 'Go on'}</button><button type="button" className="go" onClick={() => quiet.close()}>Start building</button></div>
      <small>If you feel light-headed, breathe as you normally do.</small></div></>;
}

function Before({ m }: { m: Extract<Moment, { k: 'switch' }> }) {
  const [n, setN] = useState(0), [shut, setShut] = useState(false), did = useRef(false), last = n === BEFORE_POWER.length, go = () => { if (!did.current) { did.current = true; m.go(); } };
  return <><Film name="switch" play={shut} still={shut && calm() ? shutStill : undefined} onTime={(t, len) => { if (t / len >= SEATED) go(); }} onEnd={() => { go(); setTimeout(() => quiet.close(), 900); }} />
    <div className="qsay">{shut ? <h2>Closing</h2> : last ? <><h2>Ready to close</h2><p>{m.supply}. {m.findings}</p></> : <><h2 className="ask">{BEFORE_POWER[n]}</h2><ol className="beads" aria-label={`Step ${n + 1} of ${BEFORE_POWER.length}`}>{BEFORE_POWER.map((_, i) => <li key={i} className={i < n ? 'on' : i === n ? 'now' : ''} />)}</ol></>}
      {!shut && <div className="row wrap mid">{last ? <button type="button" className="go" autoFocus key="shut" onClick={() => setShut(true)}>Close the switch</button> : <button type="button" className="go" autoFocus key="yes" onClick={() => setN(n + 1)}>Yes</button>}<button type="button" onClick={() => quiet.close()}>Not yet</button><button type="button" onClick={() => { go(); quiet.close(); }}>Skip and switch on</button></div>}
      {!shut && <small>In plain words from OSHA 29 CFR 1910.333(b)(2)(v). This is practice: on a real panel, follow your site's written procedure.</small>}</div></>;
}

function Result({ m }: { m: Extract<Moment, { k: 'result' }> }) {
  const bad = m.list.filter(x => !x.pass), n = m.list.length;
  return bad.length ? <><Film name="mend" /><div className="qsay"><h2>{bad.length === n ? (n === 1 ? 'The test failed' : `All ${n} tests failed`) : `${bad.length} of ${n} tests failed`}</h2><ul>{bad.slice(0, 3).map(x => <li key={x.id}><b>{x.name}</b>{x.at && <span>{x.at}</span>}</li>)}{bad.length > 3 && <li>and {bad.length - 3} more</li>}</ul><p>Before you change anything: what did you expect to happen at that step?</p>
    <div className="row wrap mid"><button type="button" className="go" autoFocus onClick={() => { m.open(bad[0].id); quiet.close(); }}>Show me the step</button><button type="button" onClick={() => quiet.close()}>Close</button></div></div></>
    : <><Film name="current" loop /><div className="qsay"><h2>{n === 1 ? 'The test passed' : `All ${n} tests passed`}</h2><p>What did these tests not ask? The Faults tab breaks one part at a time to find out.</p><div className="row wrap mid"><button type="button" className="go" autoFocus onClick={() => quiet.close()}>Keep building</button></div></div></>;
}

/** Full-screen moments. Esc always leaves, and nothing in the simulator waits on them except the pause you asked for. */
export function QuietMoments() {
  const q = useQuiet(), r = useRef<HTMLDialogElement>(null), m = q.show;
  useEffect(() => { if (m && !r.current?.open) r.current?.showModal(); if (!m) r.current?.close(); }, [m]);
  return <dialog ref={r} className="quiet" aria-label="Quiet moment" onClose={() => q.show && q.close()} onKeyDown={e => e.stopPropagation()}>{m && <>{m.k === 'breath' ? <Breath /> : m.k === 'switch' ? <Before m={m} /> : <Result m={m} />}<button type="button" className="ic shut" aria-label="Close" onClick={() => q.close()}><Icon n="x" /></button></>}</dialog>;
}

export function QuietMenu(): ReactNode {
  const q = useQuiet();
  return <Menu label={<span className={`qm ${q.on ? 'on' : ''}`}><i />Quiet</span>}>{q.on ? <><button type="button" onClick={() => q.open({ k: 'breath' })}><b>Take a breath</b><small>A minute, or a few, at an easy pace.</small></button><button type="button" onClick={() => q.set(false)}><b>Leave Quiet mode</b><small>Back to the plain workshop.</small></button></> : <button type="button" onClick={() => q.start()}><b>Start Quiet mode</b><small>Settle with a minute of slow breathing, then build in porcelain and copper. It pauses you before the mains goes on, and marks how your tests turn out.</small></button>}</Menu>;
}

import { useEffect, useRef, useState } from 'react';
import { Icon } from '../ui/bits';
import { bench, useBench } from './store';
import { worst, type Diff, type Film, type Sev } from './judge';

/** The films, and what to watch for as each one plays. Times are fractions of the film. */
export const FILMS: Record<Film, { title: string; alt: string; beats: [number, string][] }> = {
  rail: { title: 'Fixing a rail', alt: 'A slotted steel rail is laid on a white plate and screwed down.', beats: [] },
  snap: { title: 'Snapping a part on', alt: 'A part hooks over the top edge of the rail, swings down and clicks.', beats: [] },
  punch: { title: 'Punching a clean hole', alt: 'A knockout punch is drawn through sheet steel, leaving a round hole.', beats: [] },
  strip: { title: 'Stripping wire', alt: 'Insulation is cut round and pulled off, leaving whole copper strands.', beats: [] },
  clamp: { title: 'Making a joint', alt: 'A stripped wire enters a screw clamp, cut open to show the copper, and the screw closes on it.', beats: [] },
  gland: { title: 'Sealing a cable', alt: 'A cable passes through a cord grip, cut open to show the rubber closing on the jacket.', beats: [] },
};
const got = new Map<string, Promise<string | null>>();
/** Films and pictures travel beside the page. A copy opened on its own, without them, simply leaves them out. */
const media = (name: string, type: string) => { let f = got.get(name); if (!f) { const src = `how/${name}`; got.set(name, (f = location.protocol === 'file:' ? Promise.resolve(src) : fetch(src).then(r => { if (!r.ok || r.headers.get('content-type')?.includes('html')) throw new Error(); return r.blob(); }).then(b => URL.createObjectURL(new Blob([b], { type }))).catch(() => null))); } return f; };
const useMedia = (name: string | null, type: string) => { const [s, set] = useState<{ n: string | null; u: string | null }>({ n: null, u: null }); useEffect(() => { let on = true; if (name) void media(name, type).then(u => on && set({ n: name, u })); return () => { on = false; }; }, [name, type]); return s.n === name ? s.u : null; };
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

export function FilmView({ n }: { n: Film }) {
  const src = useMedia(`${n}.mp4`, 'video/mp4'), f = FILMS[n], [t, setT] = useState(0), [bad, setBad] = useState(false), v = useRef<HTMLVideoElement>(null), [stopped, stop] = useState(calm());
  useEffect(() => { const x = v.current; if (x && !stopped) void x.play().catch(() => stop(true)); }, [src, stopped]);
  if (!src || bad) return null; const i = f.beats.reduce((a, b, k) => (t >= b[0] ? k : a), 0);
  return <figure className="howto"><video ref={v} src={src} muted playsInline loop preload="auto" aria-label={f.alt} onError={() => setBad(true)} onTimeUpdate={e => { const d = e.currentTarget.duration; if (d) setT(e.currentTarget.currentTime / d); }} />
    <figcaption><button type="button" className="ic" aria-label={stopped ? 'Play the film' : 'Pause the film'} onClick={() => { const x = v.current!; if (stopped) { void x.play(); stop(false); } else { x.pause(); stop(true); } }}><Icon n={stopped ? 'play' : 'pause'} s={15} /></button><span><b>{f.title}</b>{f.beats.length > 0 && <span className="beat">{f.beats[i][1]}</span>}</span></figcaption></figure>;
}
function Pics({ p }: { p: NonNullable<Diff['pics']> }) {
  const a = useMedia(`${p.yours}.jpg`, 'image/jpeg'), b = useMedia(`${p.right}.jpg`, 'image/jpeg'); if (!a || !b) return null;
  return <div className="pics">{[[a, 'Yours'], [b, 'Right']].map(([u, c]) => <figure key={c}><img src={u} alt={`${c}. ${p.note}`} /><figcaption>{c}</figcaption></figure>)}<small>{p.note}.</small></div>;
}

const WORD: Record<Sev, string> = { right: 'Right', note: 'Your call', wrong: 'Needs fixing', danger: 'Dangerous' };
export const Mark = ({ s, text }: { s: Sev; text?: string }) => <span className="mark" data-s={s}><Icon n={s === 'right' ? 'ok' : s === 'note' ? 'info' : 'bad'} s={15} />{text ?? WORD[s]}</span>;

/** What you did beside how it should be, with why it matters. */
export function DiffCard({ d }: { d: Diff }) {
  const a = useBench(), s = worst(d), playing = a.film === d.film, src = useMedia(d.film ? `${d.film}.mp4` : null, 'video/mp4');
  return <section className="diffcard" data-s={s} aria-live="polite"><header><h3>{d.title}</h3><Mark s={s} /></header>
    {d.pics && d.pics.yours !== d.pics.right && <Pics p={d.pics} />}
    <table className="t"><thead><tr><th><span className="sr">What</span></th><th>Yours</th><th>Right</th></tr></thead><tbody>{d.rows.map(r => <tr key={r.what} data-s={r.sev}><th scope="row">{r.what}</th><td>{r.sev !== 'right' && <Icon n={r.sev === 'note' ? 'info' : 'bad'} s={13} />}{r.yours}</td><td>{r.right}</td></tr>)}</tbody></table>
    {d.why.map(w => <p key={w}>{w}</p>)}{d.src && <p className="src">Source: {/^https?:/.test(d.src) ? <a href={d.src} target="_blank" rel="noreferrer">the maker's document</a> : d.src}.</p>}
    {d.film && src && (playing ? <FilmView key={d.film} n={d.film} /> : <button type="button" onClick={() => bench.playFilm(d.film!)}><Icon n="play" s={15} />See how it is done</button>)}
  </section>;
}

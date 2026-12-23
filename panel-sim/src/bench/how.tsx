import { useEffect, useRef, useState } from 'react';
import { Icon } from '../ui/bits';
import { bench, useBench } from './store';
import { worst, type Diff, type Film, type Sev } from './judge';

/** The films, and what to watch for as each one plays. Each step starts at a fraction of the film. */
export const FILMS: Record<Film, { title: string; alt: string; beats: [number, string][] }> = {
  rail: { title: 'Fixing a rail', alt: 'A slotted steel rail is laid on a white plate and screwed down.', beats: [[0, 'Lay the rail on its line, with a slot over each tapped hole.'], [36 / 130, 'Start both screws, with a washer under each head.'], [55 / 130, 'Tighten one, check the rail is still on the line, then tighten the other.'], [110 / 130, 'Both tight, and the rail sits flat on the plate.']] },
  snap: { title: 'Snapping a part on', alt: 'A part hooks over the top edge of the rail, swings down and clicks.', beats: [[0, 'Tilt the part and hook its top edge over the rail.'], [41 / 112, 'Swing it down until the spring foot meets the lower edge.'], [53 / 112, 'Press. The foot slides down and squeezes its spring.'], [74 / 112, 'It clicks under the edge. Tug the bottom: it should stay.']] },
  punch: { title: 'Punching a clean hole', alt: 'A knockout punch is drawn through sheet steel, cut open to show the cutter and die. The edge is scraped clean and a button is fitted.', beats: [[0, 'Mark the centre and dimple it, so the drill cannot wander.'], [17 / 150, 'Drill the pilot hole the draw stud needs.'], [47 / 150, 'One common way: the cutter behind the door, the die in front, on one stud.'], [70 / 150, 'Tighten. The cutter is drawn through the steel into the die.'], [101 / 150, 'Take the tool off. The cut-out piece comes away inside the die.'], [111 / 150, 'Scrape the burr off all the way round.'], [122 / 150, 'Fit the button, its seal and its ring nut. The buttons on this job have a small clamp screw instead.']] },
  strip: { title: 'Stripping and crimping', alt: 'Insulation is cut round and pulled off, leaving whole copper strands. A ferrule is slid on and crimped.', beats: [[0, 'Pick the notch for this wire size, and strip the length the maker asks for.'], [15 / 130, 'The blades cut the insulation all round and stop short of the copper.'], [21 / 130, 'Pull it off straight. No strand should be nicked or missing.'], [41 / 130, 'Twist the strands with your fingers, the way they already lie.'], [57 / 130, 'If the terminal takes a ferrule, slide one on until the strands reach its end.'], [74 / 130, 'Crimp the barrel with the tool made for it.'], [101 / 130, 'Check it: no loose strand, and no bare copper behind the collar.']] },
  clamp: { title: 'Making a joint', alt: 'A stripped wire enters a screw clamp, cut open to show the copper, and the screw closes on it.', beats: [[0, 'Push the wire in until the insulation meets the clamp.'], [25 / 130, 'Use a driver that fills the slot.'], [34 / 130, 'Turn clockwise. The cage rises and lifts the copper to the bar.'], [69 / 130, "Tighten to the maker's figure. The strands press flat."], [95 / 130, 'Take the driver out and tug the wire. Nothing should move inside.']] },
  gland: { title: 'Sealing a cable', alt: 'A cable passes through a cord grip, cut open to show the rubber closing on the jacket.', beats: [[0, 'Push the cable in until the jacket is past the grip.'], [40 / 126, 'Turn the domed nut clockwise.'], [59 / 126, 'The fingers close and press the rubber on to the jacket.'], [94 / 126, "Tighten to the maker's figure and tug. The cable should not slide."]] },
};
const got = new Map<string, Promise<string | null>>();
/** Films and pictures travel beside the page. A copy opened on its own, without them, simply leaves them out. */
const media = (name: string, type: string) => { let f = got.get(name); if (!f) { const src = `how/${name}`; got.set(name, (f = location.protocol === 'file:' ? Promise.resolve(src) : fetch(src).then(r => { if (!r.ok || r.headers.get('content-type')?.includes('html')) throw new Error(); return r.blob(); }).then(b => URL.createObjectURL(new Blob([b], { type }))).catch(() => null))); } return f; };
const useMedia = (name: string | null, type: string) => { const [s, set] = useState<{ n: string | null; u: string | null }>({ n: null, u: null }); useEffect(() => { let on = true; if (name) void media(name, type).then(u => on && set({ n: name, u })); return () => { on = false; }; }, [name, type]); return s.n === name ? s.u : null; };
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Long enough to read a line and look back at the picture. */
const READ = (t: string) => 900 + t.length * 45;
export function FilmView({ n }: { n: Film }) {
  const src = useMedia(`${n}.mp4`, 'video/mp4'), f = FILMS[n], [i, setI] = useState(0), [bad, setBad] = useState(false), v = useRef<HTMLVideoElement>(null), [stopped, stop] = useState(calm()), at = useRef({ i: 0, since: 0 });
  const jump = (k: number) => { const x = v.current; at.current = { i: k, since: performance.now() }; setI(k); if (x?.duration) x.currentTime = Math.min(f.beats[k][0] * x.duration + (stopped ? 0.35 * ((f.beats[k + 1]?.[0] ?? 1) - f.beats[k][0]) * x.duration : 0.01), x.duration - 0.02); };
  // The film waits at the end of each step until there has been time to read it.
  useEffect(() => {
    const x = v.current; if (!x || stopped) return; let on = true, id = 0; at.current.since = performance.now(); void x.play().catch(() => on && stop(true));
    const tick = () => { if (!on) return; id = requestAnimationFrame(tick); const d = x.duration, s = at.current; if (!d) return; const end = s.i + 1 < f.beats.length ? f.beats[s.i + 1][0] * d : d - 0.06; if (x.currentTime < end) { if (x.paused && !x.seeking) void x.play().catch(() => on && stop(true)); return; }
      if (performance.now() - s.since < READ(f.beats[s.i][1])) { if (!x.paused) x.pause(); return; } const k = (s.i + 1) % f.beats.length; at.current = { i: k, since: performance.now() }; setI(k); if (!k) x.currentTime = 0; };
    id = requestAnimationFrame(tick); return () => { on = false; cancelAnimationFrame(id); x.pause(); };
  }, [src, stopped, f]);
  if (!src || bad) return null;
  return <figure className="howto"><video ref={v} src={src} muted playsInline preload="auto" aria-label={f.alt} onError={() => setBad(true)} />
    <figcaption><div className="row"><b>{f.title}</b><span className="dots">{f.beats.length > 1 && f.beats.map(([, t], k) => <button key={k} type="button" aria-label={`Step ${k + 1}: ${t}`} aria-current={k === i || undefined} onClick={() => jump(k)} />)}</span><button type="button" className="ic" aria-label={stopped ? 'Play the film' : 'Pause the film'} onClick={() => stop(!stopped)}><Icon n={stopped ? 'play' : 'pause'} s={15} /></button></div><p className="beat">{f.beats[i][1]}</p></figcaption></figure>;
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

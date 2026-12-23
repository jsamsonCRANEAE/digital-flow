import { LIGHTS, lighting, useLighting, type LightKey } from './light';
import './light.css';

/** Turns ray tracing on, shows how far the picture has got, and sets the light in the room. */
export function LightBar({ ready, lamps }: { ready: () => void; lamps?: boolean }) {
  const l = useLighting(), pct = Math.round(l.done * 100), note = !l.on ? '' : l.status === 'no' ? 'not here' : l.status === 'work' ? `${pct} %` : l.status === 'done' ? 'done' : 'live';
  return <div className="lightbar"><button type="button" aria-pressed={l.on} title={l.status === 'no' ? 'The graphics in this browser cannot ray trace.' : 'Follows light rays bounce by bounce once the view is still.'} onClick={() => { if (!l.on) ready(); lighting.set({ on: !l.on }); }}>Ray trace{note && <small>{note}</small>}{l.on && l.status === 'work' && <i style={{ width: `${pct}%` }} />}</button>
    <select id="room-light" aria-label="Light in the room" value={l.light === 'lamps' && !lamps ? 'shop' : l.light} onChange={e => lighting.set({ light: e.target.value as LightKey })}>{(Object.keys(LIGHTS) as LightKey[]).filter(k => lamps || k !== 'lamps').map(k => <option key={k} value={k}>{LIGHTS[k].name}</option>)}</select></div>;
}

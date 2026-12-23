import { useSyncExternalStore } from 'react';

/** One failed or passed test, in the words the overlay needs. */
export interface Outcome { id: string; name: string; pass: boolean; at?: string }
export type Moment = { k: 'breath' } | { k: 'switch'; supply: string; findings: string; go: () => void } | { k: 'result'; list: Outcome[]; open: (id: string) => void };

/** The steps OSHA puts before re-energising, in its order: 29 CFR 1910.333(b)(2)(v)(A) to (D), in plain words. */
export const BEFORE_POWER = [
  'Tools, jumpers, shorts and grounds are out. A qualified person has tested and inspected it.',
  'Everyone who could be hurt has been warned to stay clear.',
  'Each lock and tag was taken off by the person who put it on.',
  'You have looked, and everyone is clear.',
];
/** Seconds in and out for one breath at the film's own pace of six a minute. */
export const INHALE = 4, BREATH = 10;
/** The cue for a moment in the breathing film. */
export const cue = (t: number) => (t % BREATH < INHALE ? 'Breathe in' : 'Breathe out');
/** How far through the film the blade is home in the jaws, from the scene's own easing. The mains must not come on sooner. */
export const SEATED = 0.72;

const KEY = 'dryrun.quiet';
class Quiet {
  on = false; show: Moment | null = null; private subs = new Set<() => void>(); private n = 0;
  constructor() { try { this.on = localStorage.getItem(KEY) === '1'; } catch { /* starts off */ } this.mark(); }
  private mark() { if (typeof document !== 'undefined') document.documentElement.toggleAttribute('data-quiet', this.on); }
  private emit() { this.n++; for (const f of this.subs) f(); }
  sub = (f: () => void) => { this.subs.add(f); return () => void this.subs.delete(f); };
  ver = () => this.n;
  set(on: boolean) { this.on = on; try { localStorage.setItem(KEY, on ? '1' : '0'); } catch { /* not kept */ } this.mark(); this.emit(); }
  start() { this.set(true); this.open({ k: 'breath' }); }
  open(m: Moment) { this.show = m; this.emit(); }
  close() { this.show = null; this.emit(); }
}
export const quiet = new Quiet();
export const useQuiet = () => { useSyncExternalStore(quiet.sub, quiet.ver); return quiet; };

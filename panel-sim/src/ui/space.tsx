import { useSyncExternalStore } from 'react';
import { Seg } from './bits';

export type Space = 'panel' | 'lab';
const KEY = 'dryrun.space'; let cur: Space = 'lab'; const subs = new Set<() => void>();
try { const h = location.hash.slice(1), s = h === 'panel' || h === 'lab' ? h : localStorage.getItem(KEY); if (s === 'panel' || s === 'lab') cur = s; } catch { /* first visit */ }
export const setSpace = (s: Space) => { cur = s; try { localStorage.setItem(KEY, s); } catch { /* not kept */ } for (const f of subs) f(); };
export const getSpace = () => cur;
export const useSpace = () => useSyncExternalStore(f => { subs.add(f); return () => void subs.delete(f); }, () => cur);
/** Switches between wiring one control panel and planning the lab around it. */
export const SpaceSwitch = () => <div className="space"><Seg<Space> label="Workspace" v={useSpace()} set={setSpace} opts={[['lab', 'Lab'], ['panel', 'Panel']]} /></div>;

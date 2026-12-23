import { useSyncExternalStore } from 'react';
import { Seg } from './bits';

export type Space = 'panel' | 'lab' | 'bench';
const ALL: Space[] = ['lab', 'panel', 'bench'];
const KEY = 'dryrun.space'; let cur: Space = 'lab'; const subs = new Set<() => void>();
try { const h = location.hash.slice(1), s = [h, localStorage.getItem(KEY)].find(x => ALL.includes(x as Space)); if (s) cur = s as Space; } catch { /* first visit */ }
export const setSpace = (s: Space) => { cur = s; try { localStorage.setItem(KEY, s); } catch { /* not kept */ } for (const f of subs) f(); };
export const getSpace = () => cur;
export const useSpace = () => useSyncExternalStore(f => { subs.add(f); return () => void subs.delete(f); }, () => cur);
/** Switches between planning the lab, designing a control panel, and building that panel by hand. */
export const SpaceSwitch = () => <div className="space"><Seg<Space> label="Workspace" v={useSpace()} set={setSpace} opts={[['lab', 'Lab'], ['panel', 'Panel'], ['bench', 'Workbench']]} /></div>;

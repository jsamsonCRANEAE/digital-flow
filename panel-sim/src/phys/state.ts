import { useSyncExternalStore } from 'react';
import { relaxedSimdSupported } from '@cognipilot/rumoca/diffsol';
import { app } from '../ui/store';
import { blocked, engine, module } from './engine';
import Worker from './wave.worker?worker&inline';
import type { Ask } from './wave.worker';
import type { Curves, WaveKind } from './wave-specs';

type Phase = 'off' | 'load' | 'start' | 'on' | 'bad';
class PhysState {
  phase: Phase = 'off'; got = 0; total = 0; msg = ''; ver = 0; private subs = new Set<() => void>();
  page: 'machines' | 'waves' | 'own' = 'machines'; wave: WaveKind = 'ssr';
  sub = (f: () => void) => { this.subs.add(f); return () => this.subs.delete(f); };
  emit() { this.ver++; for (const f of this.subs) f(); }
  set(p: Partial<PhysState>) { Object.assign(this, p); this.emit(); }
  private track = (done: number, total: number) => { if (total && done - this.got < total / 100 && done < total) return; this.set({ got: done, total }); };
  async on() {
    if (this.phase === 'load' || this.phase === 'start') return; this.set({ phase: 'load', got: 0, total: 0, msg: '' });
    try { const make = await engine(this.track); this.set({ phase: 'start' }); await new Promise(r => setTimeout(r, 60)); app.setPhys(make); this.set({ phase: 'on' }); }
    catch (e) { app.setPhys(null); this.set({ phase: 'bad', msg: (e as Error).message }); }
  }
  off() { app.setPhys(null); this.set({ phase: 'off' }); }

  /* ------------------------------------------------------------ waveforms run beside the page, so it never freezes */
  private w: Worker | null = null; private n = 0; private wait = new Map<number, [(c: Curves) => void, (e: Error) => void]>(); private sent = false; busy: string | null = null;
  noWaves(): string | null { return blocked() ?? (relaxedSimdSupported() ? null : 'This browser lacks "relaxed SIMD", which the waveform solver needs. Current Chrome and Edge have it. The machines still work.'); }
  private async ask(q: Record<string, unknown>): Promise<Curves> {
    const no = this.noWaves(); if (no) throw new Error(no);
    this.set({ busy: 'Fetching the solver', got: 0, total: 0 }); const engineM = await module('engine', this.track); this.set({ got: 0, total: 0 }); const waves = await module('waves', this.track); this.set({ busy: 'Working it out', total: 0 });
    if (!this.w) { this.w = new Worker(); this.sent = false; this.w.onmessage = (e: MessageEvent<{ id: number; ok?: Curves; bad?: string }>) => { const p = this.wait.get(e.data.id); this.wait.delete(e.data.id); if (e.data.ok) p?.[0](e.data.ok); else p?.[1](new Error(e.data.bad)); }; this.w.onerror = e => { for (const [, p] of this.wait) p[1](new Error(e.message || 'The solver stopped.')); this.wait.clear(); this.w?.terminate(); this.w = null; }; }
    const id = ++this.n, m = { id, ...q, ...(this.sent ? {} : { engine: engineM, waves }) } as Ask; this.sent = true;
    return new Promise((ok, no) => { this.wait.set(id, [ok, no]); this.w!.postMessage(m); });
  }
  async run(q: { op: 'wave'; model: string; params: Record<string, number | boolean>; tEnd: number; dt: number; want: string[] } | { op: 'own'; src: string; name: string; tEnd: number }) { try { return await this.ask(q); } finally { this.set({ busy: null }); } }
  /** Stops a run that takes too long. */
  halt() { this.w?.terminate(); this.w = null; for (const [, p] of this.wait) p[1](new Error('Stopped.')); this.wait.clear(); }
}
export const phys = new PhysState();
export const usePhys = () => { useSyncExternalStore(phys.sub, () => phys.ver); return phys; };

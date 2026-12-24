import { getPart } from '../catalog';
import { curveAt, OL_RANGES } from '../catalog/sourced';
import { derateAt } from '../catalog/curve';
import { costOf } from './price';

export interface Option { part: string; usd: number | null; ok: boolean; why: string }
export interface Pick {
  key: string;
  /** What kind of part it is, and what it serves. */
  role: string; serves: string; devs: string[];
  part: string; why: string; options: Option[];
  /** True when the user chose something other than the designer's pick. */
  mine: boolean; best: string;
}

/** Runs the rules for one part and keeps every candidate with its verdict, so the choice can be argued with. */
export class Picker {
  list: Pick[] = [];
  constructor(readonly over: Record<string, string>) {}
  add(key: string, role: string, serves: string, devs: string[], why: string, options: [part: string, ok: boolean, why: string][], rank?: (a: string) => number): string {
    const o: Option[] = options.map(([part, ok, w]) => ({ part, ok, why: w, usd: costOf(part) })), good = o.filter(x => x.ok);
    if (!good.length) throw new Error(`No ${role.toLowerCase()} in the catalog suits ${serves}`);
    const score = rank ?? ((p: string) => o.find(x => x.part === p)!.usd ?? 1e6);
    const best = good.reduce((a, b) => (score(b.part) < score(a.part) ? b : a)).part, mine = this.over[key], use = good.some(x => x.part === mine) ? mine : best;
    this.list.push({ key, role, serves, devs, part: use, why, options: o, mine: use !== best, best });
    return use;
  }
}
const f = (n: number) => (n >= 10 ? n.toFixed(0) : n.toFixed(1).replace(/\.0$/, ''));

export const derate = derateAt;
export function pickSupply(P: Picker, three: boolean, amps: number, t: number): string {
  const ids = three ? ['psr-24-120-3', 'psr-24-240-3', 'psr-24-480-3'] : ['psa-24-75', 'psa-24-120', 'psa-24-240', 'psa-24-480'];
  return P.add('ps', '24 V supply', 'Everything on 24 V', ['PS1'], `The 24 V loads add up to ${f(amps)} A. This one carries that at 80 % or less with the box at ${t.toFixed(0)} °C.${three ? ' It runs straight from three-phase 480 V, so there is no control transformer to buy or cool.' : ''}`,
    ids.map(id => { const p = getPart(id).p, can = p.iout * derate(p.derate, t) * 0.8; return [id, can >= amps, can >= amps ? `${f(can)} A usable, ${Math.round((amps / can) * 80)} % loaded` : `Only ${f(can)} A usable at ${t.toFixed(0)} °C`]; }));
}
export function pickSsr(P: Picker, key: string, serves: string, dev: string, amps: number, t: number): string {
  return P.add(key, 'Solid state relay', serves, [dev], `${f(amps)} A heater. The rating on the label is for a cooler room: what counts is what it carries at ${t.toFixed(0)} °C inside the box.`,
    [15, 25, 30, 40, 50].map(a => { const id = `grsh-${a}`, p = getPart(id).p, can = curveAt(p.curve, t), tj = t + p.vf * amps * (p.rjc + p.heatsink), ok = can >= amps * 1.05 && tj <= 103; return [id, ok, ok ? `Carries ${f(can)} A at ${t.toFixed(0)} °C, junction near ${tj.toFixed(0)} °C` : can < amps * 1.05 ? `Only ${f(can)} A at ${t.toFixed(0)} °C` : `Junction would reach ${tj.toFixed(0)} °C`]; }));
}
const KC = ['kc-e02', 'kc-e03', 'kc-e04', 'kc-e05'];
export const pickContactor = (P: Picker, key: string, serves: string, devs: string[], amps: number, motor: boolean): string =>
  P.add(key, 'Contactor', serves, devs, motor ? `Motors arc hard when they are switched off, so the motor rating (AC-3) has to cover ${f(amps)} A, not the larger resistive figure.` : `Sized on the resistive rating with a quarter to spare over ${f(amps)} A. It only opens on a safety stop or a high limit; the solid state relay does the switching.`,
    KC.map(id => { const p = getPart(id).p, r = motor ? p.ac3 : p.amps, need = motor ? amps : amps * 1.25; return [id, r >= need, `${r} A ${motor ? 'motor duty' : 'resistive'}${r >= need ? '' : `, needs ${f(need)} A`}`]; }));
export const pickOverload = (P: Picker, key: string, serves: string, dev: string, flc: number): string =>
  P.add(key, 'Overload relay', serves, [dev], `The dial has to reach the motor's ${f(flc)} A. Set it to the nameplate of the motor you buy, which may differ from this table value.`,
    OL_RANGES.map(([n, lo, hi]) => { const ok = flc >= lo && flc <= hi; return [`ol-${n}`, ok, `Dial ${lo} to ${hi} A`] as [string, boolean, string]; }), id => { const p = getPart(id).p; return Math.abs((p.flaMin + p.flaMax) / 2 - flc); });
const C = [5, 10, 15, 20, 25, 30], D = [2, 3, 4, 5, 6, 8, 10, 13, 15, 16, 20, 25, 30];
export function pickHeaterBreaker(P: Picker, key: string, serves: string, dev: string, amps: number, poles: number): string {
  const best = C.find(a => a >= amps * 1.25)!;
  return P.add(key, 'Breaker', serves, [dev], `A heater runs for hours, so the breaker is at least 1.25 times ${f(amps)} A.${poles === 2 ? ' Two poles, because both wires to the heater are live.' : ''}`,
    C.map(a => [`mcb-c${a}-${poles}p`, a >= amps * 1.25 && a <= Math.max(best, amps * 2), a < amps * 1.25 ? `Below ${f(amps * 1.25)} A` : a > Math.max(best, amps * 2) ? 'Larger than the load needs, and needs thicker wire' : `${a} A`]), id => getPart(id).p.amps);
}
export function pickMotorBreaker(P: Picker, key: string, serves: string, dev: string, flc: number): string {
  const lo = flc * 1.4, hi = flc * 2.5, best = D.find(a => a >= lo)!;
  return P.add(key, 'Breaker', serves, [dev], `Curve D rides through starting current. NEC 430.52 allows up to 2.5 times the ${f(flc)} A full-load current; the overload relay, not this breaker, protects the motor.`,
    D.map(a => [`mcb-d${a}-3p`, a >= lo && (a <= hi || a === best), a < lo ? 'Would trip on starting' : a > hi && a !== best ? `Above 2.5 times full load` : `${a} A`]), id => getPart(id).p.amps);
}
export const pickDisconnect = (P: Picker, feeder: number, load: number, t: number): string =>
  P.add('disc', 'Main disconnect', 'The whole panel', ['DS1'], `The panel wants a ${feeder} A feeder. The handle comes through the door and takes a padlock, so whoever works inside controls the power. A switch at the head of a panel has to be a UL 98 one; the cheaper UL 508 kind is only for a single motor.`,
    [30, 60].map(a => { const id = `main-${a}`, can = a * (1 - 0.01 * Math.max(0, t - 40)); return [id, a >= feeder && can >= load, a < feeder ? `Below the ${feeder} A feeder` : can < load ? `Only ${f(can)} A at ${t.toFixed(0)} °C` : `${a} A, 600 VAC, UL 98`]; }));

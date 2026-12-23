import { costOf } from './price';

/** One signal the controller has to handle. `sdo` is an output whose load must die with the E-stop. */
export interface Sig { key: string; label: string; kind: 'di' | 'do' | 'sdo' | 'tc' | 'rtd' | 'ma'; npn?: boolean; amps?: number; group?: number }
export interface Chan { dev: string; tag: string; t: Record<string, string> }
export interface Mod { id: string; part: string; slot: number; desc: string }
/** Where a module's own supply and common terminals go: controller 24 V, 0 V, or one of the switched safe buses. */
export interface Common { ref: string; to: '24' | '0' | 'safe0' | 'safe1' }
export interface IoPlan {
  kind: 'click' | 'crio'; id: string; part: string; mods: Mod[]; at: Map<string, Chan>; commons: Common[];
  use: { what: string; used: number; total: number }[];
  /** Why this controller cannot do the job, if it cannot. */
  no?: string;
  usd: number | null;
}

const two = (n: number) => String(n).padStart(2, '0');
const chunk = <T,>(a: T[], n: number) => Array.from({ length: Math.ceil(a.length / n) }, (_, i) => a.slice(i * n, i * n + n));

export function planIo(kind: 'click' | 'crio', sigs: Sig[], spare: number, fast: boolean): IoPlan {
  const click = kind === 'click', id = click ? 'PLC1' : 'NI1', mods: Mod[] = [], at = new Map<string, Chan>(), commons: Common[] = [], use: IoPlan['use'] = [];
  const pad = (n: number) => (n ? Math.ceil(n * (1 + spare / 100) - 1e-9) : 0), of = (k: Sig['kind']) => sigs.filter(s => s.kind === k);
  const mod = (part: string, desc: string) => { const m = { id: `IO${mods.length + 1}`, part, slot: mods.length + 1, desc }; mods.push(m); return m; };
  const put = (s: Sig, dev: string, tag: string, t: Record<string, string>) => at.set(s.key, { dev, tag, t: Object.fromEntries(Object.entries(t).map(([k, v]) => [k, `${dev}:${v}`])) });
  const com = (dev: string, term: string, to: Common['to']) => { const ref = `${dev}:${term}`; if (!commons.some(c => c.ref === ref)) commons.push({ ref, to }); };
  const di = of('di'), dout = of('do'), sdo = of('sdo');

  if (click) {
    /* Inputs come in isolated groups of four, so sinking and sourcing sensors can share a module but not a group. */
    interface G { dev: string; c: string; pts: { t: string; tag: string }[] }
    const pos = di.filter(s => !s.npn), neg = di.filter(s => s.npn), gp = Math.ceil(pad(pos.length) / 4), gn = Math.ceil(pad(neg.length) / 4);
    const groups: G[] = [0, 1].map(g => ({ dev: id, c: `C${g + 1}`, pts: [1, 2, 3, 4].map(i => ({ t: `X${4 * g + i}`, tag: `X0${two(4 * g + i)}` })) }));
    while (groups.length < gp + gn) {
      const big = gp + gn - groups.length > 2, m = mod(big ? 'c0-16nd3' : 'c0-08nd3', 'Inputs');
      for (let g = 0; g < (big ? 4 : 2); g++) groups.push({ dev: m.id, c: `C${g + 1}`, pts: [1, 2, 3, 4].map(i => ({ t: `X${4 * g + i}`, tag: `X${m.slot}${two(4 * g + i)}` })) });
    }
    const land = (list: Sig[], gs: G[], to: Common['to']) => list.forEach((s, i) => { const g = gs[i >> 2], p = g.pts[i % 4]; put(s, g.dev, p.tag, { a: p.t }); com(g.dev, g.c, to); });
    land(neg, groups.slice(0, gn), '24'); land(pos, groups.slice(gn), '0');
    use.push({ what: 'Digital inputs', used: di.length, total: groups.length * 4 });

    const outs: { dev: string; t: string; tag: string; c: string }[] = [1, 2, 3, 4, 5, 6].map(i => ({ dev: id, t: `Y${i}`, tag: `Y0${two(i)}`, c: i < 5 ? 'C3' : 'C4' }));
    com(id, 'V', '24'); com(id, 'C3', '0');
    while (outs.length < pad(dout.length)) { const m = mod('c0-08td1', 'Lights and relay controls'); com(m.id, 'V', '24'); com(m.id, 'C1', '0'); for (let i = 1; i <= 8; i++) outs.push({ dev: m.id, t: `Y${i}`, tag: `Y${m.slot}${two(i)}`, c: i < 5 ? 'C1' : 'C2' }); }
    dout.forEach((s, i) => { const o = outs[i]; put(s, o.dev, o.tag, { a: o.t }); com(o.dev, o.c, '0'); });
    use.push({ what: 'Outputs', used: dout.length, total: outs.length });

    if (sdo.length) {
      const sum = sdo.reduce((a, s) => a + s.amps!, 0), solid = sdo.length <= 8 && sum <= 1.2 && sdo.every(s => s.amps! <= 0.24);
      const sets = [0, 1].flatMap(g => { const l = sdo.filter(s => s.group === g), n = Math.ceil(pad(l.length) / 4); return Array.from({ length: n }, (_, k) => ({ g, l: l.slice(k * 4, k * 4 + 4) })); });
      for (const pair of chunk(sets, 2)) {
        const m = mod(solid ? 'c0-08td2' : 'c0-08tr', 'Outputs on the switched safety bus');
        pair.forEach((x, h) => { if (x.l.length) com(m.id, solid ? `V${h + 1}` : `C${h + 1}`, x.g ? 'safe1' : 'safe0'); x.l.forEach((s, i) => put(s, m.id, `Y${m.slot}${two(4 * h + i + 1)}`, { a: `Y${4 * h + i + 1}` })); });
        if (solid) com(m.id, 'C', '0');
      }
      use.push({ what: 'Outputs that die with the E-stop', used: sdo.length, total: Math.ceil(sets.length / 2) * 8 });
    }
  } else {
    const bank = (list: Sig[], n: number, f: (part: Sig[]) => void) => { const want = pad(list.length); for (let i = 0; i * n < want; i++) f(list.slice(i * n, i * n + n)); return Math.ceil(want / n) * n; };
    if (di.length) use.push({ what: 'Digital inputs', used: di.length, total: bank(di, 8, l => { const m = mod('ni-9421', 'Inputs'); com(m.id, 'COM', '0'); l.forEach((s, i) => put(s, m.id, `Mod${m.slot}/DI${i}`, { a: `DI${i}` })); }) });
    if (dout.length) use.push({ what: 'Outputs', used: dout.length, total: bank(dout, 8, l => { const m = mod('ni-9472', 'Lights and relay controls'); com(m.id, 'Vsup', '24'); com(m.id, 'COM', '0'); l.forEach((s, i) => put(s, m.id, `Mod${m.slot}/DO${i}`, { a: `DO${i}` })); }) });
    let tot = 0;
    for (const g of [0, 1]) tot += bank(sdo.filter(s => s.group === g), 8, l => { const m = mod('ni-9472', 'Outputs on the switched safety bus'); com(m.id, 'Vsup', g ? 'safe1' : 'safe0'); com(m.id, 'COM', '0'); l.forEach((s, i) => put(s, m.id, `Mod${m.slot}/DO${i}`, { a: `DO${i}` })); });
    if (sdo.length) use.push({ what: 'Outputs that die with the E-stop', used: sdo.length, total: tot });
  }

  const analog = (k: 'tc' | 'rtd' | 'ma', what: string, part: string, n: number, wire: (m: Mod) => void, t: (i: number, slot: number) => [string, Record<string, string>]) => {
    const l = of(k); if (!l.length) return;
    let total = 0;
    for (let i = 0; i < Math.ceil(pad(l.length) / n); i++) { const m = mod(part, what); wire(m); l.slice(i * n, i * n + n).forEach((s, j) => { const [tag, tt] = t(j, m.slot); put(s, m.id, tag, tt); }); total += n; }
    use.push({ what, used: l.length, total });
  };
  if (click) {
    analog('tc', 'Thermocouples', 'c0-04thm', 4, () => {}, (i, s) => [`AI${s}${two(i + 1)}`, { p: `TC${i + 1}+`, n: `TC${i + 1}-` }]);
    analog('rtd', 'RTDs', 'c0-04rtd', 4, () => {}, (i, s) => [`AI${s}${two(i + 1)}`, { p: `R${i + 1}+`, n: `R${i + 1}-`, c: `R${i + 1}C` }]);
    analog('ma', '4-20 mA inputs', 'c0-04ad-1', 4, m => { com(m.id, 'COM', '0'); com(m.id, 'P24V', '24'); com(m.id, 'P0V', '0'); }, (i, s) => [`AI${s}${two(i + 1)}`, { a: `AI${i + 1}` }]);
  } else {
    analog('tc', 'Thermocouples', 'ni-9211', 4, () => {}, (i, s) => [`Mod${s}/TC${i}`, { p: `TC${i}+`, n: `TC${i}-` }]);
    analog('rtd', 'RTDs', 'ni-9217', 4, () => {}, (i, s) => [`Mod${s}/RTD${i}`, { x: `EX${i}`, p: `RTD${i}+`, n: `RTD${i}-`, c: `COM${i}` }]);
    analog('ma', '4-20 mA inputs', 'ni-9203', 8, m => com(m.id, 'COM', '0'), (i, s) => [`Mod${s}/AI${i}`, { a: `AI${i}` }]);
  }

  const part = click ? 'c0-11dd1e-d' : mods.length > 4 ? 'crio-9056' : 'crio-9053', costs = [part, ...mods.map(m => m.part)].map(costOf);
  const no = click && fast ? 'its scan is too slow for the fast loops you asked for' : mods.length > 8 ? `it needs ${mods.length} modules and one ${click ? 'CLICK' : 'chassis'} takes 8` : undefined;
  return { kind, id, part, mods, at, commons, use, no, usd: costs.some(c => c === null) ? null : costs.reduce((a, c) => a! + c!, 0) };
}

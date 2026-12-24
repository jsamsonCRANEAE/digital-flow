/** What the panel has to do, in the words of someone who has not picked parts yet. */
export type SupplyId = '120' | '208' | '480';
export type Item =
  | { k: 'heater'; id: number; name: string; watts: number; volts: number; sensor: 'tc' | 'rtd'; sp: number; limit: number }
  | { k: 'motor'; id: number; name: string; hp: number }
  | { k: 'valve'; id: number; name: string; watts: number; rest: 'nc' | 'no' | 'air'; qty: number }
  | { k: 'load'; id: number; name: string; watts: number; qty: number }
  | { k: 'prox'; id: number; name: string; out: 'pnp' | 'npn'; qty: number }
  | { k: 'switch'; id: number; name: string; qty: number }
  | { k: 'xmtr'; id: number; name: string; lo: number; hi: number; unit: string; qty: number }
  | { k: 'temp'; id: number; name: string; sensor: 'tc' | 'rtd'; qty: number };
export type ItemKind = Item['k'];

export interface Need {
  name: string; supply: SupplyId;
  /** Fault current available at the panel, A. */
  isc: number;
  /** Hottest room the panel will sit in, degC. */
  ambient: number;
  ctl: 'auto' | 'click' | 'crio';
  /** Needs loops or timing faster than a small PLC scan. */
  fast: boolean;
  /** Second contactor in series on every motor and heater. */
  dual: boolean;
  spareIo: number; spareRoom: number;
  estops: number; guards: number;
  items: Item[];
  /** Parts the user picked over the designer's choice, by pick key. */
  over: Record<string, string>;
  /** Corrections measured on an earlier panel, used here instead of the standard figures. */
  fit?: import('../types').Fit;
}

export const SUPPLY: Record<SupplyId, { label: string; vll: number; vln: number; phases: 1 | 3; heat: number[]; hp: number[] }> = {
  '120': { label: '120 V single-phase', vll: 208, vln: 120, phases: 1, heat: [120], hp: [] },
  '208': { label: '208Y/120 V three-phase', vll: 208, vln: 120, phases: 3, heat: [120, 208], hp: [0.5, 0.75, 1, 1.5, 2, 3, 5] },
  '480': { label: '480Y/277 V three-phase', vll: 480, vln: 277, phases: 3, heat: [277, 480], hp: [0.5, 0.75, 1, 1.5, 2, 3, 5, 7.5, 10, 15] },
};
/** Full-load current, NEC table 430.250, by motor nameplate voltage. */
export const FLC: Record<number, Record<number, number>> = {
  208: { 0.5: 2.4, 0.75: 3.5, 1: 4.6, 1.5: 6.6, 2: 7.5, 3: 10.6, 5: 16.7 },
  460: { 0.5: 1.1, 0.75: 1.6, 1: 2.1, 1.5: 3, 2: 3.4, 3: 4.8, 5: 7.6, 7.5: 11, 10: 14, 15: 21 },
};

let nextId = 1;
export const newItem = (k: ItemKind, s: SupplyId): Item => {
  const id = nextId++, S = SUPPLY[s];
  switch (k) {
    case 'heater': return { k, id, name: 'Heater zone', watts: 1500, volts: S.heat[0], sensor: 'tc', sp: 120, limit: 180 };
    case 'motor': return { k, id, name: 'Motor', hp: 1 };
    case 'valve': return { k, id, name: 'Solenoid valve', watts: 10, rest: 'nc', qty: 1 };
    case 'load': return { k, id, name: 'Network switch', watts: 12, qty: 1 };
    case 'prox': return { k, id, name: 'Part-present sensor', out: 'pnp', qty: 1 };
    case 'switch': return { k, id, name: 'Limit switch', qty: 1 };
    case 'xmtr': return { k, id, name: 'Pressure transmitter', lo: 0, hi: 100, unit: 'psi', qty: 1 };
    default: return { k: 'temp', id, name: 'Temperature', sensor: 'tc', qty: 1 };
  }
};
export const blankNeed = (o: Partial<Need> = {}): Need => ({ name: 'New panel', supply: '208', isc: 5000, ambient: 30, ctl: 'auto', fast: false, dual: false, spareIo: 20, spareRoom: 20, estops: 1, guards: 0, items: [], over: {}, ...o });
const it = <K extends ItemKind>(k: K, s: SupplyId, o: Partial<Extract<Item, { k: K }>>): Item => ({ ...newItem(k, s), ...o }) as Item;

export const PRESETS: { id: string; name: string; blurb: string; make: () => Need }[] = [
  { id: 'conveyor', name: 'Conveyor and pump', blurb: 'Two motors, sensors, a guard door', make: () => blankNeed({ name: 'Conveyor and pump panel', guards: 1, items: [it('motor', '208', { name: 'Conveyor', hp: 1 }), it('motor', '208', { name: 'Coolant pump', hp: 2 }), it('prox', '208', { name: 'Part-present sensor', qty: 4 }), it('switch', '208', { name: 'Tank float', qty: 1 })] }) },
  { id: 'heat', name: 'Heated press', blurb: 'Three heater zones on 480 V, hydraulics', make: () => blankNeed({ name: 'Heated press panel', supply: '480', items: [...[1, 2, 3].map(n => it('heater', '480', { name: `Platen zone ${n}`, watts: 4000, volts: 480, sp: 180, limit: 230 })), it('motor', '480', { name: 'Hydraulic pump', hp: 5 }), it('valve', '480', { name: 'Press valve', qty: 2 }), it('xmtr', '480', { name: 'Hydraulic pressure', lo: 0, hi: 3000 })] }) },
  { id: 'stand', name: 'Electronics test stand', blurb: 'cRIO, fast loops, valves, RTDs', make: () => blankNeed({ name: 'Test stand panel', supply: '120', ctl: 'crio', fast: true, ambient: 25, items: [it('heater', '120', { name: 'Fixture heater', watts: 500, sensor: 'rtd', sp: 85, limit: 110 }), it('valve', '120', { name: 'Clamp valve', qty: 3 }), it('xmtr', '120', { name: 'Clamp pressure', qty: 2 }), it('temp', '120', { name: 'Unit temperature', sensor: 'rtd', qty: 3 }), it('switch', '120', { name: 'Fixture closed', qty: 2 })] }) },
  { id: 'monitor', name: 'Monitoring box', blurb: 'Sensors only, nothing that moves', make: () => blankNeed({ name: 'Monitoring panel', supply: '120', estops: 0, items: [it('temp', '120', { name: 'Oven temperature', qty: 4 }), it('xmtr', '120', { name: 'Air pressure', qty: 2 }), it('load', '120', { name: 'Network switch', watts: 8 })] }) },
  { id: 'empty', name: 'Start empty', blurb: 'Describe it yourself', make: () => blankNeed() },
];

export const qtyOf = (i: Item) => ('qty' in i ? i.qty : 1);
export const hazardous = (n: Need) => n.items.some(i => i.k === 'heater' || i.k === 'motor' || i.k === 'valve');

/** Reasons this brief cannot be designed. Empty when it can. */
export function problems(n: Need): string[] {
  const out: string[] = [], S = SUPPLY[n.supply];
  if (!n.items.length) out.push('Add at least one thing the panel has to run or measure.');
  if (n.isc > 10000) out.push(`The breakers used here interrupt 10 kA and your supply can deliver ${(n.isc / 1000).toFixed(0)} kA. Fit current-limiting fuses ahead of the panel, then enter the let-through current they give.`);
  if (n.ambient > 50) out.push('Above 50 °C ambient a sealed box needs a cooler, which is not modelled. Lower the ambient or plan for cooling separately.');
  for (const i of n.items) {
    if (i.k === 'motor' && !S.hp.length) out.push(`${i.name}: a three-phase motor cannot run from ${S.label}. Choose a three-phase supply, or a drive that takes single-phase input (not modelled here).`);
    else if (i.k === 'motor' && !S.hp.includes(i.hp)) out.push(`${i.name}: ${i.hp} hp is outside what this designer covers on ${S.label} (${S.hp[0]} to ${S.hp.at(-1)} hp).`);
    if (i.k === 'heater') {
      if (!S.heat.includes(i.volts)) out.push(`${i.name}: ${i.volts} V is not available from ${S.label}. Use ${S.heat.join(' or ')} V.`);
      else if (i.watts / i.volts > 24) out.push(`${i.name}: ${(i.watts / i.volts).toFixed(0)} A is more than the 24 A one zone can carry here. Split it into ${Math.ceil(i.watts / i.volts / 24)} zones.`);
      if (i.watts < 100) out.push(`${i.name}: below 100 W a solid state relay may not turn off cleanly. Use a small relay instead.`);
      if (i.limit < i.sp + 10) out.push(`${i.name}: set the high limit at least 10 °C above the setpoint, or it will trip in normal running.`);
      if (i.sp < n.ambient + 5) out.push(`${i.name}: the setpoint has to be above the room temperature.`);
    }
    if (i.k === 'valve' && i.watts > 40) out.push(`${i.name}: ${i.watts} W is more than the 40 W per valve this designer handles.`);
    if (i.k === 'xmtr' && i.hi <= i.lo) out.push(`${i.name}: the top of the range must be above the bottom.`);
  }
  return [...new Set(out)];
}

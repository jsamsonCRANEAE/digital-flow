import type { Provenance } from '../types';

/** How each kind of data source is described to the user. */
export const PROV: Record<Provenance, string> = { datasheet: 'Datasheet', search: 'Read through web search', typical: 'Typical values', site: 'Set by your site' };

/** Settings the inspector offers for each kind of part. Every numeric key must exist in the catalog entry, because that is what the engine reads. */
export type Setting = [key: string, label: string, type: 'n' | 'b' | 'diode' | 'proc' | 'dev', unit?: string];
export const EDIT: Record<string, Setting[]> = {
  heater: [['wattsIn', 'Rated power', 'n', 'W'], ['volts', 'Rated voltage', 'n', 'V'], ['proc', 'Heats', 'proc']],
  motor: [['hp', 'Power', 'n', 'hp'], ['fla', 'Full-load current', 'n', 'A'], ['load', 'Shaft load', 'n', '0-1.5'], ['proc', 'Pumps into', 'proc']],
  overload: [['fla', 'Dial setting', 'n', 'A']], psu: [['vout', 'Output voltage', 'n', 'V']],
  tc: [['proc', 'Measures', 'proc']], rtd: [['proc', 'Measures', 'proc']],
  xmtr: [['lo', 'Range low', 'n'], ['hi', 'Range high', 'n'], ['proc', 'Measures', 'proc']],
  prox: [['link', 'Watches', 'dev']],
  procsw: [['trip', 'Trip point', 'n'], ['manual', 'Manual reset', 'b'], ['proc', 'Watches', 'proc']],
  valve: [['proc', 'Acts on', 'proc'], ['coilW', 'Coil power', 'n', 'W']],
  relay: [['supp', 'Flyback diode fitted at the coil', 'diode']], load: [['wattsIn', 'Power', 'n', 'W']],
  ssrac: [['heatsink', 'Heat sink to air', 'n', '°C/W']], ssrdc: [['heatsink', 'Heat sink to air', 'n', '°C/W']],
  operator: [['start', 'Starts operated', 'b']],
};

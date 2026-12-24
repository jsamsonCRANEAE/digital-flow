import type { Project } from '../types';
import { design } from '../design';
import { blankNeed, newItem, type Item } from '../design/need';

/** One panel with something of each kind to move: a belt, a pump and an air cylinder. */
export function line(): Project {
  let id = 9100; const it = (i: Partial<Item> & Pick<Item, 'k'>) => ({ ...newItem(i.k, '208'), ...i, id: id++ }) as Item;
  const r = design(blankNeed({ name: 'Belt, pump and air cylinder', supply: '208', ctl: 'click', items: [
    it({ k: 'motor', name: 'Conveyor', hp: 1 }), it({ k: 'motor', name: 'Fill pump', hp: 1 }), it({ k: 'valve', name: 'Pusher valve', rest: 'air', watts: 3 }),
    it({ k: 'prox', name: 'Box at the start' }), it({ k: 'prox', name: 'Box at the end' }), it({ k: 'prox', name: 'Pusher back' }), it({ k: 'prox', name: 'Pusher out' }), it({ k: 'xmtr', name: 'Tank level', lo: 0, hi: 100, unit: '%' })] }));
  if (!r.ok) throw new Error(r.problems.join(' ')); return { ...r.design.project, desc: 'Three machines on one CLICK PLC panel. Open the Physics tab to run them.' };
}

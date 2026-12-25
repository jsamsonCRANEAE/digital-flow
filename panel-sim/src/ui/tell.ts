import { app } from './store';
import { labs } from '../lab/store';
import { bench } from '../bench/store';
import { getSpace } from './space';

/** A short word at the foot of the screen, in whichever workspace is open. */
export const tell = (s: string) => { const k = getSpace(); (k === 'lab' ? labs : k === 'bench' ? bench : app).say(s); };

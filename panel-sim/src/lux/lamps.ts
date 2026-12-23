import type { LabLight } from '../lab/types';
import { readIes, type Photo } from './ies';
import troffer from './files/troffer.ies?raw';
import panel from './files/panel.ies?raw';
import bright from './files/bright.ies?raw';
import strip from './files/strip.ies?raw';
import striphi from './files/striphi.ies?raw';
import bay from './files/bay.ies?raw';

/** Lamps that come with the app. Each is the maker's own test file, byte for byte. */
export interface Stock { id: string; name: string; text: string; /** The file on the maker's site; the report beside it has the same name ending in .pdf. */ url: string; /** Meant to hang over a bench. */ bench?: boolean }
const AT = 'https://www.webtools.cooperlighting.com/Public/files/ies/instabase/METALUX/';
export const STOCK: Stock[] = [
  { id: 'troffer', name: 'Ceiling panel, 2 × 4 ft', text: troffer, url: `${AT}RECESSED%20STATIC/RDI%20LED/2X4/24RDIA-50-UNV-L840-CD1-U.ies` },
  { id: 'panel', name: 'Ceiling panel, 2 × 2 ft', text: panel, url: `${AT}RECESSED%20STATIC/FP/2x2/22FP2540HE.ies` },
  { id: 'bright', name: 'Bright panel, 2 × 2 ft', text: bright, url: `${AT}RECESSED%20STATIC/FPX/22/22FPX-42-L840-HCD-SWPD1.ies` },
  { id: 'bay', name: 'High bay, for tall rooms', text: bay, url: `${AT}INDUSTRIALS/UHBS2/4000K/UHBS2-2436-W-L83065-LOW-4000K.ies` },
  { id: 'strip', name: 'Strip, 4 ft, low setting', text: strip, url: `${AT}STRIPS/SLSTP%20Selectable/4ft%20UNV/4SLSTPSLC-UNV-LO-4000K.ies`, bench: true },
  { id: 'striphi', name: 'Strip, 4 ft, high setting', text: striphi, url: `${AT}STRIPS/SLSTP%20Selectable/4ft%20UNV/4SLSTPSLC-UNV-HI-4000K.ies`, bench: true },
];
const read = new Map<string, Photo | null>();
const parse = (text: string) => { let p = read.get(text); if (p === undefined) { try { p = readIes(text); } catch { p = null; } read.set(text, p); } return p; };
/** The measured light of a lamp named in a project, from the app or from the user's own files. */
export const lampFile = (q: LabLight, id: string): Photo | null => { const t = STOCK.find(s => s.id === id)?.text ?? q.files.find(f => f.id === id)?.text; return t ? parse(t) : null; };
export const lampName = (q: LabLight, id: string) => { const s = STOCK.find(x => x.id === id); if (s) return s.name; const p = lampFile(q, id); return p ? p.cat || p.name : id; };
export const lampList = (q: LabLight) => [...STOCK.map(s => s.id), ...q.files.map(f => f.id)];

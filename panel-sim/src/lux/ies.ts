/** Reads the files lamp makers publish from their light laboratories: IES LM-63, type C. They give the light sent in every direction, in candela. */
export interface Photo {
  /** Maker, catalog number, description and test report, as the file states them. */
  maker: string; cat: string; name: string; report: string; lab: string; date: string;
  /** Angle up from straight down, and angle round the lamp from the plane along its length, degrees. */
  v: number[]; h: number[]; cd: Float64Array;
  /** Light given off, worked out from the table, and as claimed in the file (absent for a tested lamp and housing together). */
  lumens: number; claimed?: number; watts: number;
  /** Glowing opening, m: across, along the 0 degree plane, and height of the sides. */
  open: [number, number, number]; round: boolean;
}
const RAD = Math.PI / 180, bad = (s: string): never => { throw new Error(s); };

export function readIes(text: string): Photo {
  const lines = text.replace(/^\uFEFF/, '').split(/\r\n|\r|\n/), ti = lines.findIndex(l => /^\s*TILT\s*=/i.test(l)); if (ti < 0) bad('This is not an IES lamp file: it has no TILT line.');
  const key = new Map<string, string>(); let last = ''; for (const l of lines.slice(0, ti)) { const m = /^\s*\[([^\]]+)\]\s*(.*)$/.exec(l); if (!m) continue; const k = m[1].toUpperCase(); if (k === 'MORE') { if (last) key.set(last, `${key.get(last)} ${m[2]}`.trim()); } else if (!key.has(k)) { key.set((last = k), m[2].trim()); } else last = ''; }
  const nums = lines.slice(ti + 1).join(' ').split(/[\s,]+/).filter(Boolean).map(Number); let i = 0; const next = () => { const n = nums[i++]; return Number.isFinite(n) ? n : bad('The lamp file ends early or has text among its numbers.'); };
  const tilt = lines[ti].split('=')[1].trim().toUpperCase(); if (tilt === 'INCLUDE') { next(); const n = next(); i += n * 2; } else if (tilt !== 'NONE') bad('This lamp file keeps its tilt data in another file, which is not here.');
  const lamps = next(), each = next(), mult = next(), nv = next(), nh = next(), type = next(), units = next(), w = next(), l = next(), ht = next(), ballast = next(); next(); const watts = next();
  if (type !== 1) bad('This lamp file uses floodlight angles (type A or B). Ask the maker for the type C file.'); if (nv < 2 || nh < 1 || nv * nh > 200000 || nv % 1 || nh % 1) bad('The lamp file gives an impossible number of angles.');
  const v = Array.from({ length: nv }, next), h = Array.from({ length: nh }, next), cd = new Float64Array(nv * nh), k = mult * ballast; for (let q = 0; q < cd.length; q++) cd[q] = Math.max(0, next() * k);
  for (const a of [v, h]) for (let q = 1; q < a.length; q++) if (a[q] <= a[q - 1]) bad('The angles in this lamp file are out of order.'); const end = h[nh - 1]; if (!(nh === 1 || (h[0] === 0 && [90, 180, 360].includes(end)) || (h[0] === 90 && end === 270))) bad('This lamp file covers an unusual set of directions.');
  const m = units === 1 ? 0.3048 : 1, p: Photo = { maker: key.get('MANUFAC') ?? '', cat: key.get('LUMCAT') ?? '', name: key.get('LUMINAIRE') ?? key.get('LUMCAT') ?? 'Lamp', report: key.get('TEST') ?? '', lab: key.get('TESTLAB') ?? '', date: key.get('TESTDATE') ?? key.get('ISSUEDATE') ?? key.get('DATE') ?? '', v, h, cd, lumens: 0, claimed: each > 0 ? lamps * each : undefined, watts, open: [Math.abs(w) * m, Math.abs(l) * m, Math.abs(ht) * m], round: w < 0 || l < 0 };
  if (p.round && !p.open[1]) p.open[1] = p.open[0]; if (p.round && !p.open[0]) p.open[0] = p.open[1]; p.lumens = lumensOf(p); if (!(p.lumens > 0)) bad('The lamp file gives no light at all.'); return p;
}
const seek = (a: number[], x: number) => { let lo = 0, hi = a.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (a[m] <= x) lo = m; else hi = m; } return lo; };
/** Folds a direction round the lamp into the part the file measured, using the symmetry the file declares. */
export function fold(p: Photo, phi: number) { const n = p.h.length; if (n === 1) return p.h[0]; let f = ((phi % 360) + 360) % 360; const a = p.h[0], b = p.h[n - 1]; if (a === 90) return f < 90 ? 180 - f : f > 270 ? 540 - f : f; if (b === 360) return f; if (f > 180) f = 360 - f; return b === 90 && f > 90 ? 180 - f : f; }
/** Candela in a direction: straight-line interpolation between the measured angles, nothing outside them. */
export function candela(p: Photo, theta: number, phi: number) {
  const { v, h, cd } = p, nv = v.length; if (theta < v[0] - 1e-6 || theta > v[nv - 1] + 1e-6) return 0; const i = seek(v, theta), s = Math.max(0, Math.min(1, (theta - v[i]) / (v[i + 1] - v[i]))); if (h.length === 1) return cd[i] * (1 - s) + cd[i + 1] * s;
  const f = fold(p, phi), j = seek(h, f), t = Math.max(0, Math.min(1, (f - h[j]) / (h[j + 1] - h[j]))), a = j * nv + i, b = a + nv; return (cd[a] * (1 - s) + cd[a + 1] * s) * (1 - t) + (cd[b] * (1 - s) + cd[b + 1] * s) * t;
}
/** Total light: candela summed over the whole sphere. Between two angles the table is a straight line, and that is integrated exactly. */
function lumensOf(p: Photo) {
  const { v, h, cd } = p, nv = v.length, ring = (j: number) => { let s = 0; for (let i = 0; i + 1 < nv; i++) { const a = v[i] * RAD, b = v[i + 1] * RAD, m = (cd[j * nv + i + 1] - cd[j * nv + i]) / (b - a), c = cd[j * nv + i] - m * a; s += c * (Math.cos(a) - Math.cos(b)) + m * (Math.sin(b) - b * Math.cos(b) - Math.sin(a) + a * Math.cos(a)); } return s; };
  if (h.length === 1) return 2 * Math.PI * ring(0); let s = 0; for (let j = 0; j + 1 < h.length; j++) s += ((ring(j) + ring(j + 1)) / 2) * (h[j + 1] - h[j]) * RAD; return (s * 360) / (h[h.length - 1] - h[0]);
}

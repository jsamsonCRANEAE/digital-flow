// Turns watch messages into a flashing patch. Used by the simulator and by the real sync page: same bytes, same light.
export const HALF_MS = 50;                                           // one light level lasts this long: 10 bits a second. See test/light.c for why not faster
const u32 = v => [v & 255, v >>> 8 & 255, v >>> 16 & 255, v >>> 24 & 255], i16 = v => [v & 255, v >> 8 & 255];
export const crc16 = b => b.reduce((c, x) => { c ^= x << 8; for (let i = 0; i < 8; i++) c = (c & 0x8000 ? c << 1 ^ 0x1021 : c << 1) & 0xffff; return c; }, 0xffff);
export const frame = (type, payload) => { const p = [type, payload.length, ...payload], c = crc16(p); return [0xa5, ...p, c & 255, c >> 8]; };
export const localSeconds = (d = new Date()) => Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds()) - Date.UTC(2000, 0, 1)) / 1000);
export const setTime = t => frame(3, u32(t));
export const setAlarm = (i, h, m, days, on, label = '') => frame(5, [i, h, m, days, on ? 1 : 0, ...[...label.toUpperCase().slice(0, 8)].map(c => c.charCodeAt(0) & 127)]);
export const note = (title, body) => { const a = [...title.toUpperCase().slice(0, 21)].map(c => c.charCodeAt(0) & 127), b = [...body.toUpperCase().slice(0, 65)].map(c => c.charCodeAt(0) & 127); return frame(6, [a.length, ...a, ...b]); };
// the next clock changes in the phone's own time zone, so the watch can make them by itself for years
export function clockChanges(from = new Date(), n = 6) { const out = []; let t = Math.ceil(from.getTime() / 36e5) * 36e5, o = new Date(t).getTimezoneOffset(); for (let i = 0; i < 24 * 366 * 4 && out.length < n; i++) { t += 36e5; const p = new Date(t).getTimezoneOffset(); if (p !== o) { const before = Math.floor((t - o * 6e4 - Date.UTC(2000, 0, 1)) / 1000); out.push([before, o - p]); o = p; } } return out; }
export const setChanges = list => frame(4, list.flatMap(([at, min]) => [...u32(at), ...i16(min)]));
export function levels(frames) {                                     // half bits, 1 = bright. One opening pattern, then every message
  const out = [0, 0, 0, 0]; for (const byte of [0xff, 0xff, 0xff, 0x2d, ...frames.flat()]) for (let i = 7; i >= 0; i--) out.push(...(byte >> i & 1 ? [0, 1] : [1, 0])); return [...out, 0, 0, 0, 0];
}
export const seconds = frames => levels(frames).length * HALF_MS / 1000;
// The time message takes about 11 seconds to arrive, so it carries the time it will be when its last bit lands, on a whole second.
export const localMs = (ms = Date.now()) => ms - new Date(ms).getTimezoneOffset() * 6e4 - Date.UTC(2000, 0, 1);
export function schedule(rest = [], ms = Date.now()) { const lead = (4 + (4 + setTime(0).length) * 16 - 1) * HALF_MS + 12, T = Math.ceil((localMs(ms) + lead + 250) / 1000); return { lev: levels([setTime(T), ...rest]), start: ms + T * 1000 - lead - localMs(ms), time: T }; }     // 12 ms: the watch's own light filter

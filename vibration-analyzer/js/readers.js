/* File readers. Every reader returns the same Test shape (see blank()).
 * Native VibrationVIEW files (.vrd .vsd .vkd .vfd .vyd .vtd): there is no public specification. The layout below
 * was worked out from Vibration Research's own MIT-licensed sample files, which come paired with .mat exports of
 * the same data. Every block carries a checksum; a file that fails one, or lacks the expected blocks, is refused. */
(function (root) {
'use strict';
const R = {}, D = root.VA.dsp;
const latin = b => { let s = ''; for (const c of b) s += String.fromCharCode(c); return s; };
const utf8 = b => { try { return new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { return latin(b); } };
const clean = s => String(s).replace(/[\0\s]+$/, '').replace(/^\s+/, '');
const blank = (name, format) => ({ name, format, type: 'recording', fs: 0, channels: [], wave: null, snapshot: false, spec: null, sine: null, shock: null, hist: null, pdf: null, stored: {}, notes: [], integrity: null, time: null, profile: '', stop: '', vars: [] });
const ch = (label, unit = 'G') => ({ label: clean(label), unit: clean(unit) || 'G', scale: 1, invert: false, on: true });
const has = a => a && a.some && a.some(v => v !== 0);

/* ---------- MATLAB level 4 (VibrationVIEW .mat exports and .vfw recordings) ---------- */
R.mat4 = buf => {
  const dv = new DataView(buf), n = buf.byteLength, vars = {}; let o = 0;
  while (o + 20 <= n) {
    let le = true, type = dv.getUint32(o, true); if (type > 4052) { le = false; type = dv.getUint32(o, false); }
    const [rows, cols, imag, nl] = [4, 8, 12, 16].map(k => dv.getUint32(o + k, le)), P = Math.floor(type / 10) % 10, T = type % 10;
    if (nl < 1 || nl > 256 || P > 5 || type > 4052) throw new Error('Not a valid MATLAB level 4 file (bad header at byte ' + o + ')');
    const name = clean(latin(new Uint8Array(buf, o + 20, nl))); o += 20 + nl;
    const size = [8, 4, 4, 2, 2, 1][P], cnt = rows * cols, avail = Math.floor((n - o) / size), take = Math.min(cnt, avail);
    const v = { rows, cols, text: T % 10 === 1 }; if (take < cnt) { v.truncated = true; v.cols = Math.floor(take / rows); }
    const get = [k => dv.getFloat64(k, le), k => dv.getFloat32(k, le), k => dv.getInt32(k, le), k => dv.getInt16(k, le), k => dv.getUint16(k, le), k => dv.getUint8(k)][P];
    const m = v.truncated ? v.cols * rows : cnt, A = P === 1 ? Float32Array : P === 5 ? Uint8Array : Float64Array;
    if (P === 1 && le) v.data = new Float32Array(buf.slice(o, o + 4 * m)); else { v.data = new A(m); for (let i = 0; i < m; i++) v.data[i] = get(o + i * size); }
    vars[name] = v; o += cnt * size * (imag ? 2 : 1);
  }
  return vars;
};
/* ---------- MATLAB level 5 (numeric and text arrays, compressed or not) ---------- */
const inflate = async (u8, kind = 'deflate') => new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream(kind))).arrayBuffer());
R.inflate = inflate;
R.mat5 = async buf => {
  const vars = {}, le = new Uint8Array(buf)[126] === 0x49;
  const num = (dv, t, o, n) => { const g = { 1: ['getInt8', 1], 2: ['getUint8', 1], 3: ['getInt16', 2], 4: ['getUint16', 2], 5: ['getInt32', 4], 6: ['getUint32', 4], 7: ['getFloat32', 4], 9: ['getFloat64', 8], 12: ['getBigInt64', 8], 13: ['getBigUint64', 8], 16: ['getUint8', 1], 17: ['getUint16', 2], 18: ['getUint32', 4] }[t]; if (!g) return new Float64Array(0); const a = new Float64Array(n / g[1]); for (let i = 0; i < a.length; i++) a[i] = Number(dv[g[0]](o + i * g[1], le)); return a; };
  const tag = (dv, o) => { const a = dv.getUint32(o, le); return a >>> 16 ? { t: a & 0xffff, n: a >>> 16, at: o + 4, next: o + 8 } : { t: a, n: dv.getUint32(o + 4, le), at: o + 8, next: o + 8 + Math.ceil(dv.getUint32(o + 4, le) / 8) * 8 }; };
  const matrix = (dv, o) => {
    const fl = tag(dv, o), cls = dv.getUint32(fl.at, le) & 0xff, dm = tag(dv, fl.next), dims = num(dv, dm.t, dm.at, dm.n), nm = tag(dv, dm.next), name = latin(new Uint8Array(dv.buffer, dv.byteOffset + nm.at, nm.n));
    if (cls === 5 || cls < 4 || cls > 15) return { name, skip: true };
    const re = tag(dv, nm.next); return { name, v: { rows: dims[0], cols: dims.slice(1).reduce((a, b) => a * b, 1), text: cls === 4, data: num(dv, re.t, re.at, re.n) } };
  };
  const walk = async (dv, o, end) => { while (o + 8 <= end) { const e = tag(dv, o); if (e.t === 15) { const u = await inflate(new Uint8Array(dv.buffer, dv.byteOffset + e.at, e.n)); await walk(new DataView(u.buffer), 0, u.length); o = e.at + e.n; } else { if (e.t === 14) { const m = matrix(dv, e.at); if (!m.skip) vars[m.name] = m.v; } o = e.next; } } };
  await walk(new DataView(buf), 128, buf.byteLength); return vars;
};
const text = v => v ? clean(v.text || v.data instanceof Uint8Array ? utf8(Uint8Array.from(v.data)) : '') : '';
const col = (v, j) => v.data.slice(j * v.rows, (j + 1) * v.rows);
const colsOf = v => { if (!v) return []; if (v.rows === 1) return [v.data]; const a = []; for (let j = 0; j < v.cols; j++) a.push(col(v, j)); return a; };
const list = v => v ? Array.from(v.data) : [];
const one = v => v && v.data.length ? Number(v.data[0]) : undefined;

/* Turn a set of VibrationVIEW variables into a Test. Names are those of the program's own /mat export. */
R.fromVars = (V, name, format) => {
  const T = blank(name, format), g = k => V[k], row = k => V[k] ? Float64Array.from(V[k].data) : null;
  T.vars = Object.entries(V).map(([k, v]) => [k, v.text ? text(v) : v.data.length === 1 ? String(v.data[0]) : v.rows + ' × ' + v.cols]);
  const start = one(g('timestamp')); if (start) T.time = start * 1000;
  if (g('data') && g('frequency')) {                                                  // .vfw field waveform
    const d = g('data'); let C = d.rows, N = d.cols; const flip = C > N && C > 64; if (flip) [C, N] = [N, C];
    T.fs = one(g('frequency')); T.wave = []; for (let c = 0; c < C; c++) { const a = new Float32Array(N); if (flip) a.set(d.data.subarray(c * N, (c + 1) * N)); else for (let i = 0; i < N; i++) a[i] = d.data[i * C + c]; T.wave.push(a); }
    for (let c = 0; c < C; c++) T.channels.push(ch(text(g('label' + c)) || 'Ch' + (c + 1), text(g('unit' + c)) || text(g('accelunit')) || 'G'));
    const k = one(g('accelscale')); if (k && k !== 1) T.notes.push(`The file states a multiplier of ${k} from file units to G. Values are shown in file units.`);
    if (d.truncated) T.notes.push('The recording ends early: the header promises more samples than the file holds.');
  } else {
    const wide = g('channel') || g('accel') || g('timems_accel') || g('accel_vs_t'); let C = 0; while (g('label' + (C + 1))) C++;
    if (!C && wide) C = wide.rows === 1 ? 1 : wide.cols; if (!C) return null;
    for (let c = 1; c <= C; c++) T.channels.push(ch(text(g('label' + c)) || 'Ch' + c, text(g('unit' + c)) || 'G'));
    const split = k => { const v = g(k); if (!v) return null; const a = v.rows === 1 || v.cols === 1 ? (C === 1 ? [Float64Array.from(v.data)] : v.data.length === C ? null : [Float64Array.from(v.data)]) : colsOf(v).map(x => Float64Array.from(x)); return a; };
    const f = row('freq') || row('frequency'); T.fs = one(g('sample_frequency')) || 0;
    if (g('pdf_x')) T.pdf = { x: row('pdf_x'), y: split('pdf_y') };
    if (g('timems_accel')) { T.wave = split('timems_accel'); T.snapshot = true; const t = g('timems').data; T.fs = 1000 * (t.length - 1) / (t[t.length - 1] - t[0]); }
    if (g('accel') && g('timeresponse')) {                                            // shock or transient
      T.type = 'shock'; const t = row('timeresponse'); T.fs = T.fs || 1000 * (t.length - 1) / (t[t.length - 1] - t[0]); T.wave = split('accel');
      T.shock = { t0: t[0] / 1000, demand: row('demand_accel'), control: row('control_accel_lpf') || row('control_accel'), hi: row('demand_plus_tol'), lo: row('demand_minus_tol'), ahi: row('demand_plus_abort'), alo: row('demand_minus_abort'), srsF: row('srs_freq'), srs: row('control_srs'), srsHi: row('srs_plus_tol'), srsLo: row('srs_minus_tol') };
      if (!T.shock.demand) { T.transient = true; T.shock = { t0: t[0] / 1000 }; }
    } else if (g('control_accel') && g('demand_accel') && f) {                        // sine
      T.type = 'sine'; const ph = split('phase');
      T.sine = { f, demand: row('demand_accel'), control: row('control_accel'), hi: row('demand_accel_p_tol'), lo: row('demand_accel_m_tol'), ahi: row('demand_accel_p_abor') || row('demand_accel_p_abort'), alo: row('demand_accel_m_abor') || row('demand_accel_m_abort'), amp: split('accel'), phase: ph && ph.map(p => p.map(v => v * 180 / Math.PI)), drive: row('drive_volts'), phaseRef: 'drive' };
    } else if (g('demand_density') || g('percent_error')) {                           // field data replication
      T.type = 'fdr'; const n = f.length; T.spec = { f, demand: row('demand_density'), control: row('control_density'), psd: split('density'), drive: row('output_density') }; T.fdr = { demand: row('demand'), control: row('control'), error: one(g('percent_error')) };
      if (g('accel') && g('timems')) { T.wave = split('accel'); T.snapshot = true; const t = g('timems').data; T.fs = 1000 * (t.length - 1) / (t[t.length - 1] - t[0]); } (T.spec.psd || []).forEach((p, c) => { if (p.some(v => v < 0)) { p.fill(NaN); T.notes.push(`${T.channels[c].label}: the stored spectrum has negative values, so it is not a power spectrum. It has been left out.`); } });
    } else if (g('spectrum') && g('timeMS')) {                                        // system check
      T.type = 'syscheck'; T.wave = split('accel'); T.snapshot = true; const t = g('timeMS').data; T.fs = 1000 * (t.length - 1) / (t[t.length - 1] - t[0]);
    } else if (g('channel') && f) {                                                   // random
      T.type = 'random'; T.spec = { f, demand: row('demand'), control: row('control'), hi: row('demand_plus_tol'), lo: row('demand_minus_tol'), ahi: row('demand_plus_abort'), alo: row('demand_minus_abort'), psd: split('channel'), drive: row('drive') };
    } else return null;
    if (g('time')) { const t = row('time'), pick = k => split(k); T.hist = { t, control: row('control_accel_vs_t') || row('control_rms_vs_t'), demand: row('demand_accel_vs_t') || row('demand_rms_vs_t'), level: pick('accel_vs_t'), kurt: pick('kurtosis_vs_t'), drive: row('drive_volts_vs_t'), f: row('frequency_vs_t') }; }
    if (g('pulsetime')) T.hist = { t: row('pulsetime'), control: row('control_accel_vs_t'), demand: row('demand_accel_vs_t'), level: split('accel_vs_t'), drive: row('output_vs_t') };
    for (const k of ['demand_rms', 'demand_peak', 'demand_velocity', 'demand_disp_pp', 'control_rms', 'control_velocity', 'control_disp_pp', 'control_peak', 'percent_error']) if (g(k)) T.stored[k] = one(g(k));
    for (const k of ['channel_rms', 'channel_peak', 'channel_kurtosis', 'channel_vel', 'channel_disp', 'input_rms', 'input_peak', 'curr_accel']) if (g(k)) T.stored[k] = list(g(k));
    if (g('control_channel')) { const c = list(g('control_channel')); T.controls = c.map((v, i) => v ? i : -1).filter(i => i >= 0); }
    const s = list(g('sensitivity')); T.channels.forEach((c, i) => { if (s[i]) c.sens = s[i]; });
  }
  return T;
};

/* ---------- native VibrationVIEW data files ---------- */
const U = b => ((b[0] | b[1] << 8 | b[2] << 16) >>> 0) + b[3] * 16777216;
R.chunks = buf => {
  const u = new Uint8Array(buf), dv = new DataView(buf), out = []; let o = 10, bad = 0;
  if (latin(u.subarray(4, 7)) !== 'Dat') return null;
  while (o + 12 <= u.length) {
    const len = dv.getUint32(o + 4, true), sum = dv.getInt32(o + 8, true); if (o + 12 + len > u.length) break;
    let s = -1; for (let i = o + 12; i < o + 12 + len; i++) s += u[i] << 24 >> 24;
    if (s !== sum) bad++; out.push({ tag: dv.getUint32(o, true), at: o + 12, len }); o += 12 + len;
  }
  return { kind: String.fromCharCode(u[7]), list: out, bad, complete: o === u.length };
};
const NATIVE = {
  R: { raw: { freq: 0x5274614c, time: 0x527461fc, channel_rms: 0x527461aa, channel_peak: 0x527462cb, channel_disp: 0x527462e2, channel_vel: 0x527462e3, channel_kurtosis: 0x527462cd }, dbl: { demand_rms: 0x52746185, demand_peak: 0x527462cc, demand_velocity: 0x527462d2, demand_disp_pp: 0x526f72bd, control_rms: 0x52746186, control_velocity: 0x527462d3, control_disp_pp: 0x527461af },
    hash: 0xad8b, one: { demand: 0x9eb3, control: 0x9eab, demand_plus_tol: 0x9ea3, demand_minus_tol: 0x9e9b, demand_plus_abort: 0x9e93, demand_minus_abort: 0x9e8b, drivefilter: 0x9e83, drive: 0x9e6f, demand_accel_vs_t: 0x9e03, control_accel_vs_t: 0x9dfb, drive_volts_vs_t: 0x9df3, pdf_x: 0x9d31 }, many: { channel: 0x9e67, accel_vs_t: 0x9deb, kurtosis_vs_t: 0x9d32, pdf_y: 0x9d30, timems_accel: 0x9d3a }, fs: [0x526f7304, 84], need: ['freq', 'demand', 'control', 'channel'] },
  S: { raw: { freq: 0x5374614c, time: 0x537461b3, frequency_vs_t: 0x537461b4, curr_accel: 0x53746149 }, dbl: {},
    hash: 0xac8b, one: { demand_accel: 0x9eb3, demand_accel_m_tol: 0x9eb2, demand_accel_p_tol: 0x9eb1, demand_accel_m_abor: 0x9eb0, demand_accel_p_abor: 0x9eaf, control_accel: 0x9eae, drive_volts: 0x9eaa, demand_accel_vs_t: 0x9e4b, control_accel_vs_t: 0x9e4a, drive_volts_vs_t: 0x9e47 }, many: { accel: 0x9e86, phase: 0x9df4, accel_vs_t: 0x9e46, phase_vs_t: 0x9de4, timems_accel: 0x9d5d }, fs: [0x536f728f, 150], need: ['freq', 'demand_accel', 'control_accel', 'accel'] },
  K: { raw: { timeresponse: 0x4b746149, srs_freq: 0x4b74620f, pulsetime: 0x4b7462b8 }, dbl: {},
    hash: 0xb48b, one: { demand_accel: 0x9eb5, control_accel: 0x9e7d, output: 0x9e35, control_srs: 0x9def, demand_accel_vs_t: 0x9d4d, control_accel_vs_t: 0x9d4c, output_vs_t: 0x9d4b }, many: { accel: 0x9e8d, accel_vs_t: 0x9d4a }, fs: [0x4b6f7270, 72], need: ['timeresponse', 'accel'] },
  D: { raw: { frequency: 0x4474614d, timems: 0x4474614f, time: 0x447461f9, input_rms: 0x4474614b, input_peak: 0x447462d7, channel_kurtosis: 0x447462d9 }, flt: { demand_rms: 0x4474621e, demand_peak: 0x447462d8, control_rms: 0x4474621f, percent_error: 0x447461b4 }, dbl: { sample_frequency: 0x446f72d6 },
    hash: 0xbb8b, one: { demand: 0x9dc0, control: 0x9da8, demand_density: 0x9db8, control_density: 0x9da0, output_density: 0x9e58, pdf_x: 0x9d25, demand_rms_vs_t: 0x9de0, control_rms_vs_t: 0x9dd8, drive_volts_vs_t: 0x9e06 }, many: { accel: 0x9eb0, density: 0x9e80, accel_vs_t: 0x9df4, kurtosis_vs_t: 0x9d26, pdf_y: 0x9d24 }, need: ['frequency', 'demand_density', 'control_density', 'density'] },
  C: { raw: { timeMS: 0x4374616b, freq: 0x4374616c }, dbl: {}, hash: 0xbc8b, one: {}, many: { accel: 0x9e93, spectrum: 0x9e83 }, need: ['timeMS', 'accel'] },
};
NATIVE.T = NATIVE.K;
R.native = (buf, name) => {
  const c = R.chunks(buf); if (!c) return null;
  const hint = 'Export it from VibrationVIEW instead (as a MATLAB file) and open the .mat. Setup has a command that converts a whole folder.';
  const M = NATIVE[c.kind]; if (!M) throw new Error(`Unknown VibrationVIEW test type “${c.kind}”. ${hint}`);
  if (c.bad || !c.complete) throw new Error(`${c.bad} of ${c.list.length} data blocks failed their checksum${c.complete ? '' : ', and the file ends early'}. It may be damaged, or written by a version whose layout this reader does not know. ${hint}`);
  const V = {}, by = new Map(); for (const k of c.list) { if (!by.has(k.tag)) by.set(k.tag, []); by.get(k.tag).push(k); }
  const f32 = (k, off) => new Float32Array(buf.slice(k.at + off, k.at + off + ((k.len - off) >> 2) * 4)), dv = new DataView(buf);
  const put = (n, a, cols = 1) => { V[n] = { rows: a.length / cols, cols, data: a, text: false }; };
  for (const [n, t] of Object.entries(M.raw)) if (by.has(t)) put(n, f32(by.get(t)[0], 0));
  for (const [n, t] of Object.entries(M.dbl)) if (by.has(t) && by.get(t)[0].len === 8) put(n, Float64Array.of(dv.getFloat64(by.get(t)[0].at, true)));
  for (const [n, t] of Object.entries(M.flt || {})) if (by.has(t)) put(n, f32(by.get(t)[0], 0));
  const H = t => M.hash * 65536 + t;
  for (const [n, t] of Object.entries(M.one)) if (by.has(H(t))) put(n, f32(by.get(H(t))[0], 12));
  for (const [n, t] of Object.entries(M.many)) if (by.has(H(t))) { const a = by.get(H(t)).map(k => f32(k, 12)), L = a[0].length, same = a.filter(x => x.length === L), z = new Float32Array(L * same.length); same.forEach((x, i) => z.set(x, i * L)); put(n, z, same.length); }
  const miss = M.need.filter(n => !V[n]); if (miss.length) throw new Error(`This file's layout differs from the versions this reader was checked against (missing: ${miss.join(', ')}). ${hint}`);
  if (M.fs && by.has(M.fs[0])) put('sample_frequency', Float64Array.of(dv.getFloat32(by.get(M.fs[0])[0].at + M.fs[1], true)));
  const main = V.channel || V.accel || V.density, C = main.cols;
  if (c.kind === 'R') { const n = V.timems_accel && V.timems_accel.rows, fs = V.sample_frequency && V.sample_frequency.data[0]; if (n && fs) { const w = V.timems_accel; if (w.cols > C) { w.data = w.data.slice(0, n * C); w.cols = C; } put('timems', Float64Array.from({ length: n }, (_, i) => i * 1000 / fs)); } }
  if (c.kind === 'S' && V.timems_accel && V.sample_frequency) put('timems', Float64Array.from({ length: V.timems_accel.rows }, (_, i) => i * 1000 / V.sample_frequency.data[0]));
  if ((c.kind === 'D') && V.frequency) { const n = [...V.frequency.data].findIndex((v, i, a) => i > 0 && !(v > a[i - 1])); if (n > 0) for (const k of ['frequency', 'demand_density', 'control_density', 'output_density', 'density']) if (V[k]) { const v = V[k], L = v.rows, z = new Float32Array(n * v.cols); for (let j = 0; j < v.cols; j++) z.set(v.data.subarray(j * L, j * L + n), j * n); put(k, z, v.cols); } }
  const sens = by.get(0x446c6c57); if (sens && sens[0].len >= 8 * C) put('sensitivity', Float64Array.from({ length: C }, (_, i) => dv.getFloat64(sens[0].at + 8 * i, true)));
  const T = R.fromVars(V, name, 'VibrationVIEW ' + ({ R: 'random', S: 'sine', K: 'shock', D: 'field data replication', C: 'system check', T: 'transient' })[c.kind] + ' data file');
  const str = c.list.map(k => { const b = new Uint8Array(buf, k.at, k.len); return k.len > 3 && b.every(x => x >= 32 && x < 127 || x === 0) ? clean(latin(b)) : ''; }), p = str.findIndex(s => /\\.*\.v[a-z]p$/i.test(s));
  if (p >= 0) { T.profile = str[p]; T.stop = str[p + 1] || ''; }
  T.hardware = str.find(s => /^Vibration Research VR/.test(s)) || ''; T.integrity = { ok: c.list.length, total: c.list.length };
  T.native = true; return T;
};

/* ---------- Universal File Format, dataset 58 (ASCII and binary) ---------- */
R.uff = (buf, name) => {
  const u = new Uint8Array(buf), sets = []; let o = 0;
  const line = () => { if (o >= u.length) return null; let e = o; while (e < u.length && u[e] !== 10) e++; const s = latin(u.subarray(o, e)).replace(/\r$/, ''); o = e + 1; return s; };
  let l; while ((l = line()) !== null) {
    if (l.trim() !== '-1') continue; const h = line(); if (h === null) break; const m = h.match(/^\s*(\d+)(b?)/); if (!m) continue;
    if (m[1] !== '58') { while ((l = line()) !== null && l.trim() !== '-1'); continue; }
    const id = [line(), line(), line(), line(), line()], r6 = line(), r7 = line().trim().split(/\s+/).map(Number), ax = [line(), line(), line(), line()];
    const func = parseInt(r6.slice(0, 5)), w = r6.trim().split(/\s+/), [dt, n, even, x0, dx] = r7, cplx = dt >= 5, per = cplx ? 2 : 1, vals = n * (per + (even ? 0 : 1)), a = new Float64Array(vals);
    if (m[2]) { const q = h.trim().split(/\s+/).map(Number), lil = q[1] !== 2 , dv = new DataView(buf); const dbl = dt === 4 || dt === 6; for (let i = 0; i < vals; i++) a[i] = dbl ? dv.getFloat64(o + 8 * i, lil) : dv.getFloat32(o + 4 * i, lil); o += vals * (dbl ? 8 : 4); while ((l = line()) !== null && l.trim() !== '-1'); }
    else { let i = 0; while ((l = line()) !== null && l.trim() !== '-1') for (const t of l.match(/[-+]?\d*\.?\d+(?:[EeDd][-+]?\d+)?/g) || []) if (i < vals) a[i++] = Number(t.replace(/[Dd]/, 'e')); }
    const x = new Float64Array(n), re = new Float64Array(n), im = cplx ? new Float64Array(n) : null, st = per + (even ? 0 : 1);
    for (let i = 0; i < n; i++) { x[i] = even ? x0 + i * dx : a[i * st]; const k = i * st + (even ? 0 : 1); re[i] = a[k]; if (cplx) im[i] = a[k + 1]; }
    const unit = (ax[1] || '').slice(31).trim().split(/\s{2,}/); sets.push({ func, x, re, im, name: clean(id[0]), rsp: w[4] && isNaN(w[4]) ? w[4] + ':' + w[5] : '', unit: unit[unit.length - 1] || 'G', id });
  }
  if (!sets.length) throw new Error('No measurement records (dataset 58) found in this UFF file.');
  const T = blank(name, 'UFF 58'), lab = (s, i) => s.name && !/^none$/i.test(s.name) ? s.name : s.rsp || 'Ch' + (i + 1), time = sets.filter(s => s.func === 1), psd = sets.filter(s => (s.func === 2 || s.func === 9) && !s.im);
  if (time.length) { const n = Math.min(...time.map(s => s.x.length)); T.fs = (n - 1) / (time[0].x[n - 1] - time[0].x[0]); T.wave = time.map(s => s.re.slice(0, n)); T.channels = time.map((s, i) => ch(lab(s, i), s.unit)); }
  else if (psd.length) { T.type = 'random'; T.channels = psd.map((s, i) => ch(lab(s, i), 'G')); T.spec = { f: psd[0].x, psd: psd.map(s => s.re), demand: null, control: null }; T.notes.push('Spectra are taken as power spectral density. Check the units in Setup.'); }
  else throw new Error('This UFF file holds neither time histories nor power spectra (function types found: ' + [...new Set(sets.map(s => s.func))].join(', ') + ').');
  return T;
};

/* ---------- delimited text ---------- */
R.text = (str, name, opt = {}) => {
  const lines = str.split(/\r?\n/), head = [], rows = []; let W = 0;
  const probe = lines.slice(0, 200).join('\n'), semi = /;/.test(probe), tab = /\t/.test(probe), commaDec = (semi || tab) && /\d,\d/.test(probe) && !/\d\.\d/.test(probe);
  const sep = tab ? /\t/ : semi ? /;/ : /,/.test(probe) ? /,/ : /\s+/, val = s => { s = s.trim().replace(/^"|"$/g, ''); if (commaDec) s = s.replace(',', '.'); return s === '' ? NaN : Number(s); };
  for (const l of lines) { if (!l.trim()) continue; const c = l.trim().split(sep), v = c.map(val), ok = v.filter(Number.isFinite).length; if (ok && ok >= v.length * 0.6 && (!W || v.length === W || !rows.length)) { if (!rows.length) W = v.length; if (v.length === W) rows.push(v); } else if (!rows.length) head.push(c.map(s => clean(s.replace(/^"|"$/g, '')))); }
  if (rows.length < 8) throw new Error('No table of numbers found in this file.');
  const H = head.filter(h => h.length === W || h.length === W + 1).pop() || [], x = rows.map(r => r[0]), n = rows.length;
  let mono = true; for (let i = 1; i < n; i++) if (!(x[i] > x[i - 1])) { mono = false; break; }
  const h0 = (H[0] || '') + ' ' + head.map(h => h[0]).join(' '); let axis = opt.axis;
  if (!axis) axis = !mono ? 'none' : /freq|\bhz\b/i.test(H[0] || h0) ? 'hz' : /\bms\b|msec|milli/i.test(H[0] || h0) ? 'ms' : /time|sec|\(s\)/i.test(H[0] || h0) ? 's' : 's';
  const T = blank(name, 'Text table'), first = axis === 'none' ? 0 : 1, C = W - first; T.textAxis = axis; T.raw = str;
  if (C < 1) throw new Error('Only one column found.');
  const cols = Array.from({ length: C }, (_, c) => Float64Array.from(rows, r => r[c + first])); T.channels = cols.map((_, c) => { const l = H[c + first] || 'Ch' + (c + 1), m = l.match(/^(.*?)\s*[([]([^)\]]+)[)\]]\s*$/); return ch(m ? m[1] || 'Ch' + (c + 1) : l, m ? m[2] : 'G'); });
  const gap = cols.some(a => a.some(v => !Number.isFinite(v))); if (gap) { cols.forEach(a => a.forEach((v, i) => { if (!Number.isFinite(v)) a[i] = i ? a[i - 1] : 0; })); T.notes.push('Blank or non-numeric cells were filled with the value before them.'); }
  if (axis === 'hz') { T.type = 'random'; const f = Float64Array.from(x), named = re => { const i = T.channels.findIndex(c => re.test(c.label)); return i >= 0 ? cols[i] : null; }, dem = named(/demand|profile|reference/i), con = named(/^control/i); T.spec = { f, demand: dem, control: con, psd: cols.filter(a => a !== dem && a !== con) }; T.channels = T.channels.filter((c, i) => cols[i] !== dem && cols[i] !== con); if (!T.channels.length && con) { T.channels = [ch('Control')]; T.spec.psd = [con]; } }
  else { const k = axis === 'ms' ? 1e-3 : 1; T.fs = axis === 'none' ? opt.fs || 0 : (n - 1) / ((x[n - 1] - x[0]) * k); T.wave = cols;
    if (axis !== 'none') { const dt = (x[n - 1] - x[0]) / (n - 1); let w = 0; for (let i = 1; i < n; i++) w = Math.max(w, Math.abs(x[i] - x[i - 1] - dt)); if (w > 0.05 * dt) T.notes.push(`The time column is not evenly spaced (worst step is off by ${(100 * w / dt).toFixed(0)}%). Spectra assume even sampling.`); } }
  return T;
};
R.wav = (buf, name) => {
  const dv = new DataView(buf); let o = 12, F = null, d = null;
  while (o + 8 <= dv.byteLength) { const id = latin(new Uint8Array(buf, o, 4)), n = dv.getUint32(o + 4, true); if (id === 'fmt ') { F = { tag: dv.getUint16(o + 8, true), C: dv.getUint16(o + 10, true), fs: dv.getUint32(o + 12, true), bits: dv.getUint16(o + 22, true) }; if (F.tag === 0xfffe) F.tag = dv.getUint16(o + 32, true); } else if (id === 'data') { d = { at: o + 8, n: Math.min(n, dv.byteLength - o - 8) }; } o += 8 + n + (n & 1); }
  if (!F || !d) throw new Error('Not a readable WAV file.');
  const B = F.bits / 8, N = Math.floor(d.n / B / F.C), g = F.tag === 3 ? (B === 8 ? k => dv.getFloat64(k, true) : k => dv.getFloat32(k, true)) : B === 2 ? k => dv.getInt16(k, true) / 32768 : B === 3 ? k => ((dv.getUint8(k) | dv.getUint8(k + 1) << 8 | dv.getInt8(k + 2) << 16)) / 8388608 : B === 4 ? k => dv.getInt32(k, true) / 2147483648 : k => (dv.getUint8(k) - 128) / 128;
  const T = blank(name, 'WAV audio'); T.fs = F.fs; T.wave = Array.from({ length: F.C }, (_, c) => Float32Array.from({ length: N }, (_, i) => g(d.at + (i * F.C + c) * B))); T.channels = T.wave.map((_, c) => ch('Ch' + (c + 1), 'FS')); T.notes.push('WAV samples are fractions of full scale. Enter each channel’s scale in Setup to get engineering units.');
  return T;
};

/* What a refused file looks like inside: block tags and sizes only, never its data or text. */
R.layout = (buf, name) => {
  const u = new Uint8Array(buf), out = [`Extension ${(name.match(/\.[^.]+$/) || [''])[0]}, ${u.length} bytes`, 'First 16 bytes: ' + [...u.subarray(0, 16)].map(b => b.toString(16).padStart(2, '0')).join(' ')]; let c = null; try { c = R.chunks(buf); } catch { /* not that layout */ }
  if (c) { const m = new Map(); for (const k of c.list) { const id = k.tag.toString(16).padStart(8, '0'); if (!m.has(id)) m.set(id, []); m.get(id).push(k.len); } out.push(`Kind ${c.kind}, ${c.list.length} blocks, ${c.bad} failed checksums, ${c.complete ? 'complete' : 'stops early'}`); for (const [id, l] of m) out.push(`${id} ×${l.length} ${[...new Set(l)].slice(0, 4).join('/')}`); }
  return out.join('\n');
};

/* ---------- dispatch ---------- */
R.open = async (buf, name, opt) => {
  const u = new Uint8Array(buf, 0, Math.min(512, buf.byteLength)), head = latin(u), ext = (name.match(/\.([^.]+)$/) || [])[1]?.toLowerCase() || '';
  let T = null;
  if (head.slice(4, 7) === 'Dat') T = R.native(buf, name);
  else if (/^v[rskfyt]d$/.test(ext)) throw new Error('This VibrationVIEW file does not start the way the versions this reader was checked against do. Export it from VibrationVIEW as a MATLAB file and open the .mat. Setup has a command that converts a whole folder.');
  else if (/^\x89HDF|^MATLAB 7\.3/.test(head)) throw new Error('This is a MATLAB v7.3 (HDF5) file. Save it again with “-v7” and reopen it.');
  else if (/^MATLAB 5/.test(head)) T = R.fromVars(await R.mat5(buf), name, 'MATLAB 5 file');
  else if (ext === 'vfw' || ext === 'mat') T = R.fromVars(R.mat4(buf), name, ext === 'vfw' ? 'VibrationVIEW recording (VFW)' : 'VibrationVIEW MATLAB export');
  else if (/^RIFF....WAVE/s.test(head)) T = R.wav(buf, name);
  else if (/^\s*-1\s*\r?\n\s*(58|151|15|164)/.test(head)) T = R.uff(buf, name);
  else if (/^PK\x03\x04|^\xd0\xcf\x11\xe0/.test(head)) throw new Error('Excel and zip files are not read directly. Save the sheet as CSV and open that.');
  else if (/^v[a-z]p$/.test(ext)) throw new Error('That is a test profile, not results. Open the data file VibrationVIEW saved from the run (.vrd, .vsd, .vkd) or a .vfw recording.');
  else { let zeros = 0; for (const b of u) if (b === 0) zeros++; if (zeros > 4) throw new Error('This file type is not recognised.'); T = R.text(new TextDecoder().decode(buf), name, opt); }
  if (!T) throw new Error('The file opened, but it holds none of the variables VibrationVIEW writes for a test or a recording.');
  T.size = buf.byteLength; return T;
};
root.VA.readers = R; root.VA.blankTest = blank; root.VA.channel = ch;
if (typeof module !== 'undefined') module.exports = root.VA;
})(typeof globalThis !== 'undefined' ? globalThis : this);

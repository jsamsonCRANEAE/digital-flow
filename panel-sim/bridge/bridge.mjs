#!/usr/bin/env node
/**
 * Connects the simulated panel in the browser to outside control code.
 *
 *   browser (DryRun)  <-- WebSocket 8502 -->  this process  <-- Modbus TCP 5020 / HTTP 8503 -->  LabVIEW, a PLC, a script
 *
 * Inputs (what the controller would read) are discrete inputs and input registers.
 * Outputs and operator controls are coils and holding registers. Writing an output forces that channel.
 * Analog values are IEEE 754 float32 in two registers, high word first.
 *
 * Everything listens on this computer only. Pass --host 0.0.0.0 to let other machines in, on a network you trust:
 * Modbus has no login.
 */
import http from 'node:http';
import net from 'node:net';
import { pathToFileURL } from 'node:url';
import { WebSocketServer } from 'ws';

export function makeMap(ctrl) {
  const m = { di: [], ir: [], co: [], hr: [] };
  for (const c of ctrl) for (const t of c.tags) {
    const e = { dev: c.dev, tag: t.k, dir: t.dir };
    if (t.dir === 'in') (t.bool ? m.di : m.ir).push(e); else if (t.dir === 'out' && t.bool) m.co.push(e); else m.hr.push(e);
  }
  return m;
}

export function startBridge({ host = '127.0.0.1', ws: wsPort = 8502, modbus = 5020, http: httpPort = 8503, log = console.log } = {}) {
  let page = null, state = { t: 0, ctrl: [] }, key = '', map = makeMap([]); const vals = new Map(), id = e => `${e.dev}|${e.tag}`;
  const local = h => /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(h ?? '');
  const write = (e, v) => { if (!page || page.readyState !== 1) return false; vals.set(id(e), v); page.send(JSON.stringify({ type: 'write', dev: e.dev, tag: e.tag, v })); return true; };

  /* ---- browser side. Only a page opened from disk or from this computer may connect. ---- */
  const okOrigin = o => !o || o === 'null' || o === 'file://' || o === 'dryrun://app' || (/^https?:\/\//.test(o) && local(o.replace(/^https?:\/\//, '')));
  const wss = new WebSocketServer({ host, port: wsPort, verifyClient: ({ origin }) => okOrigin(origin), maxPayload: 1 << 20 });
  wss.on('connection', s => {
    page?.close(); page = s; log('Panel connected');
    s.on('message', d => {
      let q; try { q = JSON.parse(String(d)); } catch { return; } if (q.type !== 'tags' || !Array.isArray(q.ctrl)) return;
      state = q; const k = q.ctrl.map(c => c.dev + ':' + c.tags.map(t => t.k).join()).join(';');
      if (k !== key) { key = k; map = makeMap(q.ctrl); vals.clear(); log(`Channels: ${map.di.length} discrete inputs, ${map.ir.length} analog inputs, ${map.co.length} coils, ${map.hr.length} analog outputs and variables`); }
      for (const c of q.ctrl) for (const t of c.tags) vals.set(`${c.dev}|${t.k}`, t.v ?? NaN);
    });
    s.on('close', () => { if (page === s) { page = null; log('Panel disconnected'); } });
  });

  /* ---- Modbus TCP ---- */
  const exc = (fc, code) => Buffer.from([fc | 0x80, code]);
  const bits = (list, a, n) => { const b = Buffer.alloc(Math.ceil(n / 8)); for (let i = 0; i < n; i++) if (vals.get(id(list[a + i]))) b[i >> 3] |= 1 << (i & 7); return b; };
  const regs = list => { const b = Buffer.alloc(list.length * 4); list.forEach((e, i) => b.writeFloatBE(vals.get(id(e)) ?? NaN, i * 4)); return b; };
  const half = new Map(); // first half of a float written with two single-register writes
  function pdu(p) {
    const fc = p[0]; if (p.length < 5) return exc(fc, 3); const a = p.readUInt16BE(1), n = p.readUInt16BE(3);
    if (!page) return exc(fc, 11); // gateway target device failed to respond
    if (fc === 1 || fc === 2) { const L = fc === 1 ? map.co : map.di; if (n < 1 || n > 2000) return exc(fc, 3); if (a + n > L.length) return exc(fc, 2); const b = bits(L, a, n); return Buffer.concat([Buffer.from([fc, b.length]), b]); }
    if (fc === 3 || fc === 4) { const L = fc === 3 ? map.hr : map.ir; if (n < 1 || n > 125) return exc(fc, 3); if (a + n > L.length * 2) return exc(fc, 2); const b = regs(L).subarray(a * 2, (a + n) * 2); return Buffer.concat([Buffer.from([fc, b.length]), b]); }
    if (fc === 5) { if (a >= map.co.length) return exc(fc, 2); if (n !== 0 && n !== 0xff00) return exc(fc, 3); write(map.co[a], n ? 1 : 0); return p.subarray(0, 5); }
    if (fc === 15) { if (n < 1 || n > 1968 || p[5] !== Math.ceil(n / 8) || p.length < 6 + p[5]) return exc(fc, 3); if (a + n > map.co.length) return exc(fc, 2); for (let i = 0; i < n; i++) write(map.co[a + i], (p[6 + (i >> 3)] >> (i & 7)) & 1); return p.subarray(0, 5); }
    const put = (r, words) => { for (let i = 0; i < words.length; i++) { const e = (r + i) >> 1; if ((r + i) % 2 === 0) half.set(e, words[i]); else { const b = Buffer.alloc(4); b.writeUInt16BE(half.get(e) ?? regs(map.hr).readUInt16BE(e * 4), 0); b.writeUInt16BE(words[i], 2); half.delete(e); const v = b.readFloatBE(0); if (Number.isFinite(v)) write(map.hr[e], v); } } };
    if (fc === 6) { if (a >= map.hr.length * 2) return exc(fc, 2); put(a, [n]); return p.subarray(0, 5); }
    if (fc === 16) { if (n < 1 || n > 123 || p[5] !== n * 2 || p.length < 6 + n * 2) return exc(fc, 3); if (a + n > map.hr.length * 2) return exc(fc, 2); put(a, Array.from({ length: n }, (_, i) => p.readUInt16BE(6 + i * 2))); return p.subarray(0, 5); }
    return exc(fc, 1);
  }
  const socks = new Set(), mb = net.createServer(s => {
    socks.add(s); let buf = Buffer.alloc(0); s.on('close', () => socks.delete(s)); s.on('error', () => s.destroy());
    s.on('data', d => {
      buf = Buffer.concat([buf, d]);
      while (buf.length >= 8) {
        const len = buf.readUInt16BE(4); if (buf.readUInt16BE(2) !== 0 || len < 2 || len > 254) return s.destroy(); if (buf.length < 6 + len) break;
        const r = pdu(buf.subarray(7, 6 + len)), h = Buffer.alloc(7); buf.copy(h, 0, 0, 4); h.writeUInt16BE(r.length + 1, 4); h[6] = buf[6]; s.write(Buffer.concat([h, r])); buf = buf.subarray(6 + len);
      }
    });
  }).listen(modbus, host);

  /* ---- HTTP: GET /map, GET /tags, POST /tags {"dev":"NI1","tag":"Mod3/DO0","v":1} ---- */
  const web = http.createServer((q, r) => {
    const send = (c, o) => { r.writeHead(c, { 'content-type': 'application/json' }); r.end(JSON.stringify(o, null, 1)); };
    if (local(host) && !local(q.headers.host)) return send(403, { error: 'Local requests only' });
    if (q.method === 'GET' && q.url === '/map') return send(200, { discreteInputs: map.di.map((e, i) => ({ address: i, ...e })), inputRegisters: map.ir.map((e, i) => ({ address: i * 2, ...e })), coils: map.co.map((e, i) => ({ address: i, ...e })), holdingRegisters: map.hr.map((e, i) => ({ address: i * 2, ...e })) });
    if (q.method === 'GET' && q.url === '/tags') return send(200, { connected: !!page, t: state.t, controllers: Object.fromEntries(state.ctrl.map(c => [c.dev, { alive: c.alive, tags: Object.fromEntries(c.tags.map(t => [t.k, vals.has(`${c.dev}|${t.k}`) && !Number.isNaN(vals.get(`${c.dev}|${t.k}`)) ? vals.get(`${c.dev}|${t.k}`) : null])) }])) });
    if (q.method === 'POST' && q.url === '/tags') {
      if (!/^application\/json/.test(q.headers['content-type'] ?? '')) return send(415, { error: 'Send application/json' }); let b = ''; q.on('data', d => { b += d; if (b.length > 65536) q.destroy(); });
      q.on('end', () => { let list; try { const j = JSON.parse(b); list = Array.isArray(j) ? j : [j]; } catch { return send(400, { error: 'Not JSON' }); } const bad = list.filter(e => !Number.isFinite(e?.v) || ![...map.co, ...map.hr].some(x => x.dev === e.dev && x.tag === e.tag)); if (bad.length) return send(400, { error: 'Unknown or read-only tag, or v is not a number', bad }); if (!page) return send(503, { error: 'No panel connected' }); list.forEach(e => write(e, e.v)); send(200, { written: list.length }); }); return;
    }
    send(404, { error: 'Try /map or /tags' });
  }).listen(httpPort, host);
  for (const [s, n] of [[wss, wsPort], [mb, modbus], [web, httpPort]]) s.on('error', e => { log(`Port ${n}: ${e.message}`); });
  return { close: () => { page?.terminate(); for (const s of socks) s.destroy(); wss.close(); mb.close(); web.close(); web.closeAllConnections?.(); }, get map() { return map; } };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const o = {}; for (let i = 2; i < process.argv.length; i += 2) { const k = process.argv[i].replace(/^--/, ''), v = process.argv[i + 1]; if (!['host', 'ws', 'modbus', 'http'].includes(k) || v === undefined) { console.error('Usage: npm run bridge -- [--host 127.0.0.1] [--ws 8502] [--modbus 5020] [--http 8503]'); process.exit(2); } o[k] = k === 'host' ? v : +v; }
  startBridge(o); console.log(`Bridge ready. In DryRun open Operate, External code, Connect.\n  Browser    ws://localhost:${o.ws ?? 8502}\n  Modbus TCP ${o.host ?? '127.0.0.1'}:${o.modbus ?? 5020}\n  HTTP       http://${o.host ?? '127.0.0.1'}:${o.http ?? 8503}/map`);
}

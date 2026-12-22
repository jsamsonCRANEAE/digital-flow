import net from 'node:net';
import http from 'node:http';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import WebSocket from 'ws';
// @ts-expect-error plain JavaScript module
import { startBridge } from '../bridge/bridge.mjs';

const P = { ws: 18502, modbus: 15020, http: 18503 };
let b: { close(): void }, page: WebSocket, s: net.Socket; const got: any[] = [];
const wait = (ms: number) => new Promise(r => setTimeout(r, ms));
const rq = (...pdu: number[]) => new Promise<Buffer>(res => { const h = Buffer.from([0, 7, 0, 0, 0, pdu.length + 1, 1, ...pdu]); s.once('data', (d: Buffer) => { expect(d.readUInt16BE(0)).toBe(7); expect(d.readUInt16BE(4)).toBe(d.length - 6); res(d.subarray(7)); }); s.write(h); });
const tag = (k: string, v: number | null, dir: string, bool: boolean) => ({ k, v, dir, bool });

beforeAll(async () => {
  b = startBridge({ ...P, log: () => {} }); await wait(80); page = new WebSocket(`ws://127.0.0.1:${P.ws}`); await new Promise(r => page.on('open', r)); page.on('message', (d: Buffer) => got.push(JSON.parse(String(d))));
  page.send(JSON.stringify({ type: 'tags', t: 1, ctrl: [{ dev: 'NI1', alive: true, tags: [tag('Mod2/DI0', 1, 'in', true), tag('Mod2/DI1', 0, 'in', true), tag('Mod2/DI2', 1, 'in', true), tag('Mod1/TC0', 81.25, 'in', false), tag('Mod1/TC1', null, 'in', false), tag('Mod3/DO0', 0, 'out', true), tag('Mod3/DO1', 1, 'out', true), tag('Setpoint', 80, 'var', false)] }] }));
  s = net.connect(P.modbus, '127.0.0.1'); await new Promise(r => s.on('connect', r)); await wait(80);
});
afterAll(() => { s.destroy(); b.close(); });

describe('bridge', () => {
  it('serves Modbus reads', async () => {
    expect([...(await rq(2, 0, 0, 0, 3))]).toEqual([2, 1, 0b101]);
    const f = await rq(4, 0, 0, 0, 4); expect(f[1]).toBe(8); expect(f.readFloatBE(2)).toBe(81.25); expect(f.readFloatBE(6)).toBeNaN();
    expect([...(await rq(1, 0, 0, 0, 2))]).toEqual([1, 1, 0b10]);
  });
  it('turns Modbus writes into panel writes', async () => {
    await rq(5, 0, 0, 0xff, 0); await rq(15, 0, 0, 0, 2, 1, 0b01); const v = Buffer.alloc(4); v.writeFloatBE(95.5); await rq(16, 0, 0, 0, 2, 4, ...v); await wait(50);
    expect(got.map(g => [g.tag, g.v])).toEqual([['Mod3/DO0', 1], ['Mod3/DO0', 1], ['Mod3/DO1', 0], ['Setpoint', 95.5]]);
    got.length = 0; await rq(6, 0, 0, v[0], v[1]); await rq(6, 0, 1, v[2], v[3]); await wait(30); expect(got).toEqual([{ type: 'write', dev: 'NI1', tag: 'Setpoint', v: 95.5 }]);
  });
  it('answers bad requests with the right exception', async () => { expect([...(await rq(2, 0, 9, 0, 1))]).toEqual([0x82, 2]); expect([...(await rq(43, 0, 0, 0, 1))]).toEqual([43 | 0x80, 1]); expect([...(await rq(5, 0, 0, 1, 1))]).toEqual([0x85, 3]); });
  const call = (method: string, path: string, headers: Record<string, string> = {}, body?: string) => new Promise<{ code: number; j: any }>(r => { const q = http.request({ host: '127.0.0.1', port: P.http, method, path, headers }, x => { let t = ''; x.on('data', d => (t += d)); x.on('end', () => r({ code: x.statusCode!, j: JSON.parse(t) })); }); q.end(body); });
  it('serves HTTP and refuses writes to inputs', async () => {
    const js = { 'content-type': 'application/json' }; expect((await call('GET', '/map')).j.inputRegisters[1]).toEqual({ address: 2, dev: 'NI1', tag: 'Mod1/TC1', dir: 'in' });
    expect((await call('GET', '/tags')).j.controllers.NI1.tags['Mod1/TC0']).toBe(81.25); expect((await call('POST', '/tags', js, '{"dev":"NI1","tag":"Mod3/DO1","v":1}')).code).toBe(200); expect((await call('POST', '/tags', js, '{"dev":"NI1","tag":"Mod1/TC0","v":1}')).code).toBe(400);
  });
  it('keeps web pages from other sites out', async () => {
    expect((await call('GET', '/tags', { host: 'evil.example' })).code).toBe(403); expect((await call('POST', '/tags', { 'content-type': 'text/plain' }, '{}')).code).toBe(415);
    const w = new WebSocket(`ws://127.0.0.1:${P.ws}`, { headers: { origin: 'https://evil.example' } }); expect(await new Promise(r => { w.on('open', () => r('open')); w.on('error', () => r('refused')); })).toBe('refused');
  });
});

import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Kraken } from './kraken.js';
import { Live } from './live.js';

const root = fileURLToPath(new URL('..', import.meta.url));
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.csv': 'text/csv; charset=utf-8' };

/** Only these folders are served, and never the saved state. */
function locate(path) {
  if (path === '/') path = '/web/index.html';
  else if (!/^\/(engine|data)\//.test(path)) path = '/web' + path;
  const file = normalize(join(root, path));
  const inside = ['web', 'engine', 'data'].some(d => file.startsWith(join(root, d) + sep));
  return inside && TYPES[extname(file)] && !/[\\/]data[\\/](state|cache)/.test(file) ? file : null;
}

export function app({ live, port }) {
  return createServer(async (req, res) => {
    const send = (code, body, type = TYPES['.json']) => { res.writeHead(code, { 'content-type': type, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', 'x-frame-options': 'DENY' }); res.end(body); };
    try {
      // The console controls the bot, so only pages this server served, on this computer, may talk to it.
      const host = req.headers.host ?? '', mine = [`localhost:${port()}`, `127.0.0.1:${port()}`];
      if (!mine.includes(host)) return send(403, '{"error":"Open this from the same computer"}');
      const path = decodeURIComponent(new URL(req.url, 'http://x').pathname);
      if (path === '/api/state') return send(200, JSON.stringify(live ? live.status() : { mode: 'replay' }));
      if (path === '/api/action') {
        if (req.method !== 'POST' || !/^application\/json/.test(req.headers['content-type'] ?? '')) return send(405, '{"error":"Send JSON"}');
        if (req.headers.origin && !mine.some(m => req.headers.origin === `http://${m}`)) return send(403, '{"error":"Wrong origin"}');
        if (!live) return send(409, '{"error":"Not running live"}');
        let body = '';
        for await (const c of req) if ((body += c).length > 5000) return send(413, '{"error":"Too long"}');
        try { await live.act(JSON.parse(body)); } catch (e) { return send(400, JSON.stringify({ error: e.message })); }
        return send(200, JSON.stringify(live.status()));
      }
      const file = locate(path);
      if (!file) return send(404, '{"error":"Not found"}');
      send(200, await readFile(file), TYPES[extname(file)]);
    } catch (e) { send(e.code === 'ENOENT' ? 404 : 500, JSON.stringify({ error: e.code === 'ENOENT' ? 'Not found' : 'Something went wrong' })); }
  });
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT ?? 8787), replay = process.argv.includes('--demo');
  let live = null;
  if (!replay) {
    live = new Live({ feed: new Kraken(), file: join(root, 'data', 'state.json') });
    await live.load({});
  }
  app({ live, port: () => port }).listen(port, '127.0.0.1', () => {
    console.log(`Coolhead is at http://localhost:${port} (${replay ? 'replaying past prices' : 'live prices'}, pretend money)`);
    if (live) { live.beat(); setInterval(() => live.beat(), 30e3); }
  });
}

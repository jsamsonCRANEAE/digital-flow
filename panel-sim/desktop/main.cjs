// DryRun as a program of its own. The page inside is the same one a browser shows; this file gives it a window, a folder
// for its files, and the link to LabVIEW or a PLC. It never goes online: the only network it may use is the link you start.
const { app, BrowserWindow, ipcMain, protocol, session, shell } = require('electron');
const fs = require('node:fs'), path = require('node:path');

const HOME = 'dryrun://app/', WEB = path.join(__dirname, 'web'), TYPES = { '.html': 'text/html; charset=utf-8', '.wasm': 'application/wasm', '.json': 'application/json', '.mp4': 'video/mp4', '.css': 'text/css', '.js': 'text/javascript', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' blob:; worker-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self' data: blob: ws:; base-uri 'none'; form-action 'none'; frame-src 'none'";
protocol.registerSchemesAsPrivileged([{ scheme: 'dryrun', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true, codeCache: true } }]);
app.commandLine.appendSwitch('disable-features', 'CalculateNativeWinOcclusion'); // keep simulating while LabVIEW is in front of this window
for (const k of ['disable-component-update', 'disable-background-networking', 'disable-domain-reliability', 'no-pings']) app.commandLine.appendSwitch(k); // the browser inside would otherwise look for updates
let win = null, link = null;

/* ------------------------------------------------------------------ files: one folder, by plain name only */
const folder = () => { const f = process.env.DRYRUN_FOLDER || path.join(app.getPath('documents'), 'DryRun'); fs.mkdirSync(f, { recursive: true }); return f; };
const plain = n => { const s = path.basename(String(n)).replace(/[<>:"/\\|?*\u0000-\u001f]/g, '-').replace(/[. ]+$/, '').slice(0, 120); if (!s || /^(con|prn|aux|nul|com\d|lpt\d)(\.|$)/i.test(s)) throw new Error('That name cannot be used for a file'); return s; };
const files = {
  list() { return fs.readdirSync(folder(), { withFileTypes: true }).filter(e => e.isFile() && !e.name.startsWith('.')).map(e => { const s = fs.statSync(path.join(folder(), e.name)); return { name: e.name, size: s.size, at: s.mtimeMs }; }).sort((a, b) => b.at - a.at).slice(0, 500); },
  read(n) { const f = path.join(folder(), plain(n)); if (fs.statSync(f).size > 64e6) throw new Error('That file is too big'); return fs.readFileSync(f); },
  /** Never writes over an older file: the second copy gets a number. */
  save(n, data) { const s = plain(n), m = /^(.*?)((?:\.dryrun)?\.[^.]+)?$/.exec(s); for (let i = 1; ; i++) { const name = i === 1 ? s : `${m[1]} (${i})${m[2] ?? ''}`; try { fs.writeFileSync(path.join(folder(), name), Buffer.from(data), { flag: 'wx' }); return { name, folder: folder() }; } catch (e) { if (e.code !== 'EEXIST' || i > 999) throw e; } } },
};

/* ------------------------------------------------------------------ the link to outside control code */
const wire = {
  state: () => (link ? { on: true, open: link.open, trouble: link.trouble } : { on: false }),
  async start(open) { wire.stop(); const { startBridge } = await import('./bridge.mjs'), me = { open: !!open, trouble: '' }; me.b = startBridge({ host: open ? '0.0.0.0' : '127.0.0.1', log: s => { if (/^Port /.test(s)) me.trouble = s; } }); link = me; await new Promise(r => setTimeout(r, 250)); if (me.trouble) { const t = me.trouble; wire.stop(); return { on: false, trouble: t }; } return wire.state(); },
  stop() { try { link?.b.close(); } catch { /* already shut */ } link = null; return wire.state(); },
};

const DO = { list: () => files.list(), read: n => files.read(n), save: (n, d) => files.save(n, d), folder: () => shell.openPath(folder()), full: () => { win.setFullScreen(!win.isFullScreen()); }, quit: () => app.quit(), linkState: () => wire.state(), linkStart: o => wire.start(o), linkStop: () => wire.stop() };
ipcMain.handle('dryrun', (e, what, ...a) => { if (!e.senderFrame?.url.startsWith(HOME) || !Object.hasOwn(DO, what)) throw new Error('Not allowed'); return DO[what](...a); });

function open() {
  win = new BrowserWindow({ width: 1440, height: 900, minWidth: 700, minHeight: 500, show: false, title: 'DryRun', backgroundColor: '#101214', autoHideMenuBar: true, icon: path.join(__dirname, 'res', 'icon.png'), webPreferences: { preload: path.join(__dirname, 'preload.cjs'), sandbox: true, contextIsolation: true, nodeIntegration: false, spellcheck: false, backgroundThrottling: false } });
  win.setMenu(null); win.once('ready-to-show', () => { win.maximize(); win.show(); });
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) void shell.openExternal(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith(HOME)) { e.preventDefault(); if (/^https:\/\//.test(url)) void shell.openExternal(url); } });
  win.webContents.on('before-input-event', (e, k) => { if (k.type !== 'keyDown') return; if (k.key === 'F11' || (k.alt && k.key === 'Enter')) { DO.full(); e.preventDefault(); } else if ((k.control || k.meta) && !k.shift && k.key.toLowerCase() === 'r') { win.webContents.reload(); e.preventDefault(); } });
  win.webContents.on('render-process-gone', (_e, d) => { if (d.reason !== 'clean-exit') win?.webContents.reload(); });
  win.on('closed', () => { win = null; }); void win.loadURL(HOME);
}
if (!app.requestSingleInstanceLock()) app.quit(); else {
  app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
  app.on('window-all-closed', () => { wire.stop(); app.quit(); });
  void app.whenReady().then(() => {
    const s = session.defaultSession; s.setSpellCheckerEnabled(false); if (process.platform !== 'darwin') s.setSpellCheckerLanguages([]); /* it fetches dictionaries */ s.setPermissionRequestHandler((_w, p, ok) => ok(p === 'fullscreen' || p === 'clipboard-sanitized-write')); s.setPermissionCheckHandler((_w, p) => p === 'fullscreen' || p === 'clipboard-sanitized-write');
    s.webRequest.onBeforeRequest((d, ok) => ok({ cancel: !/^(dryrun|blob|data|devtools|wss?):/.test(d.url) }));
    protocol.handle('dryrun', async q => {
      const u = new URL(q.url), rel = decodeURIComponent(u.pathname).replace(/^\/+/, '') || 'index.html', f = path.normalize(path.join(WEB, rel)); if (u.host !== 'app' || (f !== WEB && !f.startsWith(WEB + path.sep))) return new Response('Not found', { status: 404 });
      try { const b = await fs.promises.readFile(f), type = TYPES[path.extname(f)] ?? 'application/octet-stream'; return new Response(b, { headers: { 'content-type': type, 'content-length': String(b.length), 'x-content-type-options': 'nosniff', ...(type.startsWith('text/html') ? { 'content-security-policy': CSP } : {}) } }); } catch { return new Response('Not found', { status: 404 }); }
    });
    open();
  });
}

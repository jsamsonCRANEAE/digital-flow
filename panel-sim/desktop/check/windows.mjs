// Installs DryRun on a real Windows machine by clicking through its installer, uses it with a virtual game controller, and removes it.
//   node windows.mjs <setup.exe> <single-file.exe>
//   node windows.mjs --rehearse <electron> <app.asar>     the middle part alone, on any computer, with a pretend controller
import { chromium } from 'playwright-core';
import { execFileSync, spawn } from 'node:child_process';
import crypto from 'node:crypto'; import fs from 'node:fs'; import net from 'node:net'; import os from 'node:os'; import path from 'node:path'; import readline from 'node:readline';

const here = import.meta.dirname, [mode, ...rest] = process.argv.slice(2), REHEARSE = mode === '--rehearse', T0 = Date.now(), out = path.resolve('shots'), PORT = 9333, lines = [];
fs.mkdirSync(out, { recursive: true });
const wait = ms => new Promise(r => setTimeout(r, ms)), secs = () => ((Date.now() - T0) / 1000).toFixed(1);
const until = async (f, max, every = 300) => { const t = Date.now(); for (;;) { const r = await f(); if (r) return r; if (Date.now() - t > max) return null; await wait(every); } };
const note = (mark, what, got) => { lines.push([mark, what, got]); console.log(`${secs().padStart(6)}  ${mark.padEnd(4)}  ${what}${got === '' ? '' : ': ' + got}`); };
/** One thing to check. It fails on a false answer or an error, and the rest still runs. */
const check = async (what, f) => { try { const [ok, got = ''] = [await f()].flat(); note(ok ? 'ok' : 'FAIL', what, String(got)); return !!ok; } catch (e) { note('FAIL', what, e.message.split('\n').slice(0, 3).join(' ').slice(0, 300)); return false; } };
const tell = (what, got) => note('info', what, String(got));
const ps = s => execFileSync('powershell', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', s], { encoding: 'utf8', timeout: 40000 }).trim();
const hash = f => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
/** A picture of the whole screen, as a person sees it. */
const screen = name => ps(`Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i=New-Object System.Drawing.Bitmap $b.Width,$b.Height; $g=[System.Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(0,0,0,0,$i.Size); $i.Save('${path.join(out, name + '.png')}')`);
/** The same picture, small, in the run's own log, for whoever can read the log but not fetch the pictures. */
const log = name => { const f = path.join(out, name + '.png'); if (!fs.existsSync(f)) return; const s = ps(`Add-Type -AssemblyName System.Drawing; $i=[System.Drawing.Image]::FromFile('${f}'); $w=[Math]::Min(960,$i.Width); $s=New-Object System.Drawing.Bitmap $i,$w,([int]($i.Height*$w/$i.Width)); $m=New-Object IO.MemoryStream; $p=New-Object System.Drawing.Imaging.EncoderParameters 1; $p.Param[0]=New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality,[long]60); $s.Save($m,([System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|Where-Object MimeType -eq 'image/jpeg'),$p); [Convert]::ToBase64String($m.ToArray())`); console.log(`PICTURE ${name} ${s}`); };
/** Titles of the open windows of programs whose name begins so. */
const windows = name => { const s = ps(`Get-Process '${name}*' -ErrorAction SilentlyContinue | Where-Object MainWindowTitle | ForEach-Object { $_.MainWindowTitle }`); return s ? s.split(/\r?\n/) : []; };
const front = title => ps(`(New-Object -ComObject WScript.Shell).AppActivate('${title}')`) === 'True', enter = title => { front(title); ps(`Start-Sleep -Milliseconds 300; (New-Object -ComObject WScript.Shell).SendKeys('{ENTER}')`); };

/* ------------------------------------------------------------------ the controller */
async function virtualPad() {
  const c = spawn('python', ['-u', path.join(here, 'pad.py')], { stdio: ['pipe', 'pipe', 'inherit'] }), heard = [], shook = []; readline.createInterface({ input: c.stdout }).on('line', l => (l.startsWith('shook') ? shook : heard).push(l));
  const up = await until(() => heard.find(l => l.startsWith('ready')), 40000, 50); if (!up) throw new Error('The virtual controller did not start'); tell('Virtual controller', up.slice(6)); await wait(1500); const say = async s => { const n = heard.length; c.stdin.write(s + '\n'); await until(() => heard.length > n, 2000, 5); };
  return { real: true, shook, say, off: async () => { c.stdin.write('off\n'); c.stdin.end(); await wait(800); } };
}
const KEYS = ['a', 'b', 'x', 'y', 'lb', 'rb', 'lt', 'rt', 'view', 'menu', 'ls', 'rs', 'up', 'down', 'left', 'right'];
async function pretendPad(p) {
  await p.addInitScript(() => { const g = window.__g = { id: 'Xbox pretend (STANDARD GAMEPAD Vendor: 045e Product: 028e)', index: 0, mapping: 'standard', connected: true, timestamp: 0, buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })), axes: [0, 0, 0, 0] }; navigator.getGamepads = () => [g]; }); await p.reload();
  return { real: false, shook: [], off: async () => {}, say: s => p.evaluate(([w, KEYS]) => { if (w[0] === 'press') __g.buttons[KEYS.indexOf(w[1])] = { pressed: w[2] === '1', value: +w[2] }; if (w[0] === 'stick') { const o = w[1] === 'l' ? 0 : 2; __g.axes[o] = +w[2]; __g.axes[o + 1] = +w[3]; } }, [s.split(' '), KEYS]) };
}

/* ------------------------------------------------------------------ the open program */
async function attach(exe, args, max, env = {}) {
  if (await fetch(`http://127.0.0.1:${PORT}/json/version`).catch(() => null)) throw new Error('An earlier DryRun is still open');
  const c = spawn(exe, [...args, `--remote-debugging-port=${PORT}`], { stdio: 'ignore', env: { ...process.env, ...env } }), t = Date.now(); let b; b = await until(() => chromium.connectOverCDP(`http://127.0.0.1:${PORT}`, { timeout: 5000 }).catch(() => null), max, 500); if (!b) { c.kill(); throw new Error(`The program did not answer in ${max / 1000} s`); }
  const p = await until(() => b.contexts()[0]?.pages().find(q => q.url().startsWith('dryrun:')), 20000); if (!p) throw new Error('The program has no page'); p.setDefaultTimeout(30000); await p.waitForSelector('.top'); return { b, c, p, took: ((Date.now() - t) / 1000).toFixed(1) };
}

async function use(p, folder, makePad, picture) {
  const shot = async n => { try { await picture(n); } catch (e) { tell('No picture of ' + n, e.message.split('\n')[0]); } };
  const errs = [], away = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text().slice(0, 200))); p.on('request', r => !/^(dryrun|blob|data):/.test(r.url()) && away.push(r.url()));
  await p.evaluate(() => { localStorage.setItem('dryrun.space', 'panel'); }); await p.reload(); await p.waitForSelector('#tab-physics'); const pad = await makePad(p); await p.waitForSelector('#tab-physics'); await wait(1500);
  const S = (f, a) => p.evaluate(f, a), frames = () => S(() => new Promise(r => { let n = 2; const g = () => (n-- ? requestAnimationFrame(g) : r()); g(); })), press = async k => { await pad.say(`press ${k} 1`); await wait(40); await frames(); await pad.say(`press ${k} 0`); await wait(40); await frames(); };
  const middle = async sel => { const l = p.locator(sel).first(); await l.waitFor(); await l.evaluate(e => e.scrollIntoView({ block: 'center' })); await frames(); const r = await l.boundingBox(); return [r.x + r.width / 2, r.y + r.height / 2, Math.min(12, r.height / 3)]; };
  /** Steers the left stick to something and watches the pointer, as a person does, then presses A. */
  const aim = async sel => {
    const [x, y, near] = await middle(sel), left = async () => { const w = await S(() => new Promise(r => requestAnimationFrame(() => r([dryrunPad.hand.x, dryrunPad.hand.y])))); return [x - w[0], y - w[1]]; }; let d = 1e9;
    for (let i = 0; i < 250; i++) { let [dx, dy] = await left(); d = Math.hypot(dx, dy); if (d < near) { await pad.say('stick l 0 0'); await frames(); [dx, dy] = await left(); d = Math.hypot(dx, dy); if (d < near) break; } const m = Math.min(1, Math.max(0.3, d / 320)); await pad.say(`stick l ${(dx / d * m).toFixed(3)} ${(dy / d * m).toFixed(3)}`); }
    await pad.say('stick l 0 0'); if (d >= near) throw new Error(`The stick could not reach ${sel}: ${Math.round(d)} px short`); await press('a');
  };
  /** Goes straight there, then presses A on the controller. */
  const go = async sel => { const [x, y] = await middle(sel); await S(([x, y]) => dryrunPad.hand.move(x, y), [x, y]); await frames(); await press('a'); }, list = () => fs.readdirSync(folder).filter(f => f.endsWith('.json')).sort();

  await check('The window shows DryRun', async () => { const t = await p.title(), q = await S(() => [location.href, !!window.dryrunApp, typeof require, isSecureContext]); return [/DryRun/.test(t) && q[1] && q[2] === 'undefined', `${t}, ${q[0]}`]; });
  await check('The 3D view draws', async () => { const g = await S(() => { const x = dryrun.scene.canvas.getContext('webgl2'), e = x?.getExtension('WEBGL_debug_renderer_info'); return x && [x.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : x.RENDERER), x.isContextLost()]; }); const n = await S(() => new Promise(r => { let n = 0; const t = performance.now(), g = () => { n++; if (performance.now() - t < 2000) requestAnimationFrame(g); else r(Math.round(n / 2)); }; g(); })); return [g && !g[1], `${n} frames a second on ${g?.[0]}`]; });
  await shot('panel');
  await check('The controller is seen, and the first press wakes it', async () => { await S(() => window.focus()); for (let i = 0; i < 4 && !await S(() => dryrunPad.on); i++) await press('a'); return S(() => [dryrunPad.on, `${dryrunPad.here?.id}, mapping known: ${dryrunPad.here?.known}, in front: ${document.hasFocus()}`]); });
  await check('Steering with the stick opens the menu and saves the project', async () => { const n = list().length; await aim('.top .menu > summary'); await go('.menu button:text("Save project file")'); await until(() => list().length > n, 5000); return [list().length === n + 1, `${folder}: ${list().join(', ')}`]; });
  await check('Saving again keeps the first file', async () => { await go('.top .menu > summary'); await go('.menu button:text("Save project file")'); await until(() => list().length > 1, 5000); return [list().some(f => f.includes(' (2)')), list().join(', ')]; });
  await check('Opening a saved project by controller', async () => { const was = await S(() => dryrun.pr.name); await S(() => dryrun.edit(q => { q.name = 'Something else'; })); await go('.top .menu > summary'); await go('.menu button:text("Open a project file")'); await wait(700); await shot('open'); await press('a'); await until(() => S(w => dryrun.pr.name === w, was), 5000); const now = await S(() => dryrun.pr.name); return [now === was, now]; });
  const modbus = (fc, n) => new Promise((ok, no) => { const s = net.connect(5020, '127.0.0.1', () => { const b = Buffer.alloc(12); b.writeUInt16BE(1, 0); b.writeUInt16BE(6, 4); b[6] = 1; b[7] = fc; b.writeUInt16BE(n, 10); s.write(b); }); s.on('data', d => { ok(d); s.end(); }); s.on('error', no); setTimeout(() => no(new Error('no answer')), 4000); });
  await check('The link answers real Modbus', async () => { await go('#tab-operate'); await go('button:text("Start the link")'); await until(() => S(() => dryrun.bridge.state === 'on' || dryrun.bridge.state === 'live' || dryrunApp.linkState().then(s => s.on)), 8000); const d = await until(() => modbus(4, 2).then(d => d[7] === 4 && d.length >= 13 && d, () => null), 15000, 500); /* it says "not ready" until the page has sent its first values */ return [!!d, d ? `first analog input ${d.readFloatBE(9).toFixed(2)}` : 'no values in 15 s']; });
  await check('The link stops when told', async () => { await go('button:text("Stop the link")'); await wait(600); const r = await modbus(4, 2).then(() => 'still answers', e => e.code ?? e.message); return [r === 'ECONNREFUSED', r]; });
  await check('The physics engine runs', async () => { await go('.top .menu > summary'); await go('.menu button:has-text("Belt, pump")'); await wait(500); await go('#tab-physics'); const t = Date.now(); await go('button:text("Load the engine")'); await p.waitForSelector('.rigs, .phys .alarm', { timeout: 90000 }); const n = await p.locator('.rig').count(), bad = await p.locator('.phys .alarm').allInnerTexts(); return [n === 3 && !bad.length, `${n} machines after ${((Date.now() - t) / 1000).toFixed(1)} s ${bad}`]; });
  await check('Waveforms are worked out', async () => { await go('button:text("Waveforms")'); await go('button:text("Work it out")'); await p.waitForSelector('.tells, .phys .alarm', { timeout: 90000 }); const n = await p.locator('.tells > div').count(), bad = await p.locator('.phys .alarm').allInnerTexts(); return [n > 0 && !bad.length, `${n} findings ${bad}`]; });
  await shot('physics');
  await check('The hangar opens and is worked out', async () => { await go('.top button:has-text("Lab")'); await until(() => S(() => !!window.drylab?.scene), 20000); const t = Date.now(); await go('.top .menu > summary'); await go('.menu button:has-text("hangar")'); await wait(500); const ok = await until(() => S(() => !!(drylab.res && drylab.lux && !drylab.busy && !drylab.luxBusy)), 90000); return [ok, `${((Date.now() - t) / 1000).toFixed(1)} s`]; });
  await shot('hangar');
  if (pad.real) await check('Vibration reaches the controller', async () => { pad.shook.length = 0; await S(() => { dryrunPad.buzz(0.8, 0.5, 300); }); await until(() => pad.shook.length, 3000, 50); return [pad.shook.length > 0, pad.shook.slice(0, 3).join(', ')]; });
  await check('Full screen from the quick menu', async () => { const h = await S(() => innerHeight); await press('menu'); await go('.quick button:text("Full screen")'); await wait(1500); const n = await S(() => [innerHeight, screen.height, matchMedia('(display-mode: fullscreen)').matches]); return [n[2] && n[1] - n[0] < 2, `${h} to ${n[0]} of ${n[1]} px high, page says full screen: ${n[2]}`]; });
  await shot('full');
  await check('No faults in the page and nothing asked of the internet', () => [!errs.length && !away.length, [...errs, ...away].slice(0, 5).join(' | ')]);
  return { press, go, pad };
}
const quit = async (u, c) => { const gone = new Promise(r => c.on('exit', () => r(true))); await u.press('menu'); await u.go('.quick button:text("Close DryRun")').catch(() => {}); return Promise.race([gone, wait(10000).then(() => false)]); };

/* ------------------------------------------------------------------ the whole visit */
if (REHEARSE) {
  const [electron, asar] = rest, box = fs.mkdtempSync(path.join(os.tmpdir(), 'dryrun-')), folder = path.join(box, 'files'); fs.mkdirSync(folder);
  const { b, c, p, took } = await attach(electron, ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--user-data-dir=${box}/data`, asar], 30000, { DRYRUN_FOLDER: folder }); tell('Opened after', took + ' s');
  const u = await use(p, folder, pretendPad, n => p.screenshot({ path: path.join(out, n + '.png') })); await check('Closing from the quick menu', () => quit(u, c)); await b.close().catch(() => {});
} else {
  const [setup, single] = [mode, rest[0]].map(f => path.resolve(f)), dir = path.join(process.env.LOCALAPPDATA, 'Programs', 'DryRun'), exe = path.join(dir, 'DryRun.exe'), docs = ps(`[Environment]::GetFolderPath('MyDocuments')`), folder = path.join(docs, 'DryRun');
  const links = () => [[ps(`[Environment]::GetFolderPath('Desktop')`)], [ps(`[Environment]::GetFolderPath('Programs')`)]].map(d => path.join(d[0], 'DryRun.lnk')).filter(f => fs.existsSync(f)), listed = () => ps(`(Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*' -ErrorAction SilentlyContinue | Where-Object DisplayName -like 'DryRun*').DisplayName`);
  tell('Computer', ps(`$o=Get-CimInstance Win32_OperatingSystem; "$($o.Caption) $($o.Version), " + ((Get-CimInstance Win32_VideoController).Name -join ', ')`)); for (const f of [setup, single]) tell(path.basename(f), `${(fs.statSync(f).size / 1e6).toFixed(1)} MB, sha256 ${hash(f)}`);

  const S1 = 'DryRun Setup'; spawn(setup, [], { stdio: 'ignore', detached: true }).unref();
  await check('The installer opens', async () => { const w = await until(() => windows('DryRun-Setup')[0], 60000, 1000); await wait(1500); screen('setup-1'); return [!!w, w]; });
  await check('Clicking through installs it', async () => { enter(S1); await wait(1500); screen('setup-2'); enter(S1); const t = Date.now(), ok = await until(() => fs.existsSync(exe) && links().length === 2 && listed(), 120000, 1500); await wait(1500); screen('setup-3'); return [ok, `${dir}, after ${((Date.now() - t) / 1000).toFixed(0)} s`]; });
  if (!fs.existsSync(exe)) await check('Installing without the screens instead', () => { ps(`Start-Process '${setup}' -ArgumentList '/S','/currentuser' -Wait`); return fs.existsSync(exe); });
  tell('Program inside', `app.asar sha256 ${hash(path.join(dir, 'resources', 'app.asar'))}`);
  await check('Shortcuts on the desktop and in the Start menu, and listed in Settings', () => [links().length === 2 && !!listed(), `${links().length} shortcuts, "${listed()}"`]);
  await check('Finish opens DryRun, as it would for you', async () => { enter(S1); const w = await until(() => windows('DryRun').find(t => /panel and lab/i.test(t)), 45000, 1000); await wait(6000); screen('first-open'); return [!!w, w]; });
  await check('Closing the window ends the program', async () => { ps(`Get-Process DryRun -ErrorAction SilentlyContinue | Where-Object MainWindowTitle | ForEach-Object { [void]$_.CloseMainWindow() }`); return !!await until(() => !ps(`(Get-Process DryRun -ErrorAction SilentlyContinue).Id`), 15000, 700); });

  let u = null; await check('It opens again, ready to be used', async () => { const a = await attach(exe, [], 60000); await wait(1500); front('DryRun'); fs.mkdirSync(folder, { recursive: true }); u = await use(a.p, folder, virtualPad, n => (n === 'full' || n === 'panel' || n === 'hangar' ? screen(n) : a.p.screenshot({ path: path.join(out, n + '.png') }))); await check('Closing from the quick menu', () => quit(u, a.c)); await u.pad.off(); await a.b.close().catch(() => {}); return [true, `${a.took} s`]; });
  ps(`Get-Process DryRun -ErrorAction SilentlyContinue | Stop-Process -Force`); await wait(1500);

  await check('The single file opens without installing', async () => { const a = await attach(single, [], 120000); await wait(3000); screen('single'); const t = await a.p.title(); void a.p.evaluate(() => { void dryrunApp.quit(); }).catch(() => {}); await until(() => !ps(`(Get-Process DryRun -ErrorAction SilentlyContinue).Id`), 15000, 700); await a.b.close().catch(() => {}); return [/DryRun/.test(t), `${a.took} s to open, unpacking included`]; });

  await check('Uninstalling removes the program and keeps your files', async () => { const kept = fs.readdirSync(folder); ps(`Start-Process '${path.join(dir, 'Uninstall DryRun.exe')}' -ArgumentList '/S','/currentuser' -Wait`); const ok = await until(() => !fs.existsSync(exe) && !links().length && !listed(), 60000, 1000); return [ok && kept.length > 0 && fs.readdirSync(folder).length === kept.length, `${kept.length} files kept`]; });
}

const bad = lines.filter(l => l[0] === 'FAIL').length, table = `### DryRun on Windows: ${bad ? `${bad} of ${lines.filter(l => l[0] !== 'info').length} checks failed` : 'every check passed'}\n\n| | Check | Result |\n|---|---|---|\n${lines.map(l => `| ${l.map(s => String(s).replace(/\|/g, '/')).join(' | ')} |`).join('\n')}\n`;
fs.writeFileSync(path.join(out, 'report.md'), table); if (!REHEARSE) { console.log('::group::Pictures, small'); for (const n of ['setup-1', 'setup-3', 'first-open', 'panel', 'hangar', 'full', 'single']) try { log(n); } catch (e) { console.log(`No small ${n}: ${e.message.slice(0, 120)}`); } console.log('::endgroup::'); } if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, table); console.log(bad ? `\n${bad} failed` : '\nAll passed'); process.exit(bad ? 1 : 0);

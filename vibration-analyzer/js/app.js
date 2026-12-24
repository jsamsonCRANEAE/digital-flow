/* State, files, saving and the page shell. The views live in views.js and setup.js. */
(function (root) {
'use strict';
const VA = root.VA, A = VA.analyze, D = VA.dsp, $ = id => document.getElementById(id);
/* h('div.name', {onclick, title}, 'text', node, …): text always goes in as text, never as markup */
const h = (sel, p, ...kids) => { const [tag, ...cls] = sel.split('.'), e = document.createElement(tag); if (cls.length) e.className = cls.join(' '); if (p instanceof Node || typeof p !== 'object' || p === null || Array.isArray(p)) { kids.unshift(p); p = {}; } for (const [k, v] of Object.entries(p)) { if (v === undefined || v === null || v === false) continue; if (k.startsWith('on')) e[k] = v; else if (k === 'style') e.style.cssText = v; else if (k in e && typeof v !== 'string') e[k] = v; else e.setAttribute(k, v); } e.append(...kids.flat(3).filter(k => k !== null && k !== undefined && k !== false && k !== '')); return e; };
VA.h = h;
const icons = { act: '<path d="M6 1.5h6L16.500 6v6L12 16.500H6L1.500 12V6z" fill="var(--act)"/><path d="M9 5v5M9 12.600v.4" stroke="#fff" stroke-width="2" stroke-linecap="round"/>', check: '<path d="M9 1.500L17.300 16.200H.7z" fill="var(--warn)"/><path d="M9 6.500v4.600M9 13.400v.3" stroke="#101418" stroke-width="2" stroke-linecap="round"/>', note: '<circle cx="9" cy="9" r="7.700" fill="none" stroke="var(--soft)" stroke-width="1.700"/><path d="M9 8.300V13M9 5.200v.3" stroke="var(--soft)" stroke-width="2" stroke-linecap="round"/>', pass: '<circle cx="9" cy="9" r="8.400" fill="var(--good)"/><path d="M5.300 9.300l2.600 2.600 4.900-5.400" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>' };
const words = { act: 'Act', check: 'Check', note: 'Note', pass: 'Good' };
VA.icon = sev => { const s = h('span.ico', { role: 'img', 'aria-label': words[sev] }); s.innerHTML = `<svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true">${icons[sev]}</svg>`; return s; };
VA.sevWord = words;

const newRig = () => ({ ch: [], driveAxis: '', photos: [], concerns: [], demo: false });
const app = VA.app = { tests: [], cur: null, rig: newRig(), photo: 0, slots: Array(8).fill(-1), hidden: new Set(), forced: new Set(), series: null, view: 'findings', busy: 0 };
const VIEWS = [['findings', 'Findings'], ['spectra', 'Spectra'], ['kurtosis', 'Kurtosis'], ['phase', 'Phase'], ['time', 'Time'], ['series', 'Series'], ['setup', 'Setup'], ['accuracy', 'Accuracy']];
app.test = () => app.tests.find(t => t.id === app.cur) || app.tests[0];
app.chan = c => app.rig.ch[c] || (app.rig.ch[c] = { name: '', role: '', axis: '', unit: '', scale: 1, invert: false, on: true, photo: -1, x: 0, y: 0 });
app.count = () => Math.max(0, ...app.tests.map(t => t.T.channels.length));

/* Colour belongs to the channel. Up to eight are drawn at once; past that, a ninth waits until one is switched off. */
app.shown = R => {
  if (!R.T.filled) { // the first look at a test hands out the free colours: channel order up to eight, strongest first beyond that
    R.T.filled = true; const gain = c => c === R.ref ? Infinity : Math.max(0, ...R.modes.filter(m => m.c === c).map(m => m.gain)), pick = R.ch.filter(o => o.on && !o.dead && !app.hidden.has(o.c)); if (R.C > 8) pick.sort((a, b) => gain(b.c) - gain(a.c) || a.c - b.c);
    for (const { c } of pick) if (!app.slots.includes(c)) { const k = c < 8 && app.slots[c] < 0 ? c : app.slots.indexOf(-1); if (k >= 0) app.slots[k] = c; }
  }
  return app.slots.filter(c => c >= 0 && c < R.C && R.ch[c].on && !app.hidden.has(c) && (!R.ch[c].dead || app.forced.has(c))).sort((a, b) => a - b);
};
app.recolour = () => { app.slots = Array(8).fill(-1); app.hidden.clear(); app.forced.clear(); for (const t of app.tests) t.T.filled = false; };
app.colour = c => { const i = app.slots.indexOf(c); return i >= 0 ? `--s${i + 1}` : c < 8 && app.slots[c] < 0 ? `--s${c + 1}` : '--soft'; };
app.toggle = (c, R) => { if (app.shown(R).includes(c)) { app.hidden.add(c); app.forced.delete(c); if (R.C > 8) app.slots[app.slots.indexOf(c)] = -1; } else { if (!app.slots.includes(c)) { const k = c < 8 && app.slots[c] < 0 ? c : app.slots.indexOf(-1); if (k < 0) return VA.say('Eight channels are drawn at most. Switch one off first.'); app.slots[k] = c; } app.hidden.delete(c); app.forced.add(c); } render(); };

/* ---------- setup for one test: its own settings plus the shared rig ---------- */
app.setup = t => {
  const d = A.defaults(t.T), r = app.rig, S = { ...d, ...t.own, title: t.name, driveAxis: r.driveAxis, concerns: r.concerns };
  t.T.channels.forEach((_, c) => { const q = r.ch[c]; if (!q) return; if (q.name) S.names[c] = q.name; if (q.unit) S.units[c] = q.unit; if (q.role) S.roles[c] = q.role; S.axes[c] = q.axis || ''; S.scale[c] = Number(q.scale) || 1; S.invert[c] = !!q.invert; S.on[c] = q.on !== false; }); return S;
};
let turn = 0;
app.analyse = async (list = app.tests) => {
  const mine = ++turn; for (const t of list) t.stale = true; app.busy = 1; chips();
  for (const t of app.tests.filter(t => t.stale)) { try { const R = await A.run(t.T, app.setup(t)); if (mine !== turn) return; t.R = R; t.err = ''; } catch (e) { if (mine !== turn) return; t.err = e.message; t.R = null; console.error(e); } t.stale = false; chips(); if (t.id === app.cur) refresh(); await new Promise(r => setTimeout(r)); }
  const ok = app.tests.filter(t => t.R).map(t => t.R); app.series = ok.length > 1 ? A.compare(ok) : null; app.busy = 0; chips(); refresh();
};
/* the Setup form is never redrawn under someone's typing */
const refresh = () => app.view === 'setup' ? nav() : render();
let wait; app.changed = (list, soon = 500) => { keep(); clearTimeout(wait); wait = setTimeout(() => app.analyse(list), soon); };

/* ---------- opening files ---------- */
let id = 0; const isPhoto = f => /^image\//.test(f.type) || /\.(jpe?g|png|webp|gif|heic|heif|bmp)$/i.test(f.name);
app.open = async files => {
  files = [...files]; const pics = files.filter(isPhoto), data = files.filter(f => !isPhoto(f)); let good = 0; say(''); const bad = $('problems'); bad.replaceChildren();
  if (data.length) VA.say(`Reading ${data.length === 1 ? data[0].name : data.length + ' files'}…`, 0);
  for (const f of data) { let buf; try { buf = await f.arrayBuffer(); await add(f.name, buf); good++; } catch (e) { problem(f.name, e, buf); } }
  if (pics.length) { leaveDemo(); let n = 0; for (const f of pics) { try { app.rig.photos.push({ src: await shrink(f), name: f.name }); n++; } catch (e) { problem(f.name, e); } } if (n) { app.photo = app.rig.photos.length - 1; keep(); if (!app.tests.length || !good) go('setup'); VA.say(app.tests.length ? 'Photo added. Place each channel on it.' : 'Photo added. Now open the test files.'); } }
  if (good) { sortByTime(); app.cur = app.tests[app.tests.length - 1].id; keep(true); await app.analyse(app.tests); VA.say(`${good} ${good > 1 ? 'tests' : 'test'} open.${app.rig.photos.length ? '' : ' Add photos of the setup to place each sensor.'}`); if (app.view === 'accuracy') render(); } else if (!data.length || bad.childElementCount) say(''); render();
};
const sortByTime = () => { if (app.tests.every(t => t.T.time)) app.tests.sort((a, b) => a.T.time - b.T.time); };
const leaveDemo = () => { if (!app.rig.demo) return; turn++; app.tests = app.tests.filter(t => !t.T.demo); app.rig = newRig(); app.recolour(); app.series = null; VA.group('f').at = null; VA.group('f').zoom = VA.group('t').zoom = null; };
const add = async (name, buf, opt, own, tid) => {
  const T = await VA.readers.open(buf, name, opt); leaveDemo();
  const t = { id: tid || 't' + Date.now().toString(36) + id++, name: name.replace(/\.[^.]+$/, ''), file: name, T, own: own || {}, buf, opt }; app.tests.push(t); return t;
};
const problem = (name, e, buf) => {
  const box = h('div.problem', VA.icon('act'), h('div', h('b', name), h('p', e.message))); if (buf && /\.v[a-z]d$/i.test(name)) box.lastChild.append(h('p', 'If you want support added for this version, copy its layout. It lists block types and sizes, with no measurements or names.'), h('button.mini', { type: 'button', onclick: () => VA.copy(VA.readers.layout(buf, name)) }, 'Copy layout'));
  const x = h('button.mini', { type: 'button', onclick: () => box.remove() }, 'Dismiss'); box.append(x); $('problems').append(box);
};
/* photos are redrawn small, which also drops location and camera data */
const shrink = f => new Promise((ok, no) => { const u = URL.createObjectURL(f), im = new Image(); im.onload = () => { const k = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas'); c.width = Math.max(1, Math.round(im.naturalWidth * k)); c.height = Math.max(1, Math.round(im.naturalHeight * k)); const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(im, 0, 0, c.width, c.height); URL.revokeObjectURL(u); ok(c.toDataURL('image/jpeg', .85)); }; im.onerror = () => { URL.revokeObjectURL(u); no(new Error(/\.hei[cf]$/i.test(f.name) ? 'This browser cannot show HEIC photos. Save it as JPEG first, or open this page in Safari.' : 'This picture could not be opened.')); }; im.src = u; });
app.loadDemo = async () => {
  await clearSaved(); const d = VA.demo(); app.rig = newRig(); app.rig.demo = true; app.rig.driveAxis = d.rig.driveAxis; app.rig.photos = [{ src: VA.rigDrawing(), name: 'Example setup (drawing)' }]; d.rig.names.forEach((n, c) => Object.assign(app.chan(c), { name: n, role: d.rig.roles[c], axis: d.rig.axes[c], photo: 0, x: VA.rigPins[c][0], y: VA.rigPins[c][1] }));
  app.tests = d.tests.map((q, i) => ({ id: 'demo' + i, name: q.T.name, file: '', T: q.T, own: q.S })); app.cur = 'demo2'; app.recolour(); app.photo = 0; VA.group('f').at = null; await app.analyse(); render();
};
app.loadSamples = async () => { VA.say('Loading Vibration Research’s sample files…', 0); try { if (!VA.samples) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'js/samples.js'; s.onload = ok; s.onerror = () => no(new Error('The sample files could not be loaded.')); document.head.append(s); }); const fs = []; for (const [n, b64] of Object.entries(VA.samples)) fs.push(new File([await VA.readers.inflate(Uint8Array.from(atob(b64), c => c.charCodeAt(0)), 'gzip')], n)); await app.open(fs); } catch (e) { VA.say(e.message); } };
app.close = tid => { app.tests = app.tests.filter(t => t.id !== tid); forget(tid); if (app.cur === tid) app.cur = app.tests.length ? app.tests[app.tests.length - 1].id : null; if (!app.tests.length) app.recolour(); keep(); app.analyse([]); render(); };
app.closeAll = () => app.loadDemo();

/* ---------- remembering the session, in this browser only ---------- */
let db; const store = () => db || (db = new Promise((ok, no) => { const q = indexedDB.open('vibration-analyzer', 1); q.onupgradeneeded = () => q.result.createObjectStore('kv'); q.onsuccess = () => ok(q.result); q.onerror = () => no(q.error); }));
const kv = async (mode, fn) => { const d = await store(); return new Promise((ok, no) => { const t = d.transaction('kv', mode), r = fn(t.objectStore('kv')); t.oncomplete = () => ok(r && r.result); t.onerror = t.onabort = () => no(t.error); }); };
let saving; const keep = bufs => { if (app.rig.demo) return; if (bufs) for (const t of app.tests) if (!t.kept) { t.kept = true; kv('readwrite', s => s.put(t.buf, 'buf:' + t.id)).then(() => { t.buf = null; }, () => { app.noStore = true; }); } clearTimeout(saving); saving = setTimeout(() => { const session = { v: 1, cur: app.cur, rig: app.rig, tests: app.tests.map(t => ({ id: t.id, name: t.name, file: t.file, own: t.own, opt: t.opt })) }; kv('readwrite', s => s.put(JSON.parse(JSON.stringify(session)), 'session')).catch(() => { app.noStore = true; }); }, 300); };
app.keep = keep; const forget = tid => kv('readwrite', s => s.delete('buf:' + tid)).catch(() => {}), clearSaved = () => kv('readwrite', s => s.clear()).catch(() => {});
const restore = async () => { try { const s = await kv('readonly', q => q.get('session')); if (!s || !s.tests || !(s.tests.length || s.rig.photos.length)) return false; app.tests = []; app.rig = Object.assign(newRig(), s.rig); for (const q of s.tests) { const buf = await kv('readonly', k => k.get('buf:' + q.id)); if (!buf) continue; try { const t = await add(q.file, buf, q.opt, q.own, q.id); t.name = q.name; t.kept = true; t.buf = null; } catch (e) { problem(q.file, e); } } app.cur = app.tests.some(t => t.id === s.cur) ? s.cur : app.tests.length ? app.tests[0].id : null; await app.analyse(); render(); return true; } catch { app.tests = []; app.rig = newRig(); return false; } };
app.reread = async (t, opt) => { try { const buf = t.buf || await kv('readonly', k => k.get('buf:' + t.id)); if (!buf) throw new Error('Open the file again to change how it is read.'); t.T = await VA.readers.open(buf, t.file, opt); t.opt = opt; keep(); app.analyse([t]); } catch (e) { VA.say(e.message); } };

/* ---------- saving, copying, messages ---------- */
let quiet; const say = VA.say = (m, ms = 6000) => { const s = $('say'); s.textContent = m; s.hidden = !m; clearTimeout(quiet); if (m && ms) quiet = setTimeout(() => { s.hidden = true; }, ms); };
VA.copy = async txt => { try { await navigator.clipboard.writeText(txt); say('Copied.'); } catch { showText(txt); } };
const showText = txt => { const d = $('sheet'), a = h('textarea', { rows: 14, readonly: true, id: 'sheet-text', 'aria-label': 'Text to copy' }); a.value = txt; d.replaceChildren(h('p', 'Select all and copy.'), a, h('button.btn', { type: 'button', onclick: () => d.close() }, 'Close')); d.showModal(); a.select(); };
app.caps = {}; if (root.claude && root.claude.use) for (const n of ['downloads', 'sample']) root.claude.use(n).then(async v => { app.caps[n] = v; if (n === 'sample' && v) { const l = await v.limits().catch(() => null); app.caps.images = l && l.images; if (app.view === 'setup') render(); } }, () => {});
VA.save = async (filename, data, mime) => {
  if (root.claude && root.claude.use) { if (!app.caps.downloads) return data.length < 2e5 ? VA.copy(data) : say('Saving is not available in this view. Open the page in a browser on claude.ai.'); try { await app.caps.downloads.save({ filename, data }); say('Saved ' + filename + '.'); } catch (e) { say(e.code === 'declined' ? 'Not saved.' : e.code === 'rate_limited' ? 'Too many saves at once. Wait a moment and try again.' : 'Saving did not work here. Use Copy instead.'); } return; }
  const u = URL.createObjectURL(new Blob([data], { type: mime || 'text/plain' })); h('a', { href: u, download: filename }).click(); setTimeout(() => URL.revokeObjectURL(u), 2e4);
};

/* ---------- shell ---------- */
const typeName = VA.typeName = { random: 'Random', sor: 'Sine on random', sine: 'Sine sweep', shock: 'Shock', fdr: 'Field data replication', syscheck: 'System check', recording: 'Recording' };
const worst = R => { const f = R && R.findings.find(f => f.sev !== 'note' || !R.findings.some(q => q.sev === 'pass')); return f ? f.sev : 'note'; };
const chips = () => { const box = $('tests'), t0 = app.test(); box.replaceChildren(...app.tests.map(t => h('div.chip' + (t === t0 ? '.on' : ''), h('button', { type: 'button', 'aria-pressed': String(t === t0), onclick: () => { app.cur = t.id; keep(); render(); } }, t.err ? VA.icon('act') : t.stale || !t.R ? h('span.spin', { role: 'img', 'aria-label': 'Working' }) : VA.icon(worst(t.R)), h('span', h('b', t.name), h('small', t.R ? typeName[t.R.type] : t.err ? 'Could not analyse' : 'Working…'))), !t.T.demo && h('button.x', { type: 'button', 'aria-label': 'Close ' + t.name, onclick: () => app.close(t.id) }, '×')))); };
const go = app.go = (v, o = {}) => { if (o.f) { VA.group('f').at = o.f; } if (o.c !== undefined) app.focus = o.c; if (location.hash === '#' + v) { render(); } else location.hash = v; };
const nav = () => $('tabs').replaceChildren(...VIEWS.filter(([k]) => k !== 'series' || app.tests.length > 1).map(([k, n]) => h('a' + (k === app.view ? '.on' : ''), { href: '#' + k, 'aria-current': k === app.view ? 'page' : null }, n)));
const render = app.render = () => {
  const v = $('view'), t = app.test(); VA.clearCharts(); if (app.stopRig) { app.stopRig(); app.stopRig = null; } nav(); chips(); const y = root.scrollY, act = document.activeElement && document.activeElement.id; v.replaceChildren();
  if (!t && app.view !== 'setup') v.append(h('section.band', h('h1', 'Open your test files'), h('p.lead', 'Choose .vrd, .vsd, .vkd or .vfw files, or drop them anywhere here.'), h('div.row', h('button.btn', { type: 'button', onclick: () => $('file').click() }, 'Open test files'), h('button.btn.plain', { type: 'button', onclick: app.closeAll }, 'Back to the example'))));
  else if (!t) VA.views.setup(v);
  else if (t.err && app.view !== 'setup') v.append(h('section.band', h('h1', 'This test could not be analysed'), h('p', t.err), h('p', 'Check the test type and channels in Setup.')));
  else if (!t.R && app.view !== 'setup') v.append(h('section.band', h('h1', 'Working on ' + t.name), h('p', 'Large recordings can take a while.')));
  else VA.views[app.view](v, t, t.R); v.style.minHeight = ''; root.scrollTo(0, y); if (act && $(act)) $(act).focus({ preventScroll: true });
};
const route = () => { const k = location.hash.slice(1), old = app.view; app.view = VIEWS.some(v => v[0] === k) ? k : 'findings'; if (app.view === 'series' && app.tests.length < 2) app.view = 'findings'; render(); if (old !== app.view) root.scrollTo(0, 0); };
const start = async () => {
  $('open').onclick = () => $('file').click(); $('file').onchange = e => { app.open(e.target.files); e.target.value = ''; }; $('photo').onclick = () => $('pics').click(); $('pics').onchange = e => { app.open(e.target.files); e.target.value = ''; };
  let deep = 0; const files = e => e.dataTransfer && [...e.dataTransfer.types].includes('Files'); addEventListener('dragenter', e => { if (files(e)) { deep++; document.body.classList.add('drop'); } }); addEventListener('dragleave', () => { if (--deep <= 0) { deep = 0; document.body.classList.remove('drop'); } }); addEventListener('dragover', e => { if (files(e)) e.preventDefault(); }); addEventListener('drop', e => { deep = 0; document.body.classList.remove('drop'); if (files(e)) { e.preventDefault(); app.open(e.dataTransfer.files); } });
  addEventListener('hashchange', route); app.view = VIEWS.some(v => v[0] === location.hash.slice(1)) ? location.hash.slice(1) : 'findings'; nav(); await new Promise(r => setTimeout(r, 30)); if (!await restore()) await app.loadDemo();
};
VA.start = start;
})(globalThis);

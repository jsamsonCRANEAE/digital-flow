"""How long do the pictures stop after the curtain lifts? Measures one setup file; run on a fresh machine."""
import json, os, subprocess, sys, time, urllib.request
import websocket
SETUP = sys.argv[1]; HOME = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Kobo Workshop')
HOOK = """(() => { const Z = window.Z = {gaps: [], lift: 0, link: 0, wait: 0, slow: [], pace: [], load: performance.now()}; let a = performance.now(), n = 0; const f = () => { const b = performance.now(); n++; if (b - a > 350) Z.gaps.push([Math.round(a), Math.round(b - a)]); a = b; if (!Z.lift && window.kobo?.S?.st && !document.body.classList.contains('door')) Z.lift = Math.round(b); requestAnimationFrame(f); }; requestAnimationFrame(f);
 setInterval(() => { const p = window.kobo?.picture?.pace; if (p && Z.pace.at(-1)?.[1] !== p.at) Z.pace.push([Math.round(performance.now()), p.at]); Z.n = n; }, 100);
 const G = WebGL2RenderingContext.prototype; for (const k of ['linkProgram', 'getProgramParameter', 'getProgramInfoLog', 'getShaderInfoLog', 'getUniformLocation', 'drawElements', 'drawArrays', 'readPixels', 'texImage2D', 'texSubImage2D', 'texStorage2D', 'generateMipmap', 'getError']) { const o = G[k]; G[k] = function (...q) { const t = performance.now(), r = o.apply(this, q), d = performance.now() - t; if (k === 'linkProgram') Z.link++; Z[k] = (Z[k] || 0) + d; if (d > 150) Z.slow.push([Math.round(t), k, Math.round(d)]); return r; }; } })()"""
print('installing', os.path.basename(SETUP)); subprocess.run([SETUP, '/S'], timeout=300)
p = subprocess.Popen([os.path.join(HOME, 'KoboWorkshop.exe')], env={**os.environ, 'WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS': '--remote-debugging-port=9222 --enable-unsafe-swiftshader'}); w = None; n = 0
for _ in range(80):
    try: w = websocket.create_connection(next(t['webSocketDebuggerUrl'] for t in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list', timeout=5)) if t['type'] == 'page' and 'tauri' in t['url']), suppress_origin=True, timeout=90); break
    except Exception: time.sleep(.5)
def ask(m, **k):
    global n; n += 1; w.send(json.dumps({'id': n, 'method': m, 'params': k}))
    while True:
        r = json.loads(w.recv())
        if r.get('id') == n: return r.get('result') or {}
js = lambda e: ask('Runtime.evaluate', expression=e, returnByValue=True, awaitPromise=True).get('result', {}).get('value')
def till(e, s=60):
    t = time.time()
    while time.time() - t < s:
        if js(e): return True
        time.sleep(.3)
till("!!window.kobo?.S?.st && !document.getElementById('wait')"); time.sleep(16); ask('Page.enable'); ask('Page.addScriptToEvaluateOnNewDocument', source=HOOK)
for turn in ['first guitar', 'second guitar']:
    print(turn, '| at the curtain: level', js('kobo.picture.pace.at'), 'at', round(js('kobo.picture.pace.fps') or 0, 1), 'pictures a second'); js("window.Z && (Z.old = 1); document.querySelector('[data-k=new]').click(); 1")
    time.sleep(1); print('lifted', till("!!window.Z?.lift && !Z.old")); time.sleep(22); z = json.loads(js('JSON.stringify(Z)')); L = z['lift']
    print('  lift at', L, 'ms; pictures', z.get('n'), '; waits over .35 s after the lift [when, how long]:', [[a - L, d] for a, d in z['gaps'] if a + d > L]); print('  levels', [[a - L, v] for a, v in z['pace']]); print('  slow calls', [[a - L, k, d] for a, k, d in z['slow']][:40]); print('  totals', {k: round(v) for k, v in z.items() if isinstance(v, (int, float))}); js('koboHost.door.drop(); 1'); time.sleep(4)
p.kill()

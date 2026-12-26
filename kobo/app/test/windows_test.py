"""Installs the finished setup program on a real Windows machine and uses it as a person would, with a virtual Xbox controller that Windows itself cannot tell from a real one.
python windows_test.py path\\to\\setup.exe      (needs: pip install websocket-client vgamepad pillow; the ViGEmBus driver)"""
import base64, ctypes, glob, io, json, os, shutil, subprocess, sys, time, traceback, urllib.request, winreg
import websocket

SETUP = os.path.abspath(sys.argv[1]); LOCAL = os.environ['LOCALAPPDATA']; HOME = os.path.join(LOCAL, 'Programs', 'Kobo Workshop'); EXE = os.path.join(HOME, 'KoboWorkshop.exe'); OUT = os.path.join(os.getcwd(), 'shots'); os.makedirs(OUT, exist_ok=True)
buf = ctypes.create_unicode_buffer(260); ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf); SHELF = os.path.join(buf.value, 'Kobo Guitars'); UNKEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\KoboWorkshop'
bad = []; done = 0
def ok(name, good, detail=''):
    global done; done += 1; print(('PASS ' if good else 'FAIL ') + name, detail, flush=True); bad.append(name) if not good else None; return good
def until(f, s=10, step=.1):
    t = time.time()
    while time.time() - t < s:
        try:
            v = f()
            if v: return v
        except Exception: pass
        time.sleep(step)
    return None
def show(name, img):                                                    # pictures come home through the log, small
    img = img.convert('RGB'); img.save(os.path.join(OUT, name + '.png')); img.thumbnail((960, 960)); b = io.BytesIO(); img.save(b, 'JPEG', quality=62); print(f'PICTURE {name} ' + base64.b64encode(b.getvalue()).decode(), flush=True)
def screen(name):
    from PIL import ImageGrab
    try: show(name, ImageGrab.grab())
    except Exception as e: print('no screen picture:', e)
def reg(k, v):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, k) as h: return winreg.QueryValueEx(h, v)[0]
    except OSError: return None
def running(): return EXE.lower() in subprocess.run(['powershell', '-NoProfile', '-Command', "(Get-Process KoboWorkshop -ErrorAction SilentlyContinue).Path"], capture_output=True, text=True).stdout.lower()
def guitars(): return {os.path.basename(f)[:-7]: json.load(open(f, encoding='utf8')) for f in glob.glob(os.path.join(SHELF, '*.guitar'))}

# ---------- a controller plugged in at the driver ----------
import vgamepad as vg
felt = []; KIND = []
def heard(client, target, large_motor, small_motor, led_number, user_data): felt.append((large_motor, small_motor))
XB = dict(A='A', B='B', X='X', Y='Y', LB='LEFT_SHOULDER', RB='RIGHT_SHOULDER', MENU='START', VIEW='BACK', UP='DPAD_UP', DOWN='DPAD_DOWN', LEFT='DPAD_LEFT', RIGHT='DPAD_RIGHT'); PS = dict(A='CROSS', B='CIRCLE', X='SQUARE', Y='TRIANGLE', LB='SHOULDER_LEFT', RB='SHOULDER_RIGHT', MENU='OPTIONS', VIEW='SHARE'); WAY = dict(UP='NORTH', DOWN='SOUTH', LEFT='WEST', RIGHT='EAST')
class Pad:
    """An Xbox controller where Windows has its driver (every desktop edition), else a PlayStation one, which any Windows takes"""
    def __init__(s):
        if not KIND:
            for k in ('xbox', 'playstation'):
                try: g = vg.VX360Gamepad() if k == 'xbox' else vg.VDS4Gamepad(); KIND.append(k); s.g = g; break
                except Exception as e: print('debug', k, 'virtual controller:', e, '| driver file present:', os.path.exists(r'C:\Windows\INF\xusb22.inf'), '|', subprocess.run(['powershell', '-NoProfile', '-Command', "Get-PnpDevice -PresentOnly | Where-Object Status -ne 'OK' | ForEach-Object { $_.FriendlyName + ' ' + $_.InstanceId + ' ' + $_.Problem }"], capture_output=True, text=True).stdout.replace('\n', '; ')[:600])
            assert KIND, 'no virtual controller could be plugged in'; print('focus controller kind:', KIND[0])
        else: s.g = vg.VX360Gamepad() if KIND[0] == 'xbox' else vg.VDS4Gamepad()
        s.g.register_notification(callback_function=heard); s.g.update(); time.sleep(1.5)
    def key(s, b, down):
        if KIND[0] == 'xbox': (s.g.press_button if down else s.g.release_button)(button=getattr(vg.XUSB_BUTTON, 'XUSB_GAMEPAD_' + XB[b]))
        elif b in WAY: s.g.directional_pad(direction=getattr(vg.DS4_DPAD_DIRECTIONS, 'DS4_BUTTON_DPAD_' + (WAY[b] if down else 'NONE')))
        else: (s.g.press_button if down else s.g.release_button)(button=getattr(vg.DS4_BUTTONS, 'DS4_BUTTON_' + PS[b]))
        s.g.update()
    gap = .5; slow = 1; hold = .3                                                    # without a graphics card there are few frames: rest longer between taps, draw longer strokes
    def tap(s, b, n=1):
        for _ in range(n): s.key(b, True); time.sleep(s.hold); s.key(b, False); time.sleep(s.gap)
    def stick(s, x, y): s.g.left_joystick_float(x_value_float=x, y_value_float=-y if KIND[0] == 'xbox' else y); s.g.update()      # y here is toward you, as in the workshop
    def rt(s, v): s.g.right_trigger_float(value_float=v); s.g.update()
    def stroke(s, x, y, t): s.rt(1); time.sleep(.15 * s.slow); s.stick(x, y); time.sleep(t * s.slow); s.stick(0, 0); s.rt(0); time.sleep(.9 * s.slow)

U = ctypes.windll.user32; U.FindWindowW.restype = ctypes.c_void_p; U.GetForegroundWindow.restype = ctypes.c_void_p
def title():
    t = ctypes.create_unicode_buffer(200); U.GetWindowTextW(ctypes.c_void_p(U.GetForegroundWindow()), t, 200); return t.value
def forward(h): U.keybd_event(0x12, 0, 0, 0); U.SetForegroundWindow(ctypes.c_void_p(h)); U.keybd_event(0x12, 0, 2, 0); time.sleep(1)

class App:
    """The program, and a line to the page inside it. Nothing here pretends to be a browser, a mouse or a window in front."""
    def __init__(s, *args): s.p = subprocess.Popen([EXE, *args], env={**os.environ, 'WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS': '--remote-debugging-port=9222 --enable-unsafe-swiftshader'}); s.t = time.time(); s.link()
    def link(s):
        def go(): s.n = 0; s.w = websocket.create_connection(next(t['webSocketDebuggerUrl'] for t in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list', timeout=5)) if t['type'] == 'page' and 'tauri' in t['url']), suppress_origin=True, timeout=60); return True
        assert until(go, 40, .5), 'the window never opened'; assert until(lambda: s.js("!!window.kobo?.S?.st && !document.getElementById('wait')"), 90, .5), 'the workshop never opened'; s.took = time.time() - s.t
    def ask(s, method, **k):
        s.n += 1; s.w.send(json.dumps({'id': s.n, 'method': method, 'params': k}))
        while True:
            r = json.loads(s.w.recv())
            if r.get('id') == s.n: return r.get('result') or {}
    def js(s, e):
        r = s.ask('Runtime.evaluate', expression=e, returnByValue=True, awaitPromise=True)
        if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'])[:400])
        return r.get('result', {}).get('value')
    def shot(s, n):
        from PIL import Image
        show(n, Image.open(io.BytesIO(base64.b64decode(s.ask('Page.captureScreenshot')['data']))))
    def fps(s, t=3): return s.js(f"new Promise(r => {{ let n = 0, t0 = performance.now(); const f = () => {{ n++; const d = performance.now() - t0; d > {t * 1000} ? r(n * 1000 / d) : requestAnimationFrame(f); }}; requestAnimationFrame(f); }})")
    def gone(s, t=12):
        try: return s.p.wait(t)
        except subprocess.TimeoutExpired: return None

def install():
    t = time.time(); r = subprocess.run([SETUP, '/S'], timeout=300); ok('setup runs quietly, no administrator prompt', r.returncode == 0, f'{time.time() - t:.0f} s')
    ok('program, loader and plans are in place', all(os.path.exists(os.path.join(HOME, f)) for f in ['KoboWorkshop.exe', 'WebView2Loader.dll', 'Uninstall.exe', r'Plans\How to build it.html']))
    ok('listed in Windows settings', reg(UNKEY, 'DisplayName') == 'Kobo Workshop', reg(UNKEY, 'DisplayVersion')); ok('in the Start menu', os.path.exists(os.path.join(os.environ['APPDATA'], r'Microsoft\Windows\Start Menu\Programs\Kobo Workshop.lnk'))); ok('guitar files belong to it', 'KoboWorkshop.exe' in (reg(r'Software\Classes\KoboWorkshop.guitar\shell\open\command', '') or ''))

def play():
    shutil.rmtree(SHELF, ignore_errors=True); a = App(); ok('opens', True, f'{a.took:.1f} s to the curtain on this machine'); print('engine', a.js('navigator.userAgent'), '|', a.js("(() => { const g = document.createElement('canvas').getContext('webgl2'), e = g?.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'no webgl'; })()"))
    ok('fills the screen', a.js('[innerWidth * devicePixelRatio, screen.width * devicePixelRatio, innerHeight, screen.height]')[0] >= a.js('screen.width * devicePixelRatio') - 2, a.js('[innerWidth, innerHeight, screen.width, screen.height]')); time.sleep(2); screen('1_curtain'); a.shot('1b_page')
    pad = Pad(); pad.tap('B'); g = until(lambda: a.js("(() => { const g = kobo.pad.raw(); return g && {id: g.id, mapping: g.mapping, shakes: g.vibrationActuator?.effects || (g.vibrationActuator ? ['yes'] : null)}; })()"), 10); ok('Windows and the workshop see the controller', bool(g) and g['mapping'] == 'standard', g)
    if not g: return a, pad
    ok('the curtain says so', until(lambda: 'ready' in a.js("document.getElementById('pads').textContent"), 5), a.js("document.getElementById('pads').textContent"))
    K = "kobo.pad.cur?.dataset?.k"; me = U.FindWindowW(None, 'Kobo Workshop'); print('focus in front:', title(), '| the page has the keys:', a.js('document.hasFocus()'))
    k0 = a.js(K); note = subprocess.Popen(['notepad.exe']); until(lambda: U.FindWindowW('Notepad', None), 10); forward(U.FindWindowW('Notepad', None)); f = title(); pad.tap('RIGHT', 1); k1 = a.js(K); ok('behind another window it leaves the controller alone', 'Kobo' not in f and k1 == k0 and not a.js('document.hasFocus()'), f'{f} in front, {k0} then {k1}')
    subprocess.run(['taskkill', '/F', '/IM', 'notepad.exe'], capture_output=True); time.sleep(1)
    if title() != 'Kobo Workshop': forward(me)
    pad.tap('RIGHT'); k2 = a.js(K); ok('and takes it up again when you come back', k2 != k0, f'{title()} in front, {k0} then {k2}')
    for _ in range(4): time.sleep(3.3); print('focus frames a second:', round(a.fps(2), 1), a.js('[kobo.picture.pace.at, kobo.picture.pace.fps, kobo.picture.pace.soft]'))
    def steady(where): f = a.fps(); pad.gap = max(.22, 2.5 / f); pad.slow = max(1, min(6, 20 / f)); pad.hold = max(.09, 1.5 / f); print(f'focus {where}: {f:.1f} pictures a second, so each press lasts {pad.hold:.2f} s')      # no graphics card here: a person would hold a little longer too
    steady('menu')
    pad.tap('LEFT', 4); n = a.js("kobo.pad.cur?.dataset.k"); ok('D-pad chooses a cloth', n == 'new', n); pad.tap('A'); ok('A starts a new guitar and lifts the curtain', until(lambda: a.js("!!window.kobo?.S?.st && !document.body.classList.contains('door') && kobo.S.tool === 'rive'"), 60, .5)); time.sleep(3)
    G = guitars(); name = next(iter(G), None); ok('it is a file in Documents', len(G) == 1, f'{SHELF} {name}'); screen('2_bench'); steady('splitting bench'); pad.tap('B', 2)
    a.js("(() => { const E = window.E = [], t0 = performance.now(), T = () => Math.round(performance.now() - t0); let f = performance.now(), i = f, down = 0; const pic = () => { const n = performance.now(); if (n - f > 700) E.push([T(), 'no picture for', Math.round(n - f)]); f = n; requestAnimationFrame(pic); }; requestAnimationFrame(pic); setInterval(() => { const n = performance.now(); if (n - i > 250) E.push([T(), 'page busy for', Math.round(n - i)]); i = n; const g = kobo.pad.raw(), d = g ? +g.buttons[5].pressed : -1; if (d !== down) { E.push([T(), d === 1 ? 'RB down' : d ? 'no controller' : 'RB up', kobo.S.tool, document.hasFocus() ? '' : 'NO FOCUS']); down = d; } }, 8); for (const e of ['blur', 'focus']) addEventListener(e, () => E.push([T(), e])); })()")
    T = [a.js('kobo.S.tool')]
    for _ in range(26):                                                  # the hand benches stand between the older tools now
        if T[-1] == 'plane': break
        f = a.fps(1.5); pad.hold = max(.09, 1.8 / f); pad.gap = max(.22, 2.5 / f); pad.tap('RB'); time.sleep(max(.6, 2 / f)); T.append(a.js('kobo.S.tool'))      # a close view of wood fills the screen and takes longer to draw without a graphics card
    if len(T) > 20: print('focus walk was slow, what the page saw:', a.js('JSON.stringify(E)'))
    ok('shoulder buttons walk to the plane', T[-1] == 'plane' and len(T) > 3, ' '.join(T)); time.sleep(3); steady('plane'); pad.tap('B'); time.sleep(1); felt.clear()
    m0, n0 = a.js('kobo.S.st.mean'), a.js('kobo.S.acts.length'); [pad.stroke(0, 1, 2.2) for _ in range(3)]; m1, n1 = a.js('kobo.S.st.mean'), a.js('kobo.S.acts.length'); ok('trigger and stick plane the top', n1 > n0 and m1 < m0, f'{m0:.3f} to {m1:.3f} mm in {n1 - n0} strokes'); ok('the controller shook, as Windows passed it on', any(x or y for x, y in felt), felt[:4]); a.shot('3_plane')
    time.sleep(2); G = guitars(); ok('the strokes are on disk by themselves', len(G[name]['state']['acts']) == n1, f"{len(G[name]['state']['acts'])} strokes, stage {G[name]['stage']}, photo {len(G[name].get('photo', '')) // 1024} KB")
    r = subprocess.run(['powercfg', '/requests'], capture_output=True, text=True).stdout; until(lambda: 'KoboWorkshop' in subprocess.run(['powercfg', '/requests'], capture_output=True, text=True).stdout, 35, 3); r = subprocess.run(['powercfg', '/requests'], capture_output=True, text=True).stdout; ok('the screen is kept awake while you play', 'KoboWorkshop' in r, ' '.join(r.split())[:200])
    H = a.js("kobo.stations.list.map(b => b.name).join(' ')"); ok('all seven hand benches are there', H.split() == ['togi', 'rosette', 'hari', 'waku', 'heri', 'kasagi', 'koma'], H)
    a.js("kobo.pick('togi_flat')"); time.sleep(3); steady('sharpening'); pad.tap('B'); time.sleep(.6); pad.tap('Y'); time.sleep(.8); [pad.stroke(0, y, 1.2) for y in (1, -1, 1)]; time.sleep(1.5); a.shot('5_stone')
    R = a.js("kobo.kit.json ? document.getElementById('slipBody').innerText : ''"); ok('Y wets the stone and the trigger rubs it', a.js("kobo.stations.begun('togi')"), ' '.join(R.split())[:160]); G = guitars(); ok('the hand bench is on disk too', 'togi' in (G[name]['state'].get('st') or {}), list(G[name]['state'].get('st') or {})); n1 = len(G[name]['state']['acts'])
    second = subprocess.Popen([EXE]); ok('opening it twice keeps one workshop', until(lambda: second.poll() is not None, 40) is not None and a.p.poll() is None)
    old = pad; del pad.g; ok('it notices the controller going to sleep', until(lambda: 'gone quiet' in a.js("document.getElementById('mentorWhat').textContent"), 12)); pad = Pad(); pad.gap, pad.slow, pad.hold = old.gap, old.slow, old.hold; pad.tap('B'); time.sleep(1)
    pad.tap('MENU'); ok('Menu lets the curtain down', until(lambda: a.js("document.body.classList.contains('door')"), 5)); time.sleep(1.5); steady('menu again'); screen('4_pause')
    for _ in range(9):
        if a.js("kobo.pad.cur?.dataset.k") == 'out': break
        pad.tap('RIGHT')
    pad.tap('A'); c = a.gone(); ok('Leave closes the program', c == 0, c); ok('nothing is left running', until(lambda: not running(), 8)); return name, n1, pad

def again(name, n1):
    copy = os.path.join(os.environ['TEMP'], 'Karigane.guitar'); shutil.copy(os.path.join(SHELF, name + '.guitar'), copy); a = App(); ok('it remembers', a.js('kobo.S.acts.length') == n1 and a.js("document.querySelector('#says h2').textContent").find(name) >= 0, a.js("document.getElementById('says').textContent")); a.shot('5_continue')
    subprocess.Popen(['cmd', '/c', 'start', '', copy]); time.sleep(4); a.link(); ok('double-clicking a guitar file opens it', until(lambda: 'Karigane' in guitars() and a.js("!document.body.classList.contains('door')"), 30, .5), list(guitars()))
    u = ctypes.windll.user32; h = []; CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p); t = ctypes.create_unicode_buffer(99); u.EnumWindows(CB(lambda w, _: (u.GetWindowTextW(ctypes.c_void_p(w), t, 99), h.append(w) if t.value == 'Kobo Workshop' and u.IsWindowVisible(ctypes.c_void_p(w)) else 0, True)[-1]), 0); ok('its window is named', len(h) == 1, len(h)); before = guitars()['Karigane']['touched']; print('focus a photo takes', a.js("(() => { const t = performance.now(); kobo.photo(480, 300); return Math.round(performance.now() - t); })()"), 'ms')
    [u.PostMessageW(ctypes.c_void_p(w), 0x10, 0, 0) for w in h]; t0 = time.time(); c = a.gone(); after = guitars()['Karigane']['touched']; ok('closing the window saves first', c == 0 and after > before, f'closed in {time.time() - t0:.1f} s, saved {after - before} ms after the last time')
    f = os.path.join(LOCAL, 'luthier.kobo.workshop', 'trouble.txt'); e = open(f, encoding='utf8').read()[:3000] if os.path.exists(f) else ''; ok('nothing in the trouble file', not e, e)

def uninstall():
    subprocess.run([os.path.join(HOME, 'Uninstall.exe'), '/S'], timeout=120); ok('uninstall takes the program away', until(lambda: not os.path.exists(HOME), 30, .5), os.listdir(HOME) if os.path.exists(HOME) else ''); left = lambda: [n for n, there in [('Windows settings', reg(UNKEY, 'DisplayName')), ('Start menu', os.path.exists(os.path.join(os.environ['APPDATA'], r'Microsoft\Windows\Start Menu\Programs\Kobo Workshop.lnk'))), ('file type', reg(r'Software\Classes\KoboWorkshop.guitar\shell\open\command', ''))] if there]; ok('and its entries', until(lambda: not left(), 30, .2), left())   # it clears these after the folder; ok('but never the guitars', len(guitars()) == 2, list(guitars()))

try:
    install()
    r = play()
    if len(r) == 3: again(r[0], r[1])
    uninstall()
except Exception: traceback.print_exc(); bad.append('stopped early'); screen('stopped'); f = os.path.join(LOCAL, 'luthier.kobo.workshop', 'trouble.txt'); print(open(f, encoding='utf8').read()[:3000] if os.path.exists(f) else 'no trouble file')
print(f'{done - len(bad)} of {done} checks passed. ' + ('Not passed: ' + '; '.join(bad) if bad else 'All good.')); sys.exit(bool(bad))

"""What is built from what, in one place. Nobody has to remember the order any more, and nothing is forgotten when a part changes.

    python graph.py                    what is out of date, and which file made it so
    python graph.py build [name ...]   rebuild only that, side by side where possible; stops what depends on a failure and shows the reason
    python graph.py check [name ...]   build, then every check whose files have changed since it last passed (--all: every check)
    python graph.py next               the work list: what the model is still guessing, biggest first, and what would settle it
    python graph.py adopt [name ...]   take what lies there as up to date, without building (after a build by hand)

The loop is: next, change something, check, commit, next. Run it with the Python that has requirements.txt; the checks of the page need Node with Playwright.

A step runs again when the content of a file it reads has changed, not its date. If a step runs and its result comes out the same, nothing after it runs. Python files a step imports count as read.
A fresh copy of the project needs nothing else: python graph.py check builds all of it, and git status must be clean afterwards. The first time, the castings take long.
build.sh stays for what is seldom needed: views, room and factory."""
import ast, functools, hashlib, json, os, re, subprocess, sys, threading, time
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
CACHE, STATE = Path('blender/cache'), Path('blender/cache/graph.json')
CORES = os.cpu_count() or 4
PY = sys.executable
MODS = 'body interior gearbox engine_van chassis bay spare'.split()


# ---- what a Python file pulls in -------------------------------------------------------------------------------------------
@functools.cache
def pulls(file, words=False, leaf=()):
    """Every file of ours that this one imports, and theirs. words: also modules it names in a text, for the ones that load them by name. leaf: files that lend one small function, so what they import does not matter"""
    seen, todo = set(), [Path(file)]
    while todo:
        f = todo.pop()
        if f in seen or not f.exists():
            continue
        seen.add(f)
        if str(f) in leaf:
            continue
        names = set()
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(n, ast.Import):
                names |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                names.add(n.module.split('.')[0])
            elif words and f == Path(file) and isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier():
                names.add(n.value)
        for home in {f.parent, ROOT.joinpath('blender').relative_to(ROOT)}:
            todo += [home / f'{m}.py' for m in names if (home / f'{m}.py').exists()]
    return frozenset(map(str, seen))


# ---- the graph ---------------------------------------------------------------------------------------------------------------
NODES = {}


def step(name, cmd, reads=(), gives=(), py=None, words=False, cores=1, check=False, slow=False, needs=None, leaf=()):
    own = pulls(py, words, leaf) if py else ()
    reads = [*reads, *own]
    if any(f.endswith(('/engine_van.py', '/gearbox.py')) for f in reads):
        reads += ['data/engine/in_van.json']                                                # where the engine stands
    if any(f.endswith('/engine_van.py') for f in own) and name not in ('bench',):
        reads += ['blender/cache/engine_van.thin', 'blender/cache/engine_pieces/*']        # the engine's shapes, thinned out once and kept
    NODES[name] = dict(cmd=cmd, reads=reads, gives=list(gives), cores=min(cores, CORES), check=check, slow=slow, needs=needs)


py = lambda f, *a: [PY, '-B', f, *a]
step('skin', py('blender/skin.py'), ['data/body_shape.json'], gives=['blender/cache/skin/*'], py='blender/skin.py', cores=2)
step('bench', py('blender/engine_van.py'), ['blender/lab/*.py', 'data/engine/in_van.json'], ['blender/cache/engine_van.thin', 'blender/cache/engine_pieces/*'], 'blender/engine_van.py', cores=4)
for m in MODS:
    step(f'part {m}', py('blender/mesh_parts.py', m), [*pulls(f'blender/{m}.py'), 'data/measurements.json', *(['data/fuses.json'] if m in ('bay', 'interior') else []), *(['data/wiring.json'] if m == 'bay' else []), *(['blender/cache/skin/*'] if m in ('body', 'interior') else []), *(['blender/cache/engine_van.thin'] if any('engine_van.py' in f for f in pulls(f'blender/{m}.py')) else [])],
         [f'blender/cache/{m}.pkl'], 'blender/mesh_parts.py')
PKL = [f'blender/cache/{m}.pkl' for m in MODS]
step('fit', py('blender/meets.py'), PKL, py='blender/meets.py', words=True, check=True)
step('van', py('blender/export_web.py'), [*PKL, 'blender/front.py'], [*(f'blender/cache/{n}.raw.glb' for n in ('van', 'lift', 'tools')), 'web/assets/parts.json'], 'blender/export_web.py')
step('service', py('blender/service.py'), ['blender/views.json', *PKL], ['web/assets/service.json'], 'blender/service.py', True, cores=4)
step('wires', py('blender/wires.py'), ['data/codes.json', 'web/assets/parts.json', 'web/assets/service.json'], ['web/assets/codes.json'], 'blender/wires.py', True)
step('fuse map', py('blender/fusemap.py'), ['data/fuses.json', 'web/assets/parts.json'], ['web/assets/fuses.json'], 'blender/fusemap.py')
step('wiring sheets', py('blender/wiremap.py'), ['data/wiring.json', 'data/fuses.json', 'data/codes.json', 'web/assets/parts.json'], ['web/assets/wiring.json'], 'blender/wiremap.py')
step('live circuits', py('blender/live.py'), [*(f'web/assets/{f}.json' for f in ('codes', 'fuses', 'wiring', 'parts', 'joints'))], ['web/assets/live.json'], 'blender/live.py', True)
step('specs', py('blender/specs.py'), [*PKL, 'data/engine/in_van.json', 'web/assets/service.json', 'blender/cache/engine_pieces/*'], ['web/assets/specs.json'], 'blender/specs.py')
step('pack', py('blender/pack.py', 'van', 'lift', 'tools'), [f'blender/cache/{n}.raw.glb' for n in ('van', 'lift', 'tools')] + ['data/body_shape.json', 'blender/cache/skin/*'], [f'web/assets/{n}.json' for n in ('van', 'lift', 'tools')], 'blender/pack.py')
step('pieces', py('blender/pieces.py'), [*PKL, 'data/pieces.txt', 'data/engine/in_van.json', 'web/assets/lab.json'], ['web/assets/pieces.json'], 'blender/pieces.py', cores=4)
step('joints', py('blender/pivots.py'), [*{f for m in MODS for f in pulls(f'blender/{m}.py')}, 'blender/front.py', 'blender/cache/engine_van.thin'], ['web/assets/joints.json'], 'blender/pivots.py', cores=2)
SHOWN = ['van.json', 'parts.json', 'lift.json', 'room.json', 'room.jpg', 'env.png', 'tools.json', 'service.json']
step('sizes', py('graph.py', 'sizes'), [f'web/assets/{f}' for f in SHOWN], ['web/js/sizes.js'])

step('engine bench', py('blender/lab/export.py'), ['blender/lab/*.py', 'data/engine/*.json', 'data/engine/audit/*.json'], ['blender/cache/lab.raw.glb', 'blender/cache/lab_*.raw.glb', 'web/assets/lab.json'], 'blender/lab/export.py', cores=4, leaf=('blender/garage.py', 'blender/bench.py'))
step('pack bench', py('blender/pack.py', 'lab'), ['blender/cache/lab.raw.glb', 'blender/cache/lab_*.raw.glb'], ['web/assets/lab_*.json'], 'blender/pack.py', cores=2)

IMPORT = 'unreal/SiennaTwin/Import'
step('unreal', py('blender/export_unreal.py'), ['blender/cache/van.raw.glb', 'blender/cache/tools.raw.glb', 'blender/cache/lab_*.raw.glb', *(f'web/assets/{f}.json' for f in ('parts', 'specs', 'service', 'numbers', 'lab', 'codes')), 'unreal/SiennaTwin/Content/Python/twin_shop.py', 'data/engine/*.json', *(f'web/js/{f}.js' for f in ('world', 'move', 'shop', 'detail'))],
     [f'{IMPORT}/{f}' for f in ('twin.json', 'van.glb', 'garage.glb', 'tools.glb', 'engine_*.glb')], 'blender/export_unreal.py')
step('paint shop', py('blender/paintshop/export.py', 'blender/cache/van.raw.glb', IMPORT), ['blender/cache/van.raw.glb', 'blender/paintshop/*.py', 'data/factory/*.json'], [f'{IMPORT}/{f}' for f in ('paint.json', 'paint.glb', 'paint_body.glb')], 'blender/paintshop/export.py', cores=2)
TWIN = [f'unreal/SiennaTwin/{f}' for f in ('BUILD_TWIN.bat', 'README.md', '*.uproject', 'Config/*', 'Preview/*', 'Content/Python/*.py')]
step('zip', py('unreal/package.py'), [*TWIN, f'{IMPORT}/*', f'{IMPORT}/Sounds/*'], ['blender/cache/SiennaTwin.zip'], 'unreal/package.py')

PAGE = ['web/index.html', 'web/style.css', 'web/js/*.js', 'web/js/works/*.js', 'web/assets/*', 'web/clips/*', 'tests/viewer.test.js']
for g in 'desktop panels engine pieces works factory care fuses live film phone'.split():
    step(f'page {g}', ['node', 'tests/viewer.test.js', g], PAGE, check=True, cores=2, needs='node')
SCRIPTS = ['unreal/SiennaTwin/Content/Python/*.py', f'{IMPORT}/*', 'tests/fake_unreal.py', 'tests/unreal_names.json']
for t, args, n in (('test_unreal', 'import moves', 1), ('test_play', 'shop walk', 1), ('test_visit', 'clock level', 1)):
    for a in args.split():
        step(f'{t[5:]} {a}', py(f'tests/{t}.py', a, *([f'{ROOT}/{IMPORT}/'] if t == 'test_visit' else [])), SCRIPTS, py=f'tests/{t}.py', check=True, cores=n)
step('materials', py('tests/test_look.py'), [*SCRIPTS, 'web/js/*.js'], py='tests/test_look.py', check=True, needs='DXC')
step('solids', py('tests/test_solids.py', *(f'{IMPORT}/{f}.glb' for f in ('van', 'garage', 'tools', 'paint', 'paint_body'))), [f'{IMPORT}/*.glb'], py='tests/test_solids.py', check=True)
for t, more in (('paint', ['data/factory/*.json', 'blender/paintshop/*.py']), ('paint_shop', ['data/factory/*.json', 'blender/paintshop/*.py']), ('plant', ['data/factory/*.json', 'blender/*.py']), ('engine_book', ['data/engine/*'])):
    step(t.replace('_', ' ') + ' rules', py(f'tests/test_{t}.py'), more, py=f'tests/test_{t}.py', check=True)
step('torques', py('tests/test_torque.py'), ['web/assets/service.json', 'web/assets/lab.json', 'blender/engine_van.py'], py='tests/test_torque.py', check=True)
step('boxes', py('tests/test_boxes.py'), [*{f for m in MODS for f in pulls(f'blender/{m}.py')}, 'data/engine/in_van.json', 'data/boxes.json', 'web/assets/numbers.json'], py='tests/test_boxes.py', cores=2, check=True)
step('hood', py('tests/test_hood.py'), ['blender/cache/body.pkl'], py='tests/test_hood.py', check=True)
step('holes', py('tests/test_holes.py'), ['blender/cache/body.pkl'], py='tests/test_holes.py', check=True)
step('fuse rules', py('tests/test_fuses.py'), ['data/fuses.json', 'web/assets/fuses.json', 'web/assets/parts.json', *PKL], py='tests/test_fuses.py', check=True)
step('net rules', ['node', 'tests/net.test.mjs'], ['web/js/net.js', 'web/assets/live.json', 'web/assets/fuses.json', 'tests/net.test.mjs'], check=True)
step('order of work', py('tests/test_order.py'), ['web/assets/service.json'], py='tests/test_order.py', check=True)
step('surface', ['node', 'tests/surface.test.js'], ['web/js/*.js', 'blender/surface.py', 'tests/surface.test.js', 'unreal/SiennaTwin/Content/Python/twin_look.py'], check=True, needs='DXC')
step('reach', py('tests/reach.py'), [f'{IMPORT}/van.glb', f'{IMPORT}/twin.json'], py='tests/reach.py', check=True, slow=True, cores=2)


# ---- has it changed? ----------------------------------------------------------------------------------------------------------
class Memory:
    def __init__(s):
        s.d = json.loads(STATE.read_text()) if STATE.exists() else {}
        s.d.setdefault('steps', {}), s.d.setdefault('files', {})
        s.lock = threading.Lock()

    def hash(s, f):
        t = f.stat()
        k, old = f'{t.st_mtime_ns} {t.st_size}', s.d['files'].get(str(f))
        if not old or old[0] != k:
            h = hashlib.sha1()
            with open(f, 'rb') as g:
                while b := g.read(1 << 20):
                    h.update(b)
            old = s.d['files'][str(f)] = [k, h.hexdigest()[:16]]
        return old[1]

    def reads(s, n):
        """{file: its content} of everything a step reads"""
        out = {}
        for g in NODES[n]['reads']:
            for f in ([Path(g)] if '*' not in g else sorted(Path().glob(g))):
                if f.is_file():
                    out[str(f)] = s.hash(f)
                elif f.is_dir():
                    out |= {str(q): s.hash(q) for q in sorted(f.rglob('*')) if q.is_file()}
        return out

    def why(s, n):
        """Why a step has to run, in words; None when it is up to date"""
        old = s.d['steps'].get(n)
        for g in NODES[n]['gives']:
            if not (list(Path().glob(g)) if '*' in g else Path(g).exists()):
                return f'{g} is not there'
        if not old:
            return 'never run here'
        new = s.reads(n)
        odd = [f for f in {**new, **old['reads']} if new.get(f) != old['reads'].get(f)]
        if old.get('cmd') and old['cmd'][1:] != NODES[n]['cmd'][1:]:
            return 'its command changed'
        return f"{odd[0]}{f' and {len(odd) - 1} more' if len(odd) > 1 else ''} changed" if odd else None

    def done(s, n, secs=None, seen=None):
        """Remember a step with the files as they were when it began: what was edited meanwhile did not go into it, so it has to run again"""
        with s.lock:
            old, now = s.d['steps'].get(n, {}), s.reads(n)
            own = lambda f: any(f == g or fnmatch(f, g) for g in NODES[n]['gives'])
            reads = now if seen is None else {**{f: h for f, h in seen.items() if not own(f)}, **{f: h for f, h in now.items() if own(f)}}
            s.d['steps'][n] = dict(reads=reads, cmd=NODES[n]['cmd'], secs=round(secs, 1) if secs is not None else old.get('secs'))
            tmp = STATE.with_suffix('.new')
            tmp.write_text(json.dumps(dict(steps=dict(s.d['steps']), files=dict(s.d['files']))))
            tmp.replace(STATE)
            return [f for f in {**reads, **now} if reads.get(f) != now.get(f)]


def before(n):
    """The steps that make something this one reads. By the patterns, not by the files that happen to lie there: in a fresh copy there are none yet"""
    meet = lambda a, b: a == b or fnmatch(a, b) or fnmatch(b, a)
    return {q for q in NODES if q != n and any(meet(g, r) for g in NODES[q]['gives'] for r in NODES[n]['reads'])}


def able(n):
    w = NODES[n]['needs']
    return w is None or (w in os.environ if w.isupper() else subprocess.run(['which', w], capture_output=True).returncode == 0)


# ---- run it --------------------------------------------------------------------------------------------------------------------
def run(names, every=False):
    M, up = Memory(), {n: before(n) for n in NODES}
    todo, seen = [], set()

    def add(n):
        if n not in seen:
            seen.add(n)
            for q in sorted(up[n]):
                add(q)
            todo.append(n)
    for n in names:
        add(n)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    if 'NODE_PATH' not in env:
        env['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
    state, busy, free, t0, lock = {}, {}, CORES, time.time(), threading.Condition()
    logs = CACHE / 'logs'
    logs.mkdir(parents=True, exist_ok=True)

    def work(n):
        nonlocal free
        t, seen = time.time(), M.reads(n)
        log = logs / f"{n.replace(' ', '_')}.txt"
        with open(log, 'w') as f:
            code = subprocess.run(NODES[n]['cmd'], stdout=f, stderr=subprocess.STDOUT, env=env).returncode
        with lock:
            busy.pop(n)
            free += NODES[n]['cores']
            if code:
                state[n] = 'failed'
                bad = [l for l in log.read_text(errors='replace').split('\n') if l.strip()]
                bad = [l for l in bad if re.match(r'FAIL|OFF|\w*Error', l)] or bad[-6:]
                print(f'FAIL {n}, {time.time() - t:.0f} s   ({log})\n' + '\n'.join('       ' + l[:220] for l in bad[:8]), flush=True)
            elif NODES[n]['check'] and not re.search(r'^(?:pass|ok|PASS)\b|\bchecked\b', log.read_text(errors='replace'), re.M):
                state[n] = 'left out'                                                        # a check that looked at nothing has not passed
                M.d['steps'].pop(n, None)
                print(f"left out {n}: it tested nothing ({next((l for l in log.read_text(errors='replace').split(chr(10)) if l.strip()), 'no words')[:120]})", flush=True)
            else:
                late = M.done(n, time.time() - t, seen)
                state[n] = 'ran'
                print(f'done {n}, {time.time() - t:.0f} s' + (f'   ({late[0]} changed while it ran: it will run again next time)' if late else ''), flush=True)
            lock.notify()
    with lock:
        while len(state) < len(todo):
            for n in todo:
                if n in state or n in busy or any(state.get(q) is None for q in up[n]):
                    continue
                if any(state[q] in ('failed', 'held') for q in up[n]):
                    state[n] = 'held'
                    print(f'held {n}: something before it failed', flush=True)
                elif not able(n):
                    state[n] = 'left out'
                    print(f"left out {n}: needs {NODES[n]['needs']}", flush=True)
                elif not (every and NODES[n]['check']) and not M.why(n):
                    state[n] = 'same'
                elif NODES[n]['cores'] <= free:
                    free -= NODES[n]['cores']
                    busy[n] = threading.Thread(target=work, args=(n,), daemon=True)
                    busy[n].start()
            if len(state) < len(todo):
                lock.wait(5)
    c = {k: [n for n in todo if state[n] == k] for k in ('ran', 'same', 'failed', 'held', 'left out')}
    print(f"{len(c['ran'])} ran, {len(c['same'])} were up to date, {len(c['failed'])} failed, {len(c['held'])} held back, {len(c['left out'])} left out, {time.time() - t0:.0f} s")
    return not c['failed'] and not c['held']


# ---- the other half of the loop: what is still a guess ---------------------------------------------------------------------------
SETTLES = {'Electrical': 'the wiring manual', 'Interior': 'photos of the cabin with a tape measure in the picture', 'Transmission': 'photos from a lift, or a gearbox on a bench', 'Suspension & steering': 'photos from a lift with a tape measure', 'Fuel & exhaust': 'photos from a lift',
           'Brakes': 'a wheel off and a caliper gauge', 'Body': 'the walkaround photos: 4 sides, 4 corners', 'Cooling': 'a photo of the engine bay', 'Engine': 'Toyota’s repair manual'}


def todo_list(show=14):
    A = Path('web/assets')
    P, S, N, C = (json.loads((A / f'{f}.json').read_text()) for f in ('parts', 'service', 'numbers', 'codes'))
    uses = {}
    for j in S['jobs']:
        if j['parts'][0] == '*':
            continue
        L = list(S['engine']['needs']) if j['parts'][0] == '@engine' else list(j['parts'])
        got = set()
        while L:
            k = L.pop()
            if k not in got:
                got.add(k)
                L += S['parts'][k]['needs']
        for k in got:
            uses[k] = uses.get(k, 0) + 1
    rows = []
    for p in P['parts']:
        if p['src'] == 'est':
            a, b, c = sorted(p['size'])
            rows.append((round((b * c) ** .5 * (1 + uses.get(p['id'], 0) / 4), 3), p))      # how large it looks, more when repairs touch it
    rows.sort(key=lambda r: -r[0])
    by = {}
    for v, p in rows:
        by.setdefault(p['system'], []).append((v, p))
    print(f"{len(rows)} of {len(P['parts'])} parts are estimated by eye.\n")
    print('What would settle the most, best first:')
    for g, L in sorted(by.items(), key=lambda x: -sum(v for v, _ in x[1])):
        print(f"  {sum(v for v, _ in L):6.1f}  {g}: {len(L)} parts, by {SETTLES.get(g, 'photos')}")
    print('\nThe largest single guesses:')
    for v, p in rows[:show]:
        print(f"  {v:6.2f}  {p['name']} ({p['id']})")
    bare = [c['code'] for c in C['codes'] if not c['wire']]
    print(f"\n{len(bare)} of {len(C['codes'])} fault codes have no wire yet: {', '.join(bare)}")
    no = [p['id'] for p in P['parts'] if p['id'] not in N['parts']]
    print(f"{len(no)} parts have no Toyota number: {', '.join(no)}")
    spec = json.loads((A / 'specs.json').read_text())['rows']
    print(f"{sum(r['ok'] for r in spec)} of {len(spec)} sizes checked against outside numbers match.")
    print('Known faults with their cure: data/to_fix.txt')


def main():
    what, names = (sys.argv[1:2] or ['status'])[0], [a for a in sys.argv[2:] if not a.startswith('--')]
    odd = [n for n in names if n not in NODES]
    if odd:
        sys.exit(f"No step {odd}. There are: {', '.join(NODES)}")
    if what == 'sizes':
        Path('web/js/sizes.js').write_text('// Written by graph.py, for the loading bar\nexport default ' + repr([[f, os.path.getsize(f'web/assets/{f}')] for f in SHOWN]) + ';\n')
    elif what == 'next':
        todo_list()
    elif what == 'adopt':
        M = Memory()
        for n in names or [n for n in NODES if not NODES[n]['check']]:
            M.done(n)
        print('taken as up to date')
    elif what in ('build', 'check'):
        slow = '--slow' in sys.argv
        L = names or [n for n, x in NODES.items() if not x['check'] or what == 'check' and (slow or not x['slow'])]
        if what == 'check' and not names and not slow:
            print('not asked for:', ', '.join(n for n, x in NODES.items() if x['slow']), '(add --slow)')
        sys.exit(not run(L, '--all' in sys.argv))
    else:
        M, up, dirty = Memory(), {n: before(n) for n in NODES}, set()
        for n in NODES:
            w = M.why(n)
            first = next((q for q in up[n] if q in dirty), None)
            if w or first:
                dirty.add(n)
                print(f"{'check' if NODES[n]['check'] else 'build'}  {n}: {w or 'after ' + first}")
        print(f'{len(NODES) - len(dirty)} of {len(NODES)} steps are up to date')


if __name__ == '__main__':
    main()

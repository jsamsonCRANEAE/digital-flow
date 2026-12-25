"""Checks of the paint shop in Unreal, run where there is no Unreal: python3 -B tests/test_visit.py [clock | level] [folder with paint.json]

clock: the rules of motion alone: every body, robot, lift and carrier through a whole beat, the ride from the weld shop to the end, walking on the map.
level: twin_paint.py builds the level in the stand-in for Unreal; twin_visit.py runs in its Play mode, with a person at the keys."""
import json, math, sys, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'unreal' / 'SiennaTwin'
sys.path[:0] = [str(ROOT / 'tests'), str(P / 'Content' / 'Python')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
import twin_line as T

ONLY = next((a for a in sys.argv[1:] if a in ('clock', 'level')), None)
WHERE = Path(next((a for a in sys.argv[1:] if '/' in a), P / 'Import'))
D = json.loads((WHERE / 'paint.json').read_text())
L = T.Line(D)
done = []


def check(name, ok, note=''):
    done.append(bool(ok))
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note != '' else ''))


names = [s['id'] for s in D['steps']]
names.insert(names.index('mask') + 1, 'staging')                                              # between masking and the second color the bodies pass the staging area again
if ONLY != 'level':
    n, B = len(L.bodies), L.beat
    far = lambda a, b: math.dist(a[:3], b[:3])
    check('a beat ends where the next one begins, for every body', max(far(L.body(k, B), L.body(k + 1, 0)) for k in range(n - 1)) < .1)
    check('it also ends in the coat with which the next one begins', all(L.coat(k, B - 1e-6) == L.coat(k + 1, 0) for k in range(n - 1)), f'{len({L.coat(k, 0) for k in range(n)})} coats on show at once')
    check('the ride and the bodies agree', max(far(L.body(k, t), L.ride(k * B + t)) for k in range(n) for t in (0., 11., 29., 47., 57.9)) < .5)
    jump = max(far(L.ride(s), L.ride(s + .1)) for s in np.arange(0, L.end, 2.3))
    check('nobody is thrown about on the way', jump < 12, f'at most {jump * 10:.0f} cm a second')
    turns = max(abs((L.ride(s + .1)[3] - L.ride(s)[3] + 180) % 360 - 180) for s in np.arange(0, L.end, 2.3))
    check('bodies turn slowly', turns < 3, f'{turns * 10:.1f} degrees a second')
    worst, reach = 0., 0.
    for r in L.robots:
        for t in np.arange(0, B, .5):
            a, b = L.limbs(r, t), L.limbs(r, (t + .1) % B)
            worst = max(worst, max(far(x[0], y[0]) for x, y in zip(a, b)))
            reach = max(reach, abs(far(a[1][0], a[2][0]) - D['arms']['upper']), abs(far(a[2][0], a[3][0]) - D['arms']['fore']))
    check('robot arms keep their length and never jump, not even from beat to beat', reach < 1e-6 and worst < 40, f'joints move at most {worst * 10:.0f} cm a second')
    lifts = max(abs(L.table(q, t)[0] - L.table(q, (t + .1) % B)[0]) for q in D['tables'] for t in np.arange(0, B, .1))
    check('lifts do not jump', lifts < 12, f'at most {lifts * 10:.0f} cm a second')
    on = 0
    for q in D['tables']:                                                                      # while a body is on a lift, the table stays under it
        for k in range(n):
            if 'track' in L.bodies[k]:
                for t in np.arange(0, B, 1.):
                    p = L.body(k, t)
                    if math.hypot(p[0] - q['at'][0], p[1] - q['at'][1]) < 30:
                        on = max(on, abs(p[2] - D['seat'] - L.table(q, t)[0]))
    check('a lift carries the body that stands on it', on < 16, f'{on:.1f} cm apart at most')
    seen = [k for k, _ in __import__('itertools').groupby(L.step(s) for s in np.arange(0, L.end, 10))]
    check('the ride passes the 20 steps in their order', seen == names, ' '.join(seen))
    bad = []
    for q in D['stations']:
        x, y, z = q['at']
        f = L.stand(x, y, z - 162, 30)
        if f is None or L.hit(x, y, f, [L.body(k, t) for k in range(n) for t in (0., 20., 40.)]):
            bad.append(q['step'])
    check('at every station one can stand, out of the way of the bodies', not bad and len(D['stations']) == 20, bad)
    reach = [p for p in D['people'] if not L.free(*p['at'], 200)]
    check('one can walk up to every person of the shop', not reach, f"{len(D['people'])} people")
    e = L.eye((0., 0., 0., 0., 0.))
    check("the driver sits left of the middle and looks the way the van goes", e == (11., -40., 106.), e)
    down = L.eye((0., 0., 0., 0., -30.))
    check('and dips with the nose of the van', down[0] > e[0] and abs(math.dist(down, (0, 0, 0)) - math.dist(e, (0, 0, 0))) < 1e-6, [round(v, 1) for v in down])

if ONLY != 'clock':
    import tempfile
    home = tempfile.mkdtemp() + '/'
    (Path(home) / 'Import').mkdir()
    for f in ('paint.json', 'paint.glb', 'paint_body.glb'):
        (Path(home) / 'Import' / f).symlink_to(WHERE / f)
    U.fresh(home)
    import twin_look, twin_paint, twin_visit, twin_import, twin_garage, twin_menu
    twin_import.HOME = home
    t0 = time.time()
    said = twin_paint.main()
    E = U.WORLD['levels'][U.WORLD['level']]
    check('the level is built', f"{len(D['shapes'])} of {len(D['shapes'])} shapes" in said and 'did not arrive' not in said, f'{said} {time.time() - t0:.0f} s')
    check('every connection of the materials holds', not twin_look.TROUBLE, '; '.join(twin_look.TROUBLE[:3]) or f"{len(D['materials'])} materials, {len(twin_look.BUILT)} parents")
    seen = sum(a * b for a, b in zip((.2126, .7152, .0722), twin_look.RIM)) * .3 ** 3 / (2 ** D['look']['ev'][0] * .18)
    check('the glow round what one looks at leaves its own color alone', seen < .15, f'{seen:.0%} of middle gray where a face is turned 45 degrees away, in the darkest place')
    n = len(E)
    again = twin_paint.main()
    E = U.WORLD['levels'][U.WORLD['level']]
    check('building it again adds nothing', len(E) == n and again == said, f'{n} actors')
    lab = {a._v['label']: a for a in E}
    clear = [k for k, s in D['shapes'].items() if any(D['materials'].get(m, {}).get('look') in twin_look.CLEAR or m == 'g_glass' for m in s['mats'])]
    nan = {k: U.A(f"/Game/Twin/Meshes/{s['file'][:-4]}/StaticMeshes/{k}")._v['nanite']['enabled'] for k, s in D['shapes'].items()}
    check('solid shapes use Nanite, clear ones do not', all(nan[k] != (k in clear) for k in nan), f'{len(clear)} clear')
    body = lab['Body 300']
    p, q = U.world(body)
    want = L.body(300, 0.)
    check('a body stands where the line says, facing the way it goes', math.dist(p, want[:3]) < 1e-6 and np.allclose(U.spin(q, np.array([-1., 0, 0])), [math.cos(math.radians(want[3])), math.sin(math.radians(want[3])), 0], atol=1e-3))

    # ---- the visit
    twin_visit.start()
    check('the visit begins in Play mode', U.WORLD.get('pie') and twin_visit.HANDLE is not None)
    import twin_play
    twin_play.start()
    check('the garage does not open while someone is in the paint shop', twin_play.HANDLE is None and 'Press Esc' in U.WORLD['said'][-1][1], U.WORLD['said'][-1][1])
    pie, clock = U.WORLD['pie'], lambda: list(U.WORLD['clock'].values())[0]

    def go(sec, keys=(), hit=(), mouse=(0., 0.), dt=1 / 30):
        for i in range(max(1, round(sec / dt))):
            pie['keys'], pie['hit'], pie['mouse'] = set(keys), set(hit) if i == 0 else set(), mouse
            clock()(dt)
            assert twin_visit.PLAY, U.WORLD['said'][-1:] + U.WORLD['log'][-1:]
    for _ in range(8):
        clock()(1 / 30)
    V = twin_visit.PLAY
    here = {a._v['label']: a for a in pie['actors']}
    go(.2)
    words = [a[0] for k, *a in U.picture() if k == 'text']
    check('the screen shows step, facts and help', len(words) > 25 and D['steps'][0]['name'] in words and 'H' in words, f'{len(words)} lines; first: {words[:3]}')
    t1 = time.time()
    go(2.)
    check('one picture costs little', (time.time() - t1) / 60 < .05, f'{(time.time() - t1) / 60 * 1000:.0f} ms here, with the stand-in for Unreal')
    wrong = []
    for i in range(20):
        U.picture()
        want = D['stations'][i]
        if V.station != i or math.dist((V.x, V.y), want['at'][:2]) > 1:
            wrong.append(want['step'])
        near = [k for k in range(len(L.bodies)) if math.dist(L.body(k, V.t)[:3], V.at) < 1200]
        for k in near:
            p = U.world(here[f'Body {k}'])[0]
            if math.dist(p, L.body(k, V.t)[:3]) > 3:
                wrong.append((want['step'], k, round(math.dist(p, L.body(k, V.t)[:3]))))
        go(.1, hit=['J'])
    check('J leads through all 20 stations, and the bodies there are where the clock says', not wrong and V.station == 0, wrong[:3])
    check('a body keeps its color when one looks at it', not any((a._v['static_mesh_component']._v.get('data') or {}).get(twin_look.PICK) for a in pie['actors'] if a._v['label'].startswith('Body ') and a._v.get('static_mesh_component')))
    x, y = V.x, V.y
    go(2., keys=['W'])
    check('W walks', 100 < math.dist((x, y), (V.x, V.y)) < 320, f'{math.dist((x, y), (V.x, V.y)):.0f} cm in 2 s')
    V.go(5)
    for a in range(0, 360, 45):                                                                # run in every direction for a while: never through a wall, never off the floor
        V.yaw = a
        go(3., keys=['W', 'LeftShift'])
        f = L.stand(V.x, V.y, V.z, 1.)
        if f is None:
            wrong.append((a, V.x, V.y, V.z))
    check('running about never leaves the floors', not wrong, wrong[:2])
    V.go(2)
    go(.3)
    said, tries = [], [r for r in D['rows'] if D['cards'].get(r[0], {}).get('facts') and r[0] in ('pump', 'vessel', 'exchanger', 'ultrafilter')]
    def aim(r):
        """Stand a few steps from a machine, look at its middle: is it what one sees first?"""
        x, y, z = r[1:4]
        for k in range(24):
            q, far = k * math.pi / 12, 170. if k % 2 else 240.
            f = L.stand(x + far * math.cos(q), y + far * math.sin(q), z, 40.)
            if f is None:
                continue
            V.x, V.y, V.z = x + far * math.cos(q), y + far * math.sin(q), f
            for up in (60., 100., 150.):
                go(1 / 30)
                V.yaw, V.pitch = math.degrees(math.atan2(y - V.at[1], x - V.at[0])), math.degrees(math.atan2(z + up - V.at[2], math.hypot(x - V.at[0], y - V.at[1])))
                go(1 / 15)
                if V.aimed and V.aimed[0] == D['cards'][r[0]]['name']:
                    return True
    r = next((r for r in sorted(tries, key=lambda r: math.dist(r[1:4], V.at))[:12] if aim(r)), None)
    check('one can walk up to a machine and look at it', r, r and r[0])
    words = [x[0] for k, *x in U.picture() if k == 'text']
    check('aiming at a machine says what it is, what it does and where that is known from', D['cards'][r[0]]['name'] in words  and V.picked and any('patent' in w or 'study' in w for w in words), f"{D['cards'][r[0]]['name']}: {V.pages} pages")
    seen = set()
    for _ in range(V.pages):
        seen |= {x[0] for k, *x in U.picture() if k == 'text'}
        go(.1, hit=['I'])
    check('I turns the pages and then puts the panel away', not V.show_card and all(f[0].split('.')[0].split()[0] in ' '.join(seen) for f in D['cards'][r[0]]['facts']))
    go(.1, hit=['I'])
    go(.1, hit=['X'])
    go(.1, hit=['X'])
    check('X makes the line faster', twin_visit.RATES[V.rate] == 60.)
    a, t = V.worn.copy(), V.t
    go(3.)
    check('bodies change their coats as they pass the guns and baths', any(V.worn[k] != a[k] for k in a) or len(a) > 8, f'{len(a)} places where a coat changes')
    own = [k for k in V.change if here[f'Body {k}']._v['static_mesh_component']._v.get('own')]
    fine = all({D['skins'][L.coat(k, V.t)][twin_paint.ZONES.index(z)] for z in ('skin',)} <= {m._path.split('MI_')[-1] for m in here[f'Body {k}']._v['static_mesh_component']._v['own'].values()} for k in own)
    check('and wear the right material', fine and own, f'{len(own)} checked')
    V.go(3)
    go(.1, hit=['T'])
    check('T puts the person into the seat of the nearest body', V.riding and math.dist(V.at, L.ride(V.s)[:3]) < 120, L.step(V.s))
    steps, lost, move = [], [], V.move
    V.move = lambda eye: move(eye) if len(steps) % 25 == 0 else None                           # nine hours of ride: the shop around it is redrawn at every 25th picture only, or this check would take minutes
    while V.riding and len(steps) < 40000:
        go(.05, dt=.05)
        if V.riding:
            steps.append(L.step(V.s))
            if math.dist(V.at, L.eye(L.ride(V.s))) > 1e-6:
                lost.append(V.s)
    seen = [k for k, _ in __import__('itertools').groupby(steps)]
    check('the ride goes on to the end of the line, and there the person gets out', not lost and seen == names[names.index('ed'):] and not V.riding and L.stand(V.x, V.y, V.z, 1.) is not None, ' '.join(seen))
    V.move = move
    go(.1, hit=['P'])
    t = V.t
    go(1.)
    check('P stops the line', V.t == t)
    V.board(L.marks[[m['name'] for m in L.marks].index('ed')]['start'] + 150)
    go(.1)
    check('under the surface of a bath one sees no farther than the paint', V.under_water() == 'ed' and any(k == 'rect' and a[3] == pie.get('size', (1920, 1080))[0] for k, *a in U.picture()))
    U.end()
    clock()(.03)
    check('Esc ends it and leaves nothing running', twin_visit.HANDLE is None and not U.WORLD['clock'])
    twin_menu.build()
    check('the menu offers the visit', sum('twin_visit' in m._v.get('code', '') for m in U.WORLD['menu']) == 2)
print(f'{sum(done)} of {len(done)} passed')
sys.exit(sum(done) != len(done))

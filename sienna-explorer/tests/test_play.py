"""Checks of hands-on repair, run here where there is no Unreal: python3 -B tests/test_play.py [shop | walk]

shop: every job of the mechanic simulator is played through by the rules alone, and everything has to end where it began.
walk: the scripts run in the stand-in for Unreal's Play mode, with a person at the keys and the mouse and rays that meet the real triangles."""
import json, math, random, struct, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'unreal' / 'SiennaTwin'
sys.path[:0] = [str(ROOT / 'tests'), str(P / 'Content' / 'Python')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
import twin_shop as S

done, ONLY = [], next((a for a in sys.argv[1:] if a in ('shop', 'walk')), None)
T = json.loads((P / 'Import' / 'twin.json').read_text())


def check(name, ok, note=''):
    done.append(bool(ok))
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note else ''))


class Quiet:
    """Somebody who stands in front of the van and says nothing"""
    toast = sound = lambda self, *a: None
    aim = lambda self, L: L[-1]
    eye = lambda self: ((-250., 0., 160.), (0., 1., 0.), (0., 0., 1.))


SPEED = dict(hood=1.3, hatch=1.1, doors=1.4, slides=1.1, lift=.32, apart=.45)


def run(s, until, limit=20000):
    """The clock goes on until something is true; returns how many pictures that took"""
    for n in range(limit):
        if until():
            return n
        for k, v in SPEED.items():
            d = s.goal[k] - s.now[k]
            s.now[k] = s.goal[k] if abs(d) <= v / 20 else s.now[k] + math.copysign(v / 20, d)
        s.step(.05, True)
        for f in list(s.touched)[:3]:
            m = s.motion(f)
            assert abs(sum(x * x for x in m[0]) - 1) < 1e-6 and all(map(math.isfinite, m[1])), f
        s.touched.clear(), s.bolts.clear()
    raise RuntimeError(f'nothing happens any more: {s.busy}, {s.goal}, {s.now}')


def fresh():
    now = dict.fromkeys(SPEED, 0.)
    return S.Shop(T, now, dict(now), Quiet())


if ONLY != 'walk':
    s = fresh()
    order = sorted(s.P, key=lambda k: s.P[k]['order'])
    lost, total = [], {}
    for j in s.jobs:
        s = fresh()
        s.job, off, back, low = dict(j), 0, 0, 0
        try:
            while (n := s.do_next()):
                off, back = off + (n[0] == 'off'), back + (n[0] == 'back')
                run(s, lambda: not s.task)
                if n[0] == 'off' and n[1] != '@engine':
                    run(s, lambda: s.off[n[1]]['t'] == 1)
                    o = s.off[n[1]]
                    b = s.hull(n[1])
                    low = min(low, b[2] + o['spot'][2])
                assert off + back < 900
        except (RuntimeError, AssertionError) as e:
            lost.append(f"{j['id']}: {e}")
            continue
        total[j['id']] = off
        if s.off or s.taken or s.pull or any(f['u'] for L in s.fx.values() for f in L) or s.at != s.home or off != back + 0 * (j['id'] == 'engine') or low < -1e-6 or s.host != {k: v.get('rides') for k, v in s.S.items()}:
            lost.append(f"{j['id']}: off {off}, back {back}, still off {list(s.off)[:4]}, tools away {[k for k in s.at if s.at[k] != s.home[k]]}, lowest {low:.2f}")
    check(f'all {len(s.jobs)} jobs: taken apart and put together, nothing missing, every bolt tight, every tool back on the wall, nothing through the floor', not lost, '; '.join(lost)[:600] or f'parts taken off: {total}')

    # brake pads: the caliper hangs from a wire with its hose on, rides up with the hoist, and is found hanging again next time
    s = fresh()
    s.job = dict(next(j for j in s.jobs if j['id'] == 'brakes'))
    said = []
    s.io.toast = said.append
    while not s.is_off('pads_fr') or not s.is_off('pads_fl'):
        s.do_next()
        run(s, lambda: not s.task)
    run(s, lambda: all(o['t'] == 1 for o in s.off.values()))
    c, hose = 'caliper_fr', s.fx['caliper_fr'][-1]
    z0 = s.run_to(c)[2]
    s.now['lift'] += .2
    up = s.run_to(c)[2] - z0
    s.now['lift'] -= .2
    kept, t2 = s.leave(), fresh()
    t2.now.update(s.now)
    t2.restore(kept)
    same = max(abs(a - b) for a, b in zip(t2.run_to(c), s.run_to(c)))
    check('brake pads: the caliper hangs from a wire, its hose stays closed, no brake fluid is caught; it rides with the hoist and is found hanging next time',
          hose['u'] == 0 and s.off[c].get('hung') and 'brake' not in s.drained and not any('brake fluid' in x for x in said) and abs(up - .2 * s.up) < 1e-6 and same < 1e-6 and c + '~' in kept, f"hose {hose['u']}, up {up:.1f} of {.2 * s.up:.1f} cm, {kept}")
    s = fresh()
    s.job = dict(next(j for j in s.jobs if j['id'] == 'alt'))
    n = len(s.job_left(dict(next(j for j in s.jobs if j['id'] == 'belt'))))
    check('the battery comes off first, and the timing belt needs neither axle nor brakes', s.job_left(s.job)[0] == 'battery_cables' and n == 20, f'{n} parts for the belt job')

    s = fresh()
    s.now.update(hood=1., doors=1., slides=1., hatch=1., lift=1.)
    s.goal.update(s.now)
    k = 'alternator'
    check('a part behind others is refused, by name', s.name(s.P[k]['after'][0]) in (s.press(k) or ''), s.why_not(k))
    for q in s.chain([k])[:-1]:
        s.start(s.take_off(q))
        run(s, lambda: not s.task and s.off[q]['t'] == 1)
    s.held = 'hammer'
    check('the wrong tool is refused, and the right one named', 'hammer does not fit' in (s.press(k) or '') and '14 mm' in s.why_not(k), s.why_not(k))
    s.held = None
    n = len(s.fx[k])
    assert s.press(k) is None and s.kind == 'hold'
    for _ in range(12):
        s.step(.05, True)
    part = [f['u'] for f in s.fx[k]]
    for _ in range(40):
        s.step(.05, False)
    check('let go of the button and the work stops: the bolt stays where it is, the tool goes home', part == [f['u'] for f in s.fx[k]] and 0 < sum(part) < n and not s.task and s.at == s.home, f'turned so far {sum(part):.2f} of {n}')
    s.press(k)
    run(s, lambda: not s.task and s.off.get(k, {}).get('t') == 1)
    w = s.chain([k])
    first = s.P[k]['after'][0]
    check('what needed the part out of the way has to wait: the belt cannot go back before the alternator', s.name(k) in (s.want_back(first) or ''), s.want_back(first))
    s.now['lift'] = s.goal['lift'] = 0.
    s.reset()
    c = next(q for q in order if s.P[q]['group'] in S.HIGH and not s.blockers(q))
    d = next(q for q in order if 'doors' in s.S[q].get('open', []) and not s.blockers(q))
    s.now['doors'] = 0.
    check('wheels need the hoist, the cabin needs an open door', 'Raise the van' in s.why_not(c) and 'Open the front doors' in s.why_not(d), f'{s.name(c)}: {s.why_not(c)} {s.name(d)}: {s.why_not(d)}')

    s = fresh()
    s.goal.update(hood=1., lift=0.)
    s.now.update(s.goal)
    want = [q for q in order if not s.S[q].get('own')][:25]
    ids = s.chain(want)
    for q in ids:
        for f in s.fx[q]:
            f['u'] = 1.
        s.pull_out(q)
        s.off[q]['t'] = 1.
    keep = s.leave()
    r = fresh()
    r.restore(keep)
    check('the garage as it was left: the same parts lie in the same places', r.leave() == keep and all(max(map(abs, S.sub(r.motion(q)[1], s.motion(q)[1]))) < 1e-9 for q in keep), f'{len(keep)} parts')
    boxes = [(q, [a + b for a, b in zip(s.hull(q), (*s.off[q]['spot'], *s.off[q]['spot']))]) for q in keep]
    clash = [(a, b) for i, (a, x) in enumerate(boxes) for b, y in boxes[i + 1:] if all(x[c] < y[c + 3] - .01 and y[c] < x[c + 3] - .01 for c in range(3))]
    check('no part lies inside another one', not clash, str(clash[:4]) if clash else f'{len(boxes)} parts laid out')
    random.seed(4)
    q, p = S.unit((1., 2., -.5)), (3., -4., 9.)
    a, b = (S.about(q, .7), (1., 2., 3.)), (S.about((0., 0., 1.), -1.2), (-4., 0., 2.))
    check('motions: one after the other, and undone again', max(map(abs, S.sub(S.run(S.after(a, b), p), S.run(a, S.run(b, p))))) < 1e-9 and max(map(abs, S.sub(S.run(S.undo(a), S.run(a, p)), p))) < 1e-9)
    ups = [S.sub(S.rot(S.upright(d), (0., 0., 1.)), d) for d in (S.unit([random.uniform(-1, 1) for _ in 'xyz']) for _ in range(500))]
    check('a bolt head stands along its bolt, whichever way that points', max(abs(x) for v in ups for x in v) < 1e-9)
    n = sum(len(v) for v in T['shop']['real'].values())
    labels = {}
    for row in T['levels']['Van']:
        for i, at in enumerate(row['at']):
            labels[T['parts'][row['part']]['id'] + (f'.{i + 1}' if len(row['at']) > 1 else '')] = T['parts'][row['part']], at
    far = 0
    for k, L in T['shop']['real'].items():
        for i, lab in L.items():
            f, (p, at) = s.fx[k][int(i)], labels[lab]
            mid = S.add(at[:3], S.rot(at[3:], S.mix(p['box'][:3], p['box'][3:], .5)))
            e = min(S.size(S.add(v, f['d'], -S.dot(v, f['d']))) for v in (S.sub(mid, f['at']), S.sub(at[:3], f['at'])))
            far = max(far, e)
    check('where the engine has its own bolt, that bolt turns, and it stands on the line of the tool', n > 300 and far < 1.2, f'{n} bolts, at most {far * 10:.1f} mm beside it')

if ONLY != 'shop':
    HOME = Path(tempfile.mkdtemp())
    (HOME / 'Import').symlink_to(P / 'Import')
    U.fresh(str(HOME) + '/')
    import twin_import, twin_garage, twin_play, twin_screen, twin_moves
    twin_import.main()
    twin_garage.main()
    before = {a._v['label']: U.world(a) for a in U.WORLD['levels'][U.WORLD['level']]}
    G = lambda: U.WORLD['pie']

    def tick(n=1, keys='', hit='', mouse=(0., 0.), look=False):
        """n pictures with these keys down; hit: pressed in the first of them"""
        for i in range(n):
            g = G()
            if g:
                g['keys'], g['hit'], g['mouse'] = {*keys.split(), *hit.split()} if i == 0 else set(keys.split()), set(hit.split()) if i == 0 else set(), mouse
            for f in list(U.WORLD.get('clock', {}).values()):
                f(1 / 30)
            if look and G():
                U.picture()

    def hoses(side):
        """The points of a brake hose in Unreal's axes and cm, for its first and its last step; the same point has the same number in both"""
        b = (P / 'Import' / 'tools.glb').read_bytes()
        n = struct.unpack('<I', b[12:16])[0]
        g, data, out = json.loads(b[20:20 + n]), b[28 + n:], []
        for i in (0, T['shop']['bends']):
            a = g['accessors'][next(m for m in g['meshes'] if m['name'] == f'hose_{side}_{i}')['primitives'][0]['attributes']['POSITION']]
            out.append(np.frombuffer(data, '<f4', a['count'] * 3, g['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1, 3)[:, [0, 2, 1]] * 100.)
        return out
    twin_play.start()
    tick(6)
    me = lambda: twin_play.PLAY
    check('Play starts, waits for the game and takes over: own eyes, no flying ball, words on the screen', me() and G()['eye']._v['label'] == 'Twin eye' and G()['ball']._v['hidden'] and G()['hud'] is not None and not [x for x in U.WORLD['log'] if 'stopped' in x[1]],
          ' '.join(x[1] for x in U.WORLD['log'] if x[0] == 'log_warning')[:300])
    if not me():
        print(f'{sum(done)} of {len(done)} passed'), sys.exit(1)
    m, shop, here = me().man, me().shop, me().here
    # walking
    x = m.x
    m.x, m.y, m.yaw = -330., 0., 0.
    tick(30, 'W')
    check('one second of W is 1.75 m', abs(m.x + 330 - 175) < 1, f'{m.x + 330:.1f} cm')
    tick(200, 'W')
    check('the van stops a person who walks into it', m.x < -98 - 27, f'x = {m.x:.0f} cm, the bumper is at {shop.P["bumper_f"]["box"][0] + shop.org["bumper_f"][0]:.0f}' if 'bumper_f' in shop.P else f'{m.x:.0f}')
    w, hit = T['shop']['walk'], []
    random.seed(1)
    for _ in range(4000):
        m.step(1 / 30, random.choice((0, 1, 1)), random.choice((-1, 0, 1)), True, False, 0.)
        if random.random() < .1:
            m.yaw = random.uniform(-180, 180)
        hit += [1 for b in (*w['solid'], w['van']) if b[0] < m.x < b[1] and b[2] < m.y < b[3]]
        hit += [1 for r in [w['room']] if not (r[0] <= m.x <= r[1] and r[2] <= m.y <= r[3])]
    check('4,000 random steps: never through a wall, a bench, a table, a post or the van', not hit, f'{len(hit)} times inside')
    # the hoist
    m.x, m.y, m.sit = 145., 230., None
    tick(150, 'R')
    lift = me().rig.now['lift']
    check('R raises the van', lift > .99, f'{175 * lift:.0f} cm')
    m.x, m.y = 60., 0.
    tick(40)
    check('under the raised van one stands with the head below the floor pan', m.eye < 175 + 15, f'eye at {m.eye:.0f} cm')
    tick(60, 'F')
    check('nobody lowers the van onto a person', me().rig.now['lift'] > lift - .02 and 'under the van' in me().text, me().text)
    m.x, m.y = 145., 230.
    tick(200, 'F')
    check('with nobody under it, F lowers it to the floor', me().rig.now['lift'] == 0)

    def face(k, frm, at=None):
        """Stand there and look at a part"""
        m.x, m.y, m.sit = frm[0], frm[1], (False, frm[2])
        m.eye = frm[2]
        m.face(at or shop.run_to(k))
        tick(1, hit='Tab')

    # the hood
    face('hood', (-200, 30, 162))
    tick(1, hit='E')
    tick(60)
    check('look at the hood, press E: it opens, and the light under it goes on', me().target == 'hood' and me().rig.now['hood'] == 1 and here['Light hood_light']._v['part']['RectLightComponent']._v['visible'] is True, f'aimed at {me().target}')
    beam = here['Twin headlamp']._v['part']['SpotLightComponent']
    dark = beam._v['visible']
    tick(1, hit='L')
    p, q = U.world(here['Twin headlamp'])
    check('L switches the headlamp on, and it shines where the person looks', dark is False and beam._v['visible'] is True and np.dot(S.rot(q, (1., 0., 0.)), m.ahead()) > .99999)
    tick(1, hit='L')
    # one part by hand, with the mouse
    k = 'engine_cover'
    face(k, (-130, 0, 172))
    s_ = me().status()
    check('aim at the engine cover: the screen says what holds it and with what', me().target == k and s_[3] and '10 mm' in s_[2], str(s_))
    U.picture()
    words = [d[1] for d in G()['drawn'] if d[0] == 'text']
    rings = sum(d[0] == 'line' for d in G()['drawn'])
    check('and shows where the bolts are', any('10 mm' in x for x in words) and rings >= 12 * len(shop.left(k)), f'{rings} strokes')
    heads = [here[f'Bolt {k}.{i}'] for i in range(len(shop.fx[k]))]
    z0 = U.world(heads[0])[0][2]
    tick(1, 'LeftMouseButton', 'LeftMouseButton')
    seen, high = set(), 0
    for _ in range(260):
        tick(1, 'LeftMouseButton', look=True)
        if shop.last:
            seen.add(shop.last)
            a = here['Tool ' + shop.last]
            high = max(high, float(np.abs(U.world(a)[0] - before['Tool ' + shop.last][0]).max()))
    check('hold the button: the ratchet comes off the wall, the nuts come off one by one, the cover comes away', shop.is_off(k) and shop.off[k]['t'] == 1 and seen == {'ratchet'} and high > 100 and all(h._v['static_mesh_component']._v['visible'] is False for h in heads), f'tools: {seen}, sounds: {sorted(set(G()["sounds"]))}')
    unit_ = me().rig.unit[k]['actor']
    p, q = U.world(unit_)
    want = S.run(shop.motion(k), me().rig.unit[k]['zero'][:3])
    check('it lies on a table', float(np.abs(p - want).max()) < 1e-6 and 80 < shop.off[k]['spot'][2] < 130, f"at {[round(v) for v in shop.off[k]['spot']]}")
    # pick it up
    m.fov = 75
    at = shop.run_to(k)
    face(k, (at[0] - 90, at[1], 150))
    tick(1, hit='E')
    a = shop.motion(k)
    tick(10, mouse=(3., 1.))
    b = shop.motion(k)
    mid = np.array(shop.run_to(k)) - [m.x, m.y, m.eye]
    check('E picks it up, the mouse turns it in the hand', shop.hand and max(abs(x - y) for x, y in zip(a[0], b[0])) > .1 and 30 < np.linalg.norm(mid) < 160 and np.dot(mid / np.linalg.norm(mid), m.ahead()) > .999, f'{np.linalg.norm(mid):.0f} cm before the eyes')
    tick(1, hit='E')
    tick(2)
    check('E puts it down where it lay', not shop.hand and float(np.abs(U.world(unit_)[0] - p).max()) < 1e-6)
    # raise the van: what lies on the table stays
    m.x, m.y, m.sit = 145., 230., None
    tick(90, 'R')
    check('the van goes up, the part on the table stays', me().rig.now['lift'] > .4 and float(np.abs(U.world(unit_)[0] - p).max()) < 1e-6)
    tick(200, 'F')
    # a job, step by step
    while not (shop.job and shop.job['id'] == 'plugs' or shop.job and 'plug' in shop.job['name'].lower()):
        tick(1, hit='J')
        assert shop.job, [j['name'] for j in shop.jobs]
    tick(10, look=True)
    check('J chooses a job, the screen lists what is next', len(me().list) > 3 and any(shop.job['name'] == d[1] for d in U.picture() if d[0] == 'text'), f"{shop.job['name']}: {[b for _, b, _ in me().list][:4]}")
    n = shop.next()[1]
    while n in ('intake_hose', 'throttle_cables') or not shop.fx[n]:                                                          # until something sits behind other parts
        tick(1, hit='N')
        tick(400)
        n = shop.next()[1]
    c = shop.bolt(shop.fx[n][0])[0]
    face(n, (-115, -60, 160), c)
    tick(10)
    d_ = m.ahead()
    way = [S.size(S.sub(c, (m.x, m.y, m.eye)))]
    check('what hides behind other parts is reached by feel, when it is next in the job', me().target == n, f'{shop.name(n)}, {way[0]:.0f} cm away; aimed at {me().target}')
    steps = 0
    tick(1)
    for _ in range(30000):
        if not shop.task:
            if not shop.next():
                break
            steps += 1
            tick(1, hit='N')
        tick(1)
    tick(60)
    drift = max(float(np.abs(U.world(a)[0] - before[n][0]).max()) for n, a in here.items() if n in before and not n.startswith(('Twin eye', 'Twin headlamp', 'Move', 'Tool socket')) and 'hood' not in n)
    check('N does one step after the other, and in the end every piece, bolt and tool is where it was', not shop.off and steps > 10 and drift < 1e-5, f'{steps} steps, largest difference {drift * 10:.6f} mm')
    # the screen
    g, bad = G(), []
    for size in ((1280, 720), (1920, 1080), (3840, 2160)):
        g['size'] = size
        twin_screen.Pen.seen.clear()
        me().show_card, me().help = True, True
        face('radiator', (-160, 20, 165))
        for d in U.picture():
            if d[0] == 'text':
                x, y, wide = d[3], d[4], len(d[1]) * 5.2 * d[6]
                if not (-1 <= x and x + wide <= size[0] + 1 and 0 <= y <= size[1]):
                    bad.append((size, d[1][:30], round(x), round(y)))
    check('every word stays on the screen, from 720p to 4K', not bad and not twin_screen.Pen.trouble, str(bad[:4]) + twin_screen.Pen.trouble)
    g['size'] = (1920, 1080)
    # without a job: a spark plug, deep in its well
    while shop.job:
        tick(1, hit='J')
    k2 = 'plug_2'
    shop.restore([q for q in shop.chain([k2]) if q != k2])
    c = shop.run_to(k2)
    face(k2, (-120, c[1], 160), c)
    tick(3)
    check('a spark plug in its well can be worked on by feel, also without a job', me().target == k2 and me().status()[3], f'aimed at {me().target}: {me().status()}')
    for q in list(shop.off):
        shop.off.pop(q), shop.taken.remove(q)
        for f in shop.fx[q]:
            f['u'] = 0.
        shop.touch(q)
    # a fault code: V opens it, the wheel goes through them, its wire runs through the van and rides with the hoist
    face('hood', (-200, 30, 162))
    tick(1, hit='V')
    L, lost, bad = shop.codes['list'], [], []
    seen_ = []
    for i in range(len(L)):
        c_ = shop.code
        seen_.append(c_['code'])
        wires, parts = shop.signs()
        ecu = [shop.org['ecu'][a] + v for a, v in enumerate(shop.P['ecu']['box'][:3])], [shop.org['ecu'][a] + v for a, v in enumerate(shop.P['ecu']['box'][3:])]
        if not wires or any(min(max(lo - x, x - hi, 0) for lo, hi, x in zip(*ecu, w_[-1])) > 0 or max(max(lo - x, x - hi, 0) for lo, hi, x in zip(*ecu, w_[-1])) > 8 for w_ in wires):
            lost.append(c_['code'])
        for size in ((1280, 720), (1920, 1080)) if len(c_['says']) > 120 or len(c_['check']) > 5 or i < 2 else ((1920, 1080),):
            G()['size'] = size
            twin_screen.Pen.seen.clear()
            D = U.picture()
            words = ' '.join(d[1] for d in D if d[0] == 'text')
            if c_['code'] not in words or not any(d[0] == 'line' for d in D) and not parts:
                bad.append(c_['code'])
            bad += [(c_['code'], size, d[1][:30]) for d in D if d[0] == 'text' and not (-1 <= d[3] and d[3] + len(d[1]) * 5.2 * d[6] <= size[0] + 1 and 0 <= d[4] <= size[1])]
        tick(1, hit='MouseScrollUp')
    G()['size'] = (1920, 1080)
    check('V shows a fault code, the wheel goes through all of them and comes round', sorted(set(seen_)) == sorted(x['code'] for x in L) and shop.code is L[0] and shop.held is None, f'{len(set(seen_))} codes')
    check('each has its wires, and each wire ends at the engine computer', not lost, ' '.join(lost))
    check('and says what it means, on the screen and nowhere beside it', not bad and not twin_screen.Pen.trouble, str(bad[:4]) + twin_screen.Pen.trouble)
    low = shop.signs()[0][0][0][2]
    m.x, m.y, m.sit = 145., 230., None
    tick(30, 'R')
    check('the wires go up with the van', abs(shop.signs()[0][0][0][2] - low - shop.up * me().rig.now['lift']) < 1e-6 and me().rig.now['lift'] > .1)
    tick(200, 'F')
    tick(1, hit='V')
    check('V again closes it, and the wheel chooses tools', shop.code is None and (tick(1, hit='MouseScrollUp') or shop.held is not None) and (tick(1, hit='Q') or shop.held is None))
    # a brake hose goes with its caliper to the wire and back
    k3, H = 'caliper_fr', [here[f'Hose r.{i}'] for i in range(T['shop']['bends'] + 1)]
    on = lambda: [i for i, a in enumerate(H) if a._v['static_mesh_component']._v.get('visible', True) is not False]
    first = on()
    for q in ('pads_fr',):
        shop.restore([x for x in shop.chain([k3]) if x != k3])
    shop.job = None
    way_ = []
    shop.pull_out(k3, quiet=True, **shop.wire(k3))
    for _ in range(90):
        tick(1)
        way_.append(tuple(on()))
    check('the brake hose follows the caliper to its wire, one step after the other', first == [0] and all(len(x) == 1 for x in way_) and way_[-1] == (len(H) - 1,) and list(way_) == sorted(way_) and len(set(way_)) > 12, f'{len(set(way_))} steps')
    (p0, p1), D = hoses('r'), np.array(shop.S[k3]['hang'])
    body, tip = p0[:, 0] > p0[:, 0].max() - .8, p0[:, 2] < p0[:, 2].min() + .8
    check('its lower end has gone exactly as far as the caliper, its upper end has stayed', np.abs(p1[body] - p0[body]).max() < .6 and np.abs(p1[tip] - p0[tip] - D).max() < .6, f'the caliper hangs {np.linalg.norm(D):.1f} cm away; ends off by {np.abs(p1[body] - p0[body]).max():.2f} and {np.abs(p1[tip] - p0[tip] - D).max():.2f} cm')
    for q in list(shop.off):
        shop.off.pop(q), shop.taken.remove(q) if q in shop.taken else None
        for f in shop.fx[q]:
            f['u'] = 0.
            shop.bolts.add((q, f['i']))
        shop.touch(q)
    tick(2)
    check('and is back when the caliper is', on() == [0])
    # stop, and come back
    face(k, (-130, 0, 172))
    for f in range(200):
        tick(1, 'LeftMouseButton', 'LeftMouseButton' if f == 0 else '')
    kept = shop.leave()
    U.end()
    tick(3)
    check('Esc: Play ends, the clock stops, the van in the editor is whole', me() is None and not U.WORLD['clock'] and all(float(np.abs(U.world(a)[0] - before[a._v['label']][0]).max()) < 1e-9 for a in U.WORLD['levels'][U.WORLD['level']]))
    twin_play.start()
    tick(8)
    check('next time the parts lie where they were left', kept == [k] == me().shop.leave() and me().rig.now['hood'] == 1, str(me().shop.leave()))
    U.WORLD['said'] = []
    twin_moves.go('hood')
    check('the menu says so when somebody uses it while walking', len(U.WORLD['said']) == 1 and 'Esc' in U.WORLD['said'][0][1])
    U.end()
    tick(3)
    twin_play.start(fresh=True)
    tick(8)
    check('or everything starts whole again', me().shop.leave() == [])
    me().step = None
    tick(1)
    check('should something fail, it says so and lets go of the clock', me() is None and not U.WORLD['clock'] and any('stopped' in x[1] for x in U.WORLD['said']))

print(f'{sum(done)} of {len(done)} passed')
sys.exit(not all(done))

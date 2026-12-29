"""Checks of the transfer package for Unreal, run here where there is no Unreal: python3 -B tests/test_unreal.py [import | moves]

1. The files are read again on their own and compared with the van and the bench as the browser places them.
2. The editor scripts are run against a stand-in that knows only Epic's documented names, once with a good import and several times with a bad one that must be noticed."""
import json, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'unreal' / 'SiennaTwin'
sys.path[:0] = [str(ROOT / 'tests'), str(P / 'Content' / 'Python')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
HOME = Path(tempfile.mkdtemp())                                                            # the project as Unreal sees it, with a Saved folder of its own
(HOME / 'Import').symlink_to(P / 'Import')
U.fresh(str(HOME) + '/')
import twin_import, twin_measure, twin_math

done = []


def check(name, ok, note=''):
    done.append(bool(ok))
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note else ''))


def points(path, but=(), only=()):
    """{shape: (its points, its node)}; but, only: (part, material) to leave out, or to take alone"""
    j, blob = U.glb(path)
    out = {}
    for n in j['nodes']:
        L = []
        for p in j['meshes'][n['mesh']]['primitives']:
            what = n['name'], j['materials'][p['material']]['name']
            if what in but or only and what not in only:
                continue
            a = j['accessors'][p['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            L.append(np.frombuffer(blob, 'f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).astype('f8'))
        if L:
            out[n['name']] = (np.concatenate(L), n)
    return out


def solids(path):
    """{shape: (edges without a partner that runs the other way, volume in cm3, positive when the faces look outward)}, counted from the triangles in the file"""
    j, blob = U.glb(path)
    out = {}
    for n in j['nodes']:
        V, F, o = [], [], 0
        for p in j['meshes'][n['mesh']]['primitives']:
            for k, i in (('v', p['attributes']['POSITION']), ('f', p['indices'])):
                a = j['accessors'][i]
                b, t = j['bufferViews'][a['bufferView']], {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']]
                x = np.frombuffer(blob, t, a['count'] * (3 if k == 'v' else 1), b.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
                V.append(x.astype('f8')) if k == 'v' else F.append(x.astype('i8') + o)
            o += len(V[-1])
        out[n['name']] = whole(np.concatenate(V), np.concatenate(F))
    return out


def whole(v, f):
    _, at = np.unique(np.round(v * 1e6).astype('i8'), axis=0, return_inverse=True)           # corners less than a thousandth of a millimetre apart are one
    g = at.ravel()[f]
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
    e, n = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), int(g.max()) + 1
    _, i = np.unique(e.min(1) * n + e.max(1), return_inverse=True)
    left = np.bincount(i.ravel(), np.where(e[:, 0] < e[:, 1], 1, -1))
    return int(np.abs(left).sum()), float(np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6 * 1e6)


def rot(q, v):
    q = np.array(q, 'f8') / np.linalg.norm(q)
    x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return v @ R.T


van = lambda g: np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1)              # glTF back to the van's frame, metres
to_ue = lambda v: v * [100, -100, 100]                                 # the van's frame to Unreal


def placed():
    """Every vertex of every copy: once from the browser's data, once from the package"""
    t, W = json.loads((P / 'Import' / 'twin.json').read_text()), ROOT / 'web' / 'assets'
    F = {f: points(P / 'Import' / f) for f in t['files']}
    whole_van, hose = ROOT / 'blender' / 'cache' / 'van.raw.glb', ('brake_lines', 'rubber')
    raw, parts = points(whole_van, but=[hose]), {p['id']: p for p in t['parts'] if p['set'] == 'van'}
    listed = json.loads((W / 'parts.json').read_text())['parts']
    worst, n = 0, 0
    ue = lambda p, at: rot(at[3:], F[p['file']][p['mesh']][0][:, [0, 2, 1]] * 100) + at[:3]
    for i, (g, node) in raw.items():
        a, b = to_ue(van(g + node.get('translation', [0, 0, 0]))), ue(parts[i], parts[i]['at'][0])
        worst, n = max(worst, np.abs(a - b).max() * 10), n + 1
    check('van: every vertex stands where the browser has it', n == len(parts) == len(listed) and worst < .005, f'{n} parts, largest difference {worst:.5f} mm')
    a, node = points(whole_van, only=[hose])['brake_lines']                               # the two hoses come by themselves, because they bend
    T_ = points(P / 'Import' / 'tools.glb')
    b, row = np.concatenate([T_[f'hose_{s}_0'][0] for s in 'rl']), lambda x: x[np.lexsort(np.round(x, 6).T)]
    a, b = to_ue(van(a + node['translation'])), b[:, [0, 2, 1]] * 100 + parts['brake_lines']['at'][0][:3]
    check('and the two front brake hoses start exactly where the van has them', len(a) == len(b) and np.abs(row(a) - row(b)).max() < .0005, f'{len(a)} points')
    lab, worst, n = json.loads((W / 'lab.json').read_text()), 0, 0
    E = {p['id']: p for p in t['parts'] if p['set'] == 'engine'}
    asm = {a['id']: a for a in lab['asm']}
    for p in lab['pieces']:
        e, a, k = E[p['id']], asm[p['asm']], 0
        g = van(F[e['file']][e['mesh']][0])
        for q, pl in enumerate(a['places']):
            for at in p['at']:
                v = rot(at[3:], g) + at[:3]
                if p.get('lean') and a.get('lean'):
                    v = rot(a['lean'][q][3:], v) + a['lean'][q][:3]
                v = to_ue(rot(pl[3:], v) + pl[:3])
                worst, n, k = max(worst, np.abs(v - ue(e, e['at'][k])).max() * 10), n + 1, k + 1
    check('engine: every vertex of every copy stands where the bench has it', n == sum(len(p['at']) for p in E.values()) and worst < .01, f'{n} copies of {len(E)} parts, largest difference {worst:.5f} mm')
    d, V = json.loads((ROOT / 'data' / 'engine' / 'in_van.json').read_text()), t['levels']['Van']
    if d.get('parts'):                                                                   # the finished engine in the van: turned about the crankshaft, then moved
        th, C = np.radians(d['lean_deg']), np.array(d['bench_crank'])
        L, worst, n = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]]), 0, 0
        for r in V:
            p = t['parts'][r['part']]
            if p['set'] == 'engine':
                for a, b in zip(p['at'], r['at']):
                    v = (((ue(p, a) / [100, -100, 100]) - C) @ L.T + C + d['move']) * [100, -100, 100]
                    worst, n = max(worst, np.abs(v - ue(p, b)).max() * 10), n + 1
        check('the finished engine stands in the van where in_van.json puts it', n == sum(len(p['at']) for i, p in E.items() if i not in d.get('not_fitted', [])) and worst < .01, f'{n} pieces, largest difference {worst:.5f} mm')
        check('no simplified engine part is left beside it', not {t['parts'][r['part']]['id'] for r in V if t['parts'][r['part']]['set'] == 'van'} & set(d['parts']))
    check('workshop parts that wait for another one to come off are not on the bench yet', [p['id'] for p in t['parts'] if p.get('waits')] == [p['id'] for p in lab['pieces'] if p.get('waits')] and not any(t['parts'][r['part']].get('waits') for r in t['levels']['EngineBench']))
    check('every box in the table is the box of the shape', all(twin_math.off(p['box'], [*(g := F[p['file']][p['mesh']][0][:, [0, 2, 1]] * 100).min(0), *g.max(0)]) < 1e-4 for p in t['parts']))
    shapes = {f: solids(P / 'Import' / f) for f in t['files']}
    for level in ('Van', 'EngineBench'):                                                 # the browser's engine leaves out faces nobody can see; it stands in neither level
        there = {(t['parts'][r['part']]['file'], t['parts'][r['part']]['mesh']) for r in t['levels'][level]}
        bad = [m for f, m in there if shapes[f][m][0] or shapes[f][m][1] <= 0]
        check(f'{level}: every shape that stands there is a closed solid with its faces outward, counted from the files', len(there) > 600 and not bad, f'{len(there)} shapes' + (f', not closed: {sorted(bad)[:8]}' if bad else ''))
    box = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], 'f8') / 100, np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    check('that count notices a missing face, a face turned round and a shape turned inside out', whole(*box)[0] == 0 < whole(*box)[1] and whole(box[0], box[1][:3])[0] == 3 and whole(box[0], np.concatenate([box[1][:3], box[1][3:, ::-1]]))[0] == 6 and whole(box[0], box[1][:, ::-1])[1] < 0)
    check('engine: all parts are closed solids and none is inside out', all(p['open'] == 0 and p['vol'] > 0 for p in E.values()))
    check('every part says what backs its size', all(p['source'] for p in t['parts']) and all(p['verdict'] for p in E.values()))
    n = sum(f['at'] != [] for p in t['parts'] for f in p.get('fasteners', []))
    m = sum(len(f['at']) for p in t['parts'] for f in p.get('fasteners', []))
    check('fasteners of the van came along', m == sum(len(f['p']) for p in json.loads((W / 'service.json').read_text())['parts'].values() for f in p.get('fx', [])), f'{m} in {n} groups')
    return t


def run(**k):
    U.fresh(str(HOME) + '/', **k)
    twin_import.main()
    twin_measure.main()
    return (HOME / 'Saved' / 'Twin' / 'measure.txt').read_text()


ONLY = next((a for a in sys.argv[1:] if a in ('import', 'moves')), None)                  # the two halves do not need each other and can run side by side
t = placed() if ONLY != 'moves' else json.loads((P / 'Import' / 'twin.json').read_text())
r = run()
if ONLY != 'moves':
    print('\n'.join('      | ' + x for x in r.strip().split('\n')))
    check('good import: everything is found in size and in place', 'RESULT: everything arrived' in r and 'Axes: as planned. Scale: right size.' in r)
    A = U.WORLD['assets']
    M = {p['mesh']: p for p in t['parts'] if p['set'] == 'van'}
    got = [[s._v['material_interface']._path.split('MI_')[1] for s in A[f'/Game/Twin/Meshes/van/StaticMeshes/{m}']._v['static_materials']] for m in M]
    check('every part wears its own materials', got == [p['mats'] for p in M.values()])
    clear = {k for k, d in t['materials'].items() if 'alpha' in d}
    check('only see-through parts go without Nanite', all(A[f'/Game/Twin/Meshes/van/StaticMeshes/{m}']._v['nanite']['enabled'] == (not clear & set(p['mats'])) for m, p in M.items()))
    check('the van is red', (c := A['/Game/Twin/Materials/MI_paint']._v['Color']).r > 4 * max(c.g, c.b), f'{c.r:.2f} {c.g:.2f} {c.b:.2f}')
    check('each part carries its card', all('Twin.Source' in U.WORLD['tags'].get(f'/Game/Twin/Meshes/van/StaticMeshes/{m}', {}) for m in M))
    n = {k: len(v) for k, v in U.WORLD['levels'].items()}
    twin_import.main()
    check('running the import again adds nothing twice', n == {k: len(v) for k, v in U.WORLD['levels'].items()}, str(n))
    r = run(melt='unless told')
    check('parts melted by the standard settings: ours keep them apart', 'RESULT: everything arrived' in r)
    r = run(melt='always')
    check('parts melted together is noticed', 'NOT in order' in r and 'Missing' in r)
    r = run(axes=lambda v: v * [1, -1, 1])
    check('a mirrored van is noticed', 'NOT in order' in r and 'mirrored left to right' in r)
    r = run(axes=lambda v: v * [-1, -1, 1])
    check('a van turned round is noticed', 'NOT in order' in r and 'turned half round' in r)
    r = run(scale=1.0)
    check('a wrong scale is noticed', 'NOT in order' in r and '100 times too small' in r)
    r = run(scale=100.02)
    check('a van 1 mm too long is noticed', 'NOT in order' in r)
    r = run(drop=['oil_filter'])
    check('one missing part is noticed by name', 'NOT in order' in r and 'oil_filter' in r)

if ONLY != 'import':
    # The garage and the moves. The right places come from the page's own rules (web/js/van.js), worked out here a second time in the van's frame.
    import twin_garage, twin_moves, twin_menu
    U.fresh(str(HOME) + '/')
    import twin_all
    r = (HOME / 'Saved' / 'Twin' / 'measure.txt').read_text()
    print('\n'.join('      | ' + x for x in r.strip().split('\n') if 'GARAGE' in x or 'RESULT' in x))
    g = t['garage']
    check('the garage stands round the van and the van is still in size and in place', f"GARAGE: {len(g['parts'])} of {len(g['parts'])} shapes" in r and 'RESULT: everything arrived' in r)
    here = lambda: {a._v['label']: a for a in U.WORLD['levels'][U.WORLD['level']]}
    n = len(here())
    twin_garage.main()
    check('building the garage again adds nothing twice', len(here()) == n == len(U.WORLD['levels'][U.WORLD['level']]), f'{n} actors')
    check('the bare floor and the open sky of the import are gone, the lamps hang under the ceiling', not {'Floor', 'Sun', 'Sky', 'Sky light'} & set(here()) and all(0 < U.world(a)[0][2] < 470 for k, a in here().items() if k.startswith('Garage lamp')))
    lamp = {k: a._v['part']['RectLightComponent']._v for k, a in here().items() if k.startswith(('Garage lamp', 'Garage window'))}
    check('lamps and windows are as bright as their table says', all(abs(v['intensity'] / (np.pi * v['source_width'] * v['source_height'] / 1e4) - (g['light']['lamp']['nits'] * g['lamps']['level'][int(k.split()[-1]) - 1] if 'lamp' in k else g['light']['window']['nits'])) < .1 for k, v in lamp.items()) and len(lamp) == 18,
          f"a lamp {lamp['Garage lamp 1']['intensity']:.0f} lumens, a window {lamp['Garage window 1']['intensity']:.0f}")
    faces = [a._v['static_mesh_component']._v for k, a in here().items() if 'room_' in k and k.endswith(('_lamp', '_dim', '_sky'))]
    check('their bright faces do not light the room a second time', len(faces) == 19 and all(v['cast_shadow'] is False and v['affect_dynamic_indirect_lighting'] is False for v in faces), f'{len(faces)} faces')
    data = {k: a._v['static_mesh_component']._v['data'] for k, a in here().items() if a._v.get('static_mesh_component') and 'data' in a._v['static_mesh_component']._v}
    check('every piece knows its place on the van', len(data) == sum(len(x['at']) for x in t['levels']['Van']) + len(g['parts']) and all(len(d) == 13 for d in data.values()), f'{len(data)} pieces')
    U.WORLD['level'] = '/Game/Twin/Maps/Van'


    def run_clock(seconds=30):
        for _ in range(int(seconds * 30)):
            for f in list(U.WORLD.get('clock', {}).values()):
                f(1 / 30)


    start = {k: U.world(a) for k, a in here().items()}
    shift = lambda: max(np.abs(U.world(a)[0] - start[k][0]).max() * 10 for k, a in here().items())
    D = json.loads((ROOT / 'web' / 'assets' / 'parts.json').read_text())
    corners = lambda p: np.array([[p['box'][3 * (k >> x & 1) + x] for x in range(3)] for k in range(8)], float)
    W_ = {p['id']: p for p in t['parts'] if p['set'] == 'van'}
    to_van = lambda v: np.asarray(v) / [100, -100, 100]


    def now(i):
        p, q = U.world(here()[i])
        return U_spin(q, corners(W_[i])) + p


    def U_spin(q, v):
        u = 2 * np.cross(q[:3], v)
        return v + q[3] * u + np.cross(q[:3], u)


    def bar():
        """The light under the hood: is the lamp on, is its housing there, and how far is it from the hood?"""
        lamp, body = here()['Light hood_light'], here()['Garage hood_light']
        return lamp._v['part']['RectLightComponent']._v['visible'] is not False, body._v['static_mesh_component']._v.get('visible') is not False, U.world(lamp)[0]
    shut = bar()
    check('four strips on the posts are on; the light bar of the hood is off while the hood is closed', shut[:2] == (False, False) and all(here()[f'Light strip_{i}']._v['part']['RectLightComponent']._v.get('visible') is not False for i in (1, 2, 3, 4)))
    for what, names in dict(hood=['hood'], hatch=['hatch'], doors=['door_r', 'door_l'], slides=['slide_r', 'slide_l']).items():
        twin_moves.go(what)
        run_clock()
        worst, m = 0, 0
        for q in D['parts']:
            if q.get('hinge') in names:
                h, v = D['hinges'][q['hinge']], to_van(corners(W_[q['id']]) + W_[q['id']]['at'][0][:3])
                if 'slide' in h:
                    want = v + h['slide']
                else:
                    w, o = np.radians(h['deg']), v - h['p']
                    c, s_ = np.cos(w), np.sin(w)
                    want = h['p'] + (np.stack([o[:, 0] * c + o[:, 2] * s_, o[:, 1], -o[:, 0] * s_ + o[:, 2] * c], 1) if h['axis'] == 1 else np.stack([o[:, 0] * c - o[:, 1] * s_, o[:, 0] * s_ + o[:, 1] * c, o[:, 2]], 1))
                worst, m = max(worst, np.abs(to_van(now(q['id'])) - want).max() * 1000), m + 1
        if what == 'hood':
            lit = bar()
            check('with the hood open its light bar is on, up under the hood', lit[:2] == (True, True) and lit[2][2] - shut[2][2] > 40, f'{lit[2][2]:.0f} cm above the floor')
            p, q = U.world(here()['hood_prop'])
            tip = to_van(U_spin(q, (np.array(D['prop'][0]) * [100, -100, 100] - W_['hood_prop']['at'][0][:3])[None])[0] + p)
            d, o = np.array(D['prop'][1]) - to_van(p), tip - to_van(p)
            check('the rod that holds the hood points where the page points it', np.abs(d / np.linalg.norm(d) - o / np.linalg.norm(o)).max() < 1e-5)
        check(f'{what}: opens as on the page', m and worst < .01, f'{m} parts, largest difference {worst:.5f} mm')
        twin_moves.go(what)
        run_clock()
        check(f'{what}: closes to where it was', shift() < .001 and bar()[:2] == (False, False), f'{shift():.6f} mm')
    twin_moves.go('lift')
    run_clock()
    rise = {k: U.world(a)[0] - start[k][0] for k, a in here().items()}
    twins = {k for k in here() if not k.startswith(('Garage', 'Move', 'Sun', 'Sky', 'Tool', 'Twin eye', 'Twin headlamp', 'Light strip', 'Light bench'))}
    check('the hoist raises the whole van and its arms by 1.75 m, the posts stay', all(np.abs(rise[k] - [0, 0, 175]).max() < 1e-6 for k in twins) and all(abs(rise['Garage ' + p['id']][2] - 175 * p['move']['up']) < 1e-9 for p in g['parts'] if 'move' in p), f'{len(twins)} pieces')
    twin_moves.go('apart')
    run_clock()
    stand = {t['parts'][x['part']]['id'] for x in t['levels']['Van'] if t['parts'][x['part']]['set'] == 'van'}
    gone = {p['id']: U.world(here()[p['id']])[0] - start[p['id']][0] for p in W_.values() if p['id'] in stand}
    check('taken apart, every part has moved out along its own way', all(np.abs(gone[k] - np.array(W_[k]['apart']) - [0, 0, 175]).max() < 1e-6 for k in gone), f'{len(gone)} parts')
    eng = [(r_, lab) for r_ in t['levels']['Van'] if 'home' in r_ for lab in ([t['parts'][r_['part']]['id']] if len(r_['at']) == 1 else [f"{t['parts'][r_['part']]['id']}.{i + 1}" for i in range(len(r_['at']))])]
    own = {lab: k for k, L in twin_garage.units(t).items() for lab, _ in L}
    check('and every engine piece with its assembly', all(np.abs(U.world(here()[lab])[0] - start[lab][0] - np.array(W_[own[lab]]['apart']) - [0, 0, 175]).max() < 1e-6 for r_, lab in eng), f'{len(eng)} pieces')
    twin_moves.back()
    run_clock()
    twin_measure.main()
    check('put back, everything measures as before', shift() < .001 and 'RESULT: everything arrived' in (HOME / 'Saved' / 'Twin' / 'measure.txt').read_text(), f'{shift():.6f} mm')
    check('nothing keeps running when nothing moves', not U.WORLD['clock'])

    # the wrench: the whole van off in the shop's order, one selected part after the other, then back on
    r_ = twin_moves.rig()
    some = {}
    for lab, k in r_.of.items():
        some.setdefault(k, lab)
    order = sorted(r_.unit, key=lambda k: W_[k]['order'])
    U.WORLD['said'] = []
    U.WORLD['chosen'] = [here()[some['engine_cover' if 'engine_cover' in some else order[-1]]]]
    first = next(k for k in reversed(order) if any(q in r_.unit for q in W_[k]['after']))
    U.WORLD['chosen'] = [here()[some[first]]]
    twin_moves.take()
    check('a part behind others does not come off, and the message names what is in the way', len(U.WORLD['said']) == 1 and W_[next(q for q in W_[first]['after'] if q in r_.unit)]['name'] in U.WORLD['said'][0][1], U.WORLD['said'][0][1][:90])
    U.WORLD['said'] = []
    for k in order:
        U.WORLD['chosen'] = [here()[some[k]]]
        twin_moves.take()
    run_clock()
    check('one after the other, in the order of the shop, every part comes off', not U.WORLD['said'] and all(v == (1., 1.) for v in r_.off.values()) and len(r_.off) == len(order), f'{len(order)} parts' + (f", stopped: {U.WORLD['said'][0]}" if U.WORLD['said'] else ''))
    for k in reversed(order):
        U.WORLD['chosen'] = [here()[some[k]]]
        twin_moves.take()
    run_clock()
    check('and goes back on', not U.WORLD['said'] and shift() < .001 and not r_.off, f'{shift():.6f} mm')

    # the menu: every line of it does something without an error
    U.WORLD['menu'], U.WORLD['said'], U.WORLD['shots'] = [], [], []
    sys.modules.pop('init_unreal', None)
    import init_unreal
    check('the menu Sienna is made at the start', len(U.WORLD['menu']) > 15 and not [x for x in U.WORLD['log'] if 'could not be made' in x[1]], f"{len(U.WORLD['menu'])} lines")
    U.WORLD['chosen'] = [here()[some['alternator']]]
    for e in U.WORLD['menu']:
        if 'load_level' not in e._v['code'] and 'twin_play' not in e._v['code'] and 'twin_visit' not in e._v['code']:      # walking has its own tests: test_play.py, test_visit.py
            exec(e._v['code'], {})
            run_clock(90 if 'pictures' in e._v['code'] else 12)
    twin_moves.back()
    run_clock()
    check('every line of the menu works', shift() < .001 and len(U.WORLD['shots']) == 6 and any('What backs its size' in x[1] for x in U.WORLD['said']) and not [x for x in U.WORLD['log'] if 'stopped moving' in x[1]], ', '.join(sorted({x[0] for x in U.WORLD['said']})))
    card = next(x for x in U.WORLD['said'] if 'What backs its size' in x[1])
    print('\n'.join('      | ' + x for x in (card[0] + '\n' + card[1]).split('\n') if x)[:900])
    for e in U.WORLD['menu']:
        if 'EngineBench' in e._v['code']:
            exec(e._v['code'], {})
    U.WORLD['said'] = []
    twin_moves.go('hood')
    check('in the wrong level it says so instead of failing', len(U.WORLD['said']) == 1 and 'level Van is not open' in U.WORLD['said'][0][1])
    U.fresh(str(HOME) + '/', drop=['room_000_floor'])
    import importlib
    importlib.reload(twin_all)
    r = (HOME / 'Saved' / 'Twin' / 'measure.txt').read_text()
    check('a missing wall is named and does not count against the van', 'Missing: room_000_floor' in r and 'RESULT: everything arrived' in r)
    keep, twin_garage.T.separate = twin_garage.T.separate, None
    twin_garage_lights, twin_garage.lights = twin_garage.lights, None
    U.fresh(str(HOME) + '/')
    twin_garage.T.separate = keep
    twin_import.main()
    try:
        twin_garage.main()
    except TypeError:
        pass
    twin_measure.main('GARAGE: did not work.')
    twin_garage.lights = twin_garage_lights
    check('if the garage fails half way, the van is measured all the same', 'did not work' in (r := (HOME / 'Saved' / 'Twin' / 'measure.txt').read_text()) and 'RESULT: everything arrived' in r)

print(f'{sum(done)} of {len(done)} passed')
sys.exit(not all(done))

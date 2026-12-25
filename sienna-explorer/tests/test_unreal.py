"""Checks of the transfer package for Unreal, run here where there is no Unreal: python3 -B tests/test_unreal.py [folder with lab_*.raw.glb]

1. The files are read again on their own and compared with the van and the bench as the browser places them.
2. The editor scripts are run against a stand-in that knows only Epic's documented names, once with a good import and several times with a bad one that must be noticed."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'unreal' / 'SiennaTwin'
sys.path[:0] = [str(ROOT / 'tests'), str(P / 'Content' / 'Python')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
U.fresh(str(P) + '/')
import twin_import, twin_measure, twin_math

done = []


def check(name, ok, note=''):
    done.append(bool(ok))
    print(('ok    ' if ok else 'FAIL  ') + name + (f'  ({note})' if note else ''))


def points(path):
    j, blob = U.glb(path)
    out = {}
    for n in j['nodes']:
        L = []
        for p in j['meshes'][n['mesh']]['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            L.append(np.frombuffer(blob, 'f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).astype('f8'))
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
    raw, parts = points(ROOT / 'blender' / 'cache' / 'van.raw.glb'), {p['id']: p for p in t['parts'] if p['set'] == 'van'}
    listed = json.loads((W / 'parts.json').read_text())['parts']
    worst, n = 0, 0
    ue = lambda p, at: rot(at[3:], F[p['file']][p['mesh']][0][:, [0, 2, 1]] * 100) + at[:3]
    for i, (g, node) in raw.items():
        a, b = to_ue(van(g + node.get('translation', [0, 0, 0]))), ue(parts[i], parts[i]['at'][0])
        worst, n = max(worst, np.abs(a - b).max() * 10), n + 1
    check('van: every vertex stands where the browser has it', n == len(parts) == len(listed) and worst < .005, f'{n} parts, largest difference {worst:.5f} mm')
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
    U.fresh(str(P) + '/', **k)
    twin_import.main()
    twin_measure.main()
    return (P / 'Saved' / 'Twin' / 'measure.txt').read_text()


t = placed()
r = run()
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
print(f'{sum(done)} of {len(done)} passed')
sys.exit(not all(done))

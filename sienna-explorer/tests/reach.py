"""Can a person see and reach every part when its turn has come? python tests/reach.py [i n]   (needs Blender's Python; i of n: one share of the work)

For each part, only what has to come off before it is gone, its doors and hood are open, and the hoist may stand at any height. From every place where one may stand, eyes at 1.62 m or crouching, rays go to
points on the part. Prints the parts that nothing but touch can find: hands-on repair lets one work on those by feel when they are next in the job."""
import json, math, sys
from pathlib import Path
import numpy as np
import bpy                                                                        # first: it brings mathutils along
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'unreal/SiennaTwin/Content/Python')]
import fake_unreal as U
sys.modules['unreal'] = U.module()
import twin_shop as S

IMPORT = ROOT / 'unreal/SiennaTwin/Import'
T = json.loads((IMPORT / 'twin.json').read_text())
share, of = (int(x) for x in (sys.argv[1:3] or (0, 1)))
OPEN = dict(hood=1., hatch=1., doors=1., slides=1., lift=0., apart=0.)
shop = S.Shop(T, dict(OPEN), dict(OPEN), type('Io', (), dict(sound=lambda *a: None, toast=lambda *a: None))())
FILES, rows = {}, {r_id: [] for r_id in shop.P}
for row in T['levels']['Van']:
    p = T['parts'][row['part']]
    for k, at in zip(row.get('homes') or [row.get('home', p['id'])] * len(row['at']), row['at']):
        rows[k].append((p, at))
clear = {k for k, d in T['materials'].items() if 'alpha' in d}


def mesh(p):
    if p['file'] not in FILES:
        FILES[p['file']] = U.glb(IMPORT / p['file'])
    j, blob = FILES[p['file']]
    V, F, n = [], [], 0
    for q in next(m for m in j['meshes'] if m['name'] == p['mesh'])['primitives']:
        a, i = j['accessors'][q['attributes']['POSITION']], j['accessors'][q['indices']]
        b, c = j['bufferViews'][a['bufferView']], j['bufferViews'][i['bufferView']]
        v = np.frombuffer(blob, 'f4', a['count'] * 3, b.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)[:, [0, 2, 1]].astype('f8') * 100
        V.append(v), F.append(np.frombuffer(blob, {5125: 'u4', 5123: 'u2'}[i['componentType']], i['count'], c.get('byteOffset', 0) + i.get('byteOffset', 0)).reshape(-1, 3).astype('i8') + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(F)


tree, spots = {}, {}
rng = np.random.default_rng(3)
for k, L in rows.items():
    V, F, n = [], [], 0
    m = shop.motion(k)
    for p, at in L:
        v, f = mesh(p)
        q = np.array(at[3:])
        u = 2 * np.cross(q[:3], v)
        v = v + q[3] * u + np.cross(q[:3], u) + at[:3]
        q = np.array(m[0])
        u = 2 * np.cross(q[:3], v)
        v = v + q[3] * u + np.cross(q[:3], u) + m[1]
        V.append(v), F.append(f + n)
        n += len(v)
    if not V:
        continue
    v, f = np.concatenate(V), np.concatenate(F)
    tree[k] = BVHTree.FromPolygons(v.tolist(), f.tolist()), Vector(v.min(0)), Vector(v.max(0))
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    rng = np.random.default_rng([3, *k.encode()])                                         # each part has its own draw, so a change elsewhere cannot tip the result
    t = rng.choice(len(f), 72, p=a / a.sum())
    r = rng.dirichlet((1, 1, 1), 72)
    spots[k] = np.concatenate([np.einsum('ij,ijk->ik', r, v[f[t]]), [S.run(m, x['at']) for x in shop.fx[k]][:12] or v[:1]])
w = T['shop']['walk']


def free(x, y, lift):
    r, inside = w['wide'], lambda b: b[0] - w['wide'] < x < b[1] + w['wide'] and b[2] - w['wide'] < y < b[3] + w['wide']
    return not (any(inside(b) for b in w['solid']) or any(abs(x - a) < w['post'] + r and abs(y - b) < w['post'] + r for a, b in w['posts']) or lift < 120 and inside(w['van']))


EYES = []
for lift in (0, 45, 90, 130, 175):
    for x in range(-230, 480, 35):
        for y in range(-230, 231, 35):
            if free(x, y, lift):
                b = w['under']
                top = lift + w['belly'] if lift >= 50 and b[0] < x < b[1] and b[2] < y < b[3] else 900
                for e in {min(h, max(45, top - 16)) for h in (w['eye'], w['duck'])}:
                    EYES.append((x, y, e - lift))
EYES.append((142, 40, 120))
EYES = np.array(sorted(set(EYES)), float)


def meets(q, o, d, far):
    t, lo, hi = tree[q]
    a, b = 0., far
    for i in range(3):
        if abs(d[i]) < 1e-9:
            if not lo[i] <= o[i] <= hi[i]:
                return None
        else:
            x, y = (lo[i] - o[i]) / d[i], (hi[i] - o[i]) / d[i]
            a, b = max(a, min(x, y)), min(b, max(x, y))
            if a > b:
                return None
    return t.ray_cast(o, d, far)[3]


blind = []
for n, k in enumerate(sorted(shop.P, key=lambda k: shop.P[k]['order'])):
    if n % of != share or k not in tree:
        continue
    gone = set(shop.chain([k])) - {k}
    rng = np.random.default_rng([5, *k.encode()])
    ride = lambda q: q in gone or shop.host.get(q) and ride(shop.host[q])
    L = [q for q in tree if q != k and not ride(q)]
    seen = 0
    for c in spots[k]:
        c = Vector(c)
        near = EYES[np.linalg.norm(EYES - c, axis=1) < 255]
        for o in near[rng.permutation(len(near))[:60]]:
            o = Vector(o)
            d = (c - o).normalized()
            t = meets(k, o, d, 260.)
            if t is not None and all((h := meets(q, o, d, t - .01)) is None for q in L):
                seen += 1
                break
        if seen >= 2:
            break
    if seen < 2:
        blind.append((k, seen))
print('unseen when their turn comes:', json.dumps([k for k, _ in blind]))
new = [k for k, _ in blind if k not in T['shop']['feel']]
print('ok, all of them are on the list' if not new else f'FAIL, not on the list: {new}')
sys.exit(bool(new))

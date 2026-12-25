"""Does everything in the paint shop stand where a body, a hanger or a person never runs into it?   <blender python> tests/test_paint_shop.py   (about half a minute)"""
import math
import sys
import time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'blender' / 'paintshop'), str(R / 'blender')]
import building as H
import layout as L
import machines as M
import shop as S

bad = [0, 0]


def check(name, ok, note=''):
    bad[0 if ok else 1] += 1
    print('PASS' if ok else 'FAIL', name, f'  ({note})' if note != '' else '')


T0 = time.time()
P, o, K, move = S.everything()
print(f'{time.time() - T0:.0f} s to build')
w = o['way']


def points(q, gap=.33):
    """Points all over the faces of a shape"""
    a, b, c, d = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    n = np.clip(np.ceil(np.linalg.norm(b - a, axis=1) / gap), 1, 300).astype(int)
    m = np.clip(np.ceil(np.linalg.norm(d - a, axis=1) / gap), 1, 300).astype(int)
    k = np.repeat(np.arange(len(q)), n * m)                                                  # all faces at once: the i-th point of a face lies in column i % n, row i // n
    i = np.arange(len(k)) - np.repeat(np.cumsum(n * m) - n * m, n * m)
    s, t = (i % n[k] + .5) / n[k], (i // n[k] + .5) / m[k]
    W = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], 1)
    return np.einsum('pc,pck->pk', W, q[k])


def thin(p, cell=.09):
    """One point per 9 cm cell"""
    c = np.round(p / cell).astype(np.int64) + (1 << 20)
    k = np.unique((c[:, 0] << 42) | (c[:, 1] << 21) | c[:, 2])
    return (np.stack([k >> 42, (k >> 21) & 0x1fffff, k & 0x1fffff], 1) - (1 << 20)) * cell


SKIP = ('w_', 'l_')
store = {}
for n, s in K.shapes.items():
    q = [v for m, v in s.items() if not m.startswith(SKIP)]
    p = points(np.concatenate(q)) if q else np.zeros((0, 3))
    store[n] = thin(p) if len(p) > 1500 else p
X, who = [], []
names = []


def world(n, at, h):
    a = math.radians(h)
    c, s = math.cos(a), math.sin(a)
    p = store[n]
    X.append(np.stack([c * p[:, 0] - s * p[:, 1] + at[0], s * p[:, 0] + c * p[:, 1] + at[1], p[:, 2] + at[2]], 1))
    who.append(np.full(len(p), len(names)))
    names.append(f'{n} at {at[0]:.1f}, {at[1]:.1f}, {at[2]:.1f}')


for r in K.rows:
    if r['shape'] not in ('track', 'floor', 'walkways', 'roof', 'truss', 'joist'):
        world(r['shape'], r['at'], r['heading'])
for p in move['people']:
    world(p['shape'], p['at'], p['heading'])
X, who = np.concatenate(X), np.concatenate(who)
tree = cKDTree(X)
print(len(X), 'points', f'{time.time() - T0:.0f} s')



def bodies(poses):
    """A body fills 4.94 x 1.88 m, 1.45 m high above its underside, a little rounded; one pose every 85 cm of way"""
    hits = {}
    for p in poses:
        near = np.array(tree.query_ball_point((p[0], p[1], p[2] + .7), 2.75), int)
        if not len(near):
            continue
        d = X[near] - np.array(p[:3])
        h, e = math.radians(p[3]), math.radians(p[4])
        x, y, z = d[:, 0] * math.cos(h) + d[:, 1] * math.sin(h), -d[:, 0] * math.sin(h) + d[:, 1] * math.cos(h), d[:, 2]
        x, z = x * math.cos(e) + z * math.sin(e), -x * math.sin(e) + z * math.cos(e)
        k = (np.abs(x) < 2.44) & (np.abs(y) < np.where(z > .75, .72, .94)) & (z > .03) & (z < 1.42)
        for i in near[k]:
            hits.setdefault(names[who[i]], []).append(tuple(round(float(v), 2) for v in (*X[i], *p[:3])))
    return hits


a, b = S.mark(o, 'wet')
back = S.back(o)['hangers'][0]
H1 = store['hanger']
H1 = H1[np.random.default_rng(1).choice(len(H1), 500, replace=False)]


def hangers(poses):
    """Hangers, full and empty, swing through 3.4 x 2.5 m"""
    hits = {}
    for p in poses:
        h, e = math.radians(p[3]), math.radians(p[4])
        x, z = H1[:, 0] * math.cos(e) - H1[:, 2] * math.sin(e), H1[:, 0] * math.sin(e) + H1[:, 2] * math.cos(e)
        W = np.stack([p[0] + x * math.cos(h) - H1[:, 1] * math.sin(h), p[1] + x * math.sin(h) + H1[:, 1] * math.cos(h), p[2] + z], 1)
        d, i = tree.query(W, distance_upper_bound=.05)
        for j in np.nonzero(np.isfinite(d))[0]:
            m = names[who[i[j]]]
            if not m.startswith(('rail', 'table')) and W[j, 2] < p[2] + 2.8:
                hits.setdefault(m, []).append(tuple(np.round(W[j], 2).tolist()))
    return hits


from multiprocessing import get_context
poses = [w.pose(t) for t in np.linspace(0, w.time, 4200)]
with get_context('fork').Pool(4) as pool:                                                    # four at a time: the same work in a quarter of the wait
    A = pool.map_async(bodies, [poses[i::12] for i in range(12)], 1)
    B = pool.map_async(hangers, [[w.pose(t) for t in np.linspace(a, b, 700)][i::4] for i in range(4)] + [[back.pose(t) for t in np.linspace(0, back.time, 500)][i::4] for i in range(4)], 1)
    A, B = A.get(), B.get()
for part, name in ((A, 'no body runs into a machine, a wall, a lift or a person'), (B, 'no hanger touches a tank, a tunnel or the building')):
    hits = {}
    for q in part:
        for n, v in q.items():
            hits.setdefault(n, []).extend(v)
    for n, v in list(hits.items())[:10]:
        print('   ', n, len(v), v[0])
    check(name, not hits)

# every oven is as long as the way through it
for n, least in (('ed_oven', 150), ('seal_oven', 110), ('primer_oven', 178), ('oven_a', 180), ('oven_b', 180), ('oven_c', 180)):
    q = np.concatenate([v for m, v in K.shapes[n].items() if m == 'm_cream'])
    v = q[:, :, 1]
    far = float(np.ptp(v)) * (2 if n == 'ed_oven' else 1) - (0 if n != 'ed_oven' else 29)
    check(f'{n} stands along its whole way', far > least, f'{far:.0f} m')

# robots: every joint stays inside the booth and off the body
worst, wall = 9., 9.
for r in move['robots']:
    u = min((L.B2, L.B3, L.B4, L.B5, L.B5 - S.Q), key=lambda b: abs(abs(r['at'][0] - b) - 1.86))
    for k, l in zip(r['keys'], r['keys'][1:] + r['keys'][:1]):
        for f in (0, .25, .5, .75):
            ang = [x + (y - x) * f for x, y in zip(k[1:], l[1:])]
            for p in S.joints(r['at'], ang)[1:]:
                y, z = abs(p[0] - u), p[2] - (L.DECK if r['at'][2] > 5 else 0) - (L.TRESTLE if r['kind'] == 'under' else 0)
                if z > .62:
                    worst = min(worst, max(y - (.94 if z < 1.40 else .75), z - 2.08))
                if r['at'][2] > 5:
                    wall = min(wall, (2.55 if z < 2.45 else 2.55 - (z - 2.45) * .65 / .73) - y)
check('robots stay off the body', worst > .08, f'{worst:.2f} m')
check('robot elbows stay inside the glass', wall > .06, f'{wall:.2f} m')

# lifts: the table is back before the next body, and carries it while it moves
off = 0
for t in move['tables']:
    k = t['keys']
    off = max(off, abs(k[0][1] - k[-1][1]))
    check(f"lift at {t['at']} is ready again in time", k[-1][0] - k[0][0] <= L.T - 6 and all(a[0] < b[0] or a[0] == b[0] for a, b in zip(k, k[1:])), f'{k[-1][0] - k[0][0]:.0f} of 58 s')
check('every lift ends its beat where it began', off < .001)
for n in ('hangers', 'dollies'):
    tr = move[n]
    e = max(math.dist(a[-1][1:4], b[0][1:4]) for a, b in zip(tr, tr[1:]))
    check(f'empty {n} follow each other without a jump', e < .002, f'{len(tr)} on the way back')
print(f'{bad[0]} passed, {bad[1]} failed')
sys.exit(bad[1] > 0)

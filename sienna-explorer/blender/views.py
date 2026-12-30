"""Where to stand to work on each part. Writes blender/views.json: v (direction to the camera) and open (what must stand open).
service.py copies it into the page data. Takes about five minutes on four cores, so run it only after the geometry or the removal order changes.
views.py hood dash ...: only these parts, all others stay as they are.

For every part: throw rays from its fasteners and its surface toward 220 camera directions, against everything that is still on the van
when the job starts, and keep the direction that sees the most without being an awkward place to stand."""
import json, math, multiprocessing as mp, sys, time
from pathlib import Path
import numpy as np
import bpy                                                     # noqa: F401  mathutils comes with it
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import service as sv
from geo import arrays

P = Path(__file__).resolve().parent.parent / 'web' / 'assets'
data = json.loads((P / 'service.json').read_text())
parts = data['parts']
hinges = json.loads((P / 'parts.json').read_text())['hinges']
KEY = lambda h: {'hood': 'hood', 'hatch': 'hatch'}.get(h) or ('doors' if h.startswith('door') else 'slides')
POSTS = [(np.array([1.24, y - .22, -5]), np.array([1.66, y + .22, 9])) for y in (-1.66, 1.66)]
CABIN = np.array([(.62, -.82, .45), (3.45, .82, 1.62)])


def tri(ms):
    V, F, n = [], [], 0
    for m in ms:
        v, f = arrays(m)[:2]
        V.append(np.asarray(v)[:, :3]), F.append(np.asarray(f) + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


def closure(k, seen=None):
    seen = set() if seen is None else seen
    for q in parts[k]['needs']:
        if q not in seen:
            seen.add(q)
            closure(q, seen)
    return seen


t0 = time.time()
MESH = {k: tri([sv.G[k]]) for k in sv.PARTS}
TREE = {k: BVHTree.FromPolygons(v.tolist(), f.tolist()) for k, (v, f) in MESH.items()}
BOX = {k: (v.min(0), v.max(0)) for k, (v, f) in MESH.items()}
h = hinges['hood']
piv = Vector(h['p']) if 'p' in h else Vector((.9, 0, 1.06))
v, f = MESH['hood']
turn = Matrix.Rotation(math.radians(abs(h.get('a', 48))), 4, 'Y')
up = np.array([piv + turn @ (Vector(p) - piv) for p in v])
HOOD_UP = BVHTree.FromPolygons(up.tolist(), f.tolist())
assert up[:, 2].max() > 1.5, up[:, 2].max()

n = 220
i = np.arange(n) + .5
z = 1 - 2 * i / n
a = math.pi * (1 + 5 ** .5) * i
D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
D = D[(np.abs(D[:, 2]) < .94)]
rng = np.random.default_rng(3)
HINGED = {k: p['hinge'] for k, p in sv.PARTS.items() if p.get('hinge')}


def slab(lo, hi, o, d, far):
    with np.errstate(divide='ignore', invalid='ignore'):
        t1, t2 = (lo - o) / d, (hi - o) / d
    return max(np.minimum(t1, t2).max(), 0) <= min(np.maximum(t1, t2).min(), far)


def solve(k):
    e = parts[k]
    v, f = MESH[k]
    org = np.array(sv.PARTS[k].get('pivot') or (BOX[k][0] + BOX[k][1]) / 2)
    pts, wt = [], []
    for g in e['fx']:
        for p in g['p']:
            pts.append((org + p + np.array(g['d']) * .02, np.array(g['d'], float), True))
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    A = np.linalg.norm(c, axis=1)
    pick = rng.choice(len(f), 26, p=A / A.sum())
    for t in pick:
        nrm = c[t] / A[t]
        pts.append((v[f[t]].mean(0) + nrm * .004, nrm, False))
    nf = sum(p[2] for p in pts)
    gone = closure(k) | {k}
    size = float((BOX[k][1] - BOX[k][0]).max())
    far = min(3.2, max(.75, size * 2.0))                        # as far back as the viewer will stand
    own = HINGED.get(k)
    others = [q for q in sv.PARTS if q not in gone and not (own and HINGED.get(q) == own) and parts[q].get('rides') != k]
    out = np.array(e['d'], float)
    bay = BOX[k][0][0] < .75 and BOX[k][1][2] > .3 and own != 'hood'
    best = None
    indoors = sv.PARTS[k]['system'] == 'Interior' or bool((org > CABIN[0]).all() and (org < CABIN[1]).all())
    selfish = not e.get('own')
    for d in D:
        c_ = org + d * far
        if not indoors and (c_ > CABIN[0]).all() and (c_ < CABIN[1]).all():
            continue                                            # nobody works on the engine from the driver's seat
        if org[0] < .75 and d[2] > .1 and not indoors and c_[0] > .12 and abs(c_[1]) < .95:
            continue                                            # or by leaning over the windshield
        if any(slab(a, b, org, d, far) for a, b in POSTS):
            continue                                            # or through a lift post
        seen, sf, opened = 0., 0., {}
        for p, nrm, fx in pts:
            face = float(nrm @ d)
            if face <= (-.15 if fx else .05):
                continue
            o, dv = Vector(p), Vector(d)
            block = False
            for q in others:
                if not slab(BOX[q][0], BOX[q][1], p, d, far):
                    continue
                if TREE[q].ray_cast(o, dv, far)[0] is not None:
                    if q in HINGED:
                        opened[HINGED[q]] = opened.get(HINGED[q], 0) + 1
                    else:
                        block = True
                        break
            if not block and selfish and TREE[k].ray_cast(o + dv * .003, dv, far)[0] is not None:
                block = True
            if block:
                continue
            if fx:
                sf += .55 + .45 * min(1, max(0, face) / .6)
            else:
                seen += 1
        if 'hood' in opened and bay:
            r = [p for p, _, _ in pts if HOOD_UP.ray_cast(Vector(p), Vector(d), far)[0] is not None]
            if len(r) > len(pts) / 3:
                continue
        s = .62 * sf / max(nf, 1) + .38 * min(1, seen / 10) + .10 * float(out @ d)
        el = d[2]
        s -= .16 * max(0, -el - .05) / .9 + .10 * max(0, el - .75) / .25 + (.06 if el < -.1 else 0)       # from below is a last resort, straight down is awkward
        s -= .03 * max(0, d[0]) * (org[0] < 1)                                        # around the nose, stand in front
        if best is None or s > best[0]:
            best = (s, d, sf / max(nf, 1), seen, opened)
    return best


if __name__ == '__main__':
    todo, now = sys.argv[1:] or list(parts), Path(__file__).parent / 'views.json'
    low, out = [], json.loads(now.read_text()) if sys.argv[1:] else {}
    with mp.get_context('fork').Pool(3) as pool:
        found = pool.map(solve, todo, chunksize=2)
    for k, (s, d, sf, seen, opened) in zip(todo, found):
        out[k] = dict(v=[round(float(x), 2) for x in d])
        op = sorted({KEY(h) for h, c in opened.items() if c > 2} | ({'hood'} if k == 'hood' else set()))
        if op:
            out[k]['open'] = op
        if sf < .3 or seen < 2:
            low.append((k, round(sf, 2), seen))
    for k in out:                                               # wheel nuts sit in a bowl the rays cannot see out of
        if k.startswith(('lugs_', 'cap_')):
            out[k] = dict(v=[-.30, .95 if k.endswith('r') else -.95, .10])
    if 'cluster' in out:                                        # as the driver sees it: over the hub, through the upper half of the wheel
        out['cluster']['v'] = [.87, 0, .49]
    out = {k: out[k] for k in parts if k in out}                                         # parts that are gone leave the list
    now.write_text('{\n' + ',\n'.join(f'"{k}": {json.dumps(x)}' for k, x in out.items()) + '\n}\n')
    print('views', round(time.time() - t0), 's; hard to see:', low)

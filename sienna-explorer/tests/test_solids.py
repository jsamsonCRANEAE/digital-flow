"""Do all faces look outward? python -B tests/test_solids.py <file.glb> [more files]

Unreal draws a face only from its front. A solid that is turned inside out cannot be seen from outside there, while a ray tracer shows it as if nothing were wrong. So the files that go to Unreal are measured:
a closed solid has a positive volume. The walls of a hollow inside a casting have a negative one, and rightly so; such a hollow never reaches the outer sides of its part."""
import json
import struct
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

KIND, WIDE = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5122: '<i2', 5120: 'i1', 5121: 'u1'}, {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
fail = 0
for f in map(Path, sys.argv[1:]):
    b = f.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    g, data = json.loads(b[20:20 + n]), b[28 + n:]

    def read(i):
        a = g['accessors'][i]
        return np.frombuffer(data, KIND[a['componentType']], a['count'] * WIDE[a['type']], g['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, WIDE[a['type']])
    bad, solids = [], 0
    for m in g['meshes']:
        P_ = [read(p['attributes']['POSITION']).astype(float) for p in m['primitives']]
        lo, hi = np.min([p.min(0) for p in P_], 0), np.max([p.max(0) for p in P_], 0)
        for p, P in zip(m['primitives'], P_):
            I = read(p['indices']).reshape(-1, 3)
            T = P[I]
            face = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            _, same = np.unique(np.round(P, 5), axis=0, return_inverse=True)
            J = same.ravel()[I].astype(np.int64)
            k = int(J.max()) + 1
            e = np.r_[J[:, [0, 1]], J[:, [1, 2]], J[:, [2, 0]]]
            e = e[e[:, 0] != e[:, 1]]
            lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (k, k)), directed=False)[1]
            L = lab[J[:, 0]]
            alone = ~np.isin(e[:, 1] * k + e[:, 0], np.unique(e[:, 0] * k + e[:, 1]))               # an edge without a neighbour: a sheet or an open shell
            closed = np.bincount(lab[e[:, 0]], alone, minlength=lab.max() + 1) == 0
            c = P.mean(0)
            vol = np.bincount(L, ((T[:, 0] - c) * np.cross(T[:, 1] - c, T[:, 2] - c)).sum(1) / 6, minlength=lab.max() + 1)
            solids += int((closed & (vol > 0)).sum())
            for i in np.flatnonzero(closed & (vol < -1e-9)):
                X = T[L == i].reshape(-1, 3)
                if (np.abs(X.min(0) - lo) < 1e-4).any() or (np.abs(X.max(0) - hi) < 1e-4).any() or f.name == 'paint.glb':
                    bad.append(f"{m['name']} ({g['materials'][p['material']]['name']})")
            against = (face * read(p['attributes']['NORMAL'])[I].mean(1)).sum(1) < 0
            if against.mean() > .01:
                bad.append(f"{m['name']}: {against.mean():.0%} of its faces are lit from the wrong side")
    fail += bool(bad)
    print(('FAIL ' if bad else 'PASS ') + f"{f.name}: {len(g['meshes'])} shapes, {solids} closed solids" + (', inside out: ' + ', '.join(sorted(set(bad))[:8]) if bad else ''))
sys.exit(fail)

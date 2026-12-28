"""The bridge alone, with its real slot, pin holes and string notches, in ebony with its grain, pulled by six strings.

python fea/bridge.py <workdir> [mesh mm, 0.8] [saddle couple N, 480]

1. A run of the whole X-braced top (fea/soundboard.py, bridge as deep as the real one) gives the movement of the wood under the bridge.
2. The bridge from cad/3d-builds/bridge.step is glued to that movement and carries the strings where they really touch it.
The figure is the largest pull across the grain, averaged over a ball of 1 mm radius: at a sharp corner the peak only grows as the mesh gets finer.
"""
import sys, os, re, json, subprocess
import numpy as np
import gmsh
from scipy.spatial import cKDTree
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
from game.core import geometry as G, woods
from fea import soundboard as B

# Per string, first to sixth, in N: forward and down on the edge of its notch. From the string's path in cad/3d-builds (string_1 to string_6) at 708 N in all.
NOTCH = [(89, 51), (79, 37), (92, 36), (78, 26), (66, 19), (52, 13)]
LEAN, PRESS = 251., 544.      # on the saddle: toward the neck, down
STRENGTH, YEARS = 6.0, .6     # MPa across the grain, our estimate from other dense hardwoods; share left after ten years (Wood Handbook, chapter 5)
XS = (27, 16.2, 5.4, -5.4, -16.2, -27)


def board(work):
    """Movement of the show face around the bridge, as a smooth function of x and y."""
    src = open(os.path.join(R, 'fea', 'soundboard.py')).read()
    code = src.replace('o.addBox(-76, sy - 17, 0, 152, 34, 9)', 'o.addBox(-76, sy - 24, 0, 152, 39, 9)')
    assert code != src
    ns = dict(__name__='board', __file__=B.__file__); exec(compile(code, 'board', 'exec'), ns)
    os.makedirs(work, exist_ok=True); path = f'{work}/board'
    X, els = ns['make']('x', 2.9, None, True); ns['deck'](path, X, els, 'x', 'sitka_spruce', 2.9, 'load'); ns['ccx'](path)
    U, _ = ns['read_load'](path, X)
    ids = [i for i in U if abs(X[i][2]) < 1e-3 and abs(X[i][0]) < 84 and -320 < X[i][1] < -264]
    P, D = X[ids][:, :2], np.array([U[i] for i in ids])
    basis = lambda p: np.stack([(p[:, 0] / 76) ** a * ((p[:, 1] + 292) / 20) ** b for a in range(7) for b in range(5) if a + b <= 7], 1)
    C, *_ = np.linalg.lstsq(basis(P), D, rcond=None)
    print(f'board: {len(ids)} points under the bridge, smooth fit off by at most {np.abs(basis(P) @ C - D).max():.3f} mm')
    return lambda p: basis(p) @ C


def mesh(size):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', 1); m = gmsh.model   # one thread: the same mesh every time
    m.occ.importShapes(f'{R}/cad/3d-builds/bridge.step'); m.occ.synchronize()
    F = {t: (m.occ.getCenterOfMass(2, t), m.getBoundingBox(2, t)) for _, t in m.getEntities(2)}
    walls = sorted((c[1], t) for t, (c, b) in F.items() if b[3] - b[0] > 65 and abs(b[2] - 7.916) < .02 and abs(b[5] - 12.916) < .02 and -296 < c[1] < -287)
    S = dict(foot=[t for t, (c, b) in F.items() if b[3] - b[0] > 150 and b[5] < 4.2], back=[walls[0][1]], front=[walls[-1][1]],
             floor=[t for t, (c, b) in F.items() if abs(c[2] - 7.916) < .02 and b[5] - b[2] < .02 and b[3] - b[0] > 60],
             cap=[t for t, (c, b) in F.items() if b[3] - b[0] < 1.6 and .3 < b[4] - b[1] < .9 and abs(b[5] - 10.416) < .05 and b[2] < 4])
    assert [len(S[k]) for k in ('foot', 'floor', 'cap')] == [1, 1, 6], S
    f = m.mesh.field; box = f.add('Box')
    for k, v in dict(XMin=-39, XMax=39, YMin=-305, YMax=-286.5, ZMin=3, ZMax=14, VIn=max(1., size), VOut=4, Thickness=6).items(): f.setNumber(box, k, v)
    d = f.add('Distance'); f.setNumbers(d, 'CurvesList', sorted({e[1] for q in S['cap'] + S['floor'] for e in m.getBoundary([(2, q)], oriented=False)})); f.setNumber(d, 'Sampling', 200)
    th = f.add('Threshold')
    for k, v in dict(InField=d, SizeMin=size * .5, SizeMax=2.5, DistMin=.6, DistMax=6).items(): f.setNumber(th, k, v)
    mn = f.add('Min'); f.setNumbers(mn, 'FieldsList', [box, th]); f.setAsBackgroundMesh(mn)
    for o in ('ExtendFromBoundary', 'FromPoints', 'FromCurvature'): gmsh.option.setNumber('Mesh.MeshSize' + o, 0)
    gmsh.option.setNumber('Mesh.ElementOrder', 2); gmsh.option.setNumber('Mesh.HighOrderOptimize', 1); m.mesh.generate(3)
    n, x, _ = m.mesh.getNodes(); N = np.zeros((int(n.max()) + 1, 3)); N[n.astype(int)] = x.reshape(-1, 3)
    ty, et, en = m.mesh.getElements(3); E = en[0].reshape(-1, 10).astype(int)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]
    worst = m.mesh.getElementQualities(et[0], 'minSJ').min(); assert worst > .02, worst
    T = {k: np.vstack([m.mesh.getElements(2, t)[2][0].reshape(-1, 6).astype(int) for t in v]) for k, v in S.items()}
    gmsh.finalize(); return N, E, T


def solve(work, size=.8, couple=480.):
    move = board(work); N, E, T = mesh(size); L = np.zeros_like(N)

    def load(f, force, w):
        """Spread a force over faces with a given pressure pattern; in a quadratic face the mid-side nodes carry it."""
        A = np.linalg.norm(np.cross(N[f[:, 1]] - N[f[:, 0]], N[f[:, 2]] - N[f[:, 0]]), axis=1) / 2; q = np.zeros(len(N))
        for j in (3, 4, 5): np.add.at(q, f[:, j], A / 3 * w(N[f[:, j]]))
        L[:] += q[:, None] / q.sum() * np.array(force, float)
    # The saddle stands in its slot like a post: it leans on the top of the front wall, the foot of the back wall and the front of the floor
    mid = lambda p: -287.404 - (3.6 - 2.4 * (p[:, 0] + 27) / 54) - 1.6
    load(T['front'], [0, LEAN + couple, 0], lambda p: np.clip((p[:, 2] - 7.916) / 5, 0, 1)); load(T['back'], [0, -couple, 0], lambda p: np.clip((12.916 - p[:, 2]) / 5, 0, 1))
    load(T['floor'], [0, 0, -PRESS], lambda p: np.clip(.5 + (p[:, 1] - mid(p)) / 3.2, 0, 1))
    for x, (fy, fz) in zip(XS, NOTCH):
        load(T['cap'][np.abs(N[T['cap'][:, 0], 0] - x) < 1.2], [0, fy, -fz], lambda p: np.clip((p[:, 2] - 8.4) / 2, 0, 1))
    foot = np.unique(T['foot']); U = move(N[foot][:, :2]); w = woods.elastic('gaboon_ebony'); used = np.unique(E); path = f'{work}/bridge'
    with open(path + '.inp', 'w') as o:
        o.write('*NODE,NSET=NALL\n' + ''.join(f'{n},{N[n, 0]:.6f},{N[n, 1]:.6f},{N[n, 2]:.6f}\n' for n in used))
        o.write('*ELEMENT,TYPE=C3D10,ELSET=B\n' + ''.join(f'{i + 1},' + ','.join(map(str, r)) + '\n' for i, r in enumerate(E)))
        o.write(B.card('EB', w) + '*ORIENTATION,NAME=O\n1,0,0,0,1,0\n*SOLID SECTION,ELSET=B,MATERIAL=EB,ORIENTATION=O\n*BOUNDARY\n')
        o.write(''.join(f'{n},{k + 1},{k + 1},{u[k]:.8g}\n' for n, u in zip(foot, U) for k in range(3)))
        o.write('*STEP\n*STATIC\n*CLOAD\n' + ''.join(f'{n},{k + 1},{L[n, k]:.8g}\n' for n in used for k in range(3) if abs(L[n, k]) > 1e-9) + '*EL PRINT,ELSET=B,GLOBAL=NO\nS\n*END STEP\n')
    B.ccx(path)
    rows = [[float(q) for q in l.split()[:8]] for l in open(path + '.dat') if len(l.split()) >= 8 and l.split()[0].isdigit()]
    Q = np.array(rows); el, ip, s = Q[:, 0].astype(int) - 1, Q[:, 1].astype(int) - 1, Q[:, 2:]
    g = np.full((4, 4), .1381966); np.fill_diagonal(g, .5854102); c = N[E[:, :4]]
    P = np.einsum('nk,nkj->nj', g[ip], c[el]); vol = np.abs(np.einsum('ij,ij->i', np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), c[:, 3] - c[:, 0]))[el] / 24
    pull = lambda a, b, t: (a + b) / 2 + np.hypot((a - b) / 2, t)                   # largest pull in the plane across the grain
    t = pull(s[:, 1], s[:, 2], s[:, 5]); tree = cKDTree(P)
    near = np.min([np.hypot(np.abs(P[:, 0] - x), np.hypot(P[:, 1] + 298, P[:, 2] - 10.4)) for x in XS], axis=0) < 3.5       # beside a string's edge
    y0 = mid(P); parts = {'saddle slot': (np.abs(P[:, 1] - y0) < 2.6) & (P[:, 2] > 5.5), 'between slot and holes': (P[:, 1] < y0 - 2.6) & (P[:, 1] > -298.5), 'along and behind the holes': P[:, 1] < -298.5, 'in front of the slot': P[:, 1] > y0 + 2.6}
    glue = P[:, 2] < 5
    out = dict(elements=len(E), couple=couple, load=[round(float(q)) for q in L.sum(0)], pull={})
    for k, m in [(k, m & ~near & ~glue) for k, m in parts.items()] + [('beside a string', near), ('at the glue line', glue)]:
        i = np.where(m)[0]; i = i[np.argsort(-t[i])][:6000]; best = 0, None
        for a in i:
            b = tree.query_ball_point(P[a], 1.); v = vol[b] / vol[b].sum(); q = pull(*(v @ s[b][:, j] for j in (1, 2, 5)))
            if q > best[0]: best = float(q), P[a].round(1).tolist()
        out['pull'][k] = dict(MPa=round(best[0], 2), at=best[1], margin_ten_years=round(STRENGTH * YEARS / best[0], 1))
    return out


if __name__ == '__main__':
    a = sys.argv[2:] + ['.8', '480'][len(sys.argv) - 2:]
    print(json.dumps(solve(sys.argv[1], float(a[0]), float(a[1])), indent=1))

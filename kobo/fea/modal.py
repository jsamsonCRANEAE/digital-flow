"""Natural frequencies of the free soundboard, solved here instead of in CalculiX.

A free board has six rigid-body motions at 0 Hz. CalculiX's ARPACK run shifts at 0, where the matrix is singular, and it skipped or
smeared real modes. Here the same 10-node tetrahedra are assembled with numpy and solved with a negative shift, which is always
positive definite. python fea/modal.py <pattern> <wood> <t_mm> [mesh_mm]
"""
import sys, os, json
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.dirname(os.path.abspath(__file__))]
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
import soundboard as F
from game.core import geometry as G, woods


def stiffness(w):
    """6 x 6 elasticity in material axes L, R, T; order xx yy zz xy xz yz; MPa."""
    EL, ER, ET = (w[k] / 1e6 for k in ('E_L', 'E_R', 'E_T'))
    C = np.zeros((6, 6)); C[:3, :3] = np.linalg.inv([[1 / EL, -w['nu_LR'] / EL, -w['nu_LT'] / EL], [-w['nu_LR'] / EL, 1 / ER, -w['nu_RT'] / ER], [-w['nu_LT'] / EL, -w['nu_RT'] / ER, 1 / ET]])
    C[3, 3], C[4, 4], C[5, 5] = w['G_LR'] / 1e6, w['G_LT'] / 1e6, w['G_RT'] / 1e6
    return C


def turn(d):
    """Strain rotation from board axes to material axes, grain along d in the plane of the board."""
    c, s = d; R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]); I = [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]; T = np.zeros((6, 6))
    for a, (i, j) in enumerate(I):
        for b, (k, l) in enumerate(I):
            T[a, b] = (R[i, k] * R[j, l] + (R[i, l] * R[j, k] if k != l else 0)) * (1 if i == j else 2) * (1 if k == l else .5)
    return T


def shapes(L):
    """Values and gradients (with respect to the four corner coordinates) of the quadratic tetrahedron."""
    E = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]                       # Abaqus mid-edge order
    N = np.r_[L * (2 * L - 1), [4 * L[a] * L[b] for a, b in E]]; D = np.zeros((10, 4)); D[range(4), range(4)] = 4 * L - 1
    for k, (a, b) in enumerate(E): D[4 + k, a], D[4 + k, b] = 4 * L[b], 4 * L[a]
    return N, D


def solve(pattern, wood, t, size=7., n=14, dome=0., edge=None, bh=None):
    """dome: radius in mm the plate is arched to. edge: (up-down, sideways) spring along the outline in N/mm per mm, for a plate glued to a rim."""
    if bh: G.BACK_BRACE_H = bh
    X, els = F.make(pattern, t, None, False, size)
    if dome: X[:, 2] += (247.5 ** 2 - X[:, 0] ** 2 - (X[:, 1] + 247.5) ** 2) / (2 * dome)
    used = np.unique(np.concatenate([e[:, 1:].ravel() for e in els.values()])); ix = np.full(len(X), -1); ix[used] = np.arange(len(used)); P = X[used]; nd = 3 * len(used)
    a, b = (5 + 3 * 5 ** .5) / 20, (5 - 5 ** .5) / 20; q4 = [np.where(np.arange(4) == i, a, b) for i in range(4)]
    g1, g2 = .0927352503108912, .3108859192633005; r = .4544962958743506; q14 = [(np.where(np.arange(4) == i, 1 - 3 * g, g), v) for g, v in ((g1, .07349304311636194), (g2, .11268792571801585)) for i in range(4)]
    q14 += [(np.array([r if k in p else .5 - r for k in range(4)]), .04254602077708147) for p in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))]     # exact to degree 5, for the mass
    I, J, K, M = [], [], [], []; braces = G.braces(pattern); mass = 0
    for name, e in els.items():
        c = ix[e[:, 1:]]; w = woods.elastic(wood if name == 'top' else 'sitka_spruce'); d = (0, 1)
        if name != 'top': p0, p1 = map(np.array, braces[int(name[1:])][1:3]); d = (p1 - p0) / np.linalg.norm(p1 - p0)
        T = turn(d); C = T.T @ stiffness(w) @ T; x = P[c]; m = len(c); k = np.zeros((m, 30, 30)); mm = np.zeros((m, 10, 10))
        def jac(D): Jt = np.einsum('ka,mki->mai', D[:, :3] - D[:, 3:], x); return Jt, np.linalg.det(Jt)
        for L in q4:
            _, D = shapes(L); Jt, dj = jac(D); g = np.einsum('mia,ka->mki', np.linalg.inv(Jt), D[:, :3] - D[:, 3:]); B = np.zeros((m, 6, 30))
            for s in range(3): B[:, s, s::3] = g[:, :, s]
            B[:, 3, 0::3], B[:, 3, 1::3] = g[:, :, 1], g[:, :, 0]; B[:, 4, 0::3], B[:, 4, 2::3] = g[:, :, 2], g[:, :, 0]; B[:, 5, 1::3], B[:, 5, 2::3] = g[:, :, 2], g[:, :, 1]
            k += np.einsum('mai,ab,mbj,m->mij', B, C, B, np.abs(dj) / 24, optimize=True)
        for L, v in q14: N, D = shapes(L); _, dj = jac(D); mm += np.einsum('i,j,m->mij', N, N, np.abs(dj) * v / 6 * w['rho'] * 1e-12)
        dof = (3 * c[:, :, None] + np.arange(3)).reshape(m, 30); I.append(np.repeat(dof, 30, 1).ravel()); J.append(np.tile(dof, (1, 30)).ravel()); K.append(k.ravel()); M.append(np.kron(mm, np.eye(3)).ravel()); mass += mm.sum()
    I, J = np.concatenate(I), np.concatenate(J); K = sp.csc_matrix((np.concatenate(K), (I, J)), (nd, nd)); M = sp.csc_matrix((np.concatenate(M), (I, J)), (nd, nd)); K = (K + K.T) / 2
    if edge:                                                                # lump the rim springs on the inner edge of the plate
        o = G.outline(960); flat = P[:, 2] - ((247.5 ** 2 - P[:, 0] ** 2 - (P[:, 1] + 247.5) ** 2) / (2 * dome) if dome else 0); near = np.where(np.abs(flat + t) < .01)[0]
        d = np.min(np.hypot(P[near, None, 0] - o[None, :, 0], P[near, None, 1] - o[None, :, 1]), 1); e = near[d < 1.]; a = np.argsort(np.argmin(np.hypot(P[e, None, 0] - o[None, :, 0], P[e, None, 1] - o[None, :, 1]), 1)); e = e[a]
        q = P[e, :2]; l = (np.hypot(*(np.roll(q, -1, 0) - q).T) + np.hypot(*(q - np.roll(q, 1, 0)).T)) / 2; s = np.zeros(nd)
        s[3 * e + 2] = l * edge[0]; s[3 * e] = s[3 * e + 1] = l * edge[1]; K = K + sp.diags(s)
    lam = sl.eigsh(K, k=n + 6, M=M, sigma=-(2 * np.pi * 25) ** 2, which='LM', return_eigenvectors=False); f = np.sqrt(np.abs(np.sort(lam))) / 2 / np.pi
    if edge: return dict(pattern=pattern, wood=wood, t=t, dome=dome, edge=edge, brace=bh, mesh=size, dof=int(nd), freq=[round(float(v), 1) for v in f[:9]])
    return dict(pattern=pattern, wood=wood, t=t, mesh=size, elements=int(sum(map(len, els.values()))), dof=int(nd), mass_g=round(float(mass) * 1e6, 1), rigid=[round(float(v), 2) for v in f[:6]], freq=[round(float(v), 1) for v in f[6:15]])


if __name__ == '__main__':
    a = sys.argv[1:]; print(json.dumps(solve(a[0], a[1], float(a[2]), float(a[3]) if len(a) > 3 else 7.)))

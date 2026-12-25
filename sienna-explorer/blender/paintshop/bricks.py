"""Fine blocks for the paint shop: solids become 1 cm cells, cells become as few flat faces as possible.

Neighbouring faces of one material that lie in one plane are joined. The single blocks stay visible because the material tints every 1 cm cell from its place, so a flat panel costs two triangles however large it is."""
import sys
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from blocks import BIG, SIDES, blocks, key, unkey

CELL = .01


def outside(k, pad=2):
    """Which cells of empty space can be reached from outside: a grid of truth and its first cell. Closed hollows, like the inside of a sill, are never seen and need no faces"""
    from scipy import ndimage
    c = unkey(k)
    lo = c.min(0) - pad
    full = np.zeros(c.max(0) - lo + pad + 1, bool)
    full[tuple((c - lo).T)] = True
    lab, _ = ndimage.label(~full)
    return lab == lab[0, 0, 0], lo


def merge(cells, cell=CELL):
    """{material: cells} -> {material: (corners n x 4 x 3 in metres, axis and sign of each face)}"""
    full = np.concatenate(list(cells.values()))
    free, lo = outside(full)
    out = {}
    for m, k in cells.items():
        c, Q, D = unkey(k), [], []
        for d, s in enumerate(SIDES):
            n = c + s - lo
            see = free[tuple(n.T)]
            f = c[see]
            if not len(f):
                continue
            a = d // 2
            u, v = [(1, 2), (2, 0), (0, 1)][a]
            f = f[np.lexsort((f[:, u], f[:, v], f[:, a]))]                                       # runs along u
            new = np.r_[True, (np.diff(f[:, a]) != 0) | (np.diff(f[:, v]) != 0) | (np.diff(f[:, u]) != 1)]
            i = np.flatnonzero(new)
            j = np.r_[i[1:], len(f)] - 1
            r = np.stack([f[i, a], f[i, u], f[j, u] + 1, f[i, v]], 1)                             # plane, from, to, row
            r = r[np.lexsort((r[:, 3], r[:, 2], r[:, 1], r[:, 0]))]                               # equal runs in neighbouring rows
            new = np.r_[True, (np.diff(r[:, 0]) != 0) | (np.diff(r[:, 1]) != 0) | (np.diff(r[:, 2]) != 0) | (np.diff(r[:, 3]) != 1)]
            i = np.flatnonzero(new)
            j = np.r_[i[1:], len(r)] - 1
            p = np.zeros((len(i), 4, 3))
            w = r[i, 0] + (s[a] > 0)
            for q, (x, y) in enumerate(((1, 0), (2, 0), (2, 1), (1, 1))):
                p[:, q, a], p[:, q, u], p[:, q, v] = w, r[i, x], r[i, 3] if not y else r[j, 3] + 1
            Q.append(p if s[a] > 0 else p[:, ::-1]), D.append(np.full(len(i), d))
        if Q:
            out[m] = np.concatenate(Q) * cell, np.concatenate(D)
    return out


def triangles(faces):
    """{material: (points, triangles)}"""
    return {m: (q.reshape(-1, 3), (np.arange(len(q))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)) for m, (q, _) in faces.items()}


def bricks(parts, cell=CELL, least=.28, win=(), snap=True):
    """Solids or triangles as blocks: parts is [(material, manifold solid or triangles n x 3 x 3)]"""
    def tri(s):
        if hasattr(s, 'to_mesh'):
            q = s.to_mesh()
            return np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)]
        return np.asarray(s)
    return merge(blocks([(m, tri(s).astype('f8')) for m, s in parts], cell, least, win), cell)

"""The van's bare body in 1 cm blocks, as it goes through the paint shop: shell, doors, hood, hatch and fuel door, without glass, trim or plastics.

Five zones that are finished differently: skin (red), tan (the lower band), inner (frame and engine bay), under (floor and rails) and front (radiator support and wheelhouses, sprayed black at the end). One more shape lies on top: the sealer in the seams, found where
two panels meet. The shapes come from the van model itself (cache/van.raw.glb), so the body is the same one as in the garage."""
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import voxels
from blocks import blocks, unkey
from bricks import CELL, merge

ZONE = dict(paint='skin', paint_in='skin', clad='tan', primer='inner', undercoat='under')
MID = (1.53, 0., .30)                                                                      # the point the line carries: middle of the underside
HANGS = ('door_f_r', 'door_f_l', 'door_s_r', 'door_s_l', 'hood', 'hatch', 'hood_hinges')
ORDER = ('tan', 'skin', 'front', 'inner', 'under')
AROUND = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def panels(path):
    out = defaultdict(list)
    for name, m, t in voxels.meshes(path):
        p = voxels.PART.get(name)
        if p and (voxels.group(p) == 'shell' or name in HANGS) and m in ZONE:
            out[('front' if p in ('rad_support', 'wheelhouses') else ZONE[m], 'side' if name.startswith('side') else name)].append(t.astype('f8') - MID)
    return {k: np.concatenate(v) for k, v in out.items()}


def shift(k, d):
    return k + (d[0] << 42) + (d[1] << 21) + d[2]


def dilate(k):
    return np.unique(np.concatenate([k] + [shift(k, d) for d in AROUND]))


def seams(cells):
    """Sealer: empty blocks that touch two different welded panels, where the seam is long enough to be a seam"""
    from scipy import ndimage
    weld = {n: k for (z, n), k in cells.items() if n not in HANGS and n not in ('fuel_door', 'rockers')}
    L = defaultdict(list)
    for (z, n), k in cells.items():
        if n in weld:
            L[n].append(k)
    full = np.unique(np.concatenate(list(cells.values())))
    ring = np.concatenate([np.setdiff1d(dilate(np.concatenate(v)), full) for v in L.values()])
    k, n = np.unique(ring, return_counts=True)
    k = k[n > 1]
    c = unkey(k)
    lo = c.min(0) - 1
    g = np.zeros(c.max(0) - lo + 2, bool)
    g[tuple((c - lo).T)] = True
    lab, m = ndimage.label(g, np.ones((3, 3, 3)))
    size = np.bincount(lab.ravel())
    return k[size[lab[tuple((c - lo).T)]] > 25]


def build(path):
    """{'body': faces by zone, 'sealer': faces}"""
    P = panels(path)
    cells = blocks([(k, t) for k, t in P.items()], CELL, .28, [k for k in P if k[0] in ('tan', 'skin')])
    cells = {k: v for k, v in cells.items() if len(v)}
    zone = defaultdict(list)
    for (z, n), k in cells.items():
        zone[z].append(k)
    zone = {z: np.unique(np.concatenate(v)) for z, v in zone.items()}
    for i, z in enumerate(ORDER):                                 # one block, one zone
        for y in ORDER[:i]:
            if z in zone and y in zone:
                zone[z] = np.setdiff1d(zone[z], zone[y])
    return dict(body=merge(zone), sealer=merge(dict(sealer=seams(cells))))


if __name__ == '__main__':
    import time
    t = time.time()
    for k, f in build(sys.argv[1]).items():
        print(k, {m: len(q) for m, (q, _) in f.items()}, [np.round(np.concatenate([q for q, _ in f.values()]).reshape(-1, 3).min(0), 2), np.round(np.concatenate([q for q, _ in f.values()]).reshape(-1, 3).max(0), 2)])
    print(round(time.time() - t, 1), 's')

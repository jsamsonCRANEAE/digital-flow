"""Packs the cells of a place (tools/crew/places.gd, pl_bake) into the grid its light is traced through. See scripts/place.gd for the format."""
import sys, glob, struct, numpy as np
from scipy import ndimage as nd
src = sys.argv[1]; C = .25; NX, NZ = 512, 512; O = np.array([-64., -6., -64.]); grey = np.array([.3, .6, .1])
def toned(c): c = c ** 1.72; g = (c @ grey)[:, None]; return g + (c - g) * .86
parts = []
for p in sorted(glob.glob(f'{src}/*.cells')): a = np.fromfile(p, np.float32); parts.append((a[0], a[2:].reshape(-1, 7).astype(float)))
tops = np.fromfile(f'{src}/tops.f32', np.float32).reshape(NZ, NX); high = max([tops.max()] + [a[:, 1].max() for _, a in parts if len(a)]); NY = int(min(160, max(48, np.ceil((high + 1.5 - O[1]) / C / 16) * 16)))
pal = np.zeros((256, 4), np.float32); pal[1] = [.42, .37, .30, 0]; pal[2] = [.10, .24, .30, 0]; used = 3          # 1: the ground where nothing else says so, 2: the sea
def pick(col, em):
    global used
    key = np.concatenate([col, np.clip(em, 0, 2.5)[:, None] * .4], 1); idx = np.zeros(len(col), np.uint8); uniq, inv = np.unique(np.round(key * 22).astype(int), axis=0, return_inverse=True); inv = inv.ravel()
    for i in range(len(uniq)):
        m = inv == i; k = key[m].mean(0); d = ((np.c_[pal[1:used, :3], pal[1:used, 3:] * .4] - k) ** 2).sum(1); j = int(d.argmin()) + 1
        if d[j - 1] > .0035 and used < 256: pal[used] = [*k[:3], k[3] / .4]; j = used; used += 1
        idx[m] = j
    return idx
grid = np.zeros((NZ, NY, NX), np.uint8); ys = O[1] + (np.arange(NY) + 1) * C
for iy in range(NY): grid[:, iy][ys[iy] <= tops + 1e-4] = 1; grid[:, iy][(tops < -.3) & (ys[iy] <= 0.)] = 2
for s, a in parts:
    c = np.floor((a[:, :3] - O) / C).astype(int); ok = ((c >= 0) & (c < [NX, NY, NZ])).all(1); c = c[ok]; a = a[ok]
    if not len(c): continue
    lo = c.min(0); sh = c.max(0) - lo + 1; f = np.ravel_multi_index((c - lo).T, sh); n = np.bincount(f, minlength=sh.prod()); w = [np.bincount(f, v, sh.prod()) / np.maximum(n, 1) for v in (*toned(a[:, 3:6]).T, a[:, 6])]
    q = np.flatnonzero(n >= max(1, (C / s) ** 2 * .42))
    if not len(q): continue
    vol = np.zeros(sh.prod(), np.uint8); vol[q] = pick(np.stack(w[:3], 1)[q], w[3][q]); v = vol.reshape(sh).transpose(2, 1, 0); g = grid[lo[2]:lo[2] + sh[2], lo[1]:lo[1] + sh[1], lo[0]:lo[0] + sh[0]]; g[v > 0] = v[v > 0]
d = np.clip(nd.distance_transform_cdt(grid == 0, metric='chessboard'), 0, 255).astype(np.uint8)
open(f'{src}/place.raw', 'wb').write(struct.pack('<4f3I', *O, C, NX, NY, NZ) + pal.tobytes() + np.stack([grid, d], -1).tobytes()); print(f'place grid: {NX} x {NY} x {NZ}, {(grid > 0).mean() * 100:.1f}% solid, {used} colours')

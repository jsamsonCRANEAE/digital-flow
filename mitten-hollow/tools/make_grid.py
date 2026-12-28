"""Packs the voxel cells dumped by the bake test into the grid the shaders trace rays through."""
import sys, os, glob, numpy as np
from scipy import ndimage as nd
src, out = sys.argv[1], sys.argv[2]
NX, NY, NZ = 512, 128, 512; O = np.array([-64., -4., -70.]); C = .25
grey = np.array([.3, .6, .1])
def toned(c):                      # the same curve the voxel shader applies to vertex colours
    c = c ** 1.72; g = (c @ grey)[:, None]; return g + (c - g) * .86
pal = np.zeros((256, 4), np.float32); pal[1] = [.80, .84, .92, 0]; pal[2] = [.30, .46, .58, 0]
for i, (c, e) in enumerate([((.231, .847, .957), 1.9), ((.933, .114, .949), 1.7)]): pal[3 + i] = [*toned(np.array([c]))[0], e]      # the windows and the TV of your home: their light changes, so nothing else may share it (HouseBuild.PANE, SCREEN)
used = 5
def pick(col, em):                 # nearest palette entry, or a new one while there is room
    global used
    key = np.concatenate([col, np.clip(em, 0, 2.5)[:, None] * .4], 1); idx = np.zeros(len(col), np.uint8)
    uniq, inv = np.unique(np.round(key * 22).astype(int), axis=0, return_inverse=True); inv = inv.ravel()
    for i in range(len(uniq)):
        m = inv == i; k = key[m].mean(0); own = np.abs(np.c_[pal[3:5, :3], pal[3:5, 3:] * .4] - k).max(1) < .02
        if own.any(): idx[m] = 3 + int(own.argmax()); continue
        d = ((np.c_[pal[1:used, :3], pal[1:used, 3:] * .4] - k) ** 2).sum(1); d[2:4] = 9.; j = int(d.argmin()) + 1
        if d[j - 1] > .0035 and used < 256: pal[used] = [*k[:3], k[3] / .4]; j = used; used += 1
        idx[m] = j
    return idx
grid = np.zeros((NZ, NY, NX), np.uint8)
top = np.fromfile(f'{src}/ground.i32', np.int32).reshape(NZ, NX) / 1000.
ice = np.fromfile(f'{src}/ice.u8', np.uint8).reshape(NZ, NX) > 0
ys = O[1] + (np.arange(NY) + 1) * C
for iy in range(NY):               # floor, never ceiling: the traced ground must not poke above the drawn one
    grid[:, iy][ys[iy] <= top + 1e-4] = 1; grid[:, iy][ice & (ys[iy] <= -.42)] = 2
carve = np.array([[-61.25, -2.0, 44.75], [-46.75, 4.75, 56.25]])                # your home, a hole in the hill (House.CARVE)
lo, hi = [((q - O) / C).round().astype(int) for q in carve]; grid[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]] = 0
def stamp(P, col, em, size, need, solid):
    c = np.floor((P - O) / C).astype(int); ok = ((c >= 0) & (c < [NX, NY, NZ])).all(1); c = c[ok]; col = col[ok]; em = em[ok]
    if not len(c): return
    lo = c.min(0); sh = c.max(0) - lo + 1; f = np.ravel_multi_index((c - lo).T, sh); n = np.bincount(f, minlength=sh.prod())
    acc = [np.bincount(f, w, sh.prod()) / np.maximum(n, 1) for w in (*col.T, em)]; hit = n >= need; q = np.flatnonzero(hit)
    if not len(q): return
    ids = pick(np.stack(acc[:3], 1)[q], acc[3][q]); vol = np.zeros(sh.prod(), np.uint8); vol[q] = ids; vol = vol.reshape(sh)
    if solid:
        full = np.stack([nd.binary_fill_holes(vol[:, y] > 0) for y in range(sh[1])], 1); vol[full & (vol == 0)] = np.bincount(ids).argmax()
    g = grid[lo[2]:lo[2] + sh[2], lo[1]:lo[1] + sh[1], lo[0]:lo[0] + sh[0]]; v = vol.transpose(2, 1, 0); g[v > 0] = v[v > 0]
for p in sorted(glob.glob(f'{src}/*.cells')):
    a = np.fromfile(p, np.float32); s, solid = a[0], a[1] > 0; a = a[2:].reshape(-1, 7).astype(float)
    per = (C / s) ** 2; stamp(a[:, :3], toned(a[:, 3:6]), a[:, 6], s, max(1, per * .42), solid)
d = nd.distance_transform_cdt(grid == 0, metric='chessboard'); d = np.clip(d, 0, 255).astype(np.uint8)
raw = np.stack([grid, d], -1).tobytes(); open(f'{src}/grid.raw', 'wb').write(pal.tobytes() + raw)
print(f'grid: {(grid > 0).mean() * 100:.1f}% solid, {used} colours')

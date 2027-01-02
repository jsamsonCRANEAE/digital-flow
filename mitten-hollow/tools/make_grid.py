"""Packs the voxel cells dumped by the bake test into the grid the shaders trace rays through."""
import sys, os, glob, gzip, json, numpy as np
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
carve = np.array([[43.25, -2.0, 50.75], [60.75, 4.75, 57.75]])                   # the railway carriage, another one (Carriage.CARVE)
lo, hi = [((q - O) / C).round().astype(int) for q in carve]; grid[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]] = 0
carve = np.array([[-60.25, 0.0, -67.75], [-47.75, 3.5, -58.25]])                 # the grocer's, a third one (Grocery.CARVE)
lo, hi = [((q - O) / C).round().astype(int) for q in carve]; grid[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]] = 0
def stamp(P, col, em, size, need, solid, grid=grid, dims=(NX, NY, NZ), O=O, C=C):
    c = np.floor((P - O) / C).astype(int); ok = ((c >= 0) & (c < list(dims))).all(1); c = c[ok]; col = col[ok]; em = em[ok]
    if not len(c): return
    lo = c.min(0); sh = c.max(0) - lo + 1; f = np.ravel_multi_index((c - lo).T, sh); n = np.bincount(f, minlength=sh.prod())
    acc = [np.bincount(f, w, sh.prod()) / np.maximum(n, 1) for w in (*col.T, em)]; hit = n >= need; q = np.flatnonzero(hit)
    if not len(q): return
    ids = pick(np.stack(acc[:3], 1)[q], acc[3][q]); vol = np.zeros(sh.prod(), np.uint8); vol[q] = ids; vol = vol.reshape(sh)
    if solid:
        full = np.stack([nd.binary_fill_holes(vol[:, y] > 0) for y in range(sh[1])], 1); vol[full & (vol == 0)] = np.bincount(ids).argmax()
    g = grid[lo[2]:lo[2] + sh[2], lo[1]:lo[1] + sh[1], lo[0]:lo[0] + sh[0]]; v = vol.transpose(2, 1, 0); g[v > 0] = v[v > 0]
up = []
for p in sorted(glob.glob(f'{src}/*.cells')):
    a = np.fromfile(p, np.float32); s, solid = a[0], a[1] > 0; a = a[2:].reshape(-1, 7).astype(float)
    per = (C / s) ** 2; stamp(a[:, :3], toned(a[:, 3:6]), a[:, 6], s, max(1, per * .42), solid)
    if a[:, 2].min() < -70: up.append((s, solid, a))
# ---- the mountain: half-metre cells in a box that leans with the slope (y is measured from a tilted plane). Straight rays stay straight in it,
# so the same walk from cell to cell works; see rt_trace2 in shaders/rt.gdshaderinc and Peak.
M = gzip.decompress(open(f'{out}/peak.dat', 'rb').read()); n = int.from_bytes(M[:4], 'little'); info = json.loads(M[4:4 + n]); pos = 4 + n; part = {}
for k, size in info['parts']: part[k] = np.frombuffer(M, '<f4', size, pos); pos += size * 4
MX, MY, MZ, MC = 192, 64, 896, .5; MO = np.array([-8., -10., -504.]); lean = info['slope']; plane = lambda z: lean * (-50. - z)
from numpy import floor
hh = part['h'].reshape(info['nz'], info['nx']).astype(float); fx = MO[0] + (np.arange(MX * 2) + .5) * .25; fz = MO[2] + (np.arange(MZ * 2) + .5) * .25
v, u = np.meshgrid((fz + 504) / .8, (fx + 8) / .8, indexing='ij'); gt = np.floor((nd.map_coordinates(hh, [v, u], order=1, mode='nearest') + .09) / .125) * .125
gt = gt.reshape(MZ, 2, MX, 2).min((1, 3)); zc = MO[2] + (np.arange(MZ) + .5) * MC; rel = gt - plane(zc)[:, None] - lean * MC * .5; g2 = np.zeros((MZ, MY, MX), np.uint8)
for iy in range(MY): g2[:, iy][MO[1] + (iy + 1) * MC <= rel + 1e-4] = 1
def leaned(P): P = P.copy(); P[:, 1] -= plane(P[:, 2]); return P
green = pick(toned(np.array([[.235, .42, .33], [.36, .25, .2], [.72, .78, .84]])), np.zeros(3))
for x, z, s, turn, dice in part['trees'].reshape(-1, 5): # pines as four tiers of cells, a little snow on each
    gy = nd.map_coordinates(hh, [[(z + 504) / .8], [(x + 8) / .8]], order=1, mode='nearest')[0]; b = gy - plane(z); i, k = (x - MO[0]) / MC, (z - MO[2]) / MC; wide = 1.28 * s / MC
    for y in np.arange(.25, 4.9 * s, MC):
        iy = int((b + y - MO[1]) / MC); t = y / (4.9 * s); rad = .5 if t < .13 else wide * (1.06 - t) * (1.0 + .22 * (((t * 4.4) % 1) < .45)); col = green[1] if t < .13 else green[0]
        if not 0 <= iy < MY: continue
        a0, a1, c0, c1 = int(max(0, i - rad - 1)), int(min(MX, i + rad + 2)), int(max(0, k - rad - 1)), int(min(MZ, k + rad + 2))
        if a1 <= a0 or c1 <= c0: continue
        zz, xx = np.mgrid[c0:c1, a0:a1]; m = (xx + .5 - i) ** 2 + (zz + .5 - k) ** 2 <= rad * rad; q = g2[c0:c1, iy, a0:a1]; q[m & (q == 0)] = col
for s, solid, a in up: per = (MC / s) ** 2; stamp(leaned(a[:, :3]), toned(a[:, 3:6]), a[:, 6], s, max(1, per * .30), False, g2, (MX, MY, MZ), MO, MC)
d2 = np.clip(nd.distance_transform_cdt(g2 == 0, metric='chessboard'), 0, 255).astype(np.uint8); open(f'{src}/grid2.raw', 'wb').write(np.stack([g2, d2], -1).tobytes()); print(f'mountain grid: {(g2 > 0).mean() * 100:.1f}% solid')
d = nd.distance_transform_cdt(grid == 0, metric='chessboard'); d = np.clip(d, 0, 255).astype(np.uint8)
raw = np.stack([grid, d], -1).tobytes(); open(f'{src}/grid.raw', 'wb').write(pal.tobytes() + raw)
print(f'grid: {(grid > 0).mean() * 100:.1f}% solid, {used} colours')

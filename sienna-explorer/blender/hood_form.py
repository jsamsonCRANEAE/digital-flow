"""The hood's own shape: a raised middle between two creases, which run from the corners at the windshield to the steps beside the grille. The smooth body of skin.py does not have them.

rise(x, y) says how far the hood stands above that body. It is nothing along the hood's edge, so fenders, lamps and grille keep their places. Given are the lines in data/body_shape.json
('hood'): the crease, measured on both sides of the van, and the outer edge of the narrow band that falls away from it. Between them the sheet is bent as little as possible."""
import numpy as np
from scipy.interpolate import PchipInterpolator, RectBivariateSpline, UnivariateSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix, vstack
from scipy.sparse.linalg import spsolve
import skin

STEP = .004
CROWN = .008                                                    # the middle stands this much above the creases: so it comes out where both are measured, x -.4 to -.3, and so it is carried on to the front


def above(x, y):
    """Height of the smooth body over a point of the plan"""
    lo, hi = np.full(x.shape, .70), np.full(x.shape, 1.25)
    for _ in range(24):
        m = (lo + hi) / 2
        k = skin.FIELD['b'](x, y, m) < 0
        lo, hi = np.where(k, m, lo), np.where(k, hi, m)
    return (lo + hi) / 2


def lines(notch):
    """Crease and outer edge as functions of x: y and height. notch: where the crease meets the front edge"""
    r, o = np.array(skin.SHAPE['hood']['ridge']), np.array(sorted(skin.SHAPE['hood']['outer']))
    back = np.array([(x, y, above(np.array([x]), np.array([y]))[0] + up) for x, y, up in ((-.10, .584, .0090), (0, .586, .0055), (.10, .588, .0015))])
    r = np.vstack([[notch], r[r[:, 0] > notch[0] + .003], back])
    w = np.r_[20., np.ones(len(r) - 1)]
    ry, rz = [UnivariateSpline(r[:, 0], r[:, k], w=w, k=3, s=len(r) * .0009**2) for k in (1, 2)]          # freed of a tremble of less than a millimeter
    w = np.array([(notch[0], .020), (-.745, .029), (-.735, .035), *[(x, y - float(ry(x))) for x, y, _ in o if x > -.70], (-.10, .0090), (.0, .0085), (.10, .0080)])
    d = np.array([(notch[0], .0), (-.745, .013), (-.735, .0205), *[(x, float(rz(x)) - z) for x, _, z in o if x > -.70], (-.10, .0060), (.0, .0040), (.10, .0010)])
    wy, dz = PchipInterpolator(*w[np.argsort(w[:, 0])].T), PchipInterpolator(*d[np.argsort(d[:, 0])].T)
    return ry, rz, lambda x: ry(x) + wy(x), lambda x: rz(x) - dz(x)


def table(inside, notch):
    """inside(x, y): is a point of the plan within the hood's outline"""
    gx, gy = np.arange(-.812, .172, STEP), np.arange(0, .800, STEP)
    X, Y = np.meshgrid(gx, gy, indexing='ij')
    n = X.size
    free = inside(X, Y)
    Z = np.where(free, above(X, Y), 0)
    ry, rz, oy, oz = lines(notch)
    sx = np.clip(gx, notch[0], .10)
    D1, D2 = Y - ry(sx)[:, None], Y - oy(sx)[:, None]                             # distance to the two edges across the van
    side = (D1 > 0).astype(int) + (D2 > 0)                                         # 0 the middle, 1 the band, 2 the shoulder
    live = (gx > notch[0]) & (gx < .10)
    I = np.arange(n).reshape(X.shape)
    A, b = [], []

    def row(idx, c, w):
        k = np.arange(len(idx[0]))
        A.append(coo_matrix((np.concatenate([np.full(len(k), q) * w for q in c]), (np.tile(k, len(idx)), np.concatenate(idx))), shape=(len(k), n)))
        b.append(np.zeros(len(k)))
    s = np.where(live[:, None], side, 0)
    for i0, i1, i2, s0, s2 in ((I[:-2], I[1:-1], I[2:], s[:-2], s[2:]), (I[:, :-2], I[:, 1:-1], I[:, 2:], s[:, :-2], s[:, 2:])):
        row([i0.ravel(), i1.ravel(), i2.ravel()], (1, -2, 1), np.where(s0 == s2, 1., .03).ravel())                    # the sheet may fold only along the two edges
    c = [I[:-1, :-1], I[1:, :-1], I[:-1, 1:], I[1:, 1:]]
    row([q.ravel() for q in c], (1, -1, -1, 1), np.where((s[:-1, :-1] == s[1:, 1:]) & (s[1:, :-1] == s[:-1, 1:]), 1., .03).ravel())
    for i0, i1, s0, s1 in ((I[:-1], I[1:], s[:-1], s[1:]), (I[:, :-1], I[:, 1:], s[:, :-1], s[:, 1:])):
        row([i0.ravel(), i1.ravel()], (1, -1), np.where(s0 == s1, STEP / .08, .002).ravel())                              # and it does not bulge by itself
    row([I[:, 0], I[:, 1]], (1, -1), np.full(len(gx), 3.))                             # level across the middle

    def point(x, y, v, w):
        i, j = (x - gx[0]) / STEP, (y - gy[0]) / STEP
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int)
        u, t = i - i0, j - j0
        k = np.arange(len(x))
        A.append(coo_matrix((np.concatenate([(1 - u) * (1 - t), u * (1 - t), (1 - u) * t, u * t]) * w, (np.tile(k, 4), np.concatenate([I[i0, j0], I[i0 + 1, j0], I[i0, j0 + 1], I[i0 + 1, j0 + 1]]))), shape=(len(k), n)))
        b.append(v * w)
    x = np.arange(notch[0] + .003, .10, .002)
    for f, h in ((ry, rz), (oy, oz)):
        ok = inside(x, f(x) + .006)
        point(x[ok], f(x[ok]), (h(x) - above(x, f(x)))[ok], 4.)
    # the middle: an even crown from crease to crease. Along the van it rises softly from the front edge and joins the smooth body behind x -.4
    c = np.arange(-.66, -.40, .02)
    want = (rz(c) + CROWN - above(c, 0 * c)) * (1 - skin._step(c, -.50, -.40))
    front = gx[np.flatnonzero(free[:, 0])[0]] - STEP / 2
    a = np.linspace(front, -.68, 9)
    up = UnivariateSpline(np.r_[a, c, np.linspace(-.38, .14, 14)], np.r_[want[0] * np.sin(np.pi / 2 * (a - front) / (-.66 - front)), want, np.zeros(14)], k=4, s=36 * .0005**2)
    # where it ends at the side: at the crease, and ahead of that at the hood's own edge
    ys = np.where(gx > notch[0], ry(sx), np.where(free, gy, 0).max(1) + STEP / 2)
    zs = np.where(gx > notch[0], rz(sx), above(gx, ys))
    m = free & (s == 0) & (X < .10) & (Y < ys[:, None] - .004)
    x, y, i = X[m], Y[m], np.nonzero(m)[0]
    top = above(x, np.zeros(len(x))) + up(x)
    point(x, y, top - (top - zs[i]) * np.clip(y / ys[i], 0, 1)**2.3 - above(x, y), .25)
    M, v = vstack(A).tocsr(), np.concatenate(b)
    q = np.flatnonzero(free.ravel())
    M = M[:, q]                                                                       # everything outside stays where it is
    d = np.zeros(n)
    d[q] = spsolve((M.T @ M).tocsc(), M.T @ v)
    d = d.reshape(X.shape)
    # away from the creases every tremble goes: a tenth of a millimeter shows when a lamp mirrors in it
    fold = np.zeros(X.shape, bool)
    fold[:-1] |= s[:-1] != s[1:]
    fold[:, :-1] |= s[:, :-1] != s[:, 1:]
    far = np.minimum(distance_transform_edt(~fold), distance_transform_edt(free) * 1.6) * STEP
    e = np.concatenate([d[:, :0:-1], d], 1)                                         # both halves, so that it stays level across the middle
    n1 = d.shape[1] - 1
    for size in (2.0, 5.0):
        q = gaussian_filter(e, size, mode='nearest')[:, n1:]
        k = skin._step(far, size * STEP * 1.2, size * STEP * 3.0)
        d = d * (1 - k) + q * k
        e = np.concatenate([d[:, :0:-1], d], 1)
    d = gaussian_filter(e, .75, mode='nearest')[:, n1:]
    # along the creases too: smoothed in the direction they run, so that they stay as sharp as they are
    f = RectBivariateSpline(gx, gy, d, kx=1, ky=1)
    q = np.arange(-.070, .0901, .002)
    k = gx[(gx > notch[0]) & (gx < .12)]
    line = ry(np.clip(k, notch[0], .10))
    b = gaussian_filter(f.ev(k[:, None], np.clip(line[:, None] + q, 0, gy[-1])), (4.5, 0), mode='nearest')
    f = RectBivariateSpline(k, q, b, kx=1, ky=1)
    i = (gx > notch[0]) & (gx < .12)
    off = Y[i] - line[:, None]
    w = (1 - skin._step(np.abs(off - .010), .030, .055)) * skin._step(X[i], notch[0] + .004, notch[0] + .030) * skin._step(distance_transform_edt(free)[i] * STEP, .003, .014)
    d[i] = d[i] * (1 - w) + f.ev(X[i], np.clip(off, q[0], q[-1])) * w
    return gx, gy, d


def form(inside, notch):
    gx, gy, d = table(inside, notch)
    f = RectBivariateSpline(gx, gy, d, kx=3, ky=3)
    at = lambda x, y: (np.clip(x, gx[0], gx[-1]), np.clip(np.abs(y), 0, gy[-1]))
    return lambda x, y: f.ev(*at(x, y)), lambda x, y: np.hypot(f.ev(*at(x, y), dx=1), f.ev(*at(x, y), dy=1)), (gx, gy, d)

"""The hood's outer surface, drawn on its own and not as a correction of the smooth body of skin.py.

A pressed hood is calm. The middle is spanned between two profile lines, the one down the center and the crease, with an even arch across: built like that it can bulge, but it cannot have a dent.
The shoulder between crease and fender is the sheet that bends least between its edges and leaves the fender without a break. The creases and the narrow band beside each are measured
(data/body_shape.json, 'hood'); what was seen and what was not is said there. tests/test_hood.py looks for dents."""
import numpy as np
from scipy.interpolate import PchipInterpolator, RectBivariateSpline, UnivariateSpline
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix, vstack
from scipy.sparse.linalg import spsolve
from scipy.optimize import lsq_linear
import skin

STEP = .004
FALL = np.tan(np.radians(38))                                    # the band beside the crease
SEAM = .7613                                                     # height of the seam above the grille panel
CORNER = (.1470, .6900)                                          # the creases run out into the corners at the windshield, as in Toyota's drawing of the hood
CROWN = .0085                                                    # the center stands this much above the crease at the same x, where both were measured (x -.45 to -.30)
Poly = np.polynomial.Polynomial


def above(x, y):
    """Height of the smooth body over a point of the plan"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    shape = x.shape
    x, y = np.atleast_1d(x), np.atleast_1d(y)
    lo, hi = np.full(x.shape, .55), np.full(x.shape, 1.25)
    for _ in range(25):
        m = (lo + hi) / 2
        k = skin.FIELD['b'](x, y, m) < 0
        lo, hi = np.where(k, m, lo), np.where(k, hi, m)
    m = (lo + hi) / 2
    return m if shape else float(m[0])


def inside(x, y, q):
    """Which points lie within a closed outline"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    on = np.zeros(x.shape, bool)
    for a, b in zip(q, np.roll(q, -1, 0)):
        if a[1] != b[1]:
            on ^= ((a[1] > y) != (b[1] > y)) & (x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    return on


def bulging(x, z, w, least=.03, n=7):
    """The best fit to heights z at x among curves that bend downward everywhere, by at least this much (1/m). Their bend is a sum of Bernstein polynomials, none of which may be negative"""
    a, b = float(np.min(x)), float(np.max(x))
    B = []
    for i in range(n + 1):
        p = Poly([1.])
        for k in range(i):
            p = p * Poly([0, 1.]) * ((n - k) / (k + 1))
        for k in range(n - i):
            p = p * Poly([1., -1.])
        B.append(p.integ(2) * (b - a)**2)
    u = (np.asarray(x) - a) / (b - a)
    M = np.column_stack([np.ones(len(u)), u, *[-q(u) for q in B]])
    s = lsq_linear(M * w[:, None], (np.asarray(z) + least * (np.asarray(x) - a)**2 / 2) * w, bounds=(np.r_[-np.inf, -np.inf, np.zeros(n + 1)], np.inf)).x
    q = Poly([s[0], s[1]]) - sum((c * p for c, p in zip(s[2:], B)), Poly([0.]))
    f = lambda x: q((np.asarray(x, float) - a) / (b - a)) - least * (np.asarray(x, float) - a)**2 / 2
    f.start = a
    f.slope = lambda x: q.deriv()((x - a) / (b - a)) / (b - a) - least * (x - a)
    f.off = float(np.abs(f(x) - z)[w > .2].max())
    return f


class Crease:
    """y and z of the crease as functions of x, one curve from the windshield corner to the seam above the grille"""
    def __init__(f):
        c = np.array(skin.SHAPE['hood']['crease'])[::-1]
        f.x0, f.x1 = c[0, 0], CORNER[0]
        m = c[c[:, 0] > -.69]
        zc = above(*CORNER)
        r = np.array([-.10, 0., .08])                                               # behind the measured part it settles into the body
        f.rear = Poly.fit(np.r_[m[:, 0], CORNER[0]], np.r_[m[:, 1], CORNER[1]], 4, w=np.r_[np.ones(len(m)), 4.])
        f.rearz = bulging(np.r_[m[:, 0], r, CORNER[0]], np.r_[m[:, 2], above(r, f.rear(r)) + (.0055, .0025, .0008), zc], np.r_[np.ones(len(m)), .05, .05, .05, 4.])
        h = c[c[:, 0] < -.62]
        f.tip, f.tipz = PchipInterpolator(h[:, 0], h[:, 1]), PchipInterpolator(h[:, 0], h[:, 2])
        f.off = max(np.abs(f.rear(m[:, 0]) - m[:, 1]).max(), np.abs(f.rearz(m[:, 0]) - m[:, 2]).max())

    def mix(f, x, a, b):
        x = np.asarray(x, float)
        k = skin._step(x, -.685, -.630)
        return np.where(x < -.63, a(np.clip(x, f.x0, -.622)), 0) * (1 - k) + b(np.maximum(x, -.70)) * k

    y = lambda f, x: f.mix(x, f.tip, f.rear)
    z = lambda f, x: f.mix(x, f.tipz, f.rearz)


class Middle:
    """The middle between the creases: for a point of the plan, u says how far across it lies (0 center, 1 crease) and v how far back (0 front edge, 1 windshield)"""
    def __init__(f, edge, rear):
        f.c = Crease()
        front = edge[0, 0]
        # down the center: as measured behind x -.36, before that CROWN above the crease, then rolling down to the front edge
        # (close to the windshield the smooth body already bends up to the glass; a hood does not, so only its end counts there)
        a, b = np.arange(-.36, -.10, .02), np.arange(-.64, -.44, .02)
        f.mid = bulging(np.r_[front, b, a, rear], np.r_[above(front, 0.), f.c.z(b) + CROWN, above(a, 0 * a), above(rear, 0.)], np.r_[10., np.ones(len(b) + len(a)), 4.])
        f.x0, f.r0 = front, rear
        f.half = float(f.c.y(f.c.x0))
        # the front edge in the plan and its height, from the center to the end of the crease
        e = edge[(edge[:, 1] < .372) & (edge[:, 0] < -.60)]
        u, x = np.r_[e[:, 1] / f.half, 1.], np.r_[e[:, 0], f.c.x0]
        w = np.r_[4., np.ones(len(e) - 1), 4.]
        q = np.linalg.lstsq(np.column_stack([u**0, u**2, u**4]) * w[:, None], x * w, rcond=None)[0]
        f.fx = lambda u: q[0] + q[1] * u**2 + q[2] * u**4
        k = np.array([0, .25, .50, .70, .85])
        z = above(np.interp(k * f.half, e[:, 1], e[:, 0]), k * f.half)
        f.fz = PchipInterpolator(np.r_[-1, -.955, -k[:0:-1], k, .955, 1], np.r_[f.c.z(f.c.x0), .7725, z[:0:-1], z, .7725, f.c.z(f.c.x0)])

    def uv(f, x, y):
        x, y = np.asarray(x, float), np.abs(np.asarray(y, float))
        v = np.clip((x - f.x0) / (f.r0 - f.x0), -.05, 1.1)
        for _ in range(80):
            u = np.minimum(y / f.c.y(np.clip(f.c.x0 + v * (f.c.x1 - f.c.x0), f.c.x0, f.c.x1)), 1.15)
            k = u * u
            a, b = f.fx(np.minimum(u, 1.)), f.r0 * (1 - k) + f.c.x1 * k
            v = .5 * v + .5 * np.clip((x - a) / (b - a), -.05, 1.1)
        return u, v

    def height(f, x, y):
        u, v = f.uv(x, y)
        k = u * u
        xa, xb = f.x0 + v * (f.r0 - f.x0), f.c.x0 + v * (f.c.x1 - f.c.x0)
        za = f.mid(np.maximum(xa, f.x0)) + np.minimum(xa - f.x0, 0) * f.mid.slope(f.x0)
        zb = f.c.z(np.clip(xb, f.c.x0, f.c.x1)) + np.minimum(xb - f.c.x0, 0) * 2.
        w = np.minimum(u, 1.)
        rest = f.fz(w) - (f.mid(f.x0) * (1 - w * w) + f.c.z(f.c.x0) * w * w)                   # a few millimeters, let out over the first 20 cm
        return za * (1 - k) + zb * k + rest * np.clip(1 - np.maximum(v, 0) / .22, 0, 1)**3


def band(c):
    """The narrow band beside the crease, from the seam above the grille to the windshield: points of the crease and of the outer edge in the plan, and the outer edge's heights"""
    m = np.array(skin.SHAPE['hood']['outer'])
    x = np.concatenate([c.x0 + np.linspace(0, 1, 60)**1.6 * (-.64 - c.x0), np.arange(-.637, CORNER[0], .003)])
    p = np.column_stack([x, c.y(x)])
    # behind the measured part it narrows a little and stays, and its drop runs out at the windshield
    xb = np.arange(m[-1, 0] + .02, CORNER[0], .01)
    q = np.column_stack([xb, c.y(xb)])
    t = np.column_stack([np.gradient(q[:, 0]), np.gradient(q[:, 1])])
    n = np.column_stack([-t[:, 1], t[:, 0]]) / np.linalg.norm(t, axis=1)[:, None]
    last = np.min(np.hypot(c.y(np.arange(-.4, -.2, .001)) - m[-1, 1], np.arange(-.4, -.2, .001) - m[-1, 0]))
    wide = last + (.0082 - last) * skin._step(xb, m[-1, 0], -.05)
    b = q + n * wide[:, None]
    z = c.z(xb) - wide * FALL * (1 - skin._step(xb, -.05, CORNER[0]))
    o = np.vstack([m, np.column_stack([b, z])])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o[:, :2], axis=0), axis=1))]
    f = [UnivariateSpline(s, v, k=4, s=len(s) * e**2) for v, e in zip(o.T, (.0004, .0004, .0009))]
    o = np.column_stack([g(np.linspace(0, s[-1], 260)) for g in f])
    return p, o


def table(edge, lamp):
    """Heights on a grid. edge: outline of the hood in the plan, passenger half, from the middle of the front edge round to the middle of the rear edge; lamp: upper edge of the headlight (x, y, z)"""
    gx, gy = np.arange(-.840, .200, STEP), np.arange(0, .820, STEP)
    X, Y = np.meshgrid(gx, gy, indexing='ij')
    n = X.size
    e = np.array(edge, float)
    f = Middle(e, e[-1, 0])
    p, o = band(f.c)
    far = lambda q: np.vstack([q, [[.30, q[-1, 1]], [.30, -.1], [-.90, -.1], [-.90, q[0, 1]]]])
    s = np.where(inside(X, Y, far(p)), 0, np.where(inside(X, Y, far(o[:, :2])), 1, 2))
    I = np.arange(n).reshape(X.shape)
    A, b = [], []
    melt = np.clip((X - .02) / .13, 0, 1)**2                                         # close to the windshield the folds melt into the surface

    def row(cells, c, w=1.):
        """Sum of c times height over neighboring cells, wanted zero. Rows across an edge count little, for there the sheet may fold"""
        nx, ny = X.shape
        mx, my = max(a[0] for a in cells), max(a[1] for a in cells)
        r = [I[a[0]: nx - mx + a[0], a[1]: ny - my + a[1]].ravel() for a in cells]
        g = np.array([s.ravel()[q] for q in r])
        lo, hi = g.min(0), g.max(0)
        wt = w * np.where(lo == hi, 1., .01 + .99 * melt.ravel()[r[0]])
        k = np.arange(len(r[0]))
        A.append(coo_matrix((np.concatenate([q * wt for q in c]), (np.tile(k, len(r)), np.concatenate(r))), shape=(len(k), n)))
        b.append(np.zeros(len(k)))
    row([(0, 0), (1, 0), (2, 0)], (1, -2, 1))
    row([(0, 0), (0, 1), (0, 2)], (1, -2, 1))
    row([(0, 0), (1, 0), (0, 1), (1, 1)], (1, -1, -1, 1), 2**.5)
    row([(0, 0), (1, 0), (2, 0), (3, 0)], (-1, 3, -3, 1), 3.)
    row([(0, 0), (0, 1), (0, 2), (0, 3)], (-1, 3, -3, 1), 3.)

    def weights(x, y):
        i, j = (np.asarray(x) - gx[0]) / STEP, (np.asarray(y) - gy[0]) / STEP
        i0, j0 = np.floor(i).astype(int), np.floor(j).astype(int)
        u, t = i - i0, j - j0
        return np.array([(1 - u) * (1 - t), u * (1 - t), (1 - u) * t, u * t]), np.array([I[i0, j0], I[i0 + 1, j0], I[i0, j0 + 1], I[i0 + 1, j0 + 1]])

    def point(x, y, v, w):
        c, i = weights(x, y)
        k = np.arange(len(x))
        A.append(coo_matrix(((c * w).ravel(), (np.tile(k, 4), i.ravel())), shape=(len(k), n)))
        b.append(v * w * np.ones(len(k)))
    # the middle is known
    m = (s == 0) & (X > -.835) & (X < .160)
    point(X[m], Y[m], f.height(X[m], Y[m]), 1.)
    x = p[:, 0]
    zc = f.c.z(x)
    point(p[:, 0], p[:, 1], zc, 2.)
    # outer edge of the band
    ok = o[:, 0] < .10
    point(o[ok, 0], o[ok, 1], o[ok, 2], 1.)
    # seams: to the fender (level with it as well), to the lamp, and the short one above the grille
    B = gaussian_filter(above(X, Y), 3., mode='nearest')                              # the body without its tremble
    at = RectBivariateSpline(gx, gy, B, kx=3, ky=3)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    t = np.arange(0, L[-1], .003)
    ex, ey = np.interp(t, L, e[:, 0]), np.interp(t, L, e[:, 1])
    side = (ex > -.585) & (ey > .60)
    for k in np.arange(0, .030, .004):
        point(ex[side], ey[side] + k, at.ev(ex[side], ey[side] + k), .35)
    back = (ex > .12) & (ey < .66)
    point(ex[back], ey[back], above(ex[back], ey[back]), .5)
    q = np.array(lamp, float)
    q = q[np.argsort(q[:, 1])]
    q = q[q[:, 2] > SEAM + .001]
    y = np.linspace(f.half + .006, q[0, 1], 30)                                      # the seam above the grille panel, from the end of the crease to the lamp
    k = PchipInterpolator((f.half, (f.half + q[0, 1]) / 2, q[0, 1]), (float(f.c.z(f.c.x0)), SEAM + .0015, q[0, 2]))
    point([skin.front_x(a, k(a)) for a in y], y, k(y), .5)
    k = Poly.fit(q[:, 1], q[:, 2], 4)
    point(q[:, 0], q[:, 1], k(q[:, 1]), .5)
    M, v = vstack(A).tocsr(), np.concatenate(b)
    z = spsolve((M.T @ M).tocsc(), M.T @ v).reshape(X.shape)
    # pressed edges are round: the outer one by some 6 mm, the crease itself more softly, as the photo shows. Along both the steps of the grid are evened out, or the light on them
    # would look like a dotted line; and where the middle rolls down in front it does so calmly
    full = np.concatenate([z[:, :0:-1], z], 1)
    both = lambda a: np.concatenate([a[:, :0:-1], a], 1)
    away = np.min(np.hypot(X[..., None] - p[:, 0], Y[..., None] - p[:, 1]), axis=-1)
    back = skin._step(X, -.70, -.60)
    crest = both(back * np.exp(-(away / .009)**2))
    lip = both(skin._step(-X, .690, .740) * (1 - skin._step(Y, .200, .375)))
    back = both(back)
    blur = lambda a, b: gaussian_filter(full, (a, b), mode='nearest')
    full = blur(1.5, 1.4) * (1 - back) * (1 - lip) + blur(2.6, 2.6) * lip * (1 - back) + back * (blur(3.4, 1.4) * (1 - crest) + blur(3.8, 2.5) * crest)
    return gx, gy, full[:, len(gy) - 1:], s, f


class Form:
    """The surface as a function of the plan, and distances to it"""
    def __init__(f, edge, lamp):
        f.gx, f.gy, f.z, f.side, f.middle = table(edge, lamp)
        g = np.r_[-f.gy[:0:-1], f.gy]
        f.s = RectBivariateSpline(f.gx, g, np.concatenate([f.z[:, :0:-1], f.z], 1), kx=3, ky=3)

    def height(f, x, y):
        return f.s.ev(x, y)

    def front(f, y, z):
        """Where in the plan the sheet passes the height z on its way down to the front edge"""
        x = np.linspace(-.815, -.69, 1251)
        return float(x[np.argmax(f.s.ev(x, np.full(1251, y)) > z)])

    def distance(f, p):
        """How far a point lies above the sheet, measured straight across it"""
        a, b = f.s.ev(p[:, 0], p[:, 1], dx=1), f.s.ev(p[:, 0], p[:, 1], dy=1)
        return (p[:, 2] - f.s.ev(p[:, 0], p[:, 1])) / np.sqrt(1 + a * a + b * b)

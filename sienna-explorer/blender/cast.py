"""Cast, forged and moulded shapes: rounded primitives that melt into each other the way metal does in a mould.

    from cast import *
    body = join(sbox((0, 0, .05), (.10, .08, .10), .008), scyl((0, 0, .1), (0, 0, .14), .03), k=.010)      # k = fillet radius
    body = cut(body, scyl((0, 0, .02), (0, 0, .2), .02), k=.002)
    solid = cast(body, h=.002)                                                                             # a Manifold, like geo.py makes
    solid -= cyl((0, 0, .138), (0, 0, .2), .05)                                                            # machine the face with a sharp edge

Units are metres. Each shape is a signed distance field, so fillets are free: join() for bosses and ribs, cut() for pockets and cores.
Use cast() for the rough shape, then ordinary geo.py solids for machined faces, bores and threads, which should stay sharp."""
import hashlib, os, types
import numpy as np
from skimage.measure import marching_cubes
from geo import V, catmull, frame, solid

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'cast')


class SD:
    """A distance field and the box it lives in."""
    def __init__(s, f, lo, hi):
        s.f, s.lo, s.hi = f, np.asarray(lo, float), np.asarray(hi, float)

    def __call__(s, p):
        return s.f(p)

    def at(s, p=(0, 0, 0), R=None):
        """Moved copy."""
        R = np.eye(3) if R is None else np.asarray(R, float)
        p = np.asarray(p, float)
        c = np.array([[(s.lo, s.hi)[i][0], (s.lo, s.hi)[j][1], (s.lo, s.hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) @ R.T + p
        return SD(lambda q: s.f((q - p) @ R), c.min(0), c.max(0))


_n = lambda q: np.sqrt(np.einsum('ij,ij->i', q, q))


def sbox(c, size, r=.004, R=None):
    """Rounded box."""
    c, h = np.asarray(c, float), np.asarray(size, float) / 2
    r = min(r, h.min() * .98)
    R_ = np.eye(3) if R is None else np.asarray(R, float)

    def f(p):
        q = np.abs((p - c) @ R_) - (h - r)
        return _n(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r
    e = np.abs(R_) @ h
    return SD(f, c - e, c + e)


def scyl(p0, p1, r, r1=None, e=.0015):
    """Cylinder or cone frustum from p0 to p1 with edges rounded by e."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    d = (p1 - p0) / L
    r1 = r if r1 is None else r1
    k = 1 / np.sqrt(1 + ((r1 - r) / L) ** 2)
    e = min(e, L * .49, max(min(r, r1), 1e-4) * .98)

    def f(p):
        w = p - p0
        t = w @ d
        a = np.sqrt(np.maximum(np.einsum('ij,ij->i', w, w) - t * t, 0))
        x = (a - (r + (r1 - r) * np.clip(t / L, 0, 1))) * k + e
        y = np.maximum(-t, t - L) + e
        return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - e
    m = max(r, r1)
    s = np.sqrt(np.maximum(1 - d * d, 0)) * m
    return SD(f, np.minimum(p0, p1) - s, np.maximum(p0, p1) + s)


def srod(p0, p1, r, r1=None):
    """Round-ended bar, tapered if r1 differs. Good for ribs, arms and struts."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    r1 = r if r1 is None else r1
    d = p1 - p0
    L2 = d @ d

    def f(p):
        t = np.clip((p - p0) @ d / L2, 0, 1)
        return _n(p - p0 - t[:, None] * d) - (r + (r1 - r) * t)
    m = max(r, r1)
    return SD(f, np.minimum(p0, p1) - m, np.maximum(p0, p1) + m)


def sball(c, r):
    c = np.asarray(c, float)
    return SD(lambda p: _n(p - c) - r, c - r, c + r)


def stube(pts, r, sub=6, smooth=True):
    """Pipe along a path. r is one radius or a list spread along it."""
    q = catmull(pts, sub) if smooth else np.asarray(pts, float)
    r = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(r)), r) if hasattr(r, '__len__') else np.full(len(q), float(r))
    a, b = q[:-1], q[1:]

    def f(p):
        out = np.full(len(p), 9.)
        for u, w, ra, rb in zip(a, b, r[:-1], r[1:]):
            d = w - u
            t = np.clip((p - u) @ d / max(d @ d, 1e-12), 0, 1)
            out = np.minimum(out, _n(p - u - t[:, None] * d) - (ra + (rb - ra) * t))
        return out
    return SD(f, q.min(0) - r.max(), q.max(0) + r.max())


def sring(c, d, R, r):
    """Torus about direction d."""
    c, F = np.asarray(c, float), frame(d)

    def f(p):
        q = (p - c) @ F
        return np.hypot(np.hypot(q[:, 0], q[:, 1]) - R, q[:, 2]) - r
    m = np.full(3, R + r)
    return SD(f, c - m, c + m)


def splate(pts, a, b, plane='xz', r=.003, grow=0.):
    """Outline (list of 2D points) extruded from a to b across the plane, edges rounded by r. grow offsets the outline."""
    q = np.asarray(pts, float)
    ax = {'xz': (0, 2, 1), 'xy': (0, 1, 2), 'yz': (1, 2, 0)}[plane]
    a, b = min(a, b), max(a, b)
    r = min(r, (b - a) * .49)

    def f(p):
        u = p[:, ax[:2]]
        d2 = np.full(len(u), 1e9)
        ins = np.zeros(len(u), bool)
        for i in range(len(q)):
            s, t = q[i - 1], q[i]
            e = t - s
            w = u - s
            k = np.clip(w @ e / max(e @ e, 1e-12), 0, 1)
            z = w - k[:, None] * e
            d2 = np.minimum(d2, z[:, 0] ** 2 + z[:, 1] ** 2)
            c1 = (s[1] > u[:, 1]) != (t[1] > u[:, 1])
            with np.errstate(divide='ignore', invalid='ignore'):
                ins ^= c1 & (u[:, 0] < e[0] * (u[:, 1] - s[1]) / (e[1] if e[1] else 1e-12) + s[0])
        x = np.sqrt(d2) * np.where(ins, -1, 1) - grow + r
        y = np.maximum(a - p[:, ax[2]], p[:, ax[2]] - b) + r
        return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r
    lo, hi = np.zeros(3), np.zeros(3)
    lo[list(ax[:2])], hi[list(ax[:2])], lo[ax[2]], hi[ax[2]] = q.min(0) - grow, q.max(0) + grow, a, b
    return SD(f, lo, hi)


def slathe(profile, p=(0, 0, 0), d=(0, 0, 1), r=.0):
    """Revolve a closed (radius, height) outline around d through p, corners rounded by r. For turned and spun shapes that must blend."""
    q = np.asarray(profile, float)
    F, p0 = frame(d), np.asarray(p, float)
    g = splate(q, -1, 1, 'xy', 0., -r)

    def f(p):
        w = (p - p0) @ F
        u = np.column_stack([np.hypot(w[:, 0], w[:, 1]), w[:, 2], np.zeros(len(w))])
        return g(u) - r
    R, z0, z1 = q[:, 0].max(), q[:, 1].min(), q[:, 1].max()
    c = np.array([[x, y, z] for x in (-R, R) for y in (-R, R) for z in (z0, z1)]) @ F.T + p0
    return SD(f, c.min(0), c.max(0))


def _flat(a):
    out = []
    for x in a:
        out += _flat(x) if isinstance(x, (list, tuple)) else [x]
    return out


def join(*a, k=.006):
    """Union with fillets of about k. Shapes are added in order. k=0 gives a hard seam."""
    a = _flat(a)

    def f(p):
        d = a[0](p)
        for s in a[1:]:
            near = np.all((p > s.lo - 3 * k - .02) & (p < s.hi + 3 * k + .02), 1)          # far shapes cannot matter
            if not near.any():
                far = np.maximum(s.lo - p, p - s.hi).max(1)
                d = np.minimum(d, np.maximum(far, .01))
                continue
            e = np.maximum(np.maximum(s.lo - p, p - s.hi).max(1), .01)
            e[near] = s(p[near])
            if k > 0:
                h = np.maximum(k - np.abs(d - e), 0) / k
                d = np.minimum(d, e) - h * h * k / 4
            else:
                d = np.minimum(d, e)
        return d
    return SD(f, np.min([s.lo for s in a], 0) - k / 4, np.max([s.hi for s in a], 0) + k / 4)


def cut(s, *b, k=.002):
    """Take shapes away, rounding the new edges by about k."""
    b = _flat(b)

    def f(p):
        d = s(p)
        for q in b:
            e = -q(p)
            if k > 0:
                h = np.maximum(k - np.abs(d - e), 0) / k
                d = np.maximum(d, e) + h * h * k / 4
            else:
                d = np.maximum(d, e)
        return d
    return SD(f, s.lo, s.hi)


def meet(s, *b, k=.002):
    """Keep only what is inside every shape."""
    b = _flat(b)

    def f(p):
        d = s(p)
        for q in b:
            e = q(p)
            h = np.maximum(k - np.abs(d - e), 0) / k if k > 0 else 0
            d = np.maximum(d, e) + h * h * k / 4
        return d
    return SD(f, np.max([s.lo] + [q.lo for q in b], 0), np.min([s.hi] + [q.hi for q in b], 0))


def shell(s, t):
    """Hollow it: keep a wall t thick inside the surface."""
    return SD(lambda p: (lambda d: np.maximum(d, -d - t))(s(p)), s.lo, s.hi)


def grow(s, t):
    return SD(lambda p: s(p) - t, s.lo - t, s.hi + t)


def flip(s):
    """Mirror across the van's centre plane."""
    m = np.array([1, -1, 1.])
    return SD(lambda p: s(p * m), np.array([s.lo[0], -s.hi[1], s.lo[2]]), np.array([s.hi[0], -s.lo[1], s.hi[2]]))


def _sig(x, seen):
    """What a field is made of (code, numbers, inner shapes), so that any edit, however small, gets a fresh mesh instead of an old cached one."""
    if isinstance(x, (float, np.floating)):
        return round(float(x), 9)
    if isinstance(x, np.ndarray):
        return hashlib.sha1(repr(x.shape).encode() + (np.round(x, 9) + 0.).tobytes()).hexdigest() if x.dtype != object else [_sig(q, seen) for q in x.ravel()]
    if isinstance(x, (list, tuple)):
        return [_sig(q, seen) for q in x]
    if not isinstance(x, (SD, types.FunctionType, types.CodeType)):
        return x if isinstance(x, (int, str, bool, bytes, type(None))) else type(x).__name__
    if id(x) in seen:
        return seen[id(x)]
    seen[id(x)] = len(seen)
    if isinstance(x, SD):
        r = ['SD', _sig(x.f, seen), _sig(x.lo, seen), _sig(x.hi, seen)]
    elif isinstance(x, types.CodeType):
        r = [x.co_code.hex(), x.co_names, [_sig(c, seen) for c in x.co_consts]]
    else:
        g = [_sig(x.__globals__[n], seen) for n in x.__code__.co_names if n in x.__globals__]
        r = [_sig(x.__code__, seen), _sig(x.__defaults__ or (), seen), [_sig(c.cell_contents, seen) for c in x.__closure__ or ()], g]
    seen[id(x)] = hashlib.sha1(repr(r).encode()).hexdigest()[:20]
    return seen[id(x)]


def cast(s, h=.002, tol=None):
    """Mesh a field at grid size h. Result is cached on disk, so rebuilding an unchanged shape is quick. tol: how far simplifying may move the surface (default a fifth of h)."""
    tol = h * .2 if tol is None else tol
    B = 8
    lo = s.lo - 2.5 * h
    n = np.ceil((s.hi - lo + 2.5 * h) / (h * B)).astype(int)
    assert np.prod(n) * B ** 3 < 9e7, f'cast grid too fine: {n * B}. Use a larger h.'
    ax = [lo[i] + (np.arange(n[i]) * B + (B - 1) / 2) * h for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    co = s(G)
    key = hashlib.sha1(repr((_sig(s, {}), round(h, 7), round(tol, 7))).encode()).hexdigest()[:16]
    path = os.path.join(_DIR, key + '.npz')
    if os.path.exists(path):
        m = np.load(path)
        return solid(m['v'], m['t'])
    near = np.abs(co) < h * B * .5 * 1.7321 * 1.25 + h
    off = np.stack(np.meshgrid(*[(np.arange(B) - (B - 1) / 2) * h] * 3, indexing='ij'), -1).reshape(-1, 3)
    vol = np.repeat(co[:, None], B ** 3, 1).astype('f4')
    I = np.nonzero(near)[0]
    for i in range(0, len(I), 800):
        j = I[i:i + 800]
        vol[j] = s((G[j][:, None] + off[None]).reshape(-1, 3)).reshape(len(j), -1)
    vol = vol.reshape(*n, B, B, B).transpose(0, 3, 1, 4, 2, 5).reshape(*(n * B))
    v, t, _, _ = marching_cubes(vol, 0.)
    v = v * h + lo
    for _ in range(2):                                             # settle every vertex on the true surface
        g = np.column_stack([s(v + e) - s(v - e) for e in np.eye(3) * h * .25]) / (h * .5)
        v = v - np.clip(s(v), -h * .5, h * .5)[:, None] * g / np.maximum(np.einsum('ij,ij->i', g, g), .25)[:, None]
    m = solid(v, t)
    if m.volume() < 0:
        m = solid(v, t[:, ::-1])
    m = m.simplify(tol)
    big = m.volume()
    m = type(m).batch_boolean([q for q in m.decompose() if q.volume() > big * 1e-4], __import__('manifold3d').OpType.Add)      # drop crumbs
    q = m.to_mesh()
    os.makedirs(_DIR, exist_ok=True)
    tmp = f'{path}.{os.getpid()}.npz'
    np.savez(tmp, v=np.asarray(q.vert_properties)[:, :3], t=np.asarray(q.tri_verts))
    os.replace(tmp, path)
    m = np.load(path)
    return solid(m['v'], m['t'])

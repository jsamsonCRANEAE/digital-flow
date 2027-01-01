"""The van's outer skin as a smooth implicit surface, cut into panels along shut lines.

Its numbers are in data/body_shape.json. They were fitted to three photographs of 2001 to 2003 vans: the cameras were recovered from
features that show in two pictures (or on both sides of one picture), with the published wheelbase as the only scale. The surface meets
the measured points within about 4 mm and the outlines against the background within about 5 mm, on average; it was kept a little
off the points where following them would make waves, which paint shows at once. Check: a license plate,
12 by 6 inches (305 by 152 mm), comes out of the same cameras as 303 by 156 mm."""
import hashlib
import json
import os
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, RectBivariateSpline, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from geo import *

LENGTH, WIDTH, HEIGHT, WHEELBASE = 4.930, 1.865, 1.710, 2.900
FRONT = -0.940
REAR = FRONT + LENGTH
SHAPE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'body_shape.json')))
LINES = {k: [tuple(q) for q in v] for k, v in SHAPE['lines'].items()}          # shut lines, windows and lamps, traced in the same photos and laid on this surface
ARCH = [(.004, .330, .404), (2.904, .330, .410)]                               # wheel openings: x, z, radius
WS_HALF = [(0, 1.1310), (.35, 1.1285), (.60, 1.1290), (.68, 1.1315), (.735, 1.1370), (.756, 1.1520), (.763, 1.185), (.758, 1.240), (.744, 1.310), (.722, 1.380), (.695, 1.448), (.664, 1.510),
           (.640, 1.545), (.610, 1.567), (.550, 1.580), (.40, 1.589), (.20, 1.594), (0, 1.596)]      # windshield outline: half width, height




def _side_field():
    """Signed distance to the outline on the center line, without the bumpers, on a fine grid. The outline is a few long calm curves for hood, windshield, roof and back, joined by round corners."""
    x, z = np.arange(-1.3, 4.45, .005), np.arange(-.1, 2.0, .005)
    q = np.array(SHAPE['skin']['side'] + SHAPE['skin']['side'][:1], float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    p = CubicSpline(s, q, bc_type='periodic')(np.arange(0, s[-1], .004))
    X, Z = np.meshgrid(x, z, indexing='ij')
    q = np.column_stack([X.ravel(), Z.ravel()])
    d, k = cKDTree(p).query(q)
    n = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n /= np.hypot(*n.T)[:, None]
    e = q - p[k]
    d = np.where(d < .02, np.abs(e[:, 0] * n[k, 1] - e[:, 1] * n[k, 0]), d)
    ins = np.zeros(len(q), bool)
    for a, b in zip(p, np.roll(p, -1, 0)):
        i = np.nonzero((a[1] > q[:, 1]) != (b[1] > q[:, 1]))[0]
        ins[i] ^= q[i, 0] < (b[0] - a[0]) * (q[i, 1] - a[1]) / (b[1] - a[1]) + a[0]
    return x, z, spline_filter(gaussian_filter(np.where(ins, -d, d).reshape(X.shape), 2.5), order=3)


_x, _z, _d = _side_field()
_P = {k: np.array(v) for k, v in SHAPE['skin'].items()}
_N = dict(s2=(_s := (-.85, -.45, -.05, .35, .8, 1.6, 2.6, 3.2, 3.8)), s4=_s, c2=(_c := (-.85, -.4, .1, .6, 1.2, 2.2, 3.2, 3.8)), c4=_c, kb=(-.85, -.45, 0, .6, 1.4, 2.4, 3.2, 3.8))
_sp = {k: CubicSpline(_N[k], _P[k], bc_type='natural') for k in _N}
_on = lambda k, x: _sp[k](np.clip(x, _N[k][0], _N[k][-1]))
_sh = {k: np.array(v) for k, v in SHAPE['shoulder'].items() if k != 'about'}
_past = lambda x: np.clip(x, _sh['step'][0, 0], _sh['step'][-1, 0])
_SH = {**{k: (lambda x, f=PchipInterpolator(_sh['step'][:, 0], _sh['step'][:, i]): f(_past(x))) for i, k in ((1, 'y'), (2, 'drop'), (3, 'wide'))}, **{k: PchipInterpolator(*_sh[k].T) for k in ('bow', 'round', 'slim')}}
_WX = (-.95, -.80, -.65, -.50, -.30, 0, .45, 1.0, 1.6, 2.2, 2.7, 3.05, 3.3, 3.5, 3.7, 3.9)
_WZ = (.15, .25, .35, .47, .60, .75, .88, 1.0, 1.12, 1.25, 1.40, 1.55, 1.70)
_wide = RectBivariateSpline(_WX, _WZ, _P['width'], kx=3, ky=3)
_B = {k: {a: np.array(b) if isinstance(b, list) else b for a, b in v.items()} for k, v in SHAPE['bumpers'].items()}
_BZ = dict(f=(.25, .29, .35, .42, .50, .528, .57, .612), r=(.33, .385, .43, .49, .535, .565, .590))
_B = {k: {**v, 'p': CubicSpline(_BZ[k], v['p'], bc_type='natural'), 'q': CubicSpline(_BZ[k], v['q'], bc_type='natural')} for k, v in _B.items()}


def _step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _join(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.maximum(a, b) + h * h * k / 4


def half_width(x, z):
    """Distance of the body side from the middle, with the soft lips round the wheel openings."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    lip = sum(np.exp(-((np.hypot(x - c, z - .334) - r) / .050)**2) for c, r in ((0, .408), (WHEELBASE, .412)))
    return _wide.ev(np.clip(x, _WX[0], _WX[-1]), np.clip(z, _WZ[0], _WZ[-1])) + .010 * lip * _step(z, .22, .40)


def _lift(x):
    """Soft arcs that raise the middle of hood, windshield and front of the roof."""
    h, b = _P['hz'], lambda a, c: (lambda t: 16 * t * t * (1 - t)**2)(np.clip((x - a) / (c - a), 0, 1))
    s = lambda a, c: (x - (a + c) / 2) / (c - a) * 2
    return h[0] * b(-.86, .24) + h[1] * b(-.86, .24) * s(-.86, .24) + h[2] * b(.12, 1.20) + h[3] * b(.12, 1.20) * s(.12, 1.20) + h[4] * b(.80, 2.10)


def _body(x, y, z):
    y = np.abs(y)
    y2 = y * y
    xs = x - _on('s2', x) * y2 - _on('s4', x) * y2 * y2                                              # plan: rounded nose and back
    xs = xs - .020 * (1 - _step(z, .655, .740)) * (1 - _step(y, .46, .74)) * _step(x, 3.2, 3.5)      # the hatch flares out softly above the bumper
    up = _step(z, .70, .95)
    zs = z + (_on('c2', x) * y2 + _on('c4', x) * y2 * y2 - _lift(x)) * up                            # crown
    past = y - _SH['y'](x)                                                                           # beyond the crease of the hood the surface steps down, then bows out to the fender
    zs = zs + (_SH['drop'](x) * _step(past, 0, _SH['wide'](x)) + _SH['bow'](x) * np.maximum(past, 0)**2) * _step(z, .70, .80)
    a = map_coordinates(_d, [(xs - _x[0]) / .005, (zs - _z[0]) / .005], order=3, mode='nearest', prefilter=False)
    b = (y - half_width(x, z) - _SH['slim'](x) * _step(z, .80, 1.0)) * .965
    return _join(a, b, np.maximum(np.maximum(_on('kb', x), .055) + _SH['round'](x) * _step(z, .72, .86), .03))


def _soft(t, k):
    """t above zero, zero below, with a bend k wide"""
    return .5 * (t + np.sqrt(t * t + k * k))


SHELF = .5770                                                                   # top of the rear bumper under the step pad
# lower corner of the hatch (y, z), traced in the rear photo; the rear bumper follows it
HATCH_LOW = [(.588, .5835), (.6015, .5865), (.6135, .5960), (.6255, .6110), (.6384, .6251), (.6496, .6409), (.6589, .6580), (.6644, .6763), (.6680, .70)]
CREASE = .290                                                                   # height of the front bumper's lower crease; below it the skin turns under


def bumper_side(k, x, y, z):
    """The upright skin of a bumper, without its upper and lower end: plan curve, corner radius, and how far the section stands back at each height. Toward the wheel it runs flush with the body, 2 mm proud."""
    B, zn, y, e = _B[k], _BZ[k], np.abs(y), 1 if k == 'f' else -1
    zz = np.clip(z, zn[0], zn[-1])
    under = _soft(CREASE - z, .010) - _soft(CREASE - .5, .010) if k == 'f' else 0
    slope = 2 * B['s2'] * y + 4 * B['s4'] * y**3
    p = B['p'](zz)
    if k == 'r':                                                                 # a shallow valley runs along the back above the lower lip
        p = p + .0065 * np.exp(-((z - .428 - .05 * y * y) / .015)**2) * (1 - _step(y, .56, .72))
    a = e * (B['x'] + e * (B['s2'] * y * y + B['s4'] * y**4) - x) / np.sqrt(1 + slope * slope) + p + under * .9
    d = np.maximum(-(x + .40) if k == 'f' else x - 3.42, 0)
    near = _step(x, -.66, -.40) if k == 'f' else 1 - _step(x, 3.34, 3.74)
    w = (B['w'] - B['q'](zz) * _step(d, 0, .18)) * (1 - near) + (half_width(x, z) + .0018) * near
    b = (y - w) * .985 + under * 1.0
    return _join(a, b, B['k'])


def _bumper(k, x, y, z):
    """A bumper as a solid."""
    s = bumper_side(k, x, y, z)
    if k == 'f':
        return _join(_join(s, .2620 - z, .012), z - np.interp(x, *_TONE) - .001, .016)
    m = _join(s, z - SHELF, .014)                                                  # the bulge, with the shelf that the step pad lies on
    ay = np.abs(y)
    # beside the hatch the bumper goes on up to the two-tone line, there close to the body; a soft shoulder leads from one to the other
    up = np.maximum(_join(_body(x, y, z) - .0015, z - np.interp(x, *_TONE) + .0045, .012), .560 - ay)
    r = .004 + .056 * _step(x, 3.42, 3.76)
    h = np.clip(r - np.abs(m - up), 0, None) / r
    m = np.minimum(m, up) - h * h * r / 4
    m = _join(m, np.minimum(z - SHELF, np.interp(z, *np.array(HATCH_LOW).T[::-1]) + .0015 - ay), .005)              # it ends along the lower corner of the hatch
    return _join(m, .366 + .024 * (1 - _step(ay, .30, .85)) - z, .030)


_TONE = tuple(np.array(sorted(LINES['two_tone'])).T)                             # height of the line between the two colors, which is also the upper edge of both bumpers
# Body and bumpers are three separate solids, so that the seam between them is sharp
FIELD = dict(b=_body, f=lambda x, y, z: _bumper('f', x, y, z) + np.maximum(x + .24, 0) * 2, r=lambda x, y, z: _bumper('r', x, y, z) + np.maximum(3.12 - x, 0) * 2)
_grid = lambda x0, x1, h, z1=1.78: (np.arange(x0, x1, h), np.arange(-1.0075, 1.0076, h), np.arange(.13, z1, h))
GRID = dict(b=(_grid(-1.02, 4.10, .0155), .0155), f=(_grid(-1.02, -.14, .0110, .72), .0110), r=(_grid(3.00, 4.10, .0110, .76), .0110))
VOL, _fi, _gs, _gn = {}, {}, {}, {}
for _k, (_g, _h) in GRID.items():
    _v = np.stack([FIELD[_k](np.full((len(_g[1]), len(_g[2])), a), *np.meshgrid(_g[1], _g[2], indexing='ij')) for a in _g[0]])
    _gn[_k] = RegularGridInterpolator(_g, np.clip(np.sqrt(sum(g * g for g in np.gradient(_v, _h))), .6, 2.2), bounds_error=False, fill_value=1)
    _v = _v / _gn[_k].values                                                                          # so that a depth is a depth everywhere
    VOL[_k] = _v
    _fi[_k] = RegularGridInterpolator(_g, _v, bounds_error=False, fill_value=9)
    # for reflections the surface is calmed: it has ripples of a tenth of a millimeter that nobody can see, until a lamp mirrors in them
    _gs[_k] = [RegularGridInterpolator(_g, q, bounds_error=False, fill_value=0) for q in np.gradient(gaussian_filter(_v, .0230 / _h), _h)]


def grad(p, *_):
    """Outward direction of the skin near each point: of the body or of the bumper, whichever is nearer."""
    d = np.stack([_fi[k](p) for k in 'bfr'])
    g = np.stack([np.column_stack([q(p) for q in _gs[k]]) for k in 'bfr'])[d.argmin(0), np.arange(len(p))]
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


_calm = []


def calm(p):
    """Distance to the body without its ripples of a tenth of a millimeter, and up to a millimeter beside it: only for directions in which light is mirrored"""
    if not _calm:
        g, h = GRID['b']
        _calm.extend([spline_filter(gaussian_filter(VOL['b'], .0230 / h), order=3), np.array([q[0] for q in g]), h])
    c, o, h = _calm
    return map_coordinates(c, ((p - o) / h).T, order=3, mode='nearest', prefilter=False)


def value(p):
    return np.minimum(np.minimum(_fi['b'](p), _fi['f'](p)), _fi['r'](p))


_levels = {}
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'skin')
_KEY = hashlib.sha1(b''.join(np.ascontiguousarray(v[::3, ::3, ::3], np.float32).tobytes() for v in VOL.values())).hexdigest()[:10]


def _mesh_level(d, k='b'):
    """Marching cubes for one depth of one solid, stored on disk so every module shares it."""
    path = os.path.join(_DIR, f'{_KEY}_{k}_{d:.5f}.npz')
    if not os.path.exists(path):
        (x, y, z), h = GRID[k]
        w = VOL[k].copy()
        w[[0, -1]], w[:, [0, -1]], w[:, :, [0, -1]] = np.maximum(w[[0, -1]], .1), np.maximum(w[:, [0, -1]], .1), np.maximum(w[:, :, [0, -1]], .1)
        v, t, _, _ = marching_cubes(w, -d, spacing=(h, h, h))
        s = solid(v + [x[0], y[0], z[0]], t)
        if s.volume() < 0:
            s = solid(v + [x[0], y[0], z[0]], t[:, ::-1])
        m = s.simplify(.0005).to_mesh()
        os.makedirs(_DIR, exist_ok=True)
        tmp = f'{path}.{os.getpid()}.npz'
        np.savez(tmp, v=m.vert_properties[:, :3], t=m.tri_verts)
        os.replace(tmp, path)
    return path


def bumper(k, grow=0.):
    """Solid of the front ('f') or back ('r') bumper alone, made bigger by grow."""
    m = np.load(_mesh_level(round(-float(grow), 5), k))
    return solid(m['v'], m['t'])


def level(d):
    """Solid of everything at least d inside the skin: the body and both bumpers."""
    d = round(float(d), 5)
    if d not in _levels:
        _levels[d] = U([solid(m['v'], m['t']) for m in (np.load(_mesh_level(d, k)) for k in 'bfr')])
    return _levels[d]


def front_x(y, z, d=0., lo=-1.0, hi=.2):
    """x of the front skin (at depth d) for a given y and z."""
    x = np.linspace(lo, hi, 2400)
    v = value(np.column_stack([x, np.full_like(x, y), np.full_like(x, z)]))
    return float(x[np.argmax(v < -d)])


def warm(depths=None, workers=3):
    """Mesh several depths at once. Without arguments, repeats the depths used by earlier builds."""
    import multiprocessing as mp
    if depths is None:
        depths = sorted({p.rsplit('_', 1)[1][:-4] for p in os.listdir(_DIR)}) if os.path.isdir(_DIR) else []
    todo = [(round(float(d), 5), k) for d in depths for k in 'bfr' if not os.path.exists(os.path.join(_DIR, f'{_KEY}_{k}_{round(float(d), 5):.5f}.npz'))]
    if todo:
        with mp.get_context('fork').Pool(workers) as p:
            p.starmap(_mesh_level, todo, chunksize=1)


def band(a, b):
    """Shell between depth a and depth b under the skin."""
    return level(a) - level(b)


def split_long(v, t, longest):
    """Halve every edge longer than longest(middle of the edge) until none is left. Neighbors split the same edge, so the mesh stays closed; its shape does not change, it only gets more corners to carry light directions"""
    v, t = np.asarray(v, float), np.asarray(t, int)
    for _ in range(12):
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
        u, back = np.unique(e, axis=0, return_inverse=True)
        cut = np.linalg.norm(v[u[:, 0]] - v[u[:, 1]], axis=1) > longest((v[u[:, 0]] + v[u[:, 1]]) / 2)
        if not cut.any():
            break
        new = np.where(cut, len(v) + np.cumsum(cut) - 1, -1)
        v = np.vstack([v, (v[u[cut, 0]] + v[u[cut, 1]]) / 2])
        m = new[back.reshape(-1)].reshape(3, -1).T                                 # the new corner on each side of each triangle, or -1
        out = [t[(m < 0).all(1)]]
        for k in range(3):                                                         # turned so that the cases below cover all
            a, b, c, x, y, z = *(t[:, (k + i) % 3] for i in range(3)), *(m[:, (k + i) % 3] for i in range(3))
            one = (x >= 0) & (y < 0) & (z < 0)
            out += [np.column_stack([a, x, c])[one], np.column_stack([x, b, c])[one]]
            two = (x >= 0) & (y >= 0) & (z < 0)
            out += [np.column_stack([x, b, y])[two], np.column_stack([a, x, y])[two], np.column_stack([a, y, c])[two]]
        a, b, c, x, y, z = *t.T, *m.T
        q = (m >= 0).all(1)
        t = np.vstack(out + [np.column_stack(w)[q] for w in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])
    return v, t


def exact_normals(v, t, nrm, f, h=.0012, near=None, calm=()):
    """Directions of a part drawn as its own field f (one half, mirrored), taken from that field wherever a face lies on it.
    near: for forms with many crisp edges. A corner follows the field only within this many degrees of its face, or else the face: so a long flat triangle does not bend where one corner touches an edge.
    calm: smoother fields of the broad faces alone, without the openings cut into them. A face that runs along one of them takes its directions"""
    q = np.array(v, float)
    s = np.where(q[:, 1] < 0, -1., 1.)
    q[:, 1] *= s

    def dirs(f):
        g = np.column_stack([f(q + e) - f(q - e) for e in np.eye(3) * h])
        g[:, 1] *= s
        return g / np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]
    g = dirs(f)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
    if near:
        n = np.where((np.einsum('ij,ikj->ik', fn, g[t]) > np.cos(np.radians(near)))[..., None], g[t], fn[:, None])
        for c in calm[::-1]:
            k = dirs(c)[t]
            along = np.einsum('ij,ikj->ik', fn, k).min(1) > np.cos(np.radians(11))
            n[along] = k[along]
        return n
    c = np.einsum('ij,ikj->ik', nrm.mean(1) if nrm.ndim == 3 else fn, g[t])
    ok = c > .80
    nrm[ok] = g[t][ok]
    # a face that is truly flat keeps one direction, also where it ends at an edge: the field is already turning there, and a reflection would fray along it
    w = q[t]
    m = np.stack([w.mean(1), *((w[:, i] + w[:, i - 1]) / 2 for i in range(3))])
    long = np.linalg.norm(w - np.roll(w, 1, 1), axis=2).max(1)
    flat = np.nonzero((long > .004) & (long < .020))[0]
    flat = flat[np.max([np.abs(f(k[flat])) for k in m], axis=0) < .00005]
    turn = np.einsum('ij,ikj->ik', fn[flat], g[t[flat]]) < np.cos(np.radians(4))
    nrm[flat] = np.where(turn[:, :, None], fn[flat][:, None], nrm[flat])
    return nrm


def smooth_normals(v, t, nrm, tol=.0016):
    """Replace normals on faces parallel to the skin with the analytic ones, so paint reflects cleanly."""
    g = grad(v)
    d = value(v)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-20)[:, None]
    gc = g[t]
    s = np.einsum('ij,ikj->ik', fn, gc)
    dd = d[t]
    ok = (np.abs(s).min(1) > .93) & (dd.max(1) - dd.min(1) < tol) & (np.abs(dd).max(1) < .2)
    sg = np.sign(s[:, :1, None])
    nrm[ok] = (gc * sg)[ok]
    return nrm


if __name__ == '__main__':
    warm()

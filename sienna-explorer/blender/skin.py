"""The van's outer skin as a smooth implicit surface, cut into panels along shut lines."""
import hashlib
import os
import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
from geo import *

LENGTH, WIDTH, HEIGHT, WHEELBASE = 4.930, 1.865, 1.710, 2.900
FRONT = -0.955
REAR = FRONT + LENGTH
HALF = WIDTH / 2 - 0.006          # body side mouldings take up the last 6 mm
R_ARCH = 0.374
WS_HALF = [(0, 1.137), (.35, 1.133), (.722, 1.118), (.700, 1.215), (.640, 1.400), (.572, 1.548), (.30, 1.580), (0, 1.586)]      # windshield outline: half width, height

# The bumper covers stand 4 to 7 mm proud of this line, which brings the total to the published length.
# Fitted to a reference photo of a two-tone 2001-2003 van (camera recovered from the published wheelbase, track and tire
# size). The published height of 1,710 mm only fits the photo if it includes the roof rack, so bare roof sits near 1,665.
SIDE = [(-.80, .245), (-.89, .255), (-.932, .30), (-.949, .39), (-.948, .50), (-.940, .568), (-.924, .598), (-.895, .612), (-.878, .635), (-.868, .69),
        (-.854, .760), (-.822, .803), (-.74, .848), (-.60, .895), (-.35, .963), (-.05, 1.036), (.08, 1.071), (.150, 1.104),
        (.215, 1.143), (.41, 1.250), (.635, 1.375), (.85, 1.492), (1.00, 1.562), (1.12, 1.600), (1.30, 1.632), (1.60, 1.655),
        (2.0, 1.666), (2.5, 1.666), (3.0, 1.655), (3.32, 1.634), (3.47, 1.601), (3.555, 1.548), (3.618, 1.46), (3.698, 1.315),
        (3.782, 1.15), (3.828, 1.00), (3.850, .84), (3.858, .70), (3.905, .668), (3.961, .64), (3.969, .57), (3.966, .48),
        (3.944, .40), (3.89, .392), (3.75, .388), (3.45, .378), (3.22, .29), (3.05, .230), (.6, .195)]

P_X = [-.96, -.90, -.80, -.62, -.40, 0, .8, 2.2, 3.0, 3.35, 3.55, 3.70, 3.85, 3.98]
P_W = [-.250, -.205, -.155, -.090, -.028, -.002, 0, 0, -.006, -.024, -.054, -.098, -.152, -.200]
S_Z = [.15, .24, .32, .46, .62, .78, .90, .98, 1.05, 1.20, 1.40, 1.58, 1.72]
S_W = [-.085, -.050, -.022, -.006, 0, -.005, -.014, -.028, -.052, -.102, -.172, -.243, -.31]
_p, _s = PchipInterpolator(P_X, P_W), PchipInterpolator(S_Z, S_W)


def _side_field():
    """Signed distance to the side silhouette on a fine 2D grid, lightly smoothed."""
    x, z = np.arange(-1.3, 4.35, .005), np.arange(-.1, 2.0, .005)
    p = catmull(SIDE, 5, True)
    X, Z = np.meshgrid(x, z, indexing='ij')
    q = np.column_stack([X.ravel(), Z.ravel()])
    best, ins = np.full(len(q), 9.0), np.zeros(len(q), bool)
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a
        t = np.clip(((q - a) @ d) / (d @ d + 1e-12), 0, 1)
        best = np.minimum(best, np.hypot(*(q - a - np.outer(t, d)).T))
        c = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
        with np.errstate(divide='ignore', invalid='ignore'):
            ins ^= c & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
    return x, z, gaussian_filter(np.where(ins, -best, best).reshape(X.shape), 2.2)


_x, _z, _d = _side_field()


def half_width(x, z):
    r1, r2 = np.hypot(x, z - .334), np.hypot(x - WHEELBASE, z - .334)
    flare = .0128 * (np.exp(-((r1 - .385) / .030)**2) + np.exp(-((r2 - .385) / .030)**2)) * (z > .2)
    crease = .0045 * np.exp(-((z - .915) / .020)**2) * np.clip((x + .5) / .4, 0, 1)
    return HALF - .010 + _p(np.clip(x, -.96, 3.98)) + _s(np.clip(z, .15, 1.72)) + flare + crease


def f(x, y, z):
    y = np.abs(y)
    sweep = np.interp(x, [0, .2, .45, .9, 1.9], [.215, .15, .075, .06, 0])      # plan curvature: rounded nose, flatter windshield
    xs = x - (sweep - .125 * np.clip((x - 2.9) / .8, 0, 1)) * y**2
    crown = np.interp(x, [-.9, -.45, .05, .9, 1.5], [.070, .056, .012, .020, .060])
    zs = z + crown * y**2 * np.clip((z - .72) / .2, 0, 1)
    # raised centre section of the hood
    hood = np.clip((.2 - x) / .3, 0, 1) * np.clip((x + .92) / .25, 0, 1)
    zs = zs - .010 * hood / (1 + np.exp((y - .50) / .018)) * (z > .7)
    a = map_coordinates(_d, [(xs - _x[0]) / .005, (zs - _z[0]) / .005], order=1, mode='nearest')
    b = (y - half_width(x, z)) * .965
    k = np.interp(x, [-.8, -.3, .1, .9, 1.3], [.13, .09, .05, .055, .085])
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.maximum(a, b) + h * h * k / 4


H = .0155
_gx, _gy, _gz = np.arange(-1.02, 4.06, H), np.arange(-1.0075, 1.0076, H), np.arange(.13, 1.78, H)
_vol = f(*np.meshgrid(_gx, _gy, _gz, indexing='ij'))
_volg = np.gradient(_vol, H)
_gi = [RegularGridInterpolator((_gx, _gy, _gz), g, bounds_error=False, fill_value=0) for g in _volg]
# the same for reflections: the traced outline has ripples of a tenth of a millimeter that nobody can see, until a lamp mirrors in them
_gs = [RegularGridInterpolator((_gx, _gy, _gz), g, bounds_error=False, fill_value=0) for g in np.gradient(gaussian_filter(_vol, 1.5), H)]
_fi = RegularGridInterpolator((_gx, _gy, _gz), _vol, bounds_error=False, fill_value=9)


def grad(p, calm=False):
    g = np.column_stack([i(p) for i in (_gs if calm else _gi)])
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


def value(p):
    return _fi(p)


_levels = {}
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache', 'skin')
_KEY = hashlib.sha1(np.ascontiguousarray(_vol[::3, ::3, ::3], np.float32).tobytes()).hexdigest()[:10]


def _mesh_level(d):
    """Marching cubes for one depth, stored on disk so every module shares it."""
    path = os.path.join(_DIR, f'{_KEY}_{d:.5f}.npz')
    if not os.path.exists(path):
        v, t, _, _ = marching_cubes(_vol, -d, spacing=(H, H, H))
        s = solid(v + [_gx[0], _gy[0], _gz[0]], t)
        if s.volume() < 0:
            s = solid(v + [_gx[0], _gy[0], _gz[0]], t[:, ::-1])
        m = s.simplify(.0007).to_mesh()
        os.makedirs(_DIR, exist_ok=True)
        tmp = f'{path}.{os.getpid()}.npz'
        np.savez(tmp, v=m.vert_properties[:, :3], t=m.tri_verts)
        os.replace(tmp, path)
    return path


def level(d):
    """Solid of everything at least d inside the skin."""
    d = round(float(d), 5)
    if d not in _levels:
        m = np.load(_mesh_level(d))
        _levels[d] = solid(m['v'], m['t'])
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
    todo = [round(float(d), 5) for d in depths if not os.path.exists(os.path.join(_DIR, f'{_KEY}_{round(float(d), 5):.5f}.npz'))]
    if todo:
        with mp.get_context('fork').Pool(workers) as p:
            p.map(_mesh_level, todo, chunksize=1)


def band(a, b):
    """Shell between depth a and depth b under the skin."""
    return level(a) - level(b)


def smooth_normals(v, t, nrm, tol=.0016):
    """Replace normals on faces parallel to the skin with the analytic ones, so paint reflects cleanly."""
    g = grad(v, calm=True)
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

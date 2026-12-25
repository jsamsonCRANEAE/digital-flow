"""One source of truth for the guitar's shape, in millimetres.

The CAD models, the plate physics and the game all read from here.
Body axes: x across (treble +), y along the strings with 0 at the neck joint (14th fret) and the tail at -LENGTH.
"""
import numpy as np

SCALE = 645.2          # 25.4 in
BODY_FRET, FRETS = 14, 20
LENGTH = 495.0
DEPTH_NECK, DEPTH_TAIL = 86.0, 105.0
HOLE_R = 50.0

# Right half of the plan shape, neck joint to tail. An original small-body outline.
_HALF = np.array([(0, 0), (34, -.4), (74, -7), (110, -28), (134, -64), (142.5, -106), (136, -147), (124.5, -185), (121, -212), (129, -240),
                  (151, -273), (174, -311), (188, -350), (191.5, -385), (182, -430), (152, -466), (104, -487), (50, -494), (0, -LENGTH)], float)


def fret_y(n, scale=SCALE):
    """Distance from the nut to fret n in twelve-tone equal temperament."""
    return scale * (1 - 2 ** (-n / 12))


NUT_Y = fret_y(BODY_FRET)
SADDLE_Y = NUT_Y - SCALE
HOLE_Y = NUT_Y - fret_y(FRETS) - 13 - HOLE_R
BRIDGE = (152.0, 34.0)  # width, length


def periodic_spline(p, n):
    """C2 closed cubic spline through p by chord length, resampled to n equally spaced points."""
    m = len(p)
    h = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    A = np.zeros((m, m))
    b = np.zeros((m, 2))
    for i in range(m):
        hp = h[i - 1]
        A[i, i - 1] += hp
        A[i, i] += 2 * (hp + h[i])
        A[i, (i + 1) % m] += h[i]
        b[i] = 6 * ((p[(i + 1) % m] - p[i]) / h[i] - (p[i] - p[i - 1]) / hp)
    M = np.linalg.solve(A, b)
    out = []
    for i in range(m):
        j, H = (i + 1) % m, h[i]
        s = np.linspace(0, H, 64, endpoint=False)[:, None]
        out.append(((H - s) ** 3 * M[i] + s ** 3 * M[j]) / (6 * H) + (p[i] / H - M[i] * H / 6) * (H - s) + (p[j] / H - M[j] * H / 6) * s)
    out = np.vstack(out)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.roll(out, -1, 0) - out, axis=1))]
    t = np.linspace(0, d[-1], n, endpoint=False)
    c = np.vstack([out, out[:1]])
    return np.c_[np.interp(t, d, c[:, 0]), np.interp(t, d, c[:, 1])]


def outline(n=480):
    """Closed body outline, clockwise seen from the front, starting at the neck joint."""
    left = _HALF[1:-1][::-1] * [-1, 1]
    return periodic_spline(np.vstack([_HALF, left]), n)


def half_width(y):
    o = outline(720)
    o = o[:361]
    i = np.argsort(o[:, 1])
    return np.interp(y, o[i, 1], np.abs(o[i, 0]))


T_TOP, T_BACK = 2.9, 2.6
R_TOP, R_BACK = 7620.0, 4570.0   # dome radii
SIDE_SPARE = 5.0                 # wood left on the back edge for the dish. Builders on the Luthiers Forum leave 3 to 6 mm


def side_profile(n=61):
    """Flat pattern of one side, neck centreline to tail centreline, with the top edge kept dead straight. Rows of
    s along the side, how far the finished top edge falls below that straight edge, depth to the finished back edge, depth to the saw line.
    The back edge is curved because the side sits closer to the middle of the domes at the waist, where they stand highest."""
    o = outline(2880)[:1441]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]
    r2 = o[:, 0] ** 2 + (o[:, 1] + LENGTH / 2) ** 2
    rise = lambda R: (r2[0] - r2) / (2 * R)
    top, back = rise(R_TOP), rise(R_BACK)
    taper = DEPTH_NECK + (DEPTH_TAIL - DEPTH_NECK) * -o[:, 1] / LENGTH - T_TOP - T_BACK
    done = top.max() + taper + back
    t = np.linspace(0, s[-1], n)
    return np.c_[t, np.interp(t, s, top.max() - top), np.interp(t, s, done), np.interp(t, s, done) + SIDE_SPARE]


def inside(px, py, poly):
    """Even-odd test for arrays of points."""
    r = np.zeros(np.shape(px), bool)
    x, y = poly[:, 0], poly[:, 1]
    xj, yj = np.roll(x, 1), np.roll(y, 1)
    for a, b, c, d in zip(x, y, xj, yj):
        if b != d:
            r ^= ((b > py) != (d > py)) & (px < (c - a) * (py - b) / (d - b) + a)
    return r


BACK_BRACES, BACK_BRACE_H = (-62, -170, -300, -410), 13.0
INSET = 3.0            # brace ends stop here, inside the outline, and sit in notches cut in the lining
END_H = 2.5            # brace height at those notches
# Bridge plate under the top: ends cut parallel to the X legs so it fits between them
BRIDGE_PLATE = [(-44, SADDLE_Y + 14), (44, SADDLE_Y + 14), (88, SADDLE_Y - 24), (-88, SADDLE_Y - 24)]


# Brace layouts. Each brace: name, start, end, width, height, profile.
# Profiles: tapered; scalloped at both ends; lower = scalloped only past the X crossing, so the arms beside the hole stay full; flat.
def braces(pattern):
    hy, sy = HOLE_Y, SADDLE_Y
    if pattern == 'none':
        return []
    if pattern == 'back':                  # the back plate: four cross braces, no soundhole
        return [(f'back {k + 1}', (-half_width(y) + INSET, y), (half_width(y) - INSET, y), 8.0, BACK_BRACE_H, 'tapered') for k, y in enumerate(BACK_BRACES)]
    if pattern == 'ladder':
        # A vintage layout for extra-light strings. Three braces share the bridge load.
        ys = [('upper', -46, 16), ('above hole', hy + 66, 15), ('below hole', hy - 66, 15), ('above bridge', sy + 26, 13), ('under bridge', sy - 34, 15), ('below bridge', sy - 100, 13)]
        return [(n, (-half_width(y) + INSET, y), (half_width(y) - INSET, y), 8.0, h, 'tapered') for n, y, h in ys]
    if pattern == 'x':
        cy = hy - 82                       # the crossing sits between the hole and the bridge
        t = np.radians(49)                 # half of a 98 degree X, measured from the centreline
        def arm(sx, sgn):
            d = np.array([np.sin(t) * sx, np.cos(t) * sgn])
            L = 1.0
            while L < 400 and abs((d * L)[0]) < half_width(cy + (d * L)[1]) - INSET and -LENGTH + INSET < cy + (d * L)[1] < -INSET:
                L += .5
            return tuple(np.array([0, cy]) + d * L)
        a, b, c, d = arm(-1, 1), arm(1, -1), arm(1, 1), arm(-1, -1)
        w = half_width(-52) - INSET
        return [('X bass to treble', a, b, 7.9, 15.5, 'lower'), ('X treble to bass', c, d, 7.9, 15.5, 'lower'),
                ('upper transverse', (-w, -52), (w, -52), 9.5, 16, 'tapered'),
                ('tone bar 1', (100, sy - 35), (-120, sy - 138), 6.4, 12, 'scalloped'), ('tone bar 2', (150, sy - 79), (-60, sy - 175), 6.4, 11, 'scalloped'),
                ('finger 1', (48, cy - 36), (120, cy - 15), 6.0, 9, 'tapered'), ('finger 2', (-48, cy - 36), (-120, cy - 15), 6.0, 9, 'tapered'),
                ('hole strip 1', (65, -60), (65, -158), 20, 2, 'flat'), ('hole strip 2', (-65, -60), (-65, -158), 20, 2, 'flat')]
    if pattern == 'fan':                   # nylon-string layout; experimental under steel strings, and drawn without a bridge plate
        out = [('upper transverse', (-half_width(hy + 64) + INSET, hy + 64), (half_width(hy + 64) - INSET, hy + 64), 8, 15, 'tapered'),
               ('lower transverse', (-half_width(hy - 64) + INSET, hy - 64), (half_width(hy - 64) - INSET, hy - 64), 8, 15, 'tapered')]
        for i in range(-3, 4):
            out.append((f'fan {i + 4}', (i * 19, hy - 76), (i * 40, -LENGTH + 34 + 3.6 * i * i), 6, 6.5, 'tapered'))
        return out
    raise ValueError(pattern)


def brace_height(h, profile, t, carve=1.0):
    """Height along a brace, t in 0..1. carve 0 is the square-cut blank, 1 the finished profile."""
    t = np.asarray(t, float)
    if profile == 'flat':
        return np.full(t.shape, float(h))
    end = np.minimum(t, 1 - t)
    taper = np.clip(end / 0.16, 0, 1) ** 0.8
    if profile in ('scalloped', 'lower'):
        scoop = 0.45 * np.exp(-((end - 0.24) / 0.085) ** 2)
        taper = taper * (1 - (scoop if profile == 'scalloped' else np.where(t > .42, scoop, 0)))
    return h * (1 - carve) + carve * np.maximum(h * taper, min(END_H, h))

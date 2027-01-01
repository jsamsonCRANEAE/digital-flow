"""The CE's road wheel: a 15 x 6.5 JJ steel wheel under a full plastic cover. Axis +y, outboard; origin in the middle of the rim. Both are drawn as they stand on the passenger side.

Cover 42621-AE020: the outlines are those of Toyota's catalog drawing (type B) and of four photos of the real cover, straightened to a view from the front and laid over each other,
twenty repeats of the pattern in all. Their scale checks itself: the nut holes lie on a circle of 116 mm in the photos, and the bolt circle is 114.3.
Wheel 42611-08010: rim by the published size; the disc after Toyota's drawing, which shows 14 holes near its edge."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from shapely.geometry import LineString, Polygon
from skimage.draw import polygon2mask
from registry import *
from cast import SD, cast
from hardware import lite, mark, turn

HOLE = .1143 / 2                                                              # published bolt circle, 5 x 114.3
STEP_, HALF = .0004, .2160                                                    # raster of the height maps
_a = np.arange(-HALF, HALF + STEP_ / 2, STEP_)
_U, _W = np.meshgrid(_a, _a, indexing='ij')                                     # as seen from outside: u to the right (toward the front of the van), w up
_R = np.hypot(_U, _W)
TURN = 72.                                                                    # one spoke
_F = (np.degrees(np.arctan2(_U, _W)) % TURN) - TURN / 2                           # degrees clockwise from the nearest nut
_soft = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))


def _inside(polar, soft=3.):
    """How deep each point of the raster lies inside an outline given as (radius in mm, degrees from the nut); 0 outside. A closed curve runs through the points; soft: how round its corners are."""
    q = np.array([(r * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for r, a in polar])
    d = np.maximum(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1), .1)**.5
    out = []
    for i in range(len(q)):                                                   # centripetal Catmull-Rom, so that tight corners do not loop
        p0, p1, p2, p3 = q[i - 1], q[i], q[(i + 1) % len(q)], q[(i + 2) % len(q)]
        a_, b_, c_ = d[i - 1], d[i], d[(i + 1) % len(q)]
        m1 = b_ * ((p1 - p0) / a_ - (p2 - p0) / (a_ + b_) + (p2 - p1) / b_)
        m2 = b_ * ((p2 - p1) / b_ - (p3 - p1) / (b_ + c_) + (p3 - p2) / c_)
        s = np.linspace(0, 1, 12, endpoint=False)[:, None]
        out.append((2 * s**3 - 3 * s**2 + 1) * p1 + (s**3 - 2 * s**2 + s) * m1 + (3 * s**2 - 2 * s**3) * p2 + (s**3 - s**2) * m2)
    p = Polygon(np.vstack(out)).buffer(0).buffer(-soft).buffer(2 * soft).buffer(-soft)
    h, o = .125, np.array([-130., -10.])
    m = polygon2mask((2080, 1680), (np.array(p.exterior.coords) - o) / h)
    d = distance_transform_edt(m) * h
    x, y = 1000 * _R * np.sin(np.radians(_F)), 1000 * _R * np.cos(np.radians(_F))
    return map_coordinates(d, [(x - o[0]) / h, (y - o[1]) / h], order=1, mode='constant') / 1000


def _plate(high, holes, t, lo, hi, step, tol, rim):
    """Sheet of thickness t whose outer face stands `high` above the plane of the wheel; holes: positive where it is open. The back is the front, moved in by a ball of radius t. Returns the mesh and the field it was cut from."""
    n = int(math.ceil(t / STEP_))
    back = np.full_like(high, 1.)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            k = t * t - (i * i + j * j) * STEP_**2
            if k >= 0:
                back = np.minimum(back, np.roll(high, (i, j), (0, 1)) - math.sqrt(k))
    g, b = [np.sqrt(1 + sum(q**2 for q in np.gradient(h, STEP_))) for h in (high, back)]

    def f(p):
        c = [(-p[:, 0] + HALF) / STEP_, (p[:, 2] + HALF) / STEP_]
        a_, g_, b_, k_, o_ = [map_coordinates(q, c, order=1, mode='nearest') for q in (high, g, back, b, holes)]
        return np.clip(np.maximum(np.maximum(np.maximum((p[:, 1] - a_) / g_, (b_ - p[:, 1]) / k_), o_), np.hypot(p[:, 0], p[:, 2]) - rim), -7 * step, 7 * step)          # capped: beside a steep wall the height says far, though the wall is near
    return cast(SD(f, (-rim - .001, lo, -rim - .001), (rim + .001, hi, rim + .001)), step, tol), f


one = lambda m: max(m.decompose(), key=lambda c: c.volume())


# ---- cover -------------------------------------------------------------------------------------------------------
_top = PchipInterpolator(*np.array([(0, .1065), (.030, .1065), (.070, .1062), (.100, .1052), (.150, .1022), (.185, .0990), (.197, .0977), (.2030, .0967), (.2055, .0953), (.2075, .0935), (.32, .0935)]).T)
WINDOW = [(184, -25.5), (166, -24.6), (148, -22.6), (135, -19), (126.5, -14), (125.5, -8), (129, 0), (136, 6), (149, 12.5), (166, 17.2), (187, 19.3), (188.5, 14), (188.5, 0), (188, -14)]
SLOT = [(74, 2.0), (92, 6.6), (125, 15.5), (160, 24.5), (187, 28.6), (189, 32), (186, 34.8), (160, 33.4), (125, 28.6), (92, 27.0), (74, 25.0)]
w_, s_ = _inside(WINDOW, 4.5), _inside(SLOT, 3.)
n_ = .0185 - np.hypot(_R * np.sin(np.radians(_F)), _R * np.cos(np.radians(_F)) - HOLE)
_h = _top(_R) - .028 * _soft(w_ / .0110) - .028 * np.clip((_R - .078) / .060, 0, 1)**1.1 * _soft(s_ / .0040) - .0150 * _soft(n_ / .0030)
_h = gaussian_filter(_h, .0008 / STEP_)
_o = np.maximum(np.maximum(w_ - .0092, np.minimum(s_ - .0034, _R - .1370)), n_ - .0032)
cover, face = _plate(_h, _o, .0024, .064, .108, .0011, .00004, .2058)
cover = lite(one(cover), 11000)
_rad = lambda p: np.hypot(p[:, 0], p[:, 2])
broad = (lambda p: p[:, 1] - _top(_rad(p)), lambda p: p[:, 1] - _top(_rad(p)) + .028 * np.maximum((_rad(p) - .078) / .060, 0)**1.1)          # the face and the floor of the slots, without the openings
_ray = lambda r, a, y: (-r * math.sin(math.radians(a)), y, r * math.cos(math.radians(a)))        # a clockwise from the top, seen from outside
tabs = U([place(rbox((0, 0, 0), (.013, .0225, .0022), .0009, 6), _ray(.1830, 72 * i + 36 + q, .0835), rot('y', -(72 * i + 36 + q))) for i in range(5) for q in (24.2, -31)])
FACE = np.array([(-1., 0, 0), (0, 0, 1), (0, 1, 0)]).T                          # drawn flat with x to the right and y up, turned to look outboard
logo = place(mark(.0330, .0003, .0007, foot=-.0006, n=28), (0, .1065, 0), FACE) + rev([(.0199, .1059), (.0211, .1059), (.0211, .1066), (.0205, .1069), (.0199, .1066)], d=(0, 1, 0), n=48)
ring = rev([(.1820 + .0011 * math.cos(a), .0755 + .0011 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]], d=(0, 1, 0), n=48)          # the wire that springs outward behind the bead seat

# ---- steel wheel -------------------------------------------------------------------------------------------------
RW, RD, RG = .1651 / 2, .3802 / 2, .0173                                        # half of the width between the flanges, radius at the bead seats, height of the flanges
_side = [(RD - .0175, .0300), (RD - .0172, .0345), (RD - .0150, .0385), (RD - .0062, .0520), (RD - .0020, .0575), (RD - .0006, .0612), (RD - .0022, .0650), (RD - .0019, .0682), (RD - .0002, RW - .0040), (RD + .0012, RW - .0009),
         (RD + .0045, RW), (RD + .0122, RW + .0002), (RD + .0148, RW + .0013), (RD + .0166, RW + .0037), (RD + RG, RW + .0070)]         # the tire's side of the sheet, from the well out to the lip
_in = [(r, -y) for r, y in _side]
_in[:5] = [(RD - .0175, -.0040), (RD - .0172, -.0080), (RD - .0150, -.0125), (RD - .0062, -.0330), (RD - .0020, -.0480)]              # the well lies nearer the outer side, so that the tire goes on from there
barrel = rev(np.array(LineString(_side[::-1] + _in).buffer(-.0027, single_sided=True, join_style='round', quad_segs=2).simplify(.00012).exterior.coords)[:-1].tolist(), d=(0, 1, 0), n=48)
OFF = .0380                                                                   # wheel offset, see chassis.py
SEAT = OFF + .0066                                                            # where the nuts seat
_disc = PchipInterpolator(*np.array([(0, .0480), (.0325, .0480), (.0345, .0470), (.0372, .0416), (.040, .0414), (.078, .0414), (.0835, .0440), (.0900, .0540), (.0960, .0605), (.106, .0640), (.120, .0640), (.140, .0600), (.155, .0520), (.1640, .0420), (.1700, .0330), (.32, .0330)]).T)
N_VENT = 14
_g = (np.degrees(np.arctan2(_U, _W)) % (360 / N_VENT)) - 180 / N_VENT
_x, _y = _R * np.sin(np.radians(_g)), _R * np.cos(np.radians(_g))
_v = .0122 - np.hypot(_x, _y - np.clip(_y, .1310, .1490))                         # long holes toward the edge
_b = np.radians(np.where(_F < 0, _F + 36, _F - 36))                              # the raised pads between the nuts
_pad = np.minimum(np.minimum(_R - .0475, .0740 - _R), .0135 - np.abs(_R * np.sin(_b)))
_d = _disc(_R) + .0034 * _soft((_pad + .002) / .004) + .0026 * _soft((.0165 - np.hypot(_R * np.sin(np.radians(_F)), _R * np.cos(np.radians(_F)) - HOLE)) / .0045) + .0016 * _soft((_v + .0050) / .0040)
_d = gaussian_filter(_d, .0009 / STEP_)
disc = lite(one(_plate(_d, np.maximum(_v, .0302 - _R), .0034, .028, .070, .0016, .00008, .1682)[0]), 3600)
NUTS = [(HOLE * math.sin(math.radians(a)), HOLE * math.cos(math.radians(a))) for a in range(36, 360, 72)]
steel = U(barrel, disc, rev([(.1650, .0220), (.1700, .0220), (.1700, .0372), (.1672, .0372), (.1662, .0345)], d=(0, 1, 0), n=96))
steel -= U([U(cyl((x, OFF - .0065, z), (x, SEAT + .0100, z), .0072, n=24), cyl((x, SEAT - .0086, z), (x, SEAT + .0001, z), .0084, .0126, 28)) for x, z in NUTS])
# rubber valve: it stands in line with a nut, and the cover has its cutout there
_s = V(*_ray(1., 108, 0))
_q, _p = _s * .1790 + V(0, .0560, 0), _s * -.32 + V(0, .947, 0)
valve = turn([(0, -.0060), (.0088, -.0060), (.0088, -.0030), (.0060, -.0016), (.0060, .0008), (.0078, .0016), (.0074, .0050), (.0050, .0120), (.0042, .0220), (.0041, .0262), (.0047, .0264), (.0047, .0365), (.0040, .0374), (0, .0376)], _q, _p / np.linalg.norm(_p), 18)

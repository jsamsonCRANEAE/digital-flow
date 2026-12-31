"""Everything bolted around the engine: cooling, brakes, air intake, fluids, electrical, cowl and wipers.

Positions come from the engine bay photo (another Sienna with the same engine, sent by the owner). Its camera was solved from the published radiator and battery sizes and the body
model, then each part was traced to a point in van coordinates. The engine compartment drawing in Toyota's 2003 owner's manual
(OM45410U) names the parts it labels. Anything neither source identifies says so in its note. Every hose, pipe and wire that goes to the engine ends on the
finished engine from the bench (engine_van.py: port, socket), so it follows when the engine moves. How a part is built up (shells, flanges,
clamps, grommets) follows the drawings Toyota publishes for the same V6 in the Camry; none of their sizes are used here.
"""
import json
import math
from pathlib import Path
from registry import *
from cast import *
from hardware import bellows, bolt, knurl, nut, screw, turn
import fusebox as FB
from engine_van import loose, port as eport, socket
from gearbox import SLIP, u1 as UN1, u2 as UN2, vanq
from skin import value
from front import lower

PHO = 'Traced from the engine bay photo.'
C_, B_, F_, L_, S_ = 'Cooling', 'Brakes', 'Fuel & exhaust', 'Electrical', 'Suspension & steering'
OWNER = 'Traced from the engine bay photo. Name confirmed by the owner’s manual drawing.'
put = lambda pid, name, sys_, geo, tol=.0005, **k: P(pid, name, sys_, [(s.simplify(tol), m) for s, m in geo], **k)      # drops triangles that move the surface less than tol
K = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=C_, **k: put(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
Q = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=L_, **k: put(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
aim = lambda d, up: (lambda z, u: np.column_stack([u, np.cross(z, u), z]))(V(*d) / np.linalg.norm(d), (lambda a, z: (a - z * (a @ z)) / np.linalg.norm(a - z * (a @ z)))(V(*up), V(*d) / np.linalg.norm(d)))


unit = lambda v: V(*v) / np.linalg.norm(v)


def ride(pts, *w):
    """Points of a line that were set with the engine 24 mm further to the passenger side. They go sideways with it by a share: one share for all, or from the first to the last, or one for every point."""
    w = np.linspace(w[0], w[-1], len(pts)) if len(w) < 3 else w
    return [V(*p) + V(0, SLIP * k, 0) for p, k in zip(pts, w, strict=True)]


def conn(p, d, up=(0, 0, 1), w=.020, t=.014, L=.018, pins=2, wire=.012):
    """Small sealed connector: shell, skirt, lock tab on the up side and the wires leaving along d. Returns (housing, wires); its back is at p + d * L."""
    F = aim(d, up)
    h = U(rbox((0, 0, L / 2), (t, w, L), .0016, 4), rbox((0, 0, L * .20), (t + .0030, w + .0030, L * .34), .0012, 4), box((t / 2 + .0014, 0, L * .56), (.0030, w * .40, L * .72)), box((t / 2 + .0026, 0, L * .84), (.0036, w * .50, .0030)))
    y = [(i - (pins - 1) / 2) * min(.0045, w / (pins + .5)) for i in range(pins)]
    return place(h, p, F), place(U([cyl((0, q, L - .002), (0, q, L + wire), .0014, n=6) for q in y]), p, F)


def clamp(p, d, r, w=.009, up=(0, 0, 1)):
    """Constant-tension spring clamp: a flat band and two squeeze ears on the up side."""
    p, F = V(*p), aim(d, up)
    e = lambda q, s: place(rbox(((r + .0040), q, s * w * .22), (.0080, .0014, w * .52), .0005, 4), p, F)
    return U(turn([(r - .0004, -w / 2), (r + .0014, -w / 2), (r + .0014, w / 2), (r - .0004, w / 2)], p, d, 28), e(-.0045, -1), e(.0045, 1), [place(box((r + .0075, q, s * w * .22), (.0014, .0046, w * .52)), p, F) for q, s in ((-.0060, -1), (.0060, 1))])


ctop = lambda p, d, r, up=(0, 0, 1): V(*p) + aim(d, up)[:, 0] * (r + .0014)      # crown of a clamp, where the pliers go on


def thin(q, tol=.0004):
    """Drop the points of a path that its neighbours already describe to within tol."""
    def keep(a, b):
        d = (q[b] - q[a]) / np.linalg.norm(q[b] - q[a])
        e = np.linalg.norm(np.cross(q[a:b + 1] - q[a], d), axis=1)
        i = int(e.argmax())
        return keep(a, a + i) + keep(a + i, b) if e[i] > tol else [a]
    return q[keep(0, len(q) - 1) + [-1]]


line = lambda pts, r, n=12, tol=.0004, sub=8: pipe(thin(catmull(pts, sub), tol), r, n, smooth=False)      # pipe, hose or wire of even thickness


def ribbon(path, side, w, t):
    """Flat strip along a path. side points across its width; w and t may change along the way."""
    path, side = np.array(path, float), V(*side) / np.linalg.norm(side)
    w, t = (np.broadcast_to(q, len(path)) for q in (w, t))
    n = np.cross(np.gradient(path, axis=0), side)
    n /= np.linalg.norm(n, axis=1)[:, None]
    ring = lambda i: [path[i] + side * a * w[i] / 2 + n[i] * b * t[i] / 2 for a in (-1, 1) for b in (-1, 1)]
    return U([M.hull_points(np.array(ring(i) + ring(i + 1))) for i in range(len(path) - 1)])


def tubing(pts, r, bore, deep=.028, n=18, sub=6):
    """Moulded rubber hose. r may vary along its length; both ends are open."""
    q = catmull(pts, sub)
    a, b = q[1] - q[0], q[-2] - q[-1]
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    return (pipe(pts, r, n, sub) if hasattr(r, '__len__') else line(pts, r, n)) - cyl(q[0] - a * .002, q[0] + a * deep, bore, n=n) - cyl(q[-1] - b * .002, q[-1] + b * deep, bore, n=n)


def sheet(path, t, a, b, plane='xz', r=0.):
    """Bent strip metal: a side-view line given thickness t, then drawn from a to b across the plane."""
    from shapely.geometry import LineString
    g = LineString(path).buffer(t / 2, quad_segs=3, cap_style='flat', join_style='round')
    return ext(CS([np.array(g.exterior.coords)[:-1][::-1 if g.exterior.is_ccw is False else 1]]), a, b, plane)


def bands(pts, r, ts, sub=5, L=.012, n=8, e=.0014):
    """Short collars round a cable or hose at fractions ts of its length: tape turns, crimp sleeves, clips."""
    q = catmull(pts, sub)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    out = []
    for t in ts:
        c = np.array([np.interp(t * s[-1], s, q[:, i]) for i in range(3)])
        g = np.array([np.interp(min(t * s[-1] + .004, s[-1]), s, q[:, i]) - np.interp(max(t * s[-1] - .004, 0), s, q[:, i]) for i in range(3)])
        g = g / np.linalg.norm(g) * L / 2
        out.append(cyl(c - g, c + g, r + e, n=n))
    return out


snap_ = lambda p, d, w=.016, h=.018: place(U(rbox((0, 0, .0016), (h, w, .0032), .0010, 4), box((-h * .32, 0, .0034), (h * .26, w * .8, .0034))), p, np.column_stack([(0, 0, 1), np.cross(d, (0, 0, 1)), d]))      # lid catch on a side wall

# ---- radiator, condenser, fans ----------------------------------------------------------------------------------
RX, RW, RH, RT_ = -.6245, .7176, .4493, .0254           # published core of a replacement radiator for this van
R1 = .7995                                               # middle of the crimped seam under the top tank: its front edge in the engine bay photo, 722 mm wide, stands at x -.654 and z .803
RC = R1 - RH / 2
IN, OUT = V(RX + .034, .262, R1 + .0215), V(RX + .034, -.270, R1 - RH - .0225)
flat_ = lambda c, s, at: U([box(V(*c) + V(*q), s) for q in at])
comb = lambda x, z: flat_((x, 0, z), (.0030, .0145, .0125), [(0, y, 0) for y in np.arange(-17, 18) * .0202])      # one tab every 20.2 mm in the photo
port = lambda p, L=.055, r=.0165: turn([(r - .0025, -.012), (r + .0050, -.012), (r + .0012, .0060), (r, .0120), (r, L - .014), (r + .0024, L - .010), (r + .0010, L - .004), (r - .0010, L), (r - .0025, L)], p, (1, 0, 0), 28)
CRY, CRZ = zip((-.40, .0245), (-.26, .0245), (-.17, .0250), (-.10, .0275), (-.03, .0310), (.04, .0335), (.12, .0370), (.20, .0385), (.40, .0385))      # height of the top tank over the seam: it rises toward the hose, read off its upper edge in the photo


def crest(p):
    """The top tank between its two low ends: a round-backed trough turned over."""
    x, y, z = p.T
    h = np.interp(y, CRY, CRZ)
    d = ((np.abs(x - RX) / .0265) ** 2.4 + (np.maximum(z - R1, 0) / h) ** 2.4) ** (1 / 2.4)
    e = np.abs(y + .003) - .283
    a, b = (d - 1) * .024 + .012, e + .012
    return np.maximum(np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - .012, R1 - z)


ta = join(SD(crest, (RX - .028, -.288, R1), (RX + .028, .288, R1 + .041)), sbox((RX, 0, R1 + .0095), (.052, .712, .019), .009), sbox((RX, 0, R1 + .0035), (.0555, .717, .007), .002), scyl(IN - [.030, 0, 0], IN + [.002, 0, 0], .0235, .0205), k=.006)
tb = join(sbox((RX + .004, .002, R1 - RH - .0235), (.060, .574, .043), .016), sbox((RX, 0, R1 - RH - .0165), (.054, .712, .033), .009), sbox((RX, 0, R1 - RH - .0035), (.0555, .717, .007), .002), scyl(OUT - [.030, 0, 0], OUT + [.002, 0, 0], .0230, .0205), scyl((RX - .010, .315, R1 - RH - .018), (RX + .034, .315, R1 - RH - .018), .0100),
          *[scyl((RX + .010, y, R1 - RH - .024), (RX + .038, y, R1 - RH - .024), .0110) for y in (-.045, .105)], k=.009)
MX, MY, MZ = -.6250, (.316, -.319), .8210                 # the pegs of the two top mounts, and where their bushes sit on the tank
tanks = U(cast(ta, .003, .0010) - cyl(IN - [.02, 0, 0], IN + [.01, 0, 0], .0138, n=24), cast(tb, .003, .0010) - cyl(OUT - [.02, 0, 0], OUT + [.01, 0, 0], .0138, n=24), port(IN), port(OUT), [rbox((RX - .0255, y, R1 + .012), (.0040, .0030, .015), .0010, 4) for y in np.linspace(-.24, .24, 7)],
          [cyl((MX, y, R1 + .018), (MX, y, MZ + .0145), .0055, n=14) for y in MY], [cyl((RX, s * .300, R1 - RH - .030), (RX, s * .300, R1 - RH - .050), .0085, .0065, 14) for s in (-1, 1)])
PEGS = (-.2205, -.0705), (.0705, .2805)                                # left and right shroud; the outer left one stands clear of the lower hose's port
tanks += U([rbox((RX + .0420, y, R1 - RH - .0060), (.0300, .0280, .0100), .0020, 6) - box((RX + .0489, y, R1 - RH - .0060), (.0062, .0208, .02)) for q in PEGS for y in q])      # loops for the pegs of the two fan shrouds
drain = U(turn([(0, 0), (.0085, 0), (.0085, .004), (.0055, .006), (.0055, .012), (0, .012)], (RX + .033, .315, R1 - RH - .018), (1, 0, 0), 18), box((RX + .051, .315, R1 - RH - .018), (.013, .0230, .0035)))
K('radiator', 'Radiator', [(flat_((RX, 0, RC), (RT_ - .0008, .0024, RH), [(0, y, 0) for y in np.linspace(-RW / 2 + .008, RW / 2 - .008, 70)]), 'alu'), (flat_((RX, 0, RC), (.0220, RW - .008, .0014), [(0, 0, z) for z in np.linspace(-RH / 2 + .006, RH / 2 - .006, 62)]), 'alu'), (box((RX, 0, RC), (.007, RW - .010, RH)), 'dark_steel'), (tanks, 'plastic'), (drain, 'black'),
  (U([rbox((RX, 0, z), (.0585, .7220, .0070), .0018, 6) for z in (R1, R1 - RH)], [box((RX, s * (RW / 2 + .0004), RC), (.0300, .0024, RH)) for s in (-1, 1)], [box((RX + q * .0142, s * (RW / 2 - .0040), RC), (.0018, .0100, RH - .004)) for s in (-1, 1) for q in (-1, 1)]), 'alu'), (U([comb(RX + q * .0290, z) for q in (-1, 1) for z in (R1 + .001, R1 - RH - .001)]), 'alu'),
  (U([turn([(.0030, 0), (.0100, 0), (.0100, .004), (.0050, .006), (.0050, .022), (.0062, .024), (.0050, .028), (.0030, .028)], (RX + .036, y, R1 - RH - .024), (1, 0, 0), 14) for y in (-.045, .105)]), 'steel')], (-.62, 0, 0), src='pub', fn='Sheds engine heat to the passing air.',
  note='Core is drawn at the published 718 × 449 × 25 mm of a replacement unit. The shape of the top tank, the crimped tabs and the hose ports follow the engine bay photo. The two pipes on the bottom tank feed the transmission fluid cooler inside it.', tol=.0007)


def mt(y, k, h):
    """Rubber bush on the tank's peg, held by a pressed strap that steps down to the radiator support, is bolted there and hooks into a slot. k, h: how far bolt and hook stand beside the peg."""
    c = V(MX, y, MZ)
    bush_ = turn([(.0058, -.0015), (.0165, -.0015), (.0168, .0040), (.0195, .0055), (.0195, .0100), (.0172, .0112), (.0150, .0098), (.0130, .0098), (.0118, .0128), (.0095, .0136), (.0058, .0128)], c, (0, 0, 1), 32)
    path = [(-.598, .0100), (-.6495, .0100), (-.6540, .0078), (-.6562, .0025), (-.6580, -.0118), (-.6620, -.0157), (-.6840, -.0165), (-.6920, -.0235), (-.6965, -.0300)]
    strip = sheet([(x, c[2] + z + .0013) for x, z in path], .0026, -.027, .027)
    plan = U(cyl((c[0], 0, .5), (c[0], 0, 1), .0212, n=36), ext([(-.632, -.0205), (-.632, .0205), (-.6470, .0155), (-.6600, .0155), (-.6800, .0160), (-.6880, .0080), (-.6900, .0052), (-.6970, .0052), (-.6970, -.0052), (-.6900, -.0052), (-.6880, -.0080), (-.6800, -.0160), (-.6600, -.0155), (-.6470, -.0155)], .5, 1, 'xy', .0015))
    st = (strip ^ plan) + U([rbox((-.6700, s * .0150, c[2] - .0125), (.0230, .0018, .0070), .0008, 4) for s in (-1, 1)])
    st = st.refine_to_length(.004).warp_batch(lambda v: np.column_stack([v[:, 0], v[:, 1] + y + np.interp(-v[:, 0], [.650, .668, .693], [0, k, h]), v[:, 2]]))
    st = st - cyl((c[0], y, .7), (c[0], y, 1), .0178, n=36) - cyl((-.668, y + k, .7), (-.668, y + k, .9), .0037, n=14)
    st += turn([(.0174, .0100), (.0174, .0148), (.0188, .0156), (.0203, .0142), (.0208, .0100)], c, (0, 0, 1), 36)
    return bush_, st, (-.668, y + k, c[2] - .0130)


m1, m2 = mt(MY[0], .0050, .0060), mt(MY[1], -.0038, -.0043)
K('radiator_mounts', 'Radiator top mounts', [(U(m1[0], m2[0]), 'rubber'), (U(m1[1], m2[1]), 'rust')], (-.70, 0, .34), fn='Rubber bushings that let the radiator float while the body shakes.', seats={0: [m1[2], m2[2]]})
CX = RX - .047
cz_ = np.linspace(-.182, .182, 32)
hp = lambda y, r, z0=-.193, z1=.193: turn([(0, z0), (r * .7, z0), (r, z0 + .003), (r, z1 - .003), (r * .7, z1), (0, z1)], (CX, y, RC), (0, 0, 1), 18)
cbk = [(CX - .0095, s * .3080 + .006, RC + q * .176) for s in (-1, 1) for q in (-1, 1)]
K('condenser', 'A/C condenser', [(flat_((CX, .006, RC), (.0125, .640, .0034), [(0, 0, z) for z in cz_]), 'alu'), (flat_((CX, .006, RC), (.0105, .0014, .366), [(0, y, 0) for y in np.linspace(-.310, .310, 76)]), 'alu'), (box((CX, .006, RC), (.003, .636, .366)), 'dark_steel'),
  (U(hp(.335, .0100), hp(-.3200, .0095), hp(-.3390, .0085, -.150, .120), [box((CX, -.3300, RC + z), (.0060, .014, .012)) for z in (-.120, .095)], [box((CX, .006, RC + s * .1890), (.0160, .642, .0030)) for s in (-1, 1)],
     [rbox((CX, .3440, z), (.0170, .0140, .0240), .0020, 6) for z in (.680, .430)], turn([(0, 0), (.0062, 0), (.0062, .006), (0, .006)], (CX, -.3390, RC - .155), (0, 0, 1), 6)), 'alu_rough'),
  (U([box(V(*q) + V(.0011, 0, 0), (.0022, .024, .022)) for q in cbk], [box((CX - .0030, q[1] + (.016 if q[1] > 0 else -.013), q[2]), (.0140, .0160, .0160)) for q in cbk]) - U([cyl(V(*q) - V(.01, 0, 0), V(*q) + V(.0021, 0, 0), .0034, n=14) for q in cbk]), 'dark_steel')], (-.90, 0, 0), src='est', fn='Cools compressed refrigerant back to a liquid.',
  note='The owner’s manual drawing shows it ahead of the radiator. Size is estimated. Flat tubes between two header pipes with a slim dryer alongside, the way Toyota draws a Camry condenser of these years.', seats={0: cbk})
FX_ = RX + .060
fz_ = RC - .02


def blade(r0, r1, n=6):
    """One fan blade as a loft: broad and steep at the hub, flatter at the tip, swept back and cambered."""
    vs, m = [], 8
    for i, t in enumerate(np.linspace(0, 1, n)):
        r, ch, a, sw = r0 + (r1 - r0) * t, .036 + .024 * t, math.radians(50 - 27 * t), -.34 * t ** 1.6
        for u, w in [(-.5, 0), (-.25, .10), (.05, .13), (.32, .08), (.5, 0), (.32, .045), (.05, .075), (-.25, .055)]:
            s, h = u * ch, w * ch
            th = sw + (s * math.cos(a) - h * math.sin(a)) / r
            vs.append((r * math.cos(th), r * math.sin(th), s * math.sin(a) + h * math.cos(a)))
    f = []
    for i in range(n - 1):
        for j in range(m):
            a, b, k = i * m + j, i * m + (j + 1) % m, m
            f += [[a, b, b + k], [a, b + k, a + k]]
    f += [[0, j + 1, j] for j in range(1, m - 1)] + [[(n - 1) * m, (n - 1) * m + j, (n - 1) * m + j + 1] for j in range(1, m - 1)]
    s = solid(vs, f)
    return s if s.volume() > 0 else solid(vs, [q[::-1] for q in f])


def fan(y, r):
    """Moulded fan with a rim joining the blade tips. Its cup-shaped hub covers most of the motor."""
    c, h = V(FX_, y, fz_), r * .27
    F = np.column_stack([(0, 1, 0), (0, 0, 1), (1, 0, 0)]).astype(float)
    bl = [place(blade(h - .003, r - .0015), c, F @ rot('z', 360 / 7 * i)) for i in range(7)]
    hub = turn([(h - .003, -.018), (h, -.018), (h, .0110), (h - .005, .0165), (.0200, .0185), (.0165, .0150), (0, .0150), (0, .0115), (h - .008, .0125), (h - .003, .0085)], c, (1, 0, 0), 36)
    hub += U([place(box((h * .76, 0, .0130), (h * .42, .0024, .0080)), c, F @ rot('z', 360 / 7 * i + 12)) for i in range(7)])
    rim_ = turn([(r - .0028, -.0110), (r - .0004, -.0120), (r - .0004, .0110), (r - .0028, .0110)], c, (1, 0, 0), 56)
    mot = turn([(0, -.0400), (.0110, -.0400), (.0120, -.0370), (.0310, -.0365), (.0335, -.0340), (.0335, -.0225), (.0320, -.0215), (.0320, .0040), (.0290, .0070), (.0070, .0075), (.0070, .0120), (0, .0120)], c, (1, 0, 0), 32)
    return U(bl, hub, rim_), mot


f1, f2 = fan(-.1755, .150), fan(.1755, .140)


def bay_(y, r, wy, stator):
    """One fan's place in its shroud: ring with a rolled lip, arms that hold the motor, and its plug. stator: ten thin vanes, else three broad arms with wide openings between them."""
    c = V(FX_, y, fz_)
    g = [turn([(r + .0040, -.026), (r + .0110, -.030), (r + .0135, -.030), (r + .0075, -.022), (r + .0066, .0120), (r + .0090, .0160), (r + .0080, .0180), (r + .0040, .0150)], c, (1, 0, 0), 56), turn([(.0350, -.0335), (.0420, -.0335), (.0420, -.0215), (.0350, -.0215)], c, (1, 0, 0), 32)]
    at = lambda R, a: c + V(-.0275, R * math.cos(a), R * math.sin(a))
    if stator:
        for i in range(10):
            a, b = math.radians(9 + 36 * i), math.radians(9 + 36 * i - 14)
            q = [at(.0400, a), at(r * .55, (a + b) / 2 + .03), at(r + .0070, b)]
            g += [M.batch_hull([rbox(p, (.0110, .0032, .0032), .0014, 4) for p in (u, v)]) for u, v in zip(q, q[1:])]
    else:
        arm = lambda m: ext(outline([(y + R * math.cos(m + s / R * w), fz_ + R * math.sin(m + s / R * w)) for s, R, w in ((-1, .0380, .017), (-1, .080, .013), (-1, r + .0075, .026), (1, r + .0075, .026), (1, .080, .013), (1, .0380, .017))]), FX_ - .0310, FX_ - .0270, 'yz')
        g += [arm(math.radians(m)) for m in (90, 210, 330)]
    e = [at(.0385, math.radians(45 + s)) for s in (90, 210, 330)]
    p = c + V(.0010, wy * (r + .0140) * .72, (r + .0140) * .72)
    pl = conn(p, (1, 0, 0), (0, 0, 1), .021, .015, .0165, wire=.004)
    wire = pipe([c + V(-.0300, .0360 * wy * .7, .0360 * .7), c + V(-.0235, r * .55 * wy * .7, r * .55 * .72), c + V(-.0245, r * .96 * wy * .71, r * .96 * .71), p + V(-.0100, 0, 0)], .0024, 6, 4)
    return g, pl, wire, e


SHW, SHH, SHZ = .3460, .4300, .5700                                    # one shroud: width, height (1.24 times the width in Toyota's drawing) and middle


def pan_(y, r):
    """Flat tray that lies against the radiator: raised rim all round, floor that falls toward the fan's opening, two pegs below."""
    x0 = FX_ - .0066                                                   # its back
    m = rbox((x0 - .0110, y, SHZ), (.0220, SHW, SHH), .007) - rbox((x0 - .0135, y, SHZ), (.0220, SHW - .0050, SHH - .0050), .005)
    m += box((x0 - .0210, y, SHZ + SHH / 2 - .0040), (.0026, SHW - .006, .0080)) + box((x0 - .0210, y, SHZ - SHH / 2 + .0040), (.0026, SHW - .006, .0080))
    m += turn([(r + .0040, .0085), (r + .0190, 0), (r + .0205, .0016), (r + .0060, .0105)], (x0 - .0005, y, fz_), (1, 0, 0), 56)        # the floor's slope up to the ring
    m += U([box((x0 + .0015, y + s * q, SHZ), (.0060, .0026, SHH * .94)) for s in (-1, 1) for q in (SHW / 2 - .010,)] + [box((x0 + .0015, y, SHZ + z), (.0060, SHW - .022, .0026)) for z in (-SHH / 2 + .012, SHH / 2 - .012)] + [box((x0 + .0015, y + s * .115, SHZ + z), (.0060, .0026, .050)) for s in (-1, 1) for z in (-SHH / 2 + .036, SHH / 2 - .036)])
    m += U([M.batch_hull([box((x0 - .0045, q, SHZ - SHH / 2 + .0030), (.0045, .0200, .0100)), box((x0 - .0045, q, SHZ - SHH / 2 - .0230), (.0035, .0110, .0020))]) for q in PEGS[y > 0]])
    return m - cyl((-.8, y, fz_), (-.5, y, fz_), r + .0055, n=56)


b1, b2 = bay_(-.1755, .150, 1, True), bay_(.1755, .140, -1, False)


def tab(y, h):
    """Upright tab behind the tank with a square eye round its bolt."""
    z = SHZ + SHH / 2 - .006
    b = z + h - .017
    return U(rbox((FX_ - .014, y, z + h / 2 - .004), (.0050, .022, h + .008), .002, 6), [box((FX_ - .0100, y + s * .0098, z + h * .38), (.0060, .0022, h * .76)) for s in (-1, 1)], ext(CS.square((.0205, .0205), True).translate((y, b)) - CS.square((.0150, .0150), True).translate((y, b)), FX_ - .0190, FX_ - .0140, 'yz')) - cyl((-.7, y, b), (-.5, y, b), .0034, n=14)


def clip_(y):
    """The high clip at the driver end: two ribs under a round cap reach forward and rest on the tank."""
    z = crest_z(y) + .0008
    side = ext(outline([(FX_ - .0120, z - .030), (FX_ - .0120, z + .0250), (FX_ - .0200, z + .0265), (FX_ - .0320, z + .0190), (RX + .0040, z + .0045), (RX + .0040, z), (RX + .0160, z - .0010), (RX + .0312, z - .0040), (RX + .0312, z - .030)][::-1], .0012), -.0012, .0012, 'xz')
    cap = sheet([(FX_ - .0120, z + .0170), (FX_ - .0125, z + .0250), (FX_ - .0200, z + .0265), (FX_ - .0320, z + .0190)], .0022, y - .0098, y + .0098)
    return U([side.translate([0, y + s * .0098, 0]) for s in (-1, 1)], cap, rbox((FX_ - .014, y, (SHZ + SHH / 2 - .008 + z + .0240) / 2), (.0050, .0210, z + .0320 - SHZ - SHH / 2), .001, 6)) - cyl((-.7, y, z + .0050), (-.5, y, z + .0050), .0034, n=14)


crest_z = lambda y: R1 + float(np.interp(y, CRY, CRZ))
TABS = ((.0425, .0640), (.3180, .0300), (-.0428, .0640))                # the third eye, by the passenger's mount, stands low behind the tank: the photo does not show it
teye = [(FX_ - .0115, y, SHZ + SHH / 2 - .006 + h - .017) for y, h in TABS]
boss_ = lambda y, z: cyl((RX + .0240, y, z), (FX_ - .0172, y, z), .0068, n=12) - cyl((RX + .0300, y, z), (FX_, y, z), .0034, n=12)
fnote = 'Two shrouds, one behind each fan, as in Toyota’s own drawings (16711-0A070 with ten thin vanes, 16711-0A090 with three broad arms). The engine bay photo shows three of their four upper eyes. Which of the two sits on which side is estimated.'
K('fan_shroud', 'Fan shroud, left', [(U(pan_(-.1755, .150), b1[0], tab(*TABS[2]), clip_(-.2660)), 'plastic'), (b1[1][0], 'black'), (U(b1[2], b1[1][1]), 'loom'), (U([screw(p + V(.0055, 0, 0), (1, 0, 0), .0042) for p in b1[3]]), 'steel')], (-.42, -.10, .02), src='est',
  fn='Makes the left fan pull through its half of the radiator core.', note=fnote, seats={0: [teye[2], (FX_ - .0115, -.2660, crest_z(-.2660) + .0058)], 1: [V(FX_ + .0175, -.1755 + .164 * .72, fz_ + .164 * .72)]}, tol=.0007)
K('fan_shroud_2', 'Fan shroud, right', [(U(pan_(.1755, .140), b2[0], tab(*TABS[0]), tab(*TABS[1])), 'plastic'), (b2[1][0], 'black'), (U(b2[2], b2[1][1]), 'loom'), (U([screw(p + V(.0055, 0, 0), (1, 0, 0), .0042) for p in b2[3]]), 'steel')], (-.42, .10, .02), src='est',
  fn='Makes the right fan pull through its half of the radiator core.', note=fnote, seats={0: [teye[0], teye[1]], 1: [V(FX_ + .0175, .1755 - .154 * .72, fz_ + .154 * .72)]}, tol=.0007)
put('fan_l', 'Radiator fan, left', C_, [(f1[0], 'black'), (f1[1], 'dark_steel')], ex=(-.27, -.06, .03), tag=dict(anim='fan', c=[FX_, -.1755, float(fz_)]), fn='Electric fan for low speed and idle.', note='The owner’s manual drawing shows two. Size is estimated.', seats={0: [(FX_ + .0150, -.1755, fz_)]}, tol=.0007)
put('fan_r', 'Radiator fan, right', C_, [(f2[0], 'black'), (f2[1], 'dark_steel')], ex=(-.27, .06, .03), tag=dict(anim='fan', c=[FX_, .1755, float(fz_)]), fn='Second fan, mainly for the air conditioning.', note='The owner’s manual drawing shows two. Size is estimated.', seats={0: [(FX_ + .0150, .1755, fz_)]}, tol=.0007)

# ---- coolant ----------------------------------------------------------------------------------------------------
def dent(m, i, by=.0008):
    """Where hose m would run into engine part i, it lies on it instead"""
    from registry import PARTS
    for q, _ in PARTS[i]['geo']:
        m = m - U(q, q.translate([0, 0, by]), q.translate([0, by, 0]), q.translate([-by, 0, 0]))
    return max(m.decompose(), key=lambda q: q.volume())


def clear(m, *ids):
    """m without the scraps that reach into these engine parts"""
    from registry import PARTS
    for i in ids:
        a = np.array(m.bounding_box())
        for q, _ in PARTS[i]['geo']:
            for c in q.decompose():
                b = np.array(c.bounding_box())
                if (a[:3] < b[3:]).all() and (b[:3] < a[3:]).all():
                    m = m - c
    return U([c for c in m.decompose() if c.volume() > 2e-9])


N0, ND = eport('water_outlet', (-.0960, .0115, .0850), (-.0260, .0038, -.0110))  # the end of the hose neck of the water outlet, the way it points,
N0 = N0 - ND * .0350                                                    # and where its smooth part begins
up = [N0 + ND * q for q in (0, .018, .035)] + [V(*q) for q in ((-.2355, .3155, .8380), (-.3175, .3188, .8320), (-.3725, .3293, .8180), (-.4020, .3458, .8050), (-.4320, .3198, .8100), (-.4660, .2840, .8200), (-.5010, .2672, .8240), (-.5400, .2625, .8215))] + [IN + [.026, 0, 0]]
hu = pipe(up, [.0202] * 3 + [.0215, .0232, .0235, .0230, .0215, .0210, .0208, .0205, .0205], 20, 5) - cyl(N0 - ND * .002, N0 + ND * .0345, .0172, n=48) - cyl(N0 + ND * .0212, N0 + ND * .0358, .0181, n=48) - cyl(IN - [.002, 0, 0], IN + [.056, 0, 0], .0172, n=20)
K('hose_upper', 'Upper radiator hose', [(clear(dent(dent(dent(hu, 'valve_cover_f'), 'timing_cover_i'), 'timing_cover_u'), 'water_outlet'), 'rubber')], (-.30, .14, .85), fn='Hot coolant from engine to radiator.', note='Traced from the photo, with the thicker sleeve behind the S-bend. Port size from a published replacement radiator. It starts on the water outlet where the photo shows it.', seats={0: [(-.5545, .2632, .8420), N0 + ND * .028 + V(0, 0, .0215)]})
P0, PD = eport('inlet_pipe', (0, 0, .174), (0, 0, 1))                   # open end of the pipe to the thermostat
hcl = [((-.548, .2630, .820), (1, 0, 0), .0207), (N0 + ND * .012, ND, .0204), (P0 - PD * .0150, PD, .0204), (OUT + [.042, 0, 0], (1, 0, 0), .0207)]
K('hose_clamps', 'Hose clamps', [(U([clamp(*c, .0095, (0, s, 1)) for c, s in zip(hcl, (-.5, .3, -1, .5))]), 'steel')], (-.34, .04, 1.02), fn='Spring clamps that keep squeezing as the hoses heat, cool and age.', seats={0: [ctop(p, d, r) for p, d, r in hcl]})
lo = [OUT + [.026, 0, 0]] + [V(*q) for q in ((-.5400, -.2700, .3250), (-.5050, -.2700, .3720), (-.4700, -.2700, .4370), (-.4380, -.2675, .4970), (-.4090, -.2580, .5460), (-.3930, -.2330, .5880), (-.3860, -.1970, .6110), (-.3790, -.1650, .6240), (-.3650, -.1400, .6370), (-.3420, -.1230, .6500))] + [P0, P0 - PD * .0270]
K('hose_lower', 'Lower radiator hose', [(pipe(lo, [.0205, .0205, .0212, .0216, .0218, .0218, .0218, .0218, .0218, .0216, .0212, .0202, .0202], 20, 5) - cyl(OUT - [.002, 0, 0], OUT + [.056, 0, 0], .0172, n=20) - cyl(P0 + PD * .002, P0 - PD * .036, .0153, n=48) - cyl(P0 - PD * .0100, P0 + PD * .0010, .0174, n=48), 'rubber')], (-.42, -.20, .16), fn='Cooled coolant back to the engine.', note='The top half is traced from the photo and ends on the pipe to the thermostat. The run down to the radiator is hidden.', seats={0: [(-.553, -.270, .3445), P0 - PD * .012 + V(0, 0, .0215)]})
G0, GD = eport('intake_nipple')                                         # hot coolant leaves the intake manifold here
B0, BD = eport('inlet_housing', (-.0058, -.2890, .0844), (0, -1, 0))   # and comes back from the heater on this pipe of the water inlet housing
h1 = [G0 + GD * .0045, G0 + GD * .0262, (-.0670, -.1700, .7330), (-.0670, -.2150, .7280), (-.0450, -.2550, .7150), (.0100, -.2680, .7000), (.0800, -.2620, .7000), (.1600, -.2100, .7050), (.2200, -.1500, .7100), (.2800, -.1000, .7130), (.3300, -.0500, .7200)]      # round the throttle body, whose idle valve hangs down to .705
h2 = [B0 - BD * .026, B0, (-.0907, -.2000, .6980), (-.0880, -.2350, .6920), (-.0620, -.2750, .6800), (0, -.2900, .6700), (.0800, -.2830, .6680), (.1600, -.2350, .6700), (.2200, -.1750, .6720), (.2800, -.1300, .6760), (.3300, -.0900, .6800)]


def endclamps(pts, r, w=.008, up=(0, 0, 1), s=.014, sub=6, which=(0, 1)):
    """A spring clamp near each end of a hose, with the crown of each one as its service spot."""
    q = catmull(pts, sub)
    out = []
    for e in [((q[0], q[1]), (q[-1], q[-2]))[i] for i in which]:
        d = (e[1] - e[0]) / np.linalg.norm(e[1] - e[0])
        out.append((clamp(e[0] + d * s, d, r, w, up), ctop(e[0] + d * s, d, r, up)))
    return [o[0] for o in out], [o[1] for o in out]


TE1, TED = V(-.0670, -.2085, .7287), unit((0, -1, -.11))                 # tee in the heater feed for the throttle body
tee = [cyl(TE1 - TED * .0165, TE1 + TED * .0165, .0136, n=28) + cyl(TE1 - TED * .0165, TE1 - TED * .0135, .0146, n=28) + cyl(TE1 + TED * .0135, TE1 + TED * .0165, .0146, n=28), turn([(0, 0), (.0050, 0), (.0050, .0170), (.0036, .0170), (.0036, .0220), (.0041, .0226), (.0041, .0234), (.0036, .0250), (.0036, .0270), (0, .0270)], TE1, (0, 0, -1), 18)]
k1, k2 = endclamps(h1, .0118, up=(0, .5, 1)), endclamps(h2, .0118, up=(0, -.5, 1))
K('heater_hoses', 'Heater hoses', [(U(tubing(h1, .0120, .0096, .024, n=18) - tee[0], tubing(h2, .0118, .0094, .028, n=18), M.batch_hull([rbox((.1330, -.2320, .7030), (.012, .034, .034), .003, 4), rbox((.1330, -.2600, .6690), (.012, .034, .034), .003, 4)])), 'rubber'), (U(k1[0], k2[0]), 'steel'), (U(tee), 'plastic')], (.12, 0, .98), src='est', fn='Send hot coolant to the heater core behind the dash.', note='One comes from the intake manifold, the other goes back to the water inlet housing. Routing is estimated. So is the tee for the throttle body.', seats={0: k1[1] + k2[1]})
W1, W1D = eport('water_hose', (-.0567, -.0056, .0624), (-.9554, -.0788, .2846))      # the ends of the bench's three short hoses, and the way they point
W2, W2D = eport('water_hose_2', (-.0620, .0060, .1082), (-.9677, .0002, .2520))
W3, W3D = eport('air_assist_hose', (-.0542, -.0022, .0800), (-.9457, .0101, .3248))
RL, RLD = eport('inlet_housing', (.0388, -.2240, .0078), (.5, -.866, 0))      # the thin pipe low on the water inlet housing
AS, ASD = V(-.1205, -.0690, .7190), unit((.06, -.97, -.22))              # where the air goes into the lower intake manifold
wt = [[W1 - W1D * .0120, W1, (-.0565, -.1920, .6885), (-.0645, -.2035, .6925), (-.0670, -.2085, .7020), (-.0670, -.2085, .7120)],
      [W2 - W2D * .0120, W2, (.0380, -.2260, .6670), (.0200, -.2360, .6620), (-.0050, -.2320, .6500), (-.0280, -.2100, .6320), (-.0400, -.1750, .6160), (-.0460, -.1400, .6095), RL + RLD * .0220, RL + RLD * .0020, RL - RLD * .0190],
      [W3 - W3D * .0120, W3, (-.0265, -.2125, .6765), (-.0519, -.2202, .6651), (-.0769, -.2052, .6556), (-.0985, -.1831, .6588), (-.1125, -.1602, .6737), (-.1152, -.1361, .6930), (-.1160, -.1087, .7081), AS + ASD * .0260, AS + ASD * .0070]]
wr = ((.0072, .0036), (.0080, .0048), (.0090, .0058))
wk = [endclamps(q, r, .008, up=u, s=.012, which=(1,)) for q, (r, _), u in zip(wt, wr, ((0, -1, 0), (0, -.3, -1), (-.3, -1, 0)))]
stub = turn([(0, -.0060), (.0058, -.0060), (.0058, .0010), (.0088, .0010), (.0088, .0030), (.0058, .0032), (.0058, .0200), (.0066, .0212), (.0066, .0222), (.0058, .0240), (.0056, .0250), (0, .0250)], AS, ASD, 24)
K('throttle_hoses', 'Throttle body hoses', [(clear(U([tubing(q, r, b, .023, 20) for q, (r, b) in zip(wt, wr)], loose('water_hose', 'water_hose_2', 'air_assist_hose')), 'inlet_housing', 'throttle_body', 'thermostat') - tee[1], 'rubber'),
  (U([k[0][0] for k in wk], clear(stub, 'intake_lower'), clear(U(loose('water_clamp', 'water_clamp_2', 'air_clamp')), 'throttle_body')), 'steel')], (.02, -.30, .90), src='est',
  fn='Two thin ones lead warm coolant through the floor of the throttle body, so it does not ice up. The third brings air from ahead of the plate to the tips of the injectors, where it breaks up the fuel.',
  note='Toyota’s page of the throttle body (ACRM033V2 10-9) shows the three hoses with their clamps, cut off. Where they go is not shown: here one water hose hangs on the heater feed, the other on the thin pipe of the water inlet housing that has its size, and the air goes into the end of the lower intake manifold. All three ways are estimated.',
  seats={0: [k[1][0] for k in wk] + [eport(i)[0] + V(0, 0, .0090) for i in ('water_clamp', 'water_clamp_2', 'air_clamp')]})
PARTS['throttle_hoses']['ways'] = [unit((-.40, -.85, .35))]
hb = [(-.0900, .4120, .7210), (-.1180, .4120, .7370), (-.1690, .4125, .7738), (-.2060, .4170, .7930), (-.2300, .4205, .7985), (-.2510, .4235, .7950), (-.2720, .4240, .7820), (-.2870, .4235, .7600), (-.2960, .4220, .7370), (-.3060, .4195, .7160), (-.3230, .4145, .7030), (-.3440, .4055, .7090), (-.3660, .3810, .7130), (-.3880, .3500, .7240)]
kb = endclamps(hb, .0082, .007)
K('slim_hose', 'Slim hose beside the upper hose', [(U(tubing(hb, .0082, .0060, n=14), bands(hb, .0082, (.30, .62), 6, .010, 14, .0012)), 'rubber'), (U(kb[0]), 'steel')], (-.12, .30, .92), note='Traced from the photo. Where each end goes is hidden, so its job is not identified.', seats={0: kb[1]})
O0, OD = eport('water_outlet', (-.01605, .0045, .1419), (0, 1, 0))           # small nipple under the cap
BN, BA = V(-.2290, .6225, .8200), unit((.51, -.58, .63))                # inlet of the narrow bottle
ho = [O0 + OD * .0112, O0 + OD * .0230] + [V(*q) for q in ((-.0880, .3860, .8690), (-.1160, .4330, .8710), (-.1400, .4860, .8710), (-.1750, .5393, .8660), (-.1950, .5753, .8530), (-.2110, .6020, .8400))] + [BN + BA * .0215, BN + BA * .0055]
ko = endclamps(ho, .0068, .006, s=.008)
K('overflow_hose', 'Overflow hose', [(clear(tubing(ho, [.0060, .0060] + [.0070] * 8, .0046, .014, 14), 'water_outlet', 'radiator_cap'), 'rubber'), (clear(U(ko[0]), 'water_outlet'), 'steel')], (-.10, .34, 1.12), fn='When hot coolant expands past the cap, it travels through this hose and is drawn back later.', seats={0: ko[1]})


def sloft(z0, c0, s0, z1, c1, s1, r=.010):
    """Blow-moulded body: a rounded rectangle at z0 that changes evenly into another one at z1."""
    c0, s0, c1, s1 = map(lambda q: np.asarray(q, float), (c0, s0, c1, s1))

    def f(p):
        t = np.clip((p[:, 2] - z0) / (z1 - z0), 0, 1)[:, None]
        q = np.abs(p[:, :2] - c0 - (c1 - c0) * t) - (s0 + (s1 - s0) * t) / 2 + r
        x = np.hypot(np.maximum(q[:, 0], 0), np.maximum(q[:, 1], 0)) + np.minimum(q.max(1), 0)
        y = np.maximum(z0 - p[:, 2], p[:, 2] - z1) + r
        return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r
    return SD(f, np.append(np.minimum(c0 - s0 / 2, c1 - s1 / 2), z0), np.append(np.maximum(c0 + s0 / 2, c1 + s1 / 2), z1))


def bottle(body, plane, extra, seats, marks=(), k=.006, k0=.014):
    """Blown tank with bolt ears. The ridge is the pinched mould line, where a plane cuts its skin."""
    b = join(body, k=k0)
    m = U(cast(join(b, *extra, k=k), .0026, .0010), cast(grow(b, .0022), .004, .0010) ^ box(plane[0], (.5, .5, .0020), frame(plane[1])), marks)
    return U([m - U([cyl(V(*q), V(*q) + V(0, 0, .03), .0092, n=20) for q in seats] + [cyl(V(*q) - V(0, 0, .012), V(*q) + V(0, 0, .002), .0034, n=12) for q in seats])])


bs_ = [(-.2010, .6010, .7850)]
BO, BR_ = V(-.2350, .6160, 0), rot('z', -22)
bt = bottle([cut(sloft(.655, (0, 0), (.051, .064), .800, (0, 0), (.053, .066), .012).at(BO, BR_), sbox((-.1815, .6160, .6426), (.20, .20, .10), .004, rot('y', -32)), k=.006)], ((-.2350, .6160, .75), BR_ @ V(1, 0, 0)), [scyl((-.2310, .6235, .790), (-.2300, .6230, .8160), .0150, .0125), scyl((-.2030, .6030, .7730), (-.2010, .6010, .7870), .0098), srod((-.2010, .6010, .779), (-.2210, .6100, .760), .0045)], bs_)
bt += turn([(0, -.0060), (.0110, -.0060), (.0110, .0020), (.0070, .0035), (.0046, .0045), (.0046, .0160), (0, .0160)], BN, BA, 18)
bt += U([ribbon([(-.2560, .6250, z), (-.2740, .6330, z), (-.2895, .6390, z)], (0, 0, 1), .0160, .0030) for z in (.705, .765)])      # webs to the reservoir beside it
K('overflow_bottle', 'Narrow bottle on the overflow hose', [(bt, 'tank')], (-.18, .46, .98), fn='Catches coolant pushed out through the radiator cap.', note='Clear in the photo, but the owner’s manual drawing does not label it. It may be one unit with the coolant reservoir.', seats={0: bs_})
cs_ = [(-.2830, .6330, .8060), (-.2830, .6770, .8060)]
CP = V(-.3150, .6755, .8440)                                           # its cap
cpl = [(-.3860, .6225), (-.2920, .6225), (-.2920, .6860), (-.3440, .6860), (-.3860, .6440)]
co = bottle([splate(cpl, .670, .812, 'xy', .013), sloft(.770, (-.330, .6550), (.064, .056), .830, (-.324, .6600), (.056, .048), .012)], ((-.339, .6545, .745), (0, 1, 0)),
            [scyl((-.3230, .6700, .806), (-.3160, .6750, .842), .0215, .0205), *[scyl(V(*q) - V(0, 0, .012), q, .0092) for q in cs_]], cs_, [box((-.355, .6235, z), (.022, .0050, .0014)) for z in (.700, .775)])
K('overflow', 'Coolant reservoir', [(co, 'tank'), (knurl(U(turn([(.0205, -.0020), (.0244, -.0020), (.0244, .0110), (.0220, .0150), (.0160, .0165), (0, .0155), (0, .0120), (.0205, .0120)], CP, (.08, .03, 1), 36), place(rbox((0, 0, .0160), (.0060, .030, .0050), .0016, 4), CP, frame((.08, .03, 1)))), CP - V(0, 0, .002), (.08, .03, 1), .0246, .014, 22, .0010), 'plastic'),
  (U(turn([(0, 0), (.0034, 0), (.0034, .012), (.0044, .014), (.0034, .017), (0, .017)], CP + V(.0150, -.0100, .0040), (.75, -.6, .25), 12)), 'white')], (-.30, .55, .84), fn='Takes up coolant as it expands and returns it as it cools. The system holds 10.4 liters.', note=OWNER, seats={0: cs_})
ws_ = [(-.4560, .5310, .7880), (-.4030, .5310, .7880)]
wpl = [(-.4940, .5410), (-.3930, .5410), (-.3930, .6470), (-.3500, .6910), (-.3400, .7020), (-.3920, .7020), (-.4030, .6950)]      # upper part from above: its front runs along the support's slanted end, its outboard edge is read from the photo
WC = V(-.4370, .5975, .8110)                                           # its cap
wa = bottle([sloft(.560, (-.455, .580), (.076, .080), .710, (-.440, .578), (.080, .072), .014), splate(wpl, .690, .8060, 'xy', .013)], ((-.434, .6125, .70), (.96, 0, .27)),
            [scyl((-.4410, .5920, .782), (-.4375, .5970, .8110), .0280, .0262), *[scyl(V(*q) - V(0, 0, .014), q, .0092) for q in ws_]], ws_, [box((-.4760, .560, z), (.0060, .022, .0014)) for z in (.740, .715, .690)], k0=.003)
wa -= cyl((-.4170, .6260, .5500), (-.4170, .6260, .6150), .0135, n=20)
wa -= cyl((-.4400, .5650, .6000), (-.4000, .5650, .6000), .0090, n=20)
wp_ = conn((-.4170, .6280, .6000), (0, 1, 0), (0, 0, 1), .017, .013, .0140, wire=.004)
WD = (.15, .04, 1)
wcap = U(turn([(.0262, -.0020), (.0325, -.0020), (.0340, .0010), (.0340, .0055), (.0305, .0095), (.0200, .0088), (.0178, .0066), (0, .0066), (0, .0034), (.0262, .0034)], WC, WD, 40), place(rbox((0, 0, .0098), (.0080, .0440, .0090), .0024, 6), WC, frame(WD) @ rot('z', 115)), rbox(WC + V(.0315, .0070, -.0035), (.0110, .0140, .0032), .0012, 4))
K('washer', 'Washer fluid tank', [(wa, 'tank'), (wcap, 'plastic'), (U(turn([(0, 0), (.0118, 0), (.0118, .036), (.0095, .0400), (.0095, .0520), (0, .0520)], (-.4170, .6260, .5620), (0, 0, 1), 20), cyl((-.4170, .6260, .5700), (-.4260, .6090, .5700), .0045, n=10), wp_[0]), 'black'), (wp_[1], 'loom')], (-.44, .60, .52), fn='Feeds the windshield and rear window washers.', note=OWNER + ' The lower half is hidden.', seats={0: ws_, 1: [(-.4170, .6420, .6000)]})
# pump of the rear washer on the same tank, 85340-08010: a barrel on a flange with two ears, its cone in the wall of the tank
rw = lambda x, y=0., z=0.: V(-.4085 + x, .5650 + y, .6000 + z)
rwb = U(turn([(0, -.0130), (.0050, -.0130), (.0082, 0), (.0160, 0), (.0160, .0035), (.0132, .0045), (.0132, .0480), (.0110, .0510), (0, .0510)], rw(0), (1, 0, 0), 30), M.batch_hull([cyl(rw(0, s * .0195), rw(.0035, s * .0195), .0056, n=16) for s in (-1, 1)]) - U([cyl(rw(-.01, s * .0195), rw(.01, s * .0195), .0020, n=10) for s in (-1, 1)]), cyl(rw(.0110, 0, -.0100), rw(.0110, 0, -.0260), .0032, n=14), cyl(rw(.0110, 0, -.0210), rw(.0110, 0, -.0230), .0040, n=14))
rwp = conn(rw(.0400, 0, .0110), (0, 0, 1), (1, 0, 0), .015, .011, .0140, wire=.003)
K('rear_washer_pump', 'Rear washer pump', [(U(rwb, rwp[0]), 'black'), (rwp[1], 'loom')], (-.20, .60, .30), fn='Sends washer fluid through 4.7 meters of hose to the back window.', note='After Toyota’s own drawing (85340-08010). Toyota gives it a pump and a motor of its own. Its place on the tank is estimated; the hoses, 3280, 1140 and 260 mm by Toyota’s list, are not drawn.', seats={0: [rw(.0035, s * .0195) for s in (-1, 1)], 1: [rw(.0400, 0, .0250)]})

# ---- power steering ---------------------------------------------------------------------------------------------
pl_ps = lambda g: [(-.0620 - g, .6100 + g), (-.1860 + g, .6100 + g), (-.1860 + g, .6900 - g), (-.0620 - g, .6900 - g)]
PC = V(-.1000, .6530, .8500)                                           # its cap
pseat = [(-.1965, .7062, .8480), (-.1965, .7062, .8200), (-.0530, .7062, .8280)]
spig = [(-.1460, .6110, .7855), (-.1020, .6110, .7855)]                # the two nipples low on its side: out to the pump, back from the rack
pr = join(splate(pl_ps(.0), .8120, .8440, 'xy', .005), splate(pl_ps(.007), .830, .8500, 'xy', .007), splate(pl_ps(.004), .7750, .8160, 'xy', .009), scyl(PC - V(0, 0, .010), PC + V(0, 0, .0030), .0310), *[scyl((q[0], .620, .7855), (q[0], .6085, .7855), .0095) for q in spig], k=.005)
pr = cast(pr, .0024, .0008) + ext(outline(pl_ps(-.0022), .004), .8132, .8166, 'xy')
pr += U([turn([(0, -.004), (.0062, -.004), (.0062, .0085), (.0074, .0105), (.0062, .0140), (0, .0140)], (q[0], .6095, q[2]), (0, -1, 0), 18) for q in spig], box((-.1868, .645, .838), (.0030, .018, .0014)), box((-.1868, .645, .826), (.0030, .018, .0014)))
pcap = knurl(turn([(0, .0006), (.0372, .0006), (.0392, .0026), (.0392, .0095), (.0372, .0120), (.0365, .0140), (0, .0140)], PC, (0, 0, 1), 44), PC, (0, 0, 1), .0396, .0110, 32, .0012)
psb = ext(outline([(-.2040, .8080), (-.2040, .8600), (-.1880, .8600), (-.1780, .8450), (-.0600, .8420), (-.0440, .8400), (-.0440, .8160), (-.0600, .8120), (-.1780, .8080)], .006), .7062, .7088, 'xz') - U([cyl((q[0], .70, q[2]), (q[0], .72, q[2]), .0034, n=14) for q in pseat]) + U([rbox((x, .6978, .8260), (.0120, .0200, .0240), .002, 6) for x in (-.1640, -.0860)])      # plate on the fender wall, held by three bolts (Toyota's drawing of 44360-08010)
K('ps_reservoir', 'Power steering reservoir', [(psb, 'dark_steel'), (pr, 'aged'), (pcap, 'plastic')], (.04, .55, 1.06), sys_=S_, fn='Holds the hydraulic fluid for the steering.', note=OWNER + ' The plastic has yellowed in the photo. Its nipples and the plate that carries it follow Toyota’s own drawing (44360-08010).', seats={0: pseat, 1: [V(-.1460, .6035, .7940)]})
PARTS['ps_reservoir']['ways'] = [V(0, -1, 0), V(0, 0, 1)]
bax = unit((0, -.30, 1))
bo_ = [(.0345, 0), (.0362, .0010), (.0362, .0040)]
for i in range(8):                                                     # folds, shrinking toward the top
    t = (i + .5) / 8
    bo_ += [(.0325 - .0085 * t, .0050 + .0415 * (t - .046)), (.0362 - .0100 * t, .0050 + .0415 * (t - .016)), (.0362 - .0100 * t, .0050 + .0415 * (t + .012))]
bo_ += [(.0260, .0475), (.0260, .0510), (.0215, .0510), (.0215, .0470), (.0290, .0040), (.0290, 0)]
BB = PC + V(0, 0, .0108)
btop = BB + bax * .0440
cr_ = btop + bax * .0250
K('ps_boot', 'Corrugated boot and clamp', [(clear(turn(bo_, BB, bax, 20), 'ps_reservoir'), 'rubber'), (U(turn([(.0215, 0), (.0238, 0), (.0238, .0060), (.0250, .0075), (.0250, .0335), (.0238, .0350), (.0215, .0350)], btop, bax, 30), turn([(.0245, -.0040), (.0265, -.0040), (.0265, .0040), (.0245, .0040)], cr_, bax, 30), rbox(cr_ + [0, -.0280, .0084], (.0050, .0090, .0080), .0010, 4), rbox(cr_ + [.0068, -.0280, .0084], (.0022, .0090, .0080), .0008, 4), cyl(cr_ + [-.0060, -.0285, .0084], cr_ + [.0100, -.0285, .0084], .0022, n=8)), 'alu')],
  (.10, .60, 1.30), sys_=S_, fn='Most likely the drain of the cowl: it lets rain that falls through the grille below the windshield run out.', note='Clear in the photo above the power steering cap. Toyota’s drawing of the cowl of a 2002 Sienna shows a thick hose hanging from this very corner; that this boot is that hose is our reading.', seats={0: [cr_ + [0, -.0280, .0124]]})
S0, SD_ = eport('ps_suction', (.0321, -.0098, .0235), (.8910, -.2724, .3632))      # mouth of the pump's suction pipe
ph = ride([(-.146, .5970, .7855), (-.1455, .5715, .7870), (-.1425, .5505, .7850), (-.1425, .5355, .7750), (-.1420, .5300, .7570), (-.1405, .5330, .7350), (-.1340, .5520, .700), (-.1270, .5620, .664), (-.1080, .5630, .649), (-.03, .548, .65), (.06, .54, .6386), (.14, .505, .6002), (.2, .46, .5439), (.212, .42, .485), (.196, .3965, .454)], *[0] * 10, .2, .5, .8, 1, 1) + [S0, S0 - SD_ * .0215]
H0, HD = eport('ps_hose_bolt')                                         # the hollow bolt that holds it there
E0, ED = eport('ps_hose_end', (-.0155, -.0621, .0850), (-.2164, -.8678, .4470))   # the pressure pipe ends here on the bench
pq_ = [E0 - ED * .004] + ride([(.166, .3035, .527), (.19, .27, .525), (.23, .23, .4963), (.262, .17, .4506), (.268, .12, .4236), (.262, .05, .4143), (.232, -.1, .418), (.2130, -.200, .416), (.2070, -.244, .4110), (.2060, -.2660, .4035)], 1, 1, 1, .8, .6, .4, .2, 0, 0, 0)      # from the end of the pump's pipe, under the air-fuel sensor, to the rack's valve housing


def crimp(p, d, r, L=.024):
    """Swaged sleeve that locks a hose onto its metal tube: three rolled grooves, then the tube shoulder."""
    pts = [(0, 0), (r + .0014, 0), (r + .0020, .0010)]
    for i in range(3):
        a = L * (.12 + .24 * i)
        pts += [(r + .0020, a), (r + .0002, a + L * .07), (r + .0020, a + L * .14)]
    return turn(pts + [(r + .0020, L * .84), (r * .78, L), (0, L)], p, d, 12)


kp = [clamp(ph[0] + V(.0003, -.0120, .0010), (0, -1, .06), .0088, .007), clamp(S0 - SD_ * .012, SD_, .0120, .007)]
bj = lambda p, d: turn([(0, -.0065), (.0100, -.0065), (.0100, .0050), (0, .0050)], p, d, 20)
be = V(*pq_[-1])
K('ps_hoses', 'Power steering hoses', [(U(pipe(ph, [.0085] * 10 + [.0095, .0110, .0118, .0118, .0118, .0118, .0118], 14, 5) - cyl(V(*ph[0]) - unit(V(*ph[1]) - V(*ph[0])) * .002, V(*ph[0]) + unit(V(*ph[1]) - V(*ph[0])) * .016, .0062, n=12) - cyl(S0 + SD_ * .002, S0 - SD_ * .040, .0103, n=24), line(pq_, .0070, 12) - cyl(E0 - ED * .02, E0, .0063, n=24)), 'rubber'),
  (U(kp, clear(crimp(catmull(pq_, 6)[3], catmull(pq_, 6)[2] - catmull(pq_, 6)[4], .0070, .020), 'ps_pump'), crimp(catmull(pq_, 6)[-4], catmull(pq_, 6)[-3] - catmull(pq_, 6)[-5], .0070, .020), bj(be, (0, 0, 1)), bands(pq_, .0070, (.35, .60), 6, .010, 12, .0014)), 'steel')], (.16, .42, .80), sys_=S_,
  fn='Return fluid to the pump and send pressure to the rack.', note='The top of the return hose is traced from the photo; the rest is estimated. Where both meet the pump follows the pump from the bench. The bolt at the pump end is part of the pump.', seats={0: [be + [0, 0, .0050]], 1: [H0], 2: [ctop(ph[0] + V(.0003, -.0120, .0010), (0, -1, .06), .0088), ctop(S0 - SD_ * .012, SD_, .0120)]})

# ---- air conditioning lines -------------------------------------------------------------------------------------
sp_, sd_ = eport('ac_port_stud', (-.01750, 0, 0), n=1)                  # suction port on the head of the compressor's elbow, and the way it faces
ss_ = eport('ac_port_stud', n=1)[0]                                     # the stud beside it
dp_, dd_ = eport('ac_port_stud', (.0018, -.0174, 0))                    # discharge port and its stud
ds_ = eport('ac_port_stud')[0]
t1 = [sp_ + sd_ * .0040] + ride([(-.3702, .2816, .6041), (-.3882, .2838, .6162), (-.4103, .2852, .6294), (-.4375, .2868, .6434), (-.4575, .3042, .6540), (-.4677, .3363, .6620), (-.4661, .3725, .6770), (-.4485, .4093, .6998), (-.4067, .4406, .706), (-.3566, .4668, .7079), (-.3013, .4911, .7092), (-.243, .514, .7095)], 1, 1, 1, 1, 1, 1, .8, .6, .4, .2, 0, 0)
RCX, RCY, RCZ = -.7180, .4240, (.3560, .6400)                            # receiver tank: its axis, foot and head
t2 = [(-.385, .508, .705), (-.440, .488, .700), (-.480, .468, .694), (-.560, .440, .690), (-.630, .446, .684), (-.6850, .4400, .676), (RCX + .0130, RCY, .6600), (RCX + .0130, RCY, .6480)]
t3_ = [(.33, .30, .82), (.24, .42, .80), (.13, .50, .74), (-.03, .535, .712), (-.150, .5180, .712), (-.265, .5180, .709), (-.340, .5220, .706), (-.385, .508, .705)]
r1 = [(-.3260, .5000, .760), (-.3850, .4955, .770), (-.4280, .4965, .780), (-.4590, .4990, .785), (-.4910, .5005, .790), (-.5110, .5040, .786), (-.5190, .5110, .770), (-.5180, .5120, .740), (-.5130, .5080, .690)]
r2 = [(-.3000, .4760, .728), (-.3420, .4663, .742), (-.3800, .4527, .744), (-.4100, .4359, .742), (-.4347, .4115, .735), (-.4530, .3860, .720), (-.4690, .3750, .690), (-.4810, .3660, .650)]


def ferrules(pts, r, L=.024, sub=6, tail=.020):
    """Crimped sleeve and a stub of tube on both ends of a rubber line."""
    q = catmull(pts, sub)
    out = []
    for a, b in ((q[0], q[2]), (q[-1], q[-3])):
        d = (a - b) / np.linalg.norm(a - b)
        out += [crimp(a - d * (L - .003), d, r, L), cyl(a, a + d * tail, r * .66, n=12)]
    return out


def tails(pts, s=.018):
    """Points s along the metal stubs at the start and end of a rubber line, where the next pipe takes over."""
    q = catmull(pts, 6)
    return [a + (a - b) / np.linalg.norm(a - b) * k for a, b in ((q[0], q[2]), (q[-1], q[-3])) for k in (0, s)]


# discharge side: a block bolted over the compressor's upper port, a pipe up to the first hose, a bend into the second hose, a pipe on to the condenser
a1, b1, c1_, e1 = tails(r1)
a2, b2, c2_, e2 = tails(r2)
t4 = [dp_ + dd_ * .0060, dp_ + dd_ * .0200] + ride([(-.4250, .3400, .5450), (-.4600, .3500, .5620), (-.4810, .3580, .5900)], 1, 1, 0) + [e2, c2_]
t5 = [a2, b2, (-.2640, .4850, .7270), (-.2640, .4950, .7450), b1, a1]
t6 = [c1_, e1, (-.5200, .4970, .6400), (-.5450, .4600, .6120), (-.5850, .4250, .5980), (-.6250, .3980, .5960), (-.662, .374, .600), (CX, .346, .600)]
def flange(p, q, d):
    """Block on a port of the compressor at p, held by the stud at q. Returns it and the face for its nut."""
    x = unit(q - p)
    w = np.linalg.norm(q - p)
    F = np.column_stack([x, np.cross(d, x), d])
    return place(ext(CS.batch_hull([CS.circle(.0102, 28), CS.circle(.0085, 24).translate([w, 0])]), .0002, .0140, 'xy') - cyl((w, 0, -.01), (w, 0, .03), .0034, n=14), p, F), q + d * .0140


hexj = lambda p, d, r=.0100: U(cyl(V(*p) - V(*d) * .0130, V(*p) + V(*d) * .0130, r, n=14), cyl(V(*p) - V(*d) * .0070, V(*p) + V(*d) * .0010, r * 1.28, n=6), cyl(V(*p) + V(*d) * .0022, V(*p) + V(*d) * .0100, r * 1.20, n=6))
pv = V(-.4440, .4870, .7020)                                           # charging port on the liquid line
abk = [((CX + .0020, .3605, .6800), (.0220, .0190, .0240), (0, 0)), ((-.0300, .5350, .7120), (.0200, .0280, .0180), (0, .0060)), ((.2400, .4200, .8000), (.0240, .0280, .0200), (0, .0050))]
aseat = [V(*c) + V(x, y, s[2] / 2) for c, s, (x, y) in abk]
(fs_, n1_), (fd_, n2_) = flange(sp_, ss_, sd_), flange(dp_, ds_, dd_)
fit_ = clear(U(fs_, fd_), 'ac_compressor', 'alternator')
t7 = [(CX, .362, .680), (-.6900, .3850, .6850), (RCX - .0100, .4050, .6780), (RCX - .0130, RCY, .6620), (RCX - .0130, RCY, .6480)]      # from the condenser into the receiver
rk = lambda z: V(RCX, RCY, z)
tank_ = turn([(0, RCZ[0]), (.0260, RCZ[0]), (.0280, RCZ[0] + .0030), (.0280, RCZ[0] + .0230), (.0315, RCZ[0] + .0310), (.0315, RCZ[1] - .0060), (.0300, RCZ[1] - .0015), (.0285, RCZ[1]), (0, RCZ[1])], V(RCX, RCY, 0), (0, 0, 1), 40)
head_ = U([cyl(rk(RCZ[1] - .001) + V(s * .0130, 0, 0), rk(RCZ[1] + .0090) + V(s * .0130, 0, 0), .0105, n=6) for s in (-1, 1)], cyl(rk(RCZ[1] - .001) + V(0, -.0170, 0), rk(RCZ[1] + .0040) + V(0, -.0170, 0), .0070, n=20)) - U([cyl(rk(RCZ[1]) + V(s * .0130, 0, 0), rk(RCZ[1] + .02) + V(s * .0130, 0, 0), .0066, n=18) for s in (-1, 1)])
rfeet = [(RCX - .0260, .4900, .5190), (RCX + .0260, .4900, .5190)]
rband = turn([(.0317, .5650), (.0340, .5650), (.0340, .5970), (.0317, .5970)], V(RCX, RCY, 0), (0, 0, 1), 40) - box((RCX, RCY - .034, .58), (.0060, .020, .06))
rbr = U(rband, [rbox((RCX + s * .0060, RCY - .0390, .5810), (.0024, .0130, .0260), .0008, 4) for s in (-1, 1)], [ext(outline([(RCY + .0290, .5950), (RCY + .0320, .5950), (RCY + .0320, .5700), (.4790, .5215), (.5040, .5215), (.5040, .5190), (.4765, .5190), (RCY + .0290, .5650)]), RCX + s * .0260 - .0100, RCX + s * .0260 + .0100, 'yz') for s in (-1, 1)]) - U([cyl(V(*q) - V(0, 0, .01), V(*q) + V(0, 0, .01), .0035, n=14) for q in rfeet])
K('ac_receiver', 'A/C receiver tank', [(tank_, 'alu'), (head_, 'machined'), (rbr, 'dark_steel')], (-.55, .30, .25), fn='Stores liquid refrigerant and dries it on its way from the condenser to the cabin.', note='After Toyota’s own drawings of tank 88471-28100, which ships in a box of 11.9 x 4.2 x 3 inches, and bracket 88472-08010. Its place beside the condenser is estimated.', seats={0: [V(*q) + V(0, 0, .0025) for q in rfeet]})
# cooler lines of the gearbox (32921-06060, 32922-06060): a short steel tube on each union, then rubber hose to the two ports of the cooler in the radiator's lower tank. Their way was searched for with 14 mm of air all round
co_ = lambda u, dx, dz: vanq(u[0] - dx, u[1] + dz, u[2])
CO1 = [co_(UN1, 24.5, 0), co_(UN1, 38, 0), (-.3560, -.1540, .3685), (-.3750, -.1230, .3570), (-.3930, -.0790, .3500), (-.4140, -.0340, .3490), (-.4446, .0020, .3488), (-.4792, .0372, .3471), (-.5113, .0691, .3402), (-.5400, .0960, .3300), (-.5620, .1050, .3262), (-.5780, .1050, .3262)]
CO2 = [co_(UN2, 33, 43.5), co_(UN2, 33, 55), (-.3640, -.1770, .4070), (-.3807, -.1630, .4090), (-.4066, -.1456, .4060), (-.4447, -.1321, .4029), (-.4778, -.1176, .4000), (-.5052, -.0965, .3880), (-.5250, -.0764, .3710), (-.5440, -.0560, .3480), (-.5600, -.0455, .3272), (-.5780, -.0450, .3262)]
cog, coc, cos_, cou = [], [], [], []
for C_ in (CO1, CO2):
    q_ = catmull(C_, 6)
    m_ = 26
    cog.append((pipe(q_[:m_ + 6], .0050, 12, smooth=False), pipe(q_[m_:], .0088, 14, smooth=False) - pipe(q_[m_:m_ + 7], .0052, 12, smooth=False) - pipe(q_[-7:], .0063, 12, smooth=False)))
    d0_, d1_ = unit(q_[1] - q_[0]), unit(q_[-2] - q_[-1])
    cou.append((q_[0] + d0_ * .0120, d0_))
    cos_ += [cyl(q_[0] + d0_ * .0004, q_[0] + d0_ * .0120, .0098, n=6)]
    for p_, e_ in ((q_[m_ + 2], unit(q_[m_ + 3] - q_[m_ + 1])), (q_[-3], d1_)):
        coc.append((clamp(p_, e_, .0091, .008), ctop(p_, e_, .0091)))
K('cooler_lines', 'Transmission cooler lines', [(U([c[0] for c in cog], cos_), 'steel'), (U([c[1] for c in cog]), 'rubber'), (U([c[0] for c in coc]), 'dark_steel')], (-.30, -.05, -.25), fn='Carry the transmission fluid to a small cooler inside the radiator’s lower tank and back.', note='Toyota lists the tubes as 32921-06060 and 32922-06060. The unions on the gearbox are placed after Toyota’s book of it (40-3, 40-42; 27 N·m). How the lines run is estimated.', seats={0: [q[1] for q in coc], 1: [cou[0][0]], 2: [cou[1][0]]})
PARTS['cooler_lines']['ways'] = [(0, 0, 1), *(tuple(map(float, q[1])) for q in cou)]
K('ac_lines', 'A/C refrigerant lines', [(U(line(t7, .0065, 12), clear(line(t1, .0080, 12), 'alternator', 'ac_compressor'), line(t2, .0075, 12), line(t3_, .0065, 12), clear(line(t4, .0076, 10, .0006), 'ac_compressor'), line(t5, .0080, 10, .0006), line(t6, .0080, 10, .0006), turn([(0, -.004), (.0062, -.004), (.0062, .0060), (.0074, .0070), (.0074, .0120), (0, .0120)], pv, (-.15, 0, 1), 16)), 'alu'), (tubing(r1, .0125, .0095, .010, 16), 'rubber'), (tubing(r2, .0115, .0086, .010, 16), 'rubber'),
  (U(ferrules(r1, .0125), ferrules(r2, .0115), hexj((-.3850, .5080, .7050), unit((-1, -.12, -.02))), hexj((-.2300, .5170, .7100), unit((-1, -.30, -.03)), .0092), [rbox(c, s, .0022, 4) for c, s, _ in abk], fit_, hexj((CX, .3590, .600), (0, 1, 0), .0098)), 'alu_rough'),
  (knurl(turn([(0, .0080), (.0085, .0080), (.0090, .0095), (.0090, .0230), (.0078, .0250), (0, .0250)], pv, (-.15, 0, 1), 20), pv + unit((-.15, 0, 1)) * .008, (-.15, 0, 1), .0092, .0140, 10, .0010), 'purple'),
  (U([turn([(.0065, -.0030), (.0100, -.0030), (.0100, .0030), (.0065, .0030)], p, d, 16) for p, d in (((-.1700, .5300, .7120), (1, .06, 0)), ((.1300, .5000, .7400), (.75, -.5, .35)))]), 'rubber')], (-.22, .44, .72), fn='Carry refrigerant between compressor, condenser and evaporator.',
  note='The hoses, fittings and purple service cap near the front are traced from the photo. The rest is hidden: the pipes that join the hoses to the compressor and the condenser follow an estimated route. The two blocks sit on the ports of the compressor from the bench, each held by a nut on a stud.', seats={0: aseat, 1: [n1_], 2: [n2_], 3: [rk(RCZ[1] + .0090) + V(s * .0130, 0, 0) for s in (-1, 1)]})

# ---- brake booster, master cylinder, ABS ------------------------------------------------------------------------
BX, BY, BZ = .240, -.450, .795
bv = lambda h, y=0., z=0.: V(BX + .081 - h, BY + y, BZ + z)            # h runs forward from the face that bolts to the firewall
ring4 = [(y, z) for y in (-.040, .040) for z in (-.040, .040)]
rim = [2 * math.pi * (i + .5) / 10 for i in range(10)]
bo = turn([(.024, .0030), (.066, .0030), (.0705, .0045), (.075, .010), (.099, .0155), (.108, .021), (.1105, .026), (.1145, .0275), (.1145, .0385), (.1120, .0400), (.1055, .0415), (.1035, .0530), (.0985, .0605),
           (.0800, .0650), (.0745, .0705), (.0660, .0725), (.0610, .0765), (.0570, .0830), (.0200, .0830), (.0200, .0760), (0, .0760), (0, .0120), (.024, .0120)], bv(0), (-1, 0, 0), 60)                # its back sits on the firewall's raised pad
bo -= U([place(rbox((.1140, 0, 0), (.0056, .022, .0062), .0012, 6), bv(.0375), frame((-1, 0, 0)) @ rot('z', math.degrees(a))) for a in rim])      # the rim is lanced and folded over the front shell
bo += U([place(rbox((.1070, 0, .0420), (.0075, .018, .0028), .0010, 6), bv(0), frame((-1, 0, 0)) @ rot('z', math.degrees(a))) for a in rim])
cv = bv(.066, -.062, .060)                                             # vacuum check valve in its grommet, elbow toward the engine
put('booster', 'Brake booster', B_, [(bo, 'dark_steel'), (U([cyl(bv(.070, y), bv(.107, y), .0036, n=12) for y in (-.0435, .0435)], cyl(bv(.007), bv(-.0006), .0062, n=16)), 'steel'),
  (U(turn([(0, -.004), (.0135, -.004), (.0135, .0035), (.0100, .0060), (0, .0060)], cv, (-1, 0, 0), 24), turn([(.0064, .0070), (.0200, .0070), (.0200, .0005), (.0245, .0004), (.0245, -.0030), (.0050, -.0030), (.0050, .0040), (.0064, .0040)], bv(.0035), (1, 0, 0), 32)), 'rubber'),
  (U(turn([(0, 0), (.0082, 0), (.0082, .012), (.0105, .013), (.0105, .017), (.0070, .019), (.0070, .024), (0, .025)], cv, (-1, 0, 0), 22), turn([(0, -.004), (.0048, -.004), (.0048, .012), (.0060, .014), (.0048, .017), (.0058, .019), (.0046, .022), (0, .022)], cv - [.021, 0, 0], (0, .8, .6), 16)), 'black')],
  ex=(-.10, -.20, 1.10), fn='Uses engine vacuum to multiply your pedal effort.', note='Hidden behind the air cleaner in the photo. Position is estimated from the reservoir cap.', seats={0: [bv(.0030, y, z) for y, z in ring4]})

mv = lambda h, y=0., z=0.: V(BX - .002 - h, BY + y, BZ + z)            # h runs forward from the booster face
mc = cast(join(scyl(mv(0), mv(.012), .027), splate([(BY - .0535, BZ - .006), (BY - .0535, BZ + .006), (BY - .012, BZ + .024), (BY + .012, BZ + .024), (BY + .0535, BZ + .006), (BY + .0535, BZ - .006), (BY + .012, BZ - .024), (BY - .012, BZ - .024)], BX - .014, BX - .002, 'yz', .002, .003),
               scyl(mv(.008), mv(.138), .0205, .0180), srod(mv(.016, 0, -.018), mv(.120, 0, -.0155), .0050), *[scyl(mv(h, 0, .010), mv(h, 0, .029), .0135) for h in (.044, .104)], *[scyl(mv(h, -.006, -.010), mv(h, -.030, -.010), .0100) for h in (.040, .090)],
               scyl(mv(.066, .010, -.004), mv(.066, .025, -.004), .0070), k=.007), .002, .0010)
mc = mc - U([cyl(mv(-.001, y), mv(.02, y), .0038, n=14) for y in (-.0435, .0435)], cyl(mv(.136), mv(.150), .03), [cyl(mv(h, -.029, -.010), mv(h, -.040, -.010), .02) for h in (.040, .090)], [cyl(mv(h, -.020, -.010), mv(h, -.040, -.010), .0030, n=14) for h in (.040, .090)], box(mv(-.003), (.006, .13, .07)))
rs = join(sbox(mv(.074, 0, .046), (.114, .054, .034), .009), sbox(mv(.046, 0, .058), (.058, .054, .028), .009), k=.003)
rs = U(cast(rs, .002, .0009), ext(outline([mv(h, y)[:2] for h, y in ((.014, -.030), (.014, .030), (.134, .030), (.134, -.030))][::-1], .008), BZ + .0450, BZ + .0480, 'xy'), [box(mv(.112 - .012 * i, 0, .046), (.0022, .0570, .024)) for i in range(3)], [cyl(mv(h, 0, .026), mv(h, 0, .034), .0085, n=20) for h in (.044, .104)], [rbox(mv(.034 + .020 * i, -.0275, z), (.012, .0016, .0012), .0005, 6) for i, z in ((0, .061), (0, .040))], turn([(.0095, 0), (.0125, 0), (.0125, .012), (.0095, .012)], mv(.092, -.012, .058), (.1, -.62, .52), 24))
hf = [mv(.092, -.012, .058), mv(.098, -.050, .086), V(.122, -.596, .926), V(.105, -.6465, .9460)]
ls = conn(mv(.036, .004, .071), (0, 0, 1), (1, 0, 0), .020, .016)      # level switch
fc = V(.102, -.653, .968)
put('master_cyl', 'Brake master cylinder and reservoir', B_, [(U(mc, cyl(mv(.134), mv(.1365), .0150, n=6)), 'alu'), (rs, 'reservoir'), (U([turn([(.0085, 0), (.0150, 0), (.0150, .003), (.0120, .005), (.0085, .005)], mv(h, 0, .0288), (0, 0, 1), 24) for h in (.044, .104)]), 'rubber'),
  (U(pipe(hf, [.0135, .0130, .0135, .0160], 18, 7), turn([(0, -.030), (.0150, -.030), (.0190, -.021), (.0250, -.016), (.0250, -.002), (.0275, -.002), (.0275, .001), (0, .001)], fc, (-.05, 0, 1), 36), ls[0], rbox(mv(.036, .004, .070), (.024, .030, .005), .002)), 'black'), (ls[1], 'loom'),
  (knurl(U(turn([(0, .0165), (.0240, .0185), (.0268, .0180), (.0290, .0150), (.0295, .0020), (.0285, 0), (0, 0)], fc + [0, 0, .001], (-.1, 0, 1), 44), rbox(fc + [-.002, 0, .0195], (.0080, .038, .0065), .002, R=rot('y', -5.7)), rbox(fc + [-.031, .012, .009], (.006, .014, .010), .002)), fc + [0, 0, .001], (-.1, 0, 1), .0297, .016, 32, .0011), 'plastic')], ex=(-.42, -.24, 1.14), src='pho', fn='Turns pedal force into hydraulic pressure for two separate circuits.',
  note='The filler cap at the driver corner of the cowl is traced from the photo and named in the owner’s manual. The cylinder below it is hidden, so its place is estimated.', seats={0: [mv(h, -.029, -.010) for h in (.040, .090)], 1: [mv(.012, y) for y in (-.0435, .0435)], 2: [mv(.036, .004, .0890)]})

AB = V(.116, -.475, .620)                                              # middle of the valve block
ab = lambda x, y, z: AB + V(x, y, z)
vb = rbox(ab(.0060, 0, 0), (.064, .074, .092), .0022, 6) - U([box(ab(-.026 + .003, s * .037, -.046), (.012, .012, .012)) for s in (-1, 1)])
pts6 = [(x, y) for x in (-.012, .012) for y in (-.024, 0, .024)]
vb = vb - U([cyl(ab(x, y, .038), ab(x, y, .050), .0042, n=16) for x, y in pts6]) + U([turn([(.0032, -.001), (.0072, -.001), (.0072, .0012), (.0038, .0012)], ab(x, y, .046), (0, 0, 1), 16) for x, y in pts6])
vb += U([turn([(0, -.001), (.0050, -.001), (.0050, .0010), (.0030, .0010), (.0022, .0002), (0, .0002)], ab(x, s * .037, z), (0, s, 0), 12) for s in (-1, 1) for x, z in ((-.014, .028), (.010, .030), (.012, .006), (-.012, -.008), (.008, -.022))], [bolt(ab(-.026, y, z), (-1, 0, 0), .007, shank=.006) for y, z in ((-.031, .036), (.031, .036))])
mo = turn([(0, 0), (.0335, 0), (.0335, .0030), (.0295, .0040), (.0295, .0300), (.0275, .0335), (.0130, .0340), (.0115, .0370), (0, .0370)], ab(-.026, 0, .004), (-1, 0, 0), 44)
mo += U([rbox(ab(-.028, s * .0290, .004 + s * .018), (.0035, .016, .014), .0014, 6) for s in (-1, 1)])
# its computer lies under block and motor, with the connector on one side (Toyota's drawing of 44050-08050)
sc = U(rbox(ab(-.0200, 0, -.0545), (.1150, .0860, .0150), .003, 6), rbox(ab(-.0200, 0, -.0665), (.1110, .0820, .0130), .003, 6), rbox(ab(-.0200, 0, -.0608), (.1180, .0890, .0030), .0012, 4), rbox(ab(-.0450, .0440, -.0600), (.0480, .0080, .0200), .002, 6))
pl_ = conn(ab(-.0450, .0500, -.0600), (0, 1, 0), (0, 0, 1), .036, .015, pins=5)
afoot = [ab(-.0905, y, -.0952) for y in (-.0320, -.0020)]
br = U(box(ab(-.0200, 0, -.0812), (.1080, .0800, .0030)), box(ab(-.0725, -.0170, -.0915), (.0030, .0460, .0220)), box(ab(-.0870, -.0170, -.0966), (.0320, .0520, .0028)), [box(ab(-.0200, s * .0385, -.0775), (.0900, .0030, .0090)) for s in (-1, 1)])
br -= U([cyl(q - V(0, 0, .02), q + V(0, 0, .02), .0040, n=16) for q in afoot])
put('abs', 'ABS actuator', B_, [(vb, 'machined'), (mo, 'dark_steel'), (U(sc, pl_[0]), 'plastic'), (pl_[1], 'loom'), (br, 'rust'), (U([cyl(ab(x, y, -.0800), ab(x, y, -.0725), .0080, n=20) for x in (-.056, .018) for y in (-.024, .024)]), 'rubber')], ex=(-.22, -.62, .60), fn='Pulses brake pressure many times a second to stop a wheel locking.', note='Block, motor and the computer under them follow Toyota’s own drawing (44050-08050). Not visible in the photo, so its position is estimated.',
  seats={0: [ab(x, y, .0472) for x, y in pts6], 1: afoot, 2: [ab(-.0450, .0665, -.0600)]})

# ---- air intake -------------------------------------------------------------------------------------------------
# The box stands 8.5 degrees askew: its rim rises toward the fender, only the top is level under the hood. It is built upright round the middle of the rim and then set in place.
AO, AR = V(-.0705, -.4690, .7770), rot('x', -8.5)
ax0, ax1, ay0, ay1 = -.0875, .0875, -.1505, .1505
Aw = lambda p: AO + AR @ V(*p)                                         # own axes to van axes
Al = lambda p: AR.T @ (V(*p) - AO)
At = lambda g: place(g, AO, AR)
half = lambda p, n: SD(lambda q: (q - V(*p)) @ (V(*n) / np.linalg.norm(n)), np.full(3, -9.), np.full(3, 9.))
FL, FR, BR, BL = V(-.1410, -.3020, .9210), V(-.1370, -.6120, .9210), V(.0290, -.6260, .9365), V(-.0040, -.3105, .9325)      # corners of the top, read from the photo
wall = lambda a, b, c: (Al(a), (lambda n: n if n @ (Al(a) - (0, 0, .07)) > 0 else -n)(np.cross(Al(b) - Al(a), Al(c) - Al(a))))
low4 = [Aw((x, y, 0)) for x, y in ((ax0, ay1), (ax0, ay0), (ax1, ay0), (ax1, ay1))]
faces = [wall(FL, FR, low4[0]), wall(FR, BR, low4[1]), wall(BR, BL + V(.030, 0, .003), low4[2]), wall(FL, BL, low4[3]), (Al(FL), AR.T @ V(-.085, 0, 1))]
notch = [(-.0765, -.4020), (-.0770, -.4145), (.0290, -.4925), (.1300, -.5680), (.1300, -.3105), (-.0040, -.3105), (-.0130, -.3445)]      # valley in the rear edge, where the hose with the air flow meter leaves


def hood_(g, z0, r):
    """The lid as a solid block, g smaller all round, down to z0."""
    b = meet(sbox((0, 0, .100), (.60, .60, 2 * (.100 - z0)), .001), *[half(p - n / np.linalg.norm(n) * g, n) for p, n in faces], k=r)
    v = splate([notch[i] for i in range(7)], .8120 - g, 1.1, 'xy', .004, grow=g)
    return cut(SD(b.f, V(-.125, -.185, z0 - .002), V(.125, .185, .190)), SD(lambda q: v.f(q @ AR.T + AO), np.full(3, -9.), np.full(3, 9.)), k=.004)


SPG = V(.0210, -.5000, .8520), V(.0210, -.2860, .8520)                 # outlet of the lid: axis of its pipe. It leaves the slanting wall of the valley toward the throttle body and carries the air flow meter, whose plug the photo shows
TWR = (.0540, -.6550)                                                  # our strut tower stands in the hidden rear corner: lid and case step round it with a wall of their own
tow = lambda g: SD(lambda q: (lambda p: np.hypot(p[:, 0] - TWR[0], p[:, 1] - TWR[1]) - .1105 - g)(q @ AR.T + AO), np.full(3, -9.), np.full(3, 9.))
twr = lambda r: cyl((*TWR, .600), (*TWR, .990), r, n=72)
lid = At(cast(cut(hood_(0, 0., .007), tow(0), k=.002), .003, .0008) - cast(cut(hood_(.0026, -.010, .005), tow(.0026), k=.001), .003, .0008))
spig = cyl(SPG[0] - .012 * unit(SPG[1] - SPG[0]), SPG[1], .0305, n=32) + rbox((.0200, -.4155, .8860), (.0480, .0480, .0240), .004, 6)
lid = lid + spig - cyl(SPG[0] - .030 * unit(SPG[1] - SPG[0]), SPG[1] + V(.01, .001, 0), .0278, n=32) - cyl((.0200, -.4155, .860), (.0200, -.4155, .920), .0198, n=26)
rimp = [(ax0 - .008, ay0 - .007), (ax0 - .008, ay1 + .007), (ax1 + .008, ay1 + .007), (ax1 + .008, ay0 - .007)]
rim_ = lambda z0, z1, g=0.: ext(off(outline(rimp, .016), g) - outline([(ax0 + .003, ay0 + .003), (ax0 + .003, ay1 - .003), (ax1 - .003, ay1 - .003), (ax1 - .003, ay0 + .003)], .010), z0, z1, 'xy')
gus = lambda p, d, e=.0070, h=.024: place(ext([(-.004, 0), (e, 0), (e, .0030), (-.001 + .10 * h, h)], -.0010, .0010, 'xz'), p, np.column_stack([d, np.cross((0, 0, 1), d), (0, 0, 1)]))
lid += At(U(rim_(-.0010, .0040), rim_(-.0040, .0010, -.0015), [gus((ax0, .1376 - .0272 * k, .0030), (-1, 0, 0), .0070, .0300) for k in range(11)], [gus((x, ay0 + .0015, .0030), (0, -1, 0), .0060) for x in np.linspace(ax0 + .026, ax1 - .026, 5)], [gus((ax1 - .0015, y, .0030), (1, 0, 0), .0060) for y in np.linspace(ay0 + .02, ay1 - .02, 9)]))      # the 11 ribs in front stand as in the photo
low = cut(cut(join(sloft(-.118, (.004, 0), (.122, .258), -.028, (0, 0), (.172, .298), .014), sbox((0, 0, -.0165), (.172, .298, .025), .010), k=.004), tow(0), k=.002), cut(join(sloft(-.114, (.004, 0), (.116, .252), -.026, (0, 0), (.1675, .2935), .012), sbox((0, 0, -.004), (.1675, .2935, .046), .008), k=.004), tow(.0024), k=.001), k=.001)
low = U(cast(low, .003, .0008), rim_(-.0130, -.0075), [gus((ax0 - .0005, y, -.0125), (-1, 0, 0), .0060, -.030) for y in np.linspace(ay0 + .030, ay1 - .030, 7)], [box((s * .0790, y, -.0700), (.0100, .0024, .070)) for s in (-1, 1) for y in np.linspace(ay0 + .05, ay1 - .05, 6)]) - box((0, 0, -.0040), (.1660, .2920, .0140))
low = At(low)
alug = [tuple(Aw((-.0940, y, -.0500))) for y in (.0850, -.0900)] + [tuple(Aw((-.0350, .1620, -.0500)))]
for q, d in zip(alug, ((1, 0, 0), (1, 0, 0), (0, -1, 0))):             # three eyes on the case, their bolts stand upright
    low += U(cyl(V(*q) - V(0, 0, .010), q, .0095, n=22), M.batch_hull([rbox(V(*q) - V(0, 0, .0055), (.0150, .0150, .0085), .002, 4), rbox(V(*q) - V(0, 0, .0150) + .022 * V(*d), (.0170, .0170, .0260), .002, 4)]))
snout = lambda r, a, b: M.batch_hull([ext(outline([(-.100 + sx * r * 1.25, .7045 + sz * r * .9) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], r * .5), y, y + .001, 'xz') for y in (a, b)])
low = low + snout(.0215, -.6280, -.5960) + snout(.0240, -.6280, -.6235) - snout(.0190, -.6400, -.5900)
low -= U([cyl(V(*q) - V(0, 0, .02), V(*q) + V(0, 0, .001), .0034, n=12) for q in alug])


def bail(p, d):
    """Wire spring clip that pulls lid and case together."""
    F = np.column_stack([d, np.cross((0, 0, 1), d), (0, 0, 1)])
    w = [(.0010, -.0110, -.0330), (.0010, -.0110, -.0060), (.0070, -.0100, .0020), (.0010, -.0085, .0110), (.0010, .0085, .0110), (.0070, .0100, .0020), (.0010, .0110, -.0060), (.0010, .0110, -.0330)]
    return pipe(np.array(w) @ F.T + V(*p), .0013, 5, smooth=False) + place(box((-.0110, 0, -.0330), (.0270, .0260, .0050)), p, F)


bails = At(U([bail((x, y, -.0050), d) for x, y, d in ((0, ay1 + .0075, (0, 1, 0)), (-.040, ay0 - .0075, (0, -1, 0)), (ax1 + .0085, .100, (1, 0, 0)), (ax1 + .0085, -.010, (1, 0, 0)))]))
fil = lambda g: outline([(-.0925 + g, -.1550 + g), (-.0925 + g, .1550 - g), (.0925 - g, .1550 - g), (.0925 - g, -.1550 + g)], max(.010 - g / 2, .003))
seat_ = At(U(ext(fil(.0103), -.0242, .0098, 'xy'), ext(fil(.0046) - fil(.0150), -.0044, .0014, 'xy')))      # where the filter lies between lid and case
lid, low = U(lid) - seat_, low - seat_
put('airbox', 'Air cleaner box', F_, [(lid - twr(.1103), 'plastic'), (low - twr(.1103), 'plastic'), (bails, 'steel')], ex=(-.10, -.45, .95), src='pho', fn='Holds the engine air filter.', note='Lid, its valley at the back and the ribbed front rim are traced from the engine bay photo; the length across the van also agrees with the published filter. The case below the rim and the rear corner beside the strut tower are hidden: they are estimated, and the tower\u2019s place is an estimate as well.', seats={0: alug}, tol=.0004)
py_ = np.linspace(-.1400, .1400, 65)
zz = [(y, .0060 if i % 2 else -.0190) for i, y in enumerate(py_)]
put('air_filter', 'Engine air filter', F_, [(At(ext(zz + [(y, z - .0022) for y, z in zz[::-1]], -.0780, .0780, 'yz')) - twr(.1145), 'filter'),
  (At(U(ext(fil(.0050) - fil(.0135), -.0040, .0010, 'xy'), ext(fil(.0110) - fil(.0140), -.0230, .0090, 'xy'), [box((x, 0, -.0225), (.0050, .284, .0022)) for x in (-.026, .026)])) - twr(.1145), 'rubber')],
  ex=(-.10, -.45, 1.24), fn='Pleated paper that stops grit reaching the cylinders. A wear item.', src='pub', note='Drawn after a published size of the replacement filter, 310 \u00d7 185 \u00d7 43 mm with its seal. One corner is cut off here because our strut tower, whose place is estimated, stands too close.')
MO = V(.0670, -.0245, -.0015)                                          # from where the flow meter was drawn to its place on the lid's pipe
MV = lambda x, y, z: V(x, y, z) + MO
TB, TD = eport('throttle_body')                                         # middle of the throttle bore at the plenum, and the way it opens; the rim of the mouth is 103 mm out
ih = [TB + TD * .0795, TB + TD * .1030, (.0464, -.2110, .8453), (.0320, -.2400, .8500), SPG[1] + V(.0010, .0120, 0), SPG[1], SPG[1] - V(0, .0230, 0)]
iq = catmull(ih, 24)
is_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(iq, axis=0), axis=1))])
bel = [(0, .0436), (.0235, .0436), (.0258, .0452), (.0340, .0452), (.0375, .0425)]
for i in range(5):                                                     # bellows between two plain cuffs. They begin close to the throttle body: the photo shows their first ribs beside the engine cover
    t, r_ = .0400 + (is_[-1] - .0800) / 5 * i, .0405 - .0009 * i
    bel += [(t, r_), (t + .0036, r_), (t + .0062, r_ + .0052), (t + .0108, r_ + .0052)]
bel += [(is_[-1] - .0385, .0350), (is_[-1], .0350)]
it, ir = np.array(bel).T
ihp = np.column_stack([np.interp(it, is_, iq[:, k]) for k in range(3)])
at_ = lambda t: np.array([np.interp(t, is_, iq[:, k]) for k in range(3)])


def worm(p, d, r, up=(0, 0, 1), w=.010):
    """Worm-drive clamp: slotted band with its screw housing on top."""
    p, F = V(*p), aim(d, up)
    return U(turn([(r, -w / 2), (r + .0010, -w / 2), (r + .0010, w / 2), (r, w / 2)], p, d, 26), place(rbox((r + .0045, 0, 0), (.0080, .0140, .0120), .0016, 4), p, F), place(cyl((r + .0050, -.0110, 0), (r + .0050, .0120, 0), .0034, n=6), p, F)), p + F[:, 0] * (r + .0085)


w1, w2 = worm(TB + TD * .0885, TD, .0436), worm(SPG[1] - V(0, .0130, 0), (0, 1, 0), .0350, up=(1, 0, .5))
put('intake_hose', 'Intake hose and air flow meter', F_, [(clear(pipe(ihp, ir, 28, smooth=False) - turn([(0, .0700), (.0402, .0700), (.0402, .0985), (.0422, .0990), (.0422, .1034), (.0385, .1040), (.0385, .1130), (0, .1130)], TB, TD, 48) - cyl(SPG[1] - V(0, .0300, 0), SPG[1] + V(0, .0004, 0), .0306, n=36) - cyl(SPG[1], SPG[1] + V(0, .0150, 0), .0280, n=28), 'throttle_body'), 'rubber'), (U(w1[0], w2[0]), 'steel'),
  (U(cyl(MV(-.046, -.392, .8700), MV(-.046, -.392, .9070), .0195, n=26), ext([(-.0660, -.4130), (-.0290, -.4130), (-.0290, -.3660), (-.0390, -.3560), (-.0560, -.3560), (-.0660, -.3660)], .9040, .9090, 'xy', .003).translate(MO), rbox(MV(-.0470, -.3900, .9150), (.0250, .0300, .0140), .0030, 6), [box(MV(-.0470, -.3900 + e, .9222), (.0200, .0020, .0020)) for e in (-.008, 0, .008)]) - lid, 'plastic'),
  (U([screw(MV(-.0475 + s * .0135, -.392 - s * .0165, .9090), (0, 0, 1), .0036) for s in (-1, 1)]), 'steel'), (U(rbox(MV(-.0470, -.3620, .9150), (.0190, .0270, .0130), .0016, 4), rbox(MV(-.0470, -.3540, .9150), (.0215, .0060, .0155), .0014, 4), box(MV(-.0470, -.3610, .9225), (.0080, .0160, .0030))), 'white')], ex=(-.02, -.30, 1.12), src='pho', fn='The meter measures incoming air so the computer can match it with fuel.',
  note='The plug in the air cleaner’s valley and the first ribs beside the throttle body are traced from the engine bay photo; the rest of the hose hides behind the box there. Its ends follow from the throttle body, whose mouth is scaled from Toyota’s drawing, and from the box. That the plug is the air flow meter is likely, not confirmed.', seats={0: [w1[1], w2[1]], 1: [tuple(MV(-.0470, -.3610, .9240))]})
bh = ride([(-.0520, -.2920, .8840), (-.0620, -.2620, .8880), (-.0980, -.2180, .8920), (-.1500, -.1860, .8840), (-.1920, -.1775, .8500), (-.2110, -.1705, .7900), (-.2140, -.1705, .7320)], 0, 0, .5, .9, 1, 1, 1)
kh = endclamps(bh, .0205, .0085, s=.013)
put('breather_hose', 'Large hose from the air cleaner', F_, [(tubing(bh, [.0205, .0205, .0198, .0198, .0205, .0205, .0205, .0205], .0165, .030, 18, 6), 'rubber'), (U(kh[0]), 'steel')], ex=(-.10, -.34, 1.36), src='pho', note='Traced from the photo down to where it passes behind the engine cover. Its lower end is hidden, so its job is not identified.', seats={0: kh[1]})
rpl = [(-.0610, -.1660), (-.0610, -.2360), (-.0445, -.2820), (.0360, -.2860), (.0360, -.1165), (.0070, -.1165)]
rs_ = cut(join(splate(rpl, .9220, .9500, 'xy', .006), splate([(-.0540, -.1720), (-.0540, -.2340), (-.0400, -.2740), (.0300, -.2780), (.0300, -.1240), (.0080, -.1240)], .9400, .9535, 'xy', .003), k=.002), sbox((-.0630, -.2010, .9330), (.0110, .0480, .0150), .004), k=.002)
rs_ = cut(rs_, sbox((-.0100, -.1400, .9250), (.0420, .0440, .0230), .004), k=.002)      # room for the wheel of the throttle under it
rs_ = cast(rs_, .0022, .0007)
rs_ = U(rs_, [box((x, -.2020 - .004 * i, .9530), (.0022, .122 - .012 * i, .0040)) for i, x in enumerate((.0220, .0030, -.0160))], [box((.0010 - .006 * abs(i - 2), -.1500 - i * .0260, .9526), (.0560 - .012 * abs(i - 2), .0022, .0034)) for i in range(5)], rbox((.0100, -.1140, .9330), (.0300, .0100, .0200), .003, 4))
rse = [(.0250, -.1290, .9545), (.0250, -.2700, .9545)]
rs_ = U(rs_, [cyl(V(*q) - V(0, 0, .010), q, .0092, n=20) for q in rse])
put('resonator', 'Black box behind the throttle', F_, [(rs_, 'plastic'), (U([turn([(0, 0), (.0034, 0), (.0034, .0014), (.0022, .0024), (0, .0024)], ((.0220, .0030)[i % 2], -.150 - (i // 2) * .0260, .9546), (0, 0, 1), 10) for i in range(8)]), 'steel'), (rbox((-.004, -.318, .9470), (.0340, .0560, .0030), .0010, 4, R=rot('y', -14)), 'yellow'),
  (U(sheet([(-.2650, .9250), (-.2850, .9300), (-.3000, .9400), (-.3460, .9430)], .0024, -.0110, .0180, 'yz'), box((-.0060, -.3180, .9420), (.0300, .0560, .0024), rot('y', -14)), ribbon([(.0370, -.1260, .9240), (.0370, -.0400, .9240), (.0370, -.0250, .9220), (.0370, -.0185, .9130), (.0370, -.0180, .8900)], (1, 0, 0), .0140, .0022)), 'dark_steel')], ex=(.06, -.20, 1.52), src='pho', note='Traced from the photo with the yellow label beside it. Probably an intake silencer; not confirmed. Its bracket is estimated.', seats={0: rse}, tol=.0003)
rb0 = U(M.batch_hull([rbox((-.0960, .5450, .8380), (.0680, .0900, .0060), .003, 4), rbox((-.0940, .5450, .8060), (.0600, .0800, .0080), .004, 4)]), rbox((-.0960, .5450, .8420), (.0710, .0930, .0040), .0014, 4), rbox((-.0930, .4900, .8300), (.0740, .0230, .0140), .003, 4), [rbox((-.1285, y, .8250), (.0050, .0030, .0270), .0010, 4) for y in (.5100, .5250, .5650, .5800)])
rb1 = cast(join(splate([(-.1290, .8430), (-.1270, .8590), (-.1210, .8640), (-.0670, .8640), (-.0630, .8430)], .5010, .5890, 'xz', .003), splate([(-.1310, .8490), (-.1290, .8700), (-.1230, .8755), (-.0650, .8755), (-.0610, .8490)], .5010, .5560, 'xz', .003), k=.0015), .0018, .0005)
rb1 = U(rb1, [box((-.0950, y, .8758), (.0520, .0020, .0016)) for y in (.5120, .5280, .5440)], [snap_((-.1300, y, .8430), (-1, 0, 0), .013, .015) for y in (.5170, .5740)], [box((-.0960, .5000, .8540 + i * .0060), (.0500, .0030, .0020)) for i in range(3)])
rcn = [conn((x, .4890, .8360), (0, 0, 1), (0, -1, 0), .017, .014, .0140, wire=.004) for x in (-.1190, -.0985)]
RB = V(.0340, .0040, .0250)                                            # from where it was drawn to its place in the photo
put('rear_box', 'Relay box No. 8, A/C clutch relay', L_, [((U(rb0, rb1) - cyl((-.0710, .4895, .8), (-.0710, .4895, .85), .0034, n=12)).translate(RB), 'plastic'), (U(ribbon([(-.0596, .5610, .8256), (-.0306, .5850, .8256)], (.64, -.77, 0), .0340, .0030), box((-.0287, .5867, .8330), (.0030, .0340, .0170), rot('z', 39.5))), 'dark_steel'), (U([c[0] for c in rcn]).translate(RB), 'black'), (U([c[1] for c in rcn]).translate(RB), 'loom')], ex=(.12, .52, 1.36), src='pho', fn='Holds the relay that switches the clutch of the A/C compressor.', note='Clear in the engine bay photo beside the strut tower. Toyota’s drawing for the 2001 Sienna has its relay box No. 8 at this place, and the wiring sheet puts the relay of the A/C clutch in there. Its bracket is estimated.',
  seats={0: [tuple(V(-.0710, .4895, .8370) + RB)], 1: [tuple(V(x, .4890, .8500) + RB) for x in (-.1190, -.0985)]})

# ---- battery ----------------------------------------------------------------------------------------------------
QC, QR = V(-.3410, -.4642, 0), rot('z', -8.2)
BL, BW, BH = .258, .173, .203                                            # JIS D26L: 258 x 170 x 203 mm, 226 over the posts, each within 3 mm (KLB CMF 85D26L data sheet). Toyota's numbers for this van, 28800-03044 and 28800-AA041, are 80D26L
QZ1 = .795                                                             # its top stands where the photo shows it, so tray and foot follow from its height
QZ0 = QZ1 - BH
TUP = QZ0 - .5664                                                      # how much higher the tray stands than when it was first drawn, for a taller battery
qp = lambda x, y, z: QC + QR @ V(x, y, z)
qb = lambda c, s, r=.0012, n=4: rbox(qp(*c), s, r, n, R=QR)
qx = lambda c, s: box(qp(*c), s, QR)
qs = lambda pts, a, b: place(ext(pts, a, b, 'xz'), QC, QR)            # side-view outline drawn along the battery
bcase = M.batch_hull([qb((0, 0, QZ0 + .010), (.1610, BL - .0120, .020), .004, 6), qb((0, 0, QZ1 - .046), (.1660, BL - .0070, .020), .003, 6)])
blid = qs(outline([(-.0865, QZ1 - .0400), (-.0865, QZ1 - .0115), (-.0838, QZ1 - .0105), (-.0838, QZ1), (.0835, QZ1), (.0865, QZ1 - .0040), (.0865, QZ1 - .0400)], .0008), -BL / 2, BL / 2)
blid -= U([qx((.0500, s * (BL / 2 - .0153), QZ1), (.0720, .034, .0050)) for s in (-1, 1)], [qx((-.0850, y, QZ1 - .0110), (.0100, .0080, .016)) for y in (-.066, .066)])
ribs_ = [qx((s * .0815, y, QZ0 + .086), (.0032, .0030, .126)) for s in (-1, 1) for y in np.linspace(-.104, .104, 11)] + [qx((x, s * (BL / 2 - .0050), QZ0 + .086), (.0030, .0032, .126)) for s in (-1, 1) for x in np.linspace(-.060, .060, 6)]
bat = U(bcase, blid, ribs_, qx((0, 0, QZ0 + .0075), (.1700, BL - .0030, .0110)), [qx((0, s * (BL / 2 - .0020), QZ1 - .030), (.090, .0040, .0060)) for s in (-1, 1)])
vent = [qb((.0050, s * .0555, QZ1 + .0012), (.0260, .1030, .0060), .0012) - U([qx((.0050, s * .0555 + i * .0330, QZ1 + .0040), (.0180, .0276, .0024)) for i in (-1, 0, 1)]) for s in (-1, 1)]
post = lambda s, r: turn([(0, -.004), (r + .0045, -.004), (r + .0045, .0010), (r + .0006, .0010), (r - .0004, .0215), (r - .0014, .0225), (0, .0225)], qp(.0435, s * .1025, QZ1), (0, 0, 1), 22)
Q('battery', 'Battery', [(bat, 'plastic'), (qx((-.0330, 0, QZ1 + .0002), (.0420, .2230, .0016)), 'white'), (U(vent), 'black'), (U(post(1, .0084), post(-1, .0078)), 'machined')], (-.55, -.40, .74), src='pub', fn='Stores the energy that cranks the engine.', note='Drawn as an 80D26L, the battery in Toyota’s catalog for this van: 258 × 173 × 203 mm, 226 mm over the posts. Fitment lists of US stores name groups 24F, 34R and 35 instead. Place, angle and the layout of its top come from the engine bay photo.', seats={0: [qp(0, 0, QZ1)]})


def strip(path, wid, t=.0024, lip=.0042):
    """Pressed strap with turned-up edges; its width changes along the path."""
    path = np.array(path, float)
    d = np.gradient(path, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    u = np.cross(d, (0, 1, 0))
    u = u / np.linalg.norm(u, axis=1)[:, None] * np.sign(u[:, 2:])
    s = np.cross(u, d)
    ring = lambda i, a, b, h: [path[i] + s[i] * a * wid[i] / 2 + s[i] * b * .0020 + u[i] * z for a, b in (a, b) for z in (0, h)]
    return U([M.hull_points(np.array(ring(i, a, b, h) + ring(i + 1, a, b, h))) for i in range(len(path) - 1) for a, b, h in (((-1, 0), (1, 0), t), ((-1, 0), (-1, 1), lip), ((1, 0), (1, -1), lip))])


tz = QZ0 - .0030                                                       # top of the tray floor
e1, e2 = V(-.2130, -.4755, .8030), V(-.5110, -.4850, .7000)            # eyes at the two ends
sp = [e1 + [-.006, 0, 0], (-.240, -.4730, .8030), (-.290, -.4730, .8030), (-.350, -.4710, .8030), (-.400, -.4640, .8030), (-.4270, -.4600, .8030), (-.4430, -.4670, .7870), (-.4560, -.4770, .7700), (-.4720, -.4835, .7490), (-.4890, -.4870, .7270), (-.5030, -.4865, .7090), e2 + [.007, 0, 0]]
eye = lambda p, r: cyl(p, p + [0, 0, .0026], r, n=24)
stay = U(strip(sp, [.026, .024, .017, .015, .016, .020, .024, .027, .031, .032, .030, .026]), eye(e1, .0130), eye(e2, .0130)) - U([cyl(p - [0, 0, .01], p + [0, 0, .01], .0036, n=12) for p in (e1, e2)])
Q('battery_clamp', 'Battery hold-down strap', [(U(stay, box((-.2300, -.4660, .8020), (.0200, .1120, .0024), QR), box(qp(-.0890, -.0060, QZ1 + .0062), (.0220, .1040, .0030), QR), box(qp(-.0990, -.0060, QZ1 - .0020), (.0030, .1040, .0150), QR), cyl([*e1[:2], tz + .0196], e1 + [0, 0, .0010], .0036, n=8), cyl(e1 - [0, 0, .0040], e1, .0085, n=6)), 'rust')], (-.62, -.42, 1.10), fn='A loose battery vibrates itself to death. The strap matters.', note=PHO + ' The rod under its rear end is hidden, so it is estimated.', seats={0: [e1 + [0, 0, .0026], e2 + [0, 0, .0026]]})
wells = [(x, y) for x in (-.050, .050) for y in (-.095, .095)]
cup = [(.0145, .0002), (.0125, -.0100), (0, -.0100), (0, -.0125), (.0145, -.0125), (.0170, -.0024), (.0190, -.0020), (.0190, .0002)]
bt_ = U(qx((0, 0, tz - .0012), (.1860, BL + .0130, .0024)), [qx((s * .0925, 0, tz + .0110), (.0024, BL + .0130, .0240)) for s in (-1, 1)], [qx((0, s * (BL / 2 + .0057), tz + .0065), (.1860, .0024, .0150)) for s in (-1, 1)], [qx((s * .0950, 0, tz + .0222), (.0070, BL + .0130, .0020)) for s in (-1, 1)])
bt_ -= U([cyl(qp(x, y, tz - .01), qp(x, y, tz + .01), .0150, n=20) for x, y in wells], [cyl(qp(0, y, tz - .01), qp(0, y, tz + .01), .0060, n=12) for y in (-.060, .060)])
bt_ += U([turn(cup[::-1], qp(x, y, tz), (0, 0, 1), 20) for x, y in wells])
hat = sheet([(-.392, .5189), (-.376, .5189), (-.366, tz - .0099), (-.294, tz - .0099), (-.284, .5189), (-.268, .5189)], .0030, -.5350, -.4750)
E2x, E2y = e2[0], e2[1]
prop_ = U(sheet([(-.4000, tz - .0024), (E2x + .019, tz - .0024), (E2x + .014, tz + .0036), (E2x + .014, e2[2] - .0075), (E2x + .010, e2[2] - .0030), (E2x - .015, e2[2] - .0030)], .0028, E2y - .0200, E2y + .0200), [ext([(E2x + .057, tz - .0024), (E2x + .014, tz - .0024), (E2x + .014, tz + .0576)][::-1], y - .0012, y + .0012, 'xz') for y in (E2y - .0188, E2y + .0188)])
Q('battery_support', 'Battery support', [(U(bt_, hat, prop_, box((e1[0] - .0080, e1[1], tz + .0181), (.0420, .0220, .0024))), 'dark_steel')], (-.42, -.36, .32), src='est', fn='Bolted steel shelf that carries the battery’s weight.', note='Mostly hidden under the battery, so its shape is estimated.', seats={0: [qp(x, y, tz - .0100) for x, y in wells]})
# the plastic tray in it, after Toyota's drawing of 74431-08010: flat floor with two drain holes, low rim with six gaps
rim_ = lambda g, h: qb((0, 0, tz + .0003 + h / 2), (.1796 + g, BL + .0066 + g, h), .0010)
tray_ = rim_(0, .0150) - qx((0, 0, tz + .0127), (.1746, BL + .0016, .0200)) - U([qx((s * .0885, y, tz + .0127), (.0060, .0200, .0100)) for s in (-1, 1) for y in (-.066, .066)], [qx((0, s * (BL / 2 + .0020), tz + .0127), (.0200, .0060, .0100)) for s in (-1, 1)], [cyl(qp(x, y, tz - .01), qp(x, y, tz + .01), .0060, n=16) for x, y in ((.018, -.060), (-.018, .060))])
Q('battery_tray', 'Battery tray', [(tray_, 'plastic')], (-.50, -.38, .50), src='est', fn='Keeps battery acid off the steel below.', note='After Toyota’s own drawing (74431-08010): flat, a low rim with six gaps, two drain holes. Hidden under the battery.', seats={0: [qp(0, 0, tz + .0025)]})
cab = lambda pts, r=.0065, n=10: line(pts, r, n)
pp, pn = qp(.0435, .1025, QZ1 + .011), qp(.0435, -.1025, QZ1 + .011)


def term(c, a, b, r=.0088):
    """Cast post clamp: split ring, pinch ear at angle a, crimp barrel toward b. Returns the clamp and the seat on its ear."""
    A, B_ = (V(math.cos(math.radians(q)), math.sin(math.radians(q)), 0) for q in (a, b))
    e = c + A * .0250
    s = U(turn([(r, -.0075), (.0142, -.0075), (.0152, -.0060), (.0148, .0065), (.0138, .0075), (r, .0075)], c, (0, 0, 1), 24), M.batch_hull([cyl(e - [0, 0, .0070], e + [0, 0, .0070], .0092, n=18), cyl(c + A * .0135 - [0, 0, .0070], c + A * .0135 + [0, 0, .0070], .0080, n=12)]) - cyl(c - [0, 0, .01], c + [0, 0, .01], .0115, n=20))
    s -= box(c + A * .0120, (.0120, .0024, .03), rot('z', a))
    return U(s, M.batch_hull([rbox(c + B_ * .0170, (.0100, .0170, .0110), .0020, 4, R=rot('z', b)), cyl(c + B_ * .0260, c + B_ * .0270, .0078, n=12)]), cyl(c + B_ * .0260, c + B_ * .0400, .0082, n=14)), e + [0, 0, .0070]


def lug(p, d, up, r, hole=.0042, rise=0):
    """Crimped ring terminal on the end of a cable at p, pointing along d. rise: how far the cable lies above the ring"""
    F = np.column_stack([d / np.linalg.norm(d), np.cross(up, d / np.linalg.norm(d)), up])
    return place(U(cyl((-.0160, 0, rise), (.0020, 0, rise), r + .0011, n=12), box((.0010, 0, rise / 2), (.0020, r * 1.7, rise + .0020)), box((.0060, 0, .0001), (.0120, r * 1.7, .0018)), cyl((.0180, 0, -.0008), (.0180, 0, .0010), hole * 1.85, n=20)) - cyl((.0180, 0, -.01), (.0180, 0, .01), hole, n=12), p, F)


tp_, tn_ = term(pp, 200, 95), term(pn, 215, 20)
T0, TD_ = eport('sta_terminal_nut')                                     # the starter's battery terminal; the end of the cable lies under its nut,
LD = V(0, 1, 0)                                                        # pointing this way: in from the driver's side, along the starter
SC, SD_ = pp + .0265 * V(-.906, .4226, 0), unit((.05, -.99, .05))                          # stud on the plus clamp for the starter's cable, and the way its eye points
c1 = [SC + [0, 0, .0014] - SD_ * .0180, (-.3020, -.3110, .7980), (-.2650, -.3010, .7500), (-.2640, -.2995, .6900), (-.2600, -.3050, .6550), (-.2420, -.3120, .6200), (-.2150, -.3110, .5900), (-.1960, -.2980, .5700), T0 + TD_ * .0125 - LD * .0400, T0 + TD_ * .0125 - LD * .0180]
c2 = [pp + [.0060, .0300, 0], (-.318, -.306, .814), (-.385, -.296, .793), (-.4290, -.304, .757)]
c3 = [pn + [.0310, .0113, 0], (-.2580, -.5700, .8070), (-.2360, -.5960, .7800), (-.2340, -.6080, .7000), (-.250, -.590, .600)]
c4 = [pn + [.0310, .0113, -.001], (-.2660, -.5850, .8095), (-.2920, -.6130, .8070), (-.3480, -.6095, .7550), (-.356, -.6095, .690), (-.360, -.660, .630)]
flap = place(rbox((0, 0, 0), (.0360, .0340, .0170), .0030, 4) - rbox((0, 0, -.0040), (.0320, .0300, .0170), .0020, 4), pp + [.0330, .0060, .0080], rot('z', 8) @ rot('y', 62))      # terminal cover, swung open
stud_ = M.batch_hull([cyl(pp + (SC - pp) * .50 - [0, 0, .0035], pp + (SC - pp) * .50 + [0, 0, .0005], .0070, n=16), cyl(SC - [0, 0, .0035], SC + [0, 0, .0005], .0072, n=20)]) - cyl(pp - [0, 0, .01], pp + [0, 0, .01], .0115, n=20)
Q('battery_cables', 'Battery cables', [(U(tp_[0], stud_), 'alu_rough'), (cyl(SC, SC + [0, 0, .0120], .0029, n=14), 'steel'), (U(flap, rbox(pp + [.0135, .0180, -.0010], (.0160, .0080, .0060), .0012, 4)), 'red_plastic'), (cab(c2, .0050, 8), 'loom'), (U(tn_[0], lug(V(*c3[-1]), V(-.05, .05, -1), unit((1, 0, -.05)), .0065), lug(V(*c4[-1]), V(0, -.7, -.7), unit((0, -.7, .7)), .0050)), 'copper'), (U(cab(c3), cab(c4, .0050, 8), bands(c3, .0065, (.45, .75), 8)), 'loom')], (-.45, -.30, 1.02), fn='Heavy cables from the battery to the fuse box and to the body ground, with the clamps for both posts.', note='The terminals are placed from the photo; the hidden runs are estimated. The stud for the starter’s cable on the plus clamp is by eye.', seats={0: [tp_[1], tn_[1]], 1: [tuple(SC + [0, 0, .0023])]})
Q('starter_cable', 'Starter cable', [(U(cab(c1)), 'red_plastic'), (U(clear(lug(V(*c1[-1]) - TD_ * .0135, LD, TD_, .0065, .0043, .0135), 'starter'), lug(V(*c1[0]), SD_, unit(V(0, 0, 1) - SD_ * SD_[2]), .0065, .0033)), 'copper'), (U(bands(c1, .0065, (.30, .70), 8)), 'loom')], (-.45, -.30, .98), src='est',
  fn='Carries the current of the starter, a few hundred amperes for a second or two.', note='Its lower eye lies under the starter’s nut on the side toward the engine, so the starter comes out before the nut (Toyota ACRM033, 19-25). The way in between is estimated.', seats={0: [tuple(T0)]})
PARTS['starter_cable']['ways'] = [TD_]

# ---- fuse boxes, computer ---------------------------------------------------------------------------------------
# Drawn square to the van, then turned to the place the photo gives it, close in front of the battery.
FO, FN, FR_ = V(-.470, -.262, .7785), V(-.4245, -.2735, .7750), rot('z', -6)
Fw = lambda p: FN + FR_ @ (V(*p) - FO)
Ft = lambda g: place(g.translate(tuple(-FO)), FN, FR_)
ell = lambda b, x0, x1, y0, y1, ys: [(x0, y1), (x1, y1), (x1, ys), (b, ys), (b, y0), (x0, y0)]      # outline with the step in its front edge
fb = join(splate(ell(-.5470, -.470, -.5175, -.424, -.262, -.3080), .7570, .7625, 'xy', .002), splate(ell(-.5445, -.470, -.5150, -.424, -.264, -.3105), .7570, .7785, 'xy', .0035), k=.002)
fb = meet(fb, sbox((-.51, -.343, .7), (.2, .1610, .3), .001), sbox(V(-.510, -.389, .7785) - .1 * V(0, -.33, .944), (.4, .4, .2), .001, frame((0, -.33, .944))), k=.002)
in_ = lambda z0, z1, g=0.: ext(outline(ell(-.5405 - g, -.4735 + g, -.5110 - g, -.389, -.2675 + g, -.3145 + g)), z0, z1, 'xy') + box((-.507, -.4030 - g / 2, (z0 + min(z1, .7635)) / 2), (.0670 + 2 * g, .0300 + g, min(z1, .7635) - z0))
lid_ = cast(fb, .002, .0004) - in_(.730, .7760, .0010)
base_ = U(M.batch_hull([rbox((-.507, -.364, .728), (.080, .112, .020), .004, 6), rbox((-.507, -.362, .679), (.070, .104, .008), .004, 6)]), M.batch_hull([rbox((-.4935, -.290, .728), (.047, .050, .020), .004, 6), rbox((-.4920, -.292, .679), (.040, .046, .008), .004, 6)]),
          ext(outline(ell(-.5410, -.4730, -.5115, -.4190, -.2670, -.3140), .002), .7300, .7740, 'xy') - box((-.507, -.4060, .7770), (.090, .0360, .0300)) - box((-.507, -.3400, .7745), (.090, .170, .0020)), ext(outline(ell(-.5450, -.4710, -.5155, -.4225, -.2640, -.3100), .003), .7460, .7500, 'xy'), [rbox((-.5455, y, .712), (.0060, .0022, .044), .0010, 6) for y in np.linspace(-.408, -.322, 6)], [snap_((-.5455, y, .7510), (-1, 0, 0)) for y in (-.340, -.385)], snap_((-.4695, -.330, .7510), (1, 0, 0)),
          rbox((-.4920, -.250, .727), (.046, .030, .022), .003, 6), M.batch_hull([rbox((-.545, -.402, .728), (.012, .030, .012), .003, 6), cyl((-.5600, -.4040, .7320), (-.5600, -.4040, .7360), .0125, n=24)]), M.batch_hull([rbox((-.514, -.284, .728), (.010, .018, .012), .003, 6), cyl((-.5290, -.2840, .7320), (-.5290, -.2840, .7360), .0110, n=24)]),
          cyl((-.525, -.408, .690), (-.532, -.426, .688), .011, n=20)) - (ext(outline(ell(-.5392, -.4748, -.5097, -.389, -.2688, -.3158)), .733, .780, 'xy') + box((-.507, -.4025, .7480), (.0644, .0290, .0300)))
fs = [(-.5600, -.4040, .736), (-.5290, -.2840, .736)]
base_ -= U([cyl(V(*q) - [0, 0, .010], V(*q) + [0, 0, .010], .0034, n=14) for q in fs])
PQX = (-.5030, -.4805)
pq = [conn((x, -.247, .736), (0, 0, 1), (0, 1, 0), .017, .013, .015) for x in PQX]
fe = Fw(fs[0])
fbr = ribbon([(fe[0] + .008, fe[1] + .001, .7271 - .0013), (fe[0] - .012, fe[1] - .010, .7271 - .0013), (-.5700, -.4300, .7500), (-.6010, -.4390, .7924), (-.6320, -.4440, .7924)], (.15, -1, 0), .0220, .0026)      # strap from the front ear to the radiator support
base_ -= ext(outline(ell(-.5340, -.4800, -.5050, -.4100, -.2740, -.3200)), .7285, .7400, 'xy')                                                  # room for the feet of the fuses
OMF = 'Which fuse sits where, and what it feeds, is from Toyota’s 2003 owner’s manual. '
RELAYS = 'The names of the relays are from Toyota’s drawing of the box for the 2001 Sienna, their colors from a photo.'
fbf = FB.fill(FB.FRONT, clip=Ft(in_(.70, .80, -.0006)))
seen = lambda g: [(m, c) for m, c, _ in g]
Q('fuse_box', 'Fuse and relay box, front', [(fbr, 'rust'), (Ft(base_), 'plastic'), (Ft(U([q[0] for q in pq])), 'black'), (Ft(U([q[1] for q in pq])), 'loom')], (-.44, -.46, .92), fn='Holds the fuses of the low beams, the fog lights and the brakes, close to the lamps.', note='Outline, stepped front edge and sloping end are traced from the engine bay photo. Its strap to the radiator support is estimated.', seats={0: [tuple(Fw(q)) for q in fs], 1: [tuple(Fw((x, -.247, .7510))) for x in PQX]})
c2x = catmull(np.array([tuple(q) for q in c2], float), 10)
notch = U([M.batch_hull([ball(q - [0, 0, h], .0062, 8) for q in w for h in (0, .03)]) for w in zip(c2x[-14:-1], c2x[-13:])], ball(c2x[-1], .0062, 8))      # the battery's cable comes in under its rim
Q('fuse_lid', 'Lid of the front fuse box', [(Ft(lid_) - notch, 'plastic')], (-.44, -.46, 1.28), fn='Keeps water off the fuses. Two hooks hold it.', note='Traced from the engine bay photo.')
Q('fuses', 'Fuses and relays, front box', seen(fbf), (-.44, -.46, 1.10), src='der', fn='Each fuse melts before its wire can. The relays switch what is too strong for a small switch.', note=OMF + 'That drawing is not to scale, so the size is from the engine bay photo. The names of the relays are from Toyota’s drawing of the box for the 2001 Sienna, two of their colors from its catalog.')

# The long box beside the battery, along the fender. Its own directions: x to the fender, y to the rear, z up, 0 at the inner rear corner of the board. The narrow tail climbs over the strut tower.
KS, SB = FB.SIDE.k[0], FB.SIDE
Lt, Ltail = (lambda g: place(g, SB.o, SB.turn())), rot('x', math.degrees(math.atan(SB.bend[1])))
Lw = lambda p: SB.o + SB.turn() @ V(*p)
WD = [(0, 0), (440 * KS, 0), (440 * KS, -815 * KS), (245 * KS, -965 * KS), (0, -965 * KS)]
TL = lambda y0, y1: [(250 * KS, y0), (440 * KS, y0), (440 * KS, y1), (250 * KS, y1)]
tilt_ = lambda g: place(g, R=Ltail)
lw_ = cast(join(splate(WD, -.0060, .0320, 'xy', .0045, .0045), splate(WD, -.0060, -.0004, 'xy', .0016, .0070), k=.002), .0021, .0004)
lt_ = tilt_(cast(join(splate(TL(-.004, .262), -.0010, .0320, 'xy', .0045, .0045), splate(TL(-.004, .262), -.0010, .0040, 'xy', .0016, .0065), k=.002), .0021, .0004))
lid2 = lw_ + lt_ - ext(off(outline(WD, .001), .0022), -.02, .0298, 'xy') - tilt_(ext(off(outline(TL(-.02, .262), .001), .0022), -.02, .0298, 'xy'))
hook2 = [(0, -.040, -.0010), (0, -.140, -.0010)]
lid2 += U([M.batch_hull([rbox((-.0085, y, .0010), (.0032, .0150, .0120), .0010, 4), rbox((-.0070, y, .0090), (.0040, .0110, .0040), .0010, 4)]) for _, y, _ in hook2])
EAR2 = (-.0140, -.1000)                                                # two bolts on the fender side, as in a photo of the open box
foot2 = M.batch_hull([rbox((.0245, -.0915, -.0125), (.0450, .1730, .0040), .0015, 4), rbox((.0240, -.0915, -.0745), (.0380, .1560, .0060), .0025, 4)])
base2 = U(ext(off(outline(WD, .001), .0014), -.0115, -.0034, 'xy') - ext(off(outline(WD, .001), -.0016), -.0098, 0, 'xy'), tilt_(ext(off(outline(TL(.0006, .168), .001), .0014), -.0115, -.0034, 'xy') - ext(off(outline(TL(-.01, .170), .001), -.0016), -.0098, 0, 'xy')), foot2,
          [rbox((-.0010, -.018 - i * .0245, -.044), (.0060, .0022, .054), .0009, 6) for i in range(7)], [rbox((-.0062, y, -.0080), (.0100, .0100, .0040), .0010, 4) for _, y, _ in hook2],
          [M.batch_hull([rbox((.0790, y, -.0095), (.0120, .0260, .0066), .0015, 4), cyl((.0970, y, -.0128), (.0970, y, -.0062), .0095, n=24)]) for y in EAR2], rbox((.0220, -.1840, -.0220), (.0480, .0220, .0120), .0020, 4))
base2 -= U([cyl((.0970, y, -.03), (.0970, y, .01), .0034, n=14) for y in EAR2])
P2 = (.0100, .0345)
p2 = [conn((x, -.1870, -.0280), (0, 0, -1), (0, -1, 0), .020, .015, .0165) for x in P2]
put('fuse_box_2', 'Fuse and relay box, side', L_, [(Lt(base2), 'plastic'), (Lt(U([q[0] for q in p2])), 'black'), (Lt(U([q[1] for q in p2])), 'loom')], ex=(-.20, -.66, 1.00), src='pho',
    fn='Most of the fuses under the hood, right where the battery’s cable arrives.', note='Its rear corner, its inner edge and the narrow tail over the strut tower are read from the engine bay photo, the shape from Toyota’s owner’s manual. One picture cannot fix the height: it may be off by 15 mm. The foot below is estimated.', seats={0: [tuple(Lw((.0970, y, -.0062))) for y in EAR2], 1: [tuple(Lw((x, -.1965, -.0370))) for x in P2]})
put('fuse_lid_2', 'Lid of the side fuse box', L_, [(Lt(lid2), 'plastic'), (Lt(rbox((.0400, -.0900, .0322), (.0300, .0420, .0006), .0002)), 'white')], ex=(-.20, -.66, 1.40), src='pho', fn='Two hooks on the battery side hold it.', note='Read from the engine bay photo. The real one has the map of the fuses printed inside.')
put('fuses_2', 'Fuses and relays, side box', L_, seen(FB.fill(SB, cream=(895, 1645))), ex=(-.20, -.66, 1.20), src='der', fn='The fuses that feed other fuses, the radiator fans, the horn, the high beams and the fuel injection.', note=OMF + 'Drawn without the towing package, which has stronger fuses for the radiator fans. ' + RELAYS)

DU = [((-.2060, -.6500, .8000), (0, .0440, .0800)), ((-.1800, -.6500, .8010), (0, .0440, .0800)), ((-.1500, -.6515, .8000), (0, .0440, .0780)), ((-.1120, -.6530, .7800), (.0300, .0440, .0720)), ((-.0960, -.6530, .7440), (.0600, .0440, .0400)), ((-.0960, -.6500, .7120), (.0640, .0400, .0400)), ((-.0960, -.6345, .7060), (.0640, .0060, .0480))]      # air inlet: middle and size of its section, from the mouth to the case of the air cleaner
du_ = lambda g: U([M.batch_hull([rbox(c, tuple(max(q + g, .004) for q in s), .006, 6) for c, s in (a, b)]) for a, b in zip(DU, DU[1:])])
du = du_(.0044) - du_(0) - box((-.2100, -.65, .80), (.0100, .2, .3)) - box((-.0960, -.6200, .7060), (.2, .0280, .2))
du = U(du, [M.batch_hull([rbox((x, -.6500, .8450), (.0030, .0400, .0040), .0010, 4), rbox((x, -.6725, .8200), (.0030, .0040, .0300), .0010, 4)]) for x in (-.190, -.165)], M.batch_hull([rbox((-.1900, -.6240, .8350), (.0240, .0100, .0034), .0010, 4), cyl((-.1900, -.6130, .8333), (-.1900, -.6130, .8367), .0095, n=20)])) - cyl((-.1900, -.6130, .80), (-.1900, -.6130, .85), .0034, n=16)
stay = U(rbox((-.1900, -.6120, .8318), (.0180, .0200, .0022), .0008, 4), rbox((-.1900, -.6031, .7880), (.0180, .0022, .0890), .0008, 4)) - cyl((-.1900, -.6130, .80), (-.1900, -.6130, .85), .0034, n=16)
put('air_inlet', 'Air inlet duct', F_, [(du, 'plastic'), (stay, 'dark_steel')], ex=(-.10, -.66, 1.05), src='est', fn='Leads cool outside air from beside the fender into the air cleaner.', note='Estimated after Toyota’s drawing (17750-0A020). It lies hidden in the engine bay photo: the strip beside the air cleaner, once taken for this duct, is the tail of the fuse box.', seats={0: [(-.1900, -.6130, .8367)]})

CA = V(-.316, -.238, 0)                                                # axis of the round part of the actuator
dee = [(-.268, -.1870), (-.316, -.1885)] + [(CA[0] - .0495 * math.sin(t), CA[1] + .0495 * math.cos(t)) for t in np.linspace(.1, math.pi - .1, 21)] + [(-.316, -.2875), (-.268, -.2890)]
slope = lambda x: min(.8045, .8045 + (x + .294) * .74)
skin_ = lambda e, z: [(CA[0] + .003 + (x - CA[0] - .003) * (1 - e / .049), CA[1] + (y - CA[1]) * (1 - e / .049), z(x)) for x, y in dee + [(-.294, -.1880), (-.294, -.2880)]]
dome = M.hull_points(np.array(skin_(0, lambda x: .700) + skin_(0, lambda x: slope(x) - .0028) + skin_(.0009, lambda x: slope(x) - .0009) + skin_(.0032, slope)))      # round-fronted cover, its top sloping down toward the front
dome -= U(rbox((-.262, -.290, .7805), (.0480, .0360, .150), .003, 6), rbox((-.262, -.238, .7855), (.020, .018, .018), .002, 6), [cyl((-.2822, y, .7845), (-.2540, y - .0005, .7900), .0074, n=12) for y in (-.2395, -.2625)])      # a flat for the battery cable, two holes for the boots of the throttle cables
sk_ = U(rbox((-.316, -.238, .6955), (.100, .104, .0200), .003, 8), box((-.316, -.238, .6960), (.1016, .1056, .0030)))
ca = U(dome, sk_, turn([(0, .650), (.034, .650), (.040, .654), (.0465, .655), (.0465, .672), (.049, .674), (.049, .687), (0, .687)], CA, (0, 0, 1), 44),
       [snap_((-.3665, y, .694), (-1, 0, 0), .013, .014) for y in (-.255, -.221)], *[box((CA[0] + .0465 * math.cos(t), CA[1] + .0465 * math.sin(t), .6635), (.0040, .0040, .017), rot('z', math.degrees(t))) for t in np.linspace(0, 2 * math.pi, 17)[:-1]])
c3 = [(-.3575, -.2810, .7055), (-.3575, -.1950, .7055), (-.2765, -.2810, .7055)]
cb = U([M.batch_hull([rbox((x, y, .6845), (.018, .018, .0030), .0012, 6), rbox((CA[0] + (x - CA[0]) * .4, CA[1] + (y - CA[1]) * .4, .6845), (.03, .03, .0030), .0012, 6)]) for x, y, z in c3], [rbox((-.3675, s * .037 + CA[1], .6780), (.0025, .026, .016), .001, 6) for s in (-1, 1)])
cf = [(-.3480, -.3290, .5588 + TUP), (-.3180, -.3130, .5588 + TUP), (-.2880, -.3290, .5588 + TUP)]                                                          # bracket after Toyota's drawing (ACRM033, 19-22): an upright plate with two large holes, its foot held by three bolts under the battery tray
cb += ribbon([(-.3180, -.2650, .6845), (-.3180, -.2975, .6845), (-.3180, -.2975, .5575 + TUP), (-.3180, -.3460, .5575 + TUP)], (1, 0, 0), .0880, .0026) - U([cyl((x, -.31, .6250 + TUP / 2), (x, -.28, .6250 + TUP / 2), .0110, n=28) for x in (-.3400, -.2960)], [cyl((x, y, z - .01), (x, y, z + .01), .0034, n=14) for x, y, z in cf], [cyl((x, -.3390, cf[0][2] - .01), (x, -.3390, cf[0][2] + .01), .0040, n=14) for x in (-.3280, -.3080)])
cb += U([bolt(p, (0, 0, 1), .010, shank=.008) for p in c3])
cq = conn((-.2800, -.2020, .8035), (0, 0, 1), (1, 0, 0), .020, .015, .0145)
Q('cruise_actuator', 'Cruise control actuator', [(ca, 'plastic'), (cb, 'rust'), (cq[0], 'black'), (cq[1], 'loom'), (U([turn([(.0073, 0), (.0098, 0), (.0098, .006), (.0086, .010), (.0073, .010)], (-.2730, y, .7863), (1, -.018, .196), 14) for y in (-.2396, -.2626)]), 'rubber')], (-.32, -.40, .80), fn='Pulls the throttle for you to hold a set speed.',
  note='The black cover and its cables are clear in the photo. Toyota’s drawing of the starter job (Camry with this engine, ACRM033 19-22) shows the same cover, names it and gives the kind of its bracket: two large holes and three bolts under the battery tray. Sizes of the bracket are by eye.', seats={0: cf, 1: [(-.2800, -.2020, .8180)]})
EX = .5375                                                             # face of the computer that lies on the bracket
eh = rbox((.5215, .620, .7480), (.0290, .168, .130), .004) + rbox((.5270, .620, .7480), (.0035, .176, .137), .0012)
eh -= box((.5055, .620, .7600), (.0050, .150, .088))
eh += U([rbox((.5070, .555 + i * .013, .7600), (.0070, .0026, .086), .0010, 6) for i in range(11)], [bolt((.5262 - .0008, y, z), (-1, 0, 0), .0060, .0030, .006, washer=False) for y in (.5385, .7015) for z in (.690, .807)])
ears = U([M.batch_hull([box((EX - .0015, .620 + s * .076, z), (.0028, .010, h)), box((EX - .0015, .620 + s * .0935, z), (.0028, .013, h * .55))]) for s, z, h in ((-1, .780, .046), (1, .725, .046))]) + box((EX - .0015, .620, .752), (.0028, .150, .112))
eb = [(EX, .5265, .780), (EX, .7135, .725)]
ears -= U([cyl((EX - .01, y, z), (EX + .01, y, z), .0032, n=14) for x, y, z in eb])
CN = [(.5575, .036, 'white'), (.5990, .034, 'dial'), (.6390, .034, 'white'), (.6795, .030, 'dial')]


def header(y, w):
    """Edge connector: moulded shell, two rows of pins, latch post in the middle."""
    s = rbox((.5170, y, .6820), (.0240, w, .0330), .0022, 6) - box((.5170, y, .6700), (.0195, w - .0045, .0250))
    pins = U([box((x, y + q, .6750), (.0010, .0010, .0200)) for x in (.5110, .5230) for q in np.linspace(-w / 2 + .0050, w / 2 - .0050, 7)])
    return s + rbox((.5170, y, .6760), (.0072, w * .62, .0195), .0010, 6) + rbox((.5040, y, .6760), (.0030, w * .34, .0140), .0010, 6), pins


hd = [header(y, w) for y, w, _ in CN]
Q('ecu', 'Engine computer', [(U(eh, ears, [box((.5342, y, .8060), (.0030, .0160, .0230)) for y in (.555, .690)]), 'alu')] + [(U([h[0] for h, c in zip(hd, CN) if c[2] == m]), m) for m in ('white', 'dial')] + [(U([h[1] for h in hd]), 'brass')], (.0, .30, 1.10), src='est', fn='Reads the sensors and sets spark and fuel for every combustion event.', note='Position is estimated: behind the glovebox.',
  seats={0: eb, 1: [(.5170, y, .6663) for y, *_ in CN]})
def curl(p, d, to, r, angs, s0=-.008, s1=.006):
    """First points of a cable that leaves p along d and bends toward `to`, r round the bend: it starts s0 before p and runs straight to s1."""
    d, to = unit(d), V(*to)
    n, q = unit(to - d * (d @ to)), p + d * s1
    return [p + d * s0, q] + [q + r * (math.sin(a) * d + (1 - math.cos(a)) * n) for a in np.radians(angs)]


A0, AD_ = eport('accel_cable', (0, 0, .0505))                           # end of each boot, and the way it points
Z0, ZD_ = eport('throttle_cable', (0, 0, .0505))
ends, boots = [], []                                                    # wire on the wheel, threaded sleeve with its nuts and boot of both cables come from the bench; what follows behind the boots is drawn here
for i, p, d in (('accel_cable', A0, AD_), ('throttle_cable', Z0, ZD_)):
    a, b = loose(i)[0].trim_by_plane(-d, -float(d @ p)).split_by_plane(d, float(d @ p) - .0115)
    boots.append(a), ends.append(b)
ends += loose('cable_nut')
tc = [[*curl(A0, AD_, (0, 0, -1), .026, (30, 60, 85)), (-.0560, -.2300, .8620), (-.0670, -.2350, .8380), (-.0880, -.2405, .8220), (-.1150, -.2440, .8155), (-.1500, -.2455, .8145), (-.1900, -.2465, .8135), (-.2250, -.2470, .8085), (-.2500, -.2450, .7980), (-.2780, -.2400, .7855)],
      [(.3320, -.3450, .8450), (.3000, -.3340, .8570), (.2620, -.3180, .8580), (.2150, -.3000, .8380), (.1650, -.2850, .8080), (.1100, -.2720, .7890), (.0400, -.2600, .7810), (-.0160, -.2640, .7770), (-.0770, -.2700, .7820), (-.1390, -.2680, .7900), (-.1974, -.2660, .7970), (-.2400, -.2640, .7955), (-.2780, -.2625, .7855)],
      [*curl(Z0, ZD_, (0, .25, -1), .024, (35, 70, 100), s1=.004), (-.0975, -.2280, .8060), (-.1100, -.2300, .7650), (-.1381, -.2500, .7370), (-.1561, -.2779, .7091), (-.1661, -.3068, .6782), (-.1788, -.3247, .6413), (-.1813, -.3273, .5980), (-.1983, -.3395, .5608), (-.2311, -.3451, .5334), (-.2643, -.3391, .5061), (-.2893, -.3221, .4755), (-.2975, -.2960, .4400), (-.2970, -.2850, .4020), (-.2970, -.2850, .3860)]]
btr = [bellows(V(-.2820, y, .7845), V(-.2540, y - .0005, .7900), .0068, .0052, 3, n=16) for y in (-.2395, -.2625)]
fer = U([turn([(0, 0), (.0056, 0), (.0056, .0180), (.0048, .0200), (0, .0200)], tc[2][-1], unit(V(*tc[2][-2]) - V(*tc[2][-1])), 14)], *bands(tc[1], .0045, (.42, .60), 5, .014, 12, .0009), *bands(tc[2], .0045, (.40, .62), 5, .014, 12, .0009))
tseat = {k: [eport('cable_nut', n=n)[0]] for k, n in enumerate((1, 3))}      # the nut behind the bracket on each cable
Q('throttle_cables', 'Throttle and cruise cables', [(U([cab(q, .0045) for q in tc], tubing([tc[1][k] for k in (-4, -3, -2)], [.0078] * 3, .0045, .06, 14), btr, turn([(0, 0), (.0150, 0), (.0150, .003), (.0105, .004), (.0105, .008), (.0135, .009), (.0080, .022), (0, .022)], (.3270, -.3433, .8480), (-.93, .31, .33), 20), boots), 'rubber'),
  (U(fer, ends), 'steel')], (-.18, -.32, 1.16), fn='Steel wires in sleeves. One runs from the gas pedal to the cruise control actuator, one from there to the upper wheel of the throttle. The third tells the gearbox how far the throttle is open.',
  note='The two that enter the cruise control actuator are traced from the photo. The ends on the throttle body follow Toyota’s drawing (ACRM033V2 10-9, a car without cruise control). That the pedal pulls the throttle through the actuator is read off the photo, not confirmed. The way of the third one down to the gearbox is hidden and estimated.', seats=tseat)
def loom(pts, r, a, b, sub=6, n=7):
    """Split corrugated conduit over part of a wire run, between fractions a and b of its length."""
    q = catmull(pts, sub)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(a * s[-1], b * s[-1], max(4, int((b - a) * s[-1] / .0085)))
    return pipe(np.column_stack([np.interp(t, s, q[:, i]) for i in range(3)]), (r + .0016) * .97, n, smooth=False, ribs=.17)


def strap(p, d, r, u, reach, up=(0, 0, 1)):
    """Steel clip hugging a harness, with a bolt tab reaching out along u. Returns the clip and its bolt seat."""
    p, F = V(*p), aim(d, up)
    u = V(*u) / np.linalg.norm(u)
    q = p + u * (r + reach) - [0, 0, r + .0006]
    R = np.column_stack([u, np.cross((0, 0, 1), u), (0, 0, 1)])
    return U(turn([(r, -.006), (r + .0014, -.006), (r + .0014, .006), (r, .006)], p, d, 16), box(p + u * (r + reach) / 2 - [0, 0, r + .0006], (r + reach, .012, .0016), R), cyl(q - [0, 0, .0008], q + [0, 0, .0008], .0095, n=20) - cyl(q - [0, 0, .01], q + [0, 0, .01], .0033, n=12)), q + [0, 0, .0008]


# the trunks: radius, where they wear a split conduit, where they are taped
rear = [(.327, .200, .800), (.285, .187, .7857), (.2441, .1298, .7678), (.2100, .0735, .7582), (.1835, .0165, .7515), (.1538, -.0102, .7520), (.1203, -.0276, .7622), (.0872, -.0258, .7838), (.0508, -.0168, .7975), (.0169, -.0229, .8163), (-.0116, -.0459, .8315), (-.0399, -.0738, .8333), (-.0692, -.0980, .8260), (-.0970, -.1060, .8215), (-.1200, -.0960, .8280), (-.1366, -.0729, .8384), (-.1640, -.0177, .8529), (-.1825, .0510, .8605), (-.1925, .1368, .8634), (-.1980, .2360, .8640)]      # over the rear bank, between plenum and throttle body
timing_end = ride([(.327, .18, .8), (.285, .185, .7757), (.24, .215, .7557), (.182, .25, .75), (.18, .3, .748), (.172, .338, .748)], 0, .3, 1, 1, 1, 1)
hr = [(rear, .0078, (.07, .26), (.03, .30, .42, .55, .78, .95)),
      (timing_end, .0070, (.15, .55), (.70, .95)),
      ([(-.0880, -.1050, .8225), (-.1012, -.1427, .8356), (-.1244, -.1723, .8263), (-.1469, -.1984, .8084), (-.1653, -.2229, .7842), (-.1873, -.2425, .7589), (-.2127, -.2552, .7323), (-.2365, -.2635, .7080), (-.2480, -.2700, .7040)], .0070, (.30, .70), (.20, .85)),
      ([tuple(Fw((-.5320, -.4260, .688))), (-.560, -.470, .680), (-.690, -.500, .690), (-.728, -.40, .722), (-.728, .40, .722), (-.690, .50, .690), (-.560, .665, .700)], .0070, (.08, .15), (.05, .18, .34, .50, .66, .92)),
      (ride([(-.2200, -.2580, .7250), (-.2400, -.1950, .7060), (-.2750, -.1500, .7000), (-.31, -.13, .698), (-.345, -.076, .7), (-.352, -.04, .66)], 0, 0, 1, 1, 1, 1), .0045, None, (.5,)),
      ([(-.0545, -.0880, .8300), (-.0354, -.0818, .7994), (-.0053, -.0739, .7786), (.0266, -.0573, .7726), (.0369, -.0216, .7731), (.0505, .0095, .7865), (.0500, .1240, .7860), (.0500, .2440, .7860)], .0040, None, (.4, .8)),
      ([(-.2480, -.2700, .7040), (-.2590, -.2810, .6880), (-.2600, -.2810, .6600), (-.2680, -.2720, .6400), (-.2850, -.2640, .6330), (-.375, -.262, .632), (-.415, -.288, .638), (-.450, -.310, .648), (-.462, -.385, .657), (-.500, -.402, .686)], .0055, None, (.3, .7)),
      ([(-.218, .497, .728), (-.242, .492, .698), (-.262, .512, .678), (-.300, .540, .676), (-.360, .590, .666), (-.422, .642, .658), (-.478, .644, .660), (-.560, .665, .700)], .0045, None, (.3, .6)),
      # beside the engine cover: a thin sleeve down to the radiator, then two wires to the plugs of the gearbox (range switch, solenoids)
      ([(-.2230, -.2570, .7250), (-.2360, -.2330, .7400), (-.2510, -.2060, .7560), (-.2530, -.1860, .7760), (-.2600, -.1730, .7900), (-.2750, -.1690, .7940), (-.3100, -.1680, .7940), (-.3400, -.1655, .7920), (-.3650, -.1650, .7820), (-.3820, -.1655, .7680)], .0040, None, (.50, .97)),
      ([(-.3790, -.1645, .7710), (-.4000, -.1635, .7500), (-.4150, -.1660, .7200), (-.4180, -.1760, .6800), (-.4227, -.1770, .6434), (-.4248, -.1801, .6060), (-.4156, -.1946, .5729), (-.3927, -.2092, .5467), (-.3712, -.2283, .5223), (-.3560, -.2500, .4955), (-.3456, -.2662, .4629), (-.3350, -.2790, .4290), (-.3312, -.2790, .4042)], .0022, None, ()),
      ([(-.3790, -.1665, .7690), (-.4040, -.1690, .7480), (-.4200, -.1720, .7180), (-.4240, -.1820, .6780), (-.4250, -.1830, .6409), (-.4246, -.1877, .6014), (-.4123, -.1993, .5656), (-.3927, -.2171, .5357), (-.3793, -.2423, .5077), (-.3685, -.2687, .4796), (-.3581, -.2892, .4469), (-.3470, -.3030, .4110), (-.3450, -.3140, .3780), (-.3450, -.3215, .3600), (-.3445, -.3225, .3500), (-.3418, -.3216, .3428)], .0022, None, ())]
# single wires from a trunk to a plug on the engine: for each socket the way to it
leads = {'temp_sensor': [[(.172, .338, .748), (.13, .358, .765), (.075, .364, .78), (.03, .366, .78)]],
         'ps_switch': [[(.172, .338, .748), (.215, .36, .68), (.232, .385, .6)]],
         'af_sensor': [[(.18, .12, .75), (.183, .135, .71)], [(-.2850, -.2640, .6330), (-.3260, -.2800, .6050), (-.3420, -.2850, .5600), (-.3600, -.2860, .5350), (-.3663, -.2827, .5125), (-.3873, -.2393, .5053)]],
         'starter': [[(-.2480, -.2700, .7040), (-.2475, -.2950, .6900), (-.2475, -.2960, .6500), (-.2510, -.2950, .6050), (-.2610, -.2915, .5760)]],
         'cam_sensor': [[(.1275, -.0255, .7585), (.1393, -.0461, .7413), (.1492, -.0698, .7273), (.1531, -.0931, .7101), (.1493, -.1103, .6870), (.1387, -.1162, .6605), (.1253, -.1164, .6345), (.1066, -.1148, .6120), (.0869, -.1081, .5880), (.0740, -.0960, .5620), (.0660, -.0850, .5480), (.0605, -.0785, .5480)], [(-.2400, -.1950, .7060), (-.2520, -.1790, .6990), (-.2590, -.1580, .6900), (-.2660, -.1400, .6790)]],
         'oil_valve': [[(.0365, -.0185, .8075), (.0279, -.0033, .7762), (.0085, -.0255, .7585), (-.0013, -.0337, .7509)], [(-.0950, -.1070, .8210), (-.1050, -.1480, .8150), (-.1130, -.1800, .8080), (-.1230, -.1960, .7980)]],
         'throttle_sensor': [[(.1135, -.0290, .7655), (.1166, -.0612, .7612), (.1219, -.0886, .7520), (.1277, -.1166, .7459), (.1300, -.1446, .7489), (.1270, -.1750, .7560), (.1210, -.2100, .7700), (.1240, -.2400, .7900), (.1350, -.2490, .8030)]],
         'idle_valve': [[(-.0740, -.1010, .8240), (-.0579, -.1337, .8174), (-.0321, -.1494, .8153), (-.0135, -.1690, .8024), (-.0026, -.1884, .7819), (.0010, -.2060, .7600), (.0000, -.2240, .7400)]],
         'flap_valve': [[(.24, .215, .7557), (.232, .225, .78)]],
         'knock': [[(.0435, -.0185, .8005), (.0353, .0074, .7919), (.0238, .0144, .7671), (.0055, .0052, .7470), (-.0191, -.0073, .7381), (-.0464, -.0047, .7309), (-.0625, .0119, .7137), (-.0664, .0303, .6918), (-.0660, .0430, .6660), (-.0720, .0490, .6470)], [(-.1875, .0725, .8635), (-.1695, .0816, .8418), (-.1546, .0861, .8166), (-.1352, .0853, .7945), (-.1123, .0780, .7773), (-.0952, .0680, .7555), (-.0925, .0621, .7272), (-.1052, .0601, .7007), (-.1190, .0684, .6762), (-.1240, .0860, .6560)]],
         'crank_sensor': [[(-.335, .25, .795), (-.3385, .285, .735), (-.329, .315, .6844), (-.314, .323, .6354), (-.2855, .3377, .5928), (-.2739, .3598, .5504), (-.2713, .378, .5069), (-.2688, .3891, .4632)]],
         'oil_switch': [[(-.262, .402, .525), (-.246, .415, .528)]],
         'alternator': [[(-.198, .225, .866), (-.2511, .2289, .8597), (-.2963, .237, .8384), (-.3240, .2460, .8020), (-.3360, .2510, .7740), (-.3480, .2545, .7560), (-.3650, .2610, .7490), (-.3860, .2760, .7480), (-.3981, .2956, .748)]],
         'compressor': [[(-.3860, .2760, .7480), (-.3990, .2830, .7380), (-.421, .2911, .7079), (-.4654, .2997, .6655), (-.4814, .3191, .6131), (-.4800, .3270, .5700), (-.4600, .3440, .5300), (-.4390, .3590, .5125)]]}
rides = {i: (0, 0) for i in (('starter', 0), ('af_sensor', 1), ('cam_sensor', 0), ('cam_sensor', 1), ('oil_valve', 0), ('oil_valve', 1), ('throttle_sensor', 0), ('idle_valve', 0), ('knock', 0), ('knock', 1))}      # drawn for the engine where it stands now
leads = {i: [ride(q, *rides.get((i, n), (1,))) for n, q in enumerate(L_)] for i, L_ in leads.items()}
run, tape_, lm = [], [], []
for q, r, c, ts in hr:
    run.append(line(q, r, 7, .0015))
    lm += [loom(q, r, *c)] if c else []
    tape_ += bands(q, r, ts, 4, .012, 7)
size = {'coil': (.0190, .0140, .0180), 'injector': (.0170, .0130, .0170)}
# the last three centimeters before a plug: the single wires in the colors of data/wiring.json, in the order of their pins, before they go into the taped bundle
WPINS = {k: [q[1].split('/') for q in p['pins']] for k, p in json.loads((Path(__file__).resolve().parents[1] / 'data' / 'wiring.json').read_text())['plugs'].items()}
WMAT = dict(BLK='w_black', BLU='w_blue', BRN='w_brown', GRN='green', GRY='w_gray', LTGRN='pale_green', ORG='w_orange', PNK='w_pink', RED='red_plastic', VIO='purple', WHT='white', YEL='yellow')
cw = {m: [] for m in WMAT.values()}
_mid = {k: np.mean([np.array(m.bounding_box()).reshape(2, 3).mean(0) for m, _ in PARTS[k]['geo']], 0) for k in PARTS if k.startswith('coil_')}


def tail(way_, r, i, n, p, d, w):
    """The wire of a plug: a bundle up to its last stretch, there one thin wire for every pin. way_ ends at the back of the plug"""
    k = f"{i}_{min(_mid, key=lambda c: np.linalg.norm(_mid[c][:2] - p[:2]))[5:]}" if i in ('coil', 'injector') else i if len(socket(i)) == 1 else f'{i}_{n + 1}'
    pins = WPINS.get(k)
    if not pins:
        return line(way_, r, 6, .0008)
    q = catmull([V(*x) for x in way_], 10)[::-1]                                             # from the plug on
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    cut = min(.032, .42 * s_[-1])
    at = lambda x: np.array([np.interp(x, s_, q[:, j]) for j in range(3)])
    F, m = aim(d, (0, 0, 1)), len(pins)
    step = min(.0043, w / (m + .4))
    for j, col in enumerate(pins):
        o, a = (j - (m - 1) / 2) * step, 2 * np.pi * j / m
        P = []
        for x in np.linspace(0, cut + .003, 9):
            u = np.clip(x / cut, 0, 1)
            u = u * u * (3 - 2 * u)
            P.append(at(x) + F[:, 1] * (o * (1 - u) + math.cos(a) * r * .45 * u) + F[:, 0] * (math.sin(np.pi * u) * .0012 * (1 if j % 2 else -1) + math.sin(a) * r * .45 * u))
        P = np.array(P)
        cw[WMAT[col[0]]].append(pipe(P, .00115, 7, 3))
        if len(col) > 1:                                                                  # the stripe
            cw[WMAT[col[1]]].append(pipe(P + F[:, 0] * .00082, .00052, 5, 3))
    e = at(cut)
    tape_.append(pipe([at(cut - .003), e, at(cut + .006)], r + .0009, 8, 2))
    return line([e, *[at(x) for x in np.linspace(cut, s_[-1], max(4, int((s_[-1] - cut) / .012)))[1:]]], r, 6, .0008)


plugs, trunk = [], np.vstack([catmull(np.array(t, float), 12) for t in (rear, timing_end, hr[5][0])])
for i in ('coil', 'injector', *leads):                                 # a plug on every socket of the engine
    w, t, L = size.get(i, (.0160, .0130, .0170))
    for n, (p, d) in enumerate(socket(i)):
        if i == 'coil' and n > 2:
            t, L = .0116, .0148
        if (i, n) == ('cam_sensor', 1):
            L = .0100                                                  # the hose to the thermostat ends right under it
        if i == 'flap_valve':
            run.append(tail([leads[i][n][0], (leads[i][n][0] + p + d * .012 + V(0, 0, .022)) / 2, p + d * .012 + V(0, 0, .014), p + d * .0085 + V(0, 0, .0065)], .0030, i, n, p, d, w))
        elif i in leads:
            run.append(tail([*leads[i][n], p + d * .0055 + V(0, -.0110, 0), p + d * .0055 + V(0, -.0070, 0)] if (i, n) == ('cam_sensor', 1) else [*leads[i][n], p + d * (L + (.009 if (i, n) not in (('cam_sensor', 1), ('starter', 0)) else .0035)), p + d * L], .0032 if i not in ('temp_sensor', 'alternator') else .0040, i, n, p, d, w))
        else:                                                          # its wire comes off the nearest trunk
            a = trunk[np.linalg.norm(trunk - (p + d * .040), axis=1).argmin()]
            e = .010 if n < 3 else .0062                                   # flatter on the front bank, where the engine cover lies close above
            way_ = [a, (a + p + d * (L + .014)) / 2 + V(0, 0, .004 if n < 3 else 0)] if (i, n) != ('coil', 3) else ride([(-.198, .245, .865), (-.208, .284, .846), (-.223, .308, .853), (-.246, .329, .867)], 1)      # that one goes out under the edge of the engine cover
            run.append(tail([*way_, p + d * (L + e), p + d * L], .0030, i, n, p, d, w))
        plugs.append((p, d, w, t, L))
fv = next(i for i, q in enumerate(plugs) if np.allclose(q[0], socket('flap_valve')[0][0]))
plugs[fv] = (plugs[fv][0] + V(0, 0, .0030), plugs[fv][1], .014, .009, .0115)                          # a flat one: a vacuum hose passes right in front of it
q0, qd = eport('alt_terminal_nut')                                      # charging cable on the alternator
run.append(line([leads['alternator'][0][-1], q0 + V(-.0185, -.0270, .0300), q0 + V(-.0110, -.0255, .0110), q0 + qd * .0032 + V(0, -.018, 0)], .0036, 7, .0008))      # down in front of the dipstick tube
charge = clear(lug(q0 - qd * .0010 + V(0, -.018, 0), V(0, 1, 0), qd, .0036, .0032, .0042), 'alternator')
plugs += [((-.5600, .665, .7000), (0, -.6, .5), .024, .016, .020), (tuple(Fw((-.5320, -.4260, .688))), (-.36, -.93, -.1), .020, .014, .016), ((-.2480, -.2700, .7040), (.1, .9, .3), .022, .016, .020), ((.3190, .1980, .8000), (-.8, .8, 0), .030, .022, .018), ((.3190, .1700, .8000), (-.8, .3, 0), .024, .022, .018)]
pg = [conn(p, d, (0, 0, 1), w, t, L, wire=.001)[0] for p, d, w, t, L in plugs]
hseat = [V(*p) + V(*d) / np.linalg.norm(d) * L * .62 + V(0, 0, t / 2) for p, d, w, t, L in plugs]
s1, s2 = strap((.2441, .1298, .7678), unit((-.0375, -.0567, -.0137)), .0078, (1, -.66, 0), .013), strap((-.728, .235, .722), (0, 1, 0), .0070, (1, 0, 0), .013)
bx = rot('z', 30)
Q('harness_engine', 'Engine wiring harness', [(U(run), 'loom'), (U(lm), 'loom'), (U(tape_), 'black'), (U(rbox((-.350, -.034, .645), (.026, .030, .016), .003, 6), rbox((-.352, -.024, .628), (.022, .010, .020), .0025, 6), rbox((-.352, -.044, .628), (.022, .010, .020), .0025, 6), box((-.3645, -.034, .648), (.0030, .012, .014)), rbox((-.350, -.034, .6535), (.0290, .0330, .0045), .0015, 6)).translate([0, SLIP, 0]), 'orange'),
  (U(pg, rbox((-.206, .487, .742), (.050, .032, .022), .004, 6, R=bx), rbox((-.206, .487, .7535), (.046, .028, .0040), .0015, 6, R=bx), [box(V(-.206, .487, .742) + bx @ V(x, -.0165, 0), (.008, .0024, .014), bx) for x in (-.014, .014)]), 'plastic'), (U(s1[0], s2[0], charge), 'steel'), *[(U(v), m) for m, v in cw.items() if v]], (-.10, 0, 1.30), src='est',
  fn='Connects the engine computer to every sensor, coil and injector.', note='The orange plug under the engine cover and the thin sleeve beside it are traced from the photo, the sleeve as far as the radiator. The plugs sit on the sockets of the engine from the bench; the way of the wires between them is estimated. The single wires at the plugs have the colors and the pin order of the wiring sheets; which side pin 1 is on is not checked.', seats={0: hseat + [V(-.206, .487, .7555), V(-.350, -.034 + SLIP, .6558)], 1: [s1[1], s2[1]]})
fl, fm, ft, fp, fs_ = [], [], [], [], []
body_runs = []                                                         # the same ways as bare lines, for wires.py
for s in (-1, 1):
    q = [(.405, s * .700, .660), (.425, s * .745, .600), (.455, s * .785, .540), (.500, s * .792, .490), (.575, s * .7915, .456), (.67, s * .791, .446), (1.5, s * .791, .445), (2.2, s * .788, .445), (2.26, s * .780, .495), (2.34, s * .745, .545), (2.46, s * .745, .552), (2.645, s * .745, .722), (2.79, s * .745, .784), (3.2, s * .745, .790), (3.35, s * .745, .815), (3.50, s * .742, .870), (3.60, s * .735, .930), (3.650, s * .728, .945)]
    fl.append(line(q, .009, 7, .001))
    body_runs.append(q)
    fm += [loom(q, .009, .010, .045, 4), loom(q, .009, .945, .980, 4)]
    ft += bands(q, .009, [.07, .16, .25, .34, .43, .52, .62, .71, .80, .89], 4, .018, 7)
    x = catmull(q, 4)
    for t in (.10, .20, .30, .56, .74, .90):                           # short branches to the doors, seats and lamps
        c = x[int(t * (len(x) - 1))]
        e = c + V(.026, -s * .020, .014)
        fl.append(pipe([c, e + V(-.004, 0, 0)], .0042, 6, smooth=False))
        fp += [rbox(e + V(-.008, 0, 0), (.020, .022, .015), .0016, 4), box(e + V(-.004, 0, 0), (.007, .025, .018))]
        fs_.append(e + V(-.0125, 0, .0075))
q = [(.405, -.700, .660), (.415, -.680, .800), (.435, -.300, .840), (.435, .300, .840), (.415, .680, .800), (.405, .700, .660)]
fl.append(line(q, .012, 7, .001))
body_runs.append(q)
fm += [loom(q, .012, .30, .36), loom(q, .012, .64, .70)]
ft += bands(q, .012, (.18, .41, .50, .59, .82), 6, .016) + [cyl((.402, y, .642), (.408, y, .678), .0132, n=9) for y in (-.700, .700)]
x = catmull(q, 8)
for y in (-.52, -.10, .14, .50):
    fl.append(pipe([x[np.abs(x[:, 1] - y).argmin()], (.458, y, .8480)], .0050, 6, smooth=False))
    fp += [rbox((.4640, y, .850), (.022, .034, .018), .0016, 4), box((.4680, y, .850), (.007, .037, .021))]
    fs_.append(V(.4600, y, .8590))
Q('harness_body', 'Body wiring harness', [(U(fl), 'loom'), (U(fm), 'loom'), (U(ft), 'black'), (U(fp), 'white')], (0, 0, .82), src='est', fn='Runs along both sills to the lights, doors and rear accessories.', note='Routing is estimated.', seats={0: fs_})
def horn(y, k):
    """Disc horn: spun shell, crimped rim, resonator plate in front, coil cup behind, spring-steel hanger."""
    c = V(-.782, y, .500)
    f = lambda h: c - [h, 0, 0]
    sh = turn([(0, -.0140), (.0170, -.0140), (.0190, -.0125), (.0195, -.0030), (.0270, .0008), (.0395, .0040), (.0445 * k, .0060), (.0445 * k, .0100), (.0385, .0105), (.0370, .0085), (.0120, .0090), (.0120, .0130), (0, .0130)], c, (-1, 0, 0), 36)
    pl = turn([(0, .0145), (.0110, .0145), (.0140, .0165), (.0230, .0150), (.0365 * k, .0190), (.0390 * k, .0185), (.0390 * k, .0170), (.0230, .0132), (.0110, .0130), (0, .0130)], c, (-1, 0, 0), 36)
    st = U([box(V(x, y, .5330), (.0016, .0160, .0700)) for x in (-.7752, -.7728)], box((-.7740, y, .5620), (.0040, .0180, .0180))) - cyl((-.80, y, .5610), (-.76, y, .5610), .0034, n=16)
    u = V(0, .707, .707)
    q = conn(c + u * .0500 - [-.0040, 0, 0], (-1, 0, 0), u, .017, .013, .017, wire=.008)
    return U(sh, nut(f(.0143), (-1, 0, 0), .010, .0055, .0035)), pl, U(st, box(c + u * .0430 - [.0060, 0, 0], (.0024, .0180, .0130), rot('x', 45))), q, (-.7760, y, .5610), c + u * .0500 - [.0130, 0, 0]


hn = [horn(-.11, 1.), horn(.11, .95)]
hbar = U([ribbon([(-.7709, s * .1190, .5610), (-.7709, s * .0320, .5610), (-.7760, s * .0220, .5610), (-.7760, 0, .5610)], (0, 0, 1), .0200, .0024) for s in (-1, 1)])      # shared bracket on the radiator support’s centre post
Q('horns', 'Horns', [(hbar, 'steel'), (U([h[0] for h in hn]), 'dark_steel'), (U([h[1] for h in hn]), 'black'), (U([h[2] for h in hn]), 'steel'), (U([h[3][0] for h in hn]), 'plastic'), (U([h[3][1] for h in hn]), 'loom')], (-.98, 0, .30), src='est', fn='A high and a low note, sounded together.', note='Position is estimated.', seats={0: [h[4] for h in hn], 1: [h[5] for h in hn]})

# ---- cowl, seal, wipers -----------------------------------------------------------------------------------------
_z = np.arange(.70, 1.40, .001)


def top_z(x, y):
    """Height of the body skin above a point."""
    v = value(np.column_stack([np.full_like(_z, x), np.full_like(_z, y), _z]))
    return float(_z[np.nonzero(v < 0)[0].max()])


SX = lambda y: .023 - .042 * (y / .70) ** 2              # line of the weatherstrip
sl = [V(SX(y), y, top_z(SX(y), y) - .0450) for y in np.linspace(-.690, .690, 29)]
foot = thin(catmull([p + V(.0100, 0, -.0095) for p in sl], 3))
put('hood_seal', 'Hood weatherstrip', 'Body', [(U(line(sl, .0085, 12), ribbon(foot, (1, 0, 0), .0200, .0036), ribbon(foot + V(.0085, 0, .0040), (1, 0, 0), .0030, .0080), [cyl(p + V(.0090, 0, -.0165), p + V(.0090, 0, -.0095), .0022, .0040, 7) for p in sl[2::4]]), 'rubber')], ex=(-.40, 0, 1.36), src='pho', fn='Seals the hood against the cowl so engine heat and fumes stay out of the cabin air intake.', note=PHO)
gp = [(.655, .875), (.246, .908), (.0, .934), (-.150, .985), (-.150, .990), (.0, .996), (.30, .990), (.655, .955)]
pads = [V(-.0238, y, z) for y, z in ((.600, .917), (.250, .950), (-.075, .977))]
sheet_ = U(ext(gp, -.022, -.018, 'yz', .004), ext(off(outline(gp), -.0100) - off(outline(gp), -.0145), -.0235, -.021, 'yz'), box((-.012, .10, .993), (.030, .50, .004)), [box((-.0235, y, (np.interp(y, [.0, .246, .655], [.934, .908, .875]) + .990) / 2 - .004), (.0040, .0040, .030)) for y in (.10, .175, .34, .43)], [cyl(p, p + V(.0040, 0, 0), .0105, n=20) for p in pads], ribbon([(-.0200, .6150, .8950), (-.0200, .6150, .8650), (-.0250, .6150, .8591), (-.0400, .6150, .8591)], (0, 1, 0), .0300, .0024))      # its foot stands on the strut tower
lips_ = [(V(0, p[1], .9925), p + V(-.0062, 0, -.0068)) for p in sl[11:22:2]]
sheet_ += U([M.hull_points(np.array([q + V(e, 0, 0) for ab_ in lips_[i:i + 2] for q in ab_ for e in (0, .0020)])) for i in range(len(lips_) - 1)])      # upturned edge that carries the weatherstrip
put('cowl_shield', 'Panel under the cowl', 'Body', [(sheet_ - U([cyl(p - V(.01, 0, 0), p + V(.01, 0, 0), .0032, n=12) for p in pads]), 'panel')], ex=(-.30, .06, 1.18), src='pho', fn='Closes the gap between the engine bay and the cowl on the passenger side.', note=PHO + ' Its foot on the strut tower is estimated.', seats={0: pads})


def nozzle(y):
    """Tall tapered cap that stands on the cowl and sprays from its upper end at the glass; snap-in stem and hose elbow below (Toyota's drawing of 85381-08010, and the photo)."""
    c = V(.1520, y, top_z(.1520, y) - .0005)
    lean = lambda h: .10 * h
    cap = M.batch_hull([rbox(c + V(0, 0, .0020), (.0190, .0150, .0040), .0018, 6), rbox(c + V(lean(.026), 0, .0260), (.0150, .0120, .0040), .0018, 6)]) + M.batch_hull([rbox(c + V(lean(.026), 0, .0260), (.0150, .0120, .0040), .0018, 6), rbox(c + V(lean(.036) - .0015, 0, .0355), (.0090, .0095, .0040), .0018, 6)])
    return U(cap - cyl(c + V(.0085, 0, .0300), c + V(.0140, 0, .0325), .0016, n=12), rbox(c + V(0, 0, -.0005), (.0230, .0180, .0022), .0009, 4), cyl(c - [0, 0, .0120], c, .0050, n=12), pipe([c - V(0, 0, .0100), c - V(0, 0, .0150), c - V(-.0060, 0, .0180), c - V(-.0170, 0, .0180)], .0030, 8, 3))


put('washer_nozzles', 'Washer nozzles', 'Body', [(U(nozzle(.322), nozzle(-.372)), 'black')], ex=(-.44, 0, 1.86), src='pho', fn='Spray washer fluid onto the glass.', note=PHO)
GX, GY = .232, .035                                                    # output shaft of the wiper gearbox
gear_ = cast(join(scyl((GX, GY, .9975), (GX, GY, 1.0220), .0310, e=.004), sbox((GX, GY + .034, 1.0140), (.044, .036, .026), .006), scyl((GX + .006, GY + .020, 1.0165), (GX + .006, GY + .050, 1.0165), .0225, e=.003), scyl((GX, GY, 1.018), (GX, GY, 1.0300), .0125), *[srod((GX - .010, GY, 1.0005), (GX + .029 * math.cos(a) - .006, GY + .029 * math.sin(a), 1.0005), .0035) for a in (2.4, 3.4, 4.4)], k=.006), .002, .0010)
mcan = turn([(0, 0), (.0215, 0), (.0215, .0030), (.0250, .0040), (.0250, .0560), (.0235, .0600), (.0110, .0615), (.0100, .0665), (0, .0665)], (GX + .006, GY + .0465, 1.0165), (0, 1, 0), 36)
mcan -= U([rbox((GX + .006 + s * .0250, GY + .078, 1.0165), (.0035, .040, .012), .001, 6) for s in (-1, 1)])
WPX = lambda y: .158 + .033 * y * y                                    # the wiper arms stand just behind the hood's edge
PA, PB = V(WPX(.600), -.600, 1.0490), V(WPX(.115), -.115, 1.0135)                # spindles under the two wiper arms


def spindle(p, d, up=.0160):
    """Die-cast pivot housing with its splined shaft."""
    s = join(scyl(p - [0, 0, .013], p + [0, 0, .010], .0115), scyl(p - [0, 0, .004], p + [0, 0, .0015], .0165), scyl(p + V(*d) * .012 - [0, 0, .004], p + V(*d) * .040 - [0, 0, .004], .0100), k=.006)
    return cast(s, .0018, .0009), U(cyl(p - [0, 0, .0205], p + [0, 0, up], .0052, n=16), knurl(cyl(p + [0, 0, up - .0060], p + [0, 0, up], .0056, n=20), p + [0, 0, up - .006], (0, 0, 1), .0056, .0061, 14, .0006))


ab_ = (PB - PA) / np.linalg.norm(PB - PA)
bm = V(GX - .024, GY - .052, 1.0075)
sa, sb = spindle(PA, ab_, .0225), spindle(PB, -ab_)
link = lambda a, b, w=.013: U(M.batch_hull([cyl(p - [0, 0, .0013], p + [0, 0, .0013], w / 2, n=18) for p in (a, b)]))
# The crank goes round and round, the levers only swing: at rest crank and rod stand in one line, and half a turn later they do again, WSW further on
WSW, WLV = math.radians(95), .0490                                     # swing of the arms (estimated) and length of the levers
wg_ = math.atan2(GY - PB[1], GX - PB[0]) + math.pi / 2 + WSW / 2
wdr = V(math.cos(wg_), math.sin(wg_), 0) * WLV
wd1, wd2 = (math.sqrt((wG := math.dist((GX, GY), PB[:2])) ** 2 + WLV ** 2 + s * 2 * wG * WLV * math.sin(WSW / 2)) for s in (1, -1))
WCR = (wd1 - wd2) / 2                                                  # length of the crank
ja, jb = PA + wdr - [0, 0, .0190], PB + wdr - [0, 0, .0190]            # ball joints on the levers, and on the crank
jc = V(GX, GY, 0) + unit(V(jb[0] - GX, jb[1] - GY, 0)) * WCR + [0, 0, 1.0335]
joint = lambda p, k=1: turn([(0, -.0035), (.0085, -.0035), (.0095, .0010), (.0085, .0050), (.0050, .0075), (0, .0080)], p, (0, 0, k), 18)
rods = [U(pipe([V(*p) + [0, 0, z], V(*q) + [0, 0, z]], .0048, 10, smooth=False), *[M.batch_hull([rbox(p, (.013, .013, .0040), .0015, 6), cyl(p + (q - p) / np.linalg.norm(q - p) * .020 - [0, 0, .002], p + (q - p) / np.linalg.norm(q - p) * .020 + [0, 0, .002], .005, n=10)]) for p, q in ((V(*p) + [0, 0, z], q), (V(*q) + [0, 0, z], p))]) for p, q, z in ((jc, jb, .003), (jb, ja, -.004))]
wtab = lambda p, u, h=.0024: (lambda q: M.batch_hull([cyl(q - [0, 0, h], q, .0100, n=20), box(V(*p) - [0, 0, h / 2], (.014, .014, h))]) - cyl(q - [0, 0, .01], q + [0, 0, .01], .0034, n=12))(V(*p) + V(*u))
wt = [(PA + V(-.006, 0, .0015), (-.026, .010, 0)), (PA + V(0, -.004, .0015), (.018, -.026, 0)), (PB + V(-.004, .004, .0015), (-.012, .028, 0)), (bm + V(0, 0, .0095), (-.030, .006, 0))]
wseat = [V(*p) + V(*u) for p, u in wt]
wp = conn((GX + .004, GY - .004 + .038, 1.0265), (0, 0, 1), (-1, 0, 0), .020, .013, .0135, pins=4, wire=.006)
Q('wiper_motor', 'Wiper motor and linkage', [(mcan, 'dark_steel'), (link(PA + V(0, 0, -.0170), ja + [0, 0, .002], .015), 'dark_steel'), (link(PB + V(0, 0, -.0170), jb + [0, 0, .002], .015), 'dark_steel'), (link(V(GX, GY, 1.0315), jc - [0, 0, .002], .017), 'dark_steel'), (U(gear_, sa[0], sb[0], [wtab(p, u) for p, u in wt[:3]]), 'alu_rough'), (sa[1], 'steel'), (sb[1], 'steel'), (rods[0], 'steel'), (rods[1], 'steel'), (nut((GX, GY, 1.0328), (0, 0, 1), .012, .007, .003), 'steel'),
  (U(pipe([PA + ab_ * .030 - [0, 0, .004], PB - ab_ * .030 - [0, 0, .004]], .0080, 14, smooth=False), pipe([PB - ab_ * .034 - [0, 0, .004], PB - ab_ * .034 + V(.030, .060, -.004), bm, bm + V(.016, .034, -.002)], .0075, 12, 5), wtab(*wt[3]), box(bm + V(-.002, .002, .0060), (.020, .018, .0060))), 'dark_steel'),
  (joint(jc + [0, 0, .001]), 'black'), (U(joint(jb + [0, 0, .001]), joint(jb + [0, 0, -.002], -1)), 'black'), (joint(ja + [0, 0, -.002], -1), 'black'), (wp[0], 'black'), (wp[1], 'loom')], (-.10, 0, 1.40), src='est', fn='Turns motor rotation into a sweep for both arms.', note='Hidden under the cowl. Position is estimated.', seats={0: wseat, 1: [(GX + .004, GY + .034, 1.0400)]})


WUP = .0180                                                            # the whole linkage stands this much higher than it was first drawn, under the measured cowl
PARTS['wiper_motor']['geo'] = [(m.translate([0, 0, WUP]), k) for m, k in PARTS['wiper_motor']['geo']]
PARTS['wiper_motor']['seats'] = {k: [tuple(V(*q) + V(0, 0, WUP)) for q in v] for k, v in PARTS['wiper_motor']['seats'].items()}


_gx = np.arange(-.05, 1.30, .0015)


def glass_pt(y, z):
    """Point on the windshield at height z."""
    v = value(np.column_stack([_gx, np.full_like(_gx, y), np.full_like(_gx, z)]))
    return V(float(_gx[np.argmax(v < 0)]), y, z)


GN = V(-.485, 0, .874)                                                 # straight out from the glass


def wiper(y0, y1):
    """Arm with its pivot head and spring channel, and a blade: rubber, backing strip, bridge and claws."""
    a = V(WPX(y0), y0, 0)
    a[2] = top_z(a[0], y0) + .004
    bl = np.array([glass_pt(y1 - .29 + .58 * t, 1.148 + .012 * t) + V(-.010, 0, .012) for t in np.linspace(0, 1, 9)])
    top, mid = a + [0, 0, .014], bl[4] + GN * .0125
    d = (mid - top) / np.linalg.norm(mid - top)
    side = np.cross(d, GN)
    arm = ribbon([top + d * .0110 - [0, 0, .005], top + d * .045 + GN * .0030, top + d * .155 + GN * .0060, top + d * .175 + GN * .0050], side, [.0240, .0200, .0150, .0100], [.0100, .0120, .0100, .0060])
    rod = ribbon([top + d * .165 + GN * .0050, mid - d * .030 + GN * .0040, mid + d * .004], side, .0080, .0036)
    f = thin(bl, .0008)
    bridge = ribbon([bl[1] + GN * .0045, bl[2] + GN * .0085, mid, bl[6] + GN * .0085, bl[7] + GN * .0045], side, [.0060, .0090, .0110, .0090, .0060], .0036)
    claw = [box(bl[i], (.0100, .0100, .0090), np.column_stack([np.cross((0, 1, 0), GN), (0, 1, 0), GN])) for i in (1, 7)] + [box(bl[i] + (bl[j] - bl[i]) * .4, (.0100, .0100, .0060), np.column_stack([np.cross((0, 1, 0), GN), (0, 1, 0), GN])) for i, j in ((0, 1), (8, 7), (2, 3), (6, 5))]
    return U(cyl(a - [0, 0, .010], top, .0160, .0140, 24), arm, rod, ribbon(f + GN * .0010, side, .0076, .0030), ribbon(f - GN * .0018, GN, .0080, .0026), bridge, claw, box(mid + GN * .0005, (.0150, .0160, .0070), np.column_stack([np.cross((0, 1, 0), GN), (0, 1, 0), GN]))), top


wl, wr = wiper(-.600, -.250), wiper(-.115, .250)
Q('wipers', 'Windshield wipers', [(wl[0], 'black'), (wr[0], 'black')], (-.52, 0, 2.02), fn='Sweep the windshield. The rubber edges are a wear item.', note='Pivots at the center and the driver side, as in the photo.', seats={0: [wl[1], wr[1]]})

for k in 'radiator radiator_mounts condenser fan_shroud fan_shroud_2 fan_l fan_r'.split():
    lower(PARTS[k], True)
for k in 'hose_upper hose_lower hose_clamps cooler_lines ac_lines harness_engine'.split():
    lower(PARTS[k], fine=.05)
duck = lambda v: v - np.column_stack([0 * v[:, 0], 0 * v[:, 0], .052 * _ease(np.abs(v[:, 1]), .350, .410) * _ease(-v[:, 0], .590, .630)])      # the harness dips under the headlights
_ease = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
PARTS['harness_engine']['geo'] = [(m.refine_to_length(.05).warp_batch(duck).simplify(.0002), k) for m, k in PARTS['harness_engine']['geo']]

# the way the wrench goes on where the bolts do not stand upright (service.py: *)
for i, w in dict(ac_lines={1: sd_, 2: dd_}, ps_hoses={1: HD}, throttle_cables={0: AD_, 1: ZD_}).items():
    PARTS[i]['ways'] = {g: tuple(map(float, d)) for g, d in w.items()}

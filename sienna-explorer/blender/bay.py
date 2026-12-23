"""Everything bolted around the engine: cooling, brakes, air intake, fluids, electrical, cowl and wipers.

Positions come from the owner's engine bay photo. Its camera was solved from the published radiator and battery sizes and the body
model, then each part was traced to a point in van coordinates. The engine compartment drawing in Toyota's 2003 owner's manual
(OM45410U) names the parts it labels. Anything neither source identifies says so in its note. How a part is built up (shells, flanges,
clamps, grommets) follows the drawings Toyota publishes for the same V6 in the Camry; none of their sizes are used here.
"""
from registry import *
from cast import *
from hardware import bellows, bolt, knurl, nut, screw, turn
from engine import AC_, CYL_Y, PS, PHO, SHIFT, bank_of, bk
from skin import value

C_, B_, F_, L_, S_ = 'Cooling', 'Brakes', 'Fuel & exhaust', 'Electrical', 'Suspension & steering'
OWNER = 'Traced from the engine bay photo. Name confirmed by the owner’s manual drawing.'
put = lambda pid, name, sys_, geo, tol=.0005, **k: P(pid, name, sys_, [(s.simplify(tol), m) for s, m in geo], **k)      # drops triangles that move the surface less than tol
K = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=C_, **k: put(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
Q = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=L_, **k: put(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
aim = lambda d, up: (lambda z, u: np.column_stack([u, np.cross(z, u), z]))(V(*d) / np.linalg.norm(d), (lambda a, z: (a - z * (a @ z)) / np.linalg.norm(a - z * (a @ z)))(V(*up), V(*d) / np.linalg.norm(d)))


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
RX, RW, RH, RT_ = -.625, .7176, .4493, .0254            # published core of a replacement radiator for this van
R1 = .795                                                # height of the crimped seam under the top tank
RC = R1 - RH / 2
IN, OUT = V(RX + .034, .262, .820), V(RX + .034, -.270, .323)
flat_ = lambda c, s, at: U([box(V(*c) + V(*q), s) for q in at])
comb = lambda x, z: flat_((x, 0, z), (.0030, .0095, .0125), [(0, y, 0) for y in np.linspace(-.345, .345, 33)])
port = lambda p, L=.055, r=.0165: turn([(r - .0025, -.012), (r + .0050, -.012), (r + .0012, .0060), (r, .0120), (r, L - .014), (r + .0024, L - .010), (r + .0010, L - .004), (r - .0010, L), (r - .0025, L)], p, (1, 0, 0), 28)
ta = join(sbox((RX + .005, .002, R1 + .0255), (.062, .574, .049), .019), sbox((RX, 0, R1 + .0165), (.054, .712, .033), .009), sbox((RX, 0, R1 + .0035), (.0555, .717, .007), .002), scyl(IN - [.030, 0, 0], IN + [.002, 0, 0], .0245, .0205), k=.010)
tb = join(sbox((RX + .004, .002, R1 - RH - .0235), (.060, .574, .043), .016), sbox((RX, 0, R1 - RH - .0165), (.054, .712, .033), .009), sbox((RX, 0, R1 - RH - .0035), (.0555, .717, .007), .002), scyl(OUT - [.030, 0, 0], OUT + [.002, 0, 0], .0230, .0205), scyl((RX - .010, .315, R1 - RH - .018), (RX + .034, .315, R1 - RH - .018), .0100),
          *[scyl((RX + .010, y, R1 - RH - .024), (RX + .038, y, R1 - RH - .024), .0110) for y in (-.045, .105)], k=.009)
tanks = U(cast(ta, .003, .0010) - cyl(IN - [.02, 0, 0], IN + [.01, 0, 0], .0138, n=24), cast(tb, .003, .0010) - cyl(OUT - [.02, 0, 0], OUT + [.01, 0, 0], .0138, n=24), port(IN), port(OUT), [rbox((RX - .0265 + .0005, y, R1 + .017), (.0040, .0030, .024), .0010, 4) for y in np.linspace(-.24, .24, 7)],
          [cyl((-.622, y, R1 + .020), (-.622, y, R1 + .0505), .0055, n=14) for y in (.324, -.306)], [cyl((RX, s * .300, R1 - RH - .030), (RX, s * .300, R1 - RH - .050), .0085, .0065, 14) for s in (-1, 1)])
drain = U(turn([(0, 0), (.0085, 0), (.0085, .004), (.0055, .006), (.0055, .012), (0, .012)], (RX + .033, .315, R1 - RH - .018), (1, 0, 0), 18), box((RX + .051, .315, R1 - RH - .018), (.013, .0230, .0035)))
K('radiator', 'Radiator', [(flat_((RX, 0, RC), (RT_ - .0008, .0024, RH), [(0, y, 0) for y in np.linspace(-RW / 2 + .008, RW / 2 - .008, 70)]), 'alu'), (flat_((RX, 0, RC), (.0220, RW - .008, .0014), [(0, 0, z) for z in np.linspace(-RH / 2 + .006, RH / 2 - .006, 62)]), 'alu'), (box((RX, 0, RC), (.007, RW - .010, RH)), 'dark_steel'), (tanks, 'plastic'), (drain, 'black'),
  (U([rbox((RX, 0, z), (.0585, .7220, .0070), .0018, 6) for z in (R1, R1 - RH)], [box((RX, s * (RW / 2 + .0004), RC), (.0300, .0024, RH)) for s in (-1, 1)], [box((RX + q * .0142, s * (RW / 2 - .0040), RC), (.0018, .0100, RH - .004)) for s in (-1, 1) for q in (-1, 1)]), 'alu'), (U([comb(RX + q * .0290, z) for q in (-1, 1) for z in (R1 + .001, R1 - RH - .001)]), 'alu'),
  (U([turn([(.0030, 0), (.0100, 0), (.0100, .004), (.0050, .006), (.0050, .022), (.0062, .024), (.0050, .028), (.0030, .028)], (RX + .036, y, R1 - RH - .024), (1, 0, 0), 14) for y in (-.045, .105)]), 'steel')], (-.62, 0, 0), src='pub', fn='Sheds engine heat to the passing air.',
  note='Core is drawn at the published 718 × 449 × 25 mm of a replacement unit. The hose ports are placed from the photo. The two pipes on the bottom tank feed the transmission fluid cooler inside it.', tol=.0007)


def mt(y):
    """Rubber bush on the tank's peg, held by a pressed strap that steps down to the body."""
    c = V(-.622, y, R1 + .036)
    bush_ = turn([(.0058, -.0015), (.0195, -.0015), (.0200, .0040), (.0235, .0055), (.0235, .0100), (.0205, .0112), (.0170, .0098), (.0150, .0098), (.0135, .0128), (.0100, .0136), (.0058, .0128)], c, (0, 0, 1), 32)
    path = [(-.595, .0100), (-.650, .0100), (-.660, .0060), (-.6665, -.0030), (-.6700, -.0270), (-.6750, -.0355), (-.6810, -.0380), (-.7030, -.0380), (-.7080, -.0320)]
    strip = sheet([(x, c[2] + z + .0013) for x, z in path], .0026, y - .027, y + .027)
    plan = U(cyl((c[0], y, .5), (c[0], y, 1), .0255, n=36), ext([(-.632, y - .0235), (-.632, y + .0235), (-.668, y + .0145), (-.690, y + .0150), (-.700, y + .0075), (-.7085, y + .0060), (-.7085, y - .0060), (-.700, y - .0075), (-.690, y - .0150), (-.668, y - .0145)], .5, 1, 'xy', .002))
    st = (strip ^ plan) - cyl((c[0], y, .7), (c[0], y, 1), .0215, n=36) - cyl((-.690, y, .7), (-.690, y, .81), .0037, n=14)
    st += turn([(.0212, .0100), (.0212, .0148), (.0228, .0156), (.0245, .0142), (.0250, .0100)], c, (0, 0, 1), 36)
    st += U([rbox((-.6795, y + s * .0140, c[2] - .0330), (.0190, .0020, .0070), .0008, 4) for s in (-1, 1)])
    return bush_, st, (-.690, y, c[2] - .0354)


m1, m2 = mt(.324), mt(-.306)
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
FX_ = -.565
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


f1, f2 = fan(-.180, .150), fan(.180, .140)


def bay_(y, r, wy):
    """Shroud side of one fan: ring with a rolled lip, four swept arms on the radiator side, a cradle for the motor and its plug."""
    c = V(FX_, y, fz_)
    g = [turn([(r + .0040, -.026), (r + .0110, -.030), (r + .0135, -.030), (r + .0075, -.022), (r + .0066, .0120), (r + .0090, .0160), (r + .0080, .0180), (r + .0040, .0150)], c, (1, 0, 0), 56), turn([(.0350, -.0335), (.0420, -.0335), (.0420, -.0215), (.0350, -.0215)], c, (1, 0, 0), 32)]
    for i in range(4):
        a, b = math.radians(45 + 90 * i), math.radians(45 + 90 * i - 24)
        q = [c + V(-.0275, R * math.cos(t), R * math.sin(t)) for R, t in ((.0385, a), (r * .60, (a + b) / 2 + .06), (r + .0070, b))]
        g += [M.batch_hull([rbox(p, (.0100, .0055, .0055), .0015, 4) for p in (u, v)]) for u, v in zip(q, q[1:])]
    e = [c + V(-.0275, .0385 * math.cos(math.radians(45 + s)), .0385 * math.sin(math.radians(45 + s))) for s in (90, 210, 330)]
    p = c + V(.0010, wy * (r + .0140) * .72, (r + .0140) * .72)
    pl = conn(p, (1, 0, 0), (0, 0, 1), .021, .015, .0165, wire=.004)
    wire = pipe([c + V(-.0300, .0360 * wy * .7, .0360 * .7), c + V(-.0235, r * .55 * wy * .7, r * .55 * .72), c + V(-.0245, r * .96 * wy * .71, r * .96 * .71), p + V(-.0100, 0, 0)], .0024, 6, 4)
    return g, pl, wire, e


b1, b2 = bay_(-.180, .150, 1), bay_(.180, .140, -1)
holes_ = U(cyl((-.8, -.180, fz_), (-.5, -.180, fz_), .1555, n=56), cyl((-.8, .180, fz_), (-.5, .180, fz_), .1455, n=56))
pan = rbox((FX_ - .020, 0, fz_), (.022, .70, .385), .008) - rbox((FX_ - .0285, 0, fz_), (.0330, .694, .379), .006)
pan += box((FX_ - .0300, 0, fz_ + .190), (.0030, .694, .0060)) + box((FX_ - .0300, 0, fz_ - .190), (.0030, .694, .0060))
ribs_ = [box((FX_ - .0065, s * .340, fz_), (.0090, .0026, .360)) for s in (-1, 1)] + [box((FX_ - .0065, y, fz_ + s * .172), (.0090, .0026, .032)) for y in (-.300, -.245, -.115, -.060, .060, .115, .245, .300) for s in (-1, 1)] + [box((FX_ - .0065, .004, fz_ + z), (.0090, .034, .0026)) for z in (-.125, -.06, .06, .125)] + [box((FX_ - .0065, 0, fz_ + s * .165), (.0090, .660, .0026)) for s in (-1, 1)]


def tab(y, h=.050):
    """Tall clip that climbs over the tank: bolt eye at the top, two slim slots below."""
    z = fz_ + .185
    return U(rbox((FX_ - .014, y, z + h / 2 - .004), (.0050, .030, h + .008), .002, 6), [box((FX_ - .0100, y + s * .0130, z + h * .42), (.0060, .0022, h * .84)) for s in (-1, 1)]) - U([rbox((FX_ - .014, y + s * .0052, z + h * .34), (.02, .0050, h * .44), .002, 6) for s in (-1, 1)], cyl((-.6, y, z + h - .012), (-.5, y, z + h - .012), .0034, n=14))


foot = U(rbox((FX_ - .014, 0, fz_ - .192), (.0050, .034, .034), .002, 6), [cyl((FX_ - .0300, y, z), (FX_ - .0140, y, z), .0070, n=12) for y, z in ((-.262, fz_ + .245), (0, fz_ - .2000))]) - cyl((-.6, -.262, fz_ + .245), (-.5, -.262, fz_ + .245), .0034, n=12) - cyl((-.6, 0, fz_ - .2000), (-.5, 0, fz_ - .2000), .0034, n=14)
fseat = [(FX_ - .0115, y, fz_ + .185 + h - .012) for y, h in ((.045, .050), (-.035, .050), (-.262, .072))] + [(FX_ - .0115, 0, fz_ - .2000)]
K('fan_shroud', 'Fan shroud', [(U((pan + U(ribs_)) - holes_, b1[0], b2[0], tab(.045), tab(-.035), tab(-.262, .072), foot), 'plastic'), (U([b[1][0] for b in (b1, b2)]), 'black'), (U([b[2] for b in (b1, b2)], [b[1][1] for b in (b1, b2)]), 'loom'), (U([screw(p + V(.0055, 0, 0), (1, 0, 0), .0042) for b in (b1, b2) for p in b[3]]), 'steel')], (-.42, 0, .02), src='est',
  fn='Makes the fans pull through the whole radiator core.', note='Only its top tabs show in the photo.', seats={0: fseat, 1: [V(FX_ + .0175, 0, fz_) + V(0, y + w_ * (r + .0140) * .72, (r + .0140) * .72) for y, r, w_ in ((-.180, .150, 1), (.180, .140, -1))]}, tol=.0007)
put('fan_l', 'Radiator fan, left', C_, [(f1[0], 'black'), (f1[1], 'dark_steel')], ex=(-.27, -.06, .03), tag=dict(anim='fan', c=[FX_, -.180, float(fz_)]), fn='Electric fan for low speed and idle.', note='The owner’s manual drawing shows two. Size is estimated.', seats={0: [(FX_ + .0150, -.180, fz_)]}, tol=.0007)
put('fan_r', 'Radiator fan, right', C_, [(f2[0], 'black'), (f2[1], 'dark_steel')], ex=(-.27, .06, .03), tag=dict(anim='fan', c=[FX_, .180, float(fz_)]), fn='Second fan, mainly for the air conditioning.', note='The owner’s manual drawing shows two. Size is estimated.', seats={0: [(FX_ + .0150, .180, fz_)]}, tol=.0007)

# ---- coolant ----------------------------------------------------------------------------------------------------
NK = V(-.110, .300, .872)                                # filler neck
wseats = [(-.0855, .2770, .8155), (-.1370, .2770, .8155), (-.0855, .3130, .8155)]
wo = join(splate([(-.0800, .2700), (-.1425, .2700), (-.1440, .2840), (-.1220, .3130), (-.0800, .3205)], .8050, .8150, 'xy', .002), scyl((-.112, .293, .808), (-.111, .298, .840), .0205, .0190), stube([(-.111, .298, .838), NK], [.0185, .0170]), scyl(NK - [0, 0, .010], NK + [0, 0, .003], .0165, .0185),
          stube([(-.113, .300, .834), (-.132, .3080, .840), (-.150, .3112, .8437)], [.0185, .0178]), srod(NK + [.001, .010, -.012], NK + [.004, .021, -.0105], .0065), *[scyl((x, y, .806), (x, y, .8155), .0098, .0090) for x, y, _ in wseats], srod((-.1010, .2860, .814), (-.1050, .2920, .838), .0035), k=.007)
wo = cast(wo, .002, .0008) - cyl(NK - [.0004, 0, .048], NK + [0, 0, .04], .0138, n=28) - cyl(NK, NK + [0, 0, .04], .04, n=12) - cyl((-.120, .3040, .8380), (-.200, .3176, .8505), .0138, n=28) - U([cyl(V(*q) - V(0, 0, .02), V(*q) + V(0, 0, .0001), .0034, n=14) for q in wseats]) - U([cyl(V(*q), V(*q) + V(0, 0, .02), .0092, n=24) for q in wseats])
hd_ = V(-.165, .3125, .8455) - V(-.140, .3096, .8420)
nk_ = lambda a: V(-.140, .3096, .8420) + hd_ * a
wo += turn([(.0140, -.003), (.0168, -.003), (.0168, .0100), (.0186, .0130), (.0172, .0165), (.0165, .0240), (.0140, .0240)], nk_(.05), hd_, 28)
lip = turn([(.0138, -.004), (.0180, -.004), (.0180, .0010), (.0196, .0030), (.0196, .0060), (.0162, .0060), (.0150, .0046), (.0138, .0046)], NK, (0, 0, 1), 40)
lip -= U([box(NK + V(math.cos(a) * .0195, math.sin(a) * .0195, .0045), (.0060, .0100, .0040), rot('z', math.degrees(a))) for a in (math.radians(20), math.radians(200))])
K('water_outlet', 'Water outlet and filler neck', [(U(wo, lip, turn([(0, -.003), (.0045, -.003), (.0045, .0080), (.0057, .0100), (.0046, .0130), (0, .0130)], NK + [.004, .024, -.0104], (0, 1, .04), 14)), 'alu')], (.02, .20, 1.20),
  fn='Hot coolant leaves the engine here on its way to the radiator.', note='Position traced from the photo. On this engine the pressure cap sits here, not on the radiator. Flange with three fasteners and a filler neck beside the hose neck, as Toyota draws it.', seats={0: wseats})
CZ = rot('z', 20)
ears_ = U([M.batch_hull([place(rbox((s * .0170, 0, .0030), (.0040, .0230, .0052), .0012, 4), NK + [0, 0, .005], CZ), place(rbox((s * .0218, 0, .0026), (.0030, .0150, .0044), .0012, 4), NK + [0, 0, .005], CZ)]) for s in (-1, 1)])
cap_ = turn([(.0170, .0010), (.0205, .0010), (.0205, .0060), (.0190, .0085), (.0150, .0095), (0, .0095), (0, .0070), (.0140, .0070), (.0170, .0055)], NK + [0, 0, .005], (0, 0, 1), 40)
K('radiator_cap', 'Radiator cap', [(U(cap_, ears_), 'steel'), (U(turn([(0, .0092), (.0178, .0092), (.0184, .0100), (.0176, .0116), (0, .0120)], NK + [0, 0, .005], (0, 0, 1), 40), place(rbox((0, 0, .0130), (.0110, .0310, .0050), .0020, 6), NK + [0, 0, .005], CZ)), 'yellow'),
  (U(turn([(0, .0080), (.0040, .0080), (.0040, -.0130), (.0110, -.0135), (.0110, -.0150), (0, -.0150)], NK + [0, 0, .005], (0, 0, 1), 24), coil(NK + [0, 0, .0122], NK + [0, 0, -.0070], .0088, .0009, 3.7, 5, 12)), 'steel'),
  (U(turn([(.0100, .0012), (.0168, .0012), (.0172, .0060), (.0100, .0074)], NK + [0, 0, .005], (0, 0, 1), 32), turn([(0, -.0175), (.0070, -.0175), (.0122, -.0168), (.0122, -.0145), (0, -.0145)], NK + [0, 0, .005], (0, 0, 1), 28)), 'rubber')], (.02, .20, 1.38), fn='Holds the cooling system under pressure so the coolant boils later.', note='Traced from the photo. Never open it on a hot engine.', seats={0: [NK + [0, 0, .0205]]}, tol=.0003)
up = [IN + [.026, 0, 0], (-.538, .264, .820), (-.492, .278, .818), (-.442, .322, .824), (-.392, .336, .838), (-.300, .334, .847), (-.215, .322, .850), (-.150, .3115, .844)]
K('hose_upper', 'Upper radiator hose', [(tubing(up, [.0205, .0205, .0212, .0218, .0222, .0238, .0238, .0236, .0214, .0205, .0205], .0172, .030, 20, 5), 'rubber')], (-.30, .14, .85), fn='Hot coolant from engine to radiator.', note='Traced from the photo, with the thicker sleeve behind the S-bend. Port size from a published replacement radiator.', seats={0: [(-.5545, .2632, .8420), (-.158, .3125, .8665)]})
hcl = [((-.548, .2630, .820), (1, 0, 0), .0207), ((-.166, .3135, .8455), (-.9, .16, .03), .0207), ((-.342, -.0990, .6675), (-1, -.2, .05), .0207), (OUT + [.042, 0, 0], (1, 0, 0), .0207)]
K('hose_clamps', 'Hose clamps', [(U([clamp(*c, .0095, (0, s, 1)) for c, s in zip(hcl, (-.5, .3, .6, .5))]), 'steel')], (-.34, .04, 1.02), fn='Spring clamps that keep squeezing as the hoses heat, cool and age.', seats={0: [ctop(p, d, r) for p, d, r in hcl]})
lo = [OUT + [.026, 0, 0], (-.540, -.270, .325), (-.500, -.268, .385), (-.480, -.255, .495), (-.460, -.226, .585), (-.425, -.170, .645), (-.382, -.118, .669), (-.325, -.096, .667)]
K('hose_lower', 'Lower radiator hose', [(tubing(lo, [.0205, .0205, .0215, .0218, .0218, .0218, .0218, .0215, .0205, .0205], .0172, .030, 20, 5), 'rubber')], (-.42, -.20, .16), fn='Cooled coolant back to the engine.', note='The top half is traced from the photo. The run down to the radiator is hidden.', seats={0: [(-.553, -.270, .3445), (-.332, -.0975, .6875)]})
TC = V(-.262, -.0975, .672)                                            # joint between water inlet and housing
t3 = [TC + V(-.0100, .0315 * math.cos(a), .0315 * math.sin(a)) for a in (math.radians(100), math.radians(215), math.radians(335))]
wi = cast(join(scyl(TC, TC - [.0090, 0, 0], .0285), *[scyl(q + [.0100, 0, 0], q, .0088, .0082) for q in t3], slathe([(0, 0), (.0275, 0), (.0265, .010), (.0215, .020), (.0190, .030), (0, .030)], TC, (-1, 0, 0), .002), stube([TC - [.022, 0, 0], (-.300, -.0985, .669), (-.322, -.0990, .6675)], .0180), srod(TC + V(-.006, .010, .022), TC + V(-.032, .004, .014), .0030), k=.005), .002, .0008)
wi = wi - U([cyl(q - [.03, 0, 0], q - [.0001, 0, 0], .0092, n=22) for q in t3], [cyl(q - [.01, 0, 0], q + [.02, 0, 0], .0033, n=12) for q in t3], cyl(TC + [.01, 0, 0], TC - [.018, 0, 0], .0190, n=28), cyl(TC, (-.360, -.0990, .6660), .0138, n=26))
wi += turn([(.0140, -.0060), (.0172, -.0060), (.0172, .0080), (.0187, .0110), (.0170, .0145), (.0165, .0200), (.0140, .0200)], (-.3250, -.0990, .6675), (-1, -.03, -.03), 26)
wh = cast(join(scyl(TC + [.0020, 0, 0], TC + [.0300, 0, 0], .0300, .0290), *[scyl(q + [.0120, 0, 0], q + [.0300, 0, 0], .0085, .0070) for q in t3], sbox((-.2150, -.0945, .672), (.0360, .0500, .0540), .006), sbox((-.2010, -.0935, .672), (.0080, .0570, .0640), .002), k=.007), .0022, .0009)
wh -= U(cyl(TC - [.01, 0, 0], TC + [.024, 0, 0], .0235, n=32), cyl(TC + [.02, 0, 0], TC + [.10, 0, 0], .0165, n=28))
ths = U(turn([(.0100, 0), (.0225, 0), (.0225, .0016), (.0160, .0016), (.0150, .0060), (.0100, .0060)], TC + [.0020, 0, 0], (-1, 0, 0), 32), turn([(0, 0), (.0150, 0), (.0150, .0014), (0, .0014)], TC + [.0016, 0, 0], (1, 0, 0), 28), coil(TC + [.0036, 0, 0], TC + [.0298, 0, 0], .0125, .0011, 4, 5, 14), [rbox(TC + V(.0170, s * .0148, 0), (.0290, .0014, .0070), .0006, 4) for s in (-1, 1)], rbox(TC + [.0312, 0, 0], (.0016, .0310, .0070), .0006, 4))
K('thermostat', 'Water inlet and thermostat housing', [(wi, 'alu'), (wh, 'alu_rough'), (turn([(.0180, -.0010), (.0288, -.0010), (.0288, .0022), (.0180, .0022)], TC, (1, 0, 0), 36), 'rubber'), (ths, 'steel'), (turn([(0, 0), (.0062, 0), (.0062, .0200), (.0045, .0220), (.0030, .0300), (0, .0300)], TC + [.0040, 0, 0], (1, 0, 0), 18), 'copper')], (-.24, -.20, .62),
  fn='Stays shut until the engine warms, then lets coolant circulate through the radiator.', note='The photo shows the lower hose ending here. The housing shape is estimated; a three-eared inlet over a rubber ring and the thermostat follows Toyota’s 1MZ-FE drawing.', seats={0: [q for q in t3]})
h1, h2 = [(-.040, -.0308, .731), (-.030, -.072, .732), (.05, -.105, .735), (.18, -.10, .74), (.33, -.05, .72)], [(-.040, -.0308, .701), (-.030, -.080, .698), (.05, -.130, .690), (.18, -.135, .69), (.33, -.09, .68)]


def endclamps(pts, r, w=.008, up=(0, 0, 1), s=.014, sub=6, which=(0, 1)):
    """A spring clamp near each end of a hose, with the crown of each one as its service spot."""
    q = catmull(pts, sub)
    out = []
    for e in [((q[0], q[1]), (q[-1], q[-2]))[i] for i in which]:
        d = (e[1] - e[0]) / np.linalg.norm(e[1] - e[0])
        out.append((clamp(e[0] + d * s, d, r, w, up), ctop(e[0] + d * s, d, r, up)))
    return [o[0] for o in out], [o[1] for o in out]


k1, k2 = endclamps(h1, .0100, up=(0, .5, 1)), endclamps(h2, .0100, up=(0, -.5, 1))
K('heater_hoses', 'Heater hoses', [(U(tubing(h1, .010, .0076, n=12), tubing(h2, .010, .0076, n=12), rbox((.115, -.1165, .714), (.012, .030, .062), .003, 4)), 'rubber'), (U(k1[0], k2[0]), 'steel')], (.12, 0, .98), src='est', fn='Send hot coolant to the heater core behind the dash.', note='Routing is estimated.', seats={0: k1[1] + k2[1]})
hb = [(-.150, .405, .772), (-.208, .432, .800), (-.258, .428, .812), (-.345, .402, .811), (-.428, .361, .790), (-.471, .338, .752), (-.480, .326, .690)]
kb = endclamps(hb, .0082, .007)
K('bypass_hose', 'Slim hose beside the upper hose', [(U(tubing(hb, .0082, .0060, n=14), bands(hb, .0082, (.30, .62), 6, .010, 14, .0012)), 'rubber'), (U(kb[0]), 'steel')], (-.12, .30, .92), note='Traced from the photo. Where each end goes is hidden, so its job is not identified.', seats={0: kb[1]})
ho = [NK + [.004, .034, -.010], (-.112, .390, .884), (-.146, .462, .882), (-.196, .522, .872), (-.243, .566, .856), (-.272, .588, .838)]
ko = endclamps(ho, .0062, .006, s=.008)
K('overflow_hose', 'Overflow hose', [(tubing(ho, .0062, .0044, .014, 12), 'rubber'), (U(ko[0]), 'steel')], (-.10, .34, 1.12), fn='When hot coolant expands past the cap, it travels through this hose and is drawn back later.', seats={0: ko[1]})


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


bs_ = [(-.2850, .5360, .7980)]
bt = bottle([sloft(.685, (-.330, .556), (.050, .064), .816, (-.289, .579), (.050, .068), .012)], ((-.310, .5675, .75), (.55, -.83, 0)), [scyl((-.2850, .5815, .806), (-.2755, .5863, .830), .0150, .0130), scyl((-.2850, .5380, .7860), (-.2850, .5360, .8000), .0098), srod((-.285, .538, .792), (-.300, .556, .772), .0045)], bs_)
bt += turn([(0, 0), (.0136, 0), (.0136, .0040), (.0070, .0050), (.0046, .0060), (.0046, .0160), (0, .0160)], (-.2760, .5860, .8265), (.18, .12, 1), 18)
bt += U([ribbon([(-.3180, .5920, z), (-.3300, .6040, z), (-.3450, .6165, z)], (0, 0, 1), .0160, .0030) for z in (.725, .765)])      # webs to the reservoir beside it
K('overflow_bottle', 'Narrow bottle on the overflow hose', [(bt, 'tank')], (-.18, .46, .98), fn='Catches coolant pushed out through the radiator cap.', note='Clear in the photo, but the owner’s manual drawing does not label it. It may be one unit with the coolant reservoir.', seats={0: bs_})
cs_ = [(-.4140, .6290, .8040), (-.3220, .6740, .8040)]
co = bottle([cut(sloft(.670, (-.378, .650), (.092, .068), .802, (-.376, .651), (.092, .070), .014), sbox((-.4277, .6860, .7850), (.0300, .0360, .0480), .004), k=.004), sloft(.770, (-.372, .652), (.066, .060), .824, (-.366, .652), (.060, .052), .012)], ((-.378, .650, .745), (0, 1, 0)),
            [scyl((-.3510, .653, .806), (-.3460, .654, .842), .0215, .0195), *[scyl(V(*q) - V(0, 0, .012), q, .0092) for q in cs_]], cs_, [box((-.402, .6170, z), (.022, .0050, .0014)) for z in (.700, .775)])
K('overflow', 'Coolant reservoir', [(co, 'tank'), (knurl(U(turn([(.0195, -.0020), (.0232, -.0020), (.0232, .0110), (.0210, .0150), (.0160, .0165), (0, .0155), (0, .0120), (.0195, .0120)], (-.345, .654, .844), (.08, .03, 1), 36), place(rbox((0, 0, .0160), (.0060, .030, .0050), .0016, 4), (-.345, .654, .844), frame((.08, .03, 1)))), (-.345, .654, .842), (.08, .03, 1), .0234, .014, 22, .0010), 'plastic'),
  (U(turn([(0, 0), (.0034, 0), (.0034, .012), (.0044, .014), (.0034, .017), (0, .017)], (-.3300, .6440, .8480), (.75, -.6, .25), 12)), 'white')], (-.30, .55, .84), fn='Takes up coolant as it expands and returns it as it cools. The system holds 10.4 liters.', note=OWNER, seats={0: cs_})
ws_ = [(-.4700, .5290, .7880), (-.4130, .5290, .7880)]
wa = bottle([sloft(.560, (-.460, .580), (.086, .084), .690, (-.458, .5625), (.088, .099), .014), cut(sloft(.660, (-.458, .5625), (.088, .099), .786, (-.442, .5630), (.082, .094), .013), sbox((-.4823, .6100, .7850), (.0310, .0580, .0480), .004), k=.004)], ((-.452, .5630, .70), (.96, 0, .27)),
            [scyl((-.4400, .5800, .772), (-.4345, .5858, .8000), .0250, .0230), *[scyl(V(*q) - V(0, 0, .014), q, .0092) for q in ws_]], ws_, [box((-.4990, .540, z), (.0080, .022, .0014)) for z in (.690, .665, .640)], k0=.003)
wa -= cyl((-.4170, .6260, .5500), (-.4170, .6260, .6150), .0135, n=20)
wp_ = conn((-.4170, .6280, .6000), (0, 1, 0), (0, 0, 1), .017, .013, .0140, wire=.004)
WD = (.15, .04, 1)
wcap = U(turn([(.0225, -.0020), (.0290, -.0020), (.0302, .0010), (.0302, .0050), (.0270, .0085), (.0180, .0080), (.0160, .0060), (0, .0060), (0, .0030), (.0225, .0030)], (-.434, .586, .800), WD, 40), place(rbox((0, 0, .0090), (.0075, .0400, .0085), .0024, 6), (-.434, .586, .800), frame(WD) @ rot('z', 115)), rbox((-.4060, .5930, .7990), (.0110, .0140, .0032), .0012, 4))
K('washer', 'Washer fluid tank', [(wa, 'tank'), (wcap, 'plastic'), (U(turn([(0, 0), (.0118, 0), (.0118, .036), (.0095, .0400), (.0095, .0520), (0, .0520)], (-.4170, .6260, .5620), (0, 0, 1), 20), cyl((-.4170, .6260, .5700), (-.4260, .6090, .5700), .0045, n=10), wp_[0]), 'black'), (wp_[1], 'loom')], (-.44, .60, .52), fn='Feeds the windshield and rear window washers.', note=OWNER + ' The lower half is hidden.', seats={0: ws_, 1: [(-.4170, .6420, .6000)]})

# ---- power steering ---------------------------------------------------------------------------------------------
pl_ps = lambda g: [(-.137 - g, .5640 + g), (-.150 - g * .5, .5640 + g), (-.2350 + g, .6130 + g * .6), (-.2350 + g, .6640 - g), (-.137 - g, .6640 - g)]
pseat = [(-.2060, .6730, .7930), (-.1430, .6730, .7930)]
pr = join(splate(pl_ps(.0), .7780, .8160, 'xy', .005), splate(pl_ps(.012), .800, .8265, 'xy', .008), splate(pl_ps(.008), .7500, .7830, 'xy', .009), scyl((-.158, .628, .815), (-.158, .628, .8300), .0310), *[scyl(V(*q) - V(0, 0, .010), q, .0092) for q in pseat], scyl((-.178, .590, .772), (-.1690, .5745, .772), .0105), k=.007)
pr = cast(pr, .0024, .0008) + ext(outline(pl_ps(-.0028), .004), .7768, .7802, 'xy') - U([cyl(V(*q), V(*q) + V(0, 0, .02), .0092, n=20) for q in pseat] + [cyl(V(*q) - V(0, 0, .02), V(*q) + V(0, 0, .001), .0034, n=12) for q in pseat])
spig = [(-.1950, .6300, .7510), (-.1600, .6280, .7510)]
pr += U([turn([(.0045, -.004), (.0070, -.004), (.0070, .0080), (.0082, .0100), (.0070, .0130), (.0045, .0130)], q, (0, 0, -1), 18) for q in spig], turn([(0, -.004), (.0066, -.004), (.0066, .0080), (.0078, .0100), (.0066, .0130), (0, .0130)], (-.1735, .5822, .772), (-.44, -.88, .05), 16), box((-.2362, .640, .800), (.0030, .018, .0014)), box((-.2362, .640, .790), (.0030, .018, .0014)))
pcap = knurl(turn([(0, 0), (.0365, 0), (.0382, .0020), (.0382, .0140), (.0345, .0170), (.0340, .0205), (.0310, .0222), (0, .0222)], (-.158, .628, .826), (0, 0, 1), 44), (-.158, .628, .826), (0, 0, 1), .0386, .0150, 32, .0014)
psb = ribbon([(-.1745, .6672, .7817), (-.1745, .7000, .7817), (-.1745, .7078, .7740), (-.1745, .7078, .7520)], (1, 0, 0), .0880, .0026)      # bracket from the fender wall under both ears
K('ps_reservoir', 'Power steering reservoir', [(psb, 'dark_steel'), (pr, 'aged'), (pcap, 'plastic')], (.04, .55, 1.06), sys_=S_, fn='Holds the hydraulic fluid for the steering.', note=OWNER + ' The plastic has yellowed in the photo. Its bracket is estimated.', seats={0: pseat, 1: [V(*q) - V(0, 0, .0130) for q in spig]})
bax = V(.10, 0, 1) / np.linalg.norm([.10, 0, 1])
bo_ = [(.0310, 0), (.0325, .0010), (.0325, .0040)]
for i in range(8):                                                     # folds, shrinking toward the top
    t = (i + .5) / 8
    bo_ += [(.0290 - .0110 * t, .0050 + .0415 * (t - .046)), (.0326 - .0125 * t, .0050 + .0415 * (t - .016)), (.0326 - .0125 * t, .0050 + .0415 * (t + .012))]
bo_ += [(.0190, .0475), (.0190, .0510), (.0150, .0510), (.0150, .0470), (.0250, .0040), (.0250, 0)]
btop = V(-.158, .628, .848) + bax * .0440
cr_ = btop + bax * .0290
K('ps_boot', 'Corrugated boot and clamp', [(turn(bo_, (-.158, .628, .848), bax, 20), 'rubber'), (U(turn([(.0150, 0), (.0172, 0), (.0172, .0060), (.0185, .0075), (.0185, .0370), (.0172, .0385), (.0150, .0385)], btop, bax, 30), turn([(.0180, -.0040), (.0200, -.0040), (.0200, .0040), (.0180, .0040)], cr_, bax, 30), rbox(cr_ + [0, -.0215, 0], (.0050, .0090, .0080), .0010, 4), rbox(cr_ + [.0068, -.0215, 0], (.0022, .0090, .0080), .0008, 4), cyl(cr_ + [-.0060, -.0220, 0], cr_ + [.0100, -.0220, 0], .0022, n=8)), 'alu')],
  (.10, .60, 1.30), sys_=S_, note='Clear in the photo above the power steering cap, but neither source says what it does.', seats={0: [cr_ + [0, -.0215, .0040]]})
pt_ = V(PS[0] + .010, .353, PS[1] + .064)                               # tip of the pump's inlet neck, wherever engine.py puts it
ph = [(-.170, .568, .772), (-.186, .540, .776), (-.208, .520, .764), (-.231, .533, .735), (-.234, .556, .690), (-.201, .564, .662), (-.130, .562, .648), (-.030, .545, .650), (.060, .465, pt_[2] + .027), pt_ + [-.0170, .0520, .0235], pt_ + [-.0025, .0170, .0210], pt_ + [0, 0, .0070], pt_ - [0, 0, .0150]]
pq_ = [(PS[0] + .0661, .3450, PS[1] - .0346), (PS[0] + .092, .330, PS[1] - .058), (.245, .270, .465), (.268, .150, .430), (.262, .060, .422), (.232, -.100, .420), (.212, -.215, .412), (.1995, -.3060, .3985)]      # from the pump's union, under the oxygen sensor, to the rack's valve housing


def crimp(p, d, r, L=.024):
    """Swaged sleeve that locks a hose onto its metal tube: three rolled grooves, then the tube shoulder."""
    pts = [(0, 0), (r + .0014, 0), (r + .0020, .0010)]
    for i in range(3):
        a = L * (.12 + .24 * i)
        pts += [(r + .0020, a), (r + .0002, a + L * .07), (r + .0020, a + L * .14)]
    return turn(pts + [(r + .0020, L * .84), (r * .78, L), (0, L)], p, d, 12)


kp = [clamp(ph[0] + V(-.0066, -.0130, .0010), (-.45, -.88, .08), .0088, .007), clamp(pt_ - [0, 0, .0070], (0, 0, 1), .0112, .007, (.8, -.6, 0))]
bj = lambda p, d: turn([(0, -.0065), (.0100, -.0065), (.0100, .0050), (0, .0050)], p, d, 20)
be = V(*pq_[-1])
ba_ = V(*pq_[0])
K('ps_hoses', 'Power steering hoses', [(U(tubing(ph, .0085, .0062, .016, 12) + cyl(pt_ - [0, 0, .0150], pt_ + [0, 0, .0030], .0112, n=14) - cyl(pt_ - [0, 0, .0160], pt_ + [0, 0, .0010], .0094, n=14), line(pq_, .0070, 12)), 'rubber'),
  (U(kp, crimp(catmull(pq_, 6)[3], catmull(pq_, 6)[2] - catmull(pq_, 6)[4], .0070, .020), crimp(catmull(pq_, 6)[-4], catmull(pq_, 6)[-3] - catmull(pq_, 6)[-5], .0070, .020), cyl(ba_, catmull(pq_, 6)[1], .0050, n=12), bj(ba_, (0, 0, 1)), bj(be, (0, 0, 1)), bands(pq_, .0070, (.35, .60), 6, .010, 12, .0014)), 'steel')], (.16, .42, .80), sys_=S_,
  fn='Return fluid to the pump and send pressure to the rack.', note='The top of the return hose is traced from the photo; the rest is estimated.', seats={0: [ba_ + [0, 0, .0050], be + [0, 0, .0050]], 1: [ctop(ph[0] + V(-.0066, -.0130, .0010), (-.45, -.88, .08), .0088), ctop(pt_ - [0, 0, .0070], (0, 0, 1), .0112, (.8, -.6, 0))]})

# ---- air conditioning lines -------------------------------------------------------------------------------------
sd_ = V(-.79, .52, .325)                                               # the way the compressor's suction port faces
sp_ = V(AC_[0] - .020, .300, AC_[1] + .050)
t1 = [sp_, sp_ + sd_ * .040, (-.470, .350, .510), (-.495, .425, .590), (-.450, .468, .690), (-.370, .473, .724), (-.315, .494, .716), (-.243, .5140, .7095)]
t2 = [(-.385, .508, .705), (-.440, .488, .700), (-.480, .468, .694), (-.560, .440, .690), (-.630, .405, .690), (CX, .362, .680)]
t3_ = [(.33, .30, .82), (.24, .42, .80), (.13, .50, .74), (-.03, .535, .712), (-.17, .530, .712), (-.270, .508, .708), (-.330, .508, .703), (-.385, .508, .705)]
r1 = [(-.300, .488, .748), (-.360, .494, .750), (-.430, .493, .756), (-.495, .494, .762), (-.545, .486, .735), (-.555, .470, .690), (-.545, .450, .640)]
r2 = [(-.300, .468, .718), (-.330, .455, .722), (-.372, .440, .730), (-.408, .416, .729), (-.468, .388, .712), (-.503, .358, .656)]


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
dp_ = V(AC_[0] + .007, .300, AC_[1] + .068)
a1, b1, c1_, e1 = tails(r1)
a2, b2, c2_, e2 = tails(r2)
t4 = [dp_ + [0, -.004, .0105], dp_ + [-.001, -.024, .0165], (-.392, .2700, .528), (-.432, .276, .537), (-.474, .298, .550), (-.505, .326, .588), e2, c2_]
t5 = [a2, b2, (-.262, .4840, .7220), (-.260, .4880, .7360), b1, a1]
t6 = [c1_, e1, (-.560, .424, .598), (-.620, .398, .595), (-.662, .374, .600), (CX, .346, .600)]
dis_ = U(rbox(dp_ + [0, .0040, .0098], (.0240, .0370, .0200), .0022, 4), cyl(dp_ + [0, -.0140, .0105], dp_ + [-.001, -.0200, .0125], .0105, n=14))
hexj = lambda p, d, r=.0100: U(cyl(V(*p) - V(*d) * .0130, V(*p) + V(*d) * .0130, r, n=14), cyl(V(*p) - V(*d) * .0070, V(*p) + V(*d) * .0010, r * 1.28, n=6), cyl(V(*p) + V(*d) * .0022, V(*p) + V(*d) * .0100, r * 1.20, n=6))
unit = lambda v: V(*v) / np.linalg.norm(v)
pv = V(-.4440, .4870, .7020)                                           # charging port on the liquid line
abk = [((CX + .0020, .3605, .6800), (.0220, .0190, .0240), (0, 0)), ((-.0300, .5350, .7120), (.0200, .0280, .0180), (0, .0060)), ((.2400, .4200, .8000), (.0240, .0280, .0200), (0, .0050))]
aseat = [V(*c) + V(x, y, s[2] / 2) for c, s, (x, y) in abk]
ch_ = V(AC_[0] - .021, .300, AC_[1] + .0710)                             # hold-down plate on the compressor's top, joined to a collar on the port face
aseat.insert(1, ch_ + [0, 0, .0044])
aseat.append(dp_ + [0, .0125, .0198])
fit_ = U(turn([(.0070, .0254), (.0132, .0254), (.0132, .0310), (.0100, .0350), (.0070, .0350)], sp_, sd_, 12), M.batch_hull([box(ch_, (.0210, .0220, .0088)), box(sp_ + sd_ * .0290 + [0, 0, .0105], (.0080, .0120, .0060))]), cyl(ch_ - [0, 0, .0046], ch_, .0090, n=10))
K('ac_lines', 'A/C refrigerant lines', [(U(line(t1, .0085, 12), line(t2, .0075, 12), line(t3_, .0065, 12), line(t4, .0076, 10, .0006), line(t5, .0080, 10, .0006), line(t6, .0080, 10, .0006), turn([(0, -.004), (.0062, -.004), (.0062, .0060), (.0074, .0070), (.0074, .0120), (0, .0120)], pv, (-.15, 0, 1), 16)), 'alu'), (tubing(r1, .0125, .0095, .010, 16), 'rubber'), (tubing(r2, .0115, .0086, .010, 16), 'rubber'),
  (U(ferrules(r1, .0125), ferrules(r2, .0115), hexj((-.3850, .5080, .7050), unit((-1, -.12, -.02))), hexj((-.2300, .5170, .7100), unit((-1, -.30, -.03)), .0092), [rbox(c, s, .0022, 4) for c, s, _ in abk], fit_, dis_, hexj((CX, .3590, .600), (0, 1, 0), .0098)), 'alu_rough'),
  (knurl(turn([(0, .0080), (.0085, .0080), (.0090, .0095), (.0090, .0230), (.0078, .0250), (0, .0250)], pv, (-.15, 0, 1), 20), pv + unit((-.15, 0, 1)) * .008, (-.15, 0, 1), .0092, .0140, 10, .0010), 'purple'),
  (U([turn([(.0065, -.0030), (.0100, -.0030), (.0100, .0030), (.0065, .0030)], p, d, 16) for p, d in (((-.1700, .5300, .7120), (1, .06, 0)), ((.1300, .5000, .7400), (.75, -.5, .35)))]), 'rubber')], (-.22, .44, .72), fn='Carry refrigerant between compressor, condenser and evaporator.',
  note='The hoses, fittings and purple service cap near the front are traced from the photo. The rest is hidden: the pipes that join the hoses to the compressor and the condenser follow an estimated route.', seats={0: aseat})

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
vb = rbox(AB, (.052, .074, .092), .0022, 6) - U([box(ab(-.026 + .003, s * .037, -.046), (.012, .012, .012)) for s in (-1, 1)])
pts6 = [(x, y) for x in (-.012, .012) for y in (-.024, 0, .024)]
vb = vb - U([cyl(ab(x, y, .038), ab(x, y, .050), .0042, n=16) for x, y in pts6]) + U([turn([(.0032, -.001), (.0072, -.001), (.0072, .0012), (.0038, .0012)], ab(x, y, .046), (0, 0, 1), 16) for x, y in pts6])
vb += U([turn([(0, -.001), (.0050, -.001), (.0050, .0010), (.0030, .0010), (.0022, .0002), (0, .0002)], ab(x, s * .037, z), (0, s, 0), 12) for s in (-1, 1) for x, z in ((-.014, .028), (.010, .030), (.012, .006), (-.012, -.008), (.008, -.022))], [bolt(ab(-.026, y, z), (-1, 0, 0), .007, shank=.006) for y, z in ((-.031, .036), (.031, .036))])
mo = turn([(0, 0), (.0335, 0), (.0335, .0030), (.0295, .0040), (.0295, .0300), (.0275, .0335), (.0130, .0340), (.0115, .0370), (0, .0370)], ab(-.026, 0, .004), (-1, 0, 0), 44)
mo += U([rbox(ab(-.028, s * .0290, .004 + s * .018), (.0035, .016, .014), .0014, 6) for s in (-1, 1)])
sc = U(rbox(ab(.0375, 0, .008), (.0235, .072, .072), .004), rbox(ab(.0275, 0, .008), (.0040, .0765, .0765), .0014), [rbox(ab(.0490, y, .004), (.0022, .0022, .054), .0008, 6) for y in np.linspace(-.027, .027, 7)], rbox(ab(.0360, -.012, .050), (.0190, .034, .014), .002))
pl_ = conn(ab(.0360, -.012, .056), (0, 0, 1), (1, 0, 0), .028, .017, pins=4)
fx_ = lambda y: ab(-.0305, y, -.064)
br = U(box(ab(-.0290, 0, -.0590), (.0030, .078, .030)), box(ab(-.002, 0, -.0500), (.054, .078, .0030)), box(ab(.0235, 0, -.0435), (.0030, .060, .016)), [box(ab(-.004, s * .0385, -.0440), (.048, .0030, .014)) for s in (-1, 1)], box(ab(-.0290, -.022, -.0870), (.0030, .034, .0320)), box(ab(-.0190, -.022, -.1014), (.0230, .034, .0028)))
br -= U([cyl(fx_(y) - [.01, 0, 0], fx_(y) + [.02, 0, 0], .0040, n=16) for y in (-.026, .026)])
put('abs', 'ABS actuator', B_, [(vb, 'machined'), (mo, 'dark_steel'), (U(sc, pl_[0]), 'plastic'), (pl_[1], 'loom'), (br, 'rust'), (U([cyl(ab(x, y, -.0492), ab(x, y, -.0440), .0080, n=20) for x in (-.012, .012) for y in (-.022, .022)]), 'rubber')], ex=(-.22, -.62, .60), fn='Pulses brake pressure many times a second to stop a wheel locking.', note='Not visible in the photo. Position is estimated.',
  seats={0: [ab(x, y, .0472) for x, y in pts6], 1: [fx_(-.026), fx_(.026)], 2: [ab(.0360, -.012, .0740)]})

# ---- air intake -------------------------------------------------------------------------------------------------
ax0, ax1, ay0, ay1 = -.172, -.030, -.594, -.286
axm, aym = (ax0 + ax1) / 2, (ay0 + ay1) / 2
half = lambda p, n: SD(lambda q: (q - V(*p)) @ (V(*n) / np.linalg.norm(n)), np.full(3, -9.), np.full(3, 9.))
prof = [(ax0 - .004, .806), (ax0 + .006, .910), (ax0 + .018, .924), (ax1 - .020, .950), (ax1 - .006, .938), (ax1, .806)]
low_ = [(ax0 - .004, .806), (ax0 + .006, .910), (ax0 + .018, .924), (ax1 - .020, .931), (ax1 - .006, .919), (ax1, .806)]
wedge = [(-.100, -.392), (.02, -.310), (.02, -.474)]                   # valley in the rear edge where the air flow meter sits
lid = meet(join(splate(prof, ay0, -.400, 'xz', .006), splate(low_, -.420, ay1, 'xz', .006), k=.004), half((0, ay0, .806), (0, -1, .085)), half((0, ay1, .806), (0, 1, .085)), k=.010)
lid = cast(lid, .003, .0008) - ext(off(outline(wedge), .006), .8995, 1.1, 'xy')
room = M.batch_hull([box((axm, aym, z), (.20, ay1 - ay0 - g, .001)) for z, g in ((.79, .008), (.806, .012), (.945, .044))])      # inside of the lid follows its sloping ends
lid -= (U(ext(off(outline(prof, .006), -.0040), ay0, -.406, 'xz'), ext(off(outline(low_, .006), -.0040), -.410, ay1, 'xz')) ^ room) - ext(off(outline(wedge), .010), .894, 1.1, 'xy')
lid -= U(box((axm, aym, .803), (ax1 - ax0 - .010, ay1 - ay0 - .010, .0220)), cyl((-.060, -.388, .852), (.010, -.388, .852), .0354, n=32), cyl((-.046, -.392, .870), (-.046, -.392, .930), .0198, n=26))      # hose outlet and meter hole
rimp = [(ax0 - .008, ay0 - .007), (ax0 - .008, ay1 + .007), (ax1 + .008, ay1 + .007), (ax1 + .008, ay0 - .007)]
rim_ = lambda z0, z1, g=0.: ext(off(outline(rimp, .010), g) - outline([(ax0 + .006, ay0 + .006), (ax0 + .006, ay1 - .006), (ax1 - .006, ay1 - .006), (ax1 - .006, ay0 + .006)], .006), z0, z1, 'xy')
gus = lambda p, d, e=.0070, h=.024: place(ext([(-.004, 0), (e, 0), (e, .0030), (-.001 + .10 * h, h)], -.0010, .0010, 'xz'), p, np.column_stack([d, np.cross((0, 0, 1), d), (0, 0, 1)]))
lid = U(lid, rim_(.8040, .8090), rim_(.8010, .8060, -.0015), [gus((ax0 - .0025, y, .8080), (-1, 0, 0), .0050) for y in np.linspace(ay0 + .012, ay1 - .012, 13)], [gus((x, ay0 + .0015, .8080), (0, -1, 0)) for x in np.linspace(ax0 + .022, ax1 - .022, 5)], [gus((ax1 - .0010, y, .8080), (1, 0, 0), .0060) for y in np.linspace(ay0 + .02, ay1 - .02, 9)])
low = cut(join(sloft(.682, (axm - .004, aym), (.112, .272), .802, (axm - .004, aym), (.134, .300), .014), *[sbox((x, y, .752), (.024, .022, .012), .004) for x, y in ((ax0 - .0085, -.355), (ax0 - .0085, -.530))], sbox((-.140, ay1 + .0010, .752), (.022, .034, .012), .004), k=.006),
          sloft(.686, (axm - .004, aym), (.106, .266), .830, (axm - .004, aym), (.131, .297), .012), k=.001)
alug = [(ax0 - .0165, -.355, .7580), (ax0 - .0165, -.530, .7580), (-.140, ay1 + .0145, .7580)]
snout = lambda r, a, b: M.batch_hull([ext(outline([(-.128 + sx * r * 1.25, .7045 + sz * r * .9) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], r * .5), y, y + .001, 'xz') for y in (a, b)])
low = (cast(low, .003, .0008) + snout(.0215, -.5985, -.5700) + snout(.0240, -.5985, -.5940) - snout(.0190, -.6100, -.5650)) + U([cyl(V(*q) - V(0, 0, .010), q, .0095, n=22) for q in alug], rim_(.7920, .7975), [gus((ax0 - .0030, y, .7925), (-1, 0, 0), .0060, -.030) for y in np.linspace(ay0 + .030, ay1 - .030, 7)], [box((axm - .004 + s * .0625, y, .735), (.0050, .0024, .070)) for s in (-1, 1) for y in np.linspace(ay0 + .05, ay1 - .05, 6)])
low -= U(box((axm, aym, .8010), (ax1 - ax0 - .0100, ay1 - ay0 - .0100, .0140)), [cyl(V(*q) - V(0, 0, .02), V(*q) + V(0, 0, .001), .0034, n=12) for q in alug])


def bail(p, d):
    """Wire spring clip that pulls lid and case together."""
    F = np.column_stack([d, np.cross((0, 0, 1), d), (0, 0, 1)])
    w = [(.0010, -.0110, -.0330), (.0010, -.0110, -.0060), (.0070, -.0100, .0020), (.0010, -.0085, .0110), (.0010, .0085, .0110), (.0070, .0100, .0020), (.0010, .0110, -.0060), (.0010, .0110, -.0330)]
    return pipe(np.array(w) @ F.T + V(*p), .0013, 5, smooth=False) + place(box((-.0110, 0, -.0330), (.0270, .0260, .0050)), p, F)


bails = [bail((ax0 - .0085, y, .800), (-1, 0, 0)) for y in (-.310, -.575)] + [bail((ax1 + .0085, y, .800), (1, 0, 0)) for y in (-.330, -.550)]
apl = conn((-.0560, ay0 + .0600, .9440), (0, 0, 1), (-1, 0, 0), .017, .013, .0140, wire=.004)
twr = cyl((.0498, -.6530, .780), (.0498, -.6530, .812), .1060, n=60)      # the rim is notched round the strut tower
put('airbox', 'Air cleaner box', F_, [(U(lid) - twr, 'plastic'), (low - twr, 'plastic'), (U(bails), 'steel'), (apl[0], 'black'), (apl[1], 'loom')], ex=(-.10, -.45, .95), src='pho', fn='Holds the engine air filter.', note='Traced from the photo, including the notch in its rear edge. The case below the lid is hidden; it is drawn the way Toyota builds this kind of box.', seats={0: alug, 1: [(-.0560, ay0 + .0600, .9580)]}, tol=.0004)
py_ = np.linspace(ay0 + .024, ay1 - .024, 65)
zz = [(y, .8125 if i % 2 else .7925) for i, y in enumerate(py_)]
put('air_filter', 'Engine air filter', F_, [(ext(zz + [(y, z - .0022) for y, z in zz[::-1]], ax0 + .013, ax1 - .017, 'yz'), 'filter'),
  (U(ext(outline([(ax0 + .006, ay0 + .010), (ax0 + .006, ay1 - .010), (ax1 - .007, ay1 - .010), (ax1 - .007, ay0 + .010)], .008) - outline([(ax0 + .015, ay0 + .024), (ax0 + .015, ay1 - .024), (ax1 - .015, ay1 - .024), (ax1 - .015, ay0 + .024)], .003), .7960, .8060, 'xy'), ext(off(outline([(ax0 + .010, ay0 + .015), (ax0 + .010, ay1 - .015), (ax1 - .0140, ay1 - .015), (ax1 - .0140, ay0 + .015)], .006), 0) - outline([(ax0 + .014, ay0 + .020), (ax0 + .014, ay1 - .020), (ax1 - .018, ay1 - .020), (ax1 - .018, ay0 + .020)], .003), .7900, .8130, 'xy'), [box((x, aym, .7909), (.0050, .264, .0022)) for x in (axm - .022, axm + .022)]), 'rubber')],
  ex=(-.10, -.45, 1.24), fn='Pleated paper that stops grit reaching the cylinders. A wear item.', note='Inside the box, so its size is estimated.')
ih = [(.062, -.106, .868), (.064, -.170, .864), (.054, -.240, .858), (.044, -.310, .854), (.026, -.360, .852), (-.004, -.384, .852), (-.030, -.388, .852)]
iq = catmull(ih, 24)
is_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(iq, axis=0), axis=1))]) / np.linalg.norm(np.diff(iq, axis=0), axis=1).sum()
bel = [(0, .0345), (.055, .0345), (.075, .0362), (.115, .0362), (.135, .0335)]
for i in range(11):                                                    # bellows between two plain cuffs
    t = .150 + .0555 * i
    bel += [(t, .0318), (t + .014, .0318), (t + .024, .0370), (t + .040, .0370)]
bel += [(.775, .0325), (.800, .0350), (.90, .0350), (1, .0350)]
it, ir = np.array(bel).T
ihp = np.column_stack([np.interp(it, is_, iq[:, k]) for k in range(3)])
at_ = lambda t: np.array([np.interp(t, is_, iq[:, k]) for k in range(3)])


def worm(p, d, r, up=(0, 0, 1), w=.010):
    """Worm-drive clamp: slotted band with its screw housing on top."""
    p, F = V(*p), aim(d, up)
    return U(turn([(r, -w / 2), (r + .0010, -w / 2), (r + .0010, w / 2), (r, w / 2)], p, d, 26), place(rbox((r + .0045, 0, 0), (.0080, .0140, .0120), .0016, 4), p, F), place(cyl((r + .0050, -.0110, 0), (r + .0050, .0120, 0), .0034, n=6), p, F)), p + F[:, 0] * (r + .0085)


w1, w2 = worm(at_(.095), at_(.11) - at_(.08), .0362), worm(at_(.925), at_(.94) - at_(.91), .0350)
put('intake_hose', 'Intake hose and air flow meter', F_, [(pipe(ihp, ir, 20, smooth=False) - cyl(ihp[0] - (ihp[1] - ihp[0]) * .1, ihp[1], .0310, n=24), 'rubber'), (U(w1[0], w2[0]), 'steel'),
  (U(cyl((-.046, -.392, .8900), (-.046, -.392, .9070), .0195, n=26), ext([(-.0660, -.4130), (-.0290, -.4130), (-.0290, -.3660), (-.0390, -.3560), (-.0560, -.3560), (-.0660, -.3660)], .9040, .9090, 'xy', .003), rbox((-.0470, -.3900, .9150), (.0250, .0300, .0140), .0030, 6), [box((-.0470, -.3900 + e, .9222), (.0200, .0020, .0020)) for e in (-.008, 0, .008)]), 'plastic'),
  (U([screw((-.0475 + s * .0135, -.392 - s * .0165, .9090), (0, 0, 1), .0036) for s in (-1, 1)]), 'steel'), (U(rbox((-.0470, -.3620, .9150), (.0190, .0270, .0130), .0016, 4), rbox((-.0470, -.3540, .9150), (.0215, .0060, .0155), .0014, 4), box((-.0470, -.3610, .9225), (.0080, .0160, .0030))), 'white')], ex=(-.02, -.30, 1.12), src='pho', fn='The meter measures incoming air so the computer can match it with fuel.',
  note='The ribbed hose and the plug in the air cleaner notch are traced from the photo. That the plug is the air flow meter is likely, not confirmed.', seats={0: [w1[1], w2[1]], 1: [(-.0470, -.3610, .9240)]})
bh = [(-.052, -.292, .884), (-.062, -.262, .888), (-.098, -.218, .892), (-.150, -.182, .884), (-.194, -.166, .850), (-.212, -.162, .790), (-.214, -.160, .725)]
kh = endclamps(bh, .0205, .0085, s=.013)
put('breather_hose', 'Large hose from the air cleaner', F_, [(tubing(bh, [.0205, .0205, .0198, .0198, .0205, .0205, .0205, .0205], .0165, .030, 18, 6), 'rubber'), (U(kh[0]), 'steel')], ex=(-.10, -.34, 1.36), src='pho', note='Traced from the photo down to where it passes behind the engine cover. Its lower end is hidden, so its job is not identified.', seats={0: kh[1]})
rpl = [(-.0610, -.1660), (-.0610, -.2360), (-.0445, -.2820), (.0360, -.2860), (.0360, -.1165), (.0070, -.1165)]
rs_ = cut(join(splate(rpl, .9180, .9500, 'xy', .006), splate([(-.0540, -.1720), (-.0540, -.2340), (-.0400, -.2740), (.0300, -.2780), (.0300, -.1240), (.0080, -.1240)], .9400, .9535, 'xy', .003), k=.002), sbox((-.0630, -.2010, .9330), (.0110, .0480, .0150), .004), k=.002)
rs_ = cast(rs_, .0022, .0007)
rs_ = U(rs_, [box((x, -.2020 - .004 * i, .9530), (.0022, .122 - .012 * i, .0040)) for i, x in enumerate((.0220, .0030, -.0160))], [box((.0010 - .006 * abs(i - 2), -.1500 - i * .0260, .9526), (.0560 - .012 * abs(i - 2), .0022, .0034)) for i in range(5)], rbox((.0100, -.1140, .9330), (.0300, .0100, .0200), .003, 4))
rse = [(.0250, -.1290, .9545), (.0250, -.2700, .9545)]
rs_ = U(rs_, [cyl(V(*q) - V(0, 0, .010), q, .0092, n=20) for q in rse])
put('resonator', 'Black box behind the throttle', F_, [(rs_, 'plastic'), (U([turn([(0, 0), (.0034, 0), (.0034, .0014), (.0022, .0024), (0, .0024)], ((.0220, .0030)[i % 2], -.150 - (i // 2) * .0260, .9546), (0, 0, 1), 10) for i in range(8)]), 'steel'), (rbox((-.004, -.318, .9470), (.0340, .0560, .0030), .0010, 4, R=rot('y', -14)), 'yellow'),
  (U(sheet([(-.2650, .9250), (-.2850, .9300), (-.3000, .9400), (-.3460, .9430)], .0024, -.0110, .0180, 'yz'), box((-.0060, -.3180, .9420), (.0300, .0560, .0024), rot('y', -14)), ribbon([(.0370, -.1260, .9240), (.0370, -.1080, .9240), (.0370, -.1010, .9170), (.0370, -.0985, .9000), (.0370, -.0960, .8968), (.0370, -.0900, .8968)], (1, 0, 0), .0140, .0022)), 'dark_steel')], ex=(.06, -.20, 1.52), src='pho', note='Traced from the photo with the yellow label beside it. Probably an intake silencer; not confirmed. Its bracket is estimated.', seats={0: rse}, tol=.0003)
rb0 = U(M.batch_hull([rbox((-.0960, .5450, .8380), (.0680, .0900, .0060), .003, 4), rbox((-.0940, .5450, .8060), (.0600, .0800, .0080), .004, 4)]), rbox((-.0960, .5450, .8420), (.0710, .0930, .0040), .0014, 4), rbox((-.0930, .4900, .8300), (.0740, .0230, .0140), .003, 4), [rbox((-.1285, y, .8250), (.0050, .0030, .0270), .0010, 4) for y in (.5100, .5250, .5650, .5800)])
rb1 = cast(join(splate([(-.1290, .8430), (-.1270, .8590), (-.1210, .8640), (-.0670, .8640), (-.0630, .8430)], .5010, .5890, 'xz', .003), splate([(-.1310, .8490), (-.1290, .8700), (-.1230, .8755), (-.0650, .8755), (-.0610, .8490)], .5010, .5560, 'xz', .003), k=.0015), .0018, .0005)
rb1 = U(rb1, [box((-.0950, y, .8758), (.0520, .0020, .0016)) for y in (.5120, .5280, .5440)], [snap_((-.1300, y, .8430), (-1, 0, 0), .013, .015) for y in (.5170, .5740)], [box((-.0960, .5000, .8540 + i * .0060), (.0500, .0030, .0020)) for i in range(3)])
rcn = [conn((x, .4890, .8360), (0, 0, 1), (0, -1, 0), .017, .014, .0140, wire=.004) for x in (-.1190, -.0985)]
put('rear_box', 'Ribbed black box', L_, [(U(rb0, rb1) - cyl((-.0710, .4895, .8), (-.0710, .4895, .85), .0034, n=12), 'plastic'), (U(ribbon([(-.0880, .5620, .8006), (-.0466, .6085, .8006)], (.75, -.66, 0), .0340, .0030), box((-.0461, .6087, .8080), (.0030, .0340, .0170), rot('z', 48.6))), 'dark_steel'), (U([c[0] for c in rcn]), 'black'), (U([c[1] for c in rcn]), 'loom')], ex=(.12, .52, 1.36), src='pho', note='Clear in the photo beside the strut tower. The owner’s manual drawing does not label it, so its contents are not identified. Its bracket is estimated.',
  seats={0: [(-.0710, .4895, .8370)], 1: [(x, .4890, .8500) for x in (-.1190, -.0985)]})

# ---- battery ----------------------------------------------------------------------------------------------------
QC, QR = V(-.366, -.444, 0), rot('z', -7.4)
QZ0, QZ1 = .5754, .804
qp = lambda x, y, z: QC + QR @ V(x, y, z)
qb = lambda c, s, r=.0012, n=4: rbox(qp(*c), s, r, n, R=QR)
qx = lambda c, s: box(qp(*c), s, QR)
qs = lambda pts, a, b: place(ext(pts, a, b, 'xz'), QC, QR)            # side-view outline drawn along the battery
bcase = M.batch_hull([qb((0, 0, QZ0 + .010), (.1610, .2590, .020), .004, 6), qb((0, 0, QZ1 - .046), (.1660, .2640, .020), .003, 6)])
blid = qs(outline([(-.0865, QZ1 - .0400), (-.0865, QZ1 - .0165), (-.0790, QZ1 - .0110), (-.0730, QZ1), (.0835, QZ1), (.0865, QZ1 - .0040), (.0865, QZ1 - .0400)], .0012), -.13535, .13535)
blid -= U([qx((.060, s * .1200, QZ1), (.060, .034, .0050)) for s in (-1, 1)], [qx((-.0800, y, QZ1 - .0110), (.020, .0030, .016)) for y in (-.085, .085)])
ribs_ = [qx((s * .0815, y, QZ0 + .098), (.0032, .0030, .150)) for s in (-1, 1) for y in np.linspace(-.110, .110, 11)] + [qx((x, s * .1303, QZ0 + .098), (.0030, .0032, .150)) for s in (-1, 1) for x in np.linspace(-.060, .060, 6)]
bat = U(bcase, blid, ribs_, qx((0, 0, QZ0 + .0075), (.1700, .2680, .0110)), [qx((0, s * .1354, QZ1 - .030), (.090, .0040, .0060)) for s in (-1, 1)])
vent = [qb((.0125, s * .0585, QZ1 + .0012), (.0330, .1080, .0060), .0012) - U([qx((.0125, s * .0585 + i * .0345, QZ1 + .0040), (.0230, .0290, .0024)) for i in (-1, 0, 1)]) for s in (-1, 1)]
post = lambda s, r: turn([(0, -.004), (r + .0045, -.004), (r + .0045, .0010), (r + .0006, .0010), (r - .0004, .0185), (r - .0014, .0195), (0, .0195)], qp(.060, s * .100, QZ1), (0, 0, 1), 22)
Q('battery', 'Battery', [(bat, 'plastic'), (qx((-.0360, 0, QZ1 + .0002), (.0600, .2360, .0016)), 'white'), (U(vent), 'black'), (U(post(1, .0084), post(-1, .0078)), 'machined')], (-.55, -.40, .74), src='pub', fn='Stores the energy that cranks the engine.', note='Drawn as a group 24F battery, 271 × 173 × 229 mm. Fitment lists also name groups 35 and 34R. Position and angle come from the photo.', seats={0: [qp(0, 0, QZ1)]})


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


e1, e2 = V(-.2640, -.4720, .8115), V(-.5210, -.4800, .6885)            # eyes at the two ends
sp = [e1 + [-.006, 0, 0], (-.290, -.4700, .8115), (-.330, -.4670, .8115), (-.400, -.4610, .8115), (-.447, -.4580, .8115), (-.466, -.4600, .8020), (-.4830, -.4660, .7600), (-.5000, -.4730, .7140), (-.5085, -.4775, .6960), e2 + [.007, 0, 0]]
eye = lambda p, r: cyl(p, p + [0, 0, .0026], r, n=24)
stay = U(strip(sp, [.026, .024, .018, .017, .022, .028, .032, .033, .030, .026]), eye(e1, .0130), eye(e2, .0130)) - U([cyl(p - [0, 0, .01], p + [0, 0, .01], .0036, n=12) for p in (e1, e2)])
Q('battery_clamp', 'Battery hold-down strap', [(U(stay, box((-.2670, -.4800, .8105), (.0160, .1100, .0024), QR), box(qp(-.0650, -.0300, QZ1 + .0046), (.0130, .1000, .0066), QR), cyl(e1 - [0, 0, .2200], e1 + [0, 0, .0010], .0036, n=8), cyl(e1 - [0, 0, .0040], e1, .0085, n=6)), 'rust')], (-.62, -.42, 1.10), fn='A loose battery vibrates itself to death. The strap matters.', note=PHO + ' The rod under its rear end is hidden, so it is estimated.', seats={0: [e1 + [0, 0, .0026], e2 + [0, 0, .0026]]})
wells = [(x, y) for x in (-.050, .050) for y in (-.095, .095)]
tz = QZ0 - .0030                                                       # top of the tray floor
cup = [(.0145, .0002), (.0125, -.0100), (0, -.0100), (0, -.0125), (.0145, -.0125), (.0170, -.0024), (.0190, -.0020), (.0190, .0002)]
bt_ = U(qx((0, 0, tz - .0012), (.1860, .2840, .0024)), [qx((s * .0925, 0, tz + .0110), (.0024, .2840, .0240)) for s in (-1, 1)], [qx((0, s * .1412, tz + .0065), (.1860, .0024, .0150)) for s in (-1, 1)], [qx((s * .0950, 0, tz + .0222), (.0070, .2840, .0020)) for s in (-1, 1)])
bt_ -= U([cyl(qp(x, y, tz - .01), qp(x, y, tz + .01), .0150, n=20) for x, y in wells], [cyl(qp(0, y, tz - .01), qp(0, y, tz + .01), .0060, n=12) for y in (-.060, .060)])
bt_ += U([turn(cup[::-1], qp(x, y, tz), (0, 0, 1), 20) for x, y in wells], [qb((x, 0, tz), (.0100, .2600, .0060), .0016) for x in (-.076, -.022, .022, .076)])
hat = sheet([(-.392, .5189), (-.376, .5189), (-.366, .5625), (-.294, .5625), (-.284, .5189), (-.268, .5189)], .0030, -.5350, -.4750)
prop_ = U(sheet([(-.4560, .5700), (-.5020, .5700), (-.5070, .5760), (-.5070, .6810), (-.5110, .6855), (-.5360, .6855)], .0028, -.5060, -.4660), [ext([(-.4640, .5700), (-.5070, .5700), (-.5070, .6300)][::-1], y - .0012, y + .0012, 'xz') for y in (-.5048, -.4672)])
Q('battery_tray', 'Battery tray', [(U(bt_, hat, prop_, box(e1 - [-.0010, 0, .2310], (.0240, .0220, .0024))), 'dark_steel')], (-.42, -.36, .32), src='est', fn='Bolted shelf that carries the battery’s weight.', note='Mostly hidden under the battery.', seats={0: [qp(x, y, tz - .0100) for x, y in wells]})
cab = lambda pts, r=.0065, n=10: line(pts, r, n)
pp, pn = qp(.060, .100, QZ1 + .011), qp(.060, -.100, QZ1 + .011)


def term(c, a, b, r=.0088):
    """Cast post clamp: split ring, pinch ear at angle a, crimp barrel toward b. Returns the clamp and the seat on its ear."""
    A, B_ = (V(math.cos(math.radians(q)), math.sin(math.radians(q)), 0) for q in (a, b))
    e = c + A * .0250
    s = U(turn([(r, -.0075), (.0142, -.0075), (.0152, -.0060), (.0148, .0065), (.0138, .0075), (r, .0075)], c, (0, 0, 1), 24), M.batch_hull([cyl(e - [0, 0, .0070], e + [0, 0, .0070], .0092, n=18), cyl(c + A * .0135 - [0, 0, .0070], c + A * .0135 + [0, 0, .0070], .0080, n=12)]) - cyl(c - [0, 0, .01], c + [0, 0, .01], .0115, n=20))
    s -= box(c + A * .0120, (.0120, .0024, .03), rot('z', a))
    return U(s, M.batch_hull([rbox(c + B_ * .0170, (.0100, .0170, .0110), .0020, 4, R=rot('z', b)), cyl(c + B_ * .0260, c + B_ * .0270, .0078, n=12)]), cyl(c + B_ * .0260, c + B_ * .0400, .0082, n=14)), e + [0, 0, .0070]


def lug(p, d, up, r, hole=.0042):
    """Crimped ring terminal on the end of a cable at p, pointing along d."""
    F = np.column_stack([d / np.linalg.norm(d), np.cross(up, d / np.linalg.norm(d)), up])
    return place(U(cyl((-.0160, 0, 0), (.0020, 0, 0), r + .0011, n=12), box((.0060, 0, 0), (.0120, r * 1.7, .0030)), cyl((.0180, 0, -.0015), (.0180, 0, .0015), .0092, n=20)) - cyl((.0180, 0, -.01), (.0180, 0, .01), hole, n=12), p, F)


tp_, tn_ = term(pp, 200, 95), term(pn, 215, 20)
c1 = [pp + [-.0030, .0350, 0], (-.303, -.300, .806), (-.262, -.2945, .757), (-.2545, -.2925, .695), (-.2570, -.2890, .635), (-.290, -.255, .565), (-.315, -.235, .538)]
c2 = [pp + [.0060, .0300, 0], (-.330, -.299, .823), (-.400, -.284, .802), (-.455, -.300, .768)]
c3 = [pn + [.0310, .0113, 0], (-.2680, -.5480, .8160), (-.2520, -.5780, .7900), (-.2500, -.5960, .7000), (-.262, -.585, .600)]
c4 = [pn + [.0310, .0113, -.001], (-.2760, -.5600, .8185), (-.3000, -.5960, .8160), (-.3480, -.5985, .7700), (-.356, -.600, .690), (-.360, -.660, .630)]
flap = place(rbox((0, 0, 0), (.0360, .0340, .0170), .0030, 4) - rbox((0, 0, -.0040), (.0320, .0300, .0170), .0020, 4), pp + [.0330, .0060, .0080], rot('z', 8) @ rot('y', 62))      # terminal cover, swung open
Q('battery_cables', 'Battery cables', [(tp_[0], 'alu_rough'), (U(cab(c1), flap, rbox(pp + [.0135, .0180, -.0010], (.0160, .0080, .0060), .0012, 4)), 'red_plastic'), (cab(c2, .0050, 8), 'loom'), (U(tn_[0], lug(V(*c1[-1]), V(-.025, .020, -.027), unit((-.6, .3, .75)), .0065), lug(V(*c3[-1]), V(-.05, .05, -1), unit((1, 0, -.05)), .0065), lug(V(*c4[-1]), V(0, -.7, -.7), unit((0, -.7, .7)), .0050)), 'copper'), (U(cab(c3), cab(c4, .0050, 8), bands(c3, .0065, (.45, .75), 8), bands(c1, .0065, (.40, .70), 8)), 'loom')], (-.45, -.30, 1.02), fn='Heavy cables to the starter, the fuse box and the body ground.', note='The terminals are placed from the photo; the hidden runs are estimated.', seats={0: [tp_[1], tn_[1]]})

# ---- fuse boxes, computer ---------------------------------------------------------------------------------------
fb = join(splate([(-.549, -.262), (-.470, -.262), (-.470, -.398), (-.549, -.398)], .738, .7665, 'xy', .004), splate([(-.541, -.264), (-.470, -.264), (-.470, -.398), (-.549, -.398), (-.549, -.326), (-.541, -.322)], .745, .7785, 'xy', .005), k=.002)
fb = meet(fb, sbox((-.51, -.33, .7), (.2, .1395, .3), .001), sbox(V(-.510, -.394, .7785) - .1 * V(0, -.61, .79), (.2, .2, .2), .001, frame((0, -.61, .79))), k=.003)
lid_ = cast(fb, .002, .0004) - box((-.507, -.327, .7500), (.068, .127, .038))
base_ = U(M.batch_hull([rbox((-.507, -.330, .728), (.080, .138, .020), .004, 6), rbox((-.507, -.330, .679), (.070, .126, .008), .004, 6)]), rbox((-.507, -.330, .7365), (.0875, .1450, .0040), .0015, 6),
          [rbox((-.5455, y, .712), (.0060, .0022, .044), .0010, 6) for y in np.linspace(-.390, -.272, 7)], [snap_((-.5482, y, .748), (-1, 0, 0)) for y in (-.292, -.366)], snap_((-.471, -.330, .748), (1, 0, 0)),
          rbox((-.515, -.250, .727), (.060, .030, .022), .003, 6), M.batch_hull([rbox((-.518, -.403, .728), (.030, .016, .012), .003, 6), cyl((-.520, -.4185, .7320), (-.520, -.4185, .7360), .0125, n=24)]), M.batch_hull([rbox((-.478, -.264, .728), (.016, .010, .012), .003, 6), cyl((-.4765, -.2475, .7320), (-.4765, -.2475, .7360), .0110, n=24)]),
          cyl((-.525, -.398, .690), (-.532, -.412, .688), .011, n=20)) - box((-.507, -.327, .748), (.068, .127, .030))
fs = [(-.520, -.4185, .736), (-.4765, -.2475, .736)]
base_ -= U([cyl(V(*q) - [0, 0, .010], V(*q) + [0, 0, .010], .0034, n=14) for q in fs])
pq = [conn((x, -.247, .736), (0, 0, 1), (0, 1, 0), .017, .013, .015) for x in (-.5355, -.5125)]
fbr = ribbon([(-.5080, -.4175, .7306), (-.5400, -.4220, .7306), (-.5865, -.4330, .7805), (-.6010, -.4390, .7924), (-.6320, -.4440, .7924)], (.15, -1, 0), .0220, .0026)      # strap from the front ear to the radiator support
Q('fuse_box', 'Fuse and relay box, front', [(fbr, 'rust'), (U(lid_, base_), 'plastic'), (U([q[0] for q in pq]), 'black'), (U([q[1] for q in pq]), 'loom')], (-.44, -.46, .92), fn='Protects and switches the high-current circuits.', note=OWNER + ' Its strap to the radiator support is estimated.', seats={0: fs, 1: [(x, -.247, .7510) for x in (-.5355, -.5125)]})


def fuse(x, y, z=.739):
    """Blade fuse: two flat prongs under a small bridge-shaped body."""
    return U(ext([(-.0052, 0), (.0052, 0), (.0052, .0050), (.0076, .0062), (.0076, .0120), (-.0076, .0120), (-.0076, .0062), (-.0052, .0050)], -.0019, .0019, 'xz') - box((0, .0019, .0100), (.0060, .0012, .0060)) - box((0, -.0019, .0100), (.0060, .0012, .0060)),
             [box((s * .0032, 0, -.0028), (.0024, .0008, .0064)) for s in (-1, 1)]).translate((0, 0, z)).rotate((0, 0, 90)).translate((x, y, 0))


fz = [fuse(-.5345 + i * .0115, -.3790 + j * .0185) for j in range(4) for i in range(4)]
relay = lambda x, y, s=.021: U(rbox((x, y, .7475), (s, s, .0215), .0016, 4), rbox((x, y, .7385), (s + .0016, s + .0016, .0035), .0008, 4), rbox((x, y, .7585), (s * .72, s * .30, .0012), .0004, 4), [box((x + a * s * .28, y + b * s * .28, .7340), (.0012, .0050, .0080)) for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1))])
Q('fuses', 'Fuses and relays', [(U(fz[0:6]), 'coolant'), (U(fz[6:11]), 'blue'), (U(fz[11:]), 'yellow'), (rbox((-.507, -.327, .7355), (.066, .125, .0040), .0008, 6), 'black'), (U([relay(x, -.2795) for x in (-.5265, -.5020)], [relay(-.4835, y, .017) for y in (-.3055, -.3270)]), 'dark_steel')], (-.44, -.46, 1.10), src='est', fn='Each fuse melts before its wire can.', note='Layout inside the box is simplified.')

b2 = U(M.batch_hull([rbox((-.3315, -.6365, .826), (.190, .0560, .010), .004, 6), rbox((-.3315, -.6380, .764), (.176, .0500, .014), .006, 6)]), rbox((-.3315, -.6365, .8300), (.1965, .0615, .0050), .0018, 6), [rbox((-.412 + i * .0265, -.6100, .796), (.0024, .0070, .056), .0010, 6) for i in range(7)],
       [snap_((-.385 + i * .107, -.6075, .8385), (0, 1, 0)) for i in range(2)], cyl((-.4160, -.640, .7920), (-.4376, -.640, .7890), .010, n=16), box((-.0630, -.6560, .8245), (.0268, .0320, .0034)), rbox((-.2275, -.6300, .8260), (.024, .0300, .0040), .0015, 6))
l2 = cast(join(splate([(-.4060, -.6070), (-.2360, -.6070), (-.2360, -.6660), (-.4060, -.6660)], .8310, .8545, 'xy', .005), splate([(-.4060, -.6050), (-.2340, -.6050), (-.2340, -.6680), (-.4060, -.6680)], .8310, .8370, 'xy', .002), k=.002), .0022, .0004)
l2 = U(l2, [rbox((-.390 + i * .036, -.6365, .8545), (.0030, .050, .0050), .0014, 6) for i in range(5)])
du = cast(cut(join(splate([(-.2360, .8250), (-.2360, .8385), (-.190, .8440), (-.0750, .8440), (-.0750, .8250)], -.6820, -.6260, 'xz', .005), splate([(-.2300, .7600), (-.2300, .8400), (-.0750, .8400), (-.0750, .7760), (-.0900, .7600)], -.6820, -.6700, 'xz', .003), k=.010),
              splate([(-.300, .7), (-.300, .8345), (-.190, .8395), (-.0780, .8395), (-.0780, .7)], -.6785, -.6295, 'xz', .003), k=.001), .0022, .0004)
du = U(du, [box((x, -.6755, .800), (.0020, .0080, .072)) for x in (-.205, -.165, -.125)])
p2 = [conn((-.4185, y, .8320), (0, 0, 1), (1, 0, 0), .020, .015, .0165) for y in (-.6230, -.6500)]
bs = [(-.2260, -.6320, .8280), (-.0920, -.6550, .8440)]
Q2 = V(0, 0, .02)
put('fuse_box_2', 'Fuse and relay box, side', L_, [(U(b2, l2, du) - cyl(V(*bs[0]) - Q2, V(*bs[0]) + Q2, .0034, n=14) - cyl(bs[0], V(*bs[0]) + Q2, .0092, n=20), 'plastic'), (U([q[0] for q in p2]), 'black'), (U([q[1] for q in p2]), 'loom'), (rbox((-.3360, -.6320, .8550), (.0300, .0240, .0030), .0005), 'white')], ex=(-.20, -.66, 1.00), src='pho',
  fn='A second block of fuses and relays along the driver fender.', note='The owner’s manual drawing shows two engine bay fuse blocks. Traced from the photo.', seats={0: bs, 1: [(-.4185, y, .8485) for y in (-.6230, -.6500)]})

CA = V(-.316, -.238, 0)                                                # axis of the round part of the actuator
dee = [(-.268, -.1870), (-.316, -.1885)] + [(CA[0] - .0495 * math.sin(t), CA[1] + .0495 * math.cos(t)) for t in np.linspace(.1, math.pi - .1, 21)] + [(-.316, -.2875), (-.268, -.2890)]
slope = lambda x: min(.8045, .8045 + (x + .294) * .74)
skin_ = lambda e, z: [(CA[0] + .003 + (x - CA[0] - .003) * (1 - e / .049), CA[1] + (y - CA[1]) * (1 - e / .049), z(x)) for x, y in dee + [(-.294, -.1880), (-.294, -.2880)]]
dome = M.hull_points(np.array(skin_(0, lambda x: .700) + skin_(0, lambda x: slope(x) - .0028) + skin_(.0009, lambda x: slope(x) - .0009) + skin_(.0032, slope)))      # round-fronted cover, its top sloping down toward the front
dome -= U(rbox((-.262, -.290, .7805), (.0480, .0360, .150), .003, 6), rbox((-.262, -.238, .7855), (.020, .018, .018), .002, 6), cyl((-.2822, -.2395, .7845), (-.2540, -.2400, .7900), .0074, n=12))      # flats for the battery cable and the throttle cable's boot
sk_ = U(rbox((-.316, -.238, .6955), (.100, .104, .0200), .003, 8), box((-.316, -.238, .6960), (.1016, .1056, .0030)))
ca = U(dome, sk_, turn([(0, .650), (.034, .650), (.040, .654), (.0465, .655), (.0465, .672), (.049, .674), (.049, .687), (0, .687)], CA, (0, 0, 1), 44),
       [snap_((-.3665, y, .694), (-1, 0, 0), .013, .014) for y in (-.255, -.221)], *[box((CA[0] + .0465 * math.cos(t), CA[1] + .0465 * math.sin(t), .6635), (.0040, .0040, .017), rot('z', math.degrees(t))) for t in np.linspace(0, 2 * math.pi, 17)[:-1]])
c3 = [(-.3575, -.2810, .7055), (-.3575, -.1950, .7055), (-.2765, -.2810, .7055)]
cb = U([M.batch_hull([rbox((x, y, .6845), (.018, .018, .0030), .0012, 6), rbox((CA[0] + (x - CA[0]) * .4, CA[1] + (y - CA[1]) * .4, .6845), (.03, .03, .0030), .0012, 6)]) for x, y, z in c3], [rbox((-.3675, s * .037 + CA[1], .6780), (.0025, .026, .016), .001, 6) for s in (-1, 1)])
cb += ribbon([(-.3180, -.2650, .6845), (-.3180, -.2915, .6845), (-.3180, -.2915, .6060), (-.3180, -.3054, .5880), (-.3180, -.3054, .5740)], QR @ V(1, 0, 0), .0360, .0026)      # leg down to the end of the battery tray
cq = conn((-.2800, -.2020, .8035), (0, 0, 1), (1, 0, 0), .020, .015, .0145)
Q('cruise_actuator', 'Cruise control actuator', [(ca, 'plastic'), (cb, 'rust'), (cq[0], 'black'), (cq[1], 'loom'), (U([turn([(.0073, 0), (.0098, 0), (.0098, .006), (.0086, .010), (.0073, .010)], (-.2730, -.2396, .7863), (1, -.018, .196), 14)]), 'rubber')], (-.32, -.40, .80), fn='Pulls the throttle for you to hold a set speed.',
  note='The black dome and its cables are clear in the photo. Its name is judged from the cables, not confirmed. The leg under it is estimated.', seats={0: c3, 1: [(-.2800, -.2020, .8180)]})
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
tc = [[(.004, -.120, .887), (-.050, -.190, .872), (-.100, -.222, .846), (-.190, -.236, .820), (-.240, -.2400, .795), (-.280, -.2395, .7845)],
      [(.008, -.116, .880), (-.060, -.180, .858), (-.140, -.206, .822), (-.215, -.197, .796), (-.285, -.174, .778), (-.330, -.170, .767), (-.405, -.166, .722), (-.456, -.164, .670), (-.470, -.168, .600), (-.466, -.172, .530)],
      [(-.110, -.200, .790), (-.200, -.193, .777), (-.262, -.172, .769), (-.330, -.158, .757), (-.402, -.154, .716), (-.454, -.152, .664), (-.468, -.155, .600), (-.464, -.159, .530)],
      [(.012, -.098, .894), (.030, -.115, .910), (.085, -.200, .914), (.200, -.300, .895), (.332, -.345, .845)]]
td = V(-.60, -.795, -.06) / np.linalg.norm([.60, .795, .06])            # the way the two throttle cables leave their bracket
tu = V(.798, -.602, 0)
tb0 = V(-.004, -.129, .8835)
FT = np.column_stack([tu, np.cross((0, 0, 1), tu), (0, 0, 1)])
tbk = U(box(tb0 + [0, 0, -.0085], (.034, .0022, .034), FT), box(tb0 + [0, 0, -.0245] + td * [.008, .008, 0], (.056, .0190, .0024), FT)) + U([ext([(0, 0), (.0130, 0), (0, .0130)], -.0011, .0011, 'xz').transform(np.column_stack([np.column_stack([td * [1, 1, 0], np.cross((0, 0, 1), td * [1, 1, 0]), (0, 0, 1)]), tb0 + [0, 0, -.0245] + tu * s * .0155])) for s in (-1, 1)])
tseat = [tb0 + [0, 0, -.0233] + td * [.0085, .0085, 0] + tu * s * .0215 for s in (-1, 1)]
ends = [(V(*tc[0][0]), td), (V(*tc[1][0]), td)]
fer = U([U(cyl(p - d * .006, p + d * .030, .0034, n=10), [cyl(p + d * a, p + d * (a + .0045), .0072, n=6) for a in (.0055, .0130)], cyl(p + d * .024, p + d * .044, .0060, .0050, 12)) for p, d in ends], cyl(V(*tc[3][0]) - V(.012, -.012, .010), V(*tc[3][0]) + V(.0072, -.0068, .0064), .0056, n=12), *bands(tc[1], .0048, (.64, .665), 5, .014, 12, .0009), *bands(tc[2], .0048, (.55, .58), 5, .014, 12, .0009))
Q('throttle_cables', 'Throttle and cruise cables', [(U(cab(tc[0], .0045), cab(tc[1], .0048), cab(tc[2], .0048), cab(tc[3], .0045), bellows(V(-.2820, -.2395, .7845), V(-.2540, -.2400, .7900), .0068, .0052, 3, n=16), turn([(0, 0), (.0150, 0), (.0150, .003), (.0105, .004), (.0105, .008), (.0135, .009), (.0080, .022), (0, .022)], (.3270, -.3433, .8480), (-.93, .31, .33), 20)), 'rubber'),
  (fer, 'steel'), (tbk, 'dark_steel'), (U([rbox(np.array([np.interp(t, np.linspace(0, 1, len(tc[i])), np.array(tc[i])[:, k]) for k in range(3)]) + o, (.010, .024, .015), .002, 4) for i, t, o in ((1, .667, V(-.002, .005, -.003)),)]), 'black')], (-.18, -.32, 1.16), fn='Steel wires in sleeves. One runs from the pedal, one from the cruise control.', note='The three cables beside the engine cover are traced from the photo. Where two of them end is hidden.', seats={0: tseat})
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


hr = [([(.327, .20, .80), (.20, .330, .78), (.13, .310, .825), (.02, .288, .840), (-.045, .2660, .8405)], .0080, (.14, .34), (.06, .45, .78)),
      ([(-.045, .2660, .8405), (-.200, .2660, .8395), (-.250, .250, .8370), (-.262, .165, .838), (-.264, .045, .840), (-.264, -.030, .8475), (-.262, -.072, .8440), (-.259, -.110, .806), (-.250, -.165, .720), (-.255, -.270, .660)], .0075, (.74, .92), (.03, .22, .30, .45, .66)),
      ([(.327, .18, .80), (.182, .27, .76), (.172, .05, .80), (.10, -.150, .757), (-.16, -.240, .690), (-.255, -.270, .660)], .008, (.58, .76), (.10, .24, .40, .83)),
      ([(-.505, -.400, .690), (-.560, -.470, .680), (-.690, -.500, .690), (-.728, -.40, .722), (-.728, .40, .722), (-.690, .50, .690), (-.560, .665, .700)], .0070, (.08, .15), (.05, .18, .34, .50, .66, .92)),
      ([(-.259, -.110, .806), (-.300, -.100, .745), (-.345, -.076, .700), (-.352, -.040, .660)], .0045, None, (.5,)),
      ([(-.262, .165, .838), (-.300, .257, .834), (-.350, .292, .790), (-.395, .300, .722)], .0045, None, (.45,)),
      ([(-.257, -.278, .648), (-.277, -.262, .632), (-.375, -.262, .632), (-.415, -.288, .638), (-.450, -.310, .648), (-.462, -.385, .657), (-.500, -.402, .686)], .0055, None, (.3, .7)),
      ([(-.218, .497, .728), (-.242, .492, .698), (-.262, .512, .678), (-.300, .540, .676), (-.360, .590, .666), (-.422, .642, .658), (-.478, .644, .660), (-.560, .665, .700)], .0045, None, (.3, .6))]
run, tape_, lm = [], [], []
for q, r, c, ts in hr:
    run.append(line(q, r, 7, .0015))
    lm += [loom(q, r, *c)] if c else []
    tape_ += bands(q, r, ts, 4, .012, 7)
plugs = []
trunk = {-1: catmull(np.array(hr[1][0]), 12), 1: catmull(np.array(hr[2][0]), 12)}
for n, y in CYL_Y.items():      # a plug in the mouth of every coil, facing the timing end; its wire comes off the nearest trunk
    s, d = bank_of(n), V(0, 1, 0)
    p, up = bk(s, .3945, 0, y + .0393), V(s * .5, 0, .866)
    t = trunk[s][np.linalg.norm(trunk[s] - (p + d * .030), axis=1).argmin()]
    run.append(pipe([t, (t + p + d * .0125 + up * .018) / 2 + V(0, 0, .003), p + d * .0125 + up * .012, p + d * .0118 + up * .004, p + d * .0085], .0030, 5))
    plugs.append((p, d, .013, .0080, .0095))
plugs += [((-.395, .300, .7170), (.12, 0, 1), .016, .013, .016), ((-.5600, .665, .7000), (0, -.6, .5), .024, .016, .020), ((-.5050, -.400, .690), (-.6, -.7, -.1), .020, .014, .016), ((-.2550, -.2700, .660), (.1, .9, .3), .022, .016, .020), ((.3190, .1980, .8000), (-.8, .8, 0), .030, .022, .018), ((.3190, .1700, .8000), (-.8, .3, 0), .024, .022, .018)]
pg = [conn(p, d, (0, 0, 1), w, t, L, wire=.001)[0] for p, d, w, t, L in plugs]
hseat = [V(*p) + V(*d) / np.linalg.norm(d) * L * .62 + V(0, 0, t / 2) for p, d, w, t, L in plugs]
s1, s2 = strap((.10, -.150, .7570), (-.6, -.65, -.35), .0080, (.5, -.5, 0), .013), strap((-.728, .235, .722), (0, 1, 0), .0070, (1, 0, 0), .013)
bx = rot('z', 30)
Q('harness_engine', 'Engine wiring harness', [(U(run), 'loom'), (U(lm), 'loom'), (U(tape_), 'black'), (U(rbox((-.350, -.034, .645), (.026, .030, .016), .003, 6), rbox((-.352, -.024, .628), (.022, .010, .020), .0025, 6), rbox((-.352, -.044, .628), (.022, .010, .020), .0025, 6), box((-.3645, -.034, .648), (.0030, .012, .014)), rbox((-.350, -.034, .6535), (.0290, .0330, .0045), .0015, 6)), 'orange'),
  (U(pg, rbox((-.206, .487, .742), (.050, .032, .022), .004, 6, R=bx), rbox((-.206, .487, .7535), (.046, .028, .0040), .0015, 6, R=bx), [box(V(-.206, .487, .742) + bx @ V(x, -.0165, 0), (.008, .0024, .014), bx) for x in (-.014, .014)]), 'plastic'), (U(s1[0], s2[0]), 'steel')], (-.10, 0, 1.30), src='est',
  fn='Connects the engine computer to every sensor, coil and injector.', note='The orange plug under the engine cover is traced from the photo. Routing is estimated.', seats={0: hseat + [V(-.206, .487, .7555), V(-.350, -.034, .6558)], 1: [s1[1], s2[1]]})
fl, fm, ft, fp, fs_ = [], [], [], [], []
for s in (-1, 1):
    q = [(.405, s * .700, .660), (.425, s * .745, .600), (.455, s * .785, .540), (.500, s * .792, .490), (.575, s * .7915, .456), (.67, s * .791, .446), (1.5, s * .791, .445), (2.2, s * .788, .445), (2.26, s * .780, .495), (2.34, s * .745, .545), (2.46, s * .745, .552), (2.645, s * .745, .722), (2.79, s * .745, .784), (3.2, s * .745, .790), (3.35, s * .745, .815), (3.705, s * .740, .820)]
    fl.append(line(q, .009, 7, .001))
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
sl = [V(SX(y), y, top_z(SX(y), y) - .0436) for y in np.linspace(-.690, .690, 29)]
foot = thin(catmull([p + V(.0100, 0, -.0095) for p in sl], 3))
put('hood_seal', 'Hood weatherstrip', 'Body', [(U(line(sl, .0085, 12), ribbon(foot, (1, 0, 0), .0200, .0036), ribbon(foot + V(.0085, 0, .0040), (1, 0, 0), .0030, .0080), [cyl(p + V(.0090, 0, -.0165), p + V(.0090, 0, -.0095), .0022, .0040, 7) for p in sl[2::4]]), 'rubber')], ex=(-.40, 0, 1.36), src='pho', fn='Seals the hood against the cowl so engine heat and fumes stay out of the cabin air intake.', note=PHO)
gp = [(.655, .875), (.246, .908), (.0, .934), (-.150, .985), (-.150, .990), (.0, .996), (.30, .990), (.655, .955)]
pads = [V(-.0238, y, z) for y, z in ((.600, .917), (.250, .950), (-.075, .977))]
sheet_ = U(ext(gp, -.022, -.018, 'yz', .004), ext(off(outline(gp), -.0100) - off(outline(gp), -.0145), -.0235, -.021, 'yz'), box((-.012, .10, .993), (.030, .50, .004)), [box((-.0235, y, (np.interp(y, [.0, .246, .655], [.934, .908, .875]) + .990) / 2 - .004), (.0040, .0040, .030)) for y in (.10, .175, .34, .43)], [cyl(p, p + V(.0040, 0, 0), .0105, n=20) for p in pads], ribbon([(-.0200, .6150, .8950), (-.0200, .6150, .8650), (-.0250, .6150, .8591), (-.0400, .6150, .8591)], (0, 1, 0), .0300, .0024))      # its foot stands on the strut tower
lips_ = [(V(0, p[1], .9925), p + V(-.0062, 0, -.0068)) for p in sl[11:22:2]]
sheet_ += U([M.hull_points(np.array([q + V(e, 0, 0) for ab_ in lips_[i:i + 2] for q in ab_ for e in (0, .0020)])) for i in range(len(lips_) - 1)])      # upturned edge that carries the weatherstrip
put('cowl_shield', 'Panel under the cowl', 'Body', [(sheet_ - U([cyl(p - V(.01, 0, 0), p + V(.01, 0, 0), .0032, n=12) for p in pads]), 'panel')], ex=(-.30, .06, 1.18), src='pho', fn='Closes the gap between the engine bay and the cowl on the passenger side.', note=PHO + ' Its foot on the strut tower is estimated.', seats={0: pads})


def nozzle(y):
    """Low hooded jet on a round pad, with its snap-in stem and hose nipple below the skin."""
    c = V(.146, y, top_z(.146, y) - .0005)
    hood = M.batch_hull([rbox(c + V(0, 0, .0015), (.0230, .0140, .0030), .0012, 4), rbox(c + V(-.0040, 0, .0085), (.0120, .0095, .0070), .0024, 4), rbox(c + V(.0050, 0, .0065), (.0060, .0095, .0040), .0014, 4)])
    return U(hood, turn([(0, 0), (.0030, 0), (.0030, .0050), (.0016, .0066), (.0008, .0050), (0, .0050)], c + V(.0030, 0, .0070), (1, 0, .30), 10), cyl(c - [0, 0, .0070], c, .0040, n=8), cyl(c - [0, 0, .0150], c - [0, 0, .0060], .0022, n=8))


put('washer_nozzles', 'Washer nozzles', 'Body', [(U(nozzle(.322), nozzle(-.372)), 'black')], ex=(-.44, 0, 1.86), src='pho', fn='Spray washer fluid onto the glass.', note=PHO)
GX, GY = .232, .035                                                    # output shaft of the wiper gearbox
gear_ = cast(join(scyl((GX, GY, .9975), (GX, GY, 1.0220), .0310, e=.004), sbox((GX, GY + .034, 1.0140), (.044, .036, .026), .006), scyl((GX + .006, GY + .020, 1.0165), (GX + .006, GY + .050, 1.0165), .0225, e=.003), scyl((GX, GY, 1.018), (GX, GY, 1.0300), .0125), *[srod((GX - .010, GY, 1.0005), (GX + .029 * math.cos(a) - .006, GY + .029 * math.sin(a), 1.0005), .0035) for a in (2.4, 3.4, 4.4)], k=.006), .002, .0010)
mcan = turn([(0, 0), (.0215, 0), (.0215, .0030), (.0250, .0040), (.0250, .0560), (.0235, .0600), (.0110, .0615), (.0100, .0665), (0, .0665)], (GX + .006, GY + .0465, 1.0165), (0, 1, 0), 36)
mcan -= U([rbox((GX + .006 + s * .0250, GY + .078, 1.0165), (.0035, .040, .012), .001, 6) for s in (-1, 1)])
PA, PB = V(.210, -.600, 1.0555), V(.158, -.115, 1.0135)                # spindles under the two wiper arms


def spindle(p, d):
    """Die-cast pivot housing with its splined shaft."""
    s = join(scyl(p - [0, 0, .013], p + [0, 0, .010], .0115), scyl(p - [0, 0, .004], p + [0, 0, .0015], .0165), scyl(p + V(*d) * .012 - [0, 0, .004], p + V(*d) * .040 - [0, 0, .004], .0100), k=.006)
    return cast(s, .0018, .0009), U(cyl(p - [0, 0, .0205], p + [0, 0, .0160], .0052, n=16), knurl(cyl(p + [0, 0, .0100], p + [0, 0, .0160], .0056, n=20), p + [0, 0, .010], (0, 0, 1), .0056, .0061, 14, .0006))


ab_ = (PB - PA) / np.linalg.norm(PB - PA)
bm = V(GX - .024, GY - .052, 1.0075)
sa, sb = spindle(PA, ab_), spindle(PB, -ab_)
link = lambda a, b, w=.013: U(M.batch_hull([cyl(p - [0, 0, .0013], p + [0, 0, .0013], w / 2, n=18) for p in (a, b)]))
ja, jb, jc = PA + V(.041, .006, -.0190), PB + V(.040, .012, -.0190), V(GX - .034, GY - .024, 1.0335)      # ball joints on the levers and crank
joint = lambda p, k=1: turn([(0, -.0035), (.0085, -.0035), (.0095, .0010), (.0085, .0050), (.0050, .0075), (0, .0080)], p, (0, 0, k), 18)
rods = U(pipe([jc + [0, 0, .003], jb + [0, 0, .003]], .0048, 10, smooth=False), pipe([jb + [0, 0, -.004], ja + [0, 0, -.004]], .0048, 10, smooth=False), *[M.batch_hull([rbox(p, (.013, .013, .0040), .0015, 6), cyl(p + (q - p) / np.linalg.norm(q - p) * .020 - [0, 0, .002], p + (q - p) / np.linalg.norm(q - p) * .020 + [0, 0, .002], .005, n=10)]) for p, q in ((jc + [0, 0, .003], jb), (jb + [0, 0, .003], jc), (jb - [0, 0, .004], ja), (ja - [0, 0, .004], jb))])
wtab = lambda p, u, h=.0024: (lambda q: M.batch_hull([cyl(q - [0, 0, h], q, .0100, n=20), box(V(*p) - [0, 0, h / 2], (.014, .014, h))]) - cyl(q - [0, 0, .01], q + [0, 0, .01], .0034, n=12))(V(*p) + V(*u))
wt = [(PA + V(-.006, 0, .0015), (-.026, .010, 0)), (PA + V(0, -.004, .0015), (.018, -.026, 0)), (PB + V(-.004, .004, .0015), (-.012, .028, 0)), (bm + V(0, 0, .0095), (-.030, .006, 0))]
wseat = [V(*p) + V(*u) for p, u in wt]
wp = conn((GX + .004, GY - .004 + .038, 1.0265), (0, 0, 1), (-1, 0, 0), .020, .013, .0135, pins=4, wire=.006)
Q('wiper_motor', 'Wiper motor and linkage', [(U(mcan, link(PA + V(0, 0, -.0170), ja + [0, 0, .002], .015), link(PB + V(0, 0, -.0170), jb + [0, 0, .002], .015), link(V(GX, GY, 1.0315), jc - [0, 0, .002], .017)), 'dark_steel'), (U(gear_, sa[0], sb[0], [wtab(p, u) for p, u in wt[:3]]), 'alu_rough'), (U(sa[1], sb[1], rods, nut((GX, GY, 1.0328), (0, 0, 1), .012, .007, .003)), 'steel'),
  (U(pipe([PA + ab_ * .030 - [0, 0, .004], PB - ab_ * .030 - [0, 0, .004]], .0080, 14, smooth=False), pipe([PB - ab_ * .034 - [0, 0, .004], PB - ab_ * .034 + V(.030, .060, -.004), bm, bm + V(.016, .034, -.002)], .0075, 12, 5), wtab(*wt[3]), box(bm + V(-.002, .002, .0060), (.020, .018, .0060))), 'dark_steel'),
  (U([joint(jc + [0, 0, .001]), joint(jb + [0, 0, .001]), joint(ja + [0, 0, -.002], -1), joint(jb + [0, 0, -.002], -1)], wp[0]), 'black'), (wp[1], 'loom')], (-.10, 0, 1.40), src='est', fn='Turns motor rotation into a sweep for both arms.', note='Hidden under the cowl. Position is estimated.', seats={0: wseat, 1: [(GX + .004, GY + .034, 1.0400)]})


def glass_pt(y, z):
    """Point on the windshield at height z (centre line of the fitted skin, swept back toward the sides)."""
    return V(np.interp(z, [1.133, 1.240, 1.372], [.200, .392, .630]) + .205 * y * y, y, z - .010 * y * y)


GN = V(-.485, 0, .874)                                                 # straight out from the glass


def wiper(y0, y1):
    """Arm with its pivot head and spring channel, and a blade: rubber, backing strip, bridge and claws."""
    a = V(.156 + .15 * y0 * y0, y0, 0)
    a[2] = top_z(a[0], y0) + .004
    bl = np.array([glass_pt(y1 - .29 + .58 * t, 1.136 + .014 * t) + V(-.010, 0, .012) for t in np.linspace(0, 1, 9)])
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
Q('wipers', 'Windshield wipers', [(U(wl[0], wr[0]), 'black')], (-.52, 0, 2.02), fn='Sweep the windshield. The rubber edges are a wear item.', note='Pivots at the center and the driver side, as in the photo.', seats={0: [wl[1], wr[1]]})

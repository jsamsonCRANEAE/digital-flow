"""Shared by the engine core modules: a frame on the crank axis and a few small tools. Registers nothing."""
from kit import *
import engine as e

ENG = xf((float(e.XC), float(e.SHIFT[1]), float(e.ZC)))      # origin on the crank axis; y runs from the clutch end (about 0) to the timing end (about .44)
bank_of, A, O = e.bank_of, e.A, e.O                          # rear bank +1 (1-3-5), front bank -1 (2-4-6); A along the bore, O toward the exhaust side
Y = {1: .3348, 3: .2293, 5: .1238, 2: .2982, 4: .1927, 6: .0872}          # cylinders along the crank, in the crank frame: bore pitch 105.5, bank offset 36.6 (NCF209E EG-51)
CY = {n: y + float(e.SHIFT[1]) for n, y in Y.items()}                       # the same in van coordinates
STROKE, ROD, CROWN, DECK = .083, .149, .0308, .2215                       # rod length, pin to crown and deck height scaled from NCF209E EG-52 and RM917E 14-62
JR, CR, RW = .060994 / 2, .052996 / 2, .02082 / 2                         # main journal and crank pin radii, half the rod's width
PSI = e.PSI                                                               # crank pin angles as the engine is drawn


YP = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)       # turns a piece's +z toward the timing end
YN = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # and toward the clutch end


def sit(p=(0, 0, 0), R=None, z=None, x=None):
    """Placement in the crank frame."""
    return ENG @ xf(p, R, z, x)


def bk(b, s, t, y):
    """Point in the crank frame: s up the bore of bank b, t across it toward the exhaust side, y along the crank."""
    return V(0, y, 0) + A(b) * s + O(b) * t


def pin_height(n):
    a = PSI[n] - math.radians(30 * bank_of(n))
    return STROKE / 2 * math.cos(a) + math.sqrt(ROD ** 2 - (STROKE / 2 * math.sin(a)) ** 2)


def split(m, core):
    """The part of m inside core, and the rest: one solid in two finishes."""
    return m ^ core, m - core


def cbore(p0, p1, r, c=.0005, n=32):
    """Cutter for a straight bore from p0 to p1, broken with a small chamfer at both mouths."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    return turn([(0, -.01), (r + c, -.01), (r + c, 0), (r, c), (r, L - c), (r + c, L), (r + c, L + .01), (0, L + .01)], p0, p1 - p0, n)


def wire(R, r, gap, n=48, k=10):
    """Round-wire snap ring about +z, opening toward +x."""
    a = np.linspace(math.radians(gap / 2), 2 * math.pi - math.radians(gap / 2), n)
    return pipe(np.column_stack([R * np.cos(a), R * np.sin(a), 0 * a]), r, k, smooth=False)


def seam(m, w=.0010, h=.0004):
    """Add the thin raised line that casting or forging leaves where the two dies met, here in the plane y = 0."""
    q = place(m, (0, 0, 0), rot('x', 90))
    cs = off(q.slice(0), h).simplify(6e-5)
    return m + place(cs.extrude(w).translate([0, 0, -w / 2]), (0, 0, 0), rot('x', -90))


def half_shell(prof, ro, wall, y, holes=(), groove=None, dy=.0048, n=80):
    """Upper half of a plain bearing about the y axis, with a pressed tang near its parting face at +x. holes: (angle, radius); groove: (half width, depth)."""
    m = turn(prof, (0, 0, 0), (0, 1, 0), n).trim_by_plane([0, 0, 1], .00002)
    m += rbox((ro + .0002, y, .0021), (.0014, dy, .0038), .0004, 6) - cyl((0, -.05, 0), (0, .05, 0), ro - .0007, n=n)
    m -= rbox((ro - wall, y, .0018), (.0012, dy - .0008, .0030), .0004, 6)                                              # dent left on the inside by pressing it out
    if groove:
        w, d = groove
        m -= turn([(0, -w), (ro - wall, -w), (ro - wall + d, -w + d * .6), (ro - wall + d, w - d * .6), (ro - wall, w), (0, w)], (0, 0, 0), (0, 1, 0), n)
    for a, r in holes:
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        m -= cyl(d * (ro - .006), d * (ro + .004), r, n=24)
        m -= cyl(d * (ro - .0006), d * (ro + .0008), r, r + .0014, 24)
    face = cyl((0, -.05, 0), (0, .05, 0), ro - wall + .0004, n=n)
    return [(m - face, 'steel'), (m ^ face, 'machined')]


def shell_profile(ro, wall, w):
    """Section of a plain bearing half: outer radius, wall, width."""
    h = w / 2
    return [(ro - wall, -h + .0005), (ro - wall + .0005, -h), (ro - .0002, -h), (ro, -h + .0002), (ro, h - .0002), (ro - .0002, h), (ro - wall + .0005, h), (ro - wall, h - .0005)]


# ---- front of the block, traced from Toyota's view of the oil pump from behind (RM917E 14-14): x, z in the crank frame ----
FACE = .3926                                                  # joint between block and oil pump
PUMP_10 = [(.0110, .0807), (-.0562, .0646), (-.1044, .0387), (-.1353, 0.), (-.1037, -.0458), (.1025, -.0458)]
PUMP_12 = [(.0694, .0584), (.0969, .0029)]
PUMP_14 = [(.0501, .0406)]
PORT = (-.1243, .0202)                                        # oil passage from the pump into the block, with the O-ring round it
CKS = V(math.cos(math.radians(205)), 0, math.sin(math.radians(205)))      # crank sensor: the way it points away from the crank
CKS_Y, WHEEL = .4130, .0412                                   # its plane, and the radius of the toothed wheel it reads

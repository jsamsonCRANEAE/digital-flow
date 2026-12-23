"""Shared by the engine core modules: a frame on the crank axis and a few small tools. Registers nothing."""
import kit
from kit import *
import engine as e

ENG = xf((float(e.XC), float(e.SHIFT[1]), float(e.ZC)))      # origin on the crank axis; y runs from the clutch end (about 0) to the timing end (about .44)
bank_of, A, O = e.bank_of, e.A, e.O                          # rear bank +1 (1-3-5), front bank -1 (2-4-6); A along the bore, O toward the exhaust side
Y = {1: .3348, 3: .2293, 5: .1238, 2: .2982, 4: .1927, 6: .0872}          # cylinders along the crank, in the crank frame: bore pitch 105.5, bank offset 36.6 (NCF209E EG-51)
CY = {n: y + float(e.SHIFT[1]) for n, y in Y.items()}                       # the same in van coordinates
STROKE, ROD, CROWN, DECK = .083, .149, .0308, .2215                       # rod length, pin to crown and deck height scaled from NCF209E EG-52 and RM917E 14-62
PO = .0012                                                                # the piston pin sits this far off the bore toward the exhaust side (EG-52)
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


def crank_pin(n):
    """Middle of a crank pin in the crank frame, as the engine is drawn."""
    return V(math.sin(PSI[n]) * STROKE / 2, Y[n], math.cos(PSI[n]) * STROKE / 2)


def piston_pin(n):
    """Middle of a piston pin in the crank frame."""
    b, c = bank_of(n), crank_pin(n)
    return bk(b, c @ A(b) + math.sqrt(ROD ** 2 - (c @ O(b) - PO) ** 2), PO, Y[n])


HB = {b: [(t, y + q) for t in (-.0480, .0480) for y, q in ((Y[c[0]], .0517), (Y[c[0]], -.05275), (Y[c[1]], -.05275), (Y[c[2]], -.0517))] for b, c in ((1, (1, 3, 5)), (-1, (2, 4, 6)))}          # eight head bolts per bank, (t across the bank, y): NCF209E EG-49 and EG-50
HEXB = {1: (.0054, .0293), -1: (.0052, .3925)}                  # the recessed bolt of each head: behind on the right one, in front on the left one (RM917E 14-41)
T0, CAMT, CAMS, LEAN = .0028, .0406, .3465, math.radians(11.25)  # the spark plugs and the plane between the two camshafts lie 2.8 mm off the bores toward the exhaust side (EG-50); camshafts either side of it (RM917E 14-41); their height, between .343 on EG-57 and .349 on 14-2, gives the published compression; half the angle between the valves (EG-50)


GLYPH = dict(R=[[(0, 0), (0, 1), (.36, 1), (.55, .9), (.6, .75), (.55, .6), (.36, .5), (0, .5)], [(.3, .5), (.62, 0)]], L=[[(0, 1), (0, 0), (.55, 0)]], T=[[(0, 1), (.7, 1)], [(.35, 1), (.35, 0)]],
             **{'1': [[(.12, .8), (.38, 1), (.38, 0)]], '2': [[(0, .75), (.1, .95), (.3, 1), (.5, .92), (.55, .72), (.4, .45), (0, 0), (.6, 0)]], '3': [[(.05, .92), (.3, 1), (.52, .88), (.52, .65), (.25, .53), (.55, .42), (.58, .18), (.35, 0), (.02, .08)]], '4': [[(.45, 0), (.45, 1), (0, .3), (.62, .3)]],
                'E': [[(.55, 1), (0, 1), (0, 0), (.55, 0)], [(0, .5), (.45, .5)]], 'I': [[(.3, 0), (.3, 1)]], '0': [[(.3 + .28 * math.sin(a), .5 + .5 * math.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)]], '8': [[(.3 + r * math.sin(a), c + r * math.cos(a)) for a in np.linspace(0, 2 * np.pi, 11)] for c, r in ((.75, .23), (.27, .27))]})


def letters(text, h, deep):
    """Foundry letters the drawings show, h high and `deep` thick, standing on z = 0 with their lower left corner at the origin."""
    out, w = [], .085
    for k, c in enumerate(text):
        for line in GLYPH[c]:
            out += [CS.batch_hull([CS.circle(w, 6).translate([x + k * .95, z]) for x, z in ab]) for ab in zip(line, line[1:])]
    return CS.batch_boolean(out, m3.OpType.Add).scale([h, h]).extrude(deep)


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


# ---- how far the front of the real engine stands ahead of the van model (engine.py), along y toward the timing end ----
# Scaled from Toyota's side view of the crankshaft (NCF209E EG-53), whose crank pin spacings come out at 36.6 and 105.4 mm against 36.6 and 105.5 published.
TDY = .0162                                                   # timing belt plane: the sprocket seats on the shoulder at .4270 instead of .4108. Good to about 2 mm
PDY = .0203                                                   # belt grooves of the crank pulley: its hub stands on the sprocket, grooves placed from the pulley section on the same page. Good to about 2.5 mm

# ---- front of the block, traced from Toyota's view of the oil pump from behind (RM917E 14-14): x, z in the crank frame ----
FACE, FRONT = .3990, .3905                                    # joint between block and oil pump, and the floor of the round recess in it, where the front main bearing ends
REAR, BACK = .0200, .0295                                     # joint with the transaxle, and the floor of the recess behind the rear main bearing, where the seal retainer sits
RET6 = [(s * x, z) for x, z in ((.0355, .0615), (.0795, .0157), (.0958, -.0420)) for s in (-1, 1)]        # six bolts and two pins of the rear seal retainer, mean of RM917E 14-13 and 14-62
RET_PAN = [(-.0500, .0248), (.0500, .0248)]                      # x, y of the two pan bolts that go up into the retainer (RM917E 14-9 and 14-15)
RET_PIN = [(s * .0922, .0046) for s in (-1, 1)]
FLATS = rot('y', 90) @ V(math.sin(PSI[1]), 0, math.cos(PSI[1]))      # the two flats that drive the oil pump face this way and the opposite way: square to crank pin 1 (EG-53)
PUMP_10 = [(.0110, .0807), (-.0562, .0646), (-.1044, .0387), (-.1353, 0.), (-.1037, -.0458), (.1025, -.0458)]
PUMP_12 = [(.0690, .0575), (.0971, .0028)]
PUMP_14 = [(.1280, .0925)]                                      # sizes by place: RM1088E 14-23
TENS_B = [(.1508, .1056), (.1322, .0622)]                     # two eyes on the pump's arm that carry the belt tensioner; the lower bolt goes on into the block
PIVOT, PIVOT_Y = (.0501, .0406), .4220                         # boss on the pump for the pivot bolt of the No. 1 idler, and the plane of its face
COVER1 = [(.0391, -.0477), (-.0340, -.0488), (-.0508, .0433)]   # bosses for the lower timing cover
PAN_F = [(.0820, .4430, .008), (-.0814, .4547, .008), (.0022, .4536, .006)]       # x, y, thread of the pan bolts that go up into the pump
STRAIN = [(.0384, .4110), (.0760, .4110)]                      # two studs for the oil strainer
STRAP = (.0200, .2634, -.0628)                                # face of a small boss on main cap 2 where the strainer's strap is bolted: by eye, over the oval hole of the baffle plate
PORT = (-.1243, .0202)                                        # oil passage from the pump into the block, with the O-ring round it
CKS = V(math.cos(math.radians(205)), 0, math.sin(math.radians(205)))      # crank sensor: the way it points away from the crank
CKS_Y, WHEEL = .4130 + TDY, .0412                                   # its plane, and the radius of the toothed wheel it reads


def tap(d, deep, n=8, see=1.7):
    """Light cutter for a tapped hole in a casting: a helical thread in the first `see` turns, as deep as one can look in, and plain below. Mouth at z = 0, going down."""
    p = PITCH.get(round(d * 1000), .0015)
    r, R, rows = d / 2 - .56 * p, d / 2 + .00005, (math.ceil(see) + 2) * 2 + 1
    v = [((R if i % 2 else r) * math.cos(a), (R if i % 2 else r) * math.sin(a), p * (i / 2 - see - 1.5 + j / n)) for i in range(rows) for j, a in enumerate(np.arange(n) * 2 * np.pi / n)]
    at = lambda i, j: i * n + j if j < n else (i + 2) * n + j - n
    f = [t for i in range(rows - 1) for j in range(n) if j < n - 1 or i + 3 <= rows - 1 for a, b, c, e_ in [(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j))] for t in ((a, b, c), (a, c, e_))]
    low = [at(0, j) for j in range(n)] + [n * 2, n]
    k = len(v)
    f += [(k, low[(m + 1) % len(low)], low[m]) for m in range(len(low))]
    f += kit._cap(np.asarray(f), k + 1)
    m = solid(v + [(0, 0, -p * (see + 2.5)), (0, 0, p * 2.6)], f).trim_by_plane([0, 0, 1], -p * see).trim_by_plane([0, 0, -1], -.0003)
    return m + turn([(0, -deep), (r * .985, -deep), (r * .985, -d * .05), (d * .56, .0004), (0, .0004)], n=n)

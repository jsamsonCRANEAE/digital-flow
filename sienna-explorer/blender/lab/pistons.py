"""Pistons with their rings, pins and connecting rods. One set is drawn for each bank: cylinder 1 at the rear, cylinder 2 at the front. The other four are copies.
Shapes are scaled from Toyota's drawings NCF209E EG-52 and RM917E 14-64, 14-65."""
from core import *

WALL, OIL = .00149, .000026                                   # bearing wall (book 1.484-1.496) and half the oil clearance (.038-.066 on diameter)
RB = CR + OIL + WALL                                          # bore of the big end
PR = .087411 / 2                                              # piston, measured 23.2 mm below the crown
BUSH = .011004                                                # small end bush, 22.008 mm for a 22.000 mm pin
N = 80


def _place(n):
    """Frame of cylinder n: origin on the piston pin, +z up the bore, +y toward the timing end. +x is the exhaust side at the rear bank and the intake side at the front bank."""
    z = A(bank_of(n))
    return ENG @ xf(piston_pin(n), np.column_stack([np.cross([0, 1, 0], z), [0, 1, 0], z]))


def _lean(n):
    """The rod's swing about the pin, from hanging straight down the bore to its own crank pin."""
    d = _place(n)[:3, :3].T @ (crank_pin(n) - piston_pin(n))
    return xf(R=rot('y', math.degrees(math.atan2(-d[0], -d[2]))))


for b, side, cyl_, marks in ((1, 'r', (1, 3, 5), 'two marks and the letter R'), (-1, 'f', (2, 4, 6), 'one mark and the letter L')):
    T = _place(cyl_[0])
    asm('pistons_' + side, f'Pistons and rods, {"rear" if b > 0 else "front"} bank', 'Burning gas pushes the piston down; the rod turns that push into rotation of the crankshaft. Each bank has three of these sets.', unit=True,
        places=[_place(n) @ np.linalg.inv(T) for n in cyl_], lean=[T @ _lean(n) @ np.linalg.inv(T) for n in cyl_],
        note=f'Drawn for cylinder {cyl_[0]}. Toyota makes a separate piston for each bank: this one carries {marks}, and marks on piston, rod and cap all face the timing end.')

# ---- piston: drawn about the bore, then moved so that its pin sits at the origin ----
ZT, ZS, ZO = CROWN - .0060, CROWN - .0104, CROWN - .0151       # rings, measured from the crown on Toyota's side view
G = [(ZT, .001245, .0403), (ZS, .001240, .0403), (ZO, .003010, .0398)]      # grooves: middle, height (ring plus Toyota's side clearance), bottom radius
FLAT, BI, WIN = .0236, .0116, .0364                           # the flat front and rear sides, the inner face of the pin bosses, and how far the side windows reach
PH, SR = .0218, .0227                                         # half the pin's length, and where the snap rings sit


def piston(b):
    """b = 1: rear bank, exhaust side toward +x. b = -1: front bank."""
    pin = b * PO                                              # the pin's place across the bore
    rough = join(slathe([(0, CROWN - .0062), (.0480, CROWN - .0062), (.0480, .0360), (0, .0360)]), slathe([(.0362, CROWN - .0166), (.0480, CROWN - .0166), (.0480, .0350), (.0356, .0350)], r=.0006),
                 meet(slathe([(.0406, -.0215), (.0480, -.0215), (.0480, .0165), (.0396, .0165)], r=.0003), sbox((0, 0, 0), (.12, 2 * FLAT, .06), .002), k=.001),
                 [sbox((0, s * (FLAT - .0052), -.0005), (.0800, .0104, .0322), .0010) for s in (-1, 1)], [scyl((pin, s * BI, 0), (pin, s * FLAT, 0), .0160) for s in (-1, 1)], [sbox((0, s * .0165, .0170), (.0200, .0100, .0140), .002) for s in (-1, 1)],
                 [splate([(x * .0240, -.0140), (x * .0240, -.0160), (x * .0350, -.0212), (x * .0400, -.0212), (x * .0400, -.0140)][::x], *sorted((s * .0135, s * FLAT)), 'xz', .0008) for s in (-1, 1) for x in (-1, 1)], k=.0030)
    rough = e.thin(cast(rough, h=.0009, tol=.00012), 6600)
    rough -= U([ext(outline([(pin * f + x * a, z) for f, a, z in ((1, .0146, .0116), (1, .0180, .0080), (1, .0186, -.0005), (1, .0170, -.0085), (1, .0205, -.0128), (0, WIN, -.0128), (0, WIN, .0116))][::x], .0020), *sorted((s * .0180, s * .03)), 'xz') for s in (-1, 1) for x in (-1, 1)])      # side windows
    rough += letters('R' if b > 0 else 'L', .0070, .0030).transform(np.column_stack([[-1, 0, 0], [0, 0, 1], [0, 1, 0], [-.0246, .0154, -.0062]]))      # cast letter in the window at the timing end
    turned = [(0, CROWN - .0509), (PR - .0009, CROWN - .0509), (PR - .0002, CROWN - .0497), (PR, CROWN - .0360), (PR, CROWN - .0232), (PR - .0001, CROWN - .0175)]
    for z, h, r in G[::-1]:
        turned += [(PR - (.0004 if z == ZO else .0008), z - h / 2), (r, z - h / 2), (r, z + h / 2), (PR - .0008, z + h / 2)]
    turned += [(PR - .0006, CROWN - .0007), (PR - .0013, CROWN), (0, CROWN)]
    pocket = lambda t, y, r, x, x0: place(turn([(0, 0), (r - .0007, 0), (r, .0008), (r + .0008, .02), (0, .02)], n=48), V(t * x, y, CROWN + .199 * (x0 - x) - .0007), frame(V(.195 * t, 0, .981))) ^ box((t * (x0 + .025), y, CROWN), (.05, .04, .04))      # a low step at x0, deeper toward the rim
    dimple = lambda r, d, x, y, n: turn([(0, CROWN - d), (r * .80, CROWN - d), (r, CROWN + .0002), (0, CROWN + .0002)], (x, y, 0), n=n)
    m = rough ^ turn(turned, n=N)
    m -= U([cbore((pin, s * .0100, 0), (pin, s * FLAT, 0), .01103, .0006, 48) for s in (-1, 1)], [turn([(.0109, -.00070), (.01180, -.00060), (.01180, .00060), (.0109, .00070)], (pin, s * SR, 0), (0, 1, 0), 48) for s in (-1, 1)],
           [cyl((pin + x, s * (SR - .0012), -.0055), (pin + x, s * .03, -.0055), .0016, n=16) for s in (-1, 1) for x in (-.0101, .0101)],           # half-round notches for prying the snap rings out
           [pocket(*q) for y in (-1, 1) for q in ((-b, y * .0200, .0165, .0168, .0204), (b, y * .0225, .0115, .0209, .0262))],                      # two large pockets for the intake valves, two small ones for the exhaust valves
           dimple(.0073, .0010, 0, 0, 40), [dimple(.0026, .0009, x, .0360, 20) for x in ((-.0040, .0040) if b > 0 else (0,))],
           letters('R' if b > 0 else 'L', .0040, .003).transform(np.column_stack([[-1, 0, 0], [0, -1, 0], [0, 0, 1], [-.0085, .0365, CROWN - .0003]])),
           [cyl(V(math.cos(a) * .034, math.sin(a) * .034, ZO), V(math.cos(a) * .0415, math.sin(a) * .0415, ZO), .0012, n=14) for a in np.radians((0, 20, 38, 142, 160, 180, 200, 218, 322, 340))])      # drains behind the oil ring
    inner = turn([(0, -.03), (PR - .0012, -.03), (PR - .0012, CROWN - .0170), (.0385, CROWN - .0166), (.0385, CROWN - .0016), (0, CROWN - .0016)], n=N) - U([cyl((pin, s * .01, 0), (pin, s * .04, 0), .0121, n=48) for s in (-1, 1)]) + U([box((0, s * .04, -.0050), (.0728, .0360, .0380)) for s in (-1, 1)])
    raw, cutm = split(m, inner)
    coat, cutm = split(cutm, box((0, 0, -.0035), (.1, .0440, .0310)) - cyl((0, 0, -.05), (0, 0, .05), PR - .0004, n=N))
    return [(q.translate([-pin, 0, 0]), t) for q, t in ((raw, 'alu_rough'), (cutm, 'machined'), (coat, 'friction'))]


# ---- rings: each lies on z = 0 of its own frame with the gap toward +x ----
def ring(h, wide, gap, prof):
    return turn(prof(.04375, wide, h), n=N) - box((.04375 - wide / 2, 0, h / 2), (wide * 2, gap, .01))


def expander(waves=44, z=.00095, t=.00022):
    """Spring steel strip folded into square waves, with small ears at the inner edge that push the rails outward. Its ends meet."""
    k, n, m, rows, f = 6, 8, waves * 6 + 1, [], []
    for i in range(m):
        a = math.radians(180.04) + (2 * math.pi - math.radians(.08)) * i / (m - 1)
        w = np.interp((i / k) % 1, [0, .16, .34, .66, .84, 1], [0, 1, 1, -1, -1, 0])
        c, up, dn = (z - t / 2) * w, .00034 * (w > .9), .00034 * (w < -.9)
        rows += [(r * math.cos(a), r * math.sin(a), c + h) for r, h in ((.0407, -t / 2 - dn), (.0411, -t / 2 - dn), (.0411, -t / 2), (.0432, -t / 2), (.0432, t / 2), (.0411, t / 2), (.0411, t / 2 + up), (.0407, t / 2 + up))]
    for i in range(m - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            f += [(a, b, c), (a, c, d)]
    for o, s in ((0, -1), ((m - 1) * n, 1)):
        for a, b, c, d in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
            f += [(o + a, o + b, o + c)[::s], (o + a, o + c, o + d)[::s]]
    q = solid(rows, f)
    return q if q.volume() > 0 else solid(rows, [g[::-1] for g in f])


RH = .0005
top = ring(.0012, .0030, .0003, lambda R, w, h: [(R - w, .0002), (R - w + .0002, 0), (R - .0002, 0), (R, .0002), (R, h - .0002), (R - .0002, h), (R - w + .0002, h), (R - w, h - .0002)])
second = ring(.0012, .0030, .0004, lambda R, w, h: [(R - w, 0), (R - .00068, 0), (R - .00068, .00029), (R, .00029), (R - .00006, h), (R - w, h)])
rail = ring(RH, .00225, .0003, lambda R, w, h: [(R - w, 0), (R - .00015, 0), (R, .00012), (R, h - .00012), (R - .00015, h), (R - w, h)])

# ---- pin and snap rings ----
wpin = turn([(.0062, -PH + .0085), (.0072, -PH + .0004), (.0074, -PH), (.0104, -PH), (.0110, -PH + .0006), (.0110, PH - .0006), (.0104, PH), (.0074, PH), (.0072, PH - .0004), (.0062, PH - .0085)], n=56)

# ---- rod and cap ----
half = lambda pts: [(-x, z) for x, z in pts] + pts[::-1]
q0 = lambda z: z - ROD                                          # height above the crank pin to height from the piston pin
BX, BZ, KY, SH = .0343, .0244, .0072, .0415                     # cap bolts either side of the crank pin, their seat below it, how far the knock pins sit to one side, and half the width over the shoulders
side = [(SH, q0(-.001)), (SH, q0(.0180)), (.0398, q0(.0212)), (.0300, q0(.0290)), (.0235, q0(.0360)), (.0186, q0(.0435)), (.0146, q0(.0510)), (.0110, q0(.0640)), (.0094, q0(.0800)), (.0090, q0(.1050)), (.0092, q0(.1190)), (.0112, q0(.1310)), (.0100, -.0080)]
rodf = join(splate(half(side), -.0086, .0086, 'xz', .0015), scyl((0, -RW - .0008, q0(0)), (0, RW + .0008, q0(0)), .0328, e=.0010), [sbox((s * .0353, 0, q0(.0045)), (.0124, .0190, .0110), .0020) for s in (-1, 1)], scyl((0, -.0102, 0), (0, .0102, 0), .0167, e=.0014), k=.0035)
web = [(.0082, q0(.0345)), (.0125, q0(.0430)), (.0108, q0(.0500)), (.0062, q0(.0640)), (.0046, q0(.0800)), (.0043, q0(.1050)), (.0046, q0(.1200)), (.0057, q0(.1290)), (.0036, q0(.1320))]
rodf = cut(rodf, [splate(half(web), *sorted((s * .0027, s * .0200)), 'xz', .0010) for s in (-1, 1)], k=.0026)
rodf = seam(e.thin(cast(rodf, h=.0009, tol=.00010), 4600))
big = cbore((0, -RW, q0(0)), (0, RW, q0(0)), RB, .0005, 72)
notch = lambda s: box((RB * .995, -.0045 * s, q0(.0021 * s)), (.0030, .0052, .0042))                                    # for the bearing's tang
slab = lambda z0, z1, w, x=.0415: box((0, 0, q0((z0 + z1) / 2)), (2 * x, w, z1 - z0))
rodm = rodf ^ (slab(0, .0215, 2 * RW) + slab(.0215, .20, 2 * RW, .06))
rodm += letters('T8', .0058, .0010).transform(np.column_stack([[0, 0, 1], [1, 0, 0], [0, 1, 0], [-.0029, .0023, q0(.0505)]]))      # the mould mark that faces the timing end
rodm -= U(big, cbore((0, -.0102, 0), (0, .0102, 0), .0123, .0005, 56), turn([(0, .008), (.0015, .008), (.0015, .0150), (.0026, .0164), (.0026, .0180), (0, .0180)], n=20), notch(1), [cyl((s * BX, KY, q0(-.001)), (s * BX, KY, q0(.0066)), .00208, n=20) for s in (-1, 1)],
          rhull([(.0100, RW, q0(.0240)), (.0130, RW, q0(.0310))], .0014, 8),                                              # slot that lets oil spray toward the bore
          [tapped(.009, .0160, .001, 14).rotate([180, 0, 0]).translate([s * BX, 0, q0(.0076)]) + cyl((s * BX, 0, q0(-.001)), (s * BX, 0, q0(.0078)), .0046, n=28) for s in (-1, 1)])
ring_ = lambda z, r: cyl((0, -.05, q0(z)), (0, .05, q0(z)), r, n=72)
raw, cutm = split(rodm, slab(.0004, .1300, 2 * RW - .0007, .0410) + slab(.1300, .20, .0200) - ring_(0, RB + .0006) - ring_(ROD, .0129))
rod = [(raw, 'oiled_dark'), (cutm, 'machined')]
bush = turn([(BUSH + .0002, -.0098), (BUSH, -.0095), (BUSH, .0095), (BUSH + .0002, .0098), (.0120, .0098), (.0123, .0094), (.0123, -.0094), (.0120, -.0098)], n=56) - cyl((.008, 0, 0), (.02, 0, 0), .0015, n=20)
capf = join(scyl((0, -RW - .0008, q0(0)), (0, RW + .0008, q0(0)), .0335, e=.0010), [sbox((s * .0334, 0, q0(-.0110)), (.0162, .0190, .0268), .0018) for s in (-1, 1)],
            splate(half([(.0114, q0(-.0449)), (.0114, q0(-.0390)), (.0200, q0(-.0330)), (.0260, q0(-.0280))]), -.0090, .0090, 'xz', .0014), k=.0030)
capm = seam(e.thin(cast(capf, h=.0009, tol=.00010), 2200)) ^ slab(-.08, 0, 2 * RW)
capm += rbox((0, RW - .0011, q0(-.0400)), (.0090, .0022, .0060), .0007, 6)                                              # the raised pad that must face the timing end
capm -= U(big, notch(-1), [cyl((s * BX, 0, q0(-.04)), (s * BX, 0, q0(.001)), .0047, n=28) for s in (-1, 1)], [cyl((s * BX, 0, q0(-.05)), (s * BX, 0, q0(-BZ)), .0086, n=36) for s in (-1, 1)], [cyl((s * BX, KY, q0(-.0066)), (s * BX, KY, q0(.001)), .00214, n=20) for s in (-1, 1)])
raw, cutm = split(capm, slab(-.08, -.0004, 2 * RW - .0007, .0411) - ring_(0, RB + .0006) - U([cyl((s * BX, 0, q0(-BZ - .0006)), (s * BX, 0, q0(-BZ + z)), r, n=36) for s in (-1, 1) for z, r in ((.0004, .0087), (.02, .0050))]))
cap = [(raw, 'oiled_dark'), (cutm, 'machined')]
dowel = turn([(0, -.0062), (.0015, -.0062), (.0021, -.0055), (.0021, .0055), (.0015, .0062), (0, .0062)], n=20)
bolt = screwbolt(.009, .0455, .001, .0125, '12pt', af=.0118, h=.0088, waist=.00725, n=16) + turn([(0, -.0060), (.0045, -.0060), (.0045, .0004), (0, .0004)], n=28)


def fill(a, x, n1):
    """Register one bank. x: ending of the piece names, n1: the cylinder it is drawn for."""
    T = _place(n1)
    U1 = lambda p=(0, 0, 0), R=None, z=None, q=None: T @ xf(p, R, z, q)
    BORE_X = PO if x else -PO                                    # the bore's axis, where the rings sit, seen from the pin
    D = lambda *v: tuple(T[:3, :3] @ V(*v))
    ids = lambda s: ' '.join(i + x for i in s.split())

    def part(id, name, geo, mat=None, book=None, fits='', flex='', **k):
        geo = geo if isinstance(geo, list) else [(geo, mat)]
        L(id + x, name, a, **(dict(same=id) if x and id != 'piston' else dict(geo=geo)), book='pistons/' + (book or id), fits=ids(fits), flex=ids(flex), src=k.pop('src', 'der'), **k)

    part('piston', f'Piston, {"front" if x else "rear"} bank', piston(-1 if x else 1), book='piston_lh' if x else 'piston_rh', at=U1(), out=0., fn='Takes the push of the burning mixture. Its rings seal it to the cylinder.',
         note='Diameter 87.41 mm, measured 23.2 mm below the crown, and the side clearance of each ring in its groove (0.045, 0.040 and 0.07 mm) are Toyota’s service sizes. Heights, valve pockets, marks, letters, side windows, groove depth and the 1.2 mm pin offset are scaled from Toyota’s drawings'
              + (', which show the rear bank piston from the side and this one only from above.' if x else '.') + ' The underside, pocket depth and crown thickness are by eye.')
    k = dict(fits='piston', flex='piston')
    part('ring_top', 'Top compression ring', top, 'steel', at=U1((BORE_X, 0, ZT - .0006), rot('z', 135)), out=D(0, 0, .0720), **k,
         fn='Holds back the burning gas.', note='End gap 0.30 mm (book 0.25 to 0.35) and side clearance 0.045 mm in the groove (book 0.02 to 0.07) are Toyota’s, and so is the plain section with four small round corners. Height 1.2 mm is from a parts listing and scales the same on Toyota’s drawing; depth is by eye.')
    part('ring_second', 'Second compression ring', second, 'oiled_dark', at=U1((BORE_X, 0, ZS - .0006), rot('z', 45)), out=D(0, 0, .0630), **k,
         fn='Scrapes oil down and catches gas that gets past the top ring.', note='End gap 0.40 mm (book 0.35 to 0.45) and side clearance 0.040 mm (book 0.02 to 0.06) are Toyota’s. The step under the outer edge is scaled from Toyota’s section. Height 1.2 mm is from a parts listing; depth is by eye.')
    part('oil_rail', 'Oil ring side rail', rail, 'chrome', at=[U1((BORE_X, 0, ZO + .00147 - RH), rot('z', 180)), U1((BORE_X, 0, ZO - .00147))], out=[D(0, 0, .0550), D(0, 0, .0390)], **k,
         fn='Two thin steel blades wipe oil off the cylinder wall.', note='End gap 0.30 mm (book 0.15 to 0.40) and 0.07 mm side clearance for the whole oil ring (book 0.03 to 0.11) are Toyota’s. Thickness 0.5 mm is by eye.')
    part('oil_expander', 'Oil ring expander', EXP, 'steel', at=U1((BORE_X, 0, ZO), rot('z', 270)), out=D(0, 0, .0470), src='est', **k, fn='A crimped spring between the two rails. It presses them against the cylinder wall and lets oil drain through.',
         note='Toyota lists it as the oil ring between two side rails; its wave count and strip thickness are by eye.')
    part('piston_pin', 'Piston pin', wpin, 'machined', book='pin', at=U1(R=YP), out=.0750, fits='piston rod_bush', fn='The hinge between piston and rod.', note='Diameter 22.0 mm (book 21.997 to 22.006). Length and the tapered bore are by eye.')
    part('pin_snap_ring', 'Piston pin snap ring', WIRE, 'steel', book='snap_ring', at=[U1((0, SR, 0), YP @ rot('z', 60)), U1((0, -SR, 0), YN @ rot('z', 75))], out=[.0880, .0350], fits='piston piston_pin', flex='piston', src='est',
         fn='Keeps the pin from sliding out against the cylinder wall.', note='Wire thickness by eye. The gap is turned away from the notches in the piston, as the book asks.')
    k = dict(lean=True)
    part('rod', 'Connecting rod', rod, at=U1(), out=D(0, 0, -.0520), fits='rod_bush rod_dowel', **k, fn='Links the piston to the crankshaft.',
         note='Outline, the 83 mm width over the bolts and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 1.5 mm. Its bore follows from the crank pin, the oil film and the bearing walls, all Toyota’s. No page gives the 20.8 mm width of the big end; it is worked out from the crank pin and the side clearance (0.15 to 0.30 mm).')
    part('rod_bush', 'Small end bush', bush, 'brass', book='bush', at=U1(R=YP), out=D(0, .0400, -.0520), via=[D(0, 0, -.0520)], fits='rod', **k, fn='Bronze sleeve the piston pin turns in.', note='Bore 22.008 mm (book 22.005 to 22.014), with its oil hole lined up with the one in the rod. Length and wall thickness are by eye.')
    part('rod_cap', 'Connecting rod cap', cap, at=U1(), out=D(0, 0, -.1290), fits='rod_dowel', **k, fn='Lower half of the big end. It is machined together with its own rod and never swapped.',
         note='Outline and the seats of the bolts are scaled from Toyota’s section drawing. The raised pad on one face must point to the timing end. Width along the crank is worked out, as for the rod.')
    part('rod_dowel', 'Rod cap knock pin', dowel, 'machined', at=[U1((s * BX, KY, q0(0))) for s in (-1, 1)], out=D(0, 0, -.0640), fits='rod rod_cap', **k, fn='Stops the cap from shifting on the rod.', note='Two per rod. Size and place are scaled from Toyota’s section drawing; how far they sit to one side is by eye.')
    part('rod_bearing_upper', 'Rod bearing, upper half', SHELL_, at=U1((0, 0, q0(0))), out=D(0, 0, -.0850), fits='rod', **k, fn='Thin aluminum-faced shell. An oil film keeps it from touching the crank pin.',
         note='Wall thickness 1.49 mm is Toyota’s (four sizes, 1.484 to 1.496). It has no groove. Width is by eye.')
    L('rod_bearing_lower' + x, 'Rod bearing, lower half', a, same='rod_bearing_upper', book='pistons/rod_bearing_lower', at=U1((0, 0, q0(0)), rot('x', 180)), out=D(0, 0, -.0930), fits='rod_cap' + x, src='der', **k, fn='The same shell as the upper half, seated in the cap.', note='Wall thickness 1.49 mm is Toyota’s. Width is by eye.')
    part('rod_bolt', 'Rod cap bolt', bolt, 'dark_steel', at=[U1((s * BX, 0, q0(-BZ)), z=(0, 0, -1), q=(1, 0, 0)) for s in (-1, 1)], out=.1720, thread=(.009, .001, .0120), fits='rod', **k,
         fn='Stretches slightly when tightened, which keeps the clamp force even.', note='The narrow part is 7.25 mm (book 7.2 to 7.3, limit 7.0). Length, twelve-point head and the 12 mm of thread are scaled from Toyota’s section drawing (NCF209E EG-52, good to about 1.5 mm); no page prints them. The 1.0 mm pitch is by eye.')

    s = lambda p, *q, **k: step(a, [(i + x) if isinstance(i, str) else (i[0] + x, i[1]) for i in ([p] if isinstance(p, str) else p)], *q, **k)
    s('rod_bolt', 'Undo the two cap bolts a little at a time.', back='Oil the threads and under the heads, tighten both evenly, then mark them and turn each another quarter turn.', tool='Twelve-point socket, torque wrench', torque=(25, 'then 90 degrees more'), care='Measure the narrow part of each bolt. Below 7.0 mm it must be replaced.', src='RM917E 14-48, 14-55')
    s(['rod_cap', 'rod_bearing_lower'], 'Pull off the cap together with the lower bearing half. The two small knock pins stay in the rod.', back='Fit the cap to its own rod, with the raised pad toward the timing end.', care='Rod and cap are a matched pair.', src='RM917E 14-48, 14-65; NCF209E EG-52')
    s('rod_bearing_upper', 'Slide the upper bearing half out of the rod.', back='Clean and dry the back of the shell, line up its tang with the notch and press it in. Oil only the running face.', src='RM917E 14-65')
    s('ring_top', 'Spread the top ring just enough to lift it over the crown.', back='Fit the top ring last, code mark up, with its gap placed as Toyota shows.', tool='Ring expander', src='RM917E 14-49, 14-64, 14-65')
    s('ring_second', 'Spread the second ring and lift it off the same way.', back='Fit the second ring with its code mark up.', tool='Ring expander', src='RM917E 14-49, 14-64, 14-65')
    s([('oil_rail', [0]), 'oil_expander', ('oil_rail', [1])], 'Bend the upper rail, the expander and the lower rail out of the groove by hand and wind them off.', back='Fit the expander, then the two rails, by hand. Keep the three gaps apart.', apart=True, src='RM917E 14-49, 14-64, 14-65')
    s('pin_snap_ring', 'Pry both snap rings out at the notch; they squeeze smaller as they leave the groove.', back='Fit new snap rings with their gaps away from the notch: one before the pin goes in, the other after it.', tool='Small screwdriver', care='They fly. Cover them with a finger.', src='RM917E 14-49, 14-63, 14-64')
    s('piston_pin', 'Warm the piston to about 80 °C and tap the pin out.', back='Warm the piston to about 80 °C, line up the front marks, oil the pin and push it in by thumb against the first snap ring.', tool='Brass bar, plastic hammer', care='Piston and pin are a matched set.', src='RM917E 14-50, 14-64')
    s(['rod', 'rod_bush', 'rod_dowel'], 'Lift the rod out of the piston. Press the bush out of its small end only if it is worn.', back='Line up the oil holes of a new bush, press it in and hone it to 0.005 to 0.011 mm clearance on the pin. Put the rod in the piston with both front marks toward the timing end.', tool='Press', src='RM917E 14-54')
    s('piston', 'The piston is bare. Clean the ring grooves and measure it.', back='Start with a clean piston.', src='RM917E 14-52')


EXP, WIRE, SHELL_ = expander(), wire(.01120, .00058, 42), half_shell(shell_profile(RB, WALL, .0176), RB, WALL, -.0045)
fill('pistons_r', '', 1)
fill('pistons_f', '_f', 2)

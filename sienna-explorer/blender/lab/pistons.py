"""One piston with its rings, pin and connecting rod, in cylinder 1. The other five are copies."""
from core import *

WALL, OIL = .00149, .000026                                   # bearing wall (book 1.484-1.496) and half the oil clearance (.038-.066 on diameter)
RB = CR + OIL + WALL                                          # bore of the big end, 56.0 mm
PR = .087411 / 2                                              # piston, measured 23.2 mm below the crown
HR = .0112                                                    # small end bush, before its lining
N = 80


def _place(n):
    b = bank_of(n)
    return ENG @ xf(bk(b, pin_height(n), 0, Y[n]), np.column_stack([O(b), np.cross(A(b), O(b)), A(b)]))


def _tilt(n):
    b = bank_of(n)
    d = V(math.sin(PSI[n]), 0, math.cos(PSI[n])) * STROKE / 2 - A(b) * pin_height(n)
    return math.atan2(-d @ O(b), -d @ A(b))


TILT = {n: _tilt(n) for n in range(1, 7)}                      # how far each rod leans about the pin (radians about the unit's +y) at the crank position the engine is drawn in. The copies are drawn straight.
T1 = _place(1)
asm('pistons', 'Piston and connecting rod', 'Burning gas pushes the piston down; the rod turns that push into rotation of the crankshaft. The engine has six of these sets.', unit=True,
    places=[_place(n) @ np.linalg.inv(T1) for n in range(1, 7)],
    note='Drawn for cylinder 1, in the rear bank. Pistons for the front bank carry one front mark instead of two, and their larger valve pockets lie the other way round from the mark.')
U1 = lambda p=(0, 0, 0), R=None, z=None, x=None: T1 @ xf(p, R, z, x)      # the unit's frame: origin on the piston pin, +z up the bore, +y toward the timing end
D = lambda *v: tuple(T1[:3, :3] @ V(*v))

# ---- piston ----
ZT, ZS, ZO = CROWN - .0060, CROWN - .0104, CROWN - .0151       # rings, measured from the crown on Toyota's side view
G = [(ZT, .001245, .0392), (ZS, .001240, .0390), (ZO, .003010, .0398)]      # grooves: middle, height (ring plus Toyota's side clearance), bottom radius
FLAT, BI = .0252, .0116                                       # the flat front and rear sides, and the inner face of the pin bosses
walls = cut(join([sbox((0, s * .0200, -.0005), (.0800, 2 * (FLAT - .0200), .0322), .0010) for s in (-1, 1)], k=0),
            [splate([(x * .0150, .0116), (x * .0180, .0080), (x * .0186, -.0005), (x * .0170, -.0085), (x * .0215, -.0128), (x * .0352, -.0128), (x * .0352, .0116)][::x], *sorted((s * .0190, s * .03)), 'xz', .0004) for s in (-1, 1) for x in (-1, 1)], k=.0022)
rough = join(slathe([(0, CROWN - .0062), (.0480, CROWN - .0062), (.0480, .0360), (0, .0360)]), slathe([(.0362, CROWN - .0166), (.0480, CROWN - .0166), (.0480, .0350), (.0356, .0350)], r=.0006),
             meet(slathe([(.0406, -.0215), (.0480, -.0215), (.0480, .0165), (.0396, .0165)], r=.0003), sbox((0, 0, 0), (.12, 2 * FLAT, .06), .002), k=.001),
             walls, [scyl((0, s * BI, 0), (0, s * FLAT, 0), .0160) for s in (-1, 1)], [sbox((0, s * .0170, .0170), (.0200, .0100, .0140), .002) for s in (-1, 1)], k=.0034)
rough = e.thin(cast(rough, h=.0009, tol=.00012), 7000)
turned = [(0, CROWN - .0509), (PR - .0009, CROWN - .0509), (PR - .0002, CROWN - .0497), (PR, CROWN - .0360), (PR, CROWN - .0232), (PR - .0001, CROWN - .0175)]
for z, h, r in G[::-1]:
    a, c = z - h / 2, z + h / 2
    turned += [(PR - (.0004 if z == ZO else .0008), a), (r, a), (r, c), (PR - .0008, c)]
turned += [(PR - .0006, CROWN - .0007), (PR - .0013, CROWN), (0, CROWN)]
pocket = lambda t, y, r, x, x0: place(turn([(0, 0), (r - .0012, 0), (r - .0003, .0003), (r, .0012), (r + .0008, .02), (0, .02)], n=48), V(t * x, y * .0178, CROWN + .199 * (x0 - x) - .0007), frame(V(.195 * t, 0, .981))) ^ box((t * (x0 + .025), y * .0178, CROWN), (.05, .04, .04))      # a low step at x0, deeper toward the rim
dimple = lambda r, d, x, y, n: turn([(0, CROWN - d), (r * .80, CROWN - d), (r, CROWN + .0002), (0, CROWN + .0002)], (x, y, 0), n=n)
PH, SR = .0232, .0241                                         # half the pin's length, and where the snap rings sit
pist = rough ^ turn(turned, n=N)
pist -= U([cbore((0, s * .0100, 0), (0, s * FLAT, 0), .01103, .0006, 48) for s in (-1, 1)], [turn([(.0109, -.00070), (.01180, -.00060), (.01180, .00060), (.0109, .00070)], (0, s * SR, 0), (0, 1, 0), 48) for s in (-1, 1)],
          [cyl((x, s * (SR - .0012), -.0055), (x, s * .03, -.0055), .0016, n=16) for s in (-1, 1) for x in (-.0101, .0101)],           # half-round notches for prying the snap rings out
          [pocket(q[0], y, *q[1:]) for q in ((-1, .0168, .0165, .0204), (1, .0143, .0185, .0260)) for y in (-1, 1)], dimple(.0073, .0010, 0, 0, 40), [dimple(.0026, .0009, x, .0360, 20) for x in (-.0040, .0040)],
          [cyl(V(math.cos(a) * .034, math.sin(a) * .034, ZO), V(math.cos(a) * .0415, math.sin(a) * .0415, ZO), .0012, n=14) for a in np.radians((0, 20, 38, 142, 160, 180, 200, 218, 322, 340))])      # drains behind the oil ring
inner = turn([(0, -.03), (PR - .0012, -.03), (PR - .0012, CROWN - .0170), (.0385, CROWN - .0166), (.0385, CROWN - .0016), (0, CROWN - .0016)], n=N) - U([cyl((0, s * .01, 0), (0, s * .04, 0), .0121, n=48) for s in (-1, 1)]) + U([box((0, s * .04, -.0050), (.0710, .0320, .0380)) for s in (-1, 1)])
raw, cutm = split(pist, inner)
panel = box((0, 0, -.0035), (.1, .0440, .0310)) - cyl((0, 0, -.05), (0, 0, .05), PR - .0004, n=N)
coat, cutm = split(cutm, panel)
L('piston', 'Piston', 'pistons', [(raw, 'alu_rough'), (cutm, 'machined'), (coat, 'friction')], at=U1(), out=0., book='pistons/piston_rh', src='der', fn='Takes the push of the burning mixture. Its rings seal it to the cylinder.',
  note='Diameter 87.41 mm, measured 23.2 mm below the crown, and the side clearance of each ring in its groove (0.045, 0.040 and 0.07 mm) are Toyota’s service sizes. Heights, valve pockets, front marks, side windows and the coated skirt panels are scaled from Toyota’s own drawing. The underside is by eye. A pin offset of about 1 mm is not drawn.')


# ---- rings: each lies on z = 0 of its own frame with the gap toward +x ----
def ring(id, name, z, h, wide, gap, prof, up, ang, mat, **k):
    m = turn(prof(.04375, wide, h), n=N) - box((.04375 - wide / 2, 0, h / 2), (wide * 2, gap, .01))
    L(id, name, 'pistons', [(m, mat)], at=U1((0, 0, z - h / 2), rot('z', ang)), out=D(0, 0, up), fits='piston', flex='piston', src='der', **k)


ring('ring_top', 'Top compression ring', ZT, .0012, .0031, .0003, lambda R, w, h: [(R - w, 0), (R - .0002, 0), (R, .00028), (R, h - .00028), (R - .0002, h), (R - w + .0004, h), (R - w, h - .0004)], .0720, 135, 'steel',
     fn='Holds back the burning gas.', note='End gap 0.30 mm (book 0.25 to 0.35) and side clearance 0.045 mm in the groove (book 0.02 to 0.07) are Toyota’s. Height 1.2 mm is from a parts listing and scales the same on Toyota’s drawing; depth is by eye. The bevel inside the upper edge follows Toyota’s section.')
ring('ring_second', 'Second compression ring', ZS, .0012, .0034, .0004, lambda R, w, h: [(R - w, 0), (R - .0011, 0), (R - .0011, .0004), (R, .0004), (R - .00006, h), (R - w, h)], .0630, 45, 'oiled_dark',
     fn='Scrapes oil down and catches gas that gets past the top ring.', note='End gap 0.40 mm (book 0.35 to 0.45) and side clearance 0.040 mm (book 0.02 to 0.06) are Toyota’s. The step under the outer edge follows Toyota’s section. Height 1.2 mm is from a parts listing; depth is by eye.')
RH = .0005
rail = turn([(.0415, 0), (.0436, 0), (.04375, .00012), (.04375, RH - .00012), (.0436, RH), (.0415, RH)], n=N) - box((.0426, 0, 0), (.004, .0003, .01))
L('oil_rail', 'Oil ring side rail', 'pistons', [(rail, 'chrome')], at=[U1((0, 0, ZO + .00147 - RH), rot('z', 180)), U1((0, 0, ZO - .00147))], out=[D(0, 0, .0550), D(0, 0, .0390)], fits='piston', flex='piston', src='der',
  fn='Two thin steel blades wipe oil off the cylinder wall.', note='End gap 0.30 mm (book 0.15 to 0.40) and 0.07 mm side clearance for the whole oil ring (book 0.03 to 0.11) are Toyota’s. Thickness 0.5 mm is by eye.')


def expander(waves=44, z=.00095, t=.00022):
    """Spring steel strip folded into square waves, with small ears at the inner edge that push the rails outward."""
    k, n, m, rows, f = 6, 8, waves * 6 + 1, [], []
    for i in range(m):
        a = math.radians(181.2) + (2 * math.pi - math.radians(2.4)) * i / (m - 1)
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


L('oil_expander', 'Oil ring expander', 'pistons', [(expander(), 'steel')], at=U1((0, 0, ZO), rot('z', 270)), out=D(0, 0, .0470), fits='piston', flex='piston', src='est', fn='A crimped spring between the two rails. It presses them against the cylinder wall and lets oil drain through.',
  note='Toyota lists it as the oil ring between two side rails; its wave count and strip thickness are by eye.')

# ---- pin and snap rings ----
wpin = turn([(.0062, -PH + .0085), (.0072, -PH + .0004), (.0074, -PH), (.0104, -PH), (.0110, -PH + .0006), (.0110, PH - .0006), (.0104, PH), (.0074, PH), (.0072, PH - .0004), (.0062, PH - .0085)], n=56)
L('piston_pin', 'Piston pin', 'pistons', [(wpin, 'machined')], at=U1(R=YP), out=.0750, fits='piston rod_bush', book='pistons/pin', src='der', fn='The hinge between piston and rod.', note='Diameter 22.0 mm (book 21.997 to 22.006). Length and the tapered bore are by eye.')
L('pin_snap_ring', 'Piston pin snap ring', 'pistons', [(wire(.01120, .00058, 42), 'steel')], at=[U1((0, SR, 0), YP @ rot('z', 60)), U1((0, -SR, 0), YN @ rot('z', 75))], out=[.0880, .0350], fits='piston piston_pin', flex='piston', book='pistons/snap_ring', src='est',
  fn='Keeps the pin from sliding out against the cylinder wall.', note='Wire thickness by eye. The gap is turned away from the notches in the piston, as the book asks.')

# ---- rod and cap: shapes scaled from Toyota's section drawing ----
half = lambda pts: [(-x, z) for x, z in pts] + pts[::-1]
q0 = lambda z: z - ROD                                          # height above the crank pin to height from the piston pin
BX, BZ, KY = .0343, .0244, .0072                                # cap bolts either side of the crank pin, their seat below it, and how far the knock pins sit to one side
side = [(.0425, q0(-.001)), (.0425, q0(.0180)), (.0404, q0(.0215)), (.0300, q0(.0290)), (.0235, q0(.0360)), (.0186, q0(.0435)), (.0146, q0(.0510)), (.0110, q0(.0640)), (.0094, q0(.0800)), (.0090, q0(.1050)), (.0092, q0(.1190)), (.0112, q0(.1310)), (.0100, -.0080)]
rodf = join(splate(half(side), -.0086, .0086, 'xz', .0015), scyl((0, -RW - .0008, q0(0)), (0, RW + .0008, q0(0)), .0328, e=.0010), [sbox((s * .0360, 0, q0(.0045)), (.0130, .0190, .0110), .0020) for s in (-1, 1)], scyl((0, -.0102, 0), (0, .0102, 0), .0168, e=.0014), sbox((0, 0, .0152), (.0090, .0150, .0060), .0018), k=.0035)
web = [(.0082, q0(.0345)), (.0125, q0(.0430)), (.0108, q0(.0500)), (.0062, q0(.0640)), (.0046, q0(.0800)), (.0043, q0(.1050)), (.0046, q0(.1200)), (.0057, q0(.1290)), (.0036, q0(.1320))]
rodf = cut(rodf, [splate(half(web), *sorted((s * .0027, s * .0200)), 'xz', .0010) for s in (-1, 1)], k=.0026)
rodf = seam(e.thin(cast(rodf, h=.0009, tol=.00010), 5200))
big = cbore((0, -RW, q0(0)), (0, RW, q0(0)), RB, .0005, 72)
notch = lambda s: box((RB * .995, -.0045 * s, q0(.0021 * s)), (.0030, .0052, .0042))                                    # for the bearing's tang
slab = lambda z0, z1, w: box((0, 0, q0((z0 + z1) / 2)), (.12, w, z1 - z0))
rodm = (rodf + U([rbox((0, .0028, q0(z)), (w, .0010, .0016), .0004, 6) for z, w in ((.0530, .0060), (.0565, .0026), (.0600, .0060))])) ^ slab(0, .20, 2 * RW)      # with raised mould marks on the side that faces the timing end
rodm -= U(big, cbore((0, -.0102, 0), (0, .0102, 0), .0123, .0005, 56), turn([(0, .008), (.0015, .008), (.0015, .0155), (.0032, .0178), (0, .0178)], n=20), notch(1), [cyl((s * BX, KY, q0(-.001)), (s * BX, KY, q0(.0066)), .00212, n=20) for s in (-1, 1)],
          rhull([(-.0100, RW, q0(.0240)), (-.0130, RW, q0(.0310))], .0014, 8),                                              # slot that lets oil spray toward the bore
          [tapped(.009, .0225, .001, 14).translate([s * BX, 0, q0(.0003)]) + cyl((s * BX, 0, q0(-.001)), (s * BX, 0, q0(.0078)), .0046, n=28) for s in (-1, 1)])
ring_ = lambda z, r: cyl((0, -.05, q0(z)), (0, .05, q0(z)), r, n=72)
raw, cutm = split(rodm, slab(.0004, .1300, 2 * RW - .0007) + slab(.1300, .20, .0200) - ring_(0, RB + .0006) - ring_(ROD, .0129))
L('rod', 'Connecting rod', 'pistons', [(raw, 'oiled_dark'), (cutm, 'machined')], at=U1(), out=D(0, 0, -.0520), fits='rod_bush rod_dowel', src='der', fn='Links the piston to the crankshaft.',
  note='Big end width 20.8 mm, its 56 mm bore, the oil hole at the top and the way the bolts screw up into it are Toyota’s. Outline and the length of 149 mm between centers are scaled from Toyota’s section drawing, good to about 2 mm.')
bush = turn([(HR, -.0098), (HR - .0002, -.0092), (HR - .0002, .0092), (HR, .0098), (.0120, .0098), (.0123, .0094), (.0123, -.0094), (.0120, -.0098)], n=56) - cyl((.008, 0, 0), (.02, 0, 0), .0015, n=20)
L('rod_bush', 'Small end bush', 'pistons', [(bush, 'brass')], at=U1(R=YP), out=D(0, .0400, -.0520), via=[D(0, 0, -.0520)], fits='rod', book='pistons/bush', src='der', fn='Bronze sleeve the piston pin turns in.', note='Bore 22.01 mm (book 22.005 to 22.014), with its oil hole lined up with the one in the rod. Wall thickness is by eye.')
capf = join(scyl((0, -RW - .0008, q0(0)), (0, RW + .0008, q0(0)), .0335, e=.0010), [sbox((s * .0340, 0, q0(-.0110)), (.0170, .0190, .0268), .0018) for s in (-1, 1)],
            splate(half([(.0114, q0(-.0454)), (.0114, q0(-.0390)), (.0200, q0(-.0330)), (.0260, q0(-.0280))]), -.0090, .0090, 'xz', .0014), k=.0030)
capm = seam(e.thin(cast(capf, h=.0009, tol=.00010), 2400)) ^ slab(-.08, 0, 2 * RW)
capm += rbox((0, RW + .0002, q0(-.0395)), (.0090, .0022, .0060), .0007, 6)                                              # the raised pad that must face the timing end
capm -= U(big, notch(-1), [cyl((s * BX, 0, q0(-.04)), (s * BX, 0, q0(.001)), .0047, n=28) for s in (-1, 1)], [cyl((s * BX, 0, q0(-.05)), (s * BX, 0, q0(-BZ)), .0086, n=36) for s in (-1, 1)], [cyl((s * BX, KY, q0(-.0066)), (s * BX, KY, q0(.001)), .00212, n=20) for s in (-1, 1)])
raw, cutm = split(capm, slab(-.08, -.0004, 2 * RW - .0007) - ring_(0, RB + .0006) - U([cyl((s * BX, 0, q0(-BZ - .0006)), (s * BX, 0, q0(-BZ + z)), r, n=36) for s in (-1, 1) for z, r in ((.0004, .0087), (.02, .0050))]))
L('rod_cap', 'Connecting rod cap', 'pistons', [(raw, 'oiled_dark'), (cutm, 'machined')], at=U1(), out=D(0, 0, -.1290), fits='rod_dowel', src='der', fn='Lower half of the big end. It is machined together with its own rod and never swapped.',
  note='Width and bore are Toyota’s; the outline is scaled from its section drawing, and the raised pad on one face must point to the timing end.')
L('rod_dowel', 'Rod cap knock pin', 'pistons', [(turn([(0, -.0062), (.0015, -.0062), (.0021, -.0055), (.0021, .0055), (.0015, .0062), (0, .0062)], n=20), 'machined')], at=[U1((s * BX, KY, q0(0))) for s in (-1, 1)], out=D(0, 0, -.1160), fits='rod rod_cap', src='der',
  fn='Stops the cap from shifting on the rod.', note='Two per rod. Size and place are scaled from Toyota’s section drawing.')
SB = shell_profile(RB, WALL, .0176)


L('rod_bearing_upper', 'Rod bearing, upper half', 'pistons', half_shell(SB, RB, WALL, -.0045), at=U1((0, 0, q0(0))), out=D(0, 0, -.0850), fits='rod', src='der', fn='Thin aluminum-faced shell. An oil film keeps it from touching the crank pin.',
  note='Wall thickness 1.49 mm is Toyota’s (four sizes, 1.484 to 1.496). It has no groove. Width is by eye.')
L('rod_bearing_lower', 'Rod bearing, lower half', 'pistons', same='rod_bearing_upper', at=U1((0, 0, q0(0)), rot('x', 180)), out=D(0, 0, -.0930), fits='rod_cap', src='der', fn='The same shell as the upper half, seated in the cap.', note='Wall thickness 1.49 mm is Toyota’s. Width is by eye.')
L('rod_bolt', 'Rod cap bolt', 'pistons', [(screwbolt(.009, .0455, .001, .0125, '12pt', af=.0118, h=.0088, waist=.00725, n=16) + turn([(0, -.0060), (.0045, -.0060), (.0045, .0004), (0, .0004)], n=28), 'dark_steel')], at=[U1((s * BX, 0, q0(-BZ)), z=(0, 0, -1), x=(1, 0, 0)) for s in (-1, 1)], out=.1720, thread=(.009, .001, .0200), fits='rod', src='der',
  fn='Stretches slightly when tightened, which keeps the clamp force even.', note='The narrow part is 7.25 mm (book 7.2 to 7.3, limit 7.0). Length, twelve-point head and the short thread are scaled from Toyota’s section drawing.')

step('pistons', 'rod_bolt', 'Undo the two cap bolts a little at a time.', back='Oil the threads and under the heads, tighten both evenly, then mark them and turn each another quarter turn.', tool='Twelve-point socket, torque wrench', torque=(25, 'then 90 degrees more'), care='Measure the narrow part of each bolt. Below 7.0 mm it must be replaced.', src='RM917E 14-48')
step('pistons', ['rod_cap', 'rod_bearing_lower', 'rod_dowel'], 'Pull off the cap together with the lower bearing half. The two small knock pins stay in the cap.', back='Fit the cap to its own rod, with the raised pad toward the timing end.', care='Rod and cap are a matched pair.', src='RM917E 14-48')
step('pistons', 'rod_bearing_upper', 'Slide the upper bearing half out of the rod.', back='Clean and dry the back of the shell, line up its tang with the notch and press it in. Oil only the running face.', src='RM917E 14-65')
step('pistons', 'ring_top', 'Spread the top ring just enough to lift it over the crown.', back='Fit the top ring last, code mark up, with its gap placed as Toyota shows.', tool='Ring expander', src='RM917E 14-49')
step('pistons', 'ring_second', 'Spread the second ring and lift it off the same way.', back='Fit the second ring with its code mark up.', tool='Ring expander', src='RM917E 14-49')
step('pistons', [('oil_rail', [0]), 'oil_expander', ('oil_rail', [1])], 'Bend the upper rail, the expander and the lower rail out of the groove by hand and wind them off.', back='Fit the expander, then the two rails, by hand. Keep the three gaps apart.', apart=True, src='RM917E 14-49')
step('pistons', 'pin_snap_ring', 'Pry both snap rings out at the notch; they squeeze smaller as they leave the groove.', back='Fit new snap rings, with their gaps away from the notch.', tool='Small screwdriver', care='They fly. Cover them with a finger.', src='RM917E 14-49')
step('pistons', 'piston_pin', 'Warm the piston to about 80 °C and tap the pin out.', back='Warm the piston to about 80 °C, line up the front marks, oil the pin and push it in by thumb.', tool='Brass bar, plastic hammer', care='Piston and pin are a matched set.', src='RM917E 14-50')
step('pistons', ['rod', 'rod_bush'], 'Lift the rod out of the piston. Press the bush out of its small end only if it is worn.', back='Line up the oil holes of a new bush, press it in and hone it to 0.005 to 0.011 mm clearance on the pin. Put the rod in the piston with both front marks toward the timing end.', tool='Press', src='RM917E 14-54')
step('pistons', 'piston', 'The piston is bare. Clean the ring grooves and measure it.', back='Start with a clean piston.', src='RM917E 14-52')

"""Air conditioning compressor with its magnetic clutch, opened up. Outside, clutch and order follow RM915E 55-41 to 55-46 (this engine).

Drawn along the shaft: z = 0 is the middle of the belt grooves, the clutch is at +z, x points to the front of the van (the side of the hoses), y up. Toyota prints no outside size.
The scale comes from Toyota's view of this engine from the belt end (A62387, RM915E 14-141, square on): there the rims of the pulley measure 125.6 mm, within 1.5, when the rim of the crankshaft pulley is 156.8 mm. Sellers of the 10PA17C for the 1998 to 2003 Sienna list 120.65 mm for its six-groove pulley. That fits the width over the ribs, with rims of 126 mm; that the sellers mean the ribs is an inference. A caliper over rims and ribs settles it.
Every number below is read from Toyota's two square-on side views (I30363, E58517) as if the rims were 120.65 mm across. K brings them to size when a piece is placed. What has a size of its own (threads, bolts, belt grooves, bearings, bores and pistons) is given in true millimeters: divided by K where it is cut into something drawn, or placed with true=1.
Sellers also list 57.15 mm (2.250 in) from the clutch to the mounting flange. From the middle of the belt to the front ear it is 61 mm here, so this listing speaks against the scale unless it is measured from another face.
The inside is not shown by Toyota. It is drawn as this type is built: five double pistons driven by a slanted disc. Bore and stroke are chosen to give the listed 177 cc."""
from acc_tools import *

K = 1.044
U1 = 1 / K                                                      # one true unit: .0060 * U1 comes out at 6 mm
S = xf((-.3073, .4124 + PDY, .4436), R=FY) @ np.diag([K, K, K, 1.])                      # from the front view in RM915E 14-141, good to about 3 mm, turned back by the 16 degrees that the engine leans in the car; the 4 mm by which two listed belts ask it to stand further from the crankshaft are in it, and it stands 2.6 mm up of the reading, to clear the shelf of the oil pan. Belt grooves in line with the wide belt
at = lambda p=(0, 0, 0), a=0.: S @ xf(p, R=rot('z', a))
mv = lambda dz=0., dx=0., dy=0.: S[:3, :3] @ V(dx, dy, dz)
tru = lambda m: m.scale([U1] * 3)                               # a cutter of standard size for something drawn
a = 'compressor'
_reg = L


def L(i, name, asm_, geo, at_, true=0, **o):
    """Registers a piece: the drawn metal grows by K, a piece in true millimeters stays as it is. The frame S carries K too, so all places grow with it."""
    P = [T @ np.diag([U1, U1, U1, 1.]) for T in (at_ if isinstance(at_, list) else [at_])]
    _reg(i, name, asm_, geo if true else [(m.scale([K] * 3), *w) for m, *w in (geo if isinstance(geo, list) else [geo])], P, **o)


asm(a, 'Air conditioning compressor', 'Squeezes the refrigerant for the air conditioning. A magnetic clutch joins it to the belt only when it is needed.', unit=True, note='The outside, the clutch and the order follow Toyota’s pages for this engine. 177 cc and the pulley of 120.65 mm come from sellers’ listings. The scale comes from Toyota’s view of the engine from the belt end, where the rims of the pulley are 126 mm across; that the listing means the width over the ribs is an inference, and a caliper over rims and ribs settles it. Its place is read from the same view, but its distance from the crankshaft was made 2 percent, 4 mm, larger, because two listed belts ask for it (their lengths come from search excerpts); the number printed on the van’s belt settles it. All other sizes are scaled from Toyota’s side views. Toyota does not open the compressor itself: its inside is drawn as this Denso type is built, with sizes by eye.')

FH, J1, J1B, J2, J2B, END = -.0200, -.0403, -.0429, -.1350, -.1376, -.1595                                                   # front face, joints on either side of the two valve packs, rear end
C, HL = (J1B + J2) / 2, (J1B - J2) / 2                          # joint of the two cylinder blocks, length of each
PC, BR, ST, BB, A0 = .0296, .0160, .0110, .0415, 49.            # pistons: distance from the shaft; radius and half stroke, both true, from the listed 177 cc. Through bolts: distance, angle of the first
TILT = math.atan(ST * U1 / PC)
HB = .0205 - .0050 * U1                                         # half the length of the swash plate's hub: a thrust bearing of 5 mm fills the rest of the crank chamber
PH = HL * K - ST - .0004                                        # half a piston, true: it stops 0.4 mm short of the valve sheets
AB, AC = [A0 + 72 * i for i in range(5)], [A0 + 36 + 72 * i for i in range(5)]
BH, GA, GR = .0045, 37., .0425                                  # wide holes round the bolts lead the cold gas to both ends; one gallery (angle, distance) brings the hot gas from both ends to the port
EARS = dict(top_front=(.054, -.0697, -.0268, .0270), top_rear=(.054, -.1495, -.0268, .0270), low_front=(-.060, -.0678, -.0380, .0212), low_rear=(-.060, -.1428, -.0380, .0212))      # bolt holes across the van: y, z, from x to x
z_ = lambda p, a_, b, r, n=28: cyl((p[0], p[1], a_), (p[0], p[1], b), r, n=n)
x_ = lambda y, z, a_, b, r, n=24: cyl((a_, y, z), (b, y, z), r, n=n)
W2 = V(math.cos(math.radians(62)), math.sin(math.radians(62)), 0)                                    # which way the suction flange faces
DI = V(math.cos(math.radians(40)), math.sin(math.radians(40)), 0)                                    # and the discharge port
FL, DP = xf(W2 * .0640 + V(0, 0, -.1130), z=W2, x=(0, 0, 1)), xf(DI * .0580 + V(0, 0, -.1130), z=DI, x=(0, 0, 1))


def lug(k, w=.0190, r=.0035):
    y, z, x0, x1 = EARS[k]
    lo, hi = (.0350, .0640) if y > 0 else (-.0662, -.0410)      # the lower ears end 6.5 mm under the middle of the hole: 0.75 of its width on I31774, on both of them
    x1 += .0025 * (y < 0)                                       # the rounded end is cut away again, so the head of the bolt has metal under it
    return sbox(((x0 + x1) / 2, (lo + hi) / 2, z), (x1 - x0, hi - lo, w), r)


def ends(k):
    y, z, x0, x1 = EARS[k]
    c = math.copysign(.0605, y)
    return [x_(y, z, x0 - .01, x1 + .01, .0044 * U1), box((x1 + .0095, c + .0014 * (y < 0), z), (.02, .030, .05)), box((x0 - .0095, c, z), (.02, .030, .05))]


# clutch
rotor = turn([(.0240, -.0120), (.0240, -.0105 * U1), (.0262 * U1, -.0105 * U1), (.0262 * U1, .0120), (.0262 * U1 + .0007, .0127), (.0345, .0127), (.0347, .0123), (.0355, .0123), (.0357, .0127), (.0485, .0127), (.0490, .0122), (.0530, .0122), (.0537, .0133), (.0598, .0133), (.0603, .0128), (.0603, .0116)] + grooves(.060325 * U1, .0222, 6, -.0111, .00356 * U1, .0029 * U1)[::-1]
             + [(.0603, -.0116), (.0603, -.0128), (.0598, -.0133), (.0515, -.0133), (.0497, -.0118), (.0497, .0070), (.0489, .0078), (.0320, .0078), (.0312, .0070), (.0312, -.0115), (.0307, -.0120)], n=96) - U([z_(polar(.0405, 40 + 90 * i), 0, .02, .0017, 18) for i in range(4)])
arm = turn([(.0262, .0132), (.0447, .0132), (.0452, .0137), (.0452, .0156), (.0447, .0161), (.0267, .0161), (.0262, .0156)], n=80)
RIV = [polar(.0405, 90 * i) for i in range(4)]
hoop = plate(soft(fillet(merge(disc(.0372, n=80), [disc(.0052, p, 28) for p in RIV]), .004), .002) - disc(.0335, n=72), .0161, .0177, .0003) + turn([(.0335, .0163), (.0357, .0163), (.0357, .0232), (.0350, .0239), (.0300, .0239), (.0300, .0223), (.0335, .0223)], n=80)
riv = U([turn([(0, .0170), (.0030, .0170), (.0030, .0190), (.0024, .0195), (0, .0195)], (*p, 0), (0, 0, 1), 24) for p in RIV])
hubc = turn([(0, .0153), (.0062, .0153), (.0062, .0039), (.0100, .0039), (.0104, .0043), (.0104, .0140), (.0118, .0152), (.0238, .0152), (.0252, .0166), (.0252, .0222), (.0246, .0227), (.0230, .0227), (.0230, .0192), (.0220, .0182), (.0110, .0182), (.0100, .0185), (0, .0185)], n=72) - z_((0, 0), 0, .03, .0033, 24)
hubc = hubc + (z_((0, 0), .0041, .0154, .0080, 32) - ext(grow2(splined(.0060 * U1, 20, .0006 * U1), .00006), 0, .0153, 'xy') - z_((0, 0), .01, .02, .0033, 24))
damp = turn([(.0249, .0170), (.0338, .0166), (.0338, .0222), (.0249, .0220)], n=72) - U(hoop, hubc)


def castle(gap=26, n=9, t=.0015):
    """The pulley's snap ring: a band that steps in and out, chamfered on its outer side."""
    q = np.linspace(gap / 2, 360 - gap / 2, 2 * n)
    e = [(k % 2, b) for k in range(2 * n - 1) for b in (q[k] + .9, (q[k] + q[k + 1]) / 2, q[k + 1] - .9)]
    f = lambda r: [tuple(polar(r + .0012 * u, b)) for u, b in e]
    return plate(outline(f(.0190) + f(.0166)[::-1]), 0, t, .0004, only='top') - U([z_(polar(.0184, s * (gap / 2 + 4)), -.01, .01, .0008, 12) for s in (-1, 1)])


# coil: ring magnet on a punched plate
bean = lambda q: soft(fillet(merge(sector(.0262, .0300, q - 38, q + 38), [sector(.0290, .0345, q + s, q + s + 13) for s in (-36, -7, 22)]), .0012), .0010)
cplate = plate(disc(.0466, n=80) - disc(.0202, n=56) - merge([bean(q) for q in (10, 130, 250)]), -.0175, -.0155, .0003)
cshell = turn([(.0325, -.0157), (.0480, -.0157), (.0484, -.0153), (.0484, .0058), (.0464, .0058), (.0464, -.0130), (.0347, -.0130), (.0347, .0058), (.0325, .0058)], n=80)
TAB = 78.
tab = put(rbox((0, .0535, -.0166), (.0150, .0170, .0062), .0012), xf(R=rot('z', TAB - 90)))
coil = [(U(cplate, cshell) - tab, 'dark_steel'), (turn([(.0347, -.0130), (.0464, -.0130), (.0464, .0047), (.0452, .0052), (.0359, .0052), (.0347, .0047)], n=72), 'black'), (tab - put(rbox((0, .0600, -.0166), (.0100, .0120, .0036), .0006), xf(R=rot('z', TAB - 90))), 'black'),
        (z_(polar(.0282, 190), -.0195, -.0170, .0016, 16), 'steel')]

# front housing
h = join(slathe([(0, J1 - .002), (.0490, J1 - .002), (.0490, -.0300), (.0484, -.0240), (.0445, FH), (0, FH)], r=.0015), slathe([(0, -.0350), (.0200, -.0350), (.0200, -.0098), (0, -.0098)], r=.0004), scyl((0, 0, -.03), (0, 0, .0125), .0177, None, .0010), k=.0008)
h = thin(cast(h, .0012, .00005), 6500)
star = ext(soft(fillet(merge(disc(.0240, n=60), [CS.batch_hull([disc(.0020, polar(.0290, 360 / 14 * i), 14), disc(.0032, polar(.0200, 360 / 14 * i), 14)]) for i in range(14)]), .0018), .0008), FH - .002, -.0175, 'xy')
h += star
def chamber(face, s, deep, wall=CS()):
    """Cold gas outside, hot gas inside, with an arm of the hot side out to the gallery. The posts of the bolts stop 4 mm short of the face, so the gas can come out of the bolt holes."""
    e = lambda c, a, b: ext(c, *sorted((face + s * a, face + s * b)), 'xy')
    cold = disc(.0440, n=80) - disc(.0305, n=64) - sector(.0280, .0460, GA - 6.4, GA + 5.8)
    return U(e(cold - wall - merge([disc(.0062, polar(BB, q), 24) for q in AB]), -.01, deep), e(cold, -.01, .0040), e(merge(disc(.0275, n=64), sector(.0200, GR + .0023, GA - 3.3, GA + 3.3)) - disc(.0125, n=48), -.01, deep))


h -= U([chamber(J1, 1, .0110), z_((0, 0), -.06, .03, .0080, 36), z_((0, 0), -.0100, .03, .0125, 48), turn([(.012, -.0019), (.0134, -.0019), (.0134, -.0007), (.012, -.0007)], n=48)])
fr = faced(h, 'alu_rough', box((0, 0, J1 - .01), (.2, .2, .02)), turn([(.0460, J1 - .001), (.0476, J1 - .001), (.0476, J1 + .0013), (.0460, J1 + .0013)], n=80), box((0, 0, .0225), (.2, .2, .02)), [z_(polar(BB, q), -.0252, .02, .0080, 28) for q in AB], [z_(polar(BB, q), -.06, .02, .0033, 20) for q in AB],
           box((0, 0, -.0075), (.2, .2, .02)) - z_((0, 0), -.03, .02, .0205, 56), turn([(.0175 * U1, -.0105 * U1), (.0230, -.0105 * U1), (.0230, .02), (.0175 * U1, .02)], n=64), turn([(.0200, -.0175), (.0230, -.0175), (.0230, .0), (.0200, .0)], n=64), turn([(.0189, -.0155), (.0230, -.0155), (.0230, -.0139), (.0189, -.0139)], n=64), tru(turn([(.0164, .0084), (.0230, .0084), (.0230, .0101), (.0164, .0101)], n=64)), n=6500)
seal = [(turn([(.0085, -.0099), (.0124, -.0099), (.0124, -.0025), (.0118, -.0020), (.0100, -.0020), (.0100, -.0030), (.0112, -.0030), (.0112, -.0088), (.0085, -.0088)], n=48), 'steel'), (turn([(.0112, -.0088), (.0112, -.0032), (.0092, -.0034), (.00702 * U1, -.0050), (.00702 * U1, -.0056), (.0088, -.0056), (.00702 * U1, -.0076), (.00702 * U1, -.0082), (.0085, -.0088)], n=48), 'rubber')]


# cylinder blocks. Both are bored alike; `own` is what sets them apart outside
def bored(s, own, cuts, holes):
    """s = 1 front block, -1 rear block. Bores, crank chamber, bearing seats, bolt holes, O-ring groove at the joint."""
    zz = lambda u: C + s * u
    tube = lambda p, u0, u1, r, n=32: cyl((p[0], p[1], zz(u0)), (p[0], p[1], zz(u1)), r, n=n)
    m = cast(own, .0008, .00003) - U(turn([(0, C - .0205), (.0400, C - .0205), (.0400, C + .0205), (0, C + .0205)], n=80) - ext(sector(.0382, .0480, GA - 6, GA + 5.6), C - .03, C + .03, 'xy'), tube(polar(GR, GA), -.01, .06, .0023, 18))
    return faced(m, 'alu_rough', [tube((PC, 0), -.01, .06, BR * U1, 56).rotate([0, 0, q]) for q in AC], [tube(polar(BB, q), -.01, .06, BH, 24) for q in AB], tube((0, 0), .0300, .06, .0105 * U1, 40), tube((0, 0), 0, .06, .0078, 36), box((0, 0, zz(HL + .01)), (.25, .25, .02)), box((0, 0, zz(-.01)), (.25, .25, .02)), *cuts, n=24000, holes=holes)


f1 = join(slathe([(0, C - .002), (.0487, C - .002), (.0487, -.0675), (.0474, -.0655), (.0474, -.0497), (.0490, -.0480), (.0490, J1B + .002), (0, J1B + .002)], r=.0008), lug('top_front'), lug('low_front'), k=.0030)
front = bored(1, f1, [*ends('top_front'), *ends('low_front'), box((0, .0745, -.0697), (.10, .02, .05))], [tap_in(S, xf((0, .0645, -.0685), z=(0, 1, 0)), .005, .0058)])
BO = [(.0128, -.1071), (-.0145, -.0996)]                        # bolts of the plug bracket under the rear block: x, z, read from I30363
f2 = join(slathe([(0, J2 - .002), (.0487, J2 - .002), (.0487, C + .002), (0, C + .002)], r=.0008), sbox((-.0080, .0500, -.1110), (.0240, .0340, .0420), .0015), splate([(-.0225, -.0125), (.0225, -.0125), (.0225, .0125), (-.0225, .0125)], -.030, .0008, 'xy', .006).at(FL[:3, 3], FL[:3, :3]), [splate([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -.026, .0008, 'xy', .004).at(DP[:3, 3], DP[:3, :3]) for x0, x1, y0, y1 in ((-.0225, .0168, -.0130, .0040), (-.0075, .0128, 0, .0210))],
          scyl((0, -.030, -.1036), (0, -.0545, -.1036), .0105, None, .001), [scyl((x, -.030, z), (x, -.0565, z), .0072, None, .001) for x, z in BO], k=.0035)
PORT, PSTUD = (.0073, -.0036), (.0055, .0138)                    # on the discharge face, read from I31774 and the top view: opening above, stud below
rear = bored(-1, f2, [put(box((0, 0, .01), (.06, .06, .02)), FL), put(z_((0, 0), -.0165, .01, .0085, 36), FL), cyl(polar(.0490, 62, -.1105), polar(.0350, 62, -.1000), .0055, n=24), put(box((0, .0065, .01), (.05, .0370, .02)), DP), put(turn([(0, -.0085), (.0055, -.0085), (.0055, -.0040), (.0072, -.0036), (.0078, -.0030), (.0078, .001), (0, .001)], (*PORT, 0), (0, 0, 1), 36), DP), cyl(polar(.0505, 43, -.1050), polar(GR, GA, -.0990), .0021, n=18),
                      put(z_((-.0103, -.0032), -.0050, .01, .0020, 16), DP), cyl((0, -.0472, -.1036), (0, -.07, -.1036), .0065, n=32), cyl((0, -.0545, -.1036), (0, -.07, -.1036), .0088, n=40), [box((x, -.0665, z), (.016, .02, .016)) for x, z in BO],
                      turn([(.0460, C + .001), (.0476, C + .001), (.0476, C - .0013), (.0460, C - .0013)], n=80)],
             [tap_in(S, FL @ xf((s * .0172, 0, 0)), .006, .0150) for s in (-1, 1)] + [tap_in(S, DP @ xf((*PSTUD, 0)), .006, .0092)] + [tap_in(S, xf((x, -.0565, z), z=(0, -1, 0)), .006, .0130) for x, z in BO])

# rear housing
ZR = (326 - 1337) * .1535 / 1000                                 # relief valve, read from I30363
r = join(slathe([(0, END), (.0400, END), (.0470, END + .0050), (.0487, END + .0110), (.0487, J2B + .002), (0, J2B + .002)], r=.0020), lug('top_rear', .0165), lug('low_rear', .0180), [scyl((*polar(BB - .0025, q), END - .0010), (*polar(BB - .0025, q), END + .006), .0062, None, .001) for q in AB], scyl((0, -.030, ZR), (0, -.0560, ZR), .0086, None, .001), k=.0030)
r = cast(r, .0008, .00003)
r -= U([chamber(J2B, -1, .0140, CS.square([.0170, .0180], True).translate([0, -.0370])), cyl((.0027, -.0480, -.1530), (.0027, -.0200, -.1480), .0014, n=16), box((0, .0490, -.1495), (.0250, .0075, .05)), box((-.0087, -.0660, -.1565), (.0387, .0260, .0174)), turn([(0, END - .01), (.0135, END - .01), (.0135, END + .0020), (0, END + .0035)], n=48)])
rr = faced(r, 'alu_rough', z_((0, 0), J2B, J2B + .02, .0493, 96), ends('top_rear'), ends('low_rear'), turn([(.0460, J2B + .001), (.0476, J2B + .001), (.0476, J2B - .0013), (.0460, J2B - .0013)], n=80), box((-.0087, -.0760, -.1565), (.0387, .0400, .0174)), n=22000, holes=[tap_in(S, xf((0, -.0560, ZR), z=(0, -1, 0)), .010, .0103)] + [tap_in(S, xf((*polar(BB, q), J2B)), .006, .0180) for q in AB])

# valve packs, drawn from the cylinder side outward with bolt 0 along +x
hol = [disc(BH, polar(BB, 72 * i), 24) for i in range(5)] + [disc(.0024, polar(GR, s * (A0 - GA)), 18) for s in (-1, 1)]      # the same sheets serve both ends, so the gallery's hole is there twice
sheet = disc(.0484, n=96) - merge(hol, disc(.0100, n=40))
SUC, DIS = [polar(.0385, 36 + 72 * i) for i in range(5)], [polar(.0225, 36 + 72 * i + s * 11.5) for i in range(5) for s in (-1, 1)]
slit = lambda cs, w=.0006: grow2(cs, w, 12) - cs
turned = lambda cs: [cs.rotate(72 * i) for i in range(5)]
tongue = CS.batch_hull([disc(.0050, SUC[0], 24), disc(.0024, polar(.0225, 36), 16)])
petal = CS.batch_hull([disc(.0032, DIS[0], 20), disc(.0032, DIS[1], 20), disc(.0050, polar(.0165, 36), 20)])
sreed = ext(sheet - merge(turned(slit(tongue) ^ sector(.0230, .046, 0, 72)), [disc(.0026, p, 18) for p in DIS]), 0, .0003, 'xy')
vplate = plate(sheet - merge([disc(.0036, p, 24) for p in SUC], [disc(.0020, p, 18) for p in DIS]), .0003, .0019, .0002)
dreed = ext(sheet - merge([disc(.0046, p, 24) for p in SUC], turned(slit(petal) ^ sector(.0168, .046, 0, 72))), .0019, .0022, 'xy')
vgask = ext(sheet - merge([soft(sector(.0318, .0435, 72 * i + 18, 72 * i + 54), .002) for i in range(5)], [soft(sector(.0180, .0265, 72 * i + 10, 72 * i + 62), .002) for i in range(5)]), .0022, .0026, 'xy')
PACK = [at((0, 0, J1B), A0), S @ xf((0, 0, J2), z=(0, 0, -1), x=polar(1, A0, 0))]

# running gear
swash = turn([(0, -.0050 * U1), (.0367, -.0050 * U1), (.0372, -.0045 * U1), (.0372, .0045 * U1), (.0367, .0050 * U1), (0, .0050 * U1)], n=96).rotate([0, math.degrees(-TILT), 0]) + turn([(0, -HB), (.0126, -HB), (.0130, .0004 - HB), (.0130, HB - .0004), (.0126, HB), (0, HB)], n=56)
swash -= z_((0, 0), -.03, .03, .0070 * U1, 48)
shaft = turn([(0, -.1340), (.0063 * U1, -.1340), (.0070 * U1, -.1333), (.0070 * U1, .0024), (.0064 * U1, .0030), (0, .0030)], n=48) + (ext(splined(.0060 * U1, 20, .0006 * U1), .0025, .0150, 'xy') ^ turn([(0, 0), (.0062 * U1, 0), (.0062 * U1, .0144), (.0055 * U1, .0150), (0, .0150)], n=40)) - tap_in(S, xf((0, 0, .0150)), .006, .0160)
RS = .0085                                                      # both shoes of a piston lie on one ball of this radius
shoe = turn([(.0010, 0), (.0064, 0), (.00675, .0003)] + [(RS * math.cos(q), RS * math.sin(q) - .0050) for q in np.linspace(math.asin(.0057 / RS), math.asin(.0083 / RS), 8)] + [(.0010, .0032)], n=36)
p_ = z_((0, 0), -PH, PH, BR - .00012, 56) ^ turn([(0, -PH), (.0153, -PH), (BR, .00065 - PH), (BR, PH - .00065), (.0153, PH), (0, PH)], n=56)
p_ -= turn([(0, -.0056), (.0172, -.0126), (.0172, .0126), (0, .0056)], n=56) - box((.0192, 0, 0), (.0200, .05, .05))
p_ -= ball((0, 0, 0), RS + .00009, 48)
band = U([turn([(BR - .0004, s * (PH - .00745) - .0030), (BR - .00007, s * (PH - .00745) - .0030), (BR - .00007, s * (PH - .00745) + .0030), (BR - .0004, s * (PH - .00745) + .0030)], n=56) for s in (-1, 1)])
F0 = 30.                                                        # where the slanted disc stands
norm = V(-math.sin(TILT) * math.cos(math.radians(F0)), -math.sin(TILT) * math.sin(math.radians(F0)), math.cos(TILT))
ctr = [V(*polar(PC, q), C + ST * U1 * math.cos(math.radians(q - F0))) for q in AC]
needle = [(turn([(.0095, -.0070), (.0105, -.0070), (.0105, .0070), (.0095, .0070), (.0095, .0064), (.0099, .0060), (.0099, -.0060), (.0095, -.0064)], n=40), 'dark_steel'), (U([z_(polar(.00845, 20 * i), -.0060, .0060, .00140, 10) for i in range(18)]), 'chrome')]
thrust = [(turn([(.0078, 0), (.0132, 0), (.0132, .0012), (.0078, .0012)], n=48) + turn([(.0078, .0038), (.0132, .0038), (.0132, .0050), (.0078, .0050)], n=48), 'machined'), (U([cyl(tuple(polar(.0086, 15 * i, .0025)), tuple(polar(.0125, 15 * i, .0025)), .00092, n=10) for i in range(24)]), 'chrome'), (turn([(.0080, .0021), (.0130, .0021), (.0130, .0029), (.0080, .0029)], n=48) - U([cyl(tuple(polar(.0084, 15 * i, .0025)), tuple(polar(.0127, 15 * i, .0025)), .0010, n=10) for i in range(24)]), 'brass')]

# suction elbow
NH = V(.040, .020, -.006) / np.linalg.norm([.040, .020, -.006])                                      # which way its head faces
E2 = V(.0320, .1155, -.1536) + V(.0020, -.0105, -.0075) * U1           # middle of the opening. From I31774 (seen askew) and the top view E58517; how far forward it stands is read off the top view, which is square on. Then moved, within what those slanted views allow, until it clears the rear cover of the alternator
LH = E2 - V(0, .0775, -.1460)                                          # the slope of the long head: up from here, just over the rear upper ear
LH /= np.linalg.norm(LH)
OS = V(-.0075, .0140, .0075) - NH * (V(-.0075, .0140, .0075) @ NH)                                   # from the opening to the stud
P0, JN = W2 * .0700 + V(0, 0, -.1130), V(.0110, .0880, -.1400)
HD, BX = xf(E2, z=NH, x=OS), xf(E2, z=LH, x=OS)
way = catmull([tuple(W2 * .0600 + V(0, 0, -.1130)), tuple(P0), tuple((P0 + JN) / 2), tuple(JN), tuple((JN + E2) / 2), tuple(E2 - NH * .0080), tuple(E2 + NH * .01)], 12)
hull_ = CS.batch_hull([disc(.0112, n=36), disc(.0085, (float(OS @ BX[:3, 0]), 0), 28)]).to_polygons()[0]
el = join(splate([tuple(q) for q in CS.batch_hull([disc(.0080, (s * .0172, 0), 20) for s in (-1, 1)] + [disc(.0124, (0, 0), 36)]).to_polygons()[0]], .0002, .0080, 'xy', .0014).at(FL[:3, 3], FL[:3, :3]), stube(way[3:48], .0096, smooth=False), splate([tuple(q) for q in hull_], -.0480, .0150, 'xy', .0050).at(BX[:3, 3], BX[:3, :3]), k=.0040)
el = cast(el, .0008, .00003)
el -= pipe(way, .0066, 20, smooth=False)
el = faced(el, 'alu_rough', put(box((0, 0, -.0096), (.08, .08, .02)), FL), put(turn([(.0080, -.001), (.0104, -.001), (.0104, .0014), (.0080, .0014)], n=40), FL), [put(z_((s * .0172, 0), -.01, .02, .0034, 20), FL) for s in (-1, 1)], [put(z_((s * .0172, 0), .0068 * U1, .025, .0052, 24), FL) for s in (-1, 1)], put(box((0, 0, .0100), (.08, .08, .02)), HD), put(z_((0, 0), -.0080, .01, .0085, 32), HD), n=16000, holes=[tap_in(S, HD @ xf((np.linalg.norm(OS), 0, 0)), .006, .0120)])
stud6 = stud(.006, .0084, .0030, .0150, n=16) + turn([(0, .0178), (.0022, .0178), (.0022, .0228), (.0014, .0240), (0, .0240)], n=20)      # stands out 24 mm, with a smooth nose

# plug bracket and wiring under the rear block; outline read from I30363 (z, x)
px = lambda q: [((407 - u) / 7610, (650 - w) / 7610) for u, w in q]
pb = outline(px([(1062, 292), (1130, 292), (1130, 352), (1160, 388), (1280, 388), (1293, 400), (1293, 570), (1270, 592), (1200, 592), (1185, 570), (1160, 580), (1160, 705), (1178, 726), (1225, 722), (1262, 755), (1235, 795), (1165, 800), (1110, 775), (1112, 600), (1105, 540), (1062, 538)]))
pbrk = place(plate(soft(pb, .0012) - merge([disc(.0033, (z, x), 20) for x, z in BO], disc(.0014, tuple(px([(1152, 548)])[0]), 14)), 0, .0016, .0003), (0, -.0565, 0), np.column_stack([(0, 0, 1), (1, 0, 0), (0, 1, 0)])).translate([0, -.0016, 0])
ZC_ = (407 - 1096) / 7610                                       # the riser and its plug
pbrk += rbox((.0478, -.0450, ZC_), (.0016, .0258, .0088), .0004) + box((.0477, -.0565, ZC_), (.0018, .0024, .0088))
tri = CS.batch_hull([disc(.0034, p, 16) for p in ((.0766, 0), (.0656, .0072), (.0656, -.0072))])          # x, z: a rounded triangle with its point to the front, as in the top view
upr = lambda cs, y0, y1: place(ext(cs, y0, y1, 'xy'), (0, 0, ZC_), np.column_stack([(1, 0, 0), (0, 0, -1), (0, 1, 0)]))
con = [(U(upr(grow2(tri, .0006), -.0335, -.0065), upr(tri, -.0345, -.0040), rbox((.0558, -.0290, ZC_), (.0136, .0300, .0110), .0010, 10), [rbox((.0480, -.0382, ZC_ + s * .0057), (.0050, .0105, .0012), .0003, 4) + box((.0461, -.0382, ZC_ + s * .0050), (.0010, .0105, .0026)) for s in (-1, 1)],
          rbox((.0745, -.0160, ZC_ + .0085), (.0050, .0110, .0050), .0008, 6)) - upr(grow2(tri, -.0016), -.0200, .001), 'plastic'), (U([box((.0688 + q[0], -.0160, ZC_ + q[1]), (.0008, .0120, .0022)) for q in ((0, .0042), (0, -.0042), (.0050, 0))]), 'brass')]
arc = lambda r_, q, z: tuple(polar(r_, q, z))
loom = pipe(catmull([(.0668, -.0340, ZC_ - .0010), (.0665, -.0420, ZC_ - .0030), (.0600, -.0468, -.0990), (.0550, -.0400, -.1035), (.0535, -.0250, -.1035), (.0530, -.0080, -.1025), (.0528, .0040, -.0995), (.0508, .0175, -.0955), (.0462, .0352, -.0898), (.0311, .0490, -.0872), (.0198, .0572, -.0862), (.0120, .0668, -.0858), (0, .0705, -.0856), (-.0120, .0700, -.0838), (-.0215, .0690, -.0760), (-.0245, .0688, -.0670), (-.0215, .0685, -.0585), (-.0140, .0672, -.0510), (0, .0655, -.0420), arc(.0634, 78, -.0290), arc(.0662, 78, -.0225), arc(.0680, 78, -.0166)], 5), .0024, 10)      # out of the bottom of the plug, up behind it and over the front upper ear, as in I31774 and the top view
plug = put(rbox((0, .0640, -.0166), (.0092, .0110, .0032), .0005) + rbox((0, .0700, -.0170), (.0120, .0050, .0080), .0010), xf(R=rot('z', TAB - 90)))
lead = pipe(catmull([(0, -.0610, -.1036), (.0090, -.0635, -.0990), (.0250, -.0620, -.0900), (.0420, -.0560, -.0840), (.0580, -.0470, -.0830), (.0660, -.0410, -.0855), (.0672, -.0340, -.0865)], 5), .0016, 8)
sensor = [(turn([(0, .0474), (.0060, .0474), (.0063, .0478), (.0063, .0540), (.0085, .0546), (.0085, .0562), (.0045, .0564), (.0045, .0602), (.0038, .0610), (0, .0610)], (0, 0, 0), (0, -1, 0), 32), 'black'), (oring(.0058, .0009, n=32, k=10).transform(np.column_stack([frame((0, -1, 0)), (0, -.0512, 0)])), 'rubber')]

# earth wire and its bracket on top of the front block. Outline read from E58517, square on from above; heights from I31774
bx = lambda q: [((368 - u) / 7010, (w - 469) / 7010) for u, w in q]
flat_ = np.column_stack([(0, 0, 1), (1, 0, 0), (0, 1, 0)])           # drawn as z, x and laid on y
lay = lambda q, y, *cut_: place(plate(soft(fillet(outline(bx(q)), .0010), .0008) - merge(CS(), *cut_), 0, .0012, .0002), (0, y, 0), flat_)
SHELF, UP = .0548, .0757                                         # heights of the lower arm and of the raised tab. The ear's top is at .0645
wbr = U(lay([(805, 285), (895, 285), (895, 370), (907, 370), (907, 437), (895, 437), (895, 595), (985, 595), (985, 607), (905, 612), (905, 658), (850, 658), (822, 560), (805, 505), (778, 505), (778, 318), (805, 318)], .0645, disc(.0028, (-.0685, 0), 20)),
        lay([(896, 370), (1035, 370), (1035, 437), (896, 437)], UP), rbox((-.0093, (UP + .0657) / 2, -.0762), (.0094, UP - .0645 + .0012, .0012), .0003, 6),
        lay([(784, 312), (625, 312), (612, 318), (515, 410), (512, 480), (512, 616), (597, 616), (600, 500), (590, 440), (615, 408), (650, 408), (650, 470), (698, 460), (698, 435), (722, 435), (722, 408), (784, 408)], SHELF), rbox((-.0155, (SHELF + .0657) / 2, -.0587), (.0136, .0657 - SHELF, .0012), .0003, 6))
bead = lambda q: merge([CS.batch_hull([disc(.0014, tuple(u), 14), disc(.0014, tuple(v), 14)]) for u, v in zip(bx(q), bx(q)[1:])])
wbr += place(plate(bead([(842, 530), (872, 598), (915, 627)]), .0008, .0019, .0005), (0, .0645, 0), flat_) + place(plate(bead([(615, 340), (546, 418), (562, 480)]), .0008, .0019, .0005), (0, SHELF, 0), flat_)        # pressed beads
slope = lambda x0, y0, x1, y1, z0, z1: place(rbox((0, 0, 0), (math.hypot(x1 - x0, y1 - y0) + .0010, .0012, abs(z1 - z0)), .0004, 6), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot('z', math.degrees(math.atan2(y1 - y0, x1 - x0))))
wbr += slope(.0176, .0651, .0278, .0651, -.0767, -.0880) + slope(.0278, .0651, .0390, .0510, -.0791, -.0876) + slope(.0388, .0513, .0500, .0372, -.0815, -.0882) + slope(.0208, .0554, .0310, .0468, -.0200, -.0326)          # the two ends that hang down
ew = [(place(plate(merge(disc(.0052, n=28), CS.square([.0042, .0090], True).translate([0, -.0070])) - disc(.0028, n=20), 0, .0009, .0002), (0, .0657, -.0685), np.column_stack([(0, 0, 1), (1, 0, 0), (0, 1, 0)])), 'steel'), (cyl((-.0095, .0679, -.0685), (-.0155, .0679, -.0685), .0021, n=16), 'steel'), (pipe(catmull([(-.0150, .0679, -.0685), (-.0186, .0680, -.0682), (-.0196, .0682, -.0650), (-.0178, .0682, -.0605), (-.0142, .0681, -.0562)], 5), .0013, 8), 'black')]
relief = [(U(thread(.010, .00125, 0, .0090, 20), cyl((0, 0, .0085), (0, 0, .0150), .0070 / math.cos(math.pi / 6), n=6) ^ turn([(0, .0085), (.0082, .0085), (.0082, .0143), (.0070, .0150), (0, .0150)], n=36)) + turn([(0, .0145), (.0055, .0145), (.0055, .0195), (.0048, .0202), (0, .0202)], n=32) - turn([(0, .0185), (.0036, .0185), (.0036, .03), (0, .03)], n=24), 'aged'), (oring(.0062, .0009, n=36, k=10).translate([0, 0, .0072]), 'rubber')]

OPEN = 'Open point: Toyota’s slanted views put the head 3 to 11 mm lower than it was first read. It is drawn 10.5 mm lower, 7.5 mm nearer to the gearbox and 2 mm further forward than that, about the least that leaves a gap to the rear cover of the alternator, 1.6 mm. A photo of the van between hose elbow and alternator, with a ruler, settles it.'
E58, I30 = 'Scaled from Toyota’s side views: ', 'Not shown by Toyota. Drawn as this type is built, sizes by eye.'
M = lambda dz, dx=0., dy=0.: dict(out=mv(dz, dx, dy))
L('ac_wire_screw', 'Bracket screw', a, (screwbolt(.005, .0075, head='pan', n=18), 'steel'), S @ xf((0, .0666, -.0685), z=(0, 1, 0)), out=mv(-.040, 0, .066), via=[mv(0, 0, .066)], thread=(.005, .0008, .0053), fits='ac_front_cylinder', true=1, fn='Holds the bracket and the earth wire.', note='Place read from Toyota’s view. Size by eye.')
L('ac_earth_wire', 'Earth wire', a, ew, S, out=mv(-.040, 0, .050), via=[mv(0, 0, .050)], fn='Completes the circuit of the clutch coil.', note='Shape follows Toyota’s view by eye.')
L('ac_wire_bracket', 'Wire bracket', a, (wbr, 'steel'), S, out=mv(-.040, 0, .036), via=[mv(0, 0, .036)], src='der', flex='ac_harness', fn='Holds the plugs of the wiring.', note='Outline read from Toyota’s top view. The steps, the raised tab and the end that hangs down 29 mm on the side of the hoses come from RM915E 55-41, a view at an angle, good to about 3 mm. Thickness by eye.')
L('ac_plug_bolt', 'Plug bracket bolt', a, (screwbolt(.006, .0120, head='hex', af=.008, n=16), 'steel'), [S @ xf((x, -.0581, z), z=(0, -1, 0)) for x, z in BO], out=mv(-.245, 0, -.075), via=[mv(0, 0, -.075)], thread=(.006, .001, .0098), fits='ac_rear_cylinder', src='est', true=1, fn='Two bolts hold the plug bracket.', note='Places and the 8 mm hexagon without a flange are read from Toyota’s view from below. Length and thread by eye.')
L('ac_plug_bracket', 'Plug bracket', a, (pbrk, 'steel'), S, out=mv(-.245, 0, -.058), via=[mv(0, 0, -.058)], src='der', fn='Carries the plug and holds the speed sensor in place.', note='Outline read from Toyota’s view from below. Thickness and the upright part by eye.')
L('ac_harness', 'Compressor wiring', a, [*con, (loom, 'loom'), (plug, 'black'), (lead, 'loom')], S, out=mv(-.050, .070, .010), via=[mv(0, .070, .010)], flex='ac_front_housing ac_front_cylinder ac_rear_cylinder ac_coil ac_sensor ac_elbow ac_plug_bracket', fits='ac_coil ac_sensor ac_plug_bracket', fn='Feeds the clutch coil and carries the signal of the speed sensor. Three pins.', note='The cable runs from the plug over the front upper ear and under the raised tab of the wire bracket, as on RM915E 55-41 and in the top view. Cable sizes and the pins by eye.')
L('ac_sensor', 'Compressor speed sensor', a, sensor, S @ xf((0, 0, -.1036)), out=mv(-.245, 0, -.036), via=[mv(0, 0, -.036)], fits='ac_rear_cylinder', flex='ac_rear_cylinder', fn='Tells the computer that the shaft is turning. If it stops, the clutch lets go and the belt is saved.', note='A seller lists this compressor with a speed sensor. Place read from Toyota’s view from below; shape by eye.')
L('ac_hub_bolt', 'Clutch hub bolt', a, (screwbolt(.006, .0140, head='flange', n=20), 'steel'), at((0, 0, .0185)), **M(.235), thread=(.006, .001, .0105), fits='ac_shaft', true=1, fn='Holds the hub on the shaft.', note='Torque from Toyota. Size by eye.')
L('ac_hub', 'Clutch hub', a, [(arm, 'machined'), (hoop, 'dark_steel'), (riv, 'steel'), (hubc, 'dark_steel'), (damp, 'rubber')], S, **M(.205), src='der', fits='ac_shaft', fn='The magnet pulls its plate against the pulley, and the shaft turns with the belt.', note=E58 + '95 mm across. It stands 0.5 mm off the pulley; Toyota asks for 0.35 to 0.60 mm. The rubber ring inside is by eye.')
L('ac_washer', 'Clutch gap washer', a, (washer(.0062, .0090, .00028, n=40), 'steel'), [at((0, 0, .0030 + .0003 * i)) for i in range(3)], out=[mv(.178 + .006 * i) for i in range(3)], fits='ac_shaft', fn='Thin washers that set the gap between hub and pulley.', note='Toyota allows up to three, of different thickness. Three of 0.3 mm are drawn; size by eye.')
L('ac_rotor_ring', 'Pulley snap ring', a, (castle(), 'steel'), at((0, 0, .0085 * U1)), **M(.165), flex='ac_front_housing', fits='ac_front_housing', true=1, fn='Keeps the pulley on the nose of the compressor.', note='The stepped shape and the bevel on the outer side follow Toyota’s drawing. Size by eye.')
L('ac_rotor', 'Clutch pulley', a, (rotor, 'dark_steel'), S, **M(.118), src='pub', fits='ac_rotor_bearing', fn='Always turns with the belt. It runs free until the magnet pulls the hub against its face.', note='126 mm across the rims, measured on Toyota’s square view from the belt end (RM915E 14-141), good to 1.5 mm. A seller lists six grooves and 120.65 mm; that fits as the width over the ribs, but that the listing means the ribs is an inference. A caliper over the rims and over the ribs settles it, and with it the size of the whole compressor. ' + E58 + '28 mm wide. The inside is by eye.')
L('ac_rotor_bearing', 'Pulley bearing', a, bearing(.0175, .0262, .0190, shield=True), at((0, 0, -.0010 * U1)), **M(.148), fits='ac_front_housing ac_rotor', true=1, fn='Lets the pulley run free on the nose of the compressor.', note='Toyota shows it as part of the pulley. Size by eye. It is closed on both sides; the balls inside are not modeled.')
L('ac_coil_ring', 'Coil snap ring', a, (snapring(.0191, .0030, .0014, gap=34, ears=.0022), 'steel'), at((0, 0, -.0154), 40), **M(.100), flex='ac_front_housing', fits='ac_front_housing', fn='Keeps the coil on the nose.', note='Shape from Toyota’s drawing, size by eye.')
L('ac_coil', 'Clutch coil', a, coil, S, **M(.072), src='der', fits='ac_front_housing', flex='ac_harness', fn='Electromagnet. The winding is cast in resin inside a steel ring.', note=E58 + '101 mm across. The punched back plate and its locating pin follow Toyota’s drawing by eye.')
L('ac_elbow_bolt', 'Elbow bolt', a, (screwbolt(.006, .0180, head='cap', n=20), 'dark_steel'), [S @ FL @ xf((s * .0172, 0, .0068 * U1)) for s in (-1, 1)], out=mv(-.245, *(W2 * .062)[:2]), via=[mv(0, *(W2 * .062)[:2])], thread=(.006, .001, .0112), fits='ac_rear_cylinder', src='der', true=1, fn='Two bolts hold the suction elbow.', note='Hexagon socket and spacing read from Toyota’s views. Length by eye.')
L('ac_elbow', 'Suction elbow', a, el, S, out=mv(-.245, *(W2 * .036)[:2]), via=[mv(0, *(W2 * .036)[:2])], fn='The hose with the cold gas joins here.', note='Lean, long sloping head and pipe are scaled from RM915E 55-41, a view at an angle: the shape is good to about 3 mm, the place of the head only to about 10. The bore and the walls are by eye. ' + OPEN)
L('ac_elbow_oring', 'Elbow O-ring', a, (oring(.0092, .00095, n=48, k=12).translate([0, 0, -.0002]), 'rubber'), S @ FL, out=mv(-.245, *(W2 * .016)[:2]), via=[mv(0, *(W2 * .016)[:2])], fits='ac_elbow ac_rear_cylinder', fn='Seals the elbow.', note='Not shown by Toyota. Size by eye.')
L('ac_port_stud', 'Hose stud', a, (stud6, 'steel'), [S @ DP @ xf((*PSTUD, 0)), S @ HD @ xf((np.linalg.norm(OS), 0, 0))], out=[mv(-.245, *(DI * .040)[:2]), mv(-.245, *(W2 * .036 + NH * .030)[:2])], via=[[mv(0, *(DI * .040)[:2]), mv(0, *(W2 * .036 + NH * .030)[:2])]], thread=(.006, .001, .0084), fits='ac_rear_cylinder ac_elbow', true=1, fn='A nut on it holds the hose flange.', note='The hose nuts take 9.8 N·m. It stands out 24 mm and ends in a smooth nose, scaled from RM915E 55-41. Thread by eye. ' + OPEN)
L('ac_relief', 'Pressure relief valve', a, relief, S @ xf((0, -.0560 + .0090 * U1, ZR), z=(0, -1, 0), x=(1, 0, 0)), out=mv(-.325, 0, -.045), via=[mv(0, 0, -.045)], thread=(.010, .00125, .0080), fits='ac_rear_housing', src='est', true=1, fn='Opens by itself if the pressure gets too high.', note='Place read from Toyota’s view from below. Size by eye.')
L('ac_seal_ring', 'Seal snap ring', a, (snapring(.0107, .0026, .0010, gap=40, ears=.0015, inner=True), 'steel'), at((0, 0, -.0018)), **M(.044), flex='ac_front_housing', fits='ac_front_housing', fn='Holds the shaft seal in the nose.', note=I30)
L('ac_seal', 'Shaft seal', a, seal, S, **M(.032), flex='ac_shaft', fits='ac_shaft ac_front_housing', fn='Keeps the gas in where the shaft leaves the compressor.', note=I30)
L('ac_through_bolt', 'Through bolt', a, (screwbolt(.006, .1320, threaded=.024, head='flange', n=16), 'steel'), [at((*polar(BB, q), -.0252)) for q in AB], out=[mv(.150, *polar(.055, q)) for q in AB], via=[mv(.150)], thread=(.006, .001, .0120), fits='ac_rear_housing', true=1, fn='Five long bolts clamp the four castings together.', note='Heads and places follow Toyota’s drawing. Length follows from the drawn castings.', src='der')
L('ac_rear_housing', 'Rear housing', a, rr, S, **M(-.325), src='der', fn='Closes the rear end. The gas is collected in it on its way in and out.', note=E58 + '102 mm across, 23 mm long, with two mounting ears. That the lower ear ends 6.5 mm under the middle of its hole is read from RM915E 55-41. The inside is by eye.')
L('ac_housing_oring', 'Housing O-ring', a, (oring(.0468, .00085, n=96, k=10), 'rubber'), [at((0, 0, J1 - .0002)), S @ xf((0, 0, J2B + .0002), z=(0, 0, -1))], out=[mv(-.012), mv(-.312)], fits='ac_front_housing ac_rear_housing ac_valve_gasket', fn='Seals a housing against its valve plate.', note=I30)
L('ac_valve_gasket', 'Valve plate gasket', a, (vgask, 'gasket'), PACK, out=[mv(-.020), mv(-.303)], fits='ac_housing_oring', fn='Seals the gas chambers from one another. Its bars stop the outlet valves from opening too far.', note=I30)
L('ac_discharge_reed', 'Outlet valve sheet', a, (dreed, 'steel'), PACK, out=[mv(-.027), mv(-.295)], fn='Thin spring steel. Its flaps let the squeezed gas out and close behind it.', note=I30)
L('ac_valve_plate', 'Valve plate', a, (vplate, 'machined'), PACK, out=[mv(-.034), mv(-.287)], src='est', fn='Closes the cylinders. The gas enters and leaves through its holes.', note=I30 + ' The pack is 2.7 mm thick in Toyota’s side view.')
L('ac_suction_reed', 'Inlet valve sheet', a, (sreed, 'steel'), PACK, out=[mv(-.041), mv(-.279)], fn='Thin spring steel. Its tongues bend into the cylinders to let gas in.', note=I30)
L('ac_needle', 'Shaft needle bearing', a, needle, [at((0, 0, C + .0300 + .0070 * U1)), at((0, 0, C - .0300 - .0070 * U1))], out=[mv(-.053), mv(-.268)], fits='ac_shaft ac_front_cylinder ac_rear_cylinder', true=1, fn='The shaft runs in two of these.', note=I30)
L('ac_rear_cylinder', 'Rear cylinder block', a, rear, S, **M(-.240), src='der', fn='Five cylinders. The hoses connect here.', note=E58 + '102 mm across and 48 mm long. Ports and bosses by eye after them. The inside is by eye.')
L('ac_block_oring', 'Block O-ring', a, (oring(.0468, .00085, n=96, k=10), 'rubber'), S @ xf((0, 0, C + .0002), z=(0, 0, -1)), **M(-.232), fits='ac_front_cylinder ac_rear_cylinder', fn='Seals the joint in the middle.', note=I30)
L('ac_thrust', 'Thrust bearing', a, thrust, [at((0, 0, C + HB)), S @ xf((0, 0, C - HB), z=(0, 0, -1))], out=[mv(-.103), mv(-.212)], fits='ac_swash ac_shaft', true=1, fn='Takes the push of the slanted disc.', note=I30)
L('ac_piston', 'Piston', a, [(p_ - band, 'alu'), (band, 'black')], [S @ xf(p, R=rot('z', q)) for p, q in zip(ctr, AC)], out=[mv(-.165, *polar(.045, q)) for q in AC], via=[mv(-.165)], fits='ac_shoe', src='der', true=1, fn='Five pistons with a head at each end make ten cylinders. They slide to and fro as the slanted disc turns.', note='32 mm across with 22 mm of stroke gives the listed 177 cc. How the two are shared out, and the shape, are by eye.')
L('ac_shoe', 'Piston shoe', a, (shoe, 'machined'), [S @ xf(p + s * norm * .0050 * U1, z=s * norm) for p in ctr for s in (1, -1)], out=[mv(-.165 + s * .010, *polar(.020, q)) for q in AC for s in (1, -1)], via=[mv(-.165)], fits='ac_piston ac_swash', true=1, fn='Half a ball. Its flat side glides on the disc, its round side rocks in the piston.', note=I30)
L('ac_swash', 'Swash plate', a, (swash, 'machined'), at((0, 0, C), F0), **M(-.165), fits='ac_shaft', src='est', fn='A disc fixed at a slant on the shaft. As it turns it pushes the pistons to and fro.', note=I30 + ' The slant of 20 degrees follows from the stroke.')
L('ac_shaft', 'Compressor shaft', a, (shaft, 'steel'), S, out=mv(-.165, 0, -.120), via=[mv(-.165), mv(-.330), mv(-.330, 0, -.120)], fits='ac_seal', flex='ac_seal', fn='Turned by the clutch hub.', note=I30)
L('ac_front_cylinder', 'Front cylinder block', a, front, S, **M(-.078), src='der', fn='Five cylinders, and two of the four mounting ears.', note=E58 + '102 mm across and 48 mm long. Its front ear begins 61 mm behind the middle of the belt; a seller lists 57.15 mm from clutch to mounting flange, which speaks against this size, unless it is measured from another face. The inside is by eye.')
L('ac_front_housing', 'Front housing', a, fr, S, **M(0), src='der', fn='Closes the front end. The pulley and the coil sit on its nose.', note=E58 + '102 mm across. The star of ribs and the pockets for the bolt heads follow Toyota’s drawing by eye.')

P5 = 'RM915E 55-'
step(a, ['ac_wire_screw'], 'Take out the screw on top.', back='Fit the screw.', tool='Cross-head screwdriver', src=P5 + '43')
step(a, ['ac_earth_wire', 'ac_wire_bracket'], 'Lift off the earth wire and the wire bracket.', back='Lay the bracket on the ear, with the earth wire on top.', src=P5 + '43', apart=True)
step(a, ['ac_plug_bolt'], 'Undo the two bolts of the plug bracket.', back='Bolt the plug bracket down.', tool='8 mm socket', src=P5 + '44')
step(a, ['ac_harness', 'ac_plug_bracket'], 'Unplug the coil and take off the wiring and its bracket.', back='Fit the bracket and plug the wiring into the coil.', src=P5 + '44', apart=True)
step(a, ['ac_sensor'], 'Pull out the speed sensor.', back='Push the speed sensor in, with oil on its O-ring.')
step(a, ['ac_hub_bolt'], 'Hold the hub with pliers and undo the bolt in the middle.', back='Hold the hub and tighten the bolt in the middle.', tool='10 mm socket, vise pliers', torque=(18, ''), src=P5 + '44 and 45')
step(a, ['ac_hub', 'ac_washer'], 'Pull off the hub. Keep the thin washers behind it.', back='Slide on the washers and the hub. Then measure how far the hub moves when the magnet is switched on: 0.35 to 0.60 mm. Change the washers if it is not right.', care='Never use more than three washers.', tool='Dial gauge', src=P5 + '44 to 46', apart=True)
step(a, ['ac_rotor_ring'], 'Spread the stepped snap ring and lift it off.', back='Fit a new snap ring, bevelled side out.', tool='Snap ring pliers', src=P5 + '44 and 45')
step(a, ['ac_rotor', 'ac_rotor_bearing'], 'Slide the pulley off the nose. Its bearing comes with it and is pressed out afterward.', back='Slide the pulley with its bearing onto the nose.', src=P5 + '44 and 45')
step(a, ['ac_coil_ring'], 'Spread the coil’s snap ring and lift it off.', back='Fit a new snap ring, bevelled side out.', tool='Snap ring pliers', src=P5 + '44 and 45')
step(a, ['ac_coil'], 'Lift off the coil.', back='Fit the coil with its pin between the ribs of the housing.', src=P5 + '44 and 45')
step(a, ['ac_elbow_bolt'], 'From here on Toyota sells the compressor whole. To see inside, undo the two bolts of the suction elbow.', back='Bolt the elbow down.', tool='5 mm hexagon key')
step(a, ['ac_port_stud'], 'Unscrew the two hose studs.', back='Screw in the two hose studs.')
step(a, ['ac_elbow', 'ac_elbow_oring'], 'Lift off the elbow and its O-ring.', back='Fit the elbow on a new O-ring.', apart=True)
step(a, ['ac_relief'], 'Unscrew the relief valve.', back='Screw in the relief valve.', tool='14 mm socket')
step(a, ['ac_seal_ring'], 'Squeeze the snap ring in the nose and take it out.', back='Fit the snap ring in its groove.', tool='Snap ring pliers')
step(a, ['ac_seal'], 'Draw out the shaft seal.', back='Slide a new seal over the shaft, with oil on its lips.')
step(a, ['ac_through_bolt'], 'Undo the five long bolts, a little at a time and crosswise.', back='Tighten the five long bolts evenly and crosswise.', tool='10 mm socket')
step(a, ['ac_rear_housing', ('ac_housing_oring', [1])], 'Take off the rear housing and its O-ring.', back='Fit the rear housing with a new O-ring.')
step(a, [('ac_valve_gasket', [1]), ('ac_discharge_reed', [1]), ('ac_valve_plate', [1]), ('ac_suction_reed', [1])], 'Lift off the rear valve plate with its gasket and its two valve sheets.', back='Stack inlet valve sheet, valve plate, outlet valve sheet and gasket on the rear block.', apart=True)
step(a, [('ac_needle', [1])], 'Take out the rear needle bearing.', back='Push in the rear needle bearing.')
step(a, ['ac_rear_cylinder', 'ac_block_oring'], 'Slide the rear cylinder block off the five pistons, and lift off the O-ring.', back='Lay the O-ring in its groove and slide the rear block over the five pistons.', apart=True)
step(a, [('ac_thrust', [1])], 'Take off the rear thrust bearing.', back='Slide on the rear thrust bearing.')
step(a, ['ac_piston', 'ac_shoe', 'ac_swash', 'ac_shaft'], 'Draw out the shaft with its slanted disc and all five pistons. Then lift the pistons and shoes off the disc.', back='Press the disc onto the shaft, set two shoes and a piston at each of the five places, and slide it all into the front block.', care='Keep each piston with its own shoes.')
step(a, [('ac_thrust', [0])], 'Take out the front thrust bearing.', back='Lay the front thrust bearing in the block.')
step(a, ['ac_front_cylinder', ('ac_needle', [0])], 'Lift off the front cylinder block and take the needle bearing out of it.', back='Push the needle bearing into the front block and set the block on its valve plate.', apart=True)
step(a, [('ac_suction_reed', [0]), ('ac_valve_plate', [0]), ('ac_discharge_reed', [0]), ('ac_valve_gasket', [0]), ('ac_housing_oring', [0])], 'Lift off the front valve plate with its sheets, gasket and O-ring.', back='Lay O-ring, gasket, outlet valve sheet, valve plate and inlet valve sheet on the front housing.', apart=True)
step(a, ['ac_front_housing'], 'What is left is the front housing.', back='Start with the bare front housing.')

mesh_up(__name__, only='ac_wire_screw ac_elbow_bolt ac_port_stud ac_plug_bolt ac_relief ac_through_bolt ac_hub_bolt')
slim(a, .55, ac_rear_housing=1, ac_rear_cylinder=1, ac_front_cylinder=1, ac_front_housing=1, ac_elbow=1, ac_valve_gasket=.8, ac_suction_reed=1, ac_discharge_reed=1, ac_valve_plate=.55, ac_rotor_bearing=.8, ac_shoe=1, ac_piston=.8, ac_shaft=1, ac_swash=1, ac_needle=1, ac_thrust=1, ac_elbow_bolt=.7, ac_hub_bolt=.6, ac_harness=[.8, 1, .4, .8, .4], ac_port_stud=.5)
APART = {'ac_rotor_bearing': 'rings and shields', 'ac_needle': 'a shell and its needles', 'ac_thrust': 'two washers and the needles between them'}
linked(a, 'wire_screw wire_bracket earth_wire hub_bolt=clutch_bolt hub=clutch_hub washer=clutch_washer rotor=clutch_rotor rotor_bearing=clutch_rotor rotor_ring=rotor_snap_ring coil coil_ring=coil_snap_ring front_housing=compressor_body front_cylinder=compressor_body rear_cylinder=compressor_body rear_housing=compressor_body through_bolt=compressor_body elbow=compressor_body')


def moves(say=print):
    """Turn the shaft, let clutch, pistons and shoes follow, and trace the gas. Returns what does not work."""
    bad = []
    q_ = shapes(S, [i for i, p in PIECE.items() if p['asm'] == a])
    spin = lambda m, d: m.rotate([0, 0, float(d)])
    turning = ['ac_shaft', 'ac_swash', 'ac_hub', 'ac_hub_bolt', 'ac_washer']
    still = ['ac_front_housing', 'ac_front_cylinder', 'ac_rear_cylinder', 'ac_rear_housing', 'ac_needle', 'ac_thrust', 'ac_through_bolt', 'ac_suction_reed', 'ac_valve_plate', 'ac_coil', 'ac_coil_ring', 'ac_rotor_ring', 'ac_seal_ring', 'ac_harness', 'ac_elbow']
    I_, body, pad = np.eye(4), U([m for m, _ in geo_of('ac_piston')]), geo_of('ac_shoe')[0][0]
    pose = lambda p=(0, 0, 0), **k: xf(p, **k) @ np.diag([U1, U1, U1, 1.])      # these two are in true millimeters
    clear = 1.
    for d in range(0, -360, -24):
        go = [(i, spin(m, d)) for i in turning for m in q_[i]]
        n_ = rot('z', d) @ norm
        disc_ = next(m for i, m in go if i == 'ac_swash')
        for q in AC:
            c = V(*polar(PC, q), C + ST * U1 * math.cos(math.radians(q - F0 - d)))
            pis, pads = put(body, pose(c, R=rot('z', q))), [put(pad, pose(c + k * n_ * .0050 * U1, z=k * n_)) for k in (1, -1)]
            go += [('ac_piston', pis)] + [('ac_shoe', m) for m in pads]
            for m in pads:
                for other, w in ((pis, 'ac_piston'), (disc_, 'ac_swash')):
                    if shared(m, other) > .05:
                        bad.append('ac_shoe cuts %s by %.2f mm3 at %.0f degrees' % (w, shared(m, other), d))
                    if m.min_gap(other, .002) > .00012:
                        bad.append('ac_shoe is %.2f mm off %s at %.0f degrees' % (1000 * m.min_gap(other, .002), w, d))
            if shared(pis, disc_) > .05:
                bad.append('the disc cuts a piston by %.2f mm3 at %.0f degrees' % (shared(pis, disc_), d))
            clear = min(clear, *(pis.min_gap(m, .03) for m in q_['ac_suction_reed']))
        for i, m in go:
            for j in still:
                v = sum(shared(m, n) for n in q_[j])
                if v > .05:
                    bad.append('%s cuts %s by %.2f mm3 at %.0f degrees' % (i, j, v, d))
        for i in ('ac_rotor', 'ac_rotor_bearing'):
            for j in (('ac_front_housing',) if i == 'ac_rotor' else ()) + ('ac_coil', 'ac_coil_ring', 'ac_hub', 'ac_harness', 'ac_washer', 'ac_through_bolt'):
                v = sum(shared(spin(q_[i][0], d), n) for n in q_[j])
                if v > .05:
                    bad.append('%s cuts %s by %.2f mm3 at %.0f degrees' % (i, j, v, d))
    clear *= K
    if not .0002 < clear < .0010:
        bad.append('the pistons stop %.2f mm short of the valve sheets' % (1000 * clear))
    gap = K * q_['ac_hub'][0].min_gap(q_['ac_rotor'][0], .005)
    if not .00035 <= gap <= .00060:
        bad.append('the hub stands %.2f mm off the pulley, not 0.35 to 0.60' % (1000 * gap))
    air = K * q_['ac_rotor'][0].min_gap(q_['ac_coil'][0], .005)
    # sheets: each hole of the plate is covered on the side its valve closes, and open on the other
    for sheet_, z0, shut, open_, w in ((sreed, 0, [(p, .0036) for p in SUC], [(p, .0020) for p in DIS], 'inlet'), (dreed, .0019, [(p, .0020) for p in DIS], [(p, .0036) for p in SUC], 'outlet')):
        for holes, want in ((shut, 1), (open_, 0)):
            for p, r_ in holes:
                k = z_(p, z0 + .00005, z0 + .00025, r_)
                if abs((k ^ sheet_).volume() / k.volume() - want) > .02:
                    bad.append('the %s valve sheet leaves a hole %s' % (w, 'open' if want else 'covered'))
    k = lambda q, r_, z: (*polar(r_, q), z)
    cap = [put(z_((0, 0), -.0004, .0040, .0140), FL), put(z_(PORT, -.0004, .0040, .0090), DP)]                       # close both ports, or the gas would meet outside. The elbow is looked at on its own
    port = lambda F, p: tuple((F @ np.array([*p, 1.]))[:3])
    low = dict(hose_in=port(FL, (0, 0, -.0060)), crank_room=k(121, .0370, C + .0190), front_in=k(85, .0370, J1 + .0070), rear_in=k(85, .0370, J2B - .0070), front_in_2=k(13, .0370, J1 + .0070), rear_in_2=k(301, .0370, J2B - .0070))
    high = dict(hose_out=port(DP, (*PORT, -.0060)), front_out=k(121, .0200, J1 + .0070), rear_out=k(121, .0200, J2B - .0070), relief=(0, -.0463, ZR))
    o = spaces([m for i, v in q_.items() if i not in ('ac_elbow', 'ac_elbow_bolt', 'ac_elbow_oring') for m in v] + cap, (-.050, -.066, -.162), (.060, .066, .030), {**low, **high, 'outside': (-.049, .064, -.160)}, .0004)
    bad += ['the elbow is blocked near %s' % np.round(p, 3) for p in way[4:-4] if shared(ball(p, .0040), q_['ac_elbow'][0]) > .1]
    bad += ['%s is in metal' % i for i, n in o.items() if not n]
    for word, group in (('cold', low), ('hot', high)):
        if len({o[i] for i in group}) > 1:
            bad.append('the %s side is not joined: %s' % (word, ', '.join('%s %d' % (i, o[i]) for i in group)))
    if len({o['hose_in'], o['hose_out'], o['outside']}) < 3:
        bad.append('cold side, hot side and outside are not apart: %d %d %d' % (o['hose_in'], o['hose_out'], o['outside']))
    say('  compressor: %.0f cc a turn, pistons stop %.2f mm short, hub %.2f mm and coil %.2f mm off the pulley' % (10 * math.pi * BR ** 2 * 2 * ST * 1e6, 1000 * clear, 1000 * gap, 1000 * air))
    return bad

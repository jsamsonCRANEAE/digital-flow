"""Spare: the planetary starter, in case the number on the van's own starter calls for it. To use it, put this file in place of lab/starter.py. Shapes and order follow RM917E 19-1 to 19-6 (this engine). Lengths and diameters are scaled from the sectioned view of the same type in DR012N EG-31 (3MZ-FE), whose one printed length, mounting face to rear end, is 128.1 mm. Toyota's pages stop at the armature, the end frame and the magnetic switch; the clutch, the gears and the inside of the switch follow that section.

Drawn along the shaft: z = 0 is the mounting face, growing toward the end cap."""
from acc_tools import *

S = xf((-.2791, -.1433, .480), R=FB)                            # x rearward, y up, z away from the engine. The pinion rests 2.5 mm behind the flex plate's teeth, at the right distance to mesh with them
at = lambda p=(0, 0, 0), a=0.: S @ xf(p, R=rot('z', a))
nose = lambda p, x=None: S @ xf(p, z=(0, 0, -1), x=x)           # for what comes off toward the flex plate
mv = lambda dz, dx=0., dy=0.: FB @ V(dx, dy, dz)
a = 'starter'
asm(a, 'Starter motor', 'Spins the engine until it fires. The magnetic switch pushes the small gear into the ring gear of the flex plate and turns the motor on at the same moment.', unit=True, note='This is the planetary starter drawn in Toyota’s manual for this engine, as fitted to the Camry. Sellers list an offset type for the 2003 Sienna; the number on the van’s own starter settles it. Sizes are scaled from Toyota’s section of the same type on the 3.3-litre engine.')

DA = 118.6                                                      # which way the switch sits, seen from the end cap
d_, t_ = polar(1, DA), polar(1, DA - 90)
dt = lambda d, t: d_ * d + t_ * t                               # a place given along the line to the switch and across it
so = d_ * .0642                                                 # switch axis, seen from the motor axis
TIE = [polar(.0395, DA + 99.5), polar(.0395, DA - 80.5)]        # the through bolts run outside the yoke
EYES = [polar(.058, DA - 70), polar(.056, DA + 122)]            # mounting holes
SWS = [so + t_ * .0198, so - t_ * .0198]                        # the two screws of the switch
z_ = lambda p, a, b, r, n=28: cyl((p[0], p[1], a), (p[0], p[1], b), r, n=n)
sz = lambda p, a, b, r, r1=None, e=.0008: scyl((p[0], p[1], a), (p[0], p[1], b), r, r1, e)
dbox = lambda d, t, z, s: place(box((0, 0, 0), s), (*dt(d, t), z), rot('z', DA))                          # box with its x toward the switch

# drive housing
foot = [EYES[0], polar(.020, DA + 15), EYES[1], polar(.020, DA + 205)]
h = join(slathe([(.0080, -.0520), (.0206, -.0520), (.0214, -.0512), (.0229, -.0478), (.0247, -.0408), (.0263, -.0309), (.0270, -.0224), (.0272, -.0150), (.0290, -.0134), (.0290, -.0006), (.0368, -.0006), (.0378, .0010), (.0384, .0200), (.0384, .0316), (.0080, .0316)], r=.0008),
         splate(foot, -.0006, .0128, 'xy', .0015, .0110), sz(so, .0117, .0363, .0125, .0236, .0012), sz(so, .0300, .0450, .0242), sbox((*dt(.0410, 0), .0277), (.030, .036, .0320), .005, rot('z', DA)),
         [sz(p, .0120, .0316, .0070, .0064) for p in TIE], [splate([p * .4, p * .95 + V(-p[1], p[0]) * .08, p * .95 - V(-p[1], p[0]) * .08], .0090, .0220, 'xy', .001) for p in TIE], [sz(p, .0300, .0450, .0072) for p in SWS], k=.004)
h = thin(cast(h, .0012, .00005), 9500)
win = lambda e: ext(soft(outline([q for u in [e / np.linalg.norm(e)] for v in [V(-u[1], u[0])] for q in (u * .0325 - v * .0135, u * .0455 - v * .0030, u * .0455 + v * .0030, u * .0325 + v * .0135)]), .0014, 12), -.002, .0068, 'xy')
h -= U([win(e) for e in EYES], z_((0, 0), -.06, -.0510, .0150, 48), z_((0, 0), -.0380, -.0182, .0206, 56), z_((0, 0), -.0183, .0070, .0236, 56), z_((0, 0), .0066, .04, .0345, 72), z_(so, .0145, .03, .0064, 28), dbox(.0320, 0, .0225, (.0600, .0176, .0170)), place(rbox((0, 0, 0), (.0150, .0236, .0260), .0015, 8), (*dt(.0405, 0), .0331), rot('z', DA)), dbox(.0500, 0, .0385, (.0100, .0110, .0170)))
h = faced(h, 'alu_rough', turn([(.0285, -.0128), (.10, -.0128), (.10, 0), (.0285, 0)], n=96), z_((0, 0), -.0512, -.0378, .0185, 56), z_((0, 0), .0308, .07, .0520, 72) - dbox(.0600, 0, .045, (.0470, .0640, .05)), z_((0, 0), .0262, .07, .0362, 96), z_(so, .0440, .07, .0300, 64), z_(so, .0262, .05, .0122, 40), z_(so, .0395, .05, .0152, 48),
          [z_(e, -.01, .03, .0053, 24) for e in EYES], [z_(e, .0120, .03, .0100) for e in EYES], [z_(p, .0100, .0345, .0070) for p in SWS], [z_(p, .02, .06, .0031, 18) for p in SWS])
h = [(m - U([place(drilled(.005, .0165, .0040), (*p, .0308), rot('z', 0)) for p in TIE]), t) for m, t in h]
h = lean(h, .60)

# pinion, its shaft and the one-way clutch
teeth = cog(13, .0028, 1., 1., .06, k=5)
pinion = ext(teeth, -.0667, -.0537, 'xy') ^ turn([(0, -.0667), (.0178, -.0667), (.0211, -.0642), (.0211, -.0545), (.0203, -.0537), (0, -.0537)], n=78)
pinion -= ext(grow2(splined(.0075, 12, .0008), .00006), -.07, -.05, 'xy') + z_((0, 0), -.0570, -.05, .0085, 40)
tube_ = U(ext(splined(.0075, 12, .0008), -.0718, -.0566, 'xy') ^ turn([(0, -.0718), (.0066, -.0718), (.0076, -.0708), (.0076, -.05), (0, -.05)], n=48),
          turn([(0, -.0568), (.0083, -.0568), (.0083, -.0536), (.0098, -.0530), (.0100, -.0526), (.0100, -.0215), (.0092, -.0205), (.0092, -.0085), (.0097, -.0075), (.0097, -.0022), (.0114, -.0020), (.0118, -.0016), (.0118, .0086), (.0114, .0090), (0, .0090)], n=56))
tube_ -= U(turn([(0, -.0510), (.0061, -.0480), (.0061, .02), (0, .02)], n=40), z_((0, 0), -.0045, .02, .0079, 40), turn([(.0063, -.0706), (.0090, -.0706), (.0090, -.0698), (.0063, -.0698)], n=48), turn([(0, -.0730), (.0032, -.0730), (.0016, -.0690), (0, -.0690)], n=24))
RO = [polar(.0144, 72 * i) for i in range(5)]
drum = turn([(.0050, -.0014), (.0213, -.0014), (.0217, -.0010), (.0217, .0118), (.0213, .0122), (.0104, .0122), (.0104, .0191), (.0097, .0191), (.0097, .0202), (.0104, .0202), (.0104, .0218), (.0100, .0222), (.0050, .0222)], n=72) + turn([(.0050, -.0024), (.0075, -.0024), (.0077, -.0022), (.0077, 0), (.0050, 0)], n=48)
wedge = merge([fillet(merge(disc(.00285, (*(p - V(-p[1], p[0]) * .02),), 20), disc(.0027, p, 20), outline([polar(.0113, 72 * i - 22), polar(.0166, 72 * i - 22), polar(.0161, 72 * i + 3), polar(.0113, 72 * i + 9)])), .0004, 8) for i, p in enumerate(RO)])
drum -= ext(merge(wedge, disc(.0120, n=56)) - disc(.0077, n=48), -.0020, .0093, 'xy')
helix = lambda r, z0, z1, g=0.: grow2(splined(r, 10, .0009), g).extrude(z1 - z0, 8, -900 * (z1 - z0), (1, 1)).rotate([0, 0, -900 * z0]).translate([0, 0, z0])
drum -= helix(.0070, -.0030, .0230, .00008) + z_((0, 0), -.01, .03, .0062, 40)
lid_ = plate(disc(.0217, n=64) - disc(.0121, n=48), -.0027, -.0015, .0003)
collar = turn([(.0106, .0206), (.0114, .0206), (.0119, .0222), (.0174, .0222), (.0176, .0224), (.0176, .0229), (.0174, .0231), (.0112, .0231), (.0106, .0216)], n=56)

shaft = turn([(0, -.0462), (.0046, -.0462), (.0052, -.0456), (.0052, -.0045), (.0061, -.0035), (.0061, .0205), (.0068, .0210), (.0068, .0236), (.0060, .0236), (.0060, .0249), (.0068, .0249), (.0068, .0262), (.0090, .0262), (.0090, .0386), (.0211, .0388), (.0215, .0392), (.0215, .0430), (.0211, .0434), (0, .0434)], n=56) + helix(.0070, -.0030, .0205)
NS, NP, NR, MOD = 9, 24, 57, .000915
PC = [polar((NS + NP) * MOD / 2, 120 * i) for i in range(3)]
PB = [120 * i + 180 + 360 / NP * ((120 * i * NS / 360) % 1 - .5) for i in range(3)]                       # how far each planet is turned so its teeth fall between the sun's
shaft += U([turn([(0, .0420), (.0040, .0420), (.0040, .0538), (.0036, .0542), (0, .0542)], (*p, 0), n=24) for p in PC])
shaft -= z_((0, 0), .0275, .06, .0037, 28)
planet = ext(cog(NP, MOD), 0, .0094, 'xy') ^ turn([(0, 0), (.0112, 0), (.0120, .0006), (.0120, .0088), (.0112, .0094), (0, .0094)], n=72)
planet -= z_((0, 0), -.01, .02, .0057, 32)
pbush = turn([(.00406, .0001), (.0057, .0001), (.0057, .0093), (.00406, .0093)], n=32)
gam = (PB[0] * NP / NR) % (360 / NR)
ring_ = turn([(.0112, .0374), (.0240, .0374), (.0240, .0426), (.0301, .0426), (.0305, .0430), (.0305, .0541), (.0301, .0545), (.0112, .0545)], n=96) - ext(cog(NR, MOD, 1.25, 1., -.06).rotate(gam), .0436, .06, 'xy') - z_((0, 0), .0384, .06, .0226, 64)
ring_ += U([place(box((.0317, 0, 0), (.0032, .0080, .0060)), (0, 0, .0500), rot('z', q)) for q in (30, 150, 270)])
middle = turn([(.0091, .0262), (.0361, .0262), (.0361, .0290), (.0341, .0290), (.0341, .0277), (.0110, .0277), (.0104, .0284), (.0104, .0382), (.0091, .0382)], n=88)
rub = plate(disc(.0325, n=72) - disc(.0116, n=40), .0282, .0294, .0002)
dish = turn([(.0290, .0298), (.0290, .0309), (.0124, .0333), (.0124, .0322)], n=64)
cover = plate(disc(.0333, n=72) - disc(.0062, n=40), .0548, .0558, .0002) + turn([(.0062, .0548), (.0080, .0548), (.0080, .0582), (.0062, .0582)], n=48)
lip = [(turn([(.0112, -.0510), (.0166, -.0510), (.0167, -.0508), (.0167, -.0480), (.0159, -.0480), (.0159, -.0502), (.0112, -.0502)], n=56), 'steel'), (turn([(.01005, -.0494), (.0112, -.0509), (.0150, -.0501), (.0150, -.0494), (.0120, -.0496), (.0108, -.0483), (.01005, -.0490)], n=56), 'rubber')]

# armature: square copper bars in a stack of thin sheets. Their bent ends, laid flat on the rear face, are what the brushes rub on
NB = 27
bars = lambda r0, r1, w: merge([outline([(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)]).rotate(360 / NB * i) for i in range(NB)])
A0, A1, FACE = .0665, .0939, .0996
prof = [(.0090, A0)] + [q for i in range(7) for z in [A0 + (A1 - A0) / 7 * i] for q in ((.0236, z), (.0239, z + .0004), (.0239, z + (A1 - A0) / 7 - .0004))] + [(.02365, A1), (.0090, A1)]
stack = (ext(disc(.0239, n=81) - bars(.0150, .03, .0031), A0, A1, 'xy') ^ turn(prof, n=81))
copper = ext(bars(.0152, .0234, .0027), A0 - .0030, FACE - .0012, 'xy') ^ turn([(0, 0), (.0234, 0), (.0234, .2), (0, .2)], n=81)


def swirl(z0, z1, r0, r1, gap, lean_, k=6):
    """Flat ends of the bars: curved strips that lean over as they run toward the shaft."""
    out = []
    for i in range(NB):
        R = np.linspace(r1, r0, k)
        q = lambda s: [polar(r, 360 / NB * i + lean_ * ((r1 - r) / (r1 - r0)) ** 1.2 + s * (180 / NB - math.degrees(gap / 2 / r))) for r in R]
        out.append(outline(q(-1) + q(1)[::-1]))
    return ext(merge(out), z0, z1, 'xy')


ends = swirl(FACE - .0030, FACE + .0033, .0078, .0234, .0007, 26, 8) ^ turn([(0, .09), (.0234, .09), (.0234, FACE - .0006), (.0228, FACE), (.0126, FACE), (.0124, FACE + .0002), (.0124, FACE + .0029), (.0120, FACE + .0033), (.0078, FACE + .0033), (0, FACE + .0033)], n=81)     # the bars turn outward again next to the shaft and stand 3.3 mm above the track
front_ = swirl(A0 - .0068, A0 - .0050, .0100, .0232, .0009, -22) + ext(bars(.0192, .0230, .0025), A0 - .0052, A0 - .0026, 'xy')
filler = turn([(.0060, A1 + .0002), (.0232, A1 + .0002), (.0232, FACE - .0010), (.0122, FACE - .0004), (.0122, FACE + .0022), (.0060, FACE + .0026)], n=60) + turn([(.0060, A0 - .0064), (.0228, A0 - .0064), (.0228, A0 - .0048), (.0060, A0 - .0044)], n=60) + turn([(.0060, A0 - .0046), (.0140, A0 - .0046), (.0140, A0), (.0060, A0)], n=48)
band = U([turn([(.0232, z), (.0239, z), (.0239, z + .0011), (.0232, z + .0011)], n=81) for z in (A1 + .0004, A0 - .0018)])
arm = turn([(0, .0282), (.0030, .0282), (.0034, .0286), (.0034, .0430), (.0028, .0436), (.0028, .0552), (.0044, .0558), (.0050, .0566), (.0062, .0590), (.0062, .1028), (.0051, .1031), (.0051, .1104), (.0040, .1106), (.0040, .1232), (.0036, .1236), (0, .1236)], n=48)
arm = arm - turn([(.0036, .1189), (.0060, .1189), (.0060, .1198), (.0036, .1198)], n=40) - turn([(0, .1216), (.0008, .1226), (.0018, .1237), (0, .1237)], n=20)
arm = arm + (ext(cog(NS, MOD, slim=.10), .0437, .0545, 'xy') ^ turn([(0, .0437), (.0044, .0437), (.0051, .0444), (.0051, .0545), (0, .0545)], n=44))

# yoke: steel tube with magnets, narrow booster magnets in clips between them, and a thin steel sleeve that holds them
yoke = turn([(.0337, .0292), (.0356, .0292), (.0360, .0296), (.0360, .1030), (.0356, .1034), (.0337, .1034)], n=96)
notch = lambda w, z0, z1: dbox(.0350, 0, (z0 + z1) / 2, (.0120, w, z1 - z0))
yoke -= notch(.0150, .0985, .11) + notch(.0120, .02, .0322)
magnet = plate(sector(.0252, .0336, -21, 21, 14), .0612, .0988, .0006)
boost = plate(sector(.0254, .0312, -5.6, 5.6, 4), .0617, .0983, .0004)
clip = plate(sector(.0314, .0320, -7.4, 7.4, 4), .0615, .0985, .0002) + U([place(box((.0288, 0, 0), (.0062, .0006, .0360)), (0, 0, .0800), rot('z', s * 6.9)) for s in (-1, 1)]) + U([place(box((.0328, 0, 0), (.0020, .0006, .0360)), (0, 0, .0800), rot('z', s * 4.6)) for s in (-1, 1)])
sleeve = turn([(.0246, .0602), (.0336, .0602), (.0336, .0608), (.0250, .0608), (.0250, .0990), (.0246, .0993)], n=84)

# brushes and what holds them
BA = [DA + 45 + 90 * i for i in range(4)]
hold = plate(soft(disc(.0326, n=80) - disc(.0131, n=48), .0006), .1125, .1152, .0004)
well = lambda w, l, z0, z1: U([place(box((0, 0, 0), (l, w, z1 - z0)), (*polar(.0185, q), (z0 + z1) / 2), rot('z', q)) for q in BA])
hold += well(.0098, .0118, .1014, .1154)
hold -= well(.0073, .0095, .10, .1141) + U([place(box((0, 0, 0), (.0100, .0022, .0100)), (*polar(.0245, q), .1065), rot('z', q)) for q in BA])
HS = [polar(.0270, q) for q in (DA - 6, DA - 32, DA + 175)]
hold += U([z_(p, .1125, .1234, .0036, 20) for p in HS])
hold -= U([place(drilled(.004, .0080, .0040), (*p, .1234)) for p in HS])
grom = place(rbox((0, 0, 0), (.0070, .0144, .0118), .0010, 6), (*dt(.0335, 0), .1096), rot('z', DA)) + plate(soft(sector(.0362, .0384, DA - 19, DA + 19, 14), .0005, 8), .0990, .1215, .0004)
bus = plate(sector(.0270, .0310, DA - 52, DA + 52, 20), .1110, .1122, .0002)
bus2 = plate(sector(.0270, .0310, DA + 128, DA + 232, 20), .1110, .1122, .0002)
field, main = so - d_ * .0140, so + d_ * .0130
braid = [(*dt(.0304, 0), .1106), (*dt(.0345, 0), .1100), (*dt(.0388, 0), .1096), (*dt(.0412, 0), .1088), (*dt(.0436, 0), .1083)]
lead = bundle(catmull([V(*p) for p in braid], 3), .00062, HEX7[1:] + [(3.7 * math.cos(q), 3.7 * math.sin(q)) for q in np.arange(9) * 2 * np.pi / 9], 4, 1.)
lead += plate(merge(disc(.0066, field, 32), ear(dt(.0402, 0), field, .0022, .0040, 14)) - disc(.0042, field, 28), .1074, .1088, .0002) + U([box((*dt(.0412, s * .0022), .1088), (.0040, .0008, .0032), rot('z', DA)) for s in (-1, 1)])
brush = plate(outline([(-.0045, -.0033), (.0045, -.0036), (.0045, .0036), (-.0045, .0033)]), FACE, FACE + .0090, .0002)
tail = lambda s: bundle(catmull([(.0040, 0, FACE + .0064), (.0062, 0, FACE + .0070), (.0074, s * .0014, FACE + .0084), (.0084, s * .0030, FACE + .0100), (.0092, s * .0044, FACE + .0113)], 3), .00030, HEX7, 5, .8)
bspring = spring(.0028, .00035, .0052, 4.5, 7, 16)

# end frame and its small parts
e_ = join(slathe([(.0060, .1281), (.0336, .1281), (.0360, .1258), (.0360, .1026), (.0330, .1026), (.0330, .1236), (.0060, .1236)], r=.0010), [splate([p, p * .74 + V(-p[1], p[0]) * .22, p * .74 - V(-p[1], p[0]) * .22], .1110, .1250, 'xy', .0010, .0046) for p in TIE], sz((0, 0), .1095, .1270, .0126), k=.002)
e_ = thin(cast(e_, .0010, .00004), 5600) - U(place(rbox((0, 0, 0), (.0120, .0148, .0190), .0010, 6), (*dt(.0345, 0), .1062), rot('z', DA)))
endf = faced(e_, 'alu_rough', box((0, 0, .0936), (.2, .2, .0200)), z_((0, 0), .10, .1236, .0332, 80) - z_((0, 0), .1080, .13, .0127, 56), z_((0, 0), .1080, .1097, .0140, 48), z_((0, 0), .10, .1180, .0110, 56), z_((0, 0), .11, .14, .0100, 48), z_((0, 0), .1236, .14, .0106, 48), [z_(p, .1250, .14, .0056) for p in TIE], [z_(p, .10, .14, .0028, 18) for p in TIE], [z_(p, .11, .14, .0023, 16) for p in HS], [z_(p, .1262, .14, .0046, 20) for p in HS])
endf = lean(endf, .66)
capp = turn([(0, .1302), (.0110, .1302), (.0118, .1294), (.0118, .1285), (.0114, .1283)] + [q for i in range(3) for z in [.1280 - i * .0015] for q in ((.0105, z), (.0100, z - .0005), (.0105, z - .0010))] + [(.0088, .1238), (.0088, .1287), (0, .1287)], n=60)

# magnetic switch
case = turn([(.0120, .0440), (.0238, .0440), (.0242, .0444), (.0242, .0861), (.0236, .0879), (.0224, .0881), (.0221, .0869), (.0228, .0857), (.0228, .0480), (.0120, .0480)], n=88) + turn([(.0120, .0399), (.0147, .0399), (.0150, .0402), (.0150, .0442), (.0120, .0442)], n=56)
case -= U([place(drilled(.006, .0041, .0041), (*(p - so), .0440), rot('x', 180)) for p in SWS])
bobbin = turn([(.0118, .0482), (.0224, .0482), (.0224, .0492), (.0128, .0492), (.0128, .0678), (.0224, .0678), (.0224, .0688), (.0118, .0688)], n=64)


def wound(r0, r1, z0, z1, n, d):
    return turn([(r0, z0)] + [q for i in range(n) for z in [z0 + (z1 - z0) / n * i] for q in ((r1 - d, z), (r1, z + (z1 - z0) / n * .33), (r1, z + (z1 - z0) / n * .67))] + [(r1 - d, z1), (r0, z1)], n=40)


pull, holdw = wound(.0128, .0172, .0493, .0677, 6, .0005), wound(.0173, .0219, .0493, .0677, 11, .0004)
core_ = turn([(.0024, .0672), (.0105, .0672), (.0114, .0681), (.0114, .0690), (.0226, .0690), (.0226, .0729), (.0060, .0729), (.0060, .0717), (.0024, .0717)], n=64)
pl = turn([(0, .0273), (.0111, .0273), (.0114, .0276), (.0114, .0530), (.0094, .0552), (.0046, .0552), (.0046, .0345), (0, .0345)], n=48)
pl = pl + turn([(0, .0156), (.0040, .0156), (.0046, .0162), (.0046, .0280), (0, .0280)], n=36) - place(box((-.0080, 0, .0222), (.0200, .0140, .0050)), (0, 0, 0), rot('z', DA))
prs = spring(.0040, .00045, .0322, 12, 6, 12)
rod = turn([(0, .0622), (.0018, .0622), (.0021, .0627), (.0021, .0801), (.0032, .0801), (.0032, .0811), (0, .0811)], n=24)
rod_in = turn([(.0022, .0739), (.0065, .0739), (.0065, .0757), (.0040, .0757), (.0040, .0781), (.0022, .0781)], n=32) + turn([(.0022, .0782), (.0055, .0782), (.0055, .0797), (.0022, .0797)], n=32)
mover = plate(disc(.0140, n=48) - disc(.0041, n=24) - merge([outline([(-.02, s * .0080), (.02, s * .0080), (.02, s * .03), (-.02, s * .03)]).rotate(DA) for s in (-1, 1)]), .0759, .0777, .0003)
csp = spring(.0036, .0004, .0052, 3, 7, 14)
tcap = turn([(0, .0843), (.0219, .0843), (.0222, .0847), (.0222, .0857), (.0218, .0869), (.0218, .1040), (.0208, .1050), (0, .1050)], n=72)
half = CS.square([.05, .05]).translate([.0030, -.025]).rotate(DA)
tcap += plate(soft(disc(.0206, n=64) ^ half, .0012, 12), .1040, .1130, .0006)
CN = -t_ * .0138 - d_ * .0060                                   # small plug, from the switch axis
tub = lambda w, t, r: soft(outline([(-w, -t), (w, -t), (w, t), (-w, t)]), r, 12)
tcap += plate(tub(.0075, .0062, .0016).rotate(DA + 90).translate(list(CN)), .1040, .1210, .0005)
tcap -= ext(tub(.0062, .0049, .0010).rotate(DA + 90).translate(list(CN)), .1090, .13, 'xy') + U([z_(p - so, .08, .15, .0041, 24) for p in (main, field)]) + U([z_(p - so, .08, .0873, .0070, 32) for p in (main, field)]) + z_((0, 0), .08, .0896, .0036, 20)
blade = place(box((0, 0, .1135), (.0063, .0008, .0130)), (*CN, 0), rot('z', DA + 90))
gask = turn([(.0215, .0828), (.0227, .0828), (.0227, .0842), (.0215, .0842)], n=64)
term = lambda tip: turn([(0, .0823), (.0066, .0823), (.0068, .0827), (.0068, .0863), (.0050, .0872), (.0039, .0874), (.0039, tip - .0170), (0, tip - .0170)], n=40) + thread(.008, .00125, tip - .0172, tip, 15)
tnut = hexnut(.008, h=.0022, flange=False, n=18)
lnut = hexnut(.008, n=18)

# lever: a forked foot, two leaf springs and a pin to swing on
fork = merge(ear((.0110, .0132), (.0170, .0100), .0030, .0042, 16), ear((.0110, -.0132), (.0170, -.0100), .0030, .0042, 16), outline([(.0160, -.0120), (.0220, -.0070), (.0300, -.0055), (.0300, .0055), (.0220, .0070), (.0160, .0120)])) - disc(.0110, n=48)
fork = plate(soft(fillet(fork, .0012, 12), .0006, 10), .0145, .0202, .0007) + U([place(rbox((0, 0, 0), (.0056, .0032, .0074), .0008, 6), (.0095, s * .0133, .0176)) for s in (-1, 1)]) - z_((0, 0), 0, .03, .0110, 48)
strip = lambda P: ext(strap(catmull([V(d, z, 0) for d, z in P], 5), .0005), -.0042, .0042, 'xz')
leaf = strip([(.0250, .0160), (.0360, .0168), (.0450, .0162), (.0540, .0176), (.0600, .0200)]) + strip([(.0250, .0192), (.0375, .0205), (.0510, .0211), (.0616, .0222)]) + cyl((.0638, -.0044, .0222), (.0638, .0044, .0222), .0022, n=24) + cyl((.0398, -.0098, .0230), (.0398, .0098, .0230), .0025, n=24)
piv = rbox((.0405, 0, .0305), (.0142, .0230, .0190), .0014, 12) - U(box((.0405, 0, .0230), (.03, .0136, .0240)), cyl((.0398, -.0100, .0230), (.0398, .0100, .0230), .0027, n=24), box((.0398, 0, .0210), (.0054, .0200, .0060)), z_((0, 0), .0259, .06, .0364, 72))

# ---- placing ---------------------------------------------------------------------------------------------------------
SC = 'Scaled from Toyota’s section of the same type: '
OFF = d_ * .070
swy = lambda dz: dict(out=mv(dz, *OFF), via=[mv(.070), mv(.070, *OFF)], flex='sta_brush_holder')       # the switch's own row, set off to the side
sw = S @ xf((*so, 0))
low = lambda dz: dict(out=mv(dz, 0, -.112), via=[mv(.108), mv(.108, 0, -.112)])                              # gears and clutch: a row below the motor
L('sta_cap', 'End cap', a, (capp, 'rubber'), S, out=mv(.268), fits='sta_end_frame', src='der', fn='Keeps dirt out of the rear bearing.', note=SC + '23.6 mm across. The ribs follow the overhaul page by eye.')
L('sta_snap', 'Snap ring', a, (snapring(.0037, .0013, .0007, 58, .0011), 'steel'), S @ xf((0, 0, .1190)), out=mv(.256), flex='sta_armature', fn='Holds the armature shaft in the end frame.', note='Only one size is Toyota’s: once fitted, the ends may stand 5.0 mm apart at the most. The rest is by eye.')
L('sta_washer', 'Plate washer', a, (washer(.0041, .0085, .0009, n=36), 'steel'), S @ xf((0, 0, .1180)), out=mv(.246), fn='Takes the rub between the snap ring and the bearing.', note='Toyota names it. Size by eye.')
L('sta_through_bolt', 'Through bolt', a, (screwbolt(.005, .1080, threaded=.0190, head='flange', n=14), 'steel'), [S @ xf((*p, .1250)) for p in TIE], out=[mv(.200, *(p * .55)) for p in TIE], via=[mv(.112)], thread=(.005, .0008, .0143), fits='sta_housing', src='der', fn='Two long bolts clamp the end frame and the yoke to the drive housing.', note='Torque from Toyota. ' + SC + 'the free part between housing and head, about 95 mm. The thread is by eye.')
L('sta_holder_screw', 'Brush holder screw', a, (screwbolt(.004, .0090, head='pan', n=14), 'steel'), [S @ xf((*p, .1262)) for p in HS], out=mv(.236), thread=(.004, .0007, .0062), fits='sta_brush_holder', fn='Three screws hold the brush holder to the end frame.', note='Number and place follow Toyota’s drawings. Size by eye.')
L('sta_end_frame', 'Commutator end frame', a, endf, S, out=mv(.218), src='der', fn='Closes the rear of the motor and carries the end of the armature shaft.', note=SC + '72 mm across, and its rear face stands 128.1 mm from the mounting face, which is the one printed length. Lugs and screw heads follow the overhaul pages.')
L('sta_bearing_rear', 'Rear bearing', a, lean(bearing(.0040, .0110, .0070, shield=True), .5), S @ xf((0, 0, .1143)), out=mv(.196), fits='sta_end_frame', src='der', fn='The end of the armature shaft turns in it.', note=SC + '8 mm bore, 22 mm outside, 7 mm wide, a standard ball bearing size.')
L('sta_brush_holder', 'Brush holder and lead', a, [(hold, 'black'), (U(bus, bus2), 'copper'), (grom, 'rubber'), (lead, 'copper')], S, out=mv(.178), fits='sta_brush', fn='Guides the four brushes. Its braided lead brings the current from the magnetic switch.', note='The lead, its rubber and the four guides follow Toyota’s sketches. Sizes by eye.')
L('sta_brush_spring', 'Brush spring', a, (bspring, 'steel'), [S @ xf((*polar(.0185, q), FACE + .0090)) for q in BA], out=mv(.160), fits='sta_brush_holder sta_brush', fn='Presses a brush onto the commutator.', note='By eye.')
L('sta_brush', 'Brush', a, [(brush, 'friction'), (tail(1), 'copper')], [S @ xf((*polar(.0185, q), 0), R=rot('z', q)) for q in BA], out=mv(.152), src='der', fits='sta_brush_holder', fn='Carbon and copper block that feeds the spinning armature.', note='The 9.0 mm length when new is Toyota’s, and so is the 4.0 mm limit. Width and thickness are by eye.')
L('sta_yoke', 'Yoke', a, [(yoke, 'dark_steel'), (sleeve, 'steel')], S, out=mv(.135), src='der', fn='Steel tube that holds the magnets and closes their field.', note=SC + '72 mm across, 74 mm long, wall 2.3 mm. The notches follow the overhaul page by eye.')
L('sta_magnet', 'Main magnet', a, (magnet, 'iron'), [at((0, 0, 0), DA + 30 + 60 * i) for i in range(6)], out=[mv(.135, *(polar(.026, DA + 30 + 60 * i))) for i in range(6)], via=[mv(.135)], fits='sta_yoke', fn='Six of these push the armature round.', note='Layout from Toyota’s drawing of this type, which shows them 60 degrees apart. Sizes by eye.')
L('sta_boost_magnet', 'Interpolar magnet', a, (boost, 'iron'), [at((0, 0, 0), DA + 60 * i) for i in range(6)], out=[mv(.135, *(polar(.026, DA + 60 * i))) for i in range(6)], via=[mv(.135)], fits='sta_magnet_clip', src='der', fn='Narrow magnets between the main ones add to their field.', note=SC + 'about 37 mm long and 5 mm thick. Width by eye.')
L('sta_magnet_clip', 'Magnet clip', a, (clip, 'steel'), [at((0, 0, 0), DA + 60 * i) for i in range(6)], out=[mv(.135, *(polar(.040, DA + 60 * i))) for i in range(6)], via=[mv(.135)], fits='sta_yoke', fn='Holds an interpolar magnet between two main ones.', note='Shape from Toyota’s drawing of this type. Size by eye.')
L('sta_armature', 'Armature', a, [(stack, 'dark_steel'), (U(copper, ends, front_), 'copper'), (filler, 'black'), (band, 'aged'), (arm, 'steel')], S, out=mv(.030), fits='sta_bearing_rear', src='der', fn='The spinning part of the motor. Square copper bars sit in a stack of thin steel sheets, and their flat ends are the commutator.', note='The ring next to the shaft stands 3.3 mm above the brush track, Toyota’s figure for a new one. ' + SC + 'stack 48 mm across and 27.4 mm long. The number of bars is by eye. The engine book reads the stack as 44 mm; in the section that is the line between the two layers of bars.')
# gears, clutch and lever
L('sta_gear_cover', 'Gear cover plate', a, (cover, 'steel'), S, **low(.307), fn='Keeps brush dust out of the gears.', note='Its flat face shows in Toyota’s drawing of the housing. Size by eye.')
L('sta_planet', 'Planet gear', a, [(planet, 'machined'), (pbush, 'brass')], [S @ xf((*p, .0443), R=rot('z', q)) for p, q in zip(PC, PB)], **low(.302), fits='sta_shaft', src='der', fn='Three of these roll around inside the ring gear and slow the motor down, which makes it stronger.', note=SC + '9 mm wide, 24 mm across, on a circle of 15 mm radius. Teeth chosen to fit that: 24 here, 9 on the motor, 57 on the ring, so the motor turns 7.3 times for one turn of the pinion.')
L('sta_ring_gear', 'Ring gear', a, (ring_, 'machined'), S, **low(.286), src='der', fn='Stands still while the planet gears roll around in it.', note=SC + 'width and diameter. Tooth count and lugs by eye.')
L('sta_cushion', 'Cushion spring', a, (dish, 'steel'), [S, S @ xf((0, 0, .0035))], out=[low(.274)['out'], low(.281)['out']], via=low(0)['via'], src='der', fn='Dished washers that let the ring gear slip a little when the pinion hits hard.', note='Two dished washers show in Toyota’s section. Size scaled from it, shape by eye.')
L('sta_cushion_plate', 'Friction plate', a, (rub, 'steel'), S, **low(.272), fn='The dished washers press on it.', note='By eye.')
L('sta_middle', 'Center bracket', a, (middle, 'steel'), S, **low(.258), src='der', fn='Pressed plate between the housing and the yoke. Its sleeve carries the output shaft.', note=SC + '1.5 mm thick, 72 mm across.')
L('sta_shaft', 'Output shaft and planet carrier', a, (shaft, 'steel'), S, **low(.224), fits='sta_clutch_drum', flex='sta_clutch_drum', src='der', fn='Turned by the planet gears. Its slanted splines screw the clutch forward as it starts to turn.', note=SC + '100 mm long, 18 mm in the bracket, 10.4 mm in the pinion shaft. Splines by eye.')
L('sta_shaft_ring', 'Shaft snap ring', a, (snapring(.0061, .0028, .0010, 60, .0010), 'steel'), S @ xf((0, 0, .0237)), **low(.148), flex='sta_shaft', fits='sta_shaft', fn='Keeps the output shaft in the center bracket.', note='By eye.')
L('sta_pivot', 'Lever pivot block', a, (piv, 'rubber'), S @ xf(R=rot('z', DA)), **low(.126), fits='sta_lever', fn='Holds the lever’s pin and seals the housing.', note='By eye.')
L('sta_lever', 'Drive lever', a, [(fork, 'black'), (leaf, 'steel')], S @ xf(R=rot('z', DA)), **low(.115), fits='sta_pivot sta_clutch_drum', src='der', fn='Swings on its pin: the switch pulls one end and the other pushes the clutch and the small gear toward the flex plate.', note=SC + 'its pin sits 40 mm above the shaft and its hook 64 mm. The two leaf springs show there too. Widths by eye.')
L('sta_collar', 'Clutch collar', a, [(collar, 'steel'), (oring(.0103, .0005, n=36, k=8).translate([0, 0, .01915]), 'steel')], S, **low(.100), fits='sta_clutch_drum', flex='sta_clutch_drum', fn='The lever pushes and pulls the clutch by it. A wire ring keeps it on.', note='Shows in Toyota’s section. Size by eye.')
L('sta_clutch_drum', 'Clutch drum', a, (drum, 'steel'), S, **low(.092), fits='sta_shaft', src='der', fn='Driven by the slanted splines. Inside it five rollers wedge tight one way and run free the other way.', note=SC + '43.4 mm across. Wedge pockets by eye.')
L('sta_roller', 'Clutch roller', a, (turn([(0, 0), (.0022, 0), (.0026, .0004), (.0026, .0101), (.0022, .0105), (0, .0105)], n=28), 'chrome'), [S @ xf((*p, -.0013)) for p in RO], **low(.075), fits='sta_clutch_drum sta_clutch_tube', src='der', fn='Grips the pinion shaft when the motor drives, and lets go when the engine runs faster than the starter.', note=SC + '5.2 mm across, 10.5 mm long. The number is by eye.')
RSP = [xf((*polar(.0141, 72 * i - 12.8), .0040), z=(*polar(1, 72 * i - 12.8 - 90), 0)) for i in range(5)]
L('sta_roller_spring', 'Roller spring', a, (spring(.0014, .0002, .0032, 4, 6, 12), 'steel'), [S @ T for T in RSP], **low(.075), fits='sta_clutch_drum sta_roller', fn='Nudges a roller into its wedge.', note='By eye.')
L('sta_clutch_cover', 'Clutch cover plate', a, (lid_, 'steel'), S, **low(.070), fits='sta_clutch_drum', fn='Keeps the rollers in the drum.', note='Shows in Toyota’s section. Size by eye.')
L('sta_clutch_tube', 'Pinion shaft', a, (tube_, 'steel'), S, **low(.052), fits='sta_roller', src='der', fn='The rollers turn it, and it carries the pinion on its splines.', note=SC + '81 mm long, 20 mm in the bearing. Splines by eye.')
L('sta_bearing', 'Front bearing', a, lean(bearing(.0100, .0185, .0090), .6), S @ xf((0, 0, -.0433)), **low(.012), fits='sta_housing sta_clutch_tube', src='der', fn='Carries the pinion shaft in the nose of the housing.', note=SC + '20 mm bore, 37 mm outside, 9 mm wide, a standard ball bearing size.')
L('sta_seal', 'Nose seal', a, lip, S, **low(.004), fits='sta_housing sta_clutch_tube', src='der', fn='Keeps dust and water out of the nose.', note='Shows in Toyota’s section. Size scaled from it.')
L('sta_pinion_ring', 'Pinion snap ring', a, (snapring(.0064, .0013, .0006, 60, .0009), 'steel'), nose((0, 0, -.0699)), out=.034, flex='sta_clutch_tube', fits='sta_clutch_tube', fn='Keeps the pinion on its shaft.', note='By eye.')
L('sta_stop', 'Stop collar', a, (turn([(.0077, -.0695), (.0090, -.0695), (.0092, -.0693), (.0092, -.0670), (.0077, -.0670)], n=48), 'steel'), S, out=mv(-.026), fits='sta_clutch_tube', src='der', fn='The pinion rests against it.', note='Shows in Toyota’s section. Size scaled from it.')
L('sta_pinion', 'Pinion', a, (pinion, 'steel'), S, out=mv(-.018), fits='sta_clutch_tube', src='der', fn='The small gear that turns the flex plate. Its front edges are cut back so it slips into mesh.', note=SC + '42 mm across, 13 mm wide, front face 67 mm ahead of the mounting face. Its 13 teeth are what that diameter gives with the flex plate’s tooth size.')
L('sta_housing', 'Drive housing', a, h, S, out=mv(0), src='der', fn='Bolts the starter to the transmission case and carries the pinion.', note=SC + 'nose 52 mm long, 57 mm across at the mounting face and 43 mm at the tip, switch axis 64 mm from the motor axis. Ears, windows and lugs follow the overhaul pages by eye.')
# magnetic switch
L('sta_lead_nut', 'Lead wire nut', a, (lnut, 'steel'), S @ xf((*field, .1089)), out=mv(.245, *OFF), via=[mv(.030), mv(.030, *OFF)], thread=(.008, .00125, .0072), fits='sta_stud_motor', fn='Holds the motor’s lead on the magnetic switch.', note='Torque from Toyota. Size by eye.')
L('sta_switch_nut', 'Terminal nut', a, (tnut, 'copper'), [S @ xf((*main, .1131)), S @ xf((*field, .1051))], **swy(.232), thread=(.008, .00125, .0022), fits='sta_stud_motor sta_stud_battery sta_switch_cap', fn='Clamps a contact stud in the cap.', note='By eye.')
L('sta_switch_cap', 'Switch cap', a, [(tcap, 'black'), (blade, 'brass')], sw, **swy(.212), fits='sta_stud_motor sta_stud_battery', src='der', fn='Carries the two heavy contacts and the small plug from the ignition switch.', note=SC + 'length and the place of the two studs. The plug follows the overhaul page by eye.')
L('sta_stud_battery', 'Battery stud', a, (term(.1253), 'copper'), S @ xf((*main, 0)), **swy(.168), src='der', fn='The battery cable bolts to it. Inside, its flat head is one of the two contacts.', note='Place and length scaled from Toyota’s section. Head by eye.')
L('sta_stud_motor', 'Motor stud', a, (term(.1175), 'copper'), S @ xf((*field, 0)), **swy(.168), src='der', fn='The motor’s lead bolts to it. Inside, its flat head is the other contact.', note='Place and length scaled from Toyota’s section. Head by eye.')
L('sta_switch_seal', 'Switch cap gasket', a, (gask, 'rubber'), sw, **swy(.162), fits='sta_switch_case sta_switch_cap', fn='Seals the cap against water.', note='By eye.')
L('sta_contact', 'Moving contact', a, (mover, 'copper'), sw, **swy(.162), fits='sta_contact_rod', fn='A copper disc that bridges the two studs and starts the motor.', note='By eye.')
L('sta_contact_rod', 'Contact rod', a, [(rod, 'steel'), (rod_in, 'black')], sw, **swy(.152), fits='sta_contact_spring', fn='The plunger pushes it, and it pushes the contact disc.', note='By eye.')
L('sta_contact_spring', 'Contact return spring', a, (csp, 'steel'), S @ xf((*so, .0705)), **swy(.132), fits='sta_contact_rod sta_switch_core', fn='Pulls the contact disc away from the studs again.', note='By eye.')
L('sta_switch_core', 'Fixed core', a, (core_, 'iron'), sw, **swy(.126), fits='sta_switch_case', fn='The iron the plunger is pulled toward.', note='By eye.')
L('sta_switch_coil', 'Pull-in and hold-in coils', a, [(bobbin, 'white'), (pull, 'copper'), (holdw, 'copper')], sw, **swy(.112), fn='The thick inner winding pulls the plunger in. The thin outer one is enough to hold it there.', note='Toyota tests both windings. Size by eye.')
L('sta_switch_case', 'Switch case', a, (case, 'dark_steel'), sw, **swy(.066), fits='sta_switch_screw', src='der', fn='Steel cup that closes the magnetic field around the coils.', note=SC + '48 mm across, 48 mm long.')
L('sta_switch_screw', 'Switch screw', a, (screwbolt(.006, .0130, head='flange', af=.008, n=16), 'steel'), [nose((*p, .0345)) for p in SWS], out=.045, thread=(.006, .001, .004), fits='sta_switch_case', fn='Two screws hold the magnetic switch to the drive housing.', note='Torque and the flanged head are Toyota’s. Size by eye.')
L('sta_plunger', 'Plunger', a, (pl, 'steel'), sw, out=mv(.010, *OFF), via=[mv(.070), mv(.070, *OFF)], flex='sta_brush_holder sta_lever', src='der', fn='Iron rod that the coils pull in. Its hook moves the drive lever.', note=SC + '23 mm across, 40 mm long with the hook.')
L('sta_plunger_spring', 'Return spring', a, (prs, 'steel'), S @ xf((*so, .0347)), out=mv(.040, *OFF), via=[mv(.070), mv(.070, *OFF)], fits='sta_plunger sta_switch_core', flex='sta_brush_holder', fn='Pushes the plunger back when the key is let go.', note='Toyota names it. Size by eye.')

q = 'RM917E 19-'
step(a, ['sta_lead_nut'], 'Undo the nut that holds the motor’s lead on the magnetic switch.', back='Put a little grease on the nut and tighten it over the lead.', tool='12 mm socket', torque=(6.5,), src=q + '2')
step(a, ['sta_switch_screw'], 'Undo the two screws of the magnetic switch, from the pinion side.', back='Tighten the two screws of the magnetic switch.', tool='8 mm socket or cross-head screwdriver', torque=(7.5,), src=q + '2')
step(a, ['sta_switch_nut', 'sta_switch_cap', 'sta_stud_battery', 'sta_stud_motor', 'sta_switch_seal', 'sta_contact', 'sta_contact_rod', 'sta_contact_spring', 'sta_switch_core', 'sta_switch_coil', 'sta_switch_case'], 'Slide the magnetic switch off its plunger. It is crimped shut and replaced whole; here it is spread out to show the inside.', back='Slide the magnetic switch over the return spring and the plunger.', src=q + '2')
step(a, ['sta_plunger_spring', 'sta_plunger'], 'Take out the return spring, then unhook the plunger from the drive lever.', back='Grease the plunger and its hook, hang it on the drive lever and add the return spring.', src=q + '2')
step(a, ['sta_cap'], 'Pry out the end cap.', back='Press in the end cap.', tool='Flat screwdriver', src=q + '2')
step(a, ['sta_snap'], 'Spread the snap ring and lift it off the shaft.', back='Fit a new snap ring. Its ends may stand no more than 5.0 mm apart.', tool='Snap ring pliers', src=q + '2')
step(a, ['sta_washer'], 'Take off the plate washer.', back='Grease the plate washer and lay it over the shaft.', src=q + '2')
step(a, ['sta_through_bolt'], 'Undo the two through bolts.', back='Tighten the two through bolts.', tool='8 mm socket', torque=(6.0,), src=q + '2')
step(a, ['sta_holder_screw'], 'Undo the three screws that hold the brush holder.', back='Tighten the three brush holder screws.', tool='Cross-head screwdriver')
step(a, ['sta_end_frame', 'sta_bearing_rear'], 'Pull off the end frame with its bearing.', back='Fit the end frame, with the lead’s rubber in its cutout.', src=q + '2')
step(a, ['sta_brush_holder', 'sta_brush_spring', 'sta_brush'], 'Lift off the brush holder. Its four brushes and springs come with it.', back='Set the brush holder down square on the commutator.', care='Toyota sells the end frame and the brushes as one piece.', src=q + '4')
step(a, ['sta_yoke', 'sta_magnet', 'sta_boost_magnet', 'sta_magnet_clip'], 'Draw the yoke off the armature. The magnets pull hard.', back='Slide the yoke over the armature, with its cutouts in line.', src=q + '5')
step(a, ['sta_armature'], 'Pull the armature out of the gears.', back='Grease the shaft and slide it in until the teeth mesh.', src=q + '3')
step(a, ['sta_gear_cover'], 'Lift off the gear cover plate.', back='Fit the gear cover plate.')
step(a, ['sta_planet'], 'Lift the three planet gears off their pins.', back='Grease the three planet gears and slide them onto their pins.')
step(a, ['sta_ring_gear', 'sta_cushion', 'sta_cushion_plate', 'sta_middle', 'sta_shaft', 'sta_shaft_ring'], 'Draw the output shaft out of the clutch, together with the center bracket and the ring gear. A snap ring holds them together.', back='Fit the snap ring behind the center bracket, then screw the output shaft into the clutch.')
step(a, ['sta_pinion_ring'], 'Spread the snap ring at the tip of the pinion shaft and take it off.', back='Fit a new snap ring.', tool='Snap ring pliers')
step(a, ['sta_stop'], 'Slide off the stop collar.', back='Slide on the stop collar.')
step(a, ['sta_pinion'], 'Slide the pinion off its shaft.', back='Slide the pinion onto its shaft.')
step(a, ['sta_pivot'], 'Pull out the pivot block of the drive lever.', back='Push the pivot block over the lever’s pin.')
step(a, ['sta_lever', 'sta_collar', 'sta_clutch_drum', 'sta_roller', 'sta_roller_spring', 'sta_clutch_cover', 'sta_clutch_tube'], 'Lift out the drive lever and the clutch together. The clutch is pressed together and replaced whole; here it is spread out to show the five rollers.', back='Hook the lever’s fork in the groove of the clutch and set both in the housing, pinion shaft first.')
step(a, ['sta_bearing', 'sta_seal'], 'Press the bearing and the seal out of the nose of the housing.', back='Press in a new seal and a new bearing.', tool='Press')
step(a, ['sta_housing'], 'What is left is the drive housing.', back='Start with the bare drive housing.')

linked(a, 'cap=end_cap snap=snap_ring washer=plate_washer through_bolt end_frame bearing_rear=end_frame brush_holder=end_frame holder_screw=end_frame brush=end_frame brush_spring=end_frame yoke armature planet=planet_gears ring_gear=planet_gears lever=drive_lever pinion housing=drive_housing lead_nut switch_case=solenoid switch_screw=solenoid_screw plunger plunger_spring')

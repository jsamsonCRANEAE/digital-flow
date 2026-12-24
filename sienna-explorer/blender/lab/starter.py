"""Starter of the 2003 Sienna, opened up: the offset type (Denso 'RA', 1.4 kW), with an idler gear between the motor and the clutch and the magnetic switch in line with the pinion.

Lengths, diameters and the stepped section follow Toyota's drawing of this type in DR012N EG-31, scaled on the 128.1 mm printed for the planetary type beside it. What the drawing does not show is what is usual for this Denso type, by eye.

Drawn along the pinion shaft: z = 0 is the mounting face, growing toward the end cover; +y points from the pinion shaft to the motor."""
from acc_tools import *

# Place: the A541E gearbox, not the U140E of the 2002 US Camry. Its bell is drawn square on from the engine side (Australian Camry book 40-14, D27652); laid over eight known bolts (mean error 1.6 mm)
# the starter's opening stands 171.8 mm from the crank, 48.1 degrees above the front. With a 13-tooth pinion that leaves a ring gear of 122 to 124 teeth, and only 122 pass through the 156 mm radius of the bell.
PMOD, PN, FAR, RISE = .0025, 13, .1704, 48.1                    # the pinion: module, teeth, how far its shaft stands from the crank, and how high above the front. The first three go with the ring gear in crank.py (122 teeth) and change together
TURN = 81.                                                      # which way the motor sits from the pinion, seen from the end cover: puts the front ear where the same book shows the bell from the driver's end (40-20, Q05417). 19-22, B01274, has the motor above the pinion too. Good to 10 degrees
S = xf((-.107 - FAR * math.cos(math.radians(RISE)), -.1433, .470 + FAR * math.sin(math.radians(RISE))), R=FB @ rot('z', TURN - 90))      # x rearward, y up, z away from the engine, then turned. The pinion rests about 3 mm behind the flex plate's teeth
at = lambda p=(0, 0, 0), a=0., R=None: S @ xf(p, R=rot('z', a) if R is None else R)
nose = lambda p, x=None: S @ xf(p, z=(0, 0, -1), x=x)           # for what comes off toward the flex plate
mv = lambda dz, dx=0., dy=0.: S[:3, :3] @ V(dx, dy, dz)
a = 'starter'
asm(a, 'Starter motor', 'Spins the engine until it fires. The magnetic switch pushes the small gear into the ring gear of the flex plate and turns the motor on at the same moment.', unit=True,
    note='Sellers list this offset type for the 2003 Sienna; the number on the van’s own starter settles it. Outside and section are scaled from Toyota’s drawing of the type (DR012N EG-31); no page that opens it up was at hand, so the inside of the switch, the coils and the brush gear are by eye.')

YM, YI = .0622, .04065                                          # motor shaft and idler gear, measured from the pinion shaft
EYES = [polar(.0671, 18.1), polar(.0552, 206.5)]                # mounting holes. 122 mm apart, as sellers list for this starter (OEX DXS460, for the Camry MCV20 and MCV36 with this engine); the front one from Q05417 (55 mm from the opening), and the other then falls on the boss drawn there, 68 +/-6 mm on the other side: 122 +/-6. An oblique view of the starter (19-26, B01158) gives 112 +/-5. The engine-side view of the bell (D27652) shows neither hole
TIE = [V(s * .0410, .0637) for s in (-1, 1)]                    # through bolts, beside the yoke
SCR = [polar(.0395, -38), polar(.0395, 152)]                    # screws between the housing and the switch
LID = [polar(.0258, q) for q in (60, 120, 270)]                 # screws of the switch cover
ENDS = [V(0, YM - .0189), V(0, YM + .0189)]                     # screws of the end cover
ZT = .0905                                                      # both main terminals stand here
z_ = lambda p, a, b, r, n=28: cyl((p[0], p[1], a), (p[0], p[1], b), r, n=n)
sz = lambda p, a, b, r, r1=None, e=.0008: scyl((p[0], p[1], a), (p[0], p[1], b), r, r1, e)
O, MO, IO = (0, 0), (0, YM), (0, YI)
mot = lambda m: m.translate([0, YM, 0])
hull2 = lambda *c: CS.batch_hull([disc(r, p, 56) for r, p in c])
pts = lambda cs: np.asarray(max(cs.to_polygons(), key=len))

# ---- gears: module 1.25, teeth 9 : 25 : 40, which gives the drawn shaft distances and every drawn diameter ----
MOD = .00125
G9, G25, G40 = cog(9, MOD, 1.26, .99, -.08, k=5), cog(25, MOD, k=4), cog(40, MOD, k=4)


def meshing(fixed, gear, n, p):
    """Turn a gear at p until its teeth fall into the gaps of its neighbour."""
    return min(np.arange(0, 360 / n, 360 / n / 240), key=lambda q: (fixed ^ gear.rotate(float(q)).translate([float(p[0]), float(p[1])])).area())


QI = meshing(G40, G25, 25, IO)
QM = meshing(G25.rotate(float(QI)).translate([0, YI]), G9, 9, MO)

# ---- drive housing ----
h = join(slathe([(.0100, -.0445), (.0226, -.0445), (.0239, -.0428), (.0242, -.0160), (.0242, -.0102), (.0256, -.0092), (.0256, .0010), (.0325, .0010), (.0325, .0280), (.0100, .0280)], r=.0006),
         [splate([EYES[0], polar(.022, 60), polar(.022, -30)], -.0004, .0124, 'xy', .0012, .0108), splate([EYES[1], polar(.022, 160), polar(.022, 250)], -.0004, .0124, 'xy', .0012, .0108)],
         sz(IO, 0, .0262, .0079), splate(pts(hull2((.0325, O), (.0215, IO), (.0132, MO))), .0078, .0280, 'xy', .0014), sz(MO, .0150, .0280, .0132, .0248, .0006), srod((0, .021, -.0060), (0, .0370, .0060), .0060),
         [sz(p, .0112, .0280, .0072, e=.0006) for p in SCR], [splate([p, p * .6 + V(-p[1], p[0]) * .2, p * .6 - V(-p[1], p[0]) * .2], .0150, .0280, 'xy', .0008, .0030) for p in SCR], k=.004)
h = thin(cast(h, .0012, .00005), 9500)
h = faced(h, 'alu_rough', z_(O, -.06, -.0395, .0162, 64), z_(O, -.0400, -.0380, .0112, 48), z_(O, -.0385, -.0262, .0210, 72), z_(O, -.0263, -.0028, .02115, 72), z_(O, -.0030, .0054, .0214, 64), z_(O, .0053, .04, .0273, 96),
          z_(IO, .0140, .04, .0178, 72), z_(IO, .0016, .04, .00475, 32), z_(MO, .0100, .04, .0082, 48), box((0, .02, .0362), (.2, .2, .0200)), turn([(.0290, -.0200), (.10, -.0200), (.10, 0), (.0290, 0)], n=96),
          [z_(e, -.01, .03, .0053, 24) for e in EYES], [z_(e, .0120, .03, .0100) for e in EYES], [z_(p, -.01, .0130, .0068) for p in SCR], [z_(p, 0, .03, .0034, 20) for p in SCR], n=6500)

# ---- pinion and one-way clutch ----
pinion = ext(cog(PN, PMOD, 1.52, .67, -.46, k=6), -.0663, -.0534, 'xy') ^ turn([(0, -.0663), (.0176, -.0663), (.0202, -.0640), (.0202, -.0546), (.0192, -.0534), (0, -.0534)], n=78)      # long, stout teeth, as on starters: 40.1 mm across the tips, 29.2 at the foot, tips 1 mm wide, 0.17 mm of play in the ring gear
pinion += turn([(0, -.0540), (.0160, -.0540), (.0145, -.0523), (.0105, -.0520), (.0105, -.0434), (.0101, -.0430), (0, -.0430)], n=56)
pinion -= ext(grow2(splined(.0074, 12, .0008), .00006), -.07, -.04, 'xy')
helix = lambda r, dep, z0, z1, g=0.: grow2(splined(r, 10, dep), g).extrude(z1 - z0, 5, -900 * (z1 - z0), (1, 1)).rotate([0, 0, -900 * z0]).translate([0, 0, z0])      # left-handed: the sleeve turns counterclockwise seen from the pinion and screws the shaft forward
pshaft = U(ext(splined(.0074, 12, .0008), -.0708, -.0436, 'xy') ^ turn([(0, -.0720), (.0066, -.0708), (.0074, -.0700), (.0074, -.04), (0, -.04)], n=48), turn([(0, -.0720), (.0056, -.0720), (.0064, -.0712), (.0064, -.0700), (0, -.0700)], n=40),
           turn([(0, -.0437), (.0070, -.0437), (.0074, -.0433), (.0074, -.0262), (.0068, -.0256), (.0068, 0), (0, 0)], n=48), helix(.0095, .0010, -.0005, .0107))
pshaft -= U(turn([(0, -.0206), (.0030, -.0190), (.00435, -.0176), (.00435, .0080), (.0057, .0103), (.0057, .02), (0, .02)], n=40), turn([(.0062, -.0698), (.0090, -.0698), (.0090, -.0690), (.0062, -.0690)], n=48))
sleeve = turn([(0, -.0425), (.0096, -.0425), (.0100, -.0421), (.0100, -.0265), (.0114, -.0261), (.0114, .0028), (.0125, .0032), (.0125, .0268), (.0113, .0270), (.0113, .0284), (.0100, .0285), (.0100, .0371), (.0096, .0375), (0, .0375)], n=72)
sleeve -= U(z_(O, -.05, -.0260, .0075, 48), z_(O, -.0261, .0125, .0086, 48), z_(O, .0120, .0355, .0070, 40), z_(O, .03, .05, .0031, 28), helix(.0095, .0010, -.0262, .0120, .00008))
RO = [polar(.0160, 72 * i) for i in range(5)]
cam = [(18, .01825), (14, .01867), (10, .01902), (6, .01932), (2, .01957), (0, .01967), (-3, .0198), (-6, .0199), (-10, .0201), (-15, .0202), (-20, .0202), (-24, .0200)]
pocket = lambda i: soft(outline([polar(.0110, 72 * i + 18)] + [polar(r, 72 * i + q) for q, r in cam] + [polar(.0110, 72 * i - 24)]), .0011, 12)       # narrow end counterclockwise: the gear, turning clockwise seen from the end cover, drives the roller into it
cgear = ext(G40, .0118, .0261, 'xy') ^ turn([(0, .0118), (.0250, .0118), (.0264, .0127), (.0264, .0252), (.0250, .0261), (0, .0261)], n=80)
cgear += turn([(.0100, .0103), (.0236, .0103), (.0239, .0106), (.0239, .0122), (.0100, .0122)], n=80)
cgear -= ext(fillet(merge(disc(.01262, n=72), *[pocket(i) for i in range(5)]), .0005, 8), .0, .0236, 'xy') + z_(O, .0, .04, .0128, 72)
ccover = turn([(.0129, .0068), (.0244, .0068), (.0252, .0076), (.0252, .0120), (.0241, .0120), (.0241, .0101), (.0129, .0101)], n=80)
cwash = turn([(.0127, .0053), (.0155, .0053), (.0155, .0066), (.0127, .0066)], n=56)

# ---- idler gear ----
idler = (ext(G25, .0145, .0260, 'xy') ^ turn([(0, .0145), (.0160, .0145), (.0170, .0152), (.0170, .0253), (.0160, .0260), (0, .0260)], n=75)) - z_(O, 0, .04, .01064, 64)
idpin = turn([(0, .0018), (.0040, .0018), (.0047, .0026), (.0047, .0340), (.0041, .0348), (0, .0348)], n=40)
RP = [polar(.00764, 72 * i) for i in range(5)]
idcage = turn([(.0050, .0145), (.0103, .0145), (.0103, .0166), (.0050, .0166)], n=56) + (ext(sector(.0066, .0088, 0, 360, 48), .0160, .0258, 'xy') - U([z_(p, .0168, .03, .00302, 24) for p in RP]))

# ---- body of the magnetic switch: one casting with the front bracket of the motor ----
b = join(splate(pts(hull2((.0325, O), (.0215, IO), (.0232, MO))), .0244, .0395, 'xy', .0006), sz(MO, .0244, .0415, .0217, .0391, .0006), slathe([(.0100, .0300), (.0250, .0300), (.0250, .1040), (.0100, .1040)], r=.0006), sbox((0, -.0161, .0665), (.0354, .0322, .0750), .0030),
         sbox((0, .0300, .0620), (.0280, .0140, .0560), .0030), scyl((-.0180, 0, ZT), (-.0330, 0, ZT), .0123, .0112, .0012), [sz(p, .0880, .1040, .0052) for p in LID], [sz(p, .0262, .0410, .0074, e=.0006) for p in TIE], [sz(p, .0244, .0440, .0072, e=.0006) for p in SCR],
         [splate([p, V(p[0] * .5, p[1] - .012), V(p[0] * .5, p[1] + .012)], .0270, .0392, 'xy', .0008, .0040) for p in TIE], [splate([p, p * .6 + V(-p[1], p[0]) * .2, p * .6 - V(-p[1], p[0]) * .2], .0244, .0420, 'xy', .0008, .0030) for p in SCR], k=.004)
b = thin(cast(b, .0012, .00005), 11500)
rad = lambda q, r, a, b, n=28: cyl(tuple(polar(a, q, ZT)), tuple(polar(b, q, ZT)), r, n=n)                         # along a terminal, out from the switch axis
body = faced(b, 'alu_rough', z_(O, 0, .0275, .0273, 80), z_(IO, 0, .0272, .0180, 64), z_(IO, 0, .0350, .00475, 32), z_(O, .02, .0378, .01858, 72), z_(O, .03, .06, .0150, 56), z_(O, .0405, .12, .0222, 88), z_(MO, 0, .0300, .0098, 48), z_(MO, .0294, .06, .0160, 72), box((0, .02, .0162), (.2, .2, .0200)), [z_(p, .0395, .06, .0085) for p in TIE],
             z_(MO, .0395, .12, .0374, 96), z_(MO, .0395, .0425, .0430, 96) ^ box((0, .0840, .0410), (.1200, .1000, .0100)), z_(MO, .0386, .11, .0300, 88), mot(turn([(.0195, .0368), (.0319, .0368), (.0319, .0380), (.0337, .0380), (.0337, .0400), (.0195, .0400)], n=96)), box((0, 0, .1120), (.09, .09, .0200)), rad(180, .0066, .015, .06), rad(270, .0066, .015, .06), rad(180, .0090, .015, .0217, 40), rad(270, .0090, .015, .0217, 40), cyl((-.0326, 0, ZT), (-.06, 0, ZT), .0200, n=40), box((0, -.0372, ZT), (.06, .0100, .0190)),
             [z_(p, .02, .0378, .0026, 18) for p in SCR], n=8000, holes=[tap_in(S, xf((*p, .0395)), .006, .0132) for p in TIE] + [tap_in(S, xf((*p, .0262), z=(0, 0, -1)), .006, .0140) for p in SCR] + [tap_in(S, xf((*p, .1020)), .005, .0056) for p in LID])

# ---- inside the switch ----
score = turn([(.0058, .0387), (.0117, .0387), (.0119, .0390), (.0119, .0407), (.0219, .0407), (.0219, .0445), (.0117, .0445), (.0117, .0595), (.0108, .0605), (.0058, .0605)], n=72)
bobbin = turn([(.0118, .0446), (.0218, .0446), (.0218, .0460), (.0127, .0460), (.0127, .0748), (.0218, .0748), (.0218, .0762), (.0118, .0762)], n=72)


def wound(r0, r1, z0, z1, n, d):
    """A layer of wire seen from outside: a tube with one ridge per turn."""
    return turn([(r0, z0)] + [q for i in range(n) for z in [z0 + (z1 - z0) / n * i] for q in ((r1 - d, z), (r1, z + (z1 - z0) / n * .33), (r1, z + (z1 - z0) / n * .67))] + [(r1 - d, z1), (r0, z1)], n=32)


WA = (200, 20, 236)                                             # where the windings leave the spool: to terminal C, to the iron, to the plug
pull, holdw = wound(.0127, .0166, .0461, .0747, 13, .0006), wound(.0167, .0206, .0461, .0747, 19, .0004)
W50 = catmull([polar(.0198, WA[2], .0740), polar(.0198, WA[2], .0800), polar(.0198, WA[2], .0915), V(-.0122, -.0225, .0957), V(-.0112, -.0320, .0990), V(-.0050, -.0462, .1034)], 8)
duct = pipe(W50[8:], .0011, 10)
body = [(m - duct, t) for m, t in body]
wires_ = U(z_(polar(.0186, WA[0]), .0740, .0792, .0006, 10), z_(polar(.0198, WA[1]), .0740, .0764, .0006, 10), pipe(W50, .0006, 8))
spole = turn([(.0112, .0763), (.0219, .0763), (.0219, .0780), (.0112, .0780)], n=72) - z_(polar(.0186, WA[0]), .07, .08, .0014, 16) - z_(polar(.0198, WA[2]), .07, .08, .0014, 16)
sdisc = plate(disc(.0219, n=72) - disc(.0112, n=56) - disc(.0014, polar(.0186, WA[0]), 16) - disc(.0014, polar(.0198, WA[2]), 16), .0781, .0791, .0002)
plunger = turn([(0, .0750), (.0100, .0750), (.0108, .0760), (.0108, .0888), (.0100, .0896), (.0046, .0896), (.0046, .0990), (.0040, .0996), (0, .0996)], n=56) + turn([(0, -.0096), (.0018, -.0096), (.0022, -.0090), (.0022, .0760), (0, .0760)], n=28)
plunger -= turn([(.0040, .0972), (.0060, .0972), (.0060, .0980), (.0040, .0980)], n=36)
plunger += turn([(.0038, .0972), (.0066, .0972), (.0066, .0979), (.0038, .0979)], n=40) - box((.0070, 0, .0976), (.0060, .0062, .0030))    # clip in the groove; the spring presses the insulator with the ring against it
moving = plate(disc(.0150, n=56) - disc(.00705, n=44), .0944, .0961, .0003)
minsul = turn([(.0048, .0931), (.0098, .0931), (.0098, .0944), (.0071, .0944), (.0071, .09722), (.0048, .09722)], n=44)
mspring = spring(.0062, .00035, .0034, 2.5, 6, 14, .5)
rspring = spring(.0045, .00055, .0376, 13, 7, 14)

# contacts: a pad across the end of the coil, a leg along the wall and a stud through it. Drawn with the stud along +z, the pad toward +x
CZ = .0791                                                      # the pads lie on the insulating disc
cpad = plate(soft(sector(.0113, .0196, -24, 24, 9), .0012, 8), CZ, CZ + .0024, .0003) + box((.0186, 0, CZ + .0095), (.0024, .0110, .0190))
stud_ = lambda tip: place(turn([(0, 0), (.0062, 0), (.0062, .0012), (.0040, .0020), (.0040, tip - .0122), (0, tip - .0122)], n=32) + thread(.008, .00125, tip - .0124, tip, 18), (.0186, 0, ZT), frame((1, 0, 0)))
contact = lambda tip: cpad + stud_(tip)
bush = turn([(.0041, -.0008), (.0088, -.0008), (.0088, .0003), (.0065, .0003), (.0065, .0110), (.0041, .0110)], n=44)
lnut, tnut = hexnut(.008, flange=False, n=20), hexnut(.008, h=.0050, flange=False, n=20)
scover = turn([(0, .1175), (.0085, .1175), (.0105, .1158), (.0105, .1072), (.0200, .1054), (.0200, .0992), (.0219, .0992), (.0219, .1000), (.0207, .1000), (.0207, .1015), (.0219, .1015), (.0219, .1020), (.0266, .1020), (.0270, .1024), (.0270, .1068), (.0264, .1074), (.0170, .1088), (.0144, .1106), (.0124, .1152), (.0122, .1187), (.0113, .1195), (0, .1195)], n=88)
scover += U([plate(disc(.0056, p, 28), .1020, .1074, .0004) for p in LID]) + plate(disc(.0205, n=64) ^ CS.square([.05, .0292]).translate([-.025, -.0088]), .1060, .1101, .0006)
scover -= duct + U([z_(p, .10, .12, .0027, 18) for p in LID]) + U([z_(p, .1074, .12, .0056, 28) for p in LID]) + z_(MO, .09, .13, .0374, 96) + z_(O, .1000, .1158, .0104, 56)
lidseal = oring(.02145, .00074, 1., 72, 10)

# plastic shroud round the battery terminal, with the plug from the ignition switch in its lower rear corner. Outline from the drawing, z against y
prof = [(.0830, -.0326), (.1022, -.0326), (.1022, -.0290), (.1192, -.0290), (.1192, -.0486), (.1030, -.0486), (.0996, -.0451), (.0967, -.0451), (.0967, -.0416), (.0955, -.0408), (.0830, -.0408)]
yz = lambda P, w: ext(outline([(y, z) for z, y in P]), -w, w, 'yz')
block = yz(prof, .0150) - box((0, -.0372, ZT), (.0236, .0062, .0110)) - box((0, -.0400, ZT), (.0200, .0200, .0126)) - box((0, -.0362, .1100), (.0250, .0120, .0300)) - box((.0100, -.0465, .1090), (.0300, .0070, .0300))
block += box((0, -.0432, .1090), (.0290, .0010, .0190))
block -= z_(LID[2], .0995, .125, .0064) + rad(270, .0044, .02, .05) + box((-.0050, -.0463, .1130), (.0140, .0034, .0200)) + box((-.0050, -.0480, .1090), (.0050, .0040, .0034)) + mot(cyl((0, 0, .09), (0, 0, .13), .0100, n=20))
block -= pipe(W50, .0007, 8)
blade = box((-.0050, -.0463, .1090), (.0063, .0008, .0140))

# ---- motor: four wound coils on iron shoes in a steel tube ----
yoke = turn([(.0319, .0395), (.0369, .0395), (.0371, .0397), (.0371, .0478), (.0365, .0481), (.0365, .0487), (.0371, .0490), (.0371, .0982), (.0365, .0985), (.0365, .0990), (.0371, .0993), (.0371, .1053), (.0369, .1055), (.0319, .1055)], n=112)
LEAD = 205.                                                     # where the motor's lead leaves the yoke, seen from the end cover
yoke -= place(box((.0345, 0, .1025), (.0120, .0116, .0080)), (0, 0, 0), rot('z', LEAD))
label = plate(sector(.0370, .0374, 136, 163, 10), .0542, .0852, .0001)                                       # the maker's plate, left blank


def bent(cs, z0, z1, r0, r1, c=.0004, step_=.0022):
    """A flat plate (arc length against z) rolled to a curve round the motor shaft, between radii r0 and r1."""
    v, f = arrays(plate(cs, r0, r1, c).refine_to_length(step_))
    q, rm = v[:, 0] / ((r0 + r1) / 2), v[:, 2]
    return solid(np.column_stack([rm * np.cos(q), rm * np.sin(q), v[:, 1]]), f)


ZC = .0705
slab = lambda s, z, r: soft(CS.square([2 * s, 2 * z], True), r, 10).translate([0, ZC])
pole = bent(slab(.0078, .0178, .0016), 0, 0, .0252, .03195) + plate(soft(sector(.0242, .0254, -35, 35, 22), .0004, 6), .0372, .1033, .0004)
NT = 7
turn_ = lambda i, g=0.: slab(.0083 + .00148 * i - g, .0186 + .00196 * i - g, .0016 + .0013 * i)
TAGS = [place(rbox((.0282, 0, .1010), (.0022, .0040, .0054), .0004), (0, 0, 0), rot('z', a)) for a in (-10, 10)]
coilf = U(TAGS + [bent(turn_(i + 1, .00022) - turn_(i), 0, 0, .0260, .0313, .0003, .0060) for i in range(NT)])
paper = bent(turn_(NT, .0006) - turn_(0, -.0003), 0, 0, .0264, .0309, .0003, .0080)
eye_ = V(-.0364, 0, ZT)                                         # ring of the lead, on the motor terminal
gp = polar(.0360, LEAD) + V(0, YM)
BF = (45, 225)                                                  # the two brushes fed by the coils; the other two are grounded
strapf = mot(U([plate(sector(.0264, .0298, *q, 26), .1036, .1045, .0002) for q in ((187, 263), (98, 172), (278, 352), (7, 83))], plate(sector(.0264, .0298, 41, 240, 60), .1048, .1056, .0002), plate(sector(.0264, .0298, 41, 49), .1040, .1052, .0002), place(box((.0300, 0, .1041), (.0090, .0060, .0010)), (0, 0, 0), rot('z', LEAD))))
grom = mot(place(rbox((.0357, 0, .1024), (.0078, .0114, .0062), .0010, 8), (0, 0, 0), rot('z', LEAD)))
path = catmull([V(gp[0] + .0016, gp[1] + .0007, .1024), V(gp[0] - .0040, gp[1] - .0030, .1018), V(gp[0] - .0078, gp[1] - .0110, .1000), V(-.0420, .0260, .0960), V(-.0390, .0160, .0925), V(-.0368, .0090, ZT)], 4)
braid = bundle(path, .00075, HEX7[1:] + [(3.7 * math.cos(q), 3.7 * math.sin(q)) for q in np.arange(9) * 2 * np.pi / 9], 5, 1.) + pipe(path, .0017, 8, smooth=False)
lug = place(plate(merge(disc(.0072, n=36), ear((0, .0096), (0, .003), .0030, .0050, 16)) - disc(.0042, n=28), -.0006, .0006, .0002), eye_, np.column_stack([(0, 0, 1), (0, 1, 0), (-1, 0, 0)]))
boot = place(turn([(0, .0136), (.0092, .0136), (.0104, .0124), (.0110, .0016), (.0116, .0008), (.0116, 0), (.0096, 0), (.0093, .0110), (0, .0116)], n=52), (-.0342, 0, ZT), frame((-1, 0, 0))) - pipe(path, .0040, 12, smooth=False)

# armature
NB = 28
bars = lambda r0, r1, w: merge([outline([(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)]).rotate(360 / NB * i) for i in range(NB)])
A0, A1 = .0507, .0885
lam = [(.0090, A0)] + [q for i in range(6) for z in [A0 + (A1 - A0) / 6 * i] for q in ((.0233, z), (.0236, z + .0004), (.0236, z + (A1 - A0) / 6 - .0004))] + [(.0233, A1), (.0090, A1)]
stack = ext(disc(.0236, n=84) - bars(.0150, .0225, .0026) - bars(.02, .03, .0012), A0, A1, 'xy') ^ turn(lam, n=84)
slotc = ext(bars(.0152, .0224, .0022), A0 - .0010, A1 + .0010, 'xy')
slotp = ext(bars(.0151, .0225, .00255), A0 - .0006, A1 + .0006, 'xy')


def ends(z0, d, z1, lean_):
    """End turns: from every slot an outer wire leans one way and an inner wire the other, and they meet at the far end."""
    out = []
    for r0, r1, s in ((.0214, .0208, 1), (.0174, .0180, -1)):
        for i in range(NB):
            t = np.linspace(0, 1, 5)
            q = 360 / NB * i + s * lean_ * t ** 1.3
            out.append(pipe([polar(r0 + (r1 - r0) * u, w, z0 + d * (z1 - z0) * u) for u, w in zip(t, q)], .0014, 6, smooth=False))
    return U(out)


wires = U(ends(A0, 1, .0414, 40), ends(A1, 1, .1012, 38), [pipe([polar(.0196, 360 / NB * i, .1000), polar(.0192, 360 / NB * i, .1062)], .0012, 5, smooth=False) for i in range(NB)], [pipe([polar(.0211, 360 / NB * i + 20, .0416), polar(.0196, 360 / NB * i + 20, .0404), polar(.0178, 360 / NB * i + 20, .0416)], .0013, 5, smooth=False) for i in range(NB)])
tape = turn([(.0085, .0425), (.0160, .0425), (.0165, .0500), (.0165, A0), (.0085, A0)], n=56) + turn([(.0085, A1), (.0165, A1), (.0160, .0990), (.0155, .1060), (.0085, .1060)], n=56)
comm = turn([(.0118, .1058), (.0196, .1058), (.0200, .1062), (.0200, .1088), (.0196, .1092), (.0151, .1092), (.0150, .1093), (.0150, .1290), (.0146, .1296), (.0118, .1296)], n=112)
comm -= ext(bars(.0144, .03, .0007), .10, .14, 'xy')
cbase = turn([(.0085, .1060), (.0119, .1060), (.0119, .1294), (.0085, .1294)], n=56) + turn([(.0110, .1063), (.0194, .1063), (.0194, .1087), (.01435, .1092), (.01435, .1289), (.0110, .1289)], n=56)
arm = turn([(0, .0290), (.0071, .0290), (.0075, .0293), (.0075, .0384), (.0086, .0386), (.0086, .1300), (.0060, .1302), (.0060, .1327), (.0040, .1328), (.0040, .1398), (.0036, .1402), (0, .1402)], n=48)
arm += (ext(G9.rotate(float(QM)), .0120, .0292, 'xy') ^ turn([(0, .0120), (.0062, .0120), (.0072, .0130), (.0072, .0292), (0, .0292)], n=54)) + turn([(0, .0265), (.0044, .0265), (.0060, .0276), (.0071, .0290), (0, .0292)], n=40)
arm -= turn([(0, .0119), (.0014, .0119), (0, .0136)], n=20) + turn([(0, .1384), (.0014, .1403), (0, .1403)], n=20)

# brushes and what holds them
BA = [45 + 90 * i for i in range(4)]
FACE = .0150
brush = ext(CS.square([.0155, .0066]).translate([FACE, -.0033]) - disc(FACE, n=112), .1118, .1272, 'xy')
brush -= box((FACE + .0155, 0, .1195), (.0024, .0070, .0030))
tailf = bundle(catmull([(FACE + .0100, 0, .1268), (FACE + .0106, .0006, .1280), (FACE + .0112, .0036, .1285), (FACE + .0125, .0064, .1258), (.0283, .0070, .1180), (.0281, .0064, .1100), (.0281, .0060, .1054)], 3), .00034, HEX7, 5, 1.6)
tail = bundle(catmull([(FACE + .0100, 0, .1268), (FACE + .0106, .0004, .1282), (FACE + .0100, .0030, .1292), (FACE + .0076, .0062, .1294), (FACE + .0050, .0090, .1290)], 3), .00034, HEX7, 5, .8)
hold = plate(soft(merge(disc(.0312, n=88) - disc(.0168, n=56), *[disc(.0035, polar(.0189, q), 24) for q in (90, 270)]), .0004), .1300, .1312, .0003) - U([place(box((.0250, 0, .1300), (.0136, .0072, .0100)), (0, 0, 0), rot('z', q)) for q in BA])
hold += U([z_(polar(.0189, q), .1262, .1302, .0035, 24) for q in (90, 270)])
well = lambda q: place(box((.0243, 0, .1206), (.0110, .0084, .0190)) - box((.0243, 0, .1195), (.0200, .00676, .0158)), (0, 0, 0), rot('z', q))
hold += U([well(q) for q in BA if q not in BF])
hold -= U([tap_in(S, xf((*polar(.0189, q), .1312)), .004, .0080) for q in (90, 270)])
POST = polar(.0236, -30)                                        # the coil of each brush spring, seen with its brush on +x
post = lambda q: z_(polar(.0236, q - 30), .1160, .1304, .0016, 16)
hold += U([post(q) for q in BA if q not in BF])
holdi = U([well(q) + post(q) for q in BF])
t = np.linspace(0, 1, 60)
sp = [POST + (.0019 + .0034 * u) * V(math.cos(-2 * math.pi * 3.6 * u + 1.9), math.sin(-2 * math.pi * 3.6 * u + 1.9)) for u in t]
arm_ = catmull([V(*sp[-3], 0), V(*sp[-1], 0), V(FACE + .0162, -.0050, 0), V(FACE + .01571, 0, 0), V(FACE + .0164, .0016, 0)], 4)[4:, :2]
bspring = ext(strap(np.vstack([sp[:-1], arm_]), .00022), .1172, .1218, 'xy')

# end cover of the motor
e_ = join(slathe([(.0060, .1433), (.0330, .1433), (.0353, .1412), (.0353, .1030), (.0300, .1030), (.0300, .1300), (.0060, .1300)], p=(0, YM, 0), r=.0008), [sz(p, .1214, .1366, .0080, e=.0006) for p in TIE], [splate([p, V(p[0] * .7, p[1] - .012), V(p[0] * .7, p[1] + .012)], .1225, .1360, 'xy', .0008, .0030) for p in TIE],
          sz(MO, .1290, .1433, .0150), scyl((0, .0300, .1352), (0, .0262, .1352), .0062, e=.0006), [sz((*p, 0), .1300, .1425, .0072) for p in ENDS], k=.003)
e_ = thin(cast(e_, .0011, .00004).trim_by_plane((0, 0, -1), -.1433), 9000)
slope = put(box((0, 0, .02), (.12, .09, .04)), xf((0, YM + .0155, .1433), z=(0, .411, .912)))                                    # the drawing cuts the top rear edge back at a slant
endf = faced(e_, 'alu_rough', z_(MO, .09, .1396, .0330, 96) - z_(MO, .1313, .15, .0290, 72) - U([z_(p, .1313, .15, .0068) for p in ENDS]) - put(box((0, 0, .02), (.12, .09, .04)), xf((0, YM + .0155, .1407), z=(0, .411, .912))), z_(MO, .12, .1403, .0110, 64), z_(MO, .12, .1416, .0060, 40), slope, box((0, YM, .0955), (.12, .12, .0200)), [z_(p, .1365, .16, .0068) for p in TIE], [z_(p, .10, .16, .0032, 20) for p in TIE],
             [z_(p, .1357, .16, .0064) for p in ENDS], [z_(p, .10, .16, .0022, 18) for p in ENDS], cyl((0, .0200, .1352), (0, .0340, .1352), .0044, n=28), mot(place(box((.0320, 0, .1025), (.0140, .0130, .0100)), (0, 0, 0), rot('z', LEAD))), n=6000)
drain = cyl((0, .0296, .1352), (0, .0036, .1352), .0050, n=36) + turn([(0, 0), (.0066, 0), (.0070, .0006), (.0070, .0032), (.0062, .0042), (0, .0042)], (0, .0262, .1352), (0, -1, 0), 40)
drain -= cyl((0, .04, .1352), (0, .0056, .1352), .0036, n=28) + box((0, .0052, .1352), (.02, .0024, .0054)) + mot(turn([(.02, .12), (.0353, .12), (.0353, .1412), (.0330, .1433), (.02, .1433)], n=96) - cyl((0, 0, .1352), (0, -.04, .1352), .0045, n=28))

# ---- pieces ----------------------------------------------------------------------------------------------------------
SC, EYE = 'Scaled from Toyota’s section of this type: ', 'Toyota’s section does not show it. By eye, as is usual for this type.'
T59 = 'The 5.9 N·m come from a Toyota Camry manual, chapter “Starting (1MZ-FE)”, pages SS-37 and SS-38, read only as excerpts; not from the Sienna’s own book. '
M = lambda dz, dy=.085: dict(out=mv(dz, 0, dy), via=[mv(.108), mv(.108, 0, dy)])                                               # the motor's own row, above
W = lambda dz: dict(out=mv(dz, 0, -.150), via=[mv(.130), mv(.130, 0, -.150)])                                                   # the switch's row, below
C = lambda dz: dict(out=mv(dz))                                                                                                  # clutch and gears, in line with the housing
sm = lambda T=np.eye(4): S @ xf((0, YM, 0)) @ T
L('sta_boot', 'Terminal cover', a, (boot, 'rubber'), S, out=mv(0, -.075), flex='sta_field_lead sta_switch_body', fn='Rubber cap that keeps water and tools off the live terminal.', note=SC + 'the round shape over the terminal, 25 mm across. That it is a rubber cap is how we read the drawing.')
L('sta_lead_nut', 'Lead wire nut', a, (lnut, 'steel'), S @ xf((-.0370, 0, ZT), z=(-1, 0, 0)), out=.030, thread=(.008, .00125, .0072), fits='sta_contact_motor', fn='Holds the motor’s lead on terminal C of the magnetic switch.', note='Not confirmed: 5.9 N·m is the figure for the other fasteners of this starter; for this nut it was not found on the pages read. Size by eye.')
# motor
L('sta_through_bolt', 'Through bolt', a, (screwbolt(.006, .1100, threaded=.0150, head='hex', af=.010, h=.0044, n=16), 'steel'), [S @ xf((*p, .1365)) for p in TIE], out=[mv(.262, p[0] * .75, .085) for p in TIE], via=[mv(.125), [mv(.125, p[0] * .75, .085) for p in TIE]], thread=(.006, .001, .0130), fits='sta_switch_body', src='der', fn='Two long bolts clamp the motor between its end cover and the switch.', note=T59 + SC + '6 mm thick, 110 mm under the head, ending flush with the front of the casting.')
L('sta_end_screw', 'End cover screw', a, (screwbolt(.004, .0120, head='pan', n=16), 'steel'), [S @ xf((*p, .1357)) for p in ENDS], out=[mv(.264, 0, .085)] * 2, via=[mv(.120), mv(.120, 0, .085)], thread=(.004, .0007, .0050), fits='sta_brush_holder', src='der', fn='Two screws pull the brush holder against the end cover.', note='The 1.5 N·m come from a Toyota Camry manual, chapter “Starting (1MZ-FE)”, pages SS-37 and SS-38, read only as excerpts. ' + SC + '19 mm from the shaft, about 4 mm thick. Head by eye.')
L('sta_end_cover', 'End cover', a, endf, S, **M(.234), fits='sta_drain sta_end_ring', src='der', fn='Closes the rear of the motor and carries the end of the armature shaft.', note=SC + '70.6 mm across. Its rear face stands 143.3 mm behind the mounting face, and the top edge is cut back at a slant. Ribs by eye.')
L('sta_drain', 'Drain tube', a, (drain, 'rubber'), S, **M(.234, .060), fits='sta_end_cover', src='der', fn='Lets water out of the motor. The slit at its tip closes against splashes.', note=SC + '10 mm thick, 24 mm long, with a slit near the tip. That it is a rubber drain is how we read the drawing.')
L('sta_bearing_rear', 'Rear bearing', a, lean(bearing(.0040, .0110, .0070, shield=True), .5), sm(xf((0, 0, .1364))), **M(.190), fits='sta_end_cover sta_armature', src='der', fn='The end of the armature shaft turns in it.', note=SC + '8 mm bore, 22 mm outside, 7 mm wide, a standard ball bearing size. It is closed on both sides; the balls inside are not modeled.')
L('sta_brush_holder', 'Brush holder', a, [(hold, 'steel'), (holdi, 'black')], sm(), **M(.184), fits='sta_brush sta_brush_field sta_brush_spring', fn='Guides the four brushes and carries their springs. Two of the guides are insulated.', note=EYE + ' Only the place of the two screws comes from the drawing.')
L('sta_brush_spring', 'Brush spring', a, (bspring, 'steel'), [sm(xf(R=rot('z', q))) for q in BA], **M(.172), flex='sta_brush sta_brush_field sta_brush_holder', fits='sta_brush sta_brush_field sta_brush_holder', fn='Flat spiral spring that presses a brush onto the commutator.', note=EYE)
L('sta_brush', 'Brush, grounded side', a, [(brush, 'friction'), (tail, 'copper')], [sm(xf(R=rot('z', q))) for q in BA if q not in BF], out=M(.156)['out'], via=[[mv(0, *polar(.022, q)) for q in BA if q not in BF], [mv(.060, *polar(.022, q)) for q in BA if q not in BF], mv(.108), mv(.108, 0, .085)], fits='sta_brush_holder', src='der', fn='Carbon and copper block that takes the current from the spinning armature back to the frame.', note='The 15.5 mm length when new comes from a Toyota Camry manual, chapter “Starting (1MZ-FE)”, pages SS-37 and SS-38, read only as excerpts. Width and thickness, the lead, and which two of the four brushes are grounded are by eye.')
L('sta_brush_field', 'Brush, coil side', a, [(brush, 'friction'), (tailf, 'copper')], [sm(xf(R=rot('z', q))) for q in BF], out=M(.156)['out'], via=[[mv(0, *polar(.022, q)) for q in BF], [mv(.060, *polar(.022, q)) for q in BF], mv(.108), mv(.108, 0, .085)], fits='sta_brush_holder sta_coil_link', flex='sta_brush_holder sta_coil_link sta_end_ring', src='der', fn='Carbon and copper block that feeds the spinning armature. Its lead comes from the field coils.', note='The 15.5 mm length when new comes from a Toyota Camry manual, chapter “Starting (1MZ-FE)”, pages SS-37 and SS-38, read only as excerpts. Width and thickness, the lead, and which two of the four brushes are fed by the coils are by eye.')
L('sta_end_ring', 'O-ring', a, (oring(.0325, .0009, .8, 84, 10), 'rubber'), [sm(xf((0, 0, .1055))), sm(xf((0, 0, .0381)))], out=[M(.133)['out'], M(.118)['out']], via=[mv(.108), mv(.108, 0, .085)], fits='sta_end_cover sta_yoke sta_switch_body', flex='sta_yoke', fn='One at each end of the yoke keeps water out of the motor.', note='Toyota names them for this type. Size by eye.')
L('sta_armature', 'Armature', a, [(stack, 'dark_steel'), (U(wires, slotc), 'copper'), (slotp + tape, 'black'), (comm, 'copper'), (cbase, 'black'), (arm, 'steel')], sm(), **M(.012), fits='sta_bearing_motor', src='der', fn='The spinning part of the motor: copper wire wound into a stack of thin steel sheets, and a ring of copper bars that the brushes rub on. The small gear at its tip drives the idler gear.', note=SC + 'stack 47 mm across and 38 mm long, commutator 30 mm across and 20 mm long, gear 14.4 mm across. Nine teeth of module 1.25 give that size and the drawn shaft distance. The number of slots and bars is by eye.')
L('sta_bearing_motor', 'Front motor bearing', a, lean(bearing(.0075, .0160, .0090, shield=True), .6), sm(xf((0, 0, .0339))), **M(-.028), fits='sta_switch_body', src='der', fn='Carries the drive end of the armature.', note=SC + '15 mm bore, 32 mm outside, 9 mm wide, a standard ball bearing size. It is closed on both sides; the balls inside are not modeled.')
L('sta_field_lead', 'Motor lead', a, [(braid, 'copper'), (lug, 'steel'), (grom, 'rubber')], S, out=mv(.142, 0, .085), via=[mv(0, -.014), mv(.108, -.014), mv(.108, 0, .085)], fits='sta_yoke sta_contact_motor sta_coil_link sta_boot', flex='sta_yoke sta_switch_body sta_field_coil sta_contact_motor', fn='Brings the current from terminal C to the field coils.', note='Toyota draws a lead between the yoke and the terminal. Path and size by eye.')
L('sta_coil_link', 'Coil connectors', a, (strapf, 'copper'), S, **M(.150), fits='sta_field_coil sta_brush_field sta_yoke', flex='sta_yoke', fn='Copper bars. They join the coils in two pairs and lead the current on to two of the brushes.', note='Entirely by eye: no drawing shows how the coils are joined. It is the common way to wire four coils and four brushes.')
L('sta_field_coil', 'Field coil', a, [(coilf, 'copper'), (paper, 'black')], [sm(xf(R=rot('z', 90 * i))) for i in range(4)], out=[mv(.128, *(polar(.040, 90 * i) + V(0, .085))) for i in range(4)], via=[mv(.108), mv(.108, 0, .085)], fits='sta_pole', src='der', fn='Copper strip wound round an iron shoe. Four of them make the magnetic field that turns the armature.', note=SC + 'each coil is 5.3 mm thick and spans 65 mm along the shaft. The number of turns is by eye.')
L('sta_pole', 'Pole shoe', a, (pole, 'iron'), [sm(xf(R=rot('z', 90 * i))) for i in range(4)], out=[mv(.128, *(polar(.018, 90 * i) + V(0, .085))) for i in range(4)], via=[mv(.108), mv(.108, 0, .085)], fits='sta_yoke', src='der', fn='Iron core of a field coil. Its curved foot spreads the field over the armature.', note=SC + '66 mm long, its face 24.2 mm from the shaft. No screw shows on the outside of the drawing, so it is drawn pressed in. Width by eye.')
L('sta_yoke', 'Yoke', a, [(yoke, 'dark_steel'), (label, 'alu')], sm(), **M(.128), fits='sta_end_cover', src='der', fn='Steel tube that holds the four coils and closes their field.', note=SC + '74 mm across, 66 mm long, a groove near each end and a plate of 31 by 17 mm, left blank here.')
# switch
L('sta_housing_screw', 'Housing screw', a, (screwbolt(.006, .0240, head='flange', af=.008, n=18), 'steel'), [nose((*p, .0130)) for p in SCR], out=.075, thread=(.006, .001, .0108), fits='sta_switch_body', fn='Two screws hold the drive housing to the magnetic switch.', note=T59 + 'Place and size by eye.')
L('sta_return_spring', 'Return spring', a, (rspring, 'steel'), S @ xf((0, 0, .0374)), **W(-.050), fits='sta_plunger sta_clutch_sleeve', flex='sta_core', fn='Pushes the plunger back when the key is let go. It rests against the end of the clutch.', note='Toyota names it and puts it in the hole of the magnetic switch. Size by eye.')
L('sta_cover_screw', 'Switch cover screw', a, (screwbolt(.005, .0100, head='hex', af=.008, h=.0040, n=16), 'steel'), [S @ xf((*p, .1074)) for p in LID], **W(.304), thread=(.005, .0008, .0046), fits='sta_switch_body', src='der', fn='Three screws hold the cover of the switch.', note=SC + 'the heads of two show, 4 mm tall and 8 mm wide. The third is by eye.')
L('sta_switch_cover', 'Switch cover', a, (scover, 'steel'), S, **W(.272), src='der', fn='Closes the switch. With it off, the plunger and the contacts can be renewed.', note=SC + '54 mm across, its boss reaching 119.5 mm behind the mounting face.')
L('sta_cover_ring', 'Switch cover O-ring', a, (lidseal, 'rubber'), S @ xf((0, 0, .10001)), **W(.264), fits='sta_switch_cover sta_switch_body', flex='sta_switch_body', fn='Seals the cover against water.', note=EYE)
L('sta_plunger', 'Plunger', a, [(plunger, 'steel'), (moving, 'copper'), (minsul, 'black')], S, **W(.256), fits='sta_plunger_spring', src='der', fn='The coils pull it forward. Its rod pushes the ball and the pinion out, and its copper ring joins the two contacts.', note=SC + 'the rod, 4.4 mm thick, which ends at the ball. The rest is by eye. It travels 14.5 mm, enough to throw the pinion into mesh. The ring meets the contacts 1.5 mm before the end, and its spring takes up the rest. The ring sits on its insulator, which slides on the end of the plunger between the spring and a clip.')
L('sta_plunger_spring', 'Contact spring', a, (mspring, 'steel'), S @ xf((0, 0, .0897)), **W(.256), fits='sta_plunger', fn='Lets the copper ring give a little, so it presses firmly on both contacts.', note=EYE)
L('sta_terminal_nut', 'Battery terminal nut', a, (tnut, 'steel'), S @ xf((0, -.0344, ZT), z=(0, -1, 0)), out=mv(0, 0, -.232), thread=(.008, .00125, .0050), fits='sta_contact_battery sta_terminal_block', fn='Clamps the battery cable on its stud.', note='By eye. The 2 mm of air under it are the place of the battery cable’s eye. The cable is not modeled.')
L('sta_terminal_block', 'Terminal block', a, [(block, 'black'), (blade, 'brass')], S, out=mv(0, 0, -.196), via=[mv(0, 0, -.022)], src='der', flex='sta_contact_battery', fits='sta_switch_body', fn='Shields the battery terminal. In its lower corner is the plug for the wire from the ignition switch.', note=SC + 'the outline, 35 mm long and 20 mm tall, with two bays that open to the rear. Width and the inside are by eye.')
L('sta_contact_battery', 'Battery contact', a, (contact(.0232), 'copper'), S @ xf(R=rot('z', 270)), out=mv(.140, 0, -.164), via=[mv(0, 0, .0125), mv(.130, 0, .0125), mv(.130, 0, -.150)], fits='sta_contact_bush', flex='sta_contact_disc', fn='One of the two fixed contacts. The battery cable bolts to its stud.', note=EYE)
L('sta_contact_motor', 'Motor contact', a, (contact(.0256), 'copper'), S @ xf(R=rot('z', 180)), out=mv(.140, -.014, -.150), via=[mv(0, .0170), mv(.130, .0170), mv(.130, 0, -.150)], fits='sta_contact_bush', flex='sta_contact_disc', fn='The other fixed contact. The motor’s lead bolts to its stud.', note=EYE)
L('sta_contact_bush', 'Terminal insulator', a, (bush, 'black'), [S @ xf((-.0214, 0, ZT), z=(-1, 0, 0)), S @ xf((0, -.0214, ZT), z=(0, -1, 0))], out=[mv(.140, -.048, -.150), mv(.140, 0, -.200)], via=[[mv(0, .0170), mv(0, 0, .0170)], [mv(.130, .0170), mv(.130, 0, .0170)], mv(.130, 0, -.150)], fits='sta_switch_body', fn='Keeps a live stud away from the casting.', note=EYE)
L('sta_contact_disc', 'Contact insulator', a, (sdisc, 'black'), S, **W(.130), fits='sta_contact_battery sta_contact_motor', fn='The two contacts lie on it.', note=EYE)
L('sta_switch_pole', 'Rear pole plate', a, (spole, 'iron'), S, **W(.123), fn='Iron plate that closes the magnetic field behind the coils.', note=EYE)
L('sta_switch_coil', 'Pull-in and hold-in coils', a, [(bobbin, 'white'), (pull, 'copper'), (holdw + wires_, 'copper')], S, **W(.112), fits='sta_core sta_contact_motor sta_switch_pole sta_terminal_block', flex='sta_switch_pole sta_contact_disc sta_contact_motor sta_switch_body sta_terminal_block', src='der', fn='The thick inner winding pulls the plunger in. The thin outer one is enough to hold it there.', note=SC + 'about 24 mm inside and 41 mm outside. Turns, length and the paths of its three wire ends are by eye.')
L('sta_core', 'Fixed core', a, (score, 'iron'), S, **W(.086), fits='sta_switch_body', src='der', fn='The iron that the plunger is pulled toward. The return spring sits in its hole.', note=SC + 'front plate 44 mm across and 4 mm thick, collar 24 mm across. The rest is by eye.')
L('sta_switch_body', 'Magnetic switch body', a, body, S, out=mv(0, 0, -.150), via=[mv(.130), mv(.130, 0, -.150)], src='der', fn='One casting for the switch and the front of the motor. It carries the rear bearing of the clutch and the front bearing of the armature.', note=SC + '50 mm across with a square ridge below, 76 mm long, motor shaft 62.2 mm from the pinion shaft. That it is one casting with the motor’s front follows from Toyota’s steps, which take the motor off the switch. Lugs by eye.')
# gears and clutch
L('sta_idler_pin', 'Idler pin', a, (idpin, 'steel'), S @ xf((0, YI, 0)), out=mv(.146, 0, .012), via=[mv(.050)], fits='sta_housing sta_idler_cage', src='der', fn='The idler gear turns on it.', note=SC + '9.5 mm thick, 33 mm long.')
L('sta_idler_cage', 'Roller retainer', a, (idcage, 'white'), S @ xf((0, YI, 0)), out=mv(.114, 0, .012), via=[mv(.050)], fits='sta_idler_roller', src='der', fn='Keeps the five rollers apart.', note=SC + 'a collar beside the rollers, 2.3 mm thick. The rest is by eye.')
L('sta_idler_roller', 'Idler roller', a, (turn([(0, 0), (.0025, 0), (.0029, .0004), (.0029, .0084), (.0025, .0088), (0, .0088)], n=26), 'chrome'), [S @ xf((p[0], p[1] + YI, .0170)) for p in RP], out=mv(.092, 0, .012), via=[mv(.050)], fits='sta_idler_cage', src='der', fn='Five rollers carry the idler gear on its pin.', note=SC + '5.8 mm thick, 8.8 mm long. The number is by eye.')
L('sta_idler', 'Idler gear', a, (idler, 'machined'), at((0, YI, 0), float(QI)), out=mv(.062, 0, .012), via=[mv(.030)], src='der', fn='Passes the motor’s turning on to the clutch gear.', note=SC + '11.5 mm wide, 21.3 mm bore. Twenty-five teeth of module 1.25 fit the drawn distances to both neighbours.')
L('sta_pinion_ring', 'Pinion snap ring', a, (snapring(.0064, .0014, .0007, 60), 'steel'), nose((0, 0, -.0691)), out=.070, flex='sta_pinion_shaft sta_stop', fits='sta_pinion_shaft', fn='Keeps the pinion on its shaft.', note='By eye.')
L('sta_stop', 'Stop collar', a, (turn([(.0081, -.0706), (.0088, -.0706), (.0090, -.0704), (.0090, -.0665), (.0076, -.0665), (.0076, -.0688), (.0081, -.0688)], n=48), 'steel'), S, out=mv(-.060), fits='sta_pinion_shaft', src='der', fn='The pinion rests against it, and its rim keeps the snap ring from opening.', note=SC + '18 mm across, 4 mm long. The recess for the ring is by eye.')
L('sta_pinion', 'Pinion', a, (pinion, 'steel'), S, out=mv(-.044), fits='sta_pinion_shaft', src='der', fn='The small gear that turns the flex plate. Its front edges are cut back so it slips into mesh.', note=SC + '40.1 mm across, 12.9 mm wide, tips 1 mm wide, front face 66.3 mm ahead of the mounting face. Sellers list 13 teeth and counterclockwise turning for this van. Module 2.5 follows from those teeth. Its shaft stands 177.9 mm from the crankshaft: that follows from the teeth of pinion and ring gear and is not published.')
L('sta_bearing_clutch', 'Rear clutch bearing', a, bearing(.0100, .0185, .0090), S @ xf((0, 0, .0330)), **C(.268), fits='sta_clutch_sleeve sta_switch_body', src='der', fn='Carries the rear end of the clutch in the switch casting.', note=SC + '20 mm bore, 37 mm outside, 9 mm wide, a standard ball bearing size.')
L('sta_clutch_gear', 'Clutch gear', a, (cgear, 'machined'), S, **C(.258), src='der', fn='Turned by the idler gear. Inside it five rollers wedge tight one way and run free the other way.', note=SC + '52.5 mm across, 14.3 mm wide. Forty teeth of module 1.25 fit the drawn distance to the idler gear, so the motor turns 4.4 times for one turn of the pinion. Wedge pockets by eye.')
L('sta_roller', 'Clutch roller', a, (turn([(0, 0), (.0031, 0), (.0035, .0004), (.0035, .0118), (.0031, .0122), (0, .0122)], n=28), 'chrome'), [S @ xf((*p, .0106)) for p in RO], **C(.240), fits='sta_clutch_gear sta_clutch_sleeve', fn='Grips the sleeve when the motor drives, and lets go when the engine runs faster than the starter.', note=EYE)
L('sta_roller_spring', 'Roller spring', a, (spring(.0016, .0002, .0030, 4, 6, 12), 'steel'), [S @ xf((*polar(.0163, 72 * i - 12.9), .0165), z=(*polar(1, 72 * i - 12.9 - 90), 0)) for i in range(5)], **C(.240), fits='sta_clutch_gear sta_roller', fn='Nudges a roller into its wedge.', note=EYE)
L('sta_clutch_cover', 'Clutch cover', a, (ccover, 'steel'), S, **C(.234), fits='sta_clutch_gear', src='der', fn='Pressed cap that keeps the rollers in the gear.', note=SC + '50.4 mm across.')
L('sta_clutch_washer', 'Clutch washer', a, (cwash, 'steel'), S, **C(.228), src='der', fn='Takes the rub between the cap and the sleeve.', note=SC + '31 mm across.')
L('sta_clutch_sleeve', 'Clutch sleeve', a, (sleeve, 'steel'), S, **C(.186), fits='sta_bearing sta_bearing_clutch sta_pinion_shaft', src='der', fn='The rollers turn it. Slanted grooves inside it screw the pinion shaft forward and turn it.', note=SC + '80 mm long, 20 mm in both bearings. The grooves are by eye; they slant so that a pinion turning counterclockwise, seen from its end, is pushed out.')
L('sta_ball', 'Steel ball', a, (ball((0, 0, 0), .0042, 40), 'chrome'), S @ xf((0, 0, -.0138)), **C(.128), src='der', fn='The plunger’s rod pushes against it, so the shaft can spin while the rod stands still.', note=SC + '8.4 mm across.')
L('sta_shaft_spring', 'Pinion return spring', a, (spring(.0077, .00065, .0257, 6, 7, 18), 'steel'), S @ xf((0, 0, -.0261)), **C(.044), fits='sta_pinion_shaft sta_clutch_sleeve', flex='sta_clutch_sleeve sta_pinion_shaft', fn='Draws the pinion back out of the ring gear.', note=EYE)
L('sta_pinion_shaft', 'Pinion shaft', a, (pshaft, 'steel'), S, **C(.099), flex='sta_shaft_spring', src='der', fn='Slides out through the clutch sleeve and carries the pinion on its splines.', note=SC + '82.7 mm long, with a hole for the ball from the rear. Splines by eye.')
L('sta_bearing', 'Front clutch bearing', a, bearing(.0100, .0210, .0120), S @ xf((0, 0, -.0323)), **C(.076), fits='sta_housing', src='der', fn='Carries the clutch in the nose of the housing.', note=SC + '20 mm bore, 42 mm outside, 12 mm wide, a standard ball bearing size.')
L('sta_seal', 'Nose seal', a, [(turn([(.0118, -.0442), (.0160, -.0442), (.0162, -.0440), (.0162, -.0397), (.0154, -.0397), (.0154, -.0432), (.0118, -.0432)], n=60), 'steel'), (turn([(.0105, -.0420), (.0119, -.0441), (.0152, -.0431), (.0152, -.0422), (.0124, -.0425), (.0114, -.0408), (.0105, -.0414)], n=60), 'rubber')], S, out=mv(-.016), fits='sta_housing sta_pinion', src='der', fn='Keeps dust and water out of the nose.', note=SC + '32 mm across, 4.5 mm deep. Lip by eye.')
L('sta_housing', 'Drive housing', a, h, S, out=mv(0), src='der', fn='Bolts the starter to the transmission case and carries the pinion.', note=SC + 'nose 44.5 mm long and 48 mm across, gear case 65 mm across, 12.8 mm thick at the lower mounting ear. The two mounting holes stand 122 mm apart, as sellers list; Toyota’s view of the gearbox from its end gives 122 +/-6 (40-20), an oblique view of the starter 112 +/-5 (19-26). Which way they point is scaled from the gearbox. The screw lugs are by eye.')

# ---- steps -----------------------------------------------------------------------------------------------------------
q = 'Toyota Camry manual, Starting (1MZ-FE), SS-37 and SS-38, read as excerpts'
step(a, ['sta_boot'], 'Pull the rubber cover off the motor terminal.', back='Push the rubber cover over the motor terminal.')
step(a, ['sta_lead_nut'], 'Undo the nut that holds the motor’s lead on terminal C.', back='Tighten the nut over the lead on terminal C.', tool='12 mm socket', torque=(5.9,), care='The torque of this nut is not confirmed.', src=q)
step(a, ['sta_through_bolt'], 'Undo the two through bolts.', back='Tighten the two through bolts.', tool='10 mm socket', torque=(5.9,), src=q)
step(a, ['sta_end_screw'], 'Undo the two screws of the end cover.', back='Tighten the two end cover screws.', tool='Cross-head screwdriver', torque=(1.5,), src=q)
step(a, ['sta_end_cover', 'sta_drain'], 'Pull off the end cover.', back='Fit the end cover over its O-ring.', src=q)
step(a, ['sta_brush_spring', 'sta_brush', 'sta_brush_field'], 'Hold each spring back and lift the four brushes off the commutator.', back='Hold each spring back, slide the four brushes in and let the springs down on them.', care='New brushes are 15.5 mm long.', src=q)
step(a, ['sta_brush_holder'], 'Take off the brush holder.', back='Set the brush holder over the commutator.', src=q)
step(a, ['sta_field_lead', 'sta_coil_link'], 'Lift the lead off terminal C. It stays joined to the coils by copper bars; here they are shown on their own.', back='Lead the motor’s cable out through the notch of the yoke.')
step(a, ['sta_yoke', 'sta_field_coil', 'sta_pole', ('sta_end_ring', [0])], 'Draw the yoke off the armature. Coils and pole shoes stay in it; here they are spread out.', back='Slide the yoke over the armature with a new O-ring, its tab in the notch of the switch.', src=q)
step(a, ['sta_armature', 'sta_bearing_rear', 'sta_bearing_motor', ('sta_end_ring', [1])], 'Pull the armature out of the switch casting with its two bearings.', back='Grease the gear and slide the armature in until its teeth mesh with the idler gear.', src=q)
step(a, ['sta_housing_screw'], 'Undo the two screws of the drive housing.', back='Tighten the two screws of the drive housing.', tool='8 mm socket', torque=(5.9,), src=q)
step(a, ['sta_terminal_nut'], 'Undo the nut of the battery terminal.', back='Fit the nut of the battery terminal.', tool='12 mm socket')
step(a, ['sta_switch_body', 'sta_core', 'sta_switch_coil', 'sta_switch_pole', 'sta_contact_disc', 'sta_contact_bush', 'sta_contact_motor', 'sta_contact_battery', 'sta_terminal_block', 'sta_plunger', 'sta_plunger_spring', 'sta_cover_ring', 'sta_switch_cover', 'sta_cover_screw', 'sta_return_spring'], 'Pull the magnetic switch off the drive housing; the return spring comes out of its hole. Toyota renews the switch whole; here it is spread out to show the inside.', back='Grease the return spring, put it in the hole of the switch and set the switch on the drive housing.', src=q)
step(a, ['sta_idler_pin', 'sta_idler_cage', 'sta_idler_roller', 'sta_idler'], 'Lift out the idler gear with its rollers and retainer.', back='Grease the rollers and the idler gear and set them on their pin.', src=q)
step(a, ['sta_ball'], 'Draw the steel ball out of the clutch shaft with a magnet.', back='Grease the steel ball and drop it into the clutch shaft.', tool='Magnetic finger', src=q)
step(a, ['sta_pinion_ring'], 'Spread the snap ring at the tip of the pinion shaft and take it off.', back='Fit a new snap ring.', tool='Snap ring pliers')
step(a, ['sta_stop', 'sta_pinion'], 'Slide the stop collar and the pinion off the shaft.', back='Slide the pinion and then the stop collar onto the shaft.')
step(a, ['sta_bearing_clutch', 'sta_clutch_gear', 'sta_roller', 'sta_roller_spring', 'sta_clutch_cover', 'sta_clutch_washer', 'sta_clutch_sleeve', 'sta_pinion_shaft', 'sta_shaft_spring'], 'Draw the clutch out of the housing. It is renewed whole; here it is spread out to show the five rollers.', back='Grease the clutch and slide it into the housing, pinion shaft first.', src=q)
step(a, ['sta_bearing', 'sta_seal'], 'Press the bearing and the seal out of the nose of the housing.', back='Press in a new seal and a new bearing.', tool='Press')
step(a, ['sta_housing'], 'What is left is the drive housing.', back='Start with the bare drive housing.')

mesh_up(__name__, only='sta_through_bolt sta_housing_screw sta_cover_screw sta_end_screw')
in_mesh(sta_lead_nut=202, sta_terminal_nut=145)
slim(a, .60, sta_armature=[.95, .48, .6, .7, .7, 1], sta_brush=1, sta_brush_field=1, sta_brush_spring=1, sta_through_bolt=.85, sta_housing_screw=.85, sta_bearing=1, sta_bearing_clutch=1, sta_switch_coil=[1, .5, .5], sta_pinion=1, sta_clutch_gear=1, sta_switch_body=1, sta_housing=1, sta_end_cover=1, sta_idler_pin=1)
APART = {'sta_coil_link': 'four bars, each welded to the ends of the field coils; the coils hold them in place',
         **{'sta_bearing' + i: 'rings and shields' for i in ('_rear', '_motor')}, **{'sta_bearing' + i: 'rings and balls' for i in ('', '_clutch')}}
linked(a, 'housing=drive_housing pinion pinion_shaft clutch_gear=clutch ball=steel_ball idler armature yoke brush brush_holder end_cover=end_frame end_screw=end_frame_screw through_bolt switch_body=solenoid housing_screw=solenoid_screw plunger return_spring=plunger_spring lead_nut')


def moves(say=print):
    """Turn the gears, throw the pinion into the ring gear, wedge the rollers and follow the current. Returns what does not work."""
    from crank import K                                          # the ring gear the pinion has to fit
    bad = grip('starter')
    ids = [i for i, p in PIECE.items() if p['asm'] == a]
    F = np.linalg.inv(S)
    q_ = shapes(S, ids)
    part = lambda i, k, n=0: put(geo_of(i)[k][0], F @ PIECE[i]['at'][n])
    turned = lambda m, d, c=O: m.translate([-c[0], -c[1], 0]).rotate([0, 0, float(d)]).translate([c[0], c[1], 0])
    hits = lambda m, i: sum(shared(m, n) for n in q_[i])
    flat = lambda m, z: m.slice(float(z))
    # motor to idler gear to clutch gear, over a few teeth
    g9, g25, g40 = flat(q_['sta_armature'][0], .0200), flat(q_['sta_idler'][0], .0200), flat(q_['sta_clutch_gear'][0], .0200)
    spin = lambda c, d, p=O: c.translate([-p[0], -p[1]]).rotate(float(d)).translate([p[0], p[1]])
    for d in np.arange(0, 90, 6.):
        m, i, c = spin(g9, d, MO), spin(g25, -d * 9 / 25, IO), spin(g40, d * 9 / 40)
        if max((m ^ i).area(), (i ^ c).area()) > 2e-8:
            bad.append('the gears jam at %d degrees of the motor' % d)
    going = ('sta_armature', 'sta_bearing_motor', 'sta_bearing_rear', 'sta_idler', 'sta_brush', 'sta_brush_field')
    for d in range(0, 360, 45):
        m = turned(q_['sta_armature'][0], d, MO)
        bad += ['the armature cuts %s by %.2f mm3 at %d degrees' % (i, v, d) for i in ids if i not in going for v in [hits(m, i)] if v > .05]
    # pinion and ring gear through one full tooth
    T = F @ PIECE['flex_plate']['at'][0]
    ring = put(geo_of('flex_plate')[1][0], T)
    b, c = np.array(ring.bounding_box()), (T @ V(0, 0, 0, 1))[:2]
    pin = flat(q_['sta_pinion'][0], -.0590)
    rim = flat(ring, (b[2] + b[5]) / 2) ^ disc(.040, n=32)
    play = []
    for d in np.arange(0, 360 / PN, 360 / PN / 9):
        own = spin(pin, d)
        phase = np.arange(-1.41, 1.41, .02)
        full = flat(ring, (b[2] + b[5]) / 2)
        play.append(sum((spin(full, -d * PN / K + f, c) ^ own).area() < 2e-10 for f in phase) * math.radians(.02) * K * PMOD * 500)
    if min(play) < .05 or max(play) > .8:
        bad.append('pinion and ring gear: play %.2f to %.2f mm over one tooth' % (min(play), max(play)))
    if (rim ^ pin).is_empty() is True:
        bad.append('the pinion does not reach the ring gear')
    p0, p1 = np.array(q_['sta_pinion'][0].bounding_box())[[2, 5]]
    rest, deep = 1000 * (p0 - b[5]), 1000 * (min(p1 - .0145, b[5]) - max(p0 - .0145, b[2]))
    if rest < 1 or deep < .9 * 1000 * (b[5] - b[2]):
        bad.append('the pinion stands %.1f mm clear at rest and covers %.1f mm of the ring gear when thrown' % (rest, deep))
    # every roller: a little way toward the narrow end it must wedge under the curved wall, and be free the other way
    grab = []
    for i, m in enumerate(q_['sta_roller']):
        for d in np.arange(0, 9, .25):
            w = turned(m, d) ^ q_['sta_clutch_gear'][0]
            if w.volume() * 1e9 > .02:
                x = np.array(w.bounding_box())
                grab.append(d)
                if d == 0 or math.hypot(x[0] + x[3], x[1] + x[4]) / 2 < .0180:
                    bad.append('roller %d strikes the end wall of its pocket' % (i + 1))
                break
        else:
            bad.append('roller %d does not wedge' % (i + 1))
        if hits(turned(m, -6), 'sta_clutch_gear') > .05:
            bad.append('roller %d is not free the other way' % (i + 1))
    # the switch closes near the end of the stroke, and the current has a way through
    ring_, cb, cm = part('sta_plunger', 1), q_['sta_contact_battery'][0], q_['sta_contact_motor'][0]
    away = lambda d: max(1000 * ring_.translate([0, 0, -d / 1000]).min_gap(x, .02) for x in (cb, cm))
    if away(10) < .5 or away(13.2) > .1:
        bad.append('the switch does not close between 10 and 13 mm: %.2f and %.2f mm apart' % (away(10), away(13.2)))
    bars_ = part('sta_armature', 3)
    touch = [('a brush', m, 'the commutator', bars_) for i in ('sta_brush', 'sta_brush_field') for m in q_[i]] + [('the motor lead', part('sta_field_lead', 0), 'the field coils', q_['sta_coil_link'][0])]
    bad += ['%s does not touch %s, %.2f mm apart' % (i, j, v) for i, m, j, n in touch for v in [1000 * m.min_gap(n, .01)] if v > .06]
    say('  starter: gears turn free, pinion runs in the %d-tooth ring gear with %.2f to %.2f mm of play over one tooth, rollers wedge after %.1f degrees, the switch closes at 13 mm' % (K, min(play), max(play), max(grab, default=0)))
    return bad

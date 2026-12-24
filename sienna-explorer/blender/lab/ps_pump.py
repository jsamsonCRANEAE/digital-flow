"""Power steering pump, opened up. Shapes, order and torques follow Toyota's overhaul pages for the type whose pulley is held by a nut (RM915E 51-17 to 51-25).

Drawn along the shaft: z = 0 is the joint between the two housings, the pulley is at +z. x points out of the flow valve bore, y out of the suction port. Toyota prints no outside size. The scale comes from the vanes, whose length is printed: that makes the shaft in Toyota's drawing 17.5 mm thick, and the rest is measured from the drawings with it."""
from acc_tools import *

S = xf((.1176, .3173 + PDY, .5864), R=FY @ rot('z', 143.5 - LEAN))      # turned as in A52337, RM915E 14-168, where the lock bolt stands in the middle of its slot, less the lean of the engine in the car (A62382 on 14-141 shows it at the tight end, 6 to 9 degrees on). 253 mm from the crankshaft: the listed belt allows 245 to 255. Its height comes from the bolts of its bracket on the head in A05189, 14-166, and from the rim of the crankshaft pulley, which shows beside the pump in A52337; good to 6 to 8 mm
mv = lambda dz=0., dx=0., dy=0.: S[:3, :3] @ V(dx, dy, dz)
a = 'ps_pump'
asm(a, 'Power steering pump', 'Driven by its own belt, it presses fluid into the steering gear so the wheel turns lightly.', unit=True, note='Toyota’s manual shows two pumps for this engine. This is the one whose pulley is held by a nut, which is what parts lists give for the 1998 to 2003 Sienna. Toyota prints sizes only for the vanes, the shaft clearance and the valve spring. The rest is scaled from its drawings and good to a few millimeters.')

H = [polar(r, q) for r, q in ((.0415, 46), (.0390, 0), (.0390, -48), (.0400, -88), (.0385, -129), (.0390, 180), (.0435, 133))]       # bolt holes, read from Toyota's view of the gasket
M8, LONG, OWN = [H[0], H[2], H[4], H[6]], [H[1], H[5]], H[3]
PIN = [polar(.0243, 8), polar(.0243, 188)]
FV, SU, SENSE = (.0340, .0270), (.0010, .0139), (.0306, .0405)     # flow valve bore: y, z. Suction port: x, z. Passage beside the valve: y, z
z_ = lambda p, a, b, r, n=28: cyl((p[0], p[1], a), (p[0], p[1], b), r, n=n)
sz = lambda p, a, b, r, r1=None, e=.0010: scyl((p[0], p[1], a), (p[0], p[1], b), r, r1, e)
DX = -.0090                                                      # the valve line sits this much lower than the shaft
x_ = lambda a, b, r, n=40: cyl((a + DX, *FV), (b + DX, *FV), r, n=n)
y_ = lambda x, a, b, r, n=36: cyl((x, a, SU[1]), (x, b, SU[1]), r, n=n)
SUCK, PRESS, TAB = (142, 322), (52, 232), (97, 277)                             # where the chambers draw in and press out. The shaft turns clockwise seen from the pulley, so they grow past SUCK and shrink past PRESS
KID = [(q, .0184, .0256, 30) for q in SUCK] + [(q, .0184, .0212, 24) for q in PRESS]              # kidney ports in the faces next to the rotor: middle, radii, half width in degrees. 36 degrees, one vane to the next, stay closed between them
kids = lambda K, z0, z1: U([ext(soft(sector(r0, r1, q - w, q + w, 12), .0012, 10), z0, z1, 'xy') for q, r0, r1, w in K])

BT, STOP = .0045, .0277                                          # thickness of both brackets, measured on RM915E 51-24: 4.4 and 4.5 mm; back face of the front one
TOP_ = STOP + BT

# front housing
f = join(slathe([(.0060, -.0006), (.0330, -.0006), (.0330, .0085), (.0265, .0135), (.0218, .0215), (.0207, .0290), (.0205, .0594), (.0060, .0594)], r=.0010), [sz(p, -.0006, .0185, .0088, .0080, .0025) for p in M8], [sz(p, -.0006, h_, .0104, .0098) for p, h_ in ((H[1], .0284), (H[3], .0284), (H[5], TOP_ + .0007))],
         [splate([p * .3, p * .9 + V(-p[1], p[0]) * .12, p * .9 - V(-p[1], p[0]) * .12], -.0006, .0095, 'xy', .0015) for p in H], sbox((0, .0290, .0212), (.052, .024, .0436), .005), sbox((-.001, .0265, .0330), (.030, .022, .0345), .005), scyl((-.0385 + DX, *FV), (.0474 + DX, *FV), .0150, None, .0020),
         sbox((-.0075, .0465, .0134), (.0405, .0118, .0270), .006), scyl((-.0385 + DX, *SENSE), (.0240, *SENSE), .0058, None, .0010), k=.0042)
f = thin(cast(f, .0012, .00004), 14500).trim_by_plane((1, 0, 0), -.0459)
rear_ = [tap_in(S, xf((*p, 0), z=(0, 0, -1)), .008, .0165 if n else .0130) for n, p in enumerate(M8)]          # the first ends short of the thread of the pressure union
f -= U(z_((0, 0), .0054, .06, .0113, 48), turn([(0, .0034), (.0068, .0034), (.0113, .0056), (0, .0056)], n=48), kids(KID, -.002, .0100), ext(soft(outline([(-.0085, .0275), (.0085, .0275), (.0085, .0405), (-.0085, .0405)]), .003), -.002, .0180, 'xy'), x_(-.0333, .03, .00725),
       cyl((-.0050, .0320, .0095), (-.0152, .0140, .0058), .0040, n=20),                                       # suction chamber to its near kidney; the far one is fed round the cam ring
       box((.00625, .0340, .0205), (.0075, .0080, .0070)),                                                      # surplus fluid falls back from the valve into the suction chamber
       cyl((.0125, .0160, .0075), (.0152, .0300, .0232), .0023, n=18),                                          # pressure kidney to the front end of the valve
       cyl((-.0405, *SENSE), (.03, *SENSE), .0013, n=16), cyl((.0210, *SENSE), (.03, *SENSE), .0015, n=24), cyl((-.0402, *SENSE), (-.0402, *FV), .0010, n=14), cyl((.0199, *SENSE), (.0199, .0340, .0370), .0010, n=14),       # and from behind the orifice to the spring
       cyl((-.0050, .0136, .0516), (-.0050, .0290, .0160), .0011, n=14),                                       # what passes the bushing drains from the seal
       [z_(p, -.002, .0062, .00205, 18) for p in PIN])
fr = faced(f, 'alu_rough', box((0, 0, -.01), (.2, .2, .02)), z_((0, 0), .0587, .08, .0260, 56), z_((0, 0), .0507, .08, .0175, 56), z_((0, 0), -.01, .04, .0068, 40), turn([(.0189, .0591), (.0210, .0570), (.0210, .0591)], n=72), z_(H[1], .0277, .05, .0122), z_(H[3], .0277, .05, .0122), z_(H[5], TOP_, .05, .0118), [z_(p, -.01, .05, .0053, 24) for p in LONG],
           x_(.0465, .06, .0185), x_(.0280, .0298, .0105), x_(.0264, .0290, .00885), x_(.0445, .06, .0121), box((-.0075, .0615, .0134), (.07, .0200, .05)), y_(SU[0], .0395, .06, .0086), n=9500,
           holes=[*rear_, tap_in(S, xf((*OWN, STOP)), .010, .0300), place(thread(.022, .0015, -.0150, .0004, 26, inner=True), (.0447 + DX, *FV), frame((1, 0, 0))), tap_in(S, xf((SU[0] - .0205, .0515, SU[1]), z=(0, 1, 0)), .006, .0110)])
fr += [(ball((.0233, *SENSE), .0015, 16), 'steel')]

bush = turn([(.00875, .0081), (.0092, .0076), (.0108, .0076), (.0113, .0081), (.0113, .0495), (.0108, .0500), (.0092, .0500), (.00875, .0495)], n=56)
shaft = U(turn([(0, -.0185), (.0050, -.0185), (.0055, -.0180), (.0055, -.0164), (.0051, -.0164), (.0051, -.0152), (.0055, -.0152), (.0055, .0020), (.0060, .0034), (.0060, .0040), (.00823, .0044), (.00873, .0049), (.00873, .0610), (.00823, .0615), (.0072, .0617), (.0072, .0630), (.0062, .0634), (.0062, .0805), (0, .0805)], n=56),
          ext(splined(.0060, 24, .0005), -.0185, .0018, 'xy') ^ turn([(0, -.0185), (.0052, -.0185), (.0060, -.0177), (.0060, -.0164), (.0051, -.0164), (.0051, -.0152), (.0060, -.0152), (.0060, .0018), (0, .0018)], n=48), ext(splined(.0068, 26, .0006), .0645, .0795, 'xy') ^ turn([(0, .0645), (.0062, .0645), (.0068, .0653), (.0068, .0795), (0, .0795)], n=52), thread(.012, .00125, .0795, .0930, 24))
shaft -= turn([(0, -.0170), (.0009, -.0170), (.0024, -.0186), (0, -.0186)], n=20) + turn([(0, .0915), (.0009, .0915), (.0024, .0931), (0, .0931)], n=20)
seal = [(turn([(.0112, .0584), (.0173, .0584), (.0175, .0582), (.0175, .0512), (.0173, .0510), (.0168, .0510), (.0168, .0577), (.0112, .0577)], n=56), 'steel'), (turn([(.0168, .0572), (.0112, .0577), (.0112, .0584), (.0097, .0586), (.00868, .0578), (.0095, .0573), (.0102, .0564), (.0102, .0535), (.00868, .0527), (.0092, .0516), (.0118, .0512), (.0124, .0520), (.0122, .0560), (.0168, .0564)], n=56), 'rubber'),
        (oring(.0128, .0006, n=40, k=8).translate([0, 0, .0516]), 'steel')]

# the pump itself. Toyota prints the smallest vane it accepts: 8.7 high, 1.4 thick, 14.991 long. These are a hair above that
VL, VH, VT, T = .014996, .0089, .00142, .0150
rc = lambda q: .0188 + .0012 * (1 - math.cos(2 * math.radians(q - 7)))       # radius of the oval bore, least beside the pins
sp_ = lambda g: grow2(splined(.0060, 24, .0005), g)
rotor = plate(disc(.0185, n=120) - disc(.00605, n=40), -T + .00001, -.00001, .0003)
rotor -= U([place(U(box((.0150, 0, -T / 2), (.0116, VT + .00002, .02)), z_((.0092, 0), -.02, .01, .0014, 18)), (0, 0, 0), rot('z', 36 * i)) for i in range(10)]) + turn([(.0106, -.0002), (.0130, -.0002), (.0130, .001), (.0106, .001)], n=48)
rotor += (ext(disc(.0066, n=40) - sp_(.00006), -T + .0003, -.0003, 'xy'))
arc = [(VH - .0010 + .0010 * math.sin(q), .0002 + (VT / 2 - .0002) * math.cos(q)) for q in np.linspace(0, np.pi / 2, 5)]
vane = ext(outline([(0, -VT / 2 + .0001), (.0001, -VT / 2)] + [(x, -y) for x, y in arc] + arc[::-1] + [(.0001, VT / 2), (0, VT / 2 - .0001)]), -VL / 2, VL / 2, 'xy')
oval = outline([polar(rc(q), q) for q in np.arange(0, 360, 3)])
notch = lambda z0, z1: U([ext(soft(sector(.0238, .0295, q - 22, q + 22, 12), .0012, 10), z0, z1, 'xy') for q in SUCK])          # suction gaps in both rims
cam = plate(disc(.0280, n=112) - oval, -T, 0, .0005) - U([z_(p, -.02, .01, .00206, 18) for p in PIN], [z_(polar(.0243, q), -T - .001, -T + .0035, .0014, 14) for q in (344, 164)], place(box((.0243, 0, -T), (.0040, .0005, .0006)), (0, 0, 0), rot('z', 25))) - notch(-.02, -.0110) - notch(-.0040, .01)
ring_ = snapring(.0052, .0013, .0009, 50, 0, n=48)
pin = turn([(0, -.0190), (.0016, -.0190), (.0020, -.0186), (.0020, .0054), (.0016, .0058), (0, .0058)], n=20)

# rear side plate, wave washer, rear housing
plate_ = turn([(0, -.0200), (.0082, -.0200), (.0082, -.01501), (.0274, -.01501), (.0278, -.0154), (.0278, -.0177), (.0262, -.0177), (.0262, -.0207), (.0278, -.0207), (.0278, -.0231), (.0274, -.0235), (.0160, -.0235), (.0160, -.0296), (.0156, -.0300), (.0108, -.0300), (.0105, -.0297), (.0105, -.0245), (.0090, -.0235), (0, -.0235)], n=96)
plate_ -= U(kids(KID[2:], -.03, -.01), kids(KID[:2], -.0168, -.01), notch(-.0172, -.01), [cyl(polar(.0097, q, -.0156), polar(.0192, q, -.0195), .0008, n=12) for q in PRESS], [z_(p, -.0195, -.01, .00206, 18) for p in PIN], z_((0, 0), -.03, -.01, .0022, 18), [place(box((.0160, 0, -.0268), (.0052, .0052, .0080)), (0, 0, 0), rot('z', q)) for q in TAB],
             ext(disc(.0108, n=48) - disc(.0086, n=48), -.0162, -.01, 'xy'))
wave = wavy(.0166, .0246, .0006, .00104, 3) + U([place(box((.0156, 0, .00104 * k), (.0026, .0046, .0006)), (0, 0, 0), rot('z', q)) for q, k in ((0, 1), (180, -1))])
SIDE_ = V(H[2][1] - H[4][1], H[4][0] - H[2][0]); SIDE_ *= .0092 / np.linalg.norm(SIDE_) * (1 if SIDE_ @ H[3] > 0 else -1)          # between two of its bolts the rear housing has a straight edge; the bracket's own bolt ends in the front housing, and only that one and the gasket have an ear there (F41597, RM915E 51-15)
r = join(slathe([(0, -.0381), (.0290, -.0381), (.0330, -.0360), (.0345, -.0320), (.0350, -.0100), (.0362, .0004), (0, .0004)], r=.0008), [sz(p, -.0112, .0004, .0092, None, .0012) for p in M8], [sz(p, -.0252, .0004, .0086, .0092, .0012) for p in (H[2], H[4])], [sz(p, -.0381, .0004, .0100, .0106, .0012) for p in LONG],
         sbox((0, .0330, -.0085), (.0300, .0230, .0178), .005), [splate([p * .5, p * .95 + V(-p[1], p[0]) * .10, p * .95 - V(-p[1], p[0]) * .10], -.0100, .0004, 'xy', .001) for p in H if p is not OWN],
         splate([H[2] * .5, H[2] + SIDE_, H[4] + SIDE_, H[4] * .5], -.0110, .0004, 'xy', .001), [splate([p * .5, p * .95 + V(-p[1], p[0]) * .07, p * .95 - V(-p[1], p[0]) * .07], -.0360, 0, 'xy', .001) for p in LONG], k=.0036)
r = thin(cast(r, .0012, .00005), 9000)
r -= U(ext(disc(.0305, n=96), -.0146, .01, 'xy'), turn([(.0162, -.0310), (.0162, -.0262), (.0270, -.0262), (.0270, -.01), (0, -.01), (0, -.0250), (.0101, -.0250), (.0101, -.0310)], n=72), ext(soft(outline([(-.0085, .0200), (.0085, .0200), (.0085, .0405), (-.0085, .0405)]), .003), -.0125, .01, 'xy'))
rr = faced(r, 'alu_rough', box((0, 0, .0096), (.2, .2, .0200)), turn([(.0100, -.0258), (.0283, -.0258), (.0283, -.0146), (.0305, -.0146), (.0305, .01), (0, .01), (0, -.0254), (.0100, -.0254)], n=96), turn([(.0101, -.0310), (.0104, -.0310), (.0104, -.0254), (.0099, -.0254), (.0099, -.0268), (.0088, -.0268), (.0088, -.0289), (.0101, -.0289)], n=56), box((0, 0, -.0479), (.2, .2, .0200)), [z_(p, -.05, -.0105, .0100) for p in (H[0], H[6])], [z_(p, -.05, -.0245, .0098) for p in (H[2], H[4])],
           [z_(p, -.05, .01, .0043, 20) for p in M8], [z_(p, -.05, .01, .0053, 24) for p in LONG], n=8000)
rr = [(m.trim_by_plane((0, 0, 1), -.03785), t) for m, t in rr]
gask = plate(fillet(merge(disc(.0335, n=80), [disc(.0092, p, 28) for p in H], disc(.0150, (0, .0310), 28)), .006) - merge(disc(.0305, n=80), soft(outline([(-.0095, .0200), (.0095, .0200), (.0095, .0415), (-.0095, .0415)]), .003)) - merge([disc(.0043, p, 20) for p in M8], [disc(.0053, p, 24) for p in (*LONG, OWN)]), -.0004, 0, .00008)

# flow valve side, each drawn along the bore with z = x of the pump
# the flow valve and the relief valve inside it, laid out along Toyota's section (F41622) at the size of the bore; z = 0 is the end that faces the spring
spool = turn([(0, 0), (.0053, 0), (.00565, .0004), (.00565, .0082), (.0068, .0082), (.00719, .0086)] + [p for z in (.0113, .0147, .0178) for p in ((.00719, z), (.0069, z + .0001), (.0069, z + .0005), (.00719, z + .0006))]
             + [(.00719, .0204), (.0068, .0208), (.0054, .0208), (.0054, .0248), (.0068, .0248), (.00719, .0252), (.00719, .0259), (.0066, .0259), (.0066, .0282), (.00719, .0282), (.00719, .0292), (.0068, .0296), (.0048, .0296), (.0048, .0343), (.0044, .0347), (0, .0347)], n=64)
spool -= U(turn([(0, -.001), (.0036, -.001), (.0036, .0249), (0, .0252)], n=40), z_((0, 0), .0303, .04, .00226, 24), z_((0, 0), .02, .04, .0008, 14), [cyl((0, 0, .0228), polar(.01, q, .0228), .0016, n=16) for q in (0, 90, 180, 270)])
rod = turn([(0, .0303), (.00226, .0303), (.00226, .0347), (.0029, .0347), (.0029, .0358), (.0010, .0372), (.0008, .0376), (.0008, .0417), (.0014, .0434), (.0014, .0504), (.0010, .0508), (0, .0508)], n=28)
rseat = turn([(.0010, .0066), (.0028, .0056), (.0030, .0033), (.0030, .0031), (.0034, .0031), (.0036, .0033), (.0036, .01186), (.0034, .01186), (.0010, .01026)], n=36)
sieve = turn([(0, .0058), (.0010, .0056), (.0020, .0051), (.0026, .0043), (.0027, .0034), (.0030, .0033), (.0030, .0030), (.0024, .0030), (.0023, .0042), (.0018, .0048), (.0009, .0053), (0, .0055)], n=30)
sieve -= U([z_((x * .0009, y * .0009), .0042, .0060, .00027, 4) for x in range(-2, 3) for y in range(-2, 3) if x * x + y * y < 5])
rguide = turn([(0, .0138), (.0010, .01314), (.0029, .01314), (.0032, .0134), (.0032, .0141), (.0020, .0141), (.00145, .0145), (.00145, .0190), (.0012, .0193), (0, .0193)], n=28)
rguide -= U([place(box((.0027, 0, .0134), (.0022, .01, .0018)), (0, 0, 0), rot('z', q)) for q in (0, 120, 240)])          # flats, so the fluid gets past
nut_ = lambda af, z0, z1: cyl((0, 0, z0), (0, 0, z1), af / math.sqrt(3), n=6)
round_ = lambda af, z0, z1: turn([(0, z0), (af * .49, z0), (af * .585, z0 + af * .055), (af * .585, z1 - af * .055), (af * .49, z1), (0, z1)], n=48)      # chamfers both ends of a hexagon
union = U(thread(.022, .0015, .0320, .0446, 26), turn([(0, .0265), (.0080, .0265), (.0088, .0273), (.0088, .0322), (0, .0322)], n=40), turn([(0, .0440), (.0097, .0440), (.0097, .0470), (0, .0470)], n=40), nut_(.024, .0466, .0690) ^ round_(.024, .0466, .0690))
union -= U(place(drilled(.016, .0150, .0135, n=26), (0, 0, .0690)), z_((0, 0), .02, .06, .0022, 24), z_((0, 0), .02, .0330, .0050, 28), z_((0, 0), .0445, .06, .0036, 28), cyl((0, -.012, .0289), (0, .012, .0289), .0010, n=12))
eye = U(turn([(.0085, .0704), (.0155, .0704), (.0160, .0709), (.0160, .0839), (.0155, .0844), (.0085, .0844)], n=56), cyl((0, -.0060, .0774), (0, -.0230, .0774), .0066, .0070, n=28), pipe([(0, -.0200, .0774), (0, -.0400, .0774), (0, -.0520, .0790), (0, -.0640, .0850)], .0058, 16, 5)) - turn([(.0080, .0720), (.0112, .0720), (.0112, .0828), (.0080, .0828)], n=40) - z_((0, 0), .06, .09, .0086, 40) - cyl((0, 0, .0774), (0, -.0400, .0774), .0036, n=16)
eye = place(eye, (0, 0, 0), rot('z', -14))
# its bent stop, read from F41567 (RM915E 51-24), which looks along the port: a strip welded under the ring, with a foot that lies against the back of the front bracket; and a square tab on the far side of the ring
strip = lambda q, x0, x1: ext(soft(outline([(y - FV[0], z - FV[1]) for z, y in q]), .0004), x0 - DX, x1 - DX, 'xy')
eye += (strip([(.0402, .0198), (.0381, .0229), (STOP - .0026, .0180), (STOP - .0026, .0048), (STOP, .0048), (STOP, .0157)], .0616, .0700) + strip([(STOP - .0026, .0178), (STOP - .0026, .0048), (STOP, .0048), (STOP, .0157), (STOP + .0004, .0160)], .0535, .0700)
        + strip([(.0411, .0480), (.0317, .0529), (.0286, .0463), (.0385, .0432)], .0640, .0730)) - z_((0, 0), .06, .09, .0110, 40)
hbolt = U(screwbolt(.016, .0300, threaded=.0130, head='hex', af=.024, h=.0100, n=26, waist=.0142), turn([(0, 0), (.0118, 0), (.0118, .0012), (0, .0012)], n=36)) - U(place(drilled(.010, .0125, .0100, n=18), (0, 0, .0100)), z_((0, 0), -.04, -.0050, .0040, 20), cyl((-.01, 0, -.0085), (.01, 0, -.0085), .0028, n=16))
wash = turn([(.0083, 0), (.0118, 0), (.0118, .0014), (.0083, .0014)], n=48)
sw = [(U(thread(.010, .00125, -.0095, 0, 18).rotate([0, 0, 48]), turn([(0, -.0004), (.0068, -.0004), (.0068, .0010), (0, .0010)], n=28), nut_(.017, .0010, .0085) ^ round_(.017, .0010, .0085)), 'brass'),
      (U(turn([(0, .0080), (.0072, .0080), (.0072, .0130), (.0060, .0142), (0, .0142)], n=32), plate(soft(outline([(-.0062, -.0052), (.0062, -.0052), (.0062, .0052), (-.0062, .0052)]), .0014), .0135, .0290, .0004), box((0, .0060, .0230), (.0050, .0024, .0040))) - ext(soft(outline([(-.0048, -.0039), (.0048, -.0039), (.0048, .0039), (-.0048, .0039)]), .0008), .0170, .04, 'xy'), 'black'), (box((0, 0, .0210), (.0050, .0008, .0120)), 'brass')]

# suction side, drawn with z = y of the pump measured from the pad
dn = V(math.cos(math.radians(27)), -.6 * math.sin(math.radians(27)), .8 * math.sin(math.radians(27)))          # the pipe: 27 degrees off the pressure port, leaning up and toward the pulley as in F41567
suct = U(plate(CS.batch_hull([disc(.0142, n=48), disc(.0076, (-.0205, 0), 28)]), 0, .0070, .0008, 3), rbox((0, 0, .0125), (.0236, .0236, .0200), .0026, 10), turn([(0, -.0098), (.0078, -.0098), (.0083, -.0093), (.0083, -.0070), (.0070, -.0070), (.0070, -.0044), (.0083, -.0044), (.0083, .001), (0, .001)], n=48),
         place(turn([(0, 0), (.0092, 0), (.0092, .0310), (.0100, .0320), (.0100, .0332), (.0092, .0344), (.0088, .0360), (0, .0360)], n=44), (0, 0, .0104), frame(dn)) - box((0, 0, -.02), (.1, .1, .0400)))
suct -= U(z_((0, 0), -.02, .0120, .0058, 32), ball((0, 0, .0104), .0074, 24), place(z_((0, 0), 0, .05, .0074, 36), (0, 0, .0104), frame(dn)), z_((-.0205, 0), -.01, .02, .0033, 20))

RIM = .0654                                                      # back of the pulley rim, 6 mm in front of the housing
pulley = turn([(.0040, .0618), (.0135, .0618), (.0140, .0623), (.0140, .0688), (.0156, .0700), (.0400, .0700), (.0436, .0684), (.0470, RIM + .0004), (.0475, RIM), (.0553, RIM), (.0558, RIM + .0004), (.0558, RIM + .0009), (.0525, RIM + .00127)] + grooves(.0525, .01446, 4, RIM + .00127)[1:-1]
              + [(.0525, RIM + .01573), (.0558, RIM + .0161), (.0558, RIM + .0166), (.0553, RIM + .0170), (.0480, RIM + .0170), (.0474, RIM + .0164), (.0468, .0762), (.0430, .0730), (.0205, .0730), (.0150, .0772), (.0140, .0815), (.0136, .0820), (.0040, .0820)], n=96)
pulley -= U(ext(grow2(splined(.0068, 26, .0006), .00006), .05, .09, 'xy'), z_((0, 0), .05, .0636, .0076, 40), [z_(polar(.0340, 90 * i), .05, .09, .0115, 36) for i in range(4)])

# brackets. The front one is traced from F41492 in RM915E, whose view was set up from the three bolt holes; good to about 3 mm
SLOT = V(.0625, -.0318)                                         # the pump swings about the bolt in the open hook
seen = lambda x, y: (rot('z', -137)[:2, :2] @ (x * .001, y * .001))     # a point of A62382, RM915E 14-141, measured in mm from the shaft, in the frame of the pump
LOCK = seen(98.3, -11.4)                                        # the lock bolt screws in here; it slides in the slot of a loose plate on the engine
edge = [(58.4, 11.2), (59.7, 6.9), (60.4, -2.4), (56.9, -5.2), (56.4, -9.7), (61.1, -16.5), (72.7, -26.4), (74.2, -30.7), (71.0, -38.0), (65.9, -43.0), (54.9, -42.7), (40.7, -40.7), (8.2, -54.9), (-25.2, -48.8), (-30.0, -20.0), (0, 0), (30.0, 0), (29.1, 6.6), (32.5, 13.1), (42.0, 14.8), (48.5, 12.9)]
fb = merge(outline([(x * .001, y * .001) for x, y in edge]), disc(.0125, OWN, 32)) - disc(.0345, n=96) - disc(.0140, H[5], 32)
arm = merge(CS([[seen(*p) for p in ((30, 36), (50.8, 27.6), (83.9, 11), (98.3, -11.4), (73.4, -21.5), (56.3, -17.4), (34, -10))][::-1]]), CS.batch_hull([disc(.0130, LOCK, 40), CS([[seen(*p) for p in ((83.9, 11), (73.4, -21.5), (80, -8))]])])) - disc(.0345, n=96) - disc(.0140, H[5], 32)
fb = fillet(merge(fb, arm, *[disc(.0098, p, 32) for p in (H[1], OWN)]), .004).simplify(5e-5)
# seen from the side the arm rises toward the belt and passes in front of the belt tensioner and the lower timing cover, and ends in a thick eye with the thread for the lock bolt. RM915E 14-141 shows the slotted plate in front of that cover, and the eye lies right behind the plate
EYE_ = .0719                                                    # front face of the eye
side = [(-.08, STOP), (.0420, STOP), (.0650, .0580), (.0850, EYE_ - .0090), (.12, EYE_ - .0090), (.12, EYE_), (.0830, EYE_), (.0610, .0600), (.0395, TOP_), (-.08, TOP_)]
fb = meet(splate(fb.to_polygons()[0], .0200, .0780, 'xy', .0002), splate(side, -.1, .1, 'yz', .0008).at((0, 0, 0), rot('z', math.degrees(math.atan2(LOCK[1], LOCK[0])) - 90)), k=.0012)
fb = faced(cast(fb, .0007, .00006), 'dark_steel', z_(LOCK, EYE_, .0800, .0116, 40), z_(LOCK, .0300, .0560, .0056, 28), z_(H[1], .02, .05, .0055, 28), z_(OWN, .02, .05, .0055, 28), ext(CS.batch_hull([disc(.0054, SLOT, 24), disc(.0054, SLOT + V(.024, -.018), 24)]), .02, .05, 'xy'), mat='steel', n=3500, holes=[put(tapped(.010, .0140, n=20), xf((*LOCK, EYE_)))])
rb = fillet(merge(CS.batch_hull([disc(.0120, H[1], 32), disc(.0105, V(0, 0), 28)]), CS.batch_hull([disc(.0105, V(0, 0), 28), disc(.0120, H[5], 32)]), CS.batch_hull([disc(.0120, H[1], 32), disc(.0112, SLOT, 32)])), .008).simplify(5e-5) - CS.square([.0200, .0400], True).rotate(-92).translate([float(x) for x in SLOT + polar(.0182, -92)])      # a flat on the ear, to clear the rear manifold
# its ear steps 6 mm toward the pulley, so the nut of the pivot bolt stays clear of the exhaust manifold behind it
EAR = -.0320                                                    # front face of the ear
low = [(-.06, -.0380), (.0330, -.0380), (.0420, EAR), (.09, EAR), (.09, EAR - BT), (.0440, EAR - BT), (.0350, -.0380 - BT), (-.06, -.0380 - BT)]
rb = meet(splate(rb.to_polygons()[0], -.0480, -.0250, 'xy', .0002), splate(low, -.1, .1, 'yz', .0006).at((0, 0, 0), rot('z', math.degrees(math.atan2(*(SLOT - H[1])[::-1])) - 90)), k=.0010)
rb = faced(cast(rb, .0008, .00005), 'dark_steel', [z_(p, -.0480, -.0250, .0055, 28) for p in (H[1], H[5])], z_(SLOT, -.0480, -.0250, .0054, 28), mat='steel', n=2600)
wnut = lambda p, z: place(hexnut(.010, .00125, .015, .0080, False, 18), (*p, z), rot('x', 180))

# ---- placing ---------------------------------------------------------------------------------------------------------
at = lambda p=(0, 0, 0), R=None, **k: S @ xf(p, R=R, **k)
FL, FVZ = at((DX, *FV), z=(1, 0, 0), x=(0, 1, 0)), -.0085        # along the flow valve bore, and where the valve starts in it
SC = 'Scaled from Toyota’s drawings: '
L('ps_nut', 'Pulley nut', a, (hexnut(.012, af=.019, h=.0100, n=24), 'steel'), at((0, 0, .0820)), out=mv(.152), thread=(.012, .00125, .0100), fits='ps_shaft', fn='Holds the pulley on the shaft.', note='Torque from Toyota. The 19 mm hexagon is scaled from its drawing.')
L('ps_pulley', 'Pump pulley', a, (pulley, 'dark_steel'), S, out=mv(.134), fits='ps_shaft', fn='Driven by the narrow belt from the crankshaft. The holes take the tool that keeps it from turning.', note='Four grooves, to match the narrow belt. No size is printed. Scaled from RM915E 51-24: 112 mm across both rims, 17 mm wide, 6 mm in front of the housing, with a 28 mm collar behind. The four holes come from the view of the fitted pump. How deep the disc sits is by eye.')
L('ps_shaft', 'Pump shaft', a, (shaft, 'steel'), S, out=mv(.100), src='der', fits='ps_bushing ps_rotor', flex='ps_seal', fn='Turns the rotor. It runs in the long bushing on a film of fluid.', note='The gap to the bushing is drawn at 0.04 mm; Toyota asks for 0.027 to 0.054. ' + SC + '17.5 mm thick and 111 mm long.')
L('ps_seal', 'Shaft seal', a, seal, S, out=mv(.018), flex='ps_shaft', fits='ps_shaft ps_front', src='der', fn='Keeps the fluid in where the shaft leaves the housing.', note=SC + '35 mm across. The two lips show in the drawing.')
L('ps_front_bolt', 'Front bracket bolt', a, (screwbolt(.010, .0190 + BT, head='flange', n=20), 'steel'), at((*OWN, TOP_)), out=mv(.080), thread=(.010, .00125, .0190), fits='ps_front', fn='Holds the front bracket to the pump.', note='Torque from Toyota. Size by eye.')
L('ps_front_bracket', 'Front bracket', a, fb, S, out=mv(.052), fn='The pump hangs on it and swings about the bolt in the open hook. The lock bolt goes through a slotted plate on the engine into the eye at its lower end.', note='Outline, both bolt holes and the open hook are traced from Toyota’s view of it, good to about 3 mm. The edges of the lower arm and the place of its eye come from the view of the fitted pump on RM915E 14-141. The sheet is 4.5 mm thick, measured on RM915E 51-24 to about half a millimeter. It stands 33 mm behind the pulley; that page gives 32 to 34, depending on which known size sets the scale. The step in the arm is by eye.')
L('ps_bushing', 'Shaft bushing', a, (bush, 'brass'), S, out=mv(0), src='der', fits='ps_front', fn='The shaft runs in it. Toyota does not sell it apart from the pump.', note='The gap to the shaft is Toyota’s. ' + SC + '42 mm long, 2.5 mm thick.')
L('ps_front', 'Front housing', a, fr, S, out=mv(0), src='der', fn='Carries the shaft, the flow valve and both hose ports.', note=SC + '59 mm tall, valve bore 14.5 mm across, 34 mm from the shaft and 27 mm above the joint. The seven holes come from the view of the gasket, the small passage above the valve from the section. Where the ports and the other passages run is by eye.')
L('ps_pin', 'Straight pin', a, (pin, 'steel'), [at((*p, 0)) for p in PIN], out=mv(-.030), fits='ps_front', fn='Two pins line up the cam ring and the side plate.', note='Two, across from each other, as Toyota shows them; where they stand is read from its view of the gasket. Size by eye.')
L('ps_rotor', 'Rotor', a, (rotor, 'machined'), S, out=mv(-.046), src='der', fits='ps_shaft', fn='Spins with the shaft and carries the ten vanes in its slots.', note='The slots are 0.02 mm wider than the vanes; Toyota allows 0.03. The 37 mm size is scaled from the drawings.')
L('ps_vane', 'Vane', a, (vane, 'steel'), [at((*polar(rc(36 * i) - VH - .00002, 36 * i), -T / 2), rot('z', 36 * i)) for i in range(10)], out=[mv(-.046, *polar(.014, 36 * i)) for i in range(10)], via=[mv(-.017)], src='pub', fits='ps_rotor', fn='Ten small blades. Fling outward against the cam ring and push the fluid along.', note='Toyota prints the smallest it accepts: 8.7 mm high, 1.4 mm thick and 14.991 mm long. These are drawn 8.9, 1.42 and 14.996.')
L('ps_snap', 'Shaft snap ring', a, (ring_, 'steel'), at((0, 0, -.0163)), out=mv(-.050), flex='ps_shaft', fits='ps_shaft', fn='Keeps the rotor on the shaft.', note='By eye.')
L('ps_cam', 'Cam ring', a, (cam, 'machined'), S, out=mv(-.078), src='der', fits='ps_pin ps_vane', fn='Its oval hole makes the vanes slide in and out as they go round. That draws fluid in and presses it out, twice per turn.', note='15 mm thick, to suit the printed vane length. ' + SC + '56 mm across. The gaps in its rims, the two pin holes and the two small holes beside them are placed from Toyota’s views, good to about 5 degrees. How oval the bore is, is by eye.')
L('ps_side', 'Rear side plate', a, (plate_, 'machined'), S, out=mv(-.090), src='der', fits='ps_pin', fn='Closes the pump chamber from behind. Fluid pressure and the wave washer press it on.', note=SC + '56 mm across. The gaps in its rim line up with those of the cam ring, as Toyota says. Its ports are by eye.')
L('ps_oring_large', 'Large housing O-ring', a, (oring(.0272, .00118, n=72, k=12).translate([0, 0, -.0192 - .00118]), 'rubber'), S, out=mv(-.110), flex='ps_side ps_rear', fits='ps_side ps_rear', fn='Seals the side plate in the rear housing.', note='Toyota shows two O-rings here, one large and one small. Size by eye.')
L('ps_wave', 'Wave washer', a, (wave, 'steel'), at((0, 0, -.02485), rot('z', 97)), out=mv(-.115), fits='ps_side ps_rear', src='est', fn='A springy ring that keeps the side plate pressed on. Its two tabs sit in slots of the plate.', note='Its two tabs are Toyota’s. Size and waves by eye.')
L('ps_oring_small', 'Small housing O-ring', a, (oring(.0096, .00095, n=48, k=12).translate([0, 0, -.02785 - .00095]), 'rubber'), S, out=mv(-.122), flex='ps_side ps_rear', fits='ps_side ps_rear', fn='Seals the middle of the side plate.', note='Toyota shows two O-rings here, one large and one small. Place and size by eye.')
L('ps_gasket', 'Housing gasket', a, (gask, 'gasket'), S, out=mv(-.156), src='der', fn='Seals the joint between the two housings.', note='Outline and seven holes read from Toyota’s view of it.')
L('ps_rear', 'Rear housing', a, rr, S, out=mv(-.172), src='der', fn='Cup-shaped cover over the pump chamber.', note=SC + '38 mm deep. Its edge runs straight between the two long bolts; the bolt of the front bracket ends in the front housing (RM915E 51-15). The ribs outside and the chamber round the cam ring are by eye.')
L('ps_housing_bolt', 'Housing bolt, short', a, (screwbolt(.008, .0225, head='flange', af=.012, n=18), 'steel'), [at((*p, -.0105), rot('x', 180)) for p in (H[0], H[6])], out=mv(-.222), thread=(.008, .00125, .0118), fits='ps_front', fn='Two short and two long bolts clamp the housings together.', note='Torque from Toyota. Size by eye.')
L('ps_housing_bolt_long', 'Housing bolt, long', a, (screwbolt(.008, .0390, threaded=.018, head='flange', af=.012, n=18), 'steel'), [at((*p, -.0245), rot('z', q) @ rot('x', 180)) for p, q in ((H[2], 20), (H[4], 0))], out=mv(-.222), thread=(.008, .00125, .0148), fits='ps_front', fn='Two short and two long bolts clamp the housings together.', note='Torque from Toyota. Size by eye.')
L('ps_rear_bracket', 'Rear bracket', a, rb + [(U([wnut(p, -.0380 - BT) for p in LONG] + [wnut(SLOT, EAR - BT)]), 'steel')], S, out=mv(-.250), fn='Second support of the pump. Three nuts are welded to it: two for the long bolts, one for the bolt the pump swings on.', note='By eye. Toyota’s views show an ear with one hole that rises above the pump. The sheet is 4.5 mm thick, measured on RM915E 51-24 to about half a millimeter. The 6 mm step in the ear and the nut on it are by eye.')
L('ps_long_bolt', 'Bracket long bolt', a, (screwbolt(.010, .0855, threaded=.022, head='flange', n=20), 'steel'), [at((*p, TOP_), rot('z', 270)) for p in LONG], out=mv(.136), thread=(.010, .00125, .0080), fits='ps_rear_bracket', src='der', fn='Two long bolts run through both housings into the rear bracket.', note='Torque from Toyota. Its length, 86 mm, is what the drawn housings call for.')
# flow valve and pressure hose
L('ps_switch', 'Pressure switch', a, sw, FL @ xf((0, 0, .0958)), out=mv(0, .2135), thread=(.010, .00125, .0095), fits='ps_hose_bolt', fn='Tells the engine computer when the steering works hard, so the idle speed can be raised.', note='Torque from Toyota. Shape by eye.')
L('ps_hose_bolt', 'Pressure hose bolt', a, (hbolt, 'steel'), FL @ xf((0, 0, .0858)) @ xf(R=rot('z', 267)), out=mv(0, .1915), thread=(.016, .0015, .0130), fits='ps_union', fn='Hollow bolt. The fluid leaves the pump through it.', note='Torque from Toyota. Size by eye.')
L('ps_hose_gasket', 'Pressure hose gasket', a, (wash, 'copper'), [FL @ xf((0, 0, .0844)), FL @ xf((0, 0, .0690))], out=[mv(0, .1535), mv(0, .1415)], fn='A new one goes on each side of the hose end.', note='By eye.')
L('ps_hose_end', 'End of the pressure hose', a, (eye, 'steel'), FL, out=mv(0, .1475), fn='Carries the fluid to the steering gear. Only its end is drawn here.', note='Ring 32 mm across, bent stop, tab and direction of the pipe follow Toyota’s view along the port (RM915E 51-24). How far the stop reaches toward the pump is by eye: just enough to touch the bracket.')
L('ps_union', 'Pressure port union', a, (union, 'steel'), FL @ xf(R=rot('z', 195)), out=mv(0, .1325), thread=(.022, .0015, .0110), fits='ps_front', src='der', fn='Closes the flow valve bore and takes the pressure hose.', note='The 24 mm hexagon is Toyota’s. The rest is scaled from its drawings or by eye.')
L('ps_oring_union', 'Pressure port O-ring', a, (oring(.0109, .00117, .94, n=48, k=16).translate([0, 0, .04445]), 'rubber'), FL, out=mv(0, .110), flex='ps_union ps_front', fits='ps_union ps_front', fn='Seals the union.', note='By eye. Drawn squeezed: 2.2 mm high in a room of 2.1 mm.')
RV = 'Scaled from Toyota’s section of the valve to fit the bore. '
OUTV = [mv(0, .080), mv(0, .110)]                               # the valve leaves the bore whole, then steps off its inner pieces, which line up beside it
inner = lambda d: dict(out=mv(-.030, d), via=[mv(0, .080), mv(0, .080)])
L('ps_valve', 'Flow control valve', a, [(spool, 'machined'), (rod, 'steel')], FL @ xf((0, 0, FVZ)), out=mv(0, .110), via=OUTV, src='der', fits='ps_front', fn='Lets surplus fluid run back at high speed, so the flow to the steering stays even. The thin tip narrows the orifice as the valve moves.', note=RV + 'Not printed: any size of it.')
L('ps_relief_seat', 'Relief valve seat', a, [(rseat, 'steel'), (sieve, 'brass')], FL @ xf((0, 0, FVZ)), **inner(.080), src='der', fits='ps_valve', fn='Pressed into the flow valve. Its screen keeps dirt from the ball.', note=RV + 'The mesh of the screen is by eye.')
L('ps_relief_ball', 'Relief valve ball', a, (ball((0, 0, 0), .00175, 24), 'steel'), FL @ xf((0, 0, FVZ + .0117)), **inner(.0865), src='der', fits='ps_relief_seat', fn='When the steering is held at full lock the pressure lifts this ball off its seat, and the valve lets the fluid go round.', note=RV + '3.5 mm across.')
L('ps_relief_guide', 'Relief valve guide', a, (rguide, 'steel'), FL @ xf((0, 0, FVZ)), **inner(.090), src='der', fits='ps_relief_ball', fn='Passes the push of the spring to the ball.', note=RV + 'The three flats are by eye.')
L('ps_relief_spring', 'Relief valve spring', a, (spring(.0029, .00045, .0110, 6, 8, 16), 'steel'), FL @ xf((0, 0, FVZ + .0140)), **inner(.099), src='der', fits='ps_relief_guide ps_valve', flex='ps_valve ps_relief_guide', fn='Sets the highest pressure of the pump.', note=RV + 'Wire and coils by eye.')
L('ps_spring', 'Flow valve spring', a, (spring(.0064, .00055, .0330, 9, 8, 20), 'steel'), FL @ xf((0, 0, -.0332)), out=mv(0, .085), fits='ps_valve ps_front', src='der', fn='Pushes the flow valve toward the union.', note='Toyota wants a free length of at least 32.24 mm. It is drawn 32.8 mm long, so it hardly presses here. Wire and coils by eye.')
# suction side
SV = at((SU[0], .0515, SU[1]), z=(0, 1, 0), x=(1, 0, 0))
L('ps_suction_bolt', 'Suction port bolt', a, (screwbolt(.006, .0160, head='flange', n=16), 'steel'), SV @ xf((-.0205, 0, .0070)), out=mv(0, 0, .050), thread=(.006, .001, .0090), fits='ps_front', fn='Holds the suction port.', note='Torque from Toyota. Size by eye.')
L('ps_suction', 'Suction port union', a, (suct, 'alu'), SV, out=mv(0, 0, .030), fits='ps_front', src='der', fn='The hose from the fluid tank pushes onto it.', note=SC + 'block 24 mm wide, its top 74 mm over the shaft, pipe 18 mm across. The middle of its mouth stands 75 mm over the shaft and 24 mm in front of the joint, and the pipe points about 27 degrees off the pressure port, as on RM915E 51-24.')
L('ps_oring_suction', 'Suction port O-ring', a, (oring(.0078, .00100, n=40, k=12).translate([0, 0, -.0057 - .00100]), 'rubber'), SV, out=mv(0, 0, .022), flex='ps_suction ps_front', fits='ps_suction ps_front', fn='Seals the suction port.', note='By eye.')

q = 'RM915E 51-'
step(a, ['ps_switch'], 'Unscrew the pressure switch from the hose bolt.', back='Screw the pressure switch into the hose bolt. Keep fluid off its plug.', tool='Open-end wrench', torque=(21,), care='A switch that has been dropped must be replaced.', src=q + '17')
step(a, ['ps_hose_bolt', 'ps_hose_gasket', 'ps_hose_end'], 'Hold the union with a 24 mm wrench, undo the hose bolt and take off the hose end with its two gaskets.', back='Fit the hose end with new gaskets, its stop against the front bracket, and tighten the hose bolt.', tool='24 mm wrench, torque wrench', torque=(51.5,), src=q + '24')
step(a, ['ps_nut'], 'Hold the pulley with the special tool and undo its nut.', back='Hold the pulley and tighten its nut.', tool='Pulley holder', torque=(44,), src=q + '18')
step(a, ['ps_pulley'], 'Take the pulley off the splines of the shaft.', back='Slide the pulley onto the splines.', src=q + '18')
step(a, ['ps_suction_bolt'], 'Undo the bolt of the suction port.', back='Tighten the bolt of the suction port.', tool='10 mm socket', torque=(13,), src=q + '18')
step(a, ['ps_suction', 'ps_oring_suction'], 'Pull out the suction port with its O-ring.', back='Oil a new O-ring and push in the suction port.', src=q + '18')
step(a, ['ps_union', 'ps_oring_union'], 'Unscrew the pressure port union with its O-ring.', back='Oil a new O-ring, fit it and tighten the union.', tool='24 mm wrench', torque=(83,), src=q + '18')
step(a, ['ps_valve', 'ps_relief_seat', 'ps_relief_ball', 'ps_relief_guide', 'ps_relief_spring'], 'Take out the flow control valve. Do not scratch it. Toyota renews it whole; here the relief valve inside it is laid out too.', back='Oil the flow control valve and slide it in. It must sink by its own weight.', src=q + '18')
step(a, ['ps_spring'], 'Take out the spring behind the valve.', back='Oil the spring and drop it in.', src=q + '18')
step(a, ['ps_long_bolt', 'ps_rear_bracket'], 'Undo the two long bolts and take off the rear bracket.', back='Fit the rear bracket and tighten the two long bolts.', tool='14 mm socket', torque=(43,), src=q + '18')
step(a, ['ps_housing_bolt', 'ps_housing_bolt_long'], 'Undo the four bolts of the rear housing.', back='Tighten the four bolts of the rear housing.', tool='12 mm socket', torque=(24,), src=q + '18')
step(a, ['ps_rear', 'ps_oring_small'], 'Lift off the rear housing with its O-ring.', back='Oil a new O-ring and set the rear housing on.', src=q + '18')
step(a, ['ps_gasket'], 'Take off the gasket.', back='Lay on a new gasket.', src=q + '18')
step(a, ['ps_wave'], 'Lift the wave washer off the side plate.', back='Lay on the wave washer with its tabs in the slots of the side plate.', src=q + '18')
step(a, ['ps_side', 'ps_oring_large'], 'Take off the rear side plate with its O-ring.', back='Oil a new O-ring and set the side plate on the pins, notch over notch.', src=q + '18')
step(a, ['ps_cam'], 'Slide the cam ring off the two pins.', back='Slide the cam ring onto the pins with its scratched mark facing you.', src=q + '18')
step(a, ['ps_vane'], 'Take out the ten vanes and keep them together.', back='Oil the ten vanes and drop them into the slots, round edge outward.', src=q + '18')
step(a, ['ps_snap'], 'Pry the snap ring off the end of the shaft.', back='Fit a new snap ring.', tool='Screwdriver; snap ring pliers to fit', src=q + '18')
step(a, ['ps_rotor'], 'Slide the rotor off the splines.', back='Slide the rotor onto the splines.', src=q + '18')
step(a, ['ps_pin'], 'Pull out the two straight pins. Toyota leaves them in.', back='Push the two straight pins into the front housing.')
step(a, ['ps_shaft'], 'Pull the shaft out toward the pulley side.', back='Oil the bushing and slide the shaft in. Mind the lip of the seal.', src=q + '18')
step(a, ['ps_front_bolt', 'ps_front_bracket'], 'Undo the bolt and take off the front bracket.', back='Fit the front bracket and tighten its bolt.', tool='14 mm socket', torque=(43,), src=q + '19')
step(a, ['ps_seal'], 'Tap the shaft seal out from inside. Do not hurt the bushing.', back='Press in a new seal, the right way round.', tool='Seal puller and hammer; press to fit', src=q + '19')
step(a, ['ps_bushing', 'ps_front'], 'What is left is the front housing with its bushing.', back='Start with the front housing. Its bushing stays in.')

mesh_up(__name__, only='ps_front_bolt ps_housing_bolt ps_housing_bolt_long ps_suction_bolt')
in_mesh(ps_nut=146)
slim(a, .72, ps_front=1, ps_rear=1, ps_front_bracket=1, ps_pulley=.7)
linked(a, 'nut=pulley_nut pulley shaft seal=oil_seal front_bolt=bracket_front_bolt front_bracket=bracket_front bushing=housing_front front=housing_front pin=straight_pin rotor vane snap=snap_ring cam=cam_ring side=side_plate oring_large wave=wave_washer oring_small gasket rear=housing_rear housing_bolt housing_bolt_long=housing_bolt rear_bracket=bracket_rear long_bolt=bracket_long_bolt switch=pressure_switch union=pressure_union oring_union=pressure_oring valve=flow_valve spring=flow_spring suction_bolt suction=suction_union oring_suction=suction_oring')


def moves(say=print):
    """Turn the pump, follow the vanes and the fluid. Returns what does not work."""
    bad = grip('ps_pump')
    q_ = shapes(S, [i for i, p in PIECE.items() if p['asm'] == a and i not in ('ps_relief_seat',)])
    q_['ps_relief_seat'] = [put(geo_of('ps_relief_seat')[0][0], np.linalg.inv(S) @ PIECE['ps_relief_seat']['at'][0])]      # without its screen, whose mesh is finer than the cells below
    spin = lambda m, d: m.rotate([0, 0, float(d)])
    blade = geo_of('ps_vane')[0][0]
    stop, plate_f = q_['ps_hose_end'][0], q_['ps_front_bracket'][0]
    if shared(stop, plate_f) > .05 or shared(stop.translate((0, 0, .0001)), plate_f) < .05:
        bad.append('the stop of the pressure hose does not lie against the front bracket')
    going = [i for i in ('ps_rotor', 'ps_shaft', 'ps_snap', 'ps_pulley', 'ps_nut')]
    still = [i for i in ('ps_front', 'ps_cam', 'ps_side', 'ps_pin', 'ps_bushing', 'ps_rear', 'ps_front_bracket', 'ps_oring_small', 'ps_long_bolt', 'ps_front_bolt', 'ps_union', 'ps_hose_end', 'ps_suction')]
    for d in range(0, -360, -24):                                # clockwise from the pulley, as the belt turns it
        run = [(i, spin(q_[i][0], d)) for i in going] + [('ps_vane', spin(blade.translate([rc(36 * i + d) - VH - .00005, 0, -T / 2]), 36 * i + d)) for i in range(10)]
        for i, m in run:
            for j in still:
                v = sum(shared(m, n) for n in q_[j])
                if v > .05:
                    bad.append('%s cuts %s by %.2f mm3 at %.0f degrees' % (i, j, v, d))
        v = max(shared(m, run[0][1]) for i, m in run if i == 'ps_vane')
        if v > .01:
            bad.append('a vane jams in the rotor, %.2f mm3 at %.0f degrees' % (v, d))
    room = lambda q: sum(rc(b) ** 2 - .0185 ** 2 for b in np.arange(q - 18, q + 18, .5)) * math.radians(.5) / 2 * T * 1e9
    for ports, sign, word in ((SUCK, 1, 'grow past the suction'), (PRESS, -1, 'shrink past the pressure')):
        for q in ports:
            if sign * (room(q - 12) - room(q + 12)) < 50:
                bad.append('the chambers do not %s port at %.0f degrees' % (word, q))
    size = [room(q) for q in range(0, 180, 6)]
    k = lambda q, r, z: (*polar(r, q), z)
    points = dict(suction_pipe=(.001, .046, .0139), suction_1=k(SUCK[0], .025, .0015), suction_2=k(SUCK[1], .025, .0015), seal=(0, .014, .0516), pressure_1=k(PRESS[0], .0198, .003), pressure_2=k(PRESS[1], .0198, .003), behind_plate=k(60, .026, -.0249), union=(.066, *FV), spring=(-.039, *FV), vane_feet=k(36, .0090, -.007))
    low = ('suction_pipe', 'suction_1', 'suction_2', 'seal')
    ax = np.linalg.inv(S)[:3, :3] @ FL[:3, 2]
    valve = ('ps_valve', 'ps_relief_seat', 'ps_relief_ball', 'ps_relief_guide', 'ps_relief_spring')
    for word, back, lift, apart in (('at rest', 0, 0, True), ('with the flow valve pushed back', .004, 0, False), ('with the relief ball lifted', 0, .0015, False)):
        at_ = {i: [m.translate((ax * ((lift if i in ('ps_relief_ball', 'ps_relief_guide') else 0) - (back if i in valve else 0))).tolist()) for m in v] for i, v in q_.items()}
        if back and max(shared(at_['ps_valve'][0], m) for m in q_['ps_front']) > .05:
            bad.append('the flow valve jams in its bore')
        o = spaces([m for v in at_.values() for m in v], (-.050, -.048, -.038), (.072, .050, .062), points, .00025)
        bad += ['%s: %s is in metal' % (word, i) for i, n in o.items() if not n]
        for group in (low, [i for i in o if i not in low]):
            if len({o[i] for i in group}) > 1:
                bad.append('%s these are not joined: %s' % (word, ', '.join('%s %d' % (i, o[i]) for i in group)))
        if (o['suction_1'] != o['pressure_1']) != apart:
            bad.append('%s suction and pressure are %s' % (word, 'joined' if apart else 'still apart'))
    say('  pump: %.1f cc a turn, vanes slide %.1f mm, suction and pressure meet only through the flow valve or the relief valve, the hose stop lies against the front bracket' % (20 * (max(size) - min(size)) / 1000, 1000 * (rc(97) - rc(7))))
    return bad

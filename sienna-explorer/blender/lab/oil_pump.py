"""Oil pump: a pair of lobed rotors turned by the crankshaft, in the casting that closes the front of the block.
Outlines are traced from Toyota's views of the pump from behind (RM917E 14-14) and from the front (RM1088E 14-23), good to about 1 mm. Crank frame, like core.py."""
from core import *

B = lambda p: [((x - 925) * .1892e-3, (801 - y) * .179e-3) for x, y in p]                    # points on RM917E 14-14, seen from behind, to x and z
F = lambda p: [((607 - x) * .3434e-3, (693 - y) * .3434e-3) for x, y in p]                   # points on RM1088E 14-23, seen from the front
RAIL, WEB, SEAT, SEAT14 = -.0700, .4150, .4160, .4060         # face for the oil pan, front of the thin wall, bolt seats; the 14 mm bolt sits deeper, for the tensioner lies over its head
LID = .3945                                                   # plane between pump body and its cover
SCREWS = [(x / 1000, z / 1000) for x, z in ((-25, 48.2), (-63.4, 9.8), (-78.1, -18.6), (-34.1, -32.8), (-77.6, -52.6), (-34.1, -63), (23.1, -50.5), (76.1, -25.8), (62.2, 14), (30.3, 46.7))]
RELIEF = (-.0562, .4055)                                      # x, y of the relief valve's upright bore: y is a compromise, see the note of the plug
OUT = B([(263, 1215), (263, 1140), (285, 1120), (320, 1110), (340, 1085), (338, 1030), (228, 850), (195, 838), (176, 812), (178, 780), (192, 760), (190, 740), (172, 712), (174, 690), (205, 625), (222, 592), (245, 600), (320, 604), (342, 588), (345, 562), (372, 546), (405, 552), (588, 452), (602, 420), (628, 402), (700, 402), (942, 337), (958, 320), (985, 311), (1012, 322), (1026, 343),
         (1255, 432), (1310, 425), (1345, 450), (1345, 520), (1366, 590), (1440, 635), (1490, 785), (1478, 825), (1482, 1005), (1505, 1060), (1530, 1120), (1583, 1165), (1583, 1215)])
COV = B([(740, 580), (752, 525), (768, 497), (795, 487), (828, 500), (850, 506), (950, 504), (1052, 508), (1085, 497), (1118, 520), (1128, 560), (1160, 640), (1290, 688), (1302, 745), (1345, 885), (1370, 925), (1368, 965), (1330, 990), (1285, 985), (1145, 1055), (1100, 1080), (1080, 1120), (1030, 1128), (945, 1163), (805, 1166), (775, 1186), (690, 1186), (575, 1176), (472, 1115), (472, 890), (485, 865), (548, 745), (560, 710), (590, 705), (650, 665)])
ARM = B([(1230, 430), (1443, 300), (1490, 240), (1490, 190), (1535, 122), (1565, 104), (1650, 108), (1683, 158), (1723, 160), (1770, 210), (1723, 262), (1680, 262), (1655, 290), (1628, 340), (1640, 392), (1665, 450), (1622, 500), (1590, 498), (1420, 488), (1390, 510), (1364, 560), (1330, 600), (1230, 560)])
SHELF = [(-.1253, .3990), (-.1253, .4440), (-.1100, .4460), (-.0906, .4600), (-.0760, .4645), (-.0532, .4615), (.0022, .4632), (.0659, .4590), (.0798, .4553), (.0881, .4485), (.1245, .4060), (.1245, .3990)]      # plan of the pan flange, x and y, from RM917E 14-15
E_, R1, RO, TH = .0026, .0316, .0385, .01344                  # rotor offset, tip radius of the drive rotor, outside radius of the driven one, thickness
FLOOR = LID + .0135                                           # bottom of the rotor pocket
at = lambda p, y: (p[0], y, p[1])
arc_ = lambda a0, a1, n: [(.0478 * math.cos(a), .0478 * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]


def fence(p, y1=.4300, w=.0015):
    """A thin upright wall along points p, up to y1, with its top edges broken."""
    q = [turn([(0, WEB - .003), (w, WEB - .003), (w, y1 - .0005), (w - .0005, y1), (0, y1)], (x, 0, z), (0, 1, 0), 16) for x, z in p]
    return U([M.batch_hull([a, b]) for a, b in zip(q, q[1:])])


# ---- casting ----
shell = join(splate(OUT, FACE - .0030, WEB, 'xz', .0030), splate(ARM, .4095, WEB + .0005, 'xz', .0020), k=.004)
shell = cut(shell, splate(OUT, .38, .4100, 'xz', .0040, -.0052), k=.0020)
f0, f1 = np.array(TENS_B)
more = [splate(COV, LID - .0025, .4175, 'xz', .0030), scyl((0, .40, 0), (0, .4275, 0), .0312, .0306, e=.0015)]
STAND = [(p, FACE, SEAT, r) for q, r in ((PUMP_10, .0095), (PUMP_12, .0112), (PUMP_14, .0150), ([f0], .0110), ([f1], .0112)) for p in q] + [(PIVOT, FACE, PIVOT_Y + .0010, .0137)] + [(p, .4100, .4225, .0068) for p in COVER1] + [((-.05577, -.04416), .4100, .4260, .0072)]      # round bosses: cast a hair thinner here, and added below as true cylinders
more += [scyl(at(p, a - .003 * (a == FACE)), at(p, c), r - .0003) for p, a, c, r in STAND]
more += [srod(at(a, .4075), at(c, .4075), .0042) for a, c in ((PUMP_12[0], PUMP_14[0]), (PUMP_14[0], f0), (PUMP_14[0], f1), ((.0790, .0470), (.1230, .0850)))]
more += [srod(at(a, .4060), at(c, .4060), .0034) for a, c in zip(B([(690, 480), (640, 500), (395, 712), (983, 400), (1005, 395), (1245, 625), (1330, 990)]), B([(742, 575), (575, 690), (550, 745), (968, 495), (1095, 495), (1385, 770), (1420, 1040)]))]
more += [srod((PORT[0] + .008, .4100, PORT[1] - .003), (-.0700, .4095, -.0060), .0112), scyl((PORT[0], FACE - .003, PORT[1]), (PORT[0], .4180, PORT[1]), .0165)]                                # delivery passage to the block
FEET = [(x, y, *((-.0485, .0092) if d > .007 else (-.0540, .0072))) for x, y, d in PAN_F] + [(x, y, -.0560, .0085) for x, y in STRAIN]      # the same on the flange for the pan
more += [splate([(x, y) for x, y in SHELF], RAIL - .0020, -.0620, 'xy', .0025)] + [scyl((x, y, RAIL - .002), (x, y, z), r - .0003) for x, y, z, r in FEET]
more += [splate([(.4080, -.0660), (y - .0040, -.0660), (.4100, z)], x - .0024, x + .0024, 'yz', .0012) for x, y, z in ((-.1020, .4470, -.0420), (.0575, .4570, -.0420), (.1030, .4300, -.0420))]
more += [splate([(.4080, -.0600), (y, -.0640), (y, z), (.4100, z + .004)], x - w, x + w, 'yz', .0020) for x, y, z, w in ((.0820, .4430, -.0500, .0070), (-.0814, .4547, -.0500, .0070), (.0022, .4536, -.0555, .0055))]
more += [scyl((*RELIEF, RAIL - .002), (*RELIEF, -.0130), .0150), scyl((.0572, .4110, RAIL - .002), (.0572, .4110, -.0120), .0148)]
BELT = [arc_(143, 187, 10), arc_(233, 274, 10), arc_(298, 375, 15), F([(727, 610), (714, 540), (722, 505), (762, 424)]), [(.0462, .0124), *F([(375, 556)])], F([(284, 497), (290, 425), (250, 345), (288, 294)]), [*arc_(274, 274, 1), *F([(596, 850), (545, 838)]), *arc_(298, 298, 1)]]      # walls that keep dirt off the belt; the one round the crankshaft has a small step outward at the bottom (RM915E 17-10)
more += [splate(B([(236, 838), (258, 800), (345, 768), (362, 800), (320, 848), (302, 885), (304, 915), (352, 990), (330, 1000)]), FACE - .0030, WEB, 'xz', .0015)]      # flat round the left pin
foot = [stube([(x, WEB, z) for x, z in p], .0026) for p in BELT]
form = join(shell, *more, k=.0045)
form = cut(join(form, *foot, k=.0025), sbox((-.0600, .4364, -.0238), (.0540, .0300, .0276), .0015), k=.001)               # room for the crank sensor
kidney = lambda a0, a1, y1: stube([(.0305 * math.cos(a), .4080, .0013 + .0305 * math.sin(a)) for a in np.radians(np.linspace(a0, a1, 9))], .0040)
suck = join(kidney(-62, 65, 0), splate([(x / 1000, z / 1000) for x, z in ((26, -20), (34, -6), (63, -12), (69, -22), (66, -31), (50, -34), (30, -37), (18, -30))], .38, .4120, 'xz', .003), scyl((.0572, .4110, -.0900), (.0572, .4110, -.0240), .0088), k=.003)
push = join(kidney(115, 242, 0), splate([(x / 1000, z / 1000) for x, z in ((-26, -18), (-32, -4), (-50, 0), (-57, 2), (-72, -8), (-70, -20), (-46, -23), (-28, -26))], .38, .4120, 'xz', .003), k=.003)
form = cut(form, suck, push, k=.0015)
raw = poured(form, .00145, 14000)

# ---- machining ----
fit_ = lambda r, y0, y1, c=(0, 0), n=64: cyl(at(c, y0), at(c, y1), r, n=n)
low = ext(off(outline(COV), .0004), .30, FACE + .0001)
raw += U([cyl(at(p, a), at(p, c), r, n=48) for p, a, c, r in STAND] + [cyl((x, y, RAIL), (x, y, z), r, n=40) for x, y, z, r in FEET]) + U([fence(p) for p in BELT]) + fence(F([(512, 512), (512, 442), (538, 442)]), .4230)
low += box((RELIEF[0], (LID + FACE) / 2 - .001, -.0660), (.0260, FACE - LID + .002, .0100))
body = raw - box((0, FACE - .04998, 0), (.5, .1, .5)) + (raw ^ low)
body = body.trim_by_plane([0, 1, 0], LID).trim_by_plane([0, 0, 1], RAIL)
VR, VTOP = .0080, -.0195                                      # relief valve bore
cuts = [fit_(RO + .0000825, .30, FLOOR, (0, E_), 128), fit_(.0236, FLOOR - .001, .4165, n=64), fit_(.0210, .41, .4200, n=48), turn([(0, .4185), (.0275, .4185), (.0275, .4252), (.0282, .4262), (.0282, .44), (0, .44)], (0, 0, 0), (0, 1, 0), 72)]
cuts += [fit_(.05, .4265, .50)]
top = [(p, r, SEAT) for q, r in ((PUMP_10, .0088), (PUMP_12, .0104), (TENS_B, .0106)) for p in q] + [(PUMP_14[0], .0120, SEAT14)]
under = ext(CS.batch_hull([CS.circle(r, 32).translate([float(x), float(z)]) for x, z, r in ((*f0, .0130), (*f1, .0125), (.1320, .0800, .0070), (.1420, .0980, .0090))]), SEAT - .0003, .44)      # room for the body of the tensioner
cuts += [under] + [cyl(at(p, y), at(p, .44), r, n=36) for p, r, y in top] + [cyl(at(PIVOT, PIVOT_Y), at(PIVOT, .44), .0145, n=40)] + [cyl(at(p, .4215), at(p, .44), .0076, n=32) for p in COVER1] + [cyl((-.05577, .42567, -.04416), (-.05577, .44, -.04416), .0080, n=32)]
cuts += [cyl(at(p, .38), at(p, .44), r, n=20) for q, r in ((PUMP_10, .0034), (PUMP_12, .0045), (PUMP_14, .0057), (TENS_B[1:], .0046)) for p in q] + [cyl(at(p, FACE - .001), at(p, FACE + .0004), r + .0010, r - .0002, 20) for q, r in ((PUMP_10, .0034), (PUMP_12, .0045), (PUMP_14, .0057)) for p in q]
# tapped holes: mouth, way out, thread, depth. The pivot bolt's goes right through, as Toyota draws it from behind
TAPS = [(at(TENS_B[0], SEAT), (0, 1, 0), .008, .0170), (at(PIVOT, PIVOT_Y), (0, 1, 0), .010, .0240), ((-.05577, .42567, -.04416), (0, 1, 0), .006, .0096)] + [(at(p, .4215), (0, 1, 0), .006, .0095) for p in COVER1]
TAPS += [(at(p, LID), (0, -1, 0), .005, .0110) for p in SCREWS] + [((x, y, RAIL), (0, 0, -1), d, .0170 if d > .007 else .0130) for x, y, d in PAN_F] + [((x, y, RAIL), (0, 0, -1), .006, .0095) for x, y in STRAIN]
cuts += [screwhole(p, w, d, l) for p, w, d, l in TAPS] + [screwhole((*RELIEF, RAIL), (0, 0, -1), .018, .0120)]
oilway = [cyl((*RELIEF, -.0600), (*RELIEF, VTOP), VR, n=40), cyl((*RELIEF, -.0230), (*RELIEF, -.0080), .0048, n=20)]
oilway += [cyl((-.0470, .4060, -.0286), (-.0420, .4060, -.0430), .0032, n=16), cyl((RELIEF[0], .4060, -.0430), (.0572, .4060, -.0430), .0030, n=16), cyl((RELIEF[0] + VR - .0010, .4055, -.0430), (RELIEF[0] + VR - .0010, .4055, -.0555), .0030, n=16)]      # the valve uncovers the upper window once it has moved 6 mm, and the oil runs back to the suction side; the groove below keeps the spring's room open all the way down
oilway += [cyl((PORT[0], FACE - .01, PORT[1]), (PORT[0], .4120, PORT[1]), .0065, n=24), cyl((PORT[0] + .001, .4100, PORT[1] - .0003), (-.0640, .4095, -.0075), .0062, n=20)]
cuts += [*oilway, cyl((*RELIEF, -.09), (*RELIEF, -.0590), VR, n=40), fit_(.00365, .39, .43, (.1330, .1176), 24)]
cuts += [cyl((x, FACE - .001, z), (x, FACE + .0070, z), .00205, n=12) for x, z in PUMP_PIN]
cuts += [cyl((-.1226, FACE - .001, .0474), (-.1226, .44, .0474), .0130, n=36)]             # room for the front screw plug of the block
cuts += [cyl(TENS_O + TENS_U * .0600, TENS_O + TENS_U * .0935, .0166, n=48)]             # gap in the wall round the belt for the end of the tensioner
cuts += [box((.1120, .4340, .1330), (.0240, .0100, .0140))]            # the upper end of that wall stays 0.3 mm under the rim of the upper timing cover
body = (body - U(cuts)).simplify(3e-5)
skin = [box((0, FACE - .0495, 0), (.5, .1, .5)) - ext(off(outline(COV), .0004), .3, .5), box((0, LID - .0496, 0), (.5, .1, .5)), box((0, .43, RAIL - .0496), (.5, .5, .1)), fit_(RO + .0005, .30, FLOOR + .0004, (0, E_), 96) - fit_(.0212, .3, .5), fit_(.0279, .4181, .5), fit_(.0400, .4261, .45)]
skin += [under.translate([0, -.0004, 0])] + [cyl(at(p, y - .0004), at(p, .44), r, n=36) for p, r, y in top] + [cyl(at(PIVOT, PIVOT_Y - .0004), at(PIVOT, .44), .0145, n=40)] + [cyl(at(p, .4211), at(p, .44), .0076, n=32) for p in COVER1] + [cyl((-.05577, .4253, -.04416), (-.05577, .44, -.04416), .0080, n=32), cyl((*RELIEF, -.09), (*RELIEF, VTOP + .001), VR + .0004, n=40)]
fin, rough = split(body.simplify(4e-5), U(skin))

asm('oil_pump', 'Oil pump', 'Two lobed rotors, one inside the other, turned by flats on the crankshaft. They draw oil from the pan and press it through the filter to every bearing. The casting also closes the front of the block and carries the belt tensioner.', unit=True)
L('oil_pump_body', 'Oil pump body', 'oil_pump', [(rough, 'alu_rough'), (fin, 'machined')], at=ENG, out=(0, 0, 0), book='oil_pump/body', src='der', fn='Holds the rotors, the relief valve and the front seal, closes the front of the block and carries the front of the oil pan.',
  note='Outline, arm, flange, bolt holes, strainer studs and relief valve place are traced from Toyota’s views from behind and from the front, good to about 1 mm. Clearance round the rotors is Toyota’s. Depths, ribs and the passages inside are by eye.')

# ---- rotors: +z points to the cover, away from the timing end ----
def lobes(n, R, rho, ec, shrink, m=3600):
    """Drive rotor with n lobes that touches all n + 1 round teeth of the driven rotor, made smaller all round by `shrink`."""
    N = n + 1
    q = np.linspace(0, 2 * np.pi, m, endpoint=False)
    s = np.arctan2(np.sin(-n * q), R / (ec * N) - np.cos(n * q))
    return off(outline(np.column_stack([R * np.cos(q) - rho * np.cos(q + s) - ec * np.cos(N * q), -R * np.sin(q) + rho * np.sin(q + s) + ec * np.sin(N * q)])), -shrink)


RT, RHO = .0350, .0060
TIP = .00015                                                  # clearance between the lobes of the two rotors
ROT = np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]])      # own x along x, own y up, +z toward the clutch end
turn_ = math.degrees(math.atan2(FLATS[2], FLATS[0]))
inner = lobes(10, RT, RHO, E_, TIP).simplify(1.2e-5).rotate(-90)      # a hollow points straight down, where the rotors mesh, so oil is drawn in on the rear side and pressed out on the front side
LUG = .02035
bore_ = CS.circle(.0231, 72) - CS.batch_boolean([CS.square([.0100, .0170], True).translate([s * (LUG + .005), 0]) for s in (1, -1)], m3.OpType.Add).rotate(turn_)
bev = lambda m, r, y, s: m - turn([(r - .0006, y), (r + .01, y - s * .0106), (r + .01, y + s * .01), (r - .0006, y + s * .01)], n=96)
dr = inner.extrude(TH) - CS.circle(.0231, 72).extrude(.03).translate([0, 0, -.01])
dr = bev(bev(dr, R1 - TIP, TH, 1), R1 - TIP, 0, -1)
lug = (CS.circle(.0240, 72) - bore_).extrude(.0112).translate([0, 0, .0010])
dr = dr + lug - turn([(0, TH - .0005), (.0011, TH - .0005), (.0013, TH + .001), (0, TH + .001)], (.0289, 0, 0), (0, 0, 1), 14)
teeth = CS.batch_boolean([CS.circle(RHO, 48).translate([RT * math.cos(a), RT * math.sin(a)]) for a in np.arange(11) * 2 * np.pi / 11 - np.pi / 2], m3.OpType.Add)
ring_ = CS.circle(RO, 128) - off(off(CS.circle(R1 + E_ + TIP + .0003, 110) - teeth, -.0010), .0010)
dn = ring_.simplify(1.0e-5).extrude(TH)
dn = bev(bev(dn, RO, TH, 1), RO, 0, -1) - turn([(0, TH - .0005), (.0010, TH - .0005), (.0012, TH + .001), (0, TH + .001)], (.0366, 0, 0), (0, 0, 1), 14)
P0 = xf((0, FLOOR - .00001, 0), ROT)
L('rotor_drive', 'Drive rotor', 'oil_pump', [(dr, 'machined')], at=ENG @ P0, out=.0750, src='der', fn='The crankshaft turns this one. Its ten lobes run inside the eleven hollows of the driven rotor.',
  note='Gap between the lobes of the two rotors 0.15 mm (book 0.11 to 0.24) and 0.06 mm at the side (book 0.03 to 0.09). Ten lobes are counted from Toyota’s drawing; diameters and thickness are by eye. The dot goes toward the cover.')
L('rotor_driven', 'Driven rotor', 'oil_pump', [(dn, 'machined')], at=ENG @ xf((0, FLOOR - .00001, E_ - .00006), ROT), out=.0750, src='der', fn='Carried round by the drive rotor, 2.6 mm off its center. The pockets between them grow on one side and shrink on the other, and that moves the oil.',
  note='It lies on the lower side of its pocket, which leaves 0.14 mm above it (book 0.125 to 0.162). Diameters and thickness are by eye. The dot goes toward the cover.')

# ---- cover and screws ----
CT = .0026
co = ext(off(outline(COV), -.0008), LID - CT, LID) - fit_(.0233, .3, .5, n=64) - U([turn([(0, -.01), (.0029, -.01), (.0029, CT - .00260), (.00504, CT - .00046), (.00504, .01), (0, .01)], at(p, LID), (0, -1, 0), 28) for p in SCREWS])
co -= turn([(.0200, LID - CT - .001), (.0243, LID - CT - .001), (.0233, LID - CT + .0006), (.0200, LID - CT + .0006)], (0, 0, 0), (0, 1, 0), 64)
L('oil_pump_cover', 'Oil pump cover', 'oil_pump', [(co, 'steel')], at=ENG @ xf((0, -.00004, 0)), out=(0, -.1000, 0), book='oil_pump/cover', src='der', fn='Flat plate that closes the rotor pocket and the oil passages.', note='Outline, hole and the ten screw places are Toyota’s. Thickness by eye.')
sk = CS.batch_boolean([CS.square([.0038, .0011], True), CS.square([.0011, .0038], True)], m3.OpType.Add)
scr = U(turn([(0, -.0040), (.0019, -.0040), (.0019, -.0034), (.0025, -.0028), (.0050, -.0004), (.0050, 0), (0, 0)], n=28), thread(.005, .0008, -.0135, -.0034, 12)) - sk.extrude(.01).translate([0, 0, -.0022])
L('oil_pump_screw', 'Oil pump cover screw', 'oil_pump', [(scr, 'steel')], at=[sit(at(p, LID - CT), z=(0, -1, 0)) for p in SCREWS], out=.1300, thread=(.005, .0008, .0100), book='oil_pump/cover_screw', fits='oil_pump_body', src='est', fn='Ten countersunk screws hold the cover.', note='Count and torque are Toyota’s. Size by eye.')

# ---- relief valve: own +z points down, the way it comes out ----
DN = lambda z: xf((*RELIEF, z), z=(0, 0, -1), x=(1, 0, 0))
VR_, VL = VR - .00002, .0250
va = turn([(0, 0), (.0052, 0), (.0062, .0010), (VR_ - .0008, .0010), (VR_, .0018), (VR_, VL - .0085), (VR_ - .0010, VL - .0078), (VR_ - .0010, VL - .0056), (VR_, VL - .0049), (VR_, VL - .0006), (VR_ - .0006, VL), (.0064, VL), (.0060, VL - .0008), (.0060, .0042), (.0054, .0036), (0, .0036)], n=48)
va -= cyl((-.02, 0, VL - .0067), (.02, 0, VL - .0067), .0013, n=12)
L('relief_valve', 'Relief valve', 'oil_pump', [(va, 'machined')], at=ENG @ DN(VTOP - .0003), out=.0700, src='est', fn='When the pressure gets too high, oil pushes this piston back against its spring and runs off to the suction side.', note='Hollow piston with a groove near its open end, as Toyota draws it. Size by eye. Oiled, it must slide into its bore by its own weight.')
T_ = 9
zs = np.linspace(0, 1, 28 * T_ + 1)
S0, S1 = .0040, .0480
h_ = lambda t: S0 + .0008 + (S1 - S0 - .0016) * np.interp(t, [0, 1 / T_, 1 - 1 / T_, 1], [0, .0017 / (S1 - S0), 1 - .0017 / (S1 - S0), 1])
sp_ = pipe(np.column_stack([.0049 * np.cos(2 * np.pi * T_ * zs), .0049 * np.sin(2 * np.pi * T_ * zs), h_(zs)]), .0008, 10, smooth=False).trim_by_plane([0, 0, 1], S0).trim_by_plane([0, 0, -1], -S1)
L('relief_spring', 'Relief valve spring', 'oil_pump', [(sp_, 'steel')], at=ENG @ DN(VTOP - .0003), out=.1100, src='est', fn='Sets the highest oil pressure.', note='Size and number of turns by eye.')
ZP = RAIL - .0004 - (VTOP - .0003 - S1)                        # where the spring ends inside the hollow plug
pg = thread(.018, .0015, -.0110, -.0003, 22) + turn([(0, -.0004), (.0150, -.0004), (.0155, .0002), (.0155, .0016), (.0146, .0022), (0, .0022)], n=48) + (cyl((0, 0, .0020), (0, 0, .0070), .0220 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0132, 0), (.0132, .0056), (.0112, .0070), (0, .0070)], n=40))
pg -= turn([(0, .0045), (.0060, .0045), (.0066, .008), (0, .008)], n=28) + turn([(0, -.02), (.0061, -.02), (.0061, ZP), (0, ZP)], n=32)
L('relief_plug', 'Relief valve plug', 'oil_pump', [(pg, 'steel')], at=ENG @ xf((*RELIEF, RAIL - .0004), z=(0, 0, -1), x=(1, 0, 0)), out=.1450, thread=(.018, .0015, .0110), fits='oil_pump_body', src='est', fn='Closes the bore and holds the spring.', note='Place across the engine, 31 mm width and 7 mm height are scaled from Toyota’s view from behind. Toyota’s small view from below puts it about 10 mm nearer the timing belt; it stands further back here to leave metal behind the bolt of the crank sensor, whose place is by eye. Thread by eye.')

# ---- front seal, strainer studs, O-ring, bolts ----
rs = turn([(.0267, 0), (.0274, .0004), (.0276, .0010), (.0276, .0070), (.0270, .0076), (.0244, .0076), (.0244, .0062), (.0258, .0056), (.0258, .0016), (.0225, .0012), (.0221, .0002), (.0230, 0)], n=72)
lip = turn([(.0258, .0016), (.0228, .0014), (.0214, .0032), (.0201, .0044), (.0203, .0050), (.0216, .0052), (.0218, .0064), (.0236, .0064), (.0234, .0034), (.0258, .0032)], n=72) + turn([(.0222, .0003), (.0206, .0004), (.0203, .0008), (.0222, .0014)], n=72)
spr_ = turn([(.0229 + .0008 * math.cos(a), .0056 + .0008 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 11)[:-1]], n=72)
L('front_seal', 'Front crankshaft oil seal', 'oil_pump', [((rs - spr_).trim_by_plane([0, 0, -1], -.02), 'dark_steel'), (lip - rs - spr_, 'rubber'), (spr_ - rs, 'steel')], at=sit((0, .4263, 0), z=(0, -1, 0)), out=(0, .0600, 0), fits='oil_pump_body crankshaft', src='est',
  fn='Its lip rides on the crankshaft nose and keeps the oil in.', note='Sits flush with the edge of the pump body, lip toward the engine, as Toyota says. No size is given; drawn to the shaft as scaled.')
L('strainer_stud', 'Strainer stud', 'oil_pump', [(U(thread(.006, .001, -.0090, -.0002, 12), turn([(0, -.0004), (.0026, -.0004), (.0026, .0040), (0, .0040)], n=14), thread(.006, .001, .0030, .0147, 12)), 'steel')], at=[ENG @ xf((x, y, RAIL), z=(0, 0, -1)) for x, y in STRAIN], out=.0500, thread=(.006, .001, .0090), book='oil/strainer_nut', fits='oil_pump_body', src='der',
  fn='Two of them hold the oil strainer.', note='Place and 14.7 mm height are scaled from Toyota’s drawing. Thread by eye.')
sq = turn([(.0112 + .00135 * math.cos(a), .00084 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], n=48)      # as squeezed between pump and block
L('oil_pump_oring', 'Oil pump O-ring', 'oil_pump', [(sq, 'rubber')], at=sit((PORT[0], FACE - .00085, PORT[1]), z=(0, 1, 0)), out=(0, -.0600, 0), book='oil_pump/oring', fits='oil_pump_body block', src='est', fn='Seals the oil passage between pump and block. Always new.', note='Place is Toyota’s; size by eye.')
L('oil_pump_bolt_10', 'Oil pump bolt, 10 mm head', 'oil_pump', [(screwbolt(.006, .0300, .001, .0180, n=12), 'dark_steel')], at=[sit(at(p, SEAT), z=(0, 1, 0)) for p in PUMP_10], out=.0900, thread=(.006, .001, .0130), book='oil_pump/bolt_10', src='est', fn='Six small bolts round the edge.', note='Head size, count, places and torque are Toyota’s. Length by eye.')
L('oil_pump_bolt_12', 'Oil pump bolt, 12 mm head', 'oil_pump', [(screwbolt(.008, .0340, .00125, .0200, n=14), 'dark_steel')], at=[sit(at(p, SEAT), z=(0, 1, 0)) for p in PUMP_12], out=.0900, thread=(.008, .00125, .0170), book='oil_pump/bolt_12', src='est', fn='Two middle-sized bolts on the rear side.', note='Head size, count, places and torque are Toyota’s. Length by eye.')
L('oil_pump_bolt_14', 'Oil pump bolt, 14 mm head', 'oil_pump', [(screwbolt(.010, .0270, .00125, .0220, n=14), 'dark_steel')], at=sit(at(PUMP_14[0], SEAT14), z=(0, 1, 0)), out=.0900, thread=(.010, .00125, .0200), book='oil_pump/bolt_14', fits='block', src='est', fn='Clamps the arm that carries the belt tensioner.',
  note='Head size, place and torque are Toyota’s. Length by eye. Its seat is drawn 10 mm deeper than the others by eye, because the belt tensioner lies over its head. Toyota’s block drawing shows a stud in this hole; its three oil pump pages show a bolt.')

step('oil_pump', ['oil_pump_bolt_10', 'oil_pump_bolt_12', 'oil_pump_bolt_14'], 'Undo the nine bolts and note where each size goes. Pry the pump loose at a spot that does not seal and slide it off the crankshaft.', back='Lay a 2 to 3 mm bead of sealant, slide the pump on so its rotor finds the flats on the crankshaft, and tighten evenly in several passes: 10 mm heads 8, 12 mm heads 20, the 14 mm head 43 N·m.', tool='10, 12 and 14 mm sockets', torque=(8, '20 for the 12 mm heads, 43 for the 14 mm one'), care='Fit it within three minutes. No oil on it for two hours.', src='RM917E 14-10, 14-14; RM1088E 14-23')
step('oil_pump', 'oil_pump_oring', 'Pick the O-ring out.', back='Oil a new O-ring and set it in its place.', tool='Pick', src='RM917E 14-10, 14-14')
step('oil_pump', 'front_seal', 'Pry out the front seal.', back='Tap in a new seal until it is flush with the edge of the body and grease its lip.', tool='Screwdriver; seal driver', care='Keep it square and do not scratch the bore.', src='RM917E 14-10, 14-13')
step('oil_pump', 'relief_plug', 'Unscrew the plug of the relief valve.', back='Tighten the plug.', tool='Socket', torque=(24, ''), src='RM917E 17-1, 17-2')
step('oil_pump', ['relief_spring', 'relief_valve'], 'Shake out the spring and the valve.', back='Oil the valve and drop it in, then the spring.', care='If the valve does not fall in by its own weight, it is worn or bent.', src='RM917E 17-1, 17-2')
step('oil_pump', 'oil_pump_screw', 'Undo the ten screws of the cover.', back='Tighten the ten screws.', tool='Screwdriver bit', torque=(10, ''), src='RM917E 17-1, 17-2')
step('oil_pump', 'oil_pump_cover', 'Lift off the cover.', back='Fit the cover.', src='RM917E 17-1, 17-2')
step('oil_pump', ['rotor_drive', 'rotor_driven'], 'Lift out both rotors together.', back='Oil the rotors and set them in with both dots toward the cover.', care='They are a matched pair. Keep them together and the same way up.', src='RM917E 17-1, 17-2')
step('oil_pump', 'strainer_stud', 'Turn out the two strainer studs, only if they are damaged.', back='Turn in the two studs.')
step('oil_pump', 'oil_pump_body', 'The bare pump body.', back='Start with a clean body.')


mesh_up(__name__)


def moves():
    """Rotors a full turn, no chamber open to both sides, and the relief valve: shut at rest, open once it is pushed down. Returns what is wrong."""
    bad = []
    floor = [CS([p]) for p in (CS.circle(RO - .002, 96).translate([0, -E_]) - body.transform(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], float)).slice(FLOOR + .0008)).to_polygons()]
    ports = [k.scale([1, -1]) for k in floor if 2e-4 < k.area() < 1e-3]
    if len(ports) != 2:
        bad.append(f'{len(ports)} openings in the floor of the chamber instead of two')
    for a in range(360):
        i, o = inner.rotate(a), ring_.rotate(a * 10 / 11).translate([0, E_])
        if (w := (i ^ o).area() * 1e6) > .02:
            bad.append(f'the rotors run into each other at {a} degrees: {w:.2f} mm2')
        if a < 36:
            free = off(off(CS.circle(RO - .001, 96).translate([0, E_]) - o - i, -.0002), .0002)
            if any(sum((CS([q]) ^ k).area() > 3e-7 for k in ports) > 1 for q in free.to_polygons()):
                bad.append(f'a chamber joins inlet and outlet at {a} degrees')
    at_ = lambda i: put(U([m for m, _ in kit.geo_of(i)]), np.linalg.inv(ENG) @ kit.PIECE[i]['at'][0])
    still = [body, cyl((0, FLOOR, E_), (0, LID, E_), RO + .0003, n=96), at_('oil_pump_cover'), at_('relief_plug'), box((0, .3990, 0), (.4, .0004, .4)), box((0, .4240, 0), (.4, .0010, .4)), box((-.1350, .41, 0), (.0010, .1, .4)), box((.0800, .41, 0), (.0010, .1, .4)), box((0, .41, -.0698), (.4, .1, .0010))]
    way = at_('relief_valve').bounding_box()[2] - at_('relief_plug').bounding_box()[5]      # as far as the plug lets the valve go
    for down, wish in [(0, 'shut'), (.0040, 'shut')] + [(d, 'open') for d in np.linspace(.0080, way, 5)]:
        q = Space(still, (-.1356, .3986, -.0704), (.0806, .4246, .0300), .0006, snug=[at_('relief_valve').translate([0, 0, -down])])
        s, p, r = q.at((.0572, .4110, -.0500)), q.at((PORT[0], .4020, PORT[1])), q.at((*RELIEF, -.0610))
        if not s or not p or (s == p) != (wish == 'open'):
            bad.append(f'relief valve {down * 1000:.1f} mm down: the way back to the inlet should be {wish}')
        if r != s:
            bad.append(f'relief valve {down * 1000:.1f} mm down: the oil behind it cannot leave')
    # metal round every thread, and no hole near a passage; then the screws of the neighbors
    bad += bare(body, [(p, w, d, .0015, l - .0020) for p, w, d, l in TAPS])
    oil = passages()[0][1]
    for p, w, d, l in TAPS:
        if (v := (cyl(V(*p) - V(*w) * .001, V(*p) - V(*w) * (l + .0015), d / 2 + .0010, n=20) ^ put(oil, np.linalg.inv(ENG))).volume() * 1e9) > .5:
            bad.append(f'M{d * 1000:g} hole at {(V(*p) * 1000).round(1).tolist()}: hardly any wall to an oil passage, {v:.1f} mm3')
    import crank
    return bad + reach(passages(), OWN)


OWN = ('relief_plug',)                                        # screws that belong in a passage


def passages():
    """The oil passages inside the pump, in the van's frame. `labtool.py fit` checks that no screw of the whole engine ends in one."""
    return [('an oil passage of the pump', put(U([cast(q, h=.0020) for q in (suck, push)] + oilway).trim_by_plane([0, 1, 0], LID).trim_by_plane([0, 0, 1], RAIL), ENG))]

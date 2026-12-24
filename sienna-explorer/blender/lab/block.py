"""Cylinder block with its bearing caps, plugs, studs and pins. Outlines are traced from Toyota's line views of this block (RM917E 14-13, 14-61, 14-62; NCF209E EG-51), good to about 1 mm.
Crank frame: x toward the rear bank, y toward the timing end, z up. Point lists are in millimeters."""
from core import *

mm = lambda p: [(a / 1000, b / 1000) for a, b in p]
yz = lambda p, x0, x1, r=.003: splate(mm(p), x0, x1, 'yz', r)
P2 = lambda b, st: [(b * (s * .5 + t * .8660254), s * .8660254 - t * .5) for s, t in mm(st)]      # points across a bank, (along the bore, out from it), to x and z
bank = lambda b, st, y0, y1, r=.003: splate(P2(b, st), y0, y1, 'xz', r)
RAIL = -.0700                                                 # face for the oil pan, scaled from RM917E 14-62
BULK = [(.3678, .3892), (.2531, .2735), (.1486, .1689), (.0298, .0525)]      # the four walls that carry the main bearings, front to rear
BAY = [(.0525, .1486), (.1689, .2531), (.2735, .3678)]
MAIN = [.3790, .2634, .15875, .04085]
THRUST = (.252912, .273888)                                   # faces the thrust washers rest on
SIDEZ = [-.0276, -.0400, -.0400, -.0276]                      # height of the side bolts at each cap
CAPX = (.0436, .0645)
DR = {1: (.3745, .2694, .1882), -1: (.2592, .1534)}           # oil drains beside the bores
SEAL = bk(-1, .1693, .0812, .2910)                            # water seal plate, on a face that slopes 30 degrees
FILT = V(-.1480, .2230, .0500)
COCK = [(V(-.1370, .1050, .0545), V(-.80, .50, -.30)), (V(.1580, .3318, .1230), V(1, 0, 0))]
PLUG = [(V(-.1226, FACE, .0474), V(0, 1, 0)), (V(-.1374, .3756, .0417), V(-.8797, 0, -.4755)), (V(-.0005, .0240, .1160), V(0, -1, 0))]
KNOCK = [bk(1, .2040, -.0690, .1880), bk(-1, .2040, -.0690, .2340)]
TRAY = [(24.2, 343.1), (24.2, 253.6), (24.2, 166.0), (24.2, 77.0), (-24.4, 334.8), (-24.4, 275.5), (-24.4, 216.2), (-24.4, 134.5), (-24.4, 60.0), (37.7, 30.6)]
RIM = .1907
FR_A = [(311, 77.7), (212, 35), (184, -47), (328, -47)]       # bracket bosses, right side (y, z), and left side
FR_B = [(276, 6), (181, 6), (181, -50), (298, -50)]

# ---- passages inside: the oil route follows NCF209E EG-58, its bores are by eye. The water space round the cylinders and the main oil hole are scaled from the cross section of the 3.3 liter engine, DR012N EG-2, whose bore measures 87.5 mm on the scale of its valves ----
GAL = V(-.0005, 0, .1160)                                     # main oil hole, over the crank from plug 3 to the front
SWITCH = (-.0945, FACE, .0715)                                 # post in the front pocket that takes the oil pressure switch
RETURN = (PLUG[0][0], V(-.1185, FILT[1], .0525))              # from the middle of the filter forward to plug 1
OIL = [(V(PORT[0], FACE, PORT[1]), V(PORT[0], FILT[1], PORT[1]), .0065), (FILT + V(.0040, 0, -.0215), V(PORT[0], FILT[1], PORT[1]), .0050), (FILT + V(.0150, 0, 0), RETURN[1], .0060), (*RETURN, .0050),
       (PLUG[1][0], GAL + V(0, PLUG[1][0][1], 0), .0050), (GAL + V(0, REAR, 0), GAL + V(0, .3795, 0), .0065), *[(V(0, y, .030), GAL + V(0, y, 0), .0030) for y in MAIN], *[(bk(b, DECK, *f), bk(b, .1000, *f), .0032) for b, f in FEED.items()],
       (V(*SWITCH) - V(0, .0120, 0), V(*SWITCH) - V(0, .0290, 0), .0035), (V(*SWITCH) - V(0, .0278, 0), V(-.1190, .3680, .0500), .0025)]      # the last two lead to the oil pressure switch
DRAIN = []                                                    # oil on its way back from the heads: (points, radius). The one at the belt end of the right bank opens into the crankcase above the pan: the hole under it in the underside lies outside Toyota's line of sealant (RM917E 14-15), so it cannot carry oil and is blind
for b, y, q in ((1, DR[1][0], [(.1120, .3650, .0450), (.1120, .3650, .0060), (.0950, .3540, -.0150)]), *[(-1, y, [(-.1000, y + .0100, .0520), (-.1000, y + .0258, .0060), (-.1034, y + .0283, -.0250), (-.1034, y + .0283, -.0600)]) for y in DR[-1]]):
    DRAIN.append(([bk(b, DECK - .0580, .0646, y), bk(b, .1500 if b > 0 else .1350, .0646, y - .0123 * (b > 0))] + [V(*u) for u in q], .0060))
DRAIN += [([bk(1, DECK - .0580, .0646, y), bk(1, .1150, .0630, y), bk(1, .0740, .0460, y + d)], .0070) for y, d in ((.2694, .0110), (.1882, .0030))]
# the long slot in each deck is a way for oil and air, not for coolant: NCF209E EG-49 draws it with a sealing bead of its own, and RM917E 14-41 shows it open to the oil bath of the head
DRAIN += [([bk(1, .2050, .0320, .0560), bk(1, .0820, .0320, .0560)], .0065), ([bk(-1, .2100, .0340, .3690), bk(-1, .1250, .0340, .3600), bk(-1, .0820, .0340, .3600)], .0060)]
JR_IN, JR_OUT, J0, J1 = .0517, .0617, .0985, DECK - .0161     # water space round the cylinders: radii, bottom and top along the bore
LONG = {1: .0485, -1: .3731}                                  # the long slot beside the last bore
OUTLET = {1: V(.0604, 0, .1464), -1: V(-.0702, 0, .1554)}     # from the pump chamber into each bank
BANK = lambda b: [y for n, y in Y.items() if bank_of(n) == b]
at_bank = lambda b: np.column_stack([O(b), [0, 1, 0], A(b)])

# ---- holes: x, z or x, y and thread size or radius ----
FRONT_T = [(x, z, .006) for x, z in PUMP_10 + [(-.0364, .1108), (-.0602, .1805), (.0130, .2170), (-.0160, .2150), (.0649, .1787), (.0845, .1542), (.0667, .1171)]] + [(x, z, .008) for x, z in PUMP_12 + TENS_B[1:] + IDLE_B + [(.0316, .1366), (-.0955, .1447)]] + [(x, z, .010) for x, z in PUMP_14 + [(.0993, .0371), (-.1226, .1477), (-.1487, .1329), (-.1233, .0877), (.1291, .0399), (.1280, .0055), (.1270, -.0514), (-.1226, .1038)]]
FRONT_D = [(-.0737, .1270, .0045), (-.0630, .1096, .0045), (.0865, .0494, .0046)]
BELL_T = [(-.0277, .1765), (.0827, .1557), (.1365, .1077), (.1447, .0890), (.1580, -.0590), (-.1617, -.0510), (-.1715, -.0095), (-.1602, .0772)]
BELL_P = [(-.1685, .0173), (.0488, .1608)]
PAN_T = [(.1338, .0462), (.1212, .1002), (.1078, .1487), (.1207, .2302), (.1207, .3082), (.1101, .3876), (-.1333, .0483), (-.1207, .1020), (-.1078, .1487), (-.1078, .2499), (-.1207, .3222), (-.1124, .3900)]
PAN_P = [(.1431, .0330), (-.1073, .3736)]
PIN_F = PUMP_PIN + [(.0240, .2006), (-.0642, .1224)]
SIDE_T = [((.1345, y / 1000, z / 1000), .010) for y, z in FR_A] + [((-.1340, y / 1000, z / 1000), .010) for y, z in FR_B] + [((.1500, .0510, .1230), .010), ((.1310, .1000, .0020), .008), ((.1310, .1560, .0020), .008), ((.1500, .1090, .1288), .006), ((.1500, .1660, .1200), .006), ((.1500, .1090, .0444), .006), ((.1500, .0744, .0859), .006),
          ((-.1560, .3640, .1220), .010), ((-.1360, .3465, .0710), .008), ((-.1320, .3700, -.0020), .008), ((-.1310, .1420, -.0030), .008), ((-.1560, .0865, .1190), .010), ((-.1320, .2840, .0380), .006), ((-.1500, .3890, .0690), .008)]
SEAL_S = [SEAL + A(-1) * s for s in (-.0294, .0294)]
DEEP = {.006: .0140, .008: .0180, .010: .0220, .012: .0220}
TAPPED = [((x, FACE, z), (0, 1, 0), d, DEEP[d]) for x, z, d in FRONT_T] + [((x, REAR, z), (0, -1, 0), .012, .0220) for x, z in BELL_T] + [((x, BACK, z), (0, -1, 0), .006, .0140) for x, z in RET6]
TAPPED += [((x, y, RAIL), (0, 0, -1), .008, .0180) for x, y in PAN_T] + [(p, (np.sign(p[0]), 0, 0), d, .0150 if p[1:] == (.298, -.05) else {.010: .0205}.get(d, DEEP[d])) for p, d in SIDE_T] + [((x / 1000, y / 1000, RIM), (0, 0, 1), .006, .0140) for x, y in TRAY]
TAPPED += [(bk(b, DECK, *HEXB[b]), A(b), .008, .0180) for b in (1, -1)] + [(bk(b, DECK - .0250, t, y), A(b), .011, .0520) for b in (1, -1) for t, y in HB[b]] + [(p, O(-1), .008, .0180) for p in SEAL_S] + [(p, -O(b), .012, .0160) for p, b in zip(KNOCK, (1, -1))]
SET_X = {**{tuple(p): (0, -1, 0) for p in KNOCK}, **{tuple(p): np.cross(np.cross(unit(d), [0, 0, -1]), unit(d)) for p, d in COCK}}      # pieces that must point a certain way when they are tight
PLUGGED = [(p, d, .018, .0112 if k < 2 else .0160) for k, (p, d) in enumerate(PLUG)] + [(p, d, .013, .0130) for p, d in COCK] + [(FILT, (-1, 0, 0), .020, .0200)]      # threads at the mouth of a passage

# ---- the casting ----
# Edge of the front face. The thick outline of Toyota's front view is wider here on both banks, but that is the whole block seen from the front: the oil drains, their bumps on the deck edge and the lugs under it stand further back (side views RM917E 14-61 and 14-62, view from above and oblique view NCF209E EG-51)
front = [(-49, 227.6), (49, 227.6), (157.5, 164.8), (134.5, 122.4), (144.4, 122.4), (144.4, 110.2), (133.5, 110.2), (138, 98), (138, 86), (135, 82), (135.5, 70), (141.5, 60), (141.5, -56), (146.5, -61), (146.5, -74), (-129, -74), (-143.2, -67), (-143.2, 77), (-133.5, 77), (-133.5, 98), (-147.5, 121.5), (-158.5, 139), (-169.3, 159)]
bell = [(169, -74), (169, -54), (161, -46), (159, -38), (160, 6), (156, 36), (150, 56), (150, 79), (155, 90), (149, 102), (148, 110), (139, 120), (127, 119), (95, 146), (94, 160), (86, 168), (55, 168), (38, 170), (13, 174), (6, 183), (-14, 183), (-29, 191), (-42, 180), (-64, 174), (-88, 161), (-108, 166), (-130, 166),
        (-153, 154), (-167, 136), (-167, 88), (-171, 78), (-168, 68), (-183, -9), (-173, -24), (-173, -48), (-163, -74)]
body = [splate(mm([(123, -74), (121, -20), (119, 30), (112, 62), (92, 90), (45, 172), (-45, 172), (-92, 90), (-112, 62), (-119, 30), (-121, -20), (-123, -74)]), .0240, .3990, 'xz', .004)]
body += [bank(1, [(60, -50), (130, -60), (215, -69), (215, t), (120, t - 1), (60, 52)], .0600, y) for t, y in ((62, .3860), (54, .3990))] + [bank(-1, [(60, -50), (130, -60), (215, -69), (215, 62), (120, 60), (60, 54)], .0250, .3990)]
lip = [(213.4, -71.6), (225.5, -71.6), (225.5, 74.2), (213.4, 74.2)]
body += [bank(1, lip, .0565, .4030, .0015), bank(-1, lip, .0170, .4030, .0015), bank(1, [(213.4, -8.7), (225.5, -8.7), (225.5, 74.2), (213.4, 74.2)], .0170, .0600, .0015), bank(1, [(110, -6), (215, -6), (215, 60), (110, 58)], .0250, .0800)]
body += [splate(mm(front), .3790, .4030, 'xz', .0025), splate(mm(bell), .0160, .0380, 'xz', .002), splate(mm(bell), .0340, .0540, 'xz', .006, -.0100)]
for b, w in ((1, .0820), (-1, .0840)):
    body += [scyl(bk(b, .2134, .0646, y), bk(b, .2255, .0646, y), .0201) for y in DR[b]] + [scyl(bk(b, .0850, w - r, y), bk(b, .2150, w - r, y), r) for y, r in ({.3745: (.3762, .0113), .1882: (.1858, .0133)}.get(y, (y, .0150)) for y in DR[b])] + [scyl(bk(b, .1560, .0646, y), bk(b, .2150, .0646, y), .0125) for y in DR[b]]      # the drains' walls reach as far out as the outline of the front view allows; behind it, 4 mm all round
rail = {1: [(16, 100), (16, 169), (54, 169), (54, 142), (86, 145), (101, 132), (146, 125), (219, 124.5), (225, 130), (235, 130), (241, 124.5), (299, 124.5), (304, 130), (313, 130), (319, 124.5), (339, 125), (358, 142), (374, 142), (384, 143), (403, 143), (403, 100)],
        -1: [(16, -100), (16, -168), (57, -167), (63, -146), (121, -126.5), (314, -126.5), (318, -131), (326, -131), (331, -126.5), (366, -126.5), (380, -134), (403, -141), (403, -100)]}
body += [splate([(x, y) for y, x in mm(q)], -.0740, -.0580, 'xy', .002) for q in rail.values()]
body += [scyl((.1300, y, -.0740), (.1240, y, .0500), .0125) for y in (.0807, .3661)]
body += [sbox((s * .1215, y, z - .012), (.0110, .0230, .0560), .003) for s in (-1, 1) for y, z in ((MAIN[1], -.030), (MAIN[2], -.030))]      # thick wall where the side bolts pass
SB = [V(s * .1290, y, z) for y, z in zip(MAIN, SIDEZ) for s in (1, -1)]
body += [scyl(p * V(.85, 1, 1), p, .0105) for p in SB]
for F, x in ((FR_A, .1345), (FR_B, -.1340)):                   # flat frames for the engine mount and other brackets
    q = [(y / 1000, z / 1000) for y, z in F] + ([(.3210, .0028), (.2010, .0028)] if x > 0 else [])
    body += [scyl((x * .82, y, z), (x, y, z), .0116) for y, z in q[:4]] + ([scyl((x * .85, y, z), (x, y, z), .0070) for y, z in q[4:]])
    for i, j in (((0, 1), (1, 5), (5, 2), (2, 3), (3, 4), (4, 0)) if x > 0 else ((0, 1), (1, 2), (2, 3), (3, 0))):
        a, c = V(*q[i]), V(*q[j])
        n = V(-(c - a)[1], (c - a)[0]) / np.linalg.norm(c - a) * .0042
        body.append(splate([a + n, c + n, c - n, a - n], *sorted((x * .86, x * .985)), 'yz', .0015))
body += [yz([(70, 7), (398, 7), (398, -2), (70, -2)], .110, .1290), yz([(66, 8), (328, 8), (328, -1), (66, -1)], -.1285, -.110), yz([(330, 62), (398, 62), (398, 36), (240, 36), (240, 62)], -.1290, -.100, .010)]      # stiffening beams, and the oil gallery up to the filter
body += [scyl((.105, y, .1230), (x, y, .1230), r, r - .0010) for y, x, r in ((.0510, .1500, .0110), (.3318, .1580, .0130))] + [scyl((.100, y, .0020), (.1310, y, .0020), .0082) for y in (.1000, .1560)]
body += [scyl((-.090, y, z), (x, y, z), r) for y, z, x, r in ((.3640, .1220, -.1560, .0105), (.3465, .0710, -.1360, .0100), (.3700, -.0020, -.1320, .0100), (.1420, -.0030, -.1310, .0105), (.0865, .1190, -.1560, .0105), (.2840, .0380, -.1320, .0072), (.3890, .0690, -.1500, .0095))]
body += [sbox(bk(1, DECK - .0140, .0110, HEXB[1][1]), (.0240, .0150, .0340), .0050, np.column_stack([O(1), [0, 1, 0], A(1)]))]                  # lug for the recessed bolt of the right head
body += [scyl(FILT + V(.0500, 0, 0), FILT, .0360, .0395), scyl(SEAL + O(-1) * -.0300, SEAL, .0250, .0266), *[scyl(SEAL + O(-1) * -.0200 + A(-1) * s, SEAL + A(-1) * s, .0080) for s in (-.0294, .0294)]]
body += [scyl(p - d / np.linalg.norm(d) * .045, p, .0140, .0122) for p, d in COCK[:1]] + [scyl(PLUG[1][0] - PLUG[1][1] * .030, PLUG[1][0], .0150, .0135)]
body += [yz([(76, 40), (172, 40), (172, 134), (76, 134)], .090, .1500, .008), *[scyl((.110, y, z), (.1500, y, z), .0095) for y, z in ((.1090, .1288), (.1660, .1200), (.1090, .0444), (.0744, .0859))]]      # housing of the square opening, most likely for the exhaust gas cooler No. 1 (RM915E 14-155, a Camry page; place inferred)
body += [yz([(76, 124), (172, 124), (172, 170), (76, 170)], .100, .1420, .006)]
for x, z, y in ((-122.6, 147.7, 366), (-122.6, 92, 366), (-148.7, 132.9, 372), (128, 92.5, 370), (-122.6, 20.4, 368), (-122.6, 47.4, 368), (129, 40, 372), (127, -51.4, 374), (-119, -40, 374)):
    body.append(scyl((x / 1000, y / 1000, z / 1000), (x / 1000, .4020, z / 1000), .0110 if abs(x) < 140 else .0118))
GUIDE = (V(-.1290, .3072, -.0262), V(-.61, 0, .79))            # socket for the dipstick's guide tube, in a round boss about 25 mm across (left view, RM917E 14-61)
body += [scyl(GUIDE[0] - unit(GUIDE[1]) * .0300, GUIDE[0] + unit(GUIDE[1]) * .0010, .0126)]
body += [srod(*OIL[0][:2], .0112)] + [srod(p, q, r_ + .0050) for pts, r_ in DRAIN[:3] for p, q in zip(pts, pts[1:])]
body += [scyl(bk(b, .0925, 0, y), bk(b, DECK - .0100, 0, y), .0660) for n, y in Y.items() for b in (bank_of(n),)]      # wall round the water space
body += [scyl((-.0135, .3500, .1637), (-.0135, .3900, .1637), .0290)]      # roof over the eye of the water pump
body += [sbox(bk(b, .2080, .0755, y), (.0150, .0160, .0270), .0025, at_bank(b)) for b, y in ((1, .2294), (-1, .3140), (-1, .1040))]      # three stubby lugs under the edge of the deck
body += [srod(bk(b, .110, .0605, y), bk(b, .212, .0635, y), .0030) for b in (1, -1) for y in ((.3080, .2280, .1300) if b > 0 else (.3300, .2030, .1000, .0560))]
body += [splate([(x, y) for y, x in mm([(22, -34.6), (22, 45), (54, 45), (66, 34.6), (338, 34.6), (358, 27), (368, 12), (370.5, 0), (368, -12), (358, -27), (338, -34.6)])], .120, .1930, 'xy', .002)]

arch = [(96 * math.cos(a), 96 * math.sin(a)) for a in np.radians(np.linspace(18, 162, 19))]
room = mm([(109.5, -85), (109, -12), (104, 12)] + arch + [(-104, 12), (-109, -12), (-109.5, -85)])
def plan(a, c):
    """Edge of a crankcase opening seen from below: narrower toward the walls, so that it clears the pan bolts (RM917E 14-62)."""
    q = [(.0950, a - .001), (.0950, a + .0015), (.1030, a + .0085), (.1115, a + .0300), (.1115, c - .0300), (.1030, c - .0085), (.0950, c - .0015), (.0950, c + .001)]
    return splate(q + [(-x, y) for x, y in q[::-1]], -.12, .20, 'xy', .0005)


# metal that no dry pocket may take: 4 mm round water, oil and the long head bolts
guard = [meet(join([scyl(bk(b, J0 - .0045, 0, y), bk(b, .25, 0, y), JR_OUT + .0045) for y in BANK(b)], k=.001), sbox((0, .2110, .15), (.5, .3656, .4), .001)) for b in (1, -1)]
guard += [sbox(bk(b, .2065, .0263, LONG[b]), (.0560, .0315, .0380), .004, at_bank(b)) for b in (1, -1)] + [scyl(p + V(0, .3560, 0), p + V(0, .42, 0), .0192) for p in OUTLET.values()]
bolts_ = [scyl(bk(b, .1400, t, y), bk(b, .25, t, y), .0100) for b in (1, -1) for t, y in HB[b]] + [scyl(p, q, r_ + .0042, e=.0005) for p, q, r_ in OIL]
hollow = [meet(splate(room, a, c, 'xz', .007), plan(a, c)) for a, c in BAY]
hollow += [splate(mm([(-49.8, 229), (-41.5, 218.5), (-34, 203.5), (-34, 193), (34, 193), (34, 203.5), (41.5, 218.5), (49.8, 229)]), 0, .3778, 'xz', .001)]
wet = [meet(splate([(x, y) for y, x in mm([(30, -25), (30, 23.6), (336, 23.6), (352, 16), (358.6, 8), (358.6, -16), (346, -25)])], .1580, .23, 'xy', .0025), splate(mm([(-14, 157), (14, 157), (26, 172), (26, 232), (-26, 232), (-26, 172)]), 0, .42, 'xz', .002))]      # tunnel to the pump
hollow += [sbox((.0800, .0300, .2000), (.0900, .0530, .0500), .003)]
FP = [(4.5, [(123, 118), (129, 122), (165, 122.4), (180, 139), (151, 155), (48, 215), (46, 220), (29, 220), (28, 217), (31, 215), (101, 174), (104, 168), (104, 151)]), (10, [(57, 182), (62, 184), (62, 189), (32, 207), (27, 206), (28, 202)]), (32, [(78, 161), (82, 161), (88, 170), (88, 173), (75, 181), (69, 173), (69, 170)]),
      (13, [(106, 123), (110, 126), (98, 149), (98, 160), (95, 162), (92, 160), (92, 151), (84, 145), (84, 136)]), (15, [(59, 65), (75, 65), (79, 66), (116, 89), (120, 102), (78, 126), (76, 124), (75, 111), (66, 106), (48, 76), (52, 71)]), (12, [(100, 48), (102, 48), (122, 62), (125, 69), (125, 78), (122, 82), (91, 64), (91, 60)]),
      (15, [(-38, 74), (4, 83), (11, 88), (17, 86), (23, 79), (36, 78), (40, 81), (59, 113), (59, 117), (54, 120), (28, 125), (20, 128), (6, 117), (-6, 113), (-25, 114), (-32, 105), (-40, 104), (-44, 109), (-44, 117), (-48, 120), (-51, 117), (-51, 108), (-55, 101), (-40, 76)]),
      (15, [(-95, 165), (-83, 177), (-75, 180), (-68, 180), (-65, 187), (-56, 189), (-45, 200), (-36, 207), (-24, 213), (-24, 218), (-28, 220), (-47, 220), (-101, 187), (-104, 184), (-104, 180), (-98, 172)]),
      (12, [(-110, 97), (-74, 110), (-73, 115), (-91, 135), (-101, 135), (-106, 140), (-106, 152), (-111, 157), (-111, 164), (-108, 168), (-112, 174), (-115, 176), (-119.5, 174), (-119.5, 158), (-112, 151), (-111, 146), (-119.5, 137), (-119.5, 114), (-111, 106), (-112, 99)]),
      (15, [(-98, 45), (-64, 64), (-53, 76), (-67, 102), (-70, 102), (-110, 87), (-118, 77), (-118, 67), (-110, 61), (-102, 47)]), (12, [(-132, 112), (-129, 112), (-126, 115), (-126, 137), (-130, 140), (-137, 134), (-140, 125)]),
      (15, [(-23, 124), (-2, 126), (13, 134), (20, 142), (24, 152), (34, 158), (44, 147), (52, 159), (65, 162), (58, 172), (46, 183), (37, 190), (20, 199), (1, 203), (-21, 203), (-38, 195), (-51, 177), (-51, 159), (-55, 158), (-55, 153), (-57, 147), (-62, 142), (-70, 140), (-47, 129)]),
      (4, [(-92, -42), (-90, -10), (-83, 14), (-72, 34), (-64, 43), (-51, 53), (-65, 54), (-90, 38), (-98, 28), (-98, 14), (-112, -7), (-112, -18), (-108, -30), (-100, -37)]), (6, [(-127, -77), (-122, -77), (-122, -64), (-120, -62), (-110, -61), (-108, -54), (-109, -41), (-138, -8), (-150, 0), (-150, -77)]), (6, [(151, -77), (123, -77), (123, -64), (134, -61), (139, -54), (136, -38), (136, -10), (140, 22), (151, 22)])]
face_ = [splate(mm(q), FACE - d / 1000, .42, 'xz', .0016) for d, q in FP]
wet += [face_.pop(11), scyl((-.0135, FACE - .0130, .1637), (-.0135, .42, .1637), .0343), scyl((-.0135, .3500, .1637), (-.0135, .42, .1637), .0240)] + [scyl(p + V(0, y, 0), p + V(0, .42, 0), .0150) for p, y in zip(OUTLET.values(), (.3870, .3560))]      # chamber of the water pump, its eye, and the two outlets
hollow += face_
RP = [(7.5, [(-98, 52), (-103, 56), (-148, 134), (-153, 137), (-144, 148), (-132, 154), (-115, 156), (-98, 151), (-85, 150), (-61, 163), (-48, 167), (-18, 114), (-18, 96)]), (6, [(15, 112), (12, 124), (5, 130), (-6, 133), (-23, 162), (-14, 172), (-1, 172), (8, 164), (27, 160), (24, 156), (24, 120)]),
      (14, [(46, 92), (15, 111), (25, 120), (25, 156), (30, 161), (37, 159), (46, 151), (52, 151), (58, 155), (68, 155), (72, 148), (79, 143)]), (14, [(92, 64), (53, 88), (86, 138), (96, 133), (110, 121), (124, 103), (108, 81), (106, 74)]), (14, [(149, 2), (119, 2), (111, 32), (98, 57), (136, 81), (140, 76), (140, 54), (148, 24)]),
      (14, [(-126, 6), (-156, 6), (-160, 8), (-157, 21), (-162, 32), (-156, 55), (-150, 60), (-142, 62), (-110, 47), (-120, 10)]), (3, [(-162, -4), (-165, 2), (-161, 8), (-121, 6), (-122, -2)]), (8.5, [(-131, -61), (-143, -61), (-148, -52), (-150, -44), (-163, -33), (-163, -18), (-160, -13), (-123, -13), (-112, -22), (-111, -37), (-118, -45), (-127, -48)]),
      (8.5, [(143, -61), (128, -60), (127, -48), (117, -45), (109, -32), (110, -24), (119, -15), (125, -13), (150, -14), (150, -53)]), (3, [(121, -14), (121, -4), (150, -5), (149, -13)]), (3, [(-16, 96), (-18, 114), (-46, 163), (-41, 169), (-30, 162), (-24, 163), (-5, 131), (5, 129), (14, 114), (2, 101), (-8, 101)]),
      (2.5, [(120, -14), (119, 5), (108, 38), (92, 63), (15, 110), (2, 101), (-8, 101), (-98, 51), (-102, 54), (-116, 28), (-122, -4), (-122, -13), (-112, -20), (-112, -80), (112, -80), (112, -20)]), (3, [(108, 73), (108, 79), (124, 102), (133, 94), (133, 87)])]


def merged(d, q):
    """Outline of a pocket of depth d. Where a deeper one lies less than 2 mm away the two meet in one step, with no thin lip between them."""
    c = outline(mm(q))
    a = c + CS.batch_boolean([outline(mm(p)) for g_, p in RP if g_ > d] or [c], m3.OpType.Add)
    fill_ = a.offset(.0011, m3.JoinType.Miter, 2.).offset(-.0011, m3.JoinType.Miter, 2.) - a
    c += CS.batch_boolean([p.offset(.0006, m3.JoinType.Miter, 2.) for p in fill_.decompose() if (p.offset(.0002, m3.JoinType.Miter, 2.) ^ c).area() > 1e-8] or [c], m3.OpType.Add)
    return max(c.simplify(1e-4).to_polygons(), key=lambda p: CS([p]).area())


hollow += [splate(merged(d, q), -.01, REAR + d / 1000, 'xz', .0016) for d, q in RP] + [splate(mm([(79.7, 117.8), (85.6, 126.5), (94.7, 126.5), (100, 118), (110, 118), (116, 110), (114, 102), (108, 100), (108, 94), (98.6, 92.3), (94, 100), (83, 102)]), .0200, .0460, 'xz', .003)]
wet += [meet(yz([(85, 50), (152, 50), (161, 60), (161, 117), (155, 124), (85, 124)], .1000, .2, .003), bank(1, [(40, 53.5), (230, 53.5), (230, 160), (40, 160)], .05, .20))]      # the square opening, into the water space beside bore 5
extra = [scyl((x / 1000, y / 1000, .150), (x / 1000, y / 1000, .1930), .0100, e=.0010) for x, y in TRAY] + [scyl((-.0314, .3671, .150), (-.0314, .3671, .1930), .0105)] + [scyl((.0602, .0437, .150), (.0602, .0437, .1810), .0124)]
extra += [scyl(p - O(b) * -.0160, p, .0195, .0178) for p, b in zip(KNOCK, (1, -1))]
extra += [scyl((-.1034, y, -.0720), (-.1000, y, .0200), .0125) for y in (.1814, .2877)] + [scyl((-.0005, .0240, .1160), (-.0005, .0420, .1160), .0150)]
extra += [srod(bk(b, .1450, *f), bk(b, .1900, *f), .0080) for b, f in FEED.items()] + [scyl((SWITCH[0], .3800, SWITCH[2]), (SWITCH[0], .4020, SWITCH[2]), .0098)]      # rib round the oil hole of each head, and the drilled boss in the front pocket
extra += [scyl((x, y, -.0720), (x, y, RAIL + .0230), .0085) for x, y in PAN_T] + [scyl((x, REAR - .0020, z), (x, REAR + .0250, z), .0095) for x, z in BELL_T] + [scyl(bk(b, DECK - .0230, *HEXB[b]), bk(b, DECK + .0030, *HEXB[b]), .0085) for b in (1, -1)]      # metal round the threads
extra += [sbox((0, y, .1600), (.0470, .0040, .0080), .0015) for y in (.1150, .2050, .2950)]
form = join(cut(join(body, k=.007), [cut(join(hollow, k=.0005), join(guard + bolts_, k=0), k=.0020), cut(join(wet, k=.0005), join(bolts_, k=0), k=.0020)], k=.0030), extra, k=.0045)
raw = poured(form, .0021, 62000)

def jacket(b):
    """Water space of one bank: a sleeve round every cylinder, joined between them, with its way in from the pump. It keeps 4 mm from threaded holes, from the main oil hole below it and from the tunnel to the pump."""
    ys, u = BANK(b), OUTLET[b]
    q = [scyl(bk(b, J0, 0, y), bk(b, J1, 0, y), JR_OUT, e=.0030) for y in ys] + [scyl(bk(b, J0, t, (y + z) / 2), bk(b, J1, t, (y + z) / 2), .0075) for y, z in zip(ys, ys[1:]) for t in (-.0230, .0230)]
    q += [scyl(u + V(0, .3700 if b > 0 else .3480, 0), u + V(0, .3890 if b > 0 else .3600, 0), .0146)]
    stay = [scyl(bk(b, .07, 0, y), bk(b, .25, 0, y), JR_IN) for y in ys] + [sbox(bk(b, .15, 0, (y + z) / 2), (.0190, .0200, .2000), .0010, at_bank(b)) for y, z in zip(ys, ys[1:])] + [srod(p, q, r_ + .0042) for p, q, r_ in OIL if p[1] != REAR] + [srod(p, q, r_ + .0042) for pts, r_ in DRAIN for p, q in zip(pts, pts[1:])] + [scyl(GAL, GAL + V(0, .42, 0), .0110), splate(mm([(-18, 152), (18, 152), (30.5, 170), (30.5, 240), (-30.5, 240), (-30.5, 170)]), .0250, .3480, 'xz', .001)] + [scyl(V(*p) + unit(d) * .01, V(*p) - unit(d) * (l + .0062), c / 2 + .0038, e=.0020) for p, d, c, l in TAPPED if c != .011]
    return meet(cut(join(q, k=.0025), join(stay, k=0), k=.0015), sbox((0, .2110, .15), (.6, .3600, .4), .001))


# ---- machining: trim to the finished faces, then drill ----
blk = raw
JACKET = [e.thin(cast(jacket(b), h=.0022, tol=.0003), 8000) for b in (1, -1)]
OIL[:1] = [(OIL[0][0], OIL[0][0] - V(0, .0120, 0), .0065), (OIL[0][0], OIL[0][1], .0055)]      # behind its mouth the hole from the pump is 11 mm wide: that leaves 4 mm to a bolt hole in the side
for b in (1, -1):
    blk = blk.trim_by_plane((-A(b)).tolist(), -DECK)
for n_, d_ in (((0, -1, 0), -FACE), ((0, 1, 0), REAR), ((0, 0, 1), RAIL), ((0, 0, -1), -.2274)):
    blk = blk.trim_by_plane(n_, d_)
rim_ = U(box((0, .1960, RIM + .0100), (.0692, .3530, .02)), box((.0400, .0370, RIM + .0100), (.0120, .0350, .02)))
half_ = lambda r, y0, y1, zc, n=80: cyl((0, y0, zc), (0, y1, zc), r, n=n) + box((0, (y0 + y1) / 2, zc - .05), (2 * r, y1 - y0, .10))
seat = [(-78, 0), (78, 0), (78, -11.3), (85, -11.3), (85, -90), (-85, -90), (-85, -11.3), (-78, -11.3)]
pad = turn([(.0320, THRUST[0]), (.0428, THRUST[0]), (.0434, THRUST[0] + .0006), (.0434, THRUST[1] - .0006), (.0428, THRUST[1]), (.0320, THRUST[1])], (0, 0, 0), (0, 1, 0), 72).trim_by_plane([0, 0, 1], 0)
drill = lambda p, d, r, deep, c=.0006, n=24: turn([(0, -deep), (r, -deep), (r, -c), (r + c + .0004, .0004), (0, .0004)], p, d, n)
DOWEL = [bk(b, DECK, *HB[b][i]) for b in (1, -1) for i in (0, 3)]
bore = [U(cyl(bk(bank_of(n), .0800, 0, y), bk(bank_of(n), .0945, 0, y), .0447, n=48), turn([(0, .0940), (.0459, .0940), (.0459, DECK - .0005), (.0465, DECK + .0002), (0, DECK + .0002)], bk(bank_of(n), 0, 0, y), A(bank_of(n)), 48)) for n, y in Y.items()]
def deckcut(b, cs, s0, s1):
    """Outline (t across the bank, y along the crank) cut straight down the bore direction from s1 to s0."""
    return (cs if b > 0 else cs.mirror([1, 0])).extrude(s1 - s0).transform(np.column_stack([O(b) * b, [0, 1, 0], A(b), A(b) * s0]))


def slots(b):
    """Slots in the deck: curved ones on both sides of every bore, triangles between the bores and half triangles at the ends, all for water, and last the long one beside the last bore, for oil and air. Each is (outline, corner radius, depth)."""
    c = BANK(b)
    bow = [(r * math.cos(a), r * math.sin(a)) for r, q in ((.0508, (9, 22, 35)), (.0573, (35, 22, 9))) for a in np.radians(q)]
    q = [([(s * x, y + u * z) for x, z in bow], .0028, .0200) for y in c for s in (1, -1) for u in (1, -1)]
    q += [([(s * .0170, y), (s * .0305, y - .0082), (s * .0305, y + .0082)], .0012, .0200) for y in (max(c) - .05275, min(c) + .05275) for s in (1, -1)]
    q += [([(s * .0140, y + g * .0055), (s * .0265, y + g * .0055), (s * .0265, y - g * .0060)], .0012, .0200) for y, g in ((max(c) + .0510, 1), (min(c) - .0510, -1)) for s in (1, -1)]
    y = LONG[b]
    return q + [([(.0023, y - .01175), (.0503, y - .01175), (.0503, y + .01175), (.0023, y + .01175)], .0050, .0225)]


hole = lambda c, p, d: put(c, xf(p, z=unit(d)))
SEATS = [V(p[0] * .1190 / .1290, p[1], p[2]) if p[0] > 0 and p[1] == MAIN[2] else p for p in SB]      # the seat of the one short side bolt lies deeper
MBORE = .033004
arches = [half_(.0905, FRONT, .45, -.0218), half_(.10875, -.01, BACK, -.0280)]
cuts = bore + arches + [deckcut(b, outline(p).offset(-r, m3.JoinType.Round, 2., 12).offset(r, m3.JoinType.Round, 2., 12), DECK - h, DECK + .01) for b in (1, -1) for p, r, h in slots(b)] + [ext(outline(mm(seat)), -.01, .45, 'xz'), cyl((0, -.01, 0), (0, .45, 0), MBORE, n=96)]
cuts += [screwhole(p, z, d, l, x=SET_X.get(tuple(p))) for p, z, d, l in TAPPED + PLUGGED] + JACKET
cuts += [cyl(p, q, r_, n=12) for p, q, r_ in OIL] + [q for pts, r_ in DRAIN for q in [cyl(a, c, r_, n=10) for a, c in zip(pts, pts[1:])] + [ball(a, r_ * 1.03, 10) for a in pts[1:-1]]]
cuts += [cyl(p - unit(d) * a, p - unit(d) * c, .0040, n=14) for (p, d), a, c in zip(COCK, (.0120, .0120), (.0400, .0180))] + [cyl(COCK[0][0] - unit(COCK[0][1]) * .0370, bk(-1, .1290, .0535, .0850), .0040, n=14)]      # from the drain cocks into the water space
cuts += [drill((x, FACE, z), (0, 1, 0), r, .0260) for x, z, r in FRONT_D] + [drill((x, FACE, z), (0, 1, 0), .00198, .0062, .0003, 8) for x, z in PIN_F] + [screwhole(SWITCH, (0, 1, 0), .010, .0125, p=.001, x=(0, 0, 1))]
cuts += [drill((PORT[0], FACE, PORT[1]), (0, 1, 0), .0065, .0300), cyl((PORT[0], FACE - .0017, PORT[1]), (PORT[0], .45, PORT[1]), .0128, n=40)]
cuts += [drill((x, REAR, z), (0, -1, 0), .00498, .0112) for x, z in BELL_P] + [drill((x, BACK, z), (0, -1, 0), .00198, .0062, .0003, 8) for x, z in RET_PIN]
cuts += [drill((x, y, RAIL), (0, 0, -1), .00198, .0062, .0003, 8) for x, y in PAN_P] + [drill((x, y, RAIL), (0, 0, -1), r, .0110) for x, y, r in ((.1310, .0807, .0080), (.1307, .3661, .0072), (-.1034, .1814, .0090), (-.1034, .2877, .0090))]
cuts += [cyl(p, V(*p) * V(1.12, 1, 1), .0126, n=40) for p, d in SIDE_T] + [drill((.1345, y, .0028), (1, 0, 0), .00198, .0062, .0003, 8) for y in (.2010, .3210)]
cuts += [U(cyl(p - V(np.sign(p[0]) * .06, 0, 0), p, .0045, n=20), cyl(p, p + V(np.sign(p[0]) * .05, 0, 0), .0106, n=36)) for p in SEATS]
cuts += [drill(bk(b, DECK, t, y), A(b), .0059, .0260) for b in (1, -1) for t, y in HB[b]] + [cyl(p - A(b) * .0100, p + A(b) * .01, .0080, n=36) for p, b in zip(DOWEL, (1, 1, -1, -1))]
cuts += [drill(bk(b, DECK, .0646, y), A(b), .0085, .0600, n=24) for b in (1, -1) for y in DR[b]] + [drill(bk(b, DECK, *f), A(b), .0032, .0100) for b, f in FEED.items()] + [drill(bk(b, DECK, -.0608, y), A(b), .0036, .0220) for b, q in ((1, (.3757,)), (-1, (.3383, .0471))) for y in q]
cuts += [turn([(.0300, u), (.0424, u), (.0424, w), (.0300, w)], (0, 0, 0), (0, 1, 0), 72) ^ box((0, .26, .05), (.2, .1, .1)) for u, w in ((THRUST[0] - .0025, THRUST[0]), (THRUST[1], THRUST[1] + .0025))]      # flat faces for the thrust washers
cuts += [cyl((s * x, y, -.01), (s * x, y, .0003), .0053, n=16) + screwhole((s * x, y, 0), (0, 0, -1), .010, .0385) for y in MAIN for x in CAPX for s in (1, -1)] + [turn([(0, -.002), (.0060, -.002), (.0060, 0), (.0046, .0014), (0, .0014)], (s * x, y, 0), n=16) for y in MAIN for x in CAPX for s in (1, -1)]
cuts += [turn([(.030, y - .0025), (.0355, y - .0025), (.0355, y + .0025), (.030, y + .0025)], (0, 0, 0), (0, 1, 0), 72) ^ box((0, y, .04), (.0520, .02, .05)) for y in MAIN]
cuts += [drill((-.0314, .3671, RIM), (0, 0, 1), .0055, .0040, .0004, 28), drill((-.0314, .3671, RIM), (0, 0, 1), .0040, .0070), cyl((-.0314, .3671, RIM), (-.0314, .3671, .24), .0085, n=32), drill((0, .3805, .2274), (0, 0, 1), .00198, .0062, .0003, 8), drill((0, .3925, .2274), (0, 0, 1), .0042, .0055), drill((.0602, .0437, .1795), (0, 0, 1), .0062, .0200)]
cuts += [cyl(FILT + V(.0006, 0, 0), FILT - V(.1, 0, 0), .0400, n=64), turn([(.0145, -.0050), (.0248, -.0050), (.0248, .001), (.0145, .001)], FILT, (-1, 0, 0), 56)]      # face for the filter: its rubber ring, 52 to 59 mm wide, rests outside the groove
cuts += [cyl(SEAL, SEAL + O(-1) * .05, .0274, n=56), cyl(SEAL - O(-1) * .0120, SEAL + O(-1) * .01, .0160, n=48), cyl(SEAL - O(-1) * .0265, SEAL, .0067, n=24)]
cuts += [cyl(p, p + unit(d) * .03, r_, n=36) for q, r_ in ((COCK, .0135), (PLUG, .0160)) for p, d in q] + [cyl(p, p - O(b) * .04, .0162, n=64) for p, b in zip(KNOCK, (1, -1))]      # the knock sensors stand on flat round seats, wider than the corners of their hexagon
cuts += [cyl(GUIDE[0], GUIDE[0] + unit(GUIDE[1]) * .03, .0138, n=40), cyl(GUIDE[0] - unit(GUIDE[1]) * .0160, GUIDE[0], .0070, n=28), cyl(GUIDE[0] - unit(GUIDE[1]) * .0350, GUIDE[0], .0050, n=20)]
# the square opening on the right side: its face, and the shapes its cover is drawn from
RIGHT = [(.1090, .1288), (.1660, .1200), (.1090, .0444), (.0744, .0859)]      # the two studs and the two threaded holes round the square opening: y, z
CP, CG = .0040, .0008                                         # plate, gasket
rect_ = lambda y0, z0, y1, z1: CS.square([y1 - y0, z1 - z0]).translate([y0, z0])
rim__ = lambda g, r: off(off(CS.batch_boolean([rect_(.0775, .0415, .1705, .1325).offset(g, m3.JoinType.Round, 2., 24)] + [CS.circle(r, 40).translate(q) for q in RIGHT], m3.OpType.Add), .0040), -.0040) ^ rect_(0, 0, .1714, .2)      # cut straight beside the wall of the oil drain
flat__ = lambda cs, a, c: put(cs.extrude(c - a), np.array([[0, 0, 1, .1500 + a], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]))      # drawn in y and z, a to c out from the face of the block
cuts.append(flat__(rim__(0, .0088).offset(.0010, m3.JoinType.Round, 2., 24), 0, .0080))      # the wall of the cylinders bulges out above it
rot30 = np.column_stack([V(0, 1, 0), np.cross(O(-1), V(0, 1, 0)), O(-1)])
sp = off(off(CS.batch_boolean([CS.circle(.0311, 72)] + [CS.circle(.0130, 40).translate([0, q]) for q in (.0298, -.0298)], m3.OpType.Add), .0060), -.0060)      # the water seal plate from outside: 62 by 86 mm
cuts.append(put(off(sp, .0010).extrude(.03), xf(SEAL, rot30)))            # room for it
blk = (blk + pad - rim_ - U(cuts)).simplify(3e-5)
skin = [deckcut(b, CS.square([.30, .60], True).translate([0, .2]), DECK - .0004, DECK + .01) for b in (1, -1)] + [box((0, FACE + .0046, 0), (.6, .01, .6)), box((0, REAR - .0046, 0), (.6, .01, .6)), box((0, .2, RAIL - .0046), (.6, .6, .01)), rim_.translate([0, 0, -.0004]), box((0, .39, .2320), (.1, .0300, .0100))]
skin += [ext(off(outline(mm(seat)), .0004), .0285, .3915, 'xz'), cyl((0, .0285, 0), (0, .3915, 0), MBORE + .0004, n=96), pad]
skin += [half_(.0909, FRONT - .0004, .45, -.0218), half_(.10915, -.01, BACK + .0004, -.0280)]
disc_ = lambda p, d, r: cyl(p - unit(d) * .0004, p + unit(d) * .006, r, n=40)
skin += [disc_(p, V(np.sign(p[0]), 0, 0), .0110) for p in SEATS] + [disc_(V(*p), V(np.sign(p[0]), 0, 0), .0120) for p, d in SIDE_T] + [disc_(p, d, .0150) for p, d in COCK + PLUG[1:]] + [disc_(p, -O(b), .0164) for p, b in zip(KNOCK, (1, -1))]
skin += [disc_(*GUIDE, .0136), disc_(FILT + V(.0010, 0, 0), V(-1, 0, 0), .0402), disc_(SEAL, O(-1), .0276), box((.1520, .1195, .0870), (.0048, .1130, .0960))] + [disc_(p, O(-1), .0085) for p in SEAL_S]
fin, rough = split(blk.simplify(4e-5), U(skin))
asm('block', 'Cylinder block and main bearing caps', 'The aluminum casting everything else bolts to. It holds the crankshaft and guides the six pistons, and it carries oil and coolant to where they are needed.',
    note='Taken apart upside down on a stand, with the pistons out. The crankshaft and its bearings come out after the caps; they are in their own assembly.')
L('block', 'Cylinder block', 'block', [(rough, 'alu_rough'), (fin, 'machined')], at=ENG, out=(0, 0, 0), src='der', fn='Two banks of three cylinders, 60 degrees apart, over four walls that carry the crankshaft.',
  note='Bank angle, 105.5 mm bore pitch, 36.6 mm bank offset and the 66.0 mm main bearing bores are Toyota’s. Outline, faces, pockets, bosses and nearly all holes are traced from its views of the front, back, top, bottom and both sides, good to about 1 mm. The front face is narrower than the thick outline of the front view, which is the whole block seen from the front. On the rear bank its edge under the deck is the thin line of that view (RM917E 14-61, 14-62), good to 2 mm; that metal does not go on beyond it is from the oblique picture on NCF209E EG-51. The drains’ walls behind it reach as far out as the outline, which is the most they can; how far each one really stands out is by eye. The width of the stubby lug under the right deck edge, about 229 mm along the crankshaft, is uncertain: about 16 mm in the views from above and below (RM917E 14-61, 14-62), about 27 mm in the view of the right side on 14-61, which is used here. Depth of the pockets and thread sizes of the bracket holes are by eye. Inside, the way of the oil follows Toyota’s oil circuit (NCF209E EG-58): from the pump back to the filter, forward to plug 1, across to the main oil hole over the crankshaft and down to the four bearings; the bores are by eye. The drilled line up to each head is worked out from two openings that face each other, one in the head gasket and one in the block. Toyota shows the way of the oil to the heads only as a scheme, rising from the rear end of the main oil hole (EG-58); no page shows this line itself. The water space round the cylinders, 10 mm wide and from 16 to 124 mm below the deck, is scaled from Toyota’s cross section of the 3.3 liter version (DR012N EG-2); its two ways in from the pump are by eye. The long slot in each deck leads oil and air down to the crankshaft, not coolant: the head gasket seals it with a bead of its own (NCF209E EG-49). Its way through the block is by eye. The two round holes at the right edge of the underside, near its ends, lie outside the line of sealant for the oil pan (RM917E 14-15), so they cannot carry oil; they are drawn blind, 11 mm deep by eye. The oil from the timing end of the right head therefore runs into the crankcase above the pan, by a way that is by eye. The square opening on the right side most likely belongs to a cooler for exhaust gas: RM915E 14-155 lists one with a square gasket, but that is a Camry page and shows the parts beside the engine. Whether this van has it is open. The places for the lower engine mount (M10) come from the straight view of the bare block (RM917E 14-61). RM915E 17-19 seems to show the one for nut B about 7 mm higher than the upper bolt A, but that bracket is drawn turned; RM917E 14-61 and a second view of the bare block (NCF209E EG-51) both have the bolt higher. The places for the bracket of the air conditioning compressor (two M8, RM915E 17-14 and 14-155) are read from drawings too. Toyota prints none of these. The oil pressure switch screws in from the timing end, as RM915E 17-10 shows. Its hole is taken to be the one in the post that stands alone in the front pocket (RM917E 14-61); Toyota names it nowhere, and the drilled way to it is by eye. The round boss that holds the foot of the dipstick’s guide tube is on RM917E 14-61, about 25 mm across; its slant is by eye. The flat round seats of the two knock sensors, 32.4 mm across, are by eye.')
LIN = turn([(.043753, .0942), (.0457, .0942), (.0459, .0946), (.0459, DECK), (.0440, DECK), (.043753, DECK - .0004)], n=96)
L('liner', 'Cylinder liner', 'block', [(LIN, 'iron')], at=[ENG @ xf(V(0, y, 0), z=A(bank_of(n)), x=(0, 1, 0)) for n, y in Y.items()], out=.1500, fits='block', src='der', fn='Thin iron sleeve the piston rings slide in. It is pressed in at the factory and cannot be replaced; a worn block is.',
  note='Bore 87.506 mm (book 87.500 to 87.512). Wall 2.1 mm and length by eye.')

# ---- main bearing caps ----
cap_pts = [(77.9, -.05), (77.9, -12.0), (84, -12.4), (84, -50), (38, -50), (26, -54), (13, -60), (0, -60)]
CAPS = []
for k, ((a, c), y, z) in enumerate(zip(BULK, MAIN, SIDEZ)):
    w0, w1 = a - y, c - y
    q = [splate(mm([(-x, h) for x, h in cap_pts] + cap_pts[::-1]), w0, w1, 'xz', .0016)] + [scyl((s * .078, 0, z), (s * .0846, 0, z), .0100) for s in (1, -1)]
    if k == 1:                                                # the second cap is thicker below the thrust washers
        q.append(scyl((STRAP[0], 0, -.0400), (STRAP[0], 0, STRAP[2] - .0015), .0082))
        q.append(splate(mm([(70, -14), (80, -14), (80, -49), (38, -49), (26, -53), (13, -59), (-13, -59), (-26, -53), (-38, -49), (-80, -49), (-80, -14), (-70, -14)]), .2513 - y, .2753 - y, 'xz', .0012))
    m = cut(join(q, k=.003), [sbox((s * .0540, t, -.0330), (.0300, .0040, .0200), .0016) for s in (1, -1) for t in ((w0 - .0002, w1 + .0002) if k != 1 else ())], k=.002)
    m = e.thin(cast(m, h=.0013, tol=.00016), 2000).trim_by_plane([0, 0, -1], .00005) ^ box((0, 0, -.05), (.1682, .1, .1))
    m -= U([box((s * .0880, 0, -.0055), (.0200, .1, .0122)) for s in (1, -1)])
    if k == 1:
        m = m + turn([(.0320, THRUST[0] - y), (.0428, THRUST[0] - y), (.0434, THRUST[0] - y + .0006), (.0434, THRUST[1] - y - .0006), (.0428, THRUST[1] - y), (.0320, THRUST[1] - y)], (0, 0, 0), (0, 1, 0), 72).trim_by_plane([0, 0, -1], .00005)
        m -= U([turn([(.0300, t), (.0418, t), (.0418, u), (.0300, u)], (0, 0, 0), (0, 1, 0), 72) + box((0, (t + u) / 2, -.0440), (.0086, u - t, .0068)) for t, u in ((-.05, THRUST[0] - y), (THRUST[1] - y, .05))])
    mark = CS.circle(.0056, 20).translate([0, 0]) + CS([[(-.0032, .0042), (.0032, .0042), (0, .0096)]])
    mark = (mark - off(mark, -.0007)).extrude(.0010) + letters(str(k + 1), .0060, .0010).translate([-.0011 if k == 0 else -.0018, -.0030, 0])
    m += mark.transform(np.column_stack([[-1, 0, 0], [0, 1, 0], [0, 0, -1], [0, 0, -.0597]]))
    m -= U(cyl((0, -.05, 0), (0, .05, 0), MBORE, n=96), [turn([(0, -.0502), (.0052, -.0502), (.0052, .001), (0, .001)], (s * x, 0, 0), n=20) for s in (1, -1) for x in CAPX], [cyl((s * x, 0, -.07), (s * x, 0, -.0500), .0100, n=28) for s in (1, -1) for x in CAPX],
           [screwhole((s * .0846, 0, z), (s, 0, 0), .008, .0146, ENG @ xf((0, y, 0))) for s in (1, -1)])
    if k == 1:
        m = m.trim_by_plane([0, 0, 1], -.0610) + (m ^ cyl((STRAP[0], 0, STRAP[2]), (STRAP[0], 0, -.05), .0100)) - screwhole((STRAP[0], 0, STRAP[2]), (0, 0, -1), .006, .0120, ENG @ xf((0, y, 0)))
    shiny = U(cyl((0, -.05, 0), (0, .05, 0), MBORE + .0004, n=96), box((0, 0, -.0001), (.2, .1, .0006)), [box((s * .0782, 0, -.0055), (.0010, .1, .0112)) for s in (1, -1)], [cyl((s * x, 0, -.07), (s * x, 0, -.0496), .0102, n=28) for s in (1, -1) for x in CAPX], [cyl((s * .0842, 0, z), (s * .09, 0, z), .0100, n=28) for s in (1, -1)],
              [turn([(.0300, t), (.0420, t), (.0420, u), (.0300, u)], (0, 0, 0), (0, 1, 0), 72) for t, u in ((w0 - .001, THRUST[0] - y + .0003), (THRUST[1] - y - .0003, w1 + .001)) if k == 1] + [cyl((STRAP[0], 0, STRAP[2] + .0003), (STRAP[0], 0, -.07), .0100)] * (k == 1))
    r_, f_ = split(m, shiny)[::-1]
    L(f'main_cap_{k + 1}', f'Main bearing cap No. {k + 1}', 'block', [(r_, 'iron'), (f_, 'machined')], at=sit((0, y, 0)), out=(0, 0, -.1300), src='der', book='block/main_cap', fn='Lower half of a crankshaft bearing seat. Bolts from below and from both sides tie it into the block.',
      note='The 66.0 mm bore, four bolts from below, one from each side, and the raised number in an arrow that points to the front are Toyota’s. Width and bolt places come from the seat in Toyota’s view of the block from below. Height and material are by eye.' + (' Its two slots hold the tabs of the lower thrust washers. The small tapped boss for the strainer strap is by eye.' if k == 1 else ''))
CB = screwbolt(.010, .0860, .00125, .0500, '12pt', af=.0120, h=.0100, waist=.00755, n=14) + turn([(0, -.0130), (.0044, -.0140), (.0050, -.0125), (.0050, .0004), (0, .0004)], n=28)
L('main_cap_bolt', 'Main cap bolt', 'block', [(CB, 'dark_steel')], at=[sit((s * x, y, -.0500), z=(0, 0, -1)) for y in MAIN for x in CAPX for s in (1, -1)], out=.1900, thread=(.010, .00125, .0500), fits='block', src='der', fn='Twelve-point bolt that is tightened until it stretches slightly, so its grip stays even.',
  note='The narrow part is 7.55 mm (book 7.5 to 7.6, limit 7.2). Count and shape are Toyota’s; thread and length are by eye.')
WS = .0016
L('side_washer', 'Side bolt seal washer', 'block', [(washer(.0042, .0088, WS, n=36), 'copper')], at=[sit(p, z=(np.sign(p[0]), 0, 0)) for p in SEATS], out=.0350, src='est', fn='Keeps oil from creeping out along the side bolt.', note='One under each side bolt, always new. Size and metal by eye.')
L('side_bolt', 'Main cap side bolt', 'block', [(screwbolt(.008, .0600, .00125, .0240, n=14), 'dark_steel')], at=[sit(p + V(np.sign(p[0]) * WS, 0, 0), z=(np.sign(p[0]), 0, 0)) for p in SB if p[0] < 0 or p[1] != MAIN[2]], out=.0900, thread=(.008, .00125, .0140), fits='block main_cap_1 main_cap_2 main_cap_3 main_cap_4 side_washer', src='est',
  fn='Goes in through the side of the block into the end of a bearing cap and stops the cap from walking.', note='Eight in all, four on each side, as Toyota shows. Thread and length by eye.')
L('side_bolt_short', 'Main cap side bolt, short', 'block', [(screwbolt(.008, .0500, .00125, .0240, n=14), 'dark_steel')], at=[sit(p + V(WS, 0, 0), z=(1, 0, 0)) for p in SEATS if p[0] > 0 and p[1] == MAIN[2]], out=.0900, thread=(.008, .00125, .0140), book='block/side_bolt', fits='block main_cap_3 side_washer', src='est',
  fn='The one short side bolt: right side of the engine, at the third cap.', note='Toyota marks this one as shorter but gives no length. Thread and length by eye.')

# ---- plugs, drain cocks, water seal plate, knock sensors ----
pl_ = screwbolt(.018, .0120, .0015, .0115, 'stud', n=24) + turn([(0, 0), (.0118, 0), (.0118, .0042), (.0106, .0056), (0, .0056)], n=40) - cyl((0, 0, -.0040), (0, 0, .01), .0100 / math.sqrt(3), n=6)
GT = .0012
for k, ((p, d), nm, tq) in enumerate(zip(PLUG, ('front', 'left side', 'rear'), (30, 50, 30))):
    q = dict(geo=[(pl_, 'steel')]) if k == 0 else dict(same='plug_1')
    L(f'plug_{k + 1}', f'Screw plug No. {k + 1}, {nm}', 'block', at=ENG @ xf(p + unit(d) * GT, z=unit(d)), out=.0700, thread=(.018, .0015, .0120), fits='block block_plug_gasket', src='est', fn='Closes the end of a drilled oil passage.', note='Place and 10 mm hex socket are Toyota’s. Thread and size by eye.', **q)
L('block_plug_gasket', 'Screw plug gasket', 'block', [(washer(.0091, .0120, GT, crush=True, n=40), 'copper')], book='block/plug_gasket', at=[ENG @ xf(p, z=unit(d)) for p, d in PLUG], out=.0350, fits='plug_1 plug_2 plug_3', src='est', fn='Flat ring that is crushed to seal. Always new.', note='Size and metal by eye.')
ck = zeroed(screwbolt(.013, .0125, .0015, .0120, 'stud', n=20), .013, .0015) + cyl((0, 0, 0), (0, 0, .0070), .0170 / math.sqrt(3), n=6) + turn([(0, .0068), (.0066, .0068), (.0066, .0160), (.0058, .0166), (0, .0166)], n=28)
ck += cyl((0, 0, .0120), (.0180, 0, .0088), .0033, n=18) - cyl((0, 0, .0120), (.0190, 0, .0086), .0021, n=14)
wing = turn([(0, .0150), (.0044, .0150), (.0044, .0205), (0, .0205)], n=20) + place(ext(outline([(-.0155, .0252), (-.0162, .0200), (-.0050, .0172), (.0050, .0172), (.0162, .0200), (.0155, .0252), (.0060, .0232), (-.0060, .0232)], .0018), -.0013, .0013, 'xz'), (0, 0, 0), rot('z', 90))
L('drain_cock', 'Coolant drain cock', 'block', [(ck + wing, 'brass')], at=[ENG @ xf(p, z=unit(d), x=SET_X[tuple(p)]) for p, d in COCK], out=.0700, thread=(.013, .0015, .0125), fits='block', src='est', fn='Small tap that lets the coolant out of the block.',
  note='One on each side, as Toyota shows for the 3.3-liter version of this block; the 3.0 manual shows the left one. Place of the right one, shape and size are by eye.')
TP = .0013
plate_ = U([off(sp, -g).extrude(c - a).translate([0, 0, a]) for g, a, c in ((.0009, 0, .0004), (.0004, .0004, .0009), (0, .0009, .0040))]) - off(sp, -TP).extrude(.01).translate([0, 0, TP])      # flat sheet with its edge bent outward
plate_ = plate_ - U([cyl((0, q, -.01), (0, q, .01), .00525, n=28) for q in (.0294, -.0294)], cyl((0, 0, -.01), (0, 0, .01), .0178, n=56)) + turn([(0, .0036), (.0060, .0034), (.0120, .0022), (.0180, 0), (.0182, TP), (.0124, .0022 + TP), (.0062, .0034 + TP), (0, .0036 + TP)], n=56)
L('water_seal_plate', 'Water seal plate', 'block', [(plate_, 'steel')], at=ENG @ xf(SEAL, rot30), out=.0600, fits='stud_m8_left', src='der', fn='Closes the water passage on the left side of the block, sealed with sealant.',
  note='Outline of 62 by 86 mm, the 10.5 mm holes, the sheet of 1.3 mm, the edge bent outward by 4 mm and the round middle that bulges outward are scaled from Toyota’s drawing. How far the middle bulges is by eye.')
L('water_seal_nut', 'Water seal plate nut', 'block', [(hexnut(.008, n=20), 'steel')], at=[ENG @ xf(p + O(-1) * TP, rot30) for p in SEAL_S], out=.1000, thread=(.008, .00125, .0072), fits='stud_m8_left', src='est', fn='Two nuts clamp the plate.', note='Size by eye.')
kn = [(zeroed(screwbolt(.012, .0140, .00125, .0130, 'stud', n=20), .012, .00125) + turn([(0, 0), (.0135, 0), (.0135, .0014), (.0120, .0022), (0, .0022)], n=40) + (cyl((0, 0, .0018), (0, 0, .0125), .0270 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0158, 0), (.0158, .0108), (.0138, .0125), (0, .0125)], n=40)), 'steel')]
hb_ = turn([(0, .0122), (.0120, .0122), (.0125, .0134), (.0125, .0230), (.0108, .0262), (0, .0268)], n=36) + rbox((.0170, 0, .0190), (.0200, .0130, .0110), .0020, 8)
hb_ -= rbox((.0240, 0, .0190), (.0160, .0100, .0080), .0012, 6) + kn[0][0]
kn += [(hb_, 'black'), (box((.0205, 0, .0190), (.0090, .0022, .0007)) - hb_, 'brass')]
L('knock_sensor', 'Knock sensor', 'block', kn, at=[ENG @ xf(p, z=-O(b), x=(0, -1, 0)) for p, b in zip(KNOCK, (1, -1))], out=.0700, thread=(.012, .00125, .0140), fits='block', src='est', fn='Listens for the ringing sound of fuel burning too early, so the computer can delay the spark.',
  note='Two in the V, one per bank, as Toyota shows. The screw-in type is the one in the Camry manual; the Sienna’s is not confirmed. Its height on the wall of the V is read from the view of the 3.3 liter block (RM1088E 14-59), good to about 5 mm. Size by eye.')

# ---- studs, dowels, pins ----
def stud(d, length, below, tip=.62):
    """Stud with threads at both ends and a small six-lobed drive at the tip. z = 0 is the face it stands on."""
    p = PITCH[round(d * 1000)]
    up = length - below
    z0 = math.ceil((max(.0005, up - .0295) + below) / p) * p - below      # both threads run in step
    m = U(thread(d, p, -below, 0, 14), turn([(0, -.0005), (d / 2 * .9, -.0005), (d / 2 * .9, max(.001, z0 + .0005)), (0, max(.001, z0 + .0005))], n=20), thread(d, p, z0, up - .0040, 14))
    return m + ext(CS.batch_hull([CS.circle(d * tip / 2, 16)]) - CS.batch_boolean([CS.circle(d * .075, 8).translate([d * tip * .54 * math.cos(q), d * tip * .54 * math.sin(q)]) for q in np.arange(6) * np.pi / 3], m3.OpType.Add), up - .0045, up, 'xy')


ST = [('stud_m10', 'Front stud, M10', .010, .080, .0200, [(-.1226, .1477), (-.1487, .1329), (-.1233, .0877)], 'front of the block, left bank. Toyota’s own pages disagree on the count: 14-61 marks a fourth at the right edge, the bolt count of the oil pump speaks for three'),
      ('stud_m8_front', 'Front stud, M8', .008, .099, .0160, [(.0316, .1366), (-.0955, .1447)], 'either side of the water pump'), ('stud_m6_front', 'Front stud, M6', .006, .029, .0120, [(.0845, .1542), (.0667, .1171)], 'edge of the water pump seat')]
for i, nm, d, l, bl, at, w in ST:
    L(i, nm, 'block', [(stud(d, l, bl), 'steel')], at=[sit((x, FACE, z), z=(0, 1, 0)) for x, z in at], out=.0700 if d < .009 else .0900, thread=(d, PITCH[round(d * 1000)], bl), fits='block', src='der', fn='Stays in the block; a nut goes on its free end.', note=f'Thread {nm[-3:].strip()}, {l * 1000:g} mm long and its place are Toyota’s ({w}). How deep it sits is by eye.')
L('stud_m6_upper', 'Upper stud, M6', 'block', [(stud(.006, .0275, .0120), 'steel')], at=[sit((x / 1000, y / 1000, RIM)) for x, y in (TRAY[0], TRAY[7])], out=.0500, thread=(.006, .001, .0120), fits='block', src='der', fn='Stays in the block; a nut goes on its free end.', note='Thread M6, 27.5 mm long and its place on the tray between the banks are Toyota’s. How deep it sits is by eye.')
L('stud_m6_right', 'Right side stud, M6', 'block', same='stud_m6_front', at=[sit(p, z=(1, 0, 0)) for p in ((.1500, .1090, .1288), (.1500, .1660, .1200))], out=.0600, thread=(.006, .001, .0120), fits='block', src='der', fn='Stays in the block beside the square opening on the right side.', note='Thread M6, 29 mm long and its place are Toyota’s. How deep it sits is by eye.')
way = rect_(.0850, .0500, .1610, .1170).offset(-.0060, m3.JoinType.Round, 2., 24).offset(.0066, m3.JoinType.Round, 2., 24)
bolt4 = lambda r: CS.batch_boolean([CS.circle(r, 28).translate(q) for q in RIGHT], m3.OpType.Add)
cov = flat__(rim__(-.0002, .0086) - bolt4(.0034), CG, CG + CP) + flat__(way.offset(-.0050, m3.JoinType.Round, 2., 24), CG + CP - .0002, CG + CP + .0016)
CV = sit((.1500, .1210, .0870), z=(1, 0, 0))
own_ = lambda m: put(m, np.linalg.inv(CV) @ ENG)
L('coolant_cover_gasket', 'Gasket of the square cover', 'block', [(own_(flat__(rim__(0, .0088) - way - bolt4(.0033), 0, CG)), 'gasket')], at=CV, out=.0350, fits='block stud_m6_right', src='est', fn='Seals the cover against the coolant behind it. Always new.', note='Drawn to the block’s face as scaled from RM917E 14-61 and 14-62. RM915E 14-155 (Camry) shows a square gasket at this place under the exhaust gas cooler. Thickness by eye.')
L('coolant_cover', 'Cover of the square opening', 'block', [(own_(cov), 'alu')], at=CV, out=.0550, fits='block stud_m6_right', src='est', fn='Closes the square coolant opening on the right side of the block.', note='A plain cover here is an assumption. The Camry has the exhaust gas cooler No. 1 at this place, with a square gasket (RM915E 14-155); no page shows what this van has. A photo from below, behind the rear manifold, would settle it. The outline follows the face on the block, the rest is by eye.')
L('coolant_cover_nut', 'Nut of the square cover', 'block', [(hexnut(.006, n=20), 'steel')], at=[sit((.1500 + CG + CP, y, z), z=(1, 0, 0)) for y, z in RIGHT[:2]], out=.0900, thread=(.006, .001, .0052), fits='stud_m6_right', src='est', fn='Two nuts on the studs and two bolts hold the cover.', note='9.0 N·m is Toyota’s value for the exhaust gas cooler at this place (RM915E 14-155, 14-166). Size by eye, to suit the M6 studs. Whether a cover or the cooler sits here on this van is open.')
L('coolant_cover_bolt', 'Bolt of the square cover', 'block', [(screwbolt(.006, .0160, threaded=.0130, n=16), 'steel')], at=[sit((.1500 + CG + CP, y, z), z=(1, 0, 0)) for y, z in RIGHT[2:]], out=.0900, thread=(.006, .001, .0105), fits='block', src='est', fn='Two bolts and the nuts on the two studs hold the cover.', note='Toyota’s side views of the block show two threaded holes beside the two studs, one of them only on RM917E 14-62; the Camry’s cooler takes bolts there, 9.0 N·m (RM915E 14-155). Its drawing leads to a third bolt, for which the block’s views show no hole. Thread and length by eye.')
L('stud_m8_left', 'Left side stud, M8', 'block', [(stud(.008, .0285, .0150), 'steel')], at=[ENG @ xf(p, rot30) for p in SEAL_S], out=.0750, thread=(.008, .00125, .0150), fits='block', src='der', fn='Stays in the block and holds the water seal plate.', note='Thread M8, 28.5 mm long and its place are Toyota’s. How deep it sits is by eye.')
tube_ = lambda ro, ri, l, sit_: turn([(ri + .0006, -sit_), (ri, -sit_ + .0006), (ri, l - sit_ - .0006), (ri + .0006, l - sit_), (ro - .0007, l - sit_), (ro, l - sit_ - .0010), (ro, -sit_ + .0010), (ro - .0007, -sit_)], n=36)
rod_ = lambda d, l, out: turn([(0, out - l), (d / 2 - .0005, out - l), (d / 2, out - l + .0008), (d / 2, out - .0008), (d / 2 - .0005, out), (0, out)], n=16)
L('head_dowel', 'Cylinder head dowel', 'block', [(tube_(.0080, .0066, .0200, .0100), 'machined')], at=[ENG @ xf(p, z=A(b)) for p, b in zip(DOWEL, (1, 1, -1, -1))], out=.0450, fits='block', src='der', fn='Hollow pin round a head bolt that puts the cylinder head in exactly the right place.', note='16 by 20 mm, standing 10 mm out of the deck, and its place are Toyota’s. Wall by eye.')
L('ring_pin_small', 'Small ring pin', 'block', [(tube_(.0055, .0042, .0080, .0040), 'machined')], at=sit((-.0314, .3671, RIM)), out=.0400, fits='block', src='der', fn='Lines up the part that sits on this boss.', note='11 by 8 mm, standing 4 mm out, and its place are Toyota’s. Wall by eye.')
L('pin_4x12', 'Straight pin, small', 'block', [(rod_(.004, .012, .006), 'machined')], at=[sit((x, FACE, z), z=(0, 1, 0)) for x, z in PIN_F] + [sit((x, BACK, z), z=(0, -1, 0)) for x, z in RET_PIN] + [sit((0, .3805, .2274))] + [sit((x, y, RAIL), z=(0, 0, -1)) for x, y in PAN_P] + [sit((.1345, y, .0028), z=(1, 0, 0)) for y in (.2010, .3210)], out=.0350, fits='block', src='der',
  fn='Eleven of these place the covers, the oil pump and the oil pan.', note='4 by 12 mm, standing 6 mm out, and all eleven places are Toyota’s.')
L('pin_10x22', 'Bell housing pin', 'block', [(rod_(.010, .022, .011), 'machined')], at=[sit((x, REAR, z), z=(0, -1, 0)) for x, z in BELL_P], out=.0450, fits='block', src='der', fn='Places the transaxle against the engine.', note='10 by 22 mm, standing 11 mm out, and both places are Toyota’s.')

step('block', 'knock_sensor', 'Unscrew the two knock sensors in the V.', back='Screw in the knock sensors.', tool='Deep socket', torque=(39, ''), care='A dropped sensor is a dead sensor.', src='RM915E 14-155')
step('block', 'drain_cock', 'Unscrew the drain cocks. Coolant runs out.', back='Put sealant on the last two or three threads, tighten, then turn on until the spout points down at 45 degrees.', tool='Wrench', torque=(39, ''), care='Never turn it back to line it up.', src='RM917E 14-70')
step('block', ['coolant_cover_nut', 'coolant_cover_bolt'], 'Undo the two nuts and two bolts of the square cover on the right side. Drain the coolant first.', back='Tighten the nuts and bolts of the cover evenly.', tool='10 mm socket', torque=(9, ''), src='RM915E 14-155, 14-166')
step('block', 'coolant_cover', 'Take off the square cover.', back='Set the cover on its studs.', src='RM915E 14-164, 14-166')
step('block', 'coolant_cover_gasket', 'Take off its gasket.', back='Hang a new gasket on the studs.', src='RM915E 14-166')
step('block', 'water_seal_nut', 'Undo the two nuts of the water seal plate.', back='Tighten the two nuts.', tool='12 mm socket', torque=(18, ''), src='RM917E 14-69')
step('block', 'water_seal_plate', 'Take off the water seal plate; sealant holds it.', back='Lay a 3 to 5 mm bead of sealant and fit the plate within three minutes.', care='No oil on it for two hours.', src='RM917E 14-69')
step('block', ['plug_1', 'plug_3'], 'Undo the screw plugs at the front and the rear.', back='Fit plugs No. 1 and No. 3 with new gaskets.', tool='10 mm hex wrench', torque=(30, ''), src='RM917E 14-69')
step('block', 'plug_2', 'Undo the screw plug on the left side.', back='Fit plug No. 2 with a new gasket.', tool='10 mm hex wrench', torque=(50, ''), care='The manual of the 3.3-liter engine gives other values for plugs 2 and 3; these are for this engine.', src='RM917E 14-69')
step('block', 'block_plug_gasket', 'Take off the three plug gaskets.', back='Lay new gaskets on the plugs.', src='RM917E 14-69')
step('block', ['side_bolt', 'side_bolt_short'], 'Loosen the eight side bolts little by little, then take them out.', back='Tighten the side bolts in Toyota’s order. The short one goes on the right side at cap 3.', tool='12 mm socket', torque=(27, ''), src='RM917E 14-50, 14-67')
step('block', 'side_washer', 'Take off the eight seal washers.', back='Put a new seal washer under every side bolt.', src='RM917E 14-67')
step('block', 'main_cap_bolt', 'Loosen the sixteen cap bolts in several passes, the outer ones first.', back='Oil threads and heads. Tighten the inner eight, then the outer eight, from the middle caps outward. Mark each head and turn it another quarter turn in the same order.', tool='Twelve-point socket, torque wrench', torque=(22, 'then 90 degrees more'), care='Measure the narrow part. Below 7.2 mm the bolt must be replaced.', src='RM917E 14-50, 14-55, 14-67')
step('block', ['main_cap_4', 'main_cap_3', 'main_cap_2', 'main_cap_1'], 'Rock each cap loose, a little to each side, and lift it off.', back='Set the caps on in the order of their numbers, 1 at the timing end, arrows pointing that way, and tap them down.', tool='Screwdriver, plastic hammer', care='They fit tightly in the block. The crankshaft and its bearings come out next.', apart=True, src='RM917E 14-51, 14-66')
step('block', ['stud_m10', 'stud_m8_front', 'stud_m6_front', 'stud_m6_upper', 'stud_m6_right', 'stud_m8_left'], 'Turn out the studs, only if a new block is being built up.', back='Turn in the studs.', tool='Stud puller', src='RM917E 14-61')
step('block', ['head_dowel', 'ring_pin_small', 'pin_4x12', 'pin_10x22'], 'Pull the dowels and pins, also only for a new block.', back='Tap in the dowels and pins until they stand out as far as Toyota says: 10, 4, 6 and 11 mm.', tool='Plastic hammer', src='RM917E 14-62, 14-63')
step('block', ['liner', 'block'], 'The bare block. Its six liners are pressed in and stay where they are.', back='Start with a clean block.', care='Check the deck: no more than 0.05 mm out of flat.', src='RM917E 14-51, 14-52')


OWN = ('plug_1', 'plug_2', 'plug_3', 'filter_union', 'drain_cock', 'oil_pressure_switch')      # screws that belong in a passage


def passages():
    """Oil and water inside the block, in the van's frame. `labtool.py fit` checks that no screw of the whole engine ends in one."""
    ways = [(p, q, r_) for p, q, r_ in OIL] + [(a, c, r_) for pts, r_ in DRAIN for a, c in zip(pts, pts[1:])]
    return [('the water space of the block', put(U(JACKET), ENG)), ('an oil hole of the block', put(U([cyl(p, q, r_, n=12) for p, q, r_ in ways]), ENG))]


mesh_up(__name__, 'drain_cock', 'knock_sensor')


def moves():
    """Does the block do its work? Every threaded hole has metal round it, oil and water get where they must without meeting, and crank, rods and pistons turn free. Returns what is wrong."""
    bad = bare(blk, [(p, d, c, .0015, l - (.0045 if c == .013 else .0020)) for p, d, c, l in TAPPED + PLUGGED] + [((s * x, y, 0), (0, 0, -1), .010, .0030, .0355) for y in MAIN for x in CAPX for s in (1, -1)])
    bad += close_by([h for h in TAPPED if h[2] != .011], {'the coolant': U(JACKET), 'an oil hole': U([cyl(p, q, r_, n=16) for p, q, r_ in OIL])})
    lid = lambda p, d, deep, r_: cyl(V(*p) - unit(d) * deep, V(*p) + unit(d) * .004, r_, n=24)
    import oil
    side = lambda x, y, z: box(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), (x[1] - x[0], y[1] - y[0], z[1] - z[0]))
    shut = [side((-.2, .2), (FACE - .0004, .41), (-.1, .24)), side((-.2, .2), (0, REAR + .0004), (-.1, .24)), put(U([m for m, _ in kit.geo_of('oil_pan_1')]), np.linalg.inv(ENG) @ kit.PIECE['oil_pan_1']['at'][0]), side((-.2, .2), (0, .41), (-.0800, -.0775)), side((-.0346, .0346), (.0200, .3725), (RIM - .0004, RIM + .0040)), side((.0340, .0460), (.0195, .0545), (RIM - .0004, RIM + .0040)), side((.1498, .1560), (.0600, .1900), (.0250, .1500)),
            cyl((0, 0, 0), (0, .42, 0), MBORE + .0003, n=64), lid(FILT, (-1, 0, 0), .0010, .0390), lid(SEAL, O(-1), .0006, .0260)] + [deckcut(b, CS.square([.20, .60], True).translate([0, .2]), DECK - .0004, DECK + .004) for b in (1, -1)] + [lid(p, d, .0100, d_) for q, d_ in ((PLUG, .0095), (COCK, .0070), ([(p, V(np.sign(p[0]), 0, 0)) for p in SEATS], .0095), ([GUIDE], .0090)) for p, d in q]
    room_ = Space([blk] + shut, (-.1850, .0150, -.0786), (.1850, .4030, .2320), .0012)      # below, the rim of the upper oil pan closes it: a hole outside that rim is open to the air. No layer of the grid lies in the joint itself (z -.0700)
    crank_, raw_oil, oil = room_.at((0, .1000, .0600)), room_.at((PORT[0], FACE - .0150, PORT[1])), room_.at((0, .2000, GAL[2]))
    water = room_.at((0, .2000, .1750))
    need = [('oil at the filter ring', raw_oil, FILT + V(.0030, 0, -.0215)), ('oil from the middle of the filter', oil, FILT + V(.0140, 0, 0))] + [(f'oil at main bearing {k + 1}', oil, (0, y, .0450)) for k, y in enumerate(MAIN)] + [(f'oil to the {n} head', oil, bk(b, DECK - .0080, *FEED[b])) for b, n in ((1, 'right'), (-1, 'left'))]
    need += [('water at the pump', water, (-.0135, .3750, .1637))] + [(f'water at the {n} outlet', water, OUTLET[b] + V(0, .3900, 0)) for b, n in ((1, 'right'), (-1, 'left'))] + [(f'water at the slot {np.round(np.mean(p, 0) * 1000, 1).tolist()} of the {n} deck', water, bk(b, DECK - .0040, *np.mean(p, 0))) for b, n in ((1, 'right'), (-1, 'left')) for p, _, _ in slots(b)[:-1]] + [(f'way down from the long slot of the {n} deck', crank_, bk(b, DECK - .0040, .0263, LONG[b])) for b, n in ((1, 'right'), (-1, 'left'))]
    need += [('water at the seal plate', water, SEAL - O(-1) * .0150), ('water in the square opening', water, (.1350, .1250, .0850))] + [(f'water at drain cock {k + 1}', water, p - unit(d) * .0125) for k, (p, d) in enumerate(COCK)] + [(f'way down for the oil at {y * 1000:.0f}', crank_, bk(b, DECK - .0100, .0646, y)) for b, y in ((1, .3745), (1, .2694), (1, .1882))]
    need += [(f'way to the pan for the oil at {pts[0][1] * 1000:.0f}', room_.at(bk(b, DECK - .0100, .0646, pts[0][1])), pts[-1]) for (pts, _), b in zip(DRAIN[1:3], (-1, -1))]
    bad += [f'no {w}' for w, n, p in need if not n or room_.at(p) != n]
    own = {'the oil before the filter': raw_oil, 'the filtered oil': oil, 'the coolant': water, 'the crankcase': crank_}
    air = {room_.at(p) for p in ((.1840, .0160, .2310), (.1800, .2000, -.0740), (-.1800, .2000, -.0740), (-.1800, .2000, .0500))}
    bad += [f'{a} and {c} run together' for k, a in enumerate(own) for c in list(own)[k + 1:] if own[a] == own[c]] + [f'{a} is open to the outside air' for a in own if own[a] in air]
    return bad + turning()


def turning():
    """The crank with its rods and pistons, turned once round in the block, also pushed to both ends of its play."""
    import crank, pistons
    back = np.linalg.inv(ENG)
    at_ = lambda i, k=0: put(U([m for m, _ in kit.geo_of(i)]), back @ kit.PIECE[i]['at'][k])
    c = at_('crankshaft').transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)).scale([-1, 1, 1])      # y stands up, so that it can be cut into slices
    ys = np.arange(.0310, .3890, .0005)
    rr = [max((np.hypot(*p.T).max() for p in c.slice(float(y)).to_polygons()), default=0) for y in ys]
    sweep, bad = turn([(0, ys[0]), *zip(rr, ys), (0, ys[-1])], (0, 0, 0), (0, 1, 0), 72), []
    for d in (-.0002, 0, .0002):
        if (w := (sweep.translate([0, d, 0]) ^ blk).volume() * 1e9) > .5:
            bad.append(f'the crank, {d * 1000:+.1f} mm along its axis, rubs in the block: {w:.1f} mm3')
    plate = at_('flex_plate')
    bad += [f'only {g * 1000:.1f} mm of air between the ring gear and the {w}' for w, m in (('block', blk), ('pins of the bell housing', U([at_('pin_10x22', k) for k in (0, 1)]))) if (g := plate.min_gap(m, .02)) < .0030]
    walls = blk + U([put(LIN, xf(V(0, y, 0), z=A(bank_of(n)), x=(0, 1, 0))) for n, y in Y.items()])
    for n, y in Y.items():
        b, x = bank_of(n), '' if n % 2 else '_f'
        home = np.linalg.inv(pistons._place(1 if b > 0 else 2))
        own = lambda i: U([put(U([m for m, _ in kit.geo_of(i + x)]), home @ T) for T in kit.PIECE[i + x]['at']])
        rod, near_ = U([own(i) for i in ('rod', 'rod_cap', 'rod_bolt')]), walls ^ box((0, y, .08), (.5, .0300, .32))
        pin = lambda a: V(math.sin(a) * STROKE / 2, y, math.cos(a) * STROKE / 2)
        top = lambda a: bk(b, pin(a) @ A(b) + math.sqrt(ROD ** 2 - (pin(a) @ O(b) - PO) ** 2), PO, y)
        for a in np.radians(np.arange(0, 360, 20)):
            if (w := (put(rod, xf(top(a), z=unit(top(a) - pin(a)), x=np.cross([0, 1, 0], unit(top(a) - pin(a))))) ^ near_).volume() * 1e9) > .5:
                bad.append(f'rod {n} hits the block at {math.degrees(a):.0f} degrees: {w:.1f} mm3')
        if (w := (put(own('piston'), xf(top(b * math.pi / 6 + math.pi), z=A(b), x=np.cross([0, 1, 0], A(b)))) ^ blk).volume() * 1e9) > .5:
            bad.append(f'piston {n} hits the block at the bottom of its stroke: {w:.1f} mm3')
    return bad

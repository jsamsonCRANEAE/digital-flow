"""Both cylinder heads with everything in them. Outlines, bores, bearing saddles, bolt and cover screw places are traced from Toyota's views of the bare heads from above: the front three quarters from the 1MZ-FE without VVT-i
(RM917E 14-41, where the two captions are swapped), the longer rear end from the same head with VVT-i (RM1088E 14-25 to 14-27 and 14-53, 3MZ-FE); both agree where they overlap. Underside from NCF209E EG-49 and EG-50,
intake and exhaust side from joints.py. Heights that no drawing shows are by eye. Frame of a head: x across the bank, y along the crank, z up the bore, origin on the crank axis."""
from core import *
import joints as J

HF = {b: ENG @ xf((0, 0, 0), np.column_stack([O(b) * b, [0, 1, 0], A(b)])) for b in (1, -1)}
HI = {b: np.linalg.inv(HF[b]) for b in (1, -1)}
CYL = {1: (1, 3, 5), -1: (2, 4, 6)}
LAST = {1: Y[5], -1: Y[6]}
GT = .0010                                                    # head gasket
S0, S1 = DECK + GT, CAMS                                      # underside, and the top plane where the covers and bearing caps sit
FL, PK, RIDGE = S1 - .0430, S1 - .0235, S1 - .0140            # floor of the oil bath, floor of the pockets round the lifters, top of the thin walls round them
SEAT_ = S1 - .0420                                            # where the head bolts bear
TUBE_R, WELL = .0125, .0111                                   # spark plug tubes: outside, and the well below them
PLUG = .2540                                                  # seat of the spark plugs
YF = .4230                                                    # front end of both heads
vp = lambda b, p: (HI[b] @ np.array([*p, 1.]))[:3]            # van coordinates to the head's frame
vd = lambda b, d: HI[b][:3, :3] @ np.asarray(d, float)

# points on the drawings to (t toward the exhaust side, y along the crank)
R1 = lambda q: [(T0 + (653 - v) * .303e-3, .2293 + (749 - u) * .3067e-3) for u, v in q]              # right head, RM917E
L1 = lambda q: [(T0 + (v - 693) * .327e-3, .1927 + (809 - u) * .32866e-3) for u, v in q]             # left head, RM917E
R3 = lambda q: [(T0 + (394 - v) * .280e-3, float(np.interp(u, [1222, 1508, 1668, 1805, 1905], LAST[1] - np.array([0, .0747, .1182, .1577, .1850])))) for u, v in q]      # right head with VVT-i, behind cylinder 5
L3 = lambda q: [(T0 + (v - 408) * .288e-3, LAST[-1] + (1178 - u) * .2883e-3) for u, v in q]          # left head with VVT-i, behind cylinder 6
GR = lambda q: [((426 - v) * .236e-3, .2293 + (840 - u) * .236e-3) for u, v in q]                    # right gasket, NCF209E EG-49
GL = lambda q: [((v - 1220) * .236e-3, .1927 + (988 - u) * .236e-3) for u, v in q]                   # left gasket
RAIL_ = {1: R1([(113, 642), (113, 400), (122, 397), (130, 375), (145, 355), (170, 344), (208, 340), (235, 346), (262, 360), (290, 357), (308, 360), (318, 372), (325, 388), (340, 394), (493, 394), (515, 389), (550, 365), (575, 352), (600, 348), (715, 348), (728, 337), (749, 328), (768, 337), (780, 348), (890, 348), (915, 352),
                 (950, 372), (985, 388), (1010, 392), (1220, 392), (1230, 383), (1232, 372), (1243, 361), (1258, 359), (1272, 362), (1288, 350)])
         + R3([(1475, 47), (1625, 47), (1665, 61), (1700, 53), (1718, 62), (1728, 85), (1792, 312), (1800, 328), (1820, 337), (1860, 337), (1878, 350), (1886, 372), (1893, 405), (1885, 430), (1890, 460), (1890, 630), (1885, 650), (1897, 668), (1901, 690), (1893, 715), (1875, 725), (1840, 725), (1815, 732), (1535, 732), (1490, 722), (1430, 700)])
         + R1([(1240, 930), (1221, 937), (1200, 930), (1188, 923), (1080, 926), (1068, 914), (850, 914), (820, 926), (700, 928), (650, 920), (638, 932), (620, 937), (600, 930), (585, 915), (262, 915), (250, 930), (228, 934), (210, 925), (205, 908), (203, 890), (165, 830), (150, 770), (146, 690), (140, 675), (126, 665), (122, 648)]),
         -1: L1([(112, 943), (112, 700), (118, 685), (205, 575), (203, 560), (210, 540), (225, 531), (245, 530), (262, 515), (300, 470), (325, 455), (350, 451), (665, 451), (675, 437), (690, 429), (703, 435), (718, 445), (750, 438), (865, 436), (905, 451), (1125, 451), (1135, 439), (1215, 438), (1230, 430), (1250, 427), (1265, 440), (1290, 445), (1310, 437)])
         + L3([(1420, 90), (1460, 78), (1735, 78), (1760, 88), (1790, 83), (1810, 95), (1820, 122), (1815, 140), (1803, 152), (1807, 170), (1807, 375), (1812, 400), (1803, 440), (1795, 455), (1780, 462), (1735, 462), (1720, 470), (1712, 485), (1650, 715), (1640, 732), (1625, 740), (1605, 736), (1590, 732), (1555, 744), (1430, 744), (1398, 738)])
         + L1([(1290, 965), (1255, 962), (1240, 965), (1225, 965), (1212, 950), (1200, 930), (715, 930), (703, 945), (688, 955), (672, 945), (660, 930), (395, 930), (375, 935), (360, 950), (345, 963), (325, 966), (305, 964), (280, 975), (255, 978), (180, 978), (155, 965), (130, 945)])}      # outer edge of the top plane
CAV = {1: R1([(216, 606), (216, 440), (245, 425), (262, 418), (490, 418), (515, 410), (545, 388), (575, 376), (600, 374), (690, 374), (704, 388), (690, 402), (641, 402), (641, 420), (857, 420), (857, 402), (808, 402), (793, 388), (808, 374), (900, 374), (930, 380), (960, 402), (990, 416), (1225, 418), (1245, 425), (1270, 424), (1285, 416), (1308, 424), (1325, 428)])
        + R3([(1515, 155), (1530, 130), (1535, 105), (1550, 93), (1634, 93), (1634, 355), (1745, 355), (1765, 362), (1773, 380), (1773, 690), (1762, 703), (1575, 703), (1560, 690), (1560, 645), (1455, 645), (1440, 652), (1400, 655), (1370, 645), (1345, 653)])
        + R1([(1190, 886), (650, 886), (640, 873), (620, 870), (600, 878), (580, 886), (290, 886), (262, 880), (235, 863), (205, 848), (190, 820), (183, 770), (183, 625), (192, 612)]),
        -1: L1([(205, 896), (205, 732), (165, 730), (152, 715), (150, 695), (165, 670), (215, 600), (245, 590), (262, 575), (266, 545), (285, 515), (310, 490), (340, 478), (650, 476), (672, 488), (690, 492), (710, 485), (735, 468), (755, 462), (860, 462), (890, 473), (1205, 476), (1225, 485), (1250, 489), (1275, 484), (1300, 474)])
        + L3([(1385, 163), (1487, 163), (1487, 125), (1492, 110), (1505, 105), (1670, 105), (1690, 112), (1694, 130), (1694, 425), (1685, 440), (1665, 444), (1560, 444), (1560, 703), (1490, 703), (1470, 695), (1462, 675), (1455, 645), (1440, 632), (1415, 627), (1385, 635)])
        + L1([(1255, 905), (715, 908), (688, 893), (660, 905), (400, 908), (375, 905), (345, 900), (310, 910), (290, 897), (268, 893), (245, 903), (237, 920), (232, 945), (220, 955), (175, 955), (158, 945), (155, 920), (165, 903), (185, 898)])}      # inner edge: the oil bath
BACK_ = {1: [R3([(1704, 147), (1720, 152), (1758, 325), (1704, 325)]), R3([(1837, 450), (1855, 458), (1870, 480), (1873, 500), (1873, 600), (1868, 625), (1855, 640), (1837, 648)])],
         -1: [L3([(1625, 474), (1680, 474), (1648, 600), (1640, 612), (1625, 613)]), L3([(1755, 163), (1775, 170), (1788, 190), (1790, 215), (1790, 320), (1783, 340), (1755, 353)])]}      # small hollows behind the rear bearings
GASK = {1: GR([(117, 215), (162, 115), (190, 85), (215, 77), (430, 77), (447, 95), (448, 108), (470, 122), (555, 122), (590, 105), (615, 75), (635, 72), (1045, 72), (1075, 85), (1100, 118), (1135, 137), (1345, 137), (1360, 120), (1360, 95), (1385, 72), (1510, 72), (1530, 95), (1530, 135), (1570, 160), (1620, 163), (1670, 185), (1697, 225),
              (1700, 335), (1725, 380), (1725, 425), (1700, 445), (1610, 455), (1572, 480), (1568, 640), (1580, 652), (1600, 658), (1610, 675), (1610, 700), (1595, 716), (1240, 717), (1190, 705), (1130, 685), (1000, 685), (940, 705), (890, 717), (350, 717), (295, 703), (245, 688), (215, 688), (200, 700), (198, 715), (180, 730), (155, 730), (135, 715), (133, 695), (117, 668)]),
        -1: GL([(108, 1215), (130, 1202), (230, 1190), (262, 1160), (263, 940), (280, 928), (310, 928), (325, 910), (330, 893), (350, 885), (370, 885), (388, 900), (392, 920), (410, 928), (590, 928), (640, 940), (700, 961), (830, 961), (890, 942), (950, 930), (1475, 930), (1530, 942), (1580, 960), (1620, 958), (1636, 940), (1640, 922), (1660, 915), (1680, 915),
                (1697, 930), (1700, 955), (1716, 975), (1716, 1465), (1700, 1480), (1580, 1482), (1530, 1498), (1470, 1512), (1452, 1530), (1450, 1555), (1430, 1568), (1400, 1568), (1385, 1545), (1380, 1530), (1365, 1523), (1275, 1523), (1250, 1535), (1225, 1562), (1190, 1576), (690, 1576), (660, 1562), (640, 1530), (610, 1508), (510, 1508),
                (498, 1520), (495, 1560), (480, 1574), (425, 1574), (410, 1560), (408, 1520), (395, 1508), (285, 1508), (272, 1520), (270, 1550), (255, 1558), (222, 1558), (208, 1545), (205, 1500), (185, 1478), (150, 1445), (133, 1400), (131, 1300), (125, 1285), (108, 1265)])}
COVER = {1: R1([(296, 380), (749, 350), (1253, 383), (228, 911), (619, 915), (1221, 916)]) + R3([(1702, 78), (1862, 396), (1862, 688)]), -1: L1([(224, 554), (690, 449), (1248, 449), (338, 945), (688, 932), (1229, 945)]) + L3([(1780, 122), (1780, 405), (1625, 712)])}      # screws of the valve cover
BLIND = {1: R1([(231, 398), (1329, 398)]), -1: L1([(268, 926), (1290, 926)])}                        # two plain round holes in the top plane of each head
CIN, CEX = T0 - CAMT, T0 + CAMT                                # t of the two camshafts
JIN = {b: [Y[n] for n in CYL[b]] + [LAST[b] - .0747, LAST[b] - .1577] for b in (1, -1)}               # bearings of the intake camshafts, front to back
JEX = {b: [{1: .4038, -1: .4007}[b]] + [Y[n] for n in CYL[b]] + [LAST[b] - .1182] for b in (1, -1)}      # and of the exhaust camshafts
THRUST = lambda b, t: (JIN[b][3] - .0120, JIN[b][3] + .0120) if t == CIN else (JEX[b][0] - .0095, JEX[b][0] + .0101)      # the bearing that holds a camshaft endwise: its rear and front face
CAPB = .0195                                                   # bearing cap bolts, either side of the camshaft
JR_ = .013500                                                  # bore of the camshaft bearings
VP = .0198                                                     # half the distance between two equal valves

# along a valve. Zero is the tip of its stem, up is toward the camshaft
RB, CLR, SHIM, CROWN_ = .0171, {-1: .00020, 1: .00030}, .0028, .0022      # round part of the cam lobe, valve clearance, shim, crown of the lifter
VLEN, RHEAD = {-1: .09545, 1: .09540}, {-1: .0170, 1: .01365}
TIP = {k: RB + CLR[k] + SHIM + CROWN_ for k in (-1, 1)}       # from the middle of the camshaft down to the tip
FACE_ = {k: TIP[k] + VLEN[k] for k in (-1, 1)}
ZS0, ZS1, ZL = -.0375, -.0037, -.0385                         # spring from bottom to top, floor under the spring seat
ZG = {-1: (ZL + .0113, .0345), 1: (ZL + .0091, .0405)}         # guides: top end, length
AX = lambda k: V(math.sin(LEAN) * k, 0, math.cos(LEAN))        # up along a valve in (t, y, s); k = +1 exhaust, -1 intake
VALVES = {b: [(k, Y[n] + q * VP) for n in CYL[b] for q in (1, -1) for k in (-1, 1)] for b in (1, -1)}


def on(b, k, y, w):
    """Point on the axis of a valve, w below the camshaft, in the head's frame."""
    p = V(T0 + k * CAMT, y, CAMS) - AX(k) * w
    return V(b * p[0], p[1], p[2])


def up(b, k):
    a = AX(k)
    return V(b * a[0], 0, a[2])


VT = lambda b, k, y: xf(on(b, k, y, TIP[k]), z=up(b, k))      # frame of everything on a valve
h_ = lambda b, t, y, s: V(b * t, y, s)
flip_ = lambda b, q: [(b * t, y) for t, y in q]
opened = lambda q, d: off(off(outline(q), -d), d)
poly = lambda c: max(c.simplify(1.2e-4).to_polygons(), key=lambda p: abs(CS([p]).area()))
rect = lambda t0, t1, y0, y1: [(t0, y0), (t1, y0), (t1, y1), (t0, y1)]
disc = lambda p, r, n=24: CS.circle(r, n).translate([float(p[0]), float(p[1])])
sum_ = lambda q: CS.batch_boolean(q, m3.OpType.Add)
FAST = lambda b: [vp(b, p) for p, _, k in [*J.HEADBOLTS.values(), *J.OUTLETBOLTS.values()] if k == b]


# where the sensor, the oil filter and the rear cover of the valve timing sit, and what else is bolted to a head
YR = lambda b: LAST[b] - .1805                                 # rear end
FILT_ = -.0585, S1 - .0885                                     # oil filter plug, on the rear end: t and height
RCOV = (-.0400, .0060), (S1 - .0790, S1 - .0530)               # screws of the rear cover: t and height
SENS = lambda b, r, e=0.: (CIN + r * .70711, LAST[b] - .1312 + e, CAMS - r * .70711)      # along the sensor's axis, r from the middle of the intake camshaft; e: its screw, beside it
MOON = lambda b: (h_(b, CEX, LAST[b] - .1440, S1), V(b * .280, -.960, 0))      # half-moon plug: middle of the wall it closes, and square to that wall
LUGS = {1: [(vp(1, J.STAYT['p']), vd(1, J.STAYT['z']), J.STAYT['d'], J.STAYT['deep']), (vp(1, (J.STAYT['p'][0], .2330, J.STAYT['p'][2])), vd(1, J.STAYT['z']), .010, .0180)],
        -1: [(h_(-1, .0850, .1050 + q, S1 - .0290), V(-1, 0, 0), .008, .0160) for q in (.0190, -.0190)]}      # tapped lugs under the edge of the cover: plenum stay and lifting hook No. 1 behind, lifting hook No. 2 in front


# ---- casting ----
def near(s, m=.022):
    """The same shape, worked out only close to where it is. Keeps a casting with this many hollows quick."""
    def f(p):
        d = np.maximum(np.maximum(s.lo - p, p - s.hi).max(1), m)
        i = np.all((p > s.lo - m) & (p < s.hi + m), 1)
        if i.any():
            d[i] = s(p[i])
        return d
    return SD(f, s.lo, s.hi)


def form(b):
    pl = lambda q, a, c, r=.002, g=0.: splate(flip_(b, q), a, c, 'xy', r, g)
    c = CYL[b]
    foot = poly(opened(flip_(b, GASK[b]), .0085))
    g = [splate(foot, S0 - .002, .2580, 'xy', .0015, .0008), splate(foot, .2300, FL + .0040, 'xy', .004, -.0050), pl(RAIL_[b], S1 - .0095, S1 + .002, .001), pl(RAIL_[b], .2990, S1 - .002, .003, -.0014)]
    g += [splate(poly(outline(flip_(b, [p for p in CAV[b] if p[1] < LAST[b] - .0850])).hull()), .2660, .3080, 'xy', .004, .0050)]
    # exhaust side
    ex = [vp(b, (J.EXFR[b] @ np.array([x, 0, 0, 1.]))[:3]) for x in J.EXPORT]
    st = [vp(b, (J.EXFR[b] @ np.array([x, y, 0, 1.]))[:3]) for x, y in J.EXSTUD]
    te, se = ex[0][0] * b, ex[0][2]
    fl = sum_([CS.batch_hull([disc(p[1:], .0292, 40), *[disc(q[1:], .0112) for q in st if abs(q[1] - p[1]) < .040]]) for p in ex] + [CS.batch_hull([disc((ex[0][1], se), .0100), disc((ex[2][1], se), .0100)])])
    g += [splate(poly(off(off(fl, .006), -.006)), b * (te - .0220), b * (te + .002), 'yz', .0015)]
    for p, n in zip(sorted(ex, key=lambda p: -p[1]), c):
        g += [scyl(h_(b, .0420, Y[n] + q * .0125, se + .0050), h_(b, te - .002, p[1] + q * .0060, se), .0205, .0215) for q in (1, -1)]
    # intake side
    F = HI[b] @ J.frame_(b)
    g += [splate(poly(J.edge(b)), -.0125, .002, 'xy', .0015).at(F[:3, 3], F[:3, :3])]
    N, U_ = vd(b, J.FN(b)), vd(b, J.FU(b))
    for n in c:
        p = vp(b, J.spot(b, CY[n]))
        g += [scyl(h_(b, -.0280, Y[n] + q * .0140, .2560), p + V(0, q * .0110, 0) - N * .0040 - U_ * .0040, .0205, .0190) for q in (1, -1)]
        g += [sbox((h_(b, -.0480, Y[n], .2480) + p - N * .010) / 2, (.0480, .0360, .0300), .005)]
    for e_ in ('timing', 'clutch'):
        w = np.mean(J.WINDOW[b, e_], axis=0) / 1e3
        p = vp(b, J.spot(b, w[0], w[1]))
        g += [scyl(p - N * .0050, h_(b, -.0420, np.clip(p[1], LAST[b] - .0550, .4000), .2660), .0165, .0190)]
    z = vd(b, (0, 0, 1))
    g += [scyl(p + z * .0080, p - z * .0235, .0100) for p in FAST(b)]
    # oil control valve: a boss through the inner wall under the bay, and two lugs below it
    yo = LAST[b] - .1460
    g += [scyl(h_(b, -.0860, yo, S1 - .0600), h_(b, -.0200, yo, S1 - .0600), .0165, .0150), scyl(h_(b, -.0860, yo, S1 - .0300), h_(b, -.0600, yo, S1 - .0300), .0080)]
    g += [scyl(h_(b, -.0840, yo + s, S1 - .0880), h_(b, -.0560, yo + s, S1 - .0850), .0098) for s in (.0260, -.0060)] + [sbox(h_(b, -.0610, yo + .0100, S1 - .0750), (.0220, .0480, .0300), .005)]
    g += [scyl(h_(b, *SENS(b, .052)), h_(b, *SENS(b, .084)), .0135), scyl(h_(b, *SENS(b, .052, .0165)), h_(b, *SENS(b, .084, .0165)), .0075)]
    g += [scyl(h_(b, FILT_[0], LAST[b] - .1250, FILT_[1]), h_(b, FILT_[0], YR(b) - .0020, FILT_[1]), .0130), sbox(h_(b, FILT_[0], LAST[b] - .1540, FILT_[1] + .0140), (.0200, .0480, .0200), .004)]
    g += [splate(flip_(b, rect(*RCOV[0], *RCOV[1])), YR(b) - .0020, YR(b) + .0200, 'xz', .0015, .0060)]
    for p, d, _, _ in LUGS[b]:
        g += [scyl(p + d * .002, p - d * .0300, .0095)]
    s = join(g, k=.005)
    # what stands in the oil bath
    top = S1 + .015
    keep = [splate(flip_(b, rect(-.0850, .0900, Y[n] - .0050, Y[n] + .0050)), .28, top, 'xy', .0008) for n in c]
    cap = lambda t, y, r=.0092: [scyl(h_(b, t + q * CAPB, y, .29), h_(b, t + q * CAPB, y, top), r) for q in (1, -1)]
    for t, js in ((CIN, JIN[b][:3]), (CEX, JEX[b][1:4])):
        for y in js:
            keep += cap(t, y)
    keep += [sbox(h_(b, CIN, JIN[b][3], top - .04), (.0585, .0250, .08), .003)] + [scyl(h_(b, T0, Y[n], .28), h_(b, T0, Y[n], top), .0158) for n in c]
    low = [scyl(h_(b, .0004, (Y[m] + Y[n]) / 2, .28), h_(b, .0004, (Y[m] + Y[n]) / 2, S1 - .0290), .0175) for m, n in zip(c, c[1:])] + [scyl(h_(b, t, y, .28), h_(b, t, y, SEAT_ + .001), .0125) for t, y in HB[b]]
    pocket = []
    for n in c:
        for k in (1, -1):
            tl = T0 + k * (CAMT - .0046)
            q = [disc((b * tl, Y[n] + u * VP), .0190, 48) for u in (1, -1)] + [outline(flip_(b, rect(tl, k * .0760, Y[n] - .0345, Y[n] + .0345)))]
            if k < 0:
                q += [CS.batch_hull([disc((b * x, Y[n] + u * .0290), .0040, 16) for x in (-.0150, -.0300) for u in (1, -1)])]
            q = off(off(sum_(q), .0050), -.0050)
            low += [splate(poly(off(q, .0043)), .28, RIDGE, 'xy', .0012)]
            pocket += [splate(poly(q), PK, .37, 'xy', .0015)]
    walls = pl(CAV[b], FL, .37, .003)
    s = cut(s, cut(walls, *map(near, keep + low), k=.0025), k=.0012)
    s = cut(s, *[near(cut(meet(p, walls, k=.001), *map(near, keep), k=.0020)) for p in pocket], k=.0012)
    s = cut(s, scyl(h_(b, CEX, LAST[b] - .1105, S1), h_(b, CEX, LAST[b] - .0855, S1), .0450), scyl(h_(b, CIN, LAST[b] - .1470, S1), h_(b, CIN, LAST[b] - .0872, S1), .0464), scyl(h_(b, CIN, LAST[b] - .1470, S1), h_(b, CIN, LAST[b] - .1285, S1), .0482), k=.0015)      # room for the gears and the valve timing drum
    s = cut(s, *[near(pl(q, S1 - .0250, .37, .002)) for q in BACK_[b]], k=.001)
    # chambers and ports
    bow = [(400, 640), (470, 590), (530, 580), (600, 600), (680, 645), (732, 660), (784, 645), (864, 600), (934, 580), (994, 590), (1064, 640), (1140, 720), (1180, 800), (1202, 890), (1184, 970), (1149, 1050), (1138, 1120), (1134, 1210), (1094, 1290), (1044, 1340), (994, 1370), (924, 1378), (864, 1360), (800, 1330), (732, 1318), (664, 1330), (600, 1360), (540, 1378), (470, 1370), (420, 1340), (370, 1290), (330, 1210), (326, 1120), (315, 1050), (280, 970), (262, 890), (284, 800), (324, 720)]
    f_ = {k: AX(k) * -FACE_[k] + V(T0 + k * CAMT, 0, CAMS) for k in (1, -1)}
    tn = math.tan(LEAN)
    roof = [(b * t, s_) for t, s_ in ((-.06, .20), (-.06, f_[-1][2] - (f_[-1][0] + .06) * tn), (T0, f_[-1][2] + (T0 - f_[-1][0]) * tn), (.06, f_[1][2] - (.06 - f_[1][0]) * tn), (.06, .20))]
    for n in c:
        s = cut(s, near(meet(splate([(b * (v - 973) * .0895e-3, Y[n] + (u - 732) * .0895e-3) for u, v in bow], .20, .27, 'xy', .002), splate(roof, Y[n] - .06, Y[n] + .06, 'xz', .0005), k=.004)), k=.0005)
        pin, pex = [], []
        pj, pe = vp(b, J.spot(b, CY[n])), min(ex, key=lambda p: abs(p[1] - Y[n]))
        for q in (1, -1):
            y = Y[n] + q * VP
            f, a = on(b, -1, y, FACE_[-1]), up(b, -1)
            pin += [stube([f + a * .0040, f + a * .0140, (f + a * .0300) * .5 + (pj + V(0, q * .0120, 0) - N * .030 - U_ * .0040) * .5, pj + V(0, q * .0108, 0) - N * .0140 - U_ * .0052, pj + V(0, q * .0105, 0) + N * .0060 - U_ * .0052], .0137)]
            f, a = on(b, 1, y, FACE_[1]), up(b, 1)
            pex += [stube([f + a * .0040, f + a * .0130, h_(b, .0430, Y[n] * .75 + pe[1] * .25 + q * .0140, se + .0040), pe + V(-b * .0220, q * .0065, 0), pe + V(b * .0060, q * .0050, 0)], .0122)]
        pin += [scyl(pj + N * .0060 + U_ * .0100, pj - N * .0220 + U_ * .0060, .0090, .0080), scyl(pj + N * .006 - U_ * .0030, pj - N * .0240 - U_ * .0040, .0125, .0110)]
        pex += [scyl(pe + V(b * .006, 0, 0), pe - V(b * .0260, 0, 0), J.EXR, .0150)]
        s = cut(s, near(join(pin, k=.006)), near(join(pex, k=.006)), k=.0010)
    return s, ex, st


cam_bore = lambda b, t, y0, y1, r=JR_, n=48: cyl(h_(b, t, y0, CAMS), h_(b, t, y1, CAMS), r, n=n)
STUDS = {}
rnd = lambda q, r: outline(q).offset(-r, m3.JoinType.Round, 2., 16).offset(r, m3.JoinType.Round, 2., 16)


def openings(b):
    """Holes of the underside that the gasket must leave open: coolant beside and between the bores, then oil on its way down."""
    w = []
    for n in CYL[b]:
        q = [(rr * math.cos(a), rr * math.sin(a)) for rr, d in ((.0500, (13, 25, 37)), (.0572, (37, 25, 13))) for a in np.radians(d)]
        w += [rnd([(i * x, Y[n] + j * z) for x, z in q], .0015) for i in (1, -1) for j in (1, -1)]
    w += [disc((i * .0235, y), .0045, 20) for y in [Y[CYL[b][0]] + .0534] * (b > 0) + [Y[n] - .0534 for n in CYL[b]] for i in (1, -1)]
    oil = [disc((b * t, y), r_, 28) for t, y, r_ in (((.0644, .3778, .0082), (.0634, .2694, .0098), (.0634, .1882, .0098)) if b > 0 else ((.0637, .2592, .0098), (.0637, .1534, .0098)))]
    q = R1([(1300, 498), (1366, 498), (1366, 642), (1300, 642)]) if b > 0 else GL([(178, 1235), (270, 1235), (270, 1443), (178, 1443)])
    return w, oil, rnd(flip_(b, q), .0080)




def head(b, h, tol, keep):
    s, ex, STUDS[b] = form(b)
    m = e.thin(cast(s, h=h, tol=tol), keep)
    te = ex[0][0] * b
    JF = HI[b] @ J.frame_(b)
    N = vd(b, J.FN(b))
    m = m.trim_by_plane([0, 0, 1], S0).trim_by_plane([0, 0, -1], -S1).trim_by_plane([0, -1, 0], -YF)
    m -= box((b * (te + .02), .17, (.20 + S1 - .0390) / 2), (.04, .7, S1 - .0390 - .20))
    m -= put(ext(off(CS([poly(J.edge(b))]), .004), 0, .06, 'xy'), JF)
    at_ = lambda p, d=(0, 0, 1): xf(p, z=d)
    z = vd(b, (0, 0, 1))
    cuts, skin = [], [box((0, .17, S0 - .0096), (.4, .7, .02)), box((0, .17, S1 + .0096), (.4, .7, .02)), box((0, YF + .0096, .3), (.4, .02, .3)), box((b * (te + .0096), .17, .25), (.02, .7, .2)), put(ext(off(CS([poly(J.edge(b))]), .003), -.0004, .02, 'xy'), JF)]
    # valve gear
    for k, y in VALVES[b]:
        T, u = VT(b, k, y), TIP[k]
        cuts.append(put(turn([(0, ZL), (.0140, ZL), (.0140, -.0307), (.015504, -.0297), (.015504, -.0009), (.0162, .0018), (.0162, .0170), (0, .0170)], n=56) + cyl((0, 0, -.0800), (0, 0, ZL + .001), .005170, n=24) + cyl((0, 0, -VLEN[k] - .006), (0, 0, -VLEN[k] + .0062), RHEAD[k] + .0012, n=48), T))
        skin.append(put(turn([(0, ZL - .0003), (.0143, ZL - .0003), (.0143, -.0305), (.0157, -.0301), (.0157, -.0013), (0, -.0013)], n=56), T))
    # bearings
    for t, js in ((CIN, JIN[b]), (CEX, JEX[b])):
        cuts.append(cam_bore(b, t, js[-1] - .0095, .4300 if t == CEX else js[0] + .02))
        y0, y1 = THRUST(b, t)
        cuts += [cam_bore(b, t, y0 - .0035, y0, .0180 if t == CEX else .0222, 40)] + [cam_bore(b, t, y1, y1 + .0035, .0195, 40)] * (t == CIN)      # faces that hold the camshaft endwise
        skin += [cam_bore(b, t, y - .02, y + .02, JR_ + .0003, 48) for y in js]
        for y in js:
            for q in (1, -1):
                p = h_(b, t + q * CAPB, y, S1)
                cuts += [put(turn([(0, -.0052), (.00502, -.0052), (.00502, -.0004), (.0054, .0004), (0, .0004)], n=20), at_(p)), put(tap(.007, .0180, 8, 4), at_(p - V(0, 0, .0050)))]
    y = THRUST(b, CEX)[1]                                     # seat of the oil seal
    cuts.append(cam_bore(b, CEX, y, .44, .0250, 72))
    skin.append(cam_bore(b, CEX, y - .0003, .44, .0253, 72))
    # spark plug wells, screw plugs, bolts
    for n in CYL[b]:
        cuts += [turn([(0, .22), (.0069, .22), (.0069, PLUG), (WELL, PLUG), (WELL, S1 - .0202), (TUBE_R, S1 - .0202), (TUBE_R, S1 - .0006), (TUBE_R + .0006, S1 + .0002), (0, S1 + .0002)], h_(b, T0, Y[n], 0), n=36), put(tap(.014, .0190, 14, 5), at_(h_(b, T0, Y[n], PLUG)))]
        skin += [cyl(h_(b, T0, Y[n], .20), h_(b, T0, Y[n], PLUG + .0002), WELL + .0003, n=36)]
    for p, q in zip(CYL[b], CYL[b][1:]):
        p = h_(b, .0004, (Y[p] + Y[q]) / 2, S1 - .0320)
        cuts += [put(tap(.018, .0400, 16, 5), at_(p)), cyl(p, p + V(0, 0, .02), .0136, n=40)]
        skin += [cyl(p - V(0, 0, .0004), p + V(0, 0, .02), .0138, n=40)]
    for i, (t, y) in enumerate(HB[b]):
        cuts += [cyl(h_(b, t, y, .20), h_(b, t, y, .32), .0060, n=20), cyl(h_(b, t, y, SEAT_), h_(b, t, y, .36), .0112, n=36)] + ([turn([(0, .20), (.00801, .20), (.00801, S0 + .0100), (0, S0 + .0100)], h_(b, t, y, 0), n=36)] if i in (0, 3) else [])
        skin += [cyl(h_(b, t, y, SEAT_ - .0004), h_(b, t, y, SEAT_ + .0004), .0114, n=36)]
    t, y = HEXB[b]
    cuts += [cyl(h_(b, t, y, .20), h_(b, t, y, .33), .0045, n=18), cyl(h_(b, t, y, .2700), h_(b, t, y, S1 - .008), .0090, n=32)]
    # openings of the underside
    w, oil, slot = openings(b)
    cuts += [ext(q, .20, S0 + .0200, 'xy') for q in w] + [ext(q, .20, .2520 if i_ < (1 if b > 0 else 2) else S0 + .003, 'xy') for i_, q in enumerate(oil)] + [ext(slot, .20, .33 if b > 0 else .2480, 'xy')]
    cuts += [cyl(h_(b, .0623, y - .0010, .2125), h_(b, .0734, y + .0010, .34), .0098, n=28).trim_by_plane([0, 0, 1], S0) for y in (.2694, .1882)] if b > 0 else [cyl(h_(b, t, y, .2400), h_(b, t, y, .33), .0100, n=28) for t, y in L1([(265, 735), (265, 803)])]
    # tapped holes
    cuts += [put(tap(.006, .0160), at_(h_(b, t, y, S1))) for t, y in COVER[b]] + [turn([(0, S1 - .0110), (.0055, S1 - .0110), (.0055, S1 - .0004), (.0060, S1 + .0002), (0, S1 + .0002)], h_(b, t, y, 0), n=24) for t, y in BLIND[b]]
    cuts += [put(tap(.010, .0220), at_(p, (b, 0, 0))) for p in STUDS[b]]
    cuts += [q for p in FAST(b) for q in (put(tap(.008, .0225, 8, 5), at_(p - z * .0006, z)), cyl(p, p + z * .06, .0046, n=16))]
    cuts += [put(ext(J.window(b, e_), -.0250, .01, 'xy'), JF) for e_ in ('timing', 'clutch')] + [put(ext(J.cs(b, q), -.0080, .01, 'xy'), JF) for q in J.POCKET[b]]
    yo = LAST[b] - .1460
    p, q = h_(b, -.0856, yo, S1 - .0600), h_(b, -.0856, yo, S1 - .0300)
    cuts += [cyl(p, p - V(b * .04, 0, 0), .0140, n=40), cyl(p - V(b * .04, 0, 0), h_(b, -.0160, yo, S1 - .0600), .0082, n=32), put(tap(.006, .0140), at_(q, (-b, 0, 0))), cyl(q, q - V(b * .04, 0, 0), .0085, n=24)]
    for s_ in (.0260, -.0060):
        p = h_(b, -.0836, yo + s_, S1 - .0880)
        cuts += [put(tap(.008, .0200), at_(p, (-b, 0, 0))), cyl(p, p - V(b * .04, 0, 0), .0102, n=28)]
    for p, d, size, deep in LUGS[b]:
        cuts += [put(tap(size, deep), at_(p, d)), cyl(p, p + d * .05, .0098, n=28)]
        skin += [cyl(p - d * .0003, p + d * .02, .0100, n=28)]
    H = xf(MOON(b)[0], z=MOON(b)[1], x=(0, 0, 1))
    cuts += [put(cyl((0, 0, -.0120), (0, 0, .0120), .0136, n=48) + cyl((0, 0, -.0120), (0, 0, -.0018), .0156, n=48) + cyl((0, 0, .0018), (0, 0, .0120), .0156, n=48), H)]
    skin += [put(cyl((0, 0, -.0121), (0, 0, .0121), .0159, n=48), H)]
    p, q, u = h_(b, *SENS(b, .083)), h_(b, *SENS(b, .010)), h_(b, *SENS(b, .083, .0165))
    d = (p - q) / np.linalg.norm(p - q)
    cuts += [cyl(q, p + d * .05, .0081, n=36), cyl(p, p + d * .05, .0135, n=36), cyl(u, u + d * .05, .0085, n=24), put(tap(.006, .0140), at_(u, d))]
    skin += [cyl(p - d * .0003, p + d * .02, .0137, n=36), cyl(u - d * .0003, u + d * .02, .0087, n=24)]
    p, d = h_(b, FILT_[0], YR(b), FILT_[1]), V(0, -1, 0)
    cuts += [put(tap(.018, .0140, 16, 5), at_(p, d)), cyl(p, p - d * .0440, .0078, n=32), cyl(p, p + d * .05, .0130, n=32), cyl(p - d * .0380, p - d * .0380 + V(0, 0, .0320), .0030, n=16)]
    cuts += [box((b * (RCOV[0][0] + RCOV[0][1]) / 2, YR(b) - .02, (RCOV[1][0] + RCOV[1][1]) / 2), (.08, .04, .05)), ext(rnd(flip_(b, rect(*np.add(RCOV[0], (.0060, -.0060)), *np.add(RCOV[1], (.0050, -.0050)))), .005), YR(b) - .001, YR(b) + .0120, 'xz')]
    cuts += [put(tap(.006, .0130), at_(h_(b, t, YR(b), z_), d)) for t in RCOV[0] for z_ in RCOV[1]]
    skin += [box((0, YR(b) - .0097, .28), (.4, .02, .09))]
    m = (m - U(cuts)).simplify(3e-5)
    fin, rough = split(m, U(skin))
    return [(rough.simplify(5e-5), 'alu_rough'), (fin.simplify(3e-5), 'machined')]


asm('heads_r', 'Rear cylinder head', 'The head over cylinders 1, 3 and 5, with its valves, springs, lifters and shims.', unit=True)
asm('heads_f', 'Front cylinder head', 'The head over cylinders 2, 4 and 6, with its valves, springs, lifters and shims.', unit=True)
QH = dict(h=.0032, tol=.0005, keep=20000)

# ---- small pieces ----


def valve(k):
    """Own +z points the way it comes out: down through the combustion chamber. Zero is the tip."""
    r, rs, l = RHEAD[k], {-1: .0027385, 1: .002736}[k], VLEN[k]
    arc = [(rs + (r - .0026 - rs) * (1 - math.cos(t)) / (1 - math.cos(1.25)), l - .0170 + (.0134) * math.sin(t) / math.sin(1.25)) for t in np.linspace(0, 1.25, 11)]
    return turn([(0, 0), (rs - .0004, 0), (rs, .0004), (rs, .0025), (.00225, .0028), (.00225, .0041), (rs, .0044)] + arc + [(r - .0022, l - .0032), (r, l - .0010), (r, l - .0002), (r - .0002, l), (r * .55, l), (r * .50, l - .0005), (0, l - .0005)], n=48)


def seat(k):
    """Ring pressed into the head, own +z down. The contact band is 1.2 mm wide at 45 degrees, relieved at 30 and 60."""
    r, l = RHEAD[k], VLEN[k]
    c = lambda q: (q, l - .0010 - (r - q) - .00001)            # on the valve's own cone
    a, i = c(r - .00075), c(r - .0016)
    return turn([(r + .00118, l - .0061), (r + .00118, a[1] + .00193 * .577), a, i, (i[0] - .0007, i[1] - .0012), (i[0] - .0007, l - .0061)], n=48)


def guide(k):
    top, l = ZG[k]
    return turn([(.00276, .0004), (.0031, 0), (.0043, 0), (.005166, -.0008), (.005166, -.0034), (.0047, -.0037), (.0047, -.0046), (.005166, -.0049), (.005166, -l + .0008), (.0045, -l), (.0031, -l), (.00276, -l + .0004)][1:] + [(.00276, -.0004)], n=24)


SEAL = [(turn([(.00525, -.0056), (.0067, -.0056), (.0067, .0006), (.0060, .0014), (.0042, .0014), (.0042, .0004), (.00525, .0004)], n=24), 'steel'), (turn([(.00277, .0022), (.0033, .0016), (.0040, .0014), (.0060, .0014), (.0059, .0040), (.0052, .0062), (.0038, .0062), (.0033, .0050), (.00277, .0044)], n=24), None)]
GARTER = turn([(.0054 + .0006 * math.cos(t), .0052 + .0006 * math.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]], n=24)
N_, H_ = 7, ZS1 - ZS0                                          # valve spring: turns, fitted height
zs = np.linspace(0, 1, 26 * N_ + 1)
zc = .0009 + (H_ - .0018) * np.interp(zs, [0, 1 / N_, 1 - 1 / N_, 1], [0, .0037 / (H_ - .0018), 1 - .0037 / (H_ - .0018), 1])
SPRING = pipe(np.column_stack([.01055 * np.cos(2 * np.pi * N_ * zs), .01055 * np.sin(2 * np.pi * N_ * zs), zc]), .0018, 10, smooth=False).trim_by_plane([0, 0, 1], 0).trim_by_plane([0, 0, -1], -H_)
CONE = lambda z: .0040 + .0012 * (z - ZS1 + .0040) / .0069     # taper between keepers and retainer, z from the valve tip
RETAINER = turn([(CONE(ZS1 - .0040), -.0040), (.0066, -.0040), (.0082, -.0028), (.0084, 0), (.0117, 0), (.0122, .0005), (.0122, .0014), (.0117, .0019), (.0080, .0019), (.0070, .0029), (CONE(ZS1 + .0029), .0029)], n=40)
KEEPER = turn([(.00276, -.0074), (CONE(-.0074) - .00003, -.0074), (CONE(-.0013) - .00003, -.0013), (.0046, -.0009), (.00276, -.0009), (.00276, -.00255), (.00228, -.0028), (.00228, -.0041), (.00276, -.00435)], n=48).trim_by_plane([1, 0, 0], .00025)
LIFTER = turn([(0, 0), (.0055, 0), (.0058, .0005), (.0132, .0005), (.0138, -.0002), (.0138, -.0211), (.0144, -.0219), (.0150, -.0219), (.0154855, -.0214), (.0154855, .0029), (.0150, .0034), (.0146, .0034), (.0141, .0030), (.0141, .0024), (.0143, .0022), (.0010, .0022), (.0007, .0018), (0, .0018)], n=56)
LIFTER -= box((.0150, 0, .0034), (.0030, .0060, .0022))
SHIM_ = turn([(0, 0), (.0136, 0), (.0140, .0004), (.0140, SHIM - .0004), (.0136, SHIM), (0, SHIM)], n=48) - letters('280', .0040, .0003).transform(np.column_stack([[-1, 0, 0], [0, 1, 0], [0, 0, -1], [.0055, -.0020, .0002]]))
LB = SEAT_ + .0028 - (DECK - .0250 - .0230)                    # head bolt: from its washer to 23 mm into the thread
HBOLT = screwbolt(.011, LB, .00125, .0420, '12pt', af=.0140, h=.0105, waist=.0090, n=16) + turn([(0, -.0150), (.0045, -.0150), (.0054, -.0140), (.0054, .0004), (0, .0004)], n=28)
HEX_ = screwbolt(.008, .2700 - DECK + .0150, .00125, .0220, 'cap', af=.0080, h=.0080, n=16)
TUBE_L = .0202 + .0429
TUBE = turn([(.0117, .0002), (.0119, 0), (.0121, 0), (TUBE_R - .00002, .0006), (TUBE_R - .00002, TUBE_L - .0004), (.0123, TUBE_L), (.0119, TUBE_L), (.0117, TUBE_L - .0003)], n=36)
SPLUG = thread(.018, .0015, -.0135, -.0003, 24) + turn([(0, -.0004), (.0110, -.0004), (.0110, .0024), (.0104, .0030), (0, .0030)], n=40) - cyl((0, 0, -.0060), (0, 0, .004), .0140 / math.sqrt(3), n=6) - turn([(0, .0024), (.0081, .0024), (.0086, .0031), (0, .0031)], n=24)
SLEEVE = turn([(.0043, -.0050), (.0046, -.0050), (.0050, -.0044), (.0050, .0024), (.0046, .0030), (.0043, .0030)], n=20)
MOON_ = turn([(0, -.0042), (.0150, -.0042), (.0155, -.0037), (.0155, -.0021), (.0135, -.0017), (.0135, .0017), (.0155, .0021), (.0155, .0037), (.0150, .0042), (0, .0042)], n=48).trim_by_plane([-1, 0, 0], .00005)
MOON_ -= U([ext(rnd([(-.0020, y * .0014), (-.0020, y * .0095), (-.0070, y * .0085), (-.0100, y * .0014)][::y], .0008), a, a + .0040, 'xy') for y in (1, -1) for a in (.0018, -.0058)])
S_IN = U([thread(.008, .00125, -.0185, -.0015, 14), thread(.008, .00125, .0080, .0270, 14), cyl((0, 0, -.0020), (0, 0, .0085), .0036, n=20), ext(sum_([disc((0, 0), .0021, 12)] + [disc((.0021 * math.cos(q), .0021 * math.sin(q)), .0007, 8) for q in np.arange(6) * math.pi / 3]), .0265, .0305, 'xy')])
O_ = J.STUD_EX['out']
S_EX = U([thread(.010, .00125, -.0200, -.0015, 14), thread(.010, .00125, .0030, O_ - .0035, 14), cyl((0, 0, -.0020), (0, 0, .0040), .0046, n=20), ext(sum_([disc((0, 0), .0028, 12)] + [disc((.0028 * math.cos(q), .0028 * math.sin(q)), .0009, 8) for q in np.arange(6) * math.pi / 3]), O_ - .0040, O_, 'xy')])


def gasket(b):
    """Steel sheet with a raised bead round every bore, in the head's frame."""
    w, oil, slot = openings(b)
    lo, hi = DECK + .00002, S0 - .00002
    c = off(off(outline(flip_(b, GASK[b])), -.0015), .0015)
    c -= sum_([disc((0, Y[n]), .0444, 96) for n in CYL[b]] + [disc((b * t, y), .0083 if i in (0, 3) else .0063, 24) for i, (t, y) in enumerate(HB[b])] + [disc((b * HEXB[b][0], HEXB[b][1]), .0046, 20)] + [off(q, -.0008) for q in w] + oil + [slot])
    m = ext(c, lo + .0001, hi - .0001, 'xy') + U([turn([(.0447, lo), (.0466, lo), (.0466, hi), (.0447, hi)], (0, Y[n], 0), n=96) for n in CYL[b]])
    t, y = (.0735, .0560) if b > 0 else (.0735, .3720)
    return m - letters('R' if b > 0 else 'L', .0070, .0010).transform(np.column_stack([[0, -b, 0], [b, 0, 0], [0, 0, 1], [b * (t - .0035), y + b * .0020, hi - .0004]]))


def hook():
    """Pressed plate, wide at two bolts, folded over at the top. Own frame: z out of the head, x along the engine, y up."""
    c = off(off(outline([(-.0300, -.0110), (.0300, -.0110), (.0290, .0120), (.0150, .0400), (.0125, .0780), (-.0125, .0780), (-.0150, .0400), (-.0290, .0120)]), -.004), .004) - disc((.0190, 0), .0046) - disc((-.0190, 0), .0046) - rnd([(-.0085, .0590), (.0085, .0590), (.0085, .0730), (-.0085, .0730)], .004)
    m = ext(c + CS.square([.0250, .0220]).translate([-.0125, .0700]), 0, .0032, 'xy').refine_to_length(.0040)

    def bend(p):
        p = p.copy()
        a = np.clip((p[:, 1] - .0740) / .0110, 0, 1.25)
        far = np.maximum(p[:, 1] - .0740 - .0110 * 1.25, 0)
        k = p[:, 1] > .0740
        q = .0110 - p[:, 2]
        p[k, 1], p[k, 2] = (.0740 + q * np.sin(a) + far * np.cos(a))[k], (.0110 - q * np.cos(a) + far * np.sin(a))[k]
        return p
    return m.warp_batch(bend).simplify(3e-5)


def fill(b):
    """Register one head. Pieces the two heads share are drawn once, for the rear one."""
    a, x, own = ('heads_r', '', True) if b > 0 else ('heads_f', '_f', False)
    H, U_ = HF[b], HF[b][:3, 2]
    dn = xf(z=(0, 0, -1), x=(1, 0, 0))
    K = lambda k: [H @ VT(b, k, y) for q, y in VALVES[b] if q == k]
    all_ = [H @ VT(b, k, y) for k, y in VALVES[b]]
    ids = lambda s: ' '.join(i + x for i in s.split())

    def part(id, name, geo, mat=None, at=None, book=None, fits='', flex='', src='der', **q):
        geo = geo if isinstance(geo, list) else [(geo, mat)]
        L(id + x, name, a, **(dict(geo=geo) if own else dict(same=id)), at=at, book='heads/' + (book or id), fits=ids(fits), flex=ids(flex), src=src, **q)

    side_ = 'rear' if b > 0 else 'front'
    bk_, nm = ('head_rh', 'gasket_rh') if b > 0 else ('head_lh', 'gasket_lh')
    L('head' + x, f'Cylinder head, {side_} bank', a, head(b, **QH), at=H, out=0., book='heads/' + bk_, src='der', fn='Closes the top of three cylinders. Air comes in from the middle of the V, exhaust leaves on the outer side.',
      note='The distance between spark plugs, the lifter bores (31.008 mm, book 31.000 to 31.016) and the angle between the valves (22.5 degrees) are Toyota’s. The outline, the chambers, all bores, bearings, bolt holes and the passages on the underside are traced from Toyota’s views, good to about 1 mm. The rear end with the hollow for the valve timing comes from the 3.3 liter engine, the only one Toyota’s book shows with it. Its height, the ports inside and the walls are by eye.')
    L('head_gasket' + x, f'Head gasket, {side_} bank', a, [(gasket(b), 'steel')], at=H, out=tuple(-U_ * .0300), book='heads/' + nm, src='der', fits='head' + x, fn='Seals the burning gas, the coolant and the oil between block and head.', note='Outline and openings are traced from Toyota’s drawing. The thickness of 1.0 mm and the beads round the bores are by eye.')
    part('head_bolt', 'Head bolt', HBOLT, 'dark_steel', [H @ xf((b * t, y, SEAT_ + .0028)) for t, y in HB[b]], out=.2150, thread=(.011, .00125, .023), fits='head head_gasket head_bolt_washer', fn='Eight of these clamp the head to the block.', note='The narrow part is 9.0 mm, Toyota’s size (8.95 to 9.05). The thread, the length and the head are by eye.')
    part('head_bolt_washer', 'Head bolt washer', turn([(.0064, 0), (.0104, 0), (.0108, .0004), (.0108, .0024), (.0104, .0028), (.0068, .0028), (.0064, .0024)], n=36), 'dark_steel', [H @ xf((b * t, y, SEAT_)) for t, y in HB[b]], out=.0650, fits='head', src='est', fn='Lets the bolt turn without digging into the soft head.', note='By eye.')
    part('head_bolt_hex', 'Recessed head bolt', HEX_, 'dark_steel', H @ xf((b * HEXB[b][0], HEXB[b][1], .2700)), out=.1250, thread=(.008, .00125, .015), fits='head head_gasket', fn='A small extra bolt at one end of each head. Easy to miss: it sits deep in a hole.', note='The 8 mm hex key and its place, behind on the right head and in front on the left one, are Toyota’s. Thread and length are by eye.')
    for k, e_, nm_ in ((-1, 'in', 'Intake'), (1, 'ex', 'Exhaust')):
        own_ = K(k)
        w = {-1: ('95.45', '5.477', '5.470 to 5.485', '34.0'), 1: ('95.40', '5.472', '5.465 to 5.480', '27.3')}[k]
        part('valve_' + e_, nm_ + ' valve', valve(k), 'steel', [T @ dn for T in own_], out=.1450, fits=f'guide_{e_} valve_seat_{e_} head', src='pub', fn='Opens to let fresh air in.' if k < 0 else 'Opens to let the burned gas out.',
             note=f'Length {w[0]} mm, stem {w[1]} mm (book {w[2]}), 1.0 mm edge and the 45 degree face are Toyota’s. The head diameter of {w[3]} mm is from parts listings and fits Toyota’s view of the chamber. The groove and the neck are by eye.')
        part('valve_seat_' + e_, nm_ + ' valve seat', seat(k), 'machined', [T @ dn for T in own_], out=.0400, book='valve_seat', fits='head', fn='Hard ring the valve closes against. It is pressed in and cut in place.', note='The 45 degree face, 1.2 mm wide (book 1.0 to 1.4), and the 30 and 60 degree cuts beside it are Toyota’s. The ring behind them is by eye.')
        g = ('34.5', '11.3', '11.1 to 11.5') if k < 0 else ('40.5', '9.1', '8.9 to 9.3')
        part('guide_' + e_, nm_ + ' valve guide', guide(k), 'iron', [T @ xf((0, 0, ZG[k][0])) for T in own_], out=.1300, fits='head', src='pub', fn='Keeps the valve straight.', note=f'Length {g[0]} mm, outside 10.33 mm (book 10.333 to 10.344), bore 5.52 mm (book 5.510 to 5.530) and the {g[1]} mm it stands out of the head (book {g[2]}) are Toyota’s. The groove and the edges are by eye.')
        part('stem_seal_' + e_, nm_ + ' stem seal', [(SEAL[0][0], 'steel'), (SEAL[1][0] - GARTER, 'aged' if k < 0 else 'gasket'), (GARTER, 'steel')], None, [T @ xf((0, 0, ZG[k][0])) for T in own_], out=.1560, fits=f'guide_{e_} valve_{e_}', flex=f'guide_{e_} valve_{e_}', src='est', fn='Keeps oil from running down the stem into the cylinder.', note=('Light brown' if k < 0 else 'Gray') + ' as in Toyota’s book, so the two cannot be mixed up. Its shape and size are by eye.')
    part('spring_seat', 'Spring seat', turn([(.0055, 0), (.0135, 0), (.0135, .0010), (.0055, .0010)], n=36), 'steel', [T @ xf((0, 0, ZL)) for T in all_], out=.1430, fits='head guide_in guide_ex', src='est', fn='Steel washer that keeps the spring from wearing the head.', note='By eye.')
    part('valve_spring', 'Valve spring', SPRING, 'oiled', [T @ xf((0, 0, ZS0)) for T in all_], out=.1760, fits='spring_seat retainer', src='der', fn='Closes the valve and keeps the lifter on the cam.', note='Drawn as long as it is in the engine: 33.8 mm, Toyota’s size (free length 45.5 mm). Wire, diameter and number of turns are scaled from Toyota’s section and drawing.')
    part('retainer', 'Spring retainer', RETAINER, 'steel', [T @ xf((0, 0, ZS1)) for T in all_], out=.1900, fits='keeper', src='est', fn='Holds the top of the spring to the valve.', note='Shape from Toyota’s drawing, sizes by eye.')
    part('keeper', 'Valve keeper', KEEPER, 'steel', [T @ xf(R=rot('z', q)) for T in all_ for q in (0, 180)], out=.2060, fits='retainer valve_in valve_ex', src='est', fn='Two of these half cones lock the retainer to the stem.', note='Shape from Toyota’s drawing, sizes by eye.')
    part('lifter', 'Valve lifter', LIFTER, 'machined', all_, out=.2380, fits='head valve_in valve_ex', src='der', fn='Slides in the head and passes the push of the cam to the valve.', note='Diameter 30.971 mm (book 30.966 to 30.976) and 0.037 mm clearance in its bore (book 0.024 to 0.050) are Toyota’s. Height is scaled from Toyota’s section; the inside is by eye.')
    part('shim', 'Adjusting shim', SHIM_, 'machined', [T @ xf((0, 0, CROWN_)) for T in all_], out=.2560, fits='lifter', src='der', fn='Its thickness sets the valve clearance. There are 17 sizes.', note='2.80 mm thick, one of Toyota’s 17 sizes from 2.50 to 3.30 mm, with its number facing down as Toyota asks. It leaves 0.20 mm clearance at the intake cams and 0.30 mm at the exhaust cams (book 0.15 to 0.25 and 0.25 to 0.35). Its diameter is by eye.')
    part('plug_tube', 'Spark plug tube', TUBE, 'steel', [H @ xf((b * T0, Y[n], S1 - .0202)) for n in CYL[b]], out=.0900, fits='head', src='der', fn='Keeps oil away from the spark plug and guides the coil.', note='Stands 42.9 mm out of the head, Toyota’s size (42.4 to 43.4). No diameter is published. The outside, 25.0 mm give or take 2, is scaled from Toyota’s view of the bare head from above. The wall is by eye, and so is the 22.2 mm well below the tube, wide enough for a 16 mm plug socket.')
    mid = [H @ xf((b * .0004, (Y[p] + Y[q]) / 2, S1 - .0320)) for p, q in zip(CYL[b], CYL[b][1:])]
    part('screw_plug', 'Head screw plug', SPLUG, 'steel', [T @ xf((0, 0, .0015)) for T in mid], out=.0850, thread=(.018, .0015, .012), fits='head screw_plug_gasket', src='est', fn='Closes a hole left over from casting the head.', note='The 14 mm hex key is Toyota’s. The other sizes are by eye.')
    part('screw_plug_gasket', 'Screw plug gasket', washer(.0093, .0118, .0011, n=36), 'copper', mid, out=.0550, fits='head screw_plug', src='est', fn='Seals the screw plug. Always new.', note='By eye.')
    sl = [(c + q, y) for c, js in ((CIN, JIN[b]), (CEX, JEX[b])) for i, y in enumerate(js) for q in (CAPB, -CAPB) if not (c + q < CIN and i == 1)]
    part('cam_dowel', 'Bearing cap sleeve', SLEEVE, 'steel', [H @ xf((b * t, y, S1)) for t, y in sl], out=.0300, fits='head', src='pub', fn='Hollow pin round a cap bolt that puts each camshaft bearing cap in its place.', note='10 mm across, 8 mm long, standing out 3 mm: Toyota’s sizes. So is the count: every cap bolt hole but one.')
    M_ = MOON(b)
    part('half_moon', 'Half-moon plug', MOON_, 'rubber', H @ xf(M_[0], z=M_[1], x=(0, 0, 1)), out=tuple(U_ * .0550), fits='head', src='der', fn='Fills the half hole that cutting the camshaft bearings leaves in the end wall.', note='Shape from Toyota’s drawing, sizes by eye.')
    z = vd(b, (0, 0, 1))
    part('stud_in', 'Intake side stud', S_IN, 'steel', [H @ xf(vp(b, p), z=z) for p, kind, k in [*J.HEADBOLTS.values(), *J.OUTLETBOLTS.values()] if k == b and kind == 'stud'], out=.0550, thread=(.008, .00125, .0185), fits='head', src='der', fn='Takes a nut of the intake manifold or of the water outlet.', note='M8 and 49 mm long, Toyota’s sizes. How deep it sits and its star-shaped end are by eye.')
    part('stud_ex', 'Exhaust side stud', S_EX, 'dark_steel', [H @ xf(p, z=(b, 0, 0)) for p in STUDS[b]], out=.0550, thread=(.010, .00125, .020), fits='head', src='der', fn='Takes a nut of the exhaust manifold.', note='Six on each head, placed from Toyota’s drawing of the gasket. Thread and length are by eye.')
    more = []
    if own:
        part('pcv_pipe', 'Breather tube', turn([(.0042, -.0100), (.0050, -.0100), (.00549, -.0092), (.00549, -.0005), (.0051, 0), (.0042, 0)], n=24), 'steel', H @ xf((b * BLIND[b][0][0], BLIND[b][0][1], S1)), out=.0400, fits='head', src='est', fn='Lines a small breather hole in the edge of the head.', note='Toyota says it ends flush with the edge of the head, and shows it at the front corner. Its size is by eye, and so is the choice of this head.')
        more = ['pcv_pipe']
    else:
        c = np.mean([p for p, *_ in LUGS[b]], axis=0)
        T = H @ xf(c, np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]])) if b > 0 else H @ xf(c, np.column_stack([[0, -1, 0], [0, 0, 1], [-1, 0, 0]]))
        L('hanger_2', 'Lifting hook No. 2', a, [(hook(), 'dark_steel')], at=T, out=.0700, book='block/hanger_2', src='der', fits='head_f', fn='The hoist hooks in here to lift the engine out.', note='Shape and place are from Toyota’s picture of the engine in the van, sizes by eye.')
        L('hanger_2_bolt', 'Lifting hook bolt', a, [(screwbolt(.008, .0180, threaded=.0150, n=14), 'steel')], at=[T @ xf((q, 0, .0032)) for q in (.0190, -.0190)], out=.1050, thread=(.008, .00125, .0145), fits='head_f hanger_2', book='block/hanger_2_bolt', src='est', fn='Holds the lifting hook.', note='M8 is worked out from Toyota’s 20 N·m; the length is by eye.')
        step(a, ['hanger_2_bolt', 'hanger_2'], 'Unbolt the lifting hook.', back='Bolt on the lifting hook, its fold pointing away from the engine.', tool='12 mm socket', torque=(20, ''), src='RM915E 14-162')

    s = lambda p, *q, **k: step(a, [i if i in more or i.startswith('hanger') else i + x for i in ([p] if isinstance(p, str) else p)], *q, **k)
    s('head_bolt_hex', f'With camshafts and lifters out, undo the recessed bolt at the {"rear" if b > 0 else "front"} end first.', back='Fit the recessed bolt last.', tool='8 mm hex key', torque=(19, ''), care='It is easy to forget. The head will not lift while it is in.', src='RM917E 14-7, 14-17')
    s(['head_bolt', 'head_bolt_washer'], 'Loosen the eight head bolts a little at a time, from the ends toward the middle, and lift them out with their washers.', back='Oil the threads and under the heads. Tighten the eight bolts from the middle outward in several passes, mark them with paint and turn each another quarter turn.', tool='Twelve-point socket, torque wrench', torque=(54, 'then 90 degrees more'), care='The wrong order can warp the head. A bolt with less than 8.75 mm at its narrow part must be replaced.', src='RM917E 14-8, 14-17')
    s('head_gasket', 'Lift the head off its two dowels, set it on wooden blocks and peel off the gasket.', back=f'Lay a new gasket on the clean, dry block, its {"R at the rear" if b > 0 else "L at the front"} on the exhaust side facing up, and lower the head onto the dowels.', care='Do not pry between block and head.', src='RM917E 14-8, 14-16')
    s(['shim', 'lifter'], 'Take out the shims and lifters and keep them in order.', back='Oil the lifters and drop them in. Each must turn by hand. Lay the shims on top, numbers down.', tool='Magnet', care='Each lifter goes back into its own bore.', src='RM917E 14-34, 14-45')
    s('keeper', 'Squeeze each spring and pick out the two keepers.', back='Squeeze the spring, set the two keepers in the groove and let the spring up. Tap the stem lightly to settle them.', tool='Valve spring compressor, magnet', care='Wear eye protection. The spring pushes with about 200 newtons.', src='RM917E 14-34, 14-45')
    s(['retainer', 'valve_spring', 'valve_in', 'valve_ex'], 'Lift off retainer and spring and push the valve out through the combustion chamber.', back='Oil the stem, slide the valve in from below and put spring and retainer on top.', care='Tag every valve with its place.', src='RM917E 14-34, 14-44', apart=True)
    s(['stem_seal_in', 'stem_seal_ex', 'spring_seat'], 'Pull off the stem seals. They stretch over the end of the guide. Then lift out the spring seats.', back='Drop in the spring seats and push on new stem seals: light brown for intake, gray for exhaust.', tool='Needle-nose pliers, seal pusher', src='RM917E 14-34, 14-43', apart=True)
    s('half_moon', 'Push out the half-moon plug.', back='Put sealant in the groove of the half-moon plug and set it flush with the top of the head.', tool='Plastic hammer', src='RM917E 14-34, 14-45')
    s(['screw_plug', 'screw_plug_gasket'], 'Unscrew the two screw plugs and take off their gaskets.', back='Fit the screw plugs with new gaskets.', tool='14 mm hex key, torque wrench', torque=(44, ''), src='RM917E 14-34, 14-46', apart=True)
    s(['guide_in', 'guide_ex'], 'Only if they are worn: warm the head to 80 to 100 °C and drive the guides out toward the camshaft side.', back='Warm the head, drive in new guides until they stand out 11.1 to 11.5 mm (intake) or 8.9 to 9.3 mm (exhaust), then ream them to 5.5 mm.', tool='Guide driver, hammer, reamer', src='RM917E 14-37, 14-38')
    s('stud_in', 'Only if they are damaged: unscrew the studs of the intake side.', back='Screw in the studs of the intake side.', tool='Stud driver', torque=(7.5, ''), src='RM917E 14-43')
    s('stud_ex', 'And those of the exhaust side.', back='Screw in the six studs of the exhaust side.', tool='Stud driver', torque=(20, ''), src='RM917E 14-43')
    s(['plug_tube', *more, 'cam_dowel'], 'Only if they are damaged: pull the spark plug tubes and the sleeves of the bearing caps.', back='Glue in new spark plug tubes until 42.4 to 43.4 mm stand out. Tap in the sleeves until 3 mm stand out' + (', and the breather tube until it is flush.' if own else '.'), tool='Press, wooden block', care='Press the tubes in within 3 minutes of putting on the adhesive.', src='RM917E 14-41, 14-42')
    s(['valve_seat_in', 'valve_seat_ex', 'head'], 'The head is bare. The seat rings stay in it: they are cut, not taken out. Check the underside with a straight edge: no more than 0.05 mm out of true.', back='Clean the head and check it for cracks.', src='RM917E 14-35, 14-39', apart=True)


fill(1)
fill(-1)

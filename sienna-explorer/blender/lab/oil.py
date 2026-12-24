"""Oil pans, baffle, strainer, filter, pressure switch and dipstick. Outlines and bolt places are traced from Toyota's views of the pans from above and below (RM917E 14-9, 14-15), good to about 2 mm. Depths, the lower pan's width and the place of the strainer are measured in Toyota's two sections of the 3.3 liter sister engine (DR012N EG-2), good to about 4 mm.
Every other height below the block is by eye. Crank frame, like core.py."""
from core import *

PX = lambda q: [((658 - v) * .277e-3, (387.6 - (u - 399) * .2718) * 1e-3) for u, v in q]                # points on the view of the upper pan from above, to x and y
QX = lambda q: [(.1700 - (v - 52) * .0002203, .487 - (u - 62) * .0002155) for u, v in q]                    # points on the view of the lower pan
RAIL, LOW, SEAT = -.0700, -.1300, -.0800                      # joints: block to upper pan, upper to lower pan; seats of the bolts in the upper pan
FLOOR = -.0958                                                # floor of the shallow rear half of the upper pan
PLATE = -.0873                                                # underside of the baffle plate where it is bolted down
RIM = PX([(135, 440), (145, 390), (160, 330), (215, 290), (310, 205), (350, 194), (418, 194), (432, 178), (495, 178), (508, 194), (662, 194), (678, 182), (712, 182), (728, 194), (955, 194), (970, 180), (998, 180), (1018, 194), (1370, 194), (1420, 188), (1458, 168), (1540, 157), (1600, 127), (1676, 120), (1676, 72), (1752, 66), (1752, 345), (1778, 362), (1778, 970), (1752, 985),
          (1752, 1250), (1618, 1250), (1616, 1213), (1580, 1185), (1470, 1152), (1440, 1150), (1415, 1135), (1370, 1143), (1318, 1122), (940, 1122), (720, 1122), (690, 1133), (633, 1137), (600, 1122), (505, 1125), (485, 1147), (415, 1147), (395, 1125), (260, 1125), (190, 1075), (130, 990), (116, 950), (122, 680), (111, 650), (126, 615)])
MOUTH = PX([(178, 900), (185, 670), (192, 640), (190, 440), (210, 395), (240, 350), (310, 285), (345, 265), (430, 258), (470, 245), (650, 245), (695, 262), (740, 247), (1510, 250), (1600, 270), (1680, 320), (1722, 385), (1722, 935), (1700, 970), (1640, 1010), (1510, 1072), (1345, 1075), (950, 1075), (680, 1078), (633, 1052), (595, 1075), (470, 1068), (430, 1040), (384, 1032), (345, 1060), (310, 1063), (250, 1035), (195, 965)])
TRAY = PX([(700, 229), (1512, 233), (1608, 254), (1693, 309), (1739, 380), (1739, 940), (1713, 981), (1648, 1025), (1514, 1088), (700, 1092)])
BOWL = PX([(785, 199), (350, 199), (312, 211), (218, 296), (166, 335), (150, 395), (138, 440), (127, 640), (125, 700), (121, 950), (136, 990), (194, 1062), (260, 1120), (940, 1118), (1010, 1110), (995, 850), (880, 500)])
EDGE = QX([(62, 600), (63, 575), (67, 551), (80, 517), (104, 475), (141, 414), (188, 342), (252, 250), (319, 168), (348, 140), (391, 108), (426, 88), (451, 78), (477, 71), (517, 64), (609, 57), (701, 53), (818, 57), (857, 61), (895, 71), (932, 85), (955, 97), (988, 121), (1017, 148), (1044, 178), (1067, 212), (1081, 234), (1104, 281), (1112, 290), (1137, 312), (1143, 322), (1147, 334), (1167, 419), (1194, 510), (1240, 638), (1242, 647), (1241, 677), (1244, 696), (1254, 713), (1274, 740), (1293, 789), (1309, 840), (1320, 895), (1354, 994), (1373, 1052), (1377, 1066), (1379, 1095), (1375, 1136), (1369, 1162), (1360, 1187), (1343, 1223), (1324, 1258), (1287, 1315), (1263, 1348), (1244, 1388), (1237, 1400), (1227, 1410), (1217, 1419), (1180, 1440), (1152, 1449), (1107, 1453), (1046, 1450), (974, 1442), (948, 1443), (890, 1455), (832, 1473), (797, 1479), (773, 1481), (422, 1485), (333, 1484), (303, 1482), (274, 1475), (248, 1462), (226, 1446), (206, 1425), (182, 1389), (141, 1352), (124, 1329), (97, 1280), (86, 1255), (77, 1228), (71, 1201), (67, 1172), (69, 1113), (69, 996), (66, 937), (66, 833)])
HOLLOW = QX([(152, 650), (152, 570), (175, 500), (205, 440), (270, 360), (320, 280), (390, 212), (480, 160), (560, 145), (700, 140), (830, 135), (900, 165), (985, 255), (1010, 330), (1055, 430), (1075, 520), (1110, 600), (1150, 680), (1180, 760), (1195, 840), (1228, 945), (1265, 1010), (1272, 1060), (1262, 1120), (1225, 1200), (1160, 1290), (1130, 1335), (1060, 1348), (830, 1352), (340, 1368), (250, 1325), (200, 1265), (168, 1180), (158, 1100), (158, 900)])
LOWER = QX([(405, 145), (737, 97), (1035, 235), (1156, 543), (1270, 865), (1296, 1213), (953, 1395), (594, 1412), (246, 1373), (112, 1041), (107, 694), (207, 369)])      # fastenings of the lower pan
TIGHT = (0, 2, 11)                                            # these three sit so close to the edge that a socket needs the turned lip open there
LOWER_NUT = (5, 11)                                            # these two are studs with nuts (RM915E 17-15)
SIDE = [(.1338, .0462), (.1212, .1002), (.1078, .1487), (.1207, .2302), (.1101, .3876), (-.1333, .0483), (-.1207, .1020), (-.1078, .1487), (-.1078, .2499), (-.1124, .3900)]
SIDE_NUT = [(.1207, .3082), (-.1207, .3222)]                  # studs in the block
BIG, SMALL = SIDE + [p[:2] for p in PAN_F if p[2] > .007], [p[:2] for p in PAN_F if p[2] < .007] + RET_PAN
IN = [p for p in SIDE + SIDE_NUT + [q[:2] for q in PAN_F] if p[1] > (.27 if p[0] > 0 else .23)]                    # reached through the lower opening; the others sit outside the wall
BOSSED = [p for p in IN if p not in SMALL]                    # the opening runs round these, so that a full boss stays under each head
EARS = PX([(482, 310), (557, 1006)])                          # baffle bolts on arms from the side walls
POSTS = PX([(971, 405), (1423, 410), (1423, 892), (1083, 892)])      # and on posts from the floor
LEGB = [(.0790, -.1480), (-.0720, -.1520)]                    # bolts into the transaxle housing, x and z: measured on Toyota's two face-on views of that housing (RM836U 40-26), where the ten bell places of the block fall within 1.7 mm; good to about 4 mm
smooth = lambda q, r: off(off(off(outline(q), r), -2 * r), r).to_polygons()[0]      # rounds every corner
WALL = smooth([(-.1640, -.0500), (-.1630, -.0700), (-.1560, -.0830), (-.1490, -.0950), (-.1380, -.1100), (-.1180, -.1300), (-.1000, -.1460), (-.0880, -.1560), (-.0800, -.1630), (-.0700, -.1665), (-.0610, -.1630), (-.0540, -.1540), (-.0480, -.1420), (-.0470, -.1050),
        (.0520, -.1050), (.0540, -.1460), (.0610, -.1560), (.0700, -.1615), (.0790, -.1635), (.0870, -.1610), (.0950, -.1550), (.1080, -.1450), (.1260, -.1290), (.1400, -.1130), (.1480, -.1050), (.1600, -.0970), (.1615, -.0760), (.1660, -.0700), (.1660, -.0500)], .0070)      # face on the transaxle with its two legs (RM915E 14-153 and the edge of the housing in RM836U agree to about 5 mm)
DISH = [smooth(q, .0040) for q in ([(-.1360, -.0830), (-.1240, -.0955), (-.1080, -.1150), (-.0920, -.1335), (-.0840, -.1385), (-.0660, -.1395), (-.0595, -.1315), (-.0555, -.1200), (-.0555, -.0880), (-.0600, -.0830)],
        [(.0650, -.0830), (.0605, -.0880), (.0605, -.1200), (.0640, -.1300), (.0710, -.1345), (.0870, -.1350), (.0950, -.1320), (.1100, -.1180), (.1260, -.1000), (.1370, -.0830)])]      # shallow pocket in each leg; Toyota draws the front one


def loft(a, b, za, zb, lo, hi, ga=0., gb=0., floor=None, k=.02):
    """Solid between heights lo and hi whose outline is a (grown by ga) above za and melts into b below zb. floor: (point, normal) of a sloping bottom, met with a round corner."""
    A_, B_ = splate(a, -1, 1, 'xy', 0., ga), splate(b, -1, 1, 'xy', 0., gb)
    n = None if floor is None else np.asarray(floor[1], float) / np.linalg.norm(floor[1])

    def f(p):
        q = np.column_stack([p[:, :2], 0 * p[:, 2]])
        t = np.clip((p[:, 2] - zb) / (za - zb), 0, 1)
        t = t * t * (3 - 2 * t)
        d = np.maximum(A_(q) * t + B_(q) * (1 - t), np.maximum(lo - p[:, 2], p[:, 2] - hi))
        if n is not None:
            e = (p - floor[0]) @ -n
            h = np.maximum(k - np.abs(d - e), 0) / k
            d = np.maximum(d, e) + h * h * k / 4
        return d
    a_, b_ = np.minimum(A_.lo, B_.lo), np.maximum(A_.hi, B_.hi)
    return SD(f, [*a_[:2], lo], [*b_[:2], hi])


# ---- upper pan ----
DOWN = lambda p, z0, z1, r: scyl((p[0], p[1], z0), (p[0], p[1], z1), r)
STAND = []                                                    # round bosses: cast a hair thinner here, and added below as true cylinders


def stand(p, q, r):
    STAND.append((p, q, r))
    return scyl(p, q, r - .0003)


POST = lambda p, z0, z1, r: stand((p[0], p[1], z0), (p[0], p[1], z1), r)
g = [splate(RIM, -.0800, -.0680, 'xy', .0022), splate(TRAY, -.1003, -.0720, 'xy', .0060), loft(BOWL, HOLLOW, -.0860, -.1220, LOW - .002, -.0730, 0, .0045), splate(EDGE, LOW - .002, -.1220, 'xy', .0020)]
g += [POST(p, LOW - .002, -.1130, .0088) for p in LOWER] + [DOWN(p, -.1240, -.0750, .0146) for p in IN]
g += [DOWN(p, -.1090, PLATE + .001, .0063) for p in POSTS] + [DOWN(p, -.1030, PLATE + .001, .0080) for p in EARS]
STAND += [((*p, z0), (*p, z1), r) for q, z0, z1, r in ((POSTS, -.1090, FLOOR - .001, .0066), (POSTS, FLOOR - .001, PLATE + .001, .0060), (EARS, FLOOR - .001, PLATE + .001, .0078)) for p in q]      # above the floor as the hollow leaves them
g += [sbox((np.sign(x) * .1150, y, -.0950), (.0280, .0070, .0120), .002) for x, y in EARS]
g += [splate(WALL, REAR - .002, .0345, 'xz', .0015)]           # wall that bolts to the transaxle
g += [meet(cut(splate(WALL, .0300, .0420, 'xz', .0012), splate(WALL, .0200, .0600, 'xz', 0., -.0050), k=.002), splate(q, -.2, 0, 'xy'), k=.002) for q in ([(-.1210, .0300), (-.1110, .0440), (-.1010, .0440), (-.0890, .0300)], [(.0950, .0300), (.1060, .0440), (.1115, .0440), (.1215, .0300)])]      # deeper along the outer edge of the legs, up to where the socket passes to the bolt above
g += [splate([(.0300, -.0900), (.1000, -.0980), (.1000, -.1030), (.0360, -.1330), (.0300, -.1330)], x - .0055, x + .0055, 'yz', .0025) for x in (.0770, -.0710)]      # a gusset over each bolt (DR012N EG-2)
for a, c in (((-.1262, .1280), (-.0780, .1220)), ((.1150, .1280), (.0640, .1510))):                       # bosses for the braces to the transaxle
    STAND.append(((*a, -.1120), (*a, -.0960), .0100))
    g += [DOWN(a, -.1120, -.0760, .0097), POST(c, -.1120, -.0960, .0100), srod((*a, -.1040), (*c, -.1040), .0032)]
g += [splate([(y, z) for y, z in ((.2600, -.0990), (.2500, -.1260), (.1850, -.1090), (.1760, -.0990))], x - .0017, x + .0017, 'yz', .0012) for x in (-.0879, -.0485, -.0063, .0299, .0671)]      # ribs under the floor
g += [splate([(-.1040, -.0990), (.1040, -.0990), (.1000, -.1085), (-.1000, -.1085)], y - .0017, y + .0017, 'xz', .0012) for y in (.1850, .2130)]
for y, w in ((.3450, .3385), (.4200, .4200)):                 # two bosses for the compressor bracket, on a shelf, each with a rib; the rear rib stands beside its boss to leave room for the lower rear bolt of the compressor
    g += [stand((-.1240, y, -.1080), (-.1610, y, -.1080), .0112), splate([(-.1200, -.0745), (-.1290, -.0745), (-.1590, -.1000), (-.1590, -.1120), (-.1200, -.1200)], w - .0022, w + .0022, 'xz', .0015)]
g += [splate([(-.1590, .3450), (-.1590, .4200), (-.1200, .4200), (-.1200, .3450)], z - .0018, z + .0018, 'xy', .0012) for z in (-.0990, -.1172)]
g += [sbox((x, .4740, -.1200), (.0165, .0300, .0190), .0025) for x in (.0158, -.0630)]                     # two lugs on the front edge
form = join(g, k=.0045)
form = cut(form, *[splate(q, 0, REAR + .0035, 'xz', .0025) for q in DISH], k=.0020)
near = [p for p in SIDE + RET_PAN if p not in IN and abs(p[0]) < .13]
hollow = cut(splate(MOUTH, FLOOR, .0, 'xy', .0050), [DOWN(p, -.2, .01, .0150) for p in near], [DOWN(p, -.2, .01, .0104) for p in BOSSED], [DOWN(p, -.2, PLATE + .001, .0060) for p in POSTS], [DOWN(p, -.1030, PLATE + .001, .0078) for p in EARS], [sbox((np.sign(x) * .1200, y, -.0950), (.0380, .0066, .0120), .002) for x, y in EARS], k=.004)
bowl = cut(loft(BOWL, HOLLOW, -.0860, -.1220, -.2, SEAT, -.0045, 0), [DOWN(p, -.1030, PLATE + .001, .0078) for p in EARS], [sbox((np.sign(x) * .1200, y, -.0950), (.0380, .0066, .0120), .002) for x, y in EARS], k=.004)
form = cut(form, hollow, bowl, k=.0025)
raw = (poured(form, .0019, 21000) + U([cyl(p, q, r, n=48) for p, q, r in STAND])).trim_by_plane([0, 0, -1], -RAIL + .00003).trim_by_plane([0, 1, 0], .0125) - box((0, .4, LOW - .1), (.6, .6, .2)) - box((0, .01, -.1810), (.6, .02, .2)) + U([cyl((x, y, SEAT), (x, y, -.0740), .0102, n=40) for x, y in BOSSED])
raw -= ext(outline(PX([(991, 975), (984, 850), (869, 500), (796, 268), (750, 268), (820, 500), (930, 850), (939, 975)])), -.1010, -.0890, 'xy')      # clean edge where the floor ends
raw -= box((.1300, .01, 0), (.0866, .02, .5)) + box((-.1302, .01, 0), (.0866, .02, .5))
put_ = lambda c, p, d=(0, 0, 1): put(c, xf(p, z=d))
cuts = [cyl((x, y, -.2), (x, y, SEAT), r, n=28) for q, r in ((BIG, .0114), (SIDE_NUT, .0107), (SMALL, .0092)) for x, y in q]
cuts += [cyl((x, y, SEAT - .001), (x, y, -.06), r, n=20) for q, r in ((BIG + SIDE_NUT, .0045), (SMALL, .0034)) for x, y in q]
cuts += [screwhole((x, y, LOW), (0, 0, -1), .006, .0125) for x, y in LOWER] + [screwhole((x, y, PLATE), (0, 0, 1), .006, .0120) for x, y in EARS + POSTS]
cuts += [cyl((x, y, PLATE), (x, y, RAIL), .0125, n=24) for x, y in POSTS + EARS]
cuts += [box((x, .0110, (SEAT - .2) / 2), (.0184, .0276, .2 + SEAT)) for x, y in RET_PAN]
cuts += [screwhole((x, y, -.1120), (0, 0, -1), .010, .0110) for x, y in ((-.1262, .1280), (-.0780, .1220), (.1150, .1280), (.0640, .1510))]
cuts += [screwhole((-.1610, y, -.1080), (-1, 0, 0), .010, .0240) for y in (.3450, .4200)] + [screwhole((x, .4890, -.1200), (0, 1, 0), .008, .0180) for x in (.0158, -.0630)]
SPOT = REAR + .0140                                           # seat of the bolt heads
cuts += [cyl((x, a, z), (x, c, z), r, r_, n=n) for x, z in LEGB for a, c, r, r_, n in ((0, .06, .0055, .0055, 28), (SPOT, .06, .0120, .0120, 40), (REAR - .0002, REAR + .0006, .0063, .0055, 28), (SPOT - .0006, SPOT + .0002, .0055, .0063, 28))]
cuts += [cyl((x, y, RAIL - .0070), (x, y, RAIL + .01), .00205, n=16) for x, y in ((.1431, .0330), (-.1073, .3736))]
pan = (raw - U(cuts)).simplify(3e-5)
skin = [box((0, .25, RAIL + .0046), (.6, .7, .01)), box((0, .4, LOW - .0046), (.6, .5, .01)), box((0, REAR - .0046, 0), (.6, .01, .6))] + [cyl((x, 0, z), (x, .06, z), .0057, n=28) + cyl((x, SPOT - .0003, z), (x, .06, z), .0122, n=40) for x, z in LEGB] + [cyl((x, y, -.2), (x, y, SEAT + .0003), r, n=28) for q, r in ((BIG, .0116), (SIDE_NUT, .0109), (SMALL, .0094)) for x, y in q]
skin += [cyl((-.1606, y, -.1080), (-.17, y, -.1080), .0125, n=20) for y in (.3450, .4200)] + [cyl((x, y, -.1116), (x, y, -.12), .0112, n=20) for x, y in ((-.1262, .1280), (-.0780, .1220), (.1150, .1280), (.0640, .1510))] + [box((x, .4934, -.1200), (.02, .01, .03)) for x in (.0158, -.0630)]
fin, rough = split(pan.simplify(4e-5), U(skin))
asm('oil', 'Oil pans, strainer and filter', 'Oil collects in two pans under the engine. The strainer hands it to the pump, the filter cleans it, the switch warns when there is no pressure and the dipstick shows how much there is.',
    note='Taken off from below, the lower pan first.')
L('oil_pan_1', 'Upper oil pan', 'oil', [(rough, 'alu_rough'), (fin, 'machined')], at=ENG, out=(0, 0, -.1700), book='oil/pan_1', src='der', fn='Aluminum frame that closes the bottom of the block and stiffens the joint with the transaxle. The lower pan hangs on it.',
  note='Seen from above and below, its outline, opening, 17 fastenings, ribs and bosses follow Toyota’s drawings to about 2 mm. The two legs at the rear take the bolts into the transaxle housing (RM915E 14-153). Their plain holes are measured on Toyota’s views of the housing of the Camry’s transaxle (RM836U 40-26), good to about 4 mm, and their outline to about 5 mm. Thickness and gusset of the legs come from a section of the 3.3 liter engine (DR012N EG-2). Size of the holes, the pockets in the legs, height, wall thickness, the slope of the walls and the two ribs beside the bosses of the compressor bracket are by eye.')

# ---- baffle plate: bent sheet, lower between the two bend lines ----
BT = .0016                                                    # sheet
BF = PX([(420, 303), (423, 296), (429, 291), (438, 289), (505, 289), (519, 300), (537, 326), (563, 334), (590, 326), (620, 292), (650, 283), (930, 283), (960, 298), (1010, 362), (1040, 388), (1068, 396), (1100, 390), (1262, 341), (1432, 341), (1446, 352), (1448, 372), (1454, 384), (1456, 432), (1446, 440), (1446, 453), (1410, 457), (1376, 480), (1366, 510), (1366, 588), (1380, 590), (1380, 735), (1364, 738), (1364, 805), (1378, 840), (1396, 853),
         (1444, 853), (1444, 868), (1456, 880), (1456, 905), (1443, 925), (1443, 985), (1150, 987), (1100, 1005), (1062, 1030), (1035, 1036), (985, 1034), (950, 1018), (720, 930), (683, 922), (645, 930), (610, 958), (596, 990), (596, 1026), (470, 1028), (435, 1008), (420, 975)])
ZL, ZH = PLATE - .0062, PLATE                                 # underside of the low middle and of the raised sides

stad = lambda q, r, n=12: CS.batch_boolean([CS.batch_hull([CS.circle(r, 2 * n).translate(a), CS.circle(r, 2 * n).translate(c)]) for a, c in zip(PX(q), PX(q)[1:])], m3.OpType.Add)
P_ = lambda u, v: PX([(u, v)])[0]
holes_ = [CS.circle(.0034, 20).translate(p) for p in EARS + POSTS] + [CS.circle(.0055, 20).translate(P_(1121, 533)), CS.batch_hull([CS.circle(.0212, 32).translate(P_(790, 580)), CS.circle(.0212, 32).translate(P_(842, 580))])]
holes_ += [CS.batch_boolean([stad([(818, 330), (818, 455)], .0084), stad([(748, 463), (818, 456), (888, 463)], .0072)], m3.OpType.Add), CS.batch_boolean([stad([(816, 710), (816, 910)], .0084), stad([(745, 694), (816, 710), (886, 710)], .0072)], m3.OpType.Add)]
RIBS = [[(614, 360), (614, 735), (598, 775), (487, 950)], [(1012, 490), (1012, 985)], [(1256, 385), (1256, 932)]]                       # long pressed ribs
plate_ = off(off(outline(BF), -.0012), .0012) - CS.batch_boolean(holes_, m3.OpType.Add)
ribs_ = [PX(q) for q in RIBS]


def press(v):
    """Bend the flat plate: the sides step up, and each rib stands 3 mm high with sloping flanks."""
    p, d = v[:, :2], np.full(len(v), 1.)
    for q in ribs_:
        for a, c in zip(np.array(q), np.array(q)[1:]):
            t = np.clip((p - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
            d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * (c - a), axis=1))
    ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
    return np.column_stack([p, v[:, 2] + ZL + (ZH - ZL) * ease((np.abs(p[:, 0]) - .0530) / .0055) + .0030 * ease((.0092 - d) / .0040)])


lo_, hi_ = np.array(plate_.bounds()).reshape(2, 2)
gx, gy = [np.linspace(a - .001, c + .001, int((c - a) / .0014)) for a, c in zip(lo_, hi_)]
sheet = CS([[(x, 0.) for x in gx] + [(x, BT) for x in gx[::-1]]]).extrude(gy[-1] - gy[0], len(gy) - 2).warp_batch(lambda v: press(np.column_stack([v[:, 0], gy[-1] - v[:, 2], v[:, 1]])))      # pressed first and then cut out, so that the bends lie in an even net
bf = sheet ^ plate_.extrude(.06).translate([0, 0, ZL - .02])
L('oil_baffle', 'Baffle plate', 'oil', [(bf.simplify(5e-7), 'steel')], at=ENG, out=(0, 0, -.0800), book='oil/baffle', src='der', fn='Keeps the turning crankshaft from whipping up the oil in the pan.', note='Outline, openings, ribs and six bolt places follow Toyota’s view from above. Sheet thickness and the height of its bends are by eye; Toyota’s section of the 3.3 liter engine shows the middle about 5 mm lower.')
L('oil_baffle_bolt', 'Baffle plate bolt', 'oil', [(screwbolt(.006, .0120, n=12), 'steel')], at=[ENG @ xf((x, y, PLATE + BT)) for x, y in EARS + POSTS], out=(0, 0, -.0450), thread=(.006, .001, .0100), fits='oil_pan_1', book='oil/baffle_bolt', src='est', fn='Holds the baffle plate to the upper pan.', note='Six holes are drawn in the plate. Toyota gives no bolt count or size.')

# ---- fastenings of the upper pan ----
L('pan1_bolt', 'Upper pan bolt, 12 mm head', 'oil', [(screwbolt(.008, .0250, n=14), 'dark_steel')], at=[ENG @ xf((x, y, SEAT), z=(0, 0, -1)) for x, y in BIG], out=.2500, thread=(.008, .00125, .0150), src='der', fn='Twelve of them hold the upper pan to the block and the oil pump.', note='Head size, torque and places are Toyota’s. Which ones are large is read from the drawing. Toyota’s views differ by 4 mm on one of them, near the timing end on the right: 110 mm beside the crankshaft from below the block (RM917E 14-62), 114 in the view of the pan (RM917E 14-15). The first is used, so that bolt and block meet. Thread and length by eye.')
L('pan1_bolt_10', 'Upper pan bolt, 10 mm head', 'oil', [(screwbolt(.006, .0210, n=12), 'dark_steel')], at=[ENG @ xf((x, y, SEAT), z=(0, 0, -1)) for x, y in SMALL], out=.2500, thread=(.006, .001, .0110), book='oil/pan1_bolt', src='der', fn='One goes into the oil pump and two into the rear seal retainer.', note='Head size, torque and places are Toyota’s. Thread and length by eye.')
sd_ = lambda d, p, a, b, c: U(thread(d, p, -a, -.0002, 14), turn([(0, -.0004), (d * .43, -.0004), (d * .43, b + p), (0, b + p)], n=16), thread(d, p, math.ceil((a + b) / p - 1e-6) * p - a, c, 14))
L('pan1_stud', 'Upper pan stud', 'oil', [(sd_(.008, .00125, .0150, .0060, .0210), 'steel')], at=[ENG @ xf((x, y, RAIL), z=(0, 0, -1)) for x, y in SIDE_NUT], out=.0500, thread=(.008, .00125, .0150), book='oil/pan1_nut', src='est', fn='Stays in the block and takes a nut.', note='Its place follows from the two nuts Toyota draws. Size by eye.')
L('pan1_nut', 'Upper pan nut', 'oil', [(hexnut(.008, .00125, .012, .0075, n=16), 'dark_steel')], at=[ENG @ xf((x, y, SEAT), z=(0, 0, -1)) for x, y in SIDE_NUT], out=.2500, thread=(.008, .00125, .0070), fits='pan1_stud', src='der', fn='Two flange nuts hold the upper pan at the long sides.', note='Count, places and torque are Toyota’s. Size by eye.')

# ---- strainer ----
UP = unit(V(-.2, 0, 1))                                       # square to the floor of the lower pan, which slopes down toward the front of the car
BELL = V(.0670, .3220, -.1905)                                # middle of its lower rim, 10 mm above that floor (DR012N EG-2)
BL = xf(BELL, z=UP)
BU = lambda h: BELL + UP * h
tb = [(.0572, .4110, RAIL - .0020), (.0572, .4110, -.0880), (.0573, .4080, -.1040), (.0578, .3980, -.1170), (.0592, .3780, -.1255), (.0608, .3480, -.1310), (.0618, .3290, -.1370), BU(.0420), BU(.0300), BU(.0140)]
tube = pipe(tb, .0092, 20, 5) - pipe([V(*tb[0]) + V(0, 0, .004)] + tb + [V(*tb[-1]) - V(0, 0, .004)], .0080, 16, 5)
tube = max(tube.decompose(), key=lambda m: m.volume())
fl = CS.batch_hull([CS.circle(.0140, 40).translate([.0572, .4110])] + [CS.circle(.0072, 24).translate(p) for p in STRAIN])
fl_cut = CS.batch_boolean([CS.circle(.0033, 18).translate(p) for p in STRAIN], m3.OpType.Add)
GS = .0008
flange = (fl - fl_cut - CS.circle(.0080, 32).translate([.0572, .4110])).extrude(.0036).translate([0, 0, RAIL - GS - .0036])
dome = turn([(.0090, .0160), (.0140, .0160), (.0250, .0140), (.0290, .0100), (.0302, .0034), (.0318, .0020), (.0370, .0014), (.0374, .0008), (.0374, 0), (.0368, -.0004), (.0355, -.0004), (.0355, .0002), (.0312, .0006), (.0290, .0020), (.0278, .0092), (.0242, .0126), (.0138, .0146), (.0090, .0146)], n=64)
weld = turn([(.0085, .0156), (.0128, .0156), (.0118, .0172), (.0096, .0190), (.0085, .0190)], n=40)
grid = CS.circle(.0330, 64) - CS.batch_boolean([CS.square([.0031, .0031], True).translate([a * .0043, c * .0043]) for a in range(-7, 8) for c in range(-7, 8) if math.hypot(a, c) * .0043 < .0285], m3.OpType.Add)
mesh = grid.extrude(.0009).translate([0, 0, -.0003])
dome, weld, mesh = (put(m, BL) for m in (dome, weld, mesh))


def strap(pts, w, t=.0022):
    """Bent strip along pts (y, z) with widths w and middles in x."""
    c = [cyl((x - w_ / 2, y, z), (x + w_ / 2, y, z), t / 2, n=12) for (x, y, z), w_ in zip(pts, w)]
    return U([M.batch_hull([a, b]) for a, b in zip(c, c[1:])])


SX, SY, SZ = STRAP
st = strap([(SX, SY - .0080, SZ - .0011), (SX, SY + .0098, SZ - .0011), (SX, SY + .0114, SZ - .0027), (.0235, .2765, -.0790), (.0330, .2800, -.0980), (.0510, .2925, -.1640), (.0532, .2945, -.1715), *[tuple(BU(h) + q - UP * (UP @ q)) for q, h in ((V(-.0086, -.0240, 0), .0149), (V(-.0070, -.0125, 0), .0165))]], (.0150, .0150, .0150, .0150, .0110, .0110, .0130, .0140, .0140)) - cyl((SX, SY, -.09), (SX, SY, -.05), .0033, n=18)
st = st - put(turn([(0, -.01), (.0278, -.01), (.0278, .0092), (.0242, .0126), (.0138, .0146), (.0085, .0146), (.0085, .04), (0, .04)], n=64), BL)
L('oil_strainer', 'Oil strainer', 'oil', [(U(tube, flange, dome, weld, st), 'steel'), (mesh - dome, 'machined')], at=ENG, out=(0, 0, -.2850), book='oil/strainer', src='est', fn='Draws oil from the bottom of the pan through a screen and leads it up to the pump.',
  note='Round bell, bent tube, two-hole flange and tall strap are as Toyota draws them, and the flange sits on the pump’s two traced studs. Place, tilt and width of the bell, the bends of the tube and the way of the strap are measured in Toyota’s sections of the 3.3 liter engine, good to about 4 mm. Wall thickness and screen by eye.')
L('strainer_gasket', 'Strainer gasket', 'oil', [((off(fl, -.0004) - fl_cut - CS.circle(.0084, 32).translate([.0572, .4110])).extrude(GS - .00004).translate([-.0572, -.4110, 0]), 'gasket')], at=ENG @ xf((.0572, .4110, RAIL - GS + .00002)), out=(0, 0, -.2600), src='est', fn='Seals the strainer against the oil pump, so the pump draws oil and no air. Always new.', note='Two bolt holes and a round middle, as Toyota draws it. Thickness by eye.')
L('strainer_nut', 'Strainer nut', 'oil', [(hexnut(.006, .001, .010, .0060, n=14), 'dark_steel')], at=[ENG @ xf((x, y, RAIL - GS - .0036), z=(0, 0, -1)) for x, y in STRAIN], out=.3100, thread=(.006, .001, .0060), src='est', fn='Two nuts hold the strainer to the oil pump.', note='Count and torque are Toyota’s. Size by eye.')
L('strainer_bolt', 'Strainer bolt', 'oil', [(screwbolt(.006, .0130, n=12), 'dark_steel')], at=ENG @ xf((SX, SY, SZ - .0022), z=(0, 0, -1)), out=.3100, thread=(.006, .001, .0105), src='est', fn='Holds the strap of the strainer.', note='Count and torque are Toyota’s. Size by eye; what it screws into is not shown and is taken to be main cap 2, straight above the oval hole in the baffle plate.')

# ---- lower pan: 1.6 mm sheet steel ----
ST, LT = .0016, LOW - .0002                                   # sheet, and the top of its flange on a film of sealant
DEEP = QX([(152, 650), (152, 570), (175, 500), (205, 440), (270, 360), (320, 280), (390, 212), (480, 160), (560, 145), (700, 140), (830, 135), (900, 165), (985, 255), (1012, 330), (1050, 430), (1062, 520), (1062, 640), (1066, 740), (1090, 860), (1180, 1010), (1215, 1090), (1200, 1170), (1130, 1270), (1100, 1335), (1060, 1348), (830, 1352), (340, 1368), (250, 1325), (200, 1265), (168, 1180), (158, 1100), (158, 900)])      # the deep part: all but a shelf toward the transaxle
zf = lambda x: -.1925 - .2 * (.1230 - x)                      # the floor: Toyota's section has it 189 mm below the crankshaft at the rear, 211 in the middle, 230 at the front, each good to 4 mm (DR012N EG-2). Drawn 3.5 mm deeper, so that 4.5 liters stay below the baffle plate
tub = join(loft(HOLLOW, HOLLOW, -.1360, -.2000, -.25, -.1250, -.0006, -.0130, ((0, 0, -.1520), (0, 0, 1)), .010), loft(DEEP, DEEP, -.1450, -.2300, -.27, -.1250, -.0010, -.0080, ((.12, 0, zf(.12)), UP), .028), k=.012)
DD = V(.62, 0, -.785) / np.linalg.norm([.62, .785])           # the drain plug sits in a slanted flat
DP = V(.1390, .3581, -.1715)
tub = cut(tub, sbox(DP + DD * .0250 - np.cross(DD, V(0, 1, 0)) * .0030, (.0560, .0420, .0500), .0040, np.column_stack([V(0, 1, 0), np.cross(DD, V(0, 1, 0)), DD])), k=.007)
def skirt(y, a, z=-.1850):
    """Point 4.6 mm outside the bowl in the cross plane y, seen from its inside at angle a from straight down toward the front of the car."""
    p, d, lo, hi = V(-.0650, y, z), V(-math.sin(a), 0, -math.cos(a)), 0., .1200
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if tub(np.array([p + d * m]))[0] < .0046 else (lo, m)
    return p + d * lo


flute = [stube([(x, y, zf(x) - .0046) for x in (x0, .0400, -.0200)] + [skirt(y, a) for a in np.radians((0, 25, 45, 65, 90))] + [skirt(y, math.pi / 2, z) for z in (-.1650, -.1420)], .0085) for y, x0 in ((.4234, .1120), (.3659, .0850), (.3152, .1200))]
tub = cut(tub, flute, k=.004)
tub = cut(tub, [scyl((x, y, -.27), (x, y, -.12), .0102) for x, y in LOWER], k=.004)                         # room for the heads of the fastenings and the socket
side = lambda f: e.thin(cast(f, h=.0024, tol=.0003), 6000).trim_by_plane([0, 0, -1], -(LT - ST * .5))
bowl_, inner = side(tub), side(grow(tub, -ST))
tub_, hollow_ = bowl_ - inner, inner.slice(LT - .0010)
edge_ = outline(EDGE)
edge_ = off(off(edge_, .0040), -.0040)
lip = ext(edge_ - off(edge_, -ST), LT - .0065, LT - ST + .0002, 'xy') - U([turn([(0, LT - .0070), (.0130, LT - .0070), (.0098, LT - ST), (.0098, LT), (0, LT)], (*LOWER[i], 0), n=48) for i in TIGHT])
fl2 = ext(edge_ - hollow_, LT - ST, LT, 'xy') + lip
q = catmull([V(x, y, 0) for x, y in LOWER], 24, True)
for p in IN:                                                  # the groove goes round the sockets of the upper pan's bolts
    w = q[:, :2] - p
    q[:, :2] = p + w * np.maximum(1, .0163 / np.linalg.norm(w, axis=1))[:, None]
bead = [pipe([(x, y, LT + .0006) for x, y, _ in q[i * 24 + 5:i * 24 + 20]], .0019, 10, smooth=False) for i in range(12)]          # pressed groove for the sealant between the bolts
fl2 = fl2 + U([b.translate([0, 0, -ST]) for b in bead]).trim_by_plane([0, 0, -1], -(LT - .0002)) - U(bead) - U([cyl((x, y, -.2), (x, y, 0), .0034, n=18) for x, y in LOWER])
IN_ = xf(DP - DD * ST, z=-DD)                                 # on the inside of the slanted flat
boss = put(turn([(.0052, -.0006), (.0125, -.0006), (.0125, .0078), (.0117, .0086), (.0052, .0086)], n=36), IN_)
pan2 = tub_ + fl2 + boss - screwhole(DP, DD, .012, .0150) - put(cyl((0, 0, -.004), (0, 0, .0008), .0062, n=28), IN_)
L('oil_pan_2', 'Lower oil pan', 'oil', [(pan2.simplify(3e-5), 'dark_steel')], at=ENG, out=(0, 0, -.3500), book='oil/pan_2', src='der', fn='Pressed steel bowl at the lowest point, with the drain plug in it.', note='Outline, flange, twelve bolt places, floor channels and the place of the drain plug are traced from Toyota’s view from above. Depth, slope and width come from Toyota’s sections of the 3.3 liter engine, good to about 4 mm; there the strainer hangs so close to the transaxle side that the deep part reaches up to 19 mm further that way than the 3.0 liter’s view shows. The edge is turned down all round (RM917E 14-15). At the three fastenings nearest to it the turned lip is left open for the socket; that is by eye, and so are the sheet thickness and the shape of the walls.')
L('pan2_bolt', 'Lower pan bolt', 'oil', [(screwbolt(.006, .0140, n=12), 'dark_steel')], at=[ENG @ xf((x, y, LT - ST), z=(0, 0, -1)) for i, (x, y) in enumerate(LOWER) if i not in LOWER_NUT], out=.4000, thread=(.006, .001, .0120), src='der', fn='Ten of them hold the lower pan.', note='Count, places and torque are Toyota’s. Size by eye.')
L('pan2_stud', 'Lower pan stud', 'oil', [(sd_(.006, .001, .0115, .0022, .0125), 'steel')], at=[ENG @ xf((*LOWER[i], LOW), z=(0, 0, -1)) for i in LOWER_NUT], out=(0, 0, -.2100), thread=(.006, .001, .0115), book='oil/pan2_nut', src='est', fn='Stays in the upper pan and takes a nut. It comes away with that pan.', note='Its place follows from the two nuts Toyota draws. Size by eye.')
L('pan2_nut', 'Lower pan nut', 'oil', [(hexnut(.006, .001, .010, .0060, n=14), 'dark_steel')], at=[ENG @ xf((*LOWER[i], LT - ST), z=(0, 0, -1)) for i in LOWER_NUT], out=.4000, thread=(.006, .001, .0060), fits='pan2_stud', src='der', fn='Two nuts sit at opposite corners of the lower pan.', note='Count, places and torque are Toyota’s. Size by eye.')

# ---- drain plug ----
GD = .0015
dp = thread(.012, .00125, -.0140, -.0014, 22) + turn([(0, -.0140), (.0042, -.0140), (.0050, -.0132), (0, -.0120)], n=22) + turn([(0, -.0015), (.0054, -.0015), (.0054, .0002), (0, .0002)], n=30)
dp += turn([(0, 0), (.0116, 0), (.0121, .0005), (.0121, .0022), (.0112, .0030), (0, .0030)], n=56) + (cyl((0, 0, .0025), (0, 0, .0105), .0140 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0083, 0), (.0083, .0092), (.0070, .0105), (0, .0105)], n=36)) - turn([(0, .0088), (.0040, .0088), (.0046, .0120), (0, .0120)], n=24)
L('drain_plug', 'Drain plug', 'oil', [(dp, 'steel')], at=ENG @ xf(DP + DD * GD, z=DD), via=[.0500], out=DD * .1100 + V(0, 0, -.3500), thread=(.012, .00125, .0100), fits='oil_pan_2', src='est', fn='Lets the old oil out.', note='Hexagon with a wide collar, as Toyota shows; torque is Toyota’s. Sizes by eye.')
L('drain_gasket', 'Drain plug gasket', 'oil', [(washer(.0061, .0112, GD, crush=True, n=48), 'copper')], at=ENG @ xf(DP, z=DD), via=[.0500], out=DD * .0600 + V(0, 0, -.3500), fits='drain_plug', src='est', fn='Soft ring under the plug. Always new.', note='Size and metal by eye.')

# ---- filter and its union: +z points away from the block ----
FILT = V(-.1480, .2230, .0500)                                # middle of the seat on the block
FZ_ = xf(FILT, z=(-1, 0, 0), x=(0, 0, 1))
un = turn([(0, -.0170), (.0090, -.0170), (.0090, -.0012), (.0092, -.0010), (.0092, .0004), (.0090, .0006), (.0090, .0150), (0, .0150)], n=40) + thread(.020, .0015, -.0165, -.0022, 26) + thread(.020, .0015, .0015, .0145, 26) - turn([(0, -.02), (.0068, -.02), (.0068, .02), (0, .02)], n=36)
un -= cyl((0, 0, .0045), (0, 0, .02), .0120 / math.sqrt(3), n=6) + turn([(0, .0142), (.0070, .0142), (.0078, .0160), (0, .0160)], n=36)
L('filter_union', 'Oil filter union', 'oil', [(un, 'steel')], at=ENG @ FZ_, out=.0500, thread=(.020, .0015, .0150), fits='block', src='est', fn='Hollow stud in the block that the filter screws onto. Cleaned oil comes back through it.', note='The 12 mm hexagon inside and the torque are Toyota’s. Thread and length by eye.')
R_ = .0335
flute_ = lambda g: U([cyl((R_ + .0030, 0, .0540), (R_ + .0010, 0, .0800), .0044 + g, .0070 + g, n=16).rotate([0, 0, k * 24]) for k in range(15)])          # flutes for the cap wrench
can = turn([(0, .0004), (.0318, .0004), (.0332, .0010), (R_ + .0014, .0018), (R_ + .0014, .0052), (R_ + .0002, .0062), (R_, .0070), (R_, .0600), (R_ - .0012, .0662), (R_ - .0040, .0705), (.0240, .0732), (.0150, .0740), (0, .0740)], n=96) - flute_(0)
can -= turn([(0, 0), (.0300, 0), (.0300, .0040), (.0325, .0040), (.0325, .0600), (.0313, .0655), (.0286, .0696), (.0235, .0722), (0, .0730)], n=72) - flute_(.0010)
base = turn([(.0100, .0012), (.0112, .0004), (.0150, .0004), (.0210, .0022), (.0248, .0022), (.0252, .0002), (.0304, .0002), (.0304, .0036), (.0100, .0036)], n=72) - U([cyl((.0180, 0, -.01), (.0180, 0, .02), .0023, n=16).rotate([0, 0, k * 45]) for k in range(8)])
base += turn([(.0088, .0020), (.0125, .0012), (.0125, .0125), (.0112, .0130), (.0088, .0130)], n=40)
base -= thread(.020, .0015, -.0020, .0160, 26, inner=True).scale([1.0073, 1.0073, 1]) + turn([(0, -.002), (.0106, -.002), (.0098, .0018), (0, .0018)], n=36)
flap = turn([(.0132, .0034), (.0153, .0034), (.0157, .0042), (.0302, .0046), (.0302, .0054), (.0132, .0050)], n=48)                                        # valve that keeps oil in the filter, seen through the holes
ring_ = turn([(.0258, -.0004), (.0262, -.0010), (.0296, -.0010), (.0300, -.0004), (.0300, .0024), (.0256, .0024)], n=80)
ring_ -= turn([(.0256, .0002), (.0304, .0002), (.0304, .0036), (.0256, .0036)], n=72)
L('oil_filter', 'Oil filter', 'oil', [(can - base, 'blue'), (base, 'machined'), (U(flap, ring_) - base, 'rubber')], at=ENG @ FZ_ @ xf((0, 0, .0002)), out=.1100, thread=(.020, .0015, .0130), fits='filter_union block', book='oil/filter', src='est', fn='Cleans the oil. It is replaced at an oil change, never opened.',
  note='Can with fluted end, eight inlet holes and a rubber ring, as Toyota draws it. The ring is drawn 0.2 mm squeezed against its seat. Its place on the block is traced from Toyota’s side view. Size of the can by eye.')

# ---- pressure switch ----
hx = cyl((0, 0, 0), (0, 0, .0095), .0240 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0128, 0), (.0138, .0010), (.0138, .0085), (.0128, .0095), (0, .0095)], n=48)
sw = hx + thread(.010, .001, -.0100, -.0010, 18) + turn([(0, -.0110), (.0036, -.0110), (.0043, -.0100), (.0043, .0002), (0, .0002)], n=24) - cyl((0, 0, -.02), (0, 0, -.0040), .0012, n=12)
top_ = turn([(0, .0093), (.0112, .0093), (.0112, .0150), (.0096, .0168), (0, .0168)], n=48) + rbox((0, 0, .0230), (.0112, .0140, .0150), .0012, 6) + rbox((.0060, 0, .0240), (.0030, .0050, .0050), .0006, 4) - rbox((0, 0, .0290), (.0084, .0112, .0130), .0008, 6)
pin_ = rbox((0, 0, .0250), (.0008, .0063, .0080), .0003, 4)
L('oil_pressure_switch', 'Oil pressure switch', 'oil', [(sw, 'steel'), (top_ - sw, 'plastic'), (pin_ - top_, 'brass')], at=ENG @ xf((-.0945, FACE, .0715), z=(0, 1, 0), x=(0, 0, 1)), out=.0700, thread=(.010, .001, .0100), fits='block', book='oil/pressure_switch', src='est', fn='Lights the oil lamp when the pressure is too low.',
  note='Hexagon body with one terminal, as Toyota draws it; torque is Toyota’s. RM915E 17-10 shows it screwed in from the timing end, to the left of the crank pulley, but no page says which hole. The place is a judgment: this post has a 10 mm hole, no other use and room for the hexagon. The dashed line on the drawing of the 3.3 liter engine (RM1087E 14-23) leads to it within 10 mm. Measured in perspective, the first drawing points about 30 mm further up and out, at a hole that sits 16 mm above an M10 stud (RM917E 14-61), where the hexagon does not fit. The passage behind it and the sizes are by eye.')

# ---- dipstick and its guide tube ----
GM, GD_ = V(-.1290, .3072, -.0262), V(-.61, 0, .79) / np.linalg.norm([.61, .79])      # mouth of the socket in the block, and the way it points
TOP, TD = V(-.2911, .3295, .2428), V(-.40, -.05, .92) / np.linalg.norm([.40, .05, .92])      # from the engine bay photo (another Sienna with this engine); the loop of the 3.3 liter engine stands 10 mm further back, it too in front of the cover (DR012N EG-2)


def even(p, n):
    """Smooth line through points of any spacing, as n evenly spaced points."""
    p = np.array(p)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    m, s = np.gradient(p, t, axis=0), np.linspace(0, t[-1], n)
    i = np.clip(np.searchsorted(t, s, 'right') - 1, 0, len(t) - 2)
    h = (t[i + 1] - t[i])[:, None]
    u = (s - t[i])[:, None] / h
    return list(p[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + p[i + 1] * u * u * (3 - 2 * u) - m[i + 1] * h * u * u * (1 - u))


way = even([GM - GD_ * .0280, GM - GD_ * .0100, GM + GD_ * .0060, GM + GD_ * .0220, V(-.1590, .3120, .0240), V(-.1765, .3231, .0624), V(-.2060, .3381, .1180), V(-.2249, .3364, .1580), V(-.2387, .3345, .1780), TOP - TD * .0250, TOP - TD * .0100, TOP], 31)
gt = pipe(way, .0049, 16, 2) - pipe([way[0] * 2 - way[1], *way, TOP + TD * .01], .0040, 12, 2)
gt += turn([(.0042, -.0012), (.0072, -.0012), (.0080, .0002), (.0072, .0016), (.0042, .0016)], GM + GD_ * .0016, GD_, 32) + turn([(.0042, -.0100), (.0048, -.0100), (.0066, -.0010), (.0066, 0), (.0042, 0)], TOP, TD, 28)
gb = V(-.1320, .2840, .0380)                                  # tapped boss on the block
bar = [gb + V(-.0011, -.0060, 0), gb + V(-.0011, .0086, 0), V(-.1385, .2988, .0375), V(-.1560, .3125, .0360), V(-.1630, .3190, .0360)]
lug = U([M.batch_hull([cyl(a - V(0, 0, .0060), a + V(0, 0, .0060), .0011, n=12), cyl(c - V(0, 0, .0060), c + V(0, 0, .0060), .0011, n=12)]) for a, c in zip(bar, bar[1:])]) + cyl(gb, gb + V(-.0022, 0, 0), .0085, n=32) - cyl(gb + V(.01, 0, 0), gb - V(.01, 0, 0), .0034, n=18) - pipe(way, .0044, 14, 2)
L('dipstick_guide', 'Dipstick guide tube', 'oil', [(gt, 'steel'), (lug - gt, 'dark_steel')], at=ENG, via=[GD_ * .0600], out=GD_ * .1200, fits='block', book='oil/guide', src='est', fn='Leads the dipstick into the pan.', note='Foot and bolt place are traced from the block. The upper end stands where the engine bay photo, of another Sienna with this engine, shows the yellow loop, in front of the lip of the engine cover, and like in the photo the tube goes under the left edge of the exhaust manifold. There it runs by eye between the manifold and the alternator, about 6 mm from both; in the photo it passes the lip of the manifold just as closely. Toyota does not show the one on the Sienna. The photo also shows what looks like a clip from the tube, just below the loop, to a bolt on the cylinder head; it is not modeled.')
L('guide_oring', 'Guide tube O-ring', 'oil', [(oring(.0059, .0010, n=36), 'rubber')], at=ENG @ xf(GM - GD_ * .0130, z=GD_), out=.0550, fits='dipstick_guide block', flex='dipstick_guide', src='est', fn='Seals the foot of the tube in the block. Always new. It stretches over the end of the tube.', note='Size by eye.')
L('guide_bolt', 'Guide tube bolt', 'oil', [(screwbolt(.006, .0140, n=12), 'dark_steel')], at=ENG @ xf(gb + V(-.0022, 0, 0), z=(-1, 0, 0)), out=.0900, thread=(.006, .001, .0110), fits='block', src='est', fn='Holds the bracket of the guide tube.', note='Torque is Toyota’s; size by eye.')
line = catmull(way, 2)[::-1]
line = [TOP + TD * .0060, *line, GM - GD_ * .1000, GM - GD_ * .1757]
bw = lambda p, r=.00045: cyl(p - V(0, .0026, 0), p + V(0, .0026, 0), r, n=8)
blade = U([M.batch_hull([bw(a), bw(c)]) for a, c in zip(line, line[1:])])
END, FULL = line[-1], .0430                                   # tip, and the full mark above it, at the level of 4.5 liters (see moves)
blade -= U([cyl(END + GD_ * h + V(-.01, s * .0030, -.01), END + GD_ * h + V(.01, s * .0030, .01), .0011, n=12) for h in (FULL - .0200, FULL) for s in (1, -1)])
grip = turn([(0, -.0060), (.0037, -.0060), (.0038, .0004), (.0080, .0006), (.0084, .0020), (.0084, .0070), (.0070, .0090), (.0045, .0130), (0, .0130)], TOP, TD, 28)
u_ = np.cross(TD, V(0, 1, 0))
loop = pipe([TOP + TD * (.0300 - .0190 * math.cos(t)) + V(0, 1, 0) * .0125 * math.sin(t) for t in np.linspace(0, 2 * np.pi, 25)[:-1]], .0036, 12, smooth=False, closed=True)
L('dipstick', 'Dipstick', 'oil', [(blade - grip, 'steel'), (grip + loop, 'yellow')], at=ENG, via=[TD * .0600], out=TD * .2600, flex='dipstick_guide block guide_oring oil_pan_1 oil_baffle', src='pho', fn='Shows how much oil is in the pan: it should wet the blade between the two marks. The springy blade bends as it slides through the tube.', note='The place of the yellow loop is measured in the engine bay photo, of another Sienna with this engine, good to about 10 mm; on the 3.3 liter engine it stands 10 mm further back, there too in front of the engine cover (DR012N EG-2). The upper mark lies where 4.5 liters of oil stand in these pans; its distance to the lower one and the length are by eye.')

step('oil', ['drain_plug', 'drain_gasket'], 'Set a pan underneath, take out the drain plug and let the oil run out.', back='Fit a new gasket and tighten the drain plug.', tool='14 mm socket', torque=(45, ''), src='RM917E 14-9, 14-16')
step('oil', 'dipstick', 'Pull out the dipstick.', back='Push the dipstick back in.', src='RM917E 14-1')
step('oil', 'guide_bolt', 'Undo the bolt of the guide tube.', back='Tighten the bolt of the guide tube.', tool='10 mm socket', torque=(8, ''), src='RM915E 17-14, 17-19')
step('oil', ['dipstick_guide', 'guide_oring'], 'Pull the guide tube out of the block.', back='Put a new O-ring on the tube, oil it and push the tube in.', src='RM915E 17-14, 17-19; RM917E 14-24')
step('oil', 'oil_filter', 'Unscrew the oil filter.', back='Oil the rubber ring of the new filter, turn it by hand until the ring touches, then three quarters of a turn more.', tool='Filter wrench', care='Hot oil runs out.', src='RM917E 14-9; RM915E 17-22')
step('oil', 'filter_union', 'Unscrew the filter union with a hexagon wrench.', back='Tighten the filter union.', tool='12 mm hexagon wrench', torque=(30, ''), src='RM917E 14-9, 14-24')
step('oil', 'oil_pressure_switch', 'Unscrew the oil pressure switch.', back='Put thread adhesive on two or three threads and screw the switch in.', tool='Deep socket', torque=(15, ''), src='RM915E 17-10, 17-11')
step('oil', ['pan2_bolt', 'pan2_nut'], 'Undo the ten bolts and two nuts of the lower pan.', back='Tighten the ten bolts and two nuts.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-9, 14-15')
step('oil', 'oil_pan_2', 'Drive the pan cutter through the sealant and take the lower pan off.', back='Clean both faces, lay a 4 to 5 mm bead of sealant in the groove, inside the bolt holes, and fit the pan within three minutes.', tool='Pan cutter', care='Do not bend the flange.', src='RM917E 14-9, 14-15')
step('oil', ['strainer_bolt', 'strainer_nut'], 'Undo one bolt and two nuts of the strainer.', back='Tighten the bolt and the two nuts.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-9, 14-15')
step('oil', ['oil_strainer', 'strainer_gasket'], 'Lower the strainer out through the opening.', back='Fit the strainer with a new gasket.', src='RM917E 14-9, 14-15')
step('oil', ['pan1_bolt', 'pan1_bolt_10', 'pan1_nut'], 'Loosen the fifteen bolts and two nuts of the upper pan evenly, then take them out.', back='Tighten evenly in several passes: 12 mm heads and nuts 20, 10 mm heads 8 N·m.', tool='10 and 12 mm sockets', torque=(20, '8 for the 10 mm heads'), src='RM917E 14-9, 14-15')
step('oil', ['oil_pan_1', 'pan2_stud'], 'Pry the upper pan loose at the notches and lower it.', back='Clean both faces, lay a 3 to 4 mm bead of sealant and fit the pan within three minutes.', tool='Screwdriver', care='Pry only at the notches, or the sealing face is scratched.', src='RM917E 14-9, 14-15')
step('oil', ['oil_baffle_bolt', 'oil_baffle'], 'Undo the bolts of the baffle plate and take it off its posts.', back='Bolt the baffle plate to the upper pan before the pan goes on.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-10, 14-14')
step('oil', 'pan1_stud', 'Turn the two studs out of the block, only if they are damaged.', back='Turn in the studs.')


mesh_up(__name__, 'oil_pressure_switch')


def moves():
    """Does the oil get where it must? With 4.5 liters in the pans (RM915E 17-22) and the engine leaned back 16 degrees, the oil stays below the baffle plate, the strainer's mouth stays covered, the dipstick shows full and all but a small rest runs out of the drain hole. The way from the screen to the pump, and through filter and union into the block, is open. Returns what is wrong."""
    import block, oil_pump
    bad, one = [], lambda i: U([m for m, _ in kit.geo_of(i)])
    up = V(-math.sin(math.radians(16)), 0, math.cos(math.radians(16)))
    pans = [one('oil_pan_1'), one('oil_pan_2'), side(grow(tub, .0014)) - inner, ext(edge_ - hollow_, LT - .0030, LOW + .0010, 'xy')]      # the sheet a little thicker outward, or the grid of cubes would miss it
    lids = [box((0, .24, RAIL + .0010), (.40, .60, .0060)), cyl(DP - DD * .0060, DP + DD * .0040, .0070, n=24)] + [cyl((x, y, -.15), (x, y, -.06), .0040, n=12) for x, y in LOWER]
    inside = [one('oil_strainer'), one('oil_baffle')]
    room = Space(pans + lids + inside, (-.170, .0050, -.2360), (.175, .4950, RAIL), .0012)
    k, z = room.at(BELL - UP * .004), None
    cell = np.argwhere(room.room == k)[:, ::-1] * room.h + room.lo + room.h / 2
    z = np.sort(cell @ up)
    if len(z) * room.h ** 3 < .0045:
        return ['the pans hold less than 4.5 liters' if k else 'the mouth of the strainer lies in metal']
    level = z[int(.0045 / room.h ** 3)]
    over, rim = min(np.asarray(one('oil_baffle').to_mesh().vert_properties)[:, :3] @ up) - level, level - max((BELL + UP * 0 + np.cross(UP, V(0, 1, 0)) * s * .0355) @ up for s in (1, -1))
    mark = (END + GD_ * FULL) @ up - level
    rest = (z < (DP - DD * .0076) @ up - .0060 * abs(np.cross(up, DD)[1])).sum() * room.h ** 3 * 1000      # Toyota's section, too, has the drain hole a good 20 mm over the floor
    print(f'oil: level {-level * 1000:.0f} mm below the crankshaft, baffle {over * 1000:.1f} mm above it, mouth {rim * 1000:.1f} mm under it, full mark {mark * 1000:+.1f} mm from it, {rest:.2f} liters stay below the drain hole')
    bad += ['4.5 liters of oil reach the baffle plate'] * bool(over < 0) + ['the mouth of the strainer is not covered by 4.5 liters of oil'] * bool(rim < .010)
    bad += [f'the full mark of the dipstick is {mark * 1000:.1f} mm off the level of 4.5 liters'] * bool(abs(mark) > .003)
    bad += [f'{rest:.2f} liters of oil stay below the drain hole'] * bool(rest > .45)
    metal = U([one('oil_strainer') - mesh, put(one('strainer_gasket'), np.linalg.inv(ENG) @ kit.PIECE['strainer_gasket']['at'][0]), U([m for m, _ in kit.geo_of('oil_pump_body')])])
    if (v := (pipe([V(*tb[0]) + V(0, 0, .0080)] + tb + [BELL + UP * .004], .0070, 12, 5) ^ metal).volume()) > 1e-9:
        bad.append(f'the way from the strainer to the pump is blocked by {v * 1e9:.1f} mm3 of metal')
    if (cyl(V(*tb[0]) + V(0, 0, .002), V(*tb[0]) + V(0, 0, .010), .0070) ^ put(oil_pump.passages()[0][1], np.linalg.inv(ENG))).volume() < 5e-7:
        bad.append('the strainer does not reach the inlet of the pump')
    filt = U([put(one(i), np.linalg.inv(FZ_) @ np.linalg.inv(ENG) @ kit.PIECE[i]['at'][0]) for i in ('filter_union', 'oil_filter')]) + put(block.blk, np.linalg.inv(FZ_))
    ways = [('clean oil through the union', cyl((0, 0, -.0200), (0, 0, .0400), .0055, n=20))] + [(f'inlet hole {k + 1} of the filter', put(cyl((.0180, 0, -.0045), (.0180, 0, .0028), .0018, n=12), np.linalg.inv(FZ_) @ np.linalg.inv(ENG) @ kit.PIECE['oil_filter']['at'][0] @ xf(R=rot('z', 45 * k)))) for k in range(8)]
    # behind the holes lies the rubber valve; the oil lifts it
    return bad + [f'{w} is blocked by {v * 1e9:.1f} mm3 of metal' for w, m in ways if (v := (m ^ filt).volume()) > 2e-9]

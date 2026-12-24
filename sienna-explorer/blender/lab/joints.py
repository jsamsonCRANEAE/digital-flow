"""Where the intake side of the heads meets what is bolted to it: the lower manifold (fuel.py) and the water outlet. At the end: where the plenum (intake_upper.py) stands on the lower manifold. Plain numbers and outlines, van coordinates, quick to import. At the very end: the exhaust side of the heads (exhaust.py). Between the two: where the throttle body (throttle.py) stands on the plenum. Registers nothing.

Source. The joint slopes 30 degrees from horizontal (NCF209E EG-64, section A-A). Ports, coolant windows, holes and the edge of the gasket are scaled from the side view of both heads on RM917E 14-43 (A51802, A51803) with the published 105.5 mm between cylinders, good to about 2 mm. Which hole is which, and that all fastenings stand upright, comes from RM915E 14-203 (A52348, P20049).
How high the joint sits and how far from the middle of the V is scaled from Toyota's drawings of the head with the head's own scale: the ports' center line lies 86 mm from the bores toward the V and 64 mm above the deck (inspector's reading, +/-2 mm sideways, +/-4 mm in height, on top of the deck height, which is scaled too).

b is the bank as everywhere (+1 rear, -1 front). e is the distance along the slope from the ports' center line, positive outward and up. y is van y (+ toward the timing belt)."""
import math
import numpy as np
from core import CY, DECK
import shared as _e
from kit import CS, M, m3, rot, xf

XC = float(_e.XC)
SIN, COS = .5, math.sqrt(3) / 2
PS, PT_ = DECK + .064, .086                                                          # center line of the ports: up the bore from the crank, and from the bore toward the V
PX, PZ_ = PS * SIN - PT_ * COS, float(_e.ZC) + PS * COS + PT_ * SIN                 # the same as distance from the middle of the V (.0683) and height (.7603)
FN = lambda b: np.array([-b * SIN, 0, COS])                                         # square to the joint, out of the head
FU = lambda b: np.array([b * COS, 0, SIN])                                          # up the slope
spot = lambda b, y, e=0., h=0.: np.array([XC + b * PX, y, PZ_]) + FU(b) * e + FN(b) * h       # point on the joint, h above it
frame_ = lambda b, y=None: xf(spot(b, MID[b] if y is None else y), z=FN(b), x=FU(b))           # local x = e, local z out of the head; local y = b * (y - MID[b])
MID = {1: CY[3], -1: CY[4]}
loc = lambda b, pts: [(e / 1e3, b * (y / 1e3 - MID[b])) for y, e in pts]            # (y, e) in mm to local meters


def cs(b, pts):
    c = CS([loc(b, pts)])
    return c if c.area() > 0 else CS([loc(b, pts)[::-1]])


_c = lambda x, y, r, n=32: CS.circle(r, n).translate([x, y])
PORT = CS.batch_hull([_c(.0100, 0, .0090), _c(-.0052, .0105, .0140), _c(-.0052, -.0105, .0140)])            # mouth of a port, in (e, y) about its center: 49 wide, 38 high, narrow side up
port = lambda b, n: PORT.translate([0, b * (CY[n] - MID[b])])
WINDOW = {(1, 'timing'): [(344.0, 4.8), (338.4, 4.8), (331.6, -1.8), (322.2, -2.9), (326.5, -31.0), (335.7, -31.0), (339.5, -24.8), (348.0, -20.4)],      # coolant, (y, e) in mm. The timing end belongs to the water outlet,
          (1, 'clutch'): [(-3.9, 7.3), (-21.6, 7.3), (-21.6, -22.3), (-3.9, -22.3)],                                                                   # the transmission end to the passage in the lower manifold
          (-1, 'timing'): [(293.4, 4.9), (318.0, 4.9), (320.9, -19.9), (297.0, -19.9)],
          (-1, 'clutch'): [(-57.6, 7.3), (-41.5, 7.3), (-41.5, -22.3), (-57.6, -22.3)]}
POCKET = {1: [[(234.9, 11.0), (211.8, 11.0), (211.8, -16.0), (223.0, -22.6), (234.9, -22.0)], [(115.5, 9.2), (93.1, 9.2), (93.1, -21.5), (115.5, -21.5)]],      # hollows cast into the head's face between the ports; the gasket covers them
          -1: [[(55.8, 10.8), (78.8, 10.8), (79.8, -14.5), (68.5, -23.4), (58.2, -23.4)], [(175.2, 10.1), (197.5, 10.1), (200.6, -24.1), (178.6, -24.1)]]}
window = lambda b, end, r=.0025: cs(b, WINDOW[b, end]).offset(-r, m3.JoinType.Round, 2., 32).offset(r, m3.JoinType.Round, 2., 32)

# fastenings, all M8 and upright. Keys are Toyota's tightening order. (bank, y, e, kind)
# Places are the mean of the side view and the inspector's reading of the view from above, which agree within 3 mm.
_f = {1: (-1, .0785, -.0280, 'bolt'), 2: (1, .0950, .0252, 'stud'), 3: (-1, .0588, .0252, 'bolt'), 4: (1, .2128, -.0280, 'bolt'), 5: (-1, .1925, .0252, 'bolt'), 6: (1, .0177, -.0280, 'bolt'),
      7: (-1, -.0190, -.0280, 'bolt'), 8: (1, .3021, .0252, 'bolt'), 9: (-1, .2690, -.0280, 'bolt'), 10: (1, -.0385, .0030, 'bolt'), 11: (-1, -.0715, .0005, 'stud')}
_w = {'rear stud': (1, .3254, .0114, 'stud'), 'rear bolt': (1, .3500, -.0362, 'bolt'), 'front stud': (-1, .2843, .0096, 'stud'), 'front bolt': (-1, .3331, -.0227, 'bolt')}
HEADBOLTS = {k: (spot(b, y, e), kind, b) for k, (b, y, e, kind) in _f.items()}      # manifold: point on the joint, 'bolt' or 'stud', bank. The hole goes straight down, about 20 mm deep below its lower lip
OUTLETBOLTS = {k: (spot(b, y, e), kind, b) for k, (b, y, e, kind) in _w.items()}    # water outlet: 2 bolts, 2 studs with nuts
STUD = dict(d=.008, pitch=.00125, length=.049, below=.0185)                         # RM917E 14-43: M8, 49 mm long, 7.5 N·m; how deep it sits is fitted

EDGE = {1: [(352.5, 13.6), (336.1, 14.7), (332.8, 15.8), (319.3, 20.9), (314.8, 25.7), (310.4, 33.4), (302.3, 36.2), (294.5, 33.4), (290.2, 25.7), (286.2, 21.7), (275.6, 27.9), (258.8, 27.9), (244.3, 15.8), (192.8, 15.8), (171.5, 27.9), (153.6, 27.9), (133.4, 15.8), (108.7, 15.8), (104.9, 27.0), (100.0, 33.5), (94.9, 35.0), (89.5, 33.5), (84.9, 27.0), (83.0, 18.0), (65.1, 27.9), (47.1, 27.9), (28.1, 15.8), (-47.5, 15.8), (-47.5, -7.0), (-33.5, -7.0),
            (-33.5, -25.9), (-26.0, -31.6), (3.5, -31.6), (7.9, -36.0), (12.5, -38.5), (19.1, -38.5), (23.6, -36.0), (29.2, -29.0), (197.9, -29.0), (206.2, -37.0), (211.0, -39.0), (218.0, -39.0), (223.0, -37.0), (229.7, -29.0), (311.5, -29.0), (320.4, -39.1), (335.0, -39.1), (344.0, -47.0), (357.0, -47.0), (360.5, -42.0), (360.5, -23.7)],
        -1: [(-83.5, 12.0), (-80.5, 15.5), (-64.7, 16.4), (-5.6, 16.4), (11.1, 27.2), (27.9, 27.2), (43.4, 18.8), (48.2, 18.8), (49.6, 28.0), (54.0, 34.0), (59.4, 35.8), (64.8, 34.0), (69.2, 28.0), (70.9, 16.4), (100.8, 16.4), (117.6, 27.0), (133.1, 27.0), (154.6, 15.9), (182.2, 15.9), (183.6, 28.0), (188.0, 33.5), (193.4, 35.3), (198.8, 33.5), (203.2, 28.0), (204.9, 16.4), (222.8, 27.0), (238.4, 27.0), (256.3, 15.9), (270.0, 15.9), (276.0, 19.5), (291.0, 19.5), (296.0, 14.1), (317.3, 14.1), (325.7, 7.7), (329.3, -5.6),
             (341.3, -5.6), (343.3, -22.7), (339.0, -31.9), (328.1, -31.9), (322.1, -29.0), (285.0, -29.0), (279.5, -35.5), (274.5, -37.0), (269.0, -37.0), (264.0, -35.0), (258.7, -29.0), (93.6, -29.0), (87.0, -36.5), (82.0, -38.7), (75.5, -38.7), (70.5, -36.5), (63.0, -29.0), (-6.8, -29.0), (-12.0, -36.5), (-16.5, -38.7), (-23.5, -38.7), (-28.0, -36.5), (-33.1, -31.5), (-61.9, -31.5), (-68.5, -26.1), (-68.5, -7.5), (-83.5, -7.5)]}
_o = lambda c, d: c.offset(d, m3.JoinType.Round, 2., 32)
edge = lambda b: _o(_o(_o(cs(b, EDGE[b]), -.0030), .0075), -.0045)                             # edge of the gasket, and of the flanges on both sides of it
SPLIT = {1: [(313.2, 60), (313.2, -60)], -1: [(268.6, 60), (286.4, -60)]}           # (y, e) line between the manifold's part of the joint and the water outlet's


def side(b, who):
    """The part of the joint that 'manifold' or 'outlet' covers."""
    (y0, e0), (y1, e1) = SPLIT[b]
    far = 500 if who == 'outlet' else -300
    g = .0006 if who == 'outlet' else 0
    return edge(b) ^ cs(b, [(y0 + g * 1e3, e0), (y1 + g * 1e3, e1), (far, e1), (far, e0)])

# ---- plenum on the lower manifold: scaled from the view from above on RM915E 14-203 (A52348), on the heads' own scale ----------------------------
FZ = .8360                                                                          # top face of the lower manifold: a fit, about 76 mm above the ports, as high as the elbows of the plenum allow under the engine cover. Laid over the three-quarter view on NCF209E EG-64 it comes out at 82 to 100 mm, over the one on RM915E 14-154 at 68 to 80
GT = .0010                                                                          # gasket thickness, here and at the heads
ZIG, TOPR = .0079, .0215                                                            # round openings: how far they stand off the middle line, radius
along = lambda y: .110 + (y - .110) * .958                                         # places along the engine first read with 50.5 mm between openings; the inspector's scale, taken from the heads, gives 48.4 +/-1
TOPY = {n: along(.1440 + .0505 * (3.5 - n)) for n in range(1, 7)}
TOPC = lambda n: np.array([XC + _e.bank_of(n) * ZIG, TOPY[n], 0.])
PLB = [(XC + x, along(y)) for x, y in ((.0275, .3087), (-.0213, .1880), (-.0184, .0895), (.0204, -.0177))]      # fastenings: stud, bolt, bolt, stud
_p = lambda c, r, n=28: CS.circle(r, n).translate([float(c[0]), float(c[1])])


def top_edge(*more):
    """Edge of the joint between plenum and lower manifold. more: extra lobes."""
    c = CS.batch_boolean([_p(TOPC(n), .0272, 36) for n in range(1, 7)] + [CS.batch_hull([_p(p, .0105), _p((XC + (p[0] - XC) * .35, p[1] + (TOPY[1] / 2 + TOPY[6] / 2 - p[1]) * k), .0170)]) for p, k in zip(PLB, (.13, 0, 0, .13))] + list(more), m3.OpType.Add)
    return _o(_o(c, .006), -.006)                                                   # round the inside corners between the lobes

# ---- throttle body on the plenum -----------------------------------------------------------------------------------------------------------------
TURN = 35.                                                                          # degrees the flange faces toward the front of the engine, +/-5. Three readings: 33 to 39 from the gearbox-side view of the body (ACRM033V2 10-9), 35 to 50 from the plenum on NCF209E EG-63, at least 30 from the engine bay photo of another Sienna
THR = xf((.0560, -.1000, .9220), rot('z', -TURN))                                   # middle of the flange face. x along the throttle shaft toward the position sensor, y into the plenum, z up. Good to 15 mm: height from NCF209E EG-63, distance from the end of the plenum from that drawing's long neck, from the photo and from the room the idle valve needs beside the rear valve cover
TCO, TCR = .03325, .0110                                                            # half the distance of the corner holes, corner radius. The gasket's drawing (B02364) gives 1.085 times the big hole of 61.4 mm: 66.5 mm
EAR = (.0120, .0450)                                                                # fifth hole, in an ear on top


def throttle_edge(grow=0.):
    """Edge of the joint between throttle body and plenum, x and z of THR: square with round corners, an ear on top and a lobe below, scaled from the gasket on ACRM033V2 10-9."""
    c = _o(CS([[(a * TCO, e * TCO) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]), TCR)
    c += CS.batch_hull([_p(EAR, .0088), _p((-.0040, .0360), .0070), _p((.0270, .0360), .0070)]) + CS.batch_hull([_p((-.0110, -.0470), .0070), _p((-.0240, -.0380), .0060), _p((.0040, -.0380), .0060)])
    c = _o(_o(c, .003), -.003)
    return _o(c, grow) if grow else c

# ---- exhaust side of the heads: scaled from the two square-on views on NCF209E EG-64, which agree with the gasket drawings on RM915E 14-155 -------------------
# Drawn as you see it standing in front of the flange: X to the right, Y up along the bore, Z out of the head, zero at the middle of the leftmost port (cylinder 5 behind, cylinder 2 in front).
# The pressed flange is the same part on both banks, turned round: the pattern of six studs measured in both views is one and the same, and in RM915E 14-166, RM917E 14-35 and DR012N too, within 2 mm. The ports are NOT evenly spaced.
# No page prints a size, so the scale of the pattern comes from pictures that show studs next to parts of known place. Along the engine, in the crank's frame: RM915E 14-162 puts the front studs 1 and 6 at 216.6 and 85.2, RM915E 14-166 the rear stud 6 at 343 (camera from the cover bolts and the rim), the engine bay photo the front stud 4 at 272. The views of the bare front head on RM917E 14-35, all drawn to one scale, make the outer ports 198 mm apart. With the leftmost port right over its cylinder and 193 mm between the outer ports every stud is met within 4 mm. 211 mm, two bore pitches, missed stud 6 by 20 mm on both banks.
# Distance of the face from the bore: .0905, by eye. Height: Toyota's square-on section through a cylinder (DR012N EG-2, picture 241EG02; the 3.3 liter engine) puts the middle of the port 40 to 45 mm above the deck, measured twice with the bore as the scale, and the face 92 mm from the bore axis; RM917E 14-35 shows 91 mm for the face and 46. Upper studs under the head face: 53 mm on RM915E 14-162 and 14-166, 46 on RM917E 14-35; here 52, which leaves the port 40 mm above the deck.
EXFR = {b: xf(_e.bk(b, .2627, .0905, CY[5 if b > 0 else 2]), np.column_stack([[0, b, 0], _e.A(b), _e.O(b)])) for b in (1, -1)}
EXPORT = (0., .1037, .1931)                                                         # port centers along X
EXR = .0197                                                                         # radius of the ports and of the holes in the gasket
EXSTUD = [(.0812, .0318), (.1263, -.0318), (.1703, -.0318), (.0226, .0318), (-.0226, -.0318), (.2158, .0318)]      # six studs, in Toyota's tightening order (RM915E 14-166)
STUD_EX = dict(d=.010, pitch=.00125, out=.0235)                                     # M10 x 1.25 worked out from the 14 mm socket and 49 N·m; stands about 23.5 mm out of the head. The studs belong to the heads, 20 N·m (RM917E 14-43)
STAYB = dict(p=(-.2410, .1140, .4200), z=(-1, 0, 0), d=.010, pitch=.00125, deep=.020)      # tapped boss on the front wall of the block that takes the bolt of manifold stay No. 2: the boss is in Toyota's left view of the block (RM917E 14-62) and cut in block.py; that the stay goes to this one is by eye
STAYT = dict(p=_e.bk(1, .3224, .1017, .0200), z=_e.O(1), d=.008, pitch=.00125, deep=.014)      # tapped hole for the lower bolt of the plenum stay, on the exhaust side of the rear head. The same section shows it straight above the exhaust flange, 100 mm above the deck, its bolt parallel to the exhaust studs and its seat about 100 mm from the bore axis (all +/-2 mm). Its place along the engine is from RM915E 14-149 (+/-15 mm)

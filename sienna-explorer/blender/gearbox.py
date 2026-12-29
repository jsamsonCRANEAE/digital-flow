"""Four-speed automatic transaxle A541E, engine mounts and the bearing bracket of the right driveshaft, made to fit the finished engine of the bench (blender/lab).

data/engine/in_van.json says where the engine stands; the gearbox's axis is the bench's crankshaft, and its bolts, dowels and starter seat are taken from the bench's block and starter.
Shape: Toyota's repair manual for the Australian Camry of August 2002 with this engine and this gearbox. "40-3" and the like in the notes are its pages; D07436, Q05417 and so on are its pictures. Its chapter 14
(14-138, A60468) draws the outside of another gearbox, with the end cover elsewhere and other bosses on top, so it was not used for the case. RM915E is the manual of the US Camry, whose gearbox is the U140E.
Numbers are marked in the notes: published, scaled from a drawing (good to 2 to 5 mm where a picture is square on, 8 to 10 elsewhere), or by eye.
The differential (DX, DZ) stands 186 mm behind and 80 mm below the crankshaft (scaled from Q05661 and D27652). It ends 20 mm above the wheels' axis, so the driveshafts fall about 3 degrees outward. The driveshafts and the bearing bracket follow these two numbers."""
import json
from pathlib import Path
from shapely.geometry import LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from registry import *
from cast import *
from hardware import turn

POSE = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'engine' / 'in_van.json').read_text())
CRANK = V(*POSE['bench_crank']) + POSE['move']                                       # crankshaft in the van
LEAN = POSE['lean_deg']
JOINT = .0200 - .067 + POSE['move'][1]                                               # face between block and gearbox: REAR in lab/core.py, whose y starts 67 mm toward the driver side
DX, DZ = float(CRANK[0]) + .1864, float(CRANK[2]) - .0797                             # differential
SINK = float(CRANK[2]) - .454                                                        # the mounts and the front frame were drawn for a crankshaft at .454; they follow the engine by this much
SLIP = float(POSE['move'][1]) - .024                                                  # and with the engine 24 mm to the passenger side of where the bench has it; what hangs on it goes sideways by this much

# ---- helpers ----------------------------------------------------------------------------------------------------
disc = lambda r, c=(0, 0), n=24: CS.circle(r, n).translate([float(c[0]), float(c[1])])
grow2 = lambda cs, d, n=16: cs.offset(d, m3.JoinType.Round, 2., n)
merge = lambda a, b: CS.batch_boolean([a, *b], m3.OpType.Add)
fillet = lambda cs, r, n=16: grow2(grow2(cs, r, n), -r, n)      # rounds the inside corners of an outline
soft = lambda cs, r, n=12: grow2(grow2(cs, -r, n), r, n)        # rounds the outside corners
sector = lambda r0, r1, a0, a1, n=3: CS([[(r * math.cos(t), r * math.sin(t)) for r, q in ((r0, (a0, a1)), (r1, (a1, a0))) for t in np.linspace(*q, n)][::-1]])
tile = lambda a, b, c=.002: CS([[(a / 2 - c, -b / 2), (a / 2, -b / 2 + c), (a / 2, b / 2 - c), (a / 2 - c, b / 2), (c - a / 2, b / 2), (-a / 2, b / 2 - c), (-a / 2, c - b / 2), (c - a / 2, -b / 2)]])


def ear(p, c, r, r1=None, n=20):
    """Outline of a lug: from a round pad at p back to a wider root at c."""
    return CS.batch_hull([disc(r, p, n), disc(r1 or r * 1.3, c, n)])


def thin(m, n):
    """The same surface with about n triangles, so flat areas of a casting cost little."""
    import bpy
    v, f = arrays(m)
    if len(f) <= n:
        return m
    me = bpy.data.meshes.new('thin')
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new('d', 'DECIMATE').ratio = n / len(f)
    q = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    q.calc_loop_triangles()
    v, f = np.array([p.co[:] for p in q.vertices]), np.array([t.vertices[:] for t in q.loop_triangles])
    bpy.data.objects.remove(ob)
    for x in (me, q):
        bpy.data.meshes.remove(x)
    return solid(v, f)


def hexhead(p, d, s=.010, shank=.0, stud=0.):
    """Flange bolt or nut that stays on its part. stud > 0 lets the thread stick out of a nut."""
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    out = [cyl(p, p + d * s * .62, s / math.sqrt(3), n=6), cyl(p, p + d * s * .16, s * .82, s * .72, 18)]
    if shank:
        out.append(cyl(p - d * shank, p, s * .30, n=12))
    if stud:
        out.append(cyl(p, p + d * (s * .62 + stud), s * .29, n=12))
    return U(out)


def aim(d, up=None):
    """Frame whose third column is d and first column leans toward up."""
    F = frame(d)
    if up is None:
        return F
    u = np.asarray(up, float) - F[:, 2] * (F[:, 2] @ np.asarray(up, float))
    u /= np.linalg.norm(u)
    return np.column_stack([u, np.cross(F[:, 2], u), F[:, 2]])


def socket(p, d, up=None, w=.020, t=.014, L=.020, pins=2):
    """A plugged-in connector: collar, lock tab, and its wires cut short behind it."""
    F = aim(d, up)
    h = U(ext(tile(t, w), 0, L, 'xy'), ext(tile(t + .003, w + .003), L * .10, L * .42, 'xy'), box((t / 2 + .0018, 0, L * .5), (.0036, w * .42, L * .76)), box((t / 2 + .0034, 0, L * .82), (.0036, w * .5, .0035)))
    q = np.linspace(-1, 1, pins) * w * .5 * (1 - 1 / pins)
    return [(place(h, p, F), 'plastic'), (place(U([cyl((0, y, L * .8), (0, y, L + .004), .0013, n=6) for y in q]), p, F), 'loom')]


# ---- transaxle: frame and helpers --------------------------------------------------------------------------------
# Drawn in the gearbox's own frame: x to the rear, z up with the fluid pan level, zero on the crankshaft; numbers in millimeters. The third number of a point is how far it stands behind the joint
# with the engine, toward the driver side (d). Toyota's square views are drawn like that: the bell from the engine (40-14, D27652), the driver's end (40-20, Q05417), the carrier from behind (40-94, Z12830),
# the pan from below (40-22, C51630), and the section (40-1, D07436). Between them, eight known bolts of the bell give the scale: .432 mm to a dot with 1.6 mm mean error.
TILT = 10.12                                                                          # in the van the gearbox leans back by this; the other 5.68 degrees of the engine's lean lie between the bell's bolts and the pan
WAY = rot('y', TILT)                                                                  # from the gearbox's frame to the van
ORIGIN = V(CRANK[0], JOINT, CRANK[2])
Q = lambda x, z, d: V(x, -d, z) * .001                                                 # point of the gearbox's frame, still level
van = lambda p: WAY @ np.asarray(p, float) + ORIGIN
vanq = lambda x, z, d: van(Q(x, z, d))
GL = math.radians(LEAN - TILT)
of_ = lambda x, z: (1000 * (math.cos(GL) * x + math.sin(GL) * z), 1000 * (math.cos(GL) * z - math.sin(GL) * x))      # from the bench's crank frame (x to the rear bank, z up along the engine, meters)
CK, KS = (0., 0.), (80., -92.)                                                        # crankshaft; counter shaft, from the drive pinion's cap in D27652 and three bolts of the end case that stand 81 mm round it
DF = tuple(float(q) * 1000 for q in (V(DX - ORIGIN[0], 0, DZ - ORIGIN[2]) @ WAY)[[0, 2]])      # differential
mm = lambda q: np.asarray(q, float) * .001
sy = lambda c, d0, d1, r, r1=None, e=1.5: scyl(Q(*c, d0), Q(*c, d1), r * .001, None if r1 is None else r1 * .001, e * .001)      # round bar along the crankshaft, for casting ...
cy = lambda c, d0, d1, r, r1=None, n=32: cyl(Q(*c[:2], d0), Q(*c[:2], d1), r * .001, None if r1 is None else r1 * .001, n)               # ... and for machining
sr = lambda p, q, r, r1=None: srod(Q(*p), Q(*q), r * .001, None if r1 is None else r1 * .001)                                   # rib
sc = lambda p, q, r, r1=None, e=1.5: scyl(Q(*p), Q(*q), r * .001, None if r1 is None else r1 * .001, e * .001)
cl = lambda p, q, r, r1=None, n=20: cyl(Q(*p), Q(*q), r * .001, None if r1 is None else r1 * .001, n)
pl = lambda pts, d0, d1, r=2., g=0.: splate(mm(pts), -d1 * .001, -d0 * .001, 'xz', r * .001, g * .001)      # plate across the crankshaft, outline (x, z)
pz = lambda pts, z0, z1, r=2., g=0.: splate([(x * .001, -d * .001) for x, d in pts], z0 * .001, z1 * .001, 'xy', r * .001, g * .001)      # level plate, outline (x, d)
px = lambda pts, x0, x1, r=2., g=0.: splate([(-d * .001, z * .001) for d, z in pts], x0 * .001, x1 * .001, 'yz', r * .001, g * .001)      # upright plate along the crankshaft, outline (d, z)
ey = lambda cs, d0, d1: ext(cs, -d1 * .001, -d0 * .001, 'xz')                           # flat pieces
ez = lambda cs, z0, z1: ext(cs, z0 * .001, z1 * .001, 'xy')
csz = lambda pts, r=0.: outline([(x * .001, -d * .001) for x, d in pts], r * .001)
jn = lambda *a, k=6.: join(*a, k=k * .001)
cr = lambda a, r, d, c=CK: (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)), d)      # point round a shaft: 0 rearward, 90 up
turned = lambda prof, c=CK, n=64: rev([(r * .001, d * .001) for r, d in prof], Q(*c[:2], 0), (0, -1, 0), n)      # turned part, outline (radius, d)
slug = lambda prof, c=CK, r=1.: slathe([(q * .001, d * .001) for q, d in prof], Q(*c, 0), (0, -1, 0), r * .001)
big = lambda cs: [tuple(p) for p in max(cs.to_polygons(), key=len)]
MM = lambda cs: [(x * 1000, z * 1000) for x, z in big(cs)]
T = lambda pid, name, geo, en, ex=None, **k: P(pid, name, 'Transmission', geo, en=en, ex=V(-.10, -.18, .45) + .55 * np.array(en if ex is None else ex, float), **k)
# Radii inside the gearbox: the section is drawn wider than long. With its own scale along the shaft the brake at the end would lie in the bolts of the end case, so radii are taken at .93 of what it gives


def cog(c, d0, d1, rp, n, bore=10., twist=0., phase=0., inner=False):
    """Gear on a shaft along the crankshaft; rp is the pitch radius, phase the angle of one tooth at d1. inner=True returns the cutter for an internal gear of the same pitch circle."""
    m, q = 2 * rp / n, 2 * math.pi / n
    ra, rf = rp + m * (1.12 if inner else .92), rp - m * (.92 if inner else 1.12)
    cs = CS([[(r * math.cos(phase + q * (i + f)) * .001, r * math.sin(phase + q * (i + f)) * .001) for i in range(n) for r, f in ((rf, -.35), (ra, -.15), (ra, .15), (rf, .35))]])
    if not inner and bore:
        cs -= disc(bore * .001, n=24)
    return cs.extrude((d1 - d0) * .001, 0, twist).transform(np.array([[1, 0, 0, c[0] * .001], [0, 0, 1, -d1 * .001], [0, 1, 0, c[1] * .001]], float))


def mate(p1, r1, n1, th, r2):
    """Phase of a gear (pitch radius r2) that meshes with one whose tooth stands at angle p1, when its centre lies in direction th."""
    return th + math.pi - ((p1 - th) * r1 + math.pi * r1 / n1) / r2


def rollers(c, d0, d1, r0, r1, n=12, cone=0.):
    """Roller bearing: inner race, rollers, outer race. cone tilts the rollers for a tapered one."""
    w, k = d1 - d0, r1 - r0
    race = lambda a, b: cy(c, d0, d1, r0 + k * b, n=28) - cy(c, d0 - 1, d1 + 1, r0 + k * a, n=24)
    return U(race(0, .28), race(.76, 1), [cl(cr(a, r0 + k * .52 + cone, d0 + w * .12, c), cr(a, r0 + k * .52 - cone, d1 - w * .12, c), k * .26, n=7) for a in np.linspace(0, 360, n + 1)[:-1]])


def nutq(p, q, s=10., shank=0., stud=0.):
    """hexhead at a point of the gearbox's frame; q is the way it looks there (x, z, d)"""
    return hexhead(Q(*p), Q(*q), s * .001, shank * .001, stud * .001)


# ---- transaxle: what the engine gives, and outlines read from the drawings ------------------------------------------
BELT = [of_(*p) for p in ((-.0277, .1765), (.0827, .1557), (.1365, .1077), (.1447, .0890), (.1580, -.0590), (-.1617, -.0510), (-.1715, -.0095), (-.1602, .0772))]      # the block's eight bolts (lab/block.py)
DOWEL = [of_(*p) for p in ((-.1685, .0173), (.0488, .1608))]
OWN, BACK = [0, 1, 2, 5, 7], {4: JOINT + .0357}                                       # D27652 marks eight bolts: these five from the gearbox, one from the engine beside the differential, two through the oil pan's legs. 3 and 6 stay empty with this gearbox. BACK: y of the head on the block's flange, in the van
SEAT = 35.5                                                                           # where the five heads sit, behind the joint
LUG = [of_(-.0722, -.1524), of_(.0792, -.1484)]                                       # the two through the oil pan's legs (lab/oil.py)
UC = [of_(-.0222, -.1664), of_(.0399, -.1628)]                                        # screws of the under cover, D27652
SA = of_(-.1704 * math.cos(math.radians(48.1)), .1704 * math.sin(math.radians(48.1)))                                                                        # the starter's pinion shaft and its two eyes (lab/starter.py)
EYES = [of_(-.1138 + r * math.cos(math.radians(a - 9)), .1268 + r * math.sin(math.radians(a - 9))) for r, a in ((.0671, 18.1), (.0552, 206.5))]
SF = 96.3                                                                             # the starter's mounting face
BELL = [(-1, 185), (-12, 188), (-22, 183), (-31, 177), (-63, 177), (-76, 174), (-89, 180), (-104, 182), (-121, 179), (-139, 168), (-150, 155), (-157, 138), (-162, 132), (-159, 125), (-161, 97), (-164, 89), (-164, 69), (-168, 49), (-171, 39), (-178, 31), (-181, 14), (-181, 1), (-176, -14),
        (-178, -34), (-172, -53), (-161, -75), (-149, -79), (-141, -88), (-134, -103), (-132, -122), (-125, -132), (-114, -133), (-98, -148), (-91, -155), (-80, -157), (-62, -163), (-41, -171), (-19, -172), (0, -174), (24, -173), (33, -170), (52, -168), (68, -167), (80, -160), (90, -149), (106, -138), (123, -120),
        (138, -103), (152, -92), (163, -80), (165, -64), (162, -43), (163, -4), (166, 20), (163, 52), (157, 69), (158, 91), (151, 106), (136, 110), (112, 135), (109, 151), (100, 159), (67, 168), (23, 174), (6, 184)]
END = [(-64, 89), (-61, 94), (-55, 96), (-45, 98), (-26, 102), (-4, 102), (19, 100), (28, 100), (37, 94), (55, 83), (72, 67), (86, 54), (93, 48), (95, 31), (91, 19), (97, 9), (97, -4), (96, -9), (108, -10), (114, -20), (115, -30), (126, -39), (142, -40), (153, -47), (152, -57), (144, -64), (146, -84), (149, -90),
       (151, -114), (162, -122), (162, -133), (152, -138), (147, -148), (138, -160), (122, -164), (111, -174), (27, -174), (26, -168), (7, -160), (-4, -161), (-16, -157), (-22, -148), (-24, -133), (-33, -124), (-44, -126), (-55, -120), (-71, -100), (-68, -96), (-70, -80), (-93, -53), (-104, -30), (-109, -5),
       (-110, 21), (-100, 50), (-85, 69)]                                              # end case and the joint it sits on
EB = [(-46.5, 77.8), (25.4, 87.5), (81.4, 45), (104, -20), (144, -50), (153, -127), (110, -166), (40, -164), (-7, -151), (-46, -115), (-81, -48), (-88, 20.5)]      # its twelve bolts: the first four and the last two are 61 mm long, 4 and 5 are 38, the four below 23 (40-20)
EH = [400, 400, 400, 400, 376, 376, 370.5, 370.5, 370.5, 370.5, 400, 400]             # where their heads sit
CARR = [(202, 74), (191, 79), (180, 74), (167, 64), (147, 64), (140, 76), (131, 80), (121, 74), (120, 63), (99, 50), (90, 58), (83, 60), (75, 52), (73, 39), (59, 30), (42, 28), (37, 30), (28, 32), (15, 26), (12, 17), (4, -5), (4, -93), (12, -118), (24, -124), (34, -120), (48, -107), (56, -116), (72, -120), (72, -138), (83, -148),
        (94, -147), (116, -155), (116, -166), (125, -171), (134, -167), (140, -161), (170, -161), (178, -169), (187, -172), (196, -167), (199, -151), (202, -133), (208, -123), (207, -111), (202, -105), (206, -92), (212, -89), (212, -41), (210, -36), (210, 7), (211, 19), (204, 39)]      # carrier, seen from behind: d, z
CB = [(191, 67.7), (131, 68), (85, 49), (28, 19), (24, -111), (83, -136), (126, -160), (187, -160), (200, 17), (197, -121)]      # its ten bolts, d and z
CH = [40, 40, 40, 72, 72, 40, 40, 40, 50, 50]                                         # height of the bosses under their heads: Toyota gives bolts of 65 (six), 100 (3 and 4) and 75 mm (8 and 9)
RB = [(178, 5), (221, 5), (251, -47), (222, -94), (174, -96)]                          # five bolts of the right retainer: four from D27652, the third worked out from Q05645
LB = [cr(a, 64, 0, DF)[:2] for a in (118, 44, -10, -57, -102, 163)]                    # six of the left one, by eye from Q05417 and 40-99
PAN = [(-82, 351), (165, 351), (181, 333), (180, 267), (168, 241), (155, 184), (152, 83), (141, 54), (119, 44), (-131, 43), (-169, 64), (-180, 88), (-179, 189), (-122, 324), (-107, 342)]
PB = [(-87, 337), (-26, 339), (49, 338), (121, 339), (163, 334), (166, 265), (143, 196), (142, 129), (127, 59), (51, 55), (-24, 54), (-102, 54), (-155, 70), (-166, 120), (-166, 181), (-145, 235), (-121, 288)]      # 17 bolts of the fluid pan
WALL = [(-90, 336), (150, 336), (160, 322), (160, 270), (147, 240), (137, 190), (134, 72), (118, 60), (-118, 60), (-140, 78), (-146, 110), (-146, 190), (-130, 250), (-102, 318)]      # side walls over the pan
ZP = -176.                                                                            # the pan's joint
UX, UD, UZ = -92., 140.5, 81.                                                          # upper cover: its corner bolt and its joint; the nine bolts from 40-3, D27895
UB = [(UX + x, UD + d) for x, d in ((0, 0), (53, 2), (121, 2), (162, 1), (162, 53), (90, 61), (56, 100), (6, 122), (1, 84))]
FP = [(-194, 21), (-162, -80), (-140, -84), (-136, 34), (-178, 34)]                    # front mount's pad: its face is the first edge
FN = V(-.953, -.302)                                                                  # and the way that face looks, x and z
FMB = [(-194 + .302 * t, 21 - .953 * t, 18.) for t in (40, 88)]                         # its two threaded holes, by eye: every picture shows the pad edge on. They pass between the bell's bolts
RL = [(299, -19.4, 15.), (299, -82., 15.)]                                            # two square lugs on the carrier, drilled from behind (Z12830): the rear mount's bracket
LM = [(81, -55), (136, -78), (131, -149)]                                             # three bosses on the end case that carry no bolt of its own (Q05417); taken for the left mount's
CTRL, SERVO, UN = (-150, -134, 233), (-150, -100, 171), [(-126, -93, 121), (-150, -124, 138)]      # on the front: control shaft, piston of the 2nd coast brake, two unions of the fluid cooler

# ---- transaxle case ---------------------------------------------------------------------------------------------
eyes_ = merge(ear(mm(EYES[0]), mm(SA), .0125, .0310), [ear(mm(EYES[1]), mm(SA), .0125, .0310)])
lid = fillet(merge(CS.batch_hull([disc(.0085, mm((x, -d))) for x, d in (UB[0], UB[3], UB[4], UB[5])]), [CS.batch_hull([disc(.0085, mm((UB[i][0], -UB[i][1]))) for i in (0, 5, 6, 7, 8)])]), .006, 8)
rh = fillet(merge(disc(.0430, mm(DF), 40), [ear(mm(p), mm(DF), .0100, .0330) for p in RB] + [ear(mm((184, 27)), mm(DF), .0085, .0330)]), .008, 8)       # outline of the right retainer ...
lh = fillet(merge(disc(.0585, mm(DF), 48), [ear(mm(p), mm(DF), .0095, .0400) for p in LB]), .006, 8)                                       # ... and of the left one
DSH = [(0, 22), (57, 22), (60, 36), (76, 62), (78, 104), (92, 118), (92, 140), (0, 140)]              # the shell round the differential, left half and right half alike
tcs = jn(pl(BELL, 0, 11, 2.5), sy(CK, 4, 42, 163.5, 162), sy(CK, 38, 80, 160, 147), sy(CK, 74, 134, 147, 113), sy(CK, 120, 262, 92), sy(CK, 250, 352, 85.5), slug([(0, 3), (46, 3), (46, 30), (34.5, 54), (34.5, 93.3), (0, 93.3)], SA, 3.), k=8.)
tcs = jn(tcs, sbox(Q(-83, -12, 197), (.046, .150, .194), .005), pz(WALL, ZP, -106, 5.), pz([(-103, 130), (75, 130), (75, 270), (-40, 270), (-103, 250)], 40, UZ + 1.5, 3.), sbox(Q(66, 26, 250), (.104, .084, .114), .005), sy(KS, 92, 120, 21), sy(KS, 116, 330, 44), sy(KS, 322, 356, 68), pl(FP, 2, SEAT, 2.), k=8.)
tcs = jn(tcs, pl(END, 346, 359, 2.), pz(PAN, ZP - 1.5, ZP + 9, 1.5), sy(DF, 4, 26, 45, 50), slug(DSH, DF, 3.), sy(DF, 121, 183, 110, e=8.), sy(DF, 178, 216, 63, 60), k=7.)
tcs = jn(tcs, px(CARR, 184, 197.5, 1.5), pl(MM(rh), 2.5, 14, 1.5), pl(MM(lh), 205, 216.5, 1.5), pz(MM(lid.transform(np.array([[1, 0, 0], [0, -1, 0]], float))), UZ - 9, UZ + 1.5, 1.5), pl(MM(eyes_.simplify(2e-4)), 77, SF - 3, 2.), k=5.)
tcs = jn(tcs, [sy(BELT[i], 0, SEAT, 12.5) for i in OWN], sy(BELT[4], 0, 30, 12.), [sy(p, 0, 26, 12.) for p in LUG], [sy(p, 0, 12, 7.5) for p in UC], [sy(p, 325, 358, 9.5) for p in EB], [sc((x, ZP + 1, d), (x, ZP + 13, d), 9.) for x, d in PB],
           [sc((166, z, d), (197, z, d), 10.5) for d, z in CB], [sc((x, UZ - 26, d), (x, UZ - 1, d), 7.) for x, d in UB], k=5.)
# ribs: over the bell, along its front to the pad, round the gear case and behind the differential
tcs = jn(tcs, [sr(cr(a, 160, 12), cr(a, 110, 128), 4.) for a in (32, 47, 62, 77, 92, 108)], [sr((-172, z, 10), (-107, z, 128), 4.) for z in (38, 8, -30)], [sr((-150, -70, 12), (-110, -86, 116), 4.), sr(cr(-124, 160, 12), cr(-124, 140, 74), 4.), sr(cr(-66, 160, 12), cr(-66, 140, 74), 4.)],
           [sy(CK, d - 2.5, d + 2.5, 91.) for d in (290, 318)], [sr(cr(a, 86, 258), cr(a, 93, 350), 3.8) for a in (76, 100, 124, 148, 172, 196)], [sr(cr(a, 60, 24, DF), cr(a, 88, 122, DF), 3.8) for a in (112, 134, 156, 178, 200, 222)],
           [sr((-107, z, 134), (-107, z, 246), 3.) for z in (46, 4)], sr((-107, 76, 190), (-107, -92, 190), 3.4), k=5.)
# fittings of the front and the top
MAST = [(-10, 120, 330), (36, 112, 318), (106, 91, 273)]                                # three tapped bosses that stand up from the case; nothing of this van is known to sit on them
tcs = jn(tcs, sc((-96, *SERVO[1:]), SERVO, 25.), [sc((-96, z, d), (x, z, d), 11.) for x, z, d in UN], sc((-110, *CTRL[1:]), (CTRL[0] + 4, *CTRL[1:]), 17.), sbox(Q(-124, -128, 232), (.052, .086, .044), .005), [sc((x, -168, d), (x, z, d), 20., 19., 6.) for x, d, z in ((-122, 101, -112), (-121, 142, -108), (-118, 200, -110))],
           [sc((x, 50, d), (x, z, d), 9., 8.) for x, z, d in MAST], [sc((174, 50, d), (174, 87, d), 8., 7.) for d in (136, 191)], sc(cr(150, 78, 325), cr(150, 108, 325), 11.), sc((-52, -70, 338), (-84, -98, 338), 10.), k=6.)
tcs = thin(cast(tcs, .0026, .00035), 17000)
bell_in = turned([(0, -20), (157, -20), (157, 36), (151, 41), (142, 52), (139, 78), (131, 94), (119, 101), (119, 112), (107.2, 112), (107.2, 131), (78, 131), (78, 316), (56, 316), (56, 324), (38, 324), (38, 334), (67.5, 334), (67.5, 380), (0, 380)], n=96)
diff_in = turned([(0, -20), (38.2, -20), (38.2, 28), (50, 34), (68.5, 64), (70, 121), (84, 124), (84, 135), (106, 135), (106, 177), (60, 177), (49.2, 186), (49.2, 240), (0, 240)], DF, 72)
tcs = tcs.trim_by_plane([-1, 0, 0], -.1975) ^ box(Q(0, 0, 179.5), (.6, .359, .6))
pan_in, wall_in = grow2(csz(PAN), -.0170, 8), grow2(csz(WALL), -.0060, 8)
tcs -= U(bell_in, diff_in, ez(CS.square((1., 1.), True), -260, ZP), ez(grow2(lid, .0030), UZ, UZ + 25), ey(grow2(rh, .0015), -20, 4), ey(grow2(lh, .0015), 215, 260), turned([(0, 90), (15.2, 90), (15.2, 112), (9.6, 112), (9.6, 126), (13.5, 126), (13.5, 133.6), (30, 133.6), (30, 142), (33, 143), (33, 186), (38.5, 190), (38.5, 322), (63.8, 322), (63.8, 380), (0, 380)], KS, 48), ez(pan_in, -190, -172), ez(wall_in, -175, -157), ez(wall_in ^ csz([(-200, 122), (200, 122), (200, 400), (-200, 400)]), -160, -140.3), ez(wall_in ^ csz([(-200, 122), (30, 122), (30, 400), (-200, 400)]), -145, -113))
FW = np.column_stack([[FN[0], 0, FN[1]], [0, 1, 0], [-FN[1], 0, FN[0]]])               # the pad's frame: out of its face, along the crankshaft, down the face
tcs -= U(ez(grow2(lid, -.0165, 8), 40, 95), cy(SA, -4, 60, 28.5, n=40), cy(SA, 50, SF + 8, 26.4, n=48), cy(SA, 85, SF + 8, 29.8, n=48), cl((-76.5, 106, 98), (-76.5, 106, 140), 10.), ey(grow2(eyes_, .0020), SF, SF + 30), box(Q(*FP[0], 38) + FW @ V(.020, 0, .05), (.040, .080, .20), FW), [cyl(Q(*p) + FW[:, 0] * .010, Q(*p) - FW[:, 0] * .024, .0052, n=16) for p in FMB],
         [cy(BELT[i], -5, 60, 6.5, n=18) for i in [*OWN, 6]], [cy(BELT[i], SEAT, 90, 13., n=24) for i in OWN], cy(BELT[4], -5, 24, 5.1, n=18), [cy(p, -5, 12.5, 5.1, n=18) for p in DOWEL], [cy(p, -5, 20, 4.2, n=18) for p in LUG], [cy(p, -5, 9, 2.5, n=12) for p in UC], [cy(p, 60, SF + 5, 4.2, n=16) for p in EYES],
         [cy(p, 338, 365, 3.4, n=12) for p in EB], [cl((178, z, d), (200, z, d), 4.2, n=12) for d, z in CB], [cy(p, -2, 22, 3.4, n=12) for p in RB if p[0] < 195], [cy(p, 198, 220, 3.4, n=12) for p in LB if p[0] < 192], [cl((x, ZP - 5, d), (x, ZP + 9, d), 2.5, n=10) for x, d in PB], [cl((x, UZ - 16, d), (x, UZ + 5, d), 2.6, n=10) for x, d in UB],
         cl((-104, *SERVO[1:]), (-160, *SERVO[1:]), 20.5, n=40), [cl((-108, z, d), (-160, z, d), 6., n=16) for x, z, d in UN], cl((-100, *CTRL[1:]), (-160, *CTRL[1:]), 6.6, n=20), [cl((x, z - 20, d), (x, z + 5, d), 4.2, n=14) for x, z, d in MAST], cl(cr(150, 80, 325), cr(150, 120, 325), 7., n=20))
tcs = tcs.simplify(5e-5)

# pieces that stay on the case: cover of the 2nd coast brake with its snap ring, control shaft with position switch and lever, two unions, a speed sensor, the lock plate of the throttle cable, a plug for the solenoids' wires
SX, SZ_, SD_ = SERVO
servo = U(cl((SX + 12, SZ_, SD_), (SX + 3.5, SZ_, SD_), 20.3, n=40), cl((SX + 4, SZ_, SD_), (SX + 1, SZ_, SD_), 13., 12., 28)) - U([box(Q(SX + 2.6, SZ_ + z, SD_ + d), (.006, .0085, .0085)) for z, d in ((-5.2, -5.2), (5.2, -5.2), (-5.2, 5.2), (5.2, 5.2))])
circlip = cl((SX + 3.4, SZ_, SD_), (SX + 1.9, SZ_, SD_), 20.4, n=40) - cl((SX + 5, SZ_, SD_), (SX, SZ_, SD_), 16.6, n=32) - box(Q(SX + 2, SZ_ - 19, SD_), (.008, .009, .010))
hx = lambda p, L, s: cl(p, (p[0] - L, *p[1:]), s / math.sqrt(3), n=6)
u1, u2 = [(x, z, d) for x, z, d in UN]
unions = U(hx(u1, 13, 22), cl(u1, (u1[0] - 24, *u1[1:]), 8.4), cl((u1[0] + 12, *u1[1:]), u1, 5.8), cl((u2[0] + 12, *u2[1:]), u2, 5.8), hx(u2, 9, 22), pipe([Q(u2[0] - 7, *u2[1:]), Q(u2[0] - 26, *u2[1:]), Q(u2[0] - 33, u2[1] + 8, u2[2]), Q(u2[0] - 33, u2[1] + 24, u2[2])], .0078, 16, 4), cyl(Q(u2[0] - 33, u2[1] + 20, u2[2]), Q(u2[0] - 33, u2[1] + 33, u2[2]), .0110, n=6), cl((u2[0] - 33, u2[1] + 30, u2[2]), (u2[0] - 33, u2[1] + 43, u2[2]), 7.6))
CX_, CZ_, CD_ = CTRL
shaft_c = U(cl((-90, CZ_, CD_), (CX_ - 27, CZ_, CD_), 6.3, n=20), cl((CX_ - 15.5, CZ_, CD_), (CX_ - 16.7, CZ_, CD_), 12.5, n=24), hx((CX_ - 16.7, CZ_, CD_), 5.5, 17), hx((CX_ - 26, CZ_, CD_), 6, 14), cl((CX_ - 26, CZ_, CD_), (CX_ - 36, CZ_, CD_), 3.9, n=14))
yz = lambda cs, x0, x1: ext(cs, x0 * .001, x1 * .001, 'yz')                            # flat pieces across the car, outline (-d, z)
at_ = lambda d, z: (-(CD_ + d) * .001, (CZ_ + z) * .001)
sw = fillet(merge(disc(.0220, at_(0, 0), 32), [ear(at_(26, 12), at_(0, 0), .0075, .0170, 14), ear(at_(-20, -20), at_(0, 0), .0075, .0170, 14), CS.batch_hull([disc(.0090, at_(-20, 38), 12), disc(.0090, at_(14, 40), 12), disc(.0150, at_(0, 4), 16)])]), .006, 8)
switch = yz(sw, CX_ - 13.5, CX_ - 1) + yz(grow2(sw, -.0045), CX_ - 15, CX_ - 13) - cl((CX_, CZ_, CD_), (CX_ - 30, CZ_, CD_), 6.4, n=20) - U([cl((CX_, z, d), (CX_ - 30, z, d), 3.3, n=12) for d, z in ((CD_ + 26, CZ_ + 12), (CD_ - 20, CZ_ - 20))])
sw_plug = socket(Q(CX_ - 7, CZ_ + 46, CD_ - 3), (-.25, 0, .97), (0, 1, 0), .034, .018, .022, 4)
lever = yz(CS.batch_hull([disc(.0125, at_(0, 0), 28), disc(.0085, at_(20, 13), 16)]), CX_ - 25.5, CX_ - 22) + M.batch_hull([yz(disc(.0085, at_(20, 13), 14), CX_ - 25.5, CX_ - 22), yz(disc(.0085, at_(31, 20), 14), CX_ - 35.5, CX_ - 32)]) + yz(CS.batch_hull([disc(.0085, at_(31, 20), 16), disc(.0085, at_(62, 38), 20)]), CX_ - 35.5, CX_ - 32)
lever -= cl((CX_, CZ_ + 38, CD_ + 62), (CX_ - 60, CZ_ + 38, CD_ + 62), 4.2, n=16) + cl((CX_, CZ_, CD_), (CX_ - 24, CZ_, CD_), 5.0, n=18)
SPD = (cr(150, 104, 325), V(math.cos(math.radians(150)), 0, math.sin(math.radians(150))))      # speed sensor of the overdrive's drum
spd = U(cyl(Q(*SPD[0]), Q(*SPD[0]) + SPD[1] * .020, .0088, n=22), cyl(Q(*SPD[0]) + SPD[1] * .0042, Q(*SPD[0]) + SPD[1] * .0075, .0135, n=24))
lock = U(ez(CS.batch_hull([disc(.0070, mm((-124, -218)), 16), disc(.0055, mm((-124, -232)), 14)]), -106, -103.8), cl((-124, -106, 236), (-124, -84, 236), 5.6), cyl(Q(-124, -92, 236), Q(-124, -88, 236), .0090, n=6))
bits = [(U(servo, unions), 'machined'), (U(circlip, shaft_c, nutq((-124, -103.8, 218), (0, 1, 0), 10), [nutq((CX_ - 13.5, z, d), (-1, 0, 0), 10) for d, z in ((CD_ + 26, CZ_ + 12), (CD_ - 20, CZ_ - 20))]), 'steel'), (switch, 'black'), (lever + lock, 'dark_steel'), (spd, 'black')] + sw_plug + socket(Q(*SPD[0]) + SPD[1] * .020, SPD[1], (0, 1, 0), .016, .013, .018)
bits += [(U(ey(CS.batch_hull([disc(.0145, mm(KS), 32), disc(.0062, mm((58, -99)), 16)]), 109.6, 112), nutq((58, -99, 109.6), (0, 0, -1), 10)), 'machined')]        # cover of the counter shaft's front bearing with its bolt, seen in D27652
bits += [(cl((-108, -122, 262), (-140, -122, 262), 9.0, n=20), 'black')] + socket(Q(-138, -122, 262), (-1, 0, 0), (0, 0, 1), .026, .018, .020, 5)
T('trans_case', 'Transaxle case', [(tcs, 'alu_rough')] + bits, (0, -.34, 0), fn='Houses the converter, the gear sets and the inner half of the differential in one aluminum casting.',
  note='Drawn after Toyota’s book of the A541E. Scaled from square views, good to about 3 mm: the bell with its eight bolts and the starter’s opening (40-14), the joint with the end cover (40-20), the joint with the differential carrier (40-94) and with the fluid pan (40-22). The length, 359 mm from the engine to the end cover, comes from the section (40-1) and is good to 8 mm. Heights, ribs and the fittings on the front follow 40-3 and 40-5, which are drawn at a slant: good to 10 to 15 mm. Toyota marks eight bolts to the engine: five from this side with 64 N·m, one from the engine side with 46, and two through the oil pan’s legs with 37 (14-138). That this van has an A541E is what a Toyota bulletin for 2003 says; other listings say A540E. The code on the van’s plate decides.',
  seats={0: [Q(*BELT[i], SEAT) for i in OWN], 1: [WAY.T @ (V(*(vanq(*BELT[i], 0) * [1, 0, 1])) + [0, y, 0] - ORIGIN) for i, y in BACK.items()], 2: [Q(*p, -14.) for p in LUG]})      # 2: in the pan's legs, 14 mm thick

# under cover (RM915E 14-153): a sheet between the two legs of the engine's oil pan. Three ribs, side edges turned up, a foot with two screws, and a lip under the rim of the bell. The converter's bolts are reached behind it
eng = lambda q: [(x * .001, z * .001) for x, z in (of_(a * .001, b * .001) for a, b in q)]
flat = lambda q, y0, y1: ext(outline(eng(q)), y0, y1, 'xz')
bar = lambda x, z0, z1, w, h: M.batch_hull([cyl(V(p[0], .0020, p[1]), V(p[0], h, p[1]), w, w * .55, 12) for p in eng([(x * 1000, z0 * 1000), (x * 1000, z1 * 1000)])])
foot = tcs.trim_by_plane([0, 1, 0], -.0085).transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]]).project().simplify(2e-4)
foot = CS([max(foot.to_polygons(), key=lambda q: CS([q]).area())])                             # outline of the rim as it is cast, seen along the crankshaft
span = outline(eng([(-37, -149), (47, -149), (53, -156), (53, -200), (-37, -200)]))
uc = flat(((-39, -107), (44, -107), (49, -113), (49, -148), (47, -150.5), (-37, -150.5), (-44, -148), (-44, -113)), .0012, .0026) + ext(grow2(foot, .0010, 8) ^ span, 0, .0014, 'xz') + ext((grow2(foot, .0024, 8) - grow2(foot, .0010, 8)) ^ span, -.0070, .0014, 'xz')
uc += U([bar(x, -.1165, -.1455, .0032, .0058) for x in (-.0215, .0035, .0265)] + [bar(x, -.1155, -.1455, .0022, .0050) for x in (-.0416, .0466)] + [flat(((-33, -108.5), (38, -108.5), (38, -112.5), (-33, -112.5)), .0020, .0040)])
uc -= U([cy(p, -100, 10, 3.3, n=14) for p in UC])
T('bell_cover', 'Bell housing under cover', [(uc.simplify(5e-5), 'dark_steel')], (0, -.10, -.30), fn='Closes the bell housing from below. The bolts of the torque converter are reached through this opening.', note='Toyota calls it the flywheel housing under cover and gives two bolts with 7.8 N·m. Ribs, turned edges and foot follow the picture in RM915E 14-153. Its screws stand where the bell has two small holes in 40-14, good to 2 mm. The size follows the gap between the legs of the oil pan. The lip under the bell and the thickness are by eye.', seats={0: [Q(*p, -1.4) for p in UC]})

# upper cover over the clutches
cov = ez(lid, UZ + .8, UZ + 3.8) + ez(grow2(lid, -.0190, 8), UZ + 3, UZ + 5.4) - U([cl((x, UZ - 5, d), (x, UZ + 20, d), 3.3, n=12) for x, d in UB])
rim_ = lid - grow2(lid, -.0135, 8) - CS.batch_boolean([disc(.0033, mm((x, -d)), 10) for x, d in UB], m3.OpType.Add)
T('trans_upper_cover', 'Transaxle upper cover', [(cov, 'alu_rough'), (ez(rim_, UZ, UZ + .8), 'friction')], (0, -.34, .22), fn='Closes the opening on top of the case.', note='Outline and nine bolts are scaled from Toyota’s slanted view (40-3), good to about 6 mm; where it stands on the case is good to 15. Eight bolts of 9.8 N·m and one of 20 (40-3). Thickness and the raised field are by eye.', seats={0: [Q(x, UZ + 3.8, d) for x, d in UB]})
PARTS['trans_upper_cover']['ways'] = [(0, 0, 1)]

# end case: the round housing of the overdrive's brake over the crankshaft, and a flat lobe over the counter shaft
lobe = [(94, -12), (108, -14), (116, -34), (134, -46), (145, -62), (143, -86), (149, -114), (144, -136), (132, -152), (110, -158), (28, -160), (8, -148), (-12, -146), (-22, -128), (-30, -114), (-48, -110), (-64, -92), (-62, -70), (-50, -40), (60, 0)]
ec = jn(pl(END, 359, 370.5, 2.), sy(CK, 360, 409, 87, 85.5, 4.), sy(CK, 405, 431, 84, 57, 2.), slug([(0, 425), (57, 425), (56, 430.5), (40, 434.5), (20, 437), (0, 438)]), pl(lobe, 360, 385, 5.), k=6.)
ec = jn(ec, [sy(p, 360, h, 9.6) for p, h in zip(EB, EH)], [sy(p, 380, 386, 10.5) for p in LM], sy((-64, -40), 360, 404, 7.), k=4.)
ec = jn(ec, sy(CK, 434, 441, 21, e=2.), [sr(cr(a, 22, 437), cr(a, 47, 433), 3.) for a in (120, 98, 73, 167, 190, 208, 262, 285)], [sr(cr(a, 20, 437), cr(a, 84, 407), 3.4) for a in (62, 144, 226)], sr(cr(8, 22, 437), cr(20, 84, 407), 3.4), k=4.)      # ribs round the hub
ec = jn(ec, sr((24, 4, 434), (74, -33, 401), 6.), sr((74, -33, 401), (92, -44, 382), 6.), sr((92, -44, 382), (116, -58, 380), 6.), sr((30, -20, 432), (-38, -86, 384), 6.), sr((6, -78, 387), (70, -68, 383), 4.5), sr((70, -68, 382), (140, -58, 381), 4.5), sr((20, -80, 386), (26, -128, 384), 4.), sr((44, -118, 384), (96, -72, 385), 4.5), sr((140, -64, 384), (140, -108, 384), 4.), k=4.)      # ... and the lattice of the lobe
pock = [[(28, -86), (78, -78), (34, -112)], [(92, -72), (133, -65), (132, -104)], [(48, -122), (78, -92), (120, -112), (72, -152)], [(-28, -100), (12, -88), (18, -124), (6, -138), (-14, -122)]]
ec = cut(ec, [pl(q, 378, 394, 2., -3.) for q in pock], k=.003)
ec = thin(cast(ec, .0021, .0003), 11000).trim_by_plane([0, -1, 0], .359)
ec -= U(turned([(0, 350), (80.5, 350), (80.5, 403), (76, 405), (56, 426), (26, 429), (26, 433), (0, 433)], n=80), turned([(0, 350), (63.8, 350), (63.8, 370), (26, 371), (26, 373), (0, 373)], KS, 48), [cy(p, 350, 420, 3.4, n=14) for p in EB], [cy(p, h, 430, 9.0, n=20) + (cy(p, h, 430, 11.4, n=20) - cy(CK, 350, 440, 87.4, n=72)) for p, h in zip(EB, EH)], [cy(p, 384.5, 415, 13., n=28) for p in LM], [cy(p, 374, 390, 4.2, n=14) for p in LM])
T('trans_end_case', 'Overdrive end case', [(ec.simplify(5e-5), 'alu_rough')], (0, -1.18, 0), fn='Closes the driver’s end of the gearbox. The overdrive’s brake sits in it, and its lobe covers the counter shaft’s gear.',
  note='Toyota calls it the O/D case. Outline, twelve bolts, ribs and the lattice of the lobe are scaled from the view of the driver’s end (40-20), good to about 4 mm. Six bolts of 61 mm, two of 38 and four of 23, 25 N·m each. It reaches 438 mm behind the engine (section, 40-1, and the side view on 40-20), good to 8 mm. The depth of the lobe is by eye. Three bosses in its lattice carry no bolt in the picture; here they hold the left mount.', seats={0: [Q(*p, h) for p, h in zip(EB, EH)]})

# differential carrier: the rear half of the differential's housing
dc = jn(sy(DF, 4, 26, 45, 50), slug(DSH, DF, 3.), sy(DF, 121, 183, 110, e=8.), sy(DF, 178, 212, 60), k=7.)
dc = jn(dc, px(CARR, 197.5, 208, 1.5), pl(MM(rh), 2.5, 14, 1.5), pl(MM(lh), 203, 216.5, 1.5), k=5.)
dc = jn(dc, sy((279, -54), 4, 34, 10.5), [sc((198, z, d), (197.5 + h, z, d), 10.8) for (d, z), h in zip(CB, CH)], [sbox(Q(283, z, 14), (.032, .028, .0255), .002) for z in (-19.6, -81.4)], sbox(Q(272, -50, 14), (.016, .014, .050), .002), k=4.)
dc = jn(dc, [px([(d0, z - 1.8), (d0, z + 1.8), (d1, z + 1.8), (d1, z - 1.8)], 200, x, 1.2) for z, x, d0, d1 in ((2, 292, 176, 210), (-10, 299, 176, 211), (-22, 303, 176, 211), (-34, 304, 176, 211), (-72, 301, 176, 211), (-88, 295, 176, 211), (-104, 285, 176, 206), (-118, 270, 176, 203))],      # cooling ribs, 40-5 and 40-20
        [px([(26, z - 2.4), (26, z + 2.4), (124, z + 2.4), (124, z - 2.4)], 215, x, 1.5) for z, x in ((-27.5, 286), (-79, 283))], sr((262, -4, 90), (284, -20, 24), 4.), sr((282, -30, 90), (286, -66, 30), 4.), sr((276, -92, 118), (284, -88, 26), 4.), sr((214, 58, 122), (232, 22, 36), 4.), k=4.)
dc = jn(dc, sc((255, -98, 104), (283, -98, 104), 14.), sc((225, -144, 153), (268, -144, 153), 14.), sc((262, 22, 100), (274, 60, 92), 14.), sy((288, -64), 170, 208, 12.5), sc((230, 40, 153), (232, 74, 153), 9.), [sc((180 + s, 60, d), (180 + s, 88, d), 7.) for s, d in ((26, 171),)], k=5.)      # bosses of the plugs, of the speed sensor and of the breather
dc = thin(cast(dc, .0021, .0003), 11000).trim_by_plane([1, 0, 0], .1975)
dc -= U(diff_in, [cl((190, z, d), (290, z, d), 4.6, n=14) for d, z in CB], [cl((197.5 + h, z, d), (330, z, d), 9.6, n=20) for (d, z), h in zip(CB, CH)], [box(Q(329, z, 14), (.060, .040, .040)) for z in (-19.6, -81.4)], [cl((x - 26, z, d), (x + 5, z, d), 5.2, n=16) for x, z, d in RL], [cy(p, -2, 22, 3.4, n=12) for p in RB if p[0] > 200], [cy(p, 198, 220, 3.4, n=12) for p in LB if p[0] > 200], cl((262, 22, 100), (280, 79, 88), 8., n=20))
dc -= U(cy(DF, -20, 4, 85, n=24), cy(DF, 215, 240, 85, n=24))
hexplug = lambda p, q, r=11.: U(cyl(Q(*p), Q(*p) + V(*q) * .0055, r * .001 * 1.18, n=28), cyl(Q(*p) + V(*q) * .005, Q(*p) + V(*q) * .012, r * .001, n=6))
sens = [Q(274, 60, 92), aim(Q(274, 60, 92) - Q(262, 22, 100))[:, 2]]
T('diff_carrier', 'Differential carrier', [(dc.simplify(5e-5), 'alu_rough'), (U(hexplug((283, -98, 104), (1, 0, 0)), hexplug((268, -144, 153), (1, 0, 0)), hexplug((288, -64, 208), (0, -1, 0)), hexplug((206, 88, 171), (0, 0, 1), 6.)), 'machined'), (U(cyl(sens[0] - sens[1] * .004, sens[0] + sens[1] * .018, .0085, n=22), cyl(sens[0], sens[0] + sens[1] * .004, .0130, n=22)), 'black')] + socket(sens[0] + sens[1] * .018, sens[1], (0, 1, 0), .016, .013, .018), (.62, -.16, -.12),
  fn='The rear half of the differential’s housing. With it off, the differential lifts out to the rear.', note='Outline, ten bolts and both plugs in the back are scaled from Toyota’s square view (40-94), good to 1 mm; the joint is upright and runs through the shafts’ axis. Six bolts of 65 mm, two of 100 and two of 75, all 39 N·m. Ribs follow 40-5 and 40-20 by eye. The two square lugs with a hole each are drawn there; that they carry the bracket of the rear mount is judged from their place.', seats={0: [Q(197.5 + h, z, d) for (d, z), h in zip(CB, CH)]})
PARTS['diff_carrier']['ways'] = [(1, 0, 0)]

# the two bearing retainers with the shafts' oil seals
rr = ey(rh, -5.5, 4) + turned([(0, 10), (0, -5), (43, -5), (36.5, -9), (36.5, -16), (0, -16)], DF, 48) + turned([(0, 4), (37.9, 4), (37.9, 10), (0, 10)], DF, 48) - U(turned([(0, -30), (33.5, -30), (33.5, -14), (32, -13.8), (32, -4.5), (27, -4), (27, 20), (0, 20)], DF, 48), [cy(p, -20, 20, 3.4, n=14) for p in RB], box(Q(110.8, -46, -8), (.100, .024, .2)), box(Q(114.8, -76, -10), (.100, .021, .024)))      # flat side beside the bell
seal = lambda d0, d1, q: turned([(q + .2, d0), (32, d0), (32, d1), (q + 1.2, d1), (q, (d0 + d1) / 2)], DF, 48)      # q: radius of the shaft it runs on
T('diff_retainer_r', 'Differential bearing retainer, right', [(rr, 'alu_rough'), (seal(-13.6, -4.7, 20.), 'rubber')], (.10, .24, -.14), fn='Holds the right side bearing of the differential and carries the oil seal of the right driveshaft.', note='Five bolts with 19 N·m; their places are scaled from 40-14, good to 2 mm, and one of them is a stud (40-100). The shape follows the picture there; thickness by eye. The seal’s hole of 40 mm is read from the number sellers list for this van, 90311-40028: in Toyota’s seal numbers the digits after the dash usually give the shaft in mm.', seats={0: [Q(*p, -5.5) for p in RB]})
rl = ey(lh, 215, 224) + turned([(0, 188), (49, 188), (49, 220), (0, 220)], DF, 56) + turned([(0, 222), (46, 222), (39, 227), (37, 234), (0, 234)], DF, 48) - U(turned([(0, 180), (42.2, 180), (42.2, 207), (36, 207), (30, 216), (30, 222.5), (32, 223), (32, 233), (33.5, 233.2), (33.5, 250), (0, 250)], DF, 48), [cy(p, 200, 240, 3.4, n=14) for p in LB])
T('diff_retainer_l', 'Differential bearing retainer, left', [(rl, 'alu_rough'), (seal(223.2, 232.6, 25.), 'rubber')], (.10, -.62, -.14), fn='Holds the left side bearing of the differential and carries the oil seal of the left driveshaft. Shims behind the bearing on the other side set the preload.', note='Six bolts with 19 N·m (40-5). Their places and the plate are by eye from 40-20 and 40-99. The seal’s hole of 50 mm is read from the number sellers list for this van, 90311-50029: in Toyota’s seal numbers the digits after the dash usually give the shaft in mm.', seats={0: [Q(*p, 224) for p in LB]})

# ---- fluid pan, valve body ----------------------------------------------------------------------------------------
def tray(cs, levels):
    """Pressed tray: the outline pulled in by a distance at each height, from the open edge down to the floor. levels = [(height, inset), ...]"""
    p = max((np.array(q) for q in cs.to_polygons()), key=len)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.column_stack([-t[:, 1], t[:, 0]]) / np.linalg.norm(t, axis=1)[:, None]
    k = len(p)
    v = np.vstack([np.column_stack([p + n * d, np.full(k, z)]) for z, d in levels])
    cap = np.asarray(m3.triangulate([p + n * levels[-1][1]]))
    f = [g for i in range(len(levels) - 1) for j in range(k) for a, b, c, d in [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)] for g in ((a, c, b), (a, d, c))]
    top = np.asarray(m3.triangulate([p + n * levels[0][1]]))
    return solid(v, np.vstack([f, top, cap[:, ::-1] + (len(levels) - 1) * k]))


# steel pan: flange with 17 bolts, a floor 26 mm down with ten pressed ribs, and a sump that is raised round the drain plug (40-22, C51630)
prim = soft(csz(PAN), .012, 8)
inn = soft(grow2(csz([(-91, 328), (147, 328), (163, 317), (162, 276), (138, 208), (133, 82), (121, 66), (93, 63), (-129, 59), (-157, 80), (-160, 165), (-141, 222), (-112, 293)]), .0010, 8), .008, 8)
zp = lambda z: (ZP + z) * .001
tray_ = lambda e, z: tray(inn, [(z, e), (zp(-3) + e, e), (zp(-5), e + .0010), (zp(-21) + e, .0040 + e), (zp(-24) + e, .0062 + e), (zp(-25.8) + e, .0105 + e)])
tp = ez(prim, ZP - 2.4, ZP - .8) + tray_(0, zp(-.8)) - tray_(.0016, zp(1))
sump = csz([(21, 50), (28, 109), (36, 116), (64, 116), (71, 110), (93, 50)], 6.) ^ grow2(inn, -.0062)
tp = tp - ez(sump, ZP - 40, ZP - 20) + ez(sump, ZP - 20, ZP - 18.4)
tp += ez(sump, ZP - 25.6, ZP - 18.4) - ez(grow2(sump, -.0016), ZP - 30, ZP - 10) - ez(csz([(0, 0), (100, 0), (100, 64), (0, 64)]), ZP - 40, ZP)
RIBS = [((-92, 305), (-60, 306)), ((-114, 258), (-74, 260)), ((-138, 203), (-88, 205)), ((-77, 78), (-20, 79)), ((47, 287), (142, 290)), ((46, 253), (138, 256)), ((76, 210), (123, 212)), ((79, 174), (124, 176)), ((80, 147), (120, 149)), ((91, 122), (118, 123))]
tp += U([M.batch_hull([ball(Q(x, ZP - 25., d), .0034, 8) for x, d in q]) for q in RIBS])
hol = [cl((x, ZP - 5, d), (x, ZP + 5, d), 3.4, n=12) for x, d in PB]
tp -= U(hol, cl((53, ZP - 30, 94), (53, ZP - 10, 94), 6., n=20))
gask = ez(prim - grow2(prim, -.0135, 8), ZP - .8, ZP) - U(hol)
drain = U(cl((53, ZP - 18, 94), (53, ZP - 22, 94), 11., n=28), cl((53, ZP - 21, 94), (53, ZP - 28, 94), 8.2, n=6), cl((53, ZP - 20, 94), (53, ZP - 8, 94), 5.9, n=20))
mags = U([cl((x, ZP - 23.4, d), (x, ZP - 17, d), 9.5, n=20) for x, d in ((-92, 130), (-60, 285), (60, 200))])
T('trans_pan', 'Transmission fluid pan', [(tp, 'dark_steel'), (gask, 'friction'), (drain, 'steel'), (mags, 'iron')], (0, -.34, -.36), fn='Closes the gearbox from below. The fluid drains here.', note='Outline, 17 bolts, ribs and the raised place round the drain plug are scaled from Toyota’s square view from below (40-22), good to 2 mm. 4.9 N·m for the bolts. Three magnets (40-22), placed by eye. The depth, 26 mm, comes from 40-14.', seats={0: [Q(x, ZP - 2.4, d) for x, d in PB]})
PARTS['trans_pan']['ways'] = [(0, 0, -1)]

# valve body: two cast halves on a separator plate, spool bores across it, solenoids at the converter end, and the strainer below
VX, VY, VS = -.014, -.216, np.array([[1.05, 0, 0], [0, .95, 0]])
halves = [[(-.075, -.100), (.030, -.100), (.036, -.088), (.075, -.088), (.075, .030), (.060, .046), (.060, .084), (-.052, .084), (-.058, .070), (-.075, .066)], [(-.079, -.103), (.074, -.103), (.079, -.092), (.079, .040), (.064, .056), (.064, .078), (-.079, .078)]]
on_v = lambda cs: cs.transform(VS).translate((VX, VY))
pv = lambda x, y, z: V(VX + 1.05 * x, VY + .95 * y, z - .4895)
run = lambda *g, w=.0032: on_v(CS([list(orient(q).exterior.coords)[:-1] for q in (lambda u: u.geoms if hasattr(u, 'geoms') else [u])(unary_union([LineString(x).buffer(w, 2) for x in g]))]))
vz = lambda cs, a, b: ext(cs, a - .4895, b - .4895, 'xy')
vseat = [(-.066, -.090), (-.020, -.090), (.026, -.090), (.066, -.076), (.066, -.020), (.066, .022), (.050, .074), (-.004, .074), (-.066, .014), (-.066, -.040)]
bores = [(-.062, .0068), (-.036, .0074), (-.010, .0062), (.014, .0078), (.040, .0066)]
low = vz(soft(on_v(CS([halves[0]])), .005, 10), .3115, .3270) + U([cyl(pv(-.071, y, .3150), pv(.071, y, .3150), r, n=14) for y, r in bores], [cyl(pv(x, y, .3085), pv(x, y, .319), .0072, .0085, 10) for x, y in vseat])
low -= vz(run([(-.058, -.049), (.020, -.049), (.020, -.055)], [(.036, -.049), (.058, -.049)], [(-.050, -.023), (-.010, -.023)], [(.008, -.023), (.050, -.023)], [(-.056, .002), (-.030, .002)], [(-.014, .002), (.034, .002)], [(-.044, .027), (.044, .027)], [(-.040, .056), (.030, .056)], [(-.046, -.078), (-.046, -.091)], [(.004, -.078), (.004, -.088)]), .3090, .3175) + U([cyl(pv(x, y, .30), pv(x, y, .32), .0034, n=8) for x, y in vseat])
upp = vz(soft(on_v(CS([halves[1]])), .005, 10), .3286, .3480) - vz(run([(-.060, -.070), (-.020, -.070), (-.020, -.030), (.030, -.030)], [(.050, -.070), (.010, -.070), (.010, -.050)], [(-.060, -.020), (-.060, .050), (-.020, .050)], [(.050, -.010), (.050, .040), (.010, .040), (.010, .000), (-.030, .000)]), .342, .36)
plugs = U([cyl(pv(s * .0705, y, .3150), pv(s * .0728, y, .3150), r * .62, n=10) for y, r in bores for s in (-1, 1)], vz(soft(on_v(CS([halves[1]])), .004, 8), .3270, .3286))
sols = [pv(-.048 + i * .030, .082, .3165 + .004 * (i % 2)) for i in range(4)]
sol = U([cyl(q, q + [0, .0250, 0], .0088, n=16) for q in sols], [box(q + [0, .0030, .0070], (.012, .003, .010)) for q in sols])
caps_ = U([cyl(q + [0, .0245, 0], q + [0, .0285, 0], .0094, n=16) for q in sols], [box(q + [0, .0225, -.0090], (.0085, .0100, .0060)) for q in sols])
wires = U([pipe([q + [0, .0180, -.0110], q + [.008, .010, -.0125], pv(.052, .090, .3090 + .0012 * i), pv(.070, .060 - .004 * i, .3095), pv(.0730, .046 - .003 * i, .3190)], .0011, 4, 3) for i, q in enumerate(sols)])
STR = soft(csz([(-96, 168), (-10, 168), (6, 190), (6, 262), (-16, 280), (-84, 280), (-100, 258)]), .010, 8)
strainer = U(ez(STR, ZP - 7, ZP - 5), ez(grow2(STR, -.004), ZP - 14, ZP - 6), ez(grow2(STR, -.016), ZP - 19, ZP - 13)) - ez(grow2(STR, -.030), ZP - 25, ZP - 17.4)
T('valve_body', 'Valve body', [(U(low, upp), 'alu'), (U(plugs, strainer), 'steel'), (sol, 'dark_steel'), (caps_, 'black'), (wires, 'loom')], (0, -.34, -.24), fn='Hydraulic brain. Solenoids steer fluid to the right clutch. The flat strainer below it cleans the fluid.', note='Passages are drawn after valve bodies of this type, not traced from this one. The strainer’s place follows 40-4 by eye.', seats={0: [tuple(pv(x, y, .3085)) for x, y in vseat]})
PARTS['valve_body']['ways'] = [(0, 0, -1)]

# ---- inside, from the section (40-1, D07436) ------------------------------------------------------------------------
# torque converter: two pressed shells welded at the rim, six drive lugs in front, pump drive hub behind. The lugs touch the pads of the bench's flex plate
turnc = [60 * i - math.degrees(GL) for i in range(6)]                                  # where those pads stand with cylinder 1 at the top
lugs = [cr(a, 114.3, 20) for a in turnc]
tcv = turned([(0, 16.5), (15, 16.5), (16, 17.5), (17, 33), (55, 35), (60, 38), (111, 38), (121, 41), (127, 49), (128, 58), (128, 63), (129.6, 64.2), (129.6, 66.8), (127, 68), (126, 75), (120, 84), (108, 91), (90, 94.5), (70, 95), (52, 92), (38, 91.5), (30, 95), (19.03, 97), (19.03, 128.6), (18, 129.6), (0, 129.6)], n=80)
tcv += U([M.batch_hull([sy_, bx_]) for sy_, bx_ in ((cy(p, 20, 26, 10.5, n=20), box(Q(*cr(a, 107, 40)), (.016, .006, .028), rot('y', -a))) for p, a in zip(lugs, turnc))]) - U([cy(p, 15, 33, 4.2, n=14) for p in lugs])
tcv += U([box(Q(*cr(a, 128.6, 52)), (.0032, .016, .018), rot('y', -a)) for a in (69, 77, 249)])                                    # balance weights
tcv -= U(cy(CK, 60, 140, 16.6, n=32), [box(Q(*cr(a, 18, 127)), (.012, .0076, .0085), rot('y', -a)) for a in (0, 180)])            # two slots drive the pump
T('torque_converter', 'Torque converter', [(tcv, 'steel'), (turned([(19.05, 99), (19.6, 99), (19.6, 122), (19.05, 122)], n=40), 'machined')], (0, .62, 0), tag=dict(anim='crank', c=[0, 0, 0]), fn='A fluid coupling. It lets the engine idle while the van stands still and multiplies torque from rest.',
  note='Its six lugs stand on the pads of the flex plate, on the 9.0 inch circle that sellers list. Toyota gives 41 N·m for the bolts and puts a green one in first (RM915E 14-170). Hub 38 mm wide and 109.6 mm from the lugs to its end. Depth and shape of the shells by eye.', seats={0: [Q(*p) for p in lugs]})
PARTS['torque_converter']['ways'] = [(0, 1, 0)]

# fluid pump: cast body with an oil seal in front, cover with the fixed shaft for the converter's stator behind
PUMP = [(32, 87), (-63, 74), (95, 15), (-92, -15), (80, -45), (15, -90), (-31, -89)]
pb = turned([(20, 113), (34, 113), (36, 115), (36, 118), (104, 118), (106.8, 119.5), (106.8, 130.6), (77.4, 130.6), (77.4, 145), (72, 146.5), (37, 146.5), (37, 160), (22, 160), (22, 125), (20, 125)], n=80)
pb += U([cy(p, 116.5, 119, 8.6, n=18) for p in PUMP], [cl(cr(a, 34, 119), cr(a, 100, 119), 2.4, n=8) for a in range(9, 360, 45)])
pb -= U([cy(p, 112, 118, 7.4, n=18) for p in PUMP], [cy(p, 112, 134, 3.3, n=12) for p in PUMP], turned([(105, 123.5), (108, 123.5), (108, 127.5), (105, 127.5)], n=64), [turned([(35.2, d), (38, d), (38, d + 2.2), (35.2, d + 2.2)], n=48) for d in (149, 154)], turned([(75.6, 134), (78, 134), (78, 137), (75.6, 137)], n=64))
oring = turned([(104.9, 123.7), (107.15, 123.7), (107.15, 127.3), (104.9, 127.3)], n=64)
pumpseal = turned([(19.7, 114), (31, 113), (31, 108.6), (24, 108.6), (19.7, 111)], n=48)
stator = turned([(11.5, 74), (15.6, 74), (15.6, 131), (21.8, 131), (21.8, 176), (11.5, 176)], n=36) ^ (cog(CK, 73, 96, 15.0, 24, 0) + cy(CK, 96, 180, 23, n=32))
rings_ = U([turned([(35.4, d + .2), (37.3, d + .2), (37.3, d + 2), (35.4, d + 2)], n=48) for d in (149, 154)])
T('trans_pump', 'Transmission oil pump', [(pb, 'alu_rough'), (U(stator, rings_), 'machined'), (U(oring, pumpseal), 'rubber')], (0, .42, 0), fn='Driven by the converter’s hub. It feeds the clutches, the brakes and the converter with fluid under pressure.', note='Seven bolts with 22 N·m; their places and the seal are scaled from Toyota’s view into the bell (40-14, D27652), the depth from the section (40-1). Ribs by eye.', seats={0: [Q(*p, 118) for p in PUMP]})
PARTS['trans_pump']['ways'] = [(0, 1, 0)]

# clutch plates: steels keyed to a drum or to the case, lined plates keyed to a hub, in turn, then a thick end plate and a snap ring
tabs = lambda r0, r1, n, f: CS([[(r * .001 * math.cos(2 * math.pi * (i + q) / n), r * .001 * math.sin(2 * math.pi * (i + q) / n)) for i in range(n) for r, q in ((r0, 0), (r1, .06), (r1, f - .06), (r0, f))]])
ring_ = lambda ro, ri, d0, d1: ey(disc(ro * .001, n=48) - disc(ri * .001, n=40), d0, d1)
steels, lined, drums, spr = [], [], [], []


def pack(n, d, ro, ri, t=2., f=1.9, end=4., back=1, nt=18):
    """n lined plates from d on; ro: teeth of the steels, ri: teeth of the lined ones. back=-1 puts the end plate in front."""
    ks = 0
    if back < 0:
        steels.append(ey(tabs(ro - 3, ro, nt, .5) - disc((ri + 4) * .001, n=40), d, d + end)); d += end + .15
    for i in range(n):
        if back > 0 or i:
            steels.append(ey(tabs(ro - 3, ro, nt, .5) - disc((ri + 4) * .001, n=40), d, d + t)); d += t + .15
        lined.append(ey(disc((ro - 4) * .001, n=44) - tabs(ri, ri + 2.4, nt, .5), d, d + f)); d += f + .15
    if back > 0:
        steels.append(ey(tabs(ro - 3, ro, nt, .5) - disc((ri + 4) * .001, n=40), d, d + end)); d += end
    else:
        steels.append(ey(tabs(ro - 3, ro, nt, .5) - disc((ri + 4) * .001, n=40), d, d + t)); d += t
    return d


hole8 = lambda r, d0, d1, w, k=8: [cy(cr(360 / k * i, r, 0)[:2], d0, d1, w, n=12) for i in range(k)]
# direct clutch C2: drum behind the pump, with the band of the 2nd coast brake round it; forward clutch C1 behind it on the input shaft
drums.append(turned([(38.5, 149.5), (69, 149.5), (71, 151), (71, 187), (67, 187), (67, 156), (44, 156), (44, 162), (38.5, 162)], n=60) - U([ey(tabs(66, 68.6, 18, .54), 164, 190)], hole8(55, 145, 160, 4.)))
steels.append(turned([(45, 157), (65.5, 157), (65.5, 161), (47, 161), (47, 163.5), (45, 163.5)], n=48))                               # its piston
e_ = pack(3, 163.8, 68.4, 50, nt=18, end=3.6)
spr.append(ring_(68.6, 64, e_ + .2, e_ + 1.8) - box(Q(66, 0, e_ + 1), (.016, .01, .010)))
drums.append(turned([(43, 178), (48, 178), (49.6, 176), (49.6, 164), (47.8, 164), (47.8, 176), (43, 176)], n=44) + ey(tabs(47, 49.8, 18, .44) - disc(.0470, n=36), 164, 179.5) + turned([(23, 176), (47.6, 176), (47.6, 179.5), (23, 179.5)], n=44))
band = turned([(71.6, 155), (72.8, 155), (72.8, 187), (71.6, 187)], n=60) - box(Q(-52, -52, 171), (.006, .05, .040), rot('y', 45))
gap = [U(box(Q(*cr(225 + s * 4.2, 74.4, 171)), (.0045, .024, .0052), rot('y', -225 - s * 4.2))) for s in (-1, 1)]
strap_ = U(turned([(72.8, 155), (74.6, 155), (74.6, 187), (72.8, 187)], n=60) - box(Q(-52, -52, 171), (.006, .05, .040), rot('y', 45)), gap)
drums.append(turned([(12.5, 190), (30, 190), (31, 189), (60.5, 189), (62, 190.5), (62, 216), (58.6, 216), (58.6, 194), (33, 194), (33, 199), (12.5, 199)], n=56) - U([ey(tabs(57.6, 60, 18, .54), 200, 220)], hole8(46, 185, 196, 3.6)))
steels.append(turned([(34, 194.6), (57.4, 194.6), (57.4, 198.4), (34, 198.4)], n=44))
e_ = pack(3, 199.4, 59.8, 43, nt=18, end=3.2)
spr.append(ring_(60., 56, e_ + .15, e_ + 1.5) - box(Q(58, 0, e_ + 1), (.016, .01, .010)))
drums.append(ey(tabs(40.6, 42.8, 18, .44) - disc(.0402, n=36), 199.5, 213))
# second brake B2 and first and reverse brake B3 with their pistons, keyed to the case; the one-way clutches F1 and F2 beside them
steels.append(turned([(52, 228), (76.8, 228), (76.8, 236), (74, 236), (74, 232), (60, 232), (60, 240.5), (56, 240.5), (56, 232), (52, 232)], n=56))
e_ = pack(3, 241.8, 77.4, 56.3, nt=20, end=3.6)
spr.append(ring_(77.6, 73, e_ + .15, e_ + 1.9) - box(Q(75, 0, e_ + 1), (.016, .01, .010)))
f_web = turned([(28.5, 248), (53, 248), (53, 244), (55, 244), (55, 262), (53, 262), (53, 251.5), (28.5, 251.5)], n=52) + ey(tabs(54.6, 56, 20, .44) - disc(.0540, n=40), 242, 262)      # these four come out with the gear sets
f_rol = [rollers(CK, 252, 262, 17, 28, 14), rollers(CK, 263.5, 275.5, 48.5, 56, 20)]
drums.append(ey(tabs(74.4, 77.4, 20, .5) - disc(.0564, n=44), 264, 275))
e_ = pack(6, 281.2, 77.4, 56.3, t=1.6, f=1.6, end=3.4, nt=20, back=-1)
spr.append(ring_(77.6, 73, 279.4, 281) - box(Q(75, 0, 280), (.016, .01, .010)))
b3p = turned([(42, 306), (76.8, 306), (76.8, 315.5), (42, 315.5)], n=56) - turned([(48, 311), (72, 311), (72, 320), (48, 320)], n=44)
T('clutches', 'Clutches and brakes', [(U(lined, band), 'friction'), (U(steels, spr), 'steel'), (U(drums, strap_), 'dark_steel')], (0, .24, 0), fn='Stacks of friction plates and a band, squeezed by fluid pressure. Each gear holds or joins other members of the gear sets.',
  note='Order and places follow the section (40-1): direct clutch with the band of the 2nd coast brake round it, forward clutch, second brake with three lined plates, first and reverse brake with six. Diameters come from the same section, whose scale is good to about 7 percent. Pistons and drums are simplified.', seats={0: [Q(*cr(90, r, d)) for r, d in ((66.3, 177), (58, 213), (75.3, 256))]})
PARTS['clutches']['ways'] = [(0, 1, 0)]


def planets(d0, d1, zs, zr, zp, rr_, w, n=3, bore=11., tw=0.):
    """One planetary set between d0 and d1: sun, planets and ring that mesh. Returns (sun and ring, planets, carrier)."""
    rs, rp = rr_ * zs / zr, rr_ * zp / zr
    th = [2 * math.pi * round(i * (zs + zr) / n) / (zs + zr) for i in range(n)]
    ph = [mate(0, rs, zs, t, rp) for t in th]
    ri = ring_(rr_ + w, rr_ - 4, d0, d1) - cog(CK, d0 - 2, d1 + 2, rr_, zr, phase=th[0] + (ph[0] - th[0]) * rp / rr_, inner=True)
    su = cog(CK, d0 + .6, d1 - .6, rs, zs, bore)
    ct = [cr(math.degrees(t), rs + rp, 0)[:2] for t in th]
    pw = [cog(c, d0 + 1.4, d1 - 1.4, rp, zp, rp * .42, phase=p) for c, p in zip(ct, ph)]
    web = fillet(merge(disc((rs + 3.5) * .001, n=32), [ear(mm(c), (0, 0), rp * .72 * .001, (rs + 3.5) * .001 * .9, 12) for c in ct]), .004, 6) - disc((rs + 1.6) * .001, n=28)
    car = U([ey(web, a, b) for a, b in ((d0 - 1.6, d0 + 1.), (d1 - 1., d1 + 1.6))], [cy(c, d0 - 2.2, d1 + 2.2, rp * .40, n=12) for c in ct])
    return U(su, ri), pw, car


gs, pn, ca_ = [], [], []
for a in ((219.5, 237.5, 39, 71, 16, 41.5, 5.), (271.5, 288.5, 37, 85, 24, 38.0, 5.)):
    q = planets(*a); gs.append(q[0]); pn += q[1]; ca_.append(q[2])
inp = U(turned([(3, 70), (10.2, 70), (10.2, 187), (12, 187), (12, 216), (3, 216)], n=24) ^ (cog(CK, 69, 84, 9.8, 22, 0) + cy(CK, 84, 230, 13, n=24)), turned([(3, 217), (10.6, 217), (10.6, 343.6), (3, 343.6)], n=24), turned([(12, 239.5), (15.8, 239.5), (15.8, 270.8), (12, 270.8)], n=28))
hub1 = turned([(12.3, 213.8), (40, 213.8), (40, 216.6), (46.4, 216.6), (46.4, 219.6), (37.5, 219.6), (37.5, 217), (12.3, 217)], n=44)
hub2 = turned([(12.3, 289.5), (40, 289.5), (43, 289.5), (43, 292), (12.3, 292)], n=44) + turned([(43.6, 252.4), (46.6, 252.4), (46.6, 262), (43.6, 262)], n=44)
# counter drive gear on its two tapered bearings and a ball bearing, behind the wall at the driver's end
RD, ND, NV = 62., 54, 52                                                               # its width across is the one size taken from the section unshrunk: only then does the gear below it fit inside the end cover's outline
kd = math.atan2(KS[1], KS[0])
drive = cog(CK, 336.5, 354.5, RD, ND, 28.5, 8) - U([turned([(33, d), (51, d), (49, d + s * 3.5), (35, d + s * 3.5)], n=32) for d, s in ((336.4, 1), (354.6, -1))]) + turned([(12.5, 300), (18.6, 300), (18.6, 358), (12.5, 358)], n=28)
bears = U(rollers(CK, 324.5, 335, 19, 37.6, 16, 1.2), turned([(18.7, 336.5), (28.6, 336.5), (28.6, 354.5), (18.7, 354.5)], n=32) - turned([(20.5, 335), (26.5, 335), (26.5, 356), (20.5, 356)], n=28))
T('planetary', 'Planetary gear sets', [(U(gs, inp, hub1, hub2), 'machined'), (U(pn, f_rol, b3p), 'steel'), (U(ca_, f_web), 'dark_steel')], (0, .04, 0), fn='Two sets on one shaft make first, second, third and reverse. Two one-way clutches between them hold a member in one direction only. The hollow shaft of the counter drive gear takes the turning force from them.',
  note='Places follow the section (40-1). The piston of the first and reverse brake, behind the rear set, is drawn with them. Toyota’s book prints no tooth counts: these are chosen so that the gears mesh and give the ratios known for this gearbox, 2.81, 1.55 and 2.30 in reverse. Hubs and shafts are simplified.')

# overdrive: a third planetary set with a clutch, a one-way clutch and a brake of its own, in the housing at the driver's end
sl_ = [len(steels), len(lined), len(drums), len(spr)]
o_g, o_p, o_c = planets(367, 384.5, 27, 75, 24, 44.6, 4.5, bore=10.5)
odr = turned([(4, 344), (10.2, 344), (10.2, 425), (4, 425)], n=24)
drums.append(turned([(49.6, 361), (53, 361), (61, 379), (63.2, 381), (63.2, 399), (60, 399), (60, 383), (58, 381), (49.6, 364)], n=56) + turned([(11, 399), (63.2, 399), (63.2, 402.4), (11, 402.4)], n=56) - U(ey(tabs(59.2, 61.4, 18, .54), 383, 397), hole8(36, 395, 405, 5.)))
steels.append(turned([(30, 394.8), (58.4, 394.8), (58.4, 398.6), (30, 398.6)], n=44))
e_ = pack(2, 384.6, 61.2, 47, t=1.7, f=1.7, end=2.6, nt=18)
drums.append(ey(tabs(45, 46.8, 18, .44) - disc(.0446, n=36), 385, 394))
e_ = pack(4, 377.6, 80, 64, t=1.8, f=1.8, end=3.2, nt=20)
drums.append(ey(tabs(63., 63.9, 20, .44) - disc(.0630, n=48), 378, 395))
steels.append(turned([(66, 360.5), (79.6, 360.5), (79.6, 366), (77.6, 368), (77.6, 377), (74, 377), (74, 369), (66, 366)], n=56))
steels.append(rollers(CK, 404, 412, 14, 26, 12))
spr.append(ring_(80.2, 76.5, e_ + .15, e_ + 1.7) - box(Q(78, 0, e_ + 1), (.016, .01, .010)))
hubo = turned([(11, 412.6), (30, 412.6), (30, 425), (25.6, 425), (25.6, 416), (11, 416)], n=36)
T('overdrive', 'Overdrive unit', [(U(lined[sl_[1]:]), 'friction'), (U(steels[sl_[0]:], spr[sl_[3]:], o_p), 'steel'), (U(drums[sl_[2]:], o_c), 'dark_steel'), (U(o_g, odr, hubo), 'machined')], (0, -.94, 0), fn='A third gear set that turns the counter drive gear faster than the engine in fourth gear. In the other gears its clutch locks it solid.',
  note='Order after the section (40-1), D 359 to 425 mm behind the engine; diameters good to about 7 percent. Teeth are chosen to give the ratio known for this gearbox, 0.735. Drums are simplified.', seats={0: [Q(*cr(a, 78, 395)) for a in (90,)]})
del steels[sl_[0]:], lined[sl_[1]:], drums[sl_[2]:], spr[sl_[3]:]

# counter shaft: driven gear at the driver's end, parking gear, pinion of the final drive toward the engine, a bearing at each end
NG, NR = 61, 15
RQ, RG = (math.dist(KS, DF) * n / (NR + NG) for n in (NR, NG))
RV = math.dist(CK, KS) - RD
kf = math.atan2(DF[1] - KS[1], DF[0] - KS[0])
driven = cog(KS, 336.5, 354.5, RV, NV, 19, -8 * ND / NV, mate(0, RD, ND, kd, RV)) - U([turned([(26, d), (56, d), (54, d + s * 5), (28, d + s * 5)], KS, 32) for d, s in ((336.4, 1), (354.6, -1))]) - U([cy(cr(a, 41, 0, KS)[:2], 330, 360, 6.5, n=12) for a in range(0, 360, 60)])
park = ey(CS([[(KS[0] * .001 + r * .001 * math.cos(a), KS[1] * .001 + r * .001 * math.sin(a)) for i in range(16) for r, q in ((30, .04), (37, .14), (37, .56), (30, .66)) for a in (2 * math.pi * (i + q) / 16,)]]) - disc(.0185, mm(KS), 28), 312, 321)
shaft = turned([(0, 127), (12.5, 127), (12.5, 135), (17, 135), (17, 142), (19, 143), (18, 178), (17.4, 300), (19, 302), (19, 357), (14, 357), (14, 365), (13, 366), (0, 366)], KS, 28)
nut_ = cy(KS, 357.2, 365, 21, n=12)
T('countershaft', 'Counter shaft and counter gears', [(U(shaft, park, cog(KS, 143, 172, RQ, NR, 16, 18, 0)), 'machined'), (U(driven, drive), 'machined'), (U(bears, rollers(KS, 134, 142, 12.4, 29.6, 14, .8), rollers(KS, 296, 310.5, 18.9, 38, 16, 1.2), nut_), 'steel')], (0, -.72, 0), fn='The counter drive gear on the crankshaft’s axis turns the driven gear on the shaft below it, whose pinion turns the differential.', note='The shaft’s axis stands 122 mm from the crankshaft and 126 mm from the differential; both come from Toyota’s square views (40-14, 40-20) and are good to 2 mm. The nut gets 280 N·m. Drive gear, driven gear and pinion have 54, 52 and 15 teeth, chosen to mesh; Toyota’s book prints no count.', seats={0: [Q(*KS, 365)]})

# differential: ring gear bolted to a windowed case with the four bevel gears inside
bev = lambda p, d, r, n, h: place(CS([[(q * .001 * math.cos(2 * math.pi * (i + f) / n), q * .001 * math.sin(2 * math.pi * (i + f) / n)) for i in range(n) for q, f in ((r * .84, -.36), (r, -.14), (r, .14), (r * .84, .36))]]).extrude(h * .001, 0, 0, (.62, .62)), Q(*p), frame(d))
dcs = turned([(0, 11), (22, 11), (22, 28), (44, 33), (62, 66), (66, 74), (66, 134), (69, 137.5), (88, 137.5), (88, 143.5), (60, 143.5), (58, 156), (48, 176), (30, 186), (22, 188), (22, 206), (0, 206)], DF, 48)
dcs -= U(turned([(0, 46), (30, 46), (48, 70), (52, 84), (52, 114), (48, 128), (30, 152), (0, 152)], DF, 36), cy(DF, 0, 220, 16.5, n=24), rbox(Q(*DF, 99), (.066, .046, .150), .012, 8), [cy(cr(a, 74, 0, DF)[:2], 120, 150, 5.4, n=12) for a in range(15, 375, 30)])
ring = cog(DF, 144, 170, RG, NG, 60.4, -18 * NR / NG * 26 / 29, mate(math.radians(18 * 2 / 29), RQ, NR, kf, RG))
ring -= U([cy(cr(a, 74, 0, DF)[:2], 140, 164, 5., n=12) for a in range(15, 375, 30)], turned([(82, 171), (92, 171), (91, 167), (83, 167)], DF, 40))
rbol = U([hexhead(Q(*cr(a, 74, 137.5, DF)), (0, 1, 0), .014, .012) for a in range(15, 375, 30)])
spid = [bev((*DF, d), (0, s, 0), 34, 16, 16) for d, s in ((66, -1), (132, 1))] + [bev((DF[0] + s * 38, DF[1], 99), (-s, 0, 0), 24, 10, 15) for s in (1, -1)]
T('differential', 'Differential', [(ring, 'machined'), (dcs, 'iron'), (U(U(spid) - cy(DF, 0, 220, 15.4, n=20), cl((DF[0] - 58, DF[1], 99), (DF[0] + 58, DF[1], 99), 8.5, n=16)), 'machined'), (U(rollers(DF, 11, 27, 21.8, 38, 16, 1.4), rollers(DF, 187.5, 205, 21.8, 42, 16, 1.4), rbol), 'steel')], (.42, -.16, -.12), fn='Splits torque between the front wheels and lets them turn at different speeds in a corner.',
  note='Its middle stands 99 mm behind the engine, 148 mm to the driver’s side of the van’s center line: half the difference between Toyota’s two driveshaft lengths, 586.0 and 881.6 mm. Twelve bolts hold the ring gear, 124 N·m (serspec). The ring gear has 61 teeth here, chosen to mesh with 15.')
WET = {'machined': 'oiled', 'steel': 'oiled', 'dark_steel': 'oiled_dark', 'iron': 'oiled_dark'}
for p_ in 'trans_pump valve_body planetary overdrive clutches countershaft differential'.split():
    PARTS[p_]['geo'] = [(m, WET.get(t, t)) for m, t in PARTS[p_]['geo']]

# into the van
for p_ in [p for p in PARTS.values() if p['mod'] == __name__]:
    p_['geo'] = [(place(m, ORIGIN, WAY), t) for m, t in p_['geo']]
    p_['seats'] = {k: [tuple(van(q)) for q in v] for k, v in p_['seats'].items()}
    if 'ways' in p_:
        p_['ways'] = [WAY @ V(*q) for q in p_['ways']]
    if isinstance(p_['tag'], dict) and 'c' in p_['tag']:
        p_['tag']['c'] = [float(q) for q in van(p_['tag']['c'])]

# ---- mounts -----------------------------------------------------------------------------------------------------
# From here on all numbers are van coordinates. What this van has is read from Toyota's own line drawings of the parts of the 2003 Sienna (dealer catalog, page "Mounting"): a can in front, a cradle with a rubber cone on the
# gearbox side, one mount behind, the control rod on top at the belt end, and a damper. Mount kits for the Sienna of 1998 to 2003 hold the same four. There is no rubber mount and no carrying bracket under the belt end:
# those belong to the US Camry of 2002 (RM915E 14-152). The gearbox gives the faces: a pad on the bell in front, two lugs on the differential carrier behind, three bosses on the end case at the left.
CX, CZ = float(CRANK[0]), float(CRANK[2])
E = lambda pid, name, geo, en=(0, 0, 0), **k: P(pid, name, 'Engine', geo, en=en, ex=V(-.10, 0, .62) + .55 * np.array(en, float), **k)
FY_ = lambda a: float(a + JOINT - .008)                                              # y of an older drawing of the gearbox, whose joint stood at .008


def plan(pts, z0, z1, r=.0):
    return ext(outline(pts, r) if not isinstance(pts, CS) else pts, z0, z1, 'xy')


def drum(c, z0, z1, r):
    """Rubber can standing on z0 and carrying at z1: pressed cup, rubber with a waist, pressed cap. Returns [(solid, finish)]."""
    h = z1 - z0
    p = (*c, z0)
    cup_ = [(0, 0), (r * .82, 0), (r * .95, .0050), (r * .95, h * .30), (r * .89, h * .30), (r * .89, .0080), (0, .0080)]
    gum = [(0, .0070), (r * .885, .0070), (r * .885, h * .33), (r * .93, h * .36), (r * .84, h * .42), (r, h * .47), (r, h * .60), (r * .93, h * .64), (0, h * .64)]
    cap_ = [(0, h * .62), (r * .93, h * .62), (r * .95, h * .64), (r * .95, h * .85), (r * .88, h * .92), (r * .60, h * .945), (r * .56, h), (0, h)]
    return [(U(rev(cup_, p, n=48), rev(cap_, p, n=48)), 'dark_steel'), (rev(gum, p, n=48), 'rubber')]


def fold(pts, t, a, b, plane='xz', r=0.):
    """Sheet metal of thickness t folded along a 2D line, from a to b across the plane. r rounds the bends."""
    p = np.asarray(pts, float)
    d = np.diff(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    m = np.vstack([n[:1], (n[1:] + n[:-1]) / (1 + (n[1:] * n[:-1]).sum(1))[:, None], n[-1:]]) * t / 2
    return ext(outline(np.vstack([p + m, (p - m)[::-1]]), r), a, b, plane)


# gearbox side: a cast bracket on three bosses of the end case ends in a wedge, and the wedge sits between the two wings of a pressed plate. A rubber cone carries that plate on a cradle on the frame's left rail
LMC, LEG = V(-.1120, -.4900), [V(-.0480, 0), V(.0480, 0)]                              # middle of the cradle; its two studs
YE, lm = JOINT - .3845, [vanq(*p, 0)[[0, 2]] for p in LM]                              # face of the bosses, and their places
Z0 = .2587 + SINK                                                                     # top of the rail's pad
at_l = lambda q: [(LMC[0] + x, Z0 + z) for x, z in q]
WB, WT, WZ_, WH = .0300, .0660, .0360, .0820                                          # the winged plate: half its foot, half its width at the tips, height of the foot and of the tips
unit = lambda v: v / np.linalg.norm(v)
tl = unit(V(WT - WB, WH - WZ_))
side_l = lambda s: V(s * tl[1], -tl[0])                                               # out of a wing, down and away from the wedge
wy = V(-.0118, .0118)                                                                 # two bolts side by side in each wing
wing_at = lambda s, q, out=0.: V(LMC[0] + s * (WB + tl[0] * q), LMC[1], Z0 + WZ_ + tl[1] * q) + V(side_l(s)[0], 0, side_l(s)[1]) * out
cradle = fold(at_l([(-.0620, .0020), (-.0360, .0020), (-.0260, .0120), (.0260, .0120), (.0360, .0020), (.0620, .0020)]), .0040, LMC[1] - .0240, LMC[1] + .0240, 'xz')
cradle += U([ext(outline(at_l([(-.0620, .0030), (-.0360, .0030), (-.0260, .0130), (.0260, .0130), (.0360, .0030), (.0620, .0030), (.0620, .0120), (.0400, .0125), (.0290, .0215), (-.0290, .0215), (-.0400, .0125), (-.0620, .0120)])), y - .0014, y + .0014, 'xz') for y in (LMC[1] - .0226, LMC[1] + .0226)])          # its edges are turned up
winged = fold(at_l([(-WT, WH), (-WB, WZ_), (WB, WZ_), (WT, WH)]), .0040, LMC[1] - .0220, LMC[1] + .0220, 'xz')
winged -= U([cyl(wing_at(s, .0380, -.02) + [0, y, 0], wing_at(s, .0380, .02) + [0, y, 0], .0053, n=20) for s in (-1, 1) for y in wy], cyl((*LMC, Z0 + .02), (*LMC, Z0 + .06), .0070, n=28))
cone = rev([(0, .0141), (.0250, .0141), (.0261, .0170), (.0200, .0339), (.0068, .0339), (.0066, .0385), (0, .0385)], (*LMC, Z0), n=48)
cup_l = rev([(.0262, .0138), (.0285, .0138), (.0285, .0200), (.0262, .0200)], (*LMC, Z0), n=48)
wedge = lambda k, y0, y1: ext(outline(at_l([(-WB + .0014 + k * 1.2, WZ_ + .0024 + k), (WB - .0014 - k * 1.2, WZ_ + .0024 + k), (WT - .0024 - k * 1.6, WH + .0006), (-WT + .0024 + k * 1.6, WH + .0006)]), .0012), y0, y1, 'xz')
lb = join(splate(big(CS.batch_hull([disc(.0125, p) for p in lm])), YE - .0145, YE - .0065, 'xz', .0025), [scyl((p[0], YE + .001, p[1]), (p[0], YE - .010, p[1]), .0112) for p in lm],
          splate(big(outline(at_l([(-WB + .0014, WZ_ + .0024), (WB - .0014, WZ_ + .0024), (WT - .0024, WH), (-WT + .0024, WH)]))), LMC[1] - .0220, YE - .0080, 'xz', .0020), k=.004)
lb = thin(cast(lb, .0010, .0002), 4200)
lb -= U(rev([(0, .380), (.0885, .380), (.0885, .413), (0, .413)], ORIGIN, (0, -1, 0), 72) - cyl((lm[0][0], YE + .01, lm[0][1]), (lm[0][0], YE - .03, lm[0][1]), .0127, n=28), box((0, YE + .5, .3), (2, 1, 1)),
        ext(outline(at_l([(-.0215, .0480), (.0215, .0480), (.0440, .1000), (-.0440, .1000)]), .006), LMC[1] - .0160, LMC[1] + .0160, 'xz'),          # hollow from above
        [cyl((p[0], YE + .01, p[1]), (p[0], YE - .03, p[1]), .0053, n=20) for p in lm], [cyl((p[0], YE - .0145, p[1]), (p[0], YE - .04, p[1]), .0108, n=28) for p in lm],
        winged, [cyl(wing_at(s, .0380, -.0140) + [0, y, 0], wing_at(s, .0380, .01) + [0, y, 0], .0046, n=18) for s in (-1, 1) for y in wy])
studs = U([cyl((*(LMC + q), Z0 - .0232), (*(LMC + q), Z0 + .0045), .0059, n=20) for q in LEG], [cyl((*(LMC + q), Z0 + .0038), (*(LMC + q), Z0 + .0070), .0095, .0088, 24) for q in LEG])
cradle -= U([cyl((*(LMC + q), Z0 - .01), (*(LMC + q), Z0 + .01), .0059, n=20) for q in LEG])
E('mount_left', 'Engine mount, gearbox side', [(lb, 'alu_rough'), (U(cradle, cup_l), 'dark_steel'), (winged, 'dark_steel'), (cone, 'rubber'), (studs, 'steel')], (-.10, -.40, -.24), fn='Carries the gearbox end of the engine on the left rail of the front frame.',
  note='Its form follows Toyota’s drawing of this van’s own part, 12372-0A020: a pressed cradle, a rubber cone, and a plate with two wings, each with two bolt holes. The drawing has no scale; sizes, and a third or fourth stud that it may hide, are open. How the gearbox reaches the wings no page shows: the cast wedge between them is by eye, on the three bosses that Toyota draws on the end case (40-19).',
  seats={0: [wing_at(-1, .0380, .0020) + [0, y, 0] for y in wy], 1: [wing_at(1, .0380, .0020) + [0, y, 0] for y in wy], 2: [(q[0], YE - .0145, q[1]) for q in lm], 3: [(*(LMC + q), .2554 + SINK) for q in LEG]})

# front: a cast ear on the bell housing sits on a can that two bent feet hold behind the front cross member
FMC, FTOP, XB = V(-.458, FY_(-.016)), .398 + SINK, .2990 + SINK                                           # middle and top of the can, top of the cross member (chassis.py)
FR, fb = WAY @ FW, [van(Q(*p)) for p in FMB]                                          # the pad's frame and its two holes
fm = sum(fb) / 2
in_f = lambda a, y, u: fm + FR @ V(a, y, u)                                           # out of the pad, along the crankshaft, up the pad
fa = join(sbox(in_f(.0050, 0, 0), (.0100, .0310, .0740), .0015, FR), splate(big(CS.batch_hull([disc(.0230, FMC), CS.square((.010, .031), True).translate((fm[0] - .0100, fm[1]))])), FTOP, FTOP + .0110, 'xy', .002), k=.004)
fa = join(fa, [splate([(fm[0] - .004, FTOP + .004), (fm[0] - .010, fm[2] + .032), (fm[0] - .018, fm[2] + .032), (FMC[0] + .034, FTOP + .014), (FMC[0] + .034, FTOP + .004)], fm[1] + s * .0125 - .0030, fm[1] + s * .0125 + .0030, 'xz', .0012) for s in (-1, 1)], scyl((*FMC, FTOP), (*FMC, FTOP + .0130), .0180), k=.005)
fa = thin(cast(fa, .0011, .0002), 3400) - U(box(in_f(-.05, 0, 0), (.1, .3, .3), FR), box((0, 0, FTOP - .1), (2, 2, .2)) ^ box((FMC[0], FMC[1], .35), (.105, .10, .3)), cyl((*FMC, .3), (*FMC, .5), .0066, n=24), cyl((*FMC, FTOP + .0110), (*FMC, .5), .0135, n=28), [cyl(p - FR[:, 0] * .01, p + FR[:, 0] * .05, .0053, n=20) for p in fb], [cyl(p + FR[:, 0] * .0100, p + FR[:, 0] * .06, .0096, n=24) for p in fb])
can = drum(FMC, FTOP - .1150, FTOP, .0400)
feet = []
for s in (-1, 1):
    y = FMC[1] + s * .0420
    side = outline([(-.5700, XB + .0002), (-.5700, XB + .0140), (-.5080, FTOP - .048), (FMC[0] + .0160, FTOP - .048), (FMC[0] + .0160, FTOP - .105), (-.5030, FTOP - .105), (-.5030, XB + .0002)], .003)
    feet += [ext(side, *sorted((y, y - s * .0035)), 'xz'), plan([(-.5700, y - s * .0035), (-.5110, y - s * .0035), (-.5110, y + s * .0360), (-.5700, y + s * .0360)], XB + .0002, XB + .0037, .003)]
fs = [(-.5420, FMC[1] + s * .0640, XB + .0037) for s in (-1, 1)]
feet = U(feet) - U([cyl(V(*q) - [0, 0, .01], V(*q) + [0, 0, .01], .0055, n=20) for q in fs])
E('mount_front', 'Engine mount, front', [(fa, 'alu_rough'), (U(can[0][0], cyl((*FMC, FTOP - .002), (*FMC, FTOP), .0200, n=32) - cyl((*FMC, FTOP - .028), (*FMC, FTOP + .012), .0062, n=20), feet), 'dark_steel'), can[1]], (-.36, 0, -.24), fn='Rubber-isolated mount behind the front cross member of the subframe.',
  note='Toyota shows it like this: a can held by two bent feet on the cross member, near its middle, with one bolt going in from above (RM915E 14-152; 87 N·m on top, 52 N·m to the frame, 03-24). Read from the picture it stands near the joint between engine and gearbox. Its bracket sits on the slanted pad that Toyota draws on the front of the bell (40-3, 40-14); the two bolts there and all sizes are by eye. Sellers list the insulator for this van as 12361-0A070.',
  seats={0: [tuple(p + FR[:, 0] * .0100) for p in fb], 1: [(*FMC, FTOP + .0110)], 2: fs})


# damper: a small shock absorber between the front cross member and the gearbox
DY = -.3660
d0, d1 = V(-.5430, DY, .3030), V(-.3480, DY, .5000)                                    # the eye at the frame, and where the rod ends
du, dl = unit(d1 - d0), float(np.linalg.norm(d1 - d0))
dv = V(-du[2], 0, du[0])                                                              # square to it, up and forward
on_d = lambda s, v=0., y=0.: d0 + du * s + dv * v + [0, y, 0]
FT = .2520 + .0270                                                                    # top of the cross member (chassis.py)
tube_ = rev([(0, .0170), (.0095, .0190), (.0155, .0245), (.0155, .1440), (.0140, .1475), (.0060, .1475), (.0060, dl), (0, dl)], d0, du, 40)
eye_ = cyl(d0 - [0, .0120, 0], d0 + [0, .0120, 0], .0180, n=36)
bus_ = cyl(d0 - [0, .0130, 0], d0 + [0, .0130, 0], .0135, n=30) - cyl(d0 - [0, .02, 0], d0 + [0, .02, 0], .0058, n=20)
boot_ = rev([(.0062, .1478)] + [(.0128 + .0036 * (k % 2), .1480 + .0052 * k) for k in range(9)] + [(.0100, .1920), (.0062, .1920)], d0, du, 36)
SP = .2090                                                                            # the bracket's plate, along the damper
pads_d = U([rev([(.0062, SP + s), (.0160, SP + s), (.0175, SP + s + .0030), (.0160, SP + s + .0110), (.0062, SP + s + .0110)], d0, du, 32) for s in (-.0125, .0040)])
nuts_d = U([cyl(on_d(SP + a), on_d(SP + a + .0020), .0150, n=28) for a in (-.0146, .0151)], cyl(on_d(SP + .0171), on_d(SP + .0250), .0092, n=6), cyl(on_d(SP + .0250), on_d(SP + .0300), .0074, n=6)) - cyl(on_d(.15), on_d(dl + .01), .0061, n=24)
ears_ = U([ext(CS.batch_hull([disc(.0150, (d0[0], d0[2]), 28), CS.square((.0400, .0030), True).translate((d0[0], FT + .0015))]), *sorted((DY + s * .0170, DY + s * .0200)), 'xz') for s in (-1, 1)],
          [rbox((d0[0], DY + s * .0325, FT + .0015), (.0340, .0290, .0030), .0012, 8) for s in (-1, 1)]) - U([cyl((d0[0], DY + s * .0375, FT - .01), (d0[0], DY + s * .0375, FT + .01), .0047, n=18) for s in (-1, 1)], cyl(d0 - [0, .03, 0], d0 + [0, .03, 0], .0057, n=20))
pivot_ = U(cyl(d0 - [0, .0215, 0], d0 + [0, .0215, 0], .0056, n=20), hexhead(d0 - [0, .0200, 0], (0, -1, 0), .014, stud=.0), hexhead(d0 + [0, .0200, 0], (0, 1, 0), .014, stud=.003))
FX = -.2700                                                                           # face of the two bosses on the gearbox
fb_ = [V(FX, DY - .0140, .4600), V(FX, DY + .0140, .4600)]
q_ = [on_d(SP, -.0230)[[0, 2]], on_d(SP, .0230)[[0, 2]]]
cheek_ = outline([tuple(q_[0]), tuple(q_[1]), (FX - .0010, .4950), (FX - .0010, .4350)], .004)
hold_ = U([ext(cheek_, *sorted((DY + s * .0235, DY + s * .0260)), 'xz') for s in (-1, 1)], ext(outline([tuple(q_[0] - du[[0, 2]] * .0015), tuple(q_[1] - du[[0, 2]] * .0015), tuple(q_[1] + du[[0, 2]] * .0015), tuple(q_[0] + du[[0, 2]] * .0015)]), DY - .0260, DY + .0260, 'xz'),
          rbox((FX - .0015, DY, .4650), (.0030, .0520, .0600), .0012, 8)) - U([cyl(p - [.02, 0, 0], p + [.02, 0, 0], .0054, n=18) for p in fb_], cyl(on_d(SP - .01), on_d(SP + .01), .0064, n=20))
PARTS['trans_case']['geo'][0] = (PARTS['trans_case']['geo'][0][0] + U([cyl(p, (-.2400, *p[1:]), .0125, .0140, 24) for p in fb_]) - U([cyl(p - [.01, 0, 0], p + [.0180, 0, 0], .0044, n=16) for p in fb_]), PARTS['trans_case']['geo'][0][1])      # two bosses for it
E('mount_damper', 'Engine damper', [(U(tube_, eye_ - cyl(d0 - [0, .02, 0], d0 + [0, .02, 0], .0135, n=30)), 'dark_steel'), (U(boot_, pads_d, bus_), 'rubber'), (U(ears_, hold_), 'dark_steel'), (U(nuts_d, pivot_), 'steel')], (-.40, -.12, .02), fn='A small shock absorber. It calms the engine when it rocks, at idle and when you step on the gas.',
  note='Toyota lists it for this van as 12307-20021 and draws it with an eye below, a bellows and a cushioned stud above. That it stands in front of the gearbox, leaning back, with two bolts of 48 N·m in the case, is shown for the Australian Camry with this engine and gearbox (ACRM033V2 40-14, 41-183). Sizes and exact place are by eye.',
  seats={0: [tuple(p - [.0030, 0, 0]) for p in fb_], 1: [(d0[0], DY + s * .0375, FT + .0030) for s in (-1, 1)]})

# rear: a cast arm on the two lugs of the differential carrier holds a voided rubber bush, hung on a cross bolt in a pressed bracket on the subframe
RMY = FY_(-.0135)                                                                     # its middle, y
rc, rl_ = V(.158, RMY, .2925), [vanq(*p) for p in RL]                                   # axis of the bush, and the two holes in the lugs
rn, rfz = WAY[:, 0], .2620                                                             # the way the lugs look; top of the subframe's pad
rm_ = sum(rl_) / 2
arm = join(scyl(rc - [0, .0155, 0], rc + [0, .0155, 0], .0235), sbox(rm_ + rn * .0050, (.0100, .0270, .0860), .0015, WAY), [splate([(rl_[0][0] + .006, rl_[0][2] + .010), (rl_[1][0] + .006, rl_[1][2] - .006), (rc[0] - .010, rc[2] - .010), (rc[0] + .012, rc[2] + .018), (rl_[0][0] + .016, rl_[0][2] + .008)], RMY + s * .0105 - .0030, RMY + s * .0105 + .0030, 'xz', .0015) for s in (-1, 1)], k=.005)
arm = thin(cast(arm, .0012, .0002), 2800) - U(box(rm_ - rn * .05, (.1, 1, 1), WAY), [cyl(p - rn * .01, p + rn * .03, .0063, n=20) for p in rl_], [cyl(p + rn * .0100, p + rn * .045, .0115, n=24) for p in rl_], cyl(rc - [0, .03, 0], rc + [0, .03, 0], .0185, n=44))
flat_r = lambda cs, a, b: ext(cs.translate((float(rc[0]), float(rc[2]))), rc[1] + a, rc[1] + b, 'xz')
bush = flat_r(disc(.0186, n=44) - disc(.0088, n=28) - sector(.0112, .0152, .55, math.pi - .55, 14) - sector(.0112, .0152, math.pi + .55, 2 * math.pi - .55, 14), -.0165, .0165)
fz = rfz - rc[2]
side = CS.batch_hull([disc(.0125, n=28), CS.square((.0560, .0030), True).translate((.003, fz + .0015))])
plate_r = [(rc[0] + .0050, rc[1] + e, rfz + .0030) for e in (-.0440, .0440)]             # two bolts hold it to the pad on the subframe
base = flat_r(side, -.0210, -.0180) + flat_r(side, .0180, .0210) + plan(CS.batch_hull([CS.square((.0660, .0420), True).translate((float(rc[0]) + .003, RMY)), *[disc(.0125, p[:2], 20) for p in plate_r]]), rfz, rfz + .0030) - U([cyl(V(*p) - [0, 0, .01], V(*p) + [0, 0, .01], .0052, n=20) for p in plate_r])
bolt_ = U(cyl(rc - [0, .0215, 0], rc + [0, .0215, 0], .0060, n=20), cyl(rc + [0, .0205, 0], rc + [0, .0245, 0], .0098, .0085, 24), hexhead(rc - [0, .0210, 0], (0, -1, 0), .016, stud=.002))
E('mount_rear', 'Engine mount, rear', [(arm, 'iron'), (bush, 'rubber'), (flat_r(disc(.0089, n=28), -.0180, .0180), 'steel'), (base, 'dark_steel'), (bolt_, 'steel')], (.36, 0, -.24), fn='Controls how far the engine rocks under power.',
  note='Toyota’s parts list for this van holds two rear mounts and does not say which one a van has: a round rubber in a cast housing, 12380-0A031, hung in the bracket 12322-20020 as drawn here, or a can on three legs, 12371-0A020, under a tall bracket, 12321-0A020. In both, Toyota’s drawing shows the seat of the driveshaft bearing in the same casting. A look from below settles it. Shape, place and size are by eye until then.',
  seats={0: [tuple(p + rn * .0100) for p in rl_], 1: plate_r})

# link at the timing end: engine mounting bracket No. 2 stands on the two posts of the upper mount bracket (lab/casting_rh.py); the control rod's own bracket lies on top, two long bolts go through both into the posts, and the rod runs back to the body.
# A strap (engine mounting stay No. 2) leads from the block down to the level tab of alternator bracket No. 2. Shapes from the dealer's photos of 12316-20020 and 12363-0A040.
TAB = V(-.2880, .4407 + SLIP, .6650)                                                  # top of the tab, from the bench (lab/brackets.py)
STY, SEAT = .4520, .6391                                                               # middle of the block, y, and the level tops of the posts
s0, s1, ZS = V(-.1959, STY), V(-.0839, STY), .7705                                    # its two holes, front and rear, and its top face
a_, b_ = ROD_EYES = V(-.1399, STY, ZS + .0430), V(.0420, .4570, .8260)                           # middle of the big eye, and of the small one at the body: both from the engine bay photo
cap_ = lambda r: big(CS.batch_hull([disc(r, s0, 32), disc(r, s1, 32)]))
EARX = V(s0[0] - .0340, STY)                                                          # ear for the bolt of the strap
sy = splate(cap_(.0125), SEAT, ZS, 'xy', .0012)
sy = join(sy, meet(splate(big(CS.batch_hull([disc(.0110, EARX, 28), disc(.0110, s0, 28)])), .69, ZS - .0030, 'xy', .0015), splate([(EARX[0] - .0112, ZS), (EARX[0] - .0112, ZS - .0230), (s0[0] - .0100, ZS - .0760), (s0[0], ZS - .0760), (s0[0], ZS)], STY - .02, STY + .02, 'xz', .0030), k=.0015), k=.0050)
win = lambda d: big(off(outline([(a_[0] - .0415 - d, .7167 + d), (a_[0] + .0415 + d, .7167 + d), (a_[0] + .0090 + d * .6, .6610 - d), (a_[0] - .0090 - d * .6, .6610 - d)]), -.0068).offset(.0068, m3.JoinType.Round, 2., 24))
sy = cut(sy, splate(win(0), STY - .03, STY + .03, 'xz', .0002), k=.0022)
sy = cut(sy, splate(big(CS.batch_hull([disc(.0064, (s0[0] + .0205, STY), 24), disc(.0064, (s1[0] - .0205, STY), 24)])), .7225, ZS + .01, 'xy', .0002), k=.0014)          # hollow between the holes, open at the top
sy = join(sy, [scyl((x, STY + q * .0122, z), (x, STY + q * .0130, z), .0052, None, .0003) for q in (-1, 1) for x, z in ((s0[0] + .001, .7420), (s1[0] - .001, .7420))], k=.0003)          # marks of the ejector pins
sy = thin(cast(sy, .0011, .00010), 9000) - U(box((0, STY, ZS + .05), (2, .2, .1)), box((0, STY, SEAT - .05), (2, .2, .1)), [cyl((*q, .6), (*q, .8), .0056, n=28) for q in (s0, s1)], box((EARX[0] - .0060, STY, ZS + .0470), (.0290, .06, .1)), cyl((*EARX, .74), (*EARX, .8), .0053, n=24))
top_ = ZS - .0030                                                                     # the ear lies a little lower than the top face
path = [(EARX[0] + .0125, STY, top_ + .0015), (EARX[0] - .0105, STY, top_ + .0015), (EARX[0] - .0170, STY - .0020, top_ - .0050), (TAB[0] + .0205, TAB[1] + .0060, TAB[2] + .0120), (TAB[0] + .0145, TAB[1] + .0010, TAB[2] + .0016), (TAB[0] - .0060, TAB[1], TAB[2] + .0016)]


unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def ribbon(p, w, t, d=0.):
    """A strip of sheet along a line that bends about y only; w its width at each point, t its thickness, d moves it off the line"""
    p, w = np.asarray(p, float), np.broadcast_to(w, len(p))
    g = np.diff(p[:, [0, 2]], axis=0)
    g = np.column_stack([-g[:, 1], g[:, 0]]) / np.linalg.norm(g, axis=1)[:, None]          # square to each run
    n = np.array([g[0], *[(a + b) / max(1 + a @ b, .6) for a, b in zip(g, g[1:])], g[-1]])          # and at each bend, long enough to keep the sheet's thickness
    q = [np.array([(x + s * m[0], y + e * v / 2, z + s * m[1]) for s in (d - t / 2, d + t / 2) for e in (-1, 1)]) for (x, y, z), m, v in zip(p, n, w)]
    return U([M.hull_points(np.vstack(o)) for o in zip(q, q[1:])])


wide = V(.0225, .0225, .0260, .0260, .0230, .0230)
strap_ = ribbon(path, wide, .0030) + cyl((*EARX, top_), (*EARX, top_ + .0030), .0112, n=36) + cyl(TAB, TAB + V(0, 0, .0031), .0115, n=36).translate([-.0060, 0, 0]) + cyl(TAB, TAB + V(0, 0, .0031), .0115, n=36)
low_, hi_ = np.array(path[2]), np.array(path[3])
strap_ += ribbon([(x, y + .0118, z) for x, y, z in (low_ + (hi_ - low_) * .03, low_ + (hi_ - low_) * .97)], .0024, .0100, .0050)          # its folded edge
mid_, dir_ = (low_ + hi_) / 2, unit(hi_ - low_)
strap_ -= U(cyl((*EARX, .7), (*EARX, .8), .0053, n=24), cyl(TAB - [0, 0, .02], TAB + [0, 0, .02], .0064, n=24), M.batch_hull([cyl(mid_ + dir_ * s * .0170 + np.cross(dir_, (0, 1, 0)) * -.01, mid_ + dir_ * s * .0170 + np.cross(dir_, (0, 1, 0)) * .01, .0036, n=20) for s in (-1, 1)]))
screw_ = hexhead(V(*EARX, top_ + .0030), (0, 0, 1), .014) + cyl((*EARX, ZS - .0320), (*EARX, ZS - .0020), .0049, n=20)          # stays in the block when the strap is unscrewed below
R1, H1, R2, H2 = .0360, .0200, .0260, .0180                                           # the two eyes: radius and half length
eye = lambda c, d, r, h, w=.0030: turn([(r - w, -h), (r, -h), (r, h), (r - w, h)], c, d, 64)
gum = lambda c, d, r, h, ri: turn([(ri, -h * .98), (ri + .0040, -h * .90), (ri + (r - ri) * .48, -h * .42), (r - .0030, -h * .30), (r - .0030, h * .30), (ri + (r - ri) * .48, h * .42), (ri + .0040, h * .90), (ri, h * .98)], c, d, 48)
bush_ = lambda c, d, ro, ri, h: turn([(ri, -h), (ro, -h), (ro, h), (ri, h)], c, d, 32)
Y, Zu = (0, 1, 0), (0, 0, 1)
rod_d = unit(b_ - a_)
bar_ = join(srod(a_ + rod_d * (R1 - .001), b_ - rod_d * (R2 - .001), .0072), scyl(a_ + rod_d * (R1 - .0012), a_ + rod_d * (R1 + .0060), .0120, .0074, .001), scyl(b_ - rod_d * (R2 - .0012), b_ - rod_d * (R2 + .0050), .0110, .0074, .001), k=.0025)          # round bar with its weld beads
rod = thin(cast(bar_, .0010, .0001), 1800) + eye(a_, Y, R1, H1) + eye(b_, Zu, R2, H2)
rod -= cyl(a_ - [0, .04, 0], a_ + [0, .04, 0], R1 - .0030, n=64) + cyl(b_ - [0, 0, .04], b_ + [0, 0, .04], R2 - .0030, n=64)
gums = gum(a_, Y, R1, H1, .0118) + gum(b_, Zu, R2, H2, .0100)
bars = bush_(a_, Y, .0118, .0062, .0222) + bush_(b_, Zu, .0100, .0052, .0200) + cyl(a_ - [0, .0330, 0], a_ + [0, .0330, 0], .0060, n=24) + hexhead(a_ - [0, .0252, 0], (0, -1, 0), .017) + hexhead(a_ + [0, .0252, 0], (0, 1, 0), .017, stud=.004)
cheek = off(off(CS.batch_boolean([CS.batch_hull([disc(.0165, (a_[0], a_[2]), 36), outline([(a_[0] - .0310, ZS + .0010), (a_[0] + .0310, ZS + .0010), (a_[0] + .0290, ZS + .0140), (a_[0] - .0290, ZS + .0140)])])], m3.OpType.Add), -.003), .003)
br = plan(CS.batch_hull([disc(.0135, s0, 32), disc(.0135, s1, 32)]) + CS.square((.0640, .0504), True).translate((float(a_[0]), STY)), ZS, ZS + .0040) + U([ext(cheek, STY + s * .0237 - .0015, STY + s * .0237 + .0015, 'xz') for s in (-1, 1)])          # pressed bracket on top of the block with a cheek on each side of the eye
br += U([M.batch_hull([box((q[0] + k * .0040, STY, ZS + .0044), (.0120, .0200, .0008)), box((q[0] + k * .0190, STY, ZS + .0044), (.0010, .0460, .0008))]) for q, k in ((s0, 1), (s1, -1))])
br -= U([cyl((*q, ZS - .01), (*q, ZS + .05), .0056, n=24) for q in (s0, s1)], cyl(a_ - [0, .04, 0], a_ + [0, .04, 0], .0063, n=24))
web = [(.0200, .5530), (.0290, .5508), (.0380, .5480), (.0500, .5468), (.0640, .5468)]          # inner wall of the wheel apron there
wy = lambda x: float(np.interp(x, *zip(*web)))
nose = lambda: CS.batch_hull([disc(.0215, b_[:2], 40), outline([(b_[0] - .0215, .5200), (b_[0] + .0215, .5200), (b_[0] + .0215, wy(.0635) - .0002), (b_[0] - .0215, wy(.0205) - .0002)])]) ^ outline([(-.1, .3), (.1, .3), *[(x, y - .0002) for x, y in web[::-1]], (-.1, .5530)])
hang = U([plan(nose(), z, z + .0030) for z in (b_[2] - .0232, b_[2] + .0202)]) + ext(outline(web + [(x, y - .0030) for x, y in web[::-1]]), b_[2] - .0560, b_[2] + .0232, 'xy') ^ box((.0420, .5, .80), (.0430, .3, .2))          # a U of thick sheet that reaches in from the wheel apron and holds the small eye between its two plates
hang += U([M.batch_hull([box((b_[0] + s * .0200, .5380, b_[2] - .0217), (.0030, .0160, .0030)), box((b_[0] + s * .0200, .5440, b_[2] - .0540), (.0030, .0050, .0030)), box((b_[0] + s * .0200, .4900, b_[2] - .0217), (.0030, .0100, .0030))]) for s in (-1, 1)])
hang -= U(cyl((*b_[:2], .78), (*b_[:2], .87), .0052, n=24), [cyl((x, .53, b_[2] - .0400), (x, .56, b_[2] - .0400), .0045, n=20) for x in (.0330, .0510)])
lug_ = V(-.0260, .3950, .7610)                                                        # the radio's noise filter on an arm of the bracket, as in the engine bay photo
arm_ = ribbon([(s1[0] - .0060, STY - .0190, ZS + .0030), (s1[0] + .0150, STY - .0260, ZS + .0030), (lug_[0] - .0140, lug_[1] + .0060, lug_[2] - .0110), (lug_[0] + .0100, lug_[1], lug_[2] - .0110)], .0140, .0020)
filt = rbox(lug_ + [0, 0, .0010], (.0260, .0170, .0200), .0030, 8) + rbox(lug_ + [.0170, 0, .0030], (.0120, .0120, .0110), .0015, 6)
E('control_rod', 'Upper engine stay and link', [(rod, 'dark_steel'), (sy, 'alu_rough'), (gums, 'rubber'), (bars + screw_, 'steel'), (br + arm_, 'rust'), (strap_, 'black'), (hang, 'rust'), (filt, 'white')], (.16, .50, .62), src='pho',
  fn='Limits how far the engine can rock.', note='Toyota calls it the engine moving control rod with bracket, on engine mounting bracket No. 2 and its stay. Block, strap and rod are drawn after the dealer’s photos of 12316-20020 and 12363-0A040. The block stands on the two posts of the upper mount bracket. Where the big eye, its two cheeks, the small eye and the noise filter are comes from the engine bay photo, good to about 15 mm; the height of the block and the 112 mm between its holes from Toyota’s slanted pictures (RM915E 14-156), good to 10 mm. All four 14 mm bolts get 64 N·m, two of them go through bracket and block into the posts. The holder on the wheel apron is by eye; Toyota’s drawing of it, 12313-0A030, is too small to read.',
  seats={0: [tuple(TAB + [0, 0, .0031])], 1: [(*s0, ZS + .0040), (*s1, ZS + .0040), tuple(b_ + [0, 0, .0232])], 2: [(x, wy(x) - .0030, b_[2] - .0400) for x in (.0330, .0510)]})

# ---- bearing bracket of the right driveshaft ---------------------------------------------------------------------
# Traced from RM915E 14-152. Three of the block's bosses (y .328 z -.047, y .212 z .035, y .184 z -.047 on its rear side) fit the three holes of the drawing; the plate is drawn as a view square on to that side: y, height along the engine
LC, LS = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
RAKE = np.column_stack([[0, 1, 0], [LS, 0, LC], [LC, 0, -LS]])                          # y, up along the engine, away from the block
put_b = lambda m: place(m, CRANK * [1, 0, 1] + [0, JOINT - .0200, 0], RAKE)              # numbers as in lab/core.py: its y of the joint is .0200
BF, BO, BT = .1345, [(.328, -.047), (.212, .035), (.184, -.047)], (.0055, .0110, .0110)                      # the bosses' face, distance from the crankshaft; holes
SB_Y = (.2260 + SLIP, .2500 + SLIP)                                                     # the ring, along the shaft
face_b = [(.3438, -.038), (.3438, -.0596), (.3373, -.0644), (.1919, -.0586), (.174, -.048), (.1683, -.038), (.1704, -.0288), (.2098, -.0206), (.2148, -.0076), (.2098, -.0028), (.1919, 0), (.1826, .017), (.194, .022), (.194, .050), (.206, .053), (.2170, .0520), (.2170, .0690), (.2235, .0780), (.2380, .0780), (.2440, .0690), (.2440, .0450), (.303, .027), (.3173, .022), (.3173, -.025)]
sb = join(splate(face_b, BF + .0040, BF + .0110, 'xy', .0015, 0), [scyl((*p, BF - .0010), (*p, BF + t), .0115) for p, t in zip(BO, BT)], k=.004)
ring_y = [q - (JOINT - .0200) for q in SB_Y]
in_e = lambda x, z: V(LC * (x - CX) - LS * (z - CZ), LS * (x - CX) + LC * (z - CZ))      # van to the engine's frame: away from the block, up along the engine
ax_ = in_e(DX, DZ)
sb = join(sb, scyl((ring_y[0], ax_[1], ax_[0]), (ring_y[1], ax_[1], ax_[0]), .0430, e=.001), [splate([(y - .004, -.030), (y + .004, -.030), (y + .004, ax_[1] - .024), (y - .004, ax_[1] - .024)], BF + .0050, ax_[0] - .030, 'xy', .0015) for y in (ring_y[0] + .004, ring_y[1] - .004)], splate([(-.002, BF + .0060), (-.058, BF + .0060), (ax_[1] - .034, ax_[0] - .022), (ax_[1], ax_[0]), (ax_[1] + .030, ax_[0] - .024)], ring_y[0] + .0030, ring_y[1] - .0030, 'yz', .002), k=.006)
sb = put_b(thin(cast(sb, .0018, .0002), 4200))
snap_y = SB_Y[1] - .0030
sb = sb + U(cyl((DX, sum(SB_Y) / 2 + .001, DZ - .036), (DX, sum(SB_Y) / 2 + .001, DZ - .0480), .0095, n=28))
Yc = lambda y0, y1, r, n=56: cyl((DX, y0, DZ), (DX, y1, DZ), r, n=n)
sb -= U(Yc(SB_Y[0] - .02, SB_Y[1] + .02, .0325), Yc(SB_Y[0] + .0035, SB_Y[1] + .02, .0360), Yc(snap_y - .0009, snap_y + .0009, .0382), cyl((DX, sum(SB_Y) / 2 + .001, DZ - .060), (DX, sum(SB_Y) / 2 + .001, DZ - .030), .0040, n=16),
        rev([(0, 0), (.0445, 0), (.0445, .0450), (.0365, .0620), (.0300, .0800), (.0300, .1100), (0, .1100)], (DX, SB_Y[1], DZ), (0, 1, 0), 56), Yc(SB_Y[0] - .04, SB_Y[0], .0445))
sb -= put_b(U([cyl((*p, 0), (*p, .3), .0053, n=20) for p in BO], [cyl((*p, BF + t), (*p, .3), .0125, n=28) for p, t in zip(BO, BT)], cyl((.2306, .0695, 0), (.2306, .0695, .3), .0045, n=18), [cyl((y, .0028, 0), (y, .0028, .3), .0026, n=14) for y in (.201, .321)], cyl((.2634, -.0400, 0), (.2634, -.0400, BF + .0065), .0115, n=24), box((.25, 0, BF - .05), (.4, .4, .1))))
clip_ = (Yc(snap_y - .0007, snap_y + .0007, .0378) - Yc(snap_y - .01, snap_y + .01, .0335)) - box((DX, snap_y, DZ - .0360), (.0140, .01, .0100))
bs = [CRANK * [1, 0, 1] + [0, JOINT - .0200, 0] + RAKE @ V(*p, BF + t) for p, t in zip(BO, BT)]
T_ = lambda pid, name, geo, ex, **k: P(pid, name, 'Transmission', geo, ex=ex, **k)
T_('shaft_bracket', 'Drive shaft bearing bracket', [(sb, 'alu_rough'), (clip_, 'steel')], (.18, .10, -.16), fn='Carries the long inner end of the right driveshaft on a ball bearing, so both halves outside of it can be about equally long.',
  note='Outline and holes are traced from Toyota’s picture (RM915E 14-152), and its three holes fit three bosses on the rear side of the bench’s block; 64 N·m each. That is the US Camry of 2002. The parts list of this van has no such bracket by itself: there the ring is part of the bracket of the rear mount (see there). The small ear on top has no bolt in the picture. The ring stands on the differential’s axis (DX, DZ). A snap ring and one bolt from below (32 N·m, always a new one; 30-10) hold the bearing.',
  seats={0: bs})
# filler tube and gauge (35013-07010, 35103-08020): straight up from the case, then over to the front of the engine bay. Its way was searched for with 15 mm of air all round
AT = [(-.3180, -.3045, .3520), (-.3180, -.3045, .3900), (-.3205, -.3090, .4200), (-.3260, -.2985, .4600), (-.3290, -.2660, .4950), (-.3414, -.2302, .5289), (-.3631, -.1920, .5560), (-.3797, -.1512, .5790), (-.3877, -.1165, .6080), (-.3915, -.0900, .6480), (-.3950, -.0655, .6860), (-.4010, -.0440, .7200)]
ap = catmull(AT, 6)
au_ = unit(V(*AT[-1]) - V(*AT[-2]))
atb = V(*AT[-1])
ats = V(-.2655, -.3010, .4560)                                                          # its strap is bolted to the front of the case
atube = U(pipe(AT, .0088, 18, 6) - pipe(AT, .0074, 16, 6), turn([(.0074, -.0040), (.0092, -.0040), (.0120, .0100), (.0125, .0240), (.0112, .0240), (.0106, .0110), (.0074, .0010)], atb, au_, 28), turn([(.0088, .0084), (.0108, .0084), (.0108, .0109), (.0088, .0109)], V(*AT[0]), (0, 0, 1), 24),
          M.batch_hull([rbox(ats + V(-.0014, 0, 0), (.0028, .0300, .0260), .0010, 5), cyl(ats + V(-.0028, 0, 0), ats, .0130, n=24)]) - cyl(ats - V(.02, 0, 0), ats + V(.02, 0, 0), .0048, n=16),
          M.batch_hull([rbox(ats + V(-.0014, .0080, .0125), (.0028, .0140, .0024), .0008, 4), rbox((-.3262, -.2990, .4600 + .0085), (.0100, .0140, .0024), .0008, 4)]), turn([(.0087, -.0050), (.0104, -.0050), (.0104, .0050), (.0087, .0050)], V(-.3264, -.2968, .4630), unit(V(-.05, .55, .80)), 22))
blade = pipe([V(*q) for q in AT[::-1]][:-1] + [(-.3180, -.3045, .3300)], .0022, 8, 4)
agrip = U(turn([(.0, .0180), (.0070, .0180), (.0070, .0250), (.0140, .0250), (.0140, .0310), (.0060, .0330), (0, .0330)], atb, au_, 26), M.batch_hull([rbox(atb + au_ * .0420 + V(0, s * .0130, 0), (.0070, .0080, .0160), .0030, 6) for s in (-1, 1)]) - M.batch_hull([rbox(atb + au_ * .0425 + V(0, s * .0070, 0), (.0200, .0060, .0080), .0025, 5) for s in (-1, 1)]))
PARTS['trans_case']['geo'][0] = (PARTS['trans_case']['geo'][0][0] + cyl((-.3180, -.3045, .3420), (-.3180, -.3045, .3600), .0140, .0125, 26) - cyl((-.3180, -.3045, .3200), (-.3180, -.3045, .38), .0091, n=24), PARTS['trans_case']['geo'][0][1])      # the socket it stands in
PARTS['trans_case']['geo'][0] = (PARTS['trans_case']['geo'][0][0] + (cyl(ats + V(.0002, 0, 0), ats + V(.0200, 0, 0), .0120, n=22) - cyl(ats, ats + V(.0160, 0, 0), .0042, n=14)), PARTS['trans_case']['geo'][0][1])
P('atf_tube', 'Transmission dipstick and filler tube', 'Transmission', [(atube, 'dark_steel'), (blade, 'steel'), (agrip, 'orange')], ex=(-.30, .10, .75), fn='Shows the level of the transmission fluid, and is the only way to fill it.', note='After Toyota’s own drawings of tube 35013-07010 and gauge 35103-08020. The engine bay photo shows its orange grip in front of the engine; how it runs down to the case is estimated, with 15 mm of room all round.', seats={0: [ats - V(.0028, 0, 0)]})
# which way the bolt heads of each group in seats look (service.py: *)
z_, y_ = V(0, 0, 1), V(0, 1, 0)
for k_, w_ in dict(atf_tube=(V(-1, 0, 0),), mount_left=(V(side_l(-1)[0], 0, side_l(-1)[1]), V(side_l(1)[0], 0, side_l(1)[1]), -y_, -z_), mount_damper=(V(-1, 0, 0), z_), mount_front=(FR[:, 0], z_, z_), mount_rear=(rn, z_), control_rod=(z_, z_, -y_), bell_cover=(y_, -RAKE[:, 1]), shaft_bracket=(RAKE[:, 2],)).items():
    PARTS[k_]['ways'] = list(w_)

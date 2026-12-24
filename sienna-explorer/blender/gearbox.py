"""Four-speed automatic transaxle, engine mounts and the bearing bracket of the right driveshaft, made to fit the finished engine of the bench (blender/lab).

data/engine/in_van.json says where the engine stands. The gearbox leans with it: its axis is the bench's crankshaft, and its bolts, dowels and starter seat are taken from the bench's block and starter.
The differential's axis (DX, DZ) stands level with the wheels and 8 mm behind the front axle line. Right on that line the right shaft would cut into the block's rear corner and nearly touch the right engine mount; the 8 mm tilt the shafts by one degree. The driveshafts and the bearing bracket follow these two numbers.

RM915E is Toyota's repair manual for the Camry with this engine. Page 14-153 shows the gearbox from outside and 14-152 the mounts and the front frame; no page of the Sienna itself was found."""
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
DX, DZ = .008, .334                                                                  # differential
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


# ---- transaxle --------------------------------------------------------------------------------------------------
# Drawn round a crankshaft at x -.175, z .425 with the joint to the block at y .008, and moved into the van as a whole (MOVE) at the end of this section.
XC, ZC, MATE = -.175, .425, .008
MOVE = V(CRANK[0] - XC, JOINT - MATE, CRANK[2] - ZC)
LC, LS = math.cos(math.radians(LEAN)), math.sin(math.radians(LEAN))
of_ = lambda x, z: V(XC + LC * x + LS * z, ZC - LS * x + LC * z)                       # a point of the bench's crank frame (x to the rear bank, z up along the engine), leaned
CK, DF = (XC, ZC), (DX - MOVE[0], DZ - MOVE[2])
sp = V(*DF) - V(*CK)
s_ = (sp @ sp + .125 ** 2 - .108 ** 2) / (2 * math.hypot(*sp))
KS = tuple(float(q) for q in V(*CK) + (sp * s_ + V(-sp[1], sp[0]) * math.sqrt(.125 ** 2 - s_ ** 2)) / math.hypot(*sp))      # counter shaft: 125 mm from the crankshaft, 108 mm from the differential, above the line between them
(DX_, DZ_), (KX, KZ) = DF, KS
T = lambda pid, name, geo, en, **k: P(pid, name, 'Transmission', geo, en=en, ex=V(-.10, -.18, .45) + .55 * np.array(en, float), **k)
cr = lambda a, r, y, c=CK: V(c[0] + r * math.cos(math.radians(a)), y, c[1] + r * math.sin(math.radians(a)))      # point around a shaft: 0 rearward, 90 up
ys_ = lambda c, y0, y1, r, r1=None, e=.0015: scyl((c[0], y0, c[1]), (c[0], y1, c[1]), r, r1, e)       # the same round bar along a shaft, for casting ...
yc = lambda c, y0, y1, r, r1=None, n=32: cyl((c[0], y0, c[1]), (c[0], y1, c[1]), r, r1, n)            # ... and for machining
big = lambda cs: [tuple(p) for p in max(cs.to_polygons(), key=len)]

# what the bench gives: the block's eight bolts, two dowels and rear outline (lab/block.py), the starter's pinion axis, motor axis and two eyes (lab/starter.py)
BELT = [of_(*p) for p in ((-.0277, .1765), (.0827, .1557), (.1365, .1077), (.1447, .0890), (.1580, -.0590), (-.1617, -.0510), (-.1715, -.0095), (-.1602, .0772))]
DOWEL = [of_(*p) for p in ((-.1685, .0173), (.0488, .1608))]
BELL = [of_(x * .001, z * .001) for x, z in ((169, -74), (169, -54), (161, -46), (159, -38), (160, 6), (156, 36), (150, 56), (150, 79), (155, 90), (149, 102), (148, 110), (139, 120), (127, 119), (95, 146), (94, 160), (86, 168), (55, 168), (38, 170), (13, 174), (6, 183), (-14, 182), (-29, 188), (-42, 179), (-64, 174), (-88, 161), (-108, 166), (-130, 166),
                                                 (-153, 154), (-167, 136), (-167, 88), (-171, 78), (-168, 68), (-183, -9), (-173, -24), (-173, -48), (-163, -74))]
SA, SM, eyes, SFACE = of_(-.1776, .0103), of_(-.2124, .0619), [of_(-.1392, .0538), of_(-.2051, -.0385)], -.0883      # SFACE: the starter's mounting face
OWN, BACK = [0, 1, 2, 3, 5, 7], {4: JOINT + .0357, 6: JOINT + .0340}                               # six bolts go in from the gearbox; two only fit from the engine: one hides behind the differential, one lies in the starter's pocket. y of their heads on the block's flange, in the van
SEAT = -.0275                                                                         # the bolt heads sit behind the ring gear: only there is room for them this close to it
LUG = [of_(-.0722, -.1524), of_(.0792, -.1484)]                                       # the two bolts through the oil pan's legs, as in lab/oil.py (RM836U 40-26 shows this joint face-on twice, good to about 4 mm) but 0.4 mm further out, within the play of the pan's holes: the threads keep a wall to the bell
PANW = [of_(x * .001, z * .001) for x, z in ((-164, -50), (-163, -70), (-156, -83), (-149, -95), (-138, -110), (-118, -130), (-100, -146), (-88, -156), (-80, -163), (-70, -166.5), (-61, -163), (-54, -154), (-48, -142), (-47, -105),
                                                 (52, -105), (54, -146), (61, -156), (70, -161.5), (79, -163.5), (87, -161), (95, -155), (108, -145), (126, -129), (140, -113), (148, -105), (160, -97), (161.5, -76), (166, -70), (166, -50))]      # outline of the pan's face on this joint (WALL in lab/oil.py): the case is as wide there
LAND = .1632                                                                          # so near the crankshaft the bell may reach in at those bolts and still slide off over the ring gear (162.5 mm)
UC = [of_(-.0190, -.1655), of_(.0420, -.1625)]                                        # screws of the under cover: the two small holes between those bolts in RM836U, the front one moved out 1.5 mm to clear the ring gear
BM = [(a, .1235) for a in (-150, -127, -104, -79, -36, -4)]                              # bolts of the gearbox mount on the driver's end, as angle and radius round the crankshaft
FM = [(-.012, -.034), (-.044, -.034), (-.028, -.068)]                                  # bolts of the front mount: y, height from the crankshaft
RM = [(-.015, .008), (-.043, .008), (-.029, -.026)]                                    # and of the rear mount
FX, RX = XC - .1765, XC + .1790                                                       # the faces they press on

# case: bellhousing, gear case and differential bulge in one casting, open below where the pan bolts on
rail = [(XC - .1235, -.386), (XC + .0635, -.386), (XC + .0635, -.232), (XC + .0220, -.165), (XC + .0220, -.134), (XC - .1235, -.134)]
rim = fillet(merge(disc(.1725, CK, 72), [outline(BELL), outline(PANW), disc(.0140, DOWEL[0])] + [disc(.0125, p) for p in BELT] + [disc(.0145, p) for p in LUG] + [disc(.0080, p) for p in UC]), .008, 8)
pad = merge(ear(eyes[0], SA, .0125, .0320), [ear(eyes[1], SA, .0125, .0320)])
tcs = join(splate(big(rim.simplify(3e-4)), -.0045, .0100, 'xz', .003), ys_(CK, .010, SEAT - .0010, .1725), ys_(CK, SEAT + .0010, -.052, .1585, .1450), ys_(CK, -.050, -.126, .1450, .1330), ys_(CK, -.110, -.394, .1130, .1105, .003),
           ys_(DF, -.004, -.050, .040), ys_(DF, -.040, -.162, .0915, .0915, .006), ys_(DF, -.155, -.232, .0780, .0510), ys_(DF, -.210, -.280, .0385, .0350), ys_(KS, -.100, -.300, .0560, .0560, .004), ys_(KS, -.300, -.364, .0650, .0645, .004), k=.012)
tcs = join(tcs, ys_(SA, .010, SFACE - .003, .0330), splate(big(pad.simplify(2e-4)), SFACE + .0190, SFACE - .003, 'xz', .002), [srod((*q[:1], SFACE + .012, q[1]), cr(math.degrees(math.atan2(*(q - CK)[::-1])), .1440, -.030), .0060) for q in map(np.asarray, eyes)], splate(rail, .2840, .340, 'xy', .003, -.0070), k=.010)
tcs = join(tcs, splate(rail, .2840, .2930, 'xy', .002), k=.004)
tcs = join(tcs, [ys_(p, .010, SEAT - .0020, .0125) for p in BELT], [ys_(p, .010, -.0170, .0130) for p in LUG], [ys_(p, .010, -.0070, .0080) for p in UC], sbox((FX + .0190, -.028, ZC - .0530), (.040, .060, .062), .004), sbox((RX - .0190, -.029, ZC - .0060), (.040, .058, .060), .004), k=.007)
tcs = join(tcs, [ys_(cr(a, r, 0)[[0, 2]], -.3500, -.3960, .0118) for a, r in BM], k=.008)
tcs = join(tcs, [ys_(CK, y - .003, y + .003, .1190) for y in (-.165, -.225, -.285, -.345)], [srod(cr(a, .1140, -.125), cr(a, .1120, -.392), .0044) for a in range(48, 230, 26)], [srod(cr(a, .1500, -.036), cr(a, .1160, -.150), .0052) for a in (32, 62, 92, 120, 205, 240)],
           [srod(cr(a, .0910, -.050, DF), cr(a, .0720, -.185, DF), .0045) for a in (15, -20, -55, -90)], [srod(cr(a, .0545, -.110, KS), cr(a, .0550, -.310, KS), .0042) for a in (-25, 15, 50)], [ys_(KS, y - .003, y + .003, .0600) for y in (-.165, -.225, -.285)], k=.006)
tcs = join(tcs, scyl((XC - .062, -.255, ZC + .075), (XC - .079, -.255, ZC + .103), .0170), scyl((XC - .095, -.195, ZC - .020), (XC - .127, -.195, ZC - .024), .0270, .0250), [scyl((XC - .095, y, ZC + .020), (XC - .124, y, ZC + .022), .0110) for y in (-.315, -.350)],
           scyl((XC + .042, -.315, ZC + .085), (XC + .052, -.315, ZC + .122), .0150), scyl((KX + .012, -.342, KZ + .045), (KX + .018, -.342, KZ + .078), .0120), [scyl((XC + x, y, ZC + .085), (XC + x, y, ZC + .122), .0120) for x, y in ((-.045, -.372), (.012, -.372), (-.016, -.330))],
           [scyl(cr(a, .100, y), cr(a, .1360, y), .0085) for a, y in ((104, -.155), (104, -.212), (76, -.155), (76, -.212))], scyl((DX_, -.135, DZ_ - .072), (DX_, -.135, DZ_ - .0935), .0130), k=.006)
tcs = thin(cast(tcs, .0030, .0004), 6000) ^ box((XC, -.1935, .40), (.7, .403, .8))
tcs -= box((FX - .0200, -.028, ZC - .0530), (.0400, .0640, .0660)) + box((RX + .0200, -.029, ZC - .0060), (.0400, .0620, .0640))      # the two mounts' faces, cut flat
tcs -= U(rev([(0, -.02), (.1645, -.02), (.1645, .0225), (.1500, .0240), (.1370, .042), (.1360, .070), (.1310, .080), (.1235, .094), (.1110, .108), (.0900, .1155), (.0420, .1170), (.032, .145), (0, .145)], (XC, 0, ZC), (0, -1, 0), 72), yc(CK, -.142, -.390, .1045, n=56), yc(KS, -.121, -.3320, .0480), yc(KS, -.3312, -.359, .0595), yc(DF, -.100, -.120, .0370), yc(DF, -.116, -.159, .0878, n=48), yc(DF, -.150, -.215, .0600, .0520), yc(DF, -.210, -.230, .0370), yc(DF, .02, -.300, .0215, n=28), yc(DF, -.2730, -.30, .0290),
         yc(SA, -.0040, -.0460, .0262), yc(SA, -.0440, SFACE - .01, .0262), yc(SA, -.0720, SFACE - .01, .0300), ext(outline([(XC - .1125, -.377), (XC + .0525, -.377), (XC + .0525, -.143), (XC - .1125, -.143)], .010), .2370, .3234, 'xy'), box((XC - .030, -.260, .2745), (.20, .262, .0200)))
tcs += U([yc(p, MATE, y, r) for q, y, r in ((LUG, -.0150, .0110), (UC, -.0060, .0065)) for p in q]) - yc(CK, .02, -.05, LAND, n=180)      # the bell is bored to 164.5 mm; it reaches in to LAND round the four threads
tcs -= U([yc(of_(-.0277, .2372), .02, -.07, .0500, n=64)], [yc(BELT[i], .02, -.05, .0065, n=16) for i in OWN], [yc(BELT[i], SEAT, -.0700, .0142, n=20) for i in OWN], [yc(BELT[i], .02, y, .0051, n=16) for i, y in ((4, -.0140), (6, -.0035))], [yc(p, .02, -.0040, .00508, n=16) for p in DOWEL], [yc(p, .02, -.0110, .0042, n=20) for p in LUG], [yc(p, .02, -.0050, .0025, n=12) for p in UC], [yc(p, SFACE + .0165, SFACE - .01, .0042, n=14) for p in eyes],
         ext(grow2(pad, .0015), -.1300, SFACE, 'xz'), yc(SA, -.0860, -.2000, .0350), yc(SM, SFACE, -.2350, .0410), yc(of_(-.1371, .0077), -.0925, -.1280, .0092), [cyl((FX - .01, y, ZC + z), (FX + .0150, y, ZC + z), .0042, n=14) for y, z in FM], [cyl((RX - .0150, y, ZC + z), (RX + .01, y, ZC + z), .0042, n=14) for y, z in RM],
         [yc(cr(a, r, 0)[[0, 2]], -.3780, -.41, .0042, n=14) for a, r in BM], [cyl(q, q - [0, 0, .02], .0030, n=10) for q in [V(XC + x, y, ZC + .1225) for x, y in ((-.045, -.372), (.012, -.372), (-.016, -.330))]], [cyl(cr(a, .1200, y), cr(a, .1400, y), .0036, n=10) for a, y in ((104, -.155), (104, -.212), (76, -.155), (76, -.212))])
tcs -= rev([(0, .2800), (.0465, .2800), (.0465, .3480), (.0340, .3800), (.0340, .41), (0, .41)], (DX_, 0, DZ_), (0, -1, 0), 40)      # room for the left driveshaft's inner joint
tcs = tcs.simplify(6e-5)
endc = turn([(0, .392), (.1105, .392), (.1105, .3970), (.0960, .3990), (.0920, .4025), (.0300, .4025), (.0270, .4045), (0, .4045)], (XC, 0, ZC), (0, -1, 0), 56) + U([box(cr(a, .0600, -.4030), (.0600, .0030, .0036), rot('y', -a)) for a in range(0, 360, 45)])
lever = V(XC - .079, -.255, ZC + .103)
ld = V(-.52, 0, .854)
bits = [(endc, 'alu_rough'), (U([hexhead(cr(a, .1035, -.3978), (0, -1, 0), .009) for a in range(15, 375, 60)]), 'steel'), (U(cyl(lever - ld * .004, lever + ld * .009, .0230, n=20), M.batch_hull([cyl(lever + ld * .001 + V(0, y, 0), lever + ld * .008 + V(0, y, 0), .0080, n=12) for y in (-.034, 0)])), 'black'),
        (U(cyl(lever, lever + ld * .026, .0060, n=12), hexhead(lever + ld * .0200, ld, .013), M.batch_hull([cyl(lever + ld * .0165 + V(.854, 0, .52) * t, lever + ld * .0200 + V(.854, 0, .52) * t, r, n=12) for t, r in ((0, .0110), (-.046, .0080))]), cyl(lever + ld * .0165 - V(.854, 0, .52) * .046, lever + ld * .0290 - V(.854, 0, .52) * .046, .0040, n=10)), 'steel'),
        (U([U(cyl((XC - .122, y, ZC + .0219), (XC - .133, y, ZC + .0226), .0105, n=6), cyl((XC - .130, y, ZC + .0224), (XC - .152, y, ZC + .0238), .0058, n=12), cyl((XC - .144, y, ZC + .0233), (XC - .147, y, ZC + .0235), .0070, n=12)) for y in (-.315, -.350)]), 'steel'),
        (U(rev([(.0216, 0), (.0290, 0), (.0290, .0065), (.0250, .0075), (.0216, .0050)], (DX_, -.2735, DZ_), (0, -1, 0), 40), rev([(.0152, 0), (.0216, 0), (.0216, .0070), (.0152, .0050)], (DX_, -.0050, DZ_), (0, -1, 0), 40)), 'rubber'), (U(rev([(0, 0), (.0235, 0), (.0235, .0020), (.0205, .0020), (.0195, .0012), (0, .0012)], (XC - .1265, -.195, ZC - .024), (-1, 0, -.12), 24), cyl((DX_, -.135, DZ_ - .0880), (DX_, -.135, DZ_ - .0935), .0088, n=20), cyl((DX_, -.135, DZ_ - .0935), (DX_, -.135, DZ_ - .0995), .0115, n=6)), 'dark_steel')]
bits += socket((XC + .0515, -.315, ZC + .1200), (.26, 0, .966), (0, 1, 0), .024, .018, .020, 5) + socket((KX + .0178, -.342, KZ + .0765), (.18, 0, .98), (0, 1, 0), .014, .011, .017, 2)
T('trans_case', 'Transaxle case', [(tcs, 'alu_rough')] + bits, (0, -.34, 0), fn='Houses the four-speed automatic and the differential in one aluminum case.',
  note='A Toyota bulletin for 2003 covers the A541E; other listings say A540E. Check the code on a real van. Bolts, dowels and starter seat fit the finished engine, and the case leans back with it. Two of the eight bolts go in from the engine side; Toyota’s picture shows one of them there, with 46 instead of 64 N·m. Its outside follows Toyota’s picture (RM915E 14-153) by eye. That the fluid pan hangs level, and how the two shafts behind the crankshaft are spaced, are assumptions. Two more bolts come through the legs of the oil pan from the engine side, with 37 N·m (RM915E 14-153). Their places are read off Toyota’s two face-on views of the U140E’s housing (RM836U 40-26), good to about 4 mm; M10 x 30 is by eye. There the bell comes within 1 mm of the ring gear. The U140E’s reaches further in; its starter stands nearer to the crankshaft, so its ring gear is probably smaller.',
  seats={0: [(*BELT[i][:1], SEAT, BELT[i][1]) for i in OWN], 1: [(BELT[i][0], y - MOVE[1], BELT[i][1]) for i, y in BACK.items()], 2: [(p[0], MATE + .0140, p[1]) for p in LUG], 3: [(DX_, -.135, DZ_ - .0935)]})      # 2: in the pan's legs, 14 mm thick


def cog(c, y0, y1, rp, n, bore=.010, twist=0., phase=0., inner=False):
    """Gear on a shaft along y; rp is the pitch radius, phase the angle of one tooth at y0. inner=True returns the cutter for an internal gear of the same pitch circle."""
    m, q = 2 * rp / n, 2 * math.pi / n
    ra, rf = rp + m * (1.12 if inner else .92), rp - m * (.92 if inner else 1.12)
    pts = [(r * math.cos(phase + q * (i + f)), r * math.sin(phase + q * (i + f))) for i in range(n) for r, f in ((rf, -.35), (ra, -.15), (ra, .15), (rf, .35))]
    cs = CS([pts]) if inner or not bore else CS([pts]) - disc(bore, n=20)
    return cs.extrude(y1 - y0, 0, twist).transform(np.array([[1, 0, 0, c[0]], [0, 0, 1, y0], [0, 1, 0, c[1]]], float))


def mate(p1, r1, n1, th, r2):
    """Phase of a gear (pitch radius r2) that meshes with one whose tooth stands at angle p1, when its centre lies in direction th."""
    return th + math.pi - ((p1 - th) * r1 + math.pi * r1 / n1) / r2


def rollers(c, y0, y1, r0, r1, n=12):
    """Roller bearing: inner race, rollers, outer race."""
    w, k = y1 - y0, r1 - r0
    race = lambda a, b: yc(c, y0, y1, r0 + k * b, n=22) - yc(c, y0 - .001, y1 + .001, r0 + k * a, n=20)
    return U(race(0, .28), race(.76, 1), [yc(q[[0, 2]], y0 + w * .12, y1 - w * .12, k * .29, n=6) for q in (cr(a, r0 + k * .52, 0, c) for a in np.linspace(0, 360, n + 1)[:-1])])


# under cover (RM915E 14-153): a sheet between the two legs of the oil pan. Three ribs, side edges turned up, a foot with two screws, and a lip under the rim of the bell. The converter's bolts are reached behind it
flat = lambda q, y0, y1: ext(outline([of_(x * .001, z * .001) for x, z in q]), y0, y1, 'xz')
bar = lambda x, z0, z1, w, h: M.batch_hull([cyl((of_(x, z)[0], MATE + .0020, of_(x, z)[1]), (of_(x, z)[0], MATE + h, of_(x, z)[1]), w, w * .55, 12) for z in (z0, z1)])
foot = tcs.trim_by_plane([0, 1, 0], MATE - .0085).transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]]).project().simplify(2e-4)
foot = CS([max(foot.to_polygons(), key=lambda q: CS([q]).area())])                             # outline of the rim as it is cast, seen along the crankshaft
span = outline([of_(x, z) for x, z in ((-.0370, -.1490), (.0470, -.1490), (.0530, -.1560), (.0530, -.2), (-.0370, -.2))])
uc = flat(((-39, -107), (44, -107), (49, -113), (49, -148), (47, -150.5), (-37, -150.5), (-44, -148), (-44, -113)), MATE + .0012, MATE + .0026) + ext(grow2(foot, .0010, 8) ^ span, MATE, MATE + .0014, 'xz') + ext((grow2(foot, .0024, 8) - grow2(foot, .0010, 8)) ^ span, MATE - .0070, MATE + .0014, 'xz')
uc += U([bar(x, -.1165, -.1455, .0032, .0058) for x in (-.0215, .0035, .0265)] + [bar(x, -.1155, -.1455, .0022, .0050) for x in (-.0416, .0466)] + [flat(((-33, -108.5), (38, -108.5), (38, -112.5), (-33, -112.5)), MATE + .0020, MATE + .0040)])
uc -= U([yc(p, 0, .1, .0033, n=14) for p in UC])
T('bell_cover', 'Bell housing under cover', [(uc.simplify(5e-5), 'dark_steel')], (0, -.10, -.30), fn='Closes the bell housing from below. The bolts of the torque converter are reached through this opening.', note='Toyota calls it the flywheel housing under cover and gives two bolts with 7.8 N·m. Ribs, turned edges, foot and screws follow the picture in RM915E 14-153. The screws stand where RM836U 40-26 shows two small holes in the U140E’s housing, good to about 4 mm. The size follows the gap between the legs of the oil pan. The lip under the bell and the thickness are by eye.', seats={0: [(p[0], MATE + .0014, p[1]) for p in UC]})

# torque converter: two pressed shells welded at the rim, six drive lugs in front, pump drive hub behind. The lugs touch the pads of the bench's flex plate
CY = -.0160
tcv = rev([(0, -.0075), (.0150, -.0075), (.0160, -.0065), (.0170, .0090), (.0550, .0110), (.0600, .0140), (.1120, .0140), (.1225, .0170), (.1276, .0250), (.1284, .0360), (.1284, .0465), (.1300, .0480), (.1300, .0505), (.1268, .0520), (.1262, .0600), (.1200, .0760), (.1060, .0890), (.0850, .0955), (.0830, .0945), (.0630, .0965), (.0460, .0945), (.0340, .0990), (0, .0990)], (XC, CY, ZC), (0, -1, 0), 72)
turnc = [30 - LEAN + 60 * i for i in range(6)]                                       # where the flex plate's six pads stand with cylinder 1 at the top
lugs = [cr(a, .1188, -.0120) for a in turnc]
tcv += U([M.batch_hull([cyl(p, p - [0, .0060, 0], .0105, n=20), box(cr(a, .1090, -.0300), (.0100, .0060, .0300), rot('y', -a))]) for p, a in zip(lugs, turnc)]) - U([yc(q[[0, 2]], -.01, -.0230, .0043, n=14) for q in lugs])
tcv += box(cr(75, .1290, CY - .0305), (.0030, .0140, .0260), rot('y', -75))
tcv -= yc(CK, -.060, -.2, .0190, n=28)
sleeve = rev([(.0205, .0900), (.0265, .0900), (.0265, .1190), (.0205, .1190)], (XC, CY, ZC), (0, -1, 0), 40) - box((XC, CY - .1160, ZC), (.0600, .0120, .0100))
T('torque_converter', 'Torque converter', [(tcv, 'steel'), (sleeve, 'machined')], (0, -.16, 0), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='A fluid coupling. It lets the engine idle while the van stands still and multiplies torque from rest.', note='Its six lugs stand on the pads of the flex plate, 237.6 mm apart. Toyota gives 41 N·m for the bolts and puts a green one in first (RM915E 14-170). Depth and shape of the shells by eye.', seats={0: [tuple(q) for q in lugs]})

# gear trains: three planetary sets on one shaft, then the counter drive gear. Tooth counts are chosen to mesh, not published ones
RP, NR, NS, NP = .0875, 48, 18, 15
RS, RL = RP * NS / NR, RP * NP / NR
gs, pl = [yc(CK, -.100, -.380, .0125, n=20), yc(CK, -.352, -.327, .0210, n=24), cog(CK, -.140, -.112, .0145, 16, 0)], []
for y in (-.165, -.235, -.305):
    th = [math.radians(a) for a in (17, 137, 257)]
    ph = [mate(0, RS, NS, t, RL) for t in th]
    gs.append(yc(CK, y - .014, y + .014, .0955, n=36) - yc(CK, y - .02, y - .0125, .0925, n=30) - cog(CK, y - .02, y + .02, RP, NR, twist=0, phase=th[0] + (ph[0] - th[0]) * RL / RP, inner=True))
    gs.append(cog(CK, y - .012, y + .012, RS, NS, 0))
    ctr = [cr(math.degrees(t), RS + RL, 0) for t in th]
    pl += [cog(q[[0, 2]], y - .011, y + .011, RL, NP, .0060, phase=p) for q, p in zip(ctr, ph)]
    gs.append(ext(fillet(merge(disc(.030, CK), [ear(q[[0, 2]], CK, .0150, .0260, 10) for q in ctr]), .008, 6), y + .0125, y + .0160, 'xz') + U([yc(q[[0, 2]], y - .0140, y + .0140, .0055, n=12) for q in ctr]))
RD, RV, ND, NV = .125 * 9 / 16, .125 * 7 / 16, 45, 35
kd = math.atan2(KZ - ZC, KX - XC)
drive = cog(CK, -.352, -.332, RD, ND, .018, 8) - U([rev([(.030, 0), (.058, 0), (.056, .005), (.032, .005)], (XC, y, ZC), (0, d, 0), 20) for y, d in ((-.3521, 1), (-.3319, -1))])
T('planetary', 'Planetary gear sets', [(U(gs, drive), 'machined'), (U(pl), 'steel')], (0, -.62, .0), fn='Sun, planet and ring gears. Clutches and bands lock different members to make each ratio.', note='Internal arrangement and tooth counts are simplified.', seats={0: [tuple(cr(a, .0245, -.352)) for a in (60, 240)]})

# clutch packs: steels keyed to the drum, lined plates keyed to the hub, held by a snap ring
tabs = lambda r0, r1, n, f: CS([[(r * math.cos(2 * math.pi * (i + q) / n), r * math.sin(2 * math.pi * (i + q) / n)) for i in range(n) for r, q in ((r0, 0), (r1, .06), (r1, f - .06), (r0, f))]]).translate(CK)
steels, lined, drums = [], [], []
for y in (-.2140, -.2840):
    for i in range(3):
        steels.append(ext(tabs(.0885, .0925, 12, .5) - disc(.0620, CK), y + .0010 + i * .0054, y + .0032 + i * .0054, 'xz'))
        lined.append(ext(disc(.0875, CK, 28) - tabs(.0560, .0595, 12, .5), y + .0034 + i * .0054, y + .0062 + i * .0054, 'xz'))
    drums.append(ext(disc(.0970, CK, 36) - tabs(.0895, .0935, 12, .56), y - .0010, y + .0290, 'xz') + ext(disc(.0970, CK, 36) - disc(.0127, CK), y + .0250, y + .0290, 'xz') + ext(disc(.0700, CK, 32) - disc(.0400, CK), y + .0250, y + .0310, 'xz') - U([yc(cr(a, .0830, 0)[[0, 2]], y, y + .04, .0050, n=8) for a in range(0, 360, 60)]) - U([box(cr(a, .0950, y + .0100), (.0120, .0160, .0160), rot('y', -a)) for a in range(11, 371, 60)]))
    drums.append(ext(tabs(.0548, .0580, 12, .44) - disc(.0500, CK, 32), y - .0005, y + .0255, 'xz') + U([yc(cr(a, .0400, 0)[[0, 2]], y + .0080, y + .0255, .0050, n=6) for a in range(0, 360, 60)]))
    steels.append(ext(disc(.0930, CK, 32) - disc(.0880, CK, 32) - CS.square((.006, .02), True).translate((XC, ZC + .0905)), y - .0006, y + .0009, 'xz'))
T('clutches', 'Clutch packs', [(U(lined), 'friction'), (U(steels), 'steel'), (U(drums), 'dark_steel')], (0, -.86, .0), fn='Stacks of friction plates squeezed by fluid pressure to select a gear.', note='Two packs stand for the clutches and brakes of the real gearbox.', seats={0: [tuple(cr(a, .0740, -.2830)) for a in (30, 150, 270)]})

# counter shaft: driven gear, parking gear, final drive pinion, a tapered bearing at each end
MF = math.dist(KS, DF) / 39                             # half module that puts the 18-tooth pinion and 60-tooth ring gear exactly in mesh
kf = math.atan2(DZ_ - KZ, DX_ - KX)
driven = cog(KS, -.352, -.332, RV, NV, .013, -8 * ND / NV, mate(0, RD, ND, kd, RV)) - U([rev([(.022, 0), (.045, 0), (.043, .006), (.024, .006)], (KX, y, KZ), (0, d, 0), 20) for y, d in ((-.3521, 1), (-.3319, -1))]) - U([yc(cr(a, .0335, 0, KS)[[0, 2]], -.36, -.32, .0060, n=12) for a in range(0, 360, 60)])
park = ext(CS([[(KX + r * math.cos(a), KZ + r * math.sin(a)) for i in range(16) for r, q in ((.0360, .04), (.0450, .14), (.0450, .56), (.0360, .66)) for a in (2 * math.pi * (i + q) / 16,)]]) - disc(.013, KS), -.3310, -.3210, 'xz')
shaft = U(yc(KS, -.3535, -.1230, .0130, n=20), yc(KS, -.3325, -.2850, .0160, n=20), yc(KS, -.2905, -.1590, .0190, n=24), cog(KS, -.2900, -.2300, .0200, 18, 0), yc(KS, -.3545, -.3500, .0200, n=24), yc(KS, -.3330, -.3240, .0180, n=24))
T('countershaft', 'Counter shaft', [(U(shaft, park), 'machined'), (U(driven, cog(KS, -.1580, -.1345, MF * 9, 18, 0, 14, 0)), 'machined'), (U(rollers(KS, -.1335, -.1225, .0125, .0212), rollers(KS, -.3060, -.2930, .0155, .0275)), 'steel')], (.24, -.62, -.05), fn='Carries drive from the gear sets back to the differential.', seats={0: [(KX, -.3545, KZ)]})

# differential: ring gear bolted to a windowed case with the spider gears inside
bev = lambda p, d, r, n, h: place(CS([[(q * math.cos(2 * math.pi * (i + f) / n), q * math.sin(2 * math.pi * (i + f) / n)) for i in range(n) for q, f in ((r * .84, -.36), (r, -.14), (r, .14), (r * .84, .36))]]).extrude(h, 0, 0, (.62, .62)), p, frame(d))
dcs = rev([(0, .1125), (.0220, .1125), (.0220, .1200), (.0400, .1245), (.0680, .1245), (.0680, .1310), (.0540, .1310), (.0540, .1560), (.0500, .1800), (.0360, .2000), (.0280, .2130), (.0220, .2130), (.0220, .2270), (0, .2270)], (DX_, 0, DZ_), (0, -1, 0), 40)
dcs -= U(rev([(0, .1320), (.0360, .1320), (.0440, .1450), (.0440, .1750), (.0330, .1920), (0, .1920)], (DX_, 0, DZ_), (0, -1, 0), 32), yc(DF, 0, -.3, .0165, n=20), rbox((DX_, -.1700, DZ_), (.0480, .0360, .1400), .012, 8))
ring = cog(DF, -.1520, -.1310, MF * 30, 60, .0540, -14 * 21 / 23.5 * 18 / 60, mate(math.radians(14 * 6 / 23.5), MF * 9, 18, kf, MF * 30))      # the pinion starts 6 mm earlier
spid = [bev((DX_, y, DZ_), (0, d, 0), .0330, 16, .0130) for y, d in ((-.1390, -1), (-.1850, 1))] + [bev((DX_ + s * .0380, -.1620, DZ_), (-s, 0, 0), .0225, 10, .0140) for s in (1, -1)]
T('differential', 'Differential', [(U(ring), 'machined'), (dcs, 'iron'), (U(U(spid) - yc(DF, 0, -.3, .0155, n=16), cyl((DX_ - .0480, -.1620, DZ_), (DX_ + .0480, -.1620, DZ_), .0085, n=14)), 'machined'), (U(rollers(DF, -.1130, -.1010, .0215, .0365), rollers(DF, -.2280, -.2150, .0215, .0365)), 'steel')], (.42, -.16, -.12), fn='Splits torque between the front wheels and lets them turn at different speeds in a corner.', seats={0: [tuple(cr(a, .0600, -.1245, DF)) for a in (45, 135, 225, 315)]})


# valve body: two cast halves on a separator plate, spool bores across it, solenoids at the converter end
VX, VY = XC - .030, -.268
halves = [[(-.075, -.100), (.030, -.100), (.036, -.088), (.075, -.088), (.075, .030), (.060, .046), (.060, .084), (-.052, .084), (-.058, .070), (-.075, .066)], [(-.079, -.103), (.074, -.103), (.079, -.092), (.079, .040), (.064, .056), (.064, .078), (-.079, .078)]]
run = lambda *g, w=.0032: CS([list(orient(q).exterior.coords)[:-1] for q in (lambda u: u.geoms if hasattr(u, 'geoms') else [u])(unary_union([LineString(x).buffer(w, 2) for x in g]))]).translate((VX, VY))
vseat = [(-.066, -.090), (-.020, -.090), (.026, -.090), (.066, -.076), (.066, -.020), (.066, .022), (.050, .074), (-.004, .074), (-.066, .014), (-.066, -.040)]
bores = [(-.062, .0068), (-.036, .0074), (-.010, .0062), (.014, .0078), (.040, .0066)]
low = ext(soft(CS([halves[0]]).translate((VX, VY)), .005, 10), .2920, .3060, 'xy') + U([cyl((VX - .071, VY + y, .2955), (VX + .071, VY + y, .2955), r, n=14) for y, r in bores], [cyl((VX + x, VY + y, .2895), (VX + x, VY + y, .300), .0072, .0085, 10) for x, y in vseat])
low -= ext(run([(-.058, -.049), (.020, -.049), (.020, -.055)], [(.036, -.049), (.058, -.049)], [(-.050, -.023), (-.010, -.023)], [(.008, -.023), (.050, -.023)], [(-.056, .002), (-.030, .002)], [(-.014, .002), (.034, .002)], [(-.044, .027), (.044, .027)], [(-.040, .056), (.030, .056)], [(-.046, -.078), (-.046, -.091)], [(.004, -.078), (.004, -.088)]), .2900, .2985, 'xy') + U([cyl((VX + x, VY + y, .28), (VX + x, VY + y, .30), .0034, n=8) for x, y in vseat])
upp = ext(soft(CS([halves[1]]).translate((VX, VY)), .005, 10), .3076, .3230, 'xy') - ext(run([(-.060, -.070), (-.020, -.070), (-.020, -.030), (.030, -.030)], [(.050, -.070), (.010, -.070), (.010, -.050)], [(-.060, -.020), (-.060, .050), (-.020, .050)], [(.050, -.010), (.050, .040), (.010, .040), (.010, .000), (-.030, .000)]), .3170, .33, 'xy')
plugs = U([cyl((VX + s * .0705, VY + y, .2955), (VX + s * .0728, VY + y, .2955), r * .62, n=10) for y, r in bores for s in (-1, 1)], ext(soft(CS([halves[1]]).translate((VX, VY)), .004, 8), .3060, .3076, 'xy'), cyl((VX - .070, VY + .040, .2955), (VX - .0800, VY + .040, .2955), .0040, n=10), cyl((VX - .0765, VY + .040, .2955), (VX - .0785, VY + .040, .2955), .0056, n=10))
sols = [V(VX - .048 + i * .030, VY + .082, .2975 + .004 * (i % 2)) for i in range(4)]
sol = U([cyl(q, q + [0, .0250, 0], .0088, n=16) for q in sols], [box(q + [0, .0030, .0070], (.012, .003, .010)) for q in sols])
caps_ = U([cyl(q + [0, .0245, 0], q + [0, .0285, 0], .0094, n=16) for q in sols], [box(q + [0, .0225, -.0090], (.0085, .0100, .0060)) for q in sols])
wires = U([pipe([q + [0, .0180, -.0110], q + [.008, .010, -.0125], V(VX + .052, VY + .090, .2900 + .0012 * i), V(VX + .070, VY + .060 - .004 * i, .2905), V(VX + .0730, VY + .046 - .003 * i, .3000)], .0011, 4, 3) for i, q in enumerate(sols)])
T('valve_body', 'Valve body', [(U(low, upp), 'alu'), (plugs, 'steel'), (sol, 'dark_steel'), (caps_, 'black'), (wires, 'loom')], (0, -.34, -.24), fn='Hydraulic brain. Solenoids steer fluid to the right clutch.', note='Passages are drawn after valve bodies of this type, not traced from this one.', seats={0: [(VX + x, VY + y, .2895) for x, y in vseat]})


def tray(cs, levels, n=2):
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


# oil pan: pressed steel, bolt flange all round, ribs in the floor, drain plug in the low corner
prim = soft(grow2(CS([rail]), .0005), .012, 8)
inn = grow2(prim, -.0150, 8)
tray_ = lambda e, z: tray(inn, [(z, e), (.2800 + e, e), (.2785, e + .0010), (.2580 + e, .0040 + e), (.2550 + e, .0060 + e), (.2532 + e, .0100 + e)])
tp = ext(prim, .2812, .2828, 'xy') + tray_(0, .2828) - tray_(.0016, .2840)
tp += U([rbox((XC - .030 + x, y, .2532), (.0075, L, .0040), .0018, 6) for x, y, L in ((-.058, -.262, .190), (-.029, -.262, .190), (0, -.262, .190), (.029, -.285, .130))])
pseat = [(-.1165, -.379), (-.055, -.379), (.004, -.379), (.0565, -.379), (.0565, -.308), (.0565, -.240), (.0380, -.2030), (.0155, -.1415), (-.052, -.1415), (-.1165, -.1415), (-.1165, -.222), (-.1165, -.302)]
tp -= U([cyl((XC + x, y, .27), (XC + x, y, .29), .0034, n=10) for x, y in pseat])
dp = (XC + .0330, -.3520)
T('trans_pan', 'Transmission fluid pan', [(tp, 'dark_steel'), (ext(prim - grow2(prim, -.0125, 8), .2828, .2842, 'xy') - U([cyl((XC + x, y, .27), (XC + x, y, .29), .0034, n=8) for x, y in pseat]), 'friction'), (U(turn([(0, 0), (.0110, 0), (.0110, .0030), (0, .0030)], (*dp, .2535), (0, 0, -1), 20), cyl((*dp, .2510), (*dp, .2450), .0092, n=6)), 'steel'), (U([cyl((XC + x, y, .2540), (XC + x, y, .2620), .0100, n=16) for x, y in ((-.080, -.170), (-.080, -.350))]), 'iron')], (0, -.34, -.36), fn='Drains and refills at fluid service.', seats={0: [(XC + x, y, .2812) for x, y in pseat]})

# into the van
for p_ in [p for p in PARTS.values() if p['mod'] == __name__]:
    p_['geo'] = [(m.translate([float(c) for c in MOVE]), t) for m, t in p_['geo']]
    p_['seats'] = {k: [tuple(np.array(q) + MOVE) for q in v] for k, v in p_['seats'].items()}
    if isinstance(p_['tag'], dict) and 'c' in p_['tag']:
        p_['tag']['c'] = [float(a + b) for a, b in zip(p_['tag']['c'], MOVE)]
# Steel that lives in oil never rusts, so inside the gearbox it gets its own finish.
WET = {'machined': 'oiled', 'steel': 'oiled', 'dark_steel': 'oiled_dark', 'iron': 'oiled_dark'}
for p_ in ('planetary', 'clutches', 'countershaft', 'differential', 'valve_body'):
    PARTS[p_]['geo'] = [(m, WET.get(t, t)) for m, t in PARTS[p_]['geo']]

# ---- mounts -----------------------------------------------------------------------------------------------------
# From here on all numbers are van coordinates. RM915E 14-152 shows upright rubber cans left and right on the frame's side rails and a third one behind the front cross member, and no rear mount for this engine.
# The right one with its two brackets comes from the bench (engine_van.py).
CX, CZ = float(CRANK[0]), float(CRANK[2])
E = lambda pid, name, geo, en=(0, 0, 0), **k: P(pid, name, 'Engine', geo, en=en, ex=V(-.10, 0, .62) + .55 * np.array(en, float), **k)
FY_ = lambda a: float(a + MOVE[1])                                                   # y of the drawing above, in the van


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


# gearbox side: a cast bracket on the driver's end of the case reaches over a can on the frame's left rail
LMC, LTOP, LEG = V(-.072, -.470), .357 + SINK, [V(-.0476, .0481), V(.0388, .0321), V(-.0033, -.0197)]      # middle and top of the can; its three studs, mirrored from the right mount of the bench
at_e = lambda a, r: V(CX + r * math.cos(math.radians(a)), CZ + r * math.sin(math.radians(a)))
YE = FY_(-.3950)                                                                      # end face of the lugs on the case
band = merge(CS.batch_hull([disc(.0125, at_e(*q)) for q in BM[:2]]), [CS.batch_hull([disc(.0125, at_e(*q)) for q in p]) for p in zip(BM[1:-1], BM[2:])])
foot = CS.batch_hull([disc(.0290, LMC), CS.square((.090, .004), True).translate((LMC[0] - .004, YE - .0040))])
lb = join(splate(big(band.simplify(2e-4)), YE - .0100, YE, 'xz', .0015), splate(big(foot), LTOP, LTOP + .0120, 'xy', .002), k=.003)
wing = lambda x, zt, y1=-.0520: splate([(YE - .0030, LTOP + .003), (YE - .0030, zt), (YE - .0100, zt), (YE + y1, LTOP + .0190), (YE + y1, LTOP + .003)], x - .0040, x + .0040, 'yz', .0015)
lb = join(lb, wing(LMC[0] + .0390, .4480 + SINK), scyl((*LMC, LTOP), (*LMC, LTOP + .0130), .0200), srod((LMC[0] - .030, YE - .006, LTOP + .005), (LMC[0] - .0170, LMC[1] - .0180, LTOP + .0100), .0052), k=.006)
lb = thin(cast(lb, .0018, .0002), 3200)
lb -= U(cyl((CX, YE - .0112, CZ), (CX, YE + .01, CZ), .1111, n=96), box((0, YE - .5101, LTOP - .0500), (2, 1, .1000)), cyl((*LMC, .20), (*LMC, LTOP), .0445, n=48), box((0, YE + .5, LTOP), (2, 1, 1)), cyl((*LMC, .3), (*LMC, .4), .0066, n=24), cyl((*LMC, LTOP + .0120), (*LMC, .42), .0135, n=28), [cyl((q[0], YE - .03, q[1]), (q[0], YE + .01, q[1]), .0053, n=20) for q in (at_e(*b) for b in BM)], [cyl((q[0], YE - .0100, q[1]), (q[0], YE - .06, q[1]), .0118, n=24) for q in (at_e(*b) for b in BM)])
can = drum(LMC, .2627 + SINK, LTOP, .0425)
legs = plan(fillet(merge(disc(.0350, LMC, 40), [ear(LMC + q, LMC, .0130, .0230) for q in LEG]), .010, 8), .2587 + SINK, .2627 + SINK)
studs = U(cyl((*LMC, LTOP - .004), (*LMC, LTOP + .0290), .0059, n=20), [cyl((*(LMC + q), .2355 + SINK), (*(LMC + q), .2620 + SINK), .0059, n=20) for q in LEG])
E('mount_left', 'Engine mount, gearbox side', [(lb, 'alu_rough'), (U(can[0][0], legs), 'dark_steel'), can[1], (studs, 'steel')], (-.10, -.40, -.24), fn='Carries the gearbox end of the engine on the left rail of the front frame.',
  note='Kind of mount, its place beside the lower arm and the gusseted bracket on the end of the case follow Toyota’s pictures (RM915E 14-152, 14-153). Read from them the can stands about 60 to 80 mm in front of the axle line, good to 30 mm. Sizes are taken from the right mount of the bench. How the bracket is bolted to the case is by eye. The nut on top gets 95 N·m (RM915E 03-24, 03-15).',
  seats={0: [(*LMC, LTOP + .0120)], 1: [(q[0], YE - .0100, q[1]) for q in (at_e(*b) for b in BM)], 2: [(*(LMC + q), .2554 + SINK) for q in LEG]})

# front: a cast ear on the bell housing sits on a can that two bent feet hold behind the front cross member
FMC, FTOP, XB = V(-.458, FY_(-.016)), .398 + SINK, .2990 + SINK                                           # middle and top of the can, top of the cross member (chassis.py)
XF, fb = FX + float(MOVE[0]), [(FY_(y), CZ + z) for y, z in FM]
fa = join(splate(big(CS.batch_hull([disc(.0125, p) for p in fb])), XF - .0100, XF, 'yz', .0015), splate(big(CS.batch_hull([disc(.0230, FMC), CS.square((.004, .058), True).translate((XF - .0060, FY_(-.028)))])), FTOP, FTOP + .0110, 'xy', .002), k=.004)
fa = join(fa, [splate([(XF - .003, FTOP + .008), (XF - .003, FTOP + .034), (XF - .0140, FTOP + .034), (FMC[0] + .034, FTOP + .014), (FMC[0] + .034, FTOP + .005)], y - .0035, y + .0035, 'xz', .0012) for y in (FY_(-.050), FY_(-.006))], splate([(XF - .003, FTOP + .008), (XF - .003, FTOP - .018), (FMC[0] + .052, FTOP + .008)], FY_(-.0280) - .0040, FY_(-.0280) + .0040, 'xz', .0012), scyl((*FMC, FTOP), (*FMC, FTOP + .0130), .0180), k=.005)
fa = thin(cast(fa, .0018, .0002), 2600) - U(box((XF + .05, 0, .40), (.1, .3, .3)), box((0, 0, FTOP - .1), (2, 2, .2)) ^ box((FMC[0], FMC[1], .35), (.105, .10, .3)), cyl((*FMC, .3), (*FMC, .5), .0066, n=24), cyl((*FMC, FTOP + .0110), (*FMC, .5), .0135, n=28), [cyl((XF - .05, *p), (XF + .01, *p), .0053, n=20) for p in fb], [cyl((XF - .06, *p), (XF - .0100, *p), .0112, n=24) for p in fb])
can = drum(FMC, FTOP - .1150, FTOP, .0400)
feet = []
for s in (-1, 1):
    y = FMC[1] + s * .0420
    side = outline([(-.5700, XB + .0002), (-.5700, XB + .0140), (-.5080, FTOP - .048), (FMC[0] + .0160, FTOP - .048), (FMC[0] + .0160, FTOP - .105), (-.5030, FTOP - .105), (-.5030, XB + .0002)], .003)
    feet += [ext(side, *sorted((y, y - s * .0035)), 'xz'), plan([(-.5700, y - s * .0035), (-.5110, y - s * .0035), (-.5110, y + s * .0360), (-.5700, y + s * .0360)], XB + .0002, XB + .0037, .003)]
fs = [(-.5420, FMC[1] + s * .0640, XB + .0037) for s in (-1, 1)]
feet = U(feet) - U([cyl(V(*q) - [0, 0, .01], V(*q) + [0, 0, .01], .0055, n=20) for q in fs])
E('mount_front', 'Engine mount, front', [(fa, 'alu_rough'), (U(can[0][0], cyl((*FMC, FTOP - .002), (*FMC, FTOP), .0200, n=32) - cyl((*FMC, FTOP - .028), (*FMC, FTOP + .012), .0062, n=20), feet), 'dark_steel'), can[1]], (-.36, 0, -.24), fn='Rubber-isolated mount behind the front cross member of the subframe.',
  note='Toyota shows it like this: a can held by two bent feet on the cross member, near its middle, with one bolt going in from above (RM915E 14-152; 87 N·m on top, 52 N·m to the frame, 03-24). Read from the picture it stands near the joint between engine and gearbox. The three bolts of its bracket and all sizes are by eye.',
  seats={0: [(XF - .0100, *p) for p in fb], 1: [(*FMC, FTOP + .0110)], 2: fs})


def low_mount(c, seats, foot_z):
    """Lower mount: a cast arm whose eye holds a voided rubber bush, hung on a cross bolt in a pressed bracket on the subframe. foot_z is the top of the subframe's pad."""
    c = V(*c)
    px, y0, y1 = seats[0][0], min(p[1] for p in seats), max(p[1] for p in seats)
    face, zt, zb = px - .0100, max(p[2] for p in seats), min(p[2] for p in seats)
    arm = join(scyl(c - [0, .0165, 0], c + [0, .0165, 0], .0345), splate(big(CS.batch_hull([disc(.0120, p[1:]) for p in seats])), face, px, 'yz', .0015), splate([(px - .004, zt + .004), (px - .004, zb - .0060), (c[0] - .020, c[2] - .0100), (c[0] + .0040, c[2] + .0290)], c[1] - .0060, c[1] + .0060, 'xz', .002), k=.007)
    arm = join(arm, [splate([(px - .004, z0), (px - .004, z0 - .0070), (x1 - .0060, z1), (x1, z1 + .0050)], c[1] - .0155, c[1] + .0155, 'xz', .0015) for z0, x1, z1 in ((zt + .004, c[0] + .0100, c[2] + .0200), (zb - .0010, c[0] - .0180, c[2] + .0020))], k=.005)
    arm = thin(cast(arm, .0021, .0003), 1700) - U(box((face - .05, 0, .4), (.1, 1, 1)), [cyl(V(*p) - [.03, 0, 0], V(*p) + [.01, 0, 0], .0053, n=20) for p in seats], [cyl(p, V(*p) + [.05, 0, 0], .0112, n=24) for p in seats], cyl(c - [0, .03, 0], c + [0, .03, 0], .0290, n=48))
    flat = lambda cs, a, b: ext(cs.translate((float(c[0]), float(c[2]))), c[1] + a, c[1] + b, 'xz')
    bush = flat(disc(.0291, n=48) - disc(.0095, n=28) - sector(.0140, .0235, .55, math.pi - .55, 14) - sector(.0140, .0235, math.pi + .55, 2 * math.pi - .55, 14), -.0175, .0175)
    sleeve = flat(disc(.0098, n=28), -.0190, .0190)
    fz = foot_z - c[2]
    side = CS.batch_hull([disc(.0140, n=28), CS.square((.0640, .0030), True).translate((-.006, fz + .0015))])
    plate = [(c[0] + .0540, c[1] + e, foot_z + .0030) for e in (-.0140, .0140)]             # two bolts hold it to the pad on the subframe
    base = flat(side, -.0220, -.0190) + flat(side, .0190, .0220) + box((c[0] + .0160, c[1], foot_z + .0015), (.1080, .0440, .0030)) - U([cyl(V(*p) - [0, 0, .01], V(*p) + [0, 0, .01], .0052, n=20) for p in plate])
    bolt_ = U(cyl(c - [0, .0230, 0], c + [0, .0230, 0], .0060, n=20), cyl(c + [0, .0215, 0], c + [0, .0255, 0], .0100, .0085, 24), hexhead(c - [0, .0220, 0], (0, -1, 0), .016, stud=.003))
    return [(arm, 'iron'), (bush, 'rubber'), (sleeve, 'steel'), (base, 'dark_steel'), (bolt_, 'steel')], {0: seats, 1: plate}


XR = RX + float(MOVE[0])
RMY = FY_(-.0135)                                                                     # middle of the rear mount, y
low_b, at_b = low_mount((.108, RMY, .3015), [(XR + .0100, FY_(y), CZ + z) for y, z in RM], .2620)
E('mount_rear', 'Engine mount, rear', low_b, (.36, 0, -.24), fn='Controls how far the engine rocks under power.',
  note='Doubtful. Toyota’s mount picture for this engine in the Camry (RM915E 14-152) shows none here; the later 3.3 liter engine has one (DR012N EG-33). It stays until someone looks under a 1998 to 2003 Sienna. Place and shape are estimated.', seats=at_b)

# link at the timing end: a stay on the bench's upper mount bracket, a pressed bracket on it, and a bar with a rubber bush in each eye out to the body
a_, b_ = V(-.004, .418 + SLIP, .842 + SINK), V(.030, .520, .826)
STY, stb = .4476 + SLIP, [V(-.1480, .6003), V(-.1200, .5890)]                                 # front of the bench's bracket, and the stay's two bolts
rod_d = (b_ - a_) / np.linalg.norm(b_ - a_)
rod = join([scyl(c - [0, 0, .0120], c + [0, 0, .0120], .0190) for c in (a_, b_)], srod(a_ + rod_d * .014, b_ - rod_d * .014, .0075), [srod(a_ + rod_d * .016 + V(s * .0110, 0, 0), b_ - rod_d * .016 + V(s * .0110, 0, 0), .0040) for s in (-1, 1)], k=.004)
rod = thin(cast(rod, .0018, .0003), 1500) - U([cyl(c - [0, 0, .03], c + [0, 0, .03], .0152, n=36) for c in (a_, b_)])
tb = [V(-.0830, .4360 + SLIP), V(-.0470, .4400 + SLIP)]                                # bolts of the pressed bracket
sy = join(splate([(-.1660, .5960), (-.1080, .5720), (-.0960, .6040), (-.0380, .7950), (-.0380, .8168), (-.0980, .8168), (-.1040, .7700), (-.1540, .6240)], STY, STY + .0100, 'xz', .002, 0), splate([(x, y + SLIP) for x, y in ((-.0980, .4270), (-.0380, .4270), (-.0380, .4540), (-.0980, .4540))], .8050, .8168, 'xy', .002), k=.004)
sy = join(sy, [srod(p, q, .0050) for p, q in (((-.1560, STY + .010, .6080), (-.0930, STY + .010, .8060)), ((-.1040, STY + .010, .5880), (-.0430, STY + .010, .8060)))], k=.004)
sy = thin(cast(sy, .0020, .0003), 1600) - U(box((0, STY - .1, .60), (2, .2, .33)), box((0, 0, .8168 + .05), (2, 2, .1)), [cyl((p[0], STY - .05, p[1]), (p[0], STY + .05, p[1]), .0053, n=20) for p in stb], [cyl((p[0], STY + .0100, p[1]), (p[0], STY + .05, p[1]), .0118, n=24) for p in stb], [cyl((*p, .79), (*p, .83), .0042, n=16) for p in tb])
sy = sy.translate([0, 0, SINK])
br = plan(CS.batch_hull([disc(.0210, a_[:2], 36), *[disc(.0110, p) for p in tb]]), .8170, .8210) + rev([(0, .8180), (.0120, .8210), (.0100, .8270), (0, .8270)], (*a_[:2], 0), n=28)
br -= U([cyl((*p, .80), (*p, .83), .0053, n=20) for p in tb], cyl((*a_[:2], .80), (*a_[:2], .83), .0052, n=20))
br = br.translate([0, 0, SINK])
web = [(.0290, .5508), (.0380, .5480), (.0500, .5468), (.0640, .5468)]                  # inner wall of the wheel apron there
arm_b = CS.batch_hull([disc(.0170, b_[:2], 36), outline([(.0290, .5445), (.0640, .5445), (.0640, .5466), (.0290, .5478)])])
hang = plan(arm_b, .8078, .8113) + ext(outline(web + [(x, y - .0030) for x, y in web[::-1]]), .7750, .8113, 'xy') + rev([(0, .8100), (.0115, .8100), (.0100, .8113), (0, .8113)], (*b_[:2], 0), n=28)
hang -= U(cyl((*b_[:2], .80), (*b_[:2], .83), .0052, n=20), [cyl((x, .53, .7900), (x, .56, .7900), .0045, n=16) for x in (.0430, .0570)])
E('control_rod', 'Upper engine stay and link', [(rod, 'rust'), (sy, 'alu_rough'), (U([cyl(c - [0, 0, .0125], c + [0, 0, .0125], .0154, n=36) - cyl(c - [0, 0, .03], c + [0, 0, .03], .0085, n=24) for c in (a_, b_)]), 'rubber'), (U([cyl(c - [0, 0, .0148], c + [0, 0, .0148], .0088, n=28) - cyl(c - [0, 0, .03], c + [0, 0, .03], .0052, n=18) for c in (a_, b_)]), 'steel'), (U(br, hang), 'dark_steel')], (.16, .50, .62), src='pho',
  fn='Limits how far the engine can rock.', note='Toyota calls it the engine moving control rod on engine mounting stay No. 2 and gives 64 N·m for its bolts (RM915E 14-151). The photo shows a rusty bracket here, below the filler neck; that this is the one is judged from its place. The stay’s shape, its two bolts to the bench’s bracket and the holder on the wheel apron are by eye.',
  seats={0: [(p[0], STY + .0100, p[1] + SINK) for p in stb], 1: [tuple(c + [0, 0, .0148]) for c in (a_, b_)] + [(*p, .8210 + SINK) for p in tb], 2: [(x, float(np.interp(x, *zip(*web))) - .0030, .7900) for x in (.0430, .0570)]})

# ---- bearing bracket of the right driveshaft ---------------------------------------------------------------------
# Traced from RM915E 14-152. Three of the block's bosses (y .328 z -.047, y .212 z .035, y .184 z -.047 on its rear side) fit the three holes of the drawing; the plate is drawn as a view square on to that side: y, height along the engine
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
  note='Outline and holes are traced from Toyota’s picture (RM915E 14-152), and its three holes fit three bosses on the rear side of the bench’s block; 64 N·m each. The small ear on top has no bolt in the picture. In the drawing the ring stands about 25 mm higher than here, good to 10 or 15; here the shaft is kept level with the wheels. A snap ring and one bolt from below (32 N·m, always a new one; 30-10) hold the bearing.',
  seats={0: bs})
# which way the bolt heads of each group in seats look (service.py: *)
z_, y_, x_ = V(0, 0, 1), V(0, 1, 0), V(1, 0, 0)
for k_, w_ in dict(mount_left=(z_, -y_, -z_), mount_front=(-x_, z_, z_), control_rod=(y_, z_, -y_), bell_cover=(y_, -RAKE[:, 1]), shaft_bracket=(RAKE[:, 2],)).items():
    PARTS[k_]['ways'] = list(w_)

"""1MZ-FE V6 and four-speed transaxle, transverse. Bore, stroke, bearing, valve and timing belt sizes come from Toyota’s service data; each part’s note says what is estimated."""
from registry import *
from cast import *
import hardware as hw
from hardware import turn

BORE, STROKE, ROD, DECK = .0875, .083, .146, .212
XC, ZC = -.175, .425                        # crankshaft centreline while modelling
SHIFT = np.array([.068, -.067, .045])        # moves the finished engine to where the reference photo puts it (see place in van, below)
S30, C30 = .5, math.sqrt(3) / 2
CYL_Y = {1: .335, 3: .230, 5: .125, 2: .297, 4: .192, 6: .087}
bank_of = lambda n: 1 if n % 2 else -1      # +1 rear bank (1-3-5), -1 front bank (2-4-6)
A = lambda b: V(b * S30, 0, C30)            # along the bore, away from the crank
O = lambda b: V(b * C30, 0, -S30)           # toward the exhaust side


def bk(b, s, t, y):
    return V(XC, y, ZC) + A(b) * s + O(b) * t


def bpoly(b, pts):
    return [tuple(bk(b, s, t, 0)[[0, 2]]) for t, s in pts]


def bext(b, pts, y0, y1, r=.0):
    return ext(bpoly(b, pts), y0, y1, 'xz', r)


def bbox(b, s, t, y, size, r=.005):
    """Rounded box centred in bank coordinates; size = (across, along crank, along bore)."""
    return rbox(bk(b, s, t, y), size, r, R=np.column_stack([O(b), [0, 1, 0], A(b)]) if b > 0 else np.column_stack([-O(b), [0, 1, 0], A(b)]))


def bframe(b):
    """Axes of a bank as columns: across it, along the crank, along the bore. Drawings made in it are mirrored for the front bank."""
    return np.column_stack([b * O(b), [0, 1, 0], A(b)])


def bplate(b, cs, s0, s1):
    """Outline in (across, along crank) coordinates, extruded along the bore from s0 to s1."""
    return place((cs if b > 0 else cs.mirror((1, 0))).extrude(s1 - s0), bk(b, s0, 0, 0), bframe(b))


def bsb(b, s, t, y, size, r=.004):
    """Rounded box for casting, placed like bbox()."""
    return sbox(bk(b, s, t, y), size, r, bframe(b))


def disc(r, *at, n=20):
    """One flat outline of circles at (x, y) points."""
    return CS.batch_boolean([CS.circle(r, n).translate([float(x), float(y)]) for x, y in at], m3.OpType.Add)


def skim(m, p, d, t=.0004, deep=.0016):
    """Machine a face: the casting stops t short of the plane through p facing d, and a clean skin with the same outline is laid on it. Returns (casting, skin)."""
    F = frame(d)
    q = place(m.translate([-float(c) for c in p]), (0, 0, 0), F.T)
    cs = off(q.slice(-t * .9), -t).simplify(3e-4)
    q = q.trim_by_plane([0, 0, -1], t)
    return place(q, p, F), place(cs.extrude(deep).translate([0, 0, -deep]), p, F)


EY = lambda b: (.040, .382) if b > 0 else (.010, .350)
hub = V(-.10, 0, .62)                        # whole-van story: engine lifts out as a group


def E(pid, name, geo, en=(0, 0, 0), system='Engine', **k):
    P(pid, name, system, geo, en=en, ex=hub + .55 * np.array(en, float), **k)


both_b = (1, -1)
nm = {1: 'rear', -1: 'front'}
sd = {1: 'r', -1: 'f'}

# ---- bottom end -------------------------------------------------------------------------------------------------
at = lambda x, y, z: V(XC + x, y, ZC + z)                                          # from the crank centreline
row = lambda b: sorted(CYL_Y[n] for n in CYL_Y if bank_of(n) == b)
HY = {1: (.036, .386), -1: (.006, .386)}                                            # what each head spans along the crank
HB = {b: [(s * t, y) for s in (-1, 1) for t, y in zip((.047, .047, .047, .050), (row(b)[0] - .0525, row(b)[0] + .0525, row(b)[1] + .0525, min(row(b)[2] + .0525, .3735)))] for b in both_b}      # head bolts: across, along
HEX = {b: (0, row(b)[0] - .068) for b in both_b}                                    # the ninth head bolt, a recessed hex one at the clutch end
OD = {b: [(.0575, y + e) for y in row(b) for e in (-.0335, .0335)] for b in both_b}  # oil drains, on the low side
MAINS, BULK, SHELL = (.0540, .1585, .2635, .3690), ((.0255, .0640), (.1490, .1680), (.2540, .2730), (.3590, .3915)), (.0224, .0190, .0190, .0224)      # journal centres, what each bulkhead spans, bearing widths
JR, CR, SW = .060994 / 2, .052996 / 2, .00149                                       # main journal and crank pin radii, rod bearing wall
CAPB = (.0445, .0668)                                                               # main cap bolts, two on each side of the crank
RAIL = -.070                                                                        # where the oil pan bolts on
PUMPB = [(.0780, -.0460), (.0690, .0120), (.0300, .0640), (-.0120, .0750), (-.0600, .0550), (-.0820, .0060), (-.0870, -.0420), (.0440, -.0620), (.0480, .0480)]      # nine oil pump bolts
WPB = [(-.0865, .1540), (-.0540, .1930), (.0060, .2075), (.0370, .1800), (.0700, .1440), (-.0150, .1115)]      # water pump: four bolts and two nuts
TENB = [(.0985, -.0540), (.1150, .0340)]                                            # two belt tensioner bolts
drill = lambda p, d, r, L, face=.0: U(turn([(0, -L), (r, -L), (r, -r * .3), (r * 1.3, .0003), (0, .0003)], p, d, 12), *([cyl(p, V(*p) + V(*d) * .03, face, n=20)] if face else []))      # a threaded hole, with its spot face if wanted
mr = lambda pts: [(XC + s * x, ZC + z) for s, w in ((1, pts), (-1, pts[::-1])) for x, z in w]       # half outline, mirrored about the crank


def hexb(p, d, s=.010, shank=.010, h=None):
    """Plain flange bolt that stays on its part."""
    p, d = V(*p), V(*d) / np.linalg.norm(d)
    return U(cyl(p, p + d * (h or s * .62), s / math.sqrt(3), n=6), cyl(p, p + d * s * .16, s * .82, s * .72, n=8), cyl(p - d * shank, p, s * .3, n=4))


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


rough = [scyl(at(0, .010, 0), at(0, .390, 0), .099, e=.003), splate(mr([(.099, RAIL - .001), (.099, 0)]), .010, .390, r=.003),
         splate(mr([(.1215, RAIL - .002), (.1215, RAIL + .0085)]), .0070, .3935, r=.003), splate(mr([(.044, .060), (.044, .128), (.022, .136)]), .030, .384, r=.004)]
for b in both_b:
    rough += [scyl(bk(b, .035, 0, y), bk(b, DECK - .002, 0, y), .0604) for y in row(b)]
    rough += [scyl(bk(b, .080, t, y), bk(b, DECK - .002, t, y), .0115) for t, y in HB[b]]
    rough.append(splate(bpoly(b, [(-.0645, DECK - .012), (-.0645, DECK + .003), (.0665, DECK + .003), (.0665, DECK - .012)]), .0070, .3935, r=.003))
    rough += [scyl(bk(b, .118, .045, y), bk(b, .118, .0665, y), .0205) for y in row(b)]                          # core plug bosses
    rough += [scyl(bk(b, .070, .040, y), bk(b, DECK - .006, .0575, y), .0075) for _, y in OD[b][1::2]]           # oil drain-back columns
for y in MAINS:                                                                                                  # a rib down each side at every main bearing
    rough += [splate([(XC + s * x, ZC + z) for x, z in ((.090, RAIL), (.119, RAIL), (.108, -.035), (.1065, .030), (.092, .075), (.080, .075))], y - .0035, y + .0035, r=.0015) for s in (-1, 1)]
rough += [srod(at(s * .1005, .030, .004), at(s * .1005, .380, .004), .0055) for s in (-1, 1)]
rough += [stube([at(0, .020, .141), at(0, .200, .143), at(0, .350, .150)], .0155, smooth=False), *[scyl(at(0, y, .135), at(0, y, .1665), .0120) for y in (.160, .268)]]       # water rail along the valley, knock sensor bosses
rough.append(splate(mr([(.1300, RAIL - .002), (.1300, -.052), (.1220, -.044), (.1240, .030), (.1260, .080), (.1530, .1300), (.1600, .1460), (.1600, .1500), (.0480, .2140)]), .3740, .3935, r=.003))      # front face
rough.append(splate([(XC + x, ZC + z) for x, z in ((-.0560, .1950), (-.0470, .2500), (-.0360, .2860), (-.0040, .2860), (.0130, .2500), (.0260, .1950))], .3740, .3935, r=.003))      # post for the upper belt idler
# clutch end: a wall with half a bellhousing flange round it. It mates with the gearbox case at y .008; the case's eight lugs sit on a .1745 circle,
# five of them here and three on the oil pan, with gaps for the starter and the differential
MATE, BELL = .0080, .1745
polar = lambda a, r, y: at(r * math.cos(math.radians(a)), y, r * math.sin(math.radians(a)))                      # 0 is rearward, 90 is up
flat = lambda a, r: tuple(polar(a, r, 0)[[0, 2]])
BB = (20, 50, 80, 108, 138)
bell = [scyl(at(0, .0100, 0), at(0, .0225, 0), .158), splate([flat(a, .1870) for a in range(11, 150, 8)] + [flat(a, .1480) for a in range(150, 6, -13)], .0060, .0190, r=.001)]
bell += [scyl(polar(a, BELL, .0060), polar(a, BELL, .0270), .0125) for a in BB]
bell += [splate([(.090, .015), (R, .015), (R, .022), (.090, .085)], -.0032, .0032, 'xy', .0012).at((XC, 0, ZC), np.column_stack([polar(a, 1, 0) - at(0, 0, 0), [0, 1, 0], np.cross(polar(a, 1, 0) - at(0, 0, 0), [0, 1, 0])])) for a, R in [(a, .182) for a in BB] + [(0, .150), (173, .150), (190, .150)]]
FB, FD = V(-.365, .205, .432), V(-.62, 0, -.78) / np.linalg.norm([.62, .78])                                     # oil filter seat and the way the filter points
WALL = at(-.0985, .200, .036)
arm = [splate([(-.030, -.024), (-.030, .024), (.030, .024), (.030, -.024)], -.002, .012, 'xy', .003).at(WALL, frame((-.94, 0, .34))), stube([WALL + V(-.004, 0, .002), WALL + V(-.034, .002, .008), FB - FD * .036 + V(.006, 0, .002), FB - FD * .006], [.021, .019, .021, .026]),
       scyl(FB + FD * .002, FB - FD * .012, .0365), splate([(-.274, .426), (-.274, .470), (-.345, .455), (-.340, .428)], .202, .208, r=.0012)]                                                # oil filter boss on its arm
SIDE = [(-.1305, y, z) for y in (.300, .383) for z in (-.042, .018)] + [(.1240, y, z) for y in (.110, .200) for z in (-.040, .040)] + [(.1240, .325, -.010)]     # accessory bosses at the front, mount bosses at the back
rough += [scyl(at(x * .60, y, z), at(x + math.copysign(.002, x), y, z), .0150, .0125) for x, y, z in SIDE]
rough += [splate([(XC + x, ZC + z) for x, z in ((-.085, .018), (-.127, .018), (-.127, -.042), (-.085, -.042))], y - .003, y + .003, r=.001) for y in (.300, .383)] + [splate([(XC + x, ZC + z) for x, z in ((.085, .040), (.121, .040), (.121, -.040), (.085, -.040))], y - .003, y + .003, r=.001) for y in (.110, .200)]
rough += [scyl(at(-.085, .286, .070), at(-.1130, .286, .078), .0230), scyl(at(-.085, .286, .070), at(-.1100, .310, .092), .010), scyl(at(-.085, .286, .070), at(-.1080, .262, .062), .010)]      # two-bolt boss for the water seal plate
blk = thin(cast(join(rough, bell, arm, k=.009), h=.0032, tol=.0004), 4500).trim_by_plane([0, 1, 0], MATE)

bore = lambda b, r, s0, s1, n=36: [cyl(bk(b, s0, 0, y), bk(b, s1, 0, y), r, n=n) for y in row(b)]
room = U([cyl(at(0, a[1], 0), at(0, c[0], 0), .0885, n=48) + box(at(0, (a[1] + c[0]) / 2, -.06), (.177, c[0] - a[1], .12)) for a, c in zip(BULK, BULK[1:])])
hollow = [room, cyl(at(0, 0, 0), at(0, .5, 0), .0330, n=36), box(at(0, .2625, -.06), (.1570, .4760, .12)), cyl(at(0, 0, 0), at(0, BULK[0][0], 0), .0520, n=32), box(at(0, 0, -.06), (.104, BULK[0][0] * 2, .12))]      # crank tunnel, main bores, room for the caps and the rear seal
hollow += [cyl(at(-.014, .368, .164), at(-.014, .5, .164), .0370, n=40), cyl(at(.050, .376, .142), at(.050, .5, .142), .0150, n=20), cyl(at(-.068, .376, .146), at(-.068, .5, .146), .0150, n=20), ext([(XC - .014, ZC + .134), (XC - .068, ZC + .134), (XC - .068, ZC + .152), (XC - .014, ZC + .164)], .380, .5), ext([(XC - .014, ZC + .130), (XC + .050, ZC + .131), (XC + .050, ZC + .150), (XC - .014, ZC + .152)], .380, .5)]      # water pump volute, and its way into each bank
fq = lambda px, pz: (XC - (px - 517.5) * .614e-3, ZC + (430 - pz) * .614e-3)
POCK = [[(334, 283), (396, 246), (434, 309), (410, 322)], [(424, 252), (468, 244), (520, 262), (573, 276), (608, 274), (596, 312), (500, 290), (460, 304)], [(628, 275), (690, 298), (690, 330), (668, 356), (612, 326)], [(332, 312), (375, 340), (372, 356), (332, 344)],
        [(300, 188), (440, 107), (462, 107), (404, 146), (384, 196), (330, 240)], [(330, 372), (352, 372), (358, 440), (344, 500), (330, 500)], [(700, 440), (716, 440), (700, 496), (684, 496)]]
hollow.append(ext(CS.batch_boolean([outline([fq(*p) for p in q], .0035).simplify(3e-4) for q in POCK], m3.OpType.Add), .3820, .5))      # pockets between the ribs of the timing face
FACE = [(317, 286), (709, 198), (751, 222), (711, 293), (411, 246), (616, 258), (668, 204), (612, 148), (383, 354)]
hollow += [drill(at(x, y, z), (math.copysign(1, x), 0, 0), .0046, .022, .017) for x, y, z in SIDE]
hollow += [drill(at(0, y, .166), (0, 0, 1), .0046, .018, .0135) for y in (.160, .268)]
rear = [cyl((*fq(*p)[:1], .376, fq(*p)[1]), (*fq(*p)[:1], .5, fq(*p)[1]), .0042, n=6) for p in FACE] + [cyl(at(x, .376, z), at(x, .5, z), .0042, n=6) for x, z in PUMPB + WPB + TENB + [(.0690, .0520), (-.0380, .2350), (.0060, .2350), (-.0200, .2700)]] + [cyl((fq(706, 398)[0], .370, fq(706, 398)[1]), (fq(706, 398)[0], .5, fq(706, 398)[1]), .0080, n=16)]
rear += [cyl(polar(a, BELL, 0), polar(a, BELL, .0230), .0052, n=8) for a in BB] + [cyl(at(0, 0, 0), at(0, .0096, 0), .1440, n=36)]      # cut after thinning, so they stay crisp: timing side holes, bellhousing holes, the wall set back inside its flange, and (below) the holes in the decks
hollow += [cyl(FB - FD * .02, FB + FD * .03, .0055, n=14), *[cyl(FB - FD * .005 + q, FB + FD * .03 + q, .0040, n=10) for q in frame(FD)[:, :2].T.repeat(2, 0) * np.array([[1], [-1], [1], [-1]]) * .0195], cyl(FB, FB + FD * .03, .045, n=24)]
kidney = lambda a: [(r * math.cos(math.radians(a + e)), r * math.sin(math.radians(a + e))) for r, w in ((.0508, (12, -12)), (.0562, (-11, 11))) for e in w]
SLOT = {b: CS.batch_boolean([CS([[(x, y + q) for x, q in kidney(a)]]) for y in row(b) for a in (22, 52, -22, -52, 128, 158, 202, 232)] + [CS([[(s * .016, y), (s * .025, y - .0045), (s * .025, y + .0045)][::s]]) for y in (row(b)[0] + .0525, row(b)[1] + .0525) for s in (-1, 1)], m3.OpType.Add) for b in both_b}      # coolant slots round the bores, as on Toyota's deck view
plugs, decks, liners = [], [], []
for b in both_b:
    hollow += bore(b, .0462, .045, .25)
    rear += [bplate(b, SLOT[b], DECK - .009, .25), bplate(b, disc(.0056, *HB[b], HEX[b], n=8), .150, .25), bplate(b, disc(.0046, *OD[b], n=8), .194, .25)]
    hollow += [cyl(bk(b, .118, .0640, y), bk(b, .118, .1, y), .023, n=18) for y in row(b)] + [cyl(bk(b, .118, .055, y), bk(b, .118, .1, y), .0165, n=18) for y in row(b)]
    hollow += [bplate(b, disc(.0073, HB[b][0], HB[b][7], n=16), DECK - .0045, .25)]
    plugs += [turn([(0, .0055), (.0135, .0055), (.0150, .0004), (.0166, .0004), (0, .0070)], bk(b, .118, .0642, y), -O(b), 12) for y in row(b)]
    plugs += [turn([(.0057, -.004), (.0072, -.004), (.0072, .0045), (.0057, .0045)], bk(b, DECK, *HB[b][i]), A(b), 10) for i in (0, 7)]           # core plugs, ring dowels
    liners += [turn([(BORE / 2 + .000144, .070), (.0463, DECK), (BORE / 2 + .000144, DECK)], bk(b, 0, 0, y), A(b), 32) for y in row(b)]
hollow += [cyl(at(-.107, .286, .076), at(-.13, .286, .0813), .0105, n=20)]
blk = thin((blk - U(hollow)).simplify(.0002), 4200) - U(rear)
blk += cyl(at(-.1080, .383, .018), at(-.1305, .383, .018), .0125, n=20)                                       # flat boss for the dipstick tube's bracket
blk -= drill(at(-.1305, .383, .018), (-1, 0, 0), .0034, .018)
for p, d in [(bk(b, DECK, 0, 0), A(b)) for b in both_b] + [(at(0, .392, 0), V(0, 1, 0)), (at(0, MATE, 0), V(0, -1, 0))]:
    blk, sk = skim(blk, p, d)
    decks.append(sk)
blk = blk.trim_by_plane([0, 0, 1], ZC + RAIL)
caps, shells = [], []
for (a, c), y, w in zip(BULK, MAINS, SHELL):                                         # four main caps, each with a bearing half in it, held by four bolts from below and one from each side
    m = (a + c) / 2
    caps.append(ext(mr([(.0775, -.0004), (.0775, -.034), (.0745, -.0370), (.0745, -.0480), (.0360, -.0480), (.0300, -.0560)][::-1]), a + .0004, c - .0004) - cyl(at(0, 0, 0), at(0, .5, 0), .0330, n=36) - U([cyl(at(s * x, m, -.1), at(s * x, m, 0), .0050, n=10) for s in (-1, 1) for x in CAPB]))
    ring = turn([(JR + .0001, -w / 2), (.0332, -w / 2), (.0332, w / 2), (JR + .0001, w / 2)], at(0, y, 0), (0, 1, 0), 28)
    shells += ring.split_by_plane([0, 0, 1], ZC)
    plugs += [hexb(at(s * .0988, m, -.020), (s, 0, 0), .012, .024) for s in (-1, 1)]
thrust = [turn([(.0335, e), (.0415, e), (.0415, e + .001955), (.0335, e + .001955)], at(0, 0, 0), (0, 1, 0), 32).trim_by_plane([0, 0, 1], ZC) for e in (.2525, .27235)]      # thrust washers at the second journal from the pulleys
blk -= U(thrust)
RET = [(.0735, RAIL), (.0735, .014), (.0600, .040), (.0430, .0620), (.0180, .0690)][::-1]                  # rear oil seal retainer: a plate with six bolts
sealp = ext(mr(RET), .0085, .0140) + cyl(at(0, .0085, 0), at(0, .0190, 0), .0515, n=36) - cyl(at(0, 0, 0), at(0, .1, 0), .0484, n=36)
blk -= ext(off(outline(mr(RET)), .0002), 0, .0142)
seal = turn([(.0402, .0100), (.0418, .0092), (.0485, .0092), (.0485, .0178), (.0440, .0178), (.0430, .0115)], (XC, 0, ZC), (0, 1, 0), 32)
plugs += [hexb(at(s * x, .0085, z), (0, -1, 0), .010, .010, .0045) for s in (-1, 1) for x, z in ((.0655, -.045), (.0655, .005), (.0395, .0550))]
plugs.append(turn([(.0060, -.0190), (.0090, -.0190), (.0090, .0128), (.0082, .0140), (.0060, .0140)], FB, FD, 12))      # threaded union the oil filter screws onto
E('block', 'Engine block', [(blk.simplify(5e-5), 'alu_rough'), (U(U(decks).trim_by_plane([0, 0, 1], ZC + RAIL), thrust, shells[::2]), 'machined'), (U(liners) - room, 'iron'), (U(caps), 'iron'), (U(shells[1::2]), 'machined'), (sealp, 'alu'), (seal, 'rubber'), (U(plugs), 'dark_steel')], tag='core', src='pub',
  fn='Holds six cylinders in two banks at 60 degrees, and the crankshaft in four main bearings.', note='Bores and main bearings are Toyota’s service sizes (RM917E). The casting follows Toyota’s views of the block by eye. The four main bearing caps are drawn here because they stay still while the crankshaft turns.')
PSI = {n: math.radians(30 * bank_of(n) + 120 * (n - 1)) for n in range(1, 7)}   # crankpin angle at rest; engine turns toward -psi
pin = lambda n: V(XC + STROKE / 2 * math.sin(PSI[n]), CYL_Y[n], ZC + STROKE / 2 * math.cos(PSI[n]))
WEB = {1: (.3460, .3576), 2: (.2745, .2860), 3: (.2410, .2525), 4: (.1694, .1810), 5: (.1360, .1476), 6: (.0654, .0760)}      # the web between each pin and its main bearing
webs, journals, oil = [], [], []
for n, (y0, y1) in WEB.items():
    u = V(math.sin(PSI[n]), math.cos(PSI[n]))
    q = V(-u[1], u[0])
    arc = [tuple(V(XC, ZC) - u * .0815 * math.cos(a) + q * .0815 * math.sin(a)) for a in np.linspace(-1.02, 1.02, 13)]
    arc += [tuple(V(XC, ZC) + u * s + q * t) for s, t in ((-.012, .054), (.012, .0385), (.0560, .0285), (.0680, .0160), (.0715, 0), (.0680, -.0160), (.0560, -.0285), (.012, -.0385), (-.012, -.054))]
    webs.append(splate(arc, y0, y1, r=.0028))
    journals.append(cyl(pin(n) - [0, .0130, 0], pin(n) + [0, .0130, 0], CR, n=36))
    s, d = y0 - CYL_Y[n], V(u[0], 0, u[1])
    oil.append(cyl(pin(n) + V(-u[1], 0, u[0]) * .015, pin(n) + V(-u[1], 0, u[0]) * .04, .0030, n=8))
for n in (1, 3, 5):                                                                # the thin web that joins the two pins of a pair
    m = (CYL_Y[n] + CYL_Y[n + 1]) / 2
    pts = CS.batch_boolean([CS.circle(.0325, 24).translate([float(pin(k)[0]), float(pin(k)[2])]) for k in (n, n + 1)] + [CS.circle(.034, 24).translate([XC, ZC])], m3.OpType.Add).hull()
    webs.append(splate(pts.to_polygons()[0], m - .0078, m + .0078, r=.0024))
rough = thin(cast(join(webs, k=.001), h=.0024, tol=.0003), 3100)
journals += [cyl(at(0, a, 0), at(0, c, 0), JR, n=40) for a, c in ((.0205, .0680), (.1455, .1715), (.2505, .2765), (.3555, .3920))]
oil += [cyl(at(0, y, .02), at(0, y, .04), .0032, n=8) for y in MAINS]
fl = turn([(0, -.0150), (.0390, -.0150), (.0400, -.0140), (.0400, .0205), (.0360, .0215), (0, .0215)], (XC, 0, ZC), (0, 1, 0), 40) - turn([(0, -.02), (.0175, -.02), (.0165, -.002), (0, -.002)], (XC, 0, ZC), (0, 1, 0), 24)
fl -= U([cyl(at(.0290 * math.cos(a), -.03, .0290 * math.sin(a)), at(.0290 * math.cos(a), .012, .0290 * math.sin(a)), .0052, n=10) for a in np.linspace(0, 2 * np.pi, 9)[:-1]])          # eight drive plate bolt holes
nose = turn([(0, .391), (.0205, .391), (.0205, .4108), (.0172, .4112), (.0172, .4760), (.0160, .4775), (0, .4775)], (XC, 0, ZC), (0, 1, 0), 32) - turn([(0, .440), (.0070, .440), (.0070, .4765), (.0085, .4780), (0, .4780)], (XC, 0, ZC), (0, 1, 0), 14)
nose -= U([box(at(s * .0225, .4010, 0), (.008, .0190, .06)) for s in (-1, 1)], box(at(0, .4465, .0172), (.0050, .066, .0060)))       # flats that turn the oil pump, keyway for the sprocket and pulley
key = box(at(0, .4300, .0172), (.0048, .024, .0062))
E('crankshaft', 'Crankshaft', [(rough, 'iron'), (U(journals, fl, nose) - U(oil), 'machined'), (key, 'steel')], (0, 0, -.30), tag=dict(anim='crank', c=[XC, 0, ZC]), src='pub', fn='Turns the pistons’ up-and-down motion into rotation. Throw radius is half the published 83 mm stroke.',
  note='Journals (61.0 mm) and crankpins (53.0 mm) are Toyota’s service sizes (RM917E). Webs and counterweights follow its drawing by eye. Crankpin angles calculated from the 1-2-3-4-5-6 firing order.',
  seats={0: [tuple(at(s * x, (a + c) / 2, -.0480)) for a, c in BULK for s in (-1, 1) for x in CAPB]})


def pin_height(n, th=0.0):
    a = PSI[n] - th - math.radians(30 * bank_of(n))
    r = STROKE / 2
    return r * math.cos(a) + math.sqrt(ROD**2 - (r * math.sin(a))**2)


PR = .087411 / 2                                                                   # piston, measured 23.2 mm below the crown
CROWN = .0240
pist = turn([(0, -.0190), (PR - .0003, -.0190), (PR, .0008), (PR - .0001, .0054), (PR - .0008, .0056), (PR - .0008, .0176), (PR - .0005, CROWN - .0006), (PR - .0011, CROWN), (0, CROWN)], n=48) - turn([(0, -.03), (.0382, -.03), (.0382, -.0190), (.0372, .0100), (.0330, .0168), (0, .0168)], n=24)
pist -= U([box((0, s * .0440, -.0110), (.1, .0280, .0280)) for s in (-1, 1)])                       # flat, recessed sides at the pin: the skirt is only on the thrust sides
pist += (U([cyl((0, s * .0118, 0), (0, s * .0312, 0), .0165, n=20) + box((0, s * .0215, .0085), (.024, .0190, .0140)) for s in (-1, 1)], [box((0, s * .0282, -.0020), (.0800, .0036, .0340)) for s in (-1, 1)]) - U([box((x, 0, -.0190), (.0120, .1, .0160)) for x in (-.0215, .0215)])) ^ cyl((0, 0, -.0190), (0, 0, .0200), .0390, n=24)
pist -= U([cyl((0, s * .0110, 0), (0, s * .05, 0), .01104, n=20) for s in (-1, 1)], [cyl(V(t * .0195, y * .0178, CROWN - .0004), V(t * .0195, y * .0178, CROWN - .0004) + V(-.195 * t, 0, .981) * .01, r, n=12) for t, r in ((-1, .0178), (1, .0145)) for y in (-1, 1)])      # pin bore and four valve reliefs
wpin = turn([(.0062, -.0290), (.0110, -.0290), (.0110, .0290), (.0062, .0290)], (0, 0, 0), (0, 1, 0), 20)
clip = U([turn([(.0092, 0), (.0114, 0), (.0114, .0011), (.0092, .0011)], (0, s * .0296 - .0005, 0), (0, 1, 0), 7) - box((0, s * .0296, -.011), (.0050, .01, .006)) for s in (-1, 1)])
rings = U([(turn([(.0395, h / 2), (.043745, 0), (.043745, h)], (0, 0, z), n=48) - box((.0425 * math.cos(a), .0425 * math.sin(a), z), (.0010, .008, .01), rot('z', math.degrees(a) + 90))) for z, h, a in ((.01675, .0010, .5), (.01135, .0012, 3.6), (.00555, .0025, 5.6))])

RW = .02082 / 2                                                                    # half the big end's width
half = lambda pts: outline([(-x, z) for x, z in pts] + pts[::-1], .0)
fillet = lambda cs, r: off(off(cs, r), -r).simplify(8e-5)
body = fillet(CS.batch_boolean([CS.circle(.0338, 40), CS.square([.0780, .0170], True).translate([0, .0075]), half([(.0118, .02), (.0092, .132)]), CS.circle(.0160, 32).translate([0, ROD])], m3.OpType.Add), .009) ^ CS.square([.2, .3], True).translate([0, .15015])
capo = fillet(CS.batch_boolean([CS.circle(.0338, 40), CS.square([.0780, .0170], True).translate([0, -.0095]), CS.square([.0240, .0120], True).translate([0, -.0300])], m3.OpType.Add), .003) ^ CS.square([.2, .3], True).translate([0, -.15015])
band = lambda z0, z1: CS.square([.2, z1 - z0], True).translate([0, (z0 + z1) / 2])
rodm = U(ext(body ^ band(0, .0360), -RW, RW, 'xz'), ext(body ^ band(.0350, ROD), -.0084, .0084, 'xz') - U([ext(outline(half([(.0074, .0400), (.0058, .1240)]).to_polygons()[0], .002).simplify(2e-4), a, c, 'xz') for a, c in ((-.02, -.0030), (.0030, .02))]), cyl((0, -RW, ROD), (0, RW, ROD), .0158, n=32))      # big end, I-beam, small end
rodm -= U(cyl((0, -.02, 0), (0, .02, 0), CR + SW, n=36), cyl((0, -.02, ROD), (0, .02, ROD), .0122, n=24), cyl((0, 0, ROD + .008), (0, 0, ROD + .02), .0020, n=8), [cyl((s * .0335, 0, -.001), (s * .0335, 0, .010), .0042, n=10) for s in (-1, 1)])
rodc = ext(capo, -RW, RW, 'xz') - U(cyl((0, -.02, 0), (0, .02, 0), CR + SW, n=36), [cyl((s * .0335, 0, -.03), (s * .0335, 0, 0), .0042, n=10) for s in (-1, 1)])
sh = turn([(CR + .0001, -.0088), (CR + SW + .0001, -.0088), (CR + SW + .0001, .0088), (CR + .0001, .0088)], (0, 0, 0), (0, 1, 0), 36)
shu, shl = sh.trim_by_plane([0, 0, 1], .0001), sh.trim_by_plane([0, 0, -1], .0001)
bush = turn([(.0112, -RW), (.0123, -RW), (.0123, RW), (.0112, RW)], (0, 0, ROD), (0, 1, 0), 24)
for n in range(1, 7):
    b, y = bank_of(n), CYL_Y[n]
    h = pin_height(n)
    w = V(XC, y, ZC) + A(b) * h
    Rb = np.column_stack([O(b), np.cross(A(b), O(b)), A(b)])
    k = dict(cyl=n, bank=b, c=[XC, y, ZC], psi=PSI[n], r=STROKE / 2, L=ROD)
    E(f'piston_{n}', f'Piston {n} and rings', [(place(pist, w, Rb), 'alu'), (place(wpin, w, Rb), 'machined'), (place(U(rings, clip), w, Rb), 'iron')], tuple(A(b) * .235 + V(b * .0, 0, 0)), src='pub', tag=dict(anim='piston', **k),
      fn='Combustion pushes it down with several tons of force; three rings seal it to the bore.', note='Diameter (87.41 mm) and pin (22.0 mm) are Toyota’s service sizes (RM917E). Skirt and crown follow its drawings by eye.', seats={0: [tuple(w + V(0, .0290, 0))]})
    d = w - pin(n)
    d /= np.linalg.norm(d)
    Rr = np.column_stack([np.cross([0, 1, 0], d), [0, 1, 0], d])
    P3 = lambda *m: [(place(q, pin(n), Rr), t) for q, t in m]
    E(f'rod_{n}', f'Connecting rod {n}', P3((rodm, 'steel'), (rodc, 'steel'), (U(shu, shl), 'machined'), (bush, 'brass')), tuple(A(b) * .10 + V(0, 0, -.13)), src='pub', tag=dict(anim='rod', **k), fn='Links the piston to the crankshaft.',
      note='Big end width, bearing wall and pin bush are Toyota’s service sizes (RM917E, RM1088E). The length of 146 mm between centres is estimated.', seats={0: [tuple(pin(n) + Rr @ V(s * .0335, 0, -.0180)) for s in (-1, 1)]})
# two-piece oil pan: an aluminum upper half on the block rail and a small stamped steel lower half with the drain plug
RIMP = [(-.1290, .0085), (.1290, .0085), (.1290, .3935), (.0935, .3950), (.0935, .4100), (-.0935, .4100), (-.0935, .3950), (-.1290, .3935)]
PANB = [(-.1185, y) for y in (.0200, .0800, .1400, .2000, .2600, .3200, .3820)] + [(.1185, y) for y in (.0175, .1050, .1650, .2250, .2850, .3400, .3820)] + [(x, .4020) for x in (-.0840, .0040, .0830)]      # 15 bolts and 2 nuts
SUMP = [(-.1130, .0290), (-.0980, .0170), (.0420, .0170), (.0580, .0290), (.0580, .2300), (.0400, .3050), (.0250, .3140), (-.0800, .3140), (-.0950, .3050), (-.1130, .2300)]            # outline of the steel pan's flange
xy = lambda pts: [(XC + x, y) for x, y in pts]
sumc = outline(xy(SUMP), .008).simplify(3e-4)
up = [splate(xy(RIMP), ZC - .0790, ZC - .0680, 'xy', .002), splate(xy([(-.1080, .0110), (.0980, .0110), (.0980, .3910), (-.1080, .3910)]), ZC - .1000, ZC - .0700, 'xy', .004),
      splate(xy(SUMP), ZC - .1215, ZC - .0950, 'xy', .0025), splate(xy([(-.1080, .0110), (.0720, .0110), (.0720, .3910), (-.1080, .3910)]), ZC - .1130, ZC - .0900, 'xy', .006), splate(xy([(-.0765, .3800), (-.0135, .3800), (-.0135, .4100), (-.0765, .4100)]), ZC - .1130, ZC - .0700, 'xy', .005)]
up += [scyl(at(x, y, RAIL - .0060), at(x, y, RAIL - .0085), .0092, e=.0008) for x, y in PANB[:14]]
up += [splate([(XC + s * x, ZC + z) for x, z in ((.1000, -.074), (.1270, -.074), (.1270, -.079), (.1040 if s < 0 else .0940, -.106), (.0900, -.106))], y - .002, y + .002, r=.001) for s, w in ((-1, (.050, .110, .170, .230, .290, .350)), (1, (.135, .195, .312, .360))) for y in w]      # stiffening ribs
up.append(scyl(at(-.1267, .3680, RAIL), at(-.1267, .3680, RAIL - .0100), .0080, e=.001))                                     # lug under the foot of the dipstick tube
PB = (232, 252, 275)                                                              # the three lower gearbox bolts
up += [splate([(XC - .1290, ZC - .0720), (XC - .1310, ZC - .1100), *[flat(a, .1870) for a in range(226, 285, 8)], (XC + .0560, ZC - .1300), (XC + .0940, ZC - .1000), (XC + .0940, ZC - .0720)], .0060, .0150, r=.001)] + [scyl(polar(a, BELL, .0060), polar(a, BELL, .0235), .0125) for a in PB]
upper_ = thin(cast(join(up, k=.004), h=.0028, tol=.0003), 1500).trim_by_plane([0, 1, 0], MATE)
upper_, face_ = skim(upper_ - U([cyl(polar(a, BELL, 0), polar(a, BELL, .0200), .0052, n=8) for a in PB]), at(0, MATE, 0), V(0, -1, 0))
upper_ -= U(ext(outline(xy([(-.1025, .0190), (.0920, .0190), (.0920, .3860), (-.1025, .3860)]), .006), ZC - .0955, ZC, 'xy'), ext(outline(xy([(-.1025, .0190), (.0660, .0190), (.0660, .3860), (-.1025, .3860)]), .006), ZC - .1070, ZC, 'xy'), ext(outline(xy([(-.0725, .3700), (-.0175, .3700), (-.0175, .4078), (-.0725, .4078)]), .004), ZC - .1070, ZC, 'xy'), ext(off(sumc, -.0140).simplify(3e-4), ZC - .2, ZC, 'xy'))
upper_ -= U([cyl(at(x, y, -.2), at(x, y, 0), .0034, n=6) for x, y in PANB], [cyl(at(x, y, -.2), at(x, y, RAIL - .0084), .0088, n=10) for x, y in PANB[:14]], [cyl(at(x, y, -.2), at(x, y, RAIL - .0060), .0088, n=14) for x, y in PANB[14:]])
upper_ += U([rbox(at(-.018, y, -.0998), (.1700, .0040, .0180), .001, 4) - ext(off(sumc, -.0100), ZC - .2, ZC - .1010, 'xy') for y in (.0960, .2480)])                                    # cross baffles that keep the oil round the pickup
SUCK = [at(-.045, .3985, -.0850), at(-.045, .3930, -.0930), at(-.0445, .3780, -.0965), at(-.042, .3350, -.0965), at(-.040, .3020, -.0985), at(-.036, .2500, -.1215), at(-.031, .2050, -.1450), at(-.029, .1750, -.1660), at(-.029, .1680, -.1800)]      # pickup tube, from the pump along the pan floor and down into the sump
upper_ -= pipe(SUCK, .0112, 8, 3) + cyl(at(-.045, .3985, -.0880), at(-.045, .3985, -.0600), .0150, n=16)
upper_ = upper_.trim_by_plane([0, 0, -1], -(ZC + RAIL)) - box(at(0, .2660, -.1690), (.40, .5, .1))
low = thin(cast(cut(join(splate(xy(SUMP), ZC - .1300, ZC - .1100, 'xy', .002, -.0125), splate(xy([(-.1000, .0320), (.0420, .0320), (.0420, .2350), (.0250, .2900), (-.0800, .2900), (-.1000, .2350)]), ZC - .2080, ZC - .1200, 'xy', .013), splate(xy([(-.1050, .0260), (.0500, .0260), (.0500, .2350), (.0300, .3000), (-.0850, .3000), (-.1050, .2350)]), ZC - .1500, ZC - .1100, 'xy', .012), k=.016),
                    [srod(at(x, .070, -.2100), at(x, .255, -.2100), .0050) for x in (-.068, -.029, .010)], k=.005), h=.0028, tol=.0003), 1100)                                                          # drawn steel, with pressed ribs along the floor
low = low.trim_by_plane([0, 0, -1], -(ZC - .1195)) - ext(outline(xy([(-.0970, .0350), (.0390, .0350), (.0390, .2340), (.0230, .2870), (-.0780, .2870), (-.0970, .2340)]), .008).simplify(3e-4), ZC - .2030, ZC, 'xy') - ext(outline(xy([(-.1020, .0290), (.0470, .0290), (.0470, .2340), (.0280, .2970), (-.0830, .2970), (-.1020, .2340)]), .008).simplify(3e-4), ZC - .1420, ZC, 'xy')
low += ext(sumc, ZC - .1213, ZC - .1192, 'xy') - ext(off(sumc, -.0150).simplify(3e-4), ZC - .13, ZC - .11, 'xy')
ring_ = off(sumc, -.0060).to_polygons()[0]
arc_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([ring_, ring_[:1]]), axis=0), axis=1))])
spots = [np.array([np.interp(d, arc_, np.append(ring_[:, i], ring_[0, i])) for i in (0, 1)]) for d in np.linspace(0, arc_[-1], 13)[:-1] + .01]                                           # ten bolts and two nuts round the lower pan
low_b = U([hexb((x, y, ZC - .1212), (0, 0, -1), .010, .004, .0050) for x, y in spots])
drain = U(turn([(0, 0), (.0110, 0), (.0110, .0016), (0, .0016)], (XC + .0421, .1300, .247), (1, 0, 0), 14), cyl((XC + .0430, .1300, .247), (XC + .0520, .1300, .247), .014 / math.sqrt(3), n=6))
low += turn([(0, -.003), (.0150, -.003), (.0140, .0003), (0, .0003)], (XC + .0421, .1300, .247), (1, 0, 0), 14)
E('oil_pan', 'Oil pan', [(upper_.simplify(5e-5), 'alu_rough'), (face_.trim_by_plane([0, 0, -1], -(ZC + RAIL)), 'machined'), (low, 'dark_steel'), (low_b, 'steel'), (drain, 'brass')], (0, 0, -.52), fn='Reservoir for the engine oil, with the drain plug at its low point.',
  note='Two pieces, as in Toyota’s drawing: an aluminum upper pan and a small steel lower pan. Bolt counts are Toyota’s; the shape is by eye.', seats={0: [tuple(at(x, y, RAIL - (.0084 if i < 14 else .0060))) for i, (x, y) in enumerate(PANB)]})

tube_ = pipe(SUCK, .0095, 10, 3)
fl_ = ext(CS.batch_boolean([CS.circle(r, 20).translate([XC - .045 + x, .3985]) for x, r in ((0, .0140), (-.0180, .0075), (.0180, .0075))], m3.OpType.Add).hull(), ZC - .0870, ZC - .0822, 'xy') - U([cyl(at(-.045 + x, .3985, -.09), at(-.045 + x, .3985, -.08), .0034, n=8) for x in (-.018, .018)])
strap = U(M.batch_hull([rbox(at(-.0940, .2200, -.0714), (.0150, .0160, .0022), .0005, 4), rbox(at(-.0920, .2200, -.0714), (.0190, .0160, .0022), .0005, 4)]), M.batch_hull([rbox(at(-.0850, .2200, -.0716), (.0024, .0150, .0024), .0005, 4), rbox(at(-.0700, .2200, -.1180), (.0024, .0150, .0024), .0005, 4)]), M.batch_hull([rbox(at(-.0700, .2200, -.1180), (.0024, .0150, .0024), .0005, 4), rbox(at(-.0320, .2200, -.1380), (.0024, .0180, .0024), .0005, 4)])) - cyl(at(-.0950, .2200, -.08), at(-.0950, .2200, -.06), .0034, n=8)
bell_ = turn([(0, 0), (.0100, 0), (.0130, -.0050), (.0300, -.0100), (.0330, -.0135), (.0330, -.0185), (.0305, -.0185), (.0305, -.0145), (0, -.0145)][::-1], at(-.029, .1680, -.1780), (0, 0, 1), 20)
mesh_ = turn([(0, -.0165), (.0310, -.0165), (.0310, -.0150), (0, -.0150)], at(-.029, .1680, -.1780), (0, 0, 1), 20) - U([box(at(-.029 + d, .1680, -.1945), (.0030, .0460 if abs(d) < .016 else .0300, .0030)) for d in (-.0225, -.0165, -.0105, -.0045, .0045, .0105, .0165, .0225)])
E('oil_pickup', 'Oil pickup and strainer', [(U(tube_, fl_, strap, bell_), 'steel'), (mesh_, 'dark_steel')], (.10, 0, -.42), fn='Draws oil from the pan through a mesh screen.', note='Position in the pan is by eye. It hangs clear of the crankshaft and rods through a full turn.',
  seats={0: [tuple(at(-.0450 + x, .3985, -.0870)) for x in (-.018, .018)] + [tuple(at(-.0950, .2200, -.0725))]})

PUMP = [(-.0980, -.0700), (.0790, -.0700), (.0790, -.0560), (.0880, -.0530), (.0880, -.0400), (.0790, .0100), (.0630, .0400), (.0400, .0650), (-.0020, .0850), (-.0220, .0850), (-.0670, .0650), (-.0910, .0120), (-.0960, -.0300)]
opo = [splate([(XC + x, ZC + z) for x, z in PUMP], .3920, .4020, r=.0022), scyl(at(0, .3930, 0), at(0, .4108, 0), .0560, e=.003), splate([(XC + x, ZC + z) for x, z in ((-.066, -.0700), (-.024, -.0700), (-.020, -.010), (-.050, -.010))], .3930, .4090, r=.004), splate([(XC + x, ZC + z) for x, z in ((.0540, -.0665), (.0790, -.0665), (.0790, -.0590), (.0540, -.0540))], .3930, .4090, r=.004)]
opo += [scyl(at(x, .3930, z), at(x, .4034, z), .0092, e=.001) for x, z in PUMPB] + [srod(at(0, .4000, 0) + V(x, 0, z) * .5, at(0, .4000, 0) + V(x, 0, z) * .92, .0035) for x, z in PUMPB] + [splate(xy([(-.0720, .3932), (-.0180, .3932), (-.0180, .4070), (-.0720, .4070)]), ZC - .0820, ZC - .0660, 'xy', .002)]
opb = thin(cast(join(opo, k=.004), h=.0024, tol=.0003), 1200).trim_by_plane([0, 1, 0], .3926).trim_by_plane([0, -1, 0], -.4105)
opb -= U([box(at(x, .4000, -.0772), (w, .04, .0140)) for x, w in ((-.0860, .0270), (.0410, .1170))], cyl(at(0, .39, 0), at(0, .42, 0), .0215, n=28), cyl(at(0, .4035, 0), at(0, .42, 0), .0290, n=32), cyl(at(0, .39, 0), at(0, .4030, 0), .0420, n=36), [cyl(at(x, .38, z), at(x, .42, z), .0040, n=6) for x, z in PUMPB], [cyl(at(x, .4030, z), at(x, .42, z), .0088, n=12) for x, z in PUMPB],
         cyl(at(-.045, .3995, -.09), at(-.045, .3995, -.050), .0060, n=12), [cyl(at(x, .4020, -.0760), at(x, .4020, -.0600), .0034, n=8) for x in (.0040,)])
rot_ = lambda k, r, e, dx: outline([(XC + dx + (r + e * math.cos(k * q)) * math.cos(q), ZC + (r + e * math.cos(k * q)) * math.sin(q)) for q in np.linspace(0, 2 * np.pi, k * 4 + 1)[:-1]])
rotors = U(ext(CS.circle(.0414, 36).translate([XC + .0025, ZC]) - rot_(10, .0320, .0026, .0025), .3952, .4028), ext(rot_(9, .0296, .0026, 0) - CS.circle(.0208, 24).translate([XC, ZC]), .3952, .4028))
plate_ = turn([(.0225, .3926), (.0478, .3926), (.0478, .3953), (.0225, .3953)], (XC, 0, ZC), (0, 1, 0), 36) + U([cyl(at(.0448 * math.cos(q), .3926, .0448 * math.sin(q)), at(.0448 * math.cos(q), .3922, .0448 * math.sin(q)), .0024, n=8) for q in np.linspace(0, 2 * np.pi, 11)[:-1]])
opb -= cyl(at(0, .39, 0), at(0, .3951, 0), .0479, n=36)
lip_ = turn([(.0207, 0), (.0290, 0), (.0290, .0062), (.0250, .0062), (.0245, .0020), (.0207, .0014)], at(0, .4036, 0), (0, 1, 0), 28)
relief = U(cyl(at(.0780, .4005, -.0620), at(.0865, .4005, -.0620), .0068, n=6), cyl(at(.0770, .4005, -.0620), at(.0830, .4005, -.0620), .0076, n=12))
E('oil_pump', 'Oil pump', [(opb.simplify(5e-5), 'alu_rough'), (U(rotors, plate_), 'machined'), (relief, 'steel'), (lip_, 'rubber')], (0, .16, -.12), fn='Driven straight off the crankshaft; pushes oil to every bearing.', note='Nine bolts, two rotors behind a ten-screw cover and a relief valve plug, as in Toyota’s drawing. Outline by eye.', seats={0: [tuple(at(x, .4030, z)) for x, z in PUMPB]})

can = turn([(0, .0010), (.0300, .0010), (.0325, .0014), (.0342, .0026), (.0342, .0046), (.0326, .0058), (.0326, .0560), (.0312, .0690), (.0285, .0765), (.0235, .0800), (.0150, .0800), (.0120, .0785), (0, .0785)], FB, FD, 28)
can -= cyl(FB, FB + FD * .0160, .0099, n=12) + U([cyl(FB + q, FB + FD * .0060 + q, .0028, n=5) for k in np.linspace(0, 2 * np.pi, 7)[:-1] for q in [frame(FD)[:, :2] @ V(math.cos(k), math.sin(k)) * .0185]])      # threaded middle hole and oil inlets
can -= U([cyl(FB + FD * .0600 + q, FB + FD * .085 + q, .0040, .0085, n=6) for k in np.linspace(0, 2 * np.pi, 15)[:-1] for q in [frame(FD)[:, :2] @ V(math.cos(k), math.sin(k)) * .0342]])                                # flutes for the cup wrench
E('oil_filter', 'Oil filter', [(can, 'blue'), (turn([(.0262, .0001), (.0305, .0001), (.0305, .0030), (.0262, .0030)], FB, FD, 24), 'rubber')], (-.32, 0, -.14), fn='Spin-on filter. Replaced at every oil change.', src='pho', note='The photo shows something blue under the front manifold, where this filter sits.')

plate = turn([(.0168, 0), (.0580, 0), (.0600, -.0012), (.0650, -.0012), (.0670, 0), (.1495, 0), (.1495, .0028), (.0670, .0028), (.0650, .0016), (.0600, .0016), (.0580, .0028), (.0168, .0028)], (XC, -.0218, ZC), (0, 1, 0), 36)
ring6 = lambda r, a0=0., k=6: [at(r * math.cos(q), 0, r * math.sin(q)) for q in np.linspace(0, 2 * np.pi, k + 1)[:-1] + a0]
plate -= U([cyl(p - [0, .05, 0], p + [0, .02, 0], .0210, n=20) for p in ring6(.1010, math.pi / 6)], [cyl(p - [0, .05, 0], p + [0, .02, 0], .0060, n=6) for p in ring6(.1150, 0., 6)], [cyl(p - [0, .05, 0], p + [0, .02, 0], .0039, n=6) for p in ring6(.0290, 0., 8)])
cog = lambda r0, r1, k: outline([(XC + r * math.cos(q), ZC + r * math.sin(q)) for i in range(k) for r, f in ((r0, -.30), (r1, -.14), (r1, .14), (r0, .30)) for q in [2 * math.pi * (i + f) / k]])
gear_ = ext(cog(.1535, .1572, 110) - CS.circle(.1470, 48).translate([XC, ZC]), -.0260, -.0142)
spacer = U([turn([(.0168, e), (.0395, e), (.0395, e + w), (.0168, e + w)], (XC, 0, ZC), (0, 1, 0), 18) for e, w in ((-.0191, .0041), (-.0240, .0024))]) - U([cyl(p - [0, .05, 0], p + [0, .02, 0], .0039, n=6) for p in ring6(.0290, 0., 8)])
E('flexplate', 'Flex plate and ring gear', [(plate, 'steel'), (gear_, 'machined'), (spacer, 'dark_steel')], (0, -.16, 0), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='Bolts the crankshaft to the torque converter. The starter engages its rim.',
  note='Eight crank bolts with a spacer on each side, six large round holes and six converter bolts between them, placed as in Toyota’s drawing (RM915E 14-154). Outside size and tooth count are by eye.', seats={0: [tuple(p - [0, .0240, 0]) for p in ring6(.0290, 0., 8)]})
# ---- heads and valve train --------------------------------------------------------------------------------------
POST_Y = .0290                                                                       # coil bolt post, from its plug tube toward the transmission (scaled from NCF209E EG-49, good to about 2 mm)
CS_, CT = .343, .0423                                                              # camshaft axes: along the bore from the crank, and either side of it (from Toyota's belt diagram)
VC, VS = math.cos(math.radians(11.25)), math.sin(math.radians(11.25))               # valves lean this much from the bore
DROP = .0215 + .09545                                                              # cam axis to valve face: tappet, shim and a 95.45 mm valve
CAMS = {b: bk(b, CS_, CT, 0)[[0, 2]] for b in both_b}                              # the belt turns the exhaust cam of each bank
CENT = {b: [*row(b), row(b)[0] - .036] for b in both_b}                             # bearing cap centres shared by both cams
CAPS = {b: [(-1, y, .0190 if y in row(b) else .0110) for y in CENT[b][:3]] + [(-1, CENT[b][3], .0110), (-1, row(b)[2] + .0385, .0110)] + [(1, y, .0190) for y in row(b)] + [(1, .3762, .0196), (1, row(b)[0] - .0732, .0100)] for b in both_b}      # side (-1 intake), middle, width
GEAR = {b: (row(b)[0] - .0600, row(b)[0] - .0490) for b in both_b}                 # cam-to-cam gears, at the clutch end
CBO = {b: [(.0860, HY[b][0] + .0105), (.0860, row(b)[0] + .0525), (.0860, row(b)[1] + .0525), (.0860, .3360), (.0790, .3765), (-.0830, HY[b][0] + .0075), (-.0765, row(b)[0] + .0525), (-.0765, row(b)[1] + .0525), (-.0740, .3580) if b < 0 else (-.0765, .3785)] for b in both_b}      # nine valve cover bolts
RIM = {1: [(-.0775, .036), (.0790, .036), (.0790, .055), (.0910, .058), (.0910, .078), (.0790, .084), (.0790, .386), (-.0775, .386), (-.0775, .084), (-.0910, .078), (-.0910, .058), (-.0775, .055)],
       -1: [(-.0775, .006), (.0790, .006), (.0790, .017), (.0910, .020), (.0910, .040), (.0790, .046), (.0790, .386), (.0050, .386), (-.0775, .3500), (-.0775, .046), (-.0910, .040), (-.0910, .020), (-.0775, .017)]}      # head outline at the cover joint
bsp = lambda b, pts, s0, s1, r=.003, grow=0.: splate([(b * t, y) for t, y in pts][::b], s0, s1, 'xy', r, grow).at(bk(b, 0, 0, 0), bframe(b))      # like bplate, for casting
vax = lambda b, side, y, d: bk(b, CS_ - VC * d, side * (CT - VS * d), y)            # a point on a valve's axis, d below the cam axis
vup = lambda b, side: VC * A(b) + side * VS * O(b)


def lobe_turn(n, side, th=0.0):
    """How far each lobe is from pointing straight at its valve, from the firing order: cylinder 1 is at the top of compression at rest."""
    ph = (-120 * (n - 1) + math.degrees(th)) % 720                                 # crank angle since this cylinder fired
    return math.radians(((ph - (470 if side < 0 else 250) + 360) % 720 - 360) / 2)


LB, LN, LD = .0172, .0090, .0160                                                    # lobe: base circle, nose radius, nose offset (42.2 mm heel to nose)


def lobe_lift(q):
    """Lift of a flat tappet when the lobe's nose is q away from it, and its slope. The flank blends the nose into the base circle."""
    a, da, k = LD * math.cos(q) + LN - LB, -LD * math.sin(q), .0012
    return (0, 0) if a < -k else (a, da) if a > k else ((a + k)**2 / (4 * k), (a + k) / (2 * k) * da)


lift = lambda n, side: lobe_lift(lobe_turn(n, side))[0]
LOBE = np.array([((LB + h) * math.sin(q) + dh * math.cos(q), (LB + h) * math.cos(q) - dh * math.sin(q)) for q in np.radians([*range(-52, 53, 13), 57, 61, 65, *range(80, 281, 14), 295, 299, 303]) for h, dh in [lobe_lift(q)]][::-1])      # lobe outline, nose up


def spring(p, u, h, seen):
    """Valve spring standing on p along u: five working turns and a closed turn at each end, 3.4 mm wire. The part inside the tappet, higher than seen, is drawn coarser."""
    f, r = frame(u), .0017
    z = lambda t: np.interp(t, [0, 1, 6, 7], [r, 3 * r, h - 3 * r, h - .8 * r])
    k = next(i for i in range(84) if z(i / 12) > seen + .0015)

    def wire(t, n):
        q, k, w = 2 * np.pi * np.asarray(t), len(t), 2 * np.pi * np.arange(n) / n
        d = .0111 + r * np.cos(w)
        v = np.stack([d * np.cos(q)[:, None], d * np.sin(q)[:, None], z(t)[:, None] + r * np.sin(w)], 2).reshape(-1, 3)
        s = [(i * n + a, i * n + (a + 1) % n, i * n + n + (a + 1) % n, i * n + n + a) for i in range(k - 1) for a in range(n)]
        e = [((k - 1) * n, (k - 1) * n + a, (k - 1) * n + a + 1) for a in range(1, n - 1)]
        return solid(p + v @ f.T, [x for a, b, c, d in s for x in ((a, c, b), (a, d, c))] + [(0, a, a + 1) for a in range(1, n - 1)] + [(a, c, b) for a, b, c in e])
    return wire(np.arange(k + 1) / 12, 6) + wire(np.linspace((k - 1) / 12, 7, round((7 - k / 12) * 5)), 3)


for b in both_b:
    y0, y1 = HY[b]
    ys, a = row(b), A(b)
    lips = [(s * .0265, y) for s in (-1, 1) for y in ys]
    gcs = outline([(-.0635, y0 + .0015), (.0650, y0 + .0015), (.0650, y1 - .0015), (-.0635, y1 - .0015)], .006) + outline([(-.0700, y0 + .010), (-.0600, y0 + .010), (-.0600, y0 + .030), (-.0700, y0 + .030)], .002)
    ring = [CS.circle(.0448, 28).translate([0, y]) for y in ys]
    gcs -= CS.batch_boolean(ring + [disc(.0055, *HB[b], HEX[b], n=8), disc(.0046, *OD[b], n=8), SLOT[b]], m3.OpType.Add)
    gsk = bplate(b, gcs, DECK + .0002, DECK + .0014)
    fire = U([turn([(.0446, .0001), (.0470, .0001), (.0470, .0015), (.0446, .0015)], bk(b, DECK, 0, y), a, 28) for y in ys])
    E(f'gasket_{sd[b]}', f'Head gasket, {nm[b]} bank', [(gsk.simplify(5e-5), 'dark_steel'), (fire, 'steel')], tuple(a * .31), src='der', fn='Seals combustion pressure, oil and coolant from each other.', note='Holes match the block and head here; the layout follows Toyota’s drawing by eye.')

    # casting: a box on the deck, the cam box on top, port bosses down both sides
    rim = [(t, y) for t, y in RIM[b]]
    c = [splate(bpoly(b, [(-.0720, DECK - .002), (-.0760, .300), (-.0775, .320), (.0790, .320), (.0770, .300), (.0720, DECK - .002)]), y0, y1, r=.004), bsp(b, rim, .300, CS_ + .004, .0025)]
    c += [scyl(bk(b, .322, t * .97, y), bk(b, CS_ + .003, t, y), .0070, .0090 if t > 0 else .0072) for t, y in CBO[b]]
    c.append(splate(bpoly(b, [(-.0905, .238), (-.0905, .291), (-.0720, .300), (-.0700, .228)]), ys[0] - .038, ys[2] + .038, r=.003))
    c += [scyl(bk(b, .252, .060, y), bk(b, .252, .0925, y), .0265, .0235) for y in ys] + [srod(bk(b, .252 + s * .026, .066, y - s * .026), bk(b, .252 + s * .026, .083, y - s * .026), .0105) for y in ys for s in (-1, 1)]
    c = cut(join(c, k=.006), bsp(b, rim, .3185, .37, .004, -.0060), [sbox(bk(b, .264, -.0915, y + .0525), (.018, .030, .032), .004, bframe(b)) for y in ys[:2]], k=.003)
    posts = [scyl(bk(b, .300, 0, y), bk(b, CS_ + .003, 0, y), .0165, .0160) for y in ys] + [scyl(bk(b, .300, 0, y + .0525), bk(b, .3270, 0, y + .0525), .0150, .0130) for y in ys[:2]] + [scyl(bk(b, .300, 0, HEX[b][1]), bk(b, .3090, 0, HEX[b][1]), .0125)]
    posts += [bsb(b, .3270, s * CT, y, (.0530, w, .0400), .003) for s, y, w in CAPS[b]]
    raw = thin(cast(join(c, posts, k=.003), h=.0028, tol=.0003), 2100)
    m = raw.trim_by_plane((a * 1.).tolist(), float(a @ bk(b, DECK + .0016, 0, 0)))
    last, dig = [turn([(0, -.01), (.0434, -.01), (.0434, .0002), (.0410, .0035), (.0240, .0115), (0, .0150)], bk(b, DECK + .0016, 0, y), a, 28) for y in ys], []
    last += [M.batch_hull([cyl(bk(b, .264, -.10, y + e * .7), bk(b, .260, -.066, y + e * .75), .0165, .0155, 20) for e in (-.0178, .0178)]) for y in ys]                              # oval intake port, splitting to both valves
    dig += [cyl(bk(b, .2600, -.068, y + e * .78), vax(b, -1, y + e, DROP - .013), .0150, .0140, 7) for y in ys for e in (-.0178, .0178)]
    last += [cyl(bk(b, .252, .10, y), bk(b, .252, .062, y), .0175, n=24) for y in ys]
    dig += [cyl(bk(b, .252, .066, y + e * .30), vax(b, 1, y + e, DROP - .013), .0125, .0112, 7) for y in ys for e in (-.0178, .0178)]
    last += [turn([(0, -.02), (R, -.02), (R, .0012), (R - .0023, .0035), (R - .0036, .0160), (0, .0160)], vax(b, s, y + e, DROP), vup(b, s), k) for y in ys for e in (-.0178, .0178) for s, R, k in ((-1, .0174, 18), (1, .01405, 14))]                # valve seats and throats
    last += [cyl(vax(b, s, y + e, .0592), vax(b, s, y + e, -.004), .0159, n=24) for y in ys for e in (-.0178, .0178) for s in (-1, 1)]                                            # tappet bores, open to the top through the cam saddles
    dig += [cyl(vax(b, s, y + e, .0600), vax(b, s, y + e, .105), .0050, n=5) for y in ys for e in (-.0178, .0178) for s in (-1, 1)]
    last += [cyl(bk(b, .2000, 0, y), bk(b, .2460, 0, y), .0069, n=12) + cyl(bk(b, .2460, 0, y), bk(b, .35, 0, y), .0122, n=24) for y in ys]                                        # plug thread and well
    last += [cyl(bk(b, .20, t, y), bk(b, .30, t, y), .0039, n=6) for t, y in [*HB[b], HEX[b]]]
    last += [cyl(bk(b, z, t, y), bk(b, z + .07, t, y), r, n=16) for (t, y), z, r in [(q, .2950, .0110) for q in HB[b]] + [(HEX[b], .2900, .0085)]]
    last += [cyl(bk(b, CS_, s * CT, y0 + .0022), bk(b, CS_, s * CT, .3800 if s > 0 else y1 - .006), .01352, n=20) for s in (-1, 1)] + [cyl(bk(b, CS_, CT, .3785), bk(b, CS_, CT, .5), .0195, n=22)]      # cam bearing line, front oil seal
    dig += [cyl(bk(b, CS_, s * CT, GEAR[b][0] + e), bk(b, CS_, s * CT, GEAR[b][1] + g), r, n=26) for s, e, g, r in ((-1, -.0070, .0010, .0458), (1, -.0070, .0010, .0458), (-1, -.0175, .0056, .0385))]                                                      # room for the gears
    dig += [cyl(bk(b, CS_, -CT, y0 - .01), bk(b, CS_, -CT, y0 + .02), .0160, n=24)]
    dig += [bplate(b, disc(.0029, *CBO[b], *[(s * CT + e, y) for s, y, w in CAPS[b] for e in (-.0187, .0187)], n=6), CS_ - .014, .40)]
    last += [bplate(b, disc(.0046, *OD[b], n=8), DECK, DECK + .010), bplate(b, SLOT[b], DECK, DECK + .007), bplate(b, disc(.0075, HB[b][0], HB[b][7], n=12), DECK, DECK + .0062)]
    dig += [cyl(bk(b, .252 + s * .026, .078, y - s * .026), bk(b, .252 + s * .026, .10, y - s * .026), .0040, n=6) for y in ys for s in (-1, 1)] + [cyl(bk(b, .264 + s * .017, -.078, y + .0525 + e), bk(b, .264 + s * .017, -.10, y + .0525 + e), .0034, n=6) for y in ys[:2] for s, e in ((1, .021), (-1, -.021))]
    dig += [cyl(bk(b, .2835, -.0870, y), bk(b, .3000, -.0870, y), .0065, n=8) for y in ys]                    # injector seats
    dig += [cyl(bk(b, .252, s * .045, y0 + .012), bk(b, .252, s * .045, y0 - .01), r, n=14) for s, r in ((-1, .0125), (1, .0100))] + [cyl(bk(b, .286, t, y0 + .012), bk(b, .286, t, y0 - .01), .0040, n=6) for t in (-.058, -.028, .045)] + [cyl(bk(b, z, t, y1 - .012), bk(b, z, t, y1 + .01), .0038, n=6) for z, t in ((.232, -.050), (.232, .050), (.285, 0), (.300, -.055))]
    m = thin((m - U(dig)).simplify(.0003), 2500) - U(last)                       # round bores, ports, valve seats and water slots are cut last, so they stay crisp
    skins = []
    for p, d in ((bk(b, DECK + .0016, 0, 0), -a), (bk(b, CS_, 0, 0), a), (bk(b, 0, -.0888, 0), -O(b))):
        m, sk = skim(m, p, d)
        skins.append(sk)
    m = m.trim_by_plane((-O(b)).tolist(), float(-O(b) @ bk(b, 0, .0903, 0)))
    guide = U([turn([(.0029, 0), (.00517, 0), (.00517, L), (.0029, L)], vax(b, s, y + e, .0560 + L), vup(b, s), 6) for y in ys for e in (-.0178, .0178) for s, L in ((-1, .0345), (1, .0405))])
    moon = cyl(bk(b, CS_, -CT, y0 - .0008), bk(b, CS_, -CT, y0 + .0050), .0162, n=24).trim_by_plane((-a).tolist(), float(-a @ bk(b, CS_, 0, 0)))
    E(f'head_{sd[b]}', f'Cylinder head, {nm[b]} bank', [(m.simplify(5e-5), 'alu_rough'), (U(skins), 'machined'), (guide, 'iron'), (moon, 'rubber')], tuple(a * .42), src='pub', fn='Contains the combustion chambers, ports and 12 valves for this bank.',
      note='Valve guides and tappet bores are Toyota’s service sizes (RM917E); cam height comes from its timing belt diagram. The casting follows its drawings by eye.', seats={0: [tuple(bk(b, .2950, t, y)) for t, y in HB[b]], 1: [tuple(bk(b, .2900, *HEX[b]))]})
    # valves, springs and tappets: each valve hangs from its tappet and is pushed down by whatever its lobe does at rest
    vs, spr, tap = [], [], []
    for y in ys:
        n = {round(CYL_Y[k], 4): k for k in CYL_Y if bank_of(k) == b}[round(y, 4)]
        for s, R, L in ((-1, .0170, .09545), (1, .01365, .09540)):
            u, h = vup(b, s), lift(n, s)
            for e in (-.0178, .0178):
                q = vax(b, s, y + e, DROP + h)
                vs.append(U(turn([(0, 0), (R, 0), (R, .0012), (R - .0020, .0032), (R * .56, .0050), (.0046, .0095), (.00274, .0190), (0, .0190)], q, u, 24), cyl(q + u * .0180, q + u * L, .00274, n=10)))      # 45 degree seat face, fillet, stem
                spr.append(spring(vax(b, s, y + e, .0592), u, .0338 - h, .0162 - h))
                spr.append(cyl(vax(b, s, y + e, .0254 + h), vax(b, s, y + e, .0232 + h), .0130, n=8))      # spring retainer
                tap.append(turn([(0, 0), (.015485, 0), (.015485, .0244), (.0140, .0257), (0, .0257)], vax(b, s, y + e, .0430 + h), u, 24) - cyl(vax(b, s, y + e, .06), vax(b, s, y + e, .0222 + h), .0141, n=12))      # bucket tappet with its shim
    E(f'valves_{sd[b]}', f'Valves and springs, {nm[b]} bank', [(U(vs), 'machined'), (U(spr), 'steel'), (U(tap), 'machined')], tuple(a * .60), src='pub', fn='Two intake and two exhaust valves per cylinder let the engine breathe.',
      note='Lengths, stems, tappets and installed spring height are Toyota’s service sizes (RM917E); head diameters come from parts catalogs. Drawn with cylinder 1 at the top of its compression stroke, so two cylinders have a pair of valves open.')

    # camshafts, their bearing caps and the gear pair at the clutch end
    shaft, bright, teeth, cam_caps, black, g0, g1 = [], [], [], [], [], *GEAR[b]
    axis = lambda s, y: bk(b, CS_, s * CT, y)
    for s, (e0, e1) in ((-1, (g0 - .0145, ys[2] + .0460)), (1, (g0 - .0184, .3900))):
        shaft.append(cyl(axis(s, e0), axis(s, e1), .0118, n=20))
        shaft.append(cyl(axis(s, ys[1] + .0460), axis(s, ys[1] + .0600), .0152, n=6))                                          # hexagon for holding the cam with a wrench
        for y in ys:
            n = {round(CYL_Y[k], 4): k for k in CYL_Y if bank_of(k) == b}[round(y, 4)]
            to = -vup(b, s)
            ang = math.atan2(to[0], to[2]) + (1 if s < 0 else -1) * lobe_turn(n, s)                                              # the belt-driven cam turns with the crank, the geared one against it
            prof = outline(LOBE @ np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]))
            bright += [ext(prof.translate([float(axis(s, 0)[0]), float(axis(s, 0)[2])]), y + e - .0068, y + e + .0068) for e in (-.0178, .0178)]
        bright += [cyl(axis(s, y - w / 2 - .0004), axis(s, y + w / 2 + .0004), .01348, n=20) for k, y, w in CAPS[b] if k == s]
    cogs = lambda s, r0, r1, ph=0.: outline([tuple(axis(s, 0)[[0, 2]] + V(math.cos(q), math.sin(q)) * r) for i in range(40) for r, f in ((r0, -.31), (r1, -.13), (r1, .13), (r0, .31)) for q in [2 * math.pi * (i + f + ph) / 40]])
    line = axis(1, 0) - axis(-1, 0)
    la = math.atan2(line[2], line[0]) / (2 * math.pi) * 40                                                                       # tooth of one gear on the line between the cams, gap of the other
    teeth += [ext(cogs(1, .0400, .0441, la + .5), g0, g1), ext(cogs(1, .0400, .0441, la + .5), g0 - .0056, g0 - .0006), cyl(axis(1, g0 - .0010), axis(1, g0), .0360, n=24), cyl(axis(1, g0 - .0075), axis(1, g1 + .0040), .0190, n=24)]      # main gear and the sprung sub gear that takes up its slack
    teeth[1] -= U([cyl(axis(1, g0 - .01) + V(math.cos(q), 0, math.sin(q)) * .0290, axis(1, g0) + V(math.cos(q), 0, math.sin(q)) * .0290, .0030, n=8) for q in (.4, 2.5, 4.6)])
    teeth += [ext(cogs(-1, .0400, .0441, la + 20), g0 - .0052, g1), turn([(0, -.0090), (.0345, -.0090), (.0365, -.0075), (.0365, .0145), (.0345, .0155), (0, .0155)], axis(-1, g0), (0, 1, 0), 32)]                      # variable valve timing unit on the intake cam
    black += [turn([(0, -.0085), (.0265, -.0085), (.0265, -.0135), (.0245, -.0155), (.0145, -.0155), (.0135, -.0148), (0, -.0148)][::-1], axis(-1, g0), (0, 1, 0), 32), *[hexb(axis(-1, g0 - .0090) + V(math.cos(q), 0, math.sin(q)) * .0312, (0, -1, 0), .0050, .003, .0030) for q in (.3, 2.394, 4.489)]]              # its round front cover and three small bolts
    cst = []
    for s, y, w in CAPS[b]:
        front = s > 0 and y > .37
        prof = outline([(-.0253, 0), (.0253, 0), (.0253, .0105), *[(.0117 * math.cos(q), .0105 + .0100 * math.sin(q)) for q in np.linspace(0, math.pi, 7)], (-.0253, .0105)])
        c = place(prof.extrude(w).translate([0, 0, -w / 2]), axis(s, y) + a * .0002, np.column_stack([np.cross(a, V(0, 1, 0)), a, V(0, 1, 0)]))
        cst.append(c - U(cyl(axis(s, y - .02), axis(s, y + .02), .01344, n=20), *([cyl(axis(s, .3785), axis(s, .40), .0194, n=20)] if front else [])))
    cseat = [tuple(axis(s, y) + O(b) * e + a * .0107) for s, y, w in CAPS[b] for e in (-.0187, .0187)]
    cst = [c - U([cyl(V(*q) - a * .02, V(*q) + a * .01, .0033, n=6) for q in cseat if abs(q[1] - y) < .001]) for c, (s, y, w) in zip(cst, CAPS[b])]
    lip = turn([(.0128, 0), (.0194, 0), (.0194, .0070), (.0165, .0070), (.0160, .0030), (.0128, .0030)], axis(1, .3788), (0, 1, 0), 22)
    nose = turn([(0, .3850), (.0150, .3850), (.0150, .4080), (.0120, .4085), (.0120, .4290), (0, .4290)], (axis(1, 0)[0], 0, axis(1, 0)[2]), (0, 1, 0), 24)
    E(f'cams_{sd[b]}', f'Camshafts, {nm[b]} bank', [(U(shaft), 'iron'), (U(bright, nose), 'machined'), (U(teeth), 'steel'), (U(cst), 'alu'), (U(black), 'dark_steel'), (lip, 'rubber')], tuple(a * .74), src='pub', fn='Two shafts per bank open the valves at half crankshaft speed.',
      note='The belt drives the exhaust cam; gears at the transmission end turn the intake cam through the variable timing unit. Journals are Toyota’s service size and lobe height is for the engine without VVT-i (RM917E); this van’s own lobe height was not found. The round cover on the timing unit is drawn by eye.', seats={0: cseat})

    # valve cover
    hump = [(axis(s, g0 + u), axis(s, g1 + v), r) for s, u, v, r in ((-1, -.0062, .0010, .0454), (1, -.0062, .0010, .0454), (-1, -.0166, .0060, .0376))]      # room for the gears and the timing unit
    rim, wall = RIM[b], V(0, .0026, 0)
    c = join(bsp(b, rim, .325, .3730, .0110), bsp(b, rim, .3370, CS_ + .0055, .0015, .0005), [scyl(p - wall, q + wall, r + .0028, e=.003) for p, q, r in hump], [scyl(bk(b, .345, 0, y), bk(b, .3822, 0, y), .0210, .0195) for y in ys], k=.006)
    c = join(c, [scyl(bk(b, .3350, t, y), bk(b, CS_ + .0095, t, y), *((.0088, .0080) if t > 0 else (.0072, .0070))) for t, y in CBO[b]], [scyl(bk(b, .355, 0, y - POST_Y), bk(b, .3955, 0, y - POST_Y), .0085) for y in ys], [bsb(b, .3730, t, (ys[0] + ys[2]) / 2 + .010, (.0050, ys[2] - ys[0] + .060, .0060), .0022) for t in (-.0480, .0480)], [bsb(b, .3730, 0, y, (.1240, .0040, .0050), .0018) for y in (ys[0] + .0525, ys[1] + .0525)], k=.004)
    pads = disc(.0126, *CBO[b][:5], n=12) + disc(.0100, *CBO[b][5:], n=12)                                                                                              # keep metal round the bolt recesses
    room_ = [bplate(b, off(outline(rim), -.0034) - pads, .320, .3580), bplate(b, off(outline(rim), -.0064) - pads, .3550, .3698), *[cyl(p, q, r, n=28) for p, q, r in hump], bplate(b, outline([(.0155, HY[b][0] + .0024), (.0690, HY[b][0] + .0024), (.0690, HY[b][0] + .0160), (.0155, HY[b][0] + .0160)]), .3500, .3642)]
    if b < 0:
        FN, up = V(-.3985, .009, .8240), V(.10, 0, .995)                                                                          # under the oil cap, which the photo places
        c = join(c, stube([bk(b, .366, -.0060, .0300), bk(b, .392, -.0120, .0180), FN - up * .030, FN - up * .012], [.0200, .0195, .0190, .0190]), scyl(FN - up * .008, FN - up * .001, .0235), k=.006)
        room_.append(pipe([bk(b, .360, -.0060, .0300), bk(b, .392, -.0120, .0180), FN - up * .030, FN - up * .010], .0160, 16, 4))
        room_.append(cyl(FN - up * .014, FN + up * .01, .0160, n=16))
    else:
        c = join(c, scyl(bk(b, .366, .0300, ys[1] + .0300), bk(b, .3830, .0300, ys[1] + .0300), .0110), k=.004)
    mouth = cyl(axis(1, .3655), axis(1, .40), .0209, n=24) + box(axis(1, .3830) + a * .0040, (.0512, .0350, .0140), bframe(b))                     # the front bearing cap shows through here
    shellc = thin(cast(c, h=.0026, tol=.0003), 1550).trim_by_plane(a.tolist(), float(a @ bk(b, CS_ + .0012, 0, 0)))
    shellc -= U(room_, [cyl(bk(b, .330, 0, y), bk(b, .40, 0, y), .0146, n=16) for y in ys], [mouth], bplate(b, disc(.0032, *CBO[b], n=8), .33, .42), bplate(b, disc(.0030, *[(0, y - POST_Y) for y in ys], n=8), .374, .42))
    shellc = shellc + U([turn([(.0146, CS_ + .0012), (.0168, CS_ + .0012), (.0168, .3740), (.0146, .3740)], bk(b, 0, 0, y), a, 16) for y in ys])
    top = [(CS_ + .0095, t, y) for t, y in CBO[b]]
    shellc -= bplate(b, disc(.0095, *CBO[b], n=12), CS_ + .0095, CS_ + .030)
    band = off(outline(rim), .0004) - off(outline(rim), -.0030)
    seal_ = bplate(b, band, CS_ + .0003, CS_ + .0014) - mouth
    g = [(shellc.simplify(5e-5), 'alu_rough'), (seal_.simplify(5e-5), 'rubber')]
    if b > 0:
        g.append((U(cyl(bk(b, .3825, .0300, ys[1] + .0300), bk(b, .3900, .0300, ys[1] + .0300), .0080, n=16), pipe([bk(b, .3890, .0300, ys[1] + .0300), bk(b, .3980, .0300, ys[1] + .0300), bk(b, .4030, .0220, ys[1] + .0300)], .0050, 8, 4)), 'black'))      # crankcase ventilation valve
    E(f'valve_cover_{sd[b]}', f'Valve cover, {nm[b]} bank', g, tuple(a * .92), fn='Keeps oil on the camshafts.' + (' The oil filler neck is on this one.' if b < 0 else ''), note='Nine bolts, as Toyota lists. The raised end covers the cam gears. Shape by eye.', seats={0: [tuple(bk(b, z, t, y)) for z, t, y in top]})
for n, y in CYL_Y.items():
    b = bank_of(n)
    a = A(b)
    T = lambda p, k=10: turn(p, bk(b, 0, 0, y), a, k)
    pl = [(U(T([(0, .2262), (.0058, .2262), *[(r, .2274 + i * .0016) for i, r in enumerate([.0066, .0058] * 5)], (.0061, .2435), (.0061, .2452), (.0098, .2458), (.0098, .2478), (0, .2478)], 16), cyl(bk(b, .2470, 0, y), bk(b, .2590, 0, y), .00924, n=6) ^ T([(0, .2470), (.0095, .2470), (.0095, .2578), (.0078, .2590), (0, .2590)], 16), T([(0, .2580), (.0076, .2580), (.0076, .2612), (.0064, .2628), (0, .2628)], 16),
             box(bk(b, .2240, 0, y) + V(0, .0050, 0), (.0026, .0014, .0055), bframe(b)), box(bk(b, .2217, 0, y) + V(0, .0024, 0), (.0026, .0064, .0014), bframe(b))), 'steel'),
          (T([(0, .2590), (.0062, .2590), (.0050, .2690), (.0056, .2712), (.0050, .2734), (.0056, .2756), (.0049, .2778), (.0046, .2960), (0, .2960)], 16) + T([(0, .2270), (.0024, .2270), (.0021, .2250), (0, .2250)][::-1], 10), 'ceramic'), (T([(0, .2950), (.0026, .2950), (.0032, .2985), (.0032, .3010), (.0024, .3020), (.0032, .3035), (.0026, .3050), (0, .3050)], 12) + cyl(bk(b, .2234, 0, y), bk(b, .2260, 0, y), .0008, n=8), 'machined')]
    E(f'plug_{n}', f'Spark plug {n}', pl, tuple(A(b) * 1.02 + V(0, 0, 0)), src='pub', fn='Ignites the air and fuel mixture.' + (' The rear three sit against the firewall and are the hard ones to reach.' if b > 0 else ''), note='The owner’s manual gives Denso SK20R11 with a 1.1 mm gap.', seats={0: [tuple(bk(b, .2590, 0, y))]})
    # a flat head lying along the engine: bolt ear toward the transmission, level with the top of the head; socket toward the timing end (RM915E 14-154)
    F_ = bframe(b)
    body_ = U(M.batch_hull([box(bk(b, .3945, 0, y + .0020), (.0270, .0270, .0130), F_), box(bk(b, .3950, 0, y - .0150), (.0190, .0040, .0110), F_), box(bk(b, .3945, 0, y + .0210), (.0210, .0040, .0120), F_)]).simplify(1e-5), T([(0, .3300), (.0108, .3300), (.0112, .3850), (.0156, .3860), (.0156, .3900), (0, .3900)], 14),
              M.batch_hull([cyl(bk(b, .3960, 0, y - POST_Y), bk(b, .4000, 0, y - POST_Y), .0085, n=14), box(bk(b, .3980, 0, y - .0150), (.0170, .0020, .0040), F_)]), box(bk(b, .3940, 0, y - .0178), (.0030, .0050, .0060), F_))
    body_ -= cyl(bk(b, .37, 0, y - POST_Y), bk(b, .42, 0, y - POST_Y), .0033, n=8)
    conn_ = rbox(bk(b, .3945, 0, y + .0295), (.0210, .0190, .0125), .002, 4, F_) + box(bk(b, .4015, 0, y + .0340), (.0090, .0070, .0030), F_) - box(bk(b, .3945, 0, y + .0350), (.0165, .0150, .0085), F_)
    boot = T([(.0058, .2790), (.0100, .2790), (.0106, .2830), (.0100, .2870), (.0100, .3320), (0, .3320), (0, .3060), (.0058, .3060)])
    E(f'coil_{n}', f'Ignition coil {n}', [(U(body_, conn_), 'plastic'), (boot, 'rubber')], tuple(A(b) * 1.18), system='Electrical', fn='Turns 12 volts into the tens of thousands needed to jump the plug gap.', note='Lies along the engine with its socket toward the timing belt, as Toyota draws it (RM915E 14-154, NCF209E EG-49). Its own sizes are not published.', seats={0: [tuple(bk(b, .4000, 0, y - POST_Y))]})
# ---- timing side ------------------------------------------------------------------------------------------------
# Pulley centres measured from Toyota's belt diagram. The belt's teeth drive the crank and cam pulleys; its back runs on the two idlers and the water pump.
BY0, BY1, PITCH = .4120, .4440, .008                                               # belt faces (32 mm wide) and tooth pitch
WP, ID2, ID1 = (XC - .014, ZC + .164, .0281), (XC - .020, ZC + .270, .0317), (XC + .053, ZC + .089, .0317)
RCR, RCAM, BACK = 24 * PITCH / 2 / math.pi, 48 * PITCH / 2 / math.pi, .0017         # pitch radii, and how far the belt's back stands off its pitch line


def belt_line(circles, n=5):
    """Pitch line of the belt as points, and its length."""
    p = belt_path(circles, seg=.02 / n)
    d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    return p[d > 1e-9], d.sum()


def teeth_on(circle, spots):
    """Angle that lines a pulley's grooves up with the belt teeth lying on it."""
    x, z, r = circle[:3]
    on = [p for p in spots if abs(math.hypot(p[0] - x, p[1] - z) - r) < 2e-5]
    k = 2 * math.pi / round(2 * math.pi * r / PITCH)
    return math.atan2(on[len(on) // 2][1] - z, on[len(on) // 2][0] - x) % k, k


TB = lambda e=0.: [(XC, ZC, RCR, 1), (WP[0], WP[1], WP[2] + BACK, -1), (*CAMS[-1], RCAM, 1), (ID2[0], ID2[1], ID2[2] + BACK, -1), (*CAMS[1], RCAM, 1), (ID1[0] - e, ID1[1], ID1[2] + BACK, -1)]
slack = next(e for e in np.linspace(0, .02, 401) if belt_line(TB(e))[1] >= 211 * PITCH)         # the tensioner takes up slack until the loop is 211 teeth long
ID1 = (ID1[0] - slack, ID1[1], ID1[2])
line_, long_ = belt_line(TB())
far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(line_, -1, 0) - line_, axis=1))])
loop = np.vstack([line_, line_[:1]])
along = lambda s: np.array([np.interp(s % far[-1], far, loop[:, i]) for i in (0, 1)])
crank_mid = far[np.argmin(np.hypot(line_[:, 0] - XC, line_[:, 1] - (ZC - RCR)))]     # a tooth sits at the very bottom of the crank sprocket
spots = [along(crank_mid + k * long_ / 211) for k in range(211)]
core_ = outline(line_)
cogsb = []
for k, p in enumerate(spots):
    t = along(crank_mid + k * long_ / 211 + .0005) - along(crank_mid + k * long_ / 211 - .0005)
    t /= np.linalg.norm(t)
    q = V(t[1], -t[0])                                                             # points into the loop
    cogsb.append(CS([[tuple(p + q * d + t * w) for d, w in ((.0004, .0026), (.0004, -.0026), (.0040, -.0013), (.0040, .0013))]]))
bcs = (off(core_, BACK) - off(core_, -.0007)).simplify(1.2e-4) + CS.batch_boolean([c if c.area() > 0 else CS([c.to_polygons()[0][::-1]]) for c in cogsb], m3.OpType.Add)
E('timing_belt', 'Timing belt', [(ext(bcs, BY0, BY1), 'belt')], (0, .40, .02), src='pub', fn='Toothed rubber belt that keeps the crankshaft and camshafts in step.', note='211 teeth, 32 mm wide, from parts catalogs; the path is from Toyota’s diagram. Sources disagree on whether valves hit pistons if it breaks. Treat it as a must-not-fail part.')


def cogwheel(circle, n):
    """Outline of a timing pulley with n grooves, lined up with the belt."""
    x, z, r = circle[:3]
    a0, k = teeth_on(circle, spots)
    r0 = r - .0008
    cut_ = [CS([[(x + math.cos(a0 + i * k) * u - math.sin(a0 + i * k) * w, z + math.sin(a0 + i * k) * u + math.cos(a0 + i * k) * w) for u, w in ((r0 - .0036, -.0016), (r0 + .001, -.0031), (r0 + .001, .0031), (r0 - .0036, .0016))]]) for i in range(n)]
    return CS.circle(r0, n).translate([x, z]) - CS.batch_boolean(cut_, m3.OpType.Add)


ax = (XC, 0, ZC)
crs = ext(cogwheel(TB()[0], 24), BY0 + .0002, BY1) - U(cyl(at(0, .3, 0), at(0, .5, 0), .01725, n=32), box(at(0, .43, .0172), (.0050, .06, .0060)))
trig = ext(outline([(XC + r * math.cos(q), ZC + r * math.sin(q)) for i in range(36) for r, f in ((.0336, -.27), (.0372, -.22), (.0372, .22), (.0336, .27)) if i > 1 for q in [2 * math.pi * (i + f) / 36]]) - CS.circle(.01725, 32).translate([XC, ZC]), .4108, .4123)
guide_ = turn([(.01725, .4440), (.0290, .4440), (.0350, .4452), (.0350, .4462), (.0288, .4452), (.01725, .4452)], ax, (0, 1, 0), 36)
E('crank_sprocket', 'Crankshaft timing sprocket', [(crs, 'steel'), (trig, 'dark_steel'), (guide_, 'machined')], (0, .24, -.04), tag=dict(anim='crank', c=[XC, 0, ZC]), src='pub', fn='Drives the timing belt. The toothed plate behind it tells the engine computer where the crankshaft is.', note='24 teeth, worked out from the belt pitch. The number of teeth on the sensor plate was not found.', seats={0: [tuple(at(0, .4452, 0))]})
for b in both_b:
    c = (CAMS[b][0], 0, CAMS[b][1])
    rim_ = cogwheel((c[0], c[2], RCAM), 48)
    F0, F1 = (BY1 - .0002, BY1 + .0012) if b > 0 else (BY0 - .0012, BY0 + .0002)     # the belt guide faces out on the rear bank and in on the front bank
    gap_ = CS.batch_boolean([outline([(c[0] + r * math.cos(q0 + q), c[2] + r * math.sin(q0 + q)) for r, w in ((.0205, .33), (.0500, .48)) for q in ((-w, -w / 3, w / 3, w) if r > .03 else (w, -w))[::1]], .0035).simplify(5e-4) for q0 in [math.pi / 2 + math.pi / 5 + i * 2 * math.pi / 5 for i in range(5)]], m3.OpType.Add)
    g = ext(rim_, BY0, BY1) - turn([(0, BY0 - .01), (.0515, BY0 - .01), (.0515, .4215), (.0480, .4225), (0, .4225)], c, (0, 1, 0), 48) - turn([(0, .4305), (.0480, .4305), (.0515, .4315), (.0515, BY1 + .01), (0, BY1 + .01)], c, (0, 1, 0), 48) - ext(gap_, .40, .46) - cyl((c[0], .4, c[2]), (c[0], .5, c[2]), .0121, n=20)
    g += U(turn([(.0120, .4082), (.0190, .4082), (.0200, .4120), (.0200, .4310), (.0120, .4310)], c, (0, 1, 0), 28), turn([(.0505, F0), (.0638, F0), (.0638, F1), (.0505, F1)], c, (0, 1, 0), 48))
    g -= box((c[0], F1 if b > 0 else BY1, c[2] + (.0628 if b > 0 else .0560)), (.0022, .0030, .0040))                                       # timing mark, straight up with cylinder 1 at the top
    E(f'cam_pulley_{sd[b]}', f'Camshaft pulley, {nm[b]} bank', [(g.simplify(5e-5), 'steel')], tuple(V(b * .08, .24, .08)), tag=dict(anim='cam', c=[c[0], 0, c[2]]), src='pub', fn='Twice as many teeth as the crank sprocket, so the cams turn at half speed.', note='48 teeth and position are worked out from Toyota’s timing belt diagram; spokes follow its drawing by eye.', seats={0: [(c[0], .4310, c[2])]})

roller = lambda x, z, r: turn([(.0150, BY0 + .0004), (.0168, BY0 + .0004), (.0172, .4200), (r - .0040, .4200), (r - .0040, BY0 + .0004), (r - .0008, BY0 + .0004), (r, BY0 + .0012), (r, BY1 - .0012), (r - .0008, BY1 - .0004), (r - .0040, BY1 - .0004), (r - .0040, .4360), (.0172, .4360), (.0168, BY1 - .0020), (.0150, BY1 - .0020)], (x, 0, z), (0, 1, 0), 44)      # smooth roller with its bearing
post = lambda x, z, y0: U(turn([(.0039, y0), (.0125, y0), (.0125, .4105), (.0100, .4120), (.0100, .4180), (.0155, .4180), (.0155, .4335), (.0039, .4335)], (x, 0, z), (0, 1, 0), 18))
E('idler', 'Timing belt idler pulley', [(roller(*ID2), 'machined'), (post(ID2[0], ID2[1], .3924), 'dark_steel')], (-.10, .28, -.02), fn='Guides the belt.', note='The No. 2 idler, between the two cam pulleys. Position from Toyota’s timing belt diagram; its post is estimated.', seats={0: [(ID2[0], .4335, ID2[1])]})

PIV, PUSH = V(XC + .0690, ZC + .0520), V(XC + .0985, ZC + .0560)
armc = CS.batch_boolean([CS.batch_boolean([CS.circle(r, 24).translate([float(x), float(z)]) for x, z, r in q], m3.OpType.Add).hull() for q in ([(*PIV, .0125), (ID1[0], ID1[1], .0125)], [(*PIV, .0110), (*PUSH, .0065)])], m3.OpType.Add)
arm_ = ext(armc, .4035, .4105) + cyl((PIV[0], .3924, PIV[1]), (PIV[0], .4110, PIV[1]), .0118, n=20) + cyl((PUSH[0], .4035, PUSH[1]), (PUSH[0], .4190, PUSH[1]), .0062, n=14)
arm_ = arm_ - ext(off(CS.batch_boolean([CS.circle(r, 24).translate([float(x), float(z)]) for x, z, r in ((*PIV, .0125), (ID1[0], ID1[1], .0125))], m3.OpType.Add).hull(), -.0060), .4085, .42)
TX, TY = XC + .0985, .4130
tens = U(turn([(0, -.0380), (.0125, -.0380), (.0145, -.0360), (.0145, .0230), (.0135, .0250), (0, .0250)], (TX, TY, ZC), (0, 0, 1), 20), ext(outline([(TX - .0088, ZC - .0620), (TX + .0088, ZC - .0620), (TX + .0100, ZC - .0300), (TX - .0088, ZC - .0300)], .003), .3924, .4030), ext(outline([(TX - .0100, ZC + .0050), (TX + .0120, ZC + .0050), (TX + .0240, ZC + .0280), (TX + .0240, ZC + .0420), (TX + .0090, ZC + .0420), (TX + .0040, ZC + .0250), (TX - .0100, ZC + .0200)], .003), .3924, .4030))
tens -= U([cyl(at(x, .38, z), at(x, .42, z), .0038, n=8) for x, z in TENB])
rod_ = turn([(0, .0200), (.0050, .0200), (.0050, .0485), (.0036, .0500), (0, .0500)], (TX, TY, ZC), (0, 0, 1), 10)
boot_ = turn([(.0046, .0245), (.0120, .0245), (.0120, .0290), (.0085, .0300), (.0100, .0320), (.0070, .0335), (.0046, .0335)], (TX, TY, ZC), (0, 0, 1), 14)
E('tensioner', 'Timing belt tensioner', [(tens.simplify(5e-5), 'alu_rough'), (roller(*ID1), 'machined'), (U(post(ID1[0], ID1[1], .4036), arm_, hexb((PIV[0], .4110, PIV[1]), (0, 1, 0), .010, .005, .0045), hexb((ID1[0], .4335, ID1[1]), (0, 1, 0), .010, .005, .0060)), 'dark_steel'), (rod_, 'steel'), (boot_, 'rubber')], (.10, .28, -.02),
  fn='Keeps constant tension using a hydraulic plunger that pushes the No. 1 idler against the belt.', note='Idler position from Toyota’s timing belt diagram; the plunger and arm follow its drawing by eye.', seats={0: [tuple(at(x, .4030, z)) for x, z in TENB]})

WX, WZ = WP[0] - XC, WP[1] - ZC
wcs = off(off(CS.batch_boolean([CS.circle(.0445, 40).translate([WP[0], WP[1]]), CS.batch_boolean([CS.circle(.0170, 20).translate([XC + x, ZC + z]) for x, z in ((-.014, .150), (.050, .142))], m3.OpType.Add).hull(), CS.batch_boolean([CS.circle(.0170, 20).translate([XC + x, ZC + z]) for x, z in ((-.014, .154), (-.068, .146))], m3.OpType.Add).hull(), *[CS.circle(.0090, 16).translate([XC + x, ZC + z]) for x, z in WPB]], m3.OpType.Add), .007), -.007).simplify(2e-4)
wpb = [splate(p, .3926, .3990, r=.0012) for p in wcs.to_polygons()[:1]] + [scyl(at(WX, .3930, WZ), at(WX, .4070, WZ), .0330, .0270), scyl(at(.050, .3930, .142), at(.050, .4045, .142), .0135, .0115), scyl(at(-.068, .3930, .146), at(-.068, .4045, .146), .0135, .0115)] + [scyl(at(x, .3930, z), at(x, .4034, z), .0088, e=.0008) for x, z in WPB] + [srod(at(WX, .4010, WZ), at(x, .4010, z), .0030) for x, z in WPB]
wpc = thin(cast(join(wpb, k=.004), h=.0022, tol=.0003), 1300).trim_by_plane([0, 1, 0], .3926).trim_by_plane([0, -1, 0], -.4095) - U([cyl(at(x, .38, z), at(x, .42, z), .0036, n=6) for x, z in WPB], [cyl(at(x, .4030, z), at(x, .42, z), .0086, n=12) for x, z in WPB])
cup = turn([(0, BY0 - .0006), (.0200, BY0 - .0006), (WP[2] - .0010, BY0 - .0006), (WP[2], BY0 + .0008), (WP[2], BY1 - .0010), (WP[2] - .0008, BY1 - .0004), (WP[2] - .0030, BY1 - .0004), (WP[2] - .0030, BY0 + .0040), (.0110, BY0 + .0040), (.0105, .4300), (.0080, .4310), (0, .4310)], (WP[0], 0, WP[1]), (0, 1, 0), 32)
imp = U(cyl(at(WX, .3720, WZ), at(WX, .4120, WZ), .0065, n=16), turn([(0, .3880), (.0320, .3880), (.0320, .3900), (0, .3900)], (WP[0], 0, WP[1]), (0, 1, 0), 32), [ext(outline([tuple(V(WP[0], WP[1]) + r * V(math.cos(q + t), math.sin(q + t))) for r, t in ((.009, 0), (.020, .28), (.0315, .72), (.0315, .79), (.020, .36), (.009, .16))]), .3750, .3885) for q in np.linspace(0, 2 * np.pi, 7)[:-1]])
E('water_pump', 'Water pump', [(wpc.simplify(5e-5), 'alu_rough'), (cup.simplify(5e-5), 'machined'), (imp, 'steel')], (0, .19, .10), system='Cooling', fn='Driven by the back of the timing belt, which is why the two are usually replaced together.', note='Held by four bolts and two nuts. Pulley position from Toyota’s timing belt diagram; housing outline by eye.', seats={0: [tuple(at(x, .4030, z)) for x, z in WPB]})

# covers: one plastic shell a few millimetres outside the belt, split into an upper and a lower piece
ring_at = lambda x, z, r: CS.circle(r, 32).translate([float(x), float(z)])
near_ = off(core_, .0088) + CS.batch_boolean([ring_at(*CAMS[b], .0698) for b in both_b] + [ring_at(ID1[0], ID1[1], .0385), ring_at(ID2[0], ID2[1], .0380), CS.batch_boolean([ring_at(XC, ZC, .0430), ring_at(WP[0], WP[1], .0400), ring_at(TX + .0040, ZC - .0260, .0160), ring_at(TX + .0040, ZC + .0540, .0160)], m3.OpType.Add).hull(), outline([(CAMS[-1][0], CAMS[-1][1] - .02), (CAMS[-1][0], CAMS[-1][1] + .0310), (CAMS[1][0], CAMS[1][1] + .0310), (CAMS[1][0], CAMS[1][1] - .02)])], m3.OpType.Add)
full = off(off(off(off(near_, .022), -.022), -.006), .006).simplify(7e-4)
full = max((CS([p]) for p in full.to_polygons()), key=lambda c: c.area())
split = outline([(XC - .40, ZC + .60), (XC - .40, ZC), (XC - .1080, ZC), (XC - .1080, ZC + .2150), (XC - .1000, ZC + .2220), (XC + .1050, ZC + .2220), (XC + .1130, ZC + .2150), (XC + .1130, ZC + .1400), (XC + .40, ZC + .1400), (XC + .40, ZC + .60)])
up_cs, lo_cs = full ^ split, (full - off(split, .0004)).simplify(1e-4)
lo_cs = max((CS([p]) for p in lo_cs.to_polygons()), key=lambda c: c.area())


def ear(cs, c, deg, d=.0080):
    """A bolt lug's centre: just outside the outline, in a given direction from c."""
    u = V(math.cos(math.radians(deg)), math.sin(math.radians(deg)))
    q = [np.asarray(c, float) + u * r for r in np.linspace(.01, .30, 1161)]
    return next(p for p in q if (CS.circle(.0004, 4).translate(p.tolist()) ^ cs).is_empty()) + u * d


def tcover(cs, back, lugs, y1=.4040, extra=None):
    """Shell with a front plate, a wall behind its edge, a rib round the lip and bolt lugs at the back."""
    lug = CS.batch_boolean([disc(.0078, tuple(p), n=14) for p in lugs], m3.OpType.Add)
    inner, brim, wide = off(cs, -.0024).simplify(4e-4), off(cs, .0016).simplify(4e-4), off(off(CS.batch_boolean([disc(.0078, tuple(p), n=14) for p in lugs], m3.OpType.Add) + cs, .004), -.004).simplify(4e-4)
    m = ext(cs, .4462, .4480) + ext(cs - inner, back, .4472) + ext(brim - inner, back, back + .0030)
    m += ext(wide - inner, y1 - .0030, y1) + ext(lug - inner, back, y1)
    return m - U([cyl((p[0], .38, p[1]), (p[0], .42, p[1]), .0034, n=8) for p in lugs])


c1, c2 = CAMS[1], CAMS[-1]
UPB = [ear(full, c1, 12), ear(full, c1, 88), ear(full, c2, 172), ear(full, c2, 143), ear(full, (XC - .055, ZC + .25), 90), ear(full, (XC + .050, ZC + .25), 90)]
LOB = [ear(full, (XC, ZC), q, .0092) for q in (-152, -90, -45)] + [ear(full, (XC, ZC + .10), 168), ear(full, (XC + .06, ZC + .08), 8)]
rib_ = lambda cs, a, b: ext((off(cs, -a) - off(cs, -b)).simplify(3e-4), .4478, .4484)
uc = tcover(up_cs, .3956, UPB) + U([rib_(ring_at(*CAMS[b], .0698) ^ up_cs, .0080, .0100) for b in both_b], rib_(off(up_cs, -.012), .001, .0028))
lc = tcover(lo_cs, .4112, LOB, .4142) - cyl((XC, .3, ZC), (XC, .6, ZC), .0300, n=32)
slotb = ext(off(core_, .0055) - off(core_, -.0075), .4090, .4458)                          # where the belt runs through from one cover to the other
uc, lc = uc - slotb, lc - slotb - ext(off(up_cs, .0003), .40, .47)
lc += U(rib_(off(lo_cs, -.010), .001, .0028), turn([(.0300, .4463), (.0322, .4463), (.0322, .4484), (.0300, .4484)], ax, (0, 1, 0), 32), [box((XC + r * math.sin(q), .4480, ZC + r * math.cos(q)), (.0010, .0010, .0050), rot('y', math.degrees(q))) for q in np.radians([-15, -10, -5, 0, 5, 10, 15]) for r in (.0375,)])            # with the ignition timing scale
ICB = [tuple(bk(b, .300, t, 0)[[0, 2]]) for b in both_b for t in (.060, .005)] + [(XC - .0380, ZC + .2350), (XC + .0060, ZC + .2350)]
ics = off(off(CS.batch_boolean([ring_at(*CAMS[b], .0690) for b in both_b] + [outline([(XC - .150, ZC + .2240), (XC - .150, ZC + .3040), (XC + .150, ZC + .3040), (XC + .150, ZC + .2240)])], m3.OpType.Add), .012), -.012).simplify(8e-4)
holes_ = CS.batch_boolean([ring_at(*CAMS[b], .0270) for b in both_b] + [ring_at(ID2[0], ID2[1], .0215)], m3.OpType.Add)
lipi = ext(CS.batch_boolean([ring_at(*CAMS[b], .0300) for b in both_b] + [ring_at(ID2[0], ID2[1], .0245)], m3.OpType.Add) - holes_, .3900, .3950)
ic = ext(ics - holes_, .3926, .3950) + (ext(ics - off(ics, -.0022).simplify(4e-4), .3890, .3950) - ext([(XC - .0600, ZC + .19), (XC + .0300, ZC + .19), (XC + .0300, ZC + .24), (XC - .0600, ZC + .24)], .38, .3926)) + lipi + U([cyl((x, .3862 if i < 4 else .3922, z), (x, .3956, z), .0085, n=16) for i, (x, z) in enumerate(ICB)]) - U([cyl((x, .37, z), (x, .40, z), .0034, n=8) for x, z in ICB])
E('timing_cover_i', 'Inner timing cover', [(ic, 'plastic')], (0, .13, .10), src='der', fn='Back plate behind the cam pulleys. It keeps oil and grit off the belt from the engine side.', note='Toyota’s No. 3 cover, held by six bolts, with openings for both cams and the upper idler. Shape by eye round the published belt path.', seats={0: [(x, .3956, z) for x, z in ICB]})
E('timing_cover_u', 'Upper timing cover', [(uc, 'plastic')], (0, .56, .16), src='der', fn='Keeps dirt off the belt.', note='Drawn a few millimetres outside the published belt path; outline by eye.', seats={0: [(p[0], .4040, p[1]) for p in UPB]})
E('timing_cover_l', 'Lower timing cover', [(lc.simplify(5e-5), 'plastic')], (0, .56, -.06), src='der', fn='Sits behind the crankshaft pulley.', note='Drawn a few millimetres outside the published belt path; outline by eye.', seats={0: [(p[0], .4142, p[1]) for p in LOB]})

vee = lambda mid, n: [q for i in range(n) for q in ((.0730, mid + (i - n / 2) * .00356), (.0704, mid + (i - n / 2 + .5) * .00356))] + [(.0730, mid + n / 2 * .00356)]                 # poly-V grooves
rim_ = turn([(.0570, .4490), (.0742, .4490), (.0742, .4500), (.0730, .4506), *vee(.4579, 4), (.0742, .4654), (.0742, .4686), *vee(.4797, 6), (.0730, .4907), (.0742, .4913), (.0742, .4922), (.0570, .4922)], ax, (0, 1, 0), 44)
rub = turn([(.0528, .4500), (.0572, .4500), (.0572, .4912), (.0528, .4912)], ax, (0, 1, 0), 36)
hubp = turn([(.01725, .4452), (.0240, .4452), (.0270, .4640), (.0480, .4660), (.0490, .4500), (.0530, .4500), (.0530, .4912), (.0490, .4912), (.0480, .4720), (.0270, .4720), (.0240, .4790), (.01725, .4790)], ax, (0, 1, 0), 36)
hubp -= U([cyl(at(s * .0365, .44, 0), at(s * .0365, .50, 0), .0042, n=12) for s in (-1, 1)], [cyl(at(.0370 * math.cos(q), .44, .0370 * math.sin(q)), at(.0370 * math.cos(q), .50, .0370 * math.sin(q)), .0060, n=12) for q in (1.0, math.pi - 1.0, math.pi + 1.0, -1.0)], box(at(0, .46, .0180), (.0050, .06, .0056)))      # two threaded puller holes, four casting holes, keyway
rim_ -= box(at(0, .4490, .0745), (.0020, .0060, .0040))                             # timing groove, against the scale on the cover
E('crank_pulley', 'Crankshaft pulley', [(rim_, 'dark_steel'), (rub, 'rubber'), (hubp, 'dark_steel')], (0, .74, -.06), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='Drives the accessory belts and damps crankshaft vibration.', note='Six outer grooves for the alternator and air conditioning belt, four inner ones for the power steering belt. A rubber ring between hub and rim soaks up vibration.', seats={0: [tuple(at(0, .4790, 0))], 1: [tuple(at(0, .4790, 0))]})
# ---- accessories ------------------------------------------------------------------------------------------------
from cast import *
from hardware import *
from shapely.geometry import LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
ALT, AC_, PS = (-.475, .605), (-.445, .385), (.045, .528)      # pulley centres; the steering pump sits where its belt comes out at the catalog length
YA, YP = .4797, .4579                            # belt planes: the steering pump's belt runs inside, the alternator and compressor belt outside and comes off first (RM915E 14-141)
FY, FB = frame((0, 1, 0)), frame((0, -1, 0))    # part drawn along its own shaft: FY has x forward, y up, shaft toward the belts; FB has x rearward, y up, shaft toward the gearbox
pol = lambda n, r, a=0.: [(r * math.cos(t), r * math.sin(t)) for t in a + np.linspace(0, 2 * np.pi, n + 1)[:-1]]
arr = lambda m, n, a=0.: [m.rotate([0, 0, a + 360 / n * i]) for i in range(n)]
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


def hexhead(p, d, s=.010, shank=.0, stud=0.):
    """Light flange bolt or nut for places nobody looks at closely. stud > 0 lets the thread stick out of a nut."""
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    out = [cyl(p, p + d * s * .62, s / math.sqrt(3), n=6), cyl(p, p + d * s * .16, s * .82, s * .72, 14)]
    if shank:
        out.append(cyl(p - d * shank, p, s * .30, n=8))
    if stud:
        out.append(cyl(p, p + d * (s * .62 + stud), s * .29, n=8))
    return U(out)


def socket(p, d, up=None, w=.020, t=.014, L=.020, pins=2):
    """A plugged-in connector: collar, lock tab, and its wires cut short behind it."""
    F = aim(d, up)
    h = U(ext(tile(t, w), 0, L, 'xy'), ext(tile(t + .003, w + .003), L * .10, L * .42, 'xy'), box((t / 2 + .0018, 0, L * .5), (.0036, w * .42, L * .76)), box((t / 2 + .0034, 0, L * .82), (.0036, w * .5, .0035)))
    q = np.linspace(-1, 1, pins) * w * .5 * (1 - 1 / pins)
    return [(place(h, p, F), 'plastic'), (place(U([cyl((0, y, L * .8), (0, y, L + .004), .0013, n=6) for y in q]), p, F), 'loom')]


def aim(d, up=None):
    """Frame whose third column is d and first column leans toward up."""
    F = frame(d)
    if up is None:
        return F
    u = np.asarray(up, float) - F[:, 2] * (F[:, 2] @ np.asarray(up, float))
    u /= np.linalg.norm(u)
    return np.column_stack([u, np.cross(F[:, 2], u), F[:, 2]])


def groove(r, w, ribs, z0=0., pitch=.00356, g=.0026):
    """Rim profile of a ribbed belt pulley, (radius, height), ribs centred in the width w."""
    a = z0 + (w - ribs * pitch) / 2
    return [(r + .0014, z0), (r + .0014, a - .0004)] + [q for i in range(ribs) for q in ((r, a + i * pitch), (r - g, a + (i + .5) * pitch))] + [(r, a + ribs * pitch), (r + .0014, z0 + w - a + z0 + .0004), (r + .0014, z0 + w)]


# alternator: two die-cast frames clamp the laminated stator with four through bolts. Drawn along the shaft, rear cover at 0
on = lambda c, y, m: [(place(q, (c[0], y, c[1]), FY), t) for q, t in m]
at_ = lambda c, y, p: tuple(V(c[0], y, c[1]) + FY @ np.array(p, float))
lug = [(-.020, -.070), (-.008, .069)]
thru = pol(4, .0605, math.radians(33))
posts = lambda z0, z1: ext(fillet(merge(disc(.055, n=32), [disc(.0068, p, 10) for p in thru]), .004, 8), z0, z1, 'xy')
mount = lambda z0, z1, *g: ext(fillet(merge(disc(.0590, n=32), [ear(lug[k], *q) for k, q in g]), .008, 10), z0, z1, 'xy')
slots = lambda z0, z1: U([box((.0585, 0, (z0 + z1) / 2), (.025, .0078, z1 - z0)).rotate([0, 0, a]) for a in np.arange(0, 360, 360 / 26) if min(abs(a - 254), abs(a - 97)) > 14])        # none under the lugs
front = turn([(0, .0745), (.0605, .0745), (.0605, .092), (.0575, .099), (.051, .103), (.024, .1035), (.021, .107), (0, .107)], n=32) + posts(.0745, .0980) + mount(.0905, .1005, (0, ((-.012, -.052), .0125, .016)), (1, ((-.004, .052), .0100, .014)))
front -= turn([(0, .07), (.0562, .07), (.0562, .091), (.048, .0995), (0, .0995)], n=32) + slots(.0790, .1040) + U([ext(sector(.0260, .0420, a - .075, a + .075, 2), .09, .12, 'xy') for a in np.linspace(0, 2 * np.pi, 25)[:-1]])
front += turn([(.0125, .0985), (.0245, .0985), (.0215, .107), (.0125, .107)], n=24)
back = turn([(0, .017), (.049, .017), (.0565, .022), (.0605, .030), (.0605, .0465), (0, .0465)], n=30) + posts(.0225, .0465) + mount(.0300, .0440, (0, ((-.012, -.052), .0125, .016)))
back -= turn([(0, .021), (.047, .021), (.0562, .031), (.0562, .05), (0, .05)], n=32) + slots(.0215, .0410)
hole = U([cyl((*p, 0), (*p, .2), .0038, n=12) for p in lug])
stack = turn([(.050, .0465)] + [(.0594 if i % 2 else .0602, .0465 + .0035 * i) for i in range(9)] + [(.050, .0745)], n=32)
loops = CS([[(r * math.cos(a), r * math.sin(a)) for i in range(24) for r, a in ((.0468, .2618 * i), (.0540, .2618 * i + .025), (.0540, .2618 * i + .165), (.0468, .2618 * i + .19))]]) - disc(.0435, n=20)
wind = U(ext(loops, .0745, .0850, 'xy'), ext(loops, .0340, .0465, 'xy'))
rotor = U(cyl((0, 0, .024), (0, 0, .097), .0085, n=12), cyl((0, 0, .034), (0, 0, .086), .0430, n=24), *[arr(box((.034, 0, z), (.021, .0016, .010), rot('z', 28)), 11) for z in (.0905, .0295)])
cup = ext(CS([pol(24, .0495, .13)]), .0035, .0185, 'xy') ^ turn([(0, .0015), (.043, .0015), (.0495, .008), (.0510, .0185), (0, .0185)], n=36)
cup += U(arr(box((.0490, 0, .0115), (.0030, .0030, .0140)), 12, 7.5)) - cyl((0, 0, -.01), (0, 0, .02), .044)
cup -= U([box((r, 0, 0), (.0040, .0200, .02)).rotate([0, 0, a]) for a in (20, 200, 290) for r in (.0215, .0285, .0355)], cyl((0, 0, -.01), (0, 0, .0045), .0135, n=20), box((.018, .046, .0125), (.017, .012, .008)))
bp = V(.0180, .0430, .0110)                      # charge terminal: the stud points up out of a window in the rear cover
rim = turn([(.0230, 0)] + groove(.0311, .0254, 6) + [(.0275, .0254), (.0245, .0225), (.0225, .0120), (.0145, .0120), (.0145, .0135), (0, .0135), (0, -.0090), (.0120, -.0090), (.0120, 0)], (0, 0, YA - .3512 - .0127), n=26)
alt = [(U(front, back) - hole, 'alu'), (stack, 'dark_steel'), (wind, 'copper'), (rotor, 'iron'), (U(cup, [hexhead((*p, .0015), (0, 0, -1), .008, stud=.003) for p in pol(3, .0385, 2.45)]), 'steel'),
       (turn([(0, 0), (.0090, 0), (.0090, .008), (.0075, .012), (0, .012)], bp, (0, 1, 0), 18), 'black'), (U([hexhead((*p, .0225), (0, 0, -1), .008, .054) for p in thru]), 'steel'), (hexhead(bp + [0, .012, 0], (0, 1, 0), .010, stud=.006), 'copper'),
       (rhull([bp + [.002, .0175, 0], bp + [.002, .0210, 0], bp + [.013, .0175, -.004]], [.0095, .0085, .0060], 12) - cyl(bp, bp + [0, .0175, 0], .0085, n=16), 'rubber'), (cyl(bp + [.012, .0175, -.004], bp + [.027, .0155, -.010], .0042, n=10), 'loom'), (U(rim, hexhead((0, 0, YA - .3512 + .0008), (0, 0, 1), .022, stud=.003)), 'steel')]
E('alternator', 'Alternator', on(ALT, .3512, alt + socket((-.0465, 0, .0105), (-1, 0, 0), (0, 0, 1), .022, .013, .020, 4)), (-.50, .22, .16), system='Electrical', fn='Charges the battery and runs the electrics while the engine turns.',
  note='Finned frames, rear cover and pulley follow Toyota’s exploded drawing (RM917E) by eye. The 65 mm six-groove pulley comes from a parts catalog.', seats={0: [at_(ALT, .3512, (*lug[0], .1005))], 1: [at_(ALT, .3512, (*lug[1], .1005))], 2: [at_(ALT, .3512, (-.0665, 0, .0105))]})

# A/C compressor: swash-plate body in bolted sections, belt pulley running on the nose around a fixed clutch coil
lobes = pol(5, .0470, math.pi / 2 + .32)
sect = lambda r, z0, z1: ext(fillet(merge(disc(r, n=30), [disc(.0092, p, 8) for p in lobes]), .005, 6), z0, z1, 'xy')
feet = [(.142, .0615), (.142, -.0615), (.034, -.0615), (.034, .0615)]            # the last lug stays empty: three bolts hold it
body = U(turn([(0, -.004), (.034, -.004), (.040, .0015), (0, .0015)], n=28), sect(.0515, .001, .0225), sect(.0490, .0225, .0245), sect(.0530, .0245, .0755), sect(.0500, .0755, .0775), sect(.0530, .0775, .1260), sect(.0495, .1260, .1280), sect(.0520, .1280, .1500), turn([(0, .149), (.046, .149), (.042, .156), (.022, .158), (.022, .166), (0, .166)], n=32))
body += U(sum([arr(box((.0535, 0, (a + b) / 2), (.0045, .0026, b - a)), 5, 107.7 + q) for a, b in ((.0260, .0740), (.0790, .1245)) for q in (-20, -4, 12)], []))
body += U([M.batch_hull([cyl((-.042, y, z), (.030, y, z), .0095, n=14), box((-.004, y * .72, z), (.060, .004, .0175))]) for z, y in feet])
sp, sd_ = V(.020, .050, .0738), V(.79, .325, .52)          # suction port leans the way its pipe leaves
body += U(place(ext(soft(tile(.056, .042, .006), .004), 0, .036, 'xy'), (.007, .0300, .0738), np.column_stack([[1, 0, 0], [0, 0, -1], [0, 1, 0]])), turn([(0, 0), (.0117, 0), (.0117, .0025), (0, .0025)], (-.007, .0655, .0738), (0, 1, 0), 20), cyl(sp - sd_ * .018, sp + sd_ * .013, .0140, n=24))
body -= U(cyl((-.007, .048, .0738), (-.007, .08, .0738), .0072, n=20), cyl(sp - sd_ * .004, sp + sd_ * .03, .0092, n=20), [cyl((-.05, y, z), (.04, y, z), .0038, n=12) for z, y in feet])
rim = turn([(.0230, .1755), (.0230, .1665), (.0280, .1665), (.0280, .1755), (.0500, .1755), (.0500, .1650), (.0588, .1650)] + groove(.0588, .0254, 6, YA - .2932 - .0127) + [(.0560, .1992), (.0440, .1992), (.0440, .1950), (.0300, .1950), (.0300, .1992), (.0230, .1992)], n=26)
plate = turn([(.0200, .2000), (.0545, .2000), (.0545, .2028), (.0450, .2034), (.0430, .2052), (.0290, .2052), (.0270, .2034), (.0200, .2034)], n=28)
tri = U(ext(fillet(merge(disc(.019), [ear(p, (0, 0), .0070, .0190, 14) for p in pol(3, .0470, math.pi / 2)]), .006, 10), .2034, .2052, 'xy'), turn([(0, .185), (.0165, .185), (.0165, .2075), (.0145, .2090), (0, .2090)], n=24), [turn([(0, .2030), (.0042, .2030), (.0042, .2060), (.0030, .2070), (0, .2070)], (*p, 0), (0, 0, 1), 10) for p in pol(3, .0470, math.pi / 2)])
comp = [(body, 'alu_rough'), (rim, 'dark_steel'), (U(plate, tri), 'steel'), (hexhead((0, 0, .2085), (0, 0, 1), .010), 'dark_steel'), (turn([(.0295, .160), (.0485, .160), (.0485, .1740), (.0295, .1740)], n=36), 'black'), (U([hexhead((*p, .1500), (0, 0, 1), .009) for p in lobes]), 'steel'),
        (U(pipe([(-.030, .034, .162), (-.036, .046, .160), (-.034, .055, .148), (-.030, .049, .128), (-.030, .046, .120)], .0022, 6, 4), box((-.030, .041, .118), (.022, .012, .016))), 'loom')]
E('ac_compressor', 'A/C compressor', on(AC_, .2932, comp + socket((-.030, .046, .118), (0, 1, 0), (0, 0, 1), .019, .013, .016)), (-.46, .20, -.14), system='Cooling', fn='Pumps refrigerant for the air conditioning. Its clutch cycles on and off.',
  note='Bolted sections, lugs, clutch and coil lead follow Toyota’s exploded drawing of the Camry with this engine (RM915E) by eye.', seats={0: [at_(AC_, .2932, (.030, y, z)) for z, y in feet[:3]], 1: [at_(AC_, .2932, (-.030, .062, .118))]})

# power steering pump: cast body, rear housing on four bolts, flow valve across the top, two ears outside the pulley
ears = [(-.0600, .0240), (-.0200, -.0655)]
psb = join(scyl((0, 0, .010), (0, 0, .046), .0330), sbox((0, 0, .008), (.066, .066, .014), .006), scyl((0, 0, .044), (0, 0, .069), .0200, .0165), k=.006)
psb = join(psb, scyl((-.043, .0250, .030), (.036, .0250, .030), .0130), scyl((-.034, -.0200, .027), (-.012, -.0100, .027), .0125), scyl((-.010, .030, .035), (-.010, .046, .035), .0115), srod((*ears[0], .052), (-.020, .010, .044), .0100, .0110), srod((*ears[1], .052), (-.006, -.022, .044), .0100, .0110), k=.007)
psb = thin(cast(psb, .0020, .0003), 1700) + U([cyl((*p, .0445), (*p, .0560), .0115, n=20) for p in ears])
psb -= U(box((-.04, -.02, .0660), (.12, .16, .02)) - cyl((0, 0, 0), (0, 0, .1), .0230, n=20), [cyl((*p, 0), (*p, .1), .0038, n=12) for p in ears])
strap = ext(fillet(merge(ear((-.030, -.030), (-.002, -.030), .0075, .0075, 12), [ear((-.030, -.030), ears[1], .0085, .0090, 14), ear((-.030, .018), (-.030, -.030), .0075, .0085, 12)]), .006, 10) - disc(.0038, ears[1], 12), -.0020, .0010, 'xy')
spin = turn([(.0410, 0)] + groove(.0531, .0182, 4) + [(.0445, .0182), (.0435, .0090), (.0300, .0060), (.0170, .0060), (.0150, .0100), (0, .0100), (0, -.026), (.0085, -.026), (.0085, 0), (.0170, .0025), (.0300, .0025), (.0410, .0055)], (0, 0, YP - .385 - .0091), n=30) - U([M.batch_hull([cyl((r * math.cos(t), r * math.sin(t), .07), (r * math.cos(t), r * math.sin(t), .12), .0060, n=12) for t in (a - .14, a + .14) for r in (.0285, .0340)]) for a in np.linspace(0, 2 * np.pi, 7)[:-1]])
union = U(cyl((-.030, -.0182, .027), (-.044, -.0245, .027), .0139, n=6), cyl((-.040, -.0227, .027), (-.052, -.0282, .027), .0105, n=20), cyl((-.050, -.0273, .027), (-.056, -.0300, .027), .0098, n=6))
psp = [(psb, 'alu_rough'), (strap, 'dark_steel'), (U(spin, hexhead((0, 0, YP - .385 + .0009), (0, 0, 1), .017, stud=.003)), 'steel'), (U(union, [hexhead((x, y, .0010), (0, 0, -1), .010) for x in (-.026, .026) for y in (-.026, .026)], cyl((.034, .025, .030), (.041, .025, .030), .0110, n=6)), 'steel'),
       (turn([(.0060, 0), (.0165, 0), (.0165, .004), (.0082, .006), (.0082, .017), (.0092, .019), (.0078, .021), (.0060, .021)], (-.010, .0430, .035), (0, 1, 0), 20), 'steel')]
E('ps_pump', 'Power steering pump', on(PS, .385, psp), (.32, .30, .06), system='Suspension & steering', fn='Supplies hydraulic pressure to the steering rack.', note='Built after the pump pages for this engine in Toyota’s Camry manual (RM915E). Position is estimated.', seats={0: [at_(PS, .385, (*p, .0560)) for p in ears]})


def ribbed(circles, y, ribs, pitch=.00356):
    """Poly-V belt on its path: flat back, ribs on the inside that drop into the pulley grooves."""
    p = belt_path(circles)
    gap = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1) > .015
    p = p[gap | np.roll(gap, 1) | (np.arange(len(p)) % 5 < 3)]                    # keep the tangent points, thin out the arcs
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.column_stack([t[:, 1], -t[:, 0]]) / np.linalg.norm(t, axis=1)[:, None]
    n *= np.sign(((p - p.mean(0)) * n).sum())
    w = ribs * pitch / 2
    q = [(.00225, -w), (.00225, w)] + [(-.0023 if i % 2 else -.0001, w - i * pitch / 2) for i in range(2 * ribs + 1)]
    k, m = len(p), len(q)
    v = np.array([(a[0] + b[0] * u, y + h, a[1] + b[1] * u) for a, b in zip(p, n) for u, h in q])
    f = np.array([g for i in range(k) for j in range(m) for a, b, c, d in [(i * m + j, i * m + (j + 1) % m, (i + 1) % k * m + (j + 1) % m, (i + 1) % k * m + j)] for g in ((a, b, c), (a, c, d))])
    s = solid(v, f)
    return s if s.volume() > 0 else solid(v, f[:, ::-1])


E('belt_alt', 'Alternator and A/C belt', [(ribbed([(XC, ZC, .0735, 1), (*AC_, .0595, 1), (*ALT, .0318, 1)], YA, 6), 'belt')], (-.30, .92, .06), fn='Ribbed belt off the crank pulley.', note='Six ribs, as the parts catalogs list. The path is longer than the catalog belt because the pulley centres here are estimated.')
E('belt_ps', 'Power steering belt', [(ribbed([(XC, ZC, .0735, 1), (*PS, .0535, 1)], YP, 4), 'belt')], (.14, .96, .0), fn='Second ribbed belt off the crank pulley.', note='Four ribs and about 883 mm around, as the parts catalogs list.')

# starter: gear-reduction type, yoke and solenoid side by side on one drive housing. Drawn in FB, so height is the distance toward the gearbox
SA, so, eyes = (-.345, .435), V(-.030, .055), [(.014, .0515), (-.005, -.0505)]         # motor axis; solenoid axis from it; the two bolt eyes
foot = [(-.018, -.016), (-.005, -.0505), (.013, -.020), (.0185, .004), (.014, .0515), (-.012, .024)]
hsg = join(scyl((0, 0, .038), (0, 0, .056), .0195), splate(foot, .0500, .0625, 'xy', .002, .0110), scyl((0, 0, .052), (0, 0, .080), .0338, .0342), scyl((*so, .058), (*so, .083), .0275), sbox((*so * .5, .070), (.030, .034, .022), .005), k=.005)
hsg = thin(cast(cut(hsg, scyl((*so, .078), (*so, .09), .0215), k=.001), .0016, .0003), 1600) ^ box((0, 0, .05), (.2, .2, .0655)) - box((0, 0, .0), (.2, .2, .076))
hsg -= U([cyl((*e, 0), (*e, .1), .0038, n=12) for e in eyes], [cyl((*e, .0620), (*e, .0800), .0100, n=20) for e in eyes], box((0, .02, .0), (.2, .2, .0998)) ^ cyl((0, 0, .02), (0, 0, .0499), .06) - cyl((0, 0, 0), (0, 0, .1), .0200))
tie = [V(.0275, -.0255), V(-.0275, .0255)]
endf = turn([(0, .138), (.0345, .138), (.0345, .150), (.0320, .1535), (.0165, .1535), (.0150, .1560), (0, .1560)], n=32) + U([ext(ear(p, p * .7, .0050, .0080, 12), .1400, .1480, 'xy') for p in tie]) - U(arr(box((.0250, 0, .1540), (.0110, .0050, .0040)), 3, 60))
sol = turn([(0, .080), (.0250, .080), (.0250, .1265), (.0238, .1280), (0, .1280)], (*so, 0), n=32) + U([box((*so + V(math.cos(a), math.sin(a)) * .0245, .1265), (.0060, .0060, .0050), rot('z', math.degrees(a))) for a in np.linspace(.4, 6.68, 5)[:-1]])
lid = turn([(0, .1275), (.0225, .1275), (.0225, .1360), (.0205, .1390), (0, .1390)], (*so, 0), n=28) + U(box((*so + V(-.0030, 0), .1405), (.0300, .0035, .0060)), box((*so + V(.0135, .0125), .1400), (.0130, .0110, .0080)))
main, field = so + V(-.0080, .0040), so + V(.0070, -.0110)
strap = M.batch_hull([box((*field, .1425), (.0110, .0110, .0014)), box((*(field * .55 + V(.0135, .0100)), .1425), (.0090, .0080, .0014))])
star = [(hsg, 'alu_rough'), (U(turn([(0, .0785), (.0330, .0785), (.0330, .1385), (0, .1385)], n=40), sol), 'dark_steel'), (endf, 'alu'), (lid, 'black'),
        (U(gear((0, 0, .0275), (0, 0, 1), .0150, .0115, 11, .0042, 0), cyl((0, 0, .0385), (0, 0, .0400), .0125, n=20), cyl((0, 0, .0265), (0, 0, .045), .0060, n=12), [hexhead((*p, .1480), (0, 0, 1), .008, .070) for p in tie]), 'steel'),
        (U(cyl((*main, .138), (*main, .1435), .0070, n=16), cyl((*main, .142), (*main, .1660), .0036, n=10), strap, cyl((*field, .138), (*field, .1418), .0060, n=14), hexhead((*field, .1430), (0, 0, 1), .011, stud=.004), pipe([(.0135, .0140, .1425), (.0150, .0120, .1455), (.0140, .0080, .1495)], .0030, 8, 4)), 'copper')]
star = [(place(m, (SA[0], 0, SA[1]), FB), t) for m, t in star + [(m, t) for m, t in socket((*(so + V(.0135, .0125)), .1420), (0, 0, 1), (0, 1, 0), .010, .009, .013, 1)]]
st_ = lambda p: tuple(V(SA[0], 0, SA[1]) + FB @ np.array(p, float))
E('starter', 'Starter motor', star, (-.40, -.12, .02), system='Electrical', fn='Electric motor that spins the engine through the flex plate.', note='Yoke, solenoid, end frame and open pinion follow Toyota’s exploded drawing (RM917E) by eye.', seats={0: [st_((*e, .0620)) for e in eyes], 1: [st_((*main, .1435))]})

# ---- intake and fuel --------------------------------------------------------------------------------------------
# lower manifold: one casting that drops six oval ports from the plenum flange, three to each head, with the injector bosses on the outside
row3 = {b: [CYL_Y[n] for n in ((5, 3, 1) if b > 0 else (6, 4, 2))] for b in both_b}
PTY = {n: .3425 - .0375 * n for n in range(1, 7)}                  # the six ports stand in one row under the plenum
IU = lambda b: V(b * .45, 0, .893)                                 # injector direction, tip to rail
ip = lambda b, y, l=0.: V(XC + b * .060, y, .7235) + IU(b) * l     # a point l above an injector's seat
PLB = [(XC - .0490, .3050), (XC + .0490, .2675), (XC - .0490, .1360), (XC + .0490, .1000)]      # plenum bolts
lugs_i = [(XC + b * .0775, y + e) for b in both_b for y in row3[b][:2] for e in (.024, .072)] + [(XC + .0775, .3630), (XC + .0775, .0910), (XC - .0775, .0530)]
posts_i = [(XC + b * .0700, y + .048) for b in both_b for y in row3[b][:2]]
flange6 = fillet(merge(CS(), [CS.batch_hull([disc(.0225, (XC + bank_of(n) * .006 + e, y), 16) for e in (-.007, .007)]) for n, y in PTY.items()] + [ear(p, (XC + (p[0] - XC) * .5, p[1]), .0105, .0150, 10) for p in PLB]), .009, 8)
flange_pts = max(flange6.to_polygons(), key=len)
way = lambda n, e: [V(XC + bank_of(n) * .006 + e * .56, PTY[n], .7480)] + [(V(XC + bank_of(n) * .0160, 0, .7270) + V(0, (PTY[n] + CYL_Y[n]) / 2 + e * .6, 0))] + [bk(bank_of(n), .264, t, CYL_Y[n] + e) for t in (-.1060, -.0800)]
low = join([stube(way(n, e), [.0200, .0195, .0205], 4) for n in PTY for e in (-.0125, .0125)], [splate([(bk(b, s, t, 0)[0], bk(b, s, t, 0)[2]) for t, s in ((-.0880, .238), (-.0880, .291), (-.0990, .291), (-.0990, .238))], row3[b][0] - .0360, row3[b][2] + .0360, 'xz', .002) for b in both_b], sbox((XC, .2100, .7330), (.060, .230, .009), .003), k=.006)
low = join(low, [scyl(ip(bank_of(n), y, -.010), ip(bank_of(n), y, .0120), .0135, .0120) for n, y in CYL_Y.items()], [srod((x, y, .7255), (x - np.sign(x - XC) * .029, y, .7120), .0062, .0075) for x, y in lugs_i],
           [srod((x, y, .7400), (x - np.sign(x - XC) * .044, y, .7330), .0060) for x, y in posts_i], scyl((XC - .002, .0980, .7400), (XC - .002, .0700, .7400), .0085), k=.004)
low = thin(cast(join(low, splate(flange_pts, .7500, .7600, 'xy', .001, -.0010), k=.005), .0028, .0004), 2800)
low += ext(flange6, .7505, .7615, 'xy')
mouth = lambda n, z0, z1: [cyl((XC + bank_of(n) * .006 + e, PTY[n], z0), (XC + bank_of(n) * .006 + e, PTY[n], z1), .0146, n=14) for e in (-.007, .007)]          # oval port under the plenum
exit_ = lambda n, t0, t1, r=.0163: [cyl(bk(bank_of(n), .264, t0, CYL_Y[n] + e), bk(bank_of(n), .264, t1, CYL_Y[n] + e), r, n=14) for e in (-.0125, .0125)]      # oval port at the head
low = (low ^ box((XC, .2, .6615), (.4, .8, .2))) + U([cyl((x, y, .7200), (x, y, .7325), .0100, n=12) for x, y in lugs_i], [cyl((x, y, .7300), (x, y, .7515), .0085, .0078, 10) for x, y in posts_i])
low -= U([M.batch_hull(q) for n in PTY for q in (mouth(n, .7440, .78), exit_(n, -.1000, -.08), mouth(n, .7440, .7450) + exit_(n, -.1000, -.0990, .0145))])
low -= U([bext(b, [(-.0892, .150), (-.0892, .2914), (-.0720, .3004), (-.0777, .3200), (-.0777, .36), (0, .36), (0, .150)], -.1, .5) for b in both_b], [cyl(ip(bank_of(n), y, .0030), ip(bank_of(n), y, .02), .0082, n=14) for n, y in CYL_Y.items()], [cyl(ip(bank_of(n), y, -.018), ip(bank_of(n), y, .01), .0050, n=8) for n, y in CYL_Y.items()],
         [cyl((x, y, .70), (x, y, .74), .0036, n=8) for x, y in lugs_i], [cyl((x, y, .7400), (x, y, .76), .0032, n=8) for x, y in posts_i], [cyl((*p, .74), (*p, .77), .0040, n=8) for p in PLB])
E('intake_lower', 'Lower intake manifold', [(low, 'alu_rough'), (U(cyl((XC - .002, .0740, .7400), (XC - .002, .0500, .7400), .0045, n=12), cyl((XC - .002, .0550, .7400), (XC - .002, .0515, .7400), .0055, n=12)), 'steel')], (0, 0, .56), fn='Feeds air from the plenum to all six intake ports.',
  note='Oval ports in one row, injector bosses and bolt lugs follow Toyota’s drawing (RM915E) by eye; sizes are fitted to the heads here.', seats={0: [(x, y, .7325) for x, y in lugs_i]})

# injectors: nozzle in the port, body, moulded upper part with the plug beside it, a seal at each end
parts_j = {t: [] for t in ('steel', 'rubber', 'blue', 'brass')}
plug_j = []
for n, y in CYL_Y.items():
    b = bank_of(n)
    p, d = ip(b, y), IU(b)
    parts_j['brass'].append(turn([(0, -.0120), (.0028, -.0120), (.0036, -.0100), (.0036, .0040), (0, .0040)], p, d, 8))
    parts_j['steel'].append(turn([(0, .0035), (.0062, .0035), (.0062, .0130), (.0072, .0145), (.0072, .0215), (0, .0215)], p, d, 10))
    parts_j['rubber'] += [turn([(.0045, a), (r, a), (r, c), (.0045, c)], p, d, 10) for a, c, r in ((.0050, .0085, .0079), (.0120, .0150, .0105))] + [turn([(.0040, .0455), (.0063, .0455), (.0063, .0485), (.0040, .0485)], p, d, 10)]
    parts_j['blue'].append(U(turn([(0, .0210), (.0078, .0210), (.0078, .0360), (.0052, .0400), (.0052, .0520), (0, .0520)], p, d, 10), box((p + d * .0260 - [0, .0085, 0]), (.0095, .0140, .0085)), box((XC + b * .0715, y - .0150, .7485), (.0110, .0120, .0110))))
    plug_j += socket((XC + b * .0715, y - .0150, .7510), (0, 0, 1), (0, 1, 0), .0110, .0095, .0125, 2)
E('injectors', 'Fuel injectors', [(U(v), t) for t, v in parts_j.items()] + [(U([m for m, q in plug_j if q == t]), t) for t in ('plastic', 'loom')], (0, 0, .70), system='Fuel & exhaust', fn='Six electric valves that spray a timed dose of fuel into each port.',
  seats={0: [(XC + bank_of(n) * .0715, y - .0150, .7635) for n, y in CYL_Y.items()]})

# fuel rails: a tube over each row of injectors with a cup on every one, joined by a pipe at the transmission end (RM915E 11-57)
rl = {b: ip(b, 0, .0588) for b in both_b}
rail_e = {1: (.1130, .3570), -1: (.0650, .3190)}
fr = [cyl(rl[b] + V(0, rail_e[b][0], 0), rl[b] + V(0, rail_e[b][1], 0), .0085, n=20) for b in both_b]
fr += [turn([(.0066, .0415), (.0090, .0415), (.0090, .0432), (.0078, .0440), (.0078, .0540), (0, .0540), (0, .0525), (.0066, .0525)], ip(bank_of(n), y), IU(bank_of(n)), 12) for n, y in CYL_Y.items()]
for (x, y), b in zip(posts_i, (1, 1, -1, -1) if posts_i[0][0] > XC else (-1, -1, 1, 1)):
    fr.append(cyl((x, y, .7515), (x, y, .7553), .0088, n=16) - cyl((x, y, .74), (x, y, .76), .0032, n=8) + M.batch_hull([box((x + b * .0087, y, .7534), (.0016, .0130, .0038)), box((x + b * .0135, y, .7700), (.0060, .0110, .0030))]))
fp_eye = {b: rl[b] + V(0, rail_e[b][0] - .0072, 0) for b in both_b}
fp_over = [fp_eye[1] + V(-.002, 0, .010), fp_eye[1] + V(-.006, -.001, .0165), (XC + .068, .0850, .7960), (XC + .050, .0690, .7980), (XC, .0610, .7980), (XC - .055, .0570, .7970), fp_eye[-1] + V(.006, 0, .0165), fp_eye[-1] + V(.002, 0, .010)]
FEED = [fp_eye[1] + V(-.009, 0, -.004), fp_eye[1] + V(-.020, -.0015, -.012), V(XC + .055, .0830, .7580), V(XC + .036, .0690, .7510), V(XC + .004, .0625, .7492), V(XC - .020, .0550, .7490), V(XC - .030, .0370, .7490), V(XC - .030, .0050, .7510)]
fpipe = pipe(fp_over, .0040, 8, 5) + pipe(FEED, .0040, 8, 5)
to_trans = V(0, -1, 0)
fp_eyes = [turn([(0, -.0060), (.0114, -.0060), (.0114, .0060), (0, .0060)], fp_eye[b], to_trans, 20) for b in both_b]
fp_bolt = turn([(0, .0060), (.0095, .0060), (.0095, .0075), (0, .0075)], fp_eye[-1], to_trans, 16) + cyl(fp_eye[-1] + to_trans * .0070, fp_eye[-1] + to_trans * .0160, .0098, n=6)
damper = turn([(0, .0060), (.0095, .0060), (.0095, .0090), (.0110, .0095), (.0110, .0130), (.0095, .0135), (.0124, .0145), (.0124, .0165), (.0112, .0172), (.0104, .0212), (.0090, .0222), (0, .0226)], fp_eye[1], to_trans, 20)
E('fuel_rail', 'Fuel rails', [(U(fr), 'alu'), (U(fpipe, fp_eyes, fp_bolt, damper), 'steel')], (0, 0, .82), system='Fuel & exhaust', fn='Hold pressurised fuel ready for the injectors.', note='Two tubes, joined at the transmission end by a pipe. The pulsation damper screws into the end of the rear rail. Follows Toyota’s drawings (RM915E 11-57) by eye.',
  seats={0: [(x, y, .7553) for x, y in posts_i]})
# ---- transaxle --------------------------------------------------------------------------------------------------
DX, DZ = 0.0 - SHIFT[0], .334 - SHIFT[2]              # differential, on the front axle line once the engine is placed
KX, KZ = XC + .12, ZC - .035                          # counter shaft
T = lambda pid, name, geo, en, **k: P(pid, name, 'Transmission', geo, en=en, ex=V(-.10, -.18, .45) + .55 * np.array(en, float), **k)
cr = lambda a, r, y, c=(XC, ZC): V(c[0] + r * math.cos(math.radians(a)), y, c[1] + r * math.sin(math.radians(a)))      # point around a shaft: 0 rearward, 90 up
CK, DF, KS = (XC, ZC), (DX, DZ), (KX, KZ)
ys_ = lambda c, y0, y1, r, r1=None, e=.0015: scyl((c[0], y0, c[1]), (c[0], y1, c[1]), r, r1, e)       # the same round bar along a shaft, for casting ...
yc = lambda c, y0, y1, r, r1=None, n=32: cyl((c[0], y0, c[1]), (c[0], y1, c[1]), r, r1, n)            # ... and for machining

# case: bellhousing, gear case and differential bulge in one casting, open below where the pan bolts on
bang, pad = (20, 50, 80, 108, 138, 232, 252, 275), [(SA[0] + x, SA[1] + z) for x, z in foot]
rail = [(XC - .1235, -.386), (XC + .0635, -.386), (XC + .0635, -.232), (XC + .0220, -.165), (XC + .0220, -.134), (XC - .1235, -.134)]
tcs = join(ys_(CK, .010, -.036, .1645), ys_(CK, -.034, -.126, .1640, .1330), ys_(CK, -.110, -.394, .1130, .1105, .003), ys_(DF, -.004, -.050, .040), ys_(DF, -.040, -.162, .0885, .0885, .006), ys_(DF, -.155, -.232, .0760, .0510), ys_(DF, -.210, -.280, .0385, .0350), ys_(KS, -.100, -.364, .0665, .0645, .004), k=.014)
tcs = join(tcs, ys_(SA, .010, -.0495, .0320), splate(pad, -.034, -.0500, 'xz', .002, .0110), splate(rail, .2840, .340, 'xy', .003, -.0070), k=.012)
tcs = join(tcs, splate(rail, .2840, .2930, 'xy', .002), k=.004)
tcs = join(tcs, ys_(CK, .010, -.004, .1690), [srod(cr(a, .1745, .006), cr(a, .1560, .004), .0105) for a in bang], [ys_(cr(a, .1745, 0)[[0, 2]], .010, -.015, .0122) for a in bang], k=.008)
tcs = join(tcs, [ys_(CK, y - .003, y + .003, .1190) for y in (-.165, -.225, -.285, -.345)], [srod(cr(a, .1140, -.125), cr(a, .1120, -.392), .0044) for a in range(48, 230, 26)], [srod(cr(a, .1610, -.026), cr(a, .1160, -.150), .0052) for a in (35, 65, 94, 123, 152, 205, 240)],
           [srod(cr(a, .0880, -.050, DF), cr(a, .0700, -.185, DF), .0045) for a in (-20, -55, -90)], [srod(cr(a, .0650, -.110, KS), cr(a, .0640, -.360, KS), .0042) for a in (-25, 15)], [ys_(KS, y - .003, y + .003, .0700) for y in (-.225, -.285)], k=.006)
tcs = join(tcs, scyl((XC - .062, -.255, ZC + .075), (XC - .079, -.255, ZC + .103), .0170), scyl((XC - .095, -.195, ZC - .020), (XC - .127, -.195, ZC - .024), .0270, .0250), [scyl((XC - .095, y, ZC + .020), (XC - .124, y, ZC + .022), .0110) for y in (-.315, -.350)],
           scyl((XC + .042, -.315, ZC + .085), (XC + .052, -.315, ZC + .122), .0150), scyl((KX + .012, -.342, KZ + .045), (KX + .018, -.342, KZ + .078), .0120), [scyl((XC + x, y, ZC + .085), (XC + x, y, ZC + .122), .0120) for x, y in ((-.045, -.372), (.012, -.372), (-.016, -.330))], scyl((DX, -.135, DZ - .070), (DX, -.135, DZ - .0905), .0130), k=.006)
tcs = thin(cast(tcs, .0034, .0005), 3300) ^ box((XC, -.196, .40), (.6, .408, .8))
tcs += U([yc(q[[0, 2]], .0080, -.0150, .0118, n=12) for q in (cr(a, .1745, 0) for a in bang)])
tcs -= U(rev([(0, -.02), (.1605, -.02), (.1605, .033), (.1325, .056), (.1310, .102), (.1180, .120), (.1080, .128), (.0420, .130), (.032, .145), (0, .145)], (XC, 0, ZC), (0, -1, 0), 64), yc(SA, -.0500, -.2, .0355, n=40), yc(CK, -.142, -.390, .1045, n=48), yc(KS, -.121, -.359, .0600), yc(DF, -.100, -.120, .0370), yc(DF, -.116, -.159, .0843, n=40), yc(DF, -.150, -.215, .0580, .0520), yc(DF, -.210, -.230, .0370), yc(DF, .02, -.300, .0215, n=24), yc(DF, -.2730, -.30, .0290), yc(SA, .02, -.0440, .0240), yc(SA, 0, -.1, .0205),
         rbox((XC - .030, -.260, .2801), (.165, .234, .0862), .010, 8), box((XC - .030, -.260, .2745), (.20, .262, .0200)), [cyl(cr(a, .1745, .01), cr(a, .1745, -.0145), .0040, n=10) for a in bang], [cyl((SA[0] + x, -.03, SA[1] + z), (SA[0] + x, -.06, SA[1] + z), .0038, n=10) for x, z in eyes], [cyl(q, q - [0, 0, .02], .0030, n=8) for q in [V(XC + x, y, ZC + .1225) for x, y in ((-.045, -.372), (.012, -.372), (-.016, -.330))]])
tcs -= U(ext(off(outline(pad), .0118), -.1300, -.0499, 'xz'), yc((SA[0] + tie[0][0], SA[1] + tie[0][1]), -.0700, -.2000, .0065, n=12))      # way in for the starter's flange and through bolt
endc = turn([(0, .392), (.1105, .392), (.1105, .3970), (.0960, .3990), (.0920, .4025), (.0300, .4025), (.0270, .4045), (0, .4045)], (XC, 0, ZC), (0, -1, 0), 40) + U([box(cr(a, .0600, -.4030), (.0600, .0030, .0036), rot('y', -a)) for a in range(0, 360, 45)])
lever = V(XC - .079, -.255, ZC + .103)
ld = V(-.52, 0, .854)
bits = [(endc, 'alu_rough'), (U([hexhead(cr(a, .1035, -.3978), (0, -1, 0), .009) for a in range(15, 375, 60)]), 'steel'), (U(cyl(lever - ld * .004, lever + ld * .009, .0230, n=20), M.batch_hull([cyl(lever + ld * .001 + V(0, y, 0), lever + ld * .008 + V(0, y, 0), .0080, n=12) for y in (-.034, 0)])), 'black'),
        (U(cyl(lever, lever + ld * .026, .0060, n=12), hexhead(lever + ld * .0200, ld, .013), M.batch_hull([cyl(lever + ld * .0165 + V(.854, 0, .52) * t, lever + ld * .0200 + V(.854, 0, .52) * t, r, n=12) for t, r in ((0, .0110), (-.046, .0080))]), cyl(lever + ld * .0165 - V(.854, 0, .52) * .046, lever + ld * .0290 - V(.854, 0, .52) * .046, .0040, n=10)), 'steel'),
        (U([U(cyl((XC - .122, y, ZC + .0219), (XC - .133, y, ZC + .0226), .0105, n=6), cyl((XC - .130, y, ZC + .0224), (XC - .152, y, ZC + .0238), .0058, n=12), cyl((XC - .144, y, ZC + .0233), (XC - .147, y, ZC + .0235), .0070, n=12)) for y in (-.315, -.350)]), 'steel'),
        (rev([(.0216, 0), (.0290, 0), (.0290, .0065), (.0250, .0075), (.0216, .0050)], (DX, -.2735, DZ), (0, -1, 0), 28), 'rubber'), (U(rev([(0, 0), (.0235, 0), (.0235, .0020), (.0205, .0020), (.0195, .0012), (0, .0012)], (XC - .1265, -.195, ZC - .024), (-1, 0, -.12), 24), cyl((DX, -.158, DZ - .073), (DX + .001, -.158, DZ - .0905), .0095, n=6)), 'dark_steel')]
bits += socket((XC + .0515, -.315, ZC + .1200), (.26, 0, .966), (0, 1, 0), .024, .018, .020, 5) + socket((KX + .0178, -.342, KZ + .0765), (.18, 0, .98), (0, 1, 0), .014, .011, .017, 2)
T('trans_case', 'Transaxle case', [(tcs, 'alu_rough')] + bits, (0, -.34, 0), fn='Houses the four-speed automatic and the differential in one aluminum case.', note='A Toyota bulletin for 2003 covers the A541E; other listings say A540E. Check the code on a real van. The casting is drawn after Toyota gearboxes of this type, not traced from this one.', seats={0: [tuple(cr(a, .1745, -.015)) for a in bang], 1: [(DX, -.135, DZ - .0905)]})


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


# torque converter: two pressed shells welded at the rim, six drive lugs in front, pump drive hub behind
tcv = rev([(0, .002), (.0160, .002), (.0170, .009), (.0550, .011), (.0600, .014), (.1120, .014), (.1225, .017), (.1276, .025), (.1284, .036), (.1284, .0465), (.1300, .0480), (.1300, .0505), (.1268, .0520), (.1262, .0600), (.1200, .0760), (.1060, .0890), (.0850, .0955), (.0830, .0945), (.0630, .0965), (.0460, .0945), (.0340, .0990), (0, .0990)], (XC, -.026, ZC), (0, -1, 0), 40)
lugs = [cr(a, .1150, -.0220) for a in range(0, 360, 60)]
tcv += U([M.batch_hull([cyl(p, p - [0, .0060, 0], .0105, n=16), box(cr(a, .1090, -.0400), (.0100, .0060, .0300), rot('y', -a))]) for p, a in zip(lugs, range(0, 360, 60))]) - U([yc(q[[0, 2]], -.02, -.0330, .0038, n=10) for q in lugs])
tcv += box(cr(75, .1290, -.0565), (.0030, .0140, .0260), rot('y', -75))
tcv -= yc(CK, -.060, -.2, .0190, n=24)
sleeve = rev([(.0205, .0900), (.0265, .0900), (.0265, .1190), (.0205, .1190)], (XC, -.026, ZC), (0, -1, 0), 32) - box((XC, -.1420, ZC), (.0600, .0120, .0100))
T('torque_converter', 'Torque converter', [(tcv, 'steel'), (sleeve, 'machined')], (0, -.16, 0), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='A fluid coupling. It lets the engine idle while the van stands still and multiplies torque from rest.', seats={0: [tuple(q) for q in lugs]})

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
kf = math.atan2(DZ - KZ, DX - KX)
driven = cog(KS, -.352, -.332, RV, NV, .013, -8 * ND / NV, mate(0, RD, ND, kd, RV)) - U([rev([(.022, 0), (.045, 0), (.043, .006), (.024, .006)], (KX, y, KZ), (0, d, 0), 20) for y, d in ((-.3521, 1), (-.3319, -1))]) - U([yc(cr(a, .0335, 0, KS)[[0, 2]], -.36, -.32, .0060, n=12) for a in range(0, 360, 60)])
park = ext(CS([[(KX + r * math.cos(a), KZ + r * math.sin(a)) for i in range(16) for r, q in ((.0360, .04), (.0450, .14), (.0450, .56), (.0360, .66)) for a in (2 * math.pi * (i + q) / 16,)]]) - disc(.013, KS), -.3310, -.3210, 'xz')
shaft = U(yc(KS, -.3535, -.1230, .0130, n=20), yc(KS, -.3325, -.2850, .0160, n=20), yc(KS, -.2905, -.1590, .0190, n=24), cog(KS, -.2900, -.2300, .0200, 18, 0), yc(KS, -.3545, -.3500, .0200, n=24), yc(KS, -.3330, -.3240, .0180, n=24))
T('countershaft', 'Counter shaft', [(U(shaft, park), 'machined'), (U(driven, cog(KS, -.1580, -.1345, MF * 9, 18, 0, 14, 0)), 'machined'), (U(rollers(KS, -.1335, -.1225, .0125, .0260), rollers(KS, -.3060, -.2930, .0155, .0275)), 'steel')], (.24, -.62, -.05), fn='Carries drive from the gear sets back to the differential.', seats={0: [(KX, -.3545, KZ)]})

# differential: ring gear bolted to a windowed case with the spider gears inside
bev = lambda p, d, r, n, h: place(CS([[(q * math.cos(2 * math.pi * (i + f) / n), q * math.sin(2 * math.pi * (i + f) / n)) for i in range(n) for q, f in ((r * .84, -.36), (r, -.14), (r, .14), (r * .84, .36))]]).extrude(h, 0, 0, (.62, .62)), p, frame(d))
dcs = rev([(0, .1125), (.0220, .1125), (.0220, .1200), (.0400, .1245), (.0680, .1245), (.0680, .1310), (.0540, .1310), (.0540, .1560), (.0500, .1800), (.0360, .2000), (.0280, .2130), (.0220, .2130), (.0220, .2270), (0, .2270)], (DX, 0, DZ), (0, -1, 0), 40)
dcs -= U(rev([(0, .1320), (.0360, .1320), (.0440, .1450), (.0440, .1750), (.0330, .1920), (0, .1920)], (DX, 0, DZ), (0, -1, 0), 32), yc(DF, 0, -.3, .0165, n=20), rbox((DX, -.1700, DZ), (.0480, .0360, .1400), .012, 8))
ring = cog(DF, -.1520, -.1310, MF * 30, 60, .0540, -14 * 18 / 60, mate(0, MF * 9, 18, kf, MF * 30))
spid = [bev((DX, y, DZ), (0, d, 0), .0330, 16, .0130) for y, d in ((-.1390, -1), (-.1850, 1))] + [bev((DX + s * .0380, -.1620, DZ), (-s, 0, 0), .0225, 10, .0140) for s in (1, -1)]
T('differential', 'Differential', [(U(ring), 'machined'), (dcs, 'iron'), (U(U(spid) - yc(DF, 0, -.3, .0155, n=16), cyl((DX - .0480, -.1620, DZ), (DX + .0480, -.1620, DZ), .0085, n=14)), 'machined'), (U(rollers(DF, -.1130, -.1010, .0215, .0365), rollers(DF, -.2280, -.2150, .0215, .0365)), 'steel')], (.42, -.16, -.12), fn='Splits torque between the front wheels and lets them turn at different speeds in a corner.', seats={0: [tuple(cr(a, .0600, -.1245, DF)) for a in (45, 135, 225, 315)]})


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

# ---- place in van ------------------------------------------------------------------------------------------------
# Everything above was drawn around its own crankshaft. The reference photo, checked against the radiator and battery sizes,
# puts the exhaust ports and filler neck here, so the finished group moves as one. Below this line all numbers are van coordinates.
for p_ in [p for p in PARTS.values() if p['mod'] == __name__]:
    p_['geo'] = [(m.translate([float(c) for c in SHIFT]), t) for m, t in p_['geo']]
    p_['seats'] = {k: [tuple(np.array(q) + SHIFT) for q in v] for k, v in p_['seats'].items()}
    if isinstance(p_['tag'], dict) and 'c' in p_['tag']:
        p_['tag']['c'] = [float(a + b) for a, b in zip(p_['tag']['c'], SHIFT)]
XC, ZC, DX, DZ = XC + SHIFT[0], ZC + SHIFT[2], 0.0, .334
CYL_Y = {n: y + SHIFT[1] for n, y in CYL_Y.items()}
EY = lambda b: (.040 + SHIFT[1], .382 + SHIFT[1]) if b > 0 else (.010 + SHIFT[1], .350 + SHIFT[1])
ALT, AC_, PS = [(a[0] + SHIFT[0], a[1] + SHIFT[2]) for a in (ALT, AC_, PS)]
PHO = 'Traced from the engine bay photo.'

# ---- upper intake -----------------------------------------------------------------------------------------------
# plenum: a rounded chamber at the back, three wide runner pairs over the valley, one flange down on the lower manifold
PF, PLZ = flange6.translate((float(SHIFT[0]), float(SHIFT[1]))), .8195
pl = join(sbox((.088, .130, .8680), (.125, .310, .054), .022), [stube([(.060, y + s * .0115, .868), (.0, y + s * .0115, .880), (-.055, y + s * .0115, .874), (-.095, y + s * .0130, .848), (XC + s * .004, PTY[n] + SHIFT[1], .812)], [.0240, .0225, .0220, .0212, .0205], 5) for n, y, s in ((1, .222, 1), (2, .222, -1), (3, .152, 1), (4, .152, -1), (5, .082, 1), (6, .082, -1))], k=.005)
pl = join(pl, scyl((.062, .000, .868), (.062, -.036, .868), .0400, .0370), splate([(.062 + a * .0425, .868 + c * .0425) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], -.0405, -.0310, 'xz', .003), k=.008)
pl = join(pl, [scyl((XC + bank_of(n) * .006 + e, PTY[n] + SHIFT[1], .8080), (XC + bank_of(n) * .006 + e, PTY[n] + SHIFT[1], .8270), .0184) for n in PTY for e in (-.007, .007)], k=.004)
pl = join(pl, [srod((x, -.012, .8945), (x, .272, .8945), .0032) for x in (.056, .078, .100, .122)], [srod((.046, y, .8940), (.132, y, .8940), .0030) for y in (.047, .117, .187, .2520)], scyl((.146, .215, .868), (.158, .215, .868), .0110), scyl((.110, .280, .868), (.110, .292, .868), .0120), [scyl((.138, y, .846), (.153, y, .846), .0095) for y in (.030, .165)], k=.003)
pl = thin(cast(pl, .0030, .0004), 2850) - box((XC, .1, .8000), (.2, .5, .026)) + ext(PF, .8070, PLZ, 'xy')
port6 = lambda n, z0, z1, r: M.batch_hull([cyl((XC + bank_of(n) * .006 + e, PTY[n] + SHIFT[1], z0), (XC + bank_of(n) * .006 + e, PTY[n] + SHIFT[1], z1), r, n=14) for e in (-.007, .007)])
pl -= U([port6(n, .80, .8222, .0146) for n in PTY], [cyl((*(np.array(p) + SHIFT[:2]), .80), (*(np.array(p) + SHIFT[:2]), .83), .0038, n=10) for p in PLB], cyl((.062, -.05, .868), (.062, -.018, .868), .0300, n=32), [cyl((.062 + a * .0335, -.05, .868 + c * .0335), (.062 + a * .0335, -.034, .868 + c * .0335), .0032, n=8) for a in (-1, 1) for c in (-1, 1)])
nip = lambda p, d, r, L: U(cyl(p, V(*p) + V(*d) * L, r, n=12), cyl(V(*p) + V(*d) * (L - .006), V(*p) + V(*d) * (L - .002), r * 1.2, n=12))
vac = U(nip((.155, .215, .868), (1, 0, 0), .0060, .022), nip((.110, .289, .868), (0, 1, 0), .0075, .024), nip((.130, .060, .892), (0, 0, 1), .0030, .016), nip((.130, .072, .892), (0, 0, 1), .0030, .016))
vsv = (.112, .2330, .8950)                       # vacuum switching valve on the chamber's roof
E('plenum', 'Upper intake plenum', [(pl, 'plenum'), (U(vac, [hexhead((.1525, y, .846), (1, 0, 0), .012) for y in (.030, .165)], [M.batch_hull([box((.1515, y, .846), (.0025, .020, .020)), box((.1515, y, .818), (.0025, .016, .012))]) for y in (.030, .165)]), 'steel'),
  (U(rbox((vsv[0], vsv[1], .9010), (.020, .032, .013), .002, 4), nip((vsv[0] - .009, vsv[1] + .006, .9010), (-1, 0, 0), .0028, .013), nip((vsv[0] - .009, vsv[1] - .006, .9010), (-1, 0, 0), .0028, .013)), 'black'), *socket((vsv[0], vsv[1], .9060), (0, 0, 1), (0, 1, 0), .013, .010, .013, 2)], (0, 0, 1.16), src='pho', fn='Shared air chamber. On many of these jobs it comes off first, to reach the rear spark plugs.',
  note='The photo shows its three wide aluminum runners behind the engine cover. The chamber itself is hidden, so its shape is estimated; the lower flange follows Toyota’s drawing (RM915E) by eye.', seats={0: [(p[0] + SHIFT[0], p[1] + SHIFT[1], PLZ) for p in PLB], 1: [(vsv[0], vsv[1], .9190)]})

# throttle body: bore, tilted plate on its shaft, cable cam on the driver's left as you face it, position sensor opposite, idle valve on top
TBC = (.062, .868)
corner = [(TBC[0] + a * .0335, TBC[1] + c * .0335) for a in (-1, 1) for c in (-1, 1)]
tb = join(scyl((TBC[0], -.0440, TBC[1]), (TBC[0], -.0900, TBC[1]), .0350, .0340), splate([(TBC[0] - .036, .832), (TBC[0] + .036, .832), (TBC[0] + .036, .904), (TBC[0] - .036, .904)], -.0510, -.0412, 'xz', .0015, .0070), scyl((.0140, -.072, TBC[1]), (.1060, -.072, TBC[1]), .0125), sbox((TBC[0] + .040, -.072, TBC[1]), (.010, .032, .036), .003), k=.006)
tb = join(tb, scyl((TBC[0], -.072, .890), (TBC[0], -.072, .9090), .0215, .0262), sbox((TBC[0], -.0560, .8960), (.022, .024, .018), .004), scyl((.046, -.066, .845), (.046, -.066, .8300), .0070), scyl((.078, -.066, .845), (.078, -.066, .8300), .0070), srod((.030, -.0860, .8560), (.016, -.0980, .8640), .0050), k=.004)
tb = thin(cast(tb, .0018, .0003), 1400) + turn([(.0290, 0), (.0342, 0), (.0342, .012), (.0350, .013), (.0350, .0155), (.0290, .0155)], (TBC[0], -.0895, TBC[1]), (0, -1, 0), 32)
tb -= U(cyl((TBC[0], .0, TBC[1]), (TBC[0], -.2, TBC[1]), .0295, n=32), [cyl((x, 0, z), (x, -.0515, z), .0038, n=10) for x, z in corner], cyl((0, -.072, TBC[1]), (.2, -.072, TBC[1]), .0046, n=10))
dir_ = V(0, -math.cos(math.radians(9)), math.sin(math.radians(9)))
valve = cyl(V(TBC[0], -.072, TBC[1]) - dir_ * .0008, V(TBC[0], -.072, TBC[1]) + dir_ * .0008, .0296, n=32)
cam = ext(CS([pol(20, .0170)]) + sector(0, .0215, .3, 3.6, 12), -.0050, .0010, 'xy') - turn([(.0195, -.0035), (.0230, -.0035), (.0230, -.0005), (.0195, -.0005)], n=24)
spring_ = pipe([(.0130 * math.cos(t), .0130 * math.sin(t), .0030 + .0110 * t / 18.8) for t in np.linspace(0, 18.8, 28)], .0012, 5, 1)
side = np.column_stack([[0, -1, 0], [0, 0, 1], [1, 0, 0]])     # drawn with the shaft upright, laid along x here
lay = lambda m: place(m, (0, -.072, TBC[1]), side)
metal = U(cyl((-.0090, -.072, TBC[1]), (.1090, -.072, TBC[1]), .0045, n=12), hexhead((-.0055, -.072, TBC[1]), (-1, 0, 0), .010), lay(cam), lay(spring_), [cyl((x, -.0725, TBC[1]) + dir_ * .0040, (x, -.0715, TBC[1]) - dir_ * .0040, .0022, n=8) for x in (TBC[0] - .012, TBC[0] + .012)],
          M.batch_hull([box((.0180, -.0990, .8640), (.0030, .0100, .0140)), box((.0060, -.1000, .8840), (.0240, .0030, .0170))]), [cyl((x, -.1080, z), (x, -.0940, z), .0034, n=10) for x, z in ((.0100, .888), (.0130, .880))], [pipe([(x, -.106, z), (x * .5, -.090, z + .0005), (-.0020, -.0740, .8878 + e)], .0009, 5, 2) for x, z, e in ((.0100, .888, .0002), (.0130, .880, -.0010))],
          [nip((x, -.066, .8330), (0, 0, -1), .0042, .018) for x in (.046, .078)])
lid9 = turn([(0, 0), (.0260, 0), (.0260, .0040), (.0100, .0050), (.0100, .0120), (0, .0120)], (TBC[0], -.072, .9088), (0, 0, 1), 28) + U([cyl((TBC[0] + .0205 * math.cos(a), -.072 + .0205 * math.sin(a), .9120), (TBC[0] + .0205 * math.cos(a), -.072 + .0205 * math.sin(a), .9152), .0030, n=8) for a in (1.6, 3.1, 4.7)])
tps = U(rbox((.1125, -.072, TBC[1]), (.0140, .0300, .0340), .003, 5), rbox((.1125, -.0800, .8490), (.0110, .0150, .0100), .0015, 4), box((TBC[0] + .0180, -.0650, .9130), (.0110, .0130, .0050)))
E('throttle_body', 'Throttle body', [(tb, 'alu'), (valve, 'brass'), (metal, 'steel'), (lid9, 'alu'), (tps, 'black'), *socket((TBC[0] + .0180, -.0650, .9140), (0, 0, 1), (0, 1, 0), .0120, .0095, .0125, 3), *socket((.1125, -.0800, .8460), (0, 0, -1), (0, 1, 0), .0130, .0095, .0120, 4)], (0, -.30, 1.12), src='pho', fn='The butterfly valve your right foot controls.',
  note='Position from the photo. Plate, cable cam, throttle position sensor and idle valve follow Toyota’s drawing (RM915E) by eye.', seats={0: [(x, -.0510, z) for x, z in corner], 1: [(TBC[0] + .0180, -.0650, .9265)]})

# ---- exhaust manifolds ------------------------------------------------------------------------------------------
COLL = {1: V(.150, .098, .500), -1: V(-.425, .005, .470)}
STUD = {b: [(CYL_Y[n] - s * .026, .252 + s * .026) for n in ((1, 3, 5) if b > 0 else (2, 4, 6)) for s in (1, -1)] for b in both_b}      # exhaust studs of each head as (y, distance along the bore)
nut_seat = lambda b: [tuple(bk(b, s, .0950, y) + V(b * .0125, 0, 0)) for y, s in STUD[b]]
stud_holes = lambda b: U([cyl(bk(b, s, .0800, y), bk(b, s, .1000, y), .0037, n=8) for y, s in STUD[b]], [cyl(V(*q) - [b * .0060, 0, 0], q, .0037, n=8) for q in nut_seat(b)], [cyl(q, V(*q) + [b * .022, 0, 0], .0090, n=12) for q in nut_seat(b)])      # and room for the socket
face_ = lambda b, m: place(m, bk(b, 0, 0, 0), np.column_stack([[0, b, 0], A(b), O(b)]))      # flange outline drawn as (b * y, along the bore), standing on the head's exhaust side


def port_flange(b):
    """Scalloped flange over three ports, two stud lugs each, with a flat for every nut."""
    yp = [CYL_Y[n] for n in ((1, 3, 5) if b > 0 else (2, 4, 6))]
    lugs = [ear((b * y, s), (b * (y + (.012 if s > .252 else -.012)), .252 + (s - .252) * .5), .0112, .0170, 12) for y, s in STUD[b]]
    cs = fillet(merge(CS(), [disc(.0285, (b * y, .252), 28) for y in yp] + lugs + [CS.square((yp[0] - yp[2], .0240), True).translate((b * (yp[0] + yp[2]) / 2, .252))]), .010, 10)
    m = face_(b, ext(cs, .0905, .0985, 'xy'))
    pad = U([cyl(bk(b, s, .0950, y), q, .0098, n=14) for (y, s), q in zip(STUD[b], nut_seat(b))])
    return m + pad


def pipe_flange(c, z0, z1, r, n=20):
    """Two-bolt flange toward the front pipe."""
    return ext(fillet(merge(disc(r + .008, c), [ear((c[0] + s * .0370, c[1]), c, .0095, .0160, 12) for s in (-1, 1)]), .010, 10), z0, z1, 'xy') - U([cyl((c[0] + s * .0370, c[1], z0 - .01), (c[0] + s * .0370, c[1], z1 + .01), .0045, n=10) for s in (-1, 1)])


def square_off(b, m, z):
    """Saw the pipes flush with the head flange and with the lower flange at height z."""
    return m.trim_by_plane((O(b) * 1.).tolist(), float(O(b) @ bk(b, 0, .0905, 0))).trim_by_plane((0., 0., 1.), float(z))


def sheet(P, t):
    """Pressed sheet: a grid of points (rows, columns, xyz) given a thickness."""
    P = np.asarray(P, float)
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    Q = P + n / np.linalg.norm(n, axis=2)[..., None] * t
    k, m = P.shape[:2]
    g = lambda i, j, s: (i * m + j) + s * k * m
    f = [q for i in range(k - 1) for j in range(m - 1) for s in (0, 1) for q in (lambda a, b, c, d: ((a, b, c), (a, c, d)) if s else ((a, c, b), (a, d, c)))(g(i, j, s), g(i + 1, j, s), g(i + 1, j + 1, s), g(i, j + 1, s))]
    rim = [(i, 0) for i in range(k)] + [(k - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(k - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
    f += [q for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]) for q in ((g(a, b, 0), g(c, d, 0), g(c, d, 1)), (g(a, b, 0), g(c, d, 1), g(a, b, 1)))]
    v = np.vstack([P.reshape(-1, 3), Q.reshape(-1, 3)])
    s = solid(v, np.array(f))
    return s if s.volume() > 0 else solid(v, np.array(f)[:, ::-1])


hem = lambda P, r=.0016: U([pipe(q, r, 4, 1, smooth=False) for q in (P[:, 0], P[:, -1], P[0], P[-1])])      # rolled edge
bump = lambda x, c, w: np.exp(-((x - c) / w) ** 2)

# front manifold: three short runners into one log that falls away at the driver's end
ys = [CYL_Y[n] for n in (2, 4, 6)]
fx, fz = bk(-1, .252, .096, 0)[[0, 2]]
lx, lz = fx - .054, fz - .026                               # centre of the log at the timing end
g = [stube([(fx + .004, ys[0], fz + .001), (fx - .018, ys[0], fz - .001), (fx - .044, ys[0] - .008, fz - .018), (lx - .002, ys[0] - .040, lz - .002), (lx - .006, ys[1], lz - .008), (lx - .010, ys[2] + .055, lz - .015), (lx - .014, ys[2] + .015, lz - .032), (lx - .022, ys[2] - .008, lz - .075), COLL[-1] - [0, 0, .004]], [.0235, .0240, .0265, .0295, .0305, .0315, .0310, .0295, .0280], 5)]
g += [stube([(fx + .004, y, fz + .001), (fx - .018, y, fz - .001), (fx - .040, y - .003, fz - .012), (lx - .004, y - .010, lz - .012)], .0236, 4) for y in ys[1:]]
g = join(g, k=.012)
g = square_off(-1, thin(cast(g, .0030, .0004), 1500), COLL[-1][2] - .0155)
g += U(port_flange(-1), pipe_flange(COLL[-1][:2], COLL[-1][2] - .0155, COLL[-1][2] - .0045, .0280))
g -= U([cyl(bk(-1, .252, .08, y), bk(-1, .252, .1080, y), .0180, n=20) for y in ys], cyl(COLL[-1] - [0, 0, .02], COLL[-1] + [0, 0, .012], .0235, n=24), stud_holes(-1))
E('exhaust_manifold_f', 'Exhaust manifold, front bank', [(g, 'rust'), (U([hexhead(COLL[-1] + V(s * .0370, 0, -.0045), (0, 0, 1), .010) for s in (-1, 1)]), 'iron')], (-.42, 0, .02), system='Fuel & exhaust', src='pho', fn='Collects hot exhaust from the three front cylinders.', note='Traced from the photo: three short runners into a log that leaves at the driver end.', seats={0: nut_seat(-1)})

# shield under the front manifold: a trough with cross beads, held by two tabs that reach up between the runners
prof = np.array([(-.0230, -.0560), (-.0310, -.0625), (-.0400, -.0735), (-.0520, -.0795), (-.0680, -.0805), (-.0840, -.0760), (-.0955, -.0630), (-.1000, -.0480)])
yy = np.linspace(.070, .250, 21)
grid = np.array([[(fx + x + .0030 * (bump(y, .070, .008) + bump(y, .250, .008)) * (x < -.09), y, fz + z - .0022 * sum(bump(y, c, .0055) for c in (.100, .130, .160, .190, .220)) * (.02 < k / 7 < .98)) for y in yy] for k, (x, z) in enumerate(prof)])
tab_f = [(fx - .0155, .072 + .006, fz - .0545), (fx - .0155, (ys[0] + ys[1]) / 2, fz - .0545)]
tabs_f = U([M.batch_hull([cyl(V(*p) - [0, 0, .0016], p, .0092, n=16), box((fx - .0240, p[1], fz - .0555), (.0020, .0260, .0016))]) - cyl(V(*p) - [0, 0, .01], V(*p) + [0, 0, .01], .0034, n=10) for p in tab_f])
E('manifold_shield_f', 'Manifold lower heat shield, front', [(U(sheet(grid, .0012), hem(grid), tabs_f), 'shield')], (-.56, 0, -.16), system='Fuel & exhaust', src='pho', fn='Keeps radiant heat off the oil filter and block.', note='The photo shows its edge under the manifold. There is no shield in front of the manifold.', seats={0: tab_f})

# rear manifold: three runners drop into one collector behind the engine
ys = [CYL_Y[n] for n in (1, 3, 5)]
g = join([stube([bk(1, .252, .0880, y), bk(1, .252, .1120, y), COLL[1] + V(-.0150, (y - COLL[1][1]) * .62, .1010), COLL[1] + V(-.0040, (y - COLL[1][1]) * .20, .0500), COLL[1] + V(0, 0, .0100)], [.0215, .0210, .0215, .0230, .0250], 5) for y in ys], scyl(COLL[1] + [0, 0, .045], COLL[1] - [0, 0, .035], .0330, .0275), k=.012)
g = join(g, [srod(COLL[1] + V(-.0150, (y - COLL[1][1]) * .62, .1200), COLL[1] + V(.0100, (y - COLL[1][1]) * .20, .0560), .0045) for y in ys[::2]], k=.008)
g = square_off(1, thin(cast(g, .0030, .0004), 1500), COLL[1][2] - .0420)
g += U([cyl((.1550, y, .5700), (.1853, y, .5700), .0070, n=14) for y in (COLL[1][1], ys[1])])                       # stand-offs for the insulator
g += U(port_flange(1), pipe_flange(COLL[1][:2], COLL[1][2] - .0420, COLL[1][2] - .0320, .0280))
g -= U([cyl(bk(1, .252, .08, y), bk(1, .252, .1080, y), .0170, n=20) for y in ys], cyl(COLL[1] - [0, 0, .05], COLL[1] - [0, 0, .015], .0230, n=24), stud_holes(1))
E('exhaust_manifold_r', 'Exhaust manifold, rear bank', [(g, 'rust'), (U([hexhead(COLL[1] + V(s * .0370, 0, -.0320), (0, 0, 1), .010) for s in (-1, 1)]), 'iron')], (.42, 0, .02), system='Fuel & exhaust', fn='Collects hot exhaust from the three rear cylinders.', note='Hidden in the photo; shape is estimated. The flange and stud pattern follow Toyota’s drawing (RM915E) by eye.', seats={0: nut_seat(1)})

# rear insulator: a pressed hood over the runners, ends drawn in, with stiffening beads and three bolt cups
prof = np.array([(.1290, .6830), (.1420, .6760), (.1570, .6560), (.1720, .6300), (.1850, .6010), (.1905, .5740), (.1910, .5500), (.1880, .5330)])
yy = np.linspace(ys[2] - .025, ys[0] + .025, 24)
end = lambda y: bump(y, yy[0], .013) + bump(y, yy[-1], .013)
grid = np.array([[(x - .0200 * end(y) * min(1, k / 2) + .0022 * sum(bump(y, c, .0060) for c in (.085, .1100, .2100, .2350)) * (1 < k < 6), y, z - .0060 * end(y)) for y in yy] for k, (x, z) in enumerate(prof)])
cup_r = [(.1935, y, .5700) for y in (COLL[1][1], ys[1], .2600)]
cups = U([turn([(0, 0), (.0110, 0), (.0135, -.0080), (0, -.0080)], p, (1, 0, 0), 18) for p in cup_r])
hollow_r = U([turn([(0, -.0012), (.0100, -.0012), (.0126, -.0100), (0, -.0100)], p, (1, 0, 0), 18) for p in cup_r] + [cyl(V(*p) - [.02, 0, 0], V(*p) + [.01, 0, 0], .0034, n=10) for p in cup_r])
E('manifold_shield_r', 'Manifold heat shield, rear', [(U(sheet(grid, .0012), hem(grid), cups) - hollow_r, 'shield')], (.66, 0, .10), system='Fuel & exhaust', fn='Keeps radiant heat off hoses and wiring.', note='Hidden in the photo; shape is estimated from Toyota’s drawing (RM915E).', seats={0: cup_r})

# ---- mounts -----------------------------------------------------------------------------------------------------
# timing side: cast arm on the block, rubber block, silver damper on top, pressed bracket on the body
mx, my, ax = -.115, .478, XC + .015
seat_r = [(ax + s * .0430, .3995, z) for z in (.6300, .6620) for s in (-1, 1)]
arm_r = join(splate([(ax - .056, .6175), (ax + .056, .6175), (ax + .056, .6930), (ax - .056, .6930)], .3824, .3995, 'xz', .003, .0), splate([(ax - .0540, .3850), (ax + .0540, .3850), (ax + .0500, .4050), (mx + .0300, .4650), (mx - .0300, .4650), (ax - .0560, .4050)], .6800, .6980, 'xy', .003), scyl((mx, my, .6790), (mx, my, .7020), .0320), k=.006)
arm_r = join(arm_r, [splate([(.3900, .6200), (.3900, .6850), (.4560, .6850), (.4060, .6400)], x - .0030, x + .0030, 'yz', .001) for x in (ax - .0230, ax + .0230)], [srod((ax + s * .0480, .3960, .6990), (mx + s * .0230, .4560, .6990), .0040) for s in (-1, 1)], k=.005)
arm_r = thin(cast(arm_r, .0022, .0004), 1200) - U([cyl(V(*p) - [0, .03, 0], V(*p) + [0, .01, 0], .0038, n=10) for p in seat_r], cyl((mx, my, .66), (mx, my, .72), .0080, n=12))
strap_r = M.batch_hull([rbox((mx + .004, my - .031, .800), (.026, .004, .020), .0015, 4), rbox((mx + .014, my - .031, .702), (.050, .004, .014), .0015, 4)]) - cyl((mx + .006, my - .04, .776), (mx + .006, my - .02, .776), .0055, n=12)
strap_r += rbox((mx + .002, my - .014, .8085), (.028, .038, .004), .0015, 4) - cyl((mx + .002, my - .008, .80), (mx + .002, my - .008, .82), .0050, n=12)
cradle = U(rbox((mx, my + .0125, .5985), (.082, .068, .0040), .0015, 4), box((mx, .5225, .5590), (.0850, .0035, .0800)), [ext([(.4480, .5980), (.5230, .5980), (.5230, .5190), (.4960, .5190), (.4480, .5700)], mx + s * .0395 - .0015, mx + s * .0395 + .0015, 'yz') for s in (-1, 1)], box((mx, .4500, .5830), (.0800, .0030, .0310)))
cradle -= U(cyl((mx, .44, .5570), (mx, .53, .5570), .0110, n=16), [cyl((mx + s * .05, .4860, .5650), (mx + s * .03, .4860, .5650), .0100, n=14) for s in (-1, 1)])
E('mount_right', 'Engine mount, timing side', [(arm_r, 'alu_rough'), (rev([(0, .6035), (.0285, .6035), (.0330, .6100), (.0335, .6200), (.0300, .6290), (.0290, .6380), (.0300, .6470), (.0335, .6560), (.0330, .6700), (.0290, .6760), (0, .6760)], (mx, my, 0), (0, 0, 1), 22), 'rubber'),
  (rev([(0, .7000), (.0270, .7000), (.0270, .7040), (.0250, .7055), (.0250, .7660), (.0235, .7710), (.0100, .7720), (0, .7720)], (mx, my, 0), (0, 0, 1), 26), 'alu'), (U(rev([(0, .6005), (.0340, .6005), (.0340, .6040), (0, .6040)], (mx, my, 0), (0, 0, 1), 28), rev([(0, .6755), (.0310, .6755), (.0310, .6795), (0, .6795)], (mx, my, 0), (0, 0, 1), 28), hexhead((mx, my, .7715), (0, 0, 1), .016, stud=.004), [hexhead((mx + s * .0270, .5245 - .0005, z), (0, -1, 0), .012) for s in (-1, 1) for z in (.5330, .5830)]), 'steel'),
  (U(cradle, strap_r), 'rust')], (.10, .62, .34), src='pho', fn='Holds the timing end of the engine. It has to come off for a timing belt change.', note='The photo shows a silver cylinder in a rusty bracket here. The parts below it are estimated.', seats={0: seat_r})


def low_mount(c, s, seats, foot_z):
    """Lower mount: a cast arm whose eye holds a voided rubber bush, hung on a cross bolt in a pressed bracket on the subframe. s is the side the bracket stands on, foot_z the top of the subframe's pad."""
    c = V(*c)
    px, y0, y1 = seats[0][0], min(p[1] for p in seats), max(p[1] for p in seats)
    zt = max(p[2] for p in seats)
    arm = join(scyl(c - [0, .0165, 0], c + [0, .0165, 0], .0345), splate([(y0 - .0105, zt + .010), (y1 + .0105, zt + .010), (y1 + .0105, zt - .062), (y0 - .0105, zt - .062)], *sorted((px, px - s * .0150)), 'yz', .002, .0),
               splate([(px - s * .006, zt - .0300), (px - s * .006, zt - .0600), (c[0] - s * .012, c[2] - .0180), (c[0] - s * .004, c[2] + .0290)], c[1] - .0060, c[1] + .0060, 'xz', .002), k=.008)
    arm = join(arm, [splate([(px - s * .006, z0), (px - s * .006, z0 - .0070), (c[0] - s * .030, z1 - .0070), (c[0] - s * .030, z1)], c[1] - .0155, c[1] + .0155, 'xz', .0015) for z0, z1 in ((zt - .0295, c[2] + .0240), (zt - .0545, c[2] - .0060))], k=.005)
    arm = thin(cast(arm, .0020, .0004), 1000) - U([cyl(V(*p) - [s * .02, 0, 0], V(*p) + [s * .01, 0, 0], .0038, n=10) for p in seats], cyl(c - [0, .03, 0], c + [0, .03, 0], .0290, n=28))
    flat = lambda cs, a, b: ext(cs.translate((float(c[0]), float(c[2]))), c[1] + a, c[1] + b, 'xz')
    bush = flat(disc(.0291, n=28) - disc(.0095, n=16) - sector(.0140, .0235, .55, math.pi - .55, 7) - sector(.0140, .0235, math.pi + .55, 2 * math.pi - .55, 7), -.0175, .0175)
    sleeve = flat(disc(.0098, n=16), -.0190, .0190)
    fz = foot_z - c[2]
    side = CS.batch_hull([disc(.0140, n=16), CS.square((.0640, .0030), True).translate((-s * .006, fz + .0015))])
    plate = [(c[0] + s * .0540, c[1] + e, foot_z + .0030) for e in (-.0140, .0140)]             # two bolts hold it to the pad on the subframe
    base = flat(side, -.0220, -.0190) + flat(side, .0190, .0220) + box((c[0] + s * .0160, c[1], foot_z + .0015), (.1080, .0480, .0030)) - U([cyl(V(*p) - [0, 0, .01], V(*p) + [0, 0, .01], .0052, n=12) for p in plate])
    bolt_ = U(cyl(c - [0, .0230, 0], c + [0, .0230, 0], .0060, n=12), cyl(c + [0, .0215, 0], c + [0, .0255, 0], .0100, .0085, 16), hexhead(c - [0, .0220, 0], (0, -1, 0), .016, stud=.003))
    return [(arm, 'iron'), (bush, 'rubber'), (sleeve, 'steel'), (base, 'dark_steel'), (bolt_, 'steel')], {0: seats, 1: plate}


seat_f = [(-.2515, y, z) for y, z in ((-.0430, .3840), (-.0215, .3840), (-.0322, .3675))]
seat_b = [(.0375, y, z) for y, z in ((-.0230, .3890), (.0090, .3890), (-.0070, .3725))]
low_f, at_f = low_mount((-.400, -.047, .3025), -1, seat_f, .2630)
low_b, at_b = low_mount((.105, -.007, .3015), 1, seat_b, .2620)
E('mount_front', 'Engine mount, front', low_f, (-.36, 0, -.24), fn='Rubber-isolated mount on the front of the subframe.', note='Not visible in the photo. Position is estimated; the shape follows Toyota mounts of this kind.', seats=at_f)
E('mount_rear', 'Engine mount, rear', low_b, (.36, 0, -.24), fn='Controls how far the engine rocks under power.', note='Not visible in the photo. Position is estimated; the shape follows Toyota mounts of this kind.', seats=at_b)

# link at the top: a pressed bar with a rubber bush in each eye, on a bent plate bracket
a_, b_ = V(-.004, .418, .842), V(.030, .520, .826)
rod_d = (b_ - a_) / np.linalg.norm(b_ - a_)
eyes_ = [(a_, .0190), (b_, .0190)]
rod = join([scyl(c - [0, 0, .0120], c + [0, 0, .0120], r) for c, r in eyes_], srod(a_ + rod_d * .014, b_ - rod_d * .014, .0075), [srod(a_ + rod_d * .016 + V(s * .0110, 0, 0), b_ - rod_d * .016 + V(s * .0110, 0, 0), .0040) for s in (-1, 1)], k=.004)
rod = thin(cast(rod, .0018, .0003), 800) - U([cyl(c - [0, 0, .03], c + [0, 0, .03], .0152, n=22) for c, _ in eyes_])
br = ext(CS.batch_hull([disc(.0210, a_[:2]), disc(.0080, (-.0620, .3930), 12), disc(.0080, (-.0280, .3880), 12)]), .8170, .8210, 'xy') + box((-.0450, .3830, .7980), (.0500, .0040, .0460)) + U([ext([(.3840, .8180), (.4000, .8180), (.3840, .7850)], x - .0013, x + .0013, 'yz') for x in (-.0660, -.0290)])
third = (-.0480, .3960, .8210)
br -= U(cyl((*third[:2], .80), (*third[:2], .83), .0038, n=10), cyl((*a_[:2], .80), (*a_[:2], .83), .0038, n=10), [cyl((x, .37, .7900), (x, .39, .7900), .0045, n=10) for x in (-.0580, -.0350)])
br += cyl((*a_[:2], .8160), (*a_[:2], .8275), .0120, .0100, 18) - cyl((*a_[:2], .80), (*a_[:2], .83), .0038, n=10)
E('control_rod', 'Upper engine bracket and link', [(rod, 'rust'), (U([cyl(c - [0, 0, .0125], c + [0, 0, .0125], .0154, n=22) - cyl(c - [0, 0, .03], c + [0, 0, .03], .0085, n=14) for c, _ in eyes_]), 'rubber'), (U([cyl(c - [0, 0, .0148], c + [0, 0, .0148], .0088, n=16) - cyl(c - [0, 0, .03], c + [0, 0, .03], .0038, n=10) for c, _ in eyes_]), 'steel'), (br, 'dark_steel')], (.16, .50, .62), src='pho',
  fn='Limits how far the engine can rock.', note='The photo shows a bolted bracket here. Its job is judged from its position, not confirmed.', seats={0: [tuple(c + [0, 0, .0148]) for c, _ in eyes_] + [third]})

# ---- dipstick, engine cover -------------------------------------------------------------------------------------
# dipstick: a straight tube from the pan flange, leaning forward past the manifold and the alternator so that it lifts out along its own length
dfoot, dtop = V(-.2337, .301, .3997), V(-.3768, .262, .735)
du = (dtop - dfoot) / np.linalg.norm(dtop - dfoot)
dclip = dfoot + du * .0975                                  # where the bracket holds the tube
dseat = V(-.2397, .316, .488)                               # its bolt goes into a boss on the front of the block
dtube = U(cyl(dfoot, dtop, .0045, n=12), rev([(.0040, 0), (.0062, 0), (.0062, .0025), (.0040, .0035)], dfoot + du * .0060, du, 12), rev([(.0040, 0), (.0046, 0), (.0068, .0080), (.0068, .0110), (.0040, .0110)], dtop - du * .0130, du, 14))
dtab = U(cyl(dseat, dseat + [.0022, 0, 0], .0095, n=16), M.batch_hull([box(dseat + [.0011, -.0060, 0], (.0022, .0020, .0150)), box(dseat + [.0011, -.0095, .0010], (.0022, .0020, .0130))]), M.batch_hull([box(dseat + [.0011, -.0095, .0010], (.0022, .0020, .0130)), box(dclip + [.0045, .0020, 0], (.0020, .0030, .0120))])) - cyl(dseat - [.01, 0, 0], dseat + [.01, 0, 0], .0034, n=10)
dtab += cyl(dclip - du * .0060, dclip + du * .0060, .0062, n=14)
E('dipstick', 'Oil dipstick', [(dtube, 'steel'), (dtab, 'dark_steel'), (U(pipe([(-.3768 + .0145 * math.sin(t), .262 + .0145 * math.sin(t) * .55, .7625 - .0225 * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 21)[:-1]], .0045, 8, 2, closed=True), cyl((-.3768, .262, .728), (-.3768, .262, .744), .0075, n=12)), 'yellow')], (-.30, .10, .42), src='pho', fn='Shows the oil level.', note='Yellow loop traced from the photo. The tube below it, its bracket and its foot are estimated.', seats={0: [tuple(dseat)]})

CP, CR = V(-.365, 0, .884), rot('y', -5.8)                 # cover: origin at the front top edge, tilted up toward the windshield
W2C = lambda m: place(m, CP, CR)
cov_top = [(0, .262), (0, -.118), (.012, -.124), (.196, -.150), (.268, .0), (.268, .262)]
face = [(.012, -.012), (.0, -.020), (-.002, -.034), (-.018, -.050), (-.020, -.0905), (-.0165, -.0905), (-.0145, -.053), (.0025, -.038), (.004, -.024), (.014, -.016)]
base = U(ext(outline(cov_top, .014), -.016, -.012, 'xy'), (ext(outline(cov_top, .014), -.050, -.012, 'xy') - ext(off(outline(cov_top, .014), -.0035), -.06, -.014, 'xy')) - box((-.05, 0, -.04), (.13, 1, .1)), ext(face, -.122, .262, 'xz'), *[ext([(.012, -.012), (-.020, -.052), (-.020, -.0905), (.04, -.0905), (.04, -.012)], a, a + .0035, 'xz') for a in (-.122, .2585)])
base += U([rbox((-.004 - i * .0055, .070, -.0225 - i * .0105), (.010, .380, .0045), .002) for i in range(3)], [rbox((.098, y, -.0115), (.176, .0036, .0060), .0017, 6) for y in np.linspace(-.008, -.118, 13)])
hole = U([cyl((-.10, y, -.071), (.05, y, -.071), .0062, n=16) for y in (.205, .066, -.110)])
sil = outline([(.008, .243), (.008, .003), (.262, .003), (.262, .252)], .010)
panel = ext(sil, -.0125, 0, 'xy') - U([box((x, .125, .0012), (.0055, .236, .0065)) for x in (.098, .128, .158, .208, .238)])
lip = rbox((-.0205, .070, -.0705), (.004, .380, .034), .0015) - hole
ell = lambda c, a, b, w: (lambda o: off(o, 0) - off(o, -w))(outline([(c[0] + b * math.sin(t), c[1] - a * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 49)[:-1]]))
em = (.182, .128)
badge = ell(em, .036, .0240, .0042) + ell((em[0] + .0058, em[1]), .0215, .0110, .0036) + ell((em[0] + .0002, em[1]), .0094, .0212, .0034)


def word(s, w, c):
    """Lettering read from the front of the van: text runs toward the driver side, its top points at the windshield."""
    cs = off(text2d(s), .034)
    x0, y0, x1, y1 = cs.bounds()
    k = w / (x1 - x0)
    m = cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k, k)).extrude(.0010)
    return m.transform(np.array([[0, 1, 0, c[0]], [-1, 0, 0, c[1]], [0, 0, 1, -.0002]], float))


letters, vvt = word('V6 3000  FOUR CAM 24', .205, (.066, .118)), word('VVT-i', .072, (.030, .118))
capc = V(.036, -.058, -.012)
cap = U(rev([(0, 0), (.027, 0), (.029, .002), (.029, .010), (.0275, .0125), (.0245, .0130), (.0235, .0118), (0, .0118)], capc, (0, 0, 1), 36), rbox(capc + [0, 0, .0145], (.013, .046, .011), .004, 4)) - U([cyl(capc + V(.0295 * math.cos(t), .0295 * math.sin(t), -.01), capc + V(.0295 * math.cos(t), .0295 * math.sin(t), .03), .0022, n=6) for t in np.linspace(0, 2 * np.pi, 19)[:-1]])
cap += rev([(0, .001), (.0148, .001), (.0148, -.0120), (0, -.0120)][::-1], capc, (0, 0, 1), 16) + U([box(capc + V(s * .0148, 0, -.0095), (.0012, .0100, .0040)) for s in (-1, 1)])            # plug and locking lugs that go down the filler neck
rear = ext([(-.1150, .8590), (-.0935, .8810), (-.0900, .8810), (-.0900, .8500), (-.1150, .8500)], .0485, .2560, 'xz')      # rear lip clears the front of the plenum by 2 mm
E('engine_cover', 'Engine cover', [(W2C(U(base, lip) - hole - cyl(capc - [0, 0, .05], capc + [0, 0, .05], .0305, n=40)) - rear, 'plastic'), (W2C(panel), 'cover_silver'), (W2C(badge.extrude(.0016).translate((0, 0, -.0002))), 'chrome'), (W2C(letters), 'white'), (W2C(vvt), 'orange')], (0, 0, 1.44), src='pho',
  fn='Trim over the front bank and the valley between the banks. It quiets the injectors and hides the wiring.', note='Outline, ribs, badge and lettering traced from the photo.')
E('oil_cap', 'Oil filler cap', [(W2C(cap), 'plastic'), (W2C(rev([(.0150, -.0010), (.0205, -.0010), (.0215, 0), (.0205, .0006), (.0150, .0006)], capc, (0, 0, 1), 20)), 'rubber')], (0, -.10, 1.62), src='pho', fn='Fresh oil goes in here: 4.7 liters with a filter change, 5W-30, per the owner’s manual.')

# ---- finishes ---------------------------------------------------------------------------------------------------
# Steel that lives in oil never rusts, so inside the engine and gearbox it gets its own finish.
WET = {'machined': 'oiled', 'steel': 'oiled', 'dark_steel': 'oiled_dark', 'iron': 'oiled_dark'}
for p_ in ['crankshaft', 'cams_r', 'cams_f', 'valves_r', 'valves_f', 'oil_pickup', 'planetary', 'clutches', 'countershaft', 'differential', 'valve_body'] + [f'{k}_{n}' for k in ('piston', 'rod') for n in range(1, 7)]:
    PARTS[p_]['geo'] = [(m, WET.get(t, t)) for m, t in PARTS[p_]['geo']]
for p_ in ('block', 'head_r', 'head_f'):                                             # main caps and valve seats; the outside keeps its own finish
    PARTS[p_]['geo'] = [(m, 'oiled_dark' if t == 'iron' else t) for m, t in PARTS[p_]['geo']]
for p_ in ('gasket_r', 'gasket_f'):
    PARTS[p_]['geo'] = [(m, 'gasket' if t == 'dark_steel' else t) for m, t in PARTS[p_]['geo']]

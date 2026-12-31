"""Wheels, brakes, suspension, steering, fuel and exhaust. Cooling and engine bay parts are in bay.py."""
from registry import *
from cast import *
from hardware import *
from gearbox import DX, DY, DZ, FMC, LEG, LMC, RMY, SINK, SLIP, d0
from engine_van import outlet, port as eport
from front import AF, AR, FB, RB_, REY, REZ, T0, TOWER as tower

TRF, TRR, WB = 1.565 / 2, 1.610 / 2, 2.900    # published track widths and wheelbase
RT = (.70 * .205 * 2 + 15 * .0254) / 2        # 205/70R15 -> 334 mm radius
WZ = RT
OFF = .0380                                   # wheel offset: from the middle of the rim out to its bolting face. Worked out from the lengths of Toyota's drive shafts (ACRM033V2 30-2) between this gearbox and this track; agrees with shop tables of 34 to 42 mm, not published by Toyota
HO = OFF - .0165                              # hubs and brakes are drawn round their own middle, 16.5 mm behind the bolting face
TH, THR = TRF + HO, TRR + HO                  # that middle, front and rear
both = lambda m: U(m, mirror(m))


def press(P, t):
    """Pressed sheet: a grid of points, shape (m, n, 3), given thickness t along its own normals."""
    P = np.asarray(P, float)
    m, n = P.shape[:2]
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    N *= t / 2 / np.linalg.norm(N, axis=2)[..., None]
    k = np.arange(m * n).reshape(m, n)
    a, b, c, d = (q.ravel() for q in (k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]))
    f = np.vstack([np.column_stack(q) for q in ((a, b, c), (a, c, d))])
    e = np.concatenate([k[:-1, 0], k[-1, :-1], k[:0:-1, -1], k[0, :0:-1]])                     # around the rim
    g, o = np.roll(e, -1), m * n
    v = np.vstack([(P + N).reshape(-1, 3), (P - N).reshape(-1, 3)])
    return solid(v, np.vstack([f, f[:, ::-1] + o, np.column_stack([e, e + o, g + o]), np.column_stack([e, g + o, g])]))


W, S_, B_, C_, F_, L_ = 'Wheels', 'Suspension & steering', 'Brakes', 'Cooling', 'Fuel & exhaust', 'Electrical'
CORNERS = {'fr': (0, TRF, 1), 'fl': (0, -TRF, -1), 'rr': (WB, TRR, 1), 'rl': (WB, -TRR, -1)}
cname = {'fr': 'front right', 'fl': 'front left', 'rr': 'rear right', 'rl': 'rear left'}

def ruff(p0, p1, r0, r1, folds, n=18, depth=.28):
    """Small rubber gaiter, drawn solid: two rings of points per fold."""
    p0, p1 = V(*p0), V(*p1)
    L, k = np.linalg.norm(p1 - p0), 2 * folds + 1
    r = np.linspace(r0, r1, k) * (1 + depth * (np.arange(k) % 2))
    return turn([(0, 0), (r0, 0)] + [(q, L * (.06 + .88 * i / (k - 1))) for i, q in enumerate(r)] + [(r1, L), (0, L)], p0, p1 - p0, n)


# ---- wheel and tire (axis = +Y outboard, centred at origin) -----------------------------------------------------
hw = .1025
# Rim 15 x 6.5 JJ (Toyota 42611-08010, 42611-AE010): 165.1 mm between the flanges, 380.2 mm across the bead seats (Petlas tire guide), flanges 17.3 mm high (Tire Rack, bead seat contours), seats falling 5 degrees inward
RW, RD, RG = .1651 / 2, .3802 / 2, .0173
# the tire's bead from its toe, over the seat, up the flange and out over its lip, .4 mm clear of the metal
BEAD = [(RD - .0011, RW - .0170), (RD - .0001, RW - .0040), (RD + .0016, RW - .0013), (RD + .0046, RW - .0004), (RD + .0125, RW - .0002), (RD + .0152, RW + .0010), (RD + .0170, RW + .0034), (RD + .0178, RW + .0070)]
prof = [(q, -y) for q, y in BEAD] + [(.2150, -.0935), (.225, -.099), (.262, -hw), (.300, -.097), (.322, -.084), (RT - .002, -.070), (RT, -.045)]
for g in (-.040, -.013, .013, .040):
    prof += [(RT, g - .0045), (RT - .008, g - .0035), (RT - .008, g + .0035), (RT, g + .0045)]
# outer face, from the tread in: raised shoulder band, two fine ribs with the lettering between them, rim protector ring just outside the wheel's flange
RIB0, RIB1 = (.2347, .0999), (.2643, .1018)
prof += [(RT, .045), (RT - .002, .070), (.3226, .0832), (.3229, .0839), (.3066, .0946), (.3060, .0940), (.2880, .0990), (.2657, .1018), (.2650, hw), RIB1, RIB0, (.2340, .1006), (.2333, .0998), (.2165, .0962), (.2160, .0969), (.2100, .0951)] + BEAD[::-1] + [(.1950, .0660), (.2050, .0690), (.225, .086), (.262, .090), (.300, .085), (.318, .065), (.322, 0), (.318, -.065), (.300, -.085), (.262, -.090), (.225, -.086), (.2050, -.0690), (.1950, -.0660)]
tire = rev(prof, d=(0, 1, 0), n=96)
cuts = []
for i in range(60):
    a = 2 * math.pi * i / 60
    for y, tw in ((.066, 18), (-.066, -18), (.0265, 26), (0, -26), (-.0265, 26)):
        q = a + (.05 if y in (.0265, -.0265) else 0)
        R = rot('y', math.degrees(q)) @ rot('z', tw)
        cuts.append(place(M.cube([.0034, .026 if abs(y) < .05 else .040, .014], True), rot('y', math.degrees(q)) @ V(0, y, RT), R))
tire -= U(cuts)


def raised(s, a, r0=.2424, h=.0145):
    """Letters h tall standing .6 mm proud of the outer sidewall, tops outward, centred a degrees round from the top. r0: radius of the baseline."""
    g = text2d(s).offset(.018, m3.JoinType.Miter, 2.).simplify(.010)
    ps, x, k = g.to_polygons(), g.bounds(), h / .69
    q = np.vstack(ps) * k
    t, r = math.radians(a) + (q[:, 0] - (x[0] + x[2]) / 2 * k) / (r0 + h / 2), r0 + q[:, 1]
    v = np.column_stack([-r * np.sin(t), np.interp(r, *zip(RIB0, RIB1)), r * np.cos(t)])
    f, n, o = m3.triangulate(ps), len(q), 0
    f = [f + n, f[:, ::-1]]
    for p in ps:
        i = np.arange(len(p)) + o
        j, o = np.roll(i, -1), o + len(p)
        f += [np.column_stack([i, j, j + n]), np.column_stack([i, j + n, i + n])]
    return solid(np.vstack([v - [0, .0004, 0], v + [0, .0006, 0]]), np.vstack(f))


mark = U([raised(s, a + b) for a in (0, 180) for s, b in (('205/70R15', 0),)])
LIP = [(RD - .0015, RW - .0165), (RD - .0005, RW - .0040), (RD + .0012, RW - .0009), (RD + .0045, RW), (RD + .0122, RW + .0002), (RD + .0148, RW + .0013), (RD + .0166, RW + .0037), (RD + RG, RW + .0070), (RD + .0169, RW + .0102), (RD + .0150, RW + .0115), (RD + .0130, RW + .0104), (RD + .0090, RW + .0062), (.1880, RW + .0050), (.1795, .0750)]      # seat, flange with its rolled lip, and back underneath
rim_o = [(.1720, .0300), (.1868, .0580), *LIP, (.1768, .0600), (.1650, .0340)]
rim_i = [(.1720, -.0400), (.1868, -.0550), *[(q, -y) for q, y in LIP], (.1768, -.0610), (.1650, -.0450)]
rim = rev(rim_o + rim_i[::-1], d=(0, 1, 0), n=72)
face = rev([(.0755, .0790), (.100, .0785), (.150, .0755), (.180, .0715), (.1855, .0735), (.1855, .0610), (.180, .0590), (.150, .0630), (.100, .0660), (.0755, .0640)], d=(0, 1, 0), n=84)
polar = lambda r, deg: (r * math.sin(math.radians(deg)), r * math.cos(math.radians(deg)))
# one vent, read off the photo: inner tip, leading outer corner, then a tail that sweeps along the rim
vp = [polar(.128, -31), polar(.150, -27), polar(.177, -19), polar(.1815, -12), polar(.1815, 0), polar(.179, 11), polar(.166, 3), polar(.151, -8), polar(.138, -20)]
vent = off(off(CS([vp[::-1]]), -.004), .004)
vent = vent if vent.area() > 0 else off(off(CS([vp]), -.004), .004)
N_VENT = 6
vents = U([place(ext(vent, -.1, .2, 'xz'), R=rot('y', 360 / N_VENT * i)) for i in range(N_VENT)])
lug_a = [math.radians(72 * i + 36) for i in range(5)]
# The nuts sit in a bowl under a snap-on cap, as drawn on pages 262 and 267 of the 2003 owner's manual.
PCD, SEAT = .1143 / 2, OFF + .0135             # published 5 x 114.3 mm bolt circle; how far out the nuts seat
lugs = [(PCD * math.sin(a), PCD * math.cos(a)) for a in lug_a]
hubm = rev([(.0302, OFF), (.0840, OFF), (.0840, .0700), (.0800, .0800), (.0745, .0790), (.0745, .0755), (.0725, .0755), (.0725, SEAT + .0030), (.0695, SEAT), (.0400, SEAT), (.0370, SEAT + .0030), (.0302, SEAT + .0030)], d=(0, 1, 0), n=96)
hubm -= U([U(cyl((x, OFF - .0065, z), (x, SEAT + .0100, z), .0072, n=24), cyl((x, SEAT - .0086, z), (x, SEAT + .0001, z), .0084, .0126, 28)) for x, z in lugs])
wheel = U(rim, face - vents, hubm)
# closed-end nut, 21 mm across the flats, on a cone seat; same shape as fx_lug in tools.py
nuts = U([U(cyl((x, SEAT - .0084, z), (x, SEAT + .0042, z), .0084, .0122, 28), cyl((x, SEAT + .0021, z), (x, SEAT + .0200, z), .01212, n=6), ball((x, SEAT + .0179, z), .0097, 16)) for x, z in lugs])
cap = rev([(r, y + .0200) for r, y in [(0, .0668), (.026, .0662), (.050, .0648), (.066, .0626), (.0722, .0606), (.0738, .0590), (.0738, .0562), (.0720, .0562), (.0720, .0470), (.0706, .0470), (.0704, .0580), (.0650, .0606), (.050, .0628), (0, .0646)]], d=(0, 1, 0), n=96)
TOP, X_HOLE = [0, 144], .0595                  # two threaded holes between the studs, to push a stuck rotor or drum off its hub
ring_at = lambda r, degs: [(r * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for a in degs]
holes = U([cyl((x, -.02, z), (x, .04, z), .0066, n=14) for x, z in lugs])                    # the wheel studs pass through rotor and drum
jack = U([U(cyl((x, -.02, z), (x, .04, z), .0036, n=10), cyl((x, .0153, z), (x, .0167, z), .0036, .0050, 10)) for x, z in ring_at(X_HOLE, TOP)])
# vented rotor: hat, clamped between hub and wheel, and outer cheek in one, inner cheek carried by 36 vanes. The cheeks run y -.048 to -.020
rotor = rev([(.0305, .008), (.0305, .0158), (.0312, .0165), (.0738, .0165), (.0752, .0151), (.0784, -.0150), (.0800, -.0178), (.0803, -.0207), (.0820, -.0207), (.0826, -.020), (.1366, -.020), (.1375, -.0209), (.1375, -.030), (.0745, -.030), (.0725, .0060), (.0705, .008)], d=(0, 1, 0), n=60)
rotor += rev([(.0820, -.038), (.1375, -.038), (.1375, -.0471), (.1366, -.048), (.0828, -.048), (.0820, -.0472)], d=(0, 1, 0), n=60)
rotor += U([place(M.cube([.0052, .0086, .0515], True), rot('y', 10 * i) @ V(0, -.034, .1100), rot('y', 10 * i)) for i in range(36)])
rotor -= holes + jack
# cast-iron drum, 250 inside and 78.4 tall: domed face, stiffening rib and lip at the open edge
drum = rev([(.0313, .0080), (.0313, .0158), (.0320, .0165), (.078, .0165), (.084, .0130), (.112, .0100), (.1270, .0055), (.1320, -.0030), (.1330, -.0330), (.1368, -.0350), (.1368, -.0395), (.1335, -.0415), (.1340, -.0540), (.1405, -.0565), (.1405, -.0619), (.1270, -.0619), (.1250, -.0599), (.1250, -.0010), (.1215, .0035), (.0840, .0045), (.0780, .0080)], d=(0, 1, 0), n=40) - holes - jack


def star(r0, r1, k, a, b):
    """Splined bar along y: k teeth between radius r0 and r1."""
    t = np.linspace(0, 2 * np.pi, 4 * k, endpoint=False)
    r = np.where(np.arange(4 * k) % 4 < 2, r1, r0)
    return ext(CS([np.column_stack([r * np.cos(t), r * np.sin(t)])]), a, b, 'xz')


def studs(back):
    """Five M12 wheel studs with a pilot tip; their round heads show behind the flange."""
    return U([turn([(0, back - .0045), (.0088, back - .0045), (.0088, back + .001), (.0060, back + .001), (.0060, .0440), (.0044, .0480), (0, .0480)], (x, 0, z), (0, 1, 0), 10) for x, z in lugs])


Y = (0, 1, 0)
# front hub: flange, 60 mm wheel pilot and splined bore in one forging, pressed into a sealed double-row bearing 45 x 84 x 45. The axle nut seats at y NUT, inside the pilot
NUT = .0100
hub_f = rev([(.0100, -.0590), (.0225, -.0590), (.0225, -.0150), (.0380, -.0100), (.0480, -.0020), (.0692, -.0020), (.0692, .0072), (.0684, .0080), (.0300, .0080), (.0300, .0283), (.0286, .0300), (.0245, .0300), (.0232, .0286), (.0232, NUT), (.0100, NUT)], d=Y, n=36)
hub_f = [(U(hub_f, studs(-.002)) - star(.0128, .0141, 30, -.07, .02) - cyl((0, NUT - .0012, 0), (0, NUT + .0001, 0), .0141, .0152, 20) - cyl((0, -.0600, 0), (0, -.0555, 0), .0142, n=30), 'machined'),
         (U(rev([(.0368, -.0145), (.0412, -.0145), (.0420, -.0155), (.0420, -.0595), (.0368, -.0595)], d=Y, n=36), rev([(.0225, -.0595), (.0276, -.0595), (.0276, -.0145), (.0225, -.0145)], d=Y, n=24)), 'steel'),
         (rev([(.0272, -.0587), (.0372, -.0587), (.0372, -.0153), (.0272, -.0153)], d=Y, n=24), 'rubber')]

# ---- front brake and knuckle, right side, centred on the wheel axis -------------------------------------------------
# C_ turns the caliper's own frame into place: x along the rotor's edge, y out of the wheel, z away from the axle
CA = -62
Rm = rot('y', CA)
C_ = lambda m: place(m, (0, 0, 0), Rm)
sarc = lambda r, x0, x1, n: [(x, math.sqrt(r * r - x * x)) for x in np.linspace(x0, x1, n)]
cylr = lambda r, y0, y1, n=96: cyl((0, y0, 0), (0, y1, 0), r, n=n)
PIN, LUG, BORE = (.064, .127), (.052, .088), .113                                            # slide pins, bracket bolts and piston centre in the caliper frame
q2 = (-1, 1)
# pads: steel plate with ears that slide in the bracket, bonded block with a slot and chamfered ends, noise shim. Drawn for the inner pad and mirrored across the rotor
plate = CS([sarc(.0950, -.0475, .0475, 7) + [(.0515, .0890), (.0515, .1035), (.0630, .1035), (.0630, .1135), (.0515, .1135), (.0500, .1235)] + sarc(.1355, .0455, -.0455, 7) + [(-.0500, .1235), (-.0515, .1135), (-.0630, .1135), (-.0630, .1035), (-.0515, .1035), (-.0515, .0890)]])
block = CS([sarc(.0970, -.0455, .0455, 9) + [(.0488, .0900), (.0475, .1235)] + sarc(.1340, .0440, -.0440, 9) + [(-.0475, .1235), (-.0488, .0900)]])
block = ext(block, -.0576, -.0480, 'xz') - box((0, -.0480, .115), (.0026, .0130, .08)) - U([place(M.cube([.012, .012, .09], True), (q * .0500, -.0462, .112), rot('z', q * 25)) for q in q2])
shim = off(plate, -.0022) - CS.circle(.0075, 14).translate([-.021, .113]) - CS.circle(.0075, 14).translate([.021, .113])
steelp = ext(plate, -.0630, -.0575, 'xz')
flipr = lambda m: m.mirror([0, 1, 0]).translate([0, -.068, 0])                                # across the rotor's middle plane, y -.034
squeal = U(box((.0445, -.0634, .1215), (.013, .0012, .0070)), box((.0516, -.0578, .1215), (.0012, .0124, .0070)), box((.0500, -.0521, .1215), (.0040, .0012, .0070)), cyl((.0410, -.0650, .1215), (.0410, -.0630, .1215), .0022, n=10))
pads = [(U(block, flipr(block)), 'friction'), (U(steelp, flipr(steelp)), 'dark_steel'), (U(ext(shim, -.0638, -.0629, 'xz'), flipr(ext(shim, -.0638, -.0629, 'xz')), squeal), 'steel')]
# caliper housing: bridge with a sight window, two fingers outside, cylinder and two pin ears inside
fing = [(-.0445, .148), (-.0440, .104), (-.0385, .0945), (-.0210, .0945), (-.0165, .1000), (-.0160, .1140), (-.0110, .1230), (0, .1262), (.0110, .1230), (.0160, .1140), (.0165, .1000), (.0210, .0945), (.0385, .0945), (.0440, .104), (.0445, .148)]
body = join(meet(slathe([(.1432, -.074), (.1432, .0125), (.1560, .0125), (.1580, .0060), (.1580, -.066), (.1530, -.074)], d=Y, r=.002), sbox((0, -.03, .15), (.092, .3, .2), .006), k=.004),
            meet(splate(fing, -.0062, .0125, r=.003), slathe([(0, -.02), (0, .03), (.1565, .03), (.1565, -.02)], d=Y), k=.004), sbox((0, .0040, .1420), (.080, .0170, .016), .004),
            scyl((0, -.0660, BORE), (0, -.0915, BORE), .0345, .0325, e=.0045), sbox((0, -.0715, .1370), (.088, .0115, .0240), .004),
            [scyl((q * PIN[0], -.0645, PIN[1]), (q * PIN[0], -.0785, PIN[1]), .0128) for q in q2], [srod((q * .062, -.0715, .1290), (q * .034, -.0730, .1330), .0080) for q in q2],
            srod((.0160, -.0800, .1350), (.0275, -.0875, .1450), .0068), scyl((-.0110, -.0850, .1170), (-.0110, -.0957, .1170), .0108), k=.007)
body = cast(cut(body, sbox((0, -.0310, .150), (.042, .030, .06), .008), k=.004), h=.0020, tol=.00035)
body -= U(cylr(.1428, -.0515, -.0165, 96), cylr(.1395, -.0655, -.0042) ^ box((0, 0, .13), (.112, .3, .2)), [cyl((q * PIN[0], -.0765, PIN[1]), (q * PIN[0], -.0900, PIN[1]), .0118, n=24) for q in q2],
          [cyl((q * PIN[0], -.0800, PIN[1]), (q * PIN[0], -.0600, PIN[1]), .0038, n=14) for q in q2])
body = body.simplify(.0010) + turn([(0, 0), (.0354, 0), (.0354, .0120), (.0344, .0145), (.0315, .0162), (0, .0162)], (0, -.0765, BORE), (0, -1, 0), 32) - cyl((0, -.0600, BORE), (0, -.0860, BORE), .0286, n=32) - cyl((-.0110, -.0945, .1170), (-.0110, -.1000, .1170), .0130, n=24)
# iron bracket: bolts to the knuckle's two ears, straddles the rotor's edge and guides both pads
brk = join([scyl((q * LUG[0], -.0645, LUG[1]), (q * LUG[0], -.0765, LUG[1]), .0135) for q in q2], stube([(-.050, -.070, .0800), (-.026, -.070, .0715), (0, -.070, .0690), (.026, -.070, .0715), (.050, -.070, .0800)], .0066, 3),
           [srod((q * .0690, -.0560, .1200), (q * .0600, -.0685, .0960), .0090) for q in q2], [sbox((q * .0690, -.0260, .1310), (.0230, .0560, .0260), .0045) for q in q2], [sbox((q * .0665, -.0315, .1110), (.0200, .0640, .0230), .0040) for q in q2], k=.007)
brk = cast(meet(brk, slathe([(0, -.1), (0, .05), (.160, .05), (.160, -.1)], d=Y), k=.003), h=.0022, tol=.0004)
brk -= U(cylr(.1402, -.0520, -.0160), [cyl((q * LUG[0], -.0755, LUG[1]), (q * LUG[0], -.09, LUG[1]), .0170, n=24) for q in q2], [box((q * .0555, -.03, .1085), (.0180, .2, .0126)) for q in q2], box((0, -.0312, .1050), (.1070, .0660, .0520)), [cyl((q * LUG[0], -.08, LUG[1]), (q * LUG[0], -.06, LUG[1]), .0055, n=18) for q in q2], [cyl((q * PIN[0], -.0560, PIN[1]), (q * PIN[0], -.0100, PIN[1]), .0056, n=16) for q in q2])
brk = brk.simplify(.0011)
clip = U([ext([(q * .0555, .1022), (q * .0645, .1022), (q * .0645, .1148), (q * .0555, .1148), (q * .0555, .1140), (q * .0637, .1140), (q * .0637, .1030), (q * .0555, .1030)], a, b, 'xz') for q in q2 for a, b in ((-.0635, -.0540), (-.0140, -.0030))])
bleed = V(.0225, -.0843, .1405), V(.0275, -.0875, .1450) - V(.0160, -.0800, .1350)
bleed = bleed[0] + bleed[1] * .4, bleed[1] / np.linalg.norm(bleed[1])
boots = U([ruff((q * PIN[0], -.0608, PIN[1]), (q * PIN[0], -.0530, PIN[1]), .0078, .0084, 3, 14, .15) for q in q2], turn([(.0262, 0), (.0300, 0), (.0318, .0018), (.0300, .0036), (.0262, .0030)], (0, -.0675, BORE), Y, 28), turn([(0, .0110), (.0042, .0110), (.0048, .0130), (.0048, .0180), (.0036, .0195), (0, .0195)], bleed[0], bleed[1], 10))
steel = U([cyl((q * PIN[0], -.0650, PIN[1]), (q * PIN[0], -.0600, PIN[1]), .0088, n=6) for q in q2], [cyl((q * PIN[0], -.0610, PIN[1]), (q * PIN[0], -.0300, PIN[1]), .0050, n=14) for q in q2],
          cyl(bleed[0], bleed[0] + bleed[1] * .0050, .0062, n=6), cyl(bleed[0], bleed[0] + bleed[1] * .0125, .0036, n=12), turn([(.0205, 0), (.0265, 0), (.0265, -.0200), (0, -.0200), (0, -.0120), (.0205, -.0120)], (0, -.0638, BORE), Y, 32), clip)
caliper = [(C_(body), 'alu_rough'), (C_(brk), 'iron'), (C_(boots), 'rubber'), (C_(steel), 'steel')]
CAL_SEATS = [Rm @ V(q * PIN[0], -.0765, PIN[1]) for q in q2], [Rm @ V(-.0110, -.0945, .1170)]
# cast-iron knuckle: bearing barrel, strut ear with two bolt holes, steering arm with a tapered hole, ball joint boss, two caliper ears
EAR = V(.006, -.1360, .140)                                                                  # middle of the strut ear: far enough in for the strut to clear the tire
SBOLT = [EAR[2] - .020, EAR[2] + .020]
KN_EARS = [Rm @ V(q * LUG[0], 0, LUG[1]) for q in q2]
DUST = [(.0635 * math.cos(math.radians(a)), .0635 * math.sin(math.radians(a))) for a in (72, 232, 332)]
web = splate([(-.040, .072), (.040, .072), (.030, .040), (-.030, .040)], -.0870, -.0775, r=.0036).at(R=Rm)
kn = join(scyl((0, -.0640, 0), (0, -.0850, 0), .0575, e=.003), sbox(EAR, (.0250, .036, .080), .005), srod((-.030, -.076, .040), (.001, -.134, .110), .0120, .0100), srod((.034, -.076, .036), (.011, -.134, .110), .0120, .0100), srod((.002, -.080, .050), (.006, -.134, .118), .0095),
          srod((.036, -.0745, .012), (.128, -.0905, -.009), .0145, .0100), srod((.036, -.0745, -.022), (.120, -.0905, -.010), .0085, .0070), scyl((.138, -.092, -.0190), (.138, -.092, -.0010), .0150),
          srod((-.024, -.0745, -.040), (-.006, -.0905, -.073), .0100), srod((.024, -.0745, -.040), (.006, -.0905, -.073), .0100), scyl((0, -.092, -.0875), (0, -.092, -.0630), .0185, .0165),
          [scyl((e[0], -.0740, e[2]), (e[0], -.0900, e[2]), .0142) for e in KN_EARS], srod((-.026, -.0750, .032), KN_EARS[1] + V(0, -.0820, 0), .0115, .0090), srod((-.040, -.0750, -.004), KN_EARS[0] + V(0, -.0820, 0), .0115, .0090), web,
          [scyl((x, -.0650, z), (x, -.0790, z), .0092) for x, z in DUST], sbox((.043, -.0860, .040), (.016, .030, .022), .004), k=.009)
kn = cast(join(kn, scyl((0, -.0190, 0), (0, -.0700, 0), .0515, e=.002), k=.004), h=.0024, tol=.00045)
kn -= U(cylr(.0423, -.01, -.0602, 36), cylr(.0388, -.05, -.10, 36), cylr(.0430, -.0835, -.1000, 36), rev([(.0524, -.0660), (.0750, -.0660), (.0750, -.0500), (.0524, -.0500)], d=Y, n=36),        # bearing seat, inner opening, dust shield face
        [box((EAR[0] + q * .0160, EAR[1], .145), (.0100, .07, .100)) for q in q2], [cyl((-.1, EAR[1], z), (.1, EAR[1], z), .0065, n=20) for z in SBOLT],
        cyl((.138, -.092, -.03), (.138, -.092, .02), .0058, .0082, 20), cyl((0, -.092, -.10), (0, -.092, -.05), .0092, .0066, 20), cyl((0, -.092, -.0630), (0, -.092, -.0460), .0128, n=24), cyl((0, -.092, -.0865), (0, -.092, -.12), .03, n=24), cyl((.138, -.092, -.0010), (.138, -.092, .01), .02, n=24), cyl((.138, -.092, -.0180), (.138, -.092, -.03), .02, n=24),
        [cyl((e[0], -.0755, e[2]), (e[0], -.05, e[2]), .0175, n=20) for e in KN_EARS], [cyl((e[0], -.0885, e[2]), (e[0], -.11, e[2]), .0125, n=18) for e in KN_EARS], [cyl((e[0], -.10, e[2]), (e[0], -.05, e[2]), .0062, n=14) for e in KN_EARS],
        C_(U(cyl((0, -.0950, BORE), (0, -.0600, BORE), .0370, n=32), box((0, -.0600, .0850), (.16, .0330, .044)))), [cyl((x, -.0760, z), (x, -.05, z), .0032, n=12) for x, z in DUST], box((.0585, -.0860, .040), (.0150, .06, .040)))
kn = kn.simplify(.0011)
absr = [(U(rbox((.0535, -.0860, .040), (.0050, .0330, .0160), .002, 6), cyl((.0513, -.0790, .040), (.0700, -.0790, .040), .0078, .0070, 18), cyl((.0680, -.0790, .040), (.0750, -.0790, .040), .0050, n=12) - cyl((0, -.0950, .040), (.1, -.0950, .040), .0038, n=12)), 'plastic'),
        (pipe([(.0730, -.0790, .040), (.0830, -.0800, .042), (.0880, -.0850, .054)], .0026, 8, 4), 'loom')]
# splash shield: pressed dish that follows the rotor's inner face, rolled rim, five stiffening beads, open where the caliper sits
dp = [(.0527, -.0652), (.0735, -.0652), (.0825, -.0578), (.0900, -.0560), (.1200, -.0565), (.1340, -.0576), (.1425, -.0565), (.1450, -.0512)]
beads = (212, 262, 296, 370, 402)
fi = sorted({*np.linspace(196, 468, 24).round(1)} - {a for a in np.linspace(196, 468, 24).round(1) for b in beads if abs(a - b) < 7.5} | {b + q for b in beads for q in (-5, 0, 5)})
fi = [193.6] + fi + [470.4]                                                                  # the two cut edges are turned back a little
dust = press([[(r * math.cos(math.radians(a)), y - .0040 * (i in (0, len(fi) - 1)) - .0030 * (.078 < r < .135) * any(abs(a - b) < 4 for b in beads), r * math.sin(math.radians(a))) for i, a in enumerate(fi)] for r, y in dp], .0014)
dust = dust.simplify(.0005) - U([cyl((x, -.08, z), (x, -.05, z), .0038, n=12) for x, z in DUST])

# rear hub: bearing housing with a four-bolt flange behind, 152.9 mm wheel flange in front with windows that let a socket reach the bolts.
# Pilots 60 for the wheel and 62 for the drum; the wheel face stands 79 from the mounting face
HB = [(.0460 * math.sin(math.radians(a)), .0460 * math.cos(math.radians(a))) for a in (72, 144, 216, 288)]
hub_r = [(U(rev([(0, -.0660), (.0220, -.0660), (.0220, -.0150), (.0320, -.0120), (.0440, -.0020), (.07645, -.0020), (.07645, .0072), (.0756, .0080), (.0310, .0080), (.0310, .0155), (.0300, .0160), (.0300, .0245), (.0286, .0260), (.0252, .0260), (.0246, .0190), (.0230, .0215), (.0150, .0228), (0, .0230)], d=Y, n=36), studs(-.002)) - U([cyl((x, -.01, z), (x, .03, z), .0118, n=14) for x, z in HB]), 'machined'),
         (U(rev([(.0205, -.0780), (.0320, -.0780), (.0330, -.0770), (.0330, -.0630), (.0380, -.0600), (.0380, -.0165), (.0365, -.0150), (.0205, -.0150)], d=Y, n=28), M.batch_hull([cyl((x, -.0710, z), (x, -.0620, z), .0105, n=12) for x, z in HB]) - U([cyl((x, -.08, z), (x, -.05, z), .0039, n=10) for x, z in HB])), 'steel')]
hub_seats = [(x, -.0620, z) for x, z in HB]

# ---- rear drum brake, right side, centred on the wheel axis. Shoes 47 wide for the 250 drum; the two differ only by mirror ------------------------
bk = [(.0350, -.0712), (.0600, -.0712), (.0700, -.0680), (.0900, -.0680), (.0960, -.0662), (.1370, -.0662), (.1385, -.0642)]
bplate = rev(bk + [(.1398, -.0650), (.1385, -.0678)] + [(r, y - .0015) for r, y in bk[-3::-1]], d=Y, n=30) - U([cyl((x, -.08, z), (x, -.06, z), .0055, n=14) for x, z in HB])
sector = lambda r0, r1, a, n: [(r1 * math.cos(t), r1 * math.sin(t)) for t in np.radians(np.linspace(-a, a, n))] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in np.radians(np.linspace(a, -a, n))]
webp = [(.1186 * math.cos(t), .1186 * math.sin(t)) for t in np.radians(np.linspace(-66, 66, 13))] + [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a, r in ((68, .110), (66, .101), (55, .095), (40, .090), (20, .088), (0, .088), (-20, .088), (-40, .090), (-55, .095), (-66, .101), (-68, .110))]
shoe = U(ext(sector(.1182, .1200, 58, 13), -.0590, -.0120, 'xz'), ext(webp, -.0375, -.0335, 'xz') - U([cyl((.1025 * math.cos(a), -.05, .1025 * math.sin(a)), (.1025 * math.cos(a), 0, .1025 * math.sin(a)), .0040, n=8) for a in (-.75, -.42, .42, .75)]))
lining = ext(sector(.1200, .1246, 53, 13), -.0587, -.0123, 'xz')
hold = U(turn([(0, -.0280), (.0028, -.0280), (.0028, .0060), (.0060, .0070), (.0072, .0110), (.0098, .0118), (.0098, .0135), (0, .0135)], (.1035, -.0375, 0), Y, 12), box((.1035, -.0237, 0), (.0070, .0014, .0022)))


def tension(a, b, r, n):
    """Close-wound return spring with straight hook ends."""
    a, b = V(*a), V(*b)
    u, c = (b - a) / np.linalg.norm(b - a), (a + b) / 2
    return U(pipe([c + u * r * .55 * (i - n) for i in range(2 * n + 1)], r * .74, 6, smooth=False, ribs=.35), pipe([a + V(0, -.006, 0), a, c, b, b + V(0, -.006, 0)], .0009, 4, smooth=False))


star_w = place(star(.0070, .0095, 10, 0, .0045), (-.0130, -.0355, .0750), rot('z', -90))
drum_brake = [(U(lining, lining.mirror([1, 0, 0])), 'friction'), (U(shoe, shoe.mirror([1, 0, 0]), bplate, rbox((0, -.0570, .0990), (.050, .0200, .022), .003, 6), rbox((0, -.0490, -.1045), (.074, .0360, .017), .003, 6), box((0, -.0300, -.1045), (.064, .0025, .024))), 'dark_steel'),
              (U(cyl((-.0230, -.0365, .1000), (.0230, -.0365, .1000), .0125, n=18), [cyl((q * .0170, -.0365, .1000), (q * .0230, -.0365, .1000), .0142, n=18) for q in q2]), 'alu'), (U([ruff((q * .0228, -.0365, .1000), (q * .0310, -.0365, .1000), .0120, .0070, 2, 12, .15) for q in q2]), 'rubber'),
              (U([cyl((q * .0300, -.0355, .1000), (q * .0430, -.0355, .1000), .0050, n=10) for q in q2], hold, hold.mirror([1, 0, 0]), tension((-.0630, -.0305, .0800), (.0630, -.0305, .0800), .0056, 7), tension((-.0630, -.0305, -.0800), (.0630, -.0305, -.0800), .0050, 6),
                 star_w, cyl((-.0530, -.0355, .0750), (.0050, -.0355, .0750), .0046, n=12), cyl((-.0080, -.0355, .0750), (.0530, -.0355, .0750), .0064, n=12),
                 ext(outline([(-.0870, .068), (-.0785, .076), (-.0720, .060), (-.0805, .010), (-.0720, -.044), (-.0805, -.050), (-.0915, .005)], .002), -.0335, -.0308, 'xz')), 'steel')]
shoe_seats = [(-.1035, -.0240, 0), (.1035, -.0240, 0), (0, -.02875, -.1045)]

HUB_NOTE = ('Flange, pilots, stud circle and mounting depth follow parts catalog sizes. The housing shape and its bolt pattern are estimated.',
            'Bearing drawn at the catalog size for vans built from January 2003: 45 mm bore, 84 mm outside, 45 mm wide. Earlier vans have a 43 mm bore. The flange and spindle shape are estimated.')
for c, (x, y, s) in CORNERS.items():
    at = lambda m: place(m if s > 0 else mirror(m), (x, y, WZ))                              # tire, wheel, nuts and cap
    on_ = lambda m: place(m if s > 0 else mirror(m), (x, y + s * HO, WZ))                      # everything that is bolted to the hub or carries it
    fix = lambda g: [(on_(m), t) for m, t in g]
    spots = lambda *g: {i: [(x + a, y + s * (HO + b), WZ + c_) for a, b, c_ in v] for i, v in enumerate(g)}
    fr = c[0] == 'f'
    o = (0, .75 * s if fr else .85 * s, 0)
    P(f'tire_{c}', f'Tire, {cname[c]}', W, [(at(tire), 'rubber'), (at(mark if s > 0 else mark.mirror([1, 0, 0])), 'rubber')], src='pub', ex=(0, 1.30 * s, 0), tag='spin', fn='The only part that touches the road. Drawn to the published 205/70R15 size.', note='The size on the sidewall is published. The ribs are typical, not read from this van.')
    P(f'cap_{c}', f'Wheel center cap, {cname[c]}', W, [(at(cap), 'machined')], src='der', ex=(0, 1.80 * s, 0), tag='spin', fn='Snaps over the wheel nuts to keep dirt and water off them. It has to come off first.', note='The owner’s manual shows this cap hiding the nuts and being pried off. Its size is worked out from the nut circle, so measure yours.')
    P(f'wheel_{c}', f'Wheel, {cname[c]}', W, [(at(wheel), 'alu')], src='der', ex=(0, 1.02 * s, 0), tag='spin', fn='15-inch rim with six swept vents.', note='15 × 6.5 JJ, from Toyota’s catalog: 165 mm between the flanges, which stand 17.3 mm above the tire’s seat. Bolt circle published. The bolting face stands 38 mm outside the middle of the rim: worked out from the lengths of Toyota’s drive shafts, and in line with shop tables of 34 to 42 mm. The face is drawn from the owner’s reference photo. The right-hand wheels are assumed to mirror the left.')
    P(f'lugs_{c}', f'Lug nuts, {cname[c]}', W, [(at(nuts), 'chrome')], src='pub', ex=(0, 1.58 * s, 0), tag='spin', fn='Five nuts clamp the wheel to the hub.', note='Drawn on the published 5 × 114.3 mm bolt circle. The shape of the nut is typical.')
    P(f'hub_{c}', f'Wheel hub and bearing, {cname[c]}', S_, fix(hub_f if fr else hub_r), ex=(0, (.42 if fr else .40) * s, 0), tag='spin', src='pub', fn='Carries the wheel on a sealed bearing.', note=HUB_NOTE[fr], seats=spots([(0, NUT, 0)]) if fr else spots(hub_seats))
    if fr:
        P(f'rotor_{c}', f'Brake rotor, {cname[c]}', B_, [(on_(rotor), 'machined')], src='pub', ex=(0, .72 * s, 0), tag='spin', fn='Vented disc, drawn at the published 275 mm. Turns motion into heat.', note='275 mm across and 28 mm thick when new, 26 mm at the wear limit, per parts catalogs. The hat and vanes are drawn by eye.')
        P(f'caliper_{c}', f'Brake caliper, {cname[c]}', B_, fix(caliper), ex=(-.42, .62 * s, .10), fn='Floating clamp with one piston. Pedal pressure pushes the piston out, and the housing slides on two pins to grip both sides.', seats=spots(*CAL_SEATS))
        P(f'pads_{c}', f'Brake pads, {cname[c]}', B_, [(on_(C_(m)), t) for m, t in pads], ex=(-.30, .84 * s, .02), fn='Friction blocks that grip the rotor. A wear item.', note='The owner’s manual gives 1.0 mm of friction material as the limit. The pad outline is estimated.')
        P(f'knuckle_{c}', f'Steering knuckle, {cname[c]}', S_, fix([(kn, 'iron')]), ex=(0, .28 * s, 0), fn='Pivots to steer. Holds the hub, caliper, strut and control arm.', seats=spots([(EAR[0] + .0110, EAR[1], z) for z in SBOLT[::-1]]), note='Its form agrees with Toyota’s drawing for the 2001 Sienna: a tall ear for the strut, lugs for caliper, tie rod and ball joint. Sizes are estimated.')
        P(f'dust_{c}', f'Brake dust shield, {cname[c]}', B_, [(on_(dust), 'dark_steel')], ex=(0, .54 * s, 0), fn='Keeps road spray off the inner face of the rotor.', seats=spots([(x_, -.0645, z_) for x_, z_ in DUST]))
    else:
        P(f'drum_{c}', f'Brake drum, {cname[c]}', B_, [(on_(drum), 'iron')], ex=(0, .74 * s, 0), src='pub', tag='spin', fn='Rear brakes are drums on this van. The shoes press outward inside it.', note='250 mm inside and 78.4 mm tall, per parts catalogs. The wall shape is typical.')
        P(f'shoes_{c}', f'Brake shoes and wheel cylinder, {cname[c]}', B_, fix(drum_brake), ex=(0, .56 * s, 0), fn='Hydraulic cylinder forces two lined shoes against the drum. The parking brake works these too.', src='pub', note='Shoes drawn 47 mm wide for the 250 mm drum, per parts catalogs. The cylinder, springs and adjuster follow the usual layout and are not checked against a drawing.', seats=spots(shoe_seats))

# ---- front suspension (right side, then mirrored) ---------------------------------------------------------------
MSR = .0500                                   # the strut mount's three studs stand this far from its middle
top, low = V(.054, .655, .850), V(.006, TRF - .1405, WZ + .150)         # 10 mm clear of the tire's inner sidewall
d = (top - low) / np.linalg.norm(top - low)
ax = lambda t: low + d * t                                                                   # a point on the strut's axis
EARW = V(EAR[0], TH + EAR[1], WZ + EAR[2])
hold2 = [V(EARW[0], EARW[1], WZ + z) for z in SBOLT[::-1]]                                   # the two knuckle bolts run fore and aft


def spring(p0, p1, R, r, turns, seg=30, n=10):
    """Coil spring whose last turn at each end is closed up, so it sits flat in its seat."""
    t = np.linspace(0, turns, int(turns * seg) + 1)
    w = np.clip(np.minimum(t, turns - t) - .55, 0, .5) * 2
    h = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)])
    L, F = np.linalg.norm(V(*p1) - V(*p0)), frame(V(*p1) - V(*p0))
    dead = 2.05 * r * t                                                                      # closed turns lie on each other
    h = dead + h / h[-1] * (L - dead[-1])
    a = 2 * np.pi * t
    return pipe(V(*p0) + (np.column_stack([R * np.cos(a), R * np.sin(a), h]) @ F.T), r, n, smooth=False)


# knuckle bracket: sheet wrapped round the tube, squeezed to two flanges that straddle the knuckle's ear, open toward the wheel
brkt = M.batch_hull([cyl(ax(.054), ax(.078), .0268, n=18), box((EARW[0], EARW[1] - .0045, WZ + .1370), (.0290, .0390, .0660))]) - M.batch_hull([cyl(ax(.050), ax(.095), .0234, n=18), box((EARW[0], EARW[1] - .0045, WZ + .1400), (.0221, .0320, .0830))])
brkt -= U(box((EARW[0], EARW[1] + .0150, WZ + .1400), (.0221, .0400, .1000)), [cyl(p - V(.1, 0, 0), p + V(.1, 0, 0), .0065, n=12) for p in hold2])
hoseb = ax(.100)
damper = U(turn([(0, .034), (.0180, .034), (.0235, .039), (.0235, .206), (.0218, .2125), (.0120, .2130), (0, .2130)], low, d, 20), brkt, [cyl(p - V(.0144, 0, 0), p - V(.0260, 0, 0), .0125, n=6) for p in hold2],
           turn([(.0225, .184), (.0262, .184), (.0400, .1985), (.0600, .1985), (.0735, .2005), (.0770, .2070), (.0770, .2105), (.0752, .2105), (.0722, .2030), (.0600, .2012), (.0225, .2012)], low, d, 26),
           U(box(hoseb - V(.0330, 0, 0), (.0300, .0220, .0026)), box(hoseb - V(.0467, 0, .0060), (.0026, .0220, .0146))) - cyl(hoseb - V(.0350, 0, .01), hoseb - V(.0350, 0, -.01), .0062, n=10),
           U(box((.0530, .6482, .560), (.0360, .0035, .0320)), box((.0330, .6524, .560), (.0040, .0110, .0320))) - cyl((.0580, .63, .560), (.0580, .67, .560), .0052, n=10))
LR('strut_f', 'Front strut damper', S_, [(damper, 'dark_steel'), (cyl(ax(.21), ax(.346), .010, n=16) + cyl(ax(.34), top + d * .0240, .0060, n=12), 'chrome'), (U(ruff(ax(.236), ax(.338), .0195, .0180, 6, 14, .32), turn([(.0585, .2012), (.0745, .2030), (.0745, .2070), (.0585, .2070)], low, d, 20)), 'rubber')],
   ex=(-.10, .30, .30), fn='Shock absorber and upper steering pivot in one unit (MacPherson strut).', seats={0: [p + V(.0145, 0, 0) for p in hold2], 1: [top + V(MSR * math.sin(a), MSR * math.cos(a), .0085) for a in np.radians((30, 150, 270))]})
LR('spring_f', 'Front coil spring', S_, [(spring(ax(.2137), top - d * .0378, .066, .0066, 4.2), 'dark_steel')], ex=(.18, .52, .46), fn='Carries the front corner of the van.')
# strut mount: round pressed cup with a tall hub and three studs near its rim (Toyota's drawing of 48603-08010), rubber round a steel sleeve; bearing and upper spring seat under it. Both sides ship in boxes of 5.3 x 5 x 2.2 in, so the cup is at most 135 mm across
mstud = [top + V(MSR * math.sin(a), MSR * math.cos(a), 0) for a in np.radians((30, 150, 270))]
LR('mount_strut', 'Strut mount', S_, [
    (U(turn([(.0245, .0140), (.0245, .0165), (.0262, .0185), (.0282, .0185), (.0302, .0160), (.0302, .0020), (.0322, 0), (.0590, 0), (.0625, -.0030), (.0625, -.0150), (.0600, -.0150), (.0600, -.0040), (.0580, -.0026), (.0300, -.0026), (.0276, .0010), (.0276, .0140)], top, n=40), turn([(.0540, -.0250), (.0600, -.0290), (.0750, -.0290), (.0800, -.0350), (.0822, -.0340), (.0775, -.0262), (.0600, -.0262), (.0520, -.0190), (.0480, -.0190), (.0480, -.0215)], top, d, 24)), 'dark_steel'),
    (U(turn([(.0110, .0100), (.0274, .0130), (.0274, .0010), (.0300, -.0028), (.0560, -.0028), (.0560, -.0079), (.0110, -.0120)], top, n=32), turn([(.0585, -.0290), (.0740, -.0290), (.0740, -.0310), (.0585, -.0310)], top, d, 20)), 'rubber'),
    (U(turn([(.0063, -.0200), (.0120, -.0200), (.0120, .0135), (.0185, .0135), (.0185, .0160), (.0063, .0160)], top, d, 14), turn([(.0100, -.0080), (.0490, -.0080), (.0500, -.0120), (.0500, -.0200), (.0100, -.0200)], top, d, 20), [cyl(p - V(0, 0, .0035), p + V(0, 0, .0230), .0040, n=10) for p in mstud]), 'steel')],
   ex=(0, .40, .78), fn='Rubber-isolated bearing at the top of the strut.', seats={0: [top + V(0, .0822, -.0340)], 1: [top + d * .0160]})
# lower arm: L-shaped, a long cross shaft in its front bushing, a curved leg back to the big upright one. The ball joint's plate lies on top of the outer end, two studs point down through it (drawing F02225 of Toyota's sheet, 2001)
BJ = V(0, TH - .092, .232)
ARM_T = .2325                                                                                # top of the arm's tip, where the plate lies
armz = lambda y: .262 - np.clip((y - AF[1]) / (.606 - AF[1]), 0, 1) * (.262 - ARM_T + .0115) - np.maximum(.4350 - y, 0) * .34
plan = [(.0340, .4660), (.0420, .5230), (.0310, .5650), (.0070, .6060), (-.0190, .6300), (-.0360, .6540), (-.0365, .6850), (.0375, .6870), (.0420, .6500), (.0690, .6060), (.1080, .5600), (.1400, .5330), (.1760, .5070), (.2080, .4850), (.2420, .4660), (.2850, .4470), (.3200, .4280), (.3180, .3820), (.2820, .3800), (.2440, .4070), (.2140, .4210), (.1820, .4320), (.1560, .4460), (.1420, .4680), (.1300, .4960), (.0920, .4990), (.0880, .4660)]


def slab(pts, r, rings):
    """Flat outline with corners rounded by r, stacked at (height, inset) levels that follow the arm's slope."""
    p, R = outline(pts), m3.JoinType.Round
    p = max(p.offset(-r, R, 2., 16).offset(2 * r, R, 2., 16).offset(-r, R, 2., 16).simplify(.0004).to_polygons(), key=len)
    e = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    q = np.column_stack([-e[:, 1], e[:, 0]]) / np.linalg.norm(e, axis=1)[:, None]            # points into the outline
    v = np.vstack([np.column_stack([p + q * k, armz(p[:, 1] + q[:, 1] * k) + h]) for h, k in rings])
    n, a = len(p), np.arange(len(p))
    b, c = np.roll(a, -1), m3.triangulate([p])
    return solid(v, np.vstack([c[:, ::-1], c + n * (len(rings) - 1)] + [np.vstack([np.column_stack([a, b, b + n]), np.column_stack([a, b + n, a + n])]) + n * i for i in range(len(rings) - 1)]))


arm = slab(plan, .014, [(-.0115, .0040), (-.0075, 0), (.0075, 0), (.0115, .0040)])
arm -= slab([(q[0], q[1]) for q in off(outline(plan, .014), -.0085).to_polygons()[0]], .005, [(-.0140, -.0010), (-.0060, .0030), (-.0045, .0045)])      # hollow from below
arm += U(cyl(AF - V(.0260, 0, 0), AF + V(.0260, 0, 0), .0262, n=36), turn([(0, .2350), (.0370, .2350), (.0385, .2365), (.0385, .2635), (.0370, .2650), (0, .2650)], (AR[0], AR[1], 0), n=40))
arm -= U(cyl(AF - V(.0265, 0, 0), AF + V(.0265, 0, 0), .0215, n=30), [cyl(AF + V(s * .0265, 0, 0), AF + V(s * .0650, 0, 0), .0225, n=30) for s in q2], cyl((*AR[:2], .20), (*AR[:2], .30), .0330, n=36))
AU = V(0, .5, .8660)                                                                        # the front bushing's two bolts go in from above, leaning outward (ACRM033V2 26-13)
tilt_ = rot('x', -30)
abolt = [AF + V(s * .0470, 0, 0) for s in q2]
ashaft = U([M.batch_hull([rbox(q, (.0300, .0260, .0280), .0040, 6, R=tilt_), cyl(AF + V(np.sign(q[0] - AF[0]) * .0270, 0, 0), AF + V(np.sign(q[0] - AF[0]) * .0290, 0, 0), .0150, n=24)]) for q in abolt], cyl(AF - V(.040, 0, 0), AF + V(.040, 0, 0), .0110, n=24)) - U([cyl(q - AU * .05, q + AU * .05, .0066, n=18) for q in abolt])
bjb = [(-.0220, BJ[1] - .0440), (.0220, BJ[1] - .0400), (.0040, BJ[1] - .0880)]                 # two studs of the plate, and the bolt further in
lug_ = lambda q, r: cyl((*q, ARM_T), (*q, ARM_T + .0085), r, n=24)
bjp = U(M.batch_hull([lug_(bjb[0], .0130), lug_(bjb[1], .0130), lug_((0, BJ[1]), .0205)]), M.batch_hull([lug_(bjb[0], .0115), lug_(bjb[1], .0115), lug_(bjb[2], .0130)]))
seat_ = U(M.batch_hull([cyl((*q, ARM_T), (*q, ARM_T + .04), .0150, n=24) for q in bjb]), box((0, .7000, ARM_T + .02), (.1200, .0800, .04)))
arm -= U(seat_, cyl((*BJ[:2], .15), (*BJ[:2], .30), .0350, n=40), M.batch_hull([box((0, y, (z + .15) / 2), (.2000, .0004, z - .15)) for y, z in ((.5600, ARM_T - .0210), (.6040, ARM_T - .0075), (.7600, ARM_T - .0075))]),      # flat seat, notch round the housing, a thin tip that the nuts can reach
         [cyl((*q, .15), (*q, .30), .0062, n=18) for q in bjb])
bjp -= cyl((*bjb[2], .2), (*bjb[2], .3), .0052, n=18)
bjs_ = U([U(cyl((*q, ARM_T + .0095), (*q, ARM_T - .0230), .0055, .0055, 18), cyl((*q, ARM_T + .0085), (*q, ARM_T + .0100), .0085, n=18)) for q in bjb[:2]])      # pressed in from above
LR('lca', 'Lower control arm', S_, [
    (arm, 'dark_steel'),
    (U(ashaft, tube((*AR[:2], .2260), (*AR[:2], .2700), .0130, .0065, 24)), 'steel'),
    (U(cyl(AF - V(.0268, 0, 0), AF + V(.0268, 0, 0), .0216, n=30) - cyl(AF - V(.1, 0, 0), AF + V(.1, 0, 0), .0109, n=20),
       cyl((*AR[:2], .2370), (*AR[:2], .2630), .0331, n=36) - cyl((*AR[:2], .2), (*AR[:2], .3), .0128, n=20) - U([rev([(.0200, -.02), (.0275, -.02), (.0275, .02), (.0200, .02)], AR, n=20) ^ box(AR + V(0, q * .03, 0), (.036, .04, .1)) for q in q2])), 'rubber')],
   ex=(.0, .40, -.10), src='der', fn='Locates the bottom of the wheel. The ball joint is bolted onto its outer end.', note='After Toyota’s own drawing (48068-08010), which has no scale; the box it ships in and the van’s own frame drawing give the size to about 5 percent. Bolts and torques are from Toyota’s sheet for the 2001 Sienna: two bolts at the front and one at the rear with 206 N·m, a bolt and two nuts at the ball joint with 127. The notched tip follows that sheet.',
   seats={0: [(x, y, ARM_T - .0075) for x, y in bjb[:2]], 1: [(*bjb[2], ARM_T - .0075)], 2: [q + AU * .0140 for q in abolt], 3: [(*AR[:2], .2211)]})
for k_, s_ in (('lca_r', 1), ('lca_l', -1)):
    PARTS[k_]['ways'] = [V(0, 0, -1), V(0, 0, -1), V(0, s_ * AU[1], AU[2]), V(0, 0, -1)]
LR('ball_joint', 'Lower ball joint', S_, [
    (U(bjp, bjs_, turn([(0, -.0215), (.0120, -.0215), (.0130, -.0230), (.0170, -.0230), (.0205, -.0200), (.0205, .0065), (.0185, .0090), (0, .0090)], BJ, n=32)), 'dark_steel'),
    (U(turn([(0, .004), (.0092, .0160), (.0064, .0390), (.0050, .0400), (.0050, .0520), (0, .0520)], BJ, n=18), cyl(BJ + V(0, 0, .0390), BJ + V(0, 0, .0490), .0105, n=6) - U([box(BJ + V(0, 0, .0480), (.03, .0024, .006), rot('z', a)) for a in (0, 60, 120)]), cyl(BJ + V(-.0135, 0, .0465), BJ + V(.0135, 0, .0465), .0011, n=8)), 'steel'),
    (ruff(BJ + V(0, 0, .0090), BJ + V(0, 0, .0145), .0175, .0110, 2, 18, .08), 'rubber')],
   ex=(.0, .34, -.24), src='est', fn='Lets the knuckle turn and tilt on the lower arm.', note='A part of its own, as in Toyota’s sheet for the 2001 Sienna: its plate lies on top of the arm, two studs point down through it, and two nuts and a bolt hold it from below (127 N·m), a stud into the knuckle with a castle nut (123 N·m) and a cotter pin that has to be new. Size estimated.', seats={0: [BJ + V(0, 0, .0490)]})
# wheel speed sensor: its tip looks at the toothed ring on the axle; the cable goes up with the brake hose, is clamped to strut and body, and ends in a plug on the inner fender
_w = lambda q: V(0, TH, WZ) + V(*q)
SEN = [_w((.0730, -.0790, .040)), _w((.0830, -.0800, .042)), _w((.0905, -.0880, .060)), _w((.0850, -.1080, .100)), ax(.075) + V(.0560, .0020, 0), ax(.092) + V(.0780, -.0060, 0), ax(.165) + V(.0560, -.0120, 0), V(.0980, .5920, .6360), V(.1080, .5700, .6560), V(.1120, .5560, .6620)]
spl = plug(SEN[-1], (.35, -.90, .25), (0, 0, 1), .016, .014, .022)
clampS = lambda p, d: turn([(.0026, -.0050), (.0062, -.0050), (.0062, .0050), (.0026, .0050)], p, d, 16)
sbr = U(box(ax(.165) + V(.0400, -.0040, 0), (.0300, .0160, .0022)), clampS(ax(.165) + V(.0560, -.0120, 0), d)) - cyl(ax(.165) + V(.0360, -.0040, -.01), ax(.165) + V(.0360, -.0040, .01), .0040, n=12)
LR('abs_sensor', 'Wheel speed sensor, front', B_, [(absr[0][0].translate(list(V(0, TH, WZ))), 'plastic'), (pipe(SEN, .0027, 10, 5), 'loom'), (U(sbr, clampS(SEN[-3], (SEN[-2] - SEN[-4]) / np.linalg.norm(SEN[-2] - SEN[-4]))), 'dark_steel'), (spl[0], 'plastic')],
   ex=(.16, .30, .16), src='est', fn='Counts the teeth of a ring on the axle, so the anti-lock computer knows how fast the wheel turns.', note='After Toyota’s sheets for the 2000 and 2001 Sienna: one bolt on the knuckle (7.8 N·m), the cable clamped to the strut and to the body, a plug behind the fender liner. The course of the cable is estimated.', seats={0: [_w((.0560, -.0950, .040))], 1: [ax(.165) + V(.0360, -.0040, .0011)], 2: [SEN[-1] + V(.0070, -.0160, .0040)]})
# stabilizer bar: forged eyes at the ends, split bushings under pressed brackets on the subframe
LK0, LK1, SBZ, SBX, SBY = V(.0520, .5110, .330), V(.0580, .6284, .560), .2865, .3380, .1600
EY = LK0[1] + .0135                                                                         # the bar ends here: 42 in from end to end and 12 deep, as much as its shipping box takes
bar = pipe([(.068, EY, .326), (.170, EY - .001, .306), (.285, EY - .018, .2985), (.3340, EY - .075, .2975), (SBX, .390, .2975), (SBX, 0, .2975), (SBX, -.390, .2975), (.3340, -EY + .075, .2975), (.285, -EY + .018, .2985), (.170, -EY + .001, .306), (.068, -EY, .326)], .0105, 14, 5)
eye = M.batch_hull([cyl((LK0[0], EY - .004, .330), (LK0[0], EY + .004, .330), .0140, n=22), rbox((.0730, EY, .3250), (.0120, .0120, .0180), .004, 6)]) - cyl((LK0[0], EY - .02, .330), (LK0[0], EY + .02, .330), .0052, n=14)
dee = lambda r: [(SBX + r * math.cos(a), .2970 + r * math.sin(a)) for a in np.linspace(math.pi, 0, 10)] + [(SBX + r, SBZ), (SBX - r, SBZ)]
SBF = SBZ                                                                           # top of the shelf its brackets stand on
strap = U(ext(dee(.0200), SBY - .0170, SBY + .0170, 'xz') - ext(dee(.0177), SBY - .02, SBY + .02, 'xz'), [box((SBX + q * .0325, SBY, SBF + .0013), (.0270, .0340, .0026)) - cyl((SBX + q * .0345, SBY, .2), (SBX + q * .0345, SBY, .4), .0039, n=12) for q in q2])
P('stab_bar', 'Front stabilizer bar', S_, [(U(bar, both(eye)), 'dark_steel'), (both(strap), 'steel'), (both(ext(dee(.0178), SBY - .0210, SBY + .0210, 'xz') - cyl((SBX, SBY - .03, .2975), (SBX, SBY + .03, .2975), .0104, n=24)), 'rubber')], ex=(.60, 0, -.10), fn='Spring steel bar that resists body roll in corners.', note='It ships in a box of 42.5 x 11.9 x 4.9 inches, so it is some 42 inches from end to end at most. Where it is clamped to the frame is estimated.',
  seats={0: [(SBX + q * .0345, s * SBY, SBF + .0026) for s in q2 for q in q2]})
cup = lambda p: turn([(0, -.0090), (.0100, -.0090), (.0135, -.0060), (.0135, .0030), (.0115, .0050), (0, .0050)], p, Y, 14)
stud = lambda p, a, b: cyl(p, p + V(0, b, 0), .0050, n=10) + cyl(p + V(0, a, 0), p + V(0, a + .0025, 0), .0085, n=6)
LR('stab_link', 'Stabilizer link', S_, [(U(cyl(LK0 + (LK1 - LK0) * .04, LK1 - (LK1 - LK0) * .04, .0052, n=10), cup(LK0), cup(LK1), stud(LK0, .0070, .0290), stud(LK1, .0155, .0320)), 'steel'), (U(ruff(LK0 + V(0, .0045, 0), LK0 + V(0, .0078, 0), .0112, .0080, 1, 14, .1), ruff(LK1 + V(0, .0045, 0), LK1 + V(0, .0160, 0), .0112, .0065, 2, 14, .15)), 'rubber')],
   ex=(.42, .46, .10), fn='Connects the stabilizer bar to the strut.', seats={0: [(LK1[0], .6500, LK1[2]), (LK0[0], EY + .0040, LK0[2])]})
# ---- steering ---------------------------------------------------------------------------------------------------
RK = V(.215, 0, .345)                                                                        # the rack slides along y through this point
rack = U(turn([(0, -.432), (.0225, -.432), (.0225, -.424), (.0240, -.422), (.0240, -.400), (.0225, -.396), (.0215, -.372), (.0215, -.180), (.0235, -.176), (.0235, -.006), (.0285, 0), (.0285, .014), (.0265, .018), (.0265, .232), (.0285, .236), (.0285, .246), (.0230, .252), (.0230, .432), (0, .432)], RK, Y, 22),
         M.batch_hull([cyl(T0 - tower * .026, T0 + tower * .024, .0265, n=24), cyl(RK + V(0, T0[1] - .034, 0), RK + V(0, T0[1] + .034, 0), .0235, n=20)]), M.batch_hull([cyl((.2060, T0[1], .3860), (.2060, T0[1], .3965), .0100, n=20), cyl(T0 + tower * .044, T0 + tower * .060, .0120, n=18)]), turn([(0, .02), (.0260, .02), (.0260, .036), (.0300, .037), (.0300, .044), (.0215, .045), (.0205, .066), (0, .066)], T0, tower, 18),
         [cyl(T0 + tower * .037 + frame(tower) @ V(q * .031, 0, 0), T0 + tower * .044 + frame(tower) @ V(q * .031, 0, 0), .0085, n=14) for q in q2],
         [M.batch_hull([cyl((.1950, y, REZ), (.2350, y, REZ), .0185, n=30), cyl((.2150, y - .0150, .345), (.2150, y + .0150, .345), .0235, n=26)]) for y in REY])
rack -= U([cyl((.18, y, REZ), (.25, y, REZ), .0140, n=26) for y in REY])
rsl = U([cyl((.1905, y, REZ), (.2395, y, REZ), .0095, n=22) - cyl((.18, y, REZ), (.25, y, REZ), .0066, n=18) for y in REY])          # steel sleeves in its two rubber eyes
ports = [(.215, .008, .3715), (.215, .241, .3715)]                                            # the two turn-pressure tubes run from the valve housing to the cylinder's ends
vports = [T0 + tower * z + V(.0185, .0060, 0) for z in (.050, .061)]
tubes = U([pipe([v, v + V(.009, .012, .001), (.2520, T0[1] + .044 + .014 * i, .400 - .008 * i), (.226, -.12, .391 - .008 * i), (.222, w[1] - .05, .389 - .005 * i), (.216, w[1] - .008, .388), V(*w)], .0036, 5, 3) for i, (v, w) in enumerate(zip(vports, ports))], [cyl(V(*w) - V(0, 0, .002), V(*w) + V(0, 0, .009), .0080, n=6) for w in ports], [cyl(v, v + V(.0080, .0080, .0012), .0072, n=6) for v in vports])
P('steering_rack', 'Steering rack', S_, [(rack.simplify(.0005), 'alu_rough'), (U(tubes, rsl, turn([(0, .060), (.0120, .060), (.0120, .068), (.0085, .068), (.0085, .072), (0, .072)], T0, tower, 16), place(star(.0070, .0082, 9, 0, .024), T0 + tower * .070, frame(tower) @ rot('x', 90)), cyl((.196, T0[1], .345), (.1755, T0[1], .345), .0170, n=16), cyl((.177, T0[1], .345), (.1690, T0[1], .345), .0130, n=6)), 'steel'),
                                         (U([cyl((.1940, y, REZ), (.2360, y, REZ), .0142, n=26) - cyl((.18, y, REZ), (.25, y, REZ), .0094, n=22) for y in REY]), 'rubber')], ex=(.50, 0, .12), fn='A pinion on the steering shaft slides this toothed bar left or right, with hydraulic assist.',
  note='Two long bolts through pairs of upright ears on the frame carry it, as Toyota draws them for this van (51100-07010) and for the Camry (ACRM033V2 26-3). Its place front to back is limited by the differential.', seats={0: [(.2434, y, REZ) for y in REY]})
# tie rod: the bellows covers the inner joint; threaded rod, jam nut and forged outer end with its ball stud pointing down through the knuckle's arm
TE, TI = V(.138, TH - .092, .352), V(.215, .520, .345)
tu = (TE - TI) / np.linalg.norm(TE - TI)
bw = [(.215, .425, .345), (.215, .545, .345)]
tboot = ruff(*bw, .0272, .0120, 6, 14, .17) - turn([(0, -.001), (.0232, -.001), (.0232, .0080), (.0205, .0100), (.0205, .0200), (0, .0200)], bw[0], Y, 18)
tend = U(cyl(TE - tu * .056, TE - tu * .010, .0100, .0088, 14), turn([(0, -.0110), (.0150, -.0110), (.0165, -.0085), (.0165, .0020), (.0150, .0080), (.0115, .0108), (.0115, .0125), (0, .0125)], TE, n=16), turn([(0, -.0490), (.0050, -.0490), (.0055, -.0480), (.0055, -.0365), (.0062, -.0360), (.0070, -.0180), (.0070, -.0100), (0, -.0100)], TE, n=12),
         cyl(TI - tu * .010, TE - tu * .040, .0070, n=12), cyl(TE - tu * .068, TE - tu * .0565, .0112, n=6), cyl(TE - tu * .098, TE - tu * .086, .0082, n=6), cyl((.215, .426, .345), (.215, .4470, .345), .0150, n=6), cyl((.215, .4300, .345), (.215, .4340, .345), .0287, n=16) - cyl((.215, .42, .345), (.215, .44, .345), .0270, n=12), cyl((.215, .5390, .345), (.215, .5430, .345), .0142, n=16))
LR('tie_rod', 'Tie rod and boot', S_, [(U(tboot, ruff(TE - V(0, 0, .0105), TE - V(0, 0, .0185), .0150, .0085, 1, 14, .08)), 'rubber'), (tend, 'steel')], ex=(.38, .36, .06), fn='Pushes and pulls the knuckle to steer the wheel.',
   seats={0: [TE - V(0, 0, .0360)], 1: [TE - tu * .030 - V(0, 0, .0094)], 2: [(.215, .4320, .345 - .0287), (.215, .5410, .345 - .0142)]})
# front subframe: welded box-section cradle with a seam flange, body mounts at four corners, pads for the engine mounts, posts for the rack
beam = lambda *n: [M.batch_hull([rbox(c, s, .009, 6) for c, s in q]) for q in zip(n[:-1], n[1:])]
fr0, rr0, h_ = .272 + SINK, .26175, .0495                                                   # front and rear cross member. The front one and the side rails go up and down with the engine, the rear one carries the steering rack and stays
PADZ = .25865 + SINK                                                                                 # top of the sheet the mount on the gearbox side stands on


def rail_side(pad=(), pocket=(), nuts=(), low_=False):
    """One side of the cradle, drawn for the right: from the front corner back past the gearbox or the crankshaft's pulley, a step in to make room for the lower arm's front bushing, then to the rear corner, which stands two thirds as far out as the front one. The pad's nuts sit in a pocket that is open below. low_: beside the gearbox's oil pan the rail dips under it."""
    fz0, lz = .2362 + SINK, -.188 if low_ else -.112
    a = U(beam(((FB[0], 0, fr0), (.072, .06, .054)), ((FB[0], FB[1] - .015, fr0), (.074, .085, .054))), beam(((FB[0], FB[1] - .015, fr0), (.074, .085, .054)), ((-.400, .4790, .259 + SINK), (.060, .054, .050)), ((lz, .4745, fz0), (.030, .051, .045))),
          beam(*([((-.140, .4745, fz0), (.030, .051, .045)), ((-.045, .4620, fz0), (.060, .050, .045)), ((-.012, .4270, .1950), (.046, .046, .040)), ((.050, .4000, .2130), (.050, .048, .044))] if low_ else [((-.112, .4745, fz0), (.030, .051, .045)), ((-.054, .4320, fz0), (.046, .050, .045)), ((.002, .4000, .2400), (.046, .048, .045))]), ((.135, .3950, .2450), (.060, .050, .046)), ((.222, .3420, .2590), (.066, .050, h_)), ((RB_[0], RB_[1], rr0), (.070, .075, h_))),
          beam(((.265, 0, rr0), (.130, .06, h_)), ((.265, .140, rr0), (.130, .06, h_)), ((.250, .215, rr0), (.146, .080, h_)), ((.250, .280, rr0), (.146, .080, h_)), ((.258, .325, rr0), (.080, .060, h_))), ext(outline(pad, .007), .2137 + SINK, PADZ, 'xy') if pad else M(),
          M.batch_hull([rbox((.250, .330, .2570), (.070, .050, .036), .006, 6), cyl((*RB_[:2], .2480), (*RB_[:2], .2800), .0240, n=24)]),
          M.batch_hull([box((.3200, SBY, SBF - .0110), (.0200, .0800, .0180)), box((SBX + .0020, SBY, SBF - .0025), (.0840, .0460, .0050))]) - U([cyl((SBX + q * .0345, SBY, .2), (SBX + q * .0345, SBY, .4), .0039, n=12) for q in q2]))
    # two plates that take the lower arm's rear bushing between them, bolt from below
    a += U([M.batch_hull([box((RB_[0] - .004, RB_[1] + .030, z), (.074, .020, .0045)), cyl((*AR[:2], z - .00225), (*AR[:2], z + .00225), .0275, n=32)]) for z in (.27260, .22340)], box((RB_[0] - .012, RB_[1] + .0260, .2310), (.052, .012, .0180))) - cyl((*AR[:2], .2), (*AR[:2], .3), .0066, n=20)
    # slanted seats for the two bolts of its front bushing
    a += U([M.batch_hull([rbox(q - AU * .0180, (.0320, .0320, .0060), .0020, 6, R=tilt_), box((q[0], .4180, .2140 if low_ else .2490), (.0320, .0120, .0160))]) for q in abolt], [cyl(q - AU * .0300, q - AU * .0190, .0105, n=6) for q in abolt]) - U([cyl(q - AU * .05, q, .0066, n=18) for q in abolt])
    x0, x1, x2 = FB[0] - .0365, FB[0] + .0355, .1995
    rim = [(x0, -.001), (x0, FB[1] + .0240), (FB[0] + .035, FB[1] + .0250), (-.400, .5060), (-.130, .4995)] + ([p for p in pad if p[1] > .43] or [(-.105, .4995), (-.050, .4570)]) + ([(-.0300, .4820), (.0040, .4480), (.0500, .4250)] if low_ else [(-.0050, .4250)]) + [(.1400, .4210), (.2200, .3700), (RB_[0] + .035, .3550), (.3290, .3300), (.3290, -.001)]
    hole = [(x1, -.001), (x2, -.001), (x2, .1500), (.1765, .1900), (.1765, .2700), (.1700, .3300), (.1150, .3690), (.0500, .3750), (.0040, .3750 if not low_ else .3920), (-.0600, .4050 if not low_ else .4360), (-.130, .4495), (-.400, .4515), (-.455, .4430), (x1, .4300)]
    lip = (off(outline(rim) - outline(hole), .0060).extrude(.0035)).refine_to_length(.16).warp_batch(lambda p: np.column_stack([p[:, 0], p[:, 1], p[:, 2] + np.interp(p[:, 0], [-.545, -.40, -.112, .002, .135, .23], [.262 + SINK, .249 + SINK, .231 + SINK, .2350, .2400, .252])]))
    a += lip.trim_by_plane((0, 1, 0), 0.) - (box((.0100, .400, .22), (.200, .130, .10)) if low_ else M())
    return a - U(ext(outline(pocket, .005) if pad else CS(), .1, PADZ - .0029, 'xy'), [cyl((x, y, .2), (x, y, .3), .0066, n=20) for x, y in nuts], [cyl((x, y, .2), (x, y, PADZ - .0029), .0140, n=28) for x, y in nuts])


PAD_L = [(-.183, .4600), (-.176, .4530), (-.052, .4530), (-.045, .4600), (-.045, .5180), (-.052, .5235), (-.176, .5235), (-.183, .5180)]      # it steps back under the end of the gearbox
POCK_L = [(x + (.004 if x < -.1 else -.004), y + (.004 if y < .49 else -.004)) for x, y in PAD_L]
sfr = rail_side(), mirror(rail_side(PAD_L, POCK_L, [(x, -y) for x, y in (LMC + q for q in LEG)], True))
ears_r = U([M.batch_hull([box((x, y, .2830), (.0036, .0620, .0060)), cyl((x - .0018, y, REZ), (x + .0018, y, REZ), .0190, n=28)]) - cyl((x - .01, y, REZ), (x + .01, y, REZ), .0064, n=18) for y in REY for x in (.1884, .2416)])      # the upright ears that carry the steering rack
sf = U(sfr, ears_r, rbox((.1565, RMY, .2510), (.123, .128, .022), .005, 6),
       both(U([turn([(.0278, -.0100), (.0480, -.0100), (.0480, .0030), (.0440, .0100), (.0380, .0130), (.0278, .0130)], (x, y, z), n=40) for x, y, z in ((*FB[:2], fr0 + .0270), (*RB_[:2], .2800))])),      # raised round bosses at the four corners
       [box((-.5735, FMC[1] + q * .105, fr0 + .044), (.0036, .040, .050)) for q in q2], [box((-.5570, FMC[1] + q * .105, fr0 + .0285), (.0360, .040, .0036)) for q in q2])      # two small angles beside the front mount, as in Toyota's picture
ovals = [M.batch_hull([cyl((x, y + w, .1), (x, y + w, .4), r, n=10), cyl((x, y - w, .1), (x, y - w, .4), r, n=10)]) for x, y, w, r in ((-.545, 0, .030, .014), (-.545, .200, .030, .014), (-.545, -.200, .030, .014), (.265, .150, .035, .018), (.265, -.150, .035, .018))]
ovals += [cyl((x, s * y, .1), (x, s * y, .4), .0100, n=10) for s in q2 for x, y in ((-.470, .4595), (-.260, .4745), (.090, .3975))]
sf -= U(ovals, [cyl((-.5420, FMC[1] + q * .064, fr0 + .008), (-.5420, FMC[1] + q * .064, fr0 + .05), .0042, n=14) for q in q2], [cyl((.163, RMY + q * .044, .2300), (.163, RMY + q * .044, .28), .0052, n=14) for q in q2], [cyl((d0[0], DY + q * .0375, fr0 + .008), (d0[0], DY + q * .0375, fr0 + .05), .0042, n=14) for q in q2])
bm = [(*FB[:2], .2450 + SINK), (*RB_[:2], .2480)]
sleeve = lambda p, h: (turn([(0, -.0030), (.0220, -.0030), (.0220, 0), (.0120, 0), (.0120, h - .0030), (.0260, h - .0030), (.0260, h), (0, h)], p, n=12))
P('subframe', 'Front subframe', S_, [(sf.simplify(.0002), 'dark_steel'), (both(U([sleeve(p, .4115 - p[2]) for p in bm])), 'steel'), (both(U([turn([(.0115, a), (.0250, a), (.0275, a + .012), (.0275, a + .035), (.0240, a + .046), (.0115, a + .046)], p, n=12) for p, a in zip(bm, (.0530, .0310))])), 'rubber')], ex=(-.10, 0, -.13), fn='Cradle that carries the engine mounts, steering rack and control arms.', note='After Toyota’s own drawing of this van’s frame (51100-07010): the rear corners stand two thirds as far apart as the front ones, two plates behind each hold the lower arm’s rear bushing, and two pairs of upright ears carry the steering rack. The drawing has no scale. The box it ships in, the lower arm and the gearbox give its size to about 5 percent. The pad of the rear engine mount still stands on the wrong half.',
  seats={0: [(x, s * y, z - .0030) for s in q2 for x, y, z in bm] + [(.3050, s * .2280, rr0 - h_ / 2) for s in q2], 1: [(.090, .3975, .2200)]})

# drive axles: outer CV joint and splined stub share the wheel's axis; three-lobed inner joint; pleated boots with bands
three = lambda c, r, d: CS.batch_boolean([CS.circle(c, 40)] + [CS.circle(r, 20).translate([d * math.cos(a), d * math.sin(a)]) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)], m3.OpType.Add)
lobes, track = three(.0288, .0120, .0245), three(.0225, .0088, .0245)                          # inner joint: housing outline, and the three tracks its rollers run in
along = lambda cs, a, b: ext(cs, a, b, 'xz').translate([DX, 0, DZ])
inner = lambda y0, y1: U(turn([(0, y0), (.0215, y0), (.0310, y0 + .0060), (.0310, y0 + .0090), (0, y0 + .0090)], (DX, 0, DZ), Y, 40), along(lobes, y0 + .0050, y1)) - along(track, y0 + .0110, y1 + .01)
tripod = lambda y: U(cyl((DX, y - .0100, DZ), (DX, y + .0100, DZ), .0160, n=28), [place(M.sphere(.0085, 20) ^ box((0, 0, 0), (.0110, .03, .03)), V(DX + .0245 * math.cos(a), y, DZ + .0245 * math.sin(a)), rot('y', -math.degrees(a))) + cyl((DX, y, DZ), (DX + .0280 * math.cos(a), y, DZ + .0280 * math.sin(a)), .0055, n=14) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)])
# Toyota sets the length of a shaft from its inner tip to the shoulder of the outer joint, with the inner joint at its standard place (ACRM033V2 30-2): 586.0 left, 881.6 right, both within 2 mm.
# Here: tips 159.0 and 137.0 from the middle of the van, a hair short of the cross pin of the differential, shoulders at 744
TIP = {'l': .1590, 'r': .1370}
for sd_, s, ye, yt in (('r', 1, .3062, .2725), ('l', -1, .3720, .3380)):                      # mouth of the inner joint's housing, middle of its three rollers
    yb = TH - .115
    on = lambda y: V(*(V(DX, y, DZ) + (V(0, y, WZ) - V(DX, y, DZ)) * (y - yt) / (yb - yt)))      # point on the shaft between the two joints
    cv = U(cyl(on(yt - .0100), on(yb), .0125, n=24), tripod(yt), [cyl(on(y) if r < .03 else (0, y, WZ), on(y + w) if r < .03 else (0, y + w, WZ), r, n=32) for y, w, r in ((yt + .1005, .0060, .0182), (yb - .034, .0070, .0428), (yb - .108, .0060, .0182))], cyl((DX, ye - .0085, DZ), (DX, ye - .0015, DZ), .0388, n=48) - cyl((DX, ye - .1, DZ), (DX, ye + .1, DZ), .0380, n=48),
           turn([(0, -.1420), (.0405, -.1420), (.0425, -.1400), (.0425, -.1000), (.0400, -.0930), (.0350, -.0860), (.0335, -.0640), (.0290, -.0600), (.0139, -.0600), (.0139, -.0560), (.0125, -.0560), (.0125, .0020), (.0117, .0030), (.0117, .0245), (.0105, .0260), (0, .0260)], (0, TH, WZ), Y, 40), star(.0126, .0139, 30, -.0570, .0010).translate([0, TH, WZ]))
    cv -= cyl((-.02, TH + .0205, WZ), (.02, TH + .0205, WZ), .0016, n=12)
    lb_ = yt + .1080 - ye                                                                       # the inner boot, from the housing's mouth to its seat on the shaft
    boot = ruff((DX, ye + .0016, DZ), on(yt + .1080), .0350, .0150, 5, 28, .10) - turn([(0, -.001), (.0318, -.001), (.0318, .0040), (.0125, lb_ - .0080), (0, lb_ - .0080)], (DX, ye, DZ), Y, 28) + (cyl((DX, ye - .0100, DZ), (DX, ye + .0030, DZ), .0380, n=48) - along(off(lobes, .00015), ye - .02, ye + .0003) - cyl((DX, ye, DZ), (DX, ye + .01, DZ), .0318, n=48))
    g = [(cv, 'steel'), (U(boot, ruff((0, yb - .026, WZ), on(yb - .110), .0385, .0150, 5, 28, .09)), 'rubber')]
    if s < 0:                                                                                 # the left joint's housing and its splined stub are one piece and stay on this shaft
        g[0] = (U(cv, inner(.2900, ye), turn([(0, TIP['l']), (.0125, TIP['l']), (.0134, TIP['l'] + .0012), (.0134, .2000), (.0145, .2015), (.0145, .2565), (.0250, .2612), (.0250, .2850), (.0215, .2860), (.0215, .2920), (0, .2920)], (DX, 0, DZ), Y, 48), star(.0134, .0150, 24, .1620, .1985).translate([DX, 0, DZ]),
                    turn([(.0240, .2850), (.0340, .2850), (.0365, .2830), (.0375, .2830), (.0355, .2866), (.0240, .2866)], (DX, 0, DZ), Y, 40)), 'steel')
    P(f'axle_{sd_}', f'CV axle, {"right" if s > 0 else "left"}', 'Transmission', [(m if s > 0 else mirror(m), t) for m, t in g], ex=(.0, .62 * s, -.12), tag='spin', src='pub', fn='Joints at both ends pass power to a wheel that is steering and bouncing at the same time.',
      note='Drawn to Toyota’s standard length, ' + ('881.6 mm together with the intermediate shaft' if s > 0 else '586.0 mm') + ' from the inner tip to the shoulder at the hub, within 2 mm (ACRM033V2 30-2, for the Camry; shops list the same lengths for this van). Three rollers in the inner joint, six balls in the outer one; their sizes are estimated.' + ('' if s > 0 else ' The seal at the gearbox runs on 50 mm: read from sellers’ lists, not from Toyota.'), seats={0: [(0, s * (TH + NUT), WZ)]})
# the right joint's housing and the long stub are one forging (RM915E 30-10). A ball bearing in shaft_bracket (gearbox.py) carries it beside the engine
race = lambda *g: U([turn(q, (DX, 0, DZ), Y, 48) for q in g])
P('inter_shaft', 'Intermediate shaft', 'Transmission', [
    (U(turn([(0, -TIP['r']), (.0125, -TIP['r']), (.0134, -TIP['r'] + .0012), (.0134, -.0980), (.0145, -.0965), (.0145, -.0600), (.0200, -.0530), (.0200, -.0290), (.0135, -.0180), (.0135, .1800), (.0200, .1870), (.0200, .2010), (.0203, .2015), (.0203, .2032), (.0225, .2032), (.0225, .2044), (.0203, .2044), (.0203, .2200), (.0240, .2204), (.0240, .2262), (0, .2262)], (DX, 0, DZ), Y, 48), star(.0134, .0150, 24, -.1340, -.0985).translate([DX, 0, DZ]), inner(.2252, .3062),
       turn([(.0190, -.0300), (.0290, -.0300), (.0315, -.0320), (.0325, -.0320), (.0305, -.0284), (.0190, -.0284)], (DX, 0, DZ), Y, 40), turn([(.0190, .1965), (.0300, .1965), (.0310, .1980), (.0310, .1995), (.0300, .1985), (.0190, .1985)], (DX, 0, DZ), Y, 40),
       race([(.0202, .2046), (.0250, .2046), (.0250, .2198), (.0202, .2198)], [(.0312, .2046), (.0359, .2046), (.0359, .2198), (.0312, .2198)])), 'steel'), (race([(.0248, .2052), (.0314, .2052), (.0314, .2192), (.0248, .2192)]), 'rubber')],
  ex=(.15, .34, -.20), tag='spin', fn='Extends the right output past the engine so both axles are nearly equal in length.', note='Ends where Toyota’s standard length of the right shaft puts it (ACRM033V2 30-2). The seal at the gearbox runs on 40 mm: read from sellers’ lists, not from Toyota. Bearing size estimated. Its bolt (32 N·m, always a new one) and the snap ring sit in the bearing bracket.', seats={0: [(DX, .2390 + SLIP, DZ - .0480)], 1: [(DX, .2477 + SLIP, DZ + .0360)]})
PARTS['inter_shaft']['ways'] = [V(0, 0, -1), V(0, 1, 0), V(0, 0, -1)]

# open-bottomed pressed beam with a torsion bar inside, round trailing arms, spring pans and hub plates; swings on two big front bushings. Shape after Toyota's drawing of 42110-08010
SH0, SH1, PV = V(3.000, .600, .300), V(2.962, .600, .7230), V(2.42, .620, .335)              # the shock's eye, the sheet its stem goes through, and the beam pivot
hat = outline([(2.545, .290), (2.560, .354), (2.576, .375), (2.624, .375), (2.640, .354), (2.655, .290)])
hat = hat.offset(-.010, m3.JoinType.Round, 2., 12).offset(.010, m3.JoinType.Round, 2., 12)
beam_ = ext(hat - off(hat, -.0055) - outline([(2.5, .20), (2.7, .20), (2.7, .298), (2.5, .298)]) - outline([(2.5535, .28), (2.6465, .28), (2.6465, .312), (2.5535, .312)]), -.590, .590, 'xz')
arc_ = [((2.440, .6170, .3345), .0270), ((2.530, .6090, .3380), .0320), ((2.640, .6050, .3400), .0370), ((2.760, .6180, .3400), .0400), ((2.850, .6480 + HO * .7, .3380), .0410), ((2.892, .6740 + HO, .3360), .0410)]      # the arm's middle line and its radius there
ball = lambda c, r: place(M.sphere(r, 28), V(*c), np.eye(3))
arm_ = U([M.batch_hull([ball(*a), ball(*b)]) for a, b in zip(arc_[:-1], arc_[1:])]).trim_by_plane((0, -1, 0), -(.6900 + HO))
arm_ += U([M.batch_hull(q) for q in (
    [rbox((2.900, .688 + HO, WZ), (.124, .008, .112), .0030, 6), cyl((2.900, .719 + HO, WZ), (2.900, .722 + HO, WZ), .0500, n=20)], [cyl((2.900 + a * .036, .7200 + HO, WZ + b * .036), (2.900 + a * .036, THR - .0730, WZ + b * .036), .0175, n=10) for a in q2 for b in q2],
    [cyl((2.79, .545, .3180), (2.79, .545, .3465), .046, n=16), rbox((2.79, .600, .330), (.110, .040, .050), .008, 6)],
    [rbox((2.895, .600 + HO / 2, .322), (.045, .110 + HO, .044), .008, 6)], [rbox((2.895, .5608, .322), (.045, .030, .044), .008, 6), cyl((SH0[0], .5475, SH0[2]), (SH0[0], .5760, SH0[2]), .0190, n=14)])])
gus = outline([(2.6300, .590), (2.6300, .470), (2.6600, .456), (2.7700, .470), (2.8500, .510), (2.8600, .590)], .010)
arm_ += U(ext(gus, .3180, .3215, 'xy'), ext(gus - off(gus, -.0035), .3070, .3215, 'xy') ^ box((2.80, .52, .31), (.24, .13, .06)), cyl((2.7052, .6113, .2902), (2.7052, .6113, .3150), .0140, n=16))      # sheet that ties arm, beam and spring seat together, its rear edge turned down; and the boss for the parking brake cable's clip
arm_ += U(cyl(PV - V(0, .035, 0), PV + V(0, .035, 0), .0365, n=24), turn([(0, 0), (.0400, 0), (.0460, .0100), (.0690, .0085), (.0735, .0200), (.0760, .0200), (.0745, .0050), (.0480, -.0020), (.0440, .0140), (.0180, .0160), (0, .0160)], (2.79, .545, .345), n=20), ext([(2.640, .3730), (2.640, .3000), (2.712, .3000)], .5735, .5775, 'xz'))
arm_ -= U(cyl(PV - V(0, .04, 0), PV + V(0, .04, 0), .0315, n=24), cyl((2.900, .60, WZ), (2.900, .82, WZ), .0340, n=24), [cyl((2.900 + a * .0325, .70 + HO, WZ + b * .0325), (2.900 + a * .0325, .76 + HO, WZ + b * .0325), .0050, n=8) for a in q2 for b in q2], cyl((2.79, .545, .3556), (2.79, .545, .3900), .0700, n=20) - cyl((2.79, .545, .3), (2.79, .545, .4), .0470, n=16))
hang = U(box((2.420, .6810, .3688), (.150, .0420, .0036)), M.batch_hull([box((2.420, .6620, .3688), (.100, .0040, .0036)), cyl(PV + V(0, .0400, 0), PV + V(0, .0440, 0), .0200, n=14)])) - U([cyl((2.420 + q * .054, .683, .3), (2.420 + q * .054, .683, .4), .0039, n=10) for q in q2])
P('torsion_beam', 'Rear axle beam', S_, [(U(beam_, both(U(arm_, hang)), cyl((2.60, -.60, .330), (2.60, .60, .330), .011, n=14)), 'dark_steel'),
                                         (both(U(cyl(PV - V(0, .033, 0), PV + V(0, .033, 0), .0316, n=24) - U([ext([(q * x, z) for x, z in sector(.0165, .0255, 48, 5)], .5, .7, 'xz').translate([PV[0], 0, PV[2]]) for q in q2]), turn([(.0475, .0070), (.0660, .0072), (.0660, .0105), (.0475, .0105)], (2.79, .545, .345), n=14))), 'rubber'),
                                         (both(U(cyl(PV - V(0, .039, 0), PV + V(0, .0385, 0), .0110, n=14), cyl(PV + V(0, .04, 0), PV + V(0, .0525, 0), .0098, n=6))), 'steel')],
  ex=(0, 0, .12), fn='One flexible beam links both rear wheels and twists to act as the roll bar.', note='Shape after Toyota’s own drawing of this beam (42110-08010): open beam, round arms, large hub plates. Its proportions agree with this model within about 8 percent: in the drawing the arms are some 40 mm shorter.',
  seats={0: [(2.420 + q * .054, s * .683, .3670) for s in q2 for q in q2]})
LR('spring_r', 'Rear coil spring', S_, [(spring((2.79, .545, .3630), (2.79, .545, .6021), .0585, .00734, 7.3), 'dark_steel')], ex=(-.10, .16, .34), src='pub', fn='Carries the rear corner of the van and its cargo.', note='As a maker of spare parts lists it (Moog 81407): wire 14.68 mm, 131.6 mm outside, 341 mm long when free and 254 mm at its rated load, 284 pounds per inch. It stands here at 254 mm. That fits: the empty van puts about 970 pounds on it, and at 254 mm it pushes with 977. The number of turns is worked out from its stiffness.')
sd = (SH1 - SH0) / np.linalg.norm(SH1 - SH0)
eye = lambda p, r=.0185: cyl(p - V(0, .0165, 0), p + V(0, .0165, 0), r, n=16) - cyl(p - V(0, .02, 0), p + V(0, .02, 0), .0145, n=12)
SL_ = float(np.linalg.norm(SH1 - SH0))                                                        # eye to sheet; the published shock is 330 mm long when pushed in and 546 when pulled out
pad_ = lambda a, b, r=.0190: turn([(.0056, a), (r - .0020, a), (r, a + .0020), (r, b - .0020), (r - .0020, b), (.0056, b)], SH0, sd, 28)
LR('shock_r', 'Rear shock absorber', S_, [(U(eye(SH0), turn([(0, .0160), (.0150, .0170), (.0245, .0230), (.0245, .2050), (.0215, .2100), (0, .2100)], SH0, sd, 28), turn([(.0275, .1750), (.0290, .1750), (.0290, SL_ - .0420), (.0240, SL_ - .0340), (0, SL_ - .0320), (0, SL_ - .0350), (.0240, SL_ - .0370), (.0275, SL_ - .0430)], SH0, sd, 28)), 'dark_steel'),
                                          (cyl(SH0 + sd * .20, SH0 + sd * (SL_ - .0330), .0072, n=16), 'chrome'), (U(cyl(SH0 - V(0, .0185, 0), SH0 + V(0, .0185, 0), .0146, n=16) - cyl(SH0 - V(0, .03, 0), SH0 + V(0, .03, 0), .0085, n=12), pad_(SL_ - .0165, SL_ - .0005), pad_(SL_ + .0235, SL_ + .0375)), 'rubber'),
                                          (U(turn([(.0039, -.0230), (.0115, -.0230), (.0115, -.0187), (.0086, -.0187), (.0086, .0187), (.0130, .0187), (.0130, .0230), (.0039, .0230)], SH0, Y, 14), cyl(SH0 + sd * (SL_ - .0340), SH0 + sd * (SL_ + .0545), .0050, n=16), [cyl(SH0 + sd * a, SH0 + sd * (a + .0020), .0205, n=28) for a in (SL_ - .0186, SL_ + .0376)]), 'steel')],
   ex=(.32, .20, .28), src='pub', fn='Damps spring bounce by forcing oil through small valves.', note='As a maker of spare parts lists it (Monroe 37243): an eye below, a threaded stem on top, 330 mm long when pushed in, 546 when pulled out. At this height it stands in the middle of its travel. Where the body holds the stem is estimated.', seats={0: [SH0 + V(0, .0230, 0)], 1: [SH0 + sd * (SL_ + .0396)]})

# ---- brake hydraulics -------------------------------------------------------------------------------------------
ln = lambda *p: pipe(p, .0026, 5, 3)
fnut = lambda p, d: cyl(V(*p), V(*p) + V(*d) * .014, .0062, n=6)                             # flare nut
# the ABS unit (bay.py: AB) takes two lines from the master cylinder and sends four on, all through the six ports on its top; each rises straight out of its port before it bends
port_ = lambda x, y: (.116 + x, -.475 + y, .6672)
up_ = lambda x, y, z=.7000: [port_(x, y), (.116 + x, -.475 + y, .6860), (.116 + x, -.475 + y, z)]
abs_ = [(.070, -.531, .690), (.182, -.425, .690), (.182, -.436, .682), (.182, -.447, .674)]      # where the four come round the unit
bl = U([ln(*up_(x, 0), (.116 + x * 1.6, -.490, .735), (h, -.505, .772), (h, -.501, .785), (h, -.4794, .785)) for x, h in ((.012, .198), (-.012, .148))])
bl += U(ln(*up_(-.012, -.024, .6900), (.096, -.520, .7000), abs_[0], (.050, -.545, .640), (.045, -.550, .600), (.036, -.556, .560), (.020, -.560, .535)), ln(*up_(-.012, .024, .6900), (.116, -.430, .7060), abs_[1], (.196, -.424, .640), (.230, -.415, .585), (.31, -.40, .56), (.315, 0, .60), (.31, .42, .60), (.10, .53, .54), (.020, .560, .535)),
       ln(*up_(.012, .024, .6900), (.146, -.438, .7000), abs_[2], (.194, -.434, .630), (.240, -.410, .575), (.318, -.33, .578), (.322, 0, .588), (.324, .30, .575), (.345, .335, .52), (.50, .30, .385), (1.4, .29, .372), (2.33, .29, .372), (2.44, .394, .376), (2.55, .407, .3950), (2.61, .418, .3965), (2.75, .60, .40), (2.86, .700 + HO, .405)), ln(*up_(.012, -.024, .6900), (.146, -.470, .6980), abs_[3], (.192, -.445, .620), (.246, -.396, .562), (.322, -.32, .566), (.327, 0, .576), (.329, .29, .563), (.350, .320, .51), (.50, .285, .385), (1.4, .275, .372), (2.35, .275, .372), (2.43, .17, .374), (2.446, -.02, .376), (2.52, -.25, .388), (2.63, -.40, .393), (2.75, -.60, .40), (2.86, -.700 - HO, .405)))
bl += both(U(fnut((.020, .560, .535), (.894, -.447, 0)), fnut((2.86, .700 + HO, .405), (-.70, -.71, 0))))
bl += U([fnut(port_(x, y), (0, 0, 1)) for x in (-.012, .012) for y in (-.024, 0, .024)] + [fnut((h, -.4805, .785), (0, -1, 0)) for h in (.198, .148)])
hose = pipe([(.022, .561, .535), (-.010, .606, .540), hoseb - V(.0350, 0, .004), (-.070, .662, .520), (-.106, .676, .440), (-.108, .681 + HO, .392)], .0050, 6, 3)
P('brake_lines', 'Brake lines', B_, [(bl, 'steel'), (U([rbox((x, .2825, .3725), (.012, .024, .011), .003, 6) for x in (1.12, 1.40, 1.85, 2.12)]), 'black'), (both(hose), 'rubber')], ex=(0, 0, .22), fn='Steel tubing that carries hydraulic pressure to all four corners.', note='Routing is estimated.')
cl_ = [((1.42, .134, .3650), (0, 1, 0), 0), ((.80, -.358, .3765), (0, -1, 0), 0), ((2.20, .14, .366), (0, 1, 0), 0), ((2.36, .134, .363), (0, -1, 0), 0)] + [((2.6915, s * .6205, .2800), (.83, -s * .558, 0), .0085) for s in q2]      # cable, way to the bolt, height of the plate over the cable
eq = V(1.700, .0985, .3655)                                                                 # the equalizer: one pull from the pedal shared between two cables


def clip(p, u, h):
    """Ring round the cable with a flat tab for one bolt."""
    p, u = V(*p), V(*u)
    t = np.cross(u, (0, 0, 1))
    return U(cyl(p - t * .007, p + t * .007, .0080, n=8), ext(outline([(q @ (1, 0, 0), q @ (0, 1, 0)) for q in (p + u * a + t * b for a, b in ((0, -.007), (.025, -.007), (.025, .007), (0, .007)))]), p[2] + h - .0015, p[2] + h + .0015, 'xy') - cyl(p + u * .0165 - V(0, 0, .01), p + u * .0165 + V(0, 0, .02), .0036, n=8))


# the front cable crosses over the exhaust between converter and resonator; both back cables then run on the passenger side, dip under the beam behind the tank and are clipped under the trailing arms
P('parking_cable', 'Parking brake cables', B_, [(U(pipe([(.402, -.655, .7212), (.402, -.655, .690), (.407, -.652, .620), (.436, -.638, .555), (.500, -.596, .468), (.55, -.55, .42), (.572, -.528, .4135), (.602, -.496, .3985), (.67, -.463, .387), (.78, -.380, .3775), (.87, -.265, .3700), (.94, -.170, .3600), (1.03, -.085, .3625), (1.13, .010, .3680), (1.25, .100, .3625), (1.36, .135, .3650), (1.55, .125, .3650), (1.7, .103, .3655), (2.2, .14, .366), (2.34, .152, .362), (2.45, .24, .328), (2.56, .38, .286), (2.6915, .6205, .2800), (2.77, .705 + HO * .6, .298), (2.808, .7345 + HO, .322)], .005, 6, 3),
                                                  pipe([(1.7, .094, .3655), (2.2, .1245, .366), (2.36, .137, .363), (2.46, .167, .322), (2.555, .105, .284), (2.62, -.25, .283), (2.6915, -.6205, .2800), (2.77, -.705 - HO * .6, .298), (2.808, -.7345 - HO, .322)], .005, 6, 3)), 'rubber'),
                                               (U([clip(*c) for c in cl_], rbox(eq, (.040, .034, .011), .003, 6), cyl(eq - V(.050, 0, 0), eq, .0040, n=8), cyl(eq - V(.032, 0, 0), eq - V(.024, 0, 0), .0072, n=6)), 'steel')],
  ex=(0, 0, .16), fn='Pull the rear shoes on mechanically, independent of the hydraulics.', seats={0: [V(*p) + V(*u) * .0165 + V(0, 0, h - .0015) for p, u, h in cl_]})

# ---- exhaust ----------------------------------------------------------------------------------------------------
X = lambda pid, name, geo, ex, **k: P(pid, name, F_, geo, ex=ex, **k)


def ears(p, d, u, r=.0340, e=.0455, w=.0090, hole=.0039):
    """Two-bolt pipe flange, centred on p, thickness w along d, ears along u. Returns the plate and its two bolt centres."""
    p, d, u = V(*p), V(*d) / np.linalg.norm(d), V(*u) / np.linalg.norm(u)
    b = [p + u * s * e for s in q2]
    m = M.batch_hull([cyl(p, p + d * w, r, n=18)] + [cyl(c, c + d * w, .0125, n=10) for c in b])
    return m - U([cyl(c - d * .01, c + d * (w + .01), hole, n=8) for c in b]), b


bore = lambda p, d, r=.0205: cyl(V(*p) - V(*d) * .001, V(*p) + V(*d) * .0220, r, n=14)       # the open end of a pipe


dn = V(0, 0, -1)
unit = lambda v: V(*v) / np.linalg.norm(v)
# Pieces, order, joints, shields and torques after Toyota's exploded view of the 2003 Sienna's exhaust. Lengths as makers of spare parts publish them: rear converter with its pipe 35.0 to 35.5 inches (Eastern, Davico,
# CATCO, TED), muffler with its pipes 68.25 (Walker 56089), its body 22 x 10.5 x 4.06 (AP 2412), last piece 35.5 (API). Set end to end from the engine they stop 5 cm short of the rear edge of the bumper.
(CF, GF, UF, HF), (CR_, GR, UR, HR) = outlet('cone_lh'), outlet('cone_rh')                   # where the engine's own two converters end
F1, B1 = ears(CF, GF, UF, .0360, HF, .0100, .0053)
F2, B2 = ears(CR_, GR, UR, .0370, HR, .0100, .0053)
J1, J2, J3 = V(.450, .012, .262), V(1.330, .062, .318), V(3.015, .300, .368)                 # joints: front pipe to converter, converter to muffler, muffler to tail pipe
d1, d2, d3 = unit((.93, 0, .36)), unit((.90, .43, 0)), unit((1, 0, -.12))
PR = .0286                                                                                   # 2.25 inch pipe
MC, MS = V(1.982, .312, .300), (.5588, .2667, .1031)                                         # the muffler's body: 22 x 10.5 x 4.06 inches


def ball(p, d, u):
    """Ball joint: a plate on each pipe, a ring gasket between, and two bolts that press them together through springs, so the joint can move. Heads and springs look forward. Returns front plate, rear plate, ring, bolts, places of the heads."""
    p, d, u = V(*p), V(*d), V(*u)
    a, c = ears(p - d * .0040, -d, u, .0400, .0530, .0080, .0056)
    b, _ = ears(p + d * .0090, d, u, .0400, .0530, .0080, .0045)
    ring = turn([(PR - .0020, -.0036), (PR + .0070, -.0036), (PR + .0095, .0086), (PR - .0020, .0086)], p, d, 32)
    bolts, heads = [], []
    for q in c:
        h = q - d * .0430
        spring = [q - d * .0085 - d * .0310 * i / 60 + frame(d) @ V(.0092 * math.cos(i * math.pi / 6), .0092 * math.sin(i * math.pi / 6), 0) for i in range(61)]
        bolts += [cyl(h, q + d * .0170, .0040, n=12), pipe(spring, .0015, 6, 1), cyl(h, h + d * .0025, .0115, n=20)]
        heads.append(h)
    return a, b, ring, U(bolts), heads


def ring_(c, start, up):
    """Rubber ring with two holes: the lower rod comes from the exhaust, the upper one from the body"""
    c, s, u = V(*c), V(*start), V(*up)
    lo, hi = c - V(0, 0, .0110), c + V(0, 0, .0110)
    r = M.batch_hull([cyl(q - V(.0085, 0, 0), q + V(.0085, 0, 0), .0140, n=20) for q in (lo, hi)])
    rod = pipe([s, (s * .4 + (lo - V(.030, 0, 0)) * .6), lo - V(.020, 0, 0), lo + V(.0150, 0, 0)], .0045, 8, 3)
    top = pipe([u, u * .35 + (hi + V(.034, 0, 0)) * .65, hi + V(.022, 0, 0), hi - V(.0150, 0, 0)], .0045, 8, 3)
    return r, rod, top


stay = U(box((.265, .014, .2351), (.032, .140, .0036)), [box((.265, .014 + s * .0275, .2215), (.032, .0036, .0270)) for s in q2]) - U([cyl((.265, .014 + s * .053, .2), (.265, .014 + s * .053, .3), .0039, n=12) for s in q2])
P1, P1b, R1, S1, H1 = ball(J1, d1, Y)
P3, P3b, R3, S3, H3 = ball(J3, d3, Y)
pf = [CF + GF * .004, CF + GF * .030, (-.3390, .0510, .300), (-.3185, .0485, .254), (-.283, .0440, .214), (-.225, .0365, .1925), (-.150, .0270, .1870), (-.080, .0210, .1860), (0, .0170, .1860), (.10, .015, .1885), (.27, .014, .1950), (.330, .0135, .2005), (.375, .0130, .2190), J1 - d1 * .036, J1 - d1 * .004]
pr = [CR_ + GR * .004, CR_ + GR * .030, (-.0500, .1560, .2080), (-.0800, .1500, .1960), (-.1150, .1360, .1900), (-.1500, .1240, .1880), (-.2350, .1130, .1880), (-.2680, .1050, .1890), (-.2920, .0850, .1935), (-.2880, .0600, .2050), (-.2600, .0430, .2020), (-.225, .0365, .1925)]
ringf = lambda c, g, r: turn([(r, -.0029), (r + .0060, -.0029), (r + .0060, 0), (r, 0)], c, g, 40)                                                  # the gasket ring in the converter's recess
SL = [V(-.1480, .1246, .1880), V(-.2340, .1132, .1880)]                                       # the wide sleeve in the rear bank's branch, a seam at both ends
sl = unit(SL[1] - SL[0])
sleeve = turn([(0, 0), (.0245, 0), (.0260, .0060), (.0320, .0110), (.0320, .0755), (.0260, .0805), (.0245, .0865), (0, .0865)], SL[0], sl, 28)
fp = U(pipe(pf, .0240, 20, 4), pipe(pr, .0240, 20, 4), sleeve, F1, F2, P1, stay, [turn([(0, .0090), (.0275, .0090), (.0262, .0170), (0, .0170)], c, g, 28) for c, g in ((CF, GF), (CR_, GR))],
       turn([(.0225, 0), (.0305, .0020), (.0305, .0300), (.0225, .0340)], J1 - d1 * .0370, d1, 28))
fp = fp - U(bore(CF, GF, .0215), bore(CR_, GR, .0215), cyl(J1 - d1 * .024, J1 + d1 * .001, .0215, n=20))
fp = fp.simplify(.0005)
X('front_pipe', 'Front exhaust pipe', [(fp, 'heat'), (U(ringf(CF, GF, .0243), ringf(CR_, GR, .0252), R1), 'black'), (S1, 'steel')], (-.05, 0, -.17), src='der', fn='Joins both banks into a single pipe under the engine.',
  note='After Toyota’s drawing for the 2003 Sienna: the rear bank’s branch runs forward through a wide sleeve and joins the front one, then a single pipe leads back. Both flanges fit the outlets of the engine’s own two converters, 62 N·m on nuts that are used once. A ball joint with two springs, 43 N·m, lets the engine rock. Where exactly the branches run under the oil pan is by eye.',
  seats={0: [V(*b) + GF * .0100 for b in B1], 1: [V(*b) + GR * .0100 for b in B2], 2: [(.265, .014 + s * .053, .2333) for s in q2], 3: H1})
PARTS['front_pipe']['ways'] = [GF, GR, dn, -d1]                                                     # which way the bolt heads of each group look
# converter: two pressed half shells with ribs, cones to the pipes, a dimpled heat shield under it, and the pipe behind it with the rear sensor
K = V(.668, .010, .300)
shell = M.batch_hull([rbox(K, (.200, .125, .080), .034, 10)])
ribbed = U([ext(outline([(K[1] + a * y, K[2] + b * z) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1)) for y, z in (((.0645, .014), (.055, .0335), (.034, .0430)) if a * b > 0 else ((.034, .0430), (.055, .0335), (.0645, .014)))]), K[0] + q - .005, K[0] + q + .005, 'yz') for q in (-.076, -.048, -.020, .008, .036, .064)])
CO, PO = V(.520, .011, .2880), V(.815, .010, .3040)
cones = U(M.batch_hull([cyl(K - V(.112, 0, .001), K - V(.092, 0, .001), .0400, n=20), cyl(CO - V(.004, 0, 0), CO, PR + .001, n=20)]), M.batch_hull([cyl(K + V(.092, 0, .001), K + V(.112, 0, .001), .0400, n=20), cyl(PO, PO + V(.004, 0, 0), PR + .001, n=20)]))
rimc = ext(outline([(.556, -.030), (.574, -.0600), (.762, -.0600), (.780, -.030), (.780, .050), (.762, .0800), (.574, .0800), (.556, .050)]), K[2] - .0016, K[2] + .0016, 'xy')
gx, gy = np.linspace(-.0960, .0960, 10), np.array([-.0660, -.0620, -.0550, -.030, .030, .0550, .0620, .0660])
tray = press([[K + V(x, y, -.0500 + .0035 * (i % 3 == 1 and abs(y) < .04) + np.interp(abs(y), [.0550, .0620, .0660], [0, .006, .0240])) for y in gy[::-1]] for i, x in enumerate(gx)], .0011)
pc = [PO, (.90, .010, .3120), (1.05, .010, .3170), (1.18, .012, .3180), (1.265, .032, .3180), J2 - d2 * .004]
O2 = V(1.175, -.0060, .3180)                                                                   # the heated sensor, on a small flange with two studs
O2D = unit((-.10, -.50, .80))
O2F = V(1.175, .0118, .3180) + O2D * PR
O2T = unit(V(1, 0, 0) - O2D * O2D[0])                                                       # from stud to stud
seat2 = M.batch_hull([cyl(O2F - O2D * .012, O2F + O2D * .0080, .0145, n=20)] + [cyl(O2F + O2T * s * .0180 - O2D * .002, O2F + O2T * s * .0180 + O2D * .0080, .0062, n=14) for s in q2])
FA, FB = P1b, ears(J2, -d2, unit((-.43, .90, 0)), .0400, .0530, .0090, .0050)[0]
jb2 = [J2 + unit((-.43, .90, 0)) * s * .0530 for s in q2]
rgC = [ring_((.985, s * .0640 + .010, .3600), (.930, .010 + s * .024, .318), (1.045, s * .1000, .3720)) for s in q2]
tabC = U([box((1.045, s * .1000, .3735), (.034, .020, .0022)) for s in q2])
cv = U(shell, ribbed, cones, rimc, FA, FB, pipe([J1 + d1 * .0092, J1 + d1 * .030, CO - V(.004, 0, .0012), CO], PR, 24, 4), pipe(pc, PR, 24, 4), seat2, [q[1] for q in rgC]) - U(cyl(J1 + d1 * .002, J1 + d1 * .032, PR - .0016, n=24), cyl(J2 - d2 * .030, J2 + d2 * .001, PR - .0016, n=24), cyl(O2F - O2D * .028, O2F + O2D * .01, .0075, n=16))
X('catalyst', 'Third converter with its pipe', [(cv.simplify(.0004), 'steel'), (tray, 'shield'), (U([q[2] for q in rgC], tabC), 'steel'), (U([q[0] for q in rgC]), 'rubber')], (0, 0, -.12), src='der', fn='The last of three. Its coated honeycomb cleans what the two at the engine leave over.',
  note='After Toyota’s drawing: the converter sits at the front of its pipe, held to the front pipe by a ball joint with two springs. Four makers of spare parts give 35.0 to 35.5 inches from flange to flange.', seats={0: [V(1.045, s * .1000, .3720) for s in q2]})


def sensor(p, d, c, e):
    """Oxygen sensor on a two-hole plate: tip, plate, hex, slotted can, boot, wire to a plug at c that faces up."""
    p, d, c = V(*p), V(*d) / np.linalg.norm(d), V(*c)
    t = unit(V(1, 0, 0) - d * d[0])
    plate = M.batch_hull([cyl(p, p + d * .0035, .0145, n=20)] + [cyl(p + t * s * .0180, p + t * s * .0180 + d * .0035, .0062, n=14) for s in q2]) - U([cyl(p + t * s * .0180 - d * .01, p + t * s * .0180 + d * .01, .0031, n=12) for s in q2])
    b = turn([(0, -.022), (.0055, -.022), (.0060, 0), (0, 0)], p, d, 14) + plate + cyl(p + d * .0030, p + d * .0095, .0115, n=6) + turn([(0, .0090), (.0088, .0090), (.0088, .0130), (.0072, .0145), (.0072, .0330), (0, .0330)], p, d, 14)
    return b, turn([(0, .0320), (.0066, .0320), (.0058, .0420), (.0034, .0470), (0, .0470)], p, d, 12) + pipe([p + d * .045, p + d * .056, (p + d * .056 + c) / 2 + V(*e), c - V(0, 0, .014), c], .0032, 6, 3), U(rbox(c + V(0, 0, .0060), (.0220, .0150, .0220), .0025, 4), box(c + V(0, .0085, .0080), (.0080, .0050, .0100)))


O2S = O2F + O2D * .0090                                                                      # a gasket of one millimeter under its plate
O2P = V(1.080, -.0720, .3960)                                                                   # its plug, up in the tunnel
o2 = sensor(O2S, O2D, O2P, (0, -.006, .004))
o2g = cyl(O2F + O2D * .0080, O2S, .0135, n=20) - cyl(O2F, O2S + O2D * .01, .0070, n=16)
P('o2_sensors', 'Oxygen sensor, rear', L_, [(o2[0], 'steel'), (o2[1], 'loom'), (o2[2], 'plastic'), (o2g, 'black')], ex=(.10, -.24, .05), src='der', fn='Reports leftover oxygen behind the converter, so the engine computer can check that it works.', note='After Toyota’s drawing for the 2003 Sienna: “bank 1 sensor 2”, on the pipe behind the third converter, with a gasket and two nuts. The two ahead of the converters belong to the manifolds. Where its plug hangs is estimated.',
  seats={0: [O2S + O2T * s * .0180 + O2D * .0035 for s in q2], 1: [O2P + V(0, 0, .0170)]})
PARTS['o2_sensors']['ways'] = [O2D, V(0, 0, 1)]
# muffler: a flat oval can with rolled ends beside the fuel tank, a pipe with a flange in front, one with a ball joint behind that climbs over the axle beam
flat = lambda c, w, h, g=0.: outline([(c[1] + a * (w / 2 - .046), c[2] + b * (h / 2 - .046)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).offset(.046 + g, m3.JoinType.Round, 2., 24)


def can_(c, s):
    """Oval can of length, width and height s round c: body, two rolled seams at each end, dished caps"""
    x0, x1 = c[0] - s[0] / 2, c[0] + s[0] / 2
    b = lambda a, z, g: ext(flat(c, s[1], s[2], g), a, z, 'yz')
    cap = lambda x, e: M.batch_hull([b(x, x + .001, -.0030), b(x + e * .016, x + e * .016 + .001, -.0200)])
    return U(b(x0 + .014, x1 - .014, -.0016), [b(x, x + .009, 0) for x in (x0 + .006, x1 - .015)], [b(x, x + .012, -.0002) for x in (x0 + s[0] * .27, x0 + s[0] * .62)], cap(x0 + .017, -1), cap(x1 - .018, 1))


mx = lambda q: MC[0] + q * MS[0] / 2
pa = [J2 + d2 * .004, J2 + d2 * .035, (1.470, .150, .3170), (1.570, .232, .3110), (1.640, .285, .3040), (mx(-1) - .020, MC[1] - .003, .3005), (mx(-1) + .010, MC[1], .3000)]
pb_ = [(mx(1) - .010, MC[1], .3000), (2.330, .3125, .3015), (2.415, .3130, .3080), (2.490, .3130, .3400), (2.545, .3120, .3910), (2.598, .3100, .4120), (2.680, .3060, .4120), (2.800, .3030, .4020), (2.920, .3005, .3830), J3 - d3 * .030, J3 - d3 * .004]
FC = ears(J2, d2, unit((-.43, .90, 0)), .0400, .0530, .0090, .0050)[0]
nut2 = U([cyl(q + d2 * .0090, q + d2 * .0170, .0080, n=6) for q in jb2])
rgM = [ring_((1.752, .4780, .3400), (1.725, .400, .318), (1.812, .5160, .3640)), ring_((1.725, .1420, .3300), (1.712, .222, .310), (1.790, .1480, .3760))]
brk = U(ext(outline([(1.780, .345), (1.850, .345), (1.850, .3825), (1.780, .3825)], .006), .5170, .5196, 'xz')) - U([cyl((x, .50, z), (x, .53, z), .0045, n=12) for x, z in ((1.840, .353), (1.840, .3745))])
X('center_pipe', 'Muffler with its pipes', [(U(can_(MC, MS), pipe(pa, PR, 24, 4), pipe(pb_, PR - .0014, 24, 4), FC, P3, nut2, [q[1] for q in rgM]) - U(cyl(J2 - d2 * .001, J2 + d2 * .030, PR - .0016, n=24), cyl(J3 - d3 * .032, J3, PR - .0030, n=24)), 'steel'), (U([q[2] for q in rgM], brk), 'steel'), (U([q[0] for q in rgM]), 'rubber')],
  (.05, 0, -.16), src='der', fn='Chambers and baffles cancel most of the exhaust noise. It hangs beside the fuel tank.', note='After Toyota’s drawing. Two makers of spare parts give 68.25 and 68.5 inches from flange to flange, one of them the body: 22 x 10.5 x 4.06 inches. The front flange takes two bolts, 56 N·m. That the muffler lies on the passenger’s side follows from the tank, the tailpipe and the bend in the drawing; its course over the axle beam is estimated.',
  seats={0: [q - d2 * .0092 for q in jb2], 1: [V(1.752, .4780, .3400) - V(.0085, 0, .011), V(1.725, .1420, .3300) - V(.0085, 0, .011)], 2: [(1.840, .5170, z) for z in (.353, .3745)]})
PARTS['center_pipe']['ways'] = [-d2, V(-1, 0, 0), V(0, -1, 0)]
# last piece: a short pipe, the small can and the tail
TC, TS = V(3.372, .300, .3380), (.4300, .2100, .1031)
rgT = ring_((3.688, .3700, .3650), (3.640, .322, .3420), (3.752, .3800, .4310))
tail = pipe([(TC[0] + TS[0] / 2 - .010, .300, .3380), (3.660, .304, .3370), (3.770, .325, .3300), (3.850, .345, .3170), (3.925, .357, .2990)], .0270, 24, 4) - pipe([(3.850, .345, .3170), (3.930, .3578, .2978)], .0252, 24, smooth=False)
X('muffler', 'Tail pipe with the rear muffler', [(U(can_(TC, TS), P3b, pipe([J3 + d3 * .0092, J3 + d3 * .030, (3.090, .300, .3530), (3.130, .300, .3420), (TC[0] - TS[0] / 2 + .010, .300, .3380)], .0270, 24, 4), tail, rgT[1]) - cyl(J3 + d3 * .002, J3 + d3 * .030, .0254, n=24), 'steel'), (U(S3, rgT[2]), 'steel'), (R3, 'black'), (rgT[0], 'rubber')],
  (.35, 0, -.10), src='der', fn='A second, smaller can takes out what is left of the noise. The pipe ends under the bumper.', note='After Toyota’s drawing; one maker of spare parts gives 35.5 inches from the flange to the end. That it ends on the passenger’s side is seen in a photo of the same model. The size of its can is estimated.', seats={0: H3, 1: [V(3.688, .3700, .3650) - V(.0085, 0, .011)]})
PARTS['muffler']['ways'] = [-d3, V(-1, 0, 0)]
# three heat shields: two line the tunnel over converter and pipe, the third covers the muffler and reaches down between it and the tank
sec = np.array([(.1100, .3745), (.0925, .3745), (.0895, .3750), (.0790, .4310), (.0725, .4335), (0, .4335)])
sec = np.vstack([sec, sec[-2::-1] * [-1, 1]])
sheets = []
for n_, (x0, x1) in enumerate(((.625, .930), (.915, 1.320))):
    rows = [(x0, 0.)] + [(x0 + (x1 - x0) * (i + .5) / 4 + q, h) for i in range(4) for q, h in ((-.018, 0.), (0, 1.), (.018, 0.))] + [(x1, 0.)]
    inset = .0010 * (n_ == 1)
    sheets.append(press([[(x, y * (1 - inset * 4), z - inset - .0032 * h * (abs(y) < .085)) for y, z in sec] for x, h in rows], .0010))
sheets[1] -= U(box((1.300, .100, .385), (.150, .060, .040)), box((1.045, .100, .374), (.050, .030, .006)), box((1.045, -.100, .374), (.050, .030, .006)))      # room for the pipe that leaves the tunnel, and for the hanger rods
MX = np.concatenate([[1.640], np.arange(1.668, 2.225, .028), [2.236]])
msec = lambda x, h: [(.1640, .2740 if x > 1.868 else .3588), (.1642, .3100 if x > 1.868 else .3590), (.1660, .3560 if x > 1.868 else .3592), (.1740, .3625), (.240, .3628), (.262, .3628), (.300, .3628), (.340, .3628), (.400, .3628), (.440, .3628), (.4480, .3610)]
sheets.append(press([[(x + (.0 if i else 0), y + (.0022 * (n_ % 2) if y < .17 and x > 1.868 else 0), z + (.0024 * (n_ % 2) if y > .17 else 0)) for i, (y, z) in enumerate(msec(x, 0))] for n_, x in enumerate(MX)], .0010))
sh_b = [(x, s * .1005) for x in (.660, .870) for s in q2] + [(.955, -.1005), (.955, .1005), (1.215, -.1005)]
sh_m = [(1.690, .215), (1.700, .420), (2.060, .222), (2.060, .422)]
boss = U([cyl((x, y, .3628), (x, y, .3835), .0085, n=16) for x, y in sh_m])
X('exhaust_shield', 'Exhaust heat shields', [(U(sheets, [box((x, y, .3750), (.0220, .0170, .0022)) for x, y in sh_b], boss) - U([cyl((x, y, .355), (x, y, .39), .0036, n=8) for x, y in sh_b + sh_m]), 'shield')], (0, 0, .30), src='der', fn='Thin aluminum that keeps exhaust heat out of the cabin floor and off the fuel tank.',
  note='Three pieces, as Toyota draws them. The one over the muffler (58327) ships in a box of 24.2 x 13.8 x 4 inches; its wall stands between muffler and tank. The second one bends to the side with the pipe in the drawing; ours ends before that.', seats={0: [(x, y, .3739) for x, y in sh_b] + [(x, y, .3628) for x, y in sh_m]})

# ---- fuel -------------------------------------------------------------------------------------------------------
# The tank lies across the van, on the driver's side: some 36.5 x 31 inches over its flange (sellers of spare tanks), deep pan, flat roof with ribs, two round openings, as in Toyota's drawing of 77001
TF, TR = 1.765, 2.507                                                                        # front and rear end of the pan
TY = (-.115, .715)                                                                           # its two sides, before it is turned over to the driver's side
fpath = [(3.300, .838, .865), (3.26, .80, .82), (3.05, .680, .60), (2.62, .60, .43), (2.40, .52, .33)]
cp = catmull(fpath, 6)                                                                       # the filler neck's centre line
hose_ = cp[17:]
ft = (cp[-1] - cp[-2]) / np.linalg.norm(cp[-1] - cp[-2])                                     # the hose's direction as it goes in
TM, TW = V((TF + TR) / 2, sum(TY) / 2, 0), V(TR - TF, TY[1] - TY[0], 0)


def notch(g):
    """The rear outer corner is stepped in to leave room for the beam's front bushing. g: wall thickness to leave."""
    return ext(outline([(2.362 - g, .562 - g), (2.70, .562 - g), (2.70, .90), (2.362 - g, .90)]).offset(-.022, m3.JoinType.Round, 2., 16).offset(.022, m3.JoinType.Round, 2., 16), .1, .5, 'xy')


def pan(zb, g=0., roof=.342):
    """The tank with its bottom at zb, g smaller all round"""
    b = lambda z0, z1, dx, dy, r: rbox((TM[0], TM[1], (z0 + z1) / 2), (TW[0] - 2 * (dx + g), TW[1] - 2 * (dy + g), z1 - z0), r, 10)
    return U(M.batch_hull([b(zb + g, zb + .070, .055, .070, .025), b(.262, .300, 0, 0, .016)]), M.batch_hull([b(.285, .308, 0, 0, .010), b(.300, roof - g, .030, .034, .014)])) - notch(g)


TANK_LITRES = 79.0 * 1.06                     # published capacity plus an assumed 6 percent vapour space
lo, hi = .12, .24
for _ in range(24):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if pan(mid).volume() * 1000 > TANK_LITRES else (lo, mid)
ZB = mid                                                                                     # the bottom follows from what it holds
FPX, FPY = 2.280, .360                                                                       # the pump, on the high part of the roof
SX, SY = 1.990, .420                                                                         # the level sender has an opening of its own
hollow = pan(ZB, .0016)                                                                      # so the openings show a real tank
tank = pan(ZB) + ext(outline([(TM[0] + a * (TW[0] / 2 + .008), TM[1] + b * (TW[1] / 2 + .036)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).offset(-.045, m3.JoinType.Round, 2., 16).offset(.045, m3.JoinType.Round, 2., 16), .2985, .3015, 'xy') - notch(-.007)
tank += U(turn([(0, -.004), (.0760, -.004), (.0720, .0030), (0, .0030)], (FPX, FPY, .342), n=40), turn([(0, -.004), (.0480, -.004), (.0450, .0030), (0, .0030)], (SX, SY, .342), n=32), turn([(0, -.022), (.0290, -.022), (.0290, .034), (.0262, .040), (0, .040)], cp[-1], -ft, 16),
          [rbox((x, y, .3418), s, .003, 6) for x, y, s in ((2.13, .02, (.46, .026, .008)), (2.13, .09, (.46, .026, .008)), (1.90, .22, (.20, .030, .008)), (2.14, .22, (.030, .30, .008)), (2.02, .60, (.40, .026, .008)))], cyl((2.050, .300, ZB - .006), (2.050, .300, ZB + .004), .0120, n=24), cyl((2.050, .300, ZB - .012), (2.050, .300, ZB - .005), .0085, n=6))
tank -= U([rbox((2.13, y, ZB), (.44, .040, .010), .0045, 6) for y in (-.02, .13, .20, .48)], hollow, pipe(np.vstack([cp[21:], cp[-1] + ft * .030]), .0223, 12, smooth=False), cyl(cp[22] - ft * .001, cp[22] + ft * .012, .0238, n=12), cyl((FPX, FPY, .28), (FPX, FPY, .36), .0480, n=32), cyl((SX, SY, .28), (SX, SY, .36), .0270, n=24))
SQ, TB = (.060, .390), (1.7345, 2.5340)                                                       # the two straps, front to back, and their bolts
zu = ZB - .0012
stp = np.array([(TB[0] - .0150, .3600), (1.7480, .3600), (1.7535, .3540), (1.7545, .2700), (1.8160, zu), (2.4560, zu), (2.5165, .2700), (2.5175, .3540), (2.5230, .3600), (TB[1] + .0140, .3600)])


def strap_(y):
    """Steel band under the tank, ends turned out flat for the bolts."""
    t = np.gradient(stp, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]]) * .0011
    return ext(CS([np.vstack([stp - n, (stp + n)[::-1]])]), y - .0175, y + .0175, 'xz') - U([cyl((x, y, .3), (x, y, .4), .0045, n=12) for x in TB])


straps = U([strap_(q) for q in SQ])
X('fuel_tank', 'Fuel tank', [(tank, 'dark_steel'), (straps, 'steel')], (0, .22, 0), src='der', fn='Holds the published 79 liters (20.9 gallons). Its depth here is solved from that volume.', note='',
  seats={0: [(x, y, .3584) for y in SQ for x in TB], 1: [(2.050, .300, ZB - .012)]})
sring = [(SX + .0345 * math.sin(a), SY + .0345 * math.cos(a), .3478) for a in np.radians(np.arange(5) * 72 + 20)]
pring = [(FPX + .0545 * math.sin(a), FPY + .0545 * math.cos(a), .3486) for a in np.radians(np.arange(8) * 45 + 22.5)]
fpt = lambda x, y, z: (FPX + x, FPY + y, z)
X('fuel_pump', 'Fuel pump and level sender', [
    (U(turn([(0, .3452), (.0625, .3452), (.0625, .3486), (.0460, .3486), (.0420, .3530), (0, .3530)], (FPX, FPY, 0), n=24) - U([cyl(V(*p) - V(0, 0, .01), V(*p) + V(0, 0, .01), .0024, n=6) for p in pring]), [pipe([fpt(*a, .350), fpt(*a, .3660), fpt(*b, .3720)], .0040, 7, 3) for a, b in (((-.0070, .0150), (-.0143, .0013)), ((.0090, .0120), (-.0040, -.0083)))],
       cyl(fpt(-.030, -.010, .216), fpt(-.030, -.010, .346), .0032, n=8), cyl(fpt(.024, .024, .216), fpt(.024, .024, .346), .0032, n=8)), 'steel'),
    (U(turn([(0, .2080), (.0400, .2080), (.0420, .2110), (.0420, .2600), (.0395, .2600), (.0395, .2140), (0, .2140)], (FPX, FPY, 0), n=18), cyl(fpt(.006, 0, .212), fpt(.006, 0, .312), .0195, n=16), cyl(fpt(.006, 0, .310), fpt(.006, 0, .326), .0120, n=14), pipe([fpt(.006, 0, .322), fpt(.002, .006, .334), fpt(-.010, .016, .348)], .0045, 8, 3), rbox(fpt(.027, -.004, .3590), (.018, .026, .013), .003, 6)), 'plastic'),
    (cyl(fpt(.006, 0, .236), fpt(.006, 0, .292), .0203, n=16), 'alu'),
    (U(turn([(0, .3452), (.0400, .3452), (.0400, .3478), (.0290, .3478), (.0260, .3500), (0, .3500)], (SX, SY, 0), n=28) - U([cyl(V(*p) - V(0, 0, .01), V(*p) + V(0, 0, .01), .0022, n=8) for p in sring]), box((SX, SY, .300), (.012, .0022, .092)), pipe([(SX, SY - .004, .262), (SX + .040, SY - .010, .255), (SX + .110, SY - .012, .240), (SX + .110, SY - .022, .240)], .0014, 6, 3)), 'steel'),
    (U(rbox((SX, SY - .008, .275), (.026, .014, .034), .002, 6), rbox((SX + .110, SY - .026, .240), (.018, .034, .014), .005, 8), rbox((SX + .004, SY, .3560), (.022, .018, .013), .003, 6)), 'plastic')],
  (0, .22, .30), fn='Electric pump inside the tank. The fuel around it keeps it cool. The sender beside it measures the level.', note='Toyota draws pump and sender as two units, each under a round lid of its own on the roof of the tank. Where the two lids sit is read from that drawing.', seats={0: pring, 1: sring})
# filler: painted neck with a breather pipe beside it, hoses clamped on at the tank end, a mouth plate and the cap
fd = V(.022, .030, .032) / np.linalg.norm((.022, .030, .032))
FM, FP = V(3.296, .832, .859), V(3.281, .8130, .838)                                          # the cap's seat, and the plate behind it that bolts to the body
mouth = [FP + V(.0430 * math.cos(a), 0, .0430 * math.sin(a)) for a in np.radians((146, 236, 326))]
X('fuel_filler', 'Fuel filler neck', [
    (U(pipe(cp[:20], .0190, 12, smooth=False), pipe(np.vstack([cp[2], cp[3:13] + [-.010, .0040, .0215], cp[14]]), .0062, 6, smooth=False), M.batch_hull([cyl(c - V(0, .0026, 0), c, .0100, n=10) for c in mouth] + [cyl(FP - V(0, .0026, 0), FP, .0300, n=18)]) - U([cyl(c - V(0, .01, 0), c + V(0, .01, 0), .0030, n=8) for c in mouth])), 'dark_steel'),
    (pipe(hose_, .0215, 12, smooth=False), 'rubber'),
    (U([cyl(cp[i], cp[i] + (cp[i + 1] - cp[i]) / np.linalg.norm(cp[i + 1] - cp[i]) * .010, .0228, n=16) + box(cp[i] + V(.004, .0240, .003), (.012, .008, .010)) for i in (18, 22)]), 'steel'),
    (U(turn([(0, 0), (.0290, 0), (.0290, .0110), (.0265, .0135), (0, .0135)], FM, fd, 18), place(rbox((0, 0, .0190), (.046, .010, .013), .003, 6), FM, frame(fd))), 'plastic')], (.10, .60, .10), fn='Runs from the filler door to the tank.',
  seats={0: [cp[i] + V(.004, .0280, .003) for i in (18, 22)], 1: mouth})
FEED_ = eport('fuel_connector', (.0105, -.0004, .0942))[0]                 # open end of the connector on the engine's own fuel pipe (blender/lab/fuel.py)
X('fuel_lines', 'Fuel lines', [(U(pipe([(2.265, -.360, .372), (2.262, -.250, .3735), (2.250, -.172, .3735), (2.222, -.150, .3735), (1.95, -.148, .3755), (1.60, -.147, .3775), (.62, -.147, .381), (.548, -.160, .384), (.500, -.175, .404), (.455, -.182, .428), (.392, -.190, .462), (.336, -.20, .52), (.3292, -.19, .585), (.312, -.17, .6954), *[(x, y + SLIP * w, z) for x, y, z, w in ((.28, -.18, .7363, .2), (.21, -.19, .7578, .5), (.12, -.205, .76, .8), (.02, -.21, .765, 1), (-.03, -.195, .7665, 1))], FEED_ + (0, -.024, 0), FEED_], .0042, 7, 3), pipe([(2.275, -.350, .372), (2.274, -.240, .3735), (2.262, -.160, .3735), (2.226, -.138, .3735), (1.95, -.136, .3755), (1.60, -.135, .3775), (.63, -.135, .381), (.562, -.142, .390), (.512, -.150, .418), (.470, -.155, .452), (.398, -.162, .497), (.337, -.180, .541), (.3285, -.177, .585), (.305, -.145, .72)], .0034, 6, 3)), 'steel')], (0, 0, .25), fn='Carry fuel forward to the injectors and vapor back.', note='Routing is estimated.')
# canister after Toyota's drawing of 77740-08042: an upright black block with a rimmed foot, its valves and hose ports on top, and a plate with two holes on the driver's side that bolts to two tabs under the floor (body.py)
KC = V(2.975, .060, .3000)
kpl = outline([(-.092, -.010), (-.070, -.030), (-.036, -.046), (.036, -.046), (.070, -.030), (.092, -.010), (.092, .014), (.072, .030), (.044, .072), (-.044, .072), (-.072, .030), (-.092, .014)], .006)
kbolt = [KC + V(x, -.1080, 0) for x in (-.073, .073)]
kport = [KC + V(-.0880, y, z) for y, z in ((.036, .0925), (-.030, .0885))]                      # ends of the two hose ports, both look forward
kv = KC + V(0, 0, .0750)                                                                     # the deck the valves stand on
deck = U(rbox(kv + V(0, 0, .0030), (.150, .166, .008), .003, 6),
         M.batch_hull([cyl(kv + V(-.050, y, .0050), kv + V(-.050, y, .0230), .0190, n=22) for y in (.020, .058)]), [turn([(0, .0230), (.0150, .0230), (.0150, .0290), (.0120, .0310), (0, .0310)], kv + V(-.050, y, 0), n=20) for y in (.020, .058)],      # valve that holds the tank's pressure, two chambers under one oval lid
         rbox(kv + V(-.040, -.030, .0170), (.046, .040, .026), .004, 6), rbox(kv + V(.004, .004, .0190), (.030, .036, .032), .004, 6), cyl(kv + V(.004, .004, .030), kv + V(.004, .004, .0450), .0085, n=16),
         turn([(0, .0050), (.0300, .0050), (.0300, .0220), (.0325, .0240), (.0325, .0280), (.0270, .0370), (.0120, .0420), (0, .0420)], kv + V(.044, -.034, 0), n=30),
         [turn([(0, 0), (.0072, 0), (.0088, .0060), (.0072, .0090), (.0072, .0300), (0, .0300)], q, (1, 0, 0), 16) for q in kport])
kvs = plug(KC + V(.052, .0900, .1120), (0, 1, 0), (0, 0, 1), .018, .016, .020)                 # plug of its electric valve, faces the passenger's side
deck += rbox(KC + V(.052, .0660, .1000), (.030, .036, .040), .004, 6)
X('canister', 'Charcoal canister', [
    (U(rbox(KC, (.170, .186, .150), .014, 8), rbox(KC - V(0, 0, .0790), (.182, .198, .012), .004, 8), deck, kvs[0]), 'plastic'),
    (U(ext(kpl, KC[1] - .1065, KC[1] - .1035, 'xz').translate([KC[0], 0, KC[2]]) - U([cyl(q - V(0, .02, 0), q + V(0, .02, 0), .0033, n=14) for q in kbolt]), [box(KC + V(x, -.0985, .040), (.022, .0110, .040)) for x in (-.034, .034)], [cyl(q + V(0, .0045, 0), q + V(0, .0105, 0), .0070, n=6) - cyl(q, q + V(0, .02, 0), .0033, n=12) for q in kbolt],
       [turn([(.0092, .0120), (.0108, .0120), (.0108, .0180), (.0092, .0180)], q, (1, 0, 0), 18) for q in kport]), 'steel')],
  (.0, .30, .20), fn='Traps fuel vapor and feeds it back to the engine later.', note='Shape after Toyota’s own drawing (77740-08042); it ships in a box of 20.7 x 10.2 x 9.9 inches. Where it hangs under the floor is estimated.', seats={0: [q - V(0, .0025, 0) for q in kbolt], 1: [q + V(.0150, 0, .0108) for q in kport]})
PARTS['canister']['ways'] = [V(0, -1, 0), V(0, 0, 1)]

# A large photo of the same model shows the fuel door on the driver's side and the tailpipe on the passenger's. Tank, filler and canister were drawn the other way round: they are turned over here.


def turned(k, x0=None):
    p, over = PARTS[k], lambda q: (q[0], -q[1], q[2]) if x0 is None or q[0] > x0 else tuple(q)
    if x0 is None:
        p['geo'] = [(mirror(m), t) for m, t in p['geo']]
    else:
        lo_, hi_ = box((x0 - 5, 0, 0), (10, 9, 9)), box((x0 + 5, 0, 0), (10, 9, 9))
        p['geo'] = [((m ^ lo_) + (mirror(m) ^ hi_), t) for m, t in p['geo']]
    p['ex'] = [p['ex'][0], -p['ex'][1], p['ex'][2]]
    p['seats'] = {g: [tuple(map(float, over(q))) for q in L] for g, L in p['seats'].items()}
    if p.get('ways'):
        flip = lambda w: tuple(float(c) * (1, -1, 1)[i] for i, c in enumerate(w))
        p['ways'] = {g: flip(w) for g, w in p['ways'].items()} if isinstance(p['ways'], dict) else [flip(w) for w in p['ways']]


for k in ('fuel_tank', 'fuel_pump', 'fuel_filler', 'canister'):
    turned(k)
PARTS['fuel_tank']['note'] = 'Form after Toyota’s drawing (77001-08030): it lies across the van, a deep pan with a flange and two round lids on top. Sellers of spare tanks give 36.5 x 31 inches. It stands on the driver’s side, where the fuel door is, beside the muffler. Its straps and its exact place are estimated.'

# the cuts above leave slivers: merge everything flatter than a fifth of a millimetre
for q in PARTS.values():
    if q['mod'] == __name__ and q['system'] != W:
        q['geo'] = [(m.simplify(.0002), t) for m, t in q['geo']]

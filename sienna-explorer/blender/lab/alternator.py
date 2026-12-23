"""Alternator, opened up. Pieces, order and torques follow Toyota's overhaul pages (RM917E 19-7 to 19-13). Drawn along the shaft: z = 0 near the rear cover, the pulley at the far end."""
from acc_tools import *

A = xf((-.407, .2842 + PDY, .650), R=FY)                        # x forward, y up, z toward the belts; in line with the crank pulley
rear = lambda p, x=None: A @ xf(p, z=(0, 0, -1), x=x)           # for what comes off toward the gearbox end
ax = lambda dz, dx=0., dy=0.: FY @ V(dx, dy, dz)                # a move given in the unit's own directions
asm('alternator', 'Alternator', 'Makes the electricity for the van while the engine runs, and keeps the battery charged.', unit=True, note='Pieces, order and torques follow Toyota’s overhaul pages for this engine. Toyota prints no outside sizes for it: only the slip rings and brushes have published sizes, and the rest is drawn to match the exploded view.')

R0, STUDS = .0620, [polar(.0605, a) for a in (33, 123, 213, 303)]                           # frame radius; the four studs that clamp the frames together
LEAD = (-58, -32, 20, 46)                                       # where the four winding ends come through the rear frame
POST = [polar(.0375, a) for a in (-84, -6, 72)]                 # posts that carry the rectifier and the rear cover
LUG = [V(-.020, -.070), V(-.008, .069)]                         # pivot ear, adjusting ear
RL = .0478                                                      # how far out the winding ends stand
BR = 118                                                        # which way the brushes point
bd, bn = polar(1, BR), polar(1, BR - 90)                        # along the brushes, and across them
BS = [bd * .0370 + bn * .0105, bd * .0215 - bn * .0112]         # brush holder screws
RS = [V(-.0372, -.0236), V(-.0264, -.0302), V(-.0264, .0020)]   # regulator screws
CB = V(-.0345, .0240)                                           # the one bolt of the rear cover
FOUR = (0, 90, 180, 270)
clear = lambda a, L, w: min(abs((a - b + 180) % 360 - 180) for b in L) > w
angs = [a for a in np.arange(0, 360, 12) + 3. if clear(a, (33, 123, 213, 303), 9)]
z_ = lambda p, a, b, r, n=28: cyl((p[0], p[1], a), (p[0], p[1], b), r, n=n)                 # a round bar along the shaft
sz = lambda p, a, b, r, r1=None, e=.0008: scyl((p[0], p[1], a), (p[0], p[1], b), r, r1, e)

def slits(z0, z1, r0, skip):
    """Cooling slots round the side of a frame, narrow ones that stop short under the ears. Their corners are round and their mouths slightly flared."""
    out = []
    for a in angs:
        near = not clear(a, skip, 15)
        lo, hi = (z0, z0 + .0070 * np.sign(z1 - z0)) if near else (z0, z1)
        lo, hi = min(lo, hi), max(lo, hi)
        cs = soft(outline([(lo, -.0031), (hi, -.0031), (hi, .0031), (lo, .0031)]), .0024, 10)
        # drawn as (z, across), pushed out along the radius
        T = lambda r: np.column_stack([[0, 0, 1.], [0, 1., 0], [-1., 0, 0], [r, 0, 0]])
        m = cs.extrude(.0200).transform(T(.0660)) if near else cs.extrude(.0660 - r0).transform(T(.0660))
        out.append(m.rotate([0, 0, float(a)]))
    return out


# drive end frame: die-cast shell with the front bearing in its middle
wall = slathe([(R0, .0725), (R0, .0905), (.0600, .0965), (.0560, .1010), (.0510, .1035), (.0230, .1045), (.0230, .1010), (.0500, .1000), (.0545, .0965), (.0573, .0905), (.0573, .0725)], r=.0012)
f = join(wall, slathe([(.0150, .1085), (.0243, .1085), (.0262, .0943), (.0150, .0943)], r=.0010), [sz(p, .0725, .0990, .0070, .0066) for p in STUDS], [sz(polar(.0275, a), .0941, .1030, .0050) for a in FOUR], k=.0028)
f = join(f, splate([LUG[0], (-.030, -.050), (.006, -.052)], .0905, .1005, 'xy', .0015, .0005), sz(LUG[0], .0905, .1005, .0125, e=.0015), splate([LUG[1], (-.022, .050), (.010, .052)], .0905, .1005, 'xy', .0015, .0005), sz(LUG[1], .0905, .1005, .0105, e=.0015),
         [srod((*(LUG[0] * .97 + V(s * .009, 0)), .0935), (*(LUG[0] * .72 + V(s * .009, 0)), .0800), .0022) for s in (-1, 1)], k=.0035)
f = thin(cast(f, .0010, .00004), 7000) - cyl((0, 0, .0700), (0, 0, .0890), .0563, n=72) - U(slits(.0785, .1020, .0480, (254, 97)))
f -= U([ext(soft(sector(.0305, .0475, a - 7.6, a + 7.6), .0014, 10), .0960, .1100, 'xy') for a in np.arange(0, 360, 20) + 10.])
front = faced(f, 'alu_rough', cyl((0, 0, .060), (0, 0, .0760), .05905, n=96), box((0, 0, .0645), (.2, .2, .0160)), cyl((0, 0, .080), (0, 0, .1066), .02101, n=64), cyl((0, 0, .1), (0, 0, .12), .0152, n=48), box((0, 0, .1184), (.06, .06, .0200)) ^ cyl((0, 0, .1), (0, 0, .13), .03), turn([(.0232, .1088), (.0262, .1058), (.0262, .1088)], n=64),
              [z_(p, .1003, .1200, .0118) for p in LUG[:1]], [z_(p, .0880, .0907, .0118) for p in LUG[:1]], [z_(LUG[1], .1003, .12, .0098), z_(LUG[1], .0880, .0907, .0098)], z_(LUG[0], .08, .11, .0053), z_(LUG[1], .08, .11, .0043), [z_(polar(.0275, a), .085, .0945, .0062) for a in FOUR], z_((0, 0), .085, .0945, .0275, 64))
front = [(m - U([place(drilled(.005, .0130, .0040), (*p, .0725), rot('x', 180)) for p in STUDS] + [place(drilled(.004, .0080, .0035), (*polar(.0275, a), .0945), rot('x', 180)) for a in FOUR]), t) for m, t in front]
front = lean(front, .56)

# rear frame: the rectifier side. Windows for the winding ends, posts for everything that sits under the cover
wall = slathe([(R0, .0485), (R0, .0320), (.0600, .0255), (.0555, .0200), (.0500, .0170), (.0110, .0170), (.0110, .0205), (.0490, .0205), (.0530, .0235), (.0568, .0300), (.0573, .0340), (.0573, .0485)], r=.0012)
g = join(wall, slathe([(.0110, .0170), (.0222, .0170), (.0218, .0366), (.0110, .0366)], r=.0010), [sz(p, .0240, .0485, .0070) for p in STUDS], k=.0028)
g = join(g, splate([LUG[0], (-.030, -.050), (.006, -.052)], .0300, .0440, 'xy', .0015, .0005), sz(LUG[0], .0300, .0440, .0125, e=.0015), k=.005)
g = join(g, [srod((*polar(.022, a), .0215), (*polar(.054, a), .0225), .0018) for a in (-105, -45, 6, 33, 100, 150, 190, 222)], k=.003)
g = join(g, [sz(p, .0133, .0250, .0056) for p in POST], [sz(p, .0130, .0230, .0042) for p in RS], [sz(p, .0140, .0230, .0036) for p in BS], sz(CB, -.0058, .0230, .0046), k=.0022)
g = thin(cast(g, .0010, .00004), 8000) - cyl((0, 0, .0335), (0, 0, .0500), .0563, n=72) - U(slits(.0425, .0200, .0500, (254,)))
g -= U([ext(soft(sector(.0268, .0425, a - w, a + w), .0014, 10), .01, .03, 'xy') for a, w in ((-71, 7), (-20, 7), (9, 6), (90, 7), (124, 6), (168, 8), (190, 8), (250, 7))])
g -= U([place(ext(soft(outline([(-.0037, -.0052), (.0037, -.0052), (.0037, .0052), (-.0037, .0052)]), .0018, 10), .0100, .0290, 'xy'), (*polar(RL - .0002, a), 0), rot('z', a)) for a in LEAD])
back = faced(g, 'alu_rough', cyl((0, 0, .0450), (0, 0, .060), .05905, n=96), box((0, 0, .0565), (.2, .2, .0160)), cyl((0, 0, .0232), (0, 0, .05), .01751, n=64), cyl((0, 0, 0), (0, 0, .05), .0122, n=48),
              z_((0, 0), .0100, .0172, .0205, 56), box((0, 0, .0400), (.05, .05, .0080)) ^ cyl((0, 0, .0362), (0, 0, .05), .023), [z_(p, .010, .0135, .0050) for p in POST], [z_(p, .0050, .0132, .0038) for p in RS], [z_(p, .0050, .0142, .0032) for p in BS], z_(CB, -.02, -.0056, .0042),
              [z_(p, .0150, .0244, .0066) for p in STUDS], [z_(p, 0, .06, .0029, 20) for p in STUDS], z_(LUG[0], .02, .05, .0070), z_(LUG[0], .02, .0302, .0118), z_(LUG[0], .0438, .05, .0118))
down = lambda d, L, p, z: place(drilled(d, L, d * .85), (*p, z), rot('y', 180))
back = [(m - U([down(.005, .0110, p, .0135) for p in POST] + [down(.004, .0090, p, .0132) for p in RS] + [down(.004, .0085, p, .0142) for p in BS] + [down(.005, .0140, CB, -.0056)]), t) for m, t in back]
back = lean(back, .54)

# stator: stacked sheets, 36 slots, three windings laid as waves; each end turn is a bundle of enamelled wire
Z0, Z1 = .0450, .0760
SLOT = [(.0452, -.0013), (.0470, -.0013), (.0482, -.0023), (.0552, -.0027), (.0558, -.0020), (.0558, .0020), (.0552, .0027), (.0482, .0023), (.0470, .0013), (.0452, .0013)]
turned = lambda P, a: [tuple(rot('z', a)[:2, :2] @ V(*p)) for p in P]
core = disc(.0600, n=108) - disc(.0460, n=108) - merge([outline(turned(SLOT, 10 * i)) for i in range(36)]) - merge([disc(.0031, p, 16) for p in STUDS])
N = 9
sheet = [(.0400, Z0)] + [q for i in range(N) for z in [Z0 + (Z1 - Z0) / N * i] for q in ((.05865, z), (.0590, z + .0004), (.0590, z + (Z1 - Z0) / N - .0004))] + [(.0587, Z1), (.0400, Z1)]
core = (ext(core, Z0, Z1, 'xy') ^ turn(sheet, n=80)) + U([z_(polar(.0590, a), .0490, .0720, .0009, 8) for a in (78, 168, 258, 348)])      # four weld beads hold the stack
liner = merge([grow2(outline(turned(SLOT[1:-1], 10 * i)), -.00012, 4) - grow2(outline(turned(SLOT[1:-1], 10 * i)), -.00042, 4) for i in range(36)])
liner = ext(liner, Z0 - .0012, Z1 + .0012, 'xy')
legs = U([ext(soft(outline(turned([(.0486, -.0016), (.0486, .0016), (.0549, .0020), (.0549, -.0020)], 10 * i)), .0008, 8), Z0 - .0010, Z1 + .0010, 'xy') for i in range(36)])
WR = .00070


def endturn(a0, z0, s):
    """One coil end, three wires deep: leaves the slot at a0 near its bottom, bows out, and dives into the mouth of the slot 30 degrees on, under its neighbours."""
    k = 8
    u = np.linspace(0, 1, k)
    a, r = np.radians(a0 + 30 * (u - .035 * np.sin(2 * np.pi * u) * 1.2)), .0541 - .0054 * u
    h = np.where((u == 0) | (u == 1), -.0010, .0022 + .0066 * np.sin(np.pi * u) ** .75)
    p = np.column_stack([r * np.cos(a), r * np.sin(a), z0 + s * h])
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    e = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    e -= t * np.einsum('ij,ij->i', e, t)[:, None]
    e /= np.linalg.norm(e, axis=1)[:, None]
    b = np.cross(t, e)
    return [pipe(p + b * (q * 2.05 * WR), WR, 5, smooth=False) for q in (-1, 0, 1)]


wind = U(sum([endturn(10 * i, Z1, 1) for i in range(36)] + [endturn(10 * i, Z0, -1) for i in range(36)], []))
side = lambda r, a, t, z: (*(polar(r, a) + polar(1, a + 90) * t), z)                           # t across the lead
leads = []
for a in LEAD:
    leads.append(pipe([side(RL, a, t, z) for t, z in ((-.0030, .0290), (-.0033, .0120), (-.0033, .0040), (-.0019, .0016), (.0019, .0016), (.0033, .0040), (.0033, .0120), (.0030, .0290))], .0009, 8, 3))
    leads += [pipe([side(.0512, a, s * .0034, .0390), side(.0496, a, s * .0032, .0345), side(RL, a, s * .0030, .0300), side(RL, a, s * .0030, .0282)], .0009, 8, 3) for s in (-1, 1)]
leads = U(leads)
sleeve = U([M.batch_hull([cyl(side(RL, a, s * .0030, .0238), side(RL, a, s * .0030, .0300), .0015, n=10) for s in (-1, 1)]) for a in LEAD]) - leads

# rotor: two six-fingered iron poles close over one ring-shaped coil, so the fingers turn into north and south in turn
finger = lambda: M.batch_hull([box((0, 0, 0), (1e-5, 1e-5, 1e-5)).translate([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z]) for s in (-1, 1) for r, a, z in ((.0500, 18.5 * s, .0425), (.0500, 18.5 * s, .0500), (.0345, 17 * s, .0425), (.0345, 17 * s, .0515), (.0500, 7.6 * s, .0790), (.0425, 7.0 * s, .0790))])
star = fillet(merge(disc(.0300, n=48), [outline([polar(.0290, a - 24), polar(.0470, a - 18.5), polar(.0470, a), polar(.0470, a + 18.5), polar(.0290, a + 24)]) for a in range(0, 360, 60)]), .004)
pole = U(plate(star, .0415, .0512, .0009), cyl((0, 0, .0500), (0, 0, .06049), .0176, n=48), ring(finger(), 6))
pole = (pole - turn([(.0177, .0513), (.0352, .0513), (.0352, .0700), (.0415, .0830), (.0177, .0830)], n=72)) ^ turn([(0, .0415), (.0436, .0415), (.0456, .0440), (.0456, .0775), (.0440, .0795), (0, .0795)], n=120)
pole -= U(cyl((0, 0, .04), (0, 0, .07), .00875, n=40), [cyl((*polar(.0225, a), .040), (*polar(.0225, a), .046), .0030, n=16) for a in (30, 210)], [cyl((*polar(.0400, a), .040), (*polar(.0400, a), .0432), .0024, n=14) for a in (0, 120, 240)])      # bore, balancing holes
pole = pole.translate([0, 0, -.0605])                           # own frame: the middle of the pair
turns_ = [q for i in range(13) for z in [-.0076 + .0012 * i] for q in ((.0328, z), (.0333, z + .0004), (.0333, z + .0008))]
fieldw = turn([(.0200, -.0076)] + turns_ + [(.0328, .0080), (.0200, .0080)], n=60)
bob = turn([(.0179, -.0090), (.0342, -.0090), (.0342, -.0079), (.0196, -.0079), (.0196, .0083), (.0342, .0083), (.0342, .0090), (.0179, .0090)], n=72) - U([box((*polar(.0342, a), z), (.0050, .0060, .0030), rot('z', a)) for a in range(0, 360, 60) for z in (-.0088, .0088)])
tape = U([ext(sector(.0333, .0337, a, a + 17), -.0079, .0083, 'xy') for a in (12, 192)])


def fan(n, r0, r1, h, hand, skip=()):
    """Pressed fan: a flat ring with blades bent up out of it, h tall, standing on z = 0."""
    t = .0012
    c = [(r0 + (r1 - r0) * u, hand * 20 * u ** 1.6) for u in np.linspace(0, 1, 6)]
    mid = np.array([polar(r, a) for r, a in c])
    d = np.gradient(mid, axis=0)
    d = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None] * t / 2
    blade = plate(outline(np.vstack([mid + d, (mid - d)[::-1]])), .0002, h, .0003) ^ turn([(0, -.001), (r1 + .001, -.001), (r1 + .001, h * .55), (r1 - .004, h + .001), (0, h + .001)], n=48)
    foot = ear(polar(r1 - .0020, hand * 17), polar(r0 + .001, hand * 2), .0024, .0040, 14)
    step_ = 360 / n
    ang = [step_ * i + (3 if i % 3 == 1 else 0) for i in range(n)]                              # uneven spacing keeps the fan from singing
    base = fillet(merge(disc(r0 + .0015, n=64), [foot.rotate(a) for a in ang]), .0016, 10) - disc(.0095, n=32) - merge([disc(.0022, polar(.0190, a), 14) for a in (15, 135, 255)])
    return plate(base, 0, t, .0002) + U([blade.rotate([0, 0, a]) for a in ang])


fan_r, fan_f = fan(10, .0265, .0430, .0088, 1), fan(12, .0265, .0430, .0088, -1)
shaft = turn([(0, .0142), (.0060, .0142), (.0064, .0146), (.0064, .0230), (.00749, .0234), (.00749, .0362), (.0084, .0366), (.0087, .0404), (.0087, .0806), (.0104, .0812), (.0104, .0936), (.0084, .0940), (.0084, .1275), (.0072, .1284), (0, .1284)], n=48)
shaft += U(cyl((0, 0, -.0015), (0, 0, .015), .0036, n=20), [box((*polar(.00868, a), .0605), (.0007, .0009, .0360), rot('z', a)) for a in range(0, 360, 20)])
shaft += thread(.014, .0015, .1282, .1450, 24)
shaft -= cyl((0, 0, .1330), (0, 0, .15), .0050 / math.cos(math.pi / 6), n=6) + turn([(0, .1440), (.0058, .1440), (.0064, .1452), (0, .1452)], n=24)                 # hex in the end, to hold the shaft still
slip_ = turn([(.0037, -.0012), (.0060, -.0012), (.0068, -.0004), (.0068, .0140), (.0037, .0140)], n=48)
band = lambda a, b: turn([(.0060, a), (.0070, a), (.00715, a + .0003), (.00715, b - .0003), (.0070, b), (.0060, b)], n=64)
bands = U(band(.0002, .0062), band(.0082, .0138))
slip_ -= turn([(.0059, .0001), (.0080, .0001), (.0080, .0063), (.0059, .0063)], n=48) + turn([(.0059, .0081), (.0080, .0081), (.0080, .0139), (.0059, .0139)], n=48)
wave = turn([(.0134, -.0002), (.0168, -.0002), (.0168, .0002), (.0134, .0002)], n=96).refine_to_length(.0022).warp_batch(lambda p: np.column_stack([p[:, 0], p[:, 1], p[:, 2] + .00026 * np.cos(4 * np.arctan2(p[:, 1], p[:, 0]))]))

rim = [(.0300, 0), (.0325, 0), (.0325, .0012), (.03125, .0020)]
g0 = (.0254 - 6 * .00356) / 2
for i in range(6):
    z = g0 + i * .00356
    rim += [(.0311, z + .0004), (.0288, z + .00162), (.0288, z + .00194), (.0311, z + .00316)]
rim += [(.03125, .0234), (.0325, .0242), (.0325, .0254), (.0300, .0254)]
hub = turn(rim + [(.0282, .0252), (.0265, .0235), (.0255, .0165), (.0240, .0152), (.0205, .0148), (.0195, .0135), (.0085, .0135), (.0085, -.0090), (.0112, -.0090), (.0116, -.0086), (.0116, .0020), (.0135, .0050), (.0215, .0068), (.0240, .0040), (.0248, .0004)], n=72)

# rectifier: eight diodes between a grounded plate and a live plate, joined by a moulded block that carries the winding ends
DN, DP = (-97, -45, 7, 59), (-71, -19, 33, 85)                  # diodes pressed into the grounded plate, and into the live one
arc = lambda r0, r1, a0, a1: soft(sector(r0, r1, a0, a1, 40), .0015)
notch = merge([disc(.0056, polar(RL - .0008, a), 20) for a in LEAD])
at3 = lambda A_, r: [disc(r, polar(.0310, a)) for a in A_]
neg = arc(.0218, .0425, -112, 93) - merge(at3(DN, .00478), at3(DP, .0060), [disc(.0036, p, 24) for p in POST], notch)
neg = plate(neg, .0113, .0133, .0003) + U([plate(sector(.0424, .0447, a - 1.6, a + 1.6), .0113, .0133, .0002) for a in np.arange(-108, 92, 5.) if clear(a, LEAD, 9)])
pos = merge(arc(.0228, .0410, -106, 92), ear((.0180, .0430), polar(.034, 66), .0044, .0060)) - merge(at3(DP, .00478), at3(DN, .0032), [disc(.0053, p, 24) for p in POST], notch)
pos = plate(pos, -.0030, -.0010, .0003)
bstud = U(z_((.0180, .0416), -.0010, .0032, .0028), cyl((.0180, .0416, .0011), (.0180, .0508, .0011), .0038, n=28), place(thread(.006, .001, 0, .0175, 14), (.0180, .0506, .0011), frame((0, 1, 0))), turn([(0, 0), (.0060, 0), (.0060, .0012), (0, .0012)], (.0180, .0496, .0011), (0, 1, 0), 28))
block = arc(.0224, .0400, -109, 92) - merge(at3(DN + DP, .0012), [disc(.0037, p, 24) for p in POST], notch)
block = plate(block, .0040, .0068, .0005) + U([z_(p, -.0028, .0111, .0051, 20) - z_(p, -.01, .02, .0037, 16) for p in POST], [turn([(.0012, .0060), (.0032, .0060), (.0026, .0080), (.0012, .0080)], (*polar(.0310, a), 0), n=14) for a in DN])
tb = lambda a, m: place(m, (*polar(.0421, a), .0062), rot('z', a))                                         # x points outward here
block = block + U([tb(a, rbox((0, 0, 0), (.0054, .0104, .0098), .0007, 4)) for a in LEAD]) - U([tb(a, cyl((-.01, 0, 0), (.01, 0, 0), .0024, n=16)) for a in LEAD])
clip = U([tb(a, place(plate([(-.0050, -.0046), (.0050, -.0046), (.0050, .0046), (-.0050, .0046)], 0, .0018, .0002), (.0027, 0, 0), frame((1, 0, 0))) - place(thread(.004, .0007, -.004, .004, 12, inner=True), (0, 0, 0), frame((1, 0, 0)))) for a in LEAD])
bars = U([plate(sector(.0296, .0324, min(a, b), max(a, b), 10), .0034, .0041, .0001) for a, b in ((-97, -58), (-45, -19), (7, 33), (46, 85))], [plate(ear(polar(.0410, a), polar(.0310, a), .0016, .0016, 10), .0034, .0041, .0001) for a in LEAD])
bars = bars - U([z_(polar(.0310, a), 0, .01, .0012, 16) for a in DN + DP]) - U([z_(p, -.01, .02, .0053, 24) for p in POST])
diode = [(turn([(0, 0), (.0045, 0), (.00476, .0003), (.00476, .0021), (.0045, .0024), (.0045, .0040), (.0041, .0040), (.0041, .0032), (0, .0032)], n=36), 'copper'), (turn([(0, .0032), (.0041, .0032), (.0041, .0038), (.0024, .0044), (0, .0044)], n=28), 'black'),
         (U(cyl((0, 0, .0040), (0, 0, .0104), .0008, n=12), cyl((0, 0, .0040), (0, 0, .0052), .0017, n=16)), 'copper')]
dn = [rear((*polar(.0310, a), .0133), x=(*polar(1, a), 0)) for a in DN]                                    # lead toward the cover
dp = [A @ xf((*polar(.0310, a), -.0030), z=(0, 0, 1), x=(*polar(1, a), 0)) for a in DP]                    # lead toward the frame

# regulator: finned aluminium plate over the chip, moulded into one piece with its plug
body = soft(outline([(-.0412, -.0190), (-.0330, -.0340), (-.0212, -.0340), (-.0212, .0062), (-.0290, .0075), (-.0290, .0135), (-.0466, .0135), (-.0476, -.0050)]), .0012)
body = plate(body, .0062, .0129, .0005, 2) - U([z_(p, 0, .02, .0024, 20) for p in RS])
tub = lambda w, t, r: soft(outline([(-w, -t), (w, -t), (w, t), (-w, t)]), r)
shell_ = ext(tub(.0110, .0055, .0016), 0, .0150, 'xy') - ext(tub(.0095, .0040, .0010), .0035, .02, 'xy') + box((0, -.0062, .0100), (.0060, .0016, .0060))
body += place(shell_, (-.0440, .0015, .0085), np.column_stack([[0, 1, 0], [0, 0, -1], [-1, 0, 0]]))
pins = U([box((-.0515, .0015 + y, .0085), (.0110, .0018, .0006)) for y in (-.0066, -.0022, .0022, .0066)])
sink = soft(outline([(-.0402, -.0180), (-.0320, -.0332), (-.0225, -.0332), (-.0225, .0060), (-.0420, .0060), (-.0455, -.0040)]), .0010)
sink = plate(sink, .0040, .0063, .0003) + U([plate([(x - .0005, y0), (x + .0005, y0), (x + .0005, y1), (x - .0005, y1)], -.0042, .0045, .0002) for x, y0, y1 in [(x, -.0252, -.0030) for x in (-.0236, -.0259, -.0282, -.0305)] + [(x, -.0186, .0050) for x in (-.0328, -.0351, -.0374)] + [(-.0397, -.0150, .0050), (-.0420, -.0100, .0050)]])
sink -= U([z_(p, -.01, .02, .0024, 20) + z_(p, -.01, .0040, .0047, 28) for p in RS])

# brush holder: a cup around the slip rings, with two carbon brushes one above the other, each pushed in by its spring
lay2 = lambda P: outline([tuple(bd * a + bn * b) for a, b in P])
BZ = (.0032, .0110)                                             # brush centres along the shaft
tab = lambda p, r: ear(p, bd * (p @ bd) + bn * (p @ bn) * .55, r, r, 20)
hold = plate(soft(merge(lay2([(.0150, -.0066), (.0390, -.0066), (.0390, .0066), (.0150, .0066)]), disc(.0196, n=64)), .0008), -.0024, .0138, .0005, 2) + U([plate(tab(p, .0036), .0112, .0138, .0003) for p in BS])
hold -= z_((0, 0), -.01, .02, .0181, 72) + U([place(box((0, 0, 0), (.0220, .0069, .0049)), (*(bd * .0270), z), rot('z', BR)) for z in BZ]) + U([z_(p, 0, .02, .0023, 18) for p in BS], [place(box((0, 0, 0), (.0110, .0014, .0100)), (*(bd * .0310), -.0030), rot('z', BR))])
pads = U([plate(tab(p, .0033) - disc(.0023, p, 18) - disc(.0197, n=64) - lay2([(.0150, -.0067), (.0390, -.0067), (.0390, .0067), (.0150, .0067)]), .0104, .0112, .0002) for p in BS])
brush = box((0, 0, .01605), (.0065, .0045, .0179)) - cyl((0, -.01, 0), (0, .01, 0), .00719, n=72)          # own frame: z runs out along the brush, the shaft is at 0
tail = bundle(catmull([(0, 0, .0245), (.0004, .0002, .0275), (-.0004, .0004, .0305), (.0003, -.0003, .0335), (0, 0, .0372)], 4), .00020, [(0, 0), (2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1)], 6, 1.)
bspring = spring(.00175, .00022, .0126, 9, 8, 16)
cap = turn([(0, -.0050), (.0180, -.0050), (.0200, -.0042), (.0208, -.0030), (.0209, .0030), (.0198, .0030), (.0198, -.0026), (.0140, -.0028), (.0135, -.0038), (0, -.0038)], n=80)
cap -= place(box((0, 0, 0), (.0200, .0136, .0100)), (*(bd * .0250), .0024), rot('z', BR))

# rear cover: thin pressed cup with cooling louvres, open at the edge for the plug and the charge terminal
cover = turn([(0, -.0068), (.0474, -.0068), (.0512, -.0058), (.0534, -.0030), (.0546, .0060), (.0550, .0168), (.0539, .0168), (.0536, .0062), (.0524, -.0023), (.0504, -.0049), (.0474, -.0058), (0, -.0058)], n=96)
cover += turn([(.0220, -.0068), (.0232, -.0077), (.0250, -.0077), (.0262, -.0068), (.0262, -.0060), (.0220, -.0060)], n=96)
slot = lambda r, a0, a1, w: ext(merge(sector(r - w / 2, r + w / 2, a0, a1), disc(w / 2, polar(r, a0), 14), disc(w / 2, polar(r, a1), 14)), -.02, .0, 'xy')
cover -= U([slot(r, a, b, .0024) for a, b, Q in ((-70, -20, (.0300, .0345, .0425)), (8, 56, (.0300, .0345, .0425)), (178, 246, (.0300, .0345, .0390)), (90, 130, (.0300, .0425))) for r in Q])
cover -= U([z_(p, -.02, .0, .0029, 24) for p in POST + [CB]], cyl((.0180, .030, .0011), (.0180, .06, .0011), .0066, n=32), box((.0180, .0520, .0111), (.0132, .02, .0200)), box((-.0520, .0015, .0110), (.02, .0236, .0170)), z_((0, 0), -.02, 0, .0070, 40))
end2 = CB + V(.0140, .0040)
link = plate(ear(CB, end2, .0060, .0055) - disc(.0029, CB, 20) - disc(.0026, end2, 20), -.0080, -.0069, .0002)
insul = turn([(.0034, 0), (.0062, 0), (.0062, .0034), (.0088, .0038), (.0088, .0052), (.0066, .0058), (.0064, .0078), (.0056, .0085), (.0034, .0085)], n=48)
boot = rbox((0, 0, 0), (.0068, .0098, .0100), .0014, 16) + rbox((0, 0, .0010), (.0088, .0120, .0018), .0008, 12) - box((0, 0, 0), (.0021, .0087, .03))
seal = plate(disc(.0200, n=72) - disc(.0080, n=56) - merge([disc(.0030, polar(.0205, a), 20) for a in (30, 210)]), 0, .0009, .0002)
bush = turn([(.0053, 0), (.00695, 0), (.00695, .0138), (.0053, .0138)], n=40) - box((.006, 0, .007), (.004, .0012, .03))
retain = plate(fillet(merge(disc(.0245, n=64), [ear(polar(.0275, a), (0, 0), .0050, .0100) for a in FOUR]), .003) - disc(.0162, n=56) - merge([disc(.0022, polar(.0275, a), 18) for a in FOUR]), .0932, .0944, .0002)
m4 = lambda L_: screwbolt(.004, L_, head='pan', n=12)
n5 = hexnut(.005, n=14)

a = 'alternator'
# main line, front to back
L('alt_nut', 'Pulley nut', a, (hexnut(.014, .0015, .022, .0120, n=32), 'steel'), A @ xf((0, 0, .1293)), out=ax(.080), thread=(.014, .0015, .012), fits='alt_shaft', fn='Holds the pulley on the rotor shaft.', note='Torque from Toyota. Size by eye.')
L('alt_pulley', 'Pulley', a, (hub, 'machined'), A @ xf((0, 0, .1158)), out=ax(.042), src='der', fits='alt_shaft', fn='Driven by the belt from the crankshaft. Its six grooves grip the ribs of the belt.', note='The 65 mm size and the six grooves come from a parts catalog. The rest is by eye.')
L('alt_frame_front', 'Drive end frame', a, front, A, out=ax(0), fn='Front half of the housing. It carries the front bearing, and its slots let the fans move air through.', note='Shape follows Toyota’s exploded drawing by eye.')
L('alt_stud', 'Housing stud', a, (stud(.005, .0125, .0420, .0110, n=12), 'steel'), [rear((*p, .0725)) for p in STUDS], out=[ax(-.058, *(p * .40)) for p in STUDS], via=[ax(-.058)], thread=(.005, .0008, .0125), fits='alt_frame_front', fn='Four of these stand in the front half and clamp the two halves around the stator.', note='By eye.')
L('alt_bearing_front', 'Front bearing', a, bearing(.0085, .0210, .0120, shield=True), A @ xf((0, 0, .1005)), out=ax(-.036), fits='alt_frame_front alt_shaft', fn='Carries the pulley end of the rotor. It is sealed and greased for life.', note='Size by eye.')
L('alt_retainer', 'Bearing retainer', a, (retain, 'steel'), A, out=ax(-.048), fn='Keeps the front bearing from creeping out of the frame.', note='By eye.')
L('alt_retainer_screw', 'Retainer screw', a, (m4(.0080), 'steel'), [rear((*polar(.0275, q), .0932)) for q in FOUR], out=ax(-.062), thread=(.004, .0007, .007), fits='alt_frame_front', fn='Four small screws clamp the retainer to the frame.', note='By eye.')
L('alt_stator', 'Stator', a, [(core, 'dark_steel'), (liner, 'aged'), (legs, 'copper'), (wind, 'copper'), (leads, 'copper'), (sleeve, 'aged')], A, out=ax(-.096), fn='Three windings laid in a ring of stacked steel sheets. The magnet turning inside them makes alternating current.', note='Slot count and wire size are the usual ones for this type, not measured.')
# the rotor, spread out below the main line. It must first slide all the way out of the stator
CLEAR = [ax(-.152), ax(-.152, 0, -.142)]
low = lambda dz: dict(out=ax(dz - .072, 0, -.142), via=CLEAR)
L('alt_shaft', 'Rotor shaft', a, (shaft, 'steel'), A, **low(.075), fits='alt_pole alt_slip alt_fan_front alt_fan_rear', fn='Carries the whole rotor in two bearings. The hex hole in its end holds it still while the pulley nut is turned.', note='By eye.')
L('alt_fan_front', 'Front fan', a, (fan_f, 'steel'), A @ xf((0, 0, .0795)), **low(-.034), fits='alt_pole', fn='Throws hot air out through the slots of the front half.', note='Blade count by eye.')
L('alt_pole', 'Rotor pole', a, (pole, 'iron'), [A @ xf((0, 0, .0605)), A @ xf((0, 0, .0605), R=rot('x', 180) @ rot('z', 30))], out=[ax(-.184, 0, -.142), ax(-.130, 0, -.142)], via=CLEAR, fits='alt_field alt_fan_rear', fn='Two iron stars wrap their six fingers around the coil. One becomes all north poles and the other all south.', note='Twelve fingers in all, the usual number for this type. Shape by eye.')
L('alt_field', 'Field coil', a, [(bob, 'white'), (fieldw, 'copper'), (tape, 'aged')], A @ xf((0, 0, .0605)), **low(-.085), fn='A small current through this coil makes the rotor a magnet. More current means more output.', note='Toyota gives 2.7 to 3.1 ohms. Shape by eye.')
L('alt_fan_rear', 'Rear fan', a, (fan_r, 'steel'), rear((0, 0, .0415)), **low(-.136), fn='Cools the windings and the diodes.', note='Blade count by eye.')
L('alt_bearing_rear', 'Rear bearing', a, bearing(.0075, .0175, .0110, shield=True), A @ xf((0, 0, .0299)), **low(-.150), fits='alt_shaft alt_frame_rear', fn='Carries the rear end of the rotor.', note='Size by eye.')
L('alt_slip', 'Slip rings', a, [(slip_, 'black'), (bands, 'copper')], A, **low(-.158), src='der', fn='Two copper rings carry current to the turning coil. The brushes rub on them.', note='The diameter is Toyota’s: 14.2 to 14.4 mm when new, 12.8 mm at the least. Drawn 14.3 mm. The rest is by eye.')
# rear half
L('alt_wave', 'Alternator washer', a, (wave, 'steel'), A @ xf((0, 0, .0238)), out=ax(-0.136), fits='alt_bearing_rear alt_frame_rear', fn='A wavy spring washer. It keeps the rear bearing from rattling end to end.', note='Shown in Toyota’s drawing. Size by eye.')
L('alt_frame_rear', 'Rectifier end frame', a, back, A, out=ax(-0.178), fits='alt_bearing_rear', fn='Rear half of the housing. It carries the rear bearing and everything under the rear cover.', note='Shape follows Toyota’s exploded drawing by eye.')
L('alt_bush', 'Mounting ear sleeve', a, (bush, 'steel'), rear((*LUG[0], .0439)), out=ax(-0.214), fits='alt_frame_rear', fn='A split steel sleeve in the rear ear. It slides as the pivot bolt is tightened, so the ears are not strained.', note='By eye.')
L('alt_stud_nut', 'Housing nut', a, (n5, 'steel'), [rear((*p, .0244)) for p in STUDS], out=ax(-0.2), thread=(.005, .0008, .0045), fits='alt_stud', fn='Four nuts hold the two housing halves together.', note='Torque from Toyota.')
L('alt_seal', 'Seal plate', a, (seal, 'black'), A @ xf((0, 0, .0163)), out=ax(-0.206), fn='Keeps brush dust and dirt away from the rear bearing.', note='Named in Toyota’s procedure. Shape by eye.')
L('alt_lead_boot', 'Rubber insulator', a, (boot, 'rubber'), [rear((*polar(RL, q), .0182), x=(*polar(1, q), 0)) for q in LEAD], out=ax(-0.215), fits='alt_stator alt_frame_rear', fn='Four of these keep the winding ends off the metal frame.', note='Shape from Toyota’s sketch, by eye.')
L('alt_post', 'Cover post', a, (stud(.005, .0100, .0191, .0080, n=12, r=.0035), 'steel'), [rear((*p, .0133)) for p in POST], out=ax(-0.224), thread=(.005, .0008, .010), fits='alt_frame_rear', fn='Three posts stand on the rear half. The rectifier sits on them and the cover is nutted to them.', note='By eye.')
# rectifier
L('alt_rect_neg', 'Grounded heat plate', a, (neg, 'alu'), A, out=ax(-0.25), fits='alt_diode_neg', fn='Cools four diodes and joins them to the metal of the housing.', note='By eye.')
L('alt_diode_neg', 'Diode, ground side', a, diode, dn, out=ax(-0.26), fits='alt_rect_neg alt_rect_block', fn='A one-way valve for current. Eight of them turn alternating current into the direct current the van uses.', note='Toyota tests eight, on four terminals. Size by eye.')
L('alt_rect_block', 'Rectifier terminal block', a, [(block, 'black'), (clip, 'brass'), (bars, 'brass')], A, out=ax(-0.274), fits='alt_diode_neg alt_diode_pos', fn='Joins each winding end to its pair of diodes.', note='By eye.')
L('alt_diode_pos', 'Diode, live side', a, None, dp, same='alt_diode_neg', out=ax(-0.283), fits='alt_rect_pos alt_rect_block', fn='The other four diodes, facing the other way.', note='Size by eye.')
L('alt_rect_pos', 'Live heat plate and charge terminal', a, [(pos, 'alu'), (bstud, 'copper')], A, out=ax(-0.294), fits='alt_diode_pos', fn='Collects the direct current. The battery cable bolts to the big stud.', note='By eye.')
L('alt_rect_screw', 'Rectifier screw', a, None, [A @ xf((*polar(RL + .0010, q), .0062), z=(*polar(1, q), 0)) for q in LEAD], out=[ax(-.262, *polar(.026, q)) for q in LEAD], via=[.014], same='alt_retainer_screw', thread=(.004, .0007, .0075), fits='alt_stator alt_rect_block', fn='Each one clamps a winding end to the rectifier.', note='Torque from Toyota.')
# regulator, brushes, cover
L('alt_regulator', 'Voltage regulator', a, [(body, 'black'), (sink, 'alu'), (pins, 'brass')], A, out=ax(-0.324), fn='Watches the voltage and turns the rotor’s magnet up or down to hold it steady.', note='Finned plate and side plug follow Toyota’s sketch by eye.')
L('alt_reg_screw', 'Regulator screw', a, (m4(.0120), 'steel'), [rear((*p, .0040)) for p in RS], out=ax(-0.342), thread=(.004, .0007, .0032), fits='alt_frame_rear', fn='Three screws hold the regulator.', note='Torque from Toyota.')
L('alt_brush_holder', 'Brush holder', a, [(hold, 'black'), (pads, 'brass')], A, out=ax(-0.324), fn='Guides the two brushes onto the slip rings.', note='Shape follows Toyota’s drawing by eye.')
L('alt_brush', 'Brush', a, [(brush, 'friction'), (tail, 'copper')], [A @ xf((0, 0, z), z=(*bd, 0), x=(*bn, 0)) for z in BZ], out=ax(-.324, *(bd * .034)), src='der', fits='alt_brush_holder alt_brush_spring alt_slip', fn='A block of soft carbon that feeds current to a slip ring. It wears down over the years.', note='How far it stands out is Toyota’s: 9.5 to 11.5 mm when new, 1.5 mm at the least. Drawn 10.5 mm. Width and thickness are by eye.')
L('alt_brush_spring', 'Brush spring', a, (bspring, 'steel'), [A @ xf((*(bd * .0252), z), z=(*bd, 0), x=(*bn, 0)) for z in BZ], out=ax(-.324, *(bd * .048)), fits='alt_brush_holder alt_brush', fn='Presses the brush onto its ring.', note='By eye.')
L('alt_brush_screw', 'Brush holder screw', a, None, [rear((*p, .0104)) for p in BS], same='alt_reg_screw', out=ax(-0.346), thread=(.004, .0007, .0074), fits='alt_frame_rear', fn='Two screws hold the brush holder.', note='Torque from Toyota.')
L('alt_brush_cover', 'Brush holder cover', a, (cap, 'rubber'), A, out=ax(-0.364), fn='Keeps water and dust off the brushes.', note='Named in Toyota’s drawing. Shape by eye.')
L('alt_cover', 'Rear end cover', a, (cover, 'alu'), A, out=ax(-0.394), fn='Covers the electrical parts. Its slots let cooling air in.', note='Shape follows Toyota’s drawing by eye.')
L('alt_plate_terminal', 'Plate terminal', a, (link, 'steel'), A, out=ax(-0.41), fn='A small grounding tab under the cover bolt.', note='Named in Toyota’s procedure. Shape by eye.')
L('alt_cover_nut', 'Cover nut', a, None, [rear((*p, -.0068)) for p in POST], same='alt_stud_nut', out=ax(-0.416), thread=(.005, .0008, .0045), fits='alt_post', fn='Three nuts hold the rear cover.', note='Torque from Toyota.')
L('alt_cover_bolt', 'Cover bolt', a, (screwbolt(.005, .0140, n=16), 'steel'), rear((*CB, -.0080)), out=ax(-0.426), thread=(.005, .0008, .010), fits='alt_frame_rear', fn='The one bolt among the three nuts of the cover.', note='Torque from Toyota. Size by eye.')
up = np.array([0, 1, 0])
L('alt_terminal_insulator', 'Terminal insulator', a, (insul, 'black'), A @ xf((.0180, .0512, .0011), z=(0, 1, 0)), out=ax(-.394, 0, .022), via=[ax(0, 0, .022)], fits='alt_rect_pos', fn='Keeps the live charge terminal off the cover.', note='Named in Toyota’s procedure. Shape by eye.')
L('alt_terminal_nut', 'Terminal nut', a, (hexnut(.006, n=18), 'steel'), A @ xf((.0180, .0597, .0011), z=(0, 1, 0)), out=ax(-.394, 0, .040), via=[ax(0, 0, .040)], thread=(.006, .001, .0054), fits='alt_rect_pos', fn='Holds the insulator on the charge terminal.', note='Torque from Toyota.')

q = 'RM917E 19-'
step(a, ['alt_nut'], 'Hold the rotor shaft still through the hex in its end and undo the pulley nut.', back='Spin the nut on by hand, hold the shaft and tighten.', tool='Alternator pulley tool', torque=(111,), care='Loosen it by no more than half a turn at first, or the shaft can be damaged.', src=q + '8')
step(a, ['alt_pulley'], 'Slide the pulley off the shaft.', back='Slide the pulley onto the shaft.', src=q + '8')
step(a, ['alt_terminal_nut'], 'Undo the nut on the charge terminal.', back='Tighten the nut on the charge terminal.', tool='10 mm socket', torque=(4.1,), src=q + '9')
step(a, ['alt_terminal_insulator'], 'Lift off the terminal insulator.', back='Fit the terminal insulator.', src=q + '9')
step(a, ['alt_cover_bolt', 'alt_cover_nut'], 'Undo the bolt and the three nuts of the rear cover.', back='Tighten the three nuts, then the bolt to 3.9 N·m.', tool='8 mm socket', torque=(4.4,), src=q + '9')
step(a, ['alt_plate_terminal'], 'Take off the plate terminal.', back='Lay the plate terminal in place.', src=q + '9')
step(a, ['alt_cover'], 'Pull off the rear end cover.', back='Fit the rear end cover over the three posts.', src=q + '9')
step(a, ['alt_brush_cover'], 'Pull the cover off the brush holder.', back='Fit the brush holder cover.', src=q + '9')
step(a, ['alt_brush_screw'], 'Undo the two brush holder screws.', back='Tighten the two brush holder screws.', tool='Cross-head screwdriver', torque=(2.0,), src=q + '9')
step(a, ['alt_brush_holder', 'alt_brush', 'alt_brush_spring'], 'Lift out the brush holder. The two brushes and their springs come with it.', back='Push the brushes back, then slide the holder over the slip rings.', care='Watch which way round the holder goes.', src=q + '9')
step(a, ['alt_reg_screw'], 'Undo the three regulator screws.', back='Tighten the three regulator screws.', tool='Cross-head screwdriver', torque=(2.0,), src=q + '9')
step(a, ['alt_regulator'], 'Lift out the voltage regulator.', back='Set the voltage regulator in place.', src=q + '9')
step(a, ['alt_rect_screw'], 'Undo the four screws that clamp the winding ends.', back='Press the rectifier down while tightening the four screws.', tool='Cross-head screwdriver', torque=(2.9,), src=q + '9')
step(a, ['alt_rect_pos', 'alt_diode_pos', 'alt_rect_block', 'alt_diode_neg', 'alt_rect_neg'], 'Lift off the rectifier. It is one unit; here it is spread out to show the eight diodes.', back='Set the rectifier over the three posts.', src=q + '9')
step(a, ['alt_post'], 'Screw out the three cover posts.', back='Screw the three cover posts into the rear half.')
step(a, ['alt_lead_boot'], 'Pull the four rubber insulators off the winding ends.', back='Push the four rubber insulators onto the winding ends.', care='They only fit one way round.', src=q + '9')
step(a, ['alt_seal'], 'Take off the seal plate.', back='Fit the seal plate.', src=q + '9')
step(a, ['alt_stud_nut'], 'Undo the four nuts that hold the two halves together.', back='Tighten the four nuts. The one that carries a cord clip gets 5.4 N·m.', tool='8 mm socket', torque=(4.5,), src=q + '9')
step(a, ['alt_frame_rear'], 'Draw the rear half off the bearing with a puller.', back='Press the rear half on slowly, with a 17 mm socket on the bearing seat.', tool='Bearing puller', src=q + '9')
step(a, ['alt_bush'], 'Push the split sleeve out of the rear mounting ear.', back='Push the split sleeve into the rear mounting ear.')
step(a, ['alt_wave'], 'Take the wavy washer off the rear bearing.', back='Lay the wavy washer on the rear bearing.', src=q + '9')
step(a, ['alt_slip', 'alt_bearing_rear', 'alt_fan_rear', 'alt_pole', 'alt_field', 'alt_fan_front', 'alt_shaft'], 'Lift the rotor out of the front half. The factory presses it together; here it is spread out to show what is inside.', back='Set the rotor into the front bearing.', care='Do not drop the rotor.', src=q + '9')
step(a, ['alt_stator'], 'Draw the stator out of the front half.', back='Press the stator into the front half.', care='Toyota leaves the stator in the front half and sells them as one.')
step(a, ['alt_stud'], 'Screw the four studs out of the front half.', back='Screw the four studs into the front half.')
step(a, ['alt_retainer_screw'], 'Undo the four retainer screws.', back='Tighten the four retainer screws.', tool='Cross-head screwdriver')
step(a, ['alt_retainer'], 'Lift off the bearing retainer.', back='Fit the bearing retainer.')
step(a, ['alt_bearing_front'], 'Press the front bearing out of the frame.', back='Press the new front bearing in, pushing on its outer ring only.', tool='Press')
step(a, ['alt_frame_front'], 'What is left is the drive end frame.', back='Start with the bare drive end frame.')

linked(a, 'nut=pulley_nut pulley frame_front=drive_frame stud=drive_frame bearing_front=front_bearing retainer=front_bearing retainer_screw=front_bearing stator shaft=rotor fan_front=rotor pole=rotor field=rotor fan_rear=rotor slip=rotor bearing_rear=rotor wave=washer frame_rear=rect_frame bush=rect_frame post=rect_frame stud_nut=rect_frame_nut seal=seal_plate lead_boot=lead_insulator rect_neg=rectifier diode_neg=rectifier rect_block=rectifier diode_pos=rectifier rect_pos=rectifier rect_screw=rectifier_screw regulator reg_screw=regulator_screw brush_holder brush=brush_holder brush_spring=brush_holder brush_screw brush_cover cover=rear_cover cover_nut=rear_cover_nut plate_terminal cover_bolt=plate_terminal_bolt terminal_insulator terminal_nut')

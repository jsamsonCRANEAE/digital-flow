"""Alternator, opened up. Pieces, order and torques follow Toyota's overhaul pages (RM917E 19-7 to 19-13). Drawn along the shaft: z = 0 near the rear cover, the pulley at the far end; x to the right and y up as seen from the pulley with the charge stud up.

Toyota prints no outside size. Body, studs, ears and pulley follow the unit on the engine in RM915E 14-141 (A62387), scaled by the block's stud holes, good to about 2 %. The inside is arranged as on RM917E 19-7, whose scale comes from the 14.3 mm slip ring, and sized to fit that body. The place of every piece at the rear comes from laying 19-10, 19-11 and 19-12 over each other. Retainer, seal plate, bearing covers, washer, plate terminal, cord clip and wire clamp follow the manual of the 2002 Camry for Australia (ACRM033V2 19-43 to 19-55), a third unit for the same engine."""
from acc_tools import *

TURN = -13 - LEAN                                               # how far the unit is turned on the engine: 13 degrees in the front view on RM915E 14-141, and the lean of the engine in the car
FAR = 1.02                                                      # two listed belts ask for every distance from the crankshaft to be 2 percent larger than the scale that the block's stud holes give on that view
A = xf((-.107 - .2734 * FAR, .2767 + PDY, .470 + .1296 * FAR), R=FY @ rot('z', TURN))      # x forward, y up, z toward the belts, straight away from the crankshaft at (-.107, .470). From the same view, good to about 3 mm; in line with the crank pulley
rear = lambda p, x=None: A @ xf(p, z=(0, 0, -1), x=x)           # for what comes off toward the gearbox end
ax = lambda dz, dx=0., dy=0.: A[:3, :3] @ V(dx, dy, dz)         # a move given in the unit's own directions
asm('alternator', 'Alternator', 'Makes the electricity for the van while the engine runs, and keeps the battery charged.', unit=True, note='Pieces, order and torques follow Toyota’s overhaul pages for this engine. Body, ears, studs, side plate, charge stud and pulley are measured on Toyota’s picture of the unit on the engine (RM915E 14-141), good to about 2 percent. So is its place. Its distance from the crankshaft was made 2 percent, 6 mm, larger than that view gives, because two listed belts ask for it (their lengths come from search excerpts); the number printed on the van’s belt settles it. The inside is arranged as on RM917E 19-7, the unit Toyota opens up, and sized to fit that body. The small pieces at the bearings, the plate terminal and the clip for the wire are shaped as in Toyota’s manual of the 2002 Camry for Australia with this engine (ACRM033V2 19-43 to 19-55), the only one that shows them clearly. Only the slip rings and brushes have published sizes.')

R0, STUDS = .0670, [polar(.0655, a) for a in (45, 135, 225, 315)]                          # frame radius, and the four studs outside the stator that clamp the frames together: both from the front view on RM915E 14-141
JOINT = .0480                                                   # where the two halves meet
LEAD = (158, 206, 268, 332)                                     # the four screws that clamp the winding ends; each end comes up a little before its screw
POST = [polar(.0340, 132.5), polar(.0290, -15), polar(.0288, 238.5)]                        # posts that carry the rectifier and the rear cover
LUG = [polar(.0822, 186.4), polar(.0963, 312.2)]                # pivot ear, adjusting ear: both from the front view on RM915E 14-141
EARZ = (.0850, .0990, .0210, .0330, .0500, .0750)               # pivot ear of the front half, of the rear half, adjusting ear
RL, LT = .0515, -.0090                                          # how far out they are, and how far before the screw the winding end comes up
BR = 93                                                         # which way the brushes point
bd, bn = polar(1, BR), polar(1, BR - 90)                        # along the brushes, and across them
rn, rt = polar(1, 35), polar(1, 125)                            # the regulator: outward, and along its long side
RS = [rn * .0335 - rt * .0270, rn * .0335 + rt * .0270, rn * .0245 - rt * .0020]            # regulator screws
BS = [V(-.0145, .0170), rn * .0225 + rt * .0107]                # brush holder screws
CB = polar(.0405, 239)                                          # the one bolt of the rear cover
CS_ = V(-.0235, .0011)                                          # charge stud: x, z
SCR = [polar(RL, a) for a in LEAD]
END_ = [polar(RL, a) + polar(1, a + 90) * LT for a in LEAD]     # where the winding ends come through the rear frame
FOUR = (45, 135, 225, 315)
RSC = .0265                                                     # the retainer screws stand on a square of 37.5 mm
SD = 185                                                        # the tab of the seal plate points between two posts
SEAL = soft(merge(disc(.0190, n=72), outline([tuple(rot('z', SD)[:2, :2] @ V(x, y)) for x, y in ((0, -.0181), (.0128, -.0173), (.0134, -.0120), (.0232, -.0114), (.0232, .0114), (.0134, .0120), (.0128, .0173), (0, .0181))])), .0006)
clear = lambda a, L, w: min(abs((a - b + 180) % 360 - 180) for b in L) > w
angs = [q + 9 * k for q in (0, 90, 180, 270) for k in range(-3, 4)]                          # seven slots between two studs
z_ = lambda p, a, b, r, n=28: cyl((p[0], p[1], a), (p[0], p[1], b), r, n=n)                 # a round bar along the shaft
sz = lambda p, a, b, r, r1=None, e=.0008: scyl((p[0], p[1], a), (p[0], p[1], b), r, r1, e)


swell = lambda p, a, b: splate([p * 1.075 + V(-p[1], p[0]) * .05, p * 1.075 - V(-p[1], p[0]) * .05, *[rot('z', q)[:2, :2] @ p * .88 for q in (-13, 13)]], a, b, 'xy', .0015)       # the body swells out around each stud


def slits(z0, z1, r0, skip, w=.0027):
    """Cooling slots round the side of a frame, left out under the ears. Their corners are round."""
    cs = soft(outline([(z0, -w), (z1, -w), (z1, w), (z0, w)]), w * .8, 10)
    m = cs.extrude(.0730 - r0).transform(np.column_stack([[0, 0, 1.], [0, 1., 0], [-1., 0, 0], [.0730, 0, 0]]))
    return [m.rotate([0, 0, float(a)]) for a in angs if not any(lo < a % 360 < hi for lo, hi in skip)]


# drive end frame: a deep die-cast shell that covers the stator, with the front bearing in its middle
wall = slathe([(R0, JOINT - .0020), (R0, .0985), (.0654, .1035), (.0627, .1065), (.0583, .1075), (.0230, .1080), (.0230, .1045), (.0540, .1040), (.0588, .1005), (.0610, .0955), (.0610, JOINT - .0020)], r=.0010)
f = join(wall, slathe([(.0176, .1150), (.0243, .1150), (.0262, .1008), (.0176, .1008)], r=.0010), [sz(p, JOINT - .0020, .0800, .0066) for p in STUDS], [sz(p, .0705, .1040, .0098, .0094, .0012) for p in STUDS], [swell(p, JOINT - .0020, .0600) for p in STUDS[1:]], [sz(polar(RSC, a), .1006, .1095, .0050) for a in FOUR], [srod((*polar(.026, a), .1062), (*polar(.058, a), .1055), .0026) for a in FOUR], k=.0028)
e0, e1, e2, e3, e4, e5 = EARZ
f = join(f, splate([LUG[0], polar(.0685, 141), polar(.054, 184), polar(.0685, 224)], e0, e1, 'xy', .0015, .0005), sz(LUG[0], e0, e1, .0130, e=.0015), k=.004)
f = join(f, splate([LUG[1], polar(.0770, 331), polar(.0700, 351), polar(.054, 320), polar(.0655, 293)], e4, e5, 'xy', .0020, .0005), sz(LUG[1], e4, e5, .0122, e=.0018), k=.004)
f = thin(cast(f, .0010, .00004), 9000) - turn([(0, .0838), (.0610, .0838), (.0610, .0953), (.0582, .1002), (.0545, .1026), (0, .1026)], n=96) - U(slits(.0700, .1035, .0500, ((142, 232),)))
f -= U([ext(soft(sector(.0318, .0538, a - 2.8, a + 2.8), .0011, 10), .0980, .1200, 'xy') for a in angs] + [z_(polar(.0430, a), .1040, .12, .0016, 14) for a in FOUR])
front = faced(f, 'alu_rough', cyl((0, 0, .040), (0, 0, .0842), .06172, n=120), box((0, 0, .0380), (.24, .24, .0200)), cyl((0, 0, .080), (0, 0, .1131), .02101, n=64), cyl((0, 0, .1), (0, 0, .13), .0185, n=56), box((0, 0, .1249), (.06, .06, .0200)) ^ cyl((0, 0, .1), (0, 0, .14), .03), turn([(.0232, .1153), (.0262, .1123), (.0262, .1153)], n=64),
              z_(LUG[0], e1 - .0002, .12, .0118), z_(LUG[0], .0700, e0 + .0002, .0118), z_(LUG[1], e5 - .0002, .0990, .0110), z_(LUG[0], .06, .12, .0053), [z_(polar(RSC, a), .085, .1010, .0062) for a in FOUR], z_((0, 0), .085, .1010, .0275, 64), [z_(p, .1036, .12, .0098) for p in STUDS],
              n=8000, holes=[z_(p, JOINT + .0135, .12, .0030, 24) for p in STUDS] + [tap_in(A, xf((*p, JOINT), z=(0, 0, -1)), .005, .0130) for p in STUDS] + [tap_in(A, xf((*polar(RSC, a), .1010), z=(0, 0, -1)), .004, .0080) for a in FOUR] + [tap_in(A, xf((*LUG[1], e5)), .008, e5 - e4 + .0010)])

# rear frame: the rectifier side. Windows for the winding ends, posts for everything that sits under the cover, and a cradle for the charge stud
wall = slathe([(R0, JOINT + .0020), (R0, .0320), (.0648, .0255), (.0600, .0200), (.0540, .0170), (.0110, .0170), (.0110, .0205), (.0530, .0205), (.0573, .0235), (.0606, .0300), (.0610, .0340), (.0610, JOINT + .0020)], r=.0012)
g = join(wall, slathe([(.0110, .0170), (.0222, .0170), (.0218, .0366), (.0110, .0366)], r=.0010), [sz(p, .0240, JOINT + .0020, .0070) for p in STUDS], [swell(p, .0300, JOINT + .0020) for p in STUDS[1:]], k=.0028)
g = join(g, splate([LUG[0], polar(.0625, 146), polar(.054, 186), polar(.0625, 224)], e2, e3, 'xy', .0015, .0005), sz(LUG[0], e2, e3, .0128, e=.0015), k=.004)
g = join(g, [srod((*polar(.022, a), .0215), (*polar(.058, a), .0225), .0018) for a in (-22, 8, 45, 90, 118, 150, 186, 228, 275, 300)], k=.003)
g = join(g, [sz(p, .0133, .0250, .0056) for p in POST], [sz(p, .0080, .0230, .0043) for p in RS], sz(CB, -.0047, .0230, .0046), sbox((CS_[0], .0627, .0080), (.0326, .0032, .0360), .0010), k=.0022)
g = thin(cast(g, .0010, .00004), 9500) - turn([(.0540, .0222), (.0573, .0240), (.0606, .0303), (.0610, .0343), (.0610, .0440), (.0540, .0440)], n=96) - U(slits(.0225, .0420, .0500, ((142, 232), (100, 128))))
g -= U([ext(soft(sector(.0250, .0420, a - w, a + w), .0014, 10), .01, .03, 'xy') for a, w in ((172, 9), (216, 7), (260, 9), (288, 8), (314, 8), (28, 9), (62, 7), (104, 8))]) - U([z_(p, 0, .04, .0044) for p in RS])
g -= U([place(ext(soft(outline([(-.0037, -.0052), (.0037, -.0052), (.0037, .0052), (-.0037, .0052)]), .0018, 10), .0100, .0350, 'xy'), (*p, 0), rot('z', a)) for p, a in zip(END_, LEAD)])
g -= U(cyl((CS_[0], .04, CS_[1]), (CS_[0], .08, CS_[1]), .0127, n=48), box((CS_[0], .06, CS_[1] - .0100), (.0254, .04, .0200)))
down = lambda d, L, p, z: tap_in(A, xf((*p, z), z=(0, 0, -1)), d, L)
back = faced(g, 'alu_rough', cyl((0, 0, .0430), (0, 0, .060), .06165, n=96), box((0, 0, JOINT + .0100), (.2, .2, .0200)), cyl((0, 0, .0232), (0, 0, .05), .01751, n=64), cyl((0, 0, 0), (0, 0, .05), .0122, n=48),
              z_((0, 0), .0100, .0172, .0205, 56), ext(grow2(SEAL, .0004), .0100, .0172, 'xy'), box((0, 0, .0400), (.05, .05, .0080)) ^ cyl((0, 0, .0362), (0, 0, .05), .023), [z_(p, .010, .0135, .0050) for p in POST], [z_(p, .0, .0082, .0037) for p in RS], z_(CB, -.02, -.0045, .0042),
              [z_(p, .0150, .0244, .0070) for p in STUDS], [z_(p, 0, .06, .0029, 20) for p in STUDS], z_(LUG[0], .01, .05, .0070), z_(LUG[0], .01, e2 + .0002, .0118), z_(LUG[0], e3 - .0002, .05, .0118),
              n=8500, holes=[down(.005, .0110, p, .0135) for p in POST] + [down(.004, .0090, p, .0082) for p in RS] + [down(.005, .0140, CB, -.0045)])

# stator: stacked sheets, 36 slots, three windings laid as waves; each end turn is a bundle of enamelled wire
Z0, Z1 = .0440, .0840
GR = 1.044                                                      # the core is this much wider than the opened unit in RM917E 19-7, so it fills the body and stays clear of the studs
SLOT = [(x * GR, y) for x, y in ((.0452, -.0013), (.0470, -.0013), (.0482, -.0023), (.0552, -.0027), (.0558, -.0020), (.0558, .0020), (.0552, .0027), (.0482, .0023), (.0470, .0013), (.0452, .0013))]
smooth_ = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
turned = lambda P, a: [tuple(rot('z', a)[:2, :2] @ V(*p)) for p in P]
core = disc(.0626, n=108) - disc(.0480, n=108) - merge([outline(turned(SLOT, 10 * i)) for i in range(36)])
N = 9
sheet = [(.0400, Z0)] + [q for i in range(N) for z in [Z0 + (Z1 - Z0) / N * i] for q in ((.06125, z), (.0616, z + .0004), (.0616, z + (Z1 - Z0) / N - .0004))] + [(.0613, Z1), (.0400, Z1)]
core = (ext(core, Z0, Z1, 'xy') ^ turn(sheet, n=80)) + U([z_(polar(.0609, a), .0490, .0790, .0007, 8) for a in (78, 168, 258, 348)])      # four weld beads hold the stack
liner = merge([grow2(outline(turned(SLOT[1:-1], 10 * i)), -.00012, 4) - grow2(outline(turned(SLOT[1:-1], 10 * i)), -.00042, 4) for i in range(36)])
liner = ext(liner, Z0 - .0012, Z1 + .0012, 'xy')
legs = U([ext(soft(outline(turned([(.0486 * GR, -.0016), (.0486 * GR, .0016), (.0549 * GR, .0020), (.0549 * GR, -.0020)], 10 * i)), .0008, 8), Z0 - .0010, Z1 + .0010, 'xy') for i in range(36)])
WR = .00070


def endturn(a0, z0, s):
    """One coil end, three wires deep: leaves the slot at a0 near its bottom, bows out, and dives into the mouth of the slot 30 degrees on, under its neighbours."""
    k = 8
    u = np.linspace(0, 1, k)
    a, r = np.radians(a0 + 30 * (u - .035 * np.sin(2 * np.pi * u) * 1.2)), .0565 - .0056 * u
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
for a in LEAD:                                                  # each end comes up doubled and hooks sideways around its screw
    hook = [side(RL + .0028 * math.cos(q), a, .0028 * math.sin(q), .0055) for q in np.linspace(0, np.pi, 7)]
    out_, in_ = [side(RL + dr, a, t, z) for dr, t, z in ((0, LT - .0030, .0290), (0, LT - .0030, .0150), (.0016, LT - .0028, .0085), (.0028, LT - .0008, .0057), (.0028, -.0045, .0055))], [side(RL + dr, a, t, z) for dr, t, z in ((0, LT + .0030, .0290), (0, LT + .0030, .0150), (-.0014, LT + .0028, .0092), (-.0025, LT + .0032, .0066), (-.0028, -.0032, .0055))]
    leads.append(pipe(out_ + hook + in_[::-1], .0008, 8, 3))
    leads += [pipe([side(.0543, a, LT + s * .0034, .0385), side(.0520, a, LT + s * .0032, .0345), side(RL, a, LT + s * .0030, .0300), side(RL, a, LT + s * .0030, .0282)], .0008, 8, 3) for s in (-1, 1)]
leads = U(leads)
sleeve = U([M.batch_hull([cyl(side(RL, a, LT + s * .0030, .0238), side(RL, a, LT + s * .0030, .0300), .0014, n=10) for s in (-1, 1)]) for a in LEAD]) - leads

# rotor: two six-fingered iron poles close over one ring-shaped coil, so the fingers turn into north and south in turn
LQ = (30, 210)                                                  # the two leads from the slip rings to the coil: grooves in the shaft, holes in fan and pole
PH, PT, ZP = .0260, .0120, .0645                                 # half the length of the pair, thickness of one star, middle of the pair
finger = lambda: M.batch_hull([box((0, 0, 0), (1e-5, 1e-5, 1e-5)).translate([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z]) for s in (-1, 1) for r, a, z in ((.0520, 19.5 * s, -PH), (.0345, 18 * s, -PH), (.0520, 19 * s, .002 - PH), (.0345, 17 * s, PT - PH), (.0520, 6.5 * s, PH - .0015), (.0444, 6.0 * s, PH - .0015))])
star = fillet(merge(disc(.0300, n=48), [outline([polar(.0290, a - 24), polar(.0490, a - 19), polar(.0490, a), polar(.0490, a + 19), polar(.0290, a + 24)]) for a in range(0, 360, 60)]), .004)
pole = U(plate(star, -PH, PT - PH, .0009), cyl((0, 0, -.015), (0, 0, -.00001), .0176, n=48), ring(finger(), 6))
pole = (pole - turn([(.0177, PT - PH), (.0352, PT - PH), (.0352, .0060), (.0434, PH - .0030), (.0434, PH), (.0177, PH)], n=72)) ^ turn([(0, -PH), (.0456, -PH), (.0476, .0025 - PH), (.0476, PH - .0035), (.0460, PH - .0010), (0, PH - .0010)], n=120)
pole -= U(cyl((0, 0, -.04), (0, 0, .01), .00875, n=40), [cyl((*polar(.0225, a), -.03), (*polar(.0225, a), .0045 - PH), .0030, n=16) for a in LQ], [cyl((*polar(.0225, a), -.03), (*polar(.0225, a), .0010 + PT - PH), .0011, n=14) for a in LQ], [cyl((*polar(.0400, a), -.03), (*polar(.0400, a), .0017 - PH), .0024, n=14) for a in (0, 120, 240)])      # bore, balancing holes
CH = PH - PT - .0002                                            # half the height of the coil
NT = int((2 * CH - .0025) / .0012)
turns_ = [q for i in range(NT) for z in [.0013 - CH + .0012 * i] for q in ((.0328, z), (.0333, z + .0004), (.0333, z + .0008))]
fieldw = turn([(.0200, .0013 - CH)] + turns_ + [(.0328, .0013 - CH + .0012 * NT), (.0200, .0013 - CH + .0012 * NT)], n=60)
bob = turn([(.0179, -CH), (.0342, -CH), (.0342, .0011 - CH), (.0196, .0011 - CH), (.0196, CH - .0008), (.0342, CH - .0008), (.0342, CH), (.0179, CH)], n=72) - U([box((*polar(.0342, a), z), (.0050, .0060, .0030), rot('z', a)) for a in range(0, 360, 60) for z in (.0002 - CH, CH - .0002)])
fieldw += U([pipe([polar(.0225, a, .0020 - CH), polar(.0225, a, .0376 - ZP), polar(.0220, a, .03685 - ZP), polar(.0068, a, .03685 - ZP), polar(.0060, a, .0360 - ZP), polar(.0060, a, .0148 - ZP)], .0005, 8, 3) for a in LQ])
tape = U([ext(sector(.0333, .0337, a, a + 17), .0011 - CH, CH - .0010, 'xy') for a in (12, 192)])


def fan(n, r0, r1, h, hand, bore):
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
    base = fillet(merge(disc(r0 + .0015, n=64), [foot.rotate(a) for a in ang]), .0016, 10) - disc(bore, n=48) - merge([disc(.0022, polar((r0 + bore) / 2, a), 14) for a in (15, 135, 255)])
    return plate(base, 0, t, .0002) + U([blade.rotate([0, 0, a]) for a in ang])


fan_r, fan_f = fan(10, .0265, .0465, .0100, 1, .0095), fan(8, .0325, .0465, .0085, -1, .0170)
fan_r -= put(U([z_(polar(.0225, a), .03, .05, .0022, 18) for a in LQ]), np.linalg.inv(rear((0, 0, ZP - PH))) @ A)
shaft = turn([(0, .0142), (.0060, .0142), (.0064, .0146), (.0064, .0196), (.00749, .0200), (.00749, .0362), (.0084, .0366), (.0087, .0376), (.0087, .0906), (.0160, .0906), (.0168, .0914), (.0168, .0972), (.0158, .0982), (.0108, .0982), (.0104, .0986), (.0104, .1001), (.0084925, .1005), (.0084925, .1126), (.0084, .1129), (.0084, .1330), (.0072, .1339), (0, .1339)], n=56)
shaft += U(cyl((0, 0, -.0125), (0, 0, .015), .0036, n=20), [box((*polar(.00868, a), ZP), (.0007, .0009, .0480), rot('z', a)) for a in range(0, 360, 20)])
shaft -= U([box((*polar(.0095, a), .0250), (.0080, .0018, .0244), rot('z', a)) for a in LQ])
shaft += thread(.014, .0015, .1337, .1510, 24)
shaft -= cyl((0, 0, .1385), (0, 0, .16), .0050 / math.cos(math.pi / 6), n=6) + turn([(0, .1500), (.0058, .1500), (.0064, .1512), (0, .1512)], n=24)                 # hex in the end, to hold the shaft still
BANDS = ((-.0118, -.0012), (.0024, .0130))                      # the two slip rings
slip_ = turn([(.0037, -.0128), (.0060, -.0128), (.0068, -.0120), (.0068, .0140), (.0037, .0140)], n=48)
band = lambda a, b: turn([(.0060, a), (.0070, a), (.00715, a + .0003), (.00715, b - .0003), (.0070, b), (.0060, b)], n=64)
bands = U([band(*b) for b in BANDS])
tips = U(pipe([polar(.0060, LQ[0], .0149), polar(.0060, LQ[0], .0140), polar(.0064, LQ[0], .0126)], .0006, 8), pipe([polar(.0060, LQ[1], .0149), polar(.0049, LQ[1], .0136), polar(.0049, LQ[1], .0002), polar(.0063, LQ[1], -.0015)], .0006, 8))
slip_ -= U([turn([(.0059, a - .0001), (.0080, a - .0001), (.0080, b + .0001), (.0059, b + .0001)], n=48) for a, b in BANDS])
rsq = lambda a, r: grow2(outline([(-a + r, -a + r), (a - r, -a + r), (a - r, a - r), (-a + r, a - r)]), r, 12)
wave = ext(rsq(.0142, .0074) - rsq(.0088, .0040), -.0002, .0002, 'xy').refine_to_length(.0010).warp_batch(lambda p: np.column_stack([p[:, 0], p[:, 1], p[:, 2] + .00073 * smooth_((np.abs(p[:, 0] * p[:, 1]) - 6e-5) / 6e-5)]))      # its corners bend forward onto the outer ring of the bearing
bcov = turn([(.0076, 0), (.0135, 0), (.0135, .0006), (.0131, .0008), (.0076, .0008)], n=56)                                     # flat ring between fan and bearing
bcov2 = turn([(.0076, 0), (.0105, 0), (.0108, -.0002), (.0108, -.0005), (.0087, -.0005), (.0083, -.0009), (.0083, -.0036), (.0081, -.0038), (.0076, -.0038)], n=56)      # ring with a collar that points to the slip rings

hub = turn([(.0270, 0), (.0295, 0), (.0295, .0022), (.0282, .0046)] + grooves(.0281, .0214, 6, .0050, deep=.0023)[1:-1] + [(.0282, .0274), (.0295, .0298), (.0295, .0320), (.0270, .0320), (.0254, .0312), (.0238, .0290), (.0226, .0185), (.0216, .0166), (.0204, .0160), (.0195, .0145), (.0085, .0145), (.0085, -.0070), (.0112, -.0070), (.0116, -.0066), (.0116, .0030), (.0135, .0062), (.0195, .0082), (.0212, .0056), (.0220, .0004)], n=72)

# rectifier: eight diodes between a grounded plate and a live plate, joined by a moulded block that carries the winding ends
DN, DP = [polar(.0380, a) for a in (174, 221, 277, 302)], [polar(.0265, a) for a in (165, 196, 268, 313)]           # diodes pressed into the grounded plate, and into the live one
arc = lambda r0, r1, a0, a1: soft(sector(r0, r1, a0, a1, 48), .0015)
holes = lambda P, r, n=24: merge([disc(r, p, n) for p in P])
neg = arc(.0188, .0425, 122, 356) - merge(holes(DN, .00478), holes(DP, .0060), holes(POST, .0036), disc(.0056, CB, 24), disc(.0056, BS[0], 24), disc(.0058, RS[0], 24))
neg = plate(neg, .0113, .0133, .0003) + U([plate(sector(.0424, .0447, a - 1.6, a + 1.6), .0113, .0133, .0002) for a in np.arange(160, 340, 5.) if clear(a, (239,), 9)])
foot = ear(V(CS_[0], .0325), POST[0], .0045, .0062)             # the charge stud grows out of the live plate beside the first post
pos = merge(arc(.0188, .0405, 140, 354), foot) - merge(holes(DP, .00478), holes(DN, .0032), holes(POST, .0053), disc(.0056, CB, 24), disc(.0060, BS[0], 24), disc(.0058, RS[0], 24))
pos = plate(pos, -.0030, -.0010, .0003)
up_ = lambda m: place(m, (CS_[0], 0, CS_[1]), frame((0, 1, 0)))   # drawn along +y through the charge stud
bstud = U(place(rbox((0, 0, 0), (.0090, .0046, .0062), .0012, 10), (CS_[0], .0329, .0001)), up_(turn([(0, .0310), (.0028, .0310), (.0028, .0327), (.0037, .0330), (.0037, .0384), (.0032, .0388), (0, .0388)], n=28)), up_(thread(.006, .001, .0384, .0736, 16)))
neck = up_(turn([(.0044, .0329), (.0090, .0329), (.0090, .0376), (.0044, .0376)], n=40))      # above the shaft side of the foot the terminal is round, so the insulator can be pushed over it
pos, bstud = pos - neck, bstud - neck
block = merge(arc(.0190, .0400, 124, 354), ear(BS[0], polar(.026, 140), .0044, .0060)) - merge(holes(DN + DP, .0012, 14), holes(POST, .0037), disc(.0056, CB, 24), disc(.0058, RS[0], 24))
block = plate(block, .0040, .0068, .0005) + U([z_(p, -.0028, .0111, .0051, 20) for p in POST], z_(BS[0], .0026, .0110, .0044), [turn([(.0012, .0060), (.0032, .0060), (.0026, .0080), (.0012, .0080)], (*p, 0), n=14) for p in DN])
tb = lambda a, m: place(m, (*polar(RL, a), 0), rot('z', a))                                                # x points outward here, the screw is at 0
block += U([tb(a, rbox((-.0043, .0006, .0075), (.0158, .0114, .0066), .0007, 4)) for a in LEAD])
block -= U([tb(a, box((.0030, -.0025, .0), (.0150, .0150, .0164))) for a in LEAD] + [z_(p, -.01, .03, .0025, 16) + z_(p, .0081, .03, .00344, 20) for p in SCR] + [z_(p, -.01, .03, .0037, 20) for p in POST] + [z_(BS[0], .0, .0100, .0030, 20), z_(BS[0], .0, .0200, .0022, 20)])
clip = U([tb(a, place(plate([(-.0044, -.0047), (.0032, -.0047), (.0032, .0048), (-.0044, .0048)], .0064, .0082, .0002), (0, 0, 0)) + z_((0, 0), .0080, .0106, .0034, 20) - place(thread(.004, .0007, .005, .0120, 12, inner=True), (0, 0, 0))) for a in LEAD], z_(BS[0], .0026, .0100, .00298, 20) - z_(BS[0], 0, .02, .0016, 12) - place(thread(.004, .0007, .0, .0101, 12, inner=True), (*BS[0], 0)))
bars = U([plate(merge(ear(polar(.0415, q), a, .0017, .0017, 10), ear(polar(.0415, q), b, .0017, .0017, 10)), .0034, .0041, .0001) for q, a, b in zip(LEAD, DN, DP)])
bars = bars + U([tb(q, box((-.0063, 0, .0058), (.0052, .0030, .0048))) for q in LEAD]) - U([z_(p, 0, .01, .00078, 12) for p in DN + DP]) - U([z_(p, -.01, .02, .0053, 24) for p in POST])
diode = [(turn([(0, 0), (.0045, 0), (.00476, .0003), (.00476, .0021), (.0045, .0024), (.0045, .0040), (.0041, .0040), (.0041, .0032), (0, .0032)], n=36), 'copper'), (turn([(0, .0032), (.0041, .0032), (.0041, .0038), (.0024, .0044), (0, .0044)], n=28), 'black'),
         (U(cyl((0, 0, .0040), (0, 0, .0104), .0008, n=12), cyl((0, 0, .0040), (0, 0, .0052), .0017, n=16)), 'copper')]
dn = [rear((*p, .0133), x=(*p, 0)) for p in DN]                                    # lead toward the cover
dp = [A @ xf((*p, -.0030), z=(0, 0, 1), x=(*p, 0)) for p in DP]                    # lead toward the frame

# regulator: a moulded block under a comb of eleven fins, with a curved arm that ends in the plug and in the battery terminal
rg = lambda P: outline([tuple(rn * a + rt * b) for a, b in P])
z3 = lambda p, a, b, r, n=24: z_(p, a, b, r, n)
body = soft(merge(rg([(.0285, -.0315), (.0380, -.0325), (.0520, -.0170), (.0520, .0170), (.0380, .0325), (.0285, .0315)]) ^ disc(.0514, n=96), sector(.0365, .0514, 66, 92, 20), sector(.0365, .0425, 64, 106, 20)), .0010)
block_ = rg([(.0285, -.0315), (.0380, -.0325), (.0520, -.0170), (.0520, .0170), (.0380, .0325), (.0285, .0315)]) ^ disc(.0514, n=96)
body = plate(body, .0040, .0080, .0005, 2) + plate(soft(block_, .0012), -.0060, .0080, .0005, 2) + plate(sector(.0494, .0514, 63, 97, 20), -.0088, .0060, .0004) + plate(ear(RS[2], rn * .031 - rt * .002, .0045, .0050), .0020, .0080, .0005) + plate(ear(BS[1], rn * .031 + rt * .0107, .0043, .0050), .0026, .0110, .0005)
END = polar(.0395, 104)                                         # end of the arm, where the battery terminal leaves it
body += rbox((*END, .0040), (.0070, .0080, .0075), .0008, 6)
PLUG = np.column_stack([np.append(polar(1, 170), 0), [0, 0, 1.], np.append(polar(1, 80), 0), [0, 0, -.0015]])     # x across the plug, z out of it
tub = lambda w, t, r: soft(outline([(-w, -t), (w, -t), (w, t), (-w, t)]), r)
shell_ = ext(tub(.0118, .0060, .0018), .0500, .0735, 'xy') - ext(tub(.0102, .0044, .0012), .0590, .09, 'xy') + U([box((x, .0062, .0635), (.0010, .0014, .0170)) for x in (-.0060, .0060)], box((0, .0067, .0685), (.0040, .0016, .0030)))
body += shell_.transform(PLUG)
body -= U([z3(p, -.02, .02, .0024, 20) for p in RS], [z3(p, -.02, .0020, .0047, 28) for p in RS[:2]], z3(BS[1], 0, .0105, .0030), z3(BS[1], 0, .0200, .0022))
pins = U([box((x, 0, .0610), (.0018, .0006, .0160)) for x in (-.0066, -.0022, .0022, .0066)]).transform(PLUG)
pins += U(z3(BS[1], .0026, .0104, .00298) - z3(BS[1], 0, .02, .0016, 12) - place(thread(.004, .0007, .0, .0105, 12, inner=True), (*BS[1], 0)), plate(merge(disc(.0036, BS[0], 24), ear(BS[0] + V(.0004, .003), END, .0022, .0022, 12), ear(V(CS_[0] + .0059, .0330), END, .0016, .0022, 12)) - disc(.0023, BS[0], 18), .0010, .0018, .0002))
sink = plate(soft(rg([(.0290, -.0310), (.0378, -.0320), (.0512, -.0172), (.0512, .0172), (.0378, .0320), (.0290, .0310)]) ^ disc(.0509, n=96), .0012), -.0078, -.0060, .0003)
sink += U([plate(rg([(.0296, t - .0006), (.06, t - .0006), (.06, t + .0006), (.0296, t + .0006)]) ^ disc(.0506, n=96), -.0145, -.0070, .0002) for t in np.linspace(-.0190, .0190, 11)])
sink -= U([z3(p, -.02, .02, .0047, 28) for p in RS[:2]])

# brush holder: a small block with a snug hole for the slip rings and two carbon brushes one behind the other, each pushed in by its spring
lay2 = lambda P: outline([tuple(bd * a + bn * b) for a, b in P])
BZ = [(a + b) / 2 for a, b in BANDS]                            # brush centres along the shaft
HR, HO, BE = .01035, .0130, .0325                               # hole, outside of the ring, end of the box
shape = merge(lay2([(.0060, -.0075), (BE, -.0075), (BE, .0075), (.0060, .0075)]), disc(HO, n=64))
hold = plate(soft(shape, .0008), -.0130, .0150, .0005, 2)
hold -= z_((0, 0), -.02, .02, HR, 72) + U([place(box((0, 0, 0), (.0230, .0069, .0054)), (*(bd * .0195), z), rot('z', BR)) for z in BZ]) + U([place(box((0, 0, 0), (.0110, .0014, .0100)), (*(bd * .0240), -.0130), rot('z', BR))])
tab = lambda p: merge(disc(.0036, p, 24), ear(p, bd * (p @ bd) + bn * (p @ bn) * .45, .0030, .0034, 16))
side_ = [1 if p @ bn > 0 else -1 for p in BS]                    # each brush has a strap from its lead to one of the two screws
pads = U([plate(merge(tab(p) - disc(.0023, p, 18) - shape, lay2([(p @ bd - .0020, k * .0058), (p @ bd + .0020, k * .0058), (p @ bd + .0020, k * .0090), (p @ bd - .0020, k * .0090)]) - disc(.0023, p, 18)), .0018, .0026, .0002) for p, k in zip(BS, side_)],
         [ext(lay2([(p @ bd - .0020, k * .0058), (.0311, k * .0058), (.0311, k * .0066), (p @ bd - .0020, k * .0066)]), min(.0018, z - .0010), max(.0026, z + .0010), 'xy') + ext(lay2([(.0304, -k * .0010), (.0311, -k * .0010), (.0311, k * .0062), (.0304, k * .0062)]), z - .0010, z + .0010, 'xy') for p, k, z in zip(BS, side_, BZ)])
hold -= pads
brush = box((0, 0, .01605), (.0065, .0050, .0179)) - cyl((0, -.01, 0), (0, .01, 0), .00716, n=72)          # own frame: z runs out along the brush, the shaft is at 0
tail = bundle(catmull([(0, 0, .0245), (.0004, .0002, .0258), (-.0004, .0004, .0272), (.0003, -.0003, .0288), (0, 0, .0306)], 4), .00020, [(0, 0), (2.1, 0), (-2.1, 0), (0, 2.1), (0, -2.1)], 6, 1.)
bspring = spring(.00175, .00022, .00548, 9, 8, 16)
cap = plate(soft(grow2(shape, .0014), .0014), -.0143, -.0050, .0006, 2) - ext(grow2(shape, .0001), -.0131, 0, 'xy')

# rear cover: a deep pressed cup with cooling louvres. Its nuts and bolt sit in sunk pockets; notches at the rim let the plug and the charge stud out
pocket = lambda r: merge(holes(POST[:2], r, 40), CS.batch_hull([disc(r, POST[2], 40), disc(r, CB, 40)]))
LK = (POST[2] - CB) / np.linalg.norm(POST[2] - CB)
strip_ = lambda P: outline([tuple(CB + LK * x + V(-LK[1], LK[0]) * y) for x, y in P])                                            # drawn from the cover bolt toward the nut beside it
LOW = lambda r, x, z: ext(CS.batch_hull([disc(r, POST[2], 40), disc(r, CB, 40)]) ^ strip_([(-.02, -.02), (x, -.02), (x, .02), (-.02, .02)]), -.03, z, 'xy')       # the bolt's end of that pocket is one sheet deeper
cover = turn([(0, -.0185), (.0500, -.0185), (.0550, -.0172), (.0583, -.0135), (.0590, -.0060), (.0595, .0168), (0, .0168)], n=96) + U([ext(sector(.0575, .0602, a, b, 24), -.0060, .0168, 'xy') for a, b in ((-40, 8), (30, 62), (142, 176), (205, 262))]) - ext(pocket(.0073), -.03, -.0068, 'xy') - LOW(.0073, .0070, -.0057)
cover -= turn([(0, -.0175), (.0496, -.0175), (.0543, -.0164), (.0573, -.0130), (.0580, -.0060), (.0584, .0170), (0, .0170)], n=96) - ext(pocket(.0083), -.03, -.0058, 'xy') - LOW(.0083, .0079, -.0047)
cover += turn([(.0140, -.0185), (.0152, -.0196), (.0170, -.0196), (.0182, -.0185), (.0182, -.0177), (.0140, -.0177)], n=72)
slot = lambda r, a0, a1, w: ext(merge(sector(r - w / 2, r + w / 2, a0, a1), disc(w / 2, polar(r, a0), 14), disc(w / 2, polar(r, a1), 14)), -.03, -.0170, 'xy')
cover -= U([slot(r, a, b, .0024) for a, b, Q in ((8, 62, (.0300, .0345, .0390, .0435, .0480)), (160, 218, (.0240, .0285, .0330, .0375, .0420, .0465)), (262, 326, (.0240, .0285, .0330, .0375, .0420, .0465))) for r in Q])
cover -= U([z_(p, -.02, .0, .0029, 24) for p in POST + [CB]], cyl((CS_[0], .030, CS_[1]), (CS_[0], .08, CS_[1]), .0106, n=40), cyl((CS_[0], .0520, CS_[1]), (CS_[0], .08, CS_[1]), .0127, n=48), box((CS_[0], .0560, CS_[1] + .0100), (.0254, .0300, .0200)), box((0, .0060, .0580), (.0256, .0270, .0200)).transform(PLUG))
link = merge(disc(.0060, CB, 32), strip_([(0, -.0060), (.0147, -.0060), (.0172, -.0035), (.0172, .0035), (.0147, .0060), (0, .0060)])) - disc(.0029, CB, 20) - disc(.0029, POST[2], 20)
link = ext(link, -.0085, -.0050, 'xy') ^ place(ext(outline([(-.007, -.0068), (.0057, -.0068), (.0059, -.0080), (.018, -.0080), (.018, -.0069), (.0069, -.0069), (.0067, -.0057), (-.007, -.0057)]), -.0070, .0070, 'xz'), (*CB, 0), rot('z', math.degrees(math.atan2(LK[1], LK[0]))))      # a step between its two holes
insul = turn([(.0033, .0062), (.0038, .0058), (.0038, .0049), (.0046, .0045), (.0046, 0), (.0070, 0), (.0075, .0005), (.0075, .0076), (.0096, .0082), (.0101, .0088), (.0101, .0194), (.0106, .0200), (.0119, .0203), (.0122, .0206), (.0122, .0297), (.0119, .0300), (.0107, .0300), (.0107, .0225), (.0033, .0225)], n=56)
insul -= place(box((0, 0, 0), (.0100, .0086, .0120)), (*polar(.0118, 40), .0290), rot('z', 40)) + put(box((-.0155, .0340, .0050), (.0074, .0062, .0084)), np.linalg.inv(xf((CS_[0], .0330, CS_[1]), z=(0, 1, 0))))      # the last cut leaves room for a corner of the regulator
boot = rbox((0, 0, 0), (.0068, .0098, .0100), .0014, 16) + rbox((0, 0, .0010), (.0088, .0120, .0018), .0008, 12) - box((0, 0, 0), (.0021, .0087, .03))
boot = boot ^ z_((-RL, LT), -.01, .01, .0560, 96)                # clear of the rear cover
seal = plate(SEAL - disc(.0122, n=56), .0163, .0172, .0002)
CU, CN = V(-.672, .740), V(.740, .672)                          # along the outer edge of the cord clip, and out from it
CSL = V(.0452, .0598)                                           # its slot: far enough up the strip that the clamp clears the housing nut
clip_ = soft(merge(disc(.0068, STUDS[0], 32), outline([V(*p) / 1000 for p in ((38.5, 72.9), (55.7, 53.9), (56.7, 47.8), (53.8, 39.9), (46.0, 40.5), (41.0, 47.0), (39.4, 53.0), (38.0, 57.6), (40.4, 61.9), (34.9, 70.7))])), .0012)      # outline seen from the pulley, RM915E 14-141
clip_ = plate(clip_ - disc(.0028, STUDS[0], 24) - soft(outline([tuple(CSL + CU * x + CN * y) for x, y in ((-.0045, -.0022), (.0045, -.0022), (.0045, .0022), (-.0045, .0022))]), .0008), .0228, .0244, .0003)
inc = lambda m: place(m, (*CSL, .0228), np.column_stack([np.append(CU, 0), np.append(-CN, 0), [0, 0, -1.]]))      # drawn with the wire along x and the clip below
wring = ext(soft(outline([(-.0072, 0), (.0072, 0), (.0072, .0088), (.0052, .0134), (.0020, .0146), (-.0020, .0146), (-.0052, .0134), (-.0072, .0088)]), .0008) - disc(.0044, (0, .0082), 32) - outline([(.0040, .0079), (.0080, .0079), (.0080, .0083), (.0040, .0083)]), -.0050, .0050, 'yz')      # strap closed over the wire, with the split at its catch
wclamp = inc(wring + box((0, .0078, .0066), (.0066, .0016, .0026)) - box((0, .0089, .0081), (.02, .0030, .0004)) + rbox((0, -.0074, .0081), (.0060, .0012, .0040), .0004, 6) + U([ext(outline([(-.0041, .0005), (-.0041, -.0017), (-.0046, -.0020), (-.0040, -.0032), (-.0022, -.0032), (-.0022, .0005)]), -.0016, .0016, 'xz').scale([k, 1, 1]) for k in (-1, 1)]))      # two barbed legs hold it in the slot
bush = U(place(hexnut(.010, .00125, .017, .0080, flange=False, n=12), (0, 0, -.0080)), turn([(.0050, -.0002), (.0069, -.0002), (.0069, .0110), (.0065, .0114), (.0050, .0114)], n=36)) - z_((0, 0), -.01, .02, .0044, 20) - thread(.010, .00125, -.009, .0125, 12, inner=True)       # its nut end is a full hexagon
RET = ((10.0, 26.9), (-6.7, 26.5), (-10.2, 24.1), (-13.0, 23.4), (-15.1, 20.6), (-18.5, 23.8), (-26.2, 15.5), (-23.4, 12.3), (-24.1, 10.2), (-25.5, 9.5), (-26.2, 6.0), (-26.9, 4.6), (-26.9, -13.5), (-24.1, -18.4), (-17.2, -25.7), (-14.6, -25.0), (-11.6, -27.5), (5.2, -27.2), (9.3, -24.0), (11.0, -25.4), (13.5, -23.3), (14.2, -21.2), (17.0, -21.9), (17.7, -24.0), (26.1, -15.6), (22.6, -12.4), (24.0, -10.7), (25.4, -8.6), (26.1, -7.0), (25.4, 13.7), (23.3, 15.8), (21.9, 19.9), (17.7, 24.8), (14.2, 24.8))      # seen from the pulley, from ACRM033V2 19-50
retain = plate(soft(outline([(x / 1000, y / 1000) for x, y in RET]), .0004) - disc(.0170, n=56) - merge([disc(.0022, polar(RSC, a), 18) for a in FOUR] + [disc(.0021, polar(.0206, a), 18) for a in (4, 92, 182, 268)]), .0997, .1009, .0002)
m4 = lambda L_: screwbolt(.004, L_, threaded=L_, head='pan', n=12)          # threaded up to the head, as small screws are
n5 = hexnut(.005, n=14)

a, SC = 'alternator', 'Scaled from Toyota’s drawings: '
# main line, front to back
L('alt_nut', 'Pulley nut', a, (hexnut(.014, .0015, .022, .0120, flange=False, n=32) + (turn([(.0060, 0), (.0130, 0), (.0130, .0018), (.0112, .0034), (.0060, .0034)], n=44) - thread(.014, .0015, -.002, .014, 32, inner=True)), 'steel'), A @ xf((0, 0, .1345), R=rot('z', 72)), out=ax(.080), thread=(.014, .0015, .012), fits='alt_shaft', src='der', fn='Holds the pulley on the rotor shaft.', note='Torque from Toyota. ' + SC + 'flange 26 mm. Thread and hexagon by eye.')
L('alt_pulley', 'Pulley', a, (hub, 'machined'), A @ xf((0, 0, .1200)), out=ax(.042), src='der', fits='alt_shaft', fn='Driven by the belt from the crankshaft. Its six grooves grip the ribs of the belt.', note=SC + '59 mm across on RM915E 14-141, 32 mm wide on RM917E 19-7. Six grooves, like the belt that sellers list. Hub and ribs by eye.')
L('alt_frame_front', 'Drive end frame', a, front, A, out=ax(0), src='der', fn='Front half of the housing. It carries the front bearing and the stator, and its slots let the fans move air through.', note=SC + '67 mm deep, body 134 mm across, pivot ear 82 mm and lock ear 96 mm from the shaft, slots 9 degrees apart. Walls, bosses and corners by eye.')
L('alt_stud', 'Housing stud', a, (stud(.005, .0125, .0175, .0126, n=20), 'steel'), [rear((*p, JOINT)) for p in STUDS], out=[ax(-.064, *(p * .22)) for p in STUDS], via=[ax(-.064)], thread=(.005, .0008, .0125), fits='alt_frame_front', fn='Four of these stand in the front half, outside the stator, and clamp the two halves together.', note='Four of them, 65.5 mm from the shaft, as drawn by Toyota. Thread and length by eye.')
L('alt_bearing_front', 'Front bearing', a, bearing(.0085, .0210, .0120, shield=True), A @ xf((0, 0, .1070)), out=ax(-.036), fits='alt_frame_front alt_shaft', fn='Carries the pulley end of the rotor. It is sealed and greased for life.', note='Size by eye, and so is its fit on the shaft, 0.015 mm of play; the pulley nut clamps it. It is closed on both sides; the balls inside are not modeled.')
L('alt_retainer', 'Bearing retainer', a, (retain, 'steel'), A, out=ax(-.048), src='der', fn='Keeps the front bearing from creeping out of the frame.', note='Nearly square with cut corners, 54 mm across, hole 34 mm: scaled from ACRM033V2 19-50 with the distance of the two mounting ears, good to 4 percent. Thickness by eye.')
L('alt_retainer_screw', 'Retainer screw', a, (m4(.0080), 'steel'), [rear((*polar(RSC, q), .0997)) for q in FOUR], out=ax(-.062), thread=(.004, .0007, .007), fits='alt_frame_front', fn='Four small screws clamp the retainer to the frame.', note='Torque from Toyota. They stand on a square of 37.5 mm, scaled from ACRM033V2 19-50. Thread by eye.')
L('alt_stator', 'Stator', a, [(core, 'dark_steel'), (liner, 'aged'), (legs, 'copper'), (wind, 'copper'), (leads, 'copper'), (sleeve, 'aged')], A, out=ax(-.098), fn='Three windings laid in a ring of stacked steel sheets. The magnet turning inside them makes alternating current.', note='Slot count and wire size are the usual ones for this type, not measured.')
# the rotor, spread out below the main line. It must first slide all the way out of the stator
CLEAR = [ax(-.152), ax(-.152, 0, -.142)]
low = lambda dz: dict(out=ax(dz - .072, 0, -.142), via=CLEAR)
L('alt_shaft', 'Rotor shaft', a, (shaft, 'steel'), A, **low(.075), fits='alt_pole alt_slip alt_fan_front alt_fan_rear', fn='Carries the whole rotor in two bearings. The hex hole in its end holds it still while the pulley nut is turned.', note='By eye.')
L('alt_fan_front', 'Front fan', a, (fan_f, 'steel'), A @ xf((0, 0, ZP + PH)), **low(-.028), fits='alt_pole', fn='Throws hot air out through the slots of the front half.', note='Blade count by eye.')
L('alt_pole', 'Rotor pole', a, (pole, 'iron'), [A @ xf((0, 0, ZP)), A @ xf((0, 0, ZP), R=rot('x', 180) @ rot('z', 30))], out=[ax(-.216, 0, -.142), ax(-.126, 0, -.142)], via=CLEAR, fits='alt_field alt_fan_rear', fn='Two iron stars wrap their six fingers around the coil. One becomes all north poles and the other all south.', note=SC + 'stars 95 mm across. Six fingers each fits the drawing. Length and shape of the fingers by eye.')
L('alt_field', 'Field coil', a, [(bob, 'white'), (fieldw, 'copper'), (tape, 'aged')], A @ xf((0, 0, ZP)), **low(-.099), fits='alt_slip alt_shaft', flex='alt_fan_rear alt_pole alt_bearing_rear alt_shaft alt_slip', fn='A small current through this coil makes the rotor a magnet. More current means more output.', note='Toyota gives 2.7 to 3.1 ohms. Shape by eye. Its two leads, and the grooves of the shaft they run in to the slip rings, are by eye too: no drawing shows them.')
L('alt_fan_rear', 'Rear fan', a, (fan_r, 'steel'), rear((0, 0, ZP - PH)), **low(-.166), fn='Cools the windings and the diodes.', note='Blade count by eye.')
L('alt_bearing_rear', 'Rear bearing', a, bearing(.0075, .0175, .0110, shield=True), A @ xf((0, 0, .0299)), **low(-.182), fits='alt_shaft alt_frame_rear', fn='Carries the rear end of the rotor.', note='Size by eye. It is closed on both sides; the balls inside are not modeled.')
L('alt_cover_in', 'Inner bearing cover', a, (bcov, 'steel'), A @ xf((0, 0, .0354)), **low(-.174), fits='alt_shaft', fn='A flat ring between the rear fan and the rear bearing. It keeps dirt out of the bearing.', note='Drawn on ACRM033V2 19-51: 27 mm across beside a bearing of 35 mm. Thickness by eye.')
L('alt_cover_out', 'Outer bearing cover', a, (bcov2, 'steel'), A @ xf((0, 0, .0244)), **low(-.188), fits='alt_shaft', fn='A ring with a collar, pushed onto the shaft behind the rear bearing against dirt and brush dust.', note='Drawn on ACRM033V2 19-43 and 19-51 with the collar toward the slip rings. There it is about 24 mm across; here 22, so that it turns free of the washer. Collar and thickness by eye.')
L('alt_slip', 'Slip rings', a, [(slip_ - tips, 'black'), (bands + tips, 'copper')], A, **low(-.194), src='der', fn='Two copper rings carry current to the turning coil. The brushes rub on them.', note='The diameter is Toyota’s: 14.2 to 14.4 mm when new, 12.8 mm at the least. Drawn 14.3 mm. Width scaled from Toyota’s sketch. The two wire ends are by eye.')
# rear half
L('alt_wave', 'Alternator washer', a, (wave, 'steel'), A @ xf((0, 0, .02345)), out=ax(-0.140), src='der', fn='A thin square spring washer. Its corners press on the outer ring of the rear bearing, so the bearing does not rattle end to end.', note='Square with round corners outside and inside, as in three Toyota drawings (RM917E 19-7, ACRM033V2 19-43 and 19-52). Toyota also calls it the thrust washer. ' + SC + '28 mm across. How far it is bent is by eye.')
L('alt_frame_rear', 'Rectifier end frame', a, back, A, out=ax(-0.196), src='der', fits='alt_bearing_rear', fn='Rear half of the housing. It carries the rear bearing and everything under the rear cover.', note=SC + '31 mm deep, body 134 mm across, ear in line with the front one. The place of the posts, screw holes and winding ends comes from three of Toyota’s views. Windows and ribs by eye.')
L('alt_bush', 'Mounting ear nut', a, (bush, 'steel'), A @ xf((*LUG[0], EARZ[2])), out=ax(-0.262), fits='alt_frame_rear', fn='A sleeve with a hexagon and a thread, held in the rear ear. The pivot bolt screws into it, and it slides so that the ears are not strained.', note='Toyota draws the hexagon on the rear ear. Thread and sleeve by eye.')
L('alt_cord_clip', 'Cord clip', a, (clip_, 'steel'), A, out=ax(-0.210), src='der', fn='A steel strip under one of the four housing nuts. The clamp of the wire snaps into its slot.', note='Outline from RM915E 14-141, where it looks out from behind the body at the upper right. That it is a strip of its own, with a slot, under the nut that gets 5.4 N·m, is from ACRM033V2 19-52; there it points the other way. Slot and thickness by eye.')
L('alt_wire_clamp', 'Wire clamp', a, (wclamp, 'black'), A, out=ax(-0.250), src='der', fn='A plastic clamp that holds the battery wire away from the hot and the turning parts.', note='A strap that closes over the wire and two legs that snap into the cord clip, as drawn on ACRM033V2 19-43 and 19-52. Sizes by eye. The wire is not drawn on the bench.')
L('alt_stud_nut', 'Housing nut', a, (n5, 'steel'), [rear((*p, .0244 - .0016 * (n == 0))) for n, p in enumerate(STUDS)], out=ax(-0.222), thread=(.005, .0008, .0040), fits='alt_stud', fn='Four nuts hold the two housing halves together.', note='Torque from Toyota.')
L('alt_seal', 'Seal plate', a, (seal, 'black'), A, out=ax(-0.236), src='der', fn='Keeps brush dust and dirt away from the rear bearing.', note='A ring with a stepped tab on one side, as drawn on ACRM033V2 19-43 and 19-53. ' + SC + '38 mm across, hole 24 mm. Which way the tab points is by eye.')
L('alt_lead_boot', 'Rubber insulator', a, (boot, 'rubber'), [rear((*p, .0182), x=(*polar(1, q), 0)) for p, q in zip(END_, LEAD)], out=ax(-0.246), flex='alt_stator', fits='alt_stator alt_frame_rear', fn='Four of these keep the winding ends off the metal frame.', note='Four of them, as on Toyota’s page. Shape by eye.')
L('alt_post', 'Cover post', a, (stud(.005, .0100, .0191, .0080, n=12, r=.0035), 'steel'), [rear((*p, .0133)) for p in POST], out=ax(-0.262), thread=(.005, .0008, .010), fits='alt_frame_rear', fn='Three posts stand on the rear half. The rectifier sits on them and the cover is nutted to them.', note='Number and place from Toyota’s views. Size by eye.')
# rectifier
L('alt_rect_neg', 'Grounded heat plate', a, (neg, 'alu'), A, out=ax(-0.292), fits='alt_diode_neg', fn='Cools four diodes and joins them to the metal of the housing.', note='Horseshoe shape, posts and winding ends placed from Toyota’s view. Place of the diodes partly by eye.')
L('alt_diode_neg', 'Diode, ground side', a, diode, dn, out=ax(-0.304), fits='alt_rect_neg alt_rect_block', fn='A one-way valve for current. Eight of them turn alternating current into the direct current the van uses.', note='Toyota tests eight, on four terminals. Size by eye.')
L('alt_rect_block', 'Rectifier terminal block', a, [(block, 'black'), (clip, 'brass'), (bars, 'brass')], A, out=ax(-0.322), fits='alt_diode_neg alt_diode_pos', fn='Joins each winding end to its pair of diodes.', note='Four forked holders for the winding ends, placed from Toyota’s view. The rest by eye.')
L('alt_diode_pos', 'Diode, live side', a, None, dp, same='alt_diode_neg', out=ax(-0.333), fits='alt_rect_pos alt_rect_block', fn='The other four diodes, facing the other way.', note='Size by eye.')
L('alt_rect_pos', 'Live heat plate and charge terminal', a, [(pos, 'alu'), (bstud, 'copper')], A, out=ax(-0.348), src='der', fits='alt_diode_pos', fn='Collects the direct current. The battery cable bolts to the big stud.', note=SC + 'the charge stud ends 73.6 mm above the shaft, as on RM915E 14-141, with 10.6 mm free for the battery cable and its nut. Plate by eye.')
L('alt_rect_screw', 'Rectifier screw', a, None, [rear((*p, .0046)) for p in SCR], out=ax(-.362), same='alt_retainer_screw', thread=(.004, .0007, .0044), fits='alt_stator alt_rect_block', fn='Each one clamps a winding end to the rectifier.', note='Torque from Toyota. They run along the shaft, as drawn.')
# regulator, brushes, cover
L('alt_regulator', 'Voltage regulator', a, [(body, 'black'), (sink, 'alu'), (pins, 'brass')], A, out=ax(-0.390), src='der', fn='Watches the voltage and turns the rotor’s magnet up or down to hold it steady.', note='Eleven fins, the curved arm with the plug and the three small lugs are as Toyota draws them. ' + SC + 'block 62 mm long, plug 24 mm wide. Depth of the fins cut to suit the cover. The three brass terminals and where they lead are by eye.')
L('alt_reg_screw', 'Regulator screw', a, (m4(.0120), 'steel'), [rear((*p, .0020)) for p in RS], out=ax(-0.416), thread=(.004, .0007, .0055), fits='alt_frame_rear', fn='Three screws hold the regulator.', note='Torque from Toyota.')
L('alt_brush_holder', 'Brush holder', a, [(hold, 'black'), (pads, 'brass')], A, out=ax(-0.440), src='der', fits='alt_regulator', fn='Guides the two brushes onto the slip rings.', note=SC + 'hole 20.7 mm, ring 26 mm outside, 28 mm long. Lugs and the brass straps from the brushes to the screws are by eye.')
L('alt_brush', 'Brush', a, [(brush, 'friction'), (tail, 'copper')], [A @ xf((0, 0, z), z=(*bd, 0), x=(*bn, 0)) for z in BZ], out=ax(-.440, *(bd * .036)), src='der', fits='alt_brush_holder alt_brush_spring alt_slip', fn='A block of soft carbon that feeds current to a slip ring. It wears down over the years.', note='Toyota wants 9.5 to 11.5 mm to stand out when new, 1.5 mm at the least. That is with the holder off the alternator, when the springs push the brushes all the way out. Fitted, as here, 3.2 mm shows. Width, thickness and the path of the lead are by eye.')
L('alt_brush_spring', 'Brush spring', a, (bspring, 'steel'), [A @ xf((*(bd * .0250), z), z=(*bd, 0), x=(*bn, 0)) for z in BZ], out=ax(-.440, *(bd * .052)), fits='alt_brush_holder alt_brush', fn='Presses the brush onto its ring.', note='By eye.')
L('alt_brush_screw', 'Brush holder screw', a, None, [rear((*BS[0], .0010)) @ xf(R=rot('z', 240)), rear((*BS[1], .0018)) @ xf(R=rot('z', 183))], same='alt_reg_screw', out=ax(-0.462), thread=(.004, .0007, .0080), fits='alt_regulator alt_rect_block', fn='Two screws hold the brush holder. They also join its two brushes to the regulator and the rectifier.', note='Torque from Toyota.')
L('alt_brush_cover', 'Brush holder cover', a, (cap, 'rubber'), A, out=ax(-0.482), fn='Keeps water and dust off the brushes.', note='A round closed cap, as drawn on ACRM033V2 19-43 and 19-54. The small hook on the arm drawn there is left out. Sizes by eye.')
L('alt_cover', 'Rear end cover', a, (cover, 'alu'), A, out=ax(-0.530), src='der', fn='Covers the electrical parts. Its slots let cooling air in.', note=SC + '35 mm deep, 119 mm across, with sunk pockets for the nuts. Slots and rim openings by eye. Toyota’s view from behind (RM915E 14-151) draws the unit about 24 mm longer and the cover as wide as the body, 134 mm instead of 120. With the hose elbow of the compressor as drawn on RM915E 55-41 that would not fit, so a photo of the van decides.')
L('alt_plate_terminal', 'Plate terminal', a, (link, 'steel'), A, out=ax(-0.548), src='der', fn='A small grounding tab under the cover bolt and the nut beside it.', note='Two holes with a step between them, one end round and one squarish, as drawn on ACRM033V2 19-43 and 19-45. Size by eye; the seat of the bolt in the cover is one sheet deeper to suit.')
L('alt_cover_nut', 'Cover nut', a, None, [rear((*p, z)) for p, z in zip(POST, (-.0068, -.0068, -.0080))], same='alt_stud_nut', out=ax(-0.566), thread=(.005, .0008, .0040), fits='alt_post', fn='Three nuts hold the rear cover.', note='Torque from Toyota.')
L('alt_cover_bolt', 'Cover bolt', a, (screwbolt(.005, .0140, threaded=.0140, n=16), 'steel'), rear((*CB, -.0068)), out=ax(-0.584), thread=(.005, .0008, .010), fits='alt_frame_rear', fn='The one bolt among the three nuts of the cover.', note='Torque from Toyota. Size by eye.')
L('alt_terminal_insulator', 'Terminal insulator', a, (insul, 'black'), A @ xf((CS_[0], .0330, CS_[1]), z=(0, 1, 0)), out=ax(-.348, 0, .046), via=[ax(0, 0, .046)], src='der', fn='A sleeve that keeps the live charge terminal off the cover.', note=SC + '20 mm across, 24 at the flange, 30 mm tall. It ends 63 mm above the shaft, as on RM915E 14-141, with a cup for the nut. Toyota’s drawing calls it the brush holder cover; its steps call it the terminal insulator.')
L('alt_terminal_nut', 'Terminal nut', a, (hexnut(.006, flange=False, n=18), 'steel'), A @ xf((CS_[0], .0558, CS_[1]), z=(0, 1, 0)), out=ax(-.348, 0, .072), via=[ax(0, 0, .072)], thread=(.006, .001, .0054), fits='alt_rect_pos', fn='Holds the insulator on the charge terminal.', note='Torque from Toyota.')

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
step(a, ['alt_bush'], 'Pull the sleeve nut out of the rear mounting ear.', back='Push the sleeve nut into the rear mounting ear.')
step(a, ['alt_wire_clamp'], 'Press the two legs of the wire clamp together and pull it out of the cord clip.', back='Snap the wire clamp into the slot of the cord clip.', src='ACRM033V2 19-52')
step(a, ['alt_stud_nut'], 'Undo the four nuts that hold the two halves together.', back='Tighten the four nuts. The one that holds the cord clip gets 5.4 N·m.', tool='8 mm socket', torque=(4.5,), src=q + '9')
step(a, ['alt_cord_clip'], 'Take the cord clip off its stud.', back='Lay the cord clip on the stud at the upper right, seen from the pulley.', src='ACRM033V2 19-52')
step(a, ['alt_frame_rear'], 'Draw the rear half off the bearing with a puller.', back='Press the rear half on slowly, with a 17 mm socket on the bearing seat.', tool='Bearing puller', src=q + '9')
step(a, ['alt_wave'], 'Take the square spring washer off the rear bearing.', back='Lay the square spring washer on the rear bearing.', src='ACRM033V2 19-52')
step(a, ['alt_slip', 'alt_cover_out', 'alt_bearing_rear', 'alt_cover_in', 'alt_fan_rear', 'alt_pole', 'alt_field', 'alt_fan_front', 'alt_shaft'], 'Lift the rotor out of the front half. The factory presses it together; here it is spread out to show what is inside.', back='Set the rotor into the front bearing.', care='Do not drop the rotor.', src=q + '9')
step(a, ['alt_stator'], 'Draw the stator out of the front half.', back='Press the stator into the front half.', care='Toyota leaves the stator in the front half and sells them as one.')
step(a, ['alt_stud'], 'Screw the four studs out of the front half.', back='Screw the four studs into the front half.')
step(a, ['alt_retainer_screw'], 'Undo the four retainer screws.', back='Tighten the four retainer screws.', tool='Cross-head screwdriver', torque=(3.0,), src='ACRM033V2 19-50')
step(a, ['alt_retainer'], 'Lift off the bearing retainer.', back='Fit the bearing retainer.', src='ACRM033V2 19-50')
step(a, ['alt_bearing_front'], 'Press the front bearing out of the frame.', back='Press the new front bearing in, pushing on its outer ring only.', tool='Press')
step(a, ['alt_frame_front'], 'What is left is the drive end frame.', back='Start with the bare drive end frame.')

mesh_up(__name__, only='alt_stud alt_retainer_screw alt_post alt_reg_screw alt_cover_bolt')
in_mesh(alt_rect_screw=[0, 301, 239, 176], alt_stud_nut=286, alt_cover_nut=[196, 196, 0], alt_terminal_nut=145)
slim(a, .60, alt_nut=1, alt_bearing_front=[1, .9], alt_shaft=1, alt_bearing_rear=[1, .9], alt_pulley=.8, alt_stator=[1, .6, .6, .5, .5, .6], alt_field=[1, .55, 1], alt_frame_front=1, alt_frame_rear=1)
APART = {i: 'rings and shields' for i in ('alt_bearing_front', 'alt_bearing_rear')}
linked(a, 'nut=pulley_nut pulley frame_front=drive_frame stud=drive_frame bearing_front=front_bearing retainer=bearing_retainer retainer_screw stator shaft=rotor fan_front=rotor pole=rotor field=rotor fan_rear=rotor slip=rotor bearing_rear=rear_bearing cover_in=bearing_cover_in cover_out=bearing_cover_out wave=washer cord_clip wire_clamp frame_rear=rect_frame bush=rect_frame post=rect_frame stud_nut=rect_frame_nut seal=seal_plate lead_boot=lead_insulator rect_neg=rectifier diode_neg=rectifier rect_block=rectifier diode_pos=rectifier rect_pos=rectifier rect_screw=rectifier_screw regulator reg_screw=regulator_screw brush_holder brush=brush_holder brush_spring=brush_holder brush_screw brush_cover cover=rear_cover cover_nut=rear_cover_nut plate_terminal cover_bolt=plate_terminal_bolt terminal_insulator terminal_nut')


def moves(say=print):
    """Turn the rotor a full circle and follow the current from the brushes and the windings to the charge stud. Returns what does not work."""
    going = ('alt_nut', 'alt_pulley', 'alt_shaft', 'alt_fan_front', 'alt_pole', 'alt_field', 'alt_fan_rear', 'alt_slip', 'alt_cover_in', 'alt_cover_out')
    ids = [i for i, p in PIECE.items() if p['asm'] == 'alternator']
    q_ = shapes(A, ids)
    bad = grip('alternator')
    still = [(i, m) for i in ids if i not in going + ('alt_bearing_front', 'alt_bearing_rear') for m in q_[i]]
    for d in range(0, 360, 20):
        for i in going:
            m = q_[i][0].rotate([0, 0, float(d)])
            bad += ['%s cuts %s by %.2f mm3 at %d degrees' % (i, j, v, d) for j, n in still for v in [shared(m, n)] if v > .05]
    part = lambda i, k, n=0: put(geo_of(i)[k][0], np.linalg.inv(A) @ PIECE[i]['at'][n])
    rings, leads = part('alt_slip', 1).decompose(), part('alt_stator', 4).decompose()
    holder, live = part('alt_brush_holder', 1), part('alt_regulator', 2)
    touch = [('brush %d' % (n + 1), q_['alt_brush'][n], 'its slip ring', rings[n]) for n in (0, 1)] + [('brush lead %d' % (n + 1), part('alt_brush', 1, n), 'the brush holder', holder) for n in (0, 1)]
    touch += [('the slip rings', part('alt_slip', 1), 'the field winding', part('alt_field', 1)), ('the brush holder', holder, 'the regulator', live), ('the regulator', live, 'the live plate', q_['alt_rect_pos'][0])]
    touch += [('winding end %d' % (n + 1), m, 'its terminal', part('alt_rect_block', 1)) for n, m in enumerate(leads)]
    touch += [('a diode', m, 'its bar', part('alt_rect_block', 2)) for m in q_['alt_diode_neg'] + q_['alt_diode_pos']] + [('a live diode', m, 'the live plate', q_['alt_rect_pos'][0]) for m in q_['alt_diode_pos']] + [('a ground diode', m, 'the ground plate', q_['alt_rect_neg'][0]) for m in q_['alt_diode_neg']]
    bad += ['%s does not touch %s, %.2f mm apart' % (a_, b_, v) for a_, m, b_, n in touch for v in [1000 * m.min_gap(n, .002)] if v > .06]
    if len(rings) != 2 or rings[0].min_gap(rings[1], .002) < .0005:
        bad.append('the two slip rings are not apart')
    say('  alternator: rotor and fans turn free, brushes, windings, diodes and charge stud are joined; one lead between regulator and winding is not drawn')
    return bad

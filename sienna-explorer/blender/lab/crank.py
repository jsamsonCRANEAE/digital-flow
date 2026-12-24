"""Crankshaft with its bearings, thrust washers, rear seal and flex plate. Axial positions are scaled from Toyota's side view, NCF209E EG-53."""
from core import *

J = [(.3916, .3664), (.2761, .2507), (.1704, .1471), (.0551, .0266)]          # main journals, front to rear: where each begins and ends
MID = [(a + b) / 2 for a, b in J]
WID, WALLS = (.0224, .0190, .0190, .0224), (.0024935, .0024875, .0024875, .0024935)
MB = .0330                                                    # main bearing bore 66.0 mm
PL, PF = .02115, .00005                                       # between the webs at a crank pin, and how proud the ground ring on each web stands: 21.05 mm for a 20.81 mm rod
N = 64
u = lambda n: V(math.sin(PSI[n]), 0, math.cos(PSI[n]))         # the way each throw points as the engine is drawn
throw = lambda n: u(n) * STROKE / 2
asm('crank', 'Crankshaft and flex plate', 'Turns the push of six pistons into rotation. It runs on oil films in four main bearings, and the flex plate passes its turning force to the automatic transaxle.',
    note='Taken apart with the engine upside down on a stand, after the main bearing caps are off (see the cylinder block).')

# ---- forged webs: each is an arm round a journal and a pin, with a weight on the far side ----
turnv = lambda v, deg: rot('y', deg) @ v


def web(y0, y1, pins, heavy=None, R=.0870, half=62, arm=.0325):
    """Web between y0 and y1. pins: throws it carries; heavy: direction of its weight (degrees from pin 1 upward)."""
    cs = [CS.circle(.0350, 48)] + [CS.circle(arm, 48).translate([float(throw(k)[0]), float(throw(k)[2])]) for k in pins]
    pts = m3.CrossSection.batch_boolean(cs, m3.OpType.Add).hull().to_polygons()[0]
    out = [splate(pts, y0, y1, 'xz', .0022)]
    if heavy is not None:
        d = turnv(u(1), heavy)
        q = [tuple((turnv(d, a) * R)[[0, 2]]) for a in np.linspace(-half, half, 21)] + [tuple((turnv(d, s * a) * r)[[0, 2]]) for s, a, r in ((1, 88, .040), (1, 125, .030), (-1, 125, .030), (-1, 88, .040))]
        out.append(splate(q, y0, y1, 'xz', .0028))
    return join(out, k=.004)


def bevel(y, sign, toward, r0, r1, deep):
    """Cutter that slopes the outer edge of a web on the side facing sign, but only on the half that points toward the given direction."""
    ring = slathe([(r0, 0), (r1, -deep), (r1 + .03, -deep), (r1 + .03, .02), (r0, .02)], (0, y, 0), (0, sign, 0))
    return meet(ring, sbox(toward * .0650 + V(0, y, 0), (.150, .2, .100), .002, np.column_stack([np.cross([0, 1, 0], toward), [0, 1, 0], toward])), k=.004)


P0, P1 = {n: Y[n] - PL / 2 for n in Y}, {n: Y[n] + PL / 2 for n in Y}
up = u(1)
W = [cut(web(P1[1], J[0][1], [1], 180), bevel(J[0][1], 1, up, .0462, .0700, .0145), k=.004), web(P1[2], P0[1], [1, 2], 178.6, half=58),
     cut(web(J[1][0], P0[2], [2], 240, .0750, 34), bevel(J[1][0], -1, turnv(up, 240), .0520, .0740, .0060), bevel(J[1][0], -1, turnv(up, 60), .0560, .0740, .0050), k=.003),
     cut(web(P1[3], J[1][1], [3], 60, .0750, 34), bevel(J[1][1], 1, turnv(up, 60), .0520, .0740, .0060), bevel(J[1][1], 1, turnv(up, 240), .0560, .0740, .0050), k=.003), web(P1[4], P0[3], [3, 4]),
     cut(web(J[2][0], P0[4], [4], 120, .0750, 34), bevel(J[2][0], -1, turnv(up, 120), .0520, .0740, .0060), bevel(J[2][0], -1, turnv(up, 300), .0560, .0740, .0050), k=.003),
     cut(web(P1[5], J[2][1], [5], 300, .0750, 34), bevel(J[2][1], 1, turnv(up, 300), .0520, .0740, .0060), bevel(J[2][1], 1, turnv(up, 120), .0560, .0740, .0050), k=.003), web(P1[6], P0[5], [5, 6], 1.4, half=58),
     cut(web(J[3][0], P0[6], [6], 0), bevel(J[3][0], -1, -up, .0462, .0700, .0145), k=.004)]
SPAN = [(P1[1], J[0][1]), (P1[2], P0[1]), (J[1][0], P0[2]), (P1[3], J[1][1]), (P1[4], P0[3]), (J[2][0], P0[4]), (P1[5], J[2][1]), (P1[6], P0[5]), (J[3][0], P0[6])]
raw = U([e.thin(cast(w, h=.0014, tol=.00016), 1350) ^ box((0, (a + b) / 2, 0), (.3, b - a, .3)) for w, (a, b) in zip(W, SPAN)])
A0 = .00018                                                   # how proud the ground faces beside each journal stand
neck = lambda r, y0, y1, c=(0, 0, 0): turn([(0, y0), (r - .0004, y0), (r - .0004, y0 + .0014), (r, y0 + .0020), (r, y1 - .0020), (r - .0004, y1 - .0014), (r - .0004, y1), (0, y1)], c, (0, 1, 0), N)      # a journal with a rolled groove at each end
spin = lambda pts, n=N, c=(0, 0, 0): turn(pts, c, (0, 1, 0), n)
bright = [neck(JR, b - .0004, a + .0004) for a, b in J[1:3]] + [neck(JR, J[0][1] - .0004, J[0][0]), neck(JR, J[3][1], J[3][0] + .0004)]
bright += [neck(CR, P0[n] - .0004, P1[n] + .0004, throw(n)) for n in Y]
bright += [spin([(0, y - .001), (.0368, y - .001), (.0368, y + s * A0), (0, y + s * A0)] if s > 0 else [(0, y - A0), (.0368, y - A0), (.0368, y + .001), (0, y + .001)]) for (a, b) in J for y, s in ((a, -1), (b, 1)) if y not in (J[0][0], J[3][1])]
bright += [turn([(0, a), (.0312, a), (.0312, b), (0, b)], throw(n), (0, 1, 0), 48) for n in Y for a, b in ((P0[n] - .001, P0[n] + PF), (P1[n] - PF, P1[n] + .001))]
TIP, SEAT = .4885, .4270                                       # front end of the nose, and the shoulder the timing sprocket stands on
nose = spin([(0, .3900), (.0228, .3900), (.0228, .4104), (.0222, .4110), (.0202, .4110), (.0202, .4262), (.0194, SEAT), (.0146, SEAT), (.0146, .4284), (.0150, .4290), (.0150, TIP - .0014), (.0136, TIP), (0, TIP)], 64)
nose -= U([box(FLATS * s * .0302 + V(0, .4014, 0), (.02, .0126, .0220), np.column_stack([FLATS, [0, 1, 0], np.cross(FLATS, [0, 1, 0])])) for s in (-1, 1)])                                                  # two ground flats that turn the oil pump
nose -= U(M.batch_hull([cyl((0, y, .0118), (0, y, .03), .0025, n=20) for y in (SEAT + .0060, .4840)]),                                # keyway
          screwhole((0, .4720, 0), (0, 1, 0), .014, .0370, p=.002) ^ cyl((0, .40, 0), (0, .48, 0), .0077, n=N), spin([(0, .4710), (.0077, .4710), (.0077, TIP - .0070), (.0112, TIP + .0002), (0, TIP + .0002)], 40), spin([(0, .4255), (.0062, .4300), (.0062, .4400), (0, .4400)], 24))
FB_, FF, FR = .0384, .0129, .0467                              # flange bolt circle, its rear face and radius
fl = spin([(0, .0042), (.0205, .0042), (.0211, .0048), (.0211, FF), (FR - .0008, FF), (FR, FF + .0008), (FR, .0256), (FR - .0010, .0266), (0, .0266)], N) - spin([(0, -.0100), (.0157, -.0100), (.0157, .0152), (.0122, .0184), (.0122, .0287), (.0, .0322)], 40)
circle = lambda r, k, a0=0.: [V(r * math.cos(a), 0, r * math.sin(a)) for a in a0 + np.arange(k) * 2 * np.pi / k]
F8 = circle(FB_, 8)
fl -= U([put(tap(.010, .0165, 14, .00125), in_step(xf(p + V(0, FF, 0), z=(0, -1, 0)), .00125)) for p in F8])
mouth = lambda p, d, r=.0028: turn([(0, -.0120), (r, -.0120), (r, -.0016), (r * 1.9, .0004), (0, .0004)], p, d, 20)
oil, core_ = [], [V(0, y, 0) for y in MID]                     # each journal has a hole to its middle; a slanting passage runs on from there to every crank pin beside it
for m_, q in zip(core_, (-32, 90, -90, -32)):
    d = turnv(up, q)
    oil += [mouth(m_ + d * JR, d), cyl(m_ - d * .0030, m_ + d * (JR - .010), .0028, n=20)]
for n, j, q in ((1, 0, -34), (2, 1, -30), (3, 1, -26), (4, 2, -30), (5, 2, 35), (6, 3, 35)):
    d = turnv(u(n), q)
    p = throw(n) + V(0, Y[n], 0) + d * CR
    oil += [mouth(p, d), cyl(core_[j], p - d * .0060, .0026, n=20)]
oil = U(oil)
shaft = U(bright, nose, fl) - oil
L('crankshaft', 'Crankshaft', 'crank', [((raw - oil).simplify(4e-5), 'iron'), (shaft, 'machined')], at=ENG, out=(0, 0, -.0600), src='der', fn='One forged piece with four main journals, six crank pins and nine balance weights.',
  note='Journals 61.0 mm, crank pins 53.0 mm, stroke 83.0 mm, bore pitch and bank offset are Toyota’s. Lengths, webs, weights, flange, pump flats and seven of the ten oil holes are scaled from its side view, good to about 1 mm. The holes of journal 2 and pins 2 and 5 are hidden there; those, the hole size and the passages inside are by eye.')
key = M.batch_hull([cyl((0, 0, z), (0, 0, z + .0001), r, n=20).translate([0, y, 0]) for y in (-.0225, .0225) for z, r in ((0, .0024), (.0052, .0024), (.0056, .0020))])
L('crank_key', 'Crankshaft key', 'crank', [(key, 'steel')], at=sit((0, .4560, .0119)), via=[(0, 0, .0120), (0, .0800, .0120)], out=(0, .0800, -.0480), src='est', fits='crankshaft', fn='Locks the timing sprocket and the pulley to the crankshaft.', note='Size by eye, to suit the keyway in Toyota’s drawing.')

# ---- main bearings ----
for ids, k, w, t, nm in (('14', (0, 3), .0224, WALLS[0], 'journals 1 and 4'), ('23', (1, 2), .0190, WALLS[1], 'journals 2 and 3')):
    pr = shell_profile(MB, t, w)
    clr = 'Oil clearance 0.014 to 0.034 mm' if ids == '14' else 'Oil clearance 0.026 to 0.046 mm'
    L(f'main_bearing_upper_{ids}', f'Main bearing, upper half, {nm}', 'crank', half_shell(pr, MB, t, -w * .28, n=N, holes=[(90, .0030), (38, .0020), (142, .0020)], groove=(.0016, .0010)), at=[sit((0, MID[i], 0)) for i in k], out=(0, 0, .0400), src='pub',
      fits='block', fn='Sits in the block. Its groove spreads oil round the journal and feeds the drilled passages to the rods.', note=f'Width {w * 1000:.1f} mm and wall {t * 1000:.2f} mm are Toyota’s. {clr}. Groove and hole sizes are by eye.')
    L(f'main_bearing_lower_{ids}', f'Main bearing, lower half, {nm}', 'crank', half_shell(pr, MB, t, -w * .28, n=N), at=[sit((0, MID[i], 0), rot('x', 180)) for i in k], out=(0, 0, -.1750), src='pub',
      fits=f'main_cap_{k[0] + 1} main_cap_{k[1] + 1}', fn='Sits in the bearing cap and carries most of the load. It has no groove.', note=f'Width {w * 1000:.1f} mm and wall {t * 1000:.2f} mm are Toyota’s. {clr}.')

# ---- thrust washers at journal 2, grooves outward ----
TW = .001955
TY = [J[1][1] + A0 + .00007 + TW, J[1][0] - A0 - .00007 - TW]         # where the washers meet the block: .14 mm end play
tw = turn([(.0336, 0), (.0413, 0), (.0415, .0002), (.0415, TW), (.0336, TW)], n=72).trim_by_plane([1, 0, 0], .0003)
groove = lambda a: place(M.batch_hull([ball((r, 0, TW + .0004), .0011, 12) for r in (.030, .045)]), (0, 0, 0), rot('z', a))
twg = tw - U(groove(-32), groove(32))
tab = rbox((.0432, 0, TW / 2), (.0060, .0080, TW), .0006, 6) ^ box((.0440, 0, TW / 2), (.0060, .02, TW))
L('thrust_washer_upper', 'Upper thrust washer', 'crank', [(twg, 'machined')], at=[sit((0, TY[0], 0), z=(0, -1, 0), x=(0, 0, 1)), sit((0, TY[1], 0), z=(0, 1, 0), x=(0, 0, 1))], via=[(0, 0, .0390)], out=[(0, -.0140, .0400), (0, .0140, .0400)], src='der', fn='Stops the crankshaft from sliding back and forth.',
  note='Thickness 1.955 mm (book 1.93 to 1.98). Two washers above and two below, all at the second journal from the front, with their oil grooves facing the crank. Diameters by eye.')
L('thrust_washer_lower', 'Lower thrust washer', 'crank', [(twg + tab, 'machined')], at=[sit((0, TY[0], 0), z=(0, -1, 0), x=(0, 0, -1)), sit((0, TY[1], 0), z=(0, 1, 0), x=(0, 0, -1))], via=[(0, 0, -.1600)], out=[(0, -.0140, -.1750), (0, .0140, -.1750)], src='der', fn='Same washer with a tab that drops into a slot in the No. 2 cap, so it cannot spin.', note='Thickness 1.955 mm (book 1.93 to 1.98). Tab size by eye.')

# ---- rear oil seal in its retainer: +z of the seal and bolts points to the clutch end ----
RB6, PIN = RET6, RET_PIN
RAIL = -.0700
SBORE = .0555                                                 # to suit the bolt spacing on RM917E 14-13
mr = lambda pts: [(-x, z) for x, z in pts] + [(x, z) for x, z in pts[::-1]]
edge = [(.1060, RAIL), (.1060, -.0640), (.0985, -.0610), (.0985, .0010), (.0865, .0150), (.0800, .0225), (.0430, .0640), (.0330, .0680), (0, .0700)]
floor_ = [(.0920, -.0650), (.0890, -.0600), (.0890, -.0060), (.0790, .0070), (.0700, .0140), (.0400, .0510), (.0300, .0600), (0, .0615)]      # hollow on the side of the block, inside the sealed edge
body = [splate(mr(edge), .0070, .0156, 'xz', .0012), scyl((0, .0005, 0), (0, .0156, 0), .0625, e=.0015), sbox((0, .0100, RAIL + .0035), (.2120, .0120, .0070), .0012)]
body += [scyl((x, .0070, z), (x, .0156, z), .0095, e=.0010) for x, z in RB6] + [scyl((x, .0050, z), (x, .0156, z), .0060, e=.0008) for x, z in PIN]
body += [srod((s * .0480, .0060, .0450), (s * .0390, .0060, .0600), .0024) for s in (-1, 1)] + [splate([(s * .0545, RAIL), (s * .0435, RAIL), (s * .0440, -.0560), (s * .0520, -.0500)][::s], .0030, .0090, 'xz', .001) for s in (-1, 1)]
r_ = cut(join(body, k=.004), splate(mr(floor_), .0102, .03, 'xz', .001), k=.0016)
r_ = join(r_, [scyl((x, .0096, RAIL), (x, .0096, -.0545), .0060, e=.001) for x, _ in RET_PAN], k=.002)
r_ = e.thin(cast(r_, h=.0013, tol=.00015), 3200) ^ box((0, .00704, .0), (.3, .01306, .1400))
r_ -= U(cbore((0, .0005, 0), (0, .0150, 0), SBORE, .0007, 72), [cyl((x, 0, z), (x, .02, z), .0033, n=24) for x, z in RB6], [cyl((x, 0, z), (x, .0070, z), .0086, n=32) for x, z in RB6], [cyl((x, .0073, z), (x, .02, z), .00205, n=20) for x, z in PIN], [screwhole((x, y - BACK + .0136, RAIL), (0, 0, -1), .006, .0120, sit((0, BACK - .0136, 0))) for x, y in RET_PAN])
face = box((0, .0134, 0), (.3, .0010, .3)) + box((0, .0085, RAIL), (.3, .02, .0012)) + cyl((0, 0, 0), (0, .02, 0), SBORE + .0005, n=72) + U([cyl((x, .0060, z), (x, .0073, z), .0090, n=32) for x, z in RB6])
m_, c_ = split(r_, face)
L('rear_retainer', 'Rear oil seal retainer', 'crank', [(c_, 'alu_rough'), (m_, 'machined')], at=sit((0, BACK - .0136, 0)), out=(0, -.0500, -.0600), via=[(0, -.0300, 0)], src='der', fn='Aluminum plate that closes the back of the crankcase and holds the rear oil seal.',
  note='Outline, bolt places, seal bore and the side profile (13.1 mm deep, 6.6 mm at the bolted edge, hollowed 3.4 mm on the side of the block) are scaled from Toyota’s sealant drawing with its two sections and from the block’s rear view, to about half a millimeter in depth and 2 mm across. The ribs are by eye.')
sl = turn([(FR + .0006, -.0008), (.0540, -.0008), (SBORE, 0), (SBORE, .0085), (.0540, .0092), (.0512, .0092), (.0512, .0080), (.0534, .0074), (.0534, .0016), (.0500, .0010), (.0495, .0050), (FR + .0014, .0062), (FR - .0002, .0052), (FR + .0008, .0034), (.0484, .0004)], n=72)
rim = turn([(SBORE - .0010, .0012), (SBORE - .0002, .0012), (SBORE - .0002, .0080), (SBORE - .0010, .0080)], n=72)
spr = turn([(.0486 + .0009 * math.cos(a), .0056 + .0009 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]], n=72)
L('rear_seal', 'Rear crankshaft oil seal', 'crank', [(sl - spr, 'rubber'), (spr, 'steel')], at=sit((0, BACK - .0039, 0), z=(0, -1, 0)), out=(0, -.0720, -.0600), via=[(0, -.0300, 0)], fits='rear_retainer crankshaft', flex='crankshaft', src='est',
  fn='Its lip rides on the crankshaft flange and keeps the oil in.', note='Toyota gives no size. Drawn to fit the retainer and flange as scaled; the lip, garter spring and steel-backed rim are typical.')
L('retainer_bolt', 'Seal retainer bolt', 'crank', [(screwbolt(.006, .0200, n=12), 'dark_steel')], at=[sit((x, BACK - .0066, z), z=(0, -1, 0)) for x, z in RB6], out=(0, -.0950, -.0600), via=[(0, -.0400, 0)], thread=(.006, .001, .0134), src='est', fn='Six of them hold the retainer to the block.', note='Count and torque are Toyota’s. Thread and length by eye.')

# ---- flex plate: spacer, plate, spacer, eight bolts ----
H0 = FF - .0065                                                # hub plane: behind the front spacer
holes8 = lambda r, y0, y1: [cyl(p + V(0, y0, 0), p + V(0, y1, 0), r, n=20) for p in F8]
disk = lambda r, ri, t, k: turn([(ri, 0), (r - .0005, 0), (r, .0005), (r, t - .0005), (r - .0005, t), (ri, t)], n=k)
place8 = lambda m: m - U([cyl((*q, -.01), (*q, .02), .0053, n=20) for q in [(FB_ * math.cos(a), FB_ * math.sin(a)) for a in np.arange(8) * np.pi / 4]])
SP = .0520                                                     # both spacers are the same size in Toyota's drawing
L('flex_front_spacer', 'Flex plate front spacer', 'crank', [(place8(disk(SP, .0213, .0065, 64)), 'steel')], at=sit((0, FF, 0), z=(0, -1, 0)), out=(0, -.1150, -.0600), via=[(0, -.0500, 0)], fits='crankshaft', src='est',
  fn='Thick washer between the crankshaft flange and the flex plate.', note='A disc with eight bolt holes round an open middle, about a third as wide as the ring gear, as Toyota draws it. Thickness by eye.')
T, DISH = .0028, .0024
prof = [(.0213, 0), (.0588, 0), (.0612, DISH), (.1430, DISH), (.1430, DISH + T), (.0604, DISH + T), (.0580, T), (.0213, T)]      # the step is just steep enough to be drawn as an edge, so the flats stay flat
plate = place8(turn(prof, n=96))
ra = lambda k, a0=0.: a0 + np.arange(k) * 2 * np.pi / k
RH_, RC = .0994, .1143                                         # big round holes and converter bolts, from the middle: .64 and .74 of the ring gear, as in Toyota's drawing. Sellers of this converter list a bolt circle of 9.0 in, 228.6 mm
pads = [place(M.batch_hull([rbox((RC, 0, DISH + T - .0004), (.0290, .0290, .0032), .0012, 6), box((RC, 0, DISH + T - .0012), (.0310, .0310, .0004))]), (0, 0, 0), rot('z', math.degrees(a))) for a in ra(6)]
plate = U(plate, pads) - U([cyl((RH_ * math.cos(a), RH_ * math.sin(a), -.01), (RH_ * math.cos(a), RH_ * math.sin(a), .04), .0208, n=48) for a in ra(6, np.pi / 6)], [cyl((RC * math.cos(a), RC * math.sin(a), -.01), (RC * math.cos(a), RC * math.sin(a), .04), .0052, n=24) for a in ra(6)])
K, MD = 122, .0025                                              # teeth and tooth size (module), worked out, not published: the pinion on DR012N EG-31 only fits a module of 2.5 to 2.6; the starter's opening in the A541E's bell stands 171.8 +/-1.5 mm from the crank (40-14, D27652), and the ring gear has to pass through the bell's 156 mm radius. Toyota's oblique drawing of the plate gave 325 +/-10 mm, this one has 310
RP_ = K * MD / 2
cog = CS([[(r * math.cos(q), r * math.sin(q)) for i in range(K) for r, f in ((RP_ - 1.25 * MD, -.385), (RP_, -.245), (RP_ + MD, -.13), (RP_ + MD, .13), (RP_, .245), (RP_ - 1.25 * MD, .385)) for q in [2 * math.pi * (i + f) / K]]])
gear_ = cog.extrude(.0118) ^ turn([(.1385, 0), (.1491, 0), (.1552, .0030), (.1552, .0118), (.1385, .0118)], n=K)
gear_ = (gear_ - cyl((0, 0, -.01), (0, 0, .02), .1429, n=120)).translate([0, 0, DISH - .0006])
weld = U([turn([(.1385, DISH + T - .0004), (.1432, DISH + T - .0004), (.1432, DISH + T + .0030), (.1423, DISH + T + .0022), (.1411, DISH + T + .0008), (.1385, DISH + T)], n=120) ^ M.batch_hull([cyl((0, 0, 0), (0, 0, .04), .001, n=6), *[cyl((.17 * math.cos(a + d), .17 * math.sin(a + d), 0), (.17 * math.cos(a + d), .17 * math.sin(a + d), .04), .001, n=6) for d in (-.09, .09)]]) for a in ra(6, np.pi / 6)])
L('flex_plate', 'Flex plate with ring gear', 'crank', [(U(plate, weld), 'steel'), (gear_, 'machined')], at=sit((0, H0, 0), z=(0, -1, 0)), out=(0, -.1550, -.0600), via=[(0, -.0600, 0)], fits='crankshaft', src='est', fn='Thin steel disc that carries the torque converter and flexes as it swells. The starter turns the engine by its toothed rim.',
  note='Eight crank bolts, six large round holes and six converter bolts on square pads between them are placed as in Toyota’s drawing. Thickness and the shallow step are by eye. No source prints the number of teeth: 122 is worked out from the drawn starter pinion and from the place and width of the gearbox’s bell in Toyota’s square view of it. The converter bolts stand on the 9.0 inch circle that sellers list. Counting them on the van would settle it.')
L('flex_rear_spacer', 'Flex plate rear spacer', 'crank', [(place8(disk(SP, .0213, .0035, 64)), 'steel')], at=sit((0, H0 - T, 0), z=(0, -1, 0)), out=(0, -.2000, -.0600), via=[(0, -.0600, 0)], fits='crankshaft', src='est', fn='Spreads the clamping force of the eight bolts.', note='As wide as the front spacer, as Toyota draws it. Thickness by eye.')
L('flex_bolt', 'Flex plate bolt', 'crank', [(screwbolt(.010, .0270, .00125, af=.014, h=.0075, n=14), 'dark_steel')], at=[sit(p + V(0, H0 - T - .0035, 0), z=(0, -1, 0)) for p in F8], out=(0, -.2350, -.0600), via=[(0, -.0600, 0)], thread=(.010, .00125, .0150), fits='crankshaft', src='est', fn='Eight bolts clamp the flex plate to the crankshaft.', note='Count and torque are Toyota’s. Thread and length by eye.')

# ---- crank sensor: own +z points away from the crank, own x toward the timing end ----
CK = xf(CKS * (WHEEL + .0010) + V(0, CKS_Y, 0), z=CKS, x=(0, 1, 0))
cap_ = U(turn([(0, .0006), (.0046, .0006), (.0052, .0012), (.0052, .0150), (.0062, .0156), (.0062, .0185), (.0052, .0191), (.0052, .0230), (0, .0230)], n=32), rbox((0, 0, .0270), (.0150, .0170, .0120), .0025, 8),
         rbox((.0010, -.0020, .0390), (.0120, .0190, .0160), .0022, 8)) - rbox((.0010, -.0020, .0440), (.0090, .0160, .0160), .0014, 6)
cap_ += rbox((.0080, -.0020, .0415), (.0030, .0060, .0080), .0006, 4)                                                     # latch for the plug
ear = M.batch_hull([rbox((-.0020, .0060, .0270), (.0030, .0100, .0120), .0006, 5), cyl((-.0035, .0165, .0270), (-.0005, .0165, .0270), .0068, n=32)]) - cyl((-.01, .0165, .0270), (.01, .0165, .0270), .0033, n=24)
L('crank_sensor', 'Crankshaft position sensor', 'crank', [(cap_ - ear, 'plastic'), (cyl((0, 0, 0), (0, 0, .004), .0024, n=20) - cap_, 'steel'), (ear, 'steel'), (oring(.0052, .0009, n=32).translate([0, 0, .0110]) - cap_, 'rubber'), (U([rbox((.0010, y, .0405), (.0008, .0024, .0100), .0003, 4) for y in (-.0055, .0015)]) - cap_, 'brass')],
  at=ENG @ CK, out=CKS * .0700 + V(0, .0500, 0), via=[CKS * .0060], src='est', fn='A coil and magnet that send one pulse for every tooth of the wheel on the timing sprocket, so the computer knows where the crankshaft is.', note='Pick-up coil type with one ear, as Toyota shows. Size, angle and place are by eye. It bolts to the oil pump body.')
L('crank_sensor_bolt', 'Crank sensor bolt', 'crank', [(screwbolt(.006, .0120, n=12), 'dark_steel')], at=sit((CK @ [-.0005, .0165, .0270, 1])[:3], z=(0, 1, 0)), out=CKS * .0700 + V(0, .0800, 0), via=[(0, .0600, 0)], thread=(.006, .001, .0080), src='est', fn='Holds the crank sensor.', note='Torque is Toyota’s; the thread is by eye. The length, 12 mm, is on no page: it follows from the oil passage of the pump behind the hole, which a longer bolt would enter.')
mesh_up(__name__, only='crank_sensor_bolt flex_bolt')

step('crank', ['crank_sensor_bolt'], 'Undo the bolt of the crank sensor.', back='Tighten the sensor bolt.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-14')
step('crank', 'crank_sensor', 'Pull the crank sensor straight out of the oil pump body.', back='Oil its O-ring and push the sensor in.', care='Its tip is magnetic: keep it away from metal dust.', src='RM917E 14-3, 14-14')
step('crank', 'flex_bolt', 'Hold the crankshaft still and undo the eight flex plate bolts.', back='Tighten the eight bolts crosswise in several passes.', tool='Flywheel holder, 14 mm socket', torque=(83, ''), src='RM915E 14-154')
step('crank', ['flex_rear_spacer', 'flex_plate', 'flex_front_spacer'], 'Take off the rear spacer, the flex plate and the front spacer.', back='Put on the front spacer, the flex plate and the rear spacer.', care='Mark which side of the plate faces the engine.', src='RM915E 14-154')
step('crank', 'retainer_bolt', 'Undo the six small bolts of the seal retainer.', back='Tighten the six bolts evenly in several passes.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-10, 14-13')
step('crank', ['rear_retainer', 'rear_seal'], 'Pry off the retainer at its two cast ledges; the seal comes with it and its lip bends over the flange.', back='Lay a 2 to 3 mm bead of sealant, grease the seal lip and fit the retainer within three minutes. Drive a new seal in flush first.', tool='Taped screwdriver, seal driver', src='RM917E 14-10, 14-13')
step('crank', 'crank_key', 'Lift the key out of the nose of the crankshaft.', back='Press the key into its slot.')
step('crank', ['main_bearing_lower_14', 'main_bearing_lower_23', 'thrust_washer_lower'], 'With the caps off, slide the lower bearing halves and lower thrust washers out of them.', back='Press the plain halves into the numbered caps, dry behind and oiled in front. Set the lower thrust washers on cap 2, tabs in their slots and oil grooves outward.', care='Keep every piece with its own cap.', src='RM917E 14-66')
step('crank', 'crankshaft', 'Lift the crankshaft straight out of the block.', back='Oil the bearings and lower the crankshaft in. Check that it has 0.04 to 0.24 mm end play.', tool='Two people or a hoist', src='RM917E 14-50, 14-66')
step('crank', ['main_bearing_upper_14', 'main_bearing_upper_23', 'thrust_washer_upper'], 'Slide the upper bearing halves and upper thrust washers out of the block.', back='Press the grooved halves into the block: wide ones at journals 1 and 4, narrow ones at 2 and 3. Slide in the thrust washers with their oil grooves outward.', care='The oil holes must line up.', src='RM917E 14-65, 14-66')

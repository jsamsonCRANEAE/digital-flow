"""The four camshafts with their bearing caps, seals and the sprung gear pair on the exhaust ones. Order and shape of lobes, bearings and hexagons from Toyota's side by side views (NCF209E EG-55 without VVT-i, DR012N EG-12 with it), places along the head from heads.py.
The camshafts are drawn with cylinder 1 at the top and the marks of the belt in line. Their solids are built as Toyota lays them in, where the dots on the gears meet and every valve of the bank is shut (RM917E 14-4, 14-6), and turned back from there."""
from heads import *

RJ = .0134835                                                  # bearing journals, 26.967 mm
SHAFT_ = .0112
LOBE = {-1: .04216, 1: .04201}                                 # lobe height, intake and exhaust
NOSE = .4440                                                   # where the cam pulley sits, same on both banks
LAND, SEAL_W = .0190, .0080                                    # front end of an exhaust camshaft, and its oil seal
PEAK = {1: 248, -1: 478}                                       # crank angle, after a cylinder has fired, at which its exhaust and intake valves are open widest. NCF209E EG-47 prints 46 before bottom to 2 after top and 4 before top to 44 after bottom, for the engine without VVT-i. With it the camshaft rests in its latest position, opening 4 after top (DR012N EG-3)
BENCH = {1: 123, -1: 3}                                        # this much further round, in crank degrees, the camshafts of a bank stand when Toyota lays them in: the dots on the gears meet and every valve is shut
SPIN = {(b, k): xf(R=rot('y', k * BENCH[b] / 2)) for b in (1, -1) for k in (1, -1)}      # and this turns them back, so that the pin of the pulley stands at the mark
FF_ = {b: {k: {n: ((BENCH[b] - 120 * (n - 1) - PEAK[k]) / 2 + 180) % 360 - 180 for n in CYL[b]} for k in (1, -1)} for b in (1, -1)}      # how far each cylinder's lobes have turned past their valves, for the firing order 1 to 6
NT, RP = 40, CAMT                                              # teeth of the gears between the camshafts (counted on RM1088E 14-27) and their pitch radius
HELIX = math.tan(math.radians(20)) / RP                        # turn of the teeth, radians per metre
GY = lambda b: LAST[b] - .0870                                 # front face of the exhaust cam gear
polar = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
BOSS = .0195                                                   # hub of the exhaust cam gear, on which the sub-gear turns
PINS = polar(.0268, 158.6), polar(.0268, 201.4)                   # pins of main gear and sub-gear that the ring spring pushes apart
SERV = polar(.0300, 100)                                       # service bolt
HOLES = [polar(.0310, a) for a in (70, 190, 310)]              # three holes for the turning tool
NOSEIN = lambda b: LAST[b] - .0897                             # shoulder on the intake camshaft that the valve timing controller is pressed against (see vvt.py)
NOSE_Z = .0055, .0103                                           # the holes in it that send oil into the controller to the early and to the late side, from the front face of the gears: right behind the shoulder and 5 mm further (RM1088E 14-28, good to 2)
NOSE_A = lambda b: (-28 + 180 * (b < 0), 40 + 180 * (b < 0))     # and the way they face, on that page about 118 and 50 degrees from the pin
NOSE_R, NUT_D, NUT_P = .0170, .0330, .0015                     # the end of the intake camshaft that carries the controller, and its left-hand thread
PIN_R, PIN_A = .0187, lambda b: 90 + 180 * (b < 0)             # pin that sets the controller on the camshaft
LEFT = lambda z0, z1, inner=False: thread(NUT_D, NUT_P, -z1, -z0, 48, inner).rotate([180, 0, 0]).mirror([1, 0, 0])      # that thread, about z from z0 to z1


def GEAR_AT(b, k, local=False):
    """Frame of a cam gear: z toward the clutch end from the front face of the exhaust gear, x toward the other camshaft as the shafts are laid in. local: for the solid of the camshaft itself, from its own axis."""
    return xf((0 if local else b * (CEX if k > 0 else CIN), GY(b), 0 if local else S1), z=(0, -1, 0), x=(-b * k, 0, 0)) @ (np.eye(4) if local else xf(R=rot('z', -k * BENCH[b] / 2)))


def gear_outline(shrink):
    """Involute teeth, tooth 0 on +x. shrink: play on each side of a tooth."""
    m, al = 2 * RP / NT, math.radians(21)
    rb, ro, rr = RP * math.cos(al), RP + .92 * m, RP - 1.15 * m
    inv = lambda r: math.tan(math.acos(min(1, rb / r))) - math.acos(min(1, rb / r))
    half = lambda r: math.pi / (2 * NT) - shrink / RP + inv(RP) - inv(max(r, rb))
    side_ = [(rr, half(rb) + .012), (rb + .0001, half(rb))] + [(r, half(r)) for r in np.linspace(rb + .0004, ro - .0002, 4)] + [(ro, half(ro) - .008)]
    tooth = [(r, -a) for r, a in side_] + [(r, a) for r, a in side_[::-1]]
    return CS([[(r * math.cos(a + 2 * math.pi * i / NT), r * math.sin(a + 2 * math.pi * i / NT)) for i in range(NT) for r, a in tooth]])


def gear(z0, z1, hand, half=False, shrink=.000025):
    """Helical gear from z0 to z1; the teeth line up with +x at z = 0."""
    turned = lambda z: math.degrees(hand * HELIX * z)
    m = gear_outline(shrink).extrude(z1 - z0, 6, turned(z1 - z0)).rotate([0, 0, turned(z0) + (180 / NT if half else 0)]).translate([0, 0, z0])
    ro = RP + .0019
    return m ^ turn([(0, z0), (ro - .0014, z0), (ro + .0004, z0 + .0011), (ro + .0004, z1 - .0011), (ro - .0014, z1), (0, z1)], n=NT * 2)


def _flank(k, v=.0134, nose=.0045, half=math.radians(57)):
    """Sizes of a lobe: round nose, then a stretch where the face rises at a steady rate v (that is also how far off the middle it touches the shim), then a smooth run into the round part. The steady stretch w is set so that the valve opens and closes half of 228 crank degrees from its widest point."""
    d = LOBE[k] - RB - nose
    a1 = math.asin(v / d)
    rest = nose + d * math.cos(a1) - RB
    late = lambda w: a1 + w + (2 * (rest - v * w) - math.sqrt(4 * CLR[k] * (rest - v * w))) / v - half
    lo, hi = 0., rest / v * .9
    for _ in range(50):
        w = (lo + hi) / 2
        lo, hi = (w, hi) if late(w) > 0 else (lo, w)
    return nose, d, a1, v, w, rest - v * w


def flat(k, a):
    """Distance from the camshaft's axis to a flat face that rests on the lobe, and how it changes with the angle; the point of the lobe has turned a (radians) past the face."""
    nose, d, a1, v, w, low = FLANK[k]
    a, c = np.abs(a), v * v / (2 * low)
    x = np.maximum(a1 + w + v / c - a, 0)
    return np.where(a < a1, nose + d * np.cos(a), np.where(a < a1 + w, RB + low + v * (a1 + w - a), RB + c * x * x / 2)), np.where(a < a1, d * np.sin(a), np.where(a < a1 + w, v, c * x))


FLANK = {k: _flank(k) for k in (1, -1)}


def lobe(k, w=.0146):
    """Cam lobe about y, its point toward +z."""
    a = np.radians(np.concatenate([np.arange(-70, 70.1, 1.75), np.arange(74, 287, 3.)]))
    h, t = flat(k, (a + np.pi) % (2 * np.pi) - np.pi)
    t = np.where(np.arange(len(a)) < 81, -np.sign(a) * t, 0)      # where the flat face touches: off the middle toward the point of the lobe
    c = CS([np.column_stack([h * np.sin(a) + t * np.cos(a), h * np.cos(a) - t * np.sin(a)])[::-1]])
    return M.batch_hull([ext(off(c, -.0005), -w / 2, w / 2, 'xz'), ext(c, -w / 2 + .0005, w / 2 - .0005, 'xz')])


def bar(*q):
    """Turned shaft along y: (from, to, radius) one after the other."""
    return U([turn([(0, a), (r - .0005, a), (r, a + .0005), (r, c - .0005), (r - .0005, c), (0, c)], (0, 0, 0), (0, 1, 0), 40) for a, c, r in q])


YY = dict(p=(0, 0, 0), d=(0, 1, 0))
hexa = lambda y0, y1, af=.0260: cyl((0, y0, 0), (0, y1, 0), af / math.sqrt(3), n=6) ^ turn([(0, y0), (af * .53, y0), (af * .60, y0 + .0012), (af * .60, y1 - .0012), (af * .53, y1), (0, y1)], n=40, **YY)
jour = lambda y0, y1, R: put(cyl((0, y0, 0), (0, y1, 0), RJ, n=48), R)
groove_ = lambda y, r=RJ: turn([(r - .0005, y - .0008), (r + .001, y - .0010), (r + .001, y + .0010), (r - .0005, y + .0008)], n=48, **YY)


def cam(b, k):
    """A camshaft in the head's frame, moved so that its own axis is x = z = 0."""
    js, c, p, R0 = (JIN if k < 0 else JEX)[b], CYL[b], .00003, np.linalg.inv(SPIN[b, k])      # R0: the flats of the round parts lie on those of their bores when the shaft is turned to its place
    y0, y1 = THRUST(b, CIN if k < 0 else CEX)
    lobes = []
    for n in c:
        d = rot('y', -k * FF_[b][k][n]) @ -up(b, k)
        R = rot('y', math.degrees(math.atan2(d[0], d[2])))
        assert R[:, 2] @ d > .999
        lobes += [put(lobe(k), xf((0, Y[n] + q * VP, 0), R)) for q in (1, -1)]
    mach = [jour(Y[n] - .0118, Y[n] + .0118, R0) for n in c] + [jour(y0 - p, y1 + p, R0)]
    between = (Y[c[0]] + Y[c[1]]) / 2
    rough = [hexa(between - .0065, between + .0065)]
    if k < 0:
        a = Y[c[0]] + .0340
        rough += [bar((LAST[b] - .0600, a, SHAFT_), (a - .0050, a, RJ - .0010)), hexa(LAST[b] - .0520, LAST[b] - .0380)]
        mach += [bar((y1 + p, y1 + .0030, .0185), (NOSEIN(b), y0 - p, .0215))] + nose_in(b)
        cuts = [turn([(0, a - .0200), (.0052, a - .0200), (.0052, a - .0016), (.0066, a + .0002), (0, a + .0002)], n=28, **YY)] + oil_in(b)
        js = js[:3] + js[4:]
    else:
        z, pn = js[4] - .0088, SPIN[b, 1][:3, :3].T @ vd(b, (0, 0, .0148))            # the rear end stays 0.7 mm off the closed end of its bore; the pin of the pulley stands straight up
        rough += [bar((GY(b) - .0040, y0 - .0025, SHAFT_)), cyl((0, js[4] + .0088, 0), (0, js[4] + .0106, 0), .0125, n=40)]      # and the neck between the last journal and the gear
        mach += [jour(z, js[4] + .0092, R0), bar((y0 - .0030, y0 - p, .0160)), cyl((pn[0], NOSE - .010, pn[2]), (pn[0], NOSE + .0045, pn[2]), .0030, n=20)]
        mach += [put(turn([(0, y1 + p), (LAND - .0004, y1 + p), (LAND, y1 + p + .0004), (LAND, NOSE - .0010), (LAND - .0010, NOSE), (.0105, NOSE), (.0105, NOSE + .0025), (.0099, NOSE + .0031), (0, NOSE + .0031)], n=72, **YY), R0)]
        cuts = [screwhole((0, NOSE + .0031, 0), (0, 1, 0), .012, .0300, HF[b] @ xf((b * CEX, 0, S1)) @ SPIN[b, 1]), cyl((0, z - .001, 0), (0, z + .0080, 0), .0045, n=20)]
    solid_ = U(mach, lobes)
    out = [(U(rough) - solid_ - U(cuts), 'iron'), (solid_ - U(cuts, [groove_(y) for y in js]), 'machined')]
    if k > 0:
        dots = [cyl((.0352, s, -.001), (.0352, s, .0006), .0010, n=14) for s in ((.0017, -.0017) if b > 0 else (0,))]
        g = gear(0, .0120, 1) + turn([(0, 0), (BOSS, 0), (BOSS, .0186), (.0181, .0186), (.0181, .0199), (BOSS, .0199), (BOSS - .0004, .0212), (0, .0212)], n=56)
        g -= U(turn([(BOSS, .0091), (.0330, .0091), (.0330, .013), (BOSS, .013)], n=56), turn([(.0215, -.001), (.0325, -.001), (.0325, .0022), (.0215, .0022)], n=56), dots, put(tapped(.006, .0119, n=10), xf((*SERV, .0120))))
        g += cyl((*PINS[0], .0085), (*PINS[0], .0116), .0020, n=16)
        out.append((put(g, GEAR_AT(b, 1, True)) - solid_ - U(rough), 'steel'))
    return out


def nose_in(b):
    """Rear end of an intake camshaft: seat and pin of the controller, left-hand thread for its nut, last journal."""
    g = GEAR_AT(b, -1, True)
    n = turn([(0, .002), (NOSE_R, .002), (NOSE_R, .0428), (NUT_D / 2 - .0010, .0436), (0, .0436)], n=64) + LEFT(.0434, .0556).rotate([0, 0, 180 * (b < 0)]) + turn([(0, .0540), (.0130, .0540), (.0130, .0640), (0, .0640)], n=40)
    n += cyl((*polar(PIN_R, PIN_A(b)), .0020), (*polar(PIN_R, PIN_A(b)), .0054), .0014, n=16)
    return [put(n, g), jour(JIN[b][4] - .0085, JIN[b][4] + .0092, np.linalg.inv(SPIN[b, -1]))]


def oil_in(b):
    """The two ways of the oil, as Toyota draws them (DR012N EG-55): the wide bore in the middle takes it from the early port of the bearing to the first hole behind the shoulder, a thin one beside it from the late port to the second. Both are closed at the rear end, where two more small ends stand beside them. And the slots that leave the raised piece on the front collar."""
    g, y1 = GEAR_AT(b, -1, True), THRUST(b, CIN)[1]
    (a, l), (za, zl), end = NOSE_A(b), [GY(b) - JIN[b][3] - q for q in PORTS], GY(b) - JIN[b][4] + .0085
    q = [cyl((0, 0, za - .0030), (0, 0, end - .0060), .0047, n=32), cyl((0, 0, end - .0040), (0, 0, end + .001), .0047, n=32), cyl((*polar(.0090, l), zl - .0025), (*polar(.0090, l), end - .0045), .0018, n=20)]
    q += [cyl((0, 0, z), (*polar(.02, a), z), .0019, n=18) for z in (za, NOSE_Z[0])] + [cyl((*polar(.0090, l), z), (*polar(.02, l), z), .0019, n=18) for z in (zl, NOSE_Z[1])] + [cyl((*polar(.0090, l + i), end - .0030), (*polar(.0090, l + i), end + .001), .0018, n=20) for i in (0, 120, 240)]
    slot = [put(ext([(.0150, -w / 2), (.03, -w / 2), (.03, w / 2), (.0150, w / 2)], -.0012, .0040, 'xy'), xf((0, y1, 0), z=(0, 1, 0), x=(math.cos(a), 0, math.sin(a)))) for a, w in ((.9, .0060), (1.7, .0060))]
    return [put(U(q), g)] + slot


def cap(w, mark, top=.0120, more=()):
    """Bearing cap: z up, zero in the middle of the camshaft, y toward the timing end."""
    slab = sbox((0, 0, .02), (.08, .08, .044), .0005)
    f = join([scyl((s * CAPB, 0, -.002), (s * CAPB, 0, top + .0015), .0088, e=.001) for s in (1, -1)], meet(scyl((0, -w / 2, 0), (0, w / 2, 0), JR_ + .0068, e=.0014), slab, k=.0005),
             [sbox((s * (CAPB - .0040), 0, .0030), (.0120, w * .72, .0100), .002) for s in (1, -1)], k=.0030)
    f = cut(f, [scyl((s * CAMT, 0, -.01), (s * CAMT, 0, .05), TUBE_R + .0007) for s in (1, -1)], k=.0010)      # clear of the spark plug tube
    m = e.thin(cast(f, h=.0010, tol=.00012), 1500).trim_by_plane([0, 0, 1], .00002)
    m += letters(mark, .0052, .0008).transform(np.column_stack([[0, 1, 0], [-1, 0, 0], [0, 0, 1], [.0026, -w / 2 + .0032, JR_ + .0062]]))
    m += ext([(-.0016, .0010), (0, .0040), (.0016, .0010), (.0005, .0010), (.0005, -.0014), (-.0005, -.0014), (-.0005, .0010)], JR_ + .0060, JR_ + .0076, 'xy')
    return finish(m, top, more)


def finish(m, top, more=(), skin=()):
    """Bore, bolt holes and sleeve seats of a cap; machined faces apart from cast ones."""
    b2 = lambda z0, z1, r, n: [cyl((s * CAPB, 0, z0), (s * CAPB, 0, z1), r, n=n) for s in (1, -1)]
    m -= U(cyl((0, -.03, 0), (0, .03, 0), JR_, n=48), b2(-.01, .03, .0038, 20), b2(-.01, .0033, .00505, 20), b2(top, top + .0200, .0094, 36), *more)
    a, c = split(m, U(box((0, 0, -.0096), (.1, .1, .02)), cyl((0, -.03, 0), (0, .03, 0), JR_ + .0004, n=48), b2(top - .0003, top + .0004, .0094, 36), *skin))
    return [(c, 'alu_rough'), (a, 'machined')]


def front_cap(b):
    """First cap of an exhaust camshaft: its front half holds the oil seal."""
    y0, y1, yf = -.0092, THRUST(b, CEX)[1] - JEX[b][0], YF - JEX[b][0]
    slab = sbox((0, 0, .02), (.08, .08, .044), .0005)
    f = join(meet(scyl((0, y0, 0), (0, .0110, 0), JR_ + .0075, e=.0014), slab, k=.0005), meet(scyl((0, y1 - .0040, 0), (0, yf + .002, 0), .0304, e=.0010), slab, k=.0005),
             [scyl((s * CAPB, 0, -.002), (s * CAPB, 0, .0135), .0090, e=.001) for s in (1, -1)], [sbox((s * .0190, .0015, .0035), (.0200, .0200, .0110), .002) for s in (1, -1)], k=.0030)
    f = cut(f, [scyl((s * CAPB, 0, .0135), (s * CAPB, 0, .05), .0092) for s in (1, -1)], k=.0010)
    m = e.thin(cast(f, h=.0012, tol=.00015), 2600).trim_by_plane([0, 0, 1], .00002).trim_by_plane([0, -1, 0], -yf + .0002).trim_by_plane([0, 1, 0], THRUST(b, CEX)[0] - JEX[b][0])      # the rear face takes the thrust of the camshaft
    m += letters('E', .0052, .0008).transform(np.column_stack([[0, 1, 0], [-1, 0, 0], [0, 0, 1], [.0026, -.0040, JR_ + .0069]]))
    return finish(m, .0120, [cyl((0, y1, 0), (0, .03, 0), .0250, n=72)], [cyl((0, y1 - .0004, 0), (0, .03, 0), .0254, n=72), box((0, yf + .0045, .02), (.1, .01, .06))])


SUB = gear(.0124, .0184, 1) - turn([(0, .01), (BOSS + .00004, .01), (BOSS + .00004, .0164), (.0250, .0164), (.0250, .02), (0, .02)], n=56) - U([cyl((*q, .01), (*q, .02), .0026, n=16) for q in HOLES], cyl((*SERV, .01), (*SERV, .02), .0032, n=20)) + cyl((*PINS[1], .0096), (*PINS[1], .0126), .0020, n=16)
RING = turn([(.0236, .0093), (.0300, .0093), (.0300, .0117), (.0236, .0117)], n=72) - ext([(0, 0), polar(.05, 154), polar(.06, 180), polar(.05, 206)], .0, .02, 'xy')
WAVE = turn([(.0197, 0), (.0246, 0), (.0246, .0005), (.0197, .0005)], n=72).warp_batch(lambda p: np.column_stack([p[:, 0], p[:, 1], p[:, 2] + .00035 * (1 + np.cos(3 * np.arctan2(p[:, 1], p[:, 0])))]))
CLIP = snapring(.01815, .0036, .0011, gap=26, ears=.0024)
LIP = [(turn([(LAND + .0010, .0004), (.02495, .0002), (.02495, SEAL_W - .0004), (.0246, SEAL_W), (.0226, SEAL_W), (.0226, .0070), (.0236, .0066), (.0236, .0014), (.0212, .0010), (.0208, .0042), (LAND + .0014, .0056), (LAND - .0001, .0046), (LAND + .0007, .0032)], n=72), 'rubber'),
       (turn([(.0211 + .0006 * math.cos(a), .0050 + .0006 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]], n=72), 'steel')]
LIP[0] = (LIP[0][0] - LIP[1][0], 'rubber')                     # the spring lies in the back of the lip and presses it on the shaft


def fill_cams(b):
    a, x, own = ('cams_r', '', True) if b > 0 else ('cams_f', '_f', False)
    H = HF[b]
    Fw = H[:3, 1]
    back_ = lambda d: tuple(-Fw * d)
    ids = lambda s: ' '.join(i + x for i in s.split())

    def part(id, name, geo, at, book=None, fits='', flex='', src='der', shared=True, **q):
        L(id + x, name, a, **(dict(geo=geo() if callable(geo) else geo) if own or not shared else dict(same=id)), at=at, book='cams/' + (book or id), fits=ids(fits), flex=ids(flex), src=src, **q)
    w, sd = ('Rear', 'rh') if b > 0 else ('Front', 'lh')
    ctr = lambda k, y=0.: H @ xf((b * (CEX if k > 0 else CIN), y, S1))
    G = H @ GEAR_AT(b, 1)
    pose = ' Drawn with cylinder 1 at the top of its stroke and the marks of the belt in line. ' + ('Both intake valves of cylinder 3 and both exhaust valves of cylinder 5 are open then. The two dots on the gears do not meet: Toyota turns the camshafts 61.5 degrees on, until they do and all valves of this bank are shut, only to lay them in and take them out (RM917E 14-4, 14-21).' if b > 0 else 'The exhaust valves of cylinder 4 are about to close and still 0.08 mm open. The dots on the gears stand 1.5 degrees from meeting; there all valves of this bank are shut, as Toyota lays the camshafts in (RM917E 14-6, 14-23).')
    jn = 'Journals 26.967 mm (book 26.959 to 26.975) and 0.033 mm oil clearance are Toyota’s, and so is the lobe height, '
    end = ', and 0.06 mm end play (book 0.040 to 0.090). Order and places of lobes, bearings and hexagon follow Toyota’s drawings. The shaft and the '
    part('cam_in', f'{w} bank intake camshaft', lambda: cam(b, -1), ctr(-1) @ SPIN[b, -1], book='cam_in_' + sd, fits='cap_in cap_in_4', shared=False, out=.0400, fn='Opens the intake valves of three cylinders. The exhaust camshaft drives it through a pair of gears.',
         note=jn + '42.16 mm (book 42.11 to 42.21, for the engine without VVT-i)' + end + 'rear end for the valve timing are by eye. So is where the oil runs inside: Toyota draws it as a scheme (DR012N EG-55), a wide bore in the middle for the early side and a thin one beside it for the late side, each from a hole in the wide bearing to a hole behind the shoulder; those four holes are placed after RM1088E 14-13 and 14-28, good to 2 mm. The scheme shows three small ends round the middle one at the rear; only one is needed here, where the other two lead is not said. Valve timing, measured on this camshaft with the controller at rest, its latest position: the valves open 4.5 degrees after the top and close 51.5 after the bottom. What a page for this engine gives: how long the valves stay open, 228 degrees, from 4 before the top to 44 after the bottom, for the version without VVT-i (NCF209E EG-47). What only a page for the 3.3 liter engine gives: the resting position, opening 4 after the top (DR012N EG-3), and the range of 60 crank degrees by which the controller can move the camshaft earlier (DR012N EG-52). Through two full turns the open intake valves stay 6.9 mm off the pistons at rest and 2.75 mm with those 60 degrees, and 4.4 mm off the exhaust valves; these gaps are measured on the model. The half degree left over is the first 0.01 mm of lift, the least that was measured. The lift of 7.76 mm follows from the lobe height and a round part of 17.1 mm radius, which is by eye.' + pose)
    part('cam_ex', f'{w} bank exhaust camshaft', lambda: cam(b, 1), ctr(1) @ SPIN[b, 1], book='cam_ex_' + sd, fits='cap_ex cap_front_ex sub_gear gear_spring', shared=False, out=.0400, fn='Opens the exhaust valves of three cylinders. The timing belt drives it at half the speed of the crankshaft.',
         note=jn + '42.01 mm (book 41.96 to 42.06)' + end + 'front end are by eye. The 40 teeth of the gear are counted on Toyota’s drawing. Valve timing, measured on this camshaft: the valves open 45.5 degrees before the bottom and close 1.5 after the top; Toyota prints 46 and 2 (NCF209E EG-47, engine without VVT-i). The half degree left over is the first 0.01 mm of lift, the least that was measured. The lift of 7.51 mm follows from the lobe height and a round part of 17.1 mm radius, which is by eye.' + pose)
    part('gear_spring', 'Sub-gear spring', [(RING, 'steel')], G, out=back_(.0350), flex='cam_ex', src='est', fits='cam_ex sub_gear', fn='An open ring between the two gears. It pushes the sub-gear round until no play is left.', note='Shape from Toyota’s drawing, sizes by eye.')
    part('sub_gear', 'Camshaft sub-gear', [(SUB, 'steel')], G, out=back_(.0550), fits='cam_ex', fn='Second half of a gear cut in two. Pushed by its spring, it keeps the teeth from rattling.', note='40 teeth, three holes for the turning tool and one for the service bolt, as in Toyota’s drawing. The size follows from the distance between the camshafts; width and hub are by eye. The play between the teeth is 0.15 mm (book 0.020 to 0.200).')
    part('cam_wave_washer', 'Wave washer', [(WAVE, 'steel')], G @ xf((0, 0, .01645)), book='wave_washer', out=back_(.0800), fits='cam_ex sub_gear', src='est', fn='Presses the sub-gear lightly against the main gear.', note='Shape from Toyota’s drawing, sizes by eye.')
    part('cam_snap_ring', 'Sub-gear snap ring', [(CLIP, 'oiled_dark')], G @ xf((0, 0, .0187)), book='snap_ring', out=back_(.0950), flex='cam_ex', fits='cam_ex', src='est', fn='Holds the sub-gear on its hub.', note='Shape from Toyota’s drawing, sizes by eye.')
    part('cap_front_ex', 'Front bearing cap, exhaust', lambda: front_cap(b), ctr(1, JEX[b][0]), shared=False, out=.0850, fits='cam_ex cam_seal', fn='Holds the front end of the exhaust camshaft and half of its oil seal.', note='Stepped for the oil seal and marked E, as Toyota shows it. Its corners are sealed with sealant. Bore 27.000 mm for 0.033 mm clearance (book 0.025 to 0.062). The outside is by eye.')
    part('cap_ex', 'Bearing cap, exhaust', lambda: cap(.0160, 'E'), [ctr(1, y) for y in JEX[b][1:]], out=.0850, fits='cam_ex', fn='Holds the exhaust camshaft down. Each cap belongs to its place.', note='Marked E with an arrow that points to the front, as in Toyota’s book. The number, 2 to 5, is left off because all four share one shape here. Bore 27.000 mm for 0.033 mm clearance (book 0.025 to 0.062). The outside is by eye.')
    part('cap_in', 'Bearing cap, intake', lambda: cap(.0160, 'I'), [ctr(-1, y) for i, y in enumerate(JIN[b]) if i != 3], out=.0850, fits='cam_in', fn='Holds the intake camshaft down. Each cap belongs to its place.', note='Marked I with an arrow that points to the front, as in Toyota’s book. The number is left off because they share one shape here. Bore 27.000 mm for 0.033 mm clearance (book 0.025 to 0.057 at caps 4 and 5, to 0.062 at the others). The outside is by eye.' + (' The rearmost cap stands where the one on the rear head does, measured from the cylinders. The only page that shows it on this head (RM1088E 14-44, 3.3 liter engine) reads about 10 mm further forward, good to 5 mm.' if b < 0 else ''))
    part('cap_in_4', 'Bearing cap, intake No. 4', lambda: cap(.0236, 'I', more=[put(ring_(1, JIN[1][3] + q), xf((-CIN, -JIN[1][3], -CAMS))) for q in PORTS]), ctr(-1, JIN[b][3]), book='cap_in', out=.0850, fits='cam_in', fn='The wide bearing that feeds oil to the valve timing and holds the camshaft endwise.', note='Its width is scaled from Toyota’s view of the bare head with VVT-i (3.3 liter engine). Bore 27.000 mm for 0.033 mm clearance (book 0.025 to 0.057). The rest is by eye, and so are the two grooves that carry the oil round the camshaft: Toyota draws the bearing of the shaft smooth, with two holes (RM1088E 14-13).')
    part('cam_seal', 'Camshaft oil seal', LIP, H @ xf((b * CEX, THRUST(b, CEX)[1], S1), z=(0, 1, 0)), out=tuple(Fw * .0550), flex='cam_ex cap_front_ex', fits='cam_ex cap_front_ex', src='est', fn='Keeps oil away from the timing belt.', note='Sizes by eye to suit the shaft and its bore.')
    part('cap_bolt', 'Bearing cap bolt', [(screwbolt(.007, .0320, .001, .0170, af=.010, n=14), 'dark_steel')], [ctr(k, y) @ xf((q * CAPB, 0, .0120)) for k, js in ((1, JEX[b]), (-1, JIN[b])) for y in js for q in (1, -1)], out=.1500, thread=(.007, .001, .0150), fits='cap_ex cap_in cap_in_4 cap_front_ex', src='est', fn='Two hold each cap, ten each camshaft.', note='The count and 16 N·m are Toyota’s. Thread and length are by eye.')

    s = lambda p, *q, **o: step(a, [(i + x) if isinstance(i, str) else (i[0] + x, i[1]) for i in ([p] if isinstance(p, str) else p)], *q, **o)
    care = 'The camshafts have hardly any end play. Keep them level while you loosen the caps, or the head can crack where it takes the thrust.'
    dots = 'the two dots' if b > 0 else 'the single dots'
    s([('cap_bolt', list(range(10, 20))), 'cap_in', 'cap_in_4'], f'Turn the exhaust camshaft by its hexagon until {dots} on the gears meet and lock the sub-gear with a service bolt, M6 by 16 to 20 mm. Then loosen the ten bolts of the intake camshaft a little at a time, last cap first, then the front one, then 4, 2 and 3, and lift off the caps.',
      back='Set the caps in place, arrows to the front, and tighten the ten bolts a little at a time: cap 3 first, then 2, 4, the front one and the last one.', tool='10 mm socket, torque wrench', torque=(16, ''), care=care, src='RM917E 14-5, 14-21' if b > 0 else 'RM917E 14-6, 14-23')
    s('cam_in', 'Lift out the intake camshaft.', back=f'Oil the bearings, line up {dots} on the gears and lay the intake camshaft in.', src='RM917E 14-5, 14-21' if b > 0 else 'RM917E 14-6, 14-23')
    s([('cap_bolt', list(range(10))), 'cap_ex', 'cap_front_ex'], 'Loosen the ten bolts of the exhaust camshaft in the same order and lift off the caps.', back='Put sealant on the corners of the front cap. Set the caps in place, arrows to the front, and tighten the bolts in several passes from the middle outward.', tool='10 mm socket, torque wrench', torque=(16, ''), care=care, src='RM917E 14-5, 14-20' if b > 0 else 'RM917E 14-6, 14-22')
    s('cam_seal', 'Slide the oil seal off the front of the exhaust camshaft.', back='Grease the lip of a new seal and slide it on until it stops, lip toward the engine.', src='RM917E 14-20')
    s(['cam_snap_ring', 'cam_wave_washer', 'sub_gear', 'gear_spring', 'cam_ex'], 'Lift out the exhaust camshaft and clamp it by its hexagon. Hold the sub-gear with the tool, take out the service bolt and let the spring ease. Then take off snap ring, wave washer, sub-gear and spring.', back='Put on the spring with its ends on the two pins, the sub-gear, the wave washer and the snap ring. Turn the sub-gear until its teeth line up, lock it with the service bolt and lay the oiled camshaft in the head.', tool='Vise, pin wrench, snap ring pliers', care='The spring is loaded. Let it turn back slowly.', src='RM917E 14-7, 14-18, 14-19', apart=True)


asm('cams_r', 'Rear bank camshafts', 'Intake and exhaust camshaft of the rear bank with ten bearing caps and the sprung gear that drives one from the other.')
asm('cams_f', 'Front bank camshafts', 'Intake and exhaust camshaft of the front bank with ten bearing caps and the sprung gear that drives one from the other.')
fill_cams(1)
fill_cams(-1)


def lifts(b, k, n, phi, late=0.):
    """Opening of a valve of cylinder n, measured on the finished camshaft, at crank angles phi (degrees) after that cylinder has fired; and how far from its middle the lobe touches the shim. late: degrees of crank that the intake camshaft is turned back (negative: forward)."""
    i = ('cam_in' if k < 0 else 'cam_ex') + ('' if b > 0 else '_f')
    v = U([m for m, _ in kit.geo_of(i)]).to_mesh().vert_properties[:, :3] @ (HF[b][:3, :3].T @ kit.PIECE[i]['at'][0][:3, :3]).T
    v = v[np.abs(v[:, 1] - Y[n] - VP) < .0074]
    rest = -120 * (n - 1) % 720                    # where this cylinder stands as the camshafts are drawn
    d = -up(b, k)
    out = []
    for p in np.atleast_1d(phi):
        u = rot('y', k * (p - late - rest) / 2) @ d            # the camshaft stands still and the valve walks round it
        i = np.argmax(v @ u)
        out.append((max(0., v[i] @ u - RB - CLR[k]), abs(v[i] @ np.cross([0, 1, 0], u))))
    return np.array(out).T


def clear(n, late=0., step=5):
    """Least room between the valves of cylinder n and its piston, and between its open intake and exhaust valves, through two full turns of the crankshaft: {what: (gap, crank angle)}. late: how far the intake camshaft is turned, in crank degrees."""
    import pistons
    b, one, out = bank_of(n), lambda i: U([m for m, _ in kit.geo_of(i)]), {}
    piston = 'piston' + ('' if b > 0 else '_f')
    crown = put(one(piston), np.linalg.inv(pistons._place(CYL[b][0])) @ kit.PIECE[piston]['at'][0]).trim_by_plane([0, 0, 1], .0100)      # the top is enough
    vs, to = {k: put(one('valve_in' if k < 0 else 'valve_ex'), xf(z=(0, 0, -1), x=(1, 0, 0))) for k in (1, -1)}, np.linalg.inv(ENG) @ HF[b]
    for k, m in vs.items():                                    # only the heads can meet anything
        z0, z1 = m.bounding_box()[2], m.bounding_box()[5]
        vs[k] = max((m.trim_by_plane([0, 0, 1], z1 - .025), m.trim_by_plane([0, 0, -1], -z0 - .025)), key=lambda q: q.bounding_box()[3])
    phi = np.arange(0, 720, step)
    l = {k: lifts(b, k, n, phi, late if k < 0 else 0)[0] for k in (1, -1)}
    for i, p in enumerate(phi):
        near = p % 360 < 60 or p % 360 > 300                   # further down the piston is more than 20 mm away
        if not near and not (l[1][i] or l[-1][i]):
            continue
        a = b * math.pi / 6 - math.radians(p)
        pin = V(math.sin(a) * STROKE / 2, Y[n], math.cos(a) * STROKE / 2)
        up_ = pin @ A(b) + math.sqrt(ROD ** 2 - (pin @ O(b) - PO) ** 2)
        g = {k: put(vs[k].translate([0, 0, -l[k][i]]), to @ VT(b, k, Y[n] + VP)) for k in (1, -1)}
        got = {'the two valves': g[1].min_gap(g[-1], .02)}
        if near:
            m = put(crown, xf(bk(b, up_, PO, Y[n]), z=A(b), x=np.cross([0, 1, 0], A(b))))
            got |= {f'the {"exhaust" if k > 0 else "intake"} valve and the piston': g[k].min_gap(m, .02) for k in (1, -1)}
        for w, q in got.items():
            out[w] = min(out.get(w, (1, 0)), (q, p))
    return out


mesh_up(__name__)


def turning():
    """Turn each shaft once round in its head, with all that sits on it: what does it strike? The lifters and shims are left out, the lobes are there to press them."""
    import vvt, valve_covers
    bad, one = [], lambda i: U([m for m, _ in kit.geo_of(i)])
    for b, x, w in ((1, '', 'rear'), (-1, '_f', 'front')):
        T = np.linalg.inv(HF[b])
        put_ = lambda i, to=T, c=slice(None): [put(one(i), to @ q) for q in kit.PIECE[i]['at'][c]]
        still = {i: U(put_(i)) for i in [j + x for j in ('head', 'cap_in', 'cap_in_4', 'cap_ex', 'cap_front_ex', 'cap_bolt', 'plug_tube', 'screw_plug', 'half_moon')] + [{1: 'cover_rh', -1: 'cover_lh'}[b]]}
        still |= {i: U(put_(i, T, slice((b < 0) * 1, (b < 0) + 1))) for i in ('vvt_sensor', 'ocv_body')}
        for k, on_ in ((1, [q for i in ('cam_ex', 'gear_spring', 'sub_gear', 'cam_wave_washer', 'cam_snap_ring') for q in put_(i + x)]), (-1, put_('cam_in' + x) + [q for p in kit.PIECE.values() if p['asm'] == 'controller' for q in put_(p['id'], T @ kit.ASM['controller']['places'][(b < 0) * 1])])):
            m, ax, hit = U(on_).translate([-b * (CEX if k > 0 else CIN), 0, -S1]), V(b * (CEX if k > 0 else CIN), 0, S1), {}
            for a in range(0, 360, 15):                        # in steps of two flats of the round parts, or their corners would touch
                q = m.rotate([0, a, 0]).translate(ax)
                for i, s in still.items():
                    if (v := (q ^ s).volume() * 1e9) > .5:
                        hit.setdefault(i, []).append((v, a))
            bad += [f'the {w} {"exhaust" if k > 0 else "intake"} camshaft strikes {i} by up to {max(q)[0]:.0f} mm3, first when turned {q[0][1]} degrees' for i, q in hit.items()]
    return bad


def moves():
    """Do the camshafts do their work? Each lobe opens its valve as far and as long as Toyota says, in the firing order, stays on the shim, and through two full turns no valve meets the piston or the valve beside it; every shaft lies free in its bearings with Toyota's end play. Returns what is wrong."""
    bad, phi = turning(), np.arange(0, 720, 1.)
    for b in (1, -1):
        for k, w, a0, a1 in ((1, 'exhaust', 134, 362), (-1, 'intake', 364, 592)):
            for n in CYL[b]:
                l, off_ = lifts(b, k, n, phi)
                if abs((q := l[-120 * (n - 1) % 720]) - LIFT.get((n, k), 0)) > .00002:
                    bad.append(f'cylinder {n}: the {w} camshaft holds the valves {q * 1000:.3f} mm open, but they are drawn {LIFT.get((n, k), 0) * 1000:.3f} mm open')
                q, top = phi[l > .00005], LOBE[k] - 2 * RB - CLR[k]
                if not len(q) or abs(q[0] - a0) > 2 or abs(q[-1] - a1) > 2 or np.any(np.diff(q) > 1):
                    bad.append(f'cylinder {n}: the {w} valves open from {q[:1]} to {q[-1:]} degrees after firing, not from {a0} to {a1}')
                if abs(l.max() - top) > .00003:
                    bad.append(f'cylinder {n}: the {w} valves open {l.max() * 1000:.2f} mm, not {top * 1000:.2f}')
                if off_[l > 0].max() > .0140:
                    bad.append(f'cylinder {n}: the {w} lobe runs {off_[l > 0].max() * 1000:.1f} mm off the middle, past the edge of the shim')
        n = CYL[b][0]                                          # one cylinder of each bank: the others have the same lobes
        for late, w in ((0, 'latest'), (-60, 'earliest')):
            for what, (g, p) in clear(n, late).items():
                if g < .0004:
                    bad.append(f'cylinder {n}, intake {w}: only {g * 1000:.2f} mm between {what}, {p - 360:+.0f} degrees from the top')
        x, one = '' if b > 0 else '_f', lambda i: U([m for m, _ in kit.geo_of(i)])
        for i, caps in (('cam_ex', ('cap_ex', 'cap_front_ex')), ('cam_in', ('cap_in', 'cap_in_4'))):
            T = np.linalg.inv(HF[b])
            still = U([put(one(c + x), T @ q) for c in ('head', *caps) for q in kit.PIECE[c + x]['at']])
            m = put(one(i + x), T @ kit.PIECE[i + x]['at'][0])
            hits = {q: (m.translate([0, q, 0]) ^ still).volume() * 1e9 for q in (-.00005, -.00002, 0, .00002, .00005)}
            if max(hits[q] for q in (-.00002, 0, .00002)) > .2 or min(hits[-.00005], hits[.00005]) < .2:
                bad.append(f'{i + x}: no end play of 0.04 to 0.09 mm; metal shared when moved along: ' + ', '.join(f'{q * 1000:+.2f} mm {v:.1f} mm3' for q, v in hits.items()))
    return bad

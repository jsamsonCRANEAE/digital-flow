"""Both valve covers with gaskets, baffle plates, plug seals, screws, crankcase vent valve and oil cap. The rim follows the top plane of the heads (heads.py) and its eighteen screws; the profile of rim, groove, screw and washer
follows section A-A of NCF209E EG-49, the covers' shape that page's view of the engine without VVT-i. The tall end of the left cover and the oil filler follow RM915E 14-162 and 14-153, engine with VVT-i; the right cover's is by eye, high enough for the valve timing. Coil seats and posts come from ignition.py.
Frame of a head, as in heads.py: x across the bank, y along the crank, z up the bore."""
from heads import *
import ignition as IG

GAP, PAD, STACK, WALL_ = .0008, .0184, .0048, .0030           # cover off the head, top of the screw bosses, height of the washers, wall
ROOF, BOX_, LIPZ = .3847, .3960, IG.EAR + IG.RIM              # outside heights: over the camshafts, box on the intake side, rim of the plug wells: 46.5 mm above the face of the head
HUMP = {1: .4005, -1: S1 + .0635}                             # over the valve timing, before the edges are blended. Left cover: Toyota's pictures give 63.5 mm above the face of the head (RM915E 14-162 and 14-153, good to 2 mm); the blended roof ends up at 61.8
RA = .0304                                                    # outside of the front camshaft cap that the arch closes on
GW, GH = .0015, .0033                                         # half the gasket's width, depth of its groove
SEALZ = .3735, .3815                                          # plug seal, bottom and top
YA = {b: min(max(y for _, y in RAIL_[b]), YF) - .0052 for b in (1, -1)}      # middle of the gasket on the front cap
ln = lambda c: poly(c.simplify(1.5e-4))
band = lambda c, w: off(c, w) - off(c, -w)


def seam_line(b):
    """Middle of the gasket seen from above: on the rim, inside the screws, outside the oil bath and the gears."""
    rail, L_ = outline(flip_(b, RAIL_[b])), LAST[b]
    near_ = [(b * t, y) for t, y in COVER[b]]
    bath = [CS([poly(outline(flip_(b, CAV[b])))])] + [outline(flip_(b, q)) for q in BACK_[b]] + [outline(flip_(b, rect(*q))) for q in ((CIN - .0484, CIN, L_ - .1470, L_ - .1285), (CIN - .0466, CIN, L_ - .1285, L_ - .0872), (CEX, CEX + .0452, L_ - .1105, L_ - .0855))]
    g = ((off(rail, -.0055) - sum_([disc(p, .0088, 32) for p in near_])) + off(sum_(bath), .0032)) ^ (off(rail, -.0032) - sum_([disc(p, .0086, 32) for p in near_]))
    g = g + CS.square([2 * RA + .008, .012], True).translate([b * CEX, YA[b] - .006]) - CS.square([.4, .02], True).translate([0, YA[b] + .01])
    for d in (-.0035, .0035):
        g = off(off(g, d), -d)
    return CS([ln(g)])


LINE = {b: seam_line(b) for b in (1, -1)}
arch = lambda b, r, y0, y1, n=72: cyl(h_(b, CEX, y0, S1), h_(b, CEX, y1, S1), r, n=n)
SIDE = {b: [(t, y) for t, y in COVER[b] if t < T0] for b in (1, -1)}      # screws on the intake side
PCV_, NECK = (-.0500, .0730), (.0100, -.0050)                 # (t, y) of the vent valve on the right cover and of the oil filler on the left one. The filler is where the lines of sight of two Toyota pictures of this engine meet: RM915E 14-162 from the front and 14-153 from the gearbox end. Good to 2 mm along the engine and in height, 5 mm across. The engine bay photo (another Sienna with this engine) gives the same place within 3 mm
CAPZ = .0022                                                  # thickness of the cap's gasket
PCVZ, NECKZ = .4045, S1 + .0675 - CAPZ                        # their seats. The underside of the cap's plate is 67.5 mm above the face of the head
PINS_ = {b: [(-.0560, Y[CYL[b][0]] + .0250), (.0160, (Y[CYL[b][0]] + Y[CYL[b][1]]) / 2 + .006), (-.0560, (Y[CYL[b][1]] + Y[CYL[b][2]]) / 2), (.0160, (Y[CYL[b][1]] + Y[CYL[b][2]]) / 2 + .006), (-.0560, LAST[b] - .0400)] for b in (1, -1)}      # pins that carry the baffle plate
PLT = .3747, .3755                                            # baffle plate


def once(s):
    """The same field, asked twice in a row about the same points, answers the second time from memory."""
    last = [None, None]

    def f(p):
        if last[0] is not p:
            last[:] = p, s(p)
        return last[1]
    return SD(f, s.lo, s.hi)


def cover(b):
    """The casting, and its machined faces."""
    g, L_, c = LINE[b], LAST[b], CYL[b]
    X = lambda q: [(b * t, s) for t, s in q]
    xz, yz = lambda q: splate(X(q), -.2, .45, 'xz', .001), lambda q: splate(q, -.2, .2, 'yz', .001)
    yb = min(y for _, y in ln(g))
    main = meet(xz([(-.13, .33), (-.13, .3800), (-.0800, .3800), (-.0700, ROOF), (.0560, ROOF), (.0900, .3690), (.13, .3560), (.13, .33)]), yz([(L_ - .1050, .33), (L_ - .1050, .3950), (YA[b] - .0200, .3950), (YA[b] - .0200, ROOF), (YA[b] + .0020, .3700), (YA[b] + .0020, .33)]), k=.006)
    y0, y1 = L_ - .0660, Y[c[0]] + (.0400 if b > 0 else .0300)
    lumps = [(y0, y1)] if b > 0 else [(y0, L_ + .0420), (L_ + .0500, Y[c[1]] + .0480), (Y[c[1]] + .0560, y1)]      # one long box on the right cover, three on the left
    boxes = [splate(flip_(b, rect(-.13, T0 - .0236, p, q)), .35, BOX_, 'xy', .004) for p, q in lumps]
    top = HUMP[b]
    if b > 0:
        hump = meet(xz([(-.13, .33), (-.13, .3650), (-.0940, .3727), (-.0600, top), (.0480, top), (.0960, .3700), (.13, .3500), (.13, .33)]), yz([(yb - .02, .33), (yb - .02, .3600), (yb, .3740), (L_ - .1480, top), (L_ - .0780, top), (L_ - .0630, .3780), (L_ - .0630, .33)]), k=.012)
    else:                                                      # a tall box with upright walls; the step toward the coil of cylinder 6 is upright too, with its edge taken off
        hump = meet(xz([(-.13, .33), (-.13, .3650), (-.0960, .3720), (-.0850, .3900), (-.0660, .4050), (-.0480, top), (.0600, top), (.0690, .4040), (.0770, .3930), (.0880, .3750), (.0960, .3660), (.13, .3500), (.13, .33)]), yz([(yb - .02, .33), (yb - .02, top), (L_ - .0590, top), (L_ - .0520, .4030), (L_ - .0515, .33)]), k=.007)
        n = unit(V(-.905, -.428, .36))                         # the corner between front and end is swept back, more so toward the rim, and leaves room for the screw
        hump = meet(hump, sbox(h_(b, .0750, -.0410, S1 + .0465) - n * .2, (.4, .8, .8), .001, frame(n)[:, [2, 0, 1]]), k=.012)
    front = scyl(h_(b, CEX, YA[b] - .0180, S1), h_(b, CEX, YF - .0002, S1), RA + .0085, e=.0025)
    outer = once(join(meet(join(main, *boxes, hump, k=.006), splate(ln(g), .33, top + .01, 'xy', .001), k=.008), front, k=.006))
    inner = meet(grow(outer, -WALL_), splate(rect(-.2, .2, -.2, YA[b] - WALL_), .32, .42, 'xy', .001), k=.002)
    rim = [splate(ln(off(outline(flip_(b, RAIL_[b])), -.0004)), S1 - .004, S1 + .0072, 'xy', .0015)] + [scyl(h_(b, t, y, S1 - .004), h_(b, t, y, S1 + PAD + .0010), .0096) for t, y in COVER[b]]
    s = cut(join(outer, *rim, k=.0035), inner, k=.002)
    more = [q for n in c for q in (scyl(h_(b, T0, Y[n], SEALZ[0] - .0010), h_(b, T0, Y[n], ROOF - .0010), .0214), scyl(h_(b, T0, Y[n], ROOF - .0030), h_(b, T0, Y[n], LIPZ + .0008), .0192, e=.0008))]
    for n in c:                                                # posts for the coil screws, each with a rib toward the transaxle
        p, d = vp(b, IG.POSTS[n][0]), vd(b, IG.POSTS[n][1])
        more += [scyl(p - d * .0290, p + d * .0006, .0072, .0062, e=.0005), splate([(p[1] - .0040, ROOF - .0020), (p[1] - .0170, ROOF - .0020), (p[1] - .0165, ROOF + .0010), (p[1] - .0040, p[2] - .0050)], p[0] - .0013, p[0] + .0013, 'yz', .0008)]
    if b < 0:
        more += [scyl(h_(b, *HPOST, ROOF - .0020), h_(b, *HPOST, HPOSTZ + .0006), .0062, .0056, e=.0005), scyl(h_(b, *NECK, NECKZ - .0175), h_(b, *NECK, NECKZ - .0060), .0205, .0225, e=.0020), scyl(h_(b, *NECK, NECKZ - .0070), h_(b, *NECK, NECKZ + .0008), .0218, .0212, e=.0008)]
    else:
        more += [scyl(h_(b, *PCV_, .3895), h_(b, *PCV_, PCVZ + .0008), .0145, .0128, e=.0008)]
    more += [scyl(h_(b, t, y, PLT[1] - .0010), h_(b, t, y, (BOX_ if t < 0 else ROOF) - .0015), .0032, .0040, e=.0004) for t, y in PINS_[b]]
    s = join(s, *more, k=.0025)
    m = poured(s, .0015, 30000).trim_by_plane([0, 0, 1], S1 + GAP).trim_by_plane([0, -1, 0], -YF + .0003)
    flat = lambda t, y, z, r, up=.03: cyl(h_(b, t, y, z), h_(b, t, y, z + up), r, n=40)
    cuts = [arch(b, RA + GAP, YA[b] - .0100, .44, 96), arch(b, RA + .0014, YA[b] - .0100, YA[b] - GW + .0002, 96), arch(b, RA + .0041, YA[b] - GW - .0001, YA[b] + GW + .0001, 96), ext(band(g, GW + .0001), S1 - .01, S1 + GAP + GH, 'xy')]
    skin = [box((0, .17, S1), (.4, .7, 2 * GAP + .0006)), arch(b, RA + GAP + .0003, YA[b] - .0100, .44, 96), arch(b, RA + .0044, YA[b] - GW - .0004, YA[b] + GW + .0004, 96) - arch(b, RA + .0044, -.1, YA[b] - GW - .0008), box((0, YF + .0097, .36), (.4, .02, .2))]
    for t, y in COVER[b]:
        cuts += [cyl(h_(b, t, y, S1 - .01), h_(b, t, y, .40), .0050, n=28), flat(t, y, S1 + PAD, .0086)]
        skin += [flat(t, y, S1 + PAD - .0003, .0088, .0008)]
    for n in c:
        cuts += [turn([(0, .36), (.0222, .36), (.0222, SEALZ[0]), (.0190, SEALZ[0]), (.0185, SEALZ[0] + .0005), (.0185, SEALZ[1]), (IG.WELL, SEALZ[1]), (IG.WELL, LIPZ - .0004), (IG.WELL + .0004, LIPZ), (.0198, LIPZ), (.0198, LIPZ + .003), (0, LIPZ + .003)], h_(b, T0, Y[n], 0), n=56)]
        skin += [turn([(0, .36), (.0225, .36), (.0225, SEALZ[0] + .0003), (.0188, SEALZ[0] + .0008), (.0188, SEALZ[1] + .0003), (IG.WELL + .0003, SEALZ[1] + .0003), (IG.WELL + .0003, LIPZ - .0003), (.0201, LIPZ - .0003), (.0201, LIPZ + .004), (0, LIPZ + .004)], h_(b, T0, Y[n], 0), n=56)]
        p, d = vp(b, IG.POSTS[n][0]), vd(b, IG.POSTS[n][1])
        cuts += [screwhole(p, d, .006, .0160, HF[b]), cyl(p, p + d * .02, .0080, n=24), cyl(p - d * .0005, p + d * .001, .0080, n=24) - cyl(p - d * .001, p + d * .002, .0045, n=24)]      # the coil's steel bush stands on a raised ring
        skin += [cyl(p - d * .0008, p + d * .01, .0082, n=24)]
    if b < 0:
        cuts += [screwhole(h_(b, *HPOST, HPOSTZ), (0, 0, 1), .006, .0110, HF[b]), flat(*HPOST, HPOSTZ, .0080, .02), put(thread(.030, .0030, -.0148, .0010, 40, inner=True).scale([1.008, 1.008, 1]) + turn([(0, -.0004), (.0150, -.0004), (.0156, .0004), (0, .0004)], n=40) + turn([(0, .3700 - NECKZ), (.0140, .3700 - NECKZ), (.0140, -.0135), (0, -.0135)], n=40), xf(h_(b, *NECK, NECKZ))), flat(*NECK, NECKZ, .0225)]
        skin += [flat(*HPOST, HPOSTZ - .0003, .0082, .02), flat(*NECK, NECKZ - .0003, .0230), cyl(h_(b, *NECK, NECKZ - .0145), h_(b, *NECK, NECKZ), .0154, n=40)]
    else:
        cuts += [put(thread(.016, .0015, -.0180, .0006, 30, inner=True) + turn([(0, -.0010), (.0080, -.0010), (.0090, .0004), (0, .0004)], n=30), xf(h_(b, *PCV_, PCVZ))), flat(*PCV_, PCVZ, .0136)]
        skin += [flat(*PCV_, PCVZ - .0003, .0138), cyl(h_(b, *PCV_, .385), h_(b, *PCV_, PCVZ), .0084, n=30)]
    fin, rough = split((m - U(cuts)).simplify(4e-5), U(skin))
    return [(rough, 'alu_rough'), (fin, 'machined')]


HPOST, HPOSTZ = (T0 - .0010, Y[2] + .0420), .3985              # extra post at the front of the left cover, for the wiring


def rubber_loop(b):
    """The gasket: a cord with a narrow foot, flat on the rim and standing up over the front cap."""
    g, h = LINE[b], GAP + GH - .00004
    flat = ext(band(g, GW), S1 + .0006, S1 + h - .0004, 'xy') + ext(band(g, GW - .0005), S1, S1 + h, 'xy')
    ring = lambda r0, r1, w: arch(b, r1, YA[b] - w, YA[b] + w, 80) - arch(b, r0, YA[b] - .02, YA[b] + .02, 80)
    up_ = ring(RA + .0006, RA + h - .0004, GW) + ring(RA, RA + h, GW - .0005)
    return ((flat - arch(b, RA + .0003, YA[b] - .0040, .44, 80)) + up_).trim_by_plane([0, 0, 1], S1).simplify(2e-5)


def baffle(b):
    """Thin plate under the roof; its slots lie away from the cams, and at each plug seal two tabs are bent under the seal's steel ring."""
    c = CYL[b]
    y0, y1 = LAST[b] - .0560, Y[c[0]] + .0420
    q = off(outline(flip_(b, rect(-.0660, .0215, y0, y1))), -.006)
    q = off(q ^ off(LINE[b], -.0130), .006) - sum_([disc((b * T0, Y[n]), .0222, 48) for n in c]) - sum_([disc((b * t, y), .0021, 14) for t, y in PINS_[b]])
    q -= sum_([CS.batch_hull([disc((b * -.0420, y + s), .0022, 14) for s in (-.0090, .0090)]) for y in ((Y[c[0]] + Y[c[1]]) / 2, (Y[c[1]] + Y[c[2]]) / 2)])      # oil runs back through these
    m = ext(q, *PLT, 'xy')
    for n in c:
        for s in (1, -1):
            y = lambda d: Y[n] + s * d
            m += ext([(y(.0240), PLT[0]), (y(.0240), PLT[1]), (y(.0217), PLT[1]), (y(.0212), SEALZ[0] - .00002), (y(.0168), SEALZ[0] - .00002), (y(.0168), SEALZ[0] - .0008), (y(.0218), SEALZ[0] - .0008), (y(.0225), PLT[0])], b * T0 - .0040, b * T0 + .0040, 'yz')
    m += U([ext(band(CS.batch_hull([disc((b * t, y), .0040, 16) for y in ys]), .0008), PLT[1] - .0002, PLT[1] + .0008, 'xy') for t, ys in ((-.0250, (Y[c[1]] + .0300, Y[c[0]] - .0300)), (-.0250, (Y[c[2]] + .0300, Y[c[1]] - .0300)))])      # pressed stiffeners
    return m


asm('valve_covers', 'Valve covers', 'Two aluminum covers close the tops of the heads and keep the oil in. The left one has the oil filler, the right one the valve that lets crankcase gas out.')
CB_ = screwbolt(.006, PAD + STACK + .0107, threaded=.0111, waist=.0094, head='hex', af=.010, h=.0059, n=18) + turn([(0, 0), (.0077, 0), (.0080, .0003), (.0080, .0017), (.0077, .0020), (0, .0020)], n=36)
al, ru = [turn([(.0049, z), (.0080, z), (.0080, z + .00054), (.0049, z + .00054)], n=36) for z in (0, .00142, .00284, .00426)], [turn([(.0050, z), (.0079, z), (.0079, z + .00088), (.0050, z + .00088)], n=36) for z in (.00054, .00196, .00338)]
PS = [(turn([(.0162, .0004), (.0166, 0), (.01854, 0), (.01854, .0076), (.0182, .0080), (.0176, .0080), (.0176, .0010), (.0162, .0010)], n=56), 'steel'),
      (turn([(.0162, .0010), (.0176, .0010), (.0176, .0080), (.0160, .0080), (.0150, .0062), (.0130, .0052), (.0122, .0042), (.0124, .0034), (.0138, .0040), (.0154, .0044), (.0156, .0014)], n=56), 'rubber')]
UPB = {b: HF[b][:3, 2] for b in (1, -1)}
for b, x, side_, no in ((1, 'rh', 'Right', ''), (-1, 'lh', 'Left', '')):
    H = HF[b]
    L('cover_' + x, f'{side_} valve cover', 'valve_covers', cover(b), at=H, out=tuple(UPB[b] * .1900), fits=f'cover_gasket_{x} plug_seal baffle_{x}', src='der', fn='Closes the top of the rear head, over cylinders 1, 3 and 5.' if b > 0 else 'Closes the top of the front head, over cylinders 2, 4 and 6. Fresh oil goes in here.',
      note='The rim and its nine screws follow Toyota’s view of the heads from above. The gap of 0.8 mm to the head, the groove and the screw bosses are scaled from Toyota’s section (NCF209E EG-49). Toyota prints no size of the cover. The rim round the plug holes stands 46.5 mm above the face of the head, good to about 1.5 mm: scaled from three square sections through the 3.3 liter engine (DR012N EG-2), not from the 3.0. It fits the 3.0: Toyota prints how far the spark plug tube stands out of its head, 42.4 to 43.4 mm (RM917E 14-42), and the tube has to end below the rim. The slanted drawing on NCF209E EG-49 reads only about 29, but is no better than 5 to 15 mm. It shows the engine without variable valve timing. ' + ('The hump at the rear is made high enough for the valve timing by eye, and so are the ribs, the walls and the place of the vent valve, which Toyota’s section of the 3.3 liter engine shows on this side.' if b > 0 else 'The tall end over the valve timing is measured in two Toyota pictures of the engine that has it (2002 Camry, RM915E 14-162 and 14-153), scaled on the rim, the coils and the bell housing holes: 63.5 mm above the face of the head with an upright end wall, good to 2 mm; the roof drawn here stands at 61.8. The oil filler stands where the lines of sight of both pictures meet, good to 2 mm along the engine and in height, 5 mm across; the engine bay photo, of another Sienna with this engine, gives the same place within 3 mm. Ribs and walls are by eye.'))
    L('cover_gasket_' + x, f'{side_} cover gasket', 'valve_covers', [(rubber_loop(b), 'rubber')], at=H, out=tuple(UPB[b] * .0700), book='valve_covers/gasket_' + x, fits=f'cover_{x} sealant cap_front_ex cap_front_ex_f head head_f', src='der', fn='One loop of rubber cord that seals the rim. At the front it climbs over the cap of the exhaust camshaft.', note='Course from Toyota’s views, width and height scaled from its section (NCF209E EG-49). The narrow foot is by eye.')
    L('baffle_' + x, f'{side_} baffle plate', 'valve_covers', [(baffle(b) - U([m for m, _ in kit.geo_of('cover_' + x)]), 'steel')], at=H, out=tuple(UPB[b] * .1400), fits=f'cover_{x} plug_seal', src='est', fn='Holds back oil drops, so that only gas reaches the hose. Its bent tabs keep the plug seals in.', note='Toyota’s drawing shows the plate only round one plug well, with its tab (RM917E 14-11). The outline, the slots and the pins it is pressed on are by eye.')
WELLS = [(b, n) for b in (1, -1) for n in CYL[b]]
L('plug_seal', 'Plug well seal', 'valve_covers', PS, at=[HF[b] @ xf(h_(b, T0, Y[n], SEALZ[0])) for b, n in WELLS], out=.1050, fits='plug_tube plug_tube_f cover_rh cover_lh', src='est', fn='Keeps oil out of the well. Its lip hugs the spark plug tube.', note='Ring in the underside of the cover, flush with its boss, as Toyota draws it (RM917E 14-11, 14-12). Sizes by eye, to suit the tube.')
SCREW = [HF[b] @ xf(h_(b, t, y, S1 + PAD)) for b in (1, -1) for t, y in COVER[b]]
L('cover_bolt', 'Cover bolt', 'valve_covers', [(CB_, 'steel')], at=[T @ xf((0, 0, STACK)) for T in SCREW], out=.2900, thread=(.006, .001, .0107), book='valve_covers/bolt', fits='head head_f cover_bolt_washer', src='der', fn='Nine hold each cover. The thick part stops on the head, so the rubber is always squeezed by the same amount.', note='Count, 8.0 N·m and the shape with a shoulder are Toyota’s. Its heights are scaled from Toyota’s section (NCF209E EG-49), with the thread as the scale: M6, worked out from the torque and the holes of the head. The top of the head comes out 29 mm above the face of the cylinder head, and Toyota’s view of the engine from the front, a separate picture (RM915E 14-162), gives 29 to 30. The hexagon and the 16 mm flange are read from that view; the section draws both about 2 mm wider.')
L('cover_bolt_washer', 'Laminated washer', 'valve_covers', [(U(al), 'alu'), (U(ru), 'rubber')], at=SCREW, out=.2500, book='valve_covers/bolt_washer', src='der', fn='Thin rings of aluminum and rubber in turn. They keep the cover from ringing.', note='Four aluminum and three rubber layers are counted in Toyota’s section (NCF209E EG-49). Their thickness, 4.8 mm together, is scaled from there with the M6 thread of the bolt as the scale; the outer diameter is that of the bolt’s flange.')


def on_line(b, t, y):
    """Nearest point of the gasket line, and the way the line runs there."""
    q = np.asarray(ln(LINE[b]))
    a, d = q, np.roll(q, -1, 0) - q
    k = np.clip(np.einsum('ij,ij->i', V(b * t, y) - a, d) / np.einsum('ij,ij->i', d, d), 0, 1)
    c = a + k[:, None] * d
    i = np.argmin(np.hypot(*(c - V(b * t, y)).T))
    return c[i], unit(d[i])


DABS = []
for b in (1, -1):
    w, u = MOON(b)[0], V(-MOON(b)[1][1], MOON(b)[1][0], 0)
    ends = [w + u * s for s in (.0165, -.0165)]
    spots = [(CEX - RA - .0016, YA[b]), (CEX + RA + .0016, YA[b])] + [(q[0] * b, q[1]) for q in ends] + [(CIN + s, JIN[b][4] - .0045) for s in (.0400, -.0400)]      # the last two: 4 to 5 mm behind the bolts of the last cap, 31 to 50 mm either side of the camshaft (RM1088E 14-44)
    for t, y in spots:
        c, d = on_line(b, t, y)
        DABS.append(HF[b] @ xf((*c, S1), x=(*d, 0)))
L('sealant', 'Sealant spot', 'valve_covers', [(turn([(0, 0), (.0046, 0), (.0044, .0004), (.0036, .0007), (0, .0008)], n=24).scale([1, .75, 1]), 'black')], at=DABS, out=.0350, fits='cover_gasket_rh cover_gasket_lh cap_front_ex cap_front_ex_f', src='der', fn='Fills the corners where a bearing cap or a plug meets the rim.', note='Six on each head, at the places of Toyota’s drawing (RM917E 14-33, RM1088E 14-44): two beside the front cap of the exhaust camshaft, two beside the half-moon plug, two just behind the last cap of the intake camshaft, at the ends of the half-round pocket there. The last two are measured on the page for the 3.3 liter engine, scaled on the bolts of the caps, good to about 3 mm. The size is by eye.')

# vent valve: z out of the cover; a plunger on a soft spring lets gas go to the intake only
case = turn([(0, -.0140), (.0064, -.0140), (.0069, -.0135), (.0069, -.0124), (.0066, -.0118), (.0066, 0), (.0112, 0), (.0112, .0012), (.0096, .0016), (.0096, .0100), (.0074, .0112), (.0074, .0150), (.0050, .0162), (.0050, .0260), (.0062, .0276), (.0062, .0290), (.0050, .0330), (0, .0330)], n=44) + thread(.016, .0015, -.0135, -.0002, 30)
case += cyl((0, 0, .0012), (0, 0, .0100), .019 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0110, 0), (.0110, .0088), (.0096, .0100), (0, .0100)], n=36)
case -= turn([(0, -.02), (.0036, -.02), (.0036, -.0122), (.0054, -.0122), (.0054, .0090), (.0034, .0110), (.0034, .04), (0, .04)], n=36)
plunger = turn([(0, -.0112), (.0050, -.0112), (.0050, -.0096), (.0030, -.0090), (.0030, .0010), (.0020, .0090), (.0012, .0130), (0, .0134)], n=28)
from fittings import spring_wire
L('pcv_valve', 'Crankcase vent valve', 'valve_covers', [(case, 'brass'), (plunger, 'steel'), (spring_wire(.0044, .00035, -.0092, .0080, 6, n=6, seg=14), 'machined')], at=HF[1] @ xf(h_(1, *PCV_, PCVZ)), out=.2500, thread=(.016, .0015, .0135), fits='cover_rh', src='est', fn='Lets the intake draw gas out of the crankcase, but nothing the other way. It rattles when shaken.', note='Thread, hexagon, hose end and the plunger inside are by eye. It screws into the right cover, as Toyota’s section of the 3.3 liter engine shows (DR012N EG-2). The adhesive and 19 N·m are Toyota’s, for that engine too.')
NK = HF[-1] @ xf(h_(-1, *NECK, NECKZ))
top_ = splate(poly(outline([(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 97)[:-1] for r in [.0258 + .0006 * math.cos(16 * a)]])), CAPZ, CAPZ + .0085, 'xy', .0016)
top_ = join(top_, sbox((0, 0, CAPZ + .0125), (.0095, .0430, .0130), .0030), k=.0040)
top_ = poured(top_, .0009, 6000) - turn([(0, 0), (.0215, 0), (.0215, CAPZ + .0002), (0, CAPZ + .0002)], n=48)
plug_ = thread(.030, .0030, -.0088, -.0006, 40) + turn([(.0118, -.0088), (.0131, -.0088), (.0131, CAPZ + .0010), (0, CAPZ + .0010), (0, -.0010), (.0118, -.0010)], n=40)
L('filler_cap', 'Oil filler cap', 'valve_covers', [(top_ + plug_, 'black')], at=NK, out=.2900, thread=(.030, .0030, .0088), fits='cover_lh filler_gasket', src='est', fn='Closes the oil filler.', note='Round black cap with a grip along the engine, as in the engine bay photo, of another Sienna with this engine, and in two Toyota pictures (RM915E 14-162, 14-153). Its width, 53 mm, is read from the photo, good to 3 mm. Toyota’s pictures show the cap of a 2002 Camry: the first reads 60 to 62 mm, the second 54. A caliper on the van’s cap settles it. The thread and the other sizes are by eye.')
L('filler_gasket', 'Filler cap gasket', 'valve_covers', [(turn([(.0158, 0), (.0206, 0), (.0210, CAPZ / 2), (.0206, CAPZ), (.0158, CAPZ), (.0154, CAPZ / 2)], n=56), 'rubber')], at=NK, out=.2450, fits='cover_lh filler_cap', src='est', fn='Seals the cap.', note='By eye.')

nine = 'Undo the nine bolts a little at a time, all round, and take them out with their washers.'
nine_ = 'Put in the nine bolts with their washers and tighten them evenly in several passes.'
lift = 'Lift off the {} cover. Gasket, baffle plate and the three plug seals come with it. To change a seal, bend up the tabs of the plate and tap the seal out.'
set_ = 'Tap in new plug seals until they are flush, bend the tabs back and grease the lips. Lay the gasket into its groove and set the cover on within three minutes of the sealant.'
step('valve_covers', ['filler_cap', 'filler_gasket'], 'Unscrew the oil filler cap.', back='Screw on the cap with its gasket.', tool='By hand', care='Cover the opening so that nothing drops in.', src='RM917E 14-1')
step('valve_covers', 'pcv_valve', 'Unscrew the crankcase vent valve from the right cover.', back='Put adhesive on two or three threads and screw in the vent valve.', tool='19 mm wrench', torque=(19, ''), src='RM917E 14-1, RM1088E 14-44 (3.3 liter engine)')
step('valve_covers', [('cover_bolt', list(range(9, 18))), ('cover_bolt_washer', list(range(9, 18)))], nine, back=nine_, tool='10 mm socket', torque=(8, ''), care='Coils and wiring must be off first.', src='RM917E 14-1, 14-33')
step('valve_covers', ['cover_lh', 'cover_gasket_lh', 'baffle_lh', ('plug_seal', [3, 4, 5])], lift.format('left'), back=set_, tool='Screwdriver, pliers and hammer for the seals', care='Do not bend the plate or scratch the cover. No engine start for two hours after fitting.', src='RM917E 14-1, 14-11, 14-12, 14-33')
step('valve_covers', [('cover_bolt', list(range(9))), ('cover_bolt_washer', list(range(9)))], nine, back=nine_, tool='10 mm socket', torque=(8, ''), src='RM917E 14-1, 14-33')
step('valve_covers', ['cover_rh', 'cover_gasket_rh', 'baffle_rh', ('plug_seal', [0, 1, 2])], lift.format('right'), back=set_, tool='Screwdriver, pliers and hammer for the seals', care='The sealant spots hold it a little.', src='RM917E 14-1, 14-11, 14-12, 14-33')
step('valve_covers', 'sealant', 'Scrape off the old sealant, six spots on each head.', back='Clean both rims and put on six spots of sealant on each head.', tool='Plastic scraper', care='Keep crumbs out of the engine.', src='RM917E 14-33, RM1088E 14-44')


mesh_up(__name__, 'pcv_valve', 'filler_cap')
APART = {'pcv_valve': 'a sealed valve: the plunger and its spring move inside the body'}


def moves():
    """Do the covers do their work? The gasket lies on metal all the way round, inside the screws; everything that turns or stands under the cover stays clear of it; the plug seals touch their tubes; gas finds its way past the baffle to the vent valve, and nothing leaks out. Returns what is wrong."""
    import cams, vvt
    bad, one = [], lambda i: U([m for m, _ in kit.geo_of(i)])
    for b, nm, x, k in ((1, 'right', 'rh', ''), (-1, 'left', 'lh', '_f')):
        back, cov, L_ = HI[b], one('cover_' + x), LAST[b]
        here = lambda i, n=0, P=np.eye(4): put(one(i), back @ P @ kit.PIECE[i]['at'][n])
        foot = band(LINE[b], .0010) - CS.square([2 * RA, .03], True).translate([b * CEX, YA[b]])
        miss = foot - (one('head' + k) + here('half_moon' + k)).slice(S1 - .0003)
        bad += [f'{nm} gasket: {q.area() * 1e6:.1f} mm2 hang over a gap of the head near t {np.mean(q.bounds()[::2]) * b * 1000:.0f}, y {np.mean(q.bounds()[1::2]) * 1000:.0f}' for q in miss.decompose() if q.area() > 1e-6]
        # what turns: camshafts with their gears, and the timing controller, swept once round
        P = kit.ASM['controller']['places'][0 if b > 0 else 1]
        still = cov + one('baffle_' + x)
        for t, parts in ((CIN, [here('cam_in' + k)] + [here(i, n, P) for i in kit.PIECE if kit.PIECE[i]['asm'] == 'controller' for n in range(len(kit.PIECE[i]['at']))]), (CEX, [here('cam_ex' + k), here('sub_gear' + k)])):
            m = U(parts).translate([-b * t, 0, -S1]).transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)).scale([-1, 1, 1])
            ys = np.arange(m.bounding_box()[2] + .0002, min(m.bounding_box()[5], YA[b] - .0030), .0008)
            rr = [max((np.hypot(*p.T).max() for p in m.slice(float(y)).to_polygons()), default=0) for y in ys]
            sweep = turn([(0, ys[0]), *zip(rr, ys), (0, ys[-1])], h_(b, t, 0, S1), (0, 1, 0), 64)
            if (g := sweep.min_gap(still, .01)) < .0012:
                bad.append(f'only {g * 1000:.2f} mm of air between the {nm} cover and what turns with the {"intake" if t == CIN else "exhaust"} camshaft')
        caps = U([here(i, n) for i in ('cap_in' + k, 'cap_in_4' + k, 'cap_ex' + k, 'cap_front_ex' + k, 'cap_bolt' + k) for n in range(len(kit.PIECE[i]['at']))])
        ways = [unit(np.array(v) - 1.) for v in np.ndindex(3, 3, 3) if v != (1, 1, 1)]
        if any((caps.translate((v * .0006).tolist()) ^ still).volume() > 1e-13 for v in ways):      # moved instead of measured: min_gap reads .25 mm too little on long thin triangles
            bad.append(f'less than 0.6 mm of air between the {nm} cover and the bearing caps')
        for i, (q, n) in enumerate(WELLS):
            if q == b:
                v = (here('plug_seal', i) ^ here('plug_tube' + k, CYL[b].index(n))).volume() * 1e9
                bad += [f'the seal of plug well {n} does not hug its tube'] if not .6 < v < 60 else []
                p, d = vp(b, IG.POSTS[n][0]), vd(b, IG.POSTS[n][1])
                if (cyl(p - d * .0159, p - d * .0010, .0020, n=12) ^ cov).volume() > 1e-10 or (cyl(p - d * .0010, p - d * .0002, .0043, n=24) - cyl(p - d * .002, p, .0034, n=24) - cov).volume() > 1e-9:
                    bad.append(f'the post for coil screw {n} is not where the coil needs it')
        # the way of the gas: under the cover, through the baffle, to the vent valve
        lids = [box((0, .17, S1 - .0010), (.3, .7, .0040)), arch(b, RA, YA[b] - .0060, .43)] + [here('plug_seal', i) for i, (q, _) in enumerate(WELLS) if q == b] + [here('plug_tube' + k, j) for j in range(3)] + [cyl(h_(b, T0, Y[n], .33), h_(b, T0, Y[n], .388), .0132, n=24) for n in CYL[b]]
        lids += [here('cover_bolt', n) for n in range(18) if (n < 9) == (b > 0)] + [one('cover_gasket_' + x)] + ([here('filler_cap'), here('filler_gasket')] if b < 0 else [here('pcv_valve'), cyl(h_(1, *PCV_, PCVZ + .0280), h_(1, *PCV_, PCVZ + .0340), .0060, n=20)])      # with the hose on the valve
        room = Space([cov, one('baffle_' + x)] + lids, (-.11, L_ - .200, S1 - .002), (.11, .440, .4420), .0011)
        out = room.at((0, L_ - .1980, .4400))
        low, high = room.at(h_(b, CEX, (Y[CYL[b][0]] + Y[CYL[b][1]]) / 2, .3640)), room.at(h_(b, -.0400, Y[CYL[b][1]] + .0180, .3830))
        if low == out or high == out:
            bad.append(f'the {nm} cover leaks: its inside is open to the air')
        if low != high:
            bad.append(f'{nm} cover: no way past the baffle plate for the gas')
    v = kit.PIECE['pcv_valve']
    if (cyl((0, 0, -.0139), (0, 0, -.0120), .0030, n=16) ^ case).volume() > 1e-10 or (cyl(h_(1, *PCV_, .3900), h_(1, *PCV_, PCVZ), .0060, n=20) ^ one('cover_rh')).volume() > 1e-9:
        bad.append('the way to the vent valve is blocked')
    if (plunger ^ case).volume() > 1e-11 or not (plunger.translate([0, 0, -.0011]) ^ case).volume() > 1e-10:
        bad.append('the plunger of the vent valve does not close its inlet when pushed back')
    return bad

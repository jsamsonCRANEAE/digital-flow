"""Wheels, brakes, suspension, steering, fuel and exhaust. Cooling and engine bay parts are in bay.py."""
from registry import *
from engine import COLL, DX, DZ

TRF, TRR, WB = 1.565 / 2, 1.610 / 2, 2.900    # published track widths and wheelbase
RT = (.70 * .205 * 2 + 15 * .0254) / 2        # 205/70R15 -> 334 mm radius
WZ = RT
both = lambda m: U(m, mirror(m))
W, S_, B_, C_, F_, L_ = 'Wheels', 'Suspension & steering', 'Brakes', 'Cooling', 'Fuel & exhaust', 'Electrical'
CORNERS = {'fr': (0, TRF, 1), 'fl': (0, -TRF, -1), 'rr': (WB, TRR, 1), 'rl': (WB, -TRR, -1)}
cname = {'fr': 'front right', 'fl': 'front left', 'rr': 'rear right', 'rl': 'rear left'}

# ---- wheel and tire (axis = +Y outboard, centred at origin) -----------------------------------------------------
hw = .1025
prof = [(.187, -.076), (.196, -.088), (.225, -.099), (.262, -hw), (.300, -.097), (.322, -.084), (RT - .002, -.070), (RT, -.045)]
for g in (-.040, -.013, .013, .040):
    prof += [(RT, g - .0045), (RT - .008, g - .0035), (RT - .008, g + .0035), (RT, g + .0045)]
prof += [(RT, .045), (RT - .002, .070), (.322, .084), (.300, .097), (.262, hw), (.225, .099), (.196, .088), (.187, .076), (.196, .070), (.225, .086), (.262, .090), (.300, .085), (.318, .065), (.322, 0), (.318, -.065), (.300, -.085), (.262, -.090), (.225, -.086), (.196, -.070)]
tire = rev(prof, d=(0, 1, 0), n=96)
cuts = []
for i in range(60):
    a = 2 * math.pi * i / 60
    for y, tw in ((.066, 18), (-.066, -18), (.0265, 26), (0, -26), (-.0265, 26)):
        q = a + (.05 if y in (.0265, -.0265) else 0)
        R = rot('y', math.degrees(q)) @ rot('z', tw)
        cuts.append(place(M.cube([.0034, .026 if abs(y) < .05 else .040, .014], True), rot('y', math.degrees(q)) @ V(0, y, RT), R))
tire -= U(cuts)
rim = rev([(.1905, -.088), (.200, -.088), (.200, -.084), (.187, -.078), (.187, -.055), (.172, -.040), (.172, .030), (.187, .058), (.187, .078), (.200, .084), (.200, .088), (.1905, .088), (.178, .074), (.176, .058), (.165, .034), (.165, -.045), (.176, -.060), (.178, -.074)], d=(0, 1, 0), n=72)
face = rev([(.0755, .0600), (.100, .0670), (.150, .0720), (.180, .0700), (.192, .0760), (.192, .0640), (.180, .0580), (.150, .0600), (.100, .0550), (.0755, .0440)], d=(0, 1, 0), n=84)
polar = lambda r, deg: (r * math.sin(math.radians(deg)), r * math.cos(math.radians(deg)))
# one vent, read off the photo: inner tip, leading outer corner, then a tail that sweeps along the rim
vp = [polar(.128, -31), polar(.150, -27), polar(.177, -19), polar(.1815, -12), polar(.1815, 0), polar(.179, 11), polar(.166, 3), polar(.151, -8), polar(.138, -20)]
vent = off(off(CS([vp[::-1]]), -.004), .004)
vent = vent if vent.area() > 0 else off(off(CS([vp]), -.004), .004)
N_VENT = 6
vents = U([place(ext(vent, -.1, .2, 'xz'), R=rot('y', 360 / N_VENT * i)) for i in range(N_VENT)])
lug_a = [math.radians(72 * i + 36) for i in range(5)]
# The nuts sit in a bowl under a snap-on cap, as drawn on pages 262 and 267 of the 2003 owner's manual.
PCD, SEAT = .1143 / 2, .030                   # published 5 x 114.3 mm bolt circle; how far out the nuts seat
lugs = [(PCD * math.sin(a), PCD * math.cos(a)) for a in lug_a]
hubm = rev([(.0302, .0165), (.0840, .0165), (.0840, .0520), (.0800, .0615), (.0745, .0590), (.0745, .0555), (.0725, .0555), (.0725, .0330), (.0695, SEAT), (.0400, SEAT), (.0370, .0330), (.0302, .0330)], d=(0, 1, 0), n=96)
hubm -= U([U(cyl((x, .010, z), (x, .040, z), .0072, n=24), cyl((x, SEAT - .0086, z), (x, SEAT + .0001, z), .0084, .0126, 28)) for x, z in lugs])
wheel = U(rim, face - vents, hubm)
# closed-end nut, 21 mm across the flats, on a cone seat; same shape as fx_lug in tools.py
nuts = U([U(cyl((x, SEAT - .0084, z), (x, SEAT + .0042, z), .0084, .0122, 28), cyl((x, SEAT + .0021, z), (x, SEAT + .0200, z), .01212, n=6), ball((x, SEAT + .0179, z), .0097, 16)) for x, z in lugs])
cap = rev([(0, .0668), (.026, .0662), (.050, .0644), (.066, .0622), (.0722, .0606), (.0738, .0590), (.0738, .0562), (.0720, .0562), (.0720, .0470), (.0706, .0470), (.0704, .0580), (.0640, .0604), (.050, .0624), (0, .0646)], d=(0, 1, 0), n=96)
rotor = rev([(.036, 0), (.075, 0), (.078, -.004), (.080, -.034), (.1375, -.034), (.1375, -.044), (.0745, -.044), (.0725, -.006), (.036, -.006)], (0, .014, 0), (0, 1, 0), 72)
rotor += rev([(.082, 0), (.1375, 0), (.1375, .010), (.082, .010)], (0, -.048, 0), (0, 1, 0), 72)
rotor += U([place(M.cube([.006, .009, .050], True), rot('y', 10 * i) @ V(0, -.0341, .110), rot('y', 10 * i)) for i in range(36)])
drum = rev([(.036, 0), (.095, 0), (.112, -.006), (.128, -.014), (.130, -.066), (.136, -.068), (.136, -.074), (.114, -.074), (.114, -.012), (.084, -.008), (.036, -.008)], (0, .016, 0), (0, 1, 0), 64)
holes = U([cyl((x, -.02, z), (x, .04, z), .0066, n=20) for x, z in lugs])                    # the wheel studs pass through both
rotor, drum = rotor - holes, drum - holes
hubp = U(rev([(0, 0), (.0692, 0), (.0692, -.010), (.036, -.014), (.034, -.050), (.020, -.055), (0, -.055)], (0, .008, 0), (0, 1, 0), 40), cyl((0, .0, 0), (0, .030, 0), .0298, n=48), *[cyl((x, 0, z), (x, .0480, z), .0059, n=16) for x, z in lugs])

for c, (x, y, s) in CORNERS.items():
    at = lambda m: place(m if s > 0 else mirror(m), (x, y, WZ))
    fr = c[0] == 'f'
    o = (0, .75 * s if fr else .85 * s, 0)
    P(f'tire_{c}', f'Tire, {cname[c]}', W, [(at(tire), 'rubber')], src='pub', ex=(0, 1.30 * s, 0), tag='spin', fn='The only part that touches the road. Drawn to the published 205/70R15 size.')
    P(f'cap_{c}', f'Wheel center cap, {cname[c]}', W, [(at(cap), 'machined')], src='der', ex=(0, 1.80 * s, 0), tag='spin', fn='Snaps over the wheel nuts to keep dirt and water off them. It has to come off first.', note='The owner’s manual shows this cap hiding the nuts and being pried off. Its size is worked out from the nut circle, so measure yours.')
    P(f'wheel_{c}', f'Wheel, {cname[c]}', W, [(at(wheel), 'alu')], src='der', ex=(0, 1.02 * s, 0), tag='spin', fn='15-inch rim with six swept vents.', note='Diameter and bolt circle are published. The face is drawn from the owner’s reference photo. The right-hand wheels are assumed to mirror the left.')
    P(f'lugs_{c}', f'Lug nuts, {cname[c]}', W, [(at(nuts), 'chrome')], src='pub', ex=(0, 1.58 * s, 0), tag='spin', fn='Five nuts clamp the wheel to the hub.', note='Drawn on the published 5 × 114.3 mm bolt circle. The shape of the nut is typical.')
    P(f'hub_{c}', f'Wheel hub and bearing, {cname[c]}', S_, [(at(hubp), 'machined')], ex=(0, (.42 if fr else .40) * s, 0), tag='spin', fn='Carries the wheel on a sealed bearing.')
    if fr:
        P(f'rotor_{c}', f'Brake rotor, {cname[c]}', B_, [(at(rotor), 'machined')], src='pub', ex=(0, .72 * s, 0), tag='spin', fn='Vented disc, drawn at the published 275 mm. Turns motion into heat.')
        ca = math.radians(-62)
        Rm = rot('y', math.degrees(ca))
        # single-piston floating caliper: x along the rotor's edge, y out of the wheel, z away from the axle
        C_ = lambda m: place(m, (0, 0, 0), Rm)
        arc = lambda r0, r1, y0, y1, w: rev([(r0, y0), (r1, y0), (r1, y1), (r0, y1)], (0, 0, 0), (0, 1, 0), 96) ^ box((0, (y0 + y1) / 2, .13), (w, .3, .2))
        body = U(arc(.1425, .1575, -.066, .016, .098),                                                            # bridge over the rotor
                 [M.batch_hull([rbox((q * .030, .0085, .1470), (.036, .015, .016), .005), rbox((q * .027, .0070, .1010), (.024, .012, .010), .004)]) for q in (-1, 1)],     # two fingers
                 M.batch_hull([rbox((0, -.0640, .1430), (.104, .010, .024), .005), cyl((0, -.0605, .1130), (0, -.0700, .1130), .036, n=48)]),
                 cyl((0, -.064, .1130), (0, -.0930, .1130), .0335, .0315, 48), cyl((0, -.0930, .1130), (0, -.0985, .1130), .0315, .0240, 48),      # cylinder
                 [M.batch_hull([cyl((q * .064, -.0650, .1270), (q * .064, -.0765, .1270), .0125, n=28), rbox((q * .036, -.0700, .1290), (.020, .0110, .030), .004)]) for q in (-1, 1)],    # ears
                 M.batch_hull([cyl((.021, -.078, .1370), (.021, -.078, .1490), .0068, n=20), cyl((.017, -.078, .1200), (.017, -.078, .1210), .0110, n=20)]),
                 rbox((-.020, -.0850, .1380), (.022, .018, .016), .004)) - rbox((0, -.028, .150), (.040, .024, .06), .006) - cyl((0, -.0580, .1130), (0, -.0660, .1130), .0275, n=40)
        carrier = U([M.batch_hull([rbox((q * .0720, -.0350, .1310), (.017, .064, .020), .004), rbox((q * .0700, -.0350, .1160), (.014, .064, .012), .004)]) for q in (-1, 1)],
                    [M.batch_hull([rbox((q * .0720, -.0640, .1230), (.018, .010, .030), .004), rbox((q * .0420, -.0640, .0860), (.024, .010, .022), .004)]) for q in (-1, 1)],
                    rbox((0, -.0640, .0800), (.090, .010, .015), .004)) - rev([(0, -.0465), (.1395, -.0465), (.1395, -.0115), (0, -.0115)], (0, 0, 0), (0, 1, 0), 96)
        boots = U([pipe([(q * .064, -.0530, .1270), (q * .064, -.0645, .1270)], .0082, 18, smooth=False) for q in (-1, 1)], cyl((.021, -.078, .1575), (.021, -.078, .1625), .0050, n=16))
        pins = U([cyl((q * .064, -.0765, .1270), (q * .064, -.0840, .1270), .0080, n=6) for q in (-1, 1)], cyl((.021, -.078, .1490), (.021, -.078, .1580), .0036, n=12), cyl((.021, -.078, .1500), (.021, -.078, .1535), .0056, n=6),
                 cyl((0, -.0570, .1130), (0, -.0655, .1130), .0265, n=40))
        P(f'caliper_{c}', f'Brake caliper, {cname[c]}', B_, [(at(C_(body)), 'alu_rough'), (at(C_(carrier)), 'iron'), (at(C_(boots)), 'rubber'), (at(C_(pins)), 'steel')], ex=(-.42, .62 * s, .10), fn='Floating clamp with one piston. Pedal pressure pushes the piston out, and the housing slides on two pins to grip both sides.')
        pad = U([rev([(.094, y0), (.136, y0), (.136, y0 + .009), (.094, y0 + .009)], (0, 0, 0), (0, 1, 0), 64) ^ place(M.cube([.110, .3, .2], True), Rm @ V(0, 0, .13), Rm) for y0 in (-.0135 + .003, -.0445 - .0125)])
        P(f'pads_{c}', f'Brake pads, {cname[c]}', B_, [(at(pad), 'friction')], ex=(-.30, .84 * s, .02), fn='Friction blocks that grip the rotor. A wear item.')
        kn = U(cyl((0, -.045, 0), (0, -.105, 0), .046, n=32), M.batch_hull([cyl((0, -.06, 0), (0, -.095, 0), .036, n=20), rbox((.006, -.105, .150), (.045, .030, .06), .008)]), M.batch_hull([cyl((0, -.06, 0), (0, -.095, 0), .034, n=20), rbox((0, -.075, -.115), (.05, .05, .02), .008)]),
               M.batch_hull([cyl((0, -.06, 0), (0, -.095, 0), .026, n=20), rbox((.135, -.090, .02), (.03, .03, .025), .008)])) - cyl((0, 0, 0), (0, -.2, 0), .024, n=24)
        P(f'knuckle_{c}', f'Steering knuckle, {cname[c]}', S_, [(at(kn), 'iron')], ex=(0, .28 * s, 0), fn='Pivots to steer. Holds the hub, caliper, strut and control arm.')
        shd = (rev([(.050, 0), (.142, 0), (.142, .0015), (.050, .0015)], (0, -.066, 0), (0, 1, 0), 48) - place(M.cube([.16, .3, .2], True), Rm @ V(0, 0, .13), Rm))
        P(f'dust_{c}', f'Brake dust shield, {cname[c]}', B_, [(at(shd), 'dark_steel')], ex=(0, .54 * s, 0), fn='Keeps road spray off the inner face of the rotor.')
    else:
        P(f'drum_{c}', f'Brake drum, {cname[c]}', B_, [(at(drum), 'iron')], ex=(0, .74 * s, 0), tag='spin', fn='Rear brakes are drums on this van. The shoes press outward inside it.', note='Drum diameter is estimated.')
        shoe = lambda q: (rev([(.103, -.052), (.1125, -.052), (.1125, -.016), (.103, -.016)], (0, 0, 0), (0, 1, 0), 56) + rev([(.080, -.036), (.104, -.036), (.104, -.032), (.080, -.032)], (0, 0, 0), (0, 1, 0), 56)) ^ box((q * .12, -.03, 0), (.16, .2, .195))
        bp = rev([(.030, 0), (.128, 0), (.128, .0025), (.030, .0025)], (0, -.064, 0), (0, 1, 0), 48)
        P(f'shoes_{c}', f'Brake shoes and wheel cylinder, {cname[c]}', B_, [(at(U(shoe(1), shoe(-1))), 'friction'), (at(U(cyl((-.030, -.034, .092), (.030, -.034, .092), .013, n=20))), 'alu'), (at(U(coil((-.07, -.034, .066), (.07, -.034, .066), .0055, .0011, 14, 6, 10), coil((-.06, -.034, -.075), (.06, -.034, -.075), .0055, .0011, 12, 6, 10))), 'steel'), (at(bp), 'dark_steel')],
          ex=(0, .56 * s, 0), fn='Hydraulic cylinder forces two lined shoes against the drum. The parking brake works these too.')

# ---- front suspension (right side, then mirrored) ---------------------------------------------------------------
top, low = V(.054, .655, .850), V(.006, TRF - .115, WZ + .150)
d = (top - low) / np.linalg.norm(top - low)
damper = U(cyl(low - d * .055, low + d * .225, .0265, n=28), rbox(low + V(0, .012, -.01), (.050, .040, .085), .008), rev([(.02, 0), (.080, .006), (.082, .014), (.078, .016), (.02, .010)], low + d * .200, d, 40))
LR('strut_f', 'Front strut damper', S_, [(damper, 'dark_steel'), (cyl(low + d * .22, top - d * .01, .011, n=20), 'chrome'), (pipe([low + d * t for t in np.linspace(.235, .34, 15)], .024, 16, smooth=False, ribs=.28), 'rubber')], ex=(-.10, .30, .30), fn='Shock absorber and upper steering pivot in one unit (MacPherson strut).')
LR('spring_f', 'Front coil spring', S_, [(coil(low + d * .214, top - d * .035, .066, .0062, 4.2, 10, 22), 'blue')], ex=(.18, .52, .46), fn='Carries the front corner of the van.')
LR('mount_strut', 'Strut mount', S_, [(rev([(.012, -.012), (.050, -.012), (.082, -.026), (.084, -.018), (.054, .002), (.030, .012), (.012, .012)], top, (0, 0, 1), 36), 'rubber'), (cyl(top + [0, 0, .004], top + [0, 0, .026], .011, n=6), 'steel')], ex=(0, .40, .78), fn='Rubber-isolated bearing at the top of the strut.')
lca = U(M.batch_hull([cyl((-.02, .395, .262), (.05, .395, .262), .021, n=20), rbox((.0, .655, .222), (.055, .05, .026), .010)]), M.batch_hull([cyl((.285, .400, .262), (.285, .400, .232), .032, n=24), rbox((.11, .52, .240), (.06, .06, .028), .010)]), M.batch_hull([rbox((.11, .52, .240), (.06, .06, .028), .010), rbox((0, .655, .222), (.055, .05, .026), .010)]))
lca -= rbox((.075, .52, .262), (.09, .09, .022), .008)
LR('lca', 'Lower control arm', S_, [(lca, 'dark_steel'), (U(ball((0, TRF - .092, .232), .019, 20), cyl((0, TRF - .092, .232), (0, TRF - .092, .268), .008, n=14)), 'machined'), (U(cyl((-.03, .395, .262), (.06, .395, .262), .014, n=16), cyl((.285, .400, .268), (.285, .400, .226), .018, n=18)), 'rubber')], ex=(.0, .40, -.10), fn='Locates the bottom of the wheel. Ends in a ball joint.')
bar = pipe([(.055, .610, .33), (.20, .600, .295), (.275, .545, .290), (.285, .42, .295), (.285, 0, .300), (.285, -.42, .295), (.275, -.545, .290), (.20, -.600, .295), (.055, -.610, .33)], .0105, 14, 6)
P('stab_bar', 'Front stabilizer bar', S_, [(bar, 'dark_steel'), (both(rbox((.285, .33, .296), (.045, .04, .042), .010)), 'rubber')], ex=(.60, 0, -.10), fn='Spring steel bar that resists body roll in corners.')
LR('stab_link', 'Stabilizer link', S_, [(U(cyl((.050, .625, .33), (.045, .640, .56), .005, n=12), ball((.050, .625, .33), .014, 14), ball((.045, .640, .56), .014, 14)), 'steel')], ex=(.42, .46, .10), fn='Connects the stabilizer bar to the strut.')
rack = U(cyl((.215, -.43, .345), (.215, .43, .345), .023, n=28), cyl((.215, -.34, .345), (.190, -.335, .43), .024, n=24), cyl((.215, .02, .345), (.215, .24, .345), .029, n=28), both(rbox((.225, .28, .33), (.06, .05, .045), .010)))
P('steering_rack', 'Steering rack', S_, [(rack, 'alu_rough'), (pipe([(.19, -.30, .42), (.20, -.15, .385), (.215, .02, .385), (.215, .06, .372)], .004, 8), 'steel')], ex=(.50, 0, .12), fn='A pinion on the steering shaft slides this toothed bar left or right, with hydraulic assist.')
LR('tie_rod', 'Tie rod and boot', S_, [(pipe([(.215, y, .345) for y in np.linspace(.425, .545, 17)], [.027, .017], 16, smooth=False, ribs=.22), 'rubber'), (U(cyl((.215, .53, .345), (.140, TRF - .095, .350), .0075, n=14), ball((.138, TRF - .092, .352), .016, 14)), 'steel')], ex=(.38, .36, .06), fn='Pushes and pulls the knuckle to steer the wheel.')
cr = [(-.575, .30, .275), (-.585, -.30, .275)]
sf = U(rbox((-.545, 0, .272), (.075, .92, .055), .010), rbox((.265, 0, .262), (.130, .80, .050), .010), *[M.batch_hull([rbox((-.545, s * .43, .272), (.07, .06, .055), .010), rbox((-.10, s * .385, .245), (.06, .06, .050), .010)]) for s in (-1, 1)], *[M.batch_hull([rbox((-.10, s * .385, .245), (.06, .06, .050), .010), rbox((.265, s * .39, .262), (.12, .06, .050), .010)]) for s in (-1, 1)], *[cyl((x, s * y, .29), (x, s * y, .405), .018, n=16) for s in (-1, 1) for x, y in ((-.545, .455), (.29, .43))])
P('subframe', 'Front subframe', S_, [(sf, 'dark_steel')], ex=(-.10, 0, -.13), fn='Cradle that carries the engine mounts, steering rack and control arms.')


def boot(p, dr, r0, r1, L):
    t = np.linspace(0, 1, 15)
    return pipe([V(*p) + V(*dr) * L * q for q in t], [r0, r1], 18, smooth=False, ribs=.20)


for sd_, s, yi in (('r', 1, .352), ('l', -1, .402)):
    a, b = V(DX, s * yi, DZ), V(0, s * (TRF - .115), WZ)
    u = (b - a) / np.linalg.norm(b - a)
    g = [(U(cyl(a - u * .045, a + u * .03, .038, n=28), cyl(a, b, .0125, n=20), cyl(b - u * .02, b + u * .065, .040, .034, 28), cyl(b + u * .06, b + u * .125, .0135, n=20)), 'steel'), (U(boot(a + u * .03, u, .036, .017, .085), boot(b - u * .02, -u, .038, .017, .085)), 'rubber')]
    P(f'axle_{sd_}', f'CV axle, {"right" if s > 0 else "left"}', 'Transmission', g, ex=(.0, .62 * s, -.12), tag='spin', fn='Joints at both ends pass power to a wheel that is steering and bouncing at the same time.')
P('inter_shaft', 'Intermediate shaft', 'Transmission', [(U(cyl((DX, -.10, DZ), (DX, .30, DZ), .0145, n=20), cyl((DX, .235, DZ), (DX, .262, DZ), .036, n=28)), 'steel')], ex=(.15, .34, -.20), tag='spin', fn='Extends the right output past the engine so both axles are nearly equal in length.')

# ---- rear suspension --------------------------------------------------------------------------------------------
tw = U(ext([(2.545, .300), (2.560, .375), (2.640, .375), (2.655, .300), (2.640, .300), (2.628, .360), (2.572, .360), (2.560, .300)], -.56, .56, 'xz', .003), *[M.batch_hull([cyl((2.42, s * .585, .335), (2.42, s * .655, .335), .036, n=28), rbox((2.60, s * .60, .335), (.09, .07, .08), .015)]) for s in (-1, 1)], *[M.batch_hull([rbox((2.60, s * .60, .335), (.09, .07, .08), .015), rbox((2.90, s * (TRR - .135), WZ), (.10, .055, .09), .015)]) for s in (-1, 1)],
       *[cyl((2.90, s * (TRR - .15), WZ), (2.90, s * (TRR - .070), WZ), .045, n=28) for s in (-1, 1)], *[rev([(.02, 0), (.072, 0), (.076, .012), (.070, .014), (.02, .006)], (2.79, s * .545, .345), (0, 0, 1), 36) for s in (-1, 1)], *[rbox((2.79, s * .580, .335), (.11, .09, .03), .010) for s in (-1, 1)], cyl((2.60, -.55, .325), (2.60, .55, .325), .011, n=16))
P('torsion_beam', 'Rear axle beam', S_, [(tw, 'dark_steel'), (both(cyl((2.42, .578, .335), (2.42, .662, .335), .020, n=20)), 'rubber')], ex=(0, 0, .12), fn='One flexible beam links both rear wheels and twists to act as the roll bar.', note='Layout is assumed from typical Toyota practice; not confirmed in a 2003 source.')
LR('spring_r', 'Rear coil spring', S_, [(coil((2.79, .545, .362), (2.79, .545, .575), .056, .0065, 5.0, 10, 22), 'blue')], ex=(-.10, .16, .34), fn='Carries the rear corner of the van and its cargo.')
LR('shock_r', 'Rear shock absorber', S_, [(U(cyl((3.00, .600, .305), (2.985, .600, .52), .026, n=26), cyl((3.0, .575, .300), (3.0, .625, .300), .017, n=20)), 'dark_steel'), (cyl((2.985, .60, .52), (2.965, .600, .70), .0085, n=16), 'chrome'), (rev([(0, 0), (.028, 0), (.030, .010), (0, .012)], (2.965, .600, .695), (0, 0, 1), 24), 'rubber')], ex=(.32, .20, .28), fn='Damps spring bounce by forcing oil through small valves.')

# ---- brake hydraulics -------------------------------------------------------------------------------------------
ln = lambda *p: pipe(p, .0026, 6, 5)
bl = U(ln((.150, -.460, .782), (.135, -.475, .70), (.115, -.475, .645)), ln((.095, -.475, .565), (.06, -.52, .50), (.03, -.57, .44), (-.03, -.66, .40)), ln((.13, -.475, .565), (.31, -.40, .56), (.315, 0, .60), (.31, .42, .60), (.10, .53, .50), (-.03, .66, .40)),
       ln((.12, -.470, .565), (.32, -.36, .52), (.50, -.30, .385), (1.4, -.29, .372), (2.4, -.29, .372), (2.55, -.40, .39), (2.75, -.60, .40), (2.88, -.67, .36)), ln((.11, -.470, .565), (.32, -.345, .52), (.50, -.285, .385), (1.4, -.275, .372), (2.4, -.275, .372), (2.54, -.1, .392), (2.62, .35, .39), (2.75, .60, .40), (2.88, .67, .36)))
P('brake_lines', 'Brake lines', B_, [(bl, 'steel')], ex=(0, 0, .22), fn='Steel tubing that carries hydraulic pressure to all four corners.', note='Routing is estimated.')
P('parking_cable', 'Parking brake cables', B_, [(U(pipe([(.55, -.55, .42), (.9, -.33, .378), (1.6, -.10, .368), (2.2, -.14, .366), (2.6, -.48, .36), (2.86, -.68, .33)], .005, 8, 5), pipe([(1.6, -.095, .368), (2.2, .16, .366), (2.6, .48, .36), (2.86, .68, .33)], .005, 8, 5)), 'rubber')], ex=(0, 0, .16), fn='Pull the rear shoes on mechanically, independent of the hydraulics.')

# ---- exhaust ----------------------------------------------------------------------------------------------------
c1, c2 = COLL[-1], COLL[1]
fp = U(pipe([c1 - [0, 0, .015], c1 - [0, 0, .10], (-.405, .005, .285), (-.335, .010, .213), (-.18, .020, .202), (.10, .028, .200), (.27, .028, .200), (.40, .022, .240), (.50, .015, .300)], .0245, 16, 6), pipe([c2 - [0, 0, .04], c2 - [0, .008, .12], (.152, .070, .300), (.165, .050, .232), (.215, .030, .203)], .0235, 16, 6), rbox(c1 - [0, 0, .021], (.09, .074, .010), .004), rbox(c2 - [0, 0, .047], (.09, .07, .010), .004))
X = lambda pid, name, geo, ex, **k: P(pid, name, F_, geo, ex=ex, **k)
X('front_pipe', 'Front exhaust pipe', [(fp, 'rust')], (-.05, 0, -.17), fn='Joins both banks into a single pipe under the engine.')
cat_ = lambda x: M.batch_hull([rbox((x, .008, .312), (.24, .125, .070), .030, 12), cyl((x - .165, .012, .306), (x + .165, .004, .318), .025, n=20)])
X('catalyst', 'Catalytic converter', [(cat_(.68), 'steel'), (rbox((.68, .008, .270), (.22, .14, .004), .002), 'shield')], (-.0, 0, -.12), fn='A coated honeycomb converts carbon monoxide, hydrocarbons and nitrogen oxides into cleaner gases.', note='Number and position of converters are estimated.')
o2 = [U(cyl(p, V(*p) + V(*q) * .045, .007, n=12), cyl(V(*p) + V(*q) * .012, V(*p) + V(*q) * .022, .011, n=6)) for p, q in (((-.446, .005, .39), (-.8, 0, .6)), ((.172, .085, .385), (.8, 0, .6)), ((.875, .004, .335), (0, .7, .7)))]
P('o2_sensors', 'Oxygen sensors', L_, [(U(o2), 'brass')], ex=(.10, .24, -.05), fn='Report leftover oxygen so the engine computer can trim the fuel.')
X('center_pipe', 'Center pipe and resonator', [(U(pipe([(.84, .004, .320), (1.2, 0, .330), (1.7, 0, .335), (2.2, 0, .330), (2.40, -.06, .325)], .0235, 16, 5), M.batch_hull([cyl((1.45, 0, .333), (1.85, 0, .333), .052, n=28), cyl((1.41, 0, .333), (1.89, 0, .333), .026, n=20)])), 'steel')], (.10, 0, -.14), fn='The resonator removes drone at cruising speed.')
muf = M.batch_hull([rbox((3.36, -.23, .335), (.46, .24, .125), .045, 12)])
X('muffler', 'Muffler and tailpipe', [(U(pipe([(2.40, -.06, .325), (2.55, -.12, .420), (2.70, -.18, .425), (2.95, -.22, .360), (3.14, -.23, .335)], .0235, 16, 6), muf, pipe([(3.58, -.27, .335), (3.68, -.32, .332), (3.76, -.36, .322), (3.83, -.37, .300)], .0225, 16, 6)), 'steel')], (.35, 0, -.10), fn='Chambers and baffles cancel most of the exhaust noise.', note='Routing is estimated. No tailpipe shows from the driver side in the reference photo, so it is drawn short.')
X('exhaust_shield', 'Exhaust heat shields', [(ext([(-.112, .372), (-.085, .434), (.085, .434), (.112, .372), (.110, .371), (.084, .4325), (-.084, .4325), (-.110, .371)], .62, 2.3, 'yz'), 'shield')], (0, 0, .30), fn='Thin aluminum that keeps exhaust heat out of the cabin floor.')

# ---- fuel -------------------------------------------------------------------------------------------------------
def tank_at(L):
    x = 1.93
    return U(M.batch_hull([rbox((x, .385, .245), (L - .10, .46, .10), .035, 12), rbox((x, .385, .312), (L, .53, .060), .025, 12)]))


TANK_LITRES = 79.0 * 1.06                     # published capacity plus an assumed 6 percent vapour space
lo, hi = .8, 1.6
for _ in range(24):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if tank_at(mid).volume() * 1000 < TANK_LITRES else (lo, mid)
tank = tank_at(mid) - U([rbox((1.93 + q, .385, .200), (.045, .36, .02), .008) for q in (-.32, -.12, .12, .32)])
strap = U([rbox((1.93 + q, .385, .1925), (.035, .50, .003), .001) for q in (-.22, .22)])
X('fuel_tank', 'Fuel tank', [(tank, 'dark_steel'), (strap, 'steel')], (0, .22, 0), src='der', fn='Holds the published 79 liters (20.9 gallons). Its size here is solved from that volume.', note='Shape and position are estimated.')
X('fuel_pump', 'Fuel pump and level sender', [(U(cyl((1.80, .36, .335), (1.80, .36, .352), .062, n=36), cyl((1.80, .36, .215), (1.80, .36, .335), .030, n=24)), 'plastic'), (U(cyl((1.80, .36, .352), (1.80, .36, .358), .050, n=30), cyl((1.785, .36, .356), (1.785, .36, .372), .005, n=10)), 'steel')], (0, .22, .30), fn='Electric pump inside the tank. The fuel around it keeps it cool.')
X('fuel_filler', 'Fuel filler neck', [(U(pipe([(3.300, .838, .865), (3.26, .80, .82), (3.05, .70, .60), (2.62, .60, .43), (2.40, .52, .33)], .0205, 14, 6)), 'dark_steel'), (cyl((3.298, .835, .862), (3.312, .861, .876), .029, n=24), 'plastic')], (.10, .60, .10), fn='Runs from the filler door to the tank.')
X('fuel_lines', 'Fuel lines', [(U(pipe([(1.785, .36, .372), (1.70, .20, .374), (1.60, -.06, .376), (1.45, -.18, .372), (1.2, -.18, .372), (.60, -.18, .385), (.335, -.20, .52), (.31, -.16, .72), (.17, -.075, .80), (.02, -.050, .822), (-.023, .0, .818)], .0042, 8, 5), pipe([(1.795, .35, .372), (1.71, .21, .374), (1.61, -.05, .376), (1.45, -.168, .372), (1.2, -.168, .372), (.60, -.168, .385), (.33, -.188, .52), (.305, -.145, .72)], .0034, 8, 5)), 'steel')], (0, 0, .25), fn='Carry fuel forward to the injectors and vapor back.', note='Routing is estimated.')
X('canister', 'Charcoal canister', [(rbox((2.98, -.02, .415), (.20, .16, .085), .015), 'plastic')], (.0, .30, .20), fn='Traps fuel vapor and feeds it back to the engine later.', note='Position is estimated.')

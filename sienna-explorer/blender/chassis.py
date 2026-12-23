"""Wheels, brakes, suspension, steering, fuel, exhaust, cooling and electrical."""
from registry import *
from engine import COLL, XC, ZC, DX, DZ, AC_, ALT, PS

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
face = rev([(.030, .058), (.070, .060), (.100, .067), (.150, .072), (.180, .070), (.192, .076), (.192, .064), (.180, .058), (.150, .060), (.100, .055), (.070, .040), (.030, .036)], d=(0, 1, 0), n=84)
polar = lambda r, deg: (r * math.sin(math.radians(deg)), r * math.cos(math.radians(deg)))
# one vent, read off the photo: inner tip, leading outer corner, then a tail that sweeps along the rim
vp = [polar(.128, -31), polar(.150, -27), polar(.177, -19), polar(.1815, -12), polar(.1815, 0), polar(.179, 11), polar(.166, 3), polar(.151, -8), polar(.138, -20)]
vent = off(off(CS([vp[::-1]]), -.004), .004)
vent = vent if vent.area() > 0 else off(off(CS([vp]), -.004), .004)
N_VENT = 6
vents = U([place(ext(vent, -.1, .2, 'xz'), R=rot('y', 360 / N_VENT * i)) for i in range(N_VENT)])
lug_a = [math.radians(72 * i + 36) for i in range(5)]
hubm = rev([(0, .020), (.070, .020), (.074, .044), (.060, .052), (.034, .052), (.032, .044), (0, .044)], d=(0, 1, 0), n=48)
hubm -= U([cyl((.050 * math.sin(a), .035, .050 * math.cos(a)), (.050 * math.sin(a), .08, .050 * math.cos(a)), .0135, n=20) for a in lug_a])
wheel = U(rim, face - vents - cyl((0, .02, 0), (0, .2, 0), .066, n=48), hubm)
nuts = U([cyl((.050 * math.sin(a), .034, .050 * math.cos(a)), (.050 * math.sin(a), .054, .050 * math.cos(a)), .0095, .0085, 6) for a in lug_a])
cap = rev([(0, .058), (.062, .055), (.0652, .058), (.0645, .0625), (.050, .0665), (.026, .069), (0, .0695)], d=(0, 1, 0), n=48)
rotor = rev([(.036, 0), (.075, 0), (.077, -.004), (.077, -.034), (.1375, -.034), (.1375, -.044), (.080, -.044), (.070, -.006), (.036, -.006)], (0, .014, 0), (0, 1, 0), 72)
rotor += rev([(.082, 0), (.1375, 0), (.1375, .010), (.082, .010)], (0, -.048, 0), (0, 1, 0), 72)
rotor += U([place(M.cube([.006, .009, .050], True), rot('y', 10 * i) @ V(0, -.0341, .110), rot('y', 10 * i)) for i in range(36)])
drum = rev([(.036, 0), (.095, 0), (.112, -.006), (.128, -.014), (.130, -.066), (.136, -.068), (.136, -.074), (.114, -.074), (.114, -.012), (.036, -.008)], (0, .016, 0), (0, 1, 0), 64)
hubp = U(rev([(0, 0), (.066, 0), (.066, -.010), (.036, -.014), (.034, -.050), (.020, -.055), (0, -.055)], (0, .008, 0), (0, 1, 0), 40), cyl((0, .0, 0), (0, .030, 0), .030, n=32), *[cyl((.050 * math.sin(a), 0, .050 * math.cos(a)), (.050 * math.sin(a), .046, .050 * math.cos(a)), .0055, n=12) for a in lug_a])

for c, (x, y, s) in CORNERS.items():
    at = lambda m: place(m if s > 0 else mirror(m), (x, y, WZ))
    fr = c[0] == 'f'
    o = (0, .75 * s if fr else .85 * s, 0)
    P(f'tire_{c}', f'Tire, {cname[c]}', W, [(at(tire), 'rubber')], src='pub', ex=(0, 1.30 * s, 0), tag='spin', fn='The only part that touches the road. Drawn to the published 205/70R15 size.')
    P(f'wheel_{c}', f'Wheel, {cname[c]}', W, [(at(wheel), 'alu'), (at(cap), 'machined')], src='der', ex=(0, 1.02 * s, 0), tag='spin', fn='15-inch rim with six swept vents.', note='Diameter is published. The face is drawn from the owner’s reference photo; The right-hand wheels are assumed to mirror the left.')
    P(f'lugs_{c}', f'Lug nuts, {cname[c]}', W, [(at(nuts), 'chrome')], ex=(0, 1.62 * s, 0), tag='spin', fn='Five nuts clamp the wheel to the hub.')
    P(f'hub_{c}', f'Wheel hub and bearing, {cname[c]}', S_, [(at(hubp), 'machined')], ex=(0, (.42 if fr else .40) * s, 0), tag='spin', fn='Carries the wheel on a sealed bearing.')
    if fr:
        P(f'rotor_{c}', f'Brake rotor, {cname[c]}', B_, [(at(rotor), 'machined')], src='pub', ex=(0, .72 * s, 0), tag='spin', fn='Vented disc, drawn at the published 275 mm. Turns motion into heat.')
        ca = math.radians(-62)
        Rm = rot('y', math.degrees(ca))
        cal = (rev([(.092, .022), (.150, .022), (.150, -.078), (.092, -.078)], (0, 0, 0), (0, 1, 0), 64) - rev([(.080, -.002), (.1405, -.002), (.1405, -.052), (.080, -.052)], (0, 0, 0), (0, 1, 0), 64)) ^ place(M.cube([.150, .3, .2], True), Rm @ V(0, 0, .13), Rm)
        cal = cal.translate([0, 0, 0]) + place(M.cylinder(.030, .027, .027, 28), Rm @ V(0, -.050, .115), rot('x', 90))
        P(f'caliper_{c}', f'Brake caliper, {cname[c]}', B_, [(at(cal), 'alu_rough')], ex=(-.42, .62 * s, .10), fn='Hydraulic clamp. Pedal pressure pushes its piston out.')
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
top, low = V(.035, .640, .895), V(.006, TRF - .115, WZ + .150)
d = (top - low) / np.linalg.norm(top - low)
damper = U(cyl(low - d * .055, low + d * .225, .0265, n=28), rbox(low + V(0, .012, -.01), (.050, .040, .085), .008), rev([(.02, 0), (.080, .006), (.082, .014), (.078, .016), (.02, .010)], low + d * .165, d, 40))
LR('strut_f', 'Front strut damper', S_, [(damper, 'dark_steel'), (cyl(low + d * .22, top - d * .01, .011, n=20), 'chrome'), (pipe([low + d * t for t in np.linspace(.235, .34, 15)], .024, 16, smooth=False, ribs=.28), 'rubber')], ex=(-.10, .30, .30), fn='Shock absorber and upper steering pivot in one unit (MacPherson strut).')
LR('spring_f', 'Front coil spring', S_, [(coil(low + d * .180, top - d * .035, .066, .0062, 5.0, 10, 22), 'blue')], ex=(.18, .52, .46), fn='Carries the front corner of the van.')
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


for sd_, s, yi in (('r', 1, .34), ('l', -1, .285)):
    a, b = V(DX, s * yi, DZ), V(0, s * (TRF - .115), WZ)
    u = (b - a) / np.linalg.norm(b - a)
    g = [(U(cyl(a - u * .045, a + u * .03, .038, n=28), cyl(a, b, .0125, n=20), cyl(b - u * .02, b + u * .065, .040, .034, 28), cyl(b + u * .06, b + u * .125, .0135, n=20)), 'steel'), (U(boot(a + u * .03, u, .036, .017, .085), boot(b - u * .02, -u, .038, .017, .085)), 'rubber')]
    P(f'axle_{sd_}', f'CV axle, {"right" if s > 0 else "left"}', 'Transmission', g, ex=(.0, .62 * s, -.12), tag='spin', fn='Joints at both ends pass power to a wheel that is steering and bouncing at the same time.')
P('inter_shaft', 'Intermediate shaft', 'Transmission', [(U(cyl((DX, .005, DZ), (DX, .30, DZ), .0145, n=20), cyl((DX, .235, DZ), (DX, .262, DZ), .036, n=28)), 'steel')], ex=(.15, .34, -.20), tag='spin', fn='Extends the right output past the engine so both axles are nearly equal in length.')

# ---- rear suspension --------------------------------------------------------------------------------------------
tw = U(ext([(2.545, .300), (2.560, .375), (2.640, .375), (2.655, .300), (2.640, .300), (2.628, .360), (2.572, .360), (2.560, .300)], -.56, .56, 'xz', .003), *[M.batch_hull([cyl((2.42, s * .585, .335), (2.42, s * .655, .335), .036, n=28), rbox((2.60, s * .60, .335), (.09, .07, .08), .015)]) for s in (-1, 1)], *[M.batch_hull([rbox((2.60, s * .60, .335), (.09, .07, .08), .015), rbox((2.90, s * (TRR - .135), WZ), (.10, .055, .09), .015)]) for s in (-1, 1)],
       *[cyl((2.90, s * (TRR - .15), WZ), (2.90, s * (TRR - .070), WZ), .045, n=28) for s in (-1, 1)], *[rev([(.02, 0), (.072, 0), (.076, .012), (.070, .014), (.02, .006)], (2.79, s * .545, .345), (0, 0, 1), 36) for s in (-1, 1)], *[rbox((2.79, s * .580, .335), (.11, .09, .03), .010) for s in (-1, 1)], cyl((2.60, -.55, .325), (2.60, .55, .325), .011, n=16))
P('torsion_beam', 'Rear axle beam', S_, [(tw, 'dark_steel'), (both(cyl((2.42, .578, .335), (2.42, .662, .335), .020, n=20)), 'rubber')], ex=(0, 0, .12), fn='One flexible beam links both rear wheels and twists to act as the roll bar.', note='Layout is assumed from typical Toyota practice; not confirmed in a 2003 source.')
LR('spring_r', 'Rear coil spring', S_, [(coil((2.79, .545, .362), (2.79, .545, .575), .056, .0065, 5.0, 10, 22), 'blue')], ex=(-.10, .16, .34), fn='Carries the rear corner of the van and its cargo.')
LR('shock_r', 'Rear shock absorber', S_, [(U(cyl((3.00, .600, .305), (2.985, .600, .52), .026, n=26), cyl((3.0, .575, .300), (3.0, .625, .300), .017, n=20)), 'dark_steel'), (cyl((2.985, .60, .52), (2.965, .600, .70), .0085, n=16), 'chrome'), (rev([(0, 0), (.028, 0), (.030, .010), (0, .012)], (2.965, .600, .695), (0, 0, 1), 24), 'rubber')], ex=(.32, .20, .28), fn='Damps spring bounce by forcing oil through small valves.')

# ---- brake hydraulics -------------------------------------------------------------------------------------------
BX, BY, BZ = .245, -.385, .800
bo = rev([(0, 0), (.055, 0), (.118, .018), (.125, .045), (.118, .070), (.060, .088), (.030, .092), (0, .092)], (BX + .072, BY, BZ), (-1, 0, 0), 48)
P('booster', 'Brake booster', B_, [(bo, 'dark_steel')], ex=(-.10, -.20, 1.10), fn='Uses engine vacuum to multiply your pedal effort.')
mc = U(cyl((BX - .022, BY, BZ), (BX - .165, BY, BZ), .0185, n=24), rbox((BX - .03, BY, BZ), (.012, .085, .055), .004))
rv = U(rbox((BX - .095, BY, BZ + .052), (.125, .060, .055), .012), cyl((BX - .095, BY, BZ + .075), (BX - .095, BY, BZ + .098), .024, n=28))
P('master_cyl', 'Brake master cylinder and reservoir', B_, [(mc, 'alu'), (rv, 'reservoir'), (cyl((BX - .095, BY, BZ + .094), (BX - .095, BY, BZ + .108), .027, n=28), 'plastic')], ex=(-.42, -.24, 1.14), fn='Turns pedal force into hydraulic pressure for two separate circuits.')
P('abs', 'ABS actuator', B_, [(U(rbox((.05, -.545, .690), (.10, .075, .085), .008), cyl((.05, -.545, .73), (.05, -.545, .79), .028, n=26)), 'alu'), (rbox((.05, -.545, .640), (.105, .080, .025), .006), 'plastic')], ex=(-.22, -.62, .82), fn='Pulses brake pressure many times a second to stop a wheel locking.', note='Position is estimated.')
ln = lambda *p: pipe(p, .0026, 6, 5)
bl = U(ln((BX - .10, BY - .01, BZ - .02), (.10, -.50, .72), (.06, -.545, .70)), ln((.05, -.55, .65), (.10, -.52, .55), (.05, -.56, .45), (-.03, -.66, .40)), ln((.07, -.54, .65), (.31, -.40, .60), (.315, 0, .60), (.31, .42, .60), (.10, .53, .50), (-.03, .66, .40)),
       ln((.06, -.53, .65), (.32, -.36, .52), (.50, -.30, .385), (1.4, -.29, .372), (2.4, -.29, .372), (2.55, -.40, .39), (2.75, -.60, .40), (2.88, -.67, .36)), ln((.05, -.53, .65), (.32, -.345, .52), (.50, -.285, .385), (1.4, -.275, .372), (2.4, -.275, .372), (2.54, -.1, .392), (2.62, .35, .39), (2.75, .60, .40), (2.88, .67, .36)))
P('brake_lines', 'Brake lines', B_, [(bl, 'steel')], ex=(0, 0, .22), fn='Steel tubing that carries hydraulic pressure to all four corners.', note='Routing is estimated.')
P('parking_cable', 'Parking brake cables', B_, [(U(pipe([(.55, -.55, .42), (.9, -.33, .378), (1.6, -.10, .368), (2.2, -.14, .366), (2.6, -.48, .36), (2.86, -.68, .33)], .005, 8, 5), pipe([(1.6, -.095, .368), (2.2, .16, .366), (2.6, .48, .36), (2.86, .68, .33)], .005, 8, 5)), 'rubber')], ex=(0, 0, .16), fn='Pull the rear shoes on mechanically, independent of the hydraulics.')

# ---- exhaust ----------------------------------------------------------------------------------------------------
c1, c2 = COLL[-1], COLL[1]
fp = U(pipe([c1 - [0, 0, .04], c1 - [0, 0, .12], (-.44, .150, .235), (-.25, .120, .196), (.10, .070, .196), (.38, .030, .250), (.50, .015, .300)], .0245, 16, 6), pipe([c2 - [0, 0, .04], c2 - [0, .02, .13], (.21, .09, .285), (.36, .045, .272), (.47, .02, .296)], .0235, 16, 6), rbox(c1 - [0, 0, .047], (.09, .07, .010), .004), rbox(c2 - [0, 0, .047], (.09, .07, .010), .004))
X = lambda pid, name, geo, ex, **k: P(pid, name, F_, geo, ex=ex, **k)
X('front_pipe', 'Front exhaust pipe', [(fp, 'rust')], (-.05, 0, -.17), fn='Joins both banks into a single pipe under the engine.')
cat_ = lambda x: M.batch_hull([rbox((x, .008, .312), (.24, .125, .070), .030, 12), cyl((x - .165, .012, .306), (x + .165, .004, .318), .025, n=20)])
X('catalyst', 'Catalytic converter', [(cat_(.68), 'steel'), (rbox((.68, .008, .270), (.22, .14, .004), .002), 'shield')], (-.0, 0, -.12), fn='A coated honeycomb converts carbon monoxide, hydrocarbons and nitrogen oxides into cleaner gases.', note='Number and position of converters are estimated.')
o2 = [U(cyl(p, V(*p) + V(*q) * .045, .007, n=12), cyl(V(*p) + V(*q) * .012, V(*p) + V(*q) * .022, .011, n=6)) for p, q in (((-.485, .165, .37), (-.8, 0, .6)), ((.185, .13, .36), (.8, 0, .6)), ((.875, .004, .335), (0, .7, .7)))]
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
X('fuel_lines', 'Fuel lines', [(U(pipe([(1.785, .36, .372), (1.70, .20, .374), (1.60, -.06, .376), (1.45, -.18, .372), (1.2, -.18, .372), (.60, -.18, .385), (.335, -.20, .52), (.31, -.16, .72), (.10, -.03, .78), (-.05, .02, .775)], .0042, 8, 5), pipe([(1.795, .35, .372), (1.71, .21, .374), (1.61, -.05, .376), (1.45, -.168, .372), (1.2, -.168, .372), (.60, -.168, .385), (.33, -.188, .52), (.305, -.145, .72)], .0034, 8, 5)), 'steel')], (0, 0, .25), fn='Carry fuel forward to the injectors and vapor back.', note='Routing is estimated.')
X('canister', 'Charcoal canister', [(rbox((2.98, -.02, .415), (.20, .16, .085), .015), 'plastic')], (.0, .30, .20), fn='Traps fuel vapor and feeds it back to the engine later.', note='Position is estimated.')

# ---- cooling ----------------------------------------------------------------------------------------------------
K = lambda pid, name, geo, ex, **k: P(pid, name, C_, geo, ex=ex, **k)
core = lambda x, w, h, z, t, n, dz: U([box((x, 0, z - h / 2 + (i + .5) * h / n), (t, w, dz)) for i in range(n)])
rx, rz = -.690, .545
K('radiator', 'Radiator', [(core(rx, .70, .355, rz, .017, 34, .0030), 'alu'), (box((rx, 0, rz), (.006, .70, .355)), 'dark_steel'), (U(rbox((rx, 0, rz + .200), (.044, .74, .045), .010), rbox((rx, 0, rz - .200), (.044, .74, .045), .010)), 'plastic'), (U(cyl((rx, -.28, rz + .218), (rx, -.28, rz + .245), .020, n=24), cyl((rx, -.28, rz + .243), (rx, -.28, rz + .256), .030, n=24)), 'dark_steel'),
   (U(cyl((rx + .015, -.20, rz + .200), (rx + .065, -.20, rz + .200), .0165, n=20), cyl((rx + .015, .22, rz - .200), (rx + .065, .22, rz - .200), .0165, n=20)), 'plastic')], (-.62, 0, 0), fn='Sheds engine heat to the passing air.', note='Never open the cap on a hot engine.')
K('condenser', 'A/C condenser', [(core(rx - .042, .66, .33, rz, .012, 30, .0026), 'alu'), (U(box((rx - .042, 0, rz), (.004, .66, .33)), *[cyl((rx - .042, s * .335, rz - .17), (rx - .042, s * .335, rz + .17), .010, n=14) for s in (-1, 1)]), 'dark_steel')], (-.86, 0, 0), fn='Cools compressed refrigerant back to a liquid.')


def fan(y, r):
    c = V(-.632, y, rz)
    ring = rev([(r + .004, -.018), (r + .010, -.018), (r + .010, .018), (r + .004, .018)], c, (1, 0, 0), 56)
    bl = [place(M.batch_hull([rbox((r * .24, 0, 0), (.02, .035, .003), .001, 6), rbox((r * .95, .010, 0), (.012, .060, .003), .001, 6)]), c, frame((1, 0, 0)) @ rot('z', 360 / 7 * i) @ rot('x', 26)) for i in range(7)]
    return ring, U(bl, cyl(c - [.012, 0, 0], c + [.016, 0, 0], r * .27, n=28)), U(cyl(c + [.016, 0, 0], c + [.050, 0, 0], .034, n=28), *[rbox(c + [.020, 0, 0], (.008, 2 * r + .01, .012), .003, R=rot('x', q)) for q in (0, 60, 120)])


f1, f2 = fan(-.180, .145), fan(.180, .130)
shroud = (rbox((-.652, 0, rz), (.022, .70, .385), .008) - rbox((-.660, 0, rz), (.022, .685, .37), .006)) - U(cyl((-.8, -.180, rz), (-.5, -.180, rz), .149, n=48), cyl((-.8, .180, rz), (-.5, .180, rz), .134, n=48))
K('fan_shroud', 'Fan shroud', [(U(shroud, f1[0], f2[0]), 'plastic')], (-.44, 0, .02), fn='Makes the fans pull through the whole radiator core.')
P('fan_l', 'Radiator fan, left', C_, [(f1[1], 'black'), (f1[2], 'dark_steel')], ex=(-.27, -.06, .03), tag=dict(anim='fan', c=[-.632, -.180, rz]), fn='Electric fan for low speed and idle.')
P('fan_r', 'Radiator fan, right', C_, [(f2[1], 'black'), (f2[2], 'dark_steel')], ex=(-.27, .06, .03), tag=dict(anim='fan', c=[-.632, .180, rz]), fn='Second fan, mainly for the air conditioning.')
th = U(cyl((-.265, -.005, .655), (-.265, -.040, .655), .030, n=24), pipe([(-.265, -.038, .655), (-.285, -.055, .665), (-.32, -.06, .67)], .018, 14, 5))
K('thermostat', 'Water outlet and thermostat housing', [(th, 'alu')], (-.22, -.18, .86), fn='Stays shut until the engine warms, then lets coolant reach the radiator.', note='Position is estimated.')
K('hose_upper', 'Upper radiator hose', [(pipe([(-.315, -.06, .67), (-.42, -.075, .700), (-.54, -.17, .755), (-.625, -.20, .745)], .0185, 16, 6), 'rubber')], (-.42, -.05, .55), fn='Hot coolant from engine to radiator.')
K('hose_lower', 'Lower radiator hose', [(pipe([(-.625, .22, .345), (-.56, .23, .345), (-.46, .22, .30), (-.38, .30, .42), (-.30, .385, .50), (-.215, .388, .555)], .0185, 16, 6), 'rubber')], (-.42, .20, .10), fn='Cooled coolant back to the water pump.')
K('heater_hoses', 'Heater hoses', [(U(pipe([(-.16, -.01, .66), (.00, -.06, .69), (.18, -.05, .72), (.33, -.05, .72)], .010, 12, 6), pipe([(-.18, .02, .64), (.02, -.09, .655), (.18, -.09, .68), (.33, -.09, .68)], .010, 12, 6)), 'rubber')], (.12, 0, .90), fn='Send hot coolant to the heater core behind the dash.')
K('overflow', 'Coolant reservoir', [(U(rbox((-.560, .555, .705), (.18, .075, .15), .018)), 'reservoir'), (rbox((-.560, .555, .672), (.172, .068, .075), .015), 'coolant'), (cyl((-.560, .555, .778), (-.560, .555, .800), .022, n=24), 'plastic')], (-.30, .45, .75), fn='Takes up coolant as it expands and returns it as it cools.', note='One parts guide places it on the passenger side.')
K('washer', 'Washer fluid tank', [(U(rbox((-.50, -.690, .500), (.22, .11, .20), .025), pipe([(-.44, -.675, .59), (-.42, -.640, .70), (-.42, -.625, .79)], .017, 14, 5)), 'reservoir'), (cyl((-.42, -.625, .79), (-.42, -.625, .806), .024, n=24), 'blue')], (-.35, -.62, .15), fn='Windshield washer fluid.', note='Position is estimated.')
P('ps_reservoir', 'Power steering reservoir', S_, [(U(cyl((-.02, .500, .690), (-.02, .500, .775), .034, n=28)), 'reservoir'), (cyl((-.02, .500, .775), (-.02, .500, .795), .029, n=24), 'plastic'), (pipe([(-.02, .485, .695), (.0, .45, .665), (.035, .405, .665)], .009, 10, 5), 'rubber')], ex=(.10, .42, .90), fn='Holds the hydraulic fluid for the steering.', note='Position is estimated.')
K('ac_lines', 'A/C refrigerant lines', [(U(pipe([(AC_[0] + .02, .33, .45), (-.52, .43, .55), (-.60, .47, .70), (-.40, .50, .80), (.05, .50, .83), (.33, .30, .82)], .0085, 10, 5), pipe([(AC_[0] - .01, .35, .45), (-.54, .40, .46), (-.68, .39, .50), (-.732, .335, .60)], .006, 10, 5)), 'alu')], (-.05, .26, .72), fn='Carry refrigerant between compressor, condenser and evaporator.', note='Routing is estimated.')

# ---- air intake -------------------------------------------------------------------------------------------------
AX, AY, AZ = -.170, -.440, .755
P('airbox', 'Air cleaner box', F_, [(U(rbox((AX, AY, AZ - .045), (.27, .20, .10), .018), pipe([(AX - .12, AY, AZ - .06), (AX - .27, AY + .05, AZ + .0), (AX - .42, AY + .07, AZ + .03)], [.040, .034, .036], 18, 6)), 'plastic'), (rbox((AX, AY, AZ + .042), (.27, .20, .066), .020), 'plastic'), (U([rbox((AX + q, AY + w * .098, AZ + .006), (.014, .010, .035), .003) for q in (-.09, .09) for w in (-1, 1)]), 'steel')], ex=(-.25, -.45, .95), fn='Holds the engine air filter.', note='Position follows common Toyota V6 layouts; not checked.')
pl = U([box((AX - .115 + i * .0105, AY, AZ + .006), (.0035, .165, .030)) for i in range(23)])
P('air_filter', 'Engine air filter', F_, [(pl, 'filter'), (rbox((AX, AY, AZ + .006), (.255, .185, .012), .004) - box((AX, AY, AZ), (.235, .165, .1)), 'rubber')], ex=(-.25, -.45, 1.24), fn='Pleated paper that stops grit reaching the cylinders. A wear item.')
P('intake_hose', 'Intake hose and air flow meter', F_, [(pipe([V(AX + .10, AY + .10, AZ + .045) * (1 - t)**2 + 2 * t * (1 - t) * V(XC + .055, -.26, .858) + t**2 * V(XC + .035, -.072, .866) for t in np.linspace(0, 1, 25)], .035, 20, smooth=False, ribs=.09), 'rubber'), (U(cyl((AX + .085, AY + .045, AZ + .045), (AX + .105, AY + .115, AZ + .050), .037, n=28), rbox((AX + .095, AY + .08, AZ + .090), (.030, .036, .024), .005)), 'plastic')], ex=(-.12, -.34, 1.10), fn='The meter measures incoming air so the computer can match it with fuel.')

# ---- electrical -------------------------------------------------------------------------------------------------
Q = lambda pid, name, geo, ex, **k: P(pid, name, L_, geo, ex=ex, **k)
QX, QY, QZ = -.500, -.455, .660
Q('battery', 'Battery', [(rbox((QX, QY, QZ), (.250, .170, .180), .008), 'plastic'), (rbox((QX, QY, QZ + .097), (.252, .172, .020), .006), 'dark_steel'), (cyl((QX - .09, QY + .055, QZ + .105), (QX - .09, QY + .055, QZ + .125), .009, n=18), 'machined'), (cyl((QX + .09, QY + .055, QZ + .105), (QX + .09, QY + .055, QZ + .125), .0095, n=18), 'machined'), (rbox((QX, QY - .0865, QZ), (.17, .002, .09), .001), 'yellow')], (-.55, -.40, .60), fn='Stores the energy that cranks the engine.', note='Position follows common Toyota V6 layouts; not checked.')
Q('battery_tray', 'Battery tray and clamp', [(U(rbox((QX, QY, QZ - .100), (.27, .19, .014), .005), rbox((QX, QY, QZ + .112), (.018, .19, .008), .003), cyl((QX, QY - .095, QZ - .1), (QX, QY - .095, QZ + .125), .004, n=10), cyl((QX, QY + .095, QZ - .1), (QX, QY + .095, QZ + .125), .004, n=10)), 'dark_steel')], (-.42, -.36, .36), fn='A loose battery vibrates itself to death. The clamp matters.')
cab = lambda pts, r=.0065: pipe(pts, r, 10, 5)
Q('battery_cables', 'Battery cables', [(U(cab([(QX + .09, QY + .055, QZ + .118), (QX + .14, QY + .10, QZ + .11), (-.38, -.24, .62), (-.375, -.165, .492)]), rbox((QX + .09, QY + .055, QZ + .118), (.034, .028, .018), .005)), 'coolant'), (U(cab([(QX - .09, QY + .055, QZ + .118), (QX - .12, QY - .02, QZ + .11), (QX - .13, QY - .12, QZ + .0), (-.55, -.555, .55)]), rbox((QX - .09, QY + .055, QZ + .118), (.034, .028, .018), .005)), 'loom')], (-.45, -.30, .90), fn='Heavy cables to the starter and the body ground.')
Q('fuse_box', 'Engine bay fuse and relay box', [(rbox((-.315, -.560, .735), (.095, .095, .085), .010), 'plastic'), (rbox((-.315, -.560, .790), (.100, .100, .030), .010), 'black')], (-.30, -.60, .95), fn='Protects and switches the high-current circuits.', note='Position is estimated.')
Q('fuses', 'Fuses and relays', [(U([rbox((-.350 + i * .014, -.590 + j * .022, .782), (.005, .014, .014), .001, 6) for i in range(3) for j in range(3)]), 'coolant'), (U([rbox((-.350 + i * .014, -.522, .782), (.005, .014, .014), .001, 6) for i in range(3)]), 'blue'), (U([rbox((-.292, -.590 + j * .030, .785), (.024, .024, .022), .003, 6) for j in range(3)]), 'dark_steel')], (-.30, -.60, .82), fn='Each fuse melts before its wire can.')
Q('ecu', 'Engine computer', [(rbox((.52, .43, .74), (.035, .20, .15), .004), 'alu'), (rbox((.500, .43, .675), (.03, .17, .022), .004), 'white')], (.0, .30, 1.10), fn='Reads the sensors and sets spark and fuel for every combustion event.', note='Position is estimated: behind the glovebox.')
run = [cab([(.33, .20, .80), (.12, .34, .70), (.05, .36, .82), (-.10, .36, .82)], .0085), cab([(-.10, .36, .82), (-.30, .385, .80), (-.335, .30, .785), (-.335, .05, .785), (-.30, -.10, .72), (-.32, -.50, .72)], .009), cab([(.33, .18, .80), (.10, .33, .80), (.08, .05, .80), (.05, -.12, .74), (-.30, -.50, .74)], .008),
       cab([(-.32, -.58, .70), (-.55, -.62, .72), (-.74, -.56, .74), (-.76, 0, .755), (-.74, .56, .74), (-.60, .66, .74)], .0075), cab([(-.30, -.10, .72), (-.35, -.02, .58), (-.42, .12, .56), (-.45, .33, .62)], .006)]
run += [cab([(-.335, CY, .785), (-.375, CY, .79)], .004) for CY in (.297, .192, .087)] + [cab([(.08, CY, .80), (.045, CY, .79)], .004) for CY in (.33, .23, .125)]
Q('harness_engine', 'Engine wiring harness', [(U(run), 'loom')], (-.10, 0, 1.28), fn='Connects the engine computer to every sensor, coil and injector.', note='Routing is estimated.')
fl = [cab([(.40, s * .70, .62), (.50, s * .795, .425), (1.5, s * .80, .415), (2.5, s * .78, .420), (2.62, s * .70, .52), (3.3, s * .72, .52), (3.72, s * .74, .82)], .009) for s in (-1, 1)] + [cab([(.42, -.66, .82), (.46, -.3, .84), (.46, .3, .84), (.42, .66, .82)], .012)]
Q('harness_body', 'Body wiring harness', [(U(fl), 'loom')], (0, 0, .82), fn='Runs along both sills to the lights, doors and rear accessories.', note='Routing is estimated.')
hn = lambda y: U(rev([(0, 0), (.042, 0), (.044, .010), (.030, .022), (0, .026)], (-.800, y, .50), (-1, 0, 0), 32), rbox((-.785, y, .53), (.006, .016, .08), .002))
Q('horns', 'Horns', [(U(hn(-.11), hn(.11)), 'dark_steel')], (-.98, 0, .30), fn='A high and a low note, sounded together.', note='Position is estimated.')
wm = U(cyl((.23, .20, 1.005), (.23, .20, 1.045), .030, n=24), rbox((.23, .235, 1.02), (.06, .05, .03), .008), pipe([(.23, .20, 1.045), (.22, 0, 1.050), (.22, -.50, 1.050)], .006, 8, smooth=False))
Q('wiper_motor', 'Wiper motor and linkage', [(wm, 'dark_steel')], (-.10, 0, 1.40), fn='Turns motor rotation into a sweep for both arms.', note='Position is estimated.')


def glass_pt(y, z):
    """Point on the windshield at height z (centre line of the fitted skin, swept back toward the sides)."""
    return V(np.interp(z, [1.133, 1.240, 1.372], [.200, .392, .630]) + .205 * y * y, y, z - .010 * y * y)


def wiper(y0, y1):
    a = glass_pt(y0, 1.133) + V(-.035, 0, -.022)
    bl = [glass_pt(y1 - .29 + .58 * t, 1.150 + .030 * t) + V(-.010, 0, .012) for t in np.linspace(0, 1, 9)]
    return U(cyl(a - [0, 0, .02], a + [0, 0, .012], .012, n=16), pipe([a + [0, 0, .008], a * .5 + bl[4] * .5 + [-.010, 0, .016], bl[4] + [-.006, 0, .010]], .0055, 8), pipe(bl, .0045, 8, 3))


Q('wipers', 'Windshield wipers', [(U(wiper(-.55, -.27), wiper(-.03, .30)), 'black')], (-.52, 0, 2.02), fn='Sweep the windshield. The rubber edges are a wear item.')

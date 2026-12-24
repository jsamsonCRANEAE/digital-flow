"""Variable valve timing: the controller on the rear end of each intake camshaft, opened up, and the oil valve, camshaft sensor, filter and rear cover on each head.
Toyota shows all of it only for the 3.3 liter 3MZ-FE (RM1088E 14-7 to 14-28, DR012N EG-41 and EG-52 to EG-55). Shapes follow those drawings; no size inside the controller or the valve is published."""
from cams import *
from fittings import socket_, spring_wire

asm('controller', 'Valve timing controller', 'Drum on the rear end of each intake camshaft. The exhaust camshaft drives its housing; oil pressure swings the vane inside, and with it the camshaft, about 30 degrees.', unit=True,
    places=[np.eye(4), HF[-1] @ GEAR_AT(-1, -1) @ xf(R=rot('z', 180)) @ np.linalg.inv(HF[1] @ GEAR_AT(1, -1))], note='The same controller sits on both intake camshafts.')
asm('vvt', 'Valve timing oil valves and sensors', 'On each head: a valve that sends oil to the controller, a sensor that watches the camshaft, a small oil filter and a cover at the rear.')

# ---- controller. z runs to the rear from the front face of the gears, x points at the exhaust camshaft ----
G = HF[1] @ GEAR_AT(1, -1)
Z1, Z2, Z3 = .0190, .0390, .0432                               # end of the gear, of the oil chambers, and of the housing
RC, RD, RH_, RV = .0381, .0445, .0220, .0238                   # chamber, outside of the drum, ends of the vane hub, hub in the chambers
WALL, ARM_ = 19.9, 25                                            # half the angle of the housing's three inward walls and of the vane's three arms: leaves the 30 degrees of travel
W3 = [30 + 120 * i for i in range(3)]                          # the walls
A3 = [a - WALL - ARM_ - .1 for a in W3]                        # the arms, at rest on the late side
BOLT_R, PIN_X = .0300, .0312
add = lambda *q: CS.batch_boolean([c for x in q for c in (x if isinstance(x, list) else [x])], m3.OpType.Add)
wedge = lambda r0, r1, a, n=9: CS([[(r * math.cos(q), r * math.sin(q)) for r, qs in ((r1, np.radians(np.linspace(-a, a, n))), (r0, np.radians(np.linspace(a, -a, n)))) for q in qs]])
soft = lambda c, r: c.offset(-r, m3.JoinType.Round, 2., 20).offset(2 * r, m3.JoinType.Round, 2., 20).offset(-r, m3.JoinType.Round, 2., 20)
hole3 = lambda r, z0, z1: [cyl((*polar(BOLT_R, a), z0), (*polar(BOLT_R, a), z1), r, n=24) for a in W3]

g = gear(.0004, Z1, -1, half=True) - turn([(0, 0), (.0226, 0), (.0226, .0029), (RH_ + .00004, .0029), (RH_ + .00004, .03), (0, .03)], n=72) - turn([(.0240, 0), (.0365, 0), (.0362, .0024), (.0243, .0024)], n=72)
g -= U(hole3(.0056, -.001, .0075), hole3(.0032, 0, .03), [cyl((x, y, -.001), (x, y, .0010), .0010, n=14) for x, y in ((.0374, .0017), (.0374, -.0017), (-.0374, 0))])
L('ctl_gear', 'Controller driven gear', 'controller', [(g, 'steel')], G, out=-.0450, book='vvt/ctl_housing', fits='ctl_bolt', src='der', fn='The exhaust camshaft’s gear turns it, and the housing with it.', note='40 teeth, equal to the drive gear, on the distance between the camshafts. The play between the teeth is 0.15 mm (book 0.020 to 0.200). The marks and three bolts are as Toyota draws them. The rest is by eye.')

h = turn([(0, Z1), (RD - .0006, Z1), (RD, Z1 + .0006), (RD, Z3 - .0012), (RD - .0012, Z3), (0, Z3)], n=96) - turn([(0, Z2 - .001), (RH_ + .00005, Z2 - .001), (RH_ + .00005, .05), (0, .05)], n=72)
h -= ext(soft(add(CS.circle(RC, 96) - add([wedge(.001, .05, WALL).rotate(q) for q in W3]), CS.circle(RV + .00005, 72)), .0012), Z1 - .001, Z2, 'xy')
h -= U([screwhole((*polar(BOLT_R, a), Z1), (0, 0, -1), .006, .0150, G) for a in W3], rbox((RD + .0004, 0, Z1 + .0052), (.0040, .0086, .0090), .0016, 6).rotate([0, 0, 75]), cyl((*polar(PIN_X, A3[0]), Z2 - .001), (*polar(PIN_X, A3[0]), Z2 + .0024), .0040, n=28), ext([polar(r, a) for r, s in ((PIN_X + .0010, 1), (PIN_X - .0010, -1)) for a in np.linspace(A3[0] + ARM_ / 2 - s * ARM_ / 2, A3[0] + ARM_ / 2 + s * ARM_ / 2, 7)], Z2 - .001, Z2 + .0013, 'xy'))      # with a shallow groove that brings oil from the early side to the lock pin
L('ctl_housing', 'Controller housing', 'controller', [(h, 'steel')], G, out=.0830, fits='ctl_bolt', src='est', fn='Three walls reach inward and make three oil chambers. One arm of the vane sits in each.', note='Drum, three walls and the flat window outside follow Toyota’s cut drawing. All sizes are by eye.')
L('ctl_bolt', 'Controller bolt', 'controller', [(screwbolt(.006, .0245, threaded=.0135, head='cap', h=.0055, n=14), 'dark_steel')], [G @ xf((*polar(BOLT_R, a), .0075), z=(0, 0, -1)) for a in W3], out=.0850, thread=(.006, .001, .0135), fits='ctl_gear ctl_housing', src='est', fn='Three hold the gear and the housing together.', note='Toyota shows three on the gear face and says never to undo them. Sizes by eye.')

v = turn([(0, .0027), (RH_ - .0004, .0027), (RH_, .0031), (RH_, Z1 + .0002), (0, Z1 + .0002)], n=72) + ext(soft(add(CS.circle(RV, 72), [wedge(RV - .002, RC - .00006, ARM_).rotate(q) for q in A3]), .0010), Z1 + .00003, Z2 - .00003, 'xy') + turn([(0, Z2 - .0002), (RH_, Z2 - .0002), (RH_, .0430), (RH_ - .0004, .0434), (0, .0434)], n=72)
SA = [a + (16 if i == 0 else 0) for i, a in enumerate(A3)]      # the seals; the first stands beside the lock pin
pn = polar(PIN_X, A3[0])
v -= U(cyl((0, 0, 0), (0, 0, .06), NOSE_R + .00002, n=64), box((*polar(PIN_R, PIN_A(1)), .0040), (.0030, .0042, .0032)), [box((RC - .0015, 0, (Z1 + Z2) / 2), (.0050, .0022, .03)).rotate([0, 0, a]) for a in SA], cyl((*pn, Z1 + .0022), (*pn, Z2 + .001), .0048, n=32), cyl((*pn, Z1 - .001), (*pn, Z1 + .003), .0012, n=12))
for q, z0, z1, z2 in ((1, NOSE_Z[0], .0240, Z2 + .001), (-1, NOSE_Z[1], .0340, .0355)):      # early and late side: groove round the camshaft, three ways along the hub from its front face, which the shoulder of the camshaft shuts, a hole out of each beside an arm, and a slot in the arm that lets the oil in when it lies against the wall
    way_ = lambda r, a, z: V(*polar(r, a + q * (ARM_ + 2)), z)
    v -= U(turn([(NOSE_R - .001, z0 - .0012), (NOSE_R + .0012, z0 - .0012), (NOSE_R + .0012, z0 + .0012), (NOSE_R - .001, z0 + .0012)], n=64),
           [m for a in A3 for m in (cyl(way_(.0202, a, 0), way_(.0202, a, z1 + .0008), .0011, n=16), cyl(way_(.0172, a, z0), way_(.0202, a, z0), .0011, n=16), cyl(way_(.0202, a, z1), way_(RV + .004, a, z1), .0012, n=16), box((.0282, 0, (z1 - .0014 + z2) / 2), (.0096, .0022, z2 - z1 + .0014)).rotate([0, 0, a + q * ARM_]))])
L('ctl_vane', 'Controller vane', 'controller', [(v, 'machined')], G, out=.0250, fits='ctl_lock_pin', src='est', fn='Three arms on a hub that is fixed to the camshaft. Oil on one side or the other turns it in the housing.', note='Shape from Toyota’s cut drawing. The arms are as wide as they must be to leave the 30 degrees of turn that Toyota’s book gives. Two grooves in the hub lie over the two holes of the camshaft, and three ways lead from each to one side of the arms, as the scheme on DR012N EG-55 has it; where they run is by eye. Sizes are by eye.')
side3 = lambda d: [G[:3, 2] * .0250 + G[:3, :3] @ V(*polar(d, a), 0) for a in SA]
L('ctl_seal', 'Vane seal', 'controller', [(rbox((.0002, 0, 0), (.0016, .0019, Z2 - Z1 - .0010), .0004, 4), 'black')], [G @ xf((*polar(RC - .00115, a), (Z1 + Z2) / 2), R=rot('z', a)) for a in SA], out=side3(.0250), via=[side3(0)], fits='ctl_vane ctl_seal_spring', src='est', fn='Keeps oil from slipping past the tip of a vane arm.', note='Toyota draws one. One for each arm is assumed. Sizes by eye.')
bow_ = lambda z: -.0002 - .0014 * (1 - (z / .0084) ** 2)
leaf = U([M.batch_hull([box((bow_(z), 0, z), (.00022, .0017, .0002)) for z in (a * .0014, (a + 1) * .0014)]) for a in range(-6, 6)])
L('ctl_seal_spring', 'Vane seal spring', 'controller', [(leaf, 'steel')], [G @ xf((*polar(RC - .00188, a), (Z1 + Z2) / 2), R=rot('z', a)) for a in SA], out=side3(.0150), via=[side3(0)], book='vvt/ctl_seal', fits='ctl_vane ctl_seal', src='est', fn='A bent leaf that presses the seal outward.', note='Shape from Toyota’s small drawing. Sizes by eye.')
LP = G @ xf((*pn, Z2 - .0140))
L('ctl_lock_pin', 'Lock pin', 'controller', [(turn([(0, 0), (.00475, 0), (.00475, .0100), (.0040, .0108), (.0038, .0150), (.0032, .0160), (0, .0160)], n=32) - turn([(0, -.001), (.0033, -.001), (.0033, .0090), (0, .0110)], n=24), 'steel')], LP, out=.0580, via=[.0250], fits='ctl_vane', src='est', fn='Locks the vane to the housing while the engine starts, until oil pressure pushes it back.', note='Hollow, stepped pin as in Toyota’s section. Sizes by eye.')
L('ctl_lock_spring', 'Lock pin spring', 'controller', [(spring_wire(.0025, .00035, -.0027, .0088, 7, n=7, seg=14), 'machined')], LP, out=.0467, via=[.0250], fits='ctl_vane ctl_lock_pin', src='est', fn='Pushes the lock pin into its hole in the housing.', note='By eye.')

plate3 = add(CS.circle(.0262, 72), [CS([[(.02, -.0032), (.0460, -.0032), (.0462, 0), (.0460, .0032), (.02, .0032)]]).rotate(a) for a in (0, 120, 240)]) - CS.circle(.01655, 64)
L('vvt_rotor', 'Camshaft timing rotor', 'controller', [(ext(off(plate3, -.0002), .0434, .0450, 'xy') + ext(plate3, .0436, .0448, 'xy'), 'dark_steel')], G, out=.0870, book='vvt/rotor', src='est', fn='A thin plate with three points. The camshaft sensor counts them as they pass.', note='Three points 120 degrees apart (DR012N EG-41). It sits behind the drum, under the lock nut, as RM1088E 14-28 draws it. Sizes by eye.')
nut_ = cyl((0, 0, .0450), (0, 0, .0540), .046 / math.sqrt(3), n=6) ^ turn([(0, .0450), (.0236, .0450), (.0270, .0466), (.0270, .0524), (.0236, .0540), (0, .0540)], n=72)
nut_ -= LEFT(.0434, .0556, True) + turn([(0, .0440), (NUT_D / 2 + .0008, .0440), (NUT_D / 2 - .0012, .0468), (0, .0468)], n=64) + turn([(0, .0522), (NUT_D / 2 - .0012, .0522), (NUT_D / 2 + .0006, .0541), (0, .0541)], n=64)
L('lock_nut', 'Controller lock nut', 'controller', [(nut_.translate([0, 0, -.0450]), 'dark_steel')], G @ xf((0, 0, .0450)), out=.0930, thread=(NUT_D, -NUT_P, .0090), src='der', fn='Holds the controller on the camshaft. It has a left-hand thread.', note='46 mm across the flats and the left-hand thread are Toyota’s, for the 3.3 liter engine. Thread size and height are by eye.')

step('controller', 'lock_nut', 'Clamp the camshaft by its hexagon and undo the lock nut clockwise: it has a left-hand thread.', back='Oil the threads and tighten a new lock nut counterclockwise.', tool='46 mm socket, vise', torque=(150, ''), care='Use a socket only. Other tools bend the timing rotor.', src='RM1088E 14-14, 14-28 (3.3 liter engine)')
step('controller', 'vvt_rotor', 'Lift off the timing rotor.', back='Lay the timing rotor on the controller.', src='RM1088E 14-28')
step('controller', 'ctl_bolt', 'Slide the controller off the camshaft. To look inside, undo the three bolts on the gear face.', back='With the lock pin in its hole, tighten the three bolts, then slide the controller on with its groove over the pin of the camshaft.', care='For learning only. Toyota says never to undo these bolts and replaces the controller whole.', src='RM1088E 14-14, 14-28')
step('controller', 'ctl_gear', 'Lift the driven gear off the housing.', back='Set the driven gear on the housing.')
step('controller', 'ctl_housing', 'Lift the housing off the vane.', back='Slip the housing over the vane and press the seals in.')
step('controller', ['ctl_seal', 'ctl_seal_spring'], 'Lift the seals and their springs out of the arms.', back='Set springs and seals into the grooves of the arms.')
step('controller', ['ctl_lock_pin', 'ctl_lock_spring'], 'Draw the lock pin and its spring out of the vane.', back='Push the spring and the lock pin into the vane.')
step('controller', 'ctl_vane', 'That leaves the vane.', back='Start with the clean vane.')

# ---- oil control valve: z out of the head, x up ----
both_ = lambda f: [HF[b] @ f(b) for b in (1, -1)]
OV = both_(lambda b: xf(h_(b, -.0856, LAST[b] - .1460, S1 - .0600), z=(-b, 0, 0), x=(0, 0, 1)))
PORT = (-.0354, -.0304, -.0246, -.0190, -.0136)                # ring grooves: drain, early side, oil in, late side, drain
prof = [(0, -.0535), (.0060, -.0535), (.0066, -.0529), (.0066, -.0450), (.0080, -.0444)] + [q for z in PORT for q in ((.0080, z - .0018), (.0061, z - .0014), (.0061, z + .0014), (.0080, z + .0018))] + [(.0080, -.0066), (.0066, -.0064), (.0066, -.0042), (.0080, -.0040), (.0080, 0), (.0108, .0002), (.0108, .0024), (0, .0024)]
sl_ = turn(prof, n=48) - U(cyl((0, 0, -.0520), (0, 0, .01), .00430, n=36), cyl((0, 0, -.06), (0, 0, -.05), .0020, n=16), [rbox((q * .0060, 0, z), (.0060, .0070, .0022), .0006, 4) for z in PORT for q in (1, -1)])
# apart, the front valve goes 200 mm further than the rear one, because their axes cross over the middle of the engine
L('ocv_sleeve', 'Oil valve sleeve', 'vvt', [(sl_, 'machined')], OV, out=[.0600, .0600 + .2000], fits='ocv_body', src='est', fn='Fixed tube with ring grooves: oil comes in at the middle one and leaves to the early or the late side, or back to the pan.', note='Profile from Toyota’s section (DR012N EG-54), set to a 16 mm sleeve by eye.')
SPOOL = [(0, -.0510), (.0014, -.0510), (.0014, -.0440), (.0026, -.0424), (.0026, -.0410), (.00427, -.0406), (.00427, -.0374), (.0026, -.0368), (.0026, -.0304), (.00427, -.0298), (.00427, -.0270), (.0026, -.0264), (.0026, -.0190), (.00427, -.0184), (.00427, -.0156), (.0026, -.0150), (.0026, -.0090), (.00427, -.0084), (.00427, -.0010), (.0034, .0016), (.0034, .0050), (0, .0050)]      # at rest: oil goes to the late side. Pushed in by STROKE_: to the early side
STROKE_ = .0040
L('ocv_spool', 'Spool valve', 'vvt', [(turn(SPOOL, n=36), 'steel')], OV, out=[.1430, .1430 + .2000], fits='ocv_sleeve', src='est', fn='Rod that slides in the sleeve and opens one oil path or the other.', note='Shape from Toyota’s section. Sizes by eye.')
L('ocv_spring', 'Spool spring', 'vvt', [(spring_wire(.0030, .0004, -.0519, -.0411, 4, n=7, seg=14), 'machined')], OV, out=[.1270, .1270 + .2000], fits='ocv_sleeve ocv_spool', src='est', fn='Pushes the spool to the late position when no current flows.', note='By eye, from Toyota’s section.')
L('ocv_plunger', 'Oil valve plunger', 'vvt', [(turn([(0, .0052), (.0019, .0052), (.0019, .0165), (.0042, .0170), (.0042, .0300), (.0036, .0306), (0, .0306)], n=32), 'steel')], OV, out=[.1500, .1500 + .2000], fits='ocv_coil', src='est', fn='Steel core that the coil pulls against the spool.', note='Shape from Toyota’s section. Sizes by eye.')
bob = turn([(.0046, .0062), (.0112, .0062), (.0112, .0074), (.0064, .0076), (.0064, .0326), (.0112, .0328), (.0112, .0340), (.0046, .0340)], n=48)
wind = turn([(.0064, .0074)] + [(.0106 + .0003 * (i % 2), .0077 + i * .0248 / 36) for i in range(37)] + [(.0064, .0328)], n=48) - bob
L('ocv_coil', 'Oil valve coil', 'vvt', [(bob, 'black'), (wind, 'copper')], OV, out=[.1820, .1820 + .2000], fits='ocv_body', src='est', fn='Current from the engine computer turns it into a magnet that moves the plunger.', note='From Toyota’s section. Sizes by eye.')
u_ = V(*polar(1, 50), 0)
can = turn([(0, .0026), (.0119, .0026), (.0122, .0030), (.0122, .0378), (.0112, .0388), (0, .0388)], n=56) - turn([(0, .0020), (.0114, .0020), (.0114, .0344), (.0050, .0346), (.0050, .0360), (0, .0360)], n=48)
sock, pins = socket_(2, .0150, .0120, back=.0060)
C_, NR = xf(u_ * .0390 + V(0, 0, .0310), z=u_, x=(0, 0, 1)), np.column_stack([u_, np.cross((0, 0, 1), u_), (0, 0, 1)])
neck = M.batch_hull([rbox(u_ * d + V(0, 0, .0310), (.0040, w, .0120), .0015, 5, NR) for d, w in ((.0120, .0170), (.0205, .0140))]) - cyl((0, 0, .02), (0, 0, .05), .01205, n=56)
ear_ = M.batch_hull([cyl((0, 0, .0026), (0, 0, .0050), .0122, n=40), cyl((.0300, 0, .0026), (.0300, 0, .0050), .0078, n=32)]) + cyl((.0300, 0, .0001), (.0300, 0, .0050), .0070, n=32) - cyl((.0300, 0, -.01), (.0300, 0, .01), .0033, n=24) - cyl((0, 0, 0), (0, 0, .01), .0118, n=48)
L('ocv_body', 'Oil valve housing', 'vvt', [(can + ear_, 'steel'), (put(sock, C_) + neck, 'black'), (put(pins, C_), 'brass')], OV, out=[.2230, .2230 + .2000], book='vvt/ocv', fits='ocv_sleeve ocv_coil', src='est', fn='Holds coil and connector and bolts the valve to the head.', note='One mounting ear and an upright connector, as Toyota draws them. Sizes by eye.')
L('ocv_oring', 'Oil valve O-ring', 'vvt', [(oring(.0073, .0009, n=40, k=10).translate([0, 0, -.0063]), 'rubber')], OV, out=[.0743, .0743 + .2000], fits='ocv_sleeve', flex='ocv_sleeve', src='est', fn='Seals the valve in the head.', note='Place from Toyota’s section. Size by eye.')
L('ocv_bolt', 'Oil valve bolt', 'vvt', [(screwbolt(.006, .0125, n=12), 'dark_steel')], [T @ xf((.0300, 0, .0050)) for T in OV], out=.0400, thread=(.006, .001, .0070), src='est', fn='Holds the oil control valve.', note='8 N·m is Toyota’s, for the 3.3 liter engine. Size by eye.')

# ---- camshaft sensor: z out of the head, x toward the timing end ----
SN = both_(lambda b: xf(h_(b, *SENS(b, .0830)), z=h_(b, *SENS(b, .0830)) - h_(b, *SENS(b, .0100)), x=(0, 1, 0)))
c_, p_ = socket_(2, .0150, .0120, back=.0070)
S_ = xf((-.0020, 0, .0300))
sb = U(turn([(0, -.0360), (.0050, -.0360), (.0056, -.0354), (.0056, -.0180), (.0078, -.0174), (.0078, -.0100), (.0064, -.0098), (.0064, -.0070), (.0078, -.0068), (.0078, .0002), (.0100, .0004), (.0100, .0080), (0, .0080)], n=40), put(c_, S_), rbox((-.0020, 0, .0090), (.0120, .0150, .0060), .002, 6))
pl_ = M.batch_hull([cyl((0, 0, .0002), (0, 0, .0030), .0108, n=36), cyl((.0165, 0, .0002), (.0165, 0, .0030), .0072, n=32)]) - cyl((.0165, 0, -.01), (.0165, 0, .01), .0033, n=24)
L('vvt_sensor', 'Camshaft position sensor', 'vvt', [(sb - pl_, 'plastic'), (cyl((0, 0, -.0364), (0, 0, -.0300), .0028, n=24) - sb, 'steel'), (pl_, 'steel'), (put(p_, S_), 'brass')], SN, out=.0700, fn='A coil and magnet that send three pulses for each turn of the intake camshaft.', note='Round nose with a thin tip, a wide collar and a molded connector, as Toyota draws the sensor of the 3.3 liter engine (DR012N EG-41). The ear for the bolt is not seen there; it, the sizes and the exact place are by eye.')
L('vvt_sensor_oring', 'Camshaft sensor O-ring', 'vvt', [(oring(.0072, .0009, n=36, k=10).translate([0, 0, -.0093]), 'rubber')], SN, out=.0400, book='vvt/vvt_sensor', fits='vvt_sensor', flex='vvt_sensor', src='est', fn='Seals the sensor in the head.', note='By eye.')
L('vvt_sensor_bolt', 'Camshaft sensor bolt', 'vvt', [(screwbolt(.006, .0150, n=12), 'dark_steel')], [T @ xf((.0165, 0, .0030)) for T in SN], out=.1000, thread=(.006, .001, .0110), src='est', fn='Holds the camshaft position sensor.', note='8 N·m is Toyota’s, for the 3.3 liter engine. Size by eye.')

# ---- oil filter and rear cover: z to the rear ----
FP = both_(lambda b: xf(h_(b, FILT_[0], YR(b), FILT_[1]), z=(0, -1, 0), x=(b, 0, 0)))
plug_ = thread(.018, .0015, 0, .0125, 24).translate([0, 0, -.0125]) + turn([(0, -.0008), (.0080, -.0008), (.0080, .0015), (.0126, .0015), (.0126, .0034), (.0110, .0038), (0, .0038)], n=48) + (cyl((0, 0, .0030), (0, 0, .0117), .019 / math.sqrt(3), n=6) ^ turn([(0, 0), (.0112, 0), (.0112, .0104), (.0092, .0117), (0, .0117)], n=36)) - cyl((0, 0, -.02), (0, 0, -.0050), .0052, n=28)
L('ocv_filter_plug', 'Oil filter plug', 'vvt', [(plug_, 'steel')], FP, out=.0420, thread=(.018, .0015, .0125), fits='ocv_filter_gasket ocv_filter', src='est', fn='Closes the bore of the small oil filter.', note='45 N·m is Toyota’s, for the 3.3 liter engine. Thread and size by eye.')
L('ocv_filter_gasket', 'Filter plug gasket', 'vvt', [(washer(.0092, .0124, .0015, n=48), 'alu_rough')], FP, out=.0260, flex='ocv_filter_plug', src='est', fn='Seals the plug.', note='By eye.')
mesh = turn([(.0046, -.0320), (.0058, -.0320), (.0058, -.0145), (.0046, -.0145)], n=40) - U([box((.0052, 0, z), (.0040, .0010, .0010)).rotate([0, 0, a]) for z in np.arange(-.0305, -.0155, .0019) for a in np.arange(0, 360, 22.5)])
ends = turn([(.0034, -.0375), (.0050, -.0375), (.0065, -.0365), (.0065, -.0318), (.0034, -.0318)], n=40) + turn([(.0030, -.0147), (.0062, -.0147), (.0062, -.0128), (.0051, -.0124), (.0051, -.0060), (.0030, -.0060)], n=36)      # the inner end is open: the oil comes in round the mesh and goes on from the middle
L('ocv_filter', 'Oil valve filter', 'vvt', [(mesh, 'machined'), (ends, 'plastic')], FP, out=.0800, fits='ocv_filter_plug', flex='ocv_filter_plug', src='est', fn='Fine mesh that keeps dirt out of the oil control valve.', note='A small mesh tube that pushes into the plug, as RM1088E 14-27 draws it. Which way the oil goes through it is not shown; here from outside in. Sizes by eye.')
wx, wy = (RCOV[0][1] - RCOV[0][0]) / 2, (RCOV[1][1] - RCOV[1][0]) / 2
Q4 = [(-wx, -wy), (wx, -wy), (wx, wy), (-wx, wy)]
RC4 = both_(lambda b: xf(h_(b, sum(RCOV[0]) / 2, YR(b), sum(RCOV[1]) / 2), z=(0, -1, 0), x=(b, 0, 0)))
rim4 = soft(add(outline(Q4).offset(.0056, m3.JoinType.Round, 2., 24), [CS.circle(.0072, 28).translate(p) for p in Q4]), .003)
holes4 = lambda z0, z1, r: U([cyl((*p, z0), (*p, z1), r, n=24) for p in Q4])
cover_ = ext(rim4, .0008, .0040, 'xy') + ext(off(rim4, -.0008), .0039, .0048, 'xy') + holes4(.0010, .0070, .0070) + rbox((0, 0, .0045), (.0280, .0110, .0060), .002, 6) - holes4(-.01, .02, .0034)
sk, co = split(cover_, holes4(.0067, .0080, .0072) + box((0, 0, 0), (.2, .1, .0022)))
L('head_rear_cover', 'Head rear cover', 'vvt', [(co, 'alu_rough'), (sk, 'machined')], RC4, out=.0600, book='vvt/rear_cover', src='est', fn='Closes the small holes at the rear of the head.', note='Four bolts are Toyota’s, for the 3.3 liter engine. Its shape is not drawn in the pages we have and is by eye.')
L('head_rear_gasket', 'Rear cover gasket', 'vvt', [(ext(rim4 - soft(add(CS.square([.0290, .0260], True), CS.square([.0490, .0100], True)), .002), .0001, .0007, 'xy') - holes4(-.01, .02, .0034), 'gasket')], RC4, out=.0350, book='vvt/rear_cover_gasket', src='est', fn='Seals the rear cover.', note='Follows the outline of the cover, which is by eye, and leaves the small holes of the head free.')
L('head_rear_bolt', 'Rear cover bolt', 'vvt', [(screwbolt(.006, .0180, n=12), 'dark_steel')], [T @ xf((*p, .0070)) for T in RC4 for p in Q4], out=.0900, thread=(.006, .001, .0110), book='vvt/rear_cover_bolt', src='est', fn='Four hold each rear cover.', note='The count and 10 N·m are Toyota’s, for the 3.3 liter engine. Size by eye.')

z3 = ' (3.3 liter engine)'
step('vvt', 'ocv_bolt', 'Undo the bolt of each oil control valve.', back='Tighten the valve bolts.', tool='10 mm socket', torque=(8, ''), src='RM1088E 14-7, 14-38' + z3)
step('vvt', ['ocv_body', 'ocv_coil', 'ocv_plunger', 'ocv_spool', 'ocv_spring', 'ocv_oring', 'ocv_sleeve'], 'Pull each valve straight out. Opened up, it holds a coil, a plunger, a sleeve with an O-ring, a spool and a spring.', back='Oil a new O-ring and push the valve in.', care='Do not drop the valve or let dirt in. Toyota replaces it whole; the inside is shown for learning.', src='RM1088E 14-7; DR012N EG-54' + z3, apart=True)
step('vvt', 'vvt_sensor_bolt', 'Undo the bolt of each camshaft sensor.', back='Tighten the sensor bolts.', tool='10 mm socket', torque=(8, ''), src='RM1088E 14-7, 14-38' + z3)
step('vvt', ['vvt_sensor', 'vvt_sensor_oring'], 'Pull out the camshaft sensors.', back='Oil the O-rings and push the sensors in.', src='RM1088E 14-7' + z3)
step('vvt', ['head_rear_bolt'], 'Undo the four bolts of each rear cover.', back='Tighten the four bolts of each rear cover evenly.', tool='10 mm socket', torque=(10, ''), src='RM1088E 14-15, 14-27' + z3)
step('vvt', ['head_rear_cover', 'head_rear_gasket'], 'Take off the rear covers and gaskets.', back='Fit new gaskets and the rear covers.', src='RM1088E 14-15, 14-27' + z3, apart=True)
step('vvt', 'ocv_filter_plug', 'Unscrew the filter plugs.', back='Tighten the plugs.', tool='19 mm socket', torque=(45, ''), src='RM1088E 14-15, 14-27' + z3)
step('vvt', ['ocv_filter_gasket', 'ocv_filter'], 'Take off the gaskets and pull out the filters.', back='Check that the mesh is clean, push each filter into its plug and add a gasket.', src='RM1088E 14-15, 14-27' + z3, apart=True)


mesh_up(__name__, 'lock_nut')


def moves():
    """Does the valve timing do its work? The vane swings 30 degrees between the walls of its housing and no further, its lock pin finds its hole, the gears mesh, and the oil valve feeds one side while it empties the other. Returns what is wrong."""
    bad, one = [], lambda i: U([m for m, _ in kit.geo_of(i)])
    vane, house = one('ctl_vane'), one('ctl_housing')
    hit = lambda a: (vane.rotate([0, 0, -a]) ^ house).volume() * 1e9      # seen from the drum's end the intake camshaft turns clockwise: that way is earlier
    bad += [f'the vane, turned {a} degrees, rubs in its housing: {v:.1f} mm3' for a in (0, 10, 20, 30) if (v := hit(a)) > .3] + [f'nothing stops the vane at {a} degrees' for a in (-1.5, 31.5) if hit(a) < 1]
    pin = put(one('ctl_lock_pin'), np.linalg.inv(G) @ kit.PIECE['ctl_lock_pin']['at'][0])
    if (pin ^ house).volume() > 1e-11 or (pin.rotate([0, 0, -6]) ^ house).volume() < 1e-9:
        bad.append('the lock pin does not reach into its hole in the housing')
    # which ring grooves the spool joins, at rest and pushed in
    z = np.arange(-.0400, -.0100, .0001)
    for push, joined, apart in ((0, [(2, 3), (0, 1)], [(2, 1), (3, 4)]), (STROKE_, [(2, 1), (3, 4)], [(2, 3), (0, 1)])):
        p = np.asarray(SPOOL)[1:-1]
        free = np.interp(z, p[:, 1] - push, p[:, 0]) < .0040
        part = np.cumsum(np.r_[0, np.diff(free.astype(int)) != 0])
        at_ = lambda i: {int(q) for q in np.unique(part[free & (np.abs(z - PORT[i]) < .0011)]) if (part[free & (np.abs(z - PORT[i]) < .0011)] == q).sum() > 9}
        nm = ('the front drain', 'the early side', 'the oil', 'the late side', 'the rear drain')
        bad += [f'oil valve, pushed in {push * 1000:.0f} mm: {nm[i]} is shut off from {nm[k]}' for i, k in joined if not at_(i) & at_(k)] + [f'oil valve, pushed in {push * 1000:.0f} mm: {nm[i]} runs into {nm[k]}' for i, k in apart if at_(i) & at_(k)]
    if (one('ocv_spool').translate([0, 0, -STROKE_]) ^ one('ocv_sleeve')).volume() > 2e-10 or 6.5 * .0008 > .0108 - STROKE_:
        bad.append('the spool cannot move its whole way')
    # oil from the filter through the valve, the bearing and the camshaft into the chambers, and back out of the others
    for b, x, p in ((1, '', np.eye(4)), (-1, '_f', kit.ASM['controller']['places'][1])):
        T, Q = np.linalg.inv(HF[b]), np.linalg.inv(HF[b]) @ p @ G
        own = lambda i, c=0, to=np.eye(4): put(one(i), T @ kit.PIECE[i]['at'][c] @ to)
        inner = lambda i, to=np.eye(4), c=0: put(one(i), Q @ to @ np.linalg.inv(G) @ kit.PIECE[i]['at'][c])
        bank = (b < 0) * 1
        at_ = lambda r, a, z_: (Q @ [*polar(r, a), z_, 1.])[:3]
        film = [cam_bore(b, CIN, JIN[b][3] + u, JIN[b][3] + v_, JR_ + .0002) - cam_bore(b, CIN, -.2, .4, RJ - .0002) for u, v_ in ((-.0118, PORTS[1] - .0018), (PORTS[1] + .0018, PORTS[0] - .0018), (PORTS[0] + .0018, .0118))]      # the film of oil in the bearing, 0.016 mm thick, counts as shut
        rings = U([cam_bore(b, CIN, JIN[b][3] + q - .0014, JIN[b][3] + q + .0014, JR_ + .0011) for q in PORTS])      # beside the sleeves of the cap the two grooves are thinner than two cubes of the grid; so they are tried on a finer one here, and drawn wider below
        c = h_(b, FILT_[0], YR(b) + .0250, FILT_[1])
        dense = turn([(.0046, -.0325), (.0058, -.0325), (.0058, -.0140), (.0046, -.0140)], n=40)      # the filter with its mesh stopped up
        near = Space([own('head' + x), own('ocv_filter_plug', bank), own('ocv_filter_gasket', bank)], c - V(.0120, .0300, .0120), c + V(.0120, .0300, .0120), .0003, [own('ocv_filter', bank), put(dense, T @ kit.PIECE['ocv_filter']['at'][bank])])
        if near.at(c + V(0, .0010, -.0068)) == near.at(c + V(0, .0160, 0)):
            bad.append(f'{"rear" if b > 0 else "front"} bank: oil slips past the filter')
        c = h_(b, CIN, JIN[b][3] + .0035, S1)
        near = Space([own(i) for i in ('head' + x, 'cap_in_4' + x, 'cam_in' + x)] + film, c - V(.0152, .0070, .0152), c + V(.0152, .0070, .0152), .00016)
        turn_ = [{near.at(V(b * CIN + .0138 * math.cos(a), JIN[b][3] + q, S1 + .0138 * math.sin(a))) for a in np.radians(np.arange(0, 360, 5))} for q in PORTS]
        if any(len(q) > 1 or 0 in q for q in turn_) or turn_[0] & turn_[1]:
            bad.append(f'{"rear" if b > 0 else "front"} bank: the two grooves round the camshaft are not open all round, or run together')
        for push, early, w in ((0., 0., 'the oil valve at rest'), (STROKE_, 15., 'the oil valve pushed in and the vane halfway')):
            to = xf(R=rot('z', -early))
            turned = Q @ to @ np.linalg.inv(Q)
            fixed = [own(i) - rings for i in ('head' + x, 'cap_in_4' + x)] + [own('cap_in' + x, 3)] + [own(i, bank) for i in ('ocv_filter', 'ocv_filter_plug', 'ocv_filter_gasket')]
            fixed += [own(i, c) for i in ('cap_bolt' + x, 'cam_dowel' + x) for c, q in enumerate(kit.PIECE[i]['at']) if abs((T @ q)[1, 3] - JIN[b][3]) < .002]
            fixed += film
            fixed += [inner(i) for i in ('ctl_gear', 'ctl_housing')] + [inner('lock_nut', to), inner('ctl_lock_pin', to @ xf((0, 0, -.0026 * (early > 0))))]
            vane, core_ = inner('ctl_vane', to), put(cyl((0, 0, -.01), (0, 0, .06), .0206, n=48), Q)
            fixed += [put(own('cam_in' + x), turned), vane ^ core_]
            slide = [vane - core_, own('ocv_sleeve', bank), own('ocv_spool', bank, xf((0, 0, -push)))] + [inner('ctl_seal', to, c) for c in range(3)]
            room = Space(fixed, (min(-b * .0900, b * .0120), YR(b) + .0040, .2480), (max(-b * .0900, b * .0120), JIN[b][3] + .0160, .3950), .00032, slide)
            oil, air = room.at(h_(b, FILT_[0], YR(b) + .0200, FILT_[1] + .0068)), room.at(h_(b, CIN, LAST[b] - .1440, S1 + .0400))
            gaps = {'early': [at_(.0290, a - early + (ARM_ - 1 if not early else ARM_ + 7), .0240) for a in A3], 'late': [at_(.0310, a - early - ARM_ - 15 + early / 2, .0290) for a in A3]}
            fed, let = ('early', 'late') if push else ('late', 'early')
            if not oil or oil == air:
                bad.append(f'{"rear" if b > 0 else "front"} bank, {w}: the oil ' + ('runs out' if oil else 'does not get in'))
            bad += [f'{"rear" if b > 0 else "front"} bank, {w}: chamber {i + 1} on the {s} side ' + ('gets no oil' if s == fed else 'cannot let its oil go') for s, r in ((fed, oil), (let, air)) for i, q in enumerate(gaps[s]) if room.at(q) != r]
            beside = V(*polar(PIN_X, A3[0]))
            if not early and room.at(gaps['early'][0]) not in {room.at((Q @ [*(beside + polar(.0044, c)), Z2 - .0010, 1.])[:3]) for c in range(0, 360, 20)}:
                bad.append(f'{"rear" if b > 0 else "front"} bank: no oil from the early side reaches the lock pin')
    # driving and driven gear, over one tooth
    for b, k, p in ((1, '', np.eye(4)), (-1, '_f', kit.ASM['controller']['places'][1])):
        P, Q = HF[b] @ GEAR_AT(b, 1), p @ G
        wide = turn([(.030, -.002), (.05, -.002), (.05, .0200), (.030, .0200)], n=48)
        drive, driven = put(one('cam_ex' + k), np.linalg.inv(P) @ kit.PIECE['cam_ex' + k]['at'][0]) ^ wide, one('ctl_gear') ^ wide
        to = np.linalg.inv(Q) @ P
        for a in np.arange(0, 9, 1.5):
            r = (put(drive.rotate([0, 0, a]), to) ^ driven.rotate([0, 0, -a])).volume() * 1e9
            if r > 1.5:
                bad.append(f'the timing gears of the {"rear" if b > 0 else "front"} bank bite into each other by {r:.1f} mm3, turned {a:.1f} degrees')
    return bad

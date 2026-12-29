"""Cooling: water pump, the inlet housing in the V with the thermostat at its end, the inlet pipe, and the water outlet with its bypass pipe.
Everything is drawn on the crank frame of core.py; what touches the heads takes its places from joints.py."""
from core import *
from fittings import *
import joints as J
from joints import spot, FN
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('cooling', 'Water pump, thermostat and coolant passages', 'The pump behind the timing belt pushes coolant into both banks. It comes back from the heads through the water outlet: cold, it goes round again through the bypass pipe; hot, it goes to the radiator and returns through the thermostat.',
    note='Toyota sells the pump as one piece; it is opened here to show how it works. The exhaust gas cooler No. 1 of the Camry (RM915E 14-155) sits beside this group; whether the van has one is not confirmed, so it is left out.')

FACE_, RIM_ = FACE, .1907                                                            # the two faces of the block this sits on: timing end, and the tray in the V
mm = lambda q: [(a / 1000, b / 1000) for a, b in q]
W = lambda x, y, z: (ENG @ [x, y, z, 1.])[:3]                                       # crank frame to the van's
XZ = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T                          # local z toward the timing end, x rearward
TO_T, TO_C = np.column_stack([[0, 0, 1], [1, 0, 0], [0, 1, 0]]).astype(float), np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).astype(float)      # +z toward the timing end; toward the transmission, with x rearward and y up


def own(g, T):
    """Geometry drawn in the crank frame, given as the piece's own frame T."""
    I = np.linalg.inv(np.asarray(T, float))
    return [(put(m, I), t) for m, t in g]


def P(id, name, geo, T, **k):
    """A piece drawn in the crank frame. T: its own frame there."""
    L(id, name, 'cooling', own(geo, T), [ENG @ T], **k)


def face2(p):
    """A flat shape from its corners, whichever way round they are given."""
    p = [[float(a), float(b)] for a, b in p]
    return CS([p]) if CS([p]).area() > 0 else CS([p[::-1]])


def ring(*c):
    return CS.batch_boolean(list(c), m3.OpType.Add)


pol = lambda x, z, r, n=36: CS.circle(r, n).translate([float(x), float(z)])
big_ = lambda cs: max(cs.to_polygons(), key=lambda p: abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))))
round_ = lambda cs, r: off(off(off(cs, r), -2 * r), r)                              # soften inside and outside corners
cut_y = lambda cs, a, b: ext(cs, a, b, 'xz')


def screw_stud(d, down, up, pitch=None, n=20):
    """Stud on z = 0: `down` in the metal, `up` for the nut."""
    p = pitch or kit.PITCH[round(d * 1000)]
    r = d / 2 - .6134 * p                                                           # the plain middle starts at the mouth of the hole; both threads are cut in step
    return U(zeroed(thread(d, p, -down, -.0002, n), d, p), turn([(0, -.0010), (r, -.0010), (r, -.0002), (d / 2 * .97, .0006), (d / 2 * .97, .0020), (d / 2 * .86, .0026), (0, .0026)], n=n), zeroed(thread(d, p, .0018, up, n), d, p))


# ---- water pump --------------------------------------------------------------------------------------------------------
PX, PZW = -.0140, .1640                                                             # axis, the same as the belt's in timing.py
GPK, EARF = .0008, .0070                                                            # gasket; front face of the ears over the block (timing.py stands the idler bracket on them)
PB = V(PX, 0, PZW)
Y0, YE = FACE_ + GPK, FACE_ + EARF                                                  # back and front of the plate
BOLT_P = {'C': (.0649, .1787), 'D': (-.0160, .2150), 'R': (-.0602, .1805), 'E': (-.0364, .1108)}
NUT_P = {'A': (.0845, .1542), 'B': (.0667, .1171)}
EAR8, STUD8, PIN4, TAIL = IDLE_B, [(.0316, .1366), (-.0955, .1447)], [(.0240, .2006), (-.0642, .1224)], (-.0630, .1096)
VOL = mm([(-23, 124), (-2, 126), (13, 134), (20, 142), (24, 152), (34, 158), (44, 147), (52, 159), (65, 162), (58, 172), (46, 183), (37, 190), (20, 199), (1, 203), (-21, 203), (-38, 195), (-51, 177), (-51, 159), (-55, 158), (-55, 153), (-57, 147), (-62, 142), (-70, 140), (-47, 129)])      # the hollow in the block's face the impeller turns in (block.py)
OUT_P = [(.0604, .1464), (-.0702, .1554)]                                           # from there into the two banks
wet_ = ring(face2(VOL), pol(PX, PZW, .0372, 60), *[pol(x, z, .0150, 40) for x, z in OUT_P])
P_OUT = mm([(39, 205), (39, 217.5), (19, 230), (-2, 230), (-24, 223), (-30.5, 216.5), (-51, 205.5), (-63, 198), (-86, 183), (-99.5, 167), (-107, 161), (-106, 144.5), (-103, 136), (-94, 133), (-86, 135), (-79, 127), (-72, 118), (-60, 115), (-49, 112.5), (-44, 106), (-30, 106), (-24.5, 115), (-11, 115.5), (8, 121), (22, 127), (46, 128), (60, 122), (76, 128), (84, 142), (84, 165), (72, 178), (62, 187), (50, 192), (40, 199)])
ears = [pol(x, z, .0088) for x, z in (*BOLT_P.values(), *NUT_P.values())] + [*[pol(*q, .0118) for q in EAR8], pol(*STUD8[0], .0105), pol(*STUD8[1], .0110), pol(*PIN4[1], .0062), CS.batch_hull([pol(*TAIL, .0078), pol(-.0540, .1200, .0080), pol(-.0660, .1220, .0070)])] + [off(wet_, .0052)]
plate = big_(round_(ring(face2(P_OUT), *ears), .0030))
b_ = splate(plate, Y0 - .0010, YE, 'xz', .0016)
b_ = join(b_, slathe([(0, Y0), (.0400, Y0), (.0400, .4082), (.0352, .4100), (.0240, .4132), (.0206, .4170), (.0201, .4405), (0, .4405)], (PX, 0, PZW), (0, 1, 0), .0010), k=.003)
rib_at = [math.radians(a) for a in (62, 118, 172, 224, 292, 342)]
b_ = join(b_, [srod((PX + .0215 * math.cos(a), .4205, PZW + .0215 * math.sin(a)), (PX + .0385 * math.cos(a), .4078, PZW + .0385 * math.sin(a)), .0021) for a in rib_at], [srod((.0270, .4058, .1990), (.0440, .4058, .1660), .0032), srod((-.0560, .4060, .1210), (*[TAIL[0], .4060, TAIL[1]],), .0050)], scyl((TAIL[0], Y0 + .0020, TAIL[1]), (TAIL[0], .4180, TAIL[1]), .0078, .0070, e=.0008), k=.0030)
b_ = cut(b_, scyl((PX, Y0 - .01, PZW), (PX, .4096, PZW), .0176, e=.0002), k=.0006)
bod = cast(b_, h=.0014, tol=.00012)
bod = e.thin(bod, 15000).trim_by_plane([0, 1, 0], Y0)
flat_ = lambda q, r, y0, y1, n=36: cyl((q[0], y0, q[1]), (q[0], y1, q[1]), r, n=n)
bod -= U([flat_(q, .0084, YE, YE + .02) for q in (*BOLT_P.values(), *NUT_P.values())], [flat_(q, .0127, YE, YE + .02) for q in EAR8], [flat_(q, .0100, YE + .0006, YE + .02) for q in STUD8], [flat_(q, .0045, .39, .43) for q in STUD8], [flat_(q, .0033, .39, .43, 24) for q in (*BOLT_P.values(), *NUT_P.values())],
         [flat_(q, .0044, .39, .43) for q in EAR8], [flat_(q, .00206, .39, .43, 20) for q in PIN4],
         turn([(0, Y0 - .002), (.0180, Y0 - .002), (.0180, .4095), (.0098, .4095), (.0098, .4119), (.0150, .4119), (.0150, .4398), (.0156, .4406), (0, .4406)], (PX, 0, PZW), (0, 1, 0), 60),
         cyl((PX, .4107, PZW - .0050), (PX, .4180, PZW - .0400), .0016, n=20))      # drain hole under the nose: water that gets past the seal shows here
bod = e.thin(bod, int(bod.num_tri() * .8)) - stepped(xf((TAIL[0], .4180, TAIL[1]), TO_T), .008, .0130, ENG)
bright, rough = split(bod, U([box((0, Y0, .165), (.3, .0012, .3))], [flat_(q, .0086, YE - .0004, YE + .001, 28) for q in (*BOLT_P.values(), *NUT_P.values())], [flat_(q, .0120, YE - .0004, YE + .001) for q in EAR8], [flat_(q, .0098, YE + .0002, YE + .0016, 28) for q in STUD8], flat_(TAIL, .0068, .4176, .4190, 28),
                              turn([(0, Y0), (.0184, Y0), (.0184, .4099), (.0102, .4099), (.0102, .4115), (.0154, .4115), (.0154, .4400), (.0210, .4400), (.0210, .4410), (0, .4410)], (PX, 0, PZW), (0, 1, 0), 60)))
TB = xf(PB + V(0, FACE_, 0), TO_T)
BIG = V(0, .090, 0)
P('pump_body', 'Water pump body', [(rough, 'alu_rough'), (bright, 'machined')], TB, out=BIG, fits='pump_shaft pump_seal pin_4x12', flex='pin_4x12',
  fn='Closes the pump chamber in the block and carries the bearing of the shaft. The small hole under the nose lets out water that gets past the seal, so a leak shows before the bearing is ruined.',
  note='Outline, ears, and the places of its bolts, nuts, studs and pins are scaled from Toyota’s views of the pump on the engine (RM915E 16-33) and of the block’s face (RM917E 14-61, 14-62), good to about 2 mm. Toyota shows the outside only: thickness, ribs, the nose and everything inside are by eye. The tail at the front with its tapped hole takes the bolt of the upper engine mount bracket: it stands exactly where Toyota’s front view (RM915E 14-141) shows that screw. The open ear at the top takes one bolt of the idler bracket. The hole for its second bolt, 26 mm beside it, is an estimate: Toyota’s views do not show it, its place follows the holes in the block (RM917E 14-61).')
gk = (off(face2(plate), -.0004) - off(wet_, .0008) - ring(*[pol(*q, .0036, 20) for q in (*BOLT_P.values(), *NUT_P.values())], *[pol(*q, .0048, 24) for q in (*EAR8, *STUD8)], *[pol(*q, .0024, 16) for q in PIN4]))
gk = face2(big_(gk)) ^ gk
P('pump_gasket', 'Water pump gasket', [(cut_y(gk, FACE_ + .00002, Y0 - .00002).simplify(3e-5), 'gasket')], TB, out=V(0, .0150, 0), fits='pin_4x12', flex='pin_4x12', fn='Seals the pump to the block. New each time.', note='RM915E 16-33 asks for a new one. Its shape follows the pump’s outline and the hollow in the block; thickness by eye.')


def vane(a0, turn_=62, r0=.0130, r1=.0352, w=.0008, k=14):
    """One blade seen from the timing end: it leans back against the way it turns."""
    q = []
    for t in np.linspace(0, 1, k):
        r, a = r0 + (r1 - r0) * t, a0 - math.radians(turn_) * t ** .85
        q.append((r * math.sin(a), r * math.cos(a)))
    q = np.array(q)
    d = np.gradient(q, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    return face2(np.vstack([q + n * w, (q - n * w)[::-1]]))


IMP_R = .0360
wheel = turn([(0, .3943), (.0050, .3943), (.0350, .3943), (IMP_R, .3947), (IMP_R, .3957), (.0350, .3961), (.0140, .3961), (.0118, .3972), (.0118, .3976), (0, .3976)], n=80, d=(0, 1, 0)) + turn([(0, .3895), (.0090, .3895), (.0100, .3905), (.0112, .3946), (0, .3946)], n=48, d=(0, 1, 0))
wheel += U([cut_y(vane(k * math.pi / 3), .3872, .3948) for k in range(6)])
wheel -= cyl((0, .38, 0), (0, .41, 0), .00602, n=40)
P('pump_impeller', 'Water pump impeller', [(wheel.translate(PB.tolist()), 'steel')], TB, out=V(0, .0450, 0), fits='pump_shaft', fn='Six blades fling the coolant outward. New coolant follows through the hole in the block behind it.', src='der',
  note='72 mm across, from an aftermarket listing that names the same Toyota pump; the hollow in the block leaves room for it. Toyota does not draw it: number and shape of the blades are by eye. The blades lean back against the turning direction, which follows from the belt: its back drives the pulley, so the pump turns the other way round from the crankshaft.')
seal_ = [(turn([(.0104, .4084), (.0168, .4084), (.0168, .4004), (.0180, .4004), (.0180, .4094), (.0104, .4094)], n=56, d=(0, 1, 0)), 'steel'),
         (turn([(.0074, .39765), (.0112, .39765), (.0116, .3981), (.0116, .4012), (.0074, .4012)], n=48, d=(0, 1, 0)), 'rubber'),
         (turn([(.0112, .4008), (.0128, .4008), (.0128, .4030), (.0148, .4044), (.0148, .4052), (.0130, .4064), (.0130, .4072), (.0168, .4072), (.0168, .4084), (.0104, .4084), (.0104, .4074), (.0118, .4066), (.0118, .4056), (.0134, .4048), (.0116, .4036), (.0112, .4030)], n=48, d=(0, 1, 0)), 'black')]
P('pump_seal', 'Water pump seal', [(m.translate(PB.tolist()), t) for m, t in seal_], TB, out=V(0, .0640, 0), fits='pump_body pump_impeller pump_shaft', fn='A ring of carbon is pressed against the turning impeller and keeps the coolant away from the bearing.', note='Every pump of this kind has one; Toyota does not draw it. All of it by eye.')
WPR = .0282                                                                         # radius of the track the belt runs on, the same as in timing.py
shaft = turn([(0, .3893), (.0056, .3893), (.0060, .3897), (.0060, .3995), (.0080, .4010), (.0080, .4757), (.0074, .4763), (0, .4763)], n=48, d=(0, 1, 0))
shell_ = turn([(.0118, .4122), (.0144, .4122), (.0150, .4128), (.0150, .4390), (.0144, .4396), (.0118, .4396)], n=60, d=(0, 1, 0))
lips = U([turn([(.0080, y), (.0119, y), (.0119, y + .0012), (.0080, y + .0012)], n=48, d=(0, 1, 0)) for y in (.4126, .4380)])
P('pump_shaft', 'Water pump shaft and bearing', [(shaft.translate(PB.tolist()), 'steel'), (shell_.translate(PB.tolist()), 'machined'), (lips.translate(PB.tolist()), 'rubber')], TB, out=V(0, .1580, 0), fits='pump_body pump_pulley pump_impeller', fn='Shaft and bearing are one part, greased and sealed for life. The impeller is pressed on one end, the pulley on the other.',
  note='The usual build of such a pump. Toyota shows only its front end, in the hub of the pulley (RM917E 16-1); all else is by eye.')
pul = turn([(.0078, .4640), (.0104, .4640), (.0108, .4646), (.0112, .4706), (.0124, .4718), *catmull([(.0150, .4714), (.0172, .4706), (.0197, .4688), (.0221, .4660), (.0241, .4628), (.0252, .4600), (.0256, .4575)], 5).tolist(), (.0256, .4266), (.0260, .4262), (.0276, .4262), (WPR - .00004, .4268), (WPR - .00004, .4606), (.0301, .4606), (.0305, .4610), (.0305, .4622), (.0301, .4626), (.0285, .4626), (.0276, .4631),
            *catmull([(.0265, .4646), (.0243, .4684), (.0216, .4714), (.0189, .4733), (.0166, .4741)], 6).tolist(), (.0160, .4744), (.0156, .4751), (.0148, .4754), (.0110, .4753), (.0102, .4757), (.0100, .4762), (.0096, .4766), (.0078, .4766)], n=96, d=(0, 1, 0))
P('pump_pulley', 'Water pump pulley', [(pul.translate(PB.tolist()), 'steel')], TB, out=V(0, .2200, 0), fits='pump_shaft timing_belt', fn='The smooth back of the timing belt runs over it and turns the pump.', src='der',
  note='No size is published. The track is 56.4 mm across: with it 82 whole teeth of the belt lie between the marks of the crankshaft and the front camshaft. Three square views of Toyota give 54.6, 55.4 and 58.5 mm. An aftermarket listing that names the same Toyota pump says 60, which may be the edge; that is about 61 mm across here. One slanted view of the pump alone (RM915E 16-33) would give 62.8 mm and a wider edge. The track has no teeth. The front is closed: it bulges forward to a hub about 31 mm wide, whose nose stands 14 mm in front of the edge (RM915E 16-33, RM917E 14-2 and 16-1; between 10 and 17 there). The sheet is open toward the pump and reaches over the pump’s nose. Its thickness and the inside are by eye.')
pb_ = U(thread(.006, .001, -.0200, -.0062, 18), turn([(0, -.0066), (.0026, -.0066), (.0030, -.0058), (.0030, .0002), (0, .0002)], n=20), turn([(0, 0), (.0064, 0), (.0066, .0003), (.0066, .0010), (.0060, .0013), (0, .0013)], n=36), (cyl((0, 0, 0), (0, 0, .0052), .0050 / math.cos(math.pi / 6), n=6) ^ turn([(0, 0), (.0059, 0), (.0059, .0043), (.0047, .0052), (0, .0052)], n=36)) - cyl((0, 0, .0048), (0, 0, .006), .0032, n=20))
L('pump_bolt', 'Water pump bolt', 'cooling', [(pb_, 'dark_steel')], [ENG @ xf((x, YE, z), TO_T) for x, z in BOLT_P.values()], out=V(0, .1240, 0), thread=(.006, .001, .0120), fits='block pump_gasket pump_body', fn='Four bolts and two nuts hold the pump.', src='der', note='Count and 8.0 N·m are Toyota’s (RM915E 16-33), the places too. M6 suits the torque and the holes of the block. Length by eye; small heads, because the idler bracket passes close over the upper one.')
L('pump_nut', 'Water pump nut', 'cooling', [(hexnut(.006, n=20), 'dark_steel')], [ENG @ xf((x, YE, z), TO_T) for x, z in NUT_P.values()], out=V(0, .1240, 0), thread=(.006, .001, .0052), fits='stud_m6_front', fn='Two nuts on studs in the block; the studs also hold the pump in place while the bolts are put in.', src='der', note='Count, places and 8.0 N·m are Toyota’s (RM915E 16-33). Size of the hexagon by eye.')

# ---- inlet housing: the lid over the coolant tunnel in the V, with the seat of the thermostat at its end ------------------------------------------
TRAY_ = [(24.2, 343.1), (24.2, 253.6), (24.2, 166.0), (24.2, 77.0), (-24.4, 334.8), (-24.4, 275.5), (-24.4, 216.2), (-24.4, 134.5), (-24.4, 60.0), (37.7, 30.6)]      # as in block.py; the first and the eighth are studs
TRAY_ = mm(TRAY_)
hp = lambda q: [((-24.4 + (v - 78) * .2627) / 1000, (77 - (u - 1110) * .281) / 1000) for u, v in q]                                                                   # RM917E 14-16, the housing from below
HOUT = hp([(80, 185), (83, 135), (95, 108), (130, 84), (168, 78), (185, 66), (700, 57), (1270, 50), (1296, 62), (1306, 90), (1306, 300), (1298, 326), (1284, 339), (1266, 340), (1250, 328), (1236, 308), (1200, 302), (1165, 290), (700, 297), (200, 303), (163, 292), (138, 268), (124, 250), (96, 232)])
HCS = round_(ring(face2(HOUT), *[pol(x, y, .0076) for x, y in TRAY_]), .0020) - CS.square([.0200, .0700], True).translate([.0443, .3300])      # beside its front end the block's wall stands close
KS = lambda r: pol(.0385, .1880, r, 56)                                             # the raised part gives way to the foot of the rear knock sensor
HB0, HF_ = RIM_ + .0002, .1970                                                      # underside with a film of sealant, top of the flange
TCX, TCZ, YT = .0016, .2322, .0082                                                  # thermostat: axis, and the face the water inlet sits on
STI = mm([(-18.7, 260.6), (38.1, 231.8), (-16.4, 202.3)])                           # three studs round it (RM915E 16-35)
HRX, HRZ = -.0058, .2751                                                            # pipe from the heater
lobes = lambda r, d: ring(*[CS.batch_hull([pol(x, y, r), pol(x - np.sign(x) * d, y, r * .55)]) for x, y in TRAY_])
inner = lambda g: off(HCS, -.0088 - g) - lobes(.0134 + g, .0070) - KS(.0188 + g)
top_ = big_(round_(off(HCS, -.0058) - lobes(.0104, .0040) - KS(.0160), .0015))
hol_ = big_(round_(inner(0) ^ CS.square([.2, .2920]).translate([-.1, .0670]), .0015))
flp = big_(round_(ring(pol(TCX, TCZ, .0295, 72), *[CS.batch_hull([pol(x, z, .0080), pol(TCX + (x - TCX) * .55, TCZ + (z - TCZ) * .55, .0120)]) for x, z in STI]), .0050))
hs = splate(big_(HCS), RIM_ - .0010, HF_, 'xy', .0014)
hs = join(hs, splate(top_, HF_ - .0030, .2062, 'xy', .0030), k=.0020)
hs = join(hs, sbox((.00425, .0420, .2270), (.0585, .0500, .0756), .0045), splate(flp, YT, .0208, 'xz', .0018), k=.0030)
hs = join(hs, stube([(HRX, YT, HRZ), (HRX, .0300, HRZ), (HRX + .0010, .0400, .2660), (HRX + .0020, .0440, .2540)], .0118, 5), scyl((HRX, YT, HRZ - .0160), (HRX, .0208, HRZ - .0160), .0118, e=.0015), k=.0040)
hs = join(hs, scyl((.0140, .0380, .2560), (.0318, .0380, .2577), .0078, .0066, e=.0010), scyl((.0235, .0082, .1985), (.0225, .0260, .1985), .0078, e=.0012), scyl((TCX, .0600, TCZ), (TCX, .0745, TCZ), .0152, .0138, e=.0010), k=.0030)
hs = cut(hs, [scyl((x, y, HF_), (x, y, .30), .0098 if y > .05 and x < 0 and y < .07 else .0092, e=.0004) for x, y in TRAY_ if y < .1], k=.0008)
ch = slathe([(0, .0000), (.0234, .0000), (.0234, .0360), (.0185, .0500), (0, .0500)], (TCX, 0, TCZ), (0, 1, 0), .0010)
hs = cut(hs, join(ch, sbox((TCX + .0008, .0390, .2060), (.0390, .0210, .0420), .0040), k=.0030), splate(hol_, .17, .2024, 'xy', .0020), sbox((.0001, .0590, .1885), (.0266, .0300, .0140), .0020), k=.0010)
hs = cut(hs, stube([(HRX, 0, HRZ), (HRX, .0290, HRZ), (HRX + .0015, .0350, .2670), (HRX + .0030, .0370, .2480)], .0066, 4), k=.0008)
hou = cast(hs, h=.0016, tol=.00014)
hou = e.thin(hou, 21000).trim_by_plane([0, 0, 1], HB0).trim_by_plane([0, 1, 0], YT)
hou -= U([cyl((x, y, HF_), (x, y, HF_ + .012), .0088 if y > .1 or x > 0 else .0092, n=32) for x, y in TRAY_], [cyl((x, y, .18), (x, y, .21), .0033, n=24) for x, y in TRAY_], cyl((TCX, .04, TCZ), (TCX, .08, TCZ), .0100, n=48), cyl((TCX, .0420, TCZ), (TCX, .0510, TCZ), .0165, n=64), cyl((TCX, .0665, TCZ), (TCX, .08, TCZ), .01244, n=48),
         turn([(0, .0000), (.02735, .0000), (.02735, YT + .0034), (.0234, YT + .0034), (.0234, .0200), (0, .0200)], (TCX, 0, TCZ), (0, 1, 0), 72), [screwhole((x, YT, z), (0, -1, 0), .006, .0108) for x, z in STI],
         cyl((HRX, .00, HRZ), (HRX, .0240, HRZ), .0082, n=40), cyl((.0160, .0380, .2500), (.0225, .0380, .2577), .0022, n=16), cyl((.0220, .0380, .2577), (.04, .0380, .2577), .00354, n=24), cyl((.02391, .00, .1985), (.02277, .0200, .1985), .00470, n=28), cyl((.0225, .0190, .1985), (.0190, .0330, .1990), .0034, n=20))
hou = e.thin(hou, int(hou.num_tri() * .75))
sk = [box((0, .2, HB0), (.2, .6, .0010)), box((0, YT, .23), (.2, .0010, .2)), turn([(0, 0), (.0278, 0), (.0278, YT + .0037), (.0230, YT + .0037), (.0230, .02), (0, .02)], (TCX, 0, TCZ), (0, 1, 0), 72), cyl((TCX, .0497, TCZ), (TCX, .08, TCZ), .0168, n=40)] + [cyl((x, y, HF_ - .0004), (x, y, HF_ + .001), .0089, n=28) for x, y in TRAY_]
bright, rough = split(hou, U(sk))
R_H, R_S, R_L = .00825, .0036, .0048                                                # pipe from the heater, and the two small ones
beads = lambda r, L0, at, wall: [(r - wall, 0), (r, 0)] + [q for a in at for q in ((r, a - .0016), (r + .0010, a - .0006), (r + .0010, a + .0006), (r, a + .0016))] + [(r, L0 - .0008), (r - .0006, L0), (r - wall, L0)]
tubes = U(turn(beads(R_H, .1070, (.0730, .1040), .0012), (HRX, .0180, HRZ), (0, -1, 0), 40), turn(beads(R_S, .0350, (.0080, .0315), .0009), (.0225, .0380, .2577), (1, 0, 0), 28))
dl = unit(V(.50, -.866, 0))
tubes += pipe(bent([(.0230, .0160, .1985), (.0238, .0020, .1985), V(.0238, .0020, .1985) + dl * .0300], [.0060]), R_L, 28, smooth=False) - pipe(bent([(.0229, .0180, .1985), (.0238, .0020, .1985), V(.0238, .0020, .1985) + dl * .0320], [.0060]), R_L - .0010, 28, smooth=False) + turn([(R_L - .0004, -.0016), (R_L + .0010, -.0006), (R_L + .0010, .0006), (R_L - .0004, .0016)], V(.0238, .0020, .1985) + dl * .0268, dl, 28)
stub_ = turn([(.0100, 0), (.0125, 0), (.0125, .0325), (.0135, .0338), (.0135, .0348), (.0125, .0362), (.0121, .0374), (.0100, .0374)], (TCX, .0667, TCZ), (0, 1, 0), 48)
HUP = V(0, 0, .055)
TH = xf((0, .2000, RIM_))
P('inlet_housing', 'Water inlet housing', [(rough, 'alu_rough'), (bright, 'machined'), (U(tubes, stub_).simplify(3e-5), 'steel')], TH, out=HUP, fits='stud_m6_upper water_inlet_stud bypass_hose', fn='The lid of the coolant tunnel between the banks. Coolant comes in at the thermostat end, runs the whole length of the block and reaches the pump at the front. Return pipes of the heater and the throttle end in it too.',
  note='Outline, bolts and the shape of the thermostat seat are scaled from Toyota’s view from below (RM917E 14-16), from the block’s own holes (RM917E 14-61) and from the view of the seat (RM915E 16-35), good to 1 or 2 mm. Heights, wall thickness and the way inside are by eye. The place of the two thin pipes is taken from the seat’s view; how far they stand out is by eye.')
L('inlet_housing_bolt', 'Inlet housing bolt', 'cooling', [(screwbolt(.006, .0190, threaded=.0140, n=18), 'dark_steel')], [ENG @ xf((x, y, HF_)) for k, (x, y) in enumerate(TRAY_) if k not in (0, 7)], out=HUP + V(0, 0, .040), thread=(.006, .001, .0105), fits='block', fn='Eight bolts and two nuts hold the housing down on its bead of sealant.', src='der', note='Count, places and 8.0 N·m are Toyota’s (RM917E 14-16). M6 suits the torque and the studs. Length by eye.')
L('inlet_housing_nut', 'Inlet housing nut', 'cooling', [(hexnut(.006, n=20), 'dark_steel')], [ENG @ xf((*TRAY_[k], HF_)) for k in (0, 7)], out=HUP + V(0, 0, .040), thread=(.006, .001, .0052), fits='stud_m6_upper', fn='Two of the ten fastenings are nuts on studs, which guide the housing onto its place.', src='der', note='Count, places and 8.0 N·m are Toyota’s (RM917E 14-16), on the M6 studs of RM917E 14-61.')

# ---- thermostat: local z toward the transmission, z = 0 in the middle of its flange -----------------------------------------------------------------
TT = xf((TCX, YT + .0017, TCZ), TO_C)
LIFT, SHUTZ = .0100, YT + .0017 - .0510                                             # how far it opens (RM915E 16-26); the wall round the bypass opening, seen from the flange
BYB = -.0371                                                                        # underside of the small disc while cold
REST = BYB - SHUTZ                                                                  # after this much of its way the disc lies on the wall and stays there; the stem goes on through it


def cone_spring(r0, r1, wire, z0, z1, turns, dead=.75, n=12, seg=30):
    """Compression spring that is wider at one end, ends ground flat: r0 at z0, r1 at z1."""
    a, b = z0 - wire * .55, z1 + wire * .55
    t = np.linspace(0, turns, int(turns * seg) + 1)
    f = np.clip((t - dead) / (turns - 2 * dead), 0, 1)
    lo, hi = a + wire * (1 + 1.9 * dead * np.minimum(t / dead, 1) * .5), b - wire * (1 + 1.9 * dead * np.minimum((turns - t) / dead, 1) * .5)
    r, z, q = r0 + (r1 - r0) * f, lo * (1 - f) + hi * f, 2 * np.pi * t
    return pipe(np.column_stack([r * np.cos(q), r * np.sin(q), z]), wire, n, smooth=False).trim_by_plane([0, 0, 1], z0).trim_by_plane([0, 0, -1], -z1)


def thermostat(lift=0.):
    """The thermostat with its valve moved down by `lift`: 0 is cold and shut."""
    pol_ = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    # flange with the raised ring that is the seat of the large valve, and the skirt under it
    fl = turn([(.0170, -.0030), (.0180, -.0030), (.0180, -.0005), (.0260, -.0005), (.0260, .0005), (.0184, .0005), (.0176, .0013), (.0176, .0052), (.0168, .0060), (.0146, .0060), (.0146, .0051), (.0164, .0051), (.0167, .0046), (.0167, .0002), (.0170, -.0005)], n=72) - cyl((*pol_(125, .0207), -.01), (*pol_(125, .0207), .01), .0017, n=16)
    arcs = []
    for a in (73, 253):
        q = [pol_(a + d, .0222) for d in np.linspace(-33, 33, 12)] + [pol_(a + d, .0182) for d in np.linspace(33, -33, 12)]
        arc = face2(q) - ring(*[CS.square([.0050, .0010], True).rotate(a + s * 21 + 90).translate(pol_(a + s * 21, .0203)) for s in (-1, 1)])
        arcs.append(arc.extrude(.0012).translate([0, 0, .0004]))
        prof = catmull([(.0194, .0010), (.0187, .0058), (.0160, .0103), (.0118, .0147), (.0058, .0181), (0, .0189)], 5)
        w_ = np.interp(np.arange(len(prof)), [0, 5, 10, 25], [.0150, .0100, .0056, .0060])
        arcs += [M.batch_hull([place(box((u, 0, v), (.0011, float(w), .0011)), (0, 0, 0), rot('z', a)) for (u, v), w in ((p, wp), (q_, wq))]) for (p, wp), (q_, wq) in zip(zip(prof, w_), list(zip(prof, w_))[1:])]
    top = turn([(0, .0150), (.0030, .0150), (.0036, .0170), (.0034, .0188), (.0024, .0195), (0, .0195)], n=28)
    # frame: two legs with folded edges and a floor with a hole, all inside a circle of 44.3 mm; on the floor lies the plate the large spring stands on
    side = CS([[(-.0230, -.0003), (-.0230, -.0240), (-.0208, -.0290), (-.0190, -.0312), (.0190, -.0312), (.0208, -.0290), (.0230, -.0240), (.0230, -.0003), (.0186, -.0003), (.0186, -.0062), (.0205, -.0062), (.0205, -.0078), (.0190, -.0098), (.0190, -.0226), (.0183, -.0271), (.0124, -.0271), (.0124, -.0301), (-.0124, -.0301), (-.0124, -.0271), (-.0183, -.0271), (-.0190, -.0226), (-.0190, -.0098), (-.0205, -.0078), (-.0205, -.0062), (-.0186, -.0062), (-.0186, -.0003)]])
    ribs = side.extrude(.0120).translate([0, 0, -.0060]) - side.offset(.0001).extrude(.0098).translate([0, 0, -.0049])
    web = side.extrude(.0110).translate([0, 0, -.0055]) - CS([[(-.0210, .01), (-.0210, -.0238), (-.0198, -.0284), (-.0186, -.0301), (.0186, -.0301), (.0198, -.0284), (.0210, -.0238), (.0210, .01)]]).extrude(.02).translate([0, 0, -.01])
    up_ = np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).astype(float)
    tub = turn([(0, -.0400), (.0190, -.0400), (.0208, -.0290), (.02215, -.0240), (.02215, .0010), (0, .0010)], n=72)
    frame = (place(U(ribs, web), (0, 0, 0), up_) ^ tub) + turn([(.0106, -.0312), (.0136, -.0312), (.0136, -.0301), (.0106, -.0301)], n=56)
    frame = place(frame - cyl((0, 0, -.04), (0, 0, -.0300), .0106, n=56), (0, 0, 0), rot('z', -17))
    plate = turn([(.0083, -.0236), (.0088, -.0230), (.0093, -.0230), (.0093, -.0243), (.0166, -.0243), (.0177, -.0252), (.0177, -.0265), (.0170, -.0272), (.01175, -.0272), (.01175, -.0292), (.0112, -.0298), (.0104, -.0298), (.0104, -.0289), (.0108, -.0286), (.0108, -.0262), (.0104, -.0255), (.0083, -.0255)], n=64)
    still = [(U(fl, arcs, top, frame, plate), 'steel')]
    pin = turn([(0, .0060 - lift), (.0024, .0060 - lift), (.0024, .0152), (0, .0152)], n=24)
    # what moves: valve disc with its rubber, the capsule, and the stem with the head that carries the small disc
    disc = turn([(.0078, .0020), (.0120, .0020), (.0158, .0026), (.0160, .0030), (.0160, .0036), (.0128, .0036), (.0092, .0046), (.0078, .0046)], n=64)
    seat = turn([(.0136, .0034), (.0160, .0034), (.0160, .0046), (.0154, .0051), (.0136, .0051)], n=64)
    wax = turn([(0, -.0248), (.0072, -.0248), (.0081, -.0240), (.0081, .0036), (.0076, .0050), (.0054, .0054), (.0054, .0098), (.0046, .0106), (0, .0106)], n=48) - place(box((.0084, 0, -.0152), (.0014, .0022, .0088)), (0, 0, 0), rot('z', 73))
    stem = turn([(0, BYB - .0028), (.0033, BYB - .0028), (.00415, BYB - .0014), (.00415, BYB), (.00355, BYB), (.00355, -.0244), (0, -.0244)], n=36)
    spring = cone_spring(.01505, .0131, .0012, -.0244, .0021 - lift, 3.6)
    # the small disc slides on the stem; its spring holds it against the head and gives way once it lies on the wall
    d0 = BYB - min(lift, REST)
    by = turn([(.0037, d0), (.0136, d0), (.0140, d0 + .0002), (.01525, d0 + .0024), (.0149, d0 + .0028), (.0127, d0 + .0028), (.0122, d0 + .0020), (.0037, d0 + .0020)], n=64)
    soft = cone_spring(.0110, .0058, .00055, d0 + .0019, -.0247 - lift, 3.2, n=8, seg=30)
    jig = turn([(0, -.0034), (.0014, -.0034), (.0021, -.0028), (.0021, -.0020), (.0009, -.0014), (.0009, .0022), (.0022, .0026), (.0022, .0032), (.0010, .0036), (0, .0036)], (*pol_(125, .0207), 0), n=20).translate((TT[:3, :3].T @ V(0, 0, -.00077)).tolist())      # loose in its hole, so it hangs on the lower edge
    down = lambda m: m.translate([0, 0, -lift])
    return still + [(pin, 'machined'), (down(U(disc, stem)), 'steel'), (by, 'machined'), (down(seat), 'rubber'), (down(wax), 'copper'), (U(spring, soft), 'steel'), (jig, 'brass')]


P('thermostat', 'Thermostat', [(put(m, TT), t) for m, t in thermostat()], TT, out=V(0, -.0550, 0), fits='thermostat_gasket', fn='Wax in the copper capsule swells as it gets warm and pushes the capsule off the pin. That opens the large valve to the radiator, and the small disc at the other end shuts the bypass. The disc comes to rest before the large valve is fully open; then its own spring gives way. The jiggle valve is a loose pin that lets air out while the system is being filled.',
  note='It starts to open at 80 to 84 °C (RM915E 14-155, 16-35), stands open 10 mm or more at 95 °C and is shut below 77 °C (RM915E 16-26); here it opens 10 mm. Bridge from above and jiggle valve are scaled from Toyota’s view of it in its seat (RM915E 16-35), everything seen from the side from RM915E 16-26, with 52 mm across the flange. That view shows the small disc on a stem with a spring behind it. Thickness of the sheet, the inside, and the 4 mm the small disc moves before it shuts are by eye.')
gm = turn([(.0230, -.0017), (.0271, -.0017), (.0273, -.0014), (.0273, .0014), (.0271, .0017), (.0230, .0017), (.0230, .0005), (.0260, .0005), (.0260, -.0005), (.0230, -.0005)], n=72)
P('thermostat_gasket', 'Thermostat gasket', [(put(gm, TT), 'rubber')], TT, out=V(0, -.0550, 0), fits='thermostat inlet_housing water_inlet', fn='A rubber ring that wraps the edge of the thermostat and is squeezed between housing and water inlet. New each time.', note='Shape from RM915E 14-155. Section by eye.')

# ---- water inlet and the pipe from the radiator --------------------------------------------------------------------------------------------------
S0_, SD = V(-.0316, -.0520, .2153), unit(V(-.9703, 0, -.2419))                      # socket of the pipe: start and direction. 14 degrees down toward the front of the van, as on NCF209E EG-60 (8 to 18); in the car, where the engine leans back, that is close to level. High enough for the hood of the gearbox bell to pass 3 mm below the pipe when the gearbox comes off
S1_ = S0_ + SD * .0240
YI = -.0014                                                                         # front of its flange
wi = splate(flp, YI, YT, 'xz', .0016)
wi = join(wi, scyl((TCX, YT - .002, TCZ), (TCX, -.0085, TCZ), .0272, .0240, e=.0060), k=.0030)
wi = join(wi, stube([(TCX, -.0050, TCZ), (TCX, -.0230, .2320), (-.0035, -.0405, .2292), (-.0150, -.0505, .2230), S0_ - SD * .0030, S0_ + SD * .0060], [.0215, .0215, .0195, .0186, .0190, .0205], 5), scyl(S0_, S1_, .0208, .0210, e=.0010), k=.0050)
SPX = V(-.0275, -.0520, .2446)                                                      # seat of the screw-in part
wi = join(wi, scyl(SPX - V(0, 0, .0160), SPX, .0105, .0090, e=.0008), k=.0030)
wi = cut(wi, join(scyl((TCX, .02, TCZ), (TCX, -.0060, TCZ), .0232, .0200, e=.0050), stube([(TCX, -.0020, TCZ), (TCX, -.0220, .2318), (-.0040, -.0398, .2287), (-.0152, -.0503, .2226), S0_ - SD * .0030, S0_ + SD * .0100], [.0180, .0170, .0150, .0143, .0143, .0143], 5), k=.0040), k=.0008)
wi = cut(wi, [scyl((x, YI, z), (x, -.06, z), .0094, e=.0004) for x, z in STI[:2]] + [scyl((*[STI[2][0], YI, STI[2][1]],), (STI[2][0], -.0170, STI[2][1]), .0098, e=.0004), sbox((STI[2][0], -.0092, STI[2][1] - .0150), (.0196, .0156, .0300), .0008)], k=.0008)
win = cast(wi, h=.0014, tol=.00012)
win = e.thin(win, 14000).trim_by_plane([0, -1, 0], -YT)
win -= U([cyl((x, YI, z), (x, -.0120, z), .0090, n=32) for x, z in STI], [cyl((x, -.0110, z), (x, .02, z), .0034, n=24) for x, z in STI], turn([(0, .0040), (.0170, .0040), (.0170, .0222), (.0182, .0238), (.0182, .03), (0, .03)], S0_, SD, 56), cyl(SPX, SPX + V(0, 0, .02), .0088, n=32), screwhole(SPX, (0, 0, 1), .010, .0165, p=.00125, x=(1, 0, 0)), turn([(0, -.0008), (.0050, -.0008), (.0058, .0002), (0, .0002)], SPX, n=24), turn([(0, .0010), (.0234, .0010), (.0234, .02), (0, .02)], (TCX, 0, TCZ), (0, 1, 0), 72))
win = e.thin(win, int(win.num_tri() * .75))
win -= turn([(0, .0042), (.01702, .0042), (.01702, .0222), (.0180, .0235), (.0300, .0235), (.0300, .0300), (0, .0300)], S0_, SD, 72)      # the socket's bore and end face again, crisp
bright, rough = split(win, U([box((0, YT, .23), (.2, .0010, .2))], [cyl((x, YI + .0004, z), (x, YI - .001, z), .0086, n=28) for x, z in STI], turn([(0, .0036), (.0174, .0036), (.0174, .0218), (.0186, .02348), (.0300, .02348), (.0300, .03), (0, .03)], S0_, SD, 56), cyl(SPX - V(0, 0, .0004), SPX + V(0, 0, .001), .0094, n=28)))
TI = xf((TCX, YT, TCZ), TO_C)
IOUT = V(0, -.1000, 0)
P('water_inlet', 'Water inlet', [(rough, 'alu_rough'), (bright, 'machined')], TI, out=IOUT, via=[V(0, -.0500, 0)], fits='thermostat_gasket water_inlet_stud inlet_pipe_oring', fn='Cover over the thermostat. The pipe from the radiator plugs into its side.', note='Flange with three ears as on the seat it covers (RM915E 16-35); cup, bend and socket after RM915E 14-155 and NCF209E EG-60, by eye. It bends toward the front of the van, under the end of the front cylinder head.')
ip_ = U(zeroed(thread(.010, .00125, -.0084, -.0008, 20), .010, .00125), turn([(0, -.0094), (.0036, -.0094), (.0041, -.0086), (.0041, .0010), (0, .0010)], n=28), cyl((0, 0, 0), (0, 0, .0062), .0070 / math.cos(math.pi / 6), n=6) ^ turn([(0, 0), (.0072, 0), (.0081, .0008), (.0081, .0054), (.0070, .0062), (0, .0062)], n=40),
        turn([(0, .0060), (.0044, .0060), (.0044, .0074), (.0024, .0078), (.0024, .0132), (.0029, .0140), (.0029, .0152), (.0022, .0162), (0, .0162)], n=28))
P('inlet_part', 'Screw-in part in the water inlet', [(put(ip_, xf(SPX)), 'steel')], xf(SPX), out=IOUT + V(0, 0, .040), via=[V(0, 0, .0140), V(0, -.0500, .0140)], thread=(.010, .00125, .0070), fits='water_inlet', fn='Screwed into the water inlet beside the pipe from the radiator.', note='Toyota draws a hexagon with one post on it at this place (NCF209E EG-60) but does not name it, and no step mentions it. All sizes by eye. What it is for is not known.')
L('water_inlet_stud', 'Water inlet stud', 'cooling', [(screw_stud(.006, .0104, .0180), 'steel')], [ENG @ xf((x, YT, z), TO_C) for x, z in STI], out=V(0, -.0300, 0), thread=(.006, .001, .0100), fits='inlet_housing', fn='Stays in the housing and carries the water inlet.', note='Places scaled from RM915E 16-35, whose drawing shows nuts on studs. Size by eye; M6 suits the torque.')
L('water_inlet_nut', 'Water inlet nut', 'cooling', [(hexnut(.006, n=20), 'dark_steel')], [ENG @ xf((x, YI, z), TO_C) for x, z in STI], out=IOUT + V(0, -.0550, 0), via=[V(0, -.0092, 0), [V(0, -.0092, 0)] * 2 + [V(0, -.0092, -.0300)], [V(0, -.0100, 0)] * 2 + [V(0, -.0700, -.0300)]], thread=(.006, .001, .0052), fits='water_inlet_stud', fn='Three nuts hold the water inlet.', src='der', note='Three, 8.0 N·m (RM915E 16-35). The text there says bolts, the drawing shows nuts. Hexagon by eye.')
PR, SOCK = .0150, S0_ + SD * .0048                                                  # pipe: outside radius, and where its end stands in the socket
p1 = S0_ + SD * .1300
path = np.array([SOCK + SD * q for q in np.linspace(0, .1740, 13)])
tb_ = pipe(path, PR, 44, smooth=False)
hole_ = pipe(np.vstack([[path[0] - SD * .002], path, [path[-1] + (path[-1] - path[-2]) * .1]]), PR - .0015, 44, smooth=False)
end = unit(path[-1] - path[-2])
tb_ += turn([(PR - .0008, .0035), (.0162, .0042), (.0167, .0050), (.0167, .0060), (PR - .0008, .0062)], SOCK, SD, 56) + turn([(PR - .0008, .0096), (.0167, .0098), (.0167, .0108), (.0162, .0116), (PR - .0008, .0122)], SOCK, SD, 56) + turn([(PR - .0008, -.0104), (PR + .0004, -.0100), (PR + .0022, -.0084), (PR + .0022, -.0032), (PR + .0006, -.0012), (PR - .0008, -.0010)], path[-1], end, 56) + turn([(PR - .0008, -.0440), (PR + .0008, -.0432), (PR + .0013, -.0422), (PR + .0008, -.0412), (PR - .0008, -.0404)], path[-1], end, 56)      # the end the hose is pushed over, and the ring it comes to rest on
tb_ -= hole_
UP = V(SD[2], 0, -SD[0])                                                            # square to the pipe, away from the crankshaft
BKB, BKY = (-.1125, .2262), -.0650                                                  # the bolt of its bracket (x, z), and the face of the boss on the front head
bk_ = V(BKB[0], 0, BKB[1]) - V(SOCK[0], 0, SOCK[2])
BKT, BKH = float(bk_ @ SD), float(bk_ @ UP)                                         # how far along the pipe the bracket stands, and how high its hole is over the middle of the pipe
at_ = lambda t, h: SOCK + SD * t + UP * h
q_ = [(BKT + .0120 * math.cos(a), BKH + .0120 * math.sin(a)) for a in np.linspace(0, math.pi, 25)] + [(BKT - .0120, -.0040), (BKT + .0180, -.0040), (BKT + .0180, .0090), (BKT + .0128, .0205)]
flat = lambda p: face2([(at_(*q)[0], at_(*q)[2]) for q in p])
slot = CS.batch_hull([pol(at_(BKT, .0135 + d)[0], at_(BKT, .0135 + d)[2], .0033, 24) for d in (-.0025, .0025)])
bkt = cut_y(flat(q_) - pol(*BKB, .0045, 28) - slot, BKY - .0030, BKY)
e0_, e1_ = at_(BKT + .0128, .0205), at_(BKT + .0180, .0090)                         # the slanted outer edge, folded over toward the pipe
ed = unit(e1_ - e0_)
en = np.cross(ed, V(0, 1, 0))
fold = face2([(0, 0), (.0235, 0), (.0235, .0100), (.0120, .0270), (.0055, .0270)]) - pol(.0085, .0140, .0026, 24)
bkt += put(ext(fold, -.0026 if en @ SD > 0 else 0, 0 if en @ SD > 0 else .0026, 'xy'), xf(V(e0_[0], BKY - .0030, e0_[2]), z=en, x=ed))
bkt -= hole_
TPI = xf(SOCK, z=SD, x=(0, 1, 0))
PIO = V(-.0600, -.1000, 0)
P('inlet_pipe', 'Water inlet pipe', [(U(tb_, bkt).simplify(3e-5), 'steel')], TPI, out=PIO, via=[SD * .0260], fits='inlet_pipe_oring', fn='Carries coolant from the lower radiator hose to the thermostat, along the end of the front cylinder head.', note='A straight pipe with a ring, a widened end for the hose and a bracket with two holes that stands square on it, on the side toward the transmission, with its outer edge folded over the pipe: RM915E 14-155, NCF209E EG-60. EG-60 gives 8 to 18 degrees of slope, about 28 mm of width and about 155 mm of length outside the socket, RM915E 14-155 about 120; 14 degrees, 30 and 155 mm are used. How high it lies is by eye: just high enough for the gearbox to slide off below it. With the bracket beside the pipe as here, EG-60 puts the bolt 55 mm in front of the socket and 34 mm over the middle of the pipe, RM915E 14-155 up to 82 and 54; here it is 52 and 30, close under the end of the head. Toyota says the bolt goes into the cylinder head, but no page shows where on this engine; the lug it meets is by eye. On the 3.3 liter engine (DR012N EG-41) the bolt sits further out, on the other side of the camshaft sensor.')
P('inlet_pipe_oring', 'Inlet pipe O-ring', [(put(oring(.01610, .0012, 1., 56), xf(SOCK + SD * (.0079 - .0012), z=SD)), 'rubber')], TPI, out=PIO + SD * -.0300, via=[SD * .0260], fits='water_inlet inlet_pipe', flex='inlet_pipe water_inlet', fn='Seals the pipe in its socket. New each time, with soapy water so it slides in.', note='RM915E 14-155, 16-35. Size by eye.')
L('inlet_pipe_bolt', 'Inlet pipe bolt', 'cooling', [(screwbolt(.008, .0200, threaded=.0178, n=18), 'dark_steel')], [ENG @ xf((BKB[0], BKY - .0030, BKB[1]), TO_C)], out=PIO + V(0, -.0500, 0), via=[V(0, -.0300, 0)], thread=(.008, .00125, .0140), fits='inlet_pipe', fn='Holds the pipe’s bracket to the end of the front cylinder head.', note='20 N·m is Toyota’s (RM915E 16-35); M8 suits it. Length, about 20 mm, from RM915E 14-155. For the place see the pipe.')

# ---- water outlet: a bridge between the timing ends of the two heads, drawn in the van's frame ----------------------------------------------------------------------
CX_ = -.0140                                                                        # middle of the column between the two pads
NK, NU = W(-.0331, .3750, .4527), unit(V(-math.sin(math.radians(15.8)), 0, math.cos(math.radians(15.8))))      # top of the filler neck, and the way it points: straight up in the van, where the engine leans back by 15.8 degrees
KC = .82                                                                            # neck and cap are of the small kind, 41 mm across the cap: this much of the shapes below
mid_w = {b: (J.frame_(b) @ [*np.mean(big_(J.window(b, 'timing')), 0), 0, 1])[:3] for b in (1, -1)}
SEATW = {'rear stud': .0195, 'rear bolt': .0330, 'front stud': .0195, 'front bolt': .0195}
OB = {k: (V(*p) + V(0, 0, SEATW[k]), kind, b) for k, (p, kind, b) in J.OUTLETBOLTS.items()}
SNS = W(.0530, .3985, .3205)                                                        # seat of the temperature sensor
HO1 = W(-.1100, .3915, .3850)                                                       # end of the hose neck. Cap and neck stand where the lines of sight of the engine bay photo (another Sienna with this engine) and of Toyota's picture P20049 meet
HOD = unit(HO1 - W(-.0840, .3877, .3960))                                           # the way it points: to the front of the van, 23 degrees down here and 7 degrees down there, a little toward the belt side
HO0 = HO1 - HOD * .0370
NIP = NK - NU * .0112                                                               # height of the overflow pipe
POST, TAB = W(-.0040, .4040, .3440), W(-.0260, .4100, .3550)                        # small post with a tapped hole, and a tab with a hole
BYZ = .2560                                                                         # height of the bypass pipe where it leaves
fl_ = [splate([(p, q) for p, q in big_(J.side(b, 'outlet'))], -.0010, .0105, 'xy', .0018).at(spot(b, J.MID[b]), J.frame_(b)[:3, :3]) for b in (1, -1)]
arm = lambda g: [stube([mid_w[1] + FN(1) * .0030, mid_w[1] + FN(1) * .0080, W(.0400, .3868, .3030), W(.0180, .3830, .3050), W(CX_, .3815, .3040)], [.0142 + g, .0136 + g, .0135 + g, .0135 + g, .0140 + g], 5), stube([mid_w[-1] + FN(-1) * .0030, mid_w[-1] + FN(-1) * .0100, W(-.0420, .3745, .3040), W(-.0270, .3780, .3050), W(CX_, .3815, .3040)], [.0142 + g, .0138 + g, .0136 + g, .0136 + g, .0140 + g], 5)]
col = lambda g: [stube([W(CX_, .3795, .2560), W(CX_, .3800, .2850), W(CX_, .3820, .3150), W(-.0150, .3830, .3420), W(-.0165, .3815, .3750), W(-.0200, .3790, .4050), NK - NU * .0220], [.0165 + g, .0165 + g, .0165 + g, .0170 + g, .0155 + g, .0118 + g, .0112 + g], 5),      # up from the bridge to the filler neck
                 stube([W(-.0160, .3825, .3560), W(-.0400, .3835, .3830), HO0 + HOD * .0100], [.0150 + g, .0150 + g, .0155 + g], 6),      # over into the hose neck
                 stube([NK - NU * .0150, NK - NU * .0220, W(-.0430, .3752, .4193), W(-.0640, .3806, .4040), HO0 + HOD * .0160 - V(0, .0050, 0)], [.0112 + g] * 5, 5),      # the slim pipe that shows in the photo, from the hose neck up to the filler neck
                 stube([W(-.0190, .3795, .3930), W(-.0500, .3795, .4035)], [.0108 + g] * 2, 2)]      # and the corner between them, closed on 14-203
o_ = join(fl_, arm(0), k=.0040)
o_ = join(o_, col(0), scyl(NK - NU * .0190, NK, .0154, e=.0004), scyl(HO0, HO1 - HOD * .0270, .0178, e=.0050), scyl(HO0, HO1 + HOD * .0030, .0168, e=.0008), scyl(W(CX_, .3795, BYZ), W(CX_, .3580, BYZ), .0156, e=.0012), k=.0045)
o_ = join(o_, [scyl(p - V(0, 0, .0240), p + V(0, 0, .0004), *((.0098, .0095) if "stud" in k else (.0112, .0100)), e=.0008) for k, (p, _, _) in OB.items()], scyl(SNS - V(0, 0, .0310), SNS, .0118, .0104, e=.0008), scyl(NIP, NIP + V(0, .0190, 0), .0056, .0052, e=.0008),
          scyl(POST - V(0, 0, .0270), POST, .0070, .0066, e=.0006), splate([tuple(q) for q in CS.batch_hull([CS.circle(.0082, 28).translate(TAB[:2].tolist()), CS.circle(.0090, 28).translate(W(-.0180, .3950, 0)[:2].tolist())]).to_polygons()[0]], TAB[2] - .0090, TAB[2], 'xy', .0008), k=.0035)
o_ = cut(o_, join(arm(-.0034), col(-.0036), scyl(HO0 + HOD * .0040, HO1 + HOD * .01, .0138, .0140, e=.0004), scyl(W(CX_, .3795, BYZ), W(CX_, .3600, BYZ), .0112, e=.0010), k=.0030), k=.0010)
o_ = cut(o_, [scyl(p, p + V(0, 0, .03), .0104, e=.0004) for p, _, _ in OB.values()], k=.0006)
wo = cast(o_, h=.0016, tol=.00014)
wo = e.thin(wo, 21000)
wo = wo.trim_by_plane([0, -1, 0], -float(W(0, .4225, 0)[1]))                       # room for the rear timing cover
wo -= U([put(J.side(b, 'outlet').offset(.0100, m3.JoinType.Round, 2., 24).extrude(.0400).translate([0, 0, J.GT - .0400]), J.frame_(b)) for b in (1, -1)])      # the two pads end on their gaskets
for k, side_ in (('rear stud', (.0150, 0)), ('front stud', (0, .0150))):           # the two stud bosses end at the edge of their pad: beside them stand the wall of the head and the flange of the manifold
    b = OB[k][2]
    foot_ = (np.linalg.inv(J.frame_(b)) @ [*J.OUTLETBOLTS[k][0], 1])[:2]
    wo -= put((CS.square([.0300, .0300], True).translate(foot_ + np.array(side_)) - J.side(b, 'outlet')).extrude(.0500).translate([0, 0, J.GT - .0005]), J.frame_(b))
small = lambda m: put(m, xf(NK, z=NU, x=(1, 0, 0)) @ np.diag([KC, KC, KC, 1.]))      # the mouth of the filler neck and the cap are drawn upright around the middle of the mouth
lipc = small(turn([(.0180, -.0030), (.0208, -.0030), (.0214, -.0024), (.0214, -.0006), (.0208, 0), (.0164, 0), (.0160, -.0006), (.0160, -.0030)], n=72))
wo = wo.trim_by_plane((-NU).tolist(), -float(NK @ NU)) + lipc
wo -= U([put(J.window(b, 'timing').extrude(.0120).translate([0, 0, -.004]), J.frame_(b)) for b in (1, -1)], [cyl(p - V(0, 0, .05), p + V(0, 0, .01), .0044, n=28) for p, _, _ in OB.values()], [cyl(p, p + V(0, 0, .02), .0104, n=36) for p, _, _ in OB.values()],
         small(turn([(0, -.0260), (.0112, -.0260), (.0112, -.0205), (.0152, -.0205), (.0152, -.0010), (.0160, .0004), (0, .0004)], n=64)), [small(box((s * .0212, 0, -.0015), (.0040, .0120, .0040))) for s in (-1, 1)],
         screwhole(SNS, (0, 0, 1), .012, .0125, p=.0015, x=(0, 1, 0)), cyl(SNS - V(0, 0, .0200), SNS - V(0, 0, .0120), .0052, n=24), turn([(0, -.0008), (.0060, -.0008), (.0069, .0002), (0, .0002)], SNS, n=28), cyl(SNS, SNS + V(0, 0, .02), .0125, n=32),
         cyl(W(CX_ - .0025 * .001 / .197, .3700, BYZ), W(CX_ + .0025 * .019 / .197, .35, BYZ), .0124, n=48), cyl(NIP + V(0, .0085, 0), NIP + V(0, .0365, 0), .00343, n=24), cyl(TAB - V(0, 0, .02), TAB + V(0, 0, .01), .0034, n=28), cyl(HO1, HO1 + HOD * .02, .022, n=40), cyl(HO1 - HOD * .02, HO1 + HOD * .02, .0139, n=48))
wo += turn([(.0160, -.0090), (.0176, -.0076), (.0179, -.0068), (.0179, -.0058), (.0176, -.0050), (.0160, -.0036)], HO1, HOD, 56) - cyl(HO1 - HOD * .02, HO1 + HOD * .02, .0139, n=48)
wo = e.thin(wo, int(wo.num_tri() * .75)) - stepped(xf(POST), .006, .0120, ENG, n=16)
sk = [put(box((0, .1, J.GT), (.2, .8, .0010)), J.frame_(b)) for b in (1, -1)] + [cyl(p - V(0, 0, .0004), p + V(0, 0, .001), .0102, n=32) for p, _, _ in OB.values()] + [small(turn([(0, -.0210), (.0155, -.0210), (.0155, -.0032), (.03, -.0032), (.03, .001), (0, .001)], n=64)), cyl(SNS - V(0, 0, .0004), SNS + V(0, 0, .001), .0104, n=28), cyl(POST - V(0, 0, .0004), POST + V(0, 0, .001), .0062, n=28), cyl(TAB - V(0, 0, .0004), TAB + V(0, 0, .001), .0076, n=28), turn([(0, -.0010), (.0160, -.0010), (.0160, -.0275), (.0200, -.0275), (.0200, .0010), (0, .0010)], HO1, HOD, 48)]
bright, rough = split(wo, U(sk))
nip_ = turn(beads(.0035, .0230, (.0195,), .0009), NIP + V(0, .0095, 0), (0, 1, 0), 28)
TO_ = np.linalg.inv(ENG) @ xf(W(CX_, .3800, .3000))
OOUT = V(0, 0, .1500)
P('water_outlet', 'Water outlet', [(put(m, np.linalg.inv(ENG)), t) for m, t in ((rough, 'alu_rough'), (bright, 'machined'), (nip_, 'steel'))], TO_, out=OOUT, fits='intake_gasket_r intake_gasket_f bypass_pipe stud_in_r stud_in_f', fn='Collects the hot coolant from the timing ends of both heads. From here it goes down to the radiator, or back through the bypass pipe while the engine is cold. The filler neck of the system stands on top.',
  note='Bridge with a pad on each head, filler neck on top, a wide hose neck, a boss for the sensor, and beside it a small post with a tapped hole and a tab with a hole: RM915E 14-154 and 14-203, NCF209E EG-60. What the post and the tab hold is not named there; their places are good to about 8 mm. The pads, their openings and bolts are scaled from the heads’ side view (RM917E 14-43), good to 1 or 2 mm. The engine bay photo, of another Sienna with this engine, shows the same outlet: a small cap, level in the van (so it leans to the front on the engine bench, where the engine stands upright), a slim pipe below it that slopes to the front into the hose neck, and the thin overflow pipe toward the belt side. Cap and hose neck stand where the lines of sight of the photo and of Toyota’s view on 14-203 meet; at the cap they pass 1 mm from each other, at the end of the neck 2 to 5 mm. That end lies under the hose in the photo; it stands 77 mm in front of the top of the filler neck and 68 mm lower, good to about 8 mm. The slanted view on 14-154 misses the cap by 8 and the neck’s end by 20 mm, but it misses the bolts by up to 17 mm as well. The shape between the pads and the inside are by eye.')
byp = bent([W(CX_, .3690, BYZ), W(-.0115, .1720, BYZ), W(.0010, .1360, .2338), W(TCX, .1100, TCZ)], [.0300, .0300])
bt = pipe(byp, .0125, 40, smooth=False)
e0, e1 = unit(byp[0] - byp[1]), unit(byp[-1] - byp[-2])
bt += turn([(.0118, -.0070), (.0132, -.0058), (.0136, -.0050), (.0132, -.0042), (.0118, -.0030)], byp[-1], e1, 44)
bt -= pipe(np.vstack([[byp[0] + e0 * .001], byp, [byp[-1] + e1 * .001]]), .0112, 40, smooth=False)
P('bypass_pipe', 'Bypass pipe', [(put(bt.simplify(2e-5), np.linalg.inv(ENG)), 'steel')], TO_, out=OOUT, fits='water_outlet bypass_hose', fn='While the engine is cold, coolant goes straight back to the thermostat through this pipe instead of through the radiator.', note='A long straight pipe with a bend near its end, fixed in the outlet: RM915E 14-154, NCF209E EG-60. Width scaled from there, about 25 mm; length follows from the housing it leads to.')
hz = [W(TCX, .0770, TCZ), W(TCX, .0940, TCZ), byp[-1] + V(0, .0010, 0), byp[-1] - e1 * .0120, byp[-1] - e1 * .0240]
hse = hose(np.array(hz), .0164, .0040, 40, 5)
THO = np.linalg.inv(ENG) @ xf(W(TCX, .1050, TCZ))
P('bypass_hose', 'Bypass hose', [(put(hse, np.linalg.inv(ENG)), 'rubber')], THO, out=V(0, 0, .1000), fits='bypass_pipe inlet_housing', flex='bypass_pipe inlet_housing', fn='Short piece of hose between the bypass pipe and the housing. It gives a little as the engine warms up.', note='The step for the water outlet asks to connect it to this hose (RM915E 14-203). Size follows from the pipes, by eye.')
cl = band(.0164, .0100, .0009)
CLA = [W(TCX, .0895, TCZ), byp[-1] - e1 * .0140]
L('bypass_clamp', 'Bypass hose clamp', 'cooling', [(cl, 'steel')], [xf(CLA[0], z=(0, 1, 0), x=(0, 0, 1)), xf(CLA[1], z=-e1, x=unit(V(0, 0, 1) - e1 * e1[2]))], out=[V(0, -.0300, .1000), V(0, .0300, .1000)], fits='bypass_hose', flex='bypass_hose bypass_pipe inlet_housing', fn='Spring clamp. Squeeze its two tabs and it lets go of the hose.', note='Spring clamps are drawn on the neighboring hoses (RM915E 14-154). Size by eye.')
S_ = {k: p for k, (p, _, _) in OB.items()}
OUTB = OOUT + V(0, 0, .055)
for i, k, len_ in (('water_outlet_bolt', 'front bolt', .0385), ('water_outlet_bolt_long', 'rear bolt', .0520)):
    L(i, 'Water outlet bolt' + (', long' if 'long' in i else ', short'), 'cooling', [(screwbolt(.008, len_, threaded=.0200, n=18), 'dark_steel')], [xf(S_[k])], out=OUTB, via=None if 'long' in i else [V(0, 0, .0440), V(0, .0600, .0440)], thread=(.008, .00125, .0180), fits='head_r head_f', book='cooling/water_outlet_bolt', fn='One bolt and one nut hold the outlet on each head.', src='der', note='Two bolts, one long and one short in the drawing, 15 N·m (RM915E 14-154, 14-203). Places from the heads’ side view (RM917E 14-43); which side takes the long one and both lengths are by eye.')
L('water_outlet_washer', 'Plate washer', 'cooling', [(washer(.0043, .0092, .0018), 'steel')], [xf(S_[k]) for k in ('rear stud', 'front stud')], out=OOUT + V(0, 0, .030), fn='Spreads the load of the nut.', src='der', note='Two, under the nuts (RM915E 14-203). Size by eye.')
L('water_outlet_nut', 'Water outlet nut', 'cooling', [(hexnut(.008, af=.012, h=.0072, n=20), 'dark_steel')], [xf(S_[k] + V(0, 0, .0018)) for k in ('rear stud', 'front stud')], out=OUTB, thread=(.008, .00125, .0072), fits='stud_in_r stud_in_f', fn='Two nuts, on the studs of the heads.', src='der', note='Two nuts on M8 studs, 15 N·m (RM915E 14-203; RM917E 14-43). Hexagon and height by eye.')
# sensor
hx = cyl((0, 0, .0010), (0, 0, .0085), .0095 / math.cos(math.pi / 6), n=6) ^ turn([(0, 0), (.0097, 0), (.0110, .0018), (.0110, .0076), (.0096, .0085), (0, .0085)], n=44)
br_ = U(zeroed(thread(.012, .0015, -.0118, -.0008, 24), .012, .0015), turn([(0, -.0130), (.0046, -.0130), (.0050, -.0126), (.0050, .0010), (0, .0010)], n=32), turn([(0, -.0240), (.0024, -.0240), (.0036, -.0226), (.0036, -.0125), (0, -.0125)], n=28), hx, turn([(0, 0), (.0098, 0), (.0098, .0012), (0, .0012)], n=40))
sk_, pn_ = socket_(2, .0160, .0125, back=.0060, deep=.0130)
L('temp_sensor', 'Coolant temperature sensor', 'cooling', [(br_, 'brass'), (sk_.translate([0, 0, .0268]) + turn([(0, .0080), (.0068, .0080), (.0068, .0092), (.0060, .0100), (0, .0100)], n=36), 'black'), (pn_.translate([0, 0, .0268]), 'brass')], [xf(SNS, rot('z', 90))], out=OOUT + V(0, 0, .060), via=[V(0, 0, .0400)], thread=(.012, .0015, .0110), fits='water_outlet',
  fn='Its resistance falls as the coolant gets warmer. The engine computer reads it to set the fuel and to switch on the fans.', note='Upright in the water outlet with a square plug on top: RM915E 14-154. Size by eye. Its torque for this engine was not found.')
# cap: z = 0 on top of the neck
cp = turn([(0, .0042), (.0150, .0042), (.0166, .0030), (.0236, .0030), (.0246, .0020), (.0246, -.0056), (.0256, -.0056), (.0256, .0028), (.0244, .0042), (.0172, .0042), (.0156, .0056), (0, .0062)], n=80)
lug = [CS.batch_hull([pol(s * .0220, 0, .0120), pol(s * .0315, 0, .0050)]) for s in (-1, 1)]
cp += U([g.extrude(.0012).translate([0, 0, .0030]) for g in lug]) - cyl((0, 0, -.01), (0, 0, .01), .0246, n=80)
cp += U([M.batch_hull([box((s * .0296, y, .0030), (.0060, .0010, .0024)) for y in (-.0048, .0048)]) for s in (-1, 1)]) - cyl((0, 0, -.01), (0, 0, .01), .0246, n=80)
hook = turn([(.0222, -.0056), (.0250, -.0056), (.0250, -.0044), (.0222, -.0044)], n=80) ^ U([box((0, s * .0225, -.005), (.0200, .0080, .003)) for s in (-1, 1)])
cp += hook
leaf = turn([(.0030, .0006), (.0200, .0000), (.0204, .0004), (.0150, .0012), (.0030, .0030)], n=56)
cage = U(turn([(0, .0008), (.0036, .0008), (.0036, .0044), (0, .0044)], n=32), turn([(0, -.0180), (.0018, -.0180), (.0018, .0010), (0, .0010)], n=20), turn([(.0018, -.0186), (.0140, -.0186), (.0140, -.0162), (.0132, -.0162), (.0132, -.0176), (.0018, -.0176)], n=56))
pad = turn([(.0060, -.0205), (.0136, -.0205), (.0138, -.0200), (.0138, -.0186), (.0060, -.0186)], n=56)
vac = U(turn([(0, -.0212), (.0068, -.0212), (.0072, -.0208), (.0072, -.0205), (0, -.0205)], n=36), turn([(0, -.0206), (.0014, -.0206), (.0014, -.0170), (0, -.0170)], n=16))
TCAP = np.linalg.inv(ENG) @ xf(NK, z=NU, x=(1, 0, 0))
P('radiator_cap', 'Radiator cap', [(put(small(m), np.linalg.inv(ENG)), t) for m, t in ((U(cp, cage), 'steel'), (leaf, 'steel'), (spring_wire(.0095, .0008, -.0176, .0020, 5, n=8, seg=18), 'steel'), (pad, 'rubber'), (vac, 'brass'))], TCAP, out=OOUT + NU * .0550, flex='water_outlet', fits='water_outlet', fn='Keeps the system under pressure, so the coolant boils later. Its spring lets coolant out into the reserve tank when the pressure gets too high; the small brass valve in the middle lets it back in as the engine cools.',
  note='Round cap with two ears on the filler neck of the water outlet (RM915E 14-203, NCF209E EG-60); the engine bay photo shows it there, 41 mm across. Everything inside is the usual build, by eye.')

# ---- order ---------------------------------------------------------------------------------------------------------------
s = lambda p, do, back='', **k: step('cooling', p if isinstance(p, list) else [p], do, back=back, **k)
s('radiator_cap', 'Let the engine cool down. Press the cap down, turn it and lift it off, then drain the coolant.', back='Fill the system, bleed the air out and put the cap on.', tool='By hand', care='Never open the cap on a hot engine: the coolant is under pressure and would boil out at once.', src='RM915E 14-203, 16-31')
s('temp_sensor', 'Unplug the temperature sensor and unscrew it.', back='Screw in the temperature sensor and plug it in.', tool='Deep socket', src='RM915E 14-154, 14-198')
s(['bypass_clamp', 'bypass_hose'], 'Squeeze the two clamps, slide them back and work the bypass hose off.', back='Push the bypass hose onto the housing and onto the pipe of the water outlet, and set the clamps.', tool='Pliers', src='RM915E 14-203')
s(['water_outlet_nut', 'water_outlet_washer', 'water_outlet_bolt', 'water_outlet_bolt_long'], 'Undo two bolts and two nuts of the water outlet.', back='Tighten the bolts and nuts of the water outlet in turn, and once more after the intake manifold is on.', tool='12 mm socket', torque=(15, ''), src='RM915E 14-154, 14-203')
s(['water_outlet', 'bypass_pipe'], 'Lift off the water outlet together with the bypass pipe.', back='Set the water outlet on the new gaskets. They are the timing ends of the two intake manifold gaskets.', tool='By hand', care='Do not scratch its sealing faces on the studs.', src='RM915E 14-199, 14-203')
s('inlet_pipe_bolt', 'Undo the bolt of the inlet pipe’s bracket.', back='Bolt the bracket to the cylinder head.', tool='12 mm socket', torque=(20, ''), src='RM915E 16-35')
s(['inlet_pipe', 'inlet_pipe_oring'], 'Pull the inlet pipe out of the water inlet and take off its O-ring.', back='Put a new O-ring on the pipe, wet it with soapy water and push the pipe in.', tool='By hand', src='RM915E 16-35')
s('water_inlet_nut', 'Undo the three nuts of the water inlet.', back='Tighten the three nuts.', tool='10 mm socket', torque=(8, ''), src='RM915E 16-35')
s(['water_inlet', 'inlet_part'], 'Take off the water inlet. The part screwed into it stays in.', back='Set the water inlet over the thermostat.', tool='By hand', src='RM915E 16-35')
s(['thermostat', 'thermostat_gasket'], 'Lift out the thermostat with its gasket.', back='Pull a new gasket over the thermostat and set it in with the jiggle valve at the upper stud. It may point up to 15 degrees to either side.', tool='By hand', care='Note where the jiggle valve points.', src='RM915E 16-35')
s(['pump_bolt', 'pump_nut'], 'With the timing drive off, undo four bolts and two nuts of the water pump.', back='Tighten the bolts and nuts.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-4; RM915E 16-33')
s(['pump_body', 'pump_pulley', 'pump_shaft', 'pump_seal', 'pump_impeller', 'pump_gasket'], 'Take off the water pump and its gasket. Turn the pulley: it must run smoothly and quietly, and no coolant may come from the hole under the nose.', back='Fit a new gasket and the water pump.', tool='By hand', care='The pump is one piece; it is opened here only to show how it works.', src='RM917E 14-4, 16-1; RM915E 16-33')
s(['inlet_housing_bolt', 'inlet_housing_nut'], 'With the cylinder heads off, undo eight bolts and two nuts of the inlet housing.', back='Tighten bolts and nuts in several passes, from the middle outward.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-8, 14-16')
s('water_inlet_stud', 'Turn the three studs out of the housing, only if it is being replaced.', back='Turn in the studs.', tool='Stud puller', src='')
s('inlet_housing', 'Pry the housing loose and lift it off. It is glued down with sealant.', back='Clean both faces, run a bead of sealant 3 to 5 mm wide inside the bolt holes and set the housing down within 3 minutes. Keep coolant away from it for 2 hours.', tool='Flat pry tool', src='RM917E 14-8, 14-16')

mesh_up(__name__, 'inlet_part', 'temp_sensor')      # the angle of these two matters, so their holes follow them

APART = {'thermostat': 'the jiggle valve is a loose pin with a head at each end, held in its hole in the flange'}      # pieces of more than one body, and why


def moves(say=print):
    """Follow the coolant, cold and hot, and turn the pump. Returns what does not work."""
    bad = []
    one = lambda i: U(stands(i))
    lid = lambda p, d, r, w=.0016: cyl(V(*p) - V(*d) * w / 2, V(*p) + V(*d) * w / 2, r, n=48)
    YV = V(0, 1, 0)
    # thermostat: cold it shuts the way from the radiator and leaves the bypass open, hot it is the other way round
    press = [one('thermostat_gasket').translate([0, s_ * 8e-5, 0]) for s_ in (-1, 1)] + [one('inlet_pipe_oring')]
    shut = [box(W(0, .19, RIM_ - .0007), (.16, .44, .0020)), lid(W(*(path[-1] - end * .004)), end, PR), lid(W(HRX, -.0700, HRZ), YV, .0080), lid(W(.0500, .0380, .2577), V(1, 0, 0), .0034), lid(W(*(V(.0238, .0020, .1985) + dl * .0220)), dl, .0047), lid(W(TCX, .0980, TCZ), YV, .0122)]
    jig = put(cyl((0, 0, -.0045), (0, 0, .0045), .0032, n=20), ENG @ TT @ xf((.0205 * math.cos(math.radians(125)), .0205 * math.sin(math.radians(125)), 0)))      # the jiggle valve lets air out by design
    house = U(one('inlet_housing'), one('water_inlet'), one('inlet_part'), one('inlet_part').translate([0, 0, -6e-5]), one('inlet_pipe'), press, shut)
    cold, tunnel, round_ab = W(*p1), W(0, .2000, .1965), W(TCX, .0850, TCZ)
    a, b = np.array(house.bounding_box())[:3] - .002, np.array(house.bounding_box())[3:] + .002
    for lift, nm in ((0., 'cold'), (LIFT, 'hot')):
        T_ = [put(m, ENG @ TT) for m, _ in thermostat(lift)] + [put(turn([(.0030, z), (.0060, z), (.0060, z + .0008), (.0030, z + .0008)], n=36), ENG @ TT) for z in (BYB - min(lift, REST) + .0004,)]      # the last one closes the play between the small disc and its stem
        r_ = rooms(U(house, jig, T_, [m.translate([0, s_ * 2e-5, 0]) for m in T_ for s_ in (-1, 1)]), a, b)
        k = [r_.of(q) for q in (cold, tunnel, round_ab, b - .001)]
        if k[3] in k[:3]:
            bad.append(f'{nm}: the housing leaks {k}')
        if (k[0] == k[1]) != (lift > 0):
            bad.append(f'{nm}: the way from the radiator to the pump is ' + ('shut' if lift else 'open') + f' {k}')
        if (k[2] == k[1]) == (lift > 0):
            bad.append(f'{nm}: the way round through the bypass pipe is ' + ('open' if lift else 'shut') + f' {k}')
    # outlet: both heads, the radiator hose and the bypass belong together, and nothing gets out
    seat_ = lambda b_: put(CS([big_(J.side(b_, 'outlet'))]).offset(.0010, m3.JoinType.Round, 2., 24).extrude(.0020).translate([0, 0, J.GT - .0019]), J.frame_(b_))
    out_ = U(one('water_outlet'), one('bypass_pipe'), one('bypass_hose'), one('temp_sensor'), one('temp_sensor').translate([0, 0, -6e-5]), one('radiator_cap'), one('radiator_cap').translate([0, 0, -6e-5]), [seat_(b_) for b_ in (1, -1)], lid(HO1, HOD, .0158), lid(NIP + V(0, .0325, 0), YV, .0034), lid(W(TCX, .0790, TCZ), YV, .0130))
    a, b = np.array(out_.bounding_box())[:3] - .002, np.array(out_.bounding_box())[3:] + .002
    r_ = rooms(out_, a, b)
    k = [r_.of(q) for q in (mid_w[1] + FN(1) * .0060, mid_w[-1] + FN(-1) * .0060, HO1 - HOD * .0060, W(TCX, .0850, TCZ), b - .001)]
    if not k[0] == k[1] == k[2] == k[3] != k[4]:
        bad.append(f'water outlet: rear head, front head, radiator hose, bypass, outside {k}')
    # pump: from the eye behind the impeller out to both banks, shut toward the outside, and the impeller turns free
    import block as BL
    near_ = box((0, .4215, .165), (.32, .0750, .24))
    bl_ = put(BL.blk ^ near_, ENG)
    decks = put(U([BL.deckcut(b_, CS.square([.30, .60], True).translate([0, .2]), DECK - .0002, DECK + .0040) for b_ in (1, -1)]) ^ near_, ENG)
    imp, bod_ = one('pump_impeller'), one('pump_body')
    dry = [one(i) for i in ('pump_seal', 'pump_shaft')] + [bod_, one('pump_seal').translate([0, -4e-5, 0]), one('pump_seal').translate([0, 4e-5, 0])] + [one('pump_gasket').translate([0, s_ * 6e-5, 0]) for s_ in (-1, 1)] + stands('pump_bolt')
    r_ = rooms(U(bl_, decks, dry, imp), W(-.13, .3845, .075), W(.13, .4585, .2550))
    eye = W(PX, .3862, PZW)
    k = [r_.of(q) for q in (eye, *[W(x, .3880, z) for x, z in OUT_P], W(.12, .4570, .25))]
    if not k[0] == k[1] == k[2] != k[3]:
        bad.append(f'pump: eye, rear bank, front bank, outside {k}')
    ax = W(PX, 0, PZW)
    for d in range(0, 60, 12):
        t_ = put(imp, xf(ax) @ xf((0, 0, 0), rot('y', d)) @ xf(-ax))
        for j_, q in (('block', bl_), ('pump_body', bod_)):
            v = (t_ ^ q).volume() * 1e9
            if v > .02:
                bad.append(f'the impeller cuts into {j_} at {d} degrees ({v:.2f} mm3)')
    say(f'  impeller to block {imp.min_gap(bl_, .004) * 1000:.2f} mm, to pump body {imp.min_gap(bod_, .004) * 1000:.2f} mm; thermostat opens {LIFT * 1000:.1f} mm')
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'works')

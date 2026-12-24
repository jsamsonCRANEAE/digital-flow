"""Throttle body: the butterfly on its shaft, the cable drum and springs, the position sensor and the idle air valve."""
import engine as EN
from kit import *
from fittings import *
from core import split, mesh_up, in_step, zeroed
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('throttle', 'Throttle body', 'The air gate of the engine. The pedal cable turns a drum, the drum turns a shaft, and the shaft tilts a round plate that lets more or less air into the plenum. A sensor reports how far it is open, and a small rotary valve lets a little air past the closed plate so the engine idles.', unit=True,
    note='This van has a cable throttle, as the engine bay photo shows, and no Toyota page for it was found. The manual at hand (RM915E, 2002 Camry) draws a later body with an electric motor: its square flange, gasket, fastenings, sensor and torques are used here. The cable drum, springs, stop screw and idle valve are the usual layout of a cable throttle, by eye.')

BX, BZ, SY = .062, .9150, -.072                                                      # bore axis, height of the shaft along the bore
F0 = -.0412                                                                         # face toward the plenum
c_ = lambda x=0., y=0., z=0.: V(BX + x, y, BZ + z)
YO = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                            # +z out of the bore, toward the air cleaner
LX = np.column_stack([[0, -1, 0], [0, 0, 1], [-1, 0, 0]]).astype(float)             # +z along the shaft to the drum side; x toward the air cleaner, y up
RX = np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]).astype(float)               # +z along the shaft to the sensor side
BR = .0295                                                                          # bore
inv = np.linalg.inv
own = lambda g, T: [(put(m, inv(T)), t) for m, t in g]
CO, CR = .0355, .0090                                                               # corner fastenings, radius of the corners
TILT = math.radians(-9)                                                             # the closed plate leans with its top toward the air cleaner, the way the cable pulls it
nrm = V(0, -math.cos(TILT), math.sin(TILT))                                         # square to the closed plate, toward the air cleaner

ARMR, OPEN = (.0217 - .0135 - .0026, .8915 - BZ), 90 - abs(math.degrees(TILT))      # middle of the round tip of the drum's arm, plate closed: toward the air cleaner and up from the shaft; and how far the plate turns to stand edge-on
_f = math.radians(82 - OPEN) - math.asin(.00241 / .0188)
FULL = (SY - .0188 * math.cos(_f), BZ + .0188 * math.sin(_f))                       # y and z of the peg that stops the end of the drum's rim at full throttle

# ---- body --------------------------------------------------------------------------------------------------------
TT = .9612                                                                          # top of the idle valve tower: 1.5 mm over the round bosses of the two upper bolts, so that the valve clears their heads
barrel = scyl(c_(0, F0 + .001, 0), c_(0, -.0990, 0), .0354, .0350, e=.0010)
b = join(barrel, splate([(BX + a * CO, BZ + e * CO) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], F0, -.0505, 'xz', .0015, CR), k=.004)
b = join(b, [scyl(c_(a * CO, F0, CO), c_(a * CO, -.0765, CO), .0095, .0093, e=.0008) for a in (-1, 1)], [scyl(c_(a * CO, F0, -CO), c_(a * CO, -.0535, -CO), .0095, e=.0008) for a in (-1, 1)], k=.0035)
b = join(b, scyl((.0140, SY, BZ), (.1060, SY, BZ), .0125, e=.0008), scyl((.0860, SY, BZ), (.1060, SY, BZ), .0165, e=.0010), [scyl((.0920, SY, BZ + s * .0195), (.1060, SY, BZ + s * .0195), .0062, e=.0008) for s in (-1, 1)], k=.004)
b = join(b, scyl((BX, SY, .9330), (BX, SY, TT + .0006), .0215, .0262, e=.0008), k=.005)
b = join(b, sbox((BX, -.0635, .8790), (.0560, .0190, .0135), .0030), k=.004)                                                                   # coolant passage that keeps the plate from icing
b = join(b, [stube([(.0400, -.0835, z), (.0260, -.0850, z), (.0205, -.0880, z)], [.0085, .0078, .0074], 4) for z in (.9030, .9270)], [scyl((.0205, -.0850, z), (.0205, -.0948, z), .0074, e=.0006) for z in (.9030, .9270)], srod((.0205, -.0865, .9040), (.0205, -.0865, .9260), .0050), k=.004)      # feet for the cable bracket
b = join(b, stube([(.0400, -.0835, .9005), (.0285, -.0850, .8980), (.0120, -.0870, .8948), (-.0010, -.0885, .8917)], [.0058, .0046, .0046, .0050], 4), scyl((-.0020, -.0830, .8915), (-.0020, -.0950, .8915), .0056, e=.0005), k=.003)                                                                   # arm for the stop screw
b = join(b, [srod(c_(.034 * math.cos(q), -.0540, .034 * math.sin(q)), c_(.034 * math.cos(q), -.0960, .034 * math.sin(q)), .0022) for q in np.radians([-20, 20, 160, 200])], scyl((.0150, SY + .0165, BZ - .0060), (.0062, SY + .0165, BZ - .0060), .0024, e=.0005), srod((.0300, -.0600, BZ - .006), (.0165, SY + .0165, BZ - .0060), .0040), k=.0025)      # ribs, and the peg that holds the springs
b = join(b, srod((.0205, -.0870, FULL[1]), (.0085, FULL[0], FULL[1]), .0034, .0022), srod((.0085, FULL[0], FULL[1]), (-.0030, FULL[0], FULL[1]), .0021), k=.003)      # stop for full throttle
b = join(b, [scyl(c_(.0330 * math.cos(q), -.0835, .0330 * math.sin(q)), c_(.0385 * math.cos(q), -.0835, .0385 * math.sin(q)), .0058, e=.0005) for q in np.radians([-62, -34])], k=.003)
body = EN.thin(cast(b, h=.0011, tol=.00013), 11000)
body = body.trim_by_plane([0, -1, 0], -F0).trim_by_plane([0, 0, -1], -TT)
body += turn([(BR - .001, -.001), (.0350, -.001), (.0350, .0060), (.0360, .0070), (.0362, .0082), (.0352, .0096), (.0346, .0104), (BR - .001, .0104)], c_(0, -.0950, 0), (0, -1, 0), 72)                   # bead the hose is clamped behind
body += cyl((.0070, *FULL), (-.0052, *FULL), .0024, n=48)
body -= U(cyl((-.0020, -.0937, .8915), (-.0020, -.1000, .8915), .0064, n=32), cyl(c_(0, 0, 0), c_(0, -.2, 0), BR, n=72), turn([(0, 0), (BR + .0025, 0), (BR + .0012, .0008), (BR, .0028), (0, .0028)], c_(0, -.1054, 0), (0, 1, 0), 72), turn([(0, -.01), (BR + .0006, -.01), (BR + .0006, 0), (BR, .0006), (0, .0006)], c_(0, F0, 0), (0, -1, 0), 72))
body -= U([cyl(c_(a * CO, 0, e * CO), c_(a * CO, -.12, e * CO), .0044, n=28) for a in (-1, 1) for e in (-1, 1)], [turn([(0, 0), (.0106, 0), (.0106, .02), (0, .02)], c_(a * CO, y, e * CO), (0, -1, 0), 32) for a in (-1, 1) for e, y in ((1, -.0757), (-1, -.0527))])
XL, XR = .0140, .1060                                                               # ends of the shaft tunnel
body -= U(cyl((XR, SY, BZ), (XR + .02, SY, BZ), .034, n=24), cyl((XL, SY, BZ), (XL - .008, SY, BZ), .0150, n=24), box((.0205, -.1045, .9150), (.0190, .0200, .0460)))
tun = lambda X, d: turn([(0, -.001), (.0082, -.001), (.0082, .0030), (.0062, .0032), (.0062, .0141), (.0046, .0145), (.0046, .05), (0, .05)], (X, SY, BZ), (d, 0, 0), 36)
body -= U(tun(XL, 1), tun(XR, -1), turn([(.0100, -.001), (.0132, -.001), (.0132, .0020), (.0100, .0020)], (XR, SY, BZ), (-1, 0, 0), 44))
IDLE = [((BX, SY - .0205, .9370), (BX, SY - .0073, .9534)), ((BX, SY + .0085, .9320), (BX, SY + .0085, .9534))]      # the idle air's way round the plate: in ahead of its edge, out behind it
body -= U(turn([(0, .9524), (.0118, .9524), (.0118, .9604), (.0126, .9616), (0, .9616)], (BX, SY, 0), (0, 0, 1), 44), [cyl(p, q, .0026, n=24) for p, q in IDLE], cyl((.0465, -.0640, .8790), (.0775, -.0640, .8790), .0038, n=16))
IA = [math.radians(q) for q in (90, 210, 330)]
iat = lambda q, z: V(BX + .0205 * math.cos(q), SY + .0205 * math.sin(q), z)
NIP = [(V(.0465, -.0640, .8722), V(0, 0, -1)), (V(.0775, -.0640, .8722), V(0, 0, -1))]
VN = [(c_(.0385 * math.cos(q), -.0835, .0385 * math.sin(q)), V(math.cos(q), 0, math.sin(q))) for q in np.radians([-62, -34])]
BP = [(.0205, .9030), (.0205, .9270)]
body -= U([cyl(p + d * .006, p - d * .0065, .0036, n=20) for p, d in NIP], [cyl(p + d * .006, p - d * .0150, .0024, n=18) for p, d in VN],
          [box((XR, SY, BZ + s * .0195), (.0008, .02, .02)) for s in (-1, 1)], [turn([(0, 0), (.0090, 0), (.0090, .01), (0, .01)], (x, -.0945, z), (0, -1, 0), 24) for x, z in BP])
TAP = U([stepped(xf(iat(q, TT)), .004, .0080, n=16) for q in IA], [stepped(xf((x, -.0945, z), YO), .005, .0095, n=16) for x, z in BP], [stepped(xf((XR, SY, BZ + s * .0195), RX), .004, .0100, n=16) for s in (-1, 1)],
        stepped(xf((-.0020, -.0937, .8915), YO), .005, .0137))                      # the last one right through, for the stop screw
faces = [cyl(c_(0, F0 + .001, 0), c_(0, F0 - .0004, 0), .06, n=24), cyl((BX, SY, TT - .0004), (BX, SY, TT + .001), .03, n=32), cyl(c_(0, .01, 0), c_(0, -.11, 0), BR + .0004, n=60), tun(XL - .0002, 1), tun(XR + .0002, -1), cyl((XR - .0004, SY, BZ), (XR + .001, SY, BZ), .0162, n=32), cyl((XL + .0004, SY, BZ), (XL - .001, SY, BZ), .0112, n=32)]
faces += [cyl(c_(a * CO, y + .0004, e * CO), c_(a * CO, y - .001, e * CO), .0104, n=24) for a in (-1, 1) for e, y in ((1, -.0757), (-1, -.0527))] + [cyl((x, -.0941, z), (x, -.0955, z), .0076, n=20) for x, z in BP] + [cyl((-.0020, -.0933, .8915), (-.0020, -.0950, .8915), .0060, n=24), cyl((.0050, *FULL), (-.0060, *FULL), .0028, n=24)]
bright, rough = split(body, U(faces))
TB = xf(c_(0, F0, 0), YO)
L('throttle_body', 'Throttle body casting', 'throttle', own([(m.trim_by_plane([0, -1, 0], -F0 - 2e-6) - TAP, t) for m, t in slim([(rough, 'alu_rough'), (bright, 'machined')], .72)], TB), [TB], out=V(0, 0, 0), fits='throttle_bushing throttle_seal coolant_nipple vacuum_nipple stop_screw idle_screw sensor_screw cable_bracket_bolt',
  fn='Aluminum casting with a precisely bored air passage. Coolant runs through its floor so the plate does not ice up in damp cold.', note='Square flange, two long bolt bosses, sensor boss and round inlet follow Toyota’s drawing (RM915E 10-17). Tower for the idle valve from the bay photo. Sizes by eye, and so is the peg that stops the drum at full throttle.')

# ---- fastening to the plenum ---------------------------------------------------------------------------------------
gp = [(a * CO, e * CO) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
gs = off(outline(gp), CR) + CS.square([.0080, .0090], True).translate([.0120, CO + CR])
gs = gs - CS.batch_boolean([CS.circle(BR + .0012, 72)] + [CS.circle(.0045, 24).translate(list(q)) for q in gp], m3.OpType.Add)
bead = CS.circle(BR + .0052, 72) - CS.circle(BR + .0028, 72)
L('throttle_gasket', 'Throttle body gasket', 'throttle', [(gs.extrude(.0005).translate([0, 0, -.0006]) + bead.extrude(.0007).translate([0, 0, -.0007]), 'gasket')], [TB], out=V(0, .045, 0), fn='Seals the body against the plenum. Always fitted new.', note='Square with a round hole, four bolt holes and a small tab on top, as Toyota draws it for the 2002 Camry. The holes stand 71 mm apart: its drawing gives 1.17 times the big hole, within .03 (RM915E 10-17). Other sizes by eye.')
L('throttle_bolt', 'Throttle body bolt', 'throttle', [(screwbolt(.008, .0500, threaded=.0220, n=15), 'dark_steel')], [xf(c_(a * CO, -.0757, CO), YO) for a in (-1, 1)], out=V(0, -.095, 0), thread=(.008, .00125, .015), fn='Two long bolts at the top.', note='Published: two bolts, two nuts, 20 N·m (RM915E 10-17). M8 and the length by eye.')
L('throttle_nut', 'Throttle body nut', 'throttle', [(hexnut(.008, af=.012, h=.0072, n=20), 'dark_steel')], [xf(c_(a * CO, -.0527, -CO), YO) for a in (-1, 1)], out=V(0, -.072, 0), thread=(.008, .00125, .0072), fits='throttle_stud', fn='Two nuts at the bottom, on studs in the plenum.', note='Published: the count and 20 N·m (RM915E 10-17). Size by eye.')
st = U(zeroed(thread(.008, .00125, -.0150, -.0010, 20), .008, .00125), turn([(0, -.0018), (.0032, -.0018), (.0032, -.0005), (.0040, .0003), (.0040, .0080), (.0034, .0090), (0, .0090)], n=20), zeroed(thread(.008, .00125, .0080, .0270, 20), .008, .00125))
L('throttle_stud', 'Throttle body stud', 'throttle', [(st, 'steel')], [in_step(xf(c_(a * CO, F0 + .0006, -CO), YO), .00125, np.eye(4)) for a in (-1, 1)], out=V(0, .075, 0), fits='throttle_gasket', fn='Stays in the plenum and carries the weight while the bolts go in.', note='By eye.')

# ---- cable bracket and stop screw ------------------------------------------------------------------------------------
pl = outline([(-.0130, .9060), (.0050, .8950), (.0285, .8950), (.0285, .9350), (.0110, .9350), (.0080, .9460), (-.0130, .9460)], .0030)
cb = ext(pl, -.0970, -.0945, 'xz')
cb -= U([cyl((x, -.11, z), (x, -.08, z), .0028, n=24) for x, z in BP], [M.batch_hull([cyl((x, -.11, z), (x, -.08, z), .0031, n=24) for z in (.9350, .9570)]) for x in (-.0009, -.0077)], cyl((.0060, -.11, .9160), (.0060, -.08, .9160), .0045, n=28))
cb += U(place(M.batch_hull([box((-.0118, -.0958, .9170), (.0024, .0024, .0150)), box((-.0118, -.1020, .9170), (.0024, .0024, .0110))]), (0, 0, 0)))
TC = xf((.0205, -.0970, .9150), YO)
L('cable_bracket', 'Cable bracket', 'throttle', own([(cb, 'steel')], TC), [TC], out=V(0, -.045, 0), fn='Holds the ends of the cable housings, so only the inner cables move.', note='By eye, placed from the bay photo.')
L('cable_bracket_bolt', 'Cable bracket bolt', 'throttle', [(screwbolt(.005, .0115, threaded=.0100, n=16), 'dark_steel')], [xf((x, -.0970, z), YO) for x, z in BP], out=V(0, -.070, 0), thread=(.005, .0008, .009), fn='Holds the cable bracket.', note='By eye.')
ss = U(thread(.005, .0008, -.0120, .0060, 16), turn([(0, -.0135), (.0014, -.0135), (.0018, -.0130), (.0018, -.0115), (0, -.0115)], n=16)) - box((0, 0, .0060), (.0070, .0009, .0024))
ss += hexnut(.005, af=.008, h=.0035, flange=False, n=16)
L('stop_screw', 'Stop screw and lock nut', 'throttle', [(ss, 'steel')], [xf((-.0020, -.0937, .8915), YO)], out=V(0, -.045, 0), thread=(.005, .0008, .0105), fits='throttle_body', fn='Keeps the plate from closing so far that it jams in the bore. Set at the factory.', note='By eye.')

# ---- shaft, plate, drum, springs --------------------------------------------------------------------------------------
TS = xf((XL, SY, BZ), LX)                                                           # z = 0 at the drum end of the tunnel
Zx = lambda x: XL - x                                                               # van x to height along that frame
sr, SE = .0040, .1132                                                               # radius; its end inside the sensor
shaft = turn([(0, Zx(SE)), (sr - .0004, Zx(SE)), (sr, Zx(SE - .0004)), (sr, Zx(-.0016)), (.0030, Zx(-.0018)), (0, Zx(-.0018))], n=72) + put(zeroed(thread(.006, .001, Zx(-.0010), Zx(-.0102), 18), .006, .001), in_step(np.eye(4), .001, TS))
# in this frame x points to the air cleaner and y up, so the plate's normal is (cos, sin)
R9 = rot('z', math.degrees(TILT))
shaft -= place(box((.02, 0, 0), (.04, .04, .0610)), (0, 0, Zx(BX)), R9)
shaft -= U([box((s * .0065, 0, (Zx(.0010) + Zx(-.0060)) / 2), (.0070, .02, Zx(-.0060) - Zx(.0010))) for s in (-1, 1)])                        # flats the drum fits on
shaft -= U([box((s * .0045, 0, Zx(SE) + .00120), (.0070, .02, .0064)) for s in (-1, 1)])                                                    # tongue that turns the sensor
SCR = [Zx(BX + e) for e in (-.0125, .0125)]
shaft -= U([stepped(xf((0, 0, 0), R9) @ xf((0, 0, z), z=(1, 0, 0)), .004, .0080, TS, n=16) for z in SCR])
L('throttle_shaft', 'Throttle shaft', 'throttle', [(shaft.simplify(5e-6), 'steel')], [TS], out=V(-.172, 0, 0), fits='throttle_plate throttle_plate_screw throttle_seal throttle_bushing', fn='Turns the plate. It is milled flat where the plate sits, and shaped at the ends for the drum and the sensor.', note='By eye.')
T9 = xf(c_(0, SY, 0), z=nrm, x=(1, 0, 0))
disc_ = put(cyl(c_(0, 0, 0), c_(0, -.2, 0), BR - .00005, n=80), inv(T9)) ^ box((0, 0, .00075), (.1, .1, .0015))
disc_ -= U([cyl((e, 0, -.01), (e, 0, .01), .0021, n=20) + turn([(0, .0009), (.0021, .0009), (.0026, .0016), (0, .0016)], (e, 0, 0), n=20) for e in (-.0125, .0125)] + [cyl((0, .0225, -.01), (0, .0225, .01), .0009, n=14)])
L('throttle_plate', 'Throttle plate', 'throttle', [(disc_, 'brass')], [T9], out=V(0, -.115, 0), fits='throttle_shaft', fn='The butterfly. Closed, it stands almost square across the bore; at full pedal it lies edge-on to the air.', note='By eye. Its edge is cut at the closing angle so it seals all round; the pinhole lets a trace of air by.')
L('throttle_plate_screw', 'Throttle plate screw', 'throttle', [(screwbolt(.004, .0072, threaded=.0066, head='pan', n=16), 'steel')], [T9 @ xf((e, 0, .0015)) for e in (-.0125, .0125)], out=V(0, -.150, 0), thread=(.004, .0007, .0038), fits='throttle_shaft', fn='Fix the plate to the shaft. Their ends are spread at the factory so they cannot work loose into the engine.', note='By eye.')
bush = turn([(.0043, 0), (.0058, 0), (.00615, .0003), (.00615, .0105), (.0058, .0108), (.0043, .0108), (.004015, .0105), (.004015, .0003)], n=72)
sl = turn([(.0052, 0), (.0081, 0), (.0081, .0027), (.0076, .0030), (.0060, .0030), (.0054, .0026), (.0040, .0026), (.0040, .0021), (.0050, .0019), (.0052, .0014)], n=36)
ends = [(XL, LX), (XR, RX)]
L('throttle_bushing', 'Shaft bearing', 'throttle', [(bush, 'steel')], [xf(V(X, SY, BZ) - F[:, 2] * .0140, F) for X, F in ends], out=[V(-.050, 0, 0), V(.050, 0, 0)], fits='throttle_body', fn='Pressed in on both sides. The shaft turns in them for the life of the engine.', note='By eye.')
L('throttle_seal', 'Shaft seal', 'throttle', [(sl, 'rubber')], [xf(V(X, SY, BZ) - F[:, 2] * .0030, F) for X, F in ends], out=[V(-.065, 0, 0), V(.065, 0, 0)], fits='throttle_body throttle_shaft', fn='Keeps unmeasured air from leaking in along the shaft.', note='By eye.')

pol = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
sec = lambda r0, r1, a0, a1, n=40: CS([[pol(r1, a) for a in np.linspace(a0, a1, n)] + [pol(r0, a) for a in np.linspace(a1, a0, n)]])
DP_ = .0150                                                                         # peg on the drum, from the shaft
DR = .0200                                                                          # radius the cables run on
web = CS.batch_boolean([CS.circle(.0085, 40), sec(DR - .0050, DR + .0010, 82, 262), CS.batch_hull([CS.circle(.0055, 24), CS.circle(.0020, 16).translate(list(pol(DR - .003, 90)))]), CS.batch_hull([CS.circle(.0055, 24), CS.circle(.0020, 16).translate(list(pol(DR - .003, 172)))]), CS.batch_hull([CS.circle(.0055, 24), CS.circle(.0020, 16).translate(list(pol(DR - .003, 258)))])], m3.OpType.Add)
Z0 = Zx(.0010)                                                                      # inner face of the drum
drum = web.extrude(.0030).translate([0, 0, Z0 + .0008]) + sec(DR - .0050, DR + .0024, 82, 262).extrude(.0128).translate([0, 0, Z0]) - U([turn([(DR - .0002, z - .0020), (DR + .01, z - .0036), (DR + .01, z + .0036), (DR - .0002, z + .0020)], n=72) for z in (Z0 + .0029, Z0 + .0097)])
ARM = V(*ARMR, 0)                                       # middle of the arm's round tip: it lies against the end of the stop screw when the plate is closed
drum += CS.batch_hull([CS.circle(.0060, 24), CS.circle(.0026, 32).translate([ARM[0] - .00001, ARM[1]])]).extrude(.0046).translate([0, 0, Z0 + .0006])
drum += turn([(0, Z0 - .0000), (.0085, Z0), (.0085, Z0 + .0050), (.0078, Z0 + .0056), (0, Z0 + .0056)], n=36)
drum -= U(M.batch_boolean([cyl((0, 0, -.05), (0, 0, .05), sr + .0001, n=32), box((0, 0, 0), (.0062, .02, .2))], m3.OpType.Intersect), [cyl((*pol(DR - .0020, 254), z - .0030), (*pol(DR - .0020, 254), z + .0030), .0025, n=20) for z in (Z0 + .0029, Z0 + .0097)], cyl((*pol(.0105, 20), -.05), (*pol(.0105, 20), .05), .0008, n=12), box((*pol(DR + .001, 250), Z0 + .0063), (.0030, .0070, .0090)))
drum += cyl((*pol(DP_, 150), Z0 - .0052), (*pol(DP_, 150), Z0 + .0020), .0016, n=32)                                                                    # peg the springs push against
L('throttle_drum', 'Cable drum', 'throttle', [(drum.simplify(5e-6), 'steel')], [TS], out=V(-.222, 0, 0), fits='throttle_shaft', fn='The accelerator cable wraps round it and turns the shaft evenly. The second groove is for the transmission cable. The short arm rests on the stop screw when the pedal is up.', note='By eye, from the bay photo.')
L('throttle_drum_nut', 'Drum nut', 'throttle', [(hexnut(.006, af=.010, h=.0042, flange=True, n=18), 'steel')], [TS @ xf((0, 0, Z0 + .0056))], out=V(-.250, 0, 0), thread=(.006, .001, .0042), fits='throttle_shaft', fn='Clamps the drum on the shaft.', note='By eye.')


def torsion(R, wire, z0, z1, k, legs=(.0197, .0172), turned=0., n=7, seg=20):
    """Return spring round the shaft. Its first leg lies against the peg on the body, its last one against the peg on the drum,
    and it winds up as the cable turns the drum (turned: by how many degrees)."""
    side = lambda r, peg: math.degrees(math.asin((peg + wire + .00001) / r))
    a0, a1 = 200 + side(.01756, .0024), 150 - side(DP_, .0016) - turned - 360 * k
    R = R * (a0 - a1 - turned) / (a0 - a1)                                           # the same wire in a little more turns
    t = np.linspace(0, 1, int((a0 - a1) / 360 * seg) + 1)
    a = np.radians(a0 + (a1 - a0) * t)
    P = np.column_stack([R * np.cos(a), R * np.sin(a), z0 + (z1 - z0) * t])
    e0, e1 = [V(math.cos(q), math.sin(q), 0) for q in (a[0], a[-1])]
    return pipe(np.vstack([[V(0, 0, z0) + e0 * legs[0]], [V(0, 0, z0) + e0 * (R + wire * 1.5)], P, [V(0, 0, z1) + e1 * (R + wire * 1.5)], [V(0, 0, z1) + e1 * legs[1]]]), wire, n, smooth=False)


SPR = dict(return_spring_outer=(.0112, .00060, .0046, Z0 - .0040, 3), return_spring_inner=(.0076, .00055, .0027, Z0 - .0023, 4))
L('return_spring_outer', 'Outer return spring', 'throttle', [(torsion(*SPR['return_spring_outer']), 'steel')], [TS], out=V(-.203, 0, 0), flex='throttle_shaft throttle_body', fits='throttle_body throttle_drum', fn='Turns the plate shut when you lift your foot. One leg rests on a peg of the body, the other pushes a peg of the drum.', note='By eye. That there are two springs is a guess: the US safety rule for throttles (FMVSS 124) asks for two separate sources of return force, but no page at hand shows this throttle.')
L('return_spring_inner', 'Inner return spring', 'throttle', [(torsion(*SPR['return_spring_inner']), 'steel')], [TS], out=V(-.203, 0, 0), flex='throttle_shaft throttle_body', fits='throttle_body throttle_drum', fn='A second spring on the same two pegs, so the throttle still closes if one breaks.', note='By eye, and a guess: see the outer spring.')

# ---- throttle position sensor -------------------------------------------------------------------------------------------
TX = xf((XR, SY, BZ), RX)                                                           # z = 0 on the body's face
W_, T_, DP = .0190, .0110, .0125
CD = V(-.92, -.12, .37) / np.linalg.norm(V(-.92, -.12, .37))                         # in this frame: toward the air cleaner, a little outward
CT = xf(V(-.0145, -.0010, .0085) + CD * .0200, z=CD, x=(.37, 0, .92))
sk, pn = socket_(4, W_, T_, back=.0075, deep=DP, wall=.0014, r=.0024)
ears = CS.batch_boolean([CS.batch_hull([CS.circle(.0062, 28).translate([0, s * .0195]), CS.circle(.0110, 36)]) for s in (-1, 1)] + [CS.circle(.0160, 56)], m3.OpType.Add)
case = U(ears.extrude(.0042).translate([0, 0, .0002]), turn([(0, .0002), (.0160, .0002), (.0160, .0100), (.0148, .0116), (0, .0116)], n=56), M.batch_hull([put(bar(rr(T_, W_, .0024), -.0200, -DP - .001), CT), cyl((-.0070, 0, .0030), (-.0070, 0, .0105), .0088, n=32)]))
case -= put(bar(rr(T_ - .003, W_ - .003, .001), -DP - .0002, .01), CT)
case = case + put(sk, CT) - U([M.batch_hull([cyl((q * .0016, s * .0195, -.01), (q * .0016, s * .0195, .02), .0023, n=20) for q in (-1, 1)]) for s in (-1, 1)], turn([(0, -.001), (.0125, -.001), (.0125, .0070), (.0090, .0074), (.0040, .0074), (.0040, .0090), (0, .0090)], n=48))
case -= U([cyl((0, s * .0195, .0044), (0, s * .0195, .02), .0045, n=40) for s in (-1, 1)])                                                    # room for the screw heads
case += turn([(.0102, -.0014), (.0125, -.0014), (.0130, -.0010), (.0130, .0010), (.0102, .0010)], n=48)
bushes = U([M.batch_hull([cyl((q * .0016, s * .0195, .0002), (q * .0016, s * .0195, .0044), .0030, n=20) for q in (-1, 1)]) - M.batch_hull([cyl((q * .0016, s * .0195, -.01), (q * .0016, s * .0195, .02), .00225, n=20) for q in (-1, 1)]) for s in (-1, 1)])
rotor = turn([(0, .0030), (.0056, .0030), (.0058, .0032), (.0058, .0052), (.0110, .0052), (.0110, .0064), (.0058, .0064), (.0058, .0069), (.0039, .0070), (.0039, .0088), (0, .0088)], n=48) - box((0, 0, .0050), (.0020, .0080, .0048))      # it sits with its slot on the tongue at the end of the shaft, which carries and turns it
wip = U([place(M.batch_hull([box((.0075 + e, 0, .0051), (.0010, .0070, .0003)), box((.0075 + e, .0050, .0044), (.0010, .0010, .0003))]), (0, 0, 0), rot('z', a)) for a in (40,) for e in (0, .0018)])
L('throttle_sensor', 'Throttle position sensor', 'throttle', [(case - bushes, 'black'), (rotor, 'white'), (U(bushes, put(pn, CT)), 'steel'), (wip, 'copper')], [TX], out=V(.082, 0, 0), fits='throttle_shaft', fn='A turning contact slides over a resistor track. The engine computer reads from it how far the plate is open.',
  note='Round housing with two slotted ears and a four-pin socket at the side follows Toyota’s drawing (RM915E 10-17). Published: 1.2 to 3.2 kilo-ohms between its end terminals (RM915E 10-15). Sizes by eye. The white part inside is the rotor: it sits with a slot on the tongue of the throttle shaft and turns with it, free of the housing by a tenth of a millimeter all round.')
L('sensor_screw', 'Sensor screw', 'throttle', [(screwbolt(.004, .0130, threaded=.0110, head='hex', af=.007, h=.0032, n=16), 'steel')], [TX @ xf((0, s * .0195, .0044), rot('z', 30)) for s in (-1, 1)], out=V(.110, 0, 0), thread=(.004, .0007, .0085), fits='throttle_sensor', fn='The slotted ears let the sensor be turned a little to set it.', note='Published: two bolts, 2.0 N·m (RM915E 10-17). Size by eye.')

# ---- idle air control valve ----------------------------------------------------------------------------------------------
GI = .0008
ring = CS.circle(.0252, 56) - CS.circle(.0132, 44) - CS.batch_boolean([CS.circle(.0023, 18).translate([.0205 * math.cos(q), .0205 * math.sin(q)]) for q in IA], m3.OpType.Add)
UPZ = xf((BX, SY, TT))
L('idle_gasket', 'Idle valve gasket', 'throttle', [(ring.extrude(GI), 'filter')], [UPZ], out=V(0, 0, .030), fn='Seals the idle valve on its tower.', note='By eye.')
fl = turn([(.0100, GI), (.0252, GI), (.0256, GI + .0004), (.0256, GI + .0038), (.0250, GI + .0044), (.0172, GI + .0044), (.0168, GI + .0052), (.0168, .0100), (.0100, .0100)], n=64) + U([cyl((.0205 * math.cos(q), .0205 * math.sin(q), GI), (.0205 * math.cos(q), .0205 * math.sin(q), GI + .0052), .0048, n=24) for q in IA])
fl -= U([cyl((.0205 * math.cos(q), .0205 * math.sin(q), -.01), (.0205 * math.cos(q), .0205 * math.sin(q), .02), .0023, n=18) for q in IA])
CI = xf((-.0330, 0, .0130), z=(-1, 0, 0), x=(0, 0, 1))
si, pi_ = socket_(3, .0150, .0105, back=.0070, deep=.0120, wall=.0014, r=.0024)
can = turn([(.0098, .0060), (.0166, .0060), (.0166, .0195), (.0152, .0210), (.0098, .0210), (.0098, .0200), (.0135, .0195), (.0135, .0062)], n=56) + turn([(0, .0196), (.0140, .0196), (.0140, .0210), (.0060, .0210), (.0054, .0216), (0, .0216)], n=48)
can += M.batch_hull([put(bar(rr(.0105, .0150, .0024), -.0190, -.0125), CI), box((-.0145, 0, .0130), (.0030, .0150, .0105))]) - cyl((0, 0, 0), (0, 0, .0205), .0140, n=48)
can = can - put(bar(rr(.0070, .0115, .001), -.0121, .01), CI) + put(si, CI)
heads_ = U([cyl((.0205 * math.cos(q), .0205 * math.sin(q), GI + .0052), (.0205 * math.cos(q), .0205 * math.sin(q), GI + .0082), .0041, n=28) for q in IA])      # room for the heads of its screws
fl, can = fl - heads_, can - heads_
wind = U([turn([(.0112, z), (.01355, z), (.01355, z + .0046), (.0112, z + .0046)], n=40) for z in (.0076, .0134)])
L('idle_valve', 'Idle air control valve', 'throttle', [(fl, 'alu'), (can - fl, 'black'), (wind, 'copper'), (put(pi_, CI), 'brass')], [UPZ], out=V(0, 0, .046), fits='idle_rotor', fn='Two coils in the cap turn a small valve. The engine computer uses it to hold the idle speed, also when the air conditioner or steering pump loads the engine.', note='By eye. Place from the bay photo.')
rt = U(turn([(0, -.0087), (.0113, -.0087), (.0114, -.0086), (.0114, -.0012), (.0110, -.0008), (.0030, -.0008), (.0030, .0056), (0, .0056)], n=56), turn([(0, .0050), (.0018, .0050), (.0018, .0192), (0, .0192)], n=20))
rt -= cyl((0, 0, -.0100), (0, 0, -.0050), .0110, n=56) ^ box((0, 0, -.0080), (.0062, .04, .0064))      # channel across its flat underside: in line with the two holes it lets air by, turned 45 degrees it covers both
rt = place(rt, (0, 0, 0), rot('z', 25))                                              # drawn a little open, as at idle
mag = turn([(.0018, .0066), (.0086, .0066), (.0092, .0072), (.0092, .0180), (.0086, .0186), (.0018, .0186)], n=40)
L('idle_rotor', 'Idle valve rotor', 'throttle', [(rt, 'machined'), (mag, 'dark_steel')], [UPZ], out=V(0, 0, .012), fits='idle_valve', fn='A magnet on a shaft with a flat drum below. A channel in its underside joins the two air holes in the floor; turned away, the drum covers both.', note='By eye.')
L('idle_screw', 'Idle valve screw', 'throttle', [(screwbolt(.004, .0130, threaded=.0110, head='pan', n=16), 'steel')], [xf(iat(q, TT + GI + .0052)) for q in IA], out=V(0, 0, .082), thread=(.004, .0007, .0072), fits='throttle_body', fn='Three screws hold the idle valve.', note='By eye.')

# ---- nipples ---------------------------------------------------------------------------------------------------------------
cn = barb(.0048, .0230, wall=.0013, bead=.0009, n=32) + turn([(.0033, -.0055), (.0036, -.0055), (.0037, 0), (.0056, 0), (.0056, .0010), (.0048, .0012), (.0033, .0012)], n=32)
L('coolant_nipple', 'Coolant nipple', 'throttle', [(cn, 'steel')], [xf(p, z=d) for p, d in NIP], out=.030, fits='throttle_body', fn='Two hoses bring engine coolant through the floor of the body.', note='Toyota’s drawing shows two coolant hoses here. Shape by eye.')
vn = barb(.0030, .0150, wall=.0010, bead=.0006, n=24) + turn([(.0018, -.0050), (.0024, -.0050), (.0025, 0), (.0036, 0), (.0036, .0008), (.0018, .0008)], n=24)
L('vacuum_nipple', 'Vacuum nipple', 'throttle', [(vn, 'brass')], [xf(p, z=d) for p, d in VN], out=.030, fits='throttle_body', fn='Thin hoses here feel the vacuum near the plate and steer the fuel vapor system.', note='By eye.')

step('throttle', ['throttle_bolt', 'throttle_nut'], 'Take the air hose, cables, plugs and coolant hoses off first. Then unscrew the two bolts and two nuts.', back='Tighten the two bolts and two nuts evenly.', tool='12 mm socket', torque=(20, ''), care='Let the engine cool: the two thin hoses carry coolant.', src='RM915E 10-17')
step('throttle', ['throttle_gasket', 'throttle_stud'], 'Pull the body off the plenum and peel off the old gasket. The two studs stay in the plenum.', back='Fit a new gasket with its tab at the top.', src='RM915E 10-17')
step('throttle', ['cable_bracket_bolt'], 'Unscrew the two bolts of the cable bracket.', back='Bolt the cable bracket on.', tool='8 mm socket')
step('throttle', ['cable_bracket'], 'Take the cable bracket off.', back='Hold the bracket on its two feet.')
step('throttle', ['sensor_screw'], 'Unscrew the two bolts of the position sensor.', back='Turn the sensor in its slots until the scan tool shows the right value, then tighten the two bolts.', tool='7 mm socket', torque=(2.0, ''), src='RM915E 10-17, 10-19')
step('throttle', ['throttle_sensor'], 'Pull the sensor straight off the end of the shaft.', back='Slide the sensor on turned by 20 to 30 degrees, then turn it back until it touches the shaft.', src='RM915E 10-17, 10-19')
step('throttle', ['idle_screw'], 'Unscrew the three screws of the idle valve.', back='Fit the three screws.', tool='Cross-head screwdriver')
step('throttle', ['idle_valve', 'idle_rotor'], 'Lift the idle valve off. The rotor comes out of its cap.', back='Lower the valve into its tower with the rotor turning freely.', care='Clean the rotor with a brush only; solvent must not reach the coils.')
step('throttle', ['idle_gasket'], 'Lift off the gasket.', back='Lay a new gasket on the tower.')
step('throttle', ['throttle_drum_nut'], 'Hold the drum and unscrew the nut on the end of the shaft.', back='Tighten the nut while holding the drum.', tool='10 mm socket')
step('throttle', ['throttle_drum'], 'Slide the drum off. The springs let go of it.', back='Hook the springs on the drum’s peg, wind it a little, and slide it on the flats of the shaft.', care='The springs are wound up. Wear eye protection.')
step('throttle', ['return_spring_outer', 'return_spring_inner'], 'Take off the two return springs.', back='Hang both springs on the peg of the body.')
step('throttle', ['throttle_plate_screw'], 'Unscrew the two small screws that hold the plate. In service they are never touched.', back='Fit new screws and spread their ends so they cannot turn out.', tool='Cross-head screwdriver', care='A loose screw here ends up in a cylinder.')
step('throttle', ['throttle_plate'], 'Draw the plate out toward the air cleaner side.', back='Lay the plate on the flat of the shaft and center it in the bore before tightening.')
step('throttle', ['throttle_shaft'], 'Slide the shaft out toward the drum side.', back='Oil the shaft lightly and slide it in.')
step('throttle', ['throttle_seal'], 'Pick the seal out of each side.', back='Press a new seal into each side, lip inward.')
step('throttle', ['throttle_bushing'], 'Drive the two bearings out. They are pressed in at the factory.', back='Press the bearings in flush.')
step('throttle', ['stop_screw'], 'The stop screw is set at the factory and normally stays put.', back='Turn it in until the plate just does not touch the bore, then lock the nut.')
step('throttle', ['coolant_nipple', 'vacuum_nipple'], 'The nipples are pressed in and normally stay put.', back='Press the nipples in.')
step('throttle', ['throttle_body'], 'What is left is the bare casting.', back='Start from the clean casting.')


for i_, b_ in dict(throttle_body='body', throttle_gasket='body_gasket', throttle_bolt='body_bolt', throttle_nut='body_nut', throttle_stud='body_stud', throttle_shaft='shaft', throttle_plate='plate', throttle_plate_screw='plate_screw',
                   throttle_drum='cable_lever', throttle_sensor='tps', sensor_screw='tps_screw', idle_valve='isc_valve', idle_gasket='isc_gasket').items():
    PIECE[i_]['book'] = 'throttle/' + b_                                                # the same piece under its name in data/engine/throttle.json


APART = {'throttle_sensor': 'its rotor turns inside the housing: it sits on the tongue of the throttle shaft and turns with it'}      # pieces of more than one body, and why

# Every screw and nut is turned about its own axis until its thread runs in step with its hole or stud.
mesh_up(__name__)


def moves(say=print):
    """Turn the mechanism through its whole travel. Returns what is wrong: metal in the same place, a stop that does not touch, or a plate, sensor or idle valve that does not work."""
    solid = lambda i: [put(U([m for m, _ in geo_of(i)]), T) for T in PIECE[i]['at']]
    to_, back_ = TS, inv(TS)
    turned = lambda m, a: put(m, to_ @ np.block([[rot('z', -a)[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), 1]]) @ back_)
    still = {i: solid(i) for i in ('throttle_body', 'cable_bracket', 'stop_screw', 'throttle_bushing', 'cable_bracket_bolt', 'throttle_seal')}
    case_ = put(geo_of('throttle_sensor')[0][0], TX)
    going = {i: solid(i) for i in ('throttle_shaft', 'throttle_plate', 'throttle_plate_screw', 'throttle_drum', 'throttle_drum_nut')}
    slot = put(geo_of('throttle_sensor')[1][0], TX)
    bad, vol = [], lambda a, b: (a ^ b).volume() * 1e9
    full = OPEN
    for a in (0, 5, 20, full / 2, 60, full):
        for i, A in going.items():
            for A_ in A:
                m = turned(A_, a)
                for j, B in [*still.items(), ('throttle_sensor', [case_])]:
                    for B_ in B:
                        v = vol(m, B_)
                        if v > (.25 if j == 'throttle_seal' else .02) and not (a == 0 and j == 'throttle_seal'):
                            bad.append('%s cuts %s by %.2f mm3 at %.0f degrees' % (i, j, v, a))
        for i, q in SPR.items():
            w = put(torsion(*q, turned=a), TS)
            for j, B in (('throttle_body', still['throttle_body'][0]), ('throttle_drum', turned(going['throttle_drum'][0], a)), ('throttle_shaft', turned(going['throttle_shaft'][0], a))):
                v = vol(w, B)
                if v > .05:
                    bad.append('%s cuts %s by %.2f mm3 at %.0f degrees' % (i, j, v, a))
                gap = 0 if j == 'throttle_shaft' else w.min_gap(B, .002) * 1000
                if gap > .10:
                    bad.append('%s is %.2f mm off %s at %.0f degrees' % (i, gap, j, a))
    stop, drum_ = still['stop_screw'][0], going['throttle_drum'][0]
    gap = drum_.min_gap(stop, .01) * 1000
    if gap > .05:
        bad.append('the stop screw is %.2f mm off the drum when closed' % gap)
    end = turned(drum_, full)
    if end.min_gap(still['throttle_body'][0], .01) * 1000 > .05:
        bad.append('nothing stops the drum at full throttle')
    if vol(turned(drum_, full + 1), still['throttle_body'][0]) < .02:
        bad.append('the drum turns on past full throttle')
    if vol(turned(drum_, -1), stop) < .02:
        bad.append('the stop screw does not hold the drum back')
    if vol(turned(going['throttle_shaft'][0], 3), slot) < .02:
        bad.append('the shaft does not drive the sensor')
    edge_ = [turned(going['throttle_plate'][0], a).bounding_box() for a in (0, full)]
    say('  plate: %.1f mm of the bore covered when closed, %.1f when open; stop screw gap %.3f mm' % (*((q[5] - q[2]) * 1000 for q in edge_), gap))
    ways = [put(cyl(V(*q) - V(0, 0, .0001), V(*q) + V(0, 0, .0002), .0026, n=24), np.eye(4)) for q in ((BX, SY - .0085, .9524), (BX, SY + .0085, .9524))]
    under = lambda a: U([put(place(m, (0, 0, 0), rot('z', a - 25)), UPZ) for m, _ in geo_of('idle_rotor')[:1]])
    air = lambda a: [(cyl((q.bounding_box()[0] + .0026, (q.bounding_box()[1] + q.bounding_box()[4]) / 2, .9524), (q.bounding_box()[0] + .0026, (q.bounding_box()[1] + q.bounding_box()[4]) / 2, .9554), .0026, n=24) - under(a)).trim_by_plane([0, 0, 1], .9526).volume() * 1e9 for q in ways]
    o, c0 = air(0), air(90)
    say('  idle air: %.1f and %.1f mm3 open above the holes, %.2f and %.2f closed' % (*o, *c0))
    if min(o) < 20 or max(c0) > .01:
        bad.append('the idle rotor does not open and close the air holes')
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'moves freely')

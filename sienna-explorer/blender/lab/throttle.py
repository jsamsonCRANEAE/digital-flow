"""Throttle body: the butterfly on its shaft, two cable wheels with springs, the position sensor, the idle air valve, the opener, cables and hoses."""
import shared as EN
from kit import *
from fittings import *
from core import split, mesh_up, in_step, zeroed
from joints import THR, TCO as CO, TCR as CR, EAR, throttle_edge
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('throttle', 'Throttle body', 'The air gate of the engine. The pedal cable turns a wheel, the wheel turns a shaft, and the shaft tilts a round plate that lets more or less air into the plenum. A sensor reports how far it is open, and a small rotary valve lets a little air past the closed plate so the engine idles.', unit=True,
    note='Drawn after Toyota’s manual for the 2002 Australian Camry with this engine, a cable throttle and the A541E gearbox (ACRM033V2, pages 10-9 and 10-12). That is a Camry, not a Sienna: the closest source at hand. The engine bay photo, of another Sienna with this engine, shows a cable throttle too. No size is printed there; all sizes are scaled from the drawings with the hole of the gasket, 61.4 mm, as the measure, good to about 5 percent.')

# Everything here is drawn in the body's own frame (THR in joints.py): x along the shaft toward the sensor, z up, zero in the middle of the flange face. s is the distance out from the flange toward the air cleaner.
k_ = lambda e=0., s=0., z=0.: V(e, -s, z)
out_ = lambda e=0., s=0., z=0.: THR[:3, :3] @ k_(e, s, z)                             # the same as a move of a piece
YO = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                            # +z out of the bore, toward the air cleaner
LX = np.column_stack([[0, -1, 0], [0, 0, 1], [-1, 0, 0]]).astype(float)             # +z along the shaft to the wheels; x toward the air cleaner, y up
RX = np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]).astype(float)               # +z along the shaft to the sensor
inv = np.linalg.inv
own = lambda g, T: [(put(m, inv(T)), t) for m, t in g]
BR, SS, MO = .0295, .0400, .1030                                                    # bore; shaft and mouth: .6 and 1.55 times the distance of the corner holes from the flange
XL, XR = -.0460, .0845                                                              # ends of the shaft tunnel
TILT = math.radians(-9)                                                             # the closed plate leans 9 degrees, top toward the air cleaner, by eye
nrm = V(0, -math.cos(TILT), math.sin(TILT))                                         # square to the closed plate, toward the air cleaner
OPEN = 90 - abs(math.degrees(TILT))                                                 # how far the plate turns to stand edge-on
pol = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
Zx = lambda e: XL - e                                                               # place along the shaft as height over the end of the tunnel
TS = xf((XL, -SS, 0), LX)                                                           # frame of the shaft, z = 0 at the wheel end of the tunnel
WS = THR @ TS
Z0, ZM, ZH = .0265, .0358, .0384                                                    # hub of the wheels: its inner end, where the two meet, its outer end
ARM = V(.0056, -.0235, 0)                                                           # middle of the round tip of the stop lever, plate closed
ARZ = .0272, .0302                                                                  # where that lever lies along the shaft
AR, PR = .0026, .0024                                                               # radius of its tip and of the peg that stops it at full throttle
FULL = V(*pol(math.hypot(*ARM[:2]), math.degrees(math.atan2(ARM[1], ARM[0])) - OPEN - 2 * math.degrees(math.asin((AR + PR) / 2 / math.hypot(*ARM[:2]))) - .49), 0)
SX, SZ = XL - sum(ARZ) / 2, ARM[1]                                                  # axis of the stop screw
BPG, WPG = (.0205, 330.), (.0190, 150.)                                             # pegs of the springs, distance from the shaft and angle: on the body, on the wheel
SEN = [(.0195, .0285), (.0195, -.0285)]                                             # sensor screws from the shaft: toward the flange, up
IZ = -.0840                                                                         # middle of the idle valve
IS = .0640                                                                          # its seat
VS = [(a * .0140, IZ + .0115) for a in (-1, 1)]                                     # its two screws
SEATS = [(-1, 1, .0280), (1, 1, .0410), (-1, -1, .0120), (1, -1, .0120)]            # what bolts and nuts press on
FEET = [(-.0640, .0560), (-.0360, -.0600)]                                          # bolts of the cable bracket
BS = .0900                                                                          # face the bracket sits on
AIR, AD = k_(-.0030, .0570, -.1120), V(-.16, -.20, -.967) / np.linalg.norm([.16, .20, .967])      # air assist nipple
WA = k_(.0360, .0430, -.0530)                                                       # right end of the water passage

# ---- body --------------------------------------------------------------------------------------------------------
edge = max(throttle_edge().simplify(3e-5).to_polygons(), key=len)
b = join(scyl(k_(0, .001), k_(0, .078), .0362, .0372, e=.0010), scyl(k_(0, .070), k_(0, .1010), .0392, .0400, e=.0010), k=.006)
b = join(b, splate(edge, 0, -.0100, 'xz', .0015), k=.004)
b = join(b, [scyl(k_(a * CO, 0, e * CO), k_(a * CO, s + .0008, e * CO), .0103, .0099, e=.0008) for a, e, s in SEATS], k=.0035)
b = join(b, scyl((-.024, -SS, 0), (XL - .0010, -SS, 0), .0135, .0125, e=.0008), scyl((.030, -SS, 0), (XR + .0010, -SS, 0), .0200, .0220, e=.0010), k=.005)      # shaft bosses: a thin one for the wheels, a thick one for the sensor
b = join(b, [[srod((.0775, -SS, 0), (.0775, -SS + p, q), .0062), scyl((.0705, -SS + p, q), (XR + .0010, -SS + p, q), .0066, .0068, e=.0006)] for p, q in SEN], k=.004)
b = join(b, sbox(k_(.0035, .0555, -.0750), (.0350, .0170, .0740), .0040), k=.005)                                                              # leg for the idle valve
b = join(b, sbox(k_(0, .0612, IZ), (.0470, .0096, .0470), .0030), [scyl(k_(p, .0530, q), k_(p, IS + .0010, q), .0066, e=.0010) for p, q in VS], k=.003)
b = join(b, srod(k_(.0075, .050, -.0760), k_(.0075, .018, -.0360), .0064), k=.004)                                                             # duct to the bore behind the plate
b = join(b, scyl(k_(-.0390, .0430, -.0530), k_(.0400, .0430, -.0530), .0076, e=.0015), scyl(WA, WA - V(0, 0, .0090), .0078, .0074, e=.0008), k=.004)      # water passage
b = join(b, scyl(AIR - AD * .0140, AIR, .0092, .0086, e=.0008), k=.003)
b = join(b, scyl(k_(-.0100, .0460, .030), k_(-.0100, .0460, .0580), .0082, .0080, e=.0010), scyl(k_(-.0180, .0330, .026), k_(-.0180, .0330, .0420), .0050, .0046, e=.0006), k=.003)      # round stub on top and the port of the opener's hose
b = join(b, stube([k_(-.0340, .0580, .0040), k_(-.0480, .0640, .0220), k_(-.0620, .0750, .0535), k_(-.0640, BS + .0006, .0560)], [.0080, .0066, .0074, .0076], 4), k=.004)
b = join(b, stube([k_(-.0340, .0440, -.0540), k_(-.0340, .0600, -.0570), k_(-.0355, .0760, -.0600), k_(-.0360, BS + .0006, -.0600)], [.0066, .0054, .0056, .0070], 4), k=.004)      # feet for the cable bracket
b = join(b, stube([k_(-.0320, .0570, -.0140), k_(-.0520, .0565, -.0200), (SX, -.0562, SZ)], [.0064, .0048, .0046], 4), scyl((SX, -.0506, SZ), (SX, -.0622, SZ), .0046, e=.0005), k=.003)      # arm for the stop screw
bx, bz = pol(*BPG)
b = join(b, srod(k_(-.0300, SS + bx, bz), k_(XL + .0010, SS + bx, bz), .0044), scyl(k_(XL + .002, SS + bx, bz), k_(XL - .0098, SS + bx, bz), .0024, e=.0005), k=.0025)      # peg that holds the springs
b = join(b, srod(k_(-.0320, SS + FULL[0], FULL[1]), k_(XL - .0215, SS + FULL[0], FULL[1]), .0040, .0026), k=.003)                      # stop for full throttle
b = join(b, [srod(k_(.0345 * math.cos(q), .0120, .0345 * math.sin(q)), k_(.0365 * math.cos(q), .0720, .0365 * math.sin(q)), .0022) for q in np.radians([-20, 20, 160])], k=.0025)
body = EN.thin(cast(b, h=.0011, tol=.00013), 15000).trim_by_plane([0, -1, 0], 0)
body += turn([(.0372, -.0010), (.0400, -.0010), (.0408, 0), (.0420, .0012), (.0421, .0024), (.0416, .0036), (.0410, .0040), (.0372, .0040)], k_(0, .0990), (0, -1, 0), 72)                   # rim the air hose is clamped behind
body += cyl(k_(XL - .0215, SS + FULL[0], FULL[1]), k_(XL - ARZ[1] - .0008, SS + FULL[0], FULL[1]), PR, n=48)
body -= U(cyl(k_(), k_(0, .2), BR, n=72), turn([(0, 0), (BR, 0), (BR + .0006, .0060), (BR + .0040, .0220), (.0368, .0330), (.0374, .0372), (.0386, .0382), (0, .0382)], k_(0, .0650), (0, -1, 0), 72), turn([(0, -.01), (BR + .0006, -.01), (BR + .0006, 0), (BR, .0006), (0, .0006)], k_(), (0, -1, 0), 72))
body -= U([cyl(k_(a * CO, -.01, e * CO), k_(a * CO, .06, e * CO), .0045, n=28) for a, e, _ in SEATS], [turn([(0, 0), (.0108, 0), (.0108, .02), (0, .02)], k_(a * CO, s, e * CO), (0, -1, 0), 32) for a, e, s in SEATS], turn([(0, -.001), (.0030, -.001), (.0030, .0070), (0, .0085)], k_(EAR[0], 0, EAR[1]), (0, -1, 0), 24))
tun = lambda X, d: turn([(0, -.001), (.0082, -.001), (.0082, .0030), (.0062, .0032), (.0062, .0141), (.0046, .0145), (.0046, .06), (0, .06)], (X, -SS, 0), (d, 0, 0), 36)
body -= U(tun(XL, 1), tun(XR, -1), turn([(.0100, -.001), (.0132, -.001), (.0132, .0020), (.0100, .0020)], (XR, -SS, 0), (-1, 0, 0), 44), turn([(.0148, -.001), (.0186, -.001), (.0180, .0300), (.0165, .0320), (.0155, .0300)], (XR, -SS, 0), (-1, 0, 0), 44),
          cyl((XR, -SS, 0), (XR + .02, -SS, 0), .045, n=24), cyl((XL, -SS, 0), (XL - .004, -SS, 0), .0145, n=24), cyl((XL - .0030, -SS, 0), (XL - .0120, -SS, 0), .0180, n=36), box(k_(XL - .0066, SS + pol(.0205, BPG[1] + 24)[0], pol(.0205, BPG[1] + 24)[1]), (.0064, .0100, .0100)))
hA, hB = k_(-.0075, IS, IZ), k_(.0075, IS, IZ)                                      # the idle air's two holes in the seat: from ahead of the plate, and back to the bore behind it
body -= U(cyl(k_(0, IS, IZ), k_(0, IS + .03, IZ), .0400, n=24) ^ box(k_(0, IS + .015, IZ), (.06, .03, .056)), cyl(hA + V(0, -.001, 0), k_(-.0075, .0545, IZ), .0030, n=24), cyl(hB + V(0, -.001, 0), k_(.0075, .0540, IZ), .0030, n=24), cyl(k_(.0075, .0550, IZ + .0005), k_(.0075, .0140, -.0270), .0030, n=24),
          cyl(k_(-.0030, .0570, -.0270), AIR + V(0, 0, .0020), .0035, n=24), cyl(AIR + AD * .006, AIR - AD * .0068, .0051, n=24))
body -= U(cyl(k_(-.0450, .0430, -.0530), WA, .0030, n=20), cyl(k_(-.0450, .0430, -.0530), k_(-.0330, .0430, -.0530), .00365, n=20), cyl(WA + V(0, 0, .0030), WA - V(0, 0, .02), .0030, n=20), cyl(WA - V(0, 0, .0030), WA - V(0, 0, .02), .0036, n=20))
VP = k_(-.0180, .0330, .0418)
body -= U(cyl(VP + V(0, 0, .005), VP - V(0, 0, .0062), .0024, n=18), cyl(VP + V(0, 0, .002), VP - V(0, 0, .0120), .0011, n=14), cyl(VP - V(0, 0, .0115), k_(-.0160, .0180, .0205), .0011, n=14), cyl(VP, VP + V(0, 0, .01), .0060, n=20))
body -= U(cyl((SX, -.0617, SZ), (SX, -.0700, SZ), .0056, n=32), [box((XR, -SS + p, q), (.0008, .02, .02)) for p, q in SEN], [cyl(k_(x, BS, z), k_(x, BS + .02, z), .0095, n=24) for x, z in FEET], cyl(WA - V(0, 0, .0088), WA - V(0, 0, .03), .0095, n=24), cyl(AIR - AD * .0002, AIR + AD * .02, .0110, n=24), cyl(k_(-.0388, .0430, -.0530), k_(-.05, .0430, -.0530), .0090, n=24))
TAP = U([stepped(xf(k_(p, IS, q), YO), .005, .0100, THR, n=16) for p, q in VS], [stepped(xf(k_(x, BS, z), YO), .006, .0120, THR, n=16) for x, z in FEET], [stepped(xf((XR, -SS + p, q), RX), .004, .0100, THR, n=16) for p, q in SEN],
        stepped(xf((SX, -.0617, SZ), YO), .005, .0137, THR))                        # the last one right through, for the stop screw
faces = [cyl(k_(0, -.001), k_(0, .0004), .07, n=24), box(k_(0, IS, IZ), (.0480, .0008, .0480)), cyl(k_(0, -.01), k_(0, .0660), BR + .0004, n=60), tun(XL - .0002, 1), tun(XR + .0002, -1), cyl((XR - .0004, -SS, 0), (XR + .001, -SS, 0), .0224, n=32), cyl((XL + .0004, -SS, 0), (XL - .001, -SS, 0), .0128, n=32)]
faces += [cyl(k_(a * CO, s - .0004, e * CO), k_(a * CO, s + .001, e * CO), .0104, n=24) for a, e, s in SEATS] + [cyl(k_(x, BS - .0004, z), k_(x, BS + .001, z), .0078, n=20) for x, z in FEET] + [cyl((XR - .0004, -SS + p, q), (XR + .001, -SS + p, q), .0072, n=20) for p, q in SEN]
faces += [cyl((SX, -.0613, SZ), (SX, -.0630, SZ), .0055, n=24), cyl(k_(XL - .0244, SS + FULL[0], FULL[1]), k_(XL - ARZ[1] - .0020, SS + FULL[0], FULL[1]), PR + .0004, n=24)]
bright, rough = split(body, U(faces))
TB = xf((0, 0, 0), YO)
L('throttle_body', 'Throttle body casting', 'throttle', own([(m.trim_by_plane([0, -1, 0], 2e-6) - TAP, t) for m, t in slim([(rough, 'alu_rough'), (bright, 'machined')], .72)], TB), [THR @ TB], out=V(0, 0, 0), fits='throttle_bushing throttle_seal coolant_nipple coolant_pipe vacuum_nipple air_nipple stop_screw idle_screw sensor_screw cable_bracket_bolt',
  fn='Aluminum casting with a precisely bored air passage. Coolant runs through its floor so the plate does not ice up in damp cold.', note='Scaled from ACRM033V2 10-9 and 10-12, with the corner holes 66.5 mm apart: mouth 103 mm in front of the flange and 84 mm across, shaft at 40 mm, thick boss with two ears for the sensor, leg below for the idle valve, a round stub on top. The two feet of the cable bracket, the arm of the stop screw, the peg that stops the wheels at full throttle, the wall and all passages inside are by eye. What the fifth hole of the flange carries is not shown; here it is blind.')

# ---- fastening to the plenum ---------------------------------------------------------------------------------------
gs = throttle_edge(-.0003) - CS.batch_boolean([CS.circle(BR + .0012, 72)] + [CS.circle(.0045, 24).translate([a * CO, e * CO]) for a, e, _ in SEATS] + [CS.circle(.0034, 24).translate(list(EAR))], m3.OpType.Add)
bead = CS.circle(BR + .0052, 72) - CS.circle(BR + .0028, 72)
L('throttle_gasket', 'Throttle body gasket', 'throttle', [(gs.extrude(.0005).translate([0, 0, -.0006]) + bead.extrude(.0007).translate([0, 0, -.0007]), 'gasket')], [THR @ TB], out=out_(0, -.045), fn='Seals the body against the plenum. Always fitted new.', note='Outline scaled from ACRM033V2 10-9: four corner holes, a fifth hole in an ear on top and a lobe below. The corner holes stand 1.085 times the big hole apart; with that hole at 61.4 mm, by eye, this gives 66.5 mm.')
for i_, nm, n, ln in (('throttle_bolt', 'Throttle body bolt, long', 1, .0550), ('throttle_bolt_short', 'Throttle body bolt, short', 0, .0430)):
    a, e, s = SEATS[n]
    L(i_, nm, 'throttle', [(screwbolt(.008, ln, threaded=ln - .0025 if n else .0220, n=15), 'dark_steel')], [THR @ xf(k_(a * CO, s, e * CO), YO)], out=out_(a * .012, .130, .012), via=[out_(0, ln - .012), out_(a * .012, .075, .012)], flex='throttle_body', thread=(.008, .00125, .013), fn='Top corner on the sensor side.' if n else 'Top corner on the cable side.',
      note=f'Two bolts of two lengths, {ln * 1000:.0f} mm here: scaled from ACRM033V2 10-9, where the long one is threaded up to the head. Published: 20 N·m in the text, 19.5 on the picture. M8 by eye. To come out past the rim of the mouth it has to be tilted.')
L('throttle_nut', 'Throttle body nut', 'throttle', [(hexnut(.008, af=.012, h=.0072, n=20), 'dark_steel')], [THR @ xf(k_(a * CO, .0120, -CO), YO) for a in (-1, 1)], out=out_(0, .110), via=[out_(0, .035)], flex='throttle_body', thread=(.008, .00125, .0072), fits='throttle_stud', fn='Two nuts at the bottom, on studs in the plenum.', note='Published: the count and 20 N·m (ACRM033V2 10-9, 10-14). Size by eye.')
st = U(zeroed(thread(.008, .00125, -.0150, -.0010, 20), .008, .00125), turn([(0, -.0018), (.0032, -.0018), (.0032, -.0005), (.0040, .0003), (.0040, .0080), (.0034, .0090), (0, .0090)], n=20), zeroed(thread(.008, .00125, .0080, .0220, 20), .008, .00125))
L('throttle_stud', 'Throttle body stud', 'throttle', [(st, 'steel')], [in_step(THR @ xf(k_(a * CO, .0006, -CO), YO), .00125, np.eye(4)) for a in (-1, 1)], out=out_(0, -.075), fits='throttle_gasket', fn='Stays in the plenum and carries the weight while the bolts go in.', note='By eye. The nuts are drawn at the bottom corners (ACRM033V2 10-9).')

# ---- cable bracket and stop screw ------------------------------------------------------------------------------------
EU, EL_ = -.0835, -.0995                                                            # grooves of the two wheels, upper and lower
RU, RL_, WI = .0435, .0500, .0009                                                   # radius of their grooves, radius of the wire
TK = .0025                                                                          # thickness of the bracket
A2 = math.radians(281)                                                              # where the throttle cable leaves the lower wheel: it rises 11 degrees on its way to the bracket. The accelerator cable leaves the upper wheel level
P1, D1, S1 = k_(EU, SS, RU + WI), k_(0, 1), .1180
P2, D2, S2 = k_(EL_, SS + (RL_ + WI) * math.cos(A2), (RL_ + WI) * math.sin(A2)), k_(0, -math.sin(A2), math.cos(A2)), .1435
U1, U2 = S1 - SS, (S2 + P2[1]) / -D2[1]                                             # along the cable from the wheel to the back of the bracket
TB2 = xf((P2 + D2 * U2) * [0, 1, 1], np.column_stack([[1, 0, 0], np.cross(D2, [1, 0, 0]), D2]))    # lower part of the bracket, square to its cable: x along the shaft, y up, z along the cable
OP = k_(-.0831, .0840, -.0700)                                                      # opener: middle of the front of its rim
OS = [(.0230, .0193), (.0141, -.0265)]                                                     # its two studs
ring = lambda x, z, r: CS.circle(r, 32).translate([x, z])
flat = outline([(-.0620, .0540), (-.0560, .0540), (-.0522, .0300), (-.0528, 0), (-.0505, -.0140), (-.0442, -.0250), (-.0442, -.0450), (-.0280, -.0520), (-.0270, -.0690), (-.0440, -.0740), (-.0560, -.0780), (-.0640, -.0740), (-.0620, -.0560)], .0030)
flat += CS.batch_hull([ring(-.0560, -.0680, .0060), ring(OP[0] + OS[1][0], OP[2] + OS[1][1], .0072)]) + ring(OP[0] + OS[0][0], OP[2] + OS[0][1], .0075)
flat += CS.batch_hull([ring(*FEET[0], .0092), ring(-.0590, .0400, .0030)])
flat -= CS.batch_boolean([ring(x, z, .0033) for x, z in FEET] + [ring(OP[0], OP[2], .0215)] + [ring(OP[0] + x, OP[2] + z, .0028) for x, z in OS], m3.OpType.Add)
slot = CS.batch_hull([ring(EU, z, .0052) for z in (P1[2], .10)])
lobe = outline([(-.1060, .0245), (-.0595, .0245), (-.0595, .0390), (-.0680, .0475), (-.0835, .0475), (-.0835, .0680), (-.1010, .0680), (-.1060, .0630)], .0020)
pad = lobe ^ CS.batch_hull([ring(EU, .0440, .0150), ring(EU - .0060, .0600, .0090)])
low = outline([(-.1200, -.0170), (-.0640, -.0170), (-.0600, -.0120), (-.0600, .0370), (-.1080, .0370), (-.1080, .0300), (-.1010, .0240), (-.1080, .0180), (-.1200, .0160)], .0022) - CS.batch_hull([ring(x, 0, .0052) for x in (EL_, -.140)])
at_ = lambda cs, s, t=TK: place(cs.extrude(t), k_(0, s), YO)
top2 = (TB2 @ [0, .0365, 0, 1])[:3]
cb = U(at_(flat, BS), at_(lobe - slot, S1), at_(pad - slot, S1 + TK - .0002, TK + .0002), put(low.extrude(TK), TB2), box(k_(-.06075, (BS + S1 + TK) / 2, .0100), (.0025, S1 + TK - BS, .0580)),
       M.batch_hull([box(k_(-.08275, S1 + TK / 2, .0250), (.0465, TK - .0002, .0010)), box((-.0840, top2[1] - TK / 2, top2[2]), (.0480, TK - .0004, .0010))]))
TC = xf(k_(FEET[0][0], BS, 0), YO)
L('cable_bracket', 'Cable bracket', 'throttle', own([(cb.simplify(2e-5), 'steel')], TC), [THR @ TC], out=out_(0, .045), fits='opener', fn='Holds the ends of the cable housings, so only the inner cables move.', note='Bent sheet steel: one slot open at the top, in line with the upper wheel, and 25 mm farther forward one open to the side, in line with the lower wheel. Scaled from ACRM033V2 10-9 and 10-12. The place of the upper bolt is read there too; the lower bolt and the part that carries the opener are hidden and by eye.')
L('cable_bracket_bolt', 'Cable bracket bolt', 'throttle', [(screwbolt(.006, .0130, threaded=.0115, n=16), 'dark_steel')], [THR @ xf(k_(x, BS + TK, z), YO) for x, z in FEET], out=out_(0, .070), thread=(.006, .001, .0100), fn='Holds the cable bracket.', note='By eye.')
ss = U(thread(.005, .0008, -.0120, .0060, 16), turn([(0, -.0135), (.0014, -.0135), (.0018, -.0130), (.0018, -.0115), (0, -.0115)], n=16)) - box((0, 0, .0060), (.0070, .0009, .0024))
ss += hexnut(.005, af=.008, h=.0035, flange=False, n=16)
L('stop_screw', 'Stop screw and lock nut', 'throttle', [(ss, 'steel')], [THR @ xf((SX, -.0617, SZ), YO)], out=out_(0, .045), thread=(.005, .0008, .0105), fits='throttle_body', fn='Keeps the plate from closing so far that it jams in the bore. Set at the factory.', note='By eye: it is not to be seen in Toyota’s drawings. ')

# ---- shaft, plate, wheels, springs --------------------------------------------------------------------------------------
sr, SE = .0040, XR + .0072                                                          # radius; its end inside the sensor
shaft = turn([(0, Zx(SE)), (sr - .0004, Zx(SE)), (sr, Zx(SE - .0004)), (sr, ZH - .0004), (.0030, ZH - .0002), (0, ZH - .0002)], n=72) + put(zeroed(thread(.006, .001, ZH - .0010, ZH + .0056, 18), .006, .001), in_step(np.eye(4), .001, WS))
# in this frame x points to the air cleaner and y up, so the plate's normal is (cos, sin)
R9 = rot('z', math.degrees(TILT))
shaft -= place(box((.02, 0, 0), (.04, .04, .0610)), (0, 0, Zx(0)), R9)
shaft -= U([box((s * .0065, 0, (Z0 + ZH) / 2), (.0070, .02, ZH - Z0)) for s in (-1, 1)])                                                    # flats the wheels fit on
shaft -= U([box((s * .0045, 0, Zx(SE) + .00120), (.0070, .02, .0064)) for s in (-1, 1)])                                                    # tongue that turns the sensor
shaft -= U([stepped(xf((0, 0, 0), R9) @ xf((0, 0, Zx(e)), z=(1, 0, 0)), .004, .0080, WS, n=16) for e in (-.0125, .0125)])
L('throttle_shaft', 'Throttle shaft', 'throttle', [(shaft.simplify(5e-6), 'steel')], [WS], out=out_(-.215), fits='throttle_plate throttle_plate_screw throttle_seal throttle_bushing', fn='Turns the plate. It is milled flat where the plate sits, and shaped at the ends for the wheels and the sensor.', note='How far it reaches on both sides is scaled from ACRM033V2 10-9; its width and the flats are by eye.')
T9 = xf(k_(0, SS), z=nrm, x=(1, 0, 0))
disc_ = put(cyl(k_(), k_(0, .2), BR - .00005, n=80), inv(T9)) ^ box((0, 0, .00075), (.1, .1, .0015))
disc_ -= U([cyl((e, 0, -.01), (e, 0, .01), .0021, n=20) + turn([(0, .0009), (.0021, .0009), (.0026, .0016), (0, .0016)], (e, 0, 0), n=20) for e in (-.0125, .0125)] + [cyl((0, .0225, -.01), (0, .0225, .01), .0009, n=14)])
L('throttle_plate', 'Throttle plate', 'throttle', [(disc_, 'brass')], [THR @ T9], out=out_(0, .150), fits='throttle_shaft', fn='The butterfly. Closed, it stands almost square across the bore; at full pedal it lies edge-on to the air.', note='By eye. Its edge is cut at the closing angle so it seals all round; the pinhole lets a trace of air by.')
L('throttle_plate_screw', 'Throttle plate screw', 'throttle', [(screwbolt(.004, .0072, threaded=.0066, head='pan', n=16), 'steel')], [THR @ T9 @ xf((e, 0, .0015)) for e in (-.0125, .0125)], out=out_(0, .180), thread=(.004, .0007, .0038), fits='throttle_shaft', fn='Fix the plate to the shaft. Their ends are spread at the factory so they cannot work loose into the engine.', note='By eye.')
bush = turn([(.0043, 0), (.0058, 0), (.00615, .0003), (.00615, .0105), (.0058, .0108), (.0043, .0108), (.004015, .0105), (.004015, .0003)], n=72)
sl = turn([(.0052, 0), (.0081, 0), (.0081, .0027), (.0076, .0030), (.0060, .0030), (.0054, .0026), (.0040, .0026), (.0040, .0021), (.0050, .0019), (.0052, .0014)], n=36)
ends = [(XL, LX, -1), (XR, RX, 1)]
L('throttle_bushing', 'Shaft bearing', 'throttle', [(bush, 'steel')], [THR @ xf(V(X, -SS, 0) - F[:, 2] * .0140, F) for X, F, _ in ends], out=[out_(s * .050) for *_, s in ends], fits='throttle_body', fn='Pressed in on both sides. The shaft turns in them for the life of the engine.', note='By eye.')
L('throttle_seal', 'Shaft seal', 'throttle', [(sl, 'rubber')], [THR @ xf(V(X, -SS, 0) - F[:, 2] * .0030, F) for X, F, _ in ends], out=[out_(s * .065) for *_, s in ends], fits='throttle_body throttle_shaft', fn='Keeps unmeasured air from leaking in along the shaft.', note='By eye.')

sec = lambda r0, r1, a0, a1, n=48: CS([[pol(r1, a) for a in np.linspace(a0, a1, n)] + [pol(r0, a) for a in np.linspace(a1, a0, n)]])
RO = .0722
AO = 360 - math.degrees(math.asin(-OP[2] / RO))                                     # arm the opener pushes: length and angle to the middle of its round tip, at the height of the rod
SU, SL_ = (73, 203), (212, 370)                                                     # the pieces of rim, plate closed
HK1, HK2 = 196., 221.                                                               # where the two cables are hooked in


def rim(R, z, w, inside, over, a, hook, way):
    """The piece of a cable wheel's rim between two angles, with its groove and the hole for the cable's end. way: to which side of the hole the wire leaves."""
    q = (w - .0050) / 2 * .012 / over
    m = sec(R - inside, R + over, *a).extrude(w).translate([0, 0, z - w / 2]) - turn([(R - .0002, z - .0013), (R + .012, z - .0013 - q), (R + .012, z + .0013 + q), (R - .0002, z + .0013)], n=96)
    m += cyl((*pol(R - .0020, hook), z - w / 2), (*pol(R - .0020, hook), z + w / 2), .0062, n=28)
    return m - U(cyl((*pol(R - .0016, hook), z - w), (*pol(R - .0016, hook), z + w), .0026, n=24), sec(R - .0002, R + .0060, *sorted((hook, hook + way * 14)), 8).extrude(.0026).translate([0, 0, z - .0013]))


tie = lambda a, r, w, z0, z1: CS.batch_hull([CS.circle(.0066, 24), CS.circle(w, 20).translate(list(pol(r, a)))]).extrude(z1 - z0).translate([0, 0, z0])
upper = turn([(0, Z0), (.0085, Z0), (.0085, ZM), (0, ZM)], n=36) + rim(RU, XL - EU, .0140, .0070, .0045, SU, HK1, -1) + U([tie(a, RU - .0050, w, .0318, .0350) for a, w in ((82, .0042), (134, .0036), (192, .0042))])
upper += CS.batch_hull([CS.circle(.0066, 24), CS.circle(AR, 32).translate([ARM[0] - .00001, ARM[1]])]).extrude(ARZ[1] - ARZ[0]).translate([0, 0, ARZ[0]])      # stop lever
upper += tie(WPG[1], WPG[0], .0034, *ARZ) + cyl((*pol(*WPG), .0192), (*pol(*WPG), .0290), .0018, n=32)                                             # peg for the springs
lower = turn([(0, ZM), (.0095, ZM), (.0095, ZH), (0, ZH)], n=36) + rim(RL_, XL - EL_, .0070, .0100, .0070, SL_, HK2, 1) + tie(AO, RO, .0040, ZM, ZH)
for a, w in ((236, .0050), (343, .0050)):                                             # the lower wheel is dished: its rim stands farther out than its hub
    lower += tie(a, .0330, w, ZM, ZH) + M.batch_hull([cyl((*pol(.0330, a), ZM), (*pol(.0330, a), ZH), w, n=20), cyl((*pol(RL_ - .0050, a), XL - EL_ - .0030), (*pol(RL_ - .0050, a), XL - EL_ - .0004), w, n=20)])
bore_ = cyl((0, 0, -.05), (0, 0, .05), sr + .0001, n=32) ^ box((0, 0, 0), (.0062, .02, .2))
L('throttle_drum', 'Accelerator cable wheel', 'throttle', [((upper - bore_).simplify(5e-6), 'steel')], [WS], out=out_(-.235), fits='throttle_shaft', fn='The accelerator cable wraps over it and turns the shaft evenly. Its short lever rests on the stop screw when the pedal is up.', note='A piece of rim that points up, 44 mm to the cable: scaled from ACRM033V2 10-9 and 10-12. The stop lever and the peg for the springs are by eye.')
L('throttle_trans_wheel', 'Transmission cable wheel', 'throttle', [((lower - bore_).simplify(5e-6), 'steel')], [WS], out=out_(-.262), fits='throttle_shaft', fn='Turns with the other wheel and pulls the throttle cable of the gearbox. The throttle opener pushes against its long arm.', note='A second piece of rim that points down and stands farther out than the nut, 50 mm to the cable: scaled from ACRM033V2 10-9 and 10-12. The arm for the opener is by eye.')
L('throttle_drum_nut', 'Wheel nut', 'throttle', [(hexnut(.006, af=.010, h=.0042, flange=True, n=18), 'steel')], [WS @ xf((0, 0, ZH))], out=out_(-.285), thread=(.006, .001, .0042), fits='throttle_shaft', fn='Clamps both wheels on the shaft.', note='Drawn on ACRM033V2 10-9; size by eye.')


def torsion(R, wire, z0, z1, k, legs=(.0235, .0215), turned=0., n=8, seg=22):
    """Return spring round the shaft. Its first leg lies against the peg on the body, its last one against the peg on the wheel,
    and it winds up as the cable turns the wheel (turned: by how many degrees)."""
    side = lambda peg, r: math.degrees(math.asin((r + wire + .00001) / peg[0]))
    a0, a1 = BPG[1] + side(BPG, .0024), WPG[1] - side(WPG, .0018) - turned - 360 * k
    R = R * (a0 - a1 - turned) / (a0 - a1)                                           # the same wire in a little more turns
    t = np.linspace(0, 1, int((a0 - a1) / 360 * seg) + 1)
    a = np.radians(a0 + (a1 - a0) * t)
    P = np.column_stack([R * np.cos(a), R * np.sin(a), z0 + (z1 - z0) * t])
    e0, e1 = [V(math.cos(q), math.sin(q), 0) for q in (a[0], a[-1])]
    return pipe(np.vstack([[V(0, 0, z0) + e0 * legs[0]], [V(0, 0, z0) + e0 * (R + wire * 1.5)], P, [V(0, 0, z1) + e1 * (R + wire * 1.5)], [V(0, 0, z1) + e1 * legs[1]]]), wire, n, smooth=False)


SPR = dict(return_spring_outer=(.0160, .00100, .0072, .0214, 5), return_spring_inner=(.0098, .00080, .0051, .0246, 6))
L('return_spring_outer', 'Outer return spring', 'throttle', [(torsion(*SPR['return_spring_outer']), 'steel')], [WS], out=out_(-.206), flex='throttle_shaft throttle_body', fits='throttle_body throttle_drum', fn='Turns the plate shut when you lift your foot. One leg rests on a peg of the body, the other pushes a peg of the wheel.', note='A wide coil spring of six turns round the shaft, between body and wheels: ACRM033V2 10-12. Wire and pegs by eye. That there are two is a guess: the US safety rule for throttles (FMVSS 124) asks for two separate sources of return force.')
L('return_spring_inner', 'Inner return spring', 'throttle', [(torsion(*SPR['return_spring_inner']), 'steel')], [WS], out=out_(-.206), flex='throttle_shaft throttle_body', fits='throttle_body throttle_drum', fn='A second spring on the same two pegs, so the throttle still closes if one breaks.', note='By eye, and a guess: see the outer spring.')

# ---- throttle position sensor -------------------------------------------------------------------------------------------
TX = xf((XR, -SS, 0), RX)                                                           # z = 0 on the body's face; x toward the flange, y up
W_, T_, DP = .0250, .0150, .0125
CT = xf((-.0260, -.0120, .0185), z=(-1, 0, 0), x=(0, 0, 1))                           # the plug comes from the air cleaner's side
sk, pn = socket_(3, W_, T_, back=.0120, deep=DP, wall=.0016, r=.0026)
ears = CS.batch_boolean([CS.batch_hull([CS.circle(.0066, 28).translate([p, q]), CS.circle(.0140, 36).translate([p * .3, q * .3])]) for p, q in SEN] + [CS.circle(.0220, 64)], m3.OpType.Add)
case = U(ears.extrude(.0042).translate([0, 0, .0002]), turn([(0, .0002), (.0220, .0002), (.0220, .0086), (.0206, .0100), (.0186, .0104), (.0186, .0256), (.0168, .0274), (0, .0274)], n=64), M.batch_hull([put(bar(rr(T_, W_, .0026), -.0245, -DP - .001), CT), cyl((-.0030, -.0050, .0110), (-.0030, -.0050, .0262), .0125, n=36)]))
case -= put(bar(rr(T_ - .003, W_ - .003, .001), -DP - .0002, .01), CT)
slots = lambda r, z0, z1: U([M.batch_hull([cyl((p + q * d * .0016 / .03453, q - p * d * .0016 / .03453, z0), (p + q * d * .0016 / .03453, q - p * d * .0016 / .03453, z1), r, n=20) for d in (-1, 1)]) for p, q in SEN])      # the ears are slotted round the shaft
case = case + put(sk, CT) - U(slots(.0023, -.01, .02), turn([(0, -.001), (.0125, -.001), (.0125, .0070), (.0090, .0074), (.0040, .0074), (.0040, .0090), (0, .0090)], n=48))
case -= U([cyl((p, q, .0044), (p, q, .03), .0050, n=40) for p, q in SEN])                                                                    # room for the screw heads
case += turn([(.0102, -.0014), (.0125, -.0014), (.0130, -.0010), (.0130, .0010), (.0102, .0010)], n=48)
bushes = slots(.0030, .0002, .0044) - slots(.00225, -.01, .02)
rotor = turn([(0, .0030), (.0056, .0030), (.0058, .0032), (.0058, .0052), (.0110, .0052), (.0110, .0064), (.0058, .0064), (.0058, .0069), (.0039, .0070), (.0039, .0088), (0, .0088)], n=48) - box((0, 0, .0050), (.0020, .0080, .0048))      # it sits with its slot on the tongue at the end of the shaft, which carries and turns it
wip = U([place(M.batch_hull([box((.0075 + e, 0, .0051), (.0010, .0070, .0003)), box((.0075 + e, .0050, .0044), (.0010, .0010, .0003))]), (0, 0, 0), rot('z', a)) for a in (40,) for e in (0, .0018)])
L('throttle_sensor', 'Throttle position sensor', 'throttle', [(case - bushes, 'black'), (rotor, 'white'), (U(bushes, put(pn, CT)), 'steel'), (wip, 'copper')], [THR @ TX], out=out_(.082), fits='throttle_shaft', fn='A turning contact slides over a resistor track. The engine computer reads from it how far the plate is open.',
  note='Round housing with two slotted ears and a socket for three wires that faces the air cleaner: scaled from ACRM033V2 10-9 and 10-12. Published there: three terminals, sensor voltage, ground and supply. The white part inside is the rotor: it sits with a slot on the tongue of the throttle shaft and turns with it, free of the housing by a tenth of a millimeter all round. The inside is by eye.')
L('sensor_screw', 'Sensor screw', 'throttle', [(screwbolt(.004, .0130, threaded=.0110, head='hex', af=.007, h=.0032, n=16), 'steel')], [THR @ TX @ xf((p, q, .0044), rot('z', 30)) for p, q in SEN], out=out_(.110), thread=(.004, .0007, .0085), fits='throttle_sensor', fn='The slotted ears let the sensor be turned a little to set it.', note='Published: two, 2.0 N·m (ACRM033V2 10-9). Places scaled from the drawing, size by eye.')

# ---- idle air control valve ----------------------------------------------------------------------------------------------
GI, RZ = .0008, .0088                                                               # gasket; how far the rotor sits over the seat
TI = xf(k_(0, IS, IZ), YO)                                                          # z = 0 on the seat, x along the shaft, y up
VQ = [(p, q - IZ) for p, q in VS]
sq = rr(.0480, .0480, .0050)
through = lambda r, z0, z1: U([cyl((p, q, z0), (p, q, z1), r, n=24) for p, q in VQ])
L('idle_gasket', 'Idle valve gasket', 'throttle', [((rr(.0466, .0466, .0044) - CS.circle(.0122, 44)).extrude(GI) - through(.0028, -.01, .01), 'filter')], [THR @ TI], out=out_(0, .030), fn='Seals the idle valve on the body.', note='By eye.')
base = bar(sq, GI, .0115, .0003) - U(turn([(0, 0), (.0118, 0), (.0118, .0084), (.0100, .0088), (.0100, .02), (0, .02)], n=48), through(.0028, -.01, .02))
CI = xf((0, -.0380, .0410), z=(0, 0, 1), x=(1, 0, 0))
si, pi_ = socket_(3, .0280, .0150, back=.0120, deep=.0120, wall=.0016, r=.0026)
can = bar(sq, .0115, .0310, 0, .0012) + M.batch_hull([put(bar(rr(.0150, .0280, .0026), -.0255, -.0125), CI), box((0, -.0200, .0210), (.0300, .0040, .0170))])
can -= U(cyl((0, 0, 0), (0, 0, .0293), .0135, n=48), through(.0028, 0, .05), put(bar(rr(.0118, .0248, .001), -.0121, .01), CI))
can += put(si, CI) + turn([(.0019, .0262), (.0050, .0262), (.0050, .0295), (.0019, .0295)], n=24)
wind = U([turn([(.0112, z), (.01355, z), (.01355, z + .0046), (.0112, z + .0046)], n=40) for z in (.0164, .0222)])
L('idle_valve', 'Idle air control valve', 'throttle', [(base, 'alu'), (can, 'black'), (wind, 'copper'), (put(pi_, CI), 'brass')], [THR @ TI], out=out_(0, .060), fits='idle_rotor', fn='Two coils turn a small valve. The engine computer uses it to hold the idle speed, also when the air conditioner or steering pump loads the engine.', note='A square block of 48 mm below the bore, its middle 84 mm under the shaft, held from the front by two screws, with a socket for three wires below: scaled from ACRM033V2 10-9 and 10-12. The inside is by eye.')
rt = U(turn([(0, -.0087), (.0113, -.0087), (.0114, -.0086), (.0114, -.0012), (.0110, -.0008), (.0030, -.0008), (.0030, .0056), (0, .0056)], n=56), turn([(0, .0050), (.0018, .0050), (.0018, .0192), (0, .0192)], n=20))
rt -= cyl((0, 0, -.0100), (0, 0, -.0050), .0106, n=56) ^ box((0, 0, -.0080), (.0400, .0062, .0064))      # channel across its flat underside: in line with the two holes it lets air by, turned across it covers both
rt = place(rt, (0, 0, RZ), rot('z', 25))                                             # drawn a little open, as at idle
mag = turn([(.0018, .0066), (.0086, .0066), (.0092, .0072), (.0092, .0162), (.0086, .0168), (.0018, .0168)], n=40).translate([0, 0, RZ])      # ends under the bearing in the can
L('idle_rotor', 'Idle valve rotor', 'throttle', [(rt, 'machined'), (mag, 'dark_steel')], [THR @ TI], out=out_(0, .085), fits='idle_valve', fn='A magnet on a shaft with a flat drum below. A channel in its underside joins the two air holes in the seat; turned away, the drum covers both.', note='By eye.')
L('idle_screw', 'Idle valve screw', 'throttle', [(screwbolt(.005, .0400, threaded=.0160, head='pan', n=16), 'steel')], [THR @ TI @ xf((p, q, .0310)) for p, q in VQ], out=out_(0, .100), thread=(.005, .0008, .0080), fits='throttle_body', fn='Two long screws go right through the valve.', note='Two, side by side in the upper half of the front face: ACRM033V2 10-9. Size by eye.')

# ---- throttle opener --------------------------------------------------------------------------------------------------------
TO = xf(OP, YO)
RTIP = float(.0840 - SS - RO * math.cos(math.radians(AO)) - .0040 - .0010)           # how far behind the front of the rim the rod ends: 1 mm short of the arm, as with the engine running
shell_ = turn([(.0060, -.0186), (.0075, -.0192), (.0130, -.0180), (.0185, -.0150), (.0200, -.0110), (.0202, -.0068), (.0242, -.0064), (.0245, -.0058), (.0245, -.0006), (.0240, 0), (.0205, .0004), (.0198, .0012), (.0196, .0052), (.0180, .0066), (.0150, .0070), (.0146, .0076), (.0144, .0120), (.0132, .0134), (.0104, .0140), (.0098, .0148), (.0094, .0182), (.0080, .0196), (.0014, .0196),
                (.0014, .0184), (.0078, .0184), (.0084, .0176), (.0088, .0144), (.0096, .0128), (.0128, .0122), (.0134, .0116), (.0136, .0072), (.0146, .0058), (.0176, .0054), (.0186, .0046), (.0188, .0008), (.0196, -.0008), (.0234, -.0014), (.0234, -.0052), (.0190, -.0060), (.0190, -.0106), (.0176, -.0140), (.0126, -.0168), (.0073, -.0180), (.0060, -.0176)], n=64)
diaph = turn([(0, -.0052), (.0120, -.0052), (.0150, -.0030), (.0175, -.0048), (.0234, -.0040), (.0234, -.0032), (.0175, -.0038), (.0150, -.0020), (.0120, -.0042), (0, -.0042)], n=48)
rod_ = turn([(0, -RTIP), (.0040, -RTIP), (.0044, -RTIP + .0004), (.0044, -RTIP + .0014), (.0030, -RTIP + .0018), (.0030, -.0046), (0, -.0046)], n=24)
ear_ = U([CS.batch_hull([CS.circle(.0062, 24).translate([x, z]), CS.circle(.0120, 24).translate([x * .45, z * .45])]).extrude(.0026).translate([0, 0, -.0048]) for x, z in OS]) - turn([(0, -.01), (.0240, -.01), (.0240, .01), (0, .01)], n=64)
post = U([turn([(0, -.0030), (.0046, -.0030), (.0046, BS - .0840 - .00002), (0, BS - .0840 - .00002)], (x, z, 0), n=24) + put(zeroed(thread(.005, .0008, .0040, .0150, 24), .005, .0008), in_step(xf((x, z, 0)), .0008, THR @ TO)) for x, z in OS])
nip = turn([(.0014, .0186), (.0026, .0186), (.0026, .0310), (.0032, .0322), (.0032, .0330), (.0026, .0352), (.0021, .0360), (.0014, .0360)], n=24)
L('opener', 'Throttle opener', 'throttle', [(U(shell_, nip, ear_, post), 'steel'), (diaph, 'rubber'), (rod_, 'steel'), (spring_wire(.0080, .0006, -.0040, .0120, 5, n=6, seg=16), 'machined')], [THR @ TO], out=out_(-.045, .060), fn='A vacuum can. With the engine off its spring pushes the rod against the arm of the lower wheel and holds the throttle a little open for the start; once the engine runs, vacuum pulls the rod back.',
  note='Round can of 49 mm with a stepped dome, below the wheels, its hose nipple toward the front: scaled from ACRM033V2 10-9 and 10-12. Its two studs, the rod and the inside are by eye. Drawn as with the engine running.')
ON = [THR @ TO @ xf((x, z, BS - .0840 + TK)) for x, z in OS]
L('opener_nut', 'Opener nut', 'throttle', [(hexnut(.005, af=.008, h=.0040, flange=False, n=16), 'steel')], ON, out=out_(-.045, .085), thread=(.005, .0008, .0040), fits='opener', fn='Hold the opener on the cable bracket.', note='By eye: Toyota does not show how the opener is held.')

# ---- nipples ---------------------------------------------------------------------------------------------------------------
cn = barb(.0048, .0230, wall=.0013, bead=.0009, n=32) + turn([(.0033, -.0055), (.0036, -.0055), (.0037, 0), (.0056, 0), (.0056, .0010), (.0048, .0012), (.0033, .0012)], n=32)
WR = xf(WA - V(0, 0, .0088), z=(0, 0, -1))
L('coolant_nipple', 'Coolant nipple', 'throttle', [(cn, 'steel')], [THR @ WR], out=.030, fits='throttle_body', fn='A hose brings engine coolant to the floor of the body here.', note='A water hose with a spring clamp is drawn below this side of the body (ACRM033V2 10-9); the nipple itself is hidden there. Size and place by eye.')
PW = bent([k_(-.0338, .0430, -.0530), k_(-.0470, .0430, -.0530), k_(-.0470, .0740, -.0650), k_(-.0485, .0750, -.1130)], [.0070, .0090])
DW = (PW[-1] - PW[-2]) / np.linalg.norm(PW[-1] - PW[-2])
TW = xf(PW[-1], z=DW)
ring_ = lambda p, d, r: turn([(.0030, -.0012), (r - .0006, -.0012), (r, -.0004), (r, .0004), (r - .0006, .0012), (.0030, .0012)], p, d, 24)
wp = pipe(PW, .0036, 18, smooth=False) + ring_(k_(-.0400, .0430, -.0530), (-1, 0, 0), .0056) + ring_(PW[-1] - DW * .0040, DW, .0045)
wp -= pipe(np.vstack([PW[0] + [.003, 0, 0], PW, PW[-1] + DW * .003]), .0026, 14, smooth=False)
L('coolant_pipe', 'Coolant pipe', 'throttle', [(put(wp, inv(TW)), 'steel')], [THR @ TW], out=out_(-.030, 0, -.010), via=[out_(-.016)], fits='throttle_body', fn='The coolant leaves the body through this short bent pipe.', note='Toyota draws a nipple that points down and away to the side here (ACRM033V2 10-9). Its way round the rear valve cover is by eye.')
vn = barb(.0024, .0150, wall=.0010, bead=.0005, n=24) + turn([(.0014, -.0050), (.0023, -.0050), (.0024, 0), (.0036, 0), (.0036, .0008), (.0014, .0008)], n=24)
TV = xf(VP)
L('vacuum_nipple', 'Vacuum nipple', 'throttle', [(vn, 'brass')], [THR @ TV], out=.030, fits='throttle_body', fn='Gives the throttle opener the vacuum from behind the plate.', note='Beside the round stub on top of the body (ACRM033V2 10-9). Size by eye; the drawing does not show the passage inside.')
an = barb(.0058, .0260, wall=.0014, bead=.0009, n=32) + turn([(.0044, -.0065), (.0051, -.0065), (.0052, 0), (.0072, 0), (.0072, .0012), (.0044, .0012)], n=32)
TN = xf(AIR, z=AD)
L('air_nipple', 'Air assist nipple', 'throttle', [(an, 'steel')], [THR @ TN], out=.030, fits='throttle_body', fn='Air for the injectors leaves here, ahead of the plate.', note='Points down under the body: ACRM033V2 10-9. Size by eye. It stands about 15 mm farther out than drawn, clear of the rear valve cover.')

# ---- hoses and cables -----------------------------------------------------------------------------------------------------
HO = [k_(*q) for q in ((-.0180, .0330, .0428), (-.0180, .0340, .0560), (-.0210, .0430, .0680), (-.0300, .0640, .0730), (-.0420, .0920, .0730), (-.0530, .1180, .0620), (-.0590, .1390, .0400), (-.0620, .1510, .0120), (-.0640, .1545, -.0180), (-.0690, .1570, -.0460), (-.0760, .1530, -.0640), (-.0820, .1410, -.0715), (-.0831, .1270, -.0702), (-.0831, .1052, -.0700))]
TH = xf(HO[0])
hose_ = lambda P, r, w, n=20, sub=5: hose(np.array(P), r, w, n, sub)
L('opener_hose', 'Throttle opener hose', 'throttle', [(put(hose_(HO, .0042, .0018, 16), inv(TH)), 'rubber')], [THR @ TH], out=out_(.030, .090, .030), via=[out_(.006, .024, .020)], flex='vacuum_nipple opener cable_bracket throttle_body', fits='vacuum_nipple opener', fn='Brings vacuum from the body to the opener.', note='Runs from the top of the body down in front of the cable bracket: ACRM033V2 10-9.')
WL = [PW[-1] - DW * .0220, PW[-1], k_(-.0490, .0790, -.1330), k_(-.0510, .0910, -.1540), k_(-.0540, .1110, -.1680), k_(-.0560, .1330, -.1740)]
WQ = [WA - V(0, 0, .0112), WA - V(0, 0, .0400), k_(.0370, .0460, -.1200), k_(.0400, .0600, -.1480), k_(.0420, .0820, -.1640), k_(.0420, .1050, -.1700)]
# both hoses are the same part, drawn twice: their shape differs
L('water_hose', 'Water bypass hose, cable side', 'throttle', [(put(hose_(WL, .0072, .0036, 22), inv(TW)), 'rubber')], [THR @ TW], out=out_(-.020, .030, -.070), flex='coolant_pipe', fits='coolant_pipe', fn='Warm coolant leaves the throttle body here.', note='ACRM033V2 10-9 shows two water hoses with spring clamps, cut off. Where they go is not shown there, so they end free here too. Size and way by eye.')
L('water_hose_2', 'Water bypass hose, sensor side', 'throttle', [(put(hose_(WQ, .0080, .0032, 22), inv(WR)), 'rubber')], [THR @ WR], out=out_(.020, .030, -.070), flex='coolant_nipple', fits='coolant_nipple', fn='Warm coolant from the engine comes in here.', note='See the other water hose. Which of the two brings the coolant is a guess.')
WN = [AIR + AD * .0016, AIR + AD * .0320, AIR + AD * .0440 + k_(0, .002, 0), k_(-.0140, .0800, -.1660), k_(-.0170, .1020, -.1750), k_(-.0180, .1260, -.1780)]
L('air_assist_hose', 'Air assist hose', 'throttle', [(put(hose_(WN, .0090, .0032, 24), inv(TN)), 'rubber')], [THR @ TN], out=out_(0, .040, -.070), flex='air_nipple', fits='air_nipple', fn='Leads filtered air from ahead of the plate to the tips of the injectors, where it helps to break up the fuel.', note='Its upper end with a spring clamp is drawn on ACRM033V2 10-9, cut off; it ends free here too. Size and way by eye.')
CL = [(TW @ xf((0, 0, -.0120)), .0072), (WR @ xf((0, 0, .0125)), .0080), (TN @ xf((0, 0, .0125)), .0090)]
CX_ = [(0, 1, 0), (1, .4, 0), (1, 0, 0)]
clamp_at = lambda T, x: T @ xf((0, 0, 0), z=(0, 0, 1), x=inv(T)[:3, :3] @ k_(*x))
L('water_clamp', 'Hose clamp, water', 'throttle', [(band(.0080, .0090, .0009, 36), 'steel')], [THR @ clamp_at(CL[1][0], CX_[1])], out=out_(.020, .030, -.095), flex='water_hose_2 coolant_nipple throttle_body', fits='water_hose_2', fn='Spring clamp. Squeeze its two tabs and it lets go of the hose.', note='Drawn on ACRM033V2 10-9, a band with an opening and two tabs. Size by eye.')
L('water_clamp_2', 'Hose clamp, water', 'throttle', [(band(.0072, .0090, .0009, 36), 'steel')], [THR @ clamp_at(CL[0][0], CX_[0])], out=out_(-.020, .030, -.095), flex='water_hose coolant_pipe', fits='water_hose', fn='Spring clamp. Squeeze its two tabs and it lets go of the hose.', note='Drawn on ACRM033V2 10-9. Size by eye.')
L('air_clamp', 'Hose clamp, air assist', 'throttle', [(band(.0090, .0090, .0009, 36), 'steel')], [THR @ clamp_at(CL[2][0], CX_[2])], out=out_(0, .040, -.095), flex='air_assist_hose air_nipple throttle_body idle_valve', fits='air_assist_hose', fn='Spring clamp of the air assist hose.', note='Drawn on ACRM033V2 10-9. Size by eye.')

MS, PS_, NH = .0100, .00125, .0060                                                  # thread of the cable ends, lock nut
SL0, SL1 = -.0130, .0300                                                            # threaded sleeve, from the back of the bracket


def cable(P, D, u, R, e, hook, down):
    """One cable, z = 0 at the back of the bracket, z along the cable: its end piece in the wheel, the wire round the groove, the threaded sleeve in the bracket's slot, boot and housing, which bends down by `down`. Returns the solids and the frame."""
    T = xf(P + D * u, z=D, x=(1, 0, 0))
    a1 = math.degrees(math.atan2((P - k_(0, SS))[2], -(P - k_(0, SS))[1]))
    a1 += 360 if a1 < 0 else 0
    arc = [k_(e, SS + (R + WI) * math.cos(a), (R + WI) * math.sin(a)) for a in np.radians(np.linspace(hook, a1, 24))]
    q = np.radians(hook)
    end = cyl(k_(e - .0024, SS + (R - .0016) * math.cos(q), (R - .0016) * math.sin(q)), k_(e + .0024, SS + (R - .0016) * math.cos(q), (R - .0016) * math.sin(q)), .0024, n=24)
    wire = pipe(np.vstack([arc, P + D * (u + SL0 + .004)]), WI * .97, 10, smooth=False)
    m = [(put(U(wire, end), inv(T)), 'steel')]
    sleeve = turn([(.0014, SL0), (.0040, SL0), (.0040, SL1 + .0010), (.0014, SL1 + .0010)], n=28) + put(zeroed(thread(MS, PS_, SL0 + .0005, SL1 - .0040, 18), MS, PS_), in_step(np.eye(4), PS_, THR @ T)) - cyl((0, 0, SL0 - .01), (0, 0, SL1 + .01), .0014, n=16)
    sleeve += turn([(.0014, SL1 - .0045), (.0056, SL1 - .0045), (.0062, SL1 - .0038), (.0062, SL1 + .0080), (.0056, SL1 + .0088), (.0014, SL1 + .0088)], n=32)
    path = [V(0, -down * t, SL1 + z) for t, z in ((0, .0070), (0, .0220), (.10, .0400), (.45, .0620), (1, .0840))]
    hous = pipe(path, .0040, 16, 5) - pipe(np.vstack([2 * path[0] - path[1], path, 2 * path[-1] - path[-2]]), .0013, 8, 5)
    boot = turn([(.0041, SL1 + .0090), (.0070, SL1 + .0090), (.0074, SL1 + .0096), (.0074, SL1 + .0160), (.0068, SL1 + .0170), (.0058, SL1 + .0205), (.0041, SL1 + .0205)], n=32)
    inner = pipe(np.vstack([[V(0, 0, SL0 + .0035)], [V(0, 0, SL1)], path, 2 * path[-1] - path[-2]]), WI, 8, 3)
    return m + [(sleeve - hous, 'machined'), (boot - hous, 'rubber'), (hous, 'black'), (inner - m[0][0], 'steel')], T


g1, T1 = cable(P1, D1, U1, RU, EU, HK1, .0120)
g2, T2 = cable(P2, D2, U2, RL_, EL_, HK2, .0360)
UPS, SIDE = out_(0, 0, 1), out_(-1)
L('accel_cable', 'Accelerator cable', 'throttle', g1, [THR @ T1], out=UPS * .045 + out_(-.020, .080), via=[UPS * .034], flex='throttle_drum throttle_trans_wheel throttle_drum_nut cable_bracket', fits='cable_nut', fn='Comes from the gas pedal. Its housing ends in the bracket; the wire inside runs over the upper wheel and turns it.', note='Threaded end with two lock nuts in the upper slot of the bracket: ACRM033V2 10-9 and 10-12. In the engine bay photo of another Sienna a bright bar that looks like this sleeve sits about 27 mm lower and points 14 degrees farther down; the photo is too blurred there to be sure, so the drawing was followed. Thread, lengths and the hook in the wheel by eye; the housing is cut off.')
L('throttle_cable', 'Throttle cable to the gearbox', 'throttle', g2, [THR @ T2], out=SIDE * .055 + out_(0, .080), via=[SIDE * .034], flex='throttle_drum throttle_trans_wheel throttle_drum_nut cable_bracket opener', fits='cable_nut', fn='Tells the gearbox how far the throttle is open: the lower wheel pulls its wire.', note='Threaded end with two lock nuts in the lower slot of the bracket: ACRM033V2 10-9 and 10-12. Thread, lengths and the hook in the wheel by eye; the housing is cut off.')
NT = [T @ xf((0, 0, z), rot('x', 180) if z < 0 else rot('z', 0)) for T, w in ((T1, 2 * TK), (T2, TK)) for z in (-.00003, w + .00003)]
L('cable_nut', 'Cable lock nut', 'throttle', [(hexnut(MS, PS_, af=.017, h=NH, flange=False, n=20), 'steel')], [THR @ T for T in NT], out=[UPS * .045 + out_(-.020, .080) - THR[:3, :3] @ D1 * .035, UPS * .045 + out_(-.020, .080) + THR[:3, :3] @ D1 * .060, SIDE * .055 + out_(0, .045), SIDE * .055 + out_(0, .140)], via=[[UPS * .034, UPS * .034, SIDE * .034, SIDE * .034]], flex='throttle_drum throttle_trans_wheel opener cable_bracket', thread=(MS, PS_, NH), fn='Two on each cable, one on either side of the bracket. They set the length of the cable.', note='Drawn on ACRM033V2 10-9 and 10-12. Size by eye.')


step('throttle', ['opener_hose'], 'Pull the hose off the opener and off the top of the body.', back='Push the hose on both nipples.', src='ACRM033V2 10-9')
step('throttle', ['water_clamp', 'water_clamp_2', 'air_clamp'], 'Squeeze the three spring clamps and slide them down the hoses.', back='Set the clamps behind the beads of the nipples.', tool='Pliers', care='Let the engine cool: the water hoses carry coolant. Drain some of it first.', src='ACRM033V2 10-9, 10-10')
step('throttle', ['water_hose', 'water_hose_2', 'air_assist_hose'], 'Pull off the air assist hose and the two water hoses.', back='Push the three hoses on.', src='ACRM033V2 10-9, 10-10')
step('throttle', ['accel_cable', ('cable_nut', [0, 1])], 'Loosen the lock nuts of the accelerator cable, lift it out of the upper slot and unhook it from its wheel.', back='Hook the cable into the wheel and set it into the slot. With the pedal up it must have a little slack.', tool='Two 17 mm wrenches', src='ACRM033V2 10-9')
step('throttle', ['throttle_cable', ('cable_nut', [2, 3])], 'Do the same with the throttle cable of the gearbox: it leaves the lower slot sideways.', back='Hook the cable in and set its length again: the gearbox shifts by it.', tool='Two 17 mm wrenches', src='ACRM033V2 10-9')
step('throttle', ['throttle_bolt', 'throttle_bolt_short', 'throttle_nut'], 'Unscrew the two bolts and two nuts. Tilt the bolts to get them past the rim of the mouth.', back='Tighten the two bolts and two nuts evenly. The long bolt goes on the sensor side.', tool='12 mm socket', torque=(20, ''), src='ACRM033V2 10-9, 10-14')
step('throttle', ['throttle_gasket', 'throttle_stud'], 'Pull the body off the plenum and peel off the old gasket. The two studs stay in the plenum.', back='Fit a new gasket with its ear at the top.', src='ACRM033V2 10-9')
step('throttle', ['cable_bracket_bolt'], 'Unscrew the two bolts of the cable bracket.', back='Bolt the cable bracket on.', tool='10 mm socket')
step('throttle', ['cable_bracket', 'opener', 'opener_nut'], 'Take the cable bracket off together with the opener, then undo the opener’s two nuts.', back='Fit the opener to the bracket and hold both on the two feet. The opener’s rod points at the arm of the lower wheel.', tool='8 mm wrench')
step('throttle', ['sensor_screw'], 'Unscrew the two screws of the position sensor.', back='Turn the sensor in its slots until the reading is right, then tighten the two screws.', tool='7 mm socket', torque=(2.0, ''), src='ACRM033V2 10-9, 10-12')
step('throttle', ['throttle_sensor'], 'Pull the sensor straight off the end of the shaft.', back='Check that the plate is closed, slide the sensor on turned by 20 to 30 degrees, then turn it back.', src='ACRM033V2 10-12')
step('throttle', ['idle_screw'], 'Unscrew the two long screws of the idle valve.', back='Fit the two screws.', tool='Cross-head screwdriver', src='ACRM033V2 10-9')
step('throttle', ['idle_valve', 'idle_rotor'], 'Pull the idle valve off toward the front. The rotor stays in it.', back='Set the valve on its seat with the rotor turning freely.', care='Clean the rotor with a brush only; solvent must not reach the coils.')
step('throttle', ['idle_gasket'], 'Take off the gasket.', back='Lay a new gasket on the seat.', src='ACRM033V2 10-9')
step('throttle', ['throttle_drum_nut'], 'Hold the wheels and unscrew the nut on the end of the shaft.', back='Tighten the nut while holding the wheels.', tool='10 mm socket')
step('throttle', ['throttle_trans_wheel'], 'Slide the lower wheel off.', back='Slide it on the flats of the shaft.')
step('throttle', ['throttle_drum'], 'Slide the upper wheel off. The springs let go of it.', back='Hook the springs on the wheel’s peg, wind it a little, and slide it on the flats of the shaft.', care='The springs are wound up. Wear eye protection.')
step('throttle', ['return_spring_outer', 'return_spring_inner'], 'Take off the two return springs.', back='Hang both springs on the peg of the body.')
step('throttle', ['throttle_plate_screw'], 'Unscrew the two small screws that hold the plate. In service they are never touched.', back='Fit new screws and spread their ends so they cannot turn out.', tool='Cross-head screwdriver', care='A loose screw here ends up in a cylinder.')
step('throttle', ['throttle_plate'], 'Draw the plate out toward the air cleaner side.', back='Lay the plate on the flat of the shaft and center it in the bore before tightening.')
step('throttle', ['throttle_shaft'], 'Slide the shaft out toward the wheel side.', back='Oil the shaft lightly and slide it in.')
step('throttle', ['throttle_seal'], 'Pick the seal out of each side.', back='Press a new seal into each side, lip inward.')
step('throttle', ['throttle_bushing'], 'Drive the two bearings out. They are pressed in at the factory.', back='Press the bearings in flush.')
step('throttle', ['stop_screw'], 'The stop screw is set at the factory and normally stays put.', back='Turn it in until the plate just does not touch the bore, then lock the nut.')
step('throttle', ['coolant_nipple', 'coolant_pipe', 'vacuum_nipple', 'air_nipple'], 'The nipples and the short pipe are pressed in and normally stay put.', back='Press them in.')
step('throttle', ['throttle_body'], 'What is left is the bare casting.', back='Start from the clean casting.')


for i_, b_ in dict(throttle_body='body', throttle_gasket='body_gasket', throttle_bolt='body_bolt', throttle_bolt_short='body_bolt', throttle_nut='body_nut', throttle_stud='body_stud', throttle_shaft='shaft', throttle_plate='plate', throttle_plate_screw='plate_screw',
                   throttle_drum='cable_lever', throttle_trans_wheel='trans_lever', return_spring_outer='return_spring', stop_screw='stop_screw', throttle_sensor='tps', sensor_screw='tps_screw', idle_valve='isc_valve', idle_gasket='isc_gasket', cable_bracket='cable_bracket',
                   accel_cable='accel_cable', throttle_cable='throttle_cable', cable_nut='cable_nut', opener='opener', opener_hose='opener_hose', air_assist_hose='air_assist_hose', water_hose='water_hose', water_hose_2='water_hose').items():
    PIECE[i_]['book'] = 'throttle/' + b_                                                # the same piece under its name in data/engine/throttle.json


APART = {'throttle_sensor': 'its rotor turns inside the housing: it sits on the tongue of the throttle shaft and turns with it', 'opener': 'rod, diaphragm and spring move inside the can', 'accel_cable': 'the wire slides in its housing', 'throttle_cable': 'the wire slides in its housing'}      # pieces of more than one body, and why

# Every screw and nut is turned about its own axis until its thread runs in step with its hole or stud.
mesh_up(__name__)


def moves(say=print):
    """Turn the mechanism through its whole travel. Returns what is wrong: metal in the same place, a stop that does not touch, or a plate, sensor, opener or idle valve that does not work."""
    solid = lambda i: [put(U([m for m, _ in geo_of(i)]), T) for T in PIECE[i]['at']]
    back_ = inv(WS)
    turned = lambda m, a: put(m, WS @ np.block([[rot('z', -a)[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), 1]]) @ back_)
    still = {i: solid(i) for i in ('throttle_body', 'cable_bracket', 'stop_screw', 'throttle_bushing', 'cable_bracket_bolt', 'throttle_seal', 'opener', 'cable_nut', 'coolant_pipe', 'throttle_bolt_short', 'throttle_nut', 'opener_nut', 'opener_hose', 'idle_valve')}
    still['cable sleeves'] = [put(m, PIECE[i]['at'][0]) for i in ('accel_cable', 'throttle_cable') for m in [geo_of(i)[1][0]]]
    case_ = put(geo_of('throttle_sensor')[0][0], THR @ TX)
    going = {i: solid(i) for i in ('throttle_shaft', 'throttle_plate', 'throttle_plate_screw', 'throttle_drum', 'throttle_trans_wheel', 'throttle_drum_nut')}
    slot = put(geo_of('throttle_sensor')[1][0], THR @ TX)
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
            w = put(torsion(*q, turned=a), WS)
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
        bad.append('the stop screw is %.2f mm off the wheel when closed' % gap)
    end = turned(drum_, full)
    if end.min_gap(still['throttle_body'][0], .01) * 1000 > .05:
        bad.append('nothing stops the wheel at full throttle')
    if vol(turned(drum_, full + 1), still['throttle_body'][0]) < .02:
        bad.append('the wheel turns on past full throttle')
    if vol(turned(drum_, -1), stop) < .02:
        bad.append('the stop screw does not hold the wheel back')
    if vol(turned(going['throttle_shaft'][0], 3), slot) < .02:
        bad.append('the shaft does not drive the sensor')
    edge_ = [put(turned(going['throttle_plate'][0], a), inv(THR)).bounding_box() for a in (0, full)]
    push = going['throttle_trans_wheel'][0].min_gap(still['opener'][0], .02) * 1000
    say('  plate: %.1f mm of the bore covered when closed, %.1f when open; stop screw gap %.3f mm; opener %.1f mm short of its arm with the engine running' % (*((q[5] - q[2]) * 1000 for q in edge_), gap, push))
    if not .3 < push < 3:
        bad.append('the opener does not reach the arm of the lower wheel')
    for R, hook, way, i in ((RU, HK1, -1, 'upper'), (RL_, HK2, 1, 'lower')):               # the wire must find a groove under it from its hook to where it leaves, closed and open
        (lo, hi), leave = (SU, 90) if i == 'upper' else (SL_, math.degrees(A2))
        for a in (0, full):
            if not (lo - a <= leave <= hi - a and lo - a <= hook - a <= hi - a and (hook - a - leave) * way < 0):
                bad.append('the %s wheel has no groove under its cable at %.0f degrees' % (i, a))
    # idle air: a slice just over the seat, over each of the two holes
    under = lambda a: U([place(m, (0, 0, 0), rot('z', a - 25)) for m, _ in geo_of('idle_rotor')[:1]])
    air = lambda a: [(cyl((x, 0, .0003), (x, 0, .0030), .0030, n=24) - under(a)).volume() * 1e9 for x in (-.0075, .0075)]
    o, c0 = air(0), air(90)
    say('  idle air: %.1f and %.1f mm3 open above the holes, %.2f and %.2f closed' % (*o, *c0))
    if min(o) < 20 or max(c0) > .01:
        bad.append('the idle rotor does not open and close the air holes')
    # the hollow spaces of the body: idle air from ahead of the plate to behind it, air for the injectors from ahead of it, vacuum for the opener from behind it, coolant from nipple to nipple and nowhere else
    P_ = [put(m, inv(THR)) for i in ('throttle_body', 'throttle_shaft', 'throttle_bushing', 'throttle_seal', 'coolant_nipple', 'coolant_pipe', 'vacuum_nipple', 'air_nipple') for m in solid(i)]
    P_ += [put(cyl((0, 0, .0001), (0, 0, .0014), BR + .0004, n=72), T9), *(cyl((s * .0288, -SS, 0), (s * .0360, -SS, 0), .0048, n=36) for s in (-1, 1))]      # the closed plate without its pinhole and its play
    P_ += [P_[0].translate([s * 2e-5 * (i == j) for j in range(3)]) for i in range(3) for s in (-1, 1)]                    # closes the hair-thin joints between the cast and the machined skin
    P_ += [cyl(k_(0, -.002), k_(0, .0005), .033, n=40), cyl(k_(0, .1020), k_(0, .106), .0395, n=40), box(k_(0, IS + .0008, IZ), (.044, .0020, .044)), cyl(k_(EAR[0], -.002, EAR[1]), k_(EAR[0], .0005, EAR[1]), .006, n=20)]
    P_ += [cyl(p, p + d * .004, .0075, n=24) for p, d in ((WR[:3, 3] + WR[:3, 2] * .0225, WR[:3, 2]), (TW[:3, 3] - TW[:3, 2] * .0005, TW[:3, 2]), (TV[:3, 3] + TV[:3, 2] * .0145, TV[:3, 2]), (TN[:3, 3] + TN[:3, 2] * .0255, TN[:3, 2]))]
    r = rooms(U(P_), V(-.12, -.13, -.17), V(.12, .02, .09))
    ahead, behind, wet = k_(0, .080), k_(0, .010), WR[:3, 3] + WR[:3, 2] * .010
    for t, a, c, want in (('idle air from ahead of the plate', ahead, hA + V(0, .003, 0), True), ('idle air to behind the plate', behind, hB + V(0, .003, 0), True), ('air for the injectors', ahead, AIR + AD * .010, True), ('vacuum for the opener', behind, VP + V(0, 0, .008), True),
                          ('coolant through the body', wet, TW[:3, 3] - TW[:3, 2] * .006, True), ('coolant and air', wet, ahead, False), ('coolant and vacuum', wet, behind, False), ('air past the closed plate', ahead, behind, False), ('coolant to the outside', wet, k_(-.11, .12, -.16), False), ('air to the outside', behind, k_(-.11, .12, -.16), False)):
        if r.same(a, c) != want:
            bad.append(t + (': the way is blocked' if want else ': they must not be connected'))
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'moves freely')

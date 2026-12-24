"""Ignition: six stick coils in the valve covers and six spark plugs, each plug opened into the pieces it is made from."""
from kit import *
from fittings import *
import engine as EN
from core import CY, T0, mesh_up

asm('ignition', 'Ignition coils and spark plugs', 'Each cylinder has its own coil, standing on its own plug. The engine computer tells each coil when to fire; the coil turns 12 volts into tens of thousands, and the plug makes the spark that lights the mixture.',
    note='Two banks of three. The rear three sit against the firewall, under the intake plenum. A spark plug is made in one and is never taken apart in service; it is opened here to show what is inside.')

N = [1, 3, 5, 2, 4, 6]                                                              # copies in this order: rear bank from the timing end, then front bank
SEAT, EAR = .2540, .3877                                                            # along the bore from the crank: plug seat in the head (the same as heads.PLUG), origin of the coil, 41.2 mm above the face of the head. The plugs stand T0 off the bore toward the exhaust side (NCF209E EG-50)
GK = .0015                                                                          # crushed gasket
Yv = V(0, 1, 0)
up = lambda n, s, y=0.: xf(EN.bk(EN.bank_of(n), s, T0, CY[n] + y), z=EN.A(EN.bank_of(n)), x=Yv)      # +z out of the well, +x toward the timing end
PLUG = [up(n, SEAT + GK) for n in N]
COIL = [up(n, EAR) for n in N]
EARX, POSTH = -.0290, .0200                                                         # bolt hole from the well's middle, toward the transmission; height of its post above EAR
POSTS = {n: (EN.bk(EN.bank_of(n), EAR + POSTH, T0, CY[n] + EARX), EN.A(EN.bank_of(n))) for n in N}      # for the valve covers: top of each coil post (M6, 16 mm of thread) and its direction
WELL, RIM = .0148, .0053                                                            # for the valve covers: inner radius of the well's lip, and its top above EAR, 46.5 mm above the face of the head (DR012N EG-2, three sections of the 3.3)
TILT = math.radians(31)                                                             # the coil's socket points this much up from level
CD = V(math.cos(TILT), 0, math.sin(TILT))                                           # the way the connector comes off
P = xf((.0355, -.0077, .0360), z=CD, x=(-math.sin(TILT), 0, math.cos(TILT)))        # mouth of the socket, off the middle to one side
CON = [T @ P for T in COIL]

OUT = dict(plug_gasket=.1731, plug_ground=.2051, plug_shell=.2126, plug_packing=.2417, plug_insulator=.2604, plug_center=.3302, plug_resistor=.3366, plug_stud=.3425, plug_nut=.3541, coil_boot=.4015, coil_spring=.4224, coil_seal=.3690, coil_body=.4534, coil_bolt=.4938)      # laid out in one line above the valve cover, 5 to 8 mm apart
# ---- the coil --------------------------------------------------------------------------------------------------
Z = (0, 0, 1)
W_, T_, DEEP = .0270, .0138, .0110
# The head is drawn from the two sections through the whole 3.3 liter engine (DR012N EG-2): from the side, scaled on the 105.5 mm between cylinders, and from the timing end.
Z0_, ZF_, Z1_ = .0071, .0156, .0391                                                 # underside of the flange, top of the flange, top of the box and of the ear
rnd = lambda x0, x1, y, c: [(x + s * c * math.cos(a), q * (y - c) + q * c * math.sin(a)) for x, s, q, w in ((x1 - c, 1, 1, 1), (x0 + c, -1, 1, -1), (x0 + c, -1, -1, 1), (x1 - c, 1, -1, -1)) for a in np.linspace(0, math.pi / 2, 7)[::w]]      # rectangle with round corners, counterclockwise
head = splate(rnd(-.0166, .0209, .0187, .0030), ZF_ - .0010, Z1_, 'xy', .0010)
head = join(head, splate(rnd(-.0203, .0209, .0205, .0090), Z0_, ZF_, 'xy', .0007), k=.0006)
head = join(head, scyl((EARX, 0, POSTH), (EARX, 0, Z1_), .0082, e=.0006), splate([(EARX, -.0080), (-.0150, -.0090), (-.0150, .0090), (EARX, .0080)], POSTH, Z1_, 'xy', .0006), k=.0012)
back_ = sbox((P @ [0, 0, -DEEP - .0100, 1])[:3], (T_ - .0006, W_ - .0006, .0130), .0020, P[:3, :3])                                 # the socket grows out of the box
head = join(head, back_, k=.0008)
head = join(head, scyl((0, 0, -.0660), (0, 0, .0100), .01075, e=.0004), k=.0008)
b_ = cast(head, h=.0008, tol=.0001)
b_ = b_.trim_by_plane([0, 0, 1], -.0655) - cyl((EARX, 0, 0), (EARX, 0, .05), .0046, n=32) - turn([(0, -.0700), (.0043, -.0700), (.0043, -.0640), (0, -.0640)], n=36)
b_ = b_ - (box((EARX, 0, Z1_ + .01), (.0200, .03, .02)))                             # the ear's top is flat, for the bolt
b_ -= turn([(.01035, -.0066), (.0120, -.0068), (.0120, -.0056), (.01035, -.0058)], n=56)                                             # where the mould halves meet the sleeve
collar = turn([(.0100, RIM + .0011), (.0149, RIM + .0011), (.0152, RIM + .0014), (.0152, ZF_ - .0040), (.0100, ZF_ - .0040)], n=64)                      # low step under the flange, on the seal
tower = turn([(.0043, -.0758), (.0066, -.0758), (.0073, -.0750), (.0073, -.0716), (.0067, -.0710), (.0067, -.0668), (.0104, -.0668), (.0107, -.0665), (.01075, -.0655), (.0043, -.0655)], n=64)      # high-voltage tower the boot snaps over
shell_, pins = socket_(4, W_, T_, back=.0060, deep=DEEP)
clear = put(bar(rr(T_ + .0001, W_ + .0001, .0030), -DEEP - .0002, .02), P)
body = U(b_, collar) - clear + U(tower, put(shell_, P))
pot = ext(outline([(-.0120, -.0140), (.0060, -.0140), (.0060, .0140), (-.0120, .0140)], .0015), Z1_ - .0004, Z1_ + .0001, 'xy')       # resin the inside is cast in, flush with the top
body -= pot
sleeve = turn([(.01075, -.0592), (.0111, -.0592), (.0113, -.0588), (.0113, -.0068), (.01075, -.0068)], n=64) - box((-.0113, 0, -.0362), (.0040, .0011, .0500))
bush = turn([(.0033, POSTH), (.0046, POSTH), (.0046, Z1_), (.0033, Z1_)], (EARX, 0, 0), Z, 32)
cup = turn([(0, -.0640), (.0042, -.0640), (.0042, -.0686), (.0038, -.0686), (.0036, -.0644), (0, -.0644)][::-1], n=28)
L('coil_body', 'Ignition coil', 'ignition', [(body, 'plastic'), (pot, 'black'), (sleeve, 'dark_steel'), (bush, 'steel'), (put(pins, P), 'brass'), (cup, 'brass')], COIL, out=OUT['coil_body'], via=[.170], fits='coil_boot coil_seal coil_spring',
  fn='Two windings on an iron core, sealed in resin, with a small switching circuit in the head. When the engine computer cuts the current in the first winding, the second one makes the high voltage.',
  note='The head follows Toyota’s two sections through the 3.3 liter engine (DR012N EG-2): a box about 38 mm across and 32 mm tall on a square flange, the ear level with its top, the socket pointing up by about 30 degrees toward the timing belt. A picture of our own engine shows a head about as wide (RM915E 14-199); its height is not confirmed for the 3.0, and parts sellers disagree on whether both engines use the same coil. A side view of one front coil on the van settles it. Bolt hole 29 mm behind the well (NCF209E EG-49), four pins (EG-68). Stem 22.6 mm; the sections give 22 to 23. Everything else is by eye.')

seal = turn([(.0110, RIM + .0011), (.0168, RIM + .0011), (.0170, RIM + .0009), (.0170, RIM + .0002), (.0168, RIM), (.0149, RIM), (.0144, RIM - .0006), (.0144, .0004), (.0147, -.0004), (.0147, -.0010), (.0142, -.0020), (.0145, -.0032), (.0140, -.0050), (.0131, -.0050), (.0127, -.0044), (.0127, .0017), (.0110, .0017)], n=64)      # flat ring on the rim of the well; its skirt reaches down and its groove goes over the end of the plug tube, 3.6 mm below the rim
L('coil_seal', 'Coil seal', 'ignition', [(seal, 'rubber')], COIL, out=OUT['coil_seal'], via=[.170], fits='coil_body', fn='Closes the top of the plug well so water and dirt stay out.', note='By eye. Toyota draws a round step under the head but not the seal itself. The drawn seal lies on the rim of the well and reaches down over the end of the spark plug tube.')

z = lambda s: s - .2519 + SEAT - EAR                                                # heights first drawn with the plug's seat at .2519
boot = turn([(.0054, z(.2704)), (.0082, z(.2704)), (.0086, z(.2709)), (.0084, z(.2917)), (.0100, z(.2927)), (.0108, z(.2935)), (.0108, z(.3183)), (.0103, z(.3188)), (.0068, z(.3188)), (.0068, z(.3150)), (.0074, z(.3144)), (.0074, z(.3093)), (.0040, z(.3085)), (.0040, z(.3060)), (.0036, z(.3049)), (.0036, z(.2959)),
             (.0050, z(.2949)), (.0050, z(.2904)), (.0054, z(.2897)), (.0053, z(.2869)), (.0056, z(.2849)), (.0053, z(.2829)), (.0056, z(.2809)), (.0053, z(.2789)), (.0056, z(.2769)), (.0053, z(.2749)), (.0061, z(.2711))], n=64)
L('coil_boot', 'Coil boot', 'ignition', [(boot, 'rubber')], COIL, out=OUT['coil_boot'], via=[.170], fits='coil_body coil_spring plug_insulator plug_nut', fn='Rubber sleeve that grips the plug’s ceramic neck and keeps the high voltage from jumping to the well wall.', note='Outline scaled from Toyota’s drawing (RM915E 14-154): one smooth stem, then a band, then a narrower end about three quarters as thick. Its diameter is worked out from the well it has to pass. Other sizes and the inside by eye.')
L('coil_spring', 'Coil contact spring', 'ignition', [(spring_wire(.0028, .00045, z(.2519 + GK + .0505) - .00002, -.0644 + .00002, 9, n=7, seg=15), 'machined')], COIL, out=OUT['coil_spring'], via=[.170], fits='coil_body coil_boot plug_nut', fn='Carries the high voltage from the coil to the top of the plug.', note='By eye. Drawn as long as it is when pressed between the two.')
L('coil_bolt', 'Coil bolt', 'ignition', [(screwbolt(.006, .0336, threaded=.0145, n=20), 'dark_steel')], [T @ xf((EARX, 0, Z1_)) for T in COIL], out=OUT['coil_bolt'], via=None, thread=(.006, .001, .0145), fn='One per coil. Holds the coil down on the valve cover.', note='Published: 8.0 N·m (RM915E 18-5). M6 and the 10 mm hexagon are by eye. The length follows from the height of the coil’s ear.')
L('coil_connector', 'Coil connector', 'ignition', harness_plug(4, W_, T_, DEEP, body=.0105, lead=.0110, bend=-.003), CON, out=[Yv * .0190 + EN.A(EN.bank_of(n)) * (OUT['coil_body'] + .030) for n in N], via=[.0140, [Yv * .0140 * CD[0] + EN.A(EN.bank_of(n)) * (.170 + .0140 * CD[2]) for n in N]], fits='coil_body', fn='The harness end that plugs into the coil.', note='By eye. Wires are cut short here; they run to the engine harness.')

# ---- the spark plug: z = 0 is the shoulder that presses on the gasket ----------------------------------------------
R14 = .0190                                                                         # reach
TOP = .0505                                                                         # shoulder to the top of the terminal
core = turn([(.0040, -R14), (.0058, -R14), (.0062, -R14 + .0004), (.0062, -.0040), (.0061, -.0022), (.0061, 0), (.0100, 0), (.0103, .0003), (.0103, .0025), (.0099, .0029), (.0084, .0032), (.0078, .0040), (.0078, .0118),
             (.0078, .0121), (.0079, .0124), (.0079, .0132), (.0072, .0143), (.0063, .0145), (.0058, .0142), (.0056, .0136), (.0062, .0128), (.0070, .0122), (.0070, .0014), (.0051, .0002), (.0051, -.0086), (.0036, -.0096), (.0036, -.0104), (.0041, -.0112)], n=60)
hexa = cyl((0, 0, .0042), (0, 0, .0121), .008 / math.cos(math.pi / 6), n=6) ^ turn([(0, .0030), (.0082, .0040), (.0094, .0050), (.0094, .0112), (.0080, .0122), (0, .0122)], n=48)
hexa -= cyl((0, 0, 0), (0, 0, .02), .0072, n=48)
th = thread(.014, .00125, -R14 + .0002, -.0019, 30) - cyl((0, 0, -.03), (0, 0, .01), .0058, n=48)
shell = U(core, hexa, th)
L('plug_shell', 'Spark plug shell', 'ignition', [(shell.simplify(1.2e-5), 'steel')], PLUG, out=OUT['plug_shell'], via=[.170], thread=(.014, .00125, .0190), src='der', fits='plug_ground plug_insulator plug_packing plug_gasket', fn='Screws into the head and carries the return side of the spark. The hexagon is where the plug wrench grips.',
  note='Published: 16 mm hexagon and the torque (RM915E 18-5). From parts sellers’ listings for the plug type the owner’s manual names (Denso SK20R11), not from Toyota: 14 mm thread, 19 mm reach. The pitch is the usual one for that thread. Collar, groove and rolled top by eye.')

GAP, TIP = .0011, -.0230                                                            # published gap; end of the center electrode
g0 = TIP - GAP
HT = .0008                                                                          # half the strap's thickness
mid_, bend_ = g0 - HT, .0031                                                      # middle of the strap's flat, radius of its bend
way = np.array([(.00520, -R14 + .0010), (.00520, mid_ + bend_)] + [(.00520 - bend_ + bend_ * math.cos(a), mid_ + bend_ - bend_ * math.sin(a)) for a in np.linspace(.15, math.pi / 2, 9)] + [(-.0015, mid_)])
tan_ = np.gradient(way, axis=0)
nor = np.column_stack([-tan_[:, 1], tan_[:, 0]]) / np.linalg.norm(tan_, axis=1)[:, None] * HT
strap = ext([tuple(q) for q in np.vstack([way + nor, (way - nor)[::-1]])], -.0013, .0013, 'xz')
strap ^= ext(outline([(.0070, -.0013), (.0010, -.0013), (-.0015, -.0008), (-.0015, .0008), (.0010, .0013), (.0070, .0013)]), -.03, 0, 'xy')
strap += cyl((0, 0, g0 - .0003), (0, 0, g0), .0005, n=24)
L('plug_ground', 'Ground electrode', 'ignition', [(strap, 'machined')], PLUG, out=OUT['plug_ground'], via=[.170], thread=(.014, .00125, .0190), src='der', fits='plug_shell', fn='The bent strap the spark jumps to. It is welded to the shell.', note='Published: the gap, 1.0 to 1.1 mm (RM915E 18-6) and 1.1 mm (owner’s manual). How far it hangs below the shell is scaled from a sketch (DR012N EG-27). Width and bend by eye.')

ins = turn([(.0013, -.0214), (.0022, -.0214), (.0027, -.0209), (.0032, -.0112), (.00335, -.00916), (.0049, -.00813), (.0049, .0001), (.0066, .0013), (.0068, .0018), (.0068, .0116), (.0064, .0122), (.0056, .0130), (.00535, .0138), (.00535, .0165),
            *[p for k in range(5) for p in ((.0054, .0170 + k * .0040), (.0057, .0179 + k * .0040), (.0057, .0187 + k * .0040), (.0054, .0196 + k * .0040), (.0050, .0202 + k * .0040))],
            (.0048, .0385), (.0048, .0412), (.0044, .0418), (.0021, .0418), (.0021, -.0060), (.00135, -.0070), (.0013, -.0206)], n=48)
L('plug_insulator', 'Insulator', 'ignition', [(ins, 'ceramic')], PLUG, out=OUT['plug_insulator'], via=[.170], fits='plug_shell plug_center plug_resistor plug_stud plug_packing plug_nut', fn='Alumina ceramic. It keeps the high voltage inside, and the ribs make the path along its surface longer. Its nose burns itself clean.', note='By eye, fitted to the thread, reach and hexagon. How far the nose shows is scaled from a sketch (DR012N EG-27).')
cen = turn([(0, -.0220), (.00115, -.0220), (.00125, -.0215), (.00125, -.0069), (.0019, -.0058), (.0019, -.0046), (.0013, -.0042), (.0013, -.0030), (0, -.0030)], n=32)
L('plug_center', 'Center electrode', 'ignition', [(cen, 'machined'), (turn([(0, -.0218), (.0007, -.0218), (.0007, -.0221), (.00035, -.0224), (.00035, TIP), (0, TIP)][::-1], n=24), 'chrome'), (turn([(0, -.0031), (.0007, -.0031), (.0007, -.0024), (0, -.0024)], n=20), 'copper')], PLUG, out=OUT['plug_center'], via=[.170],
  fits='plug_insulator plug_resistor', fn='Nickel rod with a copper core that carries heat away, and a fine tip of hard iridium alloy where the spark starts.', note='The iridium tip is published (NCF209E EG-68); its 0.7 mm comes from parts sellers’ listings. The rod is by eye.')
res = turn([(0, -.0018), (.00205, -.0018), (.00205, .0098), (0, .0098)], n=32)
glass = [turn([(0, a), (.0021, a), (.0021, b), (0, b)], n=32) for a, b in ((-.0040, -.0018), (.0098, .0118))]
L('plug_resistor', 'Resistor and glass seals', 'ignition', [(res, 'black'), (U(glass) - turn([(0, -.0046), (.00135, -.0046), (.00135, -.0024), (0, -.0024)], n=24) - turn([(0, .0110), (.0016, .0110), (.0016, .0130), (0, .0130)], n=24), 'copper')], PLUG, out=OUT['plug_resistor'], via=[.170], fits='plug_insulator plug_center plug_stud',
  fn='A carbon plug, about 5,000 ohms, that keeps the spark from causing radio noise. Copper and glass powder is melted at both ends so no gas gets past.', note='By eye. That the plug has a resistor comes from its type code.')
stud = U(turn([(0, .0111), (.0012, .0111), (.0015, .0114), (.0015, .0165), (.0019, .0175), (.0019, .0405), (.0019, .0418), (.0034, .0418), (.0034, .0424), (.0018, .0427), (0, .0427)], n=32), thread(.004, .0007, .0420, .0496, 18))
stud -= U([turn([(.00165, q), (.0030, q), (.0030, q + .0005), (.00165, q + .0005)], n=32) for q in np.arange(.0190, .0250, .0010)])
L('plug_stud', 'Terminal stud', 'ignition', [(stud, 'steel')], PLUG, out=OUT['plug_stud'], via=[.170], fits='plug_insulator plug_resistor plug_nut', fn='Steel rod that brings the high voltage down through the ceramic.', note='By eye.')
nut = turn([(.0010, .0425), (.0026, .0425), (.0032, .0431), (.0032, .0456), (.0025, .0463), (.0025, .0473), (.0032, .0481), (.0032, .0492), (.0026, TOP - .0002), (.0022, TOP), (.0010, TOP)], n=40) + turn([(0, .0498), (.0012, .0498), (.0012, TOP), (0, TOP)], n=20) - thread(.004, .0007, .0400, .0499, 18, inner=True)
L('plug_nut', 'Terminal nut', 'ignition', [(nut, 'machined')], PLUG, out=OUT['plug_nut'], via=[.170], fits='plug_stud coil_boot coil_spring', fn='Cap on top of the plug that the coil’s spring presses on.', note='By eye.')
pk = turn([(.0037, -.00952), (.0049, -.00872), (.0049, -.00814), (.0037, -.00894)], n=48)
L('plug_packing', 'Inner packing ring', 'ignition', [(pk, 'copper')], PLUG, out=OUT['plug_packing'], via=[.170], fits='plug_shell plug_insulator', fn='Seals the ceramic against the shell and passes the heat of the nose on to the head.', note='By eye.')
cg = turn([(.0073, -.0013), (.0076, -GK), (.0098, -GK), (.0102, -.0011), (.0102, -.0004), (.0098, 0), (.0076, 0), (.0073, -.0002), (.0073, -.0006), (.0088, -.0006), (.0090, -.00075), (.0088, -.0009), (.0073, -.0009)], n=56)
L('plug_gasket', 'Plug gasket', 'ignition', [(cg, 'machined')], PLUG, out=OUT['plug_gasket'], via=[.170], fits='plug_shell', fn='Folded steel ring that is crushed the first time the plug is tightened and seals the threads.', note='By eye, drawn as it looks once crushed.')

step('ignition', ['coil_connector'], 'With the plenum off, press the lock and pull the connector off each coil.', back='Push each connector on until its lock clicks. The plenum goes back on after this.', care='The plenum comes off first: without that the three rear coils cannot be reached.', src='RM915E 14-154')
step('ignition', ['coil_bolt'], 'Unscrew the bolt of each coil.', back='Fit one bolt per coil.', tool='10 mm socket', torque=(8, ''), src='RM915E 14-154')
step('ignition', ['coil_body', 'coil_seal', 'coil_spring', 'coil_boot'], 'Turn each coil a little to free its boot, then lift it straight out. The rubber boot, the contact spring and the seal slide off the coil.', back='Push each coil down until the boot seats on the plug.', care='A coil that has been dropped or knocked must be replaced.', src='RM915E 18-5')
step('ignition', ['plug_nut', 'plug_stud', 'plug_resistor', 'plug_center', 'plug_insulator', 'plug_packing', 'plug_shell', 'plug_ground', 'plug_gasket'], 'Unscrew the six spark plugs and lift them out of their wells. Each is shown here opened into the pieces it is made from.', back='Start each plug by hand, then tighten it.', tool='16 mm plug wrench', torque=(18, ''), care='Work on a cold engine. Never set the gap of these plugs and do not scratch the fine tip.', src='RM915E 18-5')

# Coil bolts and plugs are turned about their own axis until their thread runs in step with the hole in the cover or the head. The ground strap is welded to the shell and turns with it.
mesh_up(__name__, only='coil_bolt plug_shell')
PIECE['plug_ground']['at'] = [T @ np.linalg.inv(p) @ g for T, p, g in zip(PIECE['plug_shell']['at'], PLUG, PIECE['plug_ground']['at'])]

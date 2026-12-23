"""Ignition: six stick coils in the valve covers and six spark plugs, each plug opened into the pieces it is made from."""
from kit import *
from fittings import *
import engine as EN
from core import CY

asm('ignition', 'Ignition coils and spark plugs', 'Each cylinder has its own coil, standing on its own plug. The engine computer tells each coil when to fire; the coil turns 12 volts into tens of thousands, and the plug makes the spark that lights the mixture.',
    note='Two banks of three. The rear three sit against the firewall, under the intake plenum. A spark plug is made in one and is never taken apart in service; it is opened here to show what is inside.')

N = [1, 3, 5, 2, 4, 6]                                                              # copies in this order: rear bank from the timing end, then front bank
SEAT, EAR = .2519, .3856                                                            # along the bore from the crank: plug seat in the head, coil seat on the valve cover
GK = .0015                                                                          # crushed gasket
up = lambda n, s, t=0.: xf(EN.bk(EN.bank_of(n), s, t, CY[n]), z=EN.A(EN.bank_of(n)), x=EN.O(EN.bank_of(n)))
PLUG = [up(n, SEAT + GK) for n in N]
COIL = [up(n, EAR) for n in N]
CX, CZ = .0500, .0129                                                               # mouth of the coil's socket
CON = [T @ xf((CX, 0, CZ), z=(1, 0, 0), x=(0, 0, 1)) for T in COIL]

OUT = dict(plug_gasket=.1731, plug_ground=.2051, plug_shell=.2126, plug_packing=.2417, plug_insulator=.2604, plug_center=.3302, plug_resistor=.3366, plug_stud=.3425, plug_nut=.3541, coil_boot=.4015, coil_spring=.444, coil_seal=.3988, coil_body=.4744, coil_bolt=.518)      # laid out in one line above the valve cover, 5 to 8 mm apart
# ---- the coil --------------------------------------------------------------------------------------------------
Z = (0, 0, 1)
W_, T_, DEEP = .0205, .0150, .0130
head = join(sbox((.0040, 0, .0142), (.0460, .0280, .0205), .0035), sbox((.0080, 0, .0235), (.0330, .0215, .0070), .0022), scyl((0, 0, -.0030), (0, 0, .0080), .0168, e=.0012), k=.0020)
head = join(head, sbox((.0245, 0, .0129), (.0200, .0205, .0150), .0030), k=.0025)
head = join(head, scyl((-.0270, 0, 0), (-.0270, 0, .0072), .0088, e=.0006), sbox((-.0190, 0, .0036), (.0170, .0150, .0072), .0010), k=.0022)
head = join(head, [sbox((-.0200, s * .0062, .0085), (.0100, .0020, .0070), .0008) for s in (-1, 1)], k=.0016)                           # webs that stiffen the bolt ear
head = cut(head, [sbox((x, s * .0150, .0130), (.0060, .0040, .0120), .0010) for x in (-.0080, .0020, .0120) for s in (-1, 1)], sbox((.0080, 0, .0278), (.0270, .0160, .0030), .0010), k=.0008)
head = join(head, scyl((0, 0, -.0520), (0, 0, .0010), .01125, e=.0008), k=.0020)
b_ = cast(head, h=.0008, tol=.0001)
b_ = b_.trim_by_plane([0, 0, 1], -.0506) - cyl((-.0270, 0, -.01), (-.0270, 0, .02), .0046, n=32)
b_ -= turn([(0, .0071), (.0093, .0071), (.0093, .0200), (0, .0200)], (-.0270, 0, 0), Z, 36)
b_ -= U([turn([(.01085, z), (.0125, z - .0002), (.0125, z + .0012), (.01085, z + .0010)], n=56) for z in (-.0100, -.0470)])                # two shallow rings where the mould halves meet the sleeve
tower = turn([(.0043, -.0700), (.0066, -.0700), (.0074, -.0690), (.0074, -.0620), (.0067, -.0614), (.0067, -.0590), (.0078, -.0580), (.0078, -.0505), (.0043, -.0505)], n=48)      # high-voltage tower the boot snaps over
tower += turn([(0, -.0590), (.0050, -.0590), (.0050, -.0500), (0, -.0500)], n=36)
bx = lambda x0, x1: rbox(((x0 + x1) / 2, 0, CZ), (x1 - x0, W_, T_), .0030, 8)
shell_, pins = socket_(4, W_, T_, back=.0060, deep=DEEP)
P = xf((CX, 0, CZ), z=(1, 0, 0), x=(0, 0, 1))
clear = put(bar(rr(T_ + .0001, W_ + .0001, .0030), -DEEP - .0002, .02), P)
body = U(b_ - clear, tower, put(shell_, P))
body -= box((.0080, 0, .0267), (.0244, .0134, .0020))
pot = ext(outline([(-.0040, -.0065), (.0200, -.0065), (.0200, .0065), (-.0040, .0065)], .0012), .0250, .0262, 'xy')                      # resin the windings are cast in
sleeve = turn([(.01125, -.0455), (.0118, -.0455), (.0118, -.0115), (.01125, -.0115)], n=64) - box((-.0118, 0, -.03), (.0040, .0011, .05))
bush = turn([(.0033, .0001), (.0045, .0001), (.0045, .0072), (.0033, .0072)], (-.0270, 0, 0), Z, 32)
cup = turn([(0, -.0594), (.0042, -.0594), (.0042, -.0640), (.0038, -.0640), (.0036, -.0598), (0, -.0598)][::-1], n=28)
L('coil_body', 'Ignition coil', 'ignition', [(body, 'plastic'), (pot, 'black'), (sleeve, 'dark_steel'), (bush, 'steel'), (put(pins, P), 'brass'), (cup, 'brass')], COIL, out=OUT['coil_body'], via=[.170], fits='coil_boot coil_seal coil_spring',
  fn='Two windings on an iron core, sealed in resin, with a small switching circuit in the head. When the engine computer cuts the current in the first winding, the second one makes the high voltage.',
  note='Shape follows Toyota’s drawing (RM915E 14-154): square head, bolt ear opposite the socket, long round stick. Sizes by eye, fitted to the plug wells. Four pins: battery feed, ground, firing signal, and a signal back that the spark went.')

seal = turn([(.0116, -.0008), (.0170, -.0008), (.0176, -.0014), (.0176, -.0028), (.0168, -.0034), (.0150, -.0034), (.0144, -.0040), (.0146, -.0052), (.0142, -.0060), (.0145, -.0072), (.0140, -.0084), (.0126, -.0084), (.0123, -.0060), (.0116, -.0054)], n=64)
L('coil_seal', 'Coil seal', 'ignition', [(seal, 'rubber')], COIL, out=OUT['coil_seal'], via=[.170], fits='coil_body', fn='Closes the top of the plug well so water and dirt stay out.', note='By eye.')

z = lambda s: s - EAR
boot = turn([(.0054, z(.2704)), (.0086, z(.2704)), (.0090, z(.2709)), (.0088, z(.2859)), (.0104, z(.2871)), (.0107, z(.2879)), (.0107, z(.3044)), (.0104, z(.3052)), (.0094, z(.3063)), (.0094, z(.3130)), (.0106, z(.3142)),
             (.01115, z(.3155)), (.01115, z(.3335)), (.0106, z(.3345)), (.0079, z(.3345)), (.0077, z(.3272)), (.0068, z(.3266)), (.0068, z(.3244)), (.0075, z(.3238)), (.0075, z(.3152)), (.0040, z(.3140)), (.0040, z(.3060)), (.0036, z(.3049)), (.0036, z(.2959)),
             (.0050, z(.2949)), (.0050, z(.2904)), (.0054, z(.2897)), (.0053, z(.2869)), (.0056, z(.2849)), (.0053, z(.2829)), (.0056, z(.2809)), (.0053, z(.2789)), (.0056, z(.2769)), (.0053, z(.2749)), (.0061, z(.2711))], n=44)
boot -= U([rbox((.0112 * math.cos(a), .0112 * math.sin(a), z(.3235)), (.0011, .0011, .0130), .0004, 6) for a in np.arange(12) * math.pi / 6])
L('coil_boot', 'Coil boot', 'ignition', [(boot, 'rubber')], COIL, out=OUT['coil_boot'], via=[.170], fits='coil_body coil_spring plug_insulator plug_nut', fn='Rubber sleeve that grips the plug’s ceramic neck and keeps the high voltage from jumping to the well wall.', note='Outline follows Toyota’s drawing: a thick band, then a narrower end. Sizes by eye.')
L('coil_spring', 'Coil contact spring', 'ignition', [(spring_wire(.0028, .00045, z(.30395), z(.3258), 9, n=7, seg=15), 'machined')], COIL, out=OUT['coil_spring'], via=[.170], fits='coil_body coil_boot', fn='Carries the high voltage from the coil to the top of the plug.', note='By eye.')
L('coil_bolt', 'Coil bolt', 'ignition', [(screwbolt(.006, .022, threaded=.0145, n=20), 'dark_steel')], [T @ xf((-.0270, 0, .0072)) for T in COIL], out=OUT['coil_bolt'], via=None, thread=(.006, .001, .0145), fn='One per coil. Holds the coil down on the valve cover.', note='Tightening torque is published. M6 and the length are by eye from the drawing.')
L('coil_connector', 'Coil connector', 'ignition', harness_plug(4, W_, T_, DEEP, bend=.004), CON, out=[EN.O(EN.bank_of(n)) * .060 + EN.A(EN.bank_of(n)) * OUT['coil_body'] for n in N], via=[.030], fits='coil_body', fn='The harness end that plugs into the coil.', note='By eye. Wires are cut short here; they run to the engine harness.')

# ---- the spark plug: z = 0 is the shoulder that presses on the gasket ----------------------------------------------
R14 = .0190                                                                         # reach
TOP = .0505                                                                         # shoulder to the top of the terminal
core = turn([(.0040, -R14), (.0062, -R14), (.0066, -R14 + .0005), (.0062, -.0040), (.0061, -.0022), (.0061, 0), (.0100, 0), (.0103, .0003), (.0103, .0025), (.0099, .0029), (.0084, .0032), (.0083, .0042), (.0088, .0046), (.0088, .0118),
             (.0078, .0121), (.0079, .0124), (.0079, .0132), (.0072, .0143), (.0063, .0145), (.0058, .0142), (.0056, .0136), (.0062, .0128), (.0070, .0122), (.0070, .0014), (.0051, .0002), (.0051, -.0082), (.0036, -.0092), (.0036, -.0104), (.0041, -.0112)], n=60)
hexa = cyl((0, 0, .0042), (0, 0, .0121), .008 / math.cos(math.pi / 6), n=6) ^ turn([(0, .0030), (.0082, .0040), (.0094, .0050), (.0094, .0112), (.0080, .0122), (0, .0122)], n=48)
hexa -= cyl((0, 0, 0), (0, 0, .02), .0072, n=48)
th = thread(.014, .00125, -R14 + .0002, -.0019, 30) - cyl((0, 0, -.03), (0, 0, .01), .0058, n=48)
shell = U(core, hexa, th)
L('plug_shell', 'Spark plug shell', 'ignition', [(shell.simplify(1.2e-5), 'steel')], PLUG, out=OUT['plug_shell'], via=[.170], thread=(.014, .00125, .0190), src='der', fits='plug_ground plug_insulator plug_packing plug_gasket', fn='Screws into the head and carries the return side of the spark. The hexagon is where the plug wrench grips.',
  note='Published: 16 mm hexagon and the torque (RM915E 18-5). Worked out from the plug type in the owner’s manual, Denso SK20R11: 14 mm thread, 19 mm reach. Collar, groove and rolled top by eye.')

GAP, TIP = .0011, -.0226                                                            # published gap; end of the center electrode
g0 = TIP - GAP
mid_, bend_ = g0 - .00065, .0031                                                      # middle of the strap's flat, radius of its bend
way = np.array([(.00515, -R14 + .0010), (.00515, mid_ + bend_)] + [(.00515 - bend_ + bend_ * math.cos(a), mid_ + bend_ - bend_ * math.sin(a)) for a in np.linspace(.15, math.pi / 2, 9)] + [(-.0015, mid_)])
tan_ = np.gradient(way, axis=0)
nor = np.column_stack([-tan_[:, 1], tan_[:, 0]]) / np.linalg.norm(tan_, axis=1)[:, None] * .00065
strap = ext([tuple(q) for q in np.vstack([way + nor, (way - nor)[::-1]])], -.0013, .0013, 'xz')
strap ^= ext(outline([(.0070, -.0013), (.0010, -.0013), (-.0015, -.0008), (-.0015, .0008), (.0010, .0013), (.0070, .0013)]), -.03, 0, 'xy')
strap += cyl((0, 0, g0 - .0003), (0, 0, g0 + .00005), .0005, n=24)
L('plug_ground', 'Ground electrode', 'ignition', [(strap, 'machined')], PLUG, out=OUT['plug_ground'], via=[.170], thread=(.014, .00125, .0190), src='der', fits='plug_shell', fn='The bent strap the spark jumps to. It is welded to the shell.', note='Published: the 1.1 mm gap to the center electrode (owner’s manual). Strap size and bend by eye.')

ins = turn([(.0012, -.0208), (.0021, -.0208), (.0025, -.0204), (.0031, -.0112), (.0033, -.0096), (.0047, -.0080), (.0049, -.0076), (.0049, .0001), (.0066, .0013), (.0068, .0018), (.0068, .0116), (.0064, .0122), (.0056, .0130), (.00535, .0138), (.00535, .0165),
            *[p for k in range(5) for p in ((.0054, .0170 + k * .0040), (.0057, .0179 + k * .0040), (.0057, .0187 + k * .0040), (.0054, .0196 + k * .0040), (.0050, .0202 + k * .0040))],
            (.0048, .0385), (.0048, .0412), (.0044, .0418), (.0021, .0418), (.0021, -.0060), (.00135, -.0070), (.0013, -.0200)], n=48)
L('plug_insulator', 'Insulator', 'ignition', [(ins, 'ceramic')], PLUG, out=OUT['plug_insulator'], via=[.170], fits='plug_shell plug_center plug_resistor plug_stud plug_packing plug_nut', fn='Alumina ceramic. It keeps the high voltage inside, and the ribs make the path along its surface longer. Its nose burns itself clean.', note='By eye, fitted to the published thread, reach and hexagon.')
cen = turn([(0, -.0216), (.00115, -.0216), (.00125, -.0211), (.00125, -.0069), (.0019, -.0058), (.0019, -.0046), (.0013, -.0042), (.0013, -.0030), (0, -.0030)], n=32)
L('plug_center', 'Center electrode', 'ignition', [(cen, 'machined'), (turn([(0, -.0217), (.0007, -.0217), (.00035, -.0220), (.00035, TIP), (0, TIP)][::-1], n=24), 'chrome'), (turn([(0, -.0031), (.0007, -.0031), (.0007, -.0024), (0, -.0024)], n=20), 'copper')], PLUG, out=OUT['plug_center'], via=[.170],
  fits='plug_insulator plug_resistor', fn='Nickel rod with a copper core that carries heat away, and a fine tip of hard iridium alloy where the spark starts.', note='That the tip is iridium comes from the plug type in the owner’s manual; the sizes are by eye.')
res = turn([(0, -.0018), (.00205, -.0018), (.00205, .0098), (0, .0098)], n=32)
glass = [turn([(0, a), (.0021, a), (.0021, b), (0, b)], n=32) for a, b in ((-.0040, -.0018), (.0098, .0118))]
L('plug_resistor', 'Resistor and glass seals', 'ignition', [(res, 'black'), (U(glass) - turn([(0, -.0046), (.00135, -.0046), (.00135, -.0024), (0, -.0024)], n=24) - turn([(0, .0110), (.0016, .0110), (.0016, .0130), (0, .0130)], n=24), 'copper')], PLUG, out=OUT['plug_resistor'], via=[.170], fits='plug_insulator plug_center plug_stud',
  fn='A carbon plug, about 5,000 ohms, that keeps the spark from causing radio noise. Copper and glass powder is melted at both ends so no gas gets past.', note='By eye. That the plug has a resistor comes from its type code.')
stud = U(turn([(0, .0111), (.0012, .0111), (.0015, .0114), (.0015, .0165), (.0019, .0175), (.0019, .0405), (.0019, .0418), (.0034, .0418), (.0034, .0424), (.0018, .0427), (0, .0427)], n=32), thread(.004, .0007, .0420, .0496, 18))
stud -= U([turn([(.00165, q), (.0030, q), (.0030, q + .0005), (.00165, q + .0005)], n=32) for q in np.arange(.0190, .0250, .0010)])
L('plug_stud', 'Terminal stud', 'ignition', [(stud, 'steel')], PLUG, out=OUT['plug_stud'], via=[.170], fits='plug_insulator plug_resistor plug_nut', fn='Steel rod that brings the high voltage down through the ceramic.', note='By eye.')
nut = turn([(.0010, .0425), (.0026, .0425), (.0032, .0431), (.0032, .0456), (.0025, .0463), (.0025, .0473), (.0032, .0481), (.0032, .0492), (.0026, TOP - .0002), (.0022, TOP), (.0010, TOP)], n=40) + turn([(0, .0498), (.0012, .0498), (.0012, TOP), (0, TOP)], n=20) - thread(.004, .0007, .0400, .0499, 18, inner=True)
L('plug_nut', 'Terminal nut', 'ignition', [(nut, 'machined')], PLUG, out=OUT['plug_nut'], via=[.170], fits='plug_stud coil_boot coil_spring', fn='Cap on top of the plug that the coil’s spring presses on.', note='By eye.')
pk = turn([(.0037, -.0091), (.0049, -.0081), (.0049, -.0077), (.0046, -.0080), (.0036, -.0088)], n=48)
L('plug_packing', 'Inner packing ring', 'ignition', [(pk, 'copper')], PLUG, out=OUT['plug_packing'], via=[.170], fits='plug_shell plug_insulator', fn='Seals the ceramic against the shell and passes the heat of the nose on to the head.', note='By eye.')
cg = turn([(.0073, -.0013), (.0076, -GK), (.0098, -GK), (.0102, -.0011), (.0102, -.0004), (.0098, 0), (.0076, 0), (.0073, -.0002), (.0073, -.0006), (.0088, -.0006), (.0090, -.00075), (.0088, -.0009), (.0073, -.0009)], n=56)
L('plug_gasket', 'Plug gasket', 'ignition', [(cg, 'machined')], PLUG, out=OUT['plug_gasket'], via=[.170], fits='plug_shell', fn='Folded steel ring that is crushed the first time the plug is tightened and seals the threads.', note='By eye, drawn as it looks once crushed.')

step('ignition', ['coil_connector'], 'Press the lock and pull the connector off each coil.', back='Push each connector on until its lock clicks.', src='RM915E 14-154')
step('ignition', ['coil_bolt'], 'Unscrew the bolt of each coil.', back='Fit one bolt per coil.', tool='10 mm socket', torque=(8, ''), src='RM915E 14-154')
step('ignition', ['coil_body', 'coil_seal', 'coil_spring', 'coil_boot'], 'Turn each coil a little to free its boot, then lift it straight out. The rubber boot, the contact spring and the seal slide off the coil.', back='Push each coil down until the boot seats on the plug.', care='A coil that has been dropped or knocked must be replaced.', src='RM915E 18-5')
step('ignition', ['plug_nut', 'plug_stud', 'plug_resistor', 'plug_center', 'plug_insulator', 'plug_packing', 'plug_shell', 'plug_ground', 'plug_gasket'], 'Unscrew the six spark plugs and lift them out of their wells. Each is shown here opened into the pieces it is made from.', back='Start each plug by hand, then tighten it.', tool='16 mm plug wrench', torque=(18, ''), care='Work on a cold engine. Keep the plug upright; a cracked insulator misfires.', src='RM915E 18-5')

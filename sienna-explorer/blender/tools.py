"""Shop tools, modelled at real scale. Each tool's working tip is at the origin, it points along -Z, and its handle or body runs up and out.
HOME says where it hangs: position, then rotation (degrees about X, Y, Z). Names of materials are shared with the van."""
from geo import *

BOARD = 5.2 - .034                      # face of the tool board on the +Y wall
T = {}


def tool(tid, name, use, geo, home, rot_=(0, 0, 0), kind='turn'):
    T[tid] = dict(id=tid, name=name, use=use, geo=geo, home=home, rot=rot_, kind=kind)


def grip(x0, x1, z, r=.015, y=0):
    """A rubber handle with finger grooves, along X."""
    n = 5
    g = cyl((x0, y, z), (x1, y, z), r, n=24)
    return g - U([rev([(r - .0016, -.0035), (r + .01, -.006), (r + .01, .006), (r - .0016, .0035)], (x0 + (x1 - x0) * (i + 1) / (n + 1), y, z), (1, 0, 0), 24) for i in range(n)])


SOCK = .034                             # sockets stand this tall; bodies start at their top
drive = cyl((0, 0, SOCK - .010), (0, 0, SOCK + .004), .0064, n=20)

# --- turning tools
head = U(M.batch_hull([cyl((0, 0, SOCK + .002), (0, 0, SOCK + .024), .0175, n=36), rbox((.030, 0, SOCK + .013), (.02, .014, .014), .004)]), cyl((0, 0, SOCK + .024), (0, 0, SOCK + .028), .013, .011, 28))
tool('ratchet', 'Ratchet, 3/8 in', 'Most nuts and bolts from 8 to 17 mm', [(U(head, drive, cyl((.03, 0, SOCK + .013), (.085, 0, SOCK + .013), .0062, n=18)), 'chrome'), (rbox((-.006, 0, SOCK + .029), (.016, .008, .005), .002), 'black'), (grip(.085, .205, SOCK + .013), 'red_plastic'), (cyl((.205, 0, SOCK + .013), (.211, 0, SOCK + .013), .0155, .012, 24), 'black')], (-1.00, BOARD, 2.42), (90, 90, 0))
brk = U(drive, M.batch_hull([rbox((0, 0, SOCK + .016), (.020, .020, .024), .005), rbox((.045, 0, SOCK + .016), (.02, .016, .018), .004)]), cyl((0, -.013, SOCK + .016), (0, .013, SOCK + .016), .008, n=20), cyl((.045, 0, SOCK + .016), (.46, 0, SOCK + .016), .0088, n=20))
tool('breaker', 'Breaker bar', 'Frees tight bolts before the ratchet takes over', [(brk, 'chrome'), (grip(.46, .60, SOCK + .016, .0165), 'black')], (-.80, BOARD, 2.60), (90, 90, 0))
tq = U(drive, head, cyl((.03, 0, SOCK + .013), (.31, 0, SOCK + .013), .0105, n=24))
tool('torque', 'Torque wrench', 'Final tightening. It clicks at the set value', [(tq, 'chrome'), (rbox((.17, 0, SOCK + .023), (.07, .010, .004), .0015), 'white'), (cyl((.31, 0, SOCK + .013), (.325, 0, SOCK + .013), .0150, n=28), 'yellow'), (grip(.325, .45, SOCK + .013, .0155), 'black')], (-.60, BOARD, 2.55), (90, 90, 0))


def spanner(af, L, both=True, slot=0):
    r = af * .98
    ring = lambda x: (cyl((x, 0, .001), (x, 0, .011), r, n=36) - cyl((x, 0, 0), (x, 0, .012), af * .58, n=6))
    bar = M.batch_hull([rbox((r * .9, 0, .006), (.006, .010, .006), .002), rbox((L - r, 0, .006), (.006, .013, .006), .002)])
    jaw = (cyl((L, 0, .002), (L, 0, .010), r * 1.10, n=36) - box((L + r * .75, r * .24, .006), (r * 1.9, af * 1.02, .02), rot('z', 15)))
    a = ring(0)
    if slot:
        a = a - box((-r, 0, .006), (r * 1.4, slot, .02))
    return U(a, bar, jaw)


tool('wrench', 'Combination wrench', 'Bolts a socket cannot reach', [(spanner(.014, .175), 'chrome')], (-.42, BOARD, 2.40), (90, 90, 0))
tool('line', 'Flare nut wrench', 'Brake, fuel and coolant line nuts. It grips five sides so soft nuts do not round off', [(spanner(.012, .165, slot=.009), 'chrome')], (-.28, BOARD, 2.40), (90, 90, 0))
im = U(cyl((0, 0, SOCK + .004), (0, 0, SOCK + .022), .016, .024, 32), rev([(0, 0), (.026, 0), (.031, .012), (.031, .062), (.029, .070), (0, .070)], (0, 0, SOCK + .022), (0, 0, 1), 40))
bod = U(rev([(0, 0), (.0335, 0), (.0345, .010), (.0345, .060), (.028, .074), (0, .076)], (0, 0, SOCK + .092), (0, 0, 1), 40), M.batch_hull([rbox((.030, 0, SOCK + .125), (.02, .032, .040), .010), rbox((.120, 0, SOCK + .112), (.02, .030, .038), .010)]))
tool('impact', 'Cordless impact gun', 'Wheel nuts and big suspension bolts', [(U(im, cyl((0, 0, SOCK - .010), (0, 0, SOCK + .006), .0064, n=20)), 'dark_steel'), (bod, 'red_plastic'), (U(rbox((.146, 0, SOCK + .112), (.040, .070, .098), .010), rbox((.050, 0, SOCK + .098), (.022, .012, .012), .004), rbox((.004, 0, SOCK + .170), (.03, .030, .006), .002)), 'black'), (rbox((.150, .0355, SOCK + .112), (.020, .003, .040), .001), 'white')], (.35, 4.74, .940 + .035), (90, 0, 20), 'impact')

# --- drivers and bits
hdl = lambda z0, z1, r: rev([(0, 0), (r * .72, 0), (r * .60, .010), (r, .024), (r, z1 - z0 - .012), (r * .7, z1 - z0), (0, z1 - z0)], (0, 0, z0), (0, 0, 1), 32) - U([cyl((r * 1.08 * math.cos(a), r * 1.08 * math.sin(a), z0 + .02), (r * 1.08 * math.cos(a), r * 1.08 * math.sin(a), z1 - .008), r * .22, n=10) for a in np.linspace(0, 2 * np.pi, 7)[:-1]])
tool('phillips', 'Phillips screwdriver', 'Trim, lamps and interior screws', [(U(cyl((0, 0, .006), (0, 0, .125), .0032, n=16), cyl((0, 0, 0), (0, 0, .008), .0010, .0032, 12)), 'chrome'), (hdl(.120, .225, .0155), 'red_plastic')], (-.10, BOARD - 0.018, 2.12), (0, 0, 0), 'spin')
tool('flat', 'Flat screwdriver', 'Clips and hose clamp screws', [(U(cyl((0, 0, .010), (0, 0, .135), .0034, n=16), M.batch_hull([rbox((0, 0, .001), (.0075, .0010, .002), .0004, 6), cyl((0, 0, .012), (0, 0, .014), .0034, n=16)])), 'chrome'), (hdl(.130, .235, .0155), 'yellow')], (.02, BOARD - 0.018, 2.12), (0, 0, 0), 'spin')
tool('hex', 'Hex and Torx bit driver', 'Socket-head and star-head bolts', [(U(cyl((0, 0, 0), (0, 0, .055), .0036, n=6), cyl((0, 0, .050), (0, 0, .085), .0095, n=28), cyl((0, 0, .080), (0, 0, .150), .0040, n=16)), 'chrome'), (hdl(.145, .245, .0165), 'blue')], (.14, BOARD - 0.018, 2.12), (0, 0, 0), 'spin')
tool('trim', 'Trim clip tool', 'Pops plastic clips without breaking them', [(U(M.batch_hull([rbox((-.0055, 0, .001), (.003, .002, .002), .0006, 6), rbox((-.006, 0, .030), (.006, .004, .004), .001, 6)]), M.batch_hull([rbox((.0055, 0, .001), (.003, .002, .002), .0006, 6), rbox((.006, 0, .030), (.006, .004, .004), .001, 6)]), M.batch_hull([rbox((0, 0, .032), (.018, .004, .006), .0015), rbox((0, .012, .075), (.010, .006, .006), .002)]), cyl((0, .012, .075), (0, .012, .135), .0045, n=16)), 'steel'), (hdl(.125, .225, .0145).translate((0, .012, 0)), 'black')], (.26, BOARD - 0.018, 2.12), (0, 0, 0), 'pry')
arm = lambda s: U(M.batch_hull([rbox((s * .004, 0, .002), (.006, .011, .004), .0015, 6), rbox((s * .010, 0, .040), (.013, .013, .010), .003)]), pipe([(s * .008, 0, .045), (-s * .012, 0, .060), (-s * .026, 0, .095), (-s * .030, 0, .185)], .0048, 12))
tool('pliers', 'Hose clamp pliers', 'Spring hose clamps', [(U(arm(1), arm(-1), cyl((0, -.010, .052), (0, .010, .052), .011, n=28)), 'steel'), (U([pipe([(s * .0265, 0, .098), (s * .0298, 0, .14), (s * .0305, 0, .192)], .0078, 14) for s in (-1, 1)]), 'blue')], (.42, BOARD - 0.018, 2.10), (0, 0, 0), 'squeeze')
snp = lambda s: U(cyl((s * .004, 0, 0), (s * .006, 0, .030), .0012, .0030, 12), pipe([(s * .006, 0, .030), (-s * .008, 0, .055), (-s * .022, 0, .085), (-s * .027, 0, .160)], .0042, 12))
tool('snapring', 'Snap ring pliers', 'Snap rings inside the transaxle and axles', [(U(snp(1), snp(-1), cyl((0, -.007, .044), (0, .007, .044), .008, n=24)), 'steel'), (U([pipe([(s * .0225, 0, .088), (s * .0262, 0, .12), (s * .0275, 0, .166)], .0072, 14) for s in (-1, 1)]), 'red_plastic')], (.56, BOARD - 0.018, 2.10), (0, 0, 0), 'squeeze')
pry = U(M.batch_hull([rbox((0, 0, .001), (.020, .0018, .002), .0006, 6), rbox((.0, 0, .050), (.012, .010, .010), .003)]), cyl((0, 0, .045), (0, 0, .32), .0062, n=18))
tool('prybar', 'Pry bar', 'Levers mounts, axles and glued trim apart', [(pry, 'dark_steel'), (hdl(.30, .42, .0165), 'black')], (.70, BOARD - 0.018, 2.05), (0, 0, 0), 'pry')
ham = U(cyl((0, 0, 0), (0, 0, .030), .0155, .0145, 32), cyl((0, 0, .028), (0, 0, .070), .0110, n=28), ball((0, 0, .076), .0135, 14))
tool('hammer', 'Ball-peen hammer', 'Shocks drums, joints and pins loose', [(ham, 'steel'), (pipe([(-.012, 0, .048), (.14, 0, .048), (.31, 0, .048)], [.0085, .0100, .0135], 18, 6), 'filter')], (.84, BOARD, 2.62), (90, 90, 0), 'strike')

# --- special sockets on an extension
ext_ = lambda z: U(cyl((0, 0, z), (0, 0, z + .16), .0055, n=18), head.translate((0, 0, z + .13)), cyl((.03, 0, z + .13 + SOCK + .013), (.085, 0, z + .13 + SOCK + .013), .0062, n=18))
hnd = lambda z: grip(.085, .205, z + .13 + SOCK + .013)
tool('plug', 'Spark plug socket and extension', 'Reaches plugs down their deep wells', [(U(cyl((0, 0, 0), (0, 0, .064), .0105, n=28) - cyl((0, 0, -.001), (0, 0, .040), .0082, n=6), ext_(.060)), 'chrome'), (hnd(.060), 'red_plastic')], (1.02, BOARD - 0.02, 2.05), (0, 0, 0))
tool('o2', 'Slotted oxygen sensor socket', 'Slot lets the sensor wire pass', [(U(cyl((0, 0, 0), (0, 0, .070), .0145, n=28) - cyl((0, 0, -.001), (0, 0, .060), .0118, n=28) - box((-.015, 0, .028), (.03, .008, .060)), ext_(.066)), 'chrome'), (hnd(.066), 'black')], (1.30, BOARD - 0.02, 2.05), (0, 0, 0))
cap = rev([(0, .034), (.024, .034), (.0365, .026), (.0385, .0), (.0355, .0), (.0335, .023), (.022, .030), (0, .030)], (0, 0, 0), (0, 0, 1), 15)
tool('filter', 'Oil filter cap wrench', 'Grips the fluted end of the oil filter', [(U(cap, ext_(.030)), 'dark_steel'), (hnd(.030), 'blue')], (1.58, BOARD - 0.04, 2.05), (0, 0, 0))

# --- pullers and presses
a3 = np.linspace(0, 2 * np.pi, 4)[:-1]
pul = U(cyl((0, 0, .055), (0, 0, .075), .024, n=30), cyl((0, 0, -.002), (0, 0, .150), .0085, n=20), cyl((0, 0, .150), (0, 0, .165), .0125, n=6), [M.batch_hull([rbox((.018 * math.cos(a), .018 * math.sin(a), .065), (.014, .014, .014), .003), rbox((.062 * math.cos(a), .062 * math.sin(a), .065), (.014, .014, .014), .003)]) for a in a3], [cyl((.060 * math.cos(a), .060 * math.sin(a), -.004), (.060 * math.cos(a), .060 * math.sin(a), .078), .0055, n=16) for a in a3])
tool('puller', 'Pulley puller', 'Draws the crank pulley, hubs and gears off their shafts', [(pul, 'dark_steel')], (1.86, BOARD - 0.066, 2.12), (0, 0, 0))
frk = lambda s: M.batch_hull([rbox((s * .013, 0, .001), (.006, .003, .002), .001, 6), rbox((s * .014, 0, .055), (.010, .020, .008), .002)])
tool('fork', 'Ball joint fork', 'Splits tie rod ends and ball joints', [(U(frk(1), frk(-1), M.batch_hull([rbox((0, 0, .060), (.040, .020, .012), .004), rbox((0, 0, .090), (.018, .018, .010), .004)]), cyl((0, 0, .085), (0, 0, .30), .0085, n=20), cyl((0, 0, .29), (0, 0, .305), .0115, n=24)), 'dark_steel')], (2.02, BOARD - 0.018, 2.05), (0, 0, 0), 'strike')
hook = lambda z: M.batch_hull([rbox((.0, 0, z), (.030, .034, .016), .004), rbox((.040, 0, z - .004), (.014, .040, .012), .004)])
tool('spring', 'Coil spring compressor', 'Holds the spring squeezed. Never undo a strut top nut without it', [(U(cyl((0, 0, -.02), (0, 0, .27), .0075, n=20), cyl((0, 0, .265), (0, 0, .285), .0130, n=6)), 'steel'), (U(hook(.012), hook(.225)), 'red_plastic')], (2.20, BOARD - 0.022, 2.05), (0, 0, 0))
cup = lambda x: rev([(0, .018), (.018, .018), (.055, .004), (.060, 0), (.052, .0), (.015, .010), (0, .010)], (x, 0, 0), (0, 0, 1), 40)
tool('glass', 'Glass suction cups', 'Lifts bonded glass after the urethane is cut', [(U(cup(-.10), cup(.10)), 'rubber'), (U(rbox((0, 0, .070), (.20, .026, .022), .010), [cyl((x, 0, .014), (x, 0, .070), .013, n=24) for x in (-.10, .10)]), 'blue')], (2.48, BOARD, 1.62), (90, 0, 0), 'pull')
gr = U(cyl((0, 0, .055), (0, 0, .075), .020, n=28), M.batch_hull([rbox((.02, 0, .088), (.05, .052, .040), .012), rbox((.10, 0, .088), (.05, .050, .040), .014)]))
tool('cutter', 'Cut-off grinder', 'Welded panels. The body shell is spot-welded together, so nothing unbolts it', [(cyl((-.012, 0, .001), (-.012, 0, .003), .052, n=48).rotate((0, 0, 0)), 'rust'), (U(gr, cyl((-.012, 0, .003), (-.012, 0, .055), .010, n=20)), 'yellow'), (U(rbox((.21, 0, .088), (.20, .046, .038), .016), M.batch_hull([rbox((-.03, 0, .020), (.03, .10, .003), .001), rbox((.03, 0, .020), (.03, .08, .003), .001)])), 'black')], (1.30, 4.72, .942), (0, 0, 25), 'cut')

# --- things on wheels
wheel = lambda x, y, r=.05: U(cyl((x, y - .016, r), (x, y + .016, r), r, n=24))
cr = U(rbox((.10, .36, .115), (1.46, .075, .075), .008), rbox((.10, -.36, .115), (1.46, .075, .075), .008), rbox((.78, 0, .115), (.09, .80, .085), .008), rbox((.78, 0, .86), (.10, .10, 1.42), .010), M.batch_hull([rbox((.78, 0, 1.60), (.13, .11, .09), .01), rbox((-.10, 0, 1.94), (.08, .085, .08), .01)]), rbox((-.20, 0, 1.978), (.40, .062, .062), .008), M.batch_hull([rbox((.62, 0, .16), (.05, .05, .03), .006), rbox((.75, 0, .72), (.04, .05, .06), .006)]))
tool('crane', 'Engine crane', 'Lifts the bare engine block', [(cr, 'red_plastic'), (U(cyl((.70, 0, .72), (.50, 0, 1.24), .034, n=24), cyl((.50, 0, 1.24), (.40, 0, 1.70), .018, n=20), [cyl((-.36, 0, 1.94 - .042 * i), (-.36, 0, 1.905 - .042 * i), .010, .006, 10) for i in range(9)], pipe([(-.36, 0, 1.56), (-.33, 0, 1.52), (-.36, 0, 1.475), (-.395, 0, 1.51)], .011, 12)), 'steel'), (U([wheel(x, y) for x in (-.58, .78) for y in (-.36, .36)]), 'black')], (-3.70, 4.10, 0), (0, 0, 0), 'heavy')
tj = U(rbox((0, 0, .09), (.62, .42, .06), .012), cyl((0, 0, .10), (0, 0, .56), .055, n=32), rbox((0, 0, .600), (.34, .30, .022), .008), [rbox((x, y, .63), (.03, .03, .06), .006) for x in (-.15, .15) for y in (-.13, .13)])
tool('tjack', 'Transmission jack', 'Carries the engine on its front frame, the transaxle or the fuel tank', [(tj, 'l_blue'), (U(cyl((0, 0, .55), (0, 0, .595), .036, n=28), pipe([(.28, 0, .12), (.36, 0, .40), (.40, 0, .88)], .013, 14)), 'chrome'), (U([wheel(x, y, .045) for x in (-.25, .25) for y in (-.19, .19)]), 'black')], (-4.70, 3.55, 0), (0, 0, 15), 'heavy')
dp = U(rev([(.0, .66), (.05, .66), (.235, .76), (.245, .76), (.245, .748), (.06, .645), (0, .645)], n=48), cyl((0, 0, .36), (0, 0, .66), .024, n=24), rbox((0, 0, .20), (.40, .40, .34), .05))
tool('drain', 'Oil and coolant drain tank', 'Catches fluids before a line or pan comes off', [(dp, 'black'), (rbox((-.203, 0, .22), (.006, .14, .18), .002), 'yellow'), (U([wheel(x, y, .035) for x in (-.16, .16) for y in (-.17, .17)]), 'rubber')], (-2.55, 4.35, 0), (0, 0, 0), 'drain')
ac = U(rbox((0, 0, .56), (.50, .54, .90), .03), M.batch_hull([rbox((-.02, 0, 1.03), (.42, .50, .04), .02), rbox((.10, 0, 1.14), (.16, .46, .04), .02)]))
tool('acm', 'Refrigerant recovery machine', 'Captures A/C refrigerant. Venting it is illegal in the United States', [(ac, 'l_blue'), (rbox((-.06, 0, 1.085), (.13, .26, .012), .004, R=rot('y', -28)), 'screen'), (U([cyl((-.245, y, .82), (-.262, y, .82), .045, n=32) for y in (-.12, .12)]), 'white'), (U(pipe([(-.25, .20, .70), (-.36, .24, .50), (-.33, .20, .25), (-.27, .10, .40)], .008, 10), [wheel(x, y, .055) for x in (-.18, .18) for y in (-.25, .25)]), 'black'), (pipe([(-.25, -.20, .70), (-.37, -.24, .48), (-.33, -.18, .22), (-.27, -.08, .38)], .008, 10), 'red_plastic')], (-5.0, 4.45, 0), (0, 0, -20), 'drain')

# --- fasteners, drawn at 10 mm across the flats and scaled to size; seat at z = 0, head up
FX = {
    'fx_hex': [(U(cyl((0, 0, 0), (0, 0, .0016), .0086, .0080, 24), cyl((0, 0, .0012), (0, 0, .0072), .00577, n=6), cyl((0, 0, -.018), (0, 0, .001), .0030, n=12)), 'steel')],
    'fx_nut': [(U(cyl((0, 0, 0), (0, 0, .0016), .0086, .0080, 24), cyl((0, 0, .0012), (0, 0, .0082), .00577, n=6) - cyl((0, 0, .004), (0, 0, .01), .0030, n=12), cyl((0, 0, .003), (0, 0, .0070), .0026, n=12)), 'steel')],
    'fx_lug': [(U(cyl((0, 0, -.004), (0, 0, .002), .0040, .0058, 24), cyl((0, 0, .001), (0, 0, .0095), .00577, n=6), ball((0, 0, .0085), .0046, 14)), 'chrome')],
    'fx_screw': [(U(rev([(0, .0032), (.0025, .0029), (.0046, .0012), (.0048, 0), (0, 0)], n=20) - box((0, 0, .003), (.0052, .0011, .003)) - box((0, 0, .003), (.0011, .0052, .003)), cyl((0, 0, -.014), (0, 0, .0005), .0021, .0021, 10)), 'dark_steel')],
    'fx_clip': [(U(rev([(0, .0022), (.0030, .0022), (.0085, .0008), (.0088, 0), (0, 0)], n=24), cyl((0, 0, -.010), (0, 0, .0004), .0032, .0032, 8)), 'black')],
    'fx_clamp': [(U(rbox((0, 0, .0030), (.011, .016, .006), .001, 6), cyl((-.008, 0, .0048), (.012, 0, .0048), .0032, n=14)), 'steel')],
    'fx_flare': [(U(cyl((0, 0, .000), (0, 0, .012), .00577, n=6), cyl((0, 0, .010), (0, 0, .020), .0026, n=12)), 'brass')],
    'fx_plug': [(U(rbox((0, 0, .004), (.014, .010, .012), .002), rbox((0, .0055, .006), (.005, .002, .006), .0006, 6)), 'plastic')],
    'fx_weld': [(cyl((0, 0, -.0002), (0, 0, .0006), .0048, .0040, 20), 'dark_steel')],
    'socket': [(cyl((0, 0, -.004), (0, 0, SOCK), .0082, .0078, 28) - cyl((0, 0, -.005), (0, 0, .012), .0060, n=6), 'chrome')],
}

# --- two steel tables for parts that come off
TABLES = [(6.55, -2.45), (6.55, .10)]
TABLE = (.95, 2.10, .86)                # x size, y size, height
tb = U(rbox((0, 0, TABLE[2] - .02), (TABLE[0], TABLE[1], .04), .008), rbox((0, 0, .22), (TABLE[0] - .10, TABLE[1] - .10, .025), .006), [rbox((x, y, .43), (.045, .045, .80), .004) for x in (-.43, .43) for y in (-1.0, 1.0)])


def tables():
    return [('l_steel', U([tb.translate((x, y, .02)) for x, y in TABLES])), ('l_dark', U([cyl((x + a, y + b, 0), (x + a, y + b, .035), .035, n=16) for x, y in TABLES for a in (-.43, .43) for b in (-1.0, 1.0)]))]


if __name__ == '__main__':
    for k, t in T.items():
        n = sum(m.num_tri() for m, _ in t['geo'])
        bb = np.array(U([m for m, _ in t['geo']]).bounding_box())
        print(f"{k:9s} {n:6d} tris  {(bb[3:] - bb[:3]).round(3)}  z0 {bb[2]:.4f}")
    print(sum(m.num_tri() for t in T.values() for m, _ in t['geo']))

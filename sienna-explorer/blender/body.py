from registry import *
from hardware import *
from cast import *
from front import FB, RB_, SHAFT, TOE
from interior import hull, lite, neck
import skin
from skin import band, level, R_ARCH, WHEELBASE

G = .0024          # half a shut line
SIDE_Y = (.30, 1.10)
def soft(pts, cap=.05, n=3):
    """Round a traced outline: tight corners keep a small radius, shallow bends turn into smooth curves."""
    p = np.array(pts, float)
    q = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        sharp = np.dot(u, v) / (lu * lv) > -.75
        m = min(cap if sharp else 9, .45 * min(lu, lv))
        q += [b + u / lu * m, b + v / lv * m] if not sharp else [b + u / lu * m, b, b + v / lv * m]
    p = np.array(q)
    for _ in range(n):
        r = np.roll(p, -1, 0)
        p = np.stack([p * .75 + r * .25, p * .25 + r * .75], 1).reshape(-1, 2)
    return [tuple(x) for x in p]


side = lambda pts, r=.03, d=0.: ext(off(outline(pts, r), d) if d else outline(pts, r), *SIDE_Y, 'xz')
frontv = lambda pts, a, b, r=.01, d=0.: ext(off(outline(pts, r), d) if d else outline(pts, r), a, b, 'yz')
topv = lambda pts, a, b, r=.02, d=0.: ext(off(outline(pts, r), d) if d else outline(pts, r), a, b, 'xy')
sym = lambda half: half + [(-y, z) for y, z in half[::-1]]
symx = lambda half: half + [(x, -y) for x, y in half[::-1]]

# ---- shut lines, traced from the owner's reference photo (see data/reference_trace.json) ------------------------
B_CUT = [(1.480, 1.600), (1.504, 1.437), (1.548, 1.207), (1.598, .977), (1.629, .797), (1.622, .619), (1.569, .370), (1.556, .326)]
DOOR_F = [(.488, .326), (.436, .42), (.397, .56), (.390, .70), (.397, .82), (.418, .94), (.442, 1.048), (.520, 1.225), (.640, 1.335),
          (.780, 1.430), (.98, 1.540), (1.16, 1.588)] + B_CUT
DLO_F = [(.476, 1.092), (.571, 1.236), (.680, 1.316), (.788, 1.389), (1.016, 1.512), (1.211, 1.546), (1.418, 1.560), (1.453, 1.438), (1.495, 1.208), (1.480, 1.108), (.905, 1.084)]
WIN_F = soft([(.690, 1.090), (.690, 1.322), (.80, 1.394), (1.016, 1.512), (1.211, 1.548), (1.418, 1.560), (1.453, 1.438), (1.495, 1.208), (1.480, 1.108), (.905, 1.086)], .035)
SAIL_F = [(.476, 1.092), (.571, 1.236), (.678, 1.312), (.678, 1.090)]
DOOR_S = [(x + .0070, z) for x, z in B_CUT[::-1]] + [(1.94, 1.616), (2.537, 1.608), (2.597, 1.413), (2.658, 1.259), (2.692, 1.120), (2.712, .96), (2.706, .80), (2.668, .70), (2.600, .615), (2.530, .50), (2.480, .40), (2.455, .326)]
WIN_S = [(1.617, 1.582), (1.673, 1.384), (1.740, 1.169), (1.845, 1.108), (2.228, 1.121), (2.678, 1.149), (2.648, 1.259), (2.587, 1.413), (2.522, 1.584), (1.941, 1.594)]
WIN_S = soft(WIN_S, .05)
WIN_Q = [(2.543, 1.584), (2.608, 1.413), (2.669, 1.259), (2.699, 1.150), (3.104, 1.171), (3.404, 1.197), (3.442, 1.231), (3.369, 1.362), (3.242, 1.521), (3.145, 1.557)]
WIN_Q = soft(WIN_Q, .05)
TAN_LINE = [(-1.3, .588), (-.88, .592), (-.65, .614), (-.31, .628), (.37, .594), (1.06, .598), (1.57, .612), (2.11, .620), (2.61, .630), (3.19, .670), (3.65, .662), (4.4, .662)]
SILL_Z = .324
HOOD = symx([(-1.0, 0), (-.985, .30), (-.94, .43), (-.835, .480), (-.66, .600), (-.48, .688), (-.07, .730), (.10, .738), (.222, .706), (.180, .60), (.142, .35), (.126, 0)])
HOOD_Z = .779
COWL = symx([(.129, 0), (.145, .35), (.183, .60), (.224, .704), (.345, .715), (.300, .60), (.245, .35), (.215, 0)])
WSHIELD = sym(skin.WS_HALF)
HATCH = sym([(0, .692), (.636, .692), (.650, .80), (.645, 1.05), (.622, 1.25), (.585, 1.45), (.545, 1.560), (.30, 1.598), (0, 1.604)])
WIN_H = sym([(0, 1.112), (.572, 1.124), (.555, 1.28), (.518, 1.42), (.478, 1.490), (0, 1.512)])
HEADL = [(.497, .655), (.548, .786), (.62, .808), (.711, .825), (.86, .836), (.99, .842), (.99, .690), (.80, .672)]
TAILL = [(.657, .915), (.660, 1.105), (.80, 1.112), (.95, 1.095), (.95, .925)]
GRILLE = sym([(0, .624), (.372, .624), (.430, .770), (0, .770)])
INTAKE = sym([(0, .300), (.530, .306), (.556, .345), (.548, .386), (0, .382)])
FOG = [(.592, .322), (.606, .392), (.735, .400), (.760, .372), (.735, .330)]
FX, RX = (-1.3, .0), (3.30, 4.2)

wheel_cut = U([cyl((x, -1.2, .334), (x, -.55, .334), R_ARCH, n=72) for x in (0, WHEELBASE)] +
              [cyl((x, .55, .334), (x, 1.2, .334), R_ARCH, n=72) for x in (0, WHEELBASE)])
right = box((1.5, 1.0, .9), (7, 2, 3))
wide = lambda pts: ext(pts, -1.3, 1.3, 'xz')
below = wide(TAN_LINE + [(4.4, 0), (-1.3, 0)])                                 # everything under the two-tone line
above = wide(TAN_LINE + [(4.4, 2.2), (-1.3, 2.2)])
sill = box((1.5, 0, SILL_Z - .2), (7, 3, .4))
bumper_f_zone = (below ^ box((-.86, 0, .4), (1.10, 3, 1))) - wheel_cut
bumper_r_zone = (below ^ box((3.66, 0, .4), (.90, 3, 1))) - wheel_cut

paint = band(0, .016)
both = lambda m: U(m, mirror(m))
slim = lambda m, n: lite(m.simplify(.0002), n)                # fewer triangles for stamped and molded parts


def stamp(c, s, e, k=0):
    """Pressed bead: a block whose faces across axis k are drawn in by e all round."""
    a = np.arange(3) == k
    return hull(box(c, np.array(s) - 2 * e * a), box(c, np.array(s) - 2 * e * ~a))
door_zone = both(U(side(DOOR_F, .03, G * 2), side(DOOR_S, .03, G * 2)))
hood_zone = topv(HOOD, HOOD_Z - G, 1.3, .02, G * 2) - frontv(sym([(0, 1.3), (1.2, 1.3), (1.2, HOOD_Z), (0, HOOD_Z)]), .4, 1.0)
cowl_zone = topv(COWL, .95, 1.4, .01, 0)
ws_zone = frontv(WSHIELD, .10, 1.45, .03, .004)
hatch_zone = frontv(HATCH, *RX, .03, G * 2)
grille_zone, head_zone = frontv(GRILLE, *FX, .010), frontv(HEADL, -1.3, -.42, .018) ^ ext([(-1.3, .5), (-1.3, 1), (-.452, 1), (-.462, .842), (-.478, .782), (-.518, .728), (-.590, .692), (-.70, .672), (-.80, .5)], .2, 1.2, 'xz', .02)
tail_zone = frontv(TAILL, 3.30, 4.2, .014) ^ ext([(3.400, .85), (3.445, .945), (3.545, 1.075), (3.62, 1.2), (4.3, 1.2), (4.3, .85)], .2, 1.2, 'xz', .010)

# ---- hinged and bolted panels -----------------------------------------------------------------------------------
hood = paint ^ topv(HOOD, HOOD_Z, 1.3, .02)
hood_in = (band(.019, .034) ^ topv(HOOD, HOOD_Z + .01, 1.3, .02, -.05)) - U([topv([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .7, 1.3, .03)
          for x0, x1 in ((-.70, -.42), (-.36, -.06)) for y0, y1 in ((-.56, -.22), (-.17, .17), (.22, .56))])
P('hood', 'Hood', 'Body', [(hood, 'paint'), (hood_in, 'paint_in')], ex=(-.55, 0, 1.75), hinge='hood', pivot=(.19, 0, 1.03),
  src='der', note='Sized to the published length, width and height, then fitted to the owner’s reference photo.', fn='Covers the engine bay. Hinged at the windshield end; the inner frame stops it from fluttering.')
hf = ext(outline([(.128, .701), (.240, .701), (.240, .727), (.232, .734), (.136, .734), (.128, .727)], .003), .967, .970, 'xy') + ext(outline([(.150, .967), (.226, .967), (.222, .975), (.206, .994), (.194, 1.000), (.182, .997), (.172, .984)], .003), .6985, .7015, 'xz') - U([cyl((x, .7195, .95), (x, .7195, .98), .0036, n=12) for x in (.1475, .2265)])
ha = ext(outline([(.082, .9965), (.146, .9965), (.170, .979), (.185, .9755), (.197, .978), (.201, .987), (.195, .9955), (.182, .998), (.160, 1.000), (.146, 1.001), (.082, 1.001)], .002), .6945, .6970, 'xz') - cyl((.163, .6, .9893), (.163, .8, .9893), .0036, n=14)
ha += ext(outline([(.082, .6945), (.146, .6945), (.146, .706), (.139, .7125), (.089, .7125), (.082, .706)], .003), .9985, 1.001, 'xy') - U([cyl((x, .7045, .98), (x, .7045, 1.02), .0036, n=12) for x in (.096, .132)])
pin_ = U(turn([(0, 0), (.0085, 0), (.0085, .0015), (.0070, .0040), (0, .0045)], (.190, .6945, .986), (0, -1, 0), 18), cyl((.190, .694, .986), (.190, .7035, .986), .0055, n=16), turn([(0, 0), (.0075, 0), (.0070, .0025), (0, .0030)], (.190, .7015, .986), (0, 1, 0), 18), turn([(0, 0), (.0100, 0), (.0100, .0016), (0, .0016)], (.190, .6970, .986), (0, 1, 0), 18))
P('hood_hinges', 'Hood hinges', 'Body', [(both(slim(U(hf, ha), 480)), 'primer'), (both(slim(pin_, 200)), 'steel')],
  ex=(-.35, 0, 1.5), fn='Two steel arms that let the hood swing up toward the windshield.', note='Shape is estimated.', seats={0: [(x, s * .7195, .970) for s in (-1, 1) for x in (.1475, .2265)]})
LX = -.7785                                                      # front face of the latch plate
yz = lambda pts, a, b, r=.002: ext(outline(pts, r), LX - b, LX - a, 'yz')
lp = yz([(-.053, .7005), (.053, .7005), (.053, .733), (.046, .769), (.015, .769), (.009, .742), (-.009, .742), (-.015, .769), (-.046, .769), (-.053, .733)], -.0022, 0, .003) + rbox((LX - .004, 0, .7015), (.012, .070, .0024), .001, 6)
lp += yz([(-.028, .744), (-.014, .744), (-.010, .7365), (.010, .7365), (.014, .744), (.028, .744), (.028, .712), (-.028, .712)], .0092, .0112, .003) + U([rbox((LX - .005, y, .7155), (.0125, .005, .006), .001, 6) for y in (-.0225, .0225)])
claw = yz([(.006, .722), (.021, .722), (.027, .731), (.027, .744), (.020, .752), (.004, .756), (-.010, .753), (-.013, .748), (-.004, .746), (.007, .744), (.010, .740), (.006, .737), (-.010, .7355), (-.011, .731), (-.002, .728)], .0030, .0064, .0015)
pawl = yz([(-.027, .720), (-.016, .718), (-.012, .727), (-.013, .7345), (-.020, .738), (-.030, .733), (-.046, .729), (-.047, .723)], .0030, .0062, .0015)
catch = U(yz([(.028, .728), (.040, .728), (.041, .748), (.030, .768), (.004, .768), (.004, .7645), (.026, .7635), (.030, .748)], .0026, .0050, .0012), rbox((LX - .0105, .0345, .745), (.017, .010, .0030), .0012, 6), rbox((LX - .0185, .0345, .7435), (.0040, .018, .010), .0016, 6))
riv = U([turn([(0, 0), (.0058, 0), (.0052, .0022), (0, .0028)], (LX - z, y, w), (-1, 0, 0), 16) + cyl((LX, y, w), (LX - z, y, w), .0040, n=12) for y, w, z in ((.0165, .7315, .0112), (-.0205, .7270, .0112), (.0345, .7330, .0050))])
lspr = U(coil((LX - .0046, -.040, .7215), (LX - .0046, .002, .7060), .0034, .0008, 7, 4, 8), cyl((LX - .0046, .001, .7060), (LX - .0046, .012, .7030), .0008, n=6), cyl((LX - .0046, -.040, .7215), (LX - .0046, -.043, .7255), .0008, n=6))
lcab = U(cyl((LX - .0046, -.041, .7262), (LX - .0046, -.056, .7262), .0010, n=6), cyl((LX - .0046, -.049, .7262), (LX - .0046, -.0535, .7262), .0045, n=14), pipe([(LX - .0046, -.052, .7262), (LX - .0050, -.066, .7262), (LX - .0030, -.080, .721), (LX + .0020, -.090, .712)], .0034, 8, 3))
ltab = rbox((LX - .0040, -.0510, .7262), (.0095, .0024, .012), .001, 6)
P('hood_latch', 'Hood latch', 'Body', [(slim(U(lp, ltab), 520), 'dark_steel'), (slim(claw, 260), 'steel'), (slim(pawl, 200), 'steel'), (slim(catch, 260), 'steel'), (U(slim(riv, 300), lspr), 'steel'), (lcab, 'black')],
  ex=(-1.15, 0, .55), fn='Primary latch plus safety catch, released by a cable from the driver footwell.', note='Shape is estimated. The cable is shown as a short length.', seats={0: [(LX, -.0420, .7505), (LX, .0450, .7175), (LX, -.0420, .7095)]})
rod = U(pipe([(-.600, .470, .7925), (-.600, .470, .806), (-.6025, .4675, .812), (-.655, .420, .812), (-.715, .34, .806), (-.7165, .05, .806), (-.7150, -.205, .806), (-.7125, -.2190, .806), (-.7030, -.2215, .806)], .0045, 10, 4), turn([(0, 0), (.0072, 0), (.0072, .0016), (0, .0016)], (-.600, .470, .8020), (0, 0, 1), 14))
grom = turn([(0, 0), (.0100, 0), (.0110, .002), (.0100, .0055), (.0070, .0085), (0, .0085)], (-.600, .470, .7910), (0, 0, 1), 20)
clip = rbox((-.7165, -.120, .8015), (.0170, .018, .0175), .003, 6) - box((-.7165, -.120, .8105), (.0062, .03, .010))
P('hood_prop', 'Hood support rod', 'Body', [(slim(rod, 460), 'steel'), (slim(U(grom, clip), 220), 'black')],
  ex=(-1.0, 0, .95), pivot=(-.600, .470, .812), tag='prop', src='pho', fn='Holds the hood open during service.', note='The photo shows the rod rising from this corner. Where it clips when stowed is assumed.', seats={0: [(-.7165, -.120, .8102)]})

cover_f = ((band(-.006, .012) ^ bumper_f_zone) - ext(off(skin.level(0).slice(.30), -.10), 0, .32, 'xy') - frontv(INTAKE, *FX, .015) - both(frontv(FOG, *FX, .015)))
grid = U([box((-.9, 0, z), (1, 2, .008)) for z in (.322, .345, .366)], [box((-.9, y, .345), (1, .010, .2)) for y in np.linspace(-.48, .48, 9)])
plate_f = rbox((-.9506, 0, .458), (.012, .320, .092), .003)                            # flat pad for the plate; its face ends the van's published length of 4,930
P('bumper_f', 'Front bumper cover', 'Body', [(cover_f, 'tan'), (band(.014, .024) ^ frontv(INTAKE, *FX, .015, .01) ^ grid, 'black'), (plate_f, 'tan')],
  ex=(-1.35, 0, 0), src='der', fn='Flexible outer skin. It shapes the airflow; the metal bar behind it takes the load.', note='Overall length matches the published figure; shape and color follow the owner’s reference photo.')
def beam(front, back, z0, z1, wall=.0026):
    """Rolled bumper beam: two closed cells with a groove along the face, open ends, height drawn in where it meets the body. front and back are (x, y) lines, y rising."""
    e = math.copysign(1, front[2][0] - back[2][0])
    zm, h = (z0 + z1) / 2, z1 - z0
    mv = lambda p, d: [(x + e * d, y * k) for (x, y), k in zip(p, (1.02, 1, 1, 1, 1.02))]
    loop = lambda f, b, a, c: ext(f + b[::-1], a, c, 'xy')
    waist = lambda t: ext([(-.7, zm - h * .30 + t), (-.47, zm - h * .30 + t), (-.43, z0 + t), (.43, z0 + t), (.47, zm - h * .30 + t), (.7, zm - h * .30 + t), (.7, zm + h * .30 - t), (.47, zm + h * .30 - t), (.43, z1 - t), (-.43, z1 - t), (-.47, zm + h * .30 - t), (-.7, zm + h * .30 - t)], -2, 5, 'yz')
    m = ext(outline(front + back[::-1]), z0, z1, 'xy') ^ waist(0)
    cell = U([loop(mv(front, -wall), mv(back, wall), *q) for q in ((z0, zm - h * .085 - wall), (zm + h * .085 + wall, z1))]) ^ waist(wall)
    return m - cell - loop(mv(front, .02), mv(front, -.011), zm - h * .085, zm + h * .085)


def foot_(x, e, y, z, w, h):
    """Plate that bolts the beam to a frame rail, facing e along x, with its three seats."""
    pts = [(y - .017, z + h / 2 - .0085), (y + .017, z + h / 2 - .0085), (y, z - h / 2 + .0085)]
    return box((x - e * .002, y, z), (.004, w, h)) - U([cyl((x - .01, *q), (x + .01, *q), .0036, n=12) for q in pts], [cyl((x - .01, y + d, z), (x + .01, y + d, z), .006, n=16) for d in (-.012, .012)]), [(x, *q) for q in pts]


fbar = beam([(-.80, -.60), (-.855, -.35), (-.868, 0), (-.855, .35), (-.80, .60)], [(-.76, -.60), (-.81, -.35), (-.823, 0), (-.81, .35), (-.76, .60)], .455, .555)
fft, fsp = foot_(-.7740, -1, .505, .505, .072, .104)
fft += U([ext([(-.773, y - .0015), (-.773, y + .0015), (x, y + .0015), (x, y - .0015)], .480, .530, 'xy') for y, x in ((.474, -.789), (.500, -.784))])
P('bumper_f_bar', 'Front bumper reinforcement', 'Body', [(slim(fbar + both(fft), 1000), 'steel')],
  ex=(-1.12, 0, 0), fn='Steel beam that spreads a front impact into the two frame rails.', note='Section and brackets are estimated.', seats={0: fsp + [(x, -y, z) for x, y, z in fsp]})
slots = U([frontv(sym([(0, z - t), (w, z - t), (w + .012, z + t), (0, z + t)]), *FX, .006) for z, w, t in ((.643, .352, .0125), (.699, .378, .013), (.7545, .404, .009))])
surround = (paint ^ ext([(-1.2, .55), (-1.2, HOOD_Z - .001), (-.60, HOOD_Z - .001), (-.72, .55)], -1, 1, 'xz') ^ above) - both(head_zone) - slots - hood_zone
surround = U([c for c in surround.decompose() if c.volume() > 2e-5])


def oval(cy, cz, a, b_, t, n=48):
    e = lambda k: outline([(cy + (a - k) * math.cos(q), cz + (b_ - k * .8) * math.sin(q)) for q in np.linspace(0, 2 * np.pi, n + 1)[:-1]])
    return e(0) - e(t)


EZ = .704
emb = oval(0, EZ, .058, .038, .0085) + oval(0, EZ + .0085, .040, .0165, .0065) + oval(0, EZ - .001, .0165, .033, .0065)
ex0 = skin.front_x(0, EZ)
emblem = ext(emb, ex0 - .004, ex0 + .006, 'yz')
P('grille', 'Grille and front panel', 'Body', [(surround, 'paint'), (band(.018, .030) ^ frontv(GRILLE, *FX, .012), 'black'), (emblem, 'chrome')],
  ex=(-1.62, 0, .12), src='pho', fn='Lets air reach the radiator.', note='Three slots and the emblem position are read from the owner’s reference photo.')

fz = side([(-1.0, .55), (-1.0, .80), (-.80, 1.3), (.60, 1.3), (.515, 1.225), (.437, 1.048), (.413, .94), (.392, .82), (.385, .70), (.392, .56), (.431, .42), (.483, SILL_Z), (.20, SILL_Z), (.20, .55)], .0)
fender = (paint ^ fz) - hood_zone - cowl_zone - ws_zone - wheel_cut - head_zone - bumper_f_zone
fender -= U(surround, frontv(sym([(0, .55), (.60, .55), (.60, HOOD_Z), (0, HOOD_Z)]), -1.3, -.6))
fclad = (band(-.004, .012) ^ fz ^ below ^ box((.40, .9, .45), (.40, 1, .5))) - wheel_cut
LR('fender', 'Front fender', 'Body', [(fender ^ above, 'paint'), (fclad, 'tan')], ex=(-.35, 1.15, .1), src='pho', fn='Bolted outer panel over the front wheel. Replaceable without cutting.')
liner = (cyl((0, .60, .334), (0, .885, .334), .402, n=64) - cyl((0, .5, .334), (0, 1.0, .334), .394, n=64)) ^ box((0, .75, .72), (1, .5, .92))
ring = lambda x: (cyl((x, .6, .334), (x, 1.2, .334), R_ARCH + .030, n=72) - cyl((x, .5, .334), (x, 1.3, .334), R_ARCH + .0005, n=72)) ^ band(.0162, .060) ^ box((x, .9, .75), (1, 1, .86))
inner = (cyl((0, .600, .334), (0, .604, .334), .402, n=96) - cyl((0, .5, .334), (0, .7, .334), .300, n=96)) ^ box((0, .75, .72), (1, .5, .92))
liner += inner
for x0, x1, z0, y in ((-.345, -.222, .5400, .6240), (-.1480, .1000, .6680, .6340)):      # two pockets, for a corner of the battery and for the case of the air cleaner; the tire does not reach that high
    k = lambda e: box(((x0 + x1) / 2, (.55 + y) / 2 - e / 2, (z0 + 1) / 2), (x1 - x0 - 2 * e, y - .55 - e, 1 - z0 - 2 * e))
    liner = (liner - k(.004)) + ((k(0) - k(.004)) ^ cyl((0, .600, .334), (0, .700, .334), .402, n=96))
liner -= cyl((.054, .655, .3), (.054, .655, 1.), .100, n=48)                    # splash wall toward the engine, open around the strut
liner ^= skin.level(.0162)                                    # the bumper and sill curve in ahead of and behind the wheel
LR('liner_f', 'Front wheel liner', 'Body', [(liner + ring(0), 'black')], ex=(-.12, .85, .45), fn='Plastic splash guard between the tire and the engine bay.')

win_f, win_s, win_q = side(WIN_F, .025), side(WIN_S, .04), side(WIN_Q, .035)
glass = lambda z: band(.005, .0095) ^ z


def cup(x, z):
    """Round finger recess with a body-color pull across it."""
    y = float(skin.half_width(np.array(x), np.array(z)))
    dish = ball((x, y + .100, z), .1185, 72)
    bar = M.batch_hull([rbox((x - .060, y - .004, z + .005), (.03, .018, .024), .008, 10), rbox((x + .060, y - .004, z + .005), (.03, .018, .024), .008, 10), rbox((x, y + .008, z + .005), (.07, .014, .023), .0065, 10)])
    return dish, bar


GLY = {'S': [[(.8, .85), (.5, 1), (.15, .85), (.2, .6), (.75, .4), (.8, .15), (.5, 0), (.1, .15)]], 'I': [[(.5, 0), (.5, 1)]], 'E': [[(.85, 0), (.15, 0), (.15, 1), (.85, 1)], [(.15, .5), (.7, .5)]],
       'N': [[(.1, 0), (.1, 1), (.9, 0), (.9, 1)]], 'A': [[(.05, 0), (.5, 1), (.95, 0)], [(.22, .36), (.78, .36)]]}


def script(sgn):
    out = []
    for i, ch in enumerate('SIENNA'):
        cx = [0, 1.22, 1.62, 2.82, 4.10, 5.38][i]
        for st in GLY[ch]:
            p = []
            for u, v in st:
                w = (cx + (u if ch != 'I' else .1) + v * .18) * .0405
                x, z = (2.098 + w if sgn < 0 else 2.405 - w), .519 + v * .034
                p.append((x, sgn * (float(skin.half_width(np.array(x), np.array(z))) + .0045), z))
            out.append(pipe(p, .0030, 6, 3, smooth=ch == 'S'))
    return U(out)


SPF = (.615, .530)                                                     # middle of the front speaker, x and z
# ---- inside the front doors. The regulator's proportions are read off Toyota's drawing of 69802-08010 (one unit of the drawing is 2.38 mm, which makes it fit its box of 30.9 inches)
dp = lambda x, z, d: V(x, float(skin.half_width(np.array(x), np.array(z))) - d, z)           # point at depth d under the skin of the side
slab = lambda pts, d0, d1, e=.004: band(d0, d1) ^ side(pts, e)                               # sheet that follows the skin, between two depths
rec = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
LIFT = rec(.780, 1.440, 1.028, 1.100)                                  # the glass goes on below the window's edge, down to the lift rail
LOCK = (1.5480, .8950)
SILL_TOP = .4050                                                       # the inner half of a door ends above the sill and the edge of the floor
toe_ = [(.30, .30), (.74, .30), (.74, SILL_TOP), (.655, SILL_TOP), (.430, .5200), (.30, .5200)]                                     # and clears the corner of the toe board
door_in = lambda line, e=0.: side(line, .03, -.0400 - e) - box((1.5, .85, (SILL_TOP + e) / 2), (4, 1, SILL_TOP + e)) - ext(off(outline(toe_), e) if e else outline(toe_), *SIDE_Y, 'xz')      # the inner half steps in from the outer skin, so that it goes into the frame of the body
cavity = (slab(DOOR_F, .0040, .0475, .03) ^ door_in(DOOR_F, .0045) ^ box((1, .85, .5), (4, 1, 1.104))) + (band(.0040, .0180) ^ side(DOOR_F, .03, -.040) ^ box((1, .85, .5), (4, 1, 1.104)))
cavity = cavity - (cyl((1.462, .7, .958), (1.462, 1.1, .958), .088, n=40) ^ band(-.02, .0235)) + slab(LIFT, .0032, .0475)
cavity += slab(rec(1.5200, 1.5665, .8430, .9470), .0235, .0475) + slab(rec(1.5440, 1.6300, .8870, .9030), .0270, .0520, .002)      # pocket and mouth of the lock
cavity += slab(rec(.955, 1.400, .560, .765), .0400, .0520, .04) + slab(rec(.742, .852, .690, .800), .0400, .0520, .02)             # openings in the inner panel, for the hands and for the motor
for pid, nm, line, win, rr, hx, exx, hg, pv, a, b in (
        ('door_f', 'Front door', DOOR_F, win_f, .025, (1.462, .958), .55, 'door', (.42, .90, .9), .50, 1.50),
        ('door_s', 'Sliding door', DOOR_S, win_s, .04, (1.807, .970), 1.15, 'slide', (2.6, .92, .9), 1.70, 2.40)):
    pts = WIN_F if pid == 'door_f' else WIN_S
    dish, pull = cup(*hx)
    zone = side(line, .02, -G) - frontv(WSHIELD, .10, 1.45, .03, .006)
    shell = (((paint - dish) ^ above) + (band(.014, .0225) ^ side(line, .02, -.012)) + (band(.0220, .05) ^ door_in(line))) ^ zone
    clad = band(-.004, .012) ^ zone ^ below
    hole = side(pts, rr, .008)
    if pid == 'door_f':
        hole += side(SAIL_F, .008, .004)
    shell -= hole
    if pid == 'door_f':
        shell -= cavity
        shell -= cyl((SPF[0], .60, SPF[1]), (SPF[0], float(skin.half_width(np.array(SPF[0]), np.array(SPF[1]))) - .0150, SPF[1]), .0700, n=40) + cyl((SPF[0], .60, SPF[1]), (SPF[0], float(skin.half_width(np.array(SPF[0]), np.array(SPF[1]))) - .0440, SPF[1]), .0920, n=40)      # room for the speaker in the door's frame, its rim let in
    pocket = (band(.013, .020) ^ zone ^ cyl((hx[0], .7, hx[1]), (hx[0], 1.1, hx[1]),   .070, n=32))
    geo = [(U(shell, pocket, pull), 'paint'), (clad, 'tan'), ((band(.0018, .012) ^ zone ^ (side(pts, rr, .0082) - side(pts, rr, -.005))) - (slab(LIFT, .0032, .0475) if pid == 'door_f' else M()), 'black')]
    if pid == 'door_f':
        geo.append((band(.001, .012) ^ side(SAIL_F, .008, .003), 'black'))
    fnt = 'Swings on two hinges at the A-pillar.' if pid == 'door_f' else 'Rides on three rollers: top, bottom and the track under the rear side glass.'
    nt = 'Shut lines, glass and two-tone line traced from the owner’s reference photo.'
    ex_ = (0, exx, 0)
    P(pid + '_r', nm + ', right', 'Body', geo + ([(script(1), 'chrome')] if pid == 'door_s' else []), src='pho', ex=ex_, hinge=hg + '_r', pivot=pv, fn=fnt, note=nt)
    P(pid + '_l', nm + ', left', 'Body', [(mirror(m), t) for m, t in geo] + ([(script(-1), 'chrome')] if pid == 'door_s' else []), src='pho', ex=(0, -exx, 0), hinge=hg + '_l', pivot=(pv[0], -pv[1], pv[2]), fn=fnt, note=nt)
    LR(pid + '_glass', nm + ' glass', 'Glass & lights', [(glass(win + side(rec(.800, 1.420, 1.031, 1.120), .012)) if pid == 'door_f' else glass(win), 'glass' if pid == 'door_f' else 'privacy')], src='pho', ex=(0, exx + .28, .12), hinge=hg, pivot=pv, seats={0: [dp(x, 1.0400, .0128) for x in (.905, 1.265)]} if pid == 'door_f' else None,
       fn='Tempered side glass.' if pid == 'door_f' else 'Tempered privacy glass in the sliding door.')
    trim = (band(.052, .072) ^ side([(x, min(z, 1.070)) for x, z in line], .02, -.045)) - box((1.5, .85, (SILL_TOP + .004) / 2), (4, 1, SILL_TOP + .004)) - ext(off(outline(toe_), .004), *SIDE_Y, 'xz')
    yi = lambda x, z: float(skin.half_width(np.array(x), np.array(z))) - .0746          # cabin face of the panel
    fr = pid == 'door_f'
    m_, l_ = (a + b) / 2 + .05, .27                               # middle and half length of the armrest
    rest = join(stube([(m_ - l_, .836, .774), (m_ - l_ + .07, .806, .794), (m_, .7995, .797), (m_ + l_ - .07, .804, .794), (m_ + l_, .836, .780)], [.022, .028, .030, .029, .023], 5), sbox((m_, .834, .782), (l_ * 1.8, .040, .062), .014), k=.022)
    rest = lite(cast(cut(rest, sbox((m_, .80, .856), (1, .2, .070), .004), sbox((m_ + .10, .8155, .830), (.125, .034, .086), .013), k=.005), h=.0042, tol=.0005), 430)
    hx_, hz_ = (.735, .925) if fr else (1.800, .925)
    hy = yi(hx_, hz_)
    bez = hull(rbox((hx_, hy + .004, hz_), (.128, .012, .064), .005, 8), rbox((hx_, hy - .001, hz_), (.120, .008, .056), .0035, 8)) - rbox((hx_, hy - .003, hz_), (.106, .015, .044), .005, 8)
    lever = U(hull(rbox((hx_ - .040, hy - .0010, hz_), (.014, .010, .034), .003, 6), rbox((hx_ + .010, hy - .0050, hz_), (.040, .0065, .030), .003, 6)), hull(rbox((hx_ + .010, hy - .0050, hz_), (.040, .0065, .030), .003, 6), rbox((hx_ + .034, hy - .0085, hz_), (.010, .0060, .026), .0025, 6)), rbox((hx_ + .046, hy + .0005, hz_ - .013), (.009, .008, .014), .002, 6))
    sx, sz, sr = (*SPF, .078) if fr else (1.800, .545, .060)
    sy = min(yi(sx, sz + d) for d in (-sr, 0, sr))
    spk = rev([(0, -.0010), (sr - .008, -.0010), (sr - .004, -.0050), (sr, -.0035), (sr + .002, .012), (0, .012)], (sx, sy, sz), (0, 1, 0), 32) - U([box((sx, sy - .001, sz + d), (2 * math.sqrt((sr - .013) ** 2 - d * d), .010, .0050)) for d in np.arange(-6, 7) * .0100 if abs(d) < sr - .020])
    px, pz, pw = (1.115, .515, .60) if fr else (2.140, .505, .46)
    py = yi(px, pz)
    pkt = (rbox((px, py - .010, pz), (pw, .050, .180), .016, 8) ^ ext(outline([(px - pw / 2, .39), (px + pw / 2, .39), (px + pw / 2, pz + .089), (px + pw * .2, pz + .089), (px - pw * .2, pz + .071), (px - pw / 2, pz + .071)], .012), .7, .9, 'xz')) - rbox((px, py - .010, pz + .040), (pw - .010, .040, .255), .012, 8)
    ins = band(.070, .0752) ^ side([(m_ - .22, .862), (b - .03, .862), (b - .055, .992), (m_ - .22, .992)] if fr else [(1.90, .862), (2.52, .862), (2.52, .992), (1.90, .992)], .020)
    scr_ = [(x, yi(x, z) - .0030, z) for x, z in (((.535, .800), (1.475, .560), (.880, .705)) if fr else ((1.700, .800), (2.480, .600)))]
    cup_ = U([turn([(0, 0), (.0115, 0), (.0100, .0045), (0, .0045)][::-1], (q[0], q[1] + .0045, q[2]), (0, -1, 0), 18) for q in scr_])
    sw = U([rbox((m_ - .125, .8045, .8210), (.150, .040, .0055), .002, 6)], [hull(rbox((m_ - .165 + i * .036, .8045 + d, .8240), (.026, .0145, .003), .001, 6), rbox((m_ - .169 + i * .036, .8045 + d, .8265), (.012, .0135, .003), .001, 6)) for i, d in ((0, -.0095), (0, .0095), (1, -.0095), (1, .0095), (2, 0))])
    if fr:                                                             # the lamp low in the door that lights the ground, 81230-AC010
        lx, lz = 1.4480, .5080
        ly = yi(lx, lz)
        trim -= rbox((lx, ly + .010, lz), (.0600, .0600, .0270), .002, 5)
    LR(pid + '_trim', nm + ' inner trim', 'Interior', [(slim(U(trim - cyl((sx, .7, sz), (sx, 1, sz), sr - .001, n=28), pkt), 620), 'trim_tan'), (slim(ins, 170), 'cloth'), (U(rest, slim(U(bez, cup_), 300)), 'trim_dark'), (U(slim(U(lever, sw) if fr else lever, 330 if fr else 130), slim(spk, 460)), 'black')], ex=(0, exx - .24, 0), hinge=hg, pivot=pv,
       fn='Padded inner panel with armrest and speaker opening.', note='Layout is estimated.' + (' Both front doors are drawn with the driver’s switches.' if fr else ''), seats={0: scr_, 1: [(x, yi(x, z) - .0005, z) for x, z in (((.505, .640), (.530, .980), (.960, 1.009), (1.400, 1.009), (1.500, .790), (1.460, .460), (.780, .435)) if fr else ((1.690, .620), (1.690, .985), (2.050, 1.009), (2.420, 1.009), (2.610, .840), (2.400, .435), (1.800, .435)))]})

MX, MZ = 0., 0.
mirror_g = rhull([(.665, .880, 1.066), (.665, 1.005, 1.072), (.665, .880, 1.158), (.665, 1.000, 1.160), (.635, 1.022, 1.095), (.635, 1.020, 1.140), (.580, .900, 1.088), (.590, .985, 1.092), (.585, .900, 1.140), (.595, .983, 1.138), (.555, .862, 1.085), (.555, .862, 1.128)], .026, 12) - box((.73, 1.0, 1.1), (.093, .5, .4)) - rbox((.680, .945, 1.114), (.040, .152, .110), .006)      # hollow behind the glass, so that it can tilt
stalk = rhull([(.630, .835, 1.052), (.630, .890, 1.060), (.560, .845, 1.052), (.575, .890, 1.075), (.61, .84, 1.10)], .016, 8)
mglass = rbox((.6800, .945, 1.114), (.004, .146, .104), .002)
mhold = cyl((.655, .945, 1.114), (.6735, .945, 1.114), .022, n=36)
up = lambda m: m.translate([0, 0, .042])
LR('mirror', 'Door mirror', 'Body', [(up(mirror_g), 'paint'), (up(stalk), 'black'), (up(mglass), 'mirror'), (up(mhold), 'plastic')], ex=(0, .92, .20), hinge='door', pivot=(.42, .90, .9), src='pho', fn='Outside mirror, mounted on the door sail panel.')

# ---- fixed outer shell ------------------------------------------------------------------------------------------
outer = paint - door_zone - hood_zone - cowl_zone - ws_zone - hatch_zone - wheel_cut - bumper_f_zone - bumper_r_zone - both(tail_zone) - both(side(WIN_Q, .035, .008))
outer = outer ^ (box((2.4, 0, 1.0), (4.04, 3, 2.2)))
roof_zone = topv(symx([(.96, 0), (1.00, .30), (1.09, .545), (2.0, .580), (3.0, .570), (3.62, .520), (3.70, 0)]), 1.46, 2.0, .02)
roof = outer ^ roof_zone
uni = outer - roof_zone - ext(DOOR_F[:7] + [(.30, 1.05), (.30, .2)], -1.3, 1.3, 'xz') - box((1.5, 0, .10), (6, 3, .23))
clean = lambda m, v=2e-5: U([c for c in m.decompose() if c.volume() > v])
uni_r = clean(uni ^ right)
P('roof', 'Roof panel', 'Body', [(roof, 'paint')], ex=(0, 0, 1.75), src='der', fn='Outer roof skin, welded along both side rails.', note='Bare roof sits near 1,665 mm. The published 1,710 mm height matches the photo only with the roof rack included.')
trk = [(2.716, .956), (2.716, .970), (3.462, 1.021), (3.462, 1.007)]
track = band(-.0015, .010) ^ side(trk, .003)
FD = side([(3.24, .80), (3.24, .94), (3.37, .94), (3.37, .80)], .02)
fuel_door = band(-.001, .003) ^ FD
fpock = side([(3.24, .80), (3.24, .94), (3.37, .94), (3.37, .80)], .02, -.006)      # opening behind the door, hidden while it is shut
qclad = clean((band(-.004, .012) ^ below ^ right ^ box((2.62, 1, .5), (.60, 2, .6))) - door_zone - wheel_cut - sill, 1e-6)
sillp = (band(.004, .018) ^ box((1.47, 1.18, .262), (2.05, .80, SILL_Z * 2 - .524 - .002))) - wheel_cut
q_geo = [(uni_r ^ above, 'paint'), (qclad, 'tan'), (band(.0018, .012) ^ (side(WIN_Q, .035, .0082) - side(WIN_Q, .035, -.005)), 'black'), (track, 'black'), (sillp, 'black'), (ring(WHEELBASE), 'black')]
SN = 'One-piece outer side: pillars, roof rail, rocker and rear quarter. The slot below the glass carries the sliding door.'
QN = 'Window line, sliding-door track and two-tone line traced from the owner’s reference photo.'
P('side_r', 'Body side and rear quarter, right', 'Body', [(q_geo[0][0] - fpock, 'paint')] + q_geo[1:], src='pho', ex=(0, 1.0, .45), fn=SN, note=QN)
P('side_l', 'Body side and rear quarter, left', 'Body', [(mirror(m), t) for m, t in q_geo], src='pho', ex=(0, -1.0, .45), fn=SN, note=QN)
fy = lambda x, z, d=0.: float(skin.half_width(np.array(x), np.array(z))) - d
fin = (band(.003, .0055) ^ side([(3.24, .80), (3.24, .94), (3.37, .94), (3.37, .80)], .02, -.010)) - side([(3.275, .835), (3.275, .905), (3.335, .905), (3.335, .835)], .010)
fgn = [ext(outline([(3.252, -.0215), (3.258, -.0215), (3.260, -.0125), (3.268, -.0085), (3.290, -.0075), (3.290, -.0040), (3.262, -.0040), (3.252, -.0110)], .0008), z - .0045, z + .0045, 'xy').translate([0, fy(3.27, z), 0]) for z in (.846, .894)]
fhg = U(fin, fgn, cyl((3.255, fy(3.27, .87, .0190), .838), (3.255, fy(3.27, .87, .0190), .902), .0030, n=12), rbox((3.352, fy(3.352, .870, .0085), .870), (.004, .012, .016), .001, 6) - rbox((3.352, fy(3.352, .870, .0100), .870), (.01, .004, .008), .001, 6))
flap = coil((3.255, fy(3.27, .87, .0190), .858), (3.255, fy(3.27, .87, .0190), .882), .0036, .0009, 6, 4, 8)
P('fuel_door', 'Fuel filler door', 'Body', [(fuel_door.simplify(.0001), 'paint'), (slim(fhg, 620), 'paint_in'), (flap, 'steel')], ex=(.1, 1.4, .45), fn='Small hinged flap over the fuel cap.', note='Placed on the passenger side because none is visible on the driver side of the reference photo. Please confirm on the van.')
LR('quarter_glass', 'Rear quarter glass', 'Glass & lights', [(glass(win_q), 'privacy')], src='pho', ex=(0, 1.25, .42), fn='Fixed or pop-out rear side window, depending on trim.')
RY = .565
foot = lambda x0, x1, z0, z1: M.batch_hull([rbox((x0, RY, z0), (.10, .050, .024), .010, 10), rbox((x1, RY - .003, z1), (.06, .034, .026), .010, 10)])
rail = U(pipe([(1.66, RY, 1.688), (1.80, RY, 1.6955), (2.35, RY, 1.6975), (2.80, RY, 1.690), (2.96, RY, 1.676)], .0125, 12), foot(1.545, 1.690, 1.652, 1.688), foot(3.06, 2.92, 1.640, 1.676), rbox((2.36, RY, 1.676), (.09, .030, .034), .010))
LR('roof_rail', 'Roof rack rail', 'Body', [(rail, 'black')], src='pho', ex=(0, .12, 2.95), fn='Luggage rail. Its top is the highest point of the van.')
P('roof_bars', 'Roof rack crossbars', 'Body', [(U([M.batch_hull([rbox((x + dx, 0, 1.694 - .002), (.02, 1.10, .012), .005, 8) for dx in (-.016, .016)]) for x in (1.86, 2.80)]), 'black')], ex=(0, 0, 3.05), fn='Slide along the rails to suit the load.', note='Crossbar positions are estimated.')
slats = U([box((x0, y, 1.1), (.076, .0062, .4), rot('z', 12 * y)) for y in np.arange(-.672, .68, .0125) for x0 in [.156 + .100 * y * y]])
tray_z = topv(sym2 := [(.045 - .042 * (y / .70) ** 2, y) for y in np.linspace(-.585, .690, 18)] + [(.226, .690), (.196, .60), (.160, .35), (.146, 0), (.160, -.35), (.180, -.500), (.110, -.585)], .9, 1.4, .004)
vents = U([topv([(.062, a), (.104, a + .01), (.104, b - .01), (.062, b)], .8, 1.4, .006) for a, b in ((-.330, -.085), (-.055, .430))])
mesh = U([box((.079, y, 1.1), (.09, .0022, .4)) for y in np.arange(-.33, .435, .0115)] + [box((x, .05, 1.1), (.0022, .80, .4)) for x in np.arange(.064, .112, .0105)])
tray = band(.040, .0445) ^ tray_z
step = (band(.006, .0445) ^ cowl_zone) - topv(symx([(COWL[i][0] + .005, COWL[i][1]) for i in range(4)] + [(.6, .72), (.6, 0)]), .9, 1.4, .004)
step = step - box((.2, -.78, 1.0), (.4, .36, .5))
pivots = U([cyl((.156 + .15 * y * y, y, .9), (.156 + .15 * y * y, y, 1.4), .0185, n=32) for y in (-.600, -.115)])      # the wiper arms pass through here (bay.py: wiper)
P('cowl', 'Cowl panel', 'Body', [(U((band(.006, .016) ^ cowl_zone) - slats, band(.018, .021) ^ cowl_zone, tray - vents - slats, (tray ^ vents) ^ mesh, step - slats, band(.052, .055) ^ tray_z) - pivots, 'black')], ex=(-.35, 0, 1.6), src='pho', fn='Plastic panel that drains rain away from the cabin air intake.', note='Slats, mesh openings and the cut-out for the brake reservoir are traced from the engine bay photo. Slat count is approximate.')
P('windshield', 'Windshield', 'Glass & lights', [(band(.002, .0075) ^ frontv(WSHIELD, .10, 1.45, .03), 'glass'), (band(.0005, .0085) ^ (frontv(WSHIELD, .1, 1.45, .03) - frontv(WSHIELD, .1, 1.45, .05, -.030)), 'black')],
  ex=(-.70, 0, 2.15), src='pho', fn='Laminated glass bonded to the body. It also stiffens the roof.')

RP, RM_ = (.8776, .7948), (.7900, .7350)                                # pivot of the lifting arm, and the motor's gear; x and z
rail = lambda x0, x1, z, d0, d1, h, s: U(slab(rec(x0, x1, z - h, z + h), *((d0, d0 + .0018) if s > 0 else (d1 - .0018, d1)), .001), [slab(rec(x0, x1, *q), d0, d1, .0005) for q in ((z + h - .0018, z + h), (z - h, z - h + .0018))], [slab(rec(x0, x1, *q), *((d1 - .0018, d1) if s > 0 else (d0, d0 + .0018)), .0005) for q in ((z + h - .0060, z + h), (z - h, z - h + .0060))])      # C-shaped rail, open to one side
disc_y = lambda q, d0, d1, e, n=28: cyl(dp(*q, d1), dp(*q, d1) + V(0, d1 - d0, 0), e, n=n)
arm_ = lambda a, da, b, db, wa, wb: M.batch_hull([disc_y(a, da, da + .0026, wa), disc_y(b, db, db + .0026, wb)])
MID, TOP1, TOP2, LOW = (1.0095, .9290), (1.1300, 1.0400), (.9090, 1.0400), (1.1300, .8020)
gear_ = [(RP[0] + e * math.cos(a), RP[1] + e * math.sin(a)) for k, a in enumerate(np.radians(np.arange(-152, -61, 1.5))) for e in ((.0945, .0975)[k % 2],)] + [(RP[0] + .030, RP[1] - .004), (RP[0] + .012, RP[1] + .018), (RP[0] - .020, RP[1] + .006)]
gear_ = slab(gear_, .0386, .0410, .0004) - slab([(RP[0] + e * math.cos(a), RP[1] + e * math.sin(a)) for e, L_ in ((.078, (-138, -122, -106, -90, -76)), (.044, (-84, -106, -130))) for a in np.radians(L_)], .03, .05, .006)
base_ = slab([(.6600, .8480), (.7560, .8820), (.8960, .8760), (.9280, .7780), (.8900, .7420), (.8360, .6920), (.7560, .6860), (.7180, .7640)], .0440, .0464, .014)
base_ -= U(slab([(.7000, .8260), (.7560, .8480), (.7560, .8060), (.7320, .7960)], .04, .05, .008), slab([(.7880, .8560), (.8420, .8560), (.8420, .8200), (.7880, .8000)], .04, .05, .008), disc_y(RM_, .040, .050, .0150))
rb4 = [(.6770, .8400), (.7600, .8680), (.8840, .8620), (.9120, .7800)]
lift_ = [rail(.8000, 1.3520, 1.0400, .0110, .0230, .0120, 1), U(rail(1.0730, 1.3450, .8020, .0335, .0466, .0110, -1), base_), U(gear_, arm_(RP, .0384, MID, .0300, .0190, .0130), arm_(MID, .0300, TOP1, .0165, .0130, .0090)), U(arm_(TOP2, .0165, MID, .0258, .0090, .0130), arm_(MID, .0258, LOW, .0390, .0130, .0090))]      # what moves on its own is a body of its own: top rail, lower rail with the base, the two arms
lpin = [disc_y(RP, .0360, .0474, .0120), disc_y(MID, .0236, .0345, .0105), *[disc_y(q, .0126, .0208, .0085) for q in (TOP1, TOP2)], disc_y(LOW, .0380, .0440, .0082)]
lspr = turn([(e, z) for e, z in ((.0070, 0), (.0190, 0), (.0190, .0060), (.0070, .0060))], dp(*RP, .0360), (0, 1, 0), 32)
g_ = [(RM_[0] + .0330 * math.cos(a), RM_[1] + .0330 * math.sin(a)) for a in np.radians((128, 215, 292))]
LR('window_lift', 'Front window regulator', 'Body', [(m, 'steel') for m in lift_] + [(m, 'dark_steel') for m in lpin] + [(lspr, 'dark_steel')], ex=(.10, .30, .55), hinge='door', pivot=(.42, .90, .9), fn='Two crossed arms push the glass up and hold it level.', note='After Toyota’s own drawing (69802-08010), drawn with the window closed. Its size follows from the drawing and its box of 30.9 x 12.1 inches; its place in the door is estimated.',
   seats={0: [dp(x, z, .0500) for x, z in rb4], 1: [dp(x, .8020, .0500) for x in (1.1000, 1.3180)]})
mz = RM_[1] + .0235
mbody = U(turn([(0, .0100), (.0360, .0100), (.0400, .0130), (.0400, .0350), (.0380, .0375), (0, .0375)], dp(*RM_, 0), (0, -1, 0), 44), rbox(dp(RM_[0] - .0230, mz, .0236), (.0560, .0260, .0330), .004, 8), [cyl(dp(*q, .0438), dp(*q, .0438) + V(0, .0120, 0), .0062, n=16) for q in g_]) - U([cyl(dp(*q, .0470), dp(*q, .0300), .0024, n=10) for q in g_] + [slab([(RM_[0] + e * math.cos(a), RM_[1] + e * math.sin(a)) for e, L_ in ((.0320, np.arange(k, k + 41, 10)), (.0180, np.arange(k + 40, k - 1, -20))) for a in np.radians(L_)], .0340, .0400, .002) for k in (10, 70, 130, 190, 250, 310)])
mq = dp(RM_[0] - .0500, mz, .0236)
mcan_ = (turn([(0, 0), (.0178, 0), (.0178, .0720), (.0160, .0760), (.0090, .0770), (.0090, .0830), (0, .0830)], mq, (-1, 0, 0), 36) ^ box(mq, (.4, .0310, .05)))
mpl_ = plug(dp(.7950, .6660, .0230), (1, 0, 0), (0, 1, 0), .018, .014, .020, 2)
LR('window_motor', 'Front window motor', 'Electrical', [(mbody, 'alu_rough'), (mcan_, 'steel'), (turn([(0, .0370), (.0110, .0370), (.0110, .0425), (0, .0425)], dp(*RM_, 0), (0, -1, 0), 20), 'steel'), (mpl_[0], 'white'), (U(mpl_[1], pipe([dp(RM_[0] - .0300, RM_[1] - .0240, .0220), dp(.7480, .6880, .0220), dp(.7600, .6680, .0225), dp(.7940, .6660, .0230)], .0032, 10, 4)), 'loom')], ex=(-.12, .30, .10), hinge='door', pivot=(.42, .90, .9), fn='Turns the toothed arm of the window regulator through a worm gear.', note='After Toyota’s own drawing (85720-45010), which ships in a box of 7.8 x 5.5 x 2.6 inches. Which way its can points is estimated.',
   seats={0: [dp(*q, .0464) for q in g_], 1: [dp(.8150, .6660, .0230)]})
# front door lock with its rods, 69304-08010
edge = lambda z: float(np.interp(z, [q[1] for q in B_CUT[::-1]], [q[0] for q in B_CUT[::-1]])) - .0400      # rear face of the door's inner half
lx1 = 1.5660                                                                                  # rear face of the lock, on the inner side of that wall
lk = lambda x, z, d: dp(LOCK[0] + x, LOCK[1] + z, d)
lmouth = slab(rec(LOCK[0] - .0020, 1.60, LOCK[1] - .0080, LOCK[1] + .0080), .0275, .0600, .002)
lbody = slab([(lx1 - .0390, LOCK[1] - .0300), (lx1 - .0320, LOCK[1] - .0420), (lx1 - .0016, LOCK[1] - .0420), (lx1 - .0016, LOCK[1] + .0420), (lx1 - .0260, LOCK[1] + .0420), (lx1 - .0390, LOCK[1] + .0250)], .0240, .0425) - lmouth
lplate = U(slab(rec(lx1 - .0016, lx1, LOCK[1] - .0445, LOCK[1] + .0445), .0238, .0460, .0005) - lmouth, slab([(lx1 - .0360, LOCK[1] + .0120), (lx1 - .0080, LOCK[1] + .0120), (lx1 - .0080, LOCK[1] + .0400), (lx1 - .0360, LOCK[1] + .0300)], .0425, .0440), slab([(lx1 - .0440, LOCK[1] + .0220), (lx1 - .0440, LOCK[1] + .0340), (lx1 - .0140, LOCK[1] + .0290), (lx1 - .0140, LOCK[1] + .0170)], .0442, .0458, .003), slab([(lx1 - .0440, LOCK[1] - .0010), (lx1 - .0440, LOCK[1] + .0110), (lx1 - .0140, LOCK[1] - .0140), (lx1 - .0140, LOCK[1] - .0250)], .0442, .0458, .003))
claw_ = U([M.batch_hull([box(dp(1.5560, LOCK[1] + a, d), (.0060, .0040, .0040)) for a, d in q]) for q in (((.0105, .0420), (.0110, .0300)), ((.0110, .0300), (.0000, .0255)), ((.0000, .0255), (-.0110, .0290)), ((-.0110, .0290), (-.0100, .0360)))])      # fork that has turned round the loop on the pillar
lrods = U([pipe([dp(*q) for q in Q_], .0020, 8, 3, smooth=False) for Q_ in (((lx1 - .0410, .9235, .0466), (1.4800, .9270, .0452), (.8300, .9360, .0452), (.7900, .9300, .0452)), ((lx1 - .0410, .9000, .0466), (1.4800, .9030, .0452), (.8250, .9080, .0452), (.7900, .9130, .0452)), ((lx1 - .0160, .9340, .0300), (lx1 - .0170, .9600, .0290), (1.5350, .9880, .0290), (1.5250, .9860, .0290)), ((lx1 - .0220, .9340, .0400), (lx1 - .0220, .9600, .0400), (1.5250, 1.0050, .0400), (1.5250, 1.0360, .0400)))])
lclip = U([rbox(dp(.7900 + d_, z_, .0452), (.0180, .0050, .0090), .0015, 5) for d_, z_ in ((0, .9300), (0, .9130))])
lpl_ = plug(lk(0, -.0500, .0330), (0, 0, -1), (0, 1, 0), .022, .014, .016, 4)
ls3 = [dp(edge(z_), z_, d_) for z_, d_ in ((.8620, .0350), (.9280, .0290), (.9280, .0420))]
LR('door_lock', 'Front door lock and rods', 'Body', [(lbody, 'black'), (lplate, 'steel'), (claw_, 'dark_steel'), (lrods, 'dark_steel'), (U(lclip, lpl_[0]), 'white'), (lpl_[1], 'loom')], ex=(.30, .30, .25), hinge='door', pivot=(.42, .90, .9), fn='Its claw closes round a pin on the pillar. Two long rods run to the inside handle.', note='After Toyota’s own drawing (69304-08010), which ships in a box of 12.5 x 5.2 x 3.7 inches. How the rods run is estimated.', seats={0: ls3, 1: [lk(0, -.0660, .0330)]})

sq = float(skin.half_width(np.array(SPF[0]), np.array(SPF[1]))) - .0445                    # face the front speaker's rim lies on, let into the inner side of the door's frame
spin_ = lambda pts: turn(pts, (SPF[0], sq, SPF[1]), (0, 1, 0), 44)                           # along +y: out of the cabin
s3 = [(SPF[0] + .0815 * math.cos(a), sq, SPF[1] + .0815 * math.sin(a)) for a in np.radians((90, 210, 330))]
basket = U(spin_([(.0600, -.0030), (.0760, -.0030), (.0760, 0), (.0660, .0010), (.0360, .0185), (.0360, .0168), (.0600, .0010)][::-1]), [M.batch_hull([cyl(V(*q) - V(0, .0030, 0), V(*q), .0070, n=14), cyl(V(SPF[0], sq, SPF[1]) + (V(*q) - V(SPF[0], sq, SPF[1])) * .86 - V(0, .0030, 0), V(SPF[0], sq, SPF[1]) + (V(*q) - V(SPF[0], sq, SPF[1])) * .86, .0120, n=14)]) for q in s3]) - U([cyl(V(*q) - V(0, .01, 0), V(*q) + V(0, .01, 0), .0024, n=12) for q in s3])
cone_ = spin_([(0, .0080), (.0170, .0080), (.0200, .0120), (.0560, 0), (.0600, -.0036), (.0660, -.0010), (.0660, .0002), (.0600, -.0018), (.0560, .0014), (.0205, .0136), (.0170, .0098), (0, .0098)][::-1])
magnet = spin_([(0, .0140), (.0340, .0178), (.0360, .0178), (.0360, .0262), (0, .0262)][::-1])
spl = plug((SPF[0] - .0020, sq + .0170, SPF[1] + .0420), (0, 0, 1), (0, 1, 0), .014, .010, .014, 2)
LR('speaker_f', 'Front door speaker', 'Electrical', [(basket, 'dark_steel'), (cone_, 'black'), (magnet, 'steel'), (spl[0], 'white'), (spl[1], 'loom')], ex=(0, 1.05, -.10), hinge='door', pivot=(.42, .90, .9), fn='Plays the bass and middle tones on its side of the front seats.', note='After Toyota’s own drawing (86160-08070): a round basket on three ears, its plug on a short lead. Drawn as deep as this door leaves room for. Its place follows the opening in the door panel, which is estimated.', seats={0: [V(*q) - V(0, .0030, 0) for q in s3], 1: [(SPF[0] - .0020, sq + .0170, SPF[1] + .0560)]})
cy_ = float(skin.half_width(np.array(1.4480), np.array(.5080))) - .0746
LR('door_lamp', 'Door courtesy lamp', 'Electrical', [(rbox((1.4480, cy_ + .0085, .5080), (.0560, .0160, .0230), .0015, 5) - rbox((1.4480, cy_ + .0040, .5080), (.0500, .0180, .0180), .0010, 5), 'white'), (rbox((1.4480, cy_ - .0026, .5080), (.0640, .0036, .0310), .0014, 5), 'lens'), (ball((1.4480, cy_ + .0090, .5080), .0045, 14), 'bulb')], ex=(0, .22, 0), hinge='door', pivot=(.42, .90, .9), fn='Lights the ground when the door opens.', note='After Toyota’s own drawing (81230-AC010): a small box with a lens that snaps in, 3.8 watts by the owner’s manual. Its place in the door panel is estimated.', seats={0: [(1.4480, cy_ - .0044, .5080)]})

hatch_shell = ((paint + (band(.014, .045) ^ frontv(HATCH, *RX, .03, -.012))) ^ frontv(HATCH, *RX, .03, -G)) - frontv(WIN_H, *RX, .04, .003)
plate_rec = rbox((3.905, 0, .865), (.075, .36, .19), .02)
hatch_shell -= plate_rec


def rear_x(y, z, d=0.):
    """x of the rear skin (at depth d) for a given y and z."""
    x = np.linspace(4.2, 3.2, 3000)
    return float(x[np.argmax(skin.value(np.column_stack([x, np.full_like(x, y), np.full_like(x, z)])) < -d)])


def on_hatch(y, z, h=0.):
    """Point h outside the hatch's skin, and the frame there: along the van's width, up the hatch, outward."""
    q = V(rear_x(y, z), y, z)
    u, v = V(rear_x(y + .01, z) - rear_x(y - .01, z), .02, 0), V(rear_x(y, z + .01) - rear_x(y, z - .01), 0, .02)
    n = np.cross(u, v)
    n /= np.linalg.norm(n)
    u /= np.linalg.norm(u)
    return q + n * h, np.column_stack([u, np.cross(n, u), n])


# lamps on the hatch beside the plate, after Toyota's drawing of 81670-08020: red above, below it red with a clear window for the back-up light; the outer edge follows the shut line
HLAMP = [(.3200, .9080), (.3200, 1.0640), (.5700, 1.0820), (.6240, 1.0700), (.6370, 1.0400), (.6370, .9640), (.6260, .9080)]
hatch_shell -= both(frontv(HLAMP, *RX, .012, .0016) ^ box((3.8, .48, .95), (.6, .5, .4)))
hatch_shell -= box((3.80, 0, .7350), (.20, .1000, .0900)) ^ band(.0170, .0600)              # pocket of the lock
hatch_shell -= box((3.8450, 0, .7050), (.0140, .0200, .0420))                                 # and its mouth, open downward
# rear wiper (85241-08010, 85242-08010), its link (85170-08010) and motor (85080-45010). The link's shipping box is 29.4 in long, so motor and arm stand far apart
WA, WM = (-.2300, 1.0400), (.3200, .9700)                                                     # where the arm's shaft comes out, and the motor; y and z
wq, wF = on_hatch(*WA)
hatch_shell -= cyl(wq - wF[:, 2] * .07, wq + wF[:, 2] * .03, .0110, n=28)
hatch_shell -= U([cyl(q - F[:, 2] * .07, q + F[:, 2] * .03, .0036, n=14) for y, z in ((-.170, .9890), (0, .9890), (.170, .9890)) for q, F in (on_hatch(y, z),)])      # studs of the license lamp
nq, nF = on_hatch(.0, 1.5480)                                                                 # washer nozzle, 85395-08010
hatch_shell -= cyl(nq - nF[:, 2] * .07, nq + nF[:, 2] * .03, .0052, n=20)
P('hatch', 'Rear hatch', 'Body', [(hatch_shell, 'paint'), (rbox((3.862, 0, .862), (.012, .31, .155), .004), 'white')],
  ex=(1.15, 0, .15), hinge='hatch', pivot=(3.49, 0, 1.585), src='der', note='Sized to the published length, width and height, then fitted to the owner’s reference photo.', fn='One-piece lift gate, hinged at the roof and held by two gas struts.')
P('hatch_glass', 'Rear glass', 'Glass & lights', [(band(.004, .0085) ^ frontv(WIN_H, *RX, .04), 'privacy'), (band(.0025, .010) ^ (frontv(WIN_H, *RX, .04, .010) - frontv(WIN_H, *RX, .04, -.012)), 'black')],
  ex=(1.45, 0, .25), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Tempered rear glass with defroster lines.')
ht_zone = frontv(sym([(0, .70), (.60, .70), (.61, .8), (.60, 1.075), (0, 1.075)]), *RX, .03)
bulge = lambda g: frontv([(-.320, .890), (.450, .890), (.450, 1.066), (-.320, 1.066)], *RX, .02, g)             # the panel stands out over the wiper motor and its link
P('hatch_trim', 'Hatch inner trim', 'Interior', [(U((band(.066, .080) ^ ht_zone) - bulge(0), band(.066, .134) ^ (bulge(.004) - bulge(0)), band(.1220, .1340) ^ bulge(.004)), 'trim_tan')],
  ex=(.9, 0, .10), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Covers the latch, wiper motor and wiring.', note='The bulge over the wiper motor is estimated.')
HG = dict(hinge='hatch', pivot=(3.49, 0, 1.585))
# ---- rear wiper: the arm rises 22 degrees from its shaft to the blade's middle, the blade rests almost level on the lower edge of the glass
wa_, wb_ = np.radians((22, 4))
WARM = .345                                                             # shaft to the blade's middle: the arm ships in a box of 15.8 inches
WB_ = V(*WA) + WARM * V(math.cos(wa_), math.sin(wa_))
wat = lambda s, h: on_hatch(WA[0] + math.cos(wa_) * s, WA[1] + math.sin(wa_) * s, h) if s <= WARM else on_hatch(*(WB_ + (s - WARM) * V(math.cos(wb_), math.sin(wb_))), h)
bat = lambda s, h: on_hatch(*(WB_ + s * V(math.cos(wb_), math.sin(wb_))), h)
bbar = lambda s0, s1, h0, h1, w0, w1, k: M.batch_hull([rbox(q, (.0020, w, k), .0009, 4, R=F) for s, h, w in ((s0, h0, w0), (s1, h1, w1)) for q, F in (bat(s, h),)])
wbar = lambda s0, s1, h0, h1, w0, w1, k=.0040: M.batch_hull([rbox(q, (.0020, w, k), .0009, 4, R=F) for s, h, w in ((s0, h0, w0), (s1, h1, w1)) for q, F in (wat(s, h),)])
capq, capF = wat(0, 0)
warm_ = U(turn([(0, .0060), (.0150, .0060), (.0165, .0080), (.0165, .0180), (.0140, .0235), (.0080, .0255), (0, .0258)], capq, capF[:, 2], 32), wbar(.004, .060, .0150, .0190, .0250, .0230, .0100), wbar(.060, .205, .0190, .0245, .0230, .0135, .0090), wbar(.205, .305, .0245, .0265, .0085, .0080), wbar(.305, WARM, .0265, .0215, .0080, .0080))
warm_ -= cyl(capq - capF[:, 2] * .01, capq + capF[:, 2] * .0235, .0047, n=18)
yoke = U(rbox(bat(0, .0180)[0], (.0300, .0110, .0080), .002, 6, R=bat(0, 0)[1]), [bbar(a, b, h0, h1, .0070, .0060, .0050) for a, b, h0, h1 in ((0, .088, .0175, .0140), (0, -.088, .0175, .0140), (.088, .140, .0125, .0095), (.088, .036, .0125, .0095), (-.088, -.140, .0125, .0095), (-.088, -.036, .0125, .0095))],
         [rbox(bat(s, .0100)[0], (.0080, .0100, .0070), .0015, 4, R=bat(s, 0)[1]) for s in (-.140, -.036, .036, .140)])
strip_ = U([M.batch_hull([rbox(bat(s, h)[0], (.001, w, k), .0004, 3, R=bat(s, 0)[1]) for s in (a, b)]) for a, b in zip(np.linspace(-.1775, .1775, 13)[:-1], np.linspace(-.1775, .1775, 13)[1:]) for h, w, k in ((.0072, .0080, .0022), (.0036, .0018, .0070))])
P('rear_wiper', 'Rear wiper', 'Electrical', [(U(warm_, yoke), 'black'), (strip_, 'rubber')], ex=(1.75, 0, .10), **HG, fn='Wipes the back window. The knob on the wiper stalk turns it on, and its washer.', note='After Toyota’s own drawings: arm 85241-08010, blade 85242-08010, which ship in boxes of 15.8 and 14.8 inches. Where its shaft comes out, and which way it rests, are estimated.', seats={0: [capq + capF[:, 2] * .0258]})
in_ = lambda u, v, d: wmq + wmF @ V(u, v, -d)                                               # from the motor: along the van's width, up, in from the skin
wmq, wmF = on_hatch(*WM)
wax = wmF[:, 2]
mfeet = [(-.052, .030), (.030, .036), (-.040, -.046)]
mplate = M.batch_hull([cyl(in_(*f, .0560), in_(*f, .0590), .0150, n=22) for f in mfeet]) + rbox(in_(.022, .010, .0575), (.060, .040, .0030), .001, 4, R=wmF)
mgear = U(turn([(0, 0), (.0310, 0), (.0310, .0180), (.0270, .0230), (0, .0230)], in_(0, 0, .0590), -wax, 36), cyl(in_(0, 0, .0820), in_(0, 0, .0920), .0060, n=18))
mcan = turn([(0, .0200), (.0200, .0200), (.0215, .0240), (.0215, .0900), (.0190, .0940), (.0080, .0950), (.0080, .0990), (0, .0990)], in_(0, -.0040, .0720), wmF[:, 0], 32)
lq = lambda d: wq - wF[:, 2] * d
crankp, leverp = in_(-.0333, .0279, .0950), lq(.0950) + wF @ V(-.0333, -.0279, 0)      # crank and lever stand 50 degrees off square to the rod, so that the arm can swing 100 degrees and the rod never comes in line with them
mcrank = M.batch_hull([cyl(in_(0, 0, .0900), in_(0, 0, .0930), .0105, n=20), cyl(crankp + wax * .0050, crankp + wax * .0020, .0085, n=18)])
llever = M.batch_hull([cyl(lq(.0900), lq(.0930), .0105, n=20), cyl(leverp + wF[:, 2] * .0050, leverp + wF[:, 2] * .0020, .0085, n=18)])
lbase = U(M.batch_hull([cyl(lq(.0490) + wF @ V(x, y, 0), lq(.0520) + wF @ V(x, y, 0), .0110, n=18) for x, y in ((-.030, 0), (.030, 0), (0, .026))]), turn([(0, -.0500), (.0135, -.0500), (.0135, -.0456), (.0092, -.0446), (.0092, .0010), (0, .0010)], wq, wF[:, 2], 24), turn([(0, -.0880), (.0100, -.0880), (.0100, -.0480), (0, -.0480)], wq, wF[:, 2], 24))
lrod = U(cyl(crankp, leverp, .0062, n=14), [ball(q, .0125, 14) for q in (crankp, leverp)])
mpl = plug(in_(.050, -.0300, .0700), -wmF[:, 1], wmF[:, 0], .018, .014, .018, 4)
P('rear_wiper_motor', 'Rear wiper motor and link', 'Electrical', [(mplate, 'dark_steel'), (mcrank, 'dark_steel'), (llever, 'dark_steel'), (lrod, 'dark_steel'), (U(mgear, lbase), 'alu_rough'), (mcan, 'steel'), (U([turn([(.0045, .0535), (.0130, .0535), (.0130, .0625), (.0045, .0625)], in_(*f, 0), -wax, 20) for f in mfeet]), 'rubber'), (mpl[0], 'black'), (mpl[1], 'loom'),
    (cyl(lq(.0900), wq + wF[:, 2] * .0230, .0046, n=18), 'steel')], ex=(.95, 0, -.25), **HG, fn='A small motor swings the arm through a rod nearly two feet long.', note='After Toyota’s own drawings: motor 85080-45010 on three rubber feet, link 85170-08010. The link ships in a box 29.4 inches long, so motor and arm stand far apart. Where they sit is estimated.',
  seats={0: [in_(*f, .0625) for f in mfeet], 1: [lq(.0520) + wF @ V(x, y, 0) for x, y in ((-.030, 0), (.030, 0))], 2: [in_(.050, -.0480, .0700)]})
nz = lambda d: nq - nF[:, 2] * d
P('rear_nozzle', 'Rear washer nozzle and hose', 'Electrical', [(U(turn([(0, -.0420), (.0024, -.0420), (.0032, -.0380), (.0024, -.0340), (.0032, -.0300), (.0036, -.0240), (.0048, -.0220), (.0048, 0), (.0072, 0), (.0072, .0030), (.0056, .0075), (.0030, .0090), (0, .0090)], nq, nF[:, 2], 24)), 'black'),
    (pipe([nz(.0290), nz(.0520), nz(.0620) + V(0, .020, .002), nz(.0600) + V(-.002, .090, .004), nz(.0600) + V(-.016, .200, .004)], .0036, 10, 4) - cyl(nz(.02), nz(.043), .0024, n=12), 'rubber')], ex=(1.45, 0, .55), **HG, fn='Sprays washer fluid on the back window.', note='After Toyota’s own drawing (85395-08010). The first hose is 260 mm long; the rest of the way to the pump on the washer tank, some 4.7 meters by Toyota’s list, is not drawn.', seats={0: [nq + nF[:, 2] * .0090]})
# ---- hatch lock, 69301-08010, with the rod to its key cylinder
hk = lambda y, z, d: V(rear_x(y, z, d), y, z)
hslab = lambda pts, d0, d1, e=.004: band(d0, d1) ^ frontv(pts, *RX, e)
hbody = hslab([(-.0320, .7020), (.0320, .7020), (.0320, .7500), (.0200, .7640), (-.0200, .7640), (-.0320, .7500)], .0180, .0400) - box((3.8450, 0, .7050), (.0140, .0200, .0420))
hplate = hslab([(-.0420, .7060), (.0420, .7060), (.0420, .7300), (.0220, .7720), (-.0300, .7720), (-.0420, .7300)], .0402, .0424)
hlev = hslab([(-.0420, .7560), (-.0360, .7680), (.0120, .7480), (.0060, .7340)], .0426, .0446, .003)
hs3 = [(-.0350, .7140), (.0350, .7140), (0, .7640)]
hrod = pipe([hk(-.0380, .7620, .0480), hk(-.0440, .7700, .0560), hk(-.1300, .9100, .0560), hk(-.1460, .9340, .0560), hk(-.1560, .9340, .0500)], .0022, 8, 3, smooth=False)
hpk = plug(hk(.0320, .7420, .0290), (0, 1, 0), (1, 0, 0), .018, .014, .014, 3)
P('hatch_lock', 'Hatch lock', 'Body', [(hbody, 'black'), (U(hplate, hlev), 'steel'), (hrod, 'dark_steel'), (hpk[0], 'white'), (hpk[1], 'loom')], ex=(.75, 0, -.55), **HG, fn='Holds the hatch shut on a loop in the rear sill.', note='After Toyota’s own drawing (69301-08010): a small lock with one long rod that leads up and to the driver’s side. Its place, in the middle of the lower edge, is estimated.', seats={0: [hk(y, z, .0424) for y, z in hs3], 1: [hk(.0480, .7420, .0290)]})
# ---- license plate lamp, 81270-08010: a painted bar with two small lenses underneath
lbar = ext(outline([(-.2560, .9880), (-.2350, .9990), (-.1500, 1.0070), (.1500, 1.0070), (.2350, .9990), (.2560, .9880), (.2350, .9760), (.1500, .9715), (-.1500, .9715), (-.2350, .9760)], .008), 3.800, 3.880, 'yz') ^ level(-.0260)
lbar = (lbar - level(0)) - U([rbox((rear_x(s * .110, .972) + .0130, s * .110, .9720), (.0190, .0760, .0100), .002, 6) for s in (-1, 1)])
llens = U([rbox((rear_x(s * .110, .972) + .0130, s * .110, .9735), (.0180, .0750, .0050), .0015, 6) - rbox((rear_x(s * .110, .972) + .0130, s * .110, .9770), (.0140, .0660, .0060), .0010, 6) for s in (-1, 1)])
lstud = [on_hatch(y, .9890) for y in (-.170, 0, .170)]
P('license_lamp', 'License plate lamp', 'Glass & lights', [(lbar, 'paint'), (llens, 'lens'), (U([ball((rear_x(s * .110, .972) + .0130, s * .110, .9820), .0045, 12) for s in (-1, 1)]), 'bulb'), (U([cyl(q - F[:, 2] * .0560, q + F[:, 2] * .004, .0030, n=12) for q, F in lstud], [cyl((rear_x(s * .110, .972) + .0130, s * .110 + k * .0335, .9702), (rear_x(s * .110, .972) + .0130, s * .110 + k * .0335, .9760), .0026, n=12) for s in (-1, 1) for k in (-1, 1)]), 'steel')], ex=(1.55, 0, .02), **HG, fn='Two small lamps under a painted bar light the plate.', note='After Toyota’s own drawing (81270-08010): a bar with tapered ends on three studs, two lenses held by four Phillips screws. Its length is estimated.',
  seats={0: [q - F[:, 2] * .0455 for q, F in lstud]})
# ---- hatch lamps
hz = frontv(HLAMP, *RX, .012) ^ box((3.8, .48, .95), (.6, .5, .4))
hwin, hlow = frontv([(.4650, .9230), (.4650, .9680), (.5950, .9680), (.5950, .9230)], *RX, .004), box((3.8, .48, .88), (.6, .5, .2160))      # the line between the halves lies at half the height
hstud = [on_hatch(y, z) for y, z in ((.3850, 1.0450), (.5900, 1.0450), (.4000, .9250))]
hpl = plug(on_hatch(.5100, 1.0000, -.0500)[0], -on_hatch(.5100, 1.0000)[1][:, 0], on_hatch(.5100, 1.0000)[1][:, 2], .020, .014, .018, 4)
LR('hatch_lamp', 'Hatch lamp with back-up light', 'Glass & lights', [(U((band(.0005, .0040) ^ hz) - hlow, (band(.0011, .0040) ^ hz ^ hlow) - hwin) - (band(-.001, .0022) ^ box((3.8, .48, .9880), (.6, .5, .0030))) - (band(-.001, .0014) ^ hz ^ U([box((3.8, .48, z), (.6, .5, .0011)) for z in np.arange(.9960, 1.0800, .0080)])), 'red'), (band(.0005, .0044) ^ hwin, 'lens'), (U(band(.0360, .0400) ^ hz, band(.0040, .0400) ^ (hz - frontv(HLAMP, *RX, .010, -.0022)), band(.0040, .0400) ^ hz ^ box((3.8, .6110, .95), (.6, .0022, .4))) ^ box((3.8, .3610, .95), (.6, .5020, .4)), 'reflector'),
    (U([cyl(q - F[:, 2] * .0560, q - F[:, 2] * .0380, .0030, n=12) for q, F in hstud]), 'steel'), (hpl[0], 'black'), (hpl[1], 'loom')], ex=(1.60, .30, .05), **HG, fn='Tail and stop light on the hatch, with the white back-up light in its lower half.', note='After Toyota’s own drawing (81670-08020). The owner’s manual shows both lights in this lamp. The lamp beside it gives the height, the hatch the outline; both are estimated.',
   seats={0: [q - F[:, 2] * .0455 for q, F in hstud], 1: [on_hatch(.4920, 1.0000, -.0580)[0]]})
s0, s1 = V(3.560, .570, 1.430), V(3.695, .570, .970)
sa = (s1 - s0) / np.linalg.norm(s1 - s0)
SF = np.column_stack([np.cross((0, 1, 0), sa), (0, 1, 0), sa])
strut = turn([(0, .024), (.0070, .024), (.0100, .029), (.0100, .292), (.0088, .294), (.0088, .297), (.0100, .299), (.0100, .312), (.0085, .316), (0, .316)], s0, sa, 24)
sr_ = cyl(s0 + sa * .310, s1 - sa * .020, .0042, n=16)
sk = lambda p, e: place(U(hull(cyl((0, -.0060, 0), (0, .0060, 0), .0078, n=18), rbox((0, 0, e * .018), (.0150, .0120, .016), .002, 6)), cyl((0, 0, e * .020), (0, 0, e * .032), .0058, n=16)) - ball((0, .0045, 0), .0052, 12), p, SF)
stud = lambda p: U(ball(p + V(0, .0045, 0), .0048, 14), cyl(p + V(0, .0045, 0), p + V(0, .0095, 0), .0030, n=12), cyl(p + V(0, .0085, 0), p + V(0, .0125, 0), .0070, n=6))
sclip = lambda p, e: place(U([box((0, y, e * .0045), (.0168, .0012, .0030)) for y in (-.0062, .0062)], [box((x, 0, e * .0045), (.0012, .0135, .0030)) for x in (-.0080, .0080)]), p, SF)
P('hatch_struts', 'Hatch gas struts', 'Body', [(both(slim(U(strut, sk(s0, 1), sk(s1, -1)), 430)), 'black'), (both(sr_), 'chrome'), (both(slim(U(stud(s0), stud(s1), sclip(s0, 1), sclip(s1, -1)), 380)), 'steel')], ex=(.75, 0, .35), tag='struts', fn='Pressurised gas springs that carry the weight of the hatch.', note='End fittings are estimated.',
  seats={0: [tuple(q + V(0, s * .570 - .570 + .0060, 0)) for s in (-1, 1) for q in (s0 + sa * .0185, s1 - sa * .0185)]})
belly = ext(off(skin.level(0).slice(.445), -.040), 0, .445, 'xy') ^ box((3.465, 0, .2), (.93, 1.60, .6))     # open underneath: only a return lip stays at the sides and back
cover_r = (band(-.004, .012) ^ bumper_r_zone) - belly
P('bumper_r', 'Rear bumper cover', 'Body', [(cover_r - box((3.6, 0, .16), (.9, 3, .20)), 'tan'), (band(-.007, .002) ^ box((3.955, 0, .640), (.10, 1.30, .010)), 'black')], ex=(1.35, 0, 0), src='der', note='Sized to the published length, width and height, then fitted to the owner’s reference photo.', fn='Flexible outer skin over the rear impact beam, with a step pad on top.')
rbar = beam([(3.80, -.60), (3.86, -.35), (3.875, 0), (3.86, .35), (3.80, .60)], [(3.76, -.60), (3.82, -.35), (3.835, 0), (3.82, .35), (3.76, .60)], .43, .53)
rft, rsp = foot_(3.8045, 1, .540, .480, .072, .104)
rbar -= both(U(box((3.70, .575, .48), (.201, .14, .2)), box((3.80, .640, .48), (.3, .128, .2))))
P('bumper_r_bar', 'Rear bumper reinforcement', 'Body', [(slim(rbar + both(rft), 1000), 'steel')], ex=(1.05, 0, 0), fn='Steel beam that spreads a rear impact into the frame rails.', note='Section and brackets are estimated.', seats={0: rsp + [(x, -y, z) for x, y, z in rsp]})

# ---- lights -----------------------------------------------------------------------------------------------------
hl = U(head_zone)
amb = ext([(-.630, .87), (-.655, .815), (-.765, .665), (-.80, .60), (-.30, .60), (-.30, .87)], .2, 1.2, 'xz')
bowl = lambda y, z, x, r: rev([(r * .25, .0), (r * .62, .018), (r * .9, .05), (r, .085), (r * 1.06, .085), (r * .95, .045), (r * .66, .010), (r * .3, -.012), (0, -.012), (0, 0)], (x, y, z), (-1, .16, 0), 36)
housing = (band(.055, .064) ^ hl) + (band(.004, .060) ^ (hl - (hl ^ hl.translate([0, .004, .004]) ^ hl.translate([0, -.004, -.004]))))
HX = skin.front_x(.640, .738)                                    # the lens face, straight ahead of the bulb
shift = lambda m, d: U([m]) ^ m.translate([0, d, 0]) ^ m.translate([0, -d, 0]) ^ m.translate([0, 0, d]) ^ m.translate([0, 0, -d])           # the same outline, d further in
hl6, amb6 = shift(hl, .006), amb.translate([.007, 0, 0]) ^ box((.0, .5, .7), (1.30, 1.4, .9))
beam_ = cyl((HX - .20, .672, .738), (HX + .20, .608, .738), .0635, n=40)                                                  # the round low beam bowl stands in front of the wide reflector
strips = lambda w, k: U([place(box((0, 0, .7), (.9, w / 2, .9)), (HX, .60 + i * w, 0), rot('z', 0)) for i in range(-24, 25)] if k == 'y' else [box((HX + i * w, .5, .7), (w / 2, 1.4, .9)) for i in range(-6, 40)])
wall_ = hl - amb - beam_                                                                                                    # stepped mirror behind the clear glass
mirror_ = (band(.030, .036) ^ wall_ ^ strips(.024, 'y')) + (band(.033, .039) ^ (wall_ - strips(.024, 'y')))
back_ = band(.034, .038) ^ hl ^ amb6
ribs = band(.0098, .0122) ^ hl6 ^ amb6 ^ strips(.0070, 'x')
_apt = [(-.5985, .8920), (-.6310, .8320), (-.7190, .6690), (-.7595, .5940)]                    # the seam to the headlight on the skin, traced from the photo with its recovered camera; from there it runs straight in, square to the skin
def _on(x, z):
    y = np.linspace(.40, 1.05, 1300)
    return V(x, float(y[np.argmin(np.abs(np.array([skin.front_x(a, z) for a in y[::20]]).repeat(20)[:1300] - x))]), z)
SEAM = V(-.719, .695, 0)                                                                       # straight out of the seam, level
_edge = [_on(*q) for q in _apt]
amb = U([M.hull_points(np.array([q + SEAM * s + V(e, e * .9, 0) for q in (a, b) for s in (-.22, .06) for e in (0, .60)])) for a, b in zip(_edge, _edge[1:])])
amb6 = amb.translate([.007, 0, 0])
back_ = band(.034, .038) ^ hl ^ amb6
ribs = band(.0098, .0122) ^ hl6 ^ amb6 ^ strips(.0070, 'x')
sigz, headz = hl ^ amb, hl - U(amb, amb.translate([-.0016, 0, 0]))                                                         # Toyota lists the turn signal as a lamp of its own, 81510-08020
side_wall = lambda a, b: band(.0040, .0560) ^ hl ^ (amb.translate([a, 0, 0]) - amb.translate([b, 0, 0]))
step_ = ((mirror_ - amb.translate([-.0050, 0, 0])) ^ level(.005)) - box((-.70, .665, .835), (.40, .130, .110))              # the stepped mirror without the tongue it would leave over the bowl
step_ = max(step_.decompose(), key=lambda q: q.volume())                                                                  # and without the crumbs beside it
LR('headlight', 'Headlight', 'Glass & lights', [(band(.0005, .004) ^ headz, 'lens'), (U(housing - U(amb, amb.translate([-.0016, 0, 0])), side_wall(-.0046, -.0016)) ^ level(.004), 'reflector'), (U((bowl(.640, .738, HX + .050, .060) ^ level(.007) ^ headz), step_), 'chrome'),
   (U(ball((HX + .034, .637, .738), .012, 16) + cyl((HX + .034, .637, .738), (HX + .056, .640, .738), .008, n=20)), 'bulb')],
   src='pho', ex=(-1.5, .30, .25), fn='High and low beam in one lamp.', note='Outline and the split to the turn signal are traced from the owner’s reference photo. Steps of the mirror are by eye.')
LR('turn_signal', 'Front turn signal', 'Glass & lights', [(band(.0005, .004) ^ sigz, 'lens'), (U(housing ^ sigz, side_wall(.0030, 0) ^ hl) ^ level(.004), 'reflector'), (back_ ^ level(.005), 'chrome'), (U(band(.0080, .0102) ^ hl6 ^ amb6, ribs), 'amber'), ((band(.0052, .034) ^ hl ^ (amb.translate([.0030, 0, 0]) - amb.translate([.0090, 0, 0]))).translate([-.0004, 0, 0]), 'chrome')],
   src='pho', ex=(-1.35, .55, .25), fn='Amber turn signal, parking light and side marker in one lamp.', note='Outline, amber and the clear rim round it are traced from the owner’s reference photo. A lamp of its own: Toyota lists it as 81510-08020, and the owner’s manual takes it off with one Phillips screw to change the bulb.')
fogz = frontv(FOG, *FX, .015)
FOG_Y, FOG_Z = .672, .361
fx = skin.front_x(FOG_Y, FOG_Z, .023)
LR('fog', 'Fog light', 'Glass & lights', [(band(.040, .050) ^ frontv(FOG, *FX, .015, .012), 'black'), (rev([(0, .004), (.029, .004), (.029, .012), (.022, .016), (0, .018)], (fx, FOG_Y, FOG_Z), (-1, .42, 0), 32), 'lens'),
   (rev([(0, 0), (.032, 0), (.034, .012), (.030, .013), (.026, .004), (0, -.002)], (fx, FOG_Y, FOG_Z), (-1, .42, 0), 32), 'reflector')],
   src='pho', ex=(-1.55, .2, -.05), fn='Low, wide beam for poor visibility.', note='Position read from the reference photo.')
tz = tail_zone
low = box((3.7, .9, .930), (1.2, 1, .070))
LR('taillight', 'Tail light', 'Glass & lights', [((band(.0005, .005) ^ tz) - low, 'red'), (band(.0005, .005) ^ tz ^ low, 'lens'), (band(.030, .038) ^ tz, 'reflector')],
   src='pho', ex=(1.45, .35, .2), fn='Brake, tail, turn and reverse lamps.', note='Side view traced from the reference photo. How far it extends across the back is estimated.')
slz = 1.4600                                                           # it stands inside, against the top of the back window
sl_l, sl_h = band(.0095, .0170) ^ box((3.55, 0, slz), (.3, .300, .0420)), band(.0170, .0420) ^ box((3.55, 0, slz), (.3, .308, .0480))
sl_x = float(sl_h.bounding_box()[0])
sl_h += hull(box((sl_x + .0120, 0, slz + .0220), (.0200, .200, .004)), box((sl_x + .0080, 0, slz + .0420), (.0120, .070, .003))) - box((sl_x + .01, 0, slz + .0330), (.04, .046, .0100))
sl_s = [(float((sl_h ^ box((3.5, s * .085, slz - .008), (.4, .012, .012))).bounding_box()[0]), s * .085, slz - .008) for s in (-1, 1)]
P('stoplight', 'High center stop light', 'Glass & lights', [(sl_l, 'red'), (sl_h - U([cyl((q[0] - .01, *q[1:]), (q[0] + .012, *q[1:]), .0024, n=12) for q in sl_s]), 'black')], ex=(1.45, 0, .55), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Third brake light, seen through the top of the back window.', note='After Toyota’s own drawing (81570-08010): a wide lens on a housing with a triangular foot and two screws. Its place and size are estimated.',
  seats={0: sl_s, 1: [(sl_x, .030, slz + .004)]})

# ---- welded inner structure -------------------------------------------------------------------------------------
arch = lambda x: U([cyl((x, .55, .334), (x, 1.2, .334), R_ARCH + .030, n=72)])
sh = band(.024, .040) - both(U(arch(0), arch(WHEELBASE), side(DOOR_F, .05, -.035), side(DOOR_S, .05, -.035), side(WIN_Q, .04, -.004))) - frontv(WSHIELD, .10, 1.45, .03, -.02) - frontv(HATCH, *RX, .04, -.03) - wheel_cut
sh = sh ^ box((2.12, 0, 1.10), (3.60, 3, 1.62)) - box((.33, 0, 1.0), (.20, 1.45, .3))
sh = U([c for c in sh.decompose() if c.volume() > 5e-5])
posts = both(U(ext([(x - .032, z) for x, z in B_CUT] + [(x + .040, z) for x, z in B_CUT[::-1]], .55, 1.0, 'xz') ^ band(.040, .085)))
bows = band(.028, .052) ^ U([box((x, 0, 1.65), (.06, 1.2, .3)) for x in (1.20, 1.68, 2.16, 2.64, 3.12)])
sh = sh - topv(symx([(1.24, 0), (1.30, .47), (3.30, .46), (3.36, 0)]), 1.50, 1.9, .06) - (belly ^ box((3.4, 0, .2), (2, 3, .463))) - fpock
sh -= both(cyl((3.4400, .60, .7450), (3.4400, .95, .7450), .0860, n=40))                     # openings for the rear speakers (interior.py)
P('body_shell', 'Unibody shell', 'Body', [(U(sh, posts, bows), 'primer'), (both(U(pipe([dp(1.5790, .8950, .0340), dp(1.5590, .8950, .0340), dp(1.5555, .8950, .0370), dp(1.5555, .8950, .0450), dp(1.5590, .8950, .0480), dp(1.5790, .8950, .0480)], .0034, 10, 4), slab(rec(1.5735, 1.5765, .8700, .9200), .0400, .0700, .0005))), 'steel')], ex=(0, 0, 2.15), fn='The welded cage that carries every load. This van has no separate frame.')
SPR = (2.79, .545)                                              # rear spring axis
spring_hole = lambda r: cyl((*SPR, .30), (*SPR, .5845), r, n=36)
wellr = lambda x: ((cyl((x, .50, .334), (x, .86, .334), .412, n=48) - cyl((x, .4, .334), (x, 1.0, .334), .400, n=48) + (cyl((x, .50, .334), (x, .512, .334), .412, n=48))) ^ box((x, .7, .7004), (1, .6, .6592))) - box((x, .5, .30), (1, .0244, .204))
floor_poly = [(.36, .56), (.44, .50), (.62, .405), (1.0, .395), (2.45, .395), (2.62, .47), (3.30, .47), (3.42, .44), (3.86, .44)]
floor = ext(floor_poly + [(x, z - .008) for x, z in floor_poly[::-1]], -.862, .862, 'xz')
ribs = U([stamp((1.55, y, .3935), (1.55, .055, .018), .007, 2) for y in (-.66, -.50, -.34, .34, .50, .66)] + [stamp((3.0, y, .466), (.60, .055, .018), .007, 2) for y in (-.45, -.25, 0, .25, .45)])
tunnel = ext([(-.13, .385), (-.10, .455), (.10, .455), (.13, .385)], .55, 2.50, 'yz', .02) - ext([(-.122, .37), (-.093, .447), (.093, .447), (.122, .37)], .5, 2.6, 'yz', .02)
floor_m = (floor - ext([(-.122, .3), (-.093, .447), (.093, .447), (.122, .3)], .55, 2.50, 'yz', .02) - wheel_cut) + ribs + tunnel
floor_m = floor_m ^ level(.03) - both(U(cyl((WHEELBASE, .4998, .334), (WHEELBASE, 1, .334), .4118, n=48), spring_hole(.0668))) - box((3.8985, 0, .44), (.20, 1.16, .05)) - box((3.8810, 0, .44), (.20, 1.006, .05))
seat_x = (.8865, 1.3835, 1.794, 2.281)                        # stiffeners across the pan, under the seat feet
floor_m += both(U([stamp((x, .455, .3980), (.052, .57, .0115), .0045, 2) for x in seat_x])) + U([stamp((x, 0, .4545), (.030, .176, .0085), .0036, 2) for x in np.arange(.75, 2.45, .24)])
floor_m -= both(U([cyl((x, .385 + s * .15 if x < 1.5 else .36 + s * .14, .3), (x, .385 + s * .15 if x < 1.5 else .36 + s * .14, .5), .0055, n=8) for x in seat_x for s in (-1, 1)]))
drain = [(1.08, .42), (2.05, .58), (.72, .42), (2.86, .35)]
floor_m -= both(U([cyl((x, y, .3), (x, y, .6), .0150, n=20) for x, y in drain]))
fz_ = lambda x: float(np.interp(x, *zip(*floor_poly)))
plugs = both(U([turn([(0, -.0105), (.0145, -.0105), (.0150, 0), (.0205, 0), (.0190, .0026), (.0125, .0030), (.0115, .0010), (0, .0010)], (x, y, fz_(x)), (0, 0, 1), 12) for x, y in drain]))
# rear end panel: closes the cabin off ahead of the bumper bar and folds back over it to the shell
endp = (box((3.86, 0, .4860), (.163, 1.166, .108)) - box((3.87, 0, .4838), (.1785, 1.1616, .108))) ^ level(.0395)
pbh, pbd = V(.5084, -.5880, .4599), V(.0380, .0306, -.0280) / np.linalg.norm((.0380, .0306, -.0280))       # where the front parking brake cable goes through the floor, with its grommet
P('floor', 'Floor pan', 'Body', [(U(slim(floor_m, 3300), endp) - cyl(pbh - pbd * .04, pbh + pbd * .04, .0125, n=20) - cyl(TOE - SHAFT * .05, TOE + SHAFT * .05, .0400, n=40), 'undercoat'), (U(plugs, turn([(.0062, -.0120), (.0120, -.0120), (.0160, -.0060), (.0160, .0060), (.0120, .0120), (.0062, .0120)], pbh, pbd, 20)), 'rubber')], ex=(0, 0, .55), fn='Ribbed steel floor. The center tunnel gives the exhaust and brake lines room.')
def hat_(st, across=False, lip=0, t=.0022, f=.013):
    """Pressed hat section with its open side welded up to the floor. st: (along, side, side, top, bottom) at each bend; across runs it from side to side; the welding flange starts at bend number lip. Returns the sheet and its hollow."""
    at = lambda u, v, z: (v, u, z) if across else (u, v, z)
    run = lambda g, i=0: U([M.hull_points([at(p[0], *q) for p in ab for q in g(*p[1:])]) for ab in zip(st[i:], st[i + 1:])])

    def sec(d):
        def g(a, b, z1, z0):
            c = min(.008, (z1 - z0) * .4)
            return [(a + d, z1), (a + d, z0 + d + c), (a + d + c, z0 + d), (b - d - c, z0 + d), (b - d, z0 + d + c), (b - d, z1)]
        return g
    core = run(sec(t))
    return U(run(sec(0)), run(lambda a, b, z1, z0: [(v, z) for v in (a - f, b + f) for z in (z1, z1 - .0018)], lip)) - core, core


zf = lambda x: fz_(x) - .008                                    # underside of the floor
XC = (.98, 1.59, 2.19)                                          # cross members; the last two also hold the tank straps


def rail_(e):
    """One side rail with its half of the cross members. e = 1 right, where it runs shallow over the fuel tank; -1 left (drawn on the right, then mirrored)."""
    zb = lambda x, z: z if e > 0 else float(np.interp(x, [2.40, 2.53], [.315, .385]))
    out_ = [(-.480, .474, .535, .517, .4115), (-.430, .493, .535, .517, .4115), (.030, .493, .535, .517, .4115), (.080, .474, .535, .517, .4115)] if e > 0 else [(-.335, .474, .535, .517, .4115), (-.285, .515, .557, .517, .4115), (-.035, .515, .557, .517, .4115), (.015, .474, .535, .517, .4115)]      # the right rail steps out round the compressor's clutch and the engine mount, the left one round the end of the gearbox
    st = [(-.770, .474, .535, .517, .4115), *out_, (.270, .474, .535, .517, .4115), (.405, .474, .535, .515, .3743), (.440, .474, .535, zf(.44), .3646), (.620, .474, .535, zf(.62), .315), (1.00, .520, .590, zf(1), .315), (1.20, .520, .590, zf(1.2), .315),
          (1.28, .520, .590, zf(1.28), zb(1.28, .350)), (2.00, .520, .590, zf(2), zb(2, .350)), (2.35, .4215, .493, zf(2.35), zb(2.35, .350)), (2.45, .4215, .500, zf(2.45), zb(2.45, .350)), (2.50, .4215, .500, zf(2.50), zb(2.50, .354)), (2.56, .4215, .500, zf(2.56), .402),
          (2.62, .4215, .500, zf(2.62), .404), (2.69, .4215, .500, zf(2.69), .404), (2.72, .4215, .479, zf(2.72), .404), (2.86, .4215, .479, zf(2.86), .404), (2.89, .4215, .500, zf(2.89), .404), (3.315, .4215, .500, zf(3.315), .404), (3.42, .492, .564, zf(3.42), .392), (3.48, .504, .576, zf(3.48), .388), (3.799, .504, .576, zf(3.799), .388)]
    r, core = hat_(st, lip=2 + len(out_))
    r += box((-.1825, .5045, .5159), (1.175, .061, .0022))         # closing plate in the engine bay, where there is no floor
    if e > 0:
        r -= box((-.200, .470, .5159), (.470, .0420, .006))
    else:
        r += ext([(-.311, .534), (-.285, .557), (-.035, .557), (-.009, .534)], .5148, .5170, 'xy')
        r -= ext([(-.336, .460), (-.336, .4725), (-.285, .5130), (-.035, .5130), (.016, .4725), (.016, .460)], .5130, .5190, 'xy') + box((-.160, .5480, .5130), (.354, .0258, .0081))      # there the shelf of the inner fender lies on the rail
    zc = [.332, .351, .351] if e > 0 else [.332] * 3
    a, k = ([.162, .205], .381) if e > 0 else ([.162, .318, .345], .3768)                        # the left side steps up over the brake lines
    ins = {.98: .522, 1.59: .522, 2.19: .500}
    cr = U([hat_([(y, x - .035, x + .035, zf(x + .035), k) for y in a[:-1]] + [(y, x - .035, x + .035, zf(x + .035), z) for y in (a[-1], ins[x])], True)[0] for x, z in zip(XC, zc)])
    cr += U([box((x, .1435, zf(x + .035) - .00125), (.070, .085, .0025)) for x in XC])                   # flange beside the tunnel
    r += cr - core
    r -= box((2.89, .52, .44), (.79, .04, .06))                                                  # no flange against the wheelhouse: the web itself is welded to it
    # rear closing plate for the bumper bar, front plate, subframe and trailing arm mounts
    r += box((3.7995, .5406, .459), (.002, .0708, .142)) - U([cyl((3.7, .540 + y, z), (3.9, .540 + y, z), .0045, n=10) for y, z in ((-.017, .5235), (.017, .5235), (0, .4365))])
    r += box((-.7685, .5018, .4843), (.003, .0654, .1457)) - U([cyl((-.8, y, z), (-.7, y, z), .0045, n=10) for y, z in ((.488, .5485), (.522, .5485), (.505, .4615))])
    # what the front frame's four corners bolt to: a doubler under the rail in front, a shelf reaching in behind, with two webs (corners: chassis.py, FB and RB_)
    r += box((FB[0], FB[1] + .005, .4135), (.070, .0600, .0040)) + box((RB_[0], RB_[1] + .065, .4135), (.0860, .1680, .0040)) + U([ext([(.476, .4135), (.476, .4720), (RB_[1] + .005, .4135)], RB_[0] + q * .031 - .0015, RB_[0] + q * .031 + .0015, 'yz') for q in (-1, 1)])
    r -= U([cyl((*q[:2], .40), (*q[:2], .43), .0065, n=12) for q in (FB, RB_)])
    pad = U(box((2.419, .6900, .38025), (.138, .217, .0135)), box((2.420, .681, .37255), (.138, .042, .0038))) - box((2.419, .6195, .3790), (.132, .070, .0111)) - box((2.419, .752, .3790), (.132, .090, .0111)) - U([cyl((2.42 + q, .683, .36), (2.42 + q, .683, .39), .0045, n=10) for q in (-.054, .054)])
    r += U(pad, box((2.3583, .5370, .38025), (.0165, .089, .0135)))
    # spring seat: a pressed tower standing on the rail, with a cup that locates the coil
    c = lambda z0, z1, q: cyl((*SPR, z0), (*SPR, z1), q, n=36)
    r += U((c(.440, .5845, .0668) - c(.43, .5814, .0650)) ^ box((SPR[0], .40, .50), (.2, .2020, .3)), c(.5814, .5845, .0668), c(.570, .5820, .0455) - c(.56, .59, .0400),
           [ext([(.512, .5835), (.600, .5835), (.600, .588), (.528, .650), (.512, .650)], x - .0013, x + .0013, 'yz') for x in (2.752, 2.828)])
    # pressed grooves that fold first in a crash, access and drain holes
    r -= U([stamp((x, .474, .464), (.014, .0024, .080), .001, 1) for x in (-.735, -.690, -.645)], [cyl((x, .46, .464), (x, .53 if e < 0 and -.3 < x < 0 else .48 if e < 0 or x > .1 else .50, .464), .013, n=16) for x in (-.40, -.18, .04 if e < 0 else .010, .22)], [cyl((x, .555, .30), (x, .555, .33 if e < 0 or x < 1.2 else .36), .010, n=14) for x in (.88, 1.10, 1.44, 1.80)],
           [cyl((x, .460 if x < 3.3 else .540, .38), (x, .460 if x < 3.3 else .540, .41), .010, n=14) for x in (2.95, 3.20, 3.62)])
    r -= cyl((.054, .655, .5078), (.054, .655, .53), .1402, n=48)                                 # the strut tower's foot laps over the rail here
    return r, core


strapb = U([U(box((1.93 + q, (y0 + .695) / 2, .38305), (.035, .695 - y0, .0079)), ext([(.0840, .3611), (.1610, .3611), (.1610, .3865), (.1585, .3865), (.1585, .3636), (.0840, .3636)], 1.9125 + q, 1.9475 + q, 'yz')) - U([cyl((1.93 + q, y, .35), (1.93 + q, y, .40), .0045, n=10) for y in (.092, .680)]) for q, y0 in ((-.36, .588), (.24, .540))])
strapb -= box((1.93, .1210, .3700), (.70, .072, .0128))
chain = lambda pts, s: U([hull(box(a, s), box(b, s)) for a, b in zip(pts, pts[1:])])
pbslot = chain([(.545, .555, .4305), (.572, .528, .4235), (.602, .496, .4085), (.665, .463, .398)], (.018, .018, .038))       # parking brake cable, left side
arch_ = U([ext([(-.1085, .37), (-.0905, .4462), (.0905, .4462), (.1085, .37)], x - .035, x + .035, 'yz', .02) - ext([(-.1075, .36), (-.0876, .4434), (.0876, .4434), (.1075, .36)], x - .05, x + .05, 'yz', .018) for x in XC]) ^ box((1.6, 0, .43), (2, .4, .091))
# rear cross member: the spare's winch bolts up to it at x 3.300
rc = outline([(3.285, zf(3.285)), (3.285, .414), (3.289, .410), (3.436, .410), (3.440, .414), (3.440, .432), (3.42, .432), (3.30, .462)])
cross = ext(rc - outline([(3.2872, .48), (3.2872, .4150), (3.2900, .4124), (3.4350, .4124), (3.4378, .4150), (3.4378, .48)]), -.470, .470, 'xz') + U([box((x, 0, z - .0009), (.014, .85, .0018)) for x, z in ((3.279, .462), (3.446, .432))])
cross = cross - U([cyl((3.300, .235 + s * .036, .40), (3.300, .235 + s * .036, .42), .0045, n=12) for s in (-1, 1)], [cyl((3.365, y, .40), (3.365, y, .42), .013, n=16) for y in (-.06, .06, -.40, .40)]) + U([cyl((3.300, .235 + s * .036, .4120), (3.300, .235 + s * .036, .4190), .0085, n=6) - cyl((3.300, .235 + s * .036, .40), (3.300, .235 + s * .036, .43), .0045, n=12) for s in (-1, 1)])
(rail_r, core_r), (rail_l, _) = rail_(1), rail_(-1)
cross -= both(core_r)
ctab = U([box((x, -.0486, .3610), (.024, .0038, .1500)) for x in (2.902, 3.048)], [box((x, -.0400, .4350), (.024, .0210, .0030)) for x in (2.902, 3.048)]) - U([cyl((x, -.06, .300), (x, -.03, .300), .0036, n=12) for x in (2.902, 3.048)])      # two tabs under the floor for the charcoal canister
rails = U(rail_r, mirror(rail_l - pbslot), strapb, arch_, cross, ctab, box((-.115, .5068, .518), (.085, .0348, .002))) - ribs
P('rails', 'Frame rails and cross members', 'Body', [(rails, 'undercoat')], ex=(0, 0, .30), fn='Pressed hat sections welded up to the floor. Subframe, rear axle, springs, fuel tank and both bumper bars mount to them.', note='Section sizes and routing are estimated around the parts they carry. The left rail steps out by 41 mm beside the gearbox: Toyota’s section of the A541E (40-1, D07436) puts the gearbox’s end 438 mm from the engine, good to 8 mm, and with the engine where it stands here a straight rail would leave no room.')
wbead = lambda y: rev([(.408, y - .012), (.412, y - .012), (.4155, y - .007), (.4155, y + .007), (.412, y + .012), (.408, y + .012)], (WHEELBASE, 0, .334), (0, 1, 0), 48)
wh = U(wellr(WHEELBASE), [wbead(y) ^ box((WHEELBASE, .7, .80), (1, .6, .50)) for y in (.58, .67, .76)], U([hull(*[cyl((WHEELBASE + r * math.cos(t), y, .334 + r * math.sin(t)), (WHEELBASE + r * math.cos(t), .505, .334 + r * math.sin(t)), w, n=8) for r in (.20, .355) for y, w in ((.4935, .0085), (.4990, .0150))]) for t in np.radians((28, 59, 90, 152))]) ^ box((WHEELBASE, .7, .87), (1, .6, .80)))
wh = wh.simplify(.0003) - spring_hole(.0668)
wh_r = wh - pipe(neck[3:], .0245, 12, smooth=False) - pipe(neck[3:14] + [-.010, .004, .0215], .0085, 8, smooth=False)
P('wheelhouses', 'Rear wheel housings', 'Body', [(U(wh_r, mirror(wh)), 'undercoat')], ex=(0, 0, .68), fn='Inner arches over the rear tires.')
fw = ext([(.335, .56), (.335, 1.075), (.343, 1.075), (.343, .565), (.447, .505), (.44, .498)], -.80, .80, 'xz') ^ level(.035)
OY, OZ = -.450, .795                                            # brake pushrod
bead = lambda y, z, L, h=.026: stamp((.3345, y, z), (.0130, L, h), .0055)
fw_r = U([bead(.565, z, .30) for z in (.655, .715, .775, .835, .895, .955)], [bead(-.655, z, .14) for z in (.655, .715, .775, .835)], [bead(-.545, z, .36) for z in (.945, .995)], [bead(.170, z, .19) for z in (.655, .705)], [bead(.06, z, .60) for z in (.895, .945, .995)],
         hull(cyl((.318, OY, OZ), (.322, OY, OZ), .068, n=32), cyl((.334, OY, OZ), (.336, OY, OZ), .086, n=32)))
ledge = rbox((.285, 0, 1.06), (.11, 1.36, .02), .006) - rbox((.284, 0, 1.0535), (.100, 1.348, .023), .004) + U([box((.285, y, 1.0590), (.104, .004, .016)) for y in np.linspace(-.54, .54, 7)])
shelf = U(box((.2325, .7120, .9650), (.206, .048, .004)), ext([(.336, .860), (.336, .966), (.130, .966), (.130, .955), (.300, .900)], .7330, .7360, 'xz'))       # cowl side, which carries the hood hinge
pipes = [(-.0514, .7205), (-.0911, .6800)]                      # heater pipes
gaps = U(cyl(TOE - SHAFT * .05, TOE + SHAFT * .05, .0400, n=40), cyl((.30, OY, OZ), (.36, OY, OZ), .0235, n=28), [cyl((.30, y, z), (.36, y, z), .0145, n=24) for y, z in pipes], rbox((.33, .307, .819), (.06, .042, .052), .005), cyl((.30, .195, .799), (.36, .195, .799), .0290, n=28),
         cyl((.30, -.3435, .847), (.36, -.3435, .847), .0065, n=16), [cyl((.30, y, z), (.36, y, z), .0045, n=12) for y in (-.50, -.40) for z in (.752, .897)], [cyl((.30, y, .605), (.36, y, .605), .0140, n=20) for y in (.10, .46)])
grom_ = U([turn([(.0095, -.002), (.0135, -.002), (.0185, .000), (.0185, .002), (.0145, .002), (.0145, .010), (.0185, .010), (.0175, .0135), (.0095, .0135)][::-1], (.3350, y, z), (1, 0, 0), 24) for y, z in pipes],
          rbox((.3402, .307, .819), (.0100, .0500, .0600), .003, 6) - rbox((.33, .307, .819), (.06, .0355, .0460), .002, 6), turn([(0, 0), (.0290, 0), (.0290, .010), (.0345, .010), (.0330, .014), (.0200, .018), (0, .018)], (.3330, .195, .799), (1, 0, 0), 30) - U([cyl((.32, y, z), (.3372, y, z), .0118, n=18) for y, z in ((.1835, .7985), (.206, .7995))]),
          turn([(.0345, -.0170), (.0560, -.0170), (.0580, -.0140), (.0520, -.0110), (.0420, -.0090), (.0398, .0100), (.0345, .0120)], TOE, -SHAFT, 40),          # seat of the steering shaft's dust seal
          
          [turn([(0, 0), (.0190, 0), (.0190, -.0020), (.0120, -.0035), (0, -.0035)][::-1], (.3350, y, .605), (1, 0, 0), 20) + cyl((.334, y, .605), (.343, y, .605), .0140, n=20) for y in (.10, .46)])
P('firewall', 'Firewall', 'Body', [(slim(U(fw, fw_r) - gaps + (ledge ^ level(.03)) + both(shelf), 1720), 'primer'), (slim(grom_, 1300), 'rubber')], ex=(0, 0, .55), fn='Separates engine from cabin and carries the pedals, brake booster and heater pipes.', note='Openings are placed to match what passes through them. The pressed ribs are estimated.')
tower = rev([(.0370, 0), (.100, 0), (.105, -.010), (.112, -.26), (.140, -.34), (.140, -.35), (.106, -.26), (.099, -.014), (.097, -.0078), (.0370, -.0078)], (.054, .655, .858), (0, 0, 1), 48)
tower -= U([cyl((.054 + .0500 * math.sin(a), .655 + .0500 * math.cos(a), .84), (.054 + .0500 * math.sin(a), .655 + .0500 * math.cos(a), .87), .0052, n=14) for a in np.radians((30, 150, 270))])        # the strut mount's hub and its three studs come up through here
apron = U(rbox((-.215, .714, .660), (.93, .010, .30), .004), rbox((-.215, .625, .513), (.93, .180, .008), .003), tower, rbox((-.22, .728, .800), (1.02, .030, .05), .010)) - cyl((.054, .655, .56), (.054, .655, .8500), .0965, n=48)
behind_lamp = both(hl) - level(.068)                           # room for the headlights: the frame passes behind them
apron = (apron ^ level(.02) - cyl((0, .54, .334), (0, 1.1, .334), .404, n=96)) - behind_lamp
apron = max(apron.decompose(), key=lambda c: c.volume())
LR('apron', 'Strut tower and inner fender', 'Body', [(apron, 'primer')], ex=(-.15, .55, .5), fn='Takes the full load of the front suspension strut into the body.')
holes = U([cyl((-.670, y, .7), (-.670, y, .9), .0055, n=14) for y in (-.262, -.231, -.158, .0, .144, .260)], [cyl((-.668, y, .7), (-.668, y, .9), .0055, n=14) for y in (.3257, -.3228)], [box((-.6965, y, .795), (.0130, .0130, .06)) for y in (.3225, -.3233)])      # the row on top, and bolt and slot of the two radiator straps
TOP_ = [(-.6565, .7700), (-.6565, .8000), (-.6595, .8030), (-.6850, .8030), (-.7030, .7870), (-.7310, .7870), (-.7310, .7630)]      # top rail from the side; its edges are read from the photo
wing_ = outline([(-.637, .404), (-.615, .432), (-.585, .470), (-.547, .516), (-.510, .566), (-.482, .613), (-.456, .655), (-.437, .690), (-.427, .709), (-.486, .709), (-.529, .636), (-.552, .595), (-.595, .530), (-.6205, .491), (-.645, .460), (-.679, .422), (-.690, .404)], .003)      # both edges are read from the photo
wing = both(ext(wing_, .7650, .7910, 'xy') - ext(off(wing_, -.0030), .7600, .7880, 'xy')) - U([cyl((x, y, .75), (x, y, .80), r, n=16) for x, y, r in ((-.494, .648, .0065), (-.517, .611, .0045))])
gap_ = lambda x, y, z, w, h, R=None: rbox((x, y, z), (.06, w, h), min(w, h) * .48, 6)              # rounded lightening hole through a face
rs = U((ext(outline(TOP_, .003), -.400, .400, 'xz') - ext(outline([(-.7282, .75), (-.7282, .7842), (-.7019, .7842), (-.6839, .8002), (-.6607, .8002), (-.6593, .7988), (-.6593, .75)]), -.396, .396, 'xz')) + U([ext(off(outline(TOP_, .003), -.0010), y - .0015, y + .0015, 'xz') for y in (-.20, .05, .29)]) - holes, wing,
       rbox((-.728, 0, .765), (.010, 1.06, .040), .003) - U([gap_(-.728, s * y, .763, .070, .018) for s in (-1, 1) for y in (.13, .24, .35)]),
       (rbox((-.745, 0, .325), (.06, 1.10, .05), .008) - rbox((-.735, 0, .325), (.066, 1.088, .0435), .005)) + U([box((-.744, y, .325), (.054, .003, .046)) for y in (-.42, -.21, 0, .21, .42)]) - U([cyl((-.735, s * .30, .34), (-.735, s * .30, .36), .009, n=18) for s in (-1, 1)], [gap_(-.77, s * y, .325, .085, .020) for s in (-1, 1) for y in (.105, .315)]),
       *[(rbox((-.745, s * .56, .483), (.035, .05, .346), .008) - rbox((-.740, s * .568, .483), (.038, .050, .336), .005)) - U([cyl((-.78, s * .562, z), (-.75, s * .562, z), .012, n=18) for z in (.445, .55)]) + rbox((-.7075, s * .56, .715), (.045, .05, .170), .008) for s in (-1, 1)],
       rbox((-.765, 0, .55), (.02, .03, .44), .006) - rbox((-.760, 0, .55), (.02, .022, .42), .003), hull(box((-.7741, 0, .735), (.0044, .104, .066)), box((-.7741, 0, .665), (.0044, .030, .02))) - U([gap_(-.7735, s * .027, .722, .020, .034) for s in (-1, 1)]), hull(rbox((-.7735, 0, .345), (.003, .09, .02), .001, 6), rbox((-.7735, 0, .405), (.003, .030, .02), .001, 6)),
       *[rbox((-.695, s * .478, .776), (.030, .180, .026), .005) for s in (-1, 1)])
P('rad_support', 'Radiator support', 'Body', [(slim((rs ^ level(.012)) - behind_lamp, 3300), 'primer')], ex=(-.95, 0, .1), fn='Front frame that locates the radiator, headlights and hood latch.', note='The row of holes on top and both edges of the slanted ends are read from the photo. The rest is estimated.')
P('headliner', 'Headliner', 'Interior', [(band(.055, .068) ^ topv(symx([(1.10, 0), (1.16, .53), (3.34, .51), (3.40, 0)]), 1.45, 1.8, .04), 'cloth_light')], ex=(0, 0, 2.42), fn='Fabric-covered roof lining.')
SX = (.51, 2.53)
sec_ = outline([(.7985, .384), (.8045, .390), (.8665, .390), (.8725, .384), (.8725, .340), (.8640, .322), (.8420, .3185), (.8420, .300), (.8375, .300), (.8375, .3185), (.8070, .322), (.7985, .334)])
sill_ = ext(sec_, *SX, 'yz') - U([ext(off(sec_, -.0022), *q, 'yz') for q in ((SX[0] - .01, SX[0] + .05), (SX[1] - .05, SX[1] + .01))])
sill_ -= U([cyl((x, .79, .356), (x, .803, .356), .016, n=20) for x in np.arange(.72, 2.45, .29)], [cyl((x, .820, .31), (x, .820, .3275), .0060, n=12) for x in (.62, 1.10, 1.58, 2.06, 2.42)], [cyl((x + d, .82, .300), (x + d, .86, .300), .0050, n=12) for x in (.80, 2.28) for d in (-.030, .030)])
sill_ += U([rbox((x, .8398, .3095), (.052, .0085, .016), .002, 6) for x in (.80, 2.28)])
sills = both(slim(sill_ ^ level(.005), 520))
P('rockers', 'Inner rocker beams', 'Body', [(sills, 'undercoat')], ex=(0, 0, .12), fn='Closed beams under the doors. The factory jacking points are along their pinch weld.')

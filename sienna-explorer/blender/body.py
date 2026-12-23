from registry import *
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
P('hood_hinges', 'Hood hinges', 'Body', [(both(U(rbox((.16, .69, .985), (.16, .012, .035), .005), cyl((.19, .68, .985), (.19, .71, .985), .010))), 'steel')],
  ex=(-.35, 0, 1.5), fn='Two steel arms that let the hood swing up toward the windshield.')
P('hood_latch', 'Hood latch', 'Body', [(U(rbox((-.775, 0, .735), (.05, .11, .07), .008), cyl((-.790, -.05, .745), (-.790, .05, .745), .006)), 'steel')],
  ex=(-1.15, 0, .55), fn='Primary latch plus safety catch, released by a cable from the driver footwell.')
P('hood_prop', 'Hood support rod', 'Body', [(pipe([(-.600, .470, .812), (-.655, .420, .812), (-.715, .34, .806), (-.7165, .05, .806), (-.7150, -.220, .806)], .0045, 8), 'steel')],
  ex=(-1.0, 0, .95), pivot=(-.600, .470, .812), tag='prop', src='pho', fn='Holds the hood open during service.', note='The photo shows the rod rising from this corner. Where it clips when stowed is assumed.')

cover_f = ((band(-.006, .012) ^ bumper_f_zone) - ext(off(skin.level(0).slice(.30), -.10), 0, .32, 'xy') - frontv(INTAKE, *FX, .015) - both(frontv(FOG, *FX, .015)))
grid = U([box((-.9, 0, z), (1, 2, .008)) for z in (.322, .345, .366)], [box((-.9, y, .345), (1, .010, .2)) for y in np.linspace(-.48, .48, 9)])
plate_f = rbox((-.957, 0, .458), (.012, .320, .092), .003)
P('bumper_f', 'Front bumper cover', 'Body', [(cover_f, 'tan'), (band(.014, .024) ^ frontv(INTAKE, *FX, .015, .01) ^ grid, 'black'), (plate_f, 'tan')],
  ex=(-1.35, 0, 0), src='der', fn='Flexible outer skin. It shapes the airflow; the metal bar behind it takes the load.', note='Overall length matches the published figure; shape and color follow the owner’s reference photo.')
P('bumper_f_bar', 'Front bumper reinforcement', 'Body', [(ext([(-.80, -.60), (-.855, -.35), (-.868, 0), (-.855, .35), (-.80, .60), (-.76, .60), (-.81, .35), (-.823, 0), (-.81, -.35), (-.76, -.60)], .455, .555, 'xy', .01), 'steel')],
  ex=(-1.12, 0, 0), fn='Steel beam that spreads a front impact into the two frame rails.')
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
liner = (liner + inner) - cyl((.054, .655, .3), (.054, .655, 1.), .092, n=48)     # splash wall toward the engine, open around the strut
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


for pid, nm, line, win, rr, hx, exx, hg, pv, a, b in (
        ('door_f', 'Front door', DOOR_F, win_f, .025, (1.462, .958), .55, 'door', (.42, .90, .9), .50, 1.50),
        ('door_s', 'Sliding door', DOOR_S, win_s, .04, (1.807, .970), 1.15, 'slide', (2.6, .92, .9), 1.70, 2.40)):
    pts = WIN_F if pid == 'door_f' else WIN_S
    dish, pull = cup(*hx)
    zone = side(line, .02, -G) - frontv(WSHIELD, .10, 1.45, .03, .006)
    shell = (((paint - dish) ^ above) + (band(.014, .05) ^ side(line, .02, -.012))) ^ zone
    clad = band(-.004, .012) ^ zone ^ below
    hole = side(pts, rr, .008)
    if pid == 'door_f':
        hole += side(SAIL_F, .008, .004)
    shell -= hole
    pocket = (band(.013, .020) ^ zone ^ cyl((hx[0], .7, hx[1]), (hx[0], 1.1, hx[1]),   .070, n=32))
    geo = [(U(shell, pocket, pull), 'paint'), (clad, 'tan'), (band(.0018, .012) ^ zone ^ (side(pts, rr, .0082) - side(pts, rr, -.005)), 'black')]
    if pid == 'door_f':
        geo.append((band(.001, .012) ^ side(SAIL_F, .008, .003), 'black'))
    fnt = 'Swings on two hinges at the A-pillar.' if pid == 'door_f' else 'Rides on three rollers: top, bottom and the track under the rear side glass.'
    nt = 'Shut lines, glass and two-tone line traced from the owner’s reference photo.'
    ex_ = (0, exx, 0)
    P(pid + '_r', nm + ', right', 'Body', geo + ([(script(1), 'chrome')] if pid == 'door_s' else []), src='pho', ex=ex_, hinge=hg + '_r', pivot=pv, fn=fnt, note=nt)
    P(pid + '_l', nm + ', left', 'Body', [(mirror(m), t) for m, t in geo] + ([(script(-1), 'chrome')] if pid == 'door_s' else []), src='pho', ex=(0, -exx, 0), hinge=hg + '_l', pivot=(pv[0], -pv[1], pv[2]), fn=fnt, note=nt)
    LR(pid + '_glass', nm + ' glass', 'Glass & lights', [(glass(win), 'glass' if pid == 'door_f' else 'privacy')], src='pho', ex=(0, exx + .28, .12), hinge=hg, pivot=pv,
       fn='Tempered side glass.' if pid == 'door_f' else 'Tempered privacy glass in the sliding door.')
    trim = (band(.052, .072) ^ side([(x, min(z, 1.070)) for x, z in line], .02, -.045))
    rest = rbox(((a + b) / 2 + .05, .805, .80), (.50, .075, .05), .02)
    LR(pid + '_trim', nm + ' inner trim', 'Interior', [(trim, 'trim_tan'), (rest, 'trim_dark')], ex=(0, exx - .24, 0), hinge=hg, pivot=pv,
       fn='Padded inner panel with armrest and speaker opening.')

MX, MZ = 0., 0.
mirror_g = rhull([(.665, .880, 1.066), (.665, 1.005, 1.072), (.665, .880, 1.158), (.665, 1.000, 1.160), (.635, 1.022, 1.095), (.635, 1.020, 1.140), (.580, .900, 1.088), (.590, .985, 1.092), (.585, .900, 1.140), (.595, .983, 1.138), (.555, .862, 1.085), (.555, .862, 1.128)], .026, 12) - box((.73, 1.0, 1.1), (.093, .5, .4))
stalk = rhull([(.630, .835, 1.052), (.630, .890, 1.060), (.560, .845, 1.052), (.575, .890, 1.075), (.61, .84, 1.10)], .016, 8)
mglass = rbox((.6825, .945, 1.114), (.004, .158, .112), .002)
up = lambda m: m.translate([0, 0, .042])
LR('mirror', 'Door mirror', 'Body', [(up(mirror_g), 'paint'), (up(stalk), 'black'), (up(mglass), 'mirror')], ex=(0, .92, .20), hinge='door', pivot=(.42, .90, .9), src='pho', fn='Outside mirror, mounted on the door sail panel.')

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
fuel_door = band(-.001, .003) ^ side([(3.24, .80), (3.24, .94), (3.37, .94), (3.37, .80)], .02)
qclad = clean((band(-.004, .012) ^ below ^ right ^ box((2.62, 1, .5), (.60, 2, .6))) - door_zone - wheel_cut - sill, 1e-6)
sillp = (band(.004, .018) ^ box((1.47, 1.18, .262), (2.05, .80, SILL_Z * 2 - .524 - .002))) - wheel_cut
q_geo = [(uni_r ^ above, 'paint'), (qclad, 'tan'), (band(.0018, .012) ^ (side(WIN_Q, .035, .0082) - side(WIN_Q, .035, -.005)), 'black'), (track, 'black'), (sillp, 'black'), (ring(WHEELBASE), 'black')]
SN = 'One-piece outer side: pillars, roof rail, rocker and rear quarter. The slot below the glass carries the sliding door.'
QN = 'Window line, sliding-door track and two-tone line traced from the owner’s reference photo.'
P('side_r', 'Body side and rear quarter, right', 'Body', q_geo, src='pho', ex=(0, 1.0, .45), fn=SN, note=QN)
P('side_l', 'Body side and rear quarter, left', 'Body', [(mirror(m), t) for m, t in q_geo], src='pho', ex=(0, -1.0, .45), fn=SN, note=QN)
P('fuel_door', 'Fuel filler door', 'Body', [(fuel_door, 'paint')], ex=(.1, 1.4, .45), fn='Small hinged flap over the fuel cap.', note='Placed on the passenger side because none is visible on the driver side of the reference photo. Please confirm on the van.')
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
P('cowl', 'Cowl panel', 'Body', [(U((band(.006, .016) ^ cowl_zone) - slats, band(.018, .021) ^ cowl_zone, tray - vents - slats, (tray ^ vents) ^ mesh, step - slats, band(.052, .055) ^ tray_z), 'black')], ex=(-.35, 0, 1.6), src='pho', fn='Plastic panel that drains rain away from the cabin air intake.', note='Slats, mesh openings and the cut-out for the brake reservoir are traced from the engine bay photo. Slat count is approximate.')
P('windshield', 'Windshield', 'Glass & lights', [(band(.002, .0075) ^ frontv(WSHIELD, .10, 1.45, .03), 'glass'), (band(.0005, .0085) ^ (frontv(WSHIELD, .1, 1.45, .03) - frontv(WSHIELD, .1, 1.45, .05, -.030)), 'black')],
  ex=(-.70, 0, 2.15), src='pho', fn='Laminated glass bonded to the body. It also stiffens the roof.')

hatch_shell = ((paint + (band(.014, .045) ^ frontv(HATCH, *RX, .03, -.012))) ^ frontv(HATCH, *RX, .03, -G)) - frontv(WIN_H, *RX, .04, .003)
plate_rec = rbox((3.905, 0, .865), (.075, .36, .19), .02)
hatch_shell -= plate_rec
P('hatch', 'Rear hatch', 'Body', [(hatch_shell, 'paint'), (rbox((3.845, 0, .990), (.05, .50, .036), .010), 'paint'), (rbox((3.862, 0, .862), (.012, .31, .155), .004), 'white')],
  ex=(1.15, 0, .15), hinge='hatch', pivot=(3.49, 0, 1.585), src='der', note='Sized to the published length, width and height, then fitted to the owner’s reference photo.', fn='One-piece lift gate, hinged at the roof and held by two gas struts.')
P('hatch_glass', 'Rear glass', 'Glass & lights', [(band(.004, .0085) ^ frontv(WIN_H, *RX, .04), 'privacy'), (band(.0025, .010) ^ (frontv(WIN_H, *RX, .04, .010) - frontv(WIN_H, *RX, .04, -.012)), 'black')],
  ex=(1.45, 0, .25), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Tempered rear glass with defroster lines.')
P('hatch_trim', 'Hatch inner trim', 'Interior', [(band(.047, .062) ^ frontv(sym([(0, .70), (.60, .70), (.61, .8), (.60, 1.075), (0, 1.075)]), *RX, .03), 'trim_tan')],
  ex=(.9, 0, .10), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Covers the latch, wiper motor and wiring.')
strut = lambda y: [(cyl((3.560, y, 1.43), (3.650, y, 1.127), .010), 'black'), (cyl((3.596, y, 1.311), (3.695, y, .97), .005), 'chrome')]
P('hatch_struts', 'Hatch gas struts', 'Body', [(both(strut(.570)[0][0]), 'black'), (both(strut(.570)[1][0]), 'chrome')], ex=(.75, 0, .35), tag='struts', fn='Pressurised gas springs that carry the weight of the hatch.')
cover_r = band(-.004, .012) ^ bumper_r_zone
P('bumper_r', 'Rear bumper cover', 'Body', [(cover_r - box((3.6, 0, .16), (.9, 3, .20)), 'tan'), (band(-.007, .002) ^ box((3.955, 0, .640), (.10, 1.30, .010)), 'black')], ex=(1.35, 0, 0), src='der', note='Sized to the published length, width and height, then fitted to the owner’s reference photo.', fn='Flexible outer skin over the rear impact beam, with a step pad on top.')
P('bumper_r_bar', 'Rear bumper reinforcement', 'Body', [(ext([(3.80, -.60), (3.86, -.35), (3.875, 0), (3.86, .35), (3.80, .60), (3.76, .60), (3.82, .35), (3.835, 0), (3.82, -.35), (3.76, -.60)], .43, .53, 'xy', .01), 'steel')], ex=(1.05, 0, 0), fn='Steel beam that spreads a rear impact into the frame rails.')

# ---- lights -----------------------------------------------------------------------------------------------------
hl = U(head_zone)
amb = ext([(-.630, .87), (-.655, .815), (-.765, .665), (-.80, .60), (-.30, .60), (-.30, .87)], .2, 1.2, 'xz')
bowl = lambda y, z, x, r: rev([(r * .25, .0), (r * .62, .018), (r * .9, .05), (r, .085), (r * 1.06, .085), (r * .95, .045), (r * .66, .010), (r * .3, -.012), (0, -.012), (0, 0)], (x, y, z), (-1, .16, 0), 36)
housing = (band(.055, .064) ^ hl) + (band(.004, .060) ^ (hl - (hl ^ hl.translate([0, .004, .004]) ^ hl.translate([0, -.004, -.004]))))
HX = skin.front_x(.640, .738)                                    # the lens face, straight ahead of the bulb
LR('headlight', 'Headlight', 'Glass & lights', [(band(.0005, .004) ^ hl, 'lens'), (housing ^ level(.004), 'reflector'), (bowl(.640, .738, HX + .050, .060) ^ level(.007) ^ hl, 'chrome'),
   (ball((HX + .034, .637, .738), .012, 16) + cyl((HX + .034, .637, .738), (HX + .056, .640, .738), .008, n=20), 'bulb'), (band(.007, .013) ^ hl ^ amb, 'amber'), (band(.005, .050) ^ hl ^ (amb - amb.translate([.006, 0, 0])), 'reflector')],
   src='pho', ex=(-1.5, .30, .25), fn='Clear headlamp and amber turn signal behind one lens.', note='Outline and amber split traced from the owner’s reference photo.')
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
P('stoplight', 'High center stop light', 'Glass & lights', [(band(.0002, .008) ^ box((3.58, 0, 1.552), (.3, .26, .022)), 'red')], ex=(1.45, 0, .55), hinge='hatch', pivot=(3.49, 0, 1.585), fn='Third brake light at the top of the hatch.')

# ---- welded inner structure -------------------------------------------------------------------------------------
arch = lambda x: U([cyl((x, .55, .334), (x, 1.2, .334), R_ARCH + .030, n=72)])
sh = band(.024, .040) - both(U(arch(0), arch(WHEELBASE), side(DOOR_F, .05, -.035), side(DOOR_S, .05, -.035), side(WIN_Q, .04, -.004))) - frontv(WSHIELD, .10, 1.45, .03, -.02) - frontv(HATCH, *RX, .04, -.03) - wheel_cut
sh = sh ^ box((2.12, 0, 1.10), (3.60, 3, 1.62)) - box((.33, 0, 1.0), (.20, 1.45, .3))
sh = U([c for c in sh.decompose() if c.volume() > 5e-5])
posts = both(U(ext([(x - .032, z) for x, z in B_CUT] + [(x + .040, z) for x, z in B_CUT[::-1]], .55, 1.0, 'xz') ^ band(.040, .085)))
bows = band(.028, .052) ^ U([box((x, 0, 1.65), (.06, 1.2, .3)) for x in (1.20, 1.68, 2.16, 2.64, 3.12)])
sh = sh - topv(symx([(1.24, 0), (1.30, .47), (3.30, .46), (3.36, 0)]), 1.50, 1.9, .06)
P('body_shell', 'Unibody shell', 'Body', [(U(sh, posts, bows), 'primer')], ex=(0, 0, 2.15), fn='The welded cage that carries every load. This van has no separate frame.')
wellr = lambda x: (cyl((x, .50, .334), (x, .86, .334), .412, n=48) - cyl((x, .4, .334), (x, 1.0, .334), .400, n=48) + (cyl((x, .50, .334), (x, .512, .334), .412, n=48))) ^ box((x, .7, .70), (1, .6, .66))
floor_poly = [(.36, .56), (.44, .50), (.62, .405), (1.0, .395), (2.45, .395), (2.62, .47), (3.30, .47), (3.42, .44), (3.86, .44)]
floor = ext(floor_poly + [(x, z - .008) for x, z in floor_poly[::-1]], -.862, .862, 'xz')
ribs = U([rbox((1.55, y, .3935), (1.55, .055, .018), .007) for y in (-.66, -.50, -.34, .34, .50, .66)] + [rbox((3.0, y, .466), (.60, .055, .018), .007) for y in (-.45, -.25, 0, .25, .45)])
tunnel = ext([(-.13, .385), (-.10, .455), (.10, .455), (.13, .385)], .55, 2.50, 'yz', .02) - ext([(-.122, .37), (-.093, .447), (.093, .447), (.122, .37)], .5, 2.6, 'yz', .02)
floor_m = (floor - ext([(-.122, .3), (-.093, .447), (.093, .447), (.122, .3)], .55, 2.50, 'yz', .02) - wheel_cut) + ribs + tunnel
floor_m = floor_m ^ level(.03) - both(cyl((WHEELBASE, .505, .334), (WHEELBASE, 1, .334), .405, n=48))
P('floor', 'Floor pan', 'Body', [(floor_m, 'undercoat')], ex=(0, 0, .55), fn='Ribbed steel floor. The center tunnel gives the exhaust and brake lines room.')
rails = both(U(rbox((-.24, .505, .465), (1.06, .062, .105), .008), ext([(.26, .515), (.26, .415), (.62, .315), (.62, .388)], .474, .536, 'xz', .004), rbox((1.55, .56, .350), (1.96, .075, .070), .008), ext([(2.45, .315), (2.45, .385), (2.66, .462), (3.80, .462), (3.80, .385), (2.70, .385)], .505, .575, 'xz', .006)))
cross = U([rbox((x, 0, .358), (.07, 1.10, .055), .008) for x in (.98, 1.60, 2.30)] + [rbox((3.42, 0, .405), (.07, 1.05, .06), .008)])
P('rails', 'Frame rails and cross members', 'Body', [(rails + cross, 'undercoat')], ex=(0, 0, .30), fn='Boxed sections welded to the floor. Lift pads and suspension mounts attach here.')
P('wheelhouses', 'Rear wheel housings', 'Body', [(both(wellr(WHEELBASE)), 'undercoat')], ex=(0, 0, .68), fn='Inner arches over the rear tires.')
fw = ext([(.335, .56), (.335, 1.075), (.343, 1.075), (.343, .565), (.447, .505), (.44, .498)], -.80, .80, 'xz') ^ level(.035)
fw_r = U([rbox((.334, y, .80), (.012, .10, .30), .006) for y in (-.55, -.18, .18, .55)])
P('firewall', 'Firewall', 'Body', [(fw + fw_r + (rbox((.285, 0, 1.06), (.11, 1.36, .02), .006) ^ level(.03)), 'primer')], ex=(0, 0, .55), fn='Separates engine from cabin and carries the pedals, brake booster and heater pipes.')
tower = rev([(.085, 0), (.100, 0), (.105, -.010), (.112, -.26), (.140, -.34), (.140, -.35), (.106, -.26), (.099, -.014), (.085, -.012)], (.054, .655, .858), (0, 0, 1), 48)
apron = U(rbox((-.215, .714, .660), (.93, .010, .30), .004), rbox((-.215, .625, .513), (.93, .180, .008), .003), tower, rbox((-.22, .728, .800), (1.02, .030, .05), .010)) - cyl((.054, .655, .56), (.054, .655, .95), .084, n=40)
behind_lamp = both(hl) - level(.068)                           # room for the headlights: the frame passes behind them
apron = (apron ^ level(.02) - cyl((0, .54, .334), (0, 1.1, .334), .404, n=96)) - behind_lamp
apron = max(apron.decompose(), key=lambda c: c.volume())
LR('apron', 'Strut tower and inner fender', 'Body', [(apron, 'primer')], ex=(-.15, .55, .5), fn='Takes the full load of the front suspension strut into the body.')
holes = U([cyl((-.695, y, .7), (-.695, y, .9), .0065, n=14) for y in (-.215, -.165, -.09, .0, .10, .165, .225)])
wing = both(U([M.batch_hull([rbox((*a, .778), (.012, .012, .026), .004) for a in q]) for q in (((-.655, .374), (-.720, .374), (-.700, .430), (-.590, .455)), ((-.590, .455), (-.700, .430), (-.545, .600), (-.490, .590)), ((-.490, .590), (-.545, .600), (-.475, .690), (-.416, .690)))]))
rs = U(rbox((-.694, 0, .778), (.074, .80, .030), .006) - holes, wing, rbox((-.728, 0, .765), (.010, 1.06, .040), .003), rbox((-.745, 0, .325), (.06, 1.10, .05), .008), *[rbox((-.745, s * .56, .483), (.035, .05, .346), .008) + rbox((-.7075, s * .56, .715), (.045, .05, .170), .008) for s in (-1, 1)], rbox((-.765, 0, .55), (.02, .03, .44), .006), *[rbox((-.695, s * .478, .776), (.030, .180, .026), .005) for s in (-1, 1)])
P('rad_support', 'Radiator support', 'Body', [((rs ^ level(.012)) - behind_lamp, 'primer')], ex=(-.95, 0, .1), fn='Front frame that locates the radiator, headlights and hood latch.')
P('headliner', 'Headliner', 'Interior', [(band(.055, .068) ^ topv(symx([(1.10, 0), (1.16, .53), (3.34, .51), (3.40, 0)]), 1.45, 1.8, .04), 'cloth_light')], ex=(0, 0, 2.42), fn='Fabric-covered roof lining.')
sills = both(rbox((1.52, .835, .345), (2.02, .075, .09), .012) ^ level(.005))
P('rockers', 'Inner rocker beams', 'Body', [(sills, 'undercoat')], ex=(0, 0, .12), fn='Closed beams under the doors. The factory jacking points are along their pinch weld.')

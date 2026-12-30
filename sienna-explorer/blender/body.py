from registry import *
from hardware import *
from cast import *
from scipy.interpolate import PchipInterpolator, RectBivariateSpline, UnivariateSpline
from front import FB, HATCH_HINGE, RB_, SHAFT, STRUT, TOE, lower
from interior import hull, lite, neck
import hood_form
import skin
from skin import band, level, WHEELBASE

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
once = lambda half: half + [(x, -y) for x, y in half[::-1] if y > 0]           # the same, for outlines that are rounded afterwards: no point twice

# ---- shut lines, windows and lamps, traced in large photos of 2001 to 2003 vans and laid on the skin (data/body_shape.json, see skin.py)
LN = skin.LINES
every = lambda k, n=2: LN[k][::n]


def calm_top(L, s=5):
    """The traced outline of the headlight, its long upper edge freed of the tremble of the hand"""
    p = np.array(L, float)
    k = np.exp(-(np.arange(-3 * s, 3 * s + 1) / s)**2 / 2)
    q = np.array([np.convolve(np.r_[c[-3 * s:], c, c[:3 * s]], k / k.sum(), 'valid') for c in p.T]).T
    w = (np.clip((p[:, 2] - .690) / .030, 0, 1) * np.clip((.740 - p[:, 1]) / .030, 0, 1) * np.clip((p[:, 1] - .440) / .020, 0, 1))[:, None]
    return [tuple(v) for v in p * (1 - w) + q * w]


xz_ = lambda k, n=2: [(x, z) for x, _, z in LN[k][::n]]
mid = lambda k, x: float(np.interp(x, *np.array(LN[k]).T))              # height of a line that runs along the van
B_CUT = [q for q in every('cut_middle') if q[1] > .326]
REAR_CUT = [q for q in every('cut_rear') if q[1] < 1.60]
SILL = [q for q in every('sill', 6) if .56 < q[0] < 2.40]
A_SIDE = [(x - .030, z + .040) for x, _, z in LN['windshield_side'][::6] if z > 1.235][::-1]        # beyond the pillar: the door reaches to the windshield
DOOR_F = [q for q in every('cut_front') if .326 < q[1] < 1.235] + A_SIDE + [(.93, 1.58)] + [q for q in every('door_top') if .99 < q[0] < 1.50] + B_CUT[::-1] + [q for q in SILL[::-1] if q[0] < 1.54]
WIN_F = every('window_front')                                            # outer edge of the black frame round glass and mirror triangle
SAIL = (.518, .534)                                                      # upright bar between the glass and the triangle that carries the mirror
ROOF_Z = [q for q in every('door_top') if q[0] > 1.55]
DOOR_S = [(x + .0070, z) for x, z in B_CUT] + ROOF_Z + [(2.545, 1.645)] + REAR_CUT[::-1] + [q for q in SILL[::-1] if q[0] > 1.60]
BAND = every('window_rear')                                              # one dark band of glass over the sliding door and the rear quarter
TAN_LINE = [(-1.3, .600)] + [q for q in every('two_tone', 3) if -.86 < q[0] < 3.74] + [(4.4, .6560)]
SILL_Z = .322
_edge = lambda y: float(np.interp(y, (0, .10, .20, .345, .376, .3835, .3868, .3903, .3935, .400, .470), (.7780, .7778, .7770, .7766, .7770, .7765, .7750, .7645, .7625, .7617, .7610)))          # height of the hood's front edge: a step of 13 mm on either side of the grille
_side_y = UnivariateSpline((-0.61, -0.6, -0.56, -0.52, -0.48, -0.44, -0.4, -0.36, -0.32, -0.28, -0.24, -0.2, -0.16, -0.12, -0.08, -0.04, 0, 0.04, 0.07, 0.0955, 0.118), (0.7025, 0.7061, 0.7140, 0.7187, 0.7216, 0.7235, 0.7253, 0.7273, 0.7297, 0.7326, 0.7356, 0.7381, 0.7399, 0.7411, 0.7419, 0.7429, 0.7446, 0.7455, 0.7430, 0.7345, 0.7230), k=4, s=0)          # seam between hood and fender: from the front photo and the brochure photo together
HOOD = symx([*[(float(skin.front_x(y, _edge(y))), y) for y in (*np.arange(0, .345, .030), .345, .360, .372, .379, .3835, .3868, .3885, .3903, .3935, .400, .412, .430, .448, .470)], (-.7190, .512), (-.6930, .540), (-.6760, .580), (-.6640, .622), (-.6540, .662), (-.6420, .688), (-.6260, .6965), (-.6130, .7014),
             *[(float(x), float(_side_y(x))) for x in np.arange(-.600, .1001, .020)], (.115, float(_side_y(.115))), (.1290, .7160), (.1400, .7060), (.1470, .6900), (.1500, .665), (.1470, .614), (.1405, .523), (.1375, .427), (.1345, .328), (.1325, .15), (.1320, 0)])
# the hood's surface, and with it where in the plan its front edge lies
HOLE = LN['headlight_opening']                                               # the hole in the sheet metal round the lamp, wider than the glass toward the grille
_top = np.array(HOLE)
FORM = hood_form.Form(np.array(HOOD[:len(HOOD) // 2], float), _top[(_top[:, 2] > .750) & (_top[:, 1] < .70)])
HOOD_AT = [(x + .012 * (x < -.70 and .392 < abs(y) < .4706), y) for x, y in HOOD]                                                               # what lies next to the hood keeps to the line on the smooth body
HOOD = [(FORM.front(abs(y), _edge(abs(y))) - .012 * float(abs(y) > .3840) if x < -.70 and abs(y) < .4706 else x, y) for x, y in HOOD]
# beside the grille the hood stands almost upright: there its lower edge is cut from the front, at its height
NECK = [(.3790, .7722), (.3850, .7718), (.3872, .7700), *[(y, _edge(y)) for y in (.3903, .3935, .400, .430, .470, .520)]]
NECK_LOW = [(y, _edge(y) - .0065) for y in (.3925, .400, .430, .480)] + [(.480, .860), (.3770, .860), (.3770, _edge(.3925) - .0065)]           # and so is the panel under it, across a gap of 6.5 mm
NECK = NECK + [(.520, .650), (.3790, .650)]
HOOD_Z = .735
COWL = symx([(.1350, 0), (.1355, .15), (.1375, .33), (.1405, .43), (.1435, .525), (.1500, .62), (.1560, .685), (.215, .735), (.345, .735), (.300, .60), (.245, .35), (.215, 0)])
WSHIELD = sym(skin.WS_HALF)
_side = [(y, z) for _, y, z in LN['hatch_side'][::4]]
HATCH = sym([(0, .5820), (.55, .5820), *skin.HATCH_LOW, (.674, .76), (.680, .84), (.684, .91), (.682, 1.0), (.678, 1.06), (.6725, 1.120), (.677, 1.150), (.692, 1.178), (.6995, 1.205)] + [q for q in _side if 1.22 < q[1] < 1.53] + [(.592, 1.545), (.578, 1.590), (.572, 1.72), (0, 1.72)])
HATCH_TOP = [(x, y) for y, x in LN['hatch_top'][::4]]                       # its seam across the roof
WIN_H = [(y, z) for y, z in every('rear_glass')]
HEADL, HEAD_N = calm_top([tuple(np.array(a) * .15 + np.array(b) * .85) for a, b in zip(LN['headlight'], HOLE)]), (-.757, .654)                          # the lamp wraps round the corner: its outline is cut straight in from there
TAILL, TAIL_N = LN['tail_side'], (.835, .550)
GRILLE = sym([(0, .624), (.330, .624), (.400, .770), (0, .770)])
INTAKE = sym([(0, .322), (.300, .320), (.440, .326), (.497, .331), (.503, .341), (.470, .376), (.442, .393), (.405, .401), (.340, .400), (.250, .399), (0, .404)])
FOG = every('fog')
FX, RX = (-1.3, .0), (3.30, 4.2)


def corner(pts, n, a=-.30, b=.12, d=0.):
    """Block cut through a corner of the van along n (x, y): pts lie on the skin; a and b are measured along n from their middle; d widens the outline."""
    n, p = np.array([*n, 0.]) / np.hypot(*n), np.array(pts, float)
    s, o = np.array([n[1], -n[0], 0.]), np.array([*p[:, :2].mean(0), 0.])
    c = outline([(float((v - o) @ s), float(v[2])) for v in p])
    return place(ext(off(c, d) if d else c, a, b, 'xz'), o, np.column_stack([s, n, (0, 0, 1)]))


wheel_cut = U([cyl((x, s * .55, z), (x, s * 1.2, z), r, n=96) for x, z, r in skin.ARCH for s in (-1, 1)])
right = box((1.5, 1.0, .9), (7, 2, 3))
wide = lambda pts: ext(pts, -1.3, 1.3, 'xz')
below = wide(TAN_LINE + [(4.4, 0), (-1.3, 0)])                                 # everything under the two-tone line
above = wide(TAN_LINE + [(4.4, 2.2), (-1.3, 2.2)])
sill = box((1.5, 0, SILL_Z - .2), (7, 3, .4))
shelf_f = skin.bumper('f')
bumper_f_zone = (U(below, shelf_f) ^ box((-.83, 0, .4), (1.16, 3, 1))) - wheel_cut

paint = band(0, .016)
both = lambda m: U(m, mirror(m))
slim = lambda m, n: lite(m.simplify(.0002), n)                # fewer triangles for stamped and molded parts


def stamp(c, s, e, k=0):
    """Pressed bead: a block whose faces across axis k are drawn in by e all round."""
    a = np.arange(3) == k
    return hull(box(c, np.array(s) - 2 * e * a), box(c, np.array(s) - 2 * e * ~a))
door_zone = both(U(side(DOOR_F, .03, G * 2), side(DOOR_S, .03, G * 2)))
hood_zone = topv(HOOD_AT, HOOD_Z - G, 1.3, .006, G * 2) - frontv(sym([(0, 1.3), (1.2, 1.3), (1.2, HOOD_Z), (0, HOOD_Z)]), .4, 1.0)
hood_zone = U(hood_zone, both(ext(NECK_LOW, -.90, -.70, 'yz')))
cowl_zone = topv(COWL, .95, 1.4, .004, 0)
ws_zone = frontv(WSHIELD, .10, 1.45, .012, .004)
cap = lambda e=0.: topv(symx([(x + e, y) for x, y in HATCH_TOP] + [(3.32 + e, 1.2), (4.3, 1.2)]), .3, 1.8, 0)
hatch_zone = frontv(HATCH, *RX, .01, G * 2) ^ cap(-G * 2)
bumper_r_zone = (below ^ box((3.61, 0, .4), (1.00, 3, 1))) - wheel_cut - hatch_zone
head_zone = corner(HOLE, HEAD_N)
def flat(q, x0, x1, h=.0010):
    """An outline in y and z with straight walls along x, looked up in a table: quick for many points"""
    s = splate(q, -1, 1, 'yz', .0002)
    lo, hi = s.lo[1:] - .045, s.hi[1:] + .045
    g = [np.arange(a, b, h) for a, b in zip(lo, hi)]
    w = s(np.column_stack([np.zeros(len(g[0]) * len(g[1])), *[k.ravel() for k in np.meshgrid(*g, indexing='ij')]])).reshape(len(g[0]), -1)
    far = float(w.max())

    def f(p, w=w, lo=lo, hi=hi, h=h, far=far):
        u, v = (np.clip(p[:, 1], lo[0], hi[0] - 2 * h) - lo[0]) / h, (np.clip(p[:, 2], lo[1], hi[1] - 2 * h) - lo[1]) / h
        i, j = np.minimum(u.astype(int), w.shape[0] - 2), np.minimum(v.astype(int), w.shape[1] - 2)
        a, b = u - i, v - j
        return (w[i, j] * (1 - a) + w[i + 1, j] * a) * (1 - b) + (w[i, j + 1] * (1 - a) + w[i + 1, j + 1] * a) * b
    return SD(f, np.r_[x0, s.lo[1:]], np.r_[x1, s.hi[1:]])


# the lamp in a frame of its own: u along it toward the side of the van, z up
_ln = np.array([*HEAD_N, 0.]) / np.hypot(*HEAD_N)
_ls, _lo = np.array([_ln[1], -_ln[0], 0.]), np.array([*np.array(HEADL, float)[:, :2].mean(0), 0.])
if _ls[1] < 0:
    _ls = -_ls
lu = lambda p: (p - _lo) @ _ls
_lt = flat([(float((np.array(v) - _lo) @ _ls), float(v[2])) for v in HEADL], -1, 1, .0008)
edge_ = lambda p: _lt(np.column_stack([np.zeros(len(p)), lu(p), p[:, 2]]))                                   # distance to the lamp's outline, inside negative
tail_zone = corner(TAILL, TAIL_N) - hatch_zone

# ---- hinged and bolted panels -----------------------------------------------------------------------------------
def hood_skin(p, t=.0034, tab=FORM.z):
    """The outer sheet of the hood (hood_form.py)"""
    s = FORM.distance(p)
    t = t + .0020 * skin._step(np.abs(p[:, 1]), .372, .392) * skin._step(-p[:, 0], .690, .715)          # where it stands almost upright beside the grille, it would get too thin to hold
    return np.maximum(np.maximum(np.maximum(s, -(s + t)), np.maximum(np.maximum(-.825 - p[:, 0], p[:, 0] - .170), np.abs(p[:, 1]) - .765)), .690 - p[:, 2])


def under_front(p, tab=FORM.z):
    """What lies more than 1.8 mm below the front edge of the hood: there the sheet is folded thin"""
    return np.maximum(FORM.distance(p) + .0018, np.maximum(np.maximum(-.825 - p[:, 0], p[:, 0] + .728), np.maximum(np.abs(p[:, 1]) - .3800, .695 - p[:, 2])))


def hood_mesh(p):
    """Longest edge at each point of the side that shows: short on the narrow band beside the crease and where the hood rolls down in front, long on the calm middle"""
    d = np.abs(np.abs(p[:, 1]) - FORM.middle.c.y(np.clip(p[:, 0], FORM.middle.c.x0, .14)) - .010)
    fine = np.minimum(np.where(d < .020, .0042, np.where(d < .045, .0100, .0240)), np.where(p[:, 0] < -.64, .0120, 1.))
    return np.where(FORM.distance(p) > -.0009, fine, 1.)


_hs = SD(hood_skin, (-.8359, -.7757, .6789), (.180, .775, 1.170))              # an uneven start: on the even one a grid point fell so unluckily that a pinhole stayed
hood = ((lite(cast(_hs, .0026, .00006), 90000) - cast(SD(under_front, (-.835, -.530, .685), (-.720, .530, .890)), .0026, .00008)) ^ topv(HOOD, HOOD_Z, 1.3, .006)) - both(U(corner(HOLE, HEAD_N, d=.0022), ext(NECK, -.90, -.68, 'yz')))
hood_in = (band(.019, .034) ^ topv(HOOD, HOOD_Z + .01, 1.3, .02, -.05)) - U([topv([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .7, 1.3, .03)
          for x0, x1 in ((-.70, -.42), (-.36, -.06)) for y0, y1 in ((-.56, -.22), (-.17, .17), (.22, .56))])
hood_in -= U(both(corner(HOLE, HEAD_N, d=.0040)), box((-.80, 0, .8), (.21, 2, .3)), cyl((-.632, .195, .7), (-.632, .195, .9), .052, n=40))      # clear of the lamps, of the support rod and of the radiator's cap
P('hood', 'Hood', 'Body', [(hood, 'paint'), (hood_in, 'paint_in')], true={0: (_hs, hood_mesh)}, ex=(-.55, 0, 1.75), hinge='hood', pivot=(.19, 0, 1.03),
  src='der', note='Outline and both creases are measured in a large photo of the same model; the creases agree with Toyota’s drawing of the hood. The middle between them is spanned evenly; how much it bulges near the front is carried on from farther back.', fn='Covers the engine bay. Hinged at the windshield end; the inner frame stops it from fluttering.')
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

slit = lambda pts, h=.0036: ext([(x, z + h / 2) for x, z in pts] + [(x, z - h / 2) for x, z in pts[::-1]], -1.2, 1.2, 'xz') ^ band(-.02, .0022)      # shallow groove along a line
sleeve = lambda pts, a, b, w=.0032, z=FX: band(a, b) ^ (frontv(pts, *z, 0, .0002) - frontv(pts, *z, 0, -w))                                   # wall that makes an opening look as thick as it is

# ---- bumper covers: molded skins, drawn on a finer grid than the body so that their edges are round. One half, mirrored
SKINT = .0034                                                    # thickness of the plastic
smooth_ = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
line_ = lambda name, *extra: np.array(sorted([*extra, *[q[:2] for q in every(name, 3)]])).T
GRF, GRR = line_('groove_front', (-1.0, .5190), (-.93, .5195)), np.array([(3.10, .6110), (3.2308, .6161), (3.27, .6165), (3.45, .6225), (3.61, .6285), (3.68, .6225), (3.746, .6193), (3.80, .6185)]).T


class Last:
    """Remembers one result; not part of what a shape is made of (cast._sig)"""
    p = d = None


def hull_plate(q, z0, z1, e):
    """A flat piece lying on its back, its upper edge broken by e"""
    o = outline(q)
    return ext(o, z0, z1 - e, 'xy') + ext(off(o, -e * .5), z1 - e - .0001, z1 - e * .45, 'xy') + ext(off(o, -e), z1 - e * .5, z1, 'xy')


def upright(k, key=skin._KEY):
    """How deep a point lies behind the upright skin of a bumper, whatever its height"""
    last = Last()

    def f(p, k=k, key=key):
        if last.p is not p:                                                      # several shapes ask for the same points one after another
            last.p, last.d = p, skin.bumper_side(k, *p.T)
        return last.d
    return f


def molded(k, lo, hi, groove, step=.0021, key=skin._KEY):
    """The bumper as a solid, its band above the groove 2 mm prouder than what lies below; toward the wheel the step runs out"""
    def f(p, k=k, g=groove, step=step, key=key):
        q = p[:, 2] - np.interp(p[:, 0], *g)
        run = 1 - smooth_(p[:, 0], -.47, -.36) if k == 'f' else smooth_(p[:, 0], 3.228, 3.34)
        return skin.FIELD[k](*p.T) - step * run * smooth_(q, -.0012, .0010) * (1 - smooth_(q, .045, .085))
    return SD(f, lo, hi)


def skinned(s, deep, k, lip, cx, cz, rad, under, groove):
    """A solid turned into a skin: walls also stand in its openings, as far back as deep. lip: how far the edges above and below turn in; under: height of the lower edge"""
    top = lambda p, k=k: np.interp(p[:, 0], *skin._TONE) - .012 if k == 'f' else np.where(np.abs(p[:, 1]) < .60, .566, np.interp(p[:, 0], *skin._TONE) - .012)
    d = upright(k)

    def f(p, t=SKINT, k=k, g=groove):
        o, h = s(p), d(p)
        t = t + .0026 * np.exp(-((p[:, 2] - np.interp(p[:, 0], *g)) / .0075)**4)          # thicker behind the groove, so that it does not cut through
        if k == 'r':                                                              # above the bulge the skin lies on the body, not on the bulge
            h = np.where(p[:, 2] > .566, skin._fi['b'](p), h)
        a = np.maximum(np.maximum(o, -(o + t)), -.0100 - p[:, 1])                 # a little past the middle, where it is cut and mirrored
        a = np.maximum(a, -h - deep)
        tip = .055 - .043 * smooth_(p[:, 0], -.74, -.64) if k == 'f' else .018       # in front it reaches under the grille; at the back and beside the wheels it stops before the shell behind
        a = np.maximum(a, np.minimum(p[:, 2] - top(p), -h - tip))                # upper and lower edge turn in a little way, the rest is open
        a = np.maximum(a, np.minimum(under + .012 - p[:, 2], -h - lip))
        rho = np.hypot(p[:, 0] - cx, p[:, 2] - cz)
        a = np.maximum(a, rad - rho)
        edge = np.maximum(np.maximum(np.maximum(np.abs(rho - rad - t / 2) - t / 2, o), -h - .014), p[:, 2] - top(p))          # and the edge at the wheel
        return np.minimum(a, edge)
    return SD(f, s.lo, s.hi)


INNER = np.array([(.3257, .5668), (.3705, .5427), (.4091, .5141), (.43, .4990)]).T          # inner end of the fog lamp's recess: height, y. From there its floor falls away outward
floor_ = lambda p: np.clip((p[:, 1] - np.interp(p[:, 2], *INNER)) * 1.25, 0, .040)
RIBY, RIBD = (0, .146, .292), np.array([(.300, .072), (.325, .0615), (.394, .033), (.43, .020)]).T          # the five ribs, and how deep their front edges stand at each height: three of them measured, they agree to 1 mm
if_, ff_ = flat(INTAKE, -1.10, -.60), flat(FOG, -1.10, -.55)
side_f = upright('f')
ribs_ = [SD(lambda p, y=y: np.maximum(np.maximum(np.abs(p[:, 1] - y) - .0040 - np.clip(-side_f(p) - .03, 0, .06) * .03, if_(p) - .0045), np.maximum(side_f(p) + np.interp(p[:, 2], *RIBD), -side_f(p) - .084)), (-.95, y - .012, .30), (-.76, y + .012, .42)) for y in RIBY]


def front_(step):
    """The front cover: flat pad for the plate (its face ends the van's published length of 4,930), intake, fog lamp recess, then hollowed out, then the ribs"""
    b = join(molded('f', (-.965, -.014, .245), (-.200, .925, .630), GRF, step), sbox((-.9230, 0, .4715), (.0340, .330, .0930), .0050), k=.0045)
    b = cut(b, SD(lambda p: np.maximum(if_(p), -side_f(p) - .096), if_.lo, if_.hi), SD(lambda p: np.maximum(ff_(p), -(side_f(p) + floor_(p)) * .75), ff_.lo, ff_.hi), k=.0075)
    return join(skinned(b, .084, 'f', .016, *skin.ARCH[0], .262, GRF), ribs_, k=.0040)


cf = front_(.0021)
seam_ = lambda line, x0, x1, h=.0036: ext([(x, z + h / 2) for x, z in line if x0 <= x <= x1] + [(x, z - h / 2) for x, z in line[::-1] if x0 <= x <= x1], 0, 1.3, 'xz')          # the groove itself, in the corner of the step
cover_f = both((lite(cast(cf, .0020, .00012), 46000) ^ box((-.6, .75, .4), (1, 1.5, 1))) - (seam_([(x, z - .0003) for x, z in GRF.T.tolist()], -1.1, -.366) ^ (skin.bumper('f', .012) - skin.bumper('f', -.0026))))
void_ = lambda q, a, b, e: (skin.bumper('f', -a) - skin.bumper('f', -b)) ^ frontv(q, *FX, 0, e)
FOGL_ = [(.6060, .4020), (.7220, .4035), (.7290, .3960), (.7280, .3760), (.7200, .3560), (.7060, .3440), (.6800, .3400), (.6420, .3400), (.6240, .3450), (.6130, .3580), (.6070, .3780)]          # outline of the fog lamp
FOGV = [(.5400, .4070), (.7230, .4080), (.7340, .4000), (.7360, .3850), (.7300, .3580), (.7180, .3430), (.7000, .3360), (.5980, .3330), (.5830, .3400), (.5665, .3705)]          # the black insert of the recess: it ends at the slanted edge of the ramp
finsert = slim(void_(FOGV, .0330, .0365, -.0006) ^ box((-.7, .66, .37), (.5, .4, .2)) ^ (box((-.7, .66, .37), (.5, .4, .2)) - frontv(FOGL_, *FX, 0, .0032)), 700)          # with an opening for the lamp
arc_ = lambda d: [(skin.front_x(abs(y), .345, d), y) for y in np.linspace(-.545, .545, 45)]
dark_f = ext(arc_(.0850) + arc_(.0890)[::-1], .28, .46, 'xy') ^ frontv(INTAKE, *FX, 0, .006)          # back wall of the intake
P('bumper_f', 'Front bumper cover', 'Body', [(cover_f, 'tan'), (dark_f + both(finsert), 'black')],
  true={0: (front_(0.), lambda p: np.where((np.abs(p[:, 1]) < .185) & (np.abs(p[:, 2] - .4715) < .064) & (p[:, 0] < -.905), .0080, 1.))}, ex=(-1.35, 0, 0), src='pho', fn='Flexible outer skin. It shapes the airflow; the metal bar behind it takes the load.', note='Shape, groove, openings and the pad for the plate are measured in large photos of the same model; the five ribs, their depth too. The overall length is the published one.')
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
# ---- grille: one opening with a rolled rim, two rounded bars set back in it, four fins behind them, and the emblem on a base of its own. All of it measured in a photo flattened to a straight-on view
OPEN = sym([tuple(q) for q in catmull([(0, .6450), (.120, .6455), (.225, .6468), (.280, .6512), (.310, .6635), (.333, .6860), (.354, .7180), (.3770, .7570)], 8)] + [(.3725, .7690), (.3700, .8000), (0, .8000)])
BARS = [(((0, .7255), (.150, .7262), (.280, .7290), (.336, .7325), (.355, .7365), (.370, .7450), (.377, .7570), (.42, .80)), ((0, .7592), (.300, .7588), (.377, .7575), (.42, .7570))),
        (((0, .6665), (.150, .6685), (.250, .6712), (.300, .6740), (.322, .6795), (.338, .6900), (.349, .7040), (.40, .76)), ((0, .7012), (.150, .7030), (.300, .7050), (.349, .7052), (.40, .7050)))]          # lower and upper edge of each bar (y, z)
FINS = (.0755, .2270)
hull_b = lambda p, key=skin._KEY: skin.FIELD['b'](*p.T)


def round_(u, v, r):
    """Where two faces meet, rounded by r"""
    return np.hypot(np.maximum(u + r, 0), np.maximum(v + r, 0)) + np.minimum(np.maximum(u, v) + r, 0) - r


def rim_(q, hull, k=.030, t=.0030, deep=.026):
    """The painted panel with the opening q; the metal rolls inward round it"""
    o2 = flat(q, -1.00, -.60)

    def f(p):
        s, h = hull(p), o2(p)
        e = -np.maximum(h, -s - .060)
        m = np.maximum(k - np.abs(s - e), 0) / k
        a = np.maximum(s, e) + m**3 * k / 6                                      # cubic, so that lamps mirror without a break where the roll begins
        g = np.column_stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]])
        e = np.minimum(-edge_(g), s + .060)                                      # and it rolls in round the headlight
        m = np.maximum(.018 - np.abs(a - e), 0) / .018
        a = np.maximum(a, e) + m**3 * .018 / 6
        box_ = np.maximum(np.maximum(p[:, 0] + .567, np.abs(p[:, 1]) - .872), np.abs(p[:, 2] - .6915) - .1015)
        return np.maximum(np.maximum(np.maximum(a, -(a + t)), -s - deep), box_)
    return SD(f, (-.90, -.880, .585), (-.560, .880, .800)), o2


def bar_(low, up, o2, hull, front=.0030, r=.0170, t=.0030, deep=.022, n=2.7):
    """One bar: its section is an oval flattened toward a rectangle (n), so that light runs over it without a break; open at the back"""
    g = np.linspace(0, .42, 421)
    lo, hi = [np.array([g, PchipInterpolator(*np.array(q).T)(g)]) for q in (low, up)]

    def f(p):
        y, s = np.abs(p[:, 1]), hull(p)
        a, b = np.interp(y, *lo), np.interp(y, *hi)
        k = np.maximum((b - a) / 2, .0004)
        a = ((np.abs((p[:, 2] - (a + b) / 2) / k)**n + np.maximum((s + front + r) / r, 0)**n)**(1 / n) - 1) * np.minimum(k, r)
        a = np.maximum(a, o2(p) - .005)
        return np.maximum(np.maximum(a, -(a + t)), -s - deep)
    return SD(f, (-.90, -.40, min(lo[1]) - .002), (-.70, .40, .775))


def oval_(u, v, a, b, c=0.):
    """Distance to an ellipse, near enough at its edge"""
    q = np.hypot(u / a, (v - c) / b) + 1e-9
    return q * (q - 1) / np.maximum(np.hypot(u / a**2, (v - c) / b**2), 1e-6)


def mark(w, base, high, dome=0., foot=-.003, n=96):
    """Toyota's three ovals, w wide, as rounded strokes. base: height of the edges, high: how much the middle of a stroke stands above them; dome: how much the whole mark bulges"""
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    s = np.array([0, .05, .13, .26, .40, .60, .74, .87, .95, 1])
    out = []
    for up, (a, b, c), (a1, b1, c1) in ((1, (.500, .3140, 0), (.434, .2680, 0)), (.88, (.392, .1530, .1500), (.336, .0990, .1610)), (.72, (.116, .2900, .0100), (.060, .2320, .0130))):
        o, i_ = [np.column_stack([x * np.cos(q), z + y * np.sin(q)]) * w for x, y, z in ((a, b, c), (a1, b1, c1))]
        rows = []
        for k in s:
            p = o + (i_ - o) * k
            rows.append(np.column_stack([p, base + high * up * np.minimum(1, 1.2 * np.sqrt(1 - (2 * k - 1)**2)) - dome * (p**2).sum(1)]))
        rows = [np.column_stack([o, np.full(n, foot)])] + rows + [np.column_stack([i_, np.full(n, foot)])]
        m = len(rows)
        g = np.arange(m * n).reshape(m, n)
        A, B, C, D = [x.ravel() for x in (g, np.roll(g, -1, 1), np.roll(np.roll(g, -1, 0), -1, 1), np.roll(g, -1, 0))]
        f = np.vstack([np.column_stack([A, B, C]), np.column_stack([A, C, D])])
        e = solid(np.vstack(rows), f)
        out.append(e if e.volume() > 0 else solid(np.vstack(rows), f[:, ::-1]))
    return U(out)


EZ, EW, EB = .7085, .1060, .0085                                 # emblem: height above the ground, width, how far its base stands out
eu = V(skin.front_x(0, EZ + .035) - skin.front_x(0, EZ - .035), 0, .070)
eu = eu / np.linalg.norm(eu)
EF = np.column_stack([(0, -1, 0), eu, np.cross((0, -1, 0), eu)])                   # it leans with the nose
E0 = V((skin.front_x(0, EZ + .035) + skin.front_x(0, EZ - .035)) / 2, 0, EZ)


def base_(p):
    q = (p - E0) @ EF
    k = np.clip(1 - q[:, 2] / EB, 0, 1.6)
    return np.maximum(round_(oval_(q[:, 0], q[:, 1], EW / 2 + .0012 + .0050 * k, EW * .314 + .0012 + .0050 * k), q[:, 2] - EB + 1.2 * (q[:, 0]**2 + q[:, 1]**2), .0022), -q[:, 2] - .012)


def grille_(hull):
    rim, o2 = rim_(OPEN, hull)
    a = join(rim, [bar_(*b, o2, hull) for b in BARS], k=.0060)
    return join(a, SD(base_, E0 - (.022, .066, .045), E0 + (.022, .066, .045)), k=.0070)


gr_ = grille_(hull_b)
_gy = np.linspace(0, .84, 43)
_gz = np.linspace(.62, .76, 8)
_gb = np.array([[float(skin.calm(np.array([[skin.front_x(y, z), y, z]]))[0]) for z in _gz] for y in _gy])
hull_c = lambda p, s=RectBivariateSpline(_gy, _gz, _gb, s=1e-5): skin.calm(p) - s.ev(np.abs(p[:, 1]), np.clip(p[:, 2], .62, .76))          # the calmed skin, moved back to where the real one lies
surround = (lite(cast(gr_, .0016, .00005), 70000) ^ ext([(-1.2, .55), (-1.2, .845), (-.573, .845), (-.573, .55)], -1, 1, 'xz') ^ above) - both(head_zone) - hood_zone - skin.bumper('f', .0025)
surround -= both(box((-.6100, .7300, .8550), (.0900, .1400, .0700)))                    # above the lamp the fender goes on to its tip
surround = U([c for c in surround.decompose() if c.volume() > 2e-5])
fin_ = U([rbox((skin.front_x(y, z) + .0100 + .0100, s * y, z), (.0200, .0024, h), .0008, 4) for y in FINS for s in (-1, 1) for z, h in ((.7625, .0170), (.7140, .0320), (.6580, .0360))])
shade = (band(.0290, .0310) ^ frontv(sym([(0, .624), (.330, .624), (.385, .7450), (0, .7450)]), *FX, .012)) - box((-.785, 0, .7350), (.060, .125, .0800))          # with room for the latch of the hood
shade += band(.0135, .0155) ^ frontv(sym([(0, .7602), (.3735, .7602), (.3700, .7725), (0, .7725)]), *FX, 0)
chrome_ = place(mark(EW, EB + .0012, .0026, 1.2, EB - .0030), E0, EF)
plate_e = place(lite(cast(SD(lambda p: np.maximum(np.maximum(oval_(p[:, 0], p[:, 1], EW * .485, EW * .300), p[:, 2] - EB - .0009 + 1.2 * (p[:, 0]**2 + p[:, 1]**2)), EB - .0045 - p[:, 2]), (-EW * .49, -EW * .31, EB - .005), (EW * .49, EW * .31, EB + .0015)), .0008, .00006), 1500), E0, EF)
P('grille', 'Grille and front panel', 'Body', [(surround, 'paint'), (U(fin_, shade), 'black'), (chrome_, 'chrome'), (plate_e, 'black')], true={0: grille_(hull_c)},
  ex=(-1.62, 0, .12), src='pho', fn='Lets air reach the radiator.', note='Opening, bars, fins and emblem are measured in a large photo of the same model. How round the edges are is by eye, and the dark plate behind the fins stands in for the shade there.')

CUT_LOW = [q for q in every('cut_front') if SILL_Z < q[1] < 1.262]
fz = side([(-1.0, .55), (-1.0, .80), (-.80, 1.3), (.3960, 1.306)] + [(x - .0050, z) for x, z in CUT_LOW[::-1]] + [(.20, SILL_Z), (.20, .55)], .0)
f_tip = both(box((-.6100, .7300, .8550), (.0900, .1400, .0700)))                                # above the lamp the fender goes on to its tip
fender = (paint ^ fz) - skin.bumper('f', .0025) - hood_zone - cowl_zone - ws_zone - wheel_cut - head_zone - bumper_f_zone - (box((-.873, 0, .7), (.60 + G, 3, .29)) - f_tip) - (band(.0045, .02) ^ topv(HOOD, HOOD_Z, 1.3, .006, .016))          # thin where it meets the hood
sail_f = side(WIN_F, 0) ^ fz                                              # the black triangle at the mirror begins on the fender
fender -= side(WIN_F, 0, .0010)
fclad = (band(-.0015, .012) ^ fz ^ below ^ box((.40, .9, .45), (.40, 1, .5))) - wheel_cut
STEP = [(x, z) for x, z in every('step_line', 5)]
STEP = [(STEP[0][0] - .10, STEP[0][1] - .003)] + STEP + [(STEP[-1][0] + .02, STEP[-1][1] + .001)]
fclad -= slit(STEP)
LR('fender', 'Front fender', 'Body', [(fender ^ above, 'paint'), (fclad, 'tan'), (band(-.0010, .010) ^ sail_f, 'black')], ex=(-.35, 1.15, .1), src='pho', fn='Bolted outer panel over the front wheel. Replaceable without cutting.', note='Outline and wheel opening are measured in large photos of the same model.')
liner = (cyl((0, .60, .334), (0, .885, .334), .402, n=64) - cyl((0, .5, .334), (0, 1.0, .334), .394, n=64)) ^ box((0, .75, .72), (1, .5, .92))
ring = lambda i: (lambda x, z, e: (cyl((x, .6, z), (x, 1.2, z), e + .017, n=96) - cyl((x, .5, z), (x, 1.3, z), e + .0005, n=96)))(*skin.ARCH[i]) ^ band(.0162, .0450) ^ box((skin.ARCH[i][0], .9, .75), (1.1, 1, .86))
inner = (cyl((0, .600, .334), (0, .604, .334), .402, n=96) - cyl((0, .5, .334), (0, .7, .334), .300, n=96)) ^ box((0, .75, .72), (1, .5, .92))
liner += inner
for x0, x1, z0, y in ((-.345, -.222, .5400, .6240), (-.1480, .1000, .6680, .6340)):      # two pockets, for a corner of the battery and for the case of the air cleaner; the tire does not reach that high
    k = lambda e: box(((x0 + x1) / 2, (.55 + y) / 2 - e / 2, (z0 + 1) / 2), (x1 - x0 - 2 * e, y - .55 - e, 1 - z0 - 2 * e))
    liner = (liner - k(.004)) + ((k(0) - k(.004)) ^ cyl((0, .600, .334), (0, .700, .334), .402, n=96))
liner -= cyl((.054, .655, .3), (.054, .655, 1.), .100, n=48)                    # splash wall toward the engine, open around the strut
liner ^= skin.level(.0162)                                    # the bumper and sill curve in ahead of and behind the wheel
LR('liner_f', 'Front wheel liner', 'Body', [(liner + ring(0), 'black')], ex=(-.12, .85, .45), fn='Plastic splash guard between the tire and the engine bay.')

gap_line = lambda d: ext([(x + d, z) for x, z in REAR_CUT] + [(REAR_CUT[-1][0] + d - .012, 1.70)] + [(5, 1.70), (5, .3)], *SIDE_Y, 'xz')      # everything behind the seam between the two dark windows
ahead = box((SAIL[1] - 2, .7, 1), (4, 1.2, 2))                           # everything in front of the glass of the front door
win_f = side(WIN_F, 0, -.0240) - ahead                                   # glass inside its black frame
win_s, win_q = side(BAND, 0, -.0010) - gap_line(-.0050), side(BAND, 0, -.0010) ^ gap_line(.0050)
glass = lambda z, a=.005: band(a, a + .0045) ^ z


def cup(x, z):
    """Door handle: a long grip on a plate, with a round hollow behind it for the fingers. x, z: middle of the hollow."""
    hw = lambda b: float(skin.half_width(np.array(x), np.array(b)))
    y, lean = hw(z), math.atan2(hw(z - .02) - hw(z + .02), .04)
    dish = ball((x, y + .103 * math.cos(lean), z + .103 * math.sin(lean)), .1190, 72)
    R = rot('x', math.degrees(lean))
    at = lambda u, d, w: V(x, y, z) + R @ V(u, d, w)
    grip = cut(join(sbox(at(.0080, .0035, .0010), (.2400, .0150, .0470), .0070, R), sbox(at(.0060, .0060, .0010), (.1180, .0190, .0380), .0085, R), k=.008), k=.0015)
    grip = lite(cast(grip, h=.0025, tol=.0003), 1100)
    for u in (-.0545, .0665):                                             # the lines where the grip leaves the plate
        grip -= rbox(at(u, .0150, .0010), (.0013, .0060, .0390), .0004, 3, R=R)
    return dish, grip, U(cyl(at(.0980, .0060, 0), at(.0980, .0118, 0), .0062, n=24), rbox(at(.0980, .0118, 0), (.0016, .0012, .0075), .0003, 3, R=R))


GLY = {'S': [[(.8, .85), (.5, 1), (.15, .85), (.2, .6), (.75, .4), (.8, .15), (.5, 0), (.1, .15)]], 'I': [[(.5, 0), (.5, 1)]], 'E': [[(.85, 0), (.15, 0), (.15, 1), (.85, 1)], [(.15, .5), (.7, .5)]],
       'N': [[(.1, 0), (.1, 1), (.9, 0), (.9, 1)]], 'A': [[(.05, 0), (.5, 1), (.95, 0)], [(.22, .36), (.78, .36)]]}


def script(sgn):
    """The name, pressed into the cladding of the sliding door."""
    out = []
    for i, ch in enumerate('SIENNA'):
        cx = [0, 1.22, 1.62, 2.82, 4.10, 5.38][i]
        for st in GLY[ch]:
            p = []
            for u, v in st:
                w = (cx + (u if ch != 'I' else .1) + v * .30) * .0612
                x, z = (2.050 + w if sgn < 0 else 2.446 - w), .5165 + v * .040 + (.004 if sgn < 0 else -.004) * (w - .2)
                p.append((x, sgn * (float(skin.half_width(np.array(x), np.array(z))) - .0002), z))
            out.append(pipe(p, .0036, 8, 3, smooth=ch == 'S'))
    return U(out)


SPF = (.615, .530)                                                     # middle of the front speaker, x and z
# ---- inside the front doors. The regulator's proportions are read off Toyota's drawing of 69802-08010 (one unit of the drawing is 2.38 mm, which makes it fit its box of 30.9 inches)
dp = lambda x, z, d: V(x, float(skin.half_width(np.array(x), np.array(z))) - d, z)           # point at depth d under the skin of the side
slab = lambda pts, d0, d1, e=.004: band(d0, d1) ^ side(pts, e)                               # sheet that follows the skin, between two depths
rec = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
LIFT = rec(.780, 1.440, 1.028, 1.100)                                  # the glass goes on below the window's edge, down to the lift rail
LOCK = (1.5420, .8950)
SILL_TOP = .4050                                                       # the inner half of a door ends above the sill and the edge of the floor
toe_ = [(.30, .30), (.74, .30), (.74, SILL_TOP), (.655, SILL_TOP), (.430, .5200), (.30, .5200)]                                     # and clears the corner of the toe board
roof_in = box((1.6, 0, 1.75), (4, 1.150, .560))                          # the roof between the doors' upper seams
door_in = lambda line, e=0.: side(line, .03, -.0400 - e) - box((1.6, 0, 1.75), (4, 1.200, .560)) - box((1.5, .85, (SILL_TOP + e) / 2), (4, 1, SILL_TOP + e)) - ext(off(outline(toe_), e) if e else outline(toe_), *SIDE_Y, 'xz')      # the inner half steps in from the outer skin, so that it goes into the frame of the body
cavity = (slab(DOOR_F, .0040, .0475, .03) ^ door_in(DOOR_F, .0045) ^ box((1, .85, .5), (4, 1, 1.104))) + (band(.0040, .0180) ^ side(DOOR_F, .03, -.040) ^ box((1, .85, .5), (4, 1, 1.104)))
cavity = cavity - (ext(outline([(1.300, .900), (1.300, .990), (1.350, 1.015), (1.490, 1.015), (1.556, .985), (1.556, .910), (1.490, .880), (1.350, .880)], .02), .7, 1.1, 'xz') ^ band(-.02, .0235)) + slab(LIFT, .0032, .0475)
cavity += slab(rec(1.5200, 1.5665, .8430, .9470), .0235, .0475) + slab(rec(1.5440, 1.6300, .8870, .9030), .0270, .0520, .002) + slab(rec(1.5300, 1.5665, .8050, .8500), .0235, .0475)      # pocket and mouth of the lock
cavity += slab(rec(.955, 1.400, .560, .765), .0400, .0520, .04) + slab(rec(.742, .852, .690, .800), .0400, .0520, .02)             # openings in the inner panel, for the hands and for the motor
for pid, nm, line, win, rr, hx, exx, hg, pv, a, b in (
        ('door_f', 'Front door', DOOR_F, win_f, .025, (1.4180, .9460), .55, 'door', (.42, .90, .9), .50, 1.50),
        ('door_s', 'Sliding door', DOOR_S, win_s, .04, (1.7620, .9580), 1.15, 'slide', (2.6, .92, .9), 1.70, 2.40)):
    dish, pull, key = cup(*hx)
    zone = side(line, .02, -G) - roof_in - frontv(WSHIELD, .10, 1.45, .012, .006)
    shell = (((paint - dish) ^ above) + (band(.014, .0225) ^ side(line, .02, -.012)) + (band(.0220, .05) ^ door_in(line))) ^ zone
    clad = (band(-.0015, .012) ^ zone ^ below) - slit(STEP)
    shell -= side(WIN_F, 0, .0010) if pid == 'door_f' else side(BAND, 0, .0012)
    if pid == 'door_f':
        shell -= cavity
        shell -= cyl((SPF[0], .60, SPF[1]), (SPF[0], float(skin.half_width(np.array(SPF[0]), np.array(SPF[1]))) - .0150, SPF[1]), .0700, n=40) + cyl((SPF[0], .60, SPF[1]), (SPF[0], float(skin.half_width(np.array(SPF[0]), np.array(SPF[1]))) - .0440, SPF[1]), .0920, n=40)      # room for the speaker in the door's frame, its rim let in
    pocket = (band(.013, .020) ^ zone ^ cyl((hx[0], .7, hx[1]), (hx[0], 1.1, hx[1]),   .070, n=32))
    frame_ = (band(-.0010, .0120) ^ zone ^ side(WIN_F, 0)) - win_f - (slab(LIFT, .0032, .0475)) if pid == 'door_f' else (band(.0040, .0120) ^ zone ^ (side(BAND, 0) - win_s)) + (band(.0068, .0120) ^ (win_s - side(BAND, 0, -.030)))
    geo = [(U(shell, pocket, pull), 'paint'), (clad, 'tan'), (frame_, 'black')]
    if pid == 'door_f':
        geo.append((key, 'steel'))
    fnt = 'Swings on two hinges at the A-pillar.' if pid == 'door_f' else 'Rides on three rollers: top, bottom and the track under the rear side glass.'
    nt = 'Shut lines, glass, handle and the line between the two colors are measured in two large photos of the same model, one from each side; they agree within a few millimeters.'
    ex_ = (0, exx, 0)
    P(pid + '_r', nm + ', right', 'Body', geo + ([(script(1), 'tan')] if pid == 'door_s' else []), src='pho', ex=ex_, hinge=hg + '_r', pivot=pv, fn=fnt, note=nt)
    P(pid + '_l', nm + ', left', 'Body', [(mirror(m), t) for m, t in geo] + ([(script(-1), 'tan')] if pid == 'door_s' else []), src='pho', ex=(0, -exx, 0), hinge=hg + '_l', pivot=(pv[0], -pv[1], pv[2]), fn=fnt, note=nt)
    LR(pid + '_glass', nm + ' glass', 'Glass & lights', [(glass(win + side(rec(.800, 1.420, 1.031, 1.120), .012)) if pid == 'door_f' else glass(win, .0016), 'glass' if pid == 'door_f' else 'privacy')], src='pho', ex=(0, exx + .28, .12), hinge=hg, pivot=pv, seats={0: [dp(x, 1.0400, .0128) for x in (.905, 1.265)]} if pid == 'door_f' else None,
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
    pkt ^= level(.0526)                                         # its foot leans in with the door
    ins = band(.070, .0752) ^ side([(m_ - .22, .862), (b - .03, .862), (b - .055, .992), (m_ - .22, .992)] if fr else [(1.90, .862), (2.52, .862), (2.52, .992), (1.90, .992)], .020)
    scr_ = [(x, yi(x, z) - .0030, z) for x, z in (((.535, .800), (1.475, .560), (.880, .705)) if fr else ((1.700, .800), (2.480, .600)))]
    cup_ = U([turn([(0, 0), (.0115, 0), (.0100, .0045), (0, .0045)][::-1], (q[0], q[1] + .0045, q[2]), (0, -1, 0), 18) for q in scr_])
    if fr:                                                             # window and lock switches in the armrest: two windows for the driver, one for the passenger (84820-08020, 84810-08020, 84930-AA010)
        rest -= box((m_ - .125, .8045, .8050), (.1360, .0310, .0420)) + box((m_ - .125, .8045, .8300), (.1506, .0406, .0222))
        for sd_, own, wx, ww in ((1, 'window_switch_r', (.028,), .150), (-1, 'window_switches', (.010, .048), .150)):
            c0 = m_ - .125
            pan = U(rbox((c0, .8045, .8205), (ww, .0400, .0030), .0012, 6), rbox((c0, .8045, .8045), (ww - .020, .0280, .0300), .0015, 6))
            wk = lambda x, y, w, l: hull(rbox((c0 + x, .8045 + y, .8226), (l, w, .0030), .0010, 6), rbox((c0 + x - l * .22, .8045 + y, .8258), (l * .42, w - .0010, .0030), .0010, 6))
            keys_ = U([wk(x, 0, .0170, .0270) for x in wx])
            lock_ = wk(-.034 if sd_ > 0 else -.050, 0, .0140, .0240)
            more = [(cyl((c0 - .0215, .8045, .8215), (c0 - .0215, .8045, .8245), .0058, n=20), 'plastic')] if sd_ < 0 else []
            wp = plug((c0, .8045, .7960), (0, 0, -1), (0, 1, 0), .022, .010, .0085, 6)
            q_ = [(pan, 'black'), (keys_, 'plastic'), (lock_, 'plastic'), *more, (wp[0], 'white')]
            P(own, 'Window and lock switches, driver' if sd_ < 0 else 'Window and lock switch, passenger', 'Electrical', [(m if sd_ > 0 else mirror(m), k) for m, k in q_], ex=(0, (exx - .24) * sd_, .16), hinge='door' + ('_r' if sd_ > 0 else '_l'), pivot=pv if sd_ > 0 else (pv[0], -pv[1], pv[2]),
              fn='Both front windows, the lock-out for the passenger’s window, and the door locks.' if sd_ < 0 else 'The passenger’s own window, and the door locks.', note='In the armrest, as in the dash drawing of the 2003 owner’s manual. Size by eye. Vans with crank windows have none.', seats={0: [(c0 + e * (ww / 2 - .006), .8045 * sd_, .8220) for e in (-1, 1)]})
    if fr:                                                             # the lamp low in the door that lights the ground, 81230-AC010
        lx, lz = 1.4480, .5080
        ly = yi(lx, lz)
        trim -= rbox((lx, ly + .010, lz), (.0600, .0600, .0270), .002, 5)
    LR(pid + '_trim', nm + ' inner trim', 'Interior', [(slim(U(trim - cyl((sx, .7, sz), (sx, 1, sz), sr - .001, n=28), pkt), 620), 'trim_tan'), (slim(ins, 170), 'cloth'), (U(rest, slim(U(bez, cup_), 300)), 'trim_dark'), (U(slim(lever, 130), slim(spk, 460)), 'black')], ex=(0, exx - .24, 0), hinge=hg, pivot=pv,
       fn='Padded inner panel with armrest and speaker opening.', note='Layout is estimated.', seats={0: scr_, 1: [(x, yi(x, z) - .0005, z) for x, z in (((.505, .640), (.530, .980), (.960, 1.009), (1.400, 1.009), (1.500, .790), (1.460, .460), (.780, .435)) if fr else ((1.690, .620), (1.690, .985), (2.050, 1.009), (2.420, 1.009), (2.610, .840), (2.400, .435), (1.800, .435)))]})

MX, MZ = 0., 0.
shell_m = join(sbox((.6050, .9950, 1.1395), (.1160, .2180, .1400), .0480), sbox((.6000, 1.0050, 1.1400), (.0900, .1900, .1540), .0430), sbox((.6330, .9900, 1.1390), (.0600, .2260, .1500), .0290), k=.030)      # width, height and the round outer end are measured in three photos
shell_m = join(shell_m, stube([(.5700, .8700, 1.0990), (.5850, .9200, 1.1060), (.6000, .9700, 1.1200)], [.0330, .0370, .0400], 5), k=.030)
mirror_g = lite(cast(shell_m, h=.0035, tol=.0004), 2600) - rbox((.7000, .9920, 1.1395), (.1000, .2060, .1300), .0300, 12) - box((.7600, 1.0, 1.1), (.1960 - .0000, .6, .5))      # hollow behind the glass, so that it can tilt
stalk = lite(cast(join(stube([(.5050, .8300, 1.0860), (.5400, .8620, 1.0900), (.5660, .8780, 1.0960)], [.0360, .0340, .0320], 5), sbox((.4820, .8420, 1.0900), (.1040, .0120, .0700), .0055), k=.022), h=.0030, tol=.0004), 900)
stalk -= level(.0005)
mglass = rbox((.6560, .9920, 1.1395), (.0040, .1980, .1220), .0018, 3) ^ ext(outline([(.8950, 1.0800), (1.0890, 1.0800), (1.0890, 1.1990), (.8950, 1.1990)], .028), .6, .7, 'yz')
mhold = cyl((.6460, .9920, 1.1395), (.6535, .9920, 1.1395), .0300, n=36)
up = lambda m: m
LR('mirror', 'Door mirror', 'Body', [(up(mirror_g), 'paint'), (up(stalk), 'black'), (up(mglass), 'mirror'), (up(mhold), 'plastic')], ex=(0, .92, .20), hinge='door', pivot=(.42, .90, .9), src='pho', fn='Outside mirror, mounted on the door sail panel.', note='Width, height and outline are measured in three photos of the same model.')

# ---- fixed outer shell ------------------------------------------------------------------------------------------
outer = paint - door_zone - hood_zone - cowl_zone - ws_zone - hatch_zone - wheel_cut - bumper_f_zone - bumper_r_zone - both(tail_zone) - both(side(BAND, 0, .0012)) - frontv(WIN_H, *RX, 0, .0015)
outer = outer ^ (box((2.4, 0, 1.0), (4.04, 3, 2.2)))
roof_zone = topv(symx([(.90, 0), (.95, .50), (.985, .634), (1.06, .630), (1.26, .614), (1.54, .596), (1.92, .582), (2.40, .576), (3.10, .580), (3.32, .586), (3.45, .586), (3.45, 0)]), 1.46, 2.0, .01)
roof = outer ^ roof_zone
uni = outer - roof_zone - ext(CUT_LOW + [(.447, 1.32), (.05, 1.32), (.05, .2), (.51, .2)], -1.3, 1.3, 'xz') - box((1.5, 0, .10), (6, 3, .23))
clean = lambda m, v=2e-5: U([c for c in m.decompose() if c.volume() > v])
uni_r = clean(uni ^ right)
P('roof', 'Roof panel', 'Body', [(roof, 'paint')], ex=(0, 0, 1.75), src='der', fn='Outer roof skin, welded along both side rails.', note='Bare roof sits near 1,665 mm. The published 1,710 mm height matches the photo only with the roof rack included.')
def track_(k):
    """The slot that carries the sliding door, the seam above it, and the seam from its end to the tail light. The two sides differ: on the driver's side the slot runs 70 mm higher, over the fuel door."""
    lo, hi, cov = (np.array(LN[f'{n}_{k}']) for n in ('track_low', 'track_top', 'cover'))
    at = lambda L, x: float(np.interp(x, L[:, 0], L[:, 1])) if x > L[0, 0] else float(L[0, 1])
    slot = [(x, at(hi, x)) for x in (2.66, 2.9, 3.1, 3.25, 3.366)] + [(x, at(lo, x)) for x in (3.366, 3.25, 3.1, 2.9, 2.66)]
    seam = [(x, at(cov, x)) for x in np.linspace(2.66, float(cov[-1, 0]) - .02, 14)] + [(3.60, at(cov, 9.))]
    return slot, seam, [(3.36, at(lo, 3.36) + .0018), (3.55, at(lo, 3.36) + .0030)]


FD_ = every('fuel_door')
FD = side(FD_, 0)
fuel_door = band(0, .0035) ^ side(FD_, 0, -.0012)
fpock = U(FD ^ band(-.01, .0050), side(FD_, 0, -.006))                     # opening behind the door, with a narrow ledge round it
qclad = clean((band(-.0015, .012) ^ below ^ right ^ box((2.62, 1, .5), (.60, 2, .6))) - door_zone - wheel_cut - sill - slit(STEP), 1e-6)
sillp = (band(.004, .018) ^ box((1.47, 1.18, .262), (2.05, .80, SILL_Z * 2 - .524 - .002))) - wheel_cut - door_zone
q_geo = {}
for k in ('right', 'left'):
    slot, seam, seam2 = track_(k)
    shell_q = (uni_r ^ above) - side(slot, .004) - slit(seam, .0030) - slit(seam2, .0026) - (fpock if k == 'left' else M())
    chan = band(.0140, .0225) ^ side(slot, .004, .004)
    lips = band(.0008, .0160) ^ (side(slot, .004, .0002) - side(slot, .003, -.0030))
    q_geo[k] = [(shell_q, 'paint'), (qclad, 'tan'), (U(chan, lips) - door_zone, 'black'), (band(.0068, .0120) ^ (side(BAND, 0) - side(BAND, 0, -.030)) ^ gap_line(.0050), 'black'), (sillp, 'black'), (ring(1), 'black')]
SN = 'One-piece outer side: pillars, roof rail, rocker and rear quarter. The slot below the glass carries the sliding door.'
QN = 'Window line, door track, seams and wheel opening are measured in large photos of the same model, each side from its own photo.'
P('side_r', 'Body side and rear quarter, right', 'Body', q_geo['right'], src='pho', ex=(0, 1.0, .45), fn=SN, note=QN)
P('side_l', 'Body side and rear quarter, left', 'Body', [(mirror(m), t) for m, t in q_geo['left']], src='pho', ex=(0, -1.0, .45), fn=SN, note=QN)
fy = lambda x, z, d=0.: float(skin.half_width(np.array(x), np.array(z))) - d
HF, HB, HZ = -.0780, -.0110, -.0110                                       # hinge side, latch side and height, from where they were drawn first
fin = (band(.0035, .0060) ^ side(FD_, 0, -.010)) - side([(3.215, .820), (3.215, .895), (3.305, .895), (3.305, .820)], .010)
fgn = [ext(outline([(3.252 + HF, -.0215), (3.258 + HF, -.0215), (3.260 + HF, -.0125), (3.268 + HF, -.0085), (3.290 + HF, -.0070), (3.290 + HF, -.0035), (3.262 + HF, -.0035), (3.252 + HF, -.0110)], .0008), z - .0045, z + .0045, 'xy').translate([0, fy(3.27 + HF, z), 0]) for z in (.846 + HZ, .894 + HZ)]
hq = lambda z: (3.255 + HF, fy(3.27 + HF, .87 + HZ, .0190), z + HZ)
lq_ = lambda d: (3.352 + HB, fy(3.352 + HB, .870 + HZ, d), .870 + HZ)
fhg = U(fin, fgn, cyl(hq(.838), hq(.902), .0030, n=12), rbox(lq_(.0085), (.004, .012, .016), .001, 6) - rbox(lq_(.0100), (.01, .004, .008), .001, 6))
flap = coil(hq(.858), hq(.882), .0036, .0009, 6, 4, 8)
P('fuel_door', 'Fuel filler door', 'Body', [(mirror(fuel_door.simplify(.0001)), 'paint'), (mirror(slim(fhg, 620)), 'paint_in'), (mirror(flap), 'steel')], ex=(.1, -1.4, .45), src='pho', fn='Small hinged flap over the fuel cap.', note='Place, size and outline are measured in a large photo of the same model: driver side, under the track of the sliding door. Hinge and latch are estimated.')
LR('quarter_glass', 'Rear quarter glass', 'Glass & lights', [(glass(win_q, .0016), 'privacy')], src='pho', ex=(0, 1.25, .42), fn='Fixed or pop-out rear side window, depending on trim.')
RY = .500                                                                  # both photos agree on this only 0.50 m from the middle
rail = join(stube([(1.600, RY, 1.6480), (1.660, RY, 1.6680), (1.740, RY, 1.6845), (1.900, RY, 1.6930), (2.150, RY, 1.6980), (2.400, RY, 1.6990), (2.650, RY, 1.6975), (2.900, RY, 1.6920), (3.060, RY, 1.6830), (3.150, RY, 1.6690), (3.200, RY, 1.6480)], [.0130, .0135, .0125, .0110, .0108, .0108, .0108, .0112, .0135, .0160, .0150], 6),
            sbox((1.6900, RY, 1.6600), (.2000, .0420, .0300), .0110), sbox((3.1300, RY, 1.6600), (.1700, .0440, .0320), .0120), k=.022)
rail = lite(cast(rail, h=.0032, tol=.0004), 2600) - level(-.0005)
LR('roof_rail', 'Roof rack rail', 'Body', [(rail, 'black')], src='pho', ex=(0, .12, 2.95), fn='Luggage rail. Its top is the highest point of the van.', note='Course, feet and distance from the middle are measured in two photos. They put its top some 25 mm above the published height of 1,710 mm; the model keeps the published figure.')
P('roof_bars', 'Roof rack crossbars', 'Body', [(U([M.batch_hull([rbox((x + dx, 0, 1.694 - .002), (.02, 2 * RY - .030, .012), .005, 8) for dx in (-.016, .016)]) for x in (1.96, 2.80)]), 'black')], ex=(0, 0, 3.05), fn='Slide along the rails to suit the load.', note='Crossbar positions are estimated.')
slats = U([box((x0, y, 1.1), (.076, .0062, .4), rot('z', 12 * y)) for y in np.arange(-.672, .68, .0125) for x0 in [.180 + .060 * y * y]])
tray_z = topv(sym2 := [(.045 - .042 * (y / .70) ** 2, y) for y in np.linspace(-.585, .690, 18)] + [(.195, .690), (.168, .60), (.164, .35), (.154, 0), (.164, -.35), (.168, -.500), (.110, -.585)], .9, 1.4, .004)
vents = U([topv([(.062, a), (.104, a + .01), (.104, b - .01), (.062, b)], .8, 1.4, .006) for a, b in ((-.330, -.085), (-.055, .430))])
mesh = U([box((.079, y, 1.1), (.09, .0022, .4)) for y in np.arange(-.33, .435, .0115)] + [box((x, .05, 1.1), (.0022, .80, .4)) for x in np.arange(.064, .112, .0105)])
tray = band(.040, .0445) ^ tray_z
step = (band(.0088, .0445) ^ cowl_zone) - topv(symx([(COWL[i][0] + .005, COWL[i][1]) for i in range(7)] + [(.6, .72), (.6, 0)]), .9, 1.4, .004)
step = step - box((.2, -.78, 1.0), (.4, .36, .5))
pivots = U([cyl((.158 + .033 * y * y, y, .9), (.158 + .033 * y * y, y, 1.4), .0185, n=32) for y in (-.600, -.115)])      # the wiper arms pass through here (bay.py: wiper)
P('cowl', 'Cowl panel', 'Body', [(U((band(.0088, .0170) ^ cowl_zone) - slats, band(.018, .021) ^ cowl_zone, tray - vents - slats, (tray ^ vents) ^ mesh, step - slats, band(.052, .055) ^ tray_z) - pivots, 'black')], ex=(-.35, 0, 1.6), src='pho', fn='Plastic panel that drains rain away from the cabin air intake.', note='Slats, mesh openings and the cut-out for the brake reservoir are traced from the engine bay photo. Slat count is approximate.')
P('windshield', 'Windshield', 'Glass & lights', [(band(.002, .0075) ^ frontv(WSHIELD, .10, 1.45, .012), 'glass'), (band(.0005, .0085) ^ (frontv(WSHIELD, .1, 1.45, .012) - frontv(WSHIELD, .1, 1.45, .012, -.034)), 'black')],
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

hatch_in = (frontv(HATCH, *RX, .012, -.012) ^ cap(.030)) - box((3.7, 0, .30), (1, 2, .6100))
REC = every('plate_recess')                                              # hollow for the plate, with the grip and the plate lamps along its upper edge
rec_z = frontv(REC, *RX, 0)
hatch_shell = (U(paint ^ frontv(HATCH, *RX, .010, -G) ^ cap(G), band(.014, .045) ^ hatch_in)) - frontv(WIN_H, *RX, 0, .0012)
hatch_shell = (hatch_shell - (band(-.01, .0215) ^ rec_z)) + (band(0, .0230) ^ (frontv(REC, *RX, 0, .0030) - rec_z)) + (band(.0215, .0230) ^ rec_z)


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
HLAMP = [(y, z) for _, y, z in LN['tail_hatch'][::2]]
half_ = box((3.8, .48, .95), (.6, .5, .4))
hatch_shell -= both(frontv(HLAMP, *RX, 0, .0012) ^ half_)
LK = -.0980                                                              # the hatch reaches down to 0.59 m, and its lock with it
hatch_shell -= box((3.80, 0, .7350 + LK), (.20, .1000, .0900)) ^ band(.0170, .0600)         # pocket of the lock
hatch_shell -= box((3.8450, 0, .7050 + LK), (.0140, .0200, .0420))                                 # and its mouth, open downward
# rear wiper (85241-08010, 85242-08010), its link (85170-08010) and motor (85080-45010). The link's shipping box is 29.4 in long, so motor and arm stand far apart
WA, WM = (-.2280, 1.1400), (.3200, .9700)                                                     # where the arm's shaft comes out, and the motor; y and z. All of it is drawn as its mirror image and turned over at the end: on the van the arm stands on the passenger side
wq, wF = on_hatch(*WA)
hatch_shell -= mirror(cyl(wq - wF[:, 2] * .07, wq + wF[:, 2] * .03, .0110, n=28))
hatch_shell -= U([cyl(q - F[:, 2] * .07, q + F[:, 2] * .03, .0036, n=14) for y, z in ((-.170, .9890), (0, .9890), (.170, .9890)) for q, F in (on_hatch(y, z),)])      # studs of the license lamp
nq, nF = on_hatch(.2550, 1.6110)                                                                # washer nozzle, 85395-08010
hatch_shell -= cyl(nq - nF[:, 2] * .07, nq + nF[:, 2] * .03, .0052, n=20)
pq, pF = on_hatch(0, .8700, -.0140)
plate_r = place(rbox((0, 0, 0), (.3048, .1524, .0014), .0006, 3), pq, pF)                           # 12 by 6 inches
GLY |= {'T': [[(.05, 1), (.95, 1)], [(.5, 1), (.5, 0)]], 'O': [[(.5, 1), (.12, .8), (.12, .2), (.5, 0), (.88, .2), (.88, .8), (.5, 1)]], 'Y': [[(.05, 1), (.5, .5), (.95, 1)], [(.5, .5), (.5, 0)]]}


def bevel(q, base, high, bev, foot=-.0030):
    """A convex outline as a raised piece with beveled edges"""
    a, b = np.asarray(q, float), np.vstack(outline(q).offset(-bev, m3.JoinType.Miter, 4.0).to_polygons())
    return M.hull_points(np.vstack([np.column_stack([a, np.full(len(a), foot)]), np.column_stack([a, np.full(len(a), base)]), np.column_stack([b, np.full(len(b), base + high)])]))


def glyph(ch, w, h, s, c):
    """A capital as strokes, w wide and h high: a list of convex outlines. s: thickness of upright strokes, c: of lying ones"""
    bar = lambda x0, z0, x1, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    leg = lambda x0, x1, z0=0., z1=h, s0=s, s1=s: [(x0 - s0 / 2, z0), (x0 + s0 / 2, z0), (x1 + s1 / 2, z1), (x1 - s1 / 2, z1)]
    if ch == 'T':
        return [bar(0, h - c, w, h), bar(w / 2 - s / 2, 0, w / 2 + s / 2, h)]
    if ch == 'O':                                                               # a ring of short straight pieces
        e = lambda a, b: np.array([(w / 2 + a * math.cos(q), h / 2 + b * math.sin(q)) for q in np.linspace(0, 2 * np.pi, 49)])
        return [e(w / 2, h / 2 + .0003), e(w / 2 - s, h / 2 + .0003 - c)]
    if ch == 'Y':
        return [leg(w / 2, s * .62, h * .36, h, s, s * 1.24), leg(w / 2, w - s * .62, h * .36, h, s, s * 1.24), bar(w / 2 - s / 2, 0, w / 2 + s / 2, h * .46)]
    if ch == 'A':
        return [leg(s * .56, w / 2, 0, h, s * 1.12, s * 1.12), leg(w - s * .56, w / 2, 0, h, s * 1.12, s * 1.12), bar(w * .20, h * .20, w * .80, h * .20 + c * .9)]
    if ch == 'I':
        return [bar(0, 0, w, h)]
    if ch == 'E':
        return [bar(0, 0, s, h), bar(0, 0, w, c), bar(0, h - c, w, h), bar(0, h / 2 - c / 2, w * .90, h / 2 + c / 2)]
    if ch == 'N':
        return [bar(0, 0, s, h), bar(w - s, 0, w, h), [(0, h), (s * .95, h), (w, 0), (w - s * .95, 0)]]
    k, m = c * .85, h / 2                                                       # S, its two outer corners cut
    return [[(0, m - c / 2), (s, m - c / 2), (s, h), (k, h), (0, h - k)], [(0, h - k), (k, h), (w * .97, h), (w * .97, h - c), (0, h - c)], bar(0, m - c / 2, w, m + c / 2),
            [(w - s, m + c / 2), (w, m + c / 2), (w, k), (w - k, 0), (w - s, 0)], [(w, k), (w - k, 0), (w * .03, 0), (w * .03, c), (w, c)]]


def badge(word, y0, z0, h, s, c, gap, lean=0., base=.0014, high=.0010, bev=.0009):
    """Raised chrome letters on the hatch. word: letters and their widths; y0, z0: lower left corner. Every letter is stiff and sits square on the surface; lean slants it"""
    out, y = [], y0
    for ch, w in word:
        put = lambda q: np.column_stack([np.array(q)[:, 0] + lean * (np.array(q)[:, 1] - h / 2) - w / 2, np.array(q)[:, 1] - h / 2])
        g = glyph(ch, w, h, s if ch != 'I' else w, c)
        if ch == 'O':
            a, b = [put(q)[:-1] for q in g]
            n = len(a)
            k = (b - a) / np.linalg.norm(b - a, axis=1)[:, None] * bev
            R = [np.column_stack([p, np.full(n, z)]) for p, z in ((a, -.003), (a, base), (a + k, base + high), (b - k, base + high), (b, base), (b, -.003))]
            v, i_ = np.vstack(R), np.arange(6 * n).reshape(6, n)
            A, B, C, D = [x.ravel() for x in (i_, np.roll(i_, -1, 1), np.roll(np.roll(i_, -1, 0), -1, 1), np.roll(i_, -1, 0))]
            f = np.vstack([np.column_stack([A, B, C]), np.column_stack([A, C, D])])
            m = solid(v, f)
            m = m if m.volume() > 0 else solid(v, f[:, ::-1])
        else:
            m = U([bevel(put(q), base, high, bev) for q in g])
        q, F = on_hatch(y + w / 2 + lean * h / 2, z0 + h / 2)
        out.append(place(m, q, F))
        y += w + gap
    return U(out)


eq, eF = on_hatch(0, 1.0835)
badge_ = U(badge([('T', .0172), ('O', .0160), ('Y', .0190), ('O', .0160), ('T', .0172), ('A', .0185)], -.6340, .7216, .0204, .0041, .0037, .0006),
           badge([('S', .0335), ('I', .0078), ('E', .0335), ('N', .0365), ('N', .0365), ('A', .0400)], .3776, .7252, .0183, .0078, .0036, .0018, .81),
           place(mark(.0930, .0012, .0024), eq, eF))          # sizes and places read from the photo, flattened to a straight-on view
P('hatch', 'Rear hatch', 'Body', [(hatch_shell, 'paint'), (plate_r, 'white'), (badge_, 'chrome')],
  ex=(1.15, 0, .15), hinge='hatch', pivot=HATCH_HINGE, src='pho', note='Outline, glass, plate hollow, emblem and names are measured in a large photo of the same model. Which trim badge your van carries beside the name is not known here.', fn='One-piece lift gate, hinged at the roof and held by two gas struts.')
P('hatch_glass', 'Rear glass', 'Glass & lights', [(band(.0010, .0055) ^ frontv(WIN_H, *RX, 0, -.0060), 'privacy'), (U(band(.0004, .0100) ^ (frontv(WIN_H, *RX, 0) - frontv(WIN_H, *RX, 0, -.0060)), band(.0058, .0100) ^ (frontv(WIN_H, *RX, 0, -.004) - frontv(WIN_H, *RX, 0, -.0420))), 'black')],
  ex=(1.45, 0, .25), hinge='hatch', pivot=HATCH_HINGE, fn='Tempered rear glass with defroster lines.')
ht_zone = frontv(sym([(0, .628), (.570, .628), (.577, .72), (.577, 1.10), (.565, 1.148), (0, 1.148)]), *RX, .02)
bulge = lambda g: frontv([(-.450, .890), (.320, .890), (.320, 1.140), (-.450, 1.140)], *RX, .02, g)             # the panel stands out over the wiper motor and its link
P('hatch_trim', 'Hatch inner trim', 'Interior', [(U((band(.066, .080) ^ ht_zone) - bulge(0), band(.066, .134) ^ (bulge(.004) - bulge(0)), band(.1220, .1340) ^ bulge(.004)), 'trim_tan')],
  ex=(.9, 0, .10), hinge='hatch', pivot=HATCH_HINGE, fn='Covers the latch, wiper motor and wiring.', note='The bulge over the wiper motor is estimated.')
over = lambda q: tuple(np.asarray(q, float) * (1, -1, 1))                                     # the same point on the other side
HG = dict(hinge='hatch', pivot=HATCH_HINGE)
# ---- rear wiper: the arm rises 10 degrees from its shaft to the blade's middle, the blade rests almost level on the lower edge of the glass, as in the photo
wa_, wb_ = np.radians((10.5, -2))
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
P('rear_wiper', 'Rear wiper', 'Electrical', [(mirror(U(warm_, yoke)), 'black'), (mirror(strip_), 'rubber')], ex=(1.75, 0, .10), **HG, fn='Wipes the back window. The knob on the wiper stalk turns it on, and its washer.', note='After Toyota’s own drawings: arm 85241-08010, blade 85242-08010, which ship in boxes of 15.8 and 14.8 inches. Where its shaft comes out, on the passenger side, and how it rests are measured in a photo.', seats={0: [over(capq + capF[:, 2] * .0258)]})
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
P('rear_wiper_motor', 'Rear wiper motor and link', 'Electrical', [(mirror(m), k) for m, k in [(mplate, 'dark_steel'), (mcrank, 'dark_steel'), (llever, 'dark_steel'), (lrod, 'dark_steel'), (U(mgear, lbase), 'alu_rough'), (mcan, 'steel'), (U([turn([(.0045, .0535), (.0130, .0535), (.0130, .0625), (.0045, .0625)], in_(*f, 0), -wax, 20) for f in mfeet]), 'rubber'), (mpl[0], 'black'), (mpl[1], 'loom'),
    (cyl(lq(.0900), wq + wF[:, 2] * .0230, .0046, n=18), 'steel')]], ex=(.95, 0, -.25), **HG, fn='A small motor swings the arm through a rod nearly two feet long.', note='After Toyota’s own drawings: motor 85080-45010 on three rubber feet, link 85170-08010. The link ships in a box 29.4 inches long, so motor and arm stand far apart. Where they sit is estimated.',
  seats={0: [over(in_(*f, .0625)) for f in mfeet], 1: [over(lq(.0520) + wF @ V(x, y, 0)) for x, y in ((-.030, 0), (.030, 0))], 2: [over(in_(.050, -.0480, .0700))]})
nz = lambda d: nq - nF[:, 2] * d
P('rear_nozzle', 'Rear washer nozzle and hose', 'Electrical', [(U(turn([(0, -.0420), (.0024, -.0420), (.0032, -.0380), (.0024, -.0340), (.0032, -.0300), (.0036, -.0240), (.0048, -.0220), (.0048, 0), (.0072, 0), (.0072, .0030), (.0056, .0075), (.0030, .0090), (0, .0090)], nq, nF[:, 2], 24)), 'black'),
    (pipe([nz(.0290), nz(.0520), nz(.0620) + V(0, .020, .002), nz(.0640) + V(-.002, .080, -.006), nz(.0660) + V(-.014, .180, -.022)], .0036, 10, 4) - cyl(nz(.02), nz(.043), .0024, n=12), 'rubber')], ex=(1.45, 0, .55), **HG, fn='Sprays washer fluid on the back window.', note='After Toyota’s own drawing (85395-08010). The first hose is 260 mm long; the rest of the way to the pump on the washer tank, some 4.7 meters by Toyota’s list, is not drawn.', seats={0: [nq + nF[:, 2] * .0090]})
# ---- hatch lock, 69301-08010, with the rod to its key cylinder
hk = lambda y, z, d: V(rear_x(y, z + LK, d), y, z + LK)
hslab = lambda pts, d0, d1, e=.004: band(d0, d1) ^ frontv([(y, z + LK) for y, z in pts], *RX, e)
hbody = hslab([(-.0320, .7020), (.0320, .7020), (.0320, .7500), (.0200, .7640), (-.0200, .7640), (-.0320, .7500)], .0180, .0400) - box((3.8450, 0, .7050 + LK), (.0140, .0200, .0420))
hplate = hslab([(-.0420, .7060), (.0420, .7060), (.0420, .7300), (.0220, .7720), (-.0300, .7720), (-.0420, .7300)], .0402, .0424)
hlev = hslab([(-.0420, .7560), (-.0360, .7680), (.0120, .7480), (.0060, .7340)], .0426, .0446, .003)
hs3 = [(-.0350, .7140), (.0350, .7140), (0, .7640)]
hrod = pipe([hk(-.0380, .7620, .0480), hk(-.0440, .7700, .0560), hk(-.1300, .9100, .0560), hk(-.1460, .9340, .0560), hk(-.1560, .9340, .0500)], .0022, 8, 3, smooth=False)
hpk = plug(hk(.0320, .7420, .0290), (0, 1, 0), (1, 0, 0), .018, .014, .014, 3)
P('hatch_lock', 'Hatch lock', 'Body', [(hbody, 'black'), (U(hplate, hlev), 'steel'), (hrod, 'dark_steel'), (hpk[0], 'white'), (hpk[1], 'loom')], ex=(.75, 0, -.55), **HG, fn='Holds the hatch shut on a loop in the rear sill.', note='After Toyota’s own drawing (69301-08010): a small lock with one long rod that leads up and to the driver’s side. Its place, in the middle of the lower edge, is estimated.', seats={0: [hk(y, z, .0424) for y, z in hs3], 1: [hk(.0480, .7420, .0290)]})
# ---- license plate lamp, 81270-08010: a painted bar with two small lenses underneath
lbar = (ext(outline([(-.2435, .9600), (-.2420, .9900), (-.2330, 1.0080), (-.2150, 1.0170), (.2150, 1.0170), (.2330, 1.0080), (.2420, .9900), (.2435, .9600)], .003), 3.780, 3.880, 'yz') ^ band(-.0070, .0210)) - (band(.0020, .03) ^ ext([(-.2380, .95), (-.2380, 1.0090), (.2380, 1.0090), (.2380, .95)], 3.7, 3.9, 'yz'))      # a hollow bar, open underneath
lbar -= cyl(on_hatch(.1650, .9870, .0050)[0], on_hatch(.1650, .9870, .0100)[0], .0070, n=24)        # key cylinder
lbar += cyl(on_hatch(.1650, .9870, -.0010)[0], on_hatch(.1650, .9870, .0062)[0], .0062, n=24) - rbox(on_hatch(.1650, .9870, .0060)[0], (.0040, .0014, .0080), .0003, 3)
PARTS['hatch']['geo'][0] = (PARTS['hatch']['geo'][0][0] - (ext(outline([(-.2441, .9594), (-.2426, .9900), (-.2334, 1.0086), (-.2152, 1.0177), (.2152, 1.0177), (.2334, 1.0086), (.2426, .9900), (.2441, .9594)]), 3.77, 3.89, 'yz') ^ band(-.01, .0214)), 'paint')
LX_ = -.0040                                                             # the lenses stand under the bar, just inside its face
llens = U([rbox((rear_x(s * .110, .972) + LX_, s * .110, .9735), (.0180, .0750, .0050), .0015, 6) - rbox((rear_x(s * .110, .972) + LX_, s * .110, .9770), (.0140, .0660, .0060), .0010, 6) for s in (-1, 1)])
lstud = [on_hatch(y, .9890) for y in (-.170, 0, .170)]
P('license_lamp', 'License plate lamp', 'Glass & lights', [(lbar, 'paint'), (llens, 'lens'), (U([ball((rear_x(s * .110, .972) + LX_, s * .110, .9820), .0045, 12) for s in (-1, 1)]), 'bulb'), (U([cyl(q - F[:, 2] * .0560, q + F[:, 2] * .004, .0030, n=12) for q, F in lstud], [cyl((rear_x(s * .110, .972) + LX_, s * .110 + k * .0335, .9702), (rear_x(s * .110, .972) + LX_, s * .110 + k * .0335, .9760), .0026, n=12) for s in (-1, 1) for k in (-1, 1)]), 'steel')], ex=(1.55, 0, .02), **HG, fn='Two small lamps under a painted bar light the plate.', note='After Toyota’s own drawing (81270-08010): a bar on three studs, two lenses held by four Phillips screws. Its size, and the key cylinder at its passenger end, are measured in a photo.',
  seats={0: [q - F[:, 2] * .0455 for q, F in lstud]})
# ---- hatch lamps
hz_ = frontv(HLAMP, *RX, 0) ^ half_
hz = frontv(HLAMP, *RX, 0, -.0042) ^ half_
HWIN = [(y, z) for _, y, z in LN['clear_hatch'][::2]]
hwin = frontv([(y + (.004 if y > .66 else 0), z) for y, z in HWIN], *RX, 0) ^ hz
hstud = [on_hatch(y, z) for y, z in ((.4600, 1.0450), (.6200, 1.0500), (.4500, .9250))]
hpl = plug(on_hatch(.6100, 1.0100, -.0500)[0], -on_hatch(.6100, 1.0100)[1][:, 0], on_hatch(.6100, 1.0100)[1][:, 2], .020, .014, .018, 4)
flute = lambda z, a, b: band(-.001, .0014) ^ z ^ U([box((3.7, .6, q), (1.2, 1.2, .0011)) for q in np.arange(a, b, .0080)])
LR('hatch_lamp', 'Hatch lamp with back-up light', 'Glass & lights', [((band(.0003, .0042) ^ hz) - hwin - flute(hz, 1.0000, 1.0760), 'red'), (band(.0003, .0044) ^ hwin, 'lens'), (band(.0002, .0180) ^ (hz_ - hz), 'black'), (U((band(.0360, .0400) ^ hz) - hwin, band(.0060, .0400) ^ (hz - (frontv(HLAMP, *RX, 0, -.0064) ^ half_))), 'reflector'),
    (U([cyl(q - F[:, 2] * .0560, q - F[:, 2] * .0380, .0030, n=12) for q, F in hstud]), 'steel'), (hpl[0], 'black'), (hpl[1], 'loom'), (band(.0260, .0300) ^ hwin, 'reflector')], ex=(1.60, .30, .05), **HG, src='pho', fn='Tail and stop light on the hatch, with the white back-up light in its lower half.', note='Outline and the clear window are measured in a large photo of the same model. Studs and plug are after Toyota’s own drawing (81670-08020).',
   seats={0: [q - F[:, 2] * .0455 for q, F in hstud], 1: [on_hatch(.5920, 1.0100, -.0580)[0]]})
s0, s1 = (V(x, .592, z) for x, z in STRUT)
sa = (s1 - s0) / np.linalg.norm(s1 - s0)
SF = np.column_stack([np.cross((0, 1, 0), sa), (0, 1, 0), sa])
strut = turn([(0, .024), (.0070, .024), (.0100, .029), (.0100, .292), (.0088, .294), (.0088, .297), (.0100, .299), (.0100, .312), (.0085, .316), (0, .316)], s0, sa, 24)
sr_ = cyl(s0 + sa * .070, s1 - sa * .020, .0042, n=16)                  # most of it stands inside the tube while the hatch is shut
sk = lambda p, e: place(U(hull(cyl((0, -.0060, 0), (0, .0060, 0), .0078, n=18), rbox((0, 0, e * .018), (.0150, .0120, .016), .002, 6)), cyl((0, 0, e * .020), (0, 0, e * .032), .0058, n=16)) - ball((0, .0045, 0), .0052, 12), p, SF)
stud = lambda p: U(ball(p + V(0, .0045, 0), .0048, 14), cyl(p + V(0, .0045, 0), p + V(0, .0095, 0), .0030, n=12), cyl(p + V(0, .0085, 0), p + V(0, .0125, 0), .0070, n=6))
sclip = lambda p, e: place(U([box((0, y, e * .0045), (.0168, .0012, .0030)) for y in (-.0062, .0062)], [box((x, 0, e * .0045), (.0012, .0135, .0030)) for x in (-.0080, .0080)]), p, SF)
P('hatch_struts', 'Hatch gas struts', 'Body', [(both(slim(U(strut, sk(s0, 1), sk(s1, -1)), 430)), 'black'), (both(sr_), 'chrome'), (both(slim(U(stud(s0), stud(s1), sclip(s0, 1), sclip(s1, -1)), 380)), 'steel')], ex=(.75, 0, .35), tag='struts', fn='Pressurised gas springs that carry the weight of the hatch.', note='End fittings are estimated.',
  seats={0: [tuple(q + V(0, s * .570 - .570 + .0060, 0)) for s in (-1, 1) for q in (s0 + sa * .0185, s1 - sa * .0185)]})
belly = ext(off(skin.level(0).slice(.445), -.040), 0, .445, 'xy') ^ box((3.465, 0, .2), (.93, 1.60, .6))     # open underneath
rear_ = lambda step: skinned(molded('r', (3.02, -.014, .340), (4.010, .945, .690), GRR, step), .060, 'r', .030, *skin.ARCH[1], .366, GRR)
cr_ = rear_(.0021)
PAD = soft(once([(3.8220, 0), (3.8180, .20), (3.8070, .34), (3.7920, .46), (3.7780, .55), (3.7830, .584), (3.8060, .600), (3.8450, .604), (3.8800, .590), (3.9120, .553), (3.9300, .46), (3.9390, .34), (3.9430, .20), (3.9450, 0)]), .05)
core_ = SD(lambda p, key=skin._KEY: skin.FIELD['r'](*p.T) + .0028, (3.15, .60, .590), (3.85, .95, .650))
core_ = cast(meet(core_, sbox((3.5, .775, .620), (.62, .30, .050), .001), k=0), .0035)          # what the line across the bumper leaves standing
cover_r = both((lite(cast(cr_, .0020, .00012), 30000) ^ box((3.5, .75, .5), (1.2, 1.5, 1))) - ((seam_([(x, z - .0003) for x, z in GRR.T.tolist()], 3.232, 3.79) ^ skin.bumper('r', .012) ^ box((3.5, .7900, .62), (.60, .27, .046))) - core_))
shelf_z = skin.SHELF                                                  # the shelf is flat: the pad lies on it, 3 mm thick, with long grooves
pad_r = hull_plate(PAD, shelf_z - .0008, shelf_z + .0026, .0010)
pad_r -= U([ext(off(outline(PAD), -e) - off(outline(PAD), -e - .0030), shelf_z + .0012, .7, 'xy') for e in (.0080, .0165, .0250, .0335, .0420)])
P('bumper_r', 'Rear bumper cover', 'Body', [(cover_r, 'tan'), (pad_r, 'black')], true={0: rear_(0.)}, ex=(1.35, 0, 0), src='pho', note='Shape, groove and step pad are measured in large photos of the same model; the overall length is the published one.', fn='Flexible outer skin over the rear impact beam, with a step pad on top.')
rbar = beam([(3.80, -.60), (3.86, -.35), (3.875, 0), (3.86, .35), (3.80, .60)], [(3.76, -.60), (3.82, -.35), (3.835, 0), (3.82, .35), (3.76, .60)], .43, .53)
rft, rsp = foot_(3.8045, 1, .540, .480, .072, .104)
rbar -= both(U(box((3.70, .575, .48), (.201, .14, .2)), box((3.80, .640, .48), (.3, .128, .2))))
P('bumper_r_bar', 'Rear bumper reinforcement', 'Body', [(slim(rbar + both(rft), 1000), 'steel')], ex=(1.05, 0, 0), fn='Steel beam that spreads a rear impact into the frame rails.', note='Section and brackets are estimated.', seats={0: rsp + [(x, -y, z) for x, y, z in rsp]})

# ---- lights -----------------------------------------------------------------------------------------------------
hl = corner(HEADL, HEAD_N)                                                # the whole opening
hl_ = lambda d: corner(HEADL, HEAD_N, d=d)
_sp = np.array(LN['headlight_split'])                                      # seam between headlight and turn signal, on the skin
_sp = np.vstack([_sp[0] + (0, 0, .06), _sp, _sp[-1] - (0, 0, .06)])
_back = np.array([.654, .757, 0]) * .60
SIG_ = np.vstack([_sp, _sp[::-1] + _back])
amb_ = lambda e=0.: corner(SIG_ + np.array([.654, .757, 0]) * e, HEAD_N)   # the turn signal's side of the seam, moved outward by e
# Both lamps as the photo shows them. Headlight: plain glass over one wide mirror bowl with a round shield over the bulb, and a ribbed strip beside the turn signal. Turn signal: clear ribbed glass,
# an amber reflector round the corner of the van and an amber cover over the bulb. In a frame of its own: u along the lamp toward the side of the van, z up
_sq = np.array(sorted((float(v[2]), float((v - _lo) @ _ls)) for v in np.array(LN['headlight_split'])))
seam_u = lambda p: lu(p) - np.interp(p[:, 2], *_sq.T)                                                        # how far a point lies on the turn signal's side of the seam
deep_ = lambda p, key=skin._KEY: -skin._fi['b'](p)                                                           # how far it lies behind the skin
BY, BZ, BX = .600, .7190, -.5720                                                                             # middle of the bowl and its deepest point
FOC = .0560


def soft_max(a, b, k):
    m = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + m**3 * k / 6


def bowl_(p, rib=1.):
    """The hollow of the headlight: negative inside"""
    d, u = deep_(p), seam_u(p)
    par = (p[:, 0] - BX) + ((p[:, 1] - BY)**2 + (p[:, 2] - BZ)**2) / (4 * FOC)
    par = par / np.sqrt(1 + ((p[:, 1] - BY)**2 + (p[:, 2] - BZ)**2) / (2 * FOC)**2)
    par = soft_max(par, d - .0290 - .024 * smooth_(p[:, 1], .46, .54), .0300)                                     # shallower toward the grille, where the radiator support stands
    par = soft_max(par, u + .0400, .0050)
    strip = np.maximum(d - .0140 - rib * .0012 * np.cos(u * 2 * np.pi / .0092), -.0580 - u)                        # the ribbed strip along the seam
    a = soft_max(np.minimum(par, strip), edge_(p) + .0070, .0100)
    return soft_max(a, u + .0050, .0060)


def bay_(p, rib=1.):
    """The hollow of the turn signal"""
    d, u = deep_(p), seam_u(p)
    a = soft_max(d - .0270 - rib * .0012 * np.cos(u * 2 * np.pi / .0105) * (1 - smooth_(u, .088, .104)), edge_(p) + .0120, .0120)
    return soft_max(a, .0050 - u, .0060)


mirror_ = lambda h, lo, hi, t=.0032: SD(lambda p: np.maximum(np.maximum(h(p, 0.) - t, -h(p)), .0050 - deep_(p)), lo, hi)       # a thin mirror round a hollow, open in front, smooth behind
house_ = lambda h, w, lo, hi: SD(lambda p: np.maximum(np.maximum(np.maximum(h(p, 0.) - .0066, .0040 - h(p, 0.)), .0132 - deep_(p)), w * seam_u(p) + .0004), lo, hi)       # the housing follows it
_bh, _bt_ = ((-.790, .400, .635), (-.560, .730, .840)), ((-.690, .655, .635), (-.405, .850, .855))
mir_h, mir_t = mirror_(bowl_, *_bh), mirror_(bay_, *_bt_)
cup_h, cup_t = lite(cast(mir_h, .0015, .00004), 20000), lite(cast(mir_t, .0015, .00004), 20000)
house_h, house_t = lite(cast(house_(bowl_, 1, *_bh), .0028), 5000), lite(cast(house_(bay_, -1, *_bt_), .0028), 4000)
bar_h = (amb_(-.0016) - amb_(.0018)) ^ hl_(-.0012) ^ band(.0002, .0130)                                      # black bar between the two lamps
seal_h = band(.0002, .0120) ^ (U(hl_(-.0012), corner(HOLE, HEAD_N, d=-.0012)) - hl_(-.0055)) - amb_(-.0020)
seal_t = band(.0002, .0120) ^ (hl_(-.0012) - hl_(-.0088)) ^ amb_(.0020)
glass_h, glass_t = (band(.0004, .0036) ^ hl_(-.0055)) - amb_(-.0018), band(.0004, .0036) ^ hl_(-.0088) ^ amb_(.0020)
ribs_t = U([amb_(.0080 + .0092 * k) - amb_(.0080 + .0092 * k + .0044) for k in range(10)]) ^ band(.0036, .0052) ^ hl_(-.0110)
LEAF = [(-.4640, .7800), (-.4720, .8030), (-.4850, .8070), (-.5050, .8060), (-.5230, .7970), (-.5350, .7800), (-.5430, .7620), (-.5530, .7250), (-.5560, .6960), (-.5520, .6860), (-.5430, .6830), (-.5250, .6880), (-.5010, .7080), (-.4770, .7490)]          # the amber reflector, seen from the side (x, z)
leaf_ = slim(band(.0044, .0080) ^ ext(outline(soft(LEAF)), .70, .90, 'xz') ^ hl_(-.0110) ^ amb_(.0100), 900)


def cover_(p):
    """The amber cover over the bulb: a shallow dome behind the ribs"""
    q = np.hypot((seam_u(p) - .0840) / .0330, (p[:, 2] - .7380) / .0560)
    d = deep_(p) - .0100 - .0125 * (1 - np.sqrt(np.clip(1 - np.minimum(q, 1)**2, 0, 1)))
    return np.maximum(np.maximum(np.abs(d - .0009) - .0009, (q - 1) * .033), .0050 - deep_(p))


cover_t = slim(cast(SD(cover_, (-.660, .690, .670), (-.480, .840, .805)), .0012, .00005), 1600)
tip_ = box((-.75, .3, .7), (.6, .425, .4))                                  # toward the grille the lamp is shallow: the frame passes close behind it
SY = .6170                                                                   # bulb and shield, a little beside the middle of the bowl
_x = np.linspace(-.74, -.56, 1801)
SX = float(_x[np.flatnonzero((bowl_(np.column_stack([_x, np.full(1801, SY), np.full(1801, BZ)]), 0.) < 0))[-1]])          # floor of the bowl there
shield_ = turn([(0, .0480), (.0125, .0474), (.0160, .0452), (.0170, .0420), (.0170, .0390), (.0159, .0390), (.0158, .0415), (.0148, .0440), (.0118, .0459), (0, .0464)], (SX + .008, SY, BZ), (-1, 0, 0), 40)
shield_ += rbox((SX - .0140, SY, BZ - .0160), (.0400, .0036, .0016), .0006, 4)
bulb_ = U(cyl((SX + .004, SY, BZ), (SX - .0270, SY, BZ), .0058, n=20), ball((SX - .0270, SY, BZ), .0058, 16), cyl((SX + .004, SY, BZ), (SX - .0060, SY, BZ), .0105, n=24))
LR('headlight', 'Headlight', 'Glass & lights', [(glass_h, 'lens'), (house_h, 'reflector'), (cup_h, 'chrome'), (bulb_, 'bulb'), (seal_h, 'black'), (shield_, 'reflector')],
   true={2: mir_h}, src='pho', ex=(-1.5, .30, .25), fn='High and low beam in one lamp.', note='Outline, the seam to the turn signal and the bulb shield are measured in a large photo of the same model. The curve and depth of the mirror are worked out so that it fits between them.')
LR('turn_signal', 'Front turn signal', 'Glass & lights', [(U(glass_t, ribs_t), 'lens'), (house_t, 'reflector'), (cup_t, 'chrome'), (U(leaf_, cover_t), 'amber'), (U(seal_t, bar_h), 'black')],
   true={2: mir_t}, src='pho', ex=(-1.35, .55, .25), fn='Amber turn signal, parking light and side marker in one lamp.', note='Outline, amber reflector and ribs are measured in a large photo of the same model; the amber cover behind the ribs is by eye. A lamp of its own: Toyota lists it as 81510-08020, and the owner’s manual takes it off with one Phillips screw to change the bulb.')
# fog lamp 81210-08010: flat on top, rounded below, upright flutes on both sides of a shield over the bulb, as Toyota draws it. It stands in the black insert of the recess
FOGL = soft(once(FOGL_), .3)
FOG_Y, FOG_Z = .6680, .3730
fz_ = lambda e: frontv(FOGL, *FX, 0, e) ^ box((-.70, .667, .37), (.24, .2, .2))
fbw = lambda a, b: skin.bumper('f', -a) - skin.bumper('f', -b)               # a layer behind the bumper's skin
fx = skin.front_x(FOG_Y, FOG_Z, .030)
flutes = U([box((-.75, y, .37), (.3, .0022, .1)) for y in (*np.arange(.614, .645, .0062), *np.arange(.692, .728, .0062))])
LR('fog', 'Fog light', 'Glass & lights', [(slim(fbw(.0150, .0360) ^ (fz_(.0016) - fz_(-.0030)), 700) - cover_f, 'black'), (slim(fbw(.0165, .0200) ^ fz_(-.0026), 700), 'lens'),
   (slim(U(fbw(.0430, .0465) ^ fz_(-.0030), fbw(.0205, .0440) ^ (fz_(-.0030) - fz_(-.0055)), fbw(.0400, .0440) ^ fz_(-.0050) ^ flutes), 2400), 'reflector'), (U(rbox((fx, FOG_Y, FOG_Z + .0020), (.0100, .0300, .0190), .0045, 8)), 'chrome'), (U(ball((fx + .0100, FOG_Y, FOG_Z), .0060, 14)), 'bulb')],
   src='pho', ex=(-1.55, .2, -.05), fn='Low, wide beam for poor visibility.', note='Its form is Toyota’s drawing of the lamp, 81210-08010; its place and the shape of its recess are measured in photos of the same model. The 2003 brochure lists fog lamps for the XLE only.')
tl_ = lambda d: corner(TAILL, TAIL_N, d=d) - (hatch_zone if d >= 0 else frontv(HATCH, *RX, .01, G * 2 - d))
tz = tl_(-.0042)
tw = corner([(x, y, z) for x, y, z in LN['clear_side'][::2]], TAIL_N) ^ tz
LR('taillight', 'Tail light', 'Glass & lights', [((band(.0003, .0046) ^ tz) - tw - flute(tz, 1.0000, 1.0760), 'red'), (band(.0003, .0048) ^ tw, 'lens'), (band(.0002, .0180) ^ (tl_(-.0004) - tz), 'black'), (U((band(.0320, .0360) ^ tz) - tw, band(.0060, .0360) ^ (tz - tl_(-.0064))), 'reflector'), (band(.0240, .0280) ^ tw, 'reflector')],
   src='pho', ex=(1.45, .35, .2), fn='Brake, tail and turn signal lamp at the corner of the body.', note='Outline and the clear window are measured in a large photo of the same model.')
slo = [(-.1720, 1.5920), (-.1650, 1.6270), (-.1000, 1.6315), (.1000, 1.6315), (.1650, 1.6270), (.1720, 1.5920), (.1620, 1.5860), (.1000, 1.5855), (-.1000, 1.5855), (-.1620, 1.5860)]
slo = [(p[0], p[1]) for p in soft(slo, .012)]
PARTS['hatch']['geo'][0] = (PARTS['hatch']['geo'][0][0] - (band(-.01, .0148) ^ frontv(slo, *RX, 0, -.0070) ^ box((3.45, 0, 1.6), (.4, 1, .2))), 'paint')
sl_l = band(-.0075, -.0003) ^ frontv(slo, *RX, 0) ^ box((3.45, 0, 1.6), (.4, 1, .2))                                       # it stands outside, on the hatch above the glass
sl_l -= band(-.0050, .0009) ^ frontv(slo, *RX, 0, -.0025)
sl_h = band(.0010, .0140) ^ frontv(slo, *RX, 0, -.0080) ^ box((3.45, 0, 1.6), (.4, 1, .2))
sl_s = [tuple(on_hatch(s * .1000, 1.6090, .0080)[0]) for s in (-1, 1)]
sl_F = on_hatch(.1000, 1.6090)[1]
sl_l -= U([cyl(np.array(q) - sl_F[:, 2] * .02, np.array(q) + sl_F[:, 2] * .01, .0030, n=14) for q in sl_s])
P('stoplight', 'High center stop light', 'Glass & lights', [(sl_l, 'red'), (sl_h, 'black')], ex=(1.45, 0, .55), hinge='hatch', pivot=HATCH_HINGE, src='pho', fn='Third brake light, on the hatch above the back window.', note='Place, width and height are measured in a photo, where its two screws show through the lens. Toyota draws it as 81570-08010.',
  seats={0: sl_s})

# ---- welded inner structure -------------------------------------------------------------------------------------
arch = lambda i: (lambda x, z, e: cyl((x, .55, z), (x, 1.2, z), e + .022, n=96))(*skin.ARCH[i])
sh = band(.024, .040) - both(U(arch(0), arch(1), side(DOOR_F, .05, -.035), side(DOOR_S, .05, -.035), side(BAND, 0, -.004))) - frontv(WSHIELD, .10, 1.45, .03, -.02) - frontv(HATCH, *RX, .04, -.03) - wheel_cut
sh -= both(box((1.564, .882, .895), (.013, .080, .110)))                     # room for the end of the lock
sh -= both(U(frontv(HLAMP, *RX, 0, .004) ^ half_ ^ band(0, .046), tl_(.0030) ^ band(0, .046), box((3.650, .7350, .9400), (.110, .040, .040))))
sh = sh ^ box((2.12, 0, 1.10), (3.60, 3, 1.62)) - box((.33, 0, 1.0), (.20, 1.45, .3))
sh = U([c for c in sh.decompose() if c.volume() > 5e-5])
posts = both(U(ext([(x - .0250, z) for x, z in B_CUT] + [(x + .040, z) for x, z in B_CUT[::-1]], .55, 1.0, 'xz') ^ band(.040, .085)))
bows = band(.028, .052) ^ U([box((x, 0, 1.65), (.06, 1.2, .3)) for x in (1.20, 1.68, 2.16, 2.64, 3.12)])
sh = sh - topv(symx([(1.24, 0), (1.30, .47), (3.30, .46), (3.36, 0)]), 1.50, 1.9, .06) - (belly ^ box((3.4, 0, .2), (2, 3, .463))) - mirror(fpock)
sh -= both(U(box((3.7080, .6310, .6190), (.0500, .0610, .0740)), box((3.5870, .7350, .4500), (.5600, .2800, .0380))))                     # room for the corner of the bumper beside the hatch, and for the edge of the floor
sh -= both(cyl((3.4400, .60, .7450), (3.4400, .95, .7450), .0860, n=40))                     # openings for the rear speakers (interior.py)
JAMB = (1.5690, .8570, .7000)                                              # where the front door presses its switch: front face of the pillar behind it
jx, jy, jz = JAMB
SWT, CNT = (1.6334, .8810, .6300), (1.6359, .8790, .8000)                            # on the rear face of the pillar, where the sliding door comes to rest: its light switch, and the spring contacts that feed its lock
jhole = both(U(cyl((SWT[0] - .05, SWT[1], SWT[2]), (SWT[0] + .01, SWT[1], SWT[2]), .0078, n=20), cyl((SWT[0] - .03, SWT[1], SWT[2] - .0220), (SWT[0] + .01, SWT[1], SWT[2] - .0220), .0026, n=12), rbox((CNT[0] - .0120, CNT[1], CNT[2]), (.0400, .0150, .0460), .003, 6),
    cyl((jx - .01, jy, jz), (jx + .05, jy, jz), .0078, n=20), cyl((jx - .01, jy, jz - .0220), (jx + .03, jy, jz - .0220), .0026, n=12)))
sh, posts, bows = sh - jhole, posts - jhole, bows - jhole
jsw = plug((jx + .0240, jy, jz), (1, 0, 0), (0, 0, 1), .010, .009, .012)
LR('door_switch', 'Door switch', 'Electrical', [(U(M.batch_hull([cyl((jx - .0032, jy, jz + e), (jx - .0002, jy, jz + e), .0098, n=28) for e in (0, -.0220)]) - cyl((jx - .01, jy, jz - .0220), (jx + .01, jy, jz - .0220), .0026, n=12), turn([(0, -.0125), (.0042, -.0125), (.0088, -.0070), (.0088, -.0050), (.0066, -.0038), (.0066, 0), (0, 0)][::-1], (jx - .0010, jy, jz), (1, 0, 0), 28), cyl((jx - .001, jy, jz), (jx + .0245, jy, jz), .0070, n=20)), 'black'), (jsw[0], 'plastic'), (jsw[1], 'loom')],
   ex=(-.10, .34, 0), src='est', fn='A rubber button in the door frame. The door presses it; open, the cabin light and the warning lamp come on.', note='Shape after photos of Toyota’s part (84231-08030). Its height on the pillar is estimated.', seats={0: [(jx - .0032, jy, jz - .0220)], 1: [(jx + .0300, jy, jz + .0045)]})
ssw = plug((SWT[0] - .0240, SWT[1], SWT[2]), (-1, 0, 0), (0, 0, 1), .010, .009, .012)
LR('slide_switch', 'Sliding door switch', 'Electrical', [(U(M.batch_hull([cyl((SWT[0] + .0002, SWT[1], SWT[2] + e), (SWT[0] + .0030, SWT[1], SWT[2] + e), .0098, n=28) for e in (0, -.0220)]) - cyl((SWT[0] - .01, SWT[1], SWT[2] - .0220), (SWT[0] + .01, SWT[1], SWT[2] - .0220), .0026, n=12), turn([(0, 0), (.0066, 0), (.0066, .0022), (.0084, .0030), (.0084, .0040), (.0042, .0062), (0, .0062)], (SWT[0] + .0002, SWT[1], SWT[2]), (1, 0, 0), 28), cyl((SWT[0] - .0245, SWT[1], SWT[2]), (SWT[0] + .001, SWT[1], SWT[2]), .0070, n=20)), 'black'), (ssw[0], 'plastic'), (ssw[1], 'loom')],
   ex=(.10, .34, 0), src='est', fn='The sliding door presses it when it is shut. Open, the cabin light and the warning lamp come on.', note='The same part as in the front door frame (84231-08030). Its place on the pillar is estimated.', seats={0: [(SWT[0] + .0030, SWT[1], SWT[2] - .0220)], 1: [(SWT[0] - .0300, SWT[1], SWT[2] + .0045)]})
CTZ = [-.0120, -.0040, .0040, .0120]
LR('slide_contact', 'Sliding door contacts, body side', 'Electrical', [(U(rbox((CNT[0] + .0010, CNT[1], CNT[2]), (.0018, .0190, .0640), .0008, 6), rbox((CNT[0] - .0100, CNT[1], CNT[2]), (.0210, .0136, .0440), .0020, 6)) - U([cyl((CNT[0] - .01, CNT[1], CNT[2] + e * .0275), (CNT[0] + .01, CNT[1], CNT[2] + e * .0275), .0024, n=12) for e in (-1, 1)]), 'black'), (U([cyl((CNT[0] + .0010, CNT[1], CNT[2] + z), (CNT[0] + .0042, CNT[1], CNT[2] + z), .0020, n=14) for z in CTZ]), 'brass')] + [(q, k) for q, k in zip(plug((CNT[0] - .0200, CNT[1], CNT[2]), (-1, 0, 0), (0, 0, 1), .016, .011, .012, 4), ('white', 'loom'))],
   ex=(.12, .40, .05), src='est', fn='A sliding door cannot have a cable that bends with every opening, so its lock gets current through these spring contacts, and only while the door is shut.', note='After Toyota’s drawings (84261, 84262). How many contacts there are depends on equipment. Place estimated.', seats={0: [(CNT[0] + .0019, CNT[1], CNT[2] + e * .0275) for e in (-1, 1)], 1: [(CNT[0] - .0260, CNT[1], CNT[2] + .0050)]})
DPX = 1.6421                                                              # the door's own half of the contacts, in its front edge
LR('slide_pins', 'Sliding door contacts, door side', 'Electrical', [(rbox((DPX - .0009, CNT[1], CNT[2]), (.0018, .0190, .0640), .0008, 6) - U([cyl((DPX - .01, CNT[1], CNT[2] + e * .0275), (DPX + .01, CNT[1], CNT[2] + e * .0275), .0024, n=12) for e in (-1, 1)]), 'black'), (U([rbox((DPX - .0017, CNT[1], CNT[2] + z), (.0010, .0090, .0050), .0004, 4) for z in CTZ]), 'brass')],
   ex=(-.10, 1.15, .05), hinge='slide', pivot=(2.6, .92, .9), src='est', fn='The other half of the contacts. When the door shuts, its pads meet the spring pins on the pillar.', note='After Toyota’s drawing (84261). Place estimated.', seats={0: [(DPX - .0018, CNT[1], CNT[2] + e * .0275) for e in (-1, 1)]})
P('body_shell', 'Unibody shell', 'Body', [(U(sh, posts, bows), 'primer'), (both(U(pipe([dp(1.5790, .8950, .0340), dp(1.5590, .8950, .0340), dp(1.5555, .8950, .0370), dp(1.5555, .8950, .0450), dp(1.5590, .8950, .0480), dp(1.5790, .8950, .0480)], .0034, 10, 4), slab(rec(1.5735, 1.5765, .8700, .9200), .0400, .0700, .0005))), 'steel')], ex=(0, 0, 2.15), fn='The welded cage that carries every load. This van has no separate frame.')
SPR = (2.79, .545)                                              # rear spring axis
spring_hole = lambda r: cyl((*SPR, .30), (*SPR, .6125), r, n=36)
wellr = lambda x: ((cyl((x, .50, .334), (x, .86, .334), .412, n=48) - cyl((x, .4, .334), (x, 1.0, .334), .400, n=48) + (cyl((x, .50, .334), (x, .512, .334), .412, n=48))) ^ box((x, .7, .7004), (1, .6, .6592))) - box((x, .5, .30), (1, .0244, .204))
floor_poly = [(.36, .56), (.44, .50), (.62, .405), (1.0, .395), (2.45, .395), (2.62, .47), (3.30, .47), (3.42, .44), (3.86, .44)]
floor = ext(floor_poly + [(x, z - .008) for x, z in floor_poly[::-1]], -.862, .862, 'xz')
ribs = U([stamp((1.55, y, .3935), (1.55, .055, .018), .007, 2) for y in (-.66, -.50, -.34, .34, .50, .66)] + [stamp((3.0, y, .466), (.60, .055, .018), .007, 2) for y in (-.45, -.25, 0, .25, .45)])
tunnel = ext([(-.13, .385), (-.10, .455), (.10, .455), (.13, .385)], .55, 2.50, 'yz', .02) - ext([(-.122, .37), (-.093, .447), (.093, .447), (.122, .37)], .5, 2.6, 'yz', .02)
floor_m = (floor - ext([(-.122, .3), (-.093, .447), (.093, .447), (.122, .3)], .55, 2.50, 'yz', .02) - wheel_cut) + ribs + tunnel
floor_m = floor_m ^ level(.03) - both(U(cyl((WHEELBASE, .4998, .334), (WHEELBASE, 1, .334), .4118, n=48), spring_hole(.0702))) - box((3.8985, 0, .44), (.20, 1.16, .05)) - box((3.8810, 0, .44), (.20, 1.006, .05))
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
    zc = [.332, .351, .351] if e > 0 else [.332, .332, .3768]                                     # the last one runs flat over the muffler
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
    pad = U(box((2.419, .6640, .38025), (.138, .165, .0135)), box((2.420, .681, .37255), (.138, .042, .0038))) - box((2.419, .6195, .3790), (.132, .070, .0111)) - box((2.419, .752, .3790), (.132, .090, .0111)) - U([cyl((2.42 + q, .683, .36), (2.42 + q, .683, .39), .0045, n=10) for q in (-.054, .054)])
    r += U(pad, box((2.3583, .5370, .38025), (.0165, .089, .0135)))
    # spring seat: a pressed tower standing on the rail, with a cup that locates the coil
    c = lambda z0, z1, q: cyl((*SPR, z0), (*SPR, z1), q, n=36)
    r -= c(.430, .470, .0690)
    r += U((c(.440, .6125, .0702) - c(.43, .6094, .0684)) ^ box((SPR[0], .40, .50), (.2, .2020, .3)), c(.6094, .6125, .0702), c(.598, .6100, .0455) - c(.588, .618, .0400),
           [ext([(.512, .6115), (.600, .6115), (.600, .616), (.528, .678), (.512, .678)], x - .0013, x + .0013, 'yz') for x in (2.752, 2.828)])
    # pressed grooves that fold first in a crash, access and drain holes
    r -= U([stamp((x, .474, .464), (.014, .0024, .080), .001, 1) for x in (-.735, -.690, -.645)], [cyl((x, .46, .464), (x, .53 if e < 0 and -.3 < x < 0 else .48 if e < 0 or x > .1 else .50, .464), .013, n=16) for x in (-.40, -.18, .04 if e < 0 else .010, .22)], [cyl((x, .555, .30), (x, .555, .33 if e < 0 or x < 1.2 else .36), .010, n=14) for x in (.88, 1.10, 1.44, 1.80)],
           [cyl((x, .460 if x < 3.3 else .540, .38), (x, .460 if x < 3.3 else .540, .41), .010, n=14) for x in (2.95, 3.20, 3.62)])
    r -= cyl((.054, .655, .5078), (.054, .655, .53), .1402, n=48)                                 # the strut tower's foot laps over the rail here
    return r, core


strapb = U([U(box((x, y, (.3612 + zf(x - .015) + .0008) / 2), (.0300, .0420, zf(x - .015) + .0008 - .3612))) - U(cyl((x, y, .35), (x, y, .43), .0045, n=12), box((x, y, .3900), (.0252, .0480, .0530))) for x in (1.7345, 2.5340) for y in (.060, .390)])      # four small hat brackets under the floor for the two tank straps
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
rails = (rails ^ box((-4.15, 0, 0), (10, 9, 9))) + (mirror(rails) ^ box((5.85, 0, 0), (10, 9, 9)))                 # behind x .85 the two sides change places: the fuel tank hangs on the driver's side (chassis.py)
P('rails', 'Frame rails and cross members', 'Body', [(rails, 'undercoat')], ex=(0, 0, .30), fn='Pressed hat sections welded up to the floor. Subframe, rear axle, springs, fuel tank and both bumper bars mount to them.', note='Section sizes and routing are estimated around the parts they carry. The left rail steps out by 41 mm beside the gearbox: Toyota’s section of the A541E (40-1, D07436) puts the gearbox’s end 438 mm from the engine, good to 8 mm, and with the engine where it stands here a straight rail would leave no room.')
wbead = lambda y: rev([(.408, y - .012), (.412, y - .012), (.4155, y - .007), (.4155, y + .007), (.412, y + .012), (.408, y + .012)], (WHEELBASE, 0, .334), (0, 1, 0), 48)
wh = U(wellr(WHEELBASE), [wbead(y) ^ box((WHEELBASE, .7, .80), (1, .6, .50)) for y in (.58, .67, .76)], U([hull(*[cyl((WHEELBASE + r * math.cos(t), y, .334 + r * math.sin(t)), (WHEELBASE + r * math.cos(t), .505, .334 + r * math.sin(t)), w, n=8) for r in (.20, .355) for y, w in ((.4935, .0085), (.4990, .0150))]) for t in np.radians((28, 59, 90, 152))]) ^ box((WHEELBASE, .7, .87), (1, .6, .80)))
STM = (2.962, .600)                                                       # where the stem of the rear shock goes through
wh = U(wh.simplify(.0003), cyl((*STM, .7255), (*STM, .7445), .0235, n=36)) - cyl((*STM, .70), (*STM, .80), .0115, n=24) - spring_hole(.0702)
wh_r = wh - pipe(neck[3:], .0245, 12, smooth=False) - pipe(neck[3:14] + [-.010, .004, .0215], .0085, 8, smooth=False)
P('wheelhouses', 'Rear wheel housings', 'Body', [(U(wh, mirror(wh_r)), 'undercoat')], ex=(0, 0, .68), fn='Inner arches over the rear tires.')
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
PARTS['firewall']['geo'][0] = (PARTS['firewall']['geo'][0][0] - box((.245, .076, 1.065), (.060, .170, .060)), 'primer')                      # the wiper gearbox reaches in here
tower = rev([(.0370, 0), (.100, 0), (.105, -.010), (.112, -.26), (.140, -.34), (.140, -.35), (.106, -.26), (.099, -.014), (.097, -.0078), (.0370, -.0078)], (.054, .655, .858), (0, 0, 1), 48)
tower -= U([cyl((.054 + .0500 * math.sin(a), .655 + .0500 * math.cos(a), .84), (.054 + .0500 * math.sin(a), .655 + .0500 * math.cos(a), .87), .0052, n=14) for a in np.radians((30, 150, 270))])        # the strut mount's hub and its three studs come up through here
apron = U(rbox((-.215, .714, .660), (.93, .010, .30), .004), rbox((-.215, .625, .513), (.93, .180, .008), .003), tower, rbox((-.22, .728, .800), (1.02, .030, .05), .010)) - cyl((.054, .655, .56), (.054, .655, .8500), .0965, n=48)
behind_lamp = both(hl_(.002)) - U(level(.068) - both(tip_), level(.0375) ^ both(tip_))                           # room for the headlights: the frame passes behind them
apron = (apron ^ level(.02) - cyl((0, .54, .334), (0, 1.1, .334), .404, n=96)) - behind_lamp
apron = max(apron.decompose(), key=lambda c: c.volume())
LR('apron', 'Strut tower and inner fender', 'Body', [(apron, 'primer')], ex=(-.15, .55, .5), fn='Takes the full load of the front suspension strut into the body.')
holes = U([cyl((-.670, y, .7), (-.670, y, .9), .0055, n=14) for y in (-.262, -.231, -.158, .0, .144, .260)], [cyl((-.668, y, .7), (-.668, y, .9), .0055, n=14) for y in (.3257, -.3228)], [box((-.6965, y, .795), (.0130, .0130, .06)) for y in (.3225, -.3233)])      # the row on top, and bolt and slot of the two radiator straps
TOP_ = [(-.6565, .7700), (-.6565, .8000), (-.6595, .8030), (-.6850, .8030), (-.7030, .7870), (-.7310, .7870), (-.7310, .7630)]      # top rail from the side; its edges are read from the photo
# ---- radiator support, after Toyota's drawings of 53201, 53202, 53205 and 53281: pressed pieces welded together. The drawings have no scale: lengths follow what stands around it. y to the right half, mirrored
RT = .0024                                                       # thickness of the sheet
WINGF = [(-.690, .404), (-.679, .422), (-.645, .460), (-.6205, .491), (-.595, .530), (-.552, .595), (-.529, .636), (-.486, .709)]          # front and rear edge of the arm that sweeps back behind the headlight: both are read from the photo
WINGR = [(-.427, .709), (-.437, .690), (-.456, .655), (-.482, .613), (-.510, .566), (-.547, .516), (-.585, .470), (-.615, .432), (-.637, .404)]
flow = lambda q, r: max(off(off(off(off(outline(q), r), -2 * r), r), 0).to_polygons(), key=len)          # an outline with its corners rounded both ways
arm2 = [(-.7280, .360), (-.7140, .384), *WINGF, *WINGR, (-.6520, .384), (-.6590, .360)]
mid2 = [(-.6565, .7300), (-.6565, .8000), (-.6595, .8030), (-.6850, .8030), (-.7030, .7870), (-.7310, .7870), (-.7310, .7300)]          # the middle from the side; its edges are read from the photo
um = join(splate(mid2, -.0300, .3900, 'xz', .0030), splate(flow(arm2, .0050), .7300, .7868, 'xy', .0030), splate(off(CS([flow(arm2, .0050)]), -.0115).to_polygons()[0], .7600, .7912, 'xy', .0022), k=.0060)
um = SD(lambda p, s=um: np.maximum(s(p), -(np.maximum(s(p) + RT, -(p[:, 2] - .7000)))), um.lo, um.hi)          # a sheet that follows the outside, open below
um = cut(um, sbox((-.6, .4, .7340), (.6, 1.2, .0280), .001), sbox((-.6400, .20, .7460), (.0560, 1.2, .0440), .001), sbox((-.5650, .56, .7460), (.24, .3150, .0440), .001), k=.0005)          # its rear edge is turned down less than the front one
um = slim(cast(um, .0014, .00016), 5200) ^ box((-.6, .4000, .78), (.5, .8000, .2))
oval = lambda x, y, z, w, h, d=.06: M.batch_hull([cyl((x - d / 2, y + s * (w - h) / 2, z), (x + d / 2, y + s * (w - h) / 2, z), h / 2, n=20) for s in (-1, 1)])
um = both(um) - holes - both(U([cyl((x, y, .75), (x, y, .80), r, n=20) for x, y, r in ((-.494, .648, .0065), (-.517, .611, .0045), (-.462, .692, .0050))])) - both(U([oval(-.7310, y, .7675, .056, .015) for y in (.115, .215, .315)]))
tray = lambda o, a, b, plane, r=.0030, t=RT: cut(splate(o, a, b, plane, r), splate(max(off(outline(o), -t).to_polygons(), key=len), a + t, b + .02, plane, max(r - t, .0008)), k=.0004)          # a panel with its edge turned to one side
LX = -.7763                                                     # face that the hood latch is bolted to
face_ = flow([(-.0620, .7740), (.0740, .7740), (.0740, .7160), (.0610, .6640), (.0380, .6560), (.0290, .6770), (-.0290, .6770), (-.0420, .6600), (-.0600, .6640), (-.0650, .7100)], .0035)
lat = join(tray(face_, LX, LX + .0130, 'yz', .0026), splate([(LX + .0010, .7716), (LX + .0010, .7740), (-.7240, .7866), (-.7240, .7842)], -.0600, .0720, 'xz', .0008), [splate([(LX + .0010, .7735), (-.7280, .7850), (-.7280, .7560), (LX + .0110, .7040)], y - RT / 2, y + RT / 2, 'xz', .0008) for y in (-.0600, .0720)], k=.0022)          # the holder of the hood latch, which hangs from the middle
lat = slim(cast(lat, .0011, .00014), 2600) - U([cyl((LX - .01, y, z), (LX + .02, y, z), r, n=24) for y, z, r in ((.0, .7230, .0110), (.0610, .6800, .0035), (.0480, .6650, .0035))]) + U([cyl((LX - .0120, -.0510, .6700), (LX + .001, -.0510, .6700), .0040, n=18), cyl((LX - .0030, -.0510, .6700), (LX + .001, -.0510, .6700), .0068, n=6)])
# the rest is drawn where it stands, 12 mm lower than the photo of a van with a lighter load shows the top (front.DOWN)
PX = -.6765                                                     # front face of the side panels, behind receiver tank and lamps
side_ = flow([(.3690, .2960), (.4600, .2960), (.4660, .4050), (.4700, .5500), (.4980, .5780), (.4980, .6480), (.4700, .6600), (.4660, .7480), (.4620, .7560), (.3690, .7560)], .0050)
sp = tray(side_, PX, PX + .0230, 'yz')
arm3 = flow([(.4500, .5760), (.5600, .5720), (.6260, .5560), (.6600, .5260), (.6780, .5180), (.7060, .5180), (.7060, .5960), (.6500, .5960), (.5700, .6160), (.5140, .6160), (.4960, .6400), (.4500, .6480)], .0050)
sp = join(sp, tray(arm3, PX + .0004, PX + .0190, 'yz'), k=.0030)          # the arm below the headlight with its short post
sp = join(sp, splate([(-.6960, .6700), (PX + .0030, .6700), (PX + .0030, .7050), (-.6960, .7050)], .5936, .5960, 'xy', .0010), [srod((PX - .0002, y0, z0), (PX - .0002, y1, z1), .0028) for y0, z0, y1, z1 in ((.3860, .6400, .4520, .6400), (.3860, .5380, .4540, .5380), (.3860, .4300, .4500, .4300), (.5450, .6040, .6500, .5760))], k=.0022)
sp = join(sp, [meet(splate(flow(q, .0025), PX - .0022, PX + .0020, 'yz', .0010), k=.001) for q in ([(.3830, .7280), (.4130, .7280), (.3860, .6700)], [(.4260, .7280), (.4530, .7280), (.4530, .6700)])], k=.0012)
sp = slim(cast(sp, .0013, .00015), 5200)
sp -= U([cyl((PX - .02, y, z), (PX + .03, y, z), r, n=n) for y, z, r, n in ((.3950, .7150, .0045, 20), (.4430, .7150, .0045, 20), (.4180, .5900, .0050, 20), (.3890, .4900, .0040, 18), (.3990, .5000, .0040, 18), (.4120, .4950, .0040, 18), (.6000, .5900, .0085, 28), (.6880, .5400, .0060, 20), (.6880, .5750, .0045, 20))], oval(PX, .4150, .3420, .050, .020, .08), cyl((-.6870, .6880, .58), (-.6870, .6880, .61), .0045, n=20), cyl((PX - .02, .5025, .6325), (PX + .03, .5025, .6325), .0145, n=32), cyl((PX - .02, .4420, .6750), (PX + .03, .4420, .6750), .0125, n=28), [oval(PX, .3660, z, .032, .026, .08) for z in (.5880, .6680)])          # a hole for the harness, two notches for the lines of the air conditioning
plate_ = [(-.7620, .4240), (-.7500, .4150), (-.6740, .4150), (-.6740, .5190), (-.7520, .5190), (-.7620, .5110)]          # plate on the inner side of the frame rail: four holes round a large one
rp = ext(outline(plate_, .004), .4714, .4738, 'xz') + ext(outline([(.4738, .4180), (.4738, .5170), (.4420, .5170), (.4420, .4560), (.4560, .4180)], .003), PX - .0025, PX - .0001, 'yz') + U([M.batch_hull([box((PX - .0100, .4725, z), (.0200, .0020, .0022)), box((PX - .0014, .4590, z), (.0020, .0260, .0022))]) for z in (.4400, .4670, .4940)])
rp -= U([cyl((x, .46, z), (x, .48, z), r, n=n) for x, z, r, n in ((-.7440, .4340, .0050, 18), (-.7060, .4340, .0050, 18), (-.7440, .5010, .0050, 18), (-.7060, .5010, .0050, 18), (-.7250, .4675, .0120, 32))], [cyl((-.69, .4490, z), (-.66, .4490, z), .0035, n=16) for z in (.4670, .5050)])
low3 = catmull([(-.7400, .3500, 0), (-.7300, .3500, 0), (-.7240, .3440, 0), (-.7190, .2950, 0), (-.7160, .2740, 0), (-.7080, .2670, 0), (-.6900, .2660, 0), (-.6200, .2660, 0), (-.6100, .2680, 0), (-.6060, .2740, 0), (-.6050, .2830, 0)], 5)[:, :2]
e_ = np.gradient(low3, axis=0)
n_ = np.column_stack([-e_[:, 1], e_[:, 0]]) / np.linalg.norm(e_, axis=1)[:, None] * RT / 2
trough = splate(np.vstack([low3 + n_, (low3 - n_)[::-1]]).tolist(), -.0200, .4720, 'xz', .0006)          # lower cross member: a trough that the lower tank of the radiator stands in
cup = lambda x, y: slathe([(.0110, .2870), (.0150, .2870), (.0215, .2665), (.0240, .2650), (.0240, .2640), (.0190, .2640), (.0130, .2846), (.0110, .2846)], (x, y, 0), (0, 0, 1), .0004)
trough = join(trough, [srod((x, -.02, .2674), (x, .25, .2674), .0024) for x in (-.6880, -.6560)], cup(-.6250, .2980), k=.0030)
stand = tray(flow([(.3730, .2680), (.4580, .2680), (.4610, .4020), (.4460, .4160), (.4300, .4160), (.4240, .4040), (.4020, .4040), (.3960, .4160), (.3730, .4160)], .0030), PX + .0026, PX + .0200, 'yz', .0024)          # post at its end, inside the side panel
ear3 = tray(flow([(.4560, .2700), (.4760, .2720), (.4900, .3040), (.5300, .3040), (.5420, .3140), (.5420, .3820), (.5200, .4040), (.4760, .4000), (.4560, .3480)], .0050), -.7150, -.7010, 'yz', .0026)          # ear beyond the panel
lowm = slim(cast(join(trough, stand, ear3, k=.0025), .0013, .00015), 5600) ^ box((-.7, .4000, .35), (.4, .8000, .5))
lowm = both(lowm) - both(U([oval(-.7215, y, .3130, .070, .022) for y in (.085, .205, .325)], [cyl((-.6720, y, .25), (-.6720, y, .28), .0060, n=20) for y in (.120, .250, .400)], cyl((-.6250, .2980, .25), (-.6250, .2980, .30), .0106, n=32), cyl((-.73, .5160, .3300), (-.69, .5160, .3300), .0090, n=28), cyl((-.73, .5160, .3780), (-.69, .5160, .3780), .0050, n=20), cyl((-.68, .4150, .3420), (-.64, .4150, .3420), .0120, n=24)))
P('rad_support', 'Radiator support', 'Body', [(um + lat, 'primer')], ex=(-.95, 0, .1), fn='Front frame that locates the radiator, headlights and hood latch.', note='Its pieces have the forms of Toyota’s own drawings of them (53201, 53202, 53205 and 53281-08010), which carry no scale. The row of holes on top and both edges of the arms that sweep back are read from the engine bay photo. All other lengths follow the parts it holds.')
for k in ('hood_latch', 'hood_prop'):
    lower(PARTS[k], True)
lower(PARTS['rad_support'], fine=.022)
PARTS['rad_support']['geo'] = [(PARTS['rad_support']['geo'][0][0], 'primer'), (both(sp), 'primer'), (both(rp), 'primer'), (lowm, 'primer')]
P('headliner', 'Headliner', 'Interior', [(band(.055, .068) ^ topv(symx([(1.10, 0), (1.16, .53), (3.34, .51), (3.40, 0)]), 1.45, 1.8, .04), 'cloth_light')], ex=(0, 0, 2.42), fn='Fabric-covered roof lining.')
SX = (.51, 2.53)
sec_ = outline([(.7985, .384), (.8045, .390), (.8665, .390), (.8725, .384), (.8725, .340), (.8640, .322), (.8420, .3185), (.8420, .300), (.8375, .300), (.8375, .3185), (.8070, .322), (.7985, .334)])
sill_ = ext(sec_, *SX, 'yz') - U([ext(off(sec_, -.0022), *q, 'yz') for q in ((SX[0] - .01, SX[0] + .05), (SX[1] - .05, SX[1] + .01))])
sill_ -= U([cyl((x, .79, .356), (x, .803, .356), .016, n=20) for x in np.arange(.72, 2.45, .29)], [cyl((x, .820, .31), (x, .820, .3275), .0060, n=12) for x in (.62, 1.10, 1.58, 2.06, 2.42)], [cyl((x + d, .82, .300), (x + d, .86, .300), .0050, n=12) for x in (.80, 2.28) for d in (-.030, .030)])
sill_ += U([rbox((x, .8398, .3095), (.052, .0085, .016), .002, 6) for x in (.80, 2.28)])
sills = both(slim(sill_.translate([0, -.0500, 0]) ^ level(.005), 520))                     # behind the doors, whose lower edge tucks in
P('rockers', 'Inner rocker beams', 'Body', [(sills, 'undercoat')], ex=(0, 0, .12), fn='Closed beams under the doors. The factory jacking points are along their pinch weld.')

# the measured outlines are dense: merge everything flatter than an eighth of a millimeter
for q in PARTS.values():
    if q['mod'] == __name__:
        q['geo'] = [(m.simplify(.00012).refine_to_length(.055) if t_ in ('paint', 'tan', 'glass', 'privacy') and q['id'] != 'body_shell' else m.simplify(.00012), t_) for m, t_ in q['geo']]      # glossy skins keep short edges: lamps mirror cleanly in them

"""The machines of the paint shop, drawn in 1 cm blocks. Every size that has no source is our own drawing; data/factory/paint.json says which is which.

Local frame of a machine on the line: x with the line, y to its left, z up from the floor it stands on."""
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from geo import U, ball, box, cyl, pipe, place, rbox, rot
import layout as L

R2 = lambda x: round(x, 2)


def kit_shape():
    import kit
    return kit.Shape()


# ---------------------------------------------------------------- what carries the bodies
def _dolly_caster(s, x, e, lead=0.):
    """20 cm iron wheel with a steel tread under a bolted plate. It runs on the floor strip (1.5 cm high), so it starts 1 cm above the floor. lead: how far the pivot stands ahead of the axle; 0 is a fixed one"""
    Y = lambda a, b: sorted((e * a, e * b))
    y = lambda a: e * a
    s.solid('m_steel', cyl((x, y(.42), .11), (x, y(.48), .11), .10, n=64) - cyl((x, y(.40), .11), (x, y(.50), .11), .078, n=64))
    s.solid('m_dark', U(cyl((x, y(.43), .11), (x, y(.47), .11), .088, n=64), cyl((x, y(.41), .11), (x, y(.49), .11), .03, n=32)))
    p = x + lead
    s.box('m_steel', p - .08, p + .08, *Y(.39, .51), .25, .26)                                # mounting plate, four bolts
    for a in (-.065, .065):
        for b in (.40, .50):
            s.box('m_dark', p + a - .01, p + a + .01, *Y(b - .01, b + .01), .26, .27)
    if lead:                                                                                  # turntable and crown of the swivelling one
        s.solid('m_steel', cyl((p, y(.45), .23), (p, y(.45), .25), .05, n=28))
        s.box('m_dark', x - .02, p + .05, *Y(.40, .50), .22, .23)
    for a, b in ((.40, .41), (.49, .50)):                                                     # fork: narrows from the crown to the axle
        if lead:
            s.box('m_dark', x - .02, p + .05, *Y(a, b), .19, .22).box('m_dark', x - .03, p + .02, *Y(a, b), .15, .19).box('m_dark', x - .03, x + .04, *Y(a, b), .08, .15)
        else:
            s.box('m_dark', x - .07, x + .07, *Y(a, b), .21, .25).box('m_dark', x - .05, x + .05, *Y(a, b), .15, .21).box('m_dark', x - .03, x + .03, *Y(a, b), .08, .15)
    for a, b in ((.39, .40), (.50, .51)):
        s.box('m_steel', x - .01, x + .01, *Y(a, b), .10, .12)


def _dolly_post(s, x, y, half, inner, top=.62):
    """Square tube on a bolster, a web plate towards the middle, and the steel rest the body stands on"""
    e = 1 if y > 0 else -1
    s.box('m_grey', x - .03, x + .03, y - .03, y + .03, .42, top - .05)
    for a, b, z in ((.03, .06, .52), (.06, .09, .47)):
        s.box('m_grey', x - .01, x + .01, *sorted((y - e * a, y - e * b)), .42, z)
    s.box('m_grey', x - .05, x + .05, y - half + .01, y + half - .01, top - .05, top - .04)
    s.box('m_dark', x - inner, x + inner, y - half, y + half, top - .04, top - .02).box('m_steel', x - inner + .01, x + inner - .01, y - half + .01, y + half - .01, top - .02, top)


def dolly(s):
    """Floor truck: stands on the floor strips, a pin in the slot of the tow chain pulls it. Two channels, cross members, four bolsters with rests; the rests carry the body at layout.SEAT.
    The inner rests stand under the flat stretch of the body's side members (y .54), the outer ones 10 cm higher where these members rise over the axles (y .47). All of it goes through the ovens, so nothing is rubber"""
    for e in (-1, 1):
        Y = lambda a, b: sorted((e * a, e * b))
        s.box('m_grey', -2.30, 2.30, *Y(.41, .42), .26, .36).box('m_grey', -2.30, 2.30, *Y(.42, .46), .26, .27).box('m_grey', -2.30, 2.30, *Y(.42, .46), .35, .36)      # 10 cm channel, open to the outside
        for x in (-1.90, -1.35, -.55, .85, 1.35, 1.95):
            s.box('m_grey', x - .01, x + .01, *Y(.42, .45), .27, .35)                         # web plates where a load comes in
        _dolly_caster(s, -1.90, e)
        _dolly_caster(s, 1.89, e, .06)
        for x, y, i, top in ((-1.35, .47, .07, .72), (1.35, .47, .07, .72), (-.55, .54, .06, .62), (.85, .54, .06, .62)):
            _dolly_post(s, x, e * y, .05, i, top)
        for a, b in ((2.30, 2.43), (-2.39, -2.30)):
            s.box('m_grey', a, b, *Y(.18, .22), .28, .34)                                     # arms of the bumpers
    for x in (-2.26, -1.90, 0., 1.95, 2.26):
        s.box('m_grey', x - .04, x + .04, -.41, .41, .27, .35)
    for x, y in ((-1.35, .52), (1.35, .52), (-.55, .59), (.85, .59)):
        s.box('m_grey', x - .04, x + .04, -y, y, .36, .42)
    s.box('m_grey', 1.99, 2.22, -.04, .04, .27, .35).box('m_grey', 2.30, 2.43, -.05, .05, .27, .35)      # the pull goes from the pin into the frame
    s.box('m_yellow', 2.34, 2.46, -.06, .06, .23, .27).box('m_yellow', 2.37, 2.45, -.04, .04, .18, .23)   # holder of the tow pin
    s.solid('m_steel', U(box((2.41, 0, .095), (.04, .02, .17)), box((2.41, 0, .095), (.02, .04, .17)), cyl((2.41, 0, .15), (2.41, 0, .18), .03, n=32)))      # 4 cm thick; its end hangs in the slot
    s.box('m_yellow', 2.43, 2.47, -.26, .26, .28, .34).box('m_red', -2.43, -2.39, -.26, .26, .28, .34)    # bumpers, both at one height
    for y in (.14, .30):                                                                      # the magnetic plate that tells the line which color the body gets
        s.box('m_grey', -.01, .01, y - .015, y + .015, .17, .27)
    s.box('m_galv', -.16, .16, .10, .34, .16, .17)
    for i in range(5):
        for y in (.17, .27):
            s.box('m_dark', -.135 + i * .06, -.105 + i * .06, y - .015, y + .015, .15, .16)


def _hanger_trolley(s, x, lead):
    """One free trolley on the lower flange of the rail: four wheels, two side plates, a yoke under the flange and a king pin that carries the load bar through an insulator"""
    H = L.HANG
    s.box('m_dark', x - .10, x + .10, -.08, .08, H - .13, H - .09)                            # yoke, 2 cm under the flange
    for e in (-1, 1):
        s.box('m_dark', x - .10, x + .10, *sorted((e * .07, e * .08)), H - .09, H - .06)
        for d in (-.055, .055):
            c = x + d
            s.box('m_dark', c - .025, c + .025, *sorted((e * .07, e * .08)), H - .06, H + .03)
            s.solid('m_steel', *[cyl((c, e * a, H - .005), (c, e * b, H - .005), q, n=28) for a, b, q in ((.025, .045, .045), (.045, .065, .015), (.085, .095, .015))])      # round work ends in the middle of a block
    for w, a, b in ((.08, .15, .13), (.06, .17, .15), (.04, .20, .17)):
        s.box('m_dark', x - w, x + w, -.03, .03, H - a, H - b)
    if lead:                                                                                 # the dog reaches round the upper flange to the chain; its counterweight lets it drop when the carrier ahead stands still
        for e in (-1, 1):
            s.box('m_yellow', x - .02, x + .02, *sorted((e * .06, e * .07)), H - .09, H + .10)
        s.box('m_yellow', x - .02, x + .02, -.07, .07, H + .10, H + .13).box('m_yellow', x + .08, x + .11, -.05, .05, H - .19, H - .14).box('m_steel', x + .04, x + .08, -.01, .01, H - .18, H - .16)
    else:                                                                                    # the tail that lifts the next carrier's counterweight
        s.box('m_yellow', x - .11, x - .04, -.05, .05, H - .19, H - .17).box('m_yellow', x - .11, x - .07, -.05, .05, H - .17, H - .15)
    s.solid('m_steel', cyl((x, 0, H - .235), (x, 0, H - .205), .02, n=16))
    s.box('m_steel', x - .06, x + .06, -.05, .05, H - .25, H - .24).box('m_red', x - .05, x + .05, -.04, .04, H - .29, H - .25).box('m_steel', x - .06, x + .06, -.05, .05, H - .30, H - .29)
    s.box('m_yellow', x - .08, x + .08, -.05, .05, H - .38, H - .30)                          # riser of the load bar


def _hanger_way(*pts, r=(), n=8):
    """A line in the plane across the hanger with round corners: points (y, z), one radius for every corner"""
    out = [pts[0]]
    for a, b, c, q in zip(pts, pts[1:], pts[2:], r):
        (u0, u1), (v0, v1) = [((p[0] - b[0]) / math.dist(p, b), (p[1] - b[1]) / math.dist(p, b)) for p in (a, c)]
        for i in range(n + 1):
            w = math.pi / 2 * i / n
            out.append((b[0] + q * (u0 + v0 - v0 * math.cos(w) - u0 * math.sin(w)), b[1] + q * (u1 + v1 - v1 * math.cos(w) - u1 * math.sin(w))))
    return out + [pts[-1]]


def hanger(s):
    """Hangs on two trolleys; its middle is the underside of the body. A gate of round tube before and behind the doors, a pan under the load bar against drips, saddles under the sills.
    The lower part has been through the paint bath a thousand times"""
    H, A = L.HANG, L.ARM
    _hanger_trolley(s, A, True)
    _hanger_trolley(s, -A, False)
    s.box('m_yellow', -A - .08, A + .08, -.05, .05, H - .50, H - .38)                          # load bar: 38 cm under the rail, because in the bends at the foot of a slope the rail comes 34 cm down between the trolleys
    s.box('m_galv', -A - .1, A + .1, -.22, .22, H - .51, H - .50)                              # drip pan: what falls from chain, rail and trolleys stays in it
    for e in (-1, 1):
        s.box('m_galv', -A - .1, A + .1, *sorted((e * .21, e * .22)), H - .50, H - .44)
        s.box('m_galv', *sorted((e * (A + .09), e * (A + .1))), -.21, .21, H - .50, H - .44)
    s.box('m_steel', -.05, .05, .05, .11, H - .44, H - .43).box('m_steel', -.05, .05, .11, .12, H - .44, H - .33).box('m_dark', -.09, .09, .08, .16, H - .33, H - .30)      # current collector for the paint bath
    s.box('m_rubber', .05, .23, .11, .12, H - .42, H - .40).box('m_rubber', .22, .23, .06, .11, H - .42, H - .40).box('m_steel', .20, .25, .05, .06, H - .43, H - .39)      # its cable to the load bar
    tide = 1.56                                                                               # the baths reach 1.51 m above the underside of a body at full depth
    top = _hanger_way((-1.19, tide + .005), (-1.19, H - .60), (1.19, H - .60), (1.19, tide + .005), r=(.22, .22))
    for x in (-1.05, 1.05):
        s.box('m_yellow', x - .10, x + .10, -.18, .18, H - .55, H - .51)                       # saddle block under the pan, bolted through it to the load bar
        for y in (-.13, .13):
            s.box('m_dark', x - .06, x + .06, y - .04, y + .04, H - .66, H - .54)
            for d in (-.08, .08):
                s.box('m_dark', x + d - .02, x + d + .02, y - .04, y + .04, H - .57, H - .55).box('m_steel', x + d - .01, x + d + .01, y - .01, y + .01, H - .59, H - .57)
        s.solid('m_yellow', pipe([(x, y, z) for y, z in top], .05, n=24, smooth=False))
        for e in (-1, 1):
            low = _hanger_way((e * 1.19, tide - .005), (e * 1.19, -.09), (e * .615, -.09), r=(.16,))
            s.solid('m_grey', pipe([(x, y, z) for y, z in low], .05, n=24, smooth=False))
            s.box('m_dark', x - .05, x + .05, *sorted((e * .60, e * .72)), -.06, 0.)
            k = 1 if x > 0 else -1                                                            # the sill ends short of the front arm, so the saddles sit on the inner side of the arms
            f = lambda m, y0, y1, z0, z1: s.box(m, *sorted((x - k * .19, x - k * .09)), *sorted((e * y0, e * y1)), z0, z1)
            s.box('m_grey', *sorted((x - k * .19, x - k * .03)), *sorted((e * .80, e * .91)), -.12, -.05)
            f('m_steel', .80, .91, -.05, -.01), f('m_steel', .80, .83, -.01, .01), f('m_steel', .88, .91, -.01, .01)
    for e in (-1, 1):
        s.box('m_grey', -1.01, 1.01, *sorted((e * .62, e * .70)), -.13, -.05)                  # the arms' lower ends are tied along the van; the middle stays open for the lift table


# ---------------------------------------------------------------- lines on the floor and under the roof
FLOOR = [('m_steel', -.50, -.40, 0, .015), ('m_steel', .40, .50, 0, .015), ('m_dark', -.045, .045, 0, .008), ('m_steel', -.075, -.045, 0, .015), ('m_steel', .045, .075, 0, .015)]
RAIL = [('m_steel', -.06, .06, .05, .064), ('m_steel', -.06, .06, .186, .20), ('m_steel', -.006, .006, .064, .186), ('m_dark', -.02, .02, .26, .30), ('m_yellow', -.09, .09, .34, .36), ('m_yellow', -.09, -.07, .20, .36), ('m_yellow', .07, .09, .20, .36)]


def rail_height(o, P, v):
    """Height of the overhead rail above the floor"""
    r = P['rail']
    for t in o['wet'].values():
        if 'flat' in t and t['start'] <= v <= t['end']:
            return L.dip_rail(v - t['start'], t['end'] - t['start'], r['high'], r['low'], r['slope'])
    return r['high']


def bath(s, t, P, low, water, inside=1.45, rim=2.66, full=2.46, anodes=False):
    """A boat-shaped tank, x from the start of the dip. Its floor follows the path of the body's nose and tail"""
    f0, f1, run = t['flat'][0] - t['start'], t['flat'][1] - t['start'], t['end'] - t['start']
    b, w, tan = low - .60, .06, math.tan(math.radians(36))
    x0, x1 = f0 - 2.7, f1 + 2.7
    a0, a1 = x0 - (rim - b) / tan, x1 + (rim - b) / tan
    x0, x1, a0, a1, b = map(R2, (x0, x1, a0, a1, b))
    M = 'm_bath' if not anodes else 'm_cream'
    for y in (-inside - w, inside):                                                          # long walls
        s.prism(M, [(a0, rim), (x0, b), (x1, b), (a1, rim)], R2(y), R2(y + w))
    y0, y1 = -inside - w, inside + w
    s.prism(M, [(x0, b - .06), (x1, b - .06), (x1, b), (x0, b)], y0, y1)
    s.prism(M, [(a0 - .10, rim), (x0, b - .06), (x0, b), (a0, rim)], y0, y1).prism(M, [(a1, rim), (x1, b), (x1, b - .06), (a1 + .10, rim)], y0, y1)
    for y in (y0 - .10, y1):                                                                # rim, ribs and feet
        s.box('m_grey', a0 - .1, a1 + .1, y, y + .10, rim - .10, rim)
        n = round((x1 - x0) / 1.2)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            s.box('m_grey', x - .04, x + .04, y, y + .10, .0, rim - .10)
        for x, k in ((a0, 1), (a1, -1)):
            d = abs(x - (x0 if k > 0 else x1))
            for j in (.12, .5, .8):
                q = x + k * d * j
                s.box('m_grey', q - .04, q + .04, y, y + .10, .0, rim - .10)
    s.box('m_grey', x0, x1, y0 - .10, y1 + .10, 0, .08)
    k = (full - b) / (rim - b)
    s.quads(water, [[(x0 + (a0 - x0) * k, -inside, full), (x1 + (a1 - x1) * k, -inside, full), (x1 + (a1 - x1) * k, inside, full), (x0 + (a0 - x0) * k, inside, full)]])
    s.box(M, a1 + .1, a1 + 1.1, y0, y1, 1.5, rim - .02).box(water, a1 + .16, a1 + 1.04, y0 + .06, y1 - .06, rim - .5, rim - .019)      # the weir at the far end: the surface runs over, dirt and foam with it
    if anodes:
        n = round((x1 - x0) / 1.05)
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n
            for e in (-1, 1):
                s.box('m_white', x - .42, x + .42, *sorted((e * (inside - .13), e * (inside - .03))), b + .25, rim + .06).box('m_steel', x - .03, x + .03, *sorted((e * (inside - .11), e * (inside + .30))), rim + .06, rim + .10)
        for e in (-1, 1):
            s.box('m_red', x0, x1, *sorted((e * (inside + .22), e * (inside + .30))), rim + .10, rim + .16)
    return dict(x0=a0 - .1, x1=a1 + 1.1, y=inside + w + .10, flat=(x0, x1))


def _gangway_pipe(s, m, p, q, r=.024, n=12):
    """A straight round pipe with closed ends, drawn as n long faces"""
    long = math.dist(p, q)
    d = [(b - a) / long for a, b in zip(p, q)]
    u = (1., 0., 0.) if abs(d[1]) > .9 else (0., 1., 0.)
    w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    ring = [[r * (math.cos(2 * math.pi * i / n) * a + math.sin(2 * math.pi * i / n) * b) for a, b in zip(u, w)] for i in range(n)]
    P, Q = ([tuple(a + b for a, b in zip(c, k)) for k in ring] for c in (p, q))
    s.quads(m, [(P[i], P[(i + 1) % n], Q[(i + 1) % n], Q[i]) for i in range(n)])
    return s.fan(m, P[::-1], Q)


def _gangway_bars(s, m, at, a, b, z0, z1, along='y', w=.01):
    """Many bars of one size without their hidden ends: where each begins across, from a to b along"""
    a, b, z0, z1 = map(R2, (a, b, z0, z1))
    out = []
    for t in map(R2, at):
        e = R2(t + w)
        f = [[(t, a, z1), (e, a, z1), (e, b, z1), (t, b, z1)], [(t, b, z0), (e, b, z0), (e, a, z0), (t, a, z0)],
             [(e, a, z0), (e, b, z0), (e, b, z1), (e, a, z1)], [(t, b, z0), (t, a, z0), (t, a, z1), (t, b, z1)]]
        out += f if along == 'y' else [[(y, x, h) for x, y, h in q[::-1]] for q in f]
    return s.quads(m, out)


def _gangway_grating(s, x0, x1, y0, y1, z, nose=None):
    """Welded bar grating, 3 cm deep: bearing bars across the walk every 3 cm (1 3/16 in), rods along it every 10 cm (4 in), a flat bar round the edge. nose: the end where the stairs arrive gets a tread nosing"""
    x0, x1, y0, y1, z = map(R2, (x0, x1, y0, y1, z))
    if nose is not None:
        a = x0 if nose < 0 else R2(x1 - .03)
        s.box('m_steel', a, a + .03, y0, y1, z - .03, z)
        x0, x1 = (R2(x0 + .03), x1) if nose < 0 else (x0, R2(x1 - .03))
    for y in (y0, y1 - .01):
        s.box('m_grate', x0, x1, y, y + .01, z - .03, z)
    n = int((x1 - x0 - .02) / .03)
    _gangway_bars(s, 'm_grate', [x0 + .03 * i for i in range(nose == -1, n + 1)] + [x1 - .01] * (nose != 1), y0 + .01, y1 - .01, z - .03, z)
    k = round((y1 - y0) / .10)
    return _gangway_bars(s, 'm_grate', [y0 + (y1 - y0) * i / k for i in range(1, k)], x0, x1, z - .01, z, 'x')


def _gangway_rail(s, x0, x1, y, z, m='h_rail', gap=1.4, foot=0., skip=None):
    """Pipe railing: rail tops 1.07 (42 in) and half of that above the floor, a toe board just clear of it. foot: how far the posts reach down beside the edge beam. skip: a post that another railing already has"""
    n = max(1, round((x1 - x0) / gap))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        if i != skip:
            _gangway_pipe(s, m, (x, y, z - foot), (x, y, z + 1.046))
    for h in (.523, 1.046):
        _gangway_pipe(s, m, (x0 - .022, y, z + h), (x1 + .022, y, z + h))
    return s.box(m, x0, x1, y - .0035, y + .0035, z + .006, z + .108)


def _gangway_flight(s, m, x1, z1, n, rise, g, wide, foot, post0, post1):
    """One flight of n risers that ends at (x1, z1): two channels, grating treads bolted between them, pipe railing. foot: 0 on a floor, else the depth of the
    landing's edge beam it grows out of. post0, post1: whether the railing has a post of its own at the lower and upper end; None: the flight ends at the landing"""
    k, h, D = rise / g, wide / 2, .20 if z1 < 2 and not foot else .25
    c = math.cos(math.atan(k))
    P = lambda x: z1 + (x - x1) * k                                                          # the line over the tread noses
    T = lambda x: P(x) + .03
    B = lambda x: T(x) - D / c
    z0 = z1 - n * rise
    first = x1 - (n - 1) * g
    xf, xt, end = first - .05, x1 - .03 / k, x1
    if post1 is None:                                                                  # runs on into the edge beam of a landing: the undersides meet
        end = x1 + max(0., (D / c - .03 - D) / k)
    web = [(xf, z0 if not foot else B(xf)), (end, B(end)), (end, z1), (xt, z1), (xf, T(xf))]
    xh = xf
    if not foot:
        xh = x1 + (z0 - z1 - .03 + D / c) / k
        web = [(xf, z0), (xh, z0)] + web[1:]
    f = .011 / c
    for e in (-1, 1):
        Y = lambda a, b: sorted((e * (h - a), e * (h - b)))
        s.prism(m, web, *Y(.055, .045))
        s.prism(m, [(xf, T(xf) - f), (xt, z1 - f), (xt, z1), (xf, T(xf))], *Y(.045, 0))
        s.prism(m, [(xh, B(xh)), (end, B(end)), (end, B(end) + f), (xh, B(xh) + f)], *Y(.045, 0))
        if not foot:
            s.box(m, xf + .01, xf + .16, *Y(.044, .001), z0, z0 + .012)
        y = e * (h - .026)
        Z = .914 - .024 / c                                                                  # top of the rail 36 in above the noses, a middle rail at half of it
        a, b = first, x1 - (.03 if post1 else 0)
        for t in (Z, Z - .457):
            _gangway_pipe(s, 'h_rail', (a - .02, y, P(a - .02) + t), (b, y, P(b) + t))
        i = max(1, math.ceil((b - a) / 1.4))
        for j in range(i + 1):
            if (j or post0) and (j < i or post1):
                x = a + (b - a) * j / i
                _gangway_pipe(s, 'h_rail', (x, y, min(T(x), z1) - .01), (x, y, P(x) + Z))
    for i in range(1, n):
        td = min(g + (.025 if i < n - 1 else 0), .28)                                        # the treads overlap by an inch; the last one ends at the floor's edge beam
        x, t = R2(x1 - (n - i) * g), R2(z0 + i * rise)
        a, b = R2(h - .065), R2(h - .055)
        s.box('m_steel', x, x + .03, -a, a, t - .04, t)                                      # nosing plate
        q = [x + .05 + .03 * j for j in range(int((td - .06) / .03) + 1)]
        _gangway_bars(s, 'm_grate', q, -a, a, t - .03, t)
        r = round(2 * a / .10)
        _gangway_bars(s, 'm_grate', [-a + 2 * a * j / r - .005 for j in range(1, r)], x + .03, q[-1] + .01, t - .01, t, 'x')
        for e in (-1, 1):
            s.box('m_grate', x, q[-1] + .01, *sorted((e * a, e * b)), t - .07, t)            # end plate, two bolts through the channel
            for j in (.06, .18):
                s.box('m_steel', x + j, x + j + .02, *sorted((e * (h - .045), e * (h - .033))), t - .06, t - .04)
    return xf, B


def railing(s, x0, x1, y, z, m='h_rail', gap=1.4):
    """Standard railing of 1 1/2 in pipe with a middle rail and a 4 in toe board"""
    _gangway_rail(s, x0, x1, y, z, m, gap)


def gangway(s, x0, x1, y0, y1, z, rail=None):
    """A grated walk on legs beside a tank. rail: where the railing stands, outside the edge beam. The tank's rim guards the other side. Seen from the tank the stairs arrive at x0 where rail > 0
    and at x1 where rail < 0; the other end is closed by a railing"""
    e = 0 if rail is None else 1 if rail > (y0 + y1) / 2 else -1
    if e:
        out, wide = (y1 if e > 0 else y0), y1 - y0
        Y = lambda a, b: sorted((out - e * a, out - e * b))                                  # measured inward from the outer edge
    else:
        out, wide = y1, y1 - y0
        Y = lambda a, b: sorted((out - a, out - b))
    edge, F, top = (.055 if e else 0.), 'h_steel', z - .03
    g0, g1 = x0 + (edge if e < 0 else 0), x1 - (edge if e > 0 else 0)
    _gangway_grating(s, g0, g1, *Y(edge, wide), z, nose=-e if e else None)
    for a, b, c, d in ((edge, edge + .01, edge + .01, edge + .05), (wide - .01, wide, wide - .05, wide - .01)):       # two 6 in channels, their backs outside
        s.box(F, g0, g1, *Y(a, b), top - .15, top)
        for h in (top - .01, top - .15):
            s.box(F, g0, g1, *Y(c, d), h, h + .01)
    for a in (g0, g1 - .01):                                                                 # and one across each end
        s.box(F, a, a + .01, *Y(edge + .05, wide - .05), top - .15, top)
    n = max(1, round((x1 - x0) / 2.4))
    low = top - .15
    for i in range(n + 1):
        x = min(max(g0 + (g1 - g0) * i / n, g0 + .08), g1 - .08)
        for a, p in ((edge + .03, (edge - .05, edge + .11)), (wide - .045, (wide - .16, wide - .005))):              # 3 in square tube on foot plates
            s.box(F, x - .038, x + .038, *Y(a - .038, a + .038), .012, low).box(F, x - .078, x + .078, *Y(max(p[0], .005), p[1]), 0, .012)
        s.box(F, x - .025, x + .025, *Y(edge + .068, wide - .083), low - .10, low)
        for k in (-1, 1):                                                                    # knee braces along the open side
            q = [(x + k * .038, low - .46), (x + k * .46, low - .038), (x + k * .46, low), (x + k * .42, low), (x + k * .038, low - .38)]
            if g0 < x + k * .5 < g1:
                s.prism(F, q[::k], *Y(edge + .01, edge + .05))
    if e:
        a, b = (x0 + .03, x1 - .03)
        _gangway_rail(s, a, b, rail, z, foot=.16)
        r = kit_shape()
        c, d = sorted((rail, out - e * (wide - .03)))
        _gangway_rail(r, 0, d - c, 0, 0, foot=.16, skip=1 if e > 0 else 0)
        s.add(r, (b if e > 0 else a, c, z), 90)


def stairs(s, z, wide=.9, m='h_steel', step=.19, deep=.27):
    """Up along +x from the floor to z; its top edge lies at x = 0. More than 3.6 m (12 ft) is climbed in two flights with a landing as long as the stairs are wide, on the same length of floor"""
    n = round(z / step)
    rise, long = z / n, n * deep
    if z <= 3.66:
        _gangway_flight(s, m, 0, z, n, rise, deep, wide, 0, True, True)
        return
    n1, h, D = n // 2, wide / 2, .25
    g = (long - .10 - wide) / (n - 2)
    zl, xb = n1 * rise, -(n - n1 - 1) * g
    xa = xb - wide
    _gangway_flight(s, m, xa, zl, n1, rise, g, wide, 0, True, None)
    xf, B = _gangway_flight(s, m, 0, z, n - n1, rise, g, wide, D, False, True)
    k = rise / g
    q0 = xa + max(0., (D / math.cos(math.atan(k)) - .03 - D) / k)                            # the beams of the landing, between the undersides of the two flights
    q1 = xf - (B(xf) - zl + D) / k
    for e in (-1, 1):
        Y = lambda a, b: sorted((e * (h - a), e * (h - b)))
        s.box(m, q0, q1, *Y(.055, .045), zl - D, zl).box(m, q0, q1, *Y(.045, 0), zl - D, zl - D + .011).box(m, q0, xf, *Y(.045, 0), zl - .011, zl)
        s.prism(m, [(q1, zl - D), (xf, B(xf)), (xf, zl), (q1, zl)], *Y(.055, .045))
        s.prism(m, [(q1, zl - D), (xf, B(xf)), (xf, B(xf) + .014), (q1, zl - D + .014)], *Y(.045, 0))
        _gangway_rail(s, xa, xb, e * (h - .026), zl)
        for x in (xa + .14, xb - .24):
            s.box(m, x - .038, x + .038, *Y(.085, .009), .012, zl - D).box(m, x - .09, x + .09, *Y(.16, .002), 0, .012)
    for x in (xa + .14, xb - .24):
        s.box(m, x - .03, x + .03, -h + .055, h - .055, zl - .16, zl - .032)
        s.box(m, x - .025, x + .025, -h + .085, h - .085, .45, .53)
    _gangway_grating(s, xa, xb, -h + .06, h - .06, zl, nose=-1)


def _shower_slab(s, m, side, x0, x1):
    """A plate or bar seen along the line: side is its four corners [(y, z)], drawn from x0 to x1"""
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(side, side[1:] + side[:1])) < 0:
        side = side[::-1]
    s.quads(m, [[(x1, *p) for p in side], [(x0, *p) for p in side[::-1]], *[[(x0, *p), (x0, *q), (x1, *q), (x1, *p)] for p, q in zip(side, side[1:] + side[:1])]])


def _shower_pipe(s, m, axis, a, b, p, q, r):
    """A straight round bar in whole blocks, as a few long boxes: from a to b along the axis, its middle at (p, q) in the other two directions, r blocks from the middle to the outside"""
    w = [max(1, round(math.sqrt(r * r - (j + .5) ** 2))) for j in range(r)]
    rows, j = [], 0
    while j < r:
        k = j
        while k < r and w[k] == w[j]:
            k += 1
        rows += [(-k, k, w[j])] if j == 0 else [(j, k, w[j]), (-k, -j, w[j])]
        j = k
    for lo, hi, h in rows:
        u, v = (p - h / 100, p + h / 100), (q + lo / 100, q + hi / 100)
        s.box(m, *((a, b, *u, *v) if axis == 'x' else (*u, a, b, *v) if axis == 'y' else (*u, *v, a, b)))


def _shower_bend(c, r, a, b, n=6):
    """Points of a quarter bend in the plane across the line: middle (y, z), radius, from angle a to angle b"""
    return [(c[0] + r * math.cos(math.radians(a + (b - a) * i / n)), c[1] + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]


def _shower_ring(s, x, high, zone):
    """U-shaped spray pipe, open at the top: branched off the supply pipe below, 60 mm pipe, a clamped nozzle every 30 cm. high: nozzles half a step higher and to the side, as on every second ring"""
    way = lambda z: 1.45 - .01 * max(0, math.ceil((z - 5.) / .2 - 1e-6))                          # the upper ends lean in a little; the hanger's arms leave no more room
    bow = [[(x, e * y, z) for y, z in _shower_bend((1.23, 2.92), .22, -90, 0)] for e in (-1, 1)]
    s.solid('m_steel', *[pipe(b, .028, n=24, smooth=False) for b in bow])
    _shower_pipe(s, 'm_steel', 'y', -1.23, 1.23, x, 2.70, 3)
    _shower_pipe(s, 'm_steel', 'z', 2.59, 2.67, x, 0, 3)
    _shower_pipe(s, 'm_dark', 'z', 2.61, 2.65, x, 0, 5)
    for e in (-1, 1):
        for a, b, y in ((2.92, 5., 1.45), (5., 5.2, 1.44), (5.2, 5.4, 1.43), (5.4, 5.6, 1.42)):
            _shower_pipe(s, 'm_steel', 'z', a, b, x, e * y, 3)
        _shower_pipe(s, 'm_dark', 'z', 2.93, 2.97, x, e * 1.45, 5)
        _shower_pipe(s, 'm_dark', 'z', 5.60, 5.63, x, e * 1.42, 4)
    for e in (-1, 1):
        E = lambda a, b: tuple(sorted((e * a, e * b)))
        s.box('m_stain', x - .01, x + .01, *E(1.43, 1.66), 5.53, 5.56)                          # held to the wall above the window
        for k in range(8 if high else 9):
            z = R2((3.20 if high else 3.05) + .30 * k)
            c = R2(way(z))
            s.box('m_blue', x - .04, x + .04, *E(c - .06, c), z - .02, z + .02).box('m_blue', x - .01, x + .01, *E(1.34, c - .06), z - .01, z + .01)
            if zone:                                                                            # flat fans, turned 15 degrees out of the pipe's line so that neighbours do not strike each other; the upper ones slant down on to the roof
                drop, far = max(0., z - 4.55) * .75, .97 - max(0., z - 4.55) * .35
                s.quads('w_mist', [[(x, e * 1.34, z - .01), (x + .04, e * far, z - drop - .16), (x - .04, e * far, z - drop + .16), (x, e * 1.34, z + .01)][::e]])
    for k in range(-4 if high else -3, 4):
        y = R2(.30 * k + (.15 if high else 0.))
        s.box('m_blue', x - .04, x + .04, y - .02, y + .02, 2.69, 2.76).box('m_blue', x - .01, x + .01, y - .01, y + .01, 2.76, 2.80)
        if zone:
            s.quads('w_mist', [[(x, y - .01, 2.80), (x - .04, y - .16, 3.22), (x + .04, y + .16, 3.22), (x, y + .01, 2.80)]])


def shower(s, long, water='w_clear', zone=1.2):
    """A spray tunnel for a hanging body: a tank under it, floors that slope to a screened opening, a steel frame with stainless sheet and windows, U-shaped spray pipes fed from one supply pipe, a slot in the roof for the hanger"""
    zone, mid = R2(zone), R2(long / 2)
    n = 2 * max(1, round((long / 1.05 - 1) / 2)) + 1                                            # bays: an odd number, so that the supply pipe enters in the middle of one
    X = [min(max(R2(long * i / n), .04), R2(long - .04)) for i in range(n + 1)]
    half = [R2((a + b) / 2) for a, b in zip(X, X[1:])]
    t0, t1 = .06, R2(long - .06)
    # the tank, on beams
    for x in X:
        s.box('m_grey', max(0, x - .05), min(long, x + .05), -1.68, 1.68, 0, .12)
    s.box('m_bath', t0 + .02, t1 - .02, -1.58, 1.58, .12, .14).box('m_bath', t0, t0 + .02, -1.60, 1.60, .12, 1.31).box('m_bath', t1 - .02, t1, -1.60, 1.60, .12, 1.31)
    for x0, x1 in ((0, .10), (long - .10, long)):
        s.box('m_stain', x0, x1, -1.56, 1.56, 1.31, 1.35)
        for y in (-1.2, -.4, .4, 1.2):
            s.box('m_stain', *((.02, t0) if x0 == 0 else (t1, long - .02)), y - .03, y + .03, .12, 1.31)
    s.quads(water, [[(t0 + .02, -1.58, 1.14), (t1 - .02, -1.58, 1.14), (t1 - .02, 1.58, 1.14), (t0 + .02, 1.58, 1.14)]])
    for k in range(9):                                                                          # screens over the opening: what is washed off stays on them
        s.box('m_grate', .02, long - .02, -.36 + .09 * k - .01, -.36 + .09 * k + .01, 1.38, 1.41)
    for i in range(2 * n + 1):
        x = .04 + (long - .08) * i / (2 * n)
        s.box('m_grate', x - .02, x + .02, -.38, .38, 1.35, 1.38)
    for e in (-1, 1):
        E = lambda a, b: tuple(sorted((e * a, e * b)))
        s.box('m_bath', t0 + .02, t1 - .02, *E(1.58, 1.60), .12, 1.31).box('m_stain', 0, long, *E(1.56, 1.70), 1.31, 1.35).box('m_grey', .02, long - .02, *E(1.54, 1.62), .02, .10)
        s.box('m_stain', t0, t1, *E(1.60, 1.63), .86, .92)
        for x in half:
            s.box('m_stain', x - .03, x + .03, *E(1.60, 1.65), .12, 1.31)
        _shower_slab(s, 'm_stain', [(e * .40, 1.42), (e * 1.66, 1.66), (e * 1.66, 1.68), (e * .40, 1.44)], .02, long - .02)       # sloping floor
        s.box('m_stain', .02, long - .02, *E(.38, .40), 1.35, 1.45)
        # frame, walls, windows
        for x in X:
            s.box('m_grey', x - .04, x + .04, *E(1.72, 1.80), .02, 6.10).box('m_grey', max(0, x - .08), min(long, x + .08), *E(1.68, 1.80), 0, .02)
        s.box('m_grey', 0, long, *E(1.70, 1.80), 6.10, 6.16)
        s.box('m_stain', .02, long - .02, *E(1.66, 1.68), 1.35, 2.69).box('m_stain', .02, long - .02, *E(1.66, 1.68), 5.31, 6.10)
        for z0, z1 in ((2.69, 2.75), (5.25, 5.31)):
            s.box('m_stain', .02, long - .02, *E(1.64, 1.72), z0, z1)
        for z in (2.02, 5.70):
            s.box('m_stain', .02, long - .02, *E(1.68, 1.71), z, z + .04)
        for x in X:
            s.box('m_stain', max(.02, x - .03), min(long - .02, x + .03), *E(1.64, 1.72), 2.75, 5.25)
        for i, (a, b) in enumerate(zip(X, X[1:])):
            a, b, z = R2(a + .03), R2(b - .03), 2.75
            if e > 0 and i == n // 2:                                                           # a blind plate where the supply pipe comes in
                z = 3.27
                s.box('m_stain', a, b, 1.66, 1.68, 2.75, 3.21).box('m_stain', a, b, 1.64, 1.72, 3.21, 3.27)
            s.box('g_glass', a, b, *sorted((e * 1.685, e * 1.695)), z, 5.25)
            s.box('m_rubber', a, b, *E(1.68, 1.70), z, z + .01).box('m_rubber', a, b, *E(1.68, 1.70), 5.24, 5.25)
            s.box('m_rubber', a, a + .01, *E(1.68, 1.70), z + .01, 5.24).box('m_rubber', b - .01, b, *E(1.68, 1.70), z + .01, 5.24)
        # hatch to the screens and the lower nozzles
        x = half[0] if e > 0 else half[n // 2]
        s.box('m_rubber', x - .35, x + .35, *E(1.68, 1.72), 1.72, 2.52).box('m_stain', x - .33, x + .33, *E(1.72, 1.74), 1.74, 2.50)
        for z in (1.88, 2.36):
            s.box('m_dark', x - .39, x - .27, *E(1.72, 1.76), z - .03, z + .03).box('m_dark', x + .27, x + .38, *E(1.72, 1.77), z - .02, z + .02)
        s.box('m_steel', x + .16, x + .18, *E(1.76, 1.78), 2.02, 2.22).box('m_steel', x + .16, x + .18, *E(1.74, 1.76), 2.02, 2.04).box('m_steel', x + .16, x + .18, *E(1.74, 1.76), 2.20, 2.22)
        # roof: falls to the walls, so that what condenses under it runs away from the bodies; lips at the slot
        _shower_slab(s, 'm_stain', [(e * .18, 6.16), (e * 1.70, 6.10), (e * 1.70, 6.12), (e * .18, 6.18)], 0, long)
        for x in X:
            _shower_slab(s, 'm_grey', [(e * .18, 6.17), (e * 1.74, 6.11), (e * 1.74, 6.18), (e * .18, 6.21)], R2(x - .03), R2(x + .03))
        s.box('m_stain', 0, long, *E(.16, .18), 6.10, 6.22).box('m_rubber', 0, long, *E(.11, .16), 6.18, 6.20)
        # end walls, cut out around body and hanger
        for x0, x1, x2, x3 in ((0, .02, .02, .05), (long - .02, long, long - .05, long - .02)):
            s.box('m_stain', x0, x1, *E(1.38, 1.72), 2.62, 6.10).box('m_stain', x2, x3, *E(1.38, 1.40), 2.62, 6.08)
    for x0, x1, x2, x3 in ((0, .02, .02, .05), (long - .02, long, long - .05, long - .02)):
        s.box('m_stain', x0, x1, -1.72, 1.72, 1.35, 2.62).box('m_stain', x2, x3, -1.40, 1.40, 2.60, 2.62)
    # supply: in through the wall, down, and into the pipe that carries the rings
    way = [(mid, y, z) for y, z in _shower_bend((1.67, 2.90), .10, 90, 180) + _shower_bend((1.45, 2.66), .12, 0, -90)]
    s.solid('m_steel', *[pipe(b, .048, n=28, smooth=False) for b in (way[:7], way[7:])])
    _shower_pipe(s, 'm_steel', 'y', 1.67, 1.75, mid, 3., 5)
    _shower_pipe(s, 'm_steel', 'z', 2.66, 2.90, mid, 1.57, 5)
    _shower_pipe(s, 'm_steel', 'y', .05, 1.45, mid, 2.54, 5)
    _shower_pipe(s, 'm_steel', 'y', 1.76, 1.80, mid, 3., 10)
    _shower_pipe(s, 'm_dark', 'y', 1.20, 1.25, mid, 2.54, 7)
    _shower_pipe(s, 'm_steel', 'x', .30, R2(long - .30), 0, 2.54, 6)
    for x in (.28, R2(long - .32)):
        _shower_pipe(s, 'm_dark', 'x', x, R2(x + .04), 0, 2.54, 8)
    for x in (1.0, long - 1.0):
        s.box('m_stain', x - .03, x + .03, -1.66, 1.66, 2.41, 2.46).box('m_stain', x - .03, x + .03, -.07, .07, 2.46, 2.49)
    m = 2 * max(1, round((long - 1.) / 1.6))
    for i in range(m):
        _shower_ring(s, R2(.5 + (long - 1.) * i / (m - 1)), i % 2 == 1, zone)
    # tank connections: suction to the pump, drain with its valve, overflow, cleaning cover
    x = R2(mid - .80)
    _shower_pipe(s, 'm_steel', 'y', 1.60, 1.76, x, .36, 8)
    _shower_pipe(s, 'm_steel', 'y', 1.76, 1.80, x, .36, 13)
    x = R2(half[-1] - .22)
    _shower_pipe(s, 'm_steel', 'y', 1.60, 1.70, x, .24, 3)
    _shower_pipe(s, 'm_steel', 'z', 0, .27, x, 1.73, 3)
    s.box('m_dark', x - .05, x + .05, 1.64, 1.68, .19, .29).box('m_red', x - .01, x + .16, 1.65, 1.67, .30, .32)
    _shower_pipe(s, 'm_stain', 'y', -1.68, -1.60, x, 1.16, 4)
    _shower_pipe(s, 'm_stain', 'z', 0, 1.20, x, -1.72, 4)
    x = R2(half[0] - .22)
    s.box('m_stain', x - .17, x + .17, -1.63, -1.60, .32, .76)
    for i in (-1, 1):
        for z in (.35, .54, .73):
            s.box('m_dark', x + i * .14 - .01, x + i * .14 + .01, -1.64, -1.63, z - .01, z + .01)


def _pump_round(axis, a, b, r, at, r1=None):
    """Round bar or cone from a to b along an axis; at = its middle in the other two directions"""
    i = 'xyz'.index(axis)
    j, k = [n for n in range(3) if n != i]

    def inside(*p):
        q = r if r1 is None else r + (r1 - r) * (p[i] - a) / (b - a)
        return (p[i] > a) & (p[i] < b) & ((p[j] - at[0]) ** 2 + (p[k] - at[1]) ** 2 < q * q)
    return inside


def _pump_block(x0, x1, y0, y1, z0, z1):
    return lambda x, y, z: (x > x0) & (x < x1) & (y > y0) & (y < y1) & (z > z0) & (z < z1)


def _pump_bolts(axis, a, b, r, n, at):
    """n bolts on a circle, none of them on the middle lines, as flanges are drilled"""
    j, k = [m for m in range(3) if m != 'xyz'.index(axis)]
    spots = [[math.floor((c + r * f(math.pi * (2 * i + 1) / n)) * 100 + 1e-6) / 100 for c, f in zip(at, (math.cos, math.sin))] for i in range(n)]

    def inside(*p):
        hit = False
        for u, v in spots:
            hit = hit | (p[j] > u) & (p[j] < u + .01) & (p[k] > v) & (p[k] < v + .01)
        return hit & (p['xyz'.index(axis)] > a) & (p['xyz'.index(axis)] < b)
    return inside


def _pump_cells(s, parts, lo=(-.72, -.24, 0.), hi=(.57, .24, .82)):
    """Everything in one grid of 1 cm cells: a cell belongs to the last part that holds its middle, None cuts away. So parts of two materials never share a face"""
    import bricks
    import numpy as np
    a, b = (np.round(np.array(v) * 100).astype(int) for v in (lo, hi))
    p = np.ogrid[tuple(slice(i, j) for i, j in zip(a, b))]
    p = [(q + .5) / 100 for q in p]
    mats = sorted({m for m, _ in parts if m})
    G = np.zeros(b - a, np.int8)
    for m, f in parts:
        G[np.broadcast_to(f(*p), G.shape)] = mats.index(m) + 1 if m else 0
    cells = {m: bricks.key(np.argwhere(G == i + 1) + a) for i, m in enumerate(mats)}
    for m, (q, _) in bricks.merge({m: k for m, k in cells.items() if len(k)}).items():
        s.quads(m, q)


def pump(s, m='m_blue'):
    """Horizontal end-suction process pump of the ANSI kind, smallest frame, on a grouted base: from left to right the suction line with valve and rubber joint, the volute, the open adapter with the shaft seal, the bearing frame,
    the coupling under its guard and the motor. The post on the left side carries the pot with the clean liquid for the double seal"""
    import numpy as np
    A, B, K = _pump_round, _pump_block, _pump_bolts
    C, D = (0, .36), (-.33, 0)                                                                 # the shaft, and the middle of the discharge
    # foundation: concrete block with broken edges, and the grout the base sits in. The base goes 5 mm into it
    X, Y, c = .55, .22, .02
    s.box('h_conc', -X, X, -Y, Y, 0, .09)
    low, top = ([(x * (X - d), y * (Y - d), z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for d, z in ((0, .09), (c, .11)))
    s.quads('h_conc', [[low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)] + [top])
    s.box('h_conc', -.48, .527, -.19, .19, .10, .135)

    fold = lambda v: np.where(v > 0, np.floor(v * 100 + 1e-6), np.floor(-v * 100 + 1e-6))      # counts cells from the shaft outwards, the same on both sides
    side = lambda y, z: np.abs(y) > np.abs(z - .36)
    row = lambda y, z: np.where(side(y, z), fold(z - .36), fold(y))

    def volute(x, y, z):                                                                       # its radius grows with the turn, from the tongue round to the discharge
        t = (np.arctan2(y, z - .36) / (2 * math.pi)) % 1.
        return (x > -.37) & (x < -.28) & (y ** 2 + (z - .36) ** 2 < (.106 + .020 * t) ** 2)

    def fins(x, y, z):
        return (x > .24) & (x < .46) & (y ** 2 + (z - .36) ** 2 < np.where(row(y, z) % 2 == 1, .121, .106) ** 2)

    def slots(x, y, z):
        q = y ** 2 + (z - .36) ** 2
        return (q < .112 ** 2) & (q > .098 ** 2) & (row(y, z) % 3 == 1) & (((x > -.03) & (x < .02)) | ((x > .05) & (x < .10)) | ((x > .13) & (x < .18)))

    def base(x, y, z):
        d = (z - .13) * .25
        return (z > .13) & (z < .21) & (np.abs(y) < .15 - d) & (x > -.46 + d) & (x < .51 - d)
    P = [
        # base plate with its machined pads and foundation bolts
        (m, base), (m, B(-.47, .52, -.18, .18, .13, .15)),
        (m, B(-.38, -.28, -.13, .13, .21, .23)), (m, B(-.14, -.06, -.08, .08, .21, .23)), (m, B(.26, .48, -.13, .13, .21, .23)), (None, B(.26, .48, -.06, .06, .21, .23)),
        # volute with feet, suction and discharge neck
        (m, volute), (m, A('x', -.38, -.37, .095, C)), (m, A('x', -.41, -.38, .055, C)), (m, A('z', .42, .52, .055, D, .032)),
        (m, A('x', -.43, -.41, .095, C)), (m, A('z', .51, .53, .076, D)),
        # cover and open adapter: through its two windows one sees the shaft and the gland
        (m, A('x', -.28, -.26, .12, C)), (m, A('x', -.26, -.16, .095, C, .085)), (None, A('x', -.26, -.17, .078, C, .070)), (None, B(-.26, -.17, -.12, .12, .31, .41)),
        ('m_steel', A('x', -.27, -.04, .021, C)), ('m_stain', A('x', -.26, -.23, .046, C)), ('m_steel', K('x', -.23, -.22, .040, 4, C)),
        # bearing frame with foot, end cover, oil filler and sight glass
        (m, A('x', -.17, -.15, .095, C)), (m, A('x', -.15, -.05, .066, C)), (m, A('x', -.07, -.05, .075, C)),
        (m, B(-.12, -.08, -.03, .03, .25, .31)), (m, B(-.13, -.07, -.07, .07, .23, .25)), ('m_steel', B(-.11, -.10, -.06, -.05, .25, .26)), ('m_steel', B(-.11, -.10, .05, .06, .25, .26)),
        ('m_steel', B(-.11, -.09, -.01, .01, .42, .44)), ('m_steel', B(-.12, -.09, .06, .07, .33, .36)), ('m_yellow', B(-.11, -.10, .06, .07, .34, .35)),
        ('m_steel', K('x', -.26, -.25, .110, 8, C)), ('m_steel', K('x', -.15, -.14, .085, 4, C)),
        # coupling with spacer, seen through the slots of the guard
        ('m_orange', A('x', -.05, .20, .11, C)), (None, A('x', -.05, .20, .10, C)), (None, slots), ('m_orange', B(.02, .05, -.06, .06, .21, .26)), (None, B(.02, .05, -.04, .04, .21, .26)),
        ('m_steel', A('x', -.05, .21, .019, C)), ('m_steel', A('x', -.02, .02, .045, C)), ('m_dark', A('x', .02, .10, .035, C)), ('m_steel', A('x', .10, .14, .045, C)),
        # motor: ribs, end shield, fan cover with grille, feet, lifting eye, terminal box and its cable
        ('m_grey', A('x', .21, .24, .110, C)), ('m_grey', fins), ('m_grey', A('x', .45, .53, .125, C)), ('m_grey', B(.27, .47, -.12, .12, .23, .25)), ('m_grey', B(.28, .46, -.11, .11, .25, .29)), (None, B(.27, .47, -.06, .06, .23, .24)),
        (None, A('x', .52, .53, .105, C)), ('m_dark', A('x', .51, .52, .105, C)), ('m_grey', A('x', .52, .53, .085, C)), (None, A('x', .52, .53, .075, C)), ('m_grey', A('x', .52, .53, .055, C)), (None, A('x', .52, .53, .045, C)), ('m_grey', A('x', .52, .53, .025, C)),
        ('m_steel', K('z', .25, .26, .130, 4, (.37, 0))),
        ('m_grey', B(.33, .37, -.01, .01, .47, .53)), (None, B(.34, .36, -.01, .01, .50, .52)),
        ('m_grey', B(.39, .49, .10, .19, .30, .42)), ('m_dark', B(.39, .49, .18, .19, .30, .42)), ('m_grey', B(.38, .50, .19, .20, .29, .43)), ('m_dark', B(.43, .45, .16, .18, .13, .30)),
        # suction line: pipe, butterfly valve between two flanges, rubber joint, reducer to the pump
        ('m_stain', A('x', -.70, -.66, .057, C)), ('m_stain', A('x', -.67, -.65, .114, C)), ('m_dark', A('x', -.65, -.60, .085, C)), ('m_stain', A('x', -.60, -.58, .114, C)),
        ('m_rubber', A('x', -.58, -.45, .065, C, .055)), ('m_rubber', A('x', -.57, -.55, .076, C)), ('m_rubber', A('x', -.53, -.49, .085, C)), ('m_stain', A('x', -.45, -.43, .095, C)),
        ('m_steel', K('x', -.68, -.57, .095, 8, C)), ('m_steel', K('x', -.46, -.40, .076, 4, C)),
        # discharge line: increaser, butterfly valve between two flanges
        ('m_stain', A('z', .53, .55, .076, D)), ('m_stain', A('z', .55, .64, .032, D, .046)), ('m_stain', A('z', .64, .71, .046, D)), ('m_stain', A('z', .70, .72, .095, D)), ('m_dark', A('z', .72, .77, .070, D)),
        ('m_stain', A('z', .77, .79, .095, D)), ('m_stain', A('z', .79, .80, .046, D)), ('m_steel', K('z', .69, .80, .076, 4, D)), ('m_steel', K('z', .50, .56, .060, 4, D)),
        # both levers lie along their pipe: open
        ('m_dark', B(-.64, -.61, -.02, .02, .44, .48)), ('m_steel', B(-.64, -.62, -.01, .01, .48, .52)), ('m_dark', B(-.65, -.60, -.03, .03, .48, .49)), ('m_yellow', B(-.64, -.45, -.01, .01, .51, .52)),
        ('m_dark', B(-.35, -.31, -.10, -.06, .73, .76)), ('m_steel', B(-.34, -.32, -.15, -.10, .74, .75)), ('m_dark', B(-.36, -.30, -.12, -.11, .72, .77)), ('m_yellow', B(-.34, -.32, -.16, -.15, .57, .76)),
        # pressure gauge on the discharge
        ('m_steel', B(-.34, -.32, .03, .11, .61, .63)), ('m_dark', B(-.35, -.31, .07, .09, .60, .64)), ('m_dark', A('y', .11, .14, .052, (-.33, .62))), ('m_white', A('y', .13, .14, .042, (-.33, .62))),
        ('m_dark', B(-.34, -.32, .13, .14, .61, .63)), ('m_dark', B(-.33, -.32, .13, .14, .63, .65)),
        # pot with the clean liquid between the two seals, its post and the two lines to the gland
        (m, B(.07, .09, .15, .17, .15, .50)), (m, A('z', .50, .75, .057, (.08, .16))), (m, A('z', .75, .76, .046, (.08, .16))), ('m_steel', B(.07, .09, .15, .17, .76, .79)), ('m_dark', B(.06, .10, .15, .17, .78, .79)), ('m_white', B(.07, .09, .21, .22, .55, .69)),
        ('m_stain', B(-.24, -.23, .03, .17, .33, .34)), ('m_stain', B(-.24, -.05, .16, .17, .33, .34)), ('m_stain', B(-.06, -.05, .16, .17, .33, .46)), ('m_stain', B(-.06, .05, .16, .17, .46, .47)), ('m_dark', B(.03, .06, .15, .18, .46, .48)), ('m_stain', B(.04, .05, .16, .17, .47, .51)),
        ('m_stain', B(-.24, -.23, .03, .17, .39, .40)), ('m_stain', B(-.24, -.23, .16, .17, .39, .67)), ('m_stain', B(-.24, .03, .16, .17, .66, .67)),
        # stand under the suction pipe, so that its weight does not hang on the pump
        ('m_galv', B(-.70, -.62, -.06, .06, 0, .02)), ('m_galv', B(-.70, -.67, -.02, .02, .02, .28)), ('m_galv', B(-.70, -.67, -.05, .05, .28, .31))]
    for x in (-.41, .02, .45):
        for y in (-.17, .15):
            P += [('m_steel', B(x, x + .02, y, y + .02, .15, .17)), ('m_steel', B(x, x + .01, y + (.01 if y < 0 else 0), y + (.02 if y < 0 else .01), .17, .18))]
    _pump_cells(s, P)


def _vessel_riser(s, x, y, z, R, top, m):
    """A 4 inch pipe: out of the shell at height z, bent upwards, through a butterfly valve to a flange at the top"""
    d = math.hypot(x, y)
    top, i, b, f = R2(top), (-x / d, -y / d), .15, .057                                                    # i: towards the middle of the vessel
    arc = [(x + i[0] * b * (1 - math.cos(a)), y + i[1] * b * (1 - math.cos(a)), z + b * (1 - math.sin(a))) for a in (n * math.pi / 16 for n in range(9))]
    s.solid(m, pipe(arc, f, n=20, smooth=False), cyl(arc[-1], (-i[0] * (R - .05), -i[1] * (R - .05), z), f, n=20))
    _vessel_turned(s, m, [(f, z + b - .01, top - .01)], (x, y))
    v = R2(top - .61)                                                                        # middle of the valve, at the height of the eyes
    for a, c in ((v - .05, v - .03), (v + .03, v + .05), (top - .03, top)):
        _vessel_turned(s, 'm_steel', [(.11, a, c)], (x, y))
    _vessel_turned(s, 'm_dark', [(.086, v - .03, v + .03)], (x, y))
    for p in (-.06, .06):
        for q in (-.06, .06):
            s.box('m_dark', x + p - .01, x + p + .01, y + q - .01, y + q + .01, v - .07, v + .07)
    e = -1 if y > 0 else 1                                                                   # the lever points along the pipe: open
    t = lambda a, c: sorted((y + e * a, y + e * c))
    s.box('m_steel', x - .01, x + .01, *t(.09, .17), v - .01, v + .01).box('m_dark', x - .04, x + .04, *t(.13, .14), v - .03, v + .05)
    s.box('m_steel', x - .02, x + .02, *t(.17, .18), v - .02, v + .12).box('m_yellow', x - .02, x + .02, *t(.16, .19), v + .12, v + .24)


def _vessel_gauge(s, y, z, dx, dz):
    """Dial gauge, 100 mm, on the side of the shell; its hand points to dx, dz"""
    s.box('m_steel', -.01, .01, y - .04, y + .02, z - .01, z + .01).solid('m_dark', cyl((0, y - .078, z), (0, y - .042, z), .06, n=32))
    s.solid('m_white', cyl((0, y - .088, z), (0, y - .078, z), .05, n=32)).box('m_dark', *sorted((0, dx)), y - .10, y - .09, *sorted((z, z + dz)))


def _vessel_turned(s, m, steps, at=(0, 0), c=.01):
    """Round work about the upright axis in clean blocks: steps [(radius, z from, z to)] from bottom to top, each touching the next. Counted, not sampled, so that no block is missing on the large shell"""
    N = int(max(r for r, _, _ in steps) / c + 1.5)
    W = [[0] * 2 * N] + [[int(math.sqrt(max(0, r * r - ((n - N + .5) * c) ** 2)) / c + .5) for n in range(2 * N)] for r, _, _ in steps] + [[0] * 2 * N]
    f = []
    for (_, a, b), w in zip(steps, W[1:]):                                                   # the upright faces
        n = 0
        while n < 2 * N:
            e = n + 1
            while e < 2 * N and w[e] == w[n]:
                e += 1
            if w[n]:
                x, y0, y1 = w[n] * c, (n - N) * c, (e - N) * c
                f += [[(x, y0, a), (x, y1, a), (x, y1, b), (x, y0, b)], [(-x, y1, a), (-x, y0, a), (-x, y0, b), (-x, y1, b)]]
            n = e
        for n in range(2 * N - 1):
            y, p, q = (n + 1 - N) * c, w[n], w[n + 1]
            for x0, x1 in (((-max(p, q), max(p, q)),) if not min(p, q) else ((-max(p, q), -min(p, q)), (min(p, q), max(p, q)))) if p != q else ():
                g = [(x1 * c, y, a), (x0 * c, y, a), (x0 * c, y, b), (x1 * c, y, b)]
                f.append(g if p > q else g[::-1])
    for l in range(len(W) - 1):                                                              # the level ones, between two steps
        z, lo, up = steps[l][1] if l < len(steps) else steps[-1][2], W[l], W[l + 1]
        n = 0
        while n < 2 * N:
            e = n + 1
            while e < 2 * N and (lo[e], up[e]) == (lo[n], up[n]):
                e += 1
            p, q, y0, y1 = lo[n], up[n], (n - N) * c, (e - N) * c
            for x0, x1 in (((-max(p, q), max(p, q)),) if not min(p, q) else ((-max(p, q), -min(p, q)), (min(p, q), max(p, q)))) if p != q else ():
                g = [(x0 * c, y0, z), (x1 * c, y0, z), (x1 * c, y1, z), (x0 * c, y1, z)]
                f.append(g if p > q else g[::-1])
            n = e
    s.quads(m, [[(x + at[0], y + at[1], z) for x, y, z in g] for g in f])


def vessel(s, r=.45, h=2.2, m='m_stain'):
    """Filter vessel for eight bags: shell of 30 inch, dirty side above the bags, clean side round them. Hinged lid with swing bolts; both pipes come down from above on the side -x, where they leave the lid free to open"""
    R, c, k = R2(r - .07), R2(r - .06), R2(h - 2.2)                                          # shell; place of the two pipes; more height goes into the shell
    j = R2(1.45 + k)                                                                         # joint of shell and lid
    head = lambda n: [(R * math.sqrt(1 - ((i + .5) / n) ** 2), .14 * i / n, .14 * (i + 1) / n) for i in range(n)]   # a dished end, 14 cm deep; coarser below, where nobody looks
    _vessel_turned(s, m, [(q - .015, .32 - b, .32 - a) for q, a, b in head(7)[::-1]], c=.02)
    _vessel_turned(s, m, [(R, .31, j - .03)])
    _vessel_turned(s, m, [(R, j + .04, j + .07)] + [(q, j + .07 + a, j + .07 + b) for q, a, b in head(14)])
    _vessel_turned(s, 'm_steel', [(R + .06, j - .04, j)])
    _vessel_turned(s, 'm_rubber', [(R + .045, j - .01, j + .02)])
    _vessel_turned(s, 'm_steel', [(R + .06, j + .01, j + .05)])
    for i in range(12):                                                                      # swing bolts: loosen the eye nut, tip the bolt out of the way
        a = math.radians(15 + 30 * i)
        x, y = R2((R + .065) * math.cos(a)), R2((R + .065) * math.sin(a))
        s.box(m, x - .02, x + .02, y - .02, y + .02, j - .09, j - .03).box('m_steel', x - .01, x + .01, y - .01, y + .01, j - .10, j + .10).box('m_dark', x - .02, x + .02, y - .02, y + .02, j + .05, j + .08)
        p, q = (.03, .01) if abs(math.sin(a)) > .6 else (.01, .03)                           # the eye, along the rim
        for e in (-1, 1):
            u, v = x + e * (p - .01), y + e * (q - .01)
            s.box('m_dark', u - .01, u + .01, v - .01, v + .01, j + .08, j + .12)
        s.box('m_dark', x - p, x + p, y - q, y + q, j + .12, j + .14)
    # hinge with its spring on the side +x, handle opposite
    x = R + .09
    s.solid('m_dark', cyl((x, -.038, j + .04), (x, .038, j + .04), .025, n=16)).solid('m_steel', cyl((x, -.088, j + .04), (x, .088, j + .04), .015, n=12))
    for e in (-1, 1):
        s.box(m, R + .04, R + .12, *sorted((e * .06, e * .08)), j - .08, j + .07).box('m_steel', R - .08, R + .11, *sorted((e * .04, e * .05)), j + .02, j + .10)
        s.box('m_steel', -R - .08, -R - .05, *sorted((e * .05, e * .06)), j + .02, j + .04)
    s.box('m_steel', -R - .10, -R - .08, -.06, .06, j + .02, j + .04)
    # vent on the lid
    z = R2(j + .21)
    s.box('m_steel', -.01, .01, -.01, .01, z - .02, z + .04).box('m_dark', -.02, .02, -.02, .02, z + .04, z + .08).box('m_yellow', -.01, .10, -.01, .01, z + .09, z + .10).box('m_steel', -.01, .01, -.01, .01, z + .08, z + .09)
    s.box('m_steel', -.01, .01, .02, .07, z + .05, z + .07).box('m_steel', -.01, .01, .07, .09, z + .01, z + .07)
    # in at the top, out at the bottom
    _vessel_riser(s, -c, -c, R2(1.30 + k), R, h + .25, m)
    _vessel_riser(s, -c, c, .62, R, h + .25, m)
    for z, dx, dz in ((1.27, .01, .04), (.95, -.04, .01)):                                      # before and behind the bags: the difference says when they are full
        _vessel_gauge(s, -R, R2(z + k), dx, dz)
    s.box('m_steel', -.07, .07, R - .01, R + .01, R2(1.05 + k), R2(1.15 + k))
    # drain
    _vessel_turned(s, 'm_steel', [(.03, .09, .20)])
    s.solid('m_steel', cyl((0, .028, .09), (0, -.298, .09), .03, n=16)).box('m_dark', -.04, .04, -.21, -.13, .05, .13)
    s.box('m_steel', -.01, .01, -.18, -.16, .13, .15).box('m_yellow', -.01, .13, -.18, -.16, .15, .16).solid('m_dark', cyl((0, -.328, .09), (0, -.292, .09), .04, n=16))
    # legs of angle iron, bolted down
    a = R2(R * .815)
    for e in (-1, 1):
        for f in (-1, 1):
            s.box('m_grey', *sorted((e * (a - .08), e * a)), *sorted((f * (a - .01), f * a)), .02, .53).box('m_grey', *sorted((e * (a - .01), e * a)), *sorted((f * (a - .08), f * (a - .01))), .02, .53)
            s.box('m_grey', *sorted((e * (a - .11), e * (a + .05))), *sorted((f * (a - .11), f * (a + .05))), 0, .02).box('m_dark', *sorted((e * (a + .01), e * (a + .03))), *sorted((f * (a + .01), f * (a + .03))), .02, .05)


def _exchanger_plate(s, x0, x1, z0, z1, slots, bars):
    """An end plate cut from thick steel, 64 cm wide: open slots in its long edges for the bolts, notches in the middle for the bars. slots: heights; bars: [(half width, from, to)]"""
    cuts = [(z - .025, z + .025) for z in slots]
    zs = sorted({R2(z) for z in (z0, z1, *[z for c in cuts for z in c], *[z for _, a, b in bars for z in (a, b)]) if z0 <= z <= z1})
    for a, b in zip(zs, zs[1:]):
        m = (a + b) / 2
        out = .26 if any(p < m < q for p, q in cuts) else .32
        hole = next((h for h, p, q in bars if p < m < q), 0)
        for y0, y1 in ((-out, -hole), (hole, out)) if hole else ((-out, out),):
            s.box('m_blue', x0, x1, y0, y1, a, b)


def exchanger(s):
    """Plate heat exchanger: a pack of thin plates hangs on a bar and is squeezed between a fixed and a movable end plate. All four pipes end at the fixed one, x = -.72, y = -.17 and .17, z = .38 and 1.12:
    one liquid has the two on the left, the other the two on the right. The rest of the bar is empty: there the plates are pushed apart for cleaning. The feet end at z = .08"""
    rods = (.285, .505, .735, .965, 1.185)
    _exchanger_plate(s, -.56, -.52, .09, 1.40, rods, ())                                     # fixed, on two feet
    _exchanger_plate(s, -.11, -.07, .17, 1.32, rods, ((.05, 1.20, 1.40), (.03, .10, .22)))    # movable, hangs on the bar
    for y in (-.24, .24):
        s.box('m_blue', -.64, -.45, y - .06, y + .06, .08, .10)
        for x in (-.61, -.48):
            s.box('m_steel', x - .015, x + .015, y - .015, y + .015, .10, .13)
    s.box('m_dark', -.53, -.10, -.25, .25, .21, 1.25)                                        # the gaskets, and the plates between them
    for i in range(20):
        s.box('m_stain', -.51 + i * .02, -.50 + i * .02, -.26, .26, .20, 1.26)
    s.box('m_stain', -.52, .67, -.03, .03, 1.28, 1.38).box('m_stain', -.52, .67, -.02, .02, 1.23, 1.28).box('m_stain', -.52, .67, -.04, .04, 1.21, 1.23)      # the bar, with the lip the plates hang on
    s.box('m_stain', -.52, .67, -.02, .02, .15, .21)                                         # keeps their lower ends in line
    for z in (.18, 1.30, 1.36):                                                              # screws that hold the two bars
        s.box('m_steel', -.58, -.55, -.02, .02, z - .02, z + .02).box('m_steel', .68, .71, -.02, .02, z - .02, z + .02)
    for y in (-.06, .04):                                                                    # the movable plate's roller
        s.box('m_galv', -.12, -.06, y, y + .02, 1.25, 1.44)
    s.solid('m_steel', cyl((-.09, -.037, 1.405), (-.09, .037, 1.405), .024, n=20))
    s.box('m_blue', .67, .69, -.06, .06, .09, 1.40).box('m_blue', .58, .72, -.11, .11, .08, .10)       # the channel at the far end
    for y in (-.06, .05):
        s.box('m_blue', .60, .67, y, y + .01, .09, 1.40)
    for y in (-.09, .09):
        s.box('m_steel', .635, .665, y - .015, y + .015, .10, .13)
    for e in (-1, 1):                                                                        # the bolts: heads at the fixed plate, nuts at the movable one, thread to spare for opening
        for z in rods:
            s.box('m_steel', -.59, .24, *sorted((e * .27, e * .30)), z - .015, z + .015)
            for a, b, c, d in ((-.57, -.56, .25, .035), (-.60, -.57, .26, .025), (-.07, -.06, .25, .035), (-.06, -.02, .26, .025)):
                s.box('m_galv', a, b, *sorted((e * c, e * (c + (.05 if d < .03 else .06)))), z - d, z + d)
    for y in (-.17, .17):                                                                    # pipe connections, 4 inch
        for z in (.38, 1.12):
            s.solid('m_steel', cyl((-.717, y, z), (-.563, y, z), .057, n=28))
            s.solid('m_galv', cyl((-.687, y, z), (-.673, y, z), .11, n=36), cyl((-.657, y, z), (-.643, y, z), .11, n=36)).solid('m_dark', cyl((-.667, y, z), (-.663, y, z), .07, n=28))
            for i in range(8):
                a = math.pi * (i + .5) / 4
                b, c = R2(y + .09 * math.cos(a)), R2(z + .09 * math.sin(a))
                s.box('m_steel', -.71, -.62, b - .01, b + .01, c - .01, c + .01)
    s.box('m_galv', -.57, -.55, -.07, .07, .72, .80)                                         # name plate, blank


def _cabinets_kinds(n):
    """What stands in the row: the switch for the whole row, two rectifiers with their smoothing chokes (the first one runs the voltage up, the second and stronger one holds it), the anode ammeters, the operator's panel"""
    if n < 4:
        return ['feed', 'scr', 'control'][-n:] if n != 2 else ['scr', 'control']
    power = ['scr', 'choke', 'scr', 'scr', 'choke']
    return ['feed'] + [power[i % 5] for i in range(n - 3)] + ['anodes', 'control']


def _cabinets_sheet(s, m, x0, x1, z0, z1, e, holes=()):
    """A door (e = -1) or a bolted back panel (e = 1). Holes are (x0, x1, z0, z1) one above the other, filled with pressed louvres; behind them it is dark"""
    y = sorted((e * (.27 if e < 0 else .28), e * .29))
    if not holes:
        return s.box(m, x0, x1, *y, z0, z1)
    a, b = holes[0][:2]
    s.box(m, x0, a, *y, z0, z1).box(m, b, x1, *y, z0, z1)
    for lo, hi in zip([z0] + [h[3] for h in holes], [h[2] for h in holes] + [z1]):
        s.box(m, a, b, *y, lo, hi)
    for _, _, lo, hi in holes:
        for j in range(round((hi - lo) / .04)):
            s.box(m, a, b, *sorted((e * .28, e * .30)), lo + .01 + j * .04, lo + .03 + j * .04)
    return s


def _cabinets_meter(s, x, z, w, k=0):
    """A square pointer instrument: dark frame, white face one centimetre deeper, pointer"""
    a, h = R2(x - w / 2), R2(z - w / 2)
    y = (-.31, -.29)
    s.box('m_dark', a, a + w, *y, h, h + .03).box('m_dark', a, a + w, *y, h + w - .01, h + w).box('m_dark', a, a + .01, *y, h + .03, h + w - .01).box('m_dark', a + w - .01, a + w, *y, h + .03, h + w - .01)
    s.box('m_white', a + .01, a + w - .01, -.30, -.29, h + .03, h + w - .01)
    p = a + .02 + k * .01
    s.box('m_dark', p, p + .01, -.31, -.30, h + .03, h + .03 + R2(w * .4))


def _cabinets_lamp(s, m, x, z):
    """A pilot lamp or push button on its dark ring"""
    s.box('m_dark', x - .03, x + .03, -.30, -.29, z - .03, z + .03).box(m, x - .02, x + .02, -.31, -.30, z - .02, z + .02)


def cabinets(s, n=4, m='m_cream'):
    """A row of n cabinets, doors to the right side (y = -.29). With 8: the direct current supply of the electrodeposition bath. The transformer that feeds both rectifiers has a casing of its own and is not part of the row"""
    W, P = R2(n * .8), .8
    s.box('m_dark', .02, W - .02, -.27, .28, .20, 1.98)                                      # inside, seen through louvres and in the joints
    s.box('m_dark', .02, W - .02, -.25, .26, 0, .20)                                         # the base: room for the cables, which come up through the floor
    for x, e in ((0, 1), (W, -1)):                                                           # ends of the row
        s.box(m, *sorted((x, x + e * .01)), -.24, .25, .24, 1.94).box(m, *sorted((x + e * .01, x + e * .02)), -.27, .28, .20, 1.98)
    for i in range(n + 1):                                                                   # corners of the base, held to the floor
        a, b = max(.01, R2(i * P - .08)), min(W - .01, R2(i * P + .08))
        c = R2((a + b) / 2)
        for y, e in ((-.25, -1), (.26, 1)):
            s.box('m_dark', a, b, *sorted((y, y + e * .01)), 0, .20)
            s.box('m_galv', c - .03, c + .03, *sorted((y + e * .01, y + e * .04)), 0, .01).box('m_steel', c - .01, c + .01, *sorted((y + e * .02, y + e * .03)), .01, .03)
    for i, kind in enumerate(_cabinets_kinds(n)):
        x = R2(i * P)
        a, b = x + (.01 if i else .02), x + (.80 if i < n - 1 else .78)
        hot = kind in ('scr', 'choke')
        low, high = (x + .16, x + .64, .30, .70), (x + .16, x + .64, 1.50, 1.82)
        _cabinets_sheet(s, m, a, b, .21, 1.97, -1, dict(scr=(low,), choke=(low, high), feed=((x + .16, x + .64, .30, .46),)).get(kind, ()))
        _cabinets_sheet(s, m, a, b, .21, 1.09, 1, (low,) if hot else ())
        _cabinets_sheet(s, m, a, b, 1.10, 1.97, 1, (high,) if hot else ())
        s.box(m, a - .01 * (not i), b + .01 * (i == n - 1), -.29, .29, 1.98, 2.0)            # roof
        for z in (.25, 1.05, 1.14, 1.93):                                                    # the back is bolted on
            for q in (.05, .75):
                s.box('m_steel', x + q - .01, x + q + .01, .29, .30, z - .01, z + .01)
        for z in (.36, 1.08, 1.80):                                                          # hinges
            s.box('m_grey', x + .02, x + .04, -.30, -.29, z, z + .07)
        s.box('m_dark', x + .72, x + .75, -.30, -.29, .98, 1.16).box('m_steel', x + .73, x + .74, -.32, -.30, 1.00, 1.12)
        s.box('m_white', x + .33, x + .47, -.30, -.29, 1.88, 1.92)                           # plate for the name, left blank
        for q in (.05, .75):                                                                 # lifting eyes
            for y in (-.22, .22):
                s.box('m_steel', x + q - .03, x + q - .02, y - .01, y + .01, 2.0, 2.04).box('m_steel', x + q + .02, x + q + .03, y - .01, y + .01, 2.0, 2.04).box('m_steel', x + q - .03, x + q + .03, y - .01, y + .01, 2.04, 2.05)
        if hot:
            for y, z in ((-1, .82), (1, 1.36)):                                              # warning: live parts behind this door
                s.box('m_yellow', x + .35, x + .45, *sorted((y * .29, y * .30)), z, z + .08)
        if kind == 'scr':
            s.box('m_dark', x + .20, x + .60, -.17, .17, 2.0, 2.06).box(m, x + .16, x + .64, -.20, .20, 2.06, 2.10)         # the fan blows out under a hood
            _cabinets_meter(s, x + .27, 1.65, .14, 7), _cabinets_meter(s, x + .53, 1.65, .14, 5)
            for q, c in ((.27, 'l_go'), (.40, 'm_red'), (.53, 'm_white')):
                _cabinets_lamp(s, c, x + q, 1.42)
        elif kind == 'feed':
            _cabinets_meter(s, x + .27, 1.65, .14, 6), _cabinets_meter(s, x + .53, 1.65, .14, 4)
            for q in (.27, .40, .53):                                                        # one lamp for every phase
                _cabinets_lamp(s, 'm_white', x + q, 1.42)
            s.box('m_yellow', x + .33, x + .47, -.30, -.29, 1.00, 1.18).box('m_red', x + .38, x + .42, -.32, -.30, 1.03, 1.15)   # main switch, worked through the door
        elif kind == 'anodes':
            for j in range(4):
                for k, q in enumerate((.17, .29, .51, .63)):                                 # left and right side of the bath
                    _cabinets_meter(s, x + q, 1.68 - j * .13, .10, (3, 4, 4, 3, 2, 4, 3, 4)[(j * 3 + k) % 8])
            _cabinets_lamp(s, 'l_go', x + .23, 1.12), _cabinets_lamp(s, 'm_red', x + .57, 1.12)
        elif kind == 'control':
            for k, q in enumerate((.17, .32, .48, .63)):                                     # volts, amperes, paint temperature, pH
                _cabinets_meter(s, x + q, 1.74, .12, (6, 5, 4, 5)[k])
            s.box('m_dark', x + .13, x + .41, -.30, -.29, 1.32, 1.60).box('m_paper', x + .15, x + .37, -.31, -.30, 1.36, 1.58)    # recorder, paper chart
            s.box('m_red', x + .15, x + .37, -.32, -.31, 1.52, 1.53).box('m_blue', x + .15, x + .37, -.32, -.31, 1.44, 1.45)
            for j, r in enumerate((('l_go', 'm_white', 'm_red'), ('m_green', 'm_dark', 'm_red'))):
                for k, c in enumerate(r):
                    _cabinets_lamp(s, c if c != 'm_dark' else 'm_grey', x + .49 + k * .08, 1.55 - j * .10)
            s.box('m_yellow', x + .52, x + .62, -.30, -.29, 1.24, 1.34).box('m_red', x + .55, x + .59, -.32, -.30, 1.27, 1.31)    # emergency stop


def _ultrafilter_rod(axis, a, b, r, at, inner=0.):
    """Round bar or ring from a to b along an axis; at = its middle in the other two directions: its room, and which cells belong to it"""
    i = 'xyz'.index(axis)
    j, k = [n for n in range(3) if n != i]
    room = [None] * 3
    room[i], room[j], room[k] = tuple(sorted((a, b))), (at[0] - r, at[0] + r), (at[1] - r, at[1] + r)

    def inside(*p):
        d = (p[j] - at[0]) ** 2 + (p[k] - at[1]) ** 2
        return (d < r * r) & (d >= inner * inner)
    return room, inside


def _ultrafilter_cells(s, parts, lo=(-126, -39, 0), hi=(126, 39, 230)):
    """Everything in one grid of 1 cm cells: a cell belongs to the last part that holds its middle, so parts of two materials never share a face"""
    import bricks
    import numpy as np
    mats = sorted({m for m, *_ in parts})
    G = np.zeros([b - a for a, b in zip(lo, hi)], np.int8)
    for m, room, inside in parts:
        cut = [(max(0, math.floor(a * 100 + 1e-6) - l), min(h - l, math.ceil(b * 100 - 1e-6) - l)) for (a, b), l, h in zip(room, lo, hi)]
        g = G[tuple(slice(a, b) for a, b in cut)]
        if inside is None:
            g[...] = mats.index(m) + 1
        else:
            p = np.ogrid[tuple(slice(a + l, b + l) for (a, b), l in zip(cut, lo))]
            g[np.broadcast_to(inside(*[(q + .5) / 100 for q in p]), g.shape)] = mats.index(m) + 1
    cells = {m: bricks.key(np.argwhere(G == i + 1) + np.array(lo)) for i, m in enumerate(mats)}
    for m, (q, _) in bricks.merge({m: k for m, k in cells.items() if len(k)}).items():
        s.quads(m, q)


def ultrafilter(s):
    """Rack of spiral membrane housings: gives the rinses their clear liquid back out of the paint. Six 8-inch housings lie one over the other, each with two elements of 40 inches end to end.
    Paint enters from the header at x = -1.075, runs along the membranes and goes back to the bath through the header at x = 1.075; a valve at each end cuts one housing off for cleaning or new elements.
    What passes the membrane leaves through the middle of the right end cap, one grey line and one flow meter per housing, into the thin header at x = .08. The tubes face y < 0, valves and meters y > 0"""
    parts, R = [], _ultrafilter_rod
    put = lambda m, r: parts.append((m, *r))
    box_ = lambda m, x0, x1, y0, y1, z0, z1: parts.append((m, [tuple(sorted(v)) for v in ((x0, x1), (y0, y1), (z0, z1))], None))
    Y, V, X, N = -.17, .16, 1.075, [R2(.40 + .30 * i) for i in range(6)]                     # housings, headers, and the heights of the housings
    # frame
    for e in (-1, 1):
        for f in (-1, 1):
            box_('m_grey', e * .62, e * .78, f * .29, f * .39, 0, .02)
            box_('m_grey', e * .66, e * .74, f * .30, f * .38, .02, 2.26)
            for x in (.63, .75):
                box_('m_steel', e * x, e * (x + .02), f * .33, f * .35, .02, .04)
        for z in (.06, 2.20):
            box_('m_grey', -.66, .66, e * .31, e * .37, z, z + .06)
            box_('m_grey', e * .67, e * .73, -.30, .30, z, z + .06)
        for z in N:                                                                          # an arm under each housing, cut out to its curve
            box_('m_grey', e * .67, e * .73, -.30, .30, z - .16, z - .08)
    for z in (.45, 1.65):                                                                    # rails that hold the headers and the meter board
        box_('m_grey', -1.13, 1.13, .30, .35, z, z + .05)
        for e in (-1, 1):
            put('m_steel', R('z', z + .02, z + .03, .075, (e * X, V)))
            box_('m_grey', e * 1.04, e * 1.11, .22, .30, z, z + .05)
        for x in (-.01, .34):
            box_('m_grey', x, x + .03, .21, .30, z, z + .05)
    # the two headers for paint, 4-inch: drain and cleaning connection at the foot, main valve and flange at the top
    for e in (-1, 1):
        c = (e * X, V)
        put('m_stain', R('z', .14, 2.28, .06, c))
        put('m_stain', R('z', .12, .14, .05, c))
        for a, b in ((2.05, 2.07), (2.13, 2.15), (2.27, 2.29)):
            put('m_stain', R('z', a, b, .11, c))
        put('m_dark', R('z', 2.07, 2.13, .085, c))
        for i in range(8):                                                                   # bolts, none of them on the middle lines, as flanges are drilled
            x, y = (math.floor((v + .095 * f(math.pi * (2 * i + 1) / 8)) * 100 + 1e-6) / 100 for v, f in zip(c, (math.cos, math.sin)))
            box_('m_steel', x, x + .01, y, y + .01, 2.04, 2.16)
            box_('m_steel', x, x + .01, y, y + .01, 2.26, 2.30)
        z = .22
        put('m_stain', R('y', V, .25, .03, (e * X, z)))
        box_('m_steel', e * X - .035, e * X + .035, .25, .31, z - .04, z + .04)
        put('m_stain', R('y', .31, .36, .035, (e * X, z)))
        put('m_dark', R('y', .36, .38, .045, (e * X, z)))
        box_('m_steel', e * X - .01, e * X + .01, .27, .29, z + .04, z + .06)
        box_('m_yellow', e * X - .01, e * X + .16 * -e, .27, .29, z + .06, z + .07)              # across the pipe: shut
        z = 1.78                                                                             # pressure gauge behind a diaphragm, or the paint would plug it
        put('m_steel', R('x', e * .95, e * 1.03, .015, (V, z)))
        put('m_steel', R('x', e * .975, e * 1.005, .04, (V, z)))
        put('m_dark', R('y', .13, .17, .05, (e * .91, z)))
        put('m_white', R('y', .17, .18, .04, (e * .91, z)))
        for d in range(3):
            box_('m_dark', e * .91 - .01 * d, e * .91 - .01 * d + .01, .17, .18, z + .01 * d * (1 if e < 0 else -1), z + .01 * d * (1 if e < 0 else -1) + .01)
    box_('m_dark', -.99, -.91, V - .015, V + .015, 2.085, 2.115)                                # feed: lever along the pipe, open
    box_('m_yellow', -.91, -.89, V - .02, V + .02, 2.07, 2.27)
    box_('m_dark', X - .035, X + .035, .24, .31, 2.06, 2.14)                                    # return: wheel, because this valve sets the pressure in the housings
    put('m_steel', R('y', .31, .35, .015, (X + .005, 2.10)))
    put('m_yellow', R('y', .34, .36, .09, (X + .005, 2.10), .07))
    box_('m_yellow', X - .075, X + .085, .34, .35, 2.095, 2.105)
    box_('m_yellow', X, X + .01, .34, .35, 2.02, 2.18)
    # the housings
    for i, z in enumerate(N):
        put('m_white', R('x', -1.12, 1.12, .11, (Y, z)))
        for e in (-1, 1):
            put('m_steel', R('x', e * .68, e * .72, .12, (Y, z)))                            # strap on the arm
            for y in (Y - .15, Y + .12):
                box_('m_steel', e * .68, e * .72, max(y, -.30), y + .03, z - .08, z - .06)
            put('m_stain', R('x', e * 1.12, e * 1.16, .125, (Y, z)))                         # clamp in two halves, bolted together, over cap and shell
            for f in (-1, 1):
                box_('m_stain', e * 1.12, e * 1.16, Y - .03, Y + .03, z + f * .12, z + f * .14)
                box_('m_dark', e * 1.13, e * 1.15, Y - .04, Y + .04, z + f * .125, z + f * .135)
            put('m_dark', R('x', e * 1.16, e * 1.18, .10, (Y, z)))
            put('m_grey', R('x', e * 1.18, e * 1.21, .02, (Y, z)))                           # end of the permeate tube; on the left it is plugged
            c = (e * X, z)                                                                   # from the housing's side to the header: clamp, butterfly valve, clamp
            put('m_stain', R('y', Y + .08, V, .045, c))
            for a in (-.03, .04):
                put('m_stain', R('y', a, a + .02, .065, c))
                box_('m_stain', e * X - .02, e * X + .02, a, a + .02, z + .06, z + .08)
            put('m_dark', R('y', -.01, .04, .07, c))
            box_('m_dark', e * .95, e * 1.02, 0, .03, z - .015, z + .015)
            box_('m_yellow', e * .93, e * .95, -.02, .18, z - .01, z + .01)                  # lever along the pipe: open
        # permeate: up, over to the back, along to its meter
        h = R2(z + .12)
        put('m_grey', R('z', z, h, .015, (1.22, Y)))
        put('m_grey', R('y', Y, .26, .015, (1.22, h)))
        put('m_grey', R('x', .20, 1.22, .015, (.26, h)))
        for p in ((1.22, Y, z), (1.22, Y, h), (1.22, .26, h)):
            box_('m_grey', *[v for q in p for v in (q - .02, q + .02)])
        box_('m_steel', .69, .71, .25, .30, h - .02, h + .02)
        box_('m_steel', .40, .44, .24, .28, h - .02, h + .02)                                # small valve
        box_('m_yellow', .39, .43, .28, .29, h - .01, h + .01)
        box_('m_dark', .18, .22, .24, .28, h - .02, h + .03)                                 # flow meter: glass tube before a scale, a float in it
        box_('m_dark', .18, .22, .24, .28, h + .18, h + .23)
        box_('m_white', .17, .23, .23, .24, h + .03, h + .18)
        for d in range(4):
            box_('m_dark', .22, .23, .23, .24, h + .05 + .03 * d, h + .06 + .03 * d)
        f = h + .10 + (.02, 0, .01, -.01, .02, .01)[i]
        box_('m_red', .19, .21, .25, .27, f, f + .02)
        s.box('g_glass', .186, .214, .246, .274, h + .03, h + .18)
        put('m_grey', R('x', .08, .20, .015, (.26, h + .20)))
    # meter board and the header for permeate, 2-inch
    box_('m_galv', -.03, .39, .20, .21, .43, 2.24)
    put('m_grey', R('z', .40, 2.28, .03, (.08, .26)))
    put('m_grey', R('z', .38, .43, .04, (.08, .26)))
    put('m_grey', R('z', 2.26, 2.29, .07, (.08, .26)))
    for x in (-.05, .04):
        for y in (-.05, .04):
            box_('m_steel', .08 + x, .09 + x, .26 + y, .27 + y, 2.29, 2.30)
    for z in (.78, 1.38, 1.98):                                                              # clips that hold it on the board
        put('m_steel', R('z', z, z + .02, .04, (.08, .26)))
        box_('m_steel', .02, .14, .21, .23, z, z + .02)
    put('m_steel', R('y', .28, .37, .01, (.08, .56)))                                        # sample tap, over the rail
    box_('m_steel', .07, .09, .36, .38, .52, .57)
    box_('m_yellow', .07, .09, .33, .36, .57, .60)
    _ultrafilter_cells(s, parts)


# ---------------------------------------------------------------- ovens and tunnels, drawn along the way itself
OVEN = [('m_cream', -1.45, -1.28, 0, 2.48), ('m_cream', 1.28, 1.45, 0, 2.48), ('m_cream', -1.28, 1.28, 2.31, 2.48), ('m_galv', -1.28, 1.28, 0.002, .006), ('m_galv', -1.20, -.55, 2.48, 2.98), ('m_galv', .55, 1.20, 2.48, 2.98),
        ('m_galv', -1.27, -1.13, .30, 1.95), ('m_galv', 1.13, 1.27, .30, 1.95)]
TUNNEL = [('m_stain', -1.50, -1.42, 0, .80), ('m_stain', 1.42, 1.50, 0, .80), ('g_glass', -1.47, -1.455, .80, 2.05), ('g_glass', 1.455, 1.47, .80, 2.05), ('m_stain', -1.50, -1.42, 2.05, 2.50), ('m_stain', 1.42, 1.50, 2.05, 2.50), ('m_stain', -1.42, 1.42, 2.42, 2.50),
          ('m_galv', -.45, .45, 2.50, 2.95), ('l_booth', -1.10, -1.04, 2.37, 2.41), ('l_booth', 1.04, 1.10, 2.37, 2.41)]


def along(way, a, b, step=.6):
    """The way between two seconds, as [(u, v, z of the floor under the dolly, heading)], closer where it bends"""
    R = [r for r in way.rows if a < r[0] < b]
    keys = [a] + [r[0] for r in R] + [b]
    P = [way.pose(t) for t in keys]
    out = [P[0]]
    for p in P[1:]:
        if math.dist(p[:3], out[-1][:3]) > .02:
            out.append(p)
    return [(p[0], p[1], p[2] - L.SEAT, p[3]) for p in out]


def marks_along(pts, gap):
    """Short pieces of the way, one every gap metres"""
    out, d, want = [], 0., gap / 2
    for a, b in zip(pts, pts[1:]):
        n = math.dist(a[:3], b[:3])
        while n > 1e-9 and want <= d + n:
            k = (want - d) / n
            out.append(tuple(x + (y - x) * k for x, y in zip(a, b)))
            want += gap
        d += n
    return out


def little(p, long):
    a = math.radians(p[3])
    c, s = math.cos(a) * long / 2, math.sin(a) * long / 2
    return [(p[0] - c, p[1] - s, p[2], p[3]), (p[0] + c, p[1] + s, p[2], p[3])]


def oven(s, pts, floor, hot=.22):
    """An insulated tunnel. hot: the first part heats by radiation, the rest by moving air. Where it bends it is wider: a body almost five metres long swings its corners out"""
    bend = [i for i, p in enumerate(pts) if p[3] % 90]
    if bend:
        def before(q, d):                                                                    # a point d metres back along the straight from q[0] to q[1]
            k = d / math.dist(q[1][:3], q[0][:3])
            return tuple(a + (b - a) * k for a, b in zip(q[1], q[0]))
        i, j = bend[0] - 1, bend[-1] + 1
        a, b = before((pts[i - 1], pts[i]), 2.6), before((pts[j + 1], pts[j]), 2.6)
        s.sweep(OVEN, pts[:i] + [a]).sweep(OVEN, [b] + pts[j + 1:])
        out = lambda y: y if abs(y) < 1.1 else math.copysign(abs(y) + .50, y)
        s.sweep([(m, out(y0), out(y1), z0, z1) for m, y0, y1, z0, z1 in OVEN], [a] + pts[i:j + 1] + [b])
        for q, e in ((a, 1), (b, -1)):
            s.sweep([('m_cream', 1.45, 1.95, 0, 2.48), ('m_cream', -1.95, -1.45, 0, 2.48)], little(q, .10))
    else:
        s.sweep(OVEN, pts)
    n = max(2, round(len(pts) * hot)) if len(pts) > 6 else 0
    half = [('m_galv', y0, y1, z0, z1) for y0, y1, z0, z1 in ((-1.47, -1.45, 0, 2.50), (1.45, 1.47, 0, 2.50), (-1.47, 1.47, 2.48, 2.50))]
    wide = lambda p: any(math.dist(p[:2], pts[i][:2]) < 2.8 for i in bend)
    more = lambda bars: [(m, *(y if abs(y) < 1.1 else math.copysign(abs(y) + .50, y) for y in (y0, y1)), z0, z1) for m, y0, y1, z0, z1 in bars]
    for p in marks_along(pts, 1.2):
        s.sweep(more(half) if wide(p) else half, little(p, .06))
    first = marks_along(pts, 1.2)
    for p in first[:max(4, round(len(first) * hot))]:
        s.sweep([('l_heat', -1.128, -1.12, .45, 1.8), ('l_heat', 1.12, 1.128, .45, 1.8)], little(p, .9))
    for p in marks_along(pts, 2.4):                                                          # legs under the hump
        if p[2] > floor + .14:
            for y in (-1.30, 1.30):
                s.sweep([('m_grey', y - .06, y + .06, floor - p[2], -.10)], little(p, .12))
            s.sweep([('m_grey', -1.45, 1.45, -.10, 0)], little(p, .10))
    for p in marks_along(pts, 14.7):                                                         # doors for the people who clean it
        if not wide(p):
            s.sweep([('m_grey', -1.475, -1.45, .10, 1.95), ('m_dark', -1.49, -1.475, .95, 1.10)], little(p, .8))


def tunnel(s, pts, floor):
    s.sweep(TUNNEL, pts)
    for p in marks_along(pts, 1.2):
        s.sweep([('m_stain', -1.52, -1.42, 0, 2.52), ('m_stain', 1.42, 1.52, 0, 2.52)], little(p, .07))


def burner(s):
    """Burner and fan of one oven zone; it sits on the oven's back"""
    s.box('m_cream', -1.9, .9, -1.1, 1.1, 0, 1.55).box('m_galv', -1.92, .92, -1.12, 1.12, .50, .53).box('m_galv', -1.92, .92, -1.12, 1.12, 1.02, 1.05)
    s.solid('m_blue', cyl((1.0, -.45, .55), (1.0, .35, .55), .48, n=48), cell=.02).box('m_blue', .75, 1.25, .35, .75, .42, .80).box('m_grey', .7, 1.4, -.5, .8, 0, .08)
    s.solid('m_red', cyl((-2.35, 0, .7), (-1.9, 0, .7), .20, n=32)).box('m_grey', -2.45, -2.25, -.14, .14, .50, .92)
    s.solid('m_yellow', pipe([(-2.3, 0, .9), (-2.3, 0, 1.3), (-2.3, .5, 1.3), (-2.3, 1.05, 1.3), (-2.3, 1.05, .1)], .04, n=12, sub=4))


# ---------------------------------------------------------------- spray booths
def booth(s, long, cuts, lamp='l_booth', under=True, drop=L.DECK):
    """Glass walls, light troughs, filter ceiling, plenum; under the grating the scrubber and its basin on the floor below. cuts: where cross walls stand"""
    B, x1 = 2.55, R2(long)
    for e in (-1, 1):
        E = lambda a, b: tuple(sorted((e * a, e * b)))
        s.box('m_stain', 0, x1, *E(B, B + .06), 0, .60).box('g_glass', 0, x1, *E(B + .02, B + .035), .60, 2.20).box('m_white', 0, x1, *E(B, B + .06), 2.20, 2.45)
        n = round(long / 1.2)
        for i in range(n + 1):
            x = min(x1 - .03, max(.03, long * i / n))
            s.box('m_stain', x - .03, x + .03, *E(B - .01, B + .08), 0, 2.45).box('m_white', x - .02, x + .02, *E(1.88, 2.78), 2.45, 3.32)
        s.box('m_white', 0, x1, *E(2.70, 2.76), 2.45, 3.30).box('m_white', 0, x1, *E(1.88, 2.76), 3.26, 3.32).box('m_white', 0, x1, *E(B, 2.76), 2.42, 2.46)
        a, b = (0, e * 2.50, 2.46), (0, e * 1.90, 3.18)
        q = [a, (x1, a[1], a[2]), (x1, b[1], b[2]), b]
        s.quads('g_glass', [q if e > 0 else q[::-1]])
        for k in (.22, .5, .78):
            y, z = e * (2.50 - .60 * k + .10), 2.46 + .72 * k + .08
            s.box(lamp, .1, x1 - .1, *sorted((y - .016, y + .016)), z - .016, z + .016)
    n = round(long)
    s.box('m_white', 0, x1, -1.90, 1.90, 3.20, 3.24)
    for i in range(n + 1):
        x = min(x1 - .015, max(.015, long * i / n))
        s.box('m_galv', x - .015, x + .015, -1.90, 1.90, 3.18, 3.20)
    for y in (-.95, 0, .95):
        s.box('m_galv', 0, x1, y - .015, y + .015, 3.18, 3.20)
    s.box('m_galv', 0, x1, -2.76, 2.76, 3.32, 5.20)                                          # plenum
    n = round(long / 2.4)
    for i in range(n + 1):
        x = min(x1 - .03, max(.03, long * i / n))
        s.box('m_galv', x - .03, x + .03, -2.80, 2.80, 3.32, 5.24)
    for x in cuts:                                                                          # cross walls, open where the body goes through
        for e in (-1, 1):
            s.box('m_stain', x - .03, x + .03, *sorted((e * 1.30, e * B)), 0, 3.18)
        s.box('m_stain', x - .03, x + .03, -1.30, 1.30, 2.30, 3.18)
    n = round(long / .10)                                                                   # grating
    for i in range(n):
        x = long * (i + .5) / n
        s.box('m_grate', x - .005, x + .005, -B, B, -.04, -.005)
    for y in (-2.0, -1.4, -.7, .7, 1.4, 2.0):
        s.box('m_grate', 0, x1, y - .01, y + .01, -.12, -.04)
    if not under:
        return
    for e in (-1, 1):                                                                       # walls below the floor, sloping sheets with a film of water, the box that leads the air away
        E = lambda a, b: tuple(sorted((e * a, e * b)))
        s.box('m_stain', 0, x1, *E(B, B + .06), -2.40, -.12)
        q = [(0, e * B, -.95), (x1, e * B, -.95), (x1, e * .30, -1.75), (0, e * .30, -1.75)]
        s.quads('m_stain', [q[::-1] if e > 0 else q, [(x, y, z - .05) for x, y, z in (q if e > 0 else q[::-1])]])
        s.quads('w_clear', [[(x, y, z + .02) for x, y, z in (q[::-1] if e > 0 else q)]])
        s.box('m_stain', 0, x1, *E(1.60, 1.66), -drop + .95, -2.40).box('m_stain', 0, x1, *E(1.60, B + .06), -2.46, -2.40)
        s.box('m_galv', 0, x1, *E(1.66, 2.60), -3.80, -2.46)
        n = round(long / 2.4)
        for i in range(n + 1):
            x = min(x1 - .05, max(.05, long * i / n))
            s.box('m_grey', x - .05, x + .05, *E(2.60, 2.70), -drop, -.12).box('m_grey', x - .05, x + .05, *E(1.60, 2.70), -3.90, -3.80)
    n = round(long / 2.25)                                                                  # venturi throats, every 1.5 to 3 m in the builder's patent
    for i in range(n):
        x = long * (i + .5) / n
        s.solid('m_stain', cyl((x, 0, -1.72), (x, 0, -2.30), .30, .17, n=32), cyl((x, 0, -2.30), (x, 0, -2.75), .17, .26, n=32), cell=.02)
    for x in (0, x1 - .06):
        s.box('m_stain', x, x + .06, -B, B, -2.40, -.12).box('m_stain', x, x + .06, -1.60, 1.60, -drop + .95, -2.40)
    s.box('m_stain', 0, x1, -.30, .30, -1.80, -1.75)
    z = -drop
    for y0, y1 in ((-3.1, -3.0), (3.0, 3.1)):
        s.box('h_conc', 0, x1, y0, y1, z, z + .95)
    s.box('h_conc', 0, .1, -3., 3., z, z + .95).box('h_conc', x1 - .1, x1, -3., 3., z, z + .95).box('w_clear', .1, x1 - .1, -3., 3., z + .02, z + .72)


def air_knife(s):
    """Blows the last dust off a body: an arch of ionizing nozzles"""
    for e in (-1, 1):
        s.box('m_blue', -.08, .08, *sorted((e * 1.36, e * 1.48)), 0, 2.45)
        for i in range(12):
            z = .55 + i * .15
            s.box('m_steel', -.03, .03, *sorted((e * 1.28, e * 1.36)), z - .02, z + .02)
    s.box('m_blue', -.08, .08, -1.48, 1.48, 2.45, 2.57)
    for i in range(14):
        y = -1.17 + i * .18
        s.box('m_steel', -.03, .03, y - .02, y + .02, 2.37, 2.45)


def ahu(s, a=11., b=5., h=3.6):
    """Air house: takes in outside air, cleans it, brings it to temperature and to 72 percent humidity"""
    s.box('m_grey', -a / 2, a / 2, -b / 2, b / 2, 0, .15).box('m_galv', -a / 2, a / 2, -b / 2, b / 2, .15, h)
    n = round(a / 1.1)
    for i in range(n + 1):
        x = -a / 2 + a * i / n
        s.box('m_grey', x - .025, x + .025, -b / 2 - .03, b / 2 + .03, .15, h + .03)
    for x in (-a * .32, 0, a * .32):
        s.box('m_white', x - .4, x + .4, -b / 2 - .05, -b / 2, .3, 2.2).box('m_dark', x + .25, x + .30, -b / 2 - .08, -b / 2 - .05, 1.1, 1.3)
    s.box('m_blue', a / 2, a / 2 + .7, -.6, .6, .15, 1.1).box('m_grey', a / 2 + .1, a / 2 + .6, -.9, -.6, .15, .9)


# ---------------------------------------------------------------- robots: five pieces that turn on each other
ARMS = dict(z=.95, upper=1.15, fore=1.10, tool=.42)                                           # height of the shoulder, lengths of the links


def bot_foot(s):
    s.box('m_grey', -.30, .30, -.30, .30, 0, .04).solid('m_dark', cyl((0, 0, .04), (0, 0, .42), .24, .20, n=44))


def pedestal(s):
    s.box('m_grey', -.36, .36, -.36, .36, 0, .05).box('m_white', -.30, .30, -.30, .30, .05, .80)


def bot_turn(s, m='m_white'):
    s.solid(m, cyl((0, 0, .42), (0, 0, .62), .25, n=48), rbox((0, 0, .80), (.36, .26, .40), .05)).solid('m_dark', cyl((0, -.21, .95), (0, .21, .95), .15, n=40)).box('m_grey', -.32, -.12, -.10, .10, .50, .80)


def bot_upper(s, m='m_white'):
    s.solid(m, cyl((0, -.11, 0), (0, .11, 0), .145, n=40), rbox((0, 0, .57), (.18, .15, 1.09), .04), cyl((0, -.10, 1.15), (0, .10, 1.15), .12, n=36)).solid('m_dark', cyl((0, .10, 1.15), (0, .19, 1.15), .085, n=28))


def bot_fore(s, m='m_white'):
    s.solid(m, rbox((-.02, 0, 0), (.30, .20, .24), .04), cyl((.12, 0, 0), (.95, 0, 0), .085, .065, n=32)).solid('m_dark', cyl((.95, -.06, 0), (.95, .06, 0), .07, n=28), cyl((.95, 0, 0), (1.10, 0, 0), .055, n=24))


def bot_bell(s):
    """Paint bell: a cup that spins tens of thousands of times a minute, and a ring of shaping air"""
    s.solid('m_white', cyl((0, 0, 0), (.30, 0, 0), .06, .075, n=32)).solid('m_steel', cyl((.30, 0, 0), (.38, 0, 0), .06, .035, n=28), cyl((.38, 0, 0), (.42, 0, 0), .025, .035, n=24))


def bot_nozzle(s):
    """Sealer nozzle"""
    s.solid('m_dark', cyl((0, 0, 0), (.18, 0, 0), .05, n=24)).solid('m_steel', cyl((.18, 0, 0), (.36, 0, 0), .025, n=16), cyl((.36, 0, 0), (.42, 0, 0), .012, n=12))


def spray(s, m, long=.26, wide=.24):
    """The cloud between bell and body: nested thin cones"""
    n = 14
    for k in (1., .72, .45):
        r0, r1 = .03 * k, wide * k
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            s.quads(m, [[(.42, r0 * math.cos(a), r0 * math.sin(a)), (.42 + long, r1 * math.cos(a), r1 * math.sin(a)), (.42 + long, r1 * math.cos(b), r1 * math.sin(b)), (.42, r0 * math.cos(b), r0 * math.sin(b))]])


# ---------------------------------------------------------------- lifts
def lift_frame(s, up=L.DECK, half=1.62, cage=True):
    """Four masts, a crown with the motor, fences on both floors"""
    top = up + 3.3
    for x in (-3.05, 3.05):
        for y in (-half, half):
            s.box('m_yellow', x - .09, x + .09, y - .09, y + .09, 0, top).box('m_dark', x - .02, x + .02, *sorted((y - math.copysign(.09, y), y - math.copysign(.12, y))), .1, top - .3)
    for y in (-half, half):
        s.box('m_yellow', -3.14, 3.14, y - .09, y + .09, top, top + .20)
    for x in (-3.05, 3.05):
        s.box('m_yellow', x - .09, x + .09, -half + .09, half - .09, top, top + .20)
    s.box('m_grey', -.7, .7, -half + .09, half - .09, top + .20, top + .32).solid('m_blue', cyl((-.1, -.45, top + .62), (-.1, .25, top + .62), .24, n=36)).box('m_dark', -.4, .3, .25, .75, top + .34, top + .90)
    for x in (-3.05, 3.05):
        s.solid('m_steel', cyl((x, -half + .1, top + .32), (x, half - .1, top + .32), .05, n=16))
        for y in (-half, half):
            s.solid('m_dark', cyl((x, y - .05, top + .32), (x, y + .05, top + .32), .16, n=28))
    if cage:
        for z in (0, up):
            for y in (-half - .33, half + .33):
                for i in range(6):
                    x = -3.1 + i * 1.24
                    s.box('m_yellow', x - .025, x + .025, y - .025, y + .025, z, z + 2.1)
                for h in (.10, 1.05, 2.1):
                    s.box('m_yellow', -3.1, 3.1, y - .02, y + .02, z + h - .02, z + h + .02)
                for i in range(61):
                    x = -3.08 + i * .1027
                    s.box('m_dark', x - .002, x + .002, y - .002, y + .002, z + .10, z + 2.1)
                for i in range(20):
                    s.box('m_dark', -3.1, 3.1, y - .002, y + .002, z + .12 + i * .1, z + .124 + i * .1)


def lift_table(s, half=1.62):
    """The platform; it moves with the body"""
    for y in (-.75, .75):
        s.box('m_grey', -2.95, 2.95, y - .07, y + .07, -.24, -.02)
    for x in (-2.9, -1.4, 0, 1.4, 2.9):
        s.box('m_grey', x - .05, x + .05, -half + .12, half - .12, -.22, -.04)
    for x in (-3.05, 3.05):
        for y in (-half + .22, half - .22):
            s.box('m_yellow', x - .12, x + .12, y - .10, y + .10, -.35, .25)
    s.box('m_grate', -2.95, 2.95, -.95, .95, -.03, -.001)
    for m, y0, y1, z0, z1 in FLOOR:
        s.box(m, -2.95, 2.95, y0, y1, 0, z1)


# ---------------------------------------------------------------- where people work
def light_arch(s, dense=False):
    """Tubes around the body: a grain of dust throws a shadow, a dent bends the reflection"""
    for e in (-1, 1):
        s.box('m_white', -.05, .05, *sorted((e * 2.05, e * 2.15)), 0, 2.75).box('m_white', -.10, .10, *sorted((e * 2.00, e * 2.05)), .55, 2.35)
        for x in ((-.06, .06) if dense else (0,)):
            s.box('l_tube', x - .013, x + .013, *sorted((e * 1.965, e * 1.99)), .60, 2.30)
    s.box('m_white', -.05, .05, -2.15, 2.15, 2.75, 2.85).box('m_white', -.10, .10, -1.7, 1.7, 2.70, 2.75)
    for y in (-.85, .85):
        for x in ((-.06, .06) if dense else (0,)):
            s.box('l_tube', x - .013, x + .013, y - .70, y + .70, 2.665, 2.69)


def lamp_strip(s, long=2.4):
    """Hanging strip light with two tubes"""
    s.box('m_white', -long / 2, long / 2, -.14, .14, 0, .06)
    for y in (-.07, .07):
        s.box('l_tube', -long / 2 + .05, long / 2 - .05, y - .013, y + .013, -.035, -.009)
    for x in (-long / 2 + .2, long / 2 - .2):
        s.box('m_dark', x - .004, x + .004, -.004, .004, .06, .9)


def cart(s):
    """Tool cart with sandpaper, cloths and polish"""
    for z in (.25, .60, .92):
        s.box('m_stain', -.40, .40, -.25, .25, z, z + .02).box('m_stain', -.40, .40, -.25, -.23, z + .02, z + .07).box('m_stain', -.40, .40, .23, .25, z + .02, z + .07)
    for x in (-.38, .38):
        for y in (-.23, .23):
            s.box('m_steel', x - .015, x + .015, y - .015, y + .015, .10, 1.0).box('m_dark', x - .04, x + .04, y - .02, y + .02, 0, .10)
    s.box('m_paper', -.30, -.10, -.12, .10, .94, .99).box('m_cloth', .02, .22, -.14, .08, .94, 1.0).box('m_red', .27, .33, -.05, .02, .94, 1.12).box('m_blue', -.2, .1, -.15, .15, .62, .74).box('m_white', -.3, 0, -.12, .12, .27, .40)


def bench(s):
    s.box('m_stain', -.9, .9, -.35, .35, .86, .90).box('m_stain', -.85, .85, -.30, .30, .20, .23)
    for x in (-.84, .84):
        for y in (-.30, .30):
            s.box('m_steel', x - .025, x + .025, y - .025, y + .025, 0, .86)
    s.box('m_blue', -.7, -.4, -.2, .1, .90, 1.05).box('m_paper', -.2, .15, -.2, .15, .90, .98).box('m_white', .4, .7, -.15, .15, .90, 1.10)


def film_rack(s):
    """Rolls of masking film and paper"""
    for x in (-.8, .8):
        for y in (-.3, .3):
            s.box('m_grey', x - .025, x + .025, y - .025, y + .025, 0, 1.9)
    for i, z in enumerate((.35, .80, 1.25, 1.70)):
        s.solid('m_paper' if i % 2 else 'm_white', cyl((-.72, 0, z), (.72, 0, z), .13, n=32)).solid('m_dark', cyl((-.8, 0, z), (.8, 0, z), .03, n=16))
    s.box('m_steel', -.8, .8, -.36, -.33, .95, 1.0)


def drum(s, m='m_blue'):
    s.solid(m, cyl((0, 0, 0), (0, 0, .88), .285, n=44), cyl((0, 0, .28), (0, 0, .31), .30, n=44), cyl((0, 0, .57), (0, 0, .60), .30, n=44))


def drum_pump(s):
    """Wax or sealer from the drum: ram pump, hose, gun"""
    drum(s, 'm_red')
    for x in (-.42, .42):
        s.solid('m_steel', cyl((x, 0, .05), (x, 0, 1.75), .035, n=18))
    s.box('m_grey', -.55, .55, -.35, .35, 0, .05).box('m_grey', -.48, .48, -.08, .08, 1.70, 1.82).solid('m_blue', cyl((0, 0, .90), (0, 0, 1.70), .09, n=24)).box('m_dark', .1, .3, -.1, .1, 1.3, 1.55)
    s.solid('m_dark', pipe([(0, -.1, 1.5), (0, -.5, 1.7), (.1, -.8, 1.2), (.2, -.8, .6), (.35, -.7, .9)], .018, n=8, sub=6))


def pallet(s, load='drums'):
    for y in (-.55, 0, .55):
        s.box('m_paper', -.6, .6, y - .05, y + .05, 0, .10)
    for i in range(7):
        x = -.55 + i * .183
        s.box('m_paper', x - .06, x + .06, -.6, .6, .10, .125)


def kettle(s, m='m_stain', lid='m_blue'):
    """Paint tank with its stirrer; the ring line carries the paint to the booths and back, day and night"""
    s.solid(m, cyl((0, 0, .45), (0, 0, 1.55), .55, n=56), cyl((0, 0, .30), (0, 0, .45), .30, .55, n=44), cyl((0, 0, 1.55), (0, 0, 1.60), .58, n=56), cell=.02)
    s.solid(lid, cyl((0, 0, 1.68), (0, 0, 2.05), .11, n=28)).box('m_grey', -.16, .16, -.16, .16, 1.60, 1.68)
    for x, y in ((-.42, -.42), (.42, -.42), (.42, .42), (-.42, .42)):
        s.box('m_steel', x - .03, x + .03, y - .03, y + .03, 0, .50)
    s.solid('m_steel', cyl((0, 0, .30), (0, 0, .15), .035, n=14), cyl((0, 0, .15), (.6, 0, .15), .035, n=14))


def fan(s):
    """Exhaust fan of a booth: snail casing, belt drive"""
    s.solid('m_blue', cyl((0, -.45, 1.25), (0, .45, 1.25), 1.0, n=64), cell=.02)
    s.box('m_blue', .30, 1.0, -.45, .45, 1.25, 2.5).box('m_grey', -1.0, 1.9, -.7, .9, 0, .20).box('m_grey', -.25, .25, -.75, -.45, .2, 1.4).box('m_dark', 1.1, 1.75, -.35, .25, .2, .75).box('m_yellow', -.2, 1.6, .50, .62, .35, 1.45)


def forklift(s):
    s.box('m_orange', -1.0, .75, -.52, .52, .25, .85).box('m_orange', -1.05, -.55, -.50, .50, .85, 1.10).box('m_dark', -.45, .05, -.28, .28, .85, 1.0).box('m_dark', -.50, -.40, -.26, .26, 1.0, 1.5)
    for x in (-.55, .62):
        for y in (-.48, .48):
            s.box('m_dark', x - .03, x + .03, y - .03, y + .03, .85, 2.1)
    s.box('m_dark', -.60, .68, -.53, .53, 2.1, 2.14)
    for y in (-.38, .38):
        s.box('m_dark', .85, .95, y - .05, y + .05, .05, 2.2).box('m_steel', .98, 2.05, y - .20, y - .08, .05, .09)
    s.box('m_dark', .95, .99, -.5, .5, .10, .55)
    for x, r in ((.45, .30), (-.70, .24)):
        for y in (-.50, .50):
            s.solid('m_rubber', cyl((x, y - .09, r), (x, y + .09, r), r, n=36))


def andon(s):
    """The board above a line section: which station has pulled the cord"""
    s.box('m_dark', -.08, .08, -1.6, 1.6, 0, .85)
    for e in (-1, 1):
        for i in range(8):
            y = -1.4 + i * .4
            s.box('l_go' if i not in (5,) else 'l_warn', *sorted((e * .08, e * .09)), y - .14, y + .14, .12, .36).box('m_white', *sorted((e * .08, e * .085)), y - .14, y + .14, .46, .74)
    for y in (-1.3, 1.3):
        s.box('m_dark', -.01, .01, y - .01, y + .01, .85, 2.2)


def person(s, pose='stand', suit='m_white', hood=True):
    """Somebody at work, facing +x. Hands: where they reach, in metres before the body and above the floor"""
    H = dict(stand=((.12, -.26, .86), (.12, .26, .86), 0.), reach=((.52, -.20, 1.25), (.50, .16, 1.12), .06), high=((.46, -.18, 1.62), (.44, .18, 1.50), .02), low=((.58, -.18, .72), (.55, .16, .80), .30), carry=((.42, -.18, 1.02), (.42, .18, 1.02), 0.))[pose]
    lean, c = H[2], .02
    hip, neck = (0., 0., .90), (lean, 0., 1.44 - lean * .25)
    bar = lambda p, q, r0, r1: U(cyl(p, q, r0, r1, n=24), ball(p, r0, n=12), ball(q, r1, n=12))
    body = [bar((0, y, .10), (0, y * .9, .88), .068, .088) for y in (-.11, .11)]
    body += [rbox((lean * .5, 0, 1.17 - lean * .1), (.23 + lean * .5, .37, .58), .07), bar(hip, (0, .01, .95), .15, .15)]
    for hand, y in ((H[0], -.21), (H[1], .21)):
        sh = (lean * .92, y, 1.38 - lean * .22)
        el = ((sh[0] + hand[0]) / 2 - .05, (sh[1] + hand[1]) / 2 + math.copysign(.07, y), (sh[2] + hand[2]) / 2 - .10)
        body += [bar(sh, el, .058, .050), bar(el, hand, .048, .038)]
    s.solid(suit, *body, cell=c)
    s.solid('m_skin', ball((lean + .035, 0, 1.60 - lean * .25), .092, n=20), *[ball(tuple(a + b for a, b in zip(h, (.03, 0, 0))), .045, n=12) for h in H[:2]], cell=c)
    if hood:
        s.solid(suit, U(ball((lean, 0, 1.62 - lean * .25), .118, n=20) - box((lean + .10, 0, 1.60 - lean * .25), (.14, .17, .17))), cell=c)
    else:
        s.solid('m_blue', U(cyl((lean, 0, 1.655 - lean * .25), (lean, 0, 1.73 - lean * .25), .098, .080, n=28), box((lean + .10, 0, 1.665 - lean * .25), (.10, .14, .02))), cell=c)
    s.solid('m_dark', *[rbox((.04, y, .05), (.27, .10, .10), .03) for y in (-.11, .11)], cell=c)


def fence(s, long=2.4):
    for x in (0, long):
        s.box('m_yellow', x - .025, x + .025, -.025, .025, 0, 2.0)
    for z in (.12, 1.98):
        s.box('m_yellow', 0, long, -.02, .02, z - .02, z + .02)
    for i in range(int(long / .1)):
        s.box('m_dark', .05 + i * .1, .054 + i * .1, -.002, .002, .12, 1.98)
    for i in range(18):
        s.box('m_dark', 0, long, -.002, .002, .2 + i * .1, .204 + i * .1)


def shelf(s):
    for x in (-1.2, 1.2):
        for y in (-.3, .3):
            s.box('m_blue', x - .03, x + .03, y - .03, y + .03, 0, 2.2)
    for k, z in enumerate((.15, .75, 1.35, 1.95)):
        s.box('m_grey', -1.2, 1.2, -.3, .3, z, z + .03)
        for i in range(5):
            s.box(('m_paper', 'm_blue', 'm_white', 'm_green', 'm_red')[(i * 2 + k) % 5], -1.08 + i * .46, -.72 + i * .46, -.22, .22, z + .03, z + .22 + .05 * ((i + k) % 3))


def moon_roof(s):
    """Rack with sliding roofs and the arm that lifts them in"""
    for x in (-.9, .9):
        for y in (-.4, .4):
            s.box('m_grey', x - .03, x + .03, y - .03, y + .03, 0, 1.7)
    for i in range(6):
        z = .3 + i * .23
        s.box('m_dark', -.85, .85, -.38, .38, z, z + .03).box('g_glass', -.6, .6, -.3, .3, z + .03, z + .036)
    s.box('m_yellow', 1.25, 1.37, -.06, .06, 0, 2.9).box('m_yellow', -.3, 1.37, -.05, .05, 2.78, 2.9).box('m_dark', -.32, -.28, -.02, .02, 1.9, 2.78).box('m_dark', -.6, .0, -.03, .03, 1.86, 1.9)
    for x in (-.55, -.05):
        s.solid('m_rubber', cyl((x, 0, 1.78), (x, 0, 1.86), .07, n=20))


def small_oven(s):
    """Infra-red lamp on wheels for spot repairs"""
    s.box('m_grey', -.4, .4, -.3, .3, .05, .12).box('m_grey', -.03, .03, -.03, .03, .12, 1.6).box('m_red', -.12, .02, -.5, .5, .8, 1.5)
    for i in range(4):
        s.box('l_heat', -.13, -.12, -.42 + i * .23, -.27 + i * .23, .86, 1.44)

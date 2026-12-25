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
def dolly(s):
    """Stands on the floor; its pads carry the body at layout.SEAT"""
    for y in (-.45, .45):
        s.box('m_grey', -2.35, 2.35, y - .04, y + .04, .22, .32)
    for x in (-2.2, -1.35, 0, 1.35, 2.2):
        s.box('m_grey', x - .04, x + .04, -.41, .41, .24, .31)
    for x in (-1.35, 1.35):
        s.box('m_grey', x - .05, x + .05, -.74, .74, .32, .40)
        for y in (-.70, .70):
            s.box('m_steel', x - .03, x + .03, y - .03, y + .03, .40, .58).box('m_rubber', x - .07, x + .07, y - .05, y + .05, .58, .62)
    for x in (-1.9, 1.9):
        for y in (-.45, .45):
            s.box('m_dark', x - .07, x + .07, y - .07, y + .07, .19, .22).box('m_dark', x - .05, x + .05, y - .055, y - .035, .07, .19).box('m_dark', x - .05, x + .05, y + .035, y + .055, .07, .19)
            s.solid('m_rubber', cyl((x, y - .03, .10), (x, y + .03, .10), .10, n=28))
    s.box('m_yellow', 2.35, 2.47, -.06, .06, .16, .30).box('m_yellow', 2.39, 2.43, -.02, .02, .03, .16).box('m_red', -2.43, -2.35, -.10, .10, .22, .30)


def hanger(s):
    """Hangs on two trolleys; its middle is the underside of the body. The lower part has been through the paint bath a thousand times"""
    H, A = L.HANG, L.ARM
    s.box('m_yellow', -A - .1, A + .1, -.06, .06, H - .42, H - .28)
    for x in (-A, A):
        s.box('m_dark', x - .04, x + .04, -.03, .03, H - .28, H + .02)
        for y in (-.09, .09):
            s.box('m_dark', x - .10, x + .10, y - .015, y + .015, H - .06, H + .14)
            for d in (-.07, .07):
                s.solid('m_steel', cyl((x + d, y * .4, H + .10), (x + d, y * .85, H + .10), .045, n=20))
    for x in (-1.05, 1.05):
        s.box('m_yellow', x - .05, x + .05, -1.24, 1.24, H - .52, H - .42)
        for e in (-1, 1):
            a, b = sorted((e * 1.14, e * 1.24))
            s.box('m_grey', x - .05, x + .05, a, b, -.14, H - .52)
            a, b = sorted((e * .60, e * 1.14))
            s.box('m_grey', x - .05, x + .05, a, b, -.14, -.05).box('m_dark', x - .05, x + .05, *sorted((e * .60, e * .72)), -.05, 0.)
    for e in (-1, 1):
        s.box('m_grey', -1., 1., *sorted((e * 1.16, e * 1.22)), 1.0, 1.06)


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
    M = 'm_stain' if not anodes else 'm_cream'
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
    return dict(x0=a0 - .1, x1=a1 + 1.1, y=inside + w + .10)


def railing(s, x0, x1, y, z, m='h_rail', gap=1.4):
    n = max(1, round((x1 - x0) / gap))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        s.box(m, x - .02, x + .02, y - .02, y + .02, z, z + 1.05)
    for h in (.55, 1.05):
        s.box(m, x0, x1, y - .02, y + .02, z + h - .02, z + h + .02)
    s.box(m, x0, x1, y - .008, y + .008, z, z + .10)


def gangway(s, x0, x1, y0, y1, z, rail=None):
    """A grating on legs"""
    s.box('h_steel', x0, x1, y0, y0 + .05, z - .14, z).box('h_steel', x0, x1, y1 - .05, y1, z - .14, z)
    n = round((x1 - x0) / .10)
    for i in range(n + 1):
        x = x0 + (x1 - x0 - .008) * i / n
        s.box('m_grate', x, x + .01, y0 + .05, y1 - .05, z - .03, z)
    for k in (.33, .66):
        s.box('m_grate', x0, x1, y0 + (y1 - y0) * k, y0 + (y1 - y0) * k + .01, z - .03, z)
    n = max(1, round((x1 - x0) / 2.4))
    for i in range(n + 1):
        x = min(max(x0 + (x1 - x0) * i / n, x0 + .04), x1 - .04)
        for y in (y0 + .03, y1 - .03):
            s.box('h_steel', x - .03, x + .03, y - .03, y + .03, 0, z - .14)
    if rail is not None:
        railing(s, x0, x1, rail, z)


def stairs(s, z, wide=.9, m='h_steel', step=.19, deep=.27):
    """Up along +x from the floor to z; its top edge lies at x = 0"""
    n = round(z / step)
    for i in range(1, n):
        x = -(n - i) * deep
        s.box('m_grate', x - .02, x + deep, -wide / 2 + .04, wide / 2 - .04, z * i / n - .04, z * i / n)
    a = math.atan2(z, n * deep)
    for y in (-wide / 2, wide / 2 - .04):
        s.prism(m, [(-n * deep, 0), (-n * deep + .30, 0), (0, z - .22), (0, z)], y, y + .04)
        s.prism('h_rail', [(-n * deep, .92), (0, z + .92), (0, z + .96), (-n * deep, .96)], y, y + .04)
        for k in (.02, .35, .68, 1.):
            x = -n * deep * (1 - k)
            s.box('h_rail', x - .04, x, y, y + .04, z * k, z * k + .92)


def shower(s, long, water='w_clear', zone=1.2):
    """A spray tunnel for a hanging body: a sump, sloping floors, glass walls, rings of nozzles, a slot in the roof for the hanger"""
    zone = R2(zone)
    s.box('m_stain', .0, long, -1.75, 1.75, .12, 1.35).box('m_grey', .0, long, -1.80, 1.80, 0, .12)
    for e in (-1, 1):
        s.prism('m_stain', [(0, 1.35), (long, 1.35), (long, 1.41), (0, 1.41)], *sorted((e * .35, e * 1.8)))
        s.box('m_stain', 0, long, *sorted((e * 1.66, e * 1.72)), 1.41, 2.75).box('m_stain', 0, long, *sorted((e * 1.66, e * 1.72)), 5.25, 6.16)
        n = round(long / 1.2)
        for i in range(n + 1):
            x = min(long - .04, max(.04, long * i / n))
            s.box('m_stain', x - .04, x + .04, *sorted((e * 1.64, e * 1.76)), 1.41, 6.16)
        s.box('g_glass', 0, long, *sorted((e * 1.685, e * 1.695)), 2.75, 5.25)
        s.box('m_stain', 0, long, *sorted((e * .16, e * 1.72)), 6.16, 6.22).box('m_rubber', 0, long, *sorted((e * .11, e * .16)), 6.18, 6.20)
    n = max(2, round((long - 1.) / .75))
    for i in range(n):                                                                       # the rings
        x = R2(.5 + (long - 1.) * i / (n - 1))
        r = pipe([(x, -1.40, 5.05), (x, -1.45, 4.6), (x, -1.45, 3.1), (x, -1.2, 2.75), (x, 0, 2.7), (x, 1.2, 2.75), (x, 1.45, 3.1), (x, 1.45, 4.6), (x, 1.40, 5.05)], .035, n=12, sub=4)
        s.solid('m_steel', r)
        for z in (3.1, 3.5, 3.9, 4.3, 4.7):
            for e in (-1, 1):
                s.box('m_blue', x - .02, x + .02, *sorted((e * 1.34, e * 1.42)), z - .02, z + .02)
                if zone:
                    s.quads('w_mist', [[(x, e * 1.34, z), (x + .22, e * .98, z - .30), (x + .02, e * .97, z + .02), (x - .20, e * .98, z + .26)][::e]])
    s.box(water, .06, long - .06, -.35, .35, 1.36, 1.38)


def pump(s, m='m_blue'):
    """Pump and motor on a base"""
    s.box('m_grey', -.55, .55, -.22, .22, 0, .12)
    s.solid(m, cyl((-.10, 0, .36), (.48, 0, .36), .17, n=28), cyl((-.42, 0, .36), (-.24, 0, .36), .21, n=28)).box('m_dark', -.24, -.10, -.06, .06, .12, .40)
    s.box(m, -.05, .43, -.14, .14, .12, .22).box('m_dark', .12, .30, .12, .24, .40, .52)
    s.solid('m_steel', cyl((-.33, 0, .5), (-.33, 0, .78), .06, n=20), cyl((-.7, 0, .36), (-.42, 0, .36), .08, n=20), cyl((-.33, 0, .76), (-.33, 0, .80), .11, n=20))


def vessel(s, r=.45, h=2.2, m='m_stain'):
    """An upright filter or resin column"""
    s.solid(m, cyl((0, 0, .45), (0, 0, h - r * .35), r, n=48), place(ball((0, 0, 0), r, n=20), (0, 0, h - r * .35), [[1, 0, 0], [0, 1, 0], [0, 0, .5]]), cell=.02)
    s.solid('m_steel', cyl((0, 0, h - r * .55), (0, 0, h - r * .55 + .05), r + .05, n=48), cyl((0, 0, h - .1), (0, 0, h + .25), .05, n=16))
    for x, y in ((-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7)):
        s.box('m_grey', x * r - .04, x * r + .04, y * r - .04, y * r + .04, 0, .75)


def exchanger(s):
    """Plate heat exchanger"""
    for i in range(22):
        s.box('m_stain' if i % 2 else 'm_grey', -.42 + i * .04, -.40 + i * .04, -.26, .26, .22, 1.30)
    for x in (-.52, .48):
        s.box('m_blue', x - .04, x + .04, -.32, .32, .08, 1.45)
    for y in (-.28, .28):
        for z in (.18, 1.36):
            s.box('m_steel', -.62, .72, y - .02, y + .02, z - .02, z + .02)
    for y in (-.17, .17):
        for z in (.38, 1.12):
            s.solid('m_steel', cyl((-.72, y, z), (-.55, y, z), .06, n=16))


def cabinets(s, n=4, m='m_cream'):
    """A row of switch cabinets"""
    for i in range(n):
        x = i * .8
        s.box('m_dark', x + .02, x + .78, -.28, .28, 0, .10).box(m, x + .005, x + .795, -.30, .30, .10, 2.10)
        s.box('m_dark', x + .66, x + .70, -.315, -.30, 1.0, 1.18).box('m_grey', x + .14, x + .56, -.31, -.30, 1.45, 1.75)
        for j in range(3):
            s.box('l_go' if j == 0 else 'm_red' if j == 1 else 'm_white', x + .20 + j * .12, x + .24 + j * .12, -.32, -.31, 1.32, 1.36)
        for j in range(6):
            s.box('m_dark', x + .15, x + .65, -.306, -.30, .28 + j * .04, .295 + j * .04)


def ultrafilter(s):
    """Rack of membrane tubes: gives the rinses their clear liquid back out of the paint"""
    for x in (-.9, .9):
        for y in (-.35, .35):
            s.box('m_grey', x - .04, x + .04, y - .04, y + .04, 0, 2.3)
    for i in range(6):
        for y in (-.18, .18):
            z = .45 + i * .32
            s.solid('m_white', cyl((-1.05, y, z), (1.05, y, z), .10, n=24))
            s.solid('m_dark', cyl((-1.12, y, z), (-1.05, y, z), .12, n=24), cyl((1.05, y, z), (1.12, y, z), .12, n=24))
    s.solid('m_steel', cyl((-1.2, 0, .2), (-1.2, 0, 2.3), .06, n=16), cyl((1.2, 0, .2), (1.2, 0, 2.3), .06, n=16))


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
        if p[2] > floor + .08:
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

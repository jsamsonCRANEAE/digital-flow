"""The hall of Paint 2: outer shape, bays and rooftop houses as measured from the air; what stands inside it (upper floors, stairs, lamps) is our own drawing in the usual way of building."""
import json
import math
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import layout as L
import machines as M

GROUND = 279.89
DECK, AIR = L.DECK, 12.6                                                                  # upper floor; floor of the air houses in the tall block
LINES = [round(L.WEST + i * L.BAY, 2) for i in range(8)]                                   # lines of columns, west to east
CROSS = [round(L.SOUTH + j * L.LONG, 2) for j in range(25)]
TALL = (-281.5, -202.5, -92.5, 107.)
# upper floors: (u0, u1, v0, v1)
DECKS = [(-301.2, -163.8, 107., 244.2), (-301.2, -202.8, -92.3, 107.), (-176., -163.8, -148.2, 107.), (-184., -163.8, 244.2, 331.), (-163.8, -141., 293., 308.), (-258.5, -245.5, -106., -92.3)]
STAIRS = [(-292.4, 30., 90), (-264.8, -64., 90), (-239.2, 46., 90), (-206.2, -60., 90), (-193.2, 180., 90), (-172.6, -60., 90), (-264.6, 150., 90), (-227.4, -40., 90)][:7]
UP2 = [(-261.8 + 3., 40., 90), (-222.7 + 3., 40., 90)]                                       # from the upper floor to the air houses


def shell():
    return json.loads((L.DATA / 'shell.json').read_text())


def cells(poly):
    """A square-cornered outline as rectangles"""
    U = sorted({p[0] for p in poly})
    out = []
    for a, b in zip(U, U[1:]):
        m = (a + b) / 2
        y = sorted(p[1] for p, q in zip(poly, poly[1:] + poly[:1]) if p[1] == q[1] and min(p[0], q[0]) < m < max(p[0], q[0]))
        out += [(a, b, c, d) for c, d in zip(y[::2], y[1::2])]
    return out


def height(shapes, u, v):
    best = 0.
    for a, b, c, d, z in shapes:
        if a <= u <= b and c <= v <= d:
            best = max(best, z)
    return best


def roofs():
    """Every piece of roof over this shop as (u0, u1, v0, v1, height above the floor)"""
    out = []
    for s in shell()['shapes']:
        if s['zone'] in ('paint2', 'link') and min(p[1] for p in s['poly']) < 333 and min(p[0] for p in s['poly']) < -135:
            p = s['plane']
            for a, b, c, d in cells([tuple(x) for x in s['poly']]):
                b = min(b, -135.)
                if b > a:
                    out.append((a, b, c, d, round(p[0] + p[1] * (a + b) / 2 + p[2] * (c + d) / 2 - GROUND, 2)))
    return out


def cut(rect, holes):
    """A rectangle without its holes, as rectangles"""
    a, b, c, d = rect
    H = [(max(a, h[0]), min(b, h[1]), max(c, h[2]), min(d, h[3])) for h in holes]
    H = [h for h in H if h[0] < h[1] and h[2] < h[3]]
    V = sorted({c, d} | {x for h in H for x in h[2:]})
    out = []
    for y0, y1 in zip(V, V[1:]):
        x = a
        for h in sorted(h for h in H if h[2] < y1 and h[3] > y0):
            if h[0] > x:
                out.append((x, h[0], y0, y1))
            x = max(x, h[1])
        if x < b:
            out.append((x, b, y0, y1))
    return out


def ibeam(s, m, axis, a, b, c, top, h=.40, w=.20, t=.02):
    """An I-beam from a to b along axis 0 or 1, middle at c, upper edge at top"""
    for lo, hi, z0, z1 in ((-w / 2, w / 2, top - t, top), (-w / 2, w / 2, top - h, top - h + t), (-t / 2, t / 2, top - h + t, top - t)):
        s.box(m, a, b, c + lo, c + hi, z0, z1) if axis == 0 else s.box(m, c + lo, c + hi, a, b, z0, z1)


def column(s, h, w=.40):
    """Wide-flange column on its base, with a yellow guard at the foot"""
    s.box('h_steel', -w / 2, w / 2, -w / 2, -w / 2 + .025, 0, h).box('h_steel', -w / 2, w / 2, w / 2 - .025, w / 2, 0, h).box('h_steel', -.0125, .0125, -w / 2 + .025, w / 2 - .025, 0, h)
    s.box('h_conc', -.38, .38, -.38, .38, 0, .06).box('h_line', -w / 2 - .01, w / 2 + .01, -w / 2 - .01, -w / 2, .1, 1.3).box('h_line', -w / 2 - .01, w / 2 + .01, w / 2, w / 2 + .01, .1, 1.3)


def truss(s, long, deep=1.45, n=8):
    """Roof truss along x, its top at z = 0"""
    for z in (-.12, -deep):
        for y in (-.09, .02):
            s.box('h_steel', 0, long, y, y + .07, z, z + .12)
    d = long / n
    for i in range(n):
        for a, b in (((i * d, -deep + .06), ((i + .5) * d, -.06)), (((i + .5) * d, -.06), ((i + 1) * d, -deep + .06))):
            q = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, nz = -(b[1] - a[1]) / q * .035, (b[0] - a[0]) / q * .035
            s.prism('h_steel', [(a[0] - nx, a[1] - nz), (b[0] - nx, b[1] - nz), (b[0] + nx, b[1] + nz), (a[0] + nx, a[1] + nz)][::1], -.035, .035)
    for x in (.05, long - .05):
        s.box('h_steel', x - .05, x + .05, -.05, .05, -deep, 0)


def joist(s, long, deep=.60, n=16):
    """Light roof joist along x"""
    s.box('h_steel', 0, long, -.05, .05, -.06, 0).box('h_steel', 0, long, -.04, .04, -deep, -deep + .05)
    d = long / n
    for i in range(n):
        for a, b in (((i * d, -deep + .03), ((i + .5) * d, -.03)), (((i + .5) * d, -.03), ((i + 1) * d, -deep + .03))):
            q = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, nz = -(b[1] - a[1]) / q * .012, (b[0] - a[0]) / q * .012
            s.prism('h_steel', [(a[0] - nx, a[1] - nz), (b[0] - nx, b[1] - nz), (b[0] + nx, b[1] + nz), (a[0] + nx, a[1] + nz)], -.012, .012)


def highbay(s):
    """Discharge lamp in its reflector"""
    from geo import cyl
    s.smooth('m_grey', cyl((0, 0, .30), (0, 0, .62), .11, n=20)).smooth('h_duct', cyl((0, 0, 0), (0, 0, .30), .28, .12, n=28)).smooth('l_tube', cyl((0, 0, -.012), (0, 0, -.002), .26, n=28)).box('m_dark', -.01, .01, -.01, .01, .62, 1.2)


def lifts(o):
    """Where bodies go up or down: (u, v, heading, lower floor, upper floor)"""
    R, out = o['way'].rows, []
    for a, b in zip(R, R[12:]):
        if a[1:3] == b[1:3] and abs(b[3] - a[3]) > 2 and not any(abs(a[1] - q[0]) < .1 and abs(a[2] - q[1]) < .1 for q in out):
            out.append((a[1], a[2], a[4] % 360, min(a[3], b[3]) - L.SEAT, max(a[3], b[3]) - L.SEAT))
    return out


def side(o, u, v):
    """Half the width of a lift between its masts: wide where the body turns on it"""
    R = [r for r in o['way'].rows if r[1] == u and r[2] == v]
    return 2.75 if max(r[4] for r in R) - min(r[4] for r in R) > 90 else 1.62


def booths():
    """Spray booths over their scrubbers: (name, u, v where the body comes in, length, heading, cross walls, zones with robots)"""
    B = L
    return [('primer', B.B2, 88., 56., -90, (5., 16., 26., 43.5, 55.)), ('base_a', B.B3, -74., 36., 90, (.05, 6., 17.2, 24.5, 35.9)), ('clear_a', B.B3, -8., 24., 90, (.05, 12., 23.9)), ('base_b', B.B4, -74., 36., 90, (.05, 6., 17.2, 24.5, 35.9)),
            ('clear_b', B.B4, -8., 23., 90, (.05, 12., 22.9)), ('base_c', B.B5, -74., 36., 90, (.05, 6., 17.2, 24.5, 35.9)), ('clear_c', B.B5, -8., 24., 90, (.05, 12., 23.9))]


def holes(o):
    """Openings in the upper floor"""
    H = [(u - side(o, u, v) - .23, u + side(o, u, v) + .23, v - 3.2, v + 3.2) for u, v, h, a, b in lifts(o) if b > 5]
    H.append((L.B6 - 7.4, L.B6 + 7.4, 107., 113.6))                                          # the hangers turn round here
    for n, u, v, long, h, cuts in booths():
        d = 1 if h > 0 else -1
        H.append((u - 2.62, u + 2.62, *sorted((v, v + d * long))))
    return H + [(u - .65, u + .65, v - 7., v) for u, v, h in STAIRS]


def raw(s, m, u0, u1, v0, v1, z0, z1):
    s.box(m, min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), z0, z1)


def build(K, o):
    """Everything that is building, in plant coordinates, as rows of the kit"""
    R = roofs()
    H = holes(o)
    up2 = [(u - .65, u + .65, v - 7., v) for u, v, h in UP2]
    way0 = [o['way'].pose(t) for t in range(0, int(o['way'].time), 6)]
    low = [(p[0], p[1]) for p in way0 if p[2] < 5]
    near = lambda u, v, d: any(abs(a - u) < d and abs(b - v) < d and math.hypot(a - u, b - v) < d for a, b in low)

    # ---- floor of the hall, with its joints left to the surface; walkways and lines painted on it
    def floor(s):
        for a, b, c, d, z in R:
            s.box('h_floor', a, b, c, d, -.30, 0.)
    K.shape('floor', floor)
    K.put('floor', 0, 0, 0, 0, 'floor')

    def paint(s):
        def path(u, v0, v1, w=1.3):
            s.box('h_path', u - w / 2, u + w / 2, v0, v1, .001, .0025)
            for x in (u - w / 2 - .1, u + w / 2):
                s.box('h_line', x, x + .1, v0, v1, .001, .003)

        def across(v, u0, u1, w=1.3):
            s.box('h_path', u0, u1, v - w / 2, v + w / 2, .0011, .0026)
            for y in (v - w / 2 - .1, v + w / 2):
                s.box('h_line', u0, u1, y, y + .1, .0011, .0031)
        for u, a, b in ((-292.4, -144, 241), (-264.6, -144, 230), (-239.2, -90, 230), (-219.4, -144, 107), (-225.6, 107, 230), (-199.8, -144, 107), (-193.2, 112, 230), (-173.2, -144, 330)):
            path(u, a, b)
        for v, a, b in ((-145.4, -300, -165), (109.4, -300, -165), (242., -300, -165)):
            across(v, a, b)
    K.shape('walkways', paint)
    K.put('walkways', 0, 0, 0, 0, 'floor')

    # ---- upper floors: slab, beams, edge
    def slabs(s):
        for d in DECKS:
            for a, b, c, e in cut(d, H):
                s.box('h_deck', a, b, c, e, DECK - .20, DECK)
        for a, b, c, e in cut((-281.3, -202.7, -92.3, 106.8), up2 + [(u - .8, u + .8, v - .8, v + .8) for u, v, r in stacks()]):
            s.box('h_deck', a, b, c, e, AIR - .20, AIR)
    K.shape('slabs', slabs)
    K.put('slabs', 0, 0, 0, 0, 'deck')

    def beams(s):
        for d in DECKS[:4]:
            n = round((d[3] - d[2]) / 4.9)
            for i in range(n + 1):
                v = d[2] + .1 + (d[3] - d[2] - .2) * i / n
                for a, b, *_ in cut((d[0], d[1], v - .1, v + .1), H):
                    ibeam(s, 'h_steel', 0, a, b, v, DECK - .20, .36, .18)
            for u in [x for x in LINES if d[0] - .5 <= x <= d[1] + .5] + ([d[0] + .1] if d[0] in (-176., -184.) else []):
                ibeam(s, 'h_steel', 1, d[2], d[3], min(max(u, d[0] + .15), d[1] - .15), DECK - .20, .60, .28, .025)
        n = 40
        for i in range(n + 1):
            v = -92.2 + 198.9 * i / n
            for a, b, *_ in cut((-281.3, -202.7, v - .1, v + .1), up2):
                ibeam(s, 'h_steel', 0, a, b, v, AIR - .20, .36, .18)
        for u, _, w0, w1 in [(x, 0, a[2], a[3]) for a in up2 for x in (a[0] - .11, a[1] + .11)]:      # the beams cut for a stair rest on two short ones along its opening
            p = 198.9 / n
            ibeam(s, 'h_steel', 1, -92.2 + p * math.floor((w0 + 92.2) / p), -92.2 + p * math.ceil((w1 + 92.2) / p), u, AIR - .20, .36, .18)
        for u in LINES[1:6]:
            ibeam(s, 'h_steel', 1, -92.3, 106.8, min(max(u, -281.1), -202.9), AIR - .20, .60, .28, .025)
    K.shape('beams', beams)
    K.put('beams', 0, 0, 0, 0, 'deck')

    # ---- columns on every crossing, up to the roof above it; shorter ones halfway where only the upper floor needs them
    boxes = [r for r in R]
    for i, u in enumerate(LINES):
        for j, v in enumerate(CROSS):
            x = min(max(u, -301.1), -163.8)
            z = height(boxes, min(max(x, -301.2), -163.7), min(max(v, -148.2), 332))
            if v > 245 and u < -184:
                continue
            if z and not near(x, v, 1.6):
                z = max(z, max(height(boxes, x + a, v + b) for a in (-1, 1) for b in (-1, 1)))
                n = K.shape(f'column_{z:.1f}', column, z - .15)
                K.put(n, x, min(max(v, -148.1), 332), 0, 0, 'columns')
            m = v + L.LONG / 2
            if any(d[0] - .5 <= x <= d[1] + .5 and d[2] < m < d[3] for d in DECKS[:4]) and not near(x, m, 2.4):
                K.put(K.shape('column_deck', column, DECK - .2, .30), x, m, 0, 0, 'columns')
    for u, v0, v1 in ((-175.9, -148., 100.), (-183.9, 250., 330.)):
        for k in range(26):
            v = v0 + k * 9.8
            if v < v1 and not near(u, v, 2.4):
                K.put(K.shape('column_deck', column, DECK - .2, .30), u, v, 0, 0, 'columns')

    # ---- roof: measured heights; trusses and joists under it
    def roof(s):
        for a, b, c, d, z in R:
            s.box('h_roof', a, b, c, d, z - .10, z)
        E = [(a, b, c, d, z) for a, b, c, d, z in R]
        for a, b, c, d, z in E:                                                              # a wall wherever the roof next door is lower, from there up; from the ground where there is none
            for axis, x, lo, hi, side in ((0, a, c, d, -1), (0, b, c, d, 1), (1, c, a, b, -1), (1, d, a, b, 1)):
                n = max(1, round((hi - lo) / 3.))
                run = None
                for i in range(n + 1):
                    if i < n:
                        m = lo + (hi - lo) * (i + .5) / n
                        q = height(E, x + side * .4, m) if axis == 0 else height(E, m, x + side * .4)
                    else:
                        q = None
                    if run and q != run[1]:
                        p0, p1 = lo + (hi - lo) * run[0] / n, lo + (hi - lo) * i / n
                        if run[1] < z - .3:
                            y0, y1 = sorted((x, x - side * .10))
                            z0 = max(0., run[1] - .1)
                            for f0, f1, m0 in ((z0, min(1.2, z - .1), 'h_conc'), (max(z0, 1.2), z - .1, 'h_wall')):
                                if f1 > f0 + .01:
                                    s.box(m0, y0, y1, p0, p1, f0, f1) if axis == 0 else s.box(m0, p0, p1, y0, y1, f0, f1)
                            k = max(1, round((z - z0) / 2.4))
                            for g in range(1, k):
                                h = z0 + (z - z0) * g / k
                                g0, g1 = sorted((x - side * .10, x - side * .22))
                                s.box('h_steel', g0, g1, p0, p1, h - .05, h + .05) if axis == 0 else s.box('h_steel', p0, p1, g0, g1, h - .05, h + .05)
                        run = None
                    if run is None and q is not None:
                        run = (i, q)
    K.shape('roof', roof)
    K.put('roof', 0, 0, 0, 0, 'roof')
    K.shape('truss', truss, L.BAY)
    K.shape('joist', joist, L.LONG)
    big = [r for r in R if (r[1] - r[0]) * (r[3] - r[2]) > 300]
    for i in range(7):
        for j in range(25):
            u, v = LINES[i], CROSS[j]
            z = height(big, u + L.BAY / 2, min(v, 330))
            if z and not (v > 245 and i < 6):
                K.put('truss', u, v, z - .12, 0, 'trusses')
                for k in range(8):
                    x = u + (k + .5) * L.BAY / 8
                    if v + L.LONG < 334 and height(big, x, v + 8) and abs(height(big, x, v + 8) - height(big, x, v + 1)) < .6 and abs(height(big, x, v + 18.5) - height(big, x, v + 1)) < .6:
                        K.put('joist', x, v, height(big, x, v + 8) - .12, 90, 'trusses')
    # ---- stairs, and railings around every hole that a person could walk into
    K.shape('stairs', lambda s: M.stairs(s, DECK, 1.1))
    K.shape('stairs2', lambda s: M.stairs(s, AIR - DECK, 1.1))
    for u, v, h in STAIRS:
        K.put('stairs', u, v, 0, h, 'stairs')
    for u, v, h in UP2:
        K.put('stairs2', u, v, DECK, h, 'stairs')

    def rails(s):
        for z, S in ((DECK, STAIRS), (AIR, UP2)):
            for u, v, h in S:
                for e in (-1, 1):
                    r = M.kit_shape()
                    M.railing(r, 0, 7., 0, 0)
                    s.add(r, (u + e * .70, v - 7., z), 90)
                r = M.kit_shape()
                M.railing(r, -.68, .68, 0, 0)
                s.add(r, (u, v - 7., z), 0)
        for a, b, c, z in ((-92.2, 106.9, -176., DECK), (-148.1, -92.2, -176., DECK)):
            r = M.kit_shape()
            M.railing(r, 0, b - a, 0, 0)
            s.add(r, (c, a, z), 90)
    K.shape('rails', rails)
    K.put('rails', 0, 0, 0, 0, 'stairs')


def stacks():
    """Exhaust stacks on the tall roof as measured: (u, v, height above the roof). Two that stand closer than 2 m to each other or on an edge are left to the roof"""
    out = []
    for u, v, h in shell()['fans']:
        if h > 3 and -281 < u < -203 and -92 < v < 106 and all(math.dist((u, v), q[:2]) > 2 for q in out):
            out.append((u, v, h))
    return out


def lamps():
    """Strip lights and high-bay lamps: [(shape, u, v, z)], and the light they give, one source for every bay: [(u, v, z, wide, long, lumens)]"""
    P, G = [], []
    rows = lambda a, b, n: [a + (b - a) * (i + .5) / n for i in range(n)]
    for i in range(7):
        a, b = LINES[i], LINES[i + 1]
        for j in range(20):
            c, d = CROSS[j], CROSS[j] + L.LONG
            m = (c + d) / 2
            deck = any(q[0] - 1 <= (a + b) / 2 <= q[1] + 1 and q[2] - 1 <= m <= q[3] + 1 for q in DECKS[:2]) or i == 6
            tall = 1 <= i <= 4 and -92 < m < 107
            if deck:
                for u in rows(a, b, 3):
                    for v in rows(c, d, 3):
                        P.append(('lamp', u, v, DECK - 1.35))
                G.append(((a + b) / 2, m, DECK - 1.45, L.BAY * .72, L.LONG * .72, 9 * 5600))
                z = AIR - 1.35 if tall else 8.55
                if i == 6:
                    z = 9.6
                for u in rows(a, b, 3):
                    for v in rows(c, d, 3):
                        P.append(('lamp', u, v, z))
                G.append(((a + b) / 2, m, z - .1, L.BAY * .72, L.LONG * .72, 9 * 5600))
                if tall:
                    for u in rows(a, b, 2):
                        for v in rows(c, d, 2):
                            P.append(('highbay', u, v, 17.4))
                    G.append(((a + b) / 2, m, 17.3, L.BAY * .6, L.LONG * .6, 4 * 14000))
            else:
                for u in rows(a, b, 2):
                    for v in rows(c, d, 3):
                        P.append(('highbay', u, v, 8.9))
                G.append(((a + b) / 2, m, 8.8, L.BAY * .7, L.LONG * .7, 6 * 22000))
    for v in rows(248., 332., 14):                                                            # the way out to Assembly 2, as bright as the bays
        for u in (-178.6, -173.7, -168.8):
            for z in (DECK - 1.35, 9.4):
                P.append(('lamp', u, v, z))
    return P, G

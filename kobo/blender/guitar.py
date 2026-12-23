"""Every part of the acoustic guitar as a separate true-scale CAD object, in the order it gets built."""
import numpy as np, math
from lib import *
from game.core import geometry as G

T_TOP, T_BACK, T_SIDE = 2.9, 2.6, 2.1
GAUGE = [.053, .042, .032, .024, .016, .012]      # inches, bass to treble (light set)
NUT_SPAN, SADDLE_SPAN, ACTION = 38.0, 54.0, 4.9
FB_T, FRET_H, FB_R = 6.4, 1.15, 406.0
NUT_W, FB_END_W = 44.5, 57.6
HEAD_ANGLE = 14.0
OUT = G.outline(360)
# The back leans: 86 mm deep at the neck, 105 mm at the tail
BACK_LOC, BACK_ROT = (0, 0, -G.DEPTH_NECK + T_BACK), (math.degrees(math.atan((G.DEPTH_TAIL - G.DEPTH_NECK) / G.LENGTH)), 0, 0)
STOCK = np.array([(-204, 14), (204, 14), (204, -509), (-204, -509)], float)


def depth(y):
    return G.DEPTH_NECK + (G.DEPTH_TAIL - G.DEPTH_NECK) * np.clip(-np.asarray(y) / G.LENGTH, 0, 1)


def fb_w(y):
    """Fretboard width at body coordinate y."""
    return np.interp(G.NUT_Y - np.asarray(y), [0, G.fret_y(14), G.fret_y(20) + 6], [NUT_W, 56.0, FB_END_W])


def arc(x, r=FB_R):
    return np.sqrt(r * r - np.asarray(x) ** 2) - r


def string_x(i, y):
    t = (G.NUT_Y - y) / G.SCALE
    return (i / 5 - .5) * (NUT_SPAN + (SADDLE_SPAN - NUT_SPAN) * t)


def string_z(i, y):
    t = (G.NUT_Y - y) / G.SCALE
    zn = FB_T + FRET_H + .45
    return zn + (ACTION - .45 + .9 * (1 - i / 5) - .3) * t + float(arc(string_x(i, y)))


def plates(top='sitka', back='rosewood'):
    hole = G.outline(4)  # placeholder shape, replaced below
    hole = circle(G.HOLE_R, 72, (0, G.HOLE_Y))
    # Bookmatched billets: two mirrored leaves, still thick from the saw
    for s, n in ((-1, 'L'), (1, 'R')):
        x0, x1 = sorted((0, s * 204))
        slab(f'billet_{n}', [(x0, 14), (x1, 14), (x1, -509), (x0, -509)][::1 if s < 0 else -1], -T_TOP, 1.6, f'wood:{top}', bevel=.6, mirror=True)
    slab('board', STOCK, -T_TOP, 0, f'wood:{top}', grid=22, mirror=True)
    slab('top', OUT, -T_TOP, 0, f'wood:{top}', holes=[hole], grid=11, mirror=True)
    slab('offcut', STOCK, -T_TOP, 0, f'wood:{top}', holes=[OUT], mirror=True)
    slab('hole_plug', hole, -T_TOP, 0, f'wood:{top}', mirror=True)
    slab('back', OUT, -T_BACK, 0, f'wood:{back}', grid=18, mirror=True)
    slab('back_strip', [(-3, 0), (3, 0), (3, -G.LENGTH), (-3, -G.LENGTH)], -.05, .15, 'wood:maple')
    r = []
    for a, b, m in ((55, 56.2, 'wood:ebony'), (56.2, 63.8, 'pearl'), (63.8, 65, 'wood:ebony')):
        r.append(slab('r', circle(b, 96, (0, G.HOLE_Y)), -.6, .06, m, holes=[circle(a, 96, (0, G.HOLE_Y))]))
    # Rosette tiles: a ring of overlapping seigaiha waves
    for k in range(36):
        a = 2 * math.pi * k / 36
        for q, m in ((3.4, 'wood:rosewood'), (2.2, 'pearl'), (1.1, 'wood:rosewood')):
            r.append(cyl('w', q, .06, (59.9 * math.cos(a), G.HOLE_Y + 59.9 * math.sin(a), .07 + (3.4 - q) * .012), m, 0, segs=20))
    join('rosette', r)


def brace_set(pattern):
    obs = []
    for k, (n, p0, p1, w, h, prof) in enumerate(G.braces(pattern)):
        p0, p1 = np.array(p0), np.array(p1)
        L = np.linalg.norm(p1 - p0)
        t = np.linspace(0, 1, 41)
        d = (p1 - p0) / L
        nrm = np.array([-d[1], d[0]])
        crown = [(-.5, 0), (-.5, .62), (-.34, .88), (0, 1), (.34, .88), (.5, .62), (.5, 0)]
        square = [(-.5, 0), (-.5, .62), (-.5, 1), (0, 1), (.5, 1), (.5, .62), (.5, 0)]
        def pts(carve, sec):
            H = G.brace_height(h, prof, t, carve)
            return np.array([[*(p0 + d * L * a + nrm * w * u), -T_TOP - v * hh] for a, hh in zip(t, H) for u, v in sec])
        m = len(crown)
        V = pts(0, square)
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in V]
        for i in range(40):
            for j in range(m):
                bm.faces.new([vs[i * m + j], vs[i * m + (j + 1) % m], vs[(i + 1) * m + (j + 1) % m], vs[(i + 1) * m + j]])
        bm.faces.new(vs[:m]); bm.faces.new(vs[-m:][::-1])
        o = finish(f'brace_{pattern}_{k}', bm, 'wood:sitka', 50, uv='x' if abs(d[0]) > abs(d[1]) else 'y')
        o.shape_key_add(name='square')
        kb = o.shape_key_add(name='carved')
        kb.value = 0
        kb.data.foreach_set('co', (pts(1, crown) * MM).ravel())
        c = (*((p0 + p1) / 2), -T_TOP)
        off = Vector(c) * MM
        for key in o.data.shape_keys.key_blocks:
            for v in key.data:
                v.co -= off
        for v in o.data.vertices:
            v.co -= off
        o.location = off
        o['brace'] = n
        obs.append(o)
    return obs


def side_curve(bend, n=121):
    """Centreline of one side: bent round the mould up to fraction `bend`, still straight after it."""
    h = G.outline(720)[:361]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    P = np.c_[np.interp(t, s, h[:, 0]), np.interp(t, s, h[:, 1])]
    c = bend * s[-1]
    q = np.array([np.interp(c, s, h[:, 0]), np.interp(c, s, h[:, 1])])
    e = min(c + 1, s[-1]); f = max(c - 1, 0)
    d = np.array([np.interp(e, s, h[:, 0]) - np.interp(f, s, h[:, 0]), np.interp(e, s, h[:, 1]) - np.interp(f, s, h[:, 1])])
    d /= np.linalg.norm(d)
    k = t > c
    P[k] = q + d * (t[k] - c)[:, None]
    return P


def sides(wood='rosewood', steps=16):
    for sgn, name in ((1, 'side_R'), (-1, 'side_L')):
        n = 121
        def verts(b):
            P = side_curve(b, n)
            tg = np.gradient(P, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]
            N = np.c_[tg[:, 1], -tg[:, 0]]             # inward
            d = depth(side_curve(1, n)[:, 1])          # height follows where it will sit on the body
            I = P + N * T_SIDE * -1
            out = []
            for (x, y), (xi, yi), h in zip(P, I, d):
                out += [(x * sgn, y, -T_TOP), (x * sgn, y, -h), (xi * sgn, yi, -h), (xi * sgn, yi, -T_TOP)]
            return np.array(out)
        V = verts(0)
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in V]
        for i in range(n - 1):
            for j in range(4):
                f = [vs[i * 4 + j], vs[i * 4 + (j + 1) % 4], vs[(i + 1) * 4 + (j + 1) % 4], vs[(i + 1) * 4 + j]]
                bm.faces.new(f)
        bm.faces.new(vs[:4]); bm.faces.new(vs[-4:][::-1])
        o = finish(name, bm, f'wood:{wood}', 60, uv=None)
        s = np.linspace(0, 1, n) * 760                   # wood grain follows the strip round the bends
        me = o.data
        lay = me.uv_layers.new(name='grain')
        for l in me.loops:
            i, j = divmod(l.vertex_index, 4)
            lay.data[l.index].uv = ((V[l.vertex_index][2] + (3 if j > 1 else 0)) / 256, s[i] / 512)
        o.shape_key_add(name='flat')
        for k in range(1, steps + 1):
            kb = o.shape_key_add(name=f'b{k:02d}')
            kb.value = 0
            kb.data.foreach_set('co', (verts(k / steps) * MM).ravel())


def box_parts(back='rosewood'):
    slab('neck_block', [(-34, -T_SIDE - .5), (34, -T_SIDE - .5), (34, -42), (-34, -42)], -G.DEPTH_NECK + T_BACK, -T_TOP, 'wood:mahogany', bevel=1.5, uv='x')
    slab('tail_block', [(-38, -G.LENGTH + 22), (38, -G.LENGTH + 22), (38, -G.LENGTH + T_SIDE + .6), (-38, -G.LENGTH + T_SIDE + .6)], -G.DEPTH_TAIL + T_BACK, -T_TOP, 'wood:mahogany', bevel=1.5, uv='x')
    inn = offset(OUT, T_SIDE)
    for name, top in (('lining_top', True), ('lining_back', False)):
        obs = []
        c = G.outline(300)
        a, b = offset(c, T_SIDE), offset(c, T_SIDE + 6)
        bm = bmesh.new()
        for i in range(300):                              # kerfed lining: a row of small blocks on a bendable web
            j = (i + 1) % 300
            if abs(c[i, 0]) < 38 and (c[i, 1] > -20 or c[i, 1] < -G.LENGTH + 20):
                continue
            p, q, r, s = a[i], a[i] + (a[j] - a[i]) * .82, b[i] + (b[j] - b[i]) * .82, b[i]
            y = c[i, 1]
            z0 = -T_TOP if top else -depth(y) + T_BACK
            k = -1 if top else 1
            v = [bm.verts.new((*e, z0 + k * h)) for e, h in ((p, 0), (q, 0), (r, 0), (s, 0), (p, 15), (q, 15), (r, 5), (s, 5))]
            for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
                bm.faces.new([v[x] for x in f])
        finish(name, bm, 'wood:mahogany', None, uv='z')
    slab('bridge_plate', [(-62, G.SADDLE_Y + 14), (62, G.SADDLE_Y + 14), (78, G.SADDLE_Y - 24), (-78, G.SADDLE_Y - 24)], -T_TOP - 2.4, -T_TOP, 'wood:maple', bevel=.6, uv='x')
    for k, y in enumerate((-62, -170, -300, -410)):
        w = G.half_width(y) - 9
        t = np.linspace(-1, 1, 33)
        hh = 13 * (np.clip((1 - np.abs(t)) / .2, 0, 1) ** .8 * .84 + .16)
        V = [(x * w, y + s * 4, 0 if e == 0 else h) for x, h in zip(t, hh) for s, e in ((-1, 0), (-1, .8), (0, 1), (1, .8), (1, 0))]
        V = [(a, b, 0 if c == 0 else c * (1 if i % 5 == 2 else .8)) for i, (a, b, c) in enumerate(V)]
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
        for i in range(32):
            for j in range(5):
                bm.faces.new([vs[i * 5 + j], vs[i * 5 + (j + 1) % 5], vs[i * 5 + 5 + (j + 1) % 5], vs[i * 5 + 5 + j]])
        bm.faces.new(vs[:5]); bm.faces.new(vs[-5:][::-1])
        finish(f'back_brace_{k}', bm, 'wood:mahogany', 50, uv='x')
    for name, back_edge in (('binding_top', False), ('binding_back', True)):
        c = G.outline(360)
        z = np.zeros(360) if not back_edge else -depth(c[:, 1])
        s = 1 if back_edge else -1
        prof = [(-2.0, 0), (.12, 0), (.12, 6), (-2.0, 6)]
        parts = []
        for pr, m in ((prof, 'wood:maple'), ([(-3.1, -.02), (-2.0, -.02), (-2.0, 1.2), (-3.1, 1.2)], 'wood:ebony')):
            bm = bmesh.new()
            rows = []
            for u, v in pr:
                q = offset(c, -u)
                rows.append([bm.verts.new((x, y, zz + s * v + (-.03 * s))) for (x, y), zz in zip(q, z)])
            for a in range(4):
                for i in range(360):
                    bm.faces.new((rows[a][i], rows[a][(i + 1) % 360], rows[(a + 1) % 4][(i + 1) % 360], rows[(a + 1) % 4][i]))
            parts.append(finish('b', bm, m, 50))
        join(name, parts)


def _loft(name, sections, material, uv='y'):
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in s] for s in sections]
    m = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1])
    return finish(name, bm, material, 50, uv)


HEAD = np.array([(-23, 0), (-29, 16), (-34, 40), (-36.5, 90), (-38.5, 140), (-39, 160), (-36, 172), (-27, 179.5), (-14, 184), (0, 187), (14, 188.5), (27, 187.5), (36, 182),
                 (40.5, 170), (39.5, 140), (36.5, 90), (34, 40), (29, 16), (23, 0)], float)


def head_xf(ob):
    ob.data.transform(Matrix.Translation(Vector((0, G.NUT_Y + 4.5, 0)) * MM) @ Matrix.Rotation(-math.radians(HEAD_ANGLE), 4, 'X'))
    return ob


def head_pt(x, y, z):
    a = -math.radians(HEAD_ANGLE)
    return (x, G.NUT_Y + 4.5 + y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a))


TUNERS = [(-1, 44), (-1, 86), (-1, 128), (1, 128), (1, 86), (1, 44)]     # string order: each E takes the post nearest the nut


def neck(wood='mahogany', fb='ebony'):
    a = np.linspace(0, math.pi, 25)
    secs = []
    ys = np.r_[np.linspace(G.NUT_Y + 40, G.NUT_Y, 10), np.linspace(G.NUT_Y - 12, 70, 20), np.linspace(62, .2, 22)]
    for y in ys:
        w = float(fb_w(min(y, G.NUT_Y)))
        d = 14.5 + (np.interp(G.NUT_Y - y, [0, G.fret_y(10)], [14.6, 17.0]) - 14.5)
        z0 = 0.
        c = 1.9
        if y > G.NUT_Y:                                  # run out into the back of the head
            t = (y - G.NUT_Y) / 40
            z0 = -math.tan(math.radians(HEAD_ANGLE)) * max(0, y - G.NUT_Y - 4.5) - 2 * t
            w = NUT_W + 14 * t * t
            d = 14.6 - 2.2 * t
        taper = 0
        if y < 62:                                       # heel
            t = 1 - y / 62
            q = 1 - math.sqrt(max(0, 1 - t ** 2.6))
            d = d + (G.DEPTH_NECK - 1 - d) * q
            taper = .5 * q
            c = 1.9 + .9 * q
        x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / c)
        z = np.sin(a) ** (2 / c)
        secs.append(np.c_[w / 2 * x * (1 - taper * z), np.full(25, y), z0 - d * z])
    shaft = _loft('shaft', secs, f'wood:{wood}:satin')
    poly = _head_poly()
    hs = head_xf(slab('head', poly, -14.5, -1.6, f'wood:{wood}:satin', bevel=.8))
    fp = head_xf(slab('headplate', poly, -1.6, .2, f'wood:{fb}', bevel=.5))
    mark = [head_xf(cyl('m', r, .1, (0, 158, .24 + k * .01), m, 0, segs=64)) for k, (r, m) in enumerate(((13, 'pearl'), (12, 'wood:ebony'), (8.6, 'pearl'), (7.6, 'wood:ebony'), (4.4, 'pearl'), (3.4, 'wood:ebony')))]
    cap = slab('heelcap', [(-14.2, .3), (14.2, .3), (13, 7), (8, 13), (0, 15.5), (-8, 13), (-13, 7)], -G.DEPTH_NECK - .6, -G.DEPTH_NECK + 1.2, f'wood:{fb}', bevel=.4)
    ten = box('tenon', (19, 26, 58), (0, -12, -38), f'wood:{wood}', .5, uv='y')
    join('neck', [shaft, hs, fp, *mark, cap, ten])
    box('truss_rod', (5.6, 420, 9.5), (0, G.NUT_Y - 214, -5.4), 'steel_dark', 1)
    # Fretboard, radiused, with real slots at each fret
    n = 17
    y0, y1 = G.NUT_Y, G.NUT_Y - G.fret_y(20) - 7
    fy = [G.NUT_Y - G.fret_y(k) for k in range(1, 21)]
    ys, dz = [y0], [0]
    for y in fy:
        ys += [y + .3, y + .29, y - .29, y - .3]; dz += [0, 1.8, 1.8, 0]
    ys.append(y1); dz.append(0)
    secs = []
    for y, s in zip(ys, dz):
        w = float(fb_w(y))
        x = np.linspace(-w / 2, w / 2, n)
        top = FB_T + arc(x) - s
        secs.append(np.r_[np.c_[x, np.full(n, y), top], [(w / 2, y, .02), (-w / 2, y, .02)]])
    board = _loft('fretboard', secs, f'wood:{fb}')
    dots = []
    for k, xs in ((3, (0,)), (5, (0,)), (7, (0,)), (9, (0,)), (12, (-13, 13)), (15, (0,)), (17, (0,)), (19, (0,))):
        y = (fy[k - 2] + fy[k - 1]) / 2
        for x in xs:
            dots.append(cyl('d', 3, .5, (x, y, FB_T + float(arc(x)) - .2), 'pearl', .05, segs=32))
        dots.append(cyl('d', 1.1, .4, (-float(fb_w(y)) / 2 - .02, y, FB_T * .62), 'pearl', 0, rot=(0, 90, 0), segs=16))
    join('fretboard', [board, *dots])
    prof = [(-1.25, 0), (-1.15, .45), (-.72, .95), (0, FRET_H), (.72, .95), (1.15, .45), (1.25, 0), (.27, 0), (.27, -1.6), (-.27, -1.6), (-.27, 0)]
    for k, y in enumerate(fy, 1):
        w = float(fb_w(y)) - .4
        x = np.linspace(-w / 2, w / 2, 15)
        sq = np.ones(15); sq[[0, -1]] = .55
        secs = [np.array([(xx, y + u, FB_T + float(arc(xx)) + v * s) for u, v in prof]) for xx, s in zip(x, sq)]
        set_origin(_loft(f'fret_{k:02d}', secs, 'nickel', uv=None), (0, y, FB_T))
    x = np.linspace(-NUT_W / 2, NUT_W / 2, 13)
    secs = [np.array([(xx, G.NUT_Y, 0.1), (xx, G.NUT_Y, FB_T + 2.0 + float(arc(xx))), (xx, G.NUT_Y + 2.6, FB_T + 1.9 + float(arc(xx))), (xx, G.NUT_Y + 4.6, FB_T + .6), (xx, G.NUT_Y + 4.6, .1)]) for xx in x]
    _loft('nut', secs, 'bone', uv=None)
    for i, (s, y) in enumerate(TUNERS):
        hw = float(np.interp(y, HEAD[14:, 1][::-1], HEAD[14:, 0][::-1]))
        px = s * (hw - 14)
        z = -14.5 - 6
        parts = [cyl('p', 3, 24, (px, y, -4), 'nickel', .5), lathe('w', [(0, 0), (6.4, 0), (6.2, 1), (3.6, 2.2), (0, 2.2)], (px, y, .2), 'nickel'),
                 box('h', (17, 14.5, 10), (px, y, z), 'nickel', 3, seg=4), cyl('s', 2, 22, (px + s * 15, y, z), 'nickel', .2, rot=(0, 90, 0))]
        for p in parts:
            head_xf(p)
        b = head_xf(slab('b', _bean(), -3.4, 3.4, 'nickel', bevel=2.2, loc=(px + s * 28, y, z), rot=(90, 0, 0), smooth=70))
        o = join(f'tuner_{i + 1}', parts + [b])
        c = head_pt(px, y, 0)
        set_origin(o, c)


def _bean():
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    return np.c_[(7.4 + .8 * np.cos(2 * a)) * np.cos(a), (9.2 + .5 * np.cos(2 * a)) * np.sin(a)]


def _head_poly():
    P = HEAD
    top = P[4:15]
    m = 8
    out = [P[0], P[1], P[2], P[3]]
    ext = np.vstack([2 * top[0] - top[1], top, 2 * top[-1] - top[-2]])
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for t in np.linspace(0, 1, m, endpoint=False):
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out += [P[14], P[15], P[16], P[17], P[18]]
    return np.array(out)[::-1]


def compensation(i):
    return [4.6, 3.9, 3.1, 1.9, 2.6, 1.5][i]               # starting setback in mm; the setup stage computes its own


def bridge(fb='ebony'):
    sy = G.SADDLE_Y
    x = np.linspace(-1, 1, 41)
    front = np.c_[x * 76, np.full(41, sy + 15.)]
    belly = np.c_[x[::-1] * 76, sy - 15 - 9 * np.exp(-(x[::-1] / .42) ** 2) - 0]
    poly = np.vstack([front, belly])[::-1]
    def wing(px, py):
        return -5.2 * np.clip((abs(px) - 42) / 26, 0, 1) ** 1.3
    b = slab('bridge', poly, 0, 9.0, f'wood:{fb}', grid=5, bevel=1.2, ztop=wing, uv='x', holes=[circle(3.1, 14, (string_x(i, sy), sy - 13.5)) for i in range(6)])
    set_origin(b, (0, sy, 0))
    s = []
    xs = np.linspace(-37, 37, 25)
    for xx in xs:
        i = np.clip(xx / (SADDLE_SPAN / 5) + 2.5, 0, 5)
        c = np.interp(i, range(6), [compensation(k) for k in range(6)])
        zt = np.interp(i, range(6), [string_z(k, sy) for k in range(6)])
        zt = zt - .25
        s.append(np.array([(xx, sy - c + 1.6, 6), (xx, sy - c + 1.6, zt - .8), (xx, sy - c + .1, zt), (xx, sy - c - .6, zt - .2), (xx, sy - c - 1.6, zt - 1.4), (xx, sy - c - 1.6, 6)]))
    set_origin(_loft('saddle', s, 'bone', uv=None), (0, sy, 9))
    for i in range(6):
        p = [(0, -16), (1.9, -16), (2.5, 0), (2.9, 1), (4.1, 1.6), (4.2, 2.8), (3, 4.2), (0, 4.8)]
        o = join(f'pin_{i + 1}', [lathe('p', p, (string_x(i, sy), sy - 13.5, 9), 'bone', segs=24), cyl('d', 1.1, .3, (string_x(i, sy), sy - 13.5, 13.8), 'pearl', 0, segs=16)])
        set_origin(o, (string_x(i, sy), sy - 13.5, 9))
    lathe('end_pin', [(0, 0), (5, 0), (4, 3), (3.4, 9), (6.8, 13), (6.6, 15), (0, 16)], (0, -G.LENGTH, -50), 'wood:ebony', rot=(90, 0, 0))


def strings():
    for i, g in enumerate(GAUGE):
        r = g * 25.4 / 2
        s, ty = TUNERS[i]
        hw = float(np.interp(ty, HEAD[14:, 1][::-1], HEAD[14:, 0][::-1]))
        px = s * (hw - 14)
        sy = G.SADDLE_Y - compensation(i)
        wrap = [head_pt(px + 3.4 * math.cos(a) * -s, ty - 3.4 * math.sin(a), 7.4 - .55 * a / math.pi) for a in np.linspace(math.pi * 3.4, 0, 40)]
        play = [(string_x(i, y), y, string_z(i, y) + r) for y in np.linspace(G.NUT_Y, sy, 60)]
        play[0] = (string_x(i, G.NUT_Y), G.NUT_Y + .6, FB_T + FRET_H + .45 + r + float(arc(string_x(i, G.NUT_Y))))
        tail = [(string_x(i, sy), sy - 3.5, play[-1][2] - 2.6), (string_x(i, sy), G.SADDLE_Y - 11.5, 9.6), (string_x(i, sy), G.SADDLE_Y - 12.6, 5), (string_x(i, sy), G.SADDLE_Y - 12.6, -6)]
        path = np.array(wrap + play + tail)
        o = sweep(f'string_{i + 1}', path, r, 'bronze' if i < 4 else 'steel', segs=8)
        o.shape_key_add(name='rest')
        k = o.shape_key_add(name='vib')
        k.value = 0
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        y = co[:, 1] / MM
        m = (y < G.NUT_Y) & (y > sy)
        co[m, 0] += np.sin(np.pi * (G.NUT_Y - y[m]) / (G.NUT_Y - sy)) * 2.2 * MM
        k.data.foreach_set('co', co.ravel())


def assemble():
    """Finished positions, used for portraits and checks."""
    for o in bpy.data.objects:
        if o.name.startswith('side_'): o.data.shape_keys.key_blocks['b16'].value = 1
        if o.name.startswith('brace_'): o.data.shape_keys.key_blocks['carved'].value = 1
        if o.name in ('back', 'back_strip') or o.name.startswith('back_brace'):
            move(o, BACK_LOC, BACK_ROT)


def build(top='sitka', back='rosewood', neck_wood='mahogany', fb='ebony', patterns=('ladder', 'x', 'fan')):
    collection('Guitar')
    plates(top, back)
    for p in patterns:
        brace_set(p)
    sides(back)
    box_parts(back)
    neck(neck_wood, fb)
    bridge(fb)
    strings()

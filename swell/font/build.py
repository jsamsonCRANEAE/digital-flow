"""Draws the Skywater typeface and builds it as a variable font.

    pip install fonttools brotli
    python build.py            # writes Skywater.ttf and Skywater.woff2 here, and the font into ../index.html

Every crossbar, waist and joint sits on one horizon that runs through capitals, small letters and
figures alike. The part of a letter above it (melody) and the part below it (rhythm) each have their
own weight axis, and no letter changes width, so text can move with sound without moving the page.

Letters are described as pen paths and the pen's width depends on height. Each stroke is its own
contour; variable fonts allow contours to overlap.
"""
import base64
import os
import re
import unicodedata
from math import hypot
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from fontTools import varLib
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

HERE = os.path.dirname(os.path.abspath(__file__))
CAP, XH, HZ, ASC, DESC = 700, 540, 322, 745, -210
THIN, BOOK, HEAVY = 40, 86, 158          # stem widths; the axes run 0 to 100 with BOOK at 30
FADE = 200                               # how far above and below the horizon one weight becomes the other
K = .63                                  # curve tension: .55 is a circle, 1 a box


def bar(w):
    """Horizontal strokes are a little thinner than stems, and gain less, so counters stay open."""
    return 38 + (w - THIN) * (74 - 38) / (BOOK - THIN) if w < BOOK else 74 + (w - BOOK) * (112 - 74) / (HEAVY - BOOK)


class Pen:
    """One master: the weight above the horizon and the weight below it."""

    def __init__(self, up, down):
        self.up, self.down, self.strokes = up, down, []
        self.f = 1                                   # small parts such as accents use lighter strokes: set below 1
        self.t, self.b, self.m = bar(up), bar(down), (bar(up) + bar(down)) / 2
        self.dx = ((up + down) / 2 - BOOK) * .24     # stems move inwards as they gain weight

    def mix(self, y):
        u = min(1, max(0, (y - HZ + FADE) / (2 * FADE)))
        return u * u * (3 - 2 * u)

    def stem(self, y):
        k = self.mix(y)
        return (self.down + (self.up - self.down) * k) * self.f

    def width(self, y, tx, ty):
        k = self.mix(y)
        return self.stem(y) * ty * ty + (self.b + (self.t - self.b) * k) * self.f * tx * tx

    # heights at which a horizontal stroke's outer edge meets a line
    def top(self, y, over=0):
        return y - self.t / 2 + over

    def bot(self, y=0, over=0):
        return y + self.b / 2 - over

    def L(self, x):
        return x + self.dx

    def R(self, x):
        return x - self.dx

    def path(self, *cmds, closed=False, thin=(1, 1)):
        """('M',x,y) ('L',x,y) ('H',x,y): quarter curve that leaves level; ('V',x,y): one that leaves upright; ('C',...)."""
        segs, x, y = [], *cmds[0][1:]
        for c in cmds[1:]:
            X, Y = c[-2:]
            if c[0] == 'L':
                segs.append(('L', (x, y), (X, Y)))
            elif c[0] == 'H':
                segs.append(('C', (x, y), (x + (X - x) * K, y), (X, Y - (Y - y) * K), (X, Y)))
            elif c[0] == 'V':
                segs.append(('C', (x, y), (x, y + (Y - y) * K), (X - (X - x) * K, Y), (X, Y)))
            else:
                segs.append(('C', (x, y), c[1:3], c[3:5], (X, Y)))
            x, y = X, Y
        self.strokes.append((self.f, ('pen', segs, closed, thin)))

    def v(self, x, y0, y1):
        self.path(('M', x, y0), ('L', x, y1))

    def h(self, x0, x1, y):
        self.strokes.append((self.f, ('bar', x0, x1, y)))

    def d(self, x0, y0, x1, y1, a0='c', a1='c', k=.92):
        """A diagonal whose ends are cut level. An end can sit centred, or flush with a stem's left or right edge."""
        self.strokes.append((self.f, ('diag', x0, y0, x1, y1, a0, a1, k)))

    def box(self, x, y0, y1, w):
        self.strokes.append((self.f, ('box', x, y0, y1, w)))

    # ---- turning strokes into outlines: lists of (x, y, on-curve)
    def contours(self):
        for self.f, s in self.strokes:
            if s[0] == 'bar':
                _, x0, x1, y = s
                h = self.width(y, 1, 0) / 2
                yield [(x0, y - h, 1), (x0, y + h, 1), (x1, y + h, 1), (x1, y - h, 1)]
            elif s[0] == 'box':
                _, x, y0, y1, w = s
                yield [(x - w / 2, y0, 1), (x - w / 2, y1, 1), (x + w / 2, y1, 1), (x + w / 2, y0, 1)]
            elif s[0] == 'diag':
                yield self.diagonal(*s[1:])
            else:
                yield from self.ribbon(*s[1:])

    def diagonal(self, x0, y0, x1, y1, a0, a1, k):
        if y1 < y0:                                    # always drawn upwards, so every outline winds the same way
            x0, y0, x1, y1, a0, a1 = x1, y1, x0, y0, a1, a0
        X0, X1 = x0, x1
        for _ in range(4):
            sin = abs(y1 - y0) / hypot(X1 - X0, y1 - y0)
            shift = lambda y, a: {'c': 0, 'l': 1, 'r': -1}[a] * (self.stem(y) * k / sin - self.stem(y)) / 2
            X0, X1 = x0 + shift(y0, a0), x1 + shift(y1, a1)
        sides = []
        for side in (-1, 1):
            def edge(t):
                y = y0 + (y1 - y0) * t
                return X0 + (X1 - X0) * t + side * self.stem(y) * k / sin / 2, y
            sides.append([])
            trace(edge, steps(y0, y1), sides[-1])
        return sides[0] + sides[1][::-1]

    def ribbon(self, segs, closed, thin):
        size = [6 if q[0] == 'L' else 5 for q in segs]
        n, i, sides = sum(size), 0, ([], [])
        for s, N in zip(segs, size):
            if s[0] == 'L':
                (x0, y0), (x1, y1) = s[1:]
                run, ts = hypot(x1 - x0, y1 - y0) or 1, steps(y0, y1)
                at = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
                tan = lambda t: ((x1 - x0) / run, (y1 - y0) / run)
            else:
                p, ts = s[1:], [k / 6 for k in range(7)]

                def at(t):
                    u = 1 - t
                    return tuple(u ** 3 * p[0][j] + 3 * u * u * t * p[1][j] + 3 * u * t * t * p[2][j] + t ** 3 * p[3][j] for j in (0, 1))

                def tan(t):
                    u = 1 - t
                    a, b = (3 * u * u * (p[1][j] - p[0][j]) + 6 * u * t * (p[2][j] - p[1][j]) + 3 * t * t * (p[3][j] - p[2][j]) for j in (0, 1))
                    q = hypot(a, b) or 1
                    return a / q, b / q

            for k, side in enumerate((1, -1)):
                def edge(t):
                    (x, y), (a, b) = at(t), tan(t)
                    g, w = (i + t * N) / n, self.width(y, a, b)
                    for e, f in ((g, thin[0]), (1 - g, thin[1])):
                        if f < 1 and e < .3:
                            z = e / .3
                            w *= f + (1 - f) * z * z * (3 - 2 * z)
                    return x - b * w / 2 * side, y + a * w / 2 * side
                trace(edge, ts, sides[k])
            i += N
        a, b = sides
        if closed:
            yield a[:-1]
            yield b[:-1][::-1]
        else:
            yield a + b[::-1]


def steps(y0, y1):
    """Where to sample a straight stroke: closely across the horizon, where its width changes."""
    if abs(y1 - y0) < 1:
        return [0, 1]
    return sorted([0, 1] + [min(1, max(0, (HZ + FADE * k / 4 - y0) / (y1 - y0))) for k in range(-4, 5)])


def trace(edge, ts, out):
    """Follow one edge of a stroke with quadratic curves whose handles sit where neighbouring tangents meet."""
    for ta, tb in zip(ts, ts[1:]):
        A, C = edge(ta), edge(tb)
        q = mid = ((A[0] + C[0]) / 2, (A[1] + C[1]) / 2)
        if tb - ta > 1e-3:
            A2, C2 = edge(ta + 1e-4), edge(tb - 1e-4)
            ua, ub, va, vb = A2[0] - A[0], A2[1] - A[1], C[0] - C2[0], C[1] - C2[1]
            det = ua * vb - ub * va
            if abs(det) > 1e-4 * hypot(ua, ub) * hypot(va, vb):
                k = ((C[0] - A[0]) * vb - (C[1] - A[1]) * va) / det
                c = (A[0] + ua * k, A[1] + ub * k)
                if hypot(c[0] - mid[0], c[1] - mid[1]) < .6 * hypot(C[0] - A[0], C[1] - A[1]):
                    q = c
        out += [(*A, 1)] if not out else []
        out += [(*q, 0), (*C, 1)]


# ---------------------------------------------------------------- the letters
G = {}


def glyph(ch, adv):
    def add(f):
        G[ch] = (adv, f)
        return f
    return add


def oval(p, l, r, y0, y1, over=8):
    c, m, t, b = (l + r) / 2, (y0 + y1) / 2, p.top(y1, over), p.bot(y0, over)
    p.path(('M', c, t), ('H', p.R(r), m), ('V', c, b), ('H', p.L(l), m), ('V', c, t), closed=True)


def bowl(p, x, r, y0, y1, side=1, join=.62):
    """The round part of b d p q: springs thin from the stem at x."""
    X, R = (p.L(x), p.R(r)) if side > 0 else (p.R(x), p.L(r))
    c, m, t, b, h = (x + r) / 2 + 6 * side, (y0 + y1) / 2, p.top(y1, 8), p.bot(y0, 8), y1 - y0
    p.path(('M', X, y1 - h * .36), ('V', c, t), ('H', R, m), ('V', c, b), ('H', X, y0 + h * .36), thin=(join, join))


def arch(p, x, r, down=0, join=.6):
    X, R, c = p.L(x), p.R(r), (x + r) / 2 + 10
    p.path(('M', X, XH - 200), ('V', c, p.top(XH, 8)), ('H', R, XH - 215), ('L', R, down), thin=(join, 1))


@glyph('A', 680)
def _(p):
    p.d(66, 0, 340, CAP); p.d(614, 0, 340, CAP); p.h(190, 490, HZ - 62)


@glyph('B', 624)
def _(p):
    x = p.L(104); p.v(x, 0, CAP)
    p.path(('M', x, p.top(CAP)), ('L', 330, p.top(CAP)), ('H', p.R(510), (CAP + HZ) / 2), ('V', 330, HZ), ('L', x, HZ))
    p.path(('M', x, HZ), ('L', 345, HZ), ('H', p.R(542), HZ / 2), ('V', 345, p.bot()), ('L', x, p.bot()))


def cee(p, l, r, h, y1, y2, over=8):
    c, L = (l + r) / 2 + 8, p.L(l)
    p.path(('M', p.R(r), y1), ('V', c, p.top(h, over)), ('H', L, h / 2), ('V', c, p.bot(0, over)), ('H', p.R(r), y2))


@glyph('C', 676)
def _(p): cee(p, 84, 604, CAP, CAP - 208, 208)


@glyph('D', 716)
def _(p):
    x = p.L(104); p.v(x, 0, CAP)
    p.path(('M', x, p.top(CAP)), ('L', 340, p.top(CAP)), ('H', p.R(632), CAP / 2), ('V', 340, p.bot()), ('L', x, p.bot()))


@glyph('E', 578)
def _(p): x = p.L(104); p.v(x, 0, CAP); p.h(x, 524, p.top(CAP)); p.h(x, 484, HZ); p.h(x, 524, p.bot())


@glyph('F', 548)
def _(p): x = p.L(104); p.v(x, 0, CAP); p.h(x, 512, p.top(CAP)); p.h(x, 470, HZ)


@glyph('G', 722)
def _(p):
    r, c, L = p.R(622), 356, p.L(84)
    p.path(('M', r, CAP - 208), ('V', c, p.top(CAP, 8)), ('H', L, CAP / 2), ('V', c, p.bot(0, 8)), ('H', r, 215), ('L', r, HZ + p.m / 2))
    p.h(392, r, HZ)


@glyph('H', 706)
def _(p): p.v(p.L(104), 0, CAP); p.v(p.R(602), 0, CAP); p.h(p.L(104), p.R(602), HZ)


@glyph('I', 224)
def _(p): p.v(112, 0, CAP)


@glyph('J', 548)
def _(p): r = p.R(444); p.path(('M', r, CAP), ('L', r, 215), ('V', 260, p.bot(0, 8)), ('H', p.L(72), 205))


@glyph('K', 632)
def _(p): p.v(p.L(104), 0, CAP); p.d(p.L(104), HZ - 78, 552, CAP, 'l'); p.d(570, 0, 262, HZ + 60)


@glyph('L', 530)
def _(p): x = p.L(104); p.v(x, 0, CAP); p.h(x, 496, p.bot())


@glyph('M', 846)
def _(p):
    l, r = p.L(104), p.R(742)
    p.v(l, 0, CAP); p.v(r, 0, CAP); p.d(l, CAP, 423, HZ - 120, 'l'); p.d(r, CAP, 423, HZ - 120, 'r')


@glyph('N', 722)
def _(p): l, r = p.L(104), p.R(618); p.v(l, 0, CAP); p.v(r, 0, CAP); p.d(l, CAP, r, 0, 'l', 'r')


@glyph('O', 764)
def _(p): oval(p, 84, 680, 0, CAP)


@glyph('P', 598)
def _(p):
    x = p.L(104); p.v(x, 0, CAP); y = HZ - 34
    p.path(('M', x, p.top(CAP)), ('L', 320, p.top(CAP)), ('H', p.R(518), (CAP + y) / 2), ('V', 320, y), ('L', x, y))


@glyph('Q', 764)
def _(p): oval(p, 84, 680, 0, CAP); p.d(662, -18, 440, 220)


@glyph('R', 626)
def _(p):
    x = p.L(104); p.v(x, 0, CAP)
    p.path(('M', x, p.top(CAP)), ('L', 325, p.top(CAP)), ('H', p.R(518), (CAP + HZ) / 2), ('V', 325, HZ), ('L', x, HZ)); p.d(556, 0, 340, HZ)


def ess(p, l, r, h, w, y1, y2):
    c = (l + r) / 2
    p.path(('M', p.R(r) - 10, y1), ('V', c + 4, p.top(h, 8)), ('H', p.L(l) + 8, (h + w) / 2), ('V', c, w), ('H', p.R(r), w / 2), ('V', c - 4, p.bot(0, 8)), ('H', p.L(l), y2))


@glyph('S', 616)
def _(p): ess(p, 80, 536, CAP, HZ + 32, CAP - 190, 190)


@glyph('T', 580)
def _(p): p.v(290, 0, CAP); p.h(38, 542, p.top(CAP))


@glyph('U', 700)
def _(p): l, r = p.L(100), p.R(600); p.path(('M', l, CAP), ('L', l, 262), ('V', 350, p.bot(0, 8)), ('H', r, 262), ('L', r, CAP))


@glyph('V', 660)
def _(p): p.d(62, CAP, 330, 0); p.d(598, CAP, 330, 0)


@glyph('W', 950)
def _(p): p.d(67, CAP, 265, 0); p.d(475, HZ + 180, 265, 0); p.d(475, HZ + 180, 685, 0); p.d(883, CAP, 685, 0)


@glyph('X', 640)
def _(p): p.d(66, 0, 562, CAP); p.d(574, 0, 78, CAP)


@glyph('Y', 630)
def _(p): p.v(315, 0, HZ + 10); p.d(60, CAP, 315, HZ - 30); p.d(570, CAP, 315, HZ - 30)


@glyph('Z', 600)
def _(p): p.h(66, 532, p.top(CAP)); p.h(58, 542, p.bot()); p.d(58 + p.down / 2, 0, 532 - p.up / 2, CAP, 'l', 'r')


@glyph('a', 566)
def _(p):
    r, c, w = p.R(462), 276, HZ - 6
    p.path(('M', p.L(108), XH - 158), ('V', c, p.top(XH, 8)), ('H', r, XH - 200), ('L', r, 0))
    p.path(('M', r, w), ('L', 262, w), ('H', p.L(82), w / 2 + 8), ('V', 250, p.bot(0, 8)), ('H', r, 170), thin=(1, .7))


@glyph('b', 618)
def _(p): p.v(p.L(98), 0, ASC); bowl(p, 98, 536, 0, XH)


@glyph('c', 540)
def _(p): cee(p, 82, 476, XH, XH - 166, 166)


@glyph('d', 618)
def _(p): p.v(p.R(520), 0, ASC); bowl(p, 520, 82, 0, XH, -1)


@glyph('e', 584)
def _(p):
    l, r, c, z = p.L(82), p.R(502), 292, HZ - 24
    p.h(l, r, z)
    p.path(('M', r, z - p.m / 2), ('L', r, z + 8), ('V', c, p.top(XH, 8)), ('H', l, XH / 2), ('V', c + 4, p.bot(0, 8)), ('H', r - 8, 152))


@glyph('f', 362)
def _(p): x = p.L(134); p.path(('M', x, 0), ('L', x, ASC - 180), ('V', 286, p.top(ASC)), ('L', 348, p.top(ASC))); p.h(26, 332, p.top(XH))


@glyph('g', 618)
def _(p):
    r = p.R(520); bowl(p, 520, 82, 0, XH, -1)
    p.path(('M', r, XH), ('L', r, -20), ('V', 306, p.bot(DESC, 4)), ('H', p.L(108), DESC + 148))


@glyph('h', 606)
def _(p): p.v(p.L(98), 0, ASC); arch(p, 98, 508)


def dot(p, x):
    w = p.up * 1.08 + 6; p.box(x, ASC - 24 - w * .94, ASC - 24, w)


@glyph('i', 212)
def _(p): p.v(106, 0, XH); dot(p, 106)


@glyph('j', 232)
def _(p): x = 126; p.path(('M', x, XH), ('L', x, DESC + 170), ('V', 0, p.bot(DESC)), ('L', -34, p.bot(DESC))); dot(p, x)


@glyph('k', 548)
def _(p): p.v(p.L(98), 0, ASC); p.d(p.L(98), HZ - 132, 460, XH, 'l'); p.d(492, 0, 236, HZ - 20)


@glyph('l', 276)
def _(p): x = p.L(98); p.path(('M', x, ASC), ('L', x, 170), ('V', 212, p.bot()), ('L', 248, p.bot()))


@glyph('m', 908)
def _(p):
    l, m, r = p.L(98), 454, p.R(810); p.v(l, 0, XH)
    p.path(('M', l, XH - 200), ('V', 284, p.top(XH, 8)), ('H', m, XH - 215), ('L', m, 0), thin=(.6, 1))
    p.path(('M', m, XH - 200), ('V', 640, p.top(XH, 8)), ('H', r, XH - 215), ('L', r, 0), thin=(.6, 1))


@glyph('n', 606)
def _(p): p.v(p.L(98), 0, XH); arch(p, 98, 508)


@glyph('o', 612)
def _(p): oval(p, 82, 530, 0, XH)


@glyph('p', 618)
def _(p): p.v(p.L(98), DESC, XH); bowl(p, 98, 536, 0, XH)


@glyph('q', 618)
def _(p): p.v(p.R(520), DESC, XH); bowl(p, 520, 82, 0, XH, -1)


@glyph('r', 392)
def _(p): x = p.L(98); p.v(x, 0, XH); p.path(('M', x, XH - 215), ('V', 292, p.top(XH, 4)), ('L', 372, p.top(XH, 4)), thin=(.6, 1))


@glyph('s', 512)
def _(p): ess(p, 76, 436, XH, HZ - 44, XH - 146, 146)


@glyph('t', 374)
def _(p): x = p.L(136); p.path(('M', x, CAP - 14), ('L', x, 178), ('V', 268, p.bot()), ('L', 344, p.bot())); p.h(26, 338, p.top(XH))


@glyph('u', 606)
def _(p):
    l, r = p.L(98), p.R(508); p.v(r, 0, XH)
    p.path(('M', l, XH), ('L', l, 215), ('V', 292, p.bot(0, 8)), ('H', r, 200), thin=(1, .6))


@glyph('v', 552)
def _(p): p.d(66, XH, 276, 0); p.d(486, XH, 276, 0)


@glyph('w', 812)
def _(p): p.d(66, XH, 230, 0); p.d(406, HZ + 110, 230, 0); p.d(406, HZ + 110, 582, 0); p.d(746, XH, 582, 0)


@glyph('x', 532)
def _(p): p.d(60, 0, 464, XH); p.d(472, 0, 68, XH)


@glyph('y', 552)
def _(p): p.d(66, XH, 278, 0); p.d(486, XH, 201, DESC)


@glyph('z', 498)
def _(p): p.h(58, 440, p.top(XH)); p.h(52, 446, p.bot()); p.d(52 + p.down / 2, 0, 440 - p.up / 2, XH, 'l', 'r')


# figures share one width, so a running clock never shivers
F = 604


@glyph('0', F)
def _(p): oval(p, 82, F - 82, 0, CAP)


@glyph('1', F)
def _(p): p.v(326, 0, CAP); p.d(138, CAP - 172, 312, CAP, k=.86); p.h(124, 512, p.bot())


@glyph('2', F)
def _(p):
    r, x = p.R(502), 74 + p.down / 2; y = p.bot()
    p.path(('M', p.L(94), CAP - 200), ('V', 300, p.top(CAP, 8)), ('H', r, CAP - 200), ('C', r, 330, x, 270, x, 0))
    p.h(74, 524, y)


@glyph('3', F)
def _(p):
    p.path(('M', p.L(94), CAP - 190), ('V', 294, p.top(CAP, 8)), ('H', p.R(488), (CAP + HZ) / 2 + 10), ('V', 330, HZ + 20), ('L', 214, HZ + 20))
    p.path(('M', 214, HZ + 20), ('L', 320, HZ + 20), ('H', p.R(518), HZ / 2 + 8), ('V', 298, p.bot(0, 8)), ('H', p.L(82), 190))


@glyph('4', F)
def _(p): p.v(p.R(436), 0, CAP); p.d(p.R(436), CAP, 74, 176, 'r', k=.9); p.h(36, 566, 176)


@glyph('5', F)
def _(p):
    l = p.L(122); p.h(l - p.up / 2, 502, p.top(CAP)); p.v(l, HZ + 22, CAP)
    p.path(('M', l, HZ + 30), ('V', 310, HZ + 122), ('H', p.R(520), 228), ('V', 296, p.bot(0, 8)), ('H', p.L(84), 176), thin=(.62, 1))


@glyph('6', F)
def _(p):
    l, r = p.L(82), p.R(522); y = HZ + 104
    p.path(('M', p.R(500), CAP - 176), ('V', 312, p.top(CAP, 8)), ('H', l, CAP / 2 - 60), ('V', 302, p.bot(0, 8)), ('H', r, y / 2), ('V', 308, y), ('H', l, y / 2 + 26), thin=(1, .62))


@glyph('7', F)
def _(p): p.h(74, 528, p.top(CAP)); p.d(528 - p.up / 2, CAP, 226, 0, 'r')


@glyph('8', F)
def _(p):
    c, w, l, r, L, R = F / 2, HZ + 34, p.L(100), p.R(F - 100), p.L(82), p.R(F - 82)
    p.path(('M', c, p.top(CAP, 8)), ('H', r, (CAP + w) / 2), ('V', c, w), ('H', l, (CAP + w) / 2), ('V', c, p.top(CAP, 8)), closed=True)
    p.path(('M', c, w), ('H', R, w / 2), ('V', c, p.bot(0, 8)), ('H', L, w / 2), ('V', c, w), closed=True)


@glyph('9', F)
def _(p):
    l, r = p.L(82), p.R(522); y = HZ - 44
    p.path(('M', p.L(104), 176), ('V', 292, p.bot(0, 8)), ('H', r, CAP / 2 + 60), ('V', 302, p.top(CAP, 8)), ('H', l, (CAP + y) / 2), ('V', 296, y), ('H', r, (CAP + y) / 2 - 26), thin=(1, .62))


# punctuation and signs
def pt(p, x, y=0, up=False):
    w = (p.up if up else p.down) * 1.06 + 10; p.box(x, y, y + w * .95, w)


@glyph(' ', 262)
def _(p): pass


@glyph('.', 232)
def _(p): pt(p, 116)


@glyph(',', 232)
def _(p): w = p.down * 1.06 + 10; pt(p, 116); p.d(112 - w * .3, -118, 112 + w * .16, 20, k=.62)


@glyph(':', 232)
def _(p): pt(p, 116); w = p.up * 1.06 + 10; p.box(116, XH - w * .95, XH, w)


@glyph(';', 232)
def _(p): w = p.down * 1.06 + 10; pt(p, 116); p.d(112 - w * .3, -118, 112 + w * .16, 20, k=.62); w = p.up * 1.06 + 10; p.box(116, XH - w * .95, XH, w)


@glyph('!', 240)
def _(p): p.v(120, 216, CAP); pt(p, 120)


@glyph('?', 528)
def _(p):
    p.path(('M', p.L(74), CAP - 180), ('V', 254, p.top(CAP, 8)), ('H', p.R(450), CAP - 196), ('C', p.R(450), 380, 256, 400, 256, 216)); pt(p, 256)


@glyph('-', 398)
def _(p): p.h(62, 336, HZ - 40)


@glyph('–', 560)
def _(p): p.h(50, 510, HZ - 40)


@glyph('—', 860)
def _(p): p.h(50, 810, HZ - 40)


@glyph('_', 560)
def _(p): p.h(30, 530, -90)


@glyph('·', 232)
def _(p): w = (p.up + p.down) * .53 + 10; p.box(116, HZ - 40 - w * .48, HZ - 40 + w * .48, w)


@glyph('•', 340)
def _(p): w = (p.up + p.down) * .62 + 80; p.box(170, HZ - 40 - w * .48, HZ - 40 + w * .48, w)


@glyph('…', 696)
def _(p): pt(p, 116); pt(p, 348); pt(p, 580)


def tick(p, x):
    p.box(x, CAP - 236, CAP + 10, p.up * .82 + 4)


@glyph("'", 212)
def _(p): tick(p, 106)


@glyph('"', 392)
def _(p): tick(p, 106); tick(p, 286)


def quote(p, x, d):
    p.d(x - 26 * d, CAP - 190, x + 26 * d, CAP + 10, k=.84)


@glyph('’', 224)
def _(p): quote(p, 112, 1)


@glyph('‘', 224)
def _(p): quote(p, 112, -1)


@glyph('”', 420)
def _(p): quote(p, 112, 1); quote(p, 308, 1)


@glyph('“', 420)
def _(p): quote(p, 112, -1); quote(p, 308, -1)


@glyph('/', 440)
def _(p): p.d(50, -90, 390, CAP + 60, k=.86)


@glyph('\\', 440)
def _(p): p.d(390, -90, 50, CAP + 60, k=.86)


@glyph('|', 232)
def _(p): p.v(116, -150, CAP + 90)


def paren(p, a, b):
    p.path(('M', b, CAP + 70), ('C', b - (b - a) * .7, CAP - 80, a, 500, a, 300), ('C', a, 100, b - (b - a) * .7, -60, b, -110 - 70))


@glyph('(', 330)
def _(p): paren(p, p.L(92), 268)


@glyph(')', 330)
def _(p): paren(p, 330 - p.L(92), 62)


@glyph('[', 340)
def _(p): x = p.L(112); p.v(x, -150, CAP + 60); p.h(x, 300, p.top(CAP + 60)); p.h(x, 300, p.bot(-150))


@glyph(']', 340)
def _(p): x = p.R(228); p.v(x, -150, CAP + 60); p.h(40, x, p.top(CAP + 60)); p.h(40, x, p.bot(-150))


@glyph('+', F)
def _(p): p.v(302, 60, HZ + 212); p.h(66, 538, (60 + HZ + 212) / 2)


@glyph('=', F)
def _(p): p.h(66, 538, HZ - 116); p.h(66, 538, HZ + 76)


@glyph('×', F)
def _(p): p.d(114, 108, 490, 486); p.d(490, 108, 114, 486)


@glyph('<', F)
def _(p): p.d(500, HZ + 210, 96, HZ - 40, k=.62); p.d(500, HZ - 290, 96, HZ - 40, k=.62)


@glyph('>', F)
def _(p): p.d(104, HZ + 210, 508, HZ - 40, k=.62); p.d(104, HZ - 290, 508, HZ - 40, k=.62)


@glyph('*', 420)
def _(p): p.f = .66; p.v(210, CAP - 320, CAP + 10); p.d(80, CAP - 226, 340, CAP - 84, k=.6); p.d(340, CAP - 226, 80, CAP - 84, k=.6)


@glyph('#', 700)
def _(p): p.d(180, 0, 280, CAP, k=.86); p.d(420, 0, 520, CAP, k=.86); p.h(56, 616, HZ - 96); p.h(84, 644, HZ + 134)


@glyph('%', 800)
def _(p):
    for x, y0, y1 in ((190, HZ + 20, CAP), (610, 0, CAP - HZ - 20)):
        w = p.width((y0 + y1) / 2, 0, 1) * .3
        l, r, m, t, b = x - 126 + w / 2, x + 126 - w / 2, (y0 + y1) / 2, y1 - 34, y0 + 34
        p.path(('M', x, t), ('H', r, m), ('V', x, b), ('H', l, m), ('V', x, t), closed=True, thin=(1, 1))
    p.d(220, 0, 580, CAP, k=.72)


@glyph('&', 690)
def _(p):
    l = p.L(82); w = HZ + 36
    p.path(('M', p.R(470), CAP - 170), ('V', 300, p.top(CAP, 8)), ('H', p.L(122), (CAP + w) / 2), ('V', 290, w), ('L', 640, w))
    p.path(('M', 300, w), ('H', l, w / 2), ('V', 304, p.bot(0, 8)), ('H', p.R(530), 226), ('L', p.R(530), w + 110))


@glyph('@', 900)
def _(p):
    p.path(('M', 700, 60), ('C', 610, -40, 540, -80, 450, -80), ('H', p.L(82), 270), ('V', 450, 620), ('H', p.R(818), 300), ('V', 690, 124), ('H', 604, 220), ('L', 604, 440), thin=(1, 1))
    p.path(('M', 604, 300), ('V', 450, 450), ('H', 300, 288), ('V', 440, 124), ('H', 604, 280), thin=(.8, .8))


@glyph('$', 616)
def _(p): ess(p, 80, 536, CAP, HZ + 32, CAP - 190, 190); p.v(308, CAP - 40, CAP + 90); p.v(308, -90, 40)


@glyph('£', 610)
def _(p):
    x = p.L(196); p.path(('M', p.R(520), CAP - 176), ('V', 356, p.top(CAP, 8)), ('H', x, CAP - 210), ('L', x, 60)); p.h(66, 440, HZ - 6); p.h(66, 546, p.bot())


@glyph('€', 660)
def _(p): cee(p, 126, 590, CAP, CAP - 190, 190); p.h(36, 470, HZ - 52); p.h(36, 490, HZ + 98)


@glyph('°', 360)
def _(p):
    p.path(('M', 180, CAP - 34), ('H', 294, CAP - 145), ('V', 180, CAP - 256), ('H', 66, CAP - 145), ('V', 180, CAP - 34), closed=True)


@glyph('^', 480)
def _(p): p.d(96, CAP - 250, 240, CAP + 10, k=.7); p.d(384, CAP - 250, 240, CAP + 10, k=.7)


@glyph('`', 300)
def _(p): p.d(196, CAP - 110, 104, CAP + 40, k=.7)


@glyph('~', F)
def _(p): y = HZ - 40; p.path(('M', 70, y - 50), ('C', 130, y + 110, 240, y + 60, 302, y), ('C', 364, y - 60, 474, y - 110, 534, y + 50))


def brace(p, a, m, b):
    p.f = .84
    w = HZ - 30
    p.path(('M', b, p.top(CAP + 60)), ('H', m, CAP - 60), ('L', m, w + 110), ('V', a, w), ('H', m, w - 110), ('L', m, -40), ('V', b, p.bot(-160)))


@glyph('{', 370)
def _(p): brace(p, 58, 176, 318)


@glyph('}', 370)
def _(p): brace(p, 312, 194, 52)


# music signs: these names appear in every key menu
@glyph('♯', 580)
def _(p):
    p.f = .66; p.v(208, -36, CAP - 36); p.v(372, 16, CAP + 16)
    p.f = .92
    for y in (HZ - 100, HZ + 128):
        p.path(('M', 62, y - 26), ('L', 518, y + 26))


@glyph('♭', 460)
def _(p):
    x = p.L(98); p.v(x, 0, ASC); y = p.bot()
    p.path(('M', x, 250), ('V', 252, p.top(420)), ('H', p.R(384), 290), ('C', p.R(384), 150, 210, 110, x, 40), thin=(.62, .8))


# accented letters, so that names people type stay in one typeface
def mark(p, kind, x, y):
    k = .62
    if kind == 'acute':
        p.d(x - 34, y, x + 46, y + 140, k=k)
    elif kind == 'grave':
        p.d(x + 34, y, x - 46, y + 140, k=k)
    elif kind == 'hat':
        p.d(x - 100, y, x, y + 140, k=k * .9); p.d(x + 100, y, x, y + 140, k=k * .9)
    elif kind == 'dots':
        w = p.up * .7 + 22
        p.box(x - 92, y + 20, y + 20 + w, w); p.box(x + 92, y + 20, y + 20 + w, w)
    elif kind == 'tilde':
        p.f = .72
        p.path(('M', x - 128, y + 30), ('C', x - 100, y + 118, x - 50, y + 108, x, y + 74), ('C', x + 50, y + 40, x + 100, y + 30, x + 128, y + 118))
    elif kind == 'ring':
        p.f = .5
        p.path(('M', x, y + 150), ('H', x + 72, y + 76), ('V', x, y + 2), ('H', x - 72, y + 76), ('V', x, y + 150), closed=True)
    elif kind == 'cedilla':
        p.d(x - 40, -190, x + 24, 10, k=.6)


ACCENTS = dict(grave='ÀÈÌÒÙàèìòù', acute='ÁÉÍÓÚÝáéíóúý', hat='ÂÊÎÔÛâêîôû', dots='ÄËÏÖÜäëïöüÿ', tilde='ÃÑÕãñõ', ring='Åå', cedilla='Çç')
MIDDLE = dict(A=340, C=356, E=314, I=112, N=361, O=382, U=350, Y=315, a=276, c=286, e=292, i=106, n=306, o=306, u=303, y=276)


def accent(ch, kind):
    base = unicodedata.normalize('NFD', ch)[0]
    adv, draw = G[base]
    wide = 30 if base == 'i' and kind in ('hat', 'dots') else 20 if base == 'I' and kind in ('hat', 'dots') else 0

    def f(p):
        if base == 'i':
            p.v(106 + wide, 0, XH)
        elif wide:
            p.v(112 + wide, 0, CAP)
        else:
            draw(p)
        mark(p, kind, MIDDLE[base] + wide, (CAP if base.isupper() else XH) + 56)
    G[ch] = adv + 2 * wide, f


for kind, letters in ACCENTS.items():
    for ch in letters:
        accent(ch, kind)


@glyph('ø', 612)
def _(p): oval(p, 82, 530, 0, XH); p.d(110, -46, 502, XH + 46, k=.6)


@glyph('Ø', 764)
def _(p): oval(p, 84, 680, 0, CAP); p.d(150, -50, 614, CAP + 50, k=.6)


@glyph('ß', 630)
def _(p):
    x, w = p.L(98), HZ + 66
    p.path(('M', x, 0), ('L', x, ASC - 210), ('V', 284, p.top(ASC, 4)), ('H', p.R(474), (ASC + w) / 2), ('V', 320, w), ('L', 262, w))
    p.path(('M', 262, w), ('L', 330, w), ('H', p.R(556), w / 2), ('V', 330, p.bot(0, 8)), ('L', 232, p.bot(0, 8)))


NAMES = {' ': 'space', '♯': 'uni266F', '♭': 'uni266D'}
KERN = """
languagesystem DFLT dflt; languagesystem latn dflt;
@round=[C G O Q]; @lower=[a c d e g o q s]; @slant=[V W Y]; @stop=[period comma ellipsis];
feature kern {
 pos A @slant -56; pos @slant A -56; pos A T -62; pos T A -62; pos A quoteright -60; pos L @slant -62; pos L T -72; pos L quoteright -80;
 pos T @lower -70; pos @slant @lower -34; pos Y @lower -26; pos T [m n p r u v w x y z] -48; pos F @lower -18; pos F A -46; pos P A -52;
 pos [F P T V W Y] @stop -78; pos [r v w y] @stop -52; pos [r] [c d e g o q a] -10; pos [v y w] [a c d e g o q] -12; pos [a c d e g o q s] [v y w] -10;
 pos k [c d e g o q] -14; pos K [C G O Q c d e g o q] -22; pos R [T V Y] -14; pos [O D] [A V Y T] -16; pos A [C G O Q] -14; pos f @stop -30; pos [g j y] j 34;
} kern;
"""


def names():
    from fontTools.agl import UV2AGL
    return {c: NAMES.get(c) or UV2AGL.get(ord(c), f'uni{ord(c):04X}') for c in G}


def master(up, down):
    nm, glyphs, adv = names(), {}, {}
    for c, (w, draw) in G.items():
        p, pen = Pen(up, down), TTGlyphPen(None)
        draw(p)
        for pts in p.contours():
            pen.points.extend((round(x), round(y)) for x, y, _ in pts)
            pen.types.extend(on for *_, on in pts)
            pen.endPts.append(len(pen.points) - 1)
        g = pen.glyph(dropImpliedOnCurves=False)
        if g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
        glyphs[nm[c]], adv[nm[c]] = g, w
    nd = TTGlyphPen(None)
    for q in ([(80, 0), (80, 700), (480, 700), (480, 0)], [(140, 60), (420, 60), (420, 640), (140, 640)]):
        nd.moveTo(q[0]); [nd.lineTo(z) for z in q[1:]]; nd.closePath()
    glyphs['.notdef'], adv['.notdef'] = nd.glyph(), 560
    order = ['.notdef'] + [nm[c] for c in G]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({ord(c): n for c, n in nm.items()} | {0xA0: 'space'})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (adv[n], fb.font['glyf'][n].xMin if hasattr(fb.font['glyf'][n], 'xMin') else 0) for n in order})
    fb.setupHorizontalHeader(ascent=930, descent=-250)
    fb.setupNameTable(dict(familyName='Skywater', styleName='Regular', uniqueFontIdentifier='Skywater 1.000', fullName='Skywater', psName='Skywater-Regular', version='Version 1.000',
                           description='Two weights in one letter: melody above the horizon, rhythm below it. Drawn for the Swell song shaper.'))
    fb.setupOS2(sTypoAscender=930, sTypoDescender=-250, sTypoLineGap=0, usWinAscent=960, usWinDescent=260, sxHeight=XH, sCapHeight=CAP, fsSelection=0x40 | 0x80, usWeightClass=400, version=4)
    fb.setupPost(isFixedPitch=0)
    addOpenTypeFeaturesFromString(fb.font, KERN)
    return fb.font


def build():
    ds = DesignSpaceDocument()
    for tag, name in (('MELO', 'Melody'), ('RHYT', 'Rhythm')):
        a = AxisDescriptor()
        a.tag = a.name = tag
        a.labelNames = {'en': name}
        a.minimum, a.default, a.maximum = 0, 30, 100
        ds.addAxis(a)
    w = {0: THIN, 30: BOOK, 100: HEAVY}
    for u, d in ((30, 30), (0, 30), (100, 30), (30, 0), (30, 100)):
        s = SourceDescriptor()
        s.name, s.font, s.location = f'm{u}-{d}', master(w[u], w[d]), dict(MELO=u, RHYT=d)
        ds.addSource(s)
    for style, u, d in (('Light', 0, 0), ('Regular', 30, 30), ('Medium', 55, 55), ('Bold', 100, 100), ('Melody', 100, 0), ('Rhythm', 0, 100)):
        i = InstanceDescriptor()
        i.familyName, i.styleName, i.location = 'Skywater', style, dict(MELO=u, RHYT=d)
        ds.addInstance(i)
    vf, _, _ = varLib.build(ds, exclude=['MVAR', 'HVAR'])
    vf.save(HERE + '/Skywater.ttf')
    vf.flavor = 'woff2'
    vf.save(HERE + '/Skywater.woff2')
    page = open(HERE + '/../index.html', encoding='utf-8').read()          # Swell carries the font inside its page
    data = base64.b64encode(open(HERE + '/Skywater.woff2', 'rb').read()).decode()
    page, n = re.subn(r'url\(data:font/woff2;base64,[^)]*\)', f'url(data:font/woff2;base64,{data})', page)
    assert n == 1, 'index.html has no place for the font'
    open(HERE + '/../index.html', 'w', encoding='utf-8').write(page)
    print(len(G), 'characters', os.path.getsize(HERE + '/Skywater.ttf') // 1024, 'KB ttf', os.path.getsize(HERE + '/Skywater.woff2') // 1024, 'KB woff2')


if __name__ == '__main__':
    build()

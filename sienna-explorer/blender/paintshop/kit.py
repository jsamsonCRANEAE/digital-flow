"""Shapes of the paint shop: every shape is drawn once and then stands in many places. Machines are made of 1 cm blocks: flat work straight from boxes that end on whole centimetres, round work through
bricks.py. The building is ordinary steel, concrete and sheet metal."""
import math
import sys
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import bricks

# look: how the surface is drawn. block: 1 cm blocks with a slightly different shade each. wall: a wall or floor of the building with its grain. The numbers are colour, metal, roughness
MATS = dict(
    # the body, layer by layer
    b_steel=dict(c=(.43, .44, .46), m=1., r=.36), b_phos=dict(c=(.235, .245, .235), m=.15, r=.82), b_ed=dict(c=(.165, .172, .175), m=0., r=.36), b_primer=dict(c=(.33, .335, .34), m=0., r=.46),
    b_sanded=dict(c=(.36, .365, .37), m=0., r=.74), b_red=dict(c=(.36, .012, .010), m=.1, r=.62), b_redclear=dict(c=(.40, .012, .010), m=.12, r=.34, coat=1.), b_tan=dict(c=(.42, .33, .22), m=.1, r=.62),
    b_tanclear=dict(c=(.44, .34, .225), m=.15, r=.34, coat=1.), b_film=dict(c=(.60, .57, .47), m=0., r=.38), b_seal=dict(c=(.74, .73, .68), m=0., r=.52), b_pvc=dict(c=(.10, .105, .11), m=0., r=.86), b_black=dict(c=(.012, .012, .013), m=0., r=.62),
    # machines
    m_cream=dict(c=(.60, .585, .50), m=0., r=.42), m_green=dict(c=(.30, .42, .36), m=0., r=.42), m_grey=dict(c=(.27, .285, .30), m=.1, r=.45), m_dark=dict(c=(.035, .037, .040), m=.1, r=.55), m_white=dict(c=(.78, .79, .78), m=0., r=.45),
    m_yellow=dict(c=(.72, .43, .02), m=0., r=.42), m_orange=dict(c=(.62, .14, .012), m=0., r=.40), m_red=dict(c=(.48, .02, .015), m=0., r=.42), m_blue=dict(c=(.03, .13, .36), m=0., r=.42), m_steel=dict(c=(.52, .53, .55), m=1., r=.34),
    m_stain=dict(c=(.58, .585, .58), m=1., r=.27), m_galv=dict(c=(.50, .52, .54), m=.85, r=.44), m_rubber=dict(c=(.020, .020, .021), m=0., r=.80), m_cloth=dict(c=(.70, .72, .74), m=0., r=.90), m_skin=dict(c=(.50, .33, .24), m=0., r=.60),
    m_bath=dict(c=(.58, .585, .58), m=1., r=.30), m_paper=dict(c=(.62, .56, .42), m=0., r=.85), m_grate=dict(c=(.36, .37, .38), m=.9, r=.50),
    # the building
    h_floor=dict(c=(.36, .365, .36), m=0., r=.40), h_deck=dict(c=(.33, .335, .335), m=0., r=.46), h_path=dict(c=(.085, .22, .135), m=0., r=.36), h_line=dict(c=(.72, .55, .06), m=0., r=.45), h_steel=dict(c=(.44, .47, .46), m=0., r=.50),
    h_wall=dict(c=(.58, .59, .57), m=0., r=.52), h_roof=dict(c=(.62, .63, .63), m=.25, r=.55), h_conc=dict(c=(.36, .35, .335), m=0., r=.80), h_duct=dict(c=(.52, .54, .55), m=.9, r=.40), h_pipe_w=dict(c=(.06, .27, .13), m=0., r=.42),
    h_pipe_a=dict(c=(.05, .16, .40), m=0., r=.42), h_pipe_f=dict(c=(.48, .025, .018), m=0., r=.42), h_pipe_s=dict(c=(.62, .63, .62), m=.7, r=.40), h_rail=dict(c=(.74, .46, .03), m=0., r=.45),
    # light and liquids
    l_tube=dict(c=(1., .97, .91), m=0., r=.5, glow=9000.), l_booth=dict(c=(1., .985, .96), m=0., r=.5, glow=7000.), l_heat=dict(c=(1., .28, .06), m=0., r=.5, glow=900.), l_go=dict(c=(.05, 1., .25), m=0., r=.5, glow=1500.),
    l_warn=dict(c=(1., .45, .03), m=0., r=.5, glow=1800.), g_glass=dict(c=(.80, .88, .86), m=0., r=.05, alpha=.10), w_wash=dict(c=(.30, .36, .30), m=0., r=.06, alpha=.86), w_phos=dict(c=(.34, .40, .36), m=0., r=.07, alpha=.93),
    w_ed=dict(c=(.105, .110, .112), m=0., r=.10, alpha=.985), w_clear=dict(c=(.16, .26, .26), m=0., r=.04, alpha=.55), w_mist=dict(c=(.85, .90, .92), m=0., r=.60, alpha=.10), w_red=dict(c=(.42, .015, .012), m=0., r=.7, alpha=.22),
    w_tan=dict(c=(.45, .35, .23), m=0., r=.7, alpha=.22), w_lac=dict(c=(.85, .88, .90), m=0., r=.7, alpha=.10))


KIND = dict(h_floor=0, h_deck=0, h_path=1, h_line=1, h_steel=2, h_rail=2, h_pipe_w=2, h_pipe_a=2, h_pipe_f=2, h_wall=3, h_conc=4, h_duct=5, h_pipe_s=5, h_roof=6)      # which grain of surface.py
THIN = dict(b_film=.45, m_cloth=.35)                                                       # light comes through from behind
RIPPLE = dict(m_bath=.45)                                                                  # walls round a bath under high-bay lamps, whose small bright bulbs make the water draw lines of light


def look_of(m):
    if m[0] in 'bm':
        return 'block'
    return {'h': 'wall', 'l': 'glow', 'g': 'glass', 'w': 'water'}[m[0]]


def finish(m):
    """The material as twin_look.py wants it"""
    d = dict(MATS[m])
    if m[0] in 'bm':
        d['look'] = 'blockthin' if m in THIN else 'blockcoat' if 'coat' in d else 'block'
        d |= {'thin': THIN[m]} if m in THIN else {'coat_rough': .06} if 'coat' in d else {}
        d |= {'ripple': RIPPLE[m]} if m in RIPPLE else {}
    elif m[0] == 'h':
        d |= dict(look='hall', kind=KIND[m])
    elif m[0] == 'w':
        mist = m in ('w_mist', 'w_red', 'w_tan', 'w_lac')
        d['look'] = 'mist' if mist else 'liquid' if d['alpha'] > .8 else 'pool'               # a bath of paint or phosphate is not to be looked through
    return d


cm = lambda x: round(x * 100) / 100


def snap(a, b):
    """Ends on whole centimetres, never less than one apart; wires and glass thinner than that stay as they are"""
    if b - a < .0099:
        return a, b
    return (cm(a), cm(b)) if cm(b) > cm(a) else (cm(a), cm(a) + .01)


class Shape:
    """One shape: boxes and voxelled solids, collected by material. x along the line, y to its left, z up, metres"""

    def __init__(self):
        self.q = {}

    def quads(self, m, q):
        self.q.setdefault(m, []).append(np.asarray(q, float).reshape(-1, 4, 3))
        return self

    def box(self, m, x0, x1, y0, y1, z0, z1):
        """A box. Its ends lie on whole centimetres for machines"""
        x0, x1, y0, y1, z0, z1 = (float(v) for v in (x0, x1, y0, y1, z0, z1))
        if m[0] in 'bm':
            (x0, x1), (y0, y1), (z0, z1) = (snap(a, b) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
        if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
            raise ValueError(f'empty box {m} {(x0, x1, y0, y1, z0, z1)}')
        a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        return self.quads(m, [[a[i] for i in f] for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7))])

    def mid(self, m, c, s):
        """A box by middle and size"""
        return self.box(m, *[v for a, b in zip(c, s) for v in (a - b / 2, a + b / 2)])

    def tube(self, m, x0, x1, y0, y1, z0, z1, t=.05):
        """A box without its two ends along x, wall t thick"""
        self.box(m, x0, x1, y0, y0 + t, z0, z1).box(m, x0, x1, y1 - t, y1, z0, z1).box(m, x0, x1, y0 + t, y1 - t, z1 - t, z1)
        return self.box(m, x0, x1, y0 + t, y1 - t, z0, z0 + t)

    def solid(self, m, *s, cell=bricks.CELL):
        """Round work in blocks"""
        for k, (q, _) in bricks.bricks([(m, x) for x in s], cell).items():
            self.quads(k, q)
        return self

    def smooth(self, m, *s):
        """Round work of the building, left smooth: triangles kept as four-cornered faces with a doubled corner"""
        for x in s:
            g = x.to_mesh()
            v, t = np.asarray(g.vert_properties)[:, :3].astype(float), np.asarray(g.tri_verts)
            self.quads(m, v[t[:, [0, 1, 2, 2]]])
        return self

    def add(self, other, at=(0, 0, 0), yaw=0.):
        """Another shape as part of this one"""
        a = math.radians(yaw)
        R = np.round(np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]), 12)
        for m, L in other.q.items():
            for q in L:
                self.quads(m, q @ R.T + np.array(at, float))
        return self

    def fan(self, m, *polys):
        """Flat faces with any number of corners (convex), counter-clockwise seen from outside"""
        for p in polys:
            for i in range(1, len(p) - 1, 2):
                self.quads(m, [[p[0], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]]])
        return self

    def prism(self, m, side, y0, y1):
        """A side view [(x, z)] counter-clockwise, seen from the right side, from y0 to y1"""
        n = len(side)
        self.fan(m, [(x, y0, z) for x, z in side], [(x, y1, z) for x, z in side[::-1]])
        return self.quads(m, [[(side[(i + 1) % n][0], y0, side[(i + 1) % n][1]), (side[i][0], y0, side[i][1]), (side[i][0], y1, side[i][1]), (side[(i + 1) % n][0], y1, side[(i + 1) % n][1])][::-1] for i in range(n)])

    def sweep(self, parts, way, caps=True):
        """Bars drawn along a way: parts [(material, y0, y1, z0, z1)] seen in the direction of travel, way [(u, v, z, heading)]"""
        W = np.array([w[:4] for w in way], float)
        a = np.radians(W[:, 3])
        left = np.stack([-np.sin(a), np.cos(a), np.zeros(len(a))], 1)                        # corners stay as wide as the straight: headings are those of the way itself
        up = np.array([0, 0, 1.])
        for m, y0, y1, z0, z1 in parts:
            c = [W[:, :3] + left * y + up * z for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]
            for i in range(4):
                p, q = c[i], c[(i + 1) % 4]
                self.quads(m, np.stack([p[:-1], q[:-1], q[1:], p[1:]], 1)[:, ::-1])
            if caps:
                self.quads(m, [[k[0] for k in c[::-1]], [k[-1] for k in c]][::1])
        return self

    def done(self):
        return {m: np.concatenate(L) for m, L in self.q.items()}


class Kit:
    """All shapes and where each stands: rows of (shape, u, v, z, heading), heading as in layout.py"""

    def __init__(self):
        self.shapes, self.rows = {}, []

    def shape(self, name, draw, *a, **k):
        if name not in self.shapes:
            s = Shape()
            draw(s, *a, **k)
            self.shapes[name] = s.done()
        return name

    def put(self, name, u, v, z=0., heading=90., group='', **more):
        if name not in self.shapes:
            raise KeyError(name)
        self.rows.append(dict(shape=name, at=(float(u), float(v), float(z)), heading=float(heading), group=group, **more))
        return self.rows[-1]

    def count(self):
        n = {k: sum(2 * len(q) for q in s.values()) for k, s in self.shapes.items()}
        return n, sum(n[r['shape']] for r in self.rows)

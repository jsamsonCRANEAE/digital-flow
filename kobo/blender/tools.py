"""Workshop tools and measuring instruments at true scale. Hand tools have their origin at the working point."""
from lib import *
from game.core import geometry as G

_t = []


def tool(fn):
    _t.append(fn)
    return fn


def ticks(x0, x1, step, y, z, h=5, long=5, m='ink', axis='x'):
    out = []
    n = int(round((x1 - x0) / step))
    for i in range(n + 1):
        p = x0 + i * step
        l = h * (1.7 if i % long == 0 else 1)
        out.append(box('t', (.35, l, .06) if axis == 'x' else (l, .35, .06), (p, y - l / 2, z) if axis == 'x' else (y + l / 2, p, z), m, 0))
    return out


def dial(name, r, d, needle='red', marks=50, loc=(0, 0, 0), face='dial', body='steel_dark', long=5):
    """Round instrument facing +z. Returns body and a separate needle object, so the game can turn it."""
    b = [lathe('b', [(0, 0), (r, 0), (r + 1.5, 1.5), (r + 1.5, d - 1), (r + .5, d), (r - 1, d), (r - 1, d - 2.5), (0, d - 2.5)], (0, 0, 0), body), cyl('f', r - 1, .3, (0, 0, d - 2.4), face, 0, segs=48)]
    for i in range(marks):
        a = 2 * math.pi * i / marks
        l = r * (.17 if i % long == 0 else .09)
        q = r * .9 - l / 2
        b.append(box('t', (l, r * (.035 if i % long == 0 else .018), .05), (q * math.cos(a), q * math.sin(a), d - 2.2), 'ink', 0, rot=(0, 0, math.degrees(a))))
    b = join(name, b)
    n = join(name + '_needle', [slab('n', [(-r * .02, -r * .18), (r * .02, -r * .18), (r * .008, r * .8), (-r * .008, r * .8)], d - 1.9, d - 1.6, needle), cyl('h', r * .06, 1.2, (0, 0, d - 1.5), 'steel', .2)])
    n.parent = b
    b.location = Vector(loc) * MM
    return b


@tool
def kanna():
    body = slab('dai', [(-38, -137), (38, -137), (38, 137), (-38, 137)], 0, 36, 'wood:oak', bevel=1.4, holes=[[(-29, -8), (29, -8), (29, 34), (-29, 34)][::-1]])
    slope = 38
    blade = box('b', (57, 104, 7), (0, 36, 38), 'steel_dark', 1, rot=(slope, 0, 0))
    edge = box('e', (57, 16, 6.6), (0, 2, 5.6), 'blade', .4, rot=(slope, 0, 0))
    chip = box('c', (54, 72, 4.5), (0, 20, 38), 'steel', .8, rot=(slope, 0, 0))
    pin = cyl('p', 3, 74, (0, 12, 27), 'steel', .3, rot=(0, 90, 0))
    return join('kanna', [body, blade, edge, chip, pin])


def _handle(name, length, r, y0, wrap=True):
    y = np.linspace(0, 1, 24)
    p = [sweep('h', np.c_[np.zeros(24), y0 - y * length, np.zeros(24)], r * (1 + .16 * np.sin(y * math.pi * .9)), 'wood:hinoki', uv='y')]
    if wrap:
        for a, b in ((0, .16), (.72, .92)):
            for k in np.arange(a * length, b * length, 2.3):
                p.append(sweep('w', np.c_[(r + 1.3) * np.cos(q := np.linspace(0, 2 * math.pi, 18, endpoint=False)), np.full(18, y0 - k), (r + 1.3) * np.sin(q)], 1.25, 'rope', 6, closed=True))
    return p


def _teeth(x, y0, y1, pitch, depth, side=1):
    out = []
    n = int((y1 - y0) / pitch)
    for i in range(n):
        y = y0 + i * pitch
        out += [(x, y), (x + side * depth, y + pitch * .28)]
    return out + [(x, y1)]


@tool
def mawashibiki():
    right = _teeth(6.5, 0, 205, 3, 1.7)
    right = [(x - 3.2 * (y / 205), y) for x, y in right]
    blade = slab('bl', np.array([(-6, 0)] + right + [(-2.2, 205)]), -.45, .45, 'blade', uv=None)
    tang = box('t', (7, 60, 2.2), (0, -24, 0), 'steel_dark', .5)
    return join('mawashibiki', [blade, tang] + _handle('h', 250, 12, -40))


@tool
def ryoba():
    r = [(x + 9 * y / 240, y) for x, y in _teeth(36, 0, 240, 4.5, 2.6)]
    l = [(x - 9 * y / 240, y) for x, y in _teeth(-36, 0, 240, 2.4, 1.5, -1)][::-1]
    blade = slab('bl', np.array([(-6, -62), (6, -62), (9, -30)] + r + l + [(-9, -30)]), -.3, .3, 'blade', uv=None)
    return join('ryoba', [blade] + _handle('h', 330, 13, -58))


@tool
def ryoba_300():
    """The big one, for sawing leaves out of a board. Maker's figures for a Gyokucho 616: 300 mm blade 95 to 105 mm wide, 0.7 mm thick, rip pitch opening from 3.5 to 6 mm, crosscut 3 mm. The rip teeth are on +x."""
    r, y = [], 0.
    while y < 294:
        p = 3.5 + 2.5 * y / 300; r += [(45 + 5 * y / 300, y), (45 + 5 * y / 300 + 2.9, y + p * .28)]; y += p
    l = [(x - 5 * y / 300, y) for x, y in _teeth(-46, 0, 300, 3, 1.8, -1)][::-1]
    blade = slab('bl', np.array([(-8, -70), (8, -70), (12, -34)] + r + [(50, 300)] + l + [(-12, -34)]), -.35, .35, 'blade', uv=None)
    return join('ryoba_300', [blade] + _handle('h', 330, 14, -66))


@tool
def nata():
    """Bamboo-splitting nata, used as a froe. The edge lies along x at z = 0, the handle runs on in line."""
    sec = np.array([(0, 0), (1.6, 5), (3.4, 16), (3.6, 46), (-3.6, 46), (-3.4, 16), (-1.6, 5)])
    blade = sweep('b', [(-112, 0, 0), (112, 0, 0)], None, 'steel_dark', prof=np.c_[sec[:, 0], sec[:, 1]], up=(0, 0, 1))
    edge = sweep('e', [(-112, 0, 0), (112, 0, 0)], None, 'blade', prof=np.c_[sec[[0, 1, 6], 0] * 1.05, sec[[0, 1, 6], 1] - .1], up=(0, 0, 1))
    y = np.linspace(0, 1, 20); hd = sweep('h', np.c_[118 + y * 165, np.zeros(20), 25 - 5 * y], 14.5 * (1 + .12 * np.sin(y * 3)), 'wood:oak', uv='x', prof=np.c_[.8 * np.cos(q := np.linspace(0, 2 * math.pi, 18, endpoint=False)), 1.15 * np.sin(q)])
    return join('nata', [blade, edge, hd, box('f', (10, 17, 40), (117, 0, 24), 'copper', 1.5)])


@tool
def kizuchi():
    """Wooden maul. The striking face is at the origin, the handle comes toward you."""
    y = np.linspace(0, 1, 20)
    return join('kizuchi', [lathe('hd', [(0, 0), (36, 0), (41, 4), (44, 40), (45, 78), (44, 116), (41, 152), (36, 156), (0, 156)], material='wood:oak'), cyl('r', 44.6, 7, (0, 0, 17), 'iron', 1), cyl('r2', 44.6, 7, (0, 0, 139), 'iron', 1),
                            sweep('s', np.c_[np.zeros(20), 30 - y * 330, np.full(20, 78)], 12.5 * (1 + .2 * np.sin(y * 2.9)), 'wood:hinoki', uv='y')])


@tool
def kebiki():
    """Marking gauge. The knife point is at the origin, the fence face is at y = -6, the beam runs along y."""
    return join('kebiki', [box('beam', (13, 170, 13), (0, 40, 14), 'wood:oak', 1.2), box('fence', (78, 22, 46), (0, -17, 14), 'wood:keyaki', 5), box('knife', (1.2, 5, 26), (0, 0, 12), 'blade', .2), box('key', (24, 9, 9), (0, -17, 25), 'vermilion', 1.5)])


@tool
def hole_cutter():
    """Soundhole cutter: 6 mm pin at the origin, blade 51 mm out along x, a grip over the pin."""
    return join('hole_cutter', [cyl('pin', 3, 40, (0, 0, 8), 'steel', .5), box('arm', (86, 15, 9), (26, 0, 20), 'brass', 1.5), box('blade', (1.1, 6, 34), (51, 0, 15), 'blade', .2), box('dog', (15, 19, 17), (51, 0, 21), 'steel_dark', 1.5), cyl('screw', 4.5, 11, (51, 13, 21), 'brass', .8, rot=(90, 0, 0)),
                                lathe('grip', [(0, 26), (13, 26), (17, 34), (16, 58), (21, 74), (18, 86), (0, 90)], material='wood:oak')])


@tool
def shooting_board():
    """Two boards one on the other. The leaves lie on the upper one with their edges just over the step at x = 0; the plane runs on its side along the lower one."""
    return join('shooting_board', [box('low', (330, 640, 18), (-55, 0, 9), 'wood:hinoki', 1.2, uv='y'), box('up', (218, 640, 18), (-111, 0, 27), 'wood:hinoki', 1.2, uv='y'), box('stop', (200, 16, 12), (-108, -300, 42), 'wood:oak', 1)])


@tool
def dozuki():
    r = _teeth(24, 0, 240, 1.6, 1.1)
    blade = slab('bl', np.array([(-26, -18), (12, -18)] + r + [(-26, 240)]), -.2, .2, 'blade', uv=None)
    return join('dozuki', [blade, box('s', (9, 262, 3.4), (-28, 111, 0), 'steel_dark', .7)] + _handle('h', 300, 12, -18))


def _nomi(w):
    p = [slab('b', [(-w / 2, 0), (w / 2, 0), (w / 2, 62), (4.5, 76), (4, 118), (-4, 118), (-4.5, 76), (-w / 2, 62)], -2.6, 2.6, 'steel', bevel=.5, uv=None, rot=(90, 0, 0)),
         box('e', (w * .98, .8, 13), (0, 2.4, 7), 'blade', .1, rot=(-14, 0, 0)), cyl('f', 8.5, 22, (0, 0, 126), 'steel_dark', .8, r2=10),
         lathe('h', [(0, 136), (10.5, 136), (12.5, 160), (12.8, 205), (11.6, 238), (0, 238)], material='wood:oak'), cyl('r', 13.2, 8, (0, 0, 233), 'iron', 1), cyl('m', 11, 3, (0, 0, 239), 'wood:oak', 1)]
    return join(f'nomi_{w}', p)


for _w in (6, 12, 24):
    _t.append(lambda w=_w: _nomi(w))


@tool
def genno():
    a = np.linspace(0, 2 * math.pi, 8, endpoint=False) + math.pi / 8
    head = sweep('h', [(0, 0, 0), (0, 0, 2), (0, 0, 12), (0, 0, 66), (0, 0, 76), (0, 0, 78)], np.array([12, 14, 15, 15, 14, 12.]), 'steel_dark', prof=np.c_[np.cos(a), np.sin(a)])
    y = np.linspace(0, 1, 20)
    hd = sweep('s', np.c_[np.zeros(20), 12 - y * 300, 39 + 5 * np.sin(y * 3)], 9 * (1 + .25 * np.sin(y * 2.9) ** 2), 'wood:oak', prof=np.c_[.75 * np.cos(q := np.linspace(0, 2 * math.pi, 16, endpoint=False)), 1.05 * np.sin(q)], uv='y')
    return join('genno', [head, hd])


@tool
def fret_hammer():
    return join('fret_hammer', [cyl('f', 12, 14, (0, 0, 7), 'plastic_white', 2), cyl('b', 13, 44, (0, 0, 36), 'brass', 1.5), cyl('f2', 12, 12, (0, 0, 64), 'vermilion', 2),
                                sweep('h', [(0, 10, 36), (0, -60, 36), (0, -180, 36), (0, -255, 36)], np.array([7, 7.5, 11, 9.5]), 'wood:oak', uv='y')])


@tool
def sumitsubo():
    a = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    body = np.c_[(27 + 5 * np.cos(a - .4)) * np.cos(a), 92 * np.sin(a) * (1 - .06 * np.cos(2 * a))]
    p = [slab('b', body, 0, 38, 'wood:keyaki', bevel=6, holes=[circle(17, 32, (0, 42))]), cyl('w', 16.5, 14, (0, 42, 20), 'ink', .5),
         cyl('r', 21, 16, (0, -34, 42), 'wood:keyaki', 2, rot=(0, 90, 0)), cyl('l', 15, 17, (0, -34, 42), 'indigo_dark', 0, rot=(0, 90, 0)), cyl('ax', 3, 62, (0, -34, 42), 'brass', .4, rot=(0, 90, 0)),
         sweep('k', [(30, -34, 42), (35, -34, 42), (35, -22, 54), (40, -22, 54)], 1.6, 'brass', 8), lathe('pin', [(0, 0), (.7, 6), (5, 9), (6, 20), (0, 24)], (0, 104, 6), 'wood:keyaki', rot=(-70, 0, 0))]
    return join('sumitsubo', p)


@tool
def sashigane():
    p = [box('a', (15, 480, 1.4), (0, 240, .7), 'steel', .3), box('b', (240, 15, 1.4), (120, 7.5, .7), 'steel', .3)]
    return join('sashigane', p + ticks(10, 470, 10, -7, 1.45, 3, 5, axis='y') + ticks(20, 235, 10, 15, 1.45, 3, 5))


@tool
def kiridashi():
    return join('kiridashi', [slab('b', [(0, 0), (9, 14), (9, 175), (-9, 175), (-9, 26)], -1.6, 1.6, 'steel_dark', bevel=.4, uv=None), slab('e', [(0, .2), (8.9, 14), (8.9, 17), (-8.9, 29), (-8.9, 26)], -1.65, 1.65, 'blade', uv=None),
                              box('w', (20, 96, 5), (0, 118, 0), 'indigo', 1.5)])


@tool
def scraper():
    return slab('scraper', rounded(125, 62, 2), 0, .7, 'steel', uv=None)


@tool
def go_bar_deck():
    p = [box('base', (560, 660, 24), (0, 0, 12), 'wood:hinoki', 2, uv='y'), box('lid', (560, 660, 24), (0, 0, 652), 'wood:hinoki', 2, uv='y')]
    p += [cyl('c', 13, 616, (x, y, 332), 'wood:keyaki', 2) for x in (-250, 250) for y in (-300, 300)]
    return join('go_bar_deck', p)


@tool
def go_bar():
    t = np.linspace(0, 1, 30)
    return sweep('go_bar', np.c_[54 * np.sin(math.pi * t), np.zeros(30), 598 * t], 2.37, 'plastic_white', segs=10)       # a glass-fibre rod, 610 mm long and 4.75 thick, bowed 54 mm in this deck


@tool
def bending_iron():
    oval = lambda k: np.c_[k * 34 * np.cos(q := np.linspace(0, 2 * math.pi, 40, endpoint=False)), k * 52 * np.sin(q)]
    p = [slab('pipe', oval(1), 40, 250, 'copper', bevel=2, holes=[oval(.9)], uv=None), box('st', (150, 200, 26), (0, 0, 13), 'iron', 4), slab('fl', oval(1.35), 26, 40, 'iron', bevel=3, uv=None),
         cyl('g', 26, 8, (0, 0, 46), 'vermilion', 1), sweep('cord', [(60, 60, 14), (110, 90, 6), (150, 160, 4), (240, 190, 4)], 3.5, 'indigo_dark', 10)]
    return join('bending_iron', p)


@tool
def mould():
    o = G.outline(240)
    out = offset(o, -58)
    out[:, 0] = np.clip(out[:, 0], -236, 236)
    p = [slab('m', out, z, z + 27, 'wood:maple' if k % 2 else 'wood:hinoki', holes=[offset(o, -.6)], bevel=1) for k, z in enumerate((-86, -58.5, -31))]
    p += [box('latch', (46, 5, 40), (0, y, -45), 'brass', 1) for y in (60, -555)]
    return join('mould', p)


@tool
def spool_clamp():
    return join('spool_clamp', [cyl('r', 3, 170, (0, 0, 0), 'steel', .3), cyl('a', 15, 18, (0, 0, 66), 'wood:maple', 2), cyl('b', 15, 18, (0, 0, -66), 'wood:maple', 2), cyl('f1', 14, 2, (0, 0, 56), 'felt', 0), cyl('f2', 14, 2, (0, 0, -56), 'felt', 0),
                                box('w1', (30, 8, 7), (0, 0, 80), 'brass', 2)])


@tool
def cam_clamp():
    p = [box('bar', (10, 5, 300), (0, 0, 150), 'steel', .5), box('j1', (200, 24, 34), (84, 0, 17), 'wood:maple', 3, uv='x'), box('j2', (200, 24, 34), (84, 0, 180), 'wood:maple', 3, uv='x'),
         box('cork', (26, 24, 3), (170, 0, 35), 'rope', .5), box('cork', (26, 24, 3), (170, 0, 161), 'rope', .5), slab('cam', _egg(), -8, 8, 'wood:keyaki', bevel=1.5, loc=(170, 0, 200), rot=(90, 0, 0))]
    return join('cam_clamp', p)


def _egg():
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    return np.c_[(17 + 6 * np.cos(a)) * np.cos(a) - 20 * np.exp(-((a - math.pi) / .35) ** 2), (17 + 3 * np.sin(a)) * np.sin(a)]


@tool
def glue_pot():
    p = [lathe('o', [(0, 0), (46, 0), (54, 8), (55, 66), (58, 70), (52, 70), (50, 12), (0, 8)], material='copper'), lathe('i', [(0, 14), (38, 14), (44, 24), (45, 78), (49, 82), (43, 82), (41, 26), (0, 20)], material='brass'),
         cyl('glue', 41, 1, (0, 0, 58), 'glue', 0), sweep('h', [(55 * math.cos(a), 0, 70 + 62 * math.sin(a)) for a in np.linspace(0, math.pi, 20)], 2.4, 'iron', 8)]
    return join('glue_pot', p)


@tool
def hake():
    p = [slab('b', [(-31, 0), (31, 0), (30, 34), (-30, 34)], -3.2, 3.2, 'ink', bevel=1, uv=None), slab('h', [(-31, 30), (31, 30), (31, 78), (13, 98), (12, 190), (6, 198), (-6, 198), (-12, 190), (-13, 98), (-31, 78)], -4.5, 4.5, 'wood:hinoki', bevel=1.5)]
    p += [box('s', (63, 1.6, 9.6), (0, y, 0), 'vermilion', .4) for y in (44, 52, 60)]
    return join('hake', p)


@tool
def bridge_clamp():
    """Deep-throat clamp for the bridge: the frame goes down through the soundhole, 140 mm away. Origin on top of the bridge, frame toward +y."""
    return join('bridge_clamp', [cyl('pad', 12, 5, (0, 0, 2.5), 'felt', 1), cyl('shoe', 11, 6, (0, 0, 8), 'steel', 1.5), cyl('screw', 5, 74, (0, 0, 47), 'steel', .5), cyl('bar', 3, 52, (0, 0, 78), 'steel_dark', .8, rot=(0, 90, 0)),
        sweep('frame', [(0, -11, 40), (0, 0, 41), (0, 40, 47), (0, 95, 46), (0, 128, 36), (0, 140, 14), (0, 141, -30), (0, 130, -52)], None, 'iron', prof=[(-6, -9), (6, -9), (6, 9), (-6, 9)], up=(1, 0, 0)), cyl('boss', 12, 24, (0, 0, 42), 'iron', 2)])


@tool
def tampo():
    return lathe('tampo', [(0, 0), (22, 0), (30, 5), (32, 16), (24, 28), (9, 36), (7, 42), (13, 54), (10, 60), (0, 62)], material='cotton', smooth=80)


@tool
def urushi_bowl():
    return join('urushi_bowl', [lathe('b', [(0, 0), (24, 0), (24, 7), (44, 24), (56, 48), (54, 48), (42, 26), (0, 12)], material='urushi_black'), lathe('in', [(0, 13), (41, 26), (46, 33), (0, 33)], material='vermilion')])


@tool
def digital_caliper():
    p = [box('beam', (16, 230, 3.6), (0, 70, 0), 'steel', .3), slab('j1', [(-8, -45), (44, -45), (40, -39), (8, -30), (-8, -30)], -1.8, 1.8, 'steel', uv=None), slab('j2', [(-8, -28), (8, -28), (40, -39), (44, -33), (12, 8), (-8, 8)], -1.8, 1.8, 'steel', uv=None),
         box('body', (32, 72, 10), (0, 34, 2), 'plastic_black', 2.5), box('lcd', (18, 40, .5), (-2, 38, 7.2), 'dial', .1), cyl('wheel', 6, 5, (14, 4, 1), 'steel_dark', .5)]
    return join('digital_caliper', p + ticks(-20, 175, 5, -6, 1.85, 3, 2, axis='y'))


@tool
def thickness_caliper():
    fr = slab('f', [(-14, 0), (14, 0), (14, 250), (6, 276), (-14, 276), (-26, 262), (-26, 14)], -4, 4, 'steel_dark', bevel=1.2, uv=None, rot=(90, 0, 0), holes=[[(-14, 26), (4, 26), (4, 238), (-14, 238)]])
    arms = [box('a', (240, 9, 12), (128, 0, z), 'steel_dark', 2) for z in (30, 128)]
    p = [box('spine', (16, 9, 170), (6, 0, 96), 'steel_dark', 2), *arms, cyl('t1', 3, 12, (240, 0, 42), 'steel', .8, r2=1.6), cyl('t2', 3, 24, (240, 0, 112), 'steel', .8), box('g', (34, 18, 60), (6, 0, 60), 'wood:keyaki', 5, uv='z')]
    bpy.data.objects.remove(fr)
    b = join('thickness_caliper', p)
    d = dial('thickness_dial', 27, 13)
    d.location = Vector((240, -8, 160)) * MM
    d.rotation_euler.x = math.radians(90)
    d.parent = b
    return b


@tool
def magnetic_gauge():
    p = [cyl('tube', 9, 120, (0, 0, 74), 'glass', 1), cyl('core', 3.2, 60, (0, 0, 52), 'steel', .5), cyl('mark', 3.6, 3, (0, 0, 60), 'vermilion', 0), cyl('tip', 10, 16, (0, 0, 9), 'brass', 2), cyl('cap', 10, 12, (0, 0, 138), 'brass', 2), lathe('ball', [(0, -10), (3, -9), (4, -6.5), (3, -4), (0, -3)], material='steel')]
    p += [cyl('r', 9.15, .5, (0, 0, 30 + k * 9), 'ink', 0) for k in range(11)]
    return join('magnetic_gauge', p)


@tool
def straightedge():
    return join('straightedge', [slab('b', [(0, 0), (460, 0), (460, 38), (0, 38)], -3, 3, 'steel', bevel=.5, uv=None, rot=(90, 0, 0), holes=[circle(6, 24, (446, 24))]), *[box('w', (30, 6.2, .4), (x, 0, 37.9), 'brass', 0) for x in (20, 440)]])


@tool
def notched_straightedge():
    pts = [(0, 0)]
    for k in range(1, 21):
        x = G.fret_y(k)
        pts += [(x - 3, 0), (x - 3, 5), (x + 3, 5), (x + 3, 0)]
    pts += [(462, 0), (462, 34), (0, 34)]
    return slab('notched_straightedge', pts, -2, 2, 'steel', uv=None, rot=(90, 0, 0))


@tool
def feeler_gauges():
    p = []
    for k, t in enumerate((.05, .08, .1, .13, .15, .2, .25, .3, .4, .5)):
        a = math.radians(-34 + k * 7.5)
        o = slab('l', [(-6, 0), (6, 0), (6, 84), (3.5, 89), (-3.5, 89), (-6, 84)], -t / 2, t / 2, 'steel', uv=None)
        o.data.transform(Matrix.Translation((0, 0, (k - 5) * .75 * MM)) @ Matrix.Rotation(-a, 4, 'Z'))
        p.append(o)
    p += [slab('c', [(-8, -76), (8, -76), (8, 6), (-8, 6)], s * 4.6 - .7, s * 4.6 + .7, 'steel_dark', bevel=.3, uv=None) for s in (-1, 1)] + [cyl('p', 4, 12, (0, 0, 0), 'brass', .6)]
    return join('feeler_gauges', p)


@tool
def action_gauge():
    p = [slab('c', rounded(86, 54, 3), -.4, .4, 'steel', uv=None)]
    for i in range(1, 17):      # true heights above the foot, every half millimetre; the whole ones are longer
        p.append(box('l', (34 if i % 2 else 52, .12, .04), (-4 if i % 2 else 0, i / 2 - 27, .42), 'ink', 0))
    for k, y in enumerate((12, 17, 22, 27, 32, 37)): p.append(box('m', (6 + 6 * k, .8, .04), (-20 + 3 * k, y - 27, .42), 'vermilion', 0))
    o = join('action_gauge', p)
    o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Translation((0, 27 * MM, 0)))
    return o


@tool
def fret_rocker():
    return slab('fret_rocker', [(0, 0), (98, 0), (76, 56), (22, 38)], -2.4, 2.4, 'steel', bevel=.3, uv=None, rot=(90, 0, 0), holes=[circle(6, 24, (56, 24))])


@tool
def nut_file():
    return join('nut_file', [box('b', (.6, 120, 9), (0, 60, 4.5), 'steel', .1), box('h', (9, 88, 15), (0, -44, 5), 'vermilion', 4)])


@tool
def radius_block():
    x = np.linspace(-28, 28, 21)
    V = np.vstack([np.c_[x, 5 + np.sqrt(406. ** 2 - x ** 2) - 406], [(28, 30), (-28, 30)]])
    b = slab('radius_block', V, -75, 75, 'wood:maple', bevel=.6, rot=(90, 0, 0))
    uv_wood(b, 'y')
    return b


@tool
def radius_dish():
    """25 inch dish, hollowed to the 7.62 m sphere of the top and lined with 80 grit."""
    r = np.linspace(0, 317, 14); z = r * r / 2 / 7620.
    return join('radius_dish', [lathe('d', [(0, 0), (317, 0), (317, z[-1] + 14)] + [(a, b + 14) for a, b in zip(r[::-1], z[::-1])], material='wood:maple', segs=96), lathe('g', [(a, b + 14.4) for a, b in zip(r[::-1] * .985, z[::-1])], material='felt', segs=96)])


@tool
def levelling_beam():
    """Straight aluminium box, 400 mm long, with 400 grit on its flat face."""
    return join('levelling_beam', [slab('b', [(-200, 0), (200, 0), (200, 40), (-200, 40)], -12, 12, 'steel', bevel=1, uv=None, rot=(90, 0, 0)), box('g', (398, 22, .5), (0, 0, -.25), 'vermilion', 0), *[slab('h', [(x - 60, 40), (x + 60, 40), (x + 48, 52), (x - 48, 52)], -9, 9, 'wood:oak', bevel=2, rot=(90, 0, 0)) for x in (0,)]])


@tool
def strobe_tuner():
    p = [box('c', (240, 120, 150), (0, 0, 75), 'wood:keyaki', 5, uv='x'), box('fp', (216, 3, 126), (0, -60.5, 75), 'steel_dark', 1.2), cyl('bz', 46, 7, (-48, -63, 80), 'brass', 1.5, rot=(90, 0, 0), segs=64),
         *[cyl('k', 9, 14, (58 + 30 * (k % 2), -67, 112 - 34 * (k // 2)), 'wood:ebony', 1.5, rot=(90, 0, 0)) for k in range(4)], box('slot', (74, 1, 12), (70, -62.3, 32), 'dial', 0)]
    b = join('strobe_tuner', p)
    # the wheel itself: rings of bars, more bars per ring for each octave up, as in a real strobe
    w = [cyl('d', 41, .6, (0, 0, 0), 'ink', 0, segs=64)]
    for k, n in enumerate((8, 16, 32, 64)):
        r = 9 + k * 8.4
        for i in range(n):
            a = 2 * math.pi * i / n
            w.append(slab('s', [((r + q) * math.cos(a + d), (r + q) * math.sin(a + d)) for q, d in ((0, 0), (6.6, 0), (6.6, math.pi / n), (0, math.pi / n))], .32, .36, 'vermilion' if k == 1 else 'dial', uv=None))
    w = join('strobe_wheel', w)
    w.rotation_euler.x = math.radians(90); w.location = Vector((-48, -67.2, 80)) * MM; w.parent = b
    return b


@tool
def hygrometer():
    b = dial('hygrometer', 46, 26, marks=20, body='brass')
    return b


@tool
def deflection_jig():
    p = [box('base', (460, 120, 20), (0, 0, 10), 'wood:maple', 2, uv='x'), *[box('r', (18, 110, 60), (x, 0, 50), 'wood:maple', 2, uv='z') for x in (-200, 200)], *[cyl('rod', 6, 110, (x, 0, 83), 'steel', .5, rot=(90, 0, 0)) for x in (-200, 200)],
         box('post', (16, 16, 210), (0, 66, 125), 'steel_dark', 1), box('arm', (14, 80, 14), (0, 32, 216), 'steel_dark', 1), cyl('st', 3, 70, (0, -2, 172), 'steel', .5), cyl('wt', 34, 44, (70, 0, 42), 'iron', 3)]
    b = join('deflection_jig', p)
    d = dial('deflection_dial', 30, 14); d.location = Vector((0, -12, 216)) * MM; d.rotation_euler.x = math.radians(90); d.parent = b
    return b


@tool
def microphone():
    return join('microphone', [cyl('b', 45, 8, (0, 0, 4), 'iron', 2), cyl('s', 4, 190, (0, 0, 100), 'steel', .5), cyl('m', 11, 96, (0, 22, 200), 'steel_dark', 2, rot=(68, 0, 0)), cyl('g', 11.4, 22, (0, -28, 180), 'steel', 4, rot=(68, 0, 0))])


@tool
def allen_key():
    return sweep('allen_key', [(0, 0, 0), (0, 0, 16), (0, 2, 21), (0, 7, 24), (0, 95, 24)], 2.5, 'steel_dark', 6)


@tool
def string_winder():
    return join('string_winder', [slab('c', rounded(28, 14, 5), 0, 26, 'plastic_black', bevel=1.5, uv=None, holes=[rounded(20, 8, 3)]), sweep('a', [(0, 0, 26), (0, 0, 40), (0, 14, 46), (0, 52, 46), (0, 58, 52), (0, 58, 60)], 4, 'plastic_black', 12), cyl('k', 9, 36, (0, 58, 76), 'wood:keyaki', 3)])


@tool
def cutters():
    p = []
    for s in (-1, 1):
        p += [sweep('h', [(s * 2, -4, 0), (s * 14, -40, 0), (s * 17, -90, 0), (s * 11, -130, 0)], np.array([4, 5, 5.5, 5]), 'vermilion', 12), slab('j', [(0, 0), (s * 11, 2), (s * 9, 18), (0, 30)][::s], -5, 5, 'steel_dark', bevel=1, uv=None)]
    return join('cutters', p + [cyl('p', 5, 12, (0, 3, 0), 'steel', 1)])


@tool
def tuning_fork():
    a = np.linspace(math.pi, 2 * math.pi, 14)
    path = [(-9, 0, 120), (-9, 0, 20), *[(9 * math.cos(x), 0, 12 + 9 * math.sin(x)) for x in a], (9, 0, 20), (9, 0, 120)]
    return join('tuning_fork', [sweep('u', path, None, 'steel', prof=[(-2.4, -2.4), (2.4, -2.4), (2.4, 2.4), (-2.4, 2.4)], up=(0, 1, 0)), cyl('s', 2.8, 42, (0, 0, -18), 'steel', 1)])


@tool
def whetstone():
    return join('whetstone', [box('b', (92, 250, 26), (0, 0, 13), 'wood:hinoki', 2, uv='y'), box('s', (70, 205, 25), (0, 0, 38), 'whetstone', 1.5)])


@tool
def bucket():
    a = 20
    p = []
    for i in range(a):
        t = 2 * math.pi * i / a
        o = box('s', (14, 41, 190), (124, 0, 95), 'wood:hinoki', 1.5, uv='z')
        o.data.transform(Matrix.Rotation(t, 4, 'Z')); p.append(o)
    p += [cyl('b', 118, 10, (0, 0, 18), 'wood:hinoki', 0), cyl('w', 117, 1, (0, 0, 150), 'glass', 0)] + [sweep('hoop', [((132.5) * math.cos(t), 132.5 * math.sin(t), z) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 2.8, 'copper', 8, closed=True) for z in (34, 150)]
    return join('bucket', p)


@tool
def incense():
    b = join('incense', [lathe('bowl', [(0, 0), (20, 0), (22, 5), (40, 20), (44, 44), (41, 45), (37, 22), (0, 14)], material='ceramic'), cyl('ash', 40, 2, (0, 0, 38), 'ash', 0), cyl('stick', 1.1, 150, (0, 0, 112), 'green', 0)])
    return b


@tool
def andon():
    p = [box('base', (240, 240, 18), (0, 0, 9), 'wood:sugi_dark', 2, uv='x'), box('top', (240, 240, 12), (0, 0, 554), 'wood:sugi_dark', 2, uv='x')] + [box('p', (14, 14, 540), (x, y, 285), 'wood:sugi_dark', 1.5, uv='z') for x in (-106, 106) for y in (-106, 106)]
    for k in range(1, 4):
        for s in (-1, 1):
            p += [box('h', (200, 6, 7), (0, s * 106, 18 + k * 134), 'wood:sugi_dark', 1, uv='x'), box('h', (6, 200, 7), (s * 106, 0, 18 + k * 134), 'wood:sugi_dark', 1, uv='y')]
    p += [box('w', (1, 204, 524), (s * 103, 0, 284), 'washi', 0) for s in (-1, 1)] + [box('w', (204, 1, 524), (0, s * 103, 284), 'washi', 0) for s in (-1, 1)]
    return join('andon', p)


@tool
def bandsaw_rest():
    """Low planing beam with a stop, the bench a pull stroke works against."""
    return join('planing_stop', [box('s', (440, 26, 9), (0, 0, 4.5), 'wood:oak', 1.5, uv='x')])


def build():
    collection('Tools')
    return [f() for f in _t]

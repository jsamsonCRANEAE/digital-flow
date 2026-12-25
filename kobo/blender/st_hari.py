"""Making the braces: the CAD models and tool pictures of this station.
python blender/export.py station <build> hari     writes <build>/st_hari/*.glb and t_<tool>.png      then: python sim/build_web.py <build> hari
Millimetres, z up. Everything made of spruce is drawn by the page, because it changes under the player's hands: the billet, the strips, the braces, the top, the bead of glue and the rods.
Sizes from the specification: dishes 610 across, 14 thick in the middle; rails 500 x 25; mallet head 60 x 110; file 150 x 12 x 3; deck 616 clear between base and lid."""
from lib import *
import tools


def prism(name, poly, x0, x1, material, bevel=0, uv='x'):
    """A side view, [(y, z), ...] counter-clockwise seen from +x, carried straight across from x0 to x1."""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in poly]; b = [bm.verts.new((x1, y, z)) for y, z in poly]; n = len(poly)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=.5, affect='EDGES')
    return finish(name, bm, material, uv=uv)


def turned(name, y0, y1, r, z=0, material='wood:oak', swell=.16):
    y = np.linspace(0, 1, 24); return sweep(name, np.c_[np.zeros(24), y0 + y * (y1 - y0), np.full(24, z)], r * (1 - .10 * (y < .04) + swell * np.sin(y * 2.7) ** 2), material, 20, uv='y')


def rail():
    # hard maple, ten high here; the page scales it to the width of the brace that is planed between two of them
    return join('hari_rail', [box('a', (500, 25, 10), (0, 0, 5), 'wood:maple', .5, uv='x')])


def board():
    # planing board with a stop at the left end, hinoki, its top at z = 0
    p = [box('a', (560, 128, 20), (0, 0, -10), 'wood:hinoki', 1.4, uv='x'), box('s', (13, 96, 7), (-262, 0, 3.2), 'wood:keyaki', .8, uv='y')]
    p += [box(f'b{s}', (20, 128, 9), (s * 262 if s > 0 else -262, 0, -24.5), 'wood:keyaki', 1.2, uv='y') for s in (-1, 1)]
    return join('hari_board', p)


def dish(name, R, rim='wood:maple'):
    # hollowed to a sphere and lined with 80 grit. The middle of the grit is at z = 0
    r = np.linspace(0, 305, 18); z = r * r / 2 / R; g = r * .982; h = g * g / 2 / R
    return join(name, [lathe('d', [(0, -14), (302, -14), (305, -11), (305, z[-1] - .5), (303.6, z[-1])] + [(a, b - .5) for a, b in zip(r[::-1][1:], z[::-1][1:])], material=rim, segs=96),
                       lathe('g', [(a, b - .3) for a, b in zip(g, h)] + [(a, b) for a, b in zip(g[::-1], h[::-1])], material='whetstone', segs=96, smooth=80)])


def mallet():
    # the round face strikes down at the origin, the handle comes toward you
    return join('hari_mallet', [lathe('hd', [(0, 0), (26, 0), (29, 2.5), (30.5, 30), (30.5, 80), (29, 107.5), (26, 110), (0, 110)], material='wood:oak', segs=48), turned('s', 46, -280, 10.5, 55, 'wood:hinoki'), box('w', (3, 18, 1.4), (0, 40, 55), 'wood:keyaki', .2)])


def file_():
    # lies along y, its middle at the origin, flat faces to left and right
    cut = [box(f'c{i}', (3.12, .5, 11), (0, -72 + i * 4.2, 0), 'steel', 0, rot=(24, 0, 0)) for i in range(34)]
    return join('hari_file', [box('a', (3, 152, 12), (0, 0, 0), 'steel_dark', .3), *cut, sweep('t', [(0, -74, 0), (0, -98, 0)], np.array([4.2, 2.6]), 'steel_dark', 10), turned('h', -92, -190, 9.5, 0, 'wood:keyaki'), cyl('f', 8.4, 9, (0, -96, 0), 'brass', .8, rot=(90, 0, 0))])


def kanna():
    # the small plane: 36 mm iron, body 54 x 148 x 27, pulled toward -y. Sole at z = 0, the edge comes through at y = 0
    body = slab('dai', [(-27, -74), (27, -74), (27, 74), (-27, 74)], 0, 27, 'wood:oak', bevel=1.2, holes=[[(-18.4, -6), (18.4, -6), (18.4, 25), (-18.4, 25)][::-1]])
    return join('hari_kanna', [body, box('b', (36, 76, 5), (0, 27, 29), 'steel_dark', .8, rot=(38, 0, 0)), box('e', (36, 12, 4.8), (0, 1.6, 4.4), 'blade', .3, rot=(38, 0, 0)), box('c', (34, 52, 3.4), (0, 15, 29), 'steel', .6, rot=(38, 0, 0)), cyl('p', 2.3, 52, (0, 9, 20), 'steel', .3, rot=(0, 90, 0))])


def nomi():
    o = tools._nomi(6); o.name = 'hari_nomi'; return o


def deck():
    # base with its four posts. The floor of the deck is z = 0
    p = [box('base', (690, 700, 26), (0, 0, -13), 'wood:hinoki', 2.4, uv='x')] + [box(f'f{s}', (690, 40, 14), (0, s * 300, -33), 'wood:keyaki', 2, uv='x') for s in (-1, 1)]
    for x in (-322, 322):
        for y in (-322, 322): p += [cyl('c', 7.5, 690, (x, y, 325), 'steel', 1, segs=20), cyl('n', 14, 11, (x, y, 5.5), 'steel_dark', 1.2, segs=6), cyl('w', 17, 2, (x, y, 1), 'steel', .3)]
    return join('hari_deck', p)


def lid():
    # its underside is z = 0
    p = [box('lid', (690, 700, 26), (0, 0, 13), 'wood:hinoki', 2.4, uv='x')] + [box(f'r{s}', (690, 46, 30), (0, s * 170, 41), 'wood:keyaki', 2, uv='x') for s in (-1, 1)]
    for x in (-322, 322):
        for y in (-322, 322): p += [cyl('n', 14, 11, (x, y, 31.5), 'steel_dark', 1.2, segs=6), cyl('w', 17, 2, (x, y, 27), 'steel', .3), cyl('m', 14, 11, (x, y, -6.5), 'steel_dark', 1.2, segs=6)]
    return join('hari_lid', p)


def lamp():
    # a small oil lamp. The flame itself is drawn by the page, 46 above the bench
    body = lathe('b', [(0, 0), (31, 0), (33, 2), (31, 5), (20, 9), (15, 14), (22, 20), (28, 26), (27, 32), (17, 37), (9, 39), (9, 42), (0, 42)], material='brass', segs=48)
    return join('hari_lamp', [body, cyl('k', 3.4, 9, (24, 0, 34), 'brass', .8, rot=(0, 90, 0)), cyl('w', 2.6, 6, (0, 0, 43), 'cotton', .4, segs=14), sweep('r', [(28 * math.cos(a), 28 * math.sin(a) * .9 + 34, 27 + 6 * math.sin(a)) for a in np.linspace(-1.35, 4.5, 26)], 2.1, 'brass', 10)])


def bowl():
    # the pot for the glue: 62 wide, a foot ring, glazed. The page draws the glue at 20 mm
    return join('hari_pot', [lathe('b', [(0, 2), (15, 2), (16, 0), (18, 0), (19, 3), (27, 11), (31, 23), (31.4, 30), (30.4, 31), (29.3, 30), (28.6, 23), (24.4, 12), (15, 5.6), (0, 4.6)], material='ceramic', segs=56, smooth=60)])


def brush():
    # stiff glue brush: the bristles touch at the origin, the handle leans up and back along +y
    b = [sweep(f'h{i}', [(x, y, 0), (x * .82, y * .7, 26)], np.array([.62, .95]), 'bone', 6) for i, (x, y) in enumerate([(a, c) for a in np.linspace(-6.4, 6.4, 9) for c in (-2.2, 0, 2.2)])]
    return join('hari_brush', b + [box('f', (15.5, 7, 15), (0, 0, 31), 'copper', 1), sweep('s', np.c_[np.zeros(20), np.zeros(20), 37 + np.linspace(0, 1, 20) * 128], 4.4 * (1 + .35 * np.sin(np.linspace(0, 1, 20) * 3)), 'wood:keyaki', 16, uv='z')])


def vise():
    # two oak jaws with a wooden screw at each end, 8.6 apart. The work stands between them on y = 0, the top of the jaws is z = 0
    p = [box('a', (250, 30, 52), (0, -19.3, -26), 'wood:oak', 2, uv='x'), box('b', (250, 30, 52), (0, 19.3, -26), 'wood:oak', 2, uv='x')]
    for s in (-1, 1): p += [cyl('t', 8.5, 76, (s * 98, -6, -27), 'wood:maple', 1, rot=(90, 0, 0)), cyl('h', 15, 24, (s * 98, -54, -27), 'wood:keyaki', 3, rot=(90, 0, 0))]
    return join('hari_vise', p)


def bevel():
    # a sliding bevel set at 98 degrees: stock 120, blade 180
    a = math.radians(98); d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); q = lambda s, t: tuple(d * s + n * t)
    return join('hari_bevel', [box('s', (120, 19, 13), (-52, 0, 6.5), 'wood:rosewood', 1.4, uv='x'), box('t', (6, 19.6, 13.6), (5, 0, 6.5), 'brass', .5), slab('b', [q(-16, 8), q(-16, -8), q(164, -8), q(152, 8)][::-1], 5.3, 7.7, 'steel', bevel=.2, uv=None), cyl('k', 7, 5, (0, 0, 15.4), 'brass', 1)])


def glasses():
    # safety glasses, folded open, standing on their lower rims. The person at the bench wears them; this pair waits on the deck
    t = np.linspace(0, 2 * math.pi, 40); p = []
    for s in (-1, 1):
        ring = np.c_[s * 33 + 26 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8, 2.4 * np.cos(t) ** 2, 22 + 19 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .8]; p.append(sweep(f'r{s}', ring[:-1], 1.5, 'steel_dark', 8, closed=True))
        p.append(sweep(f'a{s}', [(s * 59, 2, 28), (s * 66, 5, 28), (s * 68, 14, 28), (s * 68, 100, 27), (s * 66, 118, 21), (s * 64, 130, 8)], np.array([1.7, 1.7, 1.5, 1.5, 2.2, 2.6]), 'steel_dark', 8))
    p.append(sweep('b', [(-8, 1, 27), (-4, -1, 30), (4, -1, 30), (8, 1, 27)], 1.6, 'steel_dark', 8)); return join('hari_glasses', p)


def models():
    """Name in the page -> the objects that make it up."""
    return {o.name: [o] for o in (rail(), board(), kanna(), dish('hari_dish', 7620), dish('hari_dishback', 4570, 'wood:walnut'), mallet(), file_(), nomi(), deck(), lid(), lamp(), bowl(), brush(), vise(), bevel(), glasses())}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    def at(o, loc=(0, 0, 0), rot=(0, 0, 0)):
        o.matrix_world = Matrix.Translation([v * MM for v in loc]) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4(); bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world.identity(); return o
    S = 'wood:sitka'
    # a billet falling open under the blade
    h = [at(box(f'i{s}', (24, 60, 170), (s * 12.5, 0, -85), S, .8, uv='z'), rot=(0, s * 5, 0), loc=(s * 7, 0, 0)) for s in (-1, 1)]; n = at(tools.nata(), (0, 0, -14), (0, 0, 90)); thumb(join('icon_billet', [*h, n]), f'{out}/t_hari_billet.png', 32, 30)
    # a foot, its curve drawn stronger than it is, standing in a slice of the dish
    x = np.linspace(-90, 90, 40); f = lambda v: v * v / 520.
    b = prism('b', [(a, f(a) + 1) for a in x] + [(90, f(90) + 30), (-90, f(90) + 30)], -5, 5, S, uv='y'); d = prism('d', [(-104, -16), (104, -16)] + [(a, f(a)) for a in np.linspace(104, -104, 40)], -34, 34, 'wood:maple', uv='y'); g = prism('g', [(a, f(a) + .2) for a in np.linspace(-100, 100, 40)] + [(a, f(a) + .8) for a in np.linspace(100, -100, 40)], -33, 33, 'whetstone')
    thumb(join('icon_foot', [b, d, g]), f'{out}/t_hari_foot.png', 66, 22, rot=(52, 0, 0))
    # the crossing, half together
    leg = lambda k, z, open_: [box(f'{k}a', (54, 11, 22), (-33, 0, z + 11), S, .3, uv='x'), box(f'{k}b', (54, 11, 22), (33, 0, z + 11), S, .3, uv='x'), box(f'{k}c', (13, 11, 11), (0, 0, z + (5.5 if open_ else 16.5)), S, 0, uv='x')]
    a = join('a', leg('p', 0, True)); c = at(join('c', leg('q', 0, False)), (0, 0, 9), (0, 0, 98)); thumb(join('icon_lap', [a, c]), f'{out}/t_hari_lap.png', 38, 66)
    # four rods on one brace
    t = np.linspace(0, 1, 26); p = [box('s', (150, 9, 14), (0, 0, 7), S, .5, uv='x'), box('t', (190, 90, 3), (0, 0, -1.5), S, .4, uv='y')]
    for i, X in enumerate((-60, -20, 20, 60)): bow = 17 * (1 if i % 2 else -1); p += [sweep(f'r{i}', np.c_[X + bow * np.sin(math.pi * t), np.zeros(26), 20 + 176 * t], 2.7, 'bone', 12), cyl(f'u{i}', 4.6, 9, (X, 0, 18), 'rubber', 1), cyl(f'v{i}', 4.6, 9, (X, 0, 198), 'rubber', 1)]
    p.append(box('l', (190, 60, 8), (0, 0, 206), 'wood:hinoki', 1, uv='x')); thumb(join('icon_gobar', p), f'{out}/t_hari_gobar.png', 24, 14)
    # rosewood, the strip along the seam, and a brace in its gap
    p = [box('b', (150, 130, 4), (0, 0, -2), 'wood:rosewood', .4, uv='y'), box('s1', (24, 42, 4), (0, -39, 2), S, .3, uv='x'), box('s2', (24, 42, 4), (0, 39, 2), S, .3, uv='x'), box('k', (138, 11, 17), (0, 0, 8.5), S, .5, uv='x')]
    thumb(join('icon_backs', p), f'{out}/t_hari_backs.png', 24, 72)

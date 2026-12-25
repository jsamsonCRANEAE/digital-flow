"""The rosette: the CAD models and tool pictures of this station.
python blender/export.py station <build> rosette     writes <build>/st_rosette/*.glb and t_<tool>.png      then: python sim/build_web.py <build> rosette
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods.
Sizes from docs/stations/rosette.md. Everything that turns on the pin has the pin at its origin and the face of the work at z = 0. What the player cuts, bends and planes is drawn by web/st_rosette.js from the numbers of the core."""
from lib import *
import tools


def pin():
    """6 mm steel pin, 40 long: 20 of them in the top and the board, 20 above."""
    return lathe('rosette_pin', [(0, -20), (2.6, -20), (3, -19), (3, 18.6), (2.2, 19.8), (0, 20)], material='steel', segs=36)


def cutter():
    """The arm that turns on the pin, with a grip over it. The blade block slides on it and is a model of its own."""
    return join('rosette_cutter', [box('arm', (92, 12, 7), (31, 0, 15.5), 'brass', 1.2), lathe('collar', [(3.1, 10.5), (9, 10.5), (9.6, 11.2), (9.6, 19.8), (9, 20.5), (3.1, 20.5)], material='brass'), box('slot', (30, 4, .3), (58, 0, 19.1), 'steel_dark', .1),
                                   *[box(f'm{i}', (.35, 2.6 if i % 5 else 4.2, .16), (45 + i * 1.25, 4.4, 19.05), 'ink', 0) for i in range(21)], cyl('stop', 3.4, 2.4, (78.4, 0, 15.5), 'steel_dark', .5, rot=(0, 90, 0)),
                                   lathe('grip', [(0, 20.5), (9.6, 20.5), (11.5, 25), (10.6, 40), (13.2, 52), (15.2, 61), (13.4, 68), (7, 71), (0, 71.6)], material='wood:oak', segs=48), lathe('ring', [(10, 21.2), (11.3, 21.2), (11.9, 22.6), (11.4, 24), (10, 24)], material='brass')])


def dog():
    """The sliding block. Its blade is 0.5 mm thin across the circle, 9 mm wide along it, stands 2 mm below the face, and lies at x = 0."""
    blade = slab('blade', [(-4.5, 22.5), (-4.5, 3.2), (-1.2, -2), (4.5, 3.8), (4.5, 22.5)], -.25, .25, 'blade', bevel=0, uv=None, rot=(90, 0, 90))
    return join('rosette_dog', [box('dog', (13, 17, 13), (5.2, 0, 15.5), 'steel_dark', 1.4), box('cheek', (3, 12, 15), (-1.9, 0, 13.5), 'steel', .7), blade, cyl('screw', 4.2, 7, (6, -11.4, 15.5), 'brass', .8, rot=(90, 0, 0)),
                                *[box(f'k{i}', (.5, 6.6, 1.1), (6 + 4.15 * math.cos(a), -11.4, 15.5 + 4.15 * math.sin(a)), 'steel_dark', 0, rot=(0, -math.degrees(a), 0)) for i, a in enumerate(np.linspace(0, 2 * math.pi, 16, endpoint=False))],
                                cyl('fine', 1.6, 14, (18, 0, 21), 'steel', .3, rot=(0, 90, 0)), cyl('knob', 3.6, 5, (26.5, 0, 21), 'brass', .8, rot=(0, 90, 0))])


def nomi():
    o = tools._nomi(6); o.name = o.data.name = 'rosette_nomi'; return o


def gauge():
    """Depth gauge: a brass foot 40 x 8 x 6 that rests on the face, and a 2 mm rod that goes down to the floor. The tip of the rod is at z = 0 when nothing is cut."""
    return join('rosette_gauge', [box('foot', (40, 8, 6), (0, 0, 3), 'brass', .9), cyl('boss', 4.2, 9, (0, 0, 10), 'brass', .6), cyl('nut', 3, 4.4, (0, 5.6, 10), 'steel_dark', .5, rot=(90, 0, 0))])


def rod():
    return join('rosette_rod', [cyl('rod', 1, 46, (0, 0, 23), 'steel', .3), cyl('cap', 2.6, 3, (0, 0, 46), 'steel_dark', .5), *[cyl(f'r{i}', 1.06, .3, (0, 0, 15.2 + i * 1.6), 'ink', 0) for i in range(12)]])


def hira():
    """Small plane: sole 100 x 40, iron 28. It is drawn along y, pulled toward -y."""
    body = slab('dai', [(-20, -50), (20, -50), (20, 50), (-20, 50)], 0, 23, 'wood:oak', bevel=1.2, holes=[[(-14.6, -3), (14.6, -3), (14.6, 17), (-14.6, 17)][::-1]])
    return join('rosette_hira', [body, box('b', (28, 54, 4.4), (0, 18, 24), 'steel_dark', .8, rot=(39, 0, 0)), box('e', (28, 9, 4.1), (0, .6, 3.5), 'blade', .3, rot=(39, 0, 0)), box('c', (26, 36, 3), (0, 9.4, 24.4), 'steel', .6, rot=(39, 0, 0)), cyl('p', 1.9, 39, (0, 5.5, 17), 'steel', .3, rot=(0, 90, 0))])


def scraper():
    """Card scraper 120 x 60 x 0.8, flexed a little by the thumbs. Its working edge lies on z = 0 along x."""
    n = 24; p = [box('s', (120, .8, 60), (0, 0, 30), 'steel', 0)]; bpy.data.objects.remove(p[0])
    bm = bmesh.new(); g = []
    for side in (-.4, .4):
        g.append([[bm.verts.new((x, side + 5.5 * (1 - (x / 60) ** 2) * (1 - z / 60) ** .7 - 2, z)) for x in np.linspace(-60, 60, n)] for z in np.linspace(0, 60, 9)])
    A, B = g
    for j in range(8):
        for i in range(n - 1): bm.faces.new((A[j][i], A[j][i + 1], A[j + 1][i + 1], A[j + 1][i])); bm.faces.new((B[j][i], B[j + 1][i], B[j + 1][i + 1], B[j][i + 1]))
        for i in (0, n - 1): bm.faces.new((A[j][i], A[j + 1][i], B[j + 1][i], B[j][i]))
    for j in (0, 8):
        for i in range(n - 1): bm.faces.new((A[j][i], A[j][i + 1], B[j][i + 1], B[j][i]))
    return finish('rosette_scraper', bm, 'steel', 40, None)


def hard():
    """Hard block 90 x 45 x 25 with abrasive paper drawn round it."""
    return join('rosette_hard', [box('b', (45, 90, 24.4), (0, 0, 12.8), 'wood:maple', 1.4, uv='y'), box('p', (45.4, 78, .5), (0, 0, .25), 'whetstone', 0), box('q', (.5, 78, 15), (-22.8, 0, 7.6), 'whetstone', 0), box('r', (.5, 78, 15), (22.8, 0, 7.6), 'whetstone', 0)])


def pad():
    """The soft one: the same paper behind a finger-thick felt pad."""
    return join('rosette_soft', [box('b', (42, 74, 15), (0, 0, 8.4), 'felt', 5, seg=4), box('p', (40, 72, .8), (0, 0, .5), 'whetstone', .3)])


def curve():
    """Curved block with 180 grit for the outer edge of the ring: it hugs a 64 mm radius that lies toward -x."""
    a = np.radians(np.linspace(-26, 26, 15)); arc = lambda r: [(r * math.cos(q) - 64, r * math.sin(q)) for q in a]
    return join('rosette_curve', [slab('b', arc(65.2) + [(26, 27), (26, -27)][::1], 0, 24, 'wood:kiri', bevel=0, uv='z'), slab('p', arc(64.2) + arc(65.3)[::-1], .4, 23.6, 'whetstone', uv=None)])


def brush():
    """Flat glue brush, 12 mm wide. The tips of the hairs are at the origin and the handle rises along z."""
    hair = slab('h', [(-5.2, 0), (5.2, 0), (6, 9), (6, 20), (-6, 20), (-6, 9)], -1.8, 1.8, 'bone', bevel=.8, uv=None, rot=(90, 0, 0))
    y = np.linspace(0, 1, 26); r = 3.1 + 1.6 * np.sin(y * math.pi) ** 2 - .9 * y
    return join('rosette_brush', [hair, box('f', (13.6, 5, 11), (0, 0, 24), 'copper', 1.2), sweep('s', np.c_[np.zeros(26), np.zeros(26), 29 + y * 118], r, 'wood:hinoki', 16, uv='z'), cyl('e', 2.5, 3, (0, 0, 148), 'vermilion', .8)])


def clamp():
    """Small cam clamp seen from above: the jaw reaches 62 mm over the plate along -x, a cork pad under its tip, the bar stands on the bench, 28.5 mm lower, outside the edge at x = 0. The face of the plate is z = 0."""
    return join('rosette_clamp', [box('jaw', (92, 22, 17), (-26, 0, 11.5), 'wood:hinoki', 2.2, uv='x'), cyl('pad', 9, 3, (-60, 0, 1.5), 'rope', .4), box('bar', (7, 16, 58.5), (6, 0, .75), 'brass', .8),
                                  cyl('piv', 2.4, 24, (-49, 0, 13), 'brass', .4, rot=(90, 0, 0)), box('lever', (58, 9, 9), (-24, 0, 23.5), 'wood:oak', 2.4, uv='x', rot=(0, 4, 0))])


def show_ring():
    """Only for the picture of the ring tool: the finished band, walnut between black lines."""
    band = lambda n, a, b, m, z: slab(n, circle(b, 120), 0, z, m, holes=[circle(a, 120)[::-1]], uv='y')
    return join('show_ring', [band('w', 56.1, 63.9, 'wood:walnut', 7), band('o', 63.9, 65, 'ink', 7.4), band('i', 55, 56.1, 'ink', 7.4)])


def models():
    """Name in the page -> the objects that make it up. Names begin with rosette_ and arrive as kit.live.rosette_pin."""
    return {f'rosette_{n}': [f()] for n, f in dict(pin=pin, cutter=cutter, dog=dog, nomi=nomi, gauge=gauge, rod=rod, hira=hira, scraper=scraper, hard=hard, soft=pad, curve=curve, brush=brush, clamp=clamp).items()}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    O = bpy.data.objects; d = O['rosette_dog'].copy(); d.data = d.data.copy(); bpy.context.collection.objects.link(d); d.data.transform(Matrix.Translation((.058, 0, 0))); c = O['rosette_cutter'].copy(); c.data = c.data.copy(); p = O['rosette_pin'].copy(); p.data = p.data.copy(); [bpy.context.collection.objects.link(q) for q in (c, p)]
    thumb(join('show_cutter', [c, d, p]), f'{out}/t_rosette_circle.png', 28, 24); thumb(O['rosette_nomi'], f'{out}/t_rosette_clear.png', 12, 8, rot=(180, 0, 0)); thumb(show_ring(), f'{out}/t_rosette_ring.png', 20, 52); thumb(O['rosette_brush'], f'{out}/t_rosette_inlay.png', 25, 10, rot=(0, 24, 0)); thumb(O['rosette_hira'], f'{out}/t_rosette_flush.png', 38, 34)
